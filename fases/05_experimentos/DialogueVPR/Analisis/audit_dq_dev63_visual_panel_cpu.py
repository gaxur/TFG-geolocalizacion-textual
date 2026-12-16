#!/usr/bin/env python3
"""Auditoría perceptual CPU del panel visual; no sustituye revisión humana."""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def dhash(image):
 value=image.convert('L').resize((9,8));pixels=list(value.getdata());bits=[pixels[y*9+x]>pixels[y*9+x+1] for y in range(8) for x in range(8)];return ''.join(f'{sum((1<<i) for i,b in enumerate(bits[n:n+4]) if b):x}' for n in range(0,64,4))
def hamming(a,b):return sum(x!=y for x,y in zip(bin(int(a,16))[2:].zfill(64),bin(int(b,16))[2:].zfill(64)))
def main():
 p=argparse.ArgumentParser();p.add_argument('--context',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();from PIL import Image,ImageFilter,ImageStat
 context=json.loads(a.context.read_text());rows=[]
 for item in context['images']:
  path=a.cache_root/'images'/f"{item['image_id']}.jpg"
  with Image.open(path) as image:
   rgb=image.convert('RGB');gray=rgb.convert('L');stats=ImageStat.Stat(gray);edges=gray.filter(ImageFilter.FIND_EDGES);edge_stat=ImageStat.Stat(edges);hist=rgb.resize((64,64)).histogram();total=sum(hist);hist_norm=[x/total for x in hist];entropy=-sum(x*math.log2(x) for x in hist_norm if x);rows.append({'image_alias':item['image_alias'],'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'width':rgb.width,'height':rgb.height,'dhash64':dhash(rgb),'luminance_mean':stats.mean[0],'luminance_stddev':stats.stddev[0],'edge_mean':edge_stat.mean[0],'histogram_entropy':entropy,'automatic_quality_screen':'PASS' if 25<=stats.mean[0]<=230 and stats.stddev[0]>=20 and edge_stat.mean[0]>=5 else 'REVIEW'})
 pairs=[]
 for i,left in enumerate(rows):
  for right in rows[i+1:]:pairs.append({'left':left['image_alias'],'right':right['image_alias'],'dhash_hamming':hamming(left['dhash64'],right['dhash64']),'exact_duplicate':left['sha256']==right['sha256'],'near_duplicate_diagnostic':hamming(left['dhash64'],right['dhash64'])<=5})
 doc={'schema_version':'1.0','contract_version':'dq-dev63-visual-panel-cpu-audit-v1','status':'CPU_AUDIT_COMPLETE_HUMAN_REVIEW_REQUIRED','context_sha256':hashlib.sha256(a.context.read_bytes()).hexdigest(),'images':rows,'pairs':pairs,'summary':{'images':len(rows),'exact_duplicates':sum(x['exact_duplicate'] for x in pairs),'near_duplicate_diagnostic_pairs':sum(x['near_duplicate_diagnostic'] for x in pairs),'automatic_quality_pass':sum(x['automatic_quality_screen']=='PASS' for x in rows),'human_review_complete':False},'limitations':['dhash_is_not_scene_independence_proof','automatic_metrics_do_not_establish_discriminative_utility','no_human_visual_review_recorded','no_ground_truth_used']};finalize_public_json_atomic(output_path=a.output,document=doc);print(json.dumps(doc['summary'],sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
