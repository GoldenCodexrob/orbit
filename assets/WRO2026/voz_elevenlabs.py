"""Puente de compatibilidad hacia ORBITPRV2.0/AI online/voz_elevenlabs.py (no modifica scripts antiguos)."""
import importlib.util
import os
import sys

_ORBIT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_TARGET_DIR = os.path.join(_ORBIT_DIR, 'AI online')
_TARGET_FILE = os.path.join(_TARGET_DIR, 'voz_elevenlabs.py')
for _p in (_TARGET_DIR, os.path.join(_ORBIT_DIR, "IA"), _ORBIT_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

_spec = importlib.util.spec_from_file_location("_reexport_voz_elevenlabs", _TARGET_FILE)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
for _k, _v in vars(_mod).items():
    if not _k.startswith("__") or _k in ("__all__", "__doc__"):
        globals()[_k] = _v
