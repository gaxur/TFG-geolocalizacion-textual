"""Coexistencia de desarrollo por ventana. No emite permisos de ejecución."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

from . import pgx_purpose as target
from scripts import personal_shared_gpu as readings
from .pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_sha


CONTRACT = "atlas-gb10-background/v1"


def policy(baseline):
    """Solo pueden cambiar los MiB exactos del único contexto anterior."""
    must(type(baseline) is dict and baseline.keys() == {
        "version", "driver", "mode", "contexts", "memory_mib", "gpu_pct", "memory_pct"}
        and isinstance(baseline["memory_mib"], list) and type(baseline["contexts"]) is int
        and baseline["contexts"] == 1
        and type(baseline["gpu_pct"]) is type(baseline["memory_pct"]) is int
        and readings.background(baseline), "PGX_GPU_BASELINE_INVALID")
    return {"contract": CONTRACT, "baseline": baseline,
            **({"purpose": target.GPU_PURPOSE} if target.CAMPAIGN else {"development_only": True}),
            "sources": {p.name: sha256(p.read_bytes()).hexdigest() for p in
                        (Path(__file__), Path(readings.__file__), Path(__file__).with_name("pgx_supervisor_broker.py"),
                         Path(__file__).with_name("pgx_compute_occupancy.py"))}}


class SharedWindow:
    """La configuración raíz designa el perfil y la vigencia, sin ocultar el recuento."""

    def __init__(self, permission, *, scope_sha256, purpose):
        must(isinstance(permission, dict) and permission.keys() == {
            "policy", "scope_sha256", "purpose", "starts_at", "expires_at"}
            and purpose in {"cuda_driver_probe", target.GPU_PURPOSE}
            and permission["purpose"] == purpose and valid_sha(scope_sha256)
            and permission["scope_sha256"] == scope_sha256
            and type(permission["policy"]) is dict and "baseline" in permission["policy"]
            and digest(permission["policy"]) == digest(policy(permission["policy"]["baseline"])),
            "PGX_GPU_PERMISSION_DIVERGENT")
        self.starts = expiry(permission["starts_at"])
        self.end = expiry(permission["expires_at"])
        self.baseline = permission["policy"]["baseline"]
        self.seal = digest(permission)
        self.scope_sha256 = scope_sha256
        # Una ventana caducada puede abrirse para conciliar, nunca para despachar.
        must(self.end > self.starts, "PGX_GPU_WINDOW_CLOSED")

    def check_time(self, reserve=0):
        now = datetime.now(timezone.utc)
        must(self.starts <= now and now + timedelta(seconds=reserve) < self.end, "PGX_GPU_WINDOW_CLOSED")

    def read(self, occupancy):
        readings.driver_metadata()
        return readings.measure(occupancy)

    def accepts(self, sample):
        self.check_time()
        observation = sample["gpu_observation"]
        return (type(sample["compute_contexts"]) is int
                and sample["compute_contexts"] == observation["contexts"]
                and readings.admitted(observation, self.baseline, sample["available_bytes"]))

    def idle(self, occupancy):
        row = self.read(occupancy)
        return self.accepts({"gpu_observation": row, "compute_contexts": row["contexts"],
                             "available_bytes": readings.available_bytes()})

    @classmethod
    def for_probe(cls, seal, declared_policy):
        path = Path("/run/atlas-tfg") / "cuda-driver-probe.json"
        must(path.is_file() and path.resolve(strict=True) == path, "PGX_GPU_PERMISSION_DIVERGENT")
        permission = decode(bounded_file(path, 0))
        must(permission["policy"] == declared_policy, "PGX_GPU_PERMISSION_DIVERGENT")
        return cls(permission, scope_sha256=seal, purpose="cuda_driver_probe")
