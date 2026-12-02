# DQ-DEV.6.50: primera pregunta real V9b sobre H31

## Resultado

```text
H31_V9B_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED
```

Se ejecutó una carga y una inferencia Qwen3-VL-8B con dos fotografías Mapillary
reales de dos candidatos CT2L distintos. El modelo generó un ASK estructurado, pero
V9b lo rechazó. No se publicó la pregunta, no se pidió respuesta humana y no hubo
retry, fallback, CT2L E1 o GT.

## Pregunta raw exacta

> ¿La fachada del edificio es de color beige con piedra gris en la planta baja, o
> de color rojo con piedra gris en la planta baja?

Alternativas raw:

- A: `La fachada del edificio es de color beige con pied`
- B: `La fachada del edificio es de color rojo con pied`
- neutral: `Ambas, ninguna o no puedo comprobarlo`

Las alternativas quedaron semánticamente cortadas como `pied`, aunque el JSON sí
cerró. Por ello tampoco aparecen literalmente en la pregunta.

## Evidencia propuesta

| Grupo | Candidato | Rank | Imagen | Claim del modelo |
|---|---|---:|---|---|
| A | `...R0013_C0002` | 2 | Mapillary `325716336550397` | fachada, `NOT_VERIFIABLE`, O1 |
| B | `...R0008_C0002` | 3 | Mapillary `284824823192165` | fachada, `NOT_VERIFIABLE`, O2 |

Hashes de imagen:

- I1: `66b2c0ab1c5eeb8cf9e8ffb3a108b6719d9162f192356e8ce664afda59b7ae62`;
- I2: `97a4c4ba5cc2c347c5b4749f3e638fe1c2403c64e1dd9f61e4027356bb021c85`.

## Rechazo automático

```text
discrimination:answers_not_in_question
grounding:observation_not_reliable_positive
grounding:osm_feature_family_mismatch
grounding:osm_mismatch
question:target_already_known
```

Interpretación:

1. Ambas observaciones fueron autoetiquetadas `NOT_VERIFIABLE`; no pueden sustentar
   una diferencia positiva.
2. O1/O2 son evidencia OSM `commercial`, incompatible con `FACADE_FORM`.
3. O2 pertenece a C1, no a C2, por lo que existe mismatch candidato-OSM.
4. La descripción H31 ya menciona fachada beige y piedra gris; la pregunta no es
   novedosa.
5. Las respuestas A/B truncadas no están incluidas literalmente en la pregunta.

## Estados

| Estado | Valor |
|---|---|
| `ASK_GENERATED` | true |
| `CONTRACT_VALID` | false |
| `PERCEPTUALLY_APPROVED` | false |
| `POTENTIALLY_DISCRIMINATIVE` | false |
| `GEOGRAPHICALLY_EFFECTIVE` | false |

No procede revisión perceptual para aprobación ni interacción humana. El package
se conserva únicamente para revisar el rechazo:

`/tmp/opencode/dq-dev650-h31-v9b-run-v1/review-package.json`.

## Recursos

- output tokens: 375/512;
- carga: 94.592,086 ms;
- generación: 39.314,026 ms;
- telemetría total worker: 135.001,181 ms;
- supervisor: 156.180,500 ms;
- pico GPU: 17.792 MiB;
- retries/fallback: 0/0.

## Corrección mínima propuesta

No modificar V9b con H31. Para el siguiente caso development:

1. eliminar de los aliases OSM las familias `commercial` cuando el objetivo sea
   `FACADE_FORM`, o permitir array vacío;
2. exigir que el modelo use `OBSERVED` antes de formular ASK; ya lo exige el gate,
   por lo que no se debe relajar;
3. elegir un caso cuya descripción no enumere ya las diferencias visuales
   principales; H29 es el siguiente candidato preparado;
4. mantener alternativas cortas y literales para evitar truncamiento interno.

No se autoriza ni ejecuta automáticamente H29.
