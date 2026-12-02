#!/usr/bin/env python3
"""Construye hojas CPU para auditoría humana D114.6 sin alterar imágenes/labels."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def image_index(*roots: Path) -> dict[str, Path]:
    result = {}
    for root in roots:
        fixture = json.loads((root / "fixture.json").read_text())
        for row in fixture["views"]:
            path = root / row["logical_path"]
            if sha(path) != row["image_sha256"]:
                raise ValueError(f"imagen corrupta {path}")
            result[row["image_sha256"]] = path
    return result


def sheet(rows: list[dict], paths: dict[str, Path], output: Path, title: str) -> None:
    width, image_height, label_height, columns = 500, 280, 100, 2
    rows_count = math.ceil(len(rows) / columns)
    canvas = Image.new("RGB", (columns * width, 55 + rows_count * (image_height + label_height)), "#eee9df")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=13)
    draw.text((15, 15), title, fill="#14251f", font=font)
    for index, row in enumerate(rows):
        x, y = (index % columns) * width, 55 + (index // columns) * (image_height + label_height)
        with Image.open(paths[row["image_sha256"]]) as source:
            image = ImageOps.contain(source.convert("RGB"), (width - 20, image_height - 20))
        px, py = x + (width - image.width) // 2, y + (image_height - image.height) // 2
        canvas.paste(image, (px, py))
        label = [
            f"{index + 1}. {row['image_sha256'][:16]}  {'PAN' if row['panoramic_2_to_1'] else 'CONV'}",
            f"Humana: {row['human_label']}  Modelo: {row['outcome']} / {row['model_severity']} / {row['model_observability']}",
            "Defectos: " + (", ".join(row["model_defects"]) or "ninguno"),
        ]
        for line_index, line in enumerate(label):
            draw.text((x + 10, y + image_height + 5 + line_index * 25), line, fill="#14251f", font=small)
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, format="PNG", optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--d1142-fixture-root", type=Path, required=True)
    parser.add_argument("--d1145-fixture-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output D114.6 ya existe")
    evaluation = json.loads(args.evaluation.read_text())
    paths = image_index(args.d1142_fixture_root, args.d1145_fixture_root)
    groups = {
        "false-fails": evaluation["false_fails"],
        "abstentions": evaluation["abstentions"],
        "human-negatives": [row for row in evaluation["records"] if row["human_label"] in {"limited", "reject"}],
        "severe-artifacts": [row for row in evaluation["records"] if "SEVERE_ARTIFACTS" in row["model_defects"]],
        "overexposed": [row for row in evaluation["records"] if "OVEREXPOSED" in row["model_defects"]],
    }
    args.output_root.mkdir(parents=True)
    manifest = {"schema_version": "1.0", "contract_version": "d1146-visual-audit-sheets-v1", "evaluation_sha256": sha(args.evaluation), "groups": {}}
    for name, rows in groups.items():
        output = args.output_root / f"{name}.png"
        sheet(rows, paths, output, f"D114.6 - {name} - auditoria visual, no nuevas etiquetas")
        manifest["groups"][name] = {"count": len(rows), "path": output.name, "sha256": sha(output), "image_sha256": [row["image_sha256"] for row in rows]}
    (args.output_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps({name: value["count"] for name, value in manifest["groups"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
