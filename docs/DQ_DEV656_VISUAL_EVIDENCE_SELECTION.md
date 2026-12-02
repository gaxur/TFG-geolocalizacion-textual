# DQ-DEV.6.56: selección de evidencias visuales para V9d

## Resultado

```text
NO_CONFIRMED_TWO_CANDIDATE_CONTRAST_YET
H27_INCREMENTAL_PERCEPTION_PREPARED_NOT_AUTHORIZED
```

La auditoría CPU no encontró ningún caso permitido que ya combine ranking
exhaustivo, dos fotografías aceptadas y observaciones V9d positivas comparables en
dos candidatos. No se fabricó un contraste ni se materializó un request generativo.

Sí se identificó el incremento mínimo con mejor probabilidad: dos fotografías H27
adicionales, D112 aceptadas, de los candidatos CT2L ranks 1 y 2, nunca inferidas por
V9d. La percepción válida existente del rank 12 se reutiliza sin nueva inferencia.

## Casos inspeccionados

| Caso | Ranking | Candidatos con foto aceptada | Candidatos con percepción V9d positiva | Estado |
|---|---|---:|---:|---|
| H26 | 253 | 2 | 0 | necesita percepciones |
| H27 | 253 | 4 | 1 | seleccionado para incremento |
| H30 | Top-100 | 0 | 0 | inelegible |
| H32 | Top-100 | 0 | 0 | inelegible |
| H33 | 253 | 1 | 0 | cobertura insuficiente |
| H34 | Top-100 | 0 | 0 | inelegible |
| H35 | Top-100 | 0 | 0 | inelegible |
| H37 | 253 | 2 | 0 | necesita percepciones |

No se inspeccionaron H28/H29/H31/H36, H38-H61 o I01-I20 para seleccionar el
piloto.

## Reutilización de outputs

Reutilizable con schema exacto V9d:

- H27 rank 12, imagen `164032475645528`;
- percepción SHA `1ac2fb31f3761f6574271e2d9971c8879a185906b4a37714759b4250cce86a99`;
- `road_grade=level` y `building_configuration=corner_building`, ambas OBSERVED,
  permanentes, perspectiva NONE y confianza HIGH.

No reutilizable como evidencia positiva:

- H27 rank 3: percepción válida pero sin observaciones;
- raw DQ-DEV.6.54: JSON incompleto;
- outputs overlap históricos: clasifican `different_scene`, no family/value;
- preguntas V6/V7/V8: no son percepciones independientes;
- D111/D112: calidad/representatividad, no semántica visual;
- claims de imágenes de referencia: no corresponden a candidatos comparables.

## Fotografías seleccionadas

### H27 rank 1

- candidato `...R0011_C0011`;
- imagen `1077819482712344`;
- SHA `73e92f80a032afcfc382976c876bd699504c407c2cb03bd6009fb763a0fef7f5`;
- D112 `final_accept`, representativa, relevante y técnicamente aceptable;
- proxy exterior compatible, distancia superficial 13,62 m;
- estado: requiere percepción V9d.

### H27 rank 2

- candidato `...R0009_C0010`;
- imagen `633353605560805`;
- SHA `a86da6dbda80cfaa0e3e83f50763fa4d089d0d59c271ef884b68ad63acd32390`;
- D112 `final_accept`, representativa, relevante y técnicamente aceptable;
- cámara interior de celda;
- estado: requiere percepción V9d.

No se reutiliza la falta de rasgos de ninguna fotografía como ausencia.

## Catálogo discriminativo

Artefacto:

`/tmp/opencode/dq-dev656-visual-evidence-v1/catalogue.json`

Contiene ranks/scores solo en host, fotografía/hash, estado de percepción,
procedencia, cobertura, observaciones válidas reutilizadas e incertidumbre. Declara:

```text
confirmed positive candidates: 1
contrast ready: false
```

Por tanto, el request generativo queda bloqueado hasta observar un contraste real.

## Campaña pendiente

```text
/tmp/opencode/dq-dev656-visual-evidence-v1/
manifest SHA: b6c2a617dc830b093bcbb6d5e3dbb238bd8cea7cfd652c0bed21d70284ddf06e
```

Orden:

```text
percepción nueva rank 1
percepción nueva rank 2
combinar con percepción reutilizada rank 12
filtrar/contrastar en host
generación Qwen condicional solo si hay dos candidatos positivos
```

Cada request perceptual contiene una imagen opaca, schema y prompt. No contiene
candidato, rank, score, OSM, coordenadas o GT.

## Presupuesto GPU mínimo futuro

```text
1 carga Qwen3-VL-8B
2 percepciones nuevas x 384 tokens
0 o 1 generación Qwen x 384 tokens
máximo 3 inferencias / 1.152 tokens
0 retries / fallback / batching
```

Presupuesto efectivo: 0 cargas, 0 inferencias. No se ejecutó GPU.

## Próximo paso

Revisar y autorizar únicamente la campaña incremental H27. Si ranks 1/2 no
producen observaciones positivas comparables con otro candidato, detenerse sin
generación. Si aparece contraste, Qwen V9d seleccionará y redactará la pregunta;
el host no decidirá la pregunta final.
