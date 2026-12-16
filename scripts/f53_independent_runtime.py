"""Verificación del entorno instalado y procedencia efectiva del worker F5.3."""

from hashlib import file_digest
import os
from pathlib import Path
import sys
import sysconfig

from scripts.prepare_dq_pilot52_visual import read, require


ROWS_SEAL = "atlas-f53-self-contained-decoder-seal/v1"


def publish_worker(path, payload):
    """Publica sin enlaces duros ni sustituciones en el montaje privado de PGX."""
    import ctypes
    from tempfile import NamedTemporaryFile

    rename = ctypes.CDLL(None, use_errno=True).renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            try:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
                # RENAME_NOREPLACE impide que dos publicaciones compartan nombre.
                if rename(directory, os.fsencode(Path(stream.name).name), directory, os.fsencode(path.name), 1):
                    err = ctypes.get_errno()
                    raise OSError(err, os.strerror(err), path)
            except BaseException:
                Path(stream.name).unlink(missing_ok=True)
                raise
        os.fsync(directory)
    finally:
        os.close(directory)


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def selector_proof(runtime, inp):
    from src.tfg_phase0.f53_selector_contract import FORMAT, validate_selection_input

    reference = runtime["selector_proof"]
    path = Path(reference["path"])
    require(path.is_absolute() and path.resolve(strict=True) == path
            and sha256(path) == reference["sha256"], "Recibo del selector divergente")
    proof = read(path)
    require(proof["contract"] == "atlas-f53-handoff-selector-decoder/v1"
            and proof["input"]["native_format"] == FORMAT
            and proof["python"] == runtime["python"]
            and proof["base_decoder_seal_sha256"] == runtime["decoder_seal_sha256"]
            and proof["qualification"]["cpu_kv_prefill_and_write"] is True
            and proof["qualification"]["cuda_initialized"] is False
            and all(proof["qualification"][name] == 0 for name in ("model_loads", "generation_calls", "downloads"))
            and set(proof["qualification"]["rejected"]) == {"empty", "partial", "out_of_catalog", "extra_key",
                                                             "premature_eos", "duplicate_key_after_decode"},
            "Calificación del selector F5.3 incompleta")
    if inp is not None:
        validate_selection_input(inp)
        require(proof["input"] == {key: inp[key] for key in proof["input"]}
                and "max_new_tokens" in proof["input"]["generation"]
                and inp["generation"]["max_new_tokens"] == runtime["max_new_tokens"]
                and proof["handoff_sha256"] == inp["handoff_sha256"],
                "Calificación independiente de otro handoff o menú")
    return path, proof


def installed_assets(runtime, inp=None):
    # El montaje textual también verifica este sello y no contiene el selector.
    is_selector = False
    if inp is not None and "selector_proof" in runtime:
        from src.tfg_phase0.f53_selector_contract import FORMAT

        is_selector = inp.get("native_format") == FORMAT

    python = Path(runtime["python"])
    prefix = python.parent.parent
    seal_path = Path(runtime["decoder_seal"])
    lock = Path(runtime["artifact_lock"])
    seal = read(seal_path)
    config = prefix / "pyvenv.cfg"
    require(python.is_absolute() and python.parent.name == "bin" and prefix == prefix.resolve()
            and "include-system-site-packages = false" in config.read_text().splitlines()
            and sha256(seal_path) == runtime["decoder_seal_sha256"]
            and sha256(lock) == seal["artifact_lock_sha256"]
            and seal["contract"] in {"atlas-f53-independent-decoder-seal/v1", "atlas-f53-independent-decoder-seal/v2",
                                     "atlas-f53-independent-decoder-seal/v3", "atlas-f53-independent-decoder-seal/v4",
                                     ROWS_SEAL},
            "Sello del entorno independiente incompatible")
    paths = [python, config, seal_path, lock, Path(__file__)]
    if seal["contract"] != "atlas-f53-independent-decoder-seal/v1":
        base_path, proof_path = (Path(seal[name]["path"]) for name in ("runtime_reference", "decoder_probe"))
        require(sha256(base_path) == seal["runtime_reference"]["sha256"]
                and sha256(proof_path) == seal["decoder_probe"]["sha256"], "Prueba de gramática o referencia divergente")
        base, proof = read(base_path), read(proof_path)
        require(base["contract"] == "atlas-f53-independent-decoder-seal/v1"
                and base["artifact_lock_sha256"] == seal["artifact_lock_sha256"]
                and base["eos_accepted"] is True and base["grammar_prefixes"] == 161
                and base["allowed_lists_sha256"] == base["archived_allowed_lists_sha256"]
                and proof["cuda_initialized"] is False and proof["model_loads"] == 0
                and proof["valid"]["observed_eos_allowed"] is True and proof["valid"]["parser_can_end"] is True
                and all(proof["rejected"][name] for name in ("missing_n", "missing_a", "empty_n", "empty_a", "incomplete"))
                and (proof["prompt_sha256"], proof["native_schema_sha256"], proof["max_new_tokens"]) == (
                    seal["prompt_sha256"], seal["native_schema_sha256"], seal["generation"]["max_new_tokens"]),
                "Prueba del contrato F5.3 insuficiente")
        if seal["contract"] == ROWS_SEAL:
            from src.tfg_phase0.f53_budgeted_contract import ROWS_FORMAT

            checks = ("missing_negation", "missing_uncertainty", "missing_participant", "legacy_v7",
                      "legacy_v6", "legacy_v5", "empty", "incomplete", "premature_eos", "invented_predicate")
            controls = Path(seal["controls"]["path"])
            require(proof["contract"] == "atlas-f53-self-contained-decoder-probe/v1"
                    and seal["native_format"] == ROWS_FORMAT
                    and sha256(controls) == seal["controls"]["sha256"] == proof["controls_sha256"]
                    and Path(proof["environment"]) == python and proof["generation_calls"] == 0
                    and proof["cache"]["max_cache_len"] <= 2139
                    and proof["cache"]["input_tokens"] + proof["max_new_tokens"] == proof["cache"]["max_cache_len"]
                    and proof["valid"]["all_tokens_allowed"] is True
                    and proof["valid"]["tokens"] + 1 <= proof["max_new_tokens"]
                    and all(proof["rejected"][key] is True for key in checks)
                    and proof["overflow"]["forced"] is True and proof["overflow"]["eos_allowed"] is True,
                    "Prueba de filas autocontenidas o presupuesto insuficiente")
            paths.append(controls)
        elif seal["contract"].endswith(("/v3", "/v4")):
            from src.tfg_phase0 import f53_budgeted_contract as bounded

            grounded = seal["contract"].endswith("/v4")
            native_format = bounded.GROUNDED_FORMAT if grounded else bounded.FORMAT
            controls = Path(seal["controls"]["path"])
            require(proof["contract"] == f"atlas-f53-budgeted-decoder-probe/v{2 if grounded else 1}"
                    and seal["native_format"] == native_format
                    and (inp is None or inp.get("native_format") == native_format or is_selector)
                    and sha256(controls) == seal["controls"]["sha256"] == proof["controls_sha256"]
                    and Path(proof["environment"]) == python and proof["generation_calls"] == 0
                    and proof["cache"]["max_cache_len"] <= 2139
                    and proof["cache"]["input_tokens"] + proof["max_new_tokens"] == proof["cache"]["max_cache_len"]
                    and proof["valid"]["all_tokens_allowed"] is True
                    and proof["valid"]["tokens"] + 1 <= proof["max_new_tokens"]
                    and all(proof["rejected"][key] for key in ("premature_eos", "forbidden_tokens", "archived_768"))
                    and all(proof["dense_cases"][name]["overflow_forced"]
                            and proof["dense_cases"][name]["json_closed"]
                            for name in ("e", "r")),
                    "Prueba de presupuesto F5.3 insuficiente")
            cases = read(controls)
            archived = Path(cases["archived_completion"])
            require(sha256(archived) == proof["archive"]["archive_sha256"]
                    and set(proof["historical_cpu"]) == {"404", "423"}
                    and proof["semantic_checks"] == cases["semantic_checks"]
                    and cases["semantic_checks"]["valid"]["e3"]["validation"]["semantically_valid"] is True,
                    "Archivo histórico o admisión de control divergente")
            paths.extend((controls, archived))
            if grounded:
                v6 = Path(cases["archived_v6"])
                required_checks = ("archived_115_reordered", "attribute_entity_117", "unknown_relation_subject",
                                   "between_unknown_second_object", "unknown_negation_target",
                                   "unknown_ambiguity_target", "affirmative_negation_anchor",
                                   "swapped_negation_anchors", "wrong_uncertainty_anchor")
                refs = proof["reference_controls"]
                require(sha256(v6) == proof["archive_v6"]["archive_sha256"]
                        and proof["archive_v6"]["v6_code"] == "unknown_reference"
                        and proof["declared_single_entity_prefix"] == {
                            "colon_allowed": True, "digit_extensions_blocked": True}
                        and all(proof["rejected"][key] for key in required_checks)
                        and set(refs) == set(cases["reference_controls"])
                        and all(refs[key]["observed_eos_allowed"] is not check["blocked"]
                                for key, check in cases["reference_controls"].items())
                        and all(not row["validation"]["semantically_valid"]
                                for row in cases["semantic_checks"]["rejected"].values()),
                        "Prueba de referencias declaradas y de polaridad F5.3 insuficiente")
                paths.append(v6)
            for attempt in proof["historical_cpu"].values():
                archived_cpu = Path(attempt["path"])
                require(sha256(archived_cpu) == attempt["sha256"], "Salida F5.3 CPU histórica divergente")
                paths.append(archived_cpu)
        else:
            require(proof["contract"] == "atlas-f53-cuda-decoder-probe/v1",
                    "Prueba de gramática F5.3 v2 divergente")
        paths.extend((base_path, proof_path))
    else:
        base = seal
        require(seal["eos_accepted"] and seal["grammar_prefixes"] == 161
                and seal["allowed_lists_sha256"] == seal["archived_allowed_lists_sha256"],
                "Prueba del contrato F5.3 v1 insuficiente")
    if is_selector:
        paths.append(selector_proof(runtime, inp)[0])
    elif inp is not None:
        from src.tfg_phase0.f53_budgeted_contract import FORMAT, GROUNDED_FORMAT, ROWS_FORMAT

        sealed_format = {"/v3": FORMAT, "/v4": GROUNDED_FORMAT}.get(
            seal["contract"][-3:], ROWS_FORMAT if seal["contract"] == ROWS_SEAL else "f53-compact-literal-v1")
        require(seal["prompt_sha256"] == inp["prompt_sha256"]
                and seal["native_schema_sha256"] == inp["native_schema_sha256"]
                and seal["generation"]["max_new_tokens"] == inp["generation"]["max_new_tokens"]
                and inp.get("native_format") == sealed_format,
                "Sello independiente F5.3 incompatible con el expediente")
    site = prefix / "lib/python3.12/site-packages"
    require(site == site.resolve() and site.is_dir(), "site-packages independiente divergente")
    for wheel in base["wheels"].values():
        for name, checksum in wheel["installed_files"].items():
            path = site / name
            require(path == path.resolve() and path.is_relative_to(site) and sha256(path) == checksum,
                    f"Archivo del decodificador instalado divergente: {name}")
    return {str(path): sha256(path) for path in paths}


def worker_origins(runtime, *, required_packages=()):
    """Registra orígenes de Python y ELF en el proceso que realiza la inferencia."""
    python = Path(runtime["python"])
    prefix = python.parent.parent
    site = Path(sysconfig.get_path("purelib")).resolve()
    require(Path(sys.executable) == python and Path(sys.prefix) == prefix
            and site.is_relative_to(prefix), "El worker no usa el intérprete sellado")
    modules = {}
    paths = set()
    for name, module in tuple(sys.modules.items()):
        origin = getattr(module, "__file__", None)
        if origin:
            path = Path(origin).resolve()
            paths.add(path)
            if name in {"torch", "transformers", "tokenizers", "lmformatenforcer", "interegular",
                        "jsonschema", "pydantic", "pydantic_core", "safetensors"}:
                require(path.is_relative_to(site), f"Paquete fuera del entorno independiente: {name}")
                modules[name] = str(path)
    mappings = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6 and fields[-1].startswith("/"):
            mappings.add(Path(fields[-1].removesuffix(" (deleted)")).resolve())
    for path in paths | mappings | {Path(entry).resolve() for entry in sys.path if entry}:
        require("vllm-docker" not in path.parts
                and (not {"site-packages", "dist-packages"}.intersection(path.parts) or path.is_relative_to(site)),
                "Origen Python o ELF ajeno al entorno independiente")
    libraries = sorted(str(path) for path in mappings if ".so" in path.name)
    if required_packages:
        require(set(required_packages).issubset(modules)
                and any(Path(path).name == "libtorch_cuda.so" and Path(path).is_relative_to(site)
                        for path in libraries)
                and any(Path(path).name.startswith("libcuda.so") for path in libraries),
                "Recibo de procedencia incompleto")
    return {"python": str(python), "prefix": str(prefix), "decoder_seal_sha256": runtime["decoder_seal_sha256"],
            "modules": modules, "mapped_libraries": libraries}
