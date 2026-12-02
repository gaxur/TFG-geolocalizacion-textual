# DQ-DEV.6.57: campaña incremental H27 V9d

## Resultado

```text
H27_V9D_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED
```

La campaña desbloqueó la cobertura visual: las dos nuevas percepciones fueron
válidas y, combinadas con la percepción rank 12 reutilizada, produjeron seis
observaciones positivas en tres candidatos. El host permitió la tercera inferencia.

Qwen3-VL seleccionó evidencias, grupos, alternativas y redactó una pregunta, pero
la salida fue rechazada por incoherencia discriminativa y grounding. No se publicó
ni se solicitó respuesta humana.

## Percepción rank 1

Imagen `1077819482712344`, candidato C1 rank 1.

```text
input: 1057 tokens
output: 179/384
latencia: 19.594,625 ms
JSON/schema: PASS
```

Observaciones:

- `open_space=broad_open_space`;
- `building_configuration=corner_building`.

Ambas OBSERVED, permanentes, perspectiva NONE y confianza HIGH.

## Percepción rank 2

Imagen `633353605560805`, candidato C2 rank 2.

```text
input: 1057 tokens
output: 179/384
latencia: 17.250,608 ms
JSON/schema: PASS
```

Observaciones:

- `road_grade=level`;
- `building_configuration=continuous_frontage`.

Ambas OBSERVED, permanentes, perspectiva NONE y confianza HIGH.

## Percepción reutilizada rank 12

Imagen `164032475645528`, candidato C3 rank 12. No se repitió inferencia.

Observaciones reutilizadas con lineage/hash verificados:

- `road_grade=level`;
- `building_configuration=corner_building`.

## Contrastes disponibles

Catálogo: seis observaciones, tres candidatos cubiertos.

Contraste fiable existente:

```text
building_configuration
A: corner_building -> C1, C3
B: continuous_frontage -> C2
```

El host solo confirmó que existía al menos un contraste y entregó todo el catálogo.
No seleccionó la pregunta final.

## Generación Qwen

La tercera inferencia sí se ejecutó:

```text
input: 575 tokens
output: 165/384
latencia: 15.536,180 ms
```

Pregunta exacta:

> ¿La calle tiene pendiente leve o es completamente plana?

Alternativas:

- A: `La calle tiene pendiente leve`
- B: `La calle es completamente plana`
- neutral: `No puedo determinarlo`

Evidencias seleccionadas por Qwen:

- E1: C3, `road_grade=level`;
- E5: C2, `road_grade=level`.

Grupos generados:

- A: C3, C2;
- B: C1, C2.

## Rechazo automático

```text
discrimination:identical_values
discrimination:overlapping_groups
grounding:alternative_A_mismatch
question:alternative_B_not_literal
```

Causas:

1. E1 y E5 tienen el mismo valor `level`; no forman contraste.
2. C2 aparece en los grupos A y B.
3. «pendiente leve» no está respaldada por ninguna evidencia seleccionada.
4. La alternativa B completa no aparece literalmente: la pregunta dice
   «es completamente plana», no «La calle es completamente plana».

No se corrigió ni reescribió la pregunta.

## Estados

| Estado | Valor |
|---|---|
| ASK_GENERATED | sí |
| CONTRACT_VALID | no |
| PERCEPTUALLY_APPROVED | no |
| POTENTIALLY_DISCRIMINATIVE | no |
| GEOGRAPHICALLY_EFFECTIVE | no evaluado |
| Respuesta humana permitida | no |

## Recursos

- cargas: 1;
- inferencias físicas: 3/3;
- percepción reutilizada: 1, cero inferencias;
- tokens nuevos: 179 + 179 + 165 = 523/1.152;
- carga: 98.562,389 ms;
- inferencias: 52.381,413 ms;
- supervisor total: 174.377,114 ms;
- pico GPU: 17.420 MiB;
- retries/fallback: 0/0.

## Próximo paso mínimo

No repetir esta campaña automáticamente. El fallo restante ya no es cobertura ni
percepción: es la selección generativa incoherente. Una futura corrección debe
mantener a Qwen como selector/redactor, pero compactar el contrato para que cada
grupo quede ligado estructuralmente a una evidence_ref y su value, impidiendo
grupos solapados y valores idénticos por schema. Requiere nueva variante/revisión y
autorización. No se debe pedir respuesta humana a esta pregunta.
