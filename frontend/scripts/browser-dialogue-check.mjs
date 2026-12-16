// Chromium real contra Vite/Nginx y FastAPI con dobles, sin dependencias de navegador.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';

const url = process.env.MVP_BASE_URL || 'http://127.0.0.1:8080';
const output = process.env.MVP_SCREENSHOT_DIR || 'test-results/dialogue';
mkdirSync(output, { recursive: true });
const profile = mkdtempSync(join(tmpdir(), 'atlas-dialogue-'));
const browser = spawn(process.env.CHROME_PATH || 'chromium', [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--disable-background-networking', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
], { stdio: 'ignore' });
let socket;
async function until(predicate, name) {
  for (let i = 0; i < 120; i++) {
    if (await predicate()) return;
    await delay(100);
  }
  throw new Error(`Timeout: ${name}`);
}
try {
  const portFile = join(profile, 'DevToolsActivePort');
  await until(() => existsSync(portFile), 'Chromium DevTools');
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  socket = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
  await once(socket, 'open');
  const responses = new Map();
  const errors = [];
  const externalRequests = [];
  const ranges = [];
  const highResolutionRanges = [];
  const failedResponses = [];
  let next = 0;
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Network.requestWillBeSent' && /^https?:/.test(message.params.request.url)
        && new URL(message.params.request.url).origin !== new URL(url).origin) {
      externalRequests.push(message.params.request.url);
    }
    if (message.method === 'Network.responseReceived' && /\/madrid(?:-context|-heritage)?\.pmtiles$/.test(message.params.response.url)) {
      ranges.push(message.params.response.status);
    }
    if (message.method === 'Network.responseReceived' && message.params.response.url.endsWith('/madrid-pnoa-2023-hd.pmtiles')) {
      highResolutionRanges.push(message.params.response.status);
    }
    if (message.method === 'Network.responseReceived' && message.params.response.status >= 400) {
      failedResponses.push([message.params.response.status, message.params.response.url]);
    }
    if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error') {
      errors.push(message.params.args.map(arg => arg.value || arg.description).join(' '));
    }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.text);
    const handler = responses.get(message.id);
    if (handler) {
      responses.delete(message.id);
      if (message.error) handler.reject(Error(JSON.stringify(message.error)));
      else handler.resolve(message.result);
    }
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next;
    responses.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  async function evaluate(expression) {
    const data = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (data.exceptionDetails) throw Error(JSON.stringify(data.exceptionDetails));
    return data.result.value;
  }
  const query = selector => `document.querySelector(${JSON.stringify(selector)})`;
  const wait = expression => until(() => evaluate(expression), expression);
  const click = selector => evaluate(`${query(selector)}.click()`);
  async function press(selector) {
    await wait(`!!${query(selector)}`);
    const { x, y } = await evaluate(`(() => {
      const box = ${query(selector)}.getBoundingClientRect();
      return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
    })()`);
    await call('Input.dispatchMouseEvent', { x, y, type: 'mousePressed', button: 'left', clickCount: 1 });
    await call('Input.dispatchMouseEvent', { x, y, type: 'mouseReleased', button: 'left', clickCount: 1 });
  }
  const enter = (selector, value) => evaluate(`
    (() => {
      const el = ${query(selector)};
      el.value = ${JSON.stringify(value)};
      el.dispatchEvent(new Event('input', { bubbles: true }));
    })()
  `);
  async function panToRetiro(map) {
    const target = [-3.6847, 40.4148];
    for (let attempt = 0; attempt < 8; attempt++) {
      const view = await evaluate(`(() => {
        const m = ${map};
        const box = m.getBoundingClientRect();
        return { center: m.dataset.mapCenter.split(',').map(Number), zoom: Number(m.dataset.mapZoom),
          x: box.x + box.width / 2, y: box.y + box.height / 2, width: box.width, height: box.height };
      })()`);
      if (Math.abs(target[0] - view.center[0]) < .00065 && Math.abs(target[1] - view.center[1]) < .00065) return;
      const scale = 512 * 2 ** view.zoom;
      const worldY = lat => (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2;
      const limit = (delta, max) => Math.min(max, Math.max(-max, delta));
      const dx = limit((target[0] - view.center[0]) * scale / 360, view.width * .38);
      const dy = limit((worldY(target[1]) - worldY(view.center[1])) * scale, view.height * .35);
      await call('Input.dispatchMouseEvent', { type: 'mousePressed', button: 'left', x: view.x, y: view.y, clickCount: 1 });
      for (const fraction of [.25, .5, .75, 1]) {
        await call('Input.dispatchMouseEvent', { type: 'mouseMoved', buttons: 1, x: view.x - dx * fraction, y: view.y - dy * fraction });
        await delay(70);
      }
      await delay(180);
      await call('Input.dispatchMouseEvent', { type: 'mouseReleased', button: 'left', x: view.x - dx, y: view.y - dy, clickCount: 1 });
      await delay(360);
    }
    assert.ok(await evaluate(`Number(${map}.dataset.mapCenter.split(',')[0]) > -3.69`));
  }

  async function sampleRotation(map) {
    await evaluate(`${query('#dialogue-map canvas')}.focus()`);
    const motion = evaluate(`new Promise(resolve => {
      const start = performance.now();
      let frames = 0;
      function frame(now) {
        frames++;
        if (now - start < 850) requestAnimationFrame(frame);
        else resolve(Math.round(frames * 1000 / (now - start)));
      }
      requestAnimationFrame(frame);
    })`);
    const key = { key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39, modifiers: 8 };
    await call('Input.dispatchKeyEvent', { ...key, type: 'keyDown' });
    await call('Input.dispatchKeyEvent', { ...key, type: 'keyUp' });
    await wait(`${map}.dataset.mapCoverageComplete !== 'pending'`);
    return motion;
  }

  async function screenshot(name) {
    const { data } = await call('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    writeFileSync(join(output, name + '.png'), Buffer.from(data, 'base64'));
  }
  async function answer(text) {
    await enter('#dialogue-answer', text);
    await click('#dialogue-answer-form .primary');
  }
  async function start(mode, description = 'Estoy en una plaza peatonal amplia rodeada de edificios.') {
    await enter('#dialogue-description', description);
    await enter('#dialogue-mode', mode);
    await click('#dialogue-start-form .primary');
  }
  await call('Runtime.enable');
  await call('Network.enable');
  await call('Page.enable');
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });
  await call('Page.navigate', { url });
  const blockedSession = process.env.MVP_BLOCKED_SESSION;
  const mapOnly = process.env.MVP_MAP_ONLY === 'true';
  if (blockedSession) {
    await wait(`${query('.dialogue-stage')}?.textContent.includes('Sesión detenida')`);
    assert.equal(await evaluate(`!!${query('#dialogue-answer-form')}`), false);
    assert.ok(await evaluate(`${query('#dialogue-menu')}.textContent.includes('Modo real')`));
    assert.ok(await evaluate(`${query('#dialogue-content')}.textContent.includes('comprobaciones previas')`));
  } else {
    await wait(`!!${query('#dialogue-start-form')}`);
  }
  const map = query('#dialogue-map');
  const retiroView = `${map}?.dataset.mapMode === '3d' && Number(${map}.dataset.mapTreeCount) > 0 &&
    Number(${map}.dataset.mapPitch) > 40 && ${map}.dataset.mapCoverageComplete === 'true' &&
    Math.abs(Number(${map}.dataset.mapCenter.split(',')[0]) + 3.6847) < .003 &&
    Math.abs(Number(${map}.dataset.mapCenter.split(',')[1]) - 40.4148) < .001`;
  await wait(`Number(${map}?.dataset.mapTileFeatures) > 0`);
  assert.ok(ranges.includes(206));
  console.log('WebGL2:', await evaluate(`(() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
  })()`));
  if (blockedSession) {
    await screenshot('13-preflight-bloqueado-real');
    assert.deepEqual(errors, []);
    console.log('Chromium: sesión real detenida por preflight, reabierta desde el enlace.');
  } else {
    await screenshot('01-inicio');
    const instance = await evaluate(`${map}.dataset.mapInstanceId`);
    await click('[data-map-mode="3d"]');
    await wait(`Number(${map}.dataset.mapBuilding3dRenderedFeatureCount) > 0`);
    console.log('Extrusiones dibujadas en la vista inicial:', await evaluate(`${map}.dataset.mapBuilding3dRenderedFeatureCount`));
    if (process.env.MVP_CONTEXT_CHECK === 'true') {
      await wait(`Number(${map}.dataset.mapEstimatedBuildingCount) > 0 && ${map}.dataset.mapCoverageComplete === 'true'`);
      console.log('Edificios con altura estimada en pantalla:', await evaluate(`${map}.dataset.mapEstimatedBuildingCount`));
    }
    await screenshot('03-mapa-3d');
    if (process.env.MVP_HERITAGE_CHECK === 'true') {
      await wait(`Number(${map}.dataset.mapHistoricBuildingCount) > 0`);
      const camera = await evaluate(`JSON.stringify([${map}.dataset.mapCenter,${map}.dataset.mapZoom,${map}.dataset.mapPitch,${map}.dataset.mapBearing])`);
      await click('[data-basemap-style="aerial"]');
      await wait(`${map}.dataset.mapAerialVisible === 'true'`);
      assert.equal(await evaluate(`JSON.stringify([${map}.dataset.mapCenter,${map}.dataset.mapZoom,${map}.dataset.mapPitch,${map}.dataset.mapBearing])`), camera);
      assert.equal(await evaluate(`${map}.dataset.mapInstanceId`), instance);
      if (process.env.MVP_ORTHO_HD_CHECK === 'true') {
        assert.equal(await evaluate(`${map}.dataset.mapAerialResolution`), 'hd');
        assert.ok(highResolutionRanges.filter(status => status === 206).length > 1);
      }
      await screenshot('14-ortofoto-3d');
      await click('[data-map-mode="2d"]');
      await wait(`${map}.dataset.mapPitch === '0' && ${map}.dataset.mapAerialVisible === 'true'`);
      await screenshot('15-ortofoto-2d');
      if (process.env.MVP_ORTHO_HD_CHECK === 'true') {
        const zoom = Number(await evaluate(`${map}.dataset.mapZoom`));
        await click('#dialogue-map .maplibregl-ctrl-zoom-in');
        await wait(`Number(${map}.dataset.mapZoom) > ${zoom} && ${map}.dataset.mapAerialVisible === 'true'`);
        await screenshot('16-satelite-detalle');
        await click('[data-dialogue="region"]');
      }
      await click('[data-basemap-style="vector"]');
      await wait(`${map}.dataset.mapAerialVisible === 'false'`);
      await click('[data-map-mode="3d"]');
      await wait(`Number(${map}.dataset.mapBuilding3dRenderedFeatureCount) > 0`);
    }
    await click('#dialogue-map-layers summary');
    if (process.env.MVP_CONTEXT_CHECK === 'true') {
      await click('#dialogue-estimates');
      await wait(`${map}.dataset.mapEstimatedBuildingCount === '0' && Number(${map}.dataset.mapBuilding3dRenderedFeatureCount) > 0`);
      await screenshot('04-alturas-osm');
      await click('#dialogue-estimates');
    }
    await click('#dialogue-buildings');
    await wait(`${map}.dataset.mapBuilding3dRenderedFeatureCount === '0'`);
    await click('#dialogue-buildings');
    await wait(`Number(${map}.dataset.mapBuilding3dRenderedFeatureCount) > 0`);
    await click('#dialogue-grid');
    const tilt = process.env.MVP_CONTEXT_CHECK === 'true' ? 54 : 53;
    await enter('#dialogue-pitch', String(tilt));
    await wait(`Math.abs(Number(${map}.dataset.mapPitch) - ${tilt}) < .1`);
    await click('#dialogue-map-layers summary');
    const bearing = Number(await evaluate(`${map}.dataset.mapBearing`));
    await evaluate(`${query('#dialogue-map canvas')}.focus()`);
    const rotate = { key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39, modifiers: 8 };
    await call('Input.dispatchKeyEvent', { ...rotate, type: 'keyDown' });
    await call('Input.dispatchKeyEvent', { ...rotate, type: 'keyUp' });
    await wait(`Math.abs(Number(${map}.dataset.mapBearing) - ${bearing}) > 1`);
    if (process.env.MVP_CONTEXT_CHECK === 'true') {
      await wait(`${map}.dataset.mapCoverageComplete === 'true'`);
      await screenshot('05-mapa-inclinado-y-rotado');
    }
    await click('[data-map-mode="2d"]');
    await wait(`${map}.dataset.mapMode === '2d' && ${map}.dataset.mapBuilding3dRenderedFeatureCount === '0'`);
    await wait(`${map}.dataset.mapPitch === '0'`);
    assert.equal(await evaluate(`${query('#dialogue-grid')}.checked`), true);
    await click('#dialogue-map-layers summary');
    await click('#dialogue-grid');
    await click('#dialogue-map-layers summary');
    await screenshot('02-mapa-2d');
    await press('#dialogue-map .maplibregl-ctrl-fullscreen');
    await wait("document.fullscreenElement?.classList.contains('dialogue-cartography')");
    assert.ok(await evaluate(`${query('.dialogue-view-switch')}.getBoundingClientRect().width > 0`));
    await press('#dialogue-map .maplibregl-ctrl-shrink');
    await wait('!document.fullscreenElement');
    const zoom = Number(await evaluate(`${map}.dataset.mapZoom`));
    await click('#dialogue-map .maplibregl-ctrl-zoom-in');
    await wait(`Number(${map}.dataset.mapZoom) > ${zoom}`);
    await click('[data-dialogue="region"]');
    await click('[data-dialogue="collapse"]');
    await wait(`!!${query('.dialogue-workspace.is-collapsed')}`);
    await screenshot('08-panel-contraido');
    assert.equal(await evaluate(`${map}.dataset.mapInstanceId`), instance);
    await click('[data-dialogue="collapse"]');

    if (process.env.MVP_RETIRO_CHECK === 'true') {
      await click('[data-dialogue="region"]');
      await wait(`${map}.dataset.mapPitch === '0' && !!${map}.dataset.mapCenter && Number(${map}.dataset.mapZoom) < 17`);
      const zoomBefore = Number(await evaluate(`${map}.dataset.mapZoom`));
      await click('#dialogue-map .maplibregl-ctrl-zoom-in');
      await wait(`Number(${map}.dataset.mapZoom) > ${zoomBefore}`);
      await panToRetiro(map);
      await wait(`Number(${map}.dataset.mapTileFeatures) > 0`);
      const vegetation = process.env.MVP_VEGETATION_CHECK === 'true';
      if (vegetation) {
        console.log('Encuadre Retiro 2D:', await evaluate(`JSON.stringify(${map}.dataset)`));
        await wait(`Number(${map}.dataset.mapTreeCount) > 0`);
      }
      await screenshot('20-retiro-2d');
      await click('[data-map-mode="3d"]');
      await wait(`Number(${map}.dataset.mapPitch) > 40 && ${map}.dataset.mapCoverageComplete !== 'pending'`);
      if (vegetation) {
        await wait(`Number(${map}.dataset.mapTreeCount) > 0`);
        console.log('Árboles OSM renderizados en el encuadre:', await evaluate(`${map}.dataset.mapTreeCount`));
      }
      await screenshot('21-retiro-3d');
      if (vegetation) {
        const withTrees = await sampleRotation(map);
        await click('#dialogue-map-layers summary');
        await click('#dialogue-vegetation');
        await wait(`${map}.dataset.mapTreeCount === '0'`);
        await click('#dialogue-map-layers summary');
        const withoutTrees = await sampleRotation(map);
        console.log(`Muestra Chromium rAF al girar: ${withTrees} fps con árboles, ${withoutTrees} sin ellos.`);
        await click('#dialogue-map-layers summary');
        await click('#dialogue-vegetation');
        await click('#dialogue-map-layers summary');
        await wait(`Number(${map}.dataset.mapTreeCount) > 0`);
        assert.equal(await evaluate(`${map}.dataset.mapInstanceId`), instance);
        await click('[data-dialogue="region"]');
        await click('[data-basemap-style="aerial"]');
        await wait(`${map}.dataset.mapAerialVisible === 'true' && Number(${map}.dataset.mapTreeCount) > 0`);
        await screenshot('22-vegetacion-ortofoto-3d');
        await click('[data-basemap-style="vector"]');
      }
      await click('[data-map-mode="2d"]');
      await wait(`${map}.dataset.mapPitch === '0'`);
      const retiro = '[data-dialogue="retiro"]';
      await wait(`!${query(retiro)}.disabled`);
      await press(retiro);
      await wait(retiroView);
      await screenshot('24-acceso-retiro-3d');
      await click('[data-map-mode="2d"]');
      await click('[data-dialogue="region"]');
    }
    if (mapOnly) {
      if (process.env.MVP_RETIRO_CHECK === 'true') {
        const direct = new URL(url);
        direct.searchParams.set('vista', 'retiro');
        await call('Page.navigate', { url: direct.href });
        await wait(retiroView);
        console.log('Retiro 3D, enlace directo: árboles visibles:', await evaluate(`${map}.dataset.mapTreeCount`));
      }
      assert.deepEqual(errors, []);
      assert.deepEqual(externalRequests, []);
      assert.deepEqual(failedResponses, []);
      console.log('Chromium: verificación de solo lectura del mapa servido.');
    } else {
      await start('normal');
      await wait(`!!${query('.dialogue-spinner')}`);
      await screenshot('07-procesamiento');
      await wait(`${query('.dialogue-stage')}?.textContent.includes('Ronda 1 de 3')`);
      await screenshot('04-dialoguevpr');
      assert.equal(await evaluate(`${map}.dataset.mapInstanceId`), instance);
      await click('[data-panel-view="results"]');
      await click('[data-candidate-rank="1"]');
      await wait(`!!${map}.dataset.selectedKey`);
      const selected = await evaluate(`${map}.dataset.selectedKey`);
      await click('#dialogue-map .map-result-marker:not(.is-top-result)');
      assert.notEqual(await evaluate(`${map}.dataset.selectedKey`), selected);
      assert.equal(await evaluate(`${map}.dataset.mapInstanceId`), instance);
      assert.equal(await evaluate(`document.querySelectorAll('.dialogue-candidate[aria-pressed="true"]').length`), 1);
      await wait(`Number(${map}.dataset.mapZoom) >= 16.49`);
      await screenshot('05-ranking-interactivo');
      if (process.env.MVP_VEGETATION_CHECK === 'true') {
        const candidate = await evaluate(`${map}.dataset.selectedKey`);
        const zoom = Number(await evaluate(`${map}.dataset.mapZoom`));
        const center = await evaluate(`${map}.dataset.mapCenter`);
        await click('[data-map-mode="3d"]');
        await wait(`Number(${map}.dataset.mapPitch) > 40 && Number(${map}.dataset.mapTreeCount) > 0`);
        assert.equal(await evaluate(`${map}.dataset.selectedKey`), candidate);
        const nextCenter = await evaluate(`${map}.dataset.mapCenter.split(',').map(Number)`);
        assert.ok(center.split(',').map(Number).every((value, i) => Math.abs(value - nextCenter[i]) < .000001));
        assert.ok(Math.abs(Number(await evaluate(`${map}.dataset.mapZoom`)) - zoom) < .001);
        await click('[data-dialogue="fit"]');
        await wait(`Number(${map}.dataset.mapTreeCount) > 0 && ${map}.dataset.mapCoverageComplete !== 'pending'`);
        await screenshot('23-candidatos-y-vegetacion');
        await click('#dialogue-vegetation');
        await wait(`${map}.dataset.mapTreeCount === '0'`);
        await click('[data-dialogue="retiro"]');
        await wait(retiroView);
        assert.equal(await evaluate(`${map}.dataset.selectedKey`), candidate);
        assert.equal(await evaluate(`${map}.dataset.mapCandidateCount`), '10');
        assert.equal(await evaluate(`${query('#dialogue-vegetation')}.checked`), true);
        await click('[data-map-mode="2d"]');
        await wait(`${map}.dataset.mapPitch === '0'`);
      }
      if (process.env.MVP_HERITAGE_CHECK === 'true') {
        const candidate = await evaluate(`${map}.dataset.selectedKey`);
        await click('[data-basemap-style="aerial"]');
        await wait(`${map}.dataset.mapAerialVisible === 'true'`);
        assert.equal(await evaluate(`${map}.dataset.selectedKey`), candidate);
        assert.equal(await evaluate(`${map}.dataset.mapCandidateCount`), '10');
        assert.ok(Number(await evaluate(`${map}.dataset.mapCellCount`)) > 0);
        await click('[data-basemap-style="vector"]');
        await wait(`${map}.dataset.mapAerialVisible === 'false'`);
      }
      await click('[data-panel-view="conversation"]');

      await enter('#dialogue-answer', 'Las fachadas son rojizas y tienen soportales.');
      const sessionLink = new URL(url);
      sessionLink.searchParams.set('session', await evaluate('JSON.parse(localStorage.getItem("atlas-dialogue-session")).id'));
      sessionLink.hash = 'dialogue';
      await call('Page.navigate', { url: sessionLink.href });
      await wait(`location.href === ${JSON.stringify(sessionLink.href)} && document.readyState === 'complete'`);
      await wait(`${query('#dialogue-answer')}?.value === 'Las fachadas son rojizas y tienen soportales.'`);
      await answer('Las fachadas son rojizas y tienen soportales.');
      await wait(`${query('.dialogue-stage')}?.textContent.includes('Ronda 2 de 3')`);
      await enter('#dialogue-answer', 'Hay una fuente en el centro.');
      await call('Page.reload');
      await wait(`${query('#dialogue-answer')}?.value === 'Hay una fuente en el centro.'`);
      await wait(`Number(${map}?.dataset.mapTileFeatures) > 0`);
      await call('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
      await call('Network.overrideNetworkState', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
      // CDP can leave a loopback SSE transport open when it emulates network loss.
      await evaluate("window.dispatchEvent(new Event('offline'))");
      await wait(`${query('#dialogue-connection')}?.textContent.includes('Volviendo a conectar')`);
      await call('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
      await call('Network.overrideNetworkState', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
      await evaluate("window.dispatchEvent(new Event('online'))");
      await wait(`${query('#dialogue-connection')}?.textContent === ''`);
      await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
      await answer('Hay una fuente en el centro.');
      await wait(`${query('.dialogue-stage')}?.textContent.includes('Ronda 3 de 3')`);
      await answer('Es una calle estrecha que sale por el lado norte.');
      await wait(`${query('#dialogue-results-title')}?.textContent === 'Ranking final'`);
      await wait(`document.querySelectorAll('#dialogue-map .map-result-marker').length === 10`);
      await wait(`Number(${map}.dataset.mapTileFeatures) > 0`);
      assert.equal(await evaluate('document.querySelectorAll(".dialogue-candidate").length'), 10);
      assert.equal(await evaluate('document.querySelectorAll("[data-rank-round]").length'), 4);
      await screenshot('06-historial');
      await click('[data-rank-round="0"]');
      assert.equal(await evaluate(`${query('[data-rank-round="0"]')}.getAttribute('aria-pressed')`), 'true');
      await call('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
      assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth'));
      await wait(`${map}.clientWidth <= 390`);
      await screenshot('10-version-movil');
      await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });

      await click('[data-dialogue="new"]');
      await start('normal');
      await wait(`!!${query('#dialogue-answer-form')}`);
      await click('[data-dialogue="finish"]');
      await wait(`${query('#dialogue-results-title')}?.textContent === 'Ranking final'`);
      await screenshot('09-finalizacion');

      await click('[data-dialogue="new"]');
      await start('witness');
      await wait(`!!${query('#dialogue-answer-form')}`);
      assert.equal(await evaluate(`${query('.dialogue-cartography')}.hidden`), true);
      assert.equal(await evaluate(`!!${query('#dialogue-results-title')}`), false);
      await screenshot('12-modo-testigo');
      await click('[data-dialogue="cancel"]');
      await wait(`${query('.dialogue-stage')}?.textContent.includes('Sesión cancelada')`);
      assert.equal(await evaluate(`!!${query('.map-result-marker')}`), false);
      assert.deepEqual(errors, []);
      assert.deepEqual(externalRequests, []);
      assert.deepEqual(failedResponses, []);
      console.log('Chromium: E0–E3, SSE, recarga, reconexión, rankings, 2D/3D local, cierre voluntario, móvil y modo testigo.');
    }
  }
} finally {
  if (browser.exitCode === null && browser.signalCode === null) {
    const exited = once(browser, 'exit');
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ id: 99999, method: 'Browser.close' }));
      await Promise.race([exited, delay(2000, undefined, { ref: false })]);
    }
    if (browser.exitCode === null && browser.signalCode === null) browser.kill();
    await exited;
  }
  socket?.close();
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}
