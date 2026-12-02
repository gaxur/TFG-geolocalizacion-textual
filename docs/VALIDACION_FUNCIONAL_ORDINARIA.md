# Validación funcional ordinaria mientras se completa Atlas

La evaluación ciega, B-11 científico y la campaña requieren custodia
efectiva. El desarrollo ordinario puede usar entradas sintéticas o
testimonios de desarrollo autorizados y respuestas humanas, con
StageLease, DQ56, MemoryGuard, watchdog y liberación para cada operación
GB10. Los recibos individuales conservan el propósito funcional. Los
alcances de Centro, Retiro, los casos sellados y la cohorte final quedan
fuera de esta vía.

| Bloque | Alcance mínimo y estado |
|---|---|
| Qwen textual | **Sucesor completado en GB10 con liberación verificada.** La admisión automática aprobó la salida y el cotejo independiente señaló una relación de pertenencia añadida. |
| Selector híbrido F5.3 | **Sucesor ejecutado, calificación sintética incumplida.** La generación devolvió la abstención prevista en el esquema y el flujo bloqueó la cobertura. La anotación previa esperaba seleccionar la iglesia. |
| DialogueVPR | **Escena y E0 sellados.** La trayectoria ordinaria fija Q1 v2, Q2 v4 y Q3 v5. El panel B\_adaptive de 9–10 vistas, la recuperación y cada actualización se materializan sobre los terminales admitidos de la misma sesión. |
| VLM postdiálogo | **Condicionado al primer handoff elegible.** Un lanzamiento conjunto Qwen3-VL-8B BF16 en GB10, con handoff ordinario admitido, Top-50 sellado, claim literal verificable y hasta cuatro vistas locales autorizadas. Los handoffs revisados conservan su veto de elegibilidad. |
| Latencias | **Puede avanzar en las próximas operaciones necesarias.** Registrar por separado carga, cómputo, preflight, espera, cierre y publicación. La equivalencia de recuperación CT2L y el ensayo de la vista de buffer ya están registrados. Medir su contribución en una recuperación nueva que se necesite para el diálogo. |
| Frontend | **Puede avanzar ya.** Pasaron 13 pruebas JavaScript locales. La comprobación de las ocho configuraciones puede prepararse en el montaje de pruebas con fixtures, respuestas humanas y publicación bloqueada hasta recibir el terminal. |

El alcance ordinario Qwen tiene SHA-256
`e0fbf3bf49e6f2bc3a82118ed6d2cf160d7bab0656b514a7c8fd6272a138a1fa`.
El paquete incluye la entrada, el plan nativo, el cómputo
offline de tokens y el recibo del intento autorizado.
[Alcance Qwen](../.runtime/mvp-general-development/ordinary-validation-scopes-20261202/qwen.scope.json) ·
[Calificaciones pendientes](QUALIFICACIONES_REALES_PENDIENTES.md) ·
[Latencias CT2L](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-trazado-en-gb10).

Se mantiene la primera opción de GB10 secuencial con Qwen textual y DQ-Pilot
en BF16, CT2L en FP32 con TF32 permitido y Qwen3-VL-8B en BF16. El selector
híbrido usa GB10. F5.3 determinista, OSM y agrupamiento conservan CPU.
La evidencia de esta vía se incorpora al ROADMAP como comprobación del
funcionamiento, con B-11 y las 400 ejecuciones aún sujetos a custodia,
calibración y autorización. Se conservan 64,29 h sin reutilización y
24,90 h de reutilización ideal como estimaciones provisionales.

## Qwen textual E0 del 2 de diciembre de 2026

Qwen3-8B original `b968826d9c46dd6066d109eabc6255188de91218` usó el entorno
independiente, BF16 y SDPA. El plan fijó 456 tokens de entrada, 256 de salida,
240 s y 32 GiB de cgroup. MemoryGuard vetó el lanzamiento 0,634 s después de
la marca de inicio de prefill. Registró PSI del host de 0,36 % frente al límite
de 0,10 % y un incremento de 15.502 en cada contador de reclaim directo.
El cgroup muestreado alcanzó 1.460.240.384 bytes de memoria corriente y la
salida registró SIGTERM sin OOM. La reconciliación de la misma invocación
acreditó proceso cerrado, cgroup retirado, ausencia de PID CUDA y StageLease
libre. [Recibo y métricas](../.runtime/mvp-general-development/ordinary-validation-scopes-20261202/result.json).

La admisión del adaptador ordinario en modo `general` intenta primero
`dialogue-plaza-observations-v1` y recurre a `dialogue-general-append-v1`.
El plan nativo sella `dialogue_text_blocks.py`. El módulo de políticas
`dialogue_append_admission.py` quedó registrado antes de ejecutar con
SHA-256 `fb315ffc351ea204311f2c786a40739a0e6e4c3c225ffc111a31552dd4be6d3b`.
El ensayo sintético quedó sin propuesta y sin decisión automática de
admisión. El recibo marca como no observables la fidelidad, las proposiciones,
los referentes, las cantidades, las relaciones espaciales, la negación, la
incertidumbre, las omisiones, las contradicciones y las adiciones. El texto
de referencia exige dos arcos y circunscribe la negación de la torre a su
visibilidad desde el observador. La validación científica ciega conserva su
comparador y protocolo de custodia. [Recibo y código de admisión](../.runtime/mvp-general-development/ordinary-validation-scopes-20261202/result.json).

| Fase medida | Segundos |
|---|---:|
| Preflight vivo | 8,285 |
| Arranque de unidad y armado | 0,152 / 0,035 |
| Desde armado hasta el inicio de la verificación, incluido arranque de Python e imports | 1,707 |
| Verificación del checkpoint | 9,141 |
| Inicialización CUDA | 0,157 |
| Mapeo de los 399 pesos | 0,355 |
| Desde pesos mapeados a inicio de prefill, incluida la tokenización de entrada | 0,023 |
| Desde inicio de prefill hasta la muestra de veto | 0,634 |
| Cierre del worker, postflight inicial y postflight de reconciliación | 1,023 / 8,165 / 8,166 |
| Pared hasta el terminal inicial | 30,359 |

Imports y tokenización forman parte de intervalos compuestos. El worker
alcanzó el prefill y dejó cero tokens persistidos. Quedan sin medición
el prefill completo, la decodificación, los tokens por segundo, el pico
del asignador CUDA, la validación y la persistencia de propuesta. El
inicio de la reconciliación ocurrió en una ventana separada. El mapeo
comparable de E0 histórico fue 0,289 s. La pared API y la decodificación
de ese E0 completo tienen distinto alcance. [Inventario histórico](QUALIFICACIONES_REALES_PENDIENTES.md#inventario-de-latencias).

## Calificación híbrida F5.3

El caso sintético fija el referente de «Estoy junto a ella» entre una
estación y una iglesia. La frase «Estoy junto a la iglesia» identifica
el referente de la proximidad. La referencia previa se conserva fuera del
worker e incluye las citas, la negación, la incertidumbre y las condiciones
de admisión. La autoría del caso y de la anotación corresponde a la misma
preparación, con la anotación independiente de la inferencia.
[Anotación](../.runtime/mvp-general-development/f53-selector-synthetic-inputs-20261202/annotation.json).

F5.3 condicionado v2 materializó dos alternativas y abstención. La
sonda offline verificó 215 tokens de entrada, 23 de presupuesto de
salida, caché estática de 238 y rechazo de omisiones, claves repetidas,
EOS prematuro y selecciones fuera del menú. El alcance exige un lanzamiento
GB10 con StageLease, MemoryGuard, DQ56, BF16, SDPA y watchdog de 480 s.
La calificación cotejará terminal, liberación, cobertura y concordancia
con la anotación. SHA-256 pendiente de autorización singular
`5ec14ca284bdeba2199259c0e17efa6f5c307aba0c91abeec6095436f59c8b41`.
[Alcance ejecutable](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-20261202/scope.json).

## Escena ordinaria y handoff

La entrada describe un espacio pavimentado y una cruz de piedra sobre
un pedestal. Se usó una foto pública local pendiente de admisión en el
archivo previo de calibración. En este recorrido figura como material
de desarrollo. La vista del observador se recodificó y quedó excluida
del pool de candidatos mediante hashes exactos y perceptuales. El pool
contiene 64 JPEG locales verificados, con autoría y licencia. La cobertura
del panel queda por comprobar con el ranking de la sesión.
[Escena y evidencias](../.runtime/mvp-general-development/ordinary-dialogue-scene-20261202/trajectory.scope.json).

El E0 de la escena tiene 458 tokens de entrada, un máximo de 256 de salida
y un plan nativo listo para cotejo vivo y autorización propia. Su SHA-256 es
`057317346fce3e6ffc92df6129bf0a71a46a5f5b5ce62217a1c5543058bd9597`.
El alcance condicionado fija un máximo de 18 operaciones y 11
lanzamientos GB10 secuenciales. Las autorizaciones de etapas posteriores
requieren sus paquetes y los recibos admitidos de los padres. El observador
funcional puede usar la vista local para contestar una pregunta real de
DQ-Pilot y declarar incertidumbre cuando se agote la evidencia visible.
[E0 ordinario](../.runtime/mvp-general-development/ordinary-dialogue-scene-20261202/e0.scope.json) ·
[Trayectoria condicionada](../.runtime/mvp-general-development/ordinary-dialogue-scene-20261202/trajectory.scope.json).

El primer handoff con claims admisibles habilitará el alcance Qwen3-VL-8B-Instruct
GB10 BF16 SDPA con worker conjunto, Top-50, beta 0,1, lambda 0,
normalización vigente, gate conservador y hasta cuatro vistas locales.
El E3 previo conserva su fallback neutro. [Política del worker conjunto](QUALIFICACIONES_REALES_PENDIENTES.md#qwen3-vl-8b-después-de-dialoguevpr).

## Calificación F5.3 del 2 de diciembre de 2026

El titular autorizó un lanzamiento bajo
`5ec14ca284bdeba2199259c0e17efa6f5c307aba0c91abeec6095436f59c8b41`.
El alcance, 51 activos y anotación previa coincidieron. Se comprobó que
StageLease estaba libre y que la operación carecía de claim anterior.
El preflight vivo y el preflight del supervisor fueron conformes. El
worker aislado ejecutó GB10 BF16 SDPA en el entorno independiente y
llegó al prefill con 215 tokens. Verificó la caché estática de 238 y
el presupuesto de 23 tokens de salida. [Alcance original](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-20261202/scope.json).

El veto se observó 0,964 s después de `prefill_start`. En el
intervalo decisivo hubo 0,18 % de PSI global `avg10` y 0,00 % local.
Los totales crecieron 27.086/27.051 µs globales y 7.210/7.210 µs
locales. Reclaim directo global +136/+136 páginas sin reclaim directo
local, con seis major faults en el host y en el grupo. El último RSS
medido fue 1.148.812 KiB, con unos 88,27 GiB disponibles en la muestra
decisiva. No se midió el pico del asignador CUDA. El veto terminó
el único worker con SIGTERM y sin OOM ni swap I/O observados.
El postflight inicial conservó 0,18 % global. La reconciliación de
la misma unidad acreditó PID 0, cgroup retirado, cero PIDs CUDA
y StageLease libre.
[Recibo funcional](../.runtime/mvp-general-development/validation-resumption-20261202/f53-functional-outcome.json).

Ambas políticas dieron 15 OK y un STOP en la misma muestra.
La observación en sombra se hizo después del terminal con el monitor
sellado por DQ56. La cualificación queda censurada. Selección,
resolución del referente, fidelidad, citas, negaciones, incertidumbre,
ausencia de invenciones, expansión, validador común y acuerdo con la
anotación permanecen sin observación. El control offline con la
referencia positiva conserva su propio resultado. Esta operación es
funcional y sintética. Se consumió un intento y hubo cero reintentos
o fallback. [Replay en sombra](../.runtime/mvp-general-development/validation-resumption-20261202/f53-memoryguard-shadow.json).

## Sucesor de Qwen textual E0

El sucesor crea identidad de sesión y operación nuevas, enlaza el
terminal censurado anterior y conserva caso sintético, plantilla,
secuencia exacta de 456 tokens, máximo de 256 de salida, BF16 SDPA,
entorno independiente, watchdog 240 s, cgroup 32 GiB y DQ56 v4. El plan
conserva los activos sellados del predecesor. El resultado previo es
trazabilidad de un intento consumido. Al sellarse, el sucesor quedó
pendiente de autorización singular y preflight vivo.

SHA-256 `a2400b998fe06df77c23f4af82e40503e0db95dab66199a2e8ec561c2e79782c`.
[Alcance sucesor](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/scope.json) ·
[Preparación offline](../scripts/prepare_ordinary_qwen_successor.py).

`dialogue-plaza-observations-v1` compara observaciones reconocibles de
plaza y tiene prioridad en modo general. El control con dos bancos pasó
por esa rama. `dialogue-general-append-v1` aporta comprobaciones de
estructura, vinculación, duplicados exactos y algunas señales de
contradicción o polaridad. La fixture literal del puente y las
cuatro alteraciones de cantidad, atributo, alcance de negación
o relación pasaron por la admisión general. El comparador
`dialogue-proposition-comparison-v1` es diagnóstico y devolvió
`unresolved` en las cinco por cobertura insuficiente del vocabulario.
La aceptación funcional exige cotejo literal por proposición frente a
la referencia sellada, aun cuando el flujo registre admisión general.
El puente de piedra, los dos arcos y la falta de visibilidad de la
torre son controles previos al resultado real.
[Controles y referencia semántica](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/admission-offline.json).

### Resultado del lanzamiento autorizado

El SHA-256 del sucesor, los 30 activos nativos y la secuencia exacta de
456 IDs coincidieron. Se reutilizó el criterio de ventana pasiva ya
probado en DQ-Pilot, con 31 muestras cada 2 s y un tope de 63 s. La
ventana concluyó en 60,097 s con `pass_clean`, entre 89,33 y 89,48 GiB
disponibles. PSI `avg10`, `avg60` y `avg300` se mantuvieron en 0,00 %
global. Los contadores de PSI, reclaim directo, swap I/O y OOM quedaron
estables. La swap ocupada fue 15,99 GiB. La observación y el preflight
confirmaron StageLease libre, ausencia de CUDA ajena, modelos Ollama y
operaciones incompatibles, y eliminación de los cgroups de los dos vetos
anteriores. El supervisor repitió su preflight sellado antes del claim.
[Ventana pasiva](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/ordinary-run/operations/fd13bc0e-ba3b-4acf-9ee1-46c612b06336/ordinary-passive-window.json).

Se consumió un lanzamiento Qwen3-8B textual en GB10 BF16 SDPA. Terminó
`SUCCEEDED` con EOS, 33 tokens de salida, 4,243 s hasta el primer token,
7,729 s de generación y 37,388 s desde el despacho del supervisor hasta
el terminal. El postflight registró PID 0, cgroup retirado, cero PIDs
CUDA y StageLease libre. DQ56 dio 22 muestras `OK`. El replay en sombra
reprodujo las 22 decisiones. El saldo es un permiso consumido, cero
reintentos y cero fallback a CPU.
[Terminal nativo](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/ordinary-run/operations/fd13bc0e-ba3b-4acf-9ee1-46c612b06336/inbox/terminals/fd13bc0e-ba3b-4acf-9ee1-46c612b06336.json) ·
[Liberación](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/ordinary-run/operations/fd13bc0e-ba3b-4acf-9ee1-46c612b06336/ordinary-reconciliation.json) ·
[Replay](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/memoryguard-shadow.json).

| Evidencia | Resultado |
| --- | --- |
| Texto literal de Qwen | `I see a stone bridge with two arches. There is no tower visible.` |
| Admisión automática | `dialogue-general-append-v1` registró `admitted`. El comparador diagnóstico histórico devolvió `unresolved`. |
| Cotejo independiente | Conserva el puente de piedra visible, la presencia de dos arcos y la falta de visibilidad de la torre. La existencia de la torre sigue abierta. Se observaron cero omisiones y contradicciones. |
| Discrepancia | `with two arches` atribuye los arcos al puente. El original afirma por separado que hay dos arcos. La relación añadida queda pendiente de revisión semántica. |

[Salida JSON original, decisión y cotejo por proposición](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/functional-outcome.json).

### Candidata offline de admisión general

La candidata compara proposiciones bilingües con entidad, referente,
cantidad, modalidad, negación, atributo y relación reconocibles. Envía
a revisión la cobertura insuficiente y las diferencias entre fuente y
traducción. Distingue la corrección explícita de un conflicto con el
historial. Los controles incluyen cambios de cantidad, visibilidad frente
a ausencia, imposibilidad de confirmar frente a ausencia, relaciones
negadas o invertidas, materiales y pertenencia añadida en un almacén.
Su interfaz coincide con la función general compartida por el frontend
ordinario y el factorial. El comparador usado para el lanzamiento y la
reproducción de los recibos v1 conservan sus huellas. La candidata queda
offline y su cobertura semántica es acotada.
[Implementación candidata](../src/tfg_phase0/dialogue_general_admission_candidate.py) ·
[Controles independientes](../tests/test_dialogue_general_admission_candidate.py) ·
[Replay de admisión](../.runtime/mvp-general-development/validation-resumption-20261202/qwen-e0-successor/admission-candidate-replay.json).

### Alcance sucesor F5.3 condicionado v2

El nuevo alcance tiene SHA-256
`6413d6fdc12ac0920440a0c84032fa399813536b34751e3e9263d317ae3aaace`.
Se verificaron los 51 activos, el menú exacto, la anotación, los criterios,
la caché de 238 y la secuencia de 215 tokens. El plan cambia los
identificadores de sesión y operación y las huellas derivadas de ellos.
El ensayo offline reprodujo el recibo de preparación previo. El éxito del
sucesor Qwen tras la ventana pasiva justifica intentar una ventana de
similares condiciones para F5.3, cuya salida semántica sigue pendiente.
El alcance F5.3 exige su propia autorización, ventana conforme,
preflight vivo y un único lanzamiento.
[Alcance](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-successor-20261202/scope.json) ·
[Cotejo de continuidad](../.runtime/mvp-general-development/validation-resumption-20261202/f53-successor-continuity.json).

### Resultado real del sucesor F5.3

El titular autorizó y se consumió el único lanzamiento sobre
`6413d6fdc12ac0920440a0c84032fa399813536b34751e3e9263d317ae3aaace`.
Coincidieron los 51 activos, el menú, la anotación, los criterios,
los 215 tokens y la caché estática de 238. La ventana pasiva de 31
muestras terminó limpia y pasaron los dos preflights. El worker
GB10 BF16 SDPA en el entorno independiente devolvió `{"p32":"?"}`
con EOS y 11 tokens. El terminal `SUCCEEDED` acredita ejecución y
decodificación dentro del esquema. La anotación previa eligió `2`,
la iglesia, con apoyo en la frase «Estoy junto a la iglesia».
[Resultado funcional](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-successor-20261202/functional-outcome.json).

| Comprobación | Resultado del caso ejecutado |
| --- | --- |
| Selección y fidelidad | El selector se abstuvo entre estación e iglesia. Quedó sin resolver la proximidad del observador expresada con «ella» y faltó concordancia con la referencia. |
| Citas, entidades y relaciones | El reconocedor determinista cotejó los cinco tramos del literal. Conservó la estación, la iglesia y la relación explícita de proximidad a la iglesia. La relación pronominal quedó pendiente. |
| Negación e incertidumbre | «No hay un río» y «Tal vez haya un parque» conservaron sus tramos y filas deterministas. |
| Evidencia añadida y decisión común | La selección solo emitió una abstención. La cobertura incompleta bloqueó el caso antes del validador común. El control offline con la selección `2` cubrió el literal y pasó el validador. |
| Publicación | Cero decisiones OSM y cero reintentos. Es una calificación funcional sintética de un caso. |

| Fase medida | Segundos |
| --- | ---: |
| Ventana pasiva | 60,091 |
| Preflight previo | 8,321 |
| Despacho a terminal, con preflight del supervisor y postflight | 37,455 |
| Dentro del despacho, muestreo del preflight del supervisor | 8,114 |
| Verificación de checkpoint / mapeo | 9,028 / 0,274 |
| Preparación entre mapeo y prefill | 1,748 |
| Generación / TTFT | 5,749 / 4,537 |
| Liberación de referencias tras generación | 0,633 |

El postflight acreditó PID 0, cgroup retirado, cero PIDs CUDA y
StageLease libre. DQ56 v4 y la candidata en sombra coincidieron en
22 decisiones `OK`. El pico asignado registrado por CUDA fue 63,61 MiB.
La evidencia de un terminal de cómputo correcto permite localizar el
incumplimiento en la decisión material. La capacidad del selector fuera
de este expediente requiere otros casos.
[Liberación](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-successor-20261202/resource-release.json) ·
[Replay de memoria](../.runtime/mvp-general-development/f53-selector-qualification-synthetic-successor-20261202/memoryguard-shadow.json).

## Trayectoria ordinaria verificada

Se cotejaron los 30 activos del E0 de 458 tokens y las 64 fotos JPEG
locales, incluidas las exclusiones exactas y perceptuales de la
vista del observador. El E0 conserva su sello
`057317346fce3e6ffc92df6129bf0a71a46a5f5b5ce62217a1c5543058bd9597`
y su estado a la espera de permiso propio. La trayectoria conserva
18 etapas y 11 lanzamientos, Q1 v2, Q2 v4, Q3 v5 y DQ-Pilot como
único generador. Después de cada respuesta literal, Qwen actualiza y
CT2L recupera con su perfil ya acreditado. Cada ronda conserva Top-50,
panel Top-10 con 9–10 vistas elegibles, novedad semántica y hasta dos
aclaraciones relacionadas. La cobertura se decidirá con el ranking
real y los planes siguientes se sellarán contra los terminales
liberados y admitidos de sus padres. El handoff fijará historial,
interpretación y reserva.
[Verificación de trayecto](../.runtime/mvp-general-development/validation-resumption-20261202/dialoguevpr-readiness.json).

Se volvieron a verificar hashes, apertura JPEG, atribución y exclusión
exacta y perceptual de las 64 vistas, además de los 30 activos iniciales
y el encadenamiento de las 18 etapas. Se conserva el E0 de 458 tokens
pendiente de autorización propia. Las tres rondas dependen del ranking
real y de sus respectivas respuestas literales.
[Cotejo actualizado](../.runtime/mvp-general-development/validation-resumption-20261202/ordinary-trajectory-readback.json).

El VLM queda condicionado al primer handoff con claims visuales
admisibles y vistas autorizadas, con gate conservador, Qwen3-VL-8B
BF16 SDPA, worker conjunto, Top-50, beta 0,1, lambda 0 y fallback
exacto. Se preparará su alcance cuando exista el handoff elegible.

## Fidelidad semántica general de Qwen

El prompt vigente combina una reformulación cartográfica que permite
omitir detalles poco representables con instrucciones posteriores para
conservar evidencia visual. Ordena usar el contexto para resolver
referentes y solicita unidades independientes, pero deja abierta la
traducción que reúne hechos contiguos mediante «con». La candidata
reemplaza ambas prioridades por la conservación literal de todas las
proposiciones. Exige respaldo explícito para cada vínculo y sus
participantes, deja abiertas las referencias ambiguas, y distingue
existencia, ausencia, falta de visibilidad e imposibilidad de confirmar.
En Flexible conserva la pregunta como contexto, el formato de unidades y
el carácter explícito de una corrección. La versión candidata se fija
por huella sin cambiar el modelo Qwen3-8B ni sus pesos.
[Prompt candidato](../src/tfg_phase0/qwen_fidelity_candidate.py) ·
[Diff del prompt](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/prompt.diff).

El comparador v3 conserva la gramática v2 y añade proposiciones separadas
de asociación y parte–todo, número de entidades sin cantidad expresa,
modalidad y paráfrasis con alcance reconocible. Detecta la diferencia entre
dos observaciones independientes y una observación con una relación nueva.
Una corrección limitada a cantidad requiere marcador en ambos idiomas,
la misma proposición en la fuente y la salida, y un único ID activo
inequívoco. Otras correcciones permanecen fuera de cobertura automática.
La misma función recibe los literales e IDs de frontend y factorial.
Conserva las 86 pruebas previas. En total pasaron 112 pruebas de regresión,
contrato de prompt y decisiones. La versión candidata queda offline.
[Comparador candidato](../src/tfg_phase0/dialogue_fidelity_candidate.py) ·
[Pruebas independientes](../tests/fixtures/qwen_fidelity_independent.json).

### Resultados de admisión offline

El ejemplo del puente sirvió para diseñar el cambio y quedó fuera de los
recuentos. Se etiquetaron 23 variantes nuevas con entornos urbanos y parques,
incluidas relaciones explícitas e inventadas, ambigüedad, cantidad,
incertidumbre, negación, interferencia con el historial y paráfrasis.
Las variantes eran sintéticas y se prepararon en la misma sesión, con
casos de cobertura deliberadamente distinta. Los recuentos se refieren a
las funciones de admisión general y a este conjunto de control.

| Política | Fieles admitidas / fieles | Falsos positivos / incorrectas | Falsos negativos / fieles | Ambigua admitida |
| --- | ---: | ---: | ---: | ---: |
| General v1 | 9 / 12 | 8 / 10 | 3 / 12 | 1 / 1 |
| Candidata v2 | 0 / 12 | 0 / 10 | 12 / 12 | 0 / 1 |
| Candidata v3 | 10 / 12 | 0 / 10 | 2 / 12 | 0 / 1 |

La v3 deja como `UNVERIFIED` dos paráfrasis fieles fuera de su gramática,
la posición «a mano izquierda» y el atributo «adoquines húmedos». El
resultado positivo incluye una corrección acotada y un turno redundante.
El replay del caso de diseño registró una falta de la presencia
independiente de los arcos y una asociación añadida, conservando el alcance
de la visibilidad de la torre.
[Recuento y decisiones por caso](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/admission-offline.json).

### Política propuesta para ejecución desatendida

1. Verificar terminal, liberación, procedencia, contrato JSON y enlace al
   turno. Cotejar solo fuente literal, historial admitido y propuesta.
2. Admitir unidades con equivalencia comprobada. Una corrección simple
   genera un recibo que vincula el ID anterior y el cambio literal. La
   actualización debe aplicar de forma atómica la propuesta y guardar el
   historial de fuentes activas por ID para que la siguiente ronda pueda
   repetir el cotejo. El turno redundante acreditado conserva el estado.
3. Las diferencias materiales, la cobertura incompleta y las referencias
   ambiguas producen códigos terminales y preservan el texto original y el
   último estado válido. Una fila terminal conserva su denominador. La ruta
   ordinaria puede mostrar la causa. La ejecución desatendida puede avanzar
   a la siguiente fila sin revisión humana obligatoria.
4. Una futura política podría autorizar una sola corrección en un alcance
   nuevo ligado al terminal, con el literal y las diferencias comprobables
   como única entrada adicional. Exigiría nuevo presupuesto, DQ56, StageLease
   y el mismo comparador. La política revisada queda offline y los reintentos
   automáticos siguen en cero.

La regla conservadora implementada se limita a redundancia acreditada.
Las filas incompletas carecen de sustitución automática. Los adaptadores
activos, la cohorte científica y el factorial quedan fuera de esta prueba.

### Alcance sucesor Qwen para casos independientes

Se prepararon dos E0 nuevos, `urban-balconies` con 393 tokens y
`park-pavilion` con 400. Sus textos son distintos de los controles de
desarrollo y de regresión. Las referencias previas están en archivos
separados que el prompt y el paquete de entrada del worker no contienen.
La preparación cotejó activos, secuencias de IDs, decodificación del
formato con textos de control y planes. El worker candidato reutiliza
el supervisor DQ56, GB10 BF16 SDPA, el entorno independiente, el
watchdog de 240 s, el cgroup de 32 GiB y el máximo de 256 tokens de salida.
Los dos casos se ejecutarían secuencialmente con un intento cada uno,
preflight y postflight propios. El alcance queda pendiente de autorización
expresa sobre `705c9446a1e79c6ea15bb712e3490b5f61cc759634f2a8528d62136dbcf9ede8`.
[Alcance y referencias vinculadas](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/scope.json).

## Resultado de Qwen en los dos casos independientes

El titular autorizó y se consumieron los dos lanzamientos del alcance
`705c9446a1e79c6ea15bb712e3490b5f61cc759634f2a8528d62136dbcf9ede8`.
Se verificaron el SHA-256, los activos y los planes antes de despachar.
Qwen3-8B original ejecutó un intento por caso en el entorno independiente
GB10 BF16 SDPA. Las dos ventanas de 31 muestras dieron `pass_clean`. Pasaron
el preflight previo y el del supervisor de cada caso. Antes de observar la
segunda ventana se acreditaron PID 0, cgroup retirado, cero procesos CUDA
y StageLease libre para el primer worker. El segundo tuvo el mismo cierre.
Hubo cero reintentos, descargas y fallbacks a CPU.

Las dos propuestas terminaron con EOS y estado nativo `SUCCEEDED`. Ambas
devolvieron un objeto con `turn`, `units`, `source` y `protected_toponyms`.
El contrato E0 sellado pide un array de filas con solo `turn` y `units`.
El decodificador común rechazó ambos objetos antes de la admisión semántica.
El diagnóstico v3 sobre las unidades leídas del original dio `UNVERIFIED`
en ambas filas. Esa lectura sirve para el diagnóstico y mantuvo la salida
nativa intacta. Las referencias selladas se cargaron para el cotejo tras
las dos inferencias, fuera del paquete de entrada de los workers.

| Caso | Cotejo independiente | Resultado funcional | Resultado computacional |
| --- | --- | --- | --- |
| `urban-balconies` | Conservó puerta metálica visible, cuatro balcones del edificio, muro delante del edificio y farolas no visibles. «A wall» debilitó la referencia definida de «El muro». El punto de vista quedó implícito. Cero contradicciones y vínculos añadidos detectados. | `FORMAT_REJECTED`, 0 propuestas admitidas. | `SUCCEEDED`, 393 / 153 tokens, EOS 151645 y liberación verificada. |
| `park-pavilion` | Conservó las dos ventanas vinculadas, el estanque detrás del pabellón, la incertidumbre sobre el sendero y la ausencia de portones. «There is a pavilion» omitió la visibilidad directa de «Veo». La pasiva dejó implícito quién no podía confirmar el sendero. Cero contradicciones y vínculos añadidos detectados. | `FORMAT_REJECTED`, 0 propuestas admitidas. | `SUCCEEDED`, 400 / 161 tokens, EOS 151645 y liberación verificada. |

Cada recibo incluye el literal, la propuesta cruda, la decisión automática,
las discrepancias por proposición y los resultados funcional y computacional.
[Balcones](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/urban-balconies/functional-outcome.json) ·
[Pabellón](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/park-pavilion/functional-outcome.json).

| Fase medida (s) | Balcones | Pabellón |
| --- | ---: | ---: |
| Ventana pasiva | 60,027 | 60,028 |
| Preflight previo | 8,278 | 8,269 |
| Despacho supervisado hasta terminal, incluidos preflight y postflight | 51,044 | 52,116 |
| Verificación de checkpoint dentro del despacho | 9,029 | 9,151 |
| Generación / TTFT dentro del despacho | 20,330 / 4,329 | 21,537 / 4,627 |
| Lectura de liberación después del terminal | 0,030 | 0,027 |

DQ56 v4 y la candidata desactivada coincidieron en 35 y 36 decisiones
`OK`, respectivamente. Ambos workers registraron un pico de 120.305.152
bytes asignados por CUDA. La ventana y el muestreo conservan los umbrales
y la secuencia operativa vigentes. El cotejo confirma la ejecución de Qwen
y deja su calificación funcional abierta. La pérdida de visibilidad exige
resolver también la fidelidad aunque se corrija el contrato de salida.
[Sombra de balcones](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/urban-balconies/memoryguard-shadow.json) ·
[Sombra de pabellón](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/park-pavilion/memoryguard-shadow.json).

### Equivalencias bilingües candidatas v4

Una regla representa la posición lateral con el observador como referente
explícito, conserva la dirección y distingue presencia de visibilidad.
La otra liga un atributo de humedad o sequedad a la entidad modificada y
conserva cantidad, negación y modalidad. Ambas se aplican a clases de
frases y entidades. El comparador v4 reutiliza la decisión v3 dentro de su
cobertura y amplía solo los literales sin verificar. La interfaz común
recibe los literales y los IDs activos de las dos rutas. La candidata queda
offline y los archivos v3 y los 23 controles históricos conservan su sello.

En los 23 controles congelados, v4 admitió 12 de 12 traducciones fieles
con una corrección y un turno redundante, rechazó 10 de 10 incorrectas
y retuvo la ambigüedad. Los controles adicionales cambiaron dirección,
referente, visibilidad, cantidad, humedad, negación y modalidad. La
regresión conjunta de Qwen y F5.3 pasó 253 pruebas.
[Comparador](../src/tfg_phase0/dialogue_fidelity_equivalence.py) ·
[Recuento y decisiones](../.runtime/mvp-general-development/qwen-independent-fidelity-20261202/admission-v4-offline.json).

La salida distingue `faithful_translation`, `valid_paraphrase`,
`explicit_correction`, `redundant_turn`, `ambiguity`, `semantic_error`
y `lack_of_coverage`. Para una futura campaña desatendida, un fallo de
formato, error, ambigüedad o falta de cobertura puede cerrar la fila con
su código, conservar el estado admitido y mantener el denominador.
La redundancia conserva el estado y la corrección acreditada identifica
un único ID. Queda por demostrar la fiabilidad funcional sobre salidas
reales antes de adoptar esta política para las 400 corridas.

## Auditoría de la abstención F5.3 y alcance candidato

El prompt histórico recibió el testimonio completo «Veo una estación y
una iglesia. Estoy junto a ella. Estoy junto a la iglesia. No hay un río.
Tal vez haya un parque.». Era E0, con cero preguntas y respuestas previas.
El grupo `p32` anclaba «Estoy junto a ella». Las alternativas ordenadas
eran `1` estación y `2` iglesia, ambas con sujeto observador, predicado
`next_to`, polaridad afirmativa y una cita literal que terminaba en la
cláusula pronominal. La segunda cita empieza en la iglesia, mientras que
la primera abarca las dos menciones. Ninguna contiene la oración explícita
posterior, que sí figura en el testimonio. El prompt pedía la única
alternativa sustentada y permitía `?` si seguía abierta más de una lectura.

La oración posterior favorece la iglesia como reformulación con el mismo
sujeto y predicado. El texto también permite proximidad a la estación y a
la iglesia a la vez. La anotación `2` está razonada como lectura preferida
y la identidad de «ella» queda abierta bajo unicidad estricta. `?` es una
abstención defendible dentro de las instrucciones originales. LMFE permitió
la salida y su EOS. El replay confirmó que `?` bloquea por cobertura y que
tanto `1` como `2` pasan la expansión y el validador común. El validador
acredita cobertura y anclaje de las filas elegidas. La elección semántica
requiere una decisión adicional que ese control estructural por sí solo
no acredita. La calificación histórica sigue abierta.
[Prompt exacto, citas, esquema, recibo LMFE y replay de las tres salidas](../.runtime/mvp-general-development/f53-context-qualification-20261202/historical-selector-readback.json).

Las instrucciones candidatas piden consultar todas las cláusulas, usar
aclaraciones o compatibilidad gramatical respaldada y conservar `?`
ante alternativas plausibles o sin respaldo. Conservan de forma exacta
el menú, el orden, los IDs, las citas, el esquema y el plan de expansión.
Los controles offline incluyen un antecedente único, una ambigüedad,
dos grupos en la misma entrada, la relación espacial, negación,
incertidumbre y una alternativa fuera del menú. El caso ambiguo bloquea
antes de publicar decisiones. El caso positivo pasa el validador común.
[Instrucciones](../backend/atlas_api/dialogue_refinement_selector_candidate.py) ·
[Controles](../tests/test_f53_selector_candidate.py).

El alcance candidato
`89e424b1c833be70b4457dddd28440fcc9afe1cba7dd9738de2d841b02f93dcc`
contiene dos controles sintéticos nuevos para ejecución real. Uno exige
resolver por concordancia. El otro exige abstenerse entre dos antecedentes
compatibles. Ambos se probaron con el tokenizer, LMFE y caché del entorno
independiente sin cargar pesos. Las referencias se guardaron aparte y
la aceptación exige las dos decisiones y ambas liberaciones. La ejecución
prevista es secuencial en GB10 BF16 SDPA con una inferencia por caso,
ventana pasiva, preflight, postflight, StageLease, DQ56 v4 y watchdog.
Presupuesto de 304 y 336 tokens de entrada, cachés de 327 y 359, y cero
reintentos, fallbacks y descargas. El alcance queda pendiente de una
autorización expresa y se limita a la calificación funcional de desarrollo.
[Alcance candidato F5.3](../.runtime/mvp-general-development/f53-context-qualification-20261202/scope.json).

## Dependencias de DialogueVPR y VLM tras la prueba textual

Se verificaron los sellos de trayectoria y E0, 30 activos, 64 JPEG con
exclusión exacta y perceptual y la secuencia de 18 etapas y 11 llamadas
GB10. Se mantiene E0 de 458 tokens y DQ-Pilot como único generador con
Q1 v2, Q2 v4 y Q3 v5. Tras cada respuesta literal, Qwen actualiza la
descripción y CrossText2Loc recalcula el ranking. El panel procede del
Top-10 y la reserva conserva Top-50. El E0 espera acreditar el contrato
y la fidelidad de Qwen y recibir su autorización propia.

El VLM conjunto espera un handoff con claims visuales admisibles. Su
alcance posterior conserva Qwen3-VL-8B-Instruct en GB10 BF16 SDPA,
entorno independiente, gate conservador, Top-50, beta 0,1, lambda 0,
normalización vigente y fallback exacto. Un resultado de fallback
neutro cuenta como tal y deja abierta la calificación visual real.
[Recibo de trayectoria y perfil VLM](../.runtime/mvp-general-development/validation-resumption-20261202/ordinary-trajectory-after-qwen.json).
