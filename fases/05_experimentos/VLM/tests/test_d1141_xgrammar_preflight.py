import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_dockerfile_is_derived_offline_pinned_and_does_not_overwrite_old_image():
 text=(ROOT/'docker/d1141-xgrammar/Dockerfile').read_text();assert text.startswith('FROM qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1');assert 'xgrammar==0.2.1' in text and 'apache-tvm-ffi==0.1.9' in text;assert '--no-index --no-deps' in text and 'sha256sum -c' in text
def test_preflight_checks_inside_container_and_before_weights():
 text=(ROOT/'fases/05_experimentos/VLM/scripts/preflight_d1141_xgrammar_container.py').read_text();assert "import xgrammar" in text and 'libxgrammar_bindings.so' in text and 'contrib/hf.py' in text;assert 'Qwen3VLForConditionalGeneration' not in text and 'from_pretrained(a.tokenizer' in text;assert "torch.cuda.is_initialized()" in text
def test_preflight_replays_contract_and_checks_worker_xgrammar_only():
 text=(ROOT/'fases/05_experimentos/VLM/scripts/preflight_d1141_xgrammar_container.py').read_text();assert 'compile_json_schema' in text and 'xgrammar_completed' in text and 'adversarial' in text;assert "'lmformatenforcer' in worker_text" in text and "'src.tfg_phase0.xgrammar_guidance' not in imports" in text and "'max_new_tokens=96' not in worker_text" in text
def test_preflight_release_if_present_is_pass_and_complete():
 path=Path('/tmp/opencode/d1141-xgrammar-preflight/preflight.json')
 if not path.exists():return
 doc=json.loads(path.read_text());assert doc['status']=='PASS';assert doc['identity']['xgrammar_version']=='0.2.1';assert doc['summary']['valid']==doc['summary']['xgrammar_completed']==985;assert doc['summary']['invalid']==599 and doc['summary']['adversarial_errors']==6;assert doc['summary']['maximum_valid_tokens']<=56 and doc['summary']['token_reserve']>=40 and doc['summary']['cuda_initialized'] is False
def test_runtime_wrapper_checks_xgrammar_and_preflight_before_delegating():
 text=(ROOT/'fases/05_experimentos/VLM/scripts/run_d1141_quality_gpu_worker.py').read_text();assert text.index('preflight(args.environment_preflight')<text.index('runpy.run_path');assert 'libxgrammar_bindings.so' in text and 'contrib/hf.py' in text;assert 'xgrammar_completed' in text and 'lmfe_fallback' in text
def test_v2_request_is_pending_and_hash_bound_to_image_preflight_and_workers():
 doc=json.loads((ROOT/'fases/05_experimentos/VLM/config/d1141_quality_gpu_pilot_v2.request.json').read_text());assert doc['status']=='pending_explicit_authorization' and doc['approved'] is False and doc['gpu_authorized'] is False;identity=doc['identity'];assert identity['image_id']=='sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df';assert identity['image_manifest_sha256']=='54911117a0fec58231cb9b1d53f2f149cd04b5beaefe23cf31b4356ca830b649';assert identity['preflight_sha256']=='abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39';assert identity['wrapper_worker_sha256']=='de36603d909c9d6781221b2dcc174803da81da00209bbd701fa6a87d34b7272a';assert doc['execution']['maximum_inferences']==12 and doc['execution']['retries']==0
