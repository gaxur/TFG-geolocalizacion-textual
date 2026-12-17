"""Contratos de PGX sin credenciales, CUDA ni conexiones salientes."""
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib import import_module
import json
import os
from types import SimpleNamespace

import pytest

from scripts import inspect_codex_observer_quota as quota
from src.tfg_phase0 import pgx_shared_gpu as gpu, pgx_supervisor_broker as broker
from src.tfg_phase0.pgx_supervisor_dispatch import Denied

examples = import_module("fases.05_experimentos.Evaluacion_factorial.run_factorial_fixture")

network = import_module("fases.04_integracion_ia.Observador.aprovisionar")
BASE = dict(version=gpu.readings.VERSION, driver=gpu.readings.DRIVER, mode="Default", contexts=1,
            memory_mib=[170], gpu_pct=0, memory_pct=0)


def permission():
    now = datetime.now(timezone.utc)
    return dict(purpose="atlas_development", scope_sha256="b"*64, policy=gpu.policy(BASE),
                starts_at=(now - timedelta(minutes=1)).isoformat(), expires_at=(now + timedelta(minutes=10)).isoformat())


@pytest.mark.parametrize("patch", [dict(contexts=True), dict(contexts=2), dict(memory_mib=[1025]), dict(memory_mib=[True]),
                                   dict(memory_mib=[0]), dict(gpu_pct=1), dict(driver="other"), dict(memory_pct=1)])
def test_shared_requires_bounded_idle_background(patch):
    with pytest.raises(Denied):
        gpu.policy({**BASE, **patch})


def test_permit_separates_probe_from_session_and_expires():
    args = dict(scope_sha256="b"*64, purpose="atlas_development")
    for patch in (dict(purpose="cuda_driver_probe"), dict(scope_sha256="a"*64),
                  dict(expires_at="2025-01-01T00:00:00Z"),
                  dict(policy={**gpu.policy(BASE), "development_only": False})):
        with pytest.raises(Denied):
            gpu.SharedWindow({**permission(), **patch}, **args)
    with pytest.raises(Denied):
        gpu.SharedWindow(permission(), **args).check_time(900)
    expired = gpu.SharedWindow({**permission(), "starts_at":"2024-01-01T00:00:00Z",
                                "expires_at":"2025-01-01T00:00:00Z"}, **args)
    with pytest.raises(Denied):
        expired.check_time()


def test_scoped_gb10_uses_real_counts_live_worker_and_returns_to_background(tmp_path, monkeypatch):
    window = gpu.SharedWindow(permission(), scope_sha256="b"*64, purpose="atlas_development")
    row = BASE.copy()
    memory = {"vmstat": {}, "memory_psi_avg10": 0, "host_available_bytes": 100 * 2**30}
    host = SimpleNamespace(ProcSampleProvider=lambda: SimpleNamespace(sample=lambda **kw: memory),
                           COUNTERS=(), CGROUPS=tmp_path, _sample=None, _cuda_pids=None, ollama_models=list,
                           _other_pipeline_absent=lambda: True)
    telemetry = broker.ScopedHostTelemetry(host, tmp_path, 0, None, shared=window)
    monkeypatch.setattr(window, "read", lambda _: row.copy())
    monkeypatch.setattr(gpu.readings, "available_bytes", lambda: memory["host_available_bytes"])
    monkeypatch.setattr(broker, "pipeline_absent", lambda *a, **k: True)
    monkeypatch.setattr(broker, "own_gpu_fds", lambda *a, alive: alive())
    with telemetry.monitor():
        assert not host._cuda_pids() and host._sample()["compute_context_count"] == 1
        memory["host_available_bytes"] = 71 * 2**30
        assert host._cuda_pids() and host._sample()["cuda"]
        memory["host_available_bytes"] = 100 * 2**30
        row.update(contexts=2, memory_mib=[170, 500], gpu_pct=62)
        assert host._sample("/own")["cuda"]
        identity = {"cgroup_path": "/own", "pid": os.getpid()}
        telemetry.register(identity)
        assert host._sample("/other")["cuda"]
        own = host._sample("/own")
        assert own["compute_context_count"] == 2 and own["permitted_cuda_contexts"] == 1
        assert own["own_device_descriptors"] and own["cuda"] == [] and own["gpu_permission_sha256"] == window.seal
        for changes in (dict(memory_mib=[171, 500]), dict(memory_mib=[170, 32769]),
                        dict(contexts=3, memory_mib=[170, 500, 300])):
            row.update(changes)
            assert host._sample("/own")["cuda"]
        telemetry.unregister(identity)
        row.update(BASE)
        assert not host._sample()["cuda"]
        row["memory_pct"] = 2
        assert host._sample()["cuda"]
    assert not hasattr(host, "personal_device") and host._sample is None


def test_preparation_does_not_authorize_or_contact_hosts(tmp_path, monkeypatch):
    monkeypatch.setattr(network.socket, "create_connection", lambda *a, **k: pytest.fail("No conectar"))
    config = network.manifest("10.0.0.1", "10.0.0.2", "8.8.8.8")
    assert config["allow_https"] == ["auth.openai.com", "chatgpt.com"] and config["observer_uid"] == 995
    assert {v["port"] for v in config["deny_probes"].values()} == {8080, 443}
    for addresses in (("127.0.0.53", "10.0.0.2", "8.8.8.8"), ("10.0.0.2", "10.0.0.2", "8.8.8.8"),
                      ("10.0.0.1", "127.0.0.2", "8.8.8.8"), ("10.0.0.1", "10.0.0.2", "192.0.2.1")):
        with pytest.raises(ValueError):
            network.manifest(*addresses)
    path = tmp_path / "manifest"
    with ExitStack() as undo:
        network.install(path, network.encode(config), undo)
        assert json.loads(path.read_bytes()) == config
    assert not path.exists()


def test_no_implicit_authority_from_preview():
    raw = network.encode(dict(expected=dict(component="cuda_driver_probe"), gpu_policy=gpu.policy(BASE),
                              launch_authority=False, cuda_initializations=1, model_loads=0, downloads=0, tokens=0))
    with pytest.raises(ValueError):
        network.probe_permission(raw, "0"*64)
    assert network.probe_permission(raw, sha256(raw).hexdigest())["purpose"] == "cuda_driver_probe"
    raw = network.encode({**json.loads(raw), "model_loads": 1})
    with pytest.raises(ValueError):
        network.probe_permission(raw, sha256(raw).hexdigest())


@pytest.mark.parametrize("extra", [{"rateLimitReachedType": "usage_limit_reached"}, {"limitId": "other"}])
def test_percent_does_not_override_server_limit(extra):
    with pytest.raises(ValueError):
        quota.read_windows({"rateLimits": {"primary": {"usedPercent": 1}, **extra}})


def test_madrid_transition_requires_complete_cpu_identity():
    from scripts import pgx_native_ct2l as ct, qualify_ordinary_ct2l_cpu as qualification

    payload = dict(profile=ct.CPU_PROFILE, candidate_order_sha256=ct.MADRID_ORDER,
                   embedding_sha256=ct.MADRID_MATRIX, text="A public park.", text_sha256=ct.text_digest("A public park."),
                   assets={k: {"path": str(ct.MADRID_PROFILE) if k == "profile" else k, "sha256": v}
                           for k, v in ct.MADRID_ASSETS.items()})
    expected = dict(input=payload, input_sha256=ct.digest(payload), configuration_sha256=ct.MADRID_ASSETS["profile"],
                    component="crosstext2loc", policy_sha256=ct.visual.POLICY_SHA256, ground_truth_used=False, mode="real")
    plan = ct.build(expected, files=ct.MADRID_ASSETS, image_id=None)
    assert plan == qualification.build(ct, expected, files=ct.MADRID_ASSETS, image_id=None)
    assert plan["maximum_launches"] == 1 and plan["memory_swap_max_bytes"] == 0
    for changes in (dict(profile=ct.GPU_PROFILE), dict(candidate_order_sha256="0"*64),
                    dict(embedding_sha256="0"*64),
                    dict(assets=dict(payload["assets"], profile=dict(payload["assets"]["profile"], path="/otro")))):
        altered = dict(payload, **changes)
        with pytest.raises(ValueError):
            ct.inputs(dict(expected, input=altered, input_sha256=ct.digest(altered)))
    with pytest.raises(ValueError):
        ct.inputs(dict(expected, configuration_sha256=ct.QUALIFIED_ASSETS["profile"]))


@pytest.mark.parametrize("stage", ["qwen", "f53", "vlm"])
def test_qwen_publication_never_links_or_replaces(tmp_path, monkeypatch, stage):
    from scripts import pgx_native_qwen, qwen_gb10_supervised_text, qwen_vl_gb10_supervised

    publish_worker = {
        "qwen": pgx_native_qwen.publish_worker,
        "f53": qwen_gb10_supervised_text.independent_runtime_checks().publish_worker,
        "vlm": qwen_vl_gb10_supervised.independent_helper().publish_worker,
    }[stage]

    monkeypatch.setattr(os, "link", lambda *a, **k: pytest.fail("No se permiten enlaces duros"))
    target = tmp_path / "receipt.json"
    publish_worker(target, b"uno")
    with pytest.raises(FileExistsError):
        publish_worker(target, b"dos")
    alias = tmp_path / "alias"
    alias.symlink_to(target)
    with pytest.raises(FileExistsError):
        publish_worker(alias, b"dos")
    assert set(tmp_path.iterdir()) == {target, alias} and target.read_bytes() == b"uno"
    assert target.stat().st_nlink == 1 and target.stat().st_mode & 0o077 == 0


def test_cuda_discovery_is_individual_and_read_only(tmp_path, monkeypatch):
    from pathlib import Path
    from scripts import pgx_mount_worker as mounted

    calls = []
    monkeypatch.setattr(mounted, "cuda_confinement", lambda: True)
    monkeypatch.setattr(mounted, "bind", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(Path, "resolve", lambda path, **k: (
        Path("/sys/devices/pci/000f:01:00.0/numa_node") if path.name == "numa_node" else path))
    monkeypatch.setattr(Path, "is_file", lambda path: True)
    monkeypatch.setattr(Path, "read_bytes", lambda path: b"profile")
    monkeypatch.setattr(mounted, "sha256", lambda data: SimpleNamespace(hexdigest=lambda: mounted.NVIDIA_METADATA_SHA))
    mounted.cuda_metadata(tmp_path)
    assert len(calls) == len(set(mounted.CUDA_READ_ONLY)) == 13
    assert {str(a[1].relative_to(tmp_path)) for a, _ in calls} == set(mounted.CUDA_READ_ONLY)
    assert all(not k.get("write") and not k.get("tree") and not k.get("device") for _, k in calls)
    assert not any(name.startswith(("proc/1/", "sys/kernel/", "dev/")) for name in mounted.CUDA_READ_ONLY)


def test_observer_dns_is_local_and_non_recursive(monkeypatch):
    import struct
    relay = import_module("fases.04_integracion_ia.Observador.egreso_aislado")
    monkeypatch.setattr(relay, "resolve", lambda *a: pytest.fail("DNS no debe reenviar paquetes"))
    names = {name: "192.0.2.77" for name in relay.HOSTS}

    def query(name, kind=1):
        wire = b"".join(bytes([len(part)]) + part.encode() for part in name.split(".")) + b"\0"
        return struct.pack("!6H", 17, 0x0100, 1, 0, 0, 0) + wire + struct.pack("!HH", kind, 1)

    for name in relay.HOSTS:
        reply = relay.dns_reply(query(name), names)
        assert reply.endswith(b"\xc0\x00\x02\x4d") and reply[6:8] == b"\0\1"
        assert relay.dns_reply(query(name, 28), names)[6:8] == b"\0\0"
    assert relay.dns_reply(query("chatgpt.com.invalid"), names)[3] & 15 == 5
    with pytest.raises(ValueError):
        relay.dns_reply(b"\x00" * 2048, names)


def test_no_host_network_or_new_sonda(monkeypatch):
    relay = import_module("fases.04_integracion_ia.Observador.egreso_aislado")
    with pytest.raises(ValueError):
        relay.deliver(None, "192.0.2.1", {}, os.stat("/proc/self/ns/net").st_ino)
    monkeypatch.setattr(network.sys, "argv", ["provision", "--aplicar", "--sonda-sha256", "0"*64])
    with pytest.raises(ValueError, match="consumida"):
        network.main()


def test_control_reuses_one_authorized_address_without_deploying_it(monkeypatch):
    # Dos direcciones ficticias a efectos de la prueba. No se abre ningún socket.
    def answers(cmd, **kwargs):
        assert cmd[-2] in network.HOSTS and cmd[-1] == "A" and cmd[-3] == "@10.0.0.1"
        return SimpleNamespace(stdout="23.0.0.1\n23.0.0.2\n")
    monkeypatch.setattr(network.subprocess, "run", answers)
    monkeypatch.setattr(network.socket, "create_connection", lambda *a, **k: pytest.fail("No conectar"))
    config, names, host = network.controls("10.0.0.1", "10.0.0.2")
    assert host in network.HOSTS and sorted(names) == network.HOSTS
    assert config["deny_probes"]["outside_allowlist"]["address"] == "23.0.0.1"
    assert set(names.values()) == {"23.0.0.2"}


@pytest.mark.parametrize("reply", ["", "23.0.0.1\n", "23.0.0.1\n10.0.0.1\n", "23.0.0.1\n224.0.0.2\n"])
def test_reject_ambiguous_control_or_internal_answer(monkeypatch, reply):
    monkeypatch.setattr(network.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=reply))
    with pytest.raises(ValueError):
        network.controls("10.0.0.1", "10.0.0.2")


@pytest.mark.parametrize("status", [0, 110, 111, 13])
def test_isolated_observer_requires_no_route(monkeypatch, status):
    from pathlib import Path
    relay = import_module("fases.04_integracion_ia.Observador.egreso_aislado")
    monkeypatch.setattr(Path, "read_text", lambda p: "a\nb\nlo: 0\n" if p.name == "dev" else "header\n")
    class Channel:
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            pass
        def settimeout(self, timeout):
            pass
        def connect_ex(self, endpoint):
            return status
    monkeypatch.setattr(relay.socket, "socket", lambda *args: Channel())
    with pytest.raises(ValueError):
        relay.check_isolation(network.manifest("10.0.0.1", "10.0.0.2", "23.0.0.1"))


def test_reject_secondary_device_before_egress(monkeypatch):
    from pathlib import Path
    relay = import_module("fases.04_integracion_ia.Observador.egreso_aislado")
    monkeypatch.setattr(Path, "read_text", lambda p: "a\nb\nlo: 0\neth0: 0\n")
    monkeypatch.setattr(relay.socket, "socket", lambda *a: pytest.fail("No conectar"))
    with pytest.raises(ValueError):
        relay.check_isolation(network.manifest("10.0.0.1", "10.0.0.2", "23.0.0.1"))


def test_visual_supervisor_rejects_another_prompt_before_opening_port(tmp_path, monkeypatch):
    from scripts import pgx_native_vlm as vlm

    cache = tmp_path / "qwen_visual_feature_cache.py"
    cache.write_bytes(b"cache")
    gate = cache.with_name("visual_quality_gate.py")
    validator = sha256(b"v14").hexdigest()
    files = {str(cache): sha256(b"cache").hexdigest(), str(gate): validator}
    expected = {"input": {"cache": str(cache), "independent_runtime": {}}}
    plan = {"files": files, "independent_runtime": {}, "timeout_seconds": vlm.native.TIMEOUT,
            "cgroup_memory_max": vlm.native.MEMORY_MAX}
    assert vlm.check_gate_binding(expected, plan, validator) == cache
    adapter = vlm.Adapter.__new__(vlm.Adapter)
    adapter.gate_sha256 = sha256(b"otro").hexdigest()
    monkeypatch.setattr(adapter, "refinement_packet", lambda *args: (tmp_path, expected, plan, {}))
    monkeypatch.setattr(vlm.native, "build", lambda *args, **kwargs: plan)
    monkeypatch.setattr(adapter, "create_port", lambda *a, **k: pytest.fail("Puerto prematuro"))
    with pytest.raises(Denied, match="PGX_VLM_VALIDATOR_DIVERGENT"):
        adapter._operation("key", {"scope": {"timeout_seconds": vlm.native.TIMEOUT}}, None)
    cache.write_bytes(b"cambio")
    with pytest.raises(Denied, match="PGX_VLM_VALIDATOR_DIVERGENT"):
        vlm.check_gate_binding(expected, plan, validator)


def test_supervisor_package_requires_v14_workers_and_validator(tmp_path, monkeypatch):
    builder = import_module("fases.04_integracion_ia.Infraestructura.preparar_supervisor_operativo")
    gate, reviewer = tmp_path / "visual_quality_gate.py", tmp_path / "personal_review_worker.py"
    gate.write_bytes(b"gate")
    reviewer.write_bytes(b"reviewer")
    with pytest.raises(ValueError, match="otro perfil"):
        builder.v14_components(gate, reviewer)
    monkeypatch.setattr(builder, "V14_GATE_SHA256", sha256(b"gate").hexdigest())
    with pytest.raises(ValueError, match="otro perfil"):
        builder.v14_components(gate, reviewer)
    monkeypatch.setattr(builder, "V14_REVIEWER_SHA256", sha256(b"reviewer").hexdigest())
    worker = tmp_path / "ct2l_independent_worker.py"
    worker.write_bytes(b"worker")
    with pytest.raises(ValueError, match="otro perfil"):
        builder.v14_components(gate, reviewer)
    monkeypatch.setattr(builder, "V14_CT2L_SHA256", sha256(b"worker").hexdigest())
    assert builder.v14_components(gate, reviewer) == {
        "release/src/tfg_phase0/visual_quality_gate.py": b"gate",
        "release/scripts/personal_review_worker.py": b"reviewer",
        "release/scripts/ct2l_independent_worker.py": b"worker",
    }
    other = tmp_path / "alias"
    other.symlink_to(gate)
    with pytest.raises(ValueError, match="indirecta"):
        builder.v14_components(other, reviewer)
    with pytest.raises(ValueError, match="otro perfil"):
        builder.v14_components(reviewer, gate)


def test_supervisor_review_runtime_uses_provisioned_lease_only_in_package(tmp_path):
    builder = import_module("fases.04_integracion_ia.Infraestructura.preparar_supervisor_operativo")
    original = builder.ROOT / builder.REVIEW_RUNTIME
    before = original.read_bytes()
    runtime = builder.provision_review_runtime(original, tmp_path)
    assert runtime.count(b"StageLease.for_provisioned_host(") == 3
    assert b"StageLease.for_host()" not in runtime and original.read_bytes() == before
    changed = tmp_path / "runtime.py"
    changed.write_bytes(before + b"\n")
    with pytest.raises(ValueError):
        builder.provision_review_runtime(changed, tmp_path)


def test_account_and_operational_observer_use_same_egress_profile():
    from pathlib import Path
    from scripts import run_pgx_session_observer as dev

    settings = network.manifest("10.0.0.1", "10.0.0.2", "23.0.0.1")
    dev.check_egress_profile(settings)
    assert dev.QUOTA_PROBE == Path(quota.__file__).resolve()
    assert sha256(dev.QUOTA_PROBE.read_bytes()).hexdigest() == dev.QUOTA_PROBE_SHA256
    for field in ({"observer_uid": 994}, {"allow_https": [*network.HOSTS, "otro.invalid"]},
                  {"network_namespace": "/proc/self/ns/net"}):
        with pytest.raises(ValueError):
            dev.check_egress_profile({**settings, **field})
    for lan, external in ((443, 443), (8080, 8080), (443, 8080), (8081, 443)):
        probes = {"lan": {"port": lan}, "outside_allowlist": {"port": external}}
        with pytest.raises(ValueError):
            dev.check_egress_profile({**settings, "deny_probes": probes})


def test_generation_probe_bound_to_installed_account_without_login(tmp_path):
    from pathlib import Path
    driver = import_module("fases.04_integracion_ia.Observador.validar_generacion")
    assert set(driver.sources(Path(__file__).resolve().parents[4])) == set(driver.APPROVED)
    for mode in ("--cuota", "--uso-incluido-verificado"):
        invocation = driver.command(mode)
        assert "--uid=atlas-observer" in invocation
        assert "--property=NetworkNamespacePath=/run/atlas-tfg/observer-netns" in invocation
        assert "--property=ProtectHome=yes" in invocation and "--property=CapabilityBoundingSet=" in invocation
        assert not any("login" in part or "/home/dataai" in part for part in invocation)
        assert any("StateDirectory=" in part for part in invocation) == (mode != "--cuota")
    with pytest.raises(ValueError):
        driver.command("--cuenta")
    with pytest.raises(ValueError):
        driver.unpack({"../recurso": "otro"}, tmp_path)


@pytest.mark.parametrize("event", ["ok", "exhausted", "inconsistent", "interrupted", "quota_after"])
def test_account_generation_single_call_and_recovery(tmp_path, event):
    driver = import_module("fases.04_integracion_ia.Observador.validar_generacion")
    calls, windows = [], []

    def generate(context, images):
        assert images == [("fixture", driver.stimulus())] and not context["prior_turns"]
        assert len(context["current_questions"]) == 2
        calls.append(True)
        if event == "interrupted":
            raise TimeoutError
        choice = {"selected": ["s2" if event == "inconsistent" else "s1"], "unconfirmed": [1]}
        return choice, {"input_tokens": 40, "output_tokens": 7, "private": "omitido"}

    def read():
        windows.append(True)
        if event == "quota_after" and len(windows) == 2:
            raise TimeoutError
        return {"codex/secondary": 0 if event == "exhausted" else 80}

    if event == "exhausted":
        with pytest.raises(ValueError):
            driver.probe(tmp_path, generate, read)
        assert not calls and not (tmp_path / "intento.json").exists()
        return
    if event in ("interrupted", "quota_after"):
        with pytest.raises(TimeoutError):
            driver.probe(tmp_path, generate, read)
        if event == "interrupted":
            with pytest.raises(RuntimeError, match="No se repite"):
                driver.probe(tmp_path, generate, read)
            assert calls == [True]
            return
    else:
        first = driver.probe(tmp_path, generate, read)
        assert first["new_calls"] == 1
    cached = driver.probe(tmp_path, generate, read)
    assert cached["new_calls"] == 0 and not cached["certifies_b11"] and calls == [True]
    assert cached["expected_answer_and_abstention"] == (event != "inconsistent")
    assert "private" not in cached["usage"]
    assert not any("puerta" in p.read_text() or "omitido" in p.read_text() for p in tmp_path.glob("*.json"))
    (tmp_path / "resultado.json").write_text("{}")
    with pytest.raises(ValueError):
        driver.probe(tmp_path, generate, read)
    assert calls == [True]


def test_transport_authenticates_first_and_uses_seekable_input(monkeypatch):
    driver = import_module("fases.04_integracion_ia.Observador.validar_generacion")
    payload = b"x" * 256_000
    history = []

    def run(argv, **kwargs):
        history.append(argv)
        assert "input" not in kwargs and kwargs["timeout"] > 0
        if len(history) == 1:
            assert argv == ["/usr/bin/sudo", "-v"] and "stdin" not in kwargs
        else:
            assert argv[:3] == ["/usr/bin/sudo", "-n", "/usr/bin/systemd-run"]
            stream = kwargs["stdin"]
            assert stream.seekable() and stream.read() == payload
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(driver.subprocess, "run", run)
    assert driver.launch("--cuota", payload) == 0
    assert len(history) == 2

    def refuse(argv, **kwargs):
        assert argv == ["/usr/bin/sudo", "-v"]
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(driver.subprocess, "run", refuse)
    with pytest.raises(SystemExit, match="sin lanzar"):
        driver.launch("--uso-incluido-verificado", payload)


def test_quota_confirms_profile_without_exporting_account_or_payment_data():
    from src.tfg_phase0.factorial_observer import OBSERVER_MODEL, OBSERVER_EFFORT
    assert quota.MODEL == OBSERVER_MODEL == "gpt-6.1-terra" and quota.EFFORT == OBSERVER_EFFORT == "low"
    user = {"type": "chatgpt", "planType": "pro", "email": "privado"}
    model = {"model": quota.MODEL, "inputModalities": ["text", "image"],
             "supportedReasoningEfforts": [{"reasoningEffort": "low"}]}
    bucket = {"planType": "pro", "credits": {"hasCredits": False, "balance": "privado"}}
    windows = {"codex/secondary": {"remaining_percent": 91}}

    def read(who=user, config=quota.SETTINGS, items=None, limits=bucket):
        profile = quota.check_profile({"account": who}, config, [model] if items is None else items,
                                      {"rateLimits": limits})
        assert "privado" not in json.dumps(profile)
        return quota.require_included_profile({"windows": windows, "profile": profile})

    assert read() == windows
    for changes in ({"who": dict(user, type="apiKey")}, {"who": dict(user, planType="team")},
                    {"config": dict(quota.SETTINGS, model_reasoning_effort="high")},
                    {"config": dict(quota.SETTINGS, model_provider="otro")},
                    {"items": []}, {"items": [dict(model, inputModalities=["text"])]},
                    {"items": [dict(model, supportedReasoningEfforts=[])]},
                    {"limits": dict(bucket, credits={"hasCredits": True})}):
        with pytest.raises(ValueError):
            read(**changes)


def test_reconcile_separate_visual_request_no_retry(tmp_path):
    from src.tfg_phase0.factorial_observer import private_write
    driver = import_module("fases.04_integracion_ia.Observador.validar_generacion")
    previous = tmp_path / "intento.json"
    private_write(previous, dict(scope=driver.PREVIOUS_SCOPE, started_at="2026-12-16T08:40:11+00:00",
                                 maximum_calls=1, before={"codex/primary": 89},
                                 operator_confirmed_no_extra_spend=True))
    snapshot = previous.read_bytes()
    prior = driver.reconcile(tmp_path)
    assert prior["previous_result"] is False
    calls = []

    def next_case(ctx, images):
        assert len(ctx["prior_turns"]) == 1 and len(images) == 1 and "cuadrado" in ctx["current_questions"][0]
        calls.append(True)
        return {"selected": ["s2"], "unconfirmed": [1]}, {"input_tokens": 10, "output_tokens": 9}

    def quota_now():
        return {"codex/primary": 89}

    with pytest.raises(RuntimeError, match="No se repite"):
        driver.probe(tmp_path, next_case, quota_now)
    for count in (1, 0):
        report = driver.probe(tmp_path / "perfil-visual", next_case, quota_now, prior=prior)
        assert report["new_calls"] == count and report["expected_answer_and_abstention"]
    assert calls == [True] and previous.read_bytes() == snapshot
    previous.write_bytes(b"{}")
    with pytest.raises(ValueError):
        driver.reconcile(tmp_path)


def test_development_service_keeps_manager_sockets_hidden_and_roles_separate(tmp_path):
    install = import_module("fases.04_integracion_ia.Infraestructura.instalar_supervisor_operativo")
    changes = install.dropins(tmp_path, "e"*64)
    assert set(changes) == {install.OBSERVER, install.UNIT.name, install.LAUNCHER}
    observer = changes[install.OBSERVER]
    assert "TemporaryFileSystem=/run:ro" in observer
    assert "NetworkNamespacePath=/run/atlas-tfg/observer-netns" in observer
    assert "InaccessiblePaths=" + install.DENY in observer
    assert "LimitCORE=0" in observer and "--publisher-uid 0" in observer
    assert "--manifest-sha256 " + "e"*64 in observer
    assert "--custody-only" not in observer and "--photo-config" in observer
    assert "AmbientCapabilities=CAP_SETUID" in changes[install.LAUNCHER]
    assert "--ambient-caps=-all --inh-caps=-all" in changes[install.LAUNCHER]
    assert all("NoNewPrivileges=no" not in value for value in changes.values())
    with pytest.raises(ValueError):
        install.dropins(tmp_path, "error")
    with pytest.raises(ValueError):
        install.override_path("another.service")


def test_pgx_projection_matches_only_one_development_case(monkeypatch):
    from scripts import run_factorial_runtime as runner
    from src.tfg_phase0 import factorial_execution as execution, refinement_pipeline as pipeline
    from src.tfg_phase0.factorial_observer import ACCOUNT_QUOTA_CHECK_SECONDS, PROTOCOL

    original, catalog = examples.fixture()
    text = "Veo una fachada con un arco."
    pin = sha256(text.encode()).hexdigest()
    monkeypatch.setattr(pipeline, "PGX_DEVELOPMENT_TEXT_SHA256", pin)
    monkeypatch.setattr(execution, "PGX_DEVELOPMENT_TEXT_SHA256", pin)
    case = dict(location_id="dev-7c9f", region="centro", description_length="short", description=text)
    manifest = dict(protocol=PROTOCOL, runner_uid=994, observer_uid=995, grant_publisher_uid=0,
                    model="gpt-6.1-terra", model_reasoning_effort="low", forced_login_method="chatgpt",
                    model_provider="openai", max_calls=3, max_images=1, session_binding_sha256="b"*64,
                    quota_check_timeout_seconds=ACCOUNT_QUOTA_CHECK_SECONDS, partition="development_fixture",
                    documents=1, custody_only=False, document_bindings={case["location_id"]:pin})
    monkeypatch.setattr(os, "geteuid", lambda:994)
    runner.validate_development_observer(manifest, [case])
    plan, _ = execution.plan_campaign([case], catalog, {"test":True}, development=True)
    assert len(plan["jobs"]) == 8 and all(row["modules"]["qwen"] and row["modules"]["ct2l"] for row in plan["jobs"])
    for delta in (dict(description=text+" Otro arco."), dict(region="retiro"), dict(location_id="H38")):
        with pytest.raises(ValueError):
            runner.validate_development_observer(manifest, [{**case, **delta}])
        with pytest.raises(ValueError):
            execution.plan_campaign([{**case, **delta}], catalog, {"test":True}, development=True)
    for delta in (dict(model="otro"), dict(model_reasoning_effort="high"), dict(runner_uid=1000),
                  dict(observer_uid=994), dict(grant_publisher_uid=False), dict(max_calls=4),
                  dict(model_provider="otro"), dict(forced_login_method="api"), dict(max_images=2),
                  dict(quota_check_timeout_seconds=0), dict(custody_only=True), dict(document_bindings={})):
        with pytest.raises(ValueError):
            runner.validate_development_observer({**manifest, **delta}, [case])
    for delta in (dict(description=text), dict(location_id=case["location_id"])):
        with pytest.raises(ValueError, match="proyección"):
            execution.plan_campaign([{**original[0], **delta}, *original[1:]], catalog, {"test":True})


def test_exterior_requires_the_bound_profile_and_rejects_simulation(monkeypatch):
    from scripts.run_factorial_runtime import development_dialogue
    from src.tfg_phase0 import development_dialogue_profile as exterior

    env = exterior.ENVIRONMENT
    assert development_dialogue({}, development=False, protected=False) == {}
    monkeypatch.delenv("ATLAS_DEVELOPMENT_DIALOGUE_SHA256", raising=False)
    with pytest.raises(ValueError, match="bajo Atlas"):
        development_dialogue(env, development=True, protected=True)
    monkeypatch.setenv("ATLAS_DEVELOPMENT_DIALOGUE_SHA256", "d" * 64)
    for development, protected in [(False, True), (True, False)]:
        with pytest.raises(ValueError, match="bajo Atlas"):
            development_dialogue(env, development=development, protected=protected)
    def isolated_profile(root, *, expected, environment):
        assert expected == "d" * 64 and environment == env
        return {"simulation_only": True, "dispatch_allowed": False}

    monkeypatch.setattr(exterior, "read_profile", isolated_profile)
    with pytest.raises(ValueError, match="simulación"):
        development_dialogue(env, development=True, protected=True)


def test_pgx_v05_session_precedes_permission_and_preserves_signed_plan(monkeypatch, tmp_path):
    from scripts import run_factorial_runtime as runtime
    from src.tfg_phase0 import factorial_execution as execution

    text = "Veo una fachada con un arco."
    monkeypatch.setattr(execution, "PGX_DEVELOPMENT_TEXT_SHA256", sha256(text.encode()).hexdigest())
    case = dict(location_id="dev-7c9f", region="centro", description_length="short", description=text)
    _, catalog = examples.fixture()
    channels = dict(supervisor_uid=1000, question_publisher_uid=0)

    def plan(config, gallery=catalog):
        settings = dict(pgx_runtime_config_sha256=execution.digest(config),
                        pgx_session_config_sha256=runtime.session_config_sha256(config),
                        dialogue_development_sha256="b" * 64)
        return execution.plan_campaign([case], gallery, settings, development=True)[0]

    proposal = runtime.propose_sessions(plan(channels))
    assert len(set(proposal["sessions"].values())) == 8
    permissions = {sid: execution.digest({"mock":sid}) for sid in proposal["sessions"].values()}
    grouped = dict(channels, session_authorities=permissions, authority_sha256=execution.digest(permissions))
    assert runtime.verify_session_permissions(plan(grouped), grouped) == proposal
    authority = execution.digest({"session_id": proposal["sessions"]["V05"]})
    final = plan(dict(channels, authority_sha256=authority))
    assert final["sha256"] != plan(channels)["sha256"] and proposal == runtime.propose_sessions(final)
    assert final["jobs"][0]["variant"] == "D1-O0-V0"
    assert runtime.propose_sessions(plan(dict(channels, supervisor_uid=999))) != proposal
    assert runtime.propose_sessions(plan(channels, catalog[::-1])) != proposal
    other = plan(dict(channels, authority_sha256="f" * 64))
    assert final["sha256"] != other["sha256"]
    with pytest.raises(ValueError):
        runtime.session_namespace(dict(final, runtime=other["runtime"]))
    with pytest.raises(ValueError):
        execution.plan_campaign(examples.fixture()[0][:1], catalog, final["runtime"], development=True)
    calls = []

    def pause(job, description):
        calls.append(job["variant"])
        raise execution.CampaignPaused(dict(status="awaiting_authorization"))
    run = dict(directory=tmp_path, cohort=[case], catalog=catalog, runtime=final["runtime"],
               execute=pause, resume=pause, maximum_new=1, development=True)
    assert execution.run_campaign(**run)["new"] == 1
    assert execution.run_campaign(**run)["new"] == 0
    assert calls == ["D1-O0-V0"] * 2 and len(list(tmp_path.glob("runs/*/start.json"))) == 1
    with pytest.raises((ValueError, FileExistsError)):
        execution.run_campaign(**{**run, "runtime":other["runtime"]})
    assert len(calls) == 2


def test_cpu_review_uses_session_window_and_only_atlas_container_filter(monkeypatch):
    from scripts import pgx_review_producer as producer
    from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
    from src.tfg_phase0.pgx_container_inventory import DockerInventory
    from src.tfg_phase0.pgx_supervisor_dispatch import digest

    window = permission()
    grant = dict(expires_at=window["expires_at"],session="fixture")
    window.update(scope_sha256=digest(grant))
    config = dict(development_gpu_window=window,derivation_authority_sha256=digest(grant),
                  continuous_stability=True,broker=dict(inventory_socket="/unused",inventory_uid=0))
    observed = BASE.copy()
    inventory = [True]
    memory = dict(vmstat={},memory_psi_avg10=0,host_available_bytes=100*2**30)
    def unsafe(*args,**kwargs):
        pytest.fail("No debe enumerar procesos ni utilizar el canal del supervisor")
    host = SimpleNamespace(ProcSampleProvider=lambda: SimpleNamespace(sample=lambda **kw: memory),
                           COUNTERS=(), _sample=unsafe, _cuda_pids=unsafe, ollama_models=unsafe,
                           _other_pipeline_absent=unsafe)
    monkeypatch.setattr(producer.cpu,"host",host)
    monkeypatch.setattr(broker,"pipeline_absent",unsafe)
    monkeypatch.setattr(ComputeOccupancy,"__enter__",lambda self:self)
    monkeypatch.setattr(ComputeOccupancy,"__exit__",lambda *args:None)
    monkeypatch.setattr(DockerInventory,"pipeline_absent",lambda self:inventory[0])
    monkeypatch.setattr(gpu.SharedWindow,"read",lambda *args:observed.copy())
    monkeypatch.setattr(gpu.readings,"available_bytes",lambda:memory["host_available_bytes"])
    with producer.review_window(config,grant) as monitor:
        sample = host._sample("/cpu")
        assert sample["compute_context_count"] == 1 and sample["cuda"] == [] and not sample["own_device_descriptors"]
        assert monitor.worker is None and sample["gpu_permission_sha256"] == digest(window)
        assert host._other_pipeline_absent() and not host._cuda_pids()
        observed.update(contexts=2,memory_mib=[170,170])
        assert host._sample("/cpu")["cuda"] and host._cuda_pids()
        observed.update(BASE)
        inventory[0] = False
        assert host._sample()["ollama"] and not host._other_pipeline_absent()
    assert host._sample is unsafe and not hasattr(host,"personal_device")
    for patch in (dict(derivation_authority_sha256=digest("other")),dict(continuous_stability=False),
                  dict(development_gpu_window=None),
                  dict(development_gpu_window=dict(window,expires_at=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()))):
        with pytest.raises(Denied):
            with producer.review_window({**config,**patch},grant):
                pytest.fail("No debe abrir una ventana divergente")


def test_qwen_sincroniza_antes_de_retirar_el_contexto(monkeypatch):
    import sys
    from scripts import pgx_native_qwen as worker, pgx_cuda_context_close as device

    order = []
    torch = SimpleNamespace(cuda=SimpleNamespace(synchronize=lambda: order.append("sync")))
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setattr(worker, "monotonic_ns", lambda: 10)
    monkeypatch.setattr(worker, "sleep", lambda dt: order.append(dt))

    def close(*, monitor, operation_sha256):
        assert monitor == "monitor" and operation_sha256 == "c"*64
        order.append("reset")
        return {"device_reset_return_code": 0, "before_ns": 1_200_000_010, "after_ns": 1_300_000_010}

    monkeypatch.setattr(device, "reset_own_cuda_context", close)
    receipt = worker.reset_own_cuda_context(monitor="monitor", operation_sha256="c"*64)
    assert order == ["sync", 1.2, "reset"]
    assert receipt["before_ns"] - receipt["synchronized_ns"] == 1_200_000_000
    assert receipt["device_reset_return_code"] == 0
    assert not gpu.readings.admitted(dict(BASE, gpu_pct=1), BASE, 96*2**30)
    assert gpu.readings.admitted(BASE, BASE, 96*2**30)

    def interrupted(**kwargs):
        raise ValueError("sin cierre")

    monkeypatch.setattr(device, "reset_own_cuda_context", interrupted)
    with pytest.raises(ValueError, match="sin cierre"):
        worker.reset_own_cuda_context(monitor="monitor", operation_sha256="c"*64)


def test_visual_batch_needs_its_own_scope_without_extending_the_window(tmp_path):
    from uuid import uuid4

    from src.tfg_phase0.pgx_native_session import visual_operation_id
    from src.tfg_phase0.pgx_supervisor_dispatch import digest

    infra = "fases.04_integracion_ia.Infraestructura."
    session = import_module(infra + "sesion_exterior_pgx")
    installer = import_module(infra + "instalar_supervisor_operativo")
    window = permission()
    sid = str(uuid4())
    grant = dict(session_id=sid, approved=True, manifest_sha256="1"*64,
                 expires_at=window["expires_at"], authority_sha256="2"*64)
    lot = dict(grant, manifest_sha256="3"*64)
    window["scope_sha256"] = digest(grant)
    previous = dict(derivation_authority_sha256=digest(grant), development_gpu_window=window,
                    refinement={"profiles":["vlm-batch"]})
    config = dict(launcher_socket=str(tmp_path/"launcher"), inventory_socket=str(tmp_path/"inventory"),
                  launcher_uid=os.geteuid()+1, inventory_uid=os.geteuid()+2)
    batch = "4"*64
    packet = dict(component="qwen3_vl_final", session_id="dq-iterative-"+sid, stage="E3",
                  operation_id=visual_operation_id(batch), input={"parent_operation_id":str(uuid4()),
                  "operation_input_sha256":"5"*64, "batch_sha256":batch})
    scope = dict(session_id=sid, profile="vlm-batch", native_operation_sha256=digest(packet))
    record = dict(scope=scope, approval={"authority_sha256":digest(lot)})

    def port(settings):
        shared = gpu.SharedWindow(settings["development_gpu_window"], purpose="atlas_development",
                                  scope_sha256=settings["derivation_authority_sha256"])
        create = broker.brokered_port_factory(config, None, SimpleNamespace(shared=shared))
        return create(object, digest(scope), record, packet)

    with pytest.raises(Denied, match="PGX_GPU_PERMISSION_DIVERGENT"):
        port(previous)
    with pytest.raises(ValueError, match="ventana visual"):
        session.visual_supervisor(installer, previous, grant, dict(lot, session_id=str(uuid4())))
    settings = session.visual_supervisor(installer, previous, grant, lot)
    assert settings["development_gpu_window"] == dict(window, scope_sha256=digest(lot))
    assert port(settings).native_profile == "vlm-batch"
    assert previous["derivation_authority_sha256"] == digest(grant)


@pytest.mark.parametrize("slot", ["vlm-e0", "vlm-e3"])
def test_visual_operator_waits_for_its_mount_after_text_handoff(tmp_path, monkeypatch, slot):
    from uuid import uuid4

    from scripts import pgx_materialize_operation_mount as native, pgx_review_producer as producer
    from src.tfg_phase0 import pgx_trajectory_scope as scope
    from src.tfg_phase0.pgx_supervisor_dispatch import digest

    sid = str(uuid4())
    fixed = {name: digest(name) for name in scope.REFINEMENT_PARENTS}
    stage = dict(id=slot, kind="vlm", requires=scope.REFINEMENT_PARENTS)
    doc = dict(contract=scope.REFINEMENT_CONTRACT, status="SEALED_FOR_APPROVAL", session_id=sid,
               stage_order=[stage], fixed_inputs=fixed, limits=scope.REFINEMENT_LIMITS,
               operation_types={"vlm": scope.refinement_specification()})
    grant = dict(session_id=sid, approved=True, manifest_sha256=digest(doc),
                 authority_sha256=digest("issuer"), expires_at=permission()["expires_at"])
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    inbox.chmod(0o2750)
    (inbox / "handoff.ready.json").touch()
    registry = SimpleNamespace(publisher_uid=os.geteuid(), root=tmp_path)
    dispatcher = SimpleNamespace(registry=registry, custody_sha256=fixed["custody_receipt"])
    events = []

    def wait(seconds):
        assert not events and 0 < seconds <= 2
        events.append("wait")
        (inbox / f"{slot}.mount.json").touch()

    def accept(mounts, source, requested, **kw):
        assert source == inbox and requested == stage
        assert kw["session"] == sid and kw["permission"] == digest(grant)
        events.append("mount")

    monkeypatch.setattr(native, "receive_native_order", accept)
    args = dict(document=doc, permission=grant, inbox=inbox, work_root=tmp_path, worker=None,
                outbox=tmp_path, wait=wait, mounts=object())
    assert producer.consume_session(dispatcher, **args) == dict(status="MOUNT_PUBLISHED", reviews=0)
    (tmp_path / f"{digest(grant)}.revoked").touch()
    with pytest.raises(Denied, match="PGX_PERMISSION_REVOKED"):
        producer.consume_session(dispatcher, **args)
    assert events == ["wait", "mount"]
