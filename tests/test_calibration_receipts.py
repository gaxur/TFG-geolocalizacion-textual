"""Pruebas con recibos artificiales de las seis calibraciones."""
from hashlib import sha256
import json
import pytest

from importlib import import_module

check = import_module("fases.05_experimentos.Calibraciones.check_calibration_receipts")


def fixture():
    doc = check.template()
    for entry in doc["expedientes"]:
        entry["incertidumbre_horizontal_m"] = "25"
        for field in entry["actas"]:
            entry["actas"][field] = sha256((entry["lugar"]+field).encode()).hexdigest()
        for row in entry["filas"]:
            n = row["fila"]
            row.update(lectura_sha256=sha256(f"lectura-{n}".encode()).hexdigest(),
                       cotejo_sha256=sha256(f"control-{n}".encode()).hexdigest(),
                       correspondencia_confirmada=True, usada_en_ajuste=not row["control_reservado"])
            if n in check.MAXIMUM:
                field, threshold = check.MAXIMUM[n]
                row[field] = threshold
            elif n == 13:
                row.update(distancia_marco_m=23, incertidumbre_distancia_m=2)
            elif n == 16:
                row.update(distancia_plaza24_m=130, radio_plaza24_m=5)
    return doc


def row(doc, number):
    found, = [r for case in doc["expedientes"] for r in case["filas"] if r["fila"] == number]
    return found


def test_template_never_admits():
    report = check.audit(check.template())
    assert report["resumen"]["sin_lectura"] == report["resumen"]["sin_cotejo"] == 21
    assert report["resumen"]["para_revision"] == 0
    assert not report["admite_expedientes"] and not report["autoriza_campana"]


def test_complete_at_thresholds_and_no_private_contents():
    doc = fixture()
    report = check.audit(doc)
    assert report["resumen"]["para_revision"] == 6 and not report["admite_expedientes"]
    assert row(doc, 4)["lectura_sha256"] not in json.dumps(report)
    assert not report["autoriza_campana"]


@pytest.mark.parametrize("number", sorted(check.RESERVED))
def test_reserved_outside_solution(number):
    doc = fixture()
    row(doc, number)["usada_en_ajuste"] = True
    assert check.audit(doc)["resumen"]["para_revision"] == 5


def test_cannot_repeat_an_observation_both_as_control_and_adjustment():
    doc = fixture()
    row(doc, 4)["lectura_sha256"] = row(doc, 2)["lectura_sha256"]
    assert check.audit(doc)["resumen"]["para_revision"] == 5


@pytest.mark.parametrize("number", sorted(check.MAXIMUM))
def test_just_outside_predeclared_limits(number):
    doc = fixture()
    field, limit = check.MAXIMUM[number]
    row(doc,number)[field] = str(check.number(limit) + check.number("0.001"))
    assert check.audit(doc)["resumen"]["fuera_de_tolerancia"] == 1


@pytest.mark.parametrize("value", [-1, True, "NaN", "inf", "sin dato", {}, [], "-Infinity", "nan", "1e9999", "1e-9999"])
def test_invalid_magnitude(value):
    with pytest.raises(ValueError):
        check.number(value)


def test_controlled_crossing_of_25m():
    doc = fixture()
    row(doc,13).update(distancia_marco_m="25.13", incertidumbre_distancia_m="0.91")
    assert tuple(map(str,check.distance_bounds("25.13","0.91"))) == ("24.22","26.04")
    assert check.audit(doc)["expedientes"][3]["filas"]["13"] == ["intervalo_cruza_25m"]
    row(doc,13).update(distancia_marco_m=27,incertidumbre_distancia_m=1)
    assert check.audit(doc)["expedientes"][3]["filas"]["13"] == ["fuera_del_marco_para_revision"]


@pytest.mark.parametrize("d,u,v,result", [(110,6,4,"separado"),(110,6,5,"indeterminado"),
    (95,3,2,"indeterminado"),(95,2,2,"conflicto"),(100,0,0,"separado")])
def test_distance_sensitivity(d,u,v,result):
    assert check.separation(d,u,v) == result


@pytest.mark.parametrize("defect", ["location","coords","duplicate","extra","missing","changed_role","out_of_order"])
def test_order_identity_and_privacy(defect):
    doc = fixture()
    places = doc["expedientes"]
    if defect == "location":
        places[1]["lugar"] = places[0]["lugar"]
    elif defect == "coords":
        row(doc,2)["lat"] = 0.1
    elif defect == "duplicate":
        row(doc,3)["fila"] = 4
    elif defect == "extra":
        doc["ground_truth"] = {}
    elif defect == "missing":
        places[-1]["filas"].pop()
    elif defect == "changed_role":
        row(doc,4)["control_reservado"] = False
    else:
        places.reverse()
    with pytest.raises(ValueError):
        check.audit(doc)


def test_duplicate_json_keys():
    with pytest.raises(ValueError):
        check.unique([("filas",1),("filas",2)])


@pytest.mark.parametrize("value", ['NaN', 'Infinity', '-Infinity', '{"duplicado":0,"duplicado":1}'])
def test_non_canonical_sheet(value):
    with pytest.raises(ValueError):
        check.read_sheet(value)


def test_separation_keeps_last_digit():
    assert check.separation("100", "1e-40", 0) == "indeterminado"
    assert check.separation("100.0000000000000000000000000000000000000001", "1e-40", 0) == "separado"



def test_cannot_present_own_measurement_as_its_crosscheck():
    data = fixture()
    mark = row(data,4)
    mark["cotejo_sha256"] = mark["lectura_sha256"]
    assert check.audit(data)["expedientes"][0]["filas"]["4"] == ["lectura_y_cotejo_identicos"]


def test_field_copy_matches_all_protocol_rows_and_has_no_network_or_storage():
    cards = import_module("fases.05_experimentos.Calibraciones.calibration_cards")
    html = cards.render()
    assert html.count("<article ") == 21 and html.count("<section ") == 6
    assert html.count('class="reserve"') == len(check.RESERVED)
    assert 'default-src \'none\'' in html
    assert all(term not in html for term in ('fetch(', 'localStorage', 'sessionStorage', 'src="http', 'src="//'))
    for i, (name, action, precision, route) in cards.source_rows().items():
        assert name in html and action in html and precision in html
        assert html.count(f'data-n="{i}"') == 1
        assert html.count(f'data-row="{i}"') == len(check.MEASUREMENTS.get(i, []))


def test_field_protocol_uses_eight_reserved_checks(tmp_path):
    import csv
    sheet = import_module("fases.05_experimentos.Calibraciones.calibration_field_sheet")
    source = tmp_path / "empty.csv"
    header = ["recorrido", "calibracion", "uso", "medicion", *(f"value{i}" for i in range(15))]
    data = [[("Centro" if i < 3 else "Retiro"), name, "ajuste", "modelo", *([""] * 15)]
            for i, (name, numbers) in enumerate(check.GROUPS) for _ in numbers]
    def save():
        with source.open("w", newline="") as out:
            csv.writer(out).writerows([header, *data])
    save()
    target = tmp_path / "sheet.csv"
    sheet.export(source, target)
    with target.open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 21 and sum(r["uso"] == "cámara" for r in rows) == 6
    assert {int(r["fila"]) for r in rows if r["uso"] == "control reservado"} == check.RESERVED
    assert rows[2]["control_excluido_del_ajuste"] == "sí" and "jardinera" in rows[2]["medicion"]
    with pytest.raises(FileExistsError):
        sheet.export(source, target)
    data[-1][-1] = "relleno"
    save()
    with pytest.raises(ValueError):
        sheet.export(source, tmp_path / "invalid.csv")
    assert not (tmp_path / "invalid.csv").exists()


@pytest.mark.parametrize("control", sorted(check.RESERVED))
def test_reserved_reading_attached_to_adjustment_at_another_site(control):
    doc = fixture()
    other = 1 if control > 4 else 6
    seal = row(doc, control)["lectura_sha256"]
    row(doc, other)["lectura_sha256"] = seal
    report = check.audit(doc)
    assert report["resumen"]["huellas_en_conflicto"] == 1
    assert report["resumen"]["para_revision"] == 4
    for dossier in report["expedientes"]:
        if not dossier["listo_para_revision"]:
            assert "lectura_de_control_reutilizada_en_ajuste" in dossier["pendientes"]
    assert seal not in json.dumps(report)


def test_independent_comparison_can_span_rows_but_not_double_as_another_reading():
    doc = fixture()
    row(doc, 4)["cotejo_sha256"] = row(doc, 2)["cotejo_sha256"]
    assert check.audit(doc)["resumen"]["para_revision"] == 6
    row(doc, 17)["lectura_sha256"] = row(doc, 2)["cotejo_sha256"]
    report = check.audit(doc)
    assert report["resumen"]["huellas_en_conflicto"] == 1
    assert report["resumen"]["para_revision"] == 4
    assert not report["admite_expedientes"] and not report["autoriza_campana"]


def test_repeated_reading_in_distinct_sites_needs_review_even_without_control():
    doc = fixture()
    row(doc, 16)["lectura_sha256"] = row(doc, 1)["lectura_sha256"]
    report = check.audit(doc)
    assert report["resumen"]["para_revision"] == 4
    assert "lectura_compartida_entre_lugares" in report["expedientes"][0]["pendientes"]
