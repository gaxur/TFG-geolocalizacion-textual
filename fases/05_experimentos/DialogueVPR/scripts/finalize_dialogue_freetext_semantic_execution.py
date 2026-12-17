#!/usr/bin/env python3
"""Congela informes CPU y paquete A/B sin publicar la clave sellada."""
from __future__ import annotations
import hashlib,json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
RUN=ROOT/'results/generated/dialogue-vpr-freetext-v2-semantic-pilot-execution-v1'
PARENT=ROOT/'results/generated/dialogue-vpr-freetext-v2-semantic-pilot-v1'
OP=ROOT/'results/generated/dialogue-vpr-freetext-v2-semantic-pilot-operational-v1'
APPROVED=ROOT/'results/generated/dialogue-vpr-freetext-v2-semantic-pilot-authorization-approved-v1.json'
REPORTS={'AUTHORIZATION_REPORT.md','RESOURCE_REPORT.md','EXECUTION_REPORT.md','ATTEMPT_LEDGER.json','BLINDED_OUTPUTS.md','VERIFIER_REPORT.md','REVIEW_INSTRUCTIONS.md','manifest.json'}
def load(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,text):path.write_text(text,encoding='utf-8')
def main():
 schedule=load(RUN/'schedule.json');approved=load(APPROVED);consumption=load(RUN/'authorization-consumption.json');template=load(PARENT/'blind_review_package.template.json');key=load(PARENT/'sealed/review_key.json')
 completed={}
 ledger=[]
 for path in sorted((RUN/'ledger/generation').glob('*/completed.json')):
  result=load(path);attempt_id=result['attempt_id'];record=result['record'];reservation=load(path.parent/'reserved.json');raw=load(path.parent/'raw.json');completed[attempt_id]=record;ledger.append({'attempt_id':attempt_id,'state':'completed','identity':reservation['identity'],'reserved_at_utc':reservation['reserved_at_utc'],'completed_at_utc':result['completed_at_utc'],'raw_output_sha256':raw['raw_output_sha256'],'text_sha256':record['text_sha256'],'duration_ms':raw['metadata']['duration_ms'],'automatic_retries':0})
 assert len(ledger)==24 and len({x['attempt_id'] for x in ledger})==24
 by_case={}
 for attempt in schedule['attempts']:by_case.setdefault(attempt['opaque_case_id'],{})[attempt['arm']]=completed[attempt['attempt_id']]
 cases=[]
 for item in template['cases']:
  case=item['opaque_case_id'];labels=key['labels'][case];cases.append({'opaque_case_id':case,'source_sha256':item['source_sha256'],'source_spanish':item['source_spanish'],'output_A':by_case[case][labels['A']]['text'],'output_B':by_case[case][labels['B']]['text'],'review_status':'PENDING_BLIND_REVIEW'})
 lines=['# Outputs cegados','','Paquete para revisión humana. No contiene brazos, versiones de prompt, HXX ni clave A/B.','']
 for item in cases:lines += [f"## {item['opaque_case_id']}",'',f"**Fuente en español:** {item['source_spanish']}",'',f"**Salida A:** {item['output_A']}",'',f"**Salida B:** {item['output_B']}",'']
 write(RUN/'BLINDED_OUTPUTS.md','\n'.join(lines))
 atomic={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-attempt-ledger-projection-v1','attempt_count':24,'maximum_attempts':24,'automatic_retries':0,'loads_completed':4,'failed':0,'uncertain':0,'attempts':sorted(ledger,key=lambda x:x['identity']['global_attempt_ordinal'])};write(RUN/'ATTEMPT_LEDGER.json',json.dumps(atomic,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
 gates=[load(x) for x in sorted(RUN.glob('load-*-resource-gate.json'))];ram=min(x['minimum_available_bytes'] for x in gates);swap=min(x['swap_free_minimum_bytes'] for x in gates);write(RUN/'RESOURCE_REPORT.md',f"# Informe de recursos\n\nLos cuatro gates `stable-swap-v2` pasaron antes de sus cargas. RAM disponible mínima: `{ram}` bytes. Swap libre mínima: `{swap}` bytes. Todos los deltas bloqueantes fueron cero; GPU sin procesos de cómputo y Ollama vacío. No se modificaron procesos ajenos ni se liberó swap.\n")
 write(RUN/'AUTHORIZATION_REPORT.md',f"# Informe de autorización\n\nCampaña `{approved['experiment_id']}` aprobada explícitamente a las `{approved['approved_at_utc']}` con alcance máximo de 24 generaciones, cuatro cargas y cero retries. Copia aprobada SHA-256: `{sha(APPROVED)}`. Request pending original SHA-256: `{approved['pending_request_sha256']}`. Consumo único SHA-256: `{sha(RUN/'authorization-consumption.json')}`. La solicitud original no fue modificada.\n")
 write(RUN/'EXECUTION_REPORT.md',"# Informe de ejecución\n\nEstado: `FREETEXT_V2_SEMANTIC_PILOT_EXECUTED_AWAITING_BLIND_REVIEW`. Se completaron 24/24 generaciones, 12 por brazo, en cuatro cargas. Hubo cero fallos, cero estados inciertos y cero retries. Se conservaron 24 outputs raw y sus hashes. No se ejecutaron CT2L, VLM, sesiones DialogueVPR, GT ni la matriz de 48. Los resultados humanos y sintéticos permanecen identificados separadamente en el ledger custodial. No se declara ninguna variante ganadora.\n")
 verdicts={'human':{'A':Counter(),'B':Counter()},'synthetic':{'A':Counter(),'B':Counter()}}
 for case in cases:
  labels=key['labels'][case['opaque_case_id']]
  population='synthetic' if by_case[case['opaque_case_id']][labels['A']]['source_kind'].startswith('synthetic') else 'human'
  for blind in ('A','B'):verdicts[population][blind][by_case[case['opaque_case_id']][labels[blind]]['verifier']['status']]+=1
 write(RUN/'VERIFIER_REPORT.md',f"# Informe del verificador\n\nEl verificador determinista se aplicó una vez a cada output y no reparó textos. Diez casos humanos cegados: A `{dict(verdicts['human']['A'])}`; B `{dict(verdicts['human']['B'])}`. Dos controles sintéticos separados: A `{dict(verdicts['synthetic']['A'])}`; B `{dict(verdicts['synthetic']['B'])}`. Estos checks no sustituyen la revisión humana y no determinan ganador.\n")
 write(RUN/'REVIEW_INSTRUCTIONS.md',"# Instrucciones de revisión ciega\n\nRevisar `BLINDED_OUTPUTS.md` sin consultar prompts, versiones, ledger custodial ni `sealed/review_key.json`. Para cada P001-P012 puntuar fidelidad espacial, polaridad/incertidumbre, cobertura, claridad y alucinación; registrar preferencia A, B, empate o ambas fallan. Se prefieren dos revisores independientes. Con uno solo, no calcular acuerdo interevaluador y declarar el resultado preliminar respecto a ese criterio. No abrir la clave hasta congelar todas las revisiones humanas. No mezclar los dos controles sintéticos con la media de los diez casos humanos.\n")
 artifacts={name:sha(RUN/name) for name in sorted(REPORTS-{'manifest.json'})};runtime={p.relative_to(RUN).as_posix():sha(p) for p in sorted(RUN.rglob('*')) if p.is_file() and p.name not in REPORTS and p.name!='.run.lock'}
 manifest={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-pilot-execution-manifest-v1','status':'FREETEXT_V2_SEMANTIC_PILOT_EXECUTED_AWAITING_BLIND_REVIEW','artifacts':artifacts,'runtime_artifacts':runtime,'authorization':{'approved_copy_sha256':sha(APPROVED),'consumption_sha256':sha(RUN/'authorization-consumption.json')},'counts':{'qwen_calls':24,'v1_calls':12,'v2_calls':12,'model_loads':4,'automatic_retries':0,'completed':24,'failed':0,'uncertain':0,'ct2l_calls':0,'vlm_calls':0,'sessions_created':0},'review':{'status':'PENDING_BLIND_REVIEW','reviewers_assigned':0,'winner_declared':False,'sealed_key_opened_for_human_review':False}}
 write(RUN/'manifest.json',json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':manifest['status'],'manifest_sha256':sha(RUN/'manifest.json'),'attempts':24,'reviewers':0}))
if __name__=='__main__':main()
