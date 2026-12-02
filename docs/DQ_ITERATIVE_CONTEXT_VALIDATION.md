# Redundancia de Q2 y validación del historial iterativo

## Reconstrucción del piloto funcional

La sesión de desarrollo del 30 de noviembre de 2026 interpretó una
descripción en español de una plaza con losas claras, soportales y fachada
blanca a la izquierda, un edificio histórico de ladrillo rojizo a la derecha
y una salida a una calle de frente. E0 conservó esos cuatro rasgos en el
texto cartográfico en inglés. [Entrada literal](../.runtime/mvp-general-development/dq-int-20261130/request.json) ·
[E0 y prompt exacto de Q1](../.runtime/mvp-general-development/dq-int-20261130/operations/40f848ab-e70b-443d-beb0-8951e0e3d95b/packet/request.json).

| Evidencia | Literal o comprobación |
|---|---|
| Principal de Q1 | ¿Qué tipo de edificio se encuentra en la parte derecha de la plaza? |
| Aclaración de Q1 | ¿Es un edificio moderno, de ladrillo rojizo, o de otro tipo? |
| Respuesta única | Es un edificio de aspecto histórico, de ladrillo rojizo, con ornamentos de piedra clara. |
| E1 | Conservó E0 y añadió la frase cartográfica sobre los ornamentos de piedra clara del edificio de ladrillo rojizo. |
| Ranking para Q2 | CT2L volvió a puntuar los 1.671 candidatos. Los tres primeros conservaron orden. Seis candidatos del Top-10 volvieron a entrar y cuatro cambiaron. |
| Panel de Q2 | Diez vistas ligadas en orden al nuevo Top-10, siete JPEG compartidos con Q1 y tres nuevos. |
| Principal de Q2 | ¿Qué tipo de edificio se encuentra en el extremo opuesto de la plaza? |
| Aclaración de Q2 | ¿Es un edificio moderno, de ladrillo rojizo, o de otro tipo? |

[Respuesta acreditada para el piloto funcional](../.runtime/mvp-general-development/dq-int-20261130/q1-answer-evidence.json) ·
[Ranking E1](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/packet/ranking.json) ·
[Panel Q2 y hashes de los JPEG](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/packet/panel.json) ·
[Prompt exacto y E1](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/packet/request.json) ·
[Salida nativa completa privada](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/execution/private/native-output.json) ·
[Rechazo](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/execution/failure.json).

El historial recibido incluía ambas interrogativas de Q1 en una sola
línea `You:` y la respuesta literal en la línea `Witness:`. También
incluía E1 y el panel actualizado. La instrucción aplicaba la novedad al
rasgo de la pregunta principal de forma implícita para las aclaraciones.
La salida situó la pregunta en otro extremo sin identificar un referente
inequívoco y repitió las opciones de Q1. El validador coteja cada
interrogativa normalizada con todas las anteriores y vetó la coincidencia
literal. El caso acredita un resultado redundante y una limitación en la
presentación del contexto. El efecto de la corrección sobre la generación
queda pendiente de una ejecución supervisada.

## Corrección y comprobaciones offline

`dq-flexible-iterative-history-v1` etiqueta la principal, cada aclaración
y la respuesta literal por turno en Q2 y Q3 del perfil secuencial
adaptativo. La descripción inicial, el diálogo y E1 o E2 son visibles en el
mismo mensaje. La instrucción pide comprobar cada interrogativa contra
las anteriores, elegir rasgos fijos que distingan las vistas vigentes y
respetar las dudas o la falta de visibilidad expresadas por el testigo.
La proyección mantiene el historial literal de validación y verifica que
coincide con el historial estructurado. La huella del prompt y la fuente
de la proyección quedan ligadas al plan DQ56 y al sello factorial
prospectivo. Q1 conserva su plantilla original. [Contexto y reglas](../src/tfg_phase0/dq_iterative_context.py) ·
[Preparación del runtime](../scripts/prepare_dq_gb10_sequential_runtime.sh).

Se verificaron los hashes de ambos paquetes, las fotos, la salida nativa
y el terminal. La ruta `NativeWorkers.prepare_visual` preparó una fixture
privada con el estado archivado de E1. Con CUDA oculta, el procesador
CPU pasó de 3.432 a 3.558 tokens. Los JPEG, su orden y sus rejillas
permanecieron idénticos. El mensaje multimodal usa referencias visuales
anónimas. El cotejo verificó la ausencia de IDs del catálogo y coordenadas
de candidatos. La Q1 archivada conservó su proyección y la Q2 archivada
volvió a recibir `question:redundant` con ambos historiales. Cero
generaciones y cero sesiones reales. [Auditoría con hashes](../.runtime/mvp-general-development/dq-history-offline-20261130/offline-q2-audit.json) ·
[Prompt revisado en la fixture](../.runtime/mvp-general-development/dq-history-offline-20261130/fixture-q2/packet/request.json).

La paráfrasis semántica se comprobó mediante el contrato existente de
revisión dirigida con `nonredundant=false`. La validación automática
mantiene su alcance léxico. Las pruebas incluyen infraestructura
peatonal fija, referencias internas, elementos temporales e historial
de dos turnos con una respuesta de visibilidad insuficiente.
[Pruebas nuevas](../tests/test_dq_iterative_context.py) ·
[Regresión de señalización](../tests/test_dialogue_fixed_pedestrian_signs.py) ·
[Recibo de las 64 pruebas históricas](../.runtime/mvp-general-development/dq-int-20261130/pruebas-64.log).

Pasaron 155 pruebas Python y 13 del frontend. Las pruebas Python
incluyeron API E0–E3 y SSE, refinamiento, liberación, exclusión
fotográfica, transiciones factoriales y reutilización de respuestas.

## Independencia de vllm-docker

El resultado de la inspección de solo lectura es **dependencia directa
de archivos Python**. `/tmp/opencode/venvs/dq-pilot-arm64-v1` carga un
`.pth` que apunta a `/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages`.
El recibo de DQ56 resuelve allí Torch, TorchVision, Transformers,
Tokenizers, Safetensors, Pillow, NumPy, psutil, Accelerate y jsonschema.
El lanzador del piloto también añadió esa ruta directamente. Los
workers supervisados Qwen CUDA y VLM comprueban el mismo prefijo
del intérprete. [Recibo del intérprete DQ56](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/packet/host-runtime.json) ·
[Lanzador archivado](../.runtime/mvp-general-development/dq-int-20261130/qualify.py).

La inspección de contenedores y montajes encontró el frontend Atlas
ligado al socket y los activos del TFG. Tampoco observó el contenedor
`vllm_alen` ni una conexión del TFG a un servicio vLLM. Los
checkpoints del paquete DQ-Pilot se resuelven fuera de
`vllm-docker`. La reserva y las sondas de la GB10 comprueban
coexistencia de recursos del host. Acreditar independencia del entorno
Python exige un runtime propio con las mismas huellas y versiones
calificadas y comprobar el origen de los imports.

## Alcance de la operación funcional anterior

La propuesta anterior fijó un único POST con UUID y almacén nuevos, y el
mismo literal E0 del piloto de desarrollo para facilitar el cotejo. El
almacén ordinario carece de una recuperación aprobada para
`INVALID_QUESTION` en E1. Las recuperaciones existentes cubren otros
terminales y el fork histórico pertenece al contrato del runtime por fases.
La fixture offline sólo acredita preparación a partir de E1. [Almacén ordinario](../backend/atlas_api/dialogue_sessions.py) ·
[Alcance pendiente](../.runtime/mvp-general-development/dq-history-offline-20261130/session-scope.pending.json).

1. Comprobar en el socket privado el runtime nuevo, CUDA oculta al
   procesador, el plan y las guardas DQ56, MemoryGuard y StageLease.
   Vincular cada autorización de worker a su plan y a su preflight.
2. Ejecutar E0 y CT2L, Q1 con respuesta de desarrollo, E1 y CT2L.
   Revisar Q2 con su panel y la transcripción anterior antes de aceptar
   una respuesta. Seguir a E2 y CT2L, y a Q3, E3 y CT2L si corresponde.
   DQ-Pilot sigue siendo el generador de preguntas y cada etapa dispone
   de un intento. Conservar el estado de cualquier detención.
3. Ejecutar F5.3 CPU, verificación OSM y VLM conjunto GB10, y verificar
   la liberación de cada worker. Comprobar los diez candidatos de la API,
   el orden visible y la reproducción SSE en el frontend.

La validación funcional propuesta usa un testigo de desarrollo con
respuestas respaldadas y el entorno Python identificado en la inspección.
El cierre de B-11 requiere además acreditar el observador Codex aislado.
La cuenta, el grupo de socket y la custodia efectiva siguen pendientes.
[Criterios de B-11](DECISIONS.md#dq-pilot-secuencial-en-gb10-para-el-perfil-ordinario--2026-11-30) ·
[Aislamiento del observador](FACTORIAL_SIMULATED_OBSERVER.md#actuación-del-administrador-en-pgx).

## Resultado de la operación autorizada

El titular autorizó una sesión funcional con el entorno Python vigente.
Se utilizó un almacén nuevo y un solo POST para la sesión
`c825c63e-33ab-440c-ae6f-f09171566fba`. E0 reprodujo el texto
cartográfico, el orden de los 1.671 candidatos y todos los cosenos del
piloto anterior. La adquisición obtuvo diez fotografías, nueve con
idéntico JPEG y posición que en el panel archivado. [Autorización](../.runtime/mvp-general-development/dq-full-20261130/authorization.session.json) ·
[Recibo de la sesión](../.runtime/mvp-general-development/dq-full-20261130/qualification-summary.json).

El preflight vivo de CT2L vetó una variación de 1,40 GiB frente al
límite de 1 GiB. Se confirmó que la primera operación carecía de
arranque y de claim de StageLease. La reanudación manual conservó
el snapshot de la detención y el E0 conforme. Un plan nuevo, con
el mismo hash de entrada, completó el único lanzamiento CT2L en
34,90 s después de verificar estabilidad. [Detención anterior al lanzamiento](../.runtime/mvp-general-development/dq-full-20261130/stopped-before-ct2l-launch.json) ·
[Trazabilidad de la reanudación](../.runtime/mvp-general-development/dq-full-20261130/manual-ct2l-prelaunch-recovery.json).

| Etapa | Resultado |
|---|---|
| E0 Qwen | 54,55 s de pared, TTFT de 4,61 s, 80 tokens generados. |
| CT2L E0 | 1.671 candidatos en la galería ampliada. 4,87 s de carga, 0,296 s de codificación y 0,003 s de ranking. |
| Panel Q1 | Diez fotografías y 3.421 tokens de entrada medidos con el procesador CPU. |
| DQ-Pilot Q1 | Carga de 9,17 s y codificación secuencial de 1,49 s. Llegó a prefill textual y cerró con `STOPPED_MEMORY` antes del primer token. |
| Duración desde POST | 398,77 s, con la detención CT2L, su reanudación manual, los preflights y la espera de autorización de Q1. |

La sonda de MemoryGuard midió un aumento global PSI de 9.905 µs
en un intervalo de 1,028 s. El máximo absoluto para un aviso aislado
es de 2.000 µs. En ese intervalo, los deltas PSI y los eventos de
memoria del cgroup fueron cero. El pico muestreado del cgroup de Q1
fue 1,81 GiB y su RSS muestreado llegó a 3,33 GiB antes de la
detención. La medida global carece de atribución a un proceso
concreto. Los tres workers acreditaron cgroup retirado y CUDA
libre. StageLease quedó libre. El registro conserva cero reintentos
automáticos y cero tokens de salida de Q1. [Sondas y liberación](../.runtime/mvp-general-development/dq-full-20261130/final-resource-release.json) ·
[Traza de fases](../.runtime/mvp-general-development/dq-full-20261130/operations/0f053e8e-0991-4ff2-bbfe-aa97d982b464/dq56-control/phase-resources.jsonl).

Chromium recuperó el aviso de memoria, la lista ordenada y las diez
celdas de E0 en MapLibre. SSE reprodujo IDs 5–12 y el navegador
registró cero POST. Q2–Q3, sus actualizaciones, F5.3, OSM, VLM y el
Top-10 final quedan pendientes. La sesión acredita E0 y el cierre
seguro del worker. B-11 sigue abierto. La validación científica
con observador aislado conserva sus requisitos independientes.
[Comprobación del frontend](../.runtime/mvp-general-development/dq-full-20261130/browser-e0-map.json) ·
[Captura del estado persistido](../.runtime/mvp-general-development/dq-full-20261130/browser-e0-map.png).

## Recuperación de E0 y CT2L persistidos

Se cotejaron los SHA-256 de los snapshots de `dq-int-20261130` y
`dq-full-20261130` contra sus recibos. Coinciden el literal E0 y sus
tokens efectivos, las 1.671 filas ordenadas con scores y coordenadas,
la reserva Top-50 y la identidad de catálogo. Los objetos completos
`query` y `ranking` difieren en campos de linaje. La última sesión
conserva terminales E0 y CT2L `SUCCEEDED` con liberación acreditada,
panel de diez fotos, Q1 `STOPPED_MEMORY` y cero turnos.
[Recibo original](../.runtime/mvp-general-development/dq-full-20261130/qualification-summary.json) ·
[Recibo comparado](../.runtime/mvp-general-development/dq-int-20261130/qualification-summary.json).

El método de reanudación CT2L exige un veto anterior a su lanzamiento
y ausencia de ranking. El retry ordinario amplía otros casos, como
el cierre VLM sin diálogo. La recuperación de Q1 en memoria se liga
a operaciones históricas de H26. Una comprobación con el snapshot
en memoria confirmó que el retry ordinario rechazó el caso y la
recuperación histórica no lo alteró. Se prohibieron escrituras y
encolado durante el cotejo. La ruta de avance de la sesión
retoma su propio checkpoint y pasa a Q1 la huella del terminal CT2L.
El panel y las autorizaciones se ligan al ID de sesión y al plan.
Trasladar objetos a otro UUID requeriría un contrato nuevo que
verifique el snapshot y los terminales de origen, conserve el linaje
y reconstruya panel y plan con identidades nuevas. La evidencia
persistida sí sirve como control offline y como posible origen de
una validación funcional por recuperación tras calificar ese contrato.
Para el siguiente piloto se usa el flujo ordinario desde E0. Esta
decisión evita modificar terminales y cubre el recorrido continuo.
[Almacén y reanudación](../backend/atlas_api/dialogue_sessions.py) ·
[Ruta ampliada](../backend/atlas_api/dialogue_catalogs.py) ·
[Handoff](../backend/atlas_api/dialogue_handoff.py).

## Plan supervisado aplicado

**Estado:** autorización consumida. El alcance permitía una sesión de desarrollo
funcional, en el socket privado y almacén nuevo, con UUID nuevo
y un POST. Conserva la descripción literal del piloto, catálogo,
perfil Python, checkpoint y precisiones vigentes. Los activos
de frontend sirven para la comprobación mediante Chromium y
MapLibre contra el socket privado. Toda inferencia usa las
autorizaciones existentes ligadas al plan, al preflight y a la
operación. El alcance anterior se consumió.

1. Verificar el catálogo, las huellas de runtime, el perfil
   `gb10_ats_sequential`, el procesador CPU con CUDA oculta y el
   manifiesto de respuestas de desarrollo. Usar los recibos de E0
   y CT2L como control de equivalencia. Las pruebas offline incluyen
   preparaciones Q2/Q3 con el contexto revisado, cierres y vetos
   prelaunch simulados, exclusión fotográfica, reanudación,
   fallbacks y composición OSM/VLM. El cotejo sin modelos pasó
   37 pruebas dirigidas.
2. Observar una ventana pasiva de **60 s**, con muestras cada 3 s,
   antes del POST y otra justo antes de liberar el permiso de cada
   Q1–Q3 que corresponda. Hay hasta cuatro ventanas de 60 s y un
   solo intento de observación por punto. Registrar mínimo y
   dispersión de `MemAvailable`, PSI `some/full` acumulativo y
   `avg10`, deltas de reclaim, swap y OOM, titular de StageLease y
   uso de CUDA. Si hay un cgroup propio activo, registrar su PSI y
   estado. Se espera que los anteriores ya estén retirados. La
   observación es de solo lectura, sin claim ni reserva. Seleccionar
   una ventana con ausencia de incremento de PSI, sin actividad
   de reclaim directo, swap u OOM y con memoria dentro de límites
   vigentes. Exigir que StageLease quede disponible y la consulta
   de CUDA confirme disponibilidad. Una muestra incompleta o
   desfavorable cancela la operación en ese punto sin relanzamiento.
3. Iniciar únicamente con preflight conforme. Conservar preflight
   vivo, MemoryGuard, DQ56, StageLease, cgroups y postflight sin
   cambios. Para DQ56 siguen vigentes al menos 40 GiB disponibles,
   dispersión de hasta 1 GiB, PSI avg10 inferior a 0,10 y el
   límite del monitor de 2.000 µs para un pulso global aislado.
   Usar un lanzamiento como máximo por etapa. Ante un veto,
   detención, pregunta inválida o liberación sin verificar,
   cerrar el expediente en ese punto y conservar la traza. Una
   observación previa limpia no invalida un veto vivo.
4. Completar E0 y CrossText2Loc y cotejar texto, catálogo y orden
   con el histórico. Continuar con Q1 y la respuesta basada en
   los literales de desarrollo, E1 y CT2L, luego Q2 y Q3 cuando
   corresponda. Cada respuesta debe vincularse a la pregunta y
   aclaraciones activas y a un fragmento verificable de la fuente.
   Los detalles que no se puedan confirmar reciben una respuesta
   literal de desconocimiento. Registrar el historial iterativo,
   los validadores y el motivo de terminación. Preservar límites
   del diálogo y de CT2L.
5. Tras la última recuperación, ejecutar F5.3 restringido en CPU,
   verificador OSM en CPU y worker conjunto Qwen3-VL-8B en GB10.
   Contrastar Top-10 de la API con la lista, las celdas MapLibre
   y el replay SSE. Registrar tiempos por etapa, muestras de
   memoria, motivo de cierre, terminales y liberación acreditada.
   Conservar H38–H61 sellado y excluir las descripciones
   definitivas. El recorrido usa testimonio de desarrollo y
   cero llamadas del observador Codex. B-11 conserva pendiente
   la acreditación independiente con el observador aislado.

La comprobación pasiva del 30 de noviembre a las 17:00 CET observó
11 muestras en 30,28 s en la NVIDIA GB10. `MemAvailable` osciló
entre 89,990 y 90,096 GiB. Los deltas globales de PSI, reclaim
directo, swap y OOM fueron cero. StageLease libre y sin procesos
CUDA en los puntos observados. Es una observación de factibilidad,
con duración menor que la propuesta y sin inferencia. El histórico
incluye preflights breves limpios antes del veto, por lo que este
procedimiento no acredita estabilidad posterior al lanzamiento.
[Trazas comparadas](DIALOGUEVPR_TECHNICAL_REPORT.md#21-transición-del-encoder-al-prefill-en-gb10).

## Resultado de la sesión con ventana pasiva de 60 segundos

Se ejecutó la sesión `159470ad-6f3e-4b97-b5c5-4c4bdf9d605e`
en almacén privado nuevo, con un POST de inicio, respuesta HTTP
202 y cero reintentos. La primera ventana y los preflights de
E0 y CT2L fueron conformes. El cotejo con el expediente anterior
confirmó literal E0, tokens efectivos, las 1.671 filas con orden,
coordenadas y cosenos, reserva Top-50 e identidad de catálogo.
La adquisición preparó diez JPEG para Q1. [Recibo de la sesión](../.runtime/mvp-general-development/dq-stable-60s-20261130/qualification-summary.json).

| Observación | Muestras / duración | MemAvailable (GiB) | ΔPSI global `some / full` (µs) | Resultado |
|---|---:|---:|---:|---|
| Antes del POST | 21 / 60,000 s | 89,873–89,996 | 0 / 0 | Conforme |
| Antes de liberar el permiso Q1 | 21 / 60,000 s | 88,978–89,177 | 1 / 0 | Veto por incremento de `some` |

Ambas ventanas registraron `avg10=0,00` y deltas cero en direct
reclaim, swap y OOM. En la observación de Q1 los cgroups
anteriores ya estaban retirados. StageLease y CUDA se
observaron libres. El incremento apareció en la tercera
muestra, a los seis segundos. El criterio pasivo de acumulados
sin incremento impidió liberar el permiso. El preflight de
preparación de Q1 constaba conforme. La ejecución quedó sin
preflight vivo posterior al permiso, claim, cgroup y lanzamiento
de DQ-Pilot. La causa registrada es la observación pasiva.
El backend cerró la sesión mediante cancelación controlada y
conservó el snapshot previo, el recibo de ventana y el terminal
`cancelled / USER_CANCELLED`. La presión global carece de
atribución a un proceso.
[Ventana previa a Q1](../.runtime/mvp-general-development/dq-stable-60s-20261130/q1-passive-window.json) ·
[Intención y huellas](../.runtime/mvp-general-development/dq-stable-60s-20261130/passive-veto-cancellation.intent.json).

| Etapa | Pared (s) | Medición o estado |
|---|---:|---|
| Qwen3-8B E0 | 54,482 | Carga 0,295 s, TTFT 4,780 s, generación 13,193 s y 80 tokens |
| CT2L E0 | 34,848 | Carga 4,558 s, codificación 0,287 s y ranking 0,005 s |
| Panel Q1 | 8,674 | Diez fotos, diez descargas y 8,448 s de adquisición |
| Preparación de Q1 | 13,206 | Paquete y preflight de preparación |
| Espera de Q1 | 106,008 | Incluye ventana, intervención de operador y cancelación |
| POST a terminal observado en API | 217,419 | Estado parcial hasta E0 |
| POST a mapa parcial observado | 306,234 | Incluye el intervalo hasta abrir Chromium tras cancelar |
| Reapertura a lista E0 y MapLibre | 0,791 | Diez resultados ordenados y diez celdas |

Los picos de cgroup muestreados fueron 1.570,71 MiB en E0 y
839,75 MiB en CT2L. Los máximos CUDA asignados fueron 140,30 MiB
y 499,66 MiB. El pico reservado de CT2L fue 560 MiB. Las muestras
de ambos workers conservaron los contadores de PSI global. CT2L
registró PSI local cero. Las trazas de estas dos etapas carecen
de PSS y de una medición válida de RSS de proceso.
[Métricas de los workers](../.runtime/mvp-general-development/dq-stable-60s-20261130/qualification-summary.json).

Chromium usó el frontend de 8080 con las lecturas de sesión
dirigidas al socket privado. Reprodujo SSE 5–7 y registró cero
POST del navegador. Los workers de texto y recuperación
acreditaron postflight, retirada de ambos cgroups y liberación
de StageLease. La verificación final observó CUDA libre. Se
cerró el backend privado después de archivar el resultado.
[Frontend y SSE](../.runtime/mvp-general-development/dq-stable-60s-20261130/browser-e0-map.json).

El veto anterior de 9.905 µs durante prefill sigue como referencia
de MemoryGuard. El evento actual fue +1 µs antes del permiso.
Quedan sin medición para esta sesión encoder, prefill, TTFT de
DQ-Pilot, generación, respuestas, Q2–Q3, F5.3, OSM, VLM y
Top-10 final. La sesión acredita equivalencia y cierre hasta
E0 y CT2L. B-11 continúa abierto y el efecto de la ventana sobre
el prefill sigue indeterminado.

## Propuesta de admisión previa y sesión desde E0 persistido

### Selección de una ventana de recursos

Linux exporta el tiempo acumulado de espera en microsegundos.
`some` registra espera de alguna tarea y `full` registra el
subconjunto en el que todas las tareas activas esperan
simultáneamente. Los acumulados permiten ver pulsos que apenas
afectan a `avg10`. El delta sitúa un pulso entre dos lecturas
y carece de atribución por proceso.
[Documentación PSI del kernel](https://docs.kernel.org/accounting/psi.html).

En el último veto, 1 µs representa aproximadamente 0,000033 %
de su intervalo de unos 3 s. Un incremento mínimo bastó para
activar el criterio experimental. `full`, reclaim directo,
swap y OOM quedaron constantes y la memoria disponible
se mantuvo en rango. Ese pulso aislado carece de señales que
acrediten una tendencia de presión. Exigir un acumulado
constante puede bloquear trabajo en la PGX compartida por
eventos de esa magnitud.

| Operación | MemAvailable mínimo / dispersión (GiB) | PSI avg10 en preparación | Evidencia posterior |
|---|---:|---:|---|
| Q1 admitida del piloto hasta E1 | 85,693 / 0,035 | 0,00 | Generación completa, sin incrementos de PSI registrados. |
| Q2 del mismo piloto | 84,382 / 0,243 | 0,00 | Generación completa. Aviso de 18 µs en ambos acumulados durante generación y confirmación limpia. Veto semántico por redundancia. |
| Q1 de señalización | 86,869 / 0,062 | 0,00 | Generación completa, sin incrementos de PSI registrados. Veto histórico por señalización. |
| Q1 detenida durante prefill | 88,731 / 0,068 | 0,00 | ΔPSI de 9.905 µs en ambos acumulados, detención por MemoryGuard antes del primer token. |
| Q1 vetada en la observación pasiva | 88,978 / 0,199 | 0,00 | Preparación conforme, 1 µs global `some` antes del permiso y cero lanzamientos. |

Los cuatro preflights históricos de preparación contienen cinco
muestras espaciadas unos 2 s, con `avg10` y vmstat. Carecen de
acumulados `some/full` y de una ventana previa de 60 s. El
aviso de 18 µs proviene del monitor en ejecución. La comparación
acredita que la guarda distinguió un pulso aislado del episodio
de 9.905 µs. La frecuencia de vetos de la ventana larga sigue
indeterminada. La muestra posterior al pulso de la ventana
vetada llegó a 3,000094 s. Su equivalencia bajo otro muestreo
queda fuera de lo observable.
[Comparación y tiempos de muestra](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/offline-passive-proposal.json).

**Única regla propuesta, pendiente de aprobación.** Conservar
60 s con muestras cada 2 s, como la cadencia de preflight.
Aceptar una ventana limpia o un solo incremento aislado de
`some` dentro del límite en µs
`min(100, tiempo_real_del_intervalo_ns // 500000)`.
Confirmar con deltas cero en la muestra siguiente, dentro de
3 s. El valor de 100 µs es `LEGACY_ISOLATED_PSI_US` de
DQ56 y el término proporcional corresponde al 0,20 % del
monitor. La propuesta usa ese límite menor porque el cgroup
de DQ-Pilot aún no existe para corroborar presión local.

Durante la ventana, exigir `avg10 < 0,10` en ambas series,
al menos 40 GiB disponibles, dispersión de hasta 1 GiB,
deltas nulos en `full`, reclaim directo, swap y OOM y
ausencia de workers propios, CUDA ocupada, modelos residentes
de Ollama o titular de StageLease. Conservar la serie para
medir tendencia y recurrencia. Una muestra incompleta, una
discontinuidad, un intervalo mayor de 3 s o un pulso sin
confirmación impide emitir el permiso. Una ventana por ronda,
plazo máximo de 63 s y cero reintentos. Si vuelve a vetarse,
valorar una ventana coordinada en la PGX.

La selección pasiva precede al permiso efímero. El preflight
vivo obligatorio conserva su política. Durante la inferencia
rige MemoryGuard con su cgroup y sus límites ordinarios,
incluido el máximo de 2.000 µs para el aviso condicionado.
Postflight acredita la liberación. Pasaron 21 escenarios
offline, que incluyen confirmación de 1 µs, bordes de 100/101
µs, presión repetida, `full`, reclaim, swap y muestras fuera
de plazo. Falta medir la estabilidad posterior al lanzamiento.
[Implementación vigente de DQ56](../.runtime/mvp-general-development/native-ct2l-text-dq-sequential-history-v1/research/dq_pilot56_host.py).

### Preparación de Q1 desde el checkpoint verificado

Se verificaron snapshot, planes y terminales de origen, con
postflights y recibos de StageLease. Se reconstruyó la admisión
de E0 y se repitió la tokenización sin encoder. Se ligaron
25 huellas de Qwen y 29 de CT2L al perfil vigente, incluidos
configuración, checkpoint identificado y manifiestos. Se
validaron el resultado nativo, las 1.671 filas, el Top-50, el
orden y el SHA-256 de los diez JPEG. Orden cambiado y JPEG
divergente fueron rechazados en pruebas dirigidas.

`prepare_visual` preparó Q1 con otro UUID y operación nueva.
Los mensajes, la semilla, el panel, las rejillas y los **3.421
tokens de entrada** coincidieron. El paquete conserva la
huella CT2L de origen. Cambian las identidades de solicitud,
las referencias de verificación y los destinos propios.
El estado textual retiene su identificador lógico porque los
recibos sellan su contexto. El handoff ampliado aceptó esa
proyección con el UUID de prueba. Cero sesiones activas y
cero cargas de pesos o generaciones.
[Recibo de preparación](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/offline-e0-projection.json) ·
[Procesador CPU](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/offline-q1/packet/processor.json).

Con un turno archivado como fixture, el contrato nativo de
Qwen E1 aceptó la ejecución de UUID nuevo y el estado textual
de origen. También se reprodujo la construcción del historial
de Q2. Queda probar el encolado y la transición en el almacén
privado antes de habilitar la sesión.
[Contrato del siguiente turno](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/offline-next-turn-contract.json).

### Única operación solicitada

1. Tras autorización, habilitar sólo en un almacén de desarrollo
   aislado una entrada interna de importación. Antes de
   crear la sesión, reverificar huellas, configuración activa,
   procedencia y exclusión de fotos. Vincular en el recibo
   autorización, origen, destino y hashes. Conservar el origen
   como archivo de sólo lectura.
2. Crear un UUID nuevo con texto, ranking, reserva y panel
   importados. Los terminales quedan en el linaje de origen
   y la lista de workers de la sesión empieza vacía. Probar
   con fixtures la identidad, la omisión de E0 y CT2L, el
   uso del panel en Q1 y la transición al siguiente turno.
   Un cambio de configuración o artefactos impide la
   importación. La ruta ordinaria conserva su contrato.
3. Preparar un plan nuevo de Q1, aplicar la observación
   propuesta y, si es conforme, continuar con el preflight
   vivo y autorización por etapa. Mantener `gb10_ats_sequential`,
   BF16, SDPA, el historial revisado y los validadores.
   DQ-Pilot formula las preguntas. Seguir el protocolo por
   Q1–Q3, respuestas fundamentadas, E1–E3 y CT2L según proceda.
4. Terminar con F5.3 restringido y geometría OSM en CPU y
   VLM conjunto BF16 en GB10. Validar API, Top-10, Chromium,
   MapLibre, SSE, tiempos y liberaciones. Registrar el
   resultado como validación funcional de etapas pendientes.
   La validación integral continua y la científica con
   observador aislado conservan sus requisitos.

El checkpoint evita repetir E0 y CT2L, cuyas etapas supervisadas
sumaron 89,33 s en el expediente de origen. El coste de
importación se medirá por separado. Ante veto, fallo o
incompatibilidad, archivar y terminar sin otro intento ni
inicio ordinario desde E0. B-11 sigue abierto. Está pendiente
la autorización para cambiar la condición adicional, habilitar
la importación interna y ejecutar una única sesión.

## Importación privada y bloqueo de exclusión

El titular autorizó una única sesión supervisada desde Q1 y la
condición previa de 60 s. El almacén de desarrollo toma el estado
admitido de E0 y el ranking exhaustivo de CT2L. Conserva el identificador
lógico de la interpretación sellada y crea un UUID distinto para la
sesión. Los terminales de origen quedan archivados. El expediente nuevo
empieza con una lista vacía de workers.

La verificación offline preparó el paquete Q1 con los diez JPEG en
orden y 3.421 tokens de entrada. La prueba con puertos simulados
reconstruyó la entrada de Q1 desde el almacén, verificó el prompt y
la huella CT2L, encoló E1 tras una respuesta de prueba y reabrió el
snapshot persistido. La huella del archivo histórico coincidió antes
y después. El filtro rechazó un manifiesto ausente y una exclusión
positiva simulada antes de encolar Q1. La regresión dirigida con los
módulos nativos y CUDA oculta obtuvo 79 pruebas aprobadas.
[Paquete comprobado](../.runtime/mvp-general-development/dq-q1-import-20261130/offline-e0-projection.json) ·
[Recibo del almacén](../.runtime/mvp-general-development/dq-q1-import-20261130/offline-private-store.json) ·
[Regresión](../.runtime/mvp-general-development/dq-q1-import-20261130/regression-native-verified.log).

La selección pasiva admite una ventana limpia o un único pulso de
`some` de hasta 100 µs, sujeto simultáneamente al límite proporcional
de DQ56 y a una muestra limpia dentro de los tres segundos siguientes.
El recibo se liga al UUID, la ronda y la huella de entrada de la
pregunta. Se compararon los 21 escenarios históricos. Dos casos
adicionales comprobaron el límite proporcional de 80 µs en un
intervalo de 40 ms. Se mantuvieron
MemoryGuard, DQ56, StageLease, preflight, postflight y cgroups.
[Regla y sonda](../backend/atlas_api/dialogue_passive_window.py) ·
[Casos del límite proporcional](../.runtime/mvp-general-development/dq-q1-import-20261130/offline-passive-edge-cases.json) ·
[Importación interna](../backend/atlas_api/dialogue_checkpoint.py).

El manifiesto aplicable `atlas-global-photo-exclusion/v1` sigue sin
ruta y sello verificados. La importación real quedó vetada en la
comprobación de exclusión, antes de crear un expediente que admita
trabajo. Hubo cero sesiones reales, observaciones en vivo, inferencias
y reintentos. El recibo de importación simulado sólo acredita el
contrato del almacén y la proyección sin GT. El aislamiento efectivo
de GT exige la comprobación de custodia independiente pendiente.

Siguen sin medirse la sesión funcional desde Q1, sus tiempos por
etapa, API, lista y MapLibre. Los 89,33 s de E0 y CT2L siguen siendo
un coste histórico. El tiempo integral reconstruido y el tiempo
integral medido directamente quedan pendientes de evidencia. La
inferencia CUDA histórica de DQ-Pilot mantiene su acreditación. El
recorrido funcional y el observador Codex aislado siguen pendientes
para B-11.
[Recibo de bloqueo](../.runtime/mvp-general-development/dq-q1-import-20261130/stop-receipt.json).

### Auditoría del manifiesto y autorización pendiente

El cotejo dirigido de código, esquemas, configuraciones, recibos y
runtime de desarrollo localizó seis fixtures con el contrato. El
informe histórico `i20-exclusion-report-v1` pertenece a otro protocolo.
La configuración efectiva y los recibos archivados carecen de ruta
y huella de un manifiesto operativo. El validador Python contiene el
esquema. La búsqueda no encontró un JSON Schema independiente ni un
generador anterior del contrato. Se aplica el escenario C dentro de
los recursos revisados. Ruta, hashes, sello y aplicación real quedan
pendientes de custodia.
[Recibo de auditoría](../.runtime/mvp-general-development/dq-q1-import-20261130/exclusion-manifest-audit.json).

Las pruebas anteriores cargaron manifiestos sintéticos con una
huella canónica válida. Acreditan el contrato, filtrado en la
adquisición de DialogueVPR y VLM, y revalidación de una selección
VLM persistida. El borrador operativo se genera y sella en custodia.
La aplicación efectiva se acredita con la configuración del piloto,
el recibo de su panel y las trazas de ambos consumidores.
[Procedimiento de custodia](PHASE5_GEOGRAPHIC_EVALUATION.md#generación-y-sellado-en-custodia).

El cotejo de procedencia verificó que E0 salió de un literal fijado en
el lanzador, distinto del literal histórico usado como soporte de la
respuesta. La huella de este último coincide con la del recibo Q1 de
desarrollo y el recibo incluye atestación. El expediente histórico
H33 documenta la foto reservada del testigo. Esta referencia entra en
el ámbito que debe excluirse antes del siguiente piloto. Una fuente
visual previa adicional para E0 y otras reservas históricas siguen
por confirmar en custodia. Calibración y evaluación definitiva
conservan sus ámbitos separados.
[Recibo del cotejo textual](../.runtime/mvp-general-development/dq-q1-import-20261130/custody-source-readiness.json) ·
[Referencia reservada del testigo](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#caso-seleccionado-y-e0-común).

El preparador queda listo para ejecutarse bajo una identidad de
custodia autorizada. La PGX sólo tiene acreditado el UID ordinario
del ejecutor. Se verificó que el preparador veta ese UID antes de
leer archivos. La extracción privada y la generación de la
proyección siguen pendientes.

Con el manifiesto aprobado, ejecutar la comprobación de Q1 con la
ruta del snapshot y la huella del recibo de proyección offline. El
comando lee el manifiesto plano y el expediente archivado. Comprueba
ambas huellas del manifiesto, correspondencia con el Top-10, orden,
integridad JPEG, duplicados y exclusión. Genera un recibo sin IDs
privados, imágenes ni coordenadas y opera sin abrir un almacén de
sesiones. [Comprobador de Q1](../scripts/check_q1_photo_exclusion.py) ·
[Recibo del snapshot](../.runtime/mvp-general-development/dq-q1-import-20261130/offline-e0-projection.json).

```bash
python scripts/check_q1_photo_exclusion.py \
  --snapshot "$Q1_SNAPSHOT" --snapshot-sha256 "$Q1_SNAPSHOT_SHA256" \
  --manifest "$EXCLUSION_MANIFEST" --canonical-sha256 "$EXCLUSION_CANONICAL_SHA256" \
  --file-sha256 "$EXCLUSION_FILE_SHA256"
```

Ante una exclusión, reconstruir el panel mediante la adquisición
ordinaria y `ProfileBPanel` con el filtro activo y el ranking CT2L
archivado, en un expediente nuevo. Aplicar los límites de cobertura
vigentes de nueve o diez vistas. Si cambian las entradas visuales,
preparar de nuevo el paquete y registrar orden, hashes, prompt y
tokens efectivos. Si el selector no alcanza la cobertura, conservar
el veto.

La autorización anterior expresó el alcance de una sesión desde Q1.
El recibo pendiente enlaza un paquete offline y el de bloqueo
acredita cero sesiones y cero arranques. El titular confirmó que
esa autorización carece de vigencia para la siguiente operación.
Falta una autorización
operativa vinculada al manifiesto y paquete finales. Preparar la
solicitud con UUID, hashes de snapshot, panel, paquete, configuración
y manifiesto, constancia de custodia y resultado del cotejo. Obtener
aprobación expresa del titular con vigencia explícita para una sola
sesión y cero reintentos. Cada lanzamiento conserva la autorización,
preflight y liberación por etapa. La solicitud preliminar deja vacíos
los identificadores y hashes que dependen del manifiesto.
[Solicitud preparada](../.runtime/mvp-general-development/dq-q1-import-20261130/authorization-q1-after-exclusion.pending.json).

## Inventario de paquetes y bibliotecas para la migración

Los recibos DQ56 de los dos pilotos registran CPython 3.12.3
`aarch64` y el origen de los módulos en `vllm-docker/.venv`.
Se contrastaron sus metadatos instalados sin importar las
bibliotecas. El lanzador del backend agrega este `site-packages`
tras sus módulos del TFG y `.venv-geo`. El entorno DQ56 incorpora
el prefijo por `.pth`. El perfil F5.3 añade un directorio propio
con `lm-format-enforcer==0.11.3` e `interegular==0.3.3`.
[Recibo DQ56](../.runtime/mvp-general-development/dq-int-20261130/operations/d3e6e81e-eacd-41c4-87d5-882ee7a188cd/packet/host-runtime.json) ·
[Lanzador](../.runtime/mvp-general-development/dq-full-20261130/qualify.py).

| Paquetes | Versiones y ABI observadas |
|---|---|
| Torch, TorchVision | 2.11.0, 0.26.0. CPython 3.12, Linux AArch64, wheels manylinux 2.28. Torch compilado para CUDA 13.0. |
| Transformers, Accelerate, jsonschema | 5.9.0, 1.13.0, 4.26.0. Wheels Python. |
| Tokenizers, Safetensors, psutil | 0.22.2, 0.7.0, 7.0.0. Extensiones AArch64, ABI estable. |
| NumPy, Pillow | 2.3.5, 12.2.0. CPython 3.12 AArch64. |
| Triton | 3.6.0. Dependencia declarada por Torch en Linux y presente en el entorno. Su uso efectivo en la inferencia queda pendiente de verificar. |

Las cabeceras ELF confirman AArch64 y dependencias de
`libtorch_cuda.so` a CUDA Runtime 13, cuBLAS, cuSPARSE, cuFFT,
cuFile, cuDNN, NCCL y NVSHMEM a través de sus bibliotecas, entre
otras. Torch declara los paquetes CUDA y versiones concretas de
cuDNN, cuSPARSELt, NCCL y NVSHMEM. TorchVision depende del Torch
de la misma versión y de sus bibliotecas CUDA. Los metadatos
`INSTALLER` indican pip o uv. Los paquetes inspeccionados
carecen de `direct_url.json`, por lo que origen de rueda y hash
de distribución siguen pendientes. Se distinguen dependencias
observadas al resolver módulos de las meramente instaladas o
declaradas. Quedan por ligar los cierres transitivos y el origen
de binarios cargados por los cuatro modelos y servicios.

El cotejo posterior resolvió **62 paquetes** y **86 requisitos
activos** declarados desde los diez paquetes del recibo DQ56
en Python 3.12 AArch64, sin faltantes ni incompatibilidades
de versión detectados. Para nueve paquetes se encontró en la
caché PyPI de uv un candidato con coincidencia de `METADATA`,
`WHEEL` y todas las entradas con hash de `RECORD`. Incluye
Torch 2.11.0, TorchVision 0.26.0 y Transformers 5.9.0.
psutil carece de un candidato coincidente en la caché
inspeccionada. Quedan por acreditar las ruedas originales y
sus hashes de distribución, el origen de instalación y los
binarios que cargan los servicios durante la ejecución.
[Cotejo de ruedas y grafo declarado](../.runtime/mvp-general-development/dq-stable-60s-20261130/python-migration-readonly.json).

Un intérprete aislado con CUDA oculta importó los diez módulos
del recibo DQ56. `/proc/self/maps` acreditó **89 binarios**
del entorno histórico, **16** de distribuciones bajo `nvidia/`.
El recibo recoge el origen y los mapeos añadidos por import.
Las bibliotecas del forward y de CUDA activa quedan pendientes
de comprobar en cada worker durante la migración autorizada.
[Mapeos de importación](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/python-module-mappings.json).

En el cotejo incremental se identificó el archivo y la URL PyPI
guardados en los metadatos locales de nueve paquetes ya cotejados.
Las huellas del recibo identifican los metadatos HTTP de la caché.
La huella del archivo de rueda y su procedencia de instalación
siguen pendientes. No se instalaron ni descargaron paquetes.
[Recibo de procedencia de caché](../.runtime/mvp-general-development/dq-q1-import-20261130/wheel-cache-origin.json).

Las 16 bibliotecas bajo `nvidia/` que figuraban en el recibo de
imports se ligaron a 14 distribuciones declaradas, con propietario
único en `RECORD`, versión coincidente y tamaño concordante. Un
cotejo de solo lectura calculó el SHA-256 de sus bytes. Los 16
binarios coincidieron con su entrada `RECORD`. La procedencia de
instalación y el uso durante inferencia siguen pendientes.
[Distribuciones propietarias](../.runtime/mvp-general-development/dq-q1-import-20261130/nvidia-transitive-owners.json) ·
[Integridad de los binarios](../.runtime/mvp-general-development/dq-q1-import-20261130/nvidia-transitive-binary-integrity.json).

La API JSON de PyPI confirmó por nombre y URL los nueve archivos
candidatos de caché y proporcionó su SHA-256 de distribución
publicado. El cotejo usó únicamente metadatos. La descarga y
verificación de bytes de rueda, la procedencia de la instalación
histórica y la migración permanecen pendientes.
[API de PyPI](https://docs.pypi.org/api/json/) ·
[Recibo de las huellas publicadas](../.runtime/mvp-general-development/dq-q1-import-20261130/published-wheel-sha256.json).
