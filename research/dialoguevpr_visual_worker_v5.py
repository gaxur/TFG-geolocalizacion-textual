"""Soporte worker V5 con materialización V3 directa."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_materialization_v4 import materialize_direct_v3
from research.dialoguevpr_visual_worker_v2 import preserve_raw_output
def process_raw_output_v5(*,output_root:Path,raw:str,output_tokens:int,maximum_new_tokens:int,reason:str,identity:Mapping[str,Any],schema:Mapping[str,Any],context:Mapping[str,Any],aliases:Mapping[str,Any],model:Mapping[str,Any])->dict[str,Any]:
 preserve_raw_output(output_root=output_root,raw=raw,output_tokens=output_tokens,maximum_new_tokens=maximum_new_tokens,reason=reason,identity=identity);payload=json.loads(raw);Draft202012Validator(schema).validate(payload);return materialize_direct_v3(payload,context,aliases,model)
