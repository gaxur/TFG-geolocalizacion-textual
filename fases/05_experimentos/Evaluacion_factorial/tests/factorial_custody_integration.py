"""Simulación íntegra con recibos públicos persistidos y un archivo privado efímero.

Usar únicamente en la copia de desarrollo. Todo el intercambio es local a la
prueba. No se conectan sockets, no se cambian identidades y los tres permisos
de ejemplo están caducados. El archivo no contiene material de custodia real.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import pytest

from src.tfg_phase0 import pgx_observer_session as session
from src.tfg_phase0.factorial_observer import ObservationArchive, UNKNOWN, digest
from src.tfg_phase0.observer_custody_review import review_in_custody
from tests.test_factorial_runtime_adapter import archive_fixture
from factorial_exterior_simulation import exercise_arms


def seal(document):
    clean = {k: v for k, v in document.items() if k != "sha256"}
    return {**clean, "sha256": digest(clean)}


class PrivateFixture:
    def __init__(self, path):
        self.path = path
        self.captures = []
        self.verified = False
        self.selections = 0

    def initialize(self, saved):
        turns = saved["turns"]
        assert turns[2]["answer"] == "No distingo ese detalle."
        # La misma abstención se expresa con el literal del servicio aislado.
        turns[2]["answer"] = UNKNOWN
        root, config = archive_fixture(self.path, description=saved["description"],
                                         statement=turns[0]["answer"])
        dossier = root / "dossiers/fixture.json"
        doc = json.loads(dossier.read_bytes())
        doc["statements"].append({**doc["statements"][0], "id":"s2", "literal":turns[1]["answer"]})
        data = json.dumps(doc).encode()
        dossier.write_bytes(data)
        (root / "index.json").write_text(json.dumps({"fixture": sha256(data).hexdigest()}))

        def select(body, assets):
            assert not assets and not set(body) & {"observer_reference","candidates","query_id","ranking"}
            i = self.selections
            self.selections += 1
            assert body["current_questions"] == [turns[i]["question"]]
            return dict(selected=[f"s{i+1}"] if i < 2 else [], unconfirmed=[] if i < 2 else [0]), None

        self.archive = ObservationArchive(root, config, select)
        self.archive.require_verified_history = True
        self.archive.manifest = seal({**self.archive.manifest, "observer_uid":995, "runner_uid":994})
        self.manifest = seal({**self.archive.manifest, "parent_sha256":self.archive.manifest["sha256"],
                 "session_binding_sha256":sha256(Path(session.__file__).read_bytes()).hexdigest(),
                 "grant_publisher_uid":996, "custody_only":False})
        return deepcopy(self.manifest)

    def respond(self, envelope):
        key = session.operation_sha256(envelope)
        grant = seal(dict(operation_sha256=key, observer_sha256=self.manifest["sha256"],
                          expires_at="2025-01-01T10:00:00+00:00"))
        private = self.archive.answer(envelope["request"])
        self.captures.append(dict(envelope=deepcopy(envelope), grant=grant))
        return {**private, "session_id":envelope["session_id"], "observer_sha256":self.manifest["sha256"],
                "operation_sha256":key}

    def check_after_reopen(self, variant, receipts):
        assert len(receipts) == len(self.captures) == self.selections == 3
        assert variant == "D1-O0-V0"
        assert not any(key in json.dumps(receipts) for key in
            ("support_evidence_ids", "selected_statement_ids", "observer_reference", "obs-1", "record.txt"))
        entries = [{**got, "receipt":r} for got,r in zip(self.captures,receipts,strict=True)]
        def anchor(rows):
            return digest(dict(observer_sha256=self.manifest["sha256"], variant=variant, exchanges=rows))
        def review(rows, expected):
            return review_in_custody(self.archive, self.manifest, rows, variant=variant, expected_sha256=expected)
        original = anchor(entries)
        summary = review(entries, original)
        assert summary["matched"] == summary["grants_checked"] == 3
        assert summary["complete_abstentions"] == 1
        assert not any(summary[k] for k in ("certifies_b11","dispatch_allowed","issued_authorizations",
                             "certifies_custody","authenticates_grant_time","model_calls"))
        for index in range(3):
            copy = deepcopy(entries)
            receipt = copy[index]["receipt"]
            receipt["result"]["receipt_sha256"] = digest(["another",index])
            copy[index]["receipt"] = seal(receipt)
            for reference in (original, anchor(copy)):
                with pytest.raises(ValueError, match="conciliar el historial"):
                    review(copy, reference)
            path = self.archive.cache / (receipts[index]["request_sha256"]+".result.json")
            raw = path.read_bytes()
            try:
                changed = seal({**json.loads(raw), "elapsed_seconds":12.345})
                path.write_bytes(json.dumps(changed).encode())
                with pytest.raises(ValueError, match="conciliar el historial"):
                    review(entries, original)
            finally:
                path.write_bytes(raw)
            assert review(entries, original) == summary
        self.verified = True


def test_private_evidence_matches_all_three_receipts_after_factorial_resume(tmp_path, monkeypatch):
    example = PrivateFixture(tmp_path/"private")
    (tmp_path/"simulation").mkdir(mode=0o700)
    exercise_arms(tmp_path/"simulation",monkeypatch,private_fixture=example)
    assert example.verified and example.selections == 3
