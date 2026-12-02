#!/usr/bin/env python3
"""Prepara o valida artefactos DialogueVPR visuales; nunca ejecuta modelos."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jsonschema import Draft202012Validator

from research.dialogue_visual_generative_v1 import (
    build_cached_visual_context,
    build_worker_request,
    fail_closed_stop,
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--ranking", type=Path)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--cache-root", type=Path)
    parser.add_argument("--description-original")
    parser.add_argument("--description-effective")
    parser.add_argument("--session-id", default="offline-preparation")
    parser.add_argument("--iteration", type=int, default=0)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    root = ROOT
    profile = _load(args.profile)
    schema = _load(root / "schemas/dialogue_visual_generative_profile_v1.schema.json")
    Draft202012Validator(schema).validate(profile)
    if not profile.get("approved") or not profile.get("gpu_inference_permitted"):
        if not args.validate_only:
            raise SystemExit("perfil visual no aprobado; solo se permite --validate-only")
        print(json.dumps(fail_closed_stop("POLICY_BLOCKED"), ensure_ascii=False, sort_keys=True))
        return 0

    if args.validate_only:
        print(json.dumps(fail_closed_stop("POLICY_BLOCKED"), ensure_ascii=False, sort_keys=True))
        return 0
    required = (
        args.ranking,
        args.catalog,
        args.inventory,
        args.cache_root,
        args.description_original,
        args.description_effective,
        args.output,
    )
    if any(value is None for value in required):
        raise SystemExit("faltan entradas para preparar el contexto")
    history = _load(args.history) if args.history else []
    context = build_cached_visual_context(
        session_id=args.session_id,
        iteration=args.iteration,
        description_original=args.description_original,
        description_effective=args.description_effective,
        history=history,
        ranking=_load(args.ranking),
        catalog=_load(args.catalog),
        inventory=_load(args.inventory),
        cache_root=args.cache_root,
    )
    request = build_worker_request(context)
    document = {"context": context, "worker_request": request}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
