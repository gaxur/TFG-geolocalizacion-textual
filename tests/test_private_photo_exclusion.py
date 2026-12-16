from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace

from PIL import Image, ImageDraw
import pytest

from backend.atlas_api.dialogue_panel import ProfileBPanel
from scripts.build_private_photo_exclusion import build_draft
from scripts.check_q1_photo_exclusion import check as check_q1
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.interactive_mapillary import InteractiveMapillary, VARIANT, image_quality
from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
from src.tfg_phase0.private_photo_exclusion import CONTRACT, PhotoExclusion, photo_fingerprints


def image_bytes(color, *, crop=False):
    with Image.new("RGB", (400, 320), color) as image:
        scene = ImageDraw.Draw(image)
        scene.ellipse((69, 160, 199, 302), fill=(180, 25, 40))
        scene.rectangle((202, 45, 376, 126), fill=(75, 154, 190))
        scene.polygon([(22, 93), (182, 25), (347, 190)], fill=(245, 225, 110))
        output = BytesIO()
        if crop:
            with image.crop((50, 40, 350, 280)) as center:
                center.save(output, format="JPEG", quality=68)
        else:
            image.save(output, format="JPEG", quality=95)
    return output.getvalue()


def policy(tmp_path, **fields):
    document = {"contract": CONTRACT, "asset_ids": [], "sequence_ids": [], "source_urls": [],
                "sha256": [], "fingerprints": [], **fields}
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(document))
    return PhotoExclusion.load(path, digest(document))


def test_sealed_exclusion_checks_namespace_hash_sequence_source_and_crop(tmp_path):
    raw = image_bytes((18, 80, 95))
    derivative = image_bytes((18, 80, 95), crop=True)
    assert sha256(raw).digest() != sha256(derivative).digest()
    excluded = policy(tmp_path, asset_ids=[["mapillary", "91"]], sequence_ids=[["mapillary", "43"]],
                      source_urls=["https://example.net/photo"], sha256=["c" * 64],
                      fingerprints=sorted(photo_fingerprints(raw)))
    assert excluded.excludes(source="mapillary", image_id="91")
    assert not excluded.excludes(source="commons", image_id="91", sequence_id="43")
    assert excluded.excludes(source="mapillary", image_id="8", sequence_id="43")
    assert excluded.excludes(source="commons", image_id="8", url="https://example.net/photo")
    assert excluded.excludes(source="commons", image_id="8", hashes=["c" * 64])
    assert excluded.excludes(source="mapillary", image_id="8", content=derivative)
    with pytest.raises(ValueError, match="divergente"):
        PhotoExclusion.load(tmp_path / "policy.json", "f" * 64)


def test_both_selectors_exclude_private_content_and_vlm_rechecks_persisted_selection(monkeypatch, tmp_path):
    from src import tfg_phase0

    phase_source = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__, str(phase_source)])
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement

    excluded_photo = image_bytes((18, 80, 95))
    seal = policy(tmp_path, sha256=[sha256(excluded_photo).hexdigest()])
    cache = InteractivePhotoCache(tmp_path / "cache")
    local = tmp_path / "local"
    local.mkdir()
    candidates = []
    cameras = {}
    for rank in range(1, 11):
        lat = 40.413 + ((rank - 1) // 5) * .004
        lon = -3.708 + ((rank - 1) % 5) * .0017
        candidates.append({"candidate_id": f"cell-{rank}", "rank": rank, "lat": lat, "lon": lon})
        image_id = str(rank)
        raw = excluded_photo if rank == 1 else image_bytes((20 * rank, 50, 200))
        camera = {"image_id": image_id, "latitude": lat, "longitude": lon, "camera_type": "perspective",
                  "orientation_degrees": None, "quality_score": .7, "sequence_id": f"sequence-{rank}"}
        cameras[image_id] = camera
        cache.store(image_id, VARIANT, raw, {**camera, **image_quality(raw)}, reference="fixture")
        (local / f"{image_id}.jpg").write_bytes(raw)

    acquisition = InteractiveMapillary(None, cache, cameras, {}, exclusions=seal)
    selected, report = acquisition.acquire(candidates, reference="panel", allow_network=False)
    assert report["excluded_assets"] == 1 and report["photo_exclusion_sha256"] == seal.seal
    assert "cell-1" not in selected
    assert report["candidates"][0]["attempts"] == [{"status": "private_exclusion"}]
    choose = ProfileBPanel({"images": cameras.values()}, local, tmp_path / "panel", exclusions=seal)
    payload = {"ranking_sha256": "fixture", "candidates": candidates, "visual_profile": "B_adaptive"}
    assert choose(payload)["image_count"] == 9
    assert choose(payload, selected_views=selected)["image_count"] == 9

    calls = []

    def gate(_operation, candidate_id, _photo, _directory, _cancelled):
        calls.append(candidate_id)
        return {"quality_decision": "ACCEPT"}, {"status": "SUCCEEDED"}

    engine = ExpansionRefinement(None, tmp_path, SimpleNamespace(quality=gate), acquisition, allow_network=False)
    source = SimpleNamespace(last_valid_ranking={"results": [
        {**row, "latitude": row["lat"], "longitude": row["lon"]} for row in candidates]})
    operation = {"operation_id": "vlm"}
    directory = tmp_path / "vlm"
    directory.mkdir()
    engine.qualified_views(operation, source, directory, Event())
    assert calls == ["cell-2"]

    # An existing VLM selection made before the policy was loaded is checked again.
    previous = json.loads((directory / "photo-selection.json").read_bytes())
    raw_digest = sha256(excluded_photo).hexdigest()
    file = directory / f"selected-{raw_digest}.jpg"
    file.write_bytes(excluded_photo)
    previous["photos"]["cell-1"] = {"image_id": "1", "logical_path": file.name, "sha256": raw_digest}
    (directory / "photo-selection.json").write_text(json.dumps(previous))
    _, _, checked, _ = engine.qualified_views(operation, source, directory, Event())
    assert checked["cell-1"]["status"] == "SKIPPED_PRIVATE_EXCLUSION"
    assert calls == ["cell-2", "cell-2"]


def test_vlm_can_admit_a_cached_view_below_the_panel(tmp_path):
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from shapely.geometry import box, mapping

    cache = InteractivePhotoCache(tmp_path / "cache")
    candidates = [
        {"candidate_id": f"cell-{rank}", "rank": rank, "latitude": 40.41, "longitude": -3.72 + rank * .004}
        for rank in range(1, 51)
    ]
    target = candidates[24]
    raw = image_bytes((20, 75, 120))
    camera = {"image_id": "25", "latitude": target["latitude"], "longitude": target["longitude"],
              "camera_type": "perspective", "orientation_degrees": None, "quality_score": .8,
              "sequence_id": "outside-panel"}
    cache.store("25", VARIANT, raw, {**camera, **image_quality(raw)}, reference="fixture")
    uncached = {**camera, "image_id": "24", "longitude": candidates[23]["longitude"], "sequence_id": "uncached"}
    cells = {row["candidate_id"]: mapping(box(row["longitude"] - .0001, row["latitude"] - .0001,
                                             row["longitude"] + .0001, row["latitude"] + .0001))
             for row in candidates}
    queries = []

    def local_page(bbox):
        queries.append(bbox)
        return [], False

    def unexpected_download(*_args):
        pytest.fail("Una vista sin caché fuera del panel no se adquiere por red")

    client = SimpleNamespace(config=SimpleNamespace(request_interval_seconds=0), local_page=local_page,
                             image_metadata=unexpected_download)
    acquisition = InteractiveMapillary(client, cache, {"24": uncached, "25": camera}, cells)
    calls = []

    def gate(_operation, candidate_id, photo, _directory, _cancelled):
        calls.append(candidate_id)
        assert photo["sha256"] == sha256(raw).hexdigest()
        return {"quality_decision": "ACCEPT"}, {"status": "SUCCEEDED"}

    source = SimpleNamespace(last_valid_ranking={"results": candidates})
    engine = ExpansionRefinement(None, tmp_path, SimpleNamespace(quality=gate), acquisition)
    candidate_order = tuple(row["candidate_id"] for row in candidates)
    directory = tmp_path / "vlm"
    directory.mkdir()
    qualified, report, _, _ = engine.qualified_views(
        {"operation_id": "vlm-reserve"}, source, directory, Event(), candidate_order=candidate_order,
    )
    assert calls == [target["candidate_id"]]
    assert set(qualified) == {target["candidate_id"]}
    assert len(report["candidates"]) == 50 and report["downloads"] == 0
    assert len(queries) == 10 and set(report["local_pages"]) == set(candidate_order[:10])


def test_custody_draft_is_reproducible_and_flat(tmp_path):
    original = image_bytes((18, 80, 95))
    (tmp_path / "original.jpg").write_bytes(original)
    (tmp_path / "crop.jpg").write_bytes(image_bytes((18, 80, 95), crop=True))
    inventory = tmp_path / "reviewed.json"
    document = {"photos": ["original.jpg", "crop.jpg"], "asset_ids": [["mapillary", "9"], ["mapillary", "9"]],
                "sequence_ids": [["mapillary", "44"]], "source_urls": ["https://example.net/photo"]}
    inventory.write_text(json.dumps(document))
    output = tmp_path / "exclusion.json"
    report = build_draft(inventory, output)
    projected = json.loads(output.read_bytes())
    assert output.read_bytes() == canonical_bytes(projected) + b"\n"
    assert report["status"] == "draft" and report["canonical_sha256"] == digest(projected)
    assert report["file_sha256"] == sha256(output.read_bytes()).hexdigest() != report["canonical_sha256"]
    assert projected["asset_ids"] == [["mapillary", "9"]]
    assert set(projected["sha256"]) == {sha256((tmp_path / name).read_bytes()).hexdigest() for name in document["photos"]}
    assert set(photo_fingerprints(original)) <= set(projected["fingerprints"])
    assert output.stat().st_mode & 0o777 == 0o600
    inventory.write_text(json.dumps({**document, "photos": list(reversed(document["photos"]))}))
    assert build_draft(inventory, tmp_path / "reproducibility.json") == report
    with pytest.raises(ValueError, match="ruta nueva"):
        build_draft(inventory, output)
    inventory.write_text(json.dumps({**document, "photos": ["../out.jpg"]}))
    with pytest.raises(ValueError, match="rutas relativas"):
        build_draft(inventory, tmp_path / "traversal.json")


def test_q1_exclusion_audit_checks_seals_and_panel_without_session(tmp_path):
    media = tmp_path / "operations/panels/synthetic"
    media.mkdir(parents=True)
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    snapshot = sessions / "archive.json"
    results, images, coverage = [], [], []
    for rank in range(1, 11):
        cid = f"cell-{rank}"
        logical_path = f"I{rank}.jpg"
        image = image_bytes((12 * rank, 80, 100))
        (media / logical_path).write_bytes(image)
        results.append({"rank": rank, "candidate_id": cid})
        association = "camera_inside_candidate"
        images.append({"rank": rank, "candidate_id": cid, "source": "mapillary", "image_id": str(rank),
                       "logical_path": logical_path, "association": association, "sequence_id": "45",
                       "width": 400, "height": 320, "size_bytes": len(image),
                       "sha256": sha256(image).hexdigest(), "source_sha256": sha256(f"source-{rank}".encode()).hexdigest()})
        coverage.append({"rank": rank, "candidate_id": cid, "visual_status": "available",
                         "image_ref": f"I{rank}", "missing_reason": None, "association": association})
    ranking = {"results": results}
    panel = {"round": 0, "profile": "B_adaptive", "minimum_images": 9, "image_count": 10, "candidate_count": 10,
             "candidates": coverage, "images": images, "media_directory": str(media), "ranking_sha256": digest(ranking)}
    snapshot.write_text(json.dumps({"round": 0, "visual_minimum": 9, "panels": [panel],
                                    "rankings": [{"round": 0, "ranking": ranking}]}))
    snapshot_sha = sha256(snapshot.read_bytes()).hexdigest()
    policy(tmp_path, sha256=["c" * 64])
    manifest = tmp_path / "policy.json"

    def audit():
        raw = manifest.read_bytes()
        return check_q1(snapshot, snapshot_sha, manifest, digest(json.loads(raw)), sha256(raw).hexdigest())

    assert audit()["jpeg_count"] == 10
    policy(tmp_path, sequence_ids=[["mapillary", "45"]], sha256=["c" * 64])
    with pytest.raises(ValueError, match="fotografía excluida"):
        audit()
    policy(tmp_path)
    with pytest.raises(ValueError, match="huellas exactas"):
        audit()
    with pytest.raises(ValueError, match="bytes del manifiesto divergente"):
        check_q1(snapshot, snapshot_sha, manifest, digest(json.loads(manifest.read_bytes())), "0" * 64)
