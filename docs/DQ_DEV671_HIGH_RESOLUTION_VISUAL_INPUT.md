# DQ-DEV.6.71: entrada panorámica y rectilínea para DialogueVPR

## Resultado

```text
VISUAL_INPUTS_PREPARED_WITH_1024_ASSETS_2048_BLOCKED
DIRECT_V3_CPU_CONTRACT_READY_GPU_NOT_AUTHORIZED
```

Se auditó la adquisición Mapillary, se preparó una variante Direct V3 independiente
y se materializaron tres representaciones reproducibles de H37. No se abrió red,
no se descargaron imágenes, no se cargaron modelos y no se ejecutó GPU.

## Resolución Mapillary realmente accesible

El cliente usa `GET https://graph.mapillary.com/{image_id}?fields=...` mediante
`MapillaryClient.image_metadata()`. La fotografía se descarga después desde la URL
HTTPS oficial devuelta por el campo solicitado; el cliente restringe el host a
`fbcdn.net` y no persiste la URL temporal.

Hechos comprobados:

| Nivel | Estado | Evidencia |
|---|---|---|
| `thumb_1024_url` | Accedido y conservado | Dos JPEG 1024×512 ya presentes en caché, con hashes DQ-DEV.6.70. |
| `thumb_2048_url` | Campo permitido por el cliente, no accedido en esta fase | `mapillary_coverage.py` lo admite y existe un uso previo independiente; H37 no tiene copia 2048 local. |
| Fuente 5660×2830 | Resolución declarada, descarga no demostrada | `width`/`height` del inventario describen la fuente, pero no existe un campo de original permitido ni una URL autorizada en el código auditado. |

Por tanto, la resolución máxima **realmente recuperada para H37** continúa siendo
1024×512. La máxima variante oficial demostrada por la implementación local es
`thumb_2048_url`, pero su disponibilidad para estos dos IDs y su dimensión efectiva
solo pueden verificarse mediante una solicitud API autorizada.

La autorización H26–H37 vigente fija `maximum_resolution_px=1024`. La existencia
de una credencial local no amplía ese permiso. Se creó una solicitud pendiente:

`config/dq_dev671_mapillary_2048_authorization.request.json`.

El adquiridor `scripts/acquire_dq_dev671_mapillary_2048.py` exige aprobación y
revisión expresa de la extensión 2048 antes de abrir red. Limita el alcance a los
dos IDs H37, dos descargas, cero reintentos y una caché nueva. No intenta ni
inventa una URL de fuente original.

## Representaciones materializadas

Raíz local:

`/tmp/opencode/dq-dev671-h37-visual-input-v1/`

Se reutilizan exclusivamente los bytes y perspectivas DQ-DEV.6.70:

| Configuración | Entradas por candidato | Cobertura | Finalidad |
|---|---:|---|---|
| `PANO` | 1 | Panorama equirectangular completo | Baseline de contexto completo. |
| `ATLAS_4` | 1 | Lámina 2×2 con yaw 0/90/180/270 | Probar geometría rectilínea manteniendo una entrada por candidato. |
| `MULTI_4` | 4 | Cuatro perspectivas complementarias | Medir aparte el efecto de varias entradas visuales. |

Cada atlas mide 2048×2048 porque empaqueta cuatro perspectivas 1024×1024 sin
reescalarlas. **No es una imagen fuente de alta resolución y no recupera detalle**.
Las etiquetas yaw solo garantizan orden y trazabilidad. No expresan norte ni una
equivalencia geográfica entre candidatos.

Las perspectivas rectilíneas reducen la distorsión equirectangular y, según la
inspección humana comunicada, facilitan observar fachadas, edificios y calles. El
desenfoque persiste por el límite 1024×512. La pasarela actual no permitió una
segunda inspección visual por el agente; no se inventaron diferencias semánticas.

No se acredita todavía una diferencia bilateral, permanente y prácticamente
exclusiva. Un rasgo fuera de una vista no se considera ausente de la ubicación.

## Política de selección y agrupación

`research/dialoguevpr_visual_input_v3.py` aplica una regla simétrica:

1. cada imagen pertenece a `candidate_group=A` o `candidate_group=B`;
2. `PANO` elige exactamente un panorama por grupo;
3. `ATLAS_4` elige exactamente una lámina completa por grupo;
4. `MULTI_4` exige exactamente yaw 0, 90, 180 y 270, en ese orden, para ambos;
5. rechaza cualquier registro que contenga GT, coordenadas, query, rank o score;
6. rechaza presupuestos asimétricos o vistas incompletas.

No se selecciona manualmente un yaw favorable. Las cuatro orientaciones cubren el
círculo completo y permanecen agrupadas como una sola observación panorámica por
candidato.

## Direct V3

`research/dialoguevpr_visual_direct_v3.py` es independiente y no modifica Direct
V1, Direct V2 ni V9d-r4.

Qwen conserva la responsabilidad de observar, seleccionar la diferencia, decidir
`ASK`/`STOP`/`ABSTAIN`, redactar alternativas y formular la pregunta. El prompt no
incluye descripción ni historial; el host los usa después solo para novedad.
No hay catálogo de rasgos, preguntas prefabricadas ni obligación de producir ASK.

El envelope plano contiene únicamente:

- `action` y `reason`;
- `evidence_A` y `evidence_B` positivas;
- `visual_difference`;
- `alternative_A` y `alternative_B`;
- `neutral_answer`;
- `public_question`.

La trazabilidad candidato-imagen pertenece al request host, no a campos que el
modelo pueda autoafirmar. El validador CPU comprueba schema, terminales, evidencia
distinta, alternativas distintas, pregunta completa, copia conocida, ausencia y
elementos temporales. Ya no exige que las alternativas aparezcan literalmente en
la pregunta. Como la coherencia semántica no puede certificarse con seguridad por
estas heurísticas, todo ASK queda pendiente de revisión semántica y perceptual.

El JSON Schema plano compiló correctamente con XGrammar y el tokenizer local de
Qwen3-VL-8B, sin cargar pesos ni GPU.

## Experimento controlado

El diseño separa tres factores:

| Comparación | Factor principal | Constante o cautela |
|---|---|---|
| `PANO-1024` vs `ATLAS_4-1024` | representación/proyección | Una entrada por candidato; el atlas cambia layout y píxeles efectivos, que deben registrarse. |
| `ATLAS_4-1024` vs `MULTI_4-1024` | número de entradas | Mismos cuatro derivados; cambian tokens y atención multimodal. |
| 1024 vs 2048 dentro de una misma configuración | resolución fuente | Solo después de adquirir 2048; no mezclar con cambio de representación. |

Modelo, revisión, prompt, schema, candidatos, validadores, 512 tokens máximos,
decodificación y cero retries permanecen constantes. Cada run debe registrar
imágenes, resolución efectiva tras processor, tokens visuales/entrada, output,
latencia y pico CUDA.

La primera prueba recomendada es un piloto pareado `PANO-1024` frente a
`ATLAS_4-1024`. Mantiene una entrada visual por candidato y prueba primero si la
rectificación agrupada ayuda sin atribuir el resultado al uso de cuatro mensajes
visuales. No es una prueba pura de proyección: el mosaico también cambia layout y
resolución nominal, por lo que ambos deben informarse.

## Presupuesto GPU del siguiente piloto

Basado en ejecuciones históricas, no en una medición DQ-DEV.6.71:

```text
Modelo: Qwen/Qwen3-VL-8B-Instruct, revisión local congelada
Cargas: 1
Inferencias: 2 secuenciales
Imágenes por inferencia: 2
Tokens de salida máximos: 512 por inferencia
Retries/fallback/batching: 0
CUDA histórica de carga: aproximadamente 17,6-17,8 GB
Tiempo histórico de carga: aproximadamente 87-98 s
Latencia, tokens de entrada y memoria incremental de atlas: pendientes de medir
```

La ejecución requiere autorización GPU one-shot nueva y preflight inmediato. No
incluye respuesta humana, Qwen textual, CT2L E1, reranking ni frontend.

## Pruebas CPU

Se validaron:

- integridad de panoramas, perspectivas y atlas;
- correspondencia grupo-imagen y hashes;
- selección simétrica y orden de yaw;
- rechazo de GT, coordenadas, ranking y scores;
- reproducibilidad de la preparación;
- requests PANO/ATLAS_4/MULTI_4;
- fixtures `ASK`, `STOP` y `ABSTAIN`;
- rechazo de temporalidad, ausencia y JSON incompleto;
- JSON Schema y compilación XGrammar real con tokenizer local;
- bloqueo de adquisición 2048 antes de red;
- hashes inalterados de Direct V2 y V9d-r4.

Resultado:

```text
12 passed
py_compile: PASS
XGrammar compile: PASS
JSON: PASS
git diff --check: PASS
GPU/model inference: 0
network requests: 0
```

## Artefactos y hashes

| Artefacto | SHA-256 |
|---|---|
| Manifest DQ-DEV.6.71 | `464d8a68ef9725918cb9288c304a651d252cdbefd8e3df1420911ec5fe3c84b2` |
| Experimento | `944394fd62615ffe7ebad29649f64f1dfdf5a642abf3b89162bd9c9a64014492` |
| Package ciego | `46f786508e77529490df4986f39ab77acfcac17f67fefa87aeafc7fd8fa795a1` |
| Atlas A | `16f0cd08434a193a4c7f54ce2fc0c35d3a41a382ead918cdc39923d0721a644d` |
| Atlas B | `f423c977313c66edb2cc5dc1e5b01ae1c66049940ae1ee770a626a0c0aa180be` |
| Solicitud Mapillary 2048 | `bac9caffb61a82ed088e91521d986dd16367c24e72cc813def127dfec77e1406` |
| Direct V3 | `4cd673efdf35657996e9b0229cd2f01d6c339b423053592d1622cf09a4cb050e` |
| Política de entrada | `6d170d19613ecf292ac2c3d7ca12e5a56364117b6f484e100e17fd8784a8154e` |

Los hashes de manifest/package cambian si se rematerializa tras modificar el
contrato. Deben recalcularse y congelarse antes de una futura autorización GPU.

## Próximo paso mínimo

Decidir si se aprueba la solicitud exacta de dos `thumb_2048_url`. Es una decisión
de adquisición independiente, no autorización GPU. Si no se aprueba, puede
solicitarse directamente el piloto GPU `PANO-1024` frente a `ATLAS_4-1024` con los
artefactos actuales, después de congelar sus hashes finales.

No se declara mejora científica. Requeriría un ASK contractual válido, revisión
semántica/perceptual aprobada y evaluación posterior del diálogo con CT2L E1.
