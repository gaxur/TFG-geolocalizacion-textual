#!/usr/bin/env python3
"""Worker genérico DQ-Pilot v17; normaliza/valida contratos antes de Torch."""
from __future__ import annotations
import argparse,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator  # noqa:E402
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,DQPilotRuntimeError,LinuxGB10ResourceProbe,RuntimePolicy,TransformersGB10Backend,load_and_validate_request,validate_authorization  # noqa:E402
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import digest  # noqa:E402

DIRECT_H27 = 'h27_direct_cuda'


def select_weight_load(request, host_monitor, prior, manifest, prior_sha256):
    """(Variante, secuencial, CPU→CUDA); la variante explícita solo vale para Q1 diagnóstica."""
    live = bool(host_monitor and request['session_id'].startswith('dq-iterative-'))
    if 'weight_load_variant' not in prior:
        return ('cpu_safetensors_mmap_then_cuda', True, True) if live else ('default_direct_cuda', False, False)
    plan = manifest.get('plan', {})
    if not (prior['weight_load_variant'] == DIRECT_H27 and live and request['round_index'] == 0
            and plan.get('mode') == 'real' and plan.get('stage') == 'E0'
            and plan.get('session_id') == request['session_id']
            and plan.get('operation_sha256') == prior.get('operation_sha256') == host_monitor
            and 'diagnostic_launcher' in plan.get('files', {}) and plan['files'].get('prior') == prior_sha256
            and manifest == dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False)):
        raise SystemExit('variante de carga sin sello diagnóstico Q1 válido')
    # H27 no forzó la ruta secuencial ni construyó un modelo CPU intermedio.
    return DIRECT_H27, False, False


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for name in ("request","authorization","runtime","normalized-runtime","panel","ranking","lineage","preflight","source-package-manifest","failed-run-manifest","launch-envelope","outcome-schema"):p.add_argument("--"+name,type=Path,required=True)
 p.add_argument("--checkpoint-root",type=Path,required=True);p.add_argument("--output-root",type=Path,required=True);p.add_argument("--validate-only",action="store_true");p.add_argument("--host-monitor",metavar="OPERATION_SHA256");a=p.parse_args()
 forbidden_before=set(sys.modules)&{"torch","transformers","PIL"}
 if forbidden_before:raise SystemExit("dependencias de modelo importadas antes de validar")
 request,request_sha=load_and_validate_request(a.request);runtime_spec=load_runtime_manifest(a.runtime);normalized=runtime_spec.document()
 if json.loads(a.normalized_runtime.read_text())!=normalized:raise SystemExit("runtime normalizado divergente")
 schema=json.loads((ROOT/"schemas/dq_pilot_runtime_manifest_v2.schema.json").read_text());errors=list(Draft202012Validator(schema).iter_errors(normalized))
 if errors:raise SystemExit("runtime normalizado no cumple schema: "+errors[0].message)
 auth=json.loads(a.authorization.read_text());launch=json.loads(a.launch_envelope.read_text());auxiliary={name:sha(a.checkpoint_root/name) for name in ("config.json","generation_config.json","preprocessor_config.json","tokenizer_config.json","chat_template.jinja","model.safetensors.index.json")}
 identities={"runtime_sha256":sha(a.runtime),"runtime_implementation_sha256":sha(ROOT/"research/dq_pilot_gb10_runtime_v1.py"),"normalized_runtime_sha256":sha(a.normalized_runtime),"checkpoint_manifest_sha256":sha(a.checkpoint_root/"atlas-checkpoint-manifest.json"),"checkpoint_root":str(a.checkpoint_root),"checkpoint_auxiliary_sha256":auxiliary,"worker_sha256":sha(Path(__file__)),"execution_supervisor_sha256":launch["supervisor_sha256"],"panel_artifact_sha256":sha(a.panel),"ranking_artifact_sha256":sha(a.ranking),"panel_ranking_lineage_sha256":sha(a.lineage),"configuration_sha256":sha(a.runtime),"preflight_sha256":sha(a.preflight),"source_package_manifest_sha256":sha(a.source_package_manifest),"failed_run_manifest_sha256":sha(a.failed_run_manifest)}
 if launch!={"schema_version":"1.0","contract_version":"dq-pilot17-launch-envelope-v1","authorization_sha256":sha(a.authorization),"request_sha256":request_sha,"worker_sha256":identities["worker_sha256"],"supervisor_sha256":auth["execution_supervisor_sha256"],"output_root":str(a.output_root),"one_shot":True}:raise SystemExit("launch envelope divergente")
 validate_authorization(auth,request_sha256=request_sha,runtime_sha256=identities["runtime_sha256"],runtime_implementation_sha256=identities["runtime_implementation_sha256"],checkpoint_manifest_sha256=identities["checkpoint_manifest_sha256"],worker_sha256=identities["worker_sha256"],execution_supervisor_sha256=identities["execution_supervisor_sha256"],panel_artifact_sha256=identities["panel_artifact_sha256"],ranking_artifact_sha256=identities["ranking_artifact_sha256"],configuration_sha256=identities["configuration_sha256"],preflight_sha256=identities["preflight_sha256"],source_panel_sha256=request["source_panel_sha256"],source_ranking_sha256=request["source_ranking_sha256"],output_root=str(a.output_root),normalized_runtime_sha256=identities["normalized_runtime_sha256"],checkpoint_root=identities["checkpoint_root"],checkpoint_auxiliary_sha256=identities["checkpoint_auxiliary_sha256"],panel_ranking_lineage_sha256=identities["panel_ranking_lineage_sha256"],source_package_manifest_sha256=identities["source_package_manifest_sha256"],failed_run_manifest_sha256=identities["failed_run_manifest_sha256"],mode="one_shot",require_approved=not a.validate_only)
 variant,sequential_weight_load,cpu_mmap_then_cuda=select_weight_load(request,a.host_monitor,json.loads(a.failed_run_manifest.read_text()),json.loads(a.source_package_manifest.read_text()),identities["failed_run_manifest_sha256"])
 if set(sys.modules)&{"torch","transformers","PIL"}:raise SystemExit("preflight importó dependencias de modelo")
 if a.output_root.exists():raise SystemExit("output-root preexistente")
 if a.validate_only:
  print(json.dumps({"status":"DQ_PILOT17_DEEP_STATIC_VALIDATION_PASS","query_id":request["query_id"],"round_index":request["round_index"],"runtime_contract":runtime_spec.contract_version,"weight_load_variant":variant,"model_loads":0,"generate_calls":0,"gpu_used":False},sort_keys=True));return 0
 os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
 observer=None
 if a.host_monitor:
  from functools import partial
  from research.dq_pilot56_host import monitored_ollama
  observer=partial(monitored_ollama,a.authorization.parent/"monitor.jsonl",a.host_monitor)
 print(json.dumps({"event":"DQ_PILOT17_WEIGHT_LOAD_SELECTED","weight_load_variant":variant,"monotonic_ns":time.monotonic_ns()}),flush=True)
 backend=TransformersGB10Backend(model_root=a.checkpoint_root,runtime_manifest=runtime_spec,sequential_weight_load=sequential_weight_load,cpu_mmap_then_cuda=cpu_mmap_then_cuda);outcome=json.loads(a.outcome_schema.read_text());runtime=DQPilotRuntime(backend=backend,probe=LinuxGB10ResourceProbe(disk_path=a.output_root.parent,ollama_observer=observer),policy=RuntimePolicy(mode="one_shot"),outcome_schema=outcome)
 try:runtime.execute(request_path=a.request,authorization=auth,operation_root=a.output_root,identities=identities)
 except DQPilotRuntimeError as error:print(json.dumps({"status":"DQ_PILOT17_WORKER_FAILED","code":error.code,"stage":error.stage},sort_keys=True),file=sys.stderr);return 2
 return 0
if __name__=="__main__":raise SystemExit(main())
