import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createReadStream, existsSync, mkdtempSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { createServer } from 'vite';

const [root, profilePath, output, rankingPath, panelPath] = process.argv.slice(2);
const read = path => JSON.parse(readFileSync(resolve(root, path), 'utf8'));
const profile = read(profilePath);
const searchArea = profile.session_search_area;
const galleryId = searchArea.catalog_identity.gallery_id;
const files = profile.files;
const features = read(files['cells-centro-retiro-50m.geojson'].path).features;
const byId = new Map(features.map(feature => [feature.properties.candidate_id, feature]));
const ranked = rankingPath ? read(rankingPath).visible_top10 : null;
const panel = panelPath ? read(panelPath).cases.find(row => row.scope === 'real_expanded_ranking') : null;
const spatialConsensus = panel?.spatial_summary || null;
const scan = ranked ? ranked.map(row => byId.get(row.candidate_id)) : searchArea.subregions.flatMap(({ id }) =>
  features.filter(cell => cell.properties.region === id).slice(80, 85));
const results = scan.map((feature, index) => {
  const ring = feature.geometry.coordinates[0].slice(0, 4);
  const [lon, lat] = [0, 1].map(axis => ring.reduce((sum, point) => sum + point[axis], 0) / 4);
  return { id: feature.properties.candidate_id, key: feature.id, rank: index + 1,
    similarity: ranked?.[index].cosine_similarity ?? 1 - index / 20, galleryId, lat, lon };
});

const requests = [];
const server = await createServer({
  configFile: false, publicDir: false, cacheDir: '/tmp/atlas-expansion-vite', server: { host: '127.0.0.1', port: 0 },
  plugins: [{
    name: 'atlas-expansion-fixture',
    configureServer(vite) {
      vite.middlewares.use((req, res, next) => {
        const name = new URL(req.url, 'http://local').pathname.split('/').at(-1);
        if (req.url.startsWith('/map-assets/')) {
          if (!Object.hasOwn(files, name)) {
            res.writeHead(404).end();
            return;
          }
          const path = resolve(root, files[name].path);
          const size = statSync(path).size;
          const range = /^bytes=(\d+)-(\d+)$/.exec(req.headers.range || '');
          const start = range ? Number(range[1]) : 0;
          const end = range ? Math.min(Number(range[2]), size - 1) : size - 1;
          const status = start > end ? 416 : range ? 206 : 200;
          requests.push({ name, status, method: req.method });
          res.writeHead(status, {
            'Content-Type': name.endsWith('.pmtiles') ? 'application/octet-stream' : 'application/json',
            'Accept-Ranges': 'bytes', 'Content-Length': status === 416 ? 0 : end - start + 1,
            ...(status === 206 ? { 'Content-Range': `bytes ${start}-${end}/${size}` } : {}),
          });
          if (req.method === 'HEAD' || status === 416) res.end();
          else createReadStream(path, { start, end }).pipe(res);
          return;
        }
        if (name !== '__expansion') return next();
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end(`
          <!doctype html><link rel="icon" href="data:,"><style>body{margin:0}</style>
          <div id="map" style="width:100vw;height:100vh"></div>
          <script type="module">
          import { createResultsMap } from '/src/dialogue-map.js';
          const element = document.querySelector('#map');
          try {
            window.atlas = await createResultsMap({ element, searchArea: ${JSON.stringify(searchArea)},
              galleryId: ${JSON.stringify(galleryId)}, retrievals: ${JSON.stringify([{ galleryId, results }])},
              spatialConsensus: ${JSON.stringify(spatialConsensus)},
              onStatus(status) { window.statusAtlas = { ...status }; } });
          } catch(error) { window.errorAtlas = error.message; }
          </script>`);
      });
    },
  }],
});
await server.listen();
const browserProfile = mkdtempSync('/tmp/atlas-expansion-chrome-');
const browser = spawn(process.env.CHROME_PATH || 'chromium', [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--disable-background-networking', '--remote-debugging-port=0', `--user-data-dir=${browserProfile}`, 'about:blank',
], { stdio: 'ignore' });
let socket;
const errors = [];
const samples = {};
try {
  async function until(predicate, target) {
    for (let attempt = 0; attempt < 180; attempt++) {
      if (await predicate()) return;
      await delay(100);
    }
    throw Error(`Tiempo agotado en ${target}`);
  }
  const portFile = resolve(browserProfile, 'DevToolsActivePort');
  await until(() => existsSync(portFile), 'DevTools');
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  socket = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
  await once(socket, 'open');
  const handlers = new Map();
  let next = 0;
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.text);
    if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error') {
      errors.push(message.params.args.map(arg => arg.value ?? arg.description).join(' '));
    }
    const handler = handlers.get(message.id);
    if (!handler) return;
    handlers.delete(message.id);
    if (message.error) handler.reject(Error(JSON.stringify(message.error)));
    else handler.resolve(message.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next;
    handlers.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  async function evaluate(expression) {
    const data = await call('Runtime.evaluate', { expression, returnByValue: true });
    if (data.exceptionDetails) throw Error(JSON.stringify(data.exceptionDetails));
    return data.result.value;
  }
  const state = () => evaluate(`({ ...document.querySelector('#map')?.dataset, status: window.statusAtlas, error: window.errorAtlas })`);
  const screenshot = async () => {
    const { data } = await call('Page.captureScreenshot', { format: 'png' });
    return Buffer.from(data, 'base64');
  };
  await call('Runtime.enable');
  await call('Page.enable');
  await call('Emulation.setDeviceMetricsOverride', { width: 900, height: 680, deviceScaleFactor: 1, mobile: false });
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  await call('Page.navigate', { url: `http://127.0.0.1:${server.httpServer.address().port}/__expansion` });
  await until(async () => {
    const data = await state();
    if (data.error) throw Error(data.error);
    return data.mapCellCount === '10' && Number(data.mapTileFeatures) > 0;
  }, 'catálogo y teselas vectoriales');
  const base = await state();
  assert.equal(base.renderer, 'maplibre');
  assert.equal(base.status.basemap, 'ready');
  assert.equal(base.status.cells, 'ready');
  assert.equal(base.status.orthophotoTiled, true);
  if (spatialConsensus) {
    assert.equal(Number(base.mapSpatialGroupCount), spatialConsensus.features.length);
  }
  writeFileSync(resolve(output, 'vector.png'), await screenshot());
  await evaluate("window.atlas.setBasemapStyle('aerial')");
  for (const { id, bbox } of searchArea.subregions) {
    const target = { lon: (bbox.west + bbox.east) / 2, lat: (bbox.south + bbox.north) / 2 };
    const hasPhotographicTile = () => requests.filter(row =>
      row.name === `madrid-${id}-pnoa-2023-hd.pmtiles` && row.status === 206).length > 1;
    await evaluate(`window.atlas.flyTo(${JSON.stringify(target)})`);
    await until(async () => {
      const data = await state();
      const [lon, lat] = (data.mapCenter || '').split(',').map(Number);
      return Math.abs(target.lon - lon) < .001 && Math.abs(target.lat - lat) < .001
        && data.mapAerialVisible === 'true' && Number(data.mapTileFeatures) > 0
        && hasPhotographicTile();
    }, `ortofoto ${id}`);
    samples[id] = await state();
    let painted;
    await until(async () => {
      painted = await screenshot();
      return painted.length >= 60_000;
    }, `fotografía visible en ${id}`);
    writeFileSync(resolve(output, id + '.png'), painted);
  }
  assert.ok(requests.some(row => row.name === 'madrid-context.pmtiles' && row.status === 206));
  assert.deepEqual(errors, []);
  writeFileSync(resolve(output, 'verification.json'), JSON.stringify({ status: 'PASS', candidate_count: features.length,
    ranking: rankingPath ? 'original_ct2l' : 'synthetic_top10', base, samples, requests }, null, 2));
} catch (error) {
  writeFileSync(resolve(output, 'verification.json'), JSON.stringify({ status: 'FAIL', error: String(error), errors, samples,
    requests }, null, 2));
  throw error;
} finally {
  socket?.close();
  browser.kill();
  await server.close();
}
