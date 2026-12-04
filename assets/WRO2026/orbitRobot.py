import os
import re
import serial
import struct
import time
import threading
import queue
from typing import Dict, Any, Optional

try:
    from supabase import create_client
except Exception:
    create_client = None

# ==========================================
# CONFIGURACIÓN DEL PROTOCOLO BINARIO MEGAPI
# ==========================================
PUERTO = "/dev/ttyUSB0"
BAUDIOS = 115200

CMD_MOVE = 0x01
CMD_ANGLE = 0x03
CMD_STOP = 0x04
CMD_REQ_TELEM = 0x05
CMD_LIGHTS = 0x08

HEADERS = bytes((0xAA, 0x55))
TELEM_PAYLOAD_SIZE = 32

_SUPABASE_DEFAULT_KEY = os.getenv(
    "SUPABASE_SERVICE_ROLE_KEY",
    os.getenv(
        "SUPABASE_KEY",
        "YOUR_SUPABASE_ANON_KEY"
    )
)
_SUPABASE_DEFAULT_URL = os.getenv("SUPABASE_LOCAL_URL", os.getenv("SUPABASE_URL", "http://127.0.0.1:8000"))


class SystemControlHandler:
    """Registra la telemetría de baterías y estado del robot en Supabase."""

    def __init__(self, supabase_url: str, supabase_key: str):
        self.client = None
        self.table = "system_control"
        self._error_notificado = False
        if create_client is not None:
            try:
                self.client = create_client(supabase_url, supabase_key)
            except Exception as e:
                print(f"⚠️ [SystemControlHandler] Error conectando a Supabase: {e}")

    def registrar_telemetria(
        self,
        battery_v1: float,
        battery_v2: float,
        battery_v3: float,
        robot_state: str = "EN REPOSO",
        latency_ms: Optional[int] = 15,
    ) -> Optional[Dict[str, Any]]:
        if not self.client or robot_state not in ("MOVIMIENTO", "EN REPOSO"):
            return None
        payload = {
            "battery_v1": battery_v1,
            "battery_v2": battery_v2,
            "battery_v3": battery_v3,
            "robot_state": robot_state,
            "fan_state": False,
            "latency_ms": latency_ms,
        }
        try:
            return self.client.table(self.table).insert(payload).execute().data
        except Exception as e:
            if not self._error_notificado:
                print(f"⚠️ [Supabase] Telemetría offline ({e}). Continuando en modo local...")
                self._error_notificado = True
            return None


class RobotControl:
    """Controlador serial binario/ASCII de bajo nivel para la placa MegaPi de Orbit."""

    def __init__(
        self,
        port=None,
        baudrate: int = BAUDIOS,
        supabase_url: str = _SUPABASE_DEFAULT_URL,
        supabase_key: str = _SUPABASE_DEFAULT_KEY,
    ):
        self.port = port or PUERTO
        self.baudrate = baudrate
        self.db = SystemControlHandler(supabase_url, supabase_key)

        self.robot_state = "EN REPOSO"
        self.tof_active = False
        self.state_lock = threading.Lock()
        self.telemetry_lock = threading.Lock()

        self.last_db_insert_time = 0.0
        self.db_insert_interval = 2.0

        self.cmd_queue = queue.Queue()
        self.last_telemetry = {
            "z": 0.0, "cor": 0.0, "x": 0.0,
            "v1": 0.0, "v2": 0.0, "v3": 0.0,
            "distL": 0xFFFF, "distR": 0xFFFF,
            "distF": 0xFFFF, "distB": 0xFFFF,
        }

        self.gyro_ack_received = threading.Event()
        self._rx_buffer = bytearray()
        self.running = False
        self.worker_thread = None
        self.ser = None

    def abrir_puerto_usb(self, baudrate: int, timeout: float = 0.05):
        puertos = [self.port] + [f"/dev/ttyUSB{i}" for i in range(3) if f"/dev/ttyUSB{i}" != self.port]
        for puerto in puertos:
            try:
                s = serial.Serial(puerto, baudrate, timeout=timeout)
                self.port = puerto
                return s
            except serial.SerialException:
                continue
        raise serial.SerialException("No se pudo abrir ningún puerto /dev/ttyUSB0..2")

    def connect(self) -> bool:
        try:
            self.ser = self.abrir_puerto_usb(self.baudrate, timeout=0.05)
            time.sleep(1.5)
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            self._rx_buffer.clear()

            # Arduino ToF en modo pasivo (Python controla las reacciones de ToF)
            self.ser.write(b"STOP ToF\n")
            self.ser.flush()
            self.tof_active = False

            self.running = True
            self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.worker_thread.start()
            print(f"✅ [RobotControl] Conectado a {self.port}.")
            return True
        except Exception as e:
            print(f"❌ [RobotControl] Error conectando: {e}")
            return False

    def _drain_serial_and_parse(self):
        """Separa paquetes binarios de telemetría (0xAA 0x55 + 32B) y líneas ASCII (ACK/ToF)."""
        if not self.ser or not self.ser.is_open:
            return
        try:
            waiting = self.ser.in_waiting
            if waiting > 0:
                self._rx_buffer.extend(self.ser.read(waiting))
        except Exception:
            return

        while True:
            idx_hdr = self._rx_buffer.find(HEADERS)
            idx_nl = self._rx_buffer.find(b"\n")

            if idx_hdr == -1 and idx_nl == -1:
                if len(self._rx_buffer) > 512:
                    self._rx_buffer = self._rx_buffer[-64:]
                break

            if idx_nl != -1 and (idx_hdr == -1 or idx_nl < idx_hdr):
                raw_line = bytes(self._rx_buffer[:idx_nl + 1])
                del self._rx_buffer[:idx_nl + 1]
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if "GIRO_COMPLETADO" in line:
                    self.gyro_ack_received.set()
                    with self.state_lock:
                        self.robot_state = "EN REPOSO"
                    print("📡 [Arduino] Giro completado (ACK)")
                elif "WARN:TIMEOUT_GIRO" in line:
                    print("⚠️ [Arduino] Timeout de giro en MegaPi")
                elif line:
                    matches = {
                        k: re.search(rf"{k}\s*=\s*(\d+)", line, re.IGNORECASE)
                        for k in ("F", "B", "L", "R")
                    }
                    if any(matches.values()):
                        with self.telemetry_lock:
                            for k, m in matches.items():
                                if m:
                                    self.last_telemetry[f"dist{k}"] = int(m.group(1))
                continue

            if idx_hdr > 0:
                del self._rx_buffer[:idx_hdr]

            if len(self._rx_buffer) < 2 + TELEM_PAYLOAD_SIZE:
                break

            payload = bytes(self._rx_buffer[2:2 + TELEM_PAYLOAD_SIZE])
            del self._rx_buffer[:2 + TELEM_PAYLOAD_SIZE]

            vals = struct.unpack("<ffffffHHHH", payload)
            keys = ("z", "cor", "x", "v1", "v2", "v3", "distL", "distR", "distF", "distB")
            with self.telemetry_lock:
                for k, v in zip(keys, vals):
                    self.last_telemetry[k] = v

            self._sync_db(force=False)

    def _worker_loop(self):
        while self.running:
            if not self.ser or not self.ser.is_open:
                break
            try:
                self._drain_serial_and_parse()
                try:
                    cmd_data = self.cmd_queue.get_nowait()
                    self.ser.write(cmd_data)
                    self.ser.flush()
                    time.sleep(0.015)
                except queue.Empty:
                    pass

                self.ser.write(struct.pack("<B", CMD_REQ_TELEM))
                self.ser.flush()
                time.sleep(0.015)
                self._drain_serial_and_parse()
            except serial.SerialException as e:
                print(f"⚠️ [RobotControl] Error Serial: {e}")
                time.sleep(1.0)
            except Exception as e:
                print(f"⚠️ [RobotControl] Error inesperado: {e}")
                time.sleep(0.1)

    def _sync_db(self, force: bool = False):
        ahora = time.time()
        if not force and (ahora - self.last_db_insert_time) < self.db_insert_interval:
            return
        with self.telemetry_lock:
            v1 = self.last_telemetry["v1"]
            v2 = self.last_telemetry["v2"]
            v3 = self.last_telemetry["v3"]
        with self.state_lock:
            r_state = self.robot_state
        self.last_db_insert_time = ahora
        self.db.registrar_telemetria(v1, v2, v3, r_state, 15)

    # ==========================================
    # COMANDOS DE MOVIMIENTO, LUCES Y TOF
    # ==========================================
    def _send_cmd(self, packet: bytes):
        self.cmd_queue.put(packet)

    def move(self, direction: str, speed: int):
        with self.state_lock:
            self.robot_state = "MOVIMIENTO"
        self._send_cmd(struct.pack("<BcB", CMD_MOVE, direction.encode(), int(speed)))
        print(f"➡️ MOVE: '{direction}' @ {speed}")
        self._sync_db(force=True)

    def rotate_angle(self, degrees: float, speed: int):
        with self.state_lock:
            self.robot_state = "MOVIMIENTO"
        self.gyro_ack_received.clear()
        self._send_cmd(struct.pack("<BfB", CMD_ANGLE, float(degrees), int(speed)))
        print(f"🔄 ROTATE: {degrees}° @ {speed}")
        self._sync_db(force=True)

    def stop(self):
        with self.state_lock:
            self.robot_state = "EN REPOSO"
        self._send_cmd(struct.pack("<B", CMD_STOP))
        print("🛑 STOP")
        self._sync_db(force=True)

    def lights_control(self, state: bool):
        self._send_cmd(struct.pack("<BB", CMD_LIGHTS, 1 if state else 0))
        print(f"💡 Lights {'ON' if state else 'OFF'}")

    def disable_arduino_tof(self):
        self.tof_active = False
        self._send_cmd(b"STOP ToF\n")

    def enable_arduino_tof_legacy(self):
        self.tof_active = True
        self._send_cmd(b"OK ToF\n")

    # Alias concisos para compatibilidad con control_remoto / turning_for_orbit
    disable_tof = disable_arduino_tof
    enable_tof = disable_arduino_tof

    def wait_for_gyro_ack(self, timeout_seconds: float = 12.0) -> bool:
        received = self.gyro_ack_received.wait(timeout=timeout_seconds)
        if not received:
            print(f"⚠️ TIMEOUT esperando ACK ({timeout_seconds:.1f}s)")
        return received

    # ==========================================
    # LECTURA DE TELEMETRÍA
    # ==========================================
    def get_telemetry(self) -> Dict[str, Any]:
        with self.telemetry_lock:
            return dict(self.last_telemetry)

    def get_z_angle(self) -> float:
        return self.get_telemetry()["z"]

    def get_distances_dict(self) -> Dict[str, int]:
        t = self.get_telemetry()
        return {"F": t["distF"], "B": t["distB"], "L": t["distL"], "R": t["distR"]}

    def get_all_distances(self):
        t = self.get_telemetry()
        return (t["distL"], t["distR"], t["distF"], t["distB"])

    def close(self):
        self.running = False
        if self.ser and self.ser.is_open:
            try:
                self.disable_arduino_tof()
                self.stop()
                time.sleep(0.1)
            except Exception:
                pass
        if self.worker_thread:
            self.worker_thread.join(timeout=2.0)
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        print("🔌 Conexión cerrada.")
