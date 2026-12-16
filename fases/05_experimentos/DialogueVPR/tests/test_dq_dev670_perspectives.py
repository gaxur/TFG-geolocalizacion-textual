import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from importlib import import_module

equirectangular_projection_v1 = import_module("fases.03_catalogo.Mapillary.research.equirectangular_projection_v1")
project_rectilinear = equirectangular_projection_v1.project_rectilinear
sampling_coordinates = equirectangular_projection_v1.sampling_coordinates
ROOT=Path(__file__).resolve().parents[4];ART=Path('/tmp/opencode/dq-dev670-h37-perspectives-v1')
def synthetic():
 w,h=720,360;x=np.arange(w,dtype=np.uint32)[None,:];y=np.arange(h,dtype=np.uint32)[:,None];rgb=np.zeros((h,w,3),dtype=np.uint8);rgb[...,0]=(x*255//(w-1));rgb[...,1]=(y*255//(h-1));return Image.fromarray(rgb,'RGB')
def test_center_yaw_maps_to_expected_longitudes():
 for yaw,expected_x in ((0,359.5),(90,539.5),(180,719.5),(270,179.5)):
  sx,sy=sampling_coordinates(source_width=720,source_height=360,output_width=101,output_height=101,yaw_deg=yaw,pitch_deg=0,roll_deg=0,horizontal_fov_deg=90);value=float(sx[50,50]);assert min(abs(value-expected_x),720-abs(value-expected_x))<1e-6,(yaw,value)
 seam=int(np.asarray(project_rectilinear(synthetic(),yaw_deg=180,output_width=101,output_height=101))[50,50,0]);assert abs(seam-128)<=2
def test_horizontal_wrap_is_continuous_near_seam():
 sx,sy=sampling_coordinates(source_width=720,source_height=360,output_width=401,output_height=101,yaw_deg=180,pitch_deg=0,roll_deg=0,horizontal_fov_deg=90);assert sx.min()<5 and sx.max()>714 and sy.min()>=0 and sy.max()<=359
def test_output_resolution_and_reproducibility():
 image=synthetic();a=project_rectilinear(image,yaw_deg=90,output_width=128,output_height=96);b=project_rectilinear(image,yaw_deg=90,output_width=128,output_height=96);assert a.size==(128,96) and a.tobytes()==b.tobytes()
def test_real_manifest_has_eight_rectilinear_views_and_originals_unchanged():
 m=json.loads((ART/'manifest.json').read_text());p=json.loads((ART/'blind/package.json').read_text());private=json.loads((ART/'private-lineage.json').read_text());assert m['derived_count']==8 and m['originals_modified'] is False and set(m['classification'].values())=={'A_EQUIRECTANGULAR_360_CONFIRMED'}
 assert sum(len(x['perspectives']) for x in p['views'])==8 and all(y['parameters']['projection_output']=='rectilinear_perspective' for x in p['views'] for y in x['perspectives'])
 for x in p['views']:
  assert hashlib.sha256((ART/'blind'/x['original']['logical_path']).read_bytes()).hexdigest()==x['original']['sha256']
  for y in x['perspectives']:
   path=ART/'blind'/y['logical_path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==y['sha256'];assert Image.open(path).size==(1024,1024)
 assert all(x['camera_type']=='equirectangular' and x['source_resolution']==[5660,2830] and x['downloaded_resolution']==[1024,512] for x in private['records'])
def test_blind_package_has_no_real_ids_or_private_metadata():
 blind=(ART/'blind/package.json').read_text().casefold()+(ART/'blind/perspective-review.html').read_text().casefold();private=json.loads((ART/'private-lineage.json').read_text())
 for row in private['records']:assert row['image_id'] not in blind
 assert all(x not in blind for x in ('latitude','longitude','candidate_id','ground_truth','mapillary'))
def test_fail_closed_if_inventory_projection_not_confirmed(tmp_path):
 inventory=json.loads((ROOT/'results/generated/mapillary/d004-buffer100m/inventory.json').read_text());next(x for x in inventory['images'] if x['image_id']=='164032475645528')['camera_type']='perspective';path=tmp_path/'inventory.json';path.write_text(json.dumps(inventory));result=subprocess.run([sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_dq_dev670_h37_perspectives','--blind-root','/tmp/opencode/dq-dev668-h37-review-v1/blind','--cache-root',str(ROOT/'data/cache/mapillary'),'--inventory',str(path),'--output-root',str(tmp_path/'out')],capture_output=True,text=True);assert result.returncode!=0 and not (tmp_path/'out/manifest.json').exists()
