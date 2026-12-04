"""
=============================================================================
🤖 ORBIT_FULL.PY — Robot Autónomo Inteligente con Expresiones y MultiProcessing
=============================================================================
WRO 2026 — Future Innovators Senior
Integra Visión Artificial, Movimiento MegaPi, Cerebro Cognitivo (Gemini/RAG),
Voz Neuronal (ElevenLabs) y el Motor Facial Multiprocesamiento desacoplado:

✨ DINÁMICA EMOCIONAL DE LA CARA:
1. Búsqueda y Rastreo:
   - Los ojos siguen al interlocutor en tiempo real coordinados con los motores.
   - Si no hay personas tras 15s, explora el entorno mirando con curiosidad.
2. Detección y Saludo:
   - Al confirmar un rostro centrado, se ilumina con expresión 'feliz' y pestañeo.
3. Modo Escucha:
   - Ojos atentos y centrados con contacto visual natural.
4. Modo Pensando (al hacer una pregunta):
   - Mirada reflexiva hacia arriba y a la derecha (estilo humano/Pixar) con
     pestañeo meditabundo y micro-movimientos sacádicos mientras consulta RAG + Gemini.
5. Modo Emocionado (al responder):
   - La cara se llena de entusiasmo con expresión 'feliz', pliegue sonriente
     en los ojos, pestañeo de alegría y contacto visual vívido mientras habla.
6. MultiProcessing sin Cuellos de Botella:
   - El renderizado a 60 FPS y el pestañeo automático corren en un proceso
     independiente del SO, inmune a los bloqueos de comunicación serial con la MegaPi.
=============================================================================
"""
import os
import sys
import json
from typing import Optional
# Desactivar extensiones problemáticas de XRandR en SDL2 bajo RealVNC / Xvnc
# Previene el crash 'X Error: BadRRCrtc (invalid Crtc parameter)'
os.environ["SDL_VIDEO_X11_XRANDR"] = "0"
os.environ["SDL_VIDEO_X11_NET_WM_BYPASS_COMPOSITOR"] = "0"
os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"

import time
import random
import threading
import subprocess
import argparse
import cv2
import numpy as np
import math
import re
import unicodedata

# Cargar variables de entorno y registrar subcarpetas modulares (IA, IA/VOZ, MOTORES, VISION, WEB_DB)
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
for _sub in ("", "IA", os.path.join("IA", "VOZ"), "MOTORES", "VISION", "WEB_DB"):
    _ruta_sub = os.path.join(_BASE_DIR, _sub) if _sub else _BASE_DIR
    if os.path.isdir(_ruta_sub) and _ruta_sub not in sys.path:
        sys.path.insert(0, _ruta_sub)
_PARENT_DIR = os.path.dirname(_BASE_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

# Intentar importar motor de visión alargada (dual-cam stitched)
try:
    from vision_alargada import CamStreamThread, construir_vision_alargada, cargar_calibracion
    TIENE_VISION_ALARGADA = True
except Exception as _e_va:
    print(f"⚠️ [Visión] Advertencia: No se pudo importar vision_alargada ({_e_va}). Se usará modo monocámara.")
    TIENE_VISION_ALARGADA = False

_DIR_REACCIONES = os.path.join(_BASE_DIR, "IA", "VOZ", "audio_cache_reacciones")
if not os.path.isdir(_DIR_REACCIONES):
    _DIR_REACCIONES = os.path.join(_BASE_DIR, "audio_cache_reacciones")

# Reacciones inmediatas pre-cacheadas para eliminar silencios incómodos
REACCIONES_EN_PREGUNTA = [
    ("reaccion_en_1.mp3", "Oh, that is such a great question!"),
    ("reaccion_en_2.mp3", "I am so excited you asked about that!"),
    ("reaccion_en_3.mp3", "Oh, that is one of my absolute favorite topics!"),
    ("reaccion_en_4.mp3", "Sure thing! Let me tell you something fascinating."),
    ("reaccion_en_5.mp3", "Wow, what an awesome topic to explore today!"),
    ("reaccion_en_6.mp3", "Oh, that is a fantastic one, let me tell you!"),
    ("reaccion_en_7.mp3", "I love your curiosity! Listen to this:"),
    ("reaccion_en_8.mp3", "You got it! Here is the scoop:"),
    ("reaccion_en_9.mp3", "Right on! Let me break that down for you."),
    ("reaccion_en_10.mp3", "That's a really cool thing to ask, check this out:"),
    ("reaccion_en_11.mp3", "Oh, absolutely! You're going to love this detail."),
    ("reaccion_en_12.mp3", "Great topic to bring up! Here is what's special:"),
    ("reaccion_en_13.mp3", "Love that curiosity! Here is the fascinating story:"),
    ("reaccion_en_14.mp3", "Awesome question! Let me share this with you:"),
    ("reaccion_en_15.mp3", "Here we go! Let me explain this right away."),
    ("reaccion_en_16.mp3", "Wonderful question! Listen to this great fact:")
]

# Frases puente offline sintetizadas con la misma voz Kokoro am_echo (100% idéntica a la voz que habla)
KOKORO_REACCIONES_EN = [
    ("kokoro_reaccion_en_1.wav", "Oh, that is such a great question!"),
    ("kokoro_reaccion_en_2.wav", "I am so excited you asked about that!"),
    ("kokoro_reaccion_en_3.wav", "Oh, that is one of my favorite topics!"),
    ("kokoro_reaccion_en_4.wav", "Sure thing, let me tell you something fascinating!"),
    ("kokoro_reaccion_en_5.wav", "Wow, what an awesome topic to explore!"),
    ("kokoro_reaccion_en_6.wav", "That's a really cool thing to ask, check this out:"),
    ("kokoro_reaccion_en_7.wav", "I love your curiosity, listen to this!"),
    ("kokoro_reaccion_en_8.wav", "Great topic to bring up, here is what is special:"),
    ("kokoro_reaccion_en_9.wav", "Here we go, let me explain this right away!"),
    ("kokoro_reaccion_en_10.wav", "Wonderful question! Listen to this great fact:")
]

REACCIONES_ES_PREGUNTA = [
    ("reaccion_es_1.mp3", "¡Oye, qué buena pregunta me haces!"),
    ("reaccion_es_2.mp3", "¡Ay, ese es uno de mis temas favoritos!"),
    ("reaccion_es_3.mp3", "¡Qué alegría que me preguntes sobre eso!"),
    ("reaccion_es_4.mp3", "¡Claro que sí! Déjame contarte algo fascinante."),
    ("reaccion_es_5.mp3", "¡Uff, qué temazo para compartir hoy!"),
    ("reaccion_es_6.mp3", "¡Esa está buenísima, ya te cuento!"),
    ("reaccion_es_7.mp3", "¡Qué gran curiosidad tienes, escucha esto!"),
    ("reaccion_es_8.mp3", "¡Me encanta esa pregunta, fíjate en esto!"),
    ("reaccion_es_9.mp3", "¡De una! Te lo explico con todo detalle."),
    ("reaccion_es_10.mp3", "¡Excelente duda! Te va a encantar lo que sé."),
    ("reaccion_es_11.mp3", "¡Por supuesto! Mira qué dato tan interesante."),
    ("reaccion_es_12.mp3", "¡Qué buen punto trajiste a la mesa! Oye esto:"),
    ("reaccion_es_13.mp3", "¡Qué nota que quieras saber de eso! Déjame decirte:"),
    ("reaccion_es_14.mp3", "¡Eso me encanta! Te lo cuento al instante."),
    ("reaccion_es_15.mp3", "¡Justo lo que me gusta explicar! Atento a esto:"),
    ("reaccion_es_16.mp3", "¡Qué maravilla de pregunta! Aquí tienes la respuesta:")
]

from controlador_movimiento import ControladorMegaPi
try:
    from turning_for_orbit import turn_L, turn_R
except ImportError:
    import importlib
    turning_mod = importlib.import_module("turning_for_orbit")
    turn_L = turning_mod.turn_L
    turn_R = turning_mod.turn_R
try:
    from cerebro_v4 import CerebroV4 as CerebroOrbitV4
except ImportError:
    from cerebro_v4 import CerebroOrbitV4
from voz_elevenlabs import VozElevenLabs
try:
    from rag_conocimiento import BaseConocimiento as RAGConocimiento
except ImportError:
    from rag_conocimiento import RAGConocimiento
import historial_orbit
from historial_orbit import registrar_evento_qr
from robot_face import OrbitFaceBackground

# Intentar importar motores de oído
try:
    from oido_google import OidoGoogle as OidoMotor
    _OIDO_TIPO = "Google"
except Exception:
    try:
        from oido_vosk import OidoVosk as OidoMotor
        _OIDO_TIPO = "Vosk"
    except Exception:
        OidoMotor = None
        _OIDO_TIPO = "Ninguno"

# =============================================================================
# 🎟️ CATÁLOGO DE PATROCINADORES Y EXPERIENCIAS TURÍSTICAS (WRO 2026)
# =============================================================================
CATALOGO_SPONSORS_QR = {
    "deleite": {"file": "qr_deleite.png", "code": "ORBIT5", "label": "Deleite Automercado (Lechería, VZ)", "desc": "5% OFF EN AUTOMERCADO"},
    "casita_blanca": {"file": "qr_casita_blanca.png", "code": "ORBIT-CASITA", "label": "La Casita Blanca (Santurce, PR)", "desc": "15% DE DESCUENTO"},
    "casita": {"file": "qr_casita_blanca.png", "code": "ORBIT-CASITA", "label": "La Casita Blanca (Santurce, PR)", "desc": "15% DE DESCUENTO"},
    "chocobar": {"file": "qr_chocobar_cortes.png", "code": "ORBIT-CHURROS", "label": "Chocobar Cortés (San Juan, PR)", "desc": "CHURROS CON CHOCOLATE GRATIS"},
    "hacienda": {"file": "qr_hacienda_munoz.png", "code": "ORBIT-HACIENDA", "label": "Hacienda Muñoz (San Lorenzo, PR)", "desc": "TOUR CAFETALERO 2x1 & CAFÉ GRATIS"},
    "toroverde": {"file": "qr_toroverde.png", "code": "ORBIT-TORO", "label": "ToroVerde Adventure Park (Orocovis, PR)", "desc": "PASE AVENTURA 2x1 EN TIROLESAS"},
    "toro_verde": {"file": "qr_toroverde.png", "code": "ORBIT-TORO", "label": "ToroVerde Adventure Park (Orocovis, PR)", "desc": "PASE AVENTURA 2x1 EN TIROLESAS"},
    "paramo": {"file": "qr_paramo_cafe.png", "code": "ORBIT-PARAMO", "label": "Páramo Café (Caracas, VZ)", "desc": "MOKACCINO DE CORTESÍA GRATIS"},
    "cacao": {"file": "qr_cacao_de_origen.png", "code": "ORBIT-CACAO", "label": "Cacao de Origen (Caracas, VZ)", "desc": "CATA GUIADA DE CACAO CRIOLLO GRATIS"},
    "canaima": {"file": "qr_canaima.png", "code": "ORBIT-CANAIMA", "label": "Campamento Canaima (Canaima, VZ)", "desc": "EXCURSIÓN SALTO ÁNGEL 2x1"},
    "source": {"file": "qr_source_code.png", "code": "ORBIT-SOURCE", "label": "Orbit Web Platform & Código Fuente", "desc": "EXPLORADOR INTERACTIVO Y ARQUITECTURA"},
    "source_code": {"file": "qr_source_code.png", "code": "ORBIT-SOURCE", "label": "Orbit Web Platform & Código Fuente", "desc": "EXPLORADOR INTERACTIVO Y ARQUITECTURA"},
    "codigo_fuente": {"file": "qr_source_code.png", "code": "ORBIT-SOURCE", "label": "Orbit Web Platform & Código Fuente", "desc": "EXPLORADOR INTERACTIVO Y ARQUITECTURA"}
}

# =============================================================================
# ⚙️ CONFIGURACIÓN DE VISIÓN Y MOVIMIENTO
# =============================================================================
CAM_WIDTH = 320
CAM_HEIGHT = 240
CAM_FPS = 30
CENTER_ZONE_FRACTION = 0.22   # Zona central neutra (muerta) para centrado
VELOCIDAD_GIRO_SEGUIMIENTO_MIN = 250
VELOCIDAD_GIRO_SEGUIMIENTO_MAX = 250
VELOCIDAD_BUSQUEDA_ANGULO = 250

TIEMPO_INACTIVIDAD_BUSQUEDA = 10.0  # Segundos de inactividad antes de mirar a los lados con los ojos (chasis 100% quieto)
ANGULO_BUSQUEDA_MIN = 75.0          # Grados mínimos de giro
ANGULO_BUSQUEDA_MAX = 150.0         # Grados máximos de giro
FRAMES_CONFIRMACION_CARA = 3        # Tramas consecutivas para confirmar cara

# =============================================================================
# 👁️ MOTOR DE VISIÓN DUAL ALARGADA Y RASTREO FACIAL (YuNet ONNX / Haar Fallback)
# =============================================================================
class MotorVision:
    def __init__(self, indice_camara=0, invertir_ojos=False, usar_alargada=True, cam_cabeza=None, cam_torso=None):
        self.indice_camara = indice_camara
        self.invertir_ojos = invertir_ojos
        self.usar_alargada = usar_alargada
        self.cam_cabeza_override = cam_cabeza
        self.cam_torso_override = cam_torso

        self.modo_dual = False
        self.stream_cabeza = None
        self.stream_torso = None
        self.cap = None  # Fallback a cámara individual
        self.cfg_alargada = None

        self.frame_width = CAM_WIDTH
        self.frame_height = CAM_HEIGHT
        self.detector_yunet = None
        self.detector_haar = None
        self._lock = threading.Lock()
        self._smooth_x = None
        self._smooth_y = None
        self._smooth_w = None
        self._alpha = 0.38
        self.perdidas_consecutivas = 0
        self.ultimo_rostro = None
        self.contador_confirmacion = 0
        self.ultimo_norm_x = 0.0
        self.ultimo_norm_y = 0.0
        self.ultimo_encontrado = False
        self._ultimo_tiempo_trama = 0.0
        self._ultima_trama_cache = None
        
        self._iniciar_detector()
        self._iniciar_detector_aruco()

    def _iniciar_detector_aruco(self):
        """Inicializa el detector ArUco para reconocimiento de la Base de Carga (DICT_7X7_50 ID 0)."""
        self.aruco_dict = None
        self.aruco_detector = None
        self._aruco_params = None
        try:
            if hasattr(cv2, "aruco"):
                self.aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_7X7_50)
                if hasattr(cv2.aruco, "DetectorParameters"):
                    params = cv2.aruco.DetectorParameters()
                elif hasattr(cv2.aruco, "DetectorParameters_create"):
                    params = cv2.aruco.DetectorParameters_create()
                else:
                    params = None

                if params is not None:
                    try:
                        params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
                    except Exception:
                        pass

                if hasattr(cv2.aruco, "ArucoDetector"):
                    self.aruco_detector = cv2.aruco.ArucoDetector(self.aruco_dict, params)
                else:
                    self._aruco_params = params
                print("🎯 [Visión] Detector ArUco DICT_7X7_50 inicializado (Base de Carga).")
        except Exception as e:
            print(f"⚠️ [Visión] Error inicializando detector ArUco: {e}")

    def detectar_aruco(self, frame=None, target_id=0):
        """
        Escanea el frame en busca del marcador ArUco de la Base de Carga (DICT_7X7_50 ID 0).
        Retorna: (encontrado, id_detectado, centro_x, centro_y, esquinas, frame_anotado)
        """
        with self._lock:
            cuadro = frame
            if cuadro is None:
                if self.modo_dual and self.stream_cabeza and self.stream_torso:
                    ret_c, fc = self.stream_cabeza.read()
                    ret_t, ft = self.stream_torso.read()
                    if ret_c and ret_t and fc is not None and ft is not None:
                        cuadro, _ = construir_vision_alargada(
                            fc, ft,
                            overlap_px=self.cfg_alargada.get("overlap_px", 195) if self.cfg_alargada else 195,
                            offset_x=self.cfg_alargada.get("offset_x_px", 2) if self.cfg_alargada else 2,
                            modo=self.cfg_alargada.get("modo_blend", "linea") if self.cfg_alargada else "linea"
                        )
                elif self.cap and self.cap.isOpened():
                    ret, raw = self.cap.read()
                    if ret and raw is not None:
                        cuadro = raw

            if cuadro is None:
                return False, None, 0, 0, None, None

            if not hasattr(cv2, "aruco") or self.aruco_dict is None:
                return False, None, 0, 0, None, cuadro

            gray = cv2.cvtColor(cuadro, cv2.COLOR_BGR2GRAY)
            try:
                if self.aruco_detector is not None:
                    corners, ids, _ = self.aruco_detector.detectMarkers(gray)
                elif hasattr(cv2.aruco, "detectMarkers"):
                    corners, ids, _ = cv2.aruco.detectMarkers(gray, self.aruco_dict, parameters=self._aruco_params)
                else:
                    return False, None, 0, 0, None, cuadro

                if ids is not None and len(ids) > 0:
                    ids_flat = ids.flatten().tolist()
                    for idx, m_id in enumerate(ids_flat):
                        if target_id is None or m_id == target_id:
                            c = corners[idx][0]
                            cx = int(np.mean(c[:, 0]))
                            cy = int(np.mean(c[:, 1]))

                            # Dibujar polígono verde y etiqueta en el frame
                            pts = c.reshape((-1, 1, 2)).astype(np.int32)
                            cv2.polylines(cuadro, [pts], isClosed=True, color=(0, 255, 0), thickness=3)
                            cv2.circle(cuadro, (cx, cy), 6, (0, 255, 0), -1)
                            cv2.putText(
                                cuadro, f"BASE DE CARGA [ID:{m_id}]",
                                (int(c[0][0]), max(25, int(c[0][1]) - 10)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA
                            )
                            return True, m_id, cx, cy, c, cuadro
            except Exception:
                pass

            return False, None, 0, 0, None, cuadro

    def _iniciar_detector(self):
        # 1. Intentar cargar modelo YuNet ONNX
        ruta_yunet = os.path.join(_BASE_DIR, "VISION", "yunet.onnx")
        if not os.path.exists(ruta_yunet):
            for r_alt in (os.path.join(_BASE_DIR, "yunet.onnx"), os.path.join(os.path.dirname(_BASE_DIR), "yunet.onnx")):
                if os.path.exists(r_alt):
                    ruta_yunet = r_alt
                    break

        if os.path.exists(ruta_yunet) and hasattr(cv2, "FaceDetectorYN"):
            try:
                self.detector_yunet = cv2.FaceDetectorYN.create(
                    ruta_yunet, "", (CAM_WIDTH, CAM_HEIGHT),
                    score_threshold=0.45, nms_threshold=0.3, top_k=5
                )
                print("👁️ [Visión] Detector YuNet ONNX cargado exitosamente (umbral=0.45).")
            except Exception as e:
                print(f"⚠️ [Visión] YuNet falló ({e}). Usando fallback.")

        # 2. Cargar TAMBIÉN Haar Cascade como respaldo activo permanente
        try:
            ruta_haar = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            self.detector_haar = cv2.CascadeClassifier(ruta_haar)
            print("👁️ [Visión] Detector Haar Cascade cargado como respaldo activo.")
        except Exception as e:
            print(f"⚠️ [Visión] Error cargando Haar Cascade: {e}")

    def abrir_camara(self):
        """
        Inicializa las cámaras del robot.
        Intenta primero el Sistema de Visión Alargada Dual (Cabeza + Torso) con calibración guardada.
        Si alguna cámara falla o no está disponible, realiza fallback transparente a cámara individual.
        """
        with self._lock:
            # 1. Intentar inicializar Visión Alargada Dual
            if self.usar_alargada and TIENE_VISION_ALARGADA:
                try:
                    cfg = cargar_calibracion()
                    if self.cam_cabeza_override is not None:
                        cfg["cam_cabeza_idx"] = self.cam_cabeza_override
                    if self.cam_torso_override is not None:
                        cfg["cam_torso_idx"] = self.cam_torso_override

                    idx_cabeza = cfg.get("cam_cabeza_idx", 1)
                    idx_torso = cfg.get("cam_torso_idx", 0)

                    print("\n" + "=" * 68)
                    print("🚀 [Visión Dual] INICIALIZANDO SISTEMA DE VISIÓN ALARGADA ORBIT")
                    print("=" * 68)
                    print(f"  • Cámara Cabeza: /dev/video{idx_cabeza} (Rot: {cfg.get('rot_cabeza')}°, Ángulo: {cfg.get('angulo_cabeza', 0.0):+.1f}°, Zoom: {cfg.get('scale_cabeza', 1.0):.2f}x)")
                    print(f"  • Cámara Torso:  /dev/video{idx_torso} (Rot: {cfg.get('rot_torso')}°, Ángulo: {cfg.get('angulo_torso', 0.0):+.1f}°, Zoom: {cfg.get('scale_torso', 1.0):.2f}x)")
                    print(f"  • Solapamiento:  {cfg.get('overlap_px', 195)} px | Offset X: {cfg.get('offset_x_px', 2)} px | Blend: {cfg.get('modo_blend', 'linea').upper()}")
                    print("=" * 68)

                    self.stream_cabeza = CamStreamThread(
                        src=idx_cabeza,
                        name="Cabeza",
                        width=cfg.get("width", 640),
                        height=cfg.get("height", 480),
                        fps=cfg.get("fps", 30),
                        rotation_deg=cfg.get("rot_cabeza", 0),
                        fine_angle=cfg.get("angulo_cabeza", 0.0),
                        scale=cfg.get("scale_cabeza", 1.0),
                        flip_h=cfg.get("flip_cabeza", False)
                    )

                    self.stream_torso = CamStreamThread(
                        src=idx_torso,
                        name="Torso",
                        width=cfg.get("width", 640),
                        height=cfg.get("height", 480),
                        fps=cfg.get("fps", 30),
                        rotation_deg=cfg.get("rot_torso", 0),
                        fine_angle=cfg.get("angulo_torso", 0.0),
                        scale=cfg.get("scale_torso", 1.0),
                        flip_h=cfg.get("flip_torso", False)
                    )

                    ok_c = self.stream_cabeza.start()
                    ok_t = self.stream_torso.start()

                    if ok_c and ok_t:
                        # Esperar a que ambas cámaras entreguen sus primeras tramas
                        t_esp = time.time()
                        listas = False
                        while time.time() - t_esp < 2.0:
                            ret_c, fc = self.stream_cabeza.read()
                            ret_t, ft = self.stream_torso.read()
                            if ret_c and ret_t and fc is not None and ft is not None:
                                listas = True
                                test_pan, _ = construir_vision_alargada(
                                    fc, ft,
                                    overlap_px=cfg.get("overlap_px", 195),
                                    offset_x=cfg.get("offset_x_px", 2),
                                    modo=cfg.get("modo_blend", "linea")
                                )
                                h_pan, w_pan = test_pan.shape[:2]
                                self.frame_width = w_pan
                                self.frame_height = h_pan
                                if self.detector_yunet:
                                    self.detector_yunet.setInputSize((w_pan, h_pan))
                                break
                            time.sleep(0.04)

                        if listas:
                            self.modo_dual = True
                            self.cfg_alargada = cfg
                            print(f"✅ [Visión Dual] Panorama Vertical Operativo ({self.frame_width} x {self.frame_height} px) con éxito.\n")
                            return True
                        else:
                            print("⚠️ [Visión Dual] Tiempo agotado esperando tramas iniciales de ambas cámaras.")
                    else:
                        print("⚠️ [Visión Dual] No se pudieron abrir ambas cámaras en paralelo.")
                except Exception as _e_dual:
                    print(f"⚠️ [Visión Dual] Error inicializando visión alargada: {_e_dual}")

                # Limpieza en caso de fallo
                if self.stream_cabeza:
                    self.stream_cabeza.stop()
                    self.stream_cabeza = None
                if self.stream_torso:
                    self.stream_torso.stop()
                    self.stream_torso = None
                self.modo_dual = False

            # 2. Fallback a cámara individual estándar
            print("📹 [Visión] Iniciando captura en modo Monocámara Fallback...")
            for idx in [self.indice_camara, 0, 1, 2]:
                cap = cv2.VideoCapture(idx)
                if cap.isOpened():
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_WIDTH)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)
                    cap.set(cv2.CAP_PROP_FPS, CAM_FPS)
                    for _ in range(3):
                        cap.read()
                    self.cap = cap
                    self.frame_width = CAM_WIDTH
                    self.frame_height = CAM_HEIGHT
                    if self.detector_yunet:
                        self.detector_yunet.setInputSize((CAM_WIDTH, CAM_HEIGHT))
                    print(f"📹 [Cámara Fallback] Abierta correctamente en índice {idx} ({CAM_WIDTH}x{CAM_HEIGHT}).")
                    return True
                cap.release()

            print("❌ [Cámara] No se pudo abrir ninguna cámara en el sistema.")
            return False

    def procesar_trama(self):
        """
        Lee una trama (alargada dual o monocámara) y detecta rostros de forma segura con thread-lock y caché.
        Retorna: (encontrado, cx, frame_ancho, frame_dibujado)
        """
        with self._lock:
            ahora = time.time()
            if ahora - self._ultimo_tiempo_trama < 0.022 and self._ultima_trama_cache is not None:
                return self._ultima_trama_cache

            frame = None
            y_union = None

            # 1. Obtener cuadro de visión alargada dual
            if self.modo_dual and self.stream_cabeza and self.stream_torso:
                ret_c, frame_c = self.stream_cabeza.read()
                ret_t, frame_t = self.stream_torso.read()
                if ret_c and ret_t and frame_c is not None and frame_t is not None:
                    overlap = self.cfg_alargada.get("overlap_px", 195)
                    offset_x = self.cfg_alargada.get("offset_x_px", 2)
                    modo_blend = self.cfg_alargada.get("modo_blend", "linea")
                    frame, y_union = construir_vision_alargada(
                        frame_c, frame_t,
                        overlap_px=overlap,
                        offset_x=offset_x,
                        modo=modo_blend
                    )

            # 2. Fallback a cámara individual si no hay frame dual
            if frame is None and self.cap and self.cap.isOpened():
                ret, raw = self.cap.read()
                if ret and raw is not None:
                    frame = raw

            if frame is None:
                return False, 0, self.frame_width, None

            h, w = frame.shape[:2]
            self.frame_width = w
            self.frame_height = h
            centro_x = w // 2
            centro_y = h // 2
            zona_muerta = int(w * CENTER_ZONE_FRACTION)
            linea_izq = centro_x - zona_muerta // 2
            linea_der = centro_x + zona_muerta // 2

            cara_encontrada = False
            cara_cx = 0
            cara_cy = 0

            # Líneas guía de centrado
            cv2.line(frame, (linea_izq, 0), (linea_izq, h), (255, 120, 0), 1)
            cv2.line(frame, (linea_der, 0), (linea_der, h), (255, 120, 0), 1)

            # Etiqueta de seam si estamos en modo dual
            if self.modo_dual and y_union is not None:
                if self.cfg_alargada.get("modo_blend") != "linea":
                    cv2.line(frame, (0, y_union), (w, y_union), (0, 200, 255), 1, cv2.LINE_4)
                cv2.putText(frame, "SEAM", (15, y_union - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 200, 255), 1, cv2.LINE_AA)

            # Detección con YuNet
            if self.detector_yunet:
                try:
                    self.detector_yunet.setInputSize((w, h))
                    _, caras = self.detector_yunet.detect(frame)
                    if caras is not None and len(caras) > 0:
                        mejor = max(caras, key=lambda c: c[2] * c[3])
                        bx, by, bw, bh = int(mejor[0]), int(mejor[1]), int(mejor[2]), int(mejor[3])
                        cara_cx = bx + bw // 2
                        cara_cy = by + bh // 2
                        cara_encontrada = True
                except Exception:
                    pass

            # Fallback activo a Haar Cascade si YuNet no detectó ningún rostro
            if not cara_encontrada and self.detector_haar:
                try:
                    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    caras = self.detector_haar.detectMultiScale(gris, scaleFactor=1.15, minNeighbors=4, minSize=(40, 40))
                    if len(caras) > 0:
                        mejor = max(caras, key=lambda c: c[2] * c[3])
                        bx, by, bw, bh = mejor
                        cara_cx = bx + bw // 2
                        cara_cy = by + bh // 2
                        cara_encontrada = True
                except Exception:
                    pass

            # Filtro de distancia máxima (1 metro):
            # Caras con tamaño menor a 28 px corresponden a personas en el fondo a más de 1 metro
            if cara_encontrada and max(bw, bh) < 28:
                cara_encontrada = False

            if cara_encontrada:
                if self._smooth_x is None:
                    self._smooth_x = float(cara_cx)
                    self._smooth_y = float(cara_cy)
                    self._smooth_w = float(bw)
                else:
                    self._smooth_x = self._alpha * cara_cx + (1.0 - self._alpha) * self._smooth_x
                    self._smooth_y = self._alpha * cara_cy + (1.0 - self._alpha) * self._smooth_y
                    self._smooth_w = self._alpha * bw + (1.0 - self._alpha) * self._smooth_w

                cara_cx = int(self._smooth_x)
                cara_cy = int(self._smooth_y)

                color = (0, 255, 0) if (linea_izq <= cara_cx <= linea_der) else (0, 165, 255)
                cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), color, 2)
                cv2.circle(frame, (cara_cx, cara_cy), 4, color, -1)
                etiqueta = "ORBIT LOCKED" if color == (0, 255, 0) else "SEGUIMIENTO"
                cv2.putText(frame, etiqueta,
                            (bx, max(20, by - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

                self.contador_confirmacion += 1
                self.ultimo_encontrado = True
                self.perdidas_consecutivas = 0
                # Coordenadas normalizadas [-1.0, 1.0]
                # X: negativo = izquierda, positivo = derecha
                # Y: positivo = arriba, negativo = abajo
                self.ultimo_norm_x = float(np.clip((cara_cx - (w / 2.0)) / (w / 2.0), -1.0, 1.0))
                self.ultimo_norm_y = float(np.clip(- (cara_cy - (h / 2.0)) / (h / 2.0), -1.0, 1.0))
            else:
                self.perdidas_consecutivas += 1
                if self.perdidas_consecutivas > 4:
                    self.contador_confirmacion = 0
                    self.ultimo_encontrado = False
                    self._smooth_x = None
                    self._smooth_y = None
                elif self._smooth_x is not None:
                    cara_cx = int(self._smooth_x)

            self._ultimo_tiempo_trama = ahora
            encontrado_ret = cara_encontrada or (self.ultimo_encontrado and self.perdidas_consecutivas <= 3)
            self._ultima_trama_cache = (encontrado_ret, cara_cx, w, frame)
            return self._ultima_trama_cache

    def obtener_coordenadas_mirada(self):
        """
        Calcula coordenadas 2D de seguimiento ocular y centrado de chasis:
        Retorna: (encontrado, target_ojo_x, target_ojo_y, cx, frame_width)
        """
        encontrado, cx, w, _ = self.procesar_trama()
        if not self.ultimo_encontrado:
            return False, 0.0, 0.0, 0, w

        # Rango amplio, expresivo y fluido dentro de la esclerótica
        # Eje X: invertido por defecto (-self.ultimo_norm_x) para que coincida con la
        # perspectiva del interlocutor frente a la pantalla (si te mueves a tu derecha, Orbit mira hacia ti).
        signo_x = 1.0 if self.invertir_ojos else -1.0
        target_x = float(np.clip(signo_x * self.ultimo_norm_x * 1.10, -0.95, 0.95))
        # Eje Y: no invertido (+Y arriba, -Y abajo)
        target_y = float(np.clip(self.ultimo_norm_y * 1.10, -0.90, 0.90))
        return True, target_x, target_y, cx, w

    def cara_confirmada(self):
        return self.contador_confirmacion >= FRAMES_CONFIRMACION_CARA

    def cerrar(self):
        with self._lock:
            if self.stream_cabeza:
                try:
                    self.stream_cabeza.stop()
                except Exception:
                    pass
                self.stream_cabeza = None
            if self.stream_torso:
                try:
                    self.stream_torso.stop()
                except Exception:
                    pass
                self.stream_torso = None
            if self.cap and self.cap.isOpened():
                try:
                    self.cap.release()
                except Exception:
                    pass
                self.cap = None
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass


# =============================================================================
# 🌐 DETECCIÓN DE CONECTIVIDAD A INTERNET
# =============================================================================
def hay_conexion_internet(host="8.8.8.8", port=53, timeout=1.2) -> bool:
    """Verifica si el sistema dispone de conexión a internet real mediante DNS/Socket."""
    try:
        import socket
        socket.setdefaulttimeout(timeout)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


# =============================================================================
# 🤖 ORQUESTADOR DE FLUJO COMPLETO (ORBIT V4.0)
# =============================================================================
class OrbitFullRobot:
    def __init__(self, puerto_serial=None, indice_camara=0, modo_simulado=False,
                 mostrar_video=False, pantalla_completa=False, forzar_offline=False,
                 invertir_ojos=False, usar_alargada=True, cam_cabeza=None, cam_torso=None,
                 modo="competencia"):
        print("\n" + "=" * 68)
        print("🤖 INICIALIZANDO ROBOT AUTÓNOMO ORBIT V4.0")
        print("=" * 68)

        self.mostrar_video = mostrar_video
        self.modo_simulado = modo_simulado
        self.pantalla_completa = pantalla_completa
        self.invertir_ojos = invertir_ojos
        self.silencios_consecutivos = 0
        self.ejecutando = True
        self.buscando_cara_por_sensor = None
        self.tiempo_inicio_giro_sensor = 0.0
        self.estaba_girando = False
        self.baile_activo = False
        self.acople_activo = False
        self.mirando_alrededor = False

        # Determinar estado de conexión automáticamente al inicio
        self.forzar_offline = forzar_offline
        if forzar_offline:
            self.modo_offline = True
            print("🌐 [Orbit Full] MODO OFFLINE FORZADO POR PARÁMETRO (--offline).")
        else:
            hay_net = hay_conexion_internet()
            self.modo_offline = not hay_net
            if self.modo_offline:
                print("🌐 [Orbit Full] Sin conexión a internet detectada al inicio. Activando Modo 100% Offline automático.")
            else:
                print("🌐 [Orbit Full] ¡Conexión a Internet verificada! Modo Online Activado con normalidad.")

        # 0. Motor Facial en Proceso Independiente (MultiProcessing a 60 FPS)
        self.cara = OrbitFaceBackground(fullscreen=self.pantalla_completa)
        self.cara.start()

        # 1. Controlador de Movimiento (MegaPi BTS7960)
        self.movimiento = ControladorMegaPi(puerto=puerto_serial, simulado=self.modo_simulado)
        if hasattr(self.movimiento, "luces"):
            self.movimiento.luces(True)

        def _al_detectar_obstaculo_tof(sensor, dist):
            # En Modo Demo: únicamente sensores Frontal (F) y Trasero (B)
            if self.modo_operacion == getattr(self, "MODO_DEMO", "demo"):
                if getattr(self, "estado_demo", None) in ("ESPERANDO_TOF", "ESPERANDO_TOF_DERECHO"):
                    limite = 100 if sensor == "B" else 160
                    if sensor in ("F", "B") and dist <= limite:
                        sensor_nom = "Frontal (F)" if sensor == "F" else "Trasero (B)"
                        print(f"\n✋ [Orbit Demo] Callback ToF {sensor_nom} detectó mano a {dist}mm -> ¡Iniciando Presentación WRO!")
                        self._iniciar_flujo_demo()
                        return True
                    return True
                else:
                    # Durante la presentación del demo, no rotar chasis por ToF
                    return True

            print(f"🤖 [Orbit Full] ¡Sensor ToF {sensor} detectó persona/obstáculo a {dist}mm!")
            try:
                self.cara.cambiar_expresion("sorprendido")
                self.cara.pestaniar()
            except Exception:
                pass

            # Si está ocupado en modo interactivo especial (baile, aprender Kari'ña, dashboard, escuchando o hablando):
            if self.esta_hablando or getattr(self, "escuchando", False) or getattr(self, "modo_aprender_activo", False) or getattr(self, "baile_activo", False):
                print("🔇 [ToF] Orbit ocupado (hablando/bailando/escuchando). No se gira.")
                return True

            # Si ya hay un giro de búsqueda por sensor en curso:
            if self.buscando_cara_por_sensor is not None:
                return True

            if sensor in ("R", "L"):
                self.mirando_alrededor = False
                self.buscando_cara_por_sensor = sensor
                self.tiempo_inicio_giro_sensor = time.time()
                print(f"🔄 [Orbit Full] Sensor {sensor} activado: Girando continuamente hacia la {'DERECHA' if sensor == 'R' else 'IZQUIERDA'} hasta detectar cara...")
                if self.movimiento:
                    self.movimiento.mover(sensor, 250)
                return True
            elif sensor == "F":
                # Obstáculo frontal: persona ya en frente, esperar alineación visual de cámara
                print("👀 [Orbit Full] Persona frente al sensor frontal. Esperando alineación visual...")
                return True

            return False

        if hasattr(self.movimiento, "activar_tof"):
            self.movimiento.activar_tof(umbral_mm=100, callback=_al_detectar_obstaculo_tof)
        if hasattr(self.movimiento, "consultar_tof"):
            self.movimiento.consultar_tof()

        # 2. Visión Computarizada (Visión Alargada Dual o Monocámara Fallback)
        self.vision = MotorVision(
            indice_camara=indice_camara,
            invertir_ojos=self.invertir_ojos,
            usar_alargada=usar_alargada,
            cam_cabeza=cam_cabeza,
            cam_torso=cam_torso
        )
        self.vision.abrir_camara()

        # 2.1 Estado de Base de Carga / Acople Automático
        self.base_carga_detectada = False
        self.base_carga_info = None

        # 3. Motor de Voz (Kokoro TTS am_echo si offline, ElevenLabs si online)
        self.voz = None
        if self.modo_offline:
            try:
                from offlinevoice import OfflineVoice
                self.voz = OfflineVoice(lang_code='a', voice='am_echo')
                print("🔊 [Orbit Full] Voz offline Kokoro TTS (am_echo) activada.")
            except Exception as e:
                print(f"⚠️ [Orbit Full] Error cargando Kokoro TTS: {e}. Probando motor fallback...")
                try:
                    from voz_piper import VozPiper
                    self.voz = VozPiper(forzar_local=True)
                except Exception:
                    try:
                        from voz import Voz
                        self.voz = Voz()
                    except Exception:
                        pass
        else:
            try:
                self.voz = VozElevenLabs()
            except Exception as e:
                print(f"⚠️ [Orbit Full] Falló ElevenLabs ({e}), activando voz local Kokoro TTS...")
                try:
                    from offlinevoice import OfflineVoice
                    self.voz = OfflineVoice(lang_code='a', voice='am_echo')
                except Exception:
                    try:
                        from voz_piper import VozPiper
                        self.voz = VozPiper()
                    except Exception:
                        try:
                            from voz import Voz
                            self.voz = Voz()
                        except Exception:
                            pass

        # 4. Oído / Reconocimiento de Voz (Bilingüe con prioridad nativa en Español)
        self.oido = OidoMotor() if OidoMotor else None
        if self.oido:
            self.oido.ultimo_idioma = "es"

        # 5. Cerebro Cognitivo y Base Cultural
        self.cerebro = CerebroOrbitV4()
        self.rag = RAGConocimiento()

        # Estados del Flujo
        self.ESTADO_BUSQUEDA = "BUSQUEDA"
        self.ESTADO_SALUDO = "SALUDO"
        self.ESTADO_CONVERSANDO = "CONVERSANDO"
        self.estado_actual = self.ESTADO_BUSQUEDA

        # ── MODOS DE OPERACIÓN WRO 2026 ──────────────────────────────────────
        self.MODO_COMPETENCIA = "competencia"
        self.MODO_JUECES = "jueces"
        self.MODO_STANDBY = "standby"
        self.MODO_DEMO = "demo"
        m_sol = (modo or "competencia").lower().strip()
        self.modo_operacion = m_sol if m_sol in (self.MODO_COMPETENCIA, self.MODO_JUECES, self.MODO_STANDBY, self.MODO_DEMO) else self.MODO_COMPETENCIA
        self.estado_demo = "ESPERANDO_TOF" if self.modo_operacion == self.MODO_DEMO else None
        self._contador_mano_tof = 0
        self.hilo_escucha_modos = None

        # Control de seguimiento ocular 2D continuo con cámara
        self.seguir_ojos_activo = True
        self.hilo_mirada = None

        # Temporizadores de Inactividad
        self.tiempo_ultimo_rostro = time.time()
        self.tiempo_ultima_interaccion = time.time()
        self.conversacion_activa = False

        # 6. Servidor Web Local y Gestor de Centro de Comando / Aprende con Orbit
        self.proceso_dashboard = None
        self.proceso_aprender = None
        self.puerto_dashboard = 8080

        # Control de estado de habla, escucha y aplicaciones interactivas en pantalla
        self.hablando = False
        self.escuchando = False
        self.pensando = False
        self.modo_aprender_activo = False
        self.dashboard_activo = False
        self.proc_reaccion = None
        try:
            import web_historial
            web_historial.iniciar_servidor_segundo_plano(puerto=self.puerto_dashboard)
        except Exception as err_web:
            print(f"⚠️ [Orbit Full] No se pudo inicializar servidor web de historial: {err_web}")

        # Saludos de Bienvenida (Cortos, carismáticos y receptivos - Prioridad Inglés para Jueces WRO)
        self.SALUDOS = [
            "Hello! I am Orbit, your cultural robotic companion. What would you like to explore today?",
            "Welcome! I am Orbit, ready to share the wonders of Venezuela and Puerto Rico. What would you like to know?"
        ]

    @property
    def esta_hablando(self) -> bool:
        """Indica si Orbit está emitiendo voz o reproduciendo una frase/reacción sonora."""
        if getattr(self, "hablando", False):
            return True
        if getattr(self, "proc_reaccion", None) is not None:
            pr = self.proc_reaccion
            if isinstance(pr, subprocess.Popen) and pr.poll() is None:
                return True
            try:
                import pygame
                if pygame.mixer.get_init() and pygame.mixer.get_busy():
                    return True
            except Exception:
                pass
        if getattr(self, "voz", None):
            try:
                if bool(getattr(self.voz, "hablando", False)):
                    return True
            except Exception:
                pass
        return False

    @property
    def chassis_inhibido(self) -> bool:
        """Determina si los motores del chasis deben permanecer completamente inmóviles."""
        return (
            getattr(self, "baile_activo", False)
            or getattr(self, "acople_activo", False)
            or getattr(self, "mirando_alrededor", False)
            or getattr(self, "modo_aprender_activo", False)
            or getattr(self, "dashboard_activo", False)
            or getattr(self, "escuchando", False)
            or self.esta_hablando
        )

    def _lanzar_reaccion_puente(self, idioma="es"):
        """Reproduce de inmediato una frase puente de espera pre-cacheada con la voz normal de Orbit para eliminar silencios."""
        if idioma == "en":
            archivo, texto = random.choice(REACCIONES_EN_PREGUNTA)
            ruta = os.path.join(_DIR_REACCIONES, archivo)
        else:
            archivo, texto = random.choice(REACCIONES_ES_PREGUNTA)
            ruta = os.path.join(_DIR_REACCIONES, archivo)

        if os.path.exists(ruta):
            print(f"⚡ [Orbit] Reacción inmediata: \"{texto}\"")
            if sys.platform == "darwin":
                try:
                    self.proc_reaccion = subprocess.Popen(["afplay", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return self.proc_reaccion
                except Exception:
                    pass
            else:
                try:
                    import pygame
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()
                    s = pygame.mixer.Sound(ruta)
                    s.play()
                    self.proc_reaccion = s
                    return s
                except Exception:
                    try:
                        self.proc_reaccion = subprocess.Popen(["aplay", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return self.proc_reaccion
                    except Exception:
                        pass
        return None

    def _reproducir_efecto_sonido(self, ruta_audio: str):
        """Reproduce un efecto de sonido breve de forma segura en macOS o Raspberry Pi Linux."""
        if not ruta_audio or not os.path.isfile(ruta_audio):
            return None
        if sys.platform == "darwin":
            try:
                return subprocess.Popen(["afplay", ruta_audio], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        else:
            try:
                import pygame
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
                s = pygame.mixer.Sound(ruta_audio)
                s.play()
                return s
            except Exception:
                try:
                    return subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", ruta_audio], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    try:
                        return subprocess.Popen(["aplay", ruta_audio], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except Exception:
                        pass
        return None

    def _reproducir_chime_modo(self):
        """Reproduce el sonido confirmatorio de cambio de modo (igual que en modo demo)."""
        _base = os.path.dirname(os.path.abspath(__file__))
        ruta_chime = os.path.join(_base, "media", "modo_demo_chime.wav")
        if not os.path.isfile(ruta_chime):
            ruta_chime = os.path.join(_base, "media", "modo_demo_chime.mp3")
        if os.path.isfile(ruta_chime):
            print("🔔 [Orbit Modos] 🎵 Reproduciendo sonido confirmatorio de cambio de modo...")
            return self._reproducir_efecto_sonido(ruta_chime)
        return None

    # ── MÉTODOS DE CONTROL DE MODOS WRO 2026 ─────────────────────────────────
    def _interpretar_comando_modo(self, texto: str) -> Optional[str]:
        """
        Interpreta si un texto recibido por voz o teclado contiene un comando
        para activar, desactivar o cambiar entre los 3 modos de Orbit:
        - 'desactivar': modo standby (reposo, solo ojos/motores, silencio de voz)
        - 'activar': modo competencia (todo funcionando normal)
        - 'modo_jueces': modo jueces (espera de activar/desactivar)
        """
        if not texto:
            return None
        t = texto.lower()
        t_clean = t.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").strip()

        # 0. Modo Demo: ÚNICAMENTE si dice "modo demo" o "demo mode" (NUNCA solo "demo")
        patron_demo = r"\b(modo\s+demo|demo\s+mode)\b"
        if re.search(patron_demo, t_clean) and not re.fullmatch(r'\s*demo\s*', t_clean):
            return "modo_demo"

        # 1. Modo Jueces
        if any(f in t_clean for f in ["modo jueces", "modo juez", "modo jurado", "modo evaluacion", "judges mode", "judge mode", "judges", "jury"]):
            return "modo_jueces"

        # 2. Desactivar / Modo Standby (se evalúa antes que 'activar' para evitar colisiones)
        patron_desactivar = r"\b(desactivar|desactivate|deactivate|desactiva|desactive|standby|reposo|apagate|duermete|sleep|turn\s+off|power\s+off)\b"
        if re.search(patron_desactivar, t_clean) or any(f in t_clean for f in ["modo standby", "modo reposo", "entrar en standby", "desactivar robot", "apagar robot", "standby mode", "go to sleep"]):
            return "desactivar"

        # 3. Activar / Modo Competencia
        patron_activar = r"\b(activar|activate|activa|active|competencia|competition|despierta|despertar|wake\s+up|start|start\s+competition)\b"
        if re.search(patron_activar, t_clean) or any(f in t_clean for f in ["modo competencia", "iniciar competencia", "activar robot", "activar competencia", "competition mode", "start competition"]):
            return "activar"

        # 4. Modo Offline / Online (conmutación dinámica)
        es_pregunta_modo = any(t_clean.startswith(w) for w in ["que es", "what is", "como funciona", "how does", "explica", "explain"])
        if not es_pregunta_modo:
            patron_offline = r"\b(modo\s+offline|offline\s+mode|activar\s+offline|cambiar\s+a\s+offline|switch\s+to\s+offline|go\s+offline|ponte\s+offline|sin\s+internet|sin\s+conexion|desconectar)\b"
            if re.search(patron_offline, t_clean) or t_clean in ("offline", "modo offline", "go offline"):
                return "modo_offline"

            patron_online = r"\b(modo\s+online|online\s+mode|activar\s+online|cambiar\s+a\s+online|switch\s+to\s+online|go\s+online|ponte\s+online|con\s+internet|con\s+conexion|conectar)\b"
            if re.search(patron_online, t_clean) or t_clean in ("online", "modo online", "go online"):
                return "modo_online"

        return None

    def cambiar_modo(self, nuevo_modo: str, decir_anuncio: bool = True):
        """
        Cambia el modo de operación de Orbit y ajusta las expresiones y avisos vocales.
        """
        nuevo_modo = (nuevo_modo or "").lower().strip()
        if nuevo_modo not in (self.MODO_COMPETENCIA, self.MODO_JUECES, self.MODO_STANDBY, self.MODO_DEMO):
            return

        anterior = self.modo_operacion
        self.modo_operacion = nuevo_modo
        print(f"\n🔄 [Orbit Modos] Conmutación de modo: {anterior.upper()} ➡️  {nuevo_modo.upper()}")
        self._reproducir_chime_modo()

        lang = getattr(self.cerebro, "language", getattr(self.oido, "ultimo_idioma", "en"))
        if nuevo_modo == self.MODO_COMPETENCIA:
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if decir_anuncio:
                mensaje = "Competition mode activated! All systems ready." if lang == "en" else "¡Modo competencia activado! Todos los sistemas listos."
                print(f"🤖 Orbit: \"{mensaje}\"")
                if self.voz:
                    self.voz.hablar(mensaje, idioma=lang)
                    self._esperar_voz()
            self.estado_actual = self.ESTADO_BUSQUEDA

        elif nuevo_modo == self.MODO_STANDBY:
            self.cara.cambiar_expresion("neutral")
            if decir_anuncio:
                mensaje = "Standby mode activated. Systems at rest." if lang == "en" else "Modo standby activado. Desactivando conversación. Sistemas en reposo."
                print(f"🤖 Orbit: \"{mensaje}\"")
                if self.voz:
                    self.voz.hablar(mensaje, idioma=lang)
                    self._esperar_voz()
            self.estado_actual = self.ESTADO_BUSQUEDA
            self.conversacion_activa = False
            self.movimiento.detener()

        elif nuevo_modo == self.MODO_JUECES:
            self.cara.cambiar_expresion("curioso")
            if decir_anuncio:
                mensaje = "Judges mode activated. Standing by for commands: activate or deactivate." if lang == "en" else "Modo jueces activado. En espera de comandos: activar o desactivar."
                print(f"🤖 Orbit: \"{mensaje}\"")
                if self.voz:
                    self.voz.hablar(mensaje, idioma=lang)
                    self._esperar_voz()
            self.estado_actual = self.ESTADO_BUSQUEDA
            self.conversacion_activa = False
            self.movimiento.detener()

        elif nuevo_modo == self.MODO_DEMO:
            self.cara.cambiar_expresion("feliz")
            self.cara.mirar_a(0.0, 0.0)
            if hasattr(self.movimiento, "luces"):
                self.movimiento.luces(True)
            self.seguir_ojos_activo = True
            self.estado_demo = "ESPERANDO_TOF"
            self.estado_actual = self.ESTADO_BUSQUEDA
            self.conversacion_activa = False
            self.movimiento.detener()

            print("\n🎭 [Orbit Demo] ========================================================")
            print("🎭 [Orbit Demo] MODO DEMO ACTIVADO:")
            print("🎭 [Orbit Demo] • Ojos activos y luces encendidas.")
            print("🎭 [Orbit Demo] • Seguimiento facial continuo activo (cámara + motores 250 PWM).")
            print("🎭 [Orbit Demo] • IA de conversación apagada (en silencio de voz).")
            print("🎭 [Orbit Demo] 👉 Pon tu mano frente al sensor Frontal (ToF F <= 16cm) o Trasero (ToF B <= 10cm) para iniciar...")
            print("🎭 [Orbit Demo] ========================================================\n")

    def cambiar_modo_conexion(self, activar_offline: bool, anunciar: bool = True, idioma: str = "es") -> bool:
        """
        Cambia dinámicamente entre Modo Online (Cloud AI + ElevenLabs) y Modo Offline (Kokoro TTS + RAG Local).
        """
        if activar_offline:
            if self.modo_offline:
                mensaje = "I am already operating in offline mode." if (idioma == "en") else "Ya me encuentro operando en modo offline sin conexión."
                print(f"🤖 Orbit: \"{mensaje}\"")
                if anunciar and self.voz:
                    self.voz.hablar(mensaje, idioma=idioma)
                    self._esperar_voz()
                return True

            self.modo_offline = True
            self.forzar_offline = True
            self._reproducir_chime_modo()
            print("\n🌐 [Orbit Full] Conmutación dinámica: Pasando a MODO 100% OFFLINE...")
            
            # Cambiar motor de voz a Kokoro TTS local
            try:
                from offlinevoice import OfflineVoice
                self.voz = OfflineVoice(lang_code='a', voice='am_echo')
                print("🔊 [Orbit Full] Kokoro TTS (am_echo) activado localmente.")
            except Exception as e:
                print(f"⚠️ [Orbit Full] Fallback de voz local: {e}")
                try:
                    from voz_piper import VozPiper
                    self.voz = VozPiper(forzar_local=True)
                except Exception:
                    pass

            if self.oido:
                self.oido.ultimo_idioma = "en"

            mensaje = (
                "Switched to offline mode. Operating locally with Kokoro synthesis and local cultural knowledge."
                if (idioma == "en") else
                "Modo offline activado. Ahora opero de forma 100% local sin depender de internet."
            )
            print(f"🤖 Orbit: \"{mensaje}\"")
            if anunciar and self.voz:
                self.cara.cambiar_expresion("feliz")
                self.cara.pestaniar()
                self.voz.hablar(mensaje, idioma=idioma)
                self._esperar_voz()
            return True

        else:
            # Quiere modo Online: Verificar si realmente hay conexión a Internet
            hay_net = hay_conexion_internet()
            if not hay_net:
                mensaje = (
                    "Cannot switch to online mode: No active internet connection detected. Remaining in offline mode."
                    if (idioma == "en") else
                    "No puedo activar el modo online porque no detecto conexión a internet activa. Permaneciendo en modo offline."
                )
                print(f"⚠️ [Orbit Full] Intento de pasar a online falló: Sin conexión a internet.")
                print(f"🤖 Orbit: \"{mensaje}\"")
                if anunciar and self.voz:
                    self.cara.cambiar_expresion("triste")
                    self.voz.hablar(mensaje, idioma=idioma)
                    self._esperar_voz()
                return False

            self.modo_offline = False
            self.forzar_offline = False
            self._reproducir_chime_modo()
            print("\n🌐 [Orbit Full] Conexión verificada: Pasando a MODO ONLINE...")

            # Cambiar motor de voz a ElevenLabs / Neural Cloud
            try:
                from voz_elevenlabs import VozElevenLabs
                self.voz = VozElevenLabs()
                print("🔊 [Orbit Full] Motor de voz ElevenLabs activado.")
            except Exception as e:
                print(f"⚠️ [Orbit Full] Falló ElevenLabs ({e}), manteniendo voz actual.")

            mensaje = (
                "Online mode activated! Connected to cloud artificial intelligence and high-definition voice."
                if (idioma == "en") else
                "¡Modo online activado! Conectado a la nube y a los servicios de inteligencia artificial."
            )
            print(f"🤖 Orbit: \"{mensaje}\"")
            if anunciar and self.voz:
                self.cara.cambiar_expresion("feliz")
                self.cara.pestaniar()
                self.voz.hablar(mensaje, idioma=idioma)
                self._esperar_voz()
            return True

    def _bucle_escucha_standby(self):
        """
        Hilo en segundo plano para escuchar continuamente comandos de activación o desactivación
        cuando el robot está en reposo (Standby) o en espera de órdenes de jurados (Modo Jueces).
        """
        while self.ejecutando:
            # En modo competencia durante conversación activa, el micro lo gestiona _ciclo_conversacion
            if self.modo_operacion == self.MODO_COMPETENCIA and self.estado_actual == self.ESTADO_CONVERSANDO:
                time.sleep(0.3)
                continue

            # En standby o modo jueces, escuchar comandos vocales con timeout corto y ágil
            if self.modo_operacion in (self.MODO_STANDBY, self.MODO_JUECES):
                try:
                    texto = ""
                    if self.oido and getattr(self.oido, "disponible", True):
                        try:
                            if hasattr(self.oido, "escuchar_dual") and callable(self.oido.escuchar_dual):
                                res = self.oido.escuchar_dual(timeout=2.0, pausa_silencio=0.45, forzar_offline=self.modo_offline)
                            elif hasattr(self.oido, "escuchar") and callable(self.oido.escuchar):
                                res = self.oido.escuchar(timeout=2.0, pausa_silencio=0.45, forzar_offline=self.modo_offline)
                            else:
                                res = None

                            if isinstance(res, (tuple, list)):
                                texto = (res[0] or "").strip()
                            elif isinstance(res, str):
                                texto = (res or "").strip()
                        except Exception:
                            texto = ""

                    # Entrada alternativa por teclado si se corre en terminal interactiva
                    if not texto:
                        try:
                            import select
                            if select.select([sys.stdin], [], [], 0.05)[0]:
                                linea = sys.stdin.readline().strip()
                                if linea:
                                    texto = linea
                        except Exception:
                            pass

                    if texto and texto != "__TIMEOUT__":
                        print(f"👂 [Orbit Standby/Jueces] Detectado: \"{texto}\"")
                        cmd = self._interpretar_comando_modo(texto)
                        if cmd == "activar":
                            print("⚡ [Comando de Voz] -> ¡ACTIVAR detectado! Pasando a MODO COMPETENCIA.")
                            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=True)
                        elif cmd == "desactivar":
                            print("💤 [Comando de Voz] -> DESACTIVAR detectado. Pasando a MODO STANDBY.")
                            self.cambiar_modo(self.MODO_STANDBY, decir_anuncio=True)
                        elif cmd == "modo_jueces":
                            print("⚖️ [Comando de Voz] -> MODO JUECES detectado.")
                            self.cambiar_modo(self.MODO_JUECES, decir_anuncio=True)
                        elif cmd == "modo_demo":
                            print("🎭 [Comando de Voz] -> MODO DEMO detectado. Entrando en Modo Demo...")
                            self.cambiar_modo(self.MODO_DEMO, decir_anuncio=False)
                        elif cmd == "modo_offline":
                            print("🌐 [Comando de Voz] -> MODO OFFLINE detectado.")
                            self.cambiar_modo_conexion(activar_offline=True, anunciar=True)
                        elif cmd == "modo_online":
                            print("🌐 [Comando de Voz] -> MODO ONLINE detectado.")
                            self.cambiar_modo_conexion(activar_offline=False, anunciar=True)

                except Exception:
                    time.sleep(0.4)

            time.sleep(0.12)

    def iniciar(self):
        print("🚀 [Orbit] Sistema listo. Esperando detección de rostros...")
        print(f"⏱️ [Orbit] Temporizador de inactividad: {TIEMPO_INACTIVIDAD_BUSQUEDA:.0f}s para mirar a los lados con los ojos (chasis quieto).")
        print(f"⚙️ [Orbit] Modo de operación inicial: {self.modo_operacion.upper()}")
        
        # Iniciar hilo de seguimiento ocular 2D continuo con cámara
        self.seguir_ojos_activo = True
        self.hilo_mirada = threading.Thread(target=self._bucle_seguimiento_ojos, daemon=True, name="OrbitGazeTrack")
        self.hilo_mirada.start()
        print("👀 [Orbit Full] Seguimiento visual 2D activo (ojos sincronizados con la cámara).")

        # Iniciar hilo de escucha para activación/desactivación en segundo plano (modos Standby / Jueces)
        self.hilo_escucha_modos = threading.Thread(target=self._bucle_escucha_standby, daemon=True, name="OrbitModosTrack")
        self.hilo_escucha_modos.start()
        print("🎙️ [Orbit Full] Escucha reactiva de modos activa (comandos 'activar' / 'desactivar').")

        # Avisos iniciales según modo
        if self.modo_operacion == self.MODO_JUECES:
            print("⚖️ [Orbit] Modo Jueces activo: esperando comandos de voz 'activar' o 'desactivar'...")
        elif self.modo_operacion == self.MODO_STANDBY:
            print("💤 [Orbit] Modo Standby activo: solo ojos y motores activos, en silencio...")
        elif self.modo_operacion == self.MODO_DEMO:
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_chime = os.path.join(_base, "media", "modo_demo_chime.mp3")
            if not os.path.isfile(ruta_chime):
                ruta_chime = os.path.join(_base, "media", "modo_demo_chime.wav")
            print("🔔 [Orbit Demo] Reproduciendo efecto de sonido de activación inicial...")
            self._reproducir_efecto_sonido(ruta_chime)
            print("🎭 [Orbit] Modo Demo activo: solo ojos y motores activos, esperando mano en ToF Frontal (F <= 16cm) o Trasero (B <= 10cm)...")

        try:
            while self.ejecutando:
                if self.estado_actual == self.ESTADO_BUSQUEDA:
                    self._ciclo_busqueda()
                elif self.estado_actual == self.ESTADO_SALUDO:
                    self._ciclo_saludo()
                elif self.estado_actual == self.ESTADO_CONVERSANDO:
                    self._ciclo_conversacion()
                
                time.sleep(0.01)

        except (KeyboardInterrupt, SystemExit):
            print("\n🛑 [Orbit] Interrupción recibida (Ctrl+C). Deteniendo sistemas...")
            self.ejecutando = False
        finally:
            self.apagar()

    def _bucle_seguimiento_ojos(self):
        """
        Hilo continuo de alta frecuencia (30 FPS) que ejecuta el seguimiento
        en tiempo real tanto de ojos como de motores del chasis a 250 PWM.
        Sigue a la persona SIEMPRE: durante búsqueda, saludo, escucha y habla.
        """
        while self.ejecutando:
            if not self.seguir_ojos_activo:
                time.sleep(0.03)
                continue

            try:
                encontrado, target_x, target_y, cx, w = self.vision.obtener_coordenadas_mirada()
                ahora = time.time()

                if encontrado:
                    self.tiempo_ultimo_rostro = ahora
                    self.cara.mirar_a(target_x, target_y)

                    # Si hay un giro de búsqueda por sensor ToF activo:
                    tiempo_giro_sensor = ahora - getattr(self, "tiempo_inicio_giro_sensor", 0.0)
                    if self.buscando_cara_por_sensor is not None and tiempo_giro_sensor >= 0.35:
                        print(f"🎯 [Orbit Full] ¡Cara detectada en X={cx} tras rotar hacia sensor ({self.buscando_cara_por_sensor})! Frenando y saludando...")
                        self.buscando_cara_por_sensor = None
                        if not self.chassis_inhibido:
                            self.movimiento.mover('W', 250)
                            time.sleep(0.06)
                        self.movimiento.detener()
                        self.estaba_girando = False
                        if self.estado_actual == self.ESTADO_BUSQUEDA:
                            self.estado_actual = self.ESTADO_SALUDO
                    elif self.buscando_cara_por_sensor is not None and tiempo_giro_sensor < 0.35:
                        # Girar continuamente hacia el sensor durante el arranque inicial
                        self.movimiento.mover(self.buscando_cara_por_sensor, 250)

                    # SEGUIMIENTO CONTINUO DE MOTORES DEL CHASIS A 250 PWM
                    # Inhibido 100% si está hablando, en modo aprender (Kari'ña), dashboard, escuchando o bailando
                    if not self.chassis_inhibido and self.buscando_cara_por_sensor is None:
                        centro_x = w // 2
                        zona_muerta = int(w * CENTER_ZONE_FRACTION)
                        lim_izq = centro_x - zona_muerta // 2
                        lim_der = centro_x + zona_muerta // 2

                        if cx < lim_izq:
                            self.estaba_girando = True
                            self.movimiento.mover('L', 250)
                        elif cx > lim_der:
                            self.estaba_girando = True
                            self.movimiento.mover('R', 250)
                        else:
                            if getattr(self, "estaba_girando", False):
                                self.estaba_girando = False
                                self.movimiento.mover('W', 250)
                                time.sleep(0.06)
                            self.movimiento.detener()
                    else:
                        if getattr(self, "estaba_girando", False):
                            self.estaba_girando = False
                        self.movimiento.detener()

                else:
                    # Caso: No hay cara detectada en la trama
                    # A) Si hay búsqueda por sensor ToF activa:
                    if self.buscando_cara_por_sensor is not None:
                        if self.chassis_inhibido:
                            self.buscando_cara_por_sensor = None
                            self.movimiento.detener()
                        elif ahora - self.tiempo_inicio_giro_sensor > 5.0:
                            print("⏱️ [Orbit Full] Timeout de búsqueda por sensor (5s) sin ver cara. Deteniendo giro.")
                            self.buscando_cara_por_sensor = None
                            self.movimiento.detener()
                        else:
                            self.movimiento.mover(self.buscando_cara_por_sensor, 250)
                            self.tiempo_ultimo_rostro = ahora
                    # B) Si no hay búsqueda por sensor ni baile: chasis quieto
                    elif not getattr(self, "baile_activo", False) and not (self.movimiento and getattr(self.movimiento, "_en_giro_guardian", False)):
                        self.estaba_girando = False
                        self.movimiento.detener()

                    # Retornar suavemente los ojos al centro tras 1.6s sin rostro
                    if time.time() - self.tiempo_ultimo_rostro > 1.6:
                        self.cara.mirar_a(0.0, 0.0)

            except Exception as _e_loop:
                pass

            time.sleep(0.033)  # ~30 FPS de actualización

    # ── 1. CICLO DE BÚSQUEDA Y SEGUIMIENTO FACIAL ────────────────────────────
    def _ciclo_busqueda(self):
        ahora = time.time()

        # En MODO DEMO: verificar si se coloca la mano sobre Frontal (F a <=160mm) o Trasero (B a <=100mm)
        if self.modo_operacion == self.MODO_DEMO and getattr(self, "estado_demo", None) in ("ESPERANDO_TOF", "ESPERANDO_TOF_DERECHO"):
            tofs = {}
            if self.movimiento and hasattr(self.movimiento, "get_distancias_tof"):
                tofs = self.movimiento.get_distancias_tof()

            dist_f = tofs.get("F", 9999)
            dist_b = tofs.get("B", 9999)

            disparo = False
            sensor_detectado = None
            dist_det = 9999

            if 15 <= dist_f <= 160:
                disparo = True
                sensor_detectado = "Frontal (F)"
                dist_det = dist_f
            elif 15 <= dist_b <= 100:
                disparo = True
                sensor_detectado = "Trasero (B)"
                dist_det = dist_b

            if disparo:
                print(f"\n✋ [Orbit Demo] ¡Mano detectada en sensor {sensor_detectado} a {dist_det}mm! Iniciando Demo...")
                self._iniciar_flujo_demo()
                return

            # Disparo manual por teclado en terminal para pruebas interactivas
            try:
                import select
                if select.select([sys.stdin], [], [], 0.0)[0]:
                    tecla = sys.stdin.readline().strip().lower()
                    if tecla in ("t", "tof", "start", "demo", "1"):
                        print(f"\n✋ [Orbit Demo] ¡Disparo manual por teclado ('{tecla}')! Iniciando Demo...")
                        self._iniciar_flujo_demo()
                        return
            except Exception:
                pass

        # Si el guardián ToF está ejecutando una maniobra de evasión, pausar el rastreo visual
        # y resetear el temporizador de inactividad para evitar colisiones de motores por serial
        if self.movimiento and getattr(self.movimiento, "_en_giro_guardian", False):
            self.tiempo_ultimo_rostro = ahora
            self.tiempo_ultima_interaccion = ahora
            return

        encontrado, cx, w, frame = self.vision.procesar_trama()

        centro_x = w // 2
        zona_muerta = int(w * CENTER_ZONE_FRACTION)
        lim_izq = centro_x - zona_muerta // 2
        lim_der = centro_x + zona_muerta // 2

        if encontrado:
            self.tiempo_ultimo_rostro = ahora
            self.tiempo_ultima_interaccion = ahora

            # Si la cara se mantiene centrada y confirmada -> Pasar a Saludo (solo en modo competencia)
            if self.vision.cara_confirmada() and (lim_izq <= cx <= lim_der):
                if self.modo_operacion in (self.MODO_STANDBY, self.MODO_JUECES, self.MODO_DEMO):
                    self.movimiento.detener()
                    return
                print("🎯 [Orbit Full] ¡Cara confirmada y centrada! Procediendo a saludar...")
                self.movimiento.detener()
                self.estado_actual = self.ESTADO_SALUDO
                return
        else:
            # REGLA DE 10 SEGUNDOS DE INACTIVIDAD: MIRAR HACIA LOS LADOS CON LOS OJOS (ROBOT QUIETO)
            tiempo_sin_ver = ahora - self.tiempo_ultimo_rostro
            if tiempo_sin_ver >= TIEMPO_INACTIVIDAD_BUSQUEDA and self.buscando_cara_por_sensor is None:
                print(f"\n⏱️ [Orbit] {TIEMPO_INACTIVIDAD_BUSQUEDA:.0f}s sin detectar interacción. Mirando a los lados con los ojos (chasis quieto)...")
                self._mirar_alrededor_ojos()
                self.tiempo_ultimo_rostro = time.time()
                self.tiempo_ultima_interaccion = time.time()

        # Opcional: mostrar ventana gráfica
        if self.mostrar_video and frame is not None:
            cv2.imshow("Orbit Vision V4.0", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.ejecutando = False

    def _mirar_alrededor_ojos(self):
        """
        Mueve suavemente los ojos de Orbit hacia los lados (curiosidad e inspección)
        cuando no hay nadie frente a la cámara tras 10 segundos, sin mover el chasis físico.
        """
        if self.movimiento and getattr(self.movimiento, "_en_giro_guardian", False):
            return

        print("👀 [Orbit Full] Curiosidad: Orbit mira hacia los lados con los ojos (robot quieto)...")
        self.mirando_alrededor = True
        self.seguir_ojos_activo = False
        try:
            # 1. Mirada curiosa hacia la izquierda
            self.cara.cambiar_expresion("sorprendido")
            self.cara.mirar_a(-0.75, 0.10)
            time.sleep(0.8)
            self.cara.pestaniar()
            time.sleep(0.4)

            # 2. Mirada curiosa hacia la derecha
            self.cara.mirar_a(0.75, 0.10)
            time.sleep(0.8)
            self.cara.pestaniar()
            time.sleep(0.4)

            # 3. Retornar suavemente al centro con expresión normal
            self.cara.mirar_a(0.0, 0.0)
            self.cara.cambiar_expresion("normal")
            time.sleep(0.2)
        finally:
            self.mirando_alrededor = False
            self.seguir_ojos_activo = True
            self.cara.cambiar_expresion("normal")
            self.cara.mirar_a(0.0, 0.0)

    def _limpiar_saludo_redundante(self, texto: str) -> str:
        """Elimina '¡Hola!', 'Hola aventurero', etc., ya que Orbit ya se presentó en el saludo inicial."""
        if not texto:
            return ""
        t = texto.strip()
        patron = (
            r'^(¡?\s*(hola|epa|buenas(\s+tardes|\s+días|\s+noches)?|saludos|hello|hi|hey)'
            r'[\s,!\.:]*(amigo|amiga|aventurero|aventurera|explorador|viajero|compañero)?[\s,!\.:]*)+'
        )
        t = re.sub(patron, '', t, flags=re.IGNORECASE).strip()
        t = re.sub(r'^[,\.:;\s]+', '', t).strip()
        if t and t[0].islower():
            t = t[0].upper() + t[1:]
        return t or texto

    def _esperar_voz(self, timeout=None):
        """Espera a que termine de reproducirse el audio de forma segura garantizando chasis inmóvil."""
        self.hablando = True
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.detener()
        try:
            if hasattr(self.voz, "esperar") and callable(self.voz.esperar):
                try:
                    self.voz.esperar(timeout=timeout)
                    return
                except TypeError:
                    self.voz.esperar()
                    return
            if hasattr(self.voz, "_hablar_terminado"):
                time.sleep(0.06)
                self.voz._hablar_terminado.wait(timeout=timeout)
            elif hasattr(self.voz, "hablando"):
                while getattr(self.voz, "hablando", False):
                    time.sleep(0.04)
        finally:
            self.hablando = False
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

    def _iniciar_flujo_demo(self):
        """Inicia activamente la presentación WRO 2026 tras detectar la mano en cualquiera de los dos lados (R o L)."""
        if getattr(self, "estado_demo", None) not in ("ESPERANDO_TOF", "ESPERANDO_TOF_DERECHO"):
            return
        self.movimiento.detener()
        self.buscando_cara_por_sensor = None
        self.estado_demo = "SALUDANDO"
        self.cara.cambiar_expresion("feliz")
        self.cara.pestaniar()

        bienvenida_demo = (
            "Hello! I am Orbit, your cultural robot for WRO 2026! "
            "What would you like to explore today?"
        )
        print(f"\n🤖 Orbit Demo: \"{bienvenida_demo}\"")
        if self.voz:
            self.voz.hablar(bienvenida_demo, idioma="en")
            self._esperar_voz()
            time.sleep(0.15)

        self.estado_demo = "ESPERANDO_PREGUNTA_KARINA"
        self.conversacion_activa = True
        self.estado_actual = self.ESTADO_CONVERSANDO
        self.tiempo_ultima_interaccion = time.time()

    # ── 2. CICLO DE SALUDO ───────────────────────────────────────────────────
    def _ciclo_saludo(self):
        if self.modo_operacion in (self.MODO_STANDBY, self.MODO_JUECES, self.MODO_DEMO):
            self.movimiento.detener()
            self.buscando_cara_por_sensor = None
            self.estado_actual = self.ESTADO_BUSQUEDA
            return
        self.movimiento.detener()
        self.buscando_cara_por_sensor = None
        if self.oido:
            self.oido.ultimo_idioma = "en"
        if hasattr(self, "cerebro") and self.cerebro:
            self.cerebro.language = "en"
        saludo = random.choice(self.SALUDOS)
        print(f"\n🤖 Orbit saluda: \"{saludo}\"")
        
        # Expresión alegre y pestañeo al saludar; ojos siguen al interlocutor
        self.seguir_ojos_activo = True
        self.cara.cambiar_expresion("feliz")
        self.cara.pestaniar()

        # Hablar mediante el motor de voz configurado (Kokoro offline o ElevenLabs online)
        if self.voz:
            self.voz.hablar(saludo, idioma="en")
            self._esperar_voz()
            time.sleep(0.4)
        
        self.cara.cambiar_expresion("normal")
        self.conversacion_activa = True
        self.silencios_consecutivos = 0
        self.tiempo_ultima_interaccion = time.time()
        self.estado_actual = self.ESTADO_CONVERSANDO

    def _ciclo_conversacion_demo(self):
        """
        Bucle de conversación determinista para la demostración de la competencia WRO 2026.
        Garantiza tiempos precisos de 200ms, respuestas exactas y reproducción de multimedia
        independientemente del ruido de fondo o transcripción del auditorio.
        """
        _base = os.path.dirname(os.path.abspath(__file__))

        # ── PASO 1: ESPERANDO PREGUNTA SOBRE LOS KARI'ÑA ─────────────────────
        if self.estado_demo == "ESPERANDO_PREGUNTA_KARINA":
            prompt = "Orbit, tell me about the Kariñas and a word in their language"
            print(f"\n🎤 [Orbit Demo] Ventana de 5 segundos para la pregunta del presentador...")
            print(f"👉 Di: \"{prompt}\"")
            self.cara.cambiar_expresion("escuchando")
            self.escuchando = True
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

            # Delay de 5 segundos para que el presentador formule la pregunta con naturalidad
            inicio_delay = time.time()
            try:
                import select
                while time.time() - inicio_delay < 5.0:
                    if select.select([sys.stdin], [], [], 0.05)[0]:
                        linea = sys.stdin.readline().strip().lower()
                        if any(w in linea for w in ["desactivar", "cancelar", "salir", "exit", "stop demo"]):
                            print("🛑 [Orbit Demo] Demo cancelada por el usuario.")
                            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
                            return
                        break
            except Exception:
                time.sleep(5.0)
            finally:
                self.escuchando = False
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()

            print(f"👤 Presentador [en]: \"Orbit, tell me about the Kariñas and a word in their language\"")
            time.sleep(0.10)

            # Reacción inmediata de Orbit: "What an awesome question!"
            reaccion_demo = "What an awesome question!"
            print(f"⚡ [Orbit Demo] Orbit: \"{reaccion_demo}\"")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if self.voz:
                self.voz.hablar(reaccion_demo, idioma="en")
                self._esperar_voz()

            time.sleep(0.10)

            # Respuesta completa y oficial sobre los Kari'ña (versión ágil para presentación 1:40)
            respuesta_karina = (
                "The Kari'ña are an ancestral indigenous people from Anzoátegui, Venezuela! "
                "To greet each other, they say 'Aññe'! "
                "Here is a look at the Kari'ña and their traditional Mare-Mare music."
            )
            print(f"🤖 Orbit: \"{respuesta_karina}\"")
            self.cara.dilatar_pupilas(1.15)
            if self.voz:
                self.voz.hablar(respuesta_karina, idioma="en")
                self._esperar_voz()

            # REGLA OBLIGATORIA 5: Mostrar imagen en ojos y reproducir canción con coreografía y desvanecimiento suave (fade out)
            ruta_img_karina = os.path.join(_base, "media", "karina.jpg")
            ruta_audio_karina = os.path.join(_base, "media", "karina.mp3")

            print("\n👁️ [Orbit Demo] Visor multimedia: Proyectando imagen Kari'ña en los ojos y ejecutando danza Mare-Mare con fade out...")
            if os.path.isfile(ruta_img_karina):
                self.cara.mostrar_imagen(ruta_img_karina)

            if os.path.isfile(ruta_audio_karina):
                self._reproducir_cancion_con_baile(ruta_audio_karina, duracion=15, nombre="Danza y Canto Sagrado Mare-Mare Kari'ña 🇻🇪", estilo_baile=1, fade_out=True, fade_dur=3.0)

            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.2)
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            # REGLA OBLIGATORIA 6: Preguntar sobre la comida cultural más representativa de Puerto Rico
            pregunta_comida = "Want to know where to eat the most authentic Puerto Rican food?"
            print(f"🤖 Orbit: \"{pregunta_comida}\"")
            if self.voz:
                self.voz.hablar(pregunta_comida, idioma="en")
                self._esperar_voz()

            self.estado_demo = "ESPERANDO_CONFIRMACION_COMIDA_PR"
            self.tiempo_ultima_interaccion = time.time()
            return

        # ── PASO 2: ESPERANDO CONFIRMACIÓN DE COMIDA CULTURAL DE PUERTO RICO ──
        elif self.estado_demo == "ESPERANDO_CONFIRMACION_COMIDA_PR":
            print("\n🎤 [Orbit Demo] Ventana de 2 segundos para la respuesta del presentador...")
            print("👉 Presentador dice: \"Yes!\"")
            self.cara.cambiar_expresion("escuchando")
            self.escuchando = True
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

            inicio_delay = time.time()
            try:
                import select
                while time.time() - inicio_delay < 2.0:
                    if select.select([sys.stdin], [], [], 0.05)[0]:
                        linea = sys.stdin.readline().strip().lower()
                        if any(w in linea for w in ["desactivar", "cancelar", "salir", "exit", "stop demo"]):
                            print("🛑 [Orbit Demo] Demo cancelada por el usuario.")
                            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
                            return
                        break
            except Exception:
                time.sleep(2.0)
            finally:
                self.escuchando = False
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()

            print("👤 Presentador [en]: \"Yes!\"")
            time.sleep(0.10)

            # Explicación oficial de La Casita Blanca en Santurce y pregunta sobre el QR (versión ágil)
            ruta_img_casita = os.path.join(_base, "media", "casita_blanca.jpg")
            if not os.path.isfile(ruta_img_casita):
                ruta_img_casita = os.path.join(_base, "media", "casita_blanca.png")
            if os.path.isfile(ruta_img_casita):
                self.cara.mostrar_imagen(ruta_img_casita)

            explicacion_casita = (
                "The best place is La Casita Blanca in Santurce, San Juan! "
                "An iconic traditional fonda serving hot broth, crispy bacalaítos, and the best mofongo on the island. "
                "Want a QR code for 15 percent off?"
            )
            print(f"🤖 Orbit: \"{explicacion_casita}\"")
            self.cara.cambiar_expresion("feliz")
            if self.voz:
                self.voz.hablar(explicacion_casita, idioma="en")
                self._esperar_voz()

            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.15)
            self.cara.pestaniar()

            self.estado_demo = "ESPERANDO_CONFIRMACION_QR_CASITA"
            self.tiempo_ultima_interaccion = time.time()
            return

        # ── PASO 3: ESPERANDO CONFIRMACIÓN PARA MOSTRAR QR DE LA CASITA BLANCA ─
        elif self.estado_demo == "ESPERANDO_CONFIRMACION_QR_CASITA":
            print("\n🎤 [Orbit Demo] Ventana de 2 segundos para la confirmación del QR...")
            print("👉 Presentador dice: \"Yes, show the QR code!\"")
            self.cara.cambiar_expresion("escuchando")
            self.escuchando = True
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

            inicio_delay = time.time()
            try:
                import select
                while time.time() - inicio_delay < 2.0:
                    if select.select([sys.stdin], [], [], 0.05)[0]:
                        linea = sys.stdin.readline().strip().lower()
                        if any(w in linea for w in ["desactivar", "cancelar", "salir", "exit", "stop demo"]):
                            print("🛑 [Orbit Demo] Demo cancelada por el usuario.")
                            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
                            return
                        break
            except Exception:
                time.sleep(2.0)
            finally:
                self.escuchando = False
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()

            print("👤 Presentador [en]: \"Yes, show the QR code!\"")
            time.sleep(0.10)

            anuncio_qr = (
                "Here is your QR code for 15 percent off at La Casita Blanca with code ORBIT15!"
            )
            print(f"🤖 Orbit: \"{anuncio_qr}\"")
            if self.voz:
                self.voz.hablar(anuncio_qr, idioma="en")

            # Proyectar código QR en pantalla y registrar métrica en BD
            ruta_qr = os.path.join(_base, "media", "qr_casita_blanca.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "casita_blanca_qr.png")
            if os.path.isfile(ruta_qr):
                print("\n🎟️ [Orbit Demo] Visor multimedia: proyectando código QR de La Casita Blanca en ojos...")
                self.cara.mostrar_imagen(ruta_qr)
                print("=" * 64)
                print("🎟️  CÓDIGO DE DESCUENTO LA CASITA BLANCA (SANTURCE, PR): ORBIT-CASITA / ORBIT15 (15% OFF)")
                print("    ¡Escanea el código QR en los ojos de Orbit!")
                print("=" * 64 + "\n")
                try:
                    total_qr = registrar_evento_qr(sponsor_id="casita_blanca", qr_code="ORBIT-CASITA", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Casita Blanca registrado. Total acumulado: {total_qr} escaneos.\n")
                except Exception as _e_qr:
                    print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")

            if self.voz:
                self._esperar_voz()

            print("📱 [Orbit Demo] Manteniendo código QR en pantalla por 3.0s adicionales para permitir escaneo...")
            time.sleep(3.0)

            try:
                self.cara.ocultar_imagen()
            except Exception:
                pass
            time.sleep(0.2)
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            # Pregunta para la canción más famosa y representativa de Puerto Rico
            pregunta_cancion = "Want to hear the most famous song from Puerto Rico?"
            print(f"🤖 Orbit: \"{pregunta_cancion}\"")
            if self.voz:
                self.voz.hablar(pregunta_cancion, idioma="en")
                self._esperar_voz()

            self.estado_demo = "ESPERANDO_CONFIRMACION_TITI"
            self.tiempo_ultima_interaccion = time.time()
            return

        # ── PASO 4: ESPERANDO CONFIRMACIÓN PARA TITÍ ME PREGUNTÓ ───────────────
        elif self.estado_demo == "ESPERANDO_CONFIRMACION_TITI":
            print("\n🎤 [Orbit Demo] Ventana de 2 segundos para la confirmación del baile...")
            print("👉 Presentador dice: \"Yes, let's dance!\"")
            self.cara.cambiar_expresion("escuchando")
            self.escuchando = True
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

            inicio_delay = time.time()
            try:
                import select
                while time.time() - inicio_delay < 2.0:
                    if select.select([sys.stdin], [], [], 0.05)[0]:
                        linea = sys.stdin.readline().strip().lower()
                        if any(w in linea for w in ["desactivar", "cancelar", "salir", "exit", "stop demo"]):
                            print("🛑 [Orbit Demo] Demo cancelada por el usuario.")
                            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
                            return
                        break
            except Exception:
                time.sleep(2.0)
            finally:
                self.escuchando = False
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()

            print("👤 Presentador [en]: \"Yes, let's dance!\"")
            time.sleep(0.10)

            # Frase oficial ágil ("¡A bailar!")
            frase_icono = "Time to dance! Here is 'Tití Me Preguntó' by Bad Bunny!"
            print(f"🤖 Orbit: \"{frase_icono}\" (¡A bailar con el ícono pop!)")
            if self.voz:
                self.voz.hablar(frase_icono, idioma="en")
                self._esperar_voz()

            ruta_audio_titi = os.path.join(_base, "media", "titi.mp3")
            print("\n🇵🇷 [Orbit Demo] ¡Reproduciendo 'Tití Me Preguntó' de Bad Bunny y ejecutando baile rítmico (Baile 2: Zapateo Cruzado)!")
            self._reproducir_cancion_con_baile(ruta_audio_titi, duracion=25, nombre="Tití Me Preguntó - Bad Bunny 🇵🇷", estilo_baile=2, fade_out=True, fade_dur=3.5)

            # REGLA OBLIGATORIA 8: Pregunta de cierre al terminar el baile
            pregunta_final = "Do you want to know anything else about Venezuela, Puerto Rico, or our culture?"
            print(f"🤖 Orbit: \"{pregunta_final}\"")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if self.voz:
                self.voz.hablar(pregunta_final, idioma="en")
                self._esperar_voz()

            # REGLA OBLIGATORIA 9: Retornar a modo normal (competencia), online si hay internet, offline si no
            conectado = False if self.forzar_offline else hay_conexion_internet()
            self.modo_offline = not conectado
            print(f"\n✅ [Orbit Demo] Demostración completada con éxito. Regresando a MODO NORMAL ({'ONLINE' if conectado else 'OFFLINE'})...\n")
            self.estado_demo = None
            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)
            self.estado_actual = self.ESTADO_CONVERSANDO
            self.tiempo_ultima_interaccion = time.time()
            return

        else:
            self.estado_demo = None
            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=False)

    # ── 3. CICLO DE CONVERSACIÓN BILINGÜE ────────────────────────────────────
    def _ciclo_conversacion(self):
        if self.modo_operacion == self.MODO_DEMO:
            self._ciclo_conversacion_demo()
            return
        idioma_actual = getattr(self.cerebro, "language", getattr(self.oido, "ultimo_idioma", "en"))
        prompt_escucha = "Say your question or type in console ('exit' to quit):" if (self.modo_offline or idioma_actual == "en") else "Di tu pregunta o escribe en consola ('salir' para terminar):"
        print(f"\n🎤 [Orbit Escuchando...] {prompt_escucha}")
        
        texto_usuario = ""
        idioma = idioma_actual

        # Expresión de escucha atenta y seguimiento visual directo en 2D
        self.seguir_ojos_activo = True
        self.cara.cambiar_expresion("escuchando")

        try:
            self.escuchando = True
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()
            # En modo offline: pausa de silencio más amplia (2.2s) para hablar sin cortes; online: 0.75s
            pausa_vad = float(os.getenv("ORBIT_PAUSA_SILENCIO_OFFLINE", "2.2")) if self.modo_offline else float(os.getenv("ORBIT_PAUSA_SILENCIO", "0.75"))
            timeout_vad = 15.0 if self.modo_offline else 12.0
            if self.oido and getattr(self.oido, "disponible", True):
                res = None
                try:
                    if hasattr(self.oido, "escuchar_dual") and callable(self.oido.escuchar_dual):
                        res = self.oido.escuchar_dual(timeout=timeout_vad, pausa_silencio=pausa_vad, forzar_offline=self.modo_offline)
                    elif hasattr(self.oido, "escuchar") and callable(self.oido.escuchar):
                        res = self.oido.escuchar(timeout=timeout_vad, pausa_silencio=pausa_vad, forzar_offline=self.modo_offline)
                    else:
                        res = ("", "en" if self.modo_offline else "es")
                except Exception as err_escucha:
                    print(f"⚠️ [Orbit Full] Error en captura de micrófono: {err_escucha}")
                    res = ("", "en" if self.modo_offline else "es")

                if isinstance(res, (tuple, list)):
                    texto_usuario = (res[0] or "").strip() if len(res) > 0 else ""
                    idioma = res[1] if len(res) > 1 else ("en" if self.modo_offline else "es")
                elif isinstance(res, str):
                    texto_usuario = (res or "").strip()
                    idioma = "en" if self.modo_offline else "es"
                else:
                    texto_usuario = ""
                    idioma = "en" if self.modo_offline else "es"

                if idioma == "keyboard":
                    idioma = "en" if (self.modo_offline or any(w in texto_usuario.lower() for w in ["what", "who", "where", "how", "why"])) else "es"
            else:
                # Entrada de teclado si no hay micrófono
                try:
                    prompt_input = "\n👤 You (EN): " if self.modo_offline else "\n👤 Tú: "
                    texto_usuario = input(prompt_input).strip()
                    idioma = "en" if (self.modo_offline or any(w in texto_usuario.lower() for w in ["what", "who", "where", "how"])) else "es"
                except EOFError:
                    texto_usuario = "exit" if self.modo_offline else "salir"
        finally:
            self.escuchando = False
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()

        texto_usuario = (texto_usuario or "").strip()
        if texto_usuario and texto_usuario != "__TIMEOUT__":
            # En modo offline con Kokoro (am_echo), operar estrictamente en inglés
            if self.modo_offline:
                idioma = "en"
            else:
                idioma_prev = getattr(self.oido, "ultimo_idioma", getattr(self.cerebro, "language", "es"))
                if hasattr(self.cerebro, "detectar_idioma"):
                    idioma = self.cerebro.detectar_idioma(texto_usuario, idioma_previo=idioma_prev)
                else:
                    idioma = "es"

            if self.oido:
                self.oido.ultimo_idioma = idioma
            if hasattr(self, "cerebro") and self.cerebro:
                self.cerebro.language = idioma

        # Caso de Silencio / Timeout en escucha
        if not texto_usuario or texto_usuario == "__TIMEOUT__":
            tiempo_sin_hablar = time.time() - self.tiempo_ultima_interaccion
            if tiempo_sin_hablar >= 20.0:
                print("⏱️ [Orbit Full] Inactividad prolongada (20s sin interacción). Finalizando conversación...")
                self.seguir_ojos_activo = False
                self.cara.cambiar_expresion("triste")
                self.cara.mirar_a(0.0, -0.35)
                despedida = "I don't hear anyone around. I'll take a quick rest. See you soon!" if idioma == "en" else "No escucho a nadie por aquí. Me voy a descansar un ratito. ¡Hasta luego!"
                print(f"🤖 Orbit: \"{despedida}\"")
                if self.voz:
                    self.voz.hablar(despedida)
                    self._esperar_voz()
                self._finalizar_conversacion()
                self.seguir_ojos_activo = True
            else:
                # Mantenerse escuchando atentamente sin interrumpir al usuario
                self.cara.cambiar_expresion("escuchando")
            return

        # Caso de Despedida explícita
        if any(w in texto_usuario.lower() for w in ["chao", "adiós", "adios", "bye", "salir", "exit", "quit", "hasta luego", "nos vemos"]):
            self.seguir_ojos_activo = True
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            despedida = "It was wonderful talking with you! Have an amazing day. See you soon!" if (self.modo_offline or idioma == "en") else "¡Fue un gran placer compartir contigo! Que tengas un día maravilloso. ¡Hasta pronto!"
            print(f"🤖 Orbit: \"{despedida}\"")
            if self.voz:
                self.voz.hablar(despedida)
                self._esperar_voz()
            self._finalizar_conversacion()
            return

        print(f"👤 Usuario [{idioma}]: \"{texto_usuario}\"")

        # Comandos de cambio de modos WRO 2026 (activar, desactivar, modo jueces)
        cmd_modo = self._interpretar_comando_modo(texto_usuario)
        if cmd_modo == "desactivar":
            print(f"💤 [Orbit Full] Comando de desactivación detectado: '{texto_usuario}' -> Cambiando a Modo Standby...")
            self.cambiar_modo(self.MODO_STANDBY, decir_anuncio=True)
            self._finalizar_conversacion()
            return
        elif cmd_modo == "activar":
            print(f"⚡ [Orbit Full] Comando de activación detectado: '{texto_usuario}' -> Reafirmando Modo Competencia...")
            self.cambiar_modo(self.MODO_COMPETENCIA, decir_anuncio=True)
            return
        elif cmd_modo == "modo_jueces":
            print(f"⚖️ [Orbit Full] Comando de cambio a modo jueces detectado: '{texto_usuario}'...")
            self.cambiar_modo(self.MODO_JUECES, decir_anuncio=True)
            self._finalizar_conversacion()
            return
        elif cmd_modo == "modo_demo":
            print(f"🎭 [Orbit Full] Comando de modo demo detectado: '{texto_usuario}' -> Activando Modo Demo...")
            self.cambiar_modo(self.MODO_DEMO, decir_anuncio=False)
            self._finalizar_conversacion()
            return
        elif cmd_modo == "modo_offline":
            print(f"🌐 [Orbit Full] Comando de cambio a MODO OFFLINE detectado: '{texto_usuario}'...")
            self.cambiar_modo_conexion(activar_offline=True, anunciar=True, idioma=idioma)
            return
        elif cmd_modo == "modo_online":
            print(f"🌐 [Orbit Full] Comando de cambio a MODO ONLINE detectado: '{texto_usuario}'...")
            self.cambiar_modo_conexion(activar_offline=False, anunciar=True, idioma=idioma)
            return

        # Caso de Comando Especial: "Centro de Comando" (Dashboard Web Local del Robot)
        texto_lower = texto_usuario.lower()
        texto_limpio = re.sub(r'[^\w\s]', '', texto_lower)
        frases_comando_centro = [
            "centro de comando", "centro de mandos", "centro de mando",
            "abrir centro de comando", "abre centro de comando", "abrir centro de mando",
            "ver centro de comando", "mostrar centro de comando", "panel de control",
            "abrir dashboard", "mostrar dashboard", "command center", "fleet command",
            "open command center", "open the command center", "show command center",
            "live monitor", "monitor en vivo"
        ]
        es_cmd_centro = any(f in texto_limpio for f in frases_comando_centro) or (
            ("centro" in texto_limpio or "command" in texto_limpio) and ("comando" in texto_limpio or "mando" in texto_limpio or "center" in texto_limpio)
        )

        if es_cmd_centro:
            print(f"\n🎯 [Orbit Full] ¡Comando detectado: '{texto_usuario}' -> Activando Centro de Comando!")
            self.movimiento.detener()
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            anuncio = "Abriendo Centro de Comando de la Flota Orbit y telemetría de baterías." if (not self.modo_offline and idioma != "en") else "Opening Orbit Fleet Command Center and battery telemetry."
            print(f"🤖 Orbit: \"{anuncio}\"")
            if self.voz:
                self.voz.hablar(anuncio, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)

            # Registrar interacción en historial
            try:
                historial_orbit.registrar_interaccion(
                    pregunta=texto_usuario,
                    respuesta=anuncio,
                    reaccion="⚡ Abriendo Centro de Comando",
                    latencia_ms=100,
                    idioma=idioma,
                    origen="voz",
                    tipo_entrada="comando",
                    tema="sistema"
                )
            except Exception:
                pass

            # Desplegar dashboard y quedar a la espera auditiva de 'cerrar'
            self._abrir_centro_comando()
            self._esperar_comando_cerrar(idioma=idioma)
            return

        # Caso de Comando Especial: "Aprender Kari'ña" / "Aprende con Orbit" / "Duolingo"
        texto_norm_cmd = "".join(c for c in unicodedata.normalize("NFD", texto_lower) if unicodedata.category(c) != "Mn")
        # Corrección fonética preventiva para transcripciones imprecisas de STT
        texto_norm_cmd = re.sub(r'\b(vender\s+hablar|vender)\b', 'aprender hablar', texto_norm_cmd)
        texto_norm_cmd = re.sub(r'\b(the\s+)?(kareens?|kareenas?|careens?)\b', 'karina', texto_norm_cmd)
        patrones_cmd_aprender = [
            r'\b(aprender|aprende|aprendamos|estudiar|practicar|hablar)\b.*?\b(karina|carina|carino)\b',
            r'\b(ensename|ensenar|clase|leccion|lecciones|palabra|palabras)\b.*?\b(karina|carina|carino)\b',
            r'\b(modo\s+)?(karina|carina|carino)\b.*?\b(aprender|aprendizaje|estudiar|duolingo|hablar)\b',
            r'\bmodo\s+(karina|carina|carino)\b',
            r'\b(quiero|deseo|me\s+gustaria|ensename|como|puedo)\b.*?\b(hablar|aprender)\b.*?\b(karina|carina|carino)\b',
            r'\b(quiero|deseo|me\s+gustaria|ensename|como|puedo)\b.*?\bhablar\s+(en\s+)?(karina|carina|carino)\b',
            r'\bhablar\s+(en\s+)?(karina|carina|carino)\b',
            r'\b(lengua|idioma|vocabulario)\s+(en\s+|de\s+los\s+|de\s+la\s+)?(karina|carina|carino)\b',
            r'\b(duolingo|duolingorbit|aprende\s+con\s+orbit)\b',
            r'\b(learn|study|practice|teach\s+me|speak|talk|how\s+to\s+speak)\b.*?\b(karina|carina|carino|indigenous|koreans?|corians?)\b',
            r'\b(want\s+to|wanna|like\s+to)\s+(learn|speak|talk|one).*?\b(karina|carina|carino|indigenous|koreans?|corians?)\b',
            r'\b(language|words?|tongue)\s+(from|of|in)\s+(the\s+)?(karina|carina|carino|indigenous|koreans?|corians?)\b',
            r'\bhow\s+to\s+speak.*?\b(karina|carina|carino|indigenous|koreans?|corians?)\b',
            r'\b(open\s+duolingo|duolingo\s+mode|learn\s+with\s+orbit)\b'
        ]
        if any(re.search(pat, texto_norm_cmd) for pat in patrones_cmd_aprender):
            print(f"\n🎯 [Orbit Full] ¡Comando detectado: '{texto_usuario}' -> Activando Modo Aprende con Orbit (Kari'ña)!")
            self.movimiento.detener()
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            anuncio = (
                "How wonderful to learn our ancestral roots! Opening Learn with Orbit to practice the Kari'ña language."
                if (self.modo_offline or idioma == "en") else
                "¡Qué gran entusiasmo por nuestras raíces ancestrales! Abriendo Aprende con Orbit para practicar la lengua Kari'ña."
            )
            print(f"🤖 Orbit: \"{anuncio}\"")

            # 🚀 Abrir Chromium en paralelo MIENTRAS Orbit habla el anuncio para que esté listo al terminar
            print("🚀 [Orbit Full] Pre-abriendo interfaz Aprende con Orbit en paralelo mientras habla...")
            self._abrir_modo_aprender_karina(idioma=idioma)

            if self.voz:
                self.voz.hablar(anuncio, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)

            try:
                historial_orbit.registrar_interaccion(
                    pregunta=texto_usuario,
                    respuesta=anuncio,
                    reaccion="📚 Abriendo Aprender Kari'ña",
                    latencia_ms=100,
                    idioma=idioma,
                    origen="voz",
                    tipo_entrada="comando",
                    tema="educacion"
                )
            except Exception:
                pass

            self._esperar_comando_cerrar_karina(idioma=idioma)
            return

        # Caso de Comando Especial: "Vuelos" / "Aeropuerto" / "Pantalla de Vuelos"
        patrones_cmd_vuelos = [
            r'\b(vuelo|vuelos|aeropuerto|terminal|avion|aviones|volar)\b',
            r'\b(pantalla\s+de\s+vuelos|itinerario|salidas|llegadas|puerta\s+de\s+embarque|informacion\s+de\s+vuelos)\b',
            r'\b(flight|flights|airport|gate|boarding|departure|departures|arrivals)\b'
        ]
        if any(re.search(pat, texto_norm_cmd) for pat in patrones_cmd_vuelos):
            print(f"\n✈️ [Orbit Full] ¡Comando detectado: '{texto_usuario}' -> Activando Pantalla de Vuelos y Aeropuerto!")
            self.movimiento.detener()
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            anuncio = (
                "Welcome to the airport! Here is the real-time flight departures and terminal information board. The American Airlines flight to Miami is currently boarding at Gate B2, and the Iberia flight to Madrid departs on time at 14:30 from Gate A4. Tap any flight or ask me for terminal assistance!"
                if (self.modo_offline or idioma == "en") else
                "¡Bienvenido al aeropuerto! Aquí tienes la pantalla de información de vuelos y salidas en tiempo real. En este momento el vuelo de American Airlines a Miami está abordando en la puerta B2, y el vuelo de Iberia a Madrid sale a las 14:30 desde la puerta A4 a tiempo. Toca cualquier vuelo en pantalla o dime si buscas algún servicio de la terminal."
            )
            print(f"🤖 Orbit: \"{anuncio}\"")

            print("🚀 [Orbit Full] Pre-abriendo interfaz de Vuelos en paralelo mientras habla...")
            self._abrir_modo_vuelos(idioma=idioma)

            if self.voz:
                self.voz.hablar(anuncio, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)

            try:
                historial_orbit.registrar_interaccion(
                    pregunta=texto_usuario,
                    respuesta=anuncio,
                    reaccion="✈️ Abriendo Pantalla de Vuelos",
                    latencia_ms=100,
                    idioma=idioma,
                    origen="voz",
                    tipo_entrada="comando",
                    tema="aeropuerto"
                )
            except Exception:
                pass

            self._esperar_comando_cerrar_vuelos(idioma=idioma)
            return

        # Caso de Consulta de Componentes / Piezas / Hardware
        patrones_cmd_componentes = [
            r'\b(componente|componentes|piezas|pieza|hardware|circuito|circuitos|partes|parte)\b',
            r'\b(mostrar\s+componentes|ver\s+componentes|mostrar\s+piezas|ver\s+piezas|pantalla\s+de\s+componentes|donde\s+veo|donde\s+puedo\s+ver)\b',
            r'\b(component|components|parts|part|show\s+parts|show\s+components|where\s+can\s+i\s+see)\b'
        ]
        if any(re.search(pat, texto_norm_cmd) for pat in patrones_cmd_componentes):
            print(f"\n⚡ [Orbit Full] ¡Consulta sobre componentes detectada: '{texto_usuario}'!")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()

            anuncio = (
                "If you want to see my components or parts, step closer to the screen at my charging station and you will be able to view all my parts."
                if (self.modo_offline or idioma == "en") else
                "Si quieres ver mis componentes o mis piezas, acércate a la pantalla en mi estación de carga y podrás visualizar todas mis piezas."
            )
            print(f"🤖 Orbit: \"{anuncio}\"")

            if self.voz:
                self.voz.hablar(anuncio, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.2)

            try:
                historial_orbit.registrar_interaccion(
                    pregunta=texto_usuario,
                    respuesta=anuncio,
                    reaccion="⚡ Indicando pantalla de estación de carga",
                    latencia_ms=100,
                    idioma=idioma,
                    origen="voz",
                    tipo_entrada="comando",
                    tema="hardware"
                )
            except Exception:
                pass

            self.cara.cambiar_expresion("normal")
            self.tiempo_ultima_interaccion = time.time()
            return

        # Caso de Comando Especial: "Carga" / "Base de Carga" (Giro 360° y Detección ArUco ID 0)
        frases_carga = [
            "carga", "cargar", "a cargar", "ve a cargar", "ir a cargar",
            "base de carga", "estacion de carga", "estación de carga",
            "buscar carga", "busca la carga", "buscar base", "busca la base",
            "encontrar carga", "dock", "docking", "charge", "charger", "charging",
            "recharge", "recharging", "go charge", "find dock", "charging station",
            "charles", "charlie", "chards", "sharge", "sharj"
        ]
        tokens_carga = set(re.findall(r"\b\w+\b", texto_limpio))
        es_comando_carga = any(f in texto_limpio for f in frases_carga) or (
            "carga" in tokens_carga or "cargar" in tokens_carga or "dock" in tokens_carga or "docking" in tokens_carga or "charger" in tokens_carga
        )

        if es_comando_carga:
            print(f"\n🔋 [Orbit Full] ¡Comando de carga detectado: '{texto_usuario}'!")
            self._ejecutar_busqueda_base_carga(idioma=idioma)
            return

        # Generar respuesta cognitiva cultural
        
        # 1. ⚡ REACCIÓN PUENTE INMEDIATA ON-DEMAND:
        # Se disparará ÚNICAMENTE si Cerebro no tiene un atajo directo en RAM y necesita consultar al LLM
        proc_reaccion = None

        def _notificar_espera_llm():
            nonlocal proc_reaccion
            if proc_reaccion is None:
                proc_reaccion = self._lanzar_reaccion_puente(idioma=idioma)
                self.proc_reaccion = proc_reaccion

        # 2. 🧠 EXPRESIÓN PENSANDO INTERACTIVA:
        # - Mirada reflexiva hacia arriba-derecha
        # - Pupila dilatada cognitivamente
        self.seguir_ojos_activo = False
        print("🤔 [Orbit Full] Pensando la respuesta...")
        self.cara.cambiar_expresion("pensando")
        self.cara.mirar_a(0.50, 0.65)

        # Buscar contexto RAG y respuesta cognitiva (local si offline, nube si online)
        try:
            contexto_rag = self.rag.buscar(texto_usuario, k=2)
        except Exception:
            contexto_rag = ""

        respuesta = self.cerebro.responder(
            texto_usuario,
            idioma=idioma,
            es_continuacion=True,
            forzar_local=self.modo_offline,
            callback_inicio_llm=_notificar_espera_llm
        )
        # Eliminar saludos redundantes de inicio ("¡Hola!", "Hola aventurero", etc.) ya que Orbit ya se presentó
        respuesta = self._limpiar_saludo_redundante(respuesta)
        
        # Esperar a que la frase de reacción inmediata termine de hablar completamente antes de dar la respuesta
        if proc_reaccion:
            try:
                if isinstance(proc_reaccion, subprocess.Popen):
                    proc_reaccion.wait(timeout=8.0)
                elif hasattr(proc_reaccion, "wait"):
                    proc_reaccion.wait(timeout=8.0)
                else:
                    try:
                        import pygame
                        while pygame.mixer.get_busy():
                            time.sleep(0.05)
                    except Exception:
                        pass
            except Exception:
                pass
            self.proc_reaccion = None
            time.sleep(0.12)  # Pausa natural para separar la reacción de la respuesta y liberar CoreAudio

        # 3. 💡 MOMENTO "¡YA SÉ LA RESPUESTA!" (DILATACIÓN DE PUPILA + SNAP DE ATENCIÓN):
        # - Los ojos se enganchan instantáneamente al usuario
        # - Pupila se dilata con entusiasmo (1.30x)
        # - Expresión alegre y pestañeo vivo
        print("💡 [Orbit Full] ¡Ya sé la respuesta! Orbit dilata pupilas y conecta con el usuario.")
        self.seguir_ojos_activo = True
        self.cara.cambiar_expresion("feliz")
        self.cara.dilatar_pupilas(1.30)
        time.sleep(0.18)
        self.cara.pestaniar()

        # 4. 🎬 ACTIVACIÓN ANTICIPADA DE VISOR EN OJOS (Deleite / QR Deleite se muestran MIENTRAS habla)
        accion = getattr(self.cerebro, "accion_pendiente", None)
        activo_visor_mientras_habla = False
        es_qr_mostrado = False

        # Red de seguridad 100% infalible: Si el cerebro no seteó accion_pendiente pero Orbit dice que está mostrando un código QR o imagen en pantalla
        if not accion and respuesta:
            resp_min = respuesta.lower()
            if any(w in resp_min for w in ["qr code", "código qr", "codigo qr", "qr de", "qr for", "special qr", "promo code", "código de descuento", "discount code"]) or ("qr" in resp_min and any(w in resp_min for w in ["screen", "pantalla", "ojos", "eyes", "scan", "escane"])):
                if any(w in resp_min for w in ["casita blanca", "santurce", "casita", "mofongo", "puerto rico"]):
                    accion = "mostrar_qr_casita_blanca"
                elif any(w in resp_min for w in ["deleite", "lecheria", "lechería"]):
                    accion = "mostrar_qr_deleite"
                elif any(w in resp_min for w in ["chocobar", "chocolate"]):
                    accion = "mostrar_qr_chocobar"
                elif any(w in resp_min for w in ["hacienda", "pomarrosa", "muñoz", "munoz", "café", "cafe"]):
                    accion = "mostrar_qr_hacienda"
                elif any(w in resp_min for w in ["toroverde", "toro verde", "orocovis", "tirolesa"]):
                    accion = "mostrar_qr_toroverde"
                elif any(w in resp_min for w in ["paramo", "páramo"]):
                    accion = "mostrar_qr_paramo"
                elif any(w in resp_min for w in ["cacao"]):
                    accion = "mostrar_qr_cacao"
                elif any(w in resp_min for w in ["canaima"]):
                    accion = "mostrar_qr_canaima"
                elif any(w in resp_min for w in ["source", "codigo fuente", "código fuente"]):
                    accion = "mostrar_qr_source"
                else:
                    for sp_k in CATALOGO_SPONSORS_QR:
                        if sp_k in resp_min:
                            accion = f"mostrar_qr_{sp_k}"
                            break

        if accion == "mostrar_deleite":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "deleite.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "deleite_fondo.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "deleite_logo.png")
            if os.path.isfile(ruta_img):
                print("\n👁️ [Orbit Full] Visor multimedia en ojos: proyectando imagen de Deleite Automercado MIENTRAS habla...")
                self.cara.mostrar_imagen(ruta_img)
                activo_visor_mientras_habla = True
                self.cerebro.accion_pendiente = None

        elif accion == "mostrar_qr_deleite":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_qr = os.path.join(_base, "media", "qr_deleite.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "deleite_qr.jpg")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "deleite_qr.png")
            if os.path.isfile(ruta_qr):
                print("\n🎟️ [Orbit Full] Visor multimedia en ojos: proyectando código QR de descuento Deleite MIENTRAS habla...")
                self.cara.mostrar_imagen(ruta_qr)
                print("=" * 64)
                print("🎟️  CÓDIGO DE DESCUENTO DELEITE AUTOMERCADO: ORBIT5 (5% OFF)")
                print("    ¡Escanea el código QR en los ojos de Orbit o menciona 'ORBIT5' en caja!")
                print("=" * 64 + "\n")
                activo_visor_mientras_habla = True
                es_qr_mostrado = True
                self.cerebro.accion_pendiente = None
                try:
                    total_qr = registrar_evento_qr(sponsor_id="deleite", qr_code="ORBIT5", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Deleite registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                except Exception as _e_qr:
                    print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")

        elif accion == "mostrar_casita_blanca":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "casita_blanca.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "casita_blanca.png")
            if os.path.isfile(ruta_img):
                print("\n👁️ [Orbit Full] Visor multimedia en ojos: proyectando foto de La Casita Blanca (Santurce, PR) MIENTRAS habla...")
                self.cara.mostrar_imagen(ruta_img)
                activo_visor_mientras_habla = True
                self.cerebro.accion_pendiente = None

        elif accion == "mostrar_qr_casita_blanca":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_qr = os.path.join(_base, "media", "qr_casita_blanca.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "casita_blanca_qr.png")
            if os.path.isfile(ruta_qr):
                print("\n🎟️ [Orbit Full] Visor multimedia en ojos: proyectando código QR de La Casita Blanca MIENTRAS habla...")
                self.cara.mostrar_imagen(ruta_qr)
                print("=" * 64)
                print("🎟️  CÓDIGO DE DESCUENTO LA CASITA BLANCA (SANTURCE, PR): ORBIT-CASITA / ORBIT15 (15% OFF)")
                print("    ¡Escanea el código QR en los ojos de Orbit o menciona 'ORBIT15' / 'ORBIT-CASITA' en caja!")
                print("=" * 64 + "\n")
                activo_visor_mientras_habla = True
                es_qr_mostrado = True
                self.cerebro.accion_pendiente = None
                try:
                    total_qr = registrar_evento_qr(sponsor_id="casita_blanca", qr_code="ORBIT-CASITA", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Casita Blanca registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                except Exception as _e_qr:
                    print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")

        elif accion and accion.startswith("mostrar_qr_"):
            sp_key = accion.replace("mostrar_qr_", "").strip().lower()
            cfg = CATALOGO_SPONSORS_QR.get(sp_key)
            if not cfg:
                for k in CATALOGO_SPONSORS_QR:
                    if k in sp_key or sp_key in k:
                        cfg = CATALOGO_SPONSORS_QR[k]
                        sp_key = k
                        break
            if cfg:
                _base = os.path.dirname(os.path.abspath(__file__))
                ruta_qr = os.path.join(_base, "media", cfg["file"])
                if os.path.isfile(ruta_qr):
                    print(f"\n🎟️ [Orbit Full] Visor multimedia en ojos: proyectando código QR de {cfg['label']} MIENTRAS habla...")
                    self.cara.mostrar_imagen(ruta_qr)
                    print("=" * 64)
                    print(f"🎟️  PROMO OFICIAL {cfg['label'].upper()}: {cfg['desc']} (Código {cfg['code']})")
                    print("    ¡Escanea el código QR en los ojos de Orbit!")
                    print("=" * 64 + "\n")
                    activo_visor_mientras_habla = True
                    es_qr_mostrado = True
                    self.cerebro.accion_pendiente = None
                    try:
                        total_qr = registrar_evento_qr(sponsor_id=sp_key, qr_code=cfg["code"], robot_id="orbit_1")
                        print(f"📊 [Orbit B2B] QR {cfg['label']} registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                    except Exception as _e_qr:
                        print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")

        # Si la acción pendiente es abrir modo aprender Kari'ña, pre-abrir Chromium en paralelo mientras habla
        if getattr(self.cerebro, "accion_pendiente", None) == "abrir_aprender_karina":
            print("🚀 [Orbit Full] Pre-abriendo interfaz Aprende con Orbit en paralelo mientras habla...")
            self._abrir_modo_aprender_karina(idioma=idioma)

        # 5. 🎙️ ORBIT COMIENZA A HABLAR SIN DEMORAS
        # (Los ojos se mantienen mostrando la imagen o siguiendo a la persona activamente mientras habla)
        print(f"🤖 Orbit: \"{respuesta}\"\n")
        if not activo_visor_mientras_habla:
            self.cara.dilatar_pupilas(1.05)
        if self.voz:
            self.voz.hablar(respuesta, idioma=idioma)
            self._esperar_voz()

        # Si el visor estuvo activo mientras hablaba:
        if activo_visor_mientras_habla:
            if es_qr_mostrado:
                print("📱 [Orbit Full] Manteniendo código QR en pantalla por 7.0 segundos para permitir escaneo con el móvil...")
                time.sleep(7.0)
            else:
                time.sleep(0.3)
            print("👁️ [Orbit Full] Pregunta completada. Ocultando visor de ojos y regresando a mirada natural...")
            self.cara.ocultar_imagen()
            time.sleep(0.4)
            self.cara.cambiar_expresion("normal")
            self.cara.dilatar_pupilas(1.0)
            self.cara.pestaniar()

        # 6. 🎬 EJECUCIÓN DE ACCIONES MULTIMEDIA POSTERIORES (Visor de Ojos Kari'ña / Alma Llanera)
        else:
            self.cara.cambiar_expresion("normal")
            self.cara.dilatar_pupilas(1.0)
            accion_post = getattr(self.cerebro, "accion_pendiente", None)
            if accion_post:
                self.cerebro.accion_pendiente = None
                self._ejecutar_accion_especial(accion_post, idioma)
        
        # Registrar interacción en historial
        historial_orbit.registrar_interaccion(
            pregunta=texto_usuario,
            respuesta=respuesta,
            reaccion="",
            latencia_ms=200,
            idioma=idioma,
            origen="voz"
        )
        
        self.tiempo_ultima_interaccion = time.time()

    def _ejecutar_baile_aleatorio(self, proc=None, duracion: float = 28.0, tipo_baile: int = None):
        """
        Rutina de baile musical autónoma para Orbit (Calibrada: Mínimo 235 PWM, Máximo 255 PWM):
        - Comienza con un calentamiento progresivo (primeros ~2.2s) donde
          empieza a balancearse al compás de la música (rango 235 a 245 PWM).
        - 3 estilos de baile coreografiados con desplazamiento neto = 0:
            1. 'El Vaivén Rítmico' (Balanceo cadencioso lateral y twist, 245-255 PWM) -> Obligatorio para Kari'ña.
            2. 'El Zapateo Cruzado' (Paso rítmico adelante-atrás con twist, 240-250 PWM, neto=0) -> Obligatorio para Tití Me Preguntó.
            3. 'El Remate Festivo & Spin' (Groove progresivo con clímax de giros festivos, 238-255 PWM).
        - Se sincroniza con la duración del audio y mantiene al robot en su zona.
        - Anima la mirada, pupilas y pestañeo en sincronía con el chasis.
        """
        t_inicio = time.time()

        def _cancion_activa():
            if proc and proc.poll() is not None:
                return False
            return (time.time() - t_inicio) < duracion

        if tipo_baile not in (1, 2, 3):
            tipo_baile = random.choice([1, 2, 3])

        nombres_baile = {
            1: "El Vaivén Rítmico (Sway & Twist - 245/255 PWM)",
            2: "El Zapateo Cruzado (Step Adelante/Atrás, Neto=0 - 240/250 PWM)",
            3: "El Remate Festivo (Groove Progresivo & Giro Festivo - 238/255 PWM)"
        }
        print(f"\n🕺 [Orbit Dance Engine] ¡Música sonando! Orbit ejecuta el Baile #{tipo_baile}: '{nombres_baile[tipo_baile]}'")

        try:
            self.cara.cambiar_expresion("feliz")
            self.cara.dilatar_pupilas(1.22)
        except Exception:
            pass

        # ── FASE 0: CALENTAMIENTO PROGRESIVO (Primeros ~2.2s) ──
        # Orbit 'escucha' el ritmo y empieza a balancearse (rango PWM calibrado: 235 a 255)
        print("🎵 [Orbit Dance Engine] Orbit escucha la intro y empieza a moverse (rango PWM: 235 a 255)...")
        pasos_intro = [
            ('L', 235, 0.12, 0.35, -0.25, 0.05),
            ('R', 235, 0.12, 0.35,  0.25, 0.05),
            ('L', 245, 0.16, 0.30, -0.35, 0.10),
            ('R', 245, 0.16, 0.30,  0.35, 0.10),
        ]
        for sentido, vel, t_mov, t_pausa, ox, oy in pasos_intro:
            if not _cancion_activa():
                break
            try:
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.mover(sentido, max(235, min(255, int(vel))))
                self.cara.mirar_a(ox, oy)
            except Exception:
                pass
            time.sleep(t_mov)
            try:
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()
            except Exception:
                pass
            time.sleep(t_pausa)

        # ── FASE PRINCIPAL: RUTINAS COREOGRAFIADAS (Hasta completar duración) ──
        ciclo = 0
        while _cancion_activa():
            ciclo += 1
            tiempo_transcurrido = time.time() - t_inicio
            tiempo_restante = duracion - tiempo_transcurrido

            if tipo_baile == 1:
                # ── BAILE 1: EL VAIVÉN RÍTMICO (Balanceo lateral y twist - 245/255 PWM) ──
                vel_base = 245

                # 1. Giro suave izquierda
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('L', max(235, min(255, vel_base)))
                    self.cara.mirar_a(-0.45, 0.05)
                except Exception: pass
                time.sleep(min(0.35, max(0.1, tiempo_restante)))

                # Pausa en centro
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                except Exception: pass
                time.sleep(0.12)

                # 2. Giro suave derecha
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('R', max(235, min(255, vel_base)))
                    self.cara.mirar_a(0.45, 0.05)
                except Exception: pass
                time.sleep(min(0.35, max(0.1, duracion - (time.time() - t_inicio))))

                # Pausa en centro
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                except Exception: pass
                time.sleep(0.12)

                # Cada 3 ciclos: Doble twist alegre con pestañeo (255 PWM)
                if ciclo % 3 == 0 and _cancion_activa():
                    try:
                        self.cara.dilatar_pupilas(1.30)
                        self.cara.pestaniar()
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.mover('L', 255)
                            time.sleep(0.16)
                            self.movimiento.mover('R', 255)
                            time.sleep(0.16)
                            self.movimiento.mover('L', 255)
                            time.sleep(0.16)
                            self.movimiento.mover('R', 255)
                            time.sleep(0.16)
                            self.movimiento.detener()
                    except Exception: pass
                    time.sleep(0.15)

            elif tipo_baile == 2:
                # ── BAILE 2: EL ZAPATEO CRUZADO (Adelante, Twist, Atrás, Twist - 240/250 PWM - Neto=0) ──
                # Pasito al frente (240 PWM)
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('W', 240)
                    self.cara.mirar_a(0.0, 0.35)
                    self.cara.dilatar_pupilas(1.18)
                except Exception: pass
                time.sleep(0.20)

                # Stop
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                except Exception: pass
                time.sleep(0.10)

                # Twist derecha (250 PWM)
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('R', 250)
                    self.cara.mirar_a(0.40, 0.10)
                except Exception: pass
                time.sleep(0.24)

                # Stop
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                except Exception: pass
                time.sleep(0.10)

                # Pasito atrás compensatorio (240 PWM - recupera posición exacta)
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('S', 240)
                    self.cara.mirar_a(0.0, -0.20)
                    self.cara.dilatar_pupilas(1.26)
                except Exception: pass
                time.sleep(0.20)

                # Stop
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                except Exception: pass
                time.sleep(0.10)

                # Twist izquierda de retorno (250 PWM - recupera ángulo exacto)
                if not _cancion_activa(): break
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.mover('L', 250)
                    self.cara.mirar_a(-0.40, 0.10)
                except Exception: pass
                time.sleep(0.24)

                # Stop & Pestañeo rítmico
                try:
                    if hasattr(self, "movimiento") and self.movimiento:
                        self.movimiento.detener()
                    if ciclo % 2 == 0:
                        self.cara.pestaniar()
                except Exception: pass
                time.sleep(0.12)

            else:
                # ── BAILE 3: EL REMATE FESTIVO (Groove Progresivo con Giros Alegres - 238/255 PWM) ──
                # Si estamos en los últimos 7 segundos de la pista: Clímax festivo con giros amplios (255 PWM máx)
                if tiempo_transcurrido > 21.0:
                    if not _cancion_activa(): break
                    try:
                        self.cara.dilatar_pupilas(1.35)
                        self.cara.mirar_a(0.5, 0.0)
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.mover('R', 255)
                    except Exception: pass
                    time.sleep(0.50)

                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.detener()
                    except Exception: pass
                    time.sleep(0.12)

                    if not _cancion_activa(): break
                    try:
                        self.cara.mirar_a(-0.5, 0.0)
                        self.cara.pestaniar()
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.mover('L', 255)
                    except Exception: pass
                    time.sleep(0.50)

                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.detener()
                    except Exception: pass
                    time.sleep(0.15)
                else:
                    vel_spin = 238 if tiempo_transcurrido < 12.0 else 248
                    t_spin = 0.28 if tiempo_transcurrido < 12.0 else 0.38

                    # Izquierda
                    if not _cancion_activa(): break
                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.mover('L', vel_spin)
                        self.cara.mirar_a(-0.4, 0.15)
                    except Exception: pass
                    time.sleep(t_spin)

                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.detener()
                    except Exception: pass
                    time.sleep(0.12)

                    # Derecha
                    if not _cancion_activa(): break
                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.mover('R', vel_spin)
                        self.cara.mirar_a(0.4, 0.15)
                    except Exception: pass
                    time.sleep(t_spin)

                    try:
                        if hasattr(self, "movimiento") and self.movimiento:
                            self.movimiento.detener()
                    except Exception: pass
                    time.sleep(0.12)

        # Detención final garantizada
        try:
            if hasattr(self, "movimiento") and self.movimiento:
                self.movimiento.detener()
        except Exception:
            pass
        print("🏁 [Orbit Dance Engine] Rutina de baile completada exitosamente.")

    def _reproducir_cancion_con_baile(self, ruta_audio: str, ruta_lir: str = None, duracion: int = 28, nombre: str = "Canción", estilo_baile: int = None, fade_out: bool = True, fade_dur: float = 3.5):
        """
        Reproduce una pista musical y ejecuta coreografía de baile calibrada (Mínimo 235 PWM, Máximo 255 PWM):
        - Tití Me Preguntó -> Siempre Baile 2 (El Zapateo Cruzado).
        - Canción Kari'ña -> Siempre Baile 1 (El Vaivén Rítmico).
        Incluye desvanecimiento gradual de volumen (fade out) para un cierre suave y natural.
        """
        if not os.path.isfile(ruta_audio):
            print(f"⚠️ [Orbit Full] Archivo de audio no encontrado: {ruta_audio}")
            return

        # Selección determinista según la canción solicitada
        tipo_baile_final = estilo_baile
        if tipo_baile_final is None:
            audio_low = (ruta_audio or "").lower()
            nom_low = (nombre or "").lower()
            if "titi" in audio_low or "titi" in nom_low:
                tipo_baile_final = 2
            elif "karina" in audio_low or "karina" in nom_low or "kariña" in nom_low:
                tipo_baile_final = 1

        print(f"\n🎶 [Orbit Full] Reproduciendo {nombre} (clip {duracion}s con fade out) y activando baile autónomo...")
        self.cara.cambiar_expresion("feliz")
        self.cara.dilatar_pupilas(1.20)

        import shutil
        fade_args = []
        if fade_out and duracion > 4:
            fade_st = max(0.5, float(duracion) - float(fade_dur))
            fade_args = ["-af", f"afade=t=out:st={fade_st:.1f}:d={fade_dur:.1f}"]

        if shutil.which("ffplay"):
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-t", str(duracion)] + fade_args + [ruta_audio]
        elif sys.platform == "darwin":
            cmd = ["afplay", "-t", str(duracion), ruta_audio]
        else:
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-t", str(duracion)] + fade_args + [ruta_audio]

        proc = None
        self.baile_activo = True
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"⚠️ Error al reproducir audio: {e}")

        # Pausar ToF durante el baile para evitar que la evasión de colisiones frene el baile rítmico
        tof_pausado = False
        try:
            if hasattr(self, "movimiento") and self.movimiento and getattr(self.movimiento, "conectado", False):
                self.movimiento.desactivar_tof()
                tof_pausado = True
        except Exception:
            pass

        try:
            self._ejecutar_baile_aleatorio(proc=proc, duracion=float(duracion), tipo_baile=tipo_baile_final)
        except Exception as e:
            print(f"⚠️ Error en ejecución de baile: {e}")
        finally:
            # Detener chasis y mantener reposo seguro con ToF activo
            try:
                if hasattr(self, "movimiento") and self.movimiento:
                    self.movimiento.detener()
                    self.movimiento.activar_tof()
                    self.movimiento.consultar_tof()
            except Exception:
                pass

            # Si el proceso de audio sigue vivo, asegurar cierre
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

            time.sleep(0.4)
            self.cara.cambiar_expresion("normal")
            self.cara.dilatar_pupilas(1.0)
            self.cara.mirar_a(0.0, 0.0)
            self.cara.pestaniar()
            self.baile_activo = False

    def _ejecutar_accion_especial(self, accion: str, idioma: str):
        """
        Ejecuta acciones multimedia interactivas (Transición cinematográfica de ojos Kari'ña, Alma Llanera, etc.).
        """
        if not accion:
            return

        if accion == "mostrar_karina":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "karina.mp3")

            print("\n👁️ [Orbit Full] Danza y canto tradicional Kari'ña activados...")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="Danza y Canto Sagrado Mare-Mare Kari'ña 🇻🇪")

            # Pregunta de cierre obligatoria al terminar la música y ocultar el visor
            pregunta_cierre = (
                "Would you like to know more about the Kari'ña or about Venezuela?"
                if idioma == "en" else
                "¿Quieres saber algo más sobre los Kari'ña o sobre Venezuela?"
            )
            print(f"🤖 Orbit: \"{pregunta_cierre}\"\n")
            if self.voz:
                self.voz.hablar(pregunta_cierre)
                self._esperar_voz()

        elif accion == "abrir_aprender_karina":
            self._abrir_modo_aprender_karina(idioma=idioma)
            self._esperar_comando_cerrar_karina(idioma=idioma)
            return

        elif accion == "mostrar_deleite":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "deleite.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "deleite_fondo.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "deleite_logo.png")
            if os.path.isfile(ruta_img):
                print("\n👁️ [Orbit Full] Visor multimedia: mostrando imagen de Deleite Automercado en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.8)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.5)
                self.cara.pestaniar()

        elif accion == "mostrar_qr_deleite":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_qr = os.path.join(_base, "media", "qr_deleite.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "deleite_qr.jpg")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "deleite_qr.png")
            if os.path.isfile(ruta_qr):
                print("\n🎟️ [Orbit Full] Visor multimedia: proyectando código QR de descuento Deleite en ojos...")
                self.cara.mostrar_imagen(ruta_qr)
                print("=" * 64)
                print("🎟️  CÓDIGO DE DESCUENTO DELEITE AUTOMERCADO: ORBIT5 (5% OFF)")
                print("    ¡Escanea el código QR en los ojos de Orbit o menciona 'ORBIT5' en caja!")
                print("=" * 64 + "\n")
                try:
                    total_qr = registrar_evento_qr(sponsor_id="deleite", qr_code="ORBIT5", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Deleite registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                except Exception as _e_qr:
                    print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")
                print("📱 [Orbit Full] Manteniendo código QR en pantalla por 7.0s para permitir escaneo con el móvil...")
                time.sleep(7.0)
                print("👁️ [Orbit Full] Ocultando visor QR. Contrayendo ojos a modo normal...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "mostrar_casita_blanca":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "casita_blanca.jpg")
            if not os.path.isfile(ruta_img):
                ruta_img = os.path.join(_base, "media", "casita_blanca.png")
            if os.path.isfile(ruta_img):
                print("\n👁️ [Orbit Full] Visor multimedia: mostrando foto de La Casita Blanca en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.5)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "mostrar_qr_casita_blanca":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_qr = os.path.join(_base, "media", "qr_casita_blanca.png")
            if not os.path.isfile(ruta_qr):
                ruta_qr = os.path.join(_base, "media", "casita_blanca_qr.png")
            if os.path.isfile(ruta_qr):
                print("\n🎟️ [Orbit Full] Visor multimedia: proyectando código QR de La Casita Blanca en ojos...")
                self.cara.mostrar_imagen(ruta_qr)
                print("=" * 64)
                print("🎟️  CÓDIGO DE DESCUENTO LA CASITA BLANCA (SANTURCE, PR): ORBIT-CASITA / ORBIT15 (15% OFF)")
                print("    ¡Escanea el código QR en los ojos de Orbit o menciona 'ORBIT15' / 'ORBIT-CASITA' en caja!")
                print("=" * 64 + "\n")
                try:
                    total_qr = registrar_evento_qr(sponsor_id="casita_blanca", qr_code="ORBIT-CASITA", robot_id="orbit_1")
                    print(f"📊 [Orbit B2B] QR Casita Blanca registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                except Exception as _e_qr:
                    print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")
                print("📱 [Orbit Full] Manteniendo código QR en pantalla por 7.0s para permitir escaneo con el móvil...")
                time.sleep(7.0)
                print("👁️ [Orbit Full] Ocultando visor QR. Contrayendo ojos a modo normal...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion and accion.startswith("mostrar_qr_"):
            sp_key = accion.replace("mostrar_qr_", "").strip().lower()
            cfg = CATALOGO_SPONSORS_QR.get(sp_key)
            if not cfg:
                for k in CATALOGO_SPONSORS_QR:
                    if k in sp_key or sp_key in k:
                        cfg = CATALOGO_SPONSORS_QR[k]
                        sp_key = k
                        break
            if cfg:
                _base = os.path.dirname(os.path.abspath(__file__))
                ruta_qr = os.path.join(_base, "media", cfg["file"])
                if os.path.isfile(ruta_qr):
                    print(f"\n🎟️ [Orbit Full] Visor multimedia en ojos: proyectando código QR de {cfg['label']}...")
                    self.cara.mostrar_imagen(ruta_qr)
                    print("=" * 64)
                    print(f"🎟️  PROMO OFICIAL {cfg['label'].upper()}: {cfg['desc']} (Código {cfg['code']})")
                    print("    ¡Escanea el código QR en los ojos de Orbit!")
                    print("=" * 64 + "\n")
                    try:
                        total_qr = registrar_evento_qr(sponsor_id=sp_key, qr_code=cfg["code"], robot_id="orbit_1")
                        print(f"📊 [Orbit B2B] QR {cfg['label']} registrado en BD local/cloud. Total acumulado: {total_qr} escaneos.\n")
                    except Exception as _e_qr:
                        print(f"⚠️ [Orbit B2B] Error registrando métrica QR: {_e_qr}\n")
                    print("📱 [Orbit Full] Manteniendo código QR en pantalla por 7.0s para permitir escaneo con el móvil...")
                    time.sleep(7.0)
                    print("👁️ [Orbit Full] Ocultando visor QR. Contrayendo ojos a modo normal...")
                    self.cara.ocultar_imagen()
                    time.sleep(0.4)
                    self.cara.pestaniar()

        elif accion == "mostrar_lecheria":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "lecheria.jpg")
            if os.path.isfile(ruta_img):
                print("\n🏖️ [Orbit Full] Visor multimedia: mostrando foto del Morro de Lechería en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.5)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "mostrar_san_juan":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "san_juan.jpg")
            if os.path.isfile(ruta_img):
                print("\n🏰 [Orbit Full] Visor multimedia: mostrando foto del Viejo San Juan y El Morro en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.5)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "mostrar_convention_center":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "convention_center.jpg")
            if os.path.isfile(ruta_img):
                print("\n🏛️ [Orbit Full] Visor multimedia: mostrando Centro de Convenciones de Puerto Rico en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.5)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "mostrar_wro":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_img = os.path.join(_base, "media", "wro.jpg")
            if os.path.isfile(ruta_img):
                print("\n🤖 [Orbit Full] Visor multimedia: mostrando imagen oficial de la WRO en los ojos...")
                self.cara.mostrar_imagen(ruta_img)
                time.sleep(3.5)
                print("👁️ [Orbit Full] Finalizando visor. Contrayendo ojos y regresando a modo mirada...")
                self.cara.ocultar_imagen()
                time.sleep(0.4)
                self.cara.pestaniar()

        elif accion == "reproducir_alma":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_alma = os.path.join(_base, "media", "alma.mp3")
            self._reproducir_cancion_con_baile(ruta_alma, duracion=28, nombre="Alma Llanera 🇻🇪")

            post_alma = (
                "Long live the joropo and long live Venezuela! Did you enjoy Alma Llanera? What else would you like to explore today?"
                if idioma == "en" else
                "¡Qué viva el joropo y qué viva Venezuela! ¿Te gustó Alma Llanera? ¿Qué más te gustaría saber de Venezuela o Puerto Rico?"
            )
            print(f"🤖 Orbit: \"{post_alma}\"\n")
            if self.voz:
                self.voz.hablar(post_alma)
                self._esperar_voz()

        elif accion == "reproducir_viejo_san_juan":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "en_mi_viejo_san_juan.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="En mi Viejo San Juan 🇵🇷")

            post_sj = (
                "What an emotional masterpiece! En mi Viejo San Juan is truly the heartfelt soul of Puerto Rico. What else would you like to explore?"
                if idioma == "en" else
                "¡Qué joya tan emocionante! 'En mi Viejo San Juan' es el verdadero himno del corazón boricua. ¿Qué más te gustaría descubrir?"
            )
            print(f"🤖 Orbit: \"{post_sj}\"\n")
            if self.voz:
                self.voz.hablar(post_sj)
                self._esperar_voz()

        elif accion == "reproducir_caballo_viejo":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "caballo_viejo.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="Caballo Viejo Simón Díaz 🇻🇪")

            post_cv = (
                "That was Caballo Viejo by the great Simón Díaz! Did you feel the magic of the Venezuelan Llanos?"
                if idioma == "en" else
                "¡Ese fue Caballo Viejo del gran tío Simón Díaz! ¿Sentiste la magia y el sentimiento de los Llanos venezolanos?"
            )
            print(f"🤖 Orbit: \"{post_cv}\"\n")
            if self.voz:
                self.voz.hablar(post_cv)
                self._esperar_voz()

        elif accion == "reproducir_verde_luz":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "verde_luz.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="Verde Luz 🇵🇷")

            post_vl = (
                "Verde Luz touches the deepest roots of Puerto Rico! Would you like to know more about Puerto Rican culture?"
                if idioma == "en" else
                "¡Verde Luz llega directo al corazón de Puerto Rico! ¿Te gustaría conocer más sobre las bellezas y la música de la isla?"
            )
            print(f"🤖 Orbit: \"{post_vl}\"\n")
            if self.voz:
                self.voz.hablar(post_vl)
                self._esperar_voz()

        elif accion == "reproducir_venezuela":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "venezuela.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="'Venezuela' Herrero y Armenteros 🇻🇪")

            post_vz = (
                "What an inspiring masterpiece! 'Venezuela' is truly the heartfelt soul of the nation. What else would you like to explore?"
                if idioma == "en" else
                "¡Qué tema tan conmovedor! 'Venezuela' es una de las canciones patrióticas más hermosas del mundo. ¿De qué otro tema te gustaría hablar hoy?"
            )
            print(f"🤖 Orbit: \"{post_vz}\"\n")
            if self.voz:
                self.voz.hablar(post_vz)
                self._esperar_voz()

        elif accion == "reproducir_rawayana":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "rawayana.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="High - Rawayana 🇻🇪")

            post_rw = (
                "That was High by Rawayana featuring Apache! Pure tropical Venezuelan reggae groove. Did you like the rhythm?"
                if idioma == "en" else
                "¡Esa fue 'High' de Rawayana con Apache! Puro sabor y buena vibra caribeña venezolana. ¿Te gustó el ritmo?"
            )
            print(f"🤖 Orbit: \"{post_rw}\"\n")
            if self.voz:
                self.voz.hablar(post_rw)
                self._esperar_voz()

        elif accion == "reproducir_pr_pop":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "pr_pop.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="Tití Me Preguntó - Bad Bunny 🇵🇷")

            post_pop = (
                "That was Tití Me Preguntó by Bad Bunny, the global superstar representing Puerto Rico's modern pop culture! What else would you like to hear?"
                if idioma == "en" else
                "¡Ese fue 'Tití Me Preguntó' de Bad Bunny, el fenómeno mundial que representa la cultura pop moderna de Puerto Rico! ¿Qué otra canción te gustaría escuchar?"
            )
            print(f"🤖 Orbit: \"{post_pop}\"\n")
            if self.voz:
                self.voz.hablar(post_pop)
                self._esperar_voz()

        elif accion == "reproducir_preciosa":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "preciosa.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="Preciosa - Marc Anthony 🇵🇷")

            post_prec = (
                "What an emotional tribute! 'Preciosa' is the deepest anthem of Puerto Rican pride and identity. What else would you like to discover?"
                if idioma == "en" else
                "¡Qué homenaje tan emocionante! 'Preciosa' de Rafael Hernández es el mayor himno de devoción y amor a Puerto Rico. ¿Qué más te gustaría saber?"
            )
            print(f"🤖 Orbit: \"{post_prec}\"\n")
            if self.voz:
                self.voz.hablar(post_prec)
                self._esperar_voz()

        elif accion == "reproducir_world":
            _base = os.path.dirname(os.path.abspath(__file__))
            ruta_audio = os.path.join(_base, "media", "world.mp3")
            self._reproducir_cancion_con_baile(ruta_audio, duracion=28, nombre="We Will Rock You - Queen 🌍")

            post_wld = (
                "That was We Will Rock You by Queen! An iconic world anthem known in every corner of the Earth. What else would you like to explore?"
                if idioma == "en" else
                "¡Ese fue 'We Will Rock You' de Queen, un clásico del mundo que hace vibrar a personas de todos los países! ¿Te gustaría seguir explorando?"
            )
            print(f"🤖 Orbit: \"{post_wld}\"\n")
            if self.voz:
                self.voz.hablar(post_wld)
                self._esperar_voz()

    # ── CENTRO DE COMANDO & DASHBOARD WEB LOCAL ──────────────────────────────
    def _lanzar_interfaz_web(self, url, titulo="Interfaz Web"):
        """Lanza una URL web en Chromium en pantalla completa optimizada para Raspberry Pi."""
        self.dashboard_activo = True
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.detener()
        print(f"\n🚀 [{titulo}] Desplegando en: {url}")

        # Asegurar servidor web activo en segundo plano
        try:
            import web_historial
            web_historial.iniciar_servidor_segundo_plano(puerto=self.puerto_dashboard)
            web_historial.iniciar_modo_dashboard()
        except Exception:
            pass

        # Flags optimizados para Raspberry Pi y pantalla de Orbit
        flags = [
            f"--app={url}",
            "--start-maximized",
            "--force-device-scale-factor=1.20",  # Escala la interfaz para mayor legibilidad
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-infobars",
            "--disable-session-crashed-bubble",
            "--disable-features=Translate",
            "--password-store=basic",         # Bypass clave / GNOME Keyring
            "--use-mock-keychain",            # Evita popups de contraseñas
            "--disable-save-password-bubble"
        ]

        comandos = [
            ["chromium-browser"] + flags,
            ["chromium"] + flags,
            ["google-chrome"] + flags,
            ["chromium-browser", url],
            ["chromium", url],
            ["google-chrome", url],
            ["xdg-open", url]
        ]

        if sys.platform == "darwin":
            comandos.insert(0, ["open", "-a", "Google Chrome", "--args"] + flags)
            comandos.insert(1, ["open", url])

        for cmd in comandos:
            try:
                self.proceso_dashboard = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )
                print(f"🖥️ [{titulo}] Navegador iniciado ({cmd[0]}).")
                return
            except (FileNotFoundError, PermissionError):
                continue
            except Exception:
                pass

        try:
            import webbrowser
            webbrowser.open(url)
            print(f"🖥️ [{titulo}] Abierto con navegador estándar del sistema.")
        except Exception as e:
            print(f"⚠️ [{titulo}] Error abriendo navegador: {e}")

    def _abrir_centro_comando(self):
        """Abre la interfaz web local del Centro de Comando / Fleet Command (con baterías y telemetría) en Chromium."""
        url = f"http://localhost:{self.puerto_dashboard}/fleet_command.html?t={int(time.time())}"
        self._lanzar_interfaz_web(url, "Fleet Command Center")

    def _esperar_comando_cerrar(self, idioma="es"):
        """
        Mantiene en pantalla el Centro de Comando y escucha atentamente hasta
        que el usuario pronuncie 'cerrar' / 'close' (o 'cierra', 'volver a los ojos', etc.).
        """
        prompt_info = "👂 Orbit is listening. Say 'close' to return to eyes." if idioma == "en" else "👂 Orbit está auditivamente esperando. Di 'cerrar' para volver a los ojos."
        print("=" * 68)
        print("🖥️ [CENTRO DE COMANDO ORBIT ACTIVO]")
        print(prompt_info)
        print("=" * 68)

        self.cara.cambiar_expresion("escuchando")
        
        while self.ejecutando:
            # 1. Si el usuario cerró la ventana manualmente con el mouse o atajo
            if self.proceso_dashboard and self.proceso_dashboard.poll() is not None:
                print("ℹ️ [Centro de Comando] Ventana cerrada por el usuario.")
                break

            # 1.1 Si el usuario hizo clic en Atrás en la interfaz web
            try:
                import web_historial
                if web_historial.es_cierre_dashboard_solicitado():
                    print("🎯 [Centro de Comando] Cierre solicitado desde la interfaz web (botón Atrás).")
                    break
            except Exception:
                pass

            # 2. Escucha activa de voz con pausa corta optimizada para comando
            texto_voz = ""
            try:
                if self.oido and getattr(self.oido, "disponible", True):
                    if hasattr(self.oido, "escuchar_dual") and callable(self.oido.escuchar_dual):
                        res = self.oido.escuchar_dual(timeout=4.5, pausa_silencio=0.70, forzar_offline=self.modo_offline, lang=idioma)
                    elif hasattr(self.oido, "escuchar") and callable(self.oido.escuchar):
                        res = self.oido.escuchar(timeout=4.5, pausa_silencio=0.70, forzar_offline=self.modo_offline, lang=idioma)
                    else:
                        res = ("", idioma)

                    if isinstance(res, (tuple, list)):
                        texto_voz = (res[0] or "").strip()
                    elif isinstance(res, str):
                        texto_voz = (res or "").strip()
                else:
                    # Modo entrada por consola si no hay micrófono
                    try:
                        prompt_cerrar = "⌨️ Say 'close' (or type 'close' in console): " if idioma == "en" else "⌨️ Di 'cerrar' (o escribe 'cerrar' en consola): "
                        print(prompt_cerrar)
                        texto_voz = input("👤 Tú: ").strip()
                    except EOFError:
                        texto_voz = "close" if idioma == "en" else "cerrar"
                    except KeyboardInterrupt:
                        print("\n🛑 [Centro de Comando] Ctrl+C recibido. Cerrando silenciosamente...")
                        self.ejecutando = False
                        self._cerrar_centro_comando(idioma=idioma, decir_despedida=False)
                        return
            except (KeyboardInterrupt, SystemExit):
                print("\n🛑 [Centro de Comando] Ctrl+C recibido. Cerrando silenciosamente...")
                self.ejecutando = False
                self._cerrar_centro_comando(idioma=idioma, decir_despedida=False)
                return
            except Exception as e:
                time.sleep(0.3)
                continue

            texto_voz = (texto_voz or "").lower().strip()
            if not texto_voz or texto_voz == "__TIMEOUT__":
                continue

            print(f"🗣️ [Orbit escuchó]: \"{texto_voz}\"")

            # Detectar comando de cierre seguro sin falsos positivos en comentarios largos
            tokens_cerrar = texto_voz.split()
            es_frase_larga = len(tokens_cerrar) > 5 or len(texto_voz) > 30

            patrones_comando_cierre = [
                r'\b(cerrar|cierra|ci[eé]rral[oa]|cerrando|cerrado)\b',
                r'\b(volver|regresar)\s*(a\s+los\s+ojos|a\s+la\s+pantalla|a\s+la\s+cara)?\b',
                r'\b(salir|exit|close|quit)\b',
                r'^(listo|ok\s+listo)$'
            ]
            
            # Aliases fonéticos de 'cerrar' aislados (ej. "sara", "gerald", "cera", "sea") SOLO si la frase es corta (<= 3 palabras)
            patrones_foneticos_cortos = [
                r'^(sara|sarah|gerald|cheryl|cherar|cera|serra|sea)$',
                r'^(cerrar|cierra|close|volver)\s+(sara|sarah|pantalla|ojos)?$'
            ]

            comando_confirmado = False
            if es_frase_larga:
                # Si el usuario está conversando o comentando datos del dashboard en voz alta,
                # solo cerrar si da una orden explícita dirigida al comando o al dashboard
                if re.search(r'\b(cerrar|cierra|close|exit|salir)\s+(el\s+)?(centro\s+de\s+comando|dashboard|navegador|pantalla|ventana)\b', texto_voz):
                    comando_confirmado = True
                elif texto_voz.startswith(("cerrar", "cierra", "close", "salir")):
                    comando_confirmado = True
            else:
                if any(re.search(pat, texto_voz) for pat in patrones_comando_cierre):
                    comando_confirmado = True
                elif any(re.search(pat, texto_voz) for pat in patrones_foneticos_cortos):
                    comando_confirmado = True

            if comando_confirmado:
                print("🎯 [Centro de Comando] ¡Comando 'cerrar' confirmado!")
                break

        if not self.ejecutando:
            self._cerrar_centro_comando(idioma=idioma, decir_despedida=False)
            return

        # Cerrar el navegador y regresar a los ojos
        self._cerrar_centro_comando(idioma=idioma, decir_despedida=True)

    def _cerrar_centro_comando(self, idioma="es", decir_despedida=True):
        """Cierra el proceso del navegador y devuelve el foco a los ojos de Orbit."""
        self.dashboard_activo = False
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.detener()
        print("🔒 [Centro de Comando] Cerrando navegador y retornando a la cara de Orbit...")
        if self.proceso_dashboard:
            try:
                self.proceso_dashboard.terminate()
                self.proceso_dashboard.wait(timeout=1.2)
            except Exception:
                try:
                    self.proceso_dashboard.kill()
                except Exception:
                    pass
            self.proceso_dashboard = None

        # Asegurar cierre de pestañas en Linux/Raspberry Pi
        if sys.platform.startswith("linux"):
            try:
                subprocess.run(["pkill", "-f", "chromium.*8080"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                subprocess.run(["pkill", "-f", "chromium-browser.*8080"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                # Si wmctrl está disponible en X11, traer ventana de cara al frente
                subprocess.run(["wmctrl", "-a", "Orbit Face"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        elif sys.platform == "darwin":
            try:
                script = 'tell application "Google Chrome" to close (every window whose title contains "ORBIT" or title contains "Fleet" or title contains "localhost:8080")'
                subprocess.run(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass

        # Respuesta amable solo si NO es apagado forzado por Ctrl+C
        if decir_despedida and self.ejecutando:
            mensaje_cierre = "Command center closed. Ready to explore!" if (self.modo_offline or idioma == "en") else "Centro de comando cerrado. ¡Listo para seguir explorando!"
            print(f"🤖 Orbit: \"{mensaje_cierre}\"")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if self.voz:
                self.voz.hablar(mensaje_cierre, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)

            self.cara.cambiar_expresion("normal")
            self.cara.mirar_a(0.0, 0.0)
            self.seguir_ojos_activo = True
            self.tiempo_ultima_interaccion = time.time()

    # ── MODO APRENDE CON ORBIT (KARI'ÑA / DUOLINGO) ──────────────────────────
    def _obtener_ruta_aprende_con_orbit(self):
        """Busca el archivo aprende-con-orbit.html en las rutas estándar del proyecto."""
        _base_actual = os.path.dirname(os.path.abspath(__file__))
        candidatos = [
            os.path.normpath(os.path.join(os.path.dirname(_base_actual), "ORBIT_International", "Interfaz De Orbit", "aprender", "aprende-con-orbit.html")),
            os.path.normpath(os.path.join(_base_actual, "..", "ORBIT_International", "Interfaz De Orbit", "aprender", "aprende-con-orbit.html")),
            "/home/nala/Documents/WRO-2026/ORBIT_International/Interfaz De Orbit/aprender/aprende-con-orbit.html",
            "/home/nala/Desktop/WRO-2026/ORBIT_International/Interfaz De Orbit/aprender/aprende-con-orbit.html",
            os.path.expanduser("~/Documents/WRO-2026/ORBIT_International/Interfaz De Orbit/aprender/aprende-con-orbit.html"),
            os.path.expanduser("~/Desktop/WRO-2026/ORBIT_International/Interfaz De Orbit/aprender/aprende-con-orbit.html"),
        ]
        for c in candidatos:
            if os.path.isfile(c):
                return c
        return None

    def _abrir_modo_aprender_karina(self, idioma="es"):
        """Abre la interfaz interactiva de aprendizaje Kari'ña (Duolingorbit) en Chromium."""
        self.modo_aprender_activo = True
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.detener()
        if getattr(self, "proceso_aprender", None) and self.proceso_aprender.poll() is None:
            print("🖥️ [Aprende con Orbit] El navegador ya está en ejecución en pantalla.")
            return

        try:
            import web_historial
            web_historial.iniciar_servidor_segundo_plano(puerto=self.puerto_dashboard)
            web_historial.iniciar_modo_karina()
        except Exception:
            pass

        ruta_html = self._obtener_ruta_aprende_con_orbit()
        
        # Preferir URL local HTTP para cero restricciones de audio y sesión
        url = f"http://localhost:{self.puerto_dashboard}/aprender/aprende-con-orbit.html?lang=karina&t={int(time.time())}"
        print(f"\n🚀 [Aprende con Orbit] Desplegando interfaz de Kari'ña en: {url}")
        self.movimiento.detener()

        flags = [
            "--kiosk",
            "--start-fullscreen",
            "--start-maximized",
            "--force-device-scale-factor=1.25",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-infobars",
            "--disable-session-crashed-bubble",
            "--disable-features=Translate",
            "--password-store=basic",
            "--use-mock-keychain",
            "--disable-save-password-bubble",
            "--autoplay-policy=no-user-gesture-required",
            "--allow-file-access-from-files",
            "--noerrdialogs",
            "--disable-pinch",
            "--overscroll-history-navigation=0",
            "--window-position=0,0",
            "--window-size=1024,600",
            "--user-data-dir=/tmp/orbit_chromium_kiosk",
            "--check-for-update-interval=31536000",
            "--hide-scrollbars"
        ]

        env = os.environ.copy()
        if "DISPLAY" not in env:
            env["DISPLAY"] = ":0"

        comandos = [
            ["chromium-browser"] + flags + ["--app=" + url],
            ["chromium"] + flags + ["--app=" + url],
            ["chromium-browser"] + flags + [url],
            ["chromium"] + flags + [url],
            ["google-chrome"] + flags + ["--app=" + url],
            ["chromium-browser", "--kiosk", "--window-size=1024,600", "--window-position=0,0", "--user-data-dir=/tmp/orbit_chromium_kiosk", url],
            ["chromium", "--kiosk", "--window-size=1024,600", "--window-position=0,0", "--user-data-dir=/tmp/orbit_chromium_kiosk", url],
            ["xdg-open", url]
        ]

        if sys.platform == "darwin":
            comandos.insert(0, ["open", "-a", "Google Chrome", "--args", "--kiosk", url])
            comandos.insert(1, ["open", url])
            if ruta_html:
                comandos.append(["open", f"file://{ruta_html}?lang=karina"])

        for cmd in comandos:
            try:
                self.proceso_aprender = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=env,
                    start_new_session=True
                )
                print(f"🖥️ [Aprende con Orbit] Navegador iniciado ({cmd[0]}).")
                return
            except (FileNotFoundError, PermissionError):
                continue
            except Exception:
                pass

        try:
            import webbrowser
            webbrowser.open(url)
            print(f"🖥️ [Aprende con Orbit] Abierto con navegador estándar del sistema.")
        except Exception as e:
            print(f"⚠️ [Aprende con Orbit] Error abriendo navegador: {e}")

    def _esperar_comando_cerrar_karina(self, idioma="es"):
        """
        Mantiene en pantalla la interfaz de aprendizaje y escucha atentamente hasta
        que el usuario pronuncie 'muchas gracias por enseñarme' o 'cerrar modo karina',
        o hasta que transcurran 20 segundos sin que nadie toque la pantalla.
        """
        prompt_info = (
            "👂 Orbit is listening. Say 'thank you for teaching me' / 'close karina', or leave untouched for 20s to return to eyes."
            if idioma == "en" else
            "👂 Orbit está escuchando. Di 'muchas gracias por enseñarme' / 'cerrar modo karina', o deja sin tocar la pantalla por 20s para volver a los ojos."
        )
        print("=" * 68)
        print("📚 [MODO APRENDER KARI'ÑA ACTIVO]")
        print(prompt_info)
        print("=" * 68)

        self.cara.cambiar_expresion("escuchando")
        
        try:
            import web_historial
            web_historial.iniciar_modo_karina()
        except Exception:
            web_historial = None

        LIMITE_INACTIVIDAD = 20.0  # 20 segundos sin tocar la pantalla
        cerrado_por_inactividad = False
        
        while self.ejecutando:
            # 1. Si el usuario cerró la ventana manualmente con el mouse o atajo
            if self.proceso_aprender and self.proceso_aprender.poll() is not None:
                print("ℹ️ [Aprende con Orbit] Ventana cerrada por el usuario.")
                break

            # 2. Verificar si hubo solicitud de cierre o 20s de inactividad táctil
            if web_historial:
                if web_historial.es_cierre_karina_solicitado():
                    print("⏱️ [Aprende con Orbit] Cierre activado: 20s sin tocar la pantalla.")
                    cerrado_por_inactividad = True
                    break

                inactividad = web_historial.obtener_inactividad_karina()
                if inactividad >= LIMITE_INACTIVIDAD:
                    print(f"⏱️ [Aprende con Orbit] Inactividad táctil de {inactividad:.1f}s detectada (límite: 20s). Cerrando y retornando a los ojos...")
                    cerrado_por_inactividad = True
                    break

            # 3. Escucha activa de voz con timeout adaptativo corto (~1.6s) para vigilar la pantalla
            texto_voz = ""
            try:
                if self.oido and getattr(self.oido, "disponible", True):
                    if hasattr(self.oido, "escuchar_dual") and callable(self.oido.escuchar_dual):
                        res = self.oido.escuchar_dual(timeout=1.6, pausa_silencio=0.60, forzar_offline=self.modo_offline, lang=idioma)
                    elif hasattr(self.oido, "escuchar") and callable(self.oido.escuchar):
                        res = self.oido.escuchar(timeout=1.6, pausa_silencio=0.60, forzar_offline=self.modo_offline, lang=idioma)
                    else:
                        time.sleep(0.4)
                        res = ("", idioma)

                    if isinstance(res, (tuple, list)):
                        texto_voz = (res[0] or "").strip()
                    elif isinstance(res, str):
                        texto_voz = (res or "").strip()
                else:
                    try:
                        prompt_cerrar = (
                            "⌨️ Say 'thank you for teaching me' or 'close' (or type in console): "
                            if idioma == "en" else
                            "⌨️ Di 'muchas gracias por enseñarme' o 'cerrar modo karina' (o escribe en consola): "
                        )
                        print(prompt_cerrar)
                        texto_voz = input("👤 Tú: ").strip()
                    except EOFError:
                        texto_voz = "close" if idioma == "en" else "cerrar"
                    except KeyboardInterrupt:
                        print("\n🛑 [Aprende con Orbit] Ctrl+C recibido. Apagando silenciosamente...")
                        self.ejecutando = False
                        self._cerrar_modo_aprender_karina(idioma=idioma, decir_despedida=False)
                        return
            except (KeyboardInterrupt, SystemExit):
                print("\n🛑 [Aprende con Orbit] Ctrl+C recibido. Apagando silenciosamente...")
                self.ejecutando = False
                self._cerrar_modo_aprender_karina(idioma=idioma, decir_despedida=False)
                return
            except Exception as e:
                time.sleep(0.3)
                continue

            # Revisar nuevamente tras el ciclo de escucha
            if web_historial:
                if web_historial.es_cierre_karina_solicitado():
                    print("⏱️ [Aprende con Orbit] Cierre activado por inactividad táctil.")
                    cerrado_por_inactividad = True
                    break

                inactividad = web_historial.obtener_inactividad_karina()
                if inactividad >= LIMITE_INACTIVIDAD:
                    print(f"⏱️ [Aprende con Orbit] Inactividad táctil de {inactividad:.1f}s detectada. Cerrando...")
                    cerrado_por_inactividad = True
                    break

            texto_voz = (texto_voz or "").lower().strip()
            if not texto_voz or texto_voz == "__TIMEOUT__":
                continue

            print(f"🗣️ [Orbit escuchó]: \"{texto_voz}\"")
            texto_norm = "".join(c for c in unicodedata.normalize("NFD", texto_voz) if unicodedata.category(c) != "Mn")

            patrones_cierre_karina = [
                r'^\s*(cerrar|cierra|cierral[oa]|terminar|finalizar|salir)\s*$',
                r'\b(cerrar|cierra|cierral[oa]|terminar|finalizar|salir)\s+(el\s+)?(modo\s+)?(karina|carina|carino|duolingo|duolingorbit|aprender|aprendizaje|leccion)\b',
                r'\b(cerrar|cierra|cierral[oa])\s+(la\s+)?(pantalla|ventana|app|aplicacion)\b',
                r'\b(volver|regresar)\s+a\s+(los\s+ojos|la\s+cara|la\s+pantalla|la\s+mirada)\b',
                r'^\s*(ya\s+termine|termine|listo\s+termine|ya\s+esta\s+listo\s+cerremos)\s*$',
                r'\b(muchas\s+)?gracias\s+por\s+(ensenarme|la\s+clase|las\s+clases|la\s+leccion)\b',
                r'^\s*(close|exit|quit)\s*$',
                r'\b(close|exit|quit)\s+(the\s+)?(karina|learning|duolingo|screen|app|lesson)\b',
                r'\b(back\s+to\s+(the\s+)?(eyes|face))\b'
            ]

            comando_confirmado = any(re.search(pat, texto_norm) for pat in patrones_cierre_karina)

            if comando_confirmado:
                print("🎯 [Aprende con Orbit] ¡Comando de cierre confirmado!")
                break

        if web_historial:
            web_historial.detener_modo_karina()

        if not self.ejecutando:
            self._cerrar_modo_aprender_karina(idioma=idioma, decir_despedida=False)
            return

        # Cerrar el navegador y regresar a los ojos
        self._cerrar_modo_aprender_karina(idioma=idioma, decir_despedida=True, motivo_inactividad=cerrado_por_inactividad)

    def _cerrar_modo_aprender_karina(self, idioma="es", decir_despedida=True, motivo_inactividad=False):
        """Cierra el proceso del navegador y devuelve el foco a los ojos de Orbit."""
        self.modo_aprender_activo = False
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.detener()
        print("🔒 [Aprende con Orbit] Cerrando aplicación de aprendizaje y retornando a la cara de Orbit...")
        if self.proceso_aprender:
            try:
                self.proceso_aprender.terminate()
                self.proceso_aprender.wait(timeout=1.2)
            except Exception:
                try:
                    self.proceso_aprender.kill()
                except Exception:
                    pass
            self.proceso_aprender = None

        # Asegurar cierre de pestañas en Linux/Raspberry Pi
        if sys.platform.startswith("linux"):
            try:
                subprocess.run(["pkill", "-f", "chromium.*aprende-con-orbit"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                subprocess.run(["pkill", "-f", "chromium-browser.*aprende-con-orbit"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                subprocess.run(["pkill", "-f", "chromium.*kiosk.*aprender"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                subprocess.run(["wmctrl", "-a", "Orbit Face"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        elif sys.platform == "darwin":
            try:
                script = 'tell application "Google Chrome" to close (every window whose title contains "Learn with ORBIT" or title contains "aprende-con-orbit")'
                subprocess.run(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass

        # Respuesta amable por voz SOLO si el usuario pidió cerrar explícitamente (NO por inactividad)
        if decir_despedida and self.ejecutando and not motivo_inactividad:
            mensaje_cierre = (
                "It was an absolute pleasure teaching you the Kari'ña language! You did a fantastic job. What else would you like to explore?"
                if (self.modo_offline or idioma == "en") else
                "¡Ha sido todo un placer enseñarte la lengua Kari'ña! Practicaste excelente. Recuerda que siempre podemos seguir aprendiendo cuando quieras."
            )
            print(f"🤖 Orbit: \"{mensaje_cierre}\"")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if self.voz:
                self.voz.hablar(mensaje_cierre, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)
        elif motivo_inactividad:
            print("⏱️ [Aprende con Orbit] Retornando a los ojos en silencio tras 20s de inactividad táctil (sin anuncio).")

        self.cara.cambiar_expresion("normal")
        self.cara.mirar_a(0.0, 0.0)
        self.seguir_ojos_activo = True
        self.tiempo_ultima_interaccion = time.time()

    # ── MODO AEROPUERTO & INFORMACIÓN DE VUELOS ──────────────────────────────
    def _abrir_modo_vuelos(self, idioma="es"):
        """Abre la pantalla de información de vuelos y salidas del aeropuerto en Chromium."""
        if getattr(self, "proceso_aprender", None) and self.proceso_aprender.poll() is None:
            print("🖥️ [Modo Vuelos] El navegador ya está en ejecución en pantalla.")
            return

        try:
            import web_historial
            web_historial.iniciar_servidor_segundo_plano(puerto=self.puerto_dashboard)
            web_historial.iniciar_modo_vuelos()
        except Exception:
            pass

        url = f"http://localhost:{self.puerto_dashboard}/aeropuerto.html?t={int(time.time())}"
        print(f"\n✈️ [Modo Vuelos] Desplegando pantalla de vuelos en: {url}")
        self.movimiento.detener()

        flags = [
            "--kiosk",
            "--start-fullscreen",
            "--start-maximized",
            "--force-device-scale-factor=1.25",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-infobars",
            "--disable-session-crashed-bubble",
            "--disable-features=Translate",
            "--password-store=basic",
            "--use-mock-keychain",
            "--disable-save-password-bubble",
            "--autoplay-policy=no-user-gesture-required",
            "--allow-file-access-from-files",
            "--noerrdialogs",
            "--disable-pinch",
            "--overscroll-history-navigation=0",
            "--window-position=0,0",
            "--window-size=1024,600",
            "--user-data-dir=/tmp/orbit_chromium_kiosk",
            "--check-for-update-interval=31536000",
            "--hide-scrollbars"
        ]

        env = os.environ.copy()
        if "DISPLAY" not in env:
            env["DISPLAY"] = ":0"

        comandos = [
            ["chromium-browser"] + flags + ["--app=" + url],
            ["chromium"] + flags + ["--app=" + url],
            ["chromium-browser"] + flags + [url],
            ["chromium"] + flags + [url],
            ["google-chrome"] + flags + ["--app=" + url],
            ["chromium-browser", "--kiosk", "--window-size=1024,600", "--window-position=0,0", "--user-data-dir=/tmp/orbit_chromium_kiosk", url],
            ["chromium", "--kiosk", "--window-size=1024,600", "--window-position=0,0", "--user-data-dir=/tmp/orbit_chromium_kiosk", url],
            ["xdg-open", url]
        ]

        if sys.platform == "darwin":
            comandos.insert(0, ["open", "-a", "Google Chrome", "--args", "--kiosk", url])
            comandos.insert(1, ["open", url])

        for cmd in comandos:
            try:
                self.proceso_aprender = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=env,
                    start_new_session=True
                )
                print(f"🖥️ [Modo Vuelos] Navegador iniciado ({cmd[0]}).")
                return
            except (FileNotFoundError, PermissionError):
                continue
            except Exception:
                pass

        try:
            import webbrowser
            webbrowser.open(url)
            print(f"🖥️ [Modo Vuelos] Abierto con navegador estándar del sistema.")
        except Exception as e:
            print(f"⚠️ [Modo Vuelos] Error abriendo navegador: {e}")

    def _esperar_comando_cerrar_vuelos(self, idioma="es"):
        """
        Mantiene en pantalla la información del aeropuerto hasta que el usuario
        pida cerrar o transcurran 20 segundos sin interacción táctil.
        """
        prompt_info = (
            "👂 Orbit is listening. Say 'close' / 'thank you', or leave untouched for 20s to return to eyes."
            if idioma == "en" else
            "👂 Orbit está escuchando. Di 'cerrar' / 'volver a los ojos' o deja sin tocar la pantalla por 20s."
        )
        print("=" * 68)
        print("✈️ [MODO AEROPUERTO & VUELOS ACTIVO]")
        print(prompt_info)
        print("=" * 68)

        self.cara.cambiar_expresion("escuchando")
        
        try:
            import web_historial
            web_historial.iniciar_modo_vuelos()
        except Exception:
            web_historial = None

        LIMITE_INACTIVIDAD = 20.0
        cerrado_por_inactividad = False
        
        while self.ejecutando:
            if not self.ejecutando:
                break

            if getattr(self, "proceso_aprender", None):
                if self.proceso_aprender.poll() is not None:
                    print("🔒 [Modo Vuelos] Ventana del navegador cerrada externamente.")
                    break

            if web_historial:
                if web_historial.es_cierre_vuelos_solicitado():
                    print("⏱️ [Modo Vuelos] Cierre activado por botón o inactividad táctil.")
                    cerrado_por_inactividad = True
                    break

                inactividad = web_historial.obtener_inactividad_vuelos()
                if inactividad >= LIMITE_INACTIVIDAD:
                    print(f"⏱️ [Modo Vuelos] Inactividad táctil de {inactividad:.1f}s detectada. Cerrando silenciosamente...")
                    cerrado_por_inactividad = True
                    break

            texto_voz = ""
            try:
                if self.oido and getattr(self.oido, "disponible", True):
                    if hasattr(self.oido, "escuchar_dual") and callable(self.oido.escuchar_dual):
                        res = self.oido.escuchar_dual(timeout=1.6, pausa_silencio=0.60, forzar_offline=self.modo_offline, lang=idioma)
                    elif hasattr(self.oido, "escuchar") and callable(self.oido.escuchar):
                        res = self.oido.escuchar(timeout=1.6, pausa_silencio=0.60, forzar_offline=self.modo_offline, lang=idioma)
                    else:
                        time.sleep(0.4)
                        res = ("", idioma)

                    if isinstance(res, (tuple, list)):
                        texto_voz = (res[0] or "").strip()
                    elif isinstance(res, str):
                        texto_voz = (res or "").strip()
                else:
                    try:
                        prompt_cerrar = (
                            "⌨️ Say 'close' or 'back' (or type in console): "
                            if idioma == "en" else
                            "⌨️ Di 'cerrar' o 'volver a los ojos' (o escribe en consola): "
                        )
                        print(prompt_cerrar)
                        texto_voz = input("👤 Tú: ").strip()
                    except EOFError:
                        texto_voz = "close" if idioma == "en" else "cerrar"
                    except KeyboardInterrupt:
                        print("\n🛑 [Modo Vuelos] Ctrl+C recibido. Apagando silenciosamente...")
                        self.ejecutando = False
                        self._cerrar_modo_vuelos(idioma=idioma, decir_despedida=False)
                        return
            except (KeyboardInterrupt, SystemExit):
                print("\n🛑 [Modo Vuelos] Ctrl+C recibido. Apagando silenciosamente...")
                self.ejecutando = False
                self._cerrar_modo_vuelos(idioma=idioma, decir_despedida=False)
                return
            except Exception:
                time.sleep(0.3)
                continue

            if web_historial:
                if web_historial.es_cierre_vuelos_solicitado():
                    print("⏱️ [Modo Vuelos] Cierre activado.")
                    cerrado_por_inactividad = True
                    break

                inactividad = web_historial.obtener_inactividad_vuelos()
                if inactividad >= LIMITE_INACTIVIDAD:
                    print(f"⏱️ [Modo Vuelos] Inactividad táctil detectada ({inactividad:.1f}s).")
                    cerrado_por_inactividad = True
                    break

            texto_voz = (texto_voz or "").lower().strip()
            if not texto_voz or texto_voz == "__TIMEOUT__":
                continue

            print(f"🗣️ [Orbit escuchó]: \"{texto_voz}\"")
            texto_norm = "".join(c for c in unicodedata.normalize("NFD", texto_voz) if unicodedata.category(c) != "Mn")

            patrones_cierre_vuelos = [
                r'^\s*(cerrar|cierra|cierral[oa]|terminar|finalizar|salir)\s*$',
                r'\b(cerrar|cierra|cierral[oa]|terminar|finalizar|salir)\s+(la\s+)?(pantalla|ventana|vuelos|aeropuerto|app)\b',
                r'\b(volver|regresar)\s+a\s+(los\s+ojos|la\s+cara|la\s+mirada)\b',
                r'^\s*(muchas\s+)?gracias\s*$',
                r'^\s*(listo|ya\s+vi|todo\s+claro|perfecto)\s*$',
                r'^\s*(close|exit|quit|back)\s*$'
            ]

            if any(re.search(pat, texto_norm) for pat in patrones_cierre_vuelos):
                print("🎯 [Modo Vuelos] ¡Comando de cierre confirmado!")
                break

        if web_historial:
            web_historial.detener_modo_vuelos()

        if not self.ejecutando:
            self._cerrar_modo_vuelos(idioma=idioma, decir_despedida=False)
            return

        self._cerrar_modo_vuelos(idioma=idioma, decir_despedida=True, motivo_inactividad=cerrado_por_inactividad)

    def _cerrar_modo_vuelos(self, idioma="es", decir_despedida=True, motivo_inactividad=False):
        """Cierra el navegador de vuelos y retorna a los ojos de Orbit."""
        print("🔒 [Modo Vuelos] Cerrando pantalla de vuelos y retornando a la cara de Orbit...")
        if getattr(self, "proceso_aprender", None):
            try:
                self.proceso_aprender.terminate()
                self.proceso_aprender.wait(timeout=1.2)
            except Exception:
                try:
                    self.proceso_aprender.kill()
                except Exception:
                    pass
            self.proceso_aprender = None

        if sys.platform.startswith("linux"):
            try:
                subprocess.run(["pkill", "-f", "chromium.*aeropuerto"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
            try:
                subprocess.run(["wmctrl", "-a", "Orbit Face"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        elif sys.platform == "darwin":
            try:
                script = 'tell application "Google Chrome" to close (every window whose title contains "Aeropuerto" or title contains "aeropuerto")'
                subprocess.run(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass

        if decir_despedida and self.ejecutando and not motivo_inactividad:
            mensaje_despedida = (
                "Have a safe flight and a pleasant journey through our airport!"
                if (self.modo_offline or idioma == "en") else
                "¡Que tengas un excelente viaje y un vuelo muy seguro! Aquí estaré en la terminal por si necesitas algo más."
            )
            print(f"🤖 Orbit: \"{mensaje_despedida}\"")
            self.cara.cambiar_expresion("feliz")
            self.cara.pestaniar()
            if self.voz:
                self.voz.hablar(mensaje_despedida, idioma=idioma)
                self._esperar_voz()
                time.sleep(0.3)
        elif motivo_inactividad:
            print("⏱️ [Modo Vuelos] Retornando a los ojos en silencio tras 20s de inactividad táctil.")

        self.cara.cambiar_expresion("normal")
        self.cara.mirar_a(0.0, 0.0)
        self.seguir_ojos_activo = True
        self.tiempo_ultima_interaccion = time.time()

    # ── BASE DE CARGA & ACOPLE AUTOMÁTICO (RADAR ToF 360° + BLE + DIST 10cm) ─
    def _ejecutar_busqueda_base_carga(self, idioma="es"):
        """
        Rutina autónoma de carga (Carga / Charge / Charger) unificada con `test_charger.py`
        y calibrada en vivo desde `ORBITPRV2.0/calibracion_carga.json`:
          1. Radar ToF 360° fluido (B: 250–750 mm, centrado 1.35 s, confirmación 3.0 s).
          2. Conexión BLE a la base (`70:3E:97:EB:3E:80`) y envío único de 'A' (rojo -> verde).
          3. Reversa con parada exacta por `BLE DIST <= 100 mm` (+ respaldo ToF B).
          4. Espera cargando `pausa_carga_s` (10 s) y salida fluida (`tiempo_giro_salida_s`).
        """
        from test_charger import ejecutar_carga_autonoma

        self.seguir_ojos_activo = False
        self.baile_activo = True
        if getattr(self, "movimiento", None):
            self.movimiento.detener()
            try:
                if hasattr(self.movimiento, "desactivar_tof"):
                    self.movimiento.desactivar_tof()
            except Exception:
                pass

        def _hablar_online(texto: str, idi: str = "es"):
            if self.voz:
                self.voz.hablar(texto, idioma=idi)
                self._esperar_voz()

        try:
            ejecutar_carga_autonoma(
                movimiento=getattr(self, "movimiento", None),
                hablar_fn=_hablar_online,
                cara=getattr(self, "cara", None),
                idioma=idioma,
                cancelar_fn=lambda: not getattr(self, "ejecutando", True),
                modo_offline=bool(getattr(self, "modo_offline", False)),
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
            if getattr(self, "cara", None):
                self.cara.cambiar_expresion("normal")
                self.cara.mirar_a(0.0, 0.0)

    def _confirmar_base_carga(self, cx, cy, m_id, idioma="es"):
        """Fija la base de carga, centra la mirada en ella y emite confirmación."""
        self.movimiento.detener()
        self.base_carga_detectada = True
        self.base_carga_info = {
            "id": int(m_id),
            "cx": int(cx),
            "cy": int(cy),
            "timestamp": time.time(),
            "fecha": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        # Guardar permanentemente en base_carga.json
        try:
            ruta_bc = os.path.join(_BASE_DIR, "base_carga.json")
            with open(ruta_bc, "w", encoding="utf-8") as f_bc:
                json.dump(self.base_carga_info, f_bc, indent=4)
            print(f"💾 [Base de Carga] Posición guardada permanentemente en '{ruta_bc}'.")
        except Exception as e_bc:
            print(f"⚠️ [Base de Carga] Error guardando archivo JSON: {e_bc}")

        # Dirigir la mirada hacia el marcador detectado
        w_f = getattr(self.vision, "frame_width", 640) or 640
        h_f = getattr(self.vision, "frame_height", 765) or 765
        signo_x = 1.0 if self.invertir_ojos else -1.0
        ojo_x = float(np.clip(signo_x * ((cx - (w_f / 2.0)) / (w_f / 2.0)), -0.9, 0.9))
        ojo_y = float(np.clip(- ((cy - (h_f / 2.0)) / (h_f / 2.0)), -0.9, 0.9))

        self.cara.cambiar_expresion("feliz")
        self.cara.pestaniar()
        self.cara.mirar_a(ojo_x, ojo_y)

        anuncio_exito = (
            "¡Base de carga identificada! Me he detenido frente a ella y queda registrada como mi estación de recarga."
            if (not self.modo_offline and idioma != "en") else
            "Charging dock identified! I have stopped right in front of it and saved it as my charging station."
        )
        print(f"🤖 Orbit: \"{anuncio_exito}\"")
        if self.voz:
            self.voz.hablar(anuncio_exito, idioma=idioma)
            self._esperar_voz()
            time.sleep(0.4)

        # Registrar en métricas / historial
        try:
            historial_orbit.registrar_interaccion(
                pregunta="carga",
                respuesta=anuncio_exito,
                reaccion="🔋 Base de Carga Localizada",
                latencia_ms=50,
                idioma=idioma,
                origen="voz",
                tipo_entrada="comando",
                tema="acople_carga"
            )
        except Exception:
            pass

        # Ejecutar 'lo otro después': maniobra de aproximación y acople trasero completo
        self._ejecutar_acople_completo(idioma=idioma)

        self.seguir_ojos_activo = True
        self.tiempo_ultima_interaccion = time.time()
        self.tiempo_ultimo_rostro = time.time()
        self.cara.cambiar_expresion("feliz")

    def _ejecutar_acople_completo(self, idioma="es"):
        """
        Segunda fase del Docking ('lo otro después'):
        1. Aproximación frontal guiada por visión centrada en el marcador (ArUco ID 0)
           hasta que el ancho del marcador alcance ANCHO_CERCA_PX (230 px).
        2. Frenado y Giro de 180° para posicionar los contactos traseros de carga hacia la base.
        3. Retroceso suave (marcha atrás) hacia la estación de recarga.
        4. Acople confirmado: frenado total, cara en modo recarga y anuncio de carga activa.
        """
        print("\n" + "=" * 68)
        print("⚡ [Auto-Docking] INICIANDO FASE DE APROXIMACIÓN Y ACOPLE TRASERO")
        print("=" * 68)

        # Parámetros calibrados de docking_system.py
        ZONA_MUERTA = 35        # Píxeles de tolerancia en el centro
        ANCHO_CERCA_PX = 230    # Tamaño en píxeles del marcador para iniciar giro 180°
        VEL_AVANCE = 75         # Velocidad moderada de aproximación
        VEL_CORRECCION = 70     # Velocidad de micro-corrección angular
        TIEMPO_MAX_APROX = 14.0 # Timeout de aproximación

        # 1. Aproximación
        anuncio_aprox = (
            "Alineando y aproximándome a la estación de carga..."
            if (not self.modo_offline and idioma != "en") else
            "Aligning and approaching charging station..."
        )
        print(f"🤖 Orbit: \"{anuncio_aprox}\"")
        if self.voz:
            self.voz.hablar(anuncio_aprox, idioma=idioma)
            self._esperar_voz()
            time.sleep(0.2)

        t0_aprox = time.time()
        cerca_de_base = False

        while time.time() - t0_aprox < TIEMPO_MAX_APROX and self.ejecutando:
            encontrado, m_id, cx, cy, corners, frame = self.vision.detectar_aruco(target_id=0)

            if not encontrado or corners is None:
                self.movimiento.detener()
                time.sleep(0.05)
                continue

            # Calcular ancho del marcador ArUco en píxeles
            esquinas = corners
            ancho_aruco = int(math.hypot(esquinas[0][0] - esquinas[1][0], esquinas[0][1] - esquinas[1][1]))
            w_pantalla = getattr(self.vision, "frame_width", 640) or 640
            centro_pantalla = w_pantalla // 2
            offset = cx - centro_pantalla

            # Orientar ojos hacia el marcador
            h_pantalla = getattr(self.vision, "frame_height", 765) or 765
            signo_x = 1.0 if self.invertir_ojos else -1.0
            ojo_x = float(np.clip(signo_x * ((cx - centro_pantalla) / (w_pantalla / 2.0)), -0.85, 0.85))
            ojo_y = float(np.clip(- ((cy - (h_pantalla / 2.0)) / (h_pantalla / 2.0)), -0.85, 0.85))
            self.cara.mirar_a(ojo_x, ojo_y)

            # Comprobar si ya está a distancia de acople
            if ancho_aruco >= ANCHO_CERCA_PX:
                print(f"📏 [Auto-Docking] Distancia de acople alcanzada ({ancho_aruco}/{ANCHO_CERCA_PX} px). Frenando...")
                self.movimiento.detener()
                cerca_de_base = True
                break
            elif offset > ZONA_MUERTA:
                self.movimiento.mover('R', VEL_CORRECCION)
            elif offset < -ZONA_MUERTA:
                self.movimiento.mover('L', VEL_CORRECCION)
            else:
                self.movimiento.mover('W', VEL_AVANCE)

            time.sleep(0.03)

        self.movimiento.detener()
        time.sleep(0.3)

        if not cerca_de_base:
            print("⚠️ [Auto-Docking] Tiempo de aproximación completado.")

        # 2. Giro de 180° para dar la espalda a la base (U-Turn)
        anuncio_giro = (
            "Girando 180 grados para acoplar contactos traseros..."
            if (not self.modo_offline and idioma != "en") else
            "Turning 180 degrees for rear contact docking..."
        )
        print(f"🤖 Orbit: \"{anuncio_giro}\"")
        if self.voz:
            self.voz.hablar(anuncio_giro, idioma=idioma)
            self._esperar_voz()
            time.sleep(0.2)

        print("🔄 [Auto-Docking] Ejecutando giro 180°...")
        self.cara.cambiar_expresion("escuchando")
        self.movimiento.girar_angulo(180, vel=100, timeout=3.5)
        self.movimiento.detener()
        time.sleep(0.3)

        # 3. Retroceso suave hacia los pines de carga
        anuncio_retro = (
            "Retrocediendo hacia los pines de recarga..."
            if (not self.modo_offline and idioma != "en") else
            "Reversing into charging pins..."
        )
        print(f"🤖 Orbit: \"{anuncio_retro}\"")
        if self.voz:
            self.voz.hablar(anuncio_retro, idioma=idioma)
            self._esperar_voz()

        print("⚡ [Auto-Docking] Retrocediendo suavemente...")
        self.movimiento.mover('S', 55)
        time.sleep(2.5) # Retroceso controlado
        self.movimiento.detener()

        # 4. Estado Conectado y Cargando
        print("\n" + "=" * 68)
        print("⚡ ¡ORBIT ACOPLADO Y CONECTADO A LA BASE DE CARGA! ⚡")
        print("=" * 68 + "\n")
        self.cara.cambiar_expresion("feliz")
        self.cara.pestaniar()

        anuncio_fin = (
            "¡Acople completado! Orbit conectado a la base de carga. Batería en recarga."
            if (not self.modo_offline and idioma != "en") else
            "Docking complete! Orbit connected to charging station. Battery recharging."
        )
        print(f"🤖 Orbit: \"{anuncio_fin}\"")
        if self.voz:
            self.voz.hablar(anuncio_fin, idioma=idioma)
            self._esperar_voz()

    def _finalizar_conversacion(self):
        """Transición limpia de fin de conversación hacia búsqueda activa."""
        self.conversacion_activa = False
        self.buscando_cara_por_sensor = None
        self.silencios_consecutivos = 0
        self.movimiento.detener()
        if self.oido:
            self.oido.ultimo_idioma = "es"
        self.tiempo_ultimo_rostro = time.time() # Iniciar conteo de 15s para mirar alrededor
        self.tiempo_ultima_interaccion = time.time()
        self.estado_actual = self.ESTADO_BUSQUEDA
        print(f"🔄 [Orbit] Retornando a modo búsqueda. Si pasan {TIEMPO_INACTIVIDAD_BUSQUEDA:.0f}s sin personas, mirará a los lados con los ojos (chasis quieto).\n")

    def apagar(self):
        self.seguir_ojos_activo = False
        self.ejecutando = False
        self._cerrar_centro_comando(decir_despedida=False)
        self._cerrar_modo_aprender_karina(decir_despedida=False)
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.luces(False)
        if hasattr(self, "cara") and self.cara:
            self.cara.stop()
        if hasattr(self, "movimiento") and self.movimiento:
            self.movimiento.cerrar()
        if hasattr(self, "vision") and self.vision:
            self.vision.cerrar()
        print("👋 [Orbit Full] Robot y proceso facial apagados correctamente.")


# =============================================================================
# 🏁 PUNTO DE ENTRADA PRINCIPAL
# =============================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Orbit V4.0 — Robot Autónomo Bilingüe")
    parser.add_argument("--puerto", type=str, default=None, help="Puerto serial de MegaPi (ej. /dev/ttyUSB0)")
    parser.add_argument("--cam", type=int, default=0, help="Índice de la cámara USB (si se usa modo monocámara)")
    parser.add_argument("--single-cam", action="store_true", help="Forzar modo de una sola cámara (desactiva visión alargada)")
    parser.add_argument("--cam-cabeza", type=int, default=None, help="Índice de la cámara Cabeza (por defecto calibración /dev/video1)")
    parser.add_argument("--cam-torso", type=int, default=None, help="Índice de la cámara Torso (por defecto calibración /dev/video0)")
    parser.add_argument("--sim", action="store_true", help="Ejecutar en modo simulado sin hardware físico")
    parser.add_argument("--gui", action="store_true", help="Mostrar ventana de video con HUD de centrado")
    parser.add_argument("--fullscreen", action="store_true", help="Ejecutar la cara en pantalla completa (activo por defecto)")
    parser.add_argument("--window", action="store_true", help="Ejecutar la cara en ventana pequeña (sin pantalla completa)")
    parser.add_argument("--offline", action="store_true", help="Forzar modo 100%% offline (Kokoro TTS am_echo, estricto en inglés, RAG local)")
    parser.add_argument("--invert-eyes", action="store_true", help="Invertir dirección horizontal de la mirada")
    parser.add_argument("--modo", type=str, default="competencia", choices=["competencia", "jueces", "standby", "demo"],
                        help="Modo de operación inicial: competencia (completo autónomo), jueces (espera de activar/desactivar), standby (solo ojos/visión/motores), demo (presentación WRO 2026)")
    args = parser.parse_args()

    usar_fullscreen = not args.window

    robot = OrbitFullRobot(
        puerto_serial=args.puerto,
        indice_camara=args.cam,
        modo_simulado=args.sim,
        mostrar_video=args.gui,
        pantalla_completa=usar_fullscreen,
        forzar_offline=args.offline,
        invertir_ojos=args.invert_eyes,
        usar_alargada=not args.single_cam,
        cam_cabeza=args.cam_cabeza,
        cam_torso=args.cam_torso,
        modo=args.modo
    )
    robot.iniciar()
