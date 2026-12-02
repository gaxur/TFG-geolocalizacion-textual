# DQ-DEV.6.70: auditoría equirectangular y perspectivas H37

## Resultado

```text
H37_EQUIRECTANGULAR_CONFIRMED
EIGHT_RECTILINEAR_PERSPECTIVES_GENERATED_PENDING_HUMAN_REVIEW
```

Ambas fotografías H37 están confirmadas como panorámicas equirectangulares por
metadatos Mapillary locales. La relación 2:1 solo se usa como evidencia
corroborante. Se generaron cuatro perspectivas rectilíneas por imagen mediante
proyección esférica CPU reproducible.

No se ejecutó GPU ni Qwen.

## Originales

| Vista | Formato | Resolución caché | SHA-256 |
|---|---|---:|---|
| VIEW-A | JPEG/JFIF 1.01 progressive RGB | 1024×512 | `f4b126b1...1862` |
| VIEW-B | JPEG/JFIF 1.01 progressive RGB | 1024×512 | `8f68c788...eae7` |

Pillow no encuentra entradas EXIF en ninguna. Los JPEG contienen JFIF y un bloque
Photoshop/FBMD, pero no XMP/EXIF de proyección recuperable.

## Evidencia de proyección

El inventario Mapillary local, SHA
`366e5d93a27348b168fbe8983d1d4eb2ff1c7bdfbe39a0dc463cbe782dabf626`, registra
para ambas:

```text
camera_type = equirectangular
source width = 5660
source height = 2830
```

Los metadatos de caché registran `downloaded_resolution=[1024,512]`. La cadena de
adquisición usa `thumb_1024_url` y conserva bytes sin edición de contenido del TFG.

Clasificación:

```text
A_EQUIRECTANGULAR_360_CONFIRMED
```

Fundamento principal: `camera_type=equirectangular` del proveedor. Las relaciones
2:1 fuente/caché son coherentes, pero no bastarían solas.

## Proyección geométrica

Módulo:

`research/equirectangular_projection_v1.py`

Algoritmo:

1. cada píxel de salida define un rayo en cámara pinhole;
2. se normaliza el rayo y se aplican yaw/pitch/roll;
3. se convierte a longitud/latitud esférica;
4. se mapea a la equirectangular;
5. se interpola bilinealmente;
6. eje horizontal periódico y eje vertical clamp.

No son recortes rectangulares.

Parámetros:

```text
yaw = 0, 90, 180, 270 grados
pitch = 0
roll = 0
FOV horizontal = 90 grados
salida = 1024×1024
interpolación = bilinear_horizontal_wrap_vertical_clamp
pixel-center sampling = true
```

## Artefactos

Raíz:

`/tmp/opencode/dq-dev670-h37-perspectives-v1/`

Hashes derivados:

| Vista | Yaw | SHA-256 |
|---|---:|---|
| A | 0 | `882c4d2b...bbf8` |
| A | 90 | `0e51d10c...1488` |
| A | 180 | `26431464...c2e8` |
| A | 270 | `46b77144...0d37` |
| B | 0 | `ca745c91...dcfb` |
| B | 90 | `80cc5907...a37d` |
| B | 180 | `c9167f07...6b02` |
| B | 270 | `49556b79...3f02` |

Los originales copiados conservan exactamente sus hashes. Manifest:

`cf86ffeda8dc1c388b8b5148bbfa4e84e422fe3017cb9a3913bad101d8aa39d3`.

## Interfaz complementaria

Ruta:

`/tmp/opencode/dq-dev670-h37-perspectives-v1/blind/perspective-review.html`

Comando:

```bash
python -m http.server 8770 \
  --bind 127.0.0.1 \
  --directory /tmp/opencode/dq-dev670-h37-perspectives-v1/blind
```

Abrir:

`http://127.0.0.1:8770/perspective-review.html`

Permite seleccionar yaw independientemente para A/B, comparar original/rectilínea,
ampliar, valorar distorsión, detalle, pérdida de contexto y comparabilidad. No
promociona orientaciones automáticamente ni modifica la revisión H37 original.

## Implicaciones para DialogueVPR

Ventajas posibles, no demostradas:

- geometría pinhole más habitual para VLM;
- edificios/calles con menos deformación equirectangular;
- más píxeles útiles por dirección;
- referentes locales potencialmente más claros.

Riesgos:

- cada perspectiva pierde 270° de contexto horizontal;
- elegir yaw puede sesgar la comparación;
- yaws iguales no garantizan orientación geográfica equivalente entre cámaras;
- cuatro vistas de una misma panorámica no son cuatro observaciones independientes;
- thumbnail 1024×512 limita detalle original;
- rectificación no demuestra mejora en pregunta o geolocalización.

## Experimento futuro propuesto

Comparación pareada:

- A: dos panorámicas originales;
- B: perspectivas rectilíneas seleccionadas por regla predeclarada/revisión ciega.

Constantes:

- Qwen3-VL-8B y revisión;
- prompt/contrato/validadores;
- candidatos;
- máximo de imágenes y presupuesto visual equivalente;
- cero GT para seleccionar yaw.

Debe informarse cobertura, contexto perdido y número de vistas. Los resultados
históricos originales se reutilizan cuando sean compatibles; no se repiten por
defecto.

## Pruebas CPU

- hashes originales;
- clasificación provider-specific;
- fail-closed si camera_type cambia;
- orientación central por yaw;
- continuidad horizontal;
- salida 1024×1024;
- reproducibilidad;
- 8 hashes/provenance;
- blinding/lineage separado;
- JS parse;
- HTTP HTML + originales + 8 derivados.

Resultado relacionado: `14 passed`.

## Próximo paso

Realizar revisión humana en la interfaz complementaria. Solo si mejora detalle y
comparabilidad sin pérdida crítica de contexto debe prepararse el experimento GPU
pareado bajo autorización independiente.
