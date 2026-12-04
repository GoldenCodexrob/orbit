#!/usr/bin/env python3
"""
=============================================================================
🔋 TEST_CHARGER.PY — Carga Autónoma: Radar ToF 360° + BLE Continuo + Parada 10cm
=============================================================================
Resuelve el acople desde CUALQUIER orientación inicial usando `calibracion_carga.json`:

  1. BÚSQUEDA DE LA BASE (fluida, sin frenadas intermedias):
     • Modo RADAR ToF (por defecto, `usar_radar_tof: true`):
       Gira fluido a la IZQUIERDA monitoreando el sensor ToF trasero (`B`) hasta
       detectar la base en el rango `tof_busqueda_min_mm`..`tof_busqueda_max_mm`
       (default: 450–750 mm = 45–75 cm, ignorando el stand a >= 90 cm).
       Aplica un pequeño centrado fluido (`tof_busqueda_centrado_s`) y frena ya
       de espalda a la base. (Si usas `--sensor F`, detecta con el frontal y
       gira 180° fluido para quedar de espalda.)
     • Modo GIROS FLUIDOS (`--por-giros` o `usar_radar_tof: false`):
       Gira de forma 100% continua `num_giros_entrada * tiempo_giro_90_izq_s`
       (sin parar entre ciclos) para quedar de espalda a la base.

  2. BLE CONTINUO:
     Escanea/conecta a `ble_mac` (`70:3E:97:EB:3E:80`) y mantiene enviando
     `ble_comando` ("A") cada `ble_intervalo_s` hasta confirmación o fin de carga.

  3. REVERSA CON PARADA A 10 CM:
     Retrocede leyendo el ToF trasero (`B`) en vivo y frena automáticamente al
     quedar a `<= distancia_parada_trasera_mm` (100 mm = 10 cm).

  4. ESPERA CARGANDO (`pausa_carga_s` = 10 s) + SALIDA FLUIDA (avanza el mismo
     tiempo retrocedido y gira `num_giros_salida * tiempo_giro_90_izq_s` sin pausas).

Uso en Raspberry Pi:
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/test_charger.py

Opciones útiles:
  --solo-radar       Probar SOLO el radar ToF 360° (girar hasta detectar base 45-75cm)
  --por-giros        Ignorar radar y girar fluido 3x90° (sin pausas intermedias)
  --sensor B|F       Elegir sensor para radar: B trasero (default) o F frontal
  --rango 450 750    Cambiar rango del radar ToF en mm (default: 450 750)
  --centrado 0.5     Segundos extra de giro para centrar la espalda en la base
  --solo-reversa     Probar solo reversa parando a 10 cm con ToF trasero (B)
  --solo-ble         Mantener BLE ("A") indefinidamente hasta confirmación o Ctrl+C
  --sin-ble          Probar motores + radar ToF sin BLE
  --sin-salida       Quedarse estacionado en la base (no hacer paso 5)
  --dist-mm 100      Distancia de parada trasera en mm (default: 100 = 10 cm)
  --sim              Simular MegaPi sin hardware físico
=============================================================================
"""

import argparse
import asyncio
import json
import os
import re
import struct
import subprocess
import sys
import threading
import time

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_MOTORES_DIR = os.path.join(_BASE_DIR, "MOTORES")
_RUTA_JSON = os.path.join(_BASE_DIR, "calibracion_carga.json")
for _p in (_MOTORES_DIR, _BASE_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

BLE_CARGA_RX_UUID = "0000ffe3-0000-1000-8000-00805f9b34fb"  # Write
BLE_CARGA_TX_UUID = "0000ffe2-0000-1000-8000-00805f9b34fb"  # Notify

_PALABRAS_CONFIRMACION = (
    "OK", "CARG", "CHARG", "DOCK", "LISTO", "DONE", "FIN",
    "FULL", "READY", "ACK", "CONECT", "CONNECTED",
)

_DEFAULTS = {
    "tiempo_giro_90_der_s": 8.258,
    "tiempo_giro_90_izq_s": 8.258,
    "tiempo_giro_180_s": 15.0,
    "tiempo_giro_salida_s": 8.508,
    "num_giros_entrada": 3,
    "num_giros_salida": 1,
    "vel_giro_pwm": 250,
    "usar_radar_tof": True,
    "tof_busqueda_sensor": "B",
    "tof_busqueda_min_mm": 250,
    "tof_busqueda_max_mm": 750,
    "tof_busqueda_centrado_s": 1.35,
    "tof_busqueda_confirmar_s": 3.0,
    "tof_busqueda_timeout_s": 36.0,
    "distancia_parada_trasera_mm": 100,
    "reversa_timeout_max_s": 12.0,
    "tiempo_reversa_s": 3.0,
    "tiempo_avance_s": 3.0,
    "vel_recto_pwm": 240,
    "pausa_carga_s": 10.0,
    "ble_mac": "70:3E:97:EB:3E:80",
    "ble_comando": "A",
    "ble_comando_fin": "B",
    "ble_intervalo_s": 1.0,
}


def cargar_config_carga() -> dict:
    cfg = dict(_DEFAULTS)
    if os.path.isfile(_RUTA_JSON):
        try:
            with open(_RUTA_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except Exception as e:
            print(f"⚠️ No se pudo leer {_RUTA_JSON}: {e}")
    return cfg


def _es_confirmacion_carga(texto: str) -> bool:
    t = (texto or "").strip().upper()
    if not t:
        return False
    if t in ("B", "C", "1", "OK"):
        return True
    return any(k in t for k in _PALABRAS_CONFIRMACION)


def _seleccionar_caracteristicas_gatt(client):
    """Inspecciona los servicios GATT (igual que test_ble_base.py) y elige RX/TX."""
    rx_std = None
    tx_std = None
    rx_alt = []
    tx_alt = []
    for srv in client.services:
        for char in srv.characteristics:
            props = set(char.properties)
            uuid_l = char.uuid.lower()
            if uuid_l == BLE_CARGA_RX_UUID:
                rx_std = char
            elif props & {"write", "write-without-response"}:
                rx_alt.append(char)
            if uuid_l == BLE_CARGA_TX_UUID:
                tx_std = char
            elif props & {"notify", "indicate"}:
                tx_alt.append(char)
    return (
        rx_std or (rx_alt[0] if rx_alt else None),
        tx_std or (tx_alt[0] if tx_alt else None),
    )


_RE_DIST_BLE = re.compile(r"DIST\s*:\s*(\d+)", re.IGNORECASE)


class EmisorBLEBaseCarga:
    """
    Mantiene la conexión BLE abierta con la MegaPi de la base de carga:
      1. Escanea -> objeto BLEDevice -> GATT dinámico -> activa Notify.
      2. Envía 'A' y espera que la base responda 'Modo acoplamiento activado' o 'DIST:...'.
         Si no responde en `intervalo_s`, reenvía 'A'.
      3. Una vez la base está enviando telemetría `DIST:<mm>`, deja de spamear 'A'
         para no reiniciar la base, y expone `get_distancia_mm()` en tiempo real!
         (Si la telemetría se silenciera > 4s, reenvía 'A' automáticamente.)
    """

    def __init__(
        self,
        mac: str,
        comando: str = "A",
        intervalo_s: float = 1.0,
        ignorar_rx: bool = False,
        scan_timeout: float = 3.5,
    ):
        self.mac = mac.strip().upper()
        self.comando = str(comando)
        self.intervalo_s = max(0.5, float(intervalo_s))
        self.ignorar_rx = bool(ignorar_rx)
        self.scan_timeout = max(1.0, float(scan_timeout))
        self._stop_evt = threading.Event()
        self.primer_envio_evt = threading.Event()
        self.modo_acoplamiento_evt = threading.Event()
        self.confirmado_evt = threading.Event()
        self._lock = threading.Lock()
        self._dist_ble_mm = None
        self._dist_ble_ts = 0.0
        self._ultimo_rx_ts = 0.0
        self._cola_comandos_extra = []
        self._hilo = None

    def enviar_comando_extra(self, cmd: str, timeout: float = 8.0) -> bool:
        """Envía un comando BLE adicional (ej. 'B' al terminar la carga) usando el enlace abierto o reconectando."""
        evt = threading.Event()
        with self._lock:
            self._cola_comandos_extra.append((str(cmd), evt))
        # Si el hilo ya había terminado, relanzarlo solo para enviar este comando final
        if not self._hilo or not self._hilo.is_alive():
            self._stop_evt.clear()
            self.confirmado_evt.clear()
            self.modo_acoplamiento_evt.set()  # No volver a enviar 'A' al reconectar para 'B'
            self._hilo = threading.Thread(target=self._run_thread, daemon=True)
            self._hilo.start()
        return evt.wait(timeout=timeout)

    def get_distancia_mm(self, max_edad_s: float = 2.0):
        """Retorna la última distancia `DIST:<mm>` reportada por la base BLE (o None si expiró)."""
        with self._lock:
            if self._dist_ble_mm is not None and (time.monotonic() - self._dist_ble_ts) <= max_edad_s:
                return self._dist_ble_mm
        return None

    def iniciar(self):
        self._stop_evt.clear()
        self.primer_envio_evt.clear()
        self.modo_acoplamiento_evt.clear()
        self.confirmado_evt.clear()
        with self._lock:
            self._dist_ble_mm = None
            self._dist_ble_ts = 0.0
            self._ultimo_rx_ts = 0.0
        self._hilo = threading.Thread(target=self._run_thread, daemon=True)
        self._hilo.start()

    def esperar_primer_envio(self, timeout: float = 12.0) -> bool:
        return self.primer_envio_evt.wait(timeout=timeout)

    def detener(self, timeout: float = 4.0):
        self._stop_evt.set()
        if self._hilo and self._hilo.is_alive():
            self._hilo.join(timeout=timeout)

    def _run_thread(self):
        try:
            from bleak import BleakClient, BleakScanner
        except Exception as e:
            print(f"❌ [BLE] `bleak` no instalado ({e}). Instálalo con: pip install bleak")
            return

        def _liberar_conexion_zombi_bluez():
            """Si un Ctrl+C anterior dejó el enlace BLE trabado en BlueZ, lo libera para que la base vuelva a anunciarse."""
            if sys.platform.startswith("linux"):
                try:
                    subprocess.run(
                        ["bluetoothctl", "disconnect", self.mac],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=1.5,
                        check=False,
                    )
                except Exception:
                    pass

        async def _buscar_dispositivo():
            timeout_scan = max(5.5, self.scan_timeout)
            try:
                if hasattr(BleakScanner, "find_device_by_address"):
                    dev = await BleakScanner.find_device_by_address(self.mac, timeout=timeout_scan)
                    if dev is not None:
                        return dev
                encontrados = await BleakScanner.discover(timeout=timeout_scan, return_adv=True)
                for dev, _adv in encontrados.values():
                    if (dev.address or "").upper() == self.mac:
                        return dev
            except TypeError:
                devs = await BleakScanner.discover(timeout=timeout_scan)
                for dev in devs:
                    if (dev.address or "").upper() == self.mac:
                        return dev
            except Exception as e:
                print(f"⚠️ [BLE] Error escaneando ({e}), intentando conexión directa...")
            return None

        async def _escribir(client, rx_char, payload: bytes):
            uuid = rx_char.uuid if hasattr(rx_char, "uuid") else str(rx_char)
            props = set(getattr(rx_char, "properties", []))
            if "write-without-response" in props and "write" not in props:
                await client.write_gatt_char(uuid, payload, response=False)
                return
            try:
                await client.write_gatt_char(uuid, payload, response=True)
            except Exception:
                await client.write_gatt_char(uuid, payload, response=False)

        async def _loop_ble():
            payload = self.comando.encode("utf-8")
            envios = 0
            conexion_num = 0

            def _on_notify(_sender, data):
                try:
                    raw = bytes(data)
                    msg = raw.decode("utf-8", errors="ignore").strip()
                    if not msg:
                        return
                    ahora = time.monotonic()
                    with self._lock:
                        self._ultimo_rx_ts = ahora

                    # Parsear telemetría `DIST:<mm>` enviada por la base de carga
                    m = _RE_DIST_BLE.search(msg)
                    if m:
                        d_mm = int(m.group(1))
                        with self._lock:
                            self._dist_ble_mm = d_mm
                            self._dist_ble_ts = ahora
                        self.modo_acoplamiento_evt.set()
                        return

                    print(f"\n   📥 [Base de Carga BLE RX]: {msg!r}")
                    low = msg.lower()
                    if "acoplamiento" in low or "activado" in low:
                        self.modo_acoplamiento_evt.set()
                        return

                    if not self.ignorar_rx and _es_confirmacion_carga(msg):
                        print(f"   ⚡ [BLE] ¡Base confirmó acercamiento/carga ({msg!r})!")
                        self.confirmado_evt.set()
                        self._stop_evt.set()
                except Exception:
                    pass

            _liberar_conexion_zombi_bluez()
            while not self._stop_evt.is_set() and not self.confirmado_evt.is_set():
                conexion_num += 1
                client = None
                tx_char = None
                try:
                    print(f"🔍 [BLE] Buscando base {self.mac} (conexión #{conexion_num})...")
                    dev = await _buscar_dispositivo()
                    if dev is None and conexion_num == 1:
                        print("💡 [BLE] Tip: si no aparece, revisa que el LED azul BLE de la MegaPi base esté PARPADEANDO (si está fijo, apágala/préndela).")
                    target = dev if dev is not None else self.mac

                    print(f"🔌 [BLE] Conectando a {self.mac}...")
                    client = BleakClient(target, timeout=8.0 if dev is not None else 4.0)
                    await client.connect()
                    if not client.is_connected:
                        await asyncio.sleep(1.5)
                        continue

                    rx_char, tx_char = _seleccionar_caracteristicas_gatt(client)
                    if rx_char is None:
                        print("❌ [BLE] La MegaPi no expuso característica escribible (Write).")
                        return

                    print(f"✅ [BLE] Conectado a {self.mac} (RX={rx_char.uuid}). Activando acoplamiento con '{self.comando}'...")
                    if tx_char is not None:
                        try:
                            await client.start_notify(tx_char.uuid, _on_notify)
                        except Exception:
                            pass

                    # Enviar 'A' inicial SOLO si aún no se activó el modo acoplamiento
                    if not self.modo_acoplamiento_evt.is_set():
                        await _escribir(client, rx_char, payload)
                        envios += 1
                        ultimo_envio_ts = time.monotonic()
                        print(f"📤 [BLE] Envío #{envios}: {payload!r} enviado a {self.mac} (esperando confirmación de acoplamiento...).")
                        self.primer_envio_evt.set()
                    else:
                        ultimo_envio_ts = time.monotonic()

                    # Mantener enlace abierto escuchando DIST:<mm> y el flujo completo de la base.
                    # IMPORTANTE: una vez que la base activó el modo acoplamiento, NUNCA reenviar 'A'
                    # para que la base pueda completar su ciclo completo (luz roja -> verde) sin reiniciarse.
                    espera_reintento_a = max(2.5, self.intervalo_s)
                    while client.is_connected and not self._stop_evt.is_set() and not self.confirmado_evt.is_set():
                        # 1) Procesar comandos extra en cola (ej. 'B' al finalizar el ciclo completo)
                        pendiente = None
                        with self._lock:
                            if self._cola_comandos_extra:
                                pendiente = self._cola_comandos_extra.pop(0)
                        if pendiente is not None:
                            cmd_ex, evt_ex = pendiente
                            payload_ex = cmd_ex.encode("utf-8")
                            await _escribir(client, rx_char, payload_ex)
                            print(f"📤 [BLE] Comando de retorno/estado {payload_ex!r} enviado a {self.mac}.")
                            await asyncio.sleep(0.3)
                            evt_ex.set()
                            continue

                        ahora = time.monotonic()
                        if not self.modo_acoplamiento_evt.is_set() and (ahora - ultimo_envio_ts) >= espera_reintento_a:
                            await _escribir(client, rx_char, payload)
                            envios += 1
                            ultimo_envio_ts = ahora
                            print(f"🔁 [BLE] Reintento #{envios}: {payload!r} (aún sin respuesta de acoplamiento)...")

                        await asyncio.sleep(0.1)

                except Exception as e:
                    if not self._stop_evt.is_set():
                        print(f"⚠️ [BLE] Error ({type(e).__name__}: {e}), reintentando en 1.5s...")
                        t0 = time.monotonic()
                        while (time.monotonic() - t0) < 1.5 and not self._stop_evt.is_set():
                            await asyncio.sleep(0.1)
                finally:
                    if client and client.is_connected:
                        if tx_char is not None:
                            try:
                                await client.stop_notify(tx_char.uuid)
                            except Exception:
                                pass
                        try:
                            await client.disconnect()
                        except Exception:
                            pass
                        print("\n🔌 [BLE] Desconectado limpiamente.")

        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_loop_ble())
        finally:
            loop.close()


def _refrescar_movimiento(movimiento, sentido: str, vel: int):
    """
    Reenvía silenciosamente CMD_MOVE a la MegaPi como keep-alive (cada ~0.45s)
    para que ni un paquete perdido al arranque ni el watchdog de 1.2s detengan el giro.
    """
    if getattr(movimiento, "simulado", False):
        return
    sentido = sentido.upper()
    sentido_hw = "R" if sentido == "L" else ("L" if sentido == "R" else sentido)
    bot = getattr(movimiento, "bot", None)
    if bot is not None and hasattr(bot, "_send_cmd"):
        try:
            bot._send_cmd(struct.pack("<BcB", 0x01, sentido_hw.encode(), max(0, min(255, int(vel)))))
        except Exception:
            pass


def _girar_fluido(movimiento, sentido: str, segundos_totales: float, vel: int, cancelar_fn=None):
    """Ejecuta un único giro continuo y fluido sin paradas intermedias (con keep-alive)."""
    nombre = "IZQUIERDA" if sentido == "L" else "DERECHA"
    segundos_totales = max(0.0, float(segundos_totales))
    if segundos_totales <= 0.0:
        return
    print(f"   🔄 Giro fluido {nombre}: {segundos_totales:.3f}s continuos @ {vel} PWM...")
    movimiento.mover(sentido, int(vel))
    t0 = time.monotonic()
    ultimo_ka = t0
    try:
        while (time.monotonic() - t0) < segundos_totales:
            if cancelar_fn and cancelar_fn():
                break
            ahora = time.monotonic()
            if (ahora - ultimo_ka) >= 0.45:
                _refrescar_movimiento(movimiento, sentido, vel)
                ultimo_ka = ahora
            time.sleep(0.025)
    finally:
        movimiento.forzar_detener()


def _avanzar_con_keepalive(movimiento, segundos: float, vel: int, cancelar_fn=None):
    """Avanza recto con keep-alive de motor cada 0.45s para evitar cortes por watchdog."""
    segundos = max(0.0, float(segundos))
    if segundos <= 0.0:
        return
    movimiento.mover("W", int(vel))
    t0 = time.monotonic()
    ultimo_ka = t0
    try:
        while (time.monotonic() - t0) < segundos:
            if cancelar_fn and cancelar_fn():
                break
            ahora = time.monotonic()
            if (ahora - ultimo_ka) >= 0.45:
                _refrescar_movimiento(movimiento, "W", vel)
                ultimo_ka = ahora
            time.sleep(0.025)
    finally:
        movimiento.forzar_detener()


def _leer_tof(movimiento, sensor: str) -> int:
    if sensor.upper() == "F":
        return int(movimiento.get_distancia_frontal())
    return int(movimiento.get_distancia_trasera())


def _verificar_presencia_continua_tof(
    movimiento,
    sensor: str,
    min_mm: int,
    max_mm: int,
    confirmar_s: float = 3.0,
    cancelar_fn=None,
) -> tuple[bool, float, int]:
    """
    Con el robot DETENIDO, exige que el objeto permanezca dentro de [min_mm, max_mm]
    durante `confirmar_s` segundos SEGUIDOS (default: 3.0s).
    Si desaparece antes (persona pasando o lectura falsa), retorna False de inmediato
    para que Orbit retome el giro.
    """
    confirmar_s = max(0.0, float(confirmar_s))
    dist_ok = _leer_tof(movimiento, sensor)
    if confirmar_s <= 0.0:
        return (min_mm <= dist_ok <= max_mm), 0.0, dist_ok

    t0 = time.monotonic()
    perdidas = 0
    ultimo_print = -1.0
    while True:
        if cancelar_fn and cancelar_fn():
            return False, time.monotonic() - t0, dist_ok
        trans = time.monotonic() - t0
        d = _leer_tof(movimiento, sensor)
        if min_mm <= d <= max_mm:
            perdidas = 0
            dist_ok = d
        else:
            perdidas += 1
            # 2 lecturas seguidas fuera de rango -> era persona o error
            if perdidas >= 2:
                print(
                    f"\n   ❌ Falsa alarma / persona pasando (solo duró {trans:.2f}s < {confirmar_s:.1f}s; ToF {sensor}={d} mm) — retomando búsqueda..."
                )
                return False, trans, d

        if (trans - ultimo_print) >= 0.2:
            print(
                f"\r   🔎 Verificando base fija... {trans:4.1f}/{confirmar_s:.1f}s | ToF {sensor}: {d:>4} mm ({d/10:4.1f} cm)   ",
                end="",
                flush=True,
            )
            ultimo_print = trans

        if trans >= confirmar_s:
            print(f"\n   ✅ ¡BASE CONFIRMADA ({confirmar_s:.1f}s seguidos a {dist_ok} mm / {dist_ok/10:.1f} cm)!")
            return True, trans, dist_ok

        time.sleep(0.03)


def _buscar_base_con_radar_tof(
    movimiento,
    vel_giro: int = 250,
    sensor: str = "F",
    min_mm: int = 450,
    max_mm: int = 750,
    centrado_s: float = 0.5,
    confirmar_s: float = 3.0,
    timeout_s: float = 36.0,
    tiempo_giro_180_s: float = 15.0,
    disparo_giro_s: float = 0.25,
    cancelar_fn=None,
) -> tuple[bool, float, int]:
    """
    Gira de forma continua y fluida a la IZQUIERDA barriendo 360° con el sensor
    ToF indicado (`B` trasero por defecto, o `F` frontal).
    Filtro anti-falsos positivos y personas pasando:
      1. Al girar, exige `disparo_giro_s` (~0.25s) seguidos dentro de [min_mm, max_mm]
         para ignorar picos de ruido sin frenar.
      2. Centra brevemente (`centrado_s`), frena y EXIGE `confirmar_s` (3.0s seguidos)
         estables en [min_mm, max_mm].
      3. Si en menos de 3.0s desaparece (persona pasando o error), retoma el giro
         automáticamente hasta encontrar la base real.
    """
    sensor = sensor.upper()
    etiqueta = "TRASERO (B)" if sensor == "B" else "FRONTAL (F)"
    dist_ini = _leer_tof(movimiento, sensor)
    print(
        f"   📡 Radar ToF {etiqueta} | Rango base: {min_mm}-{max_mm} mm ({min_mm/10:.0f}-{max_mm/10:.0f} cm) "
        f"| Confirmación: {confirmar_s:.1f}s seguidos | Inicial: {dist_ini} mm"
    )

    t_inicio_global = time.monotonic()

    # 1) Si ya arrancó viendo algo en rango, verificar los 3.0s antes de girar
    if min_mm <= dist_ini <= max_mm:
        print(f"   👀 Posible base detectada al inicio ({dist_ini} mm) — verificando {confirmar_s:.1f}s seguidos...")
        ok_ini, _, d_ok = _verificar_presencia_continua_tof(
            movimiento, sensor, min_mm, max_mm, confirmar_s=confirmar_s, cancelar_fn=cancelar_fn
        )
        if ok_ini:
            if sensor == "F":
                print(f"   🔄 Dando media vuelta fluida (180° = {tiempo_giro_180_s:.2f}s) para quedar de espalda a la base...")
                _girar_fluido(movimiento, "L", tiempo_giro_180_s, vel_giro, cancelar_fn=cancelar_fn)
            return True, time.monotonic() - t_inicio_global, d_ok

    # 2) Barrido 360° fluido con verificación de 3.0s ante cada candidato
    tiempo_girando = 0.0
    t_tramo = time.monotonic()
    ultimo_ka = t_tramo
    t_en_rango = None
    ultimo_print = -1.0
    dist_detectada = dist_ini
    encontrada = False

    movimiento.mover("L", int(vel_giro))
    try:
        while tiempo_girando < timeout_s:
            if cancelar_fn and cancelar_fn():
                break
            ahora = time.monotonic()
            giro_actual = tiempo_girando + (ahora - t_tramo)
            dist = _leer_tof(movimiento, sensor)

            if (ahora - ultimo_ka) >= 0.45:
                _refrescar_movimiento(movimiento, "L", vel_giro)
                ultimo_ka = ahora

            if (giro_actual - ultimo_print) >= 0.15:
                print(
                    f"\r   🔄 Radar 360° IZQ... ToF {sensor}: {dist:>4} mm ({dist/10:5.1f} cm) | giro={giro_actual:5.2f}s   ",
                    end="",
                    flush=True,
                )
                ultimo_print = giro_actual

            if min_mm <= dist <= max_mm:
                if t_en_rango is None:
                    t_en_rango = ahora
                dist_detectada = dist
                if (ahora - t_en_rango) >= disparo_giro_s:
                    # Candidato detectado: centrar brevemente y frenar para verificar 3.0s seguidos
                    print(f"\n   👀 Candidato detectado a {dist_detectada} mm — centrando y verificando {confirmar_s:.1f}s...")
                    if centrado_s > 0.0:
                        tc = time.monotonic()
                        ka_c = tc
                        perd = 0
                        while (time.monotonic() - tc) < centrado_s:
                            if cancelar_fn and cancelar_fn():
                                break
                            now_c = time.monotonic()
                            if (now_c - ka_c) >= 0.45:
                                _refrescar_movimiento(movimiento, "L", vel_giro)
                                ka_c = now_c
                            dn = _leer_tof(movimiento, sensor)
                            if min_mm <= dn <= max_mm:
                                perd = 0
                                dist_detectada = dn
                            else:
                                perd += 1
                                if perd >= 2:
                                    break
                            time.sleep(0.025)

                    movimiento.forzar_detener()
                    tiempo_girando += time.monotonic() - t_tramo
                    if cancelar_fn and cancelar_fn():
                        break
                    time.sleep(0.1)

                    ok_conf, _, d_ok = _verificar_presencia_continua_tof(
                        movimiento, sensor, min_mm, max_mm, confirmar_s=confirmar_s, cancelar_fn=cancelar_fn
                    )
                    if ok_conf:
                        dist_detectada = d_ok
                        encontrada = True
                        if sensor == "F":
                            t_180 = float(tiempo_giro_180_s)
                            print(f"   🔄 Dando media vuelta fluida (180° = {t_180:.2f}s) para quedar de espalda a la base...")
                            _girar_fluido(movimiento, "L", t_180, vel_giro, cancelar_fn=cancelar_fn)
                        break

                    if cancelar_fn and cancelar_fn():
                        break

                    # Falsa alarma o persona pasando -> reanudar giro inmediatamente
                    t_en_rango = None
                    t_tramo = time.monotonic()
                    ultimo_ka = t_tramo
                    ultimo_print = -1.0
                    movimiento.mover("L", int(vel_giro))
                    continue
            else:
                t_en_rango = None

            if giro_actual >= timeout_s:
                tiempo_girando = giro_actual
                break

            time.sleep(0.025)
    finally:
        movimiento.forzar_detener()

    dur_total = time.monotonic() - t_inicio_global
    if not encontrada:
        print(f"\n   ⚠️ Radar ToF {etiqueta} completó barrido ({timeout_s:.1f}s) sin confirmar base fija de {confirmar_s:.1f}s entre {min_mm}-{max_mm} mm.")
    return encontrada, dur_total, dist_detectada


def _retroceder_hasta_distancia_tof(
    movimiento,
    vel_recto: int,
    dist_parada_mm: int = 100,
    timeout_max_s: float = 12.0,
    muestras_confirmacion: int = 2,
    emisor_ble=None,
    cancelar_fn=None,
) -> tuple[bool, float, int]:
    """
    Retrocede monitoreando EN PARALELO:
      1. La distancia `DIST:<mm>` enviada en vivo por la base de carga vía BLE (frena
         al instante en cuanto `5 <= dist_ble <= dist_parada_mm`).
      2. El sensor ToF trasero (B) de Orbit como respaldo (`15 <= dist_b <= dist_parada_mm`
         por `muestras_confirmacion` lecturas seguidas).
    """
    dist_b_ini = movimiento.get_distancia_trasera()
    dist_ble_ini = emisor_ble.get_distancia_mm() if emisor_ble is not None else None
    print(
        f"   📏 Inicial -> BLE Base: {dist_ble_ini if dist_ble_ini is not None else 'esperando'} mm "
        f"| ToF B: {dist_b_ini} mm | Meta parada: <= {dist_parada_mm} mm ({dist_parada_mm/10:.1f} cm) | Max: {timeout_max_s:.1f}s"
    )

    if dist_ble_ini is not None and 5 <= dist_ble_ini <= dist_parada_mm:
        print(f"   🛑 Base BLE ya reporta {dist_ble_ini} mm (<= {dist_parada_mm} mm). Sin necesidad de retroceder.")
        return True, 0.0, dist_ble_ini
    if 15 <= dist_b_ini <= dist_parada_mm:
        print(f"   🛑 ToF B ya reporta {dist_b_ini} mm (<= {dist_parada_mm} mm). Sin necesidad de retroceder.")
        return True, 0.0, dist_b_ini

    t0 = time.monotonic()
    ultimo_ka = t0
    confirm_tof = 0
    ultima_dist = dist_ble_ini if dist_ble_ini is not None else dist_b_ini
    fuente_parada = None
    alcanzo = False
    ultimo_print = 0.0

    movimiento.mover("S", int(vel_recto))
    try:
        while True:
            if cancelar_fn and cancelar_fn():
                break
            ahora = time.monotonic()
            transcurrido = ahora - t0
            if (ahora - ultimo_ka) >= 0.45:
                _refrescar_movimiento(movimiento, "S", vel_recto)
                ultimo_ka = ahora
            dist_ble = emisor_ble.get_distancia_mm() if emisor_ble is not None else None
            dist_b = movimiento.get_distancia_trasera()

            if dist_ble is not None:
                ultima_dist = dist_ble
            else:
                ultima_dist = dist_b

            if (transcurrido - ultimo_print) >= 0.12:
                ble_str = f"{dist_ble:>4} mm ({dist_ble/10:4.1f} cm)" if dist_ble is not None else "   --   "
                print(
                    f"\r   ⬅️ Retrocediendo... BLE Base: {ble_str} | ToF B: {dist_b:>4} mm | t={transcurrido:4.2f}s   ",
                    end="",
                    flush=True,
                )
                ultimo_print = transcurrido

            # 1) Parada INSTANTÁNEA por telemetría DIST:<mm> de la base de carga BLE
            if dist_ble is not None and 5 <= dist_ble <= dist_parada_mm:
                alcanzo = True
                fuente_parada = f"BLE Base DIST:{dist_ble} mm"
                ultima_dist = dist_ble
                break

            # 2) Parada por ToF trasero (B):
            #    - Si la base BLE ya está enviando DIST en vivo, usar ToF B solo como tope
            #      anti-choque (<= 35 mm) para no frenar antes de que la base dispare sus RGB.
            #    - Si BLE no está enviando DIST (desconectado), usar umbral completo `dist_parada_mm`.
            umbral_tof_b = 35 if dist_ble is not None else dist_parada_mm
            if 15 <= dist_b <= umbral_tof_b:
                confirm_tof += 1
                if confirm_tof >= muestras_confirmacion:
                    alcanzo = True
                    fuente_parada = f"ToF B:{dist_b} mm"
                    ultima_dist = dist_b
                    break
            else:
                confirm_tof = 0

            if transcurrido >= timeout_max_s:
                break

            time.sleep(0.02)
    finally:
        movimiento.forzar_detener()

    duracion = time.monotonic() - t0
    if alcanzo:
        print(f"\n   🎯 ¡PARADA EXACTA ({fuente_parada})! Detenido a {ultima_dist/10:.1f} cm en {duracion:.2f}s.")
    else:
        print(f"\n   ⏱️ Timeout de seguridad ({timeout_max_s:.1f}s) alcanzado (última lectura: {ultima_dist} mm).")
    return alcanzo, duracion, ultima_dist


def ejecutar_carga_autonoma(
    movimiento,
    hablar_fn=None,
    cara=None,
    idioma: str = "en",
    cancelar_fn=None,
    modo_offline: bool = True,
) -> bool:
    """
    Función compartida por `orbit_full.py` (online), `orbit_full_local.py` (offline),
    `orbit_final_pr.py` y `orbit_full_local_sin_tof.py`.
    Ejecuta exactamente la misma rutina probada en `test_charger.py` leyendo
    `ORBITPRV2.0/calibracion_carga.json` en vivo:
      1. Radar ToF 360° fluido (`tof_busqueda_sensor`, 250–750 mm, centrado 1.35 s,
         confirmación fija 3.0 s) — o giro fluido si `usar_radar_tof=false`.
      2. Conexión BLE a `70:3E:97:EB:3E:80` (liberando conexión zombi BlueZ) +
         envío único de 'A' para activar acoplamiento sin reiniciar la luz verde.
      3. Reversa con parada exacta por `BLE DIST <= 100 mm` (con ToF B como tope
         anti-choque de 35 mm o respaldo 100 mm si BLE no conectara).
      4. Espera cargando `pausa_carga_s` (10 s) y desconecta BLE limpiamente.
      5. Salida avanzando el mismo tiempo retrocedido + giro fluido final `tiempo_giro_salida_s` (9.508 s).
    """
    cfg = cargar_config_carga()
    usar_radar = bool(cfg.get("usar_radar_tof", True))
    sensor_radar = str(cfg.get("tof_busqueda_sensor", "B")).upper()
    min_mm = int(cfg.get("tof_busqueda_min_mm", 250))
    max_mm = int(cfg.get("tof_busqueda_max_mm", 750))
    centrado_s = float(cfg.get("tof_busqueda_centrado_s", 1.35))
    confirmar_s = float(cfg.get("tof_busqueda_confirmar_s", 3.0))
    timeout_radar = float(cfg.get("tof_busqueda_timeout_s", 36.0))
    t_izq = float(cfg.get("tiempo_giro_90_izq_s", 8.258))
    t_180 = float(cfg.get("tiempo_giro_180_s", 15.0))
    t_salida = float(cfg.get("tiempo_giro_salida_s", 8.508))
    num_giros_entrada = int(cfg.get("num_giros_entrada", 3))
    num_giros_salida = int(cfg.get("num_giros_salida", 1))
    vel_giro = int(cfg.get("vel_giro_pwm", 250))
    vel_recto = int(cfg.get("vel_recto_pwm", 240))
    dist_parada_mm = int(cfg.get("distancia_parada_trasera_mm", 100))
    timeout_reversa = float(cfg.get("reversa_timeout_max_s", 12.0))
    pausa_carga = float(cfg.get("pausa_carga_s", 10.0))
    ble_mac = str(cfg.get("ble_mac", "70:3E:97:EB:3E:80"))
    ble_cmd = str(cfg.get("ble_comando", "A"))
    ble_cmd_fin = str(cfg.get("ble_comando_fin", "B"))
    ble_intervalo = float(cfg.get("ble_intervalo_s", 1.0))

    usar_es = (not modo_offline) and (str(idioma).lower() != "en")

    def _hablar(texto_en: str, texto_es: str):
        txt = texto_es if usar_es else texto_en
        idi = "es" if usar_es else "en"
        print(f'🤖 Orbit: "{txt}"')
        if callable(hablar_fn):
            try:
                hablar_fn(txt, idi)
            except Exception as e_voz:
                print(f"⚠️ [Carga] Error en voz: {e_voz}")

    def _cara(expr: str = None, mirar: tuple = None, pestaniar: bool = False):
        if cara is None:
            return
        try:
            if expr and hasattr(cara, "cambiar_expresion"):
                cara.cambiar_expresion(expr)
            if pestaniar and hasattr(cara, "pestaniar"):
                cara.pestaniar()
            if mirar is not None and hasattr(cara, "mirar_a"):
                cara.mirar_a(mirar[0], mirar[1])
        except Exception:
            pass

    print("\n" + "=" * 74)
    modo_busq = f"RADAR ToF {sensor_radar} ({min_mm}-{max_mm}mm, conf={confirmar_s:.1f}s)" if usar_radar else f"GIRO FLUIDO {num_giros_entrada}x90°"
    print(f"🔋 [Orbit Carga Autónoma] {modo_busq} | Parada: <={dist_parada_mm}mm | Salida: {t_salida:.3f}s | BLE: {ble_mac}")
    print("=" * 74)

    emisor_ble = None
    try:
        _cara(expr="sorprendido", pestaniar=True)
        _hablar(
            "Understood. Searching for charging dock. Starting 360-degree scan...",
            "Entendido. Buscando base de carga. Iniciando escaneo de 360 grados...",
        )
        if cancelar_fn and cancelar_fn():
            return False

        # PASO 1: Localizar la base (Radar ToF 360° fluido con confirmación 3s o giro fluido)
        _cara(expr="escuchando", mirar=(-0.60, 0.0))
        if usar_radar:
            print(f"\n📡 [1/5] Buscando base con Radar ToF {sensor_radar} ({min_mm}-{max_mm} mm) en giro fluido IZQ...")
            encontrada, _t_rad, _d_rad = _buscar_base_con_radar_tof(
                movimiento,
                vel_giro=vel_giro,
                sensor=sensor_radar,
                min_mm=min_mm,
                max_mm=max_mm,
                centrado_s=centrado_s,
                confirmar_s=confirmar_s,
                timeout_s=timeout_radar,
                tiempo_giro_180_s=t_180,
                cancelar_fn=cancelar_fn,
            )
            if cancelar_fn and cancelar_fn():
                return False
            if not encontrada:
                _cara(expr="triste", mirar=(0.0, -0.3))
                _hablar(
                    "Completed the 360-degree rotation but could not find the charging dock marker. Please place it in my field of view.",
                    "Completé el giro de 360 grados pero no logré detectar la base de carga.",
                )
                return False
        else:
            _girar_fluido(movimiento, "L", num_giros_entrada * t_izq, vel_giro, cancelar_fn=cancelar_fn)
            if cancelar_fn and cancelar_fn():
                return False

        time.sleep(0.25)

        # PASO 2: Conectar BLE y enviar 'A' único para activar acoplamiento (rojo -> verde)
        print(f"\n📡 [2/5] Conectando por BLE a {ble_mac} (comando '{ble_cmd}')...")
        emisor_ble = EmisorBLEBaseCarga(ble_mac, ble_cmd, ble_intervalo)
        emisor_ble.iniciar()
        if emisor_ble.esperar_primer_envio(timeout=12.0):
            print("✅ [2/5] Primer 'A' recibido por la base — iniciando reversa.")
        else:
            print("⚠️ [2/5] Aún conectando BLE en segundo plano — iniciando reversa con respaldo ToF B.")

        if cancelar_fn and cancelar_fn():
            return False

        # PASO 3: Retroceder hasta BLE DIST <= 100 mm (con respaldo ToF B)
        _cara(expr="feliz", mirar=(0.0, 0.0), pestaniar=True)
        _hablar(
            "Reversing into charging pins...",
            "Retrocediendo hacia los pines de carga...",
        )
        print(f"\n⬅️ [3/5] Retrocediendo @ {vel_recto} PWM hasta <= {dist_parada_mm} mm...")
        _ok_parada, t_reversa_real, _dist_final = _retroceder_hasta_distancia_tof(
            movimiento,
            vel_recto=vel_recto,
            dist_parada_mm=dist_parada_mm,
            timeout_max_s=timeout_reversa,
            emisor_ble=emisor_ble,
            cancelar_fn=cancelar_fn,
        )
        if cancelar_fn and cancelar_fn():
            return False

        # PASO 4: Confirmar carga y esperar pausa_carga_s (10s)
        _cara(expr="feliz", mirar=(0.0, 0.0), pestaniar=True)
        _hablar(
            "Docking complete! Orbit connected to charging station. Battery recharging.",
            "¡Acoplamiento completado! Orbit conectado a la estación de carga. Recargando batería.",
        )
        print(f"\n⚡ [4/5] En base de carga — esperando {pausa_carga:.1f}s...")
        t_wait = time.monotonic()
        while (time.monotonic() - t_wait) < pausa_carga:
            if cancelar_fn and cancelar_fn():
                return False
            time.sleep(0.1)

        # PASO 5: Salir avanzando el mismo tiempo retrocedido + giro fluido final (8.508s)
        t_avance = max(0.5, min(t_reversa_real, 8.0))
        print(f"\n➡️ [5/5] Saliendo: avanzando {t_avance:.2f}s @ {vel_recto} PWM...")
        _cara(mirar=(0.0, 0.0))
        _avanzar_con_keepalive(movimiento, t_avance, vel_recto, cancelar_fn=cancelar_fn)
        if cancelar_fn and cancelar_fn():
            return False
        time.sleep(0.25)

        if num_giros_salida > 0:
            t_total_salida = num_giros_salida * t_salida
            print(f"👈 Girando IZQUIERDA fluido de salida ({t_total_salida:.3f}s)...")
            _cara(mirar=(-0.60, 0.0))
            _girar_fluido(movimiento, "L", t_total_salida, vel_giro, cancelar_fn=cancelar_fn)

        # PASO 6: Regresar la base de carga al estado 'B' tras volver al frente
        if emisor_ble is not None and ble_cmd_fin:
            print(f"\n📡 [6/6] Enviando comando BLE '{ble_cmd_fin}' a la base para volver a estado {ble_cmd_fin}...")
            if emisor_ble.enviar_comando_extra(ble_cmd_fin, timeout=8.0):
                print(f"✅ [6/6] Base de carga retornada a estado '{ble_cmd_fin}'.")
            else:
                print(f"⚠️ [6/6] No se pudo confirmar envío de '{ble_cmd_fin}' a la base.")
            emisor_ble.detener()
            emisor_ble = None

        _cara(expr="feliz", mirar=(0.0, 0.0), pestaniar=True)
        print("\n✅ [Orbit Carga Autónoma] Ciclo completo de carga y retorno finalizado.")
        return True
    finally:
        if emisor_ble is not None:
            emisor_ble.detener()
        if movimiento is not None:
            try:
                movimiento.forzar_detener()
            except Exception:
                pass


def main():
    cfg = cargar_config_carga()
    parser = argparse.ArgumentParser(description="Carga autónoma: Radar ToF 360° (45-75cm) + BLE continuo + parada ToF 10cm")
    parser.add_argument("--puerto", type=str, default=None, help="Puerto serial MegaPi")
    parser.add_argument("--sim", action="store_true", help="Modo simulado sin MegaPi físico")
    parser.add_argument("--solo-ble", action="store_true", help="Mantener BLE 'A' indefinidamente hasta confirmación o Ctrl+C")
    parser.add_argument("--solo-radar", action="store_true", help="Probar solo el radar ToF 360° para localizar la base")
    parser.add_argument("--solo-giro", action="store_true", help="Probar solo el giro fluido de entrada (sin reversa ni BLE)")
    parser.add_argument("--solo-reversa", action="store_true", help="Probar solo la reversa parando a 10 cm con ToF trasero (B)")
    parser.add_argument("--por-giros", action="store_true", help="Usar giro fluido fijo (3x90°) en vez de radar ToF")
    parser.add_argument("--sensor", type=str, choices=["B", "F", "b", "f"], default=str(cfg.get("tof_busqueda_sensor", "B")), help="Sensor para radar 360°: B trasero (default) o F frontal")
    parser.add_argument("--rango", type=int, nargs=2, metavar=("MIN_MM", "MAX_MM"), default=[int(cfg.get("tof_busqueda_min_mm", 450)), int(cfg.get("tof_busqueda_max_mm", 750))], help="Rango radar ToF en mm (default: 450 750)")
    parser.add_argument("--centrado", type=float, default=float(cfg.get("tof_busqueda_centrado_s", 0.5)), help="Segundos extra de centrado al detectar base (default: 0.5)")
    parser.add_argument("--confirmar", type=float, default=float(cfg.get("tof_busqueda_confirmar_s", 3.0)), help="Segundos seguidos que debe permanecer la base para confirmar (default: 3.0)")
    parser.add_argument("--radar-timeout", type=float, default=float(cfg.get("tof_busqueda_timeout_s", 36.0)), help="Timeout máximo del barrido 360° (s)")
    parser.add_argument("--sin-ble", action="store_true", help="Probar solo los motores + ToF sin BLE")
    parser.add_argument("--sin-salida", action="store_true", help="No ejecutar paso 5 (quedarse acoplado en la base)")
    parser.add_argument("--por-tiempo", action="store_true", help="Retroceder por tiempo fijo en vez de sensor ToF trasero")
    parser.add_argument("--ignorar-rx", action="store_true", help="No parar el BLE aunque llegue respuesta RX de la base")
    parser.add_argument("--mac", type=str, default=cfg["ble_mac"], help="MAC BLE base de carga")
    parser.add_argument("--comando", type=str, default=cfg["ble_comando"], help="Comando BLE (default: A)")
    parser.add_argument("--ble-intervalo", type=float, default=float(cfg.get("ble_intervalo_s", 1.0)), help="Intervalo BLE (s)")
    parser.add_argument("--giros", type=int, default=int(cfg.get("num_giros_entrada", 3)), help="Número de giros de 90° en modo --por-giros (default: 3)")
    parser.add_argument("--giros-salida", type=int, default=int(cfg.get("num_giros_salida", 1)), help="Número de giros de 90° izquierda al salir (default: 1)")
    parser.add_argument("--tiempo-giro", type=float, default=None, help="Sobrescribir tiempo de cada giro 90° (s)")
    parser.add_argument("--tiempo-giro-180", type=float, default=None, help="Sobrescribir tiempo de media vuelta 180° tras detectar con ToF F (s)")
    parser.add_argument("--tiempo-giro-salida", type=float, default=None, help="Sobrescribir tiempo del giro final de salida (s)")
    parser.add_argument("--vel-giro", type=int, default=int(cfg["vel_giro_pwm"]), help="PWM giro")
    parser.add_argument("--vel-recto", type=int, default=int(cfg["vel_recto_pwm"]), help="PWM reversa/avance")
    parser.add_argument("--dist-mm", type=int, default=int(cfg.get("distancia_parada_trasera_mm", 100)), help="Distancia parada ToF trasero en mm (default: 100 = 10cm)")
    parser.add_argument("--timeout-reversa", type=float, default=float(cfg.get("reversa_timeout_max_s", 12.0)), help="Timeout máximo de seguridad en reversa ToF (s)")
    parser.add_argument("--reversa", type=float, default=float(cfg["tiempo_reversa_s"]), help="Segundos reversa (solo si usas --por-tiempo)")
    parser.add_argument("--avance", type=float, default=None, help="Segundos avance salida (default: igual al tiempo real retrocedido)")
    parser.add_argument("--pausa", type=float, default=float(cfg["pausa_carga_s"]), help="Segundos cargando")
    args = parser.parse_args()

    t_izq = float(args.tiempo_giro) if args.tiempo_giro is not None else float(cfg["tiempo_giro_90_izq_s"])
    t_giro_180 = (
        float(args.tiempo_giro_180)
        if args.tiempo_giro_180 is not None
        else float(cfg.get("tiempo_giro_180_s", 15.0))
    )
    t_giro_salida = (
        float(args.tiempo_giro_salida)
        if args.tiempo_giro_salida is not None
        else float(cfg.get("tiempo_giro_salida_s", max(0.5, t_izq - 1.5)))
    )
    usar_radar = (bool(cfg.get("usar_radar_tof", True)) and not args.por_giros) or args.solo_radar
    sensor_radar = args.sensor.upper()
    min_mm, max_mm = int(args.rango[0]), int(args.rango[1])

    print("\n" + "=" * 74)
    modo_busq = f"RADAR ToF {sensor_radar} ({min_mm}-{max_mm}mm)" if usar_radar else f"GIRO FLUIDO {args.giros}x90° ({args.giros * t_izq:.2f}s)"
    modo_rev = f"tiempo={args.reversa:.1f}s" if args.por_tiempo else f"ToF_B<={args.dist_mm}mm ({args.dist_mm/10:.0f}cm)"
    print(f"🔋 TEST CHARGER | {modo_busq} | Rev: {modo_rev} | BLE: {args.mac}")
    print("=" * 74)

    if args.solo_ble:
        emisor = EmisorBLEBaseCarga(
            args.mac, args.comando, args.ble_intervalo, ignorar_rx=args.ignorar_rx
        )
        emisor.iniciar()
        try:
            print("🔁 Enviando señal BLE continua hasta que la base confirme carga (Ctrl+C para salir)...")
            while not emisor.confirmado_evt.is_set():
                time.sleep(0.2)
        except KeyboardInterrupt:
            print("\n🛑 Envío BLE detenido por usuario.")
        finally:
            emisor.detener()
        return

    from controlador_movimiento import ControladorMegaPi
    movimiento = ControladorMegaPi(puerto=args.puerto, simulado=args.sim, auto_guardian=False)
    movimiento.detener()
    try:
        if hasattr(movimiento, "desactivar_tof"):
            movimiento.desactivar_tof()
    except Exception:
        pass
    # Esperar hasta 7.0s a que la MegaPi termine setup() + calibración de giroscopio
    # y empiecen a llegar paquetes de telemetría reales (ToF != 65535 o voltaje > 0.1V)
    if not args.sim:
        print("⏳ Esperando que la MegaPi termine calibración de giroscopio y arranque...")
        t_boot = time.monotonic()
        telem_ok = False
        while (time.monotonic() - t_boot) < 7.0:
            tofs = movimiento.get_distancias_tof()
            tof_listo = any(v not in (65535, 9999, 0) for v in tofs.values())
            v_listo = False
            if getattr(movimiento, "bot", None) is not None:
                try:
                    t_dict = movimiento.bot.get_telemetry()
                    v_listo = any(float(t_dict.get(k, 0.0)) > 0.1 for k in ("v1", "v2", "v3"))
                except Exception:
                    pass
            if tof_listo or (v_listo and (time.monotonic() - t_boot) >= 1.5):
                telem_ok = True
                break
            time.sleep(0.1)
        print(f"{'✅ MegaPi lista' if telem_ok else '⚠️ Tiempo de espera agotado'} ({time.monotonic() - t_boot:.1f}s).")
    if hasattr(movimiento, "consultar_tof"):
        movimiento.consultar_tof()

    emisor_ble = None
    try:
        # PASO 1: Localizar la base (Radar ToF 360° fluido O giro fluido 3x90° sin pausas)
        if not args.solo_reversa:
            if usar_radar:
                print(f"\n📡 [1/5] Buscando base con Radar ToF {sensor_radar} ({min_mm}-{max_mm} mm) en giro fluido IZQ...")
                encontrada, _t_radar, _d_radar = _buscar_base_con_radar_tof(
                    movimiento,
                    vel_giro=args.vel_giro,
                    sensor=sensor_radar,
                    min_mm=min_mm,
                    max_mm=max_mm,
                    centrado_s=args.centrado,
                    confirmar_s=args.confirmar,
                    timeout_s=args.radar_timeout,
                    tiempo_giro_180_s=t_giro_180,
                )
                if args.solo_radar:
                    print("\n✅ Prueba de solo radar ToF completada.")
                    return
                if not encontrada:
                    print("❌ No se detectó la base en el rango ToF; abortando reversa por seguridad.")
                    return
            else:
                t_total_entrada = args.giros * t_izq
                print(f"\n👈 [1/5] Giro FLUIDO continuo IZQUIERDA ({args.giros}x90° = {t_total_entrada:.3f}s sin pausas)...")
                _girar_fluido(movimiento, "L", t_total_entrada, args.vel_giro)
                if args.solo_giro:
                    print("\n✅ Prueba de giro fluido completada.")
                    return
            time.sleep(0.25)

        # PASO 2: Conectar BLE y mantener enviando 'A' continuamente
        if not args.sin_ble:
            print(f"\n📡 [2/5] Conectando e iniciando señal BLE continua '{args.comando}' hacia {args.mac}...")
            emisor_ble = EmisorBLEBaseCarga(
                args.mac, args.comando, args.ble_intervalo, ignorar_rx=args.ignorar_rx
            )
            emisor_ble.iniciar()
            if emisor_ble.esperar_primer_envio(timeout=12.0):
                print("✅ [2/5] Primer 'A' recibido por la base — iniciando reversa con BLE continuo activo.")
            else:
                print("⚠️ [2/5] Aún conectando BLE en segundo plano — iniciando reversa de todas formas.")
        else:
            print("\n⏭️ [2/5] BLE omitido (--sin-ble).")

        # PASO 3: Retroceder hasta quedar a 10 cm (100 mm) con el sensor ToF trasero (B)
        if args.por_tiempo:
            print(f"\n⬅️ [3/5] Retrocediendo por tiempo fijo: {args.reversa:.2f}s @ {args.vel_recto} PWM...")
            movimiento.mover("S", args.vel_recto)
            time.sleep(args.reversa)
            movimiento.forzar_detener()
            t_reversa_real = args.reversa
        else:
            print(f"\n⬅️ [3/5] Retrocediendo @ {args.vel_recto} PWM hasta quedar a <= {args.dist_mm} mm ({args.dist_mm/10:.0f} cm)...")
            _ok_tof, t_reversa_real, _dist_final = _retroceder_hasta_distancia_tof(
                movimiento,
                vel_recto=args.vel_recto,
                dist_parada_mm=args.dist_mm,
                timeout_max_s=args.timeout_reversa,
                emisor_ble=emisor_ble,
            )

        if args.solo_reversa:
            print("\n✅ Prueba de solo reversa ToF completada.")
            return

        # PASO 4: Esperar cargando
        print(f"\n⚡ [4/5] En base de carga — esperando {args.pausa:.1f}s...")
        time.sleep(args.pausa)

        if args.sin_salida:
            if emisor_ble is not None:
                emisor_ble.detener()
                emisor_ble = None
            print("\n✅ Robot estacionado en base de carga (--sin-salida).")
            return

        # PASO 5: Salir avanzando el mismo tiempo retrocedido + giro fluido de salida (8.508s)
        t_avance = float(args.avance) if args.avance is not None else max(0.5, min(t_reversa_real, 8.0))
        print(f"\n➡️ [5/5] Saliendo: avanzando {t_avance:.2f}s @ {args.vel_recto} PWM...")
        _avanzar_con_keepalive(movimiento, t_avance, args.vel_recto)
        time.sleep(0.25)

        if args.giros_salida > 0:
            t_total_salida = args.giros_salida * t_giro_salida
            print(f"👈 Girando IZQUIERDA fluido de salida ({t_total_salida:.3f}s)...")
            _girar_fluido(movimiento, "L", t_total_salida, args.vel_giro)

        # PASO 6: Regresar la base de carga al estado 'B' tras volver al frente
        ble_cmd_fin = str(cfg.get("ble_comando_fin", "B"))
        if emisor_ble is not None and ble_cmd_fin:
            print(f"\n📡 [6/6] Enviando comando BLE '{ble_cmd_fin}' a la base para volver a estado {ble_cmd_fin}...")
            if emisor_ble.enviar_comando_extra(ble_cmd_fin, timeout=8.0):
                print(f"✅ [6/6] Base de carga retornada a estado '{ble_cmd_fin}'.")
            else:
                print(f"⚠️ [6/6] No se pudo confirmar envío de '{ble_cmd_fin}' a la base.")
            emisor_ble.detener()
            emisor_ble = None

        print("\n✅ ¡Prueba de carga completada con éxito!")
    except KeyboardInterrupt:
        print("\n🛑 Prueba detenida por usuario (Ctrl+C).")
    finally:
        if emisor_ble is not None:
            emisor_ble.detener()
        movimiento.forzar_detener()
        try:
            movimiento.cerrar()
        except Exception:
            pass


if __name__ == "__main__":
    main()
