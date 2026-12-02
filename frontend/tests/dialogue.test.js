import test from 'node:test';
import assert from 'node:assert/strict';
import { buildDialogueAnswer, buildDialogueStart, officialDescriptionMatches, validateDialogueSession } from '../src/dialogue.js';
import { experimentalSessionId,getDescriptionVariant,validateDescriptionVariantManifest } from '../src/description-variants.js';
import {OPERATIONAL_FREETEXT_POLICY,adaptFreeTextStage,buildFreeTextAnswer,buildFreeTextPolicyStart,buildFreeTextStart,buildOperationalFreeTextAnswer,buildOperationalFreeTextStart,compareFreeTextStages,normalizeFreeTextEvents,normalizeFreeTextStatus,reconcilePersistedFreeText,recoveryPointer,recoveryStorageKey,selectPrimaryFreeTextPolicy,validateFreeTextPilot,validateFreeTextPolicyCatalogue,validateFreeTextSession,validateRecoveryPointer} from '../src/dialogue-freetext.js';
import manifest from '../../results/generated/description-length-experiments/manifest.json' with {type:'json'};

test('construye start oficial sin normalizar el texto humano', () => {
  const text='Descripción exacta.\nSegunda línea.';const request=buildDialogueStart({mode:'official',queryId:'H27',description:text});assert.equal(request.description_es,text);assert.equal(request.query_id,'H27');assert.equal(request.policy_id,'legacy-official-v1');
});
test('separa exploratorio y valida literal de respuesta', () => {
  assert.equal(buildDialogueStart({mode:'exploratory',queryId:'X-prueba',description:'Texto libre'}).mode,'exploratory');assert.equal(buildDialogueAnswer({literal:'No, no veo una iglesia.',kind:'negation'}).answer_literal,'No, no veo una iglesia.');
});
test('compara descripciones oficiales byte a byte', () => {
  const query={description_es:'Exacta'};assert.equal(officialDescriptionMatches(query,'Exacta'),true);assert.equal(officialDescriptionMatches(query,'Exacta '),false);
});
test('valida sesión waiting sin exponer rankings', () => {
  const value=validateDialogueSession({contract_version:'atlas-dialogue-session-public-v1',session_id:'dialogue-x',status:'awaiting_answer',current_question:{turn_index:1,question:'¿Ves una plaza?'}});assert.equal(value.current_question.turn_index,1);assert.equal(Object.hasOwn(value,'ranking'),false);
});
test('construye start y respuesta libre para política adaptativa',()=>{
  const start=buildDialogueStart({mode:'exploratory',queryId:'X-prueba',description:'Una calle',policyId:'post-final-answer-retrieval-v1'});assert.equal(start.policy_id,'post-final-answer-retrieval-v1');const answer=buildDialogueAnswer({literal:'No, pero delante veo una farmacia',kind:'free_text'});assert.equal(answer.answer_kind,'free_text');
});
test('valida estado público v2 y rechaza datos cegados',()=>{
  const value=validateDialogueSession({contract_version:'atlas-dialogue-session-public-v2',session_id:'dialogue-x',status:'awaiting_answer',current_question:{turn_index:1,question:'Describe',question_type:'open_spatial'}});assert.equal(value.current_question.question_type,'open_spatial');assert.throws(()=>validateDialogueSession({...value,ranking:[]}));
});
test('construye y valida contratos de sesión v3 sin exponer ranking',()=>{
  const start=buildDialogueStart({mode:'exploratory',queryId:'X-DIALOGUE-V3-FUNCTIONAL-H27-01',description:'Descripción H27',policyId:'post-final-answer-retrieval-v3'});assert.equal(start.policy_id,'post-final-answer-retrieval-v3');
  const value=validateDialogueSession({contract_version:'atlas-dialogue-session-public-v3',session_id:'dialogue-v3',status:'awaiting_answer',current_question:{turn_index:1,question:'Describe'}});assert.equal(value.current_question.turn_index,1);assert.throws(()=>validateDialogueSession({...value,ranking:[]}));
});
test('construye contrato FreeText v1 sin habilitar una sesión',()=>{
  const start=buildDialogueStart({mode:'exploratory',queryId:'X-DIALOGUE-FREETEXT-H27-01',description:'Descripción H27',policyId:'dialogue-vpr-freetext-v1'});assert.equal(start.policy_id,'dialogue-vpr-freetext-v1');
});
test('valida sesión FreeText y adapta snapshots reales al mapa',()=>{
  const results=Array.from({length:10},(_,i)=>({rank:i+1,candidate_id:`c${i}`,latitude:40+i/100,longitude:-3,cosine_similarity:1-i/10}));const session=validateFreeTextSession({contract_version:'atlas-dialogue-freetext-session-public-v1',session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1',experimental_query_id:'X-DIALOGUE-FREETEXT-H27-01',status:'awaiting_answer',turns:[{index:1,question:'¿Pregunta?',answer_literal:null}],stage_snapshots:[{stage:'E0',gallery_id:'madrid-50m',candidate_count:253,results}],current_question:{turn_index:1}});const row=adaptFreeTextStage(session,'E0');assert.equal(row.results.length,10);assert.equal(row.results[0].key,'madrid-50m:c0');assert.equal(buildFreeTextAnswer(' No ').answer_literal,' No ');assert.equal(buildFreeTextStart({queryId:session.experimental_query_id,description:'Texto'}).description_es,'Texto');assert.deepEqual(validateRecoveryPointer(recoveryPointer(session)),recoveryPointer(session));
});
test('rechaza saltos de etapa FreeText y pilotos incompatibles',()=>{
  assert.throws(()=>validateFreeTextSession({contract_version:'atlas-dialogue-freetext-session-public-v1',session_id:'x',policy_id:'dialogue-vpr-freetext-v1',status:'completed',turns:[],stage_snapshots:[{stage:'E1',candidate_count:253,results:[]}]}));assert.throws(()=>validateFreeTextPilot({contract_version:'otro'}));
});
test('reconcilia sesión creada tras perder respuesta sin repetir POST',async()=>{
  let pilotCalls=0,getCalls=0,postCalls=1;const session={contract_version:'atlas-dialogue-freetext-session-public-v1',session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1',experimental_query_id:'X-DIALOGUE-FREETEXT-H27-01',status:'awaiting_answer',turns:[],stage_snapshots:[],current_question:null};const result=await reconcilePersistedFreeText({getPilot:async()=>{pilotCalls++;return{contract_version:'atlas-dialogue-freetext-pilot-public-v1',policy_id:'dialogue-vpr-freetext-v1',experimental_query_id:session.experimental_query_id,session_id:session.session_id};},getSession:async id=>{getCalls++;assert.equal(id,session.session_id);return session;}});assert.equal(result.session_id,session.session_id);assert.deepEqual({pilotCalls,getCalls,postCalls},{pilotCalls:1,getCalls:1,postCalls:1});
});
test('valida catálogo medium provisional default-off y start ligado',()=>{
 const catalogue=validateFreeTextPolicyCatalogue({contract_version:'atlas-dialogue-freetext-policy-catalogue-v1',policies:[{policy_id:'dialogue-vpr-freetext-v1-medium-provisional',description_length:'medium',enabled:false,provisional:true,variants:[{variant_id:'H27-medium',length:'medium'}]}]});assert.equal(catalogue.policies[0].enabled,false);assert.deepEqual(buildFreeTextPolicyStart({policyId:'dialogue-vpr-freetext-v1-medium-provisional',variantId:'H27-medium'}),{schema_version:'1.0',contract_version:'atlas-dialogue-freetext-start-request-v2',policy_id:'dialogue-vpr-freetext-v1-medium-provisional',variant_id:'H27-medium'});assert.throws(()=>buildFreeTextPolicyStart({policyId:'dialogue-vpr-freetext-v1-medium-provisional',variantId:'H38-medium'}));
});
test('recovery pointer v2 conserva policy variant y manifest',()=>{
 const session={session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1-medium-provisional',variant_id:'H27-medium',variant_manifest_sha256:'a'.repeat(64),experimental_query_id:'X-H27-medium'};const pointer=recoveryPointer(session);assert.equal(pointer.version,3);assert.equal(pointer.variant_id,'H27-medium');assert.deepEqual(validateRecoveryPointer(pointer),pointer);assert.equal(validateRecoveryPointer({...pointer,version:1}),null);
});
test('sesión medium exige variant y manifest explícitos',()=>{
 const results=Array.from({length:10},(_,i)=>({rank:i+1,candidate_id:`c${i}`,latitude:40+i/100,longitude:-3,cosine_similarity:1-i/10}));const base={contract_version:'atlas-dialogue-freetext-session-public-v1',session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1-medium-provisional',experimental_query_id:'X-H27-medium',status:'awaiting_answer',turns:[],stage_snapshots:[{stage:'E0',candidate_count:253,results}]};assert.throws(()=>validateFreeTextSession(base));assert.equal(validateFreeTextSession({...base,variant_id:'H27-medium',variant_manifest_sha256:'a'.repeat(64)}).variant_id,'H27-medium');
});
test('valida respuesta pública operacional real y actualiza E0',()=>{
 const results=Array.from({length:10},(_,i)=>({rank:i+1,candidate_id:`c${i}`,latitude:40+i/100,longitude:-3,cosine_similarity:1-i/10}));const session=validateFreeTextSession({schema_version:'1.0',contract_version:'atlas-dialogue-freetext-operational-session-public-v1',session_id:'freetext-operational-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1-operational',description_es:'Una descripción libre',description_sha256:'a'.repeat(64),experimental_query_id:'freetext-operational-00000000-0000-0000-0000-000000000000',status:'waiting_user',turns:[{index:1,question:'¿Pregunta?',answer_literal:null}],stage_snapshots:[{stage:'E0',gallery_id:'madrid-50m',candidate_count:253,ranking_sha256:'b'.repeat(64),results}],current_question:{turn_index:1,question_id:'q1',question:'¿Pregunta?',question_sha256:'c'.repeat(64)},final_stage:null,session_sha256:'d'.repeat(64)});assert.equal(session.status,'waiting_user');assert.equal(adaptFreeTextStage(session,'E0').results.length,10);
});
test('selecciona política operacional y liga inicio/respuesta a operaciones únicas',()=>{
 const catalogue=validateFreeTextPolicyCatalogue({contract_version:'atlas-dialogue-freetext-policy-catalogue-v1',policies:[{policy_id:'dialogue-vpr-freetext-v1',available:true},{policy_id:OPERATIONAL_FREETEXT_POLICY,available:true,enabled:true},{policy_id:'dialogue-vpr-freetext-v1-medium-provisional',available:false,enabled:false,provisional:true,description_length:'medium',variants:[]}]});
 assert.equal(selectPrimaryFreeTextPolicy(catalogue),OPERATIONAL_FREETEXT_POLICY);const start=buildOperationalFreeTextStart({description:'  Veo una plaza  ',clientOperationId:'start-1'});assert.equal(start.description_es,'Veo una plaza');assert.equal(start.client_operation_id,'start-1');
 const answer=buildOperationalFreeTextAnswer({literal:' Sí, delante. ',turnIndex:1,questionId:'question-1',clientOperationId:'answer-1'});assert.deepEqual({turn:answer.turn_index,question:answer.question_id,text:answer.answer_literal,operation:answer.client_operation_id},{turn:1,question:'question-1',text:'Sí, delante.',operation:'answer-1'});assert.throws(()=>buildOperationalFreeTextAnswer({literal:'Sí',turnIndex:1}));
});
test('normaliza estados, eventos y compara E0/E1 sin afirmar mejora geográfica',()=>{
 const e0=[{rank:1,candidate_id:'a'},{rank:2,candidate_id:'b'}],e1=[{rank:1,candidate_id:'b'},{rank:2,candidate_id:'a'}],session={stage_snapshots:[{stage:'E0',results:e0},{stage:'E1',results:e1}]};assert.equal(normalizeFreeTextStatus('awaiting_answer'),'waiting_user');assert.equal(normalizeFreeTextStatus('otro'),'unknown');assert.deepEqual(compareFreeTextStages(session,'E1').map(x=>x.rank_change),[1,-1]);assert.equal(normalizeFreeTextEvents({events:[{event_id:4,stage_id:'E1',status:'awaiting_answer'}]})[0].state,'waiting_user');
});
test('recovery v3 queda aislada por policy y admite puntero histórico v2',()=>{
 const pointer=recoveryPointer({session_id:'freetext-operational-00000000-0000-0000-0000-000000000000',policy_id:OPERATIONAL_FREETEXT_POLICY,updated_at_utc:'2026-11-15T00:00:00Z'});assert.equal(pointer.version,3);assert.equal(validateRecoveryPointer(pointer).policy_id,OPERATIONAL_FREETEXT_POLICY);assert.notEqual(recoveryStorageKey(OPERATIONAL_FREETEXT_POLICY),recoveryStorageKey('dialogue-vpr-freetext-v1'));assert.ok(validateRecoveryPointer({version:2,session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1',query_id:'X-old'}));
});
test('recovery operacional exige prefijo de producto y versión 3',()=>{
 const pointer={version:3,session_id:'freetext-operational-00000000-0000-0000-0000-000000000000',policy_id:'dialogue-vpr-freetext-v1-operational',variant_id:null,manifest_sha256:null,query_id:null};assert.deepEqual(validateRecoveryPointer(pointer),pointer);assert.equal(validateRecoveryPointer({...pointer,session_id:'dialogue-freetext-00000000-0000-0000-0000-000000000000'}),null);assert.equal(validateRecoveryPointer({...pointer,version:2}),null);
});
test('expone 24 variantes equilibradas y genera IDs exploratorios',()=>{
  const document=validateDescriptionVariantManifest(manifest);assert.equal(document.variant_count,24);assert.equal(document.condition_count,48);
  for(const length of ['short','medium','long'])assert.equal(document.variants.filter(row=>row.length===length).length,8);
  const variant=getDescriptionVariant(document,'H27','short');assert.equal(variant.word_count,24);assert.equal(experimentalSessionId('H27','short'),'X-H27-short');assert.throws(()=>experimentalSessionId('H38','short'));
});
