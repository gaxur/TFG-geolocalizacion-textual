const DEFAULT_BASE_URL = '/api/v1';

export class AtlasApiError extends Error {
  constructor(message, { code = 'NETWORK_ERROR', status = 0, requestId = '', cause } = {}) {
    super(message, { cause });
    this.name = 'AtlasApiError';
    this.code = code;
    this.status = status;
    this.requestId = requestId;
  }
}

const trimSlash = value => String(value || DEFAULT_BASE_URL).replace(/\/$/, '');

export async function parseJsonResponse(response) {
  const requestId = response.headers?.get?.('x-request-id') || '';
  let body;
  const contentType=String(response.headers?.get?.('content-type')||'').toLowerCase();
  try { body = await response.json(); }
  catch (cause) {
    const proxyLike=[502,503,504].includes(response.status)||contentType.includes('text/html');
    throw new AtlasApiError(proxyLike?'El proxy perdió la respuesta del backend; se comprobará si la operación quedó persistida.':'El servicio devolvió una respuesta que no es JSON válido.', { code:proxyLike?'UPSTREAM_RESPONSE_LOST':'INVALID_API_RESPONSE', status: response.status, requestId, cause });
  }
  if (!response.ok) {
    const error = body?.error || body?.detail;
    throw new AtlasApiError(error?.message || 'El servicio no pudo completar la petición.', {
      code: error?.code || `HTTP_${response.status}`,
      status: response.status,
      requestId: error?.request_id || requestId,
    });
  }
  return body;
}

export async function fetchJson(path, { baseUrl = DEFAULT_BASE_URL, method = 'GET', body, signal, timeoutMs = 20000, fetchImpl = fetch, headers = {} } = {}) {
  const timeout = new AbortController();
  const timer = setTimeout(() => timeout.abort('timeout'), timeoutMs);
  const combined = signal ? AbortSignal.any([signal, timeout.signal]) : timeout.signal;
  try {
    const response = await fetchImpl(`${trimSlash(baseUrl)}${path}`, {
      method,
      signal: combined,
      headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}), ...headers },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    return await parseJsonResponse(response);
  } catch (error) {
    if (error?.name === 'AbortError') {
      const timedOut = timeout.signal.aborted && !signal?.aborted;
      if (timedOut) throw new AtlasApiError('La petición ha superado el tiempo de espera.', { code: 'TIMEOUT', cause: error });
      throw error;
    }
    if (error instanceof AtlasApiError) throw error;
    throw new AtlasApiError('No se pudo conectar con el servicio de recuperación.', { code: 'NETWORK_ERROR', cause: error });
  } finally {
    clearTimeout(timer);
  }
}

export function getCapabilities(options = {}) {
  return fetchJson('/capabilities', options).then(validateCapabilities);
}

export function retrieve(request, options = {}) {
  return fetchJson('/retrievals', { ...options, method: 'POST', body: request });
}

export function getDialogueQueries(options = {}) {
  return fetchJson('/dialogue/queries', options);
}
export function getDialogueVariants(options={}){return fetchJson('/dialogue/variants',options);}

export function startDialogue(request, options = {}) {
  return fetchJson('/dialogue/sessions', { ...options, method: 'POST', body: request });
}

export function getDialogueSession(sessionId, options = {}) {
  return fetchJson(`/dialogue/sessions/${encodeURIComponent(sessionId)}`, options);
}

export function answerDialogue(sessionId, request, options = {}) {
  return fetchJson(`/dialogue/sessions/${encodeURIComponent(sessionId)}/answers`, { ...options, method: 'POST', body: request });
}
export function getFreeTextPilot(options={}){return fetchJson('/dialogue-freetext/pilot',options);}
export function getFreeTextPilots(options={}){return fetchJson('/dialogue-freetext/pilots',options);}
export function startFreeText(request,options={}){const operationId=request?.client_operation_id;return fetchJson('/dialogue-freetext/sessions',{...options,method:'POST',body:request,headers:{...(options.headers||{}),...(operationId?{'Idempotency-Key':operationId}:{})}});}
export function getFreeTextSession(sessionId,options={}){return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}`,options);}
export function getApplicationSessionByOperation(operationId,options={}){return fetchJson(`/dialogue-freetext/application/operations/${encodeURIComponent(operationId)}`,options);}
export function getDQIterativeSessionByOperation(operationId,options={}){return fetchJson(`/dialogue-freetext/iterative/operations/${encodeURIComponent(operationId)}`,options);}
export function prepareDQIterative(request,options={}){const operationId=request?.client_operation_id;return fetchJson('/dialogue-freetext/iterative/preparations',{...options,method:'POST',body:request,headers:{...(options.headers||{}),...(operationId?{'Idempotency-Key':operationId}:{})}});}
export function startHistoricalReplay(operationId, options={}) {
  return fetchJson('/dialogue-freetext/iterative/historical-replays',{...options,method:'POST',body:{client_operation_id:operationId},headers:{...(options.headers||{}),'Idempotency-Key':operationId}});
}
export function saveHistoricalTranslation(sessionId, request, options={}) {
  return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/historical-translation`,{...options,method:'POST',body:request});
}
export function answerFreeText(sessionId,request,options={}){const operationId=request?.client_operation_id;return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/answers`,{...options,method:'POST',body:request,headers:{...(options.headers||{}),...(operationId?{'Idempotency-Key':operationId}:{})}});}
export function stopDQIterative(sessionId,request,options={}){const operationId=request?.client_operation_id;return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/stop`,{...options,method:'POST',body:request,headers:{...(options.headers||{}),...(operationId?{'Idempotency-Key':operationId}:{})}});}
export function decidePilotTranslation(sessionId,request,options={}){return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/pilot-translation-decisions`,{...options,method:'POST',body:request});}
export function submitDQVisualAction(sessionId, kind, request, options={}) {
  const leaf={panel:'panel-reviews',question:'question-reviews',manual:'visual-translation'}[kind];
  if(!leaf)throw new TypeError('Acción visual desconocida.');
  return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/${leaf}`,{...options,method:'POST',body:request});
}
export function cancelDQIterative(sessionId,request,options={}){return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/cancel`,{...options,method:'POST',body:request});}
export function getFreeTextEvents(sessionId,options={}){return fetchJson(`/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/events`,options);}
export function freeTextEventStreamUrl(sessionId,{baseUrl=DEFAULT_BASE_URL,after}={}){const suffix=after?`&after=${encodeURIComponent(after)}`:'';return `${String(baseUrl).replace(/\/$/,'')}/dialogue-freetext/sessions/${encodeURIComponent(sessionId)}/events/stream?follow=true${suffix}`;}
export function getDevelopmentQueries(options={}){return fetchJson('/dialogue-development/queries',options);}
export function prepareDevelopmentSession(request,options={}){return fetchJson('/dialogue-development/sessions',{...options,method:'POST',body:request});}
export function getDevelopmentSession(sessionId,{operatorView=true,...options}={}){return fetchJson(`/dialogue-development/sessions/${encodeURIComponent(sessionId)}?operator_view=${operatorView?'true':'false'}`,options);}
export function answerDevelopmentSession(sessionId,request,options={}){return fetchJson(`/dialogue-development/sessions/${encodeURIComponent(sessionId)}/answers`,{...options,method:'POST',body:request});}

export const apiBaseUrl = import.meta.env?.VITE_ATLAS_API_BASE_URL || DEFAULT_BASE_URL;

function validateCapabilities(document) {
  if (document?.schema_version !== '1.0' || document?.api_version !== 'v3-experimental' || !Array.isArray(document.retrievers) || !Array.isArray(document.galleries) || !Array.isArray(document.processing_modes)) throw new AtlasApiError('La respuesta de capacidades no es válida.', { code: 'INVALID_API_RESPONSE' });
  const bbox = document.search_area?.bbox;
  if (document.search_area?.crs !== 'EPSG:4326' || typeof document.search_area.region_id !== 'string' || !bbox || !['north', 'south', 'east', 'west'].every(key => Number.isFinite(bbox[key])) || !(bbox.south < bbox.north && bbox.west < bbox.east) || bbox.south < -90 || bbox.north > 90 || bbox.west < -180 || bbox.east > 180) throw new AtlasApiError('La respuesta de capacidades no contiene un ámbito geográfico válido.', { code: 'INVALID_API_RESPONSE' });
  const galleries = document.galleries.map(item => {
    if (!item || typeof item.gallery_id !== 'string' || !item.gallery_id || !Number.isInteger(item.candidate_count) || item.candidate_count < 1) throw new AtlasApiError('La respuesta de capacidades contiene una galería inválida.', { code: 'INVALID_API_RESPONSE' });
    return item;
  });
  if (new Set(galleries.map(item => item.gallery_id)).size !== galleries.length) throw new AtlasApiError('La respuesta de capacidades contiene galerías duplicadas.', { code: 'INVALID_API_RESPONSE' });
  const modes = document.processing_modes;
  if (modes.length !== 2 || new Set(modes.map(item => item?.id)).size !== 2 || modes.some(item => !['no_llm','with_llm'].includes(item?.id) || typeof item.available !== 'boolean' || !['es_original','en_cartographic'].includes(item.variant))) throw new AtlasApiError('La respuesta de capacidades contiene modos inválidos.', { code: 'INVALID_API_RESPONSE' });
  return document;
}
