# DQ-DEV.6.54: primera ejecución real V9d H27

## Resultado

```text
H27_V9D_STOP_PERCEPTION_VALIDATION_FAILED
```

Se cargó Qwen3-VL-8B una vez y se ejecutaron las dos percepciones independientes
autorizadas. Ambas agotaron 256 tokens y quedaron como JSON incompleto. El host no
promovió observaciones parciales, devolvió STOP y no ejecutó la tercera inferencia
generativa.

No se generó ninguna pregunta mediante plantilla ni modelo.

## Estado GPU y preflight

- GPU sin procesos compute en dos comprobaciones separadas;
- imagen XGrammar `0e7d364e...8f7df` verificada;
- snapshot Qwen `c6546ea3...f7abe` verificado;
- dos imágenes/hashes H27 verificados;
- inputs perceptuales sin candidato, rank, score, OSM, coordenadas o GT;
- validate-only PASS antes de consumir autorización.

Autorización SHA:
`37b12267a2cf7210a3e21cce70be992de6d99265fbac497dc2b7e19172594676`.

## Percepción I1

Imagen Mapillary `1073198773173279`.

```text
input tokens: 1047
output tokens: 256/256
latencia: 27.380,749 ms
resultado: JSONDecodeError / string sin terminar
```

El fragmento raw comenzó correctamente y alcanzó a proponer:

- `open_space=broad_open_space`, marcado `permanent=false`;
- `building_configuration=continuous_frontage`, OBSERVED/permanent;
- `intersection_form=crossroads`, incompleto al truncarse.

Ninguna se promovió a percepción validada.

## Percepción I2

Imagen Mapillary `164032475645528`.

```text
input tokens: 791
output tokens: 256/256
latencia: 24.754,427 ms
resultado: JSONDecodeError / objeto incompleto
```

El fragmento raw alcanzó a proponer:

- `road_termination=ends_at_building`, marcado `permanent=false`;
- `building_configuration=corner_building`, OBSERVED/permanent;
- `intersection_form=t_junction`, marcado `permanent=false`;
- una cuarta observación no completada.

Ninguna se promovió a percepción validada.

## Comparación y generación

La comparación host no se ejecutó porque no existían dos percepciones válidas. Los
fragmentos sugieren un posible contraste `continuous_frontage` frente a
`corner_building`, pero utilizarlo habría supuesto reparar/promover JSON incompleto.

La inferencia generativa condicional no se ejecutó:

```text
physical inferences consumed: 2/3
question generation inferences: 0/1
question: none
alternatives: none
```

STOP exacto:

```json
{"status":"STOP","reason":"PERCEPTION_VALIDATION_FAILED"}
```

## Recursos

- carga del modelo: 91.566,957 ms;
- percepciones acumuladas: 52.135,175 ms;
- supervisor total: 166.787,590 ms;
- pico GPU reportado: 17.420 MiB;
- retries/fallback/batching: 0/0/no.

## Validación y revisión

| Estado | Resultado |
|---|---|
| Percepción I1 válida | no |
| Percepción I2 válida | no |
| Contraste elegible | no evaluado |
| Tercera inferencia | no ejecutada |
| ASK generado | no |
| Revisión perceptual | no aplicable |
| Respuesta humana permitida | no |
| Efectividad geográfica | no evaluada |

Package:
`/tmp/opencode/dq-dev654-h27-v9d-run-v1/review-package.json`.

## Corrección mínima propuesta

No modificar V9c/V9d bajo esta ejecución. Para una campaña nueva:

1. crear un contrato perceptual V9d específico con máximo dos observaciones y
   `visual_basis_es` de máximo 60 caracteres; o
2. mantener el schema y autorizar más de 256 tokens por percepción.

La primera opción reduce coste y evita que el modelo enumere cuatro observaciones.
Necesita nueva variante de contrato/prompt y nueva autorización. No se debe repetir
I1/I2 automáticamente ni ejecutar la generación sobre raw incompleto.
