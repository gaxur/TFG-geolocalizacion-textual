# DQ-DEV.6.46: generación visual grounded de NDEV-SYN-V1

## 1. Resultado

```text
NDEV_SYN_V1_VISUAL_GENERATION_READY_PENDING_EXPLICIT_GPU_AUTHORIZATION
```

Se ha preparado un pipeline independiente para obtener seis propuestas de
descripción mediante Qwen3-VL-8B-Instruct. No se ejecutaron inferencias, no se
cargó el modelo y no se utilizó GPU. Las seis descripciones continúan ausentes.

La preparación usa exactamente las seis ubicaciones seleccionadas en DQ-DEV.6.45.
No selecciona ubicaciones nuevas ni consulta CT2L, V9b, métricas o GT durante la
generación.

## 2. Assets verificados

`config/ndev_syn_v1_visual_generation_assets.json` proyecta únicamente el contexto
permitido para el modelo:

- `query_id` sintético;
- alias opaco `ESCENA`;
- ruta cacheada, tamaño y SHA-256 de la imagen;
- licencia, atribución y enlace de procedencia.

No contiene coordenadas, posición de observador, celda correcta, candidato,
ranking, scores, OSM, métricas o outputs DialogueVPR. Los seis bytes reales fueron
verificados contra el caché Mapillary autorizado durante el preflight CPU.

El manifest privado `config/ndev_syn_v1_evaluation.private.pending.json` no forma
parte de los argumentos ni inputs del materializador o worker.

## 3. Contrato de anotación

`research/ndev_syn_visual_annotation_v1.py` define el prompt, JSON Schema y gate
host. Cada claim conserva:

- `claim_id`;
- estado `OBSERVED`, `AMBIGUOUS` o `NOT_VERIFIABLE`;
- categoría visual;
- texto español;
- indicador de permanencia;
- alias de imagen, región y base visual concreta.

Las categorías cubren geometría vial, intersección, fachada/edificio, plaza o
espacio abierto, escaleras/desnivel y estructura urbana permanente. El contrato no
obliga a encontrar esas categorías cuando no aparecen.

Una descripción solo puede publicarse como **propuesta** si enlaza al menos dos
claims `OBSERVED` y permanentes. El host rechaza claims inciertos presentados como
permanentes, grounding vacío, referencias internas y descripciones basadas en
vehículos, peatones, sombras, iluminación o meteorología. Una ausencia en el
encuadre nunca se convierte en inexistencia.

## 4. Generación raw-first

`scripts/qwen3_vl_ndev_syn_description_worker.py` es independiente de Workers
V10/V11/V12 y no modifica V8, V9a o V9b. Su orden es:

1. validar campaña, assets, autorización e identidades antes de importar Torch;
2. cargar Qwen3-VL-8B una vez;
3. ejecutar seis casos secuenciales, uno por fotografía;
4. persistir `raw-output.json` antes de parsear o validar;
5. registrar tokens y latencia inmediatamente después de cada generación;
6. validar JSON Schema, grounding, permanencia y descripción;
7. crear `proposal.json` con `approved=false` o `failure.json` sin retry;
8. detener la campaña ante el primer fallo; no hay fallback ni reparación.

XGrammar se compila por inferencia para reiniciar el estado del grammar. No hay
batching. El modelo no recibe etiquetas humanas D111, GT, coordenadas ni OSM.

## 5. Presupuesto y autorización

Solicitud pendiente:

`config/ndev_syn_v1_visual_generation_gpu.request.json`

| Recurso | Futuro propuesto | Efectivo actual |
|---|---:|---:|
| Cargas Qwen3-VL-8B | 1 | 0 |
| Inferencias | 6 | 0 |
| Calls por imagen | 1 | 0 |
| Tokens nuevos por inferencia | 512 máximo | 0 |
| Retries | 0 | 0 |
| Fallback | no | no |
| Batching | no | no |

La solicitud tiene `approved=false` y `gpu_authorized=false`. Las autorizaciones
consumidas de DQ-DEV.6.41 no son reutilizables. Una autorización futura debe fijar
hashes de campaña, assets, worker y policy, además del output one-shot y las
restricciones de privacidad.

El validate-only actual responde:

```text
BLOCKED_PENDING_EXPLICIT_AUTHORIZATION
gpu_used=false
cuda_initialized=false
models_loaded=false
```

## 6. Campaña preparada

El preflight materializado en `/tmp/opencode/dq-dev646-preparation-test/` contiene:

- seis `request.json` sin GT;
- schema JSON canónico materializado;
- manifest de campaña;
- placeholder de revisión con seis propuestas `null`;
- hashes de imágenes, requests, policy y worker.

Identidad observada en esta preparación:

```text
manifest SHA-256: 82d5b37152b479cf1b09802e8804c628f8fd9f9a9f1cce8826d37ac2892046e1
assets SHA-256:   711d03ecbf7a44c1d5cdbac936fc5a55e473a22173a0a6d7f5280b7a01b29030
```

El directorio es evidencia temporal reproducible, no output de modelo ni dataset
congelado.

## 7. Revisión independiente

Tras seis outputs válidos,
`scripts/materialize_dq_dev646_review.py` genera un package con:

- fotografía original y atribución;
- todas las observaciones y su estado;
- grounding por claim;
- descripción propuesta y claims usados;
- limitaciones;
- formulario de revisión humana.

Cada claim se decide como `accept`, `ambiguous` o `reject`. La descripción se
decide como `approve`, `reject` o `insufficient_evidence`. El modelo nunca puede
aprobar su propia salida. Si no hay capacidad de inspección visual independiente,
el caso permanece pendiente.

Una corrección textual no sobrescribe la propuesta: exige nueva versión, nuevo
hash y revisión. El freeze requiere seis descripciones aprobadas; no se omiten
casos fallidos ni se sustituyen ubicaciones tras observar resultados.

## 8. Freeze y pasos posteriores

Solo después de revisión humana completa se debe:

1. materializar un nuevo manifest de inferencia con las seis descripciones;
2. conservar GT exclusivamente en el manifest privado;
3. congelar hashes de descripción, anotación, revisión, imagen y manifests;
4. solicitar aparte una carga y seis retrievals CT2L exhaustivos de 253;
5. congelar rankings y reserva completa;
6. auditar cobertura Top-10/20/50 y materializar packages V9b;
7. solicitar aparte el piloto V9b.

DQ-DEV.6.46 no autoriza CT2L, V9b, DQ-Pilot, respuestas sintéticas o evaluación.

## 9. Validación CPU

- contrato positivo y estados inciertos: PASS;
- rechazo de claims temporales, leakage y claims no observados: PASS;
- raw-first válido y rechazado: PASS;
- package de revisión no aprobado: PASS;
- seis assets reales sin contexto privado: PASS;
- autorización efectiva cero y gate pre-Torch: PASS;
- DQ-DEV.6.43-6.46 relacionado: `40 passed`;
- `py_compile`, JSON y `git diff --check`: PASS.

No se ejecutaron GPU, Qwen3-VL, CT2L, Qwen textual, V9b, red o descargas. No se
abrieron H38-H61 ni I01-I20.

## 10. Próximo paso exacto

Revisar la campaña y, si se acepta su contrato y presupuesto, emitir una nueva
autorización explícita one-shot para **una carga Qwen3-VL-8B y seis inferencias**.
No ejecutar esa campaña automáticamente. La revisión humana y el freeze serán
gates posteriores incluso si las seis inferencias terminan correctamente.
