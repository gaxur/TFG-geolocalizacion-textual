"""Contrato nativo del menú del Extractor de evidencias OSM–VLM."""

from hashlib import sha256
import json
import re

from jsonschema import Draft202012Validator

from .f53_hybrid import ABSTAIN, compact


FORMAT = "f53-conditioned-selection-enum-v1"
VERSION = "f53-conditioned-es-v3-context-instructions"


def schema_sha(schema):
    serialized = json.dumps(schema, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode()).hexdigest()


def selection_input(prepared):
    packet = prepared["selection"]
    schema = packet["schema"]
    sample = compact({key: max(schema["properties"][key]["enum"], key=len) for key in schema["required"]})
    return {
        "native_format": FORMAT, "prompt_version": prepared["version"], "prompt": packet["prompt"],
        "prompt_sha256": sha256(packet["prompt"].encode()).hexdigest(), "native_schema": schema,
        "native_schema_sha256": schema_sha(schema), "selection_sha256": packet["sha256"],
        "generation": {**prepared["rows"]["generation"], "max_new_tokens": 2 * len(sample) + 1},
        "text_sha256": prepared["rows"]["text_sha256"],
    }


def validate_selection_input(inp):
    schema = inp["native_schema"]
    properties = schema["properties"]
    if (inp["native_format"] != FORMAT or inp["prompt_version"] != VERSION
            or schema.keys() != {"type", "required", "properties", "additionalProperties"}
            or schema["type"] != "object" or schema["additionalProperties"] is not False
            or not properties or set(schema["required"]) != properties.keys()
            or len(schema["required"]) != len(properties)):
        raise ValueError("Esquema de selección F5.3 divergente")
    for key, option in properties.items():
        choices = option["enum"]
        if (re.fullmatch(r"[a-z][0-9]+", key) is None or option.keys() != {"type", "enum"}
                or option["type"] != "string" or not choices or choices[0] != ABSTAIN or len(choices) < 2
                or len(set(choices)) != len(choices)
                or any(re.fullmatch(r"[0-9]+", value) is None for value in choices[1:])):
            raise ValueError("Opciones de selección F5.3 divergentes")
    prompt = inp["prompt"]
    ordered = {"type": "object", "required": schema["required"],
               "properties": {key: {"type": "string", "enum": properties[key]["enum"]} for key in schema["required"]},
               "additionalProperties": False}
    serialized = compact({"version": VERSION, "prompt": prompt, "schema": ordered})
    if (sha256(serialized.encode()).hexdigest() != inp["selection_sha256"]
            or sha256(prompt.encode()).hexdigest() != inp["prompt_sha256"]
            or schema_sha(schema) != inp["native_schema_sha256"]):
        raise ValueError("Sello de selección F5.3 divergente")


def validate_selection_output(raw, schema):
    def unique_keys(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("Grupo de selección duplicado")
        return values

    selected = json.loads(raw, object_pairs_hook=unique_keys)
    Draft202012Validator(schema).validate(selected)
    return selected
