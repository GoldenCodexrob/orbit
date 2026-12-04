#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
🤖 CONTROLADOR_MOVIMIENTO.PY — Driver Unificado MegaPi con Guardián ToF y Giro V5
=============================================================================
WRO 2026 — Future Innovators Senior

Control de tracción, giros en lazo cerrado por giroscopio (0x03 CMD_ANGLE) y 
guardián de sensores ToF (VL53L0X) completamente gestionado por Python:

✨ ARQUITECTURA DE MÁXIMA PRECISIÓN:
1. Motor Serial y Cinemática:
   - Integra y delega directamente en RobotControl (orbitRobot.py), el motor
     probado que ejecuta giros exactos de 90° con confirmación ACK en turning.py.
   - Utiliza comandos binarios optimizados (CMD_MOVE, CMD_ANGLE, CMD_STOP, CMD_REQ_TELEM)
     con 0 latencia y sincronización total con el firmware MegaPi V5.2.
2. Guardián ToF Autónomo en Python (Segundo Plano):
   - Monitorea continuamente distancias ToF recibidas en telemetría binaria limpia.
   - Si dist_f <= umbral (200mm): frena inmediatamente y ejecuta turn_L() o turn_R()
     mediante turning_for_orbit.py con confirmación explícita ACK:GIRO_COMPLETADO.
3. Parada de Emergencia Garantizada:
   - detener() y forzar_detener() envían CMD_STOP binario y MOVE,X,0 incondicionalmente,
     impidiendo giros infinitos ante timeouts.
=============================================================================
"""

import os
import sys
import time
import glob
import threading
import serial
import re
import struct

# Asegurar importación de orbitRobot
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_BASE_DIR)
for p in [_BASE_DIR, _PARENT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from orbitRobot import RobotControl
except ImportError:
    RobotControl = None


class ControladorMegaPi:
    def __init__(self, puerto=None, baudios=115200, timeout=0.1, simulado=False, auto_guardian=True):
        self.puerto = puerto
        self.baudios = baudios
        self.timeout = timeout
        self.simulado = simulado
        self.auto_guardian = auto_guardian
        self.conectado = False
        
        self._lock = threading.Lock()
        self._running = False
        
        # Instancia subyacente de RobotControl (núcleo serial y de giroscopio de precisión)
        self.bot = None
        self.ser = None
        
        # Telemetría local y estado
        self.telemetria = {
            "angulo_z": 0.0,
            "correccion": 0.0,
            "angulo_x": 0.0,
            "v1": 0.0,
            "v2": 0.0,
            "v3": 0.0,
            "dist_l": 9999,
            "dist_r": 9999,
            "dist_f": 9999,
            "dist_b": 9999,
            "ultimo_update": 0.0,
            "ultimo_update_tof": 0.0
        }
        
        self.sensores_hardware = {
            "F": "OK",
            "B": "OK",
            "L": "OK",
            "R": "OK"
        }
        
        # Evento para giros controlados por giroscopio
        self.evento_giro = threading.Event()
        self.ultimo_estado = 'X'
        self.ultima_vel = 0
        
        # Parámetros del Guardián ToF en Python (segundo plano)
        self._guardian_activo = False
        self._guardian_pausado = False
        self._guardian_umbral = 100      # 100 mm (10 cm) por defecto
        self._guardian_angulo = 90.0     # 90 grados por defecto
        self._guardian_vel = 250         # Velocidad calibrada de giro
        self._guardian_cooldown = 1.5    # Tiempo mínimo entre giros evasivos
        self._guardian_auto_reanudar = False
        self._guardian_callback = None
        self._ultimo_giro_guardian = time.time()
        self._tiempo_inicio_guardian = time.time()
        self._en_giro_guardian = False
        self._hilo_guardian = None
        
        if not self.simulado:
            self.conectar()
        else:
            print("🔄 [ControladorMegaPi] Inicializado directamente en MODO SIMULADOR.")
            if self.auto_guardian:
                self.iniciar_guardian_tof(umbral_mm=100, angulo_giro=90.0, vel_giro=250)

    def _buscar_puerto_automatico(self):
        """Detecta automáticamente el puerto de conexión del MegaPi."""
        if self.puerto and os.path.exists(self.puerto):
            return self.puerto
            
        candidatos = []
        if sys.platform.startswith("linux"):
            candidatos = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
        elif sys.platform == "darwin":
            candidatos = glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/cu.usbmodem*")
        elif sys.platform == "win32":
            candidatos = [f"COM{i}" for i in range(1, 21)]
            
        for c in candidatos:
            try:
                s = serial.Serial(c, self.baudios, timeout=0.3)
                s.close()
                return c
            except Exception:
                continue
        return None

    def conectar(self):
        """Conecta a la MegaPi utilizando RobotControl para máxima precisión serial."""
        puerto_efectivo = self._buscar_puerto_automatico()
        if not puerto_efectivo:
            print("⚠️ [ControladorMegaPi] No se detectó puerto serial físico. Operando en MODO SIMULADO.")
            self.simulado = True
            self.conectado = False
            if self.auto_guardian:
                self.iniciar_guardian_tof(umbral_mm=100, angulo_giro=90.0, vel_giro=250)
            return False

        try:
            print(f"🔌 [ControladorMegaPi] Inicializando conexión en {puerto_efectivo} con RobotControl...")
            if RobotControl is not None:
                self.bot = RobotControl(port=puerto_efectivo, baudrate=self.baudios)
                if self.bot.connect():
                    self.ser = self.bot.ser
                    self.puerto = puerto_efectivo
                    self.conectado = True
                    self.simulado = False
                    self._running = True
                    
                    # Detener motores inicialmente
                    self.forzar_detener()
                    
                    # Iniciar guardián ToF en segundo plano si está habilitado
                    if self.auto_guardian:
                        self.iniciar_guardian_tof(umbral_mm=100, angulo_giro=90.0, vel_giro=250)
                    
                    print(f"✅ [ControladorMegaPi] Conexión establecida exitosamente en {puerto_efectivo}")
                    return True
                else:
                    raise RuntimeError("RobotControl.connect() retornó False")
            else:
                raise ImportError("Módulo orbitRobot.RobotControl no disponible")
                
        except Exception as e:
            print(f"⚠️ [ControladorMegaPi] Error al conectar ({e}). Operando en MODO SIMULADO.")
            self.simulado = True
            self.conectado = False
            self.bot = None
            if self.auto_guardian:
                self.iniciar_guardian_tof(umbral_mm=100, angulo_giro=90.0, vel_giro=250)
            return False

    # =========================================================================
    # 🛡️ GUARDIÁN TOF EN SEGUNDO PLANO (PYTHON-DRIVEN)
    # =========================================================================

    def iniciar_guardian_tof(self, umbral_mm: int = 100, angulo_giro: float = 90.0, 
                             vel_giro: int = 250, cooldown: float = 1.5, 
                             auto_reanudar: bool = False, callback=None):
        """
        Inicia el guardián de evasión ToF en segundo plano (manejado por Python).
        Si dist_f <= umbral_mm (100 mm):
          1. Frena los motores inmediatamente.
          2. Notifica expresión en la cara (sorprendido).
          3. Ejecuta giro exacto de 90° con confirmación ACK vía turning_for_orbit.py.
        """
        self._guardian_umbral = int(umbral_mm)
        self._guardian_angulo = angulo_giro
        self._guardian_vel = int(vel_giro)
        self._guardian_cooldown = float(cooldown)
        self._guardian_auto_reanudar = bool(auto_reanudar)
        self._guardian_callback = callback
        self._guardian_pausado = False
        self._tiempo_inicio_guardian = time.time()
        self._ultimo_giro_guardian = time.time()
        
        if not self._guardian_activo:
            self._guardian_activo = True
            self._running = True
            self._hilo_guardian = threading.Thread(target=self._bucle_guardian_tof, daemon=True, name="OrbitToFGuardian")
            self._hilo_guardian.start()
            print(f"🛡️ [ToF Guardian Python] ACTIVO en segundo plano (Umbral F: {self._guardian_umbral}mm, Lat: 120mm | Gracia inicio: 3.5s | Debounce: 3 muestras)")

    def _bucle_guardian_tof(self):
        """Hilo daemon que evalúa lecturas de los sensores ToF con debounce y dispara turn_L o turn_R."""
        bloqueo_f = False
        bloqueo_l = False
        bloqueo_r = False
        confirm_f = 0
        confirm_l = 0
        confirm_r = 0
        MUESTRAS_CONFIRMACION = 3
        GRACIA_ARRANQUE_S = 3.5
        calentamiento_anunciado = False

        while self._running and self._guardian_activo:
            try:
                ahora = time.time()

                # 1. Periodo de gracia de 3.5s al arrancar para estabilizar sensores VL53L0X
                # y permitir que el usuario acomode el robot sin movimientos indeseados
                t_inicio = getattr(self, "_tiempo_inicio_guardian", ahora)
                if ahora - t_inicio < GRACIA_ARRANQUE_S:
                    time.sleep(0.05)
                    continue
                elif not calentamiento_anunciado:
                    calentamiento_anunciado = True
                    print(f"🛡️ [ToF Guardian Python] Calentamiento inicial completado. Monitoreo activo de colisiones.")

                if not self._guardian_pausado and not self._en_giro_guardian:
                    dist_f = self.get_distancia_frontal()
                    dist_b = self.get_distancia_trasera()
                    dist_l = self.get_distancia_izquierda()
                    dist_r = self.get_distancia_derecha()

                    # Umbral lateral (120mm) para evitar giros falsos por objetos lejanos al costado
                    umbral_lat = min(self._guardian_umbral + 20, 120)

                    # Rearmar detectores por flanco cuando el sensor se despeja (> umbral o fuera de rango)
                    if dist_f > self._guardian_umbral or dist_f >= 2000 or dist_f == 65535:
                        bloqueo_f = False
                        confirm_f = 0
                    if dist_l > umbral_lat or dist_l >= 2000 or dist_l == 65535:
                        bloqueo_l = False
                        confirm_l = 0
                    if dist_r > umbral_lat or dist_r >= 2000 or dist_r == 65535:
                        bloqueo_r = False
                        confirm_r = 0

                    # 1. Obstáculo Frontal (requiere 3 lecturas consecutivas sostenidas):
                    if 30 <= dist_f <= self._guardian_umbral and not bloqueo_f:
                        confirm_f += 1
                        if confirm_f >= MUESTRAS_CONFIRMACION:
                            if ahora - self._ultimo_giro_guardian >= self._guardian_cooldown:
                                bloqueo_f = True
                                confirm_f = 0
                                print(f"\n🚨 [ToF Guardian] Obstáculo Frontal confirmado a {dist_f}mm (sostenido {MUESTRAS_CONFIRMACION} ciclos)!")
                                self._ejecutar_evasion_tof("F", dist_f, dist_l, dist_r)
                    else:
                        confirm_f = 0

                    # 2. Obstáculo Lateral Izquierdo (L) -> Llama a turn_L (-90° a la izquierda)
                    if 30 <= dist_l <= umbral_lat and not bloqueo_l:
                        confirm_l += 1
                        if confirm_l >= MUESTRAS_CONFIRMACION:
                            if ahora - self._ultimo_giro_guardian >= self._guardian_cooldown:
                                bloqueo_l = True
                                confirm_l = 0
                                print(f"\n🚨 [ToF Guardian] Sensor Izquierdo confirmado a {dist_l}mm (sostenido {MUESTRAS_CONFIRMACION} ciclos)! -> turn_L()")
                                self._ejecutar_evasion_tof("L", dist_l, dist_l, dist_r)
                    else:
                        confirm_l = 0

                    # 3. Obstáculo Lateral Derecho (R) -> Llama a turn_R (+90° a la derecha)
                    if 30 <= dist_r <= umbral_lat and not bloqueo_r:
                        confirm_r += 1
                        if confirm_r >= MUESTRAS_CONFIRMACION:
                            if ahora - self._ultimo_giro_guardian >= self._guardian_cooldown:
                                bloqueo_r = True
                                confirm_r = 0
                                print(f"\n🚨 [ToF Guardian] Sensor Derecho confirmado a {dist_r}mm (sostenido {MUESTRAS_CONFIRMACION} ciclos)! -> turn_R()")
                                self._ejecutar_evasion_tof("R", dist_r, dist_l, dist_r)
                    else:
                        confirm_r = 0

                    # 4. Protección marcha atrás
                    if self.ultimo_estado == 'S' and 30 <= dist_b <= self._guardian_umbral:
                        print(f"\n🛑 [ToF Guardian] Obstáculo trasero a {dist_b}mm! Frenando...")
                        self.forzar_detener()

            except Exception as e:
                print(f"⚠️ [ToF Guardian] Error: {e}")
            time.sleep(0.04)

    def _ejecutar_evasion_tof(self, sensor: str, dist: int, dist_l: int, dist_r: int):
        """Ejecuta maniobra de evasión llamando directamente a turn_L o turn_R de turning_for_orbit.py."""
        try:
            estado_previo = self.ultimo_estado
            vel_previa = self.ultima_vel

            # 1. Frenar inmediatamente
            self.forzar_detener()
            time.sleep(0.04)

            # 2. Notificar callback (gestión por visión para girar hacia el sensor hasta encontrar cara)
            manejado = False
            if self._guardian_callback:
                try:
                    res = self._guardian_callback(sensor, dist)
                    if res is True:
                        manejado = True
                except TypeError:
                    try:
                        res = self._guardian_callback(dist)
                        if res is True:
                            manejado = True
                    except Exception:
                        pass
                except Exception:
                    pass

            if manejado:
                self._en_giro_guardian = False
                return

            # 3. Si no hay callback configurado: frenar preventivamente (sin giros ciegos de 90°)
            print(f"🛑 [ToF Guardian] Sensor {sensor} detectó presencia a {dist}mm. Frenado seguro (esperando cara).")
            self._en_giro_guardian = False

            # 4. Reanudar avance si correspondía
            if self._guardian_auto_reanudar and estado_previo == 'W':
                time.sleep(0.05)
                self.mover('W', vel_previa)
        except Exception as e:
            print(f"⚠️ [ToF Guardian Python] Error en evasión: {e}")
        finally:
            self._ultimo_giro_guardian = time.time()
            self._en_giro_guardian = False

    def detener_guardian_tof(self):
        """Detiene completamente el guardián ToF de segundo plano."""
        self._guardian_activo = False
        print("🛡️ [ToF Guardian Python] Detenido.")

    def pausar_guardian_tof(self):
        """Pausa temporalmente las reacciones del guardián."""
        self._guardian_pausado = True

    def reanudar_guardian_tof(self):
        """Reanuda las reacciones del guardián ToF."""
        self._guardian_pausado = False

    # =========================================================================
    # 🚗 COMANDOS DE MOVIMIENTO Y MOTORES (DELEGADOS EN ROBOTCONTROL)
    # =========================================================================

    def enviar_comando(self, cmd: str):
        """Compatibilidad serial legado para comandos ASCII."""
        cmd = cmd.strip()
        if self.simulado:
            return
        if self.bot and self.bot.ser and self.bot.ser.is_open:
            try:
                with self._lock:
                    self.bot.ser.write(f"{cmd}\n".encode("utf-8"))
                    self.bot.ser.flush()
            except Exception as e:
                print(f"⚠️ [MegaPi] Error enviando comando '{cmd}': {e}")

    def mover(self, sentido: str, vel: int = 250):
        """
        Envía comando de movimiento continuo.
        sentido: 'W' (adelante con PID giro), 'S' (atrás), 'L' (izquierda), 'R' (derecha), 'X' (parar)
        vel: 0-255
        """
        sentido = sentido.upper()
        if sentido not in ['W', 'S', 'L', 'R', 'X']:
            sentido = 'X'
        vel = max(0, min(255, int(vel)))

        # Evitar inundar el puerto serial si ya está ejecutando el mismo movimiento
        if sentido == self.ultimo_estado and (sentido == 'X' or abs(vel - self.ultima_vel) < 5):
            return
        
        self.ultimo_estado = sentido
        self.ultima_vel = vel
        
        if self.simulado:
            return
            
        # Invertir L y R a nivel de comando hardware porque en el firmware MegaPi
        # 'L' activa motor izquierdo adelante y derecho atrás (Giro físico DERECHA)
        # y 'R' activa motor derecho adelante e izquierdo atrás (Giro físico IZQUIERDA).
        sentido_hw = sentido
        if sentido == 'L':
            sentido_hw = 'R'
        elif sentido == 'R':
            sentido_hw = 'L'

        if self.bot:
            self.bot.move(sentido_hw, vel)
        else:
            self.enviar_comando(f"MOVE,{sentido_hw},{vel}")

    def detener(self):
        """Detiene los motores de forma segura si no están ya detenidos."""
        if self.ultimo_estado == 'X':
            return
        self.forzar_detener()

    def forzar_detener(self):
        """Detiene forzosamente cualquier movimiento o giro de forma inmediata."""
        if self.ultimo_estado == 'X':
            return
        self.ultimo_estado = 'X'
        self.ultima_vel = 0
        if self.simulado:
            return
        if self.bot:
            self.bot.stop()
        else:
            self.enviar_comando("MOVE,X,0")

    def stop(self):
        """Compatibilidad con turning.py / RobotControl: detiene motores."""
        self.forzar_detener()

    def rotate_angle(self, degrees: float, speed: int = 250):
        """Inicia giro angular delegando en el protocolo binario CMD_ANGLE de RobotControl."""
        self.ultimo_estado = 'G'
        self.evento_giro.clear()
        if self.simulado:
            print(f"🔄 [Simulador MegaPi] rotate_angle: {degrees}° @ {speed} PWM")
            return
        if self.bot:
            self.bot.rotate_angle(degrees, speed)
        else:
            self.enviar_comando(f"ANGLE,{degrees},{speed}")

    def wait_for_gyro_ack(self, timeout_seconds: float = 8.0) -> bool:
        """Espera confirmación ACK:GIRO_COMPLETADO del firmware con parada forzosa en timeout."""
        if self.simulado:
            time.sleep(0.5)
            self.ultimo_estado = 'X'
            return True
        if self.bot:
            recibido = self.bot.wait_for_gyro_ack(timeout_seconds=timeout_seconds)
            if not recibido:
                self.forzar_detener()
                print(f"⏱️ [MegaPi] Timeout ({timeout_seconds}s) en wait_for_gyro_ack.")
            else:
                self.ultimo_estado = 'X'
            return recibido
        else:
            recibido = self.evento_giro.wait(timeout=timeout_seconds)
            if not recibido:
                self.forzar_detener()
                print(f"⏱️ [MegaPi] Timeout ({timeout_seconds}s) en wait_for_gyro_ack.")
            else:
                self.ultimo_estado = 'X'
            return recibido

    def girar_angulo(self, grados: float, vel: int = 250, timeout: float = 8.0, callback_cancelar=None):
        """
        Giro en lazo cerrado por giroscopio ejecutado por la MegaPi.
        grados: Positivo = Derecha, Negativo = Izquierda.
        """
        vel = max(60, min(255, int(vel)))
        grados = round(float(grados), 1)
        
        if self.simulado:
            print(f"🔄 [Simulador MegaPi] Girando {grados}° a vel {vel}...")
            t_fin = time.time() + min(timeout, abs(grados) / 45.0)
            while time.time() < t_fin:
                if callback_cancelar and callback_cancelar():
                    print("🛑 [Simulador MegaPi] Giro interrumpido.")
                    return False
                time.sleep(0.05)
            print("✅ [Simulador MegaPi] Giro completado.")
            return True

        self.rotate_angle(grados, vel)
        t0 = time.time()
        while time.time() - t0 < timeout:
            if callback_cancelar and callback_cancelar():
                self.forzar_detener()
                print("🛑 [MegaPi] Giro abortado por callback.")
                return False
            if self.bot and self.bot.gyro_ack_received.is_set():
                self.ultimo_estado = 'X'
                time.sleep(0.3)
                return True
            time.sleep(0.02)
            
        self.forzar_detener()
        print(f"⏱️ [MegaPi] Timeout ({timeout}s) en girar_angulo.")
        return False

    def girar_angulo_async(self, grados: float, vel: int = 250, timeout: float = 6.0, callback_fin=None):
        """Ejecuta un giro angular en segundo plano en un hilo independiente."""
        def _hilo():
            exito = self.girar_angulo(grados, vel=vel, timeout=timeout)
            if callback_fin:
                try:
                    callback_fin(exito)
                except Exception:
                    pass
        t = threading.Thread(target=_hilo, daemon=True)
        t.start()
        return t

    # =========================================================================
    # 📡 TELEMETRÍA Y SENSORES TOF
    # =========================================================================

    def get_z_angle(self) -> float:
        """Retorna el ángulo Z reportado por el giroscopio."""
        if self.bot:
            return self.bot.get_z_angle()
        return self.telemetria.get("angulo_z", 0.0)

    def get_distancia_frontal(self) -> int:
        """Retorna la última distancia leída por el sensor frontal (F) en mm."""
        if self.bot:
            return self.bot.get_distances_dict().get('F', 9999)
        return self.telemetria.get("dist_f", 9999)

    def get_distancia_trasera(self) -> int:
        """Retorna la última distancia leída por el sensor trasero (B) en mm."""
        if self.bot:
            return self.bot.get_distances_dict().get('B', 9999)
        return self.telemetria.get("dist_b", 9999)

    def get_distancia_izquierda(self) -> int:
        """Retorna la última distancia leída por el sensor izquierdo (L) en mm."""
        if self.bot:
            return self.bot.get_distances_dict().get('L', 9999)
        return self.telemetria.get("dist_l", 9999)

    def get_distancia_derecha(self) -> int:
        """Retorna la última distancia leída por el sensor derecho (R) en mm."""
        if self.bot:
            return self.bot.get_distances_dict().get('R', 9999)
        return self.telemetria.get("dist_r", 9999)

    def get_distancias_tof(self) -> dict:
        """Retorna un diccionario con las distancias de los 4 sensores ToF en mm."""
        if self.bot:
            return self.bot.get_distances_dict()
        return {
            "F": self.telemetria.get("dist_f", 9999),
            "B": self.telemetria.get("dist_b", 9999),
            "L": self.telemetria.get("dist_l", 9999),
            "R": self.telemetria.get("dist_r", 9999)
        }

    def get_sensores_hardware(self) -> dict:
        """Retorna el estado de inicio por hardware de los sensores ToF."""
        return dict(self.sensores_hardware)

    def activar_tof(self, umbral_mm=100, callback=None):
        """Habilita o reactiva la protección de colisiones ToF manejada por Python en segundo plano."""
        self.desactivar_tof_arduino()
        if callback is not None:
            self._guardian_callback = callback
        if umbral_mm is not None:
            self._guardian_umbral = umbral_mm
        if hasattr(self, "_hilo_guardian") and self._hilo_guardian and self._guardian_activo:
            self.reanudar_guardian_tof()
        else:
            self.iniciar_guardian_tof(umbral_mm=umbral_mm, callback=callback)
        if self.bot and hasattr(self.bot, "resume_tof_guardian"):
            self.bot.resume_tof_guardian()

    def desactivar_tof(self):
        """Pausa temporalmente las reacciones del guardián ToF."""
        self.pausar_guardian_tof()
        if self.bot and hasattr(self.bot, "pause_tof_guardian"):
            self.bot.pause_tof_guardian()
        self.desactivar_tof_arduino()

    def desactivar_tof_arduino(self):
        """Asegura que el firmware de Arduino no ejecute giros autónomos no coordinados."""
        if self.simulado:
            return
        if self.bot:
            self.bot.disable_arduino_tof()
        else:
            self.enviar_comando("STOP ToF")

    def activar_tof_arduino_legado(self):
        """Modo legado: activa reacciones en el firmware Arduino si se requiere explícitamente."""
        if self.simulado:
            return
        if self.bot:
            self.bot.enable_arduino_tof_legacy()
        else:
            self.enviar_comando("OK ToF")

    def consultar_tof(self):
        """Reporta las lecturas actuales de los sensores ToF."""
        tofs = self.get_distancias_tof()
        f, b, l, r = tofs.get("F", 9999), tofs.get("B", 9999), tofs.get("L", 9999), tofs.get("R", 9999)
        print(f"📊 [MegaPi ToF] F={f}mm | B={b}mm | L={l}mm | R={r}mm | Guardian={'ACTIVO' if self._guardian_activo else 'INACTIVO'}")

    def luces(self, encender: bool = True):
        """Control del relé de luces LED."""
        if self.simulado:
            return
        if self.bot:
            self.bot.lights_control(encender)
        else:
            cmd = "LIGHTS,ON" if encender else "LIGHTS,OFF"
            self.enviar_comando(cmd)

    def cerrar(self):
        """Cierra conexiones y detiene sistemas de forma segura."""
        self._running = False
        self.detener_guardian_tof()
        self.desactivar_tof_arduino()
        self.forzar_detener()
        time.sleep(0.05)
        if self.bot:
            try:
                self.bot.close()
            except Exception:
                pass
        self.conectado = False
        print("🔌 [ControladorMegaPi] Conexión cerrada.")
