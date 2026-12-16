// Comprobación E2E sin dependencias de test: build Vite + API fake + Chrome CDP.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const projectRoot = path.resolve(root, '..');
const dist = path.join(root, 'dist');
const configuredMapAssets = process.env.MVP_MAP_ASSETS_DIR || './data/processed/map-assets';
const mapAssetsRoot = path.isAbsolute(configuredMapAssets)
  ? configuredMapAssets
  : path.resolve(projectRoot, configuredMapAssets);
const configuredMapContext = process.env.MVP_MAP_CONTEXT_DIR || './results/generated/map-assets-context-2000m';
const mapContextRoot = path.isAbsolute(configuredMapContext)
  ? configuredMapContext
  : path.resolve(projectRoot, configuredMapContext);
const localPmtilesPath = path.join(mapContextRoot, 'madrid-context-2000m.pmtiles');
const localPmtilesProvenancePath = `${localPmtilesPath}.provenance.json`;
const hasLocalPmtiles = fs.existsSync(localPmtilesPath) && fs.statSync(localPmtilesPath).isFile();
const localPmtilesTileDataOffset = hasLocalPmtiles
  ? Number(fs.readFileSync(localPmtilesPath).readBigUInt64LE(56))
  : null;
const output = path.join(root, 'test-results');
fs.mkdirSync(output, { recursive: true });
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'atlas-browser-'));
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.geojson': 'application/geo+json' };
const apiRequests = [];
const externalMapRequests = [];
const pmtilesRangeRequests = [];
const mapContextRequests = [];
const cellCollections = new Map();
const localMapManifestPath = path.join(mapAssetsRoot, 'map-assets.json');
const hasLocalCells = fs.existsSync(localMapManifestPath) &&
  fs.existsSync(path.join(mapAssetsRoot, 'cells-25m.geojson')) &&
  fs.existsSync(path.join(mapAssetsRoot, 'cells-50m.geojson'));
const realMapManifest = hasLocalCells ? JSON.parse(fs.readFileSync(localMapManifestPath, 'utf8')) : null;

function testCells(galleryId) {
  if (cellCollections.has(galleryId)) return cellCollections.get(galleryId);
  const size = galleryId === 'madrid-25m' ? 25 : 50;
  const count = size === 25 ? 1115 : 253;
  const step = 0.00016;
  const features = Array.from({ length: count }, (_, index) => {
    const candidateId = `${galleryId}-candidate-${index + 1}`;
    const candidateKey = `${galleryId}:${candidateId}`;
    const west = -3.7088 + (index % 50) * step;
    const south = 40.4121 + Math.floor(index / 50) * step;
    const east = west + 0.00006;
    const north = south + 0.00006;
    return {
      type: 'Feature', id: candidateKey,
      properties: {
        candidate_key: candidateKey, candidate_id: candidateId, gallery_id: galleryId, cell_size_m: size,
        center_latitude: south + 0.00003, center_longitude: west + 0.00003,
      },
      geometry: { type: 'Polygon', coordinates: [[[west, south], [east, south], [east, north], [west, north], [west, south]]] },
    };
  });
  const collection = { type: 'FeatureCollection', name: `${galleryId}-synthetic-browser-fixture`, features };
  cellCollections.set(galleryId, collection);
  return collection;
}

function cellsForGallery(galleryId) {
  if (!realMapManifest) return testCells(galleryId);
  if (!cellCollections.has(galleryId)) {
    const gallery = realMapManifest.galleries[galleryId];
    const file = path.join(mapAssetsRoot, gallery.geojson_file);
    cellCollections.set(galleryId, JSON.parse(fs.readFileSync(file, 'utf8')));
  }
  return cellCollections.get(galleryId);
}

const syntheticMapAssets = {
  schema_version: '1.0', contract_version: 'madrid-map-assets-v1', region_id: 'madrid_pilot',
  region_bbox_wgs84: { north: 40.42, south: 40.412, east: -3.699, west: -3.709 },
  catalog_version: 'madrid-pilot-grid-v1', catalog_config_file: 'test-fixture',
  catalog_config_sha256: 'a'.repeat(64), osm_snapshot_id: null,
  source_mode: 'browser-test-only-synthetic-fixture',
  galleries: Object.fromEntries(['madrid-25m', 'madrid-50m'].map((galleryId, index) => {
    const size = index === 0 ? 25 : 50;
    const geojson = testCells(galleryId);
    return [galleryId, {
      candidate_count: geojson.features.length, cell_size_m: size, grid_hash: 'a467049559fd',
      manifest_id: `madrid-pilot-grid-v1-s${size}-l${size}`, manifest_sha256: 'b'.repeat(64),
      expected_f4_manifest_sha256: 'b'.repeat(64), f4_manifest_sha256: null,
      osm_snapshot_id: null, geojson_file: `cells-${size}m.geojson`, geojson_sha256: 'c'.repeat(64),
      geometry_crs: 'EPSG:4326', construction_crs: 'EPSG:25830', canonical_f1_geometry_match: true,
    }];
  })),
  geometry_attribution: 'Fixture sintética solo para pruebas de software.',
  basemap_attribution_required: '© OpenStreetMap contributors · ODbL 1.0',
  basemap: { file: 'madrid.pmtiles', expected_tile_schema: 'madrid-osm-explicit-height-v1', status: 'not-included-in-test-fixture', offline_only: true },
};
const mapAssets = realMapManifest || syntheticMapAssets;
const candidateAt = (galleryId, index) => cellsForGallery(galleryId).features[index];
const candidateKeyAt = (galleryId, index) => `${galleryId}:${candidateAt(galleryId, index).properties.candidate_id}`;

function fakeRetrieval(body) {
  const galleryCount = mapAssets.galleries[body.gallery_id]?.candidate_count || (body.gallery_id === 'madrid-25m' ? 1115 : 253);
  const collection = cellsForGallery(body.gallery_id);
  const results = Array.from({ length: body.top_k }, (_, index) => {
    const properties = collection.features[index].properties;
    return {
      rank: index + 1,
      candidate_id: properties.candidate_id,
      latitude: properties.center_latitude,
      longitude: properties.center_longitude,
      cosine_similarity: .31 - index * .01,
    };
  });
  const effectiveQuery = { ...body.query, text: body.processing_mode === 'with_llm' ? 'In a mapped square near a station.' : body.query.text, language: body.processing_mode === 'with_llm' ? 'en' : body.query.language };
  const processing = {
    mode: body.processing_mode,
    variant: body.processing_mode === 'with_llm' ? 'en_cartographic' : 'es_original',
    effective_query: effectiveQuery,
    transformer: body.processing_mode === 'with_llm' ? { model_id: 'Qwen/Qwen3-8B', revision: 'b968826d9c46dd6066d109eabc6255188de91218', prompt_version: 'f53b-text-transform-v2' } : null,
  };
  return {
    schema_version: '1.0', contract_version: 'atlas-experimental-retrieval-response-v3', query: body.query,
    processing,
    model: { name: 'CLIP-L/14@336', checkpoint_sha256: 'd'.repeat(64) },
    retrievals: [{
      gallery_id: body.gallery_id, visual_dataset_id: `visual-${body.gallery_id}`, embedding_dataset_id: `embedding-${body.gallery_id}`,
      gallery_count: galleryCount, requested_k: body.top_k, effective_k: body.top_k,
      ranking_method: 'exhaustive_cosine', tie_break: 'candidate_id_ascending',
      results,
    }],
    timings_ms: { transformation: body.processing_mode === 'with_llm' ? 3500 : 0, text_encoding: 10, ranking_by_gallery: { [body.gallery_id]: 1 }, total: body.processing_mode === 'with_llm' ? 3512 : 12 },
    visual_postprocessing: { status: 'disabled', source: 'precomputed', request_id: `browser-${body.query.query_id}`, reason: null, model: null, policy_id: null, baseline_results: results, final_results: results, evidence: [] },
  };
}

const server = http.createServer((request, response) => {
  const url = new URL(request.url, 'http://localhost');
  if (url.pathname.startsWith('/map-context/')) mapContextRequests.push(url.pathname);
  if (url.pathname === '/map-assets/map-assets.json') {
    response.writeHead(200, { 'Content-Type': 'application/json' });
    response.end(JSON.stringify(mapAssets));
    return;
  }
  const cellsFile = /^\/map-assets\/cells-(25|50)m\.geojson$/.exec(url.pathname);
  if (cellsFile) {
    const galleryId = `madrid-${cellsFile[1]}m`;
    response.writeHead(200, { 'Content-Type': 'application/geo+json' });
    response.end(JSON.stringify(cellsForGallery(galleryId)));
    return;
  }
  if (url.pathname === '/map-context/madrid-context-2000m.pmtiles') {
    if (!hasLocalPmtiles) {
      response.writeHead(404, { 'Content-Type': 'text/plain' });
      response.end('PMTiles real ausente; prueba limitada a la ruta sin basemap');
      return;
    }
    const size = fs.statSync(localPmtilesPath).size;
    const match = /^bytes=(\d+)-(\d*)$/.exec(request.headers.range || '');
    if (request.headers.range && !match) {
      response.writeHead(416, { 'Accept-Ranges': 'bytes', 'Content-Range': `bytes */${size}` }).end();
      return;
    }
    const start = match ? Number(match[1]) : 0;
    const end = match ? Math.min(match[2] ? Number(match[2]) : size - 1, size - 1) : size - 1;
    if (start >= size || end < start) {
      response.writeHead(416, { 'Accept-Ranges': 'bytes', 'Content-Range': `bytes */${size}` }).end();
      return;
    }
    const status = match ? 206 : 200;
    const headers = {
      'Accept-Ranges': 'bytes',
      'Content-Type': 'application/vnd.pmtiles',
      'Content-Length': end - start + 1,
    };
    if (match) {
      headers['Content-Range'] = `bytes ${start}-${end}/${size}`;
      pmtilesRangeRequests.push({ start, end });
    }
    response.writeHead(status, headers);
    if (request.method === 'HEAD') response.end();
    else fs.createReadStream(localPmtilesPath, { start, end }).pipe(response);
    return;
  }
  if (url.pathname === '/map-context/madrid-context-2000m.pmtiles.provenance.json') {
    if (!hasLocalPmtiles || !fs.existsSync(localPmtilesProvenancePath)) {
      response.writeHead(404, { 'Content-Type': 'text/plain' });
      response.end('Provenance PMTiles no incluida en fixture de navegador');
      return;
    }
    response.writeHead(200, { 'Content-Type': 'application/json' });
    response.end(fs.readFileSync(localPmtilesProvenancePath));
    return;
  }
  if (url.pathname === '/api/v1/capabilities') {
    response.writeHead(200, { 'Content-Type': 'application/json' });
     response.end(JSON.stringify({ schema_version: '1.0', api_version: 'v3-experimental', retrievers: [{ id: 'crosstext2loc', available: true, scores_are_probabilities: false }], processing_modes:[{id:'no_llm',available:true,variant:'es_original'},{id:'with_llm',available:true,variant:'en_cartographic',experimental:true}], postprocessing_capabilities:[{id:'topn_visual_promotion',available:false,enabled:false,source:null,online_inference:false}], pipeline_progress:{transport:'sse',endpoint_template:'/api/v1/progress/{query_id}',stages:[{id:'llm',available:true},{id:'crosstext2loc',available:true},{id:'vlm',available:false,online_inference:false},{id:'dialoguevpr',available:false,reason:'not_integrated_in_mvp_endpoint'}]}, galleries: [{ gallery_id: 'madrid-50m', candidate_count: 253 }, { gallery_id: 'madrid-25m', candidate_count: 1115 }], search_area: { region_id: 'madrid_pilot', crs: 'EPSG:4326', bbox: { north: 40.42, south: 40.412, east: -3.699, west: -3.709 } }, supported_languages: { policy_status: 'experimental', accepted_codes: ['es'] } }));
    return;
  }
  if (url.pathname === '/api/v1/retrievals' && request.method === 'POST') {
    let raw = '';
    request.on('data', chunk => raw += chunk);
    request.on('end', () => {
      const body = JSON.parse(raw);
      apiRequests.push(body);
      if (body.query.text === 'trigger-busy') {
        response.writeHead(503, { 'Content-Type': 'application/json' });
        response.end(JSON.stringify({ error: { code: 'RUNTIME_BUSY', message: 'busy', request_id: body.query.query_id } }));
        return;
      }
      const send = () => {
        if (response.destroyed || response.writableEnded) return;
        response.writeHead(200, { 'Content-Type': 'application/json', 'X-Request-ID': body.query.query_id });
        response.end(JSON.stringify(fakeRetrieval(body)));
      };
      if (body.query.text === 'trigger-slow') setTimeout(send, 1200).unref();
      else send();
    });
    return;
  }
  const relative = decodeURIComponent(url.pathname);
  const file = path.resolve(dist, '.' + (relative === '/' ? '/index.html' : relative));
  if (!file.startsWith(dist + path.sep) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { response.writeHead(404); response.end(); return; }
  response.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(response);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const baseUrl = `http://127.0.0.1:${server.address().port}`;
const candidates = process.platform === 'win32' ? ['C:/Program Files/Google/Chrome/Application/chrome.exe'] : ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'];
const chromePath = process.env.CHROME_PATH || candidates.find(candidate => fs.existsSync(candidate));
if (!chromePath) throw new Error('No se encontró Chrome/Chromium. Define CHROME_PATH.');
const browser = spawn(chromePath, ['--headless=new', '--no-sandbox', '--no-first-run', '--no-default-browser-check', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
let launchError, ws;
browser.on('error', error => { launchError = error; });
try {
  for (let i = 0; i < 100 && !fs.existsSync(path.join(profile, 'DevToolsActivePort')); i++) { if (launchError) throw launchError; await delay(100); }
  if (!fs.existsSync(path.join(profile, 'DevToolsActivePort'))) throw new Error('Chromium no publicó el puerto de DevTools.');
  const port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0];
  const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  ws = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
  await new Promise(resolve => ws.addEventListener('open', resolve, { once: true }));
  let id = 0;
   const pending = new Map(), errors = [], failedRequests = [], requestUrls = new Map();
   ws.addEventListener('message', event => {
     const data = JSON.parse(event.data);
      if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails.exception?.description || data.params.exceptionDetails.text);
      if (data.method === 'Network.requestWillBeSent') {
        try {
          const requestUrl = new URL(data.params.request.url);
          requestUrls.set(data.params.requestId, requestUrl.href);
          if (['http:', 'https:'].includes(requestUrl.protocol) && requestUrl.origin !== baseUrl) externalMapRequests.push(requestUrl.href);
        } catch { /* data/blob URLs are not external cartographic requests. */ }
      }
      if (data.method === 'Network.loadingFailed') failedRequests.push({ url: requestUrls.get(data.params.requestId), error: data.params.errorText, canceled: data.params.canceled });
     const item = pending.get(data.id);
     if (item) { pending.delete(data.id); data.error ? item.reject(new Error(JSON.stringify(data.error))) : item.resolve(data.result); }
   });
  const send = (method, params = {}) => new Promise((resolve, reject) => { pending.set(++id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); });
   const evaluate = async expression => { const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails)); return result.result.value; };
   const click = selector => evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
   const fill = text => evaluate(`document.querySelector('#description').value=${JSON.stringify(text)};document.querySelector('#description').dispatchEvent(new Event('input',{bubbles:true}))`);
   const capture = async filename => {
     const image = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
     fs.writeFileSync(path.join(output, filename), Buffer.from(image.data, 'base64'));
   };
  const waitFor = async expression => {
    for (let attempt = 0; attempt < 120; attempt += 1) {
      if (await evaluate(expression)) return;
      await delay(100);
    }
    throw new Error(`Timeout: ${expression}; frontend: ${JSON.stringify(errors)}; red: ${JSON.stringify(failedRequests)}`);
  };
  const waitForRanking = async galleryId => {
    await waitFor(`document.querySelectorAll('.result-card').length === 10 &&
      document.querySelector('#results-map')?.dataset.mapCellCount === '10'`);
    const expected = cellsForGallery(galleryId).features.slice(0, 10).map(row => row.properties.candidate_id);
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('.result-card h3'), node => node.textContent)`), expected);
    assert.equal(await evaluate(`document.querySelectorAll('.map-result-marker').length`), 10);
    assert.equal(await evaluate(`document.querySelectorAll('#results-map canvas.maplibregl-canvas').length`), 1);
  };
  await send('Runtime.enable');
  await send('Page.enable');
  await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: `${baseUrl}/#explore` });
  await waitFor(`document.querySelector('#description') && !document.querySelector('[data-dropdown="gallery"]').disabled`);
  await waitFor(`document.querySelector('#results-map')?.dataset.renderer === 'maplibre' &&
    document.querySelectorAll('#results-map canvas.maplibregl-canvas').length === 1`);
  assert.match(await evaluate(`document.querySelector('.service-badge').textContent`), /CrossText2Loc/);
  assert.equal(await evaluate(`document.querySelectorAll('.result-card').length`), 0);

  await fill('Una plaza amplia rodeada de edificios y calles estrechas');
  await click('.search-button');
  await waitForRanking('madrid-50m');
  assert.equal(apiRequests.length, 1);
  assert.equal(apiRequests[0].contract_version, 'atlas-experimental-retrieval-request-v2');
  assert.equal(apiRequests[0].gallery_id, 'madrid-50m');
  assert.equal(apiRequests[0].processing_mode, 'no_llm');
  assert.ok(!Object.hasOwn(apiRequests[0], 'ground_truth'));
  assert.match(await evaluate(`document.querySelector('.results-footnote').textContent`), /no es una probabilidad/);
  assert.match(await evaluate(`document.querySelector('.score-row').textContent`), /0\.3100/);
  const selectedKey = candidateKeyAt('madrid-50m', 1);
  await click(`[data-select="${selectedKey}"]`);
  await waitFor(`document.querySelector('#results-map')?.dataset.selectedKey === ${JSON.stringify(selectedKey)}`);
  assert.equal(await evaluate(`document.querySelector('.map-result-marker.is-selected').dataset.candidateKey`), selectedKey);
  await capture('exploracion-escritorio.png');

  await click('[data-dropdown="gallery"]');
  await click('[data-select-id="gallery"][data-select-value="madrid-25m"]');
  await click('[data-dropdown="processing"]');
  await click('[data-select-id="processing"][data-select-value="with_llm"]');
  await fill('Una descripción con una plaza y una estación cercana');
  await click('.search-button');
  await waitForRanking('madrid-25m');
  assert.equal(apiRequests[1].processing_mode, 'with_llm');
  assert.equal(apiRequests[1].gallery_id, 'madrid-25m');

  await send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await waitFor('document.documentElement.scrollWidth <= window.innerWidth');
  await click('[data-mobile="description"]');
  await click('[data-mobile="results"]');
  await waitForRanking('madrid-25m');
  await capture('exploracion-movil.png');
  await click('[data-mobile="description"]');
  await fill('trigger-busy');
  await click('.search-button');
  await waitFor(`document.querySelector('.service-state.error')?.textContent.includes('ocupado')`);
  await fill('trigger-slow');
  await click('.search-button');
  await waitFor(`Boolean(document.querySelector('[data-action="cancel"]'))`);
  for (let attempt = 0; apiRequests.length < 4 && attempt < 50; attempt += 1) await delay(20);
  assert.equal(apiRequests.length, 4);
  await click('[data-action="cancel"]');
  await waitFor(`document.querySelector('#toast')?.textContent.includes('cancelada')`);
  await fill('trigger-busy');
  await click('.search-button');
  await waitFor(`document.querySelector('.service-state.error')?.textContent.includes('ocupado')`);
  await delay(1400);
  assert.equal(await evaluate(`document.querySelectorAll('.result-card').length`), 0);
  assert.equal(new Set(apiRequests.map(request => request.query.query_id)).size, 5);
  assert.ok(mapContextRequests.includes('/map-context/madrid-context-2000m.pmtiles'));
  if (hasLocalPmtiles) {
    assert.ok(mapContextRequests.includes('/map-context/madrid-context-2000m.pmtiles.provenance.json'));
    assert.ok(pmtilesRangeRequests.some(range => range.end >= localPmtilesTileDataOffset));
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(externalMapRequests, []);
  console.log(`OK: Top-10 en dos galerías, mapa ${hasLocalCells ? 'F1 real' : 'de prueba'}, escritorio y móvil, error, cancelación y cero peticiones externas.`);
} finally {
  ws?.close(); browser.kill(); server.close();
}
