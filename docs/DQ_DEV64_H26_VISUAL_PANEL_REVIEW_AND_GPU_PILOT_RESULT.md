# DQ-DEV.6.4: revisión del panel H26 e intento visual GPU

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

El panel H26 quedó aprobado tras registrar las cuatro valoraciones humanas
proporcionadas por el usuario y combinarse con la auditoría automática. El
preflight de recursos pasó y se creó una autorización de una sola llamada.

La ejecución falló antes de cargar Qwen3-VL o iniciar CUDA porque el launcher usó
el Python host, que no contiene `torch`, en vez del runtime Docker F511 congelado.
No hubo inferencia física, ASK/STOP, pregunta, fallback o retry.

## 2. Revisión humana registrada

Artefacto:

```text
/tmp/opencode/dq-dev64-h26-panel-review-v1/human-review.json
SHA-256 874b7f45057badc967499a055b5b2b83fd7be020ee46a4ac6f0eb7660b7c7c38
```

Valoraciones literales:

| Imagen | Calidad | Representatividad |
|---|---|---|
| I1 | acceptable | representative |
| I2 | acceptable | representative |
| I3 | acceptable | representative |
| I4 | acceptable | representative |

Cada registro está ligado al SHA exacto de la imagen y declara:

```text
review_source = explicit_user_statement
independent_system_visual_audit = false
observable_features.status = not_evaluated
```

No se inventaron rasgos observables, grounding semántico o aprobación de
contestabilidad. La revisión no se presenta como inspección visual del sistema.

## 3. Gate del panel

```text
/tmp/opencode/dq-dev64-h26-panel-review-v1/panel-gate.json
SHA-256 9ef935c95076929684423bdfbb9be740481707a023ebc842a8b0df724c2df513
```

Estado:

```text
H26_VISUAL_PANEL_APPROVED
```

Criterios satisfechos:

- 4/4 quality acceptable declarada por usuario;
- 4/4 representative declarada por usuario;
- cuatro secuencias distintas;
- asociaciones spatially_unique;
- cuatro quality screens automáticos PASS;
- cero duplicados exactos;
- cero near-duplicates dHash bajo umbral;
- GT ausente.

Criterios diferidos a después de una pregunta concreta:

- grounding del rasgo visual;
- correspondencia con evidencia OSM;
- contestabilidad in situ;
- seguridad de presuposición;
- utilidad discriminativa.

Esa separación evita exigir al revisor que invente rasgos antes de que el VLM
formule la pregunta.

## 4. Identidades congeladas

| Componente | SHA-256 |
|---|---|
| Policy | `34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd` |
| Selector | `789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1` |
| Orquestador | `9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986` |
| Worker | `77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2` |
| Plan | `ae0d5cbe1775c7debc0d47ca18175ca905d448e15924ff8b7941ace6061f406a` |
| Profile | `0d5e293f1adfe7dd7334a132ca941e037c2f3ec91e459e99343422995f0388c1` |
| Request | `ef17f8f890361cf9951bfe6594470b866ba5fc56ea9b98259bdaaabadcd55807` |
| Context | `a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9` |

## 5. Preflight

```text
/tmp/opencode/dq-dev64-resource-preflight-v1.json
SHA-256 14fb13a8d319fd4a1c75aefb7f6ab5bb22eada91ae2cf6dd5a96265ed8f73e74
```

`stable-swap-v2` pasó con Atlas detenido, cero procesos compute, Ollama vacío,
RAM/PSI/swap/reclaim/OOM bajo gates. El worker `--validate-only` volvió a pasar:

```text
gpu_used false
torch_imported false
models_loaded false
```

El preflight validó profile/request/context/aliases/schema/cache e imágenes, pero
no probó el intérprete host de la futura ejecución. El profile indicaba F511; el
comando real no lo respetó.

## 6. Autorización

```text
/tmp/opencode/dq-dev64-h26-visual-authorization-v1/authorization.approved.json
SHA-256 1d45f0791088e41957b48d6e962fcaba76334e62b4f1fb051ec469d9ae2d359c
```

Una sola llamada, cero retries, sin Qwen textual, CT2L, fallback, GT, red o
H38–H61. La autorización queda consumida por el intento técnico.

## 7. Ejecución y fallo

Comando ejecutado:

```bash
env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python scripts/qwen3_vl_visual_question_worker_v1.py ...
```

El ejecutable resuelto fue:

```text
/home/dataai/Projects/.venv/bin/python
```

Ese entorno no contiene Torch ni Transformers. El worker alcanzó:

```text
output_root.mkdir(...)
import torch
ModuleNotFoundError: No module named 'torch'
```

Resultado:

```text
return code          1
failure stage        python_dependency_import_before_model_load
model loads          0
physical inferences  0
GPU process observed false
ASK/STOP output      null
fallback executed    false
automatic retries    0
```

El monitor siguió hasta su timeout porque el worker falló antes de publicar
commit/failure internos. No observó ningún proceso compute.

## 8. Artefactos de fallo

```text
/tmp/opencode/dq-dev64-h26-visual-run-v1/failure.json
SHA-256 b90741fe309639c521f155747cabc43fee4e6975e5f708e12cd238dad335b120

/tmp/opencode/dq-dev64-h26-visual-run-v1/supervisor.json
SHA-256 8584435e3d0c153a747d1d0807693c4f8baaaa8b32606a142744de1ba5cec786
```

No existen:

- `response.json`;
- `commit.json`;
- telemetría de modelo;
- pregunta;
- decisión ASK/STOP;
- output raw del VLM.

## 9. Auditoría ciega de pregunta

No procede: no existe pregunta ni decisión del VLM.

El paquete ciego del panel permanece como evidencia de la revisión previa. No se
prepara una aprobación semántica ficticia.

## 10. Protocolo conservador futuro H27–H37

Para evitar revisar exhaustivamente cada fotografía sin perder trazabilidad:

1. seleccionar metadata-only, sin GT, referencias, píxeles ni outputs VLM;
2. exigir SHA/cache, secuencias distintas, spatially_unique y geometría compatible;
3. aplicar screens automáticos de luminancia, contraste, bordes y duplicados;
4. usar quality/representativeness automáticos solo como gates conservadores;
5. abstenerse ante missing/REVIEW/ambigüedad;
6. realizar revisión humana por muestreo y para casos boundary/ambiguos;
7. auditar todas las preguntas generadas, no necesariamente todas las imágenes;
8. conservar revisión humana obligatoria para el primer piloto y para cambios de
   policy/modelo/selector;
9. no convertir ausencia visual en evidencia negativa;
10. documentar cualquier cambio antes de aplicarlo.

Este protocolo es propuesta; no se aplica retroactivamente en DQ-DEV.6.4.

## 11. Integridad

- H26 determinista intacto;
- H27 A0 y Qwen E0 pending intactos;
- D098/volumen preservados;
- Atlas detenido;
- cero procesos compute al finalizar;
- H28–H37 no iniciados;
- H38–H61/GT cerrados;
- no E1 ni respuesta humana solicitada;
- no DQ-Pilot.

## 12. Corrección mínima y próximo paso

1. Crear un launcher Docker F511 hash-bound para el worker V1.
2. Montar integrated/model/images/pilot read-only y output writable.
3. Ejecutar validate-only dentro del mismo contenedor/comando base.
4. Regenerar plan/profile/auth porque cambia la frontera de ejecución.
5. Ejecutar nuevo `stable-swap-v2`.
6. Solicitar autorización nueva de una sola inferencia.
7. No reutilizar `1d45f079...d359c`.
8. Ejecutar una vez; ASK/STOP/fallo será terminal.

No se ejecuta una segunda llamada en DQ-DEV.6.4.
