#!/usr/bin/env python3
"""Proyecta thumb_2048 H37 y prepara revisión/piloto Direct V3 sin GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw


from research.dialoguevpr_visual_direct_v3 import build_request, review_schema  # noqa: E402
from importlib import import_module

equirectangular_projection_v1 = import_module("fases.03_catalogo.Mapillary.research.equirectangular_projection_v1")
ALGORITHM_ID = equirectangular_projection_v1.ALGORITHM_ID
project_rectilinear = equirectangular_projection_v1.project_rectilinear
provenance = equirectangular_projection_v1.provenance
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic  # noqa: E402

IDS = {
    "A": ("164032475645528", "16b692275856f6c87da3a6224d81448796f5b4a08d75a2b2971c6d2053126d9e"),
    "B": ("1103156960095151", "af6d601b09b045d03bb30a2d736b753c32bc90077f096283a458eabdf15a49db"),
}
YAWS = (0, 90, 180, 270)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def build_atlas(paths: list[Path], output: Path) -> None:
    atlas = Image.new("RGB", (4096, 4096), "black")
    draw = ImageDraw.Draw(atlas)
    for index, (yaw, path) in enumerate(zip(YAWS, paths, strict=True)):
        with Image.open(path) as source:
            if source.size != (2048, 2048):
                raise ValueError("perspectiva 2048 incompatible")
            tile = source.convert("RGB")
        x = (index % 2) * 2048
        y = (index // 2) * 2048
        atlas.paste(tile, (x, y))
        draw.rectangle((x + 24, y + 24, x + 288, y + 104), fill="black")
        draw.text((x + 48, y + 48), f"YAW {yaw:03d}", fill="white")
    atlas.save(output, format="JPEG", quality=95, subsampling=0, optimize=False, progressive=False)


def html_document(package: dict) -> str:
    embedded = json.dumps(package, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DQ-DEV.6.72 - revisión ciega 1024/2048</title>
<style>
body{{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:20px}}h1,h2{{margin:.2em 0}}p{{max-width:80ch;color:#ccc}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.card{{background:#1d1d1d;border:1px solid #444;padding:12px}}img{{width:100%;height:auto;background:#000;cursor:zoom-in}}select,textarea,input{{font:inherit}}textarea{{width:100%;min-height:70px}}fieldset{{margin:16px 0;border:1px solid #555}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body><h1>Comparación ciega 1024 / 2048</h1>
<p>Evalúa nitidez arquitectónica, fachadas, geometría de calles, distorsión, artefactos y contexto. Una mejora de píxeles no acredita una diferencia discriminativa. Haz clic para abrir cada imagen.</p>
<div id="app"></div><fieldset><legend>Revisión global</legend>
<label>¿La versión 2048 mejora detalle útil? <select id="detail"><option value="">Pendiente</option><option>Sí</option><option>No</option><option>Incierto</option></select></label><br>
<label>¿Introduce artefactos relevantes? <select id="artifacts"><option value="">Pendiente</option><option>Sí</option><option>No</option><option>Incierto</option></select></label><br>
<label>¿Recomiendas atlas 2048 para el piloto? <select id="recommend"><option value="">Pendiente</option><option>Sí</option><option>No</option><option>Incierto</option></select></label>
<p><label>Notas <textarea id="notes"></textarea></label></p><button id="export">Exportar JSON</button></fieldset>
<script>const data={embedded};const app=document.getElementById('app');for(const group of data.groups){{const h=document.createElement('h2');h.textContent='GRUPO '+group.group;app.append(h);for(const pair of group.pairs){{const row=document.createElement('div');row.className='grid';for(const item of [pair.low,pair.high]){{const card=document.createElement('div');card.className='card';card.innerHTML='<strong>'+item.label+'</strong><br><small>'+pair.kind+'</small>';const img=document.createElement('img');img.src=item.logical_path;img.alt=item.label;img.onclick=()=>window.open(img.src,'_blank');card.append(img);row.append(card)}}app.append(row)}}}}document.getElementById('export').onclick=()=>{{const out={{schema_version:'1.0',contract_version:'dq-dev672-human-quality-review-v1',package_sha256:data.package_sha256,detail_improved:detail.value,artifacts_relevant:artifacts.value,recommend_highres_atlas:recommend.value,notes_es:notes.value,automatic_promotion:false}};const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{{type:'application/json'}}));a.download='dq-dev672-human-quality-review.json';a.click()}};</script></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--highres-cache", type=Path, required=True)
    parser.add_argument("--lowres-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.72 preexistente")
    cache_manifest = json.loads((args.highres_cache / "manifest.json").read_text(encoding="utf-8"))
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    if cache_manifest.get("status") != "MAPILLARY_2048_ACQUIRED" or authorization.get("approved") is not True:
        raise SystemExit("adquisición/autorización 2048 incompatible")
    if cache_manifest.get("authorization_sha256") != sha256(args.authorization):
        raise SystemExit("lineage de autorización incompatible")
    low_package = json.loads((args.lowres_root / "blind/package.json").read_text(encoding="utf-8"))
    if low_package.get("contract_version") != "dq-dev671-blind-visual-input-package-v1":
        raise SystemExit("baseline 1024 incompatible")

    media = args.output_root / "blind/media"
    media.mkdir(parents=True)
    records = []
    groups = []
    for group, (image_id, expected_sha) in IDS.items():
        source = args.highres_cache / "images" / f"{image_id}.jpg"
        if sha256(source) != expected_sha:
            raise SystemExit("hash 2048 incompatible")
        with Image.open(source) as panorama:
            panorama.load()
            if panorama.size != (2048, 1024):
                raise SystemExit("resolución panorama 2048 incompatible")
            pano_target = media / f"GROUP-{group}-PANO-2048.jpg"
            shutil.copyfile(source, pano_target)
            perspectives = []
            for yaw in YAWS:
                target = media / f"GROUP-{group}-YAW-{yaw:03d}-2048.jpg"
                output = project_rectilinear(
                    panorama,
                    yaw_deg=yaw,
                    pitch_deg=0,
                    roll_deg=0,
                    horizontal_fov_deg=90,
                    output_width=2048,
                    output_height=2048,
                )
                output.save(target, format="JPEG", quality=95, subsampling=0, optimize=False, progressive=False)
                perspectives.append(target)
                records.append({
                    "candidate_group": group,
                    "image_alias": f"{group}-YAW-{yaw:03d}-2048",
                    "role": "rectilinear_perspective",
                    "logical_path": f"media/{target.name}",
                    "sha256": sha256(target),
                    "resolution": [2048, 2048],
                    "source_panorama_sha256": expected_sha,
                    "parameters": provenance(yaw_deg=yaw, pitch_deg=0, roll_deg=0, horizontal_fov_deg=90, output_width=2048, output_height=2048),
                })
        atlas = media / f"GROUP-{group}-ATLAS-4-2048.jpg"
        build_atlas(perspectives, atlas)
        records.append({
            "candidate_group": group,
            "image_alias": f"{group}-ATLAS-4-2048",
            "role": "rectilinear_atlas_4",
            "logical_path": f"media/{atlas.name}",
            "sha256": sha256(atlas),
            "resolution": [4096, 4096],
            "source_panorama_sha256": expected_sha,
            "constituent_yaws_deg": list(YAWS),
        })
        records.append({
            "candidate_group": group,
            "image_alias": f"{group}-PANO-2048",
            "role": "panorama",
            "logical_path": f"media/{pano_target.name}",
            "sha256": sha256(pano_target),
            "resolution": [2048, 1024],
            "source_panorama_sha256": expected_sha,
        })

        pairs = []
        low_records = [row for row in low_package["records"] if row["candidate_group"] == group]
        for yaw in YAWS:
            low = next(row for row in low_records if row["role"] == "rectilinear_perspective" and row["yaw_deg"] == yaw)
            high = next(row for row in records if row["candidate_group"] == group and row["image_alias"] == f"{group}-YAW-{yaw:03d}-2048")
            low_source = args.lowres_root / "blind" / low["logical_path"]
            low_target = media / f"GROUP-{group}-YAW-{yaw:03d}-1024.jpg"
            shutil.copyfile(low_source, low_target)
            pairs.append({"kind": f"Perspectiva yaw {yaw}", "low": {"label": "Fuente 1024", "logical_path": f"media/{low_target.name}"}, "high": {"label": "Fuente 2048", "logical_path": high["logical_path"]}})
        low_atlas = next(row for row in low_records if row["role"] == "rectilinear_atlas_4")
        low_atlas_target = media / f"GROUP-{group}-ATLAS-4-1024.jpg"
        shutil.copyfile(args.lowres_root / "blind" / low_atlas["logical_path"], low_atlas_target)
        high_atlas = next(row for row in records if row["candidate_group"] == group and row["role"] == "rectilinear_atlas_4")
        pairs.append({"kind": "Atlas 2x2", "low": {"label": "Fuente 1024", "logical_path": f"media/{low_atlas_target.name}"}, "high": {"label": "Fuente 2048", "logical_path": high_atlas["logical_path"]}})
        groups.append({"group": group, "pairs": pairs})

    selected_atlases = [row for row in records if row["role"] == "rectilinear_atlas_4"]
    request_groups = {
        group: [{"image_alias": next(row for row in selected_atlases if row["candidate_group"] == group)["image_alias"], "role": "rectilinear_atlas_4", "yaw_deg": None}]
        for group in ("A", "B")
    }
    request = build_request(image_groups=request_groups, configuration="ATLAS_4_HIGHRES")
    request["images"] = selected_atlases
    request["input_resolution_class"] = "official-thumb-2048-derived-atlas-4096"
    request["validation_context"] = {
        "description_original_in_prompt": False,
        "history_in_prompt": False,
        "novelty_checked_after_generation_in_host": True,
    }
    write(args.output_root / "request-direct-v3-atlas.json", request)
    pilot = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-direct-v3-pilot-v1",
        "status": "PENDING_INDEPENDENT_GPU_AUTHORIZATION",
        "query_id": "H37",
        "policy_id": "dialoguevpr_visual_direct_v3",
        "request_sha256": sha256(args.output_root / "request-direct-v3-atlas.json"),
        "selected_representation": "ATLAS_4_HIGHRES",
        "selection_reason": "official_thumb_2048_acquired_and_integrity_verified; symmetric_full_360_rectilinear_coverage; no_GT_or_manual_yaw_selection",
        "budget": {"model_loads": 1, "inferences": 1, "input_atlases": 2, "max_new_tokens": 512, "automatic_retries": 0, "fallbacks": 0, "batching": False},
        "model": {"model_id": "Qwen/Qwen3-VL-8B-Instruct", "revision": "0c351dd01ed8", "dtype": "bfloat16", "attention": "sdpa"},
        "gpu_authorized": False,
        "human_answer_authorized": False,
        "ct2l_e1_authorized": False,
        "scientific_improvement_claimed": False,
    }
    write(args.output_root / "pilot.json", pilot)
    review = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-human-quality-review-template-v1",
        "reviewer": None,
        "reviewed_at_utc": None,
        "detail_improved": None,
        "facade_legibility_improved": None,
        "street_geometry_improved": None,
        "distortion_reduced": None,
        "artifacts_relevant": None,
        "context_preserved": None,
        "recommend_highres_atlas": None,
        "notes_es": None,
        "automatic_promotion": False,
        "generation_output_review_schema": review_schema(),
    }
    write(args.output_root / "blind/review.template.json", review)
    package = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-blind-highres-comparison-v1",
        "status": "PENDING_HUMAN_QUALITY_REVIEW",
        "groups": groups,
        "records": records,
        "package_sha256": "BOUND_AFTER_WRITE",
        "ground_truth_used": False,
        "rankings_used": False,
        "automatic_quality_preference": False,
    }
    write(args.output_root / "blind/package.json", package)
    html = html_document({**package, "package_sha256": sha256(args.output_root / "blind/package.json")})
    (args.output_root / "blind/quality-review.html").write_text(html, encoding="utf-8")
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-highres-visual-input-v1",
        "status": "HIGHRES_VISUAL_INPUT_READY_GPU_NOT_AUTHORIZED",
        "authorization_sha256": sha256(args.authorization),
        "highres_cache_manifest_sha256": sha256(args.highres_cache / "manifest.json"),
        "lowres_package_sha256": sha256(args.lowres_root / "blind/package.json"),
        "blind_package_sha256": sha256(args.output_root / "blind/package.json"),
        "review_template_sha256": sha256(args.output_root / "blind/review.template.json"),
        "review_html_sha256": sha256(args.output_root / "blind/quality-review.html"),
        "request_sha256": sha256(args.output_root / "request-direct-v3-atlas.json"),
        "pilot_sha256": sha256(args.output_root / "pilot.json"),
        "algorithm_id": ALGORITHM_ID,
        "derived_perspectives": 8,
        "derived_atlases": 2,
        "original_1024_modified": False,
        "original_2048_modified": False,
        "gpu_used": False,
        "models_used": False,
    }
    write(args.output_root / "manifest.json", manifest)
    print(json.dumps({"status": manifest["status"], "sha256": sha256(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
