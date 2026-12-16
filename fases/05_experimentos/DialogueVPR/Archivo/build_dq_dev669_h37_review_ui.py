#!/usr/bin/env python3
"""Construye una UI local ciega para revisar dos vistas H37."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path


FORM_VERSION = "dq-dev669-blind-two-view-form-v1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind-root", type=Path, required=True)
    args = parser.parse_args()
    package_path = args.blind_root / "package.json"
    package = json.loads(package_path.read_text(encoding="utf-8"))
    if package.get("contract_version") != "blind-two-view-semantic-review-v1" or [row.get("view_alias") for row in package.get("views", [])] != ["VIEW-A", "VIEW-B"]:
        raise SystemExit("paquete ciego incompatible")
    for row in package["views"]:
        path = args.blind_root / row["logical_path"]
        if not path.is_file() or sha(path) != row["sha256"]:
            raise SystemExit(f"vista divergente: {row['view_alias']}")
    package_sha = sha(package_path)
    fixture = {"form_version": FORM_VERSION, "package_sha256": package_sha, "views": [{"alias": row["view_alias"], "path": row["logical_path"]} for row in package["views"]], "decision_values": ["A_CLEAR_PERMANENT_DIFFERENCE", "B_NO_SUFFICIENT_DIFFERENCE", "C_INSUFFICIENT_TO_DECIDE"]}
    fixture_json = json.dumps(fixture, ensure_ascii=False).replace("</", "<\\/")
    css = """*{box-sizing:border-box}body{margin:0;background:#ebe9e1;color:#18211d;font:15px system-ui,sans-serif}header{background:#183f35;color:#fff;padding:18px;position:sticky;top:0;z-index:3}main{max-width:1500px;margin:auto;padding:20px}.notice,.card,.difference{background:#fff;border:1px solid #cbd1cc;border-radius:12px;padding:16px;margin:14px 0}.views{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.view{background:#151a17;border-radius:10px;padding:10px;color:#fff}.view img{width:100%;height:440px;object-fit:contain;cursor:zoom-in}.view img.zoom{position:fixed;inset:2vh 2vw;width:96vw;height:96vh;background:#111;z-index:20;cursor:zoom-out;padding:10px}label{display:block;margin:10px 0;font-weight:600}textarea,input,select,button{width:100%;font:inherit;padding:9px;border:1px solid #aeb8b1;border-radius:7px}textarea{min-height:72px;font-weight:400}button{cursor:pointer;background:#285f50;color:white;border:0;margin:6px 0}.secondary{background:#57635e}.danger{background:#8b4139}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.status{padding:10px;font-weight:700}.muted{color:#58645f;font-weight:400}.difference h3{display:flex;justify-content:space-between;align-items:center}.difference h3 button{width:auto;padding:6px 10px}@media(max-width:850px){.views,.grid{grid-template-columns:1fr}.view img{height:320px}}"""
    script = """const fixture=JSON.parse(document.getElementById('fixture').textContent);let nextId=1;const differences=document.getElementById('differences'),status=document.getElementById('status');
const esc=s=>String(s).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]));
document.querySelectorAll('.view img').forEach(img=>img.onclick=()=>img.classList.toggle('zoom'));
function options(values){return '<option value="">Pendiente</option>'+values.map(v=>`<option value="${v}">${v}</option>`).join('')}
function addDifference(seed={}){const id=seed.difference_id||`D${String(nextId++).padStart(2,'0')}`,node=document.createElement('section');node.className='difference';node.dataset.id=id;node.innerHTML=`<h3><span>Diferencia ${esc(id)}</span><button type="button" class="danger remove">Eliminar</button></h3><div class="grid"><label>Evidencia positiva en VIEW-A<textarea class="ev-a"></textarea></label><label>Evidencia positiva en VIEW-B<textarea class="ev-b"></textarea></label></div><label>Referente espacial común<textarea class="referent"></textarea></label><label>¿Por qué serían incompatibles en ese referente?<textarea class="incompatible"></textarea></label><div class="grid"><label>Permanencia VIEW-A<select class="perm-a">${options(['yes','no','uncertain'])}</select></label><label>Permanencia VIEW-B<select class="perm-b">${options(['yes','no','uncertain'])}</select></label><label>Observable VIEW-A<select class="obs-a">${options(['yes','no','uncertain'])}</select></label><label>Observable VIEW-B<select class="obs-b">${options(['yes','no','uncertain'])}</select></label><label>Dependencia de perspectiva<select class="perspective">${options(['safe','dependent','uncertain'])}</select></label><label>¿Pueden coexistir?<select class="coexist">${options(['yes','no','uncertain'])}</select></label><label>Incertidumbre<select class="uncertainty">${options(['low','medium','high'])}</select></label><label>¿Potencialmente discriminativa?<select class="discriminative">${options(['yes','no','uncertain'])}</select></label></div><label>Notas de esta diferencia<textarea class="diff-notes"></textarea></label>`;differences.append(node);node.querySelector('.remove').onclick=()=>node.remove();const map={'ev-a':'evidence_A_es','ev-b':'evidence_B_es','referent':'same_referent_es','incompatible':'incompatibility_es','perm-a':'permanent_A','perm-b':'permanent_B','obs-a':'observable_A','obs-b':'observable_B','perspective':'perspective_safe','coexist':'may_coexist','uncertainty':'uncertainty','discriminative':'potentially_discriminative','diff-notes':'notes_es'};for(const [cls,key] of Object.entries(map))if(seed[key]!=null)node.querySelector('.'+cls).value=seed[key];}
function value(node,cls){const v=node.querySelector('.'+cls).value.trim();return v||null}
function build(){const decision=document.getElementById('decision').value||null,reviewer=document.getElementById('reviewer').value.trim()||null,records=[...differences.children].map(node=>({difference_id:node.dataset.id,evidence_A_es:value(node,'ev-a'),evidence_B_es:value(node,'ev-b'),same_referent_es:value(node,'referent'),incompatibility_es:value(node,'incompatible'),permanent_A:value(node,'perm-a'),permanent_B:value(node,'perm-b'),observable_A:value(node,'obs-a'),observable_B:value(node,'obs-b'),perspective_safe:value(node,'perspective'),may_coexist:value(node,'coexist'),uncertainty:value(node,'uncertainty'),potentially_discriminative:value(node,'discriminative'),notes_es:value(node,'diff-notes')}));const complete=Boolean(reviewer&&decision);return{schema_version:'1.0',contract_version:'dq-dev669-h37-human-review-export-v1',form_version:fixture.form_version,package_sha256:fixture.package_sha256,status:complete?'reviewed':'draft',reviewer,reviewed_at_utc:complete?new Date().toISOString():null,technical_adequacy:{'VIEW-A':document.getElementById('tech-a').value||null,'VIEW-B':document.getElementById('tech-b').value||null},candidate_differences:records,overall_decision:decision,notes_es:document.getElementById('notes').value.trim()||null,automatic_approval:false}}
function save(doc){const blob=new Blob([JSON.stringify(doc,null,2)+'\\n'],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='dq-dev669-h37-human-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
document.getElementById('add').onclick=()=>addDifference();document.getElementById('export').onclick=()=>{try{const doc=build();save(doc);status.textContent=`Exportado como ${doc.status}. Ninguna diferencia se aprueba automáticamente.`}catch(e){status.textContent=e.message}};addDifference();document.documentElement.dataset.ready='true';"""
    html_doc = f'''<!doctype html><html lang="es" data-ready="false"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'"><title>Revisión ciega de dos vistas</title><style>{css}</style></head><body><header><strong>Revisión semántica ciega · VIEW-A / VIEW-B</strong><div>Evalúa únicamente los píxeles. No busques contexto externo.</div></header><main><section class="notice"><h2>Instrucciones</h2><ul>{''.join(f'<li>{html.escape(text)}</li>' for text in package['instructions'])}</ul><p class="muted">No es obligatorio encontrar diferencias. B indica que no hay evidencia suficiente; C indica que no puedes decidir con seguridad.</p></section><section class="views">{''.join(f'<article class="view"><h2>{row["alias"]}</h2><img src="{html.escape(row["path"])}" alt="{row["alias"]}, pulsa para ampliar"></article>' for row in fixture['views'])}</section><section class="card"><div class="grid"><label>Revisor/a<input id="reviewer" autocomplete="off"></label><label>Adecuación VIEW-A<select id="tech-a"><option value="">Pendiente</option><option>adequate</option><option>limited</option><option>insufficient</option></select></label><label>Adecuación VIEW-B<select id="tech-b"><option value="">Pendiente</option><option>adequate</option><option>limited</option><option>insufficient</option></select></label><label>Decisión final<select id="decision"><option value="">Pendiente</option><option value="A_CLEAR_PERMANENT_DIFFERENCE">A · Diferencia permanente clara</option><option value="B_NO_SUFFICIENT_DIFFERENCE">B · Sin diferencia suficiente</option><option value="C_INSUFFICIENT_TO_DECIDE">C · Insuficiente para decidir</option></select></label></div><label>Notas generales<textarea id="notes"></textarea></label></section><h2>Diferencias candidatas</h2><div id="differences"></div><button id="add" type="button" class="secondary">Añadir otra diferencia</button><button id="export" type="button">Exportar revisión JSON</button><div id="status" class="status" role="status"></div></main><script type="application/json" id="fixture">{fixture_json}</script><script>{script}</script></body></html>'''
    (args.blind_root / "review.html").write_text(html_doc, encoding="utf-8")
    print(json.dumps({"status": "UI_READY", "html": str(args.blind_root / "review.html"), "sha256": sha(args.blind_root / "review.html")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
