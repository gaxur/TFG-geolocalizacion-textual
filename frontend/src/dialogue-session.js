import './dialogue.css';
import { apiBaseUrl, fetchJson } from './api.js';
import { icon } from './visuals.js';
import { createResultsMap } from './dialogue-map.js';
import { EXPANDED_GALLERY, EXPANDED_REGION, SPATIAL_GROUP_COLORS } from './map-data.js';

const API = '/dialogue/sessions';
const STORAGE = 'atlas-dialogue-session';
const RETIRO_VIEW = { center: [-3.6847, 40.4148], zoom: 16.75, bearing: 18 };
const spatialNumber = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 });
const terminal = new Set(['completed', 'stopped', 'cancelled']);
const escapeHtml = value => String(value).replace(/[&<>"']/g, char =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const statusMessage = {
  queued: 'En espera de procesamiento',
  text: 'Interpretando la descripción',
  retrieval: 'Buscando ubicaciones compatibles',
  panel: 'Preparando las vistas de la zona',
  question: 'Preparando la siguiente pregunta',
  osm: 'Contrastando la descripción con OpenStreetMap',
  vlm: 'Verificando evidencia fotográfica',
  awaiting_authorization: 'Esperando autorización',
  awaiting_text_review: 'Revisión supervisada del texto',
  awaiting_question_review: 'Revisión supervisada de la pregunta',
  awaiting_answer: 'Esperando tu respuesta',
  cancelling: 'Cancelando la sesión',
  cancelled: 'Sesión cancelada',
  completed: 'Sesión finalizada',
  stopped: 'Sesión detenida',
};
const stopMessage = {
  STOPPED_MEMORY: 'La supervisión de memoria detuvo el procesamiento.',
  BLOCKED_TEXT_BUDGET: 'La descripción acumulada supera la capacidad del recuperador.',
  INVALID_TEXT: 'La interpretación del texto quedó fuera de los criterios de validación.',
  TEXT_CONFLICT: 'Se detectó una contradicción. Se conservan los candidatos de la última búsqueda válida.',
  TEXT_CLARIFICATION_NEEDED: 'La respuesta requiere una aclaración. Si inicias otro refinamiento, indica el elemento al que te refieres.',
  INVALID_QUESTION: 'La pregunta generada no superó la validación.',
  INCOMPLETE_PANEL: 'Faltan vistas para preparar la siguiente pregunta.',
  DIALOGUE_RESOURCES_UNQUALIFIED: 'La generación de preguntas está en pausa. Puedes consultar el ranking conservado.',
  WORKER_INTERRUPTED: 'Se interrumpió el procesamiento. Puedes consultar los datos guardados.',
  AUTHORIZATION_INVALID: 'La autorización no es válida o ha caducado.',
  PREFLIGHT_FAILED: 'El entorno no superó las comprobaciones previas.',
  INTERACTIVE_RESOURCES_BUSY: 'Los recursos están ocupados. Se conserva el progreso de la búsqueda.',
  USER_FINISHED: 'La sesión ha finalizado por tu solicitud.',
  MAX_ROUNDS: 'Se completaron las tres rondas de refinamiento.',
  RELEASE_UNVERIFIED: 'El supervisor debe confirmar el cierre de la etapa.',
};

function sessionId() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('');
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-');
}

function savedSession() {
  try { return JSON.parse(localStorage.getItem(STORAGE)); }
  catch { return null; }
}

function saveSession(value) {
  try {
    if (value) localStorage.setItem(STORAGE, JSON.stringify(value));
    else localStorage.removeItem(STORAGE);
  } catch { /* La sesión activa sigue accesible durante esta visita. */ }
}

export function mountDialogue(element, settings) {
  let session = null;
  let saved = savedSession();
  let stream;
  let map;
  let mapProfile;
  let loadingMap = false;
  let paintedRanking;
  let consensusVisible = true;
  let collapsed = false;
  let panelView = 'conversation';
  let viewport = '2d';
  let basemapStyle = 'vector';
  let connection;
  let recover;
  const query = new URLSearchParams(location.search);
  const requested = query.get('session');
  let openRetiroOnLoad = query.get('vista') === 'retiro';
  if (requested && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(requested)) saved = { id: requested };
  const dates = new Intl.DateTimeFormat('es', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' });
  element.innerHTML = `<div class="dialogue-page">
    <header class="dialogue-heading">
      <div class="dialogue-brand"><span class="dialogue-brand-mark">${icon('compass', 24)}</span>
        <div><h1>Geolocalización textual</h1><span>Madrid · Centro</span></div>
      </div>
      <div id="dialogue-menu"></div>
      <details class="dialogue-settings"><summary title="Configuración" aria-label="Configuración">${icon('info', 20)}</summary>
        <div id="dialogue-settings-content"></div>
      </details>
    </header>
    <div class="dialogue-workspace">
      <section class="dialogue-cartography" aria-label="Cartografía de Madrid">
        <div id="dialogue-map" aria-label="Mapa de Madrid"></div>
        <div class="dialogue-map-tools" aria-label="Controles cartográficos">
          <div class="dialogue-view-switch" role="group" aria-label="Perspectiva">
            <button type="button" data-map-mode="2d" aria-pressed="true">2D</button>
            <button type="button" data-map-mode="3d" aria-pressed="false" disabled>3D</button>
          </div>
          <div class="dialogue-view-switch" id="dialogue-basemap-style" role="group" aria-label="Estilo de mapa" hidden>
            <button type="button" data-basemap-style="vector" aria-pressed="true">Mapa</button>
            <button type="button" data-basemap-style="aerial" aria-pressed="false" title="Ortofoto aérea PNOA 2023">Satélite</button>
          </div>
          <div class="dialogue-tool-group">
            <button type="button" data-dialogue="region" title="Restablecer cámara en Madrid" aria-label="Restablecer cámara en Madrid">${icon('target', 18)}</button>
            <button type="button" data-dialogue="fit" title="Encuadrar candidatos" aria-label="Encuadrar candidatos" hidden>${icon('pin', 18)}</button>
          </div>
          <details id="dialogue-map-layers">
            <summary title="Capas y perspectiva" aria-label="Capas y perspectiva">${icon('layers', 18)}</summary>
            <div><label><input type="checkbox" id="dialogue-buildings" checked> Edificios</label>
            <label id="dialogue-estimates-control" hidden><input type="checkbox" id="dialogue-estimates" checked> Alturas estimadas</label>
            <label><input type="checkbox" id="dialogue-grid"> Cuadrícula</label>
            <label id="dialogue-consensus-control" hidden><input type="checkbox" id="dialogue-consensus" checked> Área prioritaria de búsqueda</label>
            <label id="dialogue-vegetation-control" hidden title="Posiciones OSM. Tamaños simbólicos donde faltan datos."><input type="checkbox" id="dialogue-vegetation" checked> Vegetación 3D</label>
            <label id="dialogue-pitch-control" hidden>Inclinación <input type="range" id="dialogue-pitch" min="0" max="54" value="48"></label></div>
          </details>
          <div class="dialogue-tool-group">
            <button type="button" data-dialogue="retiro" title="Abrir el Retiro en 3D con vegetación" disabled>Retiro</button>
          </div>
        </div>
        <p id="dialogue-map-status" role="status">Cargando cartografía local…</p>
        <div class="dialogue-ortho-credit" hidden><a href="https://pnoa.ign.es/">Obra derivada de PNOA 2023 CC BY 4.0 scne.es</a></div>
        <div class="dialogue-map-legend" hidden><span></span> Centros de celdas candidatas</div>
      </section>
      <aside class="dialogue-sidebar" aria-label="Sesión de geolocalización">
        <div id="dialogue-notices"></div>
        <p id="dialogue-connection" role="status"></p>
        <div id="dialogue-content"></div>
      </aside>
    </div>
  </div>`;
  const workspace = element.querySelector('.dialogue-workspace');
  const cartography = element.querySelector('.dialogue-cartography');
  const canvas = element.querySelector('#dialogue-map');
  const notice = element.querySelector('#dialogue-map-status');
  const retiroButton = element.querySelector('[data-dialogue="retiro"]');
  let disposed = false;
  let pending = false;
  let connected = true;
  let error = '';
  let selectedRound = null;
  let selectedCandidate = '';
  let description = saved?.start?.description || '';
  let mode = saved?.start?.mode || 'normal';
  let modules = saved?.start?.modules || { dialogue: false, osm: false, vlm: false };
  const interactiveAPI = '/dialogue/interactive/sessions';
  const startPath = draft => draft.modules ? interactiveAPI : API;
  let answer = saved?.answer || '';

  function adopt(data) {
    if (disposed || (session && (data.id !== session.id || data.revision < session.revision))) return;
    const answerRound = data.status === 'awaiting_answer' ? data.turns.at(-1)?.round : null;
    if (saved?.answerRound !== answerRound) answer = '';
    if (data.status === 'completed' && session?.status !== 'completed' && data.rankings?.length) panelView = 'results';
    if (data.status === 'awaiting_answer' && session?.status !== 'awaiting_answer') panelView = 'conversation';
    session = data;
    saved = { id: data.id, answer, answerRound };
    saveSession(saved);
    if (terminal.has(data.status)) {
      connected = true;
      stream?.close();
    }
  }

  function disconnected() {
    if (!session || terminal.has(session.status)) return;
    connected = false;
    connection.textContent = 'Volviendo a conectar con la sesión…';
  }

  function networkOffline() {
    stream?.close();
    clearTimeout(recover);
    disconnected();
  }

  function reconnected() {
    if (session && !terminal.has(session.status)) connect();
  }

  function connect() {
    stream?.close();
    clearTimeout(recover);
    if (disposed || !session || terminal.has(session.status)) return;
    const id = session.id;
    const events = new EventSource(`${apiBaseUrl}${API}/${id}/events?after=${session.revision}`);
    stream = events;
    events.onopen = () => {
      if (stream !== events || events.readyState !== EventSource.OPEN) return;
      connected = true;
      connection.textContent = '';
    };
    events.onerror = () => {
      if (stream !== events || disposed || session?.id !== id || terminal.has(session?.status)) return;
      disconnected();
    };
    events.addEventListener('transition', async event => {
      if (stream !== events || disposed || session?.id !== id || Number(event.lastEventId) <= session.revision) return;
      try {
        const data = await fetchJson(`${API}/${id}`, { baseUrl: apiBaseUrl });
        if (disposed || session?.id !== id || data.revision <= session.revision) return;
        adopt(data);
        render();
      } catch {
        if (stream !== events || disposed || session?.id !== id) return;
        connected = false;
        connection.textContent = 'Volviendo a conectar con la sesión…';
        stream.close();
        recover = setTimeout(connect, 1200);
      }
    });
  }

  async function request(path, body) {
    if (pending) return;
    pending = true;
    error = '';
    render();
    try {
      const data = await fetchJson(path, {
        baseUrl: apiBaseUrl, method: body ? 'POST' : 'GET', body,
      });
      adopt(data);
      connect();
    } catch (failure) {
      if (disposed) return;
      if (failure.status === 404 && saved?.start && path !== API && path !== interactiveAPI) {
        const draft = saved.start;
        pending = false;
        return request(startPath(draft), draft);
      }
      error = failure.message;
    } finally {
      pending = false;
      if (!disposed) render();
    }
  }

  function history() {
    if (!session.turns.length && session.mode === 'witness') return '';
    return `<details class="panel dialogue-details"><summary>Historial de la sesión</summary>
      <div><h3>Descripción inicial</h3><p>${escapeHtml(session.description)}</p>
      ${session.turns.filter(turn => turn.answer !== null).map(turn => `<h3>Ronda ${turn.round}</h3>
        <p class="dialogue-history-question">${escapeHtml([turn.question, ...turn.clarifications].join(' '))}</p>
        <p class="dialogue-history-answer">${escapeHtml(turn.answer)}</p>`).join('')}</div>
    </details>`;
  }

  function ranking() {
    return session?.rankings?.find(item => item.round === selectedRound) || session?.final_ranking || session?.rankings?.at(-1);
  }

  function finalSpatialConsensus(current) {
    if (session?.status !== 'completed' || !current?.final || current !== session.final_ranking) return null;
    const summary = current.spatial_consensus;
    return Number.isInteger(summary?.summary?.minimum_candidates) ? summary : null;
  }

  function consensusDetails(current) {
    const groups = finalSpatialConsensus(current)?.features;
    if (!groups?.length) return '';
    return `<section class="dialogue-consensus-summary" aria-label="Áreas prioritarias de búsqueda">
      ${groups.map(({ properties: group }) => `<article style="--group-color:${SPATIAL_GROUP_COLORS[group.group_id - 1] || SPATIAL_GROUP_COLORS[0]}">
        <h3>Área prioritaria de búsqueda ${escapeHtml(group.group_id)}</h3>
        <p>${escapeHtml(group.candidate_count)} de los ${current.results.length} candidatos · Posiciones ${escapeHtml(group.ranks.join(', '))}</p>
        <p>${group.includes_top1 ? 'Incluye el Top-1' : 'Top-1 fuera del área'} · ${spatialNumber.format(group.area_m2)} m² · Dispersión ${spatialNumber.format(group.maximum_intercell_gap_m)} m</p>
      </article>`).join('')}
    </section>`;
  }

  function rankings() {
    const current = ranking();
    if (!current) return '';
    const latest = session.final_ranking || session.rankings.at(-1);
    const previous = session.rankings.find(item => item.round === current.round - (current.final ? 0 : 1));
    const previousRanks = new Map(previous?.results.map(row => [row.candidate_id, row.rank]));
    const currentIds = new Set(current.results.map(row => row.candidate_id));
    const departed = previous?.results.filter(row => !currentIds.has(row.candidate_id)) || [];
    function movement(row) {
      if (!previous) return '';
      const old = previousRanks.get(row.candidate_id);
      if (old == null) return '<small>Nuevo</small>';
      const delta = old - row.rank;
      return delta ? `<small aria-label="${delta > 0 ? 'Sube' : 'Baja'} ${Math.abs(delta)} puestos">${delta > 0 ? '↑' : '↓'} ${Math.abs(delta)}</small>` : '';
    }
    return `<section class="panel dialogue-results" aria-labelledby="dialogue-results-title">
      <div class="dialogue-results-heading">
        <h2 id="dialogue-results-title">${session.status === 'completed' && current === latest ? 'Ranking final' : 'Candidatos'}</h2>
        <div class="dialogue-rounds" role="group" aria-label="Historial de rankings">
          ${session.rankings.map(item => `<button type="button" class="secondary" data-rank-round="${item.round}"
            aria-pressed="${item === current}">E${item.round}</button>`).join('')}
          ${session.final_ranking ? `<button type="button" class="secondary" data-rank-round="final"
            aria-pressed="${current.final === true}">Final</button>` : ''}
        </div>
      </div>
      ${consensusDetails(current)}
      <div class="dialogue-result-grid">
        <ol aria-label="Top 10">${current.results.map(row => `<li><button type="button" class="dialogue-candidate"
          data-candidate-rank="${row.rank}" aria-pressed="${selectedCandidate === row.candidate_id}">
          <span class="candidate-position">${row.rank}</span><span class="candidate-meta"><strong title="${escapeHtml(row.candidate_id)}">${row.lat.toFixed(5)}, ${row.lon.toFixed(5)}</strong></span>
          <span class="candidate-score" title="Similitud coseno">${row.score.toFixed(4)} ${movement(row)}</span>
        </button></li>`).join('')}</ol>
        <div id="dialogue-candidate-inspection"></div>
      </div>
      ${departed.length ? `<p class="muted small">${departed.length} celdas salen del Top-10</p>` : ''}
      <details><summary>Descripción acumulada de E${current.round}</summary><p lang="en">${escapeHtml(current.text)}</p></details>
    </section>`;
  }

  function updateElapsed() {
    const field = element.querySelector('#dialogue-elapsed');
    if (!field) return;
    const seconds = Math.max(0, Math.floor((Date.now() - Date.parse(field.dateTime)) / 1000));
    if (Number.isFinite(seconds)) {
      field.textContent = seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
    }
  }

  function progress() {
    const waiting = session.status === 'awaiting_answer';
    const turn = waiting && session.turns.at(-1);
    const stage = session.pending_stage || session.status;
    const stages = [['text', session.round ? 'Actualizar descripción' : 'Interpretar texto'], ['retrieval', 'Buscar candidatos']];
    if (session.max_rounds > session.round) {
      if (session.mode !== 'witness') stages.push(['panel', 'Seleccionar vistas']);
      stages.push(['question', 'Analizar vistas'], ['awaiting_answer', 'Recibir respuesta']);
    }
    const optional = [['osm', 'Verificar con OSM'], ['vlm', 'Verificar con VLM']]
      .filter(([key]) => session.interactive_modules?.[key]);
    stages.push(...optional);
    const finished = terminal.has(session.status);
    const active = stages.findIndex(([key]) => key === stage);
    const label = session.mode === 'witness' && session.status === 'panel'
      ? statusMessage.question : statusMessage[session.status];
    return `<section class="panel dialogue-progress">
      <div class="dialogue-stage" role="status" aria-live="polite">
        ${['queued', 'text', 'retrieval', 'panel', 'question', 'osm', 'vlm', 'cancelling'].includes(session.status) ? '<span class="dialogue-spinner" aria-hidden="true"></span>' : ''}
        <strong>${label || 'Sesión'}</strong>
        ${turn ? `<span>Ronda ${turn.round} de ${session.max_rounds}</span>` : ''}
      </div>
      ${stopMessage[session.stop_code] ? `<p>${stopMessage[session.stop_code]}</p>` :
        session.status === 'stopped' ? '<p>La etapa se detuvo. La sesión conserva el progreso guardado.</p>' : ''}
      ${!finished && !waiting ? `<ol class="dialogue-steps" aria-label="Etapas de E${session.round}">${stages.map(([key, title], index) =>
        `<li ${key === stage ? 'aria-current="step"' : ''} data-done="${index < active}">${title}</li>`).join('')}</ol>` : ''}
      ${session.status === 'completed' && optional.length ? `<ul class="dialogue-steps" aria-label="Estado del refinamiento">${optional.map(([key, title]) =>
        `<li>${title} · ${session.refinement_states[key] === 'fallback' ? 'Orden de entrada conservado' : 'Completado'}</li>`).join('')}</ul>` : ''}
      ${!finished && !waiting && session.stage_started_at ? `<small class="muted">Desde las ${dates.format(new Date(session.stage_started_at))}
        · <time id="dialogue-elapsed" datetime="${escapeHtml(session.stage_started_at)}"></time></small>` : ''}
    </section>`;
  }

  function conversation() {
    const turn = session.status === 'awaiting_answer' && session.turns.at(-1);
    return `<section class="panel dialogue-panel">
      ${turn ? `<form id="dialogue-answer-form">
        <div class="dialogue-speaker">${icon('chat', 16)} DialogueVPR</div>
        <h2>${escapeHtml(turn.question)}</h2>
        ${turn.clarifications.length ? `<ul class="dialogue-clarifications">${turn.clarifications.map(text => `<li>${escapeHtml(text)}</li>`).join('')}</ul>` : ''}
        <label for="dialogue-answer">Tu respuesta</label>
        <textarea id="dialogue-answer" required maxlength="2400" rows="3" placeholder="Cuenta qué observas…">${escapeHtml(answer)}</textarea>
        <div class="dialogue-actions"><button class="primary" ${pending ? 'disabled' : ''}>Continuar ${icon('arrow', 16)}</button>
        <button type="button" class="secondary" data-dialogue="finish" ${pending ? 'disabled' : ''}>Finalizar aquí</button></div>
      </form>` : ''}
      ${history()}
      ${session.stop_code === 'INTERACTIVE_RESOURCES_BUSY' ||
        (['WORKER_INTERRUPTED', 'RELEASE_UNVERIFIED'].includes(session.stop_code) &&
          ['osm', 'vlm'].includes(session.operations?.at(-1)?.operation.stage)) ?
        `<button class="secondary" data-dialogue="retry-resources" ${pending ? 'disabled' : ''}>Reanudar procesamiento</button>` : ''}
      ${terminal.has(session.status) ? '' :
        `<button class="dialogue-link" data-dialogue="cancel" ${pending || session.status === 'cancelling' ? 'disabled' : ''}>Cancelar sesión</button>`}
    </section>`;
  }

  function startForm() {
    return `<form class="panel dialogue-panel" id="dialogue-start-form">
      <h2>Describe dónde estás</h2>
      <p class="dialogue-intro">Cuenta qué ves en el entorno. El diálogo te ayudará a precisar la búsqueda en el mapa.</p>
      <label for="dialogue-description">Descripción inicial</label>
      <textarea id="dialogue-description" required maxlength="2400" rows="6" placeholder="Veo una plaza con soportales. A mi izquierda sale una calle estrecha…">${escapeHtml(description)}</textarea>
      ${settings.interactive_available ? `<fieldset><legend>Módulos opcionales</legend>
        <label><input type="checkbox" data-interactive-module="dialogue" ${modules.dialogue ? 'checked' : ''}> DialogueVPR</label>
        <label><input type="checkbox" data-interactive-module="osm" ${settings.refinement_available ? '' : 'disabled'} ${modules.osm ? 'checked' : ''}> OSM</label>
        <label><input type="checkbox" data-interactive-module="vlm" ${settings.refinement_available ? '' : 'disabled'} ${modules.vlm ? 'checked' : ''}> VLM</label>
      </fieldset>` : ''}
      <div class="dialogue-actions">
        <div><label for="dialogue-mode">Vista de la sesión</label>
        <select id="dialogue-mode">
          <option value="normal" ${mode === 'normal' ? 'selected' : ''}>Mostrar mapa y candidatos</option>
          <option value="witness" ${mode === 'witness' ? 'selected' : ''}>Ocultar mapa y candidatos</option>
        </select></div>
        <button class="primary" ${pending ? 'disabled' : ''}>Buscar en el mapa ${icon('arrow', 16)}</button>
      </div>
    </form>`;
  }

  function technical() {
    if (session?.mode === 'witness' || mode === 'witness') return '';
    const operations = session?.operations || [];
    return `<details id="dialogue-technical" class="dialogue-details">
      <summary>Detalles técnicos</summary>
      <p>Flexible · Panel B · Hasta tres rondas</p>
      ${operations.map(({ operation, status, released, phases, approval_scope: scope }) => `<div>
        <strong>${escapeHtml(statusMessage[operation.stage])} · E${operation.round}</strong>
        <p>${escapeHtml(status)} · <code>${escapeHtml(operation.operation_id)}</code></p>
        ${released === undefined ? '' : `<p>Recursos ${released ? 'liberados' : 'pendientes de verificación'}</p>`}
        ${phases?.length > 1 ? `<p>Qwen · ${phases.length} fases registradas · ${((phases.at(-1).monotonic_ns - phases[0].monotonic_ns) / 1e9).toFixed(1)} s</p>` : ''}
        ${scope ? `<dl><dt>SHA-256 del plan</dt><dd><code>${escapeHtml(scope.plan_sha256)}</code></dd>
        <dt>SHA-256 de la operación</dt><dd><code>${escapeHtml(scope.operation_sha256)}</code></dd></dl>` : ''}
      </div>`).join('')}
    </details>`;
  }

  function render() {
    const focused = document.activeElement;
    const cursor = focused?.selectionStart;
    const content = element.querySelector('#dialogue-content');
    const openDetails = Array.from(content.querySelectorAll('details'), node => node.open);
    const menu = element.querySelector('#dialogue-menu');
    const profile = (session?.source || settings.source) === 'simulation' ? 'Simulación offline' : settings.available ? 'Modo real' : 'Sin conexión con el servicio';
    menu.innerHTML = `${session ? `<span class="dialogue-header-stage">${escapeHtml(statusMessage[session.status] || 'Sesión en curso')}</span>` : ''}
      <span class="dialogue-offline">${profile}</span>
      ${session?.mode === 'witness' ? '<span class="dialogue-witness">Vista ciega</span>' : ''}
      <button class="dialogue-header-button" type="button" data-dialogue="collapse" aria-controls="dialogue-content" aria-expanded="${!collapsed}"
        title="${collapsed ? 'Mostrar panel' : 'Plegar panel'}">${icon('sidebar', 18)}<span>${collapsed ? 'Mostrar panel' : 'Plegar panel'}</span></button>
      ${session && terminal.has(session.status) ? '<button class="dialogue-header-button dialogue-new" type="button" data-dialogue="new">Nueva sesión</button>' : ''}`;
    const settingsContent = element.querySelector('#dialogue-settings-content');
    const technicalOpen = settingsContent.querySelector('#dialogue-technical')?.open;
    settingsContent.innerHTML = `<strong>Configuración</strong><p>${profile}</p>${technical()}`;
    if (technicalOpen && settingsContent.querySelector('#dialogue-technical')) settingsContent.querySelector('#dialogue-technical').open = true;
    connection = element.querySelector('#dialogue-connection');
    connection.textContent = connected ? '' : 'Volviendo a conectar con la sesión…';
    element.querySelector('#dialogue-notices').innerHTML = error ? `<p role="alert" class="dialogue-error">${escapeHtml(error)}
      ${saved ? '<button class="secondary" data-dialogue="reload">Volver a consultar</button>' : ''}</p>` : '';
    const current = ranking();
    content.innerHTML = session ? `${progress()}
      ${current ? `<nav class="dialogue-views" aria-label="Panel de sesión">
        <button type="button" data-panel-view="conversation" aria-pressed="${panelView === 'conversation'}">${icon('chat', 16)} Conversación</button>
        <button type="button" data-panel-view="results" aria-pressed="${panelView === 'results'}">${icon('pin', 16)} Candidatos <span>${current.results.length}</span></button>
      </nav>` : ''}
      ${current && panelView === 'results' ? rankings() : conversation()}` : settings.available ?
      (pending && saved ? '<p class="dialogue-loading" role="status">Cargando sesión…</p>' : startForm()) :
      '<p class="dialogue-loading" role="status">El servicio de diálogo no está disponible.</p>';
    for (const [index, details] of Array.from(content.querySelectorAll('details')).entries()) {
      if (openDetails[index]) details.open = true;
    }
    workspace.classList.toggle('is-collapsed', collapsed);
    updateElapsed();
    if (!ranking()?.results.some(row => row.candidate_id === selectedCandidate)) selectedCandidate = '';
    inspectCandidate();
    const witness = session?.mode === 'witness' || (pending && saved?.start?.mode === 'witness');
    workspace.classList.toggle('is-witness', witness);
    cartography.hidden = witness;
    element.querySelector('[data-dialogue="collapse"]').hidden = witness;
    if (!witness) {
      if (map) updateMap();
      else if (!loadingMap) void drawMap();
    } else if (witness) {
      map?.destroy();
      map = undefined;
      paintedRanking = undefined;
    }
    const focus = focused?.id && element.querySelector(`#${CSS.escape(focused.id)}`);
    if (focus instanceof HTMLTextAreaElement) {
      focus.focus({ preventScroll: true });
      focus.setSelectionRange(cursor, cursor);
    }
  }

  function chooseCandidate(rank) {
    const current = ranking();
    const candidate = current?.results.find(row => row.rank === rank);
    if (!candidate) return;
    selectedCandidate = candidate.candidate_id;
    for (const button of element.querySelectorAll('[data-candidate-rank]')) {
      button.setAttribute('aria-pressed', String(Number(button.dataset.candidateRank) === rank));
    }
    inspectCandidate();
    map?.update({ selectedKey: `${current.gallery_id}:${selectedCandidate}` });
    map?.flyTo(candidate);
  }

  function inspectCandidate() {
    const current = ranking();
    const candidate = current?.results.find(row => row.candidate_id === selectedCandidate);
    const inspection = element.querySelector('#dialogue-candidate-inspection');
    if (!inspection || !candidate) return;
    const photoRank = candidate.ct2l_rank ?? candidate.rank;
    const photograph = session.evidence?.[current.round]?.includes(photoRank);
    const credit = session.evidence_credits?.[current.round]?.[photoRank];
    const creditUrl = credit?.original;
    const isMapillary = /^https:\/\/www\.mapillary\.com\/app\/\?pKey=\d+$/.test(creditUrl ?? '');
    const attribution = isMapillary
      ? `<p><a href="${creditUrl}" rel="noopener noreferrer" target="_blank">Mapillary</a> · ${escapeHtml(credit.author)} · ${escapeHtml(credit.license)}</p>`
      : '';
    inspection.innerHTML = `<details>
      <summary>Inspeccionar celda ${candidate.rank}</summary>
      <p><code>${escapeHtml(candidate.candidate_id)}</code></p>
      ${Object.hasOwn(candidate, 'osm_score') ? `<p>OSM · ${candidate.osm_score?.toFixed(4) ?? 'Sin evidencia puntuable'}</p>` : ''}
      ${Object.hasOwn(candidate, 'visual_score') ? `<p>VLM · ${candidate.visual_score?.toFixed(4) ?? 'Sin evidencia puntuable'}</p>` : ''}
      <p>Similitud coseno ${candidate.score.toFixed(4)}</p>
      ${photograph ? `<button type="button" class="secondary" data-dialogue="photo" data-evidence-url="${apiBaseUrl}${API}/${session.id}/evidence/${current.round}/${photoRank}">Ver fotografía</button>` : ''}
      ${attribution}
    </details>`;
  }

  function updateMap() {
    const area = session?.search_area || settings.search_area;
    const scope = JSON.stringify(area);
    if (mapProfile !== scope) {
      map.destroy();
      map = undefined;
      paintedRanking = undefined;
      if (!loadingMap) void drawMap();
      return;
    }
    const current = ranking();
    if (!current?.results.some(row => row.candidate_id === selectedCandidate)) selectedCandidate = '';
    const spatialConsensus = finalSpatialConsensus(current);
    const version = current ? JSON.stringify([session.id, current.round, current.gallery_id,
      current.results, spatialConsensus, consensusVisible]) : '';
    if (version === paintedRanking) return;
    paintedRanking = version;
    const results = current?.results.map(row => ({
      ...row, id: row.candidate_id, key: `${current.gallery_id}:${row.candidate_id}`,
    })) || [];
    element.querySelector('[data-dialogue="fit"]').hidden = !results.length || !map.fitCandidates;
    element.querySelector('.dialogue-map-legend').hidden = !results.length;
    const hasConsensus = map.renderer === 'maplibre' && !!spatialConsensus?.features?.length;
    element.querySelector('#dialogue-consensus-control').hidden = !hasConsensus;
    map.update({
      galleryId: current?.gallery_id || (area.region_id === EXPANDED_REGION ? EXPANDED_GALLERY : 'madrid-50m'),
      selectedKey: selectedCandidate ? `${current.gallery_id}:${selectedCandidate}` : '',
      retrievals: current ? [{ galleryId: current.gallery_id, results }] : [],
      spatialConsensus: hasConsensus ? spatialConsensus : null,
      spatialConsensusVisible: consensusVisible,
    });
  }

  async function drawMap() {
    loadingMap = true;
    retiroButton.disabled = true;
    let ready = false;
    try {
      const area = session?.search_area || settings.search_area;
      const scope = JSON.stringify(area);
      const handle = await createResultsMap({
        element: canvas, searchArea: area,
        galleryId: area.region_id === EXPANDED_REGION ? EXPANDED_GALLERY : 'madrid-50m',
        onSelect: key => {
          const current = ranking();
          const candidate = current?.results.find(row => `${current.gallery_id}:${row.candidate_id}` === key);
          if (candidate) chooseCandidate(candidate.rank);
        },
        onViewChange: ({ pitch }) => {
          element.querySelector('#dialogue-pitch').value = Math.round(pitch);
        },
        onStatus: status => {
          canvas.dataset.mapBasemap = status.basemap;
          element.querySelector('#dialogue-vegetation-control').hidden = viewport !== '3d' || !status.vegetationAvailable;
          element.querySelector('#dialogue-basemap-style').hidden = !status.orthophotoAvailable;
          element.querySelector('[data-map-mode="3d"]').disabled = status.renderer !== 'maplibre' || status.basemap !== 'ready';
          retiroButton.disabled = !ready || status.basemap !== 'ready' || !status.vegetationAvailable;
          notice.textContent = status.basemap === 'ready' && !status.missingCellCount ? '' : status.message || '';
        },
      });
      if (disposed || cartography.hidden) handle?.destroy();
      else if (handle) {
        map = handle;
        mapProfile = scope;
        if (basemapStyle === 'aerial') map.setBasemapStyle?.('aerial');
        map.setEstimatedBuildings?.(element.querySelector('#dialogue-estimates').checked);
        map.setBuildings?.(element.querySelector('#dialogue-buildings').checked);
        map.setVegetation?.(element.querySelector('#dialogue-vegetation').checked);
        if (viewport === '3d' && map.status.basemap === 'ready' && map.setMode) map.setMode('3d');
        updateMap();
        void handle.ready?.then(loaded => {
          if (!loaded || disposed || map !== handle || cartography.hidden) return;
          ready = true;
          retiroButton.disabled = map.status.basemap !== 'ready' || !map.status.vegetationAvailable;
          if (openRetiroOnLoad && !retiroButton.disabled) {
            openRetiroOnLoad = false;
            showRetiro();
          }
        });
      }
    } catch {
      notice.textContent = 'El mapa local no se pudo abrir.';
    } finally {
      loadingMap = false;
      if (!map && !disposed && !cartography.hidden && mapProfile
          && mapProfile !== JSON.stringify(session?.search_area || settings.search_area)) {
        mapProfile = undefined;
        void drawMap();
      }
    }
  }

  function selectBasemap(style) {
    basemapStyle = style;
    map.setBasemapStyle(style);
    for (const control of element.querySelectorAll('[data-basemap-style]')) {
      control.setAttribute('aria-pressed', String(control.dataset.basemapStyle === style));
    }
    element.querySelector('.dialogue-ortho-credit').hidden = style !== 'aerial' || map.status.orthophotoTiled;
  }

  function selectViewport(mode, camera) {
    viewport = mode;
    map.setMode(mode, camera);
    for (const control of element.querySelectorAll('[data-map-mode]')) {
      control.setAttribute('aria-pressed', String(control.dataset.mapMode === mode));
    }
    const is3D = mode === '3d';
    element.querySelector('#dialogue-pitch-control').hidden = !is3D;
    element.querySelector('#dialogue-estimates-control').hidden = !is3D;
    element.querySelector('#dialogue-vegetation-control').hidden = !is3D || !map.status.vegetationAvailable;
  }

  function showRetiro() {
    if (retiroButton.disabled) return;
    selectBasemap('vector');
    element.querySelector('#dialogue-vegetation').checked = true;
    map.setVegetation(true);
    selectViewport('3d', map.hasRegion?.('retiro') ? { regionId: 'retiro' } : RETIRO_VIEW);
  }

  function onInput(event) {
    if (event.target.id === 'dialogue-description') description = event.target.value;
    if (event.target.id === 'dialogue-answer') {
      answer = event.target.value;
      if (saved) {
        saved.answer = answer;
        saveSession(saved);
      }
    }
    if (event.target.id === 'dialogue-buildings') map?.setBuildings?.(event.target.checked);
    if (event.target.id === 'dialogue-estimates') {
      map?.setEstimatedBuildings?.(event.target.checked);
    }
    if (event.target.id === 'dialogue-vegetation') map?.setVegetation?.(event.target.checked);
    if (event.target.id === 'dialogue-grid') map?.setGrid?.(event.target.checked);
    if (event.target.id === 'dialogue-consensus') {
      consensusVisible = event.target.checked;
      if (map) updateMap();
    }
    const module = event.target.dataset.interactiveModule;
    if (module && Object.hasOwn(modules, module)) modules = { ...modules, [module]: event.target.checked };
    if (event.target.id === 'dialogue-pitch') map?.setPitch?.(Number(event.target.value));
    if (event.target.id === 'dialogue-mode') mode = event.target.value;
  }

  function onSubmit(event) {
    event.preventDefault();
    if (pending) return;
    if (event.target.id === 'dialogue-start-form' && description.trim()) {
      const existing = saved?.start;
      const options = settings.interactive_available ? { modules } : {};
      const unchanged = existing?.description === description && existing?.mode === mode
        && JSON.stringify(existing.modules) === JSON.stringify(options.modules);
      const body = unchanged ? existing : { id: sessionId(), description, mode, ...options };
      saved = { id: body.id, start: body };
      saveSession(saved);
      void request(startPath(body), body);
    }
    if (event.target.id === 'dialogue-answer-form' && answer.trim()) {
      void request(`${API}/${session.id}/answers`, { round: session.turns.at(-1).round, answer });
    }
  }

  function onClick(event) {
    const button = event.target.closest('button');
    if (!button) return;
    const { dialogue, rankRound, candidateRank, mapMode, basemapStyle: nextStyle, panelView: nextView } = button.dataset;
    if (nextView) {
      panelView = nextView;
      render();
      element.querySelector(`[data-panel-view="${nextView}"]`)?.focus();
    }
    if (rankRound !== undefined) {
      selectedRound = rankRound === 'final' ? null : Number(rankRound);
      if (!ranking()?.results.some(row => row.candidate_id === selectedCandidate)) selectedCandidate = '';
      render();
      element.querySelector(`[data-rank-round="${rankRound}"]`)?.focus();
    }
    if (nextStyle && map?.setBasemapStyle) selectBasemap(nextStyle);
    if (mapMode && map?.setMode) selectViewport(mapMode);
    if (dialogue === 'retiro') showRetiro();
    if (dialogue === 'photo') {
      const picture = document.createElement('img');
      picture.alt = 'Evidencia visual Mapillary de la celda seleccionada';
      picture.src = button.dataset.evidenceUrl;
      picture.addEventListener('error', () => picture.replaceWith(document.createTextNode('La fotografía ya no está disponible.')));
      button.replaceWith(picture);
    }
    if (dialogue === 'region') map?.reset();
    if (dialogue === 'fit') map?.fitCandidates?.();
    if (dialogue === 'collapse') {
      collapsed = !collapsed;
      render();
      element.querySelector('[data-dialogue="collapse"]').focus();
    }
    if (candidateRank) chooseCandidate(Number(candidateRank));
    if (dialogue === 'cancel' || dialogue === 'finish') void request(`${API}/${session.id}/${dialogue}`, {});
    if (dialogue === 'retry-resources') void request(`${API}/${session.id}/retry-resources`, {});
    if (dialogue === 'reload' && saved) void request(`${API}/${saved.id}`);
    if (dialogue === 'new') {
      stream?.close();
      clearTimeout(recover);
      if (requested) {
        const url = new URL(location.href);
        url.searchParams.delete('session');
        window.history.replaceState(null, '', url);
      }
      session = null;
      saved = null;
      error = '';
      description = '';
      answer = '';
      selectedRound = null;
      selectedCandidate = '';
      panelView = 'conversation';
      map?.reset();
      saveSession(null);
      render();
    }
  }

  element.addEventListener('submit', onSubmit);
  element.addEventListener('input', onInput);
  element.addEventListener('change', onInput);
  element.addEventListener('click', onClick);
  const timer = setInterval(updateElapsed, 1000);
  window.addEventListener('offline', networkOffline);
  window.addEventListener('online', reconnected);
  render();
  if (settings.available && saved?.id) void request(`${API}/${saved.id}`);

  return () => {
    disposed = true;
    clearInterval(timer);
    stream?.close();
    clearTimeout(recover);
    map?.destroy();
    window.removeEventListener('offline', networkOffline);
    window.removeEventListener('online', reconnected);
    element.removeEventListener('submit', onSubmit);
    element.removeEventListener('input', onInput);
    element.removeEventListener('change', onInput);
    element.removeEventListener('click', onClick);
  };
}

