"""El selector B conserva orden, procedencia y diez JPEG independientes."""
from hashlib import sha256
from pathlib import Path

from PIL import Image
import pytest

from backend.atlas_api.dialogue_panel import ProfileBPanel


def test_profile_b_selects_only_ranked_cells_and_resizes(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    candidates, cameras = [], []
    for rank in range(1, 11):
        lat = 40.413 + ((rank - 1) // 5) * .004
        lon = -3.708 + ((rank - 1) % 5) * .0017
        candidates.append({"candidate_id": f"cell-{rank}", "rank": rank, "lat": lat, "lon": lon})
        cameras.append({"image_id": str(rank), "latitude": lat, "longitude": lon,
                        "camera_type": "perspective", "orientation_degrees": None,
                        "quality_score": .7, "sequence_id": f"sequence-{rank}"})
        Image.new("RGB", (800, 400), (20 * rank, 50, 200)).save(cache / f"{rank}.jpg")
    selector = ProfileBPanel({"images": cameras}, cache, tmp_path / "media")
    payload = {"ranking_sha256": "fixture", "candidates": candidates}
    panel = selector(payload)
    assert panel["profile"] == "B"
    assert [row["candidate_id"] for row in panel["images"]] == [row["candidate_id"] for row in candidates]
    assert len({row["sha256"] for row in panel["images"]}) == 10
    for row in panel["images"]:
        with Image.open(Path(panel["media_directory"]) / row["logical_path"]) as image:
            assert image.size == (560, 280)
        assert row["source_sha256"] == sha256((cache / f"{row['image_id']}.jpg").read_bytes()).hexdigest()
    assert selector(payload) == panel
    (cache / "5.jpg").unlink()
    with pytest.raises(ValueError, match="9 de 10"):
        selector(payload)

    adaptive_payload = {**payload, "visual_profile": "B_adaptive", "minimum_images": 9}
    adaptive = selector(adaptive_payload)
    assert [row["rank"] for row in adaptive["candidates"]] == list(range(1, 11))
    assert adaptive["candidates"][4] == {
        "rank": 5, "candidate_id": "cell-5", "visual_status": "unavailable",
        "image_ref": None, "missing_reason": "NO_ELIGIBLE_LOCAL_IMAGE", "association": None,
    }
    assert adaptive["candidate_count"] == 10 and adaptive["image_count"] == 9
    assert [row["rank"] for row in adaptive["images"]] == [1, 2, 3, 4, 6, 7, 8, 9, 10]
    assert len({row["sha256"] for row in adaptive["images"]}) == 9
    assert not (Path(adaptive["media_directory"]) / "I5.jpg").exists()
    with pytest.raises(ValueError, match="9 de 10"):
        selector({**adaptive_payload, "minimum_images": 10})
    (cache / "6.jpg").unlink()
    with pytest.raises(ValueError, match="8 de 10"):
        selector(adaptive_payload)

