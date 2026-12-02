# DQ-DEV.6.3: gate del primer piloto visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_BLOCKED_BY_PANEL
```

La ejecución se detuvo antes de `stable-swap-v2`, autorización GPU o inferencia.
Las comprobaciones automáticas del panel pasaron, pero no existe una revisión
humana visual exacta de las cuatro imágenes y esas comprobaciones no demuestran
utilidad discriminativa, representatividad, grounding semántico o contestabilidad
in situ.

No se consumió la autorización pending y no se ejecutó Qwen3-VL.

## 2. Integridad congelada

Los componentes coinciden con DQ-DEV.6.2:

| Componente | SHA-256 |
|---|---|
| Policy visual | `34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd` |
| Selector de evidencias | `789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1` |
| Orquestador | `9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986` |
| Worker GPU | `77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2` |

Piloto:

| Artefacto | SHA-256 |
|---|---|
| Plan | `ae0d5cbe1775c7debc0d47ca18175ca905d448e15924ff8b7941ace6061f406a` |
| Profile | `0d5e293f1adfe7dd7334a132ca941e037c2f3ec91e459e99343422995f0388c1` |
| Request | `ef17f8f890361cf9951bfe6594470b866ba5fc56ea9b98259bdaaabadcd55807` |
| Context | `a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9` |
| Authorization request | `5de3f38c10612728eade2eea84146b909b2d59ca7ad9a33bc28371105aed4bd7` |

El profile y request de autorización siguen:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
gpu_inference_permitted = false
```

## 3. Panel auditado

El contexto usa H26 A3/E0:

```text
ranking SHA 00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe
```

No usa el panel D109/A0 anterior.

Propiedades verificadas:

- cuatro candidatos;
- cuatro imágenes JPEG cacheadas;
- cuatro secuencias distintas;
- cuatro SHA-256 exactos y distintos;
- asociaciones `spatially_unique`;
- dos `camera_inside_candidate`;
- dos `camera_outside_view_compatible`;
- quality score metadata entre 0,675 y 0,879;
- licencias/atribuciones presentes;
- evidencias OSM comercial/intersección;
- cero GT, referencias o respuestas H26 reutilizadas.

## 4. Auditoría perceptual CPU

Artefacto:

```text
/tmp/opencode/dq-dev63-h26-panel-audit-v1/audit.json
SHA-256 c6ee4264dfede58601819ab260293c8f930744a5db5b69159fc41ea4ec93793c
```

Se calculó dentro de F511 sin GPU:

- dHash 64-bit;
- distancia Hamming por pares;
- luminancia media/desviación;
- respuesta de bordes;
- entropía de histograma RGB;
- resolución y SHA.

Resultado:

```text
imágenes                         4
quality screen automático PASS  4
duplicados exactos               0
near-duplicates dHash <= 5       0
distancias dHash observadas      24–42
```

La auditoría declara expresamente:

```text
dhash_is_not_scene_independence_proof
automatic_metrics_do_not_establish_discriminative_utility
no_human_visual_review_recorded
no_ground_truth_used
```

## 5. Límite de revisión visual

Los cuatro JPEG se cargaron y sus bytes fueron verificables, pero esta interfaz
de modelo no dispone de capacidad de visión para inspeccionar su contenido. La
búsqueda local no encontró una revisión humana exacta ligada a estos cuatro
hashes.

No se puede afirmar, solo a partir de `quality_score`, dHash, luminancia o
geometría, que las imágenes:

- muestren rasgos discriminativos entre candidatos;
- sean representativas de la celda;
- permitan formular una pregunta contestable por una persona in situ;
- soporten las evidencias OSM citables;
- carezcan de solapamiento semántico relevante.

La instrucción exigía revisar visualmente utilidad y asociaciones antes de
autorizar GPU. Ese gate no está satisfecho.

## 6. Paquete ciego preparado

Raíz:

```text
/tmp/opencode/dq-dev63-h26-blind-review-v1/
```

Artefactos:

```text
fixture.json SHA-256 c529008d1f18025949334dbc95de9bf12ffd076c984946e01ce8a3dc85cd7d5e
review.html SHA-256 611a9bc644eb1ecd2acff44c043525999d2e92a536143c6411ba3a85028ca396
```

El paquete muestra I1–I4 sin ubicación, candidate IDs, ranking, scores o GT, y
solicita revisar:

- calidad visual;
- representatividad;
- rasgos observables;
- utilidad potencial.

Estado:

```text
PENDING_HUMAN_REVIEW
```

No contiene aprobación humana inventada.

## 7. Preflight y ejecución

No se ejecutó `stable-swap-v2` porque el gate de panel anterior ya bloqueó el
procedimiento. Tampoco se creó una autorización GPU nueva.

```text
GPU inferences             0
authorization consumed     false
Qwen3-VL model loads       0
automatic retries          0
output run root            ausente
```

Artefacto de bloqueo:

```text
/tmp/opencode/dq-dev63-h26-panel-audit-v1/block.json
```

## 8. Integridad

- H26 determinista conserva SHA `4ada2986...59fb`;
- A3/E0 histórico conserva su ranking;
- H27 A0 y Qwen E0 pending permanecen intactos;
- H28–H37 sin iniciar;
- D098/volumen preservados;
- Atlas sigue detenido;
- cero procesos compute;
- H38–H61 y GT cerrados;
- no E1, respuesta humana o fallback determinista.

## 9. Próximo paso

1. Una persona debe completar la revisión ciega I1–I4.
2. La revisión debe quedar hash-bound a los cuatro SHA exactos.
3. Si confirma calidad, representatividad y contraste potencial, ejecutar un
   `stable-swap-v2` actual.
4. Crear autorización GPU nueva de una sola inferencia.
5. Ejecutar el worker una vez y congelar ASK/STOP/error.
6. Si el panel se rechaza, no sustituir imágenes post-autorización; preparar un
   panel nuevo en una fase separada y con identidad nueva.

No se solicita todavía respuesta humana ni se ejecuta E1.
