import test from 'node:test';
import assert from 'node:assert/strict';
import { dqEvidenceMarkup, dqSessionFromFragment, validateDQEvidence } from '../src/dq-visual-evidence.js';

const hash = 'a'.repeat(64);
const row = {candidate_id:'celda',rank:1,sha256:hash,source_url:'https://www.mapillary.com/app/?pKey=1',
  media_path:'/dialogue-freetext/sessions/session-a/historical-media/I1'};
const session = {session_id:'session-a',execution_mode:'historical_replay',supervised:false,gpu_used:false,search_executed:false,
  stage_snapshots:[{candidate_count:253,ranking_sha256:hash}],
  historical_replay:{original_en:'What is visible?',source_question_sha256:hash,provenance:{sha256:{ranking:hash,question:hash}}},
  visual_evidence:Array.from({length:4},(_,i)=>({...row,rank:i+1,media_path:row.media_path.slice(0,-1)+(i+1)}))};

test('la interfaz rechaza procedencia histórica declarada como nueva o incoherente', () => {
  assert.equal(validateDQEvidence(session),session);
  assert.throws(()=>validateDQEvidence({...session,execution_mode:'real'}),/Procedencia/);
  assert.throws(()=>validateDQEvidence({...session,search_executed:true}),/Procedencia/);
  assert.throws(()=>validateDQEvidence({...session,stage_snapshots:[{candidate_count:253,ranking_sha256:'b'.repeat(64)}]}),/Procedencia/);
});

test('el visor no acepta fotos cruzadas, URL externas de medio ni enlaces arbitrarios', () => {
  for(const bad of [{media_path:row.media_path.replace('session-a','session-b')}, {media_path:'https://example.test/I1'}, {source_url:'javascript:alert(1)'}]) {
    assert.throws(()=>validateDQEvidence({...session,visual_evidence:[...session.visual_evidence.slice(0,3),{...row,...bad}]}),/Mapillary/);
  }
});

test('producción espera Qwen y no ofrece traducción manual de la pregunta oficial', () => {
  const visual = {...session, historical_replay:null, controller_state:'AWAITING_TRANSLATION',
    visual_review:{original_en:'What is visible?'}, execution_mode:'real'};
  const render = data => dqEvidenceMarkup(data, '/api/v1', value => String(value));
  assert.match(render(visual), /traducción supervisada con Qwen/);
  assert.doesNotMatch(render(visual), /save-supervised-translation/);
  assert.match(render({...visual, execution_mode:'cpu_fixture'}), /save-supervised-translation/);
});

test('un enlace local solo puede recuperar una sesión DQ de formato UUID', () => {
  const id='dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51';
  assert.equal(dqSessionFromFragment(`#dq-session=${id}`),id);
  for (const invalid of ['', '#dq-session=https://example.test', `#dq-session=${id}/anything`, '#dq-session=freetext-application-123']) {
    assert.equal(dqSessionFromFragment(invalid),null);
  }
});

test('muestra la pregunta nativa sin atribuirle idioma y mantiene la revisión separada de la respuesta', () => {
  const original='¿Qué tipo de arquitectura se puede ver claramente en el lado derecho de la calle?';
  const html=dqEvidenceMarkup({...session,historical_replay:null,controller_state:'AWAITING_QUESTION_REVIEW',
    visual_review:{original_en:original},execution_mode:'real'},'/api/v1',String);
  assert.ok(html.includes(original));
  assert.doesNotMatch(html,/Pregunta original EN/);
  assert.match(html,/Esta revisión no envía una respuesta/);
  assert.match(html,/Aceptar pregunta para traducir/);
  assert.match(html,/Rechazar/);
});

test('identifica Q2 como fragmento rechazado y presenta solo el paso de revisión', () => {
  const text='¿Qué material se usa para el pavimento en la plaza?';
  const recovered={...session,historical_replay:null,execution_mode:'real',supervised:true,round_index:1,
    controller_state:'AWAITING_QUESTION_REVIEW',
    visual_evidence:session.visual_evidence.map((r,i)=>({...r,media_path:`/dialogue-freetext/sessions/session-a/visual-media/E1-I${i+1}`})),
    visual_review:{recovered_question_es:text,question_provenance:'recovered_rejected_literal',ranking_sha256:hash,
      panel_sha256:hash,generation_sha256:hash,source_question_sha256:hash,image_sha256s:Array(4).fill(hash),
      literal_recovery:{failed_operation_id:'12c0bd04-9eb7-41b8-8b87-73b0b674d955',original_output_sha256:hash,
        failed_terminal_sha256:hash,native_terminal_status:'HOST_REJECTED',utf8_byte_range:[1933,1986]}}};
  assert.equal(validateDQEvidence(recovered),recovered);
  const html=dqEvidenceMarkup(recovered,'/api/v1',String);
  assert.ok(html.includes(text));
  assert.match(html,/Fragmento literal recuperado de una salida rechazada/);
  assert.match(html,/Aprobar revisión perceptual y habilitar respuesta/);
  assert.doesNotMatch(html,/DQ-Pilot oficial|Aceptar pregunta para traducir/);
  assert.throws(()=>validateDQEvidence({...recovered,visual_review:{...recovered.visual_review,original_en:text}}),/Recuperación literal/);
});
