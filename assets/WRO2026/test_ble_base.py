#!/usr/bin/env python3
"""
=============================================================================
📡 TEST_BLE_BASE.PY — Envío Continuo Bluetooth BLE a la MegaPi de la Base
=============================================================================
Mantiene la conexión Bluetooth BLE abierta con la MegaPi de la base de carga
y envía el comando 'A' en bucle indefinidamente (con reconexión automática si
se cae el enlace) HASTA QUE:
  - La base de carga responda confirmando que Orbit se acercó / empezó a cargar, o
  - Presiones Ctrl+C.

Uso en Raspberry Pi:
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/test_ble_base.py

Opciones útiles:
  --intervalo 1.0          Segundos entre cada envío de 'A' (default: del JSON o 1.0)
  --ignorar-rx             No detenerse aunque la base responda (solo para con Ctrl+C)
  --una-vez                Enviar 'A' una sola vez y desconectar
  --scan                   Solo escanear dispositivos BLE cercanos (ver MACs)
  --mac XX:XX:XX:XX:XX:XX  Probar contra otra dirección MAC
  --guardar-mac            Guardar la MAC en calibracion_carga.json si conecta
  --cmd A                  Cambiar el comando a enviar (default: del JSON o 'A')
  --newline                Enviar con salto de línea al final ('A\\n')
  --crlf                   Enviar con '\\r\\n' al final ('A\\r\\n')
  --sin-respuesta          Forzar write sin esperar ACK (response=False)
  -i / --interactivo       Mantener conexión abierta para escribir comandos en vivo
=============================================================================
"""

import argparse
import asyncio
import json
import os
import sys

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_RUTA_JSON = os.path.join(_BASE_DIR, "calibracion_carga.json")

DEFAULT_MAC = "70:3E:97:EB:3E:80"
DEFAULT_CMD = "A"
DEFAULT_INTERVALO = 1.0
UART_RX_UUID = "0000ffe3-0000-1000-8000-00805f9b34fb"  # Write
UART_TX_UUID = "0000ffe2-0000-1000-8000-00805f9b34fb"  # Notify

# Palabras/códigos que indican que la base confirmó acople/carga
PALABRAS_CONFIRMACION = (
    "OK", "CARG", "CHARG", "DOCK", "LISTO", "DONE", "FIN",
    "FULL", "READY", "ACK", "CONECT", "CONNECTED",
)


def cargar_config_ble() -> tuple[str, str, float]:
    mac = DEFAULT_MAC
    cmd = DEFAULT_CMD
    intervalo = DEFAULT_INTERVALO
    if os.path.isfile(_RUTA_JSON):
        try:
            with open(_RUTA_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                if data.get("ble_mac"):
                    mac = str(data["ble_mac"]).strip()
                if data.get("ble_comando"):
                    cmd = str(data["ble_comando"])
                if data.get("ble_intervalo_s") is not None:
                    intervalo = max(0.2, float(data["ble_intervalo_s"]))
        except Exception as e:
            print(f"⚠️ No se pudo leer {_RUTA_JSON}: {e}")
    return mac, cmd, intervalo


def guardar_mac_en_json(mac: str) -> None:
    data = {}
    if os.path.isfile(_RUTA_JSON):
        try:
            with open(_RUTA_JSON, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            pass
    data["ble_mac"] = mac.upper()
    with open(_RUTA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        f.write("\n")
    print(f"💾 MAC '{data['ble_mac']}' guardada en {_RUTA_JSON}")


def es_confirmacion_carga(texto: str, cualquier_rx: bool = False) -> bool:
    t = (texto or "").strip()
    if not t:
        return False
    if cualquier_rx:
        return True
    up = t.upper()
    if up in ("B", "C", "1", "OK"):
        return True
    return any(k in up for k in PALABRAS_CONFIRMACION)


async def escanear_ble(timeout: float = 5.0, mac_objetivo: str | None = None):
    from bleak import BleakScanner

    print(f"🔍 Escaneando dispositivos BLE cercanos ({timeout:.1f}s)...")
    try:
        encontrados = await BleakScanner.discover(timeout=timeout, return_adv=True)
        items = list(encontrados.values())
    except TypeError:
        devs = await BleakScanner.discover(timeout=timeout)
        items = [(d, None) for d in devs]

    if not items:
        print("⚠️ No se detectó ningún dispositivo BLE.")
        print("   Revisa en la Raspberry: `bluetoothctl power on` y que la otra MegaPi esté encendida.")
        return None

    objetivo_dev = None
    mac_norm = mac_objetivo.upper() if mac_objetivo else None

    def _rssi(pair):
        dev, adv = pair
        if adv is not None and getattr(adv, "rssi", None) is not None:
            return adv.rssi
        return getattr(dev, "rssi", -999) or -999

    items.sort(key=_rssi, reverse=True)

    print(f"📋 Dispositivos BLE encontrados ({len(items)}):")
    for dev, adv in items:
        addr = (dev.address or "").upper()
        name = dev.name or (getattr(adv, "local_name", None) if adv else None) or "(sin nombre)"
        rssi = _rssi((dev, adv))
        marca = ""
        if mac_norm and addr == mac_norm:
            marca = "  <-- 🎯 OBJETIVO ENCONTRADO"
            objetivo_dev = dev
        elif any(k in name.lower() for k in ("makeblock", "megapi", "bt05", "hm-10", "mlt", "ble")):
            marca = "  <-- 🤖 POSIBLE MEGAPI / MÓDULO BLE"
        print(f"   • {addr:<18} | RSSI: {rssi:>4} dBm | {name}{marca}")

    if mac_norm and objetivo_dev is None:
        print(f"\n⚠️ La MAC objetivo {mac_norm} NO apareció en el escaneo.")
    return objetivo_dev


def _inspeccionar_servicios(client, silencioso: bool = False):
    rx_encontrado = None
    tx_encontrado = None
    rx_alternativos = []
    tx_alternativos = []

    if not silencioso:
        print("\n🔎 Servicios y características GATT de la MegaPi:")
    for srv in client.services:
        for char in srv.characteristics:
            props = set(char.properties)
            uuid_l = char.uuid.lower()
            es_write = bool(props & {"write", "write-without-response"})
            es_notify = bool(props & {"notify", "indicate"})
            if not silencioso and (es_write or es_notify):
                print(f"   • {char.uuid}  props={sorted(props)}")
            if uuid_l == UART_RX_UUID:
                rx_encontrado = char
            elif es_write:
                rx_alternativos.append(char)
            if uuid_l == UART_TX_UUID:
                tx_encontrado = char
            elif es_notify:
                tx_alternativos.append(char)

    rx_final = rx_encontrado or (rx_alternativos[0] if rx_alternativos else None)
    tx_final = tx_encontrado or (tx_alternativos[0] if tx_alternativos else None)

    if not silencioso:
        if rx_encontrado:
            print(f"✅ Característica Write estándar encontrada: {rx_encontrado.uuid}")
        elif rx_final:
            print(f"⚠️ No se encontró {UART_RX_UUID}; usando alternativa Write: {rx_final.uuid}")
        else:
            print("❌ No se encontró ninguna característica escribible (Write).")

        if tx_encontrado:
            print(f"✅ Característica Notify estándar encontrada: {tx_encontrado.uuid}")
        elif tx_final:
            print(f"⚠️ No se encontró {UART_TX_UUID}; usando alternativa Notify: {tx_final.uuid}")

    return rx_final, tx_final


async def _escribir_comando(client, rx_char, payload: bytes, forzar_sin_resp: bool = False) -> bool:
    uuid = rx_char.uuid if hasattr(rx_char, "uuid") else str(rx_char)
    props = set(getattr(rx_char, "properties", []))

    if forzar_sin_resp or ("write-without-response" in props and "write" not in props):
        await client.write_gatt_char(uuid, payload, response=False)
        return True

    try:
        await client.write_gatt_char(uuid, payload, response=True)
        return True
    except Exception:
        await client.write_gatt_char(uuid, payload, response=False)
        return True


async def probar_envio_ble(args) -> bool:
    try:
        from bleak import BleakClient
    except Exception as e:
        print(f"❌ `bleak` no está instalado en este Python ({sys.executable}): {e}")
        print("   Instálalo con: pip install bleak")
        return False

    mac_json, cmd_json, intervalo_json = cargar_config_ble()
    mac = (args.mac or mac_json).strip().upper()
    comando = args.cmd if args.cmd is not None else cmd_json
    intervalo = max(0.2, float(args.intervalo if args.intervalo is not None else intervalo_json))

    if args.crlf:
        comando_real = comando + "\r\n"
    elif args.newline:
        comando_real = comando + "\n"
    else:
        comando_real = comando

    modo_txt = "UNA VEZ" if args.una_vez else ("INTERACTIVO" if args.interactivo else f"CONTINUO cada {intervalo:.1f}s hasta que cargue")
    print("=" * 68)
    print(f"📡 TEST BLE BASE DE CARGA | MAC: {mac} | Cmd: {comando_real!r} | Modo: {modo_txt}")
    print("=" * 68)

    if args.scan:
        await escanear_ble(timeout=args.scan_timeout, mac_objetivo=mac)
        return True

    confirmado = asyncio.Event()
    payload = comando_real.encode("utf-8")
    ciclo_conexion = 0
    envios_totales = 0
    mac_guardada = False

    def _on_notify(_sender, data: bytearray):
        raw = bytes(data)
        txt = raw.decode("utf-8", errors="ignore").strip()
        print(f"   📥 [MegaPi RX] texto={txt!r} | hex={raw.hex(' ')}")
        if not args.ignorar_rx and es_confirmacion_carga(txt, cualquier_rx=args.cualquier_rx):
            print(f"   ✅ [BLE] ¡Base confirmó acercamiento/carga ({txt!r})! Finalizando envío continuo.")
            confirmado.set()

    # Bucle externo con reconexión automática hasta confirmación (o 1 sola vez si --una-vez)
    while not confirmado.is_set():
        ciclo_conexion += 1
        client = None
        tx_char = None
        try:
            objetivo_dev = None
            if not args.sin_scan:
                objetivo_dev = await escanear_ble(
                    timeout=args.scan_timeout if ciclo_conexion == 1 else 3.0,
                    mac_objetivo=mac,
                )
            target = objetivo_dev if objetivo_dev is not None else mac

            print(f"\n🔌 Conectando a {mac} (conexión #{ciclo_conexion})...")
            client = BleakClient(target, timeout=10.0)
            await client.connect()
            if not client.is_connected:
                print("⚠️ No quedó conectado, reintentando en 2s...")
                await asyncio.sleep(2.0)
                continue

            print(f"✅ ¡CONECTADO a {mac}!")
            if args.guardar_mac and not mac_guardada:
                guardar_mac_en_json(mac)
                mac_guardada = True

            rx_char, tx_char = _inspeccionar_servicios(client, silencioso=(ciclo_conexion > 1))
            if rx_char is None:
                return False

            if tx_char is not None:
                try:
                    await client.start_notify(tx_char.uuid, _on_notify)
                    print(f"👂 Escuchando confirmación de carga en {tx_char.uuid}...")
                except Exception as e_not:
                    print(f"⚠️ No se pudo activar notify ({e_not}), continuando igual...")

            if args.interactivo:
                await _escribir_comando(client, rx_char, payload, forzar_sin_resp=args.sin_respuesta)
                print(f"📤 Enviado inicial {payload!r}.")
                print("\n💬 MODO INTERACTIVO ACTIVO (escribe un comando y Enter; 'salir' para terminar).")
                loop = asyncio.get_running_loop()
                while client.is_connected:
                    linea = await loop.run_in_executor(None, lambda: input("BLE > "))
                    if linea.strip().lower() in ("salir", "exit", "quit", "q"):
                        return True
                    if not linea:
                        continue
                    texto_envio = linea.replace("\\r", "\r").replace("\\n", "\n")
                    await _escribir_comando(
                        client,
                        rx_char,
                        texto_envio.encode("utf-8"),
                        forzar_sin_resp=args.sin_respuesta,
                    )
                    print(f"📤 Enviado {texto_envio.encode('utf-8')!r}.")
                    await asyncio.sleep(0.3)
                return True

            if args.una_vez:
                await _escribir_comando(client, rx_char, payload, forzar_sin_resp=args.sin_respuesta)
                print(f"📤 Enviado {payload!r} (modo --una-vez). Esperando {args.espera:.1f}s...")
                await asyncio.sleep(args.espera)
                return True

            # MODO CONTINUO POR DEFECTO: envía 'A' por siempre hasta que la base confirme carga o Ctrl+C
            print(f"🔁 Manteniendo señal {payload!r} activa cada {intervalo:.1f}s hasta que se acerque y cargue (Ctrl+C para detener)...")
            while client.is_connected and not confirmado.is_set():
                await _escribir_comando(client, rx_char, payload, forzar_sin_resp=args.sin_respuesta)
                envios_totales += 1
                print(f"   📤 [Envío #{envios_totales}] {payload!r} enviado a {mac} (esperando confirmación de carga...)")
                try:
                    await asyncio.wait_for(confirmado.wait(), timeout=intervalo)
                except asyncio.TimeoutError:
                    pass

            if confirmado.is_set():
                print("\n⚡ ¡Carga confirmada por la base! Desconectando limpiamente.")
                return True

            print("⚠️ Se perdió la conexión BLE con la base; reconectando en 1.5s...")
            await asyncio.sleep(1.5)

        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"⚠️ Error BLE ({type(e).__name__}: {e}). Reintentando en 2.0s...")
            if args.una_vez and ciclo_conexion >= args.reintentos:
                return False
            await asyncio.sleep(2.0)
        finally:
            if client and client.is_connected:
                if tx_char is not None:
                    try:
                        await client.stop_notify(tx_char.uuid)
                    except Exception:
                        pass
                try:
                    await client.disconnect()
                    print("🔌 Desconectado de la MegaPi.")
                except Exception:
                    pass

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Envía la señal BLE ('A') de forma continua a la MegaPi de la base hasta que Orbit se acerque y cargue."
    )
    parser.add_argument("--mac", type=str, default=None, help="Dirección MAC BLE de la otra MegaPi")
    parser.add_argument("--cmd", type=str, default=None, help="Comando a enviar (default: calibracion_carga.json o 'A')")
    parser.add_argument("--intervalo", type=float, default=None, help="Segundos entre cada envío continuo (default: 1.0)")
    parser.add_argument("--una-vez", action="store_true", help="Enviar solo una vez y salir (en lugar de bucle continuo)")
    parser.add_argument("--ignorar-rx", action="store_true", help="No parar aunque llegue respuesta RX (solo parar con Ctrl+C)")
    parser.add_argument("--cualquier-rx", action="store_true", help="Detener con cualquier texto no vacío recibido de la base")
    parser.add_argument("--scan", action="store_true", help="Solo escanear dispositivos BLE cercanos y salir")
    parser.add_argument("--sin-scan", action="store_true", help="Conectar directo a la MAC sin escanear antes")
    parser.add_argument("--scan-timeout", type=float, default=5.0, help="Duración del escaneo BLE en segundos (default: 5.0)")
    parser.add_argument("--newline", action="store_true", help="Añadir '\\n' al final del comando")
    parser.add_argument("--crlf", action="store_true", help="Añadir '\\r\\n' al final del comando")
    parser.add_argument("--sin-respuesta", action="store_true", help="Forzar write sin esperar ACK (response=False)")
    parser.add_argument("--reintentos", type=int, default=3, help="Reintentos en modo --una-vez (default: 3)")
    parser.add_argument("--espera", type=float, default=2.5, help="Segundos de espera en modo --una-vez (default: 2.5)")
    parser.add_argument("--guardar-mac", action="store_true", help="Guardar la MAC en calibracion_carga.json si conecta")
    parser.add_argument("-i", "--interactivo", action="store_true", help="Dejar consola abierta para enviar comandos a mano")
    args = parser.parse_args()

    try:
        ok = asyncio.run(probar_envio_ble(args))
    except KeyboardInterrupt:
        print("\n🛑 Envío continuo BLE detenido por usuario (Ctrl+C).")
        ok = True
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
