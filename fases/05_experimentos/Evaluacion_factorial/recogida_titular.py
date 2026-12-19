"""Recogida privada en CPU. Sin escrituras en el archivo de evaluación ni acceso al ejecutor."""
import argparse
from collections import Counter
from contextlib import nullcontext
import csv
from hashlib import file_digest
from html import escape
from importlib import import_module
from itertools import combinations
import json
from math import dist, isfinite
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from urllib.parse import unquote
from xml.etree import ElementTree

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.factorial_observer import public_text

custodia = import_module("fases.05_experimentos.Evaluacion_factorial.preparar_expedientes")
visual = import_module("fases.05_experimentos.Evaluacion_factorial.independencia_visual")
BASE = Path(os.environ.get("TFG_MARCO_PRIVADO", RAIZ / ".runtime" / "mvp-general-development"))
MARCO = BASE / "fase-05-marco-factorial-20261129/marco-osm.json"
ACCESO = BASE / "cierre-1206-2100/recepcion-cientifica/cotejo-de-acceso-en-orden.csv"
VINCULOS = BASE / "cierre-1207-0000/custodia/vinculacion-provisional-50.json"
OSM = RAIZ / "data/processed/02_cartografia_osm/madrid-20261014/madrid-expansion-final/f2-geometry"
GUIA = Path(__file__).with_name("RECOGIDA_TITULAR.md")
BANDAS = {"short": "Corta", "medium": "Media", "long": "Larga"}
OPCIONES = ("Propia · autorizo", "Otra · revisar", "Pendiente")
COLUMNAS = ("Código", "Región", "Palabras", "Antes de ir", "Mi descripción en español",
            "Recuento", "Banda", "Origen y uso", "Punto y mirada", "Medición y fecha",
            "Si es ajena · fuente y licencia", "Incidencias o reserva")
LIBRO = "Referencias.xlsx"
INICIO = 6
PROCEDENCIAS = {
    "centro": "ac8045bc7a0a1dd4c24778a8d17be8cc7121279c0c09b8c7dd5b0bd09f4d195e",
    "retiro": "9d09929fce0f36ac504f0523bf28674dbbeade7c1375533271750cbe4d11c78c",
}
MARCAS = re.compile(r"\b(?:[CR]\d{2,3}|eval-(?:centro|retiro)-[\w-]+|top[- ]?\d+|ID\s*[:#-]?\s*\d+)\b", re.I)


def exigir(condicion):
    if not condicion:
        raise ValueError("Revisar entradas y límites de la recogida")


def verificar(ruta, esperado):
    with ruta.open("rb") as f:
        exigir(file_digest(f, "sha256").hexdigest() == esperado)


def cartografia(zona, sello):
    ruta = OSM / f"osm-madrid-expansion-{zona}-osmxml-sha256-{sello}/source.osm"
    verificar(ruta, sello)
    datos = ElementTree.parse(ruta)
    nodos = {n.get("id"): wgs84_to_epsg25830(float(n.get("lat")), float(n.get("lon")))
             for n in datos.findall("node")}
    vias, trazos = {}, []
    for via in datos.findall("way"):
        puntos = [p.get("ref") for p in via.findall("nd")]
        vias[via.get("id")] = puntos
        t = {v.get("k"): v.get("v") for v in via.findall("tag")}
        if not puntos or not all(i in nodos for i in puntos):
            continue
        if "highway" in t:
            tipo = "senda" if t["highway"] in {"footway", "steps", "pedestrian", "path"} else "calle"
        elif t.get("natural") == "water" and puntos[0] == puntos[-1]:
            tipo = "agua"
        elif "building" in t and puntos[0] == puntos[-1]:
            tipo = "edificio"
        else:
            continue
        xy = [nodos[i] for i in puntos]
        xs, ys = zip(*xy)
        trazos.append((tipo, (min(xs), max(xs), min(ys), max(ys)), xy))
    parque = []
    if zona == "retiro":
        # El snapshot fijado tiene un solo contorno, partido en cinco vías sin huecos.
        relacion = datos.find('relation[@id="13616929"]')
        partes = relacion.findall("member")
        exigir(len(partes) == 5 and all(m.get("role") == "outer" and m.get("type") == "way" for m in partes))
        for m in partes:
            linea = [nodos[i] for i in vias[m.get("ref")]]
            parque.extend(zip(linea, linea[1:]))
        exigir(set(Counter(p for tramo in parque for p in tramo).values()) == {2})
    return parque, trazos


def recinto(punto, segmentos):
    """Prueba de paridad sobre los segmentos del perímetro OSM proyectado. Solo planificación."""
    x, y = punto
    dentro = False
    for (a, b), (c, d) in segmentos:
        if (min(a, c) <= x <= max(a, c) and min(b, d) <= y <= max(b, d)
                and (x-a)*(d-b) == (y-b)*(c-a)):
            return "borde"
        if (b > y) != (d > y) and x < a + (c-a)*(y-b)/(d-b):
            dentro = not dentro
    return "dentro" if dentro else "fuera"


def ambito(zona, sello):
    ruta = OSM / f"osm-madrid-expansion-{zona}-osmxml-sha256-{sello}/provenance.json"
    verificar(ruta, PROCEDENCIAS[zona])
    datos = json.loads(ruta.read_bytes())
    exigir(datos["raw_sha256"] == sello)
    return datos["bbox"]


def alertas_posicion(lat, lon, radio, fila):
    x, y = wgs84_to_epsg25830(lat, lon)
    limites = fila["limites"]
    b = fila["ventana"]
    if not b["south"] <= lat <= b["north"] or not b["west"] <= lon <= b["east"]:
        yield "fuera_del_ambito"
    elif min(dist((x, y), wgs84_to_epsg25830(a, o)) for a, o in (
            (b["south"], lon), (b["north"], lon), (lat, b["west"]), (lat, b["east"]))) <= radio:
        yield "revisar_borde_del_ambito"
    parque = fila["contorno"]
    if parque:
        if recinto((x, y), parque) != "dentro":
            yield "fuera_o_borde_del_parque"
        for (u, v), (a, c) in parque:
            dx, dy = a-u, c-v
            t = max(0, min(1, ((x-u)*dx + (y-v)*dy) / (dx*dx + dy*dy or 1)))
            if dist((x, y), (u+t*dx, v+t*dy)) <= radio:
                yield "revisar_borde_del_parque"
                break
    cobertura = custodia.geo.situar((x, y, radio), limites)
    if cobertura != "interiores":
        yield "reticula_" + cobertura


def plan():
    marco = json.loads(MARCO.read_bytes())
    plazas = custodia.plazas(marco)  # Verifica huella canónica, distancia y semilla.
    verificar(ACCESO, "b2260e876e1327fb2ef93dffe9bcca8518b6ae7f0d8fff32ac5b1bba10dc571f")
    verificar(VINCULOS, "1549f99a4b1bb8187f2fbdfe0c9307fae8d6e9a7d4db66d9dd93fc8d446f34f4")
    with ACCESO.open(encoding="utf-8", newline="") as f:
        accesos = {(r["region"], int(r["orden_sellado"])): r for r in csv.DictReader(f)}
    vinculos = {r["plaza"]: r for r in json.loads(VINCULOS.read_bytes())["rows"]}
    limites = custodia.geo.cobertura_madrid()
    filas, reservas, mapas = [], [], {}
    for zona in ("centro", "retiro"):
        region = marco["regions"][zona]
        parque, mapas[zona] = cartografia(zona, region["snapshot_sha256"])
        ventana = ambito(zona, region["snapshot_sha256"])
        nodos = {n["osm_node_id"]: n for n in region["walkable_osm_nodes"]}
        iniciales = [p for p in plazas if p["region"] == zona]
        for orden, nodo in enumerate(region["spacing_preview"], 1):
            p = nodos[nodo]
            xy = wgs84_to_epsg25830(p["latitude"], p["longitude"])
            acceso = accesos[zona, orden]
            exigir(acceso["osm_node_id"] == nodo)
            lugar = recinto(xy, parque) if parque else None
            fuera = custodia.geo.situar((*xy, 0), limites[zona.capitalize()]) == "exteriores"
            avisos = []
            if parque and lugar != "dentro":
                avisos.append("Pausa · fuera del parque" if lugar == "fuera" else "Revisar límite del parque")
            etiqueta = acceso["etiquetas_para_revisar"]
            if etiqueta:
                avisos.append({"access=no": "Pausa · acceso restringido", "tunnel=yes": "Pausa · posible túnel",
                               "step_count=59": "Escaleras", "wheelchair=no": "Revisar accesibilidad",
                               "wheelchair=limited": "Accesibilidad limitada", "barrier=kerb": "Bordillo"
                               }.get(etiqueta, etiqueta))
            if fuera:
                avisos.append("Fuera de retícula")
            fila = dict(codigo=f"{zona[0].upper()}{orden:02}", region=zona, avisos=avisos,
                        lat=p["latitude"], lon=p["longitude"], xy=xy, parque=lugar, fuera=fuera)
            if orden > 25:
                reservas.append(fila)
                continue
            plaza = iniciales[orden-1]
            v = vinculos[plaza["plaza"]]
            exigir((v["region"], v["orden_sellado"], v["nodo_propuesto"], v["acceso_por_verificar"])
                   == (zona, orden, nodo, etiqueta))
            if v["calibracion_proxima_por_verificar"]:
                avisos.append("Pausa · cruce histórico")
            if v["plazas_proximas_por_verificar"]:
                avisos.append("Revisar separación")
            banda = plaza["banda"]
            lo, hi = custodia.matrix.WORDS[banda]
            fila.update(banda=banda, ventana=ventana, contorno=parque, limites=limites[zona.capitalize()],
                        rango=f"{BANDAS[banda]} · {lo}–{hi}")
            filas.append(fila)
    exigir(len(filas) == 50 and len(reservas) == 209)
    return filas, reservas, mapas


def fijos(fila):
    # D queda vacía para conservar las columnas y fórmulas del cuaderno.
    return [fila["codigo"], fila["region"].capitalize(), fila["rango"], None]


def plantilla(ruta, filas):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Candidatas"
    hoja.sheet_view.showGridLines = False
    hoja.sheet_view.zoomScale = 85
    hoja.freeze_panes = "D6"
    for col, ancho in zip("ABCDEFGHIJKL", [11, 12, 21, 25, 68, 13, 14, 23, 38, 35, 44, 31]):
        hoja.column_dimensions[col].width = ancho
    hoja.column_dimensions["D"].hidden = True

    def color(valor):
        return PatternFill("solid", fgColor=valor)

    def escribir(f, c, valor, fondo, tinta="183047", negrita=False, tam=11):
        celda = hoja.cell(f, c, valor)
        celda.fill = color(fondo)
        celda.font = Font(name="Calibri", size=tam, color=tinta, bold=negrita)
        celda.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True, indent=1)
        return celda

    for i, frase in enumerate((
        "MADRID    /    50 escenas exteriores     ·     Cuaderno privado del titular",
        "01    Elige una vista exterior. Guarda el original en fotos/CÓDIGO y las pruebas en apoyos/CÓDIGO.",
        "02    Escribe en E. F y G son automáticas. En H indica el origen y en I la cámara, la mirada y el enlace.",
        "03    J · Fecha y precisión. K · Autor, fuente y licencia. L · Asistencia de ChatGPT, revisión personal y notas.",
    ), 1):
        hoja.merge_cells(start_row=i, start_column=1, end_row=i, end_column=7)
        hoja.row_dimensions[i].height = 36 if i == 1 else 23
        escribir(i, 1, frase, "17334C" if i == 1 else "E7F3F0", "FFFFFF" if i == 1 else "13574E", True,
                 15 if i == 1 else 11)
    hoja.row_dimensions[5].height = 32
    for j, titulo in enumerate(COLUMNAS, 1):
        escribir(5, j, titulo, "08675E" if j in (5, 8, 9, 10, 11, 12) else "17334C", "FFFFFF", True)
    permiso = DataValidation(type="list", formula1='"' + ",".join(OPCIONES) + '"', allow_blank=True)
    permiso.showErrorMessage = True
    permiso.error = "Elige un valor de la lista."
    hoja.add_data_validation(permiso)
    permiso.add("H6:H55")
    for i, fila in enumerate(filas, INICIO):
        hoja.row_dimensions[i].height = {"short": 82, "medium": 125, "long": 205}[fila["banda"]]
        lo, hi = custodia.matrix.WORDS[fila["banda"]]
        limpio = f"E{i}"
        for numero in (9, 10, 13, 160):
            limpio = f'SUBSTITUTE({limpio},CHAR({numero})," ")'
        limpio = f"TRIM({limpio})"
        cuenta = f'=IF({limpio}="","",LEN({limpio})-LEN(SUBSTITUTE({limpio}," ",""))+1)'
        banda = f'=IF(F{i}="","",IF(F{i}<{lo},"Faltan",IF(F{i}>{hi},"Sobran","En banda")))'
        for j, valor in enumerate([*fijos(fila), None, cuenta, banda, None, None, None, None, None], 1):
            fondo = "F0F4F7" if i % 2 == 0 else "E6EEF2"
            if j in (5, 8, 9, 10, 11, 12):
                fondo = "FFFFFF" if i % 2 == 0 else "F3FAF8"
            celda = escribir(i, j, valor, fondo, negrita=j in (1, 7))
            if valor is None:
                celda.number_format = "@"
    for marca, fondo in (("En banda", "BDE8D6"), ("Sobran", "FBD4C6"), ("Faltan", "FFF0B7")):
        hoja.conditional_formatting.add("G6:G55", CellIsRule(operator="equal", formula=[f'"{marca}"'], fill=color(fondo)))
    with ruta.open("xb") as salida:
        libro.save(salida)


def plano(fila, trazos):
    """Croquis de acceso de 240 m sin nombres, proveedores remotos ni geolocalización del navegador."""
    x, y = fila["xy"]
    capas = {"agua": [], "edificio": [], "calle": [], "senda": []}
    for tipo, (o, e, s, n), linea in trazos:
        if o <= x+120 and e >= x-120 and s <= y+120 and n >= y-120:
            capas[tipo].append("M" + " ".join(f"{u-x:.1f},{y-v:.1f}" for u, v in linea))
    dibujo = "".join(f'<path class="{k}" d="{"".join(v)}"/>' for k, v in capas.items() if v)
    return ('<svg viewBox="-120 -120 240 240" role="img" aria-label="Punto de visita, norte arriba">'
            + dibujo + '<circle r="7" stroke="white" fill="#ae350b" stroke-width="2"/>'
            '<circle r="1.5" fill="white"/><rect x="-119" y="98" width="62" height="21" fill="white"/>'
            '<path d="M-113 115h50" stroke="#183047" stroke-width="2"/>'
            '<text x="-99" y="110" font-size="9">50 m</text></svg>')


def guia(ruta, filas, reservas, mapas):
    """Reproducción histórica de la planificación, fuera de la recogida manual."""
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    portada, *pasos = GUIA.read_text(encoding="utf-8").split("\n## ")
    contenido = md.render(portada)
    for zona in ("centro", "retiro"):
        fila = next(f for f in filas if f["region"] == zona)
        if b := fila.get("ventana"):
            contenido += (f'<p><b>{zona.capitalize()} · límites de planificación WGS84</b><br>'
                          f'Latitud {b["south"]} a {b["north"]} · Longitud {b["west"]} a {b["east"]}. '
                          + ("Solo dentro del parque." if zona == "retiro" else "") + "</p>")
    for paso in pasos:
        titulo, cuerpo = paso.split("\n", 1)
        contenido += f"<details><summary>{escape(titulo)}</summary>{md.render(cuerpo)}</details>"
    html = ["""<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<meta name="referrer" content="no-referrer"><title>Madrid · Recogida privada</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:1rem;max-width:56rem;color:#17334c;font:17px/1.53 system-ui,sans-serif}
h1,h2,h3{line-height:1.2}h2{border-top:2px solid #c5dcd9;padding-top:1rem;margin-top:2rem}
a{color:#056357;text-underline-offset:3px}code{overflow-wrap:anywhere;font-size:.92em}
table{border-collapse:collapse;font-size:.92em;display:block;overflow:auto}td,th{padding:.45rem;border:1px solid #bbcfce}
th,nav{background:#17334c;color:white}nav{padding:.8rem;border-radius:.5rem}nav a{color:white;margin:.4rem}
li{margin-bottom:.55rem}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:1rem}
article{border:1px solid #b5c8cd;padding:1rem;border-radius:.5rem;break-inside:avoid}
article:target{border:3px solid #08675e}article h3{margin-top:0}article p{margin:.5rem 0}
svg{width:100%;background:#faf6ee}.agua{fill:#abd8ed}.edificio{fill:#d8d1c5}
.calle,.senda{fill:none;stroke:#74818d;stroke-width:3}.senda{stroke:#299185;stroke-width:1.4}
.indice{display:grid;grid-template-columns:repeat(5,1fr);gap:.3rem;max-width:26rem}
.indice a{padding:.45rem .1rem;text-align:center;background:#e6f4f1;border-radius:.3rem}
.aviso,.indice .aviso{background:#fff0d9;color:#80350b}small{display:block}
summary{cursor:pointer;padding:.65rem;background:#edf5f5;margin:.2rem 0;font-weight:650}
details[open] summary{background:#08675e;color:white}details[open]{margin-bottom:1.75rem}
</style><body><nav id="inicio">PRIVADO · <a href="#visitas">Visitas</a> <a href="#reservas">Reservas</a></nav>""",
            contenido, '<h2 id="visitas">Puntos sugeridos</h2>',
            '<p>Elige el código. Naranja indica pausa para ese punto concreto. El punto rojo sirve para orientarte. Norte arriba, '
            'calles en gris y pasos peatonales en verde. Las coordenadas de planificación se expresan '
            'en latitud y longitud WGS84. Nunca las copies como medición ni en el relato.</p>',
            '<p>© OpenStreetMap contributors · <a href="https://www.openstreetmap.org/copyright">ODbL</a>. '
            'Extractos locales del proyecto. La señalización actual prevalece sobre el croquis.</p>'
            '<p><a href="#inicio">Volver a la guía</a></p>']
    for zona in ("centro", "retiro"):
        html.append(f'<h3>{zona.capitalize()}</h3><div class="indice">')
        for f in filas:
            if f["region"] == zona:
                clase = "aviso" if any("Pausa" in a for a in f["avisos"]) else ""
                html.append(f'<a href="#{f["codigo"]}" class="{clase}">{f["codigo"]}</a>')
        html.append("</div>")
    html.append("<section>")
    for f in filas:
        codigo, region, banda, _ = fijos(f)
        aviso = " · ".join(f["avisos"]) or "Verificar en campo"
        html.append(f'<article id="{codigo}"><h3>{codigo} · {region} · {banda}</h3>'
                    f'<p class="{"aviso" if f["avisos"] else ""}">{escape(aviso)}</p>'
                    + plano(f, mapas[f["region"]])
                    + f'<p>Plan · {f["lat"]:.7f}, {f["lon"]:.7f}</p>'
                    '<small>© OpenStreetMap contributors · ODbL</small>'
                    '<p>Original, lectura y referencia fija. Después, tu relato.</p>'
                    '<a href="#visitas">Visitas</a> · <a href="#inicio">Guía</a></article>')
    html.append('</section><h2 id="reservas">Reservas sin activar</h2><p>Solo para custodia. '
                'Conservar el orden por región y la banda de la plaza sustituida. Documentar cada descarte.</p>')
    interiores = [f["codigo"] for f in reservas if f["parque"] == "dentro"]
    n = sum(f["parque"] == "fuera" for f in filas)
    html.append(f'<p>Si se aplicara únicamente el perímetro del parque, las primeras {n} reservas interiores '
                f'serían {", ".join(interiores[:n])}. Es una simulación. El acceso, las exclusiones y la '
                'separación real pueden cambiar la correspondencia. Ninguna reserva está asignada.</p>')
    for zona in ("centro", "retiro"):
        html.append(f'<details><summary>{zona.capitalize()}</summary><ol start="26">')
        for f in reservas:
            if f["region"] == zona:
                html.append(f'<li>{f["codigo"]} · {f["lat"]:.7f}, {f["lon"]:.7f} · '
                            + escape(" · ".join(f["avisos"]) or "Comprobar acceso y cruces") + "</li>")
        html.append("</ol></details>")
    with ruta.open("x", encoding="utf-8") as salida:
        salida.write("\n".join(html) + "</body></html>\n")


def privado(ruta, *, carpeta=False):
    modo = ruta.lstat()
    exigir(ruta.absolute() == ruta.resolve(strict=True) and modo.st_uid == os.geteuid())
    if carpeta:
        exigir(stat.S_ISDIR(modo.st_mode) and not modo.st_mode & 0o077)
    else:
        exigir(stat.S_ISREG(modo.st_mode) and modo.st_nlink == 1)


def crear(destino, filas):
    privado(destino.parent, carpeta=True)
    destino.mkdir(mode=0o700)
    for nombre in ("fotos", "apoyos"):
        (destino / nombre).mkdir(mode=0o700)
        for f in filas:
            (destino / nombre / f["codigo"]).mkdir(mode=0o700)
    plantilla(destino / LIBRO, filas)


URL = re.compile(r"https?://\S+", re.I)
PAR = r"(-?\d{1,2}\.\d+)\s*[,; ]\s*(-?\d{1,3}\.\d+)\b"


def indicios_mapa(punto):
    """Solo criba de ámbito. Un centro de mapa, un pin y una panorámica pueden diferir."""
    puntos = set()
    for url in URL.findall(punto or ""):
        enlace = unquote(url)
        for patron in (r"(?:@|[?&](?:q|query|center|viewpoint)=)" + PAR,
                       r"!3d(-?\d{1,2}\.\d+)!4d(-?\d{1,3}\.\d+)\b"):
            for lat, lon in re.findall(patron, enlace, re.I):
                if abs(float(lat)) <= 90 and abs(float(lon)) <= 180:
                    puntos.add((float(lat), float(lon)))
    return puntos


def lectura(gps, punto, medida):
    """La cota se usa solo para cribar. No se convierte una etiqueta GPS en certificación."""
    def grados(dms, signo, hemisferios):
        g, m, s = map(float, dms)
        if signo not in hemisferios or not 0 <= m < 60 or not 0 <= s < 60 or not g >= 0:
            raise ValueError
        return (g + m/60 + s/3600) * (1 if signo == hemisferios[0] else -1)

    avisos = []
    exif = None
    if all(gps.get(k) for k in (1, 2, 3, 4)):
        exif = (grados(gps[2], gps[1], ("N", "S")), grados(gps[4], gps[3], ("E", "W")))
    texto = URL.sub(" ", " ".join((punto or "", medida or "")))
    manual = re.search(r"(?<![\d.])" + PAR, texto)
    posicion = tuple(map(float, manual.groups())) if manual else exif
    estimacion = re.search(r"(?:±|\+/-|radio|precisi[oó]n)\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*m\b", texto, re.I)
    radios = []
    if estimacion:
        radios.append(float(estimacion[1].replace(",", ".")))
    if 31 in gps:
        radios.append(float(gps[31]))
    if not radios:
        avisos.append("falta_cota_numerica")
    elif not all(isfinite(r) and 0 < r <= 25 for r in radios):
        avisos.append("cota_invalida_o_superior_a_25_m")
    radio = max(radios) if not avisos else 25
    if not posicion or any(abs(v) > limite or not isfinite(v) for v, limite in zip(posicion, (90, 180))):
        return None, radio, [*avisos, "revisar_posicion"]
    if manual and exif and dist(wgs84_to_epsg25830(*posicion), wgs84_to_epsg25830(*exif)) > radio:
        avisos.append("discrepancia_con_exif")
    return posicion, radio, avisos


def revisar_clip(python, relatos, avisos):
    if not relatos:
        return
    programa = """
import json, sys
from importlib import import_module
sys.path.insert(0, sys.argv[1])
matrix = import_module("fases.05_experimentos.Evaluacion_factorial.prepare_factorial_matrix")
def cabe(texto):
    try:
        return matrix.clip_positions(texto) <= 300
    except ValueError:
        return False
print(json.dumps([cabe(t) for t in json.load(sys.stdin)]))
"""
    proceso = subprocess.run([str(python), "-IB", "-c", programa, str(RAIZ)],
                             input=json.dumps(list(relatos.values())), capture_output=True, text=True,
                             timeout=120, env=dict(os.environ, CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1",
                                                   OMP_NUM_THREADS="1"))
    exigir(proceso.returncode == 0)
    for codigo, cabe in zip(relatos, json.loads(proceso.stdout), strict=True):
        if cabe is not True:
            avisos[codigo].append("revisar_clip_sin_truncar")


def revisar(destino, filas, *, galeria=(), previas=None, referencias=None, python_clip=None):
    """Recepción parcial. No interpreta licencias, no estima radios ni crea expedientes."""
    from openpyxl import load_workbook
    from PIL import Image

    privado(destino, carpeta=True)
    privado(destino / LIBRO)
    # Custodia anota solo las huellas ya descartadas. Una sustitución conserva la plaza.
    descartes = set()
    registros = []
    local = destino / "descartes.sha256"
    if local.exists() or local.is_symlink():
        registros.append(local)
    respaldo = destino.with_name(destino.name + "-respaldo")
    if respaldo.exists() or respaldo.is_symlink():
        privado(respaldo, carpeta=True)
        registros.append(respaldo / "descartes.sha256")
    for registro in registros:
        privado(registro)
        descartes.update(registro.read_text(encoding="ascii").splitlines())
    exigir(all(re.fullmatch(r"[a-f0-9]{64}", s) for s in descartes))
    libro = load_workbook(destino / LIBRO, read_only=True, keep_links=False, data_only=False)
    try:
        exigir(libro.sheetnames == ["Candidatas"])
        hoja = libro.active
        exigir(hoja.max_row == INICIO + 49 and hoja.max_column == len(COLUMNAS))
        datos = list(hoja.iter_rows(min_row=INICIO-1))
        exigir(tuple(c.value for c in datos.pop(0)) == COLUMNAS)
    finally:
        libro.close()
    avisos, textos, fotos = {}, {}, {}
    vistas, puntos, relatos = {}, {}, {}

    def registrar_posicion(fila, punto, medida, gps):
        codigo = fila["codigo"]
        alertas = avisos[codigo]
        posicion, radio, faltas = lectura(gps, punto, medida)
        alertas.extend(faltas)
        if URL.search(punto or ""):
            indicios = indicios_mapa(punto)
            if not posicion:
                alertas.append("enlace_sin_medicion_de_camara")
            if len(indicios) > 1:
                alertas.append("varios_puntos_en_enlace")
            if "ventana" in fila:
                for indicio in indicios:
                    alertas.extend("enlace_" + aviso for aviso in alertas_posicion(*indicio, 0, fila))
        if not posicion:
            return None, radio
        xy = wgs84_to_epsg25830(*posicion)
        puntos[codigo] = (*xy, radio)
        if "ventana" in fila:
            alertas.extend(alertas_posicion(*posicion, radio, fila))
        # Solo cotejar el plan histórico si la cámara declarada coincide con un punto advertido.
        if fila["avisos"] and dist(fila["xy"], xy) <= radio:
            alertas.append("revisar_plan")
        return xy, radio

    for grupo in ("fotos", "apoyos"):
        privado(destino / grupo, carpeta=True)
        exigir({p.name for p in (destino / grupo).iterdir()} == {f["codigo"] for f in filas})
    for fila, celdas in zip(filas, datos, strict=True):
        codigo = fila["codigo"]
        valores = [c.value for c in celdas]
        exigir(valores[:4] == fijos(fila))
        exigir(all(c.data_type != "f" and (c.value is None or isinstance(c.value, str))
                   for c in (*celdas[4:5], *celdas[7:])))
        texto, permiso, punto, medida, fuente, nota = (valores[4], *valores[7:])
        archivos = {}
        for grupo in ("fotos", "apoyos"):
            carpeta = destino / grupo / codigo
            privado(carpeta, carpeta=True)
            archivos[grupo] = list(carpeta.iterdir())
            for ruta in archivos[grupo]:
                privado(ruta)
        if not any((texto, permiso, punto, medida, fuente, nota, *archivos.values())):
            continue
        alertas = avisos[codigo] = []
        ids, series, origen = visual.procedencia(fuente)
        alertas.extend(origen)
        if permiso == OPCIONES[0] and (fuente or "").strip().casefold() not in ("", "no es ajena"):
            alertas.append("contrastar_autoria")
        if permiso not in OPCIONES:
            alertas.append("falta_permiso")
        if permiso != OPCIONES[0]:
            alertas.append("revisar_derechos")
            if permiso == OPCIONES[1] and not (fuente or "").strip():
                alertas.append("falta_fuente")
        if not punto or not punto.strip():
            alertas.append("falta_punto_y_mirada")
        if texto:
            try:
                public_text(texto)
            except ValueError:
                alertas.append("revisar_literal")
            bajo, alto = custodia.matrix.WORDS[fila["banda"]]
            if MARCAS.search(texto):
                alertas.append("posible_codigo_o_resultado")
            if not bajo <= len(texto.split()) <= alto:
                alertas.append("fuera_de_banda")
            relatos[codigo] = texto
            normalizado = " ".join(texto.casefold().split())
            if normalizado in textos:
                alertas.append("texto_repetido")
                avisos[textos[normalizado]].append("texto_repetido")
            textos[normalizado] = codigo
        else:
            alertas.append("falta_texto")
        if len(archivos["fotos"]) != 1:
            if punto or medida:
                registrar_posicion(fila, punto, medida, {})
            alertas.append("falta_original" if not archivos["fotos"] else "varios_originales")
            continue
        foto, = archivos["fotos"]
        if visual.GOOGLE.search(foto.name):
            alertas.append("fuente_google_excluida")
        if (permiso not in OPCIONES[:2] or "falta_fuente" in alertas
                or "fuente_google_excluida" in alertas):
            # Se puede cribar la ubicación escrita sin abrir un original pendiente.
            if punto or medida:
                registrar_posicion(fila, punto, medida, {})
            continue
        with foto.open("rb") as entrada:
            sello = file_digest(entrada, "sha256").hexdigest()
        if sello in descartes:
            alertas.append("original_descartado_en_custodia")
            if punto or medida:
                registrar_posicion(fila, punto, medida, {})
            continue
        if sello in fotos:
            alertas.append("foto_repetida")
            avisos[fotos[sello]].append("foto_repetida")
        fotos[sello] = codigo
        if foto.stat().st_size > 24 * 1024**2:
            alertas.append("revisar_tamano")
            continue
        try:
            with Image.open(foto, formats=("JPEG", "PNG")) as imagen:
                exif = imagen.getexif()
                gps, metadatos = exif.get_ifd(34853), exif.get_ifd(34665)
                xy, radio = registrar_posicion(fila, punto, medida, gps)
                if not gps.get(31) and not archivos["apoyos"] and not medida:
                    alertas.append("falta_soporte_precision")
                if not metadatos.get(36867) or not metadatos.get(36881):
                    alertas.append("completar_fecha_o_zona")
                if imagen.width * imagen.height > 60_000_000:
                    alertas.append("revisar_resolucion")
                    continue
            raw = foto.read_bytes()
            v = vistas[codigo] = visual.vista(raw, ids, series, xy)
            exigir(v.sello == sello)
            if not v.huellas:
                alertas.append("sin_huella_visual")
            if galeria:
                alertas.extend("galeria_" + a for a in visual.revisar_galeria(v, galeria, radio))
            else:
                alertas.append("pendiente_galeria")
            if previas is None:
                alertas.append("pendiente_exclusiones_previas")
            elif (any(("mapillary", i) in previas.asset_ids for i in ids)
                  or any(("mapillary", i) in previas.sequence_ids for i in series)
                  or any(u in (fuente or "") for u in previas.source_urls)
                  or previas.excludes(source="local", image_id="", content=raw)):
                alertas.append("posible_solapamiento_previo")
        except (OSError, ValueError, TypeError, ArithmeticError, SyntaxError, Image.DecompressionBombError):
            alertas.append("revisar_formato_o_lectura")
    for a, b in combinations(vistas, 2):
        for aviso in visual.coincidencias(vistas[a], vistas[b]):
            for k in (a, b):
                avisos[k].append("interno_" + aviso)
    for a, b in combinations(puntos, 2):
        if custodia.geo.comparar(puntos[a], puntos[b]) != "separados":
            for k in (a, b):
                avisos[k].append("revisar_separacion_interna")
    for codigo, camara in puntos.items():
        if referencias is None:
            avisos[codigo].append("pendiente_cruce_geografico")
        else:
            referencias.seek(0)
            cruce = custodia.geo.cruce([camara], referencias, plazas=1)
            if cruce["separados"] != cruce["referencias"]:
                avisos[codigo].append("revisar_separacion_externa")
    if python_clip:
        revisar_clip(python_clip, relatos, avisos)
    return dict(iniciadas=len(avisos), pendientes=50-len(avisos),
                avisos={k: sorted(set(v)) for k, v in avisos.items() if v},
                admitidas=0, configuraciones=0)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=["crear", "revisar"])
    parser.add_argument("destino", type=Path)
    parser.add_argument("--galeria", type=Path)
    parser.add_argument("--objetos", type=Path)
    parser.add_argument("--sello-galeria")
    parser.add_argument("--exclusiones-previas", type=Path)
    parser.add_argument("--sello-previas")
    parser.add_argument("--referencias", type=Path)
    parser.add_argument("--python-clip", type=Path)
    args = parser.parse_args()
    fuentes = (args.galeria, args.objetos, args.sello_galeria)
    exigir(not any(fuentes) or all(fuentes))
    exigir(bool(args.exclusiones_previas) == bool(args.sello_previas))
    destino = args.destino.expanduser().absolute()
    exigir(not destino.resolve().is_relative_to(RAIZ))
    filas, _, _ = plan()
    if args.modo == "crear":
        crear(destino, filas)
    galeria = visual.galeria(*fuentes) if all(fuentes) else ()
    previas = (custodia.PhotoExclusion.load(args.exclusiones_previas, args.sello_previas)
               if args.exclusiones_previas else None)
    with (args.referencias.open(encoding="utf-8-sig", newline="") if args.referencias else nullcontext()) as refs:
        resumen = revisar(destino, filas, galeria=galeria, previas=previas, referencias=refs,
                          python_clip=args.python_clip)
    resumen.update(vistas_galeria=len(galeria), exclusiones_previas=bool(previas),
                   referencias_aportadas=bool(args.referencias), clip_solicitado=bool(args.python_clip))
    resumen.update(plazas=len(filas), seleccion="manual")
    print(json.dumps(resumen, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, csv.Error, ArithmeticError, subprocess.SubprocessError):
        sys.exit("Revisar en custodia el destino privado, el marco, las carpetas y la plantilla original.")
