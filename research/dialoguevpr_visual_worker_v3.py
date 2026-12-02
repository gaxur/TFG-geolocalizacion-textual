"""Worker support V3: raw durable y validación semántica antes de materializar."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import materialize_decision
from research.dialoguevpr_visual_semantic_v2 import validate_natural_language_fields
from research.dialoguevpr_visual_worker_v2 import preserve_raw_output,termination_reason

def process_raw_output_v3(*,output_root:Path,raw:str,output_tokens:int,maximum_new_tokens:int,reason:str,identity:Mapping[str,Any],schema:Mapping[str,Any],context:Mapping[str,Any],aliases:Mapping[str,Any],model:Mapping[str,Any])->dict[str,Any]:
 preserve_raw_output(output_root=output_root,raw=raw,output_tokens=output_tokens,maximum_new_tokens=maximum_new_tokens,reason=reason,identity=identity)
 payload=json.loads(raw);Draft202012Validator(schema).validate(payload);validate_natural_language_fields(payload,aliases);return materialize_decision(payload,context,aliases,model)
