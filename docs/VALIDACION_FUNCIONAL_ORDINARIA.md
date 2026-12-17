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
| Qwen textual | **Dos lanzamientos E0 cerrados.** Contrato y EOS acreditados en ambos. El cotejo semántico rechazó una sustitución de entidad por caso y v4 devolvió `UNVERIFIED`. |
| Selector híbrido F5.3 | **Calificación funcional acotada cerrada.** Selección correcta de la estación y abstención correcta ante dos referentes compatibles. Ambos controles liberaron recursos. |
| DialogueVPR | **Escena y E0 sellados.** La trayectoria ordinaria fija Q1 v2, Q2 v4 y Q3 v5. El panel B\_adaptive de 9–10 vistas, la recuperación y cada actualización se materializan sobre los terminales admitidos de la misma sesión. |
| VLM postdiálogo | **Condicionado al primer handoff elegible.** Un lanzamiento conjunto Qwen3-VL-8B BF16 en GB10, con handoff ordinario admitido, Top-50 sellado, claim literal verificable y hasta cuatro vistas locales autorizadas. Los handoffs revisados conservan su veto de elegibilidad. |
| Latencias | **Puede avanzar en las próximas operaciones necesarias.** Registrar por separado carga, cómputo, preflight, espera, cierre y publicación. La equivalencia de recuperación CT2L y el ensayo de la vista de buffer ya están registrados. Medir su contribución en una recuperación nueva que se necesite para el diálogo. |
| Frontend | **Puede avanzar ya.** Pasaron 13 pruebas JavaScript locales. La comprobación de las ocho configuraciones puede prepararse en el montaje de pruebas con fixtures, respuestas humanas y publicación bloqueada hasta recibir el terminal. |

El alcance ordinario Qwen tiene SHA-256
`e0fbf3bf49e6f2bc3a82118ed6d2cf160d7bab0656b514a7c8fd6272a138a1fa`.
El paquete incluye la entrada, el plan nativo, el cómputo
offline de tokens y el recibo del intento autorizado.
Alcance Qwen (evidencia local) ·
[Calificaciones pendientes](#preparación-de-las-calificaciones-reales-pendientes) ·
[Latencias CT2L](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-resultado-del-lanzamiento-trazado-en-gb10).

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
libre. Recibo y métricas (evidencia local).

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
comparador y protocolo de custodia. Recibo y código de admisión (evidencia local).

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
de ese E0 completo tienen distinto alcance. [Inventario histórico](#inventario-de-latencias).

## Calificación híbrida F5.3

El caso sintético fija el referente de «Estoy junto a ella» entre una
estación y una iglesia. La frase «Estoy junto a la iglesia» identifica
el referente de la proximidad. La referencia previa se conserva fuera del
worker e incluye las citas, la negación, la incertidumbre y las condiciones
de admisión. La autoría del caso y de la anotación corresponde a la misma
preparación, con la anotación independiente de la inferencia.
Anotación (evidencia local).

F5.3 condicionado v2 materializó dos alternativas y abstención. La
sonda offline verificó 215 tokens de entrada, 23 de presupuesto de
salida, caché estática de 238 y rechazo de omisiones, claves repetidas,
EOS prematuro y selecciones fuera del menú. El alcance exige un lanzamiento
GB10 con StageLease, MemoryGuard, DQ56, BF16, SDPA y watchdog de 480 s.
La calificación cotejará terminal, liberación, cobertura y concordancia
con la anotación. SHA-256 pendiente de autorización singular
`5ec14ca284bdeba2199259c0e17efa6f5c307aba0c91abeec6095436f59c8b41`.
Alcance ejecutable (evidencia local).

## Escena ordinaria y handoff

La entrada describe un espacio pavimentado y una cruz de piedra sobre
un pedestal. Se usó una foto pública local pendiente de admisión en el
archivo previo de calibración. En este recorrido figura como material
de desarrollo. La vista del observador se recodificó y quedó excluida
del pool de candidatos mediante hashes exactos y perceptuales. El pool
contiene 64 JPEG locales verificados, con autoría y licencia. La cobertura
del panel queda por comprobar con el ranking de la sesión.
Escena y evidencias (evidencia local).

El E0 de la escena tiene 458 tokens de entrada, un máximo de 256 de salida
y un plan nativo listo para cotejo vivo y autorización propia. Su SHA-256 es
`057317346fce3e6ffc92df6129bf0a71a46a5f5b5ce62217a1c5543058bd9597`.
El alcance condicionado fija un máximo de 18 operaciones y 11
lanzamientos GB10 secuenciales. Las autorizaciones de etapas posteriores
requieren sus paquetes y los recibos admitidos de los padres. El observador
funcional puede usar la vista local para contestar una pregunta real de
DQ-Pilot y declarar incertidumbre cuando se agote la evidencia visible.
E0 ordinario (evidencia local) ·
Trayectoria condicionada (evidencia local).

El primer handoff con claims admisibles habilitará el alcance Qwen3-VL-8B-Instruct
GB10 BF16 SDPA con worker conjunto, Top-50, beta 0,1, lambda 0,
normalización vigente, gate conservador y hasta cuatro vistas locales.
El E3 previo conserva su fallback neutro. [Política del worker conjunto](#qwen3-vl-8b-después-de-dialoguevpr).

## Calificación F5.3 del 2 de diciembre de 2026

El titular autorizó un lanzamiento bajo
`5ec14ca284bdeba2199259c0e17efa6f5c307aba0c91abeec6095436f59c8b41`.
El alcance, 51 activos y anotación previa coincidieron. Se comprobó que
StageLease estaba libre y que la operación carecía de claim anterior.
El preflight vivo y el preflight del supervisor fueron conformes. El
worker aislado ejecutó GB10 BF16 SDPA en el entorno independiente y
llegó al prefill con 215 tokens. Verificó la caché estática de 238 y
el presupuesto de 23 tokens de salida. Alcance original (evidencia local).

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
Recibo funcional (evidencia local).

Ambas políticas dieron 15 OK y un STOP en la misma muestra.
La observación en sombra se hizo después del terminal con el monitor
sellado por DQ56. La cualificación queda censurada. Selección,
resolución del referente, fidelidad, citas, negaciones, incertidumbre,
ausencia de invenciones, expansión, validador común y acuerdo con la
anotación permanecen sin observación. El control offline con la
referencia positiva conserva su propio resultado. Esta operación es
funcional y sintética. Se consumió un intento y hubo cero reintentos
o fallback. Replay en sombra (evidencia local).

## Sucesor de Qwen textual E0

El sucesor crea identidad de sesión y operación nuevas, enlaza el
terminal censurado anterior y conserva caso sintético, plantilla,
secuencia exacta de 456 tokens, máximo de 256 de salida, BF16 SDPA,
entorno independiente, watchdog 240 s, cgroup 32 GiB y DQ56 v4. El plan
conserva los activos sellados del predecesor. El resultado previo es
trazabilidad de un intento consumido. Al sellarse, el sucesor quedó
pendiente de autorización singular y preflight vivo.

SHA-256 `a2400b998fe06df77c23f4af82e40503e0db95dab66199a2e8ec561c2e79782c`.
Alcance sucesor (evidencia local) ·
[Preparación offline](../fases/05_experimentos/Qwen/scripts/prepare_ordinary_qwen_successor.py).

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
Controles y referencia semántica (evidencia local).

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
Ventana pasiva (evidencia local).

Se consumió un lanzamiento Qwen3-8B textual en GB10 BF16 SDPA. Terminó
`SUCCEEDED` con EOS, 33 tokens de salida, 4,243 s hasta el primer token,
7,729 s de generación y 37,388 s desde el despacho del supervisor hasta
el terminal. El postflight registró PID 0, cgroup retirado, cero PIDs
CUDA y StageLease libre. DQ56 dio 22 muestras `OK`. El replay en sombra
reprodujo las 22 decisiones. El saldo es un permiso consumido, cero
reintentos y cero fallback a CPU.
Terminal nativo (evidencia local) ·
Liberación (evidencia local) ·
Replay (evidencia local).

| Evidencia | Resultado |
| --- | --- |
| Texto literal de Qwen | `I see a stone bridge with two arches. There is no tower visible.` |
| Admisión automática | `dialogue-general-append-v1` registró `admitted`. El comparador diagnóstico histórico devolvió `unresolved`. |
| Cotejo independiente | Conserva el puente de piedra visible, la presencia de dos arcos y la falta de visibilidad de la torre. La existencia de la torre sigue abierta. Se observaron cero omisiones y contradicciones. |
| Discrepancia | `with two arches` atribuye los arcos al puente. El original afirma por separado que hay dos arcos. La relación añadida queda pendiente de revisión semántica. |

Salida JSON original, decisión y cotejo por proposición (evidencia local).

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
[Controles independientes](../fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_general_admission_candidate.py) ·
Replay de admisión (evidencia local).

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
Alcance (evidencia local) ·
Cotejo de continuidad (evidencia local).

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
Resultado funcional (evidencia local).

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
Liberación (evidencia local) ·
Replay de memoria (evidencia local).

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
Verificación de trayecto (evidencia local).

Se volvieron a verificar hashes, apertura JPEG, atribución y exclusión
exacta y perceptual de las 64 vistas, además de los 30 activos iniciales
y el encadenamiento de las 18 etapas. Se conserva el E0 de 458 tokens
pendiente de autorización propia. Las tres rondas dependen del ranking
real y de sus respectivas respuestas literales.
Cotejo actualizado (evidencia local).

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
Diff del prompt (evidencia local).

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
[Pruebas independientes](../fases/04_integracion_ia/Qwen/tests/fixtures/qwen_fidelity_independent.json).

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
Recuento y decisiones por caso (evidencia local).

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
Alcance y referencias vinculadas (evidencia local).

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
Balcones (evidencia local) ·
Pabellón (evidencia local).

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
Sombra de balcones (evidencia local) ·
Sombra de pabellón (evidencia local).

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
Recuento y decisiones (evidencia local).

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
Prompt exacto, citas, esquema, recibo LMFE y replay de las tres salidas (evidencia local).

Las instrucciones candidatas piden consultar todas las cláusulas, usar
aclaraciones o compatibilidad gramatical respaldada y conservar `?`
ante alternativas plausibles o sin respaldo. Conservan de forma exacta
el menú, el orden, los IDs, las citas, el esquema y el plan de expansión.
Los controles offline incluyen un antecedente único, una ambigüedad,
dos grupos en la misma entrada, la relación espacial, negación,
incertidumbre y una alternativa fuera del menú. El caso ambiguo bloquea
antes de publicar decisiones. El caso positivo pasa el validador común.
[Instrucciones](../backend/atlas_api/dialogue_refinement_selector_candidate.py) ·
[Controles](../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_selector_candidate.py).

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
Alcance candidato F5.3 (evidencia local).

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
Recibo de trayectoria y perfil VLM (evidencia local).

## Cierre funcional acotado de F5.3

El alcance `89e424b1c833be70b4457dddd28440fcc9afe1cba7dd9738de2d841b02f93dcc`
consumió sus dos lanzamientos. En el caso inequívoco, `{"p30":"1"}`
seleccionó la estación y el validador común confirmó la negación y
la incertidumbre. En el caso ambiguo, `{"p29":"?"}` bloqueó por
cobertura y dejó cero decisiones. Los dos casos sintéticos acreditan
el criterio de selección y abstención en sus entradas concretas.
La robustez general requiere evidencia independiente adicional.
La abstención permanece válida cuando el texto sostiene más de un
referente plausible.

| Control | Entrada y salida | TTFT y generación | DQ56 v4 |
| --- | ---: | ---: | --- |
| Referente único | 304 y 12 tokens | 4,58 y 5,89 s | 22 OK y un aviso PSI aislado |
| Ambigüedad real | 336 y 11 tokens | 4,86 y 6,07 s | 23 OK |

Las dos ventanas de 31 muestras dieron `pass_clean`. El preflight,
el postflight, el cgroup retirado, CUDA libre y StageLease liberado
quedaron acreditados. Se conservan EOS, tiempos, criterios y recibos.
Calificación y recibos por caso (evidencia local) ·
[Registro experimental](EXPERIMENTS.md#2026-12-02--dos-controles-reales-del-selector-híbrido-f53).

## Ficha de autorización pendiente de Qwen restringido

El alcance original `0138ac995cebf379b6d0b3667fa02d1e3256b2ae47fc83b5b267cb61a831013e`
conserva su huella. El supervisor reconstruía el plan, pero el worker
aislado resolvía `dialogue_text_blocks.py` desde el montaje archivado.
La igualdad de bytes no bastaba porque el plan liga también la ruta.
El sucesor resuelve este módulo desde el checkout en ambos contextos
y conserva el montaje nativo de DQ56. La verificación con el intérprete
del worker en modo `-IB` reconstruyó ambos planes sin cargar pesos.

SHA-256 del sucesor pendiente de autorización expresa
`cd1563d6193db8129bd33d755b263079ff461fe395b388b79382c1a2a1a76713`.
Conserva casos, referencias, IDs de tokens, gramática, aceptación y
presupuesto del alcance original.

| Orden | Control | Entrada sellada | Máximo de salida |
| --- | --- | ---: | ---: |
| 1 | `tower-wall`, referente definido, orden de la relación y visibilidad negada | 534 tokens | 256 tokens |
| 2 | `door-bench`, visibilidad, presencia, falta de visibilidad y ausencia | 532 tokens | 256 tokens |

Son dos lanzamientos secuenciales, uno por caso. El total sellado de
entrada es 1.066 tokens y el máximo combinado de salida es 512.
El perfil usa Qwen3-8B original `b968826d9c46dd6066d109eabc6255188de91218`,
GB10 BF16 SDPA, 32 GiB de cgroup y watchdog de 240 s por lanzamiento.
Se aplican StageLease, MemoryGuard DQ56 v4, ventana pasiva de 60 s,
preflight previo y del supervisor, y postflight por caso. El segundo
requiere acreditar la liberación del primero. El presupuesto autoriza
cero reintentos, descargas y fallback a CPU. Una interrupción se
reconcilia sobre la misma invocación registrada.

El recibo compara el array y el EOS nativo con la gramática. Después
registra por separado el veredicto v4 y la revisión por proposición
frente a las anotaciones fuera de la entrada. Se conservan la salida
cruda y la telemetría disponibles, incluidos los errores, el terminal
y la evidencia de liberación. Los casos reales incluyen negación.
La incertidumbre explícita se comprobó offline con v4 al distinguir
«no puedo confirmar si hay» de una afirmación de presencia.
Alcance y referencias (evidencia local) ·
Ficha pendiente (evidencia local).

## Preparación de DialogueVPR y del primer handoff visual

Se cotejaron los sellos de la escena, E0 y la trayectoria, sus 30 activos
nativos y el inventario de 64 JPEG con la exclusión ya acreditada. Se
conservan E0 de 458 tokens y el orden de las 18 operaciones con un máximo
de 11 lanzamientos GB10. El E0 ordinario requiere su autorización propia
tras la calificación textual. Cada descendiente se liga a los recibos
admitidos y liberados de sus padres. Las referencias de calificación
quedan fuera del panel y del modelo.

DQ-Pilot será el único generador con Q1 v2, Q2 v4 y Q3 v5. Flexible
proyectó una principal y dos aclaraciones relacionadas como una sola
respuesta literal y mantuvo la revisión semántica. Vetó una tercera
aclaración, una pregunta secundaria ajena al tema y la repetición
registrada en el historial. Después de cada respuesta, Qwen actualiza
la descripción y CT2L calcula un ranking exhaustivo nuevo. Se conservan
los rankings y las similitudes de cada etapa, la reserva Top-50 y el
panel actualizado desde el Top-10 con 9–10 vistas elegibles.

El handoff sellará historial, descripción admitida, ranking final y
reserva. El gate VLM admitió un claim literal en una fixture y vetó
las entradas negativa e incierta. La prueba conservó las similitudes
y el orden previo al aplicar un fallback neutro. El alcance real queda
condicionado al primer handoff con claims visuales admisibles y vistas
locales autorizadas. Se mantienen Top-50, beta 0,1, lambda 0, gate
conservador, hasta cuatro claims y cuatro vistas, y fallback exacto.
Escena y trayectoria (evidencia local).

## Resultado de los dos controles Qwen E0 restringidos

Se consumieron los dos lanzamientos autorizados sobre
`cd1563d6193db8129bd33d755b263079ff461fe395b388b79382c1a2a1a76713`.
Se cotejaron las huellas y se reconstruyeron ambos planes desde el
supervisor y el worker aislado antes de lanzar. Las dos ventanas de
31 muestras dieron `pass_clean`. `door-bench` comenzó su propia
ventana después de acreditar la liberación de `tower-wall`.
El preflight previo, el del supervisor y el postflight fueron conformes en cada caso.
Cada worker produjo una sola generación y un terminal `SUCCEEDED`.
Las referencias se usaron fuera del modelo.

| Caso | Entrada / salida | Ventana / preflight previo / despacho | TTFT / generación | DQ56 v4 |
| --- | ---: | ---: | ---: | --- |
| `tower-wall` | 534 / 56 tokens | 60,03 / 8,28 / 44,68 s | 4,83 / 12,01 s | 29 OK |
| `door-bench` | 532 / 58 tokens | 60,05 / 8,31 / 43,60 s | 4,48 / 11,83 s | 28 OK |

El despacho incluye preflight del supervisor, verificación del checkpoint,
generación y postflight. La verificación del checkpoint midió 9,12 y
9,03 s. Ambos recibos acreditan proceso terminado, PID 0, cgroup retirado,
CUDA sin procesos y StageLease libre. Cero reintentos, descargas y
fallbacks a CPU.

**Contrato estructural, 2/2.** Ambas salidas son arrays E0 con una fila,
texto y `replaces` vacío. La gramática permitió EOS 151645 y el
decodificador cartográfico común aceptó ambas salidas sin truncamiento
ni contenido externo. Cada respuesta agrupó las proposiciones en una
unidad de texto. El contrato sellado permite esa estructura.

| Caso | Proposiciones conservadas | Divergencia semántica |
| --- | --- | --- |
| `tower-wall` | Torre visible. El muro está delante de la torre y conserva ambos referentes definidos. Se conserva la falta de visibilidad. | `springs` elige manantiales. La anotación fija `fountains`, fuentes urbanas. |
| `door-bench` | Puerta visible, falta de visibilidad de las fuentes y ausencia de portones. Se conserva la distinción entre presencia y visibilidad. | `bank` deja sin identificar el asiento anotado como `bench`. |

**Fidelidad semántica, 0/2.** El comparador v4 devolvió `UNVERIFIED`
en ambos casos ante la cláusula con el sustantivo divergente. El cotejo
independiente preservó las decisiones de negación, relación y alcance
expuestas en la tabla. La pertenencia y la incertidumbre explícita
quedaron fuera de estos casos. Una sustitución contrafactual de una sola
palabra en cada copia de diagnóstico produjo admisión v4 sin inferencia.
Las salidas originales y la decisión funcional siguen intactas. La
calificación individual permanece abierta y la configuración candidata
queda fuera de la ruta operativa común.
Calificación y recibos por caso (evidencia local).

## Borrador de autorización compuesta para DialogueVPR

SHA-256 `370dcbcb611d7df4f6f09540684f6e4b46f7712754340c5dd6e8f69f66a486f8`.
El borrador conserva la escena, E0 de 458 tokens y máximo de 256 de
salida, las 64 vistas locales y el orden de las 18 operaciones. Propone
tres respuestas humanas, cero llamadas del observador y un máximo de
11 lanzamientos GB10 (4 Qwen, 4 CrossText2Loc y 3 DQ-Pilot). La suma de
watchdogs es 3.420 s y la ventana total es de 5.400 s. Los perfiles
quedan en GB10 secuencial con StageLease, DQ56, preflight y postflight.

Q1 v2, Q2 v4 y Q3 v5 conservan una pregunta principal y hasta dos
aclaraciones relacionadas por operación DQ-Pilot, con una respuesta
literal conjunta. Una aclaración que demande otra inferencia queda
fuera de este presupuesto. Tras cada respuesta, Qwen actualiza la
descripción y CrossText2Loc calcula un ranking exhaustivo independiente.
Se conservan las similitudes, la reserva Top-50 y el panel Top-10.
El handoff liga la proyección final Top-10 al ranking E3.

Una sola autorización futura se ligará a la sesión, al manifiesto
efectivo y al vencimiento e incluirá el E0 sellado. Cada ranura tendrá un máximo de un
lanzamiento al sellar la entrada y el plan contra los terminales
admitidos y liberados de sus padres. Un veto, liberación desconocida,
panel incompleto o vencimiento detiene el trayecto y conserva el último
ranking admitido. Las reanudaciones reutilizan recibos durables.

El borrador conserva el E0 nativo de 458 tokens y la referencia a las
18 pruebas offline. Para quedar ejecutable requiere calificación
semántica de Qwen, cotejo del plan efectivo de E0 y del coordinador
compuesto para esta sesión, y autorización explícita. Sigue pendiente
el primer handoff con claims visuales admisibles para VLM.
Borrador sellado (evidencia local).

## Desambiguación cartográfica y última comprobación individual de Qwen

### Auditoría de las salidas completas

| Caso | Entrada española | Texto íntegro de la unidad generada | V4 histórico |
| --- | --- | --- | --- |
| `tower-wall` | Veo una torre. El muro está delante de la torre. No veo fuentes. | I see a tower. The wall is in front of the tower. I do not see springs. | `UNVERIFIED` en `i cannot see springs`. |
| `door-bench` | Veo una puerta. Hay un banco. No veo fuentes. No hay portones. | I see a door. There is a bank. I do not see fountains. There are no gates. | `UNVERIFIED` en `there is a bank`. |

Los dos arrays contienen una fila E0, una unidad y `replaces` vacío.
El texto preserva torre, muro definido, delante, puerta visible y
portones ausentes. Las dos ocurrencias de «no veo» siguen siendo falta
de visibilidad. El entorno urbano es una pista pragmática débil. Ningún
literal describe surtidores, ornamento, agua que brota naturalmente,
uso para sentarse o actividad bancaria. `springs` y `bank` fijan
lecturas distintas de las anotaciones. Los recibos originales
conservan el resultado 0/2 frente a esas anotaciones. El nuevo replay
clasifica ambos casos como `AMBIGUOUS_LEXEME` desde sus literales.
La coincidencia de `fountains` con la anotación en `door-bench`
tampoco demuestra que la fuente permitiera elegir ese sentido.
Recibos crudos y cotejo (evidencia local).

El prompt anterior pedía fidelidad referencial y conservar la
ambigüedad, sin dar una regla de salida para una palabra polisémica.
La gramática restrictiva limita el contenedor. Su campo `text` admite
ambas elecciones y el EOS es válido para ambas. Agrupar varias
proposiciones en una unidad es válido y v4 las separa para cotejarlas.
El catálogo proposicional anterior asocia directamente `fuente` con
`fountain` y `banco` con `bench`. Desconoce los sentidos alternativos y
devuelve falta de cobertura en los dos textos generados. Una paráfrasis
se admite cuando conserva la categoría, referentes y atributos.

Si una traducción de otro tipo se admitiera, el encoder textual de
CrossText2Loc recibiría un descriptor distinto para recuperar imágenes
OSM. F5.3 extrae desde evidencia literal y un consumidor que reciba
solo el inglés puede perder el referente o proponer otro tipo. OSM
distingue entidades con etiquetas diferentes. Un `bank` afirmativo
mal admitido podría alimentar un claim visual de entidad bancaria.
La falta de visibilidad y la incertidumbre siguen sujetas al gate
visual. Estos efectos son hipótesis de integración. El cotejo léxico
usó el literal, las anotaciones y la terminología publicada, sin
consultar rankings, GT ni fotos privadas.
[CrossText2Loc, ICCV 2025](https://openaccess.thecvf.com/content/ICCV2025/papers/Ye_Where_am_I_Cross-View_Geo-localization_with_Natural_Language_Descriptions_ICCV_2025_paper.pdf) ·
[Contrato F5.3](../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md#04-integracion-ia-phase5_geographic_extraction) · [Gate visual](../fases/04_integracion_ia/Refinamiento/VLM/README.md#04-integracion-ia-phase_vlm_visual_reranking_plan).

### Vocabulario y alcance del comparador

El snapshot F3 ampliado contiene, en Centro y Retiro respectivamente,
48 y 62 `amenity=fountain`, 65 y 43 `amenity=drinking_water`, 558 y 285
`amenity=bench`, y 43 y 11 `amenity=bank`. Son recuentos de objetos por
archivo regional. Los dos archivos también distinguen cruces, plazas,
senderos, setos, estanques y monumentos. La frecuencia ayuda a auditar
el catálogo. La elección de sentido se basa en el literal. Las guías
municipales usan `fountain`, `pond`, `hedge`, `walk` y `monument` en
jardines, y `square` y `fountain` en descripciones urbanas. CVG-Text
ilustra el valor de describir cruces y otros puntos observables con
detalle, en inglés de escena.
[Catálogo ampliado](../fases/02_cartografia_osm/Preparacion/README.md) ·
[Cartografía municipal de Retiro](https://www.madrid.es/UnidadesDescentralizadas/ZonasVerdes/TodoSobre/PlanesDirectoresParques/PDRetiro/PD%20Retiro%20diciembre%202024%20formato%20web.pdf#page=198) ·
[Guía municipal en inglés](https://www.madrid.es/UnidadesDescentralizadas/Agenda21/Publicaciones/Desplegable%20Retiro/DesplegableRetiro_ingl%C3%A9s%20.pdf#page=5) ·
[Fuentes urbanas y de jardín](https://www.esmadrid.com/en/madrid-iconic-fountains).

| Término | Sentido respaldado por el texto | Referencia cartográfica |
| --- | --- | --- |
| Fuente | Fuente ornamental → `decorative fountain` u `ornamental fountain`. Manantial → `spring`. Surtidor potable → `drinking fountain`. Punto potable sin tipo concreto → `drinking water point`. | [`amenity=fountain`](https://wiki.openstreetmap.org/wiki/Tag:amenity=fountain), [`natural=spring`](https://wiki.openstreetmap.org/wiki/Tag:natural=spring), [`amenity=drinking_water`](https://wiki.openstreetmap.org/wiki/Tag:amenity=drinking_water). |
| Banco | Asiento → `bench`. Entidad → `bank`. Sucursal → `bank branch`. Orilla fluvial → `riverbank`. | [`amenity=bench`](https://wiki.openstreetmap.org/wiki/Tag:amenity=bench), [`amenity=bank`](https://wiki.openstreetmap.org/wiki/Tag:amenity=bank). |
| Paso, cruce | Paso de peatones → `pedestrian crossing` o `crosswalk`. Paso subterráneo → `underpass`. Cruce de calles → `junction` o `intersection`. | [`highway=crossing`](https://wiki.openstreetmap.org/wiki/Tag:highway=crossing). |
| Soportal, arco | Paso cubierto por arcos → `arcade` o `arcaded walkway`. Pórtico con columnas → `portico` o `colonnade` cuando proceda. Arco arquitectónico → `arch`. | [`covered=arcade`](https://wiki.openstreetmap.org/wiki/Item:Q23627). |
| Estanque, seto | Estanque → `pond`, con tamaño y uso si se indican. Seto → `hedge`. | [`water=pond`](https://wiki.openstreetmap.org/wiki/Tag:water=pond), [`barrier=hedge`](https://wiki.openstreetmap.org/wiki/Tag:barrier=hedge). |
| Glorieta | Tráfico circular → `roundabout`. Cenador de jardín → `gazebo`. Una glorieta ornamental abierta puede ser un `circular garden space`. | [`junction=roundabout`](https://wiki.openstreetmap.org/wiki/Tag:junction=roundabout), [`shelter_type=gazebo`](https://wiki.openstreetmap.org/wiki/Tag:shelter_type=gazebo). |
| Muelle | Atraque saliente → `pier`. Atraque a lo largo de la orilla → `quay` cuando la forma se indique. Muelle de mercancías de edificio → `loading dock`. | [`man_made=pier`](https://wiki.openstreetmap.org/wiki/Tag:man_made=pier). |
| Vía, paseo, calzada | Vía ferroviaria → `railway track`. Vía urbana → `street` o `road` según el tipo. Paseo peatonal → `promenade` o `walkway` según la función. Calzada como parte de una vía → `carriageway` o `roadway`. | [`railway=rail`](https://wiki.openstreetmap.org/wiki/Tag:railway=rail), [`highway=pedestrian`](https://wiki.openstreetmap.org/wiki/Tag:highway=pedestrian). |
| Plaza, sendero, monumento | Espacio público → `public square` o `plaza`. Sendero → `path` o `trail`. Monumento → `monument`. Usar `memorial` si se expresa función conmemorativa. | [`place=square`](https://wiki.openstreetmap.org/wiki/Tag:place=square), [`highway=path`](https://wiki.openstreetmap.org/wiki/Tag:highway=path), [`historic=monument`](https://wiki.openstreetmap.org/wiki/Tag:historic=monument). |

### Alternativas ensayadas sin generación

| Alternativa | Resultado offline y decisión |
| --- | --- |
| A. Solo instrucción general | El texto histórico de las instrucciones ya pedía reproducir la ambigüedad. La salida registrada concreta sentidos. La eficacia de una instrucción nueva requiere generación. |
| B. Glosario contextual en el prompt | El diff y los IDs muestran que solo se añade un párrafo sobre pistas explícitas, ejemplos y retención del término original cuando sea necesario. La eficacia generativa queda pendiente. |
| C. Detección determinista | Las dos fuentes históricas quedan clasificadas como ambiguas. El detector acotado distingue sentidos marcados y permite conservar cantidad y alcance. No edita el literal ni el inglés. |
| D. Validación v4 | V4 devuelve `UNVERIFIED` en ambos históricos y en las dos referencias nuevas sin extensión. Con las equivalencias de análisis ambos controles nuevos se admiten. Los controles de cambio de significado se bloquean. |
| E. Combinación elegida | A y B forman un único párrafo. C y D se aplican en el cotejo v4, con el léxico de cobertura publicada. Una sola generación por entrada y el mismo contrato nativo. |

El candidato usa un vocabulario corto de equivalencias explícitas al
analizar proposiciones. Las formas admitidas comparten categoría solo
cuando mantienen el significado y la flexión. Para usos fuera de la
cobertura, la decisión es conservadora. La pista «banco de madera», de
piedra o de metal se interpreta como asiento en la gramática
cartográfica acotada y se verifica su material. Cuando el literal deja
abierto el tipo, el prompt solicita un equivalente de amplitud similar
o el sustantivo original entre comillas, y el comparador impide
publicar una lectura no sustentada. Los originales y sus recibos
quedan intactos. [Adaptador](../src/tfg_phase0/qwen_cartographic_lexicon.py) ·
[Perfil](../src/tfg_phase0/qwen_fidelity_lexical.py) ·
Diff del prompt (evidencia local).

### Autorización singular pendiente

SHA-256 del alcance `02de0cbca4d4e3d8ca9347dec14425e3c69d3a1d49e2185cb815cecd0077e26f`.
Los controles nuevos son composiciones sintéticas independientes de
`tower-wall`, `door-bench` y de las frases usadas para diseñar el prompt.
Cada referencia se custodia fuera de la entrada. El replay local del
tokenizer permitió las referencias en 81 y 87 tokens y su EOS 151645.
Por caso, vetó el EOS en nueve formas inválidas. La gramática conserva
SHA-256 `6d08d9c69151bba93ca45ab4ce7f03fc43c9c494d41f4aee1538e0dbb0562822`.
Los dos planes fueron reconstruidos también en el intérprete aislado
del worker. Pasaron 182 pruebas, con un piloto histórico archivado
omitido. Alcance (evidencia local) ·
Prueba del tokenizer (evidencia local).

| Orden | Control | Entrada | Salida máxima |
| --- | --- | ---: | ---: |
| 1 | `garden-water-and-road`. Fuentes ornamentales, manantial, cantidad, dentro del jardín, glorieta de tráfico, orientación, visibilidad y ausencia. | 729 | 256 |
| 2 | `square-seating-and-crossing`. Asiento, sucursal bancaria, incertidumbre, presencia, visibilidad y paso de peatones definido a la izquierda de la torre. | 736 | 256 |

Dos lanzamientos secuenciales, uno por control. 1.465 tokens de
entrada y hasta 512 de salida en conjunto. Qwen3-8B original
`b968826d9c46dd6066d109eabc6255188de91218`, GB10 BF16 SDPA, 32 GiB
y watchdog de 240 s por operación. Cada operación exige ventana
pasiva de 60 s, preflights, postflight, StageLease y DQ56 v4. El
segundo despacho exige liberación acreditada del primero. El presupuesto
permite cero reintentos, descargas y fallback a CPU.

La aceptación requiere 2/2 terminales `SUCCEEDED` con liberación
verificada, EOS nativo y array admitido, y 2/2 admisiones del cotejo
contextual y del control independiente por proposición. Una
paráfrasis válida cuenta por su significado. Se exige conservar
sentidos respaldados, determinación, participantes, relación, cantidad,
negación, visibilidad e incertidumbre, sin relaciones añadidas. Una
vez cumplido, se cierra la calificación acotada y se pasa a preparar la
autorización efectiva de DialogueVPR. La autorización se solicita para
este sello y estos dos lanzamientos.

### Política propuesta para ejecución desatendida

El frontend ordinario y el factorial compartirán la decisión textual
antes de actualizar descripción, consultar CrossText2Loc o alimentar
claims. El factorial reutiliza el almacén ordinario. La política se
fijará en el manifiesto activo antes de la ejecución y conserva un
recibo con el literal, salida, decisión, versión y liberación.

| Resultado | Acción automática |
| --- | --- |
| Admitida | Publicar la traducción intacta. Para un turno semánticamente redundante, mantener el estado anterior. |
| Error semántico verificable | Cerrar la operación textual con su evidencia. E0 queda sin ranking de la configuración afectada. En diálogo, conservar el último ranking admitido con estado parcial. |
| Ambigüedad | Conservar el literal y el recibo de abstención. La palabra retenida entre comillas queda fuera de las afirmaciones publicadas. Una aclaración del testigo puede formar parte de un turno Flexible que ya esté autorizado. |
| `UNVERIFIED` | Registrar falta de cobertura y terminar el paso. La fila factorial conserva el motivo para el análisis y las demás filas autorizadas pueden continuar cuando se acredite la liberación. |
| Fallo estructural | Archivar array y telemetría disponibles, marcar fallo estructural y cerrar el paso. |
| Fallo computacional | Aplicar el terminal del supervisor. Si la liberación es desconocida, pausar el despacho. Si está verificada, reconciliar la operación registrada y permitir las siguientes filas independientes dentro de la ventana autorizada. |

La recuperación comprende la lectura de recibos durables de la misma
invocación y el cierre determinista del expediente. Una regeneración
exigiría un permiso y un límite distintos. El candidato conserva
cero reintentos. Cambiar a otra variante alteraría el tratamiento
factorial. Los resultados parciales mantienen su etiqueta de fallo o
abstención y quedan auditables sin revisión humana por traducción.

### Compatibilidad de la trayectoria DialogueVPR

Se verificaron los 30 activos, los IDs de los 458 tokens y el plan E0
fijo. El tokenizer local mide 712 tokens para el prompt léxico completo
en esa misma escena. El E0 histórico conserva su sello y su ruta. El
sucesor de compatibilidad conserva exactamente la entrada y los IDs de
los 458 tokens, aplica LMFE y EOS en el worker, y exige el mismo
cotejo contextual antes de admitir la salida. El párrafo nuevo queda
reservado para las actualizaciones Flexible y los casos de calificación.
El supervisor y el worker aislado reconstruyeron el plan sucesor con
el mismo presupuesto, sin lanzar. Para habilitar la trayectoria aún
se debe ligar el resultado de Qwen y conectar los materializadores y
verificadores de terminal de esta sesión. El candidato queda sin
autoridad de despacho.
Comprobación de compatibilidad (evidencia local) ·
E0 de 458 tokens con gramática (evidencia local).

El registro derivado admite la trayectoria humana ordinaria con 18
ranuras, 11 lanzamientos GB10 y cero llamadas de observador. Sus tres
ranuras de respuesta humana se ligan a Q1 v2, Q2 v4 y Q3 v5. Cada
lanzamiento DQ-Pilot puede producir una principal y hasta dos
aclaraciones relacionadas. Las tres interrogativas viajan juntas y
consumen una única ranura de pregunta y una sola respuesta literal.
El total máximo de seis aclaraciones está dentro de las nueve
interrogativas y no añade inferencias. Una aclaración fuera de esa
salida que requiera nueva generación necesita alcance autorizado.
Cada respuesta admitida precede a una actualización textual y una
recuperación CrossText2Loc. El panel sale del Top-10 y la reserva
conserva 50 candidatos. Las 64 vistas se cotejaron por inventario
sellado. El montaje de historial compacto pasó las 26 pruebas
de Flexible. El montaje previo de repetición exacta no reconoce v5.
Los planes efectivos deben fijar las tres versiones de pregunta de
forma explícita. El gate VLM conserva su espera del primer handoff admisible.

## Resultado de la validación final de Qwen contextual

El titular autorizó y se consumieron los dos lanzamientos del alcance
`02de0cbca4d4e3d8ca9347dec14425e3c69d3a1d49e2185cb815cecd0077e26f`.
Coincidieron el SHA-256, los activos y los planes reconstruidos en el
supervisor y el intérprete aislado. Las dos ventanas de 31 muestras
fueron `pass_clean`. Pasaron los preflights previo y del supervisor.
El segundo caso empezó después del postflight y de acreditar la
liberación completa del primero. Ambos terminaron con PID 0,
cgroup retirado, CUDA sin procesos y StageLease libre. Hubo cero
reintentos, descargas y fallback a CPU. Las referencias independientes
se usaron en el cotejo posterior.
Calificación y recibos individuales (evidencia local).

| Caso | Computación | Array y EOS | Cotejo contextual e independiente |
| --- | --- | --- | --- |
| `garden-water-and-road` | `STOPPED_MEMORY`, 729 tokens de entrada. DQ56 detuvo tras el primer token. | Sin salida completa ni recibo EOS. | Sin salida evaluable. |
| `square-seating-and-crossing` | `SUCCEEDED`, 736 de entrada y 70 de salida. | Array E0 admitido con EOS 151645. | V4 contextual `UNVERIFIED`. Fallo semántico en el cotejo independiente. |

En el primer caso, DQ56 v4 registró 18 muestras `OK`, un aviso por PSI
global aislado (`some` 552 µs y `full` 549 µs) y un `STOP` por
`host_psi_stall_above_isolated_limit` (`some` 3.610 µs y `full`
3.598 µs). La última muestra tuvo `avg10` de 0, cgroup de 1.691.488.256
bytes, sin deltas bloqueantes de vmstat ni eventos OOM. Las trazas
acreditan prefill y primer token antes del veto. El registro del host
acredita el motivo del veto y deja abierta la causa del pulso global.
Recibo del jardín (evidencia local).

El segundo devolvió una fila E0 con una unidad y `replaces` vacío.
Su texto literal fue el siguiente.

> There is a bench in the square. I cannot confirm if there is a bank. I see the pedestrian path. The pedestrian path is to the left of the tower.

La primera proposición conserva un asiento presente en la plaza. La
segunda conserva la incertidumbre y omite la especificidad de
«sucursal bancaria». `Bank` puede referir a la entidad sin especificar
su sucursal. En la tercera y cuarta, `pedestrian path` cambia el
referente de «paso de peatones». Conserva visibilidad, izquierda y
la torre definida, pero atribuye la relación a otro tipo de vía.
`Pedestrian crossing` y `crosswalk` expresan el significado anotado.
La salida conserva el número singular y la distinción entre presencia,
visibilidad e incertidumbre. No hay proposición de ausencia en este
caso. V4 contextual vetó la admisión por cobertura y el cotejo
independiente identificó las pérdidas concretas.
Recibo de la plaza (evidencia local).

| Fase medida (s) | Jardín | Plaza |
| --- | ---: | ---: |
| Ventana pasiva | 60,05 | 60,03 |
| Preflight previo | 8,32 | 8,30 |
| Despacho con preflight del supervisor y postflight | 36,29 | 45,80 |
| Verificación de checkpoint | 9,03 | 9,22 |
| Primer token | 4,49 | 4,48 |
| Generación completa | — | 13,48 |
| Cotejo de liberación | 0,03 | 0,03 |

**Calificación acotada `NOT_QUALIFIED`.** Con dos lanzamientos
consumidos hubo un éxito computacional y estructural, cero admisiones
semánticas y una salida semánticamente evaluable. El requisito de
dos pases completos queda incumplido. El candidato queda fuera del
perfil común ordinario y factorial. La trayectoria de 18 operaciones,
el E0 de 458 tokens y el borrador compuesto permanecen en preparación.
El VLM sigue pendiente del primer handoff admisible.

## Normalización léxica y cierre del componente textual

El alcance contextual consumido conserva su veredicto histórico. El
jardín sigue como `STOPPED_MEMORY`, con semántica `NOT_EVALUATED`. La
plaza conserva el fallo semántico de la salida cruda y su resultado
computacional satisfactorio. El replay siguiente evalúa un componente
distinto, con Qwen, normalización opcional y admisión v4 contextual.

### Diagnóstico y elección

| Literal y salida | Diagnóstico | Condición de normalización |
| --- | --- | --- |
| «sucursal bancaria» → `bank` | Pérdida de especificidad. El inglés puede aludir a la entidad sin decir que se trata de una sucursal. | El literal fija la sucursal. `bank branch` conserva número, modalidad de incertidumbre y predicado de existencia de esa cláusula. |
| «paso de peatones» → `pedestrian path` | Cambio de tipo de referente. Un camino peatonal no implica un cruce. Las dos ocurrencias afectan a visibilidad y participante de la relación. | `pedestrian crossing` o `crosswalk` denotan el tipo literal. Cada una de las dos ocurrencias puede ligarse a su proposición por separado. |
| «fuentes» y «banco» sin calificador en los dos históricos | Ambigüedad real. La falta de cobertura de v4 antiguo se conserva en sus recibos. | Abstención. El texto disponible deja abierto el subtipo. |
| `crosswalk` para «paso de peatones» | Paráfrasis ya admitida por v4 contextual. | Mantener el inglés original y su formato. |

**Protección antes de traducir.** El mecanismo existente protege
topónimos con marcadores y los restaura en su idioma original. La
prueba local mostró que veta el registro de la expresión repetida
«paso de peatones». Para proteger expresiones cartográficas en inglés
haría falta una identificación por ocurrencia y una restitución
bilingüe con número y determinación. Eso altera la entrada y requiere
volver a acreditar su comportamiento generativo y sellar nuevos IDs.

**Corrección localizada posterior, elegida.** La candidata usa la
taxonomía del glosario de OSM ya auditado y seis clases de pérdidas
léxicas previstas. Solo propone un cambio si una forma de salida
enumerada, al corregirse, produce exactamente una proposición
comprobable con una única cita literal del tipo, número y contexto
correctos. Conserva los demás caracteres de la unidad y ajusta `a/an`
cuando el cambio lo requiere. Una segunda lectura del tipo, una cita
duplicada o varias sustituciones compatibles en la misma cláusula
impiden elegir. El comparador contextual debe admitir el bloque
completo antes de entregar las unidades. Así una relación inventada
en otra cláusula bloquea la publicación, incluso si hay una
corrección local válida. La fuente y el JSON crudo quedan separados
de la propuesta normalizada. No se altera el prompt de Qwen.
[Implementación](../src/tfg_phase0/qwen_cartographic_normalization.py) ·
[Glosario](#vocabulario-y-alcance-del-comparador).

### Replay y límites

| Evidencia | Resultado del candidato offline | Mediana / p95 CPU |
| --- | --- | ---: |
| `tower-wall` | `AMBIGUOUS_LEXEME`, cero cambios, cero unidades admitidas. | 0,25 / 0,25 ms |
| `door-bench` | `AMBIGUOUS_LEXEME`, cero cambios, cero unidades admitidas. | 0,28 / 0,28 ms |
| `square-seating-and-crossing` | `UNVERIFIED` en crudo. Una corrección de sucursal y dos de cruce. V4 contextual admite las cuatro proposiciones del texto normalizado. | 1,21 / 1,22 ms |

Son 300 mediciones por caso sobre la salida ya disponible. El recibo
liga fuentes y salidas históricas selladas. Guarda el texto español,
las entidades localizadas con offsets, el inglés crudo, el veredicto
inicial, las sustituciones propuestas con sus citas y la decisión
final. El campo de texto usado por CrossText2Loc queda vacío. Hay una
proyección reproducible del texto admisible y cero llamadas a CT2L.
Recibo offline (evidencia local).

Pasaron 206 pruebas focalizadas, incluidos los controles históricos
de v4. Las entradas independientes comprueban paso subterráneo,
surtidores potables, glorieta de tráfico, fuente ornamental y
sucursales en plural. También comprueban detección de relaciones
inventadas, cambio de número, polaridad, visibilidad, incertidumbre,
referentes, duplicación y ambigüedad. Se verificaron E0 como array
de bloques y E1–E3 como arrays de unidades sin `replaces`, con
historial admitido y preservación de unidades anteriores. Los casos
negativos de la muestra quedaron sin publicación. Una paráfrasis
como `a branch office of a bank` queda `UNVERIFIED` por cobertura.
También queda fuera un error de vocabulario desconocido o con más
de una alineación viable. Esas abstenciones son límites de cobertura
y no errores semánticos declarados. Las pruebas son sintéticas y
el replay corrige una sola salida real del modelo. No acreditan una
tasa de acierto sobre la campaña.
[Controles independientes](../fases/04_integracion_ia/Qwen/tests/test_qwen_cartographic_normalization.py).

El tokenizer local del entorno independiente admitió EOS para los
arrays de control E1, E2 y E3 y para `[]` en redundancia. LMFE vetó
el cierre de cuatro variantes inválidas, con objeto raíz, propiedad
extra, clave duplicada y truncamiento. La comprobación usó el parser
con caché y CUDA oculta, sin cargar pesos. El worker Flexible efectivo
sigue pendiente de esa vinculación.

### Criterio de aceptación del componente

Cada operación debe dejar terminal computacional, EOS y formato
verificados, salida cruda y liberación. Las diferencias corregidas
han de cotejarse contra una cita literal y producir una admisión
completa reproducible. Una abstención por cobertura, conflicto o
ambigüedad preserva estado y recibo y bloquea el consumidor. Tras un
turno redundante acreditado se conserva el último texto admisible.
Una salida incompleta mide el comportamiento computacional y se
excluye del denominador de fidelidad. La calificación acotada del
componente requiere acreditar esas condiciones en ejecución real
con el mismo camino de admisión para E0 y actualizaciones, y sin
publicar proposiciones conocidas como incorrectas. Una corrección
determinista acreditada permite que el componente apruebe aunque
la salida cruda haya fallado el cotejo. El veredicto del modelo
aislado y el del componente se registran por separado.

### Trayectoria condicionada por E0

El registro derivado tiene un contrato sucesor que liga entrada y
plan nativos de E0, política textual y custodia. El primer Qwen
cumple a la vez la función de prueba real y de primera operación.
Las pruebas offline comprobaron que CT2L solo se deriva a partir de
un terminal E0 admitido y liberado. Un veto termina la trayectoria.
El máximo conserva 18 operaciones y 11 lanzamientos GB10 (4 Qwen,
4 CT2L y 3 DQ-Pilot), Top-50, panel Top-10, las 64 vistas por
inventario, Q1 v2, Q2 v4 y Q3 v5. Las tres respuestas literales
pueden responder de forma conjunta a una pregunta y hasta dos
aclaraciones relacionadas. Una generación posterior consume otra
ranura y exige quedar incluida en el alcance aprobado. El veto en
E0 deja un máximo consumido de un lanzamiento y cero CT2L.

El E0 de 458 tokens queda de referencia. El replay identificó un
bloqueo determinista para su admisión automática actual. La posición
en el espacio pavimentado y la cruz de piedra sobre un pedestal
delante del observador quedan fuera de la cobertura de v4. Una
traducción offline fiel también queda `UNVERIFIED`. Ampliar la
cobertura general o fijar una revisión literal independiente de
desarrollo requiere un criterio explícito en el alcance sucesor.
Además, se deben conectar los materializadores y verificadores
nativos de la sesión, la gramática Flexible al worker de E1–E3 y el
consumo del recibo final por CT2L. El recibo offline contiene el
presupuesto y la derivación candidata, sin autoridad de despacho.
La aptitud ejecutable queda pendiente de esos enlaces. El borrador
anterior y sus 458 IDs conservan su sello.
Presupuesto y comprobación de cobertura (evidencia local).

### Lectura del veto DQ56

El `STOP` ocurrió 0,699 s después del primer token. El intervalo
fue de 1,043 s, con máximo admisible de 2.000 µs para un aviso
aislado. El incremento fue de 3.610 µs `some` y 3.598 µs `full`,
tras el aviso de 552/549 µs. No hubo deltas locales de PSI, reclaim
directo o eventos del cgroup, ni deltas bloqueantes de vmstat en esa
muestra. El `avg10` fue 0, el cgroup ocupaba 1,69 GB y el host
tenía 94,16 GB disponibles. Los datos explican el veto por la regla
vigente y carecen de evidencia para atribuir el pulso a un proceso.
Se mantienen el aplazamiento seguro antes del lanzamiento y la
recuperación por recibos. Telemetría (evidencia local).

## Alcance sucesor de DialogueVPR con admisión contextual

### Diagnóstico de las dos proposiciones de E0

| Literal | Traducción fiel de control | Cobertura faltante en v4 anterior |
| --- | --- | --- |
| «Estoy en un espacio pavimentado.» | `I am in a paved area.` | La gramática de observación solo reconocía existencia y visibilidad. Las relaciones espaciales requerían dos entidades explícitas y omitían la ubicación del propio hablante y el atributo de superficie. |
| «Delante se alza una cruz de piedra sobre un pedestal.» | `In front of me there is a stone cross on a pedestal.` | La regla egocéntrica era lateral. Faltaban profundidad egocéntrica, presentación de una entidad y la unión de material y soporte con esa misma entidad. |

El comparador ampliado coteja la ubicación en primera persona y los
atributos de superficie, y coteja presentación, profundidad y soporte
sobre un referente común. Reutiliza el análisis de determinación,
número, material, visibilidad, negación y modalidad. El vocabulario
añadido se limita a tres tipos. Las reglas se componen también con
plazas, jardines, torres, puertas y puentes. La traducción de control
de E0 pasa íntegra sin sustituciones. La prueba emplea el literal y
una traducción de control. El cotejo operativo deriva sus hechos del
literal y de la salida disponible en cada ronda.
[Gramática de posición](../src/tfg_phase0/dialogue_observer_position.py).

| Estado | Evidencia y actuación |
| --- | --- |
| Fidelidad verificada | Todas las proposiciones del bloque, el historial y sus referentes coinciden. El componente puede publicar el texto tras el recibo de liberación. |
| Error semántico | `SEMANTIC_MISMATCH` acredita un cambio comprobable, como perder el soporte, cambiar delante por detrás o convertir falta de visibilidad en ausencia. Veto. |
| Fuera de cobertura | `UNVERIFIED` identifica cláusulas sin análisis suficiente. Un cotejo independiente puede reconocer fidelidad en esta clase. El coordinador conserva el recibo y se detiene. |
| Ambigüedad real | `AMBIGUOUS_LEXEME` o `AMBIGUOUS_REFERENCE` conserva el literal sin elegir un sentido o referente. Veto. |
| Contradicción | `CONTRADICTION` identifica hechos incompatibles. Una rectificación literal de cantidad requiere exactamente una proposición equivalente y un único objetivo activo. |
| Error estructural | Fallo de array, turno, topónimos, cierre EOS o proyección. La fidelidad queda sin evaluar. |
| Fallo computacional | Terminal interrumpido, fallo del worker, STOP de DQ56 o liberación sin acreditar. La fidelidad queda sin evaluar. |

Una respuesta redundante verificada admite el array vacío y preserva
la consulta. Ante una corrección de vocabulario, el normalizador liga
cada edición a la cita literal y comprueba el bloque completo. El
recibo, el original crudo de Qwen y el texto efectivo se conservan
en el checkpoint. La normalización sigue como candidata a
validación integrada. Se conservan las 206 pruebas históricas, los
ocho controles EOS y las mediciones de CPU, incluida la mediana de
1,21 ms y el p95 de 1,22 ms del replay de plaza.

### Coordinador y alcance condicionado

El perfil candidato `gb10_ats_contextual` conserva el prompt E0
y aplica el array de bloques restringido. E1–E3 usan el array de
unidades Flexible v4 junto con LMFE y el mismo cotejo posterior.
La proyección nativa y la de Atlas pueden transportar la prueba de
EOS. El coordinador verifica su terminal y liberación, conserva la
admisión y liga CT2L a la huella de ese recibo. Un reinicio con
terminal exitoso persistido permite recuperar la proyección sin
reexpedir Qwen. Las pruebas offline recorren E0–E3 con dobles,
normalización, corrección, redundancia y vetos en cada ronda. El
handoff mantiene el contrato de proyección del catálogo ampliado.
Pasaron 263 regresiones focalizadas, incluidas las de transporte
PGX, publicación, montajes, proyección y recuperación.
[Coordinador](../backend/atlas_api/dialogue_sessions.py) ·
[Controles](../fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_contextual_trajectory.py) ·
[Handoff](../backend/atlas_api/dialogue_handoff.py).

El manifiesto sucesor (evidencia local)
tiene SHA-256 `f4791504de7b10731d73fd351a4a89e4bc19f3f1559617aa0358d05f0bddfd18`.
Los dos puntos de entrada nativos reconstruyeron el mismo plan E0
`1d35ec0a2554edf101afdae556ba208273d5b0901960ec412e6cbbb800db18ee`.
Se cotejaron 39 activos, 458 tokens y el SHA-256 de sus IDs. El máximo
de salida sigue en 256 tokens. Los ocho controles Flexible
comprobaron con el tokenizer local E1–E3, redundancia, raíz inválida,
propiedad extra, clave duplicada y truncamiento. Las 64 vistas se
cotejaron por inventario. Cero inferencias y cero vistas abiertas.

| Presupuesto | Alcance sucesor |
| --- | --- |
| Total | 18 operaciones y 11 lanzamientos GB10 secuenciales. |
| Modelos | 4 Qwen, 4 CrossText2Loc y 3 DQ-Pilot. |
| CPU y respuestas | 3 paneles, 3 respuestas humanas y 1 handoff. |
| Límites | 3.420 s de watchdogs, ventana máxima de 5.400 s, cero reintentos, descargas o fallback a CPU para modelos. |
| Flexible | Q1 v2, Q2 v4 y Q3 v5. Hasta dos aclaraciones relacionadas dentro de cada generación y seis en total, con una respuesta literal conjunta por ronda. |
| Generación posterior | Una inferencia adicional de DQ-Pilot exige una ranura extra. Solo ese cambio eleva el total a 19 operaciones, 12 lanzamientos y 3.720 s de watchdogs. Una respuesta o actualización propia se presupuestará por operación en el alcance correspondiente. |
| Salida | Reserva Top-50, panel Top-10 con 9–10 vistas locales distintas y handoff con el ranking final. VLM se autoriza por separado. |

El manifiesto está en `PENDING_EFFECTIVE_DISPATCH_BINDINGS`. Antes
de solicitar autorización hay que vincular, en una misma sesión,
los materializadores y verificadores efectivos de CT2L y DQ-Pilot,
el inventario cerrado y exclusión fotográfica, la custodia efectiva
del despacho y la autorización compuesta al manifiesto final. El
alcance actual contiene el paquete E0, el orden, las huellas y los
criterios de las operaciones posteriores. Una ejecución autorizada
empieza por este E0, aplica las guardas DQ56 y continúa solo por
terminales admitidos y liberados. Un veto E0 consume a lo sumo un
lanzamiento y cero CT2L. Un veto posterior conserva el último
checkpoint admitido.

### Primer VLM postdiálogo

El primer handoff elegible requiere ranking y Top-50 sellados, un
claim literal comprobable y una vista local autorizada compatible.
Se preparará el lanzamiento conjunto de Qwen3-VL-8B-Instruct en
GB10 BF16 SDPA con beta 0,1, lambda 0, normalización Top-50 y gate
conservador vigente. El éxito requiere un veredicto visual válido
sobre al menos un claim admisible. El fallback exacto conserva el
resultado de referencia y queda registrado como fallback. La
calificación funcional acotada de F5.3 sigue cerrada.

## Sesión humana de DialogueVPR preparada para autorización

El manifiesto efectivo (evidencia local)
está en `SEALED_FOR_APPROVAL`. Su SHA-256 es
`86d34da78759bcb2b7b7c39dd3d70b45f694baf0bb69642f84883dd393b4badc`.
El manifiesto vincula la sesión `ID_LOCAL`,
el paquete E0 de 458 tokens y 256 de salida, la custodia local de
despacho y los enlaces de los tres workers. El texto y el cotejo
aceptados se conservan con sus huellas. Se verificaron 190
dependencias de código y se reconstruyeron y comprobaron paquetes
CT2L y DQ-Pilot con sus verificadores reales. El control DQ empleó
nueve vistas y una vacante intermedia en el Top-10. Las tres sondas
montaron los perfiles exactos e inspeccionaron los nodos GB10 y las
guardas DQ56 con cero contextos CUDA y cero inferencias.
Recibos (evidencia local) ·
Materialización (evidencia local).

| Etapa | Perfil y condición de admisión |
|---|---|
| Qwen E0–E3 | Qwen3-8B BF16 SDPA en el entorno independiente sellado. JSON y EOS, salida cruda, normalización localizada cuando proceda y verificación íntegra v4. CT2L queda condicionado a la liberación y al recibo de admisión de la ronda. |
| CT2L E0–E3 | Entorno independiente CT2L y loader `direct_mmap_text`, GB10 FP32 con TF32 de cuBLAS y TF32 de cuDNN desactivado. Catálogo de 1.671 candidatos, orden y matriz sellados. Se conservan el ranking exhaustivo, las puntuaciones, Top-50 y Top-10. |
| Panel y DQ-Pilot | 64 JPEG Mapillary cotejados con exclusión por identidad, URL, SHA-256 y huella perceptual. Selector CPU de Top-10 con 9–10 vistas por panel. DQ-Pilot en su entorno independiente GB10 BF16 SDPA, Q1 v2, Q2 v4 y Q3 v5. El panel y la pregunta deben pasar sus verificadores. |
| Respuesta y cierre | El titular responde tres veces. Se conserva cada respuesta literal, se actualiza la descripción y se genera un ranking nuevo. El handoff liga la reserva ordenada, el ranking E3, las puntuaciones y el historial admitido. |

El preflight de cada operación comprueba la ventana viva y StageLease.
La autorización compuesta liga manifiesto, sesión y vencimiento.
Cada ranura deriva un permiso de un solo uso y liga sus recibos
predecesores. Tras interrupción, el coordinador reconcilia solo la
invocación registrada y verifica su liberación. Un terminal incierto,
veto semántico, fallo de formato, veto de memoria, panel insuficiente
o expiración detiene el trayecto y conserva los checkpoints. Durante
la preparación estaban libres StageLease y GB10, sin modelos
residentes en Ollama ni otros procesos de pipeline identificados.
[Coordinador ordinario](../backend/atlas_api/dialogue_ordinary.py).

El alcance máximo es de **18 operaciones y 11 lanzamientos GB10**.
Incluye 4 Qwen, 4 recuperaciones, 3 DQ-Pilot, 3 paneles, 3 respuestas
y 1 handoff. Incorpora hasta dos aclaraciones relacionadas en cada
generación DQ-Pilot, con una respuesta literal conjunta. Una
generación posterior sobre el mismo estado, integrada antes de
comprometer esa respuesta, costaría una operación DQ adicional
(19 operaciones, 12 lanzamientos, 3.720 s de watchdogs). Una
pregunta posterior con respuesta y actualización propias añade
DQ-Pilot, respuesta, Qwen y CT2L (22 operaciones, 14 lanzamientos,
4.320 s). Si exige un panel nuevo suma otra operación CPU y 60 s
(23 operaciones, 14 lanzamientos). Estos costes son ramas de un
alcance futuro si se necesitan. El sello actual autoriza las
aclaraciones de la generación principal y las tres rondas
contempladas.

Las referencias históricas suman unos 8,5 min de actividad por los
11 lanzamientos. Para esta ruta se prevén 10–15 min de trabajo
técnico más la espera de las tres respuestas. La suma de los
watchdogs es 3.420 s y la ventana máxima 5.400 s. La terminal presenta
las preguntas de una en una. Si se agota la espera de 120 s, deja
el checkpoint de respuesta pendiente dentro de la ventana.
[Inventario histórico](#inventario-de-latencias).

La custodia ordinaria usa un expediente privado, montajes por
operación, guardas DQ56 y StageLease común. El controlador local
puede consultar el inventario de contenedores del host como parte
del preflight histórico, y los workers están aislados de Docker y
de los gestores. La ejecución humana no utiliza observador
automatizado, egreso, Codex, cuota o custodia científica de
expedientes. La instalación factorial sigue su propio manifiesto.
[Separación operativa](PGX_ACTIVACION_OPERATIVA.md#activación-pendiente-de-atlas-y-reversión).

El primer handoff con evidencia elegible habilitará un alcance VLM
separado con Qwen3-VL-8B-Instruct en entorno independiente, worker
conjunto GB10 BF16 SDPA, Top-50, beta 0,1, lambda 0, normalización
vigente, gate conservador y fallback exacto. Un fallback ambivalente
o neutro queda registrado como tal. F5.3 mantiene el cierre
funcional acotado.

## Resultado de la trayectoria ordinaria autorizada

El 2 de diciembre de 2026 se ejecutó el primer despacho del alcance
autorizado `86d34da78759bcb2b7b7c39dd3d70b45f694baf0bb69642f84883dd393b4badc`.
Se verificaron el sello, 190 dependencias, StageLease, los activos de
E0 y CrossText2Loc y 64 vistas locales con sus exclusiones. Pasó el
preflight vivo y se arrancó el worker Qwen E0 en el perfil GB10 BF16
SDPA previsto. El worker verificó el checkpoint original y se detuvo
con código de salida 1 al importar `Qwen3ForCausalLM`, antes de
inicializar CUDA. El terminal publicó `FAILED` y la admisión quedó
en `not_evaluated` por fallo computacional.

El postflight acreditó el proceso terminado, el cgroup retirado,
cero PID CUDA y la liberación de recursos. StageLease quedó libre.
MemoryGuard DQ56 v4 registró `OK` en sus 19 muestras. Se consumió
1 de 18 operaciones y 1 de 11 lanzamientos previstos para GB10.
Cero generaciones, reintentos, descargas y respuestas humanas.
Checkpoint (evidencia local) ·
Terminal y postflight (evidencia local) ·
Registro del worker (evidencia local).

| Medida observada | Resultado |
|---|---:|
| Sesión desde encolado hasta parada | 43,13 s |
| Trabajo técnico de la sesión | 43,13 s |
| Espera humana | 0 s |
| Despacho y supervisión Qwen E0 | 40,17 s |
| Ventana muestreada de estabilidad del preflight | 8,12 s |
| Verificación del checkpoint dentro del worker | 9,14 s |
| Ventana muestreada en el postflight | 8,11 s |
| Memoria disponible mínima observada por DQ56 | 95.777.439.744 bytes |
| Cgroup máximo muestreado por DQ56 | 430.206.976 bytes |
| RSS al terminar de verificar el checkpoint | 664.420 KiB |
| PSI `avg10` global y de cgroup en las muestras | 0,00 |
| PID CUDA observados | 0 |

Las ventanas de muestreo son intervalos entre primera y última
muestra. La carga, la preparación de entradas, el prefill, TTFT y
la generación quedaron sin medición. Los 458 tokens de entrada y
el límite de 256 de salida corresponden al expediente sellado.
Preflight (evidencia local) ·
Muestreo DQ56 (evidencia local).

Q1 quedó pendiente tras detenerse E0. Sin salida textual, E0 no
alcanzó el cotejo estructural, EOS, normalización ni fidelidad.
CrossText2Loc y DQ-Pilot registraron cero despachos. Quedan pendientes
las comparaciones E0–E3 y el handoff para OSM y VLM. F5.3 mantiene
su calificación funcional acotada.

### Diagnóstico y preparación del sucesor

Una sonda de importación en CPU con montaje privado, pesos excluidos
y cero dispositivos CUDA capturó el primer error. TorchDynamo
intentó deducir el directorio de caché mediante `getpass.getuser()`.
El montaje carece de una entrada para el UID 0 del namespace.
La importación posterior encontró el registro parcial de
`precompile` y produjo la aserción visible en E0.

Con `TORCHINDUCTOR_CACHE_DIR=/tmp/atlas-torchinductor` en el tmpfs
privado se importaron `Qwen3Config` y `Qwen3ForCausalLM` y CUDA
siguió sin inicializar. Persistieron los avisos de topología CPU.
El parche candidato añade solo la variable al entorno del bootstrap.
También se verificó la importación del selector de fotografías con
Shapely 2.1.2 local para el controlador. El sucesor debe vincular
ese entorno y revalidar el montaje antes de recibir un nuevo sello.
Diagnóstico CPU (evidencia local) ·
Parche candidato (evidencia local) ·
Huellas (evidencia local).

## Alcance sucesor técnico ejecutable

El SHA-256 del sucesor es
`4fd6bae770f61e0dc33d5826a46cd7c85464386061cba7bee90e7a01fe3b8d4b`.
El E0 nuevo usa el identificador `ID_LOCAL`
y el plan nativo
`64b1f2b3403657b6afc8929a6966d7ddaa12694907dffcd8359e6240e795afac`.
Su expediente conserva el ID lógico de la sesión y reconstruye el
estado textual original de 458 tokens. El workspace nuevo separa los
checkpoints y recibe su propia autorización. El SHA anterior
`86d34da78759bcb2b7b7c39dd3d70b45f694baf0bb69642f84883dd393b4badc`
conserva el resultado `FAILED`, 43,13 s, 1 operación, 1 lanzamiento
y la admisión `not_evaluated`. Manifiesto sucesor (evidencia local) ·
Diferencias exactas (evidencia local).

| Perfil | Hallazgo y corrección técnica | Sonda final |
|---|---|---|
| Qwen textual | TorchDynamo requería un nombre para el UID 0. La ruta `/tmp/atlas-torchinductor` evita esa consulta. | Clases Qwen3 y generador importados. Recibo (evidencia local) |
| CT2L | Faltaban Pydantic y JSON Schema transitivos del puerto. Una vez visibles, TorchVision reprodujo el fallo de caché. Se añadió la clausura Python de solo lectura y la misma caché privada. | CLIP, TorchVision y cargador fijado importados. Recibo (evidencia local) |
| DQ-Pilot | Faltaba `probe_qwen3_safetensors_dropbehind.py`. Tras vincularlo, AutoProcessor reprodujo el fallo de caché. Se añadió la misma ruta privada. | Proyección DQ17, procesador, clase Qwen2.5-VL y auxiliares ATS importados. Recibo (evidencia local) |

Cada sonda abrió su propio tmpfs inicialmente vacío, verificó la caché
`0700`, constató la raíz y los activos de entrada de solo lectura y
terminó con el montaje liberado. El build local PyTorch 2.11.0+cu130
declaró CUDA 13.0. Las sondas ocultaron los nodos NVIDIA y conservaron
CUDA sin inicializar. La compatibilidad del arranque real en GB10
se comprobará durante la trayectoria autorizada. En el controlador se
selló una copia de Shapely 2.1.2 y sus bibliotecas GEOS.

El verificador comprobó las 190 dependencias históricas y cinco
nuevas vinculaciones de código, los archivos auxiliares, los activos
E0 y CT2L, el plan nativo y el bootstrap que selecciona el puerto
Qwen. El permiso anterior fue rechazado. La gramática, el comparador
v4, las reglas de ambigüedad y la normalización conservan sus bytes.
Se heredan las 263 regresiones y los ocho controles EOS Flexible.
Verificación del puerto (evidencia local) ·
[Punto de entrada](../scripts/run_ordinary_dialoguevpr_successor.py).

El presupuesto es de 18 operaciones y 11 lanzamientos GB10
secuenciales en 90 min. Incluye cuatro Qwen BF16 SDPA, cuatro CT2L
FP32 con permiso TF32, tres DQ-Pilot BF16 SDPA, tres paneles, tres
respuestas humanas y un handoff. Conserva las 64 vistas locales
cotejadas, Q1 v2, Q2 v4, Q3 v5, Top-50, Top-10 y hasta dos
aclaraciones relacionadas por generación. Cero reintentos, descargas
y fallback a CPU.

El preflight vivo, DQ56 v4, StageLease, watchdogs, exclusión y postflight
siguen siendo condiciones de ejecución. Cada Qwen debe pasar contrato,
EOS, normalización cuando proceda y fidelidad contextual, con liberación
acreditada antes de CT2L. Una salida vetada o una liberación sin acreditar
conservan el checkpoint y detienen el trayecto. Q1 se presenta para
respuesta humana antes de E1. El handoff se emite tras completar E3.
La autorización expresa sobre el SHA sucesor es el requisito pendiente
para iniciar E0.

## Resultado del sucesor en GB10

Se ejecutó E0 del SHA autorizado
`4fd6bae770f61e0dc33d5826a46cd7c85464386061cba7bee90e7a01fe3b8d4b`.
Qwen verificó el checkpoint, superó la importación y registró
`cuda_init_start`. `cudaGetDeviceCount` devolvió el error 304
«OS call failed or operation not supported on this OS». El terminal
es `FAILED`. La admisión quedó en `not_evaluated` por fallo
computacional, antes de generar texto. Se consumió un lanzamiento del
sucesor. CT2L, DQ-Pilot, Q1 y el handoff quedaron pendientes.
Checkpoint (evidencia local) ·
Registro del worker (evidencia local).

La sesión técnica duró **43,15 s**, con **40,13 s** de despacho y
supervisión, **9,05 s** de verificación del checkpoint y
**0 s** de espera humana. Las ventanas muestreadas de preflight y
postflight duraron **8,11 s** cada una. DQ56 v4 registró 19 muestras
`OK`. El postflight retiró el cgroup, comprobó cero PID CUDA
y acreditó la liberación. StageLease quedó libre y el controlador
se detuvo sin reintentar.
Terminal y liberación (evidencia local).

El arranque GB10 histórico usaba las mismas guardas DQ56 con la
vista de archivos del host. La sonda del montaje actual confirmó
los tres nodos GPU de la lista, con sus números mayor y menor y
sin `nodev` en esos binds. Confirmó también que varios archivos
de descubrimiento NVIDIA, PCI y NUMA se ven en el host y quedan
fuera de la raíz privada. La diferencia es una hipótesis para el
304. La sonda leyó metadatos sin abrir los dispositivos.
Diagnóstico de montaje (evidencia local).

Se conserva un parche candidato con seis archivos específicos de
solo lectura y el mismo conjunto de nodos y guardas. Para comprobar
su efecto se propone una única inicialización GB10 bajo las mismas
protecciones, sin cargar modelos ni generar texto. Hace falta un
permiso independiente para esa comprobación.
Parche candidato (evidencia local) ·
Comprobación propuesta (evidencia local).

## Sonda única del driver bajo montaje

Se consumió una inicialización en el alcance singular
`ddd268eb5af5640c3bf355007f53e7d33f9fe806bd36ee430b8491f531ac5f9c`.
El bootstrap incorporó únicamente los seis binds de solo lectura
del parche cotejado. La sonda acreditó su lectura, las guardas
seccomp, el PID propio y el StageLease antes de llamar a
`torch.cuda.init()`. El runtime PyTorch 2.11.0+cu130 devolvió el
304 en `cudaGetDeviceCount` en **1,15 ms**, antes de acreditar
capacidad o atributos GB10. Cero modelos, tokens, descargas y
reintentos. Sello (evidencia local) ·
Recibo y error íntegro (evidencia local).

Registró siete muestras `OK` en DQ56 y ventanas de 8,11 s
en preflight y 8,12 s en postflight. El proceso terminó con código
1, se retiró su cgroup y se verificó la ausencia de PID CUDA.
La liberación de StageLease tiene recibo durable.
Terminal y postflight (evidencia local).

| Comprobación | Resultado |
|---|---|
| Driver y librerías | La sonda y el Qwen histórico mapearon las mismas rutas `libcuda.so.580.173.02` y `libcudart.so.13`. El intérprete de Qwen y DQ-Pilot coincide. CT2L histórico acreditó CUDA 13.0 y capacidad 12.1 en su venv independiente. |
| Seccomp, permisos y entorno | Se conservaron DQ56, StageLease, lista de nodos y variables de cada perfil. Los arranques históricos mantenían la vista de archivos del host. El proceso de la sonda registró tres filtros seccomp y capacidades vacías. |
| Dispositivos y metadatos | Se conservaron `nvidia0`, `nvidiactl` y `nvidia-uvm`. El host también expone `nvidia-uvm-tools`. Queda pendiente saber si CUDA lo solicita en este caso. Los seis archivos añadidos estaban visibles y eran de solo lectura. |
| Causa | El parche de esos seis archivos no resuelve el 304. El registro del kernel consultado en la ventana del fallo no contiene una denegación asociada. El código 304 indica un fallo de sistema operativo, sin identificar la llamada que lo provocó. |

Se reutilizaron los recibos de importación de los tres workers.
La revisión verifica compatibilidad de las vistas y sus entornos
sellados. La ejecución CUDA bajo montaje sigue sin acreditarse.
Comparación ligada a los recibos históricos (evidencia local) ·
[Referencia NVIDIA al error 304](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__TYPES.html).

### Captura diagnóstica pendiente

La próxima comprobación debe observar las llamadas del driver desde
fuera del worker, sin cambiar sus filtros, con una sola
inicialización y cero modelos. Debe usar una operación nueva, con
un gate que mantenga el PID registrado en espera hasta confirmar el
trazador. Se conservarán la primera llamada relevante que falle,
su `errno` y la liberación. El host tiene `strace` y Yama
`ptrace_scope=1`. Desde una terminal administrativa ya autenticada,
tras cotejar PID, unidad y cgroup del alcance futuro, el comando de
captura es el siguiente. La espera del gate y el adjunto requieren
otro alcance y autorización.

```bash
/usr/bin/timeout --signal=INT 20s /usr/bin/strace -f -qq -ttt \
  -e trace=%file,ioctl,fcntl,mmap,mprotect,socket,setsockopt,connect \
  -o "$atlas_probe_trace" --attach="$atlas_probe_pid"
```

`atlas_probe_pid` procede del recibo de identidad de la nueva
operación. `atlas_probe_trace` es un archivo nuevo en su expediente
privado. El gate debe impedir CUDA si el trazador no se adjunta.

### Atribución del 304 y condiciones de captura

La captura autorizada quedó sin ejecutar. El preflight de DQ56 llama a
`_other_pipeline_absent()`, que enumera contenedores y lee
`/proc/[0-9]*/cmdline`. El muestreo durante el worker también puede leer
el cgroup de PID CUDA ajenos. El conflicto con el alcance se detectó en
el código, antes de invocar esos controles o adquirir StageLease. La
sesión de trabajo tiene UID 1000, capacidades efectivas vacías y Yama
`ptrace_scope=1`. La captura documentada requiere un trazador externo
habilitado y un gate nuevo que acredite su adjunto al PID de la sonda.
[Preflight](../scripts/dq56_host_close.py) ·
Implementación DQ56 sellada (evidencia local).

| Evidencia | Cotejo |
|---|---|
| DQ-Pilot r2 | `r2.trace`, línea 11545, registra `socket(AF_UNIX, SOCK_SEQPACKET\|SOCK_CLOEXEC, 0) = -1 EPERM` tras los `ioctl` de UVM. `control.trace`, líneas 11405–11407, muestra el mismo socket, `bind` abstracto `cuda-uvmfd-*` y `listen` correctos. Los dos registros están en `/tmp/opencode/dq-cuda304-z7b11fff/`. |
| Recuperación histórica | DQ56 permite la forma requerida del socket, `SO_PASSCRED`, `bind` abstracto y `listen`, con namespaces privados y bloqueos de conexión y transferencia. La sonda archivada devolvió `cuInit=0`, una GB10 y `40 + 2 = 42`, con postflight y StageLease liberado. Recibos en `/tmp/opencode/dq-gb10-integrated-6Dc7Go9W/`. |
| Perfiles con CUDA operativo | Se verificaron los hashes de Qwen y DQ-Pilot, que comparten intérprete. Qwen generó en CUDA y DQ-Pilot registró `cuda_ready` y `generation_finished`. CT2L, en su venv independiente, acreditó FP32/TF32, CUDA 13.0 y capacidad 12.1 en el control `EQUIVALENT`. Comparación (evidencia local) · Control CT2L (evidencia local). |
| Cambio de aislamiento | El bootstrap montado reutiliza el aislamiento DQ56 sellado. Añade un namespace de montaje y una raíz privada mediante `pivot_root`. La sonda acreditó tres filtros seccomp, `NoNewPrivs`, capacidades vacías y las rutas de `libcuda.so.580.173.02` y `libcudart.so.13` usadas por Qwen histórico. Los tres nodos permitidos conservaron major/minor y montajes sin `nodev`. `nvidia-uvm-tools` quedó fuera. [Montaje](../scripts/pgx_mount_worker.py) · Recibo anterior (evidencia local). |
| Límite de la atribución | La traza exitosa también abrió `/proc/devices`, `/sys/devices/system/memory/block_size_bytes` y `/usr/share/nvidia/nvidia-application-profiles-580.173.02-rc`, ajenos a la vista sellada. Es evidencia de accesos históricos. Hace falta la llamada del driver actual, su retorno y su correlación con `cudaGetDeviceCount` para distinguir un fallo de ruta, de permisos o de operación NVIDIA. |

Para resolver el montaje de Atlas, se requiere una ventana de exclusión que
cubra los lanzadores históricos y un control de ocupación sin inspección de
PID ajenos. Con esos predicados acreditados por el operador de GB10, la captura
se liga a una operación nueva. Preflight, MemoryGuard, DQ56 y StageLease
supervisan su cgroup. Desde la terminal habilitada se cotejan PID, unidad e
invocación, se confirma el adjunto y se abre el gate una vez. Si el tramo
UVM necesita distinguir creación, bind y escucha, el filtro de captura
debe incluir `bind` y `listen` además de `socket` y `setsockopt`. Cierra
con postflight y recibo de liberación antes de usar el resultado.
Si una operación NVIDIA devuelve `0` a nivel de syscall, puede faltar
el estado del driver devuelto dentro de la estructura del `ioctl`.

La recuperación ordinaria puede reutilizar el lanzador histórico DQ56
si supera el [cotejo de custodia local](#viabilidad-del-lanzador-histórico-dq56-para-dialoguevpr).
El núcleo DQ56 y los contratos y recibos de operación son reutilizables
en Atlas. Su aceptación operativa requiere acreditar la publicación
protegida y la custodia científica desde las unidades instaladas.

## Viabilidad del lanzador histórico DQ56 para DialogueVPR

El lanzador histórico es una base para el sucesor local. Los recibos
acreditan Qwen, CT2L y DQ-Pilot, el aislamiento de red y la liberación
DQ56. Se pueden reutilizar la unidad transitoria, StageLease, MemoryGuard
v4, los watchdogs, el postflight y los contratos de los tres perfiles.
El coordinador ordinario puede operar en custodia local y recibir las
tres respuestas humanas con independencia de la activación de Atlas.
[Perfiles acreditados](#atribución-del-304-y-condiciones-de-captura) ·
[Coordinador local](../backend/atlas_api/dialogue_ordinary.py).

| Garantía | Resultado del cotejo |
|---|---|
| Red y supervisión | El bootstrap histórico usa namespaces privados de usuario, red e IPC, capacidades vacías y los filtros DQ56. El supervisor vincula la retirada a unidad, invocación, PID y cgroup propios. El preflight vivo y el recibo de postflight siguen siendo obligatorios por ranura. |
| Archivos privados | Los seis controles del inventario son legibles para el UID 1000 según `stat` y `os.access`. Incluyen GT, una referencia y una fotografía privadas, y otros controles de custodia. El cotejo usó solo metadatos. `--map-root-user` conserva ese UID frente al host. Landlock histórico aplica `MAKE_SOCK`, que deja las lecturas bajo los permisos del host. |
| Procesos ajenos y exclusividad | El worker histórico conserva el espacio PID del host. Sus filtros bloquean `ptrace` y `process_vm_*`, y el puerto conserva el cotejo de la propia unidad. El preflight y el monitor actuales todavía pueden leer `cmdline` o `cgroup` ajenos. StageLease coordina las operaciones que lo usan y la exclusión debe cubrir también los lanzadores históricos. |
| Exclusión fotográfica | El panel, las 64 vistas y la huella de exclusión siguen vinculados al alcance. DQ-Pilot debe recibir acceso únicamente a los JPEG admitidos de su panel. La selección del panel controla el paquete y la barrera de archivos debe controlar lo que el worker puede abrir. |

Se cotejaron los 195 vínculos de código, el inodo de StageLease y el
recibo de liberación del E0 fallido del predecesor
`4fd6bae770f61e0dc33d5826a46cd7c85464386061cba7bee90e7a01fe3b8d4b`.
El sucesor debe conservar sus 18 operaciones y 11 lanzamientos en 90 min,
Qwen × 4, CT2L × 4, DQ-Pilot × 3, E0–E3, tres respuestas humanas,
DialogueVPR Flexible, Top-50, Top-10, los prompts sellados, la normalización
léxica y el comparador contextual. El puerto actual exige materializador y
adaptadores de montaje. El cambio de transporte requiere nuevos ID de
operación, recibo de custodia y sello. El despacho directo queda inelegible
y la autorización compuesta queda pendiente de un sello ejecutable.

El cambio mínimo a evaluar es una barrera local por operación sobre el
lanzador DQ56. Reutiliza el inventario positivo de entradas del materializador
y conserva la vista de los recursos de sistema que requiere el driver.
Una política adicional de lectura y escritura y un límite de señales de
Landlock son una candidata sin `pivot_root`. Mantendría acceso explícito a
las entradas selladas y al `/proc` propio, y la escritura acotada al control
del worker, su caché y salida. Las pruebas deben acreditar denegación de
lecturas, señales y acceso a descriptores de un proceso fixture propio.
La aceptación requiere además una reserva verificable de GB10 que cubra
los lanzadores sin StageLease y un veto de ocupación sin leer `/proc` ajeno.
El cgroup de la operación permite cotejar su propia ocupación. Si falta
evidencia, el veto detiene el despacho. El cambio de protección requiere
autorización, con pruebas CPU sobre fixtures antes del sellado y permiso
compuesto posterior para E0–E3.
[Inventario de entradas](../scripts/pgx_materialize_operation_mount.py) ·
[Capacidades y límites de Landlock](https://docs.kernel.org/6.17/userspace-api/landlock.html).

### Resultado de custodia y exclusión con fixtures CPU

La barrera adicional se ejecutó en una unidad transitoria de usuario con
el bootstrap histórico sellado, su filtro de red y sus guardas. Se añadió
un namespace PID con `procfs` propio y una lista de permisos Landlock ABI 7.
La raíz del host conservó su estructura y el proceso ejecutó un payload CPU
heredando la política. Se permitió leer entradas y escribir la salida de
la operación. Los seis archivos canario privados devolvieron `EACCES`,
incluidos los accesos por enlace y por `/proc/self/root` comprobados. El
archivo vecino excluido del panel siguió inaccesible tras `exec`. El
proceso canario externo siguió vivo. Su estado y directorio de descriptores
devolvieron `ENOENT`, y señal, `pidfd_open` y prioridad devolvieron `ESRCH`.
Se retiró el cgroup de la prueba. Se usaron exclusivamente archivos y
procesos sintéticos propios para los controles negativos.
[Política local](../src/tfg_phase0/dq56_ordinary_boundary.py) ·
[Comprobación reproducible](../fases/04_integracion_ia/Infraestructura/scripts/check_ordinary_dq56_boundary.py).

La competencia por un StageLease de prueba rechazó otro lanzador cooperante.
Un lanzador canario que omitió el lease pudo continuar. En la configuración
del proyecto `compose.app.yaml`, `compose.cross-text2loc.yaml` y
`compose.mvp.yaml` conceden `gpus: all` fuera de DQ56. La consulta de código
no acreditó la situación en vivo de esas rutas. El veredicto de exclusión
del host quedó `verified=false`. El test ejecutó el bootstrap sellado. Los
umbrales de MemoryGuard, los recibos DQ56 y el StageLease canónico siguen
siendo condiciones pendientes de verificar en el enlace del sucesor.

La vía local más corta requiere una ventana reservada con control verificable
de los arranques directos durante toda la trayectoria. Si el operador de
GB10 dispone de ese control, se puede conservar el transporte histórico y
ligar las identidades de la unidad exterior y el PID 1 de la operación al
gate existente. Los tres puertos comprueban hoy `armed.pid == os.getpid()`
y necesitan ese cotejo para admitir el namespace PID. En un host compartido
sin reserva efectiva, hacer obligatorio el control de acceso al dispositivo
requiere una intervención administrativa separada. El manifiesto ejecutable
queda pendiente de la exclusividad acreditada y del enlace de identidades.
El presupuesto y las entradas de E0–E3 se conservan desde el predecesor.

### Reserva operativa de GB10 para DialogueVPR

En `dataai-pgx` se localizaron `systemd-run`, `flock`, `nvidia-smi` y la
biblioteca NVML. En las rutas locales comprobadas de Slurm, PBS, LSF, Flux
y Kubernetes no apareció un canal de reserva. StageLease usa una raíz
canónica para Qwen, CT2L y DQ-Pilot supervisados. Los tres Compose del
proyecto exponen GPU directa y los nodos NVIDIA tienen modo `0666`. Esta
lectura de configuración identifica rutas que el lease por sí solo no
cubre. El inventario de contenedores de Atlas aporta un veto acotado y su
contrato tampoco reserva la GB10. [StageLease y exclusión](#resultado-de-custodia-y-exclusión-con-fixtures-cpu) ·
[Contrato del inventario de Atlas](../src/tfg_phase0/pgx_container_inventory.py).

La vía operativa es pedir una reserva al responsable de la PGX, siguiendo
el precedente H26. Se proponen dos horas para la inicialización de prueba,
su cierre y hasta 90 minutos de sesión ordinaria con margen. La confirmación
escrita debe indicar inicio, fin y zona horaria, responsable y mecanismo
que controla los arranques directos durante el intervalo. Debe cubrir los
tres Compose, los lanzadores nativos sin StageLease, tareas programadas y
clientes GPU como Ollama. El responsable confirma que la GPU se entrega
desocupada tras el fin normal del trabajo previo y comunica una eventual
revocación. Si solo puede ofrecer una franja informativa, la exclusividad
sigue pendiente. [Precedente H26](VALIDACION_FUNCIONAL_ORDINARIA.md#histórico-de-la-ventana-controlada-h26).

La reserva cubre el intervalo. NVML puede corroborar la ausencia de
contextos de cómputo en el preflight y el postflight sin solicitar identidades, con
`nvmlDeviceGetComputeRunningProcesses_v3`, `infoCount=0` e `infos=NULL`.
Un recuento no nulo o un estado desconocido veta la admisión o impide
acreditar el cierre. El puerto ordinario debe usar el estado de la reserva,
la ocupación agregada y el cgroup propio en lugar de consultar
`docker ps`, `/proc/*/cmdline` o cgroups de otros PID. Se conservan las
muestras de memoria, los vetos de MemoryGuard, StageLease y los recibos
DQ56. [Referencia NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html).

Tras recibir la confirmación, se enlazan la invocación y el PID exterior de
la unidad con el PID interior del worker en el cgroup propio, y se incorpora
la barrera CPU ya acreditada. La comprobación de compatibilidad usa una
inicialización CUDA sin pesos ni tokens en un alcance independiente y
autorizado, con cero reintentos y liberación verificada. Solo tras ese
resultado se emite el SHA-256 ejecutable de E0–E3 para autorización compuesta.
El presupuesto ordinario conserva 18 operaciones, 11 lanzamientos y tres
respuestas humanas. El CUDA 304 del montaje sigue en la línea de Atlas.

### Preparación durante la reserva GB10

El gate se comprobó en una unidad CPU transitoria propia con DQ56
histórico. Vincula la invocación y el PID exterior de systemd al hijo
único de su cgroup, identificado por `NSpid` como PID 1. El `pidfd` y el
descriptor de procfs se fijan antes de leer el estado del hijo. DQ56
conserva su identidad exterior para cancelar y cerrar. La fixture aceptó
el gate propio, rechazó una invocación y una operación divergentes y dejó
el cgroup retirado. [Código del gate](../src/tfg_phase0/dq56_ordinary_gate.py).

| Candidato | Huella y alcance |
|---|---|
| Sonda ordinaria | `5b775a2dd248ae8554df75cf90e67d40211c8e9fbb673d916771e17cd279c6bd`. Un `torch.cuda.init()` en el entorno sellado de Qwen y DQ-Pilot, con Landlock, PID privado, StageLease, 60 s de watchdog, 32 GiB de cgroup y cero pesos, tokens, descargas y reintentos. Manifiesto (evidencia local) · [Worker](../scripts/dq56_ordinary_driver_probe.py). |
| Trayectoria ordinaria | `9c7847101280dbc022070d1c9af3dea7a44a45dcc7073dd12fb8452222af7aa6`. E0 con identidad nueva, 18 operaciones y 11 lanzamientos en 90 min, tres respuestas humanas, Top-50/Top-10 y la configuración textual vigente. Conserva el orden E0–E3 y la exclusión fotográfica. Manifiesto (evidencia local). |

Ambas huellas corresponden a candidatos sin autoridad de despacho. Los
puntos de entrada los rechazaron antes de importar PyTorch. Tras acreditar
la reserva, queda conectar el gate, la ocupación agregada al puerto DQ56
y la custodia efectiva por perfil. La sonda comprueba el arranque en el
runtime Qwen/DQ-Pilot. CT2L conserva su entorno independiente y su preflight
por operación. El SHA ejecutable de DialogueVPR se emite tras una sonda
autorizada con postflight conforme. [Preparador](../scripts/prepare_ordinary_dq56_candidates.py).

### E0 en GB10 con el montaje corregido

El montaje sucesor incorpora una vista PID privada, escritura en el
subárbol de hilos propios y metadatos de NVIDIA y CPU de solo lectura.
Las tres sondas CPU superaron las importaciones. El alcance
`56de64f929c709b3ade2e0cf64442ea0f44cacd87886d4e558dd1c772eeda793`
consumió una operación de 18 y un lanzamiento GB10 de 11. El worker
Qwen verificó los pesos, acreditó la GB10 y completó E0 con 458 tokens
de entrada, 34 de salida y EOS. Alcance (evidencia local).

MemoryGuard DQ56 v4 registró un aviso por 823 μs de PSI global `some`
y un segundo pulso de 56 μs. Detuvo la publicación con
`host_psi_stall_repeated`. Los contadores de swap, recuperación directa,
OOM y presión del cgroup se mantuvieron estables en ambas muestras.
El proceso terminó con código 0, el postflight registró cinco recuentos
NVML a cero, se retiró el cgroup y StageLease se liberó. La salida
permanece en el expediente del worker. La admisión, CT2L, Q1 y E1–E3
quedaron pendientes. Decisión (evidencia local) ·
Telemetría (evidencia local).

### Correlación de los pulsos de MemoryGuard con las fases de E0

Los intervalos se expresan desde `checkpoint_verify_start` en un mismo
reloj monotónico. La comprobación de pesos terminó a 9,044 s, el mapeo
ATS a 10,063 s, el prefill empezó a 11,978 s, el primer token se registró
a 16,326 s, la generación con EOS terminó a 21,080 s y el worker liberó
sus referencias a 21,674 s.

| Observación | Intervalo acotado y fase | PSI global some/full | Memoria disponible | Evidencia local |
|---|---|---:|---:|---|
| Primer pulso | 11,979–12,774 s, durante el prefill | +823/+807 μs | 87,95 GiB | PSI, reclaim directo y eventos del cgroup a cero |
| Segundo pulso | 15,796–16,326 s, antes de la observación del primer token | +56/+55 μs | 87,79 GiB | PSI, reclaim directo y eventos del cgroup a cero |

Las muestras de fase estrechan los intervalos del monitor. La última
muestra de prefill previo conservaba los totales iniciales y la muestra
del primer token ya registraba los dos incrementos. Las dos ventanas
mantuvieron estables `pswpin`, `pswpout`, `pgscan_direct`,
`pgsteal_direct` y `oom_kill`. La swap ocupada se mantuvo en 15,989 GiB.
Entre la verificación y el primer token los contadores globales de
`kswapd` registraron 149.961 páginas escaneadas y 149.958 recuperadas.
Son contadores del host y no identifican un proceso. La relación temporal
con el prefill y el aumento de RSS no atribuye la presión al modelo.
La descarga ocurrió después de los dos pulsos.

La ejecución GB10 anterior que terminó `SUCCEEDED` tuvo 22 muestras
`OK`, un mínimo de 87,64 GiB disponibles y un máximo muestreado de
1.455 MiB de cgroup. Su ventana previa de 60 s registró contadores
estables, aun con 15,99 GiB de swap ocupada. Los textos y las ventanas
son distintos. El caso fallido alcanzó 1.687 MiB de cgroup y conservó
el mismo patrón de swap ocupada. [Control histórico](#resultado-del-lanzamiento-autorizado).

El replay del resultado bajo custodia verificó gramática y EOS. La
revisión por proposiciones conserva el espacio pavimentado, el punto
de vista, la cruz de piedra y el soporte sobre un pedestal. El comparador
vigente devolvió `UNVERIFIED` porque no reconocía las dos construcciones
inglesas. Se comprobó una extensión acotada para `on a paved surface`
y `Ahead,` que reusa las proposiciones existentes. Ocho controles
comprobaron equivalencia, negación, inversión de dirección, cambio de
referente y pérdida de soporte. El terminal original sigue
`STOPPED_MEMORY` y el replay tiene valor diagnóstico. [Analizador](../src/tfg_phase0/dialogue_observer_surface_aliases.py).

## Histórico de la ventana controlada H26

Esta sección conserva las restricciones, fallos y criterios del ensayo de noviembre. La ventana ha terminado. No reutilizar sus permisos.


### Estado operativo

La comprobación read-only del 9 de noviembre de 2026 a las 09:32:36Z observó:

- cero procesos GPU compute;
- `ollama ps` sin modelos residentes;
- 108.497.776.640 B de RAM disponible;
- PSI de memoria `some/full avg10 = 0,00`;
- 17.179.680.768/17.179.865.088 B de swap usados.

Este estado instantáneo no acredita una ventana estable. El contenedor `ollama`
permanece activo, con reinicio `unless-stopped` y el puerto 11434 publicado. Un
cliente externo puede volver a cargar un modelo durante la auditoría, como ocurrió
en la ventana extendida anterior. El proyecto no debe detener el contenedor ni
modificar el host.

### Recursos de H26

El `start` usa procesos secuenciales, nunca modelos simultáneos:

1. Qwen3-8B BF16: una carga y una generación `en_cartographic`. Las campañas
   históricas observaron 82–89 s de carga y aproximadamente 16,4–16,5 GB de pico
   CUDA asignado.
2. CrossText2Loc: una carga, una recuperación exhaustiva sobre 253 candidatos y
   descarga. El runtime histórico observó aproximadamente 1,7 GB CUDA después de
   carga y consultas de menos de 0,2 s, sin que esas cifras constituyan un SLA.

Ambos workers usan la imagen inmutable `crosstext2loc-gb10:f511`, red desactivada,
montajes read-only y un directorio de salida dedicado. El flujo se detiene al
producir la pregunta 1.

### Reserva propuesta

Solicitar al responsable de PGX una ventana exclusiva de **20 minutos**. Esta
reserva cubre auditoría de 60 s, preparación administrativa, gate inmediato,
carga Qwen, generación, liberación, carga CT2L, retrieval, selección de pregunta
y margen operativo.

Durante toda la reserva, desde antes de la auditoría hasta comprobar la terminación
del worker CT2L:

- ninguna persona o servicio debe solicitar modelos a Ollama;
- no debe iniciarse ninguna carga CUDA ajena;
- no deben lanzarse builds, inferencias o procesos intensivos de memoria;
- el responsable debe avisar de cualquier trabajo programado o cliente remoto;
- el proyecto no detiene procesos, vacía swap ni cambia configuración.

No es necesario detener el contenedor Ollama si permanece vacío y se garantiza que
ningún cliente lo invocará. Si el responsable considera necesaria una exclusión
más fuerte, cualquier acción sobre servicios corresponde al responsable y queda
fuera de este procedimiento.

### Procedimiento mínimo

1. El responsable confirma por escrito el inicio de una reserva exclusiva de 20
   minutos y que no habrá peticiones Ollama ni trabajos GPU ajenos.
2. Se comprueba en solo lectura `nvidia-smi`, `ollama ps`, RAM, swap y PSI. Si hay
   un modelo residente o proceso compute, se cancela la ventana sin intervenir.
3. Se ejecuta una única auditoría extendida de 31 muestras/60 s. Debe cumplir
   simultáneamente:
   - deltas cero en `pswpin`, `pswpout`, `pgmajfault`, `pgscan_direct`,
     `pgsteal_direct` y `oom_kill`;
   - deltas cero en `pgscan_kswapd` y `pgsteal_kswapd`;
   - PSI some/full avg10 siempre inferior a 0,10;
   - RAM disponible mínima de 40 GiB y oscilación máxima de 1 GiB;
   - cero procesos GPU compute en todas las muestras;
   - Ollama sin modelo residente en todas las muestras.
4. Si falla una condición, se registra `MEMORY_WINDOW_UNSTABLE`, no se prepara
   attempt-002 y termina la actuación.
5. Si pasa, se registra `MEMORY_WINDOW_STABLE`. Esto habilita únicamente preparar
   attempt-002; no autoriza inferencia.
6. Se regeneran runner/plan/hashes y dos solicitudes nuevas, porque las
   autorizaciones attempt-001 están consumidas y los hashes cambiaron al mejorar
   la trazabilidad.
7. El operador revisa y aprueba explícitamente Qwen y CT2L por separado.
8. Inmediatamente antes de inferencia se repite `stable-swap-v1`. Cualquier fallo
   cancela el intento sin retry.
9. Si pasa, se ejecuta exclusivamente `H26 --mode start`: Qwen → EN0 → cierre de
   Qwen → CT2L → E0 → pregunta 1 → cierre de CT2L.
10. Se valida la sesión `awaiting_answer`, se genera la interfaz cegada y se
    detiene la ejecución. No se inicia H27 ni otra ronda.

### Observación adicional antes de Qwen E0 en 18088

El 27 de noviembre de 2026, 31 muestras en 60 s registraron RAM disponible
de 95.544.229.888 a 95.695.302.656 B, PSI some/full avg10 de 0,00 % y
deltas cero de swap, reclaim directo y kswapd, y OOM. StageLease estaba
libre y los cgroups de inferencia observados estaban vacíos. El único
criterio de recursos incumplido fue `pgmajfault` de 2.578.738 a 2.578.931
(+193), vetado por la regla histórica de delta cero de la observación.

La observación adicional de 60 s ahora conserva el contador `pgmajfault`
por muestra y su delta como diagnóstico, según el precedente de
[`stable-swap-v2`](DECISIONS.md#d097--stable-swap-v2-para-h26), disponible
en el precursor Qwen3-VL-8B. Un fallo mayor puede requerir volver a leer
una página de un archivo. Los contadores `pswpin` y `pswpout` miden
las páginas leídas y escritas en swap. Un incremento aislado de
`pgmajfault` no acredita actividad de swap ni presión de memoria. La
observación adicional mantiene los vetos de RAM, PSI, swap, reclaim
directo y kswapd, OOM, cargas GPU/Ollama, StageLease y workers residuales.

La corrección se limita al muestreador adicional para la sesión H26 de
18088. Los gates obligatorios de preparación y ejecución de Qwen,
MemoryGuard, StageLease, los cgroups, el preflight vivo y el postflight
conservan su implementación y sus límites. La autorización específica
sigue siendo necesaria después de un preflight conforme.

La única repetición autorizada (18:46:51–18:47:51 CET) fue
`MEMORY_WINDOW_STABLE`: 31 muestras, `pgmajfault +1` diagnóstico,
PSI some/full avg10 de 0,00 %, RAM disponible entre 95.554.879.488 y
95.672.520.704 B, y deltas cero de swap, reclaim y OOM. Se verificaron
StageLease libre y ausencia de workers de inferencia, procesos de
cómputo GPU y modelos Ollama residentes. El servicio activo conserva H26
en `STOPPED_MEMORY` y carece de una ruta de reanudación para este estado.
No se emitió un nuevo recibo de Qwen E0 y hubo cero inferencias.

### Alternativa conceptual

Si PGX no puede ofrecer una reserva estable, puede evaluarse otra PGX/DGX ARM64
con GPU y memoria suficientes, Docker/NVIDIA Container Toolkit compatible y
capacidad para ejecutar por digest la imagen F5.11. Habría que disponer allí,
mediante el procedimiento autorizado, del snapshot Qwen, checkpoint, CLIP,
CVG-Text fijado, F3, galería y embeddings, verificando todos los hashes.

Esta alternativa implica una campaña de portabilidad y reproducción; no debe
improvisarse copiando pesos ni cambiando CUDA, imagen o dependencias. No se ha
migrado ni ejecutado nada en otra máquina.

## Preparación de las calificaciones reales pendientes

El titular acepta la consolidación individual dentro de los alcances ya
evaluados. La preparación del 1 de diciembre de 2026 preserva E3, los cuatro
rankings con 1.671 puntuaciones por etapa, la reserva Top-50, los nueve JPEG,
las preguntas y respuestas, la calificación CT2L, los recibos de Qwen y DQ56,
los 16 veredictos de H33, F5.3 condicionado v2, la admisión por proposiciones,
el pliego anterior, las autorizaciones consumidas y los terminales fallidos.
Las etapas reales siguen pendientes de datos y de nuevas autorizaciones
singulares. [Cierre E3](../fases/05_experimentos/Extractor_Evidencias/README.md#docs-f53_e3_operational_closure) ·
[Consolidación](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-comparador-de-historial-y-preparación-de-calificaciones).

### Sellos de preparación

| Alcance | Estado y requisito para emitir el SHA-256 ejecutable | SHA-256 de preparación |
|---|---|---|
| Selector F5.3 | Puerto preparado y comprobado offline. Falta un testimonio autorizado con decisión semántica material y referencia independiente. | `a2f0c23f3c8890602221612a1c36807187651db156b8951de27cdd3326dd1627` |
| VLM postdiálogo | Puerto conjunto y gate contrastados en los dos montajes. Falta un handoff postdiálogo elegible y una selección de fotos autorizada. | `aa0f9b6452a0af9413902fbdb86dc5f00ecff2bec581b7df5bf0430caf5e4e83` |
| Admisión Qwen y DialogueVPR | Protocolo ciego y puntuación posterior preparados. Faltan diálogos inéditos autorizados y referencias en custodia. | `9f1eac7af1baa0b7df6276d6357eb39b4598df9669c556f9fa9e7a96088a446a` |

Los tres sellos identifican preparación offline con `execution_ready=false`.
Cada alcance ejecutable tendrá sus propias entradas, huella y autorización.
Comprobación SHA-256 (evidencia local) ·
F5.3 (evidencia local) ·
VLM (evidencia local) ·
Prueba ciega (evidencia local).

### Selector F5.3 en GB10

El reconocedor v2 compila el menú a partir de los tramos literales del
testimonio. La selección exige cobertura de las cláusulas materiales,
referentes y opciones que produzcan extracciones distintas. La referencia
independiente identifica qué opción respalda cada cita y explica por qué las
demás lecturas pierden apoyo. Una relación, una negación o una incertidumbre
sin resolver conserva el veto global y cero decisiones OSM. Las cláusulas
resueltas por el código pasan por la ruta determinista. Los casos con
obligaciones sin alternativas quedan bloqueados antes de planificar Qwen.

Se comprobaron los handoffs de desarrollo localizados, incluidos H26,
H33 y los dos cierres postdiálogo documentados. E3 ampliado es determinista.
Los demás testimonios inspeccionados carecen de menú positivo completo o
mantienen obligaciones sin resolver. El testigo archivado «Hay un jardín y un
parque. Estoy allí.» admite competidores indistinguibles y sirve para abstención.
El control sintético nuevo comprueba la ejecución del contrato con ambas
negaciones, la incertidumbre, las citas y la correferencia. La selección manual
de un ID en ese control acredita el validador común y el veto, con
`qualification_input=false` en su recibo. Auditoría del selector (evidencia local) ·
[Controles históricos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-auditoría-de-los-doce-bloqueos-y-el-rechazo-común).

La comprobación offline usó el tokenizer original, LMFE 0.11.3 y el
intérprete independiente con CUDA oculta. La entrada de control ocupó
217 tokens. La elección y la abstención ocuparon 9 tokens incluida EOS.
El máximo de 25 dejó 242 posiciones KV estáticas, dentro de las 2.139
admitidas. Se comprobaron la máscara causal de prefill, la posición y
máscara de continuación, EOS prematuro, claves ajenas, omisiones, valores
fuera de catálogo y claves duplicadas. El puerto verifica identidad del
checkpoint, orígenes instalados, SHA-256 y una única generación en
`gb10_ats_static`, BF16 y SDPA, con 480 s, cgroup de 32 GiB,
StageLease, MemoryGuard, vigilancia DQ56 y liberación al cierre.
El ensayo de guardas rechazó autorización incorrecta, CUDA ajena y
cgroup retenido con fixtures o recibos archivados. El preflight vivo y el
postflight efectivo pertenecen al lanzamiento futuro.
Prueba de tokenizer y KV (evidencia local) ·
[Puerto supervisado](../scripts/qualify_f53_selector_supervised.py).

#### Preparar el alcance ejecutable F5.3

1. Recibir un testimonio literal de desarrollo o calibración con permiso
   documentado y comprobar su procedencia fuera de los conjuntos reservados.
2. Congelar el testimonio y la anotación independiente. El archivo del
   caso contiene `case_id`, `partition`, `description`, `questions`,
   `answers` y `provenance`. La revisión apunta a ese SHA-256.
3. Ejecutar `prepare` del puerto con `--case`, `--consent` y
   `--reference` desde el intérprete local de la API con CUDA oculta,
   `HF_HUB_OFFLINE=1` y `TRANSFORMERS_OFFLINE=1`. El permiso fija
   `case_sha256`, `allowed_for_selector_qualification` y
   `authorization_reference`. La revisión fija `case_sha256`,
   `independent`, `reviewer_reference`, `rationale` y `choices`.
   El puerto vuelve a validar el caso y genera `scope.json` en un
   directorio privado nuevo. El plan de worker solo lleva testimonio,
   menú y parámetros, con la huella de referencia fuera de la entrada.
4. Revisar el SHA-256 ejecutable y solicitar el permiso del titular para
   un lanzamiento supervisado. La autorización se consume de forma
   exclusiva. El cierre registra veto, fallo o terminal de generación
   con postflight y StageLease. Una reconciliación recupera el estado
   desde los recibos del intento.
5. Contrastar el terminal, el resultado de referencia, todas las cláusulas
   y la validación común después del cierre. Una discrepancia o
   abstención conserva su recibo y deja pendiente la calificación.

### Qwen3-VL-8B después de DialogueVPR

Se cotejaron los **167 activos por montaje** tras normalizar las rutas
privadas. Los planes históricos mantienen el checkpoint original, el
intérprete independiente candidato, cuatro vistas y el gate conservador.
H33 aporta 16 veredictos históricos obtenidos con DialogueVPR desactivado.
El E3 ampliado conserva Top-50 y cero claims, con
`no_admitted_visual_claim` y cero inferencias de VLM. El cierre histórico
de 253 candidatos del 26 de noviembre conserva tres turnos y Top-50.
La aplicación de la política visual vigente también obtiene cero claims.
El cierre anterior con reserva Top-20 documenta otro alcance. Los
handoffs E0 inspeccionados carecen de diálogo.
Comparación de planes y handoffs (evidencia local) ·
[Cierre del 26 de noviembre](../fases/04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr-cierre-funcional-e0e3-del-26-de-noviembre-de-2026) ·
[Cierre histórico Top-20](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e3-functional-closure).

En la primera trayectoria elegible se conserva la descripción inicial,
las preguntas y respuestas, la descripción acumulada y el ranking
exhaustivo CT2L. Antes de ejecutar VLM se inmovilizan los 50 candidatos y
su orden, el resultado OSM o la base con OSM desactivado, las geometrías,
las citas de claims admisibles, el filtro de duplicidades, las fotos
Mapillary locales con procedencia, cobertura, autorización y SHA-256,
y el paquete por vista. Se verifica la correspondencia ordinario/factorial
con el mismo materializador. El gate conserva presupuesto de hasta cuatro
vistas y cuatro claims, reserva N=50, K_output=10, β=0,1, λ=0, Min-Max
sobre Top-50, neutralidad sin foto y fallback exacto. Los cambios de
cobertura se registran por candidato.
[Política visual](../fases/04_integracion_ia/Refinamiento/VLM/README.md#04-integracion-ia-phase_vlm_visual_reranking_plan) ·
[Materializador conjunto](../backend/atlas_api/dialogue_refinement_native.py#L552).

El scope sucesor fija Python independiente, plataforma GB10, BF16,
SDPA, worker `gb10_ats_joint`, watchdog 480 s, DQ56, StageLease,
MemoryGuard, preflight y postflight. La autorización se solicita
sobre su huella exacta para un lanzamiento. Los veredictos admitidos,
la fusión conservadora, el Top-10 publicado y la liberación acreditan
la etapa. Un gate sin vista admitida o el fallback neutral preservan
el resultado OSM del caso. Cualquier adquisición futura requiere
permiso separado y queda fuera de esta preparación.

### Validación ciega y mínimo conjunto de operaciones

El candidato de Qwen textual conserva las 12/17/22/25 proposiciones de
E0–E3 como evidencia de desarrollo. Se congela `dialogue-proposition-history-v2`
antes de recibir el conjunto de evaluación. Un custodio asigna ID opaco,
verifica el permiso y excluye E0–E3, casos usados en el diseño, H38–H61 y
las 50 descripciones definitivas. Conserva etiquetas semánticas,
proposiciones, unidades retiradas y causa prevista en un archivo aparte.
El estado y la propuesta efectiva por ronda entran en la misma función
`assess` para el montaje ordinario y el factorial. El comando `decide`
recibe exclusivamente los dos estados y propuestas por caso y fija el
recibo de cada decisión. Después `score` coteja el recibo con la referencia.
Los controles incluyen parafraseo, omisión, contradicción, corrección,
referentes, cantidad, negación, incertidumbre y hechos previos. Se
registran falsas admisiones, falsos bloqueos, discrepancias entre
montajes, proposiciones y retiradas incorrectas y cambios de historial.
[Comparador](../src/tfg_phase0/dialogue_proposition_history.py) ·
[Operador ciego](../scripts/check_blind_dialogue_admission.py).

Se propone iniciar con dos escenas y respuestas distintas de desarrollo.
La primera trayectoria que cierre con una afirmación visual elegible
y fotos autorizadas permite reutilizar su handoff para VLM, después de
sellarlo. Si aparece una decisión material de F5.3, el mismo testimonio
puede servir para preparar su alcance textual con referencia independiente.
Un caso que cierre por la ruta determinista acredita admisión, OSM y
publicación para ese testimonio. La segunda escena aporta variación real
para Qwen y DQ-Pilot, con su candidato Q1 v2, Q2 v4, Q3 v5, paneles
Mapillary e historial compacto. DQ-Pilot genera todas las preguntas.
La revisión de primera respuesta y de cobertura mide novedad, respaldo en
panel, redundancia, fidelidad literal y el motivo de parada por turno.

Cada turno que avance produce un checkpoint admitido, aprovechable
para acreditar CT2L independiente, el orden del Top-50, el Top-10 y la
liberación antes de la etapa siguiente. Los cinco modelos conservan
GB10 secuencial bajo StageLease. F5.3 determinista, la geometría OSM y
el agrupamiento conservan CPU. Se reutilizan checkpoints equivalentes
cuando coinciden las entradas, política y huellas. Los alcances y
terminales de Qwen, CT2L, DQ-Pilot, F5.3 y VLM conservan sus identidades.
El número de operaciones depende de las rondas justificadas y de la
admisibilidad real de cada opción. El arranque de esta propuesta
requiere escenas y respuestas autorizadas. El registro local conserva
cero expedientes admitidos de calibración y cero de las siete referencias
históricas evaluadas para el montaje ampliado.
[Recepción de calibración](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#recepción-de-evidencias-y-estado-de-calibración-tras-la-consulta-cuda).

### Inventario de latencias

| Componente | Evidencia medida admitida y alcance |
|---|---|
| Qwen textual | E0–E3 de desarrollo en GPU. La pared API fue 55,097 / 51,453 / 48,947 / 39,969 s. El inventario liga carga y generación por etapa a los recibos. |
| CrossText2Loc | Cotejo FP32 con permiso TF32 de cuBLAS y puntuaciones exactas. Codificación CUDA 283,444 ms, carga 2,370 s, preflight 8,111 s, postflight 8,109 s y 28,072 s entre sus primeras y últimas muestras. Persistencia 12,835 ms y publicación atómica 0,045 ms. Son intervalos parciales e inclusivos. |
| DQ-Pilot | Q1 v2, Q2 v4 y Q3 v5 en GB10. Generación 52,317 / 13,516 / 16,407 s. Pared API 94,025 / 52,151 / 55,543 s. |
| F5.3 determinista | E3 admitido, reconocimiento y admisión común alrededor de 9,83 ms, sin generación. La ventana supervisada, publicación y cotejo final de servicios sumaron 24,643 s de pared. |
| F5.3 híbrido | Pendiente medir el selector con una operación admitida y su carga, generación, supervisión y pared. |
| OSM | H33 tiene 6,137 s de geometría activa. E3 es un control neutro. |
| VLM | H33 histórico en una ventana sin diálogo, 100,500 s de worker conjunto y 115,783 s de etapa. Pendiente el tiempo del puerto independiente con handoff postdiálogo. |
| Respuestas del observador | 3,60 s por respuesta es una referencia provisional. Registrar espera, trabajo y resultado contra cuota con escenas nuevas. |
| Reutilización factorial | Registrar por etapa huella, elegibilidad, hit, coste de publicación y pared evitada. Las proyecciones actuales son escenarios. |

La vista de buffer CT2L reprodujo el SHA-256 de la matriz existente
de 1.671 × 768 FP32 y evita materializar una copia de **5.133.312 bytes**.
La operación necesaria siguiente puede medir ambos métodos sobre la
misma matriz, comprobar la igualdad de huellas y registrar fase y
pared. La medición se añade sin una codificación adicional.
La configuración conserva búsqueda exhaustiva, embeddings existentes,
checkpoint original y CPU en reserva. Una eventual distribución
mixta exige equivalencia, estabilidad y ahorro acumulado comprobado,
con las guardas vigentes.

Se conservan **64,29 h sin reutilización** y **24,90 h con reutilización
ideal**. La actualización de las ocho variantes y las 400 filas exige
muestras representativas de las dos rutas F5.3, VLM elegible, respuestas
y reutilización efectiva. El inventario incorpora solo tiempos
funcionales admitidos y escenarios identificados.
Inventario sellado (evidencia local) ·
Estudio del buffer (evidencia local).

### Verificación y custodia

Se verificó la huella de los paquetes nuevos, los checksums del expediente
de consolidación, la comprobación por 167 activos visuales en cada montaje,
la capacidad KV en CPU y el veto ante falta de autorización. Pasaron 93
regresiones localizadas y el control sintético de evaluación ciega en dos
fases. La preparación registró cero cargas de modelo, inferencias y
descargas. El alcance del trabajo es local y no requiere ninguna acción
sobre el servicio de 8080, los modelos, la campaña o la memoria.
