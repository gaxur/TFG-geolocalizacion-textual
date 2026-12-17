from importlib import import_module
import json, stat
import pytest
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime, DQPilotRuntimeError, RuntimePolicy
import research.dq_pilot_gb10_runtime_v1 as runtime_module
_dq_pilot14_gb10_runtime_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot14_gb10_runtime")
Backend = _dq_pilot14_gb10_runtime_fixtures.Backend
Probe = _dq_pilot14_gb10_runtime_fixtures.Probe
authorization = _dq_pilot14_gb10_runtime_fixtures.authorization
IDENTITIES = _dq_pilot14_gb10_runtime_fixtures.IDENTITIES
write_request = _dq_pilot14_gb10_runtime_fixtures.write_request
SCHEMA = _dq_pilot14_gb10_runtime_fixtures.SCHEMA

from research.dq_pilot_generation_transaction_v1 import (
    DurableJsonWriter,
    GenerationTransaction,
    GenerationTransactionError,
    sha_file,
)

RAW_OK = "<think>private fixture reasoning</think><question>Is the entrance arched?</question>"
RAW_INTERNAL = (
    "<think>private fixture reasoning</think><question>Which candidate image has an arch?</question>"
)


def transaction(tmp_path, fault=None):
    return GenerationTransaction.prepare(
        tmp_path / "operation",
        request_sha256="a" * 64,
        request_id="fixture-request",
        writer=DurableJsonWriter(fault),
    )


def test_private_raw_committed_before_accept_and_public_projection(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    private = tx.commit_private(RAW_OK, {"generated_tokens": 8})
    tx.validation_started()
    tx.host_decision(
        decision="ACCEPT",
        reasons=[],
        question="Is the entrance arched?",
        raw_commit_sha256=private["raw_commit_sha256"],
    )
    projection = {
        "question": "Is the entrance arched?",
        "raw_output_sha256": private["raw_output_sha256"],
        "reasoning_public": False,
    }
    tx.public_projection(projection)
    tx.terminal(status="PUBLISHED")
    assert (
        tx.journal()["state"] == "TERMINAL_COMMITTED"
        and (tx.root / "private/native-output.json").is_file()
        and (tx.root / "host-decision.json").is_file()
        and (tx.root / "generation-projection.json").is_file()
    )
    assert (
        stat.S_IMODE((tx.root / "private").stat().st_mode) == 0o700
        and stat.S_IMODE((tx.root / "private/native-output.json").stat().st_mode) == 0o600
    )
    assert "private fixture reasoning" not in (tx.root / "generation-projection.json").read_text()


def test_internal_reference_rejected_but_private_raw_auditable(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    private = tx.commit_private(RAW_INTERNAL, {"generated_tokens": 10})
    tx.validation_started()
    tx.host_decision(
        decision="REJECT",
        reasons=["question:internal_reference"],
        question=None,
        raw_commit_sha256=private["raw_commit_sha256"],
    )
    tx.terminal(status="HOST_REJECTED")
    decision = json.loads((tx.root / "host-decision.json").read_text())
    assert (
        decision["decision"] == "REJECT"
        and decision["publishable"] is False
        and decision["reason_codes"] == ["question:internal_reference"]
    )
    assert (
        (tx.root / "private/native-output.json").is_file()
        and not (tx.root / "generation-projection.json").exists()
        and tx.resume_action() == "RETURN_TERMINAL"
    )


def test_format_rejection_is_auditable(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    private = tx.commit_private("not xml", {"generated_tokens": 2})
    tx.validation_started()
    tx.host_decision(
        decision="REJECT",
        reasons=["native_output:format_invalid"],
        question=None,
        raw_commit_sha256=private["raw_commit_sha256"],
    )
    tx.terminal(status="HOST_REJECTED")
    assert json.loads((tx.root / "host-decision.json").read_text())["reason_codes"] == [
        "native_output:format_invalid"
    ]


@pytest.mark.parametrize(
    "failure_stage",
    ["private_raw:write", "private_raw:fsync_file", "private_raw:rename", "private_raw:fsync_dir"],
)
def test_private_persistence_failures_never_reach_validation(tmp_path, failure_stage):
    def fail(stage):
        if stage == failure_stage:
            raise OSError("injected")

    tx = transaction(tmp_path, fail)
    tx.mark_generate_started()
    with pytest.raises(GenerationTransactionError) as caught:
        tx.commit_private(RAW_OK, {"generated_tokens": 8})
    assert (
        caught.value.code == "PERSISTENCE_FAILED"
        and not (tx.root / "host-decision.json").exists()
        and not (tx.root / "generation-projection.json").exists()
    )


def test_crash_between_generation_and_raw_is_uncertain_no_retry(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    assert tx.resume_action() == "UNCERTAIN_NO_RETRY" and not (tx.root / "private/raw-commit.json").exists()


def test_crash_after_raw_before_validation_resumes_validation_without_generate(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    tx.commit_private(RAW_OK, {"generated_tokens": 8})
    assert tx.resume_action() == "RESUME_VALIDATION"
    raw, metrics, commit = tx.read_private()
    assert raw == RAW_OK and metrics["generated_tokens"] == 8


def test_resume_validation_rejects_without_new_generation(tmp_path):
    from research.dq_pilot_zero_shot_v1 import DQPilotHostError

    tx = transaction(tmp_path)
    tx.mark_generate_started()
    tx.commit_private(RAW_INTERNAL, {"generated_tokens": 10})
    calls = []

    def validator(raw):
        calls.append(raw)
        raise DQPilotHostError(["question:internal_reference"])

    result = tx.resume_validation(validator)
    assert (
        len(calls) == 1
        and result["resumed_without_generate"] is True
        and result["decision"]["decision"] == "REJECT"
        and tx.resume_action() == "RETURN_TERMINAL"
    )


def test_crash_after_accept_resumes_publication(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    private = tx.commit_private(RAW_OK, {})
    tx.validation_started()
    tx.host_decision(
        decision="ACCEPT",
        reasons=[],
        question="Is the entrance arched?",
        raw_commit_sha256=private["raw_commit_sha256"],
    )
    assert tx.resume_action() == "RESUME_PUBLICATION"


def test_crash_after_projection_resumes_terminal_commit(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    private = tx.commit_private(RAW_OK, {})
    tx.validation_started()
    tx.host_decision(
        decision="ACCEPT",
        reasons=[],
        question="Is the entrance arched?",
        raw_commit_sha256=private["raw_commit_sha256"],
    )
    tx.public_projection({"question": "Is the entrance arched?", "reasoning_public": False})
    assert tx.resume_action() == "RESUME_TERMINAL_COMMIT"


def test_idempotent_existing_artifact_and_divergent_rejected(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    first = tx.commit_private(RAW_OK, {"generated_tokens": 8})
    second = tx.commit_private(RAW_OK, {"generated_tokens": 8})
    assert first == second
    with pytest.raises(GenerationTransactionError, match="divergente"):
        tx.writer.write_once(
            tx.root / "private/native-output.json", {"different": True}, mode=0o600, stage="private_raw"
        )


def test_private_hash_chain(tmp_path):
    tx = transaction(tmp_path)
    tx.mark_generate_started()
    result = tx.commit_private(RAW_OK, {"generated_tokens": 8})
    commit = json.loads((tx.root / "private/raw-commit.json").read_text())
    assert (
        commit["native_output_file_sha256"] == sha_file(tx.root / "private/native-output.json")
        and commit["generation_metadata_sha256"] == sha_file(tx.root / "private/generation-metadata.json")
        and result["raw_commit_sha256"] == sha_file(tx.root / "private/raw-commit.json")
    )


class RejectBackend(Backend):
    def generate(self, *, request, request_root):
        self.generates += 1
        return {
            "raw_output": "<think>private rejected fixture</think><question>Which candidate image has an arch?</question>",
            "generated_tokens": 10,
            "generation_ms": 2,
            "image_preparation_ms": 1,
            "time_to_first_token_ms": 0.5,
            "tokens_per_second": 5,
        }


class FormatBackend(Backend):
    def generate(self, *, request, request_root):
        self.generates += 1
        return {"raw_output": "invalid native output", "generated_tokens": 3, "generation_ms": 1}


class RejectSecondBackend(RejectBackend):
    def generate(self, *, request, request_root):
        if not self.generates:
            return Backend.generate(self, request=request, request_root=request_root)
        return super().generate(request=request, request_root=request_root)


@pytest.mark.parametrize(
    "factory,reason",
    [
        (RejectBackend, "question:internal_reference"),
        (FormatBackend, "native_output:format_invalid"),
        (RejectSecondBackend, "question:internal_reference"),
    ],
)
def test_runtime_rejection_preserves_private_before_host_decision(tmp_path, factory, reason):
    backend = factory()
    second = factory is RejectSecondBackend
    request = write_request(tmp_path / "request", round_index=int(second))
    operation = tmp_path / "operation"
    runtime = DQPilotRuntime(
        backend=backend,
        probe=Probe(),
        policy=RuntimePolicy(
            mode="resident", maximum_requests_per_session=2, maximum_model_loads_per_session=1
        ),
        outcome_schema=SCHEMA,
    )
    if second:
        first = write_request(tmp_path / "first-request", round_index=0)
        output = tmp_path / "first-output"
        runtime.execute(
            request_path=first,
            authorization=authorization(first, output_root=output),
            operation_root=output,
            identities=IDENTITIES,
        )
        assert (output / "generation-projection.json").is_file()
    with pytest.raises(DQPilotRuntimeError) as caught:
        runtime.execute(
            request_path=request,
            authorization=authorization(request, output_root=operation),
            operation_root=operation,
            identities=IDENTITIES,
        )
    assert (
        caught.value.code == "PUBLIC_OUTPUT_INVALID"
        and backend.generates == 1 + int(second)
        and backend.loads == 1
    )
    assert (
        (operation / "private/native-output.json").is_file()
        and (operation / "private/generation-metadata.json").is_file()
        and (operation / "private/raw-commit.json").is_file()
    )
    decision = json.loads((operation / "host-decision.json").read_text())
    terminal = json.loads((operation / "terminal-commit.json").read_text())
    assert (
        decision["decision"] == "REJECT"
        and reason in decision["reason_codes"]
        and decision["publishable"] is False
        and terminal["status"] == "HOST_REJECTED"
    )
    assert (
        not (operation / "generation-projection.json").exists()
        and not (operation / "public-result.json").exists()
    )
    assert "private rejected fixture" not in (operation / "failure.json").read_text()


def test_internal_reference_patterns_controlled_examples():
    from research.dq_pilot_zero_shot_v1 import INTERNAL

    positives = [
        "Which candidate image has an arch?",
        "Can you see this photo?",
        "Which camera view shows a tower?",
        "Does Candidate Place 2 have balconies?",
        "Which ranking is correct?",
        "Is this Mapillary picture curved?",
        "Does the building have a camera-shaped sign?",
    ]
    negatives = [
        "Is there an arched entrance?",
        "Can you see a stone facade?",
        "Is there a photographic mural?",
        "Does the building have a lens-shaped sign?",
        "Is the possible street curved?",
        "Is the candidate street curved?",
    ]
    assert all(INTERNAL.search(value) for value in positives)
    assert all(not INTERNAL.search(value) for value in negatives)


def test_persistence_failure_after_generate_releases_and_never_validates(tmp_path, monkeypatch):
    backend = RejectBackend()
    request = write_request(tmp_path / "request")
    operation = tmp_path / "operation"
    runtime = DQPilotRuntime(
        backend=backend,
        probe=Probe(),
        policy=RuntimePolicy(
            mode="resident", maximum_requests_per_session=2, maximum_model_loads_per_session=1
        ),
        outcome_schema=SCHEMA,
    )

    def fail(self, raw, metrics):
        raise runtime_module.GenerationTransactionError("PERSISTENCE_FAILED", "private_raw", "injected")

    monkeypatch.setattr(runtime_module.GenerationTransaction, "commit_private", fail)
    with pytest.raises(DQPilotRuntimeError) as caught:
        runtime.execute(
            request_path=request,
            authorization=authorization(request, output_root=operation),
            operation_root=operation,
            identities=IDENTITIES,
        )
    assert (
        caught.value.code == "PRIVATE_PERSISTENCE_FAILED"
        and backend.generates == 1
        and backend.releases == 1
        and runtime.state in {"FAILED", "NEW"}
    )
    assert (
        not (operation / "host-decision.json").exists()
        and not (operation / "generation-projection.json").exists()
    )
    assert "private rejected fixture" not in (operation / "release.json").read_text()
