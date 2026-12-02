# DQ-DEV.6.60: generación H27 V9d-r3

## Resultado

```text
H27_V9D_R3_ASK_PARSEABLE_SCHEMA_VALIDATION_REJECTED
```

V9d-r3 consiguió que Qwen generase alternativas declarativas sin signos de
interrogación. Sin embargo, la salida cerró prematuramente un objeto ASK incompleto,
omitió tres campos obligatorios y agotó el presupuesto generando whitespace. El
JSON es parseable, pero no supera el schema.

No se reescribió ni reparó la salida y no hubo retry.

## JSON exacto

Contenido semántico antes del whitespace:

```json
{
  "action": "ASK",
  "alternative_A": "El edificio es de fachada continua",
  "alternative_B": "El edificio es de esquina",
  "public_question": "¿El edificio es de fachada continua o de esquina"
}
```

Campos obligatorios ausentes:

- `contrast_ref`;
- `neutral_answer`;
- `reasoning_summary`.

Además, `public_question` no termina con `?`.

El raw consumió 384/384 tokens porque, tras `}`, produjo saltos de línea/espacios
hasta agotar el límite.

## Alternativas

- A: `El edificio es de fachada continua`;
- B: `El edificio es de esquina`.

Ambas cumplen el objetivo r3 de ser frases declarativas sin `¿` o `?`. La
validación de literalidad no llegó a ejecutarse porque falló primero el schema.

## Validación

```text
JSON parseable: sí
Schema: FAIL
contrast_ref: ausente
neutral exacto: ausente
reasoning_summary: ausente
pregunta simple completa: no evaluada; falta '?'
grounding K1: no evaluado
literalidad: no evaluada
```

Reason code persistido:

```text
schema: object is not valid under any configured branch
```

## Recursos

- cargas: 1;
- inferencias: 1;
- input: 354 tokens;
- output: 384/384 tokens;
- carga: 96.906,623 ms;
- generación: 37.794,813 ms;
- supervisor: 157.186,466 ms;
- pico GPU: 17.208 MiB;
- percepciones: 0;
- retries/fallback: 0/0.

## Estados

| Estado | Valor |
|---|---|
| ASK_GENERATED | sí |
| JSON_COMPLETE | sí |
| SCHEMA_VALID | no |
| CONTRACT_VALID | no |
| PERCEPTUALLY_APPROVED | no |
| POTENTIALLY_DISCRIMINATIVE | no acreditado |
| GEOGRAPHICALLY_EFFECTIVE | no evaluado |
| Respuesta humana permitida | no |

## Corrección mínima propuesta

No relajar schema ni completar campos en host. Una siguiente revisión debe reducir
la salida ASK:

- eliminar `reasoning_summary`, que no se publica;
- usar un discriminador estructural simple para ASK/STOP/ABSTAIN en lugar de un
  `oneOf` complejo si XGrammar no garantiza sus `required`;
- mantener `contrast_ref`, A/B declarativas, neutral y pregunta como obligatorios;
- conservar el límite de 384 o medir 512 solo tras compactar.

Qwen continuará seleccionando K1 y redactando alternativas/pregunta. Requiere nueva
revisión y autorización; no repetir automáticamente esta inferencia.

Package:
`/tmp/opencode/dq-dev660-h27-v9d-r3-run-v1/review-package.json`.
