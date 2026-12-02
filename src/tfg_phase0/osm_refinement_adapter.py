"""Offline assembly of reviewed claims, cartography, reranking and the visual handoff."""

from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import platform
from typing import Any, Mapping

from .f3_geometry import geometry_software_versions
from .f3_identity import build_f3_identity, f3_dataset_id, generator_source_sha256
from .f3_inputs import VerifiedF3Inputs
from .f4_preflight import load_verified_selection
from .f4_validation import sha256_bytes, validate_embedding_manifest, validate_visual_manifest
from .osm_candidate_scoring import ScoredVerification, ScoringPolicy, score_verification
from .osm_f53_adapter import PreparedEvidence, evidence_context_sha256, prepare_literal_evidence
from .osm_geometry_verifier import OSMGeometryVerifier, RefinementResult, STAGES, VLMInput


@dataclass(frozen=True)
class CartographicProvenance:
    gallery_id: str
    f1_manifest_id: str
    f1_manifest_sha256: str
    f2_snapshot_id: str
    f2_raw_sha256: str
    f2_acquired_at_utc: str
    f3_dataset_id: str
    f3_identity: Mapping[str, Any]
    f4_visual_manifest_id: str
    f4_visual_manifest_sha256: str
    f4_embedding_manifest_id: str
    f4_embedding_manifest_sha256: str
    f4_source_id: str
    f4_source_sha256: str
    f4_source_provenance_sha256: str
    pmtiles_sha256: str | None
    pmtiles_provenance_sha256: str | None


def load_cartographic_provenance(
    inputs: VerifiedF3Inputs, *, gallery_id: str, selection_path: Path,
    visual_manifest_path: Path, embedding_manifest_path: Path,
    pmtiles_provenance_path: Path | None = None,
) -> CartographicProvenance:
    """Validate metadata and lineage using only the manifests and F3 input identities."""
    selection, selection_sha256 = load_verified_selection(selection_path, inputs.catalog)
    visual_raw = visual_manifest_path.read_bytes()
    visual = json.loads(visual_raw)
    validate_visual_manifest(visual, inputs.catalog, selection=selection, selection_sha256=selection_sha256)
    visual_sha256 = sha256_bytes(visual_raw)
    embedding_raw = embedding_manifest_path.read_bytes()
    embedding = json.loads(embedding_raw)
    validate_embedding_manifest(embedding, visual)
    if embedding["visual_dataset"]["manifest_sha256"] != visual_sha256:
        raise ValueError("F4 embedding manifest references a different visual manifest hash")

    f4_source = visual["source"]
    pmtiles_sha256 = pmtiles_provenance_sha256 = None
    if pmtiles_provenance_path is not None:
        pmtiles_raw = pmtiles_provenance_path.read_bytes()
        pmtiles = json.loads(pmtiles_raw)
        source = pmtiles["source"]
        if (source["source_id"] != f4_source["source_id"]
                or source["source_pbf_sha256"] != f4_source["data_sha256"]
                or source["source_provenance_sha256"] != f4_source["provenance_sha256"]):
            raise ValueError("PMTiles and CT2L manifests reference different F4 sources")
        pmtiles_sha256 = pmtiles["pmtiles"]["sha256"]
        if len(pmtiles_sha256) != 64 or any(c not in "0123456789abcdef" for c in pmtiles_sha256):
            raise ValueError("invalid PMTiles archive hash")
        pmtiles_provenance_sha256 = sha256_bytes(pmtiles_raw)

    root = Path(__file__).resolve().parents[2]
    f3_identity = build_f3_identity(
        inputs, generator_hash=generator_source_sha256(root),
        transform_hash=sha256_bytes(Path(__file__).with_name("crs.py").read_bytes()),
        python_version=platform.python_version(), **geometry_software_versions(),
    )
    return CartographicProvenance(
        gallery_id, inputs.catalog.manifest_id, inputs.catalog.sha256,
        inputs.snapshot.osm_snapshot_id, inputs.snapshot.raw_sha256,
        inputs.snapshot.provenance["acquired_at_utc"], f3_dataset_id(f3_identity), f3_identity,
        visual["visual_dataset_id"], visual_sha256, embedding["embedding_dataset_id"],
        sha256_bytes(embedding_raw), f4_source["source_id"], f4_source["data_sha256"],
        f4_source["provenance_sha256"], pmtiles_sha256, pmtiles_provenance_sha256,
    )


@dataclass(frozen=True)
class OSMRefinement:
    evidence: PreparedEvidence
    cartography: CartographicProvenance
    scored: ScoredVerification
    dialogue_provenance: Mapping[str, Any] | None = None

    def to_vlm_input(
        self, visual_policy_ref: str,
        mapillary_by_candidate: Mapping[str, tuple[Mapping[str, Any], ...]],
    ) -> VLMInput:
        reserve = set(self.scored.verification.refinement_result.reserve_top_n)
        if mapillary_by_candidate.keys() - reserve:
            raise ValueError("Mapillary evidence includes candidates outside the persistent reserve")
        result = self.scored.to_vlm_input(visual_policy_ref, mapillary_by_candidate)
        order = tuple(candidate_id for candidate_id in self.scored.candidate_order if candidate_id in reserve)
        if len(order) != len(reserve) or set(order) != reserve:
            raise ValueError("OSM order must preserve the complete reserve")
        return replace(result, osm_candidate_order=order, cartographic_provenance=asdict(self.cartography),
                       dialogue_provenance=self.dialogue_provenance)


class OSMRefinementAdapter:
    """Reuse one F3 index across finished dialogue sessions."""

    def __init__(self, inputs: VerifiedF3Inputs, cartography: CartographicProvenance):
        if (cartography.f1_manifest_id != inputs.catalog.manifest_id
                or cartography.f1_manifest_sha256 != inputs.catalog.sha256
                or cartography.f2_snapshot_id != inputs.snapshot.osm_snapshot_id
                or cartography.f2_raw_sha256 != inputs.snapshot.raw_sha256
                or cartography.f3_identity["rules"]["sha256"] != inputs.rules.sha256
                or cartography.f3_identity["config"]["canonical_sha256"] != inputs.config_effective_sha256
                or cartography.f3_dataset_id != f3_dataset_id(cartography.f3_identity)):
            raise ValueError("cartographic lineage does not match the verified F3 inputs")
        self._verifier = OSMGeometryVerifier.from_f3_inputs(inputs)
        self._catalog = inputs.catalog
        self._candidate_ids = frozenset(item.candidate_id for item in inputs.catalog.candidates)
        self._cartography = cartography

    def prepare_dialogue_handoff(self, handoff: Mapping[str, Any]) -> RefinementResult:
        """Bind a projected MVP closure to the same catalogue and verified F4 manifests."""
        document = dict(handoff["refinement_result"])
        if document.pop("contract_version", None) != "refinement_result/v1":
            raise ValueError("unsupported dialogue refinement contract")
        for key in ("reserve_top_n", "human_answers", "human_questions"):
            document[key] = tuple(document[key])
        refinement = RefinementResult(**document)
        provenance = handoff["provenance"]
        cartography = self._cartography
        required = {
            "gallery_id": cartography.gallery_id,
            "catalog_size": len(self._candidate_ids),
            "reserve_size": 50,
            "catalog_manifest_id": cartography.f1_manifest_id,
            "catalog_sha256": cartography.f1_manifest_sha256,
            "visual_dataset_id": cartography.f4_visual_manifest_id,
            "visual_sha256": cartography.f4_visual_manifest_sha256,
            "embedding_dataset_id": cartography.f4_embedding_manifest_id,
            "embedding_sha256": cartography.f4_embedding_manifest_sha256,
        }
        if any(provenance.get(key) != value for key, value in required.items()):
            raise ValueError("dialogue handoff provenance does not match verified cartography")
        for ranking in (refinement.original_ct2l_ranking, refinement.last_valid_ranking):
            if (ranking is None or len(ranking["results"]) != required["catalog_size"]
                    or {row["candidate_id"] for row in ranking["results"]} != self._candidate_ids
                    or ranking["gallery_id"] != cartography.gallery_id
                    or ranking["visual_dataset_id"] != cartography.f4_visual_manifest_id
                    or ranking["embedding_dataset_id"] != cartography.f4_embedding_manifest_id):
                raise ValueError("dialogue handoff requires exhaustive rankings on the verified gallery")
        reserve_size = required["reserve_size"]
        if (len(refinement.reserve_top_n) != reserve_size
                or refinement.reserve_top_n != tuple(row["candidate_id"] for row in
                                                     refinement.last_valid_ranking["results"][:reserve_size])):
            raise ValueError("dialogue handoff must carry the final CT2L Top-50 in order")
        return refinement

    def refine_dialogue_handoff(
        self, handoff: Mapping[str, Any], policy: ScoringPolicy, *, evidence: PreparedEvidence | None = None,
    ) -> OSMRefinement:
        refinement = self.prepare_dialogue_handoff(handoff)
        if evidence is None:
            evidence = prepare_literal_evidence(refinement)
        return replace(self.refine(refinement, evidence, policy), dialogue_provenance=dict(handoff["provenance"]))

    def refine(
        self, refinement: RefinementResult, evidence: PreparedEvidence, policy: ScoringPolicy,
    ) -> OSMRefinement:
        if (refinement.final_stage not in STAGES
                or len(refinement.human_answers) != STAGES.index(refinement.final_stage)):
            raise ValueError("refinement must describe a complete E0–E3 session")
        if evidence.context_sha256 != evidence_context_sha256(refinement):
            raise ValueError("evidence was prepared for a different dialogue context")
        if set(refinement.reserve_top_n) - self._candidate_ids:
            raise ValueError("persistent reserve contains IDs outside the F1 catalogue")
        for ranking in (refinement.original_ct2l_ranking, refinement.last_valid_ranking):
            if ranking is None:
                continue
            if ranking["gallery_id"] != self._cartography.gallery_id:
                raise ValueError("ranking gallery does not match cartographic lineage")
            if ranking.get("embedding_dataset_id", self._cartography.f4_embedding_manifest_id) != self._cartography.f4_embedding_manifest_id:
                raise ValueError("ranking identifies a different CT2L embedding manifest")
            if {row["candidate_id"] for row in ranking["results"]} - self._candidate_ids:
                raise ValueError("ranking contains IDs outside the F1 catalogue")

        result = self._verifier.verify_catalog(refinement, evidence.claims, self._catalog)
        return OSMRefinement(evidence, self._cartography, score_verification(result, policy))
