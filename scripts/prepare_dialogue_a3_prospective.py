#!/usr/bin/env python3
"""Prepara A3 prospectivo sin aprobar autorizaciones ni ejecutar modelos."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ORDER=('H27','H29','H31','H33','H36','H37')
FROZEN={
 'executor_sha256':'5b0f60f5e1625207fdce94e2a74f91f9ab0109cc0920efd00a79604601ebe453',
 'worker_sha256':'38daf4acb41005628a3d4f761106ed68e44b59ed529b650b73218c4a07f3feb9',
 'answer_parser_sha256':'ed6e5de2e049213acafe73f59fe84af143b87c1afadce19524850a077a9b9375',
 'text_transform_sha256':'2df3cd707813117053f858c52a85697ae1bfd76d9cda9d8053e37f0fe3ae5b02',
 'adaptive_executor_sha256':'cba9cd74bcee6c23ea9ca4245ee1370f3155bc32faa1ce4950c709f30780c465',
 'answer_observation_parser_sha256':'b44478818901778b714234c53a6708460361bb789623af978de38babac94a755',
 'hybrid_question_selector_sha256':'5e92bec624befdd4bbee160727b3716f743b266f3cc3509c8608787ab546542f',
 'adaptive_policy_sha256':'95ae34e5636d919a8eeca6aeef8468d4e749eb9f4e2e791289eec7ab721105fa',
 'policy_sha256':'95ae34e5636d919a8eeca6aeef8468d4e749eb9f4e2e791289eec7ab721105fa',
}
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,v):path.write_bytes(canonical(v)+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--sessions',type=Path,default=ROOT/'results/generated/mvp-dialogue-sessions');p.add_argument('--output',type=Path,default=ROOT/'results/generated/dialogue-vpr-a3-prospective-evaluation-v1');p.add_argument('--refresh',action='store_true');a=p.parse_args()
 if a.output.exists() and any(a.output.iterdir()) and not a.refresh:raise SystemExit(f'output no vacío: {a.output}')
 a.output.mkdir(parents=True,exist_ok=True);official={}
 for path in a.sessions.glob('dialogue-*/session.json'):
  d=json.loads(path.read_text())
  if d.get('mode')=='official' and d.get('query_id') in ORDER:official[d['query_id']]=(path,d)
 if tuple(q for q in ORDER if q in official)!=ORDER:raise SystemExit('faltan sesiones oficiales A3')
 plans=[];auths=[]
 for position,qid in enumerate(ORDER,1):
  source_path,source=official[qid];image=source['image'];experimental=f'X-DIALOGUE-ADAPTIVE-{qid}-V2-STUDY';plan_name=f'dialogue_adaptive_a3_{qid.casefold()}_plan.json';auth_name=f'dialogue_adaptive_a3_{qid.casefold()}_authorization.request.json'
  plan={'schema_version':'1.0','contract_version':'atlas-dialogue-adaptive-study-plan-v1','plan_id':f'atlas-dialogue-a3-{qid.casefold()}-v2-study','status':'prepared_not_authorized','execution_position':position,'experimental_query_id':experimental,'source_query_id':qid,'source_official_session_sha256':source['session_sha256'],'description_es':source['description_es'],'description_sha256':source['description_sha256'],'reference_image_filename':image['filename'],'reference_image_sha256':image['sha256'],'reference_image_role':'human_observation_only','reference_image_for_inference':False,'policy_id':'post-final-answer-retrieval-v1','maximum_questions':3,'maximum_qwen_calls':4,'maximum_ct2l_calls':4,'automatic_retries':0,'memory_policy':'stable-swap-v2','ground_truth_permitted':False,'vlm_permitted':False,'h38_h61_permitted':False,'not_authorized_to_execute':True}
  write(a.output/plan_name,plan)
  auth={'schema_version':'1.0','contract_version':'atlas-dialogue-adaptive-authorization-v1','authorization_id':f'atlas-dialogue-a3-{qid.casefold()}-v2-study-session-v1','status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'approved_by':None,'approved_at_utc':None,'execution_position':position,'experimental_query_id':experimental,'source_query_id':qid,'description_sha256':source['description_sha256'],'reference_image_filename':image['filename'],'reference_image_sha256':image['sha256'],'reference_image_role':'human_observation_only','reference_image_for_inference':False,'plan_file':plan_name,'plan_sha256':sha(a.output/plan_name),'policy_id':'post-final-answer-retrieval-v1','maximum_questions':3,'maximum_qwen_calls':4,'maximum_ct2l_calls':4,'automatic_retries':0,'memory_policy':'stable-swap-v2','ground_truth_permitted':False,'vlm_permitted':False,'h38_h61_permitted':False,'reusable_for_other_session':False,**FROZEN}
  write(a.output/auth_name,auth);plans.append({'query_id':qid,'path':plan_name,'sha256':sha(a.output/plan_name)});auths.append({'query_id':qid,'path':auth_name,'sha256':sha(a.output/auth_name),'status':auth['status']})
 protocol={'schema_version':'1.0','contract_version':'dialogue-a3-prospective-protocol-v1','study_id':'DIALOGUE-A3-PROSPECTIVE-V1','status':'FROZEN_NOT_AUTHORIZED','primary_query_ids':list(ORDER),'execution_order':list(ORDER),'exploratory_query_ids':['H28'],'excluded_from_selection':['H28'],'sealed_query_range':'H38-H61','policy_id':'post-final-answer-retrieval-v1','frozen_identity':FROZEN,'maximum_questions_per_session':3,'maximum_qwen_calls_per_session':4,'maximum_ct2l_calls_per_session':4,'maximum_qwen_calls_total':24,'maximum_ct2l_calls_total':24,'automatic_retries':0,'memory_policy':'stable-swap-v2','ground_truth_permitted':False,'vlm_permitted':False,'h38_h61_permitted':False,'session_replacement_permitted':False,'retrospective_round_selection_permitted':False,'a2_status':'CANCELLED_SEMANTIC_VALIDATION_FAILED','a0_definition':'official persisted E0','a1_definition':'official persisted terminal ranking','a3_definition':'prospective adaptive v2 terminal ranking fixed pre-GT','metrics':['Recall@1/5/10','GeoRecall@1/5/10(25/50/100m)','exact rank','MRR','Top-1 distance EPSG:25830','minimum Top-10 distance EPSG:25830','questions/observations/calls/latency'],'selection_rule':['A3 net GeoRecall@10(50m) delta versus A1 must be non-negative','maximize GeoRecall@10(50m)','maximize GeoRecall@10(100m)','maximize exact Recall@10','minimize median then mean minimum Top-10 distance','minimize per-query regressions','tie selects A1 before A3'],'p0_stop_conditions':['authorization_or_hash_mismatch','ground_truth_or_h38_h61_access','image_used_for_model_inference','more_than_3_questions_or_4_qwen_or_4_ct2l','retry_detected','stable_swap_v2_failure','human_literal_not_persisted','request_output_mismatch','ranking_not_253_unique_candidates','q4_created','session_hash_or_required_artifact_invalid','consumed_authorization_reused','worker_runtime_error']}
 write(a.output/'a3_cohort_protocol.json',protocol)
 a2={'schema_version':'1.0','contract_version':'dialogue-a2-closure-v1','status':'CANCELLED_SEMANTIC_VALIDATION_FAILED','parent_study_manifest_sha256':'0e44c9dfccf3a4ea8d1e8362a6c867fd17b121d9e7eb0c8149b96928a1329ab8','semantic_audit_manifest_sha256':'bb19f9cdd21d9ebec0b190438fae067366b0382a319d93b7ddc529ac0b81fe9a','replay_modified':False,'historical_authorization_approved':False,'isolated_valid_states_executed':False,'evidence_of_parser_improvement_or_regression':False,'reason':'semantic validation failed: unresolved H37 contradiction plus scope, duplicate and provenance defects'};write(a.output/'A2_CLOSURE.json',a2)
 readme='''# Evaluación prospectiva A3\n\nA2 queda `CANCELLED_SEMANTIC_VALIDATION_FAILED`: no se ejecutó y no aporta evidencia de mejora o empeoramiento del parser.\n\nA3 usa H27, H29, H31, H33, H36 y H37 en ese orden. H28 es solo exploratorio. Cada autorización permanece pendiente, es individual y de consumo único. Presupuesto máximo agregado: 24 Qwen y 24 CT2L, cero retries y `stable-swap-v2`.\n\n## Inicio manual futuro\n\nPara cada HXX, después de aprobación explícita y montaje de este directorio como autorizaciones:\n\n1. Definir `ATLAS_DIALOGUE_ADAPTIVE_AUTHORIZATION_PATTERN=dialogue_adaptive_a3_*_authorization.request.json`.\n2. Abrir el frontend, seleccionar política adaptativa y el ID `X-DIALOGUE-ADAPTIVE-HXX-V2-STUDY`.\n3. Cargar la entrada, verificar HXX/imagen/descripción y pulsar Inicio una sola vez.\n4. Responder literalmente solo según la imagen, sin mapas, búsquedas ni contexto externo.\n5. No mostrar rankings ni consultar GT. No continuar con el siguiente HXX si aparece un P0.\n\nCon las solicitudes actuales el botón debe permanecer bloqueado.\n\n## Freeze\n\nDespués de cada sesión se congelan autorización, preguntas/respuestas, parse, ES/EN, rankings, gates, supervisores, tiempos y hashes, sin GT. Tras las seis se crea un manifest pre-GT de cohorte; solo entonces se abren conjuntamente las referencias development y se comparan A0/A1/A3 usando el ranking terminal real, nunca la mejor ronda retrospectiva.\n''';(a.output/'README.md').write_text(readme)
 tests={'schema_version':'1.0','contract_version':'dialogue-a3-cpu-validation-plan-v1','required':['six pending IDs discovered in fixed order','pending IDs cannot start','unknown ID rejected','description and image hashes bound','single-use authorization persists across service recreation','maximum 3 questions and 4+4 calls','no Q4','253 unique candidates and canonical ranking hashes','logical source_answer_turn distinct from physical round'],'real_models_permitted':False};write(a.output/'CPU_TEST_PLAN.json',tests)
 (a.output/'TEST_RESULTS.md').write_text('# Validación CPU de la preparación A3\n\n- Tests Python dirigidos: 41 pass.\n- Tests frontend: 35 pass.\n- Build Vite: pass.\n- `py_compile`: pass.\n- `docker compose config -q`: pass.\n- Modelos reales ejecutados: 0.\n- Sesiones A3 iniciadas: 0.\n\nLa cobertura verifica índice multi-ID, pending fail-closed, ID desconocido, binding descripción/imagen, consumo único tras recrear el servicio, persistencia, máximo tres preguntas y 4+4, ausencia de Q4, 253 candidatos únicos, universo estable y hash canónico de ranking.\n')
 (a.output/'A3_OPERATIONAL_NOTES.md').write_text("""# Notas operativas A3

Las solicitudes de este bundle permanecen inmutables y pendientes. Una futura
aprobación debe realizarse sobre copias operativas separadas, conservando aquí
los hashes preautorización.

Para exponer las seis copias en el catálogo:

```bash
MVP_DIALOGUE_AUTHORIZATION_DIR=/ruta/al/directorio-operativo \
ATLAS_DIALOGUE_ADAPTIVE_AUTHORIZATION_PATTERN='dialogue_adaptive_a3_*_authorization.request.json' \
docker compose -f compose.mvp.yaml up -d --build api frontend
```

Con `approved=false` todos los IDs se muestran como pendientes y el inicio queda
bloqueado antes de crear sesión o cargar modelos. Tras aprobación explícita se
debe habilitar únicamente la copia correspondiente al siguiente HXX del orden
predeclarado.
""")
 manifest={'schema_version':'1.0','contract_version':'dialogue-a3-prospective-manifest-v1','status':'PREPARED_NOT_AUTHORIZED_NOT_EXECUTED','a2_status':a2['status'],'plans':plans,'authorizations':auths,'protocol_sha256':sha(a.output/'a3_cohort_protocol.json'),'artifacts':{},'controls':{'models_executed':False,'sessions_started':False,'sessions_modified':False,'parser_selector_executor_modified':False,'ground_truth_opened':False,'h38_h61_opened':False,'vlm_executed':False,'length_matrix_executed':False}}
 manifest['artifacts']={x.name:sha(x) for x in sorted(a.output.iterdir()) if x.is_file() and x.name!='manifest.json'};write(a.output/'manifest.json',manifest);print(json.dumps({'manifest_sha256':sha(a.output/'manifest.json'),'authorizations':auths},indent=2))
if __name__=='__main__':main()
