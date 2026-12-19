#!/usr/bin/env python3
"""Fase 5. Valida y sirve expedientes bajo la cuenta Linux del observador."""

import argparse
from hashlib import sha256
import json
import os
import re
import unicodedata
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from src.tfg_phase0.factorial_observer import (
    ACCOUNT_QUOTA_CHECK_SECONDS, SEALED_ID, CodexGeneration, ObservationArchive, ObserverFailure,
    digest, fields, private_read, private_write, public_text, serve,
)
from src.tfg_phase0.pgx_observer_session import SessionBoundArchive

from scripts.run_pgx_session_observer import (
    PhotoSession, check_included_quota, check_operational_context, forbidden_generation,
)

PROJECTION = "atlas-observer-text-projection/v1"


PRIVATE_MARKERS = re.compile(
    r"\b(?:[CR]\d{2,3}|[VI]0?\d{1,2}|eval[-_](?:centro|retiro)[-_][\w-]+|top[-_ ]?\d+|"
    r"id\s*[:#-]?\s*\d+|pkey|mapillary|wikimedia|street\s*view)\b", re.I,
)


def campaign_text(text):
    """Aplica la criba a todo literal que puede llegar al selector, también al reabrir."""
    clean = unicodedata.normalize("NFKC", public_text(text))
    if PRIVATE_MARKERS.search(clean) or any(unicodedata.category(c) == "Cf" for c in clean):
        raise ValueError("Revisar el literal de campaña en custodia")
    return text


def check_visual_support(document):
    campaign_text(document["description"])
    visual = {item["id"] for item in document["evidence"]
              if item["kind"] in {"photo", "panorama"} and item["authorized_for_codex"] is True}
    for row in document["statements"]:
        campaign_text(row["literal"])
        if not visual.intersection(row["evidence_ids"]):
            raise ValueError("Enunciado sin vínculo con una vista autorizada")


def project(source, destination):
    """En custodia, después de validar fotos, identidades, posiciones y cotas de los originales."""
    if not source.production or destination.resolve().is_relative_to(source.root):
        raise ValueError("Se requiere una entrega separada de la custodia de evaluación")
    for document in source.documents.values():
        check_visual_support(document)
    destination.mkdir(mode=0o700)
    (destination / "dossiers").mkdir(mode=0o700)
    (destination / "records").mkdir(mode=0o700)
    (destination / "config.json").write_bytes(canonical_bytes(source.config))
    index = {}
    for identifier, document in source.documents.items():
        statements = document["statements"]
        evidence = []
        for i, item in enumerate(document["evidence"], 1):
            # Custodia conserva la correspondencia con los originales. Un registro
            # textual solo incluye las afirmaciones que respalda esta evidencia.
            support = [row["literal"] for row in statements if item["id"] in row["evidence_ids"]]
            if not support:
                continue
            content = canonical_bytes({"statements": support, "date": item["date"]})
            path = f"records/{identifier}-{i}.json"
            (destination / path).write_bytes(content)
            evidence.append(dict(id=item["id"], kind="field_record", path=path,
                                 sha256=sha256(content).hexdigest(), source=PROJECTION,
                                 date=item["date"], authorized_for_codex=True))
        raw = canonical_bytes({"query_id": identifier, "description": document["description"],
                               "orientation_degrees": document["orientation_degrees"], "evidence": evidence,
                               "statements": [{**row, "verified_by": PROJECTION} for row in statements]})
        (destination / "dossiers" / (identifier + ".json")).write_bytes(raw)
        index[identifier] = sha256(raw).hexdigest()
    (destination / "index.json").write_bytes(canonical_bytes(index))
    return private_write(destination / "projection.json", {
        "contract": PROJECTION, "source_sha256": source.manifest["archive_sha256"],
        "config_sha256": digest(source.config), "index_sha256": digest(index),
        "code_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
    })["sha256"]


class CampaignTextArchive(ObservationArchive):
    """Servicio separado de los originales. El sello de la proyección procede de custodia."""
    quota_check_timeout_seconds = ACCOUNT_QUOTA_CHECK_SECONDS

    def __init__(self, root, config, projection_sha256, grants, publisher_uid):
        self.projection = projection_sha256
        self.grants, self.publisher_uid = grants, publisher_uid
        if config["partition"] != "independent_evaluation":
            raise ValueError("Partición incompatible")
        super().__init__(root, config, forbidden_generation)

    def _validate_collection(self, index):
        receipt = private_read(self.root / "projection.json")
        if (receipt["sha256"] != self.projection or receipt["contract"] != PROJECTION
                or not SEALED_ID.fullmatch(receipt["source_sha256"])
                or receipt["code_sha256"] != sha256(Path(__file__).read_bytes()).hexdigest()
                or receipt["config_sha256"] != digest(self.config) or receipt["index_sha256"] != digest(index)):
            raise ValueError("Proyección de custodia divergente")
        return {"projection_sha256": self.projection, "budget_mode": "included_only"}

    def _validate_dossier(self, doc, identifier):
        fields(doc, {"query_id", "description", "orientation_degrees", "statements", "evidence"})
        campaign_text(doc["description"])
        if doc["query_id"] != identifier or not 1 <= len(doc["statements"]) <= 64:
            raise ValueError("Expediente textual incompatible")
        links = set()
        for row in doc["statements"]:
            fields(row, {"id", "literal", "evidence_ids", "verified_by"})
            campaign_text(row["literal"])
            if not row["evidence_ids"] or row["verified_by"] != PROJECTION:
                raise ValueError("Falta el soporte de custodia")
            links.update(row["evidence_ids"])
        if links != {item["id"] for item in doc["evidence"]}:
            raise ValueError("Inventario de soporte divergente")
        for item in doc["evidence"]:
            fields(item, {"id", "kind", "path", "sha256", "source", "date", "authorized_for_codex"})
            if (item["kind"] != "field_record" or item["source"] != PROJECTION
                    or item["authorized_for_codex"] is not True):
                raise ValueError("Evidencia ajena a la proyección")
            data = self._asset(item["path"], item["sha256"], self.config["max_image_bytes"])
            supported = [row["literal"] for row in doc["statements"] if item["id"] in row["evidence_ids"]]
            if data != canonical_bytes({"statements": supported, "date": item["date"]}):
                raise ValueError("Referencias textuales divergentes")

    def answer(self, request, *, recheck_grant=None):
        for turn in [*request["prior_turns"], request["question"]]:
            campaign_text(turn["question"])
            for part in turn["clarifications"]:
                campaign_text(part)
            if "answer" in turn:
                campaign_text(turn["answer"])
        return super().answer(request, recheck_grant=recheck_grant)

    def check_budget(self, *, required=None):
        """Exige la constancia de uso incluido, el límite local y las ventanas reales."""
        used = sum(1 for _ in self.cache.glob("*.attempt.json"))
        remaining = self.config["max_calls"] - used
        needed = remaining if required is None else required
        if needed > remaining or remaining < 0:
            raise ObserverFailure("OBSERVER_BUDGET_EXHAUSTED")
        reading = check_included_quota(self, live=bool(needed))
        if required == 1:
            self.before_generation = reading

    def session(self):
        # La misma conciliación por operación sirve para fotos y para enunciados ya contrastados.
        return PhotoSession(self, self.grants, self.publisher_uid, custody_only=False)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--codex", type=Path)
    parser.add_argument("--projection-sha256")
    parser.add_argument("--session-grants", type=Path)
    parser.add_argument("--grant-publisher-uid", type=int)
    actions = parser.add_subparsers(dest="action", required=True)
    projection = actions.add_parser("project")
    projection.add_argument("--output", type=Path, required=True)
    freeze = actions.add_parser("freeze")
    freeze.add_argument("--manifest", type=Path, required=True)
    run = actions.add_parser("serve")
    run.add_argument("--socket", type=Path, required=True)
    run.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if (args.session_grants is None) != (args.grant_publisher_uid is None):
        parser.error("El observador de sesión requiere el directorio de permisos y el UID de su publicador")
    config = json.loads((args.archive / "config.json").read_bytes())
    if args.action == "project":
        original = ObservationArchive(args.archive, config, forbidden_generation)
        print(project(original, args.output))
        return
    if config["partition"] == "independent_evaluation":
        if not args.projection_sha256 or args.session_grants is None:
            parser.error("Se requiere la proyección de custodia y concesiones por sesión")
        archive = CampaignTextArchive(args.archive, config, args.projection_sha256,
                                     args.session_grants, args.grant_publisher_uid)
        endpoint = archive.session()
    else:
        archive = ObservationArchive(args.archive, config, forbidden_generation)
        endpoint = (SessionBoundArchive(archive, args.session_grants, args.grant_publisher_uid, custody_only=False)
                    if args.session_grants is not None else archive)
    if args.action == "freeze":
        identity = {key: value for key, value in endpoint.manifest.items() if key != "sha256"}
        manifest = private_write(args.manifest, identity)
        print(manifest["sha256"])
        return
    if endpoint.manifest["sha256"] != args.sha256:
        raise ValueError("Los expedientes o la configuración difieren del observador congelado")
    if not args.codex:
        parser.error("Falta el binario autorizado")
    if archive.production:
        check_operational_context(args.codex, config)
        archive.check_budget()
    archive.generate = CodexGeneration(args.codex, config)
    with checkpoint_writer_lock(archive.root / "service"):
        serve(args.socket, endpoint)


if __name__ == "__main__":
    main()
