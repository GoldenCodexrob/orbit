#!/usr/bin/env python3
"""
=============================================================================
🤖 ORBIT_FINAL_PR.PY — Orbit Final Puerto Rico WRO 2026 (100% Local + ToF F/B)
=============================================================================
Basado exactamente en `orbit_full_local_sin_tof.py` / `OrbitFullLocal`
(Moonshine EN + CerebroLocal en inglés + 191 audios Kokoro `am_echo` en 0 ms +
ojos pensando en esquinas + puente 300 ms anti-eco + cara 60 FPS + visión
alargada YuNet + MegaPi + bailes + QR + Charge/Docking), con UN SOLO cambio:

  ✅ Sensores ToF FRONTAL (F) y TRASERO (B) ACTIVOS.
  🚫 Sensores ToF LATERALES (L y R) COMPLETAMENTE DESACTIVADOS / IGNORADOS.

Uso en Raspberry Pi / Linux:
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/orbit_final_pr.py
  /home/nala/Documents/orbit/env/OrbitV3.0/venv/bin/python ORBITPRV2.0/orbit_final_pr.py --window

Uso en Mac (simulado):
  /opt/homebrew/bin/python3.12 ORBITPRV2.0/orbit_final_pr.py --sim --single-cam --window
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


def _desactivar_tof_laterales(movimiento):
    """Mantiene activos los ToF Frontal (F) y Trasero (B), anulando por completo Izquierdo (L) y Derecho (R)."""
    if movimiento is None:
        return

    movimiento.get_distancia_izquierda = lambda *a, **kw: 9999
    movimiento.get_distancia_derecha = lambda *a, **kw: 9999

    orig_get_dist = getattr(movimiento, "get_distancias_tof", None)
    if callable(orig_get_dist):
        def _get_distancias_solo_fb(*a, **kw):
            d = dict(orig_get_dist(*a, **kw) or {})
            d["L"] = 9999
            d["R"] = 9999
            return d
        movimiento.get_distancias_tof = _get_distancias_solo_fb

    orig_evasion = getattr(movimiento, "_ejecutar_evasion_tof", None)
    if callable(orig_evasion):
        def _evasion_solo_fb(sensor, dist, dist_l=9999, dist_r=9999):
            if str(sensor).upper() in ("L", "R"):
                return
            return orig_evasion(sensor, dist, 9999, 9999)
        movimiento._ejecutar_evasion_tof = _evasion_solo_fb

    orig_activar = getattr(movimiento, "activar_tof", None)
    if callable(orig_activar):
        def _activar_solo_fb(*a, **kw):
            cb = kw.get("callback")
            if callable(cb):
                def _cb_solo_fb(sensor, dist=9999):
                    if str(sensor).upper() in ("L", "R"):
                        return True
                    return cb(sensor, dist)
                kw["callback"] = _cb_solo_fb
            return orig_activar(*a, **kw)
        movimiento.activar_tof = _activar_solo_fb

    if hasattr(movimiento, "telemetria") and isinstance(movimiento.telemetria, dict):
        movimiento.telemetria["dist_l"] = 9999
        movimiento.telemetria["dist_r"] = 9999


class OrbitFinalPR(OrbitFullLocal):
    """Orbit Final Puerto Rico WRO 2026: 100% Local + ToF Frontal (F) y Trasero (B) activos, sin laterales (L/R)."""

    def __init__(self, **kwargs):
        print("🛡️ [Orbit Final PR] ToF Frontal (F) y Trasero (B) ACTIVOS | Laterales (L/R) DESHABILITADOS.")

        orig_ctrl_cls = getattr(_orbit_full_mod, "ControladorMegaPi", None)

        if orig_ctrl_cls is not None:
            class _ControladorSoloToFFB(orig_ctrl_cls):
                def __init__(self, *a, **kw):
                    # Parchear antes de que arranque el hilo guardián dentro de super().__init__
                    self.get_distancia_izquierda = lambda *_a, **_kw: 9999
                    self.get_distancia_derecha = lambda *_a, **_kw: 9999
                    super().__init__(*a, **kw)
                    _desactivar_tof_laterales(self)

            _orbit_full_mod.ControladorMegaPi = _ControladorSoloToFFB

        try:
            super().__init__(**kwargs)
        finally:
            if orig_ctrl_cls is not None:
                _orbit_full_mod.ControladorMegaPi = orig_ctrl_cls

        _desactivar_tof_laterales(getattr(self, "movimiento", None))


def main():
    parser = argparse.ArgumentParser(
        description="Orbit Final PR — Robot Autónomo 100% Offline (ToF Frontal y Trasero activos, sin laterales)"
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
        help="English Whisper fallback model: base.en or tiny.en (default: base.en)",
    )
    parser.add_argument("--pausa", type=float, default=1.2, help="STT silence pause in seconds (default: 1.2s)")
    parser.add_argument("--modelo", type=str, default=None, help="Local Ollama model (e.g. llama3.2:1b, qwen2.5:1.5b)")
    parser.add_argument("--texto", action="store_true", help="Use keyboard instead of microphone")
    parser.add_argument("--sin-voz", action="store_true", help="Disable spoken audio output")
    parser.add_argument("--sin-vosk", action="store_true", help="Disable parallel Vosk EN ensemble (Whisper only)")
    parser.add_argument("--sin-moonshine", action="store_true", help="Disable Moonshine EN primary STT and use Whisper/Vosk")
    args = parser.parse_args()

    robot = OrbitFinalPR(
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
