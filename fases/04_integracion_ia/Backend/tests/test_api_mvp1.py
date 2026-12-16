import importlib
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.atlas_api.main import create_app
from backend.atlas_api.settings import Settings
from src.tfg_phase0.crosstext2loc_runtime import GalleryNotLoadedError, InferenceError, RetrievalInputError
from src.tfg_phase0.f5_text_transform import TransformResult, TransformerMetadata


class FakeRetriever:
    gallery_ids = ("madrid-50m", "madrid-25m")

    def __init__(self, *, block=False, error=None):
        self.calls = 0
        self.close_calls = 0
        self.block = block
        self.error = error
        self.started = threading.Event()
        self.release = threading.Event()

    def gallery_count(self, gallery_id):
        if gallery_id not in self.gallery_ids:
            raise GalleryNotLoadedError(gallery_id)
        return 253 if gallery_id == "madrid-50m" else 1115

    def retrieve_many(self, *, gallery_ids, query_id, text, language, k):
        self.calls += 1
        self.started.set()
        if self.block:
            self.release.wait(timeout=2)
        if self.error:
            raise self.error
        retrievals = []
        for gallery_id in gallery_ids:
            count = self.gallery_count(gallery_id)
            if k > count:
                raise RetrievalInputError("K demasiado grande")
            retrievals.append({"gallery_id": gallery_id, "visual_dataset_id": f"visual-{gallery_id}", "embedding_dataset_id": f"embedding-{gallery_id}", "gallery_count": count, "requested_k": k, "effective_k": k, "ranking_method": "exhaustive_cosine", "tie_break": "candidate_id_ascending", "results": [{"rank": rank, "candidate_id": f"{gallery_id}-{rank}", "latitude": 40.41 + rank / 10000, "longitude": -3.70, "cosine_similarity": 0.5 - rank / 100} for rank in range(1, k + 1)]})
        return {"schema_version": "1.0", "contract_version": "crosstext2loc-retrieval-response-v1", "query": {"query_id": query_id, "text": text, "language": language}, "model": {"name": "CLIP-L/14@336", "checkpoint_sha256": "d" * 64}, "retrievals": retrievals, "timings_ms": {"text_encoding": 1.0, "ranking_by_gallery": {gallery_id: 0.1 for gallery_id in gallery_ids}, "total": 1.2}}

    def close(self):
        self.close_calls += 1


class FakeTransformer:
    metadata = TransformerMetadata("fake", "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218", "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218", "a"*64, True)
    def __init__(self, error=None): self.calls=[]; self.close_calls=0; self.error=error
    def transform(self, text, task, protected, config):
        self.calls.append((text,task,protected,config))
        if self.error: raise self.error
        return TransformResult("A mapped square.","A mapped square.",4.5)
    def close(self): self.close_calls+=1


SETTINGS = Settings(Path("runtime.json"), Path("config/madrid.yaml"), "a" * 64, Path("clip.pt"), (), True)


def request(gallery="madrid-50m", mode="no_llm", k=10):
    return {"schema_version":"1.0","contract_version":"atlas-experimental-retrieval-request-v2","query":{"query_id":"q1","text":"Una plaza","language":"es"},"gallery_id":gallery,"processing_mode":mode,"top_k":k}


class MvpApiTests(unittest.TestCase):
    def test_pilot_http_checks_cover_both_galleries_with_and_without_llm(self):
        from io import BytesIO

        verifier = importlib.import_module("fases.04_integracion_ia.Backend.verificar_http")
        for api_only in (True, False):
            with self.subTest(api_only=api_only):
                fake, transformer = FakeRetriever(), FakeTransformer()
                app = create_app(settings=SETTINGS, retriever_factory=lambda settings: fake,
                                 transformer_factory=lambda settings: transformer)
                with TestClient(app) as client:
                    def local(base, method, path, body=None, *, request_id):
                        response = client.request(method, path, json=body, headers={"X-Request-ID":request_id})
                        return response.status_code, response.headers.get("X-Request-ID"), response.json()

                    page = BytesIO(b'<div id="app"></div>')
                    page.status = 200
                    with patch.object(verifier, "call", local), patch.object(verifier, "urlopen", return_value=page):
                        report = verifier.verify("http://testserver", api_only=api_only)
                    self.assertTrue(report["repeated_ranking_identical"])
                    self.assertEqual(len(transformer.calls), 0 if api_only else 2)
                    self.assertEqual(fake.calls, 4 if api_only else 6)
                    for size in ("25m", "50m"):
                        self.assertEqual(report[f"case_{size}_no_llm"]["returned"], 10)
                        self.assertEqual(f"case_{size}_with_llm" in report, not api_only)
                    body = client.post(verifier.RETRIEVAL, json=request()).json()
                    with self.assertRaises(RuntimeError):
                        verifier.rows(body, "madrid-25m", "no_llm")
                    body["retrievals"] *= 2
                    with self.assertRaises(RuntimeError):
                        verifier.rows(body, "madrid-50m", "no_llm")

    def test_import_does_not_load_torch_or_clip(self):
        for name in ("torch", "clip"):
            sys.modules.pop(name, None)
        importlib.reload(importlib.import_module("backend.atlas_api.main"))
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("clip", sys.modules)

    def test_lifespan_loads_and_closes_once(self):
        fake = FakeRetriever()
        factory_calls = []
        transformer=FakeTransformer(); app = create_app(settings=SETTINGS, retriever_factory=lambda settings: factory_calls.append(settings) or fake, transformer_factory=lambda settings: transformer)
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/v1/health/live").status_code, 200)
            self.assertEqual(client.get("/api/v1/health/ready").json()["status"], "ready")
            client.post("/api/v1/retrievals", json=request())
            client.post("/api/v1/retrievals", json=request())
            self.assertEqual(fake.calls, 2)
            self.assertEqual(len(factory_calls), 1)
        self.assertEqual(fake.close_calls, 1)
        self.assertEqual(transformer.close_calls,1)

    def test_capabilities_and_valid_multigallery_response(self):
        fake = FakeRetriever()
        transformer=FakeTransformer(); app = create_app(settings=SETTINGS, retriever_factory=lambda settings: fake, transformer_factory=lambda settings: transformer)
        with TestClient(app) as client:
            capabilities = client.get("/api/v1/capabilities").json()
            self.assertEqual(capabilities["galleries"], [{"gallery_id": "madrid-50m", "candidate_count": 253}, {"gallery_id": "madrid-25m", "candidate_count": 1115}])
            self.assertEqual(capabilities["search_area"], {"region_id": "madrid_pilot", "crs": "EPSG:4326", "bbox": {"north": 40.42, "south": 40.412, "east": -3.699, "west": -3.709}})
            self.assertTrue(next(x for x in capabilities["processing_modes"] if x["id"]=="with_llm")["available"])
            visual = next(x for x in capabilities["postprocessing_capabilities"] if x["id"] == "topn_visual_promotion")
            self.assertFalse(visual["available"]); self.assertFalse(visual["enabled"]); self.assertEqual(visual["fallback"], "baseline")
            self.assertIsNone(app.state.visual_promoter)
            response = client.post("/api/v1/retrievals", json=request("madrid-25m","no_llm"))
            self.assertEqual(response.status_code, 200)
            document = response.json()
            self.assertEqual([row["gallery_id"] for row in document["retrievals"]], ["madrid-25m"])
            self.assertEqual(document["processing"]["variant"],"es_original"); self.assertIsNone(document["processing"]["transformer"]); self.assertEqual(transformer.calls,[])
            self.assertEqual(document["contract_version"],"atlas-experimental-retrieval-response-v3")
            self.assertEqual(document["visual_postprocessing"]["status"],"disabled")
            self.assertEqual(document["visual_postprocessing"]["final_results"],document["retrievals"][0]["results"])
            self.assertNotIn("ground_truth", document)
            self.assertIn("X-Request-ID", response.headers)

    def test_invalid_body_unknown_gallery_and_oversized_k(self):
        fake = FakeRetriever()
        app = create_app(settings=SETTINGS, retriever_factory=lambda settings: fake, transformer_factory=lambda settings: FakeTransformer())
        with TestClient(app, raise_server_exceptions=False) as client:
            invalid = request(); invalid["ground_truth"] = {}
            response = client.post("/api/v1/retrievals", json=invalid)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()["error"]["code"], "INVALID_REQUEST")
            unknown=request(); unknown["gallery_id"]="missing"; self.assertEqual(client.post("/api/v1/retrievals",json=unknown).status_code,422)
            bad_mode=request(); bad_mode["processing_mode"]="auto"; self.assertEqual(client.post("/api/v1/retrievals",json=bad_mode).status_code,422)
            self.assertEqual(client.post("/api/v1/retrievals",json=request(k=5)).status_code,422)

    def test_four_combinations_and_single_qwen_call(self):
        fake=FakeRetriever(); transformer=FakeTransformer(); app=create_app(settings=SETTINGS,retriever_factory=lambda s:fake,transformer_factory=lambda s:transformer)
        with TestClient(app) as client:
            for gallery in ("madrid-25m","madrid-50m"):
                direct=client.post("/api/v1/retrievals",json=request(gallery,"no_llm")).json(); self.assertEqual(direct["processing"]["effective_query"]["text"],"Una plaza"); self.assertEqual(len(direct["retrievals"]),1)
                transformed=client.post("/api/v1/retrievals",json=request(gallery,"with_llm")).json(); self.assertEqual(transformed["processing"]["effective_query"]["text"],"A mapped square."); self.assertEqual(transformed["retrievals"][0]["gallery_id"],gallery)
        self.assertEqual(len(transformer.calls),2); self.assertTrue(all(call[1]=="translate_en_cartographic" for call in transformer.calls)); self.assertEqual(fake.calls,4)

    def test_qwen_unavailable_or_failed_never_falls_back(self):
        fake=FakeRetriever(); app=create_app(settings=SETTINGS,retriever_factory=lambda s:fake,transformer_factory=lambda s:None)
        with TestClient(app) as client:
            response=client.post("/api/v1/retrievals",json=request(mode="with_llm")); self.assertEqual(response.status_code,503); self.assertEqual(response.json()["error"]["code"],"LLM_NOT_READY"); self.assertEqual(fake.calls,0)
        from src.tfg_phase0.f5_text_transform import TextTransformationError
        fake=FakeRetriever(); app=create_app(settings=SETTINGS,retriever_factory=lambda s:fake,transformer_factory=lambda s:FakeTransformer(TextTransformationError("boom")))
        with TestClient(app) as client:
            response=client.post("/api/v1/retrievals",json=request(mode="with_llm")); self.assertEqual(response.status_code,503); self.assertEqual(response.json()["error"]["code"],"TRANSFORMATION_FAILED"); self.assertEqual(fake.calls,0)

    def test_runtime_unavailable_inference_and_unexpected_errors_are_sanitized(self):
        app = create_app(settings=SETTINGS, retriever_factory=lambda settings: (_ for _ in ()).throw(RuntimeError("secret /path")), transformer_factory=lambda s:None)
        with self.assertRaises(RuntimeError):
            with TestClient(app, raise_server_exceptions=False):
                pass
        app = create_app(settings=SETTINGS, retriever_factory=lambda settings: FakeRetriever(), transformer_factory=lambda s:None)
        with TestClient(app, raise_server_exceptions=False) as client:
            app.state.retriever = None
            readiness = client.get("/api/v1/health/ready")
            self.assertEqual(readiness.status_code, 503)
            self.assertEqual(readiness.json()["error"]["code"], "RUNTIME_NOT_READY")
        for error, status, code in ((InferenceError("cuda details"), 503, "INFERENCE_FAILED"), (RuntimeError("secret traceback"), 500, "INTERNAL_ERROR")):
            app = create_app(settings=SETTINGS, retriever_factory=lambda settings, error=error: FakeRetriever(error=error), transformer_factory=lambda s:None)
            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.post("/api/v1/retrievals", json=request())
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["error"]["code"], code)
                self.assertNotIn("secret", response.text)

    def test_openapi_error_contract_and_cors_request_id_on_500(self):
        settings = Settings(SETTINGS.runtime_config, SETTINGS.region_config, SETTINGS.cvg_utils_sha256, SETTINGS.clip_weights_path, ("http://frontend.test",), True)
        app = create_app(settings=settings, retriever_factory=lambda value: FakeRetriever(error=RuntimeError("hidden")), transformer_factory=lambda s:None)
        with TestClient(app, raise_server_exceptions=False) as client:
            openapi = client.get("/openapi.json").json()
            responses = openapi["paths"]["/api/v1/retrievals"]["post"]["responses"]
            self.assertIn("503", responses)
            response = client.post("/api/v1/retrievals", json=request(), headers={"Origin": "http://frontend.test", "X-Request-ID": "cors-error"})
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.headers["X-Request-ID"], "cors-error")
            self.assertEqual(response.headers["access-control-allow-origin"], "http://frontend.test")
            self.assertIn("x-request-id", response.headers["access-control-expose-headers"].lower())

    def test_busy_request_is_rejected_and_liveness_remains_available(self):
        fake = FakeRetriever(block=True)
        app = create_app(settings=SETTINGS, retriever_factory=lambda settings: fake, transformer_factory=lambda s:None)
        with TestClient(app, raise_server_exceptions=False) as client:
            responses = []
            thread = threading.Thread(target=lambda: responses.append(client.post("/api/v1/retrievals", json=request())))
            thread.start()
            self.assertTrue(fake.started.wait(timeout=1))
            self.assertEqual(client.get("/api/v1/health/live").status_code, 200)
            busy = client.post("/api/v1/retrievals", json=request())
            self.assertEqual(busy.status_code, 503)
            self.assertEqual(busy.json()["error"]["code"], "RUNTIME_BUSY")
            fake.release.set()
            thread.join(timeout=2)
            self.assertEqual(responses[0].status_code, 200)

    def test_visual_promotion_settings_are_disabled_by_default(self):
        self.assertFalse(SETTINGS.visual_promotion_enabled)
        self.assertIsNone(SETTINGS.visual_promotion_policy_path)
        self.assertEqual(SETTINGS.visual_promotion_fallback, "baseline")
        self.assertFalse(SETTINGS.visual_promotion_required)

    def test_visual_postprocessor_is_invoked_and_can_reorder_final_results(self):
        class FakeVisual:
            metadata={"provider":"fake"}
            reserve_k=50
            def __init__(self):self.calls=[];self.close_calls=0
            def apply(self,*,query_text,processing_variant,retrieval):
                self.calls.append((query_text,processing_variant,retrieval))
                baseline=retrieval["results"][:10];selected=[retrieval["results"][10],*retrieval["results"][:9]];final=[{**row,"rank":rank} for rank,row in enumerate(selected,1)]
                return {"status":"applied","source":"precomputed","request_id":"visual-request-test","reason":None,"model":{"model_id":"Qwen/Qwen3-VL-8B-Instruct"},"policy_id":"policy-test","baseline_results":baseline,"final_results":final,"evidence":[{"candidate_id":final[0]["candidate_id"],"reason":"exclusive_support"}]}
            def close(self):self.close_calls+=1
        visual=FakeVisual();fake=FakeRetriever();app=create_app(settings=SETTINGS,retriever_factory=lambda s:fake,transformer_factory=lambda s:None,visual_factory=lambda s:visual)
        with TestClient(app) as client:
            document=client.post("/api/v1/retrievals",json=request()).json()
            self.assertEqual(document["visual_postprocessing"]["status"],"applied")
            self.assertEqual(document["visual_postprocessing"]["baseline_results"][0]["candidate_id"],"madrid-50m-1")
            self.assertEqual(document["visual_postprocessing"]["final_results"][0]["candidate_id"],"madrid-50m-11")
            self.assertEqual(document["retrievals"][0]["effective_k"],10);self.assertEqual(visual.calls[0][2]["effective_k"],50)
            capability=next(row for row in client.get("/api/v1/capabilities").json()["postprocessing_capabilities"] if row["id"]=="topn_visual_promotion")
            self.assertTrue(capability["available"]);self.assertTrue(capability["enabled"])
        self.assertEqual(len(visual.calls),1);self.assertEqual(visual.close_calls,1)


if __name__ == "__main__":
    unittest.main()
