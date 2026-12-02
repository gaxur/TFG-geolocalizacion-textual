#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.dialogue_visual_grounding_d1071 import validate_review
def main():
 p=argparse.ArgumentParser();p.add_argument('--package-root',type=Path,required=True);a=p.parse_args();package=json.loads((a.package_root/'manifest.json').read_text());review=json.loads((a.package_root/'review.json').read_text());Draft202012Validator(json.loads((ROOT/'schemas/dialogue_visual_grounding_review_d1071.schema.json').read_text())).validate(review);result=validate_review(review,package);print(json.dumps({'package_id':package['package_id'],'status':result['status'],'decision':result['decision']},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
