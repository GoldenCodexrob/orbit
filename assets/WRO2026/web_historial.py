#!/usr/bin/env python3
"""
=============================================================================
🌐 WEB_HISTORIAL.PY — Dashboard Web en Tiempo Real para Orbit (WRO 2026)
=============================================================================
Servidor web ligero (100% nativo con http.server estándar de Python).
- Muestra el historial completo de conversaciones con fechas, horas y latencias.
- Se actualiza automáticamente en vivo cuando alguien habla con Orbit.
- Filtro por fecha, buscador en tiempo real y estadísticas de uso.
- Importador integrado para pegar texto directo de la terminal.
- Accesible en red local: http://<ip-de-tu-robot>:8080
=============================================================================
"""

import http.server
import json
import urllib.parse
import os
import sys
import socket
import threading
import time

# Asegurar import de historial_orbit desde WEB_DB y mantener rutas hacia ORBITPRV2.0/ y html/
_DIR_WEB = os.path.dirname(os.path.abspath(__file__))
_DIR_ACTUAL = os.path.dirname(_DIR_WEB)  # ORBITPRV2.0/
_DIR_RAIZ = os.path.dirname(_DIR_ACTUAL)  # Raíz del repositorio
_DIR_HTML = os.path.normpath(os.path.join(_DIR_RAIZ, "html"))
_DIR_INTERFAZ = os.path.normpath(os.path.join(_DIR_RAIZ, "ORBIT_International", "Interfaz De Orbit"))
_DIR_DUOLINGO = os.path.normpath(os.path.join(_DIR_INTERFAZ, "aprender", "duolingorbit"))
for _d_web in (_DIR_WEB, _DIR_ACTUAL):
    if _d_web not in sys.path:
        sys.path.insert(0, _d_web)

import historial_orbit

PUERTO_DEFECTO = 8080

HTML_DASHBOARD = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Orbit V4.0 — Historial de Conversaciones & Live Monitor</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #090b10;
      --card-bg: #121622;
      --card-border: #1e2638;
      --accent: #00d2ff;
      --accent-glow: rgba(0, 210, 255, 0.25);
      --accent-orange: #ff7b25;
      --text-main: #f0f4fc;
      --text-muted: #8a96ad;
      --text-dim: #54627d;
      --green: #10b981;
      --green-glow: rgba(16, 185, 129, 0.2);
      --red: #ef4444;
      --yellow: #f59e0b;
      --font-main: 'Plus Jakarta Sans', system-ui, sans-serif;
      --font-code: 'JetBrains Mono', monospace;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--bg);
      color: var(--text-main);
      font-family: var(--font-main);
      line-height: 1.5;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }

    /* Top Bar */
    header {
      background: rgba(18, 22, 34, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--card-border);
      position: sticky;
      top: 0;
      z-index: 100;
      padding: 14px 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 16px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .logo-badge {
      background: linear-gradient(135deg, #00d2ff, #3a7bd5);
      color: #000;
      font-weight: 800;
      font-size: 14px;
      padding: 6px 12px;
      border-radius: 8px;
      letter-spacing: 0.05em;
      box-shadow: 0 0 15px var(--accent-glow);
    }

    .brand-title {
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -0.02em;
    }

    .brand-title span {
      color: var(--accent);
    }

    .live-status {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 600;
      background: rgba(16, 185, 129, 0.1);
      border: 1px solid rgba(16, 185, 129, 0.3);
      padding: 5px 12px;
      border-radius: 20px;
      color: var(--green);
    }

    .pulse-dot {
      width: 8px;
      height: 8px;
      background: var(--green);
      border-radius: 50%;
      box-shadow: 0 0 8px var(--green);
      animation: pulse 1.8s infinite;
    }

    @keyframes pulse {
      0% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(1.2); }
      100% { opacity: 1; transform: scale(1); }
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .btn {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      color: var(--text-main);
      padding: 8px 16px;
      border-radius: 8px;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.2s ease;
    }

    .btn:hover {
      border-color: var(--accent);
      background: #1a2030;
      transform: translateY(-1px);
    }

    .btn-primary {
      background: linear-gradient(135deg, #00d2ff, #0099cc);
      color: #050b14;
      border: none;
      font-weight: 700;
      box-shadow: 0 0 12px var(--accent-glow);
    }

    .btn-primary:hover {
      background: linear-gradient(135deg, #33dcff, #00b4ea);
      box-shadow: 0 0 20px rgba(0, 210, 255, 0.4);
    }

    /* Container */
    .container {
      max-width: 1240px;
      width: 100%;
      margin: 0 auto;
      padding: 24px 20px;
      flex: 1;
    }

    /* Stat Cards Grid */
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 16px;
      margin-bottom: 28px;
    }

    .stat-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 18px 20px;
      position: relative;
      overflow: hidden;
      transition: border-color 0.2s;
    }

    .stat-card:hover {
      border-color: rgba(0, 210, 255, 0.4);
    }

    .stat-card::before {
      content: '';
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 3px;
      background: linear-gradient(90deg, var(--accent), transparent);
    }

    .stat-label {
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
      font-weight: 600;
      margin-bottom: 6px;
    }

    .stat-value {
      font-size: 28px;
      font-weight: 800;
      color: #fff;
      display: flex;
      align-items: baseline;
      gap: 6px;
    }

    .stat-sub {
      font-size: 12px;
      color: var(--text-dim);
      margin-top: 4px;
    }

    /* Control & Filter Bar */
    .controls-panel {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 16px 20px;
      margin-bottom: 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }

    .filters-group {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      flex: 1;
    }

    .search-box {
      position: relative;
      min-width: 260px;
      flex: 1;
    }

    .search-box input {
      width: 100%;
      background: #0d1019;
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 10px 14px 10px 38px;
      color: #fff;
      font-family: inherit;
      font-size: 13px;
      outline: none;
      transition: border-color 0.2s;
    }

    .search-box input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 10px var(--accent-glow);
    }

    .search-box svg {
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      width: 16px;
      height: 16px;
      fill: var(--text-dim);
    }

    .select-filter {
      background: #0d1019;
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 10px 14px;
      color: var(--text-main);
      font-family: inherit;
      font-size: 13px;
      outline: none;
      cursor: pointer;
    }

    .select-filter:focus {
      border-color: var(--accent);
    }

    .auto-refresh-toggle {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      color: var(--text-muted);
      cursor: pointer;
      user-select: none;
    }

    .auto-refresh-toggle input {
      accent-color: var(--accent);
      cursor: pointer;
      width: 16px;
      height: 16px;
    }

    /* Timeline & Conversations Feed */
    .timeline {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .turn-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 20px;
      position: relative;
      transition: all 0.2s ease;
    }

    .turn-card:hover {
      border-color: rgba(0, 210, 255, 0.35);
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }

    .turn-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 14px;
      padding-bottom: 12px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    }

    .meta-tags {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .tag {
      font-size: 11px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .tag-lang-es {
      background: rgba(255, 123, 37, 0.15);
      color: #ff9d5c;
      border: 1px solid rgba(255, 123, 37, 0.3);
    }

    .tag-lang-en {
      background: rgba(0, 210, 255, 0.15);
      color: #4cdbff;
      border: 1px solid rgba(0, 210, 255, 0.3);
    }

    .tag-topic {
      background: #1e2638;
      color: var(--text-muted);
      border: 1px solid var(--card-border);
    }

    .tag-latency {
      font-family: var(--font-code);
      font-size: 11px;
      font-weight: 600;
      color: var(--green);
      background: var(--green-glow);
      border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .tag-latency.warn {
      color: var(--yellow);
      background: rgba(245, 158, 11, 0.15);
      border-color: rgba(245, 158, 11, 0.3);
    }

    .turn-time {
      font-size: 12px;
      color: var(--text-dim);
      font-family: var(--font-code);
    }

    /* Dialogue Bubbles */
    .bubble-user {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      margin-bottom: 12px;
    }

    .avatar-user {
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: #252e42;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 14px;
      flex-shrink: 0;
      border: 1px solid var(--card-border);
    }

    .bubble-user-text {
      font-size: 15px;
      font-weight: 600;
      color: #ffffff;
      padding: 10px 14px;
      background: rgba(255, 255, 255, 0.04);
      border-radius: 0 12px 12px 12px;
      border: 1px solid rgba(255, 255, 255, 0.06);
      max-width: 90%;
    }

    .bubble-orbit {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding-left: 20px;
    }

    .avatar-orbit {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      background: linear-gradient(135deg, #00d2ff, #0077ff);
      color: #000;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      flex-shrink: 0;
      box-shadow: 0 0 10px var(--accent-glow);
    }

    .bubble-orbit-content {
      flex: 1;
      max-width: 92%;
    }

    .reaction-pill {
      display: inline-block;
      font-size: 12px;
      font-style: italic;
      color: var(--accent);
      background: rgba(0, 210, 255, 0.08);
      border: 1px solid rgba(0, 210, 255, 0.2);
      border-radius: 6px;
      padding: 2px 10px;
      margin-bottom: 6px;
    }

    .bubble-orbit-text {
      font-size: 14px;
      color: var(--text-main);
      background: #0c101a;
      padding: 12px 16px;
      border-radius: 0 12px 12px 12px;
      border: 1px solid var(--card-border);
      line-height: 1.6;
    }

    /* Empty state */
    .empty-state {
      text-align: center;
      padding: 60px 20px;
      background: var(--card-bg);
      border: 1px dashed var(--card-border);
      border-radius: 14px;
      color: var(--text-muted);
    }

    .empty-state h3 {
      font-size: 18px;
      color: #fff;
      margin-bottom: 8px;
    }

    /* Modal Importar */
    .modal-overlay {
      position: fixed;
      top: 0; left: 0; right: 0; bottom: 0;
      background: rgba(0, 0, 0, 0.75);
      backdrop-filter: blur(8px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 1000;
      padding: 20px;
    }

    .modal-overlay.active {
      display: flex;
    }

    .modal-card {
      background: #141824;
      border: 1px solid var(--card-border);
      border-radius: 16px;
      max-width: 600px;
      width: 100%;
      padding: 24px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
    }

    .modal-card h2 {
      font-size: 20px;
      margin-bottom: 8px;
    }

    .modal-card p {
      font-size: 13px;
      color: var(--text-muted);
      margin-bottom: 16px;
      line-height: 1.5;
    }

    .modal-textarea {
      width: 100%;
      height: 180px;
      background: #090b10;
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 12px;
      color: var(--text-main);
      font-family: var(--font-code);
      font-size: 12px;
      outline: none;
      resize: vertical;
      margin-bottom: 16px;
    }

    .modal-textarea:focus {
      border-color: var(--accent);
    }

    .modal-actions {
      display: flex;
      justify-content: flex-end;
      gap: 10px;
    }

    /* Toast Notification */
    .toast {
      position: fixed;
      bottom: 24px;
      right: 24px;
      background: #1a2030;
      border: 1px solid var(--card-border);
      color: #fff;
      padding: 12px 20px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 600;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
      transform: translateY(100px);
      opacity: 0;
      transition: all 0.3s ease;
      z-index: 2000;
    }

    .toast.show {
      transform: translateY(0);
      opacity: 1;
    }
  </style>
</head>
<body>

  <header>
    <div class="brand">
      <div class="logo-badge">WRO 2026</div>
      <div class="brand-title">Orbit <span>AI Monitor</span></div>
      <div class="live-status">
        <div class="pulse-dot"></div>
        <span>ACTIVO EN TIEMPO REAL</span>
      </div>
    </div>
    <div class="header-actions">
      <button class="btn" onclick="abrirModalImportar()">📥 Importar Terminal</button>
      <button class="btn btn-primary" onclick="cargarTodo()">🔄 Actualizar</button>
      <button class="btn" onclick="cerrarDashboard()" style="border-color:#ef4444;color:#ef4444;font-weight:700;">❌ Volver a Ojos</button>
    </div>
  </header>

  <div class="container">
    <!-- Metricas Resumen -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Total Preguntas</div>
        <div class="stat-value" id="valTotalPreguntas">--</div>
        <div class="stat-sub">Registradas en el sistema</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Tiempo de Reacción</div>
        <div class="stat-value" id="valLatencia">-- <span style="font-size:14px;color:var(--text-muted)">ms</span></div>
        <div class="stat-sub">Promedio de respuesta inicial</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Distribución de Idiomas</div>
        <div class="stat-value" id="valIdiomas">--</div>
        <div class="stat-sub" id="valIdiomasSub">Español vs Inglés</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Última Actividad</div>
        <div class="stat-value" style="font-size:18px" id="valUltimaHora">--</div>
        <div class="stat-sub" id="valUltimaFecha">Esperando turnos...</div>
      </div>
    </div>

    <!-- Barra de Filtros y Búsqueda -->
    <div class="controls-panel">
      <div class="filters-group">
        <div class="search-box">
          <svg viewBox="0 0 24 24"><path d="M10 2a8 8 0 015.293 13.707l5 5a1 1 0 01-1.414 1.414l-5-5A8 8 0 1110 2zm0 2a6 6 0 100 12 6 6 0 000-12z"/></svg>
          <input type="text" id="inputBusqueda" placeholder="Buscar por pregunta, respuesta o tema..." oninput="filtrarDebounce()">
        </div>
        <select class="select-filter" id="selectIdioma" onchange="cargarHistorial()">
          <option value="todos">🌐 Todos los Idiomas</option>
          <option value="es">🇻🇪 Español</option>
          <option value="en">🇺🇸 Inglés</option>
        </select>
        <select class="select-filter" id="selectFecha" onchange="cargarHistorial()">
          <option value="">📅 Todas las Fechas</option>
        </select>
      </div>
      <label class="auto-refresh-toggle">
        <input type="checkbox" id="checkAutoRefresh" checked onchange="toggleAutoRefresh(this.checked)">
        <span>Auto-actualizar (2s)</span>
      </label>
    </div>

    <!-- Timeline de Conversaciones -->
    <div class="timeline" id="conversacionesContainer">
      <div class="empty-state">
        <h3>Cargando conversaciones...</h3>
        <p>Conectando con la base de datos de Orbit...</p>
      </div>
    </div>
  </div>

  <!-- Modal para Importar Logs -->
  <div class="modal-overlay" id="modalImportar">
    <div class="modal-card">
      <h2>📥 Importar Texto de Terminal</h2>
      <p>Copia y pega aquí cualquier volcado de la terminal donde hayas hablado con Orbit. El parser extraerá automáticamente las preguntas, respuestas y tiempos.</p>
      <textarea class="modal-textarea" id="textoTerminalImportar" placeholder="Pega aquí el texto de la terminal (ej: 👂 [🎙️ 🇻🇪 ES] Escuchado: ... 🤖 Orbit: ...)"></textarea>
      <div class="modal-actions">
        <button class="btn" onclick="cerrarModalImportar()">Cancelar</button>
        <button class="btn btn-primary" onclick="enviarImportacion()">Procesar e Importar</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toastMsg">Notificación</div>

  <script>
    let intervaloAutoRefresh = null;
    let debounceTimer = null;
    let fechasRegistradas = new Set();

    function mostrarToast(msg) {
      const t = document.getElementById('toastMsg');
      t.innerText = msg;
      t.classList.add('show');
      setTimeout(() => t.classList.remove('show'), 3000);
    }

    function abrirModalImportar() {
      document.getElementById('modalImportar').classList.add('active');
    }

    function cerrarModalImportar() {
      document.getElementById('modalImportar').classList.remove('active');
    }

    async function cargarEstadisticas() {
      try {
        const res = await fetch('/api/stats');
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById('valTotalPreguntas').innerText = data.total_preguntas;
        document.getElementById('valLatencia').innerHTML = `${data.latencia_promedio_ms} <span style="font-size:14px;color:var(--text-muted)">ms</span>`;

        const total = data.total_preguntas || 1;
        const es = data.idiomas.es || 0;
        const en = data.idiomas.en || 0;
        const pctEs = Math.round((es / total) * 100);
        const pctEn = Math.round((en / total) * 100);
        document.getElementById('valIdiomas').innerText = `${pctEs}% ES / ${pctEn}% EN`;
        document.getElementById('valIdiomasSub').innerText = `${es} en Español • ${en} en Inglés`;

        if (data.ultima_actividad) {
          document.getElementById('valUltimaHora').innerText = data.ultima_actividad.hora || '--';
          document.getElementById('valUltimaFecha').innerText = data.ultima_actividad.fecha || '--';
        }

        // Actualizar selector de fechas si hay nuevas
        const selectFecha = document.getElementById('selectFecha');
        if (data.fechas) {
          for (const f of Object.keys(data.fechas)) {
            if (!fechasRegistradas.has(f)) {
              fechasRegistradas.add(f);
              const opt = document.createElement('option');
              opt.value = f;
              opt.innerText = `📅 ${f} (${data.fechas[f]})`;
              selectFecha.appendChild(opt);
            }
          }
        }
      } catch (err) {
        console.error('Error cargando estadísticas:', err);
      }
    }

    async function cargarHistorial() {
      try {
        const query = document.getElementById('inputBusqueda').value.trim();
        const idioma = document.getElementById('selectIdioma').value;
        const fecha = document.getElementById('selectFecha').value;

        const params = new URLSearchParams();
        if (query) params.append('q', query);
        if (idioma && idioma !== 'todos') params.append('idioma', idioma);
        if (fecha) params.append('fecha', fecha);

        const res = await fetch(`/api/historial?${params.toString()}`);
        if (!res.ok) return;
        const historial = await res.json();

        renderizarHistorial(historial);
      } catch (err) {
        console.error('Error cargando historial:', err);
      }
    }

    function renderizarHistorial(items) {
      const cont = document.getElementById('conversacionesContainer');
      if (!items || items.length === 0) {
        cont.innerHTML = `
          <div class="empty-state">
            <h3>No se encontraron conversaciones</h3>
            <p>Aún no hay preguntas registradas con los filtros seleccionados. ¡Háblale a Orbit o importa un registro!</p>
          </div>
        `;
        return;
      }

      let html = '';
      for (const item of items) {
        const langClass = item.idioma === 'en' ? 'tag-lang-en' : 'tag-lang-es';
        const langText = item.idioma === 'en' ? '🇺🇸 EN' : '🇻🇪 ES';
        const latencyWarn = (item.latencia_ms > 1500) ? 'warn' : '';

        const reaccionBlock = item.reaccion ? `<div class="reaction-pill">⚡ "${item.reaccion}"</div>` : '';

        html += `
          <div class="turn-card">
            <div class="turn-header">
              <div class="meta-tags">
                <span class="tag ${langClass}">${langText}</span>
                <span class="tag tag-topic">#${item.tema || 'general'}</span>
                <span class="tag tag-latency ${latencyWarn}">⚡ ${item.latencia_ms || 0} ms</span>
              </div>
              <div class="turn-time">📅 ${item.fecha} • 🕒 ${item.hora}</div>
            </div>

            <div class="bubble-user">
              <div class="avatar-user">👤</div>
              <div class="bubble-user-text">"${item.pregunta}"</div>
            </div>

            <div class="bubble-orbit">
              <div class="avatar-orbit">🤖</div>
              <div class="bubble-orbit-content">
                ${reaccionBlock}
                <div class="bubble-orbit-text">${item.respuesta}</div>
              </div>
            </div>
          </div>
        `;
      }
      cont.innerHTML = html;
    }

    function filtrarDebounce() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        cargarHistorial();
      }, 300);
    }

    function toggleAutoRefresh(activar) {
      if (intervaloAutoRefresh) clearInterval(intervaloAutoRefresh);
      if (activar) {
        intervaloAutoRefresh = setInterval(() => {
          cargarEstadisticas();
          cargarHistorial();
        }, 2000);
      }
    }

    async function enviarImportacion() {
      const texto = document.getElementById('textoTerminalImportar').value;
      if (!texto.trim()) {
        mostrarToast('Por favor pega el texto de la terminal.');
        return;
      }

      try {
        const res = await fetch('/api/importar', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ texto: texto })
        });
        const data = await res.json();
        if (data.ok) {
          cerrarModalImportar();
          document.getElementById('textoTerminalImportar').value = '';
          mostrarToast(`✅ ¡Se importaron ${data.agregados} turnos exitosamente!`);
          cargarTodo();
        } else {
          mostrarToast('⚠️ No se detectaron turnos válidos.');
        }
      } catch (err) {
        mostrarToast('Error importando registro.');
      }
    }

    async function cerrarDashboard() {
      try {
        await fetch('/api/dashboard/close');
      } catch (err) {}
      try {
        window.close();
      } catch (err) {}
    }

    function cargarTodo() {
      cargarEstadisticas();
      cargarHistorial();
    }

    // Inicializar al cargar
    window.addEventListener('DOMContentLoaded', () => {
      cargarTodo();
      toggleAutoRefresh(true);
    });
  </script>
</body>
</html>
"""

# =============================================================================
# 🕒 SEGUIMIENTO DE ACTIVIDAD TÁCTIL EN MODO KARI'ÑA (AUTO-CIERRE 20s)
# =============================================================================
_ULTIMO_TOQUE_KARINA = time.time()
_CERRAR_KARINA_SOLICITADO = False
_MODO_KARINA_ACTIVO = False
_LOCK_KARINA = threading.Lock()

def registrar_toque_karina():
    """Registra interacción táctil o evento de usuario en la pantalla de Kari'ña."""
    global _ULTIMO_TOQUE_KARINA, _CERRAR_KARINA_SOLICITADO
    with _LOCK_KARINA:
        _ULTIMO_TOQUE_KARINA = time.time()
        _CERRAR_KARINA_SOLICITADO = False

def solicitar_cierre_karina():
    """Solicita el cierre de la pantalla de Kari'ña tras 20s de inactividad o acción de cierre."""
    global _CERRAR_KARINA_SOLICITADO
    with _LOCK_KARINA:
        _CERRAR_KARINA_SOLICITADO = True

def iniciar_modo_karina():
    """Inicializa el temporizador de inactividad para la pantalla de Kari'ña."""
    global _MODO_KARINA_ACTIVO, _ULTIMO_TOQUE_KARINA, _CERRAR_KARINA_SOLICITADO
    with _LOCK_KARINA:
        _MODO_KARINA_ACTIVO = True
        _ULTIMO_TOQUE_KARINA = time.time()
        _CERRAR_KARINA_SOLICITADO = False

def detener_modo_karina():
    """Detiene el modo Kari'ña."""
    global _MODO_KARINA_ACTIVO, _CERRAR_KARINA_SOLICITADO
    with _LOCK_KARINA:
        _MODO_KARINA_ACTIVO = False
        _CERRAR_KARINA_SOLICITADO = False

def obtener_inactividad_karina():
    """Retorna los segundos transcurridos desde el último toque en la pantalla de Kari'ña."""
    global _ULTIMO_TOQUE_KARINA
    with _LOCK_KARINA:
        return max(0.0, time.time() - _ULTIMO_TOQUE_KARINA)

def es_cierre_karina_solicitado():
    """Verifica si el frontend o el watchdog solicitó el cierre de la pantalla."""
    global _CERRAR_KARINA_SOLICITADO
    with _LOCK_KARINA:
        return _CERRAR_KARINA_SOLICITADO

# =============================================================================
# 🕒 SEGUIMIENTO DE ACTIVIDAD Y CIERRE DEL CENTRO DE COMANDO / 3D SHOWROOM
# =============================================================================
_CERRAR_DASHBOARD_SOLICITADO = False
_LOCK_DASHBOARD = threading.Lock()

def solicitar_cierre_dashboard():
    """Solicita el cierre del Centro de Comando / Showroom 3D."""
    global _CERRAR_DASHBOARD_SOLICITADO
    with _LOCK_DASHBOARD:
        _CERRAR_DASHBOARD_SOLICITADO = True

def es_cierre_dashboard_solicitado():
    """Verifica si el usuario solicitó cerrar el Centro de Comando."""
    global _CERRAR_DASHBOARD_SOLICITADO
    with _LOCK_DASHBOARD:
        return _CERRAR_DASHBOARD_SOLICITADO

def iniciar_modo_dashboard():
    """Inicializa el estado del Centro de Comando / Showroom 3D."""
    global _CERRAR_DASHBOARD_SOLICITADO
    with _LOCK_DASHBOARD:
        _CERRAR_DASHBOARD_SOLICITADO = False

# =============================================================================
# 🕒 SEGUIMIENTO DE ACTIVIDAD TÁCTIL EN MODO AEROPUERTO / VUELOS (AUTO-CIERRE 20s)
# =============================================================================
_ULTIMO_TOQUE_VUELOS = time.time()
_CERRAR_VUELOS_SOLICITADO = False
_MODO_VUELOS_ACTIVO = False
_LOCK_VUELOS = threading.Lock()

def registrar_toque_vuelos():
    """Registra interacción táctil en la pantalla de vuelos del aeropuerto."""
    global _ULTIMO_TOQUE_VUELOS, _CERRAR_VUELOS_SOLICITADO
    with _LOCK_VUELOS:
        _ULTIMO_TOQUE_VUELOS = time.time()
        _CERRAR_VUELOS_SOLICITADO = False

def solicitar_cierre_vuelos():
    """Solicita el cierre de la pantalla de vuelos tras inactividad o botón volver."""
    global _CERRAR_VUELOS_SOLICITADO
    with _LOCK_VUELOS:
        _CERRAR_VUELOS_SOLICITADO = True

def iniciar_modo_vuelos():
    """Inicializa el temporizador de inactividad para la pantalla de vuelos."""
    global _MODO_VUELOS_ACTIVO, _ULTIMO_TOQUE_VUELOS, _CERRAR_VUELOS_SOLICITADO
    with _LOCK_VUELOS:
        _MODO_VUELOS_ACTIVO = True
        _ULTIMO_TOQUE_VUELOS = time.time()
        _CERRAR_VUELOS_SOLICITADO = False

def detener_modo_vuelos():
    """Detiene el modo vuelos."""
    global _MODO_VUELOS_ACTIVO, _CERRAR_VUELOS_SOLICITADO
    with _LOCK_VUELOS:
        _MODO_VUELOS_ACTIVO = False
        _CERRAR_VUELOS_SOLICITADO = False

def obtener_inactividad_vuelos():
    """Retorna los segundos transcurridos desde el último toque en la pantalla de vuelos."""
    global _ULTIMO_TOQUE_VUELOS
    with _LOCK_VUELOS:
        return max(0.0, time.time() - _ULTIMO_TOQUE_VUELOS)

def es_cierre_vuelos_solicitado():
    """Verifica si el frontend de vuelos solicitó el cierre de la pantalla."""
    global _CERRAR_VUELOS_SOLICITADO
    with _LOCK_VUELOS:
        return _CERRAR_VUELOS_SOLICITADO

class OrbitHTTPRequestHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Silenciar logs ruidosos de polling en la terminal
        return

    def _set_headers(self, status=200, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path in ("/", "/index.html", "/dashboard", "/dashboard.html", "/fleet", "/fleet_command", "/fleet_command.html", "/command_center"):
            candidatos_fc = [
                os.path.join(_DIR_HTML, "fleet_command.html"),
                os.path.join(_DIR_HTML, "dashboard.html"),
                os.path.join(_DIR_ACTUAL, "fleet_command.html"),
                os.path.join(_DIR_ACTUAL, "dashboard.html"),
                os.path.join(_DIR_ACTUAL, "BRUEBA", "index.html"),
                os.path.join(_DIR_RAIZ, "fleet_command.html"),
                os.path.join(_DIR_RAIZ, "dashboard.html")
            ]
            for cand in candidatos_fc:
                if os.path.isfile(cand):
                    with open(cand, "rb") as f:
                        contenido = f.read()
                    self._set_headers(200, "text/html; charset=utf-8")
                    self.wfile.write(contenido)
                    return
            self._set_headers(200, "text/html; charset=utf-8")
            self.wfile.write(HTML_DASHBOARD.encode("utf-8"))
            return

        if path in ("/historial_conversaciones", "/conversaciones"):
            self._set_headers(200, "text/html; charset=utf-8")
            self.wfile.write(HTML_DASHBOARD.encode("utf-8"))
            return

        if path in ("/api/dashboard/close", "/api/command_center/close", "/api/showroom/close"):
            solicitar_cierre_dashboard()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path in ("/api/dashboard/status", "/api/command_center/status"):
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({
                "ok": True,
                "cerrar_solicitado": es_cierre_dashboard_solicitado()
            }).encode("utf-8"))
            return

        if path in ("/api/karina/touch", "/api/karina_touch", "/api/karina/heartbeat"):
            registrar_toque_karina()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "inactividad": 0.0}).encode("utf-8"))
            return

        if path in ("/api/karina/close", "/api/karina_close", "/api/karina/cerrar"):
            solicitar_cierre_karina()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path in ("/api/vuelos/touch", "/api/vuelos_touch", "/api/vuelos/heartbeat"):
            registrar_toque_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "inactividad": 0.0}).encode("utf-8"))
            return

        if path in ("/api/vuelos/close", "/api/vuelos_close", "/api/vuelos/cerrar"):
            solicitar_cierre_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path in ("/api/karina/status", "/api/karina_status"):
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({
                "ok": True,
                "inactividad": obtener_inactividad_karina(),
                "cerrar_solicitado": es_cierre_karina_solicitado()
            }).encode("utf-8"))
            return

        if path in ("/api/vuelos/touch", "/api/vuelos_touch", "/api/vuelos/heartbeat"):
            registrar_toque_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "inactividad": 0.0}).encode("utf-8"))
            return

        if path in ("/api/vuelos/close", "/api/vuelos_close", "/api/vuelos/cerrar"):
            solicitar_cierre_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path in ("/api/vuelos/status", "/api/vuelos_status"):
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({
                "ok": True,
                "inactividad": obtener_inactividad_vuelos(),
                "cerrar_solicitado": es_cierre_vuelos_solicitado()
            }).encode("utf-8"))
            return

        if path == "/api/stats":
            stats = historial_orbit.obtener_estadisticas()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(stats, ensure_ascii=False).encode("utf-8"))
            return

        if path == "/api/qr":
            stats_qr = historial_orbit.obtener_estadisticas_qr()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(stats_qr, ensure_ascii=False).encode("utf-8"))
            return

        if path in ("/api/telemetria", "/api/system_control"):
            telemetria = historial_orbit.obtener_ultima_telemetria()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(telemetria, ensure_ascii=False).encode("utf-8"))
            return

        if path == "/api/sync":
            sincronizados = historial_orbit.sincronizar_cola_pendientes()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "sincronizados": sincronizados}).encode("utf-8"))
            return

        if path == "/api/historial":
            q = query.get("q", [None])[0]
            fecha = query.get("fecha", [None])[0]
            idioma = query.get("idioma", [None])[0]
            limite = query.get("limit", [200])[0]
            try:
                limite = int(limite)
            except Exception:
                limite = 200

            items = historial_orbit.obtener_historial(
                limite=limite,
                busqueda=q,
                filtro_fecha=fecha,
                filtro_idioma=idioma
            )
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(items, ensure_ascii=False).encode("utf-8"))
            return

        # Servir archivos estáticos locales si existen (ORBITPRV2.0/, html/, Interfaz De Orbit/, duolingorbit/, raíz)
        rel_path = path.lstrip("/")
        archivo_estatico = ""
        for base_dir in (_DIR_ACTUAL, _DIR_HTML, _DIR_INTERFAZ, _DIR_DUOLINGO, _DIR_RAIZ):
            if os.path.isdir(base_dir):
                cand_static = os.path.join(base_dir, rel_path)
                if os.path.isfile(cand_static):
                    archivo_estatico = cand_static
                    break

        if os.path.isfile(archivo_estatico):
            mime = "application/octet-stream"
            if path.endswith(".html"): mime = "text/html; charset=utf-8"
            elif path.endswith(".png"): mime = "image/png"
            elif path.endswith(".jpg") or path.endswith(".jpeg"): mime = "image/jpeg"
            elif path.endswith(".webp"): mime = "image/webp"
            elif path.endswith(".svg"): mime = "image/svg+xml"
            elif path.endswith(".css"): mime = "text/css; charset=utf-8"
            elif path.endswith(".js"): mime = "application/javascript; charset=utf-8"
            elif path.endswith(".json"): mime = "application/json; charset=utf-8"
            elif path.endswith(".gltf"): mime = "model/gltf+json"
            elif path.endswith(".glb"): mime = "model/gltf-binary"
            elif path.endswith(".bin"): mime = "application/octet-stream"
            elif path.endswith(".mp3"): mime = "audio/mpeg"
            elif path.endswith(".wav"): mime = "audio/wav"
            elif path.endswith(".woff2"): mime = "font/woff2"
            elif path.endswith(".woff"): mime = "font/woff"
            elif path.endswith(".ttf"): mime = "font/ttf"
            try:
                with open(archivo_estatico, "rb") as f:
                    data = f.read()
                self._set_headers(200, mime)
                self.wfile.write(data)
                return
            except Exception:
                pass

        self._set_headers(404, "text/plain")
        self.wfile.write(b"404 Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length)

        if path in ("/api/karina/touch", "/api/karina_touch", "/api/karina/heartbeat"):
            registrar_toque_karina()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "inactividad": 0.0}).encode("utf-8"))
            return

        if path in ("/api/karina/close", "/api/karina_close", "/api/karina/cerrar"):
            solicitar_cierre_karina()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path in ("/api/vuelos/touch", "/api/vuelos_touch", "/api/vuelos/heartbeat"):
            registrar_toque_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "inactividad": 0.0}).encode("utf-8"))
            return

        if path in ("/api/vuelos/close", "/api/vuelos_close", "/api/vuelos/cerrar"):
            solicitar_cierre_vuelos()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps({"ok": True, "cerrar": True}).encode("utf-8"))
            return

        if path == "/api/importar":
            try:
                payload = json.loads(post_data.decode("utf-8"))
                texto = payload.get("texto", "")
                agregados = historial_orbit.importar_texto_terminal(texto)
                self._set_headers(200, "application/json")
                self.wfile.write(json.dumps({"ok": True, "agregados": agregados}).encode("utf-8"))
            except Exception as err:
                self._set_headers(400, "application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(err)}).encode("utf-8"))
            return

        if path == "/api/agregar":
            try:
                item = json.loads(post_data.decode("utf-8"))
                res = historial_orbit.registrar_interaccion(
                    pregunta=item.get("pregunta", ""),
                    respuesta=item.get("respuesta", ""),
                    reaccion=item.get("reaccion", ""),
                    latencia_ms=item.get("latencia_ms", 0),
                    idioma=item.get("idioma", "es"),
                    origen=item.get("origen", "manual"),
                    tipo_entrada=item.get("tipo_entrada", "pregunta"),
                    tema=item.get("tema", "general")
                )
                self._set_headers(200, "application/json")
                self.wfile.write(json.dumps({"ok": True, "entrada": res}).encode("utf-8"))
            except Exception as err:
                self._set_headers(400, "application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(err)}).encode("utf-8"))
            return

        if path in ("/api/qr", "/api/qr/registrar"):
            try:
                payload = json.loads(post_data.decode("utf-8")) if post_data else {}
                sponsor_id = payload.get("sponsor_id", "deleite")
                qr_code = payload.get("qr_code", "ORBIT5")
                robot_id = payload.get("robot_id", "orbit_1")
                total = historial_orbit.registrar_evento_qr(sponsor_id, qr_code, robot_id)
                self._set_headers(200, "application/json")
                self.wfile.write(json.dumps({
                    "ok": True,
                    "sponsor_id": sponsor_id,
                    "qr_code": qr_code,
                    "robot_id": robot_id,
                    "total": total
                }).encode("utf-8"))
            except Exception as err:
                self._set_headers(400, "application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(err)}).encode("utf-8"))
            return

        self._set_headers(404, "text/plain")
        self.wfile.write(b"404 Not Found")

def obtener_ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def esta_puerto_en_uso(puerto):
    """Verifica si el puerto especificado ya tiene un servidor escuchando."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            return s.connect_ex(('127.0.0.1', puerto)) == 0
    except Exception:
        return False

_servidor_http_instancia = None

def iniciar_servidor_segundo_plano(puerto=PUERTO_DEFECTO):
    """
    Inicia el servidor HTTP de forma no bloqueante en un hilo Daemon.
    Si ya está corriendo en ese puerto, lo reutiliza de inmediato.
    """
    global _servidor_http_instancia
    if esta_puerto_en_uso(puerto):
        print(f"🌐 [Dashboard Web] Servidor web ya activo en puerto {puerto}")
        return True

    try:
        server_address = ("0.0.0.0", puerto)
        _servidor_http_instancia = http.server.ThreadingHTTPServer(server_address, OrbitHTTPRequestHandler)
        t = threading.Thread(target=_servidor_http_instancia.serve_forever, daemon=True)
        t.start()
        ip_local = obtener_ip_local()
        print("=" * 68)
        print("🌐 [Dashboard Web] Servidor local iniciado en segundo plano")
        print(f"👉 Local:      http://localhost:{puerto}")
        print(f"👉 Red Local:  http://{ip_local}:{puerto}")
        print("=" * 68)
        return True
    except Exception as e:
        print(f"⚠️ [Dashboard Web] No se pudo iniciar en puerto {puerto}: {e}")
        return False

def iniciar_servidor(puerto=PUERTO_DEFECTO, auto_abrir=False):
    ip_local = obtener_ip_local()
    server_address = ("0.0.0.0", puerto)
    httpd = http.server.ThreadingHTTPServer(server_address, OrbitHTTPRequestHandler)
    print("=" * 68)
    print("🌐 DASHBOARD WEB DE HISTORIAL DE ORBIT INICIADO")
    print("=" * 68)
    print(f"👉 Local:      http://localhost:{puerto}")
    print(f"👉 Red Local:  http://{ip_local}:{puerto}")
    print("=" * 68)
    print("Presiona Ctrl + C para detener el servidor web.\n")

    if auto_abrir:
        def _lanzar():
            import time, subprocess, webbrowser
            time.sleep(0.8)
            url = f"http://localhost:{puerto}"
            flags = ["--password-store=basic", "--use-mock-keychain", "--no-first-run", "--disable-infobars", "--force-device-scale-factor=1.20"]
            comandos = [
                ["chromium-browser"] + flags + [f"--app={url}", "--start-maximized"],
                ["chromium"] + flags + [f"--app={url}", "--start-maximized"],
                ["google-chrome"] + flags + [f"--app={url}", "--start-maximized"],
                ["chromium-browser"] + flags + [url],
                ["chromium"] + flags + [url],
                ["xdg-open", url]
            ]
            for cmd in comandos:
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    print(f"🚀 [Chromium] Lanzado: {' '.join(cmd[:2])}")
                    return
                except (FileNotFoundError, PermissionError):
                    continue
                except Exception:
                    pass
            try:
                webbrowser.open(url)
            except Exception:
                pass

        import threading
        threading.Thread(target=_lanzar, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Servidor web detenido.")
        httpd.server_close()

if __name__ == "__main__":
    puerto = PUERTO_DEFECTO
    auto_abrir = False
    for arg in sys.argv[1:]:
        if arg in ["--abrir", "-a", "--browser"]:
            auto_abrir = True
        elif arg.isdigit():
            puerto = int(arg)
    iniciar_servidor(puerto, auto_abrir=auto_abrir)
