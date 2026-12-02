# DQ-DEV.6.63: percepción holística H37

## Resultado

```text
H37_HOLISTIC_PERCEPTIONS_VALID_STOP_NO_ADMITTED_CONTRAST
```

Se ejecutaron dos percepciones Qwen3-VL-8B sobre los candidatos H37 ranks 1 y 2.
Ambas produjeron observaciones positivas, permanentes, scope `observer_space`,
coverage suficiente y perspectiva NONE. La matriz conservadora no encontró una
pareja incompatible. No se preparó ni ejecutó generación V9d-r4.

## Ontología holística

Referente: espacio transitable inmediato donde está la cámara.

Valores:

- `covered_pedestrian_passage`: tramo inmediato estructuralmente cubierto;
- `open_air_pedestrian_corridor`: tramo peatonal inmediato al aire libre;
- `enclosed_street_canyon`: corredor inmediato flanqueado/cerrado por edificios;
- `pedestrian_space_opening_into_square`: espacio inmediato que se abre
  positivamente hacia plaza;
- `multi_arm_intersection`: varios brazos locales positivamente visibles;
- `linear_street_corridor`: corredor local lineal positivamente observable.

No se usan ausencias. Cada observación exige `OBSERVED`, permanencia, confianza,
perspectiva y cobertura local.

## Matriz conservadora

| A | B | Estado | Motivo |
|---|---|---|---|
| covered passage | open-air corridor | incompatible | cerramiento superior del mismo tramo |
| multi-arm intersection | linear corridor | incompatible | topología local del mismo tramo |
| enclosed canyon | opens into square | ambiguo | una calle encajonada puede abrir a plaza |

Cualquier par no enumerado queda `cross_configuration_can_coexist`.

## Asociaciones H37

### Rank 1

- candidato `...R0016_C0014`;
- imagen `164032475645528`;
- SHA `f4b126b1...1862`;
- D112 strict interior, supported, final_accept, representativa/relevante.

### Rank 2

- candidato `...R0015_C0015`;
- imagen `1103156960095151`;
- SHA `8f68c788...eae7`;
- D112 strict interior, limited, final_accept, representativa/relevante.

Las asociaciones se reconstruyeron desde ranking exhaustivo y D112, no desde el
panel V7 antiguo.

## Percepción rank 1

```text
input: 807 tokens
output: 117/384
latencia: 13.552,581 ms
JSON/schema: PASS
```

Observación exacta:

```text
linear_street_corridor
OBSERVED / permanent / NONE / HIGH
LOCAL_SPACE_SUFFICIENT
```

Base visual raw:

> El tramo inmediato es una calle recta con edificios a ambos lados, sin intersecc

La frase termina truncada semánticamente, pero el JSON y valor estructurado están
completos. No se completa ni se interpreta «sin intersecc» como ausencia.

## Percepción rank 2

```text
input: 807 tokens
output: 218/384
latencia: 20.763,226 ms
JSON/schema: PASS
```

Observaciones:

```text
open_air_pedestrian_corridor
linear_street_corridor
```

Ambas OBSERVED, permanentes, NONE, HIGH y LOCAL_SPACE_SUFFICIENT.

Las bases visuales también terminan en fragmentos, pero no se reparan.

## Comparación CPU

Cobertura positiva en ambos lados: sí.

Contrastes rechazados:

1. `linear_street_corridor` frente a `linear_street_corridor`:
   `identical_value`.
2. `linear_street_corridor` frente a `open_air_pedestrian_corridor`:
   `cross_configuration_can_coexist`.

Una calle puede ser simultáneamente lineal y estar al aire libre. Comparar familias
distintas no crea por sí solo discriminación.

Contrastes admitidos: 0.

## GPU y recursos

- 1 carga;
- 2 inferencias;
- 335 tokens nuevos de 768;
- carga: 96.491,915 ms;
- I1: 13.552,581 ms;
- I2: 20.763,226 ms;
- supervisor: 152.999,178 ms;
- pico GPU: 17.302 MiB;
- cero retries/fallback/batching;
- cero generación de pregunta.

## Estado V9d-r4

No se materializa request generativo porque el catálogo admitido está vacío.

```text
generation prepared: false
generation executed: false
human answer permitted: false
```

## Evidencia adicional concreta que falta

Para H37 sería necesario observar positivamente en un lado:

- `covered_pedestrian_passage`, para contrastar con `open_air_pedestrian_corridor`;
  o
- `multi_arm_intersection`, para contrastar con `linear_street_corridor`.

I1 no produjo ninguna de esas observaciones. No se puede inferirlas ni su ausencia.

## Próximo paso mínimo

No repetir estas dos percepciones. Auditar si otra fotografía D112 aceptada de uno
de los mismos candidatos ofrece una perspectiva local suficiente para clasificar
`covered_pedestrian_passage` o `multi_arm_intersection`. Solo entonces preparar una
percepción adicional específica y, si aparece contraste positivo, V9d-r4.
