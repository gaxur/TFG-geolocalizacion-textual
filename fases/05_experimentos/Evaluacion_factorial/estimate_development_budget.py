"""Reproduce escenarios de duración con tiempos de la matriz de desarrollo ya cerrada.

No fabrica filas de campaña. Los grupos solo se agregan por aritmética. Los
cotejos comparan resultados observables y nunca confieren permiso de reutilización.
"""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
from uuid import UUID


STAGES = {"queued", "text", "retrieval", "panel", "question", "awaiting_question_review",
          "awaiting_answer", "osm", "vlm"}
FIELDS = ("source", "profile", "admission_policy", "visual_profile", "visual_minimum",
          "flexible_units_only", "cartographic_fidelity", "qwen_units_prompt_version",
          "question_policy", "question_review_policy", "dialogue_continuation_policy",
          "question_maximum_attempts", "question_reviewer", "question_visual_token_budget",
          "refinement_text_policy", "reserve_size")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def signature(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def identity(state):
    """Compara material observado. Se omiten rutas, identificadores y relojes propios."""
    observations = {
        "description":state["description"], "turns":state["turns"],
        "text":[(q["text"],q["effective_token_ids_sha256"]) for q in state["queries"]],
        "units":[[u["text"] for item in e["proposal"]["output"] for u in item["units"]]
                 for e in state["text_state"]["events"]],
        "rankings":[(r["ranking"],r["reserve"]) for r in state["rankings"]],
        "panels":[{k:v for k,v in p.items() if k != "media_directory"} for p in state["panels"]],
        "policy":{k:state.get(k) for k in FIELDS},
    }
    return {k:signature(value) for k,value in observations.items()}


def elapsed(events):
    result = Counter()
    check(events[0]["status"] == "queued" and events[-1]["status"] == "completed", "Sesión parcial")
    for left,right in zip(events,events[1:]):
        stage = left["status"]
        start,end = (datetime.fromisoformat(x["at"]) for x in (left,right))
        check(start.utcoffset() is not None and end.utcoffset() is not None and end>=start and stage in STAGES,
              "Reloj, etapa o estado no comparable")
        result[stage] += (end-start).total_seconds()
    return dict(result)


def extract(root):
    path = root/"continuacion-mediodia-1212/balance-serie.json"
    baseline = read(path)
    samples = {}
    allowed={f"V{i+1:02d}":{"dialogue":bool(i&4),"osm":bool(i&1),"vlm":bool(i&2)} for i in range(8)}
    for result in baseline["variants"]:
        name = result["variant"]
        sid = result["session"]
        check(name in allowed and name not in samples and str(UUID(sid)) == sid and
              result["functional_trace_completed"] and result["all_stage_releases_verified"]
              and result["reopened_in_chromium"] and result["modules"]==allowed[name], "Brazo sin acreditar en desarrollo")
        case = root/f"consulta-personal-8080-{sid}"/"personal-referentes"
        scope = read(case/"scope.json")
        check(scope["ground_truth_used"] is False and scope["campaign_authorized"] is False, "Fuera de desarrollo")
        src = case/"expanded/sessions"/f"{sid}.json"
        state = read(src)
        check(state["id"] == sid and state["status"] == "completed"
              and state["interactive_modules"] == allowed[name] and len(state["final_ranking"]["results"]) == 10
              and len(state["turns"]) == (3 if allowed[name]["dialogue"] else 0)
              and len(state["rankings"]) == len(state["queries"]) == len(state["turns"])+1
              and all(len(r["reserve"]) == 50 for r in state["rankings"]), "Matriz incompleta")
        stages = elapsed(state["events"])
        check(all((stage in stages) == flag for stage,flag in (
            ("text",True), ("retrieval",True), ("question",allowed[name]["dialogue"]),
            ("osm",allowed[name]["osm"]), ("vlm",allowed[name]["vlm"]))), "Factores mezclados")
        samples[name] = dict(file=src.relative_to(root).as_posix(),sha256=sha256(src.read_bytes()).hexdigest(),
                             scene=result['fixture'],seconds=stages,material=identity(state),
                             human_wait_observations=0,local_answer_count=len(state["turns"]))
    check(samples.keys() == allowed.keys(),"Falta una variante")
    return samples


def estimate(samples, *, seconds_per_answer=None, seconds_per_transfer=0):
    """Dos grupos de prefijos, con V01 y V05 como bases. OSM y VLM se conservan siempre."""
    check(set(samples)=={f"V{i:02d}" for i in range(1,9)}, "Matriz incompleta")
    for v in (seconds_per_answer,seconds_per_transfer):
        if v is not None:
            check(type(v) in (float,int) and isfinite(v) and v>=0, "Coste inválido")
    check(seconds_per_transfer is not None, "Coste de traspaso ausente")
    groups=[]
    for base in (1,5):
        names=[f"V{i:02d}" for i in range(base,base+4)]
        check(len({samples[n]['scene'] for n in names})==1, "Escenas distintas en el mismo grupo")
        check(len({signature(samples[n]['material']) for n in names})==1, "Resultado o política discordante")
        groups.append(names)
    result={}
    for share in (False,True):
        by_arm={}
        counts=Counter()
        for names in groups:
            for index,name in enumerate(names):
                row=samples[name]
                parts=row["seconds"].copy()
                check(all(type(v) in (int,float) and isfinite(v) and v>=0 for v in parts.values()),
                      "Tiempo por etapa inválido")
                if share and index:
                    parts={k:v for k,v in parts.items() if k in {"osm","vlm","queued"}}
                    parts["transfer"]=seconds_per_transfer
                    counts["transfers"]+=1
                else:
                    counts["prefixes"]+=1
                    counts["answers"]+=row["local_answer_count"]
                    if "awaiting_answer" in parts and seconds_per_answer is not None:
                        parts["awaiting_answer"]=row["local_answer_count"]*seconds_per_answer
                for factor in ("osm","vlm"):
                    counts[factor]+=int(factor in parts)
                by_arm[name]=sum(parts.values())
        result["two_prefixes_if_verified" if share else "separate"]={
            "seconds_by_arm":by_arm,"hours_for_50_blocks":sum(by_arm.values())*50/3600,
            "events_for_50_blocks":{k:count*50 for k,count in counts.items()}}
    return result


def sensitivity(samples):
    """Supuestos de planificación. Sin sumar otra vez las ventanas y cierres internos."""
    out = {}
    for label, answer, transfer, extra, loss in (
            ("favorable", 15, 2, 0, 0.05),
            ("central", 30, 5, 65, 0.15),
            ("conservative", 120, 15, 90, 0.30)):
        data = estimate(samples, seconds_per_answer=answer, seconds_per_transfer=transfer)
        for scenario in data.values():
            overhead = scenario["events_for_50_blocks"]["prefixes"] * extra / 3600
            raw = scenario["hours_for_50_blocks"] + overhead
            scenario.update(additional_hours=overhead, contingency_hours=raw*loss,
                            total_hours=raw*(1+loss), total_days=raw*(1+loss)/24)
        out[label] = dict(observer_seconds=answer, transfer_seconds=transfer,
                          extra_seconds_per_prefix=extra, contingency=loss, scenarios=data)
    return out


def physical_dispatches(root):
    """Presupuesto de despachos bajo la hipótesis de reproducir los recibos históricos."""
    source = root / "continuacion-mediodia-1212/balance-serie.json"
    records = read(source)["variants"]
    check(sorted(r["variant"] for r in records) == [f"V{i:02d}" for i in range(1, 9)], "Brazos incompletos")
    seen = set()
    fingerprints = {}
    components = {"text": "qwen", "retrieval": "crosstext2loc", "question": "dq_pilot",
                  "vlm": "qwen3_vl_final", "f53": "qwen"}
    totals = {"separate": Counter(), "two_prefixes_if_verified": Counter()}
    for record in records:
        observed = Counter()
        for row in record["native_receipts"]:
            path = Path(row["path"])
            check(path.parent == Path(".runtime/stagelease") and path.name.endswith(".release.json")
                  and path not in seen and row["cgroup_removed_and_bound"] is True, "Recibo ajeno o repetido")
            receipt = root.parent / "stagelease" / path.name
            check(receipt.resolve(strict=True) == receipt.absolute() and receipt.is_file(), "Recibo ausente")
            seen.add(path)
            stage = row["stage"]
            data = read(receipt)
            lease = data["lease"]
            check(stage in components and lease["component"] == components[stage] and lease["mode"] == "real"
                  and data["cgroup_state"] == "removed"
                  and path.name == lease["operation_sha256"] + ".release.json"
                  and all(isinstance(data[k], str) and len(data[k]) == 64
                          and set(data[k]) <= set("0123456789abcdef") for k in ("terminal_sha256", "postflight_sha256")),
                  "Recibo de liberación incompatible")
            fingerprints[path.name] = sha256(receipt.read_bytes()).hexdigest()
            observed[stage] += 1
            totals["separate"][stage] += 50
            if record["variant"] in {"V01", "V05"} or stage in {"vlm", "f53"}:
                totals["two_prefixes_if_verified"][stage] += 50
        check(all(observed[k] == record["stage_counts"][k]["released"]
                  for k in ("text", "retrieval", "question", "vlm")), "Recuento de cierres divergente")
    return dict(balance_sha256=sha256(source.read_bytes()).hexdigest(), distinct_release_files=len(seen),
                release_set_sha256=signature(fingerprints),
                extrapolated_dispatches=totals, individual_forward_passes=None)


def report(samples):
    return {"contract":"development-factorial-cost/v1","launch_authorized":False,"protected_runs":0,
            "official_runs":0,"is_forecast_of_scientific_performance":False,"browser_setup_included":False,
            "prefix_approval":False,"samples":samples,
            "planning_sensitivity":sensitivity(samples),
            "measured_local_answer_delays":estimate(samples),
            "without_answer_delays":estimate(samples,seconds_per_answer=0),
            "sensitivity_30s_answer_5s_transfer":estimate(samples,seconds_per_answer=30,seconds_per_transfer=5),
            "retries_outside_completed_sessions_included":False}


def interactive_budget(audited):
    """Proyección secuencial desde auditorías privadas ya verificadas del 8080.

    Contar cada envío admitido una sola vez. La salida pública es agregada y
    excluye literales, imágenes, huellas de candidatos e identificadores.
    """
    from statistics import mean, median

    def duration(x):
        check(type(x) in (float, int) and isfinite(x) and x >= 0, "Tiempo inválido")
        return x

    arms = {f"V{i:02d}": [] for i in range(1, 9)}
    seen, operations = set(), set()
    for row in audited.values():
        key = row["variante"]
        sid = UUID(row["uuid"])
        check(key in arms and sid not in seen and row["perfil"] == "exterior-interactivo-nativo-v9"
              and row["estado"] in {"completed", "stopped"}, "Sesión duplicada o ajena al perfil")
        seen.add(sid)
        elapsed = duration(row["total_s"])
        times = row["segundos_estado"]
        check(0 < elapsed and duration(row["admision_s"]) + sum(map(duration, times.values())) <= elapsed + 1,
              "Duración de etapas incoherente")
        counts = Counter()
        for op in row["recursos"]:
            token = op["operacion"]
            check(token not in operations and op["cgroup_retirado"] is True
                  and op["cuda_propia_liberada"] is True, "Operación repetida o sin liberar")
            operations.add(token)
            if op["estado"] == "SUCCEEDED":
                counts[op["componente"]] += 1
        if row["estado"] == "completed":
            dialogue = key >= "V05"
            expected = 4 if dialogue else 1
            check(row["top10"] and row["reserva50"] and len(row["turnos"]) == expected - 1
                  and row["recuperaciones_fisicas"] == counts["qwen"] == counts["crosstext2loc"] == expected
                  and row["generadas"] + row["elegidas"] == expected - 1, "Entrega incompleta")
        arms[key].append(row)

    summary = {}
    for key, rows in arms.items():
        valid = [r for r in rows if r["estado"] == "completed"]
        values = [r["total_s"] for r in valid]
        stages = sorted({s for r in valid for s in r["segundos_estado"]})
        summary[key] = dict(admitted=len(rows), delivered=len(valid),
            partial=sum(r["resultado"] == "partial" for r in valid),
            selected_questions=sum(r["elegidas"] for r in valid),
            failed_s=sum(r["total_s"] for r in rows if r["estado"] == "stopped"),
            min_s=min(values, default=None), median_s=median(values) if valid else None,
            mean_s=mean(values) if valid else None, max_s=max(values, default=None),
            mean_admission_s=mean(r["admision_s"] for r in valid) if valid else None,
            mean_stage_s={s: mean(r["segundos_estado"].get(s, 0) for r in valid) for s in stages})

    missing = [k for k, item in summary.items() if not item["delivered"]]
    forecast = None
    if not missing:
        factor = 50 / 3600
        forecast = {metric.removesuffix("_s") + "_h": factor * sum(a[metric] for a in summary.values())
                    for metric in ("min_s", "mean_s", "median_s", "max_s")}
        forecast["admission_h"] = factor * sum(a["mean_admission_s"] for a in summary.values())
        forecast["failed_attempts_extra_h"] = factor * sum(a["failed_s"] / a["delivered"] for a in summary.values())
        # Sustituir solo la espera observada por respuesta. El revisor se conserva.
        local = factor * sum(a["mean_stage_s"].get("awaiting_answer", 0) for a in summary.values())
        forecast["local_answer_h"] = local
        forecast["mean_h_if_30s_per_answer"] = forecast["mean_h"] - local + 600 * 30 / 3600
    return dict(contract="interactive-development-cost/v1", launch_authorized=False, official_runs=0,
                protected_runs=0, prefix_reuse=False, audit_sha256=signature(audited), variants=summary,
                missing_delivery=missing, sequential_50_blocks=forecast)


def protected_planning(stage_s):
    """Proyección del 17 de diciembre a partir de cierres reales de desarrollo en PGX."""
    # Tiempo de pared hasta el sello. Para V05 se cuenta desde la emisión del permiso.
    closed = {
        "V01": 154.376477,
        "V02": 157.649241,
        "V03": 307.696003,
        "V04": 338.335001,
        "V05": 1791.395077,
        "V06": 1721.276282,
        "V08": 1708.17288,
    }
    # Intercambios físicos Q1 original, Q2 y Q3. Incluyen el coste de comprobación de cuenta.
    exchanges = (11.249031336, 11.623048096, 10.847917897)
    # Solo se reemplaza el coste de las consultas recuperadas, nunca su generación histórica.
    cached = {
        "V05": (0.011549914,),
        "V06": (0.010709611, 0.00576364, 0.015398246),
        "V08": (0.012164891, 0.010948252, 0.012248235),
    }
    baselines = {name: seconds + sum(exchanges[:len(cached.get(name, ()))]) - sum(cached.get(name, ()))
                 for name, seconds in closed.items()}
    # El suplemento visual abarca desde el traspaso de texto hasta el cierre final del lote.
    visual_seconds = {
        "V03": 153.251487,
        "V04": 156.429262,
    }
    visual_mean = sum(visual_seconds.values()) / len(visual_seconds) if visual_seconds else stage_s["vlm"]
    # V08 conservó el orden de OSM sin lanzar el lote. Para presupuestar las
    # 200 ramas visuales con inferencia se añade una sola vez el lote medio.
    without_batch = ("V08",)
    check(all(name in closed and name not in visual_seconds for name in without_batch),
          "Cierre sin lote incompatible con las mediciones")
    policies = {}
    for share in (False, True):
        incremental = {}
        for mask in range(8):
            name = f"V{mask + 1:02d}"
            prefix = "V05" if mask & 4 else "V01"
            supplement = (stage_s["osm"] if mask & 1 else 0) + (
                visual_seconds.get(name, visual_mean) if mask & 2 else 0)
            if share and name != prefix:
                incremental[name] = 5 + supplement
            elif name in without_batch:
                incremental[name] = baselines[name] + visual_mean
            else:
                incremental[name] = baselines.get(name, baselines[prefix] + supplement)
        hours = sum(incremental.values()) * 50 / 3600
        # Sensibilidad al repetir el mismo retorno en las 50 V08. No es una tasa estimada.
        avoided_hours = len(without_batch) * visual_mean * 50 / 3600
        policies["both_if_verified" if share else "separate"] = dict(
            incremental_seconds_by_arm=incremental, maximum_new_answers=150 if share else 600,
            service_hours=hours, contingency_hours=hours * .15, total_hours=hours * 1.15,
            total_hours_if_observed_fallback_repeats=(hours - avoided_hours) * 1.15)
    return dict(observed_seconds=closed, observed_visual_seconds=visual_seconds,
                observed_without_batch=list(without_batch), assumed_visual_batches=200,
                physical_exchange_seconds=exchanges, cached_exchange_seconds=cached,
                extrapolated_arms=sorted(set(incremental) - closed.keys()), margin=.15,
                transfer_seconds=5, policies=policies, prefix_equivalence_confirmed=False,
                quota_wait_hours=None, launch_authorized=False)


def protected_block(checkpoint):
    """Recalcula el coste independiente desde los cierres de la orden protegida del 18."""
    def sealed(path, expected=None):
        check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 8_000_000,
              "Archivo de desarrollo inesperado")
        raw = path.read_bytes()
        if expected is not None:
            check(sha256(raw).hexdigest() == expected, "Cambió un archivo de la serie")
        doc = json.loads(raw)
        if expected is None or path.name == "closure.json":
            check(doc.pop("sha256") == signature(doc), "Sello de desarrollo divergente")
        return doc

    cp = sealed(checkpoint)
    order = ("V07", "V01", "V02", "V03", "V04", "V05", "V06", "V08")
    check(cp["pending"] is None and cp["attempts"] == 3 and cp["released"] == 23
          and tuple(r["v"] for r in cp["closed"]) == order
          and len({r["run"] for r in cp["closed"]}) == 1
          and re.fullmatch("[0-9a-f]{32}", cp["closed"][0]["run"]), "Falta una orden completa")
    baseline = planning()["protected_development"]
    fresh = baseline["physical_exchange_seconds"]
    times, cached, rows = {}, [], []
    receipts, sessions, profiles = set(), set(), set()
    releases = missing = 0
    for row in cp["closed"]:
        variant = row["v"]
        mask = int(variant[1:]) - 1
        directory = checkpoint.parent.parent / row["name"]
        check(re.fullmatch(variant.lower() + "-[0-9a-f]{32}", row["name"])
              and not directory.is_symlink(), "Ruta de sesión divergente")
        scope, permission, progress, close = (
            sealed(directory / k, row[k]) for k in ("scope.json", "permission.json", "progress.json", "closure.json")
        )
        sid = scope["session_id"]
        # La trayectoria de diálogo v3 sin refinadores identifica V05 de forma implícita.
        implicit = scope.get("contract") == "atlas-development-reviewed-trajectory/v3" and (
            "refinement_modules" not in scope["fixed_inputs"])
        check(sid == permission["session_id"] and sid not in sessions
              and scope.get("variant", "V05" if implicit else None) == variant
              and scope["development_only"] is True
              and scope["campaign_authorized"] is False and permission["manifest_sha256"] == signature(scope),
              "Sesión o alcance divergente")
        sessions.add(sid)
        profiles.add(scope["fixed_inputs"]["dialogue_profile"])
        count = 3 if mask & 4 else 0
        duration = close["elapsed_s"]
        check(close["variant"] == variant and close["development_only"] is True
              and close["campaign_authorized"] is False and close["top10_verified"] is True
              and close["recoveries"] == count and close["new_inferences"] == 0
              and close["osm"] is bool(mask & 1) and type(close["visual_batch"]) is bool
              and (mask & 2 or not close["visual_batch"]) and close["released"] > 0
              and type(duration) in (float, int) and isfinite(duration) and duration > 0,
              "Cierre incompatible con el presupuesto")
        times[variant] = duration
        releases += close["released"]
        missing += int(bool(mask & 2) and not close["visual_batch"])
        answers = progress["runner_metrics"]["receipts"]
        check(len(answers) == count, "Falta una respuesta")
        for i, receipt in enumerate(answers, 1):
            elapsed = receipt["exchange_s"]
            check(receipt["round"] == i and receipt["cached"] is True and receipt["generated"] is True
                  and re.fullmatch("[a-f0-9]{64}", receipt["sha256"]) and receipt["sha256"] not in receipts
                  and type(elapsed) in (float, int) and isfinite(elapsed) and 0 <= elapsed <= duration,
                  "Recuperación incompatible o duplicada")
            receipts.add(receipt["sha256"])
            cached.append(elapsed)
        check(sum(item["exchange_s"] for item in answers) <= duration, "Intercambios fuera del cierre")
        stages = ["E0", "E1", "E2", "E3"] if count else ["E0"]
        rows.append(dict(variant=variant, stages=stages + [k for bit, k in ((1, "osm"), (2, "vlm")) if mask & bit]))
    summary = sealed(directory / "resumen-desarrollo.json")
    check(len(profiles) == 1 and re.fullmatch("[0-9a-f]{64}", next(iter(profiles)))
          and summary["runs"] == 1 and summary["rows"] == rows
          and summary["releases"] == releases and summary["recoveries"] == len(receipts) == 12
          and summary["development_only"] is True and summary["campaign_authorized"] is False,
          "El resumen de la exportación no corresponde a la serie")
    measured = sum(times.values())
    independent = measured - sum(cached) + 4 * sum(fresh)
    visual = baseline["observed_visual_seconds"]
    extra = missing * sum(visual.values()) / len(visual)
    margin = baseline["margin"]
    return dict(observed_seconds=times, measured_service_seconds=measured, cached_exchange_seconds=sum(cached),
                releases=releases, recoveries=len(receipts), estimated_seconds_with_fresh_answers=independent,
                missing_visual_batches=missing, assumed_visual_supplement_seconds=extra,
                hours_50_blocks_observed_mix=independent * 50 / 3600,
                hours_50_blocks_all_batches_with_margin=(independent + extra) * 50 / 3600 * (1 + margin),
                margin=margin, maximum_new_answers=600, quota_wait_hours=None,
                official_runs=0, launch_authorized=False)


def planning():
    """Costes por operación del 15 de diciembre. Solo aritmética, sin leer sesiones."""
    # Agregados de prevision.json. Los tiempos incluyen la preparación y el cierre observados.
    stage_s = dict(qwen=124.138018, ct2l=24.822413, dq=116.171361, review=27.47691518999636,
                   three_panels=11.4828, osm=5.140709311002865, vlm=144.160931)
    scenarios = {}
    for label, attempts, reviews, answer_s, transfer_s, margin in (
            ("favorable", 3, 3, 15, 2, .05), ("central", 8, 3, 30, 5, .15),
            ("intensive", 9, 9, 120, 15, .30)):
        prices = dict(stage_s, observer=answer_s, transfer=transfer_s)
        policies = {}
        for policy, share_e0, share_dialogue in (
                ("separate", False, False), ("controls_only", True, False),
                ("dialogue_only", False, True), ("both", True, True)):
            totals, arms = Counter(), {}
            for mask in range(8):
                dialogue, osm, vlm = bool(mask & 4), bool(mask & 1), bool(mask & 2)
                inherited = (share_dialogue if dialogue else share_e0) and (osm or vlm)
                # Cada brazo conserva su refinamiento, incluso al compartir el prefijo.
                ops = Counter(osm=int(osm), vlm=int(vlm))
                if inherited:
                    ops["transfer"] = 1
                else:
                    ops["qwen"] = ops["ct2l"] = 4 if dialogue else 1
                    if dialogue:
                        ops.update(dq=attempts, review=reviews, observer=3, three_panels=1)
                totals.update(ops)
                arms[f"V{mask+1:02d}"] = sum(prices[key]*count for key, count in ops.items())
            hours = sum(arms.values()) * 50 / 3600
            counts = {key: totals[key]*50 for key in prices}
            counts["panels"] = 3*counts.pop("three_panels")
            policies[policy] = dict(incremental_seconds_by_arm=arms, events_for_50_blocks=counts,
                                    service_hours=hours, contingency_hours=margin*hours,
                                    total_hours=hours*(1+margin))
        scenarios[label] = dict(attempts=attempts, reviews=reviews, observer_seconds=answer_s,
                                transfer_seconds=transfer_s, margin=margin, policies=policies)
    return dict(launch_authorized=False, official_runs=0, protected_blocks=0, included_quota_percent=None,
                source_sha256="c1243b3b7313d2c74fca61181e92b6a9a62407f85481538634a09c83be827010",
                development_seconds=stage_s, scenarios=scenarios, protected_development=protected_planning(stage_s),
                ordinary_session_storage_gib_for_50_blocks=dict(mean=15.92213308918714,
                                                                 by_arm_maximum=20.95184326171875))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--development", type=Path)
    inputs.add_argument("--interactive-audit", type=Path, help="Auditoría verificada del 8080 sin cancelaciones")
    inputs.add_argument("--planning", action="store_true", help="Previsión por etapa sin activos privados")
    inputs.add_argument("--protected-block", type=Path, help="Continuidad de una sola orden de ocho cierres exportados")
    args = parser.parse_args()
    if args.planning:
        data = planning()
    elif args.protected_block:
        try:
            data = protected_block(args.protected_block)
        except (ValueError, KeyError, TypeError, OSError):
            parser.exit(1, "Bloque protegido incompleto o incompatible. No se proyectan horas.\n")
    elif args.interactive_audit:
        data = interactive_budget(read(args.interactive_audit))
    else:
        data = report(extract(args.development))
        data["reservations"] = physical_dispatches(args.development)
    print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2))
