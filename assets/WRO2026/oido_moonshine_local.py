#!/usr/bin/env python3
"""
=============================================================================
🌙 OIDO_MOONSHINE_LOCAL.PY — Oído 100% Offline con Moonshine Voice (SOLO INGLÉS)
=============================================================================
Motor STT principal para el modo offline de Orbit (`orbit_full_local.py`,
`orbit_full_local_sin_tof.py` y `orbit_local_chat.py`):

  - Bloqueado estrictamente a **INGLÉS (`language="en"`)** para evitar
    confusiones con español y maximizar precisión.
  - NO carga Faster-Whisper ni Vosk en RAM (libera CPU y memoria en Pi 5).
  - Captura de audio limpia con VAD adaptativo (piso de ruido + pico de voz),
    pre-roll de 700 ms, normalización suave sin clipping (máx 2.5x) y relleno
    de silencio de 0.25s para que Moonshine cierre siempre la última palabra.
  - Compatible 100% con la interfaz de Orbit (`escuchar`, `escuchar_dual`,
    `callback_fin_audio`, entrada por teclado simultánea y `cerrar`).
=============================================================================
"""

from collections import deque
import os
import re
import select
import sys
import time
import numpy as np

try:
    import sounddevice as sd
except ImportError:
    sd = None

_RUIDOS_VACIOS = {
    "", "uh", "um", "hm", "hmm", "ah", "eh", "oh", "mm", "mhm",
    "you", "the", "a", "i", "thanks for watching", "thank you for watching",
}


class OidoMoonshineLocal:
    """
    Oído offline rápido con Moonshine Voice estrictamente en INGLÉS (`en`).
    """

    def __init__(self, pausa_silencio_defecto: float = 1.2):
        self.disponible = False
        self.ultimo_idioma = "en"
        self.model_size = "moonshine-en"
        self.samplerate = 16000
        self.pausa_silencio_defecto = float(pausa_silencio_defecto)
        self._transcriber = None
        self._lineas = []
        self._parcial = ""

        if sd is None:
            print("⚠️ [Moonshine EN] `sounddevice` no instalado.")
            return

        if not self._cargar_moonshine_en():
            return

        # Verificar que exista un dispositivo de entrada de audio válido
        try:
            sd.query_devices(kind="input")
            self.disponible = True
        except Exception as e:
            print(f"⚠️ [Moonshine EN] Micrófono no disponible ({e}).")
            self.disponible = False

    def _registrar_callbacks(self, obj):
        def _on_line(line):
            txt = getattr(line, "text", str(line)).strip()
            if txt:
                self._lineas.append(txt)

        def _on_text(text):
            txt = str(text or "").strip()
            if txt:
                self._parcial = txt

        if hasattr(obj, "on_line"):
            try:
                obj.on_line(_on_line)
            except Exception:
                pass
        if hasattr(obj, "on_text"):
            try:
                obj.on_text(_on_text)
            except Exception:
                pass

    def _cargar_moonshine_en(self) -> bool:
        try:
            import moonshine_voice as mv
        except Exception as e:
            print(f"ℹ️ [Moonshine EN] `moonshine_voice` no disponible ({e}).")
            return False

        t0 = time.time()
        errores = []

        # 1. API moderna encadenable estrictamente en INGLÉS (`en`)
        if hasattr(mv, "Transcriber"):
            try:
                t = mv.Transcriber()
                if hasattr(t, "language"):
                    t = t.language("en")
                self._registrar_callbacks(t)
                if hasattr(t, "load"):
                    t.load()
                self._transcriber = t
                print(f"✅ [Moonshine EN] Modelo inglés cargado 100% OFFLINE en {time.time() - t0:.2f}s.")
                return True
            except Exception as e:
                errores.append(f"Transcriber(en): {e}")

        # 2. API `get_model_for_language("en")` + `Transcriber(model_path, model_arch)`
        if hasattr(mv, "get_model_for_language") and hasattr(mv, "Transcriber"):
            try:
                model_path, model_arch = mv.get_model_for_language("en")
                t = mv.Transcriber(model_path=model_path, model_arch=model_arch)
                self._registrar_callbacks(t)
                self._transcriber = t
                print(f"✅ [Moonshine EN] Modelo inglés cargado 100% OFFLINE en {time.time() - t0:.2f}s.")
                return True
            except Exception as e:
                errores.append(f"get_model_for_language(en): {e}")

        # 3. Extraer transcriber interno de `MicTranscriber().language("en")` sin abrir mic
        if hasattr(mv, "MicTranscriber"):
            try:
                mic = mv.MicTranscriber()
                if hasattr(mic, "language"):
                    mic = mic.language("en")
                self._registrar_callbacks(mic)
                if hasattr(mic, "load"):
                    mic.load()
                inner = getattr(mic, "transcriber", None) or getattr(mic, "_transcriber", None) or mic
                if inner is not mic:
                    self._registrar_callbacks(inner)
                self._transcriber = inner
                print(f"✅ [Moonshine EN] Cargado vía MicTranscriber (en) en {time.time() - t0:.2f}s.")
                return True
            except Exception as e:
                errores.append(f"MicTranscriber(en): {e}")

        print(f"⚠️ [Moonshine EN] No se pudo cargar ({' | '.join(errores)}).")
        return False

    @staticmethod
    def _extraer_texto(resultado) -> str:
        if resultado is None:
            return ""
        if isinstance(resultado, str):
            return resultado.strip()
        if hasattr(resultado, "lines"):
            partes = [getattr(l, "text", str(l)).strip() for l in resultado.lines]
            return " ".join(p for p in partes if p).strip()
        if hasattr(resultado, "text"):
            return str(resultado.text).strip()
        if isinstance(resultado, (list, tuple)):
            partes = [getattr(x, "text", str(x)).strip() for x in resultado]
            return " ".join(p for p in partes if p).strip()
        return str(resultado).strip()

    @staticmethod
    def _limpiar_texto(texto: str) -> str:
        s = re.sub(r"\s+", " ", (texto or "").strip())
        if not s:
            return ""
        clave = re.sub(r"[^a-z\s]", "", s.lower()).strip()
        if clave in _RUIDOS_VACIOS or len(clave) < 2:
            return ""
        return s

    def transcribir_array(self, audio_f32: np.ndarray) -> str:
        """Transcribe un arreglo float32 a 16 kHz mono usando Moonshine EN."""
        if not self.disponible or self._transcriber is None or audio_f32 is None or len(audio_f32) == 0:
            return ""
        t = self._transcriber
        arr = np.asarray(audio_f32, dtype=np.float32).flatten()

        # Normalización suave sin clipping + 0.25s de silencio a los lados
        peak = float(np.max(np.abs(arr))) if len(arr) else 0.0
        if 0.01 < peak < 0.65:
            gain = min(2.5, 0.70 / peak)
            arr = np.clip(arr * gain, -0.95, 0.95)
        pad = np.zeros(int(self.samplerate * 0.25), dtype=np.float32)
        audio_arr = np.concatenate([pad, arr, pad])

        # 1. `transcribe_without_streaming(audio, sample_rate)`
        if hasattr(t, "transcribe_without_streaming"):
            for datos in (audio_arr, audio_arr.tolist()):
                try:
                    txt = self._extraer_texto(t.transcribe_without_streaming(datos, self.samplerate))
                    if txt:
                        return self._limpiar_texto(txt)
                except TypeError:
                    continue
                except Exception as e:
                    print(f"⚠️ [Moonshine EN] Error en transcribe_without_streaming: {e}")
                    break

        # 2. API directa `start()` + `add_audio(chunk, sample_rate)` + `stop()`
        if hasattr(t, "add_audio"):
            try:
                self._lineas.clear()
                self._parcial = ""
                if hasattr(t, "start"):
                    t.start()
                silencio_fin = np.zeros(int(self.samplerate * 0.35), dtype=np.float32)
                full = np.concatenate([audio_arr, silencio_fin])
                chunk = int(self.samplerate * 0.1)  # 100 ms
                for i in range(0, len(full), chunk):
                    trozo = full[i : i + chunk]
                    try:
                        t.add_audio(trozo, self.samplerate)
                    except TypeError:
                        t.add_audio(trozo.tolist(), self.samplerate)
                if hasattr(t, "stop"):
                    t.stop()
                txt = " ".join(self._lineas).strip() or self._parcial.strip()
                return self._limpiar_texto(txt)
            except Exception as e:
                print(f"⚠️ [Moonshine EN] Error en add_audio: {e}")

        # 3. `transcribe(audio, sample_rate)`
        if hasattr(t, "transcribe"):
            for args in ((audio_arr, self.samplerate), (audio_arr.tolist(), self.samplerate), (audio_arr,)):
                try:
                    return self._limpiar_texto(self._extraer_texto(t.transcribe(*args)))
                except TypeError:
                    continue
                except Exception as e:
                    print(f"⚠️ [Moonshine EN] Error en transcribe: {e}")
                    return ""

        return ""

    def capturar_audio(
        self,
        timeout: float = 15.0,
        pausa_silencio: float = None,
        callback_fin_audio=None,
        max_duracion: float = 9.0,
    ) -> tuple:
        """
        Captura un turno de voz con VAD adaptativo sin saturación.
        Retorna (audio_f32, duracion_s, texto_teclado).
        """
        if not self.disponible or sd is None:
            return None, 0.0, ""

        pausa = float(pausa_silencio if pausa_silencio is not None else self.pausa_silencio_defecto)
        block_dur = 0.05  # 50 ms
        blocksize = int(self.samplerate * block_dur)
        preroll = deque(maxlen=14)  # 700 ms pre-roll
        frames = []
        rms_ventana = deque(maxlen=30)

        hablando = False
        t_inicio = time.time()
        t_inicio_voz = None
        t_ultimo_sonido = None
        pico_voz = 0.0

        try:
            with sd.InputStream(
                samplerate=self.samplerate,
                channels=1,
                dtype="int16",
                blocksize=blocksize,
            ) as stream:
                # Calibración rápida del ruido ambiente (0.25s)
                cal_vals = []
                for _ in range(5):
                    data, _ = stream.read(blocksize)
                    cal_vals.append(float(np.sqrt(np.mean(data.astype(np.float32) ** 2))))
                piso_ruido = float(np.median(cal_vals)) if cal_vals else 120.0
                for v in cal_vals:
                    rms_ventana.append(v)

                while True:
                    ahora = time.time()
                    # Permitir escribir en consola en paralelo
                    try:
                        if sys.stdin and sys.stdin.isatty():
                            rlist, _, _ = select.select([sys.stdin], [], [], 0)
                            if rlist:
                                linea = sys.stdin.readline().strip()
                                if linea:
                                    return None, 0.0, linea
                    except Exception:
                        pass

                    if not hablando and (ahora - t_inicio) > timeout:
                        return None, 0.0, ""

                    data, _ = stream.read(blocksize)
                    chunk_i16 = data.copy().reshape(-1)
                    rms = float(np.sqrt(np.mean(chunk_i16.astype(np.float32) ** 2)))

                    if not hablando:
                        rms_ventana.append(rms)
                        piso_ruido = float(np.percentile(list(rms_ventana), 25))
                        umbral_inicio = max(piso_ruido * 1.9 + 65.0, 170.0)
                        preroll.append(chunk_i16)
                        if rms >= umbral_inicio:
                            hablando = True
                            t_inicio_voz = ahora
                            t_ultimo_sonido = ahora
                            pico_voz = rms
                            frames.extend(preroll)
                            preroll.clear()
                    else:
                        frames.append(chunk_i16)
                        if rms > pico_voz:
                            pico_voz = rms
                        umbral_fin = max(piso_ruido * 1.35 + 45.0, pico_voz * 0.22)
                        if rms >= umbral_fin:
                            t_ultimo_sonido = ahora

                        dur_voz = ahora - t_inicio_voz
                        silencio_actual = ahora - t_ultimo_sonido
                        if silencio_actual >= pausa or dur_voz >= max_duracion:
                            break
        except Exception as e:
            print(f"⚠️ [Moonshine EN] Error capturando micrófono: {e}")
            return None, 0.0, ""

        if not frames:
            return None, 0.0, ""

        pcm_all = np.concatenate(frames)
        dur = len(pcm_all) / float(self.samplerate)
        if dur < 0.35:
            return None, dur, ""

        cb = callback_fin_audio if callable(callback_fin_audio) else getattr(self, "callback_fin_audio_defecto", None)
        if callable(cb):
            try:
                cb()
            except Exception:
                pass

        audio_f32 = pcm_all.astype(np.float32) / 32768.0
        return audio_f32, dur, ""

    def escuchar(self, timeout=15.0, pausa_silencio=None, **kwargs) -> tuple:
        return self.escuchar_dual(timeout=timeout, pausa_silencio=pausa_silencio, **kwargs)

    def escuchar_dual(
        self,
        timeout=15.0,
        pausa_silencio=None,
        callback_fin_audio=None,
        forzar_offline=True,
        **kwargs,
    ) -> tuple:
        audio_f32, dur, texto_teclado = self.capturar_audio(
            timeout=timeout,
            pausa_silencio=pausa_silencio,
            callback_fin_audio=callback_fin_audio,
            max_duracion=float(kwargs.get("max_duracion", 9.0)),
        )
        if texto_teclado:
            return texto_teclado, "en"
        if audio_f32 is None:
            return "", "en"

        print(f"🎙️ [Moonshine EN] Audio captured ({dur:.1f}s). Transcribing...", flush=True)
        t0 = time.time()
        texto = self.transcribir_array(audio_f32)
        ms = (time.time() - t0) * 1000.0
        if texto:
            print(f"👂 [Moonshine 'en' ({ms:.0f} ms)]: \"{texto}\"")
        else:
            print(f"ℹ️ [Moonshine 'en' ({ms:.0f} ms)] No clear speech detected.")
        self.ultimo_idioma = "en"
        return texto, "en"

    def cerrar(self):
        self._transcriber = None
