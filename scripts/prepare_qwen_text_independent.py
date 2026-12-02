#!/usr/bin/env python3
"""Reutiliza los recibos CUDA de Qwen textual y verifica el puerto actual offline."""

import argparse
from importlib.metadata import version
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"
NATIVE = BASE / "native-ct2l-text-dq-q3-compact-history-20261201"
SHARED = BASE / "python-dq56-f53-independiente-20261130/venv"
CLOSURE = BASE / "f53-e3-conditioned-closure-offline-20261201/operational"
ARCHIVES = (
    ("mapillary-ordinary-20261130", "8ef07abe-859b-4ca1-8c9f-4369ba1f45b3"),
    ("mapillary-q1-novedad-20261130", "63db0de0-8b36-432c-9606-f7e541e789b4"),
    ("mapillary-q2-anchored-20261130", "ee8099e7-d387-41ec-99e1-4cbd586a5cb5"),
    ("mapillary-q3-compact-history-20261201", "f658aebe-8eeb-48b1-a3c6-d5c331d356a0"),
)

sys.path[:0] = [str(ROOT), str(NATIVE)]

from src import tfg_phase0
tfg_phase0.__path__.append(str(NATIVE / "src/tfg_phase0"))

from scripts import qwen_gb10_ats_text as ats, qwen_gb10_supervised_text as port
from scripts.f53_independent_runtime import installed_assets, sha256, worker_origins
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require
from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
from src.tfg_phase0 import dialogue_text_blocks as blocks


def archived(directory, operation, accepted, query):
    paths = {"plan": directory / "pending.json", "worker": directory / "execution/worker-cuda.json",
             "terminal": directory / f"inbox/terminals/{operation}.json", "admission": directory / "text-admission.json"}
    pending, proof, terminal, admission = (read(path) for path in paths.values())
    expected, plan = pending["expected"], pending["plan"]
    inp, result = expected["input"], terminal["result"]
    operation_sha = digest(expected)
    paths["postflight"] = directory / "state" / operation_sha / "decision.json"
    paths["lease_release"] = ROOT / ".runtime/stagelease" / f"{operation_sha}.release.json"
    release, decision = read(paths["lease_release"]), read(paths["postflight"])
    require(plan["profile"] == port.PROFILE and terminal["status"] == "SUCCEEDED"
            and expected["operation_id"] == operation and decision["terminal"] == terminal
            and operation_sha == plan["operation_sha256"] == terminal["operation_sha256"] == proof["operation_sha256"]
            and terminal["release"]["verified"] and terminal["release"]["cuda_released"] and terminal["release"]["policy_compliant"]
            and release["cgroup_state"] == "removed" and release["terminal_sha256"] == digest(terminal)
            and release["postflight_sha256"] == terminal["evidence"]["postflight_sha256"] == digest(decision["postflight"])
            and terminal["evidence"]["worker_release_sha256"] == digest(proof)
            and result["raw_output"] == proof["raw_output"] and terminal["output_sha256"] == proof["result_sha256"] == digest(result),
            f"Recepción histórica Qwen divergente: {operation}")
    provenance = proof["independent_runtime"]
    runtime = expected["text_independent_runtime"]
    require(plan["independent_runtime"] == runtime and runtime["python"] == provenance["python"] == sys.executable
            and runtime["decoder_seal_sha256"] == provenance["decoder_seal_sha256"]
            and proof["device"] == "cuda" and proof["generations"] == 1 and proof["stop_reason"] == "eos"
            and proof["tensors"] == 399 and not proof["possible_truncation"]
            and {"torch", "transformers", "tokenizers", "safetensors"} <= provenance["modules"].keys()
            and all(Path(path).is_relative_to(SHARED) for path in provenance["modules"].values())
            and all("vllm-docker" not in Path(path).parts for path in provenance["mapped_libraries"]),
            "Origen del worker Qwen histórico divergente")
    proposal = blocks.cartographic_proposal(inp["state"], inp["turns"], inp["request"], raw_output=result["raw_output"],
                                          producer=expected["model"]["model_id"])
    require(proposal == accepted["proposal"] and digest(proposal) == admission["proposal_sha256"] == accepted["review"]["proposal_sha256"],
            "La propuesta Qwen no reproduce la archivada")
    applied = blocks.accept(inp["state"], proposal, accepted["review"], arm=inp["arm"])
    active_text = " ".join(blocks.active_units(applied).values())
    require(blocks.text_digest(active_text) == query["text_sha256"] and digest(applied) == query["state_sha256"],
            "La propuesta admitida no reproduce la entrada CT2L histórica")
    return expected, plan, proof, paths


def prepare(directory):
    require(not directory.exists() and directory.is_relative_to(BASE), "Destino de preparación Qwen inválido")
    require(Path(sys.prefix).resolve() == SHARED and os.environ.get("CUDA_VISIBLE_DEVICES") == "",
            "La comprobación offline requiere el venv DQ56 con CUDA oculta")
    import torch
    from transformers import AutoTokenizer

    require(not torch.cuda.is_initialized() and torch.version.cuda == "13.0"
            and all(version(name) == pin for name, pin in port.RUNTIME_VERSIONS.items()), "Versiones instaladas ajenas al perfil ATS")
    closure_path = CLOSURE / "consolidated-report.json"
    closure = read(closure_path)
    session_file, = (name for name in closure["sha256"] if name.startswith("expanded/sessions/"))
    session_path = CLOSURE / session_file
    session = read(session_path)
    require(sha256(session_path) == closure["sha256"][session_file] and session["status"] == "completed",
            "Cierre funcional E3 divergente")
    rows = []
    tokenizer = checkpoint = runtime = None
    for index, (area, operation) in enumerate(ARCHIVES):
        source = BASE / area / "expanded/operations" / operation
        query = closure["history"]["stages"][index]["ct2l_query"]
        require(query == session["queries"][index], "La referencia CT2L diverge del cierre")
        expected, historical_plan, proof, sources = archived(source, operation, session["text_proposals"][index], query)
        if tokenizer is None:
            checkpoint = expected["checkpoint"]
            runtime = expected["text_independent_runtime"]
            installed_assets(runtime)
            tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
        require(expected["checkpoint"] == checkpoint and expected["text_independent_runtime"] == runtime,
                "Las etapas Qwen usan entornos o checkpoints diferentes")
        plan = port.build(expected, files=port.text_assets(expected), image_id=None)
        config, _ = ats.arguments(expected)
        tokens, count = tokenize(tokenizer, {"prompt": expected["input"]["prompt"], "generation": config})
        require(count == proof["input_tokens"] and tokens["input_ids"].device.type == "cpu",
                "La tokenización offline difiere de la longitud archivada")
        rows.append({"stage": expected["stage"], "operation_id": operation, "historical_cuda_qualified": True,
                     "decision": session["text_proposals"][index]["review"]["decision"], "input_tokens": count,
                     "input_ids_sha256": digest(tokens["input_ids"][0].tolist()), "accepted_text_sha256": query["text_sha256"],
                     "generation_seconds": proof["generation_seconds"], "load_seconds": proof["load_seconds"],
                     "current_plan_sha256": digest(plan), "historical_plan_sha256": digest(historical_plan),
                     "current_plan_reproduces_historical_bytes": plan == historical_plan,
                     "sources": {key: {"path": str(path), "sha256": sha256(path)} for key, path in sources.items()}})
    current_origins = worker_origins(runtime)
    require(not torch.cuda.is_initialized(), "La preparación offline inicializó CUDA")
    directory.mkdir(mode=0o700)
    runtime_path = directory / "runtime.json"
    publish(runtime_path, native_bytes(runtime))
    report = {"contract": "qwen-text-independent-offline/v1", "status": "READY_FOR_ISOLATED_INTEGRATION_CHECK",
              "archived_cases": rows, "runtime": {"path": str(runtime_path), "sha256": sha256(runtime_path)},
              "closure_sha256": sha256(closure_path), "closure_session_sha256": sha256(session_path),
              "cuda_build": torch.version.cuda, "origins": current_origins,
              "candidate_settings": {"ATLAS_QWEN_TEXT_PROFILE": "gb10_ats", "ATLAS_QWEN_TEXT_RUNTIME": str(runtime_path)},
              "model_loads": 0, "inferences": 0, "downloads": 0, "service_activation": False}
    publish(directory / "offline-proof.json", native_bytes(report))
    print(sha256(directory / "offline-proof.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    prepare(parser.parse_args().directory.resolve())
