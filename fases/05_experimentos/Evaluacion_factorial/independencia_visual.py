"""Criba local de las vistas compartidas por DQ y VLM. Nunca consulta rankings ni la red."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import dist, isfinite
import re
from urllib.parse import unquote

from PIL import Image, ImageOps

from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.factorial_observer import read_observer_json
from src.tfg_phase0.private_photo_exclusion import HEX64, MAX_DISTANCE, photo_fingerprints

GOOGLE = re.compile(r"street[\s_-]*view|(?:maps\.google\.|google\.[\w.]+/maps|maps\.app\.goo\.gl|"
                    r"goo\.gl/maps|googleusercontent\.com)|google\s*maps|\bgsv\b", re.I)
IDENTIDAD = re.compile(r"\b(?:pkey|image_id|mapillary)\s*[:=#]?\s*(\d+)\b", re.I)
SERIE = re.compile(r"\b(?:sequence_id|secuencia|sequence)\s*[:=]\s*([\w-]+)", re.I)


def procedencia(texto):
    texto = unquote(texto or "")
    ids, series = set(IDENTIDAD.findall(texto)), set(SERIE.findall(texto))
    incidencias = set()
    if GOOGLE.search(texto):
        incidencias.add("fuente_google_excluida")
    if "mapillary" in texto.casefold() or ids or series:
        if len(ids) != 1:
            incidencias.add("mapillary_revisar_id")
        if len(series) != 1:
            incidencias.add("mapillary_revisar_secuencia")
    return ids, series, incidencias


@dataclass(frozen=True)
class Vista:
    sello: str
    pixeles: str
    huellas: frozenset
    ids: frozenset
    series: frozenset
    xy: tuple | None


def vista(raw, ids=(), series=(), xy=None):
    with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as im:
        if im.width * im.height > 60_000_000 or getattr(im, "n_frames", 1) != 1:
            raise ValueError("Revisar imagen")
        with ImageOps.exif_transpose(im).convert("RGB") as rgb:
            pixels = sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
    marcas = frozenset(int(h, 16) for h in photo_fingerprints(raw))
    return Vista(sha256(raw).hexdigest(), pixels, marcas, frozenset(ids), frozenset(series), xy)


def coincidencias(a, b):
    avisos = set()
    if a.ids & b.ids:
        avisos.add("mismo_id")
    if a.series & b.series:
        avisos.add("misma_secuencia")
    if a.sello == b.sello or a.pixeles == b.pixeles:
        avisos.add("misma_foto")
    if any((u ^ v).bit_count() <= MAX_DISTANCE for u in a.huellas for v in b.huellas):
        avisos.add("similitud_visual")
    return avisos


def revisar_galeria(foto, galeria, radio):
    alertas = set()
    for otra in galeria:
        alertas.update(coincidencias(foto, otra))
        # La proximidad sirve para priorizar la inspección de paralaje, nunca para
        # decidir si una vista o un candidato debe entrar en el ranking.
        if foto.xy is not None and dist(foto.xy, otra.xy) <= 25 + radio:
            alertas.add("revisar_perspectiva")
    return alertas


def galeria(indice, objetos, sello, *, exclusion=None):
    """El índice de campaña debe estar ligado a la misma exclusión que los originales."""
    raw = indice.read_bytes()
    if sha256(raw).hexdigest() != sello:
        raise ValueError("Galería divergente")
    datos = read_observer_json(raw)
    contratos = {"campaign-local-photo-pool/v1"}
    if exclusion is None:
        contratos.add("development-local-photo-pool/v1")
    if (datos["contract"] not in contratos or datos["network"] is not False
            or datos["exact_and_perceptual_recheck_passed"] is not True
            or not datos["photos"] or exclusion is not None and datos["exclusion_sha256"] != exclusion):
        raise ValueError("Inventario visual incompleto")
    fotos, usados, identificadores = [], set(), set()
    objetos = objetos.absolute()
    for fila in datos["photos"]:
        meta, h = fila["metadata"], fila["sha256"]
        clave, secuencia = meta["image_id"], meta["sequence_id"]
        lat, lon = meta["latitude"], meta["longitude"]
        if (not HEX64.fullmatch(h) or h in usados or clave in identificadores
                or meta["source"] != "mapillary" or not re.fullmatch(r"[0-9]+", clave)
                or clave != fila["image_id"] or not isinstance(secuencia, str) or not secuencia.strip()
                or not all(type(v) in (float, int) and isfinite(v) for v in (lat, lon))
                or not (-90 <= lat <= 90 and -180 <= lon <= 180)):
            raise ValueError("Identidad incompleta o repetida en la galería")
        archivo = objetos / h
        if (archivo.resolve(strict=True) != archivo or not archivo.is_file()
                or not 0 < archivo.stat().st_size == fila["size_bytes"] <= 24 * 1024**2):
            raise ValueError("Objeto de galería inválido")
        contenido = archivo.read_bytes()
        if sha256(contenido).hexdigest() != h:
            raise ValueError("Objeto de galería alterado")
        fotos.append(vista(contenido, [clave], [secuencia], wgs84_to_epsg25830(lat, lon)))
        usados.add(h)
        identificadores.add(clave)
    return fotos
