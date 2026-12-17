from pathlib import Path
from fastapi.testclient import TestClient
from backend.atlas_api.application_main import create_app
from backend.atlas_api.application_settings import Settings
from backend.atlas_api.dq_iterative_sessions import DQIterativeConflict
import pytest

ROOT=Path(__file__).resolve().parents[4]

def test_application_compose_selects_legacy_factory_and_binds_only_loopback():
    compose = (ROOT / "compose.app.yaml").read_text()
    assert "dockerfile: docker/app-api.Dockerfile" in compose
    assert "dockerfile: Dockerfile.app" in compose
    assert "ATLAS_API_ENTRYPOINT: application" in compose
    assert "ATLAS_FREETEXT_OPERATIONAL_ENABLED: \"false\"" in compose
    assert "exec /workspace/project/scripts/run_mvp1_api.sh" in compose
    assert '"127.0.0.1:${APP_HTTP_PORT:-8080}:8080"' in compose
    assert compose.count("ports:") == 1
    assert "app-backend:\n    internal: true" in compose
    assert "fixtures" not in compose.casefold()


def test_application_nginx_proxies_dq_sse_and_serves_spa_and_maps():
    nginx = (ROOT / "frontend/nginx.app.conf").read_text()
    assert "dq-iterative-" in nginx
    dq_location = nginx.split("dq-iterative-", 1)[1].split("\n    }", 1)[0]
    assert "/events/stream" in dq_location and "proxy_buffering off" in dq_location
    assert "X-Atlas-App-Loopback 1" in dq_location
    assert "location ^~ /internal/ { return 404; }" in nginx
    assert "location ^~ /map-assets/" in nginx and "location ^~ /map-context/" in nginx
    assert "try_files $uri $uri/ /index.html" in nginx


def test_blocked_main_mode_is_ready_without_loading_models(tmp_path):
    settings=Settings(Path("config/madrid_f46_retriever.json"),Path("config/madrid.yaml"),"0"*64,"/models-not-loaded/clip.pt",(),dq_iterative_enabled=True,dq_iterative_session_root=tmp_path/"sessions")
    def forbidden(_):raise AssertionError("no model factory may run")
    app=create_app(settings=settings,retriever_factory=forbidden,transformer_factory=forbidden)
    with TestClient(app) as client:
        ready=client.get("/api/v1/health/ready");assert ready.status_code==200 and ready.json()["runtime"]=="dq-pilot-blocked-no-models-loaded"
        capabilities=client.get("/api/v1/capabilities").json();assert capabilities["galleries"]==[{"gallery_id":"madrid-50m","candidate_count":253}]
        policy=next(row for row in client.get("/api/v1/dialogue-freetext/policies").json()["policies"] if row["policy_id"]=="dialogue-vpr-dq-pilot-v1")
        assert policy["available"] is False and all(policy["blockers"].values())
        payload={"schema_version":"1.0","contract_version":"atlas-dialogue-freetext-start-request-v2","policy_id":"dialogue-vpr-dq-pilot-v1","description_es":"Una plaza y una torre.","client_operation_id":"blocked-start"}
        assert client.post("/api/v1/dialogue-freetext/sessions",json=payload,headers={"Idempotency-Key":"blocked-start"}).status_code==503
        with pytest.raises(DQIterativeConflict):app.state.dq_iterative_service.events("dq-iterative-00000000-0000-0000-0000-000000000000")

def test_external_worker_remains_non_networked_and_two_request_blocked():
    contract=(ROOT/"fases/05_experimentos/DialogueVPR/config/dq_pilot25_external_worker_contract.json").read_text()
    assert '"network_endpoint_exposed": false' in contract and '"compose_service_enabled": false' in contract
    assert '"current_maximum_requests": 2' in contract and '"required_future_maximum_requests": 3' in contract

def test_prepare_session_persists_description_without_model_or_ranking(tmp_path):
    from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService
    service=IterativeDialogueSessionService(session_root=tmp_path/"sessions",enabled=True,controller_factory=None,real_inference_available=False,translation_available=False,quality_gate_available=False)
    document,created=service.prepare_waiting_authorization("Descripción humana literal.","prepare-1","prepare-1")
    assert created is True and document["status"]=="waiting_authorization" and document["gpu_used"] is False and document["search_executed"] is False and document["rankings_available"] is False
    public=service.public(document);assert public["description_es"]=="Descripción humana literal." and public["stage_snapshots"]==[] and public["current_stage"]=="QWEN_E0"
    repeated,created=service.prepare_waiting_authorization("Descripción humana literal.","prepare-1","prepare-1");assert created is False and repeated["session_id"]==document["session_id"]
    restored=IterativeDialogueSessionService(session_root=tmp_path/"sessions",enabled=True).load(document["session_id"]);assert restored["session_sha256"]==document["session_sha256"]
    events=service.events(document["session_id"]);assert len(events)==1 and events[0]["state"]=="waiting_authorization"

def test_cancel_waiting_authorization_is_durable_idempotent_and_non_destructive(tmp_path):
    from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService
    service=IterativeDialogueSessionService(session_root=tmp_path/"sessions",enabled=True);document,_=service.prepare_waiting_authorization("Descripción incompleta.","prepare-cancel","prepare-cancel");other,_=service.prepare_waiting_authorization("Otra sesión.","prepare-other","prepare-other")
    cancelled=service.cancel_waiting_authorization(document["session_id"],operation_id="cancel-1");assert cancelled["status"]=="cancelled" and cancelled["gpu_used"] is False and cancelled["invalidated_pending_authorizations"]==[]
    assert (service._path(document["session_id"])/"cancellation.json").is_file();assert service.load(other["session_id"])["status"]=="waiting_authorization"
    repeated=service.cancel_waiting_authorization(document["session_id"],operation_id="cancel-1");assert repeated["session_sha256"]==cancelled["session_sha256"]
    events=service.events(document["session_id"]);assert [row["state"] for row in events]==["waiting_authorization","cancelled"]
