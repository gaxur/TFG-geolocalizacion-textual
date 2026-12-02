# D114.3: preparación de la anotación humana ciega

## 1. Estado

La entrega humana D114.3 está preparada y verificada, pero todavía no existe una
anotación humana exportada.

```text
BLIND_DELIVERY_READY
24_OF_24_IMAGES_VERIFIED
HUMAN_ANNOTATION_PENDING
ANNOTATION_NOT_COMMITTED
GPU_NOT_AUTHORIZED
```

No se modificaron la muestra, sus estratos, D111-D114.2, el contrato D114, D112,
DialogueVPR o FreeText-v1. No se ejecutaron modelos, GPU, descargas ni red de
adquisición.

## 2. Verificación del paquete custodial

Raíz científica custodial:

```text
/tmp/opencode/d1143-mapillary-quality-validation-v1/
```

Comprobaciones:

- 24 entradas ciegas y 24 JPEG únicos;
- SHA-256 y tamaño coinciden en 24/24;
- `fixture_id` correcto;
- 74 fotografías únicas en el sample manifest;
- 12 predicciones D114.2 reutilizables;
- 62 fotografías pendientes, disponibles y con hash correcto;
- 29 reservas intactas y sin sustitución;
- reproducción anterior byte a byte confirmada;
- ningún JSON humano exportado localizado.

El subdirectorio ciego original no contiene predicciones, labels D111, candidato,
ranking o GT. Sin embargo, sus SHA permiten enlazarlo con el ledger si el revisor
puede consultar el directorio padre. Por ello no se entrega directamente esa
raíz científica.

## 3. Entrega humana aislada

Se materializó una entrega separada:

```text
/tmp/opencode/d1143-human-annotation-delivery-v2/
```

Contiene exclusivamente:

- `annotate.html`;
- `INSTRUCTIONS_ES.md`;
- `CHECKSUMS.sha256`;
- 24 JPEG bajo `media/`, nombrados con alias opacos.

No contiene fixture científico, hashes de imagen, provider IDs, estratos,
métricas CPU, manifest, ledger, predicciones, candidatos, rankings, geometría o
GT. Los 27 checksums pasan.

Identidades de entrega:

| Artefacto | SHA-256 |
|---|---|
| `annotate.html` | `4d87efdad49606ba1be3ea8c9efdbfa35d2e152964130f2db593ab2cee95f804` |
| `INSTRUCTIONS_ES.md` | `7dbfeebfd6cf38ca9f1ea3f2c49540ea4327967f82231dbc72a537a0be2189d4` |
| `CHECKSUMS.sha256` | `76e9deb517ee79662dfb822f529d064102cf775451a52cadb331f9887ed0288c` |

## 4. Abrir la interfaz

### Mismo equipo

El servidor temporal debe ligarse únicamente a loopback:

```bash
python -m http.server 18765 \
  --bind 127.0.0.1 \
  --directory /tmp/opencode/d1143-human-annotation-delivery-v2
```

Abrir:

```text
http://127.0.0.1:18765/annotate.html?v=d1143-ui-fix-1
```

El parámetro de versión evita reutilizar el HTML anterior desde caché. La causa
del primer render vacío fue sintáctica: el script asignaba `export.onclick`, pero
`export` es una palabra reservada de JavaScript. El parser abortaba antes de crear
las 24 tarjetas y por eso tampoco solicitaba los JPEG. La interfaz corregida usa
referencias DOM explícitas y `addEventListener`.

El puerto 8765 no se usa porque ya está ocupado por un proceso ajeno ligado a
`0.0.0.0`. No se detiene ni modifica ese proceso.

### Desde otro ordenador

No se debe cambiar el bind a `0.0.0.0`. Desde el ordenador del revisor, crear un
túnel SSH hacia la máquina del proyecto:

```bash
ssh -N -L 18765:127.0.0.1:18765 USUARIO@HOST_DEL_PROYECTO
```

Mientras el servidor y el túnel estén activos, abrir en el ordenador local:

```text
http://127.0.0.1:18765/annotate.html?v=d1143-ui-fix-1
```

Validación Firefox/Geckodriver posterior a la corrección:

| Elemento | Conteo |
|---|---:|
| Formularios `article` | 24 |
| Imágenes | 24 |
| Imágenes completas con ancho natural | 24 |
| Selectores de calidad | 24 |
| Selectores de severidad | 24 |
| Selectores de observabilidad | 24 |
| Campos de motivo | 24 |
| Controles de revisión | 24 |
| Respuestas marcadas automáticamente | 0 |

El log HTTP confirma las 24 solicitudes JPEG con estado 200. Los hashes de las
imágenes antes y después del arreglo son idénticos; solo cambió la interfaz de
entrega y sus checksums.

## 5. Uso del formulario

Antes de presentar, el revisor debe:

1. Leer las instrucciones integradas.
2. Introducir un pseudónimo.
3. Revisar las 24 imágenes ya cargadas.
4. Completar calidad, defectos, severidad, observabilidad y motivo.
5. Marcar cada vista como revisada.
6. Confirmar explícitamente las cuatro declaraciones de ceguera.
7. Pulsar `Presentar anotación`.

La interfaz exporta:

```text
d1143-human-annotation-submitted.json
```

El estado exportado es `submitted_pending_validation`, no `locked`. Tras exportar
se deshabilita el formulario para reducir reexportaciones divergentes.

Reglas aplicadas en navegador y schema:

- `NONE` exige cero defectos;
- `LIMITED` y `SEVERE` exigen al menos un defecto;
- `acceptable` admite severidad `NONE` o `LIMITED` y observabilidad `FULL` o
  `PARTIAL`;
- `limited` exige severidad `LIMITED`, defecto y motivo;
- `reject` exige severidad `SEVERE`, defecto y motivo;
- `uncertain` exige severidad `UNKNOWN` y motivo;
- observabilidad `NONE` solo es compatible con `reject` o `uncertain`;
- la imagen debe haberse renderizado correctamente.

No se generan valores por defecto ni se completan respuestas con heurísticas o
modelos.

## 6. Validación y congelación posterior

Cuando el revisor entregue el JSON, se ejecutará:

```bash
python scripts/validate_d1143_human_annotation.py \
  --custodial-root /tmp/opencode/d1143-mapillary-quality-validation-v1 \
  --annotation RUTA_AL_JSON_EXPORTADO \
  --output-root /tmp/opencode/d1143-human-annotation-commit-v1
```

El validador:

- fija sample y fixture por ID y SHA conocidos;
- verifica las 24 imágenes custodiales por ruta, tamaño y SHA;
- valida schema e invariantes técnicas;
- exige exactamente los 24 alias, sin duplicados;
- lee una sola vez el JSON humano;
- registra contaminación de ceguera sin ocultarla;
- genera `annotation_commitment` canónico;
- enlaza sample, fixture, instrucciones, schema y validator por SHA;
- genera un commitment del conjunto de imágenes;
- escribe atómicamente `human-annotation-commit.json` y checksums.

La salida congelada tiene su propio schema:

`schemas/mapillary_quality_human_annotation_commit_d1143.schema.json`

Las anotaciones D111 no se leen ni modifican durante este proceso.

## 7. Readiness previo a GPU

| Gate | Estado |
|---|---|
| Muestra 74 intacta | PASS |
| D114.2 run/commit intactos | PASS |
| 62 imágenes pendientes disponibles | PASS, 62/62 |
| Request coincide con 74/12/62 y 0 retries | PASS |
| Docker image ID D114.1 | PASS |
| Preflight XGrammar SHA | PASS |
| Contenedores y D098 intactos | PASS |
| Sesión FreeText activa intacta | PASS |
| JSON humano | PENDING |
| Commitment humano | PENDING |
| Autorización explícita GPU | PENDING |

Identidades comprobadas:

- Docker image:
  `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df`;
- preflight:
  `abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39`;
- D114.2 commit:
  `5e14602646487e5a2e400a88ea2264b4aa9fc35a72b7fc1f8adbe4d6192840ae`;
- D114.2 run:
  `cc7ab14fe3c81dd6708a8f8dfbc1196652d77e1e7794c78f452db2f8b140ade4`.

El request GPU existente continúa bloqueado, con `approved=false`,
`gpu_authorized=false` y todos los gates en `false`. No se debe modificar para
simular readiness. Tras congelar la anotación se prepararía un request nuevo,
hash-bound y sujeto a autorización independiente.

## 8. Siguiente paso

Completar las 24 anotaciones y entregar el JSON exportado. Hasta entonces:

```text
STOP_BEFORE_GPU
WAIT_FOR_HUMAN_JSON
```
