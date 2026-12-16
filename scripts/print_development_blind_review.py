"""Cuaderno privado de desarrollo del 13/12. Conserva fichas, orden y JPEG.

Ejecutar con /usr/bin/python3 en el repositorio de origen. Sin navegador,
red, valores iniciales, correcciones, enlaces de envío ni copia de dictámenes.
"""
import base64
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

BASE = Path(__file__).resolve().parents[1] / ".runtime/mvp-general-development"
SOURCE = BASE / "ventana-1400-1312"
MANIFEST = {
    "cuaderno_ciego.py": "8ad7e76114af20ef1c24bcfc06fbd403da25f08451e91434ef62706b9fea3e10",
    "cuaderno.json": "a77981192643194160a2edfdeb32d99a9c66089be2bd302a5f13dc1a2758c725",
    "paneles-reducidos.json": "5e25f7da7f4eb0e6d34d716dc7eadb193e3187a8be0bfa1231b3fc79498f48d7",
    "archivo.json": "761db110dc19714a8cd6174ae1558f84ba4cc54227dde9c09d214cbd10b293f2",
}
W, H = A4
M = 36
BODY = W - 2*M
INK, TEAL, MUTED, PALE = map(HexColor, ("#132C43", "#006A66", "#40596C", "#EDF6F4"))


def cards():
    if not __debug__:
        raise RuntimeError("La verificación de procedencia requiere aserciones activas")
    for name, seal in MANIFEST.items():
        path = SOURCE / name
        assert path.resolve(strict=True) == path and sha256(path.read_bytes()).hexdigest() == seal
    source = str(SOURCE / "cuaderno_ciego.py")
    # El generador anterior verifica prefijos, ranuras, tamaños y huellas.
    with open(os.devnull, "w") as sink, redirect_stdout(sink), patch.object(sys, "argv", [source, "--papel"]):
        deck = runpy.run_path(source)["cards"]
    index = json.loads((SOURCE / "cuaderno.json").read_bytes())["forms"]
    assert sorted(deck) == [r["sha256"] for r in index] and len(deck) == 9
    for row in index:
        prompt, encoded = deck[row["sha256"]]
        assert len(encoded) == row["count"] and row["decision"] is row["reason"] is None
        images = [base64.b64decode(v, validate=True) for v in encoded]
        for data, seal in zip(images, prompt["pictures"], strict=True):
            assert sha256(data).hexdigest() == seal
            with Image.open(BytesIO(data)) as photo:
                assert photo.format == "JPEG" and not photo.getexif().get(34853)
                photo.load()
        yield row["code"], prompt, images


def page(c, number, code, prompt, images):
    def text(x, top, value, size=10, color=INK, face="Regular", width=BODY):
        assert pdfmetrics.stringWidth(value, face, size) <= width, value
        c.setFillColor(color)
        c.setFont(face, size)
        c.drawString(x, H-top, value)

    def wrap(value, top, size=10, face="Regular", inset=0):
        line = ""
        for word in value.split():
            test = (line + " " + word).strip()
            if pdfmetrics.stringWidth(test, face, size) > BODY-2*inset:
                text(M+inset, top, line, size, face=face)
                line = word
                top += size+4
            else:
                line = test
        text(M+inset, top, line, size, face=face, width=BODY-2*inset)
        return top+size+4

    def options(top, name, label, values):
        text(M, top, label, 10, face="Bold")
        for x, val, caption in values:
            c.acroForm.radio(name=code+"_"+name, value=val, tooltip=label+" / "+caption,
                             x=x, y=H-top-2, size=11, selected=False, fieldFlags="radio",
                             borderColor=MUTED, fillColor=white, textColor=TEAL)
            text(x+16, top, caption, 9.5)

    c.bookmarkPage(code)
    c.addOutlineEntry("Ficha %02d   /   %s" % (number, code), code)
    text(M, 42, "Revisión de preguntas de exterior", 17, face="Bold")
    text(449, 41, f"FICHA   {number:02}  /  09", 10, TEAL, "Bold")
    c.setStrokeColor(TEAL)
    c.line(M, H-55, W-M, H-55)
    text(M, 75, "DESCRIPCIÓN ORIGINAL", 9, TEAL, "Bold")
    top = wrap(prompt["description"], 93)
    text(M, top+8, "HISTORIAL DISPONIBLE", 9, TEAL, "Bold")
    top += 26
    for turn in prompt["before"]:
        top = wrap(turn["question"]+"   ·   "+turn["answer"], top, 9.5)
    if not prompt["before"]:
        top = wrap("Sin turnos anteriores.", top, 9.5)
    for older in prompt["earlier"]:
        top = wrap("Formulación anterior sin respuesta   ·   "+older, top, 9.5)
    assert top <= 219
    c.setFillColor(PALE)
    c.roundRect(M, H-277, BODY, 57, 6, stroke=0, fill=1)
    text(M+12, 237, "PREGUNTA QUE DEBES VALORAR", 8.5, TEAL, "Bold")
    assert wrap(prompt["question"], 255, 12, "Bold", 12) <= 291
    text(M, 298, "VISTAS DE CANDIDATOS", 9, TEAL, "Bold")
    text(M, 314, "Pueden mostrar otros lugares. Amplía la página para consultar cada detalle.", 9, MUTED)
    cols = 3
    rows = (len(images)+cols-1)//cols
    step = min(136, 270/rows)
    for i, raw in enumerate(images):
        image = ImageReader(BytesIO(raw))
        iw, ih = image.getSize()
        cell = (BODY+6)/cols
        x, y = M+(i%cols)*cell, 325+(i//cols)*step
        scale = min((cell-6)/iw, (step-16)/ih)
        w, h = iw*scale, ih*scale
        c.setFillColor(HexColor("#F1F4F6"))
        c.rect(x, H-y-step+15, cell-6, step-15, stroke=0, fill=1)
        c.drawImage(image, x+(cell-6-w)/2, H-y-(step-15+h)/2, w, h)
        text(x, y+step-4, f"Vista {i+1}", 8, MUTED)
    text(M, 614, "Tu valoración", 13, face="Bold")
    text(M, 632, "¿Es clara, identifica el referente y pide un dato pendiente sin introducir supuestos?", 9.5)
    text(M, 646, "Valora la visibilidad y si distinguiría candidatos. Una abstención por sí sola no la invalida.", 9.5)
    options(671, "admision", "Admisión", [(155,"si","Sí"),(222,"no","No"),(301,"duda","Evidencia insuficiente")])
    options(695, "utilidad", "Utilidad prevista", [(155,"alta","Alta"),(222,"media","Media"),(301,"baja","Baja"),(370,"duda","Indeterminada")])
    text(M, 718, "Motivo y evidencia", 10, face="Bold")
    text(158, 718, "Puedes citar el turno o el número de vista.", 9, MUTED)
    c.acroForm.textfield(name=code+"_motivo", tooltip="Motivo y evidencia", fieldFlags="multiline",
                         fontSize=10, textColor=INK, borderColor=MUTED, fillColor=white, maxlen=320,
                         x=M, y=H-782, width=BODY, height=55, borderWidth=0.6)
    text(M, 806, "Revisión privada   /   Mapillary · CC BY-SA 4.0   /   Procedencia en el archivo local", 8, MUTED)
    text(479, 806, code, 8, TEAL, "Bold")
    c.showPage()


def main():
    os.umask(0o077)
    for name, suffix in (("Regular", ""), ("Bold", "-Bold")):
        path = Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans"+suffix+".ttf")
        pdfmetrics.registerFont(TTFont(name, str(path)))
    stream = BytesIO()
    c = Canvas(stream, pagesize=A4, invariant=True, pageCompression=1)
    c.setAuthor("TFG")
    c.setTitle("Revisión privada de preguntas de exterior")
    total = 0
    for i, (code, prompt, images) in enumerate(cards(), 1):
        page(c, i, code, prompt, images)
        total += len(images)
    c.save()
    assert total == 46
    dest = BASE / "disponibilidad-1312"
    dest.mkdir(mode=0o700, exist_ok=True)
    target = dest / "Revision-ciega.pdf"
    data = stream.getvalue()
    if target.exists():
        if target.is_symlink() or target.read_bytes() != data:
            raise ValueError("Se conserva la copia existente. No sobrescribir una valoración.")
    else:
        with target.open("xb") as f:
            f.write(data)
    print(json.dumps(dict(forms=i, references=total, sha256=sha256(data).hexdigest(), adjudications=0)))


if __name__ == "__main__":
    main()
