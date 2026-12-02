"""Compara el VLM CUDA residente sobre todas las vistas admisibles de una reserva sellada."""

import shutil

from qwen_vl_gb10_ats_joint import QUALITY_CODE, compare_result, reference, run_joint
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require


def sealed_inputs(joint, pilot, geometry):
    from src import tfg_phase0

    package = str(QUALITY_CODE.parent)
    if package not in tfg_phase0.__path__:
        tfg_phase0.__path__.insert(0, package)
    from src.tfg_phase0.dialogue_visual_refinement import visual_geometry_admissible
    from src.tfg_phase0.visual_reranking import plan_multiview_associations

    checkpoint, _, key = reference(joint)
    paths = {"visual_plan": pilot / "plan.json", "visual_outcomes": pilot / "outcomes.json",
             "visual_geometry": geometry, "visual_execution": pilot / "execution.json"}
    plan, outcomes, geom, execution = (read(path) for path in paths.values())
    require(plan["ground_truth_used"] is False and plan["policy"] == "original_beta_0.1"
            and plan["beta_visual"] == 0.1 and plan["retries"] == 0
            and geom["ground_truth_used"] is False and geom["same_admitted_candidates"] is True
            and execution["stage_lease_free"] is True and execution["source_session_unchanged"] is True
            and len(plan["reserve"]) == 50
            and [row["rank"] for row in plan["reserve"]] == list(range(1, 51))
            and len({row["candidate_id"] for row in plan["reserve"]}) == 50,
            "Reserva o reproducción geométrica divergente")
    reserve = {row["candidate_id"]: row for row in plan["reserve"]}
    claims = [row["claim"] for row in plan["reviewed_claims"]]
    require(len(claims) == 2 and digest(claims) == plan["claims_sha256"], "Claims del piloto divergentes")
    items, excluded = [], []
    for row in plan["photos"]:
        photo = row["photo"]
        path = (pilot / photo["logical_path"]).resolve(strict=True)
        image_id = photo["image_id"]
        cid = row["candidate_id"]
        candidate = reserve[cid]
        expected = outcomes[image_id]
        require(candidate["rank"] == row["rank"] and path.parent == pilot
                and len(path.read_bytes()) == photo["size_bytes"]
                and expected["gate"]["image_sha256"] == photo["sha256"] == file_digest(path.read_bytes())
                and expected["gate"]["candidate_id"] == cid
                and expected["gate"]["quality_decision"] == "ACCEPT"
                and {record["claim_id"] for record in expected["records"]} == {c["claim_id"] for c in claims},
                "Vista o resultados archivados divergentes")
        paths[f"photo_{row['rank']}"] = path
        point = {"candidate_id": cid, "latitude": candidate["lat"], "longitude": candidate["lon"]}
        if not (visual_geometry_admissible(photo) and plan_multiview_associations([point], [photo])["associations"]):
            excluded.append(row["rank"])
            continue
        items.append((row, path, expected))
    observed = sorted([row["candidate_id"], row["photo"]["sha256"], record["claim_id"], record["verdict"]]
                      for row, _, expected in items for record in expected["records"])
    require(excluded == [row["rank"] for row in geom["excluded"]]
            and len(items) == geom["simulated_calls_after"] == 4
            and sum((len(items), len(excluded))) == len(plan["photos"]) == geom["gate_calls_before"] == 5
            and observed == sorted(geom["same_admitted_evidence"]),
            "El filtro previo debe conservar todo el trabajo admisible del piloto")
    return checkpoint, key, claims, items, paths, excluded


def compare_multiview(joint, pilot, geometry, output, runtime, trace):
    checkpoint, key, claims, items, _, excluded = sealed_inputs(joint, pilot, geometry)
    input_dirs, output_dirs = [], []
    for row, photo_path, _ in items:
        photo = row["photo"]
        scope = output / f"rank-{row['rank']:02d}"
        inputs = scope / "inputs"
        inputs.mkdir(parents=True, mode=0o700)
        association = {"provider": "mapillary", "candidate_id": row["candidate_id"],
                       "image_id": photo["image_id"], "image_sha256": photo["sha256"],
                       "sequence_id": photo["sequence_id"], "orientation_comparable": False}
        fixture = {"request": {}, "claims": {"claims": claims}, "associations": [association]}
        fixture["fixture_id"] = f"interactive-v4-{digest(fixture)}"
        review = {"fixture_id": fixture["fixture_id"], "review_status": "complete",
                  "records": [{"claim": claim, "decision": "approved", "reason": "Evidencia literal ligada al turno."}
                              for claim in claims]}
        for name, payload in (("fixture.json", fixture), ("review.json", review),
                              ("assets.json", {"assets": [{**photo, "logical_path": "photo.jpg"}]})):
            publish(inputs / name, native_bytes(payload))
        shutil.copyfile(photo_path, inputs / "photo.jpg")
        shutil.copyfile(joint / "inputs/quality-policy.json", inputs / "quality-policy.json")
        input_dirs.append(inputs)
        output_dirs.append(scope)
    tensors, timing = run_joint(input_dirs, checkpoint, output_dirs, runtime, trace)
    comparisons = []
    for (row, _, expected), scope in zip(items, output_dirs, strict=True):
        path = scope / "run.json"
        native = read(path)
        seen = {record["claim_id"]: record for record in expected["records"]}
        cpu_claims = [seen[claim["claim_id"]] for claim in claims]
        comparisons.append({"rank": row["rank"], "run_sha256": file_digest(path.read_bytes()),
                            **compare_result(native, expected["gate"], cpu_claims)})
    return dict(tensors=tensors, cuda_weight_allocator_delta=0, cpu_reference_sha256=key,
                excluded_ranks=excluded, views=comparisons, forwards=None,
                generations=sum(view["generations"] for view in comparisons),
                gate_equal=all(view["gate_equal"] for view in comparisons),
                claims_equal=all(view["claims_equal"] for view in comparisons), **timing)
