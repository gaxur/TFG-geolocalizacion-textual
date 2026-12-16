"""Publica seis fichas sin datos de custodia a partir de las 21 filas del protocolo."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import check_calibration_receipts as check
else:
    import check_calibration_receipts as check

HERE=Path(__file__).resolve().parent
NAMES={
    "incertidumbre_horizontal_m":"Incertidumbre horizontal (m)",
    "rms_px":"RMS del ajuste (px)",
    "residuo_px":"Residuo de la cúpula (px)",
    "residuo_remate_px":"Residuo del remate (px)",
    "residuo_angular_grados":"Residuo del pilar (°)",
    "distancia_marco_m":"Distancia al marco (m)",
    "incertidumbre_distancia_m":"Incertidumbre de distancia (m)",
    "distancia_plaza24_m":"Distancia a plaza 24 (m)",
    "radio_plaza24_m":"Radio de plaza 24 (m)",
}
CHECKS={3:"Borde",4:"Cúpula",8:"Remate",9:"Portal y rejilla",12:"Control exterior al ajuste",
        15:"Pilar norte",18:"Tronco",21:"Surtidor"}
FOCUS=("Confirmar M2 y el segundo apoyo transversal.", "Identificar el zócalo y medir la cruz con el mismo cero.",
       "Localizar una fuente histórica anterior a la reforma.", "Resolver el intervalo de 25 m antes de cerrar la pose.",
       "Comprobar primero la separación respecto a plaza 24.", "Repetir el encuadre y distinguir el surtidor.")

def source_rows():
    lines=(HERE/'README.md').read_text().splitlines()
    rows={}
    for line in lines:
        if not re.match(r'^\| \d+ · ', line):
            continue
        place,action,precision,route=map(str.strip,line.strip('|').split('|'))
        n,name=place.split(' · ')
        if int(n) in rows:raise ValueError('Número duplicado')
        rows[int(n)]=(name,action,precision,route)
    if set(rows)!=set(range(1,22)) or set(CHECKS)!=check.RESERVED:
        raise ValueError('Ha cambiado el alcance de las calibraciones')
    return rows

def measure(n, field):
    return (f'<label>{escape(NAMES[field])}<input id="f{n}-{field}" data-row="{n}" data-key="{field}" '
            'autocomplete="off" type="text" inputmode="decimal" maxlength="24"></label>')

def render():
    rows=source_rows()
    link,main=[],[]
    for i,((name,numbers),focus) in enumerate(zip(check.GROUPS,FOCUS,strict=True),start=1):
        region='Centro' if i<=3 else 'Retiro'
        link.append(f'<a href="#c{i}">{i:02} · {escape(name)}</a>')
        main.append(f'<section id="c{i}" data-case="{i}"><header><b>{region} / Calibración</b>'
                    f'<span>Ficha {i:02} de 06</span></header><h2>{escape(name)}</h2><p>{escape(focus)}</p>'
                    f'<div class="measures">{measure(0-i,"incertidumbre_horizontal_m")}<output></output></div>')
        for n in numbers:
            owner,action,precision,route=rows[n]
            if owner!=name:raise ValueError(f'Lugar divergente en la fila {n}')
            kind,detail=route.split('. ',1)
            role=f'<span class="reserve">Fuera del ajuste · {escape(CHECKS[n])}</span>' if n in CHECKS else ''
            main.append(f'<article data-n="{n}"><div class="route"><strong>{n:02}</strong>{escape(kind)}{role}</div>'
                        f'<h3>{escape(action)}</h3><p>{escape(precision)}</p><p class="note">{escape(detail)}</p>')
            if n in check.MEASUREMENTS:
                inputs=''.join(measure(n,k) for k in check.MEASUREMENTS[n])
                main.append(f'<div class="measures">{inputs}<output></output></div>')
            main.append('<div class="blank">Referencia de la lectura y del cotejo</div></article>')
        main.append('<footer>Entregar en custodia los originales fechados, lecturas, marcas, incertidumbres y fuentes. '
                    'Registrar por separado los apoyos y los controles reservados. Esta hoja no acredita la calibración.</footer></section>')
    raw=(HERE/'calibration_cards.template.html').read_text()
    table_sha=sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    for tag,value in {'NAV':''.join(link),'CARDS':''.join(main),'TABLE':table_sha,
                      'MAXIMA':json.dumps({k:v[1] for k,v in check.MAXIMUM.items()}),
                      'SHEET':json.dumps(check.template(),ensure_ascii=False)}.items():
        if raw.count('@'+tag+'@')!=1: raise ValueError(tag)
        raw=raw.replace('@'+tag+'@',value)
    return raw

if __name__=='__main__':
    sys.stdout.write(render())
