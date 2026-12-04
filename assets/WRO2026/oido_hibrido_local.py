#!/usr/bin/env python3
"""
=============================================================================
🔀 OIDO_HIBRIDO_LOCAL.PY — Ensemble STT 100% Offline (Whisper + Vosk en Paralelo)
=============================================================================
Combina Faster-Whisper (`base.en`) + Vosk (`vosk-model-small-en-us-0.15`) sobre
EL MISMO audio capturado en RAM y los ejecuta en paralelo (0 ms de latencia extra):

  1. Captura una sola vez con el VAD adaptativo + AGC de `OidoWhisperLocal`.
  2. Lanza Whisper (Transformer) y Vosk (Kaldi) en paralelo en 2 hilos.
  3. Muestra en consola exactamente qué leyó cada motor para comparar en vivo.
  4. Un árbitro inteligente puntúa ambas transcripciones contra las 124 tarjetas
     y comandos de `CerebroLocal` (vuelos, QR, canciones, Bolívar, Kari'ña, etc.)
     y elige automáticamente la más precisa.

Si Vosk o su modelo no están instalados, degrada limpiamente a solo Whisper.
=============================================================================
"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
import time
import numpy as np

from oido_whisper_local import OidoWhisperLocal

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ORBIT_DIR = os.path.dirname(_BASE_DIR)


def _buscar_modelo_vosk_en() -> str:
    candidatos = [
        os.getenv("ORBIT_VOSK_MODEL_EN", ""),
        "~/.cache/vosk/vosk-model-small-en-us-0.15",
        os.path.join(_BASE_DIR, "vosk-model-small-en-us-0.15"),
        os.path.join(_ORBIT_DIR, "vosk-model-small-en-us-0.15"),
        os.path.join(_ORBIT_DIR, "IA", "vosk-model-small-en-us-0.15"),
        os.path.join(_ORBIT_DIR, "IA", "VOZ", "vosk-model-small-en-us-0.15"),
        "~/vosk-model-small-en-us-0.15",
    ]
    for ruta in candidatos:
        if not ruta:
            continue
        exp = os.path.expanduser(ruta)
        if os.path.isdir(exp):
            return exp
    return None


class OidoHibridoLocal:
    """
    Motor STT Ensemble 100% offline: Faster-Whisper + Vosk EN en paralelo
    con comparación visible en consola y árbitro semántico por intención.
    """

    def __init__(
        self,
        whisper_model: str = None,
        pausa_silencio_defecto: float = 1.2,
        evaluador=None,
        usar_vosk: bool = True,
    ):
        self.evaluador = evaluador
        self.ultimo_idioma = "en"
        self.samplerate = 16000

        # 1. Motor principal: Faster-Whisper (`base.en`)
        self.whisper = OidoWhisperLocal(
            model_size=whisper_model,
            pausa_silencio_defecto=pausa_silencio_defecto,
        )
        self.disponible = self.whisper.disponible
        self.model_size = getattr(self.whisper, "model_size", whisper_model or "base.en")

        # 2. Motor paralelo: Vosk EN (Kaldi ~150 ms)
        self.vosk_model = None
        self._vosk_cls = None
        if usar_vosk:
            self._cargar_vosk()
        self.vosk_activo = self.vosk_model is not None

        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="OrbitSTT")

    def _cargar_vosk(self):
        ruta = _buscar_modelo_vosk_en()
        if not ruta:
            print("ℹ️ [Híbrido STT] Modelo Vosk EN no encontrado en ~/.cache/vosk/ (operando solo con Whisper).")
            print("   💡 Para activar la fusión Whisper+Vosk, descarga el modelo (40 MB):")
            print("      mkdir -p ~/.cache/vosk && curl -L https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o /tmp/vosk_en.zip && unzip -q /tmp/vosk_en.zip -d ~/.cache/vosk && rm /tmp/vosk_en.zip")
            return
        try:
            import vosk
            vosk.SetLogLevel(-1)
            t0 = time.time()
            self.vosk_model = vosk.Model(ruta)
            self._vosk_cls = vosk.KaldiRecognizer
            print(f"✅ [Híbrido STT] Vosk EN cargado en RAM en {time.time() - t0:.2f}s (Ensemble Whisper + Vosk ACTIVO).")
        except Exception as e:
            print(f"⚠️ [Híbrido STT] No se pudo cargar Vosk ({e}); operando solo con Whisper.")
            self.vosk_model = None

    def transcribir_vosk_pcm(self, pcm_i16: bytes) -> str:
        if self.vosk_model is None or self._vosk_cls is None or not pcm_i16:
            return ""
        try:
            rec = self._vosk_cls(self.vosk_model, self.samplerate)
            rec.SetWords(False)
            # Alimentar en bloques de 4000 bytes (125ms)
            step = 4000
            for i in range(0, len(pcm_i16), step):
                rec.AcceptWaveform(pcm_i16[i : i + step])
            res = json.loads(rec.FinalResult() or "{}")
            return (res.get("text") or "").strip()
        except Exception:
            return ""

    def elegir_mejor_transcripcion(self, txt_whisper: str, txt_vosk: str) -> tuple:
        """
        Compara Whisper vs Vosk usando el evaluador de intención de CerebroLocal.
        Retorna (texto_elegido, motor_ganador, motivo).
        """
        w = (txt_whisper or "").strip()
        v = (txt_vosk or "").strip()

        if not w and not v:
            return "", "ninguno", "sin voz clara"
        if w and not v:
            return w, "Whisper", "único con texto"
        if v and not w:
            return v, "Vosk", "rescató audio vacío en Whisper"

        if w.lower().strip(".,!? ") == v.lower().strip(".,!? "):
            return w, "Whisper+Vosk", "ambos coinciden"

        if callable(self.evaluador):
            sw, lw = self.evaluador(w)
            sv, lv = self.evaluador(v)
            if sv > sw:
                return v, "Vosk", f"mejor coincidencia ({lv} [{sv}] > {lw} [{sw}])"
            if sw > sv:
                return w, "Whisper", f"mejor coincidencia ({lw} [{sw}] > {lv} [{sv}])"
            # Empate de puntaje: preferir Whisper (mejor puntuación/gramática)
            etq_empate = lw if lw == lv else f"{lw} vs {lv}"
            return w, "Whisper", f"empate ({etq_empate} [{sw}]) → prioridad gramática Whisper"

        # Sin evaluador externo: preferir Whisper
        return w, "Whisper", "por defecto"

    def transcribir_hibrido(self, audio_f32: np.ndarray, pcm_i16: bytes) -> tuple:
        """Ejecuta Whisper y Vosk en paralelo sobre el mismo audio y devuelve (texto_ganador, txt_w, txt_v)."""
        if self.vosk_model is None:
            t0 = time.time()
            txt_w = self.whisper.transcribir_array(audio_f32)
            ms_w = (time.time() - t0) * 1000.0
            if txt_w:
                print(f"👂 [Whisper '{self.whisper.model_size}' ({ms_w:.0f} ms)]: \"{txt_w}\"")
            else:
                print(f"ℹ️ [Whisper ({ms_w:.0f} ms)] Sin habla clara detectada.")
            return txt_w, txt_w, ""

        def _run_whisper():
            t0 = time.time()
            res = self.whisper.transcribir_array(audio_f32)
            return res, (time.time() - t0) * 1000.0

        def _run_vosk():
            t0 = time.time()
            res = self.transcribir_vosk_pcm(pcm_i16)
            return res, (time.time() - t0) * 1000.0

        fut_w = self._pool.submit(_run_whisper)
        fut_v = self._pool.submit(_run_vosk)
        txt_w, ms_w = fut_w.result()
        txt_v, ms_v = fut_v.result()

        print(f"👂 [Whisper '{self.whisper.model_size}' ({ms_w:.0f} ms)]: \"{txt_w}\"")
        print(f"👂 [Vosk    'en-us'   ({ms_v:.0f} ms)]: \"{txt_v}\"")

        ganador, motor, motivo = self.elegir_mejor_transcripcion(txt_w, txt_v)
        if ganador:
            print(f"🔀 [Híbrido STT] Elegido {motor} ({motivo}) → \"{ganador}\"")
        else:
            print("ℹ️ [Híbrido STT] Sin habla clara detectada.")
        return ganador, txt_w, txt_v

    def escuchar(self, timeout=15.0, pausa_silencio=None, **kwargs) -> tuple:
        return self.escuchar_dual(timeout=timeout, pausa_silencio=pausa_silencio, **kwargs)

    def escuchar_dual(self, timeout=15.0, pausa_silencio=None, callback_fin_audio=None, forzar_offline=True, **kwargs) -> tuple:
        cb = callback_fin_audio if callable(callback_fin_audio) else getattr(self, "callback_fin_audio_defecto", None)
        audio_f32, pcm_i16, dur, texto_teclado = self.whisper.capturar_audio(
            timeout=timeout,
            pausa_silencio=pausa_silencio,
            callback_fin_audio=cb,
            max_duracion=float(kwargs.get("max_duracion", 9.0)),
        )
        if texto_teclado:
            return texto_teclado, "en"
        if audio_f32 is None:
            return "", "en"

        if self.vosk_model is not None:
            print(f"🎙️ [Híbrido STT] Audio capturado ({dur:.1f}s). Comparando Whisper + Vosk...", flush=True)
        else:
            print(f"🎙️ [Local Whisper] Audio captured ({dur:.1f}s). Transcribing...", flush=True)
        ganador, _w, _v = self.transcribir_hibrido(audio_f32, pcm_i16)
        self.ultimo_idioma = "en"
        return ganador, "en"

    def cerrar(self):
        try:
            self._pool.shutdown(wait=False)
        except Exception:
            pass
        self.whisper.cerrar()
