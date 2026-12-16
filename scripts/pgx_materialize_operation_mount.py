"""Compone la vista PGX a partir de un catálogo autorizado y un paquete nativo."""

from hashlib import sha256
import os
from pathlib import Path
import re
import stat

from scripts.pgx_mount_worker import CONTRACT, DEVICES, path, validate
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_operational_registry import MOUNT_LIMIT
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_sha


PROFILE_NAMES = {"qwen-text", "ct2l-text", "dq-question"}
OPTIONAL_PROFILE_NAMES = {"f53-extraction", "vlm-batch"}
F53_CHECKPOINT_METADATA = ("LICENSE", "README.md", "model.safetensors.index.json")
VISUAL_FILES = ("fixture.json", "assets.json", "review.json", "quality-policy.json", "photo.jpg")
DQ_DOCUMENTS = {
    "request": ("request.json", "request"),
    "runtime": ("runtime.json", "runtime"),
    "normalized-runtime": ("normalized-runtime.json", "normalized_runtime"),
    "panel": ("panel.json", "panel"),
    "ranking": ("ranking.json", "ranking"),
    "lineage": ("lineage.json", "lineage"),
    "preflight": ("processor.json", "processor"),
    "source-package-manifest": ("plan.pending.json", None),
    "failed-run-manifest": ("prior-run.json", "prior"),
}
DQ_ARGUMENTS = ("request", "authorization", "runtime", "normalized-runtime", "panel", "ranking", "lineage",
                "preflight", "source-package-manifest", "failed-run-manifest", "launch-envelope", "outcome-schema",
                "checkpoint-root", "output-root")


def binding(source, *, kind="file"):
    return {"source": str(source), "target": str(source), "type": kind}


def packet_file(filename, uid, *, expected_sha256=None, limit=MOUNT_LIMIT):
    must(filename.resolve(strict=True) == filename, "PGX_MOUNT_PACKET_DIVERGENT")
    raw = bounded_file(filename, uid, limit=limit)
    if expected_sha256 is not None:
        must(sha256(raw).hexdigest() == expected_sha256, "PGX_MOUNT_PACKET_DIVERGENT")
    return raw


def question_inputs(folder, expected, plan, *, profile, uid, targets):
    packet, control = folder / "packet", folder / "dq56-control"
    runtime_root = path(profile["native_runtime"])
    worker = runtime_root / "scripts/run_dq_pilot17_generic_worker.py"
    outcome = runtime_root / "schemas/dq_pilot_host_outcome_v1.schema.json"
    files = plan["files"]
    runtime = decode(packet_file(packet / "host-runtime.json", uid, expected_sha256=files["host_runtime"]))
    target = decode(packet_file(packet / "host-target.json", uid, expected_sha256=files["host_target"]))
    checkpoint = path(target["checkpoint"])
    must(runtime.get("independent_runtime") and runtime["executable"] == profile["python"]
         and target == {"packet": str(packet), "checkpoint": str(checkpoint), "output": str(folder / "execution")}
         and {worker, outcome, checkpoint / "atlas-checkpoint-manifest.json"} <= targets,
         "PGX_MOUNT_QUESTION_PROFILE_DIVERGENT")
    if "dq_supervised_close" in files:
        entry = path(profile["entry"])
        must(entry.name == "pgx_native_dq_worker.py"
             and profile["entry_sha256"] == files["dq_supervised_close"]
             and valid_sha(files.get("cuda_context_close"))
             and entry.with_name("pgx_cuda_context_close.py") in targets,
             "PGX_MOUNT_QUESTION_CLOSE_DIVERGENT")

    artifacts = {}
    for label, (filename, key) in DQ_DOCUMENTS.items():
        asset = packet / filename
        raw = packet_file(asset, uid, expected_sha256=files[key] if key else None)
        if label == "request":
            request = expected["input"]["request"]
            must(decode(raw) == request and sha256(raw).hexdigest() == expected["input"]["request_sha256"],
                 "PGX_MOUNT_PACKET_DIVERGENT")
        if label == "source-package-manifest":
            must(decode(raw) == {"plan": plan, "plan_sha256": digest(plan), "approved": False, "gpu_authorized": False},
                 "PGX_MOUNT_PACKET_DIVERGENT")
        artifacts[label] = asset

    images = request["images"]
    variable = request.get("question_recovery", {}).get("version") == "dq-flexible-admission-v11-variable-panel"
    if variable:
        must(0 <= len(images) <= 10 and plan.get("experimental_visual_inputs") == len(images),
             "PGX_MOUNT_PANEL_DIVERGENT")
    else:
        must(9 <= len(images) <= 10, "PGX_MOUNT_PANEL_DIVERGENT")
    media = []
    previous_rank = 0
    for row in images:
        relative = row["logical_path"]
        match = re.fullmatch(r"media/I([1-9]|10)\.jpg", relative)
        must(match is not None and int(match[1]) > previous_rank and valid_sha(row["sha256"])
             and type(row["size_bytes"]) is int and 0 < row["size_bytes"] <= MOUNT_LIMIT,
             "PGX_MOUNT_PANEL_DIVERGENT")
        previous_rank = int(match[1])
        filename = packet / relative
        raw = packet_file(filename, uid, expected_sha256=row["sha256"], limit=row["size_bytes"])
        must(len(raw) == row["size_bytes"], "PGX_MOUNT_PANEL_DIVERGENT")
        media.append(filename)
    argument_paths = {**artifacts, "authorization": control / "authorization.json",
                      "launch-envelope": control / "launch-envelope.json", "outcome-schema": outcome,
                      "checkpoint-root": checkpoint, "output-root": folder / "execution"}
    arguments = [str(worker), files["worker"],
                 *[part for label in DQ_ARGUMENTS for part in ("--" + label, str(argument_paths[label]))],
                 "--host-monitor", plan["operation_sha256"]]
    return arguments, [binding(file) for file in (*artifacts.values(), *media)]


def visual_inputs(folder, expected, plan, *, profile, uid, targets):
    inputs = expected["input"]
    views = inputs["views"]
    files = plan["files"]
    must(plan.get("contract_version") == "atlas-vlm-ats-one-shot-plan-v1"
         and plan.get("profile") == inputs.get("profile") == "gb10_ats_joint"
         and type(plan.get("maximum_launches")) is int and plan["maximum_launches"] == 1
         and type(plan.get("retries")) is int and plan["retries"] == 0
         and plan.get("timeout_seconds") == 480 and plan.get("cgroup_memory_max") == 32 * 2**30
         and expected["input_sha256"] == digest(inputs)
         and plan.get("independent_runtime") == inputs.get("independent_runtime")
         and plan.get("independent_runtime", {}).get("python") == profile["python"]
         and path(profile["entry"]).name == "qwen_vl_gb10_supervised.py"
         and {path(inputs["checkpoint"]) / "model.safetensors.index.json",
              path(inputs["runner"]), path(inputs["cache"])} <= targets
         and isinstance(views, list) and 1 <= len(views) <= 50
         and views == [f"{index:02d}" for index in range(len(views))],
         "PGX_MOUNT_VISUAL_PROFILE_DIVERGENT")
    if "explicit_cuda_close" in inputs:
        close = path(profile["entry"]).with_name("pgx_cuda_context_close.py")
        must(inputs["explicit_cuda_close"] is True and close in targets and valid_sha(files.get(str(close))),
             "PGX_MOUNT_VISUAL_PROFILE_DIVERGENT")

    bindings, fixtures = [], []
    for view in views:
        root = folder / "views" / view
        content = {}
        for name in VISUAL_FILES:
            asset = root / name
            fingerprint = files.get(str(asset))
            must(valid_sha(fingerprint), "PGX_MOUNT_VISUAL_INPUT_DIVERGENT")
            content[name] = packet_file(asset, uid, expected_sha256=fingerprint)
            bindings.append(binding(asset))
        fixture = decode(content["fixture.json"])
        review = decode(content["review.json"])
        assets = decode(content["assets.json"])["assets"]
        expected_id = "interactive-v4-" + digest({key: value for key, value in fixture.items() if key != "fixture_id"})
        photo_sha = files[str(root / "photo.jpg")]
        must(fixture["fixture_id"] == review["fixture_id"] == expected_id
             and review["review_status"] == "complete"
             and all(row["decision"] == "approved" for row in review["records"])
             and [row["claim"] for row in review["records"]] == fixture["claims"]["claims"]
             and len(fixture["associations"]) == len(assets) == 1
             and fixture["associations"][0]["image_sha256"] == assets[0]["sha256"] == photo_sha
             and type(assets[0]["size_bytes"]) is int and assets[0]["size_bytes"] == len(content["photo.jpg"])
             and assets[0]["logical_path"] == "photo.jpg", "PGX_MOUNT_VISUAL_INPUT_DIVERGENT")
        fixtures.append(expected_id)
    must(digest([inputs["parent_operation_id"], inputs["profile"], fixtures]) == inputs["batch_sha256"],
         "PGX_MOUNT_VISUAL_BATCH_DIVERGENT")
    return bindings


def f53_profile(expected, plan, *, profile, targets):
    inputs = expected["input"]
    decoder = path(expected["f53_decoder_code"])
    checkpoint = path(expected["checkpoint"])
    metadata = {checkpoint / name for name in F53_CHECKPOINT_METADATA}
    must(plan.get("contract_version") == "atlas-f53-ats-one-shot-plan-v1"
         and plan.get("profile") == "gb10_ats_static"
         and expected["input_sha256"] == digest(inputs)
         and inputs.get("execution_timeout_seconds") == plan.get("timeout_seconds") == 480
         and plan.get("cgroup_memory_max") == 32 * 2**30
         and type(plan.get("maximum_launches")) is int and plan["maximum_launches"] == 1
         and type(plan.get("retries")) is int and plan["retries"] == 0
         and plan.get("f53_static_cache") == expected["f53_static_cache"]
         and valid_sha(plan.get("f53_input_ids_sha256"))
         and plan["f53_input_ids_sha256"] == expected["f53_input_ids_sha256"]
         and plan.get("independent_runtime") == expected["f53_independent_runtime"]
         and expected["f53_independent_runtime"].get("python") == profile["python"]
         and path(profile["entry"]).name == "qwen_gb10_supervised_text.py"
         and (metadata | {decoder}) <= targets
         and valid_sha(plan["files"].get(str(decoder))), "PGX_MOUNT_F53_PROFILE_DIVERGENT")
    runtime = expected["f53_independent_runtime"]
    if "selector_proof" in runtime:
        from src.tfg_phase0.f53_selector_contract import FORMAT

        proof = runtime["selector_proof"]
        must(inputs.get("native_format") == FORMAT and path(proof["path"]) in targets
             and valid_sha(proof["sha256"]) and plan["files"].get(proof["path"]) == proof["sha256"],
             "PGX_MOUNT_F53_SELECTOR_PROOF_DIVERGENT")


class OperationMounts:
    """Materializa vistas por perfil desde una configuración fijada por SHA-256."""

    def __init__(self, configuration, configuration_sha256, *, publisher_uid, packet_uid):
        raw = bounded_file(configuration, publisher_uid, limit=2 * MOUNT_LIMIT)
        must(sha256(raw).hexdigest() == configuration_sha256, "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        self.settings = decode(raw)
        must(self.settings.keys() == {"packets", "profiles", "bootstrap_sha256", "isolation", "isolation_sha256",
                                      "negative_paths"} and isinstance(self.settings["profiles"], dict)
             and PROFILE_NAMES <= self.settings["profiles"].keys() <= PROFILE_NAMES | OPTIONAL_PROFILE_NAMES,
             "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        self.packets = path(self.settings["packets"])
        self.packet_uid = packet_uid
        self.publisher_uid = publisher_uid
        self.configuration_sha256 = configuration_sha256

    def build(self, *, session, profile, expected, plan, native_approval_sha256):
        return self._view(session=session, profile=profile, expected=expected, plan=plan,
                          native_approval_sha256=native_approval_sha256, require_file=True)

    def _view(self, *, session, profile, expected, plan, native_approval_sha256, require_file):
        must(profile in self.settings["profiles"], "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        bound_native_session(profile, expected, session)
        operation = digest(expected)
        must(plan["operation_sha256"] == operation and expected["mode"] == "real"
             and valid_sha(native_approval_sha256), "PGX_MOUNT_OPERATION_DIVERGENT")
        folder = self.packets / operation
        info = folder.lstat()
        must(folder.resolve(strict=True) == folder and stat.S_ISDIR(info.st_mode) and info.st_uid == self.packet_uid
             and stat.S_IMODE(info.st_mode) == 0o700, "PGX_MOUNT_PACKET_DIVERGENT")
        pending, approval = folder / "pending.json", folder / "authorization.operator.json"
        must(decode(packet_file(pending, self.packet_uid)) == {"expected": expected, "plan": plan},
             "PGX_MOUNT_PACKET_DIVERGENT")
        if require_file:
            packet_file(approval, self.packet_uid, expected_sha256=native_approval_sha256)

        settings = self.settings["profiles"][profile]
        required = {"bindings", "python", "entry", "entry_sha256", "native_runtime"}
        valid_keys = (required, required | {"cpu"}) if profile == "ct2l-text" else (required,)
        must(settings.keys() in valid_keys and type(settings.get("cpu", False)) is bool,
             "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        static = settings["bindings"]
        targets = {path(row["target"]) for row in static if row["type"] == "file"}
        must({path(settings["python"]), path(settings["entry"])} <= targets, "PGX_MOUNT_CONFIGURATION_DIVERGENT")
        if profile in OPTIONAL_PROFILE_NAMES:
            must(valid_sha(settings["entry_sha256"]) and plan["files"].get(settings["entry"]) == settings["entry_sha256"],
                 "PGX_MOUNT_ENTRY_DIVERGENT")
        arguments, packet_bindings = [str(folder), settings["native_runtime"]], [binding(pending), binding(approval)]
        devices = sorted(DEVICES)
        if profile == "qwen-text":
            must(settings["python"] == plan["independent_runtime"]["python"] and
                 path(expected["checkpoint"]) / "model.safetensors.index.json" in targets,
                 "PGX_MOUNT_TEXT_PROFILE_DIVERGENT")
        if profile == "ct2l-text":
            assets = expected["input"]["assets"]
            must({path(row["path"]) for row in assets.values()} <= targets
                 and {key: row["sha256"] for key, row in assets.items()} == plan["files"],
                 "PGX_MOUNT_RETRIEVAL_PROFILE_DIVERGENT")
            if settings.get("cpu"):
                must(expected["input"].get("profile", {}).get("device") == "CPU"
                     and plan.get("contract_version") == "atlas-pgx-ct2l-cpu-qualification/v1"
                     and path(settings["entry"]).name == "qualify_ordinary_ct2l_cpu.py",
                     "PGX_MOUNT_RETRIEVAL_PROFILE_DIVERGENT")
                devices = []
                arguments.insert(0, "--worker")
        if profile == "dq-question":
            arguments, packet_bindings = question_inputs(folder, expected, plan, profile=settings,
                                                         uid=self.packet_uid, targets=targets)
        if profile == "vlm-batch":
            packet_bindings.extend(visual_inputs(folder, expected, plan, profile=settings,
                                                  uid=self.packet_uid, targets=targets))
            arguments.append("--pgx-mounted-vlm")
        if profile == "f53-extraction":
            f53_profile(expected, plan, profile=settings, targets=targets)
            arguments.append("--pgx-mounted-f53")
        control = folder / "dq56-control"
        view = {"contract": CONTRACT, "operation_sha256": operation, "root": str(folder / "mount-root"),
                "bindings": [*static, binding(control, kind="tree"), *packet_bindings],
                "output": str(folder / "execution"), "python": settings["python"], "entry": settings["entry"],
                "entry_sha256": settings["entry_sha256"], "bootstrap_sha256": self.settings["bootstrap_sha256"],
                "arguments": arguments, "devices": devices, "gate": str(control / "armed"),
                "isolation": self.settings["isolation"], "isolation_sha256": self.settings["isolation_sha256"],
                "negative_paths": self.settings["negative_paths"]}
        validate(view)
        raw = canonical_bytes(view) + b"\n"
        return folder / "mount.json", raw

    def materialize(self, **operation):
        """Publica el montaje con el UID del paquete y devuelve sus bytes para el registro."""
        must(os.geteuid() == self.packet_uid, "PGX_MOUNT_PUBLISHER_DIVERGENT")
        destination, raw = self.build(**operation)
        with checkpoint_writer_lock(destination):
            fixed_file(destination, raw, limit=MOUNT_LIMIT)
        return raw


def receive_native_packet(mounts, inbox, stage, *, session, permission, operations):
    """Copia el plan de custodia, sin depositar un permiso ni iniciar una operación."""
    from src.tfg_phase0.pgx_operational_registry import _permit_live, protected_directory

    uid, slot = mounts.publisher_uid, stage["id"]
    code = "PGX_MOUNT_PACKET_DIVERGENT"
    must(os.geteuid() == mounts.packet_uid != uid and re.fullmatch(r"(?:qwen|ct2l|vlm)-e[0-3]", slot)
         and stage["kind"] == slot.split("-")[0] and valid_sha(permission), code)
    source = protected_directory(inbox, uid)
    record = decode(bounded_file(source / f"{slot}.native.json", uid))
    raw = bounded_file(source / f"{slot}.packet.json", uid, limit=1024**2)
    packet = decode(raw)
    expected, plan = packet["expected"], packet["plan"]
    key = digest(expected)
    visual = stage["kind"] == "vlm"
    profile = "vlm-batch" if visual else stage["kind"] + "-text"
    bound_native_session(profile, expected, session)
    must(record["sha256"] == digest({k:v for k,v in record.items() if k != "sha256"})
         and record["permission_sha256"] == permission and record["configuration_sha256"] == mounts.configuration_sha256
         and record["slot"] == slot and record["profile"] == profile
         and record["envelope"]["session_id"] == session and record["envelope"]["operation_id"] == expected["operation_id"]
         and record["native_operation_sha256"] == plan["operation_sha256"] == key
         and record["plan_sha256"] == digest(plan) and expected["stage"] == f"E{slot[-1]}"
         and raw == canonical_bytes(dict(expected=expected, plan=plan)) + b"\n", code)
    _permit_live(protected_directory(operations, uid), permission)
    parent = mounts.packets
    must(parent.resolve(strict=True) == parent and parent.stat().st_uid == mounts.packet_uid
         and stat.S_IMODE(parent.stat().st_mode) == 0o700, code)
    folder = parent / key
    folder.mkdir(mode=0o700, exist_ok=True)
    must(folder.resolve(strict=True) == folder and folder.stat().st_uid == mounts.packet_uid
         and stat.S_IMODE(folder.stat().st_mode) == 0o700, code)
    if visual:
        views = expected["input"]["views"]
        must(1 <= len(views) <= 4 and views == [f"{i:02d}" for i in range(len(views))]
             and expected["input"].get("explicit_cuda_close") is True
             and expected["ground_truth_used"] is False, code)
        for directory in [folder/"views", *(folder/"views"/view for view in views)]:
            directory.mkdir(mode=0o700, exist_ok=True)
            must(directory.resolve(strict=True) == directory and directory.stat().st_uid == mounts.packet_uid
                 and stat.S_IMODE(directory.stat().st_mode) == 0o700, code)
        for view in views:
            for name in VISUAL_FILES:
                target = folder / "views" / view / name
                pin = plan["files"].get(str(target))
                must(valid_sha(pin) and not target.is_symlink(), code)
                content = packet_file(source / f"{slot}.{view}.{name}", uid, expected_sha256=pin)
                fixed_file(target, content, limit=MOUNT_LIMIT)
    # El emisor solo avanza si ya está disponible el paquete completo.
    fixed_file(folder / "pending.json", raw, limit=1024**2)


def checked_native_order(order, stage, *, session, permission, deadline, history_sha256, mounts):
    """Lee un permiso individual de custodia. Ningún campo del runner lo concede."""
    from datetime import datetime, timezone
    from src.tfg_phase0.pgx_derived_ledger import PROFILES, REFINEMENT_PROFILES
    from src.tfg_phase0.pgx_supervisor_dispatch import expiry

    code = "PGX_NATIVE_APPROVAL_DIVERGENT"
    profile, seconds, memory = {**PROFILES, **REFINEMENT_PROFILES}[stage["kind"]]
    envelope = order["envelope"]
    grant = order["authorization"]
    key = grant["operation_sha256"]
    must(memory is not None and valid_sha(permission) and valid_sha(history_sha256)
         and order["slot"] == stage["id"] and order["permission_sha256"] == permission
         and order["history_sha256"] == history_sha256 and order["profile"] == profile
         and order["configuration_sha256"] == mounts.configuration_sha256
         and order["sha256"] == digest({k:v for k,v in order.items() if k != "sha256"})
         and valid_sha(key) and valid_sha(grant["plan_sha256"])
         and datetime.now(timezone.utc) < expiry(grant["expires_at"]) <= deadline, code)
    folder = mounts.packets / key
    must(folder.resolve(strict=True) == folder and folder.stat().st_uid == mounts.packet_uid
         and stat.S_IMODE(folder.stat().st_mode) == 0o700 and not os.path.lexists(folder/"interactive-approval.json"),
         "PGX_MOUNT_PACKET_DIVERGENT")
    pending = decode(packet_file(folder / "pending.json", mounts.packet_uid, limit=1024**2))
    expected, plan = pending["expected"], pending["plan"]
    bound_native_session(profile, expected, session)
    index = int(stage["id"][-1]) - int(stage["kind"] == "dq_pilot")
    name = {"qwen":"text", "ct2l":"retrieval", "dq_pilot":"question", "f53":"osm", "vlm":"vlm"}[stage["kind"]]
    must(set(pending) == {"expected", "plan"} and 0 <= index <= 3
         and envelope == dict(operation_id=expected["operation_id"], session_id=session, stage=name,
                              round=index, source="supervised", input_sha256=envelope["input_sha256"])
         and type(envelope["round"]) is int and valid_sha(envelope["input_sha256"])
         and expected["stage"] == f"E{index}" and expected["mode"] == plan["mode"] == "real"
         and expected["ground_truth_used"] is False and expected["input_sha256"] == digest(expected["input"])
         and key == digest(expected) == plan["operation_sha256"] and plan["image_id"] is None
         and type(plan["maximum_launches"]) is type(plan["retries"]) is int
         and plan["maximum_launches"] == 1 and plan["retries"] == 0
         and plan["timeout_seconds"] == seconds and plan["cgroup_memory_max"] == memory
         and grant == dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=key,
                           plan_sha256=digest(plan), mode="real", expires_at=grant["expires_at"],
                           maximum_launches=1, approved=True)
         and grant["approved"] is True and type(grant["maximum_launches"]) is int, code)
    if name == "text":
        payload = {k:expected["input"][k] for k in ("state", "turns", "request")}
        must(digest(payload) == envelope["input_sha256"] and payload["state"]["query_id"] == session, code)
    if name == "retrieval":
        must(mounts.settings["profiles"][profile].get("cpu") is True, code)
    if name == "vlm":
        must(expected["input"]["operation_input_sha256"] == envelope["input_sha256"], code)
    pin = sha256(canonical_bytes(grant) + b"\n").hexdigest()
    raw = canonical_bytes(dict(authorization=grant, approved_sha256=pin)) + b"\n"
    args = dict(session=session, profile=profile, expected=expected, plan=plan,
                native_approval_sha256=sha256(raw).hexdigest())
    return folder, raw, args


def receive_native_order(mounts, inbox, stage, *, session, permission, deadline, operations):
    """El operador deposita los mismos bytes tras un corte, sin repetir la operación."""
    from src.tfg_phase0.pgx_operational_registry import _permit_live, protected_directory
    uid = mounts.publisher_uid
    must(os.geteuid() == mounts.packet_uid != uid and re.fullmatch(r"[a-z0-9-]+", stage["id"]),
         "PGX_MOUNT_PUBLISHER_DIVERGENT")
    source = protected_directory(inbox, uid) / (stage["id"] + ".mount.json")
    order = decode(bounded_file(source, uid))
    folder, raw, args = checked_native_order(order, stage, session=session, permission=permission,
        deadline=deadline, history_sha256=order["history_sha256"], mounts=mounts)
    with checkpoint_writer_lock(folder / "native-delivery"):
        _permit_live(protected_directory(operations, uid), permission)
        must(decode(bounded_file(source, uid)) == order, "PGX_NATIVE_APPROVAL_DIVERGENT")
        approval = folder / "authorization.operator.json"
        # Comprobar el catálogo íntegro antes de depositar un permiso utilizable.
        mounts._view(**args, require_file=False)
        if not os.path.lexists(folder / "mount.json"):
            # El lanzamiento crea los tres destinos tras reclamar StageLease.
            # La sonda del lanzador usa su propia raíz efímera.
            must(not any(os.path.lexists(folder / name) for name in ("execution", "mount-root", "dq56-control")),
                 "PGX_MOUNT_PACKET_DIVERGENT")
        else:
            must(os.path.lexists(approval), "PGX_MOUNT_PACKET_DIVERGENT")
        fixed_file(approval, raw)
        return mounts.materialize(**args)
