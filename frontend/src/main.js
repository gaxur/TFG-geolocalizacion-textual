import './minimal.css';
import './dq-visual-evidence.css';
import { startHistoricalReplay, saveHistoricalTranslation, submitDQVisualAction } from './api.js';
import { dqEvidenceMarkup, dqSessionFromFragment, validateDQEvidence, questionChecks } from './dq-visual-evidence.js';
import { icon } from './visuals.js';
import { createClientOperationId, finalVisualLabel } from './dialogue-freetext.js';
import { AtlasApiError, answerDialogue,answerFreeText,stopDQIterative,prepareDQIterative,decidePilotTranslation,cancelDQIterative, apiBaseUrl, freeTextEventStreamUrl,getApplicationSessionByOperation,getDQIterativeSessionByOperation,getCapabilities, getDialogueQueries,getDialogueVariants,getFreeTextEvents,getFreeTextPilot,getFreeTextPilots,getFreeTextSession, retrieve, startDialogue,startFreeText } from './api.js';
import { buildDialogueAnswer, buildDialogueStart, validateDialogueSession } from './dialogue.js';
import {APPLICATION_FREETEXT_POLICY,DQ_ITERATIVE_POLICY,HISTORICAL_FREETEXT_POLICY,MEDIUM_FREETEXT_POLICY,OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH,OPERATIONAL_FREETEXT_POLICY,adaptFreeTextStage,buildApplicationFreeTextStart,buildDQIterativeStart,buildDQIterativeAnswer,buildFreeTextAnswer,buildFreeTextPolicyStart,buildFreeTextStart,buildOperationalFreeTextAnswer,buildOperationalFreeTextStart,compareFreeTextStages,freeTextQuickLiteral,freeTextStopPresentation,isFreeTextSessionBoundaryEvent,normalizeFreeTextEvents,normalizeFreeTextStatus,reconcilePersistedFreeText,recoveryPointer,recoveryStorageKey,selectPrimaryFreeTextPolicy,validateFreeTextPilot,validateFreeTextPolicyCatalogue,validateFreeTextSession,validateRecoveryPointer} from './dialogue-freetext.js';
import { experimentalSessionId,getDescriptionVariant,validateDescriptionVariantManifest } from './description-variants.js';
import {
  adaptRetrievalResponse,
  buildRetrievalRequest,
  createQueryId,
  createRequestGuard,
  galleryLabel,
  processingLabel,
} from './retrieval.js';
import {
  cancelPipeline,
  completePipelineFromResponse,
  createPipelineState,
  failPipeline,
  markProgressUnavailable,
  reducePipelineEvent,
} from './pipeline.js';
import { openProgressStream } from './progress-stream.js';
import {deriveReadiness} from './readiness.js';

const $ = selector => document.querySelector(selector);
const applicationMode=import.meta.env?.VITE_ATLAS_UI_MODE==='app';
const applicationBuildId='dq-pilot28-20261120-v1';
const applicationPendingOperationKey='atlas-freetext-application-pending-operation-v1';
const escapeHtml = value => String(value).replace(/[&<>"']/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[character]));
const examples = [
  { label: 'Plaza y reloj', text: 'Estoy en una plaza peatonal amplia. Veo un edificio claro con un reloj en lo alto y varias calles que salen de la plaza.' },
  { label: 'Soportales y estatua', text: 'Estoy en una plaza rodeada de edificios rojizos con soportales. En el centro hay una estatua de una persona a caballo.' },
  { label: 'Parque y estanque', text: 'Estoy en un parque y delante de mí hay un estanque. Al otro lado veo un monumento grande rodeado de columnas.' },
];

const state = {
  page: 'explore',
  mobileView: 'description',
  text: applicationMode ? '' : examples[0].text,
  language: 'es',
  topK: 10,
  galleryIds: ['madrid-50m'],
  processingMode: 'no_llm',
  capabilities: { status: 'loading', data: null, error: null },
  request: { status: 'idle', error: null, requestId: null, response: null },
  pipeline: null,
  results: [],
  selected: '',
  hasRun: false,
  last: null,
  mapView: null,
  mapMode: '2d',
  showGrid: applicationMode,
  showBuildings: true,
  mapAssets: {
    renderer: 'loading',
    basemap: 'loading',
    cells: 'loading',
    buildings3dAvailable: false,
    missingCellCount: 0,
    message: 'Comprobando recursos cartográficos locales…',
  },
  openSelect: '',
  dialogue: { catalogue: null, variants:null, mode: 'official', policyId:'legacy-official-v1', queryId: 'H27', variantQueryId:'H27', length:'short', session: null, answer: '', answerKind: 'free_text', status: 'idle', error: null },
  freetext:{catalogue:null,pilot:null,selectedPolicy:applicationMode?APPLICATION_FREETEXT_POLICY:OPERATIONAL_FREETEXT_POLICY,selectedVariant:'H27-medium',session:null,answer:'',selectedStage:'E0',status:'idle',error:null,progress:null,events:[],streamState:'idle',panelCollapsed:false,chatPinned:true,dialogueOpen:false,rankingOpen:false},
};

let toastTimer;
let activeController = null;
let activeProgressStream = null;
let activeFreeTextEventSource = null;
let freeTextReconnectTimer = null;
let freeTextStreamGeneration = 0;
let operationModalReturnFocus = null;
let pipelineClockTimer = null;
let mapHandle = null;
let mapMountPromise = null;
let mapMountGeneration = 0;
const requestGuard = createRequestGuard();
let history = [];

try {
  const stored = JSON.parse(localStorage.getItem('atlas-history') || '[]');
  history = Array.isArray(stored) ? stored.filter(item =>
    item?.mode === 'real' && typeof item.text === 'string' && item.text.length <= OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH &&
    typeof item.date === 'string' && Array.isArray(item.galleryIds) && item.galleryIds.length > 0 &&
    item.galleryIds.every(id => typeof id === 'string') && item.topK === 10 && ['no_llm', 'with_llm'].includes(item.processingMode)
  ).slice(0, 12) : [];
} catch { /* La aplicación también funciona sin almacenamiento local. */ }

function toast(message) {
  const element = $('#toast');
  if (!element) return;
  element.textContent = message;
  element.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove('show'), 3600);
}

function persist() {
  try { localStorage.setItem('atlas-history', JSON.stringify(history)); }
  catch { toast('El historial solo estará disponible durante esta sesión.'); }
}

function destroyMap() {
  mapMountGeneration += 1;
  mapMountPromise = null;
  mapHandle?.destroy();
  mapHandle = null;
}

function currentMapState() {
  return {
    retrievals: state.results,
    selectedKey: state.selected,
    galleryId: state.galleryIds[0],
    mode: state.mapMode,
    gridVisible: state.showGrid,
    buildingsVisible: state.showBuildings,
  };
}

function currentReadiness(){const policy=state.freetext.catalogue?.policies?.find(row=>row.policy_id===state.freetext.selectedPolicy);return deriveReadiness({capabilitiesStatus:state.capabilities.status,policy,mapAssets:state.mapAssets,sessionStatus:normalizeFreeTextStatus(state.freetext.session?.status)});}

function updateMapStatus(status) {
  state.mapAssets = status;
  const readiness=currentReadiness(),heading=$('.page-heading');if(heading){heading.dataset.frontendReady=String(readiness.frontendReady);heading.dataset.mapReady=String(readiness.mapReady);heading.dataset.searchReady=String(readiness.searchReady);heading.dataset.dialogueUiReady=String(readiness.dialogueUiReady);heading.dataset.realInferencePending=String(readiness.realInferencePending);}
  const mapElement = $('#results-map');
  if (mapElement) {
    mapElement.dataset.mapBasemap = status.basemap || 'unknown';
    mapElement.dataset.mapCells = status.cells || 'unknown';
    mapElement.dataset.mapRenderer = status.renderer || 'unknown';
  }
  const label = $('#map-data-status');
  if (label) {
    label.textContent = status.message || 'Estado cartográfico no disponible.';
    label.dataset.state = status.basemap === 'ready' && status.cells === 'ready' ? 'ready' : 'partial';
    label.title = status.detail || '';
  }
  const mode3d = document.querySelector('[data-map-action="mode-3d"]');
  if (mode3d) mode3d.disabled = !status.buildings3dAvailable;
  const buildings = document.querySelector('[data-map-action="buildings"]');
  if (buildings) buildings.disabled = !status.buildings3dAvailable;
  const grid = document.querySelector('[data-map-action="grid"]');
  if (grid) grid.disabled = status.cells !== 'ready';
  const cellLegend = document.querySelector('.cell-legend');
  if (cellLegend) cellLegend.hidden = status.cells !== 'ready';
  const footnote = $('#results-footnote-text');
  if (footnote) {
    footnote.textContent = status.cells === 'ready'
      ? 'Se usan polígonos canónicos de las celdas; el centro no confirma la posición del observador. La similitud coseno no es una probabilidad.'
      : 'Sin geometría canónica disponible, el mapa no dibuja celdas aproximadas. La lista conserva los centros y el ranking; la similitud coseno no es una probabilidad.';
  }
}

function selectCandidate(key, { flyTo = false } = {}) {
  const candidate = allCandidates().find(item => item.key === key);
  if (!candidate) return;
  state.selected = key;
  if (flyTo) mapHandle?.flyTo(candidate);
  render();
}

function cancelSearch() {
  requestGuard.cancel();
  activeController?.abort();
  activeController = null;
  activeProgressStream?.close();
  activeProgressStream = null;
  if (state.pipeline) state.pipeline = cancelPipeline(state.pipeline);
  stopPipelineClock();
  state.request = { status: 'cancelled', error: null, requestId: null, response: null };
}

function clearResults() {
  cancelSearch();
  state.request = { status: 'idle', error: null, requestId: null, response: null };
  state.pipeline = null;
  state.results = [];
  state.selected = '';
  state.hasRun = false;
  state.last = null;
  state.mobileView = 'description';
  state.mapView = null;
  state.openSelect = '';
}

function stopFreeTextEvents() {
  freeTextStreamGeneration += 1;
  state.freetext.cpuProgress = null;
  clearTimeout(freeTextReconnectTimer);
  freeTextReconnectTimer = null;
  activeFreeTextEventSource?.close();
  activeFreeTextEventSource = null;
}

function safeLocalStorage(action, key, value) {
  try {
    if (action === 'set') { localStorage.setItem(key, value); return true; }
    else if (action === 'remove') {
      const session=state.freetext.session;
      if(key===applicationPendingOperationKey&&session){let pointer=null;try{pointer=validateRecoveryPointer(JSON.parse(localStorage.getItem(recoveryStorageKey(session.policy_id))||'null'));}catch{return false;}if(pointer?.session_id!==session.session_id)return false;}
      localStorage.removeItem(key);return true;
    }
    else return localStorage.getItem(key);
  } catch {
    toast('La sesión continúa, pero este navegador no puede guardar su recuperación local.');
    if(action==='set'&&key===applicationPendingOperationKey){state.freetext.status='error';state.freetext.error={code:'LOCAL_RECOVERY_UNAVAILABLE',message:'No se puede iniciar: el navegador no permite guardar una operación recuperable.'};queueMicrotask(render);throw new TypeError(state.freetext.error.message);}
    return action === 'get' ? null : false;
  }
}

function resetFreeTextSession() {
  const session = state.freetext.session;
  if (session && ['pending', 'running', 'waiting_authorization', 'waiting_user'].includes(normalizeFreeTextStatus(session.status))) return;
  stopFreeTextEvents();
  safeLocalStorage('remove', applicationPendingOperationKey);
  if (session?.policy_id) safeLocalStorage('remove', recoveryStorageKey(session.policy_id));
  state.freetext = { ...state.freetext, session: null, answer: '', selectedStage: 'E0', status: 'idle', error: null, progress: null, events: [], streamState: 'idle', panelCollapsed: false, dialogueOpen: false, rankingOpen: false };
  clearResults();
  render();
  queueMicrotask(() => $('#description')?.focus());
}

function shell() {
  document.documentElement.dataset.atlasBuild=applicationBuildId;
  $('#app').innerHTML = `<div class="app-body">
    <a class="skip-link" href="#main">Saltar al contenido principal</a>
    <header class="header"><a class="wordmark" href="#explore" aria-label="Inicio">${icon('compass', 27)}<span>Geolocalización textual</span></a><nav class="top-nav" aria-label="Vistas"><button data-page="explore" class="active">Explorar</button><button data-page="history">Historial</button></nav><div class="header-right"><small class="build-id" title="Versión del frontend">${applicationBuildId}</small><span class="service-badge state-checking"><i></i><span>Comprobando servicio</span></span><button class="icon-button" data-action="help" aria-label="Ayuda">${icon('info')}</button></div></header>
    <main id="main" tabindex="-1"></main>
    <footer class="footer"><span>Geolocalización textual <span class="footer-dot">/</span> Madrid</span><span>TFG <span class="footer-dot">/</span> Scores no calibrados</span></footer>
  </div><dialog id="modal" aria-labelledby="modal-title"></dialog><dialog id="dialogue-modal" class="dialogue-modal" aria-labelledby="freetext-heading"></dialog><dialog id="operation-modal" class="operation-modal" aria-labelledby="operation-title" aria-describedby="operation-message"></dialog>`;
  $('#app').addEventListener('click', handleClick);
  $('#modal').addEventListener('click', event => { if (event.target === $('#modal')) $('#modal').close(); });
  $('#operation-modal').addEventListener('cancel',event=>event.preventDefault());
  $('#dialogue-modal').addEventListener('cancel',event=>{event.preventDefault();state.freetext.dialogueOpen=false;render();});
  $('#operation-modal').addEventListener('close',()=>setTimeout(()=>{const preferred=typeof operationModalReturnFocus==='string'?document.querySelector(operationModalReturnFocus):operationModalReturnFocus,target=preferred?.isConnected&&!preferred.disabled?preferred:document.querySelector('#freetext-answer:not([disabled]),[data-action="new-freetext-search"]:not([disabled])')||$('#main');target?.focus({preventScroll:true});operationModalReturnFocus=null;},0));
  document.addEventListener('click', event => {
    if (state.openSelect && !event.target.closest('.custom-select')) {
      state.openSelect = '';
      render();
    }
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && state.openSelect) {
      const id = state.openSelect;
      state.openSelect = '';
      render();
      queueMicrotask(() => document.querySelector(`[data-dropdown="${id}"]`)?.focus());
    }
  });
  window.addEventListener('hashchange', () => {
    const page = location.hash.slice(1);
    if (['explore', 'history'].includes(page)) navigate(page);
  });
  window.addEventListener('resize', () => mapHandle?.resize());
  render();
  loadCapabilities();
  if(!applicationMode)loadDialogueCatalogue();
  loadFreeTextPilot();
}

function enhanceApplicationPanel() {
  if (!applicationMode) return;
  document.body.classList.add('app-mode');
  const panel = $('.freetext-panel');
  const searchPanel = $('.search-panel');
  const dialogueModal=$('#dialogue-modal');
  if(searchPanel&&!state.freetext.session&&state.freetext.catalogue?.policies.some(row=>row.historical_replay_available===true)){
    searchPanel.insertAdjacentHTML('beforeend',`<button type="button" class="secondary full-width" data-action="open-historical-replay" ${state.freetext.status==='loading'?'disabled':''}>Reproducir caso histórico H27 (sin inferencia)</button>`);
  }
  if(dialogueModal)dialogueModal.replaceChildren();
  if(panel&&dialogueModal&&state.freetext.dialogueOpen){panel.querySelector('.freetext-header')?.insertAdjacentHTML('beforeend',`<button type="button" class="icon-button dialogue-close" data-action="close-dialogue" aria-label="Cerrar DialogueVPR">${icon('close')}</button>`);dialogueModal.append(panel);}
   else if(panel&&state.freetext.session&&!['waiting_authorization','waiting_review'].includes(normalizeFreeTextStatus(state.freetext.session.status))&&!(state.freetext.session.supervised&&['pending','failed'].includes(state.freetext.session.status)))panel.remove();
  else if(panel&&searchPanel)searchPanel.append(panel);
  if (!panel) return;
  const sourceText=panel.querySelector('.freetext-source p');if(sourceText&&state.freetext.session?.description_es)sourceText.textContent=state.freetext.session.description_es;
  panel.classList.toggle('is-collapsed', state.freetext.panelCollapsed);
  const header = panel.querySelector('.freetext-header');
  if (header) header.insertAdjacentHTML('beforeend', `<button type="button" class="panel-toggle" data-action="toggle-dialogue" aria-expanded="${!state.freetext.panelCollapsed}">${state.freetext.panelCollapsed ? 'Abrir diálogo' : 'Minimizar'}</button>`);
  if (state.freetext.error) {
    panel.insertAdjacentHTML('afterbegin', `<div class="service-state error freetext-error" role="alert"><strong>No se pudo actualizar la sesión</strong><span>${escapeHtml(state.freetext.error.message || 'Error de sesión.')}</span>${state.freetext.error.requestId ? `<small>Referencia: ${escapeHtml(state.freetext.error.requestId)}</small>` : ''}</div>`);
  }
   const status = normalizeFreeTextStatus(state.freetext.session?.status);
   const iterativeSession=state.freetext.session?.policy_id===DQ_ITERATIVE_POLICY?state.freetext.session:null;
   if(iterativeSession){
     const modes={cpu_fixture:'Simulación CPU · sin inferencia real',prepare_only:'Preparación · sin inferencia',real:'Ejecución real',historical_replay:'Reproducción histórica · sin inferencia nueva'};
     const source=panel.querySelector('.freetext-source');
     if(source){
       source.querySelector('strong').textContent='Descripción original';
       source.querySelector('small').textContent=modes[iterativeSession.execution_mode]||'Modo de ejecución no confirmado';
       const latest=iterativeSession.stage_snapshots.at(-1);
       source.insertAdjacentHTML('afterend',`<details class="freetext-source freetext-accumulated" ${status==='completed'?'open':''}><summary>Descripción acumulada</summary><p style="white-space: pre-wrap">${escapeHtml(iterativeSession.accumulated_description_es??iterativeSession.description_es)}</p>${latest?`<small>${escapeHtml(latest.stage)} · Top-10 de ${latest.candidate_count} candidatos · <abbr title="${escapeHtml(latest.ranking_sha256||'')}">hash del ranking</abbr></small>`:''}</details>`);
     }
   }
   if(iterativeSession)panel.insertAdjacentHTML('beforeend',dqEvidenceMarkup(iterativeSession,apiBaseUrl,escapeHtml));
   if(status==='failed'){
    const failedEvent=[...state.freetext.events].reverse().find(row=>row.state==='failed'&&/^E[0-3]_(qwen|crosstext2loc)$/.test(row.stage||'')),component=failedEvent?.stage?.endsWith('_qwen')?'qwen':failedEvent?.stage?.endsWith('_crosstext2loc')?'ct2l':null,title=component==='qwen'?'La reformulación automática no pudo completarse.':component==='ct2l'?'No se pudo actualizar el ranking.':'La sesión terminó con un error.',hasRanking=Boolean(state.freetext.session?.stage_snapshots?.length),retained=hasRanking?' Se conserva el último ranking válido.':'';const message=component==='qwen'?`Qwen no completó esta etapa. No se reenvía automáticamente.${retained}`:component==='ct2l'?`CrossText2Loc no completó esta etapa.${retained}`:`No se reenvía automáticamente ninguna operación.${retained}`;panel.insertAdjacentHTML('beforeend',`<div class="session-outcome outcome-failed" role="alert"><strong>${escapeHtml(title)}</strong><p>${escapeHtml(message)}</p></div>`);
  }else if(status==='unknown'&&state.freetext.session)panel.insertAdjacentHTML('beforeend','<div class="session-outcome outcome-unknown" role="status"><strong>No se pudo confirmar el estado.</strong><p>No se considera completada la operación y no se reenvía automáticamente.</p></div>');
  else if(status==='completed'){const outcome=freeTextStopPresentation(state.freetext.session?.stop_reason);panel.insertAdjacentHTML('beforeend',`<div class="session-outcome outcome-completed" role="status"><strong>${escapeHtml(outcome.title)}</strong><p>${escapeHtml(outcome.message)}</p></div>`);}
  const question=state.freetext.session?.current_question,maximum=state.freetext.session?.maximum_questions||state.freetext.catalogue?.policies?.find(row=>row.policy_id===state.freetext.selectedPolicy)?.maximum_questions;if(question){const progress=panel.querySelector('.freetext-progress strong');if(progress)progress.textContent=`Pregunta ${question.turn_index}${maximum?` de ${maximum}`:''}`;}
   const iterative=Boolean(iterativeSession)||state.freetext.selectedPolicy===DQ_ITERATIVE_POLICY;
     const reviewStage={AWAITING_DQ_AUTHORIZATION:'Ranking disponible · DQ-Pilot pendiente de autorización.',AWAITING_PANEL_REVIEW:'Panel Mapillary pendiente de revisión independiente.',AWAITING_QUESTION_REVIEW:'Pregunta visual pendiente de revisión perceptual.',AWAITING_TRANSLATION:'Falta una traducción ES para esta pregunta.',AWAITING_TRANSLATION_REVIEW:'Traducción pendiente de tu revisión.'};
   const cpuLabel={MODEL_LOADING:'Verificando y cargando DQ-Pilot en CPU…',PROCESSING:'Procesando imágenes en CPU…',GENERATING:'Generando la pregunta en CPU…',RELEASING:'Cerrando y verificando el resultado…'}[state.freetext.cpuProgress];
   const visualMessage=status==='waiting_review'?reviewStage[iterativeSession?.controller_state]||'Revisión pendiente.':question?'Pregunta visual disponible en español.':['pending','running'].includes(status)?cpuLabel||'Procesando la ronda actual…':status==='completed'?'Diálogo finalizado.':status==='failed'?'No se completó la ronda.':'Sin una pregunta disponible.';
   const progress=panel.querySelector('.freetext-progress');if(progress)progress.insertAdjacentHTML('afterend',iterative?`<div class="freetext-visual-status" data-state="${escapeHtml(status)}"><strong>DialogueVPR · DQ-Pilot</strong><span>${escapeHtml(visualMessage)}</span><small>Raw y razonamiento interno nunca se muestran.</small></div>`:'<div class="freetext-visual-status" data-state="pending-authorization"><strong>DialogueVPR visual</strong><span>Preparado offline · pendiente de autorización GPU y perfil nuevo</span><small>El perfil activo no usa Mapillary ni Qwen3-VL para formular esta pregunta.</small></div>');
   const answerForm=panel.querySelector('#freetext-answer-form');if(answerForm&&question&&status==='waiting_user'&&!iterativeSession?.historical_replay){answerForm.insertAdjacentHTML('beforebegin','<div class="freetext-quick-actions" aria-label="Respuestas rápidas"><button type="button" data-freetext-quick="unknown">No lo sé</button><button type="button" data-freetext-quick="unobservable">No puedo verlo</button><button type="button" data-freetext-quick="stop">Escribir que quiero terminar</button></div>');if(iterative)answerForm.insertAdjacentHTML('beforeend','<button type="button" class="secondary" data-action="stop-dq-dialogue">Detener diálogo</button>');}
   if(status==='waiting_authorization'&&state.freetext.session)panel.insertAdjacentHTML('beforeend',`<div class="session-outcome" role="status"><strong>Sesión preparada · espera autorización Qwen E0</strong><p>No se ha ejecutado ningún modelo ni ranking.</p><small>Session ID: <code>${escapeHtml(state.freetext.session.session_id)}</code></small><small>GPU usada: no · ranking disponible: no</small><button type="button" class="secondary full-width" data-action="cancel-prepared-session">Cancelar sesión y empezar de nuevo</button></div>`);
    if(status==='pending'&&iterativeSession?.supervised){const component=iterativeSession.current_stage?.split('_')[0],label={CT2L:'Interpretación guardada · CT2L pendiente',DQ:'Solicitud oficial DQ-Pilot preparada · espera autorización y terminal',TRANSLATION:'Traducción Qwen preparada · espera autorización y terminal'}[component]||'Esperando el resultado supervisado de Qwen';panel.insertAdjacentHTML('beforeend',`<div class="session-outcome" role="status"><strong>${escapeHtml(label)}</strong><p>La API no inicia modelos automáticamente.</p></div>`);}
  const translationReview=state.freetext.session?.pending_translation_review;
  if(translationReview){
    const native=translationReview.translator?.origin==='native_es_verified';
    panel.insertAdjacentHTML('beforeend',`<section class="pilot-translation-review" aria-labelledby="pilot-translation-heading"><span class="section-label">${native?'IDENTIDAD DE IDIOMA':'PILOT_TRANSLATION_UNVALIDATED'}</span><h4 id="pilot-translation-heading">${native?'Confirma que la pregunta original ya está en español':'Revisa esta traducción concreta'}</h4><p><strong>${native?'Pregunta nativa, sin cambios':'Original EN'}</strong><br>${escapeHtml(translationReview.source_question_en)}</p>${native?'':`<p><strong>Traducción ES</strong><br>${escapeHtml(translationReview.translated_question_es)}</p>`}<small>${escapeHtml(translationReview.translator?.translator_id||'Qwen3-8B')} · origen ${escapeHtml(translationReview.source_question_sha256)}${native?'':` · traducción ${escapeHtml(translationReview.translated_question_sha256)}`}</small><label>Declaración ${native?'(necesaria si rechazas o dejas sin resolver)':'para esta pregunta'}<textarea id="pilot-translation-declaration" maxlength="1000"></textarea></label><div class="pilot-translation-actions"><button type="button" data-pilot-translation="accept_for_this_technical_pilot">${native?'Confirmo que está en español y quiero responder':'Aceptar solo para este piloto'}</button><button type="button" class="secondary" data-pilot-translation="reject">Rechazar</button><button type="button" class="secondary" data-pilot-translation="unresolved">No resuelto</button></div><p class="small muted">${native?'Confirmar habilita la respuesta, pero no envía ninguna ni ejecuta modelos.':'No valida formalmente el traductor ni continúa automáticamente sin tu decisión.'}</p></section>`);
  }
  const stageTabs=panel.querySelector('.stage-tabs');if(stageTabs)stageTabs.insertAdjacentHTML('beforebegin','<div class="freetext-ranking-history"><strong>Historial de rankings de esta sesión</strong><small>Los cambios de posición no demuestran mejora geográfica.</small></div>');
  const finalVisual = iterativeSession?.stage_snapshots.at(-1)?.visual_postprocessing;
  if (finalVisual?.contract_version === 'atlas-final-visual-ranking-v1') {
    panel.insertAdjacentHTML('beforeend', `<div class="session-outcome" role="status"><strong>${escapeHtml(finalVisualLabel(finalVisual))}</strong>${finalVisual.reason === 'no_visual_result' ? '<button type="button" class="secondary full-width" data-action="retry-freetext-recovery">Actualizar resultado visual</button>' : ''}</div>`);
  }
  if (['completed', 'failed', 'unknown'].includes(status)) panel.insertAdjacentHTML('beforeend', '<button type="button" class="primary full-width new-search-button" data-action="new-freetext-search">Nueva búsqueda</button>');
  if(state.freetext.error&&!['pending','running'].includes(status))panel.insertAdjacentHTML('beforeend','<button type="button" class="secondary full-width" data-action="retry-freetext-recovery">Reintentar estado sin repetir operación</button>');
  const chat=panel.querySelector('.freetext-chat');if(chat){chat.addEventListener('scroll',()=>{state.freetext.chatPinned=chat.scrollHeight-chat.scrollTop-chat.clientHeight<48;},{passive:true});if(state.freetext.chatPinned)queueMicrotask(()=>chat.scrollTo({top:chat.scrollHeight,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));}
  if(dialogueModal){if(state.freetext.dialogueOpen&&!dialogueModal.open)dialogueModal.showModal();else if(!state.freetext.dialogueOpen&&dialogueModal.open)dialogueModal.close();}
}

 function operationPresentation(){
   if(state.freetext.session?.supervised||state.freetext.session?.historical_replay)return {active:false};
   const ft=state.freetext,session=ft.session,status=normalizeFreeTextStatus(session?.status||(ft.status==='loading'?'running':'unknown')),last=ft.events.at(-1),stage=last?.stage||ft.progress?.stage_id||'session',component=stage?.includes('_qwen')?'qwen':stage?.includes('_crosstext2loc')?'crosstext2loc':null,eventState=last?.state||ft.progress?.state||'pending',iteration=/^E[0-3]/.exec(stage)?.[0]||session?.final_stage||'E0',iterationEvents=ft.events.filter(row=>row.stage===`${iteration}_qwen`||row.stage===`${iteration}_crosstext2loc`),qwenDone=iterationEvents.some(row=>row.stage===`${iteration}_qwen`&&row.state==='completed'),ct2lDone=iterationEvents.some(row=>row.stage===`${iteration}_crosstext2loc`&&row.state==='completed'),boundary=isFreeTextSessionBoundaryEvent(last),persisting=ct2lDone&&!boundary,active=!boundary&&(['pending','running'].includes(status)||ft.status==='loading'&&['pending','running'].includes(eventState));const title=component==='qwen'&&eventState==='running'?'Analizando tu descripción…':component==='crosstext2loc'&&eventState==='running'?'Buscando ubicaciones candidatas…':persisting?'Guardando el nuevo ranking…':'Preparando la siguiente etapa…',connection={connected:'Conexión de progreso activa',reconciling:'Verificando el estado persistido…',disconnected:'Reconectando al estado persistido…',unavailable:'Progreso SSE no disponible; verificando por estado',unknown:'Estado de conexión no confirmado',idle:'Preparando conexión de progreso'}[ft.streamState]||'Verificando conexión de progreso…';return{active,title,message:last?.message||ft.progress?.message||'La operación ha sido recibida y se procesa de forma secuencial.',iteration,component,eventState,qwenDone,ct2lDone,persisting,connection};}
function syncOperationModal(){if(!applicationMode)return;const dialog=$('#operation-modal');if(!dialog)return;const view=operationPresentation();if(view.active){dialog.innerHTML=`<div class="operation-card" role="document"><div class="operation-orbit" aria-hidden="true"><span></span></div><div class="operation-copy"><span class="section-label">DIALOGUEVPR · ${escapeHtml(view.iteration)}</span><h2 id="operation-title">${escapeHtml(view.title)}</h2><p id="operation-message" role="status" aria-live="polite">${escapeHtml(view.message)}</p><div class="operation-track" aria-hidden="true"><i></i></div><ol class="operation-stages" aria-label="Etapas reales de la iteración"><li class="${view.component==='qwen'&&view.eventState==='running'?'active':view.qwenDone?'done':''}"><span>1</span>Qwen3-8B</li><li class="${view.component==='crosstext2loc'&&view.eventState==='running'?'active':view.ct2lDone?'done':''}"><span>2</span>CrossText2Loc</li><li class="${view.persisting?'active':''}"><span>3</span>Persistencia</li></ol><small>${escapeHtml(view.connection)} · la sesión continúa y puede recuperarse tras recargar</small></div></div>`;if(!dialog.open){if(!operationModalReturnFocus&&document.activeElement!==document.body&&document.activeElement!==document.documentElement)operationModalReturnFocus=document.activeElement;dialog.showModal();}}else if(dialog.open)dialog.close();}

function navigate(page) {
  state.page = page;
  if (location.hash !== `#${page}`) window.history.replaceState(null, '', `#${page}`);
  render();
  window.scrollTo(0, 0);
}

function render() {
  const previousMapElement = $('#results-map');
  const previousChat = $('.freetext-chat');
  if (previousChat) state.freetext.chatPinned = previousChat.scrollHeight-previousChat.scrollTop-previousChat.clientHeight < 48;
  const preserveMapElement = state.page === 'explore' && Boolean(previousMapElement) && Boolean(mapHandle || mapMountPromise);
  if (state.page !== 'explore') destroyMap();
  document.querySelectorAll('[data-page]').forEach(element => {
    element.classList.toggle('active', element.dataset.page === state.page);
    if (element.dataset.page === state.page) element.setAttribute('aria-current', 'page');
    else element.removeAttribute('aria-current');
  });
  $('#main').innerHTML = state.page === 'explore' ? explorePage() : historyPage();
  if (state.page !== 'explore') return;
  const descriptionInput=$('#description');
  if(descriptionInput){descriptionInput.maxLength=OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH;descriptionInput.minLength=3;descriptionInput.required=true;}
  const descriptionCounter=$('#char-count');
  if(descriptionCounter)descriptionCounter.textContent=`${state.text.length.toLocaleString('es-ES')} / ${OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH.toLocaleString('es-ES')}`;
  const adaptiveModeOption=document.querySelector('#dialogue-mode option[value="exploratory"]');
  if(adaptiveModeOption&&!(state.dialogue.catalogue?.adaptive_sessions||[]).length){adaptiveModeOption.disabled=true;adaptiveModeOption.textContent='Experimental adaptativa · cerrada';}
  const mode=$('#dialogue-mode');
  if(mode&&!mode.querySelector('option[value="freetext"]')){const option=document.createElement('option');option.value='freetext';option.textContent='DialogueVPR — FreeText v1 · pendiente';option.disabled=true;mode.append(option);}

  const nextMapElement = $('#results-map');
  if (preserveMapElement && nextMapElement && nextMapElement !== previousMapElement) {
    nextMapElement.replaceWith(previousMapElement);
    mapHandle?.update(currentMapState());
    requestAnimationFrame(() => mapHandle?.resize());
  }
  $('#description')?.addEventListener('input', event => {
    state.text = event.target.value;
    $('#char-count').textContent = `${state.text.length.toLocaleString('es-ES')} / ${OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH.toLocaleString('es-ES')}`;
    $('#form-error').textContent = '';
    if(applicationMode){
      const submit=$('#search-form button[type="submit"]');
      if(submit)submit.disabled=state.freetext.status==='loading'||!!state.freetext.session||state.capabilities.status!=='ready'||state.text.trim().length<3;
    }
  });
  $('#search-form')?.addEventListener('submit', event => { event.preventDefault();if(applicationMode)operationModalReturnFocus='#search-form button[type="submit"]';applicationMode?(currentReadiness().searchReady?startFreeTextSession():prepareFreeTextSession()):runSearch(); });
  $('#dialogue-form')?.addEventListener('submit', event => { event.preventDefault(); startDialogueSession(); });
  $('#dialogue-answer-form')?.addEventListener('submit', event => { event.preventDefault(); submitDialogueAnswer(); });
  $('#dialogue-query')?.addEventListener('change', event => { state.dialogue.queryId=event.target.value;if(state.dialogue.mode==='exploratory'){const row=state.dialogue.catalogue?.adaptive_sessions?.find(item=>item.experimental_query_id===event.target.value);if(row?.policy_id)state.dialogue.policyId=row.policy_id;}state.dialogue.session=null;state.dialogue.error=null;render(); });
  $('#dialogue-mode')?.addEventListener('change', event => { state.dialogue.mode=event.target.value;const rows=event.target.value==='official'?state.dialogue.catalogue?.queries:state.dialogue.catalogue?.adaptive_sessions;const next=rows?.find(row=>event.target.value==='official'?!row.completed:row.authorization_status!=='consumed');state.dialogue.queryId=next?.[event.target.value==='official'?'query_id':'experimental_query_id']||'';state.dialogue.policyId=event.target.value==='official'?'legacy-official-v1':next?.policy_id||'post-final-answer-retrieval-v1';state.dialogue.session=null;render(); });
  $('#dialogue-variant-query')?.addEventListener('change',event=>{state.dialogue.variantQueryId=event.target.value;render();});
  $('#dialogue-length')?.addEventListener('change',event=>{state.dialogue.length=event.target.value;render();});
  renderDialogueVariantPanel();
  $('#dialogue-answer')?.addEventListener('input', event => { state.dialogue.answer=event.target.value; });
  $('#dialogue-answer-kind')?.addEventListener('change', event => { state.dialogue.answerKind=event.target.value; });
  $('#freetext-start')?.addEventListener('click',event=>{event.preventDefault();startFreeTextSession();});
  $('#freetext-answer-form')?.addEventListener('submit',event=>{event.preventDefault();operationModalReturnFocus='#freetext-answer';submitFreeTextAnswer();});
  $('#freetext-answer')?.addEventListener('input',event=>{state.freetext.answer=event.target.value;event.target.style.height='auto';event.target.style.height=`${Math.min(event.target.scrollHeight,180)}px`;const submit=$('#freetext-answer-form button[type="submit"]');if(submit)submit.disabled=state.freetext.status==='loading'||!state.freetext.answer.trim();});
  $('#freetext-answer')?.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();if(state.freetext.answer.trim()&&state.freetext.status!=='loading')$('#freetext-answer-form')?.requestSubmit();}});
  $('#freetext-policy')?.addEventListener('change',event=>{state.freetext.selectedPolicy=event.target.value;state.freetext.session=null;state.freetext.events=[];recoverFreeTextSession(event.target.value);render();});
  $('#freetext-variant')?.addEventListener('change',event=>{state.freetext.selectedVariant=event.target.value;render();});
  if(applicationMode){
    const selectedPolicy=state.freetext.catalogue?.policies?.find(item=>item.policy_id===state.freetext.selectedPolicy),readiness=currentReadiness();const badge=$('.service-badge');if(badge){badge.className=`service-badge ${state.capabilities.status==='loading'?'state-checking':readiness.apiReady?'state-ready':'state-error'}`;badge.querySelector('span').textContent=state.capabilities.status==='loading'?'Comprobando servicio':readiness.apiReady?'Aplicación disponible':'Backend no disponible';}
    $('#gallery')?.closest('.select-field')?.remove();
    $('#processing')?.closest('.select-field')?.remove();
    $('#freetext-start')?.remove();
    const note=$('#search-form .unknown-note');if(note)note.textContent='Qwen en_cartographic y CrossText2Loc se ejecutan secuencialmente. Después podrás responder hasta tres preguntas.';
     const busy=state.freetext.status==='loading',hasSession=Boolean(state.freetext.session),blocked=!readiness.searchReady;const button=$('#search-form button[type="submit"]');if(button){button.disabled=busy||hasSession||state.capabilities.status!=='ready'||state.text.trim().length<3;button.innerHTML=busy?'<span class="spinner"></span> Guardando sesión…':hasSession?'Sesión abierta':blocked?'Preparar sesión para autorización':readiness.fixtureReady?'Iniciar simulación CPU':`${icon('search',18)} Iniciar geolocalización ${icon('arrow',18)}`;}const form=$('#search-form');if(blocked&&selectedPolicy?.policy_id===DQ_ITERATIVE_POLICY&&form&&!form.querySelector('.dq-blockers'))form.insertAdjacentHTML('beforeend','<div class="service-state dq-blockers" role="status"><strong>Interfaz DialogueVPR preparada</strong><span>Puedes guardar tu descripción y recuperar la sesión. Los modelos solo se ejecutarán tras sus autorizaciones específicas.</span></div>');const input=$('#description');if(input)input.disabled=busy||hasSession;document.querySelectorAll('.example-chip').forEach(chip=>{chip.disabled=busy||hasSession;});enhanceApplicationPanel();syncOperationModal();
  }
  document.querySelectorAll('[data-freetext-stage]').forEach(button=>button.addEventListener('click',()=>selectFreeTextStage(button.dataset.freetextStage)));
  document.querySelectorAll('.select-trigger').forEach(trigger => trigger.addEventListener('keydown', handleSelectKeydown));
  document.querySelectorAll('.select-menu [role="option"]').forEach(option => option.addEventListener('keydown', handleOptionKeydown));
  updateMapStatus(state.mapAssets);

  const mapIsVisible = state.mobileView === 'results' || !window.matchMedia('(max-width: 720px)').matches;
  if ($('#results-map') && state.capabilities.data?.search_area && mapIsVisible && !mapHandle && !mapMountPromise) {
    void mountMap();
  }
}

async function loadCapabilities() {
  const epoch = requestGuard.next();
  state.capabilities = { status: 'loading', data: null, error: null };
  render();
  try {
    const data = await getCapabilities({ baseUrl: apiBaseUrl, timeoutMs: 12000 });
    if (!requestGuard.isCurrent(epoch)) return;
     const dialogueAvailable=data?.pipeline_progress?.stages?.some(item=>['dialoguevpr','freetext','dq_pilot'].includes(item.id)&&(item.available||item.id==='dq_pilot'));
     if ((!data?.retrievers?.some(item => item.id === 'crosstext2loc' && item.available) && !dialogueAvailable) || !Array.isArray(data.galleries) || !data.galleries.length) throw new TypeError('CrossText2Loc y DialogueVPR no están disponibles.');
    state.capabilities = { status: 'ready', data, error: null };
    const available = new Set(data.galleries.map(item => item.gallery_id));
    state.galleryIds = state.galleryIds.filter(id => available.has(id));
    if (!state.galleryIds.length) state.galleryIds = [available.has('madrid-50m') ? 'madrid-50m' : data.galleries[0].gallery_id];
    const availableModes = new Set(data.processing_modes.filter(item => item.available).map(item => item.id));
    if (!availableModes.has(state.processingMode)) state.processingMode = 'no_llm';
  } catch (error) {
    if (!requestGuard.isCurrent(epoch)) return;
    state.capabilities = { status: 'error', data: null, error: normalizeUiError(error) };
  }
  if (requestGuard.isCurrent(epoch)) render();
}

async function loadDialogueCatalogue() {
  try { const [catalogue,variants]=await Promise.all([getDialogueQueries({baseUrl:apiBaseUrl,timeoutMs:12000}),getDialogueVariants({baseUrl:apiBaseUrl,timeoutMs:12000})]);state.dialogue.catalogue=catalogue;state.dialogue.variants=validateDescriptionVariantManifest(variants);const available=catalogue.queries.find(row=>!row.completed);if(state.dialogue.mode==='official'&&!catalogue.queries.some(row=>row.query_id===state.dialogue.queryId&&!row.completed)&&available)state.dialogue.queryId=available.query_id;const adaptive=catalogue.adaptive_sessions||[];if(state.dialogue.mode==='exploratory'&&!adaptive.some(row=>row.experimental_query_id===state.dialogue.queryId))state.dialogue.queryId=adaptive[0]?.experimental_query_id||''; }
  catch { state.dialogue.catalogue={available:false,queries:[]}; }
  render();
}

async function loadFreeTextPilot(){
 try{const catalogue=validateFreeTextPolicyCatalogue(await getFreeTextPilots({baseUrl:apiBaseUrl,timeoutMs:12000}));state.freetext.catalogue=catalogue;
  const linkedSession=dqSessionFromFragment(location.hash);
  if(linkedSession){
    state.freetext.selectedPolicy=DQ_ITERATIVE_POLICY;
    const recovered=await recoverFreeTextSession(DQ_ITERATIVE_POLICY,linkedSession);
    if(applicationMode&&recovered?.visual_review&&['waiting_review','waiting_user'].includes(recovered.status))state.freetext.dialogueOpen=true;
  }else{
    let productPointer=null;const recoveryPolicies=applicationMode?[DQ_ITERATIVE_POLICY,APPLICATION_FREETEXT_POLICY]:[DQ_ITERATIVE_POLICY,OPERATIONAL_FREETEXT_POLICY];for(const policyId of recoveryPolicies){try{productPointer=validateRecoveryPointer(JSON.parse(safeLocalStorage('get',recoveryStorageKey(policyId))||'null'));if(productPointer)break;}catch{/* Puntero corrupto. */}}state.freetext.selectedPolicy=productPointer?.policy_id||selectPrimaryFreeTextPolicy(catalogue);try{state.freetext.pilot=validateFreeTextPilot(await getFreeTextPilot({baseUrl:apiBaseUrl,timeoutMs:12000}));}catch{state.freetext.pilot=null;}const recovered=await recoverFreeTextSession(state.freetext.selectedPolicy);if(applicationMode&&!recovered){const pending=safeLocalStorage('get',applicationPendingOperationKey);if(pending)try{await reconcileFreeTextAfterLostResponse(pending);safeLocalStorage('remove',applicationPendingOperationKey);}catch{/* Sigue pendiente o nunca llegó al servidor. */}}
  }}
 catch(error){state.freetext.error={message:error?.message||'FreeText no disponible.'};}
 render();
}
async function recoverFreeTextSession(policyId,linkedSession=null){
 let pointer=null;try{pointer=validateRecoveryPointer(JSON.parse(safeLocalStorage('get',recoveryStorageKey(policyId))||'null'))||policyId===HISTORICAL_FREETEXT_POLICY&&validateRecoveryPointer(JSON.parse(safeLocalStorage('get','atlas-dialogue-freetext-active-v2')||'null'));}catch{/* Puntero local corrupto: se descarta. */}
  const recoveryId=linkedSession||pointer?.session_id||(policyId===HISTORICAL_FREETEXT_POLICY?state.freetext.pilot?.session_id:null);if(!recoveryId)return null;
    try{const session=validateFreeTextSession(await getFreeTextSession(recoveryId,{baseUrl:apiBaseUrl,timeoutMs:12000}));if(state.freetext.selectedPolicy!==policyId)return null;if(session.policy_id!==policyId||session.session_id!==recoveryId)throw new TypeError('La sesión recuperada no coincide con la solicitada.');if(!linkedSession&&pointer?.query_id&&session.experimental_query_id!==pointer.query_id)throw new TypeError('Puntero FreeText divergente.');if(normalizeFreeTextStatus(session.status)==='cancelled'){if(!linkedSession)safeLocalStorage('remove',recoveryStorageKey(policyId));state.freetext.session=null;state.text='';return null;}const current=await adoptFreeTextSession(session,{reconcileEvents:true,active:()=>state.freetext.selectedPolicy===policyId});if(applicationMode&&!linkedSession)safeLocalStorage('remove',applicationPendingOperationKey);return current;}
    catch(error){if(state.freetext.selectedPolicy!==policyId)return null;if([404,410].includes(error?.status)||['FREETEXT_NOT_FOUND','FREETEXT_EXPIRED'].includes(error?.code)){if(!linkedSession)safeLocalStorage('remove',recoveryStorageKey(policyId));state.freetext.session=null;state.freetext.error={code:error.code,message:'La sesión solicitada no existe o ha caducado.'};return null;}throw error;}
}
function persistFreeTextSession(session){return safeLocalStorage('set',recoveryStorageKey(session.policy_id),JSON.stringify(recoveryPointer(session)));}
  function followsFreeTextSession(session){return ['pending','running'].includes(normalizeFreeTextStatus(session?.status))||session?.policy_id===DQ_ITERATIVE_POLICY&&(session.status==='waiting_authorization'||session.waiting_supervised_panel===true||session.waiting_supervised_translation===true);}
  function supervisedProgressEvent(row){return row?.stage==='supervised_registration'||/^E[0-3]_(crosstext2loc|translation)$/.test(row?.stage||'')&&row.state==='pending';}
 async function reconcileFreeTextEvents(session,active=()=>true){
 if(active())state.freetext.streamState='reconciling';
  try{
    const events=normalizeFreeTextEvents(await getFreeTextEvents(session.session_id,{baseUrl:apiBaseUrl,timeoutMs:5000}));
    if(!active())return session;
    let current=session;
    const latest=events.at(-1),hasNewRanking=session.policy_id===DQ_ITERATIVE_POLICY&&events.some(row=>/^E[0-3]_ranking$/.test(row.stage||'')&&!session.stage_snapshots.some(snapshot=>`${snapshot.stage}_ranking`===row.stage));
     if((isFreeTextSessionBoundaryEvent(latest)||hasNewRanking||supervisedProgressEvent(latest))&&followsFreeTextSession(current)){
      current=validateFreeTextSession(await getFreeTextSession(session.session_id,{baseUrl:apiBaseUrl,timeoutMs:12000}));
      if(!active())return session;
    }
    state.freetext.events=events;
    if(latest&&session.policy_id===DQ_ITERATIVE_POLICY)state.freetext.progress={stage_id:latest.stage,state:latest.state,message:latest.message};
    state.freetext.streamState='connected';return current;
  }
 catch(error){if(active())state.freetext.streamState=[404,405,501].includes(error?.status)?'unavailable':'disconnected';return session;}
}
async function adoptFreeTextSession(session,{reconcileEvents=false,openStream=true,active=()=>true}={}){
    if(!active())return session;let current=session;if(reconcileEvents)current=await reconcileFreeTextEvents(current,active);if(!active())return current;validateDQEvidence(current);const previous=state.freetext.session;if(applicationMode&&current.supervised&&['waiting_review','waiting_user'].includes(current.status)&&(!previous||previous.session_id!==current.session_id||previous.controller_state!==current.controller_state||previous.current_question?.question_id!==current.current_question?.question_id))state.freetext.dialogueOpen=true;state.freetext.session=current;if(typeof current.description_es==='string')state.text=current.description_es;persistFreeTextSession(current);const status=normalizeFreeTextStatus(current.status),stage=current.final_stage||current.stage_snapshots.at(-1)?.stage||'E0';if(current.supervised)state.freetext.status='ready';else state.freetext.status=['pending','running'].includes(status)?'loading':'ready';applyFreeTextStage(stage);if(openStream&&followsFreeTextSession(current))openFreeTextSessionEvents(current);return current;
}
async function syncFreeTextSession(sessionId,active,{reconcileEvents=false}={}){
  try{const current=validateFreeTextSession(await getFreeTextSession(sessionId,{baseUrl:apiBaseUrl,timeoutMs:12000}));if(!active())return;await adoptFreeTextSession(current,{reconcileEvents,active});}
  catch{if(active()){state.freetext.streamState='unknown';render();}}
}
async function refreshIterativeRanking(sessionId,active){
  try{
    const session=validateFreeTextSession(await getFreeTextSession(sessionId,{baseUrl:apiBaseUrl,timeoutMs:12000}));
    if(!active()||session.policy_id!==DQ_ITERATIVE_POLICY||!['pending','running'].includes(session.status)||session.stage_snapshots.length<=state.freetext.session.stage_snapshots.length)return;
    if(['pending','running'].includes(state.freetext.session.status))await adoptFreeTextSession(session,{openStream:false,active});
  }catch{/* La siguiente frontera SSE reconciliará la sesión persistida. */}
}
function openFreeTextSessionEvents(session){
  stopFreeTextEvents();const current=state.freetext.session?.session_id===session.session_id?state.freetext.session:session;if(!followsFreeTextSession(current)){state.freetext.status='ready';applyFreeTextStage(current.final_stage||current.stage_snapshots.at(-1)?.stage||'E0');return;}if(![OPERATIONAL_FREETEXT_POLICY,APPLICATION_FREETEXT_POLICY,DQ_ITERATIVE_POLICY].includes(session.policy_id)||typeof EventSource!=='function')return;
 const generation=freeTextStreamGeneration,sessionId=session.session_id,active=()=>generation===freeTextStreamGeneration&&state.freetext.session?.session_id===sessionId,after=state.freetext.events.at(-1)?.id;
 const source=new EventSource(freeTextEventStreamUrl(sessionId,{baseUrl:apiBaseUrl,after}));activeFreeTextEventSource=source;
 source.addEventListener('dq-progress',event=>{if(!active())return;try{const progress=JSON.parse(event.data);const stage=progress?.variant==='cpu_resident'&&['MODEL_LOADING','PROCESSING','GENERATING','RELEASING'].includes(progress.stage)?progress.stage:null;if(stage!==state.freetext.cpuProgress){state.freetext.cpuProgress=stage;render();}}catch{/* evento efímero inválido */}});
   source.addEventListener('session',event=>{if(!active()){source.close();return;}try{const row=normalizeFreeTextEvents([JSON.parse(event.data)])[0];if(!state.freetext.events.some(x=>x.id===row.id))state.freetext.events.push(row);state.freetext.progress={stage_id:row.stage,state:row.state,message:row.message};state.freetext.streamState='connected';if(isFreeTextSessionBoundaryEvent(row)||supervisedProgressEvent(row)){source.close();activeFreeTextEventSource=null;void syncFreeTextSession(sessionId,active,{reconcileEvents:true});}else{if(/^E[0-3]_ranking$/.test(row.stage||''))void refreshIterativeRanking(sessionId,active);render();}}catch{state.freetext.streamState='unknown';render();}});
 source.onerror=()=>{if(!active()){source.close();return;}state.freetext.streamState='disconnected';source.close();activeFreeTextEventSource=null;void syncFreeTextSession(sessionId,active,{reconcileEvents:true});};
}
async function reconcileFreeTextAfterLostResponse(operationId,accept=()=>true){
   const previous=state.freetext.session,pointer=validateRecoveryPointer(JSON.parse(safeLocalStorage('get',recoveryStorageKey(state.freetext.selectedPolicy))||'null'));let session;if(pointer)session=validateFreeTextSession(await getFreeTextSession(pointer.session_id,{baseUrl:apiBaseUrl,timeoutMs:12000}));else if(state.freetext.selectedPolicy===DQ_ITERATIVE_POLICY&&operationId)session=validateFreeTextSession(await getDQIterativeSessionByOperation(operationId,{baseUrl:apiBaseUrl,timeoutMs:12000}));else if(applicationMode&&operationId)session=validateFreeTextSession(await getApplicationSessionByOperation(operationId,{baseUrl:apiBaseUrl,timeoutMs:12000}));else if(state.freetext.selectedPolicy===HISTORICAL_FREETEXT_POLICY){session=await reconcilePersistedFreeText({getPilot:()=>getFreeTextPilot({baseUrl:apiBaseUrl,timeoutMs:12000}),getSession:id=>getFreeTextSession(id,{baseUrl:apiBaseUrl,timeoutMs:12000})});}else throw new TypeError('El servidor no devolvió todavía un identificador de sesión recuperable.');const answerOperation=String(operationId||'').startsWith('freetext-answer-')||String(operationId||'').startsWith('dq-iterative-answer-'),advanced=!previous||normalizeFreeTextStatus(session.status)!=='waiting_user'||session.stage_snapshots.length>previous.stage_snapshots.length||Number(session.current_question?.turn_index||0)>Number(previous.current_question?.turn_index||0);if(!accept(session)||answerOperation&&!advanced)throw new TypeError('La operación no muestra avance durable; conserva la respuesta y comprueba el estado antes de reenviar.');if(!persistFreeTextSession(session))throw new TypeError('No se pudo guardar la sesión recuperada en este navegador.');return adoptFreeTextSession(session,{reconcileEvents:true});
}
function applyFreeTextStage(stage){const session=state.freetext.session,row=session&&adaptFreeTextStage(session,stage);state.freetext.selectedStage=stage;if(row){state.results=[row];state.galleryIds=[row.galleryId];state.selected=row.results[0]?.key||'';state.hasRun=true;state.mobileView='results';}render();if(row)requestAnimationFrame(()=>mapHandle?.fitCandidates?.(row.results));if(state.freetext.dialogueOpen&&normalizeFreeTextStatus(session?.status)==='waiting_user')setTimeout(()=>$('#freetext-answer')?.focus({preventScroll:true}),0);}
function selectFreeTextStage(stage){if(state.freetext.session?.stage_snapshots.some(x=>x.stage===stage))applyFreeTextStage(stage);}
async function freeTextTransition(work,progressId){if(state.freetext.status==='loading')return;state.freetext.status='loading';state.freetext.error=null;state.freetext.progress={stage_id:'request',state:'pending'};render();const existing=state.freetext.session,isProduct=[OPERATIONAL_FREETEXT_POLICY,APPLICATION_FREETEXT_POLICY,DQ_ITERATIVE_POLICY].includes(existing?.policy_id);if(isProduct)openFreeTextSessionEvents(existing);const stream=isProduct?null:openProgressStream(progressId,{baseUrl:apiBaseUrl,onEvent:event=>{state.freetext.progress=event;render();},onDisconnect:()=>{state.freetext.streamState='disconnected';}});if(stream)await stream.ready;try{const session=validateFreeTextSession(await work());await adoptFreeTextSession(session,{reconcileEvents:true});if(applicationMode)safeLocalStorage('remove',applicationPendingOperationKey);}catch(error){if(error?.code==='UPSTREAM_RESPONSE_LOST'||error?.code==='TIMEOUT'||applicationMode&&error?.code==='NETWORK_ERROR'){try{await reconcileFreeTextAfterLostResponse(progressId);if(applicationMode)safeLocalStorage('remove',applicationPendingOperationKey);toast('La respuesta se perdió; se reconcilió la sesión sin repetir la operación.');}catch(reconcileError){state.freetext.status='error';state.freetext.error={code:'FREETEXT_RECONCILIATION_FAILED',message:'No se pudo confirmar la operación. No la reenvíes.',detail:reconcileError?.message};render();}}else{if(applicationMode)safeLocalStorage('remove',applicationPendingOperationKey);state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();}}finally{stream?.close();}}
async function startFreeTextSession(){if(state.freetext.status==='loading'||state.freetext.session)return;const pilot=state.freetext.pilot,policy=state.freetext.catalogue?.policies?.find(x=>x.policy_id===state.freetext.selectedPolicy);if(!policy)return;if(policy.policy_id===DQ_ITERATIVE_POLICY){const request=buildDQIterativeStart({description:state.text});safeLocalStorage('set',applicationPendingOperationKey,request.client_operation_id);await freeTextTransition(()=>startFreeText(request,{baseUrl:apiBaseUrl,timeoutMs:900000}),request.client_operation_id);return;}if(policy.policy_id===APPLICATION_FREETEXT_POLICY){const request=buildApplicationFreeTextStart({description:state.text});safeLocalStorage('set',applicationPendingOperationKey,request.client_operation_id);await freeTextTransition(()=>startFreeText(request,{baseUrl:apiBaseUrl,timeoutMs:900000}),request.client_operation_id);return;}if(policy.policy_id===OPERATIONAL_FREETEXT_POLICY){const request=buildOperationalFreeTextStart({description:state.text});await freeTextTransition(()=>startFreeText(request,{baseUrl:apiBaseUrl,timeoutMs:900000}),request.client_operation_id);return;}if(policy.policy_id===HISTORICAL_FREETEXT_POLICY){if(pilot?.authorization_status!=='authorized')return;await freeTextTransition(()=>startFreeText(buildFreeTextStart({queryId:pilot.experimental_query_id,description:pilot.description_es}),{baseUrl:apiBaseUrl,timeoutMs:900000}),pilot.experimental_query_id);return;}if(policy.policy_id===MEDIUM_FREETEXT_POLICY&&policy.available){await freeTextTransition(()=>startFreeText(buildFreeTextPolicyStart({policyId:policy.policy_id,variantId:state.freetext.selectedVariant}),{baseUrl:apiBaseUrl,timeoutMs:900000}),state.freetext.selectedVariant);}}
 async function prepareFreeTextSession(){if(state.freetext.status==='loading'||state.freetext.session)return;const text=state.text.trim();if(text.length<3||text.length>OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH){const error=$('#form-error');if(error)error.textContent='La descripción debe tener entre 3 y 2.400 caracteres.';return;}const request=buildDQIterativeStart({description:text});safeLocalStorage('set',applicationPendingOperationKey,request.client_operation_id);state.freetext.status='loading';state.freetext.error=null;render();try{const session=validateFreeTextSession(await prepareDQIterative(request,{baseUrl:apiBaseUrl,timeoutMs:12000}));await adoptFreeTextSession(session,{reconcileEvents:true});safeLocalStorage('remove',applicationPendingOperationKey);}catch(error){state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();}}
async function cancelPreparedSession(){const session=state.freetext.session;if(!session||normalizeFreeTextStatus(session.status)!=='waiting_authorization'||state.freetext.status==='loading')return;state.freetext.status='loading';render();try{const operationId=`cancel-session-${crypto.randomUUID()}`,cancelled=validateFreeTextSession(await cancelDQIterative(session.session_id,{client_operation_id:operationId,reason:'user_cancelled_incomplete_description'},{baseUrl:apiBaseUrl,timeoutMs:12000}));if(normalizeFreeTextStatus(cancelled.status)!=='cancelled')throw new TypeError('El backend no confirmó la cancelación.');stopFreeTextEvents();safeLocalStorage('remove',recoveryStorageKey(session.policy_id));safeLocalStorage('remove',applicationPendingOperationKey);state.freetext={...state.freetext,session:null,answer:'',selectedStage:'E0',status:'idle',error:null,progress:null,events:[],streamState:'idle',panelCollapsed:false,dialogueOpen:false,rankingOpen:false};state.text='';clearResults();render();queueMicrotask(()=>$('#description')?.focus());toast('Sesión cancelada. Puedes escribir una nueva descripción.');}catch(error){state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();}}
async function submitFreeTextAnswer({stop=false}={}){const session=state.freetext.session,status=normalizeFreeTextStatus(session?.status);if(!session||status!=='waiting_user'||state.freetext.status==='loading')return;try{const question=session.current_question,literal=stop?'Quiero terminar el diálogo.':state.freetext.answer;const request=session.policy_id===DQ_ITERATIVE_POLICY?buildDQIterativeAnswer({literal,turnIndex:question.turn_index,questionId:question.question_id,questionSha256:question.question_sha256,userRequestsStop:stop}):[OPERATIONAL_FREETEXT_POLICY,APPLICATION_FREETEXT_POLICY,DQ_ITERATIVE_POLICY].includes(session.policy_id)?buildOperationalFreeTextAnswer({literal,turnIndex:question.turn_index,questionId:question.question_id,questionSha256:question.question_sha256}):buildFreeTextAnswer(literal);state.freetext.dialogueOpen=false;await freeTextTransition(()=>stop?stopDQIterative(session.session_id,request,{baseUrl:apiBaseUrl,timeoutMs:900000}):answerFreeText(session.session_id,request,{baseUrl:apiBaseUrl,timeoutMs:900000}),request.client_operation_id||session.experimental_query_id);if(state.freetext.status!=='error')state.freetext.answer='';}catch(error){state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();}}
async function submitPilotTranslationDecision(decision){
  const session=state.freetext.session,row=session?.pending_translation_review;
  if(!row||state.freetext.status==='loading')return;
  const native=row.translator?.origin==='native_es_verified',confirmNative=native&&decision==='accept_for_this_technical_pilot';
  const note=$('#pilot-translation-declaration')?.value.trim();
  const declaration=confirmNative?`Confirmo que la pregunta original ya está en español y acepto mostrarla sin cambios.${note?` ${note}`:''}`:note;
  if(!declaration||declaration.length>1000)return toast('Escribe una declaración de hasta 1000 caracteres.');
  const operationId=`pilot-translation-${crypto.randomUUID()}`,request={decision,client_operation_id:operationId,review:{translation_sha256:row.translation_sha256,source_question_sha256:row.source_question_sha256,translated_question_sha256:row.translated_question_sha256,ground_truth_used:false,reviewer_declaration:declaration,...(native?{native_language_confirmed:confirmNative}:{})}};
  state.freetext.status='loading';render();try{const current=validateFreeTextSession(await decidePilotTranslation(session.session_id,request,{baseUrl:apiBaseUrl,timeoutMs:12000}));await adoptFreeTextSession(current,{reconcileEvents:true});}catch(error){state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();}
}

async function openHistoricalReplay(){
  if(state.freetext.session||state.freetext.status==='loading')return;
  const operationId=`dq-replay-${crypto.randomUUID()}`;
  state.freetext.selectedPolicy=DQ_ITERATIVE_POLICY;
  safeLocalStorage('set',applicationPendingOperationKey,operationId);
  state.freetext.status='loading';state.freetext.error=null;render();
  try{
    const session=validateFreeTextSession(await startHistoricalReplay(operationId,{baseUrl:apiBaseUrl,timeoutMs:12000}));
    if(session.execution_mode!=='historical_replay')throw new TypeError('La API no devolvió una reproducción histórica.');
    await adoptFreeTextSession(session,{reconcileEvents:true});
    safeLocalStorage('remove',applicationPendingOperationKey);
  }catch(error){
    if(['UPSTREAM_RESPONSE_LOST','TIMEOUT','NETWORK_ERROR'].includes(error?.code)){
      try{await reconcileFreeTextAfterLostResponse(operationId,row=>row.execution_mode==='historical_replay');safeLocalStorage('remove',applicationPendingOperationKey);return;}catch{/* No repetir el alta sin verificar su estado. */}
    }else safeLocalStorage('remove',applicationPendingOperationKey);
    state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();
  }
}
async function submitHistoricalTranslation(){
  const session=state.freetext.session,text=$('#historical-translation-es')?.value.trim();
  if(session?.controller_state!=='AWAITING_REPLAY_TRANSLATION'||!text?.startsWith('¿')||!text.endsWith('?'))return toast('Escribe una pregunta en español entre ¿ y ?.');
  const operationId=`dq-replay-translation-${crypto.randomUUID()}`;
  const request={translated_question_es:text,source_question_sha256:session.historical_replay.source_question_sha256,client_operation_id:operationId};
  await freeTextTransition(()=>saveHistoricalTranslation(session.session_id,request,{baseUrl:apiBaseUrl,timeoutMs:12000}),operationId);
}

async function submitSupervisedVisualAction(kind,approved){
  const current=state.freetext.session, visual=current?.visual_review;
  if(!current?.supervised||!visual||state.freetext.status==='loading')return;
  const request={client_operation_id:createClientOperationId('dq-visual')};
  if(kind==='manual'){
    const author=$('#visual-translation-author')?.value.trim(),text=$('#visual-translation-text')?.value.trim();
    if(!author||!text?.startsWith('¿')||!text.endsWith('?'))return toast('Escribe el autor y una pregunta en español entre ¿ y ?.');
    Object.assign(request,{author,translated_question_es:text,source_question_sha256:visual.source_question_sha256,generation_sha256:visual.generation_sha256});
  }else{
    const field=$('#dq-visual-declaration'), declaration=field?.value.trim();
    if(!field)return;
    field.setCustomValidity(declaration?'':'Escribe una declaración de revisión.');
    if(!field.reportValidity())return;
    request.approved=approved;
    request.review={panel_sha256:visual.panel_sha256,ground_truth_used:false,reviewer_declaration:declaration};
    if(kind==='panel')request.review.source_ranking_sha256=visual.ranking_sha256;
    else{
      const checks=Object.fromEntries(Object.keys(questionChecks).map(key=>[key,Boolean($(`[data-dq-check="${key}"]`)?.checked)]));
      if(approved&&!Object.values(checks).every(Boolean))return toast('Para aceptar, confirma cada criterio perceptual.');
      Object.assign(request.review,{checks,image_sha256s:visual.image_sha256s,generation_sha256:visual.generation_sha256});
    }
  }
  state.freetext.status='loading';state.freetext.error=null;render();
  try{
    const next=validateFreeTextSession(await submitDQVisualAction(current.session_id,kind,request,{baseUrl:apiBaseUrl,timeoutMs:12000}));
    await adoptFreeTextSession(next,{reconcileEvents:true});
  }catch(error){
    state.freetext.status='error';state.freetext.error=normalizeUiError(error);render();
  }
}

async function startDialogueSession() {
  if (state.dialogue.status==='loading') return;
  try {
    state.dialogue.status='loading';state.dialogue.error=null;render();
    const request=buildDialogueStart({mode:state.dialogue.mode,queryId:state.dialogue.queryId,description:state.text,policyId:state.dialogue.policyId});
    state.dialogue.session=validateDialogueSession(await startDialogue(request,{baseUrl:apiBaseUrl,timeoutMs:300000}));state.dialogue.status='ready';
  } catch(error) { state.dialogue.status='error';state.dialogue.error=normalizeUiError(error); }
  render();
}

async function submitDialogueAnswer() {
  const session=state.dialogue.session;if (!session||state.dialogue.status==='loading') return;
  try {
    state.dialogue.status='loading';state.dialogue.error=null;render();
    const questionType=session.current_question?.question_type;const adaptivePolicy=state.dialogue.policyId==='post-final-answer-retrieval-v1'||state.dialogue.policyId==='post-final-answer-retrieval-v3';const kind=questionType==='open_spatial'?'spatial_description':questionType==='clarification'?'orientation_clarification':adaptivePolicy?'free_text':state.dialogue.answerKind;const request=buildDialogueAnswer({literal:state.dialogue.answer,kind});
    state.dialogue.session=validateDialogueSession(await answerDialogue(session.session_id,request,{baseUrl:apiBaseUrl,timeoutMs:300000}));state.dialogue.answer='';state.dialogue.status='ready';
    if(state.dialogue.session.status==='completed'){state.dialogue.catalogue=await getDialogueQueries({baseUrl:apiBaseUrl,timeoutMs:12000});const next=state.dialogue.catalogue.queries.find(row=>!row.completed);if(next)state.dialogue.queryId=next.query_id;}
  } catch(error) { state.dialogue.status='error';state.dialogue.error=normalizeUiError(error); }
  render();
}

function normalizeUiError(error) {
  if (error?.name === 'AbortError') return { code: 'CANCELLED', message: 'La espera se ha cancelado. La inferencia iniciada puede continuar en el servidor.', requestId: '' };
  if (error instanceof AtlasApiError) {
    const messages = {
      RUNTIME_BUSY: 'El recuperador está ocupado. Espera un momento antes de reintentar.',
      RUNTIME_NOT_READY: 'El servicio todavía no está preparado.',
      LLM_NOT_READY: 'El modo Con LLM no está disponible en este arranque.',
      TRANSFORMATION_FAILED: 'Qwen no pudo transformar la descripción.',
      TRANSFORMATION_REJECTED: 'La transformación no superó los controles automáticos.',
      INFERENCE_FAILED: 'CrossText2Loc no pudo completar la consulta.',
      TIMEOUT: 'La consulta tardó más de lo esperado.',
    };
    return { code: error.code, message: messages[error.code] || error.message, requestId: error.requestId };
  }
  return { code: 'INVALID_API_RESPONSE', message: error?.message || 'La respuesta del servicio no es válida.', requestId: '' };
}

async function runSearch() {
  if (state.request.status === 'loading' || state.capabilities.status !== 'ready') return;
  const text = state.text.trim();
  if (text.length < 3) { $('#form-error').textContent = 'Escribe una descripción antes de buscar.'; $('#description').focus(); return; }
  if (text.length > OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH) { $('#form-error').textContent = `La descripción no puede superar ${OPERATIONAL_FREETEXT_DESCRIPTION_MAX_LENGTH.toLocaleString('es-ES')} caracteres.`; $('#description').focus(); return; }
  const epoch = requestGuard.next();
  const controller = new AbortController();
  const queryId = createQueryId();
  activeController = controller;
  state.request = { status: 'loading', error: null, requestId: queryId, response: null };
  state.pipeline = createPipelineState({
    queryId,
    processingMode: state.processingMode,
    capabilities: state.capabilities.data,
    startedAt: performance.now(),
  });
  state.pipeline.queryText = text;
  state.results = [];
  state.selected = '';
  state.hasRun = false;
  state.mapView = null;
  state.mobileView = 'results';
  render();
  startPipelineClock(queryId, epoch);
  try {
    const request = buildRetrievalRequest({ text, language: state.language, galleryId: state.galleryIds[0], processingMode: state.processingMode, topK: 10, queryId });
    const progressStream = openProgressStream(queryId, {
      baseUrl: apiBaseUrl,
      onEvent: event => applyProgressEvent(event, epoch, queryId),
      onDisconnect: error => progressDisconnected(error, epoch, queryId),
    });
    activeProgressStream = progressStream;
    const progressAvailable = await progressStream.ready;
    if (!requestGuard.isCurrent(epoch)) return;
    if (!progressAvailable) {
      state.pipeline = markProgressUnavailable(state.pipeline);
      render();
    }
    const raw = await retrieve(request, { baseUrl: apiBaseUrl, signal: controller.signal, timeoutMs: state.processingMode === 'with_llm' ? 90000 : 30000 });
    if (!requestGuard.isCurrent(epoch)) return;
    const response = adaptRetrievalResponse(raw, request);
    state.pipeline = completePipelineFromResponse(state.pipeline, response);
    state.request = { status: 'success', error: null, requestId: queryId, response };
    state.results = response.retrievals;
    state.selected = response.retrievals[0]?.results[0]?.key || '';
    state.hasRun = true;
    state.mobileView = 'results';
    state.mapView = null;
    state.last = { mode: 'real', text, language: state.language, galleryIds: [...state.galleryIds], processingMode: state.processingMode, topK: 10, date: new Date().toISOString() };
    history.unshift({ ...state.last });
    history = history.slice(0, 12);
    persist();
  } catch (error) {
    if (!requestGuard.isCurrent(epoch)) return;
    state.request = { status: error?.name === 'AbortError' ? 'cancelled' : 'error', error: normalizeUiError(error), requestId: error?.requestId || queryId, response: null };
    state.pipeline = error?.name === 'AbortError'
      ? cancelPipeline(state.pipeline)
      : failPipeline(state.pipeline, state.request.error);
  } finally {
    if (requestGuard.isCurrent(epoch)) {
      activeController = null;
      activeProgressStream?.close();
      activeProgressStream = null;
      stopPipelineClock();
      render();
    }
  }
}

const pipelineStagePresentation = {
  llm: { title: 'LLM', subtitle: 'Transformación textual' },
  crosstext2loc: { title: 'CrossText2Loc', subtitle: 'Codificación y ranking exhaustivo' },
  vlm: { title: 'VLM', subtitle: 'Evidencia visual precalculada' },
  dialoguevpr: { title: 'DialogueVPR', subtitle: 'Aclaración interactiva' },
};
const pipelineStatusLabels = {
  pending: 'Pendiente', running: 'En curso', completed: 'Finalizada', failed: 'Error',
  skipped: 'Omitida', unavailable: 'No disponible', waiting_for_user: 'Espera tu respuesta', unknown: 'Progreso desconocido',
};

function formatElapsed(milliseconds) {
  const seconds = Math.max(0, Math.floor((Number(milliseconds) || 0) / 1000));
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}

function pipelinePanel() {
  const pipeline = state.pipeline;
  if (!pipeline) return '';
  const active = pipeline.stages.find(item => ['running', 'waiting_for_user'].includes(item.state));
  const overallLabel = pipeline.overall === 'completed' ? 'Consulta completada'
    : pipeline.overall === 'failed' ? 'Consulta finalizada con error'
      : pipeline.overall === 'cancelled' ? 'Espera cancelada'
        : pipeline.overall === 'unknown' ? 'Estado de ejecución desconocido'
          : active ? `${pipelineStagePresentation[active.id].title} en curso` : 'Consulta en curso';
  const marker = (item, index) => item.state === 'completed' ? '✓'
    : item.state === 'failed' ? '!'
      : item.state === 'running' ? '<span class="pipeline-spinner" aria-hidden="true"></span>'
        : item.state === 'waiting_for_user' ? '?'
          : item.state === 'unknown' ? '?'
            : item.state === 'unavailable' ? '—'
              : item.state === 'skipped' ? '–'
                : String(index + 1);
  const stages = pipeline.stages.map((item, index) => {
    const presentation = pipelineStagePresentation[item.id] || { title: item.id, subtitle: '' };
    const current = ['running', 'waiting_for_user'].includes(item.state) ? ' aria-current="step"' : '';
    const subphase = item.subphase
      ? `<small class="pipeline-subphase">${escapeHtml(item.subphase.id === 'text_encoding' ? 'Codificando representación textual' : item.subphase.id === 'ranking' ? `Ranking ${item.subphase.gallery_id || 'de la galería'}` : item.subphase.id)}${item.subphase.elapsed_ms != null ? ` · ${Number(item.subphase.elapsed_ms).toFixed(0)} ms` : ''}</small>`
      : '';
    return `<li class="pipeline-step state-${escapeHtml(item.state)}" data-stage="${escapeHtml(item.id)}"${current}><span class="pipeline-marker" aria-hidden="true">${marker(item, index)}</span><div class="pipeline-step-copy"><div class="pipeline-step-head"><h3>${escapeHtml(presentation.title)}</h3><span class="pipeline-state-label">${escapeHtml(pipelineStatusLabels[item.state] || item.state)}</span></div><p>${escapeHtml(item.message || presentation.subtitle)}</p>${subphase}</div></li>`;
  }).join('');
  return `<section class="pipeline-panel panel" aria-labelledby="pipeline-heading" aria-busy="${pipeline.overall === 'running'}" data-pipeline-overall="${escapeHtml(pipeline.overall)}" data-query-id="${escapeHtml(pipeline.queryId)}"><header class="pipeline-panel-header"><div><span class="panel-kicker">Ejecución</span><h2 id="pipeline-heading">Progreso de la consulta</h2><p id="pipeline-summary" role="status" aria-live="polite" aria-atomic="true">${escapeHtml(pipeline.message || overallLabel)}</p></div><div class="pipeline-clock"><span>Desde el envío</span><time id="pipeline-elapsed">${formatElapsed(pipeline.elapsedMs)}</time></div></header>${pipeline.queryText ? `<div class="pipeline-query"><strong>Descripción enviada</strong><p>${escapeHtml(pipeline.queryText)}</p></div>` : ''}<ol class="pipeline-steps" aria-label="Etapas del procesamiento">${stages}</ol>${pipeline.transport === 'unavailable' ? '<p class="pipeline-note">El endpoint síncrono sigue funcionando; no hay eventos intermedios. El estado final se confirmará con la respuesta.</p>' : ''}${pipeline.overall === 'cancelled' ? '<p class="pipeline-note">Cancelar la espera del navegador no detiene necesariamente el proceso que ya comenzó en el servidor.</p>' : ''}</section>`;
}

function updatePipelineElapsed() {
  const pipeline = state.pipeline;
  if (pipeline?.startedAt == null || pipeline.overall !== 'running') return;
  pipeline.elapsedMs = Math.max(0, performance.now() - pipeline.startedAt);
  const element = $('#pipeline-elapsed');
  if (element) element.textContent = formatElapsed(pipeline.elapsedMs);
}

function startPipelineClock(queryId, epoch) {
  clearInterval(pipelineClockTimer);
  pipelineClockTimer = setInterval(() => {
    if (!requestGuard.isCurrent(epoch) || state.pipeline?.queryId !== queryId || state.request.status !== 'loading') {
      clearInterval(pipelineClockTimer);
      pipelineClockTimer = null;
      return;
    }
    updatePipelineElapsed();
  }, 1000);
}

function stopPipelineClock() {
  clearInterval(pipelineClockTimer);
  pipelineClockTimer = null;
  updatePipelineElapsed();
}

function applyProgressEvent(event, epoch, queryId) {
  if (!requestGuard.isCurrent(epoch) || state.pipeline?.queryId !== queryId) return;
  const next = reducePipelineEvent(state.pipeline, event);
  if (next === state.pipeline) return;
  state.pipeline = next;
  if (state.page === 'explore') render();
}

function progressDisconnected(error, epoch, queryId) {
  if (!requestGuard.isCurrent(epoch) || state.pipeline?.queryId !== queryId || state.pipeline.transport === 'unavailable') return;
  state.pipeline = markProgressUnavailable(state.pipeline, 'Se perdió el canal SSE; las etapas en curso quedan sin confirmar.');
  if (state.page === 'explore') render();
  if (error) console.info('Seguimiento SSE no disponible; continúa el POST síncrono.');
}

function selectControl({ id, label, iconName, disabled, value, options }) {
  const selected = options.find(option => option.value === value) || options[0];
  const open = state.openSelect === id;
  return `<div class="select-field"><span class="field-label" id="${id}-label">${label}</span><div class="custom-select ${open ? 'open' : ''} ${disabled ? 'disabled' : ''}"><button type="button" id="${id}" class="select-trigger" data-dropdown="${id}" aria-labelledby="${id}-label ${id}-value" aria-haspopup="listbox" aria-expanded="${open}" ${disabled ? 'disabled' : ''}>${icon(iconName, 17)}<span id="${id}-value">${escapeHtml(selected?.label || 'No disponible')}</span><span class="select-chevron">${icon('down', 15)}</span></button>${open ? `<div class="select-menu" role="listbox" aria-labelledby="${id}-label">${options.map(option => `<button type="button" role="option" data-select-id="${id}" data-select-value="${escapeHtml(option.value)}" aria-selected="${option.value === value}"><span>${escapeHtml(option.label)}</span>${option.value === value ? icon('check', 15) : ''}</button>`).join('')}</div>` : ''}</div></div>`;
}

function explorePage() {
  const readiness=currentReadiness();const ready=applicationMode?readiness.searchReady:state.capabilities.status==='ready'&&state.capabilities.data?.retrievers?.some(item=>item.id==='crosstext2loc'&&item.available)===true;
  const loading = applicationMode ? state.freetext.status === 'loading' : state.request.status === 'loading';
  const searchLocked = loading || applicationMode && Boolean(state.freetext.session);
  const galleries = state.capabilities.data?.galleries || [];
  const count = state.results.reduce((total, row) => total + row.results.length, 0);
  const status = state.capabilities.status === 'loading'
    ? '<div class="service-state">Comprobando disponibilidad del servicio…</div>'
    : state.capabilities.status === 'error'
      ? `<div class="service-state error"><strong>Backend no disponible</strong><span>${escapeHtml(state.capabilities.error.message)}</span><button type="button" class="secondary" data-action="retry-capabilities">Reintentar conexión</button></div>`
      : '';
  const requestError = state.request.error
    ? `<div class="service-state ${state.request.status === 'cancelled' ? '' : 'error'}" role="alert"><strong>${state.request.status === 'cancelled' ? 'Petición cancelada' : 'No se pudo completar la búsqueda'}</strong><span>${escapeHtml(state.request.error.message)}</span>${state.request.error.requestId ? `<small>Referencia: ${escapeHtml(state.request.error.requestId)}</small>` : ''}</div>`
    : '';
  const galleryOptions = galleries.map(gallery => ({ value: gallery.gallery_id, label: `${galleryLabel(gallery.gallery_id)} · ${gallery.candidate_count} candidatos` }));
  const modeOptions = (state.capabilities.data?.processing_modes || []).filter(mode => mode.available).map(mode => ({
    value: mode.id,
    label: mode.id === 'with_llm' ? 'Con LLM · en_cartographic (experimental)' : 'Sin LLM · texto original',
  }));
  const selectedCellSize = /-(25|50)m$/.exec(state.galleryIds[0])?.[1] || '';
  const mapReady = state.mapAssets.cells === 'ready';
  const mapMessage = state.mapAssets.message || 'Comprobando recursos cartográficos locales…';
  const freeTextSessionStatus=normalizeFreeTextStatus(state.freetext.session?.status);
  const dialogueAction=freeTextSessionStatus==='waiting_user'?'Refinar ubicación':freeTextSessionStatus==='waiting_review'&&state.freetext.session?.visual_review?'Revisar evidencia':['completed','failed','unknown'].includes(freeTextSessionStatus)?'Ver sesión':'';

  return `<section class="page-heading" data-frontend-ready="${readiness.frontendReady}" data-map-ready="${readiness.mapReady}" data-search-ready="${readiness.searchReady}" data-dialogue-ui-ready="${readiness.dialogueUiReady}" data-real-inference-pending="${readiness.realInferencePending}"><div><div class="eyebrow">RECUPERACIÓN CROSSTEXT2LOC</div><h1>Explora los lugares que describes.</h1><p>Revisa el Top-10 dentro de la región piloto de Madrid.</p></div><div class="location-pill">${icon('pin', 16)} Madrid · D004</div></section>
  <div class="mobile-view-switch" role="group" aria-label="Vista de exploración"><button data-mobile="description" aria-pressed="${state.mobileView === 'description'}">${icon('chat', 16)} Descripción</button><button data-mobile="results" aria-pressed="${state.mobileView === 'results'}">${icon('pin', 16)} Mapa y resultados</button></div>
  <div class="workspace" data-mobile-view="${state.mobileView}">
    <section class="search-panel panel"><div class="panel-heading"><span class="panel-kicker">Consulta</span><h2>¿Qué ves a tu alrededor?</h2><p>Incluye edificios, espacios abiertos y detalles distintivos.</p></div>${status}<form id="search-form"><label for="description" class="field-label">Descripción del entorno</label><div class="textarea-wrap"><textarea id="description" name="description" autocomplete="off" maxlength="1200" rows="4" placeholder="Veo una plaza amplia rodeada de edificios…" ${loading ? 'disabled' : ''}>${escapeHtml(state.text)}</textarea><div class="textarea-footer"><span>Idioma: español</span><span id="char-count">${state.text.length} / 1.200</span></div></div>${applicationMode?'':`<div class="example-label">Prueba una descripción</div><div class="example-chips">${examples.map((example, index) => `<button type="button" class="example-chip" data-example="${index}" ${loading ? 'disabled' : ''}>${escapeHtml(example.label)}</button>`).join('')}</div>`}${selectControl({ id: 'gallery', label: 'Galería', iconName: 'layers', disabled: !ready || loading, value: state.galleryIds[0], options: galleryOptions })}${selectControl({ id: 'processing', label: 'Procesamiento', iconName: 'chat', disabled: !ready || loading, value: state.processingMode, options: modeOptions })}<div class="unknown-note">${state.processingMode === 'with_llm' ? 'Con LLM transforma una vez con Qwen en_cartographic. No implica superioridad científica.' : 'Sin LLM envía el texto español directamente a CrossText2Loc.'}</div><p class="form-error" id="form-error" role="alert"></p><button class="primary search-button" type="submit" ${!ready || loading ? 'disabled' : ''}>${loading ? '<span class="spinner"></span> ' + (state.processingMode === 'with_llm' ? 'Transformando y recuperando…' : 'Recuperando candidatos…') : icon('search', 18) + ' Buscar Top-10 ' + icon('arrow', 18)}</button></form>${loading ? '<button class="cancel-button" data-action="cancel">Cancelar espera</button>' : ''}${requestError}<p class="privacy-note">${icon('info', 13)} La descripción se envía al servicio local del TFG. No introduzcas datos personales.</p></section>
    <section class="exploration" aria-label="Mapa y ranking de resultados">
      ${applicationMode?'':dialogueControls()}${freeTextControls()}
      ${applicationMode?'':pipelinePanel()}
      <section class="map-panel panel" aria-labelledby="map-heading">
        <div class="map-top"><div class="map-title"><span class="panel-kicker">Madrid · región piloto</span><strong id="map-heading">Mapa de candidatos</strong></div><div class="map-legend"><span class="evaluation-legend"><i></i> D004</span>${selectedCellSize ? `<span class="cell-legend"><i></i> Celda ${selectedCellSize} × ${selectedCellSize} m</span>` : ''}<span class="map-meta">WGS84</span></div></div>
        <div class="map-toolbar" role="toolbar" aria-label="Controles del mapa"><div class="map-mode-group" role="group" aria-label="Perspectiva"><button type="button" data-map-action="mode-2d" aria-pressed="${state.mapMode === '2d'}">2D</button><button type="button" data-map-action="mode-3d" aria-pressed="${state.mapMode === '3d'}" ${state.mapAssets.buildings3dAvailable ? '' : 'disabled title="Requiere teselas locales de edificios"'}>3D visual</button></div><button type="button" class="map-tool" data-map-action="buildings" aria-pressed="${state.showBuildings}" ${state.mapAssets.buildings3dAvailable ? '' : 'disabled'}>${icon('building', 15)} Extrusiones</button><button type="button" class="map-tool" data-map-action="grid" aria-pressed="${state.showGrid}" ${mapReady ? '' : 'disabled'}>${icon('layers', 15)} Cuadrícula</button><button type="button" class="map-tool" data-map-action="north" aria-label="Orientar al norte">${icon('compass', 15)} Norte</button><button type="button" class="map-tool" data-map-action="reset" aria-label="Centrar región evaluada">${icon('target', 15)} Centrar región evaluada</button></div>
        <p id="map-data-status" class="map-data-status" role="status" aria-live="polite" data-state="partial">${escapeHtml(mapMessage)}</p>
        <div id="results-map" class="real-map" aria-label="Mapa interactivo de la región D004 y los candidatos del Top-10" aria-describedby="map-description"></div>
        <p id="map-description" class="sr-only">El mapa complementa la lista textual de resultados. Las celdas representan candidatos del catálogo, no la posición confirmada del observador.</p>
      </section>
      ${applicationMode&&count?`<div class="map-primary-actions"><div><span class="panel-kicker">${escapeHtml(state.freetext.session?.historical_replay?'REPRODUCCIÓN HISTÓRICA · TOP-10':state.freetext.selectedStage==='E0'?'TOP-10 INICIAL':`RANKING ${state.freetext.selectedStage}`)}</span><strong>${state.freetext.session?.historical_replay?'Ranking archivado · sin inferencia nueva':state.freetext.selectedStage==='E0'?'Ranking inicial disponible':'Iteración histórica en pantalla'}</strong></div>${dialogueAction?`<button type="button" class="primary refine-button" data-action="open-dialogue">${icon('chat',16)} ${state.freetext.session?.historical_replay?'Ver reproducción':dialogueAction}</button>`:''}<button type="button" class="secondary" data-action="toggle-ranking" aria-expanded="${state.freetext.rankingOpen}">${icon('layers',15)} ${state.freetext.rankingOpen?'Ocultar lista':'Ver lista Top-10'}</button></div>`:''}
      <div class="results-heading ${applicationMode?'accessible-ranking-heading':''}"><div><span class="panel-kicker">Ranking</span><h2>${count ? 'Resultados de la consulta' : 'Aún no hay resultados'}</h2></div><span class="result-count">${count} candidatos</span></div>
      <div class="accessible-ranking" ${applicationMode&&!state.freetext.rankingOpen?'hidden':''}>${state.results.length ? state.results.map(galleryResults).join('') : `<div class="empty-state compact">${icon('search', 26)}<h3>${state.hasRun ? 'La respuesta no contiene candidatos' : 'Describe tu entorno para comenzar'}</h3><p>Los candidatos aparecerán en el mapa al completar la recuperación inicial.</p></div>`}</div>
      <div class="results-footnote">${icon('info', 13)} <span id="results-footnote-text">${mapReady ? 'Se usan polígonos canónicos de las celdas; el centro no confirma la posición del observador. La similitud coseno no es una probabilidad.' : 'Sin geometría canónica disponible, el mapa no dibuja celdas aproximadas. La lista conserva los centros y el ranking; la similitud coseno no es una probabilidad.'}</span></div>
    </section>
  </div>`;
}

function dialogueControls() {
  const dialogue=state.dialogue;const available=dialogue.catalogue?.available===true;const official=(dialogue.catalogue?.queries||[]).filter(item=>!item.completed);const adaptive=dialogue.catalogue?.adaptive_sessions||[];const adaptiveAvailable=adaptive.length>0;const selectedAdaptive=adaptive.find(row=>row.experimental_query_id===dialogue.queryId);const session=dialogue.session;const imageQuery=dialogue.mode==='official'?dialogue.queryId:selectedAdaptive?.source_query_id;const imageUrl=imageQuery?`${apiBaseUrl}/dialogue/queries/${encodeURIComponent(imageQuery)}/image`:null;const question=session?.current_question;
  const selectedOfficial=official.find(row=>row.query_id===dialogue.queryId);
  const authorizationLabel={authorized:'Autorizada',pending:'Pendiente de aprobación',consumed:'Consumida',missing:'Ausente',invalid:'Inválida'}[selectedOfficial?.authorization_status]||'No disponible';
  const officialPreview=selectedOfficial?`<div class="dialogue-preview official"><strong>Descripción oficial · ${authorizationLabel}</strong><p>${escapeHtml(selectedOfficial.description_es)}</p><small>${escapeHtml(selectedOfficial.description_sha256)}</small><button class="secondary full-width" type="button" data-action="load-official-description">Cargar descripción oficial</button></div>`:'';
  const canStart=dialogue.mode==='official'?selectedOfficial?.authorization_status==='authorized':false;
  const adaptiveStatus=selectedAdaptive?.authorization_status||dialogue.catalogue?.adaptive_policy?.authorization_status||'missing';const adaptiveStatusLabel={pending:'Pendiente de autorización',authorized:'Autorizada',consumed:'Consumida',missing:'Ausente',invalid:'Inválida'}[adaptiveStatus]||adaptiveStatus;const adaptiveReady=adaptiveStatus==='authorized';const startReady=dialogue.mode==='official'?canStart:adaptiveReady;
  const answerHelp=dialogue.policyId==='post-final-answer-retrieval-v1'||dialogue.policyId==='post-final-answer-retrieval-v3'?'<p class="dialogue-help">Responde con tus propias palabras según lo que observes en la imagen. Puedes añadir detalles sobre los elementos visibles y su posición. Si no puedes comprobar algo, indícalo.</p>':'';
  const legacyKinds=dialogue.policyId==='legacy-official-v1'?`<select id="dialogue-answer-kind"><option value="affirmation">Sí / afirmación</option><option value="negation" ${dialogue.answerKind==='negation'?'selected':''}>No / negación</option><option value="unknown">Desconocida</option><option value="unobservable">No observable</option><option value="ambiguous">Ambigua</option><option value="stop">Detener</option></select>`:'';
  return `<section class="dialogue-controls panel" aria-labelledby="dialogue-heading"><div class="section-label">DIALOGUEVPR</div><h3 id="dialogue-heading">Sesión interactiva</h3><p class="small muted">Seleccionar una consulta no ejecuta modelos. La política oficial queda congelada; la adaptativa experimental requiere autorización propia.</p><form id="dialogue-form"><label class="field-label" for="dialogue-mode">Política</label><select id="dialogue-mode"><option value="official" ${dialogue.mode==='official'?'selected':''}>Oficial congelada · 3 recuperaciones</option><option value="exploratory" ${dialogue.mode==='exploratory'?'selected':''}>Experimental adaptativa · hasta E3</option></select><label class="field-label" for="dialogue-query">Identificador</label>${dialogue.mode==='official'?`<select id="dialogue-query">${official.map(row=>`<option value="${escapeHtml(row.query_id)}" ${row.query_id===dialogue.queryId?'selected':''} ${!row.image_available?'disabled':''}>${escapeHtml(row.query_id)} · ${escapeHtml({authorized:'autorizada',pending:'pendiente',missing:'sin autorización',invalid:'inválida'}[row.authorization_status]||row.authorization_status)}</option>`).join('')}</select>`:`<input id="dialogue-query" value="${escapeHtml(dialogue.catalogue?.adaptive_policy?.experimental_query_id||dialogue.queryId)}" readonly>`}${officialPreview}${imageUrl?`<img class="dialogue-reference" src="${imageUrl}" alt="Fotografía original de ${escapeHtml(dialogue.queryId)}">`:''}<button class="secondary full-width" type="submit" ${!available||!startReady||dialogue.status==='loading'||session?.status==='awaiting_answer'?'disabled':''}>Iniciar DialogueVPR</button></form>${dialogue.mode==='exploratory'&&!adaptiveReady?`<p class="service-state">Política experimental: ${escapeHtml(adaptiveStatusLabel)}; no puede iniciar inferencia.</p>`:''}${selectedOfficial&&selectedOfficial.authorization_status!=='authorized'?`<p class="service-state">HXX ${escapeHtml(authorizationLabel.toLowerCase())}; no puede iniciar inferencia.</p>`:''}${!available?'<p class="service-state">Runtime DialogueVPR no configurado en este arranque.</p>':''}${dialogue.error?`<p class="service-state error">${escapeHtml(dialogue.error.message)}</p>`:''}${question?`<form id="dialogue-answer-form" class="dialogue-question"><strong>Pregunta ${question.turn_index}</strong><p>${escapeHtml(question.question)}</p>${answerHelp}<textarea id="dialogue-answer" rows="3" maxlength="1200" placeholder="Escribe lo que observas con tus propias palabras">${escapeHtml(dialogue.answer)}</textarea>${legacyKinds}<button class="primary full-width" type="submit" ${dialogue.status==='loading'?'disabled':''}>Guardar respuesta y continuar</button></form>`:''}${session?.status==='completed'?`<p class="service-state"><strong>Sesión completada</strong><span>${escapeHtml(session.stop_reason||'Criterio de parada alcanzado')}</span><small>SHA-256: ${escapeHtml(session.session_sha256)}</small></p>`:''}</section>`;
}

function freeTextControls(){
 const ft=state.freetext,p=ft.pilot,s=ft.session,policies=ft.catalogue?.policies||[],selected=policies.find(x=>x.policy_id===ft.selectedPolicy)||policies[0],application=selected?.policy_id===APPLICATION_FREETEXT_POLICY,operational=selected?.policy_id===OPERATIONAL_FREETEXT_POLICY,iterativePolicy=selected?.policy_id===DQ_ITERATIVE_POLICY,product=application||operational||iterativePolicy,legacy=selected?.policy_id===HISTORICAL_FREETEXT_POLICY,medium=selected?.policy_id===MEDIUM_FREETEXT_POLICY,authorized=product?selected?.available===true&&selected?.enabled!==false:legacy?p?.authorization_status==='authorized'&&p?.available===true:selected?.available===true&&selected?.enabled===true,question=s?.current_question;const stages=s?.stage_snapshots||[],status=normalizeFreeTextStatus(s?.status||(ft.status==='loading'?'running':'unknown'));const progressState=normalizeFreeTextStatus(ft.progress?.state||(ft.status==='loading'?'pending':s?.status));const labels={pending:'Pendiente',running:'En curso',waiting_authorization:'Esperando autorización Qwen E0',waiting_user:'Esperando tu respuesta',completed:'Completada',failed:'Fallida',unknown:'Sin estado confirmado'},variants=selected?.variants||[];
  labels.waiting_review='Esperando revisión humana';
  labels.cancelled='Cancelada';
  const policyLabel=x=>x.policy_id===DQ_ITERATIVE_POLICY?'DQ-Pilot iterativo':x.policy_id===APPLICATION_FREETEXT_POLICY?'FreeText-v1 aplicación':x.policy_id===OPERATIONAL_FREETEXT_POLICY?'FreeText-v1 operacional':x.policy_id===HISTORICAL_FREETEXT_POLICY?'FreeText-v1 histórico':'FreeText-v1 media provisional';
 const maximum=s?.maximum_questions||selected?.maximum_questions;const policyControls=applicationMode?`<p class="service-state">FreeText-v1${maximum?` · hasta ${maximum} ${maximum===1?'pregunta':'preguntas'}`:''} · cero retries</p>`:`<label class="field-label" for="freetext-policy">Política de diálogo</label><select id="freetext-policy">${policies.map(x=>`<option value="${escapeHtml(x.policy_id)}" ${x.policy_id===ft.selectedPolicy?'selected':''}>${policyLabel(x)} · ${x.available&&x.enabled!==false?'disponible':'no activa'}</option>`).join('')}</select>${medium?`<label class="field-label" for="freetext-variant">Variante media</label><select id="freetext-variant" disabled>${variants.map(x=>`<option value="${escapeHtml(x.variant_id)}">${escapeHtml(x.variant_id)} · ${x.word_count} palabras</option>`).join('')}</select><p class="service-state">Desactivada por defecto. Requiere autorización separada.</p>`:''}`;
 const transcript=s?.turns?.flatMap(turn=>[{who:'assistant',label:`Pregunta ${turn.index??turn.turn_index}${turn.question_provenance==='recovered_rejected_literal'?' · fragmento recuperado de una salida rechazada':turn.question_provenance==='administrative_reformulation'?' · reformulación administrativa':''}`,text:turn.question},{who:'user',label:`Respuesta ${turn.index??turn.turn_index}${turn.answer_provenance?.kind==='ai_assisted'?' · asistida por IA (validación funcional)':''}`,text:turn.answer_literal}].filter(row=>row.text!=null))||[];if(question&&!transcript.some(row=>row.who==='assistant'&&row.text===question.question))transcript.push({who:'assistant',label:`Pregunta ${question.turn_index}`,text:question.question});const selectedRows=s?compareFreeTextStages(s,ft.selectedStage):[];
 return `<section class="dialogue-controls panel freetext-panel" aria-labelledby="freetext-heading" data-policy="${escapeHtml(ft.selectedPolicy)}"><header class="freetext-header"><div><div class="section-label">DIALOGUEVPR · FREETEXT-V1</div><h3 id="freetext-heading">Localización mediante diálogo</h3><p class="small muted">La descripción principal se envía una sola vez. Después, responde solo a las preguntas de aclaración.</p></div><span class="freetext-status status-${status}" role="status" aria-live="polite">${labels[status]}</span></header>${policyControls}${product?`<div class="freetext-source"><strong>Descripción que se enviará</strong><p>${escapeHtml(state.text.trim()||'Aún no has escrito una descripción.')}</p><small>Se usará una vez al iniciar la sesión.</small></div>`:''}${legacy&&p?.description_es?`<div class="dialogue-preview"><strong>${escapeHtml(p.experimental_query_id)}</strong><p>${escapeHtml(p.description_es)}</p><small>Entrada histórica autorizada</small></div>`:''}<button id="freetext-start" class="primary full-width" ${!authorized||s||ft.status==='loading'||product&&state.text.trim().length<3?'disabled':''}>${ft.status==='loading'?'<span class="spinner"></span> Iniciando…':product?'Iniciar diálogo con esta descripción':legacy?'Abrir sesión histórica':'Política no habilitada'}</button><div class="freetext-progress" aria-live="polite" aria-atomic="true"><span class="progress-dot state-${progressState}"></span><div><strong>${labels[progressState]}</strong><small>${escapeHtml(ft.progress?.message||ft.progress?.stage_id||'El estado final se confirma con la sesión persistida.')}${ft.streamState==='disconnected'?' · SSE desconectado; reconciliado mediante GET.':''}</small></div></div>${transcript.length?`<ol class="freetext-chat" aria-label="Historial de conversación">${transcript.map(row=>`<li class="chat-${row.who}"><span>${escapeHtml(row.label)}</span><p>${escapeHtml(row.text)}</p></li>`).join('')}</ol>`:''}${question&&status==='waiting_user'?`<form id="freetext-answer-form" class="freetext-composer"><label class="field-label" for="freetext-answer">Tu respuesta a la pregunta ${question.turn_index}</label><textarea id="freetext-answer" maxlength="1200" rows="3" required aria-describedby="freetext-answer-help" ${ft.status==='loading'?'disabled':''}>${escapeHtml(ft.answer)}</textarea><small id="freetext-answer-help">Responde con lo que observas; si no puedes comprobarlo, indícalo.</small><button class="primary full-width" type="submit" ${ft.status==='loading'||!ft.answer.trim()?'disabled':''}>${ft.status==='loading'?'<span class="spinner"></span> Enviando…':'Enviar respuesta'}</button></form>`:''}${stages.length?`<section class="freetext-ranks" aria-labelledby="freetext-ranks-heading"><div class="rank-heading"><div><strong id="freetext-ranks-heading">Evolución del ranking</strong><small>Cambio ordinal entre etapas, no prueba geográfica.</small></div><div class="stage-tabs" role="tablist" aria-label="Etapas del ranking">${stages.map(x=>`<button type="button" role="tab" data-freetext-stage="${x.stage}" aria-selected="${x.stage===ft.selectedStage}">${x.stage}</button>`).join('')}</div></div>${selectedRows.length?`<ol class="rank-deltas">${selectedRows.slice(0,5).map(row=>`<li><code>${escapeHtml(row.candidate_id)}</code><span>rank ${row.rank}${row.rank_change==null?' · base':row.rank_change>0?` · sube ${row.rank_change}`:row.rank_change<0?` · baja ${Math.abs(row.rank_change)}`:' · sin cambio'}</span></li>`).join('')}</ol>`:''}<p>Que un candidato suba o baje no demuestra que esté geográficamente más cerca ni que la localización haya mejorado.</p></section>`:''}${ft.events.length?`<details class="freetext-events"><summary>Historial técnico (${ft.events.length})</summary><ol>${ft.events.map(event=>`<li><strong>${escapeHtml(event.stage||'sesión')}</strong> · ${escapeHtml(labels[event.state]||event.state)}${event.message?`<span>${escapeHtml(event.message)}</span>`:''}</li>`).join('')}</ol></details>`:''}${status==='completed'?'<p class="service-state">Sesión completada. El Top-K contiene candidatos, no una posición confirmada.</p>':''}${status==='failed'?'<p class="service-state error" role="alert">La sesión falló. No se reenvía automáticamente ninguna operación.</p>':''}${ft.error?`<p class="service-state error" role="alert">${escapeHtml(ft.error.message)}</p>`:''}</section>`;
}

function renderDialogueVariantPanel(){
  if(state.dialogue.mode!=='exploratory')return;
  const form=$('#dialogue-form');const mode=$('#dialogue-mode');const plans=state.dialogue.catalogue?.adaptive_sessions||[];const plan=plans.find(row=>row.experimental_query_id===state.dialogue.queryId)||state.dialogue.catalogue?.adaptive_policy;if(!form||!mode||!plan?.experimental_query_id)return;
  const queryField=$('#dialogue-query');
  if(plans.length>1&&queryField?.tagName==='INPUT'){
    queryField.outerHTML=`<select id="dialogue-query">${plans.map(row=>`<option value="${escapeHtml(row.experimental_query_id)}" ${row.experimental_query_id===state.dialogue.queryId?'selected':''} ${!row.image_available?'disabled':''}>${escapeHtml(row.experimental_query_id)} · ${escapeHtml({authorized:'autorizada',pending:'pendiente',consumed:'consumida',invalid:'inválida'}[row.authorization_status]||row.authorization_status)}</option>`).join('')}</select>`;
    $('#dialogue-query')?.addEventListener('change',event=>{state.dialogue.queryId=event.target.value;const row=plans.find(item=>item.experimental_query_id===event.target.value);if(row?.policy_id)state.dialogue.policyId=row.policy_id;state.dialogue.session=null;state.dialogue.error=null;render();});
  }
  const fieldset=document.createElement('fieldset');fieldset.className='dialogue-variants';fieldset.innerHTML=`<legend>Piloto adaptativo preparado</legend><div class="dialogue-preview"><strong>${escapeHtml(plan.experimental_query_id)} · fuente ${escapeHtml(plan.source_query_id)}</strong><p>${escapeHtml(plan.description_es||'')}</p><small>${escapeHtml(plan.description_sha256||'')}</small></div><img class="dialogue-reference" src="${apiBaseUrl}/dialogue/queries/${encodeURIComponent(plan.source_query_id)}/image" alt="Fotografía original de ${escapeHtml(plan.source_query_id)}"><button class="secondary full-width" type="button" data-action="load-adaptive-pilot">Cargar entrada del piloto</button>`;mode.insertAdjacentElement('afterend',fieldset);
}

function selectValue(id, value) {
  state.openSelect = '';
  if (id === 'gallery') state.galleryIds = [value];
  else if (id === 'processing') state.processingMode = value;
  clearResults();
  render();
}

function handleSelectKeydown(event) {
  const id = event.currentTarget.dataset.dropdown;
  if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(event.key)) {
    event.preventDefault();
    if (state.openSelect !== id) { state.openSelect = id; render(); queueMicrotask(() => document.querySelector(`[data-select-id="${id}"]`)?.focus()); }
  } else if (event.key === 'Escape' && state.openSelect) { state.openSelect = ''; render(); queueMicrotask(() => document.querySelector(`[data-dropdown="${id}"]`)?.focus()); }
}

function handleOptionKeydown(event) {
  const options = [...event.currentTarget.parentElement.querySelectorAll('[role="option"]')];
  const index = options.indexOf(event.currentTarget);
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    options[(index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length].focus();
  } else if (event.key === 'Home' || event.key === 'End') {
    event.preventDefault();
    options[event.key === 'Home' ? 0 : options.length - 1].focus();
  }
}

function galleryResults(retrieval) {
  const visual = retrieval.visualPostprocessing || state.request.response?.visualPostprocessing;
  const status = finalVisualLabel(visual) || (visual?.status === 'applied' ? 'Evidencia visual experimental aplicada'
    : visual?.status === 'fallback_baseline' ? 'Sin evidencia compatible · ranking CT2L'
      : 'Ranking CrossText2Loc');
  return `<section class="gallery-results"><header><div><p>${retrieval.galleryCount} candidatos evaluados · Top-${retrieval.effectiveK}</p><small>${escapeHtml(status)}</small></div></header><div class="result-grid real-results">${retrieval.results.map(candidate => resultCard(candidate, candidate.key === state.selected)).join('')}</div></section>`;
}

function resultCard(candidate, selected) {
  return `<article class="result-card real-card ${selected ? 'selected' : ''}" id="card-${escapeHtml(candidate.key)}"><button class="card-select" data-select="${escapeHtml(candidate.key)}" aria-label="Seleccionar candidato ${escapeHtml(candidate.id)}" aria-pressed="${selected}"><div class="card-content"><span class="rank-badge">${String(candidate.rank).padStart(2, '0')}</span><div class="card-title"><h3>${escapeHtml(candidate.id)}</h3>${icon('chevron', 15)}</div><p>${escapeHtml(galleryLabel(candidate.galleryId))}</p><div class="coordinate-compact">${candidate.lat.toFixed(6)}, ${candidate.lon.toFixed(6)}</div><div class="score-row"><span>Similitud coseno</span><strong>${candidate.similarity.toFixed(4)}</strong></div></div></button><button class="card-detail" data-detail="${escapeHtml(candidate.key)}">Ver datos ${icon('chevron', 13)}</button></article>`;
}

function allCandidates() { return state.results.flatMap(row => row.results); }

async function mountMap() {
  if (mapHandle || mapMountPromise || state.page !== 'explore') return;
  const generation = ++mapMountGeneration;
  const task = (async () => {
    const { createResultsMap } = await import('./map.js');
    if (generation !== mapMountGeneration || state.page !== 'explore') return;
    const element = $('#results-map');
    const searchArea = state.capabilities.data?.search_area;
    if (!element || !searchArea) return;
    const handle = await createResultsMap({
      element,
      ...currentMapState(),
      view: state.mapView,
      searchArea,
      onSelect: key => selectCandidate(key, { flyTo: true }),
      onViewChange: view => { state.mapView = view; },
      onStatus: updateMapStatus,
    });
    if (!handle) return;
    if (generation !== mapMountGeneration || state.page !== 'explore' || element !== $('#results-map')) {
      handle.destroy();
      return;
    }
    mapHandle = handle;
    if(applicationMode)window.__atlasInspectMap=(lon,lat,zoom)=>mapHandle?.inspectLocation?.(lon,lat,zoom);
    mapHandle.update(currentMapState());
    updateMapStatus(handle.status || state.mapAssets);
    requestAnimationFrame(() => mapHandle?.resize());
    if (!allCandidates().length) state.mapView = null;
  })();
  mapMountPromise = task;
  try {
    await task;
  } catch (error) {
    if (generation === mapMountGeneration) {
      updateMapStatus({ renderer: 'unavailable', basemap: 'error', cells: 'error', buildings3dAvailable: false, message: 'No se pudo iniciar el mapa local.', detail: error?.message || String(error) });
    }
  } finally {
    if (generation === mapMountGeneration) mapMountPromise = null;
  }
}

function historyPage() {
  return `<section class="page-heading"><div><div class="eyebrow">HISTORIAL LOCAL</div><h1>Consultas recientes.</h1><p>Se conservan únicamente los ajustes de las últimas búsquedas en este navegador.</p></div><button class="secondary" data-action="clear-history" ${history.length ? '' : 'disabled'}>${icon('trash', 16)} Borrar historial</button></section><section class="history-list panel">${history.length ? history.map((item, index) => `<article class="history-item"><div class="history-item-icon">${icon('history', 23)}</div><div><span class="section-label">${escapeHtml(new Date(item.date).toLocaleString('es-ES', { dateStyle: 'medium', timeStyle: 'short' }))}</span><h3>${escapeHtml(item.text)}</h3><p>${escapeHtml(item.galleryIds.join(', '))} · ${escapeHtml(processingLabel(item.processingMode))} · Top-10</p></div><button class="secondary" data-restore="${index}">Recuperar ${icon('arrow', 15)}</button></article>`).join('') : `<div class="empty-state">${icon('history', 38)}<h2>Aún no hay consultas</h2><p>Haz una búsqueda para poder recuperarla después.</p><button class="primary" data-page="explore">Empezar a explorar ${icon('arrow', 17)}</button></div>`}</section>`;
}

function openModal(content) {
  $('#modal').innerHTML = `<button class="modal-close icon-button" data-action="close-modal" aria-label="Cerrar ventana">${icon('close')}</button>${content}`;
  $('#modal').showModal();
}

function showDetail(key) {
  const candidate = allCandidates().find(row => row.key === key);
  if (!candidate) return;
  const response = state.request.response;
  const visual = response?.visualPostprocessing;
  const visualText = visual?.status === 'applied'
    ? 'El postprocesador experimental aplicó evidencia Qwen3-VL precalculada; no ejecutó el modelo visual en línea.'
    : visual?.status === 'fallback_baseline'
      ? 'Sin evidencia precalculada compatible: se conserva exactamente el ranking CrossText2Loc.'
      : 'Postprocesamiento visual no configurado: se conserva CrossText2Loc.';
  openModal(`<div class="modal-content settings-content"><span class="section-label">CANDIDATO RECUPERADO · TOP-${candidate.rank}</span><h2 id="modal-title">${escapeHtml(candidate.id)}</h2><p class="muted">${escapeHtml(galleryLabel(candidate.galleryId))}</p><div class="coordinate-row">${icon('pin', 16)} <code>${candidate.lat.toFixed(7)}, ${candidate.lon.toFixed(7)}</code><button class="text-button" data-copy="${escapeHtml(candidate.key)}">${icon('copy', 14)} Copiar</button></div><h3>Puntuación de similitud coseno CT2L</h3><div class="similarity-detail"><strong>${candidate.similarity.toFixed(6)}</strong></div><div class="unknown-note">${icon('info', 17)} La puntuación expresa similitud coseno; no es una probabilidad de acierto ni una confianza calibrada.</div><div class="visual-status">${icon('layers', 19)}<div><strong>CrossText2Loc + evidencia visual</strong><p>${escapeHtml(visualText)} Tiempo interno: ${Number(response?.timingsMs?.total || 0).toFixed(2)} ms.</p></div></div><a class="secondary full-width" href="https://www.openstreetmap.org/?mlat=${candidate.lat}&mlon=${candidate.lon}#map=18/${candidate.lat}/${candidate.lon}" target="_blank" rel="noopener noreferrer">Abrir en OpenStreetMap ${icon('arrow', 16)}</a></div>`);
}

function updateMapAction(action) {
  switch (action) {
    case 'mode-2d':
      state.mapMode = '2d';
      mapHandle?.setMode('2d');
      break;
    case 'mode-3d':
      if (!state.mapAssets.buildings3dAvailable) return;
      state.mapMode = '3d';
      mapHandle?.setMode('3d');
      break;
    case 'buildings':
      if (!state.mapAssets.buildings3dAvailable) return;
      state.showBuildings = !state.showBuildings;
      mapHandle?.setBuildings(state.showBuildings);
      break;
    case 'grid':
      if (state.mapAssets.cells !== 'ready') return;
      state.showGrid = !state.showGrid;
      mapHandle?.setGrid(state.showGrid);
      break;
    case 'north':
      mapHandle?.north();
      break;
    case 'reset':
      mapHandle?.reset();
      break;
    default:
      return;
  }
  render();
}

async function handleClick(event) {
  const button = event.target.closest('button');
  if (!button || button.disabled) return;
  const data = button.dataset;
  if (data.mobile) { state.mobileView = data.mobile; render(); document.querySelector(`[data-mobile="${data.mobile}"]`).focus({ preventScroll: true }); return; }
  if (data.mapAction) return updateMapAction(data.mapAction);
  if(data.action==='load-official-description'){const query=state.dialogue.catalogue?.queries?.find(row=>row.query_id===state.dialogue.queryId);if(!query)return;state.text=query.description_es;clearResults();render();toast('Descripción oficial cargada sin iniciar modelos.');return;}
  if(data.action==='load-adaptive-pilot'){const rows=state.dialogue.catalogue?.adaptive_sessions||[];const plan=rows.find(row=>row.experimental_query_id===state.dialogue.queryId)||state.dialogue.catalogue?.adaptive_policy;if(!plan?.description_es)return;state.dialogue.queryId=plan.experimental_query_id;state.dialogue.policyId=plan.policy_id||state.dialogue.policyId;state.text=plan.description_es;clearResults();render();toast('Entrada adaptativa cargada sin iniciar modelos.');return;}
  if (data.dropdown) { state.openSelect = state.openSelect === data.dropdown ? '' : data.dropdown; render(); queueMicrotask(() => (state.openSelect ? document.querySelector(`[data-select-id="${data.dropdown}"]`) : document.querySelector(`[data-dropdown="${data.dropdown}"]`))?.focus()); return; }
  if (data.selectId) { selectValue(data.selectId, data.selectValue); return; }
  if (data.page) return navigate(data.page);
  if (data.example !== undefined) { state.text = examples[Number(data.example)].text; clearResults(); render(); return; }
  if (data.select) { selectCandidate(data.select, { flyTo: true }); return; }
  if (data.detail) return showDetail(data.detail);
  if (data.restore !== undefined) {
    const item = history[Number(data.restore)];
    if (!item) return;
    clearResults();
    state.text = item.text;
    const available = new Set(state.capabilities.data?.galleries?.map(gallery => gallery.gallery_id) || []);
    const restored = item.galleryIds.filter(id => available.has(id));
    if (!restored.length) { toast('La galería guardada ya no está disponible.'); return; }
    state.galleryIds = restored;
    state.processingMode = item.processingMode;
    state.topK = 10;
    navigate('explore');
    toast('Consulta recuperada.');
    return;
  }
  if (data.copy) {
    const candidate = allCandidates().find(item => item.key === data.copy);
    if (!candidate) return;
    try { await navigator.clipboard.writeText(`${candidate.lat}, ${candidate.lon}`); toast('Coordenadas copiadas.'); }
    catch { toast(`Coordenadas: ${candidate.lat}, ${candidate.lon}`); }
    return;
  }
  switch (data.action) {
    case 'open-historical-replay': await openHistoricalReplay();break;
    case 'save-historical-translation': await submitHistoricalTranslation();break;
    case 'save-supervised-translation': await submitSupervisedVisualAction('manual');break;
    case 'review-dq-visual': await submitSupervisedVisualAction(data.kind,data.approved==='true');break;
    case 'open-dialogue': state.freetext.dialogueOpen=true;render();break;
    case 'close-dialogue': state.freetext.dialogueOpen=false;render();break;
    case 'toggle-ranking': state.freetext.rankingOpen=!state.freetext.rankingOpen;render();break;
    case 'toggle-dialogue': state.freetext.panelCollapsed=!state.freetext.panelCollapsed;render();break;
    case 'new-freetext-search': resetFreeTextSession();break;
    case 'cancel-prepared-session': await cancelPreparedSession();break;
    case 'retry-freetext-recovery': if(state.freetext.session?.session_id)await syncFreeTextSession(state.freetext.session.session_id,()=>true,{reconcileEvents:true});else await recoverFreeTextSession(state.freetext.selectedPolicy);break;
    case 'stop-dq-dialogue': operationModalReturnFocus='#freetext-answer';await submitFreeTextAnswer({stop:true});break;
    case 'close-modal': $('#modal').close(); break;
    case 'cancel': cancelSearch(); render(); toast('Espera cancelada. La inferencia del servidor puede continuar.'); break;
    case 'retry-capabilities': loadCapabilities(); break;
    case 'clear-history': openModal('<div class="modal-content settings-content"><h2 id="modal-title">¿Borrar el historial local?</h2><p class="muted">Se eliminarán las consultas guardadas en este navegador.</p><div class="modal-actions"><button class="secondary" data-action="close-modal">Conservar</button><button class="primary" data-action="confirm-clear">Borrar historial</button></div></div>'); break;
    case 'confirm-clear': history = []; persist(); $('#modal').close(); render(); toast('Historial borrado.'); break;
    case 'help': openModal(`<div class="modal-content settings-content"><span class="section-label">SOBRE EL SISTEMA</span><h2 id="modal-title">Geolocalización textual</h2><p>La descripción se codifica con CrossText2Loc y se compara con la galería OSM de Madrid.</p><div class="help-step"><span>01</span><p>Describe el entorno y selecciona la resolución.</p></div><div class="help-step"><span>02</span><p>Revisa candidatos, celdas y coordenadas WGS84.</p></div><div class="unknown-note">${icon('info', 18)} La similitud coseno no es una probabilidad y el Top-1 no confirma tu ubicación.</div><p class="small muted">El mapa es una herramienta de exploración; las celdas no son ground truth.</p></div>`); break;
  }
  if(data.freetextQuick){state.freetext.answer=freeTextQuickLiteral(data.freetextQuick);render();queueMicrotask(()=>{const input=$('#freetext-answer');if(input){input.focus();input.setSelectionRange(input.value.length,input.value.length);}});}
  if(data.pilotTranslation){await submitPilotTranslationDecision(data.pilotTranslation);}
}

state.page = ['explore', 'history'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'explore';
shell();
