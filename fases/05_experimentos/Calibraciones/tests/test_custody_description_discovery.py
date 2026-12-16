from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


SCRIPT = Path(__file__).resolve().parents[4] / "fases/05_experimentos/Calibraciones/audit_custody_descriptions.py"
SPEC = importlib.util.spec_from_file_location("audit_custody_descriptions", SCRIPT)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def test_discovery_aggregates_single_document_files_and_incomplete_tables_without_literals(tmp_path):
    folder = tmp_path / "fecha-arbitraria"
    folder.mkdir()
    (folder / "001.json").write_text(json.dumps({"descripción textual": "Privado uno"}))
    (folder / "002.json").write_text(json.dumps({"texto": "Privado dos"}))
    (folder / "003.txt").write_text("Privado tres\n")
    table = tmp_path / "export.csv"
    table.write_text("id;descripción\n" + "".join(f"{i};Privado {i}\n" for i in range(48)))
    (tmp_path / "004.odt").write_bytes(b"mock document")
    totals, matches = audit.scan(tmp_path)
    candidates = [row for row, path, literals in matches if path is None and not literals]
    assert totals["errors"] == 0 and len(candidates) == 5
    by_format = {row["format"]: row for row in audit.group_candidates(candidates)}
    assert by_format["csv"]["nonempty_literals"] == 48
    assert by_format["json"]["nonempty_literals"] == by_format["json"]["files"] == 2
    assert by_format["txt"]["plain_nonempty_lines"] == by_format["txt"]["files"] == 1
    opaque, = [row for row in candidates if row["format"] == "odt"]
    assert opaque["records"] is None and opaque["sha256"] == sha256(b"mock document").hexdigest()
    report = json.dumps(candidates)
    assert all(value not in report for value in ("Privado", "fecha-arbitraria", "001.json", str(tmp_path)))


def test_discovery_excludes_sealed_assets_and_fails_review_for_modified_input(tmp_path):
    for name in ("results", "H38-H61", "centro-e0", "referencias"):
        excluded = tmp_path / name
        excluded.mkdir()
        (excluded / "descripciones.json").write_text('{"description":"reservado"}')
    complete = tmp_path / "draft.ndjson"
    complete.write_text('{"description":"Texto candidato"}\n')
    (tmp_path / "alias.json").symlink_to(tmp_path / "results" / "descripciones.json")
    extra = tmp_path / "duplicado.json"
    extra.write_text('{"description":"enlace no admitido"}')
    os.link(extra, tmp_path / "enlace.json")
    totals, matches = audit.scan(tmp_path)
    assert totals["excluded_directories"] == 4 and len(matches) == 1
    metadata, _, _ = matches[0]
    selection = [metadata["candidate_id"], metadata["sha256"]]
    _, matches = audit.scan(tmp_path, selection)
    assert matches[0][1:] == (Path("draft.ndjson"), ["Texto candidato"])
    complete.write_text('{"description":"Texto modificado"}\n')
    _, matches = audit.scan(tmp_path, selection)
    assert matches[0][1:] == (None, [])


def test_review_does_not_send_literals_to_a_pipe():
    run = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--review", "a" * 64, "b" * 64],
                         capture_output=True, text=True, timeout=5)
    assert run.returncode == 2 and not run.stdout and "terminal directo" in run.stderr
