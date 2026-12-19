"""Calcula en custodia los 15 pares de la hoja de seis tomas, sin exportar GT."""
import csv
import io
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product


BANDAS = {"corta": "25-45", "media": "55-85", "larga": "100-140"}
CAMPOS = ("sistema", "x_o_longitud", "y_o_latitud", "incertidumbre_m")
REGISTROS = {
    "lecturas_sha256": (*CAMPOS, "metodo", "justificacion_cota"),
    "control_reservado_sha256": ("revisor_independiente", "cotejo_y_discrepancia"),
}


def magnitud(texto):
    if not texto or len(texto) > 40:
        raise ValueError
    valor = Decimal(texto)
    if not valor.is_finite() or abs(valor.as_tuple().exponent) > 40:
        raise ValueError
    return Fraction(valor)


def comparar(a, b):
    """Compara límites al cuadrado para no redondear un par en el umbral."""
    x, y, r = a
    u, v, s = b
    d2 = (x-u)**2 + (y-v)**2
    if d2 >= (100+r+s)**2:
        return "separados"
    if r+s < 100 and d2 < (100-r-s)**2:
        return "conflictos"
    return "indeterminados"


def posicion(fila, *, referencia=False):
    sistema, x, y, r = (fila[k].strip() for k in CAMPOS)
    if not any((sistema, x, y, r)) and not referencia:
        return None
    if sistema.upper() != "EPSG:25830":
        raise ValueError
    x, y, r = map(magnitud, (x, y, r))
    # Descartar grados, ejes permutados y ausencia de cota. No decide la región.
    if not (100000 <= x < 1000000 and 1000000 <= y < 10000000 and r > 0):
        raise ValueError
    if not referencia and r > 25:
        raise ValueError
    return x, y, r


def cruce(puntos, referencias, *, plazas=6):
    """Compara solo las proyecciones aportadas por custodia. No recorre el archivo."""
    tabla = csv.DictReader(referencias, strict=True)
    campos = tabla.fieldnames or []
    if len(campos) != len(set(campos)) or set(campos) != set(CAMPOS):
        raise ValueError
    pares = Counter()
    cantidad = 0
    for fila in tabla:
        if None in fila or None in fila.values():
            raise ValueError
        otro = posicion(fila, referencia=True)
        cantidad += 1
        pares.update(comparar(p, otro) for p in puntos)
    if not cantidad:
        raise ValueError
    return dict(referencias=cantidad, sin_datos=plazas*cantidad-pares.total(),
                separados=pares["separados"], conflictos=pares["conflictos"],
                indeterminados=pares["indeterminados"])


def cobertura_madrid():
    """Obtiene únicamente los límites de las dos retículas de 50 m ya publicadas."""
    from hashlib import sha256
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[3]
    catalogo = raiz / "data/processed/03_catalogo/madrid-20261014/madrid-expansion-staging/f1"

    def leer(nombre, sello):
        ruta = catalogo / nombre
        datos = ruta.read_bytes()
        if ruta.resolve(strict=True) != ruta or sha256(datos).hexdigest() != sello:
            raise ValueError
        return json.loads(datos, parse_float=Fraction)

    conjunto = leer("combined-search-manifest.json", "09d4383363669b6bedb5ef9b01693d4b927fac63ba11ef8436abd1c84641723c")
    regiones = {}
    for zona in conjunto["regions"]:
        matriz = leer(zona["manifest"], zona["manifest_sha256"])
        regiones[zona["region"].capitalize()] = limites(c["generation"] for c in matriz["candidates"])
    return regiones


def limites(centros):
    """Solo una retícula completa, sin huecos ni duplicados, admite un único rectángulo."""
    puntos = [(c["center_easting_m"], c["center_northing_m"]) for c in centros]
    xs, ys = (sorted({p[i] for p in puntos}) for i in (0, 1))
    if (not puntos or len(puntos) != len(set(puntos)) or len(puntos) != len(xs) * len(ys)
            or any(b - a != 50 for eje in (xs, ys) for a, b in zip(eje, eje[1:]))):
        raise ValueError
    return xs[0]-25, xs[-1]+25, ys[0]-25, ys[-1]+25


def situar(punto, region):
    """El radio es una cota declarada en el plano del catálogo. Incluye la tangencia."""
    x, y, radio = punto
    oeste, este, sur, norte = region
    if min(x-oeste, este-x, y-sur, norte-y) >= radio:
        return "interiores"
    if max(oeste-x, 0, x-este)**2 + max(sur-y, 0, y-norte)**2 > radio**2:
        return "exteriores"
    return "borde_incierto"


def contrastar_inventario(datos, regiones):
    """Criba de posiciones nominales. No abre enlaces ni interpreta el radio como medida."""
    from hashlib import sha256
    from xml.etree import ElementTree as xml
    from src.tfg_phase0.crs import wgs84_to_epsg25830

    if not 0 < len(datos) <= 1_000_000:
        raise ValueError("Tamaño fuera del perfil KML")
    texto = datos.decode("utf-8-sig")
    if "<!DOCTYPE" in texto.upper() or "<!ENTITY" in texto.upper() or "\0" in texto:
        raise ValueError("Declaración no permitida")
    try:
        documento = xml.fromstring(texto)
    except xml.ParseError as error:
        raise ValueError("Inventario KML ilegible") from error
    marcas = documento.findall(".//{*}Placemark")
    if not 1 <= len(marcas) <= 2000:
        raise ValueError("Inventario vacío o fuera del perfil")
    puntos = set()
    for marca in marcas:
        fila, = marca.findall("./{*}Point/{*}coordinates")
        campos = (fila.text or "").strip().split(",")
        if len(campos) not in (2,3) or any(len(c.strip().split()) != 1 for c in campos):
            raise ValueError("Posición KML ambigua")
        lon, lat, *_ = (magnitud(c.strip()) for c in campos)
        if not (-4 < lon < -3 and 40 < lat < 41):
            raise ValueError("Grados o ejes incompatibles con Madrid")
        puntos.add(wgs84_to_epsg25830(float(lat), float(lon)))
    resumen = {}
    for nombre, zona in regiones.items():
        dentro = sum(situar((*p, 0), zona) == "interiores" for p in puntos)
        robustos = [(*p, 25) for p in puntos if situar((*p, 25), zona) == "interiores"]
        # Comparar cada par una vez. Un trío admisible es un triángulo
        # de esta relación, sin importar la asignación de banda.
        vecinos = [set() for _ in robustos]
        for j, b in enumerate(robustos):
            for i in range(j):
                if comparar(robustos[i], b) == "separados":
                    vecinos[i].add(j)
        trios = sum(len(grupo & vecinos[j]) for grupo in vecinos for j in grupo)
        resumen[nombre] = dict(nominales=dentro, con_margen_25_m=len(robustos), trios_separados=trios)
    return dict(sha256=sha256(datos).hexdigest(), registros=len(marcas), posiciones=len(puntos),
                regiones=resumen, acredita_camaras=False, verifica_otras_particiones=False)



def calcular(entrada, referencias=None, *, regiones=None):
    tabla = csv.DictReader(entrada, strict=True)
    campos = tabla.fieldnames or []
    if len(campos) != len(set(campos)) or not {"region", "banda", "palabras", *CAMPOS} <= set(campos):
        raise ValueError
    faltan = set(product(("Centro", "Retiro"), BANDAS))
    puntos = []
    cobertura = Counter(interiores=0, exteriores=0, borde_incierto=0)
    for fila in tabla:
        clave = fila["region"], fila["banda"]
        if (None in fila or None in fila.values() or clave not in faltan
                or fila["palabras"] != BANDAS[fila["banda"]]):
            raise ValueError
        faltan.remove(clave)
        punto = posicion(fila)
        if punto is not None:
            puntos.append(punto)
            if regiones is not None:
                cobertura[situar(punto, regiones[clave[0]])] += 1
    if faltan:
        raise ValueError
    pares = Counter(comparar(a, b) for a, b in combinations(puntos, 2))
    resumen = dict(posiciones_declaradas=len(puntos), sin_datos=15-pares.total(),
                   separados=pares["separados"], conflictos=pares["conflictos"],
                   indeterminados=pares["indeterminados"], acredita_camaras=False,
                   verifica_otras_particiones=False)
    if regiones is not None:
        resumen["cobertura_catalogo"] = dict(cobertura, sin_medicion=6-len(puntos))
    if referencias is not None:
        resumen["cruce_reservado"] = cruce(puntos, referencias)
    return resumen


def filas_registro(datos, tipo):
    tabla = csv.DictReader(io.StringIO(datos.decode("utf-8-sig"), newline=""), strict=True)
    campos = tabla.fieldnames or []
    comunes = ("id_opaco", "foto_sha256", "fecha_con_zona", *REGISTROS[tipo])
    if len(campos) != len(set(campos)) or not set(comunes) <= set(campos):
        raise ValueError
    vistos = set()
    for fila in tabla:
        if None in fila or None in fila.values() or any(not fila[k].strip() for k in comunes):
            raise ValueError
        codigo = fila["id_opaco"].strip()
        if codigo in vistos or len(vistos) == 6:
            raise ValueError
        vistos.add(codigo)
        yield codigo, fila, comunes
    if len(vistos) != 6:
        raise ValueError


def incorporar_registros(entrada, originales):
    """Evita transcribir los dos registros. Solo combina datos en memoria y conserva cada original."""
    tabla = csv.DictReader(entrada, strict=True)
    campos = tabla.fieldnames or []
    claves = ("id_opaco", "foto_sha256", "fecha_con_zona")
    necesarios = {*claves, *REGISTROS, *REGISTROS["lecturas_sha256"], *REGISTROS["control_reservado_sha256"]}
    if len(campos) != len(set(campos)) or not necesarios <= set(campos) or originales.keys() != REGISTROS.keys():
        raise ValueError
    tomas = {}
    for fila in tabla:
        if None in fila or None in fila.values() or any(not fila[k].strip() for k in claves):
            raise ValueError
        codigo = fila["id_opaco"].strip()
        if codigo in tomas or len(tomas) == 6:
            raise ValueError
        tomas[codigo] = fila
    for tipo, datos in originales.items():
        if len(datos) > 1_000_000:
            raise ValueError
        sello = sha256(datos).hexdigest()
        for codigo, fila, comunes in filas_registro(datos, tipo):
            if codigo not in tomas:
                raise ValueError
            toma = tomas[codigo]
            for nombre in (*comunes, tipo):
                valor = sello if nombre == tipo else fila[nombre].strip()
                if toma[nombre].strip() and toma[nombre].strip() != valor:
                    raise ValueError
                toma[nombre] = valor
    salida = io.StringIO(newline="")
    escritor = csv.DictWriter(salida, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(tomas.values())
    salida.seek(0)
    return salida


def huellas_extractos(datos, tipo, tomas):
    """Vincula cada fila al original íntegro. Las claves y los extractos quedan en custodia."""
    sello = sha256(datos).hexdigest()
    huellas = {}
    for codigo, fila, comunes in filas_registro(datos, tipo):
        if codigo not in tomas:
            raise ValueError
        toma = tomas[codigo]
        if (toma[tipo].strip() != sello
                or any(not fila[k].strip() or fila[k].strip() != toma[k].strip() for k in comunes)):
            raise ValueError
        extracto = json.dumps([tipo, sello, fila], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        huellas[codigo] = sha256(extracto.encode()).hexdigest()
    if huellas.keys() != tomas.keys() or len(huellas) != 6:
        raise ValueError
    return huellas


def contrastar_activos(archivos, esperados, *, registros=None, tomas=None):
    """Solo abre los archivos designados por custodia. No recorre el directorio."""
    from hashlib import file_digest
    import os
    from pathlib import Path
    import stat

    hallados = set()
    extractos = []
    for nombre in archivos:
        ruta = Path(nombre.rstrip("\r\n"))
        if (len(hallados) >= len(esperados) or ruta.resolve(strict=True) != ruta.absolute()
                or not stat.S_ISREG(ruta.lstat().st_mode)):
            raise ValueError
        with os.fdopen(os.open(ruta, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
            previa = os.fstat(stream.fileno())
            if not stat.S_ISREG(previa.st_mode) or not previa.st_size:
                raise ValueError
            sello = file_digest(stream, "sha256").hexdigest()
            if registros and sello in registros:
                stream.seek(0)
                datos = stream.read(1_000_001)
                if len(datos) > 1_000_000 or sha256(datos).hexdigest() != sello:
                    raise ValueError
                extractos.extend(huellas_extractos(datos, registros[sello], tomas).values())
            final = os.fstat(stream.fileno())
            if (sello in hallados or sello not in esperados or previa.st_size != final.st_size
                    or previa.st_mtime_ns != final.st_mtime_ns or not os.path.samestat(final, ruta.lstat())):
                raise ValueError
            hallados.add(sello)
    resultado = dict(cotejados=len(hallados), faltan=len(esperados - hallados))
    if registros:
        resultado["extractos_cotejados"] = len(extractos)
        if len(extractos) == 12:
            resultado["extractos_sha256"] = sha256("".join(sorted(extractos)).encode()).hexdigest()
    return resultado


def recepcion(entrada, referencias=None, archivos=None, *, regiones=None, conjuntos=False):
    """Comprueba la hoja digital en custodia, sin emitir dictámenes de independencia."""
    import re
    from datetime import datetime

    contenido = entrada.read(256001)
    if len(contenido) > 256000:
        raise ValueError
    geometria = calcular(io.StringIO(contenido), referencias, regiones=regiones)
    tabla = csv.DictReader(io.StringIO(contenido), strict=True)
    sellos = ("foto_sha256", "lecturas_sha256", "control_reservado_sha256", "exclusiones_SHA256")
    trazas = ("id_opaco", "metodo", "fuente_autor_permiso", "fecha_con_zona", "justificacion_cota",
              "revisor_independiente", "cotejo_y_discrepancia", "particiones_contrastadas")
    if not set((*sellos, *trazas)) <= set(tabla.fieldnames or ()):
        raise ValueError
    vistos = set()
    evidencias = set()
    exclusiones = set()
    registros = {}
    tomas = {}
    completas = 0
    for fila in tabla:
        for clave in sellos:
            valor = fila[clave].strip()
            if valor and not re.fullmatch("[a-f0-9]{64}", valor):
                raise ValueError
            # Una política de exclusión puede cubrir el lote. El ajuste y el control son distintos.
            if valor:
                evidencias.add(valor)
                if clave == "exclusiones_SHA256":
                    exclusiones.add(valor)
            if valor and clave != "exclusiones_SHA256":
                if conjuntos and clave in REGISTROS:
                    if registros.setdefault(valor, clave) != clave:
                        raise ValueError
                    continue
                if valor in vistos:
                    raise ValueError
                vistos.add(valor)
        identificador = fila["id_opaco"].strip()
        if identificador:
            if ("id", identificador) in vistos:
                raise ValueError
            vistos.add(("id", identificador))
            tomas[identificador] = fila
        fecha = fila["fecha_con_zona"].strip()
        if fecha and datetime.fromisoformat(fecha).utcoffset() is None:
            raise ValueError
        completas += all(fila[k].strip() for k in (*CAMPOS, *sellos, *trazas))
    if exclusiones & vistos:
        raise ValueError
    if conjuntos and (archivos is None or completas != 6 or len(registros) != 2
                      or registros.keys() & (vistos | exclusiones)):
        raise ValueError
    externo = geometria.get("cruce_reservado")
    compatible = externo is None or externo["separados"] == 6 * externo["referencias"]
    if regiones is not None:
        # Si todo el disco queda fuera de su región, el expediente es
        # incompatible incluso antes de la revisión. El borde exige cotejo.
        compatible = compatible and geometria["cobertura_catalogo"]["exteriores"] == 0
    if archivos is not None:
        geometria["archivos"] = contrastar_activos(archivos, evidencias, registros=registros, tomas=tomas)
        compatible = compatible and geometria["archivos"]["faltan"] == 0
    return dict(**geometria, trazas_completas=completas,
                listo_para_cotejo=completas == 6 and geometria["separados"] == 15 and compatible,
                autentica_firmas=False, ratifica_independencia=False)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recepcion", action="store_true", help="Cotejar también las trazas de las seis tomas")
    parser.add_argument("--referencias", help="CSV reservado de control con solo las cuatro columnas geométricas")
    parser.add_argument("--archivos", help="Lista privada de rutas locales, una por línea, para cotejar las huellas")
    parser.add_argument("--registros-conjuntos", action="store_true",
                        help="Contrastar dos CSV originales de seis filas, uno de lecturas y otro de control")
    parser.add_argument("--incorporar-csv", nargs=2, metavar=("LECTURAS", "CONTROL"),
                        help="Completar en memoria campos vacíos con los dos originales de la lista privada")
    parser.add_argument("--cobertura", action="store_true", help="Comparar también el radio con el catálogo de Madrid")
    parser.add_argument("--inventario-kml", action="store_true", help="Criba aislada de posiciones públicas por stdin")
    args = parser.parse_args()
    if args.incorporar_csv and not args.registros_conjuntos:
        parser.error("--incorporar-csv requiere --registros-conjuntos")
    if args.registros_conjuntos and not (args.recepcion and args.archivos):
        parser.error("--registros-conjuntos requiere --recepcion y --archivos")
    if args.inventario_kml:
        from pathlib import Path
        if args.recepcion or args.referencias or args.archivos or args.cobertura:
            parser.error("El inventario público se procesa por separado")
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
        try:
            print(json.dumps(contrastar_inventario(sys.stdin.buffer.read(1_000_001), cobertura_madrid())))
        except (ValueError, InvalidOperation, OSError):
            sys.exit("Comprobar el inventario KML y los manifiestos regionales")
        sys.exit(0)
    if args.archivos and not args.recepcion:
        parser.error("--archivos requiere --recepcion")
    from contextlib import ExitStack
    try:
        with ExitStack() as pila:
            def abrir(ruta):
                return pila.enter_context(open(ruta, encoding="utf-8", newline="")) if ruta else None

            control = abrir(args.referencias)
            regiones = cobertura_madrid() if args.cobertura else None
            hoja, lista = sys.stdin, abrir(args.archivos)
            if args.incorporar_csv:
                from pathlib import Path
                import stat

                nombres = lista.read(256001)
                if len(nombres) > 256000:
                    raise ValueError
                lista = io.StringIO(nombres)
                originales = {}
                for tipo, nombre in zip(REGISTROS, args.incorporar_csv, strict=True):
                    ruta = Path(nombre)
                    if (nombre not in nombres.splitlines() or ruta.resolve(strict=True) != ruta.absolute()
                            or not stat.S_ISREG(ruta.lstat().st_mode)):
                        raise ValueError
                    with ruta.open("rb") as stream:
                        originales[tipo] = stream.read(1_000_001)
                hoja = incorporar_registros(hoja, originales)
            resultado = (recepcion(hoja, control, lista, regiones=regiones,
                                   conjuntos=args.registros_conjuntos) if args.recepcion
                         else calcular(sys.stdin, control, regiones=regiones))
        print(json.dumps(resultado))
    except (csv.Error, ValueError, InvalidOperation, OSError):
        sys.exit("Comprobar seis estratos, columnas, EPSG:25830 y radios positivos de hasta 25 m. Revisar también las trazas si se solicitó la recepción.")
