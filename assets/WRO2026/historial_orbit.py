"""
=============================================================================
📜 HISTORIAL_ORBIT.PY — Sistema de Registro Persistente de Conversaciones & QRs
=============================================================================
Guarda, gestiona y analiza todas las interacciones y escaneos QR de Orbit.
- Formato JSON persistente y seguro entre hilos (thread-safe).
- Captura métricas de tiempo de respuesta, idioma, tema, fecha y hora exacta.
- Contador y registro de exhibición de Códigos QR para Sponsors B2B (Deleite, etc.).
- Soporte Local-First con Docker Supabase (http://127.0.0.1:54321).
- Sincronización automática con Supabase Cloud (https://ieuxpahhgwfyyqipqfqn.supabase.co).
- Cola de pendientes (cola_sincronizacion.json) para funcionamiento offline
  con auto-sincronización en segundo plano al recuperar conexión a Internet.
=============================================================================
"""

import os
import json
import time
import datetime
import threading
import re
import urllib.request
import urllib.error

_DIR_BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_HISTORIAL = os.path.join(_DIR_BASE, "historial_conversaciones.json")
ARCHIVO_QR = os.path.join(_DIR_BASE, "historial_qr.json")
ARCHIVO_COLA_SYNC = os.path.join(_DIR_BASE, "cola_sincronizacion.json")

_lock = threading.Lock()
_qr_lock = threading.Lock()
_sync_lock = threading.Lock()
_demonio_iniciado = False

# =============================================================================
# MANEJO DE VARIABLES DE ENTORNO (.ENV)
# =============================================================================
def _cargar_env_local():
    rutas = [
        os.path.join(_DIR_BASE, ".env"),
        os.path.join(os.path.dirname(_DIR_BASE), ".env"),
        os.path.join(os.path.dirname(os.path.dirname(_DIR_BASE)), ".env")
    ]
    for ruta in rutas:
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    for linea in f:
                        linea = linea.strip()
                        if linea and not linea.startswith("#") and "=" in linea:
                            k, v = linea.split("=", 1)
                            k = k.strip()
                            v = v.strip().strip('"').strip("'")
                            if k not in os.environ or not os.environ[k]:
                                os.environ[k] = v
            except Exception:
                pass

_cargar_env_local()

# =============================================================================
# PERSISTENCIA LOCAL (JSON THREAD-SAFE)
# =============================================================================
def _cargar_datos():
    if not os.path.exists(ARCHIVO_HISTORIAL):
        return []
    try:
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, list) else []
    except Exception as err:
        print(f"⚠️ [Historial] Error leyendo {ARCHIVO_HISTORIAL}: {err}")
        return []

def _guardar_datos(datos):
    try:
        temp_file = ARCHIVO_HISTORIAL + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(temp_file, ARCHIVO_HISTORIAL)
    except Exception as err:
        print(f"⚠️ [Historial] Error guardando historial: {err}")

def _cargar_qr():
    if not os.path.exists(ARCHIVO_QR):
        return []
    try:
        with open(ARCHIVO_QR, "r", encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, list) else []
    except Exception as err:
        print(f"⚠️ [Historial QR] Error leyendo {ARCHIVO_QR}: {err}")
        return []

def _guardar_qr(datos):
    try:
        temp_file = ARCHIVO_QR + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(temp_file, ARCHIVO_QR)
    except Exception as err:
        print(f"⚠️ [Historial QR] Error guardando: {err}")

def _cargar_cola_sync():
    if not os.path.exists(ARCHIVO_COLA_SYNC):
        return []
    try:
        with open(ARCHIVO_COLA_SYNC, "r", encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, list) else []
    except Exception:
        return []

def _guardar_cola_sync(datos):
    try:
        temp_file = ARCHIVO_COLA_SYNC + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(temp_file, ARCHIVO_COLA_SYNC)
    except Exception:
        pass

def _encolar_para_sync(tabla, payload):
    with _sync_lock:
        cola = _cargar_cola_sync()
        cola.append({
            "tabla": tabla,
            "payload": payload,
            "creado_en": datetime.datetime.now().isoformat(),
            "intentos": 0
        })
        _guardar_cola_sync(cola)
        print(f"📦 [Offline Queue] Guardado para sincronizar luego en Supabase Cloud ({tabla}). Total en cola: {len(cola)}")

# =============================================================================
# SINCRONIZACIÓN SUPABASE (LOCAL DOCKER + NUBE CLOUD + COLA OFFLINE)
# =============================================================================
def _http_post_json(url, payload, headers, timeout=4.0):
    """Realiza un POST HTTP JSON sin dependencias externas obligatorias."""
    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status in [200, 201]
    except urllib.error.HTTPError as e:
        # Algunos endpoints de Supabase con return=minimal devuelven 204 o 201
        if e.code in [200, 201, 204]:
            return True
        return False
    except Exception:
        return False

def _enviar_a_supabase_local(tabla, payload):
    """Envía a la instancia local de Supabase ejecutándose en Docker (soporta puertos 8000 y 54321)."""
    _cargar_env_local()
    jwt_default = "YOUR_SUPABASE_ANON_KEY"
    env_url = os.getenv("SUPABASE_LOCAL_URL", "http://127.0.0.1:8000").strip().rstrip("/")
    local_key = os.getenv("SUPABASE_LOCAL_KEY", jwt_default).strip()

    candidatos = [
        env_url,
        "http://192.168.5.101:8000",
        "http://192.168.5.68:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:54321",
        "http://localhost:54321"
    ]
    # Eliminar duplicados manteniendo orden
    vistos = set()
    urls_unicas = [u for u in candidatos if not (u in vistos or vistos.add(u))]

    keys_a_probar = [local_key, jwt_default]
    for base_url in urls_unicas:
        endpoint = f"{base_url}/rest/v1/{tabla}"
        for k in keys_a_probar:
            headers = {
                "apikey": k,
                "Authorization": f"Bearer {k}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal"
            }
            if _http_post_json(endpoint, payload, headers, timeout=1.0):
                print(f"🐳 [Supabase Local Docker] Sincronizado en {endpoint}")
                return True

    return False

def _enviar_a_supabase_cloud(tabla, payload):
    """Envía a la base de datos principal de Supabase en la nube."""
    _cargar_env_local()
    sb_url = os.getenv("SUPABASE_URL", "https://ieuxpahhgwfyyqipqfqn.supabase.co").strip().rstrip("/")
    sb_key = os.getenv("SUPABASE_SECRET_KEY", os.getenv("SUPABASE_ANON_KEY", "YOUR_SUPABASE_SECRET_KEY")).strip()

    if not sb_url or not sb_key:
        return False

    endpoint = f"{sb_url}/rest/v1/{tabla}"
    headers = {
        "apikey": sb_key,
        "Authorization": f"Bearer {sb_key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal"
    }
    return _http_post_json(endpoint, payload, headers, timeout=4.0)

def _sincronizar_registro_bg(tabla, payload):
    """Sincroniza en background: primero a Supabase Docker Local, luego a Cloud. Si falla Cloud, guarda en cola."""
    def _tarea():
        # 1. Intentar Supabase Local Docker (no bloquea si no está activo)
        try:
            _enviar_a_supabase_local(tabla, payload)
        except Exception:
            pass

        # 2. Intentar Supabase Cloud
        cloud_ok = False
        try:
            cloud_ok = _enviar_a_supabase_cloud(tabla, payload)
        except Exception:
            cloud_ok = False

        if cloud_ok:
            desc = payload.get("pregunta") or payload.get("sponsor_id") or tabla
            print(f"☁️ [Supabase Cloud] Sincronizado en la nube: \"{desc}\" ({tabla})")
            # Aprovechar que hay internet para vaciar elementos viejos en cola
            sincronizar_cola_pendientes()
        else:
            # Falló o no hay internet: encolar para sincronizar en cuanto vuelva la red
            _encolar_para_sync(tabla, payload)

    threading.Thread(target=_tarea, daemon=True).start()

def sincronizar_cola_pendientes():
    """Vacía y sincroniza todos los registros pendientes acumulados mientras el robot estuvo sin internet."""
    with _sync_lock:
        cola = _cargar_cola_sync()
        if not cola:
            return 0

        # Prueba rápida de conexión a Cloud
        _cargar_env_local()
        sb_url = os.getenv("SUPABASE_URL", "https://ieuxpahhgwfyyqipqfqn.supabase.co").strip().rstrip("/")
        sb_key = os.getenv("SUPABASE_SECRET_KEY", "YOUR_SUPABASE_SECRET_KEY").strip()
        ping_url = f"{sb_url}/rest/v1/qr_mostrados?limit=1"
        headers = {"apikey": sb_key, "Authorization": f"Bearer {sb_key}"}

        req = urllib.request.Request(ping_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=3.0) as r:
                if r.status not in [200, 206]:
                    return 0
        except Exception:
            return 0

        # Hay conexión a internet: procesar la cola
        pendientes_restantes = []
        sincronizados = 0

        for item in cola:
            tabla = item.get("tabla")
            payload = item.get("payload")
            intentos = item.get("intentos", 0) + 1

            if _enviar_a_supabase_cloud(tabla, payload):
                sincronizados += 1
            else:
                if intentos < 10:
                    item["intentos"] = intentos
                    pendientes_restantes.append(item)

        _guardar_cola_sync(pendientes_restantes)
        if sincronizados > 0:
            print(f"🚀 [Supabase Auto-Sync] ¡Conexión restaurada! Se subieron exitosamente {sincronizados} registros pendientes a la nube.")
        return sincronizados

def iniciar_demonio_sincronizacion(intervalo_segundos=15):
    """Inicia un demonio de fondo que monitorea la conexión e intenta vaciar la cola offline periódicamente."""
    global _demonio_iniciado
    if _demonio_iniciado:
        return
    _demonio_iniciado = True

    def _loop_demonio():
        while True:
            time.sleep(intervalo_segundos)
            try:
                cola = _cargar_cola_sync()
                if cola:
                    sincronizar_cola_pendientes()
            except Exception:
                pass

    t = threading.Thread(target=_loop_demonio, daemon=True)
    t.start()

# Iniciar demonio en segundo plano automáticamente al importar
iniciar_demonio_sincronizacion(15)

# =============================================================================
# REGISTRO DE EVENTOS QR (DELEITE, CASITA BLANCA, ETC.)
# =============================================================================
def registrar_evento_qr(sponsor_id="deleite", qr_code="ORBIT5", robot_id="orbit_1"):
    """
    Registra cada vez que Orbit despliega un código QR de descuento en su rostro.
    - Guarda en historial_qr.json local.
    - Sincroniza con Supabase Docker Local y Supabase Cloud.
    - Si no hay internet, lo encola en cola_sincronizacion.json para cuando vuelva la red.
    - Retorna el conteo total acumulado de ese patrocinador.
    """
    ahora = datetime.datetime.now()
    fecha_str = ahora.strftime("%Y-%m-%d")
    hora_str = ahora.strftime("%H:%M:%S")
    shown_at_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    entrada = {
        "id": int(time.time() * 1000),
        "timestamp": time.time(),
        "fecha": fecha_str,
        "hora": hora_str,
        "shown_at": shown_at_iso,
        "sponsor_id": sponsor_id.lower().strip(),
        "qr_code": qr_code.strip(),
        "robot_id": robot_id.strip()
    }

    with _qr_lock:
        historial = _cargar_qr()
        historial.append(entrada)
        _guardar_qr(historial)
        total_sponsor = sum(1 for x in historial if x.get("sponsor_id") == entrada["sponsor_id"])

    print(f"\n🎟️ [Métricas QR] Registro guardado localmente: Sponsor={sponsor_id} | Total={total_sponsor} exhibiciones.")

    # Payload para tabla Supabase 'qr_mostrados'
    payload_sb = {
        "robot_id": entrada["robot_id"],
        "sponsor_id": entrada["sponsor_id"],
        "qr_code": entrada["qr_code"],
        "shown_at": entrada["shown_at"]
    }
    _sincronizar_registro_bg("qr_mostrados", payload_sb)

    return total_sponsor

def obtener_estadisticas_qr():
    """
    Retorna el resumen de escaneos/vistas de códigos QR por patrocinador y totales.
    """
    with _qr_lock:
        historial = _cargar_qr()

    total = len(historial)
    por_sponsor = {}
    for item in historial:
        sp = item.get("sponsor_id", "otros")
        por_sponsor[sp] = por_sponsor.get(sp, 0) + 1

    cola = _cargar_cola_sync()
    return {
        "total": total,
        "por_sponsor": por_sponsor,
        "ultimos": historial[-15:] if historial else [],
        "cola_pendientes": len(cola)
    }

def calcular_porcentaje_desde_voltaje(v_val):
    """
    Calcula el porcentaje de batería LiPo 3S con constraints e interpolación real:
    - 12.690 V ==> 99.0%
    - 12.535 V ==> 98.0%
    - 11.650 V ==> 58.0%
    -  9.200 V ==>  0.0%
    - <= 0.50V ==>  0.0% (Robot Apagado)
    """
    if v_val is None:
        return 0.0
    try:
        v = float(v_val)
    except (ValueError, TypeError):
        return 0.0
    if v <= 0.5:
        return 0.0
    if v <= 9.20:
        return 0.0
    if v >= 12.69:
        return 99.0

    calibracion = [
        (12.690, 99.0),
        (12.535, 98.0),
        (11.650, 58.0),
        (9.200,  0.0)
    ]

    for i in range(len(calibracion) - 1):
        v_alto, p_alto = calibracion[i]
        v_bajo, p_bajo = calibracion[i + 1]
        if v_bajo <= v <= v_alto:
            ratio = (v - v_bajo) / (v_alto - v_bajo)
            pct = p_bajo + ratio * (p_alto - p_bajo)
            return round(min(99.0, max(0.0, pct)), 1)

    return 0.0

def obtener_ultima_telemetria():
    """
    Obtiene el último registro de telemetría de la tabla system_control
    desde Supabase Docker Local (192.168.5.68:8000 o 127.0.0.1:8000/54321).
    """
    _cargar_env_local()
    candidatos = [
        os.getenv("SUPABASE_LOCAL_URL", "http://127.0.0.1:8000").strip().rstrip("/"),
        "http://192.168.5.101:8000",
        "http://192.168.5.68:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:54321",
        "http://localhost:54321"
    ]
    vistos = set()
    urls_unicas = [u for u in candidatos if not (u in vistos or vistos.add(u))]
    
    # Llaves a probar (anon y token service_role por defecto de Docker Supabase)
    jwt_default = "YOUR_SUPABASE_ANON_KEY"
    keys_probar = [os.getenv("SUPABASE_LOCAL_KEY", jwt_default).strip(), jwt_default, "anon"]
    vistas_k = set()
    keys_unicas = [k for k in keys_probar if not (k in vistas_k or vistas_k.add(k))]

    for base_url in urls_unicas:
        endpoint = f"{base_url}/rest/v1/system_control?select=*&order=id.desc&limit=1"
        for key in keys_unicas:
            req = urllib.request.Request(endpoint, headers={
                "apikey": key,
                "Authorization": f"Bearer {key}"
            })
            try:
                with urllib.request.urlopen(req, timeout=1.0) as resp:
                    if resp.status in (200, 206):
                        rows = json.loads(resp.read().decode("utf-8"))
                        if rows and isinstance(rows, list) and len(rows) > 0:
                            row = rows[0]
                            if row.get("battery_v1") is not None:
                                row["battery_p1"] = calcular_porcentaje_desde_voltaje(row["battery_v1"])
                            if row.get("battery_v2") is not None:
                                row["battery_p2"] = calcular_porcentaje_desde_voltaje(row["battery_v2"])
                            if row.get("battery_v3") is not None:
                                row["battery_p3"] = calcular_porcentaje_desde_voltaje(row["battery_v3"])
                            return row
            except Exception:
                continue

    # Fallback predeterminado si el robot / base de datos local no responde
    return {
        "battery_v1": 0.0,
        "battery_v2": 0.0,
        "battery_v3": 0.0,
        "battery_p1": 0.0,
        "battery_p2": 0.0,
        "battery_p3": 0.0,
        "robot_state": "ROBOT APAGADO",
        "fan_state": False,
        "latency_ms": 0
    }

# =============================================================================
# REGISTRO DE CONVERSACIONES
# =============================================================================
def registrar_interaccion(pregunta, respuesta, reaccion="", latencia_ms=0, idioma="es", origen="voz", tipo_entrada="pregunta", tema="general"):
    """
    Registra una interacción completa en el historial persistente local y en Supabase.
    """
    ahora = datetime.datetime.now()
    fecha_str = ahora.strftime("%Y-%m-%d")
    hora_str = ahora.strftime("%H:%M:%S")

    entrada = {
        "id": int(time.time() * 1000),
        "timestamp": time.time(),
        "fecha": fecha_str,
        "hora": hora_str,
        "idioma": idioma.lower() if idioma else "es",
        "origen": origen,
        "tipo_entrada": tipo_entrada,
        "tema": tema or "general",
        "pregunta": (pregunta or "").strip(),
        "reaccion": (reaccion or "").strip(),
        "respuesta": (respuesta or "").strip(),
        "latencia_ms": int(latencia_ms or 0)
    }

    with _lock:
        historial = _cargar_datos()
        historial.append(entrada)
        _guardar_datos(historial)

    # Payload para tabla Supabase 'conversaciones'
    payload_sb = {
        "fecha": entrada.get("fecha"),
        "hora": entrada.get("hora"),
        "idioma": entrada.get("idioma"),
        "origen": entrada.get("origen"),
        "tipo_entrada": entrada.get("tipo_entrada"),
        "tema": entrada.get("tema"),
        "pregunta": entrada.get("pregunta"),
        "reaccion": entrada.get("reaccion"),
        "respuesta": entrada.get("respuesta"),
        "latencia_ms": entrada.get("latencia_ms")
    }
    _sincronizar_registro_bg("conversaciones", payload_sb)

    return entrada

def obtener_historial(limite=None, busqueda=None, filtro_fecha=None, filtro_idioma=None):
    """
    Retorna el historial ordenado por fecha descendente (lo más reciente primero).
    Permite filtrar por búsqueda de texto, fecha e idioma.
    """
    with _lock:
        historial = _cargar_datos()

    resultados = list(historial)
    resultados.sort(key=lambda x: x.get("timestamp", 0), reverse=True)

    if filtro_fecha:
        resultados = [x for x in resultados if x.get("fecha") == filtro_fecha]

    if filtro_idioma and filtro_idioma != "todos":
        resultados = [x for x in resultados if x.get("idioma") == filtro_idioma]

    if busqueda:
        b_lower = busqueda.lower()
        resultados = [
            x for x in resultados
            if b_lower in x.get("pregunta", "").lower()
            or b_lower in x.get("respuesta", "").lower()
            or b_lower in x.get("tema", "").lower()
        ]

    if limite and isinstance(limite, int) and limite > 0:
        resultados = resultados[:limite]

    return resultados

def obtener_estadisticas():
    """
    Calcula métricas clave del uso de Orbit para mostrar en el Dashboard Web.
    """
    with _lock:
        historial = _cargar_datos()

    total = len(historial)
    if total == 0:
        return {
            "total_preguntas": 0,
            "latencia_promedio_ms": 0,
            "idiomas": {"es": 0, "en": 0},
            "temas": {},
            "fechas": {},
            "tiempo_total_min": 0
        }

    suma_latencia = sum(x.get("latencia_ms", 0) for x in historial)
    lat_prom = round(suma_latencia / total) if total > 0 else 0

    idiomas = {"es": 0, "en": 0}
    temas = {}
    fechas = {}

    for item in historial:
        # Conteo idiomas
        idi = item.get("idioma", "es")
        idiomas[idi] = idiomas.get(idi, 0) + 1

        # Conteo temas
        t = item.get("tema", "general")
        temas[t] = temas.get(t, 0) + 1

        # Conteo fechas
        f = item.get("fecha", "desconocida")
        fechas[f] = fechas.get(f, 0) + 1

    return {
        "total_preguntas": total,
        "latencia_promedio_ms": lat_prom,
        "idiomas": idiomas,
        "temas": temas,
        "fechas": fechas,
        "tiempo_total_min": round((total * 12) / 60, 1)
    }

def importar_texto_terminal(texto_bruto):
    """
    Analiza texto copiado directamente de la terminal de Orbit.
    Detecta patrones de turnos:
      - Escuchado / Entrada texto
      - Tiempo de primera reacción
      - Orbit respuesta
    Retorna el número de entradas agregadas.
    """
    if not texto_bruto or not isinstance(texto_bruto, str):
        return 0

    lineas = texto_bruto.splitlines()
    entradas_creadas = []
    
    pregunta_actual = None
    idioma_actual = "es"
    latencia_actual = 0
    reaccion_actual = ""
    respuesta_actual = []
    capturando_respuesta = False

    ahora = datetime.datetime.now()
    fecha_base = ahora.strftime("%Y-%m-%d")

    def guardar_turno_pendiente():
        nonlocal pregunta_actual, idioma_actual, latencia_actual, reaccion_actual, respuesta_actual, capturando_respuesta
        if pregunta_actual and respuesta_actual:
            resp_completa = " ".join([l.strip() for l in respuesta_actual if l.strip()])
            resp_completa = re.sub(r'^["\s]+|["\s]+$', '', resp_completa)
            reac_limpia = re.sub(r'^["\s]+|["\s\.]+$', '', reaccion_actual)

            tema = "general"
            p_low = pregunta_actual.lower()
            if "lecheria" in p_low: tema = "lecheria"
            elif "bolivar" in p_low: tema = "simon_bolivar"
            elif "arepa" in p_low or "comida" in p_low: tema = "comida_venezolana"
            elif "mochima" in p_low or "playa" in p_low: tema = "turismo"

            tipo = "pregunta"
            if p_low in ["si", "sí", "yes", "claro"]: tipo = "afirmativo"
            elif p_low in ["no", "nope"]: tipo = "negativo"

            nueva_entrada = {
                "id": int(time.time() * 1000) + len(entradas_creadas),
                "timestamp": time.time() - (len(entradas_creadas) * 30),
                "fecha": fecha_base,
                "hora": ahora.strftime("%H:%M:%S"),
                "idioma": idioma_actual,
                "origen": "voz",
                "tipo_entrada": tipo,
                "tema": tema,
                "pregunta": pregunta_actual,
                "reaccion": reac_limpia,
                "respuesta": resp_completa,
                "latencia_ms": latencia_actual
            }
            entradas_creadas.append(nueva_entrada)

        pregunta_actual = None
        idioma_actual = "es"
        latencia_actual = 0
        reaccion_actual = ""
        respuesta_actual = []
        capturando_respuesta = False

    for linea in lineas:
        l = linea.strip()
        m_esc = re.search(r'(?:Escuchado|Entrada texto):\s*["\']?(.*?)["\']?$', l, re.IGNORECASE)
        if m_esc:
            guardar_turno_pendiente()
            pregunta_actual = m_esc.group(1).strip()
            if "EN" in l or "🇺🇸" in l:
                idioma_actual = "en"
            else:
                idioma_actual = "es"
            continue

        m_lat = re.search(r'\[Tiempo de primera reacción\]:\s*(\d+)\s*ms', l)
        if m_lat:
            latencia_actual = int(m_lat.group(1))
            continue

        m_orb = re.search(r'🤖\s*Orbit:\s*["\']?(.*?)["\']?\s*(?:\.\.\.)?$', l)
        if m_orb:
            reaccion_actual = m_orb.group(1).strip()
            capturando_respuesta = True
            continue

        if capturando_respuesta:
            if l.startswith("---") or "Escuchando micrófono" in l or "Entrada texto" in l:
                guardar_turno_pendiente()
            else:
                limpia = l.strip().strip('"')
                if limpia:
                    respuesta_actual.append(limpia)

    guardar_turno_pendiente()

    if entradas_creadas:
        with _lock:
            historial = _cargar_datos()
            existentes = set((x.get("pregunta", ""), x.get("respuesta", "")[:40]) for x in historial)
            agregados = 0
            for item in entradas_creadas:
                clave = (item.get("pregunta", ""), item.get("respuesta", "")[:40])
                if clave not in existentes:
                    historial.append(item)
                    existentes.add(clave)
                    agregados += 1
            if agregados > 0:
                _guardar_datos(historial)
            return agregados

    return 0
