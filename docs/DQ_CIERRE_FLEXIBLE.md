# Cierre de DialogueVPR Flexible con Mapillary

## Comparación de las generaciones archivadas

La sesión sintética del 26 de noviembre completó E0–E3 con tres
preguntas nativas publicadas. Q1 pidió el tipo y la disposición de los
edificios, Q2 pidió precisar la distribución de las salidas y Q3 pidió
la presencia y disposición de árboles. Q2 se solapó parcialmente con las
calles estrechas ya citadas. La actualización textual necesitó asistencia
en varias etapas. El recorrido acredita la viabilidad del formato y de
las tres rondas bajo supervisión. [Cierre histórico](DQ_E3_FUNCTIONAL_CLOSURE.md) ·
[Sesión archivada](../.runtime/mvp-real/sessions/0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826.json).

| Generación | Instrucción y conversación | Panel y procesamiento | Resultado |
|---|---|---|---|
| Q1 histórica, 26 de noviembre | Instrucción española de 970 caracteres, tarea visual original y `Witness` con la descripción de partida | CPU BF16/SDPA, nueve JPEG con ausencia explícita en I4, 2.849 tokens | 68 tokens, cierre de `<question>`, una interrogativa sobre los edificios y su disposición |
| Q2 histórica, 26 de noviembre | Misma instrucción. Líneas `Witness/You` con E0, Q1, su respuesta y E1 | CPU BF16/SDPA, diez JPEG I1–I10 en orden del Top-10, 3.399 tokens de entrada | 147 tokens, cierre de `<question>`, una interrogativa admitida con solapamiento parcial |
| Q3 histórica, 26 de noviembre | Misma instrucción. Dos turnos literales y E2 | CPU BF16/SDPA, nueve JPEG con ausencia explícita en I5, 3.284 tokens | 125 tokens, cierre de `<question>`, una interrogativa nueva sobre arbolado |
| Q1 admitida, 30 de noviembre | Instrucción histórica más el apéndice del observador v2. Tarea visual reemplazada y descripción inicial y acumulada | GB10 BF16/SDPA y encoder visual secuencial, diez JPEG, 3.609 tokens | 466 tokens, cierre de `<question>`, una interrogativa publicada tras la revisión semántica |
| Q2 rechazada, 30 de noviembre | Apéndices del observador y del historial, con 2.008 caracteres de sistema. Etiquetas extensas de turnos, E0, Q1, su respuesta y E1 | GB10 BF16/SDPA y encoder visual secuencial, nueve JPEG con ausencia en I3, 3.465 tokens | 224 tokens, cierre de `<question>`, cuatro opciones declarativas y repetición temática |
| Q2 con v3 | 626 caracteres de sistema, tarea visual histórica, turnos literales compactos y E1 | Mismo perfil GB10, los mismos nueve JPEG y orden, 3.124 tokens de entrada | 124 tokens, una interrogativa completa y nueva sobre la entrada. Codex rechazó el punto de vista sin anclaje |
| Q2 con v4 | 781 caracteres de sistema. Se añadió una instrucción sobre referentes identificables por el testigo | Mismo perfil, JPEG y orden. 3.159 tokens de entrada | 72 tokens, una interrogativa admitida sobre cómo se conectan las calles |
| Q3 con v3 | Historial de Q1 y Q2, respuestas literales y E2 | GB10 BF16/SDPA, nueve JPEG con ausencia en I2, 3.337 tokens | 97 tokens. Codex rechazó una pregunta genérica sobre edificios que repetía Q1 y aludía a «la vista de la ciudad» |
| Q3 con v4 | Misma corrección de anclaje empleada en Q2 | E2, fotos, orden, rejillas y decodificación idénticos a la Q3 v3, 3.372 tokens | 123 tokens. El validador detectó una copia literal de Q1 |

Los cinco paquetes ejecutados comparten plantilla conversacional del
procesador original, un mensaje de sistema y uno de usuario, con tarea,
panel y conversación, en ese orden. Las fotos son entradas individuales
para una generación multimodal conjunta. El contexto conserva el puesto
sin foto mediante un marcador de ausencia. La configuración ejecutada
fue greedy, un haz, penalización de repetición 1,05, límite de 1.024
tokens, EOS 151645 y 151643, padding 151643, caché y parada al cerrar
`</question>`. La Q2 de noviembre más reciente volvió a pedir rasgos de
fachada y ornamentación que ya constaban en el original, la respuesta
y E1. «Presenta como opciones» admite una interpretación compatible con
la lista que provocó el rechazo. La coincidencia apoya retirar esa
instrucción. Las fotos, la descripción, el historial y el perfil de
ejecución también difieren entre sesiones, así que el archivo no aísla
el efecto causal de las ampliaciones del prompt.
[Q1 histórica](../.runtime/mvp-real/operations/f207d7ee-14fc-435a-8069-868330b5e6a6/packet/request.json) ·
[Q2 histórica](../.runtime/mvp-real/operations/ba746935-a8aa-4dcf-b582-a64e10640d54/packet/request.json) ·
[Q3 histórica](../.runtime/mvp-real/operations/e9b7e51b-d1e5-4dc2-a921-cfc8922567d9/packet/request.json) ·
[Q2 rechazada](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/expanded/operations/cdac26ee-7b9a-488f-a3ec-cd97da9fef34/packet/request.json).

## Generación, formato y revisión

La versión `dq-flexible-physical-observer-v3` se aplica a Q1, Q2 y Q3
en `B_adaptive`. Recupera la tarea visual y los turnos breves del
histórico. El contexto estructurado conserva E0, cada pregunta,
aclaración y respuesta literal y permite cotejar su proyección. La
instrucción pide contrastar rasgos físicos fijos, identificar un dato
nuevo para el testigo y escribir solo interrogativas completas en el
bloque de pregunta. El validador exige `¿…?`, limita las aclaraciones
a dos y conserva los vetos de referencias internas, temporalidad y
repetición léxica. Se mantiene la parada por cierre del bloque y la
configuración de decodificación.

La publicación ordinaria exige un terminal válido, postflight conforme
y comprobaciones locales de integridad, formato y repetición. El
usuario responde al literal publicado de DQ-Pilot. La automatización
experimental reutiliza estos controles y aporta las respuestas desde
el observador Codex aislado.

El recorrido supervisado de este informe habilitó además un recibo de
revisión de Codex. Esa revisión usa la descripción inicial y la
acumulada, el diálogo literal y las vistas selladas. Evalúa español
natural, relación con el entorno físico, novedad, anclaje y utilidad
discriminativa. Sus conclusiones se conservan como evidencia de
desarrollo. La validación local cubre criterios verificables por el
runtime y la auditoría de Codex permite estudiar los casos semánticos.
[Instrucción](../src/tfg_phase0/dq_iterative_context.py) ·
[Revisión y publicación](../backend/atlas_api/dialogue_sessions.py) ·
[Modos de ejecución](DIALOGUEVPR_TECHNICAL_REPORT.md#22-modos-de-ejecución-y-validación).

La salida v3 pasó el control de formato y la comprobación de novedad.
Si reaparecen fallos de forma, se valorará una restricción de estructura compatible con
el separador de pensamiento y el cierre. La gramática solo podría
garantizar forma. La calificación de desarrollo estudia utilidad,
novedad y naturalidad con Codex. Un resultado inválido conserva el último ranking y
el terminal correspondiente. El rechazo semántico de v3 activó la
propuesta acotada de una nueva operación con el mismo historial,
ranking, panel y parámetros. El titular autorizó esa única
regeneración para Q2. El importador exige el rechazo semántico de
Codex tras una ejecución y liberación conformes. El fallo
de infraestructura sigue sujeto a las guardas y a cero reintentos.

## Continuación supervisada de Q2

La operación `90dab022-fb68-4425-99f1-f87323e9fed0`, plan
`72561fffc498dca31727255a45e1cfb52b1dd0e8770ea6da7c31660c33800c5a`,
mantiene la identidad de la sesión en un almacén independiente. El
preflight verificó 33 archivos. Se cotejaron 205 archivos del expediente
de origen y los 215 archivos del inventario histórico previo. La
continuación conserva E0, Q1, su respuesta y E1, los 1.671 resultados,
la reserva de 50, el Top-10 y los JPEG I1, I2 e I4–I10 con sus hashes.
Las rejillas y el tensor visual `[10160, 1176]` coinciden con el
paquete anterior. La ocupación real de CLIP para E1 es de 118
posiciones dentro del contexto de 300. La preparación registró cero
lanzamientos, generaciones, descargas y repeticiones de etapas
acreditadas.
[Plan v3](../.runtime/mvp-general-development/mapillary-q2-concise-20261130/authorization-q2.pending.json) ·
[Preflight](../.runtime/mvp-general-development/mapillary-q2-concise-20261130/expanded/operations/90dab022-fb68-4425-99f1-f87323e9fed0/preflight.json).

La autorización v3 cubrió un único lanzamiento DQ-Pilot de Q2.
Su postflight confirmó liberación de recursos. La pregunta cumplió
la forma y quiso averiguar el aspecto de la entrada, un dato nuevo.
Presuponía una calle identificable como la más ancha y visibilidad
de la entrada desde ella. Codex rechazó ese anclaje tras revisar la
descripción, el historial y los nueve JPEG. La API y SSE conservaron
el Top-10 de E1 en `INVALID_QUESTION`. La regeneración aprobada
en el plan `e49a3699f587` conserva la trayectoria y el terminal
anterior y cambia únicamente la instrucción de anclaje.
[Resultado v3](../.runtime/mvp-general-development/mapillary-q2-concise-20261130/q2-functional-report.json) ·
[Plan v4](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/authorization-q2.pending.json).

La regeneración v4 publicó «¿Cómo describirías la intersección de las
calles en esta zona?». Codex verificó que el referente son las calles
descritas previamente y que su configuración de encuentro seguía
abierta. La API y SSE publicaron la misma interrogativa literal con el
Top-10 de E1 intacto. El testigo respondió que los accesos estrechos
desembocan de forma irregular, que algunos tienen arcos y que el
espacio carece de un cruce convencional de cuatro calles.
[Resultado v4](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q2-functional-report.json) ·
[Respuesta registrada](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q2-answer.receipt.json).

Qwen E2 y CrossText2Loc terminaron tras la respuesta a Q2. El ranking
conserva 1.671 puntuaciones y reserva Top-50. El selector necesitó
restituir el archivo de bloqueo omitido en la copia de la caché. Se
conservó el terminal del primer selector, y la selección posterior
entregó nueve fotos de Mapillary sin repetir E2 ni CrossText2Loc.

La regeneración autorizada de Q3, plan `3e12da89808f`, produjo
literalmente la Q1 ya respondida. La decisión nativa `question:redundant`
impidió la publicación. El postflight acreditó retiro del cgroup y
liberación de StageLease con cero procesos CUDA. La sesión mantiene
`INVALID_QUESTION` y el Top-10 de E2 coincide en API, SSE, lista y
MapLibre. Quedan pendientes Q3, E3, la última búsqueda CT2L y el
refinamiento hasta el Top-10 final.
[Q3 v3](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q3-functional-report.json) ·
[Q3 v4](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/q3-regeneration-functional-report.json) ·
[Verificación en Chromium](../.runtime/mvp-general-development/mapillary-q2-anchored-20261130/browser-e2-retained.json).

La medición CPU de F5.3 hasta E2 dio 1.593 tokens. Bajo el máximo
existente de 2.139 posiciones, quedan 546 tokens disponibles para
salida con esa entrada. E3 requerirá su propio recuento y sello. El
cambio de límite de salida debe conservar el tope de caché y el
decodificador independiente verificado. El verificador OSM y VLM
conservan sus criterios de admisión de evidencias.

### Ensayo de exclusión literal de Q3

Se preparó una copia privada del runtime DQ56 v4. El procesador
`ExactQuestionRepetition` usa el vocabulario ByteLevel original
y el flujo de tokens CPU del streamer que ya requiere Transformers.
Enmascara con menos infinito los tokens que completarían una
interrogativa del historial dentro de `<question>`. Aplica el mismo
criterio a la pregunta principal y a las aclaraciones. Solo equipara
espacios ASCII consecutivos. EOS 151645 y 151643, la parada
`</question>`, el formato y el validador local conservan su tratamiento.
El mecanismo permite continuaciones sobre un referente conocido,
incluidas propiedades nuevas, y opera sobre la salida generada.
[Procesador](../scripts/dq_exact_question_repetition.py) ·
[Integración optativa](../scripts/dialogue_dq_exact_question_repetition.patch).

La reproducción de los 123 tokens archivados con Transformers 5.9.0
detectó la copia en el paso 121, ID 26055 `?</`. Q1 y Q2 tokenizadas
como cadenas aisladas usan 17 tokens cada una y cierran con ID 30
`?`. Se verificó el contexto real y una segmentación alternativa,
el cierre, ambos EOS, aclaraciones, una pregunta diferente sobre el
mismo edificio y el validador local. La prueba usó tensores de
logits FP32 y BF16 y una operación sintética de SDPA en CPU. CUDA
estaba oculta. La inicialización del procesador tardó 47,9 ms y
los callbacks del replay BF16, 5,7 ms en total. Estas medidas de CPU
aíslan el código de la restricción.
[Replay offline](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/decoder-offline.json).

El plan autorizado `9ce7646994c1` reutilizó E2, la plantilla v4,
3.372 tokens de entrada, nueve JPEG y el mismo orden y parámetros
multimodales. DQ-Pilot registró efectivamente NVIDIA GB10, BF16 y
SDPA en la operación supervisada. Hubo un lanzamiento, un paso
enmascarado y cero reintentos. La salida de 126 tokens tardó 19,043 s,
con 6,730 s hasta el primer token y 760.561.152 B de pico CUDA
asignado, igual al pico archivado de Q3 v4. La diferencia de 0,117 s
frente a v4 incluye tres tokens adicionales y variabilidad de la
operación. El postflight acreditó retirada del cgroup, ausencia de
procesos CUDA y liberación de StageLease.
[Plan y controles](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/q3-authorization.pending.json) ·
[Recibo final](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/q3-functional-report.json).

La salida literal fue «¿Qué tipo de edificio destaca por su diseño o
material en esta zona peatonal?». Pasó el validador local. Codex
rechazó su novedad y utilidad discriminativa porque «peatonal» ya
estaba en E0 y la solicitud repite la propiedad respondida en Q1 y
consolidada en E1. Q2 y E2 aportan la disposición de los accesos, sin
cambiar el referente. La auditoría se resolvió con la descripción y
los turnos persistidos. La sesión quedó `INVALID_QUESTION` con dos
respuestas. API, SSE y Chromium conservaron el Top-10 E2 en orden y
las diez celdas MapLibre. Quedan pendientes Q3 válida, respuesta
sintética, E3, CT2L y refinamiento final. El resultado ilustra la
diferencia entre exclusión literal y revisión semántica. El runtime
ordinario y el factorial conservan la admisión local compartida.
[Revisión dirigida](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/expanded/operations/1b79e96a-6b50-4ae3-a306-d443e170354d/question-review.json) ·
[Chromium](../.runtime/mvp-general-development/mapillary-q3-exact-repeat-20261201/browser-e2-retained.json).

### Historial compacto y admisión de Q3

Se cotejaron los tres paquetes de la sesión del 26 de noviembre.
Preguntaron por los edificios, la distribución de las calles y la
presencia y distribución de árboles, respectivamente. Los dos últimos
paquetes consumieron 3.399 y 3.284 tokens. El formato previo y v4
usaron greedy, un haz, penalización 1,05, máximo 1.024 tokens,
EOS 151645 y 151643, padding 151643 y la parada al cierre. El panel
mantiene la tarea visual, las fotos por puesto y después el contexto
textual. El rechazo inicial de Q2 coincidió con 2.008 caracteres de
instrucciones y la petición de opciones. La Q2 v4 válida usó 781
caracteres de sistema. Como también variaban panel e historial entre
sesiones, el archivo por sí solo no aísla un efecto de longitud.

En las Q3 repetitivas se volvió a destacar la fachada ornamental en
la salida privada. E0 ya enumeraba ladrillo y balcones y E1 añadió
el edificio rojizo con ornamentos de piedra. El contexto v4
presentaba la pregunta de diseño y materiales como interrogativa
literal, seguida de la respuesta y de la traducción acumulada que
volvía a mencionar el edificio. Eso ofrece una explicación plausible
del anclaje de la generación a ese contraste. Q2 ya había cubierto
los accesos a la zona. La identidad de la propiedad solicitada
explica el rechazo de la paráfrasis aunque cambie la última palabra.

La versión de desarrollo v5 conserva el sistema v4 y sustituye
solo el bloque textual final. Proyecta la observación original y
las respuestas como literales, marca cada consulta ya hecha y
señala incertidumbres explícitas como «no lo sé». Pide un dato
pendiente sin enumerar preguntas, categorías o hechos nuevos.
El historial completo y E2 en inglés se conservan en el paquete.
No se añaden datos del panel, rankings ni GT al historial del
testigo. El bloque pasó de 1.899 a 1.177 caracteres y la entrada
multimodal de 3.372 a 3.250 tokens. El veto literal sigue activo.

El validador conserva la detección de repeticiones normalizadas.
En v5 también equipara «qué clase» y «qué tipo» y puede ignorar
un adjetivo de la referencia deíctica final cuando lo declara
explícitamente la localización inicial del testigo y el referente
es único en esa observación. Conserva el resto de la interrogativa.
El replay rechazó la paráfrasis archivada, aceptó una pregunta por
otra propiedad del mismo edificio y dejó el modificador no
confirmado para revisión semántica. Las paráfrasis más amplias, las
presuposiciones y la utilidad del dato siguen requiriendo juicio.
El mecanismo no bloquea temas ni decide el cierre voluntario.
[Código del contexto](../src/tfg_phase0/dq_iterative_context.py) ·
[Parche del runtime](../scripts/dialogue_dq_compact_observer_history.patch) ·
[Cotejo offline](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/novelty-offline.json).

La operación `9e54a07a-0ff8-47a6-a487-1c597370d925`, plan
`0e5f5c44960b`, produjo en NVIDIA GB10 «¿Qué tipo de árboles se
pueden ver en la zona peatonal?». Generó 105 tokens en 16,407 s,
con primer token a 5,966 s, pico CUDA asignado de 737.171.968 B y
cero pasos enmascarados. La pregunta aporta un detalle nuevo.
Codex admitió el literal porque apunta al entorno descrito y
permite responder que el arbolado no se ve con claridad. La
existencia de árboles seguía sin confirmar. La salida nativa, el
postflight conforme y StageLease quedan archivados.

La respuesta se registró en el contrato ordinario con procedencia
sintética de desarrollo. Codex usó solo la observación y los
turnos del testigo y respondió «Veo muy poca vegetación. No puedo
confirmar si hay árboles ni decir de qué tipo son.» No se atribuye
a un observador humano ni a una evaluación científica independiente.
La versión v5 se probó en un runtime privado. Para promoverla,
frontend y factorial deberán fijar los mismos hashes de
proyección, decodificación y validación. La auditoría dirigida
sigue siendo un instrumento de desarrollo.
[Plan](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/q3-authorization.pending.json) ·
[Auditoría](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/expanded/operations/9e54a07a-0ff8-47a6-a487-1c597370d925/question-review.json) ·
[Procedencia de la respuesta](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/q3-observer-provenance.json).

Qwen admitió la respuesta en E3 y CT2L completó las 1.671
puntuaciones y la reserva Top-50. El refinamiento quedó detenido
en F5.3. CUDA alcanzó el primer token y rechazó la terminación de
la salida. CPU restringida tuvo su autorización propia y sufrió
el vencimiento de 360 s heredado de E0 frente a los 480 s del
watchdog F5.3. Ambos workers liberaron los recursos. La API y
Chromium presentaron el Top-10 CT2L de E3 con diez celdas.
No se publicó un ranking final con OSM y VLM.
[Recibo del cierre funcional](../.runtime/mvp-general-development/mapillary-q3-cpu-close-20261201/final-functional-report.json).

La selección de v5 para Q3 quedó preparada en el puerto ordinario
compartido por frontend y factorial. La prueba offline conserva
las proyecciones de Q1 y Q2, las continuaciones explícitas y el
veto literal secuencial. El diagnóstico de F5.3 y el alcance de
la continuación de E3 están en el informe consolidado.
[Estado, integración y pruebas](F53_E3_REFINEMENT_CLOSURE.md#historial-compacto-y-vetos).

## Inventario previo a la limpieza principal

| Alternativa | Retirada propuesta y dependencias | Evidencia que se conserva |
|---|---|---|
| Corpus cerrado y Plaza de la Villa | `src/tfg_phase0/closed_commons.py`, `scripts/audit_closed_commons_port.py`, `scripts/extend_public_commons_corpus.py` y material ejecutable de `.runtime/mvp-general-development/piloto-publico-plaza-20261130/`. Revisar referencias a manifiestos y retención de binarios privados antes de borrar. La ruta de producción ya exige Mapillary en selección, validación y publicación. | Auditoría, manifiestos, hashes, procedencia y decisión de descarte. Conservar material del testigo autorizado cuando su expediente científico lo requiera. |
| Commons en pilotos fotográficos anteriores | `src/tfg_phase0/commons_provider.py`, `src/tfg_phase0/commons_inventory.py`, `scripts/*h26_h37_commons*.py`, `config/h26_h37_commons_*_authorization.request.json`, `tests/test_commons_provider.py`, `tests/test_commons_inventory.py` y `tests/fixtures/commons_api_record.json`. Referencias acotadas a los pilotos y sus pruebas. Los clientes HTTP, Pillow, la validación geométrica, la exclusión fotográfica y la caché son compartidos. | Metodología, permisos, atribución, manifiestos y resultados históricos. La decisión permite usar fuentes públicas autorizadas en el expediente independiente del observador. |
| Abstención semántica | `config/dialogue_abstention_pilot.json`, `tests/browser_dialogue_abstention_app.py`, `tests/test_dialogue_abstention.py` y los casos exclusivos de `tests/test_dialogue_compact_abstention.py`. Retirar `scripts/dialogue_flexible_abstention.patch`, `scripts/dialogue_compact_abstention.patch` y `src/tfg_phase0/dq_flexible_abstention.py` cuando un runtime ordinario limpio deje de cargar el módulo de terminación histórico. `run_mvp_dialogue_host.sh` conserva la preparación de la copia histórica. Separar previamente la comprobación de parada al cierre, que sigue activa. | Decisión, contratos archivados y recibos del piloto. Se mantienen los terminales históricos en disco para auditoría. |
| Agrupado y Flexible original | Retirar los lanzadores de Batch, `research/dq_pilot_development_batch.py`, ramas `is_batch` y `grouped_messages`, los perfiles multivista de investigación y los lanzadores del iterativo original durante la migración física. El archivo `research/dq_pilot_e1_multivisual.py` contiene también `request_image_layout` y `adaptive_messages`, utilizados por `B_adaptive`. El antiguo paquete cartográfico contiene utilidades compartidas de ranking y consulta que deben separarse de sus lanzadores. | Prompts, resultados y trazas de las alternativas estudiadas. [Comparación Flexible–Batch](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md) · [Informe técnico](DIALOGUEVPR_TECHNICAL_REPORT.md). |

La limpieza requiere cotejar los imports, los planes sellados y sus
dependencias antes y después de separar el runtime. Se han retirado
las ramas ordinarias del API, el selector y los controles del frontend.
Los archivos del inventario siguen disponibles para contrastar sus
referencias y acreditar conservación antes de una eliminación.

El inventario físico de Commons incluye
`scripts/acquire_h26_h37_commons_metadata.py`,
`scripts/acquire_h26_h37_commons_pilot.py`,
`scripts/plan_h26_h37_commons_pilot.py`,
`scripts/review_h26_h37_commons_metadata.py`,
`scripts/run_h26_h37_commons_semantic_8b.py` y
`schemas/commons_image_metadata.schema.json`. Conservar el schema
mientras se use para leer manifiestos archivados. Los dos
`config/h26_h37_commons_*_authorization.request.json` conservan la
trazabilidad de los pilotos. En la copia histórica DQ56, revisar
`research/dq_pilot_development_batch.py`,
`research/dq_pilot_e1_multivisual.py` y
`research/dq_pilot_gb10_runtime_v1.py` en la limpieza. El primero
también lo importa el stopper. El segundo y el tercero contienen
funciones activas del modo Flexible y requieren separar utilidades
antes de retirar sus ramas históricas. Los puntos de entrada históricos
de esa copia incluyen `scripts/audit_dq_multivisual_10x4.py`,
`scripts/prepare_dq_multivisual_profiles.py`,
`scripts/run_dq_e1_multivisual.py`,
`scripts/simulate_dq_pilot12_iterative_cpu.py` y
`scripts/simulate_dq_pilot23_iterative_cpu.py` junto a
`research/dq_pilot_iterative_controller_v1.py`. La revisión de referencias
debe conservar los contratos usados por los recibos y el checkout que
permite reproducir cada operación. Mantener
`src/tfg_phase0/dq_iterative_context.py`, que monta el historial
vigente, y `src/tfg_phase0/visual_quality_gate.py`, que sirve al
refinamiento visual.
