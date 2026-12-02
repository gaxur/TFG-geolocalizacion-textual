#!/usr/bin/env python3
"""Materializa la entrega ciega D114.7 desde los 26 SHA congelados."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import shutil
from pathlib import Path


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def image_index(*roots: Path) -> dict[str, Path]:
    result = {}
    for root in roots:
        fixture = json.loads((root / "fixture.json").read_text())
        for row in fixture["views"]:
            path = root / row["logical_path"]
            if sha(path) != row["image_sha256"] or path.stat().st_size != row["size_bytes"]:
                raise ValueError(f"imagen congelada corrupta: {row['view_ref']}")
            result[row["image_sha256"]] = path
    return result


INSTRUCTIONS = """# Revisión causal ciega D114.7

Evalúa únicamente lo visible en cada fotografía. No intentes identificar la ubicación ni consultar mapas, candidatos, rankings, etiquetas previas, predicciones o resultados del proyecto.

## Criterios

- **Deformación panorámica normal:** curvatura o estiramiento esperable de una proyección panorámica; no es por sí mismo un defecto.
- **Stitching:** discontinuidad, duplicación o corte incoherente de objetos en una unión de imágenes.
- **Compresión:** bloques, ringing o pérdida digital de detalle; solo es severa si impide interpretar elementos importantes.
- **Blur:** falta de nitidez o movimiento. `limited` si molesta pero permite interpretar; `severe` si bloquea la escena.
- **Sobreexposición local:** pérdida de detalle limitada a una zona brillante.
- **Sobreexposición global:** pérdida extendida de información por exceso de luz.
- **Oclusión:** parte de la escena tapada. Valora su impacto, no solo su presencia.
- **Interpretabilidad:** `full`, `partial`, `none` o `uncertain` según pueda entenderse la estructura principal.
- **Conclusión:** distingue proyección normal, defecto real no severo, defecto real severo, combinación o incertidumbre.

Amplía la fotografía con el botón o haciendo clic en ella. Usa zoom y desplazamiento para inspeccionar detalles. Escribe evidencia concreta para cada decisión. No marques nada por defecto.
"""


def html(fixture: dict[str, object]) -> str:
    payload = json.dumps(fixture, ensure_ascii=False).replace("</", "<\\/")
    options = {
        "normal": [("", "Pendiente"), ("present", "Presente"), ("absent", "Ausente"), ("not_applicable", "No aplicable"), ("uncertain", "Incierto")],
        "degree": [("", "Pendiente"), ("none", "Ninguno"), ("limited", "Limitado"), ("severe", "Severo"), ("uncertain", "Incierto")],
        "interpret": [("", "Pendiente"), ("full", "Completa"), ("partial", "Parcial"), ("none", "Nula"), ("uncertain", "Incierta")],
        "conclusion": [("", "Pendiente"), ("normal_projection_not_defect", "Proyección normal, no defecto"), ("real_defect_nonsevere", "Defecto real no severo"), ("real_defect_severe", "Defecto real severo"), ("mixed", "Combinación"), ("uncertain", "Incierta")],
    }
    js_options = json.dumps(options, ensure_ascii=False)
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>D114.7 revisión causal ciega</title>
<style>:root{{--ink:#17251f;--paper:#f1ede4;--green:#17483c;--line:#c5bcae}}*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:15px system-ui,sans-serif}}header{{position:sticky;top:0;z-index:5;background:var(--green);color:white;padding:14px 20px;box-shadow:0 2px 8px #0004}}header .row{{display:flex;gap:12px;align-items:center;flex-wrap:wrap}}header input{{max-width:260px}}main{{max-width:1260px;margin:auto;padding:16px}}article{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px;margin:18px 0;box-shadow:0 3px 14px #3a2f2115}}.image-wrap{{height:520px;overflow:auto;background:#18201d;display:grid;place-items:center;border-radius:6px}}.image-wrap img{{max-width:100%;max-height:100%;transform-origin:center;cursor:zoom-in}}.toolbar{{display:flex;gap:8px;margin:8px 0;align-items:center}}.toolbar input{{width:220px}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(240px,1fr));gap:10px 18px}}label{{display:block;font-weight:600}}select,textarea,input{{width:100%;padding:8px;border:1px solid #aaa;border-radius:4px;background:white}}textarea{{min-height:90px}}.reviewed{{display:flex;gap:8px;align-items:center;margin-top:10px}}.reviewed input,.attest input{{width:auto}}button{{padding:9px 14px;border:0;border-radius:4px;background:#d9b56d;color:#17251f;font-weight:700;cursor:pointer}}#form-status{{font-weight:700;color:#ffcfbf}}dialog{{width:min(96vw,1500px);height:94vh;background:#111;border:0;padding:42px 10px 10px}}dialog img{{display:block;margin:auto;transform-origin:top center}}dialog button{{position:fixed;top:10px;right:20px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}.image-wrap{{height:360px}}}}</style>
<header><div class="row"><strong>D114.7 · revisión causal ciega · 26 fotografías</strong><label>Pseudónimo <input id="reviewer"></label><button id="submit">Exportar JSON</button><span id="form-status"></span></div><details><summary>Instrucciones y definiciones</summary><p>No consultes información externa. Revisa solo los píxeles y distingue proyección normal de defectos reales.</p><pre style="white-space:pre-wrap">{INSTRUCTIONS.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')}</pre></details><div class="attest"><label><input id="blind-model" type="checkbox"> No he visto qué predicción corresponde a cada alias.</label> <label><input id="blind-label" type="checkbox"> No he visto qué etiqueta humana previa corresponde a cada alias.</label> <label><input id="blind-results" type="checkbox"> No he consultado la correspondencia alias–resultado científico.</label> <label><input id="blind-geo" type="checkbox"> No he consultado candidatos, rankings, coordenadas o GT por alias.</label></div></header>
<main id="cards"></main><dialog id="viewer"><button id="close-viewer">Cerrar</button><div class="toolbar"><input id="modal-zoom" type="range" min="100" max="400" value="150"><span id="modal-value">150 %</span></div><div style="overflow:auto;height:calc(100% - 42px)"><img id="modal-image"></div></dialog>
<script id="fixture" type="application/json">{payload}</script><script>
const fixture=JSON.parse(document.getElementById('fixture').textContent), options={js_options}, loaded=new Set(), cards=document.getElementById('cards'), statusEl=document.getElementById('form-status');
const optionHtml=key=>options[key].map(([v,t])=>`<option value="${{v}}">${{t}}</option>`).join('');
cards.innerHTML=fixture.review_ids.map((id,i)=>`<article data-id="${{id}}"><h2>Caso ${{String(i+1).padStart(2,'0')}} · ${{id}}</h2><div class="image-wrap"><img src="media/${{id}}.jpg" alt="Fotografía ciega ${{id}}"></div><div class="toolbar"><button type="button" class="open">Ampliar</button><label>Zoom <input class="zoom" type="range" min="100" max="300" value="100"></label><span class="zoom-value">100 %</span></div><div class="grid"><label>Deformación panorámica normal<select class="normal">${{optionHtml('normal')}}</select></label><label>Error de stitching<select class="stitching">${{optionHtml('degree')}}</select></label><label>Artefacto de compresión<select class="compression">${{optionHtml('degree')}}</select></label><label>Desenfoque<select class="blur">${{optionHtml('degree')}}</select></label><label>Sobreexposición local<select class="local-over">${{optionHtml('degree')}}</select></label><label>Sobreexposición global<select class="global-over">${{optionHtml('degree')}}</select></label><label>Oclusión<select class="occlusion">${{optionHtml('degree')}}</select></label><label>Interpretabilidad<select class="interpret">${{optionHtml('interpret')}}</select></label><label>Conclusión diagnóstica<select class="conclusion">${{optionHtml('conclusion')}}</select></label></div><label>Evidencia visual concreta<textarea class="evidence" placeholder="Describe qué zonas u objetos sustentan la decisión"></textarea></label><label class="reviewed"><input type="checkbox"> Confirmo que he revisado este caso</label></article>`).join('');
document.querySelectorAll('article').forEach(article=>{{const img=article.querySelector('img'),range=article.querySelector('.zoom'),value=article.querySelector('.zoom-value');img.onload=()=>loaded.add(article.dataset.id);img.onerror=()=>statusEl.textContent='No se pudo cargar '+article.dataset.id;range.oninput=()=>{{img.style.maxWidth='none';img.style.maxHeight='none';img.style.width=range.value+'%';value.textContent=range.value+' %'}};article.querySelector('.open').onclick=()=>{{modalImage.src=img.src;viewer.showModal();modalZoom.value=150;modalZoom.oninput()}}}});
const viewer=document.getElementById('viewer'),modalImage=document.getElementById('modal-image'),modalZoom=document.getElementById('modal-zoom'),modalValue=document.getElementById('modal-value');document.getElementById('close-viewer').onclick=()=>viewer.close();modalZoom.oninput=()=>{{modalImage.style.width=modalZoom.value+'%';modalValue.textContent=modalZoom.value+' %'}};
function buildSubmission(){{const reviewer=document.getElementById('reviewer').value.trim();if(!reviewer)throw Error('Falta pseudónimo');if(!['blind-model','blind-label','blind-results','blind-geo'].every(id=>document.getElementById(id).checked))throw Error('Faltan confirmaciones de ceguera');const records=[...document.querySelectorAll('article')].map(a=>{{const id=a.dataset.id,get=c=>a.querySelector(c).value,evidence=get('.evidence').trim();if(!loaded.has(id))throw Error('Imagen no cargada '+id);if(!a.querySelector('.reviewed input').checked)throw Error('Caso no confirmado '+id);const values=['.normal','.stitching','.compression','.blur','.local-over','.global-over','.occlusion','.interpret','.conclusion'].map(get);if(values.some(v=>!v))throw Error('Campos pendientes '+id);if(!evidence)throw Error('Falta evidencia '+id);return{{review_id:id,normal_panorama_distortion:values[0],stitching_error:values[1],compression_artifact:values[2],blur:values[3],local_overexposure:values[4],global_overexposure:values[5],occlusion:values[6],scene_interpretability:values[7],diagnostic_conclusion:values[8],evidence_es:evidence,image_rendered:true,review_status:'reviewed'}}}});if(records.length!==26||new Set(records.map(x=>x.review_id)).size!==26)throw Error('Cobertura o IDs inválidos');return{{schema_version:'1.0',contract_version:'d1147-visual-diagnostic-submission-v1',fixture_id:fixture.fixture_id,status:'submitted_pending_custodial_validation',reviewer_pseudonym:reviewer,reviewed_at_utc:new Date().toISOString(),blinding_attestation:{{per_image_model_outputs_seen:false,per_image_prior_human_labels_seen:false,per_image_scientific_results_seen:false,candidate_or_geographic_context_seen:false}},records}}}}
window.__d1147BuildSubmission=buildSubmission;document.getElementById('submit').onclick=()=>{{try{{const out=buildSubmission(),url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+'\\n'],{{type:'application/json'}})),a=document.createElement('a');a.href=url;a.download='d1147-visual-diagnostic-submitted.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);document.querySelectorAll('input,select,textarea,button').forEach(x=>x.disabled=true);statusEl.textContent='Exportado. Entrega el JSON para validación custodial.'}}catch(e){{statusEl.textContent=e.message}}}};
</script></html>'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--errors", type=Path, required=True)
    parser.add_argument("--d1142-fixture-root", type=Path, required=True)
    parser.add_argument("--d1145-fixture-root", type=Path, required=True)
    parser.add_argument("--seed-hex", required=True)
    parser.add_argument("--delivery-root", type=Path, required=True)
    parser.add_argument("--custodial-root", type=Path, required=True)
    args = parser.parse_args()
    if args.delivery_root.exists() or args.custodial_root.exists():
        raise ValueError("output D114.7 ya existe")
    seed = bytes.fromhex(args.seed_hex)
    if len(seed) != 32:
        raise ValueError("seed D114.7 debe tener 32 bytes")
    errors = json.loads(args.errors.read_text())
    groups = errors["groups"]
    image_sha = [row["image_sha256"] for name in ("false_fails", "abstentions", "human_negatives") for row in groups[name]]
    if len(image_sha) != 26 or len(set(image_sha)) != 26:
        raise ValueError("los grupos D114.6 no forman 26 SHA disjuntos")
    paths = image_index(args.d1142_fixture_root, args.d1145_fixture_root)
    aliases = {value: "R" + hmac.new(seed, ("alias|" + value).encode(), hashlib.sha256).hexdigest()[:12].upper() for value in image_sha}
    ordered = sorted(image_sha, key=lambda value: hmac.new(seed, ("order|" + value).encode(), hashlib.sha256).hexdigest())
    review_ids = [aliases[value] for value in ordered]
    fixture_core = {"contract_version": "d1147-blind-delivery-fixture-v1", "review_ids": review_ids}
    fixture = {"fixture_id": "d1147-blind-fixture-sha256-" + hashlib.sha256(canonical(fixture_core)).hexdigest(), **fixture_core}
    args.delivery_root.mkdir(parents=True)
    media = args.delivery_root / "media"
    media.mkdir()
    ledger_records = []
    for position, value in enumerate(ordered):
        source = paths.get(value)
        if source is None or sha(source) != value:
            raise ValueError(f"SHA sin bytes congelados: {value}")
        destination = media / f"{aliases[value]}.jpg"
        shutil.copyfile(source, destination)
        ledger_records.append({"review_id": aliases[value], "image_sha256": value, "size_bytes": destination.stat().st_size, "display_position": position})
    (args.delivery_root / "annotate.html").write_text(html(fixture), encoding="utf-8")
    (args.delivery_root / "INSTRUCTIONS_ES.md").write_text(INSTRUCTIONS, encoding="utf-8")
    checksums = [f"{sha(path)}  {path.relative_to(args.delivery_root)}" for path in sorted(args.delivery_root.rglob("*")) if path.is_file()]
    (args.delivery_root / "CHECKSUMS.sha256").write_text("\n".join(checksums) + "\n")
    args.custodial_root.mkdir(parents=True)
    ledger = {"schema_version": "1.0", "contract_version": "d1147-custodial-ledger-v1", "fixture_id": fixture["fixture_id"], "errors_sha256": sha(args.errors), "seed_commitment": hashlib.sha256(seed).hexdigest(), "records": ledger_records}
    (args.custodial_root / "ledger.json").write_text(json.dumps(ledger, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"fixture_id": fixture["fixture_id"], "views": 26, "delivery_root": str(args.delivery_root), "ledger_sha256": sha(args.custodial_root / "ledger.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
