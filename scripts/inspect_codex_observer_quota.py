#!/usr/bin/env python3
"""Consulta de cuota ChatGPT para atlas-observer, sin iniciar sesiones de modelo."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import selectors
import stat
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic


OBSERVER_UID = 995
HOME = Path("/srv/atlas-tfg/atlas-observer")
CODEX_SHA256 = "28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9"
CODEX = Path("/opt/atlas-tfg/releases/operational-v2/bin/codex")
MAX_BYTES = 2 * 1024**2
MODEL = "gpt-6.1-terra"
EFFORT = "low"
SETTINGS = dict(model=MODEL, model_reasoning_effort=EFFORT, model_provider="openai",
                forced_login_method="chatgpt", cli_auth_credentials_store="file")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def read_windows(result):
    limits = result.get("rateLimitsByLimitId") or {"codex": result["rateLimits"]}
    require(isinstance(limits, dict) and limits, "La cuenta no publicó ventanas de uso")
    output = {}
    for key, bucket in limits.items():
        require(isinstance(key, str) and key.startswith("codex") and key.replace("_", "").isalnum(),
                "Identidad de cuota incompatible")
        require(isinstance(bucket, dict) and bucket.get("limitId", key) == key,
                "Identidad de ventana divergente")
        if key == "codex":
            require(bucket.get("rateLimitReachedType") is None and not bucket.get("spendControlReached"),
                    "Límite general de Codex alcanzado")
        for label in ("primary", "secondary"):
            window = bucket.get(label)
            if window is None:
                continue
            used = window["usedPercent"]
            require(type(used) is int and 0 <= used <= 100, "Porcentaje de cuota incompatible")
            minutes, reset = window.get("windowDurationMins"), window.get("resetsAt")
            require(all(value is None or (type(value) is int and value > 0) for value in (minutes, reset)),
                    "Ventana de cuota incompatible")
            output[key + "/" + label] = {"used_percent": used, "remaining_percent": 100 - used,
                                        "window_minutes": minutes, "resets_at_unix": reset}
    require(output, "La cuenta no publicó ventanas de uso")
    return output


def check_profile(account, config, models, limits):
    """Proyectar solo el perfil necesario. No devolver identidad, saldo monetario o configuración privada."""
    user = account.get("account") or {}
    bucket = (limits.get("rateLimitsByLimitId") or {"codex": limits["rateLimits"]}).get("codex", {})
    subscription = user.get("planType")
    require(user.get("type") == "chatgpt" and subscription in {"pro", "promax", "prolite"}
            and bucket.get("planType") in (None, subscription), "Se requiere una cuenta personal Pro")
    require(all(config.get(k) == v for k, v in SETTINGS.items()), "Perfil de Codex incompatible")
    matching = [m for m in models if m.get("model") == MODEL]
    compatible = (len(matching) == 1 and {"image", "text"} <= set(matching[0].get("inputModalities", []))
                  and any(e.get("reasoningEffort") == EFFORT for e in matching[0]["supportedReasoningEfforts"]))
    credit = bucket.get("credits") or {}
    return dict(chatgpt_pro=True, provider="openai", model=MODEL, model_reasoning_effort=EFFORT,
                compatible=compatible, paid_balance_detected=bool(credit.get("hasCredits") or credit.get("unlimited")))


def require_included_profile(result):
    profile = result["profile"]
    require(profile == dict(chatgpt_pro=True, provider="openai", model=MODEL, model_reasoning_effort=EFFORT,
                            compatible=True, paid_balance_detected=False),
            "Perfil no disponible o créditos adicionales detectados")
    return result["windows"]


def query_windows(command, *, environment, cwd, timeout=30, check_account=False):
    deadline = monotonic() + timeout
    with subprocess.Popen(command, env=environment, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process, selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        pending = bytearray()
        received = 0

        def send(message):
            process.stdin.write(json.dumps(message, separators=(",", ":")).encode() + b"\n")
            process.stdin.flush()

        def response(wanted):
            nonlocal received
            while True:
                if b"\n" in pending:
                    line, _, partial = pending.partition(b"\n")
                    pending[:] = partial
                    message = json.loads(line)
                    if "id" not in message and "method" in message:
                        continue
                    require(message.get("id") == wanted and "method" not in message and "result" in message,
                            "Respuesta de cuota ausente o incompatible")
                    return message["result"]
                wait = deadline - monotonic()
                require(wait > 0 and selector.select(wait), "Tiempo agotado al leer la cuota")
                block = os.read(process.stdout.fileno(), 16384)
                received += len(block)
                require(block and received <= MAX_BYTES, "Protocolo de cuota incompleto o demasiado grande")
                pending.extend(block)

        try:
            send({"method": "initialize", "id": 0, "params": {"clientInfo": {"name": "atlas_quota",
                                                                           "title": "Atlas quota", "version": "1"}}})
            response(0)
            send({"method": "initialized", "params": {}})
            send({"method": "account/rateLimits/read", "id": 1})
            limits = response(1)
            windows = read_windows(limits)
            if not check_account:
                return windows
            send({"method": "account/read", "id": 2, "params": {"refreshToken": False}})
            account = response(2)
            send({"method": "config/read", "id": 3, "params": {}})
            config = response(3)["config"]
            send({"method": "model/list", "id": 4, "params": {"includeHidden": True, "limit": 100}})
            models = response(4)["data"]
            return dict(windows=windows, profile=check_profile(account, config, models, limits))
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    require(os.getuid() == os.geteuid() == OBSERVER_UID, "Identidad atlas-observer obligatoria")
    for path in (HOME, HOME / ".codex"):
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == OBSERVER_UID and not info.st_mode & 0o077,
                "Directorio de cuenta sin custodia")
    auth = (HOME / ".codex/auth.json").lstat()
    require(stat.S_ISREG(auth.st_mode) and auth.st_uid == OBSERVER_UID and not auth.st_mode & 0o077,
            "La caché de autenticación no está en custodia")
    binary = CODEX.lstat()
    require(stat.S_ISREG(binary.st_mode) and binary.st_uid == 0 and not binary.st_mode & 0o022
            and CODEX.resolve(strict=True) == CODEX, "Binario Codex sin custodia")
    with CODEX.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == CODEX_SHA256, "Huella Codex divergente")
    environment = {"HOME": str(HOME), "CODEX_HOME": str(HOME / ".codex"), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    with TemporaryDirectory(prefix="atlas-codex-quota-") as work:
        command = [str(CODEX)]
        for key, value in {**SETTINGS, "log_dir": work}.items():
            command.extend(("-c", key + "=" + json.dumps(value)))
        status = subprocess.run([*command, "login", "status"], env=environment, cwd=work, capture_output=True,
                                timeout=10)
        require(status.returncode == 0 and b"Logged in using ChatGPT" in status.stdout + status.stderr,
                "La identidad separada requiere autenticación ChatGPT")
        report = query_windows([*command, "app-server"], environment=environment, cwd=work, check_account=True)
    print(json.dumps({"captured_at": datetime.now(timezone.utc).isoformat(), **report}, sort_keys=True))


if __name__ == "__main__":
    main()
