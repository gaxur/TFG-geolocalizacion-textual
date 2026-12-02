import json,tempfile
from pathlib import Path
import pytest
from backend.atlas_api.freetext_policies import FreeTextPolicyError,FreeTextPolicyRegistry
from backend.atlas_api.freetext_sessions import FreeTextSessionService,FreeTextUnavailable
from fastapi.testclient import TestClient
from backend.atlas_api.main import create_app
from backend.atlas_api.settings import Settings
ROOT=Path('.')
def registry():return FreeTextPolicyRegistry(identity_path=ROOT/'config/dialogue_freetext_medium_provisional.json',variant_manifest_path=ROOT/'results/generated/description-length-experiments/manifest.json')
def test_medium_identity_is_hash_bound_and_default_off():
 r=registry();catalogue=r.catalogue();row=catalogue['policies'][0];assert row['policy_id']=='dialogue-vpr-freetext-v1-medium-provisional';assert row['description_length']=='medium';assert row['enabled'] is False and row['available'] is False and row['provisional'] is True;assert len(row['variants'])==8 and all(x['length']=='medium' for x in row['variants'])
def test_medium_resolution_fails_closed_while_disabled():
 with pytest.raises(FreeTextPolicyError,match='deshabilitada'):registry().resolve('dialogue-vpr-freetext-v1-medium-provisional','H27-medium')
def test_registry_rejects_tampered_manifest():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);identity=json.loads((ROOT/'config/dialogue_freetext_medium_provisional.json').read_text());identity_path=root/'identity.json';manifest_path=root/'manifest.json';identity_path.write_text(json.dumps(identity));manifest_path.write_text('{}')
  with pytest.raises(FreeTextPolicyError):FreeTextPolicyRegistry(identity_path=identity_path,variant_manifest_path=manifest_path)
def test_service_catalogues_legacy_and_medium_but_cannot_start_medium():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);service=FreeTextSessionService(session_root=root/'sessions',image_root=root/'images',authorization_root=root/'auth',authorization_file='missing.json',policy_registry=registry());rows=service.policies()['policies'];assert len(rows)==2;assert rows[0]['authorization_status']=='invalid';assert rows[1]['policy_id']=='dialogue-vpr-freetext-v1-medium-provisional'
  with pytest.raises(FreeTextUnavailable):service.start_policy(rows[1]['policy_id'],'H27-medium')
def test_http_catalogue_and_medium_start_are_fail_closed():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);service=FreeTextSessionService(session_root=root/'sessions',image_root=root/'images',authorization_root=root/'auth',authorization_file='missing.json',policy_registry=registry());settings=Settings(Path('runtime'),Path('config/madrid.yaml'),'a'*64,'clip',());app=create_app(settings=settings,retriever_factory=lambda _ : type('R',(),{'gallery_ids':('madrid-50m',),'gallery_count':lambda self,_:253,'close':lambda self:None})(),transformer_factory=lambda _:None,freetext_service=service)
  with TestClient(app) as client:
   catalogue=client.get('/api/v1/dialogue-freetext/pilots');assert catalogue.status_code==200;assert len(catalogue.json()['policies'])==2
   payload={'schema_version':'1.0','contract_version':'atlas-dialogue-freetext-start-request-v2','policy_id':'dialogue-vpr-freetext-v1-medium-provisional','variant_id':'H27-medium'};response=client.post('/api/v1/dialogue-freetext/sessions',json=payload);assert response.status_code==503;assert not list((root/'sessions').glob('dialogue-freetext-*'))
   capabilities=client.get('/api/v1/capabilities').json();assert any(x['policy_id']=='dialogue-vpr-freetext-v1-medium-provisional' and x['enabled'] is False for x in capabilities['freetext_policies'])
