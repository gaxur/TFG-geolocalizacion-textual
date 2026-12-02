# D114.7: preparación de revisión causal humana

## 1. Estado

La interfaz ciega para los 26 casos diagnósticos D114.6 está preparada y
validada. No existe todavía una revisión humana exportada.

```text
FROZEN_CASES_VERIFIED_26_OF_26
BLIND_DELIVERY_READY
BROWSER_VALIDATED
HUMAN_REVIEW_PENDING
GPU_NOT_EXECUTED
```

## 2. Conjunto congelado

Los grupos D114.6 son disjuntos:

| Grupo | Conteo |
|---|---:|
| Falsos rechazos | 13 |
| Abstenciones | 6 |
| Negativas humanas | 7 |
| Solapamientos | 0 |
| Total SHA únicos | 26 |

Origen:

```text
/tmp/opencode/d1146-individual-error-table-v1/errors.json
SHA-256 c5194f0edd4c858692d0b41cb24398ba154918bc6e9fe011aca0b28cd496ca78
```

Los bytes proceden exclusivamente de las fixtures congeladas D114.2 y D114.5.
Cada copia se verificó por SHA y tamaño. No se regeneró la selección.

## 3. Ceguera

La carpeta humana usa 26 aliases `RXXXXXXXXXXXX` y un orden HMAC reproducible.
No contiene:

- SHA de imágenes;
- ledger alias–SHA;
- grupo de origen;
- predicción Qwen;
- PASS/FAIL/ABSTAIN;
- etiqueta humana anterior;
- candidatos, rankings, coordenadas o GT;
- hipótesis por fotografía.

Fixture ciega:

```text
d1147-blind-fixture-sha256-6e7a649c6a3db21049eaabf8ccaafabf1dc03625b0ff3fbab482c5e45b9e3ea7
```

El ledger custodial queda separado:

```text
/tmp/opencode/d1147-human-review-custodial-v1/ledger.json
SHA-256 b67f16d69f3eeae3e8a4514f90748861b925728bf704f56e87f9239c076345b1
```

La persona revisora conoce el contexto agregado de D114.6. Las atestaciones
declaran de forma precisa que no conoce la correspondencia **por alias** con
predicciones, labels o resultados, no que desconoce la existencia del experimento.

## 4. Entrega humana

Carpeta:

```text
/tmp/opencode/d1147-human-review-delivery-v1/
```

Incluye:

- `annotate.html`;
- `INSTRUCTIONS_ES.md`;
- `CHECKSUMS.sha256`;
- 26 JPEG bajo `media/`.

Identidades:

| Artefacto | SHA-256 |
|---|---|
| `annotate.html` | `4a59fe8217ad30132700a90925847df08c84f2d88638c7af155f2b321ea46a8c` |
| `INSTRUCTIONS_ES.md` | `1d08d2e8d2bb44a4b72778e3f4f4e4a882ad82e9810b04a4276d808f1ba82205` |
| `CHECKSUMS.sha256` | `5e1aa595f1d59f13a79b00dbdf95240e5a55030042e1816e60d4b080c8f2d9dc` |
| Compromiso agregado de JPEG | `72439ff9578d3451a060a8b0e68c5a3321f0f1b483c5ad0fb319b0163356ce61` |

## 5. Campos del formulario

Para cada imagen se registran exactamente las dimensiones causales D114.6:

- deformación panorámica normal;
- stitching;
- compresión;
- blur;
- sobreexposición local;
- sobreexposición global;
- oclusión;
- interpretabilidad;
- conclusión diagnóstica;
- evidencia textual en español.

No hay valores por defecto. Cada caso exige los nueve selects, evidencia escrita,
imagen cargada y confirmación individual.

La interfaz permite:

- zoom inline 100–300 %;
- scroll sobre la imagen ampliada;
- modal de gran tamaño;
- zoom modal 100–400 %.

## 6. Abrir la interfaz

Servidor activo únicamente en loopback:

```text
http://127.0.0.1:18767/annotate.html?v=d1147-v1
```

Proceso:

```text
python -m http.server 18767 --bind 127.0.0.1 \
  --directory /tmp/opencode/d1147-human-review-delivery-v1
```

Desde Windows u otro equipo, crear un túnel SSH:

```bash
ssh -N -L 18767:127.0.0.1:18767 USUARIO@HOST_PGX
```

Después abrir localmente:

```text
http://127.0.0.1:18767/annotate.html?v=d1147-v1
```

No cambiar el bind a `0.0.0.0`.

## 7. Exportación y validación

El formulario descarga:

```text
d1147-visual-diagnostic-submitted.json
```

La submission usa `review_id`, no SHA. Se valida con:

```bash
python scripts/validate_d1147_human_review.py \
  --submission RUTA_AL_JSON \
  --ledger /tmp/opencode/d1147-human-review-custodial-v1/ledger.json \
  --delivery-root /tmp/opencode/d1147-human-review-delivery-v1 \
  --output /tmp/opencode/d1147-human-review-validated-v1/review.json
```

El validador:

- valida 26/26 y campos cerrados;
- rechaza IDs faltantes, duplicados o desconocidos;
- verifica nuevamente los 26 JPEG por SHA y tamaño;
- sustituye alias por SHA solo en la salida custodial;
- valida la salida contra
  `schemas/d1146_visual_diagnostic_review.schema.json`;
- no completa, corrige o interpreta respuestas.

Schema de submission:

`schemas/d1147_visual_diagnostic_submission.schema.json`

## 8. Validación técnica

Pruebas estáticas:

- 26/26 checksums;
- JavaScript parsea con Node;
- cero claves científicas filtradas;
- schema submission y schema final válidos;
- conversión custodial exacta alias→26 SHA;
- submission sintética temporal conforme, eliminada tras test.

Prueba real con Firefox 158 + Geckodriver:

| Comprobación | Resultado |
|---|---:|
| Tarjetas | 26 |
| Imágenes | 26 |
| Imágenes completas | 26 |
| Selects | 234 = 9×26 |
| Textareas | 26 |
| Confirmaciones individuales | 26 |
| Valores preseleccionados | 0 |
| Confirmaciones marcadas | 0 |
| Zoom inline | PASS, 175 % |
| Modal | PASS |
| JSON en memoria | 26 IDs únicos |

Los datos sintéticos se usaron solo para comprobar mecánica de exportación; no se
guardan ni constituyen revisión humana.

Chromium no está instalado en el entorno. Firefox real cubrió DOM, carga de
imágenes, edición, zoom y construcción del JSON.

## 9. Integridad y siguiente paso

- cero GPU, modelo o inferencias;
- D111–D114.6 intactos;
- etiquetas originales intactas;
- D112, DialogueVPR y FreeText-v1 no modificados;
- H38-H61 cerrado;
- no se realizó la revisión en nombre del usuario.

Siguiente paso: completar manualmente los 26 casos y entregar el JSON exportado.
No analizar resultados antes de validarlo y congelarlo.
