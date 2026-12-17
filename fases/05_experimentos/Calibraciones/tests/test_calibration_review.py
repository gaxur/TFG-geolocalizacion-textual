"""Control independiente de filas de calibración con recibos inventados."""
from hashlib import sha256
from importlib import import_module
import json
import stat
import subprocess
import sys
import pytest

_calibration_receipts_fixtures = import_module("fases.05_experimentos.Calibraciones.tests.test_calibration_receipts")
check = _calibration_receipts_fixtures.check
fixture = _calibration_receipts_fixtures.fixture
row = _calibration_receipts_fixtures.row

review = import_module("fases.05_experimentos.Calibraciones.verify_calibration_review")


def value(tag):
    return sha256(tag.encode()).hexdigest()


def complete(sheet):
    act = review.draft(sheet)
    for entry in act["expedientes"]:
        for item in entry["filas"]:
            item.update(responsable_lectura=value("uno"), responsable_cotejo=value("dos"),
                        original_marcado_sha256=value("original-" + str(item["fila"])))
    return act


def verify(sheet, act):
    raw = json.dumps(act).encode()
    return review.verify(json.dumps(sheet).encode(), raw, sha256(raw).hexdigest())


def test_complete_artificial_act_is_never_an_admission():
    sheet = fixture()
    for entry in sheet["expedientes"]:
        for item in entry["filas"]:
            item["cotejo_sha256"] = value("acta conjunta")
    record = complete(sheet)
    result = verify(sheet, record)
    assert result["fichas_con_cotejo_completo"] == 6 and result["controles_cotejados"] == 8
    assert result["originales_marcados_referenciados"] == result["responsables_declarados_distintos"] == 21
    assert not result["autentica_identidades"] and not result["admite_expedientes"] and not result["autoriza_campana"]
    for hidden in [value("uno"), value("dos"), value("original-1"), value("acta conjunta"), "Plaza"]:
        assert hidden not in json.dumps(result)


@pytest.mark.parametrize("index", range(1,22))
def test_switch_even_one_reading_after_countersignature(index):
    sheet = fixture()
    act = complete(sheet)
    row(sheet,index)["lectura_sha256"] = value("otra lectura")
    result = verify(sheet,act)
    assert result["fichas_con_cotejo_completo"] == 5 and result["filas_vinculadas"] == 20
    assert result["controles_cotejados"] == 8 - int(index in check.RESERVED)


@pytest.mark.parametrize("kind", ["mismo_responsable","sin_original","sin_cotejo","rol","umbral","acta","radio"])
def test_witness_binding_and_roles(kind):
    sheet = fixture()
    act = complete(sheet)
    entry = act["expedientes"][0]["filas"][0]
    if kind == "mismo_responsable":
        entry["responsable_cotejo"] = entry["responsable_lectura"]
    elif kind == "sin_original":
        entry["original_marcado_sha256"] = None
    elif kind == "sin_cotejo":
        entry["responsable_cotejo"] = None
    elif kind == "rol":
        row(sheet,1)["usada_en_ajuste"] = False
    elif kind == "umbral":
        row(sheet,2)["rms_px"] = "19.9999999999999999999999999999999999999999"
    elif kind == "acta":
        sheet["expedientes"][0]["actas"]["pose"] = value("diferente")
    else:
        sheet["expedientes"][0]["incertidumbre_horizontal_m"] = "24.99"
    assert verify(sheet,act)["fichas_con_cotejo_completo"] == 5


def test_identical_units_keep_same_commitment():
    sheet = fixture()
    act = complete(sheet)
    row(sheet,2)["rms_px"] = "20.000"
    assert verify(sheet,act)["fichas_con_cotejo_completo"] == 6
    row(sheet,2)["rms_px"] = "20.0000000000000000000000000000000000000001"
    assert verify(sheet,complete(sheet))["fichas_con_cotejo_completo"] == 5


@pytest.mark.parametrize("kind", ["reordenar", "extra", "duplicar", "privado", "fila_extra", "booleano", "huella"])
def test_malformed_or_unbound_act_rejected(kind):
    sheet = fixture()
    act = complete(sheet)
    rows = act["expedientes"][0]["filas"]
    if kind == "reordenar":
        rows.reverse()
    elif kind == "extra":
        act["datos"] = {}
    elif kind == "duplicar":
        rows[1] = rows[0]
    elif kind == "privado":
        rows[0]["responsable_lectura"] = "persona"
    elif kind == "fila_extra":
        rows.append(rows[0])
    elif kind == "booleano":
        rows[0]["fila"] = True
    with pytest.raises(ValueError):
        if kind == "huella":
            review.verify(json.dumps(sheet).encode(), json.dumps(act).encode(), value("externo"))
        else:
            verify(sheet,act)


def test_cli_private_exclusive_export_aggregate_only(tmp_path):
    sheet = tmp_path / "source.json"
    act = tmp_path / "review.json"
    sheet.write_text(json.dumps(check.template()))
    command = [sys.executable, "-B", review.__file__, str(sheet)]
    for code in (0,2):
        result = subprocess.run([*command, "--borrador-privado", str(act)], capture_output=True)
        assert not result.stdout and result.returncode == code
    assert stat.S_IMODE(act.stat().st_mode) == 0o600
    args = ["--acta", str(act), "--huella-acta", sha256(act.read_bytes()).hexdigest()]
    result = json.loads(subprocess.check_output([*command, *args]))
    assert result["controles_cotejados"] == result["fichas_con_cotejo_completo"] == 0
    link = tmp_path / "link"
    link.symlink_to(sheet)
    with pytest.raises(ValueError):
        review.read(link)
