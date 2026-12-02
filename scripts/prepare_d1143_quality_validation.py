#!/usr/bin/env python3
"""Congela la muestra D114.3 y un paquete ciego; no ejecuta modelos ni red."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def file_sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")


def cpu_metrics(path: Path) -> dict[str, object]:
    with Image.open(path) as image:
        image.load()
        gray = image.convert("L")
        stat = ImageStat.Stat(gray)
        hist = gray.histogram()
        pixels = gray.width * gray.height
        edge_variance = float(ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0])
        width, height = image.size
    dark = sum(hist[:16]) / pixels
    bright = sum(hist[240:]) / pixels
    stddev = float(stat.stddev[0])
    warnings = []
    if dark >= 0.8:
        warnings.append("extreme_dark_fraction")
    if bright >= 0.8:
        warnings.append("extreme_bright_fraction")
    if stddev < 12:
        warnings.append("very_low_global_contrast")
    if edge_variance < 20:
        warnings.append("very_low_edge_variance_possible_blur_or_uniformity")
    if min(width, height) < 480:
        warnings.append("small_reference_dimensions")
    return {
        "width_px": width,
        "height_px": height,
        "grayscale_mean": float(stat.mean[0]),
        "grayscale_stddev": stddev,
        "dark_fraction_0_15": dark,
        "bright_fraction_240_255": bright,
        "edge_variance": edge_variance,
        "automatic_warnings": warnings,
    }


def select_cache_rows(rows: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    selected: list[dict[str, object]] = []
    used: set[str] = set()

    def take(name: str, ordered: list[dict[str, object]], count: int = 4) -> None:
        available = [row for row in ordered if row["image_sha256"] not in used]
        if len(available) < count:
            raise ValueError(f"estrato {name} sin {count} imágenes únicas")
        for row in available[:count]:
            row["selection_stratum"] = name
            selected.append(row)
            used.add(str(row["image_sha256"]))

    take("LOW_EDGE_VARIANCE_TAIL", sorted(rows, key=lambda x: (x["cpu_metrics"]["edge_variance"], x["selection_key"])))
    take("HIGH_DARK_FRACTION_TAIL", sorted(rows, key=lambda x: (-x["cpu_metrics"]["dark_fraction_0_15"], x["selection_key"])))
    take("HIGH_BRIGHT_FRACTION_TAIL", sorted(rows, key=lambda x: (-x["cpu_metrics"]["bright_fraction_240_255"], x["selection_key"])))
    take("LOW_CONTRAST_TAIL", sorted(rows, key=lambda x: (x["cpu_metrics"]["grayscale_stddev"], x["selection_key"])))
    panoramic = [row for row in rows if row["cpu_metrics"]["width_px"] / row["cpu_metrics"]["height_px"] >= 1.9]
    take("PANORAMIC_2_TO_1", sorted(panoramic, key=lambda x: x["selection_key"]))
    take("HASH_CONTROL", sorted(rows, key=lambda x: x["selection_key"]))
    reserves = [row for row in sorted(rows, key=lambda x: x["selection_key"]) if row["image_sha256"] not in used]
    return selected, reserves


def annotation_html(fixture: dict[str, object]) -> str:
    payload = json.dumps(fixture, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>D114.3 anotación técnica ciega</title>
<style>body{{font:15px system-ui;max-width:1200px;margin:auto;padding:1rem;background:#eee9df}}header{{position:sticky;top:0;background:#173a32;color:white;padding:1rem;z-index:2}}article{{background:white;border:1px solid #bbb;padding:1rem;margin:1rem 0}}img{{width:100%;max-height:620px;object-fit:contain;background:#222}}label{{display:block;margin:.6rem 0}}select,textarea,input{{width:100%;padding:.5rem}}.flags{{display:grid;grid-template-columns:repeat(3,1fr)}}.flags label{{display:flex;gap:.3rem}}.flags input{{width:auto}}button{{padding:.7rem}}@media(max-width:700px){{.flags{{grid-template-columns:1fr}}}}</style>
<header><b>D114.3 · calidad técnica ciega</b><div>No consulte predicciones, etiquetas previas, mapas, candidatos ni contexto geográfico.</div><label>Pseudónimo <input id="who"></label><button id="export">Exportar anotación bloqueada</button> <span id="status"></span></header><main id="cards"></main>
<script id="fixture" type="application/json">{payload}</script><script>
const f=JSON.parse(document.getElementById('fixture').textContent), defects=['BLUR','MOTION_BLUR','UNDEREXPOSED','OVEREXPOSED','LOW_CONTRAST','OCCLUDED','OBSTRUCTED_LENS','SEVERE_ARTIFACTS','OTHER'];
cards.innerHTML=f.views.map(v=>`<article data-id="${{v.blind_view_id}}"><h2>${{v.blind_view_id}}</h2><img src="${{v.logical_path}}" alt="Vista ciega ${{v.blind_view_id}}"><label>Calidad técnica<select class="quality"><option value="">Pendiente</option><option>acceptable</option><option>limited</option><option>reject</option><option>uncertain</option></select></label><div class="flags">${{defects.map(x=>`<label><input type="checkbox" value="${{x}}">${{x}}</label>`).join('')}}</div><label>Severidad<select class="severity"><option value="">Pendiente</option><option>NONE</option><option>LIMITED</option><option>SEVERE</option><option>UNKNOWN</option></select></label><label>Observabilidad<select class="observability"><option value="">Pendiente</option><option>FULL</option><option>PARTIAL</option><option>NONE</option><option>UNKNOWN</option></select></label><label>Motivo técnico observable<textarea class="reason"></textarea></label><label><input class="reviewed" type="checkbox" style="width:auto"> Revisada</label></article>`).join('');
document.getElementById('export').onclick=()=>{{try{{const reviewer=who.value.trim();if(!reviewer)throw Error('Falta pseudónimo');const records=[...document.querySelectorAll('article')].map(a=>{{const technical_quality=a.querySelector('.quality').value,severity=a.querySelector('.severity').value,observability=a.querySelector('.observability').value,ds=[...a.querySelectorAll('.flags input:checked')].map(x=>x.value),reason=a.querySelector('.reason').value.trim();if(!technical_quality||!severity||!observability||!a.querySelector('.reviewed').checked)throw Error('Vista pendiente '+a.dataset.id);if((technical_quality!=='acceptable'||ds.length||severity!=='NONE')&&!reason)throw Error('Falta motivo '+a.dataset.id);return{{blind_view_id:a.dataset.id,technical_quality,defects:ds,severity,observability,reason_es:reason||null,review_status:'reviewed'}}}});const out={{schema_version:'1.0',contract_version:'d1143-mapillary-quality-human-annotation-v1',fixture_id:f.fixture_id,status:'locked',reviewer_pseudonym:reviewer,reviewed_at_utc:new Date().toISOString(),blinding:{{model_outputs_seen:false,prior_human_labels_seen:false,geographic_context_seen:false}},records}};const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+'\\n'],{{type:'application/json'}})),a=document.createElement('a');a.href=u;a.download='d1143-human-annotation.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);status.textContent='Exportada';}}catch(e){{status.textContent=e.message}}}};
</script></html>'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--d111-package-root", type=Path, required=True)
    parser.add_argument("--d111-phase1", type=Path, required=True)
    parser.add_argument("--d1142-fixture", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output D114.3 ya existe")

    package_path = args.d111_package_root / "package.json"
    package = json.loads(package_path.read_text())
    phase1 = json.loads(args.d111_phase1.read_text())
    old_fixture = json.loads(args.d1142_fixture.read_text())
    old_hashes = {row["image_sha256"] for row in old_fixture["views"]}
    labels = {(row["candidate_ref"], view["view_ref"]): view["technical_quality"] for row in phase1["records"] for view in row["views"]}
    d111_rows = []
    for candidate in package["candidates"]:
        for view in candidate["views"]:
            source = args.d111_package_root / "phase-2-geometry" / view["path"]
            if file_sha(source) != view["sha256"]:
                raise ValueError("bytes D111 incompatibles")
            d111_rows.append({
                "source_group": "D111_FROZEN_HUMAN_LABEL",
                "candidate_ref": candidate["candidate_ref"],
                "view_ref": view["view_ref"],
                "image_id": view["image_id"],
                "image_sha256": view["sha256"],
                "size_bytes": view["size_bytes"],
                "human_technical_quality": labels[(candidate["candidate_ref"], view["view_ref"])],
                "inference_status": "REUSE_D1142" if view["sha256"] in old_hashes else "PHYSICAL_INFERENCE_REQUIRED",
                "orientation_band": view["orientation_band"],
                "width_px": view["technical_screen"]["width_px"],
                "height_px": view["technical_screen"]["height_px"],
            })
    if len(d111_rows) != 50 or sum(row["inference_status"] == "REUSE_D1142" for row in d111_rows) != 12:
        raise ValueError("universo D111/D114.2 incompatible")

    metadata_paths = sorted((args.cache_root / "metadata").glob("*.json"))
    pin_ids = {path.stem for path in (args.cache_root / ".pins").glob("*.json")}
    d111_ids = {str(row["image_id"]) for row in d111_rows}
    cache_rows = []
    all_hashes = []
    for metadata_path in metadata_paths:
        metadata = json.loads(metadata_path.read_text())
        image_id = str(metadata["image_id"])
        image_path = args.cache_root / metadata["logical_path"]
        actual_sha = file_sha(image_path)
        if actual_sha != metadata["sha256"]:
            raise ValueError(f"hash cache inválido {image_id}")
        all_hashes.append(actual_sha)
        if image_id in pin_ids or image_id in d111_ids:
            continue
        metrics = cpu_metrics(image_path)
        cache_rows.append({
            "source_group": "CACHE_ONLY_PENDING_HUMAN_ANNOTATION",
            "image_id": image_id,
            "image_sha256": actual_sha,
            "size_bytes": image_path.stat().st_size,
            "source_path": str(image_path),
            "retention_deadline_utc": metadata.get("retention_deadline_utc"),
            "selection_key": hashlib.sha256(f"D114.3|cache-only-v1|{image_id}|{actual_sha}".encode()).hexdigest(),
            "cpu_metrics": metrics,
            "automatic_metrics_are_not_human_labels": True,
        })
    if len(metadata_paths) != 683 or len(set(all_hashes)) != 682 or len(cache_rows) != 53:
        raise ValueError("inventario cache distinto del auditado para D114.3")
    selected, reserves = select_cache_rows(cache_rows)

    args.output_root.mkdir(parents=True)
    annotation_root = args.output_root / "blind-annotation"
    media_root = annotation_root / "media"
    media_root.mkdir(parents=True)
    blind_views = []
    ledger = []
    for row in selected:
        blind_id = "Q" + hashlib.sha256(f"D114.3|blind-v1|{row['image_sha256']}".encode()).hexdigest()[:12].upper()
        destination = media_root / f"{blind_id}.jpg"
        shutil.copyfile(row["source_path"], destination)
        if file_sha(destination) != row["image_sha256"]:
            raise ValueError("copia ciega corrupta")
        blind_views.append({"blind_view_id": blind_id, "logical_path": f"media/{blind_id}.jpg", "image_sha256": row["image_sha256"], "size_bytes": row["size_bytes"]})
        ledger.append({**row, "blind_view_id": blind_id, "annotation_status": "pending_human_annotation"})
    blind_views.sort(key=lambda x: hashlib.sha256(f"D114.3|display-v1|{x['blind_view_id']}".encode()).hexdigest())
    fixture = {
        "schema_version": "1.0",
        "contract_version": "d1143-mapillary-quality-annotation-fixture-v1",
        "fixture_id": "",
        "status": "ready_for_blind_human_annotation",
        "views": blind_views,
        "privacy": {"provider_ids_present": False, "model_outputs_present": False, "human_labels_present": False, "geographic_context_present": False},
    }
    fixture["fixture_id"] = "d1143-annotation-fixture-sha256-" + digest({key: value for key, value in fixture.items() if key != "fixture_id"})
    write_json(annotation_root / "fixture.json", fixture)
    write_json(args.output_root / "private-ledger.json", {"schema_version": "1.0", "fixture_id": fixture["fixture_id"], "records": ledger})
    (annotation_root / "annotate.html").write_text(annotation_html(fixture), encoding="utf-8")
    (annotation_root / "INSTRUCTIONS_ES.md").write_text(
        "# Anotación técnica D114.3\n\nEvalúe solo defectos visibles y observabilidad. No evalúe relevancia, representatividad, ubicación ni utilidad geográfica. No consulte predicciones Qwen, etiquetas D111, mapas o metadatos. `limited` indica defecto perceptible pero vista todavía interpretable; `reject`, fallo técnico que impide usarla de forma segura; `uncertain`, imposibilidad de decidir. Describa el motivo observable sin inferir causas no visibles.\n",
        encoding="utf-8",
    )

    combined = d111_rows + [{key: row[key] for key in ("source_group", "image_id", "image_sha256", "size_bytes", "selection_stratum", "retention_deadline_utc")} | {"human_technical_quality": "PENDING", "inference_status": "PHYSICAL_INFERENCE_REQUIRED"} for row in selected]
    manifest = {
        "schema_version": "1.0",
        "contract_version": "d1143-mapillary-quality-validation-sample-v1",
        "sample_id": "",
        "status": "FROZEN_IMAGES_ANNOTATION_PENDING_GPU_NOT_AUTHORIZED",
        "inputs": {
            "d111_package_sha256": file_sha(package_path),
            "d111_phase1_sha256": file_sha(args.d111_phase1),
            "d1142_fixture_sha256": file_sha(args.d1142_fixture),
        },
        "inventory": {
            "cache_metadata": len(metadata_paths),
            "cache_unique_sha256": len(set(all_hashes)),
            "pinned_images": len(pin_ids),
            "cache_only_pool": len(cache_rows),
            "cache_only_selected": len(selected),
            "cache_only_reserves": len(reserves),
            "d111_total": len(d111_rows),
            "d1142_reusable": 12,
            "physical_inferences_required": 62,
            "total_evaluation_views": 74,
        },
        "selection": {
            "labels_used_to_select_cache_only": False,
            "model_outputs_used_to_select": False,
            "ground_truth_used_to_select": False,
            "cpu_metrics_are_labels": False,
            "stratum_counts": dict(sorted(Counter(row["selection_stratum"] for row in selected).items())),
            "no_post_output_substitution": True,
        },
        "human_reference_counts_d111": dict(sorted(Counter(row["human_technical_quality"] for row in d111_rows).items())),
        "views": combined,
        "reserve_sha256": [row["image_sha256"] for row in reserves],
    }
    manifest["sample_id"] = "d1143-sample-sha256-" + digest({key: value for key, value in manifest.items() if key != "sample_id"})
    write_json(args.output_root / "sample-manifest.json", manifest)
    write_json(args.output_root / "cache-only-cpu-audit.json", {
        "schema_version": "1.0",
        "contract_version": "d1143-cache-only-cpu-audit-v1",
        "automatic_metrics_are_not_human_quality_labels": True,
        "records": cache_rows,
    })
    checksums = []
    for path in sorted(args.output_root.rglob("*")):
        if path.is_file() and path.name != "CHECKSUMS.sha256":
            checksums.append(f"{file_sha(path)}  {path.relative_to(args.output_root)}")
    (args.output_root / "CHECKSUMS.sha256").write_text("\n".join(checksums) + "\n")
    print(json.dumps({"sample_id": manifest["sample_id"], "fixture_id": fixture["fixture_id"], **manifest["inventory"], "strata": manifest["selection"]["stratum_counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
