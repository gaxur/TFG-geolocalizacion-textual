"""Contraste pasivo de una posible transición por ronda de desarrollo.

Los datos deben proceder de un manifiesto cotejado de forma independiente.
Estos resúmenes no son autoridad de ejecución ni sustituyen un preflight.
"""
from functools import partial
from hashlib import sha256
from itertools import pairwise
import re

from .development_residency import _check, _valid_window
from .dialogue_text_blocks import digest


def _seal(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def assess_round(row, *, series, history, timings, receipts, profile):
    """Enlaza texto, ranking, panel e intentos con sus reservas y revisiones independientes."""
    require = partial(_check, message="Transición de desarrollo sin evidencia compatible")
    e = row["round"]
    require(type(e) is int and 0 <= e < 3 and row["ground_truth_used"] is False)
    require(row["case"] == history["case"] == timings["fixture"])
    require(row["series"] == series and row["session"] == digest(timings["id"]))
    require(_seal(profile) and row["profile"] == profile and row["prefix"] == digest(history["turns"][:e]))
    require(timings["status"] == history["status"] == "completed")
    order = []
    issues = set()
    windows = []

    def process(binding, model, slot):
        require(_seal(binding["operation"]) and binding["operation"] in receipts)
        r = receipts[binding["operation"]]
        require(r["case"] == row["case"] and r["model"] == model and r["slot"] == slot)
        require(r["result"] == "SUCCEEDED" and not r.get("missing_samples") and r["samples"] > 0)
        require((binding["release"], binding["monitor"]) == (r["release"], r["monitor_sha"]))
        require(r.get("timeout") == {"qwen": 240, "crosstext2loc": 240, "dq_pilot": 300, "review": None}[model])
        if r.get("timeout"):
            require(0 < r["interval"][1] - r["interval"][0] <= r["timeout"] * 10**9)
        if r["guard"] not in (["OK"], {"warnings": 0, "triggers": 0}) or any(r["psi"].values()):
            issues.add("pressure_or_warning")
        if model in ("qwen", "dq_pilot"):
            passed = [w for w in r["stability"] if w["verdict"] == "pass_clean"]
            require(len(passed) == 1 and _valid_window(passed[0]))
            if len(r["stability"]) > 1:
                issues.add("preflight_repeated")
            windows.append(passed[0])
        order.append(r)
        return r

    q, ct, panel = row["qwen"], row["ct2l"], row["panel"]
    process(q, "qwen", f"E{e}")
    text, rank = history["text"][e], timings["ct2l"][e]
    require(rank["round"] == e and rank["query"] == text["text"])
    require(q["text"] == sha256(text["text"].encode()).hexdigest() == ct["text"])
    require(q["clip"] == text["clip"] and _seal(q["clip"]) and _seal(q["state"]))
    require(type(q["positions"]) is int and 2 <= q["positions"] == text["tokens"] <= 300)
    require(q["decision"] == text["verdict"] and q["decision"] in {"admit", "keep_previous", "continue_with_warning"})
    require(all(type(ct[key]) is int for key in ("count", "size")))
    require(ct["count"] == rank["profile"]["candidate_count"] == 1671 and ct["size"] == rank["profile"]["reserve"] == 50)
    require(all(_seal(ct[k]) for k in ("ranking", "catalog", "profile", "reserve")))
    require(type(rank["exact"]) is bool and row["physical"] is (not rank["exact"]))
    if row["physical"]:
        process(ct, "crosstext2loc", f"E{e}")
    else:
        require(e > 0 and text["clip"] == history["text"][e-1]["clip"] and rank["projection_seconds"] > 0)
        require(text["verdict"] == "keep_previous")
        issues.add("projection")
    require(panel["ranking"] == ct["ranking"] and _seal(panel["panel"]))
    require(panel["candidates"] == rank["profile"]["k_dialogue"] == 10)
    require(type(panel["images"]) is int and 0 <= panel["images"] <= 10)
    trials = [a for a in history["attempts"] if a["round"] == e+1]
    require(1 <= len(trials) == len(row["attempts"]) <= 3)
    if len(trials) > 1:
        issues.add("retry")
    for slot, (a, live) in enumerate(zip(row["attempts"], trials), 1):
        r = process(a, "dq_pilot", f"dq-q{e+1}-slot{slot}")
        require(type(a["ordinal"]) is int and a["ordinal"] == live["slot"] == slot)
        require(a["operation"] == live["operation"] and a["request"] == live["seal"] == r["dq"]["request"])
        require(a["decoder"] == digest(r["dq"]["decoder"]) and a["panel"] == panel["panel"])
        require(a["ranking"] == ct["ranking"] and len(live["images"]) == panel["images"])
        require(_seal(a["history"]) and a["history"] == row["attempts"][0]["history"])
        require(live["published"] is (slot == len(trials)))
        review = a["review"]
        if review is None:
            require(not live["published"] and live["review"]["source"] == "question_structure")
        else:
            process(review, "review", None)
            require(review["receipt"] == live["review"]["receipt_sha256"])
    final = row["review"]
    require({k: v for k, v in final.items() if k != "published"} == row["attempts"][-1]["review"])
    require(final["published"] == digest(history["turns"][e]["question"]) == digest(trials[-1]["literal"]))
    require(trials[-1]["review"]["status"] == "ACCEPTED")
    if trials[-1]["origin"] != "dq_generated_guided":
        issues.add("catalogue_or_other")
    require(len({w["lease_state"] for w in windows}) == len(windows))
    require(all(a["end"] < b["begin"] for a, b in pairwise(windows)))
    require(all(a["interval"][1] <= b["interval"][0] for a, b in pairwise(order)))
    direct = row["physical"] and len(trials) == 1
    gaps = []
    if direct:
        require([r["model"] for r in order] == ["qwen", "crosstext2loc", "dq_pilot", "review"])
        gaps = [(b["interval"][0] - a["interval"][1]) / 1e9 for a, b in pairwise(order[:3])]
    clean = direct and not issues
    return dict(case=row["case"], series=series, round=e, attempts=len(trials), physical=row["physical"],
                direct=direct, gaps_s=gaps, clean_resources=clean, observations=sorted(issues),
                text_decision=q["decision"], clean_without_text_warning=clean and q["decision"] == "admit",
                distinct_operations=[r["key"] for r in order], execution_authorized=False, joint_time_s=None)
