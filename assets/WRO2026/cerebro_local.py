#!/usr/bin/env python3
"""
=============================================================================
🧠 CEREBRO_LOCAL.PY — Orbit Online-Style 100% Offline Brain (AI offline)
=============================================================================
Completely independent from the online brain (`AI online/cerebro_v4.py`):
- ZERO cloud API calls, strictly English-only (`language = "en"`).
- Mirrors Orbit Online's exact conversational style:
  • 2 to 3 warm, verified sentences + 1 curious closing question at the end.
  • 120 pre-verified Q&A cards (`banco_preguntas_local.py`) covering identity,
    Golden Codex, HERO, WRO 2026, Venezuela, Puerto Rico, Kari'ña & Taíno
    translations, all 9 real songs + dances, and all B2B sponsor QRs.
  • Full `accion_pendiente` integration with `orbit_full_local.py` and
    `orbit_full_local_sin_tof.py` (QRs in eyes + local B2B logging, music +
    calibrated dances, eye photos, Learn Kari'ña).
  • Natural conversational follow-ups: saying "yes / sure" advances to the
    proposed QR, song, or next cultural topic; saying "no" pivots warmly!
- Pre-warmed local Ollama (`keep_alive="30m"`) with online-style closing
  question + strict anti-politics guard for open questions outside the 120 cards.
=============================================================================
"""

import difflib
import json
import os
import random
import re
import sys
import threading
import unicodedata
import urllib.request

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ORBIT_DIR = os.path.dirname(_BASE_DIR)
_IA_DIR = os.path.join(_ORBIT_DIR, "IA")
for _p in (_IA_DIR, _BASE_DIR, _ORBIT_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from rag_conocimiento import BaseConocimiento
from banco_preguntas_local import BANCO_PREGUNTAS_LOCAL, INDICE_BANCO_POR_ID

CHISTES_EN = [
    "Why did the Venezuelan empanada cross the road? Because it wanted to meet a Puerto Rican mofongo for dinner! Would you like to hear a song and watch me dance next?",
    "Why are robots great cultural ambassadors? Because we never forget a good story and always stay charged up! Want to explore Venezuela or Puerto Rico next?",
    "Why is baseball so loved in Venezuela and Puerto Rico? Because even the toughest challenges get knocked out of the park! Would you like to hear about baseball legends like Roberto Clemente or Miguel Cabrera?",
]

_BLOQUEO_SALIDA_LOCAL = (
    "political", "politics", "instability", "inequality", "crisis", "regime",
    "dictator", "sanction", "maduro", "chavez", "united states and brazil",
    "11 states", "36 million", "as an ai", "language model",
)

# Mensajes breves cuando el usuario dice "yes" a una acción multimedia directa
_ANUNCIOS_ACCION_SI = {
    "mostrar_karina": "Awesome! Showing the indigenous people of Venezuela and playing their traditional chant right now!",
    "reproducir_alma": "Let's go! Playing Soul of the Plains and dancing for you right now!",
    "reproducir_pr_pop": "Awesome choice! Playing Titi Asked Me by Bad Bunny and dancing right now!",
    "abrir_aprender_karina": "Wonderful! Opening Learn with Orbit on my screen so you can practice the indigenous language!",
}

_PIVOTE_NO_RESPUESTAS = [
    ("No problem at all! Would you rather hear a fun joke or let me play one of my 9 songs and dance?", "catalogo_musica"),
    ("Totally fine! How about exploring Puerto Rico's glowing bioluminescent bays or Venezuela's Angel Falls instead?", "bahias_biolum"),
    ("No worries! Would you like to see a discount QR code on my eyes or learn an indigenous greeting?", "hola_karina_taino"),
]

# Prioridad de búsqueda: primero QRs explícitos, luego música/gente/temas específicos, y al final país general
_IDS_PRIORIDAD_ALTA = {
    "qr_casita_blanca", "casita_blanca", "qr_deleite", "qr_chocobar", "qr_hacienda", "qr_toroverde",
    "qr_paramo", "qr_cacao", "qr_canaima", "qr_source", "qr_general",
    "play_alma_llanera", "play_caballo_viejo", "play_venezuela_song", "play_rawayana",
    "play_viejo_san_juan", "play_verde_luz", "play_preciosa", "play_titi_bad_bunny",
    "play_we_will_rock_you", "play_karina_chant", "bailar_ahora",
    "musica_venezuela", "musica_puerto_rico", "catalogo_musica",
    "karina_pueblo", "taino_pueblo",
    "gente_venezuela", "gente_puerto_rico",
    "abrir_aprender_karina_card", "abrir_vuelos_aeropuerto", "hola_karina_taino", "gracias_karina_taino",
    "te_quiero_indigena", "palabras_amigos_agua", "famosos_lecheria",
    "playas_venezuela", "flamenco_culebra",
}

_IDS_PRIORIDAD_BAJA = {"venezuela_general", "puerto_rico_general"}


# Reparación fonética para transcripciones STT (Moonshine / Whisper) en inglés
_REPARACIONES_WHISPER_ES = [
    (r"kari['’`´]na|\bkareena?s?\b|\bcareena?s?\b|\bkarinya\b|\bcarinya\b", "karina"),
    (r"\bpuerto rico['’`´]s\b", "puerto rican"),
    (r"\bvenezuela['’`´]s\b", "venezuelan"),
    (r"\b(venezuelan?|puerto ric(?:o|an))\s+(school|cone\s+food|cool\s+chair|coal\s+chair|colder|sculptor)\b", r"\1 culture"),
    (r"\b(t\.?\s*t\.?\s+me|td\s+me|titty\s+me|tea\s+tea\s+me|did\s+he\s+me|tady\s+me)\b", "titi me pregunto"),
    (r"\b(pr[ae]g[ou]nt[oa]\w*)\b", "titi me pregunto"),
    (r"\balma\s+(janera|yanera|lanera|gener\w*|janette|neta)\b", "alma llanera"),
    (r"\bi'?m\s+a\s+(janera|yanera|lanera)\b", "alma llanera"),
    (r"\b(cabayo|cavallo|carvalho|kabayo|cavalier|cavag\w*|cabag\w*)\s*(viejo|biejo|vieja|bejo|bienco)?\b", "caballo viejo"),
    (r"\bcaballo\s+(biejo|vieja|bejo|bienco)\b", "caballo viejo"),
    (r"\b(verde|berde|better\s+than|where\s+the|bear\s+the)\s+(lose|loose|luce|luis|luz)\b", "verde luz"),
    (r"\b\w*r[aei]ciosa\b|\b\w*press?iosa\b|\bprecios\b", "preciosa"),
    (r"\b(in\s+my|en\s+me|in\s+me|in\s+mib\w*)\s*,?\s*(viejo|biejo|old)?\s*,?\s*san\s+juan\b", "en mi viejo san juan"),
    (r"\b(raula|raguayana|rahwana|rawana|ragayana|rayana|hawayana|r[ao]wa\s*[jy]?ana|raw\s+ayana)\b", "rawayana"),
    (r"\b(leche\s*ria|letcheria|lecteria|lecharia|lechery|le\s+cidia)\b", "lecheria"),
    (r"\b(mafongo|mufongo|mo\s+fongo|mofungo)\b", "mofongo"),
    (r"\b(cassita|kasita)\s+blanca\b", "casita blanca"),
    (r"\b(canima|kanima|kanaima)\b", "canaima"),
    (r"\b(el\s+)?(junque|yunke|yonke)\b", "el yunque"),
    (r"\btoro\s+berde\b|\btoroverde\b", "toro verde"),
    (r"\b(tyno|tainos)\b", "taino"),
    (r"\bboriquen\b", "boriken"),
    (r"\bsimone?\s+(oliver|olivar|bonilla|boliv\w*|bulliv\w*|baliv\w*|balev\w*)\b", "simon bolivar"),
    (r"\bsimone?\s+(in|of|from)\s+venezuela\b", "simon bolivar"),
]

# Títulos de canciones para coincidencia difusa (fuzzy) en inglés y español
_CANCIONES_FUZZY = [
    ("play_titi_bad_bunny", ["titi asked me", "auntie asked me", "titi me pregunto", "bad bunny"]),
    ("play_alma_llanera", ["soul of the plains", "plains song", "alma llanera"]),
    ("play_caballo_viejo", ["old horse", "out horse", "caballo viejo", "simon diaz"]),
    ("play_viejo_san_juan", ["in my old san juan", "old san juan", "en mi viejo san juan"]),
    ("play_verde_luz", ["green light", "verde luz"]),
    ("play_preciosa", ["precious", "preciosa", "marc anthony"]),
    ("play_rawayana", ["high", "high by rawayana", "rawayana"]),
    ("play_venezuela_song", ["song venezuela", "play venezuela"]),
    ("play_we_will_rock_you", ["we will rock you", "queen"]),
]


def _normalizar(texto: str) -> str:
    s = (texto or "").strip().lower()
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    for patron, reemplazo in _REPARACIONES_WHISPER_ES:
        s = re.sub(patron, reemplazo, s)
    return s


def _buscar_cancion_fuzzy(texto_norm: str):
    """Fallback difuso para títulos en español distorsionados por Whisper `base.en`."""
    limpio = re.sub(r"\b(play|listen to|i want to|i would like to|i'd like to|can you|please|the song|song|music)\b", " ", texto_norm)
    limpio = re.sub(r"[^a-z\s]", " ", limpio)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if len(limpio) < 5 or len(limpio) > 36:
        return None

    mejor_id = None
    mejor_score = 0.0
    for card_id, alias_list in _CANCIONES_FUZZY:
        for alias in alias_list:
            score = difflib.SequenceMatcher(None, limpio, alias).ratio()
            if score > mejor_score:
                mejor_score = score
                mejor_id = card_id
    return mejor_id if mejor_score >= 0.72 else None


def _es_afirmacion(p: str) -> bool:
    limpio = re.sub(r"[^a-z\s']", "", p).strip()
    if limpio in (
        "yes", "yeah", "yep", "yup", "sure", "ok", "okay", "please", "yes please",
        "of course", "definitely", "absolutely", "i would love to", "i'd love to",
        "let's do it", "lets do it", "go ahead", "do it", "sounds good", "show me",
        "play it", "si", "claro", "dale",
    ):
        return True
    return bool(re.match(r"^(yes|yeah|sure|ok|okay)\b", limpio) and len(limpio.split()) <= 4)


def _es_negacion(p: str) -> bool:
    limpio = re.sub(r"[^a-z\s']", "", p).strip()
    if limpio in (
        "no", "nope", "nah", "no thanks", "no thank you", "not really",
        "not now", "maybe later", "something else", "another topic", "no gracias",
    ):
        return True
    return bool(re.match(r"^(no|nope|nah)\b", limpio) and len(limpio.split()) <= 3)


class CerebroLocal:
    """
    Orbit Online-style 100% offline cognitive brain (English only).
    120 verified cultural/action cards + yes/no follow-ups + pre-warmed local Ollama.
    """

    def __init__(self, modelo_ollama: str = None, ollama_url: str = None):
        self.language = "en"
        self.ollama_url = (ollama_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.historial = []
        self.accion_pendiente = None
        self.modo_jueces = False
        self._si_siguiente = None
        self._indice_chiste = 0
        self._indice_no = 0

        # Pre-ordenar tarjetas: QRs específicos primero -> prioridad alta -> normales -> catch-all país al final
        self._tarjetas_ordenadas = (
            [t for t in BANCO_PREGUNTAS_LOCAL if t["id"].startswith("qr_") and t["id"] != "qr_general"]
            + [t for t in BANCO_PREGUNTAS_LOCAL if t["id"] in _IDS_PRIORIDAD_ALTA and not (t["id"].startswith("qr_") and t["id"] != "qr_general")]
            + [t for t in BANCO_PREGUNTAS_LOCAL if t["id"] not in _IDS_PRIORIDAD_ALTA and t["id"] not in _IDS_PRIORIDAD_BAJA]
            + [t for t in BANCO_PREGUNTAS_LOCAL if t["id"] in _IDS_PRIORIDAD_BAJA]
        )

        # 1. Base de conocimiento cultural local (285 fragmentos)
        self.rag = BaseConocimiento()

        # 2. Detección automática de Ollama local
        self.modelo_ollama = self._detectar_modelo_ollama(
            preferido=modelo_ollama or os.getenv("ORBIT_OLLAMA_MODEL")
        )
        if self.modelo_ollama:
            print(
                f"🧠 [Local Brain] {len(BANCO_PREGUNTAS_LOCAL)} online-style Q&A cards + Ollama '{self.modelo_ollama}' ready (100% Offline)"
            )
            threading.Thread(target=self._precalentar_ollama, daemon=True).start()
        else:
            print(
                f"🧠 [Local Brain] {len(BANCO_PREGUNTAS_LOCAL)} online-style Q&A cards + Local RAG ready (100% Offline)."
            )

    def _detectar_modelo_ollama(self, preferido: str = None):
        try:
            req = urllib.request.Request(f"{self.ollama_url}/api/tags")
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            modelos = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            if not modelos:
                return None
            if preferido:
                for m in modelos:
                    if m == preferido or m.startswith(preferido):
                        return m
            prioridad = [
                "llama3.2:1b", "qwen2.5:1.5b", "gemma3:1b",
                "qwen2.5:0.5b", "llama3.2:3b", "llama3.2",
                "qwen2.5:3b", "gemma2:2b", "phi3:mini", "mistral",
            ]
            for p in prioridad:
                for m in modelos:
                    if m == p or m.startswith(p):
                        return m
            return modelos[0]
        except Exception:
            return None

    def _precalentar_ollama(self):
        if not self.modelo_ollama:
            return
        try:
            payload = json.dumps({
                "model": self.modelo_ollama,
                "messages": [{"role": "user", "content": "hi"}],
                "stream": False,
                "keep_alive": "30m",
                "options": {"num_predict": 1},
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.ollama_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30.0):
                pass
        except Exception:
            pass

    def establecer_modo_jueces(self, activo: bool):
        self.modo_jueces = bool(activo)

    def reiniciar_historial(self):
        self.historial = []
        self.accion_pendiente = None
        self._si_siguiente = None

    def agregar_historial(self, rol: str, contenido: str):
        self.historial.append({"role": rol, "content": contenido})
        if len(self.historial) > 8:
            self.historial = self.historial[-8:]

    def detectar_idioma(self, texto: str = "", idioma_previo: str = "en") -> str:
        return "en"

    def evaluar_candidato_stt(self, texto: str) -> tuple:
        """
        Evalúa una transcripción candidata (Whisper o Vosk) SIN modificar estado.
        Retorna (puntaje, etiqueta) para que el árbitro híbrido elija la mejor lectura:
          100 = comando de sistema/modo/dashboard/salir
           95 = tarjeta de prioridad alta (QR, canción, vuelos, Casita Blanca, aprender Kari'ña)
           80 = tarjeta cultural/WRO específica (Bolívar, Salto Ángel, mofongo, etc.)
           65 = canción reconocida por fuzzy
           60 = respuesta corta yes/no cuando hay seguimiento activo
           40 = tarjeta general de país (Venezuela / Puerto Rico)
           10 = texto válido abierto (para Ollama)
            0 = vacío / ruido
        """
        t = (texto or "").strip()
        if not t or len(t) < 2:
            return (0, "vacío")

        p_crudo = "".join(
            c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn"
        )
        p = _normalizar(t)
        limpio = re.sub(r"[^a-z\s]", " ", p).strip()
        if not limpio:
            return (0, "ruido")

        # 1. Comandos de sistema / modos / Fleet Command / despedida
        if re.search(
            r"\b(fleet command|command center|open dashboard|show dashboard|demo mode|judges mode|"
            r"standby|activate|deactivate|goodbye|exit|quit|close dashboard|close)\b",
            p,
        ):
            return (100, "comando_sistema")

        # 2. Continuación yes/no contextual
        if self._si_siguiente and _es_afirmacion(p):
            return (60, f"afirmación->{self._si_siguiente}")
        if _es_negacion(p):
            return (60, "negación")

        # 3. Tarjetas verificadas (ordenadas por prioridad; +2 si coincide sin reparación fonética)
        for tarjeta in self._tarjetas_ordenadas:
            for pat in tarjeta["patrones"]:
                if re.search(pat, p):
                    tid = tarjeta["id"]
                    bonus_directo = 2 if re.search(pat, p_crudo) else 0
                    if tid in _IDS_PRIORIDAD_ALTA:
                        return (95 + bonus_directo, f"tarjeta_alta:{tid}")
                    if tid in _IDS_PRIORIDAD_BAJA:
                        return (40 + bonus_directo, f"tarjeta_general:{tid}")
                    return (80 + bonus_directo, f"tarjeta:{tid}")

        # 4. Respaldo difuso de canciones
        fuzzy_id = _buscar_cancion_fuzzy(p)
        if fuzzy_id:
            return (65, f"cancion_fuzzy:{fuzzy_id}")

        return (10, "texto_abierto")

    def _activar_tarjeta(self, tarjeta: dict) -> str:
        if tarjeta["id"] == "chiste":
            resp = CHISTES_EN[self._indice_chiste % len(CHISTES_EN)]
            self._indice_chiste += 1
            self.accion_pendiente = None
            self._si_siguiente = tarjeta.get("si_siguiente")
            return resp
        self.accion_pendiente = tarjeta.get("accion")
        self._si_siguiente = tarjeta.get("si_siguiente")
        return tarjeta["respuesta"]

    def _buscar_tarjeta(self, texto: str):
        p = _normalizar(texto)

        # 1. Continuación natural cuando el usuario responde "yes / sure" a la pregunta final
        if self._si_siguiente and _es_afirmacion(p):
            destino = self._si_siguiente
            self._si_siguiente = None
            if destino.startswith("ACCION:"):
                acc = destino.split(":", 1)[1]
                self.accion_pendiente = acc
                return _ANUNCIOS_ACCION_SI.get(acc, "Great! Let's do it right now!")
            tarjeta = INDICE_BANCO_POR_ID.get(destino)
            if tarjeta:
                return self._activar_tarjeta(tarjeta)

        # 2. Pivote amable cuando el usuario responde "no"
        if _es_negacion(p):
            resp, sig = _PIVOTE_NO_RESPUESTAS[self._indice_no % len(_PIVOTE_NO_RESPUESTAS)]
            self._indice_no += 1
            self.accion_pendiente = None
            self._si_siguiente = sig
            return resp

        # 3. Coincidencia con el banco de tarjetas verificadas
        for tarjeta in self._tarjetas_ordenadas:
            for pat in tarjeta["patrones"]:
                if re.search(pat, p):
                    return self._activar_tarjeta(tarjeta)

        # 4. Respaldo difuso (fuzzy) para títulos de canciones en español distorsionados por Whisper
        fuzzy_id = _buscar_cancion_fuzzy(p)
        if fuzzy_id and fuzzy_id in INDICE_BANCO_POR_ID:
            return self._activar_tarjeta(INDICE_BANCO_POR_ID[fuzzy_id])
        return None

    def _construir_prompt_sistema(self, contexto_visual: str = None) -> str:
        base = (
            "You are Orbit, a warm cultural companion robot created by Maximiliano Rodríguez and "
            "Bruno Prandini from Golden Codex Robotics (Venezuela). "
            "RULES: Answer strictly in warm, natural English in 2 concise sentences PLUS 1 short curious "
            "closing question directly related to your answer (under 48 words total). "
            "Focus ONLY on culture, geography, nature, food, music, robotics, and joyful stories. "
            "NEVER discuss politics, crises, economics, or say 'As an AI'. "
            "NEVER claim the Piña Colada was invented at La Casita Blanca. "
            "No markdown, no bullet points."
        )
        if self.modo_jueces:
            base += " You are in WRO Judges Mode: highlight Raspberry Pi 5, MegaPi, YuNet vision, Faster-Whisper, local AI, and Kokoro Echo."
        if contexto_visual:
            base += f" Visual context: {contexto_visual}"
        return base

    def _llamar_ollama_local(self, mensajes: list) -> str:
        if not self.modelo_ollama:
            return ""
        try:
            payload = json.dumps({
                "model": self.modelo_ollama,
                "messages": mensajes,
                "stream": False,
                "keep_alive": "30m",
                "options": {"temperature": 0.45, "num_predict": 70, "num_ctx": 1024},
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.ollama_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=14.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return (data.get("message", {}).get("content") or "").strip()
        except Exception as e:
            print(f"⚠️ [Local Brain] Ollama unavailable ({e}). Using instant cultural fallback.")
            return ""

    def _limpiar_y_validar(self, texto: str) -> str:
        s = re.sub(r"[*_`#]+", "", texto or "")
        s = re.sub(r"\s+", " ", s).strip()
        if not s:
            return ""
        low = s.lower()
        if any(bad in low for bad in _BLOQUEO_SALIDA_LOCAL):
            return ""
        oraciones = re.split(r"(?<=[.!?])\s+", s)
        recortada = " ".join(oraciones[:3]).strip()
        if recortada and not recortada.endswith((".", "!", "?")):
            recortada += "."
        # Asegurar estructura estilo online: si Ollama no cerró con pregunta, añadir una breve
        if recortada and "?" not in recortada:
            recortada += " What else would you like to explore about Venezuela or Puerto Rico?"
        return recortada

    def responder(
        self,
        pregunta_usuario: str,
        contexto_visual: str = None,
        forzar_local: bool = True,
        es_continuacion: bool = False,
        idioma: str = "en",
        callback_inicio_llm=None,
    ) -> str:
        self.accion_pendiente = None
        self.language = "en"
        pregunta = (pregunta_usuario or "").strip()
        if not pregunta:
            return ""

        # 1. Banco de 120 tarjetas estilo Orbit Online (<1 ms, cero alucinaciones, con QRs y canciones)
        resp_tarjeta = self._buscar_tarjeta(pregunta)
        if resp_tarjeta:
            self.agregar_historial("user", pregunta)
            self.agregar_historial("assistant", resp_tarjeta)
            return resp_tarjeta

        # 2. Ollama local para preguntas abiertas (2 oraciones + pregunta final + anti-política)
        respuesta = ""
        if self.modelo_ollama:
            if callable(callback_inicio_llm):
                try:
                    callback_inicio_llm()
                except Exception:
                    pass
            sys_prompt = self._construir_prompt_sistema(contexto_visual)
            mensajes = [{"role": "system", "content": sys_prompt}]
            mensajes.extend(self.historial[-4:])
            mensajes.append({"role": "user", "content": pregunta})
            respuesta = self._limpiar_y_validar(self._llamar_ollama_local(mensajes))

        # 3. Respaldo limpio estilo online con pregunta final garantizada
        if not respuesta:
            self._si_siguiente = "venezuela_general"
            respuesta = (
                "I love celebrating the culture, nature, food, and music of Venezuela and Puerto Rico! "
                "Would you like to hear about Angel Falls, our indigenous roots, Old San Juan, or listen to a song?"
            )

        self.agregar_historial("user", pregunta)
        self.agregar_historial("assistant", respuesta)
        return respuesta
