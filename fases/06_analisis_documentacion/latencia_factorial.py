"""Informe pareado del tiempo de servicio. Lee un cierre factorial verificado, sin GT."""
import argparse
from collections import Counter
from itertools import combinations
import json
from math import ceil, isfinite
import os
from pathlib import Path
from statistics import mean, median
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.tfg_phase0 import factorial_execution as fx


# El orden cartesiano de los bloques alterna VLM primero. La numeración Vxx alterna OSM.
LABELS = {f"D{d}-O{o}-V{v}": f"V{1+4*d+o+2*v:02d}"
              for d in (0, 1) for v in (0, 1) for o in (0, 1)}


def seconds(value):
    if value is not None and (type(value) not in (int, float) or not isfinite(value) or value < 0):
        raise ValueError("Duración inválida")
    return value


def stats(values):
    sample = sorted(x for x in values if x is not None)
    n = len(sample)
    return dict(n=n, mean=mean(sample) if n else None, median=median(sample) if n else None,
                p95=sample[ceil(.95*n)-1] if n else None)


def read_sealed(path):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("Ruta indirecta en el cierre")
    doc = fx.read(path)
    fx.verify(doc)
    return doc


def load_block(directory, *, accounting=None):
    manifest = read_sealed(directory / "manifest.json")
    completion = read_sealed(directory / "completion.json")
    report = read_sealed(directory / "operations.json")
    contract = manifest["contract"]
    if (contract not in (fx.DEVELOPMENT_BLOCK, "factorial-inference/v1") or manifest["protocol"] != fx.PROTOCOL
            or report["contract"] != "factorial-operation-report/v1" or report["campaign_contract"] != contract
            or report["completion_sha256"] != completion["sha256"]
            or not report["manifest_sha256"] == completion["manifest_sha256"] == manifest["sha256"]):
        raise ValueError("Cierre incompatible")
    jobs = manifest["jobs"]
    blocks = fx._factorial_blocks(jobs, locations=1 if contract == fx.DEVELOPMENT_BLOCK else fx.FACTORIAL_LOCATION_COUNT)
    records = list(zip(jobs, report["rows"], completion["terminal_sha256"], strict=True))
    rows = [None] * len(records)
    # Leer una ubicación cada vez, también si las filas del manifiesto se intercalan.
    arms = {}
    seen = set()
    for i in (index for block in blocks for index in block):
        job, row, seal = records[i]
        start_path, terminal_path = fx._paths(directory, i)
        start = read_sealed(start_path)
        fx._verify_start(start, fx._run_identity(manifest, i))
        terminal = read_sealed(terminal_path)
        if (terminal["sha256"] != seal or terminal["start_sha256"] != start["sha256"]
                or terminal["status"] not in fx.TERMINAL_STATES
                or fx.digest(row) != fx.digest(fx._operational_row(job, terminal))):
            raise ValueError("Terminal o fila operativa divergente")
        runtime = (terminal["result"] or {}).get("runtime") or terminal.get("diagnostic") or {}
        total = seconds(row["elapsed_seconds"])
        wait = seconds(runtime.get("execution_window_wait_seconds"))
        if "elapsed_seconds" in runtime and seconds(runtime["elapsed_seconds"]) != total:
            raise ValueError("Tiempo divergente del terminal")
        if wait is not None and total is not None and wait > total:
            raise ValueError("Espera mayor que la duración registrada")
        prefix = runtime.get("prefix_reuse")
        if prefix is not None and (manifest["runtime"].get("prefix_reuse") != fx.PREFIX_REUSE
                                   or prefix["contract"] != fx.PREFIX_REUSE
                                   or prefix["campaign_sha256"] != manifest["sha256"]):
            raise ValueError("Reutilización de otro manifiesto")
        if (row["final_top10_available"] != (row["status"] in fx.VALID_STATES)
                or row["final_top10_available"] and runtime.get("outcome", "succeeded") != row["status"]):
            raise ValueError("Estado y resultado incoherentes")
        complete = row["final_top10_available"] and row["status"] != fx.PARTIAL_OUTCOME
        rows[i] = dict(variant=row["variant"], outcome=row["outcome_class"], total=total,
                       top10=total if row["final_top10_available"] else None,
                       complete=total if complete else None, wait=wait, reused=prefix is not None,
                       recovered=bool(row["recovery_used"]),
                       fallback=any(s["status"] == "fallback" for s in row["stages"]),
                       stages={s["name"]: seconds(s["elapsed_seconds"]) for s in row["stages"]})
        if accounting is not None:
            arms[LABELS[row["variant"]]] = terminal["result"] if complete else None
            if len(arms) == len(LABELS):
                if any(result is None for result in arms.values()):
                    accounting["incomplete_blocks"] += 1
                elif any("workers" not in (result.get("runtime") or {}) for result in arms.values()):
                    accounting["untraced_blocks"] += 1
                else:
                    trace = trace_block(arms, seen=seen)
                    for key in ("owned", "projected", "question_attempts", "answers", "refinement_fallbacks"):
                        accounting[key].update(trace[key])
                    accounting["released_visual_vetoes"] += trace["released_visual_vetoes"]
                    accounting["untimed_owned"] += trace["untimed_owned"]
                    accounting["traced_blocks"] += 1
                arms.clear()
    return report, blocks, rows


def summary(group):
    stages = sorted({key for row in group for key in row["stages"]})
    return dict(rows=len(group), outcomes=dict(Counter(r["outcome"] for r in group)),
                missing_elapsed=sum(r["total"] is None for r in group),
                refinement_fallback=sum(r["fallback"] for r in group),
                recovery=sum(r["recovered"] for r in group),
                terminal_s=stats(r["total"] for r in group), top10_s=stats(r["top10"] for r in group),
                complete_s=stats(r["complete"] for r in group), window_wait_s=stats(r["wait"] for r in group),
                stage_s={k: stats(r["stages"].get(k) for r in group) for k in stages})


def analyze(directory):
    accounting = dict(traced_blocks=0, incomplete_blocks=0, untraced_blocks=0, released_visual_vetoes=0, untimed_owned=0,
                      owned=Counter(), projected=Counter(), question_attempts=Counter(), answers=Counter(),
                      refinement_fallbacks=Counter())
    report, blocks, rows = load_block(directory, accounting=accounting)
    # Los totales de trabajo solo representan bloques completos con procedencia comprobada.
    accounting["all_blocks_traced"] = accounting["traced_blocks"] == len(blocks)
    labels = LABELS
    by_variant = {}
    for key, code in labels.items():
        group = [r for r in rows if r["variant"] == key]
        by_variant[code] = dict(variant=key, all=summary(group),
                                no_shared_prefix=summary([r for r in group if not r["reused"]]),
                                shared_prefix=summary([r for r in group if r["reused"]]))
    pairs = {}
    for a, b in combinations(labels.values(), 2):
        deltas = []
        fresh = []
        for block in blocks:
            arm = {labels[rows[i]["variant"]]: rows[i] for i in block}
            left, right = arm[a], arm[b]
            if left["complete"] is not None and right["complete"] is not None:
                delta = right["complete"] - left["complete"]
                deltas.append(delta)
                if not left["reused"] and not right["reused"]:
                    fresh.append(delta)
        pairs[b+"-"+a] = dict(observed_s=stats(deltas), no_shared_prefix_s=stats(fresh))

    def effects(exclude_shared):
        eligible = [block for block in blocks if all(rows[i]["complete"] is not None
                    and not (exclude_shared and rows[i]["reused"]) for i in block)]
        return fx._paired_effects(eligible, [r["complete"] for r in rows])

    return fx.sealed(dict(contract="factorial-latency/v1", campaign_contract=report["campaign_contract"],
                          operations_sha256=report["sha256"], completion_sha256=report["completion_sha256"],
                          locations=len(blocks), variants=by_variant, paired_complete=pairs,
                          complete_block_accounting=accounting,
                          effects_complete_s=effects(False), effects_complete_no_shared_prefix_s=effects(True)))


def contrast_e0(first, second):
    """Contraste retrospectivo. No genera entradas, terminales ni permisos para otras sesiones."""
    from backend.atlas_api.factorial_adapter import PREFIX_POLICY_FIELDS
    from src.tfg_phase0 import dialogue_text_blocks as blocks

    def inspect(state):
        text = state["text_state"]
        event = text["events"][0]
        proposal = event["proposal"]
        original = state["description"]
        query = state["queries"][0]
        entry = state["rankings"][0]
        ranking = entry["ranking"]
        native = ranking["native_ranking"]
        start = dict(text, events=[])
        if (text["query_id"] != state["id"] or query["query_id"] != state["id"]
                or text["original"] != {"literal":original, "sha256":blocks.text_digest(original)}
                or proposal["context_sha256"] != blocks.digest(start)
                or event["review"]["proposal_sha256"] != blocks.digest(proposal)
                or state["text_proposals"][0] != dict(proposal=proposal, review=event["review"])
                or query["state_sha256"] != blocks.digest(dict(start, events=[event]))
                or query["round"] != 0 or entry["round"] != 0 or entry["query"] != query
                or query["text_sha256"] != blocks.text_digest(query["text"])):
            raise ValueError("El texto de E0 no se corresponde con el historial")
        rows = native["ranking"]
        ids = [row["candidate_id"] for row in rows]
        if (native["ground_truth_used"] is not False or len(ids) < 50 or len(set(ids)) != len(ids)
                or entry["catalog_identity"] != native["catalog_identity"]
                or native["query"] not in (query, {"text":query["text"]})
                or native.get("text_sha256", query["text_sha256"]) != query["text_sha256"]
                or entry["reserve"] != ranking["results"][:50] or native["reserve_top50"] != ids[:50]
                or [row["candidate_id"] for row in ranking["results"]] != ids
                or any(a["score"] != b["cosine_similarity"] or a["rank"] != b["rank"]
                       for a,b in zip(ranking["results"], rows, strict=True))):
            raise ValueError("La recuperación inicial difiere de su salida nativa")
        inputs = {}
        for stage, worker in zip(("text", "retrieval"), state["workers"][:2], strict=True):
            op, result = worker["operation"], worker["terminal"]
            if (op["session_id"] != state["id"] or op["stage"] != stage or op["round"] != 0
                    or any(result[k] != v for k,v in op.items()) or result["released"] is not True
                    or result["status"] != worker["status"] or result["status"] != "SUCCEEDED"
                    or stage == "retrieval" and result["result"] != ranking):
                raise ValueError("Terminal inicial sin procedencia")
            inputs[stage] = op["input_sha256"]
        # La normalización sirve para comparar contenido, una vez comprobados
        # los campos que dependen del identificador. El expediente no se edita.
        without = lambda doc, *keys: {k:v for k,v in doc.items() if k not in keys}
        return dict(
            request=inputs,
            text=fx.digest(state["workers"][0]["terminal"]["result"]),
            history=fx.digest([without(start, "query_id"), event["arm"], without(proposal, "context_sha256"),
                               without(event["review"], "proposal_sha256")]),
            query=fx.digest(without(query, "query_id", "state_sha256")),
            catalog=fx.digest([native["catalog_identity"], native["profile_sha256"]]),
            ranking=fx.digest(rows), reserve=fx.digest(entry["reserve"]),
            tokens=query.get("effective_token_ids_sha256"),
        )

    if first["id"] == second["id"] or first["description"] != second["description"]:
        raise ValueError("Se necesitan dos sesiones distintas con la misma descripción")
    a, b = inspect(first), inspect(second)
    return fx.sealed(dict(
        contract="factorial-e0-comparison/v1",
        equal={k:a[k] == b[k] for k in ("text","history","query","catalog","ranking","reserve")},
        equal_requests={k:v == b["request"][k] for k,v in a["request"].items()},
        equal_native_tokens=bool(a["tokens"] and a["tokens"] == b["tokens"]),
        different_policies=[k for k in PREFIX_POLICY_FIELDS if first.get(k) != second.get(k)],
        dispatch_allowed=False, authorizes_reuse=False,
    ))



def trace_block(arms, *, seen=None):
    """Cotejar ocho terminales completos en memoria. Nunca habilita una ejecución."""
    if set(arms) != set(LABELS.values()):
        raise ValueError("Se requieren los ocho brazos del mismo bloque")
    sessions = {}
    workers = {}
    counts = {kind: Counter() for kind in ("owned", "projected")}
    answers = Counter()
    projections = []
    fallbacks = Counter()
    vetoes = set()
    untimed = 0
    attempts = Counter()
    attempted = set()
    campaign = None
    catalog = {row["candidate_id"] for row in arms["V01"]["ct2l_e0"]}
    for code in sorted(arms):
        result = arms[code]
        rt = result["runtime"]
        sid = rt["session_id"]
        if sid in sessions or not sid:
            raise ValueError("Sesión repetida o vacía")
        sessions[sid] = (code, rt["session_sha256"])
        n = int(code[1:])-1
        dialogue, osm, vlm = bool(n&4), bool(n&1), bool(n&2)
        modules = dict(qwen=True, ct2l=True, dialogue=dialogue, osm=osm, vlm=vlm)
        fx._check_result(dict(modules=modules), result, catalog)
        if rt["outcome"] == fx.PARTIAL_OUTCOME:
            raise ValueError("El contraste exige todas las rondas")
        prefix = rt.get("prefix_reuse")
        inherited = []
        if prefix is not None:
            base = arms["V05" if dialogue else "V01"]
            origin = base["runtime"]
            campaign = campaign or prefix["campaign_sha256"]
            source = origin["session_id"]
            expected = {source:origin["session_sha256"]}
            inherited = list(origin["workers"])
            if len(prefix["origins"]) == 2 and osm and vlm:
                refined = arms["V06" if dialogue else "V02"]["runtime"]
                expected[refined["session_id"]] = refined["session_sha256"]
                last = refined["workers"][-1]
                if last["stage"] != "osm" or last["status"] != "SUCCEEDED":
                    raise ValueError("Etapa OSM sin terminal válido")
                inherited.append(last)
            elapsed = seconds(prefix["projection_seconds"])
            if (not (osm or vlm) or elapsed is None or prefix["contract"] != fx.PREFIX_REUSE
                    or not campaign or prefix["campaign_sha256"] != campaign or prefix["origins"] != expected
                    or prefix["base_session_id"] != source or not inherited or len(inherited) > len(rt["workers"])
                    or prefix["terminals"] != [{k:w[k] for k in ("operation_id","terminal_sha256")} for w in inherited]
                    or any(result[k] != base[k] for k in ("ct2l_e0","ct2l_terminal","reserve_order"))
                    or rt.get("observer_receipt_sha256") != origin.get("observer_receipt_sha256")):
                raise ValueError("El prefijo o su ranking difiere del origen")
            projections.append(elapsed)
        fallbacks.update(s["name"] for s in result["stages"] if s["status"] == "fallback")
        operations = []
        last_round = 3 if dialogue else 0
        # Un reintento visual puede haber conservado un veto liberado antes del éxito final.
        for work in rt["workers"]:
            if vlm and work["stage"] == "vlm" and work["status"] in {"STOPPED_MEMORY", "PREFLIGHT_FAILED"}:
                last = rt["workers"][-1]
                key = work["operation_id"]
                if (not key or key in vetoes or not work["terminal_sha256"] or work["released"] is not True
                        or last["stage"] != "vlm" or work["round"] != last_round
                        or work["input_sha256"] != last["input_sha256"]
                        or len(operations) != 2 + 4*last_round + int(osm)):
                    raise ValueError("Veto visual incompatible con el reintento")
                vetoes.add(key)
            else:
                operations.append(work)
        expected = [(n, stage) for n in range(last_round)
                    for stage in ("text", "retrieval", "panel", "question")]
        expected.extend((last_round, stage) for stage in ("text", "retrieval", "osm", "vlm")
                        if stage in ("text", "retrieval") or modules[stage])
        if [(w["round"], w["stage"]) for w in operations] != expected:
            raise ValueError("Recorrido incompleto o con etapas adicionales")
        for pos, work in enumerate(operations):
            key, stage = work["operation_id"], work["stage"]
            if (work["released"] is not True or not work["terminal_sha256"] or not key
                    or work["status"] != "SUCCEEDED"):
                raise ValueError("Operación sin liberación comprobable")
            if pos < len(inherited):
                if (workers.get(key) != inherited[pos] or stage == "vlm"
                        or work != {**inherited[pos], "elapsed_seconds":0.0}
                        or seconds(work["elapsed_seconds"]) != 0):
                    raise ValueError("Terminal proyectado sin procedencia")
                counts["projected"][stage] += 1
            else:
                if key in workers:
                    raise ValueError("Una operación aparece como nueva dos veces")
                untimed += seconds(work["elapsed_seconds"]) is None
                workers[key] = work
                counts["owned"][stage] += 1
        questions = rt.get("question_attempts", [])
        if (bool(questions) != dialogue or len({q["operation_id"] for q in questions}) != len(questions)
                or [q["operation_id"] for q in questions if q["code"] == "SUCCEEDED"]
                   != [w["operation_id"] for w in operations if w["stage"] == "question"]):
            raise ValueError("No constan los intentos del generador en orden")
        for turn in (1, 2, 3) if dialogue else ():
            steps = [q for q in questions if q["round"] == turn]
            if (not steps or [q["attempt"] for q in steps] != list(range(1, len(steps)+1))
                    or steps[-1]["code"] != "SUCCEEDED"):
                raise ValueError("Secuencia de intentos incompleta")
        if prefix is not None:
            if (questions != [dict(q,reused=True,elapsed_seconds=0.0) for q in origin.get("question_attempts", [])]
                    or rt.get("question_recoveries") != origin.get("question_recoveries")):
                raise ValueError("Difieren los intentos previos del generador")
        for q in questions:
            key = q["operation_id"]
            if (q["round"] not in (1,2,3) or q["reused"] is not (prefix is not None)
                    or (key in attempted) != q["reused"]):
                raise ValueError("Intento de pregunta duplicado o sin origen")
            attempted.add(key)
            attempts["projected" if q["reused"] else "owned"] += 1
        replies = rt.get("observer_answers", [])
        if [r["round"] for r in replies] != ([1,2,3] if dialogue else []):
            raise ValueError("Faltan rondas de observador o sobran respuestas")
        for idx, reply in enumerate(replies):
            if prefix is not None:
                original = origin["observer_answers"][idx]
                if (reply != dict(original,cached=True,new_codex_inference=False,exchange_seconds=0.0)
                        or reply["cached"] is not True or reply["new_codex_inference"] is not False
                        or seconds(reply["exchange_seconds"]) != 0):
                    raise ValueError("Intercambio proyectado divergente")
                answers["projected"] += 1
            elif reply["cached"] is True and reply["new_codex_inference"] is False:
                answers["cached"] += 1
            elif reply["cached"] is False and type(reply["new_codex_inference"]) is bool:
                answers["declared_new" if reply["new_codex_inference"] else "no_model"] += 1
            else:
                raise ValueError("Uso del observador contradictorio")
    if vetoes.intersection(workers.keys() | attempted):
        raise ValueError("Veto visual ya contabilizado como otra operación")
    if seen is not None:
        identities = workers.keys() | attempted | vetoes | sessions.keys()
        if seen.intersection(identities):
            raise ValueError("Identidad de sesión u operación repetida entre ubicaciones")
        seen.update(identities)
    return fx.sealed(dict(contract="factorial-block-accounting/v1", sessions=len(sessions),
                          refinement_fallbacks=dict(fallbacks), released_visual_vetoes=len(vetoes), untimed_owned=untimed,
                          input_sha256=fx.digest(arms),
                          **{k:dict(v) for k,v in counts.items()}, answers=dict(answers), question_attempts=dict(attempts),
                          projection_s=stats(projections), dispatch_allowed=False))


def progress(directory):
    """Instantánea del prefijo persistido. La ETA utiliza solo bloques completos de esta ejecución."""
    manifest = read_sealed(directory / "manifest.json")
    development = manifest["contract"] == fx.DEVELOPMENT_BLOCK
    if manifest["protocol"] != fx.PROTOCOL or not development and manifest["contract"] != "factorial-inference/v1":
        raise ValueError("Protocolo de ejecución incompatible")
    jobs = manifest["jobs"]
    blocks = fx._factorial_blocks(jobs, locations=1 if development else fx.FACTORIAL_LOCATION_COUNT)
    seals, durations, by_variant = [], [], {label: Counter() for label in LABELS.values()}
    pending = False
    for i, job in enumerate(jobs):
        start, terminal = fx._paths(directory, i)
        variant = LABELS[job["variant"]]
        if not os.path.lexists(start):
            if os.path.lexists(terminal):
                raise ValueError("Terminal huérfano")
            by_variant[variant]["planned"] += 1
            continue
        if len(seals) != i:
            raise ValueError("Hay un hueco en el prefijo persistido")
        attempt = read_sealed(start)
        fx._verify_start(attempt, fx._run_identity(manifest, i))
        if not os.path.lexists(terminal):
            by_variant[variant]["open"] += 1
            pending = True
            continue
        row = read_sealed(terminal)
        if row["start_sha256"] != attempt["sha256"] or row["status"] not in fx.TERMINAL_STATES:
            raise ValueError("Cierre inesperado")
        seals.append(row["sha256"])
        durations.append(seconds(row["elapsed_seconds"]))
        by_variant[variant][row["status"]] += 1
    complete = directory / "completion.json"
    closed = os.path.lexists(complete)
    if closed:
        doc = read_sealed(complete)
        if (len(seals) != len(jobs) or doc["manifest_sha256"] != manifest["sha256"]
                or seals != doc["terminal_sha256"]):
            raise ValueError("Cierre divergente de la instantánea, repetir la lectura")
    samples = [b for b in blocks if all(i < len(seals) and durations[i] is not None for i in b)]
    remaining = Counter(job["variant"] for job in jobs[len(seals):])
    eta = None
    if not remaining:
        eta = 0
    elif samples:
        eta = sum(n*mean(durations[i] for b in samples for i in b if jobs[i]["variant"] == v)
                  for v, n in remaining.items())
    if read_sealed(directory / "manifest.json") != manifest:
        raise ValueError("El manifiesto ha cambiado")
    return dict(manifest_sha256=manifest["sha256"], planned=len(jobs), finished=len(seals),
                open=int(pending), closed=closed, by_variant=by_variant,
                timed_blocks=len(samples), remaining_service_seconds=eta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Copia del cierre, con operaciones y terminales")
    parser.add_argument("--progress", action="store_true", help="Solo contar intentos y estimar servicio restante")
    parser.add_argument("output", type=Path, nargs="?", help="JSON nuevo fuera del cierre")
    args = parser.parse_args()
    os.umask(0o077)
    if args.progress:
        if args.output:
            parser.error("El seguimiento solo escribe en pantalla")
        print(json.dumps(progress(args.directory), indent=2, allow_nan=False))
        sys.exit(0)
    if not args.output:
        parser.error("Indicar el destino del informe o --progress")
    if args.output.resolve().is_relative_to(args.directory.resolve()):
        parser.error("Guardar el análisis fuera del cierre")
    result = analyze(args.directory)
    with args.output.open("x", encoding="utf-8") as dest:
        json.dump(result, dest, ensure_ascii=False, allow_nan=False, indent=2)
        dest.write("\n")
