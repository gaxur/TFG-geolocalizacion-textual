from importlib import import_module
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import pytest

module = import_module("fases.06_analisis_documentacion.Metricas.three_variants_sidecar_evaluation")
ALLOWED_IDS = module.ALLOWED_IDS
load_authorized_sidecar = module.load_authorized_sidecar
validate_authorization = module.validate_authorization
validate_sidecar_files = module.validate_sidecar_files
SCHEMA = Path(__file__).resolve().parents[4] / ('results/generated/dialogue-vpr-three-variants-three-lengths-reference-access-preparation-v1/SIDECAR_SCHEMA.json')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def sidecar():
 records=[]
 for index,qid in enumerate(ALLOWED_IDS):records.append({'query_id':qid,'mapillary_reference_id':f'image-{qid}','camera_position':{'latitude':40.416+index/10000,'longitude':-3.703,'crs':'EPSG:4326'},'evaluation_crs':'EPSG:25830','provenance':{'provider':'Mapillary','coordinate_source':'computed_geometry','reference_role':'reference_camera_coordinate','campaign_observation_canonical_sha256':f'{index:064x}'},'source_hashes':{'selection.json':'a'*64,'remote-campaign-annotations.frozen.json':'b'*64,'h38-h61-container-seal.json':'c'*64},'positional_accuracy':{'status':'unknown','reported_accuracy_m':None,'warning':'mapillary_camera_proxy_not_centimetric_not_official_f54'},'validation':{'status':'validated_development_proxy','projected_coordinate_finite':True,'catalog_assignment':{'status':'outside_catalog_coverage','candidate_id':None,'center_distance_m':None,'distance_to_cell_boundary_m':None,'boundary_ambiguous':False} if qid=='H31' else {'status':'assigned','candidate_id':f'c{index:03d}','center_distance_m':1.0,'distance_to_cell_boundary_m':24.0,'boundary_ambiguous':False},'geometry_distance_contract':'point_to_square_epsg25830','center_distance_role':'diagnostic_only','nearest_center_used_as_exact_identity':False}})
 return {'schema_version':'1.0','contract_version':'three-variants-development-reference-sidecar-v1','status':'VALIDATED_REFERENCE_SIDECAR_NO_METRICS','allowed_query_ids':list(ALLOWED_IDS),'records':records,'controls':{'metrics_computed':False,'rankings_opened':False,'h38_h61_opened':False,'models_executed':False},'limitations':['development_only','mapillary_camera_proxy_unknown_accuracy','not_official_f54']}
def auth(status='OPERATOR_AUTHORIZED',approved=True,consumed=False):return {'status':status,'approved':approved,'consumed':consumed,'execution_manifest_sha256':module.EXECUTION_SHA,'reference_sidecar_sha256':module.SIDECAR_SHA,'reference_sidecar_manifest_sha256':module.SIDECAR_MANIFEST_SHA,'sidecar_schema_sha256':module.SCHEMA_SHA,'allowed_query_ids':list(ALLOWED_IDS),'h38_h61_permitted':False,'inference_permitted':False,'metrics_permitted':True,'models_permitted':False}
def fixture(tmp,monkeypatch,document=None):
 if SCHEMA.resolve()!=SCHEMA:
  raise ValueError("El esquema debe ser local")
 if not SCHEMA.exists():
  pytest.skip("Falta el esquema histórico SIDECAR_SCHEMA.json")
 if digest(SCHEMA)!=module.SCHEMA_SHA:
  raise ValueError("Huella del esquema histórico incompatible")
 root=Path(tmp);references=root/'references.json';manifest=root/'manifest.json';schema=root/'schema.json';references.write_text(json.dumps(document or sidecar()));schema.write_bytes(SCHEMA.read_bytes());side_sha=digest(references);schema_sha=digest(schema);manifest.write_text(json.dumps({'status':'THREE_VARIANTS_THREE_LENGTHS_REFERENCE_SIDECAR_MATERIALIZED_PENDING_GEOGRAPHIC_EVALUATION_AUTHORIZATION','sidecar_sha256':side_sha,'published_query_ids':list(ALLOWED_IDS),'controls':{'coordinates_printed':False,'h38_h61_opened':False,'metrics_computed':False,'models_executed':False,'rankings_opened':False}}));manifest_sha=digest(manifest);monkeypatch.setattr(module,'SIDECAR_SHA',side_sha);monkeypatch.setattr(module,'SIDECAR_MANIFEST_SHA',manifest_sha);monkeypatch.setattr(module,'SCHEMA_SHA',schema_sha);authorization=root/'auth.json';authorization.write_text(json.dumps(auth()));return references,manifest,schema,authorization
def test_valid_sidecar_native_and_h31_null(monkeypatch):
 with tempfile.TemporaryDirectory() as tmp:
  refs,manifest,schema,authorization=fixture(tmp,monkeypatch);loaded=load_authorized_sidecar(authorization=authorization,references=refs,manifest=manifest,schema=schema);assert list(loaded)==list(ALLOWED_IDS);assert loaded['H31']['validation']['catalog_assignment']['candidate_id'] is None;assert loaded['H31']['validation']['nearest_center_used_as_exact_identity'] is False
def test_bad_hash_and_manifest_rejected(monkeypatch):
 with tempfile.TemporaryDirectory() as tmp:
  refs,manifest,schema,_=fixture(tmp,monkeypatch);refs.write_text('{}')
  with pytest.raises(ValueError,match='hash'):validate_sidecar_files(references=refs,manifest=manifest,schema=schema)
 with tempfile.TemporaryDirectory() as tmp:
  refs,manifest,schema,_=fixture(tmp,monkeypatch);manifest.write_text('{}');monkeypatch.setattr(module,'SIDECAR_MANIFEST_SHA',digest(manifest))
  with pytest.raises(ValueError,match='manifest'):validate_sidecar_files(references=refs,manifest=manifest,schema=schema)
@pytest.mark.parametrize('mutation',('duplicate','h38'))
def test_duplicate_or_h38_rejected(monkeypatch,mutation):
 document=sidecar()
 if mutation=='duplicate':document['records'][1]['mapillary_reference_id']=document['records'][0]['mapillary_reference_id']
 else:document['records'][-1]['query_id']='H38'
 with tempfile.TemporaryDirectory() as tmp:
  refs,manifest,schema,authorization=fixture(tmp,monkeypatch,document)
  with pytest.raises(Exception):load_authorized_sidecar(authorization=authorization,references=refs,manifest=manifest,schema=schema)
@pytest.mark.parametrize(('status','approved','consumed'),[('PENDING_OPERATOR_AUTHORIZATION',False,False),('OPERATOR_AUTHORIZED',False,False),('OPERATOR_AUTHORIZED',True,True)])
def test_authorization_pending_unapproved_consumed_rejected(status,approved,consumed):
 with pytest.raises(ValueError):validate_authorization(auth(status,approved,consumed))
def test_cli_is_sidecar_native_and_rejects_campaign_selection():
 result=subprocess.run([sys.executable, '-m', 'fases.06_analisis_documentacion.Metricas.scripts.evaluate_three_variants_geographic_sidecar_successor','--help'],capture_output=True,text=True);assert result.returncode==0 and '--references ' in result.stdout and '--campaign' not in result.stdout and '--selection' not in result.stdout
 result=subprocess.run([sys.executable, '-m', 'fases.06_analisis_documentacion.Metricas.scripts.evaluate_three_variants_geographic_sidecar_successor','--campaign','x'],capture_output=True,text=True);assert result.returncode!=0
def test_schedule_has_nine_terminal_combinations_57_pairs_72_transitions(calendario_tres_variantes):
 schedule=json.loads(calendario_tres_variantes.read_text());tasks=schedule['tasks'];terminal={(x['arm'],x['length']) for x in tasks};assert terminal=={(arm,length) for arm in ('baseline_en_cartographic','freetext_v1','freetext_v2') for length in ('short','medium','long')};assert sum(x['arm']=='freetext_v1' for x in tasks)==57 and sum(bool(x['dependencies']) for x in tasks)==72
