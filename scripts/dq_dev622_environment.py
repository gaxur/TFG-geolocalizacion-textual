#!/usr/bin/env python3
"""Contrato único del entorno F511/DQ-DEV.6.7 para DQ-DEV.6.22."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config/dq_dev66_triton_cache_policy.json"
POLICY_SHA256 = "c04bdfa9877f05cb529b34fd3579af9efbb360454322cbac28c415ea767a88c0"
IMAGE = "crosstext2loc-gb10:f511"
IMAGE_ID = "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72"
OFFLINE_ENVIRONMENT = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "PYTHONPATH": "/workspace/integrated:/opt/dq622-deps",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_contract(path: Path = POLICY) -> dict:
    if sha256(path) != POLICY_SHA256:
        raise ValueError("identidad del contrato DQ-DEV.6.7 divergente")
    policy = json.loads(path.read_text())
    if policy.get("contract_version") != "dq-dev66-triton-cache-policy-v1":
        raise ValueError("versión del contrato DQ-DEV.6.7 divergente")
    return policy


def effective_environment(path: Path = POLICY) -> dict[str, str]:
    return {**load_contract(path)["environment"], **OFFLINE_ENVIRONMENT}


def validate_effective_environment(observed: dict[str, str | None], path: Path = POLICY) -> dict[str, str]:
    expected = effective_environment(path)
    if {key: observed.get(key) for key in expected} != expected:
        raise ValueError("entorno efectivo F511/DQ-DEV.6.7 divergente")
    return expected


def tmpfs_arguments(path: Path = POLICY) -> list[str]:
    policy = load_contract(path)
    general = policy["general_tmp_mount"]
    triton = policy["triton_mount"]
    return [
        "--tmpfs", f"{general['path']}:{','.join(general['options'])},size={general['size_bytes']}",
        "--tmpfs", f"{triton['path']}:{','.join(triton['options'])},size={triton['size_bytes']}",
    ]


def environment_arguments(path: Path = POLICY) -> list[str]:
    result: list[str] = []
    for key, value in effective_environment(path).items():
        result.extend(("-e", f"{key}={value}"))
    return result
