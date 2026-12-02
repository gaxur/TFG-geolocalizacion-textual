"""Integración CPU/runtime V6 versionada; raw durable y sidecar separado."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_contract_v6 import audit_sidecar_v6,materialize_v6
from research.dialoguevpr_visual_worker_v2 import preserve_raw_output
from research.visual_question_telemetry_v1 import write_json_atomic
def process_raw_output_v7(*,output_root:Path,raw:str,output_tokens:int,maximum_new_tokens:int,reason:str,identity:Mapping[str,Any],schema:Mapping[str,Any],history,aliases:Mapping[str,Any],model:Mapping[str,Any])->dict[str,Any]:
 preserve_raw_output(output_root=output_root,raw=raw,output_tokens=output_tokens,maximum_new_tokens=maximum_new_tokens,reason=reason,identity=identity);payload=json.loads(raw);Draft202012Validator(schema).validate(payload);decision=materialize_v6(payload,aliases,model,history);write_json_atomic(output_root/'audit-sidecar.json',audit_sidecar_v6(payload,decision));return decision
