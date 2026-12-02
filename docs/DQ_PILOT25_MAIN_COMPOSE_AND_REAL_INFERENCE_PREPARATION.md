# DQ-PILOT.25: Compose principal y preparación de inferencia real

## Resultado

```text
FRONTEND_DEPLOYMENT_READY
NGINX_BACKEND_CONNECTED
REAL_DQ_PILOT_RUNTIME_CONNECTION_PREPARED_NOT_ACTIVATED
FULL_CATALOG_CONTRACT_PRESERVED
SPANISH_TRANSLATION_GATE_ENFORCED
QUESTION_QUALITY_GATE_ENFORCED
HUMAN_RESPONSE_FROM_BROWSER_SUPPORTED_BY_API_UI
REAL_INFERENCE_REQUIRES_EXPLICIT_AUTHORIZATION
GPU_NOT_USED
H38_H61_SEALED
REAL_DIALOGUEVPR_WORKING_NOT_CLAIMED
```

## Compose principal

`compose.mvp.yaml` construye dos servicios activos:

| Servicio | Función | Estado observado |
|---|---|---|
| `api` | FastAPI y contratos DQ | Healthy; cero GPU y cero modelos cargados |
| `frontend` | Nginx, SPA y MapLibre | Healthy; único puerto publicado |

`browser-check` permanece bajo perfil `test`. No proporciona inferencia. No se
añadió un backend paralelo ni un worker fixture.

La imagen API se construye mediante `docker/app-api.Dockerfile`, que incluye el
código DQ-PILOT.24/25. La imagen frontend recompila Vite desde `frontend/src` en
modo aplicación. El puerto por defecto es `18080`, porque durante la validación
el puerto 8080 estaba ocupado por un contenedor ajeno que no se modificó.

## Arranque fail-closed

El modo `ATLAS_DQ_ITERATIVE_ENABLED=true` crea la API y catálogo DQ sin ejecutar
factories de Qwen/CT2L. `health/ready` devuelve:

```json
{"status":"ready","runtime":"dq-pilot-blocked-no-models-loaded"}
```

La política pública informa `real_inference`, `translation` y `quality_gate`
como bloqueados. Un POST de sesión devuelve 503 antes de inferencia. El frontend
muestra los motivos y deshabilita el botón. CUDA no estaba inicializada y el
contenedor no tenía `DeviceRequests` GPU.

## Nginx y navegador

Nginx sirve la SPA, recursos de mapa y `/api`. El prefijo FreeText/DQ conserva
HTTP/1.1, buffering desactivado y timeouts largos para SSE. Añade la marca interna
loopback exigida por la API, sin exponer el runtime privado.

Chromium sobre el Compose principal produjo:

```text
DQ_PILOT25_MAIN_COMPOSE_BROWSER_PASS
```

Verificó MapLibre instanciado, panel de bloqueo, botón de inferencia deshabilitado,
health, catálogo DQ y fallback SPA sin errores JavaScript.

Los directorios cartográficos locales estaban vacíos. Por ello
`map-assets.json` y `madrid-context-2000m.pmtiles` devolvieron 404: MapLibre cargó,
pero PMTiles y polígonos canónicos no están disponibles en este worktree. No se
descargó ni inventó ningún artefacto.

## Persistencia

El volumen `atlas-mvp-dq-state` se monta en `/dq-state`. Un marcador escrito en
el volumen sobrevivió al reinicio del API. Las futuras sesiones y el spool privado
usan ese almacenamiento. `docker compose down` no lo borra.

## Worker DQ-Pilot

`config/dq_pilot25_external_worker_contract.json` y
`research/dq_pilot_external_spool_v1.py` implementan un spool filesystem privado
entre backend y supervisor. El puerto publica requests/media de forma atómica,
espera un commit terminal hash-bound y falla sin retry. Reutiliza:

- `scripts/run_dq_pilot20_resident_supervisor.py`;
- `scripts/run_dq_pilot20_resident_worker.py`;
- monitor continuo;
- transacción privada DQ-PILOT.22;
- una generación concurrente, cero retries y release seguro.

No se expone HTTP privado ni se arranca worker con Compose. El worker congelado
admite exactamente dos requests; no se modificó a tres. Antes de habilitarlo se
requieren lease y autorizaciones por ronda, además de validar la política de tres
generaciones.

## Traducción

Permanece `TRANSLATION_UNAVAILABLE`. La solicitud pendiente
`config/dq_pilot25_qwen_translation_validation.pending.json` fija:

- Qwen3-8B, revisión y manifest exactos;
- una carga y máximo 12 inferencias;
- una salida por caso del corpus DQ-PILOT.24;
- prompt sin reparación, respuesta ni hechos añadidos;
- decodificación determinista, cero retry/fallback/red;
- telemetría de memoria/latencia y revisión bilingüe.

No se ejecutó porque requiere autorización GPU expresa. Marian sigue siendo la
alternativa mínima si Qwen no supera la revisión; no se descargó.

## Pruebas

```text
Tests CPU DQ-PILOT.25/24/controlador/spool/traducción: 37 passed
Frontend Node: 64 passed, 1 skipped
Vite build: PASS
Compose config: PASS
Compose principal up --build: PASS
API y frontend health: PASS
SSE proxy: text/event-stream
SSE para sesión inexistente: 409 JSON antes de abrir stream
Persistencia tras restart: PASS
Chromium Compose principal: PASS
CUDA inicializada: false
DeviceRequests GPU: null
```

## Uso

Desde la raíz:

```bash
docker compose -f compose.mvp.yaml up --build
```

URL: `http://127.0.0.1:18080/`.

## Primera interacción real pendiente

Orden mínimo:

1. Autorizar y ejecutar las 12 traducciones Qwen EN→ES.
2. Completar revisión bilingüe y promover o rechazar el traductor.
3. Aportar y verificar PMTiles/celdas e inventario Mapillary local.
4. Elegir una consulta development permitida distinta de H33.
5. Congelar cuatro imágenes y aprobar el panel.
6. Emitir autorizaciones separadas para Qwen E0, CT2L E0 y una generación
   DQ-Pilot.
7. Revisar C+D+E y traducir la pregunta.
8. Presentarla en navegador, recoger una respuesta humana y autorizar Qwen/CT2L
   E1.

Solo después de ese recorrido podrá declararse `REAL_DIALOGUEVPR_WORKING`.
