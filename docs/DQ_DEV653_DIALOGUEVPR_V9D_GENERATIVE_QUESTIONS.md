# DQ-DEV.6.53: V9d con preguntas generadas por Qwen3-VL

## Resultado

```text
V9D_GENERATIVE_QUESTION_PIPELINE_CPU_READY_H27_CAMPAIGN_PENDING_AUTHORIZATION
```

V9d reutiliza la percepción independiente y asociaciones host de V9c, pero
devuelve a Qwen3-VL la responsabilidad de elegir la diferencia, agrupar candidatos,
crear alternativas y redactar la pregunta. No existen plantillas de preguntas en
V9d.

## Arquitectura

```mermaid
flowchart LR
    E0[CT2L E0: 253] --> S[Selección host de candidatos]
    S --> P1[Qwen percepción I1]
    S --> P2[Qwen percepción I2]
    P1 --> F[Host: asociación, fiabilidad y novedad]
    P2 --> F
    F -->|sin contraste| STOP[STOP sin tercera inferencia]
    F -->|catálogo fiable| G[Qwen selecciona y redacta]
    G --> V[Validador V9d independiente]
    V -->|válida| Q[Pregunta pendiente de revisión perceptual]
    Q --> A[Respuesta humana]
    A --> T[Qwen textual + CT2L E1]
```

## Componentes reutilizados

- schema/prompt de percepción V9c;
- `VisualContextBuilderV9c` para bytes y asociaciones;
- `associate_perceptions` y `known_values`;
- `QuestionPolicyPort` y `FreeTextDialogueExecutor`;
- ranking exhaustivo y persistencia E0/E1 existentes.

V9c permanece byte-exacta y su formulador determinista no se usa en V9d.

## Contrato generativo

`research/dialoguevpr_visual_v9d.py` materializa un catálogo compacto de
observaciones ya filtradas. Cada fila contiene:

- `evidence_ref` opaco;
- alias de candidato;
- familia y valor visual;
- base visual;
- confianza;
- rank convertido a plausibilidad `HIGH/MEDIUM`;
- hash/perception lineage para auditoría.

No expone score numérico, ID real, OSM, GT o píxeles en la llamada generativa.

Qwen debe devolver:

```text
action
selected_evidence[2]
groups A/B
alternatives A/B (<=40 caracteres)
neutral_answer
public_question
reasoning_summary no publicable
```

Qwen decide libremente rasgo, evidencias, grupos, alternativas y redacción. También
puede emitir STOP/ABSTAIN. `reasoning_summary` solo aporta auditoría breve y nunca
se publica.

## Validación independiente

El host comprueba después de generar:

- refs existentes y dos candidatos distintos;
- misma familia y valores positivos diferentes;
- correspondencia evidencia-grupo;
- alternativa compatible con el valor observado;
- novedad contra descripción e historial;
- alternativas completas y literales en la pregunta;
- grupos no solapados;
- pregunta simple, sin proxies/internos/temporales;
- neutral exacto.

No se relajan gates para obtener ASK. Si el catálogo no cubre dos candidatos, el
adaptador devuelve STOP antes de la inferencia generativa.

## Integración

`VisualV9dQuestionPolicyAdapter` implementa `QuestionPolicyPort`. Tras una pregunta
válida, el bucle existente preserva respuesta humana literal, reformulación, CT2L
E1 completo y siguiente decisión. No se simulan respuestas.

## Pruebas CPU

Los fixtures validan:

- ASK libre generado por salida fixture Qwen;
- ausencia de catálogo/templates de preguntas en V9d;
- evidencia desconocida, grupos incorrectos y referencias a imagen rechazados;
- alternativas incompletas/no literales rechazadas;
- observaciones redundantes y no verificables fuera del catálogo;
- STOP generado por el modelo;
- E0→respuesta literal→E1 y STOP por rasgo ya conocido;
- V8/V9a/V9b/V9c/V10/V11/V12 byte-exactos.

Resultado relacionado: `42 passed`.

## Campaña H27

Fuente: package H27 V9c ya congelado, con candidatos ranks 3 y 12 y dos imágenes
D112 aceptadas. Orden condicional:

```text
perception:I1
perception:I2
host:filter_compare
generation:question_if_eligible
```

Si las dos percepciones no dejan contraste fiable/nuevo, se emite STOP y no se
consume la tercera inferencia.

Artefactos:

```text
/tmp/opencode/dq-dev653-h27-v9d-preparation-v1/
manifest: 584aed5bf45aea0d956199770c4226ca44c81b9a0db3018367ea1ee11614b5e6
authorization request: b0ed5c21af2ea368ad17b1e2139f254852d77c7b9dcb18886fae99473b7fa5a1
generation template: 2728522372e595cb5db0bfe7df366c377273e85db7977f3a66703c7db76b4df3
```

## Presupuesto pendiente

```text
Qwen3-VL-8B-Instruct
1 carga
2 percepciones independientes x 256 tokens
0 o 1 generación de pregunta x 384 tokens
máximo 3 inferencias / 896 tokens nuevos
0 retries / fallback / batching
```

Presupuesto efectivo: 0 cargas, 0 inferencias. V9d está deshabilitada por defecto.

## Próximo paso

Revisar la campaña y autorizar explícitamente H27 V9d. Tras ejecutarla, una pregunta
contractualmente válida seguirá necesitando revisión perceptual antes de pedir una
respuesta humana. No ejecutar CT2L E1 hasta recibir esa respuesta real.
