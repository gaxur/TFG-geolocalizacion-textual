from hashlib import sha256
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.atlas_api.application_main import create_app
from backend.atlas_api.application_settings import Settings
from backend.atlas_api.freetext_policies import FreeTextPolicyError, FreeTextPolicyRegistry
from backend.atlas_api.freetext_sessions import FreeTextSessionService, FreeTextUnavailable


IDENTITY = Path("fases/04_integracion_ia/DialogueVPR/config/dialogue_freetext_medium_provisional.json")
MEDIUM = "dialogue-vpr-freetext-v1-medium-provisional"


@pytest.fixture
def registry(tmp_path):
    identity = json.loads(IDENTITY.read_bytes())
    variants = []
    for variant_id in identity["allowed_variant_ids"]:
        text = f"Descripción sintética de la fixture {variant_id}."
        variants.append({"variant_id": variant_id, "source_query_id": variant_id.removesuffix("-medium"),
                         "length": "medium", "text_es": text, "text_sha256": sha256(text.encode()).hexdigest(),
                         "word_count": len(text.split())})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"variants": variants}))
    identity["variant_manifest_sha256"] = sha256(manifest.read_bytes()).hexdigest()
    config = tmp_path / "identity.json"
    config.write_text(json.dumps(identity))
    return FreeTextPolicyRegistry(identity_path=config, variant_manifest_path=manifest)


def test_medium_identity_is_hash_bound_and_default_off(registry):
    row, = registry.catalogue()["policies"]
    assert row["policy_id"] == MEDIUM
    assert row["description_length"] == "medium"
    assert row["enabled"] is False and row["available"] is False and row["provisional"] is True
    assert len(row["variants"]) == 8 and all(variant["length"] == "medium" for variant in row["variants"])


def test_medium_resolution_fails_closed_while_disabled(registry):
    with pytest.raises(FreeTextPolicyError, match="deshabilitada"):
        registry.resolve(MEDIUM, "H27-medium")


def test_registry_rejects_tampered_manifest(registry):
    registry.variant_manifest_path.write_text("{}")
    with pytest.raises(FreeTextPolicyError, match="identidad medium divergente"):
        FreeTextPolicyRegistry(identity_path=registry.identity_path, variant_manifest_path=registry.variant_manifest_path)


def service(tmp_path, registry):
    return FreeTextSessionService(session_root=tmp_path / "sessions", image_root=tmp_path / "images",
                                  authorization_root=tmp_path / "auth", authorization_file="missing.json",
                                  policy_registry=registry)


def test_service_catalogues_legacy_and_medium_but_cannot_start_medium(tmp_path, registry):
    instance = service(tmp_path, registry)
    legacy, medium = instance.policies()["policies"]
    assert legacy["authorization_status"] == "invalid"
    assert medium["policy_id"] == MEDIUM
    with pytest.raises(FreeTextUnavailable):
        instance.start_policy(MEDIUM, "H27-medium")


def test_http_catalogue_and_medium_start_are_fail_closed(tmp_path, registry):
    class Retriever:
        gallery_ids = ("madrid-50m",)

        def gallery_count(self, _):
            return 253

        def close(self):
            pass

    settings = Settings(Path("runtime"), Path("config/madrid.yaml"), "a" * 64, "clip", ())
    app = create_app(settings=settings, retriever_factory=lambda _: Retriever(),
                     transformer_factory=lambda _: None, freetext_service=service(tmp_path, registry))
    with TestClient(app) as client:
        catalogue = client.get("/api/v1/dialogue-freetext/pilots")
        assert catalogue.status_code == 200 and len(catalogue.json()["policies"]) == 2
        payload = {"schema_version": "1.0", "contract_version": "atlas-dialogue-freetext-start-request-v2",
                   "policy_id": MEDIUM, "variant_id": "H27-medium"}
        response = client.post("/api/v1/dialogue-freetext/sessions", json=payload)
        assert response.status_code == 503
        assert not list((tmp_path / "sessions").glob("dialogue-freetext-*"))
        policies = client.get("/api/v1/capabilities").json()["freetext_policies"]
        assert any(row["policy_id"] == MEDIUM and row["enabled"] is False for row in policies)
