"""Puerto del selector F5.3 CUDA para un paquete PGX de extracción."""

from scripts import pgx_native_qwen as qwen
from scripts import qwen_gb10_supervised_text as native
from src.tfg_phase0.pgx_supervisor_dispatch import must

PROFILE = "f53-extraction"


class Port(qwen.Port):
    mount_entry = native.SOURCE
    mount_arguments = ("--pgx-mounted-f53",)


class Supervisor(qwen.Supervisor):
    build_plan = staticmethod(native.build_f53)


class Adapter(qwen.Adapter):
    """Conserva el permiso, el bloqueo y la publicación nativa de Qwen."""

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder, expected, plan, approval = self.refinement_packet(key, record, PROFILE)
        must(expected["configuration_sha256"] == native.F53_CONFIGURATION
             and plan["independent_runtime"] == expected["f53_independent_runtime"]
             and scope["timeout_seconds"] == plan["timeout_seconds"] == native.F53_TIMEOUT
             and plan["cgroup_memory_max"] == native.MEMORY_MAX
             and plan == native.build_f53(expected, files=plan["files"], image_id=None),
             "PGX_F53_PLAN_DIVERGENT")
        port = self.create_port(Port, key, record, expected, folder, expected, plan,
                                lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port)
        return supervisor, port, expected, plan, approval

    @staticmethod
    def project(terminal, port):
        # La salida procede exclusivamente del terminal posterior a la liberación.
        result = terminal["result"]
        must(result["raw_output"] == result["text"], "PGX_F53_LITERAL_DIVERGENT")
        return {"raw_output": result["raw_output"], "text_sha256": result["text_sha256"],
                "model_revision": terminal["model_revision"], "native_operation_id": terminal["operation_id"]}
