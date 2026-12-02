#!/usr/bin/env python3
"""Readback previo a una intervención PGX. No instala ni arranca procesos del proyecto."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import pwd
import shutil
import stat
import subprocess


ROLES = ("atlas-custody", "atlas-observer", "atlas-runner")
IPC = ("atlas-supervisor-ipc", "atlas-observer-ipc")
UNITS = ("atlas-tfg-supervisor.service", "atlas-tfg-observer.service")


def invoke(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=10)


def checksum(filename):
    with filename.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def inspect(project):
    project = project.resolve(strict=True)
    lease = project / ".runtime/stagelease"
    base = project / ".runtime/mvp-general-development"
    original = base / "two-development-scenes-20261201"
    scope = original / "pipeline/dev-7c9f-qwen-e0.scope.json"
    preflight = invoke("hostname")
    conflicts = []
    for key in ROLES + IPC:
        databases = ("passwd", "group") if key in ROLES else ("group",)
        for database in databases:
            result = invoke("getent", database, key)
            if result.returncode not in (0, 2):
                raise ValueError(f"NSS no verificable para {key}")
            if result.returncode == 0:
                conflicts.append(f"{database}:{key}")
    for value in ("/srv/atlas-tfg", "/opt/atlas-tfg", *("/etc/systemd/system/" + name for name in UNITS)):
        if os.path.lexists(value):
            conflicts.append(value)
    for name in UNITS:
        result = invoke("systemctl", "show", name, "--property=LoadState", "--value")
        if result.returncode or result.stdout.strip() != "not-found":
            conflicts.append(f"systemd:{name}")
    lease_status = lease.lstat()
    operator = pwd.getpwnam("dataai")
    pristine = checksum(scope) == "a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8"
    tools = {name: shutil.which(name) is not None
             for name in ("aa-exec", "unshare", "systemd-run", "getent", "useradd", "groupadd", "rsync", "python3")}
    devices = {path: stat.S_ISCHR(Path(path).lstat().st_mode)
               for path in ("/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-uvm")}
    return {
        "host": preflight.stdout.strip(), "architecture": platform.machine(), "conflicts": conflicts,
        "prerequisites": {"system_tools": tools, "cuda_character_devices": devices,
                          "cgroup_v2": Path("/sys/fs/cgroup/cgroup.controllers").is_file(),
                          "operator_uid": operator.pw_uid, "lease_private_owned": lease_status.st_uid == operator.pw_uid
                          and stat.S_ISDIR(lease_status.st_mode) and stat.S_IMODE(lease_status.st_mode) == 0o700,
                          "original_e0_sha256_ok": pristine,
                          "rootlesskit_profile_present": Path("/etc/apparmor.d/rootlesskit").is_file()},
        "lease_has_owner_record": (lease / "owner.json").is_file(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(inspect(args.project), sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
