# Dos escenas inéditas para calificación funcional

La autorización del 1 de diciembre de 2026 permitió seleccionar y preparar
escenas de desarrollo. Se eligieron dos fotografías reales ya archivadas. Se
redactaron descripciones nuevas a partir de sus píxeles y se conservaron los
detalles verificables para que Codex responda cuando llegue una pregunta real.
El permiso, las vistas, las referencias, la configuración, los dos planes
nativos E0 y los alcances condicionados están vinculados en un expediente
privado de 99 archivos. [Plan sellado](../.runtime/mvp-general-development/two-development-scenes-20261201/qualification-plan.json) ·
[SHA-256 de los 99 archivos](../.runtime/mvp-general-development/two-development-scenes-20261201/SHA256SUMS).

## Escenas y referencias

| ID | Entorno visible | Descripción inicial |
|---|---|---|
| `dev-7c9f`, Centro | Plaza abierta, arbolado, fachadas de distintas alturas, balcones y ventanas altas rematadas en arco. | Estoy en una plaza amplia. Hay árboles. Destaca un edificio de fachada rojiza. |
| `dev-d4b2`, Retiro | Lámina de agua, chorro vertical, vegetación abundante, orilla y pieza de piedra labrada. | Estoy junto a un estanque. Hay abundante vegetación. Del agua sale una columna alta de agua, con árboles detrás. |

Cada posición de cámara publicada cae en una única celda del catálogo activo
de 1.671 candidatos. Las distancias a las celdas nominales más próximas del
archivo de desarrollo revisado son 259,69 m y 2.076,06 m, respectivamente.
Las dos fotos tienen huellas distintas de las referencias de desarrollo
revisadas y el literal de cada escena se preparó en esta ventana. Los puntos
son referencias nominales del proveedor, con precisión sin verificar.
Las escenas quedan como desarrollo funcional. La custodia de H38–H61, las
50 descripciones definitivas y la admisión científica siguen su propio
protocolo. [Comprobación de pertenencia](../.runtime/mvp-general-development/two-development-scenes-20261201/preparation.json).

La custodia conserva la autoría, la licencia CC BY-SA 4.0, las URL
archivadas, la fecha, la posición publicada y las huellas de las dos
miniaturas. Las vistas del observador se recodificaron con orientación EXIF
aplicada y metadatos retirados. Cada descripción tiene citas vinculadas a
la foto, enunciados observables suplementarios y límites explícitos de
visibilidad. El pipeline recibe únicamente el ID opaco y el literal de
cada escena. El evaluador conserva las referencias semánticas predeclaradas
fuera de esa vista. La anotación es anterior a cualquier salida real y la
identidad de un segundo revisor sigue pendiente.

## Custodia y fotografía

Cuatro procesos descartables, uno por rol, ensayaron la separación de
lectura con Landlock ABI 7. El pipeline leyó seis activos propios y
recibió ocho rechazos `EACCES` al abrir vistas privadas, originales,
referencias y procedencia. El observador leyó dos vistas propias y recibió
doce rechazos al abrir entradas y paquetes del pipeline, fotos candidatas
y archivos de otros roles. Las sondas de evaluación y custodia también
pasaron. El montaje que ejecutará los modelos y el socket autenticado
del observador aún requieren una comprobación equivalente con sus
identidades efectivas. B-11 científico sigue abierto.
[Recibo de aislamiento local](../.runtime/mvp-general-development/two-development-scenes-20261201/role-isolation.json) ·
[Custodia operativa](PGX_CUSTODIA_OBSERVADOR.md).

El observador automático reutiliza el contrato de preguntas, el transporte
con verificación mutua de UID, el adaptador Codex y la caché durable.
La entrada contiene la pregunta, sus aclaraciones, historial literal y
la vista sanitizada. La respuesta usa enunciados respaldados o declara
incertidumbre. Un control de contrato con backend simulado comprobó la
autorización por huella de pregunta, la abstención sustentada y la
reutilización del mismo recibo sin otra llamada. La activación real
requiere el manifiesto del observador, la cuenta y la cuota verificadas.
El máximo preparado es una llamada por pregunta y seis en total, con
120 s propuestos por llamada. El titular queda fuera de las respuestas de
estas dos trayectorias. [Puerto de desarrollo](../scripts/run_development_scene_observer.py) ·
[Contrato](FACTORIAL_SIMULATED_OBSERVER.md#expedientes-privados-e-intercambio).

Se auditaron 64 JPEG Mapillary locales con procedencia y licencia
archivadas. Los 64 archivos únicos pasaron la comprobación por SHA-256,
huella perceptual y calidad contra las dos referencias y sus derivadas.
Se materializó un caché cerrado común para DQ-Pilot y VLM, con las vistas
privadas ausentes y sin cliente de red. La cota de geometría, probando
una celda a la vez, es de 242 de 1.120 celdas en Centro y 219 de 551 en
Retiro con al menos una vista local compatible. La cobertura de cada
Top-10 y la suficiencia de nueve vistas se determinarán sobre el ranking
que realmente salga. [Preparación y auditoría](../.runtime/mvp-general-development/two-development-scenes-20261201/preparation.json) ·
[Fotoexclusión](../src/tfg_phase0/private_photo_exclusion.py).

Si hay déficit, el alcance sucesor usará las asociaciones geométricas
del ranking sellado para identificar únicamente las miniaturas faltantes
en Mapillary. El puerto actual acota doce vistas de hasta 600.000 bytes
por vista, 7,2 MB en el peor caso para las imágenes y cero reintentos.
Se verificará autoría, licencia CC BY-SA 4.0, credencial y cuota antes de
solicitar autorización de adquisición. El coste de la cuenta y el número
real de activos dependen del ranking. La preparación utilizó los JPEG
locales.

## Admisión ciega y oportunidad de cada escena

El comparador `dialogue-proposition-history-v2` cubre cinco proposiciones
del literal español de Centro. Se registraron siete decisiones con
propuestas preparadas offline y se abrió la referencia para puntuarlas
solo después del recibo. Pasaron paráfrasis, omisión, negación,
incertidumbre, cantidad, cambio de referente y el control fuera de
cobertura de Retiro. Los dos montajes del comparador recibieron los
mismos estados y propuestas y produjeron recibos iguales.
[Decisiones](../.runtime/mvp-general-development/two-development-scenes-20261201/pipeline/checks/blind-e0-decisions.json) ·
[Puntuación](../.runtime/mvp-general-development/two-development-scenes-20261201/evaluator/blind-e0-controls-score.json).

En Retiro el comparador congelado reconoce la abundancia de vegetación y
deja dos cláusulas fuera de cobertura, sobre proximidad al estanque y
el chorro con árboles al fondo. Una traducción fiel preparada manualmente
activó `uncovered_literal`. La inferencia E0 de Retiro queda en reserva
porque ese veto se decide sobre el literal de origen. Se conserva el
testimonio íntegro y el caso fuera de cobertura. Si se amplía el
comparador en una tarea posterior, Retiro pasa a servir para desarrollo y
la nueva versión se evalúa con casos inéditos.

En Centro el puerto está preparado para la primera propuesta de Qwen.
Se registrará su decisión antes de consultar la referencia. Un rechazo
o una abstención conserva su causa y el estado. Una admisión permite una
recuperación CT2L y el primer panel cuando haya cobertura. Durante cada
turno real, el evaluador contrastará la novedad, la redundancia,
claridad, referencia observable, literal de respuesta, cambios de
historial, corrección explícita, retiro de unidades y preservación de
hechos. Se reutiliza el mismo puerto de admisión por proposiciones y
se conserva la versión sellada del comparador. La aplicación del
candidato como puerta previa a CT2L deberá verificarse en el montaje
aislado antes del lanzamiento de continuación.

## Matriz de operaciones futuras

| Componente | Escena y operaciones | Dependencia y aceptación | Autorización |
|---|---|---|---|
| Qwen textual E0 | Centro, 1 inicial. Retiro queda en reserva. | Plan nativo byte a byte, Qwen3-8B original, GB10 BF16/SDPA, Python independiente, 462 / 467 tokens de entrada por escena, 256 de salida, contexto 40.960, watchdog 240 s y cgroup de 32 GiB. La decisión se sella antes de abrir la referencia. | Solo Centro, un lanzamiento sobre su SHA-256 y condicionado a custodia efectiva y preflight DQ56. |
| CrossText2Loc | Una búsqueda por texto admitido, incluida la actualización si procede. | Consulta inglesa y terminal Qwen admitidos. Perfil independiente GB10 FP32, permiso TF32 de cuBLAS, originales, 1.671 cosenos, Top-50/10, contexto 300, watchdog 240 s y cgroup de 24 GiB. El adaptador conocido del montaje ampliado usa Docker y el supervisor independiente acreditado liga el E3 histórico. Se materializará el sucesor para consulta nueva con el perfil calificado. | Una autorización por entrada y alcance sucesor sellado. |
| DQ-Pilot | Una pregunta por ronda que pueda aportar información. Hasta Q3. | Panel `B_adaptive` de 9–10 vistas Mapillary únicas, exclusión, ranking e historial. Original, GB10 BF16/SDPA, entorno independiente y prompts Q1 v2, Q2 v4, Q3 v5. Máximo 1.024 tokens, watchdog 300 s, cgroup 32 GiB. Validar claridad, novedad, referente y liberación. | Una por pregunta con panel y entrada sellados. |
| Observador Codex | Una llamada por pregunta admitida, si la necesita. | Identidad, vistas privadas, presupuesto, socket y permiso ligados al SHA de la pregunta. Devuelve literal respaldado o incertidumbre y conserva consumo. | Una por solicitud con huella exacta. |
| Qwen de continuación | Una actualización por respuesta admitida. | Literal e historial activo. Mismo modelo, entorno, guardas y límite de 256 tokens que E0. Cotejar corrección, referentes, cantidades, negación y conservación. | Una por alcance de actualización con pregunta, respuesta y estado sellados. |
| F5.3 determinista, OSM y Top-10 | Primer cierre real que reúna evidencia, un recorrido CPU. | Testimonio, cobertura, validación común, geometrías Top-50, OSM EPSG:25830, publicación y agrupamiento. Watchdog supervisor de referencia 480 s. Un resultado neutro conserva orden y puntuación de su base. | Un alcance de continuación con el checkpoint real. |
| Selector F5.3 | Una selección GB10 si aparece un menú positivo material. | Las dos descripciones E0 quedan bloqueadas en F5.3 v2 con dos cláusulas pendientes por escena. El testimonio final determinará cobertura y alternativas. Menú, citas, referencia independiente, BF16/SDPA, tokenizer, LMFE, KV hasta 2.139, watchdog 480 s y cgroup 32 GiB. | Una inferencia sobre su SHA-256 propio cuando exista testimonio elegible. |
| VLM real | Un lanzamiento conjunto en el primer handoff postdiálogo elegible. | Centro produce tres claims provisionales en E0 y Retiro uno. La elegibilidad final requiere cierre, reserva Top-50, OSM, deduplicación, geometrías y fotos compatibles. Qwen3-VL-8B-Instruct original, GB10 BF16/SDPA, entorno propio, 4 vistas y 4 claims como máximos, β=0,1, λ=0, Min-Max sobre Top-50, watchdog 480 s y cgroup 32 GiB. | Una sobre el handoff y paquete ejecutable sellados. |

Al preparar cada pregunta se pasará la revisión exacta Q1 v2, Q2 v4
o Q3 v5 mediante el puerto común y se cotejarán los mensajes sellados.
Las etapas en GB10 conservan StageLease, MemoryGuard, DQ56 y ejecución
secuencial. Cada preflight comprueba identidad, exclusión, presupuesto y
recursos vivos. El postflight exige el terminal correspondiente, cgroup
retirado, GPU liberada y recibo de StageLease. El observador y las
operaciones CPU conservan sus propios cierres. Se encadenan solo
checkpoints admitidos. Un caso sin alternativas suficientes conserva el
bloqueo F5.3. Si el primer cierre útil es determinista, el selector
conserva su calificación pendiente y se buscará otro testimonio
independiente que justifique materialmente esa ruta.

El primer Top-10 real con cobertura podrá servir para Qwen, CT2L,
DialogueVPR, OSM, VLM y liberación sin duplicar operaciones. Cada
lanzamiento conserva identidad, autorización y recibo propios. Los
alcances que dependen de salidas nuevas se han sellado como condiciones
previas en [operaciones pendientes](../.runtime/mvp-general-development/two-development-scenes-20261201/qualification-plan.json).
El paquete literal, geométrico y fotográfico efectivo se sellará después
de producir su checkpoint.

## Sellos y siguiente autorización

| Documento | SHA-256 |
|---|---|
| Plan conjunto de preparación | `dd86ea3c3a92c19077440531439863466a32a30a5e3db4304d956f28663f6c8e` |
| Qwen E0 Centro | `a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8` |
| Qwen E0 Retiro, reservado | `223c48b8e20bb7045eb3255ae7054ebdac4d8cafaaff057fb73517048d8835c0` |

La autorización singular identificada es la de Qwen E0 Centro, tras
acreditar la custodia del montaje efectivo y superar su preflight.
La autorización se consume únicamente para esa etapa. Los dos planes
nativos se materializaron y se cotejaron offline. Su comprobación de
recursos en vivo sigue pendiente. [Centro](../.runtime/mvp-general-development/two-development-scenes-20261201/pipeline/dev-7c9f-qwen-e0.scope.json) ·
[Retiro](../.runtime/mvp-general-development/two-development-scenes-20261201/pipeline/dev-d4b2-qwen-e0.scope.json).

## Latencias y conservación

En las operaciones necesarias se registrarán carga, codificación,
generación, preflight, supervisión, postflight, publicación, liberación
y pared de Qwen, CT2L, DQ-Pilot, observador, ambas rutas F5.3, OSM,
VLM y agrupamiento. La vista de buffer CT2L se medirá en una
recuperación necesaria, con igualdad de huellas y el mismo forward.
CPU queda en reserva para CT2L y como dispositivo de F5.3 determinista,
OSM y agrupamiento. Las estimaciones siguen en **64,29 h** y
**24,90 h** hasta contar con mediciones funcionales representativas.

Pasaron 54 regresiones localizadas y un control del caché sobre tres
celdas de prueba con exclusión activa y cero solicitudes de red. La
preparación registró cero cargas de modelo, inferencias, descargas,
reintentos y cambios de host o de 8080. El orden definitivo del
ROADMAP y los alcances acreditados se conservan.

## Comprobación de custodia del 1 de diciembre de 2026

**Qwen E0 Centro quedó bloqueado antes del preflight DQ56.** La autorización
condicionada sobre `a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8`
permanece sin consumir. Se verificaron los 99 archivos del expediente,
incluidos los 64 JPEG, las huellas canónicas de plan y operación y los 30
activos declarados por el plan nativo. El directorio de la operación solo
contenía `pending.json`. [Recibo de custodia](../.runtime/mvp-general-development/centro-e0-custodia-20261201/custody-readback.json).

En `dataai-pgx`, NSS no resolvió `atlas-runner`, `atlas-observer`,
`atlas-custody` ni el grupo IPC previsto. Tampoco existían los árboles de
despliegue, el socket ni la unidad del observador en los gestores de
systemd del sistema y del usuario. La cuenta operadora pudo abrir los
archivos de referencia, procedencia, vista privada y activos del pipeline
sin consumir sus contenidos en la sonda. El código DQ56 vinculado al plan
aísla usuario, red e IPC y bloquea la creación de sockets con Landlock.
Deja la lectura de archivos fuera de esas reglas y carece de un montaje
privado en su bootstrap. Las sondas por rol del expediente siguen siendo
evidencia offline. [Custodia operativa](PGX_CUSTODIA_OBSERVADOR.md) ·
[Aislamiento del plan](../.runtime/mvp-general-development/native-ct2l-text-dq-q3-exact-repeat-20261201/research/dq_pilot56_isolation.py).

El siguiente paso es acreditar el montaje y las identidades efectivas.
Desde el contexto del pipeline, comprobar acceso a la entrada autorizada
y denegación sobre GT, posición, originales y vistas privadas, respuestas
esperadas, anotaciones y referencias semánticas. Desde el servicio del
observador, comprobar acceso a la vista sanitizada y denegación sobre
rankings, candidatos, cosenos CT2L, fotos candidatas y resultados
intermedios. Verificar los grupos, capacidades, montajes, descriptores y
credenciales mutuas del socket. Cualquier intervención en el host requiere
autorización propia. Si el trabajo de aislamiento cambia algún elemento
vinculado al plan nativo, el nuevo alcance requiere un sello y autorización
distintos. [Criterios del montaje](PGX_CUSTODIA_OBSERVADOR.md#acreditación-pendiente-para-el-corpus-público).

Tras acreditar custodia y comprobar de nuevo el sello, DQ56 debe validar
recursos vivos, StageLease, MemoryGuard, intérprete independiente, GB10 y
los límites fijados. La única inferencia autorizada usa Qwen3-8B textual
original, BF16/SDPA, 462 tokens de entrada, hasta 256 de salida, contexto
40.960, watchdog de 240 s y cgroup de 32 GiB. La decisión automática debe
sellar la entrada, la propuesta, las cinco proposiciones de origen, las
proposiciones de salida, el resultado y sus motivos, con los tramos que
sustenten omisiones, contradicciones, referentes, cantidades, negación,
incertidumbre y adiciones. El evaluador podrá entonces cotejar con la
referencia custodiada y registrar acierto de admisión o rechazo, falso
positivo o negativo, cobertura insuficiente o fallo real del modelo. La
admisión depende exclusivamente del comparador congelado. En esta ventana
hubo cero arranques de worker, inferencias, reintentos y descargas. La
referencia de Centro se usó solo para verificar su huella de archivo.
[Comparador y cotejo](../scripts/check_blind_dialogue_admission.py).

### Continuación condicionada de Centro

El alcance ejecutable y el SHA-256 de CT2L dependen de la consulta inglesa
admitida y el terminal de Qwen. El supervisor de calificación actual
está ligado al E3 archivado. El puerto sucesor debe ligar la nueva
consulta, checkpoint original, entorno y huellas del catálogo y los
embeddings. El perfil es GB10 FP32 con permiso TF32 de cuBLAS, Expanded
Positional Embedding, normalización L2, coseno exhaustivo de las 1.671
celdas, reserva `N=50`, `K_dialogue=10` y `K_output=10`. Si el alcance
incluye la medida de la vista de buffer y acredita la equivalencia,
registrar las huellas y el tiempo para evitar la copia de 5.133.312 bytes
con el mismo forward. La prueba offline de igualdad de bytes ya consta.
[Condiciones selladas de CT2L](../.runtime/mvp-general-development/two-development-scenes-20261201/operations/ct2l.preconditions.json) ·
[Medición offline](CT2L_INDEPENDENT_QUALIFICATION.md#perfil-objetivo-aceptado-y-estudio-offline-de-latencia).

El ranking válido habilita la preparación de DialogueVPR. Verificar el
panel de nueve o diez vistas únicas, incluidas las comprobaciones exacta y
perceptual de exclusión. DQ-Pilot original es el único generador, con
Q1 v2, Q2 v4 y Q3 v5, historial compacto y validación automática. Codex
responde como observador aislado tras la admisión de la pregunta. Una
respuesta admitida habilita Qwen textual para actualizar la descripción y
CT2L para la nueva recuperación. Se conservan todos los checkpoints.
Con cobertura insuficiente, se conserva el último ranking admitido.
[Condiciones selladas de DialogueVPR](../.runtime/mvp-general-development/two-development-scenes-20261201/operations/dq_pilot.preconditions.json).

F5.3 condicionado v2 conserva la ruta determinista CPU y el rechazo global.
El selector GB10 requiere un testimonio natural con cobertura, alternativas
materiales sustentadas y validación común. El VLM conjunto se prepara a
partir del primer handoff postdiálogo con afirmaciones y vistas admisibles.
Mantiene Qwen3-VL-8B-Instruct original BF16/SDPA en GB10, entorno
independiente, gate conservador, Top-50, `β=0,1`, `λ=0`, deduplicación
con OSM y fallbacks exactos. H33 y la neutralidad de E3 conservan su propio
alcance. [Condiciones de F5.3](../.runtime/mvp-general-development/two-development-scenes-20261201/operations/f53_selector.preconditions.json) ·
[Condiciones del VLM](../.runtime/mvp-general-development/two-development-scenes-20261201/operations/vlm.preconditions.json).

### Diagnóstico offline de la cobertura de Retiro

Se reprodujo el control archivado `retire_holdout_coverage` con
`dialogue-proposition-history-v2`. Ambos montajes devolvieron
`unresolved / uncovered_literal`, con un único hecho reconocido en ambos
idiomas, abundancia de vegetación. Quedaron dos tramos sin cubrir por idioma
y el checkpoint permaneció vacío. Las listas de omisiones y adiciones están
vacías para el subconjunto interpretable. [Reproducción y seis sondas bilingües](../.runtime/mvp-general-development/centro-e0-custodia-20261201/retire-coverage.json).

| Literal original | Límite reproducido |
|---|---|
| «Estoy junto a un estanque.» | La relación `next_to` existe para dos entidades explícitas del vocabulario cerrado. Aislando ambas variables, fallan «Estoy junto al puente» por el anclaje en primera persona y «La torre está junto al estanque» por el tipo de entidad. |
| «Del agua sale una columna alta de agua, con árboles detrás.» | La gramática de cláusula completa carece de una construcción para el evento de surgimiento y su atributo de altura. La relación `behind` ya existe con referentes explícitos. «Hay árboles detrás» queda fuera porque requiere componer la presencia con una relación elíptica y resolver su anclaje. |

El veto se explica por la gramática, la representación de participantes,
la composición de relaciones y la resolución de referentes. Los dos
tramos son afirmativos y su estructura queda fuera incluso sin negación
ni incertidumbre. La ampliación propuesta consiste en analizar
composicionalmente en ambos idiomas entidades tipadas e identificadas
por turno, el ancla del observador, eventos con origen y atributos
literales y relaciones orientadas con referente verificable. Cada hecho
debe retener su tramo, polaridad, modalidad y cantidad. Una anáfora con
más de un antecedente viable o un tramo sin interpretación conserva
`uncovered_literal`. La composición debe evitar inferir una fuente
artificial, un vínculo hidráulico o una orientación cardinal a partir
del literal.

Una versión candidata exige pruebas de equivalencia bilingüe y pares
mínimos sobre lugar de origen, inversión delante/detrás, sustitución
de entidad, anáfora, altura, cantidad, negación e incertidumbre. Los
casos inéditos deben proceder de otros contextos de desarrollo, con
etiquetas predeclaradas y custodia independiente. Si una versión se
desarrolla usando Retiro, esa escena pasa a ser evidencia de desarrollo
para la versión y se retira de su evaluación ciega. E0 Retiro sigue en
reserva con el veto vigente. [Gramática de escena](../src/tfg_phase0/dialogue_scene_propositions.py) ·
[Comparador sellado](../src/tfg_phase0/dialogue_proposition_history.py).

### Propuesta de autorización compuesta para una trayectoria

El borrador se limita a una escena funcional de desarrollo, un E0 y hasta
tres rondas. Un manifiesto raíz tendría que fijar expediente y partición,
perfiles, código, catálogos y exclusión por huella, límites, roles y las
transiciones permitidas. Las entradas aún desconocidas quedarían ligadas
al producirse mediante el SHA-256 de cada checkpoint padre, operación
hija y recibo. La autorización del manifiesto habilitaría únicamente
esas transiciones y sus límites, una vez acreditada la implementación en
el montaje real.

| Operación candidata | Máximo por trayectoria | Límites propuestos por operación |
|---|---:|---|
| Qwen textual E0 y actualizaciones | 4 | 240 s, 32 GiB, contexto 40.960 y hasta 256 tokens de salida. |
| CT2L | 4 | 240 s, 24 GiB, 300 posiciones de contexto y un forward por texto admitido. |
| DQ-Pilot | 3 | Una pregunta por ronda, hasta dos aclaraciones en su paquete, 300 s, 32 GiB y 1.024 tokens. |
| Codex observador | 3 | Una llamada por pregunta sellada, hasta 120 s y cuota preacreditada. |
| F5.3 selector, si es elegible | 1 | 480 s, 32 GiB y hasta 2.139 posiciones KV, con catálogo y tokens sellados. |
| VLM conjunto, si es elegible | 1 | 480 s, 32 GiB, hasta cuatro vistas y cuatro claims. |
| Cierre determinista, geometría OSM y Top-10 | 1 | CPU, referencia de watchdog de 480 s y publicación ligada a la reserva. |

El máximo propuesto es de 13 lanzamientos locales y tres llamadas del
observador, con cero reintentos, descargas o fallback a CPU para los
modelos GB10. Los watchdogs por operación suman hasta 77 min contando
observador y cierre CPU. Se propone un límite de 90 min para la trayectoria
con margen para preflights y publicaciones. Al alcanzar la cota, se bloquean
nuevos arranques y se completa el cierre y postflight de la etapa en curso. DQ56, StageLease y
MemoryGuard se aplican por etapa secuencial GB10. El observador conserva
identidad y socket propios. El evaluador recibe el resultado sellado
tras la decisión automática y mantiene en custodia sus referencias.
El libro de operaciones reserva cada lanzamiento de forma atómica antes
de armarlo y guarda los estados terminales, el consumo y la liberación.
Una relectura reutiliza el recibo existente. Un intento con resultado
incierto cierra la trayectoria y conserva su traza.

La admisión anterior, el postflight conforme, el presupuesto disponible
y la evidencia requerida habilitan cada transición. Una guarda activada,
una discrepancia de custodia o identidad, un rechazo de texto, pregunta o
respuesta, un panel insuficiente o el agotamiento de presupuesto detienen
la continuación. Las ramas F5.3 y VLM requieren su propio criterio
positivo de elegibilidad. Se preserva el último checkpoint admitido, se
registran las salidas terminales y se aplica la neutralidad prevista cuando
corresponda. La propuesta queda pendiente de autorización expresa y
validación técnica. El procedimiento vigente sigue siendo por operación.

### Registro de latencia

El bloqueo ocurrió antes del preflight vivo y no aporta medidas de la
inferencia. En el lanzamiento futuro, usar marcas monotónicas del
supervisor, worker, admisión y publicación para preflight, arranque,
imports, carga, tokenización, prefill, generación, validación,
persistencia, publicación, cierre, postflight y pared. Las trazas
selladas ya cubren verificación del checkpoint, mapeo, primer token,
generación y liberación. Donde falte una marca independiente, registrar
el intervalo agregado o el dato como indisponible. Para ampliar la
traza del worker haría falta un alcance nuevo. Conservar pico del cgroup,
RSS, memoria CUDA y muestra de memoria del host con sus respectivas
fuentes. Se mantienen 64,29 h sin reutilización factorial y 24,90 h con
reutilización ideal hasta contar con mediciones representativas.
[Inventario previo](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/latency-inventory.json).

## Preparación de custodia y comparador candidato

La propuesta única para la PGX conserva el StageLease de `dataai`,
separa el transporte del supervisor del socket del observador y define
un montaje de lectura por operación DQ56. Las sondas de archivos y
socket se ejecutarán bajo los contextos efectivos de cada rol. El
bootstrap nuevo quedaría vinculado al plan nativo. El alcance histórico
de Centro sigue sellado y el lanzamiento en el montaje propuesto
requerirá un alcance sucesor. [Intervención y aceptación](PGX_CUSTODIA_INTERVENCION.md).

### Retiro como caso de desarrollo

El candidato offline `dialogue-proposition-history-v3-candidate-e0`
conserva las reglas conocidas de v2 y compone entidades tipadas,
anclaje del observador, evento de surgimiento, origen, altura y relación
espacial. Negación y modalidad se comparan como parte de su proposición.
Cada hecho conserva el tramo literal. El candidato conserva
`uncovered_literal` cuando un pronombre o relación elíptica carece de
referente único dentro de la construcción admitida, si hay dos eventos
del mismo tipo o si el alcance de una relación con negación o
incertidumbre queda indeterminado.

Con el literal y la traducción de control de Retiro se reconocen cuatro
proposiciones en ambos idiomas, proximidad al estanque, vegetación
abundante, chorro alto que surge del agua y árboles detrás del chorro.
Los seis controles de Centro conservan sus decisiones. El caso Retiro
sirvió para el desarrollo de esta versión. Los pares técnicos de
regresión cubren otros hitos, medios y eventos, además de dirección,
altura, cantidad, omisión, negación, incertidumbre y ambigüedad. Para la
calificación ciega posterior se necesitan escenas inéditas,
etiquetadas independientemente antes de sellar los casos. Este puerto
candidato está acotado a E0 offline. La política operativa v2 y el veto
E0 de Retiro siguen vigentes. [Gramática candidata](../src/tfg_phase0/dialogue_scene_propositions_v3.py) ·
[Admisión E0](../src/tfg_phase0/dialogue_proposition_history_v3.py) ·
[Regresiones](../tests/test_dialogue_proposition_history_v3.py).

### Alcance compuesto de Centro hasta el handoff

El [borrador de manifiesto](../config/development_centre_trajectory_proposal.json)
tiene SHA-256 `9c33cc4ff6ed4adc556280e6a7941c2581f4259883950a46bc0413a37c849491`.
Contempla hasta cuatro Qwen, cuatro CT2L, tres paneles sobre el ranking
vigente, tres DQ-Pilot, tres llamadas del observador y un handoff.
Son 18 operaciones y 14 llamadas de modelo como máximo, 11 locales
GB10 y tres de Codex. Cada paquete DQ permite una pregunta principal
y hasta dos aclaraciones en la misma respuesta. Hay un máximo de
seis aclaraciones, cero reintentos, descargas y fallback de modelos
a CPU. La suma de los watchdogs es 57 min. El límite propuesto para
nuevos arranques es de 90 min y el cierre en curso conserva su
postflight. El manifiesto de esta trayectoria termina en el handoff.
F5.3, OSM, VLM y adquisición de fotografías conservan sus alcances
propios.

El manifiesto final debe fijar sesión, expediente, partición, perfiles,
versiones, exclusión, evidencia de custodia, presupuesto y vigencia.
La autorización expresa liga el SHA del archivo. Cada alcance derivado
hashea el JSON canónico UTF-8 de contrato, SHA de autorización y
trayectoria, sesión, ranura, hashes ordenados de los recibos padres,
SHA de entrada derivada, SHA del plan nativo y presupuesto. El terminal
liga ese SHA a salida, decisión, recibo nativo y liberación. El
supervisor verifica el linaje y el estado válido antes de emitir cada
permiso. El pipeline reconstruye los campos que consume desde los
artefactos ligados, y no acepta rutas, preguntas ni perfiles arbitrarios
propuestos por el solicitante.

En cada ronda se exige texto admitido, ranking completo liberado,
panel de 9–10 vistas únicas filtradas, pregunta admitida y respuesta
vinculada a esa pregunta. DQ-Pilot usa Q1 v2, Q2 v4 y Q3 v5. El
observador recibe su permiso de sesión automáticamente tras el
terminal de DQ. Se reservan intentos de forma durable y se reanuda
desde recibos válidos. Un veto de texto, panel o respuesta, una guarda,
pérdida de custodia, fallo de presupuesto o identidad, o un intento
con resultado incierto cierra la trayectoria y conserva el último
checkpoint admitido. E0 no se puede consumir dos veces entre esta
propuesta y su permiso singular. El borrador carece de una sesión y un
alcance nativo sucesor aprobados y queda pendiente de autorización.

### Verificación de las 18 operaciones y casos bilingües nuevos

El [alcance compuesto v2](../config/development_centre_trajectory_scope_v2.json)
conserva el borrador anterior y califica tres rondas de preguntas.
Las 11 operaciones GB10 son cuatro de Qwen textual, cuatro de CT2L
y tres de DQ-Pilot. Las siete restantes son tres paneles sobre el
ranking vigente, tres respuestas del observador y un handoff.
Selección de fotos, comprobación de exclusión y formación de panel
pertenecen a cada operación de panel. Admisión, persistencia,
publicación, guardas y liberación se registran dentro de la etapa que
las produce. El handoff liga el texto final, ranking, Top-50,
Top-10 y recibos. No activa F5.3, OSM ni VLM.

DialogueVPR Flexible proyecta cada salida aprobada como una pregunta
principal y hasta dos aclaraciones en el mismo paquete. El observador
recibe las tres partes, si están presentes, en una llamada y devuelve
un literal sustentado, que puede expresar incertidumbre por las partes
sin soporte. Se persiste una respuesta por ronda. Solo esa respuesta
admitida abre una actualización Qwen y una nueva recuperación CT2L.
Hasta seis aclaraciones por trayectoria quedan dentro de tres llamadas
del observador. Una aclaración solicitada después de responder
necesitaría otro alcance. El frontend ordinario conserva su
interacción y la metodología definitiva conserva su política vigente.
[Cadena de huellas](../src/tfg_phase0/pgx_trajectory_scope.py) ·
[Permisos del observador](../src/tfg_phase0/pgx_observer_dispatch.py).

Las pruebas derivaron los 18 alcances en orden y rechazaron terminales
alterados, vetos, ranuras repetidas y sesiones caducadas. La cadena sigue
pendiente de la autorización efectiva, los inventarios por operación y
el coordinador operativo. El nuevo manifiesto queda sin activar.

Los controles bilingües nuevos cubren entidad desconocida, paráfrasis,
evento, relación espacial, referente ambiguo, cambio de cantidad,
negación, incertidumbre, omisión y contradicción. La corrección
explícita conserva el otro hecho bajo v2. V3 sigue limitado a E0
offline y rechaza esa transición como fuera de su puerto actual.
Las etiquetas están separadas de la entrada. Son controles técnicos de
desarrollo. Retiro permanece excluido como evidencia independiente de
generalización de v3. [Entradas](../tests/fixtures/pgx_bilingual_cases.json) ·
[Etiquetas](../tests/fixtures/pgx_bilingual_labels.json).
