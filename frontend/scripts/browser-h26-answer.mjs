// Envía una respuesta simulada por el formulario real de H26 y acredita su persistencia.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';

const base = 'http://127.0.0.1:8080';
const id = '7ba87f0f-d712-4e4b-8b3b-dc0f9f589224';
const route = `/api/v1/dialogue/sessions/${id}`;
const simulation = JSON.parse(await readFile(process.argv[2], 'utf8'));
assert.equal(simulation.campaign, 'VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS');
assert.ok(Number.isInteger(simulation.round) && simulation.round >= 1 && simulation.round <= 3);
assert.ok(simulation.answer.trim() && simulation.question.trim());

const profile = await mkdtemp(join(tmpdir(), 'atlas-h26-answer-'));
const browser = spawn(process.env.CHROME_PATH || 'chromium', [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader',
  '--disable-background-networking', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
], { stdio: 'ignore' });
const browserExit = once(browser, 'exit');
let socket;

async function until(action, label) {
  for (let attempt = 0; attempt < 120; attempt++) {
    const value = await action();
    if (value) return value;
    await delay(100);
  }
  throw new Error(`Tiempo agotado: ${label}`);
}

try {
  const [port] = (await until(() => readFile(join(profile, 'DevToolsActivePort'), 'utf8')
    .catch(() => null), 'DevTools')).split('\n');
  const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  socket = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
  await once(socket, 'open');
  const callbacks = new Map();
  const posts = [];
  const responses = new Map();
  const events = [];
  let next = 0;
  socket.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    const params = data.params;
    if (data.method === 'Network.requestWillBeSent' && params.request.method === 'POST'
        && params.request.url === base + route + '/answers') {
      posts.push({ id: params.requestId, body: JSON.parse(params.request.postData) });
    }
    if (data.method === 'Network.responseReceived') responses.set(params.requestId, params.response.status);
    if (data.method === 'Network.eventSourceMessageReceived' && params.eventName === 'transition') {
      events.push({ id: Number(params.eventId), status: JSON.parse(params.data).status });
    }
    const entry = callbacks.get(data.id);
    if (!entry) return;
    callbacks.delete(data.id);
    if (data.error) entry.reject(new Error(JSON.stringify(data.error)));
    else entry.resolve(data.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next;
    callbacks.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  async function evaluate(expression) {
    const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    assert.equal(result.exceptionDetails, undefined, result.exceptionDetails?.exception?.description);
    return result.result.value;
  }
  async function state() {
    return (await fetch(base + route)).json();
  }

  await call('Page.enable');
  await call('Network.enable');
  await call('Page.navigate', { url: `${base}/?session=${id}#dialogue` });
  const before = await state();
  const turn = before.turns.at(-1);
  assert.equal(before.status, 'awaiting_answer');
  assert.deepEqual(turn, { round: simulation.round, question: simulation.question,
    clarifications: simulation.clarifications, answer: null });
  await until(() => evaluate(`document.querySelector('#dialogue-answer-form h2')?.textContent ===
    ${JSON.stringify(simulation.question)}`), 'pregunta publicada');
  const displayed = await evaluate(`Array.from(document.querySelectorAll('.dialogue-clarifications li'),
    element => element.textContent)`);
  assert.deepEqual(displayed, simulation.clarifications);
  await evaluate(`(() => {
    const input = document.querySelector('#dialogue-answer');
    input.value = ${JSON.stringify(simulation.answer)};
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.form.requestSubmit();
  })()`);

  await until(() => posts[0] && responses.has(posts[0].id), 'respuesta HTTP del formulario');
  assert.equal(posts.length, 1);
  assert.deepEqual(posts[0].body, { round: simulation.round, answer: simulation.answer });
  assert.equal(responses.get(posts[0].id), 202);
  const after = await until(async () => {
    const current = await state();
    return current.turns.find(value => value.round === simulation.round)?.answer === simulation.answer && current;
  }, 'respuesta persistida');
  console.log(JSON.stringify({
    ...simulation, submittedThrough: 'Chromium / #dialogue-answer-form',
    httpStatus: 202, revisionBefore: before.revision, revisionAfter: after.revision, events,
  }));
} finally {
  socket?.close();
  browser.kill();
  await browserExit;
  await rm(profile, { recursive: true, force: true });
}
