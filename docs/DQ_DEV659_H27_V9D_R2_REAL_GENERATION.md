# DQ-DEV.6.59: generación real H27 V9d-r2

## Resultado

```text
H27_V9D_R2_ASK_GENERATED_LITERALITY_VALIDATION_REJECTED
```

Qwen3-VL-8B seleccionó correctamente K1 y generó una pregunta coherente con el
contraste arquitectónico. La validación semántica/grounding no produjo errores.
La salida fue rechazada exclusivamente porque las alternativas no aparecen
literalmente completas en la pregunta pública.

No se reescribió la pregunta, no hubo retry y no se solicitó respuesta humana.

## Preflight

- GPU libre en dos comprobaciones;
- snapshot Qwen e imagen Docker verificados;
- manifest/request/catálogo K1 exactos;
- tres percepciones reutilizadas y verificadas por hash;
- cero percepciones ejecutadas;
- validate-only PASS;
- sin GT, OSM, coordenadas, CT2L o imágenes en la llamada generativa.

Autorización SHA:
`852fe02a1f0562dce22b40edcc2a3b6787c6fcdef62707e2e9a44243ba361d64`.

## Inferencia

```text
model loads: 1
generation inferences: 1
perception inferences: 0
input tokens: 382
output tokens: 130/384
generation latency: 13.919,112 ms
model load: 94.065,738 ms
supervisor total: 129.140,415 ms
peak GPU: 17.124 MiB
retries/fallback: 0/0
```

## JSON exacto generado

```json
{
  "action": "ASK",
  "alternative_A": "¿El edificio es de fachada continua?",
  "alternative_B": "¿El edificio es de esquina?",
  "contrast_ref": "K1",
  "neutral_answer": "No puedo determinarlo",
  "public_question": "¿El edificio es de fachada continua o de esquina?",
  "reasoning_summary": "El contraste K1 es relevante, plausiblemente contestable y presenta una configuración arquitectónica observable en la descripción. La pregunta es natural, breve"
}
```

## Contraste y evidencias

K1:

| Grupo | Valor | Candidatos | Evidencias | Base visual |
|---|---|---|---|---|
| A | continuous_frontage | C2 | E6 | Fachada continua sin interrupciones |
| B | corner_building | C1, C3 | E2, E4 | Edificio en esquina observado desde dos candidatos |

Confidence y plausibility: HIGH.

El modelo seleccionó K1 correctamente. No inventó otro contraste, candidato o
evidencia.

## Validación

Fallos exactos:

```text
question:alternative_A_not_literal
question:alternative_B_not_literal
```

No hubo fallos de:

- contrast_ref;
- correspondencia semántica A/B;
- grounding;
- novedad;
- grupos;
- seguridad/proxy;
- temporales;
- JSON/schema.

La causa es de representación: A y B son preguntas independientes con signos
`¿...?`, mientras `public_question` fusiona su contenido. Ninguna alternativa
completa es substring literal de la pregunta pública.

## Estados

| Estado | Valor |
|---|---|
| ASK_GENERATED | sí |
| CONTRAST_REF_VALID | sí |
| SEMANTICALLY_GROUNDED | sí |
| CONTRACT_VALID | no |
| PERCEPTUALLY_APPROVED | no |
| POTENTIALLY_DISCRIMINATIVE | no acreditado por contrato |
| GEOGRAPHICALLY_EFFECTIVE | no evaluado |
| Respuesta humana permitida | no |

## Corrección mínima propuesta

No relajar literalidad ni reescribir automáticamente. Una siguiente revisión del
schema debe definir A/B como frases nominales/declarativas sin signos de pregunta,
por ejemplo con un patrón que prohíba `¿` y `?`. Qwen seguirá seleccionando K y
redactando alternativas/pregunta; el host seguirá limitándose a validar.

La salida actual no debe presentarse al usuario ni reutilizarse para CT2L E1.

Package:
`/tmp/opencode/dq-dev659-h27-v9d-r2-run-v1/review-package.json`.
