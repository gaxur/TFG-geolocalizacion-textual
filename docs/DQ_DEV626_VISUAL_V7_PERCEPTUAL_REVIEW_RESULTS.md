# DQ-DEV.6.26: importación de revisión perceptual externa V7

## 1. Decisión

```text
VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED
```

La primera entrega quedó bloqueada porque era byte-exacta al paquete vacío
distribuido en DQ-DEV.6.25. Las secciones 2-11 conservan ese diagnóstico. Una
segunda entrega, con cinco evaluaciones completas, superó todas las comprobaciones
y se importó en una raíz nueva; véanse las secciones 12-20.

El criterio fail-closed de DQ-DEV.6.26 exige detenerse ante cualquier problema de
integridad, esquema o correspondencia. La integridad y correspondencia pasan,
pero no existen evaluaciones externas completadas que importar.

## 2. Ruta recibida

La ruta relativa indicada inicialmente no existe:

```text
review-import/DQ_DEV625_V7_REVIEW_COMPLETED.zip
```

Se utilizó la ruta absoluta indicada al final del encargo:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual-maplibre-pgx/DQ_DEV625_V7_BLIND_PERCEPTUAL_REVIEW.zip
```

## 3. Identidad del ZIP

```text
SHA-256:
9784fccd37cfa86d9b13e3c0bd451f7e35853017daaefbb037bdab7ff47adb47
```

Esta identidad coincide exactamente con el ZIP vacío publicado por DQ-DEV.6.25:

```text
/tmp/opencode/dq-dev625-final/DQ_DEV625_V7_BLIND_PERCEPTUAL_REVIEW.zip
9784fccd37cfa86d9b13e3c0bd451f7e35853017daaefbb037bdab7ff47adb47
```

`unzip -t` pasó para sus 29 entradas. No hay corrupción del contenedor ZIP.

## 4. Validación del esquema

Los cinco archivos `evaluation.template.json` son válidos contra
`evaluation.schema.json` como templates vacíos. Ninguno satisface el contrato de
una evaluación completada:

| Caso | `completed` | Imágenes inspeccionadas | Dimensiones valoradas | Justificaciones | Resultado global |
|---|---:|---:|---:|---:|---|
| CASE-01 | `false` | 0/2 | 0/8 | 0/8 | `null` |
| CASE-02 | `false` | 0/2 | 0/8 | 0/8 | `null` |
| CASE-03 | `false` | 0/2 | 0/8 | 0/8 | `null` |
| CASE-04 | `false` | 0/2 | 0/8 | 0/8 | `null` |
| CASE-05 | `false` | 0/2 | 0/8 | 0/8 | `null` |

Las cuarenta dimensiones conservan valor y justificación `null`. Las diez marcas
`pixel_inspection_performed` siguen en `false`. No existe ningún resultado global
permitido que agregar.

## 5. Correspondencia criptográfica

La comprobación read-only frente al ZIP original y el vínculo privado pasó:

| Caso ciego | Consulta privada | Pregunta | Hash de pregunta | Hashes de imágenes | JSON de evaluación |
|---|---|---|---|---|---|
| CASE-01 | H28 | MATCH | MATCH | 2/2 MATCH | byte-exacto al template vacío |
| CASE-02 | H29 | MATCH | MATCH | 2/2 MATCH | byte-exacto al template vacío |
| CASE-03 | H31 | MATCH | MATCH | 2/2 MATCH | byte-exacto al template vacío |
| CASE-04 | H33 | MATCH | MATCH | 2/2 MATCH | byte-exacto al template vacío |
| CASE-05 | H36 | MATCH | MATCH | 2/2 MATCH | byte-exacto al template vacío |

Vínculo privado verificado:

```text
/tmp/opencode/dq-dev625-v7-private-linkage-v2.json
SHA-256 0ba2c4844fcae02f900f76940adc495415427350a2719ebcf838f00962686d2c
```

No se abrió GT ni se publicó el vínculo en un artefacto de resultados importados.

## 6. Importación

```text
evaluaciones importadas: 0
JSON externos preservados como resultados: 0
directorio de importación creado: no
métricas perceptuales nuevas: no
```

Los JSON vacíos permanecen dentro del ZIP recibido, cuya procedencia y hash se
documentan aquí. Copiarlos a una raíz de resultados habría presentado templates
como evaluaciones externas, por lo que no se hizo.

## 7. Métricas N=6

No se recalculan métricas perceptuales. El último estado válido sigue siendo el de
DQ-DEV.6.24:

```text
ASK raw                               6
ASK aceptados automáticamente         5
ASK rechazados automáticamente        1
Revisadas perceptualmente             0
Aprobadas                             0
Rechazadas perceptualmente            0
Inconclusas tras revisión             0
No revisadas                          5
Rechazo automático fuera de revisión  1 (H37)
```

Estos valores no son resultados importados DQ-DEV.6.26; se citan únicamente para
expresar que el estado previo no cambió.

## 8. Rechazos y limitaciones

No existen motivos perceptuales externos que analizar. Inventarlos a partir de
preguntas, aceptación automática o metadatos violaría el protocolo.

H37 conserva exclusivamente su rechazo automático histórico:

```text
question:spatial_relation_requires_separate_evidence_contract
```

No debe contarse como rechazo de la revisión externa. Las limitaciones de las
preguntas H28/H29/H31/H33/H36 permanecen sin evaluación perceptual.

## 9. Acción requerida

Debe proporcionarse un ZIP realmente completado, preferiblemente en:

```text
review-import/DQ_DEV625_V7_REVIEW_COMPLETED.zip
```

Cada uno de los cinco JSON debe conservar pregunta, IDs y hashes y contener:

- `reviewer_attestation.completed=true`;
- dos `pixel_inspection_performed=true`;
- ocho valores no nulos `PASS`, `PARTIAL`, `FAIL` o `UNCERTAIN`;
- ocho justificaciones no vacías;
- resultado global permitido no nulo;
- las cuatro atestaciones obligatorias en `true`.

Una nueva importación deberá usar una identidad DQ-DEV.6.26 posterior y no
sobrescribir este diagnóstico.

## 10. Preservación

- cero inferencias nuevas;
- cero GPU;
- cero E1;
- cero resultados importados;
- V7, Worker V9, rankings, cohorte, raws y autorizaciones intactos;
- sin commit, push, PR o merge.

## 11. Verificación final

```text
ZIP integrity PASS
29/29 entries PASS
5/5 templates schema-valid but incomplete
5/5 questions MATCH
10/10 image hashes MATCH
5/5 private links MATCH
0 evaluations imported
```

La fase se detiene sin calcular métricas perceptuales ni análisis de rechazo
externo inexistentes.

## 12. Continuación con el ZIP completado

Se recibió posteriormente:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual-maplibre-pgx/review-import/DQ_DEV625_V7_REVIEW_COMPLETED.zip
```

Identidad exigida y observada:

```text
5492d4788e7ee4a0e8a74f1fd197956abed165d441cca4ff82b926db172b0d5c
```

El ZIP contiene exactamente los cinco archivos `CASE-01.evaluation.json` a
`CASE-05.evaluation.json`, sin entradas adicionales, rutas inseguras o corrupción.

## 13. Schema y completitud

Se validó contra el schema byte-exacto del ZIP final DQ-DEV.6.25:

```text
evaluation.schema.json
SHA-256 46d29d13281121de268dff521d13d555c76fcffdd15c21e245c8941caa670900
```

Los cinco documentos cumplen Draft 2020-12 y contienen:

- `completed=true`;
- 10/10 imágenes marcadas como inspeccionadas;
- 40/40 dimensiones valoradas;
- 40/40 justificaciones no vacías;
- cinco resultados globales permitidos;
- las cuatro atestaciones obligatorias en `true`.

| Caso | SHA-256 del payload externo |
|---|---|
| CASE-01 | `64ba0bdcb4dbbd6e45ac825a018f9a9c9f6585ad883920443d200fbffbea795b` |
| CASE-02 | `7ab17741d4fd38801b0c608e1a52e6378587282f7286562a344c300c51fff19d` |
| CASE-03 | `3e3ace3fcfb4c3f8fc50b511f0c3959cdf391029fe14e59c61e7c7815b93cc77` |
| CASE-04 | `21b9f7e4d22e0982ea02220ec0efcef8e95ebb3848960634a68f3dc658d9d23f` |
| CASE-05 | `0bc4bd893823dd85649db09d484f1fe0ada8e45f3a099264f844dbc957559211` |

## 14. Correspondencia e importación

Preguntas, hashes publicados, IDs ciegos y los dos hashes de imagen de cada caso
coinciden con el paquete original. El vínculo privado original produjo:

| Caso | Consulta | Resultado externo |
|---|---|---|
| CASE-01 | H28 | `QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW` |
| CASE-02 | H29 | `QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW` |
| CASE-03 | H31 | `QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW` |
| CASE-04 | H33 | `QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW` |
| CASE-05 | H36 | `QUESTION_APPROVED_FOR_HUMAN_DIALOGUE` |

No se abrió ni utilizó GT. La importación se materializó en:

```text
/tmp/opencode/dq-dev626-v7-perceptual-review-import-v2/
```

Los cinco payloads se conservaron byte a byte en `external-originals/`. Los
sidecars de `provenance/` registran ZIP, schema, vínculo privado, consulta asociada
y prohibiciones, sin modificar los documentos externos.

```text
manifest.json
795119af093b60648832a00a67e0e4a06b47d152ba5cf5ccb76cf8b8aa92f0a1

metrics.json
a185af816031cd8d956011e8e58bd7f4050450137c56985576ef7ae05b3f61de
```

## 15. Resultados individuales

### H28: rechazada

La pregunta es comprensible, pero no se observa un letrero de farmacia. Los
balcones son parcialmente observables, aunque no se acredita el material exacto.
Fallan grounding, presuposiciones y utilidad discriminativa: el rasgo específico
que debía distinguir, la farmacia, no está sustentado.

### H29: rechazada

No se observa un arco de piedra que atraviese un edificio ni una plaza encuadrada
a través de él. Fallan grounding, observabilidad, presuposiciones, relación
espacial y discriminación. El edificio rojizo aislado no valida la configuración.

### H31: rechazada

Se observan edificios y algunas arcadas, pero no el pasaje con columnas situado a
la izquierda de una cafetería. “El edificio”, “delante” y “a la izquierda” carecen
de referente estable. Fallan contestabilidad, grounding, presuposiciones,
relaciones espaciales y discriminación.

### H33: rechazada

Se observa una fachada amarillenta y publicidad, pero no el texto literal del
cartel ni una intersección inequívoca. Fallan grounding, presuposiciones,
estabilidad temporal y discriminación. Un mensaje publicitario exacto introduce
fragilidad temporal.

### H36: aprobada

Una vista muestra una rampa descendente, señal de altura `2,9 m` y señal de
velocidad `30`; la otra no muestra configuración equivalente. Grounding,
observabilidad y discriminación son `PASS`. Son `PARTIAL` la contestabilidad,
presuposiciones, temporalidad y relaciones: “subterráneo” extrapola más allá de lo
visible y “en la acera” no es exacto.

### H37: rechazo automático histórico

Permanece fuera de la revisión perceptual:

```text
question:spatial_relation_requires_separate_evidence_contract
```

## 16. Métricas agregadas N=6

```text
ASK raw                               6/6
ASK aceptados automáticamente         5/6
ASK rechazados automáticamente        1/6
Revisadas perceptualmente             5/6
Aprobadas para diálogo humano         1/6
Rechazadas perceptualmente            4/6
Inconclusas                           0/6
No revisadas                          0/6
Rechazos totales incluyendo H37       5/6
```

| Dimensión | PASS | PARTIAL | FAIL | UNCERTAIN |
|---|---:|---:|---:|---:|
| Comprensibilidad | 4 | 1 | 0 | 0 |
| Grounding fotográfico | 1 | 0 | 4 | 0 |
| Contestabilidad in situ | 0 | 4 | 1 | 0 |
| Observabilidad | 1 | 3 | 1 | 0 |
| Seguridad de presuposiciones | 0 | 1 | 4 | 0 |
| Estabilidad temporal | 2 | 2 | 1 | 0 |
| Utilidad discriminativa potencial | 1 | 0 | 4 | 0 |
| Seguridad de relaciones espaciales | 1 | 2 | 2 | 0 |

No se extrapolan porcentajes ni se afirma mejora de Recall@K.

## 17. Limitaciones de las preguntas Qwen3-VL

Los rechazos muestran tres problemas dominantes:

1. **Grounding insuficiente:** 4/5 `FAIL`; se compusieron objetos, texto o
   configuraciones no visibles en las imágenes.
2. **Presuposiciones no seguras:** 4/5 `FAIL`; los rasgos se presentaron como
   existentes en lugar de comprobarlos de forma cauta.
3. **Discriminación no demostrada:** 4/5 `FAIL`; el elemento distintivo era
   precisamente el no acreditado y los rasgos restantes eran genéricos.

También aparecen relaciones dependientes del encuadre (`delante`, `a la
izquierda`, `a través de`) y dependencia temporal de comercios/carteles. H36
sugiere mayor robustez cuando la pregunta se apoya en infraestructura grande,
visible y contrastiva, pero sigue siendo un único caso development.

## 18. Limitaciones metodológicas

- La revisión se declara externa mediante ChatGPT; la independencia organizativa
  del revisor no se verifica más allá de las atestaciones persistidas.
- Las imágenes proxy pueden diferir de la perspectiva y estado actual del entorno.
- La utilidad discriminativa se evalúa solo entre dos vistas, no la galería.
- Una respuesta negativa no excluye automáticamente un candidato.
- N=6 no permite validación general ni inferencia estadística.

## 19. Conclusión

```text
VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED
```

Solo una de cinco preguntas aceptadas automáticamente superó la revisión
perceptual. La tasa de rechazo impide promover V7 como generador fiable sin una
revisión posterior. H36 puede continuar únicamente con autorización separada;
DQ-DEV.6.26 no inicia E1 ni solicita respuestas.

## 20. Verificación de la continuación

```text
ZIP SHA-256 exacto PASS
5/5 JSON schema PASS
10/10 inspecciones atestadas
40/40 dimensiones valoradas
40/40 justificaciones presentes
5/5 preguntas e identidades MATCH
10/10 hashes de imagen MATCH
5 payloads externos preservados byte a byte
0 GT
0 inferencias nuevas
0 E1
```
