"""Telemetría del worker CPU de DialogueVPR independiente de MemoryGuard."""

from hashlib import sha256
import json
from pathlib import Path
import resource
from time import monotonic_ns


class DialoguePhaseTrace:
    def __init__(self, path, operation_sha256, *, proc=Path("/proc"), cgroups=Path("/sys/fs/cgroup")):
        self.path = path
        self.operation_sha256 = operation_sha256
        self.proc = proc
        membership = self.read(proc / "self/cgroup") or ""
        relative = next((line[3:] for line in membership.splitlines() if line.startswith("0::")), None)
        if relative is not None and ".." not in Path(relative).parts:
            self.cgroup = cgroups / relative.lstrip("/")
        else:
            self.cgroup = None
        self.generation_started_ns = None

    @staticmethod
    def read(path):
        try:
            return path.read_text().strip()
        except OSError:
            return None

    def mark(self, phase, **details):
        now = monotonic_ns()
        if phase == "generation_started":
            self.generation_started_ns = now
        elif phase == "first_token" and self.generation_started_ns is not None:
            details["ttft_ns"] = now - self.generation_started_ns
        rollup = self.read(self.proc / "self/smaps_rollup") or ""
        fields = ("Rss", "Pss", "Anonymous")
        memory = {field.lower() + "_bytes": None for field in fields}
        for row in rollup.splitlines():
            name, _, value = row.partition(":")
            if name in fields:
                memory[name.lower() + "_bytes"] = int(value.split()[0]) * 1024
        memory["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        names = ("memory.current", "memory.peak", "memory.stat", "memory.events", "memory.pressure")
        memory["cgroup"] = {name: self.read(self.cgroup / name) if self.cgroup else None for name in names}
        memory["global_pressure"] = self.read(self.proc / "pressure/memory")
        vmstat = self.read(self.proc / "vmstat") or ""
        prefixes = ("pgscan_", "pgsteal_", "allocstall_", "pswpin", "pswpout")
        memory["global_reclaim"] = {row.split()[0]: int(row.split()[1]) for row in vmstat.splitlines()
                                    if row.startswith(prefixes)}
        record = {"operation_sha256": self.operation_sha256, "phase": phase, "monotonic_ns": now,
                  "memory": memory, "details": details}
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")

    def instrument(self, model, *, include_vision=True, cuda=None):
        self.generation_started_ns = None

        def enter(phase):
            def start(_module, args, kwargs):
                handle = handles.pop(phase)
                handle.remove()
                values = (("arg" + str(index), value) for index, value in enumerate(args))
                tensors = {key: {"shape": list(value.shape), "dtype": str(value.dtype),
                                 "bytes": value.numel() * value.element_size()}
                           for key, value in (*values, *kwargs.items())
                           if hasattr(value, "numel") and hasattr(value, "element_size")}
                if cuda is not None:
                    cuda.synchronize(0)
                self.mark(phase, input_tensors=tensors)
            return start

        def leave(phase):
            def finish(_module, _args, _output):
                handles.pop(phase).remove()
                if cuda is not None:
                    cuda.synchronize(0)
                self.mark(phase)
            return finish

        language = model.model.language_model
        handles = {
            "text_prefill_started": language.register_forward_pre_hook(enter("text_prefill_started"), with_kwargs=True),
            "text_prefill_finished": language.register_forward_hook(leave("text_prefill_finished")),
        }
        if include_vision:
            vision = model.model.visual
            handles["visual_encoder_started"] = vision.register_forward_pre_hook(
                enter("visual_encoder_started"), with_kwargs=True)
            handles["visual_encoder_finished"] = vision.register_forward_hook(leave("visual_encoder_finished"))
        return handles


def trace_receipt(control, operation_sha256, verdict):
    """Publica un resumen del expediente, incluido el motivo de parada del supervisor."""
    path = control / "phase-resources.jsonl"
    if not path.is_file():
        return None
    raw = path.read_bytes()
    rows = []
    for line in raw.splitlines(keepends=True):
        if line.endswith(b"\n"):
            row = json.loads(line)
            if row["operation_sha256"] != operation_sha256:
                raise ValueError("Traza DialogueVPR de otra operación")
            rows.append(row)
    return {
        "sha256": sha256(raw).hexdigest(), "records": len(rows),
        "last_phase": rows[-1]["phase"] if rows else None,
        "ttft_ns": next((row["details"]["ttft_ns"] for row in rows
                         if row["phase"] == "first_token" and "ttft_ns" in row["details"]), None),
        "native_termination_reason": next((row["details"]["reason"] for row in rows
                                           if row["phase"] == "generation_finished"), None),
        "supervisor_termination": {"status": verdict["status"], "reason": verdict.get("stop_reason"),
                                   "triggers": verdict.get("triggers")},
    }
