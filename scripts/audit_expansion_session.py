#!/usr/bin/env python3
"""Proyecta un ranking archivado en una sesión FastAPI aislada y prueba SSE."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic, sleep
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from backend.atlas_api.dialogue_interactive_routes import InteractiveSessions
from backend.atlas_api.dialogue_workers import FixtureWorkers
from backend.atlas_api.main import create_app
from backend.atlas_api.settings import Settings
from src.tfg_phase0.dialogue_text_blocks import REVIEW_CHECKS, cartographic_proposal, digest


def read(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("profile", "ranking", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    profile = read(args.profile)
    ranking = read(args.ranking)
    area = profile["session_search_area"]
    identity = area["catalog_identity"]
    ranking_sha = sha256(args.ranking.read_bytes()).hexdigest()
    if identity["verified_development_ranking_sha256"] != ranking_sha:
        raise ValueError("Ranking ajeno al perfil")
    rows = [{"candidate_id": row["candidate_id"], "rank": row["rank"], "lat": row["latitude"],
             "lon": row["longitude"], "score": row["cosine_similarity"]} for row in ranking["ranking"]]
    geojson = read(Path(profile["files"]["cells-centro-retiro-50m.geojson"]["path"]))
    cells = {row["properties"]["candidate_id"]: row["geometry"] for row in geojson["features"]}
    query = ranking["query"]["text"]

    class ReplayWorkers(FixtureWorkers):
        @staticmethod
        def text(payload, index):
            output = json.dumps([{"turn": index, "units": [{"text": query, "replaces": []}]}])
            producer = "fixture for archived retrieval"
            proposal = cartographic_proposal(payload["state"], payload["turns"], payload["request"],
                                             raw_output=output, producer=producer)
            return {"raw_output": output, "producer": producer, "review": {
                "decision": "accepted", "proposal_sha256": digest(proposal), "reviewer": "fixture",
                "evidence": "Transporte de una recuperación real archivada",
                "checks": dict.fromkeys((*REVIEW_CHECKS, "cartographic_fidelity"), True),
            }}

        def retrieval(self, payload, index):
            if payload["query"]["text"] != query:
                raise ValueError("La consulta de la sesión difiere de la consulta original CT2L")
            return {"gallery_id": ranking["gallery_id"], "candidate_count": len(rows),
                    "results": rows, "exhaustive": True}

    args.output.mkdir(mode=0o700)
    root = args.output / "sessions"
    history = args.output / "must-remain-empty"
    workers = ReplayWorkers(area["bbox"])

    def factory(location, ports, search_area, reserve_size, **options):
        return InteractiveSessions(location, ports, area, experimental_root=history,
                                   consensus_geometry={ranking["gallery_id"]: cells}, consensus_radius_m=0,
                                   reserve_size=reserve_size, **options)

    settings = Settings(Path("config/madrid_f46_retriever.json"), Path("config/madrid.yaml"),
                        "", "", (), dialogue_root=root, dialogue_reserve_size=50)
    app = create_app(settings=settings, dialogue_workers=workers, interactive_store_factory=factory)
    app.state.search_area = area
    session_id = str(uuid4())
    path = f"/api/v1/dialogue/sessions/{session_id}"
    body = {"id": session_id, "description": "Veo un sendero arbolado junto a un edificio con fachada de piedra.",
            "modules": {"dialogue": False, "osm": False, "vlm": False}}
    with TestClient(app) as client:
        assert client.post("/api/v1/dialogue/interactive/sessions", json=body).status_code == 202
        deadline = monotonic() + 8
        while monotonic() < deadline:
            public = client.get(path).json()
            if public["status"] in {"completed", "stopped"}:
                break
            sleep(.04)
        assert public["status"] == "completed", public.get("stop_detail")
        assert public["search_area"]["catalog_identity"] == identity
        assert [row["candidate_id"] for row in public["rankings"][0]["results"]] == [
            row["candidate_id"] for row in ranking["visible_top10"]]
        events = client.get(f"{path}/events", headers={"Last-Event-ID": str(public["revision"] - 1)})
        assert events.status_code == 200 and events.text.count("event: transition") == 1
    reopened = factory(root, workers, area, 50)
    try:
        state = reopened.load(session_id)
        checkpoint = state["rankings"][0]
        assert checkpoint["catalog_identity"] == identity and checkpoint["ranking"]["results"] == rows
        assert [row["candidate_id"] for row in checkpoint["reserve"]] == ranking["reserve_top50"]
        assert not history.exists()
    finally:
        reopened.close()
    output = {"status": "PASS", "scope": "archived_ct2l_ranking_simulated_qwen", "ranking_sha256": ranking_sha,
              "candidate_count": len(rows), "reserve_count": len(checkpoint["reserve"]), "top10_count": 10,
              "session_id": session_id, "catalog_identity": identity, "sse_replayed_events": 1,
              "spatial_summary": state["final_ranking"]["spatial_consensus"]}
    (args.output / "verification.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
