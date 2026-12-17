from importlib import import_module
import copy,json
from pathlib import Path
import unittest
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.f4_validation import load_verified_f1_catalog

f59_oriented_extension = import_module("fases.05_experimentos.Evaluacion_humana.f59_oriented_extension")
F59ExtensionError = f59_oriented_extension.F59ExtensionError
build_dataset = f59_oriented_extension.build_dataset

ROOT=Path(__file__).resolve().parents[4]

class Phase59OrientedTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cfg=load_region_config(ROOT/"config/madrid.yaml"); cls.catalogs={g:load_verified_f1_catalog(ROOT/f"data/processed/catalog/manifest-{s}m.json",cfg) for g,s in (("madrid-25m",25),("madrid-50m",50))}; cls.spec=json.loads((ROOT/"config/madrid_f59_h03_h10_streetview.json").read_text())
 def test_eight_cases_are_inside_and_keep_orientation_documentary(self):
  dataset=build_dataset(self.spec,self.catalogs); self.assertEqual([r["observation_id"] for r in dataset["observations"]],[f"H{i:02d}" for i in range(3,11)]); self.assertTrue(all(r["geography"]["panorama_coordinate_inside_d004"] for r in dataset["observations"])); self.assertTrue(all(r["orientation_audit"]["heading_recorded_but_not_model_input"] and not r["orientation_audit"]["cardinal_directions_inferred"] for r in dataset["observations"])); self.assertFalse(dataset["protocol"]["coordinates_heading_pitch_used_for_qwen_or_retrieval"])
 def test_only_literal_names_are_annotated(self):
  dataset=build_dataset(self.spec,self.catalogs); names={r["observation_id"]:[x["mention"] for x in r["toponyms"]] for r in dataset["observations"]}; self.assertEqual(names["H05"],["Hotel Anaco"]); self.assertEqual(names["H06"],["El Corte Inglés"]); self.assertEqual(names["H09"],["Pisco Sour Cocina Peruana"]); self.assertEqual(names["H10"],["La Vinoteca"]); self.assertEqual(names["H03"],[])
 def test_missing_name_and_orientation_audit_are_rejected(self):
  bad=copy.deepcopy(self.spec); bad["observations"][2]["proper_toponyms"][0]["mention"]="Nombre inventado"
  with self.assertRaises(F59ExtensionError): build_dataset(bad,self.catalogs)
  bad=copy.deepcopy(self.spec); bad["observations"][0]["osm_carto_audit"]["egocentric_relations_not_encoded"].remove("derecha")
  with self.assertRaises(F59ExtensionError): build_dataset(bad,self.catalogs)
 def test_coordinate_leak_is_rejected(self):
  bad=copy.deepcopy(self.spec); bad["observations"][0]["spanish_text"] += " 40.4154371"
  with self.assertRaises(F59ExtensionError): build_dataset(bad,self.catalogs)

if __name__=="__main__": unittest.main()


def test_shared_retrieval_keeps_distinct_series_and_rejects_drift():
    from unittest.mock import Mock

    import pytest
    first = import_module("fases.05_experimentos.Evaluacion_humana.f59_human_streetview")
    second = import_module("fases.05_experimentos.Evaluacion_humana.f59_oriented_extension")

    plan = {"controls": [dict(control_id=f"H{i:02d}-{kind}", source_query_id=f"H{i:02d}", kind=kind,
                              text="árbol", language="es", text_sha256="b"*64, source="fixture")
                         for i in range(3, 11) for kind in second.KINDS]}
    results = [dict(rank=i, candidate_id=str(i), cosine_similarity=1-i/100) for i in range(1, 11)]
    response = dict(model=dict(checkpoint_sha256="a"*64), timings_ms=dict(total=1),
                    retrievals=[dict(gallery_id=g, results=results) for g in second.GALLERIES])
    for series, error in ((first, first.F59Error), (second, second.F59ExtensionError)):
        engine = Mock()
        engine.retrieve_many.return_value = response
        record = series.run_rankings(plan, engine)
        assert len(record["rows"]) == 2*len(plan["controls"])
        assert record["ranking_id"] == series.ranking_id(record)
        assert all(set(call.kwargs) == {"gallery_ids", "query_id", "text", "language", "k"}
                   for call in engine.retrieve_many.call_args_list)
        engine.retrieve_many.side_effect = [response, {**response, "model": dict(checkpoint_sha256="d"*64)}]
        with pytest.raises(error, match="checkpoint"):
            series.run_rankings(plan, engine)
    engine.retrieve_many.side_effect = None
    with pytest.raises(second.F59ExtensionError, match="producto cartesiano"):
        second.run_rankings({"controls": plan["controls"][:-1]}, engine)
