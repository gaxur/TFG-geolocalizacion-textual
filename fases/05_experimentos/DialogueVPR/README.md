# Experimentos de DialogueVPR

## 1. Objetivo

Medir si las preguntas sobre el entorno aportan información nueva y mejoran la recuperación sin revelar la identidad de los candidatos.

## 2. Funcionalidad

Distinguir generación propia, selección controlada, respaldo, rechazo y abstención. Registrar el origen incluso si la respuesta siguiente produce el mismo ranking.

## 3. Modelo, versión y procedencia

La revisión de desarrollo aplica `dq-preselected-target-v2`. Las series DQ-DEV y las primeras transferencias de DQ-Pilot conservan las políticas con las que se ejecutaron.

## 4. Características técnicas

La unidad de observación es una ronda de una escena. Los intentos sucesivos de una misma pregunta forman parte de esa ronda.

## 5. Arquitectura

El generador recibe el panel interno. El revisor contrasta la pregunta. El observador responde desde la evidencia privada permitida, sin el orden ni los identificadores del panel.

## 6. Fundamentos

Una pregunta puede ser gramatical y a la vez presuponer la existencia de un objeto invisible. El contraste separa observabilidad, novedad y resolución del referente.

### Alcance del referente y del recuento

La lectura histórica indicó tres atributos no reconocidos y un modificador espacial sin apoyo entre los cuatro probables falsos vetos. La gramática de desarrollo actual reconoce las dos formas nominales de material y color y el recuento con lugar. La relación neutral requiere que ambos referentes ya estén observados en la misma evidencia. Los cuatro pasan si se mantiene el objetivo al que respondían. Al recalcularlo, el recuento visible pierde la coincidencia porque el plan pide la forma de otro referente. Es una diferencia de planificación. Permitir cualquier objeto visible en ese turno rompería la selección previa. La utilidad ordena los objetivos y no sustituye al cotejo de legitimidad. Se mantienen los descartes semánticos aunque el interlocutor no haya visto la propuesta.

Los controles adicionales con farolas y columnas reprodujeron dos admisiones demasiado amplias. Un lugar conocido no garantiza que se vea entero. Los recuentos con localización requieren alcance visual explícito, y «alrededor» solo deja el área sin delimitar. Si el mismo punto de referencia tiene varias instancias o combina singular y plural, la pregunta relacional queda pendiente de desambiguación. Se mantienen las preguntas neutrales sobre dos referentes inequívocos, el material y el color observables y los rechazos por atributo inventado o ya resuelto.

En los nueve casos históricos pasan seis con el objetivo fijado tras acotar los recuentos, frente a siete antes. Pasan cuatro al volver a planificar, tres de ellos coinciden con los cuatro falsos vetos probables. La forma genérica de un edificio sigue exigiendo revisión del campo visible. No hay un veto universal sobre su geometría ni excepciones por ficha. El revisor local no se ha desplegado. Preservar el control prospectivo de legitimidad y la acreditación de las dos implementaciones antes de promoverlo.

[Pruebas del selector](../../../fases/04_integracion_ia/DialogueVPR/tests/test_dq_semantic_targets.py) · [Pruebas de alcance y recursos](../../../fases/05_experimentos/Rendimiento/tests/test_development_resource_reserve.py) · [Lanzadores históricos](Archivo/tests/test_dq_visual_launchers.py)

## 7. Algoritmos y fórmulas

Calcular la tasa de autoría legítima dividiendo el número de preguntas propias admitidas por las rondas previstas. Una ronda bloqueada permanece en el denominador.

## 8. Implementación del TFG

El [generador y sus controles](../../04_integracion_ia/DialogueVPR/README.md) pertenecen a la fase 4. Esta guía conserva las condiciones de cada contraste.

### Referente y propiedad en el primer intento

En H31 Q1, DQ-Pilot conservó el referente que constaba en la descripción al preguntar por su color. El contraste con el mismo panel dio B en v9 frente a C en v8. La evidencia de Q1 es de componente. La validación por trayectoria requiere contabilizar separadamente intentos, preguntas mostradas y respuestas admitidas. Contraste del referente (evidencia local).

El contraste posterior separó Q1, Q2 y Q3 sobre tres estados reales archivados. La única admisión nativa de las cinco generaciones fue H27 Q3, en el segundo intento. H34 Q1 contenía una interrogativa B recuperable literalmente sin otra inferencia. H36 Q2 agotó sus dos intentos. Se conserva el máximo de dos generaciones en la sesión personal. [Resultados por ronda y fallo](../../../docs/EXPERIMENTS.md#2026-12-10--preguntas-de-dq-pilot-ancladas-a-observaciones-admitidas) · Cinco terminales enlazados con sus revisiones (evidencia local).

Los [módulos experimentales](research/) conservan los selectores de vistas, el contraste de referencias visuales y los contratos de sesión anteriores. En [configuración](config/) se preservan la política inactiva de D10.7 y tres documentos históricos bloqueados de DQ-Pilot 25. Las rutas que figuran en las peticiones antiguas forman parte del artefacto original. No habilitan ejecución. [Recuperación y comprobaciones](../../../docs/EXPERIMENTS.md#módulos-de-investigación-y-plantillas-recuperadas).

Para reproducir el contraste visual archivado de D10.9, `TFG_DQ_ARCHIVE` puede señalar el directorio de custodia que contiene `d109-questioner-pilot-v1` y `dq-dev55-a0-recovery-v1`. Sin esos expedientes se puede comprobar la importación sin consultar imágenes. No sustituir las evidencias del contraste.

## 9. Entradas y salidas

Conservar por turno el literal de la pregunta y la respuesta, los intentos descartados, la decisión del revisor y las huellas del estado previo y posterior.

## 10. Integración

Comparar las recuperaciones E0–E3 de la misma escena. El efecto de un refinador posterior requiere su propia comparación.

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo"></a>

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-utilidad-de-dialoguevpr-osm-y-vlm-en-desarrollo"></a>

### Utilidad de DialogueVPR, OSM y VLM en desarrollo

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-trayectorias-de-acreditación-del-4-de-diciembre"></a>

#### Trayectorias de acreditación del 4 de diciembre

Se compararon los rankings exhaustivos ya liberados con la misma galería de
1.671 celdas. La posición nominal procede de la cámara Mapillary vinculada
a la anotación de cada caso. Su precisión permanece desconocida. Las
distancias son haversine entre centros y la cámara. Recall y GeoRecall con
GT válido quedan sin estimación. Los indicadores nominales solo miden
sensibilidad al punto de cámara, con los cortes K=1, 5 y 10 y radios de 25,
50, 100 y 500 m fijados en la guía de evaluación. [Auditoría de referencias](../PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración) ·
Detalle H33 con puntuaciones de los refinamientos (evidencia local) ·
Detalle H29 (evidencia local) ·
Detalle H28 (evidencia local).

| Caso y ronda | Posición de la celda nominal | Distancia Top-1 | Distancia mínima Top-10 |
|---|---:|---:|---:|
| H33 E0 | 755 | 1.612,19 m | 303,47 m |
| H33 E1 | 998 | 303,47 m | 293,84 m |
| H33 E2 | 1.111 | 303,47 m | 293,84 m |
| H33 E3 | 713 | 680,81 m | 217,71 m |
| H29 E0 | 1.545 | 1.045,54 m | 564,45 m |
| H29 E1 | 1.304 | 1.045,54 m | 309,72 m |
| H29 E2 | 1.304 | 590,70 m | 557,64 m |
| H26 E0 | 1.353 | 2.105,24 m | 519,31 m |
| H26 E1 | 1.207 | 2.105,24 m | 519,31 m |
| H28 E0 | 950 | 1.644,15 m | 485,16 m |
| H28 E1 | 897 | 485,16 m | 485,16 m |

En H33, E0→E3 acercó el Top-1 en 931,39 m y el mejor resultado de los diez
en 85,76 m. E1–E2 fueron las únicas rondas con Top-1 a menos de 500 m.
En las cuatro rondas hubo al menos un candidato a 500 m en el Top-5 y el
Top-10. La celda nominal quedó fuera del Top-10 en las cuatro rondas y los
tres radios de hasta 100 m dieron cero aciertos nominales. En H29, E1
acercó el mejor del Top-10 y E2 perdió 247,92 m de esa ganancia. E2 acercó
el Top-1 en 454,83 m respecto de E0. La lectura de H29 concluye en E2.
En H26, la celda nominal ganó 146 posiciones. Las dos distancias
permanecieron iguales y el cierre conservó E1. En H28, la celda nominal
ganó 53 posiciones y el Top-1 de E1 alcanzó el mejor valor del Top-10
de E0. La distancia mínima entre los diez se mantuvo en 485,16 m.
En E1, los cortes de 1, 5 y 10 candidatos alcanzaron los 500 m. La
precisión de las cuatro cámaras sigue pendiente de verificación.
Análisis de H26 (evidencia local) ·
Análisis de H28 (evidencia local).

| Comparación | Jaccard@10 | Compartidos Top-50 | Promociones / degradaciones entre compartidos | Mediana de cambio absoluto de coseno |
|---|---:|---:|---:|---:|
| H33 E0→E1 | 0,429 | 28 | 13 / 13 | 0,01215 |
| H33 E1→E2 | 0,333 | 37 | 11 / 21 | 0,00492 |
| H33 E2→E3 | 0,053 | 20 | 8 / 11 | 0,00919 |
| H33 E0→E3 | 0,000 | 14 | 9 / 5 | 0,02387 |
| H29 E0→E1 | 0,429 | 28 | 16 / 9 | 0,01324 |
| H29 E1→E2 | 0,333 | 32 | 15 / 16 | 0,00779 |
| H26 E0→E1 | 0,818 | 38 | 17 / 16 | 0,00430 |
| H28 E0→E1 | 0,333 | 21 | 12 / 8 | 0,00843 |

En H33, Q1 aportó la fachada blanca, los balcones y los soportales con
columnas de piedra a la izquierda. Q2 introdujo un edificio distinto, de
ladrillo rojizo y a la derecha. Q3 añadió amplitud y losas de piedra clara
frente al observador. En H29, Q1 aportó fachada rojiza, numerosas ventanas
blancas y balcones. Q2 conservó la incertidumbre sobre árboles junto al
arco. Las dos generaciones de Q3 volvieron al tipo de edificio de Q1 y el
cierre conservó E2.

En H28, Q1 aportó la continuación de la calle a la derecha del
observador y los edificios de varias plantas de ese tramo. Q2 se detuvo
después de una referencia interna ambigua y una repetición de Q1. El
Top-10 técnico de E1 se publicó en 17 min 42 s de pared, con 8 min 59 s
de despachos medidos, 5 min 43 s en recuperaciones y 1 min 22 s en
revisiones. H26 y H28 terminaron antes de invocar F5.3, OSM o VLM.
Cierre H28 (evidencia local).

F5.3 registró cuatro cláusulas fuera de cobertura en H33. OSM dejó intacto
el orden de E3. VLM respaldó siete de dieciséis verificaciones con cuatro
vistas de GB10. Movió un candidato del noveno al octavo puesto, intercambió
dos posiciones y conservó el conjunto Top-10 y las distancias publicadas.
El coseno de CT2L se conserva y el crédito visual se registra por separado.
Acreditación de H33 (evidencia local).

El corte de 19 turnos contiene 13 literales distintos. Cinco respuestas
mantuvieron solo incertidumbre, cuatro combinaron un dato afirmativo con
una limitación y diez aportaron datos afirmativos sin reservas expresas.
Las repeticiones entre variantes comparten escena y testimonio. La
pregunta más repetida sobre el tipo de edificios de la plaza aparece cinco
veces y aportó el mismo conjunto de rasgos. Los mejores contrastes
concretaron objetos o zonas que podían distinguirse en las fotos y que
seguían abiertos en el historial. Las respuestas quedaron más limitadas
cuando el referente era demasiado amplio, se preguntaba por la posición
relativa de un elemento cuya presencia era incierta o el rasgo dependía
del momento. La revisión de H29 separó las erratas leves del rechazo por
redundancia. La misma errata apareció en H28. El flujo acotado ahora
detecta una repetición literal inequívoca antes de solicitar revisión.
La comparación conserva el referente y la propiedad y reconoce la errata
documentada «de edificos». Los dos terminales liberados se reprocesaron
localmente y activaron el veto con la misma identidad, antes de generar
una solicitud de revisión. Se conserva DQ-Pilot, una generación por intento y dos
intentos totales por ronda. Corte original de turnos (evidencia local).
Control con los terminales liberados (evidencia local).

H33 empleó 34 min 20 s entre el primer ranking E0 recuperado y la entrada
en OSM después de E3. El intervalo incluye las tres rondas, Qwen y CT2L
adicionales, revisiones y recuperaciones. Mide el coste observado del
tramo con diálogo en esa sesión. Las fases restantes y el desglose de
despachos constan en el [ROADMAP del 4 de diciembre](../../../docs/TFG_COMPLETION_ROADMAP.md#2026-12-04--acreditación-desde-checkpoints-y-perfil-cpu).

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-diseño-y-alcance"></a>

#### Diseño y alcance

Se aceptó el primer Top-10 integrado. El control de desarrollo fijó las
tres preguntas históricas, el mismo panel Q3 para el contraste del prompt,
un precedente OSM de contención y las dos primeras consultas de la cohorte
H26–H37 para reutilizar resultados visuales y cartográficos. Registró
un máximo de una generación DQ-Pilot GB10 y un lote visual GB10 de cuatro
vistas. El contraste histórico utiliza resultados preexistentes y carece
de referencias geográficas de acierto. Los controles de contrato y las
lecturas de fotos están identificados aparte de los lanzamientos reales.
Protocolo (evidencia local) ·
Resultados por fase (evidencia local).

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-preguntas-y-nuevo-contenido"></a>

#### Preguntas y nuevo contenido

| Pregunta de la trayectoria aceptada | Revisión de utilidad | Respuesta y efecto observado |
|---|---|---|
| ¿Qué tipo de superficie pavimentada se puede observar en el entorno? | El tipo de pavimento es una propiedad distinta de su presencia y es físicamente observable. | El titular mantuvo como inciertos tipo y material. Cambió el orden del Top-10, con dos entradas. |
| ¿Qué tipo de árboles se pueden ver en el entorno cercano? | El tipo podía distinguir vistas. La formulación incorporaba una premisa implícita de presencia fuera de lo confirmado por el observador. | El titular mantuvo como inciertas presencia y tipo. Cambió el orden del Top-10, con una entrada. |
| ¿Qué tipo de elementos arquitectónicos u ornamentales se pueden observar en el entorno? | La categoría es demasiado amplia para concentrar la respuesta en una diferencia verificable del panel. | La respuesta repitió la cruz ya descrita y añadió incertidumbre sobre otros elementos. Cambió el orden del Top-10, con tres entradas. |

La admisión histórica fue 3/3. Bajo el criterio candidato estricto de
utilidad, una pregunta fue útil, una tenía una premisa sin acreditar y
otra tuvo contraste limitado. Hubo un turno con repetición de un hecho
afirmativo y cero respuestas con hechos afirmativos nuevos. Las tres
añadieron información sobre la incertidumbre del observador. Los
movimientos de CT2L miden la sensibilidad del ranking a la descripción
actualizada.

El prompt candidato compara dos vistas en las que puedan distinguirse
valores de la misma propiedad. Conserva los literales del testigo, la
descripción acumulada y lo preguntado. Acota la pregunta a una propiedad
accesible desde la posición del testigo y admite que un referente conocido
sirva para preguntar por otra propiedad. Una vista donde el rasgo no se
distingue deja su estado abierto. El contraste interno permanece privado.
El control GB10 conservó las nueve imágenes y amplió la entrada de 2.758
a 2.908 tokens. DQ56 detuvo la operación tras el primer token por
`cgroup_memory_pressure`, con 8.287 µs de PSI local y 26.915 µs de PSI
global some. El despacho duró 69,39 s. Se verificó la liberación sin
admitir una salida parcial. La comparación de utilidad del prompt en
inferencia sigue pendiente. En el siguiente alcance conviene reducir el
contexto repetido del candidato con la misma vinculación al testimonio.
[Candidato](../../../src/tfg_phase0/dq_iterative_context.py) ·
Cierre del control (evidencia local).

La clasificación candidata distingue utilidad plena, defecto estilístico
menor, contraste limitado, redundancia, premisa, observabilidad, método
y cómputo. El control de recuperación extrae un solo tramo literal si
el único veto del proyector fue una aclaración no enlazada y la principal
sola vuelve a pasar el mismo proyector. Registra el hash del original y
los offsets, y exige una revisión semántica nueva. Esta ruta está
probada offline y queda fuera de la admisión operativa. No permite
recuperar terminales fallidos ni altera veredictos previos.
[Contrato candidato](../../../src/tfg_phase0/dq_question_admission.py).

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-f53-y-geometría-osm"></a>

#### F5.3 y geometría OSM

En el E3 integrado quedaron abiertas siete cláusulas. Dos afirman
pavimento, dos reiteran una cruz sobre pedestal y tres acotan
incertidumbres sobre pavimento, árboles y otros elementos. Había
descripciones físicas relevantes. El material y la presencia visual
no constituyen por sí solos relaciones OSM acreditadas entre geometrías.
«Delante» exige un marco del observador y la cruz descrita carece de
un referente cartográfico resuelto. El menú GB10 solo puede escoger
entre opciones fundamentadas. El fallback fue procedente.

La revisión detectó una divergencia en el validador general. Una
relación explícita situada bajo «no puedo confirmar si estoy dentro
de un parque» podía superar dicho validador. El adaptador geométrico
la dejaba neutra. La admisión ordinaria ahora rechaza afirmaciones
explícitas y negaciones proyectadas bajo una marca española de falta
de confirmación. Conserva los offsets de la infracción. La política
geométrica y de puntuación y el validador sellado del paquete Atlas
siguen vigentes.
[Control ordinario](../../../src/tfg_phase0/f53_unconfirmed_admission.py).

El control positivo archivado de contención tenía 12 soportes de 50
y 38 casos sin objeto OSM coincidente. Se reconstruyeron 12 puntos
testigo en la intersección entre la celda y la geometría OSM en
EPSG:25830. Hay celdas admisibles cuyo centro queda fuera de la
geometría. La evidencia es de posición posible del observador. Con el
scoring positivo archivado entró una celda al Top-10 con un testigo
verificado, sin alterar los 50 IDs ni los cosenos. La falta de
coincidencia permaneció indeterminada. Se distingue de una
contradicción por restricciones inequívocas y disjuntas, de una
geometría insuficiente y de una relación sin orientación comparable.
El control estructurado independiente archivado trabajaba con Top-100.
H26 emitió abstención y H27 registró una coincidencia nominal
específica. Sus veredictos conservan el alcance de ese piloto.

La condición de cobertura completa de F5.3 puede bloquear una relación
cartográfica bien formada cuando otra frase es visual o incierta. La
modificación candidata consiste en cerrar segmentos independientes
sin cambiar sus offsets y puntuar solo una relación afirmativa con
referente, predicado y polaridad verificados en el testimonio completo.
Las correferencias, correcciones y dudas abiertas sobre ese mismo
referente bloquean la admisión parcial. Requiere controles positivos y
negativos adicionales antes de habilitarla.
Testigos y cambios de ranking (evidencia local).

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-vlm-y-complementariedad"></a>

#### VLM y complementariedad

El consumidor ordinario daba prioridad a presencia y texto visible.
El candidato de material usa una mención con enlace literal,
proposición afirmativa y traducción activa equivalente. Sustituye la
presencia del mismo referente por su atributo específico, evitando dos
créditos visuales por la misma pista. Se controló con más de una clase
de entidad, negación y materiales de una entidad distinta. Relaciones
egocéntricas requieren orientación comparable. La cobertura de
cantidades, colores, formas y relaciones entre objetos necesita un
cotejo propio antes de ampliar el conjunto operativo de claims.
[Candidato de material](../../../src/tfg_phase0/visual_claims_material_candidate.py).

El control real de Qwen3-VL-8B GB10 usó el nuevo claim «cruz de piedra»
y las mismas cuatro fotos del control de presencia. Tres pasaron
calidad y las tres devolvieron `unverifiable`. El descarte restante
procedió del gate de calidad. La secuencia mantuvo la reserva y
el orden exacto. DQ56 registró 52 muestras conformes y cgroup
retirado. El lote duró 76,87 s hasta liberación y preservó la política
congelada. El resultado acredita abstención ante cobertura insuficiente
del atributo.
Recibo visual (evidencia local).

El replay H26–H27 comprobó la identidad de 549 y 712 tareas físicas,
la proyección de sus veredictos reales y el orden exacto de la variante
Top-50 con β = 0,1 y λ = 0. Hubo 12 promociones y 13 degradaciones en
H26, y 17 y 14 en H27. El conjunto Top-10 de cada consulta se conservó.
H26 cambió el primer puesto. Su evidencia contiene balcones y colores
de fachada. La foto permite distinguir barandillas oscuras y fachadas
de tonos rosados y claros. El uso residencial queda fuera de lo que
se puede confirmar visualmente. Dos tareas se revisaron sin leer su
veredicto de modelo. En H26 coincidió la abstención. En H27 «cartel del
bar de color azul» fue admitido por el modelo donde la foto muestra
un comercio con letras azules y una señal circular azul y el bar no
es identificable. Es un falso apoyo en este control de foto, con una
muestra de dos tareas. El ranking archivado queda conservado.
Replay de veredictos (evidencia local).

Se compararon los referentes nominales H26–H27 con identidad de
candidato. H27 tiene una coincidencia OSM de Sportium sin veredicto
visual positivo en esa celda y una foto que muestra el nombre en rojo
en otra celda sin coincidencia OSM. H26 tiene dos apoyos visuales
archivados para La Concha sin coincidencia local en OSM; el nombre
no se confirmó en la inspección de dichas fotos. No hubo
corroboraciones coincidentes de la misma entidad y celda en este
corte. Los controles de contrato cubren corroboración, discrepancia,
soporte de una fuente y evidencia insuficiente. Una discrepancia real
debe fijar además la misma propiedad, marco y época. La falta de
etiqueta, foto o cobertura conserva neutralidad. Se mantienen los
recibos de ambas fuentes y el deduplicador de puntuación existente.
La coincidencia nominal exploratoria H26–H27 carece de fusión activa.
Correspondencia de referentes (evidencia local).

La reserva de puntuación es Top-50. En la trayectoria ordinaria la
adquisición de vistas nuevas se inicia sobre el Top-10 y la política
visual conserva el presupuesto acreditado de vistas. Una candidata
para mejorar cobertura evaluaría el inventario existente de toda la
reserva, con los mismos filtros y presupuesto, registrando qué celdas
fuera del Top-10 aportan vistas geométricamente verificables. El
control frente a una categoría común deberá exigir apoyo específico
o contraste observado entre fotos comparables antes de admitir una
promoción en el piloto de la nueva política. El gate candidato de apoyo
genérico neutraliza un ajuste si todos sus claims con soporte son
genéricos. En sombra conservó el orden de H26 y H27 porque sus ajustes
tenían al menos un claim marcado como distintivo. Una marca distintiva
por sí sola no acredita el referente, como ilustra el falso apoyo de
la foto de H27.
[Gate candidato](../../../src/tfg_phase0/dialogue_visual_candidate_policy.py) ·
Reconstrucción en sombra (evidencia local).

<a id="04-integracion-ia-dialoguevpr_utilidad_desarrollo-latencia-y-acreditación"></a>

#### Latencia y acreditación

Los controles conservan los perfiles computacionales acordados. El
VLM reutilizó la selección de cuatro fotos y tres veces las
características del encoder para los veredictos posteriores al gate.
La comprobación de pesos tardó 7,97 s; el mapeo, 0,39 s. El replay
factorial vuelve a confirmar y reutilizar las identidades físicas sin
cargar modelos. Se mantienen las ventanas pasivas de 60 s porque
los expedientes disponibles no acreditan un único intervalo continuo
entre etapas bajo las mismas condiciones de preflight. Una prueba
en sombra puede enlazar las muestras del supervisor, el estado del
lease y los tiempos de transición. Debe cuantificar los huecos antes
de proponer reemplazar una ventana.

La primera trayectoria aceptada, este control de componente y los
replays no cuentan como las tres trayectorias completas. La siguiente
acreditación combina un arranque en frío y dos consecutivos por la
ruta híbrida de desarrollo, con preguntas literalmente coincidentes
o respuestas humanas nuevas. Sigue pendiente conectar esa ruta al
inicio interactivo ordinario. La validación en vivo de 8080, Atlas y la
evaluación definitiva siguen el orden del ROADMAP. H38–H61, Centro E0
y las descripciones definitivas se mantuvieron reservados.

## 11. Configuración

La terna del [piloto](PILOTO_HIBRIDO_GB10_PUNTO_4.md) requiere nueve actualizaciones nativas tras respuesta. La ampliación hasta doce diálogos depende de admitir la terna completa.

## 12. Dependencias

Verificar la elegibilidad de las fotografías, la cobertura de vistas, las exclusiones y la independencia del expediente de observación antes de emitir la primera pregunta.

## 13. Dispositivo y justificación

El piloto de DQ-Pilot se califica en GB10. La revisión CPU y los controles retrospectivos se contabilizan aparte.

### Pilotos de transferencia de DQ-Pilot

Los pilotos 8 a 10 documentan descarga, ARM64 y carga BF16 SDPA con liberación y cero inferencias en la prueba de carga. El piloto 41 compara el texto histórico y el 42 registra memoria del host y vigilancia. El expediente cancelado 4871bc5c conserva su desenlace. La prueba E0 usa la imagen fijada y el tokenizador de aquella serie.

Serie íntegra en el [archivo de referencia](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas), ruta `fases/05_experimentos/DialogueVPR/Pilotos_DQPilot/README.md`.

<a id="docs-dq_dev60_h27_a0_r0_execution_result"></a>`Generadores_visuales`, línea 3 · `docs-dq_dev60_h27_a0_r0_execution_result`.

<a id="docs-dq_pilot21_gpu_resident_phase_b_result-monitor-continuo-y-residencia"></a>`Pilotos_DQPilot`, línea 3922 · `docs-dq_pilot21_gpu_resident_phase_b_result-monitor-continuo-y-residencia`.

<a id="docs-dq_pilot41_qwen_historical_comparison"></a>`Pilotos_DQPilot`, línea 8252 · `docs-dq_pilot41_qwen_historical_comparison`.

<a id="docs-dq_pilot42_gb10_host_memory"></a>`Pilotos_DQPilot`, línea 8440 · `docs-dq_pilot42_gb10_host_memory`.

## 14. Optimizaciones

Medir la utilidad de la selección previa de objetivo junto con sus costes en intentos y redacciones propias. No eliminar del recuento un turno que agotó el presupuesto.

## 15. Problemas encontrados

### Contraste de oclusiones y referentes

13 de diciembre de 2026. Se conserva `dq-preselected-target-v2`. Se cotejaron dos versiones del filtro de objetivos empaquetado, en contenedores sin red con código de lectura, límites y entrada barajada sin etiquetas. Agentes de IA con contextos separados y sin información de resultados propusieron casos sintéticos y dictámenes. Se resolvieron los nombres con el vocabulario canónico, incluida la equivalencia estatua–escultura. Las etiquetas del lote de visibilidad se refieren a lo visible. Para admisión, los seis atributos ya revelados se cuentan como redundancias y los otros seis como no observables. Se registran por separado.

| Lote | Casos | Admisiones indebidas antes y después | Vetos de preguntas legítimas antes y después |
|---|---:|---:|---:|
| Redacciones libres con calificadores y perífrasis | 12 | 0 → 0 | 6 → 6 |
| Preguntas directas | 16 | 2 → 0 | 4 → 4 |
| Visibilidad o valor ya contestado | 12 | 7 → 0 | 0 → 0 |
| Referente y número | 16 | 2 → 0 | 0 → 0 |

El filtro corrigió oclusiones pronominales, vistas bloqueadas, atribuciones elípticas y referentes distribuidos o repetidos. En el conjunto reconstruido admite 12 de 22 legítimas y rechaza las 34 inadmisibles. Los diez vetos reflejan límites de reconocimiento del referente y la forma interrogativa. Conservar las salidas iniciales y los desacuerdos. Se utilizaron los lotes para depurar, de modo que sirven para regresión. Falta validación prospectiva de la cadena completa con preguntas propias, contexto acumulativo y respuestas reales de desarrollo. Ningún ejemplo cuenta para el objetivo 18/36 del piloto ampliado.

## 16. Soluciones

### Contraste de los nueve vetos

13 de diciembre. Revisión retrospectiva, seleccionada solo entre rechazos. Los textos, respuestas y órdenes de las vistas coinciden con los paquetes de cada turno. Hay 46 posiciones, 33 JPEG distintos, siete rondas y nueve generaciones con liberación. Las nueve terminaron en C por `question_structure` con `grounded_options_or_neutral`. Ocho llevaban `unverified_attribute` y la relación de bancos con camino, `unsupported_modifier`. El dictamen procede del filtro estructural. No se atribuye al modelo visual una valoración que no consta.

| Lectura | Resultado y alcance |
|---|---|
| Titular | Seis sí, dos no, una duda. Cinco altas, dos medias y dos bajas. Justificaciones humanas vacías. |
| Astra, IA | Seis sí semánticos, uno condicionado a que el intento anterior fuera interno, y tres no. Conocía las categorías humanas y datos agregados. Fijación local antes del cruce por código. Coincidencia de admisión en 7/8 casos binarios. La utilidad se valora aparte. |
| Lectura técnica anterior | Siete posibles falsos vetos y dos descartes. Sigue íntegra. La reproducción del filtro (evidencia local) admite siete al fijar el objetivo histórico y cuatro al volver a elegir el objetivo. Cambiar de referente no deslegitima automáticamente la pregunta anterior. |
| Aplicación al turno | Cuatro falsos vetos probables por acuerdo y novedad. Material de edificios en su primer intento, color de edificio, relación bancos–camino y número de bancos visibles. Dos descartes por alcance, forma inespecífica y arbustos sin límite. Dos por repetición del objetivo, material y número de bancos. Una duda sobre el color de los bancos. |

La admisión semántica condicional de la segunda pregunta de material se conserva tal cual. La [regla de historial](../../../src/tfg_phase0/dq_semantic_targets.py) impide insistir en la misma propiedad del mismo referente aun sin respuesta. El recuento de bancos totales añade un problema de visibilidad. El color de los bancos es preguntable, pero las cinco vistas no acreditan un contraste fiable. La ficha dudosa sigue fuera de los cuatro acuerdos positivos. La cromaticidad de una valla no se puede atribuir a los asientos.

**Riesgo prospectivo.** La misma pregunta de forma se publicó en otro C3 con un prefijo distinto. Mantener su registro B y contabilizar la discrepancia al revisar el alcance de «forma». No trasladar el juicio a otro turno automáticamente. Conservar v2 sin listas de excepciones por código. La selección de vetos no permite medir sensibilidad ni falsas admisiones. No se acreditan nuevas preguntas propias ni se cambia el histórico del piloto.

## 17. Experimentos

### Criterio de interpretación · desarrollo exterior

**Piloto formal de desarrollo en 1/3.** Centro-placa conserva su admisión. Los problemas de redundancia y atribución de las otras escenas se conservan. Se requieren dos expedientes nuevos, independientes y sin sellar, con tres preguntas válidas cada uno y nueve actualizaciones nativas Qwen–CT2L en la terna. Solo tras superar el [protocolo del piloto](PILOTO_HIBRIDO_GB10_PUNTO_4.md) y obtener permisos válidos se pueden añadir los nueve reservados para llegar a doce diálogos y 36 preguntas, seis escenas por zona.

El control repetido C3 con apoyo semántico desde el primer intento terminó cuatro generaciones en GB10. Una redacción se rechazó, tres propias se publicaron, dos respuestas fueron informativas y una fue abstención. Cero selecciones controladas, respaldos o fallos de recursos en ese recorrido. Los dos vetos retrospectivos por equivalencia de la pareja anterior y los seis bloqueos físicos del corte de las 14 h se conservan. La [tabla de seis series](../../../docs/TFG_COMPLETION_ROADMAP.md#2026-12-13--disponibilidad-física-de-dq-y-paso-a-acreditación) da 26/54 (48,15 %) de forma descriptiva, mezclando perfiles y escenas repetidas. La meta prospectiva es al menos la mitad de rondas previstas con redacción propia legítima, con o sin apoyo semántico.

En la primera selección se estudiaron un paseo con jardín en Centro y un paso arbolado en Retiro. El jardín se apartó ante la posibilidad de una serie común. La [propuesta vigente](../../../docs/INTERVENCIONES_ACREDITACION.md) conserva Retiro y sustituye Centro por otra escena exterior. Se cotejaron catálogo, bytes, contexto peatonal, identificadores y recortes contra los antecedentes de desarrollo. Falta ratificar independencia, posición de cámara y relato por un testigo independiente y admitir la exclusión sucesora en ambos controladores. El titular ya confirmó las nueve decisiones categóricas. El [contraste](#contraste-de-los-nueve-vetos) conserva la ausencia de justificaciones humanas.

Las series DQ-DEV de H26 y H27 distinguen preparación, recuperación del ranking y ensayo aceptado. Las pruebas de CPU, generadores alternativos, logits y preguntas de presencia son antecedentes. La condición de ejecución de DQ-Pilot es GB10. Para reproducir los experimentos aislados se conservan los adaptadores históricos de preguntas, las herramientas de [análisis](Analisis/) y las [pruebas trasladadas](Archivo/tests/).

[Implementación y reproducción](../../04_integracion_ia/DialogueVPR/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

<a id="docs-dq_cierre_flexible"></a>

<a id="docs-dq_cierre_flexible-cierre-de-dialoguevpr-flexible-con-mapillary"></a>

### Cierre de DialogueVPR Flexible con Mapillary

<a id="docs-dq_cierre_flexible-comparación-de-las-generaciones-archivadas"></a>

#### Comparación de las generaciones archivadas

La sesión sintética del 26 de noviembre completó E0–E3 con tres
preguntas nativas publicadas. Q1 pidió el tipo y la disposición de los
edificios, Q2 pidió precisar la distribución de las salidas y Q3 pidió
la presencia y disposición de árboles. Q2 se solapó parcialmente con las
calles estrechas ya citadas. La actualización textual necesitó asistencia
en varias etapas. El recorrido acredita la viabilidad del formato y de
las tres rondas bajo supervisión. [Cierre histórico](README.md#hist-dq-e3-functional-closure) ·
Sesión archivada (evidencia local).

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
Q1 histórica (evidencia local) ·
Q2 histórica (evidencia local) ·
Q3 histórica (evidencia local) ·
Q2 rechazada (evidencia local).

<a id="docs-dq_cierre_flexible-generación-formato-y-revisión"></a>

#### Generación, formato y revisión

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
[Instrucción](../../../src/tfg_phase0/dq_iterative_context.py) ·
[Revisión y publicación](../../../backend/atlas_api/dialogue_sessions.py) ·
[Modos de ejecución](../../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-22-modos-de-ejecución-y-validación).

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

<a id="docs-dq_cierre_flexible-continuación-supervisada-de-q2"></a>

#### Continuación supervisada de Q2

La operación `ID_LOCAL`, plan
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
Plan v3 (evidencia local) ·
Preflight (evidencia local).

La autorización v3 cubrió un único lanzamiento DQ-Pilot de Q2.
Su postflight confirmó liberación de recursos. La pregunta cumplió
la forma y quiso averiguar el aspecto de la entrada, un dato nuevo.
Presuponía una calle identificable como la más ancha y visibilidad
de la entrada desde ella. Codex rechazó ese anclaje tras revisar la
descripción, el historial y los nueve JPEG. La API y SSE conservaron
el Top-10 de E1 en `INVALID_QUESTION`. La regeneración aprobada
en el plan `e49a3699f587` conserva la trayectoria y el terminal
anterior y cambia únicamente la instrucción de anclaje.
Resultado v3 (evidencia local) ·
Plan v4 (evidencia local).

La regeneración v4 publicó «¿Cómo describirías la intersección de las
calles en esta zona?». Codex verificó que el referente son las calles
descritas previamente y que su configuración de encuentro seguía
abierta. La API y SSE publicaron la misma interrogativa literal con el
Top-10 de E1 intacto. El testigo respondió que los accesos estrechos
desembocan de forma irregular, que algunos tienen arcos y que el
espacio carece de un cruce convencional de cuatro calles.
Resultado v4 (evidencia local) ·
Respuesta registrada (evidencia local).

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
Q3 v3 (evidencia local) ·
Q3 v4 (evidencia local) ·
Verificación en Chromium (evidencia local).

La medición CPU de F5.3 hasta E2 dio 1.593 tokens. Bajo el máximo
existente de 2.139 posiciones, quedan 546 tokens disponibles para
salida con esa entrada. E3 requerirá su propio recuento y sello. El
cambio de límite de salida debe conservar el tope de caché y el
decodificador independiente verificado. El verificador OSM y VLM
conservan sus criterios de admisión de evidencias.

<a id="docs-dq_cierre_flexible-ensayo-de-exclusión-literal-de-q3"></a>

##### Ensayo de exclusión literal de Q3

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
[Procesador](../../../scripts/dq_exact_question_repetition.py) ·
[Integración optativa](../../04_integracion_ia/DialogueVPR/parches/dialogue_dq_exact_question_repetition.patch).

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
Replay offline (evidencia local).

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
Plan y controles (evidencia local) ·
Recibo final (evidencia local).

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
Revisión dirigida (evidencia local) ·
Chromium (evidencia local).

<a id="docs-dq_cierre_flexible-historial-compacto-y-admisión-de-q3"></a>

##### Historial compacto y admisión de Q3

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
[Código del contexto](../../../src/tfg_phase0/dq_iterative_context.py) ·
[Parche del runtime](../../04_integracion_ia/Observador/parches/dialogue_dq_compact_observer_history.patch) ·
Cotejo offline (evidencia local).

La operación `ID_LOCAL`, plan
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
Plan (evidencia local) ·
Auditoría (evidencia local) ·
Procedencia de la respuesta (evidencia local).

Qwen admitió la respuesta en E3 y CT2L completó las 1.671
puntuaciones y la reserva Top-50. El refinamiento quedó detenido
en F5.3. CUDA alcanzó el primer token y rechazó la terminación de
la salida. CPU restringida tuvo su autorización propia y sufrió
el vencimiento de 360 s heredado de E0 frente a los 480 s del
watchdog F5.3. Ambos workers liberaron los recursos. La API y
Chromium presentaron el Top-10 CT2L de E3 con diez celdas.
No se publicó un ranking final con OSM y VLM.
Recibo del cierre funcional (evidencia local).

La selección de v5 para Q3 quedó preparada en el puerto ordinario
compartido por frontend y factorial. La prueba offline conserva
las proyecciones de Q1 y Q2, las continuaciones explícitas y el
veto literal secuencial. El diagnóstico de F5.3 y el alcance de
la continuación de E3 están en el informe consolidado.
[Estado, integración y pruebas](../Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-historial-compacto-y-vetos).

<a id="docs-dq_cierre_flexible-inventario-previo-a-la-limpieza-principal"></a>

#### Inventario previo a la limpieza principal

| Alternativa | Retirada propuesta y dependencias | Evidencia que se conserva |
|---|---|---|
| Corpus cerrado y Plaza de la Villa | El puerto de corpus cerrado, el auditor y su ampliador se retiraron del árbol activo el 7 de diciembre. Los tres archivos coinciden byte a byte con la base del candidato. La ruta de producción exige Mapillary en selección, validación y publicación. | Fuentes, blobs, auditoría, manifiestos, procedencia y decisión de descarte. SHA-256 de las fuentes archivadas (evidencia local). |
| Commons en pilotos fotográficos anteriores | `fases/03_catalogo/Mapillary/commons_provider.py`, `fases/03_catalogo/Mapillary/commons_inventory.py`, `scripts/*h26_h37_commons*.py`, `fases/05_experimentos/VLM/config/h26_h37_commons_*_authorization.request.json`, `fases/03_catalogo/Mapillary/tests/test_commons_provider.py`, `fases/03_catalogo/Mapillary/tests/test_commons_inventory.py` y `fases/03_catalogo/Mapillary/tests/fixtures/commons_api_record.json`. Referencias acotadas a los pilotos y sus pruebas. Los clientes HTTP, Pillow, la validación geométrica, la exclusión fotográfica y la caché son compartidos. | Metodología, permisos, atribución, manifiestos y resultados históricos. La decisión permite usar fuentes públicas autorizadas en el expediente independiente del observador. |
| Abstención semántica | `fases/05_experimentos/DialogueVPR/config/dialogue_abstention_pilot.json`, `fases/04_integracion_ia/Frontend/tests/browser_dialogue_abstention_app.py`, `fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_abstention.py` y los casos exclusivos de `fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_compact_abstention.py`. Retirar `scripts/dialogue_flexible_abstention.patch`, `scripts/dialogue_compact_abstention.patch` y `src/tfg_phase0/dq_flexible_abstention.py` cuando un runtime ordinario limpio deje de cargar el módulo de terminación histórico. `fases/04_integracion_ia/Backend/scripts/run_mvp_dialogue_host.sh` conserva la preparación de la copia histórica. Separar previamente la comprobación de parada al cierre, que sigue activa. | Decisión, contratos archivados y recibos del piloto. Se mantienen los terminales históricos en disco para auditoría. |
| Agrupado y Flexible original | Retirar los lanzadores de Batch, `research/dq_pilot_development_batch.py`, ramas `is_batch` y `grouped_messages`, los perfiles multivista de investigación y los lanzadores del iterativo original durante la migración física. El archivo `research/dq_pilot_e1_multivisual.py` contiene también `request_image_layout` y `adaptive_messages`, utilizados por `B_adaptive`. El antiguo paquete cartográfico contiene utilidades compartidas de ranking y consulta que deben separarse de sus lanzadores. | Prompts, resultados y trazas de las alternativas estudiadas. [Comparación Flexible–Batch](README.md#hist-dq-development-flexible-batch) · [Informe técnico](../../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report). |

La retirada del corpus cerrado verificó que el backend, los scripts,
los contratos, las pruebas y las recetas de despliegue activos carecen
de dependencias de ese puerto. Se puede reproducir el piloto desde
la base Git consignada en el manifiesto o reponiendo esas tres fuentes
en una copia privada de esa base. Los controles de Commons que siguen
sirviendo a la procedencia científica permanecen en el inventario.

La limpieza requiere cotejar los imports, los planes sellados y sus
dependencias antes y después de separar el runtime. Se han retirado
las ramas ordinarias del API, el selector y los controles del frontend.
Los archivos del inventario siguen disponibles para contrastar sus
referencias y acreditar conservación antes de una eliminación.

El inventario físico de Commons incluye
[`acquire_h26_h37_commons_metadata.py`](../VLM/scripts/acquire_h26_h37_commons_metadata.py),
[`acquire_h26_h37_commons_pilot.py`](../VLM/scripts/acquire_h26_h37_commons_pilot.py),
[`plan_h26_h37_commons_pilot.py`](../VLM/scripts/plan_h26_h37_commons_pilot.py),
[`review_h26_h37_commons_metadata.py`](../VLM/scripts/review_h26_h37_commons_metadata.py),
[`run_h26_h37_commons_semantic_8b.py`](../VLM/scripts/run_h26_h37_commons_semantic_8b.py) y
`schemas/commons_image_metadata.schema.json`. Conservar el schema
mientras se use para leer manifiestos archivados. Los dos
`fases/05_experimentos/VLM/config/h26_h37_commons_*_authorization.request.json` conservan la
trazabilidad de los pilotos. En la copia histórica DQ56, revisar
`research/dq_pilot_development_batch.py`,
`research/dq_pilot_e1_multivisual.py` y
`research/dq_pilot_gb10_runtime_v1.py` en la limpieza. El primero
también lo importa el stopper. El segundo y el tercero contienen
funciones activas del modo Flexible y requieren separar utilidades
antes de retirar sus ramas históricas. Los puntos de entrada históricos
de esa copia incluyen `scripts/audit_dq_multivisual_10x4.py`,
[`prepare_dq_multivisual_profiles.py`](scripts/prepare_dq_multivisual_profiles.py),
`scripts/run_dq_e1_multivisual.py`,
`scripts/simulate_dq_pilot12_iterative_cpu.py` y
`scripts/simulate_dq_pilot23_iterative_cpu.py` junto a
`research/dq_pilot_iterative_controller_v1.py`. La revisión de referencias
debe conservar los contratos usados por los recibos y el checkout que
permite reproducir cada operación. Mantener
`src/tfg_phase0/dq_iterative_context.py`, que monta el historial
vigente, y `src/tfg_phase0/visual_quality_gate.py`, que sirve al
refinamiento visual.

#### Reproducción CPU de los primeros pilotos

El [archivo de desarrollo](Archivo/) reúne los diagnósticos de los pilotos 2, 13 y 26
y el traductor experimental del 28, sin validación formal. Los cuatro JSON se
conservan byte a byte. Los programas de preparación, validación y simulación del
piloto 19 y la simulación del 23 resuelven la raíz desde esa carpeta. Las rutas
anteriores en las tablas de procedencia corresponden al corte histórico.

El simulador del 12 se retiró al comprobar que sus respuestas carecían de la
declaración de custodia que exige el controlador. Sus dos recorridos se conservan
en las [pruebas del controlador](../../../fases/05_experimentos/DialogueVPR/tests/test_dq_pilot12_iterative_controller.py).
El [piloto 19](tests/test_dq_pilot19_phase_b_readiness.py) crea
sus entradas opacas en un directorio temporal, comprueba los dos turnos, provoca
un fallo en el segundo y comprueba que la reserva incierta no se reutiliza.
El [piloto 22](tests/test_dq_pilot22_generation_transaction.py) reúne las
pruebas de transacción y ejecución. Incluye la secuencia de aceptación y rechazo
que tenía su simulador independiente. Los resultados son pruebas de software.

## 18. Resultados positivos y negativos

### Autoría en la aplicación ordinaria

El contraste del 16 de diciembre parte de 33 registros de desarrollo y ocho literales. Hay 19 sesiones de diálogo, ocho completas y once detenidas. Se cuentan tres oportunidades por sesión, incluso ante una parada. Se cotejaron 33 revisiones, 95 liberaciones distintas y 30 pares nativos posteriores a respuesta, 21 tras redacción guiada y nueve tras selección. No se volvieron a solicitar juicios humanos.

| Ronda | Redacción guiada | Selección | Sin respuesta registrada | Previstas |
|---|---:|---:|---:|---:|
| Q1 | 12 | 2 | 5 | 19 |
| Q2 | 8 | 3 | 8 | 19 |
| Q3 | 4 | 4 | 11 | 19 |
| Total | 24 | 9 | 24 | 57 |

Los 33 turnos publicados se reducen a 24 pares distintos de literal y pregunta, 16 de redacción guiada. Hubo además 26 intentos rechazados y seis sin publicar, tres generaciones sin revisión, dos fallos y una parada de memoria. El máximo atribuible a redacción guiada antes de una validación independiente de legitimidad es 24/57 (42,11 %). Las repeticiones, perfiles y fallos impiden extrapolar esa fracción al [piloto](PILOTO_HIBRIDO_GB10_PUNTO_4.md). Se mantienen dos aportaciones de Centro-placa y hacen falta 16 adicionales en las 33 rondas restantes.

## 19. Limitaciones

La aplicación ordinaria contiene repeticiones y sesiones interrumpidas. El piloto conserva su propio denominador. Una abstención válida resuelve el turno pero no acredita mejora espacial.

## 20. Ejecución y reproducción

### Reproducción por actividad

Para contrastar los resultados visuales de DQ-DEV 6.8 a 6.11, `TFG_DQ_ARCHIVE` apunta al directorio padre de los lotes históricos de piloto y ejecución. El [lector de pruebas](../../conftest.py) busca por defecto en `opencode` bajo el directorio temporal. Omite las comprobaciones sin lote predeterminado y falla si falta un lote solicitado de forma explícita. DQ-DEV 6.7 admite nombres de archivo de prueba con `TFG_DIALOGUE_TEST_DATA=synthetic` para comprobar el contrato sin fotografías. Esta opción carece de valor como evidencia de inferencia.

[Análisis](Analisis/) reúne los contrastes de recuperación, fundamentación y respuestas. [Configuración](config/) conserva los protocolos de la cohorte correspondiente. La [implementación](../../04_integracion_ia/DialogueVPR/README.md) define cómo se formula cada pregunta y se valida su respuesta.

Las [pruebas del componente](tests/) se distinguen de los [antecedentes de DQ-DEV y DQ-Pilot](Archivo/tests/). Estos últimos conservan el `conftest.py`, referencias a expedientes de la instalación original y condiciones sobre contenedores ya retirados. La lista de CPU selecciona solo casos reproducibles o con ausencia documentada de insumos. Para consultar la interfaz de validación desde la raíz se usa `python3 -m fases.05_experimentos.DialogueVPR.Analisis.validate_d1071_grounding_review --help`. Los preparadores archivados conservan su cohorte y sus límites de uso.

Los [programas de ensayo](scripts/) y [validadores históricos](Archivo/) se invocan desde la raíz. Para consultar los parámetros de [`build_dialogue_development_cohort.py`](scripts/build_dialogue_development_cohort.py) ejecutar `python -B -m fases.05_experimentos.DialogueVPR.scripts.build_dialogue_development_cohort --help`. El [índice de movimientos](../../06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva las rutas de las revisiones anteriores.

## 21. Evidencias

<a id="04-integracion-ia-dialoguevpr_evidence_catalog"></a>

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-catálogo-de-evidencias-de-dialoguevpr"></a>

### Catálogo de evidencias de DialogueVPR

Complemento del [informe técnico](../../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report). Los expedientes de este catálogo conservan preparaciones, intentos fallidos y resultados que explican cambios de diseño. Los estados de preparación, las pruebas offline, las inferencias y las aceptaciones se distinguen en cada fuente. La presencia de un fichero de preparación no acredita su ejecución.

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-expedientes-de-desarrollo"></a>

#### Expedientes de desarrollo

| Familia | Objetivo, resultado y estado |
|---|---|
| DQ-DEV.1–5.8 | Preparación pareada, runner común y rankings H26. Se corrigieron custodia, validador del ranking y comprobación Git de CVG-Text. Los bloqueos de entorno, presión y reapertura del proceso se conservaron, junto con recuperaciones autorizadas y cambios de ranking A2 tras respuestas. |
| DQ-DEV.5.9–6.9 | Sellado de cohorte, E0 H27 y comparación de la política activa con el generador visual Qwen3-VL. En H26 hubo bloqueo de panel y recuperación del runtime Docker y de la caché Triton. Ampliar el presupuesto permitió obtener un JSON completo de 195 tokens en 6.7. El ASK siguió rechazado por seguridad y semántica, incluidos alias internos, una presuposición y un tipo de pregunta incompatible. |
| DQ-DEV.6.10–6.26 | Se separaron materialización, observabilidad, seguridad y grounding. H27 V6 pasó a revisión ciega tras reparar el worker y producir ASK real. V7 congeló cohorte y ejecutó inferencias. La primera revisión importada coincidía con el paquete vacío. Una segunda entrega con cinco evaluaciones pasó la comprobación perceptual. |
| DQ-DEV.6.27–6.48 | V8 y V9a revisaron discriminación y relaciones espaciales. Se recuperaron el terminal Qwen de H28 y su CT2L sin repetir la salida disponible. El ASK V8 y el ASK V9a fueron rechazados. La preparación NDEV quedó bloqueada por falta de cohorte elegible y su sonda sintética por proceso GPU ajeno. El bucle CPU de 6.48 se integró como opción deshabilitada por defecto. |
| DQ-DEV.6.49–6.61 | V9b compacto en H31, H29 y H36 produjo ASK sin admisión automática. V9c y V9d separaron observaciones, contraste y pregunta. En H27 hubo objetivos de percepción con JSON truncado a 256 tokens, un rechazo por literalidad de las alternativas y otro por campos obligatorios ausentes. Los fallos se mantuvieron como resultados de contrato. |
| DQ-DEV.6.63–6.73 | H37 exploró percepción holística, entrada directa, vistas equirectangulares y más resolución. Direct V2 evitó una copia de la descripción observada en V1, pero confundió una persona con una diferencia discriminativa estable. Direct V3 con atlas de mayor resolución devolvió un STOP válido ante falta de diferencia positiva fiable. Estos expedientes usan Qwen3-VL como questioner experimental y quedan separados del DQ-Pilot oficial y del reranker final. |

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-expedientes-del-checkpoint-oficial"></a>

#### Expedientes del checkpoint oficial

| Familia | Finalidad y decisión |
|---|---|
| DQ-PILOT.1–9 | Diseño de transferencia, adquisición, espacio Docker/BuildKit, huellas del checkpoint y ARM64. Registrar la procedencia de los pesos y separar los permisos de arranque de las comprobaciones offline. |
| DQ-PILOT.10–22 | Separar carga GPU, pregunta real H27, modo fase A, prototipo residente y persistencia privada. Conservar fallos de carga o contrato y los resultados reales en las condiciones históricas. |
| DQ-PILOT.23–28 | Integración iterativa, revisión de traducción, controles de calidad y frontend/cartografía. El alcance de cada preparación se consulta en su documento. |
| DQ-PILOT.31–42 | Intentos Qwen E0, swap como ocupación frente a actividad, reclaim, política B y diagnósticos de PSI. La comparación con F5.11 determina qué evidencia existía de CUDA y qué queda sin atribución. |
| DQ-PILOT.45–53 y DQ56 | Sesión supervisada, publicación de terminales, recuperación histórica, paquetes CPU y separación de la custodia del worker. El informe principal recoge el puente a Q1 y E0–E3. |

La síntesis de las familias no reemplaza los recibos particulares. Los registros externos al checkout principal se referencian desde la copia local del worktree operativo. Se conservaron sus rutas, títulos y hashes para que las citas puedan reconstruirse incluso si ese worktree no se distribuye con la memoria. Este inventario solo accede a documentación histórica de desarrollo.

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-registro-de-documentos-del-worktree-operativo"></a>

#### Registro de documentos del worktree operativo

El SHA-256 corresponde al contenido leído en el corte documental. El marcador, si consta, es un código literal visible al comienzo de la fuente, sin equivaler necesariamente a su último resultado. Un guion indica que no se extrajo un código inicial.

Los 140 documentos del antiguo árbol temporal `tfg-integrated-app` se recuperan en `docs/` de la revisión `c524f4514a0718be86731f7263e1cb7277eab3b3`. El cotejo del 16 de diciembre (evidencia local) verificó los 140 SHA-256 sin restaurar ese árbol. Para leer un documento desde la raíz con el historial disponible, sustituir el nombre del archivo en esta orden.

```bash
git show c524f4514a0718be86731f7263e1cb7277eab3b3:docs/DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md
```

| Expediente | SHA-256 | Marcador inicial |
|---|---|---|
| DQ-DEV.1: readiness de trayectorias DialogueVPR y evaluación pareada · `DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md` | `6ae6f771770c53008a4b875b472b1b33023650551539db605a58004443d116c9` | `H26_HISTORY_PRESERVED` |
| DQ-DEV.2: runner genérico DialogueVPR y readiness H26 · `DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md` | `6664f80015c7994fa25edc5d57a4e500d21f8e7f6fd3b7cd266baae529e08309` | `GENERIC_TRANSITION_ENGINE_READY` |
| DQ-DEV.3: ejecución controlada CT2L de H26 · `DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md` | `00f5d2626ce63d2c3b9e6584261bd94fe1e5c40d4d94d82eb01183622fa1e6dc` | `PARTIAL_EXECUTION_WITH_CHECKPOINTS` |
| DQ-DEV.4: diagnóstico CT2L y readiness de recuperación A0 · `DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md` | `e3f7957d9d4d25b358341bdfdad2e2525a04e0eec3973a09ca431688f4a40494` | `READY_FOR_NEW_A0_AUTHORIZATION` |
| DQ-DEV.5: resultado del preflight H26 A0/R0 · `DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md` | `ff8b81b23f731b961e340ee923b68de42e912e6bf145c5f53b80ad4d09449b5f` | `BLOCKED_BY_INTEGRITY_FAILURE` |
| DQ-DEV.5.1: corrección del validador CT2L · `DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md` | `9507b6e359be1185e78008fa58c21e4d65e72eeacfda6a6304658bce48ee4a47` | `READY_FOR_A0_AUTHORIZATION` |
| DQ-DEV.5.2: ejecución H26 A0/R0 con supervisor V3 · `DQ_DEV52_H26_A0_EXECUTION_RESULT.md` | `5f49aafebf286cc708dfe8f5c24410a5ec67c9c91d782317f0f1763cf63dabbf` | `FAILED_WITH_OBSERVABLE_DIAGNOSTICS` |
| DQ-DEV.5.3: corrección Git CVG y readiness A0 · `DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md` | `471a114b65462c6bc1898f0fbe34242c0ac754618b3f780bde9fb6f820d3d8ff` | `READY_FOR_NEW_A0_AUTHORIZATION` |
| DQ-DEV.5.4: resultado de recuperación H26 A0/R0 · `DQ_DEV54_H26_A0_RECOVERY_RESULT.md` | `52bc7ac9f1a07e778b2d681f3c421c9d8e71ad3cd833d9aca2a2369ea0876bb5` | `FAILED_WITH_OBSERVABLE_DIAGNOSTICS` |
| DQ-DEV.5.5: liberación Docker y readiness CT2L · `DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md` | `7ee818045b855387ac099c64f7ceb817ec52f713c20619042eb5263601aa3955` | `READY_FOR_NEW_A0_AUTHORIZATION` |
| DQ-DEV.5.6: resultado H26 A0/R0 tras liberar recursos · `DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md` | `324d7f8a1642ca278f116005397511e85113e9b859af44879acf28eda380bd21` | `H26_A0_R0_COMPLETED` |
| DQ-DEV.5.7: publicación CT2L y resultado H26 A2/R1 · `DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md` | `ce7e9756eb41bc5aaabef70ec4307c74a349a5b9683ed5139e331a1ef431cd38` | `H26_A2_R1_COMPLETED` |
| DQ-DEV.5.8: H26 A2/R2 y comparación descriptiva · `DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md` | `74457e36697f5969200ed33f4dd86167a9d8726d4bdc0634c0a0a2e741c9f2a8` | `H26_A2_R2_COMPLETED` |
| DQ-DEV.5.9: bundle H26 y readiness de cohorte · `DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md` | `a1ce1f06c79bc9c0f4798ab7cbb870d3099e138ec10fce212e9c8f97f4fc01e8` | `H26_BUNDLE_AND_COHORT_READY` |
| DQ-DEV.6.0: resultado H27 A0/R0 · `DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md` | `5a414d0b64a835239eccabb7727418f38cb79c84dd0a57adbf4f2e88402e03b9` | `H27_A0_R0_COMPLETED` |
| DQ-DEV.6.1-AUDIT: generador activo de preguntas DialogueVPR · `DQ_DEV61_DIALOGUEVPR_ACTIVE_GENERATOR_AUDIT.md` | `222c02adda9ae9fde756307e3cf756999b880463fcfb9edb7aaa6b8285ac8c5c` | `DIALOGUEVPR_DETERMINISTIC_ACTIVE_CONFIRMED` |
| DQ-DEV.6.1: adapter Qwen paired para H27 E0 · `DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md` | `4f692e5f70ccfdb6f7c574c2698b8a6c2b3693c01ddbe2e33185b50968e01bb3` | `H27_QWEN_READY_FOR_AUTHORIZATION` |
| DQ-DEV.6.2: generador visual DialogueVPR con Qwen3-VL · `DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md` | `f76af494a884b78f7a867ce929b6b7f665d594ac2b783182dbf9f78c6a15689c` | `VISUAL_DIALOGUEVPR_IMPLEMENTED_READY_FOR_PILOT` |
| DQ-DEV.6.3: gate del primer piloto visual H26/E0 · `DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md` | `fe8135dc5d4ea7823e03d759321a4a86a65670d754136e51f208f9e640b74b2e` | `H26_VISUAL_E0_BLOCKED_BY_PANEL` |
| DQ-DEV.6.4: revisión del panel H26 e intento visual GPU · `DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md` | `3d460a8199f9b1728eec8ba054f742ed3604c4be629dab57978984fd480b2e9a` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.5: launcher Docker F511 y reintento visual H26/E0 · `DQ_DEV65_H26_VISUAL_DOCKER_LAUNCHER_RETRY_RESULT.md` | `714ef7e81d4924818856106b8419b89e517042e89736fe8ac3cfbd9da9b94a7d` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.6: caché Triton y tercera ejecución visual H26/E0 · `DQ_DEV66_H26_VISUAL_TRITON_CACHE_FIX_AND_INFERENCE_RESULT.md` | `651e993e923dc2fca4031e03ab956b1e81fe202793828d9c4118c096a2fad17f` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.7: presupuesto JSON y cuarta ejecución visual H26/E0 · `DQ_DEV67_H26_VISUAL_JSON_BUDGET_AND_INFERENCE_RESULT.md` | `a6d094c7733e557dd095b818b4ae3ade5b5940de74bd3eb3be29a402b089d3e8` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.8: generación semántica visual H26/E0 · `DQ_DEV68_H26_VISUAL_SEMANTIC_QUESTION_VALIDATION_RESULT.md` | `987f23eed87cdb2c061abbac9b995ecb771c08250c6ae444be6725cbe80eaf0a` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.9: contrato de grounding visual H26/E0 · `DQ_DEV69_H26_VISUAL_GROUNDING_CONTRACT_RESULT.md` | `a1d5bf6ab047fa59587a488c060d54523cf706251f06099780bc95d112be76bb` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.10: materialización V3 y límites textuales H26/E0 · `DQ_DEV610_H26_VISUAL_V3_MATERIALIZATION_AND_TEXT_LIMITS_RESULT.md` | `4b3258c4bb12b376ba31d904a6b369a8293026d67e2fce6639f152e3611bcbb3` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.11: semántica comparativa visual H26/E0 · `DQ_DEV611_H26_VISUAL_COMPARATIVE_SEMANTICS_RESULT.md` | `4b1d2ce9ecaacae734414fce8dafa3078297ba974b4360f6b32e1ac62d1b53cf` | `H26_VISUAL_E0_FAILED` |
| DQ-DEV.6.12: rediseño del contrato de preguntas visuales · `DQ_DEV612_VISUAL_QUESTION_CONTRACT_REDESIGN.md` | `11d35edaf411ec2ef2c4074b04e8b9e5a5b76f7f0f2558c94b3c4b5899208644` | `VISUAL_CONTRACT_REDESIGN_RECOMMENDED` |
| DQ-DEV.6.13: integración V6 y plan de evaluación visual · `DQ_DEV613_VISUAL_V6_INTEGRATION_AND_EVALUATION_PLAN.md` | `2bfc59bf6d2da49bb2999b6eadd680c11b95b1818dbf89a73eb67315cb5b54dc` | `VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION` |
| DQ-DEV.6.14: gate de autorización del piloto V6 H27/E0 · `DQ_DEV614_H27_VISUAL_V6_REAL_INFERENCE_RESULT.md` | `1387b11102342cd05ab9feb943bc4b02fcc8f3fd9ca6b0875fa39d96e3a3a5de` | `H27_VISUAL_V6_BLOCKED_BY_AUTHORIZATION` |
| DQ-DEV.6.15: reparación del worker V6 H27 · `DQ_DEV615_H27_V6_WORKER_INTEGRATION_REPAIR.md` | `9f27c4d93524cd914a37625df7fc78f17fc53e31b097c0f62318c35a14aee891` | `H27_V6_WORKER_READY_FOR_NEW_AUTHORIZATION` |
| DQ-DEV.6.16: inferencia real V6 con Worker V8 sobre H27/E0 · `DQ_DEV616_H27_VISUAL_V6_WORKER_V8_INFERENCE_RESULT.md` | `f20fe352e1074b13e72879ddcfc8b25f49be3d5fbebe3cfab8cec0b639a600c2` | `H27_VISUAL_V6_ASK_READY_FOR_BLIND_REVIEW` |
| DQ-DEV.6.17: revisión ciega de la pregunta visual H27/E0 · `DQ_DEV617_H27_VISUAL_V6_BLIND_QUESTION_REVIEW.md` | `9d68c2558758bdfc45417020536ae538a39116b75156fefe180fdbb384b233ca` | `H27_VISUAL_V6_QUESTION_REJECTED_BY_BLIND_REVIEW` |
| DQ-DEV.6.18: rediseño de contestabilidad visual · `DQ_DEV618_VISUAL_QUESTION_ANSWERABILITY_REDESIGN.md` | `e7c02039bea0ccb551470b22685ca34612b8b0f273dad76eea95016ad728b541` | `VISUAL_ANSWERABILITY_REDESIGN_RECOMMENDED` |
| DQ-DEV.6.19: integración V7 y preparación de cohorte H28-H37 · `DQ_DEV619_VISUAL_V7_INTEGRATION_AND_COHORT_PREPARATION.md` | `489f86aeba778f97d8604ee419ba005ef1e595b0d00a6220b773a1453ebdadf8` | `VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION` |
| DQ-DEV.6.20: rankings CT2L exhaustivos y cohorte V7 · `DQ_DEV620_CT2L_EXHAUSTIVE_RANKINGS_AND_V7_COHORT.md` | `03fbcb5a6f807896c8d339153f33e01b94cfcd6bc3bb5102d12102afd10c9d89` | `V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION` |
| DQ-DEV.6.21: evaluación V7 sobre cohorte congelada · `DQ_DEV621_VISUAL_V7_FROZEN_COHORT_EVALUATION.md` | `1b5048f9701efd02580329524ef5e067413ba683475b099d278e1ec48feb80cc` | `VISUAL_V7_EVALUATION_FAILED` |
| DQ-DEV.6.22: recuperación del runner de campaña visual V7 · `DQ_DEV622_VISUAL_V7_CAMPAIGN_RUNNER_RECOVERY.md` | `da473ddaf90c77f0fd9dc872cf1bf47c4e7f1ef26c0e234f2aeb879d28982366` | `VISUAL_V7_CAMPAIGN_READY_FOR_NEW_AUTHORIZATION` |
| DQ-DEV.6.23: inferencia visual V7 sobre la cohorte congelada · `DQ_DEV623_VISUAL_V7_FROZEN_COHORT_REAL_INFERENCE.md` | `6f99a1f0b01d76e60d59b4d0c0fa010aeaa5a81262bb93f490b3b867a8e7fc25` | `VISUAL_V7_READY_FOR_PERCEPTUAL_REVIEW` |
| DQ-DEV.6.24: revisión perceptual independiente de preguntas V7 · `DQ_DEV624_VISUAL_V7_INDEPENDENT_PERCEPTUAL_REVIEW.md` | `69dd4b6237f59aa7d68405dde3cd03a4e14b67803c6d9fbad8e3853e4d8fc1f6` | `VISUAL_V7_PERCEPTUAL_REVIEW_BLOCKED` |
| DQ-DEV.6.25: paquete externo de revisión perceptual para ChatGPT · `DQ_DEV625_CHATGPT_EXTERNAL_PERCEPTUAL_REVIEW_PACKAGE.md` | `b507626986da52415331366e7064bac3fedf2bc4fa2f3f7e75dae7676a069835` | `VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY` |
| DQ-DEV.6.26: importación de revisión perceptual externa V7 · `DQ_DEV626_VISUAL_V7_PERCEPTUAL_REVIEW_RESULTS.md` | `ebde4fdb15433b62d7c6d5881f1aff812a93c0c159f29897261b7e0e72da4d43` | `VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED` |
| DQ-DEV.6.27: rediseño V8 de grounding y discriminación visual · `DQ_DEV627_VISUAL_V8_GROUNDING_AND_DISCRIMINATION_REDESIGN.md` | `3be46e4fd07cf9c22728c6f3c9b92701fbe4a8f818a26113fc9d02aacb945c68` | `VISUAL_V8_BLOCKED_BY_COHORT` |
| DQ-DEV.6.28: integración de DialogueVPR visual V8 en FreeText-v1 · `DQ_DEV628_VISUAL_V8_FREETEXT_INTEGRATION.md` | `cdcd144a324b203671ff6379cb56911a6f3eae9471508d6a81d0a0885622755e` | `VISUAL_V8_FREETEXT_INTEGRATED_CPU_ONLY` |
| DQ-DEV.6.29: preparación del runtime visual V8 de FreeText-v1 · `DQ_DEV629_VISUAL_V8_RUNTIME_PREPARATION.md` | `a203cd8a6d2d41702e6d4f76f233cb430b0abd9ca6923a702ada770ea004fd73` | `VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION` |
| DQ-DEV.6.30: preflight de la primera trayectoria visual V8 · `DQ_DEV630_VISUAL_V8_FIRST_TRAJECTORY_PREFLIGHT.md` | `042ef052887606563a77cc19e05f883f77aba9224a6ce34c9b02a23f16657429` | `VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION` |
| DQ-DEV.6.31: ejecución limitada H28/E0 visual V8 · `DQ_DEV631_VISUAL_V8_H28_E0_EXECUTION.md` | `b2d6789c7c315b5867140e0e5d467438ec09c0587b861289b3f8b1fa3502aea1` | `VISUAL_V8_H28_E0_TECHNICAL_FAILED` |
| DQ-DEV.6.32: recuperación de publicación atómica Qwen3-8B · `DQ_DEV632_QWEN_TEXT_ATOMIC_PUBLICATION_RECOVERY.md` | `52fa505aca88399bde9bef24b8431b581c1ec9f7552981c0d44bc6e61b3d0aa0` | `QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION` |
| DQ-DEV.6.33: ejecución de recuperación H28/E0 visual V8 · `DQ_DEV633_VISUAL_V8_H28_E0_RECOVERY_EXECUTION.md` | `2801b76c2ee84bfa6f8d8583f05c394e0ebc7be29ff09a554d520f6edbace7fc` | `VISUAL_V8_H28_E0_RECOVERY_PARTIAL_TECHNICAL_FAILED` |
| DQ-DEV.6.34: auditoría Docker y recuperación H28/E0 sin repetir Qwen · `DQ_DEV634_DOCKER_RUNTIME_AUDIT_AND_H28_E0_RECOVERY.md` | `739706f71784447b0aed19962b0ae89e7d2bea1da29214ff4cd84b906b02b7b9` | `VISUAL_V8_H28_E0_INFRASTRUCTURE_READY_FOR_AUTHORIZATION` |
| DQ-DEV.6.35: continuación real H28/E0 desde CT2L · `DQ_DEV635_VISUAL_V8_H28_E0_CONTINUATION.md` | `6da8868137ddc4982528f98a57a7555378f62d51af6e8fec64a88982ad7b0100` | `VISUAL_V8_H28_E0_COMPLETED_WITH_REJECTED_RAW_ASK` |
| DQ-DEV.6.36: auditoría de grounding, cobertura y mejora prospectiva · `DQ_DEV636_VISUAL_QUESTION_GROUNDING_AND_COVERAGE_AUDIT.md` | `1ac8fe368d0cff91571190aa5d17a0bec1613e533ffb0a39b6b368df598109e0` | `VISUAL_V9_DESIGN_READY_FOR_REVIEW` |
| DQ-DEV.6.37: implementación y validación CPU de DialogueVPR V9a · `DQ_DEV637_VISUAL_V9A_IMPLEMENTATION_AND_CPU_VALIDATION.md` | `a124ccee5d914ed40fe011423a3adaa351de625d7a66be45f01f57b7dcddbda0` | `VISUAL_V9A_CPU_READY_FOR_REVIEW` |
| DQ-DEV.6.38: preflight final del runtime visual V9a · `DQ_DEV638_VISUAL_V9A_RUNTIME_PREFLIGHT.md` | `6ccd03f893892be19ba09ec507bbf249c15bce76a62aaf37b4581d5adc4529f3` | `VISUAL_V9A_RUNTIME_READY_FOR_AUTHORIZATION` |
| DQ-DEV.6.39: primera ejecución autorizada V9a H28/E0 · `DQ_DEV639_VISUAL_V9A_H28_E0_REAL_INFERENCE.md` | `80c60068c2c54f3dae16765c74bf7fae3ff5be60e56a1b336ef01684d3e8ea2a` | `VISUAL_V9A_H28_E0_TECHNICAL_FAILED` |
| DQ-DEV.6.40: recuperación del contrato de autorización V9a · `DQ_DEV640_V9A_AUTHORIZATION_CONTRACT_RECOVERY.md` | `46a9a60a94258a6d339f913e937d1133169c7a62d9b192b926f5872cf6fc186c` | `VISUAL_V9A_AUTHORIZATION_CONTRACT_READY` |
| DQ-DEV.6.41: primera inferencia real V9a sobre H28/E0 · `DQ_DEV641_VISUAL_V9A_H28_E0_REAL_INFERENCE.md` | `53366ec2d528cae4e545a21132edba81cf72ae8411d4ed4d5e52018ebfa7c210` | `VISUAL_V9A_H28_E0_VALIDATION_REJECTED` |
| DQ-DEV.6.43: implementación offline de DialogueVPR V9b · `DQ_DEV643_DIALOGUEVPR_V9B_IMPLEMENTATION.md` | `660411990d3f74d9f5616329d0912ad8cb66044e3d088523ef330945eba8d7ab` | `V9B_IMPLEMENTED_OFFLINE_TESTED_FIXTURES_PENDING_REAL_INFERENCE` |
| DQ-DEV.6.44: preparación de cohorte NDEV y piloto V9b · `DQ_DEV644_NDEV_V9B_COHORT_AND_PILOT_READINESS.md` | `2b2379ac242da854ec417ed75b871f3593fa5dbe9ccc6ee5fdce6f78fcca7d9a` | `NDEV_V9B_PILOT_BLOCKED_NO_ELIGIBLE_INDEPENDENT_COHORT` |
| DQ-DEV.6.45: generación de NDEV-SYN-V1 · `DQ_DEV645_NDEV_SYN_V1_GENERATION.md` | `dd4dbad2416639712a14b4158f3e3f6cd37b29cd8d2f4fc978e2449e107b3b2f` | `NDEV_SYN_V1_PREFREEZE_LOCATIONS_READY_DESCRIPTIONS_BLOCKED` |
| DQ-DEV.6.46: generación visual grounded de NDEV-SYN-V1 · `DQ_DEV646_NDEV_SYN_VISUAL_GENERATION_READINESS.md` | `20a2d26dcdebb0c96ddada2215948ee46d1f0f4f728771a3270c60b4ca0b06ec` | `NDEV_SYN_V1_VISUAL_GENERATION_READY_PENDING_EXPLICIT_GPU_AUTHORIZATION` |
| DQ-DEV.6.47: resultado de ejecución visual NDEV-SYN-V1 · `DQ_DEV647_NDEV_SYN_VISUAL_EXECUTION_RESULT.md` | `e4f7f67a831774bc47e0ce34fbaea67c5bae848c88a2edc95c86eb886c4abc07` | `NDEV_SYN_V1_VISUAL_GENERATION_BLOCKED_FOREIGN_GPU_PROCESS` |
| DQ-DEV.6.48: integración funcional CPU del bucle · `DQ_DEV648_FUNCTIONAL_LOOP_CPU_INTEGRATION.md` | `d9770cb4c07197c820347fe16f53639017dac66767b0e9122a82f406acb42245` | — |
| DQ-DEV.6.49: prueba visual compacta y ruta corta a V9b · `DQ_DEV649_COMPACT_VISUAL_AND_HISTORICAL_V9B_READINESS.md` | `edc0a10674a08981bbd176c462ecfd34d336c1b4ae798646700c339179d41061` | `NDEV_SYN_V1_COMPACT_VISUAL_PROPOSAL_PENDING_INDEPENDENT_REVIEW` |
| DQ-DEV.6.50: primera pregunta real V9b sobre H31 · `DQ_DEV650_H31_V9B_REAL_QUESTION_RESULT.md` | `a0ee4b9eb990d8a191aa05ecc66abea6252f2c79a7601d44b8997c4fefe96203` | `H31_V9B_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED` |
| DQ-DEV.6.51: corrección de grounding y pilotos V9b H29/H36 · `DQ_DEV651_V9B_DISCRIMINATIVE_QUESTION_RESULTS.md` | `4c62be31f45427056d09bf35ee45f4ed50bddc7c795dcf7dba31db2cc4badc9f` | `DQ_DEV651_TWO_ASK_GENERATED_ZERO_CONTRACT_VALID` |
| DQ-DEV.6.52: DialogueVPR V9c con percepción separada · `DQ_DEV652_DIALOGUEVPR_V9C_IMPLEMENTATION.md` | `1c68cf1a5384978d83a0a73e4ef6fd1ebf71a83a453b0d6d8efc850e12d73b3a` | `V9C_IMPLEMENTED_CPU_TESTED_H27_PILOT_PREPARED_NOT_AUTHORIZED` |
| DQ-DEV.6.53: V9d con preguntas generadas por Qwen3-VL · `DQ_DEV653_DIALOGUEVPR_V9D_GENERATIVE_QUESTIONS.md` | `f7c14facfd4b3bdcae7637cd3c572875e8d55a848b7df6b631a5150e06dc702a` | `V9D_GENERATIVE_QUESTION_PIPELINE_CPU_READY_H27_CAMPAIGN_PENDING_AUTHORIZATION` |
| DQ-DEV.6.54: primera ejecución real V9d H27 · `DQ_DEV654_H27_V9D_REAL_EXECUTION.md` | `494b69950aa23e94e63562508bc182e2e3123c7f60871bb3c3fdafd4c331879b` | `H27_V9D_STOP_PERCEPTION_VALIDATION_FAILED` |
| DQ-DEV.6.55: percepción V9d H27 con contrato compacto · `DQ_DEV655_H27_V9D_PERCEPTION_RESULT.md` | `c988a2fcb2fadea591833c0061827d687f07e8be8be4828173cd4fc863ac597d` | `H27_V9D_PERCEPTIONS_VALID_STOP_NO_RELIABLE_NOVEL_VISUAL_CONTRAST` |
| DQ-DEV.6.56: selección de evidencias visuales para V9d · `DQ_DEV656_VISUAL_EVIDENCE_SELECTION.md` | `c052604a167555a5913a21f2ec845c97bbe2964856710e11a0daff3eb16e6731` | `NO_CONFIRMED_TWO_CANDIDATE_CONTRAST_YET` |
| DQ-DEV.6.57: campaña incremental H27 V9d · `DQ_DEV657_H27_INCREMENTAL_V9D_RESULT.md` | `55544c0e345bd0e8d197169d27e68cc055cdcb3ab78c6107f91a4c48f0cf5f25` | `H27_V9D_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED` |
| DQ-DEV.6.58: V9d-r2 con selección generativa por contrast_ref · `DQ_DEV658_V9D_CONTRAST_REF_PREPARATION.md` | `60e6938638949bb8af8186b9060ead9f341e6707315dc5f4ef77083310fc6e8e` | `V9D_R2_CONTRAST_REF_READY_H27_ONE_GENERATION_PENDING_AUTHORIZATION` |
| DQ-DEV.6.59: generación real H27 V9d-r2 · `DQ_DEV659_H27_V9D_R2_REAL_GENERATION.md` | `cf4ddc747d44a390df79a2b819aaafca569024d83e712510dd994a70f5abfb40` | `H27_V9D_R2_ASK_GENERATED_LITERALITY_VALIDATION_REJECTED` |
| DQ-DEV.6.60: generación H27 V9d-r3 · `DQ_DEV660_H27_V9D_R3_RESULT.md` | `cd91d2b0a78adc600157eaaae7813ec5c48e83b57afa00969512be15506c5f71` | `H27_V9D_R3_ASK_PARSEABLE_SCHEMA_VALIDATION_REJECTED` |
| DQ-DEV.6.61: V9d-r4, XGrammar y ambigüedad discriminativa · `DQ_DEV661_V9D_R4_XGRAMMAR_AND_AMBIGUITY.md` | `8452dcc943a906773ae1fc7b3d5a6c7de1218d3939f1b6488167c3646c19c827` | `V9D_R4_XGRAMMAR_CPU_VALID` |
| DQ-DEV.6.63: percepción holística H37 · `DQ_DEV663_H37_HOLISTIC_PERCEPTION_RESULT.md` | `ffed81bc515d46cae4930890084c57aa6eb9010886675a16dd1b25b1ce84f669` | `H37_HOLISTIC_PERCEPTIONS_VALID_STOP_NO_ADMITTED_CONTRAST` |
| DQ-DEV.6.64: comparación visual directa generativa · `DQ_DEV664_DIRECT_VISUAL_COMPARISON.md` | `7a44852972d829e274af12bb2451882536e7c3a082d7797be12f5724df3aaee7` | `DIRECT_VISUAL_V1_IMPLEMENTED_CPU_TESTED_H37_PILOT_PENDING_AUTHORIZATION` |
| DQ-DEV.6.65: comparación visual directa real H37 · `DQ_DEV665_H37_DIRECT_REAL_RESULT.md` | `4d78297b773acb69baf32a2b33bb395dfc89015b0095a20376128a52cd7e0c98` | `H37_DIRECT_ASK_GENERATED_AUTOMATIC_VALIDATION_REJECTED` |
| DQ-DEV.6.66: comparación visual directa v2 · `DQ_DEV666_DIRECT_VISUAL_V2_PREPARATION.md` | `acdbe70786796732c4205f7ae18ac0a1e3df3e915134ff15274f8a6f9f10fd5a` | `DIRECT_VISUAL_V2_CPU_READY_H37_PILOT_PENDING_AUTHORIZATION` |
| DQ-DEV.6.67: piloto multimodal H37 Direct V2 · `DQ_DEV667_H37_DIRECT_V2_REAL_RESULT.md` | `613933f119e687f91485cc982a0a79d4c198ddb8d4eb418cbf65a81e3241796b` | `H37_DIRECT_V2_ASK_GENERATED_ANTI_COPY_PASS_DISCRIMINATION_FAIL` |
| DQ-DEV.6.68: auditoría visual H37 · `DQ_DEV668_H37_VISUAL_AUDIT.md` | `14328b68c34f2e76fe45ee86978d1d11d8341bccc15f14e930b85a97df14819b` | `C_INSUFFICIENT_TO_DECIDE_WITHOUT_HUMAN_PIXEL_REVIEW` |
| DQ-DEV.6.69: interfaz local de revisión ciega H37 · `DQ_DEV669_H37_BLIND_REVIEW_UI.md` | `7328cc4c290c70112a97d2839b51c37dfe9a46ab764c44bb0afada7f9a121371` | `H37_BLIND_HUMAN_REVIEW_UI_READY` |
| DQ-DEV.6.70: auditoría equirectangular y perspectivas H37 · `DQ_DEV670_H37_EQUIRECTANGULAR_PERSPECTIVES.md` | `f0bd723ffbe2b6857678121b72caafb3387a0510b98da308d59cefa9df6a6c02` | `H37_EQUIRECTANGULAR_CONFIRMED` |
| DQ-DEV.6.71: entrada panorámica y rectilínea para DialogueVPR · `DQ_DEV671_HIGH_RESOLUTION_VISUAL_INPUT.md` | `837b5cf658672f26cc092c0fd824fd9134fc871d49d2e74b757ad9a600c440d0` | `VISUAL_INPUTS_PREPARED_WITH_1024_ASSETS_2048_BLOCKED` |
| DQ-DEV.6.72: Mapillary 2048 y último piloto Direct V3 · `DQ_DEV672_MAPILLARY_2048_AND_DIRECT_V3_PILOT.md` | `67ce624998bda0751979f4066445e110375262c411fa2071719b54a993598a25` | `MAPILLARY_2048_ACQUIRED` |
| DQ-DEV.6.73: resultado del piloto final Direct V3 · `DQ_DEV673_DIRECT_V3_FINAL_PILOT_RESULT.md` | `4e98bb372a109fb2a37a0edf654cf9770e98192e5c1e168ac067a27f9efd001d` | `DIRECT_V3_VALID_STOP_NO_RELIABLE_POSITIVE_DIFFERENCE` |
| DQ-PILOT.1: investigación y diseño de transferencia de DQ-Pilot · `DQ_PILOT1_RESEARCH_AND_TRANSFER_DESIGN.md` | `365e60c2de8c40485460290cef29358b29ff7720cda872db8574f4f675c5ea15` | `OFFICIAL_DQ_PILOT_IMPLEMENTATION_VERIFIED` |
| DQ-PILOT.2: adquisición y preflight ARM64 de DQ-Pilot · `DQ_PILOT2_ACQUISITION_AND_ARM64_PREFLIGHT.md` | `e16f985e4e6e4025889e248f5bc37a761240a4df6889f12bd1ffe1c7f31393a6` | `OFFICIAL_DLGPR_CODE_ACQUIRED_AND_VERIFIED` |
| DQ-PILOT.3: auditoría de almacenamiento y plan de descarga · `DQ_PILOT3_STORAGE_AUDIT_AND_DOWNLOAD_PLAN.md` | `93f7bc3b432643522b9ee8fa95014ce583334474b6159b4a63f76f36e53f0acf` | `NO_SUITABLE_PERSISTENT_DESTINATION_AVAILABLE` |
| DQ-PILOT.4: auditoría Docker para recuperar almacenamiento · `DQ_PILOT4_DOCKER_RECOVERY_AUDIT.md` | `13c08f45dc552b562be0a735e2430f19bc30bf1b35058e11bc703089334b5e68` | `DOCKER_AUDIT_COMPLETE_NO_DELETION_AUTHORIZED` |
| DQ-PILOT.5: resultado de eliminación Docker selectiva · `DQ_PILOT5_DOCKER_REMOVAL_RESULT.md` | `f8d0ba8579830d6130dbb0f889cb7eb54c89e1b687b0e28c73c67c23085d52de` | `AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED` |
| DQ-PILOT.6: auditoría de snapshots BuildKit browser-check · `DQ_PILOT6_BUILDKIT_SNAPSHOT_AUDIT.md` | `a93183f78e9753e2433f01801299bf9589d84502a62ee0f7d635c645e5f97bff` | `BUILDKIT_BROWSER_CHAINS_RECONSTRUCTED` |
| DQ-PILOT.7: resultado de limpieza BuildKit selectiva · `DQ_PILOT7_BUILDKIT_PRUNE_RESULT.md` | `ca3529805ad9e116a9410403823c2cfa77d5d57fa26d2d5044705a1a3532881d` | `TARGET_REACHED` |
| DQ-PILOT.8: descarga y verificación del checkpoint oficial · `DQ_PILOT8_CHECKPOINT_DOWNLOAD_RESULT.md` | `e083cd2782b828661349886b2ff717077c1853e0a471509ca57d0f541819db99` | `CHECKPOINT_WEIGHTS_COMPLETE` |
| DQ-PILOT.9: runtime ARM64 y preflight CPU · `DQ_PILOT9_ARM64_RUNTIME_AND_CPU_PREFLIGHT.md` | `84be83cce88031eecff0f17b0a9f909fb5cde004b2e2ab04b7631a27c35e8225` | `DQ_PILOT_ARM64_RUNTIME_READY` |
| DQ-PILOT.10: primera carga GPU controlada · `DQ_PILOT10_GPU_LOAD_RESULT.md` | `f1c0e6dedc459798f7147cd00c2000eec9eeb4074381c010a2212f977b662029` | `DQ_PILOT_GPU_LOAD_PASS` |
| DQ-PILOT.11: primera generación visual real sobre H27 · `DQ_PILOT11_H27_GENERATION_RESULT.md` | `ff6ffb2fee419af5eb0f0a63ea39897f142bfd1ef873530a55b70c6a1f34d49a` | `DQ_PILOT_H27_GENERATION_EXECUTED` |
| DQ-PILOT.12: corrección del bucle iterativo DialogueVPR · `DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md` | `768dc715a66a7cb1bfc897f58eb61a9a712af98a6e433253c3614c3ccc7968bb` | `ITERATIVE_LLM_CT2L_DQ_PILOT_CONTROLLER_IMPLEMENTED_CPU_ONLY` |
| DQ-PILOT.13: auditoría e integración estática de adaptadores reales · `DQ_PILOT13_REAL_ADAPTER_AUDIT.md` | `5c91b6f38271064a8a52c4f67660fa999adda83aba97e14a79455b23baa11226` | `REAL_ADAPTERS_AUDITED` |
| DQ-PILOT.14: preparación del runtime genérico NVIDIA GB10 · `DQ_PILOT14_GB10_RUNTIME_PREPARATION.md` | `6b29c12a38ab29031f4d3648c37e8dd8c1f8a15bf6b2954c280496e5016cb400` | `GB10_INFERENCE_RUNTIME_PREPARED_CPU_ONLY` |
| DQ-PILOT.15: request y preflight de la validación GPU Fase A · `DQ_PILOT15_GPU_PHASE_A_PREFLIGHT.md` | `e83bf6e1a10c4e6cbe19d177185e94ffb666290151e61a4d0e527eec1250a4ad` | `DQ_PILOT15_GPU_PHASE_A_REQUEST_READY` |
| DQ-PILOT.16: resultado de la validación GPU Fase A · `DQ_PILOT16_GPU_PHASE_A_RESULT.md` | `302c3943043dafaecc7fdc693081d952b51224e5cd64a91d1db5c4012fee6c11` | `GPU_PHASE_A_FAIL_BEFORE_MODEL_LOAD` |
| DQ-PILOT.17: corrección del contrato runtime y preflight profundo · `DQ_PILOT17_RUNTIME_CONTRACT_RECOVERY.md` | `f97e39a5a291705b53200270abd3ef474bee8a406c1fc8ddca8e9738d22f5bdb` | `RUNTIME_MANIFEST_CONTRACT_FIXED` |
| DQ-PILOT.18: validación GPU one-shot del worker corregido · `DQ_PILOT18_GPU_PHASE_A_RESULT.md` | `1769b683b77df0e99f1f7b2147057777f05681c1f55485b32e1daa2c422fe23a` | `GPU_PHASE_A_COMPLETED` |
| DQ-PILOT.19: preparación de inferencia residente · `DQ_PILOT19_RESIDENT_RUNTIME_PREPARATION.md` | `9f9d2edea639000e2adaf64185593dc272e6ee886b2b6a87c02d81412aab2cf4` | `RESIDENT_RUNTIME_PREPARED` |
| DQ-PILOT.20: preparación de Fase B residente con Mapillary real · `DQ_PILOT20_REAL_RESIDENT_PHASE_B_PREPARATION.md` | `e2db942215c538da05cb3beacef365974a3f01fbe038c3220b0dc8cea11ce3ee` | `REAL_MAPILLARY_PANELS_READY` |
| DQ-PILOT.21: resultado de la sesión GPU residente H27/H28 · `DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md` | `0f631942b58a790d665e420643b35750b90546bf4129b12d263cdff7cba9a7df` | `GPU_RESIDENT_PHASE_B_FAIL_PARTIAL` |
| DQ-PILOT.22: persistencia privada pre-validación y auditoría · `DQ_PILOT22_PRIVATE_PERSISTENCE_RECOVERY.md` | `cf384a6bbbff3a5eec44b04c0370e1d77cd5506397dc12ac523776e2b38da93b` | `PRIVATE_RAW_BEFORE_HOST_VALIDATION` |
| DQ-PILOT.23: traducción e integración del bucle iterativo · `DQ_PILOT23_ITERATIVE_PIPELINE_PREPARATION.md` | `66046a935fd9d2d0156339571cadfb1b3504ab5aca7d29466f79dd60cd42672b` | `ITERATIVE_PIPELINE_PREPARED` |
| DQ-PILOT.24: integración web, traducción y calidad de preguntas · `DQ_PILOT24_FRONTEND_TRANSLATION_QUALITY_INTEGRATION.md` | `d23e03e3674ddf09df8082249c027553cdbf5e7ccac99a1de2ce79e6b18828bc` | `FRONTEND_DIALOGUEVPR_CONNECTED` |
| DQ-PILOT.25: ejecución real y orquestación secuencial en GB10 · `DQ_PILOT25_GB10_REAL_EXECUTION_ORCHESTRATION.md` | `de39aeed68cd1cfe929f375756960043d5b210c4baec8ff11b4f6e3b30de989e` | — |
| DQ-PILOT.25: Compose principal y preparación de inferencia real · `DQ_PILOT25_MAIN_COMPOSE_AND_REAL_INFERENCE_PREPARATION.md` | `e3a3ded5aa44c09d36a873e686f8cb5d47d6febc404b8b1bfc3e0a35dbae7607` | `FRONTEND_DEPLOYMENT_READY` |
| DQ-PILOT.26: cartografía restaurada y frontend navegable · `DQ_PILOT26_CARTOGRAPHY_AND_INTERACTIVE_FRONTEND.md` | `8abc0b2fce9b999d5db25ce36eb24e57557da7b7db33fdb76d62953ee27544e0` | — |
| DQ-PILOT.26: estado de revisión humana de traducción · `DQ_PILOT26_USER_TRANSLATION_REVIEW_STATUS.md` | `c2ce36f7e62436b4d68a948038f948ec263a2e88099259297384166029bb189d` | — |
| DQ-PILOT.27: preparación de la primera interacción real · `DQ_PILOT27_FIRST_REAL_INTERACTION_READINESS.md` | `0143611b86de8d58aef58201fb7b47d4bae311b3a4dd2c1188b5efdf372a7714` | `MAP_AND_FRONTEND_READY` |
| DQ-PILOT.28: mapa vivo y preparación del primer piloto · `DQ_PILOT28_LIVE_MAP_AND_FIRST_PILOT_PREPARATION.md` | `d9a74b76424c2749d6a8e0d8f31440df8d9eeafce8c9b98f9a399035222035e6` | — |
| DQ-PILOT.31 — Auditoría del contrato Qwen E0 · `DQ_PILOT31_QWEN_E0_CONTRACT_AUDIT.md` | `f06d576c6ef8119a437f0a7b0eb148892c076d2b1094fd7097c0473126fff843` | — |
| DQ-PILOT.32 — Worker y lanzador exclusivos para Qwen E0 · `DQ_PILOT32_QWEN_E0_EXECUTION.md` | `1cd2fe8e1722262eba04ab7ff745fd74293dab7146853cfbfb0691038ce2d03b` | — |
| DQ-PILOT.33 — Diagnóstico pasivo del fallo de swap de Qwen E0 · `DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md` | `21ef61376660328277256f5dc8ba412c78791eb76f508382bd8c3c61c7259f6d` | — |
| DQ-PILOT.34 — Instrumentación implementada y diagnóstico del swap GB10 · `DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md` | `6041e6a06790e7be40fdbb6b835bc83d59d59454d06441d3c49544d375d0a9e7` | — |
| DQ-PILOT.35 — Resultado real del segundo intento Qwen E0 · `DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md` | `0cb3f6e50c9adab805303fbeffb2aefd2dbb6e897f3813100eda394d4239f797` | — |
| DQ-PILOT.35 — Segundo intento Qwen E0 preparado y pendiente de autorización · `DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md` | `5756acb352330a033c32cfc64591ca5771d73f3f056bc121643ccf170fbd81d6` | — |
| DQ-PILOT.36 — Reclaim observado y propuesta mínima de desbloqueo Qwen E0 · `DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md` | `3fd1d8d33975769a3f5389f5640f9e66af9fff994e182067bfcc17ab4c8b6f4d` | — |
| DQ-PILOT.37 — Política B implementada y validada en CPU · `DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md` | `05fe3ffaa81588735f8f3d1b25c9572902578886b79bc3f5d8031aef078769a3` | — |
| DQ-PILOT.38 — Intento 3 Qwen E0 preparado con política B · `DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md` | `f02c06a49097880a95a7c8bc9c0e57b4bc543c15276874f21fc3a59c7e5141d8` | — |
| DQ-PILOT.38 — Resultado real del tercer intento Qwen E0 · `DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md` | `b3d43cc61d11382442b626b87a05a6f4016a9ae801dc2e6b2982f1ed423b5129` | — |
| DQ-PILOT.39 — Diagnóstico PSI del tercer intento Qwen E0 · `DQ_PILOT39_QWEN_E0_PSI_REVIEW.md` | `33ae467f4ec6770f4c9bdc23a3c573d3c247352e15f546cb0f9410701bd9c57c` | — |
| DQ-PILOT.40 — Carga de Qwen3-8B: materialización secuencial experimental · `DQ_PILOT40_QWEN_E0_LOAD_REVIEW.md` | `af8632f922f5388d12283d64c52f2a52cd7e72237fed43d37220aaf988db0454` | — |
| DQ-PILOT.45 — Integración interactiva sin GPU · `DQ_PILOT45_INTERACTIVE_INTEGRATION.md` | `a8f978ddfa7f6f684f58c55eb66d5a1bd55179c410e2e5f808ac50416a037f72` | — |
| DQ-PILOT.46 — Resultados supervisados en FastAPI, validación CPU · `DQ_PILOT46_SUPERVISED_RESULTS.md` | `9690ba93ecd0c3bcb80a819e35d363c9f0dac337a92e85f3831e82f392e127bc` | — |
| DQ-PILOT.47 — Paquete E0 preparado; ejecución pendiente de autorización · `DQ_PILOT47_QWEN_E0_PACKAGE.md` | `23c0ff89946d3a28d9a0c15202aae436227559d4778c95a3cb2b6f544d6fe3a1` | — |
| DQ-PILOT.48 — Ejecución condicionada de Qwen E0 · `DQ_PILOT48_QWEN_E0_RESULT.md` | `02f2c2ef21770b9bca48af69ba7bf94cb5ecc3e22fca491db60283c1b600a820` | — |
| DQ-PILOT.49 — ¿Aparece el PSI de los STOP sin Qwen? · `DQ_PILOT49_PASSIVE_MEMORY_COMPARISON.md` | `08c0ab47ef47482a45380270a5e2ef44a16f30d1ede4364ab7efa550a31d8bf3` | — |
| DQ-PILOT.50 — Presión transitoria de memoria y decisión sobre Qwen E0 · `DQ_PILOT50_E0_MEMORY_DECISION.md` | `059b3367ccbdf1feba55342c12895fb8920c67aa997016312c7dd9db75f45896` | — |
| DQ-PILOT.51 — Reproducción local de CT2L y DialogueVPR oficiales · `DQ_PILOT51_HISTORICAL_REPLAY.md` | `e0d8d64392bd5357f9b85a371a2a6f746d396838a12a6fd075c0b8fbac67d52b` | — |
| DQ-PILOT.52 — Pregunta visual supervisada y bucle E0–E3 · `DQ_PILOT52_SUPERVISED_DIALOGUE.md` | `ea3129b7cde90a8a2f251390e8abceb289c272c486ecb14ef9a1bfecf1fb156d` | — |
| DQ-PILOT.53 — Worker oficial y supervisión por etapas en CPU · `DQ_PILOT53_SUPERVISED_WORKER_CPU.md` | `074055595099662ea0a249beb80006275674e1f5b67c5e7d7abf02c5f7d6e77f` | — |
| Cancelación de sesión DQ-Pilot `4871bc5c` · `DQ_PILOT_CANCELLED_SESSION_4871BC5C.md` | `3d3db927077217275cb9b636e5a6c3c5d49a93edcd4354f7f88031457c8cafa4` | — |
| Preparación de evaluación DialogueVPR y DQ-Pilot · `DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md` | `3ca6dd38dd41ba64c67a386f724da598a5855a24a41e9b30ba3e6a462ea57641` | `ATLAS_DIALOGUE_IMPLEMENTED` |

Total de documentos históricos indexados **140**.

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-piloto-autónomo-y-entrega-a-osm"></a>

#### Piloto autónomo y entrega a OSM

| Evidencia | Alcance |
|---|---|
| [Cierre real E0–E3](../../../docs/TFG_COMPLETION_ROADMAP.md#2026-11-26--cierre-funcional-real-de-dialoguevpr-e0e3) | Cuatro rankings exhaustivos y reservas Top-50. E1/E2 asistidos y E3 aprobado manualmente. Fixture de solo lectura para el handoff. |
| [E0 y preflight de Q1](../../../docs/EXPERIMENTS.md#2026-11-26--crosstext2loc-e0-y-preflight-de-dq-pilot-q1) | Q1 preparada con abstención y 10/10 fotos. Preflight vivo bloqueado por CUDA ajena el 27 de noviembre. Cero generaciones Q1. |
| [Proyector del MVP](../../../backend/atlas_api/dialogue_handoff.py) y [pruebas](../../04_integracion_ia/DialogueVPR/tests/test_dialogue_handoff.py) | Preservación offline de rankings, cosenos, manifiestos y reserva. |
| Piloto autónomo | Pendiente de salida nativa, postflight y estado SSE. Incorporar evidencia de interacción humana cuando exista. |
| [H26, parada real de CT2L E0](../../../docs/EXPERIMENTS.md#2026-11-28--crosstext2loc-e0-de-h26-detenido-por-memoryguard) | Autorización individual delegada, aviso y parada de MemoryGuard, postflight y comprobación Chromium de MapLibre, recarga y SSE. Ranking y Q1 pendientes. |
| [H26, recuperación real de E0](../../../docs/EXPERIMENTS.md#2026-11-28--recuperación-de-h26-con-transferencia-textual) | Transferencia de la torre textual, ranking exhaustivo, reserva Top-50, dos terminales de Q1 con liberación y Top-10 comprobado en Chromium. |
| [H26, Q1 con 8/1](../../../docs/EXPERIMENTS.md#dq-pilot-q1-de-h26-con-paralelismo-81) | Preflight y perfil efectivo, encoder visual, prefill, telemetría de hilos, parada global y postflight. Top-10 persistido en revisión 60. |

<a id="04-integracion-ia-dialoguevpr_evidence_catalog-abstención-automática-excluida-del-alcance-final"></a>

#### Abstención automática excluida del alcance final

| Evidencia archivada | Resultado e interpretación |
|---|---|
| [Contrato v1, compacto v2 y ajuste al testigo](../../../docs/EXPERIMENTS.md#2026-11-27--cierre-del-experimento-de-abstención-automática) | La motivación era evitar rondas de escaso contraste. Dobles conformes, una salida XML incompleta y dos preguntas con referencia interna. Sin estimación de utilidad o falsas abstenciones. |
| [Parada con generación histórica](../../../docs/EXPERIMENTS.md#2026-11-27--q1-histórica-interrumpida-por-memoryguard) | `STOPPED_MEMORY` con abstención desactivada. Presión transitoria registrada y origen exacto indeterminado. |
| [Protocolo histórico H36](../../../fases/05_experimentos/DialogueVPR/config/dialogue_abstention_pilot.json) | Cancelado antes de sellar, autorizar o ejecutar el piloto de abstención. El protocolo original queda como evidencia. |
| [Decisión definitiva](../../../docs/DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr) | Prompt histórico con abstención desactivada y cierres voluntario, por máximo de rondas y técnico. |

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 50 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-dialoguevpr-optimization-plan"></a>Optimización de DialogueVPR · `DIALOGUEVPR_OPTIMIZATION_PLAN.md` · `f95fa54d83f2`
- <a id="hist-dialoguevpr-scientific-audit"></a>Auditoría científica de DialogueVPR FreeText-v1 · `DIALOGUEVPR_SCIENTIFIC_AUDIT.md` · `4fa7226e2801`
- <a id="hist-dialoguevpr-visual-generative-build"></a>BUILD de DialogueVPR visual generativo · `DIALOGUEVPR_VISUAL_GENERATIVE_BUILD.md` · `fba075ce2ca8`
- <a id="hist-dialogue-adaptive-v2-validation-plan"></a>Validación mínima de DialogueVPR adaptativo v2 · `DIALOGUE_ADAPTIVE_V2_VALIDATION_PLAN.md` · `e3861ebabda3`
- <a id="hist-dialogue-final-visual"></a>Cierre supervisado de DialogueVPR con reranking visual · `DIALOGUE_FINAL_VISUAL.md` · `3ecfe320fef9`
- <a id="hist-dialogue-v3-first-real-session"></a>Preparación de la primera sesión visual real · `DIALOGUE_V3_FIRST_REAL_SESSION.md` · `3d032d7406ba`
- <a id="hist-dialogue-v3-phased-runtime"></a>Runtime por fases de DialogueVPR v3 · `DIALOGUE_V3_PHASED_RUNTIME.md` · `11adc8ca8896`
- <a id="hist-dq-dev1-dialoguevpr-paired-evaluation-readiness"></a>DQ-DEV.1: readiness de trayectorias DialogueVPR y evaluación pareada · `DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md` · `6ae6f771770c`
- <a id="hist-dq-dev2-generic-dialogue-runner-readiness"></a>DQ-DEV.2: runner genérico DialogueVPR y readiness H26 · `DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md` · `6664f80015c7`
- <a id="hist-dq-dev3-h26-exhaustive-retrieval-results"></a>DQ-DEV.3: ejecución controlada CT2L de H26 · `DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md` · `00f5d2626ce6`
- <a id="hist-dq-dev4-ct2l-failure-diagnosis-and-recovery-readiness"></a>DQ-DEV.4: diagnóstico CT2L y readiness de recuperación A0 · `DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md` · `e3f7957d9d4d`
- <a id="hist-dq-dev51-ct2l-ranking-validator-correction"></a>DQ-DEV.5.1: corrección del validador CT2L · `DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md` · `9507b6e359be`
- <a id="hist-dq-dev52-h26-a0-execution-result"></a>DQ-DEV.5.2: ejecución H26 A0/R0 con supervisor V3 · `DQ_DEV52_H26_A0_EXECUTION_RESULT.md` · `5f49aafebf28`
- <a id="hist-dq-dev53-cvg-git-runtime-fix-and-a0-readiness"></a>DQ-DEV.5.3: corrección Git CVG y readiness A0 · `DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md` · `471a114b6546`
- <a id="hist-dq-dev54-h26-a0-recovery-result"></a>DQ-DEV.5.4: resultado de recuperación H26 A0/R0 · `DQ_DEV54_H26_A0_RECOVERY_RESULT.md` · `52bc7ac9f1a0`
- <a id="hist-dq-dev55-docker-resource-release-and-ct2l-readiness"></a>DQ-DEV.5.5: liberación Docker y readiness CT2L · `DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md` · `7ee818045b85`
- <a id="hist-dq-dev56-h26-a0-post-resource-release-result"></a>DQ-DEV.5.6: resultado H26 A0/R0 tras liberar recursos · `DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md` · `324d7f8a1642`
- <a id="hist-dq-dev57-h26-a2-r1-execution-result"></a>DQ-DEV.5.7: publicación CT2L y resultado H26 A2/R1 · `DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md` · `ce7e9756eb41`
- <a id="hist-dq-dev58-h26-a2-r2-execution-and-ranking-comparison"></a>DQ-DEV.5.8: H26 A2/R2 y comparación descriptiva · `DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md` · `74457e36697f`
- <a id="hist-dq-dev59-h26-bundle-and-cohort-readiness"></a>DQ-DEV.5.9: bundle H26 y readiness de cohorte · `DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md` · `a1ce1f06c79b`
- <a id="hist-dq-dev5-h26-a0-docker-retrieval-result"></a>DQ-DEV.5: resultado del preflight H26 A0/R0 · `DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md` · `ff8b81b23f73`
- <a id="hist-dq-development-flexible-batch"></a>Primer par development Flexible–Batch · `DQ_DEVELOPMENT_FLEXIBLE_BATCH.md` · `19071cebfaff`
- <a id="hist-dq-e2-functional-validation"></a>Q2 asistida y E2: interpretación completada, CT2L detenido · `DQ_E2_FUNCTIONAL_VALIDATION.md` · `143f4e933498`
- <a id="hist-dq-e2-ranking-and-q3"></a>CT2L E2 con carga directa y panel de Q3 · `DQ_E2_RANKING_AND_Q3.md` · `4cef1c29ebc9`
- <a id="hist-dq-e3-functional-closure"></a>Cierre funcional de DialogueVPR E0–E3 · `DQ_E3_FUNCTIONAL_CLOSURE.md` · `6e9198cd59ea`
- <a id="hist-dq-flexible-offline"></a>DialogueVPR Flexible y primer experimento CPU · `DQ_FLEXIBLE_OFFLINE.md` · `c077d687e083`
- <a id="hist-dq-flex-e1-multivisual"></a>Resultado E1 de concisión y preparación multivisual · `DQ_FLEX_E1_MULTIVISUAL.md` · `f10bb9b9f09c`
- <a id="hist-dq-flex-es-concise-01"></a>DialogueVPR en CPU y cierre provisional de GPU · `DQ_FLEX_ES_CONCISE_01.md` · `0f72e077397e`
- <a id="hist-dq-flex-es-concise-stop-01"></a>FLEX-ES-CONCISE-STOP-01 E1 · `DQ_FLEX_ES_CONCISE_STOP_01.md` · `927d2bf0562f`
- <a id="hist-dq-flex-es-e1-resultado"></a>Resultado de FLEX-ES-CONCISE-01 E1 · `DQ_FLEX_ES_E1_RESULTADO.md` · `aa3537f0f033`
- <a id="hist-dq-flex-es-stop-e1-resultado"></a>Resultado FLEX-ES-CONCISE-STOP-01 E1 y plan multivisual B · `DQ_FLEX_ES_STOP_E1_RESULTADO.md` · `be76086d414a`
- <a id="hist-dq-g1-pinned-diagnosis"></a>G1 GB10: diagnóstico y carga con búfer pinned · `DQ_G1_PINNED_DIAGNOSIS.md` · `34125589984c`
- <a id="hist-dq-iterative-context-validation"></a>Redundancia de Q2 y validación del historial iterativo · `DQ_ITERATIVE_CONTEXT_VALIDATION.md` · `43a248f02dcc`
- <a id="hist-dq-multivisual-b-resultado-c-plan"></a>DialogueVPR multivisual B y plan C · `DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md` · `0bfe32c32884`
- <a id="hist-dq-multivisual-c2-plan"></a>Plan ejecutable C2 · E1 Top-10 × dos fotografías · `DQ_MULTIVISUAL_C2_PLAN.md` · `8a976b022d8e`
- <a id="hist-dq-multivisual-cierre"></a>Cierre de la experimentación multivisual de DialogueVPR · `DQ_MULTIVISUAL_CIERRE.md` · `07a49685ff6f`
- <a id="hist-dq-multivisual-c-resultado"></a>DialogueVPR multivisual C y selección de perfil · `DQ_MULTIVISUAL_C_RESULTADO.md` · `08cda48837cf`
- <a id="hist-dq-q1-diagnostic"></a>Q1 de DialogueVPR: diagnóstico preparado sin inferencia · `DQ_Q1_DIAGNOSTIC.md` · `a20e63756c57`
- <a id="hist-interactive-dialogue-mvp"></a>MVP de geolocalización interactiva adaptativa · `INTERACTIVE_DIALOGUE_MVP.md` · `4324def180e6`
- <a id="hist-acreditacion-generacion-punto-4"></a>DialogueVPR en 8080 · Generación libre de DQ-Pilot · `ACREDITACION_GENERACION_PUNTO_4.md` · `21abc8f9b9b8`
- <a id="hist-alcance-exterior-punto-4"></a>DialogueVPR y elegibilidad exterior · `ALCANCE_EXTERIOR_PUNTO_4.md` · `1f8031589c24`
- <a id="hist-cierre-funcional-1211"></a>Última intervención en DialogueVPR y continuidad del TFG · `CIERRE_FUNCIONAL_1211.md` · `e6343e928d08`
- <a id="hist-comparacion-exterior-punto-4"></a>Comparación de generación por propiedades en DialogueVPR · `COMPARACION_EXTERIOR_PUNTO_4.md` · `c866df68425d`
- <a id="hist-comparacion-nativa-1212"></a>Comparación final de DQ-Pilot con su formato original · `COMPARACION_NATIVA_1212.md` · `ac356489f144`
- <a id="hist-consolidacion-punto-4"></a>DialogueVPR en 8080 · Consolidación del punto 4 · `CONSOLIDACION_PUNTO_4.md` · `b75598dd5f42`
- <a id="hist-control-paper-1212"></a>Última comprobación de DQ-Pilot a partir del artículo · `CONTROL_PAPER_1212.md` · `5c1d3ad4f0bb`
- <a id="hist-piloto-entidades-punto-4"></a>Validación del registro de observaciones de DialogueVPR · `PILOTO_ENTIDADES_PUNTO_4.md` · `60b60db38753`
- <a id="hist-piloto-seleccion-punto-4"></a>Piloto de continuidad de DQ-Pilot en doce trayectorias de desarrollo · `PILOTO_SELECCION_PUNTO_4.md` · `11107d29cc52`
- <a id="hist-propuesta-contingencia-punto-4"></a>Propuesta para el tercer intento de DialogueVPR · `PROPUESTA_CONTINGENCIA_PUNTO_4.md` · `4549d252a35c`
- <a id="hist-validacion-generativa-sintetica-punto-4"></a>Validación funcional de generación libre de DialogueVPR · `VALIDACION_GENERATIVA_SINTETICA_PUNTO_4.md` · `2052543c9788`

</details>

### Ensayos históricos de generación visual de preguntas

H27 A0/R0 recuperó candidatos a partir de texto español. La serie continuó con el presupuesto JSON y controles de correspondencia visual en H26. Una salida con formato correcto podía preguntar por un referente equivocado. Las repeticiones de desarrollo se conservan con sus fallos.

Serie íntegra en el [archivo de referencia](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas), ruta `fases/05_experimentos/DialogueVPR/Generadores_visuales/README.md`.
