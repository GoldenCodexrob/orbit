#!/usr/bin/env python3
"""
=============================================================================
🤖 ORBIT_FULL_LOCAL_SIN_TOF.PY — Orbit Full 100% Local SIN Sensores ToF
=============================================================================
Ejecuta el robot Orbit COMPLETO en modo 100% local (English Only: Faster-Whisper
`base.en` + `CerebroLocal` + Kokoro `am_echo` con audios pre-guardados en 0ms,
cara 60 FPS, visión/rastreo facial YuNet, motores MegaPi, bailes, música y
dashboard local) con los **sensores ToF completamente desactivados**.

- Nunca activa ni consulta sensores ToF al iniciar ni al terminar bailes.
- Nunca rota ni frena el chasis por falsas detecciones de ToF.
- Solo saluda cuando detecta un rostro con la cámara.

Uso en Raspberry Pi / Linux:
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/orbit_full_local_sin_tof.py
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/orbit_full_local_sin_tof.py --window

Uso en Mac (simulado):
  /opt/homebrew/bin/python3.12 ORBITPRV2.0/orbit_full_local_sin_tof.py --sim --single-cam --window
=============================================================================
"""

import argparse
import os
import sys

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
for _ruta in (
    os.path.join(_BASE_DIR, "AI offline"),
    os.path.join(_BASE_DIR, "IA"),
    os.path.join(_BASE_DIR, "MOTORES"),
    os.path.join(_BASE_DIR, "VISION"),
    os.path.join(_BASE_DIR, "WEB_DB"),
    _BASE_DIR,
):
    if os.path.isdir(_ruta) and _ruta not in sys.path:
        sys.path.insert(0, _ruta)

import orbit_full as _orbit_full_mod
from orbit_full_local import OrbitFullLocal


def _neutralizar_tof(movimiento):
    """Desactiva por completo cualquier llamada ToF en el controlador de movimiento."""
    if movimiento is None:
        return
    try:
        if hasattr(movimiento, "desactivar_tof"):
            movimiento.desactivar_tof()
    except Exception:
        pass
    movimiento.activar_tof = lambda *a, **kw: None
    movimiento.consultar_tof = lambda *a, **kw: None
    movimiento.desactivar_tof = lambda *a, **kw: None
    movimiento.get_distancias_tof = lambda *a, **kw: {"F": 9999, "B": 9999}
    if hasattr(movimiento, "evadiendo_obstaculo"):
        movimiento.evadiendo_obstaculo = False
    if hasattr(movimiento, "tof_activo"):
        movimiento.tof_activo = False


class OrbitFullLocalSinToF(OrbitFullLocal):
    """Orbit Full 100% Local (English Only) con sensores ToF totalmente desactivados."""

    def __init__(self, **kwargs):
        print("🚫 [Orbit Full Local Sin ToF] Sensores ToF deshabilitados permanentemente.")

        # Envolver ControladorMegaPi en memoria para que ni siquiera en __init__ se active ToF
        orig_ctrl_cls = getattr(_orbit_full_mod, "ControladorMegaPi", None)

        if orig_ctrl_cls is not None:
            class _ControladorSinToF(orig_ctrl_cls):
                def __init__(self, *a, **kw):
                    super().__init__(*a, **kw)
                    _neutralizar_tof(self)

            _orbit_full_mod.ControladorMegaPi = _ControladorSinToF

        try:
            super().__init__(**kwargs)
        finally:
            if orig_ctrl_cls is not None:
                _orbit_full_mod.ControladorMegaPi = orig_ctrl_cls

        _neutralizar_tof(getattr(self, "movimiento", None))
        self.buscando_cara_por_sensor = None


def main():
    parser = argparse.ArgumentParser(
        description="Orbit Full Local SIN ToF — Robot Autónomo 100% Offline (English Only)"
    )
    parser.add_argument("--puerto", type=str, default=None, help="MegaPi serial port (e.g. /dev/ttyUSB0)")
    parser.add_argument("--cam", type=int, default=0, help="USB camera index (single-cam mode)")
    parser.add_argument("--single-cam", action="store_true", help="Force single-camera mode")
    parser.add_argument("--cam-cabeza", type=int, default=None, help="Head camera index")
    parser.add_argument("--cam-torso", type=int, default=None, help="Torso camera index")
    parser.add_argument("--sim", action="store_true", help="Run in simulated mode without physical hardware")
    parser.add_argument("--gui", action="store_true", help="Show camera HUD window")
    parser.add_argument("--fullscreen", action="store_true", help="Fullscreen face display (default)")
    parser.add_argument("--window", action="store_true", help="Windowed face display")
    parser.add_argument("--invert-eyes", action="store_true", help="Invert horizontal eye gaze")
    parser.add_argument(
        "--modo",
        type=str,
        default="competencia",
        choices=["competencia", "jueces", "standby", "demo"],
        help="Initial mode: competencia, jueces, standby, or demo (default: competencia)",
    )
    parser.add_argument(
        "--whisper-model",
        type=str,
        default=os.getenv("ORBIT_WHISPER_MODEL", None),
        help="English Whisper model: base.en or tiny.en (default: base.en)",
    )
    parser.add_argument("--pausa", type=float, default=1.2, help="STT silence pause in seconds (default: 1.2s)")
    parser.add_argument("--modelo", type=str, default=None, help="Local Ollama model (e.g. llama3.2:1b, qwen2.5:1.5b)")
    parser.add_argument("--texto", action="store_true", help="Use keyboard instead of Whisper microphone")
    parser.add_argument("--sin-voz", action="store_true", help="Disable spoken audio output")
    parser.add_argument("--sin-vosk", action="store_true", help="Disable parallel Vosk EN ensemble (Whisper only)")
    parser.add_argument("--sin-moonshine", action="store_true", help="Disable Moonshine EN primary STT and use Whisper/Vosk")
    args = parser.parse_args()

    robot = OrbitFullLocalSinToF(
        puerto_serial=args.puerto,
        indice_camara=args.cam,
        modo_simulado=args.sim,
        mostrar_video=args.gui,
        pantalla_completa=not args.window,
        invertir_ojos=args.invert_eyes,
        usar_alargada=not args.single_cam,
        cam_cabeza=args.cam_cabeza,
        cam_torso=args.cam_torso,
        modo=args.modo,
        whisper_model=args.whisper_model,
        pausa_silencio=args.pausa,
        modelo_ollama=args.modelo,
        forzar_texto=args.texto,
        sin_voz=args.sin_voz,
        usar_vosk=not args.sin_vosk,
        usar_moonshine=not args.sin_moonshine,
    )
    robot.iniciar()


if __name__ == "__main__":
    main()
