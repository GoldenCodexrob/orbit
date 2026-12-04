#!/usr/bin/env python3
"""
=============================================================================
🤖 ORBIT_FULL_LOCAL.PY — Complete Autonomous Robot ORBIT 100% LOCAL (English Only)
=============================================================================
Runs the COMPLETE Orbit robot (60 FPS face, dual/single camera vision + YuNet,
face tracking, MegaPi motors, Front/Rear ToF sensors, calibrated dances, WRO
Demo Mode, Judges Mode, music, QR, and local dashboard) using EXCLUSIVELY the
English-only offline stack in `ORBITPRV2.0/AI offline/`:

  1. 🎤 Offline STT:    `AI offline/oido_whisper_local.py` (Faster-Whisper `base.en`)
                        with automatic fallback to `AI offline/oido_vosk.py` (EN).
  2. 🧠 Offline Brain:  `AI offline/cerebro_local.py` (Local Ollama + 285-doc RAG,
                        English only, ZERO cloud APIs).
  3. 🔊 Offline Voice:  `AI offline/voz_offline.py` (Kokoro `am_echo.pt`, English only).

Usage on Raspberry Pi / Linux:
  python3 ORBITPRV2.0/orbit_full_local.py
  python3 ORBITPRV2.0/orbit_full_local.py --modelo llama3.2 --pausa 2.2
  python3 ORBITPRV2.0/orbit_full_local.py --modo demo --window

Usage on Mac (simulated without motors):
  /opt/homebrew/bin/python3.12 ORBITPRV2.0/orbit_full_local.py --sim --single-cam --window
=============================================================================
"""

import argparse
import os
import random
import subprocess
import sys
import threading
import time
import types

os.environ["ORBIT_LANGUAGE"] = "en"

# Register modular subfolders prioritizing `AI offline`
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_AI_OFFLINE_DIR = os.path.join(_BASE_DIR, "AI offline")
for _ruta in (
    _AI_OFFLINE_DIR,
    os.path.join(_BASE_DIR, "IA"),
    os.path.join(_BASE_DIR, "MOTORES"),
    os.path.join(_BASE_DIR, "VISION"),
    os.path.join(_BASE_DIR, "WEB_DB"),
    _BASE_DIR,
):
    if os.path.isdir(_ruta) and _ruta not in sys.path:
        sys.path.insert(0, _ruta)

from cerebro_local import CerebroLocal
from voz_offline import buscar_audio_cache, crear_voz_offline

# Frases puente pre-cacheadas en audio_cache_echo/*.mp3 (0 ms) para tapar la espera 300 ms tras escuchar
_FRASES_PUENTE_ESPERA = [
    "Oh, that is such a great question!",
    "I am so excited you asked about that!",
    "Oh, that is one of my favorite topics!",
    "Sure thing, let me tell you something fascinating!",
    "Wow, what an awesome topic to explore!",
    "That's a really cool thing to ask, check this out:",
    "I love your curiosity, listen to this!",
    "Great topic to bring up, here is what is special:",
    "Here we go, let me explain this right away!",
    "Wonderful question! Listen to this great fact:",
]


def _crear_oido_offline(
    forzar_texto: bool,
    whisper_model: str,
    pausa: float,
    evaluador=None,
    usar_vosk: bool = True,
    usar_moonshine: bool = True,
):
    """Initializes English-Only Moonshine STT first, falling back to Whisper/Vosk EN."""
    if forzar_texto:
        print("⌨️ [Orbit Full Local] Keyboard mode enabled (--texto).")
        return None

    if usar_moonshine:
        try:
            from oido_moonshine_local import OidoMoonshineLocal
            oido = OidoMoonshineLocal(pausa_silencio_defecto=pausa)
            if getattr(oido, "disponible", False):
                print(f"✅ [Orbit Full Local] Moonshine Voice EN-Only active (pause={pausa:.1f}s).")
                return oido
            print("ℹ️ [Orbit Full Local] Moonshine EN unavailable. Falling back to Whisper...")
        except Exception as e:
            print(f"ℹ️ [Orbit Full Local] Moonshine EN unavailable ({e}). Falling back to Whisper...")

    try:
        from oido_hibrido_local import OidoHibridoLocal
        oido = OidoHibridoLocal(
            whisper_model=whisper_model,
            pausa_silencio_defecto=pausa,
            evaluador=evaluador,
            usar_vosk=usar_vosk,
        )
        if getattr(oido, "disponible", False):
            modo_stt = f"Hybrid Whisper '{oido.model_size}' + Vosk EN" if oido.vosk_activo else f"Faster-Whisper '{oido.model_size}'"
            print(f"✅ [Orbit Full Local] {modo_stt} active (English Only | pause={pausa:.1f}s).")
            return oido
        print("⚠️ [Orbit Full Local] Microphone unavailable in Hybrid STT. Trying Vosk EN...")
    except Exception as e:
        print(f"⚠️ [Orbit Full Local] Hybrid STT unavailable ({e}). Trying Whisper/Vosk...")

    try:
        from oido_whisper_local import OidoWhisperLocal
        oido = OidoWhisperLocal(
            model_size=whisper_model,
            pausa_silencio_defecto=pausa,
        )
        if getattr(oido, "disponible", False):
            print(f"✅ [Orbit Full Local] Faster-Whisper '{oido.model_size}' active (English Only | pause={pausa:.1f}s).")
            return oido
    except Exception as e:
        print(f"⚠️ [Orbit Full Local] Faster-Whisper unavailable ({e}). Trying Vosk EN...")

    try:
        from oido_vosk import OidoVosk
        oido = OidoVosk(solo_ingles=True)
        if getattr(oido, "disponible", False):
            print("✅ [Orbit Full Local] OidoVosk English-Only active as fallback.")
            return oido
    except Exception as e:
        print(f"⚠️ [Orbit Full Local] Vosk unavailable ({e}). Switching to keyboard.")
    return None


# Import `orbit_full` without modifying a single line of the original file
import orbit_full as _orbit_full_mod
from orbit_full import OrbitFullRobot


class OrbitFullLocal(OrbitFullRobot):
    """
    Full Orbit robot orchestrator running 100% locally in English using `AI offline/`.
    Reuses all vision, 60 FPS face, motors, ToF, dances, demo, and web dashboard logic
    without duplicating code or modifying `orbit_full.py`.
    """

    def __init__(
        self,
        puerto_serial=None,
        indice_camara=0,
        modo_simulado=False,
        mostrar_video=False,
        pantalla_completa=False,
        invertir_ojos=False,
        usar_alargada=True,
        cam_cabeza=None,
        cam_torso=None,
        modo="competencia",
        whisper_model=None,
        pausa_silencio=1.2,
        modelo_ollama=None,
        forzar_texto=False,
        sin_voz=False,
        usar_vosk=True,
        usar_moonshine=True,
    ):
        print("\n" + "=" * 72)
        print("🤖 ORBIT FULL LOCAL — 100% OFFLINE ENGLISH ONLY (Moonshine EN + Brain + Kokoro am_echo)")
        print(f"⏱️  STT silence pause: {pausa_silencio:.1f}s | Mode: {modo}")
        print("=" * 72)

        # Alinear la pausa de silencio offline de OrbitFullRobot con la pausa rápida local
        os.environ["ORBIT_PAUSA_SILENCIO_OFFLINE"] = str(pausa_silencio)

        # 1. Build 100% offline English-only stack before `super().__init__`
        cerebro_local = CerebroLocal(modelo_ollama=modelo_ollama)
        voz_local = crear_voz_offline(sin_voz=sin_voz)
        oido_local = _crear_oido_offline(
            forzar_texto=forzar_texto,
            whisper_model=whisper_model,
            pausa=pausa_silencio,
            evaluador=cerebro_local.evaluar_candidato_stt,
            usar_vosk=usar_vosk,
            usar_moonshine=usar_moonshine,
        )

        # In-memory injection so `OrbitFullRobot.__init__` never loads online engines or Kokoro twice
        prev_oido_motor = getattr(_orbit_full_mod, "OidoMotor", None)
        prev_cerebro_cls = getattr(_orbit_full_mod, "CerebroOrbitV4", None)
        prev_rag_cls = getattr(_orbit_full_mod, "RAGConocimiento", None)
        prev_hay_net = getattr(_orbit_full_mod, "hay_conexion_internet", None)
        prev_offlinevoice_mod = sys.modules.get("offlinevoice")

        stub_voz_mod = types.ModuleType("offlinevoice")
        stub_voz_mod.OfflineVoice = lambda *a, **kw: voz_local

        try:
            _orbit_full_mod.OidoMotor = None
            _orbit_full_mod.CerebroOrbitV4 = lambda *a, **kw: cerebro_local
            _orbit_full_mod.RAGConocimiento = lambda *a, **kw: cerebro_local.rag
            _orbit_full_mod.hay_conexion_internet = lambda *a, **kw: False
            sys.modules["offlinevoice"] = stub_voz_mod

            super().__init__(
                puerto_serial=puerto_serial,
                indice_camara=indice_camara,
                modo_simulado=modo_simulado,
                mostrar_video=mostrar_video,
                pantalla_completa=pantalla_completa,
                forzar_offline=True,
                invertir_ojos=invertir_ojos,
                usar_alargada=usar_alargada,
                cam_cabeza=cam_cabeza,
                cam_torso=cam_torso,
                modo=modo,
            )
        finally:
            _orbit_full_mod.OidoMotor = prev_oido_motor
            _orbit_full_mod.CerebroOrbitV4 = prev_cerebro_cls
            _orbit_full_mod.RAGConocimiento = prev_rag_cls
            _orbit_full_mod.hay_conexion_internet = prev_hay_net
            if prev_offlinevoice_mod is not None:
                sys.modules["offlinevoice"] = prev_offlinevoice_mod
            else:
                sys.modules.pop("offlinevoice", None)

        # 2. Bind final 100% offline English-only stack
        self.cerebro = cerebro_local
        self.rag = cerebro_local.rag
        self.voz = voz_local
        self.oido = oido_local
        if self.oido:
            self.oido.ultimo_idioma = "en"
        self.modo_offline = True

        # 3. Animación de pensamiento post-escucha (ojos arriba esquina -> otra esquina ignorando caras)
        #    + frase puente 300 ms después de terminar de escuchar para tapar el tiempo de espera
        self._pensando_lock = threading.Lock()
        self._pensando_local_activo = False
        self._evento_fin_pensando = threading.Event()
        self._evento_fin_pensando.set()
        self._hilo_ojos_pensando = None
        self._timer_puente = None
        self._puente_terminado = threading.Event()
        self._puente_terminado.set()
        self._puente_disparado_en_turno = False
        self._ultimo_idx_puente = -1
        self._turno_esquina_izq = True
        self._sin_voz_local = bool(sin_voz)
        self._pantalla_web_local_activa = False
        self._volumen_voz_actual = 1.0
        self._volumen_demo_voz = 0.38
        self._volumen_demo_musica = 0.45
        self._configurar_volumen_demo_local()
        self._puentes_norm = [
            " ".join("".join(ch for ch in f.lower() if ch.isalpha() or ch.isspace()).split())
            for f in _FRASES_PUENTE_ESPERA
        ]

        if self.oido is not None:
            self.oido.callback_fin_audio_defecto = self._al_terminar_de_escuchar
            orig_escuchar_dual = getattr(self.oido, "escuchar_dual", None)
            if callable(orig_escuchar_dual):
                def _escuchar_dual_envuelto(*a, **kw):
                    # Nunca abrir el micrófono mientras siga sonando una frase puente (evita bucle de eco)
                    if not self._puente_terminado.is_set():
                        self._puente_terminado.wait(timeout=4.0)
                        time.sleep(0.18)
                    self._puente_disparado_en_turno = False
                    res = orig_escuchar_dual(*a, **kw)
                    txt = (res[0] or "").strip() if isinstance(res, (tuple, list)) and len(res) > 0 else (res or "").strip()
                    if txt and self._es_eco_de_puente(txt):
                        print(f"🔇 [Orbit Full Local] Eco propio de frase puente descartado: \"{txt}\"")
                        txt = ""
                        res = ("", res[1]) if isinstance(res, (tuple, list)) and len(res) > 1 else ("", "en")
                    elif txt and any(w in txt.lower() for w in (
                        "charger", "charge mode", "charging mode", "recharge", "recharging",
                        "charles", "charlie", "chards", "sharge", "sharj",
                    )):
                        # Normalizar variantes/confusiones fonéticas de "charge" -> activa rutina de carga
                        txt = txt + " charge"
                        res = (txt, res[1]) if isinstance(res, (tuple, list)) and len(res) > 1 else (txt, "en")
                    if not txt or txt == "__TIMEOUT__":
                        # Esperar a que termine el puente (si alcanzó a disparar) antes de volver a abrir el mic
                        self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=not self._en_pantalla_web_o_ocupado())
                        time.sleep(0.15)
                    return res
                self.oido.escuchar_dual = _escuchar_dual_envuelto

        if self.cerebro is not None and hasattr(self.cerebro, "responder"):
            orig_responder = self.cerebro.responder
            def _responder_con_cierre_pensando(*a, **kw):
                try:
                    return orig_responder(*a, **kw)
                finally:
                    self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=True)
            self.cerebro.responder = _responder_con_cierre_pensando

        if self.voz is not None and hasattr(self.voz, "hablar"):
            orig_hablar = self.voz.hablar
            def _hablar_con_cierre_pensando(*a, **kw):
                self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=not self._en_pantalla_web_o_ocupado())
                return orig_hablar(*a, **kw)
            self.voz.hablar = _hablar_con_cierre_pensando

    def _configurar_volumen_demo_local(self):
        """Permite variar volumen dinámicamente en Modo Demo (100% normal en Competencia/Intro/Tití, 38% en respuestas demo)."""
        try:
            import pygame
            if not getattr(pygame.mixer.music, "_orbit_local_vol_hook", False):
                orig_play = pygame.mixer.music.play
                robot_ref = self

                def _play_vol(*a, **kw):
                    try:
                        pygame.mixer.music.set_volume(robot_ref._volumen_voz_actual)
                    except Exception:
                        pass
                    return orig_play(*a, **kw)

                pygame.mixer.music.play = _play_vol
                pygame.mixer.music._orbit_local_vol_hook = True
        except Exception:
            pass

    def _en_pantalla_web_o_ocupado(self) -> bool:
        """True cuando Orbit está en Modo Demo, Learn Kari'ña, Vuelos, Dashboard o bailando (NO debe lanzar puentes Q&A)."""
        if getattr(self, "modo_operacion", "") == getattr(self, "MODO_DEMO", "demo"):
            return True
        if getattr(self, "_pantalla_web_local_activa", False):
            return True
        if getattr(self, "modo_aprender_activo", False):
            return True
        if getattr(self, "dashboard_activo", False):
            return True
        if getattr(self, "baile_activo", False):
            return True
        for attr in ("proceso_aprender", "proceso_dashboard"):
            proc = getattr(self, attr, None)
            if proc is not None and proc.poll() is None:
                return True
        return False

    def _es_eco_de_puente(self, texto: str) -> bool:
        """Detecta si el micrófono captó el eco de una de las frases puente propias de Orbit."""
        norm = " ".join("".join(ch for ch in (texto or "").lower() if ch.isalpha() or ch.isspace()).split())
        if len(norm) < 8:
            return False
        for p in self._puentes_norm:
            if norm in p or p in norm:
                return True
        return False

    def _al_terminar_de_escuchar(self):
        """
        Se ejecuta al instante en que termina de escuchar al usuario (antes de transcribir):
          1. Bloquea seguimiento facial (ignora caras mientras procesa) y frena chasis.
          2. Inicia animación de ojos hacia una esquina superior y luego la otra (pensando).
          3. Programa a 300 ms una frase puente pre-cacheada (0 ms) para tapar la espera.
        (Desactivado automáticamente en Learn Kari'ña, Vuelos y Dashboard para evitar eco.)
        """
        if self._en_pantalla_web_o_ocupado():
            return
        with self._pensando_lock:
            self._detener_pensando_locked()
            self._pensando_local_activo = True
            self._puente_disparado_en_turno = False
            self._evento_fin_pensando.clear()
            self.seguir_ojos_activo = False
            if getattr(self, "movimiento", None):
                try:
                    self.movimiento.detener()
                except Exception:
                    pass

            empezar_izq = self._turno_esquina_izq
            self._turno_esquina_izq = not self._turno_esquina_izq

            self._hilo_ojos_pensando = threading.Thread(
                target=self._bucle_ojos_pensando,
                args=(empezar_izq,),
                daemon=True,
                name="OrbitThinkingEyes",
            )
            self._hilo_ojos_pensando.start()

            if not self._sin_voz_local:
                self._timer_puente = threading.Timer(0.30, self._disparar_puente_espera)
                self._timer_puente.daemon = True
                self._timer_puente.start()

    def _bucle_ojos_pensando(self, empezar_izq: bool):
        """Levanta los ojos a una esquina superior y luego a la otra mientras procesa (ignorando caras)."""
        esquinas = [(-0.68, 0.68), (0.68, 0.68)] if empezar_izq else [(0.68, 0.68), (-0.68, 0.68)]
        idx = 0
        try:
            if getattr(self, "cara", None):
                self.cara.cambiar_expresion("pensando")
            while not self._evento_fin_pensando.is_set() and self.ejecutando:
                # Mantener caras ignoradas durante toda la fase de procesamiento
                self.seguir_ojos_activo = False
                gx, gy = esquinas[idx % 2]
                if getattr(self, "cara", None):
                    self.cara.mirar_a(gx, gy)
                idx += 1
                # Esperar 0.80s antes de cambiar a la otra esquina superior (cancelable al instante)
                if self._evento_fin_pensando.wait(0.80):
                    break
        except Exception:
            pass

    def _disparar_puente_espera(self):
        """Lanza a los 300 ms una frase puente pre-cacheada en MP3 (0 ms) para cubrir el procesamiento."""
        with self._pensando_lock:
            if (
                not self._pensando_local_activo
                or self._evento_fin_pensando.is_set()
                or self._sin_voz_local
                or self._en_pantalla_web_o_ocupado()
            ):
                return
            self._puente_disparado_en_turno = True
            self._puente_terminado.clear()

        # Elegir frase puente pre-cacheada sin repetir la anterior inmediatamente
        indices = [i for i in range(len(_FRASES_PUENTE_ESPERA)) if i != self._ultimo_idx_puente]
        idx = random.choice(indices)
        self._ultimo_idx_puente = idx
        frase = _FRASES_PUENTE_ESPERA[idx]
        ruta = buscar_audio_cache(frase)
        if not ruta:
            self._puente_terminado.set()
            return

        print(f"⚡ [Orbit Full Local] Puente de espera (300ms): \"{frase}\"", flush=True)
        try:
            if sys.platform == "darwin":
                proc = subprocess.Popen(["afplay", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                proc.wait(timeout=5.0)
            else:
                try:
                    import pygame
                    if not pygame.mixer.get_init():
                        pygame.mixer.init(frequency=24000, size=-16, channels=1, buffer=512)
                    pygame.mixer.music.load(ruta)
                    pygame.mixer.music.play()
                    t_max = time.time() + 5.0
                    while pygame.mixer.music.get_busy() and time.time() < t_max:
                        time.sleep(0.03)
                except Exception:
                    for cmd in (["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", ruta], ["mpg123", "-q", ruta]):
                        try:
                            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5.0)
                            break
                        except Exception:
                            continue
        except Exception:
            pass
        finally:
            self._puente_terminado.set()

    def _detener_pensando_locked(self):
        self._pensando_local_activo = False
        if self._timer_puente is not None:
            try:
                self._timer_puente.cancel()
            except Exception:
                pass
            self._timer_puente = None
        self._evento_fin_pensando.set()

    def _detener_pensando_post_escucha(self, esperar_puente: bool = True, reactivar_ojos: bool = True):
        """Detiene la animación de ojos pensando, espera fin del puente si aplica y reactiva caras."""
        with self._pensando_lock:
            estaba_activo = self._pensando_local_activo
            hilo = self._hilo_ojos_pensando
            self._detener_pensando_locked()
            self._hilo_ojos_pensando = None

        if hilo is not None and hilo.is_alive() and threading.current_thread() is not hilo:
            hilo.join(timeout=0.3)

        if esperar_puente and not self._puente_terminado.is_set():
            self._puente_terminado.wait(timeout=4.5)
            time.sleep(0.08)

        if reactivar_ojos and estaba_activo:
            self.seguir_ojos_activo = True

    def _lanzar_reaccion_puente(self, idioma="en"):
        """Evita reproducir una segunda frase puente si el puente de 300ms ya se disparó en este turno."""
        if getattr(self, "_puente_disparado_en_turno", False):
            return None
        return super()._lanzar_reaccion_puente(idioma=idioma)

    def _hablar_demo_local(self, texto: str, esperar: bool = True, volumen: float = None):
        """Habla con audio pre-cacheado 0ms y volumen calibrado en Modo Demo."""
        print(f"🤖 Orbit Demo: \"{texto}\"")
        if not self.voz or self._sin_voz_local:
            return
        self._volumen_voz_actual = self._volumen_demo_voz if volumen is None else max(0.05, min(1.0, float(volumen)))
        try:
            self.voz.hablar(texto, idioma="en")
            if esperar:
                self._esperar_voz()
        except Exception as e:
            print(f"⚠️ [Orbit Demo Local] Error al hablar: {e}")

    def _esperar_ventana_demo_local(self, segundos: float, indicacion: str) -> bool:
        """Espera ventana del presentador (ENTER salta al instante, 'salir'/'exit' cancela demo)."""
        print(f"\n🎤 [Orbit Demo] Ventana de {segundos:.0f}s | {indicacion}")
        self.cara.cambiar_expresion("escuchando")
        self.escuchando = True
        if getattr(self, "movimiento", None):
            self.movimiento.detener()
        t0 = time.time()
        try:
            import select
            while self.ejecutando and (time.time() - t0) < segundos:
                if sys.platform != "win32":
                    try:
                        if select.select([sys.stdin], [], [], 0.05)[0]:
                            linea = sys.stdin.readline().strip().lower()
                            if any(w in linea for w in ("desactivar", "cancelar", "salir", "exit", "stop demo")):
                                print("🛑 [Orbit Demo] Demo cancelada por el usuario.")
                                return False
                            break
                    except Exception:
                        time.sleep(0.05)
                else:
                    time.sleep(0.05)
        finally:
            self.escuchando = False
            if getattr(self, "movimiento", None):
                self.movimiento.detener()
        return self.ejecutando

    def _reproducir_cancion_demo_local(self, ruta_audio: str, duracion: float, nombre: str, estilo_baile: int, fade_dur: float = 3.0, volumen: float = 1.0):
        """Idéntico a `orbit_demo.py`: volumen calibrado + fade out + coreografía oficial."""
        if not os.path.isfile(ruta_audio):
            print(f"⚠️ [Orbit Demo] Audio no encontrado: {ruta_audio}")
            return
        import shutil
        vol = max(0.05, min(1.0, float(volumen)))
        fade_st = max(0.5, float(duracion) - float(fade_dur))
        fade_args = ["-af", f"volume={vol:.2f},afade=t=out:st={fade_st:.1f}:d={fade_dur:.1f}"]
        print(f"\n🎶 [Orbit Demo] Reproduciendo {nombre} ({duracion:.0f}s | vol {int(vol*100)}% | fade {fade_dur:.1f}s)...")
        if shutil.which("ffplay"):
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-t", str(duracion)] + fade_args + [ruta_audio]
        elif sys.platform == "darwin":
            cmd = ["afplay", "-v", f"{vol:.2f}", "-t", str(duracion), ruta_audio]
        else:
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-t", str(duracion)] + fade_args + [ruta_audio]

        proc = None
        self.baile_activo = True
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"⚠️ [Orbit Demo] Error lanzando audio: {e}")

        try:
            if getattr(self, "movimiento", None) and hasattr(self.movimiento, "desactivar_tof"):
                self.movimiento.desactivar_tof()
        except Exception:
            pass

        try:
            self._ejecutar_baile_aleatorio(proc=proc, duracion=float(duracion), tipo_baile=estilo_baile)
        finally:
            if getattr(self, "movimiento", None):
                self.movimiento.detener()
                try:
                    if hasattr(self.movimiento, "activar_tof"):
                        self.movimiento.activar_tof()
                    if hasattr(self.movimiento, "consultar_tof"):
                        self.movimiento.consultar_tof()
                except Exception:
                    pass
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=1.0)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.25)
            self.cara.cambiar_expresion("feliz")
            self.cara.dilatar_pupilas(1.0)
            self.cara.mirar_a(0.0, 0.0)
            self.cara.pestaniar()
            self.baile_activo = False

    def _ciclo_conversacion_demo(self):
        """
        Ejecuta exactamente el mismo guion y volúmenes de `orbit_demo.py` (0 ms pre-cacheado):
          - Intro + Chime + Tití Me Preguntó: 100% volumen normal.
          - Respuestas intermedias: 38% (para presentar sin que se superponga la voz).
          - Kari'ña: 45% volumen música.
        Al terminar regresa limpio a MODO COMPETENCIA offline con voz al 100%.
        """
        media_dir = os.path.join(_BASE_DIR, "media")
        try:
            # ── 1. PREGUNTA KARI'ÑA (Ventana 5s) ─────────────────────────────
            if not self._esperar_ventana_demo_local(5.0, 'Di: "Orbit, tell me about the Kariñas and a word in their language"'):
                return
            time.sleep(0.10)

            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            self._hablar_demo_local("What an awesome question!")
            time.sleep(0.10)

            self.cara.dilatar_pupilas(1.15)
            self._hablar_demo_local(
                "The Kari'ña are an ancestral indigenous people from Anzoátegui, Venezuela! "
                "To greet each other, they say 'Aññe'! "
                "Here is a look at the Kari'ña and their traditional Mare-Mare music."
            )

            ruta_img_karina = os.path.join(media_dir, "karina.jpg")
            ruta_audio_karina = os.path.join(media_dir, "karina.mp3")
            if os.path.isfile(ruta_img_karina):
                self.cara.mostrar_imagen(ruta_img_karina)
            self._reproducir_cancion_demo_local(
                ruta_audio_karina, duracion=15.0,
                nombre="Danza Mare-Mare Kari'ña 🇻🇪", estilo_baile=1, fade_dur=3.0,
                volumen=self._volumen_demo_musica,
            )

            # ── 2. COMIDA PR — LA CASITA BLANCA (Ventana 2s) ─────────────────
            self._hablar_demo_local("Want to know where to eat the most authentic Puerto Rican food?")
            if not self._esperar_ventana_demo_local(2.0, 'Di: "Yes!"'):
                return
            time.sleep(0.10)

            ruta_img_casita = os.path.join(media_dir, "casita_blanca.jpg")
            if not os.path.isfile(ruta_img_casita):
                ruta_img_casita = os.path.join(media_dir, "casita_blanca.png")
            if os.path.isfile(ruta_img_casita):
                self.cara.mostrar_imagen(ruta_img_casita)

            self.cara.cambiar_expresion("feliz")
            self._hablar_demo_local(
                "The best place is La Casita Blanca in Santurce, San Juan! "
                "An iconic traditional fonda serving hot broth, crispy bacalaítos, and the best mofongo on the island. "
                "Want a QR code for 15 percent off?"
            )
            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.15)
            self.cara.pestaniar()

            # ── 3. CÓDIGO QR LA CASITA BLANCA (Ventana 2s) ───────────────────
            if not self._esperar_ventana_demo_local(2.0, 'Di: "Yes, show the QR code!"'):
                return
            time.sleep(0.10)

            self._hablar_demo_local(
                "Here is your QR code for 15 percent off at La Casita Blanca with code ORBIT15!",
                esperar=False,
            )
            ruta_qr = os.path.join(media_dir, "qr_casita_blanca.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(media_dir, "casita_blanca_qr.png")
            if os.path.isfile(ruta_qr):
                self.cara.mostrar_imagen(ruta_qr)
                print("🎟️  QR LA CASITA BLANCA EN PANTALLA (Código: ORBIT15 — 15% OFF)")
                try:
                    import historial_orbit
                    total_qr = historial_orbit.registrar_evento_qr(sponsor_id="casita_blanca", qr_code="ORBIT-CASITA", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Casita Blanca registrado (Total: {total_qr}).")
                except Exception:
                    pass
            self._esperar_voz()
            time.sleep(3.0)
            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.2)
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            # ── 4. TITÍ ME PREGUNTÓ — BAD BUNNY (Volumen normal 100%) ────────
            self._hablar_demo_local("Want to hear the most famous song from Puerto Rico?")
            if not self._esperar_ventana_demo_local(2.0, 'Di: "Yes, let\'s dance!"'):
                return
            time.sleep(0.10)

            self._hablar_demo_local("Time to dance! Here is 'Tití Me Preguntó' by Bad Bunny!", volumen=1.0)
            ruta_audio_titi = os.path.join(media_dir, "titi.mp3")
            self._reproducir_cancion_demo_local(
                ruta_audio_titi, duracion=25.0,
                nombre="Tití Me Preguntó - Bad Bunny 🇵🇷", estilo_baile=2, fade_dur=3.5,
                volumen=1.0,
            )

            # ── 5. CIERRE ────────────────────────────────────────────────────
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            self._hablar_demo_local("Do you want to know anything else about Venezuela, Puerto Rico, or our culture?")
            print("\n✅ [Orbit Demo] Presentación WRO 2026 completada. Regresando a MODO COMPETENCIA offline...\n")
        finally:
            self._volumen_voz_actual = 1.0
            self.estado_demo = None
            self.modo_offline = True
            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
            self.estado_actual = self.ESTADO_CONVERSANDO
            self.tiempo_ultima_interaccion = time.time()

    def _ciclo_conversacion(self):
        try:
            return super()._ciclo_conversacion()
        finally:
            self._detener_pensando_post_escucha(esperar_puente=False, reactivar_ojos=True)

    def cambiar_modo_offline(self, activar: bool, decir_anuncio: bool = True):
        """`orbit_full_local.py` stays strictly 100% offline in English."""
        print("🔒 [Orbit Full Local] Dedicated 100% offline English-only mode active.")
        if decir_anuncio and self.voz:
            self.voz.hablar("I am running in dedicated 100 percent offline English mode.", idioma="en")
            self._esperar_voz()

    # ── COMUNICACIÓN BLE CON BASE DE CARGA (MegaPi Estación) ─────────────────
    BLE_CARGA_MAC = os.getenv("ORBIT_CARGA_BLE_MAC", "70:3E:97:EB:3E:80")
    BLE_CARGA_RX_UUID = "0000ffe3-0000-1000-8000-00805f9b34fb"  # Write
    BLE_CARGA_TX_UUID = "0000ffe2-0000-1000-8000-00805f9b34fb"  # Notify
    _BLE_CONFIRMACION_KEYS = (
        "OK", "CARG", "CHARG", "DOCK", "LISTO", "DONE", "FIN",
        "FULL", "READY", "ACK", "CONECT", "CONNECTED",
    )

    def _iniciar_ble_base_carga_continuo(self, comando: str = "A", intervalo_s: float = 1.0):
        """
        Inicia un hilo en segundo plano que mantiene la conexión BLE abierta y envía
        `comando` ('A') en bucle continuo (con reconexión automática) HASTA QUE la
        base confirme acercamiento/carga por BLE o se llame a `detener()`.
        """
        mac = os.getenv("ORBIT_CARGA_BLE_MAC", self.BLE_CARGA_MAC).strip().upper()
        intervalo = max(0.2, float(intervalo_s))
        stop_evt = threading.Event()
        primer_envio_evt = threading.Event()
        confirmado_evt = threading.Event()

        def _es_confirmacion(msg: str) -> bool:
            up = (msg or "").strip().upper()
            if not up:
                return False
            if up in ("B", "C", "1", "OK"):
                return True
            return any(k in up for k in self._BLE_CONFIRMACION_KEYS)

        def _worker():
            try:
                import asyncio
                from bleak import BleakClient
            except Exception as e:
                print(f"⚠️ [BLE Carga] `bleak` no instalado en este entorno ({e}). Continuando sin BLE.")
                return

            def _handle_notify(_sender, data):
                try:
                    msg = data.decode("utf-8", errors="ignore").strip()
                    if msg:
                        print(f"   📡 [Base de Carga BLE]: {msg}")
                        if _es_confirmacion(msg):
                            print(f"   ⚡ [BLE Carga] ¡Base confirmó acercamiento/carga ({msg!r})!")
                            confirmado_evt.set()
                            stop_evt.set()
                except Exception:
                    pass

            async def _loop_async():
                payload = str(comando).encode("utf-8")
                envios = 0
                while not stop_evt.is_set() and not confirmado_evt.is_set() and getattr(self, "ejecutando", True):
                    client = None
                    try:
                        print(f"📡 [BLE Carga] Conectando a base de carga {mac}...")
                        client = BleakClient(mac, timeout=8.0)
                        await client.connect()
                        if not client.is_connected:
                            await asyncio.sleep(1.5)
                            continue
                        print(f"✅ [BLE Carga] Conectado a {mac}. Manteniendo '{comando}' cada {intervalo:.1f}s...")
                        try:
                            await client.start_notify(self.BLE_CARGA_TX_UUID, _handle_notify)
                        except Exception:
                            pass

                        while client.is_connected and not stop_evt.is_set() and not confirmado_evt.is_set() and getattr(self, "ejecutando", True):
                            try:
                                await client.write_gatt_char(self.BLE_CARGA_RX_UUID, payload, response=True)
                            except Exception:
                                await client.write_gatt_char(self.BLE_CARGA_RX_UUID, payload, response=False)
                            envios += 1
                            if envios == 1:
                                print(f"📤 [BLE Carga] Primer '{comando}' enviado a {mac} (señal continua activa).")
                                primer_envio_evt.set()
                            t0 = time.monotonic()
                            while (time.monotonic() - t0) < intervalo:
                                if stop_evt.is_set() or confirmado_evt.is_set() or not getattr(self, "ejecutando", True):
                                    break
                                await asyncio.sleep(0.1)
                    except Exception as e:
                        if not stop_evt.is_set():
                            print(f"⚠️ [BLE Carga] Error BLE ({e}), reintentando en 1.5s...")
                            t0 = time.monotonic()
                            while (time.monotonic() - t0) < 1.5 and not stop_evt.is_set():
                                await asyncio.sleep(0.1)
                    finally:
                        if client and client.is_connected:
                            try:
                                await client.stop_notify(self.BLE_CARGA_TX_UUID)
                            except Exception:
                                pass
                            try:
                                await client.disconnect()
                            except Exception:
                                pass
                            print("🔌 [BLE Carga] Desconectado limpiamente.")

            loop = asyncio.new_event_loop()
            try:
                asyncio.set_event_loop(loop)
                loop.run_until_complete(_loop_async())
            finally:
                loop.close()

        hilo = threading.Thread(target=_worker, daemon=True)
        hilo.start()

        def _detener(timeout: float = 4.0):
            stop_evt.set()
            if hilo.is_alive():
                hilo.join(timeout=timeout)

        return {
            "esperar_primer_envio": lambda timeout=6.0: primer_envio_evt.wait(timeout=timeout),
            "confirmado": confirmado_evt,
            "detener": _detener,
        }

    def _cargar_config_carga_json(self) -> dict:
        """Lee en vivo `ORBITPRV2.0/calibracion_carga.json` para calibrar tiempos por lugar sin tocar código."""
        cfg = {
            "tiempo_giro_90_der_s": 0.80,
            "tiempo_giro_90_izq_s": 0.80,
            "vel_giro_pwm": 250,
            "tiempo_reversa_s": 3.0,
            "tiempo_avance_s": 3.0,
            "vel_recto_pwm": 240,
            "pausa_carga_s": 10.0,
            "ble_mac": self.BLE_CARGA_MAC,
            "ble_comando": "A",
            "ble_intervalo_s": 1.0,
        }
        ruta = os.path.join(_BASE_DIR, "calibracion_carga.json")
        if os.path.isfile(ruta):
            try:
                import json
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
            except Exception as e:
                print(f"⚠️ [Modo Carga] No se pudo leer calibracion_carga.json ({e}), usando valores por defecto.")
        return cfg

    def _ejecutar_busqueda_base_carga(self, idioma="en"):
        """
        Rutina autónoma de carga (Charge / Charger) unificada con `test_charger.py`
        y calibrada en vivo desde `ORBITPRV2.0/calibracion_carga.json`:
          1. Radar ToF 360° fluido (B: 250–750 mm, centrado 1.35 s, confirmación 3.0 s).
          2. Conexión BLE a la base (`70:3E:97:EB:3E:80`) y envío único de 'A' (rojo -> verde).
          3. Reversa con parada exacta por `BLE DIST <= 100 mm` (+ respaldo ToF B).
          4. Espera cargando `pausa_carga_s` (10 s) y salida fluida (`tiempo_giro_salida_s`).
        """
        from test_charger import ejecutar_carga_autonoma

        self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=False)
        self.seguir_ojos_activo = False
        self.baile_activo = True
        if getattr(self, "movimiento", None):
            self.movimiento.detener()
            try:
                if hasattr(self.movimiento, "desactivar_tof"):
                    self.movimiento.desactivar_tof()
            except Exception:
                pass

        def _hablar_local(texto: str, _idi: str = "en"):
            if self.voz and not self._sin_voz_local:
                self.voz.hablar(texto, idioma="en")
                self._esperar_voz()

        try:
            ejecutar_carga_autonoma(
                movimiento=getattr(self, "movimiento", None),
                hablar_fn=_hablar_local,
                cara=getattr(self, "cara", None),
                idioma="en",
                cancelar_fn=lambda: not getattr(self, "ejecutando", True),
                modo_offline=True,
            )
        finally:
            if getattr(self, "movimiento", None):
                self.movimiento.detener()
                try:
                    if hasattr(self.movimiento, "activar_tof"):
                        self.movimiento.activar_tof()
                    if hasattr(self.movimiento, "consultar_tof"):
                        self.movimiento.consultar_tof()
                except Exception:
                    pass
            self.baile_activo = False
            self.seguir_ojos_activo = True
            self.tiempo_ultima_interaccion = time.time()
            self.tiempo_ultimo_rostro = time.time()

    def _ejecutar_accion_especial(self, accion: str, idioma: str):
        """Extiende las acciones de OrbitFullRobot para soportar `abrir_vuelos` y proteger pantallas web de puentes Q&A."""
        if accion == "abrir_vuelos":
            print("✈️ [Orbit Full Local] Abriendo interfaz de Vuelos y Aeropuerto...")
            self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=False)
            self._pantalla_web_local_activa = True
            try:
                self._abrir_modo_vuelos(idioma=idioma)
                self._esperar_comando_cerrar_vuelos(idioma=idioma)
            finally:
                self._pantalla_web_local_activa = False
            return
        if accion == "abrir_aprender_karina":
            self._detener_pensando_post_escucha(esperar_puente=True, reactivar_ojos=False)
            self._pantalla_web_local_activa = True
            try:
                return super()._ejecutar_accion_especial(accion, idioma)
            finally:
                self._pantalla_web_local_activa = False
        return super()._ejecutar_accion_especial(accion, idioma)


def main():
    parser = argparse.ArgumentParser(
        description="Orbit Full Local — Complete Autonomous Robot 100% Offline (English Only)"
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
        help="English Whisper model: tiny.en or base.en (default: tiny.en on Pi, base.en on desktop)",
    )
    parser.add_argument("--pausa", type=float, default=1.2, help="STT silence pause in seconds (default: 1.2s)")
    parser.add_argument("--modelo", type=str, default=None, help="Local Ollama model (e.g. llama3.2, qwen2.5:0.5b)")
    parser.add_argument("--texto", action="store_true", help="Use keyboard instead of Whisper microphone")
    parser.add_argument("--sin-voz", action="store_true", help="Disable spoken audio output")
    parser.add_argument("--sin-vosk", action="store_true", help="Disable parallel Vosk EN ensemble (Whisper only)")
    parser.add_argument("--sin-moonshine", action="store_true", help="Disable Moonshine EN primary STT and use Whisper/Vosk")
    args = parser.parse_args()

    robot = OrbitFullLocal(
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
