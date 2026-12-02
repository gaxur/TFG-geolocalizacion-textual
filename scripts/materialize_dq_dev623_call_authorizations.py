#!/usr/bin/env python3
"""Deriva seis autorizaciones one-shot inmutables de DQ-DEV.6.23."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--authorization-root", type=Path, required=True)
    args = parser.parse_args()
    campaign_auth_path = args.authorization_root / "authorization.approved.json"
    authorization = json.loads(campaign_auth_path.read_text())
    manifest = json.loads((args.campaign_root / "manifest.json").read_text())
    if authorization.get("contract_version") not in {"dq-dev623-v7-campaign-authorization-v1", "dq-dev623-v7-campaign-continuation-authorization-v2"} or authorization.get("approved") is not True or authorization.get("gpu_authorized") is not True or authorization.get("manifest_sha256") != sha(args.campaign_root / "manifest.json"):
        raise SystemExit("autorización agregada incompatible")
    records = {row["query_id"]: row for row in authorization["records"]}
    count = 0
    for row in manifest["records"]:
        if row["query_id"] not in records:
            continue
        approved = records[row["query_id"]]
        call = {
            **authorization,
            "contract_version": "dq-dev623-v7-call-authorization-v1",
            "campaign_authorization_sha256": sha(campaign_auth_path),
            "query_id": row["query_id"],
            "call_id": approved["call_id"],
            "profile_sha256": row["profile_sha256"],
            "request_sha256": row["request_sha256"],
            "output_root": str(Path(row["output_root"]) / "worker"),
            "maximum_calls": 1,
            "maximum_model_loads": 1,
            "reusable": False,
            "authorization_consumed": False,
        }
        finalize_public_json_atomic(output_path=args.authorization_root / f"{row['query_id']}.authorization.approved.json", document=call)
        count += 1
    print(json.dumps({"status": "ONE_SHOT_AUTHORIZATIONS_MATERIALIZED", "count": count}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
