from copy import deepcopy

import pytest
from shapely.geometry import shape

from src.tfg_phase0.crs import epsg25830_to_wgs84
from src.tfg_phase0.spatial_top10 import spatial_top10_summary


def candidate(index, offset):
    latitude, longitude = epsg25830_to_wgs84(440000 + offset, 4470000)
    return {"candidate_id": str(index), "latitude": latitude, "longitude": longitude}


def test_summary_groups_the_visible_prefix_without_reordering_it():
    offsets = (0, 200, 30, 400, 420, 450, 230, 800, 1000, 1200, 10)
    results = [candidate(i, offset) for i, offset in enumerate(offsets, 1)]
    summary = spatial_top10_summary(results, radius_m=75)
    memberships = [feature["properties"]["ranks"] for feature in summary["features"]]
    assert memberships == [[4, 5, 6], [1, 3], [2, 7]]
    assert [row["candidate_id"] for row in results] == list(map(str, range(1, 12)))
    assert all(feature["geometry"]["type"] == "MultiPoint" for feature in summary["features"])
    assert spatial_top10_summary(results, radius_m=1)["features"] == []


def cell(offset, height=0):
    ring = []
    for east, north in ((offset, 0), (offset + 50, 0), (offset + 50, 50), (offset, 50), (offset, 0)):
        lat, lon = epsg25830_to_wgs84(440000 + east, 4470000 + height + north)
        ring.append([lon, lat])
    return {"type": "Polygon", "coordinates": [ring]}


def test_polygon_adjacency_distance_and_connected_components():
    offsets = (0, 50, 112, 300, 350, 700)
    rows = [candidate(i, offset + 25) for i, offset in enumerate(offsets, 1)]
    geometries = {row["candidate_id"]: cell(offset) for row, offset in zip(rows, offsets, strict=True)}
    adjacent = spatial_top10_summary(rows, radius_m=0, cell_geometries=geometries)
    assert [f["properties"]["ranks"] for f in adjacent["features"]] == [[1, 2], [4, 5]]
    assert adjacent["summary"]["isolated_candidate_ids"] == ["3", "6"]
    assert adjacent["summary"]["includes_top1_in_group"] is True
    assert 649 < adjacent["summary"]["maximum_intercell_gap_m"] < 651
    summary = spatial_top10_summary(rows, radius_m=13, cell_geometries=geometries)
    first, second = summary["features"]
    assert first["properties"]["ranks"] == [1, 2, 3]
    assert first["properties"]["includes_top1"] is True
    assert 61 < first["properties"]["maximum_intercell_gap_m"] < 63
    assert first["geometry"]["type"] == "MultiPolygon"
    assert second["properties"]["ranks"] == [4, 5]
    assert second["properties"]["includes_top1"] is False
    assert spatial_top10_summary(rows[::2], radius_m=13, cell_geometries=geometries)["features"] == []
    assert [row["candidate_id"] for row in rows] == list(map(str, range(1, 7)))


DISPERSED = [(2000 + 200 * i, 500) for i in range(10)]
COMPACT = [(0, 0), (50, 0), (100, 0), (0, 50), (50, 50), (100, 50)]


def evaluate(points, *, minimum=5, maximum=100, diagonal=False, radius=0):
    rows = [{"candidate_id": str(i), "rank": i, "score": .9 - i / 100, "lat": 40.41, "lon": -3.70}
            for i in range(1, len(points) + 1)]
    cells = {row["candidate_id"]: cell(*position) for row, position in zip(rows, points, strict=True)}
    before = deepcopy(rows)
    summary = spatial_top10_summary(rows, radius_m=radius, cell_geometries=cells,
                                    minimum_candidates=minimum, maximum_gap_m=maximum,
                                    include_diagonal=diagonal)
    assert rows == before
    for feature in summary["features"]:
        properties = feature["properties"]
        assert [rows[i - 1]["candidate_id"] for i in properties["ranks"]] == properties["candidate_ids"]
        assert properties["includes_top1"] == (1 in properties["ranks"])
        assert shape(feature["geometry"]).is_valid
        assert properties["area_m2"] == pytest.approx(2500 * properties["candidate_count"], abs=.03)
    return summary


@pytest.mark.parametrize("size", [0, 2, 4, 5, 6, 10])
def test_minimum_and_union_for_compact_candidates(size):
    points = COMPACT if size < 10 else [(50, 0), (100, 0)] + [
        (x, y) for y in (50, 100) for x in (0, 50, 100, 150)
    ]
    summary = evaluate(points[:size] + DISPERSED[:10 - size])
    assert [feature["properties"]["ranks"] for feature in summary["features"]] == (
        [list(range(1, size + 1))] if size >= 5 else [])
    assert summary["summary"]["includes_top1_in_group"] == (size >= 5)


def test_groups_are_disjoint_and_report_top1_and_peripheral_members():
    second = [(x + 3000, y) for x, y in COMPACT[:5]]
    summary = evaluate(COMPACT[:5] + second)
    assert [(feature["properties"]["group_id"], feature["properties"]["ranks"])
            for feature in summary["features"]] == [(1, [1, 2, 3, 4, 5]), (2, [6, 7, 8, 9, 10])]
    summary = evaluate(DISPERSED[:1] + COMPACT + [(150, 0), (200, 0), (250, 0)])
    group, = summary["features"]
    assert group["properties"]["ranks"] == [2, 3, 4, 5, 6, 7, 8]
    assert group["properties"]["maximum_intercell_gap_m"] == 100
    assert summary["summary"]["ungrouped_candidate_ids"] == ["1", "9", "10"]
    assert summary["summary"]["isolated_candidate_ids"] == ["1"]
    assert summary["summary"]["includes_top1_in_group"] is False


def test_diagonal_and_distance_policies():
    diagonal = [(0, 0), (50, 50), *DISPERSED[:8]]
    assert not evaluate(diagonal, minimum=2)["features"]
    assert evaluate(diagonal, minimum=2, diagonal=True)["features"][0]["geometry"]["type"] == "MultiPolygon"
    edge = [(0, 0), (50, 0), *DISPERSED[:8]]
    assert evaluate(edge, minimum=2)["features"][0]["geometry"]["type"] == "Polygon"
    separated = [(0, 0), (55, 0), *DISPERSED[:8]]
    assert not evaluate(separated, minimum=2)["features"]
    assert evaluate(separated, minimum=2, radius=5)["features"][0]["properties"]["maximum_intercell_gap_m"] == 5


@pytest.mark.parametrize(("cap", "chain_size", "compact_size"), [(50, 0, 6), (100, 0, 7), (150, 5, 8)])
def test_dispersion_limits_and_deterministic_choice(cap, chain_size, compact_size):
    chain = [(50 * i, 0) for i in range(6)] + DISPERSED[:4]
    summary = evaluate(chain, maximum=cap)
    assert [feature["properties"]["ranks"] for feature in summary["features"]] == (
        [list(range(1, chain_size + 1))] if chain_size else [])
    peripheral = COMPACT + [(150, 0), (200, 0), (250, 0), *DISPERSED[:1]]
    group, = evaluate(peripheral, maximum=cap)["features"]
    assert group["properties"]["ranks"] == list(range(1, compact_size + 1))


@pytest.mark.parametrize(("minimum", "maximum"), [(1, 100), (11, 100), (5, -1), (5, float("inf"))])
def test_invalid_configuration_is_rejected(minimum, maximum):
    with pytest.raises(ValueError):
        evaluate(DISPERSED, minimum=minimum, maximum=maximum)
