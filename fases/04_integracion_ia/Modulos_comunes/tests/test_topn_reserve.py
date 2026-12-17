from importlib import import_module
import json
import sys
import unittest

topn_reserve = import_module("fases.04_integracion_ia.Modulos_comunes.topn_reserve")
TopNReserveError = topn_reserve.TopNReserveError
resolve_top_k = topn_reserve.resolve_top_k
validate_top10_prefix = topn_reserve.validate_top10_prefix

evaluate_topn_geographic_ceiling = import_module("fases.06_analisis_documentacion.Metricas.scripts.evaluate_topn_geographic_ceiling")


class TopNReserveTests(unittest.TestCase):
 def test_prefix_validation(self):
  results=[{'rank':i,'candidate_id':str(i),'latitude':1.,'longitude':2.,'cosine_similarity':1-i/100} for i in range(1,101)];old={'rows':[{'query_id':'H','kind':'k','gallery_id':'g','results':results[:10]}]};new={'rows':[{'query_id':'H','kind':'k','gallery_id':'g','results':results}]};self.assertTrue(validate_top10_prefix(new,old)['exact_prefix_match'])
 def test_full_is_resolved_per_gallery(self):
  self.assertEqual(resolve_top_k('full',gallery_count=253),253)
  self.assertEqual(resolve_top_k('full',gallery_count=1115),1115)
 def test_500_is_not_silently_clamped_for_50m(self):
  with self.assertRaises(TopNReserveError):resolve_top_k(500,gallery_count=253)
 def test_controlled_ks_are_supported(self):
  for value in (10,20,50,100,200):self.assertEqual(resolve_top_k(value,gallery_count=253),value)
def test_geographic_ceiling_preserves_empty_strata(tmp_path, monkeypatch):
    rankings = tmp_path / "rankings.json"
    dataset = tmp_path / "dataset.json"
    output = tmp_path / "report.json"
    rankings.write_text(json.dumps({
        "top_k": 1,
        "rows": [{"query_id": "a", "kind": "es_original", "gallery_id": "madrid-50m",
                  "results": [{"rank": 1, "candidate_id": "one", "latitude": 1, "longitude": 1}]}],
    }))
    dataset.write_text(json.dumps({
        "observations": [{"query_id": "a", "reference": {"latitude": 1, "longitude": 1,
                          "assignments": {"madrid-50m": {"status": "assigned", "candidate_id": "one"}}}}],
    }))
    monkeypatch.setattr(sys, "argv", ["evaluate", "--rankings", str(rankings), "--dataset", str(dataset),
                                      "--output", str(output)])
    assert evaluate_topn_geographic_ceiling.main() == 0
    results = json.loads(output.read_bytes())["aggregates"]
    present, = [row for row in results if row["count"] == 1]
    assert present["geo_recall"]["1"]["50"] == {"hits": 1, "total": 1, "value": 1.0}
    assert all(row["geo_recall"]["1"]["50"] == {"hits": 0, "total": 0, "value": None}
               for row in results if row["count"] == 0)


if __name__ == "__main__":
    unittest.main()
