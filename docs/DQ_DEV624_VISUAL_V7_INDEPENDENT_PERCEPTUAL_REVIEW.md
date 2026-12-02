# DQ-DEV.6.24: revisión perceptual independiente de preguntas V7

## 1. Decisión

```text
VISUAL_V7_PERCEPTUAL_REVIEW_BLOCKED
```

La revisión perceptual no se realizó. La pasarela actual devolvió explícitamente
`Cannot read image (this model does not support image input)` para las diez vistas.
Por tanto, no hubo inspección de píxeles y no se emiten valoraciones perceptuales
ni resultados individuales ficticios.

Se preparó un export ciego para una revisión humana posterior y separada. No se
solicitaron respuestas humanas a las preguntas y no se ejecutó ningún modelo.

## 2. Identidades verificadas

| Artefacto | SHA-256 |
|---|---|
| Resultados DQ-DEV.6.23 | `133f86b030509bf2ab58dc2f5d164d3f674bcf5e0d4c6c74af5efd15d863f025` |
| Métricas DQ-DEV.6.23 | `d4ffa120f74662dec7a7a174130da3cc0f23526671c4612c528958a912daae6e` |
| Paquete H28 | `6c26b825f0222e0925c6c44627bf852db5a45f6e8dcf2ca16733f715c4668330` |
| Paquete H29 | `e5436104be49bd7f357216dcc5f5ccca16fdafe56f29196ae2cee83314b7980b` |
| Paquete H31 | `8277ff0e984aa5a54159a93f07f896331d8a84f943e44efb9197c9e344eea642` |
| Paquete H33 | `767934827818b389ffad83e08c7ee67323915a43265da70c07cc9f9866594193` |
| Paquete H36 | `fa33f511edc76e589c1faf3714b2f3e2e48ee69b5c2e3f4581e9a95872ab0a41` |

Cada paquete coincide con su `response.json` en pregunta publicada,
`question_sha256` y `response_sha256`. Los diez archivos proxy coinciden con los
hashes de imagen declarados.

Los paquetes ocultan GT, coordenadas, IDs de candidatos, rankings, scores y
resultados históricos. H37 permanece fuera de esta revisión como rechazo
automático histórico.

## 3. Límite de trazabilidad

La pregunta del paquete es la versión publicada con la cláusula:

> Si no lo sabes o no puedes comprobarlo, indícalo.

`question_sha256` conserva la identidad de la pregunta raw anterior a esa
cláusula, según el contrato del Worker V9. La correspondencia se verificó contra
`response.json`; no se modificó ningún artefacto.

## 4. Método intentado

El protocolo previsto era:

1. abrir directamente las dos vistas originales de cada paquete;
2. inspeccionar píxeles, no solo existencia, metadatos o hashes;
3. aplicar la misma rúbrica a H28/H29/H31/H33/H36;
4. justificar cada dimensión mediante rasgos visibles concretos;
5. analizar discriminación entre vistas sin GT;
6. emitir una decisión individual solo tras evidencia perceptual suficiente.

Se intentó abrir las diez imágenes mediante la herramienta de lectura visual. La
pasarela informó que el modelo actual no admite entrada de imagen. Un mensaje de
“Image read successfully” de la capa de archivos no se trató como inspección: la
capa del modelo rechazó expresamente los píxeles.

No se usaron metadatos, categorías OSM, aceptación automática o resultados
H26/H27 como sustitutos de percepción.

## 5. Rúbrica congelada

La plantilla exportada conserva estas ocho dimensiones:

1. comprensibilidad;
2. grounding fotográfico;
3. contestabilidad in situ;
4. observabilidad;
5. seguridad de presuposiciones;
6. estabilidad temporal;
7. utilidad discriminativa potencial;
8. seguridad de relaciones espaciales.

Valores permitidos: `PASS`, `PARTIAL`, `FAIL`, `UNCERTAIN`.

Todas las dimensiones permanecen con valor y justificación `null`. Asignar
`UNCERTAIN` habría implicado que se realizó una revisión perceptual y la evidencia
resultó ambigua; eso no ocurrió.

## 6. Resultados individuales

| Query | Estado DQ-DEV.6.24 | Resultado perceptual |
|---|---|---|
| H28 | `QUESTION_NOT_REVIEWED_CAPABILITY_BLOCKED` | no emitido |
| H29 | `QUESTION_NOT_REVIEWED_CAPABILITY_BLOCKED` | no emitido |
| H31 | `QUESTION_NOT_REVIEWED_CAPABILITY_BLOCKED` | no emitido |
| H33 | `QUESTION_NOT_REVIEWED_CAPABILITY_BLOCKED` | no emitido |
| H36 | `QUESTION_NOT_REVIEWED_CAPABILITY_BLOCKED` | no emitido |
| H37 | rechazo automático histórico, fuera de revisión | no aplica |

No se asignan `QUESTION_APPROVED_FOR_HUMAN_DIALOGUE`,
`QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW` o `QUESTION_REVIEW_INCONCLUSIVE` porque
ninguna imagen fue inspeccionada perceptualmente.

## 7. Grounding y discriminación

No se verificaron visualmente balcones, fachadas, farmacia, arco, plaza, pasaje,
columnas, cafetería, intersección, texto de cartel, pasaje subterráneo o señales.

Tampoco se determinó qué rasgos están presentes, compartidos o son distintivos
entre las vistas. No se estimó la información de respuestas afirmativas,
negativas o inciertas. Los hashes y categorías OSM solo demuestran identidad y
procedencia estructural, no visibilidad.

No se afirma mejora de Recall@K ni utilidad geográfica efectiva.

## 8. Estabilidad y contestabilidad

No se evaluaron la perspectiva del observador, oclusiones, antigüedad de las
fotografías, legibilidad, estabilidad de comercios/carteles o seguridad de
relaciones como “a la izquierda”, “delante”, “en la intersección” y “pasaje
subterráneo”.

La cámara proxy no se asumió equivalente a la posición o dirección de mirada de
un usuario. Una futura respuesta negativa no debe tratarse automáticamente como
exclusión de candidato.

## 9. Export ciego

```text
/tmp/opencode/dq-dev624-perceptual-review-export-v1/
```

Contenido:

- diez imágenes copiadas byte a byte;
- cinco plantillas `review.template.json`;
- rúbrica y valores permitidos congelados;
- preguntas exactas e identidades de fuente;
- campos de juicio, justificación y revisor vacíos;
- prohibiciones explícitas de GT, coordenadas, candidatos, rankings, scores,
  históricos, reescritura, inferencia, respuesta y E1.

Identidades:

```text
manifest.json
aeb792d3fa3a9236858b2d8a0c1a74f362a851166d4b076d664ba24f64aeda26

metrics.json
fe1a3b15389316ed80bcc052862fead3a86c80ae95bb1ac857dd93417421e4bb
```

El export no es una revisión y no contiene decisiones perceptuales.

## 10. Métricas N=6

```text
ASK raw                              6
ASK aceptados automáticamente        5
ASK rechazados automáticamente       1
revisadas perceptualmente            0
aprobadas                            0
rechazadas por revisión perceptual   0
inconclusas tras revisión            0
no revisadas                         5
rechazo automático fuera de revisión 1
```

Fallos observados de grounding, contestabilidad, observabilidad, discriminación y
dependencia temporal se registran como cero únicamente porque hubo cero
inspecciones. No significa que las preguntas hayan superado esas dimensiones.

No se extrapolan resultados estadísticos desde N=6.

## 11. Independencia y limitaciones

La evaluación no alcanzó la fase en la que pudiera aparecer sesgo perceptual del
revisor. El agente sí conocía el objetivo y los IDs H28-H36, pero no abrió GT,
coordenadas, candidatos correctos, rankings, scores o históricos para juzgar las
preguntas.

La limitación decisiva es de capacidad de entrada visual del modelo actual. No se
cargó un VLM adicional porque requeriría autorización independiente y tampoco
sería equivalente a una revisión humana perceptual.

## 12. Recomendación

No aprobar todavía ninguna pregunta para DialogueVPR y no iniciar E1. La
continuidad requiere que una persona independiente inspeccione el export ciego y
complete las cinco plantillas con la rúbrica congelada. Esa tarea no se inicia
automáticamente en esta fase.

## 13. Verificación final

```text
223 tests DQ-DEV.6.x PASS
py_compile PASS
git diff --check PASS
10/10 imágenes exportadas con SHA intacto
0 inspecciones perceptuales
0 inferencias nuevas
0 respuestas humanas solicitadas
0 E1
```

Se preservaron H26/H27, D098, H38-H61, V7, Worker V9, rankings, cohorte, raws y
autorizaciones consumidas.
