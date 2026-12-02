import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createReadStream, existsSync, mkdtempSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { createServer, request } from 'node:http';
import { dirname, extname, resolve, sep } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';

const [root, profilePath, output, socketPath, session] = process.argv.slice(2);
const profile = JSON.parse(readFileSync(profilePath));
const files = profile.files;
const dist = resolve(dirname(output), 'frontend-operational-build');
const mime = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml',
  '.html': 'text/html', '.json': 'application/json', '.geojson': 'application/geo+json',
  '.pmtiles': 'application/octet-stream', '.png': 'image/png', '.jpg': 'image/jpeg' };
const requests = [];
const server = createServer((incoming, response) => {
  const path = new URL(incoming.url, 'http://localhost').pathname;
  if (!['GET', 'HEAD'].includes(incoming.method)) return response.writeHead(405).end();
  if (path.startsWith('/api/v1/')) {
    const upstream = request({ socketPath, path: incoming.url, method: incoming.method,
      headers: incoming.headers }, result => {
      response.writeHead(result.statusCode, result.headers);
      result.pipe(response);
    });
    upstream.on('error', () => response.writeHead(502).end());
    upstream.end();
    return;
  }
  const name = path.split('/').at(-1);
  const isMapAsset = path.startsWith('/map-assets/');
  if (isMapAsset && !Object.hasOwn(files, name)) return response.writeHead(404).end();
  const file = isMapAsset ? resolve(root, files[name].path) : resolve(dist, '.' + (path === '/' ? '/index.html' : path));
  if (!isMapAsset && !file.startsWith(dist + sep)) return response.writeHead(404).end();
  let metadata;
  try { metadata = statSync(file); } catch { return response.writeHead(404).end(); }
  if (!metadata.isFile()) return response.writeHead(404).end();
  const range = /^bytes=(\d+)-(\d*)$/.exec(incoming.headers.range || '');
  const start = range ? Number(range[1]) : 0;
  const end = range?.[2] ? Math.min(metadata.size - 1, Number(range[2])) : metadata.size - 1;
  if (start > end) return response.writeHead(416, { 'Content-Range': `bytes */${metadata.size}` }).end();
  const status = range ? 206 : 200;
  response.writeHead(status, {
    'Content-Type': mime[extname(file)] || 'application/octet-stream',
    'Content-Length': end - start + 1, 'Accept-Ranges': 'bytes',
    ...(range ? { 'Content-Range': `bytes ${start}-${end}/${metadata.size}` } : {}),
  });
  if (isMapAsset) requests.push({ name, status });
  if (incoming.method === 'HEAD') response.end();
  else createReadStream(file, { start, end }).pipe(response);
});
server.listen(0, '127.0.0.1');
await once(server, 'listening');
const url = `http://127.0.0.1:${server.address().port}`;
const api = await fetch(`${url}/api/v1/dialogue/sessions/${session}`);
assert.equal(api.status, 200);
const outcome = await api.json();
assert.equal(outcome.status, 'completed');
const final = outcome.final_ranking;
const groups = final.spatial_consensus?.features ?? [];
const catalog = JSON.parse(readFileSync(resolve(root, files['cells-centro-retiro-50m.geojson'].path)));
const cells = new Map(catalog.features.map(cell => [cell.properties.candidate_id, cell.geometry]));
assert.equal(final.results.length, 10);
assert.ok(final.results.every(row => cells.get(row.candidate_id)?.type === 'Polygon'));

const chromeProfile = mkdtempSync('/tmp/atlas-e3-browser-');
const chrome = spawn(process.env.CHROME_PATH || '/usr/bin/chromium', [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--disable-background-networking', '--disable-component-update', '--no-first-run',
  '--remote-debugging-port=0', `--user-data-dir=${chromeProfile}`, 'about:blank',
], { stdio: 'ignore' });
let socket, chromeError;
chrome.on('error', error => { chromeError = error; });
const evidence = {}, errors = [];
async function until(predicate, description) {
  for (let attempt = 0; attempt < 160; attempt++) {
    const result = await predicate();
    if (result) return result;
    await delay(100);
  }
  throw Error(`Tiempo agotado en ${description}`);
}

try {
  const portFile = resolve(chromeProfile, 'DevToolsActivePort');
  await until(() => {
    if (chromeError) throw chromeError;
    if (chrome.exitCode !== null) throw Error(`Chromium salió con código ${chrome.exitCode}`);
    return existsSync(portFile);
  }, 'DevTools');
  const devtools = readFileSync(portFile, 'utf8').split('\n')[0];
  const tabs = await (await fetch(`http://127.0.0.1:${devtools}/json`)).json();
  socket = new WebSocket(tabs.find(tab => tab.type === 'page').webSocketDebuggerUrl);
  await once(socket, 'open');
  const pending = new Map();
  let next = 0;
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.text);
    if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error') {
      errors.push(message.params.args.map(item => item.value ?? item.description).join(' '));
    }
    const handler = pending.get(message.id);
    if (!handler) return;
    pending.delete(message.id);
    if (message.error) handler.reject(Error(JSON.stringify(message.error)));
    else handler.resolve(message.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next;
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  async function evaluate(expression) {
    const reply = await call('Runtime.evaluate', { expression, returnByValue: true });
    if (reply.exceptionDetails) throw Error(JSON.stringify(reply.exceptionDetails));
    return reply.result.value;
  }
  const state = () => evaluate(`({
    map: { ...document.querySelector('#dialogue-map')?.dataset },
    rows: [...document.querySelectorAll('[data-candidate-rank]')].map(button => ({
      id: button.querySelector('strong').title, rank: +button.dataset.candidateRank,
      score: button.querySelector('.candidate-score').textContent.trim().split(/\\s+/)[0],
      selected: button.getAttribute('aria-pressed') === 'true',
    })),
    final: document.querySelector('[data-rank-round="final"]')?.getAttribute('aria-pressed') === 'true',
    noOverflow: document.documentElement.scrollWidth <= window.innerWidth,
    width: window.innerWidth,
  })`);
  const ready = async () => {
    const view = await state();
    return view.final && view.rows.length === 10 && view.map.renderer === 'maplibre'
      && view.map.mapCellCount === '10' && Number(view.map.mapTileFeatures) > 0 && view;
  };
  await call('Runtime.enable');
  await call('Page.enable');
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  for (const [label, width, height, mobile] of [['desktop', 1440, 900, false], ['mobile', 390, 844, true]]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await call('Emulation.setTouchEmulationEnabled', { enabled: mobile });
    await call('Page.navigate', { url: `${url}/?session=${session}#dialogue` });
    const view = await until(ready, `lista final y celdas MapLibre ${label}`);
    assert.deepEqual(view.rows.map(row => [row.id, row.rank, row.score]),
      final.results.map(row => [row.candidate_id, row.rank, row.score.toFixed(4)]));
    assert.equal(Number(view.map.mapSpatialGroupCount), groups.length);
    assert.equal(view.map.mapBasemap, 'ready');
    assert.equal(view.noOverflow, true);
    assert.equal(view.width, width);
    await evaluate("document.querySelector('[data-candidate-rank=\"2\"]').click()");
    const selected = await until(async () => {
      const current = await state();
      return current.rows[1]?.selected && current.map.selectedKey === `${final.gallery_id}:${final.results[1].candidate_id}`
        && current;
    }, `selección de lista a mapa ${label}`);
    const marker = `[data-candidate-key=${JSON.stringify(`${final.gallery_id}:${final.results[2].candidate_id}`)}]`;
    await until(() => evaluate(`Boolean(document.querySelector(${JSON.stringify(marker)}))`), `marcador ${label}`);
    await evaluate(`document.querySelector(${JSON.stringify(marker)}).click()`);
    await until(async () => (await state()).rows[2]?.selected, `selección de mapa a lista ${label}`);
    const screenshot = await call('Page.captureScreenshot', { format: 'png' });
    writeFileSync(resolve(output, `${label}.png`), Buffer.from(screenshot.data, 'base64'));
    evidence[label] = { view, list_to_map_selected: selected.map.selectedKey, map_to_list_rank: 3 };
  }
  assert.ok(requests.some(row => row.name === 'madrid-context.pmtiles' && row.status === 206));
  assert.deepEqual(errors, []);
  writeFileSync(resolve(output, 'chromium.json'), JSON.stringify({
    status: 'passed', session, canonical_cells: cells.size, group_count: groups.length,
    exact_candidate_ids_ranks_scores: true, views: evidence, map_asset_requests: requests,
  }, null, 2));
} catch (error) {
  writeFileSync(resolve(output, 'chromium.json'), JSON.stringify({ status: 'failed', error: String(error), evidence, errors, requests }, null, 2));
  throw error;
} finally {
  socket?.close();
  chrome.kill();
  server.close();
}
