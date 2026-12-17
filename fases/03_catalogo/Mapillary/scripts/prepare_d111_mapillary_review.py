#!/usr/bin/env python3
"""Construye paquete D111 cache-only y dos interfaces físicamente separadas."""

from __future__ import annotations

from importlib import import_module
import argparse
import hashlib
import html
import json
import shutil
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[4]


from research.dialogue_visual_generative_v1 import load_cache_manifest

mapillary_evidence_review_d111 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_review_d111")
canonical_bytes = mapillary_evidence_review_d111.canonical_bytes
digest = mapillary_evidence_review_d111.digest
file_sha256 = mapillary_evidence_review_d111.file_sha256
simulate = mapillary_evidence_review_d111.simulate
from src.tfg_phase0.camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dhash(path):
    with Image.open(path) as image:
        px = list(image.convert("L").resize((9, 8)).getdata())
    value = 0
    for row in range(8):
        for col in range(8):
            value = (value << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return f"{value:016x}"


def technical(path):
    with Image.open(path) as image:
        image.load(); gray = image.convert("L"); stat = ImageStat.Stat(gray); hist = gray.histogram(); pixels = gray.width * gray.height
        dark = sum(hist[:16]) / pixels; bright = sum(hist[240:]) / pixels; edge = float(ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0]); width, height = image.size
    warnings = []
    if dark >= .8: warnings.append("extreme_dark_fraction")
    if bright >= .8: warnings.append("extreme_bright_fraction")
    if float(stat.stddev[0]) < 12: warnings.append("very_low_global_contrast")
    if edge < 20: warnings.append("very_low_edge_variance_possible_blur_or_uniformity")
    if min(width, height) < 480: warnings.append("small_downloaded_dimensions")
    return {"width_px": width, "height_px": height, "grayscale_mean": float(stat.mean[0]), "grayscale_stddev": float(stat.stddev[0]), "dark_fraction_0_15": dark, "bright_fraction_240_255": bright, "edge_variance": edge, "automatic_warnings": warnings, "perceptual_hash": dhash(path)}


def hamming(left, right):
    return (int(left, 16) ^ int(right, 16)).bit_count()


def band(row):
    if row["fov_basis"] == "omnidirectional_camera_type": return "panoramic"
    value = row.get("circular_difference_degrees")
    if value is None: return "unknown"
    if value <= 45: return "toward_center_le45"
    if value <= 90: return "toward_center_le90"
    return "away_gt90"


def candidate_ref(candidate_id):
    return "K" + hashlib.sha256(("d111:candidate:" + candidate_id).encode()).hexdigest()[:10].upper()


def view_ref(candidate_id, image_id):
    return "V" + hashlib.sha256(("d111:view:" + candidate_id + ":" + image_id).encode()).hexdigest()[:10].upper()


def checksums(root):
    rows = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "CHECKSUMS.sha256": rows.append(f"{file_sha256(path)}  {path.relative_to(root).as_posix()}")
    (root / "CHECKSUMS.sha256").write_text("\n".join(rows) + "\n", encoding="utf-8")


CSS = """*{box-sizing:border-box}body{margin:0;background:#ecebe4;color:#17201c;font:15px system-ui}header{position:sticky;top:0;z-index:3;background:#173a32;color:white;padding:14px}main{max-width:1400px;margin:auto;padding:18px}.candidate{background:white;border:1px solid #c8d0ca;border-radius:12px;margin:18px 0;padding:16px}.views{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}.view{border:1px solid #d5dad6;border-radius:9px;padding:10px}.view img{width:100%;height:300px;object-fit:contain;background:#202522;cursor:zoom-in}.view img:focus{position:fixed;inset:2vh 2vw;width:96vw;height:96vh;z-index:10;background:#111;cursor:zoom-out}label{display:block;margin:.55rem 0}select,textarea,input,button{font:inherit;width:100%;padding:8px}textarea{min-height:70px}button{cursor:pointer}.meta{background:#f0f5f2;border-left:4px solid #3d6d59;padding:9px;white-space:pre-wrap}.warn{background:#fff0c7;padding:10px}.status{font-weight:700}@media(max-width:650px){.view img{height:240px}}"""
JS_COMMON = """const fixture=JSON.parse(document.getElementById('fixture').textContent);const save=(name,obj)=>{const u=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)+'\\n'],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};const stable=v=>{if(Array.isArray(v))return '['+v.map(stable).join(',')+']';if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+stable(v[k])).join(',')+'}';return JSON.stringify(v)};const sha=async s=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(x=>x.toString(16).padStart(2,'0')).join('');document.querySelectorAll('img').forEach(x=>{x.tabIndex=0;x.onclick=()=>x.blur();});"""


def phase1_html(fixture):
    data = json.dumps(fixture, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'"><title>D111 fase 1</title><style>{CSS}</style><header><b>D111 · Fase 1 ciega</b><div>Evalúa solo los píxeles. Sin geometría, proveedor, ranking o rol de la vista.</div></header><main><div class="warn">Completa las 18 filas y bloquea el JSON antes de abrir el paquete de fase 2.</div><label>Pseudónimo<input id="who"></label><button id="export">Bloquear y exportar fase 1</button><span id="status" class="status"></span><div id="cards"></div></main><script type="application/json" id="fixture">{data}</script><script>{JS_COMMON}
const q=(root,sel)=>root.querySelector(sel);const option=(values)=>'<option value="">pendiente</option>'+values.map(x=>`<option>${{x}}</option>`).join('');
const quality=['acceptable','limited','reject','uncertain'], relevance=['relevant_stable_environment','generic_but_usable','irrelevant','unverifiable'], representation=['representative','partially_representative','not_representative','unverifiable'], decision=['accept','reject','review'], comp=['adds_information','redundant','conflicts','unverifiable'];
function render(){{const root=document.getElementById('cards');for(const c of fixture.candidates){{const article=document.createElement('article');article.className='candidate';article.dataset.candidate=c.candidate_ref;const h=document.createElement('h2');h.textContent='Candidato '+c.candidate_ref;article.append(h);const grid=document.createElement('div');grid.className='views';for(const v of c.views){{const d=document.createElement('section');d.className='view';d.dataset.view=v.view_ref;const title=document.createElement('h3');title.textContent='Vista '+v.view_ref;const img=document.createElement('img');img.src=v.path;img.alt='Vista '+v.view_ref;d.append(title,img);d.insertAdjacentHTML('beforeend',`<label>Calidad técnica<select class="quality">${{option(quality)}}</select></label><label>Relevancia<select class="relevance">${{option(relevance)}}</select></label><label>Representatividad visual<select class="represent">${{option(representation)}}</select></label><label>Decisión<select class="decision">${{option(decision)}}</select></label><label>Motivos, separados por coma<input class="reasons" placeholder="blur, occluded, irrelevant..."></label><label>Notas<textarea class="notes"></textarea></label>`);grid.append(d)}}article.append(grid);const alternatives=c.views.slice(1);for(const v of alternatives){{const box=document.createElement('div');box.className='meta complement';box.dataset.view=v.view_ref;box.insertAdjacentHTML('beforeend',`<label>¿Qué aporta ${{v.view_ref}} respecto a la primera vista?<select>${{option(comp)}}</select></label><label>Notas de complementariedad<textarea></textarea></label>`);article.append(box)}}root.append(article)}}}}
async function build(){{const reviewer=document.getElementById('who').value.trim();if(!reviewer)throw Error('Falta pseudónimo');const records=[];for(const c of fixture.candidates){{const article=document.querySelector(`[data-candidate="${{c.candidate_ref}}"]`),views=[];for(const v of c.views){{const d=article.querySelector(`[data-view="${{v.view_ref}}"].view`),technical_quality=q(d,'.quality').value,relevance=q(d,'.relevance').value,representativeness=q(d,'.represent').value,dec=q(d,'.decision').value,reasons=q(d,'.reasons').value.split(',').map(x=>x.trim()).filter(Boolean);if(!technical_quality||!relevance||!representativeness||!dec)throw Error('Vista pendiente '+v.view_ref);if(['reject','review'].includes(dec)&&!reasons.length)throw Error('Falta motivo '+v.view_ref);views.push({{view_ref:v.view_ref,technical_quality,relevance,representativeness,decision:dec,reason_codes:reasons,notes_es:q(d,'.notes').value.trim()||null}})}}const complementarity=[];for(const v of c.views.slice(1)){{const d=article.querySelector(`[data-view="${{v.view_ref}}"].complement`),assessment=q(d,'select').value;if(!assessment)throw Error('Complementariedad pendiente '+v.view_ref);complementarity.push({{view_ref:v.view_ref,assessment,notes_es:q(d,'textarea').value.trim()||null}})}}records.push({{candidate_ref:c.candidate_ref,views,complementarity}})}}let out={{schema_version:'1.0',contract_version:'d111-mapillary-phase1-human-review-v1',fixture_id:fixture.fixture_id,status:'locked',reviewer_pseudonym:reviewer,locked_at_utc:new Date().toISOString(),records,phase1_commitment:null}};const copy={{...out}};delete copy.phase1_commitment;out.phase1_commitment='sha256:'+await sha(stable(copy));return out}}
document.getElementById('export').onclick=async()=>{{try{{const out=await build();save('d111-phase1-locked.json',out);document.getElementById('status').textContent='Fase 1 bloqueada y exportada.'}}catch(e){{document.getElementById('status').textContent=e.message}}}};render();document.documentElement.dataset.ready='true';</script></html>'''


def phase2_html(fixture):
    data = json.dumps(fixture, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'"><title>D111 fase 2</title><style>{CSS}</style><header><b>D111 · Fase 2 geométrica</b><div>Importa primero la fase 1 bloqueada. Las decisiones visuales se muestran en solo lectura.</div></header><main><label>Fase 1 bloqueada<input id="phase1" type="file" accept="application/json"></label><label>Pseudónimo<input id="who"></label><button id="export" disabled>Exportar fase 2</button><span id="status" class="status"></span><div id="cards"></div></main><script type="application/json" id="fixture">{data}</script><script>{JS_COMMON}
let phase1=null;const geo=['supported','limited','unsupported','unverifiable'], decisions=['accept','reject','review'];const option=values=>'<option value="">pendiente</option>'+values.map(x=>`<option>${{x}}</option>`).join('');
async function verify(doc){{if(doc.contract_version!=='d111-mapillary-phase1-human-review-v1'||doc.fixture_id!==fixture.phase1_fixture.fixture_id||doc.status!=='locked')throw Error('Fase 1 incompatible');const copy={{...doc}};delete copy.phase1_commitment;const commitment='sha256:'+await sha(stable(copy));if(commitment!==doc.phase1_commitment)throw Error('Compromiso fase 1 inválido');if(doc.records.length!==18)throw Error('Fase 1 incompleta');return doc}}
function render(){{const by=new Map(phase1.records.map(x=>[x.candidate_ref,x])),root=document.getElementById('cards');root.textContent='';for(const c of fixture.candidates){{const prior=by.get(c.candidate_ref),article=document.createElement('article');article.className='candidate';article.dataset.candidate=c.candidate_ref;const h=document.createElement('h2');h.textContent='Candidato '+c.candidate_ref;article.append(h);const grid=document.createElement('div');grid.className='views';for(const v of c.views){{const pv=prior.views.find(x=>x.view_ref===v.view_ref),d=document.createElement('section');d.className='view';d.dataset.view=v.view_ref;const title=document.createElement('h3');title.textContent='Vista '+v.view_ref;const img=document.createElement('img');img.src=v.path;img.alt='Vista '+v.view_ref;const meta=document.createElement('pre');meta.className='meta';meta.textContent=v.geometry_text;d.append(title,img,meta);d.insertAdjacentHTML('beforeend',`<div class="warn">Fase 1: ${{pv.decision}} · calidad ${{pv.technical_quality}} · relevancia ${{pv.relevance}} · representatividad ${{pv.representativeness}}</div><label>Compatibilidad geométrica<select class="geometry">${{option(geo)}}</select></label><label>Decisión final<select class="decision">${{option(decisions)}}</select></label><label><input class="changed" type="checkbox" style="width:auto"> Cambió tras ver geometría</label><label>Justificación del cambio<textarea class="change"></textarea></label><label>Notas<textarea class="notes"></textarea></label>`);grid.append(d)}}article.append(grid);article.insertAdjacentHTML('beforeend',`<label>Estado de cobertura<select class="coverage">${{option(['accepted_single_view','accepted_multiview','insufficient_visual_evidence'])}}</select></label><label>Notas del candidato<textarea class="candidate-notes"></textarea></label>`);root.append(article)}}}}
document.getElementById('phase1').onchange=async e=>{{try{{phase1=await verify(JSON.parse(await e.target.files[0].text()));document.getElementById('who').value=phase1.reviewer_pseudonym;render();document.getElementById('export').disabled=false;document.getElementById('status').textContent='Fase 1 verificada; geometría revelada.'}}catch(error){{document.getElementById('status').textContent=error.message}}}};
document.getElementById('export').onclick=()=>{{try{{if(!phase1)throw Error('Importa fase 1');const reviewer=document.getElementById('who').value.trim();if(!reviewer)throw Error('Falta pseudónimo');const records=[];for(const c of fixture.candidates){{const article=document.querySelector(`[data-candidate="${{c.candidate_ref}}"]`),views=[];for(const v of c.views){{const d=article.querySelector(`[data-view="${{v.view_ref}}"]`),geometry_compatibility=d.querySelector('.geometry').value,final_decision=d.querySelector('.decision').value,changed_after_geometry=d.querySelector('.changed').checked,change_justification_es=d.querySelector('.change').value.trim()||null;if(!geometry_compatibility||!final_decision)throw Error('Vista pendiente '+v.view_ref);if(changed_after_geometry&&!change_justification_es)throw Error('Cambio sin justificación '+v.view_ref);views.push({{view_ref:v.view_ref,geometry_compatibility,final_decision,changed_after_geometry,change_justification_es,notes_es:d.querySelector('.notes').value.trim()||null}})}}const coverage_status=article.querySelector('.coverage').value;if(!coverage_status)throw Error('Cobertura pendiente '+c.candidate_ref);records.push({{candidate_ref:c.candidate_ref,views,coverage_status,candidate_notes_es:article.querySelector('.candidate-notes').value.trim()||null}})}}save('d111-phase2-reviewed.json',{{schema_version:'1.0',contract_version:'d111-mapillary-phase2-human-review-v1',fixture_id:fixture.fixture_id,phase1_commitment:phase1.phase1_commitment,status:'reviewed',reviewer_pseudonym:reviewer,reviewed_at_utc:new Date().toISOString(),records}})}}catch(error){{document.getElementById('status').textContent=error.message}}}};document.documentElement.dataset.ready='true';</script></html>'''


def main():
    p = argparse.ArgumentParser(); p.add_argument("--d109-package", type=Path, required=True); p.add_argument("--d110-audit", type=Path, required=True); p.add_argument("--catalog", type=Path, required=True); p.add_argument("--inventory", type=Path, required=True); p.add_argument("--cache-root", type=Path, required=True); p.add_argument("--output-root", type=Path, required=True); a = p.parse_args()
    if a.output_root.exists(): raise ValueError("output-root D111 ya existe")
    d109, d110, catalog, inventory = map(load, (a.d109_package, a.d110_audit, a.catalog, a.inventory))
    if d109["outputs_present"] != 0 or d110["protocol"]["d109_artifacts_modified"]: raise ValueError("inputs históricos incompatibles")
    catalog_by = {x["candidate_id"]: x for x in catalog["candidates"]}; inventory_by = {str(x["image_id"]): x for x in inventory["images"]}; cached = load_cache_manifest(a.cache_root)
    original_by_candidate, slots_by_candidate = {}, {}
    for panel in d109["panels"]:
        candidates = {x["candidate_ref"]: x for x in panel["candidates"]}
        for image in panel["images"]:
            cid = candidates[image["candidate_ref"]]["candidate_id"]; original_by_candidate.setdefault(cid, image["image_id"]); slots_by_candidate.setdefault(cid, []).append(f"{panel['query_id']}:{image['candidate_ref']}")
            if original_by_candidate[cid] != image["image_id"]: raise ValueError("D109 usa originales distintos para el mismo candidato")
    candidate_ids = sorted(original_by_candidate); originals = set(original_by_candidate.values()); technical_by = {iid: technical(Path(row["cache_path"])) for iid, row in cached.items()}
    associations = []
    for cid in candidate_ids:
        for iid, source in inventory_by.items():
            if iid not in cached: continue
            spatial = classify_camera_candidate(source, catalog_by[cid], cell_size_m=50.0, round_radius_m=100.0)
            if spatial["within_round"]: associations.append({"global_record_id": iid, "image_id": iid, "candidate_id": cid, "sequence_id": source.get("sequence_id"), **spatial})
    associations = annotate_ambiguity(associations)
    by_candidate = {cid: [x for x in associations if x["candidate_id"] == cid] for cid in candidate_ids}
    no_interior = {row["candidate_id"] for row in d110["candidate_summary"] if row["cached_strict_interior"] == 0}
    used_alternatives = set(); selected = {}
    order = sorted(candidate_ids, key=lambda cid: (cid not in no_interior, cid))
    for cid in order:
        original = original_by_candidate[cid]; original_hash = technical_by[original]["perceptual_hash"]
        rows = []
        for row in by_candidate[cid]:
            iid = row["image_id"]
            if iid in originals or iid in used_alternatives: continue
            strict = row["inside_interior"]
            unique_exterior = row["position_relation"] == "outside" and row["classification"] == "camera_outside_view_compatible" and row["ambiguity_status"] == "spatially_unique"
            if not (strict or unique_exterior): continue
            tech = technical_by[iid]
            if hamming(original_hash, tech["perceptual_hash"]) <= 6: continue
            source = inventory_by[iid]; rows.append({**row, "strict_interior": strict, "orientation_band": band(row), "quality_score": source.get("quality_score"), "source_pixels": (source.get("width_px") or 0) * (source.get("height_px") or 0), "technical": tech})
        rows.sort(key=lambda x: (bool(x["technical"]["automatic_warnings"]), not x["strict_interior"], x["surface_distance_m"], x["center_distance_m"], -(x["source_pixels"]), -(x["quality_score"] if x["quality_score"] is not None else -1), x["image_id"]))
        chosen = []
        if rows:
            chosen.append(rows[0]); used_alternatives.add(rows[0]["image_id"])
        if chosen:
            for require_new_sequence in (True, False):
                for row in rows[1:]:
                    if require_new_sequence and (row.get("sequence_id") is None or row.get("sequence_id") == chosen[0].get("sequence_id")): continue
                    if row["orientation_band"] == chosen[0]["orientation_band"] and not require_new_sequence: continue
                    if hamming(row["technical"]["perceptual_hash"], chosen[0]["technical"]["perceptual_hash"]) <= 6: continue
                    chosen.append(row); used_alternatives.add(row["image_id"]); break
                if len(chosen) == 2: break
        selected[cid] = chosen
    phase1_dir = a.output_root / "phase-1-blind"; phase2_dir = a.output_root / "phase-2-geometry"; (phase1_dir / "media").mkdir(parents=True); (phase2_dir / "media").mkdir(parents=True)
    candidates_private = []
    for cid in candidate_ids:
        cref = candidate_ref(cid); rows = []
        original_assoc = next(x for x in by_candidate[cid] if x["image_id"] == original_by_candidate[cid]); all_views = [(original_assoc, "d109_original")] + [(x, "alternative") for x in selected[cid]]
        private_views = []
        for assoc, role in all_views:
            iid = assoc["image_id"]; vref = view_ref(cid, iid); source_path = Path(cached[iid]["cache_path"]); suffix = source_path.suffix.lower(); name = vref + suffix
            for folder in (phase1_dir, phase2_dir): shutil.copyfile(source_path, folder / "media" / name)
            source = inventory_by[iid]; private_views.append({"view_ref": vref, "role": role, "path": f"media/{name}", "image_id": iid, "sha256": file_sha256(source_path), "size_bytes": source_path.stat().st_size, "strict_interior": bool(assoc["inside_interior"]), "mechanical_eligible": role == "alternative", "classification": assoc["classification"], "ambiguity_status": assoc["ambiguity_status"], "surface_distance_m": round(assoc["surface_distance_m"], 6), "center_distance_m": round(assoc["center_distance_m"], 6), "orientation_band": band(assoc), "circular_difference_degrees": assoc.get("circular_difference_degrees"), "fov_basis": assoc["fov_basis"], "sequence_id": source.get("sequence_id"), "quality_score": source.get("quality_score"), "technical_screen": technical_by[iid]})
        private_views.sort(key=lambda x: hashlib.sha256((cref + x["view_ref"]).encode()).hexdigest())
        candidates_private.append({"candidate_ref": cref, "candidate_id": cid, "d109_slot_ids": slots_by_candidate[cid], "no_cached_strict_interior_stratum": cid in no_interior, "views": private_views})
    phase1_fixture = {"schema_version": "1.0", "contract_version": "d111-phase1-blind-fixture-v1", "fixture_id": "", "privacy": {"pixels_only": True, "sensitive_metadata_absent": True, "external_context_absent": True}, "candidates": [{"candidate_ref": c["candidate_ref"], "views": [{"view_ref": v["view_ref"], "path": v["path"], "sha256": v["sha256"]} for v in c["views"]]} for c in candidates_private]}; phase1_fixture["fixture_id"] = "d111-phase1-sha256-" + digest({k:v for k,v in phase1_fixture.items() if k != "fixture_id"})
    phase2_fixture = {"schema_version": "1.0", "contract_version": "d111-phase2-geometry-fixture-v1", "fixture_id": "", "phase1_fixture": phase1_fixture, "candidates": [{"candidate_ref": c["candidate_ref"], "no_cached_strict_interior_stratum": c["no_cached_strict_interior_stratum"], "views": [{**v, "geometry_text": f"Rol histórico: {v['role']}\nClase: {v['classification']}\nAmbigüedad fija 18 celdas: {v['ambiguity_status']}\nInterior estricto: {v['strict_interior']}\nDistancia superficie/centro: {v['surface_distance_m']} / {v['center_distance_m']} m\nOrientación: {v['orientation_band']} ({v['fov_basis']})\nWarnings CPU: {', '.join(v['technical_screen']['automatic_warnings']) or 'ninguno'}"} for v in c["views"]]} for c in candidates_private]}; phase2_fixture["fixture_id"] = "d111-phase2-sha256-" + digest({k:v for k,v in phase2_fixture.items() if k != "fixture_id"})
    (phase1_dir / "fixture.json").write_bytes(canonical_bytes(phase1_fixture)+b"\n"); (phase1_dir / "review.html").write_text(phase1_html(phase1_fixture), encoding="utf-8"); (phase2_dir / "fixture.json").write_bytes(canonical_bytes(phase2_fixture)+b"\n"); (phase2_dir / "review.html").write_text(phase2_html(phase2_fixture), encoding="utf-8"); checksums(phase1_dir); checksums(phase2_dir)
    package = {"schema_version": "1.0", "contract_version": "d111-mapillary-evidence-package-v1", "package_id": "", "status": "pending_human_review", "protocol": {"cpu_only": True, "ground_truth_used": False, "vlm_used": False, "network_used": False, "downloads": 0, "h38_h61_used": False, "fixed_ambiguity_scope": "18_unique_d109_candidates", "d109_modified": False, "manual_approval_required": True}, "inputs": {"d109_sha256": file_sha256(a.d109_package), "d110_sha256": file_sha256(a.d110_audit), "catalog_sha256": file_sha256(a.catalog), "inventory_sha256": file_sha256(a.inventory)}, "candidate_scope_sha256": digest(candidate_ids), "candidates": candidates_private, "summary": {"candidates": len(candidates_private), "views": sum(len(c["views"]) for c in candidates_private), "originals": 18, "alternatives": sum(len(selected[c]) for c in candidate_ids), "no_interior_candidates": len(no_interior), "candidates_with_two_alternatives": sum(len(selected[c]) == 2 for c in candidate_ids), "candidates_without_alternatives": sum(not selected[c] for c in candidate_ids), "unique_images": len({v["image_id"] for c in candidates_private for v in c["views"]}), "copied_bytes_per_phase": sum(v["size_bytes"] for c in candidates_private for v in c["views"]), "human_reviews": 0}, "phase1": {"fixture_id": phase1_fixture["fixture_id"], "checksums_sha256": file_sha256(phase1_dir / "CHECKSUMS.sha256")}, "phase2": {"fixture_id": phase2_fixture["fixture_id"], "checksums_sha256": file_sha256(phase2_dir / "CHECKSUMS.sha256")}}; package["package_id"] = "d111-package-sha256-" + digest({k:v for k,v in package.items() if k != "package_id"})
    provisional = simulate(package); (a.output_root / "package.json").write_bytes(canonical_bytes(package)+b"\n"); (a.output_root / "simulation-provisional.json").write_bytes(canonical_bytes(provisional)+b"\n"); checksums(a.output_root)
    print(json.dumps({"package_id": package["package_id"], **package["summary"], "simulation_status": provisional["status"]}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
