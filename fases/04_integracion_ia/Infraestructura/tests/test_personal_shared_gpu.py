"""Contrastes sin CUDA, modelos, carga artificial ni permisos de inferencia."""
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import personal_shared_gpu as gpu
healthy_sample = import_module("fases.04_integracion_ia.Backend.tests.test_dialogue_passive_window").healthy_sample
window = import_module("fases.04_integracion_ia.Infraestructura.tests.test_personal_memory_policy").window


def idle(*sizes):
    return dict(version=gpu.VERSION, driver=gpu.DRIVER, mode="Default", contexts=len(sizes),
                memory_mib=list(sizes), gpu_pct=0, memory_pct=0)


def test_quiet_baseline_never_authorizes_a_second_client_without_worker():
    baseline = idle(170)
    assert gpu.admitted(idle(170), baseline, gpu.MIN_AVAILABLE)
    assert not gpu.admitted(idle(170), baseline, gpu.MIN_AVAILABLE - 1)
    assert not gpu.admitted(idle(170, 1024), baseline, gpu.MIN_AVAILABLE)
    own = dict(idle(170, 1024), gpu_pct=100)
    assert gpu.admitted(own, baseline, 40 * gpu.GIB, worker=True)
    assert not gpu.admitted(own, baseline, 40 * gpu.GIB - 1, worker=True)
    assert not gpu.admitted(idle(171, 1024), baseline, gpu.MIN_AVAILABLE, worker=True)
    assert not gpu.admitted(idle(170, 200, 300), baseline, gpu.MIN_AVAILABLE, worker=True)
    assert not gpu.admitted(idle(170, 32769), baseline, gpu.MIN_AVAILABLE, worker=True)
    assert gpu.admitted(idle(170), idle(), gpu.MIN_AVAILABLE, worker=True)
    assert not gpu.admitted(idle(170), idle(), gpu.MIN_AVAILABLE)


@pytest.mark.parametrize("row", [
    idle(0), idle(-2), idle(1025), idle(170, 170), dict(idle(170), mode="Exclusive_Process"),
    dict(idle(170), gpu_pct=1), dict(idle(170), gpu_pct=-1), dict(idle(170), memory_pct=1),
    dict(idle(170), driver="otro"), dict(idle(170), contexts=0), dict(idle(170), contexts=True),
    dict(idle(170), version="desconocida"), idle(True),
])
def test_unqualified_baseline_is_rejected(row):
    assert not gpu.background(row)
    assert not gpu.admitted(row, idle(170), gpu.MIN_AVAILABLE)


@pytest.mark.parametrize("n,values", [([1, 0], "170"), ([1, 1], "N/A"), ([1, 1], "170\n170"),
                                       ([1, 1], "0\n1"), ([1, 1], "-12")])
def test_ambiguous_measurements_do_not_admit(n, values, monkeypatch):
    device = SimpleNamespace(count=Mock(side_effect=n))
    monkeypatch.setattr(gpu, "query", Mock(side_effect=[gpu.DRIVER + ", Default, 0, 0", values]))
    with pytest.raises(ValueError):
        gpu.measure(device)


def test_ordinary_window_requires_all_samples_with_memory_and_honest_count():
    strict, candidate = window(), window()
    candidate.host.ollama_models = list
    candidate.host.personal_device = gpu.SharedDevice(candidate.host, idle(170))
    for step in range(31):
        sample = dict(healthy_sample(step * 2 * 10**9), compute_contexts=1,
                      available_bytes=gpu.MIN_AVAILABLE, gpu_observation=idle(170))
        for monitor in (strict, candidate):
            monitor.observe(sample)
    assert not strict.samples
    assert len(candidate.evidence(now_ns=60*10**9, boot_id="boot", lease_revision=(1,))) == 31
    candidate.observe(dict(sample, monotonic_ns=62*10**9, compute_contexts=0))
    assert not candidate.samples
    candidate.observe(dict(sample, monotonic_ns=64*10**9, gpu_observation=dict(idle(170), memory_pct=2)))
    assert not candidate.samples
    candidate.observe(dict(sample, monotonic_ns=66*10**9, stagelease_owner=True))
    assert not candidate.samples
    candidate.observe(dict(sample, monotonic_ns=68*10**9, available_bytes=gpu.MIN_AVAILABLE-1))
    assert not candidate.samples


def test_protected_host_cannot_install_ordinary_policy():
    host = SimpleNamespace(ollama_models=list)
    with pytest.raises(ValueError):
        gpu.SharedDevice(host, idle(170)).install()
    assert not hasattr(host, "personal_device")


def test_only_own_verified_worker_can_explain_extra_context(monkeypatch):
    from src.tfg_phase0 import pgx_native_control_candidate as native
    host = SimpleNamespace(ollama_models=list, COUNTERS=["oom_kill"], CGROUPS="/fake")
    host.ProcSampleProvider = lambda: SimpleNamespace(sample=lambda **kw: dict(
        vmstat={"oom_kill": 0}, host_available_bytes=90*gpu.GIB))
    shared = gpu.SharedDevice(host, idle(170))
    occupancy = SimpleNamespace(count=lambda: 2)
    watcher = SimpleNamespace(poll=lambda t: [])
    monkeypatch.setattr(gpu, "measure", lambda _: dict(idle(170, 570), gpu_pct=17))
    verify = Mock(return_value=False)
    monkeypatch.setattr(native, "own_gpu_fds", verify)
    targets = {"own": (123, 456, watcher)}
    assert shared.sample("own", occupancy=occupancy, targets=targets)["cuda"]
    verify.return_value = True
    reading = shared.sample("own", occupancy=occupancy, targets=targets)
    assert reading["compute_context_count"] == 2 and reading["permitted_cuda_contexts"] == 1
    assert reading["own_device_descriptors"] and not reading["cuda"]
    assert shared.sample("other", occupancy=occupancy, targets=targets)["cuda"]
    watcher.poll = lambda t: [1]
    assert shared.sample("own", occupancy=occupancy, targets=targets)["cuda"]


def snapshot(start=0, reads=0):
    from research import dq_pilot56_host as host
    rows = [dict(monotonic_ns=(start + i*2) * 10**9, swap_used_bytes=4096,
                 vmstat={**dict.fromkeys(host.COUNTERS, 0), "pswpin": 1 if start else int(i >= 2) * reads})
            for i in range(5)]
    plan = {"operation_sha256": "a" * 64}
    return dict(samples=rows, blocking_vmstat_deltas={"pswpin": reads} if reads else {},
                host_available_bytes=gpu.MIN_AVAILABLE, memory_psi_avg10=0, foreign_cuda_processes=[],
                ollama_models=[], disk_free_bytes=host.POLICY.minimum_disk_free_bytes,
                exclusive_pipeline_checked=True, expected_operation_sha256=plan["operation_sha256"],
                verified_plan_sha256=host.digest(plan))


@pytest.mark.parametrize("event", ["clean", "deadline", "cancelled", "owner", "claim", "execution",
                                   "release", "reclaim", "swapout", "bridge", "oom", "gpu", "memory"])
def test_repeat_observation_does_not_dispatch_or_mask_a_veto(tmp_path, event):
    from datetime import datetime, timedelta, timezone
    from threading import Event
    from research import dq_pilot56_host as host
    initial, final = snapshot(reads=1), snapshot(9)
    plan = {"operation_sha256": "a" * 64}
    original = Mock(side_effect=[initial, final])
    owner = tmp_path / "owner.json"
    port = SimpleNamespace(lease=SimpleNamespace(owner=owner, root=tmp_path), cancelled=Event(),
                           packet=tmp_path / "packets" / plan["operation_sha256"],
                           output=tmp_path / "out", control=tmp_path / "control")
    if event == "owner":
        owner.touch()
    elif event in ("claim", "execution", "release"):
        (tmp_path / f"{plan['operation_sha256']}.{event}.json").touch()
    elif event == "cancelled":
        port.cancelled.set()
    elif event in ("reclaim", "swapout", "oom"):
        initial["samples"][-1]["vmstat"][dict(reclaim="pgsteal_direct", swapout="pswpout", oom="oom_kill")[event]] = 1
    elif event == "gpu":
        initial["foreign_cuda_processes"] = ["outside"]
    elif event == "memory":
        initial["host_available_bytes"] -= 1
    elif event == "bridge":
        final["samples"][0]["vmstat"]["pswpout"] = 1
    end = datetime.now(timezone.utc) + timedelta(seconds=1 if event=="deadline" else 60)
    observed = gpu.native_check(original, port, plan, end, host)
    assert observed is (final if event == "clean" else initial)
    assert original.call_count == (2 if event in ("clean", "bridge") else 1)
    if event == "clean":
        assert len(list(tmp_path.glob("espera-preflight-*.json"))) == 1
    assert not port.output.exists() and not port.control.exists()


def test_personal_runtime_is_bound_to_both_python_digests(monkeypatch):
    from scripts import personal_8080_case as case

    identity = dict(path="/usr/bin/python3.12", sha256=case.PERSONAL_PYTHON, parent_sha256=case.INSTALLED_PYTHON)
    monkeypatch.setattr(case, "personal_interpreter", lambda: identity)
    source = (case.ROOT / "scripts/ct2l_independent_worker.py").read_bytes()
    sealed = case.personal_runtime(source, identity).decode()
    assert f'and checksum(Path(sys.executable)) == "{case.PERSONAL_PYTHON}"' in sealed
    assert f'inventory["python_binary_sha256"] == "{case.INSTALLED_PYTHON}"' in sealed
    assert 'Path(sys.executable).absolute() == prefix / "bin/python"' in sealed
    with pytest.raises(ValueError):
        case.personal_runtime(source + b"\n", identity)
    with pytest.raises(ValueError):
        case.personal_runtime(source, dict(identity, sha256="0" * 64))


def test_review_image_keeps_worker_cpu_and_uses_an_exact_local_image(monkeypatch):
    from scripts import personal_8080_case as case

    worker = (case.ROOT / "scripts/personal_review_worker.py").read_bytes()
    result = case.review_cpu_worker(worker, case.REVIEW_CPU_IMAGE)
    assert result.replace(case.REVIEW_CPU_IMAGE.encode(), case.REVIEW_PARENT_IMAGE.encode()) == worker
    with pytest.raises(ValueError):
        case.review_cpu_worker(worker, "another-image")
    reply = SimpleNamespace(returncode=0, stdout=case.REVIEW_CPU_IMAGE + " arm64\n")
    monkeypatch.setattr(case.subprocess, "run", Mock(return_value=reply))
    assert case.review_cpu_image() == case.REVIEW_CPU_IMAGE
    for invalid in ("", case.REVIEW_CPU_IMAGE + " amd64", case.REVIEW_PARENT_IMAGE + " arm64"):
        reply.stdout = invalid
        with pytest.raises(ValueError):
            case.review_cpu_image()
