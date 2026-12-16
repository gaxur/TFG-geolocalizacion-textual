// Comprueba el bundle candidato en Chromium con una sesión sintética y sin workers.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join } from 'node:path';

const build = process.argv[2];
const threeRounds = process.argv.includes('--tres-rondas');
const settings = { available: true, personal_v08: true, personal_variants: true, source: 'supervised', interactive_available: true,
  dialogue_available: true, refinement_available: true };
const parent = '11111111-1111-4111-8111-111111111111';
const child = '22222222-2222-4222-8222-222222222222';
const base = '/api/v1/dialogue/';
let confirmations = 0;
const state = { id: child, personal_branch: { id: child, parent_id: parent, manual: true, official: false },
  revision: 1, source: 'supervised', mode: 'normal', round: 0, max_rounds: 3, completed_rounds: 0,
  status: 'awaiting_answer', description: 'Un parque.', rankings: [], operations: [],
  turns: [{ round: 1, question: '¿Qué ves?', answer: null, clarifications: [] }] };

// Se ejecuta dentro del navegador, también después de cada recarga.
async function exercise() {
  const wait = async (label, check) => {
    for (let i = 0; i < 160; i++) {
      const result = check();
      if (result) return result;
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    throw Error(label);
  };
  const el = selector => document.querySelector(selector);
  const type = (input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const next = step => { sessionStorage.step = step; location.reload(); };
  const hint = () => el('#dialogue-notices')?.textContent.includes('«fuente»');
  if (sessionStorage.step === 'nueva') {
    await wait('observaciones anteriores al reabrir el borrador', () => el('#dialogue-description')?.value === 'Un parque.'
      && el('#dialogue-start-form details')?.textContent.includes('Hay una fuente ornamental circular.'));
    return true;
  }
  if (!sessionStorage.step) {
    type(await wait('formulario inicial', () => el('#dialogue-description')), 'Veo una fuente');
    for (let mask = 0; mask < 8; mask++) {
      for (const [bit, key] of ['osm', 'vlm', 'dialogue'].entries()) {
        const toggle = el('[data-interactive-module="' + key + '"]');
        if (toggle.checked !== Boolean(mask & (1 << bit))) toggle.click();
      }
      const label = 'V0' + (mask + 1);
      if (el('#dialogue-selected-variant').textContent !== label) throw Error('Variante divergente');
      type(el('#dialogue-description'), 'Control de envío ' + label);
      el('#dialogue-start-form .primary').click();
      if (mask === 0) {
        await wait('tiempo restante de la ventana', () =>
          el('#dialogue-stability')?.textContent.includes('34 de 60 s estables. Faltan unos 26 s'));
        await fetch('/espera-comprobada', { method: 'POST' });
      }
      await wait('respuesta de control ' + label, () => el('#dialogue-notices')?.textContent.includes(label));
    }
    type(el('#dialogue-description'), 'Veo una fuente');
    el('[data-interactive-module=dialogue]').click();
    el('#dialogue-start-form .primary').click();
    await wait('aclaración inicial', hint);
    type(el('#dialogue-description'), 'Veo una fuente ornamental');
    return next('inicio');
  }
  if (sessionStorage.step === 'inicio') {
    await wait('borrador corregido tras recarga', () => el('#dialogue-description')?.value === 'Veo una fuente ornamental');
    if (el('#dialogue-selected-variant').textContent !== 'V04') throw Error('Se perdieron los módulos');
    el('#dialogue-start-form .primary').click();
    type(await wait('campo de la pregunta', () => el('#dialogue-answer')), 'Hay una fuente');
    el('#dialogue-answer-form .primary').click();
    await wait('aclaración de la respuesta', hint);
    return next('respuesta');
  }
  if (sessionStorage.step === 'respuesta') {
    await wait('misma pregunta, respuesta y aviso tras recargar', () => hint() && el('#dialogue-answer')?.value === 'Hay una fuente');
    type(el('#dialogue-answer'), 'Hay una fuente ornamental circular.');
    el('#dialogue-answer-form .primary').click();
    await wait('cotejo en el turno actual', () => el('#dialogue-personal-review'));
    return next('traduccion');
  }
  const form = await wait('recuperar cotejo', () => el('#dialogue-personal-review'));
  if (!el('.dialogue-stage').textContent.includes('Traducción pendiente de tu confirmación')
      || !form.textContent.includes('Cotejar traducción · E1')
      || form.querySelector('[lang=es]').textContent !== 'Hay una fuente ornamental circular.'
      || form.querySelector('[lang=en]').textContent !== 'There is a circular ornamental fountain.'
      || form.elements.confirm.checked || !form.elements.confirm.required) throw Error('Cotejo divergente');
  form.elements.confirm.click();
  form.querySelector('button').click();
  await wait('respuesta aceptada en la misma rama', () => el('.dialogue-stage')?.textContent.includes('Revisión de la pregunta'));
  if (el('#dialogue-answer-form')) throw Error('Se publicó una pregunta pendiente de revisión');
  await fetch('/admitir-pregunta-de-prueba', {method:'POST'});
  await wait('segunda pregunta admitida, sin recargar', () => el('#dialogue-answer-form h2')?.textContent === '¿De qué color es el borde?');
  await fetch('/cierre-parcial-de-prueba', {method:'POST'});
  const edit = await wait('nueva búsqueda desde el resultado parcial', () => el('button[data-dialogue=add-observations]'));
  if (!el('.dialogue-progress').textContent.includes('repetían información')) throw Error('Causa del cierre ausente');
  if (!el('.dialogue-progress').textContent.includes('3 intentos de la pregunta 2')) throw Error('Presupuesto agotado incorrecto');
  edit.click();
  return next('nueva');
}

async function exerciseThreeRounds() {
  const el = selector => document.querySelector(selector);
  const wait = async (label, check) => {
    for (let attempt = 0; attempt < 160; attempt++) {
      const result = check();
      if (result) return result;
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    throw Error(label);
  };
  const type = (input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  };
  if (sessionStorage.dialogueFinished) {
    await wait('resultado persistente', () => el('.dialogue-progress')?.textContent.includes('Rondas completadas 3/3'));
    return true;
  }
  type(await wait('formulario inicial', () => el('#dialogue-description')), 'Veo una plaza.');
  const toggle = el('[data-interactive-module=dialogue]');
  if (!toggle.checked) toggle.click();
  el('#dialogue-start-form .primary').click();
  const answers = [
    ['¿De qué color es el muro?', 'El muro es gris.'],
    ['¿Hay árboles junto al muro?', 'Hay dos árboles junto al muro.'],
    ['¿Cómo es el suelo de la plaza?', 'El suelo tiene losas rectangulares.'],
  ];
  for (const [question, answer] of answers) {
    const form = await wait(question, () => {
      const form = el('#dialogue-answer-form');
      return form?.querySelector('h2').textContent === question && form;
    });
    type(form.querySelector('#dialogue-answer'), answer);
    form.querySelector('button.primary').click();
  }
  await wait('tres rondas completas por SSE', () => el('.dialogue-progress')?.textContent.includes('Rondas completadas 3/3'));
  sessionStorage.dialogueFinished = 'yes';
  location.reload();
  return false;
}

const html = await readFile(join(build, 'index.html'), 'utf8');
const exerciseForMode = threeRounds ? exerciseThreeRounds : exercise;
const run = '(' + exerciseForMode.toString() + ')().then(done => done && fetch("/pass")).catch(e => fetch("/fail", {method:"POST",body:String(e)}))';
const result = Promise.withResolvers();
const streams = new Set();
const checkedVariants = new Set();
const progressSeen = Promise.withResolvers();
let waitingId;
const notifyRevision = stream => stream.write('id: ' + state.revision + '\nevent: transition\ndata: {}\n\n');
const sampleQuestions = ['¿De qué color es el muro?', '¿Hay árboles junto al muro?', '¿Cómo es el suelo de la plaza?'];
const server = createServer(async (req, res) => {
    const url = new URL(req.url, 'http://localhost');
    const path = url.pathname;
  const json = (code, data) => res.writeHead(code, { 'Content-Type': 'application/json' }).end(JSON.stringify(data));
  try {
    if (path === '/') return res.writeHead(200, { 'Content-Type': 'text/html' }).end(
      html.replace('</body>', '<script type="module" src="/exercise.js"></script></body>'));
    if (path === '/exercise.js') return res.writeHead(200, { 'Content-Type': 'text/javascript' }).end(run);
    if (/^\/assets\/[\w.-]+$/.test(path)) {
      const content = await readFile(join(build, path));
      return res.writeHead(200, {'Content-Type': extname(path) === '.js' ? 'text/javascript' : 'text/css'}).end(content);
    }
    if (path === base + 'settings') return json(200, settings);
    let payload = '';
    for await (const chunk of req) payload += chunk;
    if (path === '/espera-comprobada') { progressSeen.resolve(); return res.end(); }
    if (waitingId && path === base + 'interactive/sessions/' + waitingId + '/stability') {
      assert.equal(req.method, 'GET');
      return json(200, { message: '34 de 60 s estables. Faltan unos 26 s si se mantiene la estabilidad.' });
    }
    if (path === '/pass') { result.resolve(); return res.end(); }
    if (path === '/fail') { result.reject(Error(payload)); return res.end(); }
    const sessionPath = base + 'sessions/' + child;
    if (path === '/admitir-pregunta-de-prueba' && req.method === 'POST') {
      assert.equal(state.status, 'awaiting_question_review');
      Object.assign(state, {status:'awaiting_answer', revision:4});
      state.turns.push({round:2, question:'¿De qué color es el borde?', answer:null, clarifications:[]});
      streams.forEach(notifyRevision);
      return res.end();
    }
    if (path === '/cierre-parcial-de-prueba' && req.method === 'POST') {
      Object.assign(state, {status:'completed', revision:5, completed_rounds:1, stop_code:'DIALOGUE_PARTIAL_RANKING',
        dialogue_continuation:{exhausted_round:2,attempts:Array.from({length:3}, () => ({reasons:['nonredundant']}))}});
      streams.forEach(notifyRevision);
      return res.end();
    }
    if (req.method === 'POST') {
      const data = JSON.parse(payload);
      if (path === base + 'interactive/sessions' && data.description?.startsWith('Control de envío ')) {
        const mask = checkedVariants.size;
        const label = 'V0' + (mask + 1);
        assert.equal(data.description, 'Control de envío ' + label);
        assert.deepEqual(data.modules, { dialogue: Boolean(mask & 4), osm: Boolean(mask & 1), vlm: Boolean(mask & 2) });
        assert(!checkedVariants.has(data.id));
        checkedVariants.add(data.id);
        if (mask === 0) {
          waitingId = data.id;
          await progressSeen.promise;
          waitingId = undefined;
        }
        return json(409, {error:{code:'STABILITY_TIMEOUT', message:'Control terminado ' + label}});
      }
      if (threeRounds && path === base + 'interactive/sessions') {
        assert.equal(data.modules.dialogue, true);
        delete state.personal_branch;
        state.description = data.description;
        state.turns[0].question = sampleQuestions[0];
        return json(202, state);
      }
      if (threeRounds && path === sessionPath + '/answers') {
        const index = state.round;
        assert.equal(data.round, index + 1);
        assert.ok(data.answer.trim());
        state.turns[index].answer = data.answer;
        Object.assign(state, {status: 'text', round: index + 1, revision: state.revision + 1});
        setTimeout(() => {
          state.completed_rounds = state.round;
          if (state.round === 3) {
            Object.assign(state, {status: 'completed', stop_code: 'MAX_ROUNDS'});
          } else {
            state.status = 'awaiting_answer';
            state.turns.push({round: state.round + 1, question: sampleQuestions[state.round], answer: null, clarifications: []});
          }
          state.revision++;
          streams.forEach(notifyRevision);
        }, 300);
        return json(202, state);
      }
      if (path === base + 'interactive/sessions') assert.deepEqual(data.modules, { dialogue: false, osm: true, vlm: true });
      if (path === base + 'interactive/sessions' || path === sessionPath + '/answers') {
        if ((data.description || data.answer).endsWith('una fuente')) {
          return json(422, {error:{code:'TEXT_CLARIFICATION_NEEDED',message:'Precisa «fuente».'}});
        }
        if (path.endsWith('/answers')) {
          state.turns[0].answer = data.answer;
          Object.assign(state, {status:'stopped', round:1, revision:2, stop_code:'TEXT_UNVERIFIED',
            personal_review: {round:1, source:data.answer, units:['There is a circular ornamental fountain.'],
              raw_output:'[{"text":"There is a circular ornamental fountain."}]',
              source_sha256:'a'.repeat(64), output_sha256:'b'.repeat(64), offer_sha256:'c'.repeat(64)}});
        }
        return json(202, state);
      }
      if (path === sessionPath + '/personal-review') {
        assert.deepEqual(data, {round:1, source_sha256:'a'.repeat(64), output_sha256:'b'.repeat(64),
          offer_sha256:'c'.repeat(64), confirm:true});
        confirmations++;
        Object.assign(state, {status:'awaiting_question_review', revision:3, stop_code:null});
        delete state.personal_review;
        return json(202, state);
      }
      throw Error('Envío inesperado: ' + path);
    }
    if (path === sessionPath) return json(200, state);
    if (path === sessionPath + '/events') {
      res.writeHead(200, {'Content-Type':'text/event-stream'});
      res.write(': fixture\n\n');
      streams.add(res);
      res.on('close', () => streams.delete(res));
      if (Number(url.searchParams.get('after')) < state.revision) notifyRevision(res);
      return;
    }
    return json(404, {});
  } catch (e) { result.reject(e); res.writeHead(500).end(); }
});
const profile = await mkdtemp(join(tmpdir(), 'atlas-personal-browser-'));
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const url = 'http://127.0.0.1:' + server.address().port + '/#dialogue';
const chrome = spawn(process.env.CHROME_PATH || 'chromium', ['--headless=new','--no-sandbox','--disable-dev-shm-usage',
  '--disable-background-networking','--enable-unsafe-swiftshader','--user-data-dir=' + profile, url], {stdio:'ignore'});
chrome.once('error', result.reject);
const closed = once(chrome, 'close');
closed.then(() => result.reject(Error('Chromium se cerró antes de terminar.')), result.reject);
const timer = setTimeout(() => result.reject(Error('Chromium agotó la espera.')), 45000);
try {
  await result.promise;
  if (threeRounds) {
    assert.deepEqual(state.turns.map(turn => turn.answer), ['El muro es gris.', 'Hay dos árboles junto al muro.', 'El suelo tiene losas rectangulares.']);
    console.log('Chromium: tres rondas simuladas con respuesta desde el formulario, avance por eventos y recarga del resultado.');
  } else {
    assert.equal(checkedVariants.size, 8);
    assert.equal(confirmations, 1);
    console.log('Chromium verificó ocho envíos simulados, progreso de estabilidad, borradores, confirmación de E1, Q2 y recuperación.');
  }
} finally {
  clearTimeout(timer);
  chrome.kill();
  for (const stream of streams) stream.end();
  await closed.catch(() => {});
  server.closeAllConnections();
  await new Promise(resolve => server.close(resolve));
  await rm(profile, { recursive:true, force:true });
}

