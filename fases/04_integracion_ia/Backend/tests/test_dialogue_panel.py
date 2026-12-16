"""El selector B conserva orden, procedencia y diez JPEG independientes."""
from hashlib import sha256
import json
from pathlib import Path
from threading import Event

from PIL import Image
import pytest

from backend.atlas_api.dialogue_panel import PERSONAL_VISUAL_TOKEN_BUDGET, ProfileBPanel, review_outdoor_panel
from src.tfg_phase0.dialogue_text_blocks import digest


def test_profile_b_selects_only_ranked_cells_and_resizes(tmp_path, monkeypatch):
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
    with monkeypatch.context() as context:
        def unexpected_decode(*args, **kwargs):
            pytest.fail("Una vista idéntica no necesita otra decodificación")

        context.setattr(Image, "open", unexpected_decode)
        assert selector(payload) == panel
    budgeted = selector({**payload, "visual_profile": "B_adaptive", "minimum_images": 0,
                         "visual_token_budget": PERSONAL_VISUAL_TOKEN_BUDGET})
    assert budgeted["candidates"] == selector({**payload, "visual_profile": "B_adaptive"})["candidates"]
    assert {(row["width"], row["height"]) for row in budgeted["images"]} == {(392, 196)}

    cameras[4]["is_indoor"] = True
    cameras[5]["capture_environment"] = "underground"
    exterior = selector({**payload, "ranking_sha256": "fixture-outdoor", "visual_profile": "B_adaptive",
                         "minimum_images": 0})
    assert [row["rank"] for row in exterior["images"]] == [1, 2, 3, 4, 7, 8, 9, 10]
    del cameras[4]["is_indoor"], cameras[5]["capture_environment"]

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
    Image.new("RGB", (800, 400), (100, 200, 30)).save(cache / "1.jpg")
    updated = selector({**adaptive_payload, "ranking_sha256": "changed-bytes", "minimum_images": 8})
    assert updated["images"][0]["source_sha256"] != panel["images"][0]["source_sha256"]
    assert updated["images"][0]["sha256"] != panel["images"][0]["sha256"]


def test_exterior_review_stages_only_approved_photos(tmp_path):
    media = tmp_path / 'panel'
    media.mkdir()
    images = []
    for i, contents in enumerate((b'exterior', b'interior'), start=1):
        path = media / f'I{i}.jpg'
        path.write_bytes(contents)
        images.append({'logical_path': path.name, 'sha256': sha256(contents).hexdigest()})
    panel = {'media_directory': str(media), 'ranking_sha256': 'ranking', 'images': images,
             'profile': 'B_adaptive', 'minimum_images': 0, 'image_count': 2,
             'candidates': [{'rank': i, 'image_ref': f'I{i}', 'visual_status': 'available'} for i in (1, 2)]}

    def review(path, request):
        key = digest(request)
        assert path.name == f'{key}.request.json'
        receipt = {'request_sha256': key, 'photos': {'I1.jpg': True, 'I2.jpg': False}}
        path.with_name(f'{key}.decision.json').write_text(json.dumps(receipt))

    result = review_outdoor_panel(panel, tmp_path / 'audit', Event(), review)
    assert result['images'] == images[:1]
    assert result['candidates'][1]['visual_status'] == 'unavailable'
    assert [path.name for path in Path(result['media_directory']).iterdir()] == ['I1.jpg']
    assert (media / 'I2.jpg').is_file()
    (media / 'I1.jpg').write_bytes(b'changed')
    with pytest.raises(ValueError, match='cambió tras el cotejo'):
        review_outdoor_panel(panel, tmp_path / 'audit', Event(), review)

