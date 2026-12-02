#!/usr/bin/env python3
"""Registra distribuciones y aristas activas sin importar paquetes de modelos."""

import argparse
from collections import defaultdict, deque
from hashlib import sha256
from importlib.metadata import distributions
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename


MODELS = {
    "qwen_text": ("torch", "transformers", "accelerate", "safetensors", "psutil"),
    "f53": ("torch", "transformers", "safetensors", "psutil", "jsonschema", "lm-format-enforcer"),
    "dq_pilot": ("torch", "torchvision", "transformers", "accelerate", "safetensors", "numpy",
                 "pillow", "psutil", "pyyaml", "jsonschema"),
    "qwen_vl": ("torch", "torchvision", "transformers", "accelerate", "safetensors", "pillow",
                "psutil", "numpy", "jsonschema", "lm-format-enforcer"),
    "ct2l": ("torch", "torchvision", "clip", "numpy", "pillow", "ftfy", "regex", "tqdm",
             "pyyaml", "transformers", "accelerate"),
}
WHEEL_LINE = re.compile(r"\S+ @ (https://\S+) --hash=sha256:([0-9a-f]{64})")


def wheel_identities(lock):
    pinned = {}
    for line in lock.read_text().splitlines():
        if match := WHEEL_LINE.fullmatch(line):
            filename = unquote(Path(urlsplit(match[1]).path).name)
            package, version, _, _ = parse_wheel_filename(filename)
            pinned[(package, str(version))] = {"filename": filename, "sha256": match[2]}
    return pinned


def closure(installed, names):
    pending = deque((name, "") for name in names)
    visited, edges, gaps = set(), set(), set()
    while pending:
        name, extra = pending.popleft()
        if (name, extra) in visited:
            continue
        visited.add((name, extra))
        dist = installed.get(name)
        if dist is None:
            gaps.add(f"Ausente: {name}")
            continue
        for line in dist.requires or ():
            req = Requirement(line)
            if req.marker and not req.marker.evaluate({"extra": extra}):
                continue
            target = canonicalize_name(req.name)
            edges.add((name, extra, target, str(req)))
            if target in installed and not req.specifier.contains(installed[target].version, prereleases=True):
                gaps.add(f"{name} requiere {req}; instalado {installed[target].version}")
            pending.append((target, ""))
            pending.extend((target, value) for value in req.extras)
    return {name for name, _ in visited}, sorted(edges), sorted(gaps)


def describe(site, lock, profiles):
    candidates = list(distributions(path=[str(site)]))
    installed = {canonicalize_name(dist.metadata["Name"]): dist for dist in candidates}
    if len(candidates) != len(installed):
        raise ValueError(f"Distribuciones duplicadas en {site}")
    used, results = set(), {}
    for profile in profiles:
        names, edges, gaps = closure(installed, MODELS[profile])
        used.update(names)
        results[profile] = {"roots": MODELS[profile], "distributions": sorted(names),
                            "active_requires_dist": edges, "gaps": gaps}
    artifacts = {}
    for name in sorted(used & installed.keys()):
        dist = installed[name]
        record = dist.read_text("RECORD")
        direct = json.loads(dist.read_text("direct_url.json") or "{}")
        artifacts[name] = {
            "version": dist.version, "metadata_sha256": sha256(dist.read_text("METADATA").encode()).hexdigest(),
            "record_sha256": sha256(record.encode()).hexdigest() if record else None,
            "artifact_in_independent_lock": lock.get((name, dist.version)),
            "vcs_commit": direct.get("vcs_info", {}).get("commit_id"),
        }
    return {"profiles": results, "installed_metadata": artifacts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-site", type=Path, required=True)
    parser.add_argument("--ct2l-site", type=Path, required=True)
    parser.add_argument("--shared-lock", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    lock = wheel_identities(args.shared_lock)
    report = {
        "contract": "atlas-model-python-dependency-audit/v1",
        "shared_lock_sha256": sha256(args.shared_lock.read_bytes()).hexdigest(),
        "shared": describe(args.shared_site, lock, ("qwen_text", "f53", "dq_pilot", "qwen_vl")),
        "ct2l": describe(args.ct2l_site, lock, ("ct2l",)),
        "model_imports": 0, "cuda_probes": 0, "installations": 0,
    }
    with args.out.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    for section in ("shared", "ct2l"):
        for profile, row in report[section]["profiles"].items():
            print(profile, len(row["distributions"]), len(row["active_requires_dist"]), row["gaps"])


if __name__ == "__main__":
    main()
