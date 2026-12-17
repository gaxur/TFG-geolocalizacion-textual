import hashlib
import os
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.tfg_phase0.dialogue_development import (
    build_cohort,
    evaluate_frozen_trajectories,
    make_turn_package,
    validate_response,
    validate_authorization,
)

ROOT = Path(__file__).resolve().parents[4]


class DialogueDevelopmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selection = json.loads((ROOT / "config/dialogue_development_h26_h37_cohort.json").read_text())
        if os.environ.get("TFG_DIALOGUE_TEST_DATA") == "synthetic":
            # Ensayo unitario explícito en una base sin fotografías ni anotaciones.
            from PIL import Image

            directory = tempfile.TemporaryDirectory(dir=ROOT)
            cls.addClassCleanup(directory.cleanup)
            base = Path(directory.name)
            cls.selection["source_asset_manifest"] = str(base / "fixture.json")
            cls.annotations, cls.assets = {"observations": []}, {"assets": []}
            for i, query in enumerate(cls.selection["selected_query_ids"]):
                name = f"synthetic-{i}.png"
                path = base / name
                Image.new("RGB", (4, 4), (i, 0, 0)).save(path)
                stamp = hashlib.sha256(path.read_bytes()).hexdigest()
                cls.annotations["observations"].append({
                    "query_id": query, "lifecycle_status": "frozen",
                    "description": {"text_es": "Estoy en una plaza de prueba."},
                    "reference_asset": {"image_id": name, "download": {"sha256": stamp}},
                })
                cls.assets["assets"].append({
                    "role": "reference_annotation_only", "image_id": name, "status": "downloaded",
                    "sha256": stamp, "logical_path": name, "media_type": "image/png",
                    "attribution": "fixture", "license": "synthetic", "source_page_url": "https://example.invalid",
                })
        else:
            cls.annotations = json.loads((ROOT / cls.selection["source_annotations"]).read_text())
            cls.assets = json.loads((ROOT / cls.selection["source_asset_manifest"]).read_text())
        cls.cohort = build_cohort(cls.selection, cls.annotations, cls.assets)

    def test_rejects_mismatched_asset(self):
        from copy import deepcopy

        changed = deepcopy(self.assets)
        image = self.cohort["queries"][0]["reference_image"]["image_id"]
        for item in changed["assets"]:
            if item["image_id"] == image:
                item["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "hash divergente"):
            build_cohort(self.selection, self.annotations, changed)

    def test_cohort_is_predeclared_h26_h37_without_rankings(self):
        self.assertEqual(self.cohort["query_order"], ["H26", "H27", "H28", "H29", "H31", "H33", "H36", "H37"])
        self.assertEqual(len(self.cohort["queries"]), 8)
        self.assertFalse(self.cohort["provenance"]["rankings_used_for_selection"])
        self.assertFalse(self.cohort["provenance"]["h38_h61_opened"])
        self.assertTrue(all(Path(row["reference_image"]["logical_path"]).is_file() for row in self.cohort["queries"]))

    def session(self):
        query = self.cohort["queries"][0]
        return {
            "query_id": query["query_id"], "status": "awaiting_answer", "run_id": "run-1", "rounds": [],
            "turns": [{"index": 1, "input_ranking_sha256": "a" * 64, "question": {"question": "¿Ves una plaza?", "question_sha256": hashlib.sha256("¿Ves una plaza?".encode()).hexdigest(), "feature": "square", "label": "una plaza"}, "answer": None}]
        }

    def test_turn_package_contains_only_current_question(self):
        session = self.session()
        package = make_turn_package(self.cohort, session)
        self.assertEqual(package["turn_index"], 1)
        self.assertNotIn("turns", package)
        self.assertFalse(package["blinding"]["future_questions_visible"])
        self.assertNotIn("latitude", json.dumps(package).casefold())

    def test_response_is_hash_linked_and_human_attested(self):
        session = self.session()
        package = make_turn_package(self.cohort, session); answer = "No puedo comprobarlo"
        response = {"schema_version": "1.0", "contract_version": "dialogue-development-turn-response-v1", "status": "submitted", "package_id": package["package_id"], "query_id": package["query_id"], "turn_index": 1, "respondent_pseudonym": "persona-1", "answer_literal": answer, "answer_sha256": hashlib.sha256(answer.encode()).hexdigest(), "answer_kind": "unobservable", "human_attested": True, "external_context_used": False, "submitted_at_utc": "2026-11-09T00:00:00Z"}
        self.assertEqual(validate_response(package, response), answer)

    def test_renderer_emits_valid_single_turn_javascript(self):
        session = self.session()
        with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
            root = Path(temporary); cohort_path = root / "cohort.json"; session_path = root / "session.json"; output = root / "turn"
            cohort_path.write_text(json.dumps(self.cohort, ensure_ascii=False)); session_path.write_text(json.dumps(session, ensure_ascii=False))
            result = subprocess.run([sys.executable, str(ROOT / "fases/05_experimentos/DialogueVPR/scripts/render_dialogue_development_turn.py"), "--cohort", str(cohort_path), "--session", str(session_path), "--output-root", str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            page = (output / "respond.html").read_text(); self.assertEqual(page.count("<h2>Pregunta</h2>"), 1); self.assertNotIn("preguntas futuras", page.split("<script")[0].casefold().replace("no incluye preguntas futuras", ""))
            scripts = re.findall(r"<script(?:[^>]*)>(.*?)</script>", page, re.S); code = "\n".join(value for value in scripts if not value.lstrip().startswith("{")); js = root / "turn.js"; js.write_text(code)
            checked = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True); self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_evaluation_reports_every_round_without_best_round_selection(self):
        def ranking(offset):
            rows = [{"rank": index + 1, "candidate_id": f"c{index}", "latitude": 40.0 + offset + index / 10000, "longitude": -3.0, "cosine_similarity": 1 - index / 100} for index in range(10)]
            return {"results": rows}
        trajectory = {"query_id": "H26", "status": "completed", "rankings_frozen_before_reference_access": True, "rounds": [{"round": i, "ranking": ranking(i / 10000), "ranking_sha256": str(i) * 64} for i in range(4)]}
        report = evaluate_frozen_trajectories([trajectory], {"H26": {"latitude": 40.0, "longitude": -3.0, "candidate_id": "c0", "reference_role": "proxy"}})
        self.assertEqual(len(report["per_query_round"]), 4)
        self.assertEqual(report["selection_rule"], "all_predeclared_rounds_reported_no_gt_best_round_selection")
        self.assertEqual(sum(report["aggregate"]["round_transitions"].values()), 3)

    def test_h26_authorization_is_scoped_to_one_call(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
            root = Path(temporary); plan = root / "plan.json"; runner = root / "runner.py"; output = root / "run"
            runner.write_text("# runner\n"); plan.write_text(json.dumps({"runtime":{"qwen_worker_sha256":"w"*64,"boundary_sha256":"b"*64,"container_image_id":"sha256:image"},"gates":{"memory_policy":"stable-swap-v2"}})+"\n")
            auth = {"contract_version": "dialogue-development-execution-authorization-v1", "status": "OPERATOR_AUTHORIZED", "approved": True, "stage": "qwen3_8b", "query_id": "H26", "action": "start", "plan_sha256": hashlib.sha256(plan.read_bytes()).hexdigest(), "runner_sha256": hashlib.sha256(runner.read_bytes()).hexdigest(), "worker_sha256":"w"*64,"boundary_sha256":"b"*64,"container_image_id":"sha256:image","output_root": str(output), "model_id": "Qwen/Qwen3-8B", "model_revision": "b968826d9c46dd6066d109eabc6255188de91218", "model_artifact_sha256": "d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570", "maximum_model_loads": 1, "maximum_calls": 1, "automatic_retries": 0, "memory_policy":"stable-swap-v2", "ground_truth_permitted": False, "references_permitted": False, "coordinates_permitted": False, "h38_h61_permitted": False, "vlm_permitted": False}
            validate_authorization(auth, stage="qwen3_8b", plan_path=plan, runner_path=runner, output_root=output, query_id="H26", action="start")
            auth["maximum_calls"] = 2
            with self.assertRaisesRegex(ValueError, "presupuesto"):
                validate_authorization(auth, stage="qwen3_8b", plan_path=plan, runner_path=runner, output_root=output, query_id="H26", action="start")
            auth["maximum_calls"] = 1; auth.pop("worker_sha256")
            with self.assertRaisesRegex(ValueError, "runtime autorizado"):
                validate_authorization(auth, stage="qwen3_8b", plan_path=plan, runner_path=runner, output_root=output, query_id="H26", action="start")


if __name__ == "__main__":
    unittest.main()
