#!/usr/bin/env python3
"""Valida artefactos D113.1 sin importar evaluadores de modelos."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.visual_signal_infrastructure_d1131 import ContentAddressedVisualSignalCache,compose_signal_bundle,validate_prediction

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();schemas={name:load(ROOT/'schemas'/name) for name in ('visual_signal_prediction_d113.schema.json','visual_signal_bundle_d113.schema.json','visual_signal_cache_entry_d113.schema.json','visual_signal_evaluation_report_d113.schema.json')};predictions=load(a.root/'predictions.json');bundles=load(a.root/'bundles.json');report=load(a.root/'evaluation-report.json');manifest=load(a.root/'cache-manifest.json')
 for row in predictions['records']:Draft202012Validator(schemas['visual_signal_prediction_d113.schema.json']).validate(row);validate_prediction(row)
 for row in bundles['records']:Draft202012Validator(schemas['visual_signal_bundle_d113.schema.json']).validate(row)
 Draft202012Validator(schemas['visual_signal_evaluation_report_d113.schema.json']).validate(report)
 cache=ContentAddressedVisualSignalCache(a.root/'cache');recreated=cache.manifest()
 if recreated!=manifest:raise ValueError('manifest de caché divergente')
 for entry in manifest['entries']:Draft202012Validator(schemas['visual_signal_cache_entry_d113.schema.json']).validate(load(a.root/'cache'/entry['logical_path']))
 print(json.dumps({'valid':True,'predictions':len(predictions['records']),'bundles':len(bundles['records']),'complete_bundles':sum(row['complete_for_d112_projection'] for row in bundles['records']),'cache_entries':manifest['entry_count'],'report_id':report['report_id']},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
