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
  awaiting_execution_window: 'Esperando una ventana de ejecución',
  awaiting_text_review: 'Revisión supervisada del texto',
  awaiting_question_review: 'Revisión de la pregunta',
  awaiting_answer: 'Esperando tu respuesta',
  cancelling: 'Cancelando la sesión',
  cancelled: 'Sesión cancelada',
  completed: 'Sesión finalizada',
  stopped: 'Sesión detenida',
};
const stopMessage = {
  GB10_UNSAFE: 'Los recursos del equipo no ofrecían condiciones seguras para generar la pregunta. Se conserva la última búsqueda. Puedes volver a usar la descripción.',
  STOPPED_MEMORY: 'Se detuvo el procesamiento para proteger la memoria del equipo. Tu descripción se conserva.',
  TIMED_OUT: 'La etapa superó el tiempo disponible. Tu descripción se conserva.',
  FAILED: 'La etapa no pudo terminar. Tu descripción se conserva.',
  BLOCKED_TEXT_BUDGET: 'La descripción acumulada supera la capacidad del recuperador.',
  INVALID_TEXT: 'La interpretación del texto quedó fuera de los criterios de validación.',
  TEXT_UNVERIFIED: 'La interpretación del texto requiere revisión supervisada. La sesión conserva el progreso guardado.',
  TEXT_CONFLICT: 'Se detectó una contradicción. Se conservan los candidatos de la última búsqueda válida.',
  TEXT_CLARIFICATION_NEEDED: 'La respuesta requiere una aclaración. Si inicias otro refinamiento, indica el elemento al que te refieres.',
  NO_ELIGIBLE_QUESTION: 'No se encontró otra pregunta verificable. Puedes consultar los últimos candidatos o añadir detalles en una nueva consulta.',
  INVALID_QUESTION: 'La pregunta generada no superó la validación.',
  INCOMPLETE_PANEL: 'Faltan vistas para preparar la siguiente pregunta.',
  DIALOGUE_NOT_STARTED_INSUFFICIENT_PANEL: 'Faltan vistas para iniciar el diálogo. Se conserva el Top-10 de la búsqueda inicial.',
  DIALOGUE_TECHNICAL_RECOVERY_EXHAUSTED: 'Se agotaron los intentos para esta pregunta. Se conserva el Top-10 de la última búsqueda válida.',
  DIALOGUE_RESOURCES_UNQUALIFIED: 'La generación de preguntas está en pausa. Puedes consultar el ranking conservado.',
  WORKER_INTERRUPTED: 'Se interrumpió el procesamiento. Puedes consultar los datos guardados.',
  AUTHORIZATION_INVALID: 'La autorización no es válida o ha caducado.',
  PREFLIGHT_FAILED: 'El entorno no superó las comprobaciones previas.',
  INTERACTIVE_RESOURCES_BUSY: 'Los recursos están ocupados. Se conserva el progreso de la búsqueda.',
  USER_CANCELLED: 'Has cancelado la consulta. Puedes volver a usar la descripción o empezar una nueva.',
  USER_FINISHED: 'La sesión ha finalizado por tu solicitud.',
  MAX_ROUNDS: 'Se completaron las tres rondas de refinamiento.',
  RELEASE_UNVERIFIED: 'El supervisor debe confirmar el cierre de la etapa.',
};
const refinementMessage = {
  completed: 'Refinamiento aplicado',
  pending: 'Sin ejecutar en esta sesión',
  queued: 'Sin ejecutar en esta sesión',
  fallback: 'Orden de entrada conservado por falta de evidencia suficiente',
  coverage_missing: 'Cobertura fotográfica insuficiente para verificar el ranking',
  STOPPED_MEMORY: 'Detenido por la supervisión de memoria',
  PREFLIGHT_FAILED: 'Bloqueado en la comprobación previa',
  interrupted: 'Interrumpido',
  technical_failure: 'Fallo técnico durante la verificación',
};

function variantLabel(modules) {
  const index = 1 + Number(Boolean(modules.osm)) + 2 * Number(Boolean(modules.vlm))
    + 4 * Number(Boolean(modules.dialogue));
  return `V${String(index).padStart(2, '0')}`;
}

function canResumeProcessing(data, personal) {
  if (personal || data.archived) return false;
  return data.visual_close_recovery_available || data.stop_code === 'INTERACTIVE_RESOURCES_BUSY' ||
    (['WORKER_INTERRUPTED', 'RELEASE_UNVERIFIED'].includes(data.stop_code) &&
      ['osm', 'vlm'].includes(data.operations?.at(-1)?.operation.stage));
}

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
  let lastContact = Date.now();
  let checking = false;
  const query = new URLSearchParams(location.search);
  const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
  const requested = query.get('session');
  let authorizedStart = !requested && uuid.test(query.get('start')) ? query.get('start') : null;
  if (authorizedStart && saved?.id !== authorizedStart) saved = null;
  let personalStart;
  const formPreset = document.getElementById('dialogue-personal-start');
  if (authorizedStart && formPreset && settings.source === 'supervised' && settings.interactive_available) {
    try {
      const preset = JSON.parse(formPreset.textContent);
      if (preset.id === authorizedStart && preset.mode === 'normal' && typeof preset.description === 'string'
        && preset.description.length <= 2400 && ['dialogue', 'osm', 'vlm'].every(key => typeof preset.modules?.[key] === 'boolean')) {
        personalStart = preset;
      }
    } catch { /* El formulario también admite escritura manual. */ }
  }
  let openRetiroOnLoad = query.get('vista') === 'retiro';
  if (requested && requested !== saved?.id && uuid.test(requested)) {
    saved = { id: requested };
  }
  const dates = new Intl.DateTimeFormat('es', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' });
  element.innerHTML = `<div class="dialogue-page">
    <header class="dialogue-heading">
      <div class="dialogue-brand"><span class="dialogue-brand-mark">${icon('compass', 24)}</span>
        <div><h1>Geolocalización textual</h1><span>${settings.search_area?.region_id === EXPANDED_REGION ? 'Madrid · Centro y Retiro' : 'Madrid · Centro'}</span></div>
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
            <button type="button" data-dialogue="retiro" title="Centrar el parque del Retiro completo" disabled>Retiro</button>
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
  let stabilityTimer;
  let stabilityRequest;
  let connected = true;
  let error = saved?.clarification || '';
  let selectedRound = null;
  let selectedCandidate = '';
  let description = saved?.start?.description || personalStart?.description || '';
  let mode = saved?.start?.mode || 'normal';
  let modules = saved?.start?.modules || personalStart?.modules || { dialogue: false, osm: false, vlm: false };
  if (settings.personal_v08) {
    mode = 'normal';
    if (!settings.personal_variants) modules = { dialogue: true, osm: true, vlm: true };
  }
  const dialogueAvailable = settings.dialogue_available === true;
  if (!dialogueAvailable) modules = { ...modules, dialogue: false };
  if (!settings.refinement_available) modules = { ...modules, osm: false, vlm: false };
  const interactiveAPI = '/dialogue/interactive/sessions';
  const startPath = draft => draft.modules ? interactiveAPI : API;
  let answer = saved?.answer || '';

  function adopt(data) {
    lastContact = Date.now();
    if (disposed || (session && (data.id !== session.id || data.revision < session.revision))) return;
    const answerRound = data.status === 'awaiting_answer' ? data.turns.at(-1)?.round : null;
    const sameAnswer = answerRound != null && saved?.id === data.id && saved.answerRound === answerRound;
    const answerHint = sameAnswer ? saved.answerHint : '';
    if (!sameAnswer) answer = '';
    if (error === saved?.answerHint || answerHint) error = answerHint || '';
    const resultsReady = data.status === 'completed' || (data.status === 'stopped' && !canResumeProcessing(data, settings.personal_v08));
    if (resultsReady && session?.status !== data.status && data.rankings?.length) panelView = 'results';
    if (data.status === 'awaiting_answer' && session?.status !== 'awaiting_answer') panelView = 'conversation';
    session = data;
    if (settings.personal_v08 && uuid.test(data.id)) {
      const url = new URL(location.href);
      if (url.searchParams.get('session') !== data.id) {
        url.searchParams.delete('start');
        url.searchParams.set('session', data.id);
        window.history.replaceState(null, '', url);
      }
    }
    saved = { id: data.id, answer, answerRound, answerHint };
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
    stream = undefined;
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
    let targetRevision = session.revision;
    let reading = false;
    const currentStream = () => stream === events && !disposed && session?.id === id;
    events.onopen = () => {
      if (stream !== events || events.readyState !== EventSource.OPEN) return;
      connected = true;
      lastContact = Date.now();
      connection.textContent = '';
    };
    events.onerror = () => {
      if (stream !== events || disposed || session?.id !== id || terminal.has(session?.status)) return;
      disconnected();
    };
    events.addEventListener('transition', async event => {
      const revision = Number(event.lastEventId);
      if (!currentStream() || !Number.isSafeInteger(revision) || revision <= session.revision) return;
      targetRevision = Math.max(targetRevision, revision);
      if (reading) return;
      reading = true;
      try {
        while (currentStream() && !terminal.has(session.status) && targetRevision > session.revision) {
          const expected = targetRevision;
          const data = await fetchJson(`${API}/${id}`, { baseUrl: apiBaseUrl });
          if (!currentStream()) return;
          if (data.id !== id || !Number.isSafeInteger(data.revision) || data.revision < expected) {
            throw new Error('La revisión de la sesión aún no está disponible.');
          }
          if (data.revision > session.revision) {
            adopt(data);
            render();
          }
        }
      } catch {
        if (!currentStream()) return;
        disconnected();
        events.close();
        recover = setTimeout(connect, 1200);
      } finally {
        reading = false;
      }
    });
  }

  // Una conexión SSE silenciosa o interrumpida no debe dejar la pantalla
  // desactualizada. Solo consultar el UUID activo, sin reenviar la operación.
  async function checkProgress() {
    if (disposed || checking || pending || !session || terminal.has(session.status)
        || Date.now() - lastContact < 30000 || navigator.onLine === false) return;
    const id = session.id;
    checking = true;
    lastContact = Date.now();
    try {
      const current = await fetchJson(`${API}/${id}`, { baseUrl: apiBaseUrl, timeoutMs: 10000 });
      if (disposed || pending || session?.id !== id || terminal.has(session.status)) return;
      if (current.id !== id || !Number.isSafeInteger(current.revision)) throw Error('Sesión divergente');
      if (current.revision > session.revision) {
        adopt(current);
        render();
      }
      const note = element.querySelector('#dialogue-execution-note');
      if (note && current.revision === session.revision) note.textContent = current.execution_note || '';
      if (!connected || stream?.readyState === EventSource.CLOSED) connect();
    } catch {
      if (!disposed && session?.id === id && !terminal.has(session.status)) {
        disconnected();
        connection.textContent = 'No se pudo actualizar la sesión. Volveremos a comprobarla en 30 segundos.';
      }
    } finally {
      checking = false;
    }
  }

  function stopStabilityUpdates() {
    clearTimeout(stabilityTimer);
    stabilityRequest?.abort();
    stabilityRequest = undefined;
  }

  function followStability(id) {
    const controller = new AbortController();
    stabilityRequest = controller;
    async function refresh() {
      if (disposed || controller.signal.aborted) return;
      let message;
      try {
        const status = await fetchJson(`${interactiveAPI}/${id}/stability`, {
          baseUrl: apiBaseUrl, timeoutMs: 4000, signal: controller.signal,
        });
        message = status.message;
      } catch {
        message = 'Esperando una nueva medición del supervisor…';
      }
      if (disposed || controller.signal.aborted) return;
      const field = element.querySelector('#dialogue-stability');
      if (field && message && field.textContent !== message) field.textContent = message;
      stabilityTimer = setTimeout(refresh, 2000);
    }
    stabilityTimer = setTimeout(refresh, 2000);
  }

  async function request(path, body, personalParent) {
    if (pending) return;
    pending = true;
    error = '';
    render();
    const starting = settings.personal_v08 && path === interactiveAPI && body?.id;
    if (starting) followStability(body.id);
    try {
      const data = await fetchJson(path, {
        baseUrl: apiBaseUrl, method: body ? 'POST' : 'GET', body,
        ...(settings.personal_v08 && path === interactiveAPI ? { timeoutMs: 420000 } : {}),
      });
      if (personalParent) {
        const branch = data.personal_branch;
        if (data.mode !== 'normal' || data.source !== 'supervised' || !uuid.test(data.id)
          || data.id === personalParent || branch?.id !== data.id || branch.parent_id !== personalParent
          || branch.manual !== true || branch.official !== false) {
          throw new Error('La respuesta no corresponde a la rama personal autorizada.');
        }
        if (session?.id !== data.id) {
          stream?.close();
          clearTimeout(recover);
          saveSession({ id: data.id });
          const url = new URL(location.href);
          url.searchParams.delete('start');
          url.searchParams.set('session', data.id);
          window.location.assign(url);
          return;
        }
      }
      adopt(data);
      connect();
    } catch (failure) {
      if (disposed) return;
      if (failure.status === 404 && !body && (authorizedStart || requested)) {
        if (requested) error = 'La sesión todavía no se ha iniciado.';
        return;
      }
      if (failure.status === 404 && saved?.start && path !== API && path !== interactiveAPI) {
        if (settings.personal_v08) {
          saved = { ...saved, id: undefined };
          saveSession(saved);
          error = 'Tu descripción está guardada. Puedes volver a enviarla.';
          return;
        }
        const draft = saved.start;
        if (draft.modules?.dialogue && !dialogueAvailable) {
          error = 'DialogueVPR está pendiente de validación. Puedes iniciar la búsqueda con los módulos disponibles.';
          return;
        }
        pending = false;
        return request(startPath(draft), draft);
      }
      error = failure.message;
      if (settings.personal_v08 && path === interactiveAPI && failure.status &&
          (failure.status < 500 || failure.code === 'MAINTENANCE')) {
        const draft = failure.code === 'EXPIRED' ? { description, mode, modules } : body;
        if (failure.code === 'EXPIRED') authorizedStart = null;
        saved = { start: draft, clarification: error, previousTurns: saved?.previousTurns };
        saveSession(saved);
      }
      if (settings.personal_v08 && failure.code === 'TEXT_CLARIFICATION_NEEDED'
          && path === `${API}/${session?.id}/answers` && session?.status === 'awaiting_answer') {
        saved.answerHint = error;
        saveSession(saved);
      }
    } finally {
      if (starting) stopStabilityUpdates();
      pending = false;
      if (!disposed) {
        render();
        if (saved?.clarification) element.querySelector('#dialogue-description')?.focus();
        if (saved?.answerHint) element.querySelector('#dialogue-answer')?.focus();
      }
    }
  }

  function questionSource(turn) {
    if (turn.question_origin === 'deterministic_fallback') return 'Pregunta de respaldo';
    if (turn.question_origin === 'dq_selected') return 'Pregunta seleccionada por DQ-Pilot';
    return 'DialogueVPR';
  }

  function history() {
    if (!session.turns.length && session.mode === 'witness') return '';
    return `<details class="panel dialogue-details"><summary>Historial de la sesión</summary>
      <div><h3>Descripción inicial</h3><p>${escapeHtml(session.description)}</p>
      ${session.turns.filter(turn => turn.answer !== null).map(turn => `<h3>Ronda ${turn.round}</h3>
        ${turn.question_origin ? `<small>${questionSource(turn)}</small>` : ''}<p class="dialogue-history-question">${escapeHtml([turn.question, ...turn.clarifications].join(' '))}</p>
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
    const rankingTitle = current !== latest ? 'Candidatos'
      : current.final && session.dialogue_continuation ? 'Ranking final con diálogo parcial'
      : session.status === 'completed' ? 'Ranking final'
      : session.status === 'stopped' ? 'Último ranking admitido' : 'Candidatos';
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
        <h2 id="dialogue-results-title">${rankingTitle}</h2>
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
      <button type="button" class="dialogue-link" data-dialogue="export-ranking">Descargar este ranking en GeoJSON</button>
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

  function progress(reviewLabel) {
    const waiting = session.status === 'awaiting_answer';
    const turn = waiting && session.turns.at(-1);
    const stage = session.pending_stage || session.status;
    const stages = [['text', session.round ? 'Actualizar descripción' : 'Interpretar texto'], ['retrieval', 'Buscar candidatos']];
    const continuation = session.dialogue_continuation;
    if (!continuation && session.max_rounds > session.round) {
      if (session.mode !== 'witness') stages.push(['panel', 'Seleccionar vistas']);
      stages.push(['question', 'Generar pregunta'], ['awaiting_answer', 'Recibir respuesta']);
    }
    const optional = [['osm', 'Verificar con OSM'], ['vlm', 'Verificar con VLM']]
      .filter(([key]) => session.interactive_modules?.[key]);
    stages.push(...optional);
    const finished = terminal.has(session.status);
    const outcome = session.personal_execution?.outcome;
    const withheld = session.personal_execution?.withheld_refinements ?? [];
    const refinementFailures = session.personal_execution?.refinement_failures ?? {};
    const resolvedRefinements = new Set(['completed', 'fallback', 'coverage_missing']);
    const refinements = optional.filter(([key]) => finished || resolvedRefinements.has(session.refinement_states?.[key]));
    const progressMaximum = 1 + 3 * session.max_rounds + optional.length;
    const progressValue = (session.rankings?.length ?? 0) + session.turns.length
      + session.turns.filter(item => item.answer !== null).length
      + optional.filter(([key]) => resolvedRefinements.has(session.refinement_states?.[key])).length;
    const active = stages.findIndex(([key]) => key === stage);
    const clarifyInitial = settings.personal_v08 && session.round === 0 && session.stop_code === 'TEXT_CLARIFICATION_NEEDED';
    const textClosed = settings.personal_v08 && session.stop_code === 'TEXT_UNVERIFIED'
      && !reviewLabel && session.personal_branch?.parent_id !== session.id;
    const label = reviewLabel || (clarifyInitial ? 'Aclara la descripción inicial'
      : session.status === 'cancelled' ? statusMessage.cancelled
      : session.status === 'completed' && continuation ? 'Diálogo parcial'
      : outcome === 'partial' ? 'Resultado parcial'
      : outcome === 'failed' ? 'Sin resultado de búsqueda'
      : session.mode === 'witness' && session.status === 'panel' ? statusMessage.question : statusMessage[session.status]);
    const attempts = continuation?.attempts?.length ?? 0;
    const repeatedQuestion = attempts > 0
      && continuation.attempts.every(attempt => attempt.reasons?.includes('nonredundant'));
    const dialoguePartial = continuation && `<p>Se agotaron los ${attempts > 1 ? `${escapeHtml(attempts)} ` : ''}intentos de la pregunta ${escapeHtml(continuation.exhausted_round)}.
      ${repeatedQuestion ? 'Las propuestas repetían información ya aportada.' : ''}
      ${session.status === 'completed' ? 'El Top-10 final parte de la última búsqueda admitida.' : 'Se conserva la última búsqueda admitida.'}</p>`;
    return `<section class="panel dialogue-progress">
      <div class="dialogue-stage" role="status" aria-live="polite">
        ${['queued', 'text', 'retrieval', 'panel', 'question', 'osm', 'vlm', 'cancelling'].includes(session.status) ? '<span class="dialogue-spinner" aria-hidden="true"></span>' : ''}
        <strong>${label || 'Sesión'}</strong>
        ${session.interactive_modules ? `<span>${variantLabel(session.interactive_modules)}</span>` : ''}
        ${turn ? `<span>Ronda ${turn.round} de ${session.max_rounds}</span>` : ''}
        ${finished && session.max_rounds > 0 ? `<span>Rondas completadas ${session.completed_rounds}/${session.max_rounds}</span>` : ''}
      </div>
      <progress class="dialogue-progress-bar" aria-label="Progreso de la consulta"
        max="${progressMaximum}" value="${Math.min(progressValue, progressMaximum)}"></progress>
      ${clarifyInitial ? `<p>${escapeHtml(session.clarification_message || 'Indica a qué elemento te refieres en la descripción inicial.')}</p>
        <button type="button" class="primary" data-dialogue="add-observations">Aclarar descripción</button>` :
        reviewLabel ? '<p>Compara el original con la traducción y confirma si expresan lo mismo.</p>' :
        textClosed ? '<p>El cotejo se cerró sin una traducción que puedas confirmar. Puedes editar tus observaciones en una nueva búsqueda.</p>' :
        session.status === 'stopped' && session.stop_message ? `<p>${escapeHtml(session.stop_message)}</p>` :
        stopMessage[session.stop_code] ? `<p>${stopMessage[session.stop_code]}</p>` :
        session.status === 'stopped' ? '<p>La etapa se detuvo. La sesión conserva el progreso guardado.</p>' : ''}
      ${!finished && !waiting && settings.personal_variants
        ? `<small id="dialogue-execution-note" class="muted">${escapeHtml(session.execution_note || '')}</small>` : ''}
      ${dialoguePartial || ''}
      ${finished && session.status !== 'cancelled' && outcome === 'partial' && session.personal_execution?.interpretations?.some(row => row.text_warning)
        ? '<p>La búsqueda terminó con una traducción que no se pudo verificar por completo. Revisa la interpretación antes de usar los resultados.</p>' : ''}
      ${session.status === 'awaiting_execution_window'
        ? '<p>Esperamos a que los recursos vuelvan a estar disponibles y la memoria se estabilice. Puedes cancelar la sesión.</p>' : ''}
      ${settings.personal_variants && finished && !reviewLabel && !clarifyInitial
        ? '<button type="button" class="dialogue-link" data-dialogue="repeat">Volver a usar esta descripción</button>' : ''}
      ${session.stop_code === 'QUESTION_REVIEW_UNAVAILABLE' ? '<p>La revisión local no pudo completarse. Puedes consultar el último ranking disponible.</p>' : ''}
      ${settings.personal_v08 && session.status === 'awaiting_question_review'
        ? `<p>Se está revisando la pregunta. Cuando se admita, aparecerá aquí el campo para contestar.</p>` : ''}
      ${session.stop_code === 'DIALOGUE_TECHNICAL_RECOVERY_EXHAUSTED' || textClosed
        || (settings.personal_v08 && session.status === 'completed' && continuation) ?
        `<div class="dialogue-actions"><button type="button" class="secondary" data-dialogue="add-observations"
          ${pending ? 'disabled' : ''}>Añadir observaciones en una nueva búsqueda</button></div>` : ''}
      ${!finished && !waiting ? `<ol class="dialogue-steps" aria-label="Etapas de E${session.round}">${stages.map(([key, title], index) =>
        `<li ${key === stage ? 'aria-current="step"' : ''} data-done="${index < active}">${title}</li>`).join('')}</ol>` : ''}
      ${refinements.length && !clarifyInitial && !reviewLabel ? `<ul class="dialogue-steps" aria-label="Estado del refinamiento">${refinements.map(([key, title]) =>
        `<li>${title} · ${withheld.includes(key) ? 'Omitido por observaciones sin verificar'
          : refinementFailures[key] ? 'Fallo técnico. Se conserva el último ranking válido.'
          : refinementMessage[session.refinement_states?.[key] ?? 'pending'] || 'Etapa detenida'}</li>`).join('')}</ul>` : ''}
      ${!finished && !waiting && session.stage_started_at ? `<small class="muted">Desde las ${dates.format(new Date(session.stage_started_at))}
        · <time id="dialogue-elapsed" datetime="${escapeHtml(session.stage_started_at)}"></time></small>` : ''}
    </section>`;
  }

  function conversation() {
    const turn = session.status === 'awaiting_answer' && session.turns.at(-1);
    return `<section class="panel dialogue-panel">
      ${turn ? `<form id="dialogue-answer-form">
        <div class="dialogue-speaker">${icon('chat', 16)} ${questionSource(turn)}</div>
        <h2>${escapeHtml(turn.question)}</h2>
        ${turn.clarifications.length ? `<ul class="dialogue-clarifications">${turn.clarifications.map(text => `<li>${escapeHtml(text)}</li>`).join('')}</ul>` : ''}
        <label for="dialogue-answer">Tu respuesta</label>
        <textarea id="dialogue-answer" required maxlength="2400" rows="3" placeholder="Cuenta qué observas…">${escapeHtml(answer)}</textarea>
        <div class="dialogue-actions"><button class="primary" ${pending ? 'disabled' : ''}>Continuar ${icon('arrow', 16)}</button>
        <button type="button" class="secondary" data-dialogue="finish" ${pending ? 'disabled' : ''}>Finalizar aquí</button></div>
      </form>` : ''}
      ${history()}
      ${canResumeProcessing(session, settings.personal_v08) ?
        `<button class="secondary" data-dialogue="retry-resources" ${pending ? 'disabled' : ''}>Reanudar procesamiento</button>` : ''}
      ${terminal.has(session.status) ? '' :
        `<button class="dialogue-link" data-dialogue="cancel" ${pending || session.status === 'cancelling' ? 'disabled' : ''}>Cancelar sesión</button>`}
    </section>`;
  }

  function startForm() {
    return `<form class="panel dialogue-panel" id="dialogue-start-form">
      <h2>Describe dónde estás</h2>
      ${saved?.previousTurns?.length ? `<details><summary>Preguntas y respuestas de tu búsqueda anterior</summary>
        ${saved.previousTurns.map(turn => `<p>${escapeHtml(turn.question)}<br>${escapeHtml(turn.answer)}</p>`).join('')}</details>` : ''}
      <label for="dialogue-description">Descripción inicial</label>
      <textarea id="dialogue-description" required maxlength="2400" rows="6" placeholder="Veo una plaza con soportales. A mi izquierda sale una calle estrecha…">${escapeHtml(description)}</textarea>
      ${settings.personal_v08 && !settings.personal_variants ? '<p>Consulta personal V08 · DialogueVPR, OSM y VLM</p>' : settings.interactive_available ? `<fieldset class="dialogue-modules"><legend>Módulos opcionales · <span id="dialogue-selected-variant">${variantLabel(modules)}</span></legend>
        <label><input type="checkbox" data-interactive-module="dialogue" ${modules.dialogue ? 'checked' : ''} ${dialogueAvailable ? '' : 'disabled'}> DialogueVPR${dialogueAvailable ? '' : ' · Pendiente de validación'}</label>
        <label><input type="checkbox" data-interactive-module="osm" ${settings.refinement_available ? '' : 'disabled'} ${modules.osm ? 'checked' : ''}> OSM</label>
        <label><input type="checkbox" data-interactive-module="vlm" ${settings.refinement_available ? '' : 'disabled'} ${modules.vlm ? 'checked' : ''}> VLM</label>
      </fieldset>` : ''}
      ${settings.personal_variants ? `<p class="dialogue-review-note" id="dialogue-review-note" ${modules.dialogue ? '' : 'hidden'}>
        DialogueVPR revisa cada pregunta antes de mostrártela. Puedes responder hasta tres veces.</p>` : ''}
      <div class="dialogue-actions">
        <div ${settings.personal_v08 ? 'hidden' : ''}><label for="dialogue-mode">Vista de la sesión</label>
        <select id="dialogue-mode" ${settings.personal_v08 ? 'disabled' : ''}>
          <option value="normal" ${mode === 'normal' ? 'selected' : ''}>Mostrar mapa y candidatos</option>
          <option value="witness" ${mode === 'witness' ? 'selected' : ''}>Ocultar mapa y candidatos</option>
        </select></div>
        <button class="primary" ${pending ? 'disabled' : ''}>Buscar en el mapa ${icon('arrow', 16)}</button>
      </div>
    </form>`;
  }

  function executionDetails() {
    const details = session?.personal_execution;
    if (!details || session.mode !== 'normal' || session.source !== 'supervised') return '';
    const names = {text: 'Qwen', retrieval: 'CrossText2Loc', question: 'DialogueVPR', panel: 'Selección de vistas', osm: 'OSM', vlm: 'VLM'};
    const source = round => round === 0 ? 'descripción inicial' : `respuesta ${round}`;
    const confirmedRounds = new Set((session.manual_reviews || []).map(review => review.round));
    const warningMessages = {
      contradiction: 'El comparador detectó una contradicción.',
      ambiguity: 'El comparador detectó una ambigüedad.',
      semantic_error: 'El comparador detectó una discrepancia de significado.',
      redundant_turn: 'La respuesta repite una observación anterior.',
      unresolved_turn: 'El comparador detectó un turno redundante o sin resolver.',
      structural_error: 'El comparador detectó una diferencia en la segmentación de las observaciones.',
    };
    const interpretations = details.interpretations.map(row => `<p><strong>E${row.round} · ${confirmedRounds.has(row.round)
      ? 'Traducción confirmada por el titular tras falta de cobertura automática'
      : row.text_warning ? 'Interpretación de Qwen con advertencia semántica'
      : row.coverage_warning ? 'Interpretación de Qwen con advertencia de cobertura' : row.verified ? 'Interpretación admitida' : 'Propuesta de Qwen sin verificar'}</strong>
      ${row.units.length ? row.units.map(unit => `<br>${escapeHtml(unit)}`).join('') : '<br>Sin unidades nuevas.'}
      ${row.text_warning ? `<br>${warningMessages[row.warning_category] || 'El comparador no pudo verificar toda la traducción.'}
        La traducción puede usarse para buscar candidatos con CrossText2Loc.`
        : row.coverage_warning ? '<br>El comparador no pudo verificar toda la traducción. La consulta puede continuar hacia CrossText2Loc.' : !row.verified && row.reason ? `<br>Motivo del comparador: ${escapeHtml(row.reason)}`
        : !row.verified && session.stop_code === 'TEXT_UNVERIFIED' ? '<br>El comparador de fidelidad no acreditó esta propuesta. La recuperación de esta ronda quedó sin ejecutar.' : ''}</p>`).join('');
    const queries = details.queries.map(row => `<p><strong>E${row.round} · Consulta de CrossText2Loc</strong><br>${escapeHtml(row.text)}</p>`).join('');
    const times = details.durations.map(row => `<li>E${row.round} · ${names[row.stage]} · ${spatialNumber.format(row.seconds)} s</li>`).join('');
    const refinement = details.refinements.map(row => `<p><strong>${names[row.stage]}</strong>
      ${row.claims.map(claim => `<br>${escapeHtml(claim.text)} (${source(claim.source_turn)})`).join('')}
      ${row.photos_considered === null ? '' : `<br>Fotografías candidatas: ${row.photos_considered}`}
      ${Number.isInteger(row.positive_adjustments) && (row.stage === 'osm' || row.adjustment_field === 'visual_adjustment')
        ? `<br>Candidatos con ajuste positivo: ${row.positive_adjustments}` : ''}
      ${row.fallback ? `<br>Orden conservado: ${escapeHtml(row.fallback)}` : ''}</p>`).join('');
    if (!interpretations && !queries && !times && !refinement) return '';
    return `<details class="panel dialogue-details"><summary>Interpretación, consultas y tiempos</summary>
      <div>${interpretations}${queries}${times ? `<h3>Tiempo de pared por etapa</h3><ul>${times}</ul>` : ''}${refinement}</div></details>`;
  }

  function pendingPersonalReview() {
    const review = session?.personal_review;
    if (session?.status !== 'stopped' || session.stop_code !== 'TEXT_UNVERIFIED' || session.mode !== 'normal'
        || session.source !== 'supervised' || session.personal_branch?.parent_id === session.id
        || !review || !Number.isInteger(review.round) || review.round !== session.round || typeof review.source !== 'string'
        || !Array.isArray(review.units) || !review.units.every(unit => typeof unit === 'string') || typeof review.raw_output !== 'string'
        || ![review.source_sha256, review.output_sha256, review.offer_sha256].every(value => /^[a-f0-9]{64}$/.test(value))) return null;
    return review;
  }

  function personalReview(review) {
    if (session?.mode !== 'normal' || session.source !== 'supervised') return '';
    const branch = session.personal_branch;
    const isBranch = branch?.manual === true && branch.official === false && branch.id === session.id;
    if (branch?.parent_id === session.id && uuid.test(branch.id) && branch.id !== session.id) {
      return `<section class="panel dialogue-panel"><h2>Rama personal/manual</h2>
        <a href="?session=${branch.id}#dialogue">Retomar mi rama personal</a></section>`;
    }
    const label = isBranch && uuid.test(branch.parent_id) ? `<section class="panel dialogue-panel"><h2>Rama personal/manual</h2>
      <p>Excluida de la evaluación científica.</p>
      ${(session.manual_reviews || []).map(row => `<p>E${Number(row.round)} · Traducción confirmada por el titular tras falta de cobertura del comparador.</p>`).join('')}
      <a href="?session=${branch.parent_id}#dialogue">Ver sesión original</a></section>` : '';
    if (!review) return label;
    return `${label}<form id="dialogue-personal-review" class="panel dialogue-panel" data-offer="${review.offer_sha256}">
      <h2>Cotejar traducción · E${review.round}</h2>
      <p>El comparador carece de cobertura para este texto. Puedes confirmar la fidelidad de la traducción para continuar en una rama personal/manual.</p>
      <h3>Original en español</h3><p class="dialogue-review-literal" lang="es">${escapeHtml(review.source)}</p>
      <h3>Traducción de Qwen</h3>${review.units.map(unit => `<p class="dialogue-review-literal" lang="en">${escapeHtml(unit)}</p>`).join('')}
      <details><summary>Salida íntegra de traducción</summary><pre class="dialogue-review-literal" lang="en">${escapeHtml(review.raw_output)}</pre></details>
      <label><input type="checkbox" name="confirm" required> He cotejado ambos textos y confirmo la traducción de esta ronda.</label>
      <button class="primary" type="submit" ${pending ? 'disabled' : ''}>Continuar en la rama personal/manual</button>
    </form>`;
  }

  function technical() {
    if (session?.mode === 'witness' || mode === 'witness') return '';
    const operations = session?.operations || [];
    return `<details id="dialogue-technical" class="dialogue-details">
      <summary>Detalles técnicos</summary>
      <p>Flexible · Panel B · Hasta tres rondas</p>
      ${operations.map(({ operation, status, released, phases, approval_scope: scope }) => {
        const planSha = scope?.native_binding?.plan_sha256 || scope?.plan_sha256;
        const operationSha = scope?.native_binding?.operation_sha256 || scope?.operation_sha256;
        return `<div>
        <strong>${escapeHtml(statusMessage[operation.stage])} · E${operation.round}</strong>
        <p>${escapeHtml(status)} · <code>${escapeHtml(operation.operation_id)}</code></p>
        ${released === undefined ? '' : `<p>Recursos ${released ? 'liberados' : 'pendientes de verificación'}</p>`}
        ${phases?.length > 1 ? `<p>Qwen · ${phases.length} fases registradas · ${((phases.at(-1).monotonic_ns - phases[0].monotonic_ns) / 1e9).toFixed(1)} s</p>` : ''}
        ${planSha && operationSha ? `<dl><dt>SHA-256 del plan</dt><dd><code>${escapeHtml(planSha)}</code></dd>
        <dt>SHA-256 de la operación</dt><dd><code>${escapeHtml(operationSha)}</code></dd></dl>` : ''}
      </div>`;
      }).join('')}
    </details>`;
  }

  function render() {
    const focused = document.activeElement;
    const cursor = focused?.selectionStart;
    const content = element.querySelector('#dialogue-content');
    const openDetails = Array.from(content.querySelectorAll('details'), node => node.open);
    const menu = element.querySelector('#dialogue-menu');
    const profile = (session?.source || settings.source) === 'simulation' ? 'Simulación offline' : settings.available ? 'Modo real' : 'Sin conexión con el servicio';
    const review = pendingPersonalReview();
    const reviewLabel = review ? 'Traducción pendiente de tu confirmación' : '';
    menu.innerHTML = `${session ? `<span class="dialogue-header-stage">${escapeHtml(reviewLabel || statusMessage[session.status] || 'Sesión en curso')}</span>` : ''}
      <span class="dialogue-offline">${profile}</span>
      ${session?.mode === 'witness' ? '<span class="dialogue-witness">Vista ciega</span>' : ''}
      <button class="dialogue-header-button" type="button" data-dialogue="collapse" aria-controls="dialogue-content" aria-expanded="${!collapsed}"
        title="${collapsed ? 'Mostrar panel' : 'Plegar panel'}">${icon('sidebar', 18)}<span>${collapsed ? 'Mostrar panel' : 'Plegar panel'}</span></button>
      ${session && terminal.has(session.status) ? '<button class="dialogue-header-button dialogue-new" type="button" data-dialogue="new">Nueva sesión</button>' : ''}`;
    const settingsContent = element.querySelector('#dialogue-settings-content');
    const technicalOpen = settingsContent.querySelector('#dialogue-technical')?.open;
    settingsContent.innerHTML = `<strong>Configuración</strong><p>${settings.interactive_available ? 'Qwen interpreta la descripción y CrossText2Loc recupera los candidatos.' : profile}</p>${technical()}`;
    if (technicalOpen && settingsContent.querySelector('#dialogue-technical')) settingsContent.querySelector('#dialogue-technical').open = true;
    connection = element.querySelector('#dialogue-connection');
    connection.textContent = connected ? '' : 'Volviendo a conectar con la sesión…';
    element.querySelector('#dialogue-notices').innerHTML = error ? `<p role="alert" class="dialogue-error">${escapeHtml(error)}
      ${saved?.id ? '<button class="secondary" data-dialogue="reload">Volver a consultar</button>' : ''}</p>` : '';
    const current = ranking();
    content.innerHTML = session ? `${progress(reviewLabel)}${personalReview(review)}
      ${current ? `<nav class="dialogue-views" aria-label="Panel de sesión">
        <button type="button" data-panel-view="conversation" aria-pressed="${panelView === 'conversation'}">${icon('chat', 16)} Conversación</button>
        <button type="button" data-panel-view="results" aria-pressed="${panelView === 'results'}">${icon('pin', 16)} Candidatos <span>${current.results.length}</span></button>
      </nav>` : ''}
      ${current && panelView === 'results' ? rankings() : conversation()}${executionDetails()}` : settings.available ?
      (pending && saved ? `<progress class="dialogue-progress-bar" aria-label="Comprobando recursos"></progress><p id="dialogue-stability" class="dialogue-loading" role="status">${settings.personal_v08 ? 'Preparando la consulta supervisada y comprobando los recursos…' : 'Cargando sesión…'}</p>` : startForm()) :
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
    const hasConsensus = Boolean(spatialConsensus?.features?.length);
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
        element: canvas, searchArea: area, personalMap: settings.personal_variants === true,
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
          retiroButton.disabled = !ready || status.basemap !== 'ready' || !(map?.hasRegion?.('retiro') || status.vegetationAvailable);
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
          retiroButton.disabled = map.status.basemap !== 'ready' || !(map.hasRegion?.('retiro') || map.status.vegetationAvailable);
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
    if (map.renderer === 'leaflet-2d') {
      selectViewport('2d', { regionId: 'retiro' });
      return;
    }
    selectBasemap('vector');
    element.querySelector('#dialogue-vegetation').checked = true;
    map.setVegetation(true);
    selectViewport('3d', map.hasRegion?.('retiro') ? { regionId: 'retiro' } : RETIRO_VIEW);
  }

  function onInput(event) {
    if (event.target.id === 'dialogue-description') {
      description = event.target.value;
      if (settings.personal_v08 && !session && !pending) {
        const draft = { description, mode, modules };
        saved = { start: draft, clarification: saved?.clarification, previousTurns: saved?.previousTurns };
        saveSession(saved);
      }
    }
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
    if (module && Object.hasOwn(modules, module)) {
      modules = { ...modules, [module]: event.target.checked };
      element.querySelector('#dialogue-selected-variant').textContent = variantLabel(modules);
      const reviewNote = element.querySelector('#dialogue-review-note');
      if (reviewNote) reviewNote.hidden = !modules.dialogue;
      if (settings.personal_variants && !session && !pending) {
        saved = { ...saved, start: { description, mode, modules } };
        saveSession(saved);
      }
    }
    if (event.target.id === 'dialogue-pitch') map?.setPitch?.(Number(event.target.value));
    if (event.target.id === 'dialogue-mode') mode = event.target.value;
  }

  function onSubmit(event) {
    event.preventDefault();
    if (pending) return;
    if (event.target.id === 'dialogue-start-form' && description.trim()) {
      const existing = saved?.start;
      const options = settings.interactive_available ? { modules } : {};
      const unchanged = existing?.id && existing.description === description && existing.mode === mode
        && JSON.stringify(existing.modules) === JSON.stringify(options.modules);
      const body = unchanged ? existing : { id: authorizedStart || sessionId(), description, mode, ...options };
      saved = { id: body.id, start: body, previousTurns: saved?.previousTurns };
      saveSession(saved);
      void request(startPath(body), body);
    }
    if (event.target.id === 'dialogue-answer-form' && answer.trim()) {
      void request(`${API}/${session.id}/answers`, { round: session.turns.at(-1).round, answer });
    }
    if (event.target.id === 'dialogue-personal-review' && event.isTrusted && event.target.elements.confirm.checked
      && session?.mode === 'normal' && session.source === 'supervised') {
      const review = session.personal_review;
      if (review && event.target.dataset.offer === review.offer_sha256) {
        void request(`${API}/${session.id}/personal-review`, {
          round: review.round, source_sha256: review.source_sha256, output_sha256: review.output_sha256,
          offer_sha256: review.offer_sha256, confirm: true,
        }, session.personal_branch?.parent_id || session.id);
      }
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
    if (dialogue === 'export-ranking') {
      const current = ranking();
      const stage = current.final ? 'final' : 'E' + current.round;
      const features = current.results.map(({ lat, lon, rank, candidate_id, score }) => ({
        type: 'Feature', geometry: { type: 'Point', coordinates: [lon, lat] },
        properties: { rank, candidate_id, score, gallery: current.gallery_id, stage },
      }));
      const file = new Blob([JSON.stringify({ type: 'FeatureCollection', features }, null, 2)], { type: 'application/geo+json' });
      const link = document.createElement('a');
      link.href = URL.createObjectURL(file);
      link.download = `ranking-${session.id}-${stage}.geojson`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
    if (dialogue === 'collapse') {
      collapsed = !collapsed;
      render();
      element.querySelector('[data-dialogue="collapse"]').focus();
    }
    if (candidateRank) chooseCandidate(Number(candidateRank));
    if (dialogue === 'cancel' || dialogue === 'finish') void request(`${API}/${session.id}/${dialogue}`, {});
    if (dialogue === 'retry-resources') void request(`${API}/${session.id}/retry-resources`, {});
    if (dialogue === 'reload' && saved) void request(`${API}/${saved.id}`);
    if (['new', 'repeat', 'add-observations'].includes(dialogue) && !pending) {
      const addingObservations = dialogue === 'add-observations';
      const copyDescription = addingObservations || dialogue === 'repeat';
      const previousDescription = copyDescription ? session.description : '';
      const previousTurns = addingObservations && settings.personal_v08
        ? session.turns.filter(turn => typeof turn.answer === 'string').map(turn => ({
          question: [turn.question, ...turn.clarifications].join(' '), answer: turn.answer,
        })) : [];
      const clarification = addingObservations ? session.clarification_message : '';
      if (copyDescription) {
        mode = session.mode;
        if (session.interactive_modules) {
          const previousModules = session.interactive_modules;
          modules = {
            dialogue: dialogueAvailable && previousModules.dialogue,
            osm: Boolean(settings.refinement_available && previousModules.osm),
            vlm: Boolean(settings.refinement_available && previousModules.vlm),
          };
        }
      }
      stream?.close();
      clearTimeout(recover);
      if (requested || authorizedStart || settings.personal_v08) {
        const url = new URL(location.href);
        url.searchParams.delete('session');
        url.searchParams.delete('start');
        authorizedStart = null;
        window.history.replaceState(null, '', url);
      }
      session = null;
      saved = copyDescription && settings.personal_v08
        ? { start: { description: previousDescription, mode, modules }, clarification, previousTurns } : null;
      error = clarification || '';
      connected = true;
      description = previousDescription;
      answer = '';
      selectedRound = null;
      selectedCandidate = '';
      panelView = 'conversation';
      map?.reset();
      saveSession(saved);
      render();
      if (copyDescription) {
        const field = element.querySelector('#dialogue-description');
        if (field) {
          field.focus();
          field.setSelectionRange(field.value.length, field.value.length);
        }
      }
    }
  }

  element.addEventListener('submit', onSubmit);
  element.addEventListener('input', onInput);
  element.addEventListener('change', onInput);
  element.addEventListener('click', onClick);
  const timer = setInterval(() => { updateElapsed(); void checkProgress(); }, 1000);
  window.addEventListener('offline', networkOffline);
  window.addEventListener('online', reconnected);
  render();
  const resumeId = saved?.id || authorizedStart;
  if (settings.available && resumeId) void request(`${API}/${resumeId}`);

  return () => {
    disposed = true;
    stopStabilityUpdates();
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

