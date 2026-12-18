"""Solo coordenadas ficticias para la aritmética de la recepción."""
from importlib import import_module
from io import StringIO
import json

import pytest

geo = import_module("fases.05_experimentos.Calibraciones.validar_separacion")


def hoja():
    yield "region,banda,palabras,sistema,x_o_longitud,y_o_latitud,incertidumbre_m,id_opaco\n"
    for i, zona in enumerate(("Centro", "Retiro")):
        for j, (banda, palabras) in enumerate(geo.BANDAS.items()):
            yield f"{zona},{banda},{palabras},EPSG:25830,{400000+150*(3*i+j)},4500000,25,secreto\n"


def test_solo_totales_y_sin_autorizacion():
    resumen = geo.calcular(hoja())
    assert resumen == dict(posiciones_declaradas=6, sin_datos=0, separados=15, conflictos=0,
                           indeterminados=0, acredita_camaras=False, verifica_otras_particiones=False)
    assert all(v not in json.dumps(resumen) for v in ("secreto", "400000", "4500000"))


def test_parcial():
    datos = "".join(hoja()).replace("EPSG:25830,400000,4500000,25", ",,,")
    assert geo.calcular(StringIO(datos))["sin_datos"] == 5


@pytest.mark.parametrize("d,resultado", [("150", "separados"), ("149.9999999999999999999", "indeterminados"),
                                        ("50", "indeterminados"), ("49.9999", "conflictos")])
def test_limites(d, resultado):
    assert geo.comparar((0, 0, 25), (geo.magnitud(d), 0, 25)) == resultado


@pytest.mark.parametrize("antes,despues", [
    ("25,secreto", "0,secreto"), ("25,secreto", "NaN,secreto"), ("25,secreto", "25.00001,secreto"),
    ("EPSG:25830", "EPSG:4326"), ("400000", "-3.6"), ("400000", ""), ("Centro", "Retiro"),
    ("25-45", "55-85"), ("id_opaco", "sistema"),
])
def test_hoja_incompatible(antes, despues):
    with pytest.raises(ValueError):
        geo.calcular(StringIO("".join(hoja()).replace(antes, despues)))


def trazas():
    base = list(hoja())
    base[0] = base[0].strip() + (",metodo,fuente_autor_permiso,fecha_con_zona,justificacion_cota,"
                                "revisor_independiente,cotejo_y_discrepancia,particiones_contrastadas,"
                                "foto_sha256,lecturas_sha256,control_reservado_sha256,exclusiones_SHA256\n")
    for i in range(1, 7):
        base[i] = (base[i].strip() + str(i) + ",prueba,fuente,2026-01-01T10:00:00+01:00,medida,"
                   "testigo,discrepancia,particiones," + ",".join(f"{n:064x}" for n in (i, i+6, i+12, 19))+"\n")
    return "".join(base)


def test_integridad_de_lote_sin_duplicar_archivos_ni_publicar_rutas(tmp_path):
    from hashlib import sha256
    tabla = trazas()
    rutas = []
    for i in range(1, 20):
        archivo = tmp_path / f"privado-{i}"
        archivo.write_text(f"ejemplo-{i}")
        tabla = tabla.replace(f"{i:064x}", sha256(archivo.read_bytes()).hexdigest())
        rutas.append(str(archivo))
    def cotejar():
        return geo.recepcion(StringIO(tabla), archivos=iter(rutas))
    resumen = cotejar()
    assert resumen["archivos"] == {"cotejados": 19, "faltan": 0} and resumen["listo_para_cotejo"]
    assert "privado" not in json.dumps(resumen) and not resumen["acredita_camaras"]
    rutas.pop()
    assert not cotejar()["listo_para_cotejo"]
    archivo.write_text("alterado")
    rutas.append(str(archivo))
    with pytest.raises(ValueError):
        cotejar()
    rutas[-1] = rutas[0]
    with pytest.raises(ValueError):
        cotejar()
    alias = tmp_path / "alias"
    alias.symlink_to(rutas[0])
    rutas[0] = str(alias)
    with pytest.raises(ValueError):
        cotejar()


def test_recepcion_sin_identidades_ni_autoratificacion():
    hoja_prueba = trazas()
    resumen = geo.recepcion(StringIO(hoja_prueba))
    assert resumen["listo_para_cotejo"] and not resumen["ratifica_independencia"]
    assert not resumen["acredita_camaras"] and not resumen["verifica_otras_particiones"]
    assert "secreto" not in json.dumps(resumen)
    for x, compatible in [(399850, True), (399851, False), (400000, False)]:
        control = referencias(f"EPSG:25830,{x},4500000,25")
        cotejo = geo.recepcion(StringIO(hoja_prueba), control)
        assert cotejo["listo_para_cotejo"] is compatible
        assert not cotejo["ratifica_independencia"]
    assert not geo.recepcion(StringIO(hoja_prueba.replace("testigo,", ",", 1)))["listo_para_cotejo"]
    for a, b in [("secreto2", "secreto1"), (f"{13:064x}", f"{7:064x}"), ("+01:00", ""), (f"{6:064x}", "x")]:
        with pytest.raises(ValueError):
            geo.recepcion(StringIO(hoja_prueba.replace(a, b)))


def referencias(*filas):
    return StringIO(",".join(geo.CAMPOS) + "\n" + "".join(fila + "\n" for fila in filas))


def test_cruce_reservado_cuenta_pares_sin_revelar_la_proyeccion():
    externo = referencias("EPSG:25830,399850,4500000,25", "EPSG:25830,400000,4500000,25")
    resumen = geo.calcular(hoja(), externo)
    assert resumen["cruce_reservado"] == dict(referencias=2, sin_datos=0, separados=11,
                                             conflictos=1, indeterminados=0)
    assert "399850" not in json.dumps(resumen) and not resumen["verifica_otras_particiones"]
    assert not resumen["acredita_camaras"]


def test_radio_historico_amplio_no_produce_un_falso_conflicto_por_elevar_al_cuadrado():
    externo = referencias("EPSG:25830,400000,4500000,125")
    cruce = geo.calcular(hoja(), externo)["cruce_reservado"]
    assert cruce["indeterminados"] == 2 and cruce["separados"] == 4 and not cruce["conflictos"]


@pytest.mark.parametrize("linea", ["", "EPSG:4326,400000,4500000,25", ",,,",
                                   "EPSG:25830,400000,4500000,", "EPSG:25830,400000,4500000,25,otro"])
def test_cruce_rechaza_proyeccion_incompleta_o_con_campos_extra(linea):
    with pytest.raises(ValueError):
        geo.calcular(hoja(), referencias(linea))


def test_cobertura_no_revela_celdas_ni_posiciones():
    regiones = {"Centro": (399975, 400325, 4499975, 4500025), "Retiro": (400470, 400625, 4499975, 4500025)}
    resultado = geo.recepcion(StringIO(trazas()), regiones=regiones)
    assert resultado["cobertura_catalogo"] == {
        "interiores": 4, "exteriores": 1, "borde_incierto": 1, "sin_medicion": 0}
    assert not resultado["acredita_camaras"] and not resultado["listo_para_cotejo"]
    assert not any(x in json.dumps(resultado) for x in ("400000", "4500000", "secreto", "Centro", "Retiro"))
    regiones["Retiro"] = (400470, 400775, 4499975, 4500025)
    borde = geo.recepcion(StringIO(trazas()), regiones=regiones)
    assert borde["cobertura_catalogo"]["borde_incierto"] == 1
    assert borde["listo_para_cotejo"] and not borde["acredita_camaras"]


def test_cobertura_distingue_bordes_y_esquinas_con_radio():
    cuadro = geo.limites([dict(center_easting_m=25, center_northing_m=25)])
    assert cuadro == (0, 50, 0, 50)
    assert geo.situar((25, 25, 25), cuadro) == "interiores"
    assert geo.situar((26, 25, 25), cuadro) == "borde_incierto"
    assert geo.situar((-3, -4, 5), cuadro) == "borde_incierto"
    assert geo.situar((-4, -4, 5), cuadro) == "exteriores"
    for xy in ([], [(1, 2), (1, 2)], [(25, 25), (75, 75)], [(25, 25), (25, 125)]):
        with pytest.raises(ValueError):
            geo.limites(dict(center_easting_m=x, center_northing_m=y) for x, y in xy)


def test_criba_nominal_no_publica_ni_cuenta_dos_veces(monkeypatch):
    from src.tfg_phase0 import crs
    # Primer y segundo puntos separados exactamente 150 m, el cuarto roza el borde.
    points = iter([(25,25), (175,25), (25,175), (24,120), (25,25)])
    monkeypatch.setattr(crs,"wgs84_to_epsg25830",lambda lat, lon: next(points))
    row = "<Placemark><description>privado</description><Point><coordinates>-3.7,40.4,0</coordinates></Point></Placemark>"
    data = ("<kml xmlns='urn:test'>" + row * 5 + "</kml>").encode()
    report = geo.contrastar_inventario(data, {"prueba": (0,200,0,200)})
    assert report["registros"] == 5 and report["posiciones"] == 4
    assert report["regiones"]["prueba"] == dict(nominales=4, con_margen_25_m=3, trios_separados=1)
    assert report["acredita_camaras"] is report["verifica_otras_particiones"] is False
    assert "privado" not in json.dumps(report)


@pytest.mark.parametrize("data", [b"", b"x"*1_000_001, b"<kml/>", b"<kml>", b"<!DOCTYPE kml><kml/>",
                                  b"<kml><Placemark/></kml>", b"<kml><Placemark><Point><coordinates>"
                                  b"40.4,-3.7</coordinates></Point></Placemark></kml>"])
def test_sin_enlaces_ni_posiciones_ambiguas(data):
    with pytest.raises(ValueError):
        geo.contrastar_inventario(data, {})


def lote_conjunto(directorio, cambio=None):
    """Dos CSV de seis tomas artificiales. Las filas no tienen por qué llegar en orden."""
    import csv
    from hashlib import sha256

    filas = list(csv.DictReader(StringIO(trazas())))
    archivos = []

    def guardar(texto):
        ruta = directorio / f"privado-{len(archivos)}"
        ruta.write_bytes(texto.encode())
        archivos.append(str(ruta))
        return sha256(ruta.read_bytes()).hexdigest()

    def tabla(filas, campos):
        salida = StringIO()
        escritor = csv.DictWriter(salida, fieldnames=campos, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(filas)
        return salida.getvalue()

    politica = guardar("politica")
    for i, fila in enumerate(filas):
        fila["foto_sha256"] = guardar(f"foto-{i}")
        fila["exclusiones_SHA256"] = politica
    for tipo, propios in geo.REGISTROS.items():
        campos = ["id_opaco", "foto_sha256", "fecha_con_zona", *propios]
        registros = [dict(f) for f in reversed(filas)]
        if cambio and tipo == "lecturas_sha256":
            cambio(registros)
        sello = guardar(tabla(registros, campos))
        for fila in filas:
            fila[tipo] = sello
    return tabla(filas, list(filas[0])), archivos


def test_recepcion_conjunta_y_cruce_sin_desvelar_datos(tmp_path):
    tabla, archivos = lote_conjunto(tmp_path)

    def leer(lista, control=None):
        return geo.recepcion(StringIO(tabla), control, iter(lista), conjuntos=True)

    resultado = leer(archivos)
    assert resultado["listo_para_cotejo"] and not resultado["acredita_camaras"]
    assert not resultado["ratifica_independencia"] and not resultado["autentica_firmas"]
    assert resultado["separados"] == 15
    resumen = resultado["archivos"]
    assert resumen["cotejados"] == 9 and resumen["extractos_cotejados"] == 12
    assert len(resumen["extractos_sha256"]) == 64 and resultado == leer(reversed(archivos))
    assert not any(x in json.dumps(resultado) for x in ("400000", "secreto", "testigo", "privado"))
    assert not leer(archivos[:-1])["listo_para_cotejo"]
    assert not leer(archivos, referencias("EPSG:25830,400000,4500000,25"))["listo_para_cotejo"]
    with pytest.raises(ValueError):
        geo.recepcion(StringIO(tabla), archivos=archivos)
    with pytest.raises(ValueError):
        geo.recepcion(StringIO(tabla), conjuntos=True)
    with pytest.raises(ValueError):
        leer(archivos + archivos[-1:])


@pytest.mark.parametrize("cambio", [
    lambda a: a.pop(), lambda a: a.append(a[0]), lambda a: a.__setitem__(0, a[1]),
    lambda a: a[0].update(id_opaco="otra"), lambda a: a[0].update(foto_sha256=a[1]["foto_sha256"]),
    lambda a: a[0].update(fecha_con_zona="2026-01-01T10:01:00+01:00"),
    lambda a: a[0].update(x_o_longitud="400001"), lambda a: a[0].update(incertidumbre_m="24"),
    lambda a: a[0].update(justificacion_cota=""),
])
def test_registro_incompatible_aun_con_huella_correcta(tmp_path, cambio):
    tabla, archivos = lote_conjunto(tmp_path, cambio)
    with pytest.raises(ValueError):
        geo.recepcion(StringIO(tabla), archivos=archivos, conjuntos=True)


def test_lote_no_admite_confundir_ajuste_control_foto_o_exclusion(tmp_path):
    import csv
    tabla, archivos = lote_conjunto(tmp_path)
    fila = next(csv.DictReader(StringIO(tabla)))
    for clave in ("foto_sha256", "lecturas_sha256", "exclusiones_SHA256"):
        alterada = tabla.replace(fila["control_reservado_sha256"], fila[clave])
        with pytest.raises(ValueError):
            geo.recepcion(StringIO(alterada), archivos=archivos, conjuntos=True)
    with pytest.raises(ValueError):
        geo.recepcion(StringIO(tabla.replace("testigo,", "cambio,", 1)), archivos=archivos, conjuntos=True)


def test_incorporar_dos_originales_sin_retranscribir_ni_corregir_discrepancias(tmp_path):
    import csv
    from pathlib import Path
    import subprocess
    import sys

    tabla, archivos = lote_conjunto(tmp_path)
    originales = {tipo: Path(ruta).read_bytes() for tipo, ruta in zip(geo.REGISTROS, archivos[-2:], strict=True)}
    filas = list(csv.DictReader(StringIO(tabla)))
    for fila in filas:
        for sello, propios in geo.REGISTROS.items():
            for nombre in (sello, *propios):
                fila[nombre] = ""

    def hoja_parcial(**cambio):
        copia = StringIO()
        escritor = csv.DictWriter(copia, fieldnames=filas[0].keys())
        escritor.writeheader()
        escritor.writerows([dict(filas[0], **cambio), *filas[1:]])
        copia.seek(0)
        return copia

    previsto = geo.recepcion(StringIO(tabla), archivos=archivos, conjuntos=True)
    assert geo.recepcion(geo.incorporar_registros(hoja_parcial(), originales),
                         archivos=archivos, conjuntos=True) == previsto
    assert previsto["archivos"]["extractos_cotejados"] == 12
    lista = tmp_path / "lista"
    lista.write_text("\n".join(archivos))
    orden = [sys.executable, "-IB", geo.__file__, "--recepcion", "--registros-conjuntos", "--archivos",
             str(lista), "--incorporar-csv", *archivos[-2:]]
    previo = subprocess.run(orden, input=hoja_parcial().getvalue(), capture_output=True, text=True, check=True)
    assert json.loads(previo.stdout) == previsto and not previo.stderr
    for campo, valor in (("lecturas_sha256", "b"*64), ("foto_sha256", "c"*64), ("fecha_con_zona", ""),
                         ("revisor_independiente", "otro"), ("id_opaco", "otro"), ("x_o_longitud", "0")):
        with pytest.raises(ValueError):
            geo.incorporar_registros(hoja_parcial(**{campo: valor}), originales)
    assert all(Path(ruta).read_bytes() == originales[tipo] for tipo, ruta in zip(geo.REGISTROS, archivos[-2:]))
