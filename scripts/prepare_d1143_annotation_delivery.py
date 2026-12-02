#!/usr/bin/env python3
"""Prepara una entrega ciega aislada D114.3, sin hashes o metadatos científicos."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


EXPECTED_FIXTURE_SHA256 = "905ae07e127a291490be90fe1391c27c3ee45480ec46c0f658e9b01475b5022c"
REVIEW_INSTRUCTIONS = (
    "Evalúe solo la calidad técnica visible y la observabilidad. No evalúe relevancia, representatividad, "
    "ubicación ni utilidad geográfica. No consulte predicciones Qwen, etiquetas D111, mapas, candidatos, "
    "rankings, GT, metadatos, manifest, auditoría CPU o ledger. Aceptable admite una imperfección limitada "
    "si la vista sigue siendo técnicamente utilizable; limitada exige al menos un defecto LIMITED; rechazada "
    "exige un defecto SEVERE que impide usar la vista de forma segura; incierta exige severidad UNKNOWN. "
    "NONE exige cero defectos. Describa el motivo observable sin inferir causas no visibles."
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render_html(view_ids: list[str], fixture_id: str, instructions: str) -> str:
    payload = json.dumps({"fixture_id": fixture_id, "view_ids": view_ids}, ensure_ascii=False).replace("</", "<\\/")
    policy = instructions.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>D114.3 revisión técnica ciega</title>
<style>body{{font:15px system-ui;max-width:1200px;margin:auto;padding:1rem;background:#eee9df}}header{{position:sticky;top:0;background:#173a32;color:white;padding:1rem;z-index:2}}article{{background:white;border:1px solid #bbb;padding:1rem;margin:1rem 0}}img{{width:100%;max-height:620px;object-fit:contain;background:#222}}label{{display:block;margin:.6rem 0}}select,textarea,input{{width:100%;padding:.5rem}}.flags{{display:grid;grid-template-columns:repeat(3,1fr)}}.flags label,.attest label{{display:flex;gap:.4rem}}.flags input,.attest input{{width:auto}}button{{padding:.7rem}}.error{{color:#ffd4cc}}@media(max-width:700px){{.flags{{grid-template-columns:1fr}}}}</style>
<header><b>D114.3 · revisión técnica ciega</b><details><summary>Instrucciones obligatorias</summary><p>{policy}</p></details><label>Pseudónimo <input id="reviewer-pseudonym"></label><div class="attest"><label><input id="a-model" type="checkbox"> Confirmo que no vi outputs de modelos para estas 24 imágenes.</label><label><input id="a-label" type="checkbox"> Confirmo que no vi etiquetas humanas previas para estas 24 imágenes.</label><label><input id="a-geo" type="checkbox"> Confirmo que no consulté mapas, candidatos, rankings, GT ni contexto geográfico externo.</label><label><input id="a-parent" type="checkbox"> Confirmo que no consulté manifest, auditoría CPU ni ledger científico durante la revisión.</label></div><button id="submit-annotation">Presentar anotación</button> <span id="form-status" class="error"></span></header><main id="cards"></main>
<script id="fixture" type="application/json">{payload}</script><script>
const f=JSON.parse(document.getElementById('fixture').textContent), defects=['BLUR','MOTION_BLUR','UNDEREXPOSED','OVEREXPOSED','LOW_CONTRAST','OCCLUDED','OBSTRUCTED_LENS','SEVERE_ARTIFACTS','OTHER'],loaded=new Set(),cardsElement=document.getElementById('cards'),statusElement=document.getElementById('form-status'),reviewerElement=document.getElementById('reviewer-pseudonym'),submitButton=document.getElementById('submit-annotation');
cardsElement.innerHTML=f.view_ids.map(id=>`<article data-id="${{id}}"><h2>${{id}}</h2><img src="media/${{id}}.jpg" alt="Vista ciega ${{id}}"><label>Calidad técnica<select class="quality"><option value="">Pendiente</option><option value="acceptable">Aceptable</option><option value="limited">Limitada</option><option value="reject">Rechazada</option><option value="uncertain">Incierta</option></select></label><div class="flags">${{defects.map(x=>`<label><input type="checkbox" value="${{x}}">${{x}}</label>`).join('')}}</div><label>Severidad<select class="severity"><option value="">Pendiente</option><option>NONE</option><option>LIMITED</option><option>SEVERE</option><option>UNKNOWN</option></select></label><label>Observabilidad<select class="observability"><option value="">Pendiente</option><option>FULL</option><option>PARTIAL</option><option>NONE</option><option>UNKNOWN</option></select></label><label>Motivo técnico observable<textarea class="reason"></textarea></label><label><input class="reviewed" type="checkbox" style="width:auto"> Revisada</label></article>`).join('');
document.querySelectorAll('img').forEach(img=>{{img.onload=()=>loaded.add(img.closest('article').dataset.id);img.onerror=()=>{{statusElement.textContent='No se pudo cargar '+img.closest('article').dataset.id}}}});
function coherent(q,s,o,ds,reason,id){{if(s==='NONE'&&ds.length)throw Error(id+': NONE exige cero defectos');if(['LIMITED','SEVERE'].includes(s)&&!ds.length)throw Error(id+': severidad exige defecto');if(q==='acceptable'&&(!['NONE','LIMITED'].includes(s)||!['FULL','PARTIAL'].includes(o)))throw Error(id+': acceptable incompatible');if(q==='limited'&&(s!=='LIMITED'||!ds.length))throw Error(id+': limited exige LIMITED y defecto');if(q==='reject'&&(s!=='SEVERE'||!ds.length))throw Error(id+': reject exige SEVERE y defecto');if(q==='uncertain'&&s!=='UNKNOWN')throw Error(id+': uncertain exige UNKNOWN');if(o==='NONE'&&!['reject','uncertain'].includes(q))throw Error(id+': observabilidad NONE incompatible');if((ds.length||q!=='acceptable')&&!reason)throw Error(id+': falta motivo')}}
submitButton.addEventListener('click',()=>{{try{{const reviewer=reviewerElement.value.trim();if(!reviewer)throw Error('Falta pseudónimo');if(!['a-model','a-label','a-geo','a-parent'].every(id=>document.getElementById(id).checked))throw Error('Faltan declaraciones de ceguera');const records=[...document.querySelectorAll('article')].map(a=>{{const id=a.dataset.id,q=a.querySelector('.quality').value,s=a.querySelector('.severity').value,o=a.querySelector('.observability').value,ds=[...a.querySelectorAll('.flags input:checked')].map(x=>x.value),reason=a.querySelector('.reason').value.trim();if(!loaded.has(id))throw Error('Imagen no cargada '+id);if(!q||!s||!o||!a.querySelector('.reviewed').checked)throw Error('Vista pendiente '+id);coherent(q,s,o,ds,reason,id);return{{blind_view_id:id,technical_quality:q,defects:ds,severity:s,observability:o,reason_es:reason||null,image_rendered:true,review_status:'reviewed'}}}});const out={{schema_version:'1.0',contract_version:'d1143-mapillary-quality-human-annotation-v2',fixture_id:f.fixture_id,status:'submitted_pending_validation',reviewer_pseudonym:reviewer,reviewed_at_utc:new Date().toISOString(),blinding_attestation:{{new_image_model_outputs_seen:false,new_image_prior_human_labels_seen:false,external_geographic_context_seen:false,scientific_parent_artifacts_seen_during_review:false}},records}};const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+'\\n'],{{type:'application/json'}})),a=document.createElement('a');a.href=u;a.download='d1143-human-annotation-submitted.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);document.querySelectorAll('input,select,textarea,button').forEach(x=>x.disabled=true);statusElement.textContent='Presentada. Entregue el JSON para validación custodial.'}}catch(e){{statusElement.textContent=e.message}}}});
</script></html>'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--custodial-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("entrega D114.3 ya existe")
    blind_root = args.custodial_root / "blind-annotation"
    fixture_path = blind_root / "fixture.json"
    if sha(fixture_path) != EXPECTED_FIXTURE_SHA256:
        raise ValueError("fixture custodial D114.3 inesperado")
    fixture = json.loads(fixture_path.read_text())
    instructions = REVIEW_INSTRUCTIONS
    args.output_root.mkdir(parents=True)
    media = args.output_root / "media"
    media.mkdir()
    view_ids = []
    for row in fixture["views"]:
        view_id = row["blind_view_id"]
        source = blind_root / row["logical_path"]
        if source.is_symlink() or sha(source) != row["image_sha256"] or source.stat().st_size != row["size_bytes"]:
            raise ValueError(f"imagen custodial inválida {view_id}")
        shutil.copyfile(source, media / f"{view_id}.jpg")
        view_ids.append(view_id)
    (args.output_root / "annotate.html").write_text(render_html(view_ids, fixture["fixture_id"], instructions), encoding="utf-8")
    (args.output_root / "INSTRUCTIONS_ES.md").write_text("# Anotación técnica D114.3\n\n" + instructions + "\n", encoding="utf-8")
    paths = sorted(path for path in args.output_root.rglob("*") if path.is_file())
    (args.output_root / "CHECKSUMS.sha256").write_text("\n".join(f"{sha(path)}  {path.relative_to(args.output_root)}" for path in paths) + "\n")
    print(json.dumps({"status": "blind_delivery_ready", "views": len(view_ids), "output_root": str(args.output_root)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
