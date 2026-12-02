import json

import pytest

from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache, PhotoQuotaDeferred
from src.tfg_phase0.mapillary_cache import MapillaryCacheError


def test_shared_blob_remains_protected_across_stages_and_cache_instances(tmp_path):
    now = [0]
    options = dict(max_bytes=4, ttl_seconds=10, clock=lambda: now[0])
    cache = InteractivePhotoCache(tmp_path, **options)
    first = cache.store("10", "dq", b"ABCD", {"license": "fixture"}, reference="session:panel")
    second = cache.store("11", "vlm", b"ABCD", {}, reference="session:vlm")
    assert first["sha256"] == second["sha256"]
    assert len(list((tmp_path / "blobs").iterdir())) == 1
    now[0] = 30
    reopened = InteractivePhotoCache(tmp_path, **options)
    cache.release("session:panel")
    assert not reopened.cleanup()
    with pytest.raises(PhotoQuotaDeferred):
        reopened.store("12", "dq", b"X", {}, reference="another")
    assert reopened.acquire("11", "vlm", reference="session:vlm")[0].read_bytes() == b"ABCD"
    reopened.release("session:vlm")
    now[0] = 41
    assert cache.cleanup() == (first["sha256"],)
    assert cache.acquire("10", "dq", reference="session:panel") is None
    index = json.loads((tmp_path / "interactive-index.json").read_bytes())
    assert index["aliases"]["10/dq"]["metadata"] == {"license": "fixture"}
    assert "12/dq" not in index["aliases"]


def test_cleanup_recovers_orphans_and_refuses_experimental_directory(tmp_path):
    experimental = tmp_path / "experiment"
    experimental.mkdir()
    (experimental / "photo.jpg").write_bytes(b"original")
    with pytest.raises(MapillaryCacheError, match="raíz exclusiva"):
        InteractivePhotoCache(experimental).cleanup()
    assert list(experimental.iterdir()) == [experimental / "photo.jpg"]
    root = tmp_path / "interactive"
    cache = InteractivePhotoCache(root)
    cache.cleanup()
    orphan = root / "blobs" / ("b" * 64)
    temporary = root / ".tmp-orphan"
    orphan.touch()
    temporary.touch()
    assert cache.cleanup() == (orphan.name,)
    assert not temporary.exists()


def test_cancelled_session_does_not_release_photos_used_by_another_session(tmp_path):
    now = [10]
    cache = InteractivePhotoCache(tmp_path, max_bytes=4, ttl_seconds=1, clock=lambda: now[0])
    cache.store("10", "dq", b"ABCD", {}, reference="cancelled:panel")
    cache.store("12", "vlm", b"ABCD", {}, reference="other:vlm")
    cache.release("cancelled:panel")
    now[0] = 99
    assert not cache.cleanup()
    with pytest.raises(PhotoQuotaDeferred):
        cache.store("14", "vlm", b"X", {}, reference="new:vlm")
    assert cache.acquire("12", "vlm", reference="other:vlm")[0].read_bytes() == b"ABCD"
    cache.release("other:vlm")
    now[0] += 2
    assert len(cache.cleanup()) == 1
    index = json.loads((tmp_path / "interactive-index.json").read_bytes())
    assert set(index["aliases"]) == {"10/dq", "12/vlm"}


def test_expired_photo_cannot_be_reused_before_cleanup_and_history_survives(tmp_path):
    now = [1]
    cache = InteractivePhotoCache(tmp_path, ttl_seconds=10, clock=lambda: now[0])
    record = cache.store("15", "vlm", b"ABCD", {"license": "fixture"}, reference="session:vlm")
    cache.release("session:vlm")
    now[0] = 12
    assert cache.acquire("15", "vlm", reference="next:vlm") is None
    assert cache.acquire("15", "dq", reference="next:dq") is None
    assert cache.cleanup() == (record["sha256"],)
    history = json.loads((tmp_path / "interactive-index.json").read_bytes())
    assert history["aliases"]["15/vlm"] == record


def test_read_only_cache_operations_do_not_republish_index(tmp_path, monkeypatch):
    now = [1]
    cache = InteractivePhotoCache(tmp_path, clock=lambda: now[0])
    record = cache.store("10", "dq", b"ABCD", {"license": "fixture"}, reference="initial")
    writes = []
    publish = cache._publish

    def count(path, data):
        writes.append(path.name)
        publish(path, data)

    monkeypatch.setattr(cache, "_publish", count)
    assert cache.inventory("dq") == {"10": record["metadata"]}
    assert cache.acquire("11", "dq", reference="later") is None
    assert cache.acquire("10", "dq", reference="initial")[1] == record
    assert writes == []

    now[0] += 1
    assert cache.acquire("10", "dq", reference="later")[1] == record
    assert writes == ["interactive-index.json"]
    stored = json.loads((tmp_path / "interactive-index.json").read_bytes())
    assert stored["references"]["later"] == [record["sha256"]]
    assert stored["objects"][record["sha256"]]["last_use"] == now[0]
