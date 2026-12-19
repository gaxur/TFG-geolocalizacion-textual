"""Pruebas de recogida con filas de planificación artificiales, sin abrir la custodia."""
from collections import Counter
from hashlib import sha256
from importlib import import_module

import pytest

openpyxl = pytest.importorskip("openpyxl")
r = import_module("fases.05_experimentos.Evaluacion_factorial.recogida_titular")


@pytest.fixture
def lote(tmp_path):
    tmp_path.chmod(0o700)
    destino = tmp_path / "candidatas"
    filas = []
    for region in ("centro", "retiro"):
        for i, banda in enumerate(["short"]*8 + ["medium"]*9 + ["long"]*8, 1):
            lo, hi = r.custodia.matrix.WORDS[banda]
            filas.append(dict(codigo=f"{region[0].upper()}{i:02}", region=region, avisos=[], xy=(0, 0), parque=None,
                              lat=0, lon=0, banda=banda, rango=f"{r.BANDAS[banda]} · {lo}–{hi}"))
    filas[0]["avisos"] = ["Pausa · fuera de retícula"]
    r.crear(destino, filas)
    return destino, filas


def test_vacio_privado_y_sin_sobrescrituras(lote):
    destino, filas = lote
    ruta = destino / r.LIBRO
    original = ruta.read_bytes()
    assert r.revisar(destino, filas) == dict(iniciadas=0, pendientes=50, avisos={}, admitidas=0, configuraciones=0)
    with pytest.raises(FileExistsError):
        r.crear(destino, filas)
    assert ruta.read_bytes() == original
    assert {p.name for p in destino.iterdir()} == {r.LIBRO, "fotos", "apoyos"}
    for grupo in ("fotos", "apoyos"):
        carpetas = list((destino / grupo).iterdir())
        assert len(carpetas) == 50 and all(not any(p.iterdir()) for p in carpetas)
    hoja = openpyxl.load_workbook(ruta).active
    assert hoja.column_dimensions["D"].hidden
    for fila, valores in zip(filas, hoja.iter_rows(min_row=6, values_only=True), strict=True):
        assert valores[:3] == (fila["codigo"], fila["region"].capitalize(), fila["rango"])
        assert all(v is None for v in (*valores[3:5], *valores[7:]))
        assert all(formula.startswith("=IF(") for formula in valores[5:7])
    permiso, = hoja.data_validations.dataValidation
    assert str(permiso.sqref) == "H6:H55" and permiso.formula1 == '"' + ",".join(r.OPCIONES) + '"'


def test_control_parcial_no_publica_literales_ni_huellas(lote):
    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    ejemplo = "   ".join(["soporte"] * 24 + ["privado"])
    for i, codigo in enumerate(("C01", "C02"), 6):
        libro.active[f"E{i}"] = ejemplo
        libro.active[f"H{i}"] = r.OPCIONES[0]
        libro.active[f"I{i}"] = "Prueba de perspectiva"
        (destino / "fotos" / codigo / "privado.png").write_bytes(b"foto ficticia")
    libro.active["E8"] = "R10 Top-10"
    libro.active["H8"] = r.OPCIONES[1]
    libro.save(destino / r.LIBRO)
    resumen = r.revisar(destino, filas)
    assert resumen["iniciadas"] == 3 and resumen["pendientes"] == 47 and resumen["admitidas"] == 0
    assert "privado" not in str(resumen) and sha256(b"foto ficticia").hexdigest() not in str(resumen)
    for codigo in ("C01", "C02"):
        assert set(resumen["avisos"][codigo]) == {"foto_repetida", "texto_repetido", "revisar_formato_o_lectura"}
    assert {"posible_codigo_o_resultado", "fuera_de_banda", "falta_original", "falta_fuente",
            "revisar_derechos"} <= set(resumen["avisos"]["C03"])


@pytest.mark.parametrize("campo,valor", [("A6", "C02"), ("C6", "larga"), ("D6", "Pausa"), ("E6", "=1+2"), ("K6", "=1")])
def test_identidad_y_formulas(lote, campo, valor):
    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    libro.active[campo] = valor
    libro.save(destino / r.LIBRO)
    with pytest.raises(ValueError):
        r.revisar(destino, filas)


def test_enlaces_y_permisos(lote):
    destino, filas = lote
    ruta = destino / "fotos/C01"
    ruta.chmod(0o755)
    with pytest.raises(ValueError):
        r.revisar(destino, filas)
    ruta.chmod(0o700)
    (ruta / "archivo.jpg").symlink_to(destino / r.LIBRO)
    with pytest.raises(ValueError):
        r.revisar(destino, filas)


def test_perimetro_con_segmentos_desordenados():
    partes = [((2, 2), (0, 2)), ((2, 2), (2, 0)), ((0, 0), (0, 2)), ((0, 0), (2, 0))]
    assert Counter(r.recinto((i, j), partes) for i in range(-1, 4) for j in range(-1, 4)) == {
        "dentro": 1, "borde": 8, "fuera": 16}


def ruido(seed=1):
    import random
    from io import BytesIO
    from PIL import Image

    datos = BytesIO()
    with Image.frombytes("L", (80, 60), random.Random(seed).randbytes(4800)) as im:
        im.save(datos, format="PNG")
    return datos.getvalue()


def test_medida_y_radio_conservador():
    gps = {1: "N", 2: (41, 30, 0), 3: "W", 4: (3, 0, 0), 31: 6}
    assert r.lectura(gps, "", "") == ((41.5, -3), 6, [])
    assert r.lectura({}, "41.5, -3.0 ± 12,5 m", "") == ((41.5, -3), 12.5, [])
    assert "discrepancia_con_exif" in r.lectura(gps, "41.6, -3.0", "radio 3 m")[2]
    assert "cota_invalida_o_superior_a_25_m" in r.lectura(gps, "", "± 26 m")[2]
    assert "falta_cota_numerica" in r.lectura({}, "41.5, -3.0", "")[2]


def test_foto_ajena_y_distancias_sin_revelar_originales(lote):
    from io import StringIO

    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    for i, codigo in enumerate(("C01", "C02", "C03"), 6):
        libro.active[f"E{i}"] = " ".join(["ventana"]*24+[str(i)])
        libro.active[f"H{i}"] = r.OPCIONES[1]
        libro.active[f"I{i}"] = "41.5, -3.0 ± 10 m"
        libro.active[f"K{i}"] = f"Mapillary pKey={1234500+i} secuencia=mi_serie" if i < 8 else "Google Street View"
        (destino / "fotos" / codigo / "privado.png").write_bytes(ruido(i))
    libro.save(destino / r.LIBRO)
    referencias = StringIO(",".join(r.custodia.geo.CAMPOS) + "\nEPSG:25830,500000,4594370,10\n")
    v = r.visual.vista(ruido(6), {"1234506"}, {"mi_serie"}, r.wgs84_to_epsg25830(41.5, -3))
    resumen = r.revisar(destino, filas, galeria=[v], referencias=referencias)
    assert all(s not in str(resumen) for s in ("privado", "ventana", "41.5", "mi_serie", v.sello))
    a = resumen["avisos"]
    assert {"galeria_mismo_id", "galeria_misma_foto", "galeria_misma_secuencia", "interno_misma_secuencia",
            "revisar_separacion_interna", "revisar_separacion_externa", "galeria_revisar_perspectiva"} <= set(a["C01"])
    assert "galeria_misma_secuencia" in a["C02"] and "galeria_mismo_id" not in a["C02"]
    assert "fuente_google_excluida" in a["C03"] and not resumen["admitidas"]


def test_indice_cerrado_y_derivados(tmp_path):
    import json
    from io import BytesIO
    from PIL import Image

    raw = ruido()
    sello = sha256(raw).hexdigest()
    (tmp_path / sello).write_bytes(raw)
    indice = tmp_path / "pool.json"
    item = dict(metadata=dict(image_id="123", source="mapillary", sequence_id="s", latitude=41, longitude=-3),
                sha256=sello, size_bytes=len(raw), image_id="123")
    datos = dict(contract="development-local-photo-pool/v1", network=False, exact_and_perceptual_recheck_passed=True,
                 exclusion_sha256="b"*64, photos=[item])

    def leer(**opciones):
        indice.write_text(json.dumps(datos))
        return r.visual.galeria(indice, tmp_path, sha256(indice.read_bytes()).hexdigest(), **opciones)

    v, = leer()
    with pytest.raises(ValueError):
        leer(exclusion="b"*64)
    datos["contract"] = "campaign-local-photo-pool/v1"
    assert leer(exclusion="b"*64) == [v]
    with pytest.raises(ValueError):
        leer(exclusion="a"*64)
    with pytest.raises(ValueError):
        r.visual.galeria(indice, tmp_path, "0"*64)
    (tmp_path / sello).write_bytes(ruido(2))
    with pytest.raises(ValueError):
        leer()
    with Image.open(BytesIO(raw)) as im:
        buf = BytesIO()
        im.crop((10, 7, 70, 53)).save(buf, format="PNG")
    assert r.visual.coincidencias(v, r.visual.vista(buf.getvalue())) == {"similitud_visual"}


@pytest.mark.parametrize("texto", ["Google Maps", "Street_View", "https://maps.app.goo.gl/example", "GSV"])
def test_fuentes_excluidas(texto):
    assert "fuente_google_excluida" in r.visual.procedencia(texto)[2]


def test_controles_de_exportacion(monkeypatch):
    from types import SimpleNamespace
    from src.tfg_phase0.factorial_observer import digest

    ventana = dict(north=42, south=41, west=-4, east=-2)
    monkeypatch.setattr(r, "ambito", lambda zona, sello: ventana)
    marco = {"regions": {"centro": {"snapshot_sha256": "simulado"}}}
    regiones = {"Centro": (400000, 600000, 4500000, 4700000)}
    camara = dict(latitude=41.5, longitude=-3, accuracy_m=10)
    item = dict(kind="photo", source="Mapillary pKey=123 secuencia=una", path="p", sha256=sha256(ruido()).hexdigest())
    doc = dict(observer_reference=camara, evidence=[item])
    archivo = SimpleNamespace(documents={"x": doc}, config=dict(max_image_bytes=9999), _asset=lambda *a: ruido())
    fila = dict(plaza="caso", id_opaco="x", acta_independencia="referencia", region="centro")
    politica = SimpleNamespace(asset_ids={("mapillary", "123")}, sequence_ids={("mapillary", "una")})
    cerca = r.visual.vista(ruido(3), {"456"}, {"otra"}, r.wgs84_to_epsg25830(41.5, -3))

    def control(vista=cerca, sello=digest(42)):
        return r.custodia.control_visual([fila], archivo, politica, [vista], sello, marco, regiones)

    alerta = control()["caso"]
    assert alerta["motivos"] == ["revisar_perspectiva"]
    fila["acta_independencia"] += "#" + alerta["vinculo"]
    assert not control() and control(sello=digest(43))
    with pytest.raises(ValueError, match="Conflicto"):
        control(r.visual.vista(ruido(), {"456"}, {"otra"}, cerca.xy))
    politica.sequence_ids.clear()
    with pytest.raises(ValueError, match="Procedencia"):
        control()
    camara["latitude"] = 40
    with pytest.raises(ValueError, match="ámbito"):
        control()


def test_criba_previa_de_dos_ubicaciones_personales_sin_fotos(lote):
    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    libro.active["I6"] = "41.5, -3.0 ± 10 m"
    libro.active["I7"] = "41.5, -3.0 ± 12 m"
    libro.save(destino / r.LIBRO)
    resumen = r.revisar(destino, filas)
    for codigo in ("C01", "C02"):
        assert {"revisar_separacion_interna", "falta_original"} <= set(resumen["avisos"][codigo])
    assert resumen["pendientes"] == 48 and resumen["admitidas"] == 0


def test_no_abrir_original_sin_procedencia_o_con_permiso_pendiente(lote, monkeypatch):
    from pathlib import Path

    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    for i, permiso in enumerate((None, r.OPCIONES[2], r.OPCIONES[1], r.OPCIONES[0]), 6):
        libro.active[f"H{i}"] = permiso
        libro.active[f"I{i}"] = "41.5, -3.0 ± 10 m"
        (destino / "fotos" / filas[i-6]["codigo"] / "prueba.png").write_bytes(b"sin acceso")
    libro.active["K9"] = "Street View"
    libro.save(destino / r.LIBRO)
    abrir = Path.open

    def controlar(ruta, *args, **kwargs):
        assert destino / "fotos" not in ruta.parents
        return abrir(ruta, *args, **kwargs)

    monkeypatch.setattr(Path, "open", controlar)
    avisos = r.revisar(destino, filas)["avisos"]
    for codigo, motivo in zip(("C01", "C02", "C03", "C04"),
                              ("falta_permiso", "revisar_derechos", "falta_fuente", "fuente_google_excluida")):
        assert {motivo, "revisar_separacion_interna"} <= set(avisos[codigo])


def test_enlace_orienta_sin_asignar_camara_ni_reemplazar_exif():
    enlace = "https://www.google.es/maps/place/ejemplo/@41.5,-3.0,12z/data=!3d41.6!4d-3.1"
    assert r.indicios_mapa(enlace) == {(41.5, -3.0), (41.6, -3.1)}
    assert r.indicios_mapa("https://maps.google.com/?q=41.5%2C-3.0") == {(41.5, -3.0)}
    assert r.lectura({}, enlace, "")[0] is None
    gps = {1: "N", 2: (41, 15, 0), 3: "W", 4: (3, 0, 0), 31: 6}
    assert r.lectura(gps, enlace, "") == ((41.25, -3), 6, [])
    assert r.lectura({}, enlace + " 41.25, -3.0 ± 4 m", "") == ((41.25, -3), 4, [])


def test_descarte_por_huella_y_enlace_solo_geografico(lote):
    destino, filas = lote
    libro = openpyxl.load_workbook(destino / r.LIBRO)
    libro.active["H6"] = r.OPCIONES[0]
    libro.active["I6"] = "https://www.google.es/maps/@41.5,-3.0,14z/data=!3d41.6!4d-3.1"
    libro.active["K6"] = "No es ajena"
    libro.save(destino / r.LIBRO)
    imagen = destino / "fotos/C01/prueba.png"
    imagen.write_bytes(b"excluida")
    lista = destino / "descartes.sha256"
    lista.write_text(sha256(imagen.read_bytes()).hexdigest() + "\n")

    def revisar():
        alertas = set(r.revisar(destino, filas)["avisos"]["C01"])
        assert {"enlace_sin_medicion_de_camara", "varios_puntos_en_enlace"} <= alertas
        assert not alertas & {"fuente_google_excluida", "contrastar_autoria", "revisar_formato_o_lectura",
                              "pendiente_cruce_geografico"}
        return alertas

    assert "original_descartado_en_custodia" in revisar()
    respaldo = destino.with_name("candidatas-respaldo")
    respaldo.mkdir(mode=0o700)
    lista.rename(respaldo / lista.name)
    assert "original_descartado_en_custodia" in revisar()
    imagen.write_bytes(ruido(123))
    assert "original_descartado_en_custodia" not in revisar()
    lista.write_text("huella inválida")
    with pytest.raises(ValueError):
        revisar()
