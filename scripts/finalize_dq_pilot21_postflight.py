#!/usr/bin/env python3
"""Postflight estable de la sesión residente DQ-PILOT.21."""
from __future__ import annotations
import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import LinuxGB10ResourceProbe,RuntimePolicy,evaluate_resource_guard  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
PACKAGE=Path("/tmp/opencode/dq-pilot20-real-phase-b-v4");RUN=Path("/tmp/opencode/dq-pilot20-real-phase-b-run-v4");EXPECTED={"manifest":"d45390afe488225c74da991f5a00865143636ed9768e5f91abb7e6c2824009ad","lease":"001a58754a467f871cd9fa4727b706d88c7fb0adb2c69ccc09833b76d3fba250"}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def main():
 out=RUN/"postflight.json"
 if out.exists() or sha(RUN/"final-manifest.json")!=EXPECTED["manifest"] or sha(PACKAGE/"lease.consumed.json")!=EXPECTED["lease"]:raise SystemExit("lineage postflight divergente")
 snapshot=dict(LinuxGB10ResourceProbe(disk_path=RUN,samples=5,interval_seconds=2.0).snapshot());reasons=evaluate_resource_guard(snapshot,RuntimePolicy(mode="one_shot"));doc={"schema_version":"1.0","contract_version":"dq-pilot21-resident-postflight-v1","status":"POST_EXIT_HOST_STABLE" if not reasons else "POST_EXIT_HOST_UNSTABLE","recorded_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"final_manifest_sha256":EXPECTED["manifest"],"lease_consumed_sha256":EXPECTED["lease"],"snapshot":snapshot,"blocking_reasons":reasons,"worker_launches":1,"model_loads_completed":1,"generate_calls":2,"retry_permitted":False,"phase_c_authorized":False};write(out,doc);print(json.dumps({"status":doc["status"],"postflight_sha256":sha(out),"blocking_reasons":reasons,"generate_calls":2},sort_keys=True));return 0 if not reasons else 2
if __name__=="__main__":raise SystemExit(main())
