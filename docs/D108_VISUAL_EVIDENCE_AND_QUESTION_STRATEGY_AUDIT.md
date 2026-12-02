# D108: auditoría de evidencias y estrategia de preguntas visuales

## 1. Alcance y resultado ejecutivo

Esta auditoría continúa el caso D106.1, cuya pregunta superó JSON, schema,
referencias y materialización, pero fue rechazada en D107.1 por revisión humana.
Es un análisis CPU y documental: no ejecuta modelos, no usa GPU, no descarga
DQ-Pilot, no accede a GT ni a H38-H61 y no modifica FreeText-v1 o D098.

El diagnóstico principal es que el contrato técnico comprobaba **referencias
válidas a imágenes asociadas**, pero no comprobaba que esas imágenes aportasen
una diferencia visual fiable, atribuible al candidato y respondible desde el
entorno del usuario. En particular:

- `evidence_sufficient_for_vlm=true` significaba cuatro candidatos con al menos
  una asociación geométrica y cuatro imágenes, no suficiencia visual o
  discriminativa;
- tres cámaras estaban fuera de su celda candidata y su orientación se aceptó
  mediante un campo de visión hipotético de 90 grados;
- cada candidato quedó representado por una sola fotografía;
- la selección de candidatos maximizaba parcialmente diversidad geográfica y la
  de imágenes priorizaba geometría/metadatos, no contraste visual ni ganancia de
  información;
- el prompt pedía una «diferencia visible», pero no definía ausencia verificable,
  presuposición segura, relación respondible in situ ni el carácter proxy de las
  fotografías;
- el schema solo exigía dos slots y sus imágenes. No transportaba una base de
  contraste bilateral que pudiera validarse antes de publicar.

La pregunta «¿Dónde está el paso de cebra en la imagen?» puede explicarse como
una salida técnicamente admisible favorecida por un objeto saliente en I2 y por
la debilidad del contrato semántico. No se puede afirmar que Qwen3-VL utilizase
correctamente una diferencia visual: D107.1 verificó presencia en I2, pero en I1
la ausencia quedó `unverifiable`, y no se demostró ninguna relación espacial
respondible por el usuario.

D108 propone primero mejorar la auditabilidad y el prompt, y después comparar
de forma controlada políticas de selección. No propone catálogos prefijados de
preguntas. La redacción del núcleo sigue siendo libre y `STOP` sigue disponible.

## 2. Fuentes y límites de la auditoría

### 2.1. Artefactos locales comprobados

- Contexto: `/tmp/opencode/d1061-uncertainty-worker-final-v1/context.json`.
- Request y prompt: `/tmp/opencode/d1061-uncertainty-worker-final-v1/request.json`.
- Aliases: `/tmp/opencode/d1061-uncertainty-worker-final-v1/alias-map.json`.
- Manifest de caché: `/tmp/opencode/d1061-uncertainty-worker-final-v1/cache-manifest.json`.
- Respuesta: `/tmp/opencode/d1061-uncertainty-worker-final-v1/run/response.json`.
- Diagnóstico: `/tmp/opencode/d1061-uncertainty-worker-final-v1/run/generation-diagnostic.json`.
- Telemetría: `/tmp/opencode/d1061-uncertainty-worker-final-v1/run/telemetry.json`.
- Commit: `/tmp/opencode/d1061-uncertainty-worker-final-v1/run/commit.json`.
- Revisión humana: `/tmp/opencode/d1071-grounding-review-d1061-v1/review.json`.
- Código de selección: `research/dialogue_visual_generative_v1.py`.
- Prompt/materialización: `research/dialogue_visual_uncertainty_d106.py`.

### 2.2. Límite visual

El lector de esta sesión no admite entrada visual y no permitió inspeccionar
directamente los cuatro JPEG. Por integridad científica:

- los únicos hechos sobre contenido visual proceden de la revisión humana D107.1
  de I1 e I2;
- I3 e I4 no tienen revisión visual humana D107.1;
- no se afirma calidad semántica, solapamiento de escena, oclusión o diversidad
  visual del panel completo;
- resolución, bytes, creador y geometría son metadatos, no juicios de calidad.

## 3. Reconstrucción del panel D106.1

### 3.1. Candidatos e imágenes

| Alias | Rank CT2L | Score | Imagen | Distancia al centro | Distancia a superficie | Asociación |
|---|---:|---:|---|---:|---:|---|
| C1/I1 | 1 | 0,257607 | `168740668486634` | 102,31 m | 67,16 m | cámara exterior, compatible bajo FOV hipotético |
| C2/I2 | 2 | 0,257260 | `6447583358671352` | 74,68 m | 40,27 m | cámara exterior, compatible bajo FOV hipotético |
| C3/I3 | 3 | 0,247905 | `154106957669149` | 42,35 m | 9,25 m | cámara exterior, compatible bajo FOV hipotético |
| C4/I4 | 5 | 0,245570 | `164032475645528` | 11,17 m | 0 m | cámara dentro de celda, tipo omnidireccional |

Las asociaciones eran unívocas dentro del panel seleccionado. Esa etiqueta no
demuestra unicidad respecto de las 253 celdas ni que el contenido visible
pertenezca a la celda.

La relación de aliases fue exacta y no ambigua:

```text
C1 -> I1
C2 -> I2
C3 -> I3
C4 -> I4
```

Qwen3-VL citó C1/C2 e I1/I2. No citó C3/I3 o C4/I4.

### 3.2. Selección de candidatos

El método congelado fue `top3_plus_spatial_farthest_first_without_gt`:

1. proteger ranks 1, 2 y 3 de CT2L;
2. buscar dentro de la reserva Top-20;
3. añadir hasta completar el panel el candidato que maximiza la distancia mínima
   a los ya elegidos, con mejor rank como desempate.

En un panel de cuatro, solo C4 fue elegido por farthest-first. La diversidad no
afectó a tres de los cuatro slots. Además, «diversidad» significaba separación
entre centros geográficos, no diversidad visual, de orientación, de secuencia o
de respuestas esperables.

### 3.3. Selección de fotografías

El método registrado fue
`geometry_metadata_cache_first_sequence_diversity`. La prioridad efectiva era:

1. clase geométrica;
2. número de candidatos competidores;
3. distancia a superficie;
4. distancia al centro;
5. `quality_score`, si existía;
6. número de píxeles;
7. ID de imagen.

Con `maximum_images_per_candidate=1`, la segunda pasada de diversidad de
secuencia no podía actuar. El panel fue, por tanto, la primera imagen cacheada
según esa prioridad para cada candidato.

No había umbral mínimo de calidad visual, revisión de encuadre, deduplicación
perceptual, penalización por escenas compartidas, distancia mínima entre cámaras
ni contraste visual previo. Los cuatro IDs eran distintos, pero IDs distintos no
prueban escenas distintas.

### 3.4. Cobertura y orientación

La cobertura registrada fue 4/4, una fotografía por candidato. El booleano
`evidence_sufficient_for_vlm` exigía únicamente dos imágenes y dos candidatos
cubiertos. No evaluaba visibilidad, calidad, contraste ni respondibilidad.

Para I1-I3 constaban estas limitaciones:

- `geometric_compatibility_not_visibility`;
- `hypothetical_fov_not_camera_metadata`;
- `camera_coordinate_accuracy_unknown`.

La política usó compatibilidad con un cono hipotético de 90 grados. Intersectar
una celda con ese cono no demuestra que un rasgo esté en el encuadre, pertenezca
a la celda o sea observable desde su centro. I4 era omnidireccional y estaba
dentro de C4, pero tampoco eso prueba equivalencia con la perspectiva del usuario.

### 3.5. Metadatos y coste visual

| Imagen | Resolución descargada | Bytes | Creador |
|---|---:|---:|---|
| I1 | 1024 x 768 | 138.050 | `map_hard` |
| I2 | 1024 x 768 | 160.508 | `miguel_andrade` |
| I3 | 1024 x 768 | 92.120 | `miguel_andrade` |
| I4 | 1024 x 512 | 95.033 | `ccossio` |

La identidad, licencia y hashes estaban bien conservados. El bundle final no
incluía todos los datos decisivos del inventario, como secuencia, timestamp,
heading, FOV real, `quality_score` o la tupla completa de prioridad. La selección
no puede reconstruirse solo desde el bundle final sin el inventario externo.

## 4. Qué recibió realmente Qwen3-VL

La inferencia recibió:

- cuatro imágenes, en orden I1-I4;
- texto original: «Estoy en una plaza y estoy rodeado de edificios con balcones.»;
- texto CT2L en inglés;
- historial vacío;
- asignación `C1=I1; C2=I2; C3=I3; C4=I4`;
- instrucción de producir ASK compacto o STOP.

No recibió:

- coordenadas, ranks o scores;
- distancia cámara-celda;
- clase geométrica o limitaciones de FOV;
- indicación de que tres cámaras estaban fuera de la celda;
- advertencia explícita de que las fotos eran vistas proxy y no la vista del
  usuario;
- estados `visible/verified_absent/unverifiable`;
- descripción de cobertura, oclusión, fiabilidad o relaciones in situ;
- obligación estructurada de justificar el contraste elegido.

El prompt exacto pedía una pregunta breve sobre «una única diferencia visible»,
comparar dos slots y usar STOP si no había una pregunta «grounded y respondible».
No definía esos dos términos ni obligaba a comprobar todos los pares.

## 5. Hechos observados e hipótesis causales

### 5.1. Hechos

- La salida raw fue
  `{"a":"A","c":["C1","C2"],"i":["I1","I2"],"q":"¿Dónde está el paso de cebra en la imagen?"}`.
- Terminó por EOS tras 39 tokens y pasó JSON, schema, referencias y
  materialización.
- D107 eliminó únicamente «en la imagen», sin reparar la semántica.
- La revisión humana observó en I2 un paso de cebra visible en primer plano.
- En I1 no observó marcas en la superficie visible, pero no pudo verificar la
  ausencia fuera del campo de visión.
- D107.1 clasificó la pregunta como `spatial_location`, la discriminación como
  `unsupported`, la respondibilidad in situ como `uncertain` y la presuposición
  como `fail`.

### 5.2. Hipótesis no demostradas

- **Saliencia:** el paso de cebra de I2 pudo atraer la generación por ser un
  objeto visual destacado.
- **Sesgo posicional:** el uso de C1/C2 puede reflejar preferencia por los primeros
  elementos. No se ha medido frente a permutaciones.
- **Confusión presencia-relación:** el modelo pudo convertir presencia en una
  fotografía en una pregunta espacial sin evidencia de una relación in situ.
- **Atajo presencia/no visibilidad:** pudo tratar «no visible en I1» como contraste,
  aunque D107.1 determinó que no era ausencia verificable.
- **Desalineación texto-panel:** la descripción hablaba de plaza y balcones, pero
  el prompt no exigía mantener relación con esas pistas; el modelo pudo preferir
  otro objeto más saliente.
- **Proxy insuficiente:** las distancias de I1/I2 y el FOV hipotético pudieron
  producir escenas que no representasen adecuadamente C1/C2.

Estas hipótesis requieren múltiples paneles, permutaciones y revisión ciega. Un
solo output no permite atribuir un mecanismo interno al modelo.

## 6. Evaluación del prompt y la estrategia

| Requisito | Cobertura D106.1 | Diagnóstico |
|---|---|---|
| Pregunta al entorno del usuario | Insuficiente | No se prohibían locativos de medio ni se explicaba la vista proxy. |
| Priorizar diferencias | Parcial | Se pedía una diferencia, no la mejor ni una base bilateral fiable. |
| Evitar presuposiciones | Insuficiente | No había regla ni campo de seguridad de presuposición. |
| Relaciones espaciales respondibles | Insuficiente | «Respondible» no estaba definido y no se exigía relación observable desde el lugar. |
| Respuesta libre | Sí | `expected_answer_type=free_text`; no se imponían opciones. |
| Abstención | Parcial | Existía STOP, pero sin criterios operativos para ausencia/no verificable/proxy débil. |
| Evitar fotos/aliases internos | Parcial | Se prohibían aliases e IDs, no referencias «en la imagen». |
| Evitar repetición | Sí, formal | Comparación léxica con historial; no cubre redundancia semántica completa. |

El host puede rechazar formas inseguras, pero no debe convertirlas en otra
pregunta. La generación debe seguir siendo libre: los controles propuestos
definen propiedades y gates, no una lista de preguntas autorizadas.

## 7. ¿Son suficientes cuatro fotografías?

Cuatro fotografías son suficientes como presupuesto técnico para demostrar que
el modelo acepta un panel multimodal, pero D106.1 no demuestra que sean suficientes
para representar cuatro ubicaciones.

Una vista por candidato puede respaldar presencia en el encuadre. Generalmente no
puede respaldar:

- ausencia en la ubicación;
- una relación espacial estable fuera del encuadre;
- equivalencia entre cámara y observador;
- cobertura de fachadas o salidas de una plaza;
- diversidad temporal o direccional.

Tampoco se deduce que ocho imágenes sean mejores. Vistas adicionales pueden
introducir ruido, escenas repetidas, sesgo por distinta cobertura y más coste.
Antes de ampliar el panel se debe auditar en CPU cuántos candidatos disponen de
una segunda vista realmente complementaria, de otra secuencia/orientación y con
asociación igual o mejor.

Medición histórica del mismo stack:

| Panel | Tokens visuales | Tokens totales aproximados |
|---|---:|---:|
| 4 imágenes D106.1 | 2.816 | 3.041 |
| 8 imágenes D104 CPU | 5.632 | 6.139 |

Ocho imágenes duplican exactamente los tokens visuales medidos. No se ha medido
una mejora de calidad ni se debe extrapolar linealmente latencia o memoria sin un
piloto posterior. El coste observado de D106.1 con cuatro imágenes fue 90,79 s de
carga, 6,37 s de generación y 18,53 GB de pico CUDA asignado; la carga domina y
no debe atribuirse al número de imágenes.

## 8. Variantes controladas propuestas

Todas conservan pregunta libre, respuesta libre, ASK/STOP, cero GT y cero retries.
No se ejecutan en D108.

### V0 — Baseline D106.1 congelado

| Campo | Especificación |
|---|---|
| Hipótesis | Referencia para atribuir cambios. |
| Cambio | Ninguno. |
| Evidencia | Paneles development y revisión D107.1. |
| Riesgo | Repetir preguntas no publicables. |
| Métrica | Tasas `accept/reject/unresolved`, motivos y STOP. |
| Coste | 4 imágenes; 2.816 tokens visuales en el caso medido. |
| Aceptación | No es candidata de integración; solo control. |

### V1 — Prompt orientado al usuario y abstención explícita

| Campo | Especificación |
|---|---|
| Hipótesis | Explicar que las fotos son proxies y concretar seguridad reducirá deícticos, presuposiciones y relaciones no respondibles. |
| Cambio | Indicar que la pregunta se dirige a una persona en el lugar; prohibir referencias a fotos/candidatos; pedir STOP si solo hay presencia unilateral, ausencia no verificable o relación relativa al encuadre; exigir que la respuesta pueda ser libre. |
| Evidencia | Mismos bytes, orden, aliases y schema que V0. |
| Riesgo | Exceso de abstención o cumplimiento verbal sin grounding real. |
| Métrica | D107.1, tasa de referencias internas, presuposición, respondibilidad y STOP apropiado. |
| Coste | Incremento pequeño de tokens textuales; mismo coste visual. |
| Aceptación | Mejora pareada sobre V0 sin aumentar preguntas inseguras ni reducir STOP apropiado. |

### V2 — Contraste estructurado generado, sin catálogo de preguntas

| Campo | Especificación |
|---|---|
| Hipótesis | Obligar al modelo a declarar la base del contraste permite rechazar incoherencias antes de publicar. |
| Cambio | ASK añade tipo libre de rasgo, estado por imagen, base de discriminación, `in_situ_answerable` y `presupposition_safe`; el núcleo continúa libre. El host valida consistencia y nunca reescribe la intención. |
| Evidencia | Revisión humana ciega de esos campos frente a las imágenes. |
| Riesgo | Autojustificación plausible pero falsa; más tokens y schema. |
| Métrica | Exactitud de estados/base frente a revisión, validez estructural y aceptación D107.1. |
| Coste | Más tokens de salida y decoder; coste por medir antes de GPU. |
| Aceptación | Alta concordancia de campos con revisión y cero promoción basada solo en autojustificación. |

### V3 — Selección geométrica estricta y trazable

| Campo | Especificación |
|---|---|
| Hipótesis | Cámaras dentro o más próximas y orientación real reducen el desfase proxy-candidato. |
| Cambio | Priorizar cámara interior; umbral de distancia predeclarado; FOV/heading real cuando exista; registrar todas las alternativas y rechazos; STOP/no-panel si falta cobertura simétrica. |
| Evidencia | Inventario congelado, metadatos completos y auditoría de cobertura sin píxeles/GT. |
| Riesgo | Menos paneles y sesgo hacia candidatos con mayor cobertura Mapillary. |
| Métrica | Cobertura, distancia, orientación conocida, ambigüedad completa y tasa D107.1. |
| Coste | CPU de selección mayor; mismo máximo de cuatro imágenes. |
| Aceptación | Mejor asociación sin caída de cobertura no predeclarada ni trato asimétrico. |

### V4 — Selección por pares y diversidad de escena

| Campo | Especificación |
|---|---|
| Hipótesis | Comparar pares auditados, no permitir elección implícita del primer par, mejora discriminación. |
| Cambio | Precalcular calidad, secuencia, orientación, perceptual hash y solapamiento; presentar cuatro candidatos, pero exigir evaluación de pares o rotar orden bajo protocolo pareado. No usar un VLM selector. |
| Evidencia | Metadatos, hashes perceptuales y revisión de una muestra de escenas. |
| Riesgo | Heurísticas visuales de bajo nivel no equivalen a utilidad semántica; mayor complejidad. |
| Métrica | Sesgo C1/C2, diversidad, duplicados, aceptación y partición esperada de candidatos. |
| Coste | CPU offline y almacenamiento de features ligeras; mismo coste de inferencia. |
| Aceptación | Reducción demostrada de duplicados/sesgo y mejora ciega D107.1. |

### V5 — Segunda vista adaptativa por candidato

| Campo | Especificación |
|---|---|
| Hipótesis | Dos orientaciones o secuencias complementarias permiten validar relaciones y reducen falsas ausencias. |
| Cambio | Hasta dos vistas por candidato solo si una auditoría CPU acredita complementariedad; máximo ocho imágenes, simétricas entre candidatos. |
| Evidencia | Disponibilidad, secuencia, orientación, distancia, calidad y cobertura adicional por candidato. |
| Riesgo | Duplicación de tokens, ruido y panel desequilibrado; no convierte no-visibilidad en ausencia. |
| Métrica | Ganancia de estados verificables y aceptación por 1.000 tokens visuales añadidos. |
| Coste | 5.632 tokens visuales medidos para ocho imágenes, frente a 2.816 para cuatro; latencia/VRAM por medir. |
| Aceptación | Solo si mejora suficiente evidencia y aceptación con coste predeclarado, sin más sobreafirmación. |

## 9. Priorización

1. **P0, auditabilidad:** separar cobertura geométrica, calidad visual, visibilidad,
   discriminación y aplicabilidad in situ; congelar metadatos decisivos y motivos
   de selección/rechazo.
2. **P0, seguridad:** V1 y gates D107.1. Un ASK no pasa por referencias válidas
   solamente; STOP es correcto cuando la evidencia es insuficiente.
3. **P1, evaluación:** protocolo ciego pareado sobre varios paneles development,
   con al menos dos revisores si se pretende estimar calidad.
4. **P1, asociación:** V3 antes de aumentar imágenes.
5. **P2, contraste estructurado:** V2 si V1 no basta, sin confiar en la
   autojustificación como verdad visual.
6. **P2, selección/diversidad:** V4 tras congelar métricas y disponibilidad.
7. **P3, multivista:** V5 solo si la auditoría CPU demuestra vistas
   complementarias y el beneficio esperado justifica duplicar tokens visuales.

## 10. Arquitectura real de DQ-Pilot

La comprobación se realizó sobre el repositorio oficial DlgPR en el commit
[`61f101cd7078d97e592dc3730310c4187929ba12`](https://github.com/Graysonggg/DlgPR/commit/61f101cd7078d97e592dc3730310c4187929ba12)
y el checkpoint Hugging Face en la revisión
[`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`](https://huggingface.co/graysonggg/dlgpr/tree/cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40).

Hechos comprobados:

- DQ-Pilot es `Qwen2.5-VL-7B-Instruct` ajustado mediante SFT y GRPO, publicado
  como checkpoint fusionado de 8.292.166.656 parámetros BF16;
- recibe las cuatro primeras **imágenes** del ranking actual de CMPL/LongCLIP,
  etiquetadas `Candidate Place 1` a `4`, más el historial textual;
- esos cuatro elementos no están necesariamente deduplicados por lugar;
- emite `<think>...</think><question>...</question>`; operacionalmente se usa la
  pregunta;
- no emite STOP y el evaluador ejecuta cinco rondas fijas;
- un Qwen2.5-3B sintético responde usando la caption larga privilegiada del
  objetivo, no una fotografía ni un usuario real;
- el retrieval se actualiza con consulta inicial más respuestas limpiadas;
- el protocolo oficial informa Recall@1/5/10 acumulado «encontrado hasta la
  ronda» y BRI sobre mejor rank; no implementa evaluación independiente de
  grounding, presuposición o respondibilidad humana.

Por tanto, DQ-Pilot no comparte de forma nativa los candidatos CT2L, las celdas,
Mapillary, el schema ASK/STOP, el límite de tres preguntas o el usuario humano de
FreeText-v1. Adaptarlo a Madrid sería una transferencia nueva, no reproducción
del protocolo oficial.

Fuentes primarias:

- [`evaluation/dialogue.py`](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py)
- [`dialogue/retrieval_utils.py`](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/dialogue/retrieval_utils.py)
- [`evaluation/run_dialogue.sh`](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/run_dialogue.sh)
- [modelo `graysonggg/dlgpr`](https://huggingface.co/graysonggg/dlgpr)

## 11. Protocolo común Qwen3-VL frente a DQ-Pilot

### 11.1. Dos experimentos, no una comparación mezclada

**Experimento A, calidad del questioner en Madrid.** Ambos modelos reciben los
mismos bytes Mapillary, mismo orden, aliases neutrales, descripción, historial,
idioma y presupuesto de turnos. Un adaptador transforma sus salidas al contrato
común sin reparar semántica. Sirve para estudiar transferencia al TFG.

**Experimento B, reproducción DlgPR opcional.** Se usa DQ-Cities, CMPL, captions,
cinco rondas y answerer oficiales para comprobar el release. Qwen3-VL puede ser
comparador bajo la misma entrada. Este resultado no se atribuye a Madrid ni a
CT2L.

No se debe comparar DQ-Pilot en su dominio oficial contra Qwen3-VL en Mapillary y
atribuir la diferencia al questioner.

### 11.2. Contrato neutral de entrada

- exactamente el mismo panel por caso y modelo;
- orden congelado y una ablación de permutación separada;
- imágenes con bytes y preprocesamiento registrados;
- descripción inicial e historial idénticos;
- sin ranks, scores, coordenadas, GT o IDs reales;
- misma lengua o brazos separados por lengua;
- mismo límite de pregunta y política de salida inválida;
- cero regeneraciones selectivas.

En Madrid, los cuatro elementos deben ser cuatro `candidate_id` distintos con
regla de imagen simétrica. En DlgPR oficial son imágenes Top-4 y se conserva esa
semántica en la reproducción.

### 11.3. Contrato neutral de salida

El evaluador común conserva:

- `ASK` con una pregunta libre o `STOP`;
- texto raw original del modelo;
- pregunta extraída sin reescritura semántica;
- validez estructural;
- latencia, tokens y recursos.

DQ-Pilot no tiene STOP nativo. Debe informarse por separado `native_stop=false` y
no inventar abstenciones. Si se prueba un prompt adaptado con STOP, constituye un
brazo distinto del checkpoint bajo protocolo oficial.

### 11.4. Métricas de generación de preguntas

- validez estructural y una sola pregunta;
- grounding visual D107.1;
- discriminación entre candidatos;
- respondibilidad in situ;
- seguridad de presuposición;
- referencias a fotos/candidatos internos;
- claridad, foco único, naturalidad y respuesta libre;
- redundancia con historial;
- abstención apropiada, indebida y ausente;
- sensibilidad al orden del panel;
- acuerdo entre revisores e intervalos de confianza por lugar.

Los revisores deben estar ciegos al modelo, scores, IDs reales y GT. Una
diferencia mencionada por el modelo no cuenta como correcta sin revisión.

### 11.5. Métricas de geolocalización

Solo después de congelar preguntas y protocolo de respuestas:

- Recall@1/5/10 estricto por ronda;
- GeoRecall@K y error geográfico en Madrid cuando exista referencia elegible;
- rank y cambio de rank por turno;
- fracción de turnos que mejora, mantiene o degrada;
- preguntas hasta alcanzar Top-K;
- BRI y recall acumulado solo para comparabilidad DlgPR, etiquetados como
  best-so-far;
- fallos, no cobertura y abstenciones dentro del denominador.

Las métricas de pregunta y geolocalización se reportan separadas. Una mejora de
rank puede depender del answerer o del retriever y no demuestra por sí sola mejor
grounding.

### 11.6. Respuestas y control de confusores

Para Madrid se priorizan respuestas humanas prospectivas y literales. El
answerer sintético oficial de DlgPR se limita a la reproducción y no sustituye
respondibilidad in situ. Si se estudian ambos tipos, se informa la interacción
`questioner x answerer`.

La comparación debe ser pareada por panel/lugar, agrupar vistas correlacionadas,
usar bootstrap por lugar y conservar outputs inválidos. Las políticas se congelan
antes de cualquier test sellado.

## 12. Estimación de recursos

### 12.1. Qwen3-VL local medido

- checkpoint ya local; no requiere descarga;
- cuatro imágenes: 2.816 tokens visuales y 3.041 tokens de entrada;
- generación D106.1: 39 tokens, 6,37 s;
- carga: 90,79 s;
- total: 98,12 s;
- pico CUDA: 18.528.800.768 B asignados y 18.677.235.712 B reservados;
- ocho imágenes: 5.632 tokens visuales medidos en CPU; calidad y coste GPU no
  medidos para D108.

### 12.2. DQ-Pilot publicado, no medido localmente

- 8.292.166.656 parámetros BF16 y aproximadamente 16,6 GB de pesos publicados;
- el launcher oficial usa una GPU para DQ-Pilot con fracción estática 0,65, otra
  para el answerer/CMPL y batch 48;
- la reproducción completa exige DQ-Pilot, Qwen2.5-3B, CMPL, LongCLIP,
  GSV-Cities y captions DQ-Cities;
- los autores indican dos A100, pero las fuentes auditadas no fijan capacidad ni
  VRAM mínima;
- no se estima latencia local sin ejecutar. Una comparación solo de questioner
  requiere menos componentes que la reproducción end-to-end, pero sigue
  necesitando medir compatibilidad y VRAM en un preflight futuro.

### 12.3. Revisión humana

El coste dominante para autorizar integración no es solo GPU: cada pregunta debe
revisarse contra al menos las imágenes citadas y, para afirmar tasas robustas,
conviene doble revisión independiente y adjudicación de desacuerdos. El tiempo
debe medirse en un ensayo CPU/documental antes de fijar tamaño de campaña.

## 13. Criterios para autorizar el siguiente piloto

Estos criterios autorizan como máximo un piloto development; no autorizan
integración.

1. Elegir y congelar una sola variante primaria y, como máximo, un control.
2. Congelar casos development, paneles, orden, imágenes, hashes y metadatos sin
   GT, H38-H61 o selección por resultado.
3. Auditar cobertura de todas las vistas y marcar explícitamente casos sin
   evidencia; no usar `evidence_sufficient_for_vlm` como garantía semántica.
4. Incorporar al bundle distancia, clase, orientación/FOV, secuencia, calidad y
   motivo de selección/rechazo.
5. Definir STOP apropiado, presuposición, presencia/ausencia verificable y
   respondibilidad antes de ejecutar.
6. Mantener pregunta y respuesta libres; no introducir catálogo de plantillas.
7. Preparar revisión D107.1 ciega y, si se van a estimar tasas, dos revisores y
   adjudicación.
8. Predeclarar métricas, denominador completo, fallos y criterio de éxito. No
   fijar un porcentaje de promoción usando únicamente D106.1.
9. Superar tests CPU de schema, aliases, referencias, STOP, no fuga, orden y
   persistencia; validar que el host rechaza, pero no reescribe semántica.
10. Aprobar perfil/hash nuevo, una carga y número exacto de inferencias, cero
    retries, después de gate de RAM, PSI, GPU y procesos.
11. Mantener D098, FreeText-v1, sesión activa, H38-H61, reranker y OSM fuera del
    piloto.
12. Exigir revisión humana antes de cualquier conclusión o publicación.

El siguiente piloto no debe autorizarse todavía: faltan paneles development
predeclarados, auditoría visual de I3/I4 y casos adicionales, protocolo de doble
revisión y selección expresa entre V1-V5.

## 14. Pruebas CPU aplicables y estado final

D108 no añade código ejecutable. Son aplicables las pruebas existentes de
selección, contratos D105-D107.1, materialización, persistencia y revisión humana.
La verificación final debe registrar:

- suite D102-D107.1 pertinente;
- `py_compile` de módulos de investigación y scripts relacionados;
- `git diff --check`;
- hashes históricos D106.1, D107 y D107.1;
- estado de contenedores y sesión mediante lecturas, sin reinicio ni POST.

El resultado de esos comandos se registra al cerrar D108 en la hoja de ruta. No
se ejecutó inferencia, no se descargó DQ-Pilot y no se abrió el test sellado.

Resultados obtenidos:

- 119 tests CPU D102-D107.1: PASS;
- `py_compile`: PASS;
- `git diff --check`: PASS;
- hashes históricos D106.1, D107 y D107.1: coinciden;
- contenedores `atlas-app-frontend-1`, `atlas-app-api-1` y
  `atlas-app-resource-monitor-1`: healthy;
- `/api/v1/health/live` y `/api/v1/health/ready`: PASS;
- sesión activa: `waiting_user`, E2, pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
