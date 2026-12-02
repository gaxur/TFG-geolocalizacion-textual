# DQ-PILOT.28: mapa vivo y preparación del primer piloto

## Causa demostrada de la captura divergente

La captura no estaba disponible como bytes para inspección directa, pero el log
de Nginx permite identificar la versión vista por el usuario: su navegador cargó
`main-DHNQF8WO.js`, anterior a los bundles desplegados después. En ese momento el
mensaje antiguo podía permanecer por shell HTML revalidado con 304 y assets con
caché de una hora. No existe service worker en el frontend.

El despliegue actual:

- sirve build visible `dq-pilot28-20261120-v1`;
- sirve `/` y fallback SPA con `Cache-Control: no-store, max-age=0`;
- mantiene caché solo para assets Vite hashados;
- monta los dos directorios cartográficos originales read-only.

## Auditoría Chromium nueva

Artefactos:

- `/tmp/opencode/dq-pilot28-live-map-audit/report.json`;
- `/tmp/opencode/dq-pilot28-live-map-audit/frontend.png`.

Hashes:

```text
report d03f8890090c2082b1de0020eabbe2d3c3dd568a5a177ce466e5173721f33a45
capture 1427d1bb1eb3553968d461ee84dcec1c3caa815fb8c0f82eea50d86cc4959828
```

Resultado:

```text
DQ_PILOT28_LIVE_MAP_AUDIT_PASS
build=dq-pilot28-20261120-v1
basemap=ready
cells=ready
catalog_cells=253
buildings=19318
buildings_3d_rendered=5326
roads=10012
water=87
landuse=1145
exceptions=0
console_errors=0
service_worker_responses=0
```

El reporte conserva URLs y respuestas: manifest/celdas 200 y PMTiles 206. Por
tanto el mensaje «Falta madrid.pmtiles» no corresponde al build vivo actual.

## Traducción experimental

`config/dq_pilot28_pilot_translation_unvalidated.json` permite preparar una
primera prueba técnica sin afirmar validación formal. Para una pregunta exacta el
frontend mostrará inglés, español, identidad y hashes; exige decisión humana y
declaración. Aceptar tiene alcance de una sola pregunta. Rechazo o no resuelto
terminan sin continuar.

Se mantiene:

```text
TRANSLATION_FORMALLY_VALIDATED=false
production_permitted=false
scientific_evaluation_permitted=false
```

## Sesión y primera autorización

El frontend permite preparar una sesión sin GPU y muestra su `session_id`. El
script `scripts/prepare_dq_pilot28_qwen_e0_authorization.py` lee directamente esa
sesión del volumen, congela descripción/prompt/modelo/worker y genera solicitud y
autorización pendiente single-use. No ejecuta modelos.

No se usarán las sesiones técnicas creadas por tests. El usuario debe preparar su
descripción real desde `http://127.0.0.1:18080/` y comunicar solo el `session_id`.
Entonces se presentará la autorización Qwen E0 concreta antes de GPU.

## Estado

```text
MAP_LIVE_VERIFIED
STALE_FRONTEND_BUILD_DIAGNOSED
PILOT_TRANSLATION_UNVALIDATED_PREPARED
QWEN_E0_AUTHORIZATION_GENERATOR_READY
HUMAN_REAL_SESSION_PENDING
REAL_DIALOGUEVPR_WORKING=false
```
