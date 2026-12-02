# DQ-DEV.6.65: comparación visual directa real H37

## Resultado

```text
H37_DIRECT_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED
```

Se ejecutó una inferencia multimodal real con las dos fotografías H37 en la misma
solicitud. Qwen produjo un ASK completo bajo el schema, pero no identificó una
diferencia: copió esencialmente la misma descripción conocida para A y B, declaró
permanencia/referente `NONE` y generó una pregunta doble e incompleta. El gate la
rechazó. No hubo retry ni revisión perceptual.

## Preflight

- GPU libre en dos comprobaciones;
- imagen Docker y snapshot Qwen exactos;
- manifest/request verificados;
- bytes I1/I2 y asociaciones C1/I1-C2/I2 verificados;
- dos imágenes confirmadas en `apply_chat_template`;
- request sin GT, coordenadas, ranks, scores u OSM;
- validate-only PASS.

## Inferencia

```text
model loads: 1
multimodal inferences: 1
images: 2
input tokens: 1472
output tokens: 326/512
generation: 33.900,885 ms
model load: 95.756,124 ms
supervisor: 151.270,657 ms
peak GPU: 17.532 MiB
retries/fallback: 0/0
```

## JSON generado

Grupos/aliases fueron correctos:

```text
A = C1 / I1
B = C2 / I2
```

Pero evidencias A/B fueron idénticas:

> Me encuentro en una calle peatonal pavimentada con adoquines claros, rodeada de
> edificios históricos

Alternativas A/B, también idénticas y truncadas:

> Me encuentro en una calle peatonal pavim

Pregunta pública:

> ¿Me encuentro en una calle peatonal pavimentada con adoquines claros, rodeada de
> edificios históricos de varias plantas? ¿Me encuentro en una calle peatonal
> pavimentada con adoquí

Otros campos:

```text
permanent_A/B = NONE
same_referent = NONE
practical_exclusivity = MUTUALLY_EXCLUSIVE
perspective_A/B = INDEPENDENT
```

La exclusividad autoafirmada contradice las evidencias idénticas y no acredita
ningún contraste.

## Validación automática

Reason codes persistidos:

```text
discrimination:referent_missing
grounding:not_permanent
question:not_simple_complete
question:target_already_known
```

Se identificó además una brecha del validador: no emitía un código específico para
alternativas idénticas. Se añadió para futuras ejecuciones
`discrimination:identical_alternatives`, sin modificar ni reevaluar el outcome
histórico.

## Revisión perceptual

No aplica revisión de aprobación porque el ASK no supera el gate automático.

```text
ASK_GENERATED: true
SCHEMA_VALID: true
GROUNDING_VALID: false
PERCEPTUALLY_APPROVED: false
POTENTIALLY_DISCRIMINATIVE: false
GEOGRAPHICALLY_EFFECTIVE: false
human_answer_permitted: false
```

## Conclusión

La comparación conjunta no resolvió el problema en H37: el modelo repitió contexto
conocido en ambos lados en vez de extraer una diferencia positiva. No debe
presentarse la pregunta ni ejecutarse CT2L E1.

La corrección mínima futura no es añadir ontología ni plantillas. Debe reforzar el
contrato directo para exigir evidencias/alternativas distintas por schema o gate y
reducir el contexto original para impedir copia extensa, manteniendo suficiente
información para novedad. Requiere nueva revisión/autorización; no repetir H37
automáticamente.

Package:
`/tmp/opencode/dq-dev665-h37-direct-run-v1/review-package.json`.
