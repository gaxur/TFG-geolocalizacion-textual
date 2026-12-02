"""Contrato de entrada y telemetría para la generación supervisada de bloques."""

from . import dialogue_text_blocks as blocks

JOINT_MAX_NEW_TOKENS = 384


def operation_input(state, turns, *, arm, recovery=False, protected_toponyms=None, provenance=None,
                    units_only=False, units_prompt_version=blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION):
    protected = {str(key): list(names) for key, names in (protected_toponyms or {}).items()}
    request = blocks.cartographic_request(
        state, turns, arm=arm, recover_base=recovery, units_only=units_only, units_prompt_version=units_prompt_version,
        protected_toponyms={int(key): names for key, names in protected.items()},
    )
    return {
        "state": state, "turns": list(turns), "arm": arm, "recovery": recovery,
        "protected_toponyms": protected, "request": request, "provenance": dict(provenance or {}),
        "description_sha256": state["original"]["sha256"],
        "session_sha256": blocks.digest(state), "transcript_sha256": blocks.digest(list(turns)),
        "prompt": request["prompt"], "prompt_sha256": request["prompt_sha256"],
    }


def validate_input(value, *, stage):
    request = value["request"]
    expected_stage = f"E{request['turn_indices'][-1]}"
    if stage != expected_stage or value != operation_input(
        value["state"], value["turns"], arm=value["arm"], recovery=value["recovery"],
        protected_toponyms=value["protected_toponyms"], provenance=value["provenance"],
        units_only=request["prompt_version"] in blocks.UNITS_PROMPT_VERSIONS,
        units_prompt_version=request["prompt_version"],
    ):
        raise blocks.BlockError("fuentes o prompt en_cartographic divergentes")


def generation_config(base, value):
    return {**base, "max_new_tokens": JOINT_MAX_NEW_TOKENS if value["recovery"] else base["max_new_tokens"]}


def completion_telemetry(ids, *, eos_ids, limit):
    at_limit = len(ids) == limit
    eos = ids[-1] if ids and ids[-1] in eos_ids else None
    return {
        "output_tokens": len(ids), "eos_token_id": eos, "token_limit_reached": at_limit,
        "stop_reason": "eos" if eos is not None else "token_limit" if at_limit else "other",
        "possible_truncation": eos is None and at_limit,
    }
