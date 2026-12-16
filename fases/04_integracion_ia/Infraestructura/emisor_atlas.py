"""Emisor efímero de una ranura inicial de desarrollo, sin interfaz de red ni de runner.

El administrador sella una delegación y systemd la entrega como credencial de
solo lectura. Sólo el instalador privilegiado puede aceptar la salida a través
de su canal privado y persistirla. La huella no es una firma digital.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from uuid import UUID


def require(condition):
    if not condition:
        raise ValueError("Delegación, identidad o vigencia incompatible")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def validate(scope, now):
    require(type(scope) is dict and set(scope) == {
        "contract", "profile", "slot", "session_id", "operation_id", "hashes",
        "calls", "retries", "memory_bytes", "timeout_s", "created", "expires",
        "nonce", "official", "administrator_uid",
    })
    require(scope["contract"] == "atlas-administrator-e0/v1"
            and scope["slot"] == "qwen-e0" and scope["profile"] == "qwen-text"
            and scope["official"] is False and scope["administrator_uid"] == 0
            and type(scope["administrator_uid"]) is int)
    for k, expected in (("calls", 1), ("retries", 0), ("memory_bytes", 32 * 2**30), ("timeout_s", 240)):
        require(type(scope[k]) is int and scope[k] == expected)
    for name in ("session_id", "operation_id", "nonce"):
        require(str(UUID(scope[name])) == scope[name])
    require(len({scope[k] for k in ("nonce", "session_id", "operation_id")}) == 3)
    pins = scope["hashes"]
    require(type(pins) is dict and set(pins) == {
        "document", "native", "plan", "packet", "release", "custody", "catalog",
        "worker", "bootstrap", "service", "input",
    } and all(type(v) is str and re.fullmatch("[0-9a-f]{64}", v) for v in pins.values()))
    start, end = [datetime.fromisoformat(scope[k]) for k in ("created", "expires")]
    require(start.tzinfo and end.tzinfo and start <= now < start + timedelta(minutes=2)
            and now + timedelta(seconds=240) <= end <= start + timedelta(minutes=90))


def issue(scope, now):
    """Traduce el acto de delegación ya autenticado a los dos contratos instalados."""
    validate(scope, now)
    pins = scope["hashes"]
    compound = dict(approved=True, manifest_sha256=pins["document"],
                    authority_sha256=digest(scope), expires_at=scope["expires"],
                    session_id=scope["session_id"])
    operation = dict(contract_version="atlas-dq53-operator-approval-v1",
                     operation_sha256=pins["native"], plan_sha256=pins["plan"],
                     mode="real", expires_at=scope["expires"], maximum_launches=1, approved=True)
    native = dict(authorization=operation,
                  approved_sha256=sha256(canonical(operation) + b"\n").hexdigest())
    return dict(compound=compound, native=native)


def main():
    uid = os.getuid()
    require(len(sys.argv) == 1 and uid == os.geteuid() and 61184 <= uid <= 65519)
    require(re.fullmatch("[0-9a-f]{32}", os.environ.get("INVOCATION_ID", "")))
    state = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    require(state["NoNewPrivs"].strip() == "1" and int(state["CapEff"].strip(), 16) == 0)
    directory = Path(os.environ["CREDENTIALS_DIRECTORY"])
    require(directory == Path("/run/credentials/atlas-tfg-emisor-v04.service"))
    source = directory / "delegacion"
    file = source.lstat()
    require(stat.S_ISREG(file.st_mode) and file.st_size < 8192
            and file.st_uid in {0, uid} and not file.st_mode & 0o022
            and os.statvfs(source).f_flag & os.ST_RDONLY)
    raw = source.read_bytes()
    scope = json.loads(raw)
    require(raw == canonical(scope) and sha256(Path(__file__).read_bytes()).hexdigest() == scope["hashes"]["service"])
    result = issue(scope, datetime.now(timezone.utc))
    sys.stdout.buffer.write(canonical(dict(result=result, uid=uid, invocation=os.environ["INVOCATION_ID"])))


if __name__ == "__main__":
    main()
