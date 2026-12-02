# DQ-DEV.6.25: paquete externo de revisión perceptual para ChatGPT

## 1. Decisión

```text
VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY
```

Se creó un ZIP autocontenido y ciego con cinco casos, diez imágenes originales,
preguntas publicadas, plantillas vacías, rúbrica, instrucciones, manifests y JSON
Schema. No se ejecutó ningún modelo ni se realizó revisión perceptual.

## 2. Fuente verificada

```text
/tmp/opencode/dq-dev624-perceptual-review-export-v1/
```

| Artefacto | SHA-256 esperado | Resultado |
|---|---|---|
| `manifest.json` | `aeb792d3fa3a9236858b2d8a0c1a74f362a851166d4b076d664ba24f64aeda26` | PASS |
| `metrics.json` | `fe1a3b15389316ed80bcc052862fead3a86c80ae95bb1ac857dd93417421e4bb` | PASS |

Se verificaron cinco casos, cinco plantillas vacías, diez imágenes, ocho
dimensiones congeladas y hashes originales de imagen.

## 3. ZIP final

```text
/tmp/opencode/dq-dev625-final/DQ_DEV625_V7_BLIND_PERCEPTUAL_REVIEW.zip
```

```text
Tamaño: 1.255.900 bytes
SHA-256: 9784fccd37cfa86d9b13e3c0bd451f7e35853017daaefbb037bdab7ff47adb47
Archivos: 29
Validación: PASS
```

Manifest interno:

```text
234bd46c97cd369278b2c1d5198475908bcd76ff690a1c02049d7b74a67889c2
```

El ZIP se generó con timestamps fijos, permisos normalizados y orden léxico. Cada
entrada se leyó de nuevo desde el ZIP y se comparó byte a byte con el bundle
fuente.

## 4. Inventario

Archivos globales:

```text
INSTRUCTIONS.md
evaluation.schema.json
rubric.json
manifest.json
```

Casos ciegos:

```text
CASE-01
CASE-02
CASE-03
CASE-04
CASE-05
```

Cada caso contiene exactamente:

```text
case.manifest.json
question.txt
evaluation.template.json
images/VIEW-01.jpg
images/VIEW-02.jpg
```

Total: cinco preguntas, cinco templates, cinco manifests de caso y diez JPEG.

## 5. Cegamiento

Dentro del ZIP no aparecen los IDs fuente H28/H29/H31/H33/H36 en nombres ni
contenido textual. Tampoco se incluyen:

- ground truth;
- coordenadas;
- candidato correcto;
- rankings o similitudes CT2L;
- resultados históricos;
- rutas de origen;
- vínculo entre IDs ciegos e IDs fuente;
- referencias que identifiquen explícitamente la ubicación.

El vínculo privado para una importación posterior está fuera del ZIP:

```text
/tmp/opencode/dq-dev625-v7-private-linkage-v2.json
SHA-256 0ba2c4844fcae02f900f76940adc495415427350a2719ebcf838f00962686d2c
```

No debe enviarse al evaluador.

## 6. Preguntas e imágenes

Las preguntas de `question.txt` coinciden byte a byte con las preguntas publicadas
en DQ-DEV.6.24. Las plantillas contienen esas mismas cadenas y su SHA-256
publicado.

Las diez imágenes se copiaron sin transformación. Los hashes leídos directamente
desde el ZIP coinciden con los hashes de las vistas fuente. No se redimensionaron,
recomprimieron o anotaron.

## 7. Instrucciones

`INSTRUCTIONS.md` exige:

- inspección directa de las dos imágenes por caso;
- evaluación exclusiva de lo visible;
- valores `PASS`, `PARTIAL`, `FAIL` o `UNCERTAIN`;
- justificación perceptual concreta por dimensión;
- análisis de perspectiva, oclusión, resolución y temporalidad;
- comparación de rasgos compartidos y distintivos;
- no geolocalizar, inferir GT, responder como usuario o reformular;
- no usar información externa;
- devolver cinco JSON completos y no iniciar diálogo.

## 8. Rúbrica congelada

Las ocho dimensiones son:

1. `comprensibilidad`;
2. `grounding_fotografico`;
3. `contestabilidad_in_situ`;
4. `observabilidad`;
5. `seguridad_presuposiciones`;
6. `estabilidad_temporal`;
7. `utilidad_discriminativa_potencial`;
8. `seguridad_relaciones_espaciales`.

Resultados globales:

```text
QUESTION_APPROVED_FOR_HUMAN_DIALOGUE
QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW
QUESTION_REVIEW_INCONCLUSIVE
```

## 9. JSON Schema

`evaluation.schema.json` usa Draft 2020-12. Permite templates vacíos para su
distribución, pero una evaluación con `completed=true` exige:

- dos inspecciones de píxeles marcadas `true`;
- ocho valores no nulos de la enumeración congelada;
- ocho justificaciones no vacías;
- resultado global permitido y no nulo;
- atestación de inspección directa;
- atestación de no geolocalización;
- atestación de no responder como usuario;
- atestación de no reformular la pregunta.

Se verificó el comportamiento con tres fixtures: template vacío válido,
evaluación incompleta rechazada y evaluación completamente justificada válida.

## 10. Integridad

La auditoría directa del ZIP confirmó:

```text
5 casos
10 imágenes
5 preguntas
5 templates vacíos
5 manifests de caso
4 archivos globales
29 archivos totales
0 archivos ocultos
0 IDs fuente filtrados
10/10 hashes de imagen PASS
5/5 preguntas byte-exactas PASS
5/5 templates vacíos PASS
JSON Schema PASS
```

El primer ZIP v1 se preservó como artefacto intermedio no entregable. La identidad
de este documento corresponde exclusivamente al ZIP final v2, cuyo schema exige
justificaciones completas.

## 11. Preservación

- cero inferencias nuevas;
- cero GPU;
- cero E1;
- cero respuestas humanas solicitadas;
- ninguna pregunta modificada;
- V7, Worker V9, rankings, cohorte, raws y autorizaciones intactos;
- sin commit, push, PR o merge.

## 12. Verificación final

```text
223 tests DQ-DEV.6.x PASS
py_compile PASS
git diff --check PASS
ZIP content validation PASS
JSON Schema behavior PASS
zero compute processes
```

La fase termina con el paquete listo para descarga y revisión externa separada.
