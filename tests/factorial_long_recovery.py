"""Escenario de 27 posiciones del contrato heredado, con datos de desarrollo portables."""
import json

from factorial_exterior_simulation import exercise_arms


def test_arms_with_saved_qwen_and_simulated_workers(tmp_path, monkeypatch):
    report = tmp_path / "long-recovery.json"
    exercise_arms(tmp_path, monkeypatch, reject_color=True, long_recovery=True, report=report)
    result = json.loads(report.read_bytes())
    assert result["calls"] == dict(answers=3, answer_requests=3, panel=3, text=5, question=8, reviews=4)
    assert result["b11"]["slots"] == 27 and result["b11"]["certifies_b11"] is False
    assert len(result["arms"]) == 8 and all(a["reopened"] for a in result["arms"].values())
    assert result["protected_runs"] == result["model_calls"] == 0
