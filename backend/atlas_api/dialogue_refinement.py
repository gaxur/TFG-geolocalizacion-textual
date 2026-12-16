"""Adaptadores de refinamiento sobre el único handoff del catálogo ampliado."""
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import re
from time import monotonic

from jsonschema import Draft202012Validator

from src.tfg_phase0.compact_osm_extraction import COMPACT_PROMPT_VERSION
from src.tfg_phase0.dialogue_osm_extraction import prepare_extraction
from src.tfg_phase0.dialogue_visual_refinement import (
    combine_visual_refinement, prepare_visual_refinement, visual_geometry_admissible,
)
from src.tfg_phase0.expansion_f3 import load_expansion_f3_inputs
from src.tfg_phase0.expansion_profile import read
from src.tfg_phase0.f5_geographic_extraction import canonical_bytes, validation_result
from src.tfg_phase0 import f53_budgeted_contract as bounded
from src.tfg_phase0.f53_closure_evidence import (
    PROMPT_RULES, PROMPT_VERSION as CLOSURE_PROMPT_VERSION, STRUCTURED_PROMPT_VERSION,
    closure_issues, polarity_scopes, structured_prompt, structured_schema,
)
from src.tfg_phase0.f53_literal_grounding import ground_compact_subject_quotes
from src.tfg_phase0.hybrid_osm_extraction import finalize_hybrid_extraction
from src.tfg_phase0.osm_candidate_scoring import CandidateScore, Contribution, EvidenceWeight, ScoringPolicy, score_verification
from src.tfg_phase0.osm_f53_adapter import observations_text
from src.tfg_phase0.osm_geometry_verifier import (
    CandidateVerification, Claim, Evidence, OSMGeometryVerifier, RefinementResult, VerificationResult, VLMInput,
)
from src.tfg_phase0.private_photo_exclusion import excludes_photo
from src.tfg_phase0.refinement_pipeline import OptionalStage
from src.tfg_phase0.visual_claims_material_candidate import explicit_visual_objects, grounded_visual_details
from src.tfg_phase0.visual_reranking import compile_atomic_claims_v2, plan_multiview_associations, qualify_visual_verdict

from .dialogue_sessions import atomic
from .dialogue_interactive import digest
from .dialogue_workers import PANEL_SIZE, StageStopped, Terminal
from .settings import ROOT


def refresh_visual_exit(state, diagnostic, inspect_state):
    """Vuelve a consultar Docker si el cgroup desaparece durante el muestreo."""
    local_metrics = ("memory_current", "memory_events", "memory_swap_current", "local_pressure")
    if state["Running"] is not True or all(diagnostic[key] is not None for key in local_metrics):
        return False
    latest = inspect_state()
    if latest["Status"] != "exited" or latest["Pid"] != 0 or latest["Running"] is not False:
        return False
    state.update(latest)
    return True


def prepare_visual_recovery(operations, lease_root, previous, successor):
    """Copia solo la selección fotográfica tras verificar el cierre del gate previo."""
    source = operations / previous["operation_id"]
    pending, = source.glob("*/pending.json")
    packet = pending.parent
    sealed = read(pending)
    expected, plan = sealed["expected"], sealed["plan"]
    native_id, operation_sha = expected["operation_id"], digest(expected)
    inputs = expected["input"]
    if (packet.name != native_id or plan["operation_sha256"] != operation_sha
            or expected["session_id"] != f"dq-iterative-{previous['session_id']}"
            or expected["stage"] != f"E{previous['round']}" or expected["component"] != "qwen3_vl_final"
            or expected["mode"] != "real" or inputs["quality_gate"] is not True
            or inputs["operation_input_sha256"] != previous["input_sha256"]
            or native_id != digest([previous["operation_id"], inputs["fixture_id"], True])):
        raise ValueError("El gate anterior no corresponde a la operación detenida")
    terminal = read(packet / "inbox/terminals" / f"{native_id}.json")
    state = packet / "state" / operation_sha
    decision, verdict = read(state / "decision.json"), read(state / "verdict.json")
    postflight = decision["postflight"]
    release = read(lease_root / f"{operation_sha}.release.json")
    released = release["lease"]
    process = postflight["process"]
    if (terminal != decision["terminal"] or terminal["operation_id"] != native_id or terminal["result"] is not None
            or terminal["status"] != "STOPPED_MEMORY" or verdict["status"] != "STOPPED_MEMORY"
            or [row["metric"] for row in verdict["triggers"]] != ["telemetry_incomplete"]
            or terminal["postflight_sha256"] != digest(postflight) or release["postflight_sha256"] != digest(postflight)
            or release["terminal_sha256"] != digest(terminal)
            or released["operation_sha256"] != operation_sha or released["operation_id"] != native_id
            or postflight["lease_operation_sha256"] != operation_sha
            or release["cgroup_state"] != "removed" or postflight["dq_post_exit"]["cgroup_state"] != "removed"
            or Path("/sys/fs/cgroup", postflight["dq_post_exit"]["cgroup_path"].lstrip("/")).exists()
            or release["execution_id"] != process["execution_id"]
            or postflight["worker_close_verified"] is not True or postflight["resource_release_verified"] is not True
            or postflight["cuda_pids"] != [] or process["exit_code"] != 0 or process["oom_killed"] is not False
            or process["running"] is not False or process["pid"] != 0):
        raise ValueError("El recibo previo no acredita la carrera de cierre y la liberación")

    selection = read(source / "photo-selection.json")
    [(cid, photo)] = selection["photos"].items()
    fixture = read(packet / "inputs/fixture.json")
    [association] = fixture["associations"]
    logical_path = Path(photo["logical_path"])
    if (fixture["fixture_id"] != inputs["fixture_id"] or association["candidate_id"] != cid
            or association["image_id"] != photo["image_id"] or association["image_sha256"] != photo["sha256"]
            or logical_path.name != f"selected-{photo['sha256']}.jpg" or logical_path != Path(logical_path.name)):
        raise ValueError("Selección fotográfica anterior divergente")
    image = (source / logical_path).read_bytes()
    if len(image) != photo["size_bytes"] or sha256(image).hexdigest() != photo["sha256"]:
        raise ValueError("Fotografía anterior divergente")
    destination = operations / successor["operation_id"]
    destination.mkdir(mode=0o700)
    with (destination / logical_path).open("xb") as copy:
        copy.write(image)
    atomic(destination / "photo-selection.json", selection)
    return {"previous_operation_id": previous["operation_id"], "previous_gate_terminal_sha256": digest(terminal),
            "previous_gate_release_sha256": digest(release), "photo_selection_sha256": digest(selection)}


def refinement(handoff):
    fields = dict(handoff["refinement_result"])
    if fields.pop("contract_version") != "refinement_result/v1":
        raise ValueError("Contrato de refinamiento desconocido")
    for key in ("reserve_top_n", "human_answers", "human_questions"):
        fields[key] = tuple(fields[key])
    return RefinementResult(**fields)


def prepare_osm_extraction(source, session_id, *, version=STRUCTURED_PROMPT_VERSION):
    closure_versions = {CLOSURE_PROMPT_VERSION, STRUCTURED_PROMPT_VERSION, *bounded.VERSIONS}
    base_version = COMPACT_PROMPT_VERSION if version in closure_versions else version
    plan = prepare_extraction(source, session_id, compact=True, compact_version=base_version)
    if version in bounded.VERSIONS:
        native_format = bounded.VERSIONS[version]
        text = observations_text(source)
        base = plan["native_schema"]
        schema = bounded.schema_for(base, text, native_format=native_format)
        prompt = bounded.prompt_for(base, text, plan["turns"], native_format=native_format)
        return {**plan, "prompt_version": version, "native_format": native_format,
                "native_base_schema": base, "native_observations": text,
                "prompt": prompt, "prompt_sha256": sha256(prompt.encode()).hexdigest(),
                "native_schema": schema, "native_schema_sha256": sha256(canonical_bytes(schema)).hexdigest()}
    if version == STRUCTURED_PROMPT_VERSION:
        text = observations_text(source)
        scopes = tuple(polarity_scopes(text))
        schema = structured_schema(plan["native_schema"], scopes)
        prompt = structured_prompt(text, plan["turns"], scopes)
        return {**plan, "prompt_version": version, "prompt": prompt, "prompt_sha256": sha256(prompt.encode()).hexdigest(),
                "native_schema": schema, "native_schema_sha256": sha256(canonical_bytes(schema)).hexdigest()}
    if version != CLOSURE_PROMPT_VERSION:
        return plan
    prompt = plan["prompt"].replace("\nIntervalos por turno:", f"\n{PROMPT_RULES}\nIntervalos por turno:", 1)
    if prompt == plan["prompt"]:
        raise ValueError("El prompt base F5.3 carece del límite de instrucciones")
    return {**plan, "prompt_version": version, "prompt": prompt, "prompt_sha256": sha256(prompt.encode()).hexdigest()}


def _literal_admission(source, plan, raw):
    audit = finalize_hybrid_extraction(source, plan, raw, independent_literal=True)
    validation = audit["qwen"]["validation"]
    if not validation["issues"] or {row["code"] for row in validation["issues"]} != {"evidence_not_literal"}:
        return audit
    updated, receipts = ground_compact_subject_quotes(raw, observations_text(source), plan["turns"])
    if not receipts:
        return audit
    grounded = finalize_hybrid_extraction(source, plan, updated, independent_literal=True)
    grounded_validation = grounded["qwen"]["validation"]
    accepted = grounded_validation["semantically_valid"]
    return {**(grounded if accepted else audit), "grounding": {
        "applied": accepted, "original_validation": validation,
        "grounded_validation": grounded_validation, "quotes": receipts,
    }}


def admit_osm_extraction(source, plan, raw):
    version = plan["prompt_version"]
    if version not in {CLOSURE_PROMPT_VERSION, STRUCTURED_PROMPT_VERSION, *bounded.VERSIONS}:
        from src.tfg_phase0.f53_unconfirmed_admission import unconfirmed_observation_issues

        audit = _literal_admission(source, plan, raw)
        qwen = audit["qwen"]
        validation = qwen["validation"]
        if validation["semantically_valid"]:
            issues = unconfirmed_observation_issues(observations_text(source), qwen["evidence"].extraction)
            if issues:
                qwen["validation"] = validation_result(True, False, [*validation["issues"], *issues])
                audit["evidence"] = replace(audit["evidence"], decisions=())
        return audit
    if plan != prepare_osm_extraction(source, plan["session_id"], version=version):
        raise ValueError("Plan de polaridad F5.3 divergente")
    # La revisión reutiliza el esquema, evidencia literal y selectores del formato sellado.
    base = prepare_osm_extraction(source, plan["session_id"], version=COMPACT_PROMPT_VERSION)
    if version in bounded.VERSIONS:
        from jsonschema import ValidationError

        try:
            compact = bounded.to_compact(raw, plan, anchor_ambiguities=True)
        except (ValueError, TypeError, ValidationError) as error:
            code = str(error) if isinstance(error, bounded.OutputError) else "schema_or_syntax"
            audit = finalize_hybrid_extraction(source, base, None, independent_literal=True)
            audit["qwen"]["validation"] = validation_result(False, False, [
                {"code": f"f53_budgeted_{code}", "severity": "error", "message": "Salida nativa F5.3 rechazada."}
            ])
            audit["evidence"] = replace(audit["evidence"], decisions=())
            return audit
        # Los rangos exactos pasan por el mismo control literal y de polaridad.
        audit = finalize_hybrid_extraction(source, base, compact, independent_literal=True)
        qwen = audit["qwen"]
        validation = qwen["validation"]
        if validation["semantically_valid"]:
            issues = closure_issues(observations_text(source), qwen["evidence"].extraction, structured=True)
            if issues:
                qwen["validation"] = validation_result(True, False, [*validation["issues"], *issues])
        if not qwen["validation"]["semantically_valid"]:
            audit["evidence"] = replace(audit["evidence"], decisions=())
        return audit
    audit = _literal_admission(source, base, raw)
    qwen = audit["qwen"]
    validation = qwen["validation"]
    structured = version == STRUCTURED_PROMPT_VERSION
    issues = []
    if structured:
        import json

        try:
            document = json.loads(raw)
        except (ValueError, TypeError):
            document = None
        issues = [{"code": f"f53_native_{error.validator}", "severity": "error", "message": error.json_path}
                  for error in Draft202012Validator(plan["native_schema"]).iter_errors(document)]
        if issues:
            qwen["validation"] = validation_result(False, False, [*validation["issues"], *issues])
    if not issues and validation["semantically_valid"]:
        issues = closure_issues(observations_text(source), qwen["evidence"].extraction, structured=structured)
        if issues:
            qwen["validation"] = validation_result(True, False, [*validation["issues"], *issues])
    if issues:
        audit["evidence"] = replace(audit["evidence"], decisions=())
    return audit


def visual_claims(source):
    observations = (source.original_description, *source.human_answers)
    signed_objects = None
    if any(re.search(r"\b(?:no|sin|nunca|ningun[oa]?|ningún|quizá(?:s)?|tal vez|creo|parece|podría|"
                     r"rectifico|me corrijo|quise decir|en realidad)\b",
                     text, re.IGNORECASE) for text in observations):
        # La mera mención de una entidad en una duda no acredita presencia.
        # Usar solo referentes afirmativos que concuerden con el historial
        # bilingüe admitido. Una corrección o cobertura incompleta bloquea.
        from src.tfg_phase0 import (
            dialogue_text_blocks as blocks, qwen_cartographic_lexicon as lexicon,
            qwen_cartographic_normalization as contextual,
        )

        state = source.reviewed_text_blocks
        if not state:
            return []
        try:
            history, active = blocks._replay(state)
            if (state["original"]["literal"] != source.original_description
                    or tuple(turn["answer"] for turn in history) != source.human_answers
                    or any(event["review"]["update_kind"] != "append" for event in state["events"])):
                return []
            unchanged_turns = {
                row["turn"] for event in state["events"]
                if event["arm"] == "flexible" and event["review"].get("admission") == contextual.ADMISSION
                for row in event["proposal"]["output"]
                if row["turn"] > 0 and not row["units"]
                and (contextual.UNINFORMATIVE_ANSWER.fullmatch(observations[row["turn"]])
                     or contextual.anchored_abstention(source.original_description, history[row["turn"] - 1], active))
            }
            comparison = (observations[0], *(contextual.observer_reply_for_comparison(observations[0], item)
                                             for item in history))
            by_turn = [
                ({}, ()) if turn in unchanged_turns else lexicon._parse((text,), "es")
                for turn, text in enumerate(comparison)
            ]
            accepted, unknown = lexicon._parse(active.values(), "en")
        except (ValueError, KeyError, TypeError, IndexError):
            return []
        if unknown or any(remaining for _, remaining in by_turn):
            return []
        facts = {fact for parsed, _ in by_turn for fact in parsed}
        if facts != set(accepted):
            return []
        unresolved = {fact.arguments[0] for fact in facts if fact.modality != "asserted" or fact.negated}
        signed_objects = [{fact.arguments[0] for fact in parsed if fact.predicate in {"existence", "visibility"}
                           and fact.modality == "asserted" and not fact.negated} - unresolved
                          for parsed, _ in by_turn]
        for objects, (parsed, _) in zip(signed_objects, by_turn, strict=True):
            if "balcony" not in unresolved and any(
                fact.predicate == "visible_balcony_railings" and fact.modality == "asserted" and not fact.negated
                for fact in parsed
            ):
                objects.add("balcony")
    reviewed = {}
    for turn, text in enumerate(observations):
        plan = compile_atomic_claims_v2(text, proper_toponyms=tuple(re.findall(r"«([^»]+)»", text)))
        additions = tuple(explicit_visual_objects(text))
        for claim in (*plan["claims"], *additions):
            if claim["kind"] not in {"object_presence", "visible_text"}:
                continue
            if (signed_objects is not None and (claim["kind"] != "object_presence"
                    or claim["value"]["object_type"] not in signed_objects[turn])):
                continue
            key = (claim["kind"], claim["evidence"]["text"].casefold())
            reviewed.setdefault(key, {"claim": claim, "source_turn": turn,
                                      "review_ref": ("affirmative-visual-objects-v1" if claim in additions
                                                     else plan["extractor"]["version"])})
    return list(reviewed.values())


class ExpansionRefinement:
    def __init__(self, profile, operations, inference, acquisition, *, max_visual_views=1,
                 max_visual_claims=4, allow_network=True, joint_visual_worker=False):
        if not 1 <= max_visual_views <= PANEL_SIZE or not 1 <= max_visual_claims <= 4:
            raise ValueError("El presupuesto provisional de VLM está fuera del perfil")
        self.profile = profile
        self.operations = operations
        self.inference = inference
        self.acquisition = acquisition
        self.photo_exclusions = getattr(acquisition, "exclusions", None)
        self.max_visual_views = max_visual_views
        self.max_visual_claims = max_visual_claims
        self.allow_network = allow_network
        self.joint_visual_worker = joint_visual_worker
        self.cuda_visual_batch = getattr(inference, "cuda_visual_batch", None)

    def run(self, operation, payload, cancelled):
        directory = self.operations / operation["operation_id"]
        directory.mkdir(mode=0o700, exist_ok=True)
        started = monotonic()
        try:
            if cancelled.is_set():
                raise StageStopped("CANCELLED")
            stage = self.osm if operation["stage"] == "osm" else self.vlm
            result, telemetry = stage(operation, payload, directory, cancelled)
        except StageStopped as error:
            return Terminal(**operation, status=error.code,
                            released=error.code not in {"RELEASE_UNVERIFIED", "INVALID_TERMINAL"},
                            reason=str(error))
        return Terminal(**operation, status="SUCCEEDED", released=True, result=asdict(result),
                        telemetry={**telemetry, "stage_wall_seconds": monotonic() - started})

    def verification(self, source, claims, cancelled):
        ranking = source.last_valid_ranking["results"]
        original = tuple(row["candidate_id"] for row in ranking)
        neutral = VerificationResult(source, "expanded-regional",
            tuple(CandidateVerification(row["candidate_id"], row["cosine_similarity"], None, ())
                  for row in ranking[:len(source.reserve_top_n)]),
            original, self.profile.area["catalog_identity"]["catalog_manifest_sha256"], "neutral")
        if not claims:
            return neutral
        verified = {}
        parks = getattr(self, "park_exports", None)
        if parks is not None and parks.keys() != self.profile.manifests.keys():
            raise ValueError("El suplemento de parques debe cubrir todas las regiones")
        seed_directory = getattr(self.profile, "seed_directory", None)
        seed_options = {} if seed_directory is None else {"seed_directory": seed_directory}
        for region, files in self.profile.manifests.items():
            if cancelled.is_set():
                raise StageStopped("CANCELLED")
            ids = tuple(cid for cid in source.reserve_top_n if self.profile.candidate_regions[cid] == region)
            if not ids:
                continue
            inputs = load_expansion_f3_inputs(
                self.profile.catalog.parent.parent, files["f2"].parent,
                ROOT / "data/raw/osm/f4_sources/madrid-geofabrik-20261014",
                ROOT / "third_party/osm-polygon-features/v0.9.2/polygon-features.json", region=region, **seed_options,
            )
            options = {"park_export": parks[region]} if parks is not None else {}
            verifier = OSMGeometryVerifier.from_f3_inputs(inputs, **options)
            regional = verifier.verify_catalog(replace(source, reserve_top_n=ids), claims, inputs.catalog)
            verified.update((row.candidate_id, row) for row in regional.candidates)
        geometry = "regional-f3-epsg25830"
        if parks is not None:
            geometry += "+complete-parks-" + digest({region: export[1] for region, export in parks.items()})
        return replace(neutral, candidates=tuple(verified[cid] for cid in source.reserve_top_n),
                       geometry_policy=geometry)

    def osm(self, operation, payload, directory, cancelled):
        handoff = payload["handoff"]
        source = refinement(handoff)
        if handoff.get("provenance", {}).get("refinement_text_policy"):
            from .dialogue_literal_refinement import POLICY, score_literal_osm
            if handoff["provenance"]["refinement_text_policy"] == POLICY:
                # Cada operación conserva su propio vínculo cartográfico.
                from copy import copy
                local = copy(self)
                local.park_exports = self.profile.madrid_park_exports()
                return score_literal_osm(local, source, operation, directory, cancelled)
        if getattr(self.inference, "conditioned_f53", False):
            return self.conditioned_osm(operation, handoff, source, directory, cancelled)
        pending = directory / "pending.json"
        version = read(pending)["expected"]["input"]["prompt_version"] if pending.is_file() else STRUCTURED_PROMPT_VERSION
        plan = prepare_osm_extraction(source, operation["session_id"], version=version)
        started = monotonic()
        raw, telemetry = self.inference.extract(operation, handoff, plan, directory, cancelled)
        extraction_seconds = monotonic() - started
        audit = admit_osm_extraction(source, plan, raw)
        if version in {CLOSURE_PROMPT_VERSION, STRUCTURED_PROMPT_VERSION, *bounded.VERSIONS}:
            validation = audit["qwen"]["validation"]
            atomic(directory / "extraction-admission.json", {
                "prompt_sha256": plan["prompt_sha256"], "validation": validation,
                "grounding": audit.get("grounding"), "native_diagnostics": audit["qwen"].get("native_diagnostics", []),
            })
            if not validation["semantically_valid"]:
                raise StageStopped("INVALID_F53_EVIDENCE", ", ".join(row["code"] for row in validation["issues"]))
        decisions = audit["evidence"].decisions
        claims = tuple(row.claim for row in decisions if row.status == "eligible")
        started = monotonic()
        verified, policy, scored = self.score_osm(source, claims, cancelled)
        scores = {row.candidate_id: asdict(row) for row in scored.candidate_scores}
        reserve = set(source.reserve_top_n)
        order = tuple(cid for cid in scored.candidate_order if cid in reserve)
        evidence = {"extraction_plan": {"prompt_version": plan["prompt_version"], "prompt_sha256": plan["prompt_sha256"],
                                        "native_schema_sha256": plan["native_schema_sha256"]},
                    "validation": audit["qwen"]["validation"],
                    "qwen_raw_output": raw,
                    **({"evidence_grounding": audit["grounding"]} if "grounding" in audit else {}),
                    "deterministic_validation": audit["deterministic_validation"],
                    "equivalent_sources": audit["equivalent_sources"],
                    "native_diagnostics": audit["qwen"].get("native_diagnostics", []),
                    "deterministic_provenance": audit["deterministic_provenance"],
                    "decisions": [asdict(row) for row in decisions], "policy": asdict(policy),
                    "candidates": [asdict(row) for row in verified.candidates]}
        fallback = audit["fallback"] or scored.fallback_reason
        if raw is None and not claims:
            fallback = "extraction_worker_failed"
        return OptionalStage(order, scores, evidence, fallback), {
            **telemetry, "extraction_wall_seconds": extraction_seconds,
            "geometry_and_scoring_seconds": monotonic() - started,
        }

    def score_osm(self, source, claims, cancelled):
        verified = self.verification(source, claims, cancelled)
        policy = ScoringPolicy("osm-positive-provisional",
                               {claim.claim_id: EvidenceWeight(1.0) for claim in claims if claim.relation == "inside"},
                               0.1, minimum_coverage=0.5, mode="positive")
        return verified, policy, score_verification(verified, policy)

    def conditioned_osm(self, operation, handoff, source, directory, cancelled):
        from . import dialogue_refinement_selector_candidate as selector
        from .dialogue_refinement_conditioned import admit_conditioned_extraction
        from src.tfg_phase0.f53_selector_contract import selection_input

        started = monotonic()
        session_id = operation["session_id"]
        report = admit_conditioned_extraction(source, session_id)
        calls, telemetry = 0, {}
        if report["status"] == "selection_required":
            if not getattr(self.inference, "f53_selector_runtime", None):
                raise StageStopped("F53_SELECTION_UNVERIFIED", "El menú requiere su calificación independiente.")
            contextual = True
            prepared = selector.prepare(source, session_id, contextual=contextual)
            pending = directory / "pending.json"
            if pending.is_file():
                sealed_selection = read(pending)["expected"]["input"]["selection_sha256"]
                if sealed_selection != prepared["selection"]["sha256"]:
                    contextual = False
                    prepared = selector.prepare(source, session_id, contextual=contextual)
                    if sealed_selection != prepared["selection"]["sha256"]:
                        raise StageStopped("INVALID_F53_EVIDENCE", "El menú persistido no coincide con su entrada.")
            inputs = selection_input(prepared)
            raw, telemetry = self.inference.extract(operation, handoff, inputs, directory, cancelled)
            if raw is None:
                raise StageStopped("INVALID_F53_EVIDENCE", "El selector no devolvió un resultado liberado.")
            calls = 1
            report = selector.admit(source, session_id, answer=raw, selection_sha256=inputs["selection_sha256"],
                                    contextual=contextual)
        if report["status"] not in {"admitted", "coverage_blocked"}:
            raise StageStopped("INVALID_F53_EVIDENCE", report["status"])
        extraction_seconds = monotonic() - started
        claims = tuple(row.claim for row in report["decisions"] if row.status == "eligible")
        started = monotonic()
        verified, policy, scored = self.score_osm(source, claims, cancelled)
        evidence = {"f53_status": report["status"], "coverage": report["coverage"],
                    "coverage_accredited": report["coverage_accredited"],
                    "selection_sha256": report["selection_sha256"], "policy": asdict(policy),
                    **({"selection_vetoes": report["selection_vetoes"]} if report.get("selection_vetoes") else {}),
                    "decisions": [asdict(row) for row in report["decisions"]],
                    "candidates": [asdict(row) for row in verified.candidates]}
        atomic(directory / "extraction-admission.json", evidence)
        reserve = set(source.reserve_top_n)
        order = tuple(cid for cid in scored.candidate_order if cid in reserve)
        scores = {row.candidate_id: asdict(row) for row in scored.candidate_scores}
        fallback = ("f53_coverage_blocked" if report["status"] == "coverage_blocked" else scored.fallback_reason)
        return OptionalStage(order, scores, evidence, fallback), {
            **telemetry, "f53_model_calls": calls, "extraction_wall_seconds": extraction_seconds,
            "geometry_and_scoring_seconds": monotonic() - started,
        }

    def vlm(self, operation, payload, directory, cancelled):
        handoff, osm = payload["handoff"], payload["osm"]
        source = refinement(handoff)
        verified = self.verification(source, (), cancelled)
        if osm is None:
            scored = score_verification(verified, ScoringPolicy("osm-disabled", {}, 0))
            order, scores, fallback = source.reserve_top_n, scored.candidate_scores, scored.fallback_reason
        else:
            order, fallback = tuple(osm["candidate_order"]), osm["fallback"]
            scores = tuple(CandidateScore(**{**row,
                "contributions": tuple(Contribution(**item) for item in row["contributions"]),
            }) for row in osm["scores"].values())
            previous = {row["candidate_id"]: row["evidence"] for row in osm["evidence"]["candidates"]}
            verified = replace(verified, candidates=tuple(replace(row, evidence=tuple(
                Evidence(Claim(**item["claim"]), item["status"], item["reason"], item["scope"], tuple(item["limitations"]))
                for item in previous[row.candidate_id]
            )) for row in verified.candidates))
        visual_profile = "gb10_ats_joint" if self.cuda_visual_batch else "cpu-bf16-provisional"
        visual = VLMInput(verified, visual_profile, {}, osm_candidate_order=order,
                          osm_candidate_scores=scores, osm_fallback_reason=fallback,
                          cartographic_provenance=handoff["provenance"]["catalog_identity"],
                          dialogue_provenance=handoff["provenance"])
        reviewed = visual_claims(source)
        details = grounded_visual_details(source, reviewed)
        plan = prepare_visual_refinement(visual, reviewed,
                                         ground_compound_claims=bool(self.cuda_visual_batch))
        deferred_ids = {item["claim_id"] for item in plan["claims"][self.max_visual_claims:]}
        reviewed = [item for item in reviewed if item["claim"]["claim_id"] not in deferred_ids]
        report, qualified, receipts = {}, {}, {}
        view_timing = {"photo_selection_seconds": 0.0, "geometry_filter_seconds": 0.0,
                       "quality_or_joint_worker_seconds": 0.0, "selection_reused": False}
        joint_records, joint_workers = {}, []
        joint_claims = [claim for claim in plan["claims"][:self.max_visual_claims]
                        if not claim["requires_orientation"]]

        def assess(stage, cid, photo, path, cancellation):
            response, receipt = self.inference.gate_and_claims(
                stage, cid, photo, joint_claims, path, cancellation,
            )
            joint_workers.append(receipt)
            if response is None:
                return None, receipt
            for record in response["records"]:
                joint_records[(photo["sha256"], record["claim_id"])] = record
            return response["record"], receipt

        if plan["claims"] and self.acquisition is not None:
            joint_assessment = assess if joint_claims and not self.cuda_visual_batch and self.joint_visual_mode(directory) else None

            def assess_batch(views):
                if not joint_claims:
                    return {}
                responses, receipt = self.cuda_visual_batch(operation, views, joint_claims, directory, cancelled,
                                                             handoff_sha256=digest(handoff))
                joint_workers.append(receipt)
                for cid, response in responses.items():
                    for record in response["records"]:
                        joint_records[(views[cid]["sha256"], record["claim_id"])] = record
                reference = {key: value for key, value in receipt.items()
                             if key in {"status", "operation_sha256", "terminal_sha256", "release_sha256"}}
                return {cid: {**reference, "assessment": responses.get(cid, {}).get("record")} for cid in views}

            qualified, report, receipts, view_timing = self.qualified_views(
                operation, source, directory, cancelled, assess=joint_assessment,
                assess_batch=assess_batch if self.cuda_visual_batch else None,
                candidate_order=order,
            )
            visual = replace(visual, mapillary_evidence_by_candidate=qualified)
        if deferred_ids or qualified:
            plan = prepare_visual_refinement(visual, reviewed,
                                             ground_compound_claims=bool(self.cuda_visual_batch))

        reused, remaining = {}, []
        for task in plan["physical"]["tasks"]:
            claim_id = task["claim"]["claim_id"]
            record = joint_records.get((task["image_sha256"], claim_id))
            if record is None or task["policy_unverifiable"]:
                remaining.append(task)
                continue
            reused[task["task_id"]] = {
                **record, "source": ("supervised_joint_cuda_bf16" if self.cuda_visual_batch else
                                     "supervised_joint_cpu_bf16"), "physical_task_id": task["task_id"],
                "image_id": task["image_sha256"], "atomic_claim_id": claim_id,
            }
        started = monotonic()
        if self.cuda_visual_batch:
            results = {**reused, **{task["task_id"]: {
                "status": "failed", "verdict": "unverifiable", "source": "supervised_joint_cuda_bf16",
                "physical_task_id": task["task_id"], "image_id": task["image_sha256"],
                "atomic_claim_id": task["claim"]["claim_id"],
            } for task in remaining}}
            telemetry = {"visual_workers": []}
        elif reused:
            pending = {**plan, "physical": {**plan["physical"], "tasks": remaining}}
            results, telemetry = self.inference.verdicts(operation, pending, directory, cancelled)
            results.update(reused)
        else:
            results, telemetry = self.inference.verdicts(operation, plan, directory, cancelled)
        verdict_seconds = monotonic() - started
        if joint_workers:
            telemetry["visual_workers"] = [*joint_workers, *telemetry["visual_workers"]]
            if len(telemetry["visual_workers"]) == 1 and joint_workers[0].get("protected_dispatch"):
                telemetry.update({key: joint_workers[0][key]
                                  for key in ("supervisor_terminal", "pgx_authority_sha256")})
        started = monotonic()
        qualified_results = {
            task["task_id"]: qualify_visual_verdict(task["claim"], results[task["task_id"]])
            for task in plan["physical"]["tasks"]
        }
        outcome = combine_visual_refinement(
            visual, plan, qualified_results, beta_visual=0.1, require_distinctive_evidence=True,
        )
        reranking_seconds = monotonic() - started
        fallback = outcome["fallback"]
        if fallback and not plan["claims"]:
            fallback = "no_admitted_visual_claim"
        elif fallback and not qualified:
            fallback = "no_quality_admitted_view"
        return OptionalStage(outcome["vlm_order"], outcome["scores"], {
            "photography": report, "quality": receipts, "results": outcome["visual_results"],
            "physical_results": qualified_results, "plan": plan, "deferred_claim_ids": sorted(deferred_ids),
            "grounded_text_details": details,
            "generic_support_suppressed": outcome["generic_support_suppressed"],
        }, fallback), {**telemetry, "visual_timing": {**view_timing,
                       "remaining_verdicts_wall_seconds": verdict_seconds,
                       "reranking_seconds": reranking_seconds}}

    def joint_visual_mode(self, directory):
        receipt = directory / "visual-worker-mode.json"
        if receipt.is_file():
            return read(receipt)["gate_and_claims"]
        if not self.joint_visual_worker:
            return False
        # Una operación anterior conserva el modo con el que selló su primer worker.
        combined = not any(directory.glob("*/pending.json"))
        atomic(receipt, {"gate_and_claims": combined})
        return combined

    def qualified_views(self, operation, source, directory, cancelled, *, assess=None, assess_batch=None,
                        candidate_order=None):
        if assess is None and assess_batch is None:
            assess = self.inference.quality
        if hasattr(self.inference, "visual_profile"):
            profile = self.inference.visual_profile
            mode = directory / "visual-device.json"
            if mode.is_file():
                if read(mode) != {"profile": profile}:
                    raise StageStopped("VISUAL_PROFILE_MISMATCH")
            elif profile != "cpu" and any(directory.glob("*/pending.json")):
                raise StageStopped("VISUAL_PROFILE_MISMATCH")
            else:
                atomic(mode, {"profile": profile})
        reference = operation["operation_id"]
        selection_file = directory / "photo-selection.json"
        started = monotonic()
        selection_reused = selection_file.is_file()
        ranking = source.last_valid_ranking["results"]
        rows_by_id = {row["candidate_id"]: row for row in ranking}
        if selection_reused:
            saved = read(selection_file)
        else:
            order = candidate_order if candidate_order is not None else tuple(
                row["candidate_id"] for row in ranking[:PANEL_SIZE]
            )
            rows = [{"candidate_id": cid, "rank": position,
                     "lat": rows_by_id[cid]["latitude"], "lon": rows_by_id[cid]["longitude"]}
                    for position, cid in enumerate(order, 1)]
            try:
                selected, report = self.acquisition.acquire(rows, reference=reference, cancelled=cancelled,
                                                            allow_network=self.allow_network,
                                                            refinement=candidate_order is not None)
                options = sorted(selected.values(), key=lambda row: (
                    row["classification"] != "camera_inside_candidate", row["surface_distance_m"],
                    row["rank"], row["global_record_id"],
                ))
                photos = {}
                for row in options[:self.max_visual_views]:
                    image_id = row["global_record_id"]
                    raw = Path(row["path"]).read_bytes()
                    image_sha = sha256(raw).hexdigest()
                    path = directory / f"selected-{image_sha}.jpg"
                    path.write_bytes(raw)
                    photos[row["candidate_id"]] = {
                        **row["provenance"], "status": "reused", "image_id": image_id, "logical_path": path.name,
                        "sha256": image_sha, "size_bytes": len(raw),
                        "classification": row["classification"], "orientation_comparable": False,
                        "overlap_decision": "retain", "overlap_policy": "unique-content-and-unambiguous-pose",
                    }
                saved = {"photos": photos, "report": report}
                atomic(selection_file, saved)
            except InterruptedError as error:
                raise StageStopped("CANCELLED") from error
            finally:
                self.acquisition.cache.release(reference)
        selection_seconds = monotonic() - started
        candidates = {cid: rows_by_id[cid] for cid in saved["photos"]}
        if candidate_order is not None and candidates.keys() - set(candidate_order):
            raise StageStopped("INVALID_TERMINAL", "La selección visual contiene un candidato fuera de la reserva")
        qualified, receipts = {}, {}
        admissible_views = {}
        geometry_seconds = worker_seconds = 0.0
        for cid, photo in saved["photos"].items():
            if cancelled.is_set():
                raise StageStopped("CANCELLED")
            if self.photo_exclusions:
                raw = (directory / photo["logical_path"]).read_bytes()
                if sha256(raw).hexdigest() != photo["sha256"]:
                    raise StageStopped("INVALID_TERMINAL", "Fotografía persistida divergente")
                if excludes_photo(self.photo_exclusions, photo, image_id=photo["image_id"],
                                  sequence_id=photo.get("sequence_id"), content=raw):
                    receipts[cid] = {"status": "SKIPPED_PRIVATE_EXCLUSION", "assessment": None}
                    continue
            # Apply the same attachment rules as the downstream plan to the
            # already selected views, including persisted recovery selections.
            started = monotonic()
            admissible = (visual_geometry_admissible(photo)
                          and bool(plan_multiview_associations([candidates[cid]], [photo])["associations"]))
            geometry_seconds += monotonic() - started
            if not admissible:
                receipts[cid] = {"status": "SKIPPED_GEOMETRY", "assessment": None}
                continue
            admissible_views[cid] = photo
            if assess_batch is not None:
                continue
            started = monotonic()
            record, receipt = assess(operation, cid, photo, directory, cancelled)
            worker_seconds += monotonic() - started
            receipts[cid] = {**receipt, "assessment": record}
            if record is not None and record["quality_decision"] == "ACCEPT":
                qualified[cid] = ({**photo, "quality_decision": "ACCEPT"},)
        if assess_batch is not None and admissible_views:
            started = monotonic()
            evaluated = assess_batch(admissible_views)
            worker_seconds = monotonic() - started
            for cid, receipt in evaluated.items():
                receipts[cid] = receipt
                record = receipt["assessment"]
                if record is not None and record["quality_decision"] == "ACCEPT":
                    qualified[cid] = ({**admissible_views[cid], "quality_decision": "ACCEPT"},)
        return qualified, saved["report"], receipts, {
            "photo_selection_seconds": selection_seconds, "selection_reused": selection_reused,
            "geometry_filter_seconds": geometry_seconds, "quality_or_joint_worker_seconds": worker_seconds,
        }
