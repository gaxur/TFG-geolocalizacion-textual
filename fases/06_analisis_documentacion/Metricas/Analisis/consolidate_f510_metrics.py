#!/usr/bin/env python3
"""Consolida F5.9 y audita solapamientos sin ejecutar modelos."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
f510_metric_consolidation = import_module("fases.06_analisis_documentacion.Metricas.f510_metric_consolidation")
canonical_bytes = f510_metric_consolidation.canonical_bytes
consolidate = f510_metric_consolidation.consolidate
render_html = f510_metric_consolidation.render_html
verify_manifest = f510_metric_consolidation.verify_manifest
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--h01-h02-manifest",type=Path,default=ROOT/"results/generated/f5/f59-h01-h02/final/manifest.json"); p.add_argument("--h03-h10-manifest",type=Path,default=ROOT/"results/generated/f5/f59-h03-h10/final/manifest.json"); p.add_argument("--f57-manifest",type=Path,default=ROOT/"results/generated/f5/f57-final-v3/manifest.json"); p.add_argument("--f55c-manifest",type=Path,default=ROOT/"results/generated/f5/f55c-exploratory-real/final-complete/manifest.json"); p.add_argument("--output-root",type=Path,required=True); a=p.parse_args(); manifests=[verify_manifest(path,ROOT) for path in (a.h01_h02_manifest,a.h03_h10_manifest,a.f57_manifest,a.f55c_manifest)]; m1=json.loads(a.h01_h02_manifest.read_text()); m2=json.loads(a.h03_h10_manifest.read_text()); path=lambda m,n: ROOT/m["artifacts"][n]["logical_path"]; h03=path(m2,"h03_h10_evaluation"); h10=path(m2,"h01_h10_evaluation"); f56=ROOT/"results/generated/f5/f56/f56-streetview-documentary-sha256-575695ca55793d6077f9a464cfb53b61366871c7e721d9b0a3fe60e3d253be9a/dataset.json"; d12=path(m1,"dataset"); d310=path(m2,"dataset"); inputs={"manifests":manifests,"h03_h10_evaluation_sha256":digest(h03),"h01_h10_evaluation_sha256":digest(h10),"f56_dataset_sha256":digest(f56),"h01_h02_dataset_sha256":digest(d12),"h03_h10_dataset_sha256":digest(d310)}; report=consolidate(json.loads(h03.read_text()),json.loads(h10.read_text()),json.loads(f56.read_text()),json.loads(d12.read_text()),json.loads(d310.read_text()),input_hashes=inputs); a.output_root.mkdir(parents=True,exist_ok=True); rp=a.output_root/"consolidation.json"; hp=a.output_root/"report.html"; rp.write_bytes(canonical_bytes(report)+b"\n"); render_html(report,hp); artifacts={"consolidation":rp,"html_report":hp}; manifest={"contract_version":"f510-final-manifest-v1","consolidation_id":report["consolidation_id"],"artifacts":{name:{"logical_path":str(path.resolve().relative_to(ROOT)),"sha256":digest(path),"size_bytes":path.stat().st_size} for name,path in artifacts.items()},"models_executed":False,"source_manifests_verified":True}; (a.output_root/"manifest.json").write_bytes(canonical_bytes(manifest)+b"\n"); print(json.dumps({"consolidation_id":report["consolidation_id"],"models_executed":False,"overlaps":len(report["f57_overlap_audit"]["pairs_within_25m_or_same_panorama"])},sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
