# DQ-PILOT.26: cartografía restaurada y frontend navegable

## Causa y solución

`compose.mvp.yaml` montaba `MVP_MAP_*` con defaults vacíos del worktree integrado,
mientras `.env` ya contenía las fuentes originales bajo `APP_MAP_*`. Se añadió
fallback de `MVP_MAP_*` a `APP_MAP_*`, manteniendo mounts read-only y sin copiar,
descargar o regenerar datos.

Fuentes montadas:

- assets/celdas: proyecto principal, manifest SHA `3ee4d762...`;
- contexto 2 km: worktree MapLibre, PMTiles SHA `c170faa6...`.

No se promovió la variante de vegetación 3D no aprobada.

## Verificación cartográfica

Nginx sirve el PMTiles con HTTP 206 y `Content-Range: bytes 0-63/12068745`.
Chromium sobre el Compose principal obtuvo:

```text
DQ_PILOT26_MAP_BROWSER_PASS
basemap=ready
cells=ready
catalog_cells=253
building_source_features=19318
building_3d_rendered=5326
road_source_features=10012
water_source_features=87
landuse_source_features=1145
```

Captura: `docs/screenshots/dq-pilot26-main-compose.png`, SHA-256
`f592998341b60c3e1ed3f9ca174bfe4b4668ffc5115187d67b732513c0cf85e6`.

## Estados e interacción

El frontend deriva por separado frontend/API, renderer, base, celdas, diálogo,
runtime, artefactos, autorización, traducción y quality gate. En el estado actual:

```text
FRONTEND_READY=true
MAP_READY=true
DIALOGUE_UI_READY=true
SEARCH_READY=false
REAL_INFERENCE_PENDING=true
```

La descripción permanece editable, los ejemplos no aparecen en producción, el
historial vuelve a ser visible y el panel DialogueVPR es accesible. El badge dice
`Aplicación disponible`; solo la acción que inicia inferencia queda deshabilitada.
La barrera backend `available=false` y el 503 siguen activos.

El fixture aislado verificó tres preguntas, respuestas, reload, Top-10 y E3:
`DQ_PILOT24_BROWSER_PASS`. No es inferencia real.

## Recursos de modelos localizados

Se localizaron sin cargar:

- catálogo CT2L 50 m de 253 candidatos;
- visual bundle y embeddings 50 m;
- checkpoint CT2L SHA `d0c2f684...`;
- CLIP SHA `3035c92b...`;
- Qwen3-8B local;
- DQ-Pilot local;
- 683 JPEG Mapillary locales.

Inventario: `config/dq_pilot26_local_artifact_inventory.json`.

## Traducción

No se repitieron las 12 inferencias. El paquete
`/tmp/opencode/dq-pilot25-qwen-translation-validation-v1/bilingual-review-package.json`
sigue pendiente de dos revisores. T07, T10 y T12 requieren atención. Estado:
`TRANSLATION_UNAVAILABLE` hasta adjudicación.

## Uso actual

Disponible libremente:

- mapa 2D/3D, zoom, pan, calles, edificios, agua, landuse y 253 celdas;
- edición de descripción;
- historial, navegación, panel y estados DialogueVPR;
- recuperación de sesiones existentes y controles terminales;
- API, Nginx, SSE y persistencia.

Pendiente:

- crear una sesión nueva con inferencia real;
- generar ranking Top-10 para texto nuevo;
- pregunta DQ-Pilot real y respuesta humana end-to-end.

No se declara `REAL_DIALOGUEVPR_WORKING`.
