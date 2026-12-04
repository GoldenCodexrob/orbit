#!/usr/bin/env python3
"""
=============================================================================
⏱️ MEDIR_GIRO.PY — Calibrador de Tiempo de Giro 90° → calibracion_carga.json
=============================================================================
Gira a Orbit sin parar a 250 PWM hacia la IZQUIERDA (o derecha con --der)
mostrando el tiempo en vivo. Al presionar ENTER o Ctrl+C frena al instante,
muestra el tiempo exacto y te pregunta si deseas guardarlo en
`ORBITPRV2.0/calibracion_carga.json` (leído automáticamente por
`orbit_final_pr.py`, `orbit_full_local.py` y `test_charger.py`).

Uso en Raspberry Pi:
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/medir_giro.py

Opciones:
  --vel 250          Velocidad PWM (default: 250)
  --der              Medir/probar giro a la DERECHA (default: IZQUIERDA)
  --izq              Medir/probar giro a la IZQUIERDA (default)
  --tiempo 0.75      Probar un tiempo fijo exacto en segundos (ej. 0.75)
  --guardar          Guardar automáticamente sin preguntar en calibracion_carga.json
  --solo-lado        Al guardar, actualizar solo ese lado (der o izq) en vez de ambos
  --sim              Simular sin MegaPi
=============================================================================
"""

import argparse
import json
import os
import select
import sys
import time

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_MOTORES_DIR = os.path.join(_BASE_DIR, "MOTORES")
_RUTA_JSON = os.path.join(_BASE_DIR, "calibracion_carga.json")
for _p in (_MOTORES_DIR, _BASE_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

_DEFAULTS_CARGA = {
    "tiempo_giro_90_der_s": 0.80,
    "tiempo_giro_90_izq_s": 0.80,
    "vel_giro_pwm": 250,
    "tiempo_reversa_s": 3.0,
    "tiempo_avance_s": 3.0,
    "vel_recto_pwm": 240,
    "pausa_carga_s": 10.0,
    "ble_mac": "70:3E:97:EB:3E:80",
    "ble_comando": "A",
}


def cargar_config_carga() -> dict:
    cfg = dict(_DEFAULTS_CARGA)
    if os.path.isfile(_RUTA_JSON):
        try:
            with open(_RUTA_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except Exception as e:
            print(f"⚠️ No se pudo leer {_RUTA_JSON}: {e}")
    return cfg


def guardar_tiempo_giro(dur_s: float, vel_pwm: int, es_izq: bool, solo_lado: bool = False):
    cfg = cargar_config_carga()
    dur_r = round(float(dur_s), 3)
    cfg["vel_giro_pwm"] = int(vel_pwm)
    if solo_lado:
        clave = "tiempo_giro_90_izq_s" if es_izq else "tiempo_giro_90_der_s"
        cfg[clave] = dur_r
    else:
        cfg["tiempo_giro_90_der_s"] = dur_r
        cfg["tiempo_giro_90_izq_s"] = dur_r
    with open(_RUTA_JSON, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)
        f.write("\n")
    print(f"💾 Guardado en {_RUTA_JSON}:")
    print(f"   tiempo_giro_90_der_s = {cfg['tiempo_giro_90_der_s']} s | tiempo_giro_90_izq_s = {cfg['tiempo_giro_90_izq_s']} s | vel = {cfg['vel_giro_pwm']} PWM")


def main():
    parser = argparse.ArgumentParser(description="Medir y guardar tiempo exacto de giro 90° en calibracion_carga.json")
    parser.add_argument("--puerto", type=str, default=None, help="Puerto serial MegaPi")
    parser.add_argument("--vel", type=int, default=None, help="Velocidad PWM (default: valor de calibracion_carga.json)")
    parser.add_argument("--der", action="store_true", help="Girar a la DERECHA (default: IZQUIERDA)")
    parser.add_argument("--izq", action="store_true", help="Girar a la IZQUIERDA (default)")
    parser.add_argument("--tiempo", type=float, default=None, help="Opcional: girar exactamente N segundos y parar")
    parser.add_argument("--guardar", action="store_true", help="Guardar automáticamente en calibracion_carga.json sin preguntar")
    parser.add_argument("--solo-lado", action="store_true", help="Guardar solo el lado probado (no ambos)")
    parser.add_argument("--sim", action="store_true", help="Modo simulado sin MegaPi")
    args = parser.parse_args()

    cfg = cargar_config_carga()
    vel = int(args.vel if args.vel is not None else cfg.get("vel_giro_pwm", 250))
    es_izq = not args.der
    sentido = "L" if es_izq else "R"
    nombre_dir = "IZQUIERDA" if es_izq else "DERECHA"

    from controlador_movimiento import ControladorMegaPi
    movimiento = ControladorMegaPi(puerto=args.puerto, simulado=args.sim)
    movimiento.detener()
    try:
        if hasattr(movimiento, "desactivar_tof"):
            movimiento.desactivar_tof()
    except Exception:
        pass

    print("\n" + "=" * 66)
    print(f"⏱️ MEDIR GIRO — {nombre_dir} @ {vel} PWM | JSON actual: der={cfg['tiempo_giro_90_der_s']}s, izq={cfg['tiempo_giro_90_izq_s']}s")
    print("=" * 66)

    dur = 0.0
    try:
        if args.tiempo is not None:
            print(f"🔄 Girando {nombre_dir} durante {args.tiempo:.3f} s @ {vel} PWM...")
            t0 = time.time()
            movimiento.mover(sentido, vel)
            time.sleep(max(0.0, args.tiempo))
            movimiento.forzar_detener()
            dur = float(args.tiempo)
            print(f"🛑 Detenido. Tiempo ejecutado: {time.time() - t0:.3f} s (objetivo: {dur:.3f} s)")
        else:
            input(f"👉 Presiona [ENTER] para empezar a girar {nombre_dir} sin parar (luego ENTER o Ctrl+C para frenar)...")
            print(f"🔄 Girando {nombre_dir} @ {vel} PWM... presiona [ENTER] o Ctrl+C para parar!")
            t0 = time.time()
            movimiento.mover(sentido, vel)
            while True:
                transcurrido = time.time() - t0
                print(f"\r⏱️  Tiempo girando: {transcurrido:6.3f} s   ", end="", flush=True)
                if sys.platform != "win32":
                    try:
                        if select.select([sys.stdin], [], [], 0.015)[0]:
                            sys.stdin.readline()
                            break
                    except Exception:
                        time.sleep(0.015)
                else:
                    time.sleep(0.015)
            movimiento.forzar_detener()
            dur = time.time() - t0
            print(f"\n🛑 ¡Frenado! Tiempo total medido: {dur:.3f} s")
    except KeyboardInterrupt:
        movimiento.forzar_detener()
        dur = (time.time() - t0) if "t0" in locals() else 0.0
        print(f"\n🛑 ¡Frenado (Ctrl+C)! Tiempo total medido: {dur:.3f} s")
    finally:
        movimiento.forzar_detener()
        try:
            movimiento.cerrar()
        except Exception:
            pass

    if dur >= 0.05:
        if args.guardar:
            guardar_tiempo_giro(dur, vel, es_izq=es_izq, solo_lado=args.solo_lado)
        else:
            try:
                resp = input(f"\n💾 ¿Guardar {dur:.3f} s en calibracion_carga.json? (s/N): ").strip().lower()
                if resp in ("s", "si", "sí", "y", "yes"):
                    guardar_tiempo_giro(dur, vel, es_izq=es_izq, solo_lado=args.solo_lado)
            except (EOFError, KeyboardInterrupt):
                pass


if __name__ == "__main__":
    main()
