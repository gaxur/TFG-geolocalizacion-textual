from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_authorizer_pins_v8_and_consumed_v7_authorization():
 s=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/authorize_dq_dev616_h27_v8.py').read_text();assert "'manifest.json':'24caa1d9" in s and "'profile.json':'772044f1" in s and "supersedes_consumed_authorization_sha256':'e19efef2" in s and "maximum_calls':1" in s and "automatic_retries':0" in s
def test_supervisor_is_bounded_one_shot_without_fallback():
 s=(ROOT/'scripts/run_dq_dev616_h27_v8.py').read_text();assert 'time.perf_counter()-started>240' in s and "maximum_physical_calls':1" in s and "fallback_permitted':False" in s and "authorization_consumed':True" in s
def test_supervisor_uses_frozen_v8_docker_command():
 s=(ROOT/'scripts/run_dq_dev616_h27_v8.py').read_text();assert 'from scripts.run_dq_dev615_visual_docker import docker_command' in s and "docker_command(mode='execute'" in s
