"""Verifica la reproyección de Q1 sin abrir una sesión ni ejecutar modelos."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import UUID


def load(root, name):
    raw = (root / name).read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def audit(root, session_id, *, expected_session_sha256, expected_validator_sha256):
    from research import dq_pilot_flexible_v1 as flexible
    from research.dq_pilot_supervised_v1 import validate_terminal
    from scripts.prepare_dq_pilot52_visual import digest, require

    session, session_sha = load(root, f"sessions/{session_id}.json")
    require(session_sha == expected_session_sha256
            and (session["id"], session["source"], session["round"], session["status"], session["stop_code"])
            == (str(session_id), "supervised", 0, "stopped", "INVALID_QUESTION")
            and not session["turns"] and len(session["rankings"]) == len(session["panels"]) == 1,
            "La sesión archivada no corresponde a la Q1 detenida")
    validator_sha = sha256(Path(flexible.__file__).read_bytes()).hexdigest()
    require(validator_sha == expected_validator_sha256, "El validador corregido no coincide con la huella prevista")

    row = session["workers"][-1]
    operation, record = row["operation"], row["terminal"]
    operation_id = UUID(operation["operation_id"])
    require(operation["stage"] == "question" and operation["round"] == 0
            and operation["session_id"] == session["id"]
            and row["status"] == record["status"] == "INVALID_QUESTION"
            and record["released"] is True and not record["result"]
            and all(record[key] == value for key, value in operation.items()),
            "El terminal de la sesión no corresponde a una Q1 liberada")

    packet = root / "operations" / str(operation_id)
    pending, plan_sha = load(packet, "pending.json")
    expected, plan = pending["expected"], pending["plan"]
    operation_sha = digest(expected)
    terminal, terminal_sha = load(packet, f"inbox/terminals/{operation_id}.json")
    decision, _ = load(packet, f"state/{operation_sha}/decision.json")
    postflight = decision["postflight"]
    require(expected["operation_id"] == str(operation_id)
            and plan["operation_sha256"] == operation_sha and plan["execution_variant"] == "gb10_ats_sequential"
            and decision["terminal"] == terminal == record["telemetry"]["supervisor_terminal"]
            and terminal["status"] == "FAILED" and terminal["process"]["exit_code"] == 2
            and digest(postflight) == terminal["evidence"]["postflight_sha256"]
            and postflight["lease_operation_sha256"] == operation_sha
            and postflight["dq_post_exit"]["invocation_id"] == terminal["process"]["execution_id"]
            and postflight["dq_post_exit"]["cgroup_state"] == "removed"
            and postflight["resource_release_verified"] is True and postflight["cuda_pids"] == []
            and postflight["stop_reason"] is None and postflight["timed_out"] is False
            and all(terminal["release"][key] is True for key in ("verified", "worker_released", "cuda_released")),
            "El supervisor no acredita la procedencia y liberación de Q1")
    validate_terminal(expected, terminal)

    request, request_sha = load(packet, "packet/request.json")
    panel, panel_file_sha = load(packet, "packet/panel.json")
    _, ranking_file_sha = load(packet, "packet/ranking.json")
    require(request == expected["input"]["request"]
            and request_sha == plan["files"]["request"] == expected["input"]["request_sha256"]
            and panel_file_sha == plan["files"]["panel"]
            and ranking_file_sha == plan["files"]["ranking"]
            and request["visual_profile"] == "B_adaptive" and request["round_index"] == 0
            and request["history"]["turn_count"] == 0 and request["history"]["prior_questions"] == []
            and len(request["images"]) == len(panel["images"]) and len(request["images"]) in (9, 10),
            "La petición, el panel o el historial difieren del plan")
    for image in request["images"]:
        ref = image["image_ref"]
        require(ref in {f"I{index}" for index in range(1, 11)}
                and image["logical_path"] == f"media/{ref}.jpg", "Ruta de imagen fuera del panel")
        raw_image = (packet / "packet" / image["logical_path"]).read_bytes()
        require(sha256(raw_image).hexdigest() == image["sha256"] and len(raw_image) == image["size_bytes"],
                "Imagen archivada divergente")

    host, host_sha = load(packet, "execution/host-decision.json")
    raw, raw_file_sha = load(packet, "execution/private/native-output.json")
    raw_commit, raw_commit_sha = load(packet, "execution/private/raw-commit.json")
    commit, commit_sha = load(packet, "execution/terminal-commit.json")
    raw_sha = sha256(raw["raw_output"].encode()).hexdigest()
    require(all(doc["request_sha256"] == request_sha for doc in (host, raw, raw_commit, commit))
            and (host["decision"], host["publishable"], host["reason_codes"]) == (
                "REJECT", False, ["question:temporary"])
            and host["raw_commit_sha256"] == raw_commit_sha
            and raw["public"] is False and raw["raw_output_sha256"] == raw_sha
            and raw_commit["raw_output_sha256"] == raw_sha and raw_commit["native_output_file_sha256"] == raw_file_sha
            and commit["status"] == "HOST_REJECTED" and commit["automatic_retry_permitted"] is False
            and commit["refs"] == {"host_decision_sha256": host_sha, "raw_commit_sha256": raw_commit_sha,
                                  "raw_output_sha256": raw_sha},
            "La salida privada o el rechazo histórico difieren de sus recibos")
    projection = flexible.project_flexible_round(raw["raw_output"], request=request, request_sha256=request_sha)
    return {
        "contract": "atlas-archived-dq-q1-offline-audit/v1",
        "session_id": str(session_id), "session_file_sha256": session_sha,
        "operation_id": str(operation_id),
        "plan_file_sha256": plan_sha, "terminal_sha256": terminal_sha,
        "host_commit_sha256": commit_sha, "native_output_file_sha256": raw_file_sha,
        "prompt_sha256": request["native_prompt_identity"]["system_prompt_sha256"],
        "request_sha256": request_sha, "panel_sha256": request["source_panel_sha256"],
        "validator_sha256": validator_sha, "archived_status": record["status"],
        "archived_policy_compliant": terminal["release"]["policy_compliant"],
        "offline_question": projection["public_question"], "answer_count": projection["answer_count"],
        "semantic_review_required": projection["semantic_review_required"],
        "session_resumed": False, "model_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_root", type=Path)
    parser.add_argument("session_id", type=UUID)
    parser.add_argument("--runtime-root", type=Path, required=True, help="Copia corregida del runtime DQ56")
    parser.add_argument("--session-sha256", required=True, help="SHA-256 del fichero de sesión histórico")
    parser.add_argument("--validator-sha256", required=True)
    args = parser.parse_args()
    runtime_root = args.runtime_root.resolve(strict=True)
    project_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(runtime_root))
    from src import tfg_phase0

    companion = project_root.with_name(f"{project_root.name}-maplibre-pgx")
    tfg_phase0.__path__.extend(str(root / "src/tfg_phase0") for root in (runtime_root, companion))
    from scripts.prepare_dq_pilot52_visual import digest

    report = audit(args.archive_root, args.session_id, expected_session_sha256=args.session_sha256,
                   expected_validator_sha256=args.validator_sha256)
    print(json.dumps({**report, "sha256": digest(report)}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
