import json,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.dialogue_freetext_semantic_pilot import build_schedule,validate_package
ROOT=Path('results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1')
def test_schedule_has_exact_four_loads_and_24_unique_attempts():
 package=validate_package(ROOT);s=package['schedule'];assert s['load_count']==4 and s['attempt_count']==24;assert [x['load_ordinal'] for x in s['loads']]==[1,2,3,4];assert len({x['attempt_id'] for x in s['attempts']})==24;assert sum(x['arm']=='freetext_v1' for x in s['attempts'])==12;assert sum(x['arm']=='freetext_v2' for x in s['attempts'])==12
def test_each_input_has_one_attempt_per_arm_and_pair_order_matches():
 p=validate_package(ROOT);by={}
 for x in p['schedule']['attempts']:by.setdefault(x['input_id'],[]).append(x)
 assert set(by)==set(p['dataset']['input_order'])
 for input_id,rows in by.items():assert {x['arm'] for x in rows}=={'freetext_v1','freetext_v2'};expected=next(x['execution_order'] for x in p['randomization']['allocation'] if x['input_id']==input_id);assert [x['arm'] for x in sorted(rows,key=lambda x:x['global_attempt_ordinal'])]==expected
def test_pending_authorization_is_valid_for_validate_only_not_execute():
 p=validate_package(ROOT);assert p['authorization']['status']=='PENDING_OPERATOR_AUTHORIZATION' and p['authorization']['approved'] is False
def test_schedule_is_deterministic():
 d=json.loads((ROOT/'input_dataset.json').read_text());r=json.loads((ROOT/'randomization_manifest.json').read_text());assert build_schedule(d,r)==build_schedule(d,r)
