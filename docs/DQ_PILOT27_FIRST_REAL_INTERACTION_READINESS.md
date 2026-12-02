# DQ-PILOT.27: preparación de la primera interacción real

## Estado

```text
MAP_AND_FRONTEND_READY
MODEL_ARTIFACTS_LOCATED
TRANSLATION_REVIEW_UI_READY
SESSION_PREPARATION_FROM_BROWSER_READY
REAL_GPU_STAGES_NOT_AUTHORIZED
REAL_DIALOGUEVPR_WORKING=false
```

## Gate de traducción

No se repitieron las 12 inferencias. Se generaron dos formularios locales:

- usuario: `/tmp/opencode/dq-pilot27-translation-review-ui/user-review.html`;
- independiente: `/tmp/opencode/dq-pilot27-translation-review-ui/independent-review.html`.

Hashes:

```text
user 1f8a727e09d2ba231aae1c14d3e0683d1340d1370e5872077bffc9b288f19b31
ind  e40370d0f70a6d38fd7d6b71515223b82dae9b3f7f3123b1172965bfd5928d88
```

Uso recomendado, en terminales separadas:

```bash
python -m http.server 8770 --bind 127.0.0.1 --directory /tmp/opencode/dq-pilot27-translation-review-ui
```

Abrir `http://127.0.0.1:8770/user-review.html`. Para la segunda persona puede
servirse la misma carpeta en otro puerto y abrir únicamente
`independent-review.html`. Ningún formulario usa red externa o inferencia.

Después, validar los dos JSON exportados:

```bash
python scripts/validate_dq_pilot26_bilingual_reviews.py \
  --run-root /tmp/opencode/dq-pilot25-qwen-translation-validation-v1 \
  --user-supplement /ruta/dq-pilot27-user-dimensional-review.json \
  --independent-review /ruta/dq-pilot27-independent-review.json \
  --output /tmp/opencode/dq-pilot27-bilingual-validation.json
```

El validador produce adjudicación requerida, rechazo o decisión de promoción
pendiente; nunca promueve automáticamente.

## Preparación de sesión desde navegador

Cuando la inferencia está bloqueada, el CTA del frontend es `Preparar sesión para
autorización`. Persiste descripción literal y hash con:

```text
status=waiting_authorization
preparation_status=PREPARED
current_stage=QWEN_E0
gpu_used=false
search_executed=false
rankings_available=false
```

La sesión y su evento se recuperan tras recarga; no se ejecuta Qwen/CT2L ni se
muestra ranking. Chromium verificó:

```text
DQ_PILOT27_PREPARE_SESSION_BROWSER_PASS
```

Las sesiones creadas durante tests CPU/Chromium no son el piloto humano y no se
autorizarán.

## Recursos reales

Todos los recursos locales necesarios fueron localizados y hashados en
`config/dq_pilot26_local_artifact_inventory.json`: Qwen, CT2L 253, CLIP,
embeddings, visual bundle, DQ-Pilot y 683 JPEG Mapillary. No se cargaron modelos.

## Primera autorización futura

Solo después de promoción del traductor y de que el usuario prepare su descripción
real en el navegador se puede crear una autorización Qwen E0 single-use ligada a:

- `session_id` y descripción SHA;
- prompt/worker/runtime hashes;
- Qwen checkpoint/revisión/manifest;
- una carga y una inferencia;
- timeout 360 s;
- cero retry/fallback/red;
- resource gate y release/exit.

CT2L E0, panel, DQ-Pilot, traducción live, Qwen E1 y CT2L E1 requieren
autorizaciones posteriores dependientes de los outputs aceptados. No se emite una
autorización global.
