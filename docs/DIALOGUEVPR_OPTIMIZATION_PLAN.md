# Optimización de DialogueVPR

El [MVP de DialogueVPR](MVP_DIALOGUEVPR.md) documenta el flujo actual,
los modos de admisión y la abstención. El
[registro experimental](EXPERIMENTS.md) recoge las ejecuciones y sus
resultados. Este documento conserva el diseño histórico de las
variantes y las hipótesis de optimización que motivaron los ensayos.

## Diseño histórico de las variantes

La salida rechazada de Q2 contenía dos interrogativas ligadas:

> ¿Qué material se usa para el pavimento en la plaza? ¿Es de baldosas grandes, de adoquines, de piedra o de hormigón?

La segunda ofrece ejemplos para precisar la primera; no introduce necesariamente
otra pregunta independiente. Esta observación motiva la variante flexible, pero
no revierte el rechazo histórico ni amplía el fragmento autorizado en Q2.

| Variante | Diálogo | Actualización de Qwen textual y CT2L |
|---|---|---|
| A. **DialogueVPR-Single** | Tres rondas, una pregunta por ronda. | Después de cada respuesta. |
| B. **DialogueVPR-Flexible** | Tres rondas, con una pregunta principal y aclaraciones complementarias dentro de cada ronda. | Después de cada ronda. |
| C. **DialogueVPR-Batch** | Generación agrupada de varias preguntas. Las siguientes preguntas del lote no se adaptan a las respuestas anteriores. | Una única actualización posterior al lote; posibilidad de calcular rankings intermedios bajo demanda, registrados por separado de la trayectoria principal. |

**B es la opción preferente para estudiar**, sin descartar A ni C ni decidir
anticipadamente la configuración definitiva. Como parte de la optimización se
comparará DQ-Pilot en CPU y GPU, separando coste de generación y coste de las
actualizaciones textuales y de ranking. La utilidad de las aclaraciones y el
esfuerzo humano deben estudiarse, no darse por supuestos.

En las tres variantes se conservarán la descripción original, preguntas y
respuestas completas, historial por ronda y descripciones acumuladas. Los
rankings y puntuaciones conservarán la evolución geográfica de los candidatos,
la reserva Top-50 persistente, la procedencia y las evidencias. La salida será
compatible con el futuro reranker VLM, sin habilitarlo en el piloto actual.

### Orden histórico de trabajo

1. Recuperar literalmente Q2, sin repetir inferencias.
2. Recibir la respuesta humana tras la revisión perceptual.
3. Ejecutar E2.
4. Completar Q3 y E3.
5. Optimizar DQ-Pilot en CPU y GPU y estudiar A, B y C.
6. Seleccionar la configuración definitiva.
7. Integrar y simplificar el frontend.
8. Validar e integrar el reranker VLM.
9. Completar la validación final y el PR.

Este orden no autoriza iniciar automáticamente las tareas posteriores.

## Diseño de optimización tras el primer cierre E0–E3

El [informe de preparación offline](DQ_FLEXIBLE_OFFLINE.md) registra el contrato, las mediciones y el ensayo conciso pendiente de autorización.

El [cierre funcional E0–E3](DQ_E3_FUNCTIONAL_CLOSURE.md) congela la referencia:
DQ-Pilot oficial CPU BF16/SDPA, Qwen textual CPU BF16 y CT2L CUDA con carga
directa. Conserva prompts, hashes, paneles, salida privada, terminales,
estadísticas de memoria y rankings. Q1–Q3 produjeron 438, 455 y 431 tokens en
503, 503 y 452 s. El primer token tardó 151, 128 y 112 s. Después del primer
token quedaron unos 352, 375 y 340 s; allí está el mayor coste medido. Q2 y Q3
acabaron con rechazo contractual, así que la tasa de publicación directa
también debe medirse.

La opción preferente **B, Flexible**, mantiene tres rondas adaptativas.
Cada ronda registra una pregunta principal y solo aclaraciones opcionales
del mismo referente. Después de la respuesta se ejecutan Qwen textual y
CT2L. Se conservan las tres revisiones y los cuatro rankings. La opción
**C, Batch**, generaría todas las preguntas en una inferencia sobre E0,
recogería respuestas secuenciales y ejecutaría Qwen y CT2L una vez al final,
con rankings intermedios bajo demanda. C sacrifica adaptación a respuestas
y rankings nuevos. Solo se abre si B incumple un presupuesto de latencia
acordado o C demuestra una ventaja experimental relevante.

1. **Medir y diseñar el contrato offline.** Con el tokenizer fijado,
   contar los tokens antes de la pregunta, dentro del bloque y después en
   las tres salidas conservadas. Registrar método y distinguir retokenización
   de IDs de generación si aquellos no se guardaron. Medir preparación de
   imágenes, forward visual y prefill textual cuando el backend permita
   separarlos, TTFT y decodificación después del primer token. Validar con
   fixtures una principal, cero o más aclaraciones de esa principal,
   rechazo de preguntas independientes, referencias inequívocas a elementos
   de la escena y retención íntegra de la salida nativa.
2. **Reducir tokens en CPU antes de cambiar el backend.** Mantener checkpoint,
   panel, historial, dtype, guardas y selección determinista. Comparar con
   el baseline un único prompt/conjunto de delimitadores que pida una salida
   estructurada concisa y solo el razonamiento imprescindible. Si aparecen
   truncamientos, revisar el presupuesto y el fin de secuencia antes de
   recortar más. Medir publicación directa, novedad, facilidad de respuesta,
   calidad de aclaraciones, TTFT, tokens y tiempo total con revisión ciega
   sobre un conjunto pequeño de desarrollo no sellado. Luego comparar
   como máximo dos configuraciones de hilos y kernels CPU compatibles con SDPA.
3. **Calificar GPU GB10 sin ampliar las guardas.** Separar en pruebas
   sucesivas la verificación y carga, primer forward visual/textual y
   una generación acotada. Acreditar cgroup, StageLease y liberación en
   cada paso. Medir reclaim, swap, PSI y DRAM compartida además del
   asignador CUDA. Solo si la traza muestra que la ruta actual de carga
   duplica memoria, comprobar compatibilidad de shards, meta, mmap y
   asignación directa con parámetros y buffers; reutilizar el cargador
   actual como referencia. Medir equivalencia de salidas de desarrollo.
4. **Probar una alternativa GPU solo si hace falta.** Seleccionar un
   backend y un formato de cuantización que soporten explícitamente las
   capas y el procesador visual de este checkpoint en ARM64/GB10.
   Comparar contra BF16 con el mismo contexto, rúbrica y guardas. Detener
   esa ruta si invalida preguntas, cambia el contrato o agrava el cierre
   y la memoria. Evitar una matriz de backends sin hipótesis.
5. **Reutilización solo tras medir latencia y DRAM retenida.** Reutilizar
   contexto visual únicamente cuando coincidan hashes, orden e identidad
   del panel; invalidar cuando cambie el ranking o las fotos. Medir si
   residencia secuencial de modelos deja margen para Qwen y CT2L, sin
   solaparlos. Optimizar Qwen después si su carga total sigue pesando en
   B; mantener el prompt y la fidelidad semántica como control. Comparar B
   y C con coste total, calidad, estabilidad y carga para el usuario.

**Primer experimento recomendado.** Auditoría offline de tokens con replay
de los tres rechazos/aceptaciones en fixtures. Congelar una variante de
prompt conciso y un conjunto mínimo de 3–5 paneles de desarrollo. Presentar
para autorización una comparación pareada con la referencia disponible;
reutilizar resultados comparables y ejecutar solo lo que falte. Criterio de
avance propuesto: reducción de al menos 30 % de tiempo total de generación
en la mediana, sin pérdida de casos publicables ni deterioro en la revisión
ciega. Con una muestra pequeña, usarlo como criterio de desarrollo. Si el
ahorro viene solo de preguntas truncadas, rechazar la variante.

## Optimización del sistema integrado con N fijo

Mantener M exhaustivo, N = 50, K_dialogue = 10 y K_output = 10. Medir
carga, TTFT, generación, RSS/cgroup, RAM/swap/PSI, tokens visuales,
fotografías y llamadas por consulta. Aislar residencia, inicialización,
procesamiento por lotes, selección y reutilización de vistas y tokens.
Medir aparte consultas geométricas con índice reutilizado y combinación
de puntuaciones. Comparar rendimientos con la misma reserva y evidencia.

### Contrato para el almacenamiento temporal de fotografías

Identificar referencias por proveedor, ID Mapillary y variante. Indexar
el contenido por SHA-256. Conservar licencia, atribución, tamaño, último
acceso y referencias activas por sesión y etapa. Separar namespaces
interactivo y experimental. Proteger los activos experimentales y los
blobs con referencias activas. Compartir una copia física cuando sea
compatible.

Cuota interactiva inicial de diseño de 256 MiB y caducidad de 24 h.
Reservar espacio antes de adquirir fotografías del lote activo de hasta
50 candidatos. Si falta espacio, aplazar la adquisición y registrar la
evidencia indeterminada con el fallback correspondiente. Publicar blobs
de forma atómica y verificar su hash. Reconciliar temporales huérfanos
bajo exclusión mutua. Conservar metadatos aunque expire el binario.
Implementación y validación pendientes, sin migrar activos históricos.
