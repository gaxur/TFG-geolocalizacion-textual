# DQ-DEV.6.51: corrección de grounding y pilotos V9b H29/H36

## Resultado

```text
DQ_DEV651_TWO_ASK_GENERATED_ZERO_CONTRACT_VALID
```

Se ejecutaron H29 y H36 con una única carga Qwen3-VL-8B y dos inferencias
secuenciales. Ambas produjeron ASK y ambas fueron rechazadas por V9b. No se
publicó ninguna pregunta, no se solicitaron respuestas humanas y no hubo CT2L E1,
reranking, retry o fallback.

## Correcciones aplicadas

Las correcciones se limitaron a la preparación de inputs:

- verificación candidato-imagen y aliases antes de generar;
- selección congelada de candidatos plausibles Top-20 sin enviar scores al VLM;
- eliminación de toda asociación OSM `commercial`;
- conservación exclusiva de familias OSM admitidas por V9b;
- arrays OSM vacíos permitidos para candidatos sin apoyo compatible;
- descripción original completa conservada para el gate de novedad;
- H28/H31 excluidos y artefactos V7 intactos.

No se modificaron V9b, Worker V12 o validadores.

H29 pasó de 11 a 9 aliases OSM. H36 pasó de 7 a 2. Los rankings siguieron siendo
exhaustivos de 253, con candidatos H29 #1/#2/#16 y H36 #1/#2/#5.

## H29

Pregunta raw:

> ¿La imagen muestra una plaza con un edificio de fachada rojiza y balcones, o una
> calle con edificios de fachada amarilla y soportales de piedra?

Alternativas:

- A: `La imagen muestra una plaza con un edificio de fáj`
- B: `La imagen muestra una calle con edificios de fach`
- neutral: `Ambas, ninguna o no puedo comprobarlo`

Evidencia propuesta:

| Grupo | Candidato | Rank | Imagen | Rasgo | Estado |
|---|---|---:|---|---|---|
| A | `...R0004_C0009` | 1 | `508108458281967` | plaza | NOT_VERIFIABLE |
| B | `...R0013_C0005` | 2 | `168740668486634` | calle | NOT_VERIFIABLE |

Rechazo:

```text
discrimination:answers_not_in_question
grounding:observation_not_reliable_positive
grounding:osm_feature_family_mismatch
grounding:osm_mismatch
grounding:target_observation_mismatch
question:proxy_reference
question:target_already_known
```

La pregunta menciona explícitamente «imagen» y repite plaza, fachada rojiza,
fachada amarilla y soportales ya incluidos en la descripción H29. O2 pertenece a
C1, pero fue asignado a C2.

## H36

Pregunta raw:

> ¿La calle tiene una pendiente ascendente hacia una zona más iluminada, o una
> pendiente descendente hacia un túnel?

Alternativas:

- A: `La calle tiene una pendiente ascendente hacia unaz`
- B: `La calle tiene una pendiente descendente hacia un`
- neutral: `Ambas, ninguna o no puedo comprobarlo`

Evidencia propuesta:

| Grupo | Candidato | Rank | Imagen | Rasgo | Estado |
|---|---|---:|---|---|---|
| A | `...R0013_C0001` | 1 | `1092699311720728` | pendiente ascendente | NOT_VERIFIABLE |
| B | `...R0004_C0008` | 2 | `2907999319527531` | pendiente descendente | NOT_VERIFIABLE |

Rechazo:

```text
discrimination:answers_not_in_question
grounding:observation_not_reliable_positive
grounding:osm_mismatch
```

O5 pertenece a C1 y fue reutilizado para C2. La descripción original ya indica que
la calle asciende y menciona una zona más iluminada. «Túnel» no queda respaldado
por una observación positiva verificable.

## Estados

| Caso | ASK_GENERATED | CONTRACT_VALID | PERCEPTUALLY_APPROVED | POTENTIALLY_DISCRIMINATIVE | GEOGRAPHICALLY_EFFECTIVE |
|---|---|---|---|---|---|
| H29 | sí | no | no | no | no |
| H36 | sí | no | no | no | no |

Ninguna pregunta es elegible para respuesta humana o revisión de aprobación.

## Recursos

- cargas: 1;
- inferencias: 2/2;
- tokens: H29 382, H36 358;
- carga: 93.264,353 ms;
- generación acumulada: 76.306,759 ms;
- supervisor total: 193.838,734 ms;
- pico GPU: 17.898 MiB;
- retries/fallback: 0/0.

## Fallo restante y corrección mínima

El filtrado de aliases impide enviar `commercial`, pero el modelo continúa
seleccionando aliases OSM de otro candidato y formulando ASK con observaciones
`NOT_VERIFIABLE`. También llena el campo `answer` de 50 caracteres con frases
demasiado largas, que terminan incompletas.

La corrección mínima para un próximo intento es de preparación/prompt, no relajar
V9b:

1. enviar `osm_evidence=[]` para comparaciones puramente visuales;
2. indicar que cualquier `NOT_VERIFIABLE` obliga a STOP/ABSTAIN;
3. limitar cada respuesta A/B a una etiqueta completa de <=30 caracteres;
4. añadir una lista explícita de rasgos conocidos prohibidos derivada de la
   descripción, sin usar GT;
5. ejecutar primero un único caso nuevo y no repetir H29/H36.

No se autoriza otra inferencia en esta fase.
