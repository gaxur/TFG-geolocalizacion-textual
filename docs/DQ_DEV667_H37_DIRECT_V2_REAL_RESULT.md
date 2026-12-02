# DQ-DEV.6.67: piloto multimodal H37 Direct V2

## Resultado

```text
H37_DIRECT_V2_ASK_GENERATED_ANTI_COPY_PASS_DISCRIMINATION_FAIL
```

Se ejecutó una inferencia multimodal conjunta con dos imágenes reales. Retirar la
descripción original del prompt evitó la copia observada en Direct V1. Sin embargo,
Qwen eligió como diferencia la posición de una persona caminando, un elemento
temporal, y su propio campo `reason` indicó ambigüedad/coexistencia. El ASK fue
rechazado automáticamente.

No hubo retry, reescritura, revisión perceptual ni respuesta humana.

## Preflight

- GPU libre en dos comprobaciones;
- snapshot/modelo e imagen Docker exactos;
- I1/I2 y asociaciones verificadas;
- dos imágenes montadas en una misma solicitud;
- prompt sin descripción ni historial;
- descripción solo en contexto host de novedad;
- XGrammar envelope plano completed/EOS/terminated;
- validate-only PASS;
- sin GT, OSM, coordenadas, ranks o scores en prompt.

## Inferencia

```text
model loads: 1
multimodal inferences: 1
images: 2
input tokens: 1278
output tokens: 260/512
model load: 97.069,625 ms
generation: 27.588,516 ms
supervisor: 147.250,137 ms
peak GPU: 17.436 MiB
retries/fallback: 0/0
```

## JSON exacto

```json
{
  "action": "ASK",
  "alternative_A": "Una persona caminando en la acera de una",
  "alternative_B": "Una persona caminando en el centro de la",
  "candidate_A": "C1",
  "candidate_B": "C2",
  "evidence_A": "Una persona caminando en la acera de una calle con edificios a ambos lados",
  "evidence_B": "Una persona caminando en el centro de una calle empedrada con edificios a ambos lados",
  "image_A": "I1",
  "image_B": "I2",
  "neutral_answer": "No puedo determinarlo",
  "public_question": "¿Dónde se encuentra la persona caminando en cada imagen: en la acera de una calle o en el centro de una calle empedrada?",
  "reason": "AMBIGUOUS_OR_COEXISTENT_FEATURES",
  "visual_difference": "La posición relativa de la persona respecto al pavimento y los edificios es diferente: en I1 está en"
}
```

## ASK y evidencias

ASK generado: sí.

Evidencia A:

> Una persona caminando en la acera de una calle con edificios a ambos lados

Evidencia B:

> Una persona caminando en el centro de una calle empedrada con edificios a ambos
> lados

Diferencia propuesta:

> La posición relativa de la persona respecto al pavimento y los edificios es
> diferente: en I1 está en

La diferencia termina truncada semánticamente y depende de una persona temporal.

## Pregunta y alternativas

Pregunta:

> ¿Dónde se encuentra la persona caminando en cada imagen: en la acera de una calle
> o en el centro de una calle empedrada?

Alternativas:

- A: `Una persona caminando en la acera de una`
- B: `Una persona caminando en el centro de la`
- neutral: `No puedo determinarlo`

Las alternativas no aparecen literalmente completas en la pregunta y terminan en
preposiciones/artículos incompletos.

## Validación

```text
ask:reason_not_none
grounding:evidence_A_temporary
grounding:evidence_B_temporary
question:alternative_A_not_literal
question:alternative_B_not_literal
question:proxy_or_internal
```

La referencia «cada imagen» también viola la frontera pública.

## Hipótesis separadas

### A: reducción de copia

```text
SUPPORTED
```

Las evidencias A/B ya no reproducen la descripción original. Retirar el contexto
textual del prompt corrigió el patrón de copia de Direct V1.

### B: discriminación visual

```text
REFUTED
```

La diferencia es léxicamente distinta, pero no científicamente válida:

- usa una persona temporal;
- depende de posición circunstancial;
- el modelo la marca `AMBIGUOUS_OR_COEXISTENT_FEATURES`;
- no es una característica permanente de ubicación;
- pregunta y alternativas incumplen literalidad/seguridad.

El archivo `hypothesis-analysis.json` marcó inicialmente B=true porque medía solo
diferencia léxica. Se conserva como telemetría histórica; esta evaluación
contractual independiente prevalece y no modifica el artefacto.

## Estados

| Estado | Valor |
|---|---|
| ASK_GENERATED | sí |
| SCHEMA_VALID | sí |
| GROUNDING_VALID | no |
| CONTRACT_VALID | no |
| PERCEPTUALLY_APPROVED | no |
| POTENTIALLY_DISCRIMINATIVE | no |
| GEOGRAPHICALLY_EFFECTIVE | no evaluado |
| Respuesta humana permitida | no |

## Próximo paso mínimo

No repetir H37 automáticamente. La hipótesis anti-copia está validada, pero el
modelo aún prioriza diferencias temporales. Una revisión futura debe conservar el
prompt pixels-only y reforzar por schema/decodificación que evidence_A/B y
visual_difference no describan personas/vehículos/estado temporal, además de hacer
alternativas completas. Debe seguir permitiendo STOP/ABSTAIN y requiere nueva
autorización.

Package:
`/tmp/opencode/dq-dev667-h37-direct-v2-run-v1/review-package.json`.
