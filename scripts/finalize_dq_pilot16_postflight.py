#!/usr/bin/env python3
"""Publica postflight estable DQ-PILOT.16 tras fallo sin generación."""
from __future__ import annotations
import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import LinuxGB10ResourceProbe,RuntimePolicy,evaluate_resource_guard  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
RUN=Path("/tmp/opencode/dq-pilot15-h27-phase-a-run-v1");PACKAGE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1")
EXPECTED={"manifest":"a63937352eff2e92b66539d6b00610284e7495e3a56366e889049a71d242e744","consumed":"a9d860348790db32b7fa15c78531c9ec7eafba17191e05cf86daf1e9776a8098"}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def main():
 output=RUN/"postflight.json"
 if output.exists() or sha(RUN/"final-manifest.json")!=EXPECTED["manifest"] or sha(PACKAGE/"authorization.consumed.json")!=EXPECTED["consumed"]:raise SystemExit("lineage/postflight divergente")
 snapshot=dict(LinuxGB10ResourceProbe(disk_path=RUN,samples=5,interval_seconds=2.0).snapshot());reasons=evaluate_resource_guard(snapshot,RuntimePolicy(mode="one_shot"))
 doc={"schema_version":"1.0","contract_version":"dq-pilot16-postflight-v1","status":"POST_EXIT_HOST_STABLE" if not reasons else "POST_EXIT_HOST_UNSTABLE","recorded_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"final_manifest_sha256":EXPECTED["manifest"],"authorization_consumed_sha256":EXPECTED["consumed"],"snapshot":snapshot,"blocking_reasons":reasons,"model_loads_completed":0,"generate_calls":0,"inferences":0,"retry_permitted":False}
 write(output,doc);print(json.dumps({"status":doc["status"],"postflight_sha256":sha(output),"blocking_reasons":reasons,"generate_calls":0},sort_keys=True));return 0 if not reasons else 2
if __name__=="__main__":raise SystemExit(main())
