"""Vincula dictámenes preseleccionados a las tareas del refinamiento personal."""

from hashlib import sha256
import json

from .visual_reranking import VERDICTS, canonical_bytes


def load_visual_grounding_reference(path, expected_sha256):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("El dictamen independiente no coincide con su sello")
    reference = json.loads(raw)
    rows = {}
    for row in reference["reviews"]:
        key = row["candidate_id"], row["image_sha256"], row["claim_id"]
        if key in rows or row["verdict"] not in VERDICTS or not row["observation"].strip():
            raise ValueError("Dictamen independiente duplicado o incompleto")
        rows[key] = row

    def bind(handoff, plan, results):
        if sha256(canonical_bytes(handoff)).hexdigest() != reference["handoff_sha256"]:
            return {}
        candidates_by_image = {}
        for association in plan["associations"]:
            image_sha = plan["assets"][association["image_id"]]["sha256"]
            candidates_by_image.setdefault(image_sha, set()).add(association["candidate_id"])
        bound = {}
        for task in plan["physical"]["tasks"]:
            image_sha = task["image_sha256"]
            candidates = candidates_by_image[image_sha]
            if len(candidates) != 1:
                continue
            claim_id = task["claim"]["claim_id"]
            review = rows.get((next(iter(candidates)), image_sha, claim_id))
            if review is not None:
                task_id = task["task_id"]
                bound[task_id] = {**review, "reference_sha256": expected_sha256,
                                  "result_sha256": sha256(canonical_bytes(results[task_id])).hexdigest()}
        return bound

    return bind
