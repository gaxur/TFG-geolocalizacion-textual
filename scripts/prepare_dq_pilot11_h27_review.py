#!/usr/bin/env python3
"""Prepara revisión perceptual ciega del ASK DQ-Pilot H27."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--request-root",type=Path,required=True);parser.add_argument("--run-root",type=Path,required=True);parser.add_argument("--output-root",type=Path,required=True);args=parser.parse_args()
    if args.output_root.exists():raise SystemExit("output review preexistente")
    request=json.loads((args.request_root/'request.json').read_text());outcome=json.loads((args.run_root/'host-outcome.json').read_text());raw=json.loads((args.run_root/'raw-output.json').read_text())
    if outcome.get('action')!='ASK' or outcome.get('perceptual_review_required') is not True:raise SystemExit('ASK no apto para preparar review')
    media=args.output_root/'blind/media';media.mkdir(parents=True)
    images=[]
    for row in request['images']:
        source=args.request_root/'blind'/row['logical_path'];target=media/f"{row['image_ref']}.jpg"
        if sha256(source)!=row['sha256']:raise SystemExit('imagen divergente')
        shutil.copyfile(source,target);images.append({'candidate_ref':row['candidate_ref'],'image_ref':row['image_ref'],'logical_path':f"media/{target.name}",'sha256':sha256(target),'resolution':row['resolution']})
    package={'schema_version':'1.0','contract_version':'dq-pilot11-h27-blind-review-v1','status':'PENDING_INDEPENDENT_HUMAN_REVIEW','question':outcome['public_question'],'images':images,'criteria':['same_referent_identifiable_across_relevant_views','positive_visual_evidence_grounded','permanent_feature','discriminative_between_candidates','not_already_answered_by_history','user_answerable_in_situ','single_clear_question','no_internal_reference'],'ground_truth_used':False,'ranks_exposed':False,'real_ids_exposed':False,'internal_reasoning_included':False,'automatic_approval':False,'source_raw_sha256':sha256(args.run_root/'raw-output.json'),'native_output_sha256':raw['raw_output_sha256'],'source_outcome_sha256':sha256(args.run_root/'host-outcome.json')}
    package_path=args.output_root/'blind/package.json';package_path.write_text(json.dumps(package,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    template={'schema_version':'1.0','contract_version':'dq-pilot11-h27-human-review-v1','package_sha256':sha256(package_path),'reviewer':None,'reviewed_at_utc':None,'same_referent_identifiable':None,'evidence_grounded':None,'permanent_feature':None,'discriminative':None,'novel_vs_history':None,'user_answerable':None,'question_clear':None,'decision':None,'failure_categories':[],'notes_es':None,'automatic_approval':False}
    (args.output_root/'blind/review.template.json').write_text(json.dumps(template,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    embedded=json.dumps(package,ensure_ascii=False).replace('</','<\\/')
    html=f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DQ-Pilot H27 review</title><style>body{{font-family:system-ui;background:#111;color:#eee;margin:0;padding:20px}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.card{{background:#1d1d1d;padding:10px;border:1px solid #444}}img{{width:100%;cursor:zoom-in}}fieldset{{margin:16px 0}}label{{display:block;margin:8px 0}}textarea{{width:100%;min-height:90px}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}}}</style></head><body><h1>Revisión ciega DQ-Pilot H27</h1><h2 id="question"></h2><p>Evalúa la pregunta, no el razonamiento interno. No se muestran IDs, ranks ni GT.</p><div class="grid" id="images"></div><fieldset><legend>Criterios</legend><div id="criteria"></div><label>Decisión <select id="decision"><option value="">Pendiente</option><option value="approve">Aprobar</option><option value="reject">Rechazar</option><option value="insufficient">Insuficiente</option></select></label><label>Notas<textarea id="notes"></textarea></label><button id="export-button">Exportar JSON</button></fieldset><script>const p={embedded};const questionElement=document.getElementById('question');const imagesElement=document.getElementById('images');const criteriaElement=document.getElementById('criteria');const decisionElement=document.getElementById('decision');const notesElement=document.getElementById('notes');const exportButton=document.getElementById('export-button');questionElement.textContent=p.question;for(const x of p.images){{const c=document.createElement('div');c.className='card';c.innerHTML='<strong>'+x.image_ref+'</strong>';const i=document.createElement('img');i.src=x.logical_path;i.onclick=()=>window.open(i.src,'_blank');c.append(i);imagesElement.append(c)}}for(const k of p.criteria){{const l=document.createElement('label');l.innerHTML='<input type="checkbox" data-key="'+k+'"> '+k;criteriaElement.append(l)}}exportButton.onclick=()=>{{const checks={{}};document.querySelectorAll('[data-key]').forEach(x=>checks[x.dataset.key]=x.checked);const d={{schema_version:'1.0',contract_version:'dq-pilot11-h27-human-review-export-v1',package_sha256:'{sha256(package_path)}',checks,decision:decisionElement.value,notes_es:notesElement.value,automatic_approval:false}};const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{{type:'application/json'}}));a.download='dq-pilot11-h27-human-review.json';a.click()}};</script></body></html>'''
    (args.output_root/'blind/review.html').write_text(html,encoding='utf-8')
    manifest={'schema_version':'1.0','contract_version':'dq-pilot11-h27-review-preparation-v1','status':'HUMAN_REVIEW_PREPARED_NOT_COMPLETED','package_sha256':sha256(package_path),'review_template_sha256':sha256(args.output_root/'blind/review.template.json'),'html_sha256':sha256(args.output_root/'blind/review.html'),'image_count':4,'internal_reasoning_exposed':False,'ground_truth_used':False}
    (args.output_root/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':manifest['status'],'manifest_sha256':sha256(args.output_root/'manifest.json')},sort_keys=True));return 0


if __name__=='__main__':raise SystemExit(main())
