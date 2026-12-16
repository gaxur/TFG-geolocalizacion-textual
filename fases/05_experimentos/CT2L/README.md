# Experimentos de CrossText2Loc

## 1. Objetivo

Cuantificar cuánto del resultado final queda determinado por la recuperación inicial y qué margen ofrece la reserva a los refinadores.

## 2. Funcionalidad

### Criterio de interpretación · desarrollo exterior

La comparación pareada contempla cobertura del Top-50, techo de recuperación y cambios de Top-10 sobre los mismos candidatos. Los estudios Top-100 y el protocolo con vecinos preseleccionados se conservan como antecedentes con un universo diferente. En H33 se verificaron las 1.671 puntuaciones y el orden exacto. En C3 E1 histórico, la etapa con proyección duró 0,1110 s frente a 26,9348 s de repetición. Esa diferencia de etapa exige igualdad de entrada y liberación. R3 tiene IDs distintos y requiere CT2L E1 físico. La vía protegida necesita la vinculación del supervisor entre cálculo de origen y reserva de destino.

[Implementación y reproducción](../../04_integracion_ia/CT2L/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

## 3. Modelo, versión y procedencia

Los ensayos conservan la revisión de CrossText2Loc, los pesos congelados y el procesamiento de CLIP. La reproducción de Nueva York y la transferencia a Madrid mantienen protocolos distintos.

## 4. Características técnicas

La representación de Madrid permite cotejar las 1.671 posiciones del ranking y distinguir una permutación de filas de una diferencia de puntuación.

## 5. Arquitectura

La descripción admitida pasa al codificador textual. El índice de la galería da significado geográfico a cada posición de la matriz visual.

## 6. Fundamentos

Un refinador limitado a una reserva no puede recuperar un candidato ausente de ella. La cobertura de la reserva acota el éxito alcanzable.

## 7. Algoritmos y fórmulas

Ordenar por similitud coseno y conservar el orden exacto ante empates según el protocolo de la serie. Para un umbral espacial, evaluar el mínimo de las distancias de los primeros k candidatos.

## 8. Implementación del TFG

Las series usan el mismo [componente de integración](../../04_integracion_ia/CT2L/README.md). El contraste de dispositivos conserva sus propios recibos y criterios numéricos.

## 9. Entradas y salidas

Guardar por consulta la huella de la descripción, los tokens, el orden de galería, las puntuaciones, la reserva y la salida visible.

## 10. Integración

La evaluación de preguntas compara E0 y cada estado posterior a respuesta sobre la misma galería. OSM y VLM reciben la reserva del último estado admisible.

## 11. Configuración

En el desarrollo actual se retienen 50 candidatos y se muestran diez. Indicar explícitamente las series anteriores con otro tamaño.

## 12. Dependencias

Se requieren el índice, la matriz, el codificador textual y el preprocesamiento de la misma versión. Comprobar la procedencia antes de cargar.

## 13. Dispositivo y justificación

El pase protegido del 16 de diciembre utilizó CPU y una sola evaluación del modelo. Las pruebas de equivalencia en GB10 tienen su propia serie.

## 14. Optimizaciones

Separar la codificación previa de la galería del coste de cada descripción permite comparar la latencia de las consultas.

## 15. Problemas encontrados

Cambiar el orden de identificadores sin cambiar la matriz conserva dimensiones y puede asignar puntuaciones a lugares equivocados.

## 16. Soluciones

Contrastar la correspondencia fila por fila, las puntuaciones completas y ambos prefijos antes de aceptar una proyección.

## 17. Experimentos

<a id="docs-ct2l_independent_qualification"></a>

<a id="docs-ct2l_independent_qualification-crosstext2loc-independiente-y-calificación-de-equivalencia-en-gb10"></a>

### CrossText2Loc independiente y calificación de equivalencia en GB10

<a id="docs-ct2l_independent_qualification-perfil-objetivo-aceptado-y-estudio-offline-de-latencia"></a>

#### Perfil objetivo aceptado y estudio offline de latencia

El titular aceptó la equivalencia numérica y operativa del perfil
independiente para el alcance E3 `25ccbc53…df0e`. El perfil objetivo
es GB10 con tensores FP32, permiso TF32 de cuBLAS y TF32 de cuDNN
desactivado. Usa el venv propio, el checkpoint y tokenizer CLIP
originales, Expanded Positional Embedding, normalización L2 y la
galería original. Conserva similitud coseno exhaustiva sobre 1.671
candidatos, reserva 50, diálogo 10, salida 10 y desempate ascendente
por ID. La custodia enlaza el vector, los scores, las tres ramas,
los terminales, MemoryGuard, StageLease, postflight y las
autorizaciones consumidas. El despacho efectivo de TF32 y la
identidad del vector histórico original permanecen indeterminados.
CPU queda como alternativa en reserva.
Recibo de consolidación y activos (evidencia local).

La pared de autorización a persistencia de fases fue **28,258 s**.
El intervalo de eventos CUDA de codificación fue **283,444 ms**.
El asignador reservó **560 MiB** y el máximo muestreado del cgroup
fue **952,789 MiB**. El pico exacto del cgroup quedó sin lectura.
Las duraciones siguientes proceden de la misma traza y contienen
tramos anidados.

| Coste observado | Estudio offline y condición de equivalencia |
|---|---|
| Preflight 8,111 s y postflight 8,109 s entre muestras | La suma de ventanas observadas es 16,220 s. Mantener sus muestras, límites y comprobaciones. |
| Entorno 6,538 s e importaciones instrumentadas 3,406 s | Reutilizar referencias de `torch`, `clip` y `clip.simple_tokenizer` dentro del proceso. La traza muestra dos invocaciones por módulo, con las adicionales de microsegundos. Los imports iniciales y la validación del venv dominan este tramo. Conservar la verificación de orígenes, RECORD, ELF y bibliotecas. |
| Recursos 1,193 s | Dentro de una comprobación, leer y hashear los mismos bytes una vez para obtener a la vez identidad y contenido. Las verificaciones separadas en el tiempo tienen que seguir detectando sustituciones entre autorización, armado y carga. |
| Torre textual a GB10 2,329 s dentro de carga 2,370 s | El cargador directo ya evita cargar la torre visual. Toda propuesta de reducir una copia deberá demostrar la misma identidad del checkpoint, la misma entrada y salida FP32 y el mismo cierre de recursos. Medir carga y transferencia por separado en operaciones futuras admitidas. |
| Galería 179,069 ms | Un cotejo CPU de la misma matriz contigua de 5.133.312 bytes reprodujo la huella y orden sellados en 23 lecturas por método. El hash por vista de buffer evita una copia y tuvo mediana 2,071 ms frente a 2,173 ms copiando. Es una medición local con la matriz ya materializada. El ahorro operativo queda pendiente. |
| Persistencia 12,835 ms y publicación 0,045 ms | Una serialización canónica por documento permitiría obtener los bytes y su SHA-256 juntos. Mantener escritura durable, promoción atómica y comprobación independiente al publicar. Prioridad menor por el coste observado. |

El estudio deja propuestas para integrar tras una comprobación de
igualdad de bytes, puntuaciones, orden, fallos y reanudación. El
paquete calificado conserva su sello. Los ahorros de campaña se
estimarán con operaciones admitidas representativas, incluyendo
reutilización, camino frío, rondas, observador, selector F5.3 y
coste visual. Cotejo de la matriz (evidencia local) ·
[Inventario vigente de modelos](../../06_analisis_documentacion/Reproducibilidad/README.md#inventario-operativo-de-los-cinco-modelos).

<a id="docs-ct2l_independent_qualification-comparador-de-historial-y-preparación-de-calificaciones"></a>

#### Comparador de historial y preparación de calificaciones

<a id="docs-ct2l_independent_qualification-qwen-textual-con-historial-activo"></a>

##### Qwen textual con historial activo

El candidato v2 reconstruye las proposiciones activas desde el
literal inicial, cada respuesta de DialogueVPR y la propuesta
nativa enlazada. Comprueba los hashes del estado, del turno y de
la salida. Usa las preguntas para acotar un referente cuando
existe soporte previo inequívoco. Detecta omisiones, inserciones,
contradicciones, alteraciones de referente, cantidad, relación,
polaridad e incertidumbre. Admite paráfrasis y divisiones en
unidades diferentes cuando las proposiciones se conservan.

Las correcciones explícitas de la forma cubierta identifican
una proposición anterior y un reemplazo del mismo alcance. Si se
retira una unidad compuesta, el candidato exige que el nuevo
bloque reincorpore todos los otros hechos de esa unidad. Las
unidades ajenas a la corrección mantienen sus hashes. Una
sustitución ambigua, una cláusula fuera de gramática o la pérdida
de un hecho impiden publicar el checkpoint candidato.

| Archivo de desarrollo | Resultado en ambos montajes | Proposiciones activas |
|---|---|---:|
| E0 | Cobertura completa del literal y traducción | 12 |
| E1 | Fachada y comparación con referente local | 17 |
| E2 | Relaciones, negación del tipo de cruce y accesos | 22 |
| E3 | Grado de vegetación e incertidumbre de existencia y tipo de árbol | 25 |

El cotejo aplicó el mismo comparador a los estados y peticiones
archivados de FastAPI ordinario y factorial. La salida completa
del comparador coincidió en ambos. Las revisiones archivadas
entran únicamente como bytes del sello histórico. Los dictámenes
se reconstruyen desde los literales y las propuestas nativas.
Los controles independientes de E0–E3 cubren conservación de
modificadores, reformulaciones, referencias bajo pregunta,
pérdida acumulada, correcciones falsas, corrección válida,
alteración del historial y reanudación.
Recibo y hashes (evidencia local) ·
[Comparador](../../../src/tfg_phase0/dialogue_proposition_history.py) ·
[Controles](../../04_integracion_ia/DialogueVPR/tests/test_dialogue_proposition_history.py).

Se propone una sola admisión para el puerto común de sesiones,
con verificación del mismo recibo al aplicar la transición. Antes
de convertirla en política definitiva, calificar a ciegas
descripciones y diálogos representativos fuera de E0–E3. Medir
cobertura, rechazos correctos y falsas admisiones con paráfrasis,
negación, correcciones y correferencia. La cobertura actual queda
acotada a las construcciones implementadas. La política operativa
conserva su alcance durante esta preparación.

El control del ejecutor registró un fallo `INVALID_TEXT` con
el checkpoint anterior como diagnóstico y la fila sin resultado.
El ejecutor avanzó hasta la pausa de ventana de la fila siguiente.
La reanudación conservó la misma identidad y la fila terminal
previa quedó fuera de nuevos intentos. Para la integración futura
se propone incluir el hash del recibo de admisión con el terminal
y conservar separados el fallo textual, el fallo técnico y
la pausa recuperable. [Prueba del ejecutor](../../../tests/test_factorial_runtime_adapter.py).

<a id="docs-ct2l_independent_qualification-dq-pilot-vlm-y-f53"></a>

##### DQ-Pilot, VLM y F5.3

El perfil candidato **Q1 v2, Q2 v4 y Q3 v5** conserva el generador
único DQ-Pilot. Q1 explicita la novedad frente a datos previos, Q2
ancla las referencias del testigo y Q3 estructura preguntas,
aclaraciones y respuestas literales con su incertidumbre.
Se conserva el cotejo exacto de paneles Mapillary de 10/9/9
imágenes, orden, hashes, procesamiento visual y validadores
comunes. Los hashes de petición y sistema, historial,
fotos y recibos identifican las tres rondas. Configuración y diffs (evidencia local).

Se verificaron los tres postflights y StageLease, el intérprete
independiente, las dependencias, el manifiesto del checkpoint y
los auxiliares del procesador. Los recibos enlazan GB10
BF16/SDPA secuencial, encoder visual, prefill, formato de
pregunta, liberación y preservación de respuestas. La pared de
worker fue **74,975 / 33,359 / 36,330 s** y la generación
**52,317 / 13,516 / 16,407 s**. La evidencia real corresponde a
las rondas archivadas. El candidato compartido tiene paridad
offline de peticiones y su robustez real queda para calibración.
Recibos, versiones y hashes (evidencia local).

El plan conjunto de Qwen3-VL-8B-Instruct en GB10 BF16/SDPA
reproduce configuración y 167 activos por montaje, con
identidad de contenido al normalizar las rutas privadas.
Conserva Top-50, beta 0,1, gate, política y fallbacks exactos.
Los 16 veredictos de H33 sirven como referencia histórica
de cuatro vistas. E3 conserva su fallback neutro. Falta un
handoff cerrado de DialogueVPR con claims visuales admisibles
y vistas autorizadas, vinculado a un lanzamiento singular.

La futura calificación F5.3 requiere un selector GB10
supervisado, una alternativa positiva sustentada con referencia
fijada y un control de abstención para ambigüedad irresoluble.
Los tres catálogos existentes y su prueba de tokenizer y LMFE
quedan vinculados al pliego. El cierre determinista CPU E3
queda acreditado para v2. Las selecciones simuladas de los
controles prueban la ruta y el rechazo global.

El pliego fija estos criterios y sus huellas. Los alcances
ejecutables se cerrarán con las entradas elegibles y, para
F5.3, el puerto que ejecute el selector acotado. La autorización
se solicitará sobre cada alcance ejecutable. DQ-Pilot y Qwen
reutilizan sus recibos históricos y quedan para la calibración
con entradas nuevas.
Pliego de calificaciones (evidencia local) ·
Huellas (evidencia local).

<a id="docs-ct2l_independent_qualification-resultado-del-contraste-tf32-autorizado"></a>

#### Resultado del contraste TF32 autorizado

El 1 de diciembre de 2026 se verificó el alcance
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e` y se
consumió su autorización en un lanzamiento. El worker cargó una vez el
checkpoint original y codificó una vez el literal E3 archivado, con
182 posiciones efectivas. El entorno independiente usó Python 3.12.3 AArch64,
PyTorch 2.11.0+cu130 y NVIDIA GB10 (12.1), con tensores FP32.
PyTorch registró `high`, cuBLAS con permiso TF32 y cuDNN con TF32 desactivado.
Ambos overrides de entorno estaban ausentes. El despacho efectivo de
kernels queda indeterminado. Hubo cero reintentos, descargas y respaldo CPU.
Se mantuvieron StageLease, DQ56, ambas guardas de memoria, watchdog
de 240 s, límite de 24 GiB del cgroup y swap del cgroup limitado a cero.
Alcance (evidencia local) ·
Recibo del worker (evidencia local).

<a id="docs-ct2l_independent_qualification-equivalencia-y-orden"></a>

##### Equivalencia y orden

| Par de configuraciones | Error máximo | Error medio | Top-1 y Top-10 ordenados | Top-50 ordenado | Jaccard@10 / @50 | Inversiones / desplazamiento máximo |
|---|---:|---:|---|---|---|---:|
| Histórico ↔ independiente desactivado | 1,5731156 × 10⁻⁴ | 3,0864822 × 10⁻⁵ | Iguales | Distinto | 1,0 / 1,0 | 405 / 5 |
| Histórico ↔ independiente permitido | **0** | **0** | Iguales | Igual | 1,0 / 1,0 | **0 / 0** |
| Independiente desactivado ↔ permitido | 1,5731156 × 10⁻⁴ | 3,0864822 × 10⁻⁵ | Iguales | Distinto | 1,0 / 1,0 | 405 / 5 |

Las 1.671 similitudes FP32 y el orden completo coinciden con la
referencia bajo el perfil permitido. El máximo y la media cumplen
los límites sellados de `3 × 10⁻⁶` y `5 × 10⁻⁷`, respectivamente.
El Top-1 común termina en `R0005_C0016`. Los pares 16/17 y 43/44
intercambian posición en la configuración desactivada. El desempate
es por `candidate_id` ascendente y hubo cero grupos de empate exacto
en las tres ramas. El cambio de permiso elimina la divergencia
observada en los cosenos de esta consulta. Para el par histórico y
desactivado quedan 478 descensos y 1.193 aumentos, con P50 del error
absoluto `2,4512 × 10⁻⁵` y P95 `7,8969 × 10⁻⁵` por rango más próximo.
Comparador con todas las similitudes y posiciones (evidencia local) ·
Distribución, Top-1/10/50 e inventario (evidencia local).

| Vector para el ranking | Componentes | L2 | SHA-256 FP32 little-endian |
|---|---:|---:|---|
| Histórico original | Sin archivo | Sin medición | Sin huella |
| Entorno independiente con TF32 desactivado | 768 | 1,0000000840823717 | `c245712e89772b2c035ea5da4cddc82785ddb42891e81e1c6b81c9d7b9e57f27` |
| Entorno independiente con TF32 permitido | 768 | 1,0000000428556772 | `c5363cbafe1c979f0df6cc7c66c18f2a2944f7fa65609dae4885c0a0ad672531` |

La reconstrucción histórica de diagnóstico tiene norma L2
`0,9999998751463914`. Frente a ella, el vector con permiso tiene
un error L2 de `3,4444 × 10⁻⁵` y un máximo por componente de
`1,6114 × 10⁻⁵`. Los vectores observados del entorno independiente
difieren en L2 `9,6557 × 10⁻⁴`. La igualdad exacta frente al
embedding histórico original sigue indeterminada.
Vector y ranking con permiso (evidencia local) ·
Vector y ranking sin permiso (evidencia local).

<a id="docs-ct2l_independent_qualification-tiempos-y-admisión-operativa"></a>

##### Tiempos y admisión operativa

| Fase | Duración |
|---|---:|
| Preflight vivo, primera a última muestra | 8,111 s |
| Importaciones, suma de los tramos instrumentados | 3,406 s |
| Inicialización CUDA | 14,959 ms |
| Verificación de checkpoint y CLIP | 1,193 s |
| Carga del modelo y transferencia | 2,370 s |
| Codificación, tramo de pared / eventos CUDA | 283,517 / 283,444 ms |
| Similitudes / ordenación | 0,356 / 0,545 ms |
| Persistencia / publicación atómica | 12,835 / 0,045 ms |
| Liberación interna CUDA | 77,937 ms |
| Postflight, primera a última muestra | 8,109 s |
| Tiempo de pared cubierto por la traza del worker | 10,825 s |
| Primera muestra del preflight a última del postflight | 28,072 s |
| Escritura de autorización a escritura de recibo de fases | 28,258 s |

Las fases anidadas se solapan con el tramo que las contiene. El
asignador CUDA registró picos de **499,656 MiB asignados** y
**560 MiB reservados**. El máximo muestreado de `memory.current`
del cgroup fue **952,789 MiB**. El máximo exacto de `memory.peak`
del cgroup quedó sin lectura. Las 13 muestras de MemoryGuard
registraron `OK`. El terminal DQ56 fue **`SUCCEEDED`** con
87 eventos de traza completos. El postflight acreditó salida 0,
retirada del cgroup, ausencia de procesos CUDA y liberación de
StageLease. Los vetos previos siguen como evidencia de estabilidad
condicional. La autoría de sus deltas de presión global sigue
indeterminada.
Recibo de fases (evidencia local) ·
Monitor (evidencia local) ·
Recibo de liberación (evidencia local).

<a id="docs-ct2l_independent_qualification-continuidad-de-los-perfiles"></a>

##### Continuidad de los perfiles

Se consolida el perfil independiente **GB10 FP32 con permiso TF32
de cuBLAS** para el alcance validado. La primera opción sigue
siendo GB10 secuencial con StageLease, DQ56 y MemoryGuard. Si
se estudia una distribución mixta, se priorizarán en GB10
Qwen3-VL-8B, DQ-Pilot, Qwen3-8B textual y el selector híbrido
F5.3 cuando se requiera y esté calificado. F5.3 determinista
condicionado v2, OSM geométrico, agrupamiento y administración
siguen en CPU. La decisión definitiva dependerá de las
mediciones de calibración.

Con hasta cuatro solicitudes por fila con diálogo y una por fila
sin diálogo, la matriz de 400 filas tiene hasta 1.000 solicitudes
lógicas de CT2L y de Qwen textual y hasta 600 de DQ-Pilot antes
de reutilización. OSM y VLM se habilitan cada uno en 200 filas,
con F5.3 y el gate visual condicionados por entrada y cobertura.
Los 28,258 s medidos incluyen la mayor parte del coste supervisado
para una sola consulta. La calibración medirá el coste acumulado,
los rechazos y la equivalencia por etapa. Se mantienen las
estimaciones provisionales de **64,29 h** y **24,90 h**.

El contraste alcanzó tanto equivalencia como admisión en GB10.
Una comparación CPU se justifica si reaparecen vetos o el coste
acumulado obliga a reconsiderar la secuencia. Entonces se requerirá
un alcance propio con autorización singular que coteje la misma
consulta, galería, tolerancias, latencia de pared y memoria unificada.
La presión global se medirá en ambos dispositivos.

<a id="docs-ct2l_independent_qualification-continuidad-offline-de-qwen-dq-pilot-y-vlm"></a>

#### Continuidad offline de Qwen, DQ-Pilot y VLM

<a id="docs-ct2l_independent_qualification-cotejo-textual-por-proposiciones"></a>

##### Cotejo textual por proposiciones

El comparador experimental vincula proposiciones canónicas a
tramos literales ES/EN. Comprueba cobertura en ambos sentidos,
referentes, cantidad, relaciones, modalidad, polaridad y contexto
activo. Los literales o referentes fuera de gramática dejan el
caso sin resolver. El cotejo preserva los validadores operativos y
la política de adición durante la preparación.

En E0 identificó la accesibilidad física y sus tres argumentos
en ambos idiomas. Las tres frases restantes exceden la gramática.
En E2 vinculó cinco proposiciones de origen y destino, incluidas
la negación del tipo de cruce y la distribución de los accesos.
Resolvió ese fragmento con sus antecedentes inmediatos. El cotejo
contra el historial activo quedó sin resolver por cobertura
insuficiente. E1 y E3 también quedan fuera de la cobertura actual.
Los controles independientes ejercitan cambios de referente,
cantidad, alcance de negación, relación, omisión e introducción
de hechos, además de paráfrasis válidas y conflictos previos.
La admisión desatendida sigue abierta hasta demostrar cobertura
de la descripción completa y del contexto.
[Comparador](../../../src/tfg_phase0/dialogue_propositions.py) ·
[Casos de prueba](../../04_integracion_ia/DialogueVPR/tests/test_dialogue_propositions.py) ·
Recibo E0–E3 (evidencia local).

La futura integración pasará por la puerta común de sesiones
que comparten frontend y factorial. La prueba offline usa los
literales y propuestas nativas archivadas. Las revisiones previas
pertenecen a la custodia del estado y quedan fuera de la decisión
de este comparador. `INVALID_TEXT`, `TEXT_CONFLICT` y
`TEXT_CLARIFICATION_NEEDED` conservan la fila fallida con código
reproducible. La ventana aprobada gobierna la continuación en la
fila siguiente. El ranking parcial queda como diagnóstico y la
fila fallida conserva su condición experimental.

<a id="docs-ct2l_independent_qualification-configuración-candidata-de-dq-pilot"></a>

##### Configuración candidata de DQ-Pilot

| Ronda | Configuración cotejada | Diferencia exacta de comportamiento del prompt | Tokens actuales / candidato |
|---|---|---|---:|
| Q1 | v3 → v2 | v2 conserva el prompt base y añade una revisión explícita de cada interrogativa y aclaración frente a la descripción y a los datos ya aportados, incluso si se reformulan. Sustituye la tarea por una pregunta observable y discriminativa. v3 sustituye el sistema por la instrucción concisa y añade la descripción acumulada en el bloque de usuario. | 3.390 / 3.609 |
| Q2 | v3 → v4 | v4 conserva el formato y el bloque de usuario de v3. Añade al sistema referentes identificables desde el lugar del testigo y pide comprobar la existencia de una relación espacial o un punto de vista inciertos. | 3.124 / 3.159 |
| Q3 | v5 | v5 conserva el sistema anclado de v4. Sustituye el bloque de historial y descripción acumulada por la descripción inicial, las preguntas y aclaraciones ya hechas y cada respuesta literal, marcada cuando expresa incertidumbre. | 3.250 / 3.250 |

La propuesta fija **v2, v4 y v5** según la ronda, con el mismo
perfil secuencial y los validadores existentes. La elección se
basa en la novedad de Q1, el anclaje de Q2 y la reducción de
redundancia de Q3 observados en los recibos. Los dos montajes
aislados, FastAPI ordinario y adaptador factorial, construyeron
las tres peticiones completas idénticas entre sí y a sus
archivos admitidos. Los diffs conservan las cadenas renderizadas,
con panel, orden de fotos e identidad de modelo constantes.
La configuración se aplicó en el ensayo offline. La robustez
en consultas diferentes se medirá durante la calibración.
[Configuración candidata](../../../config/dq_prompt_configuration_candidate.json) ·
Cotejo y diffs exactos (evidencia local).

<a id="docs-ct2l_independent_qualification-vlm-independiente-y-refinamiento"></a>

##### VLM independiente y refinamiento

Se conserva el plan conjunto cotejado en ambos montajes con
Qwen3-VL-8B-Instruct original, BF16, SDPA, GB10 y entorno
independiente. El expediente H33 mantiene sus cuatro gates
`ACCEPT`, los 16 veredictos archivados y sus huellas. Se mantienen
la política visual, reserva Top-50, beta 0,1 y los fallbacks
exactos. La futura calificación real partirá de una sesión que
cierre DialogueVPR, con claims observables admitidos vinculados
al texto consolidado y vistas autorizadas con cobertura. Habrá
que sellar entrada, política y planes de ambos montajes antes de
solicitar autorización. El fallback neutro de E3 acredita su
política de neutralidad.
Evidencia VLM archivada (evidencia local).

La sensibilidad de H33 conserva las evidencias del análisis
hipotético. El margen Top-10 preservó la frontera solo bajo los
supuestos del cálculo. **27 de 49** pares adyacentes quedaron
dentro del margen estudiado. Se conservan pesos, selectores,
geometrías, fotografías, veredictos, política y reserva.
Análisis de sensibilidad (evidencia local).

<a id="docs-ct2l_independent_qualification-resultado-del-lanzamiento-trazado-en-gb10"></a>

#### Resultado del lanzamiento trazado en GB10

El 1 de diciembre de 2026 se ejecutó el único lanzamiento autorizado sobre `6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51`. El preflight vivo pasó. El worker realizó **una carga y una codificación** en **NVIDIA GB10, capacidad 12.1, FP32 y TF32 desactivado**, con Python 3.12.3 AArch64, PyTorch 2.11.0+cu130 y CUDA 13.0. El recibo registra los orígenes de Python, módulos y bibliotecas de Torch y CUDA del venv independiente. Las fases cerradas acreditan la comprobación del checkpoint original y la identidad de la matriz visual y de sus 1.671 IDs. Se reprodujeron el texto E3 y las **182 posiciones** efectivas. Hubo cero reintentos, descargas y respaldo CPU. Recibo del worker (evidencia local) · Análisis, versiones y huellas (evidencia local).

El intento conserva dos resultados. El cotejo técnico fue **`DIVERGENT`** bajo los umbrales sellados. El terminal del supervisor fue **`STOPPED_MEMORY`** y la publicación quedó inadmitida. La salida completa queda en custodia como evidencia diagnóstica. La calificación de equivalencia y la admisión operativa siguen pendientes. Terminal (evidencia local) · Recibo de fases y admisión (evidencia local).

<a id="docs-ct2l_independent_qualification-cotejo-de-cosenos-y-ranking"></a>

##### Cotejo de cosenos y ranking

| Criterio sellado | Resultado diagnóstico |
|---|---|
| 1.671 `candidate_id` | Correspondencia completa. Ningún par de cosenos con igualdad exacta FP32. |
| Error absoluto máximo y medio | **1,5731 × 10⁻⁴** y **3,0865 × 10⁻⁵**, por encima de **3 × 10⁻⁶** y **5 × 10⁻⁷**. **1.560** puntuaciones excedieron el límite por candidato. |
| Distribución del error absoluto | P25 `1,1478 × 10⁻⁵`, mediana `2,4512 × 10⁻⁵`, P75 `4,4398 × 10⁻⁵`, P90 `6,6444 × 10⁻⁵`, P95 `7,8965 × 10⁻⁵` y P99 `1,0740 × 10⁻⁴`. |
| Top-1, Top-10 y Top-50 | Top-1 y Top-10 ordenados iguales. Jaccard@10 y @50 de **1,0**. Cuatro IDs cambiaron de posición en Top-50. |
| Orden completo y desempates | **405 inversiones**, desplazamiento máximo de **5** posiciones y brecha máxima invertida de `1,3074 × 10⁻⁴`. Hubo cero grupos de empate exacto en ambas listas. |

El nuevo vector efectivo para el ranking se archivó como **768 componentes FP32**, norma L2 **1,0000000840823717** y SHA-256 sobre bytes little-endian `c245712e89772b2c035ea5da4cddc82785ddb42891e81e1c6b81c9d7b9e57f27`. El vector histórico original sigue ausente. El diagnóstico frente a su reconstrucción dio error L2 `9,6623 × 10⁻⁴` y máximo por componente `1,7180 × 10⁻⁴`. Un cotejo offline del producto con la matriz sellada reprodujo exactamente los 1.671 cosenos nuevos. La proyección de la diferencia entre el vector nuevo y el histórico estimado explica los deltas con un residual máximo de `5,49 × 10⁻⁸`. Esto dirige el diagnóstico a la representación textual antes del producto y deja abierta la causa numérica concreta. El cotejo offline usó los vectores archivados y cero inferencias. Comparación por ID (evidencia local) · Vector y ranking (evidencia local) · Cotejo offline (evidencia local).

<a id="docs-ct2l_independent_qualification-veto-de-memoria-y-liberación"></a>

##### Veto de memoria y liberación

La observación pasiva previa registró **60,025 s** con cero incremento de PSI. Durante `text_encoding`, DQ56 emitió `isolated_host_psi_stall_pending` por PSI global de **443 µs `some`** y **442 µs `full`**. La muestra en vivo tenía **95.015.841.792 bytes** disponibles, PSI y eventos locales en cero y deltas de reclaim, swap y OOM en cero. En la comprobación siguiente, unos **0,201 s** después de que saliera el worker, el cgroup ya estaba retirado. Entre ambas muestras aumentaron el reclaim directo global en **1.067 páginas** y el PSI global en **2.397 y 2.382 µs**. DQ56 mantuvo la parada por `memory_telemetry_unavailable` tras el veto `missing_live_confirmation` de la guarda histórica CT2L. La telemetría carece de evidencia para atribuir esos incrementos globales a un proceso concreto. Muestras y disparador (evidencia local) · Monitor de memoria (evidencia local).

La última fase iniciada y completada fue `worker_close`. La traza tiene **87 registros** y **8.774 bytes**. El proceso salió con código 0, sin OOM, y quedó verificada la retirada del cgroup, la liberación de StageLease y la ausencia de procesos CUDA. El máximo de `memory.peak` leído por el observador fue **1.318,77 MiB**, el RSS máximo muestreado fue **1.349,48 MiB** y la reserva CUDA máxima fue **560 MiB**, con **499,66 MiB** asignados. El swap del cgroup observado quedó a cero. La unidad de systemd quedó `active/exited`, con PID 0 y sin cgroup. 8080 respondió HTTP 200 antes y después. Traza cruda (evidencia local) · StageLease (evidencia local).

<a id="docs-ct2l_independent_qualification-latencia-real-por-fase"></a>

##### Latencia real por fase

| Fase | Tiempo |
|---|---:|
| Inicio del lanzador hasta autorización persistida, con verificación del alcance | 1,368 s |
| Ventana de preflight | 8,111 s |
| Arranque systemd a primer evento de traza | 91,670 ms |
| Verificación del entorno, incluidas sus importaciones | **6,517 s** |
| Importaciones de todas las fases / verificación del entorno descontando sus imports | **3,378 s / 3,194 s** |
| Carga y verificación de embeddings | 174,404 ms |
| Limpieza textual / tokenización completa que la incluye | 0,242 ms / 1,792 ms |
| Verificación del checkpoint y del peso CLIP | **1,205 s** |
| Inicialización CUDA | 18,337 ms |
| Carga del modelo, incluida transferencia de la torre textual | **2,209 s** |
| Codificación en el dispositivo / tramo host de codificación | 293,768 ms / 296,691 ms |
| Normalizaciones L2 / similitudes / ordenación | 0,126 ms / 0,730 ms / 0,552 ms |
| Validación de matriz en el ranking | 6,808 ms |
| Cotejo de equivalencia / persistencia / publicación atómica | 51,786 ms / 16,183 ms / 0,043 ms |
| Liberación CUDA / cierre instrumentado | 65,759 ms / 1,116 ms |
| Vida del worker / ventana de postflight | 11,302 s / 8,106 s |
| Pared total del lanzador | **30,020 s** |

Las ventanas de memoria sumaron **16,217 s**. Las fases inclusivas contienen sus subfases. Dentro del worker dominan los imports y las verificaciones, seguidos de la carga. Verificación del checkpoint y carga suman **3,414 s**, frente a **4,716 s** de la fase histórica agrupada. El núcleo de similitudes y ordenación suma **1,282 ms** y el ranking con la validación de matriz y su normalización, **8,115 ms**. El histórico mide **6,63 ms** para su tramo de ranking y **25,735 s** de pared API. La pared nueva mide el supervisor aislado. Priorizar una revisión de las lecturas repetidas de checkpoints con identidad comprobable en el punto de uso y del coste de los imports. Conservar las guardas y las ventanas de estabilidad. Informe con todos los intervalos (evidencia local).

<a id="docs-ct2l_independent_qualification-qwen3-8b-textual-preparado-offline"></a>

##### Qwen3-8B textual preparado offline

Se consolidaron los recibos CUDA E0–E3 de **Qwen3-8B textual** con el mismo venv DQ56 ya instalado. Verifican procedencia independiente, recepción, una generación por etapa y liberación. La preparación reprodujo las cuatro propuestas mediante código determinista y sus revisiones históricas, los cuatro estados y textos admitidos y las longitudes de tokenización **541, 327, 385 y 385**. Se validó el puerto ATS textual actual con esos contratos y se guardó un `runtime.json` candidato para la comparación aislada. El plan reconstruido tiene una huella distinta de los planes archivados. El siguiente paso es cotejar el puerto actual en los puntos de entrada ordinario y factorial aislados con estas referencias. Este trabajo cargó solo el tokenizer, con CUDA oculta, y tuvo cero cargas de modelo e inferencias. Recibo Qwen (evidencia local) · Runtime candidato (evidencia local) · [Comprobación reproducible](../../../scripts/prepare_qwen_text_independent.py).

<a id="docs-ct2l_independent_qualification-diagnóstico-offline-de-la-divergencia-y-continuidad-de-modelos"></a>

#### Diagnóstico offline de la divergencia y continuidad de modelos

<a id="docs-ct2l_independent_qualification-custodia-y-diferencias-en-la-torre-textual"></a>

##### Custodia y diferencias en la torre textual

El cotejo del 1 de diciembre verificó los SHA-256 del alcance consumido,
el ranking de 1.671 filas, la comparación por `candidate_id`, el vector
efectivo FP32 de 768 componentes, las trazas, los recibos de memoria, el
terminal, StageLease y postflight. La referencia de E3 mantiene
`valid_without_refinement`. La ejecución independiente conserva
`DIVERGENT` y `STOPPED_MEMORY`, con publicación inadmitida. Se conservaron
las tolerancias, incluida la exigencia de Top-50 ordenado, el máximo de
dos posiciones de desplazamiento global y la brecha máxima admisible de
`10⁻⁶` en pares invertidos. El vector textual histórico original sigue
ausente. Inventario de huellas y cotejo offline (evidencia local).

| Componente | E3 histórico | Independiente |
|---|---|---|
| PyTorch y CUDA | `2.11.0a0+eb65b36914.nv26.02`, build CUDA `13.1`, imagen CUDA `13.1.1.006`. Versión leída de `torch/version.py` del contenedor histórico detenido. | `2.11.0+cu130`, build CUDA `13.0`, paquete runtime `13.0.96`. |
| cuBLAS y matmul | Versión declarada `13.2.1.1`. El contenedor exacto heredó `TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1`. Su cabecera ATen asigna `HIGH` al estado inicial con ese valor. El worker histórico conserva esa configuración. | Paquete cuBLAS `13.1.0.3` y rutas de `libcublas` y `libcublasLt` verificadas. El worker fija `highest`, desactiva TF32 de cuDNN y exige TF32 de matmul desactivado. |
| CLIP y tokenizer | Commit `dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1`. Se cotejaron los bytes de `model.py`, `clip.py`, `simple_tokenizer.py` y el BPE del contenedor. | Los cuatro SHA-256 coinciden. El literal E3 y las 182 posiciones efectivas dentro del contexto 300 tienen las huellas selladas. |
| Checkpoint, posición y máscara | Checkpoint CT2L y peso CLIP original fijados por SHA-256. El cargador `direct_mmap_text` crea CLIP con contexto 300, asigna la tabla posicional expandida del checkpoint y repone la máscara causal triangular de CLIP fuera del `state_dict`. | Mismo checkpoint, código CVG-Text y archivo de cargador histórico con el mismo SHA-256. El worker instrumentado llama a ese cargador y lo usa con la misma transferencia de torre textual. |
| Orden y normalización | Tokenización, `encode_text` con `inference_mode`, salida a CPU, L2 y búsqueda exhaustiva FP32. La construcción del transformador y el orden de capas son los del mismo CLIP. | Misma secuencia funcional. El control archivado reprodujo exactamente los 1.671 cosenos nuevos a partir del vector efectivo y la matriz. |

CLIP pide `MultiheadAttention` con `need_weights=False` y máscara
causal aditiva. El código de alto nivel permite que PyTorch elija la
implementación de atención y sus kernels. Los recibos carecen de
identidad por kernel, de registro efectivo del backend SDPA histórico y
de huellas de activación por bloque. El contenedor histórico carecía de
`CUBLAS_WORKSPACE_CONFIG` y su lanzador carece de ajuste determinista
explícito. Se desconoce la selección efectiva por operación de cuBLAS y
atención en ambas corridas. La configuración de TF32 es el contraste
controlable mejor sustentado. La parte de la deriva que explica sigue
indeterminada junto con el efecto de los builds y kernels. El hecho de
que entradas, pesos y salidas tengan dtype FP32 admite precisiones
internas distintas. [Lanzador histórico](../../../backend/atlas_api/dialogue_expansion_native.py) · [Worker instrumentado](../../../scripts/ct2l_phase_trace/worker.py) · Recibo del cotejo (evidencia local).

<a id="docs-ct2l_independent_qualification-efecto-sobre-dialoguevpr-osm-vlm-y-ranking"></a>

##### Efecto sobre DialogueVPR, OSM, VLM y ranking

Se mantuvo fijo el cierre E3 autorizado y se sustituyeron solo en
memoria los cosenos de la copia de diagnóstico. Las funciones de
puntuación y composición reprodujeron exactamente la referencia
histórica antes de recibir la copia divergente. Se aplicaron los
pesos archivados y los casos neutros ya admitidos, con cero nuevas
consultas visuales o inferencias. Cotejo por etapas (evidencia local) · [Código de puntuación del puente](../../../backend/atlas_api/dialogue_refinement.py).

| Efecto probado en E3 | Resultado |
|---|---|
| Entrada de candidatos a DialogueVPR | El Top-10 conserva exactamente miembros y orden para ese ranking. La última ronda de E3 ya estaba cerrada. Las puntuaciones y sus huellas difieren, por lo que un panel o resultado ligado al ranking requiere su propio cotejo de identidad. |
| Reserva y umbrales de corte | Mismos 50 IDs. Se intercambian 16↔17 y 43↔44. La brecha 10/11 pasa de `6,2811 × 10⁻⁴` a `6,2484 × 10⁻⁴`. La brecha 50/51 pasa de `2,3182 × 10⁻⁴` a `1,9018 × 10⁻⁴`. |
| Desempates | Ambas listas CT2L carecen de empates exactos. El criterio CT2L por ID y el orden de entrada estable de OSM/VLM ante igualdad siguen vigentes. Las inversiones muestran sensibilidad a márgenes pequeños. |
| Normalización, OSM y VLM | Min-Max de la reserva cambia 48 de 50 puntuaciones. El error máximo combinado en ambos módulos es `0,0021494894` y el medio `0,0007787380`. Los ajustes geométricos y visuales se mantienen a cero. La fusión con evidencia activa podría invertir pares cercanos. E3 aporta evidencia solo del fallback neutro. |
| Ranking final | El fallback respeta en cada copia su propio orden de entrada. Persisten los dos intercambios en la reserva. El Top-10 de salida conserva orden e IDs, con puntuaciones distintas. La equivalencia de un refinamiento activo o de otra ronda sigue por acreditar. |

<a id="docs-ct2l_independent_qualification-regla-de-memoria-y-observación-pasiva"></a>

##### Regla de memoria y observación pasiva

La última muestra en vivo, en el reloj monotónico
`8425393,856739395 s`, observó el worker en codificación. DQ56 anotó
`isolated_host_psi_stall_pending` por 443/442 µs de PSI global
`some/full`. La memoria disponible era 95.015.841.792 B y el cgroup
tenía 1.147.441.152 B cargados, PSI local y `memory.events` en cero.
El muestreo global sin PID objetivo deja RSS de esa muestra sin valor
atribuible. El observador del PID midió 1.349,48 MiB de RSS máximo y
1.318,77 MiB de pico de cgroup. El worker soltó CUDA, persistió los
artefactos, terminó `worker_close` y salió con código 0 a
`8425394,697081 s`. La sonda de cierre en `8425394,891020169 s`
encontró cgroup retirado, GPU sin procesos compute, 96.802.963.456 B
disponibles y 1.067 páginas nuevas de reclaim directo global escaneadas
y recuperadas, unos 4,17 MiB. Los deltas de swap y OOM quedaron a cero
y el PSI global sumó 2.397/2.382 µs más. La sonda acota el reclaim al
intervalo de 1,0343 s entre muestras, que cruza la salida del proceso.
Se desconoce el instante exacto del primer evento y su autor.

La regla `cgroup_removed` con incremento de reclaim directo global
disparó `missing_live_confirmation` en `CT2LMemoryGuard.inspect`.
El supervisor dejó `STOPPED_MEMORY` con razón
`memory_telemetry_unavailable` aproximadamente 0,201 s después de
la salida. El postflight acreditó retirada y liberación de StageLease.
El veto anterior de CT2L correspondía a PSI global repetido y
`host_psi_stall_repeated`, con evidencia y regla distintas.
[Regla y adaptación de cierre](../../../scripts/qualify_ct2l_independent.py) · Muestras y disparador (evidencia local).

Entre las 20:24:37 y las 20:25:37 CET se tomaron 31 muestras pasivas.
Hubo 89,88–90,04 GiB de memoria disponible, alrededor de 81,73 GiB
de caché de archivos y 11,44 MiB de swap libre de 16 GiB. PSI
acumuló 0/1 µs `some/full`, con cero deltas de I/O de swap, reclaim
directo, `allocstall` y OOM. Las 31 lecturas detectaron cero procesos
CUDA compute y ningún propietario de StageLease. Ollama registró
cero modelos residentes al inicio y al final y systemd de usuario
carecía de unidades `atlas-*` en ejecución al cierre. El inventario
gráfico del host mostraba Xorg y GNOME. NVML informa memoria de GPU
`N/A` en esta unidad. Los resultados acreditan la ventana muestreada y
son compatibles con liberación de los workers. Una caché de archivos
global grande, swap ya ocupada y asignaciones ATS fuera del contador
PyTorch requieren interpretar cada métrica en su ámbito. Las sondas
carecen de trazado por proceso del reclaim global previo. El traslado de
un modelo a CPU conserva demanda sobre la memoria física unificada.
Muestras pasivas (evidencia local).

<a id="docs-ct2l_independent_qualification-qwen-textual-y-siguientes-puertos"></a>

##### Qwen textual y siguientes puertos

El arranque FastAPI ordinario aislado y el montaje FastAPI del
ejecutor factorial seleccionaron el mismo contrato ATS Qwen3-8B,
checkpoint original, BF16/SDPA y GB10 previsto. El factorial declara
ahora `qwen_text_runtime` con ruta y SHA-256, lo vincula a la identidad
del expediente y el puerto verifica la huella al leer el manifiesto.
Un control con otra huella se rechazó antes de crear el plan. El
intérprete DQ56, PyTorch 2.11 y Transformers 5.9 se respaldan con los
orígenes CUDA archivados, incluida la ausencia de bibliotecas de
`vllm-docker` en el worker. Se bloquearon arranque del worker, preflight
y conexiones de red en el cotejo. El ejecutor montó el adaptador
factorial real y detuvo el recorrido en la frontera de campaña.

En cada montaje se reconstruyeron cuatro contratos de entrada
idénticos al archivo y se revalidaron los cuatro terminales CUDA con
el supervisor actual. Se reprodujeron los textos y estados admitidos y
se vincularon las 541, 327, 385 y 385 posiciones de la prueba de
tokenización anterior. El plan cambió por las huellas de dos módulos
ATS y, para E0–E2, por rutas de archivos del árbol nativo. Se conserva
el alcance histórico de la ejecución efectiva y el carácter offline
del plan actual.

| Etapa | Admisión textual verificada |
|---|---|
| E0 | `uncertainty_marker_mismatch` exige revisión. El recibo humano confirma que «se puede acceder» y «Access is possible» expresan accesibilidad física. |
| E1 | Admisión automática por la política general y aplicación idéntica al estado archivado. |
| E2 | La puerta interpreta una forma de corrección. La revisión archivada acredita una negación nueva sobre la geometría del cruce y aprueba añadirla. |
| E3 | Admisión automática. El literal inglés conserva la falta de confirmación de árboles y de su tipo. |

E0 y E2 solo se aplicaron en el cotejo usando sus revisiones
autorizadas, después de comprobar el bloqueo en ausencia de esos
recibos. La robustez ante entradas nuevas y el cierre desatendido de
casos en revisión quedan pendientes. Repetir las cuatro inferencias
aportaría poca evidencia a ese bloqueo de admisión. Pasaron 62 pruebas
de adaptador factorial, bloques textuales, entorno CT2L y cierre
DQ56, incluidas 11 de cierre con el árbol nativo disponible.
Recibo de ambos montajes (evidencia local) · [Puerto ordinario](../../../backend/atlas_api/dialogue_native.py) · [Configuración factorial](../../../scripts/run_factorial_runtime.py).

DQ-Pilot secuencial ya tiene para Q1–Q3 recibos del intérprete
independiente vinculados por SHA-256 al plan, rutas de dependencias en
DQ56, una generación por caso y terminales admitidos con postflight.
Sigue el cotejo de sus montajes actuales y la robustez de DialogueVPR.
Para VLM conjunto, el plan H33 admitido carece de vínculo al entorno
independiente, por lo que acredita la ejecución conjunta histórica y
deja abierta la identidad del puerto independiente. La rama selectora
F5.3 sigue pendiente de calificación general. Su rama determinista
condicionada v2 conserva el cierre E3. Inventario de recibos DQ y VLM (evidencia local).

<a id="docs-ct2l_independent_qualification-coste-de-campaña-y-alternativas-de-dispositivo"></a>

##### Coste de campaña y alternativas de dispositivo

La primera opción sigue siendo GPU secuencial con StageLease para
modelos calificados y CPU para la rama determinista F5.3. La
distribución mixta se decidirá si falla la estabilidad bajo ese
esquema, priorizando el ahorro acumulado `N × (pared CPU − pared GPU)`
por entradas equivalentes y admitidas. La comparación debe registrar
pico de cgroup, RSS/PSS, asignaciones CUDA y presión global con los
mismos límites, junto con la equivalencia del contrato y de la salida.
Cero comparaciones CPU nuevas. [Protocolo de frecuencia y reutilización](../PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

| Componente | Medida de referencia utilizable y límites | Oportunidades en 400 filas |
|---|---|---|
| Qwen3-8B textual | GPU ATS, paredes E0–E3 de 55,097/51,453/48,947/39,969 s y generación acumulada de 40,198 s. Pico de asignación PyTorch 142,25 MiB, con 15,26 GiB de pesos ATS mapeados registrados aparte. CPU ordinario BF16. Falta un par CPU/GPU comparable y robustez de admisión. | 400 E0 y hasta 600 actualizaciones, frente a 50 E0 y hasta 150 actualizaciones ideales. Con los cuatro tiempos de desarrollo, 13,92/2,71 h de pared del componente como sensibilidad. |
| DQ-Pilot | GPU BF16/SDPA secuencial, 94,025/52,151/55,543 s API y 82,240 s de generación. Asignación y reserva CUDA máximas de generación de 776,49 y 1.064 MiB en los tres casos. CPU ordinario de referencia, con par equivalente pendiente. | 200 trayectorias frente a 50 ideales, 11,21/2,80 h con tres preguntas y el perfil medido. |
| Qwen3-VL-8B | H33, 100,500 s de worker GPU y 115,783 s de etapa, cuatro vistas y 16 veredictos. El máximo muestreado de `memory.current` fue 2,11 GiB, con eventos del cgroup a cero. CPU ordinario de una vista, con alcance distinto. Falta medición emparejada de memoria, estabilidad y salida en el puerto independiente. | Hasta 200 oportunidades visuales con presupuesto y cobertura por calibrar. A 100,500 s por worker serían 5,58 h si todas materializaran el mismo trabajo. La reutilización depende de las entradas y evidencia efectivas. |
| Selector F5.3 | CPU determinista E3, 9,83 ms de extracción y admisión común. En un control emparejado de generación distinta del selector condicionado, 204,015 s CPU y 25,080 s GPU con el mismo JSON. Delta de 178,935 s de generación en ese control. Selector real, pared y pico de memoria representativos pendientes. | Hasta 200 entradas, 100 ideales. La rama GPU solo cuenta en aquellas que requieren selección, una fracción aún por medir. |
| CrossText2Loc | GPU histórica admitida, 25,735–35,059 s API. GPU independiente diagnóstica, 30,020 s, 560 MiB de reserva CUDA y veto al cierre. CPU queda como alternativa si resulta estable y equivalente con una penalización asumible. Falta un par admitido y autorizado. | 400 iniciales y hasta 600 actualizaciones, frente a 50 y hasta 150 ideales. La pared histórica aporta 9,20/1,81 h en la misma sensibilidad. |

Los subtotales son sensibilidades por componente con tres rondas
completas y las latencias observadas. Se conservan las estimaciones
oficiales de **64,29 h sin reutilización** y **24,90 h con reutilización
ideal** hasta medir operaciones representativas admitidas. Las
inferencias diagnósticas rechazadas se excluyen del recálculo.
[Paredes de operaciones y configuración](../Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-latencias-observadas-y-disponibilidad-de-perfiles).

Un itinerario CPU BF16 anterior registró 193,603 s de generación
acumulada para Qwen textual y 1.458,631 s para DQ-Pilot, con RSS
observado de unos 15 GiB en Qwen y 17,40–17,44 GiB en DQ-Pilot.
Ese itinerario empleó otros paneles, entradas, rondas asistidas y
longitudes. Sustenta priorizar el cotejo GPU de ambos componentes
mientras se busca un ahorro emparejado. Para VLM, el volumen y el
presupuesto de vistas justifican completar el cotejo del worker
conjunto antes de decidir dispositivo. [Referencia CPU archivada](../DialogueVPR/README.md#hist-dq-e3-functional-closure) · Mediciones H33 (evidencia local).

Dentro de CT2L, las guardas ya explican 16,217 s de la pared. Imports
totales 3,378 s, verificación del entorno sin sus imports 3,194 s,
checkpoint y CLIP 1,205 s y materialización/transferencia 2,209 s son
los principales tramos del worker. CUDA inicia en 18,337 ms, codifica
en 293,768 ms, compara en 51,786 ms, persiste en 16,183 ms, publica
atómicamente en 0,043 ms y libera CUDA en 65,759 ms. Las subfases
inclusivas se solapan con estos conceptos. Antes de optimizar, medir
lecturas repetidas e imports entre supervisor y worker. Cualquier
reutilización de verificación exige fijar identidad y revalidar
contra sustitución en el punto de uso. La galería FP32 y el ranking
exhaustivo de 1.671 celdas se conservan. Tiempos de la traza (evidencia local).

<a id="docs-ct2l_independent_qualification-siguiente-autorización-de-diagnóstico-ct2l"></a>

##### Siguiente autorización de diagnóstico CT2L

La propuesta de un único lanzamiento aislado tiene SHA-256
`c9405b46e910d7cb33eee449aef64cc3773c2cd9fc2e85221e1570d2be515d6f`.
Reutiliza el venv independiente y los activos sellados de E3, y
varía el permiso TF32 de cuBLAS con cuDNN fijo. Compara los scores
históricos y el vector y scores independientes con TF32 desactivado.
El recibo deberá registrar configuración efectiva, bibliotecas y
backend de atención observables. Se mantienen una carga y una
codificación, 240 s, 24 GiB de cgroup, cero swap local, cero
reintentos, DQ56, MemoryGuard, StageLease y postflight. La propuesta
es un documento preparatorio. El lanzamiento requerirá otro SHA-256
que ligue el worker parametrizado y el alcance ejecutable, revisión
offline de ese paquete y autorización expresa de ese único intento.
Si el contraste coincide dentro de tolerancias todavía será necesaria
la admisión operativa. Si difiere se podrá diseñar un contraste por
build o backend manteniendo los mismos activos. La evaluación CPU
conserva autorización propia. Propuesta sellada (evidencia local).

<a id="docs-ct2l_independent_qualification-alcance-ejecutable-tf32-y-continuidad-offline-de-dq56"></a>

#### Alcance ejecutable TF32 y continuidad offline de DQ56

<a id="docs-ct2l_independent_qualification-comparación-tf32-sellada"></a>

##### Comparación TF32 sellada

El alcance ejecutable tiene SHA-256
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.
La preparación comprobó las huellas del expediente anterior y sus
resultados `DIVERGENT` y `STOPPED_MEMORY`. El sucesor tiene otra
identidad y otro directorio. La prueba de arranque sin autorización
se detuvo antes de crear estado de ejecución o consumir un permiso.
La autorización registrada en el expediente cubre la preparación
offline. Alcance ejecutable (evidencia local) · [Lanzador](../../../scripts/ct2l_phase_trace/tf32.py).

| Configuración comprobada | TF32 desactivado archivado | TF32 permitido sellado |
|---|---|---|
| Permiso de matmul PyTorch | `highest`, `allow_tf32=False` | `high`, `allow_tf32=True` |
| Entorno del proceso | `TORCH_ALLOW_TF32_CUBLAS_OVERRIDE` ausente y `NVIDIA_TF32_OVERRIDE=0` | Ambas variables ausentes de forma explícita desde systemd |
| cuDNN, dtype y ejecución | TF32 de cuDNN desactivado, tensores FP32, GB10 | Los mismos valores, comprobados por el worker |

En Python 3.12.3, PyTorch 2.11.0+cu130 y build CUDA 13.0, las
cuatro sondas con CUDA oculta reprodujeron los getters previstos.
`TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1` arrancó PyTorch en `high`
con permiso. La llamada explícita a `highest` cambió ambos getters
en ese build. `NVIDIA_TF32_OVERRIDE=0` dejó el getter en
`high/True` cuando se fijó `high`. Por ello el getter de PyTorch
por sí solo carece de información sobre un veto a nivel de NVIDIA.
El proceso sucesor elimina ambos overrides y comprueba su ausencia,
la configuración leída y cuDNN antes de cargar el modelo. El recibo
podrá acreditar el permiso. Las sondas offline y ese permiso carecen
de evidencia sobre el kernel efectivamente despachado por operación.
Sondas de precedencia y argumentos de lanzamiento (evidencia local).

El worker se deriva del código histórico sellado con un cambio
localizado de precisión y telemetría y una ruta de arranque propia.
Conserva el código científico, checkpoint, CLIP y BPE, 182 posiciones
efectivas en 300, posición expandida y máscara causal, FP32,
normalización, galería de 1.671 candidatos, cosenos, orden y
desempate. La comparación de los argumentos de systemd confirma
las mismas guardas y límites. DQ56 conserva preflight vivo,
StageLease, las dos guardas de memoria, postflight, trazas,
240 s de watchdog, 24 GiB de cgroup, cero swap local, una carga,
una codificación, cero reintentos, descargas y respaldo CPU.
La custodia conserva el reclaim previo de 1.067 páginas y el
intervalo que cruza la salida. Su origen sigue indeterminado.

El comparador posterior enlaza las tres ramas por ID e informa
los errores máximo y medio, el orden completo, inversiones,
Top-1/10/50 y desempates. Mantiene `3 × 10⁻⁶` y `5 × 10⁻⁷`
como límites máximo y medio y conserva los restantes criterios
sellados. La comparación contra TF32 desactivado usa el vector
efectivo archivado de esa corrida. El vector histórico original
sigue ausente. El control de 1.671 filas verificó la identidad
de un resultado simulado y conservó su veto operativo. La única
codificación real requiere autorización expresa sobre el SHA-256
del alcance. Control del comparador (evidencia local).

<a id="docs-ct2l_independent_qualification-admisión-desatendida-de-qwen-textual"></a>

##### Admisión desatendida de Qwen textual

Se reprodujeron las decisiones de los cuatro contratos archivados.
En E0, `possible` en la traducción de «se puede acceder» activó
el marcador inglés de incertidumbre. En ese fragmento, ambos
literales expresan accesibilidad física por pasos entre edificios.
La revisión archivada confirma un cambio legítimo de redacción y
el falso positivo del detector de modalidad. En E2, la expresión
«no forman un cruce convencional de cuatro calles, sino…» activó
el patrón de corrección. La proposición introduce la negación de
una geometría y contrapone otra descripción. La revisión archivada
confirmó la adición de un hecho nuevo, sin sustitución de una
unidad previa. La salida mantiene las calles como sujeto y deja
el posesivo del acceso con la ambigüedad del original. E3 conserva
en inglés la imposibilidad de confirmar la existencia o el tipo
de árboles. Las traducciones concretas de E0 y E2 carecen de error
acreditado, pérdida de información, cambio de polaridad, modalidad
epistémica o referente en los tramos que dispararon la revisión.
Estos hallazgos son acotados a las propuestas revisadas.
Recibo y marcadores por etapa (evidencia local).

Ocho controles sintéticos comprobaron la sensibilidad del
componente léxico general. Detectó pérdida de incertidumbre,
supresión de negación, corrección explícita y referente indefinido.
También devolvió admisión léxica ante una negación trasladada
de árboles a bancos, un puente convertido en jardín y la omisión
del número de árboles. El control acota la capacidad del componente
léxico. La admisión automática futura requiere evidencia adicional.

Se propone un validador compartido que vincule cláusulas y tramos
de origen y salida, modalidad física o epistémica, polaridad
por proposición, participantes, cuantificadores y referencias
a unidades activas. La admisión exigiría cobertura de todos
los hechos materiales y equivalencia de alcance. Casos con
correferencia abierta, contradicción o corrección ambigua deben
conservar su veto hasta disponer de una resolución comprobable.
Habría que calificar construcciones positivas y controles de
pérdida, negación y referente en ambos idiomas, con un conjunto
independiente de E0–E3. Las revisiones humanas históricas sirven
como anotaciones de auditoría. El frontal y el factorial seguirían
invocando la misma política. Esta propuesta conserva la política
actual durante la preparación.

El adaptador existente traduce `INVALID_TEXT`, `TEXT_CONFLICT` y
`TEXT_CLARIFICATION_NEEDED` a una fila fallida con código
reproducible. El ejecutor escribe un terminal y sigue con la
siguiente fila cuando la ventana lo permite. Se comprobó el
adaptador con estados simulados y se revisó esa rama del
ejecutor. Un checkpoint parcial queda como diagnóstico. Para
la campaña queda por acreditar que el recibo de admisión con
causa y las huellas de entrada y propuesta viajen con el fallo
materializado. La política experimental de gestión de fallos
conserva su alcance. [Puerta textual](../../../backend/atlas_api/dialogue_native.py) · [Terminal factorial](../../../backend/atlas_api/factorial_adapter.py).

<a id="docs-ct2l_independent_qualification-dq-pilot-y-qwen3-vl-8b-en-montajes-aislados"></a>

##### DQ-Pilot y Qwen3-VL-8B en montajes aislados

El factorial fija ahora los manifiestos de Qwen, DQ-Pilot y VLM
por ruta y SHA-256. El montaje ordinario verifica esas huellas
cuando se configuran. Los montajes FastAPI aislados usaron
la ruta independiente, con red y lanzamientos de modelo fuera
del ensayo. El cotejo DQ-Pilot reconstruyó las tres peticiones
y procesó solo el preprocesador local de las fotografías
autorizadas. Verificó checkpoint original, backend secuencial
GB10 BF16/SDPA, paneles de 10/9/9 fotos por orden y huella,
respuestas literales y su vínculo a la consulta Qwen y al
terminal CT2L. Los validadores actuales aceptaron los terminales
de preguntas históricas vinculados a sus contratos y recibos
de liberación. Cotejo de montajes (evidencia local).

| Pregunta | Prompt ordinario y factorial aislado | Prompt archivado | Tokens actuales / archivados |
|---|---|---|---:|
| Q1 | Observador físico v3 | v2, reproducido con su versión explícita | 3.390 / 3.609 |
| Q2 | Observador físico v3 | v4, reproducido con su versión explícita | 3.124 / 3.159 |
| Q3 | Historial compacto v5 | v5, petición idéntica | 3.250 / 3.250 |

El cotejo de Q1 y Q2 acredita el montaje y la reproducción de sus
prompts archivados. La robustez general y la equivalencia de
salidas para v3 siguen abiertas. En VLM se construyeron y
verificaron los dos planes con Qwen3-VL-8B-Instruct original,
BF16/SDPA, intérprete DQ56 independiente, worker conjunto,
cuatro vistas, gate conservador y las fotos y contratos de H33.
El validador actual recibió cuatro gates `ACCEPT` y validó los
16 veredictos archivados. Se conservan reserva 50, beta 0,1,
ajuste cero cuando falta cobertura y fallback exacto. H33
acredita los resultados históricos del worker conjunto en un
recorrido sin DialogueVPR. La calificación real independiente
posterior a DialogueVPR exige un caso con claims visuales
admisibles y autorización propia. El fallback neutro de E3
queda como evidencia de su política de neutralidad.

<a id="docs-ct2l_independent_qualification-sensibilidad-activa-y-planificación"></a>

##### Sensibilidad activa y planificación

H33 aporta tres ajustes positivos OSM y cuatro visuales. Se
midieron los márgenes de sus puntuaciones archivadas con
reserva, geometrías, fotos, veredictos y pesos fijos. Si en
H33 se impusiera hipotéticamente un error bruto por candidato
de hasta la magnitud observada en E3, `0,0001573116`, la cota
Min-Max por candidato sería `0,00430094`. Se obtiene de
`2δ / (rango − 2δ)`, con el rango bruto de la reserva H33.
Dos candidatos podrían acercarse hasta `0,00860188`. En ambos
módulos la brecha 10/11 observada es `0,03460457`, mayor que
la cota, y 27 de 49 pares adyacentes quedan dentro de ella.
La cota permite sensibilidad dentro de la reserva y preserva
la frontera Top-10 bajo esos supuestos. La magnitud de E3 se
usa como escenario hipotético, y esta prueba deja abiertas
las consecuencias de cambios de adquisición, selección o
evidencia y la equivalencia del refinamiento activo.
Sensibilidad H33 (evidencia local).

Se conserva el replay neutro E3 y su cierre funcional,
F5.3 condicionado v2 y el selector GB10 pendiente de
calificación. La GPU secuencial es primera opción. Una
comparación CPU separada de CT2L requerirá otro alcance
autorizado y cotejo de latencia de pared, memoria unificada,
estabilidad y equivalencia. La selección de dispositivos se
basará en los ahorros acumulados en operaciones admitidas.
Siguen vigentes 64,29 h sin reutilización, 24,90 h con
reutilización ideal, H38–H61 sellado y B-11 científico
abierto. Pasaron 47 pruebas de adaptador, texto y cierre DQ56.
La preparación completa utilizó cero inferencias y descargas.

<a id="docs-ct2l_independent_qualification-alcance-sucesor-con-trazas-por-fase"></a>

#### Alcance sucesor con trazas por fase

El SHA-256 **`6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51`** identifica un único lanzamiento futuro. La preparación verificó todos los archivos del alcance anterior, el terminal `STOPPED_MEMORY`, la autorización consumida, el postflight, StageLease y el informe histórico de E3. El sucesor reutiliza el entorno instalado y conserva, por igualdad de sus campos sellados, el dispositivo, la configuración, las guardas y las tolerancias anteriores. Pasaron la verificación del nuevo SHA-256 y el rechazo de la orden de lanzamiento sin autorización. Alcance sucesor (evidencia local) · Autorización de preparación (evidencia local).

<a id="docs-ct2l_independent_qualification-diagnóstico-offline-de-la-detención-anterior"></a>

##### Diagnóstico offline de la detención anterior

El replay de **12 muestras** con el `MemoryGuard` DQ56 original reprodujo todos sus veredictos y motivos. El primer pulso dio `isolated_host_psi_stall_pending`. El segundo activó `host_psi_stall_repeated` **1,031776 s** después. En ambas muestras `some` y `full` se solapan y se toma el máximo, **1.036 y 4 µs**. El promedio global `avg10` registrado fue 0,00 en ambas. La memoria disponible pasó de **96.474.198.016** a **95.657.504.768 bytes** y la memoria del cgroup de **813.199.360** a **977.973.248 bytes**. Los deltas de PSI local, reclaim directo, paginación swap, OOM y eventos `high`, `max` y `oom_kill` quedaron a cero. La guarda histórica adicional de CT2L registró cero disparadores. Replay de MemoryGuard con la evidencia anterior (evidencia local).

La última fase acreditada entonces fue **arranque y armado del worker DQ56**. La sonda global se ejecutaba sin un PID objetivo para RSS. Sus campos `process_rss_bytes=0` y `target_alive=false` carecen de atribución al worker. La medida válida de memoria del proceso aislado es el pico de su cgroup, **940,42 MiB**. Las muestras CUDA en vivo filtraban procesos del propio cgroup y acreditan ausencia de procesos CUDA ajenos detectados. El estado CUDA interno del worker y el origen de los pulsos quedan indeterminados. El postflight sí acredita `SIGTERM`, PID 0, cgroup retirado, GPU sin procesos y StageLease libre.

<a id="docs-ct2l_independent_qualification-instrumentación-y-comprobaciones"></a>

##### Instrumentación y comprobaciones

El nuevo worker escribe un diario JSONL acotado y de solo anexado en `dq56-control/phase-trace.jsonl`. Una cabecera vincula el SHA-256 del alcance, la operación y el PID. Cada evento lleva secuencia y `CLOCK_MONOTONIC`, el mismo reloj de MemoryGuard. Una llamada `os.write` por evento evita esperar a un búfer de Python. El cierre normal sincroniza el archivo una vez. Las pruebas con señales comprueban supervivencia ante la terminación del proceso. Un último registro cortado deja un prefijo verificable para diagnóstico. [Diario y lector](../../../scripts/ct2l_phase_trace/journal.py).

| Tramo | Fases observables |
|---|---|
| Arranque | Entrada del worker, imports identificados por módulo, verificación del entorno, referencia y carga de embeddings. |
| Preparación | Limpieza textual original dentro de CLIP, tokenización y verificación del checkpoint original. |
| GB10 | Inicialización CUDA, identificación del dispositivo, mapeo del checkpoint, asignación de pesos, transferencia de la torre textual, transferencia de tokens y salida, y envío de la codificación. El recibo completo añade tiempo CUDA de la codificación, medido con eventos en el mismo stream tras la copia existente a CPU. |
| Recuperación | Normalizaciones L2, cosenos FP32 exhaustivos, ordenación determinista y comparación por `candidate_id`. |
| Cierre | Liberación CUDA, persistencia, publicación atómica del directorio de resultados y cierre del worker. El supervisor vincula la huella de la traza a su terminal y a la correlación temporal con MemoryGuard. |

Los intervalos de fase son inclusivos y pueden contener subfases. El final de la marca monotónica del `forward` acredita el retorno de la llamada del host. La medida CUDA y la transferencia de salida permiten distinguir la ejecución efectiva del dispositivo si el worker las alcanza. El diario conserva la última fase iniciada y completada incluso si falta el recibo final. Cuando una muestra de MemoryGuard cae después de la última marca, la correlación indica esa incertidumbre. Solo el terminal de éxito con postflight conforme, huellas de salida y traza completa admite resultados. [Worker trazado](../../../scripts/ct2l_phase_trace/worker.py) · [Supervisor y recuperación](../../../scripts/ct2l_phase_trace/supervise.py).

Pasaron el cierre normal simulado y ocho interrupciones de procesos de prueba, durante importación, inicialización, carga, codificación y persistencia previa a publicar, además de cancelación, timeout y `STOPPED_MEMORY` simulados. Pasaron la recuperación de una cola parcial, el rechazo de una traza corrupta o de otra operación y tres controles del terminal real con salidas sintéticas, incluida la detección de una salida alterada. El ranking instrumentado reprodujo exactamente los scores, el orden, la normalización y el desempate de la ruta anterior en una matriz sintética FP32 de **1.671 × 768**. Estas pruebas usaron cero cargas de modelo, inferencias y descargas. Recibo offline sellado (evidencia local).

<a id="docs-ct2l_independent_qualification-ventana-de-memoria-y-siguientes-prioridades"></a>

##### Ventana de memoria y siguientes prioridades

Una observación pasiva entre las **19:54:14 y 19:55:14 CET** obtuvo **61 muestras en 60,034 s**. La memoria disponible mínima fue de **97.135.620.096 bytes**. PSI global `some` y `full`, reclaim directo, swap y OOM mantuvieron sus contadores. El cribado informativo usa el margen existente de 40 GiB del host más el límite de 24 GiB del cgroup y observa ausencia de incrementos en esa ventana. Sirve para elegir el momento de una operación autorizada. El preflight vivo y el control durante el worker determinan su admisión. Observación de `/proc` (evidencia local).

Las mediciones del intento interrumpido conservan **30,018 s** de pared, **16,230 s** de muestreo preflight y postflight, **10,762 s** de vida del worker y **940,42 MiB** de pico. Son medidas de un intento interrumpido. La instrumentación permitirá priorizar lecturas y validaciones duplicadas, importaciones, inicialización y persistencia cuando existan marcas internas del mismo recorrido. En esta preparación se conservaron todas las comprobaciones de integridad, el preflight, el postflight, el orden de operaciones FP32 y el watchdog de **240 s**.

CT2L mantiene la prioridad. Si se repiten vetos globales, se puede avanzar offline preparando para Qwen3-8B textual el cotejo del puerto ATS con el venv DQ56 existente y las entradas y recibos archivados. Después se pueden auditar en ese mismo entorno el contrato de encoder secuencial de DQ-Pilot y el de gate y fusión de Qwen3-VL-8B. La calificación del selector F5.3 conserva su turno. Cada inferencia requiere su propia autorización. B-11 científico sigue abierto y se mantienen **64,29 h** sin reutilización y **24,90 h** con reutilización ideal. [ROADMAP](../../../docs/TFG_COMPLETION_ROADMAP.md).

<a id="docs-ct2l_independent_qualification-resultado-del-lanzamiento-autorizado"></a>

#### Resultado del lanzamiento autorizado

El 1 de diciembre de 2026 a las 19:45 CET se consumió la autorización del alcance `bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0`. El preflight vivo pasó y DQ56 armó un único worker. El terminal fue **`STOPPED_MEMORY`** por `host_resource_guard`. CrossText2Loc conserva la verificación offline del entorno. La calificación efectiva en GB10 sigue pendiente. Terminal (evidencia local) · Diagnóstico reproducible a partir de los recibos (evidencia local).

MemoryGuard DQ56 avisó al detectar un incremento de **1.036 µs** en PSI global de memoria y detuvo el worker al observar **4 µs** adicionales en la muestra siguiente, **1,032 s** después. Los contadores `some` y `full` registraron el mismo incremento y representan tiempos solapados. La regla aplicada fue `host_psi_stall_repeated`. El PSI local, los eventos de memoria del cgroup y los deltas de swap, OOM y reclamación directa quedaron a cero. La guarda histórica adicional de CT2L registró cero disparadores. Los recibos determinan qué regla detuvo el intento. El origen de los pulsos globales y la última instrucción ejecutada dentro del worker quedaron sin instrumentar. Telemetría (evidencia local).

El supervisor envió `SIGTERM`. El pico del cgroup registrado por systemd fue **986.099.712 bytes (940,42 MiB)**. El postflight acreditó PID 0, cgroup retirado, cero procesos CUDA restantes y StageLease liberado. La unidad de systemd conserva su estado `active/exited` con `MainPID=0` y sin cgroup. El servicio ordinario de 8080 respondió HTTP 200 antes y después. Se registraron cero reintentos, descargas y respaldo CPU. Postflight (evidencia local) · Liberación de StageLease (evidencia local) · Observación de 8080 (evidencia local).

El worker salió sin publicar recibo de runtime, tensor textual ni las puntuaciones. Quedaron sin acreditar la fase CUDA alcanzada, la carga, la codificación y el pico del asignador CUDA. Por la misma razón, quedaron pendientes las métricas de los 1.671 cosenos, su distribución de errores, el cotejo de orden y Jaccard, y la dimensión, norma, dtype y SHA-256 del vector de la nueva ejecución. El alcance y sus tolerancias conservan el SHA-256 autorizado. Los orígenes, versiones, ABI, bibliotecas y manifiestos de la preparación offline siguen respaldados por su recibo. Recibo offline (evidencia local).

<a id="docs-ct2l_independent_qualification-latencia-observada-en-el-intento"></a>

##### Latencia observada en el intento

| Tramo | Tiempo observado | Medición |
|---|---:|---|
| Inicio del lanzador hasta publicación de la autorización | 1,345 s | Incluye el arranque del supervisor y el cotejo íntegro del alcance. El recibo solo separa el tramo conjunto. |
| Bloqueo del supervisor hasta publicación del preflight y del intento | 8,314 s | Incluye cinco muestras en una ventana de 8,107 s. |
| Publicación del intento hasta apertura del log del worker | 0,142 s | Comprobación previa al arranque y despacho de systemd. |
| Arranque del worker hasta primera muestra de memoria | 0,049 s | Marcas monotónicas de systemd y del monitor. |
| Primera muestra del worker hasta veto | 10,405 s | Tiempo supervisado antes de la interrupción. |
| Veto hasta salida del proceso | 0,308 s | La unidad recibió `SIGTERM`. |
| Salida del worker hasta primera muestra de postflight | 0,766 s | Inicio de la comprobación de liberación. |
| Muestreo de postflight | 8,123 s | Cinco muestras de estabilidad. |
| Pared total del lanzador | **30,018 s** | Arranque, preflight, ejecución interrumpida, postflight, publicación terminal y salida. |

El preflight y el postflight dedicaron **16,230 s** al muestreo de estabilidad previsto por las guardas. La pared del worker fue **10,762 s**. La instrumentación sellada agrupaba las importaciones y la carga de galería, la codificación y las transferencias, y la normalización y el ranking. Las marcas internas se publicaban al final y este intento terminó antes de esa publicación. La carga, los cosenos y la pared API históricos siguen cifrados en **4,716 s**, **6,63 ms** y **25,735 s**. La pared actual incluye una interrupción deliberada y mide el lanzador aislado. Marcas y huellas del intento (evidencia local) · [Tiempos históricos](../Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-tiempos-y-ranking-ct2l).

<a id="docs-ct2l_independent_qualification-optimizaciones-identificadas-y-siguiente-paso"></a>

##### Optimizaciones identificadas y siguiente paso

- **Integridad y lecturas.** El supervisor valida por completo los 1.074 archivos del alcance antes de consumir la autorización. Después valida dos veces sus archivos pequeños y el worker vuelve a comprobar el contenido de los paquetes y los originales. Un alcance sucesor puede evaluar si ambas comprobaciones del supervisor pueden compartir una identidad verificable durante la misma operación. Debe conservar la comprobación en el punto de uso y el veto ante cambios de contenido. El intento actual carece de marcas que atribuyan los pulsos PSI a esas lecturas.
- **Inicialización y publicación.** Registrar marcas durables de entrada y salida de cada fase, también en caso de parada. Conviene distinguir las importaciones de la carga de galería, el preprocesamiento de la tokenización, las transferencias del `forward` y la normalización del producto y la ordenación. El resultado actual previsto duplica puntuaciones entre los JSON de ranking y comparación. Una proyección que derive la comparación del ranking sellado puede reducir escrituras si conserva ambos contratos y sus huellas. Registrar el pico CUDA y el SHA-256 de los bytes FP32 little-endian del vector que entra al ranking como parte de su futuro recibo.
- **Cómputo y transferencias.** El histórico sitúa la carga por delante del ranking. `direct_mmap_text` ya conserva la torre visual en CPU. Priorizar el arranque y la verificación antes de cambiar transferencias o aritmética. Mantener el orden de normalización y cálculo FP32 hasta acreditar cualquier alternativa. Mantener las ventanas de memoria, StageLease y DQ56.
- **Secuencia.** CT2L sigue primero. Un alcance sucesor requiere autorización propia y una ventana que pase las mismas guardas. Entre los modelos restantes, priorizar el puerto ATS de **Qwen3-8B textual** con el venv DQ56 ya instalado y las referencias archivadas, seguido de **DQ-Pilot** y **Qwen3-VL-8B**. La comprobación previa del venv compartido y el control CUDA independiente de F5.3 son reutilizables dentro de sus alcances acreditados. [Auditoría del venv compartido](../../../docs/TFG_TRABAJO_INDEPENDIENTE.md#entorno-independiente) · [Puerto textual ATS](../../../scripts/qwen_gb10_supervised_text.py) · [ROADMAP](../../../docs/TFG_COMPLETION_ROADMAP.md).

<a id="docs-ct2l_independent_qualification-estado-al-1-de-diciembre-de-2026"></a>

#### Estado al 1 de diciembre de 2026

El recuperador textual dispone de un entorno **CPython 3.12.3, Linux AArch64**, construido offline en un directorio propio del TFG. El cierre comprende 38 distribuciones de ejecución y pip 24.0 para instalación y comprobación. `pip check` pasó. Las importaciones Python y las bibliotecas mapeadas de Torch y CUDA proceden del nuevo entorno. Los checkpoints, el código original de CVG-Text y los embeddings se usan en sus ubicaciones existentes. Inventario, aristas de dependencias y SHA-256 (evidencia local).

| Componente | Versión o identidad efectiva |
|---|---|
| PyTorch y TorchVision | `2.11.0+cu130` y `0.26.0+cu130` |
| Build CUDA y componentes principales | CUDA `13.0`, runtime `13.0.96`, cuBLAS `13.1.0.3`, cuDNN `9.19.0.56` |
| NumPy y Pillow | `1.26.4` y `12.3.0` |
| OpenAI CLIP | `1.0`, commit `dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1` |
| Tokenizer | BPE de OpenAI CLIP, ftfy `6.3.1`, regex `2026.9.29`, wcwidth `0.9.2` |
| Originales | CVG-Text `6910d2747a94fbe985309bde60cd4732bcbbf50f`, ViT-L/14@336 y el checkpoint OSM NewYork-mixed fijado en el alcance |

Se instalaron **24 ruedas locales** comprobando el SHA-256 del archivo, incluida la rueda de CLIP ya preparada. Para otras **14 distribuciones**, faltaba el archivo `.whl` íntegro con la versión del lock. Se restauró el contenido de `.venv-cvgtext` tras cotejar su versión y sus huellas `METADATA` y `RECORD` contra la auditoría previa y comprobar tamaño y SHA-256 de cada archivo importable. Esta procedencia acredita el contenido local instalado. La huella que el lock atribuye a esas ruedas queda como identidad de referencia del archivo original. El entorno nuevo contiene copias propias de los paquetes y usa el CPython del sistema. [Lock de referencias](../../../config/ct2l-aarch64-wheel-candidate.lock.txt) · Ruedas locales verificadas (evidencia local).

El worker de calificación tiene cero dependencias de importación de `vllm-docker`. Su supervisor DQ56 usa el intérprete independiente ya preparado para F5.3. El cierre reducido de CT2L excluye `accelerate`, `transformers`, `tokenizers`, `huggingface-hub`, `hf-xet`, `safetensors`, `psutil`, `PyYAML`, `requests`, `certifi`, `charset-normalizer`, `idna` y `urllib3`. Estas exclusiones se aplican al recuperador textual calificado. El host aporta CPython, glibc, el driver NVIDIA, systemd y las guardas DQ56. La API ordinaria conserva el contenedor CT2L histórico.

<a id="docs-ct2l_independent_qualification-instalación-offline-y-verificación"></a>

#### Instalación offline y verificación

Desde la raíz del repositorio, elegir un directorio de destino nuevo bajo el área privada CT2L. El origen `.venv-cvgtext`, el almacén de ruedas DQ56 y su auditoría se abren en lectura. La instalación ejecuta `pip --no-index --no-deps --require-hashes` sobre ruedas locales y verifica todo el cierre con `pip check`. `installation.json` registra la procedencia de cada distribución y las huellas comprobadas.

```bash
umask 077
work=.runtime/mvp-general-development/ct2l-reproducible-20261130
shared=.runtime/mvp-general-development/python-dq56-f53-independiente-20261130
env -i PATH=/usr/bin:/bin CUDA_VISIBLE_DEVICES= \
  .venv-cvgtext/bin/python -B scripts/install_ct2l_offline.py \
  --source .venv-cvgtext --wheels "$shared/wheelhouse" \
  --clip-wheel "$work/clip-wheel/clip-1.0-py3-none-any.whl" \
  --prior-audit "$shared/model-dependency-audit.json" \
  --target "$work/text-runtime-reproduction"
```

<a id="docs-ct2l_independent_qualification-restauración-de-las-14-distribuciones-por-record"></a>

##### Restauración de las 14 distribuciones por `RECORD`

El instalador lee el cierre transitivo fijado y busca la rueda especificada para cada versión. Para las 14 entradas con procedencia `audited_installation_record`, compara la versión y los SHA-256 de `METADATA` y `RECORD` de `.venv-cvgtext/lib/python3.12/site-packages` con `model-dependency-audit.json`. Después verifica el tamaño y el SHA-256 de cada archivo de carga útil dentro de `site-packages` con su fila `RECORD`. Comprueba rutas contenidas, enlaces y colisiones en el destino. Los lanzadores externos del entorno de origen, los archivos de `share` y los `.pyc` sin hash quedan fuera de la restauración. El worker abre el intérprete nuevo directamente.

El instalador copia los archivos verificados al `site-packages` nuevo, marca `INSTALLER` como `ct2l-offline-restore`, genera el `RECORD` del destino y vuelve a comprobar versiones, archivos y `pip check`. Se conserva tanto la huella de origen como la del `RECORD` instalado. Las 14 distribuciones son `cuda-bindings`, `cuda-pathfinder`, `filelock`, `fsspec`, `ftfy`, `numpy`, `packaging`, `pillow`, `regex`, `torch`, `torchvision`, `tqdm`, `typing-extensions` y `wcwidth`. La reproducción de este origen requiere la instalación local auditada y su recibo. [Implementación](../../../scripts/install_ct2l_offline.py) · Inventario y huellas (evidencia local).

`verify` comprueba los archivos del alcance y reproduce su recibo offline. Un expediente sucesor tendrá su propio directorio, SHA-256 y autorización.

```bash
seal=bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0
"$shared/venv/bin/python" -IB scripts/qualify_ct2l_independent.py verify \
  --directory "$work/qualification-e3-supervised-20261201" \
  --scope-sha256 "$seal"
```

<a id="docs-ct2l_independent_qualification-catálogo-referencia-y-comprobaciones-offline"></a>

#### Catálogo, referencia y comprobaciones offline

- El catálogo lógico sellado contiene **1.120 celdas Centro y 551 Retiro** de **50 × 50 m** en EPSG:25830. Se cotejaron las representaciones PNG, los manifiestos regionales, las geometrías de mapa y catálogo, el orden por `candidate_id` y la correspondencia con los cosenos históricos. Los límites geométricos se sustentan en la auditoría previa del mismo linaje. El espacio de búsqueda tiene 1.671 candidatos únicos, sin incorporar candidatos D004. Perfil histórico (evidencia local) · Auditoría geométrica (evidencia local).
- La matriz conjunta es `1671 × 768`, `float32`, finita y con normas L2 entre `0,9999998212` y `1,0000001192`. Su SHA-256 sobre los bytes FP32 con orden canónico es `be4ae3956ebe50d297f382df92b57c35d819afdde9fd6ecec808aaa953fa8192`. El protocolo conserva similitud coseno exhaustiva, desempate por `candidate_id` ascendente, reserva 50 y `K_dialogue = K_output = 10`. Recibo offline (evidencia local).
- Se seleccionó el literal **E3 `en_cartographic`** del archivo de cierre. La entrada UTF-8 tiene SHA-256 `453fee54940e9ce40697718fb395049b57208bc804bb20f121a7e353e54c1586`. El BPE reprodujo las 182 posiciones efectivas dentro del contexto de 300 con la misma huella histórica. Los 1.671 cosenos y su orden coinciden entre el informe consolidado, el fichero de ejecución y el terminal histórico con liberación StageLease. [Cierre operativo desde checkpoints](../Extractor_Evidencias/README.md#docs-f53_e3_operational_closure) · Ranking nativo E3 (evidencia local).
- La referencia contiene las puntuaciones FP32. El vector textual histórico y su norma antes de normalizar quedaron sin registrar. Se estimó el vector normalizado por mínimos cuadrados FP64 sobre la galería original. El sistema tiene rango 768, número de condición ≈31.255, residual máximo `3,47 × 10⁻⁸` y norma estimada `0,9999998751`. El mal condicionamiento limita cualquier afirmación sobre los componentes originales. Se compararán el vector nuevo y su norma contra la estimación como diagnóstico. La igualdad exacta del vector histórico queda indeterminada. Se archivarán el vector nuevo, el efectivo tras normalización para los cosenos y la norma bruta.
- Se validaron cabeceras ELF AArch64, bibliotecas CUDA resueltas desde el entorno y compilación Blackwell `sm_120`. El driver local es `580.173.02`. DQ56 verificó su aislamiento con un bootstrap CPU del intérprete nuevo, sin contexto CUDA. Hay evidencia de GB10 del contenedor histórico y una prueba de tensores del build CUDA 13.0 compartido DQ56. La ejecución efectiva de **este** build `+cu130` con CrossText2Loc queda para el lanzamiento autorizado. Prueba de tensores compartida (evidencia local).

<a id="docs-ct2l_independent_qualification-criterios-fijados-antes-de-la-ejecución"></a>

#### Criterios fijados antes de la ejecución

| Magnitud | Aceptación y métricas |
|---|---|
| Contrato de entrada | Igualdad de literal UTF-8, tokens efectivos, contexto 300, checkpoints, configuración y manifiestos. |
| 1.671 cosenos por `candidate_id` | Mismo universo completo y valores finitos. Error absoluto máximo ≤ `3 × 10⁻⁶`, media ≤ `5 × 10⁻⁷`. Se informa igualdad exacta de bytes FP32 y error relativo máximo y medio para `abs(coseno histórico) ≥ 10⁻³`. |
| Ranking | Igualdad de Top-1, Top-10 ordenado y Top-50 ordenado. Jaccard@10 y @50 deben ser 1. Se reportan igualdad del orden completo, inversiones, promovidos y degradados. Se admite un desplazamiento máximo de dos posiciones y una brecha histórica ≤ `10⁻⁶` por par invertido. Cada ranking debe aplicar el desempate ascendente por ID. |
| Vector textual | Norma L2 del vector normalizado dentro de `10⁻⁶` de 1. Contra la estimación se fija un umbral diagnóstico de `2 × 10⁻⁵` por componente y `2 × 10⁻⁴` en L2. Un desvío fuera de esos límites impide la admisión del paquete y exige revisión. La coincidencia con la estimación sigue siendo evidencia indirecta. |

Los presupuestos son umbrales de aceptación del proyecto. FP32 tiene un redondeo unitario aproximado de `5,96 × 10⁻⁸`. El producto escalar de 768 componentes acumula redondeos y el cambio de build puede afectar también a la torre textual. El máximo absoluto controla los extremos y la media evita aceptar un desplazamiento extendido. El criterio de ranking limita cambios en posiciones y preserva las tres listas operativas. La reconstrucción parte de cosenos ya redondeados y los umbrales del vector sirven como control de consistencia. El comparador pasó un autocotejo exacto sobre los 1.671 scores y rechazó un control con una sola puntuación perturbada. El informe futuro llevará cada pareja de puntuaciones y rangos para que se pueda auditar el veredicto. [Comparador y umbrales](../../../src/tfg_phase0/ct2l_equivalence.py).

<a id="docs-ct2l_independent_qualification-latencia-medida-y-trabajo-posterior"></a>

#### Latencia medida y trabajo posterior

| Fase CT2L acreditada | E3 | Rango E0–E3 |
|---|---:|---:|
| Pared de la operación API | 25,735 s | 25,735–35,059 s |
| Verificación y carga de galería | 0,164 s | 0,162–0,218 s |
| Verificación y carga del modelo con `direct_mmap_text` | 4,716 s | 4,458–4,727 s |
| Codificación textual, incluida tokenización y transferencias | 0,291 s | 0,287–0,301 s |
| Similitud, validaciones de matriz y ordenación | 6,63 ms | 2,92–6,63 ms |

En E3 quedan aproximadamente **20,56 s** entre la pared API y la suma de las fases internas. Los recibos agrupan ahí supervisión, arranque, publicación y cierre. Falta medir su reparto. Dentro del worker domina la verificación y carga del checkpoint. `direct_mmap_text` ya evita transferir la torre visual, y el ranking consume 18,27 ms acumulados en las cuatro etapas. [Tiempos históricos](../Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-tiempos-y-ranking-ct2l) · Cotejo previo del cargador textual (evidencia local).

El lanzamiento de equivalencia registrará por separado la verificación de recursos, el inicio CUDA, el mapeo, la asignación y la transferencia de la torre textual, la tokenización, la codificación y sus transferencias, las normas y cosenos, la publicación y la liberación. El supervisor conserva la telemetría de preflight y cierre. Las primeras optimizaciones por evaluar son reutilizar las validaciones de artefactos dentro de una misma operación con identidad comprobada, reducir serializaciones duplicadas alrededor del commit y descargar trabajo de inicialización del worker. La matriz FP32 pesa unos 4,9 MiB. Una eventual lectura conjunta mediante mapeo debe conservar el orden, la validación y el producto exacto. Los cambios de residencia o de perfil requieren la calificación correspondiente y respetar StageLease. La anterior validación de transferencia textual ya evita una copia de más de 1 GiB de pesos visuales. [Cargador histórico y fases en ámbito](../../../scripts/ct2l_independent_worker.py).

<a id="docs-ct2l_independent_qualification-inventario-anterior-al-contraste-tf32"></a>

#### Inventario anterior al contraste TF32

Este corte conserva la evidencia conocida en ese momento.
[Inventario operativo vigente](../../06_analisis_documentacion/Reproducibilidad/README.md#inventario-operativo-de-los-cinco-modelos).

| Componente | Estado funcional y calificación | Entorno y dependencia residual | Perfil efectivo y latencia acreditada | Robustez e integración pendientes |
|---|---|---|---|---|
| Qwen3-8B textual | E0–E3 admitidos bajo supervisión con orígenes independientes acreditados. Propuestas, estado, entrada textual a CT2L y tokenización repasados offline. | Venv DQ56 reutilizado y configuración candidata del puerto ATS preparada. La migración ordinaria y factorial conserva su comprobación aislada. | GB10 ATS BF16/SDPA en E0–E3 y CPU BF16 en 8080. Pared API `55,097 / 51,453 / 48,947 / 39,969 s`. | Admisión bilingüe y cobertura en respuestas nuevas, cotejo del puerto actual en ambos puntos de entrada y activación ordinaria. |
| CrossText2Loc | Recuperación exhaustiva E0–E3 acreditada en la imagen original. El sucesor confirmó el `forward` independiente en GB10 y dio cosenos divergentes y `STOPPED_MEMORY` al cierre. | Importaciones y bibliotecas del venv independiente acreditadas durante la operación. El puerto ordinario continúa con la imagen CT2L histórica. | GB10 CUDA FP32 `direct_mmap_text` con una codificación nueva de `293,768 ms` en GPU y pared de `30,020 s` en el supervisor aislado. | Diagnosticar deriva textual, acreditar equivalencia de 1.671 cosenos y orden, superar el cierre supervisado e integrar el perfil ordinario. |
| DQ-Pilot | Q1–Q3 admitidas desde operaciones históricas de desarrollo, con encoder visual secuencial. | DQ56 independiente disponible. Queda calificar el puerto secuencial con ese entorno y retirar referencias históricas a `vllm-docker`. | GB10 BF16/SDPA secuencial y CPU en el perfil ordinario documentado. Pared API `94,025 / 52,151 / 55,543 s`. | Robustez de DialogueVPR, abstenciones y rechazos del protocolo, aislamiento del observador, migración ordinaria. |
| F5.3 híbrido condicionado | E3 cerrado con `v2`, 12 cláusulas admitidas, OSM y fallback visual neutros. Ruta determinista condicionada por cobertura completa y validación común. Qwen CUDA estático calificado en control. | Ruta determinista CPU en el expediente. Venv DQ56/LMFE independiente para la rama Qwen. El selector híbrido completo y su puerto ordinario siguen pendientes. | E3 CPU, `3,12 + 6,71 = 9,83 ms`. Rama Qwen GB10 BF16/SDPA `gb10_ats_static`; control de integración CUDA con `25,30 s` de generación. | Generalización, selector real GB10, validación de cobertura y bloqueos, gestión reproducible de fallos, integración, equivalencia factorial y calibración. |
| Qwen3-VL-8B | CUDA conjunto H33 acreditado para cuatro vistas y 16 veredictos. Fallback E3 sin VLM. | Venv DQ56 independiente candidato. Todavía se debe acreditar el puerto visual sin la dependencia Python histórica de `vllm-docker`. | GB10 BF16/SDPA `gb10_ats_joint` en desarrollo, CPU de una vista en el perfil ordinario. Pared del worker H33 `100,500 s`. | Gate, consistencia multivista, fusión, fallback, coste y robustez bajo calibración. Integración ordinaria pendiente. |

Fuentes de perfiles, dependencias y mediciones. [E3 y latencias de los perfiles](../Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-latencias-observadas-y-disponibilidad-de-perfiles) · [Inventario de entornos](../../../docs/TFG_TRABAJO_INDEPENDIENTE.md#fronteras-de-compatibilidad-de-los-cuatro-modelos) · Auditoría de dependencias (evidencia local).

<a id="docs-ct2l_independent_qualification-alcance-sellado-del-lanzamiento-autorizado"></a>

#### Alcance sellado del lanzamiento autorizado

**SHA-256** `bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0`.

El alcance autorizó una carga y una codificación textual en GB10 (`12.1`), CUDA FP32, TF32 desactivado, con `direct_mmap_text`, 300 posiciones y búsqueda exhaustiva FP32 por CPU conforme al método histórico. El límite fue **240 s**, 24 GiB de cgroup y cero swap para la unidad. DQ56 aplicó exclusión StageLease, preflight vivo, aislamiento, MemoryGuard DQ56 y guard histórico CT2L, watchdog y postflight de proceso, cgroup y CUDA. El expediente quedó separado del servicio 8080 y de la sesión E3. La autorización quedó consumida en el único intento y el expediente conserva el terminal. Alcance (evidencia local) · [Supervisor](../../../scripts/qualify_ct2l_independent.py).

El cierre aceptado de E3, el archivo de E0–E3 y los recibos históricos conservan su condición de recorrido funcional por checkpoints. B-11 científico sigue abierto. Las estimaciones de campaña permanecen en **64,29 h sin reutilización** y **24,90 h con reutilización ideal**. Se revisarán con una muestra representativa de operaciones admitidas en las dos rutas F5.3. [Roadmap definitivo](../../../docs/TFG_COMPLETION_ROADMAP.md).

## 18. Resultados positivos y negativos

Se reconstruyó el orden de los 1.671 candidatos en la [operación protegida](../../../docs/EXPERIMENTS.md#consumo-de-madrid-y-contabilidad-de-preguntas). La pérdida de telemetría invalidó la admisión del resultado.

## 19. Limitaciones

No mezclar la precisión sobre vecinos elegidos con la posición real con la búsqueda completa. Retener los fallos de recurso fuera del análisis de equivalencia numérica.

## 20. Ejecución y reproducción

### Reproducción de las dos series F5.9

[Un único lanzador](rank_f59.py) acepta `--series exploratory` o `--series h03_h10`. Consultar `python3 -B fases/05_experimentos/CT2L/rank_f59.py --help`. La segunda serie exige el producto completo por caso, control y galería. Cada serie conserva su esquema, identificador y política de validación.

Los [programas históricos de este componente](scripts) se invocan desde la raíz. Para consultar los parámetros de [`freeze_f4_linguistic_rankings.py`](scripts/freeze_f4_linguistic_rankings.py) ejecutar `python -B -m fases.05_experimentos.CT2L.scripts.freeze_f4_linguistic_rankings --help`. El [índice de movimientos](../../06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva las rutas de las revisiones anteriores.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 4 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-phase4-evaluation"></a>F4.3: consultas y protocolo de evaluación de Madrid · `PHASE4_EVALUATION.md` · `62ede44591cd`
- <a id="hist-phase57-experimental-evaluation"></a>F5.7: evaluación experimental con referencias aproximadas · `PHASE57_EXPERIMENTAL_EVALUATION.md` · `9e2738b83c2f`
- <a id="hist-phase58-georecall-decision"></a>F5.8: auditoría y decisión orientada a GeoRecall@10 · `PHASE58_GEORECALL_DECISION.md` · `63cf387da747`
- <a id="hist-phase-top100-reserve-and-geographic-ceiling"></a>Reserva CrossText2Loc Top-100 y techo geográfico · `PHASE_TOP100_RESERVE_AND_GEOGRAPHIC_CEILING.md` · `d5d434164afe`

</details>
