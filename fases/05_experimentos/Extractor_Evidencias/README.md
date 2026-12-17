# Experimentos del Extractor de evidencias OSM–VLM

## 1. Objetivo

Comprobar que cada evidencia enviada a OSM o VLM procede de una afirmación del observador y conserva su significado.

## 2. Funcionalidad

Separar la extracción de una cláusula de la decisión sobre si puede contrastarse por geometría, fotografía o ninguna de las dos vías.

## 3. Modelo, versión y procedencia

Las series I01–I20 y los traspasos de H26–H37 se interpretan con sus anotaciones y revisiones. El perfil operativo se mantiene en el [extractor](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md).

## 4. Características técnicas

Para cada cláusula se conserva el tramo de origen, el referente, la polaridad y la condición de aplicabilidad. La validación del JSON es solo el primer control.

## 5. Arquitectura

La vía determinista resuelve patrones cubiertos. El selector condicionado actúa sobre el menú de alternativas. La validación locativa comprueba el respaldo textual de la elección.

## 6. Fundamentos

La mención de una farmacia no establece una relación espacial. Una propiedad del pavimento puede apoyar una comprobación visual sin identificar una geometría.

## 7. Algoritmos y fórmulas

Medir cobertura como casos resueltos entre casos previstos. Registrar aparte salidas sintácticamente inválidas, errores de atribución, abstenciones y respuestas sin soporte.

## 8. Implementación del TFG

<a id="04-integracion-ia-f53_e3_refinement_closure"></a>

<a id="04-integracion-ia-f53_e3_refinement_closure-cierre-funcional-de-f53-y-refinamiento-sobre-e3"></a>

### Cierre funcional de F5.3 y refinamiento sobre E3

<a id="04-integracion-ia-f53_e3_refinement_closure-cobertura-de-relatos-compuestos-del-7-de-diciembre-de-2026"></a>

#### Cobertura de relatos compuestos del 7 de diciembre de 2026

La extracción determinista reconoce descripciones visuales completas
de pavimento, anchura, arquitectura y materiales como cláusulas sin
puntuación cartográfica. Conserva su cita en el recibo de cobertura.
Los enunciados de falta de confirmación, incluidos «No puedo
confirmarlo» y «No puedo precisar el tipo de balcón», se conservan
como incertidumbre literal.

| Relectura de desarrollo | Cláusulas abiertas anteriores | Resultado | Salida de OSM |
|---|---:|---|---|
| H33 E1 | 2 | Una cláusula resuelta y dos visuales | Reserva exacta |
| H29 E1 | 2 | Una cláusula visual, una presencia y una incertidumbre | Reserva exacta |
| H36 E2 | 4 | Tres cláusulas visuales y una incertidumbre | Reserva exacta |

El control compuesto recuperó una relación de contención explícita
con dos descripciones visuales independientes. Aplicado a una reserva
real produjo dos ajustes de 0,1. Una disyunción de referentes y una
incertidumbre sin referente conservaron los 50 candidatos y sus
posiciones. Se mantiene la exigencia de cobertura completa para
puntuar. La admisión de cláusulas visuales conserva la incertidumbre
sobre relaciones cuyo alcance siga abierto. Los dos controles
anteriores de selección y abstención siguen siendo la evidencia
disponible del selector GB10. Cotejo y latencias (evidencia local).

Una segunda entrada de control reunió dos contenciones explícitas
de plaza y parque y una afirmación visual del reloj. Las dos
contenciones llegaron a OSM. La afirmación visual conservó el
tramo literal para VLM. Las contribuciones se normalizaron sobre
la reserva real y dieron dos ajustes de 0,05, con nueve cambios
de posición y los mismos diez candidatos visibles.
Control de dos contenciones (evidencia local).

Un diálogo con varias extracciones materiales para la misma cláusula
requiere una decisión del selector. El adaptador ordinario devuelve
`F53_SELECTION_UNVERIFIED` hasta que se conecte el perfil sellado
del menú. El siguiente cotejo protege la huella del prompt, el esquema de
opciones y el límite de salida del menú concreto. El validador común
vuelve a comprobar cobertura y literal antes de entregar afirmaciones
a OSM. La validación instalada debe acreditar ese intercambio y un
fallback de abstención con orden exacto.
[Contrato del selector](../../../scripts/prepare_f53_selector_qualification.py) ·
[Admisión del diálogo](../../../backend/atlas_api/dialogue_refinement_conditioned.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-cierre-operativo-del-1-de-diciembre-de-2026"></a>

#### Cierre operativo del 1 de diciembre de 2026

F5.3 condicionado v2 admitió E3 en CPU y la continuación privada
terminó con refinamiento neutro válido. Los 50 candidatos conservaron
su orden, el Top-10 quedó publicado y se acreditó la liberación.
[Recorrido completo y recibos del cierre](#docs-f53_e3_operational_closure).

<a id="04-integracion-ia-f53_e3_refinement_closure-intentos-archivados-anteriores-al-cierre-operativo"></a>

#### Intentos archivados anteriores al cierre operativo

El único lanzamiento autorizado con filas autocontenidas terminó en
`stopped/F53_EXPANSION_FAILED` con detalle
`conflicting_entity_anchor`. La extracción cita la negación del cruce
y conserva la duda sobre los árboles. Asigna los tipos iglesia y puente
al mismo tramo de la negación. E3 conserva su checkpoint CT2L y su
reserva histórica. [Resultado y revisión arquitectónica](#04-integracion-ia-f53_e3_refinement_closure-resultado-en-gb10-con-filas-autocontenidas).

La operación autorizada con el contrato v4 terminó el worker CPU con
423 tokens, EOS, salida 0 y postflight conforme. La admisión rechazó la
extracción y la sesión terminó en `INVALID_F53_EVIDENCE`. El checkpoint
CrossText2Loc E3 sigue visible. Véase el [resultado de la operación v4](#04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-operación-v4).

La sesión `ID_LOCAL` completó las tres
rondas de DialogueVPR y conserva E0–E3. API, SSE y Chromium verificaron
el Top-10 CT2L de E3, el orden exacto de la lista y las diez celdas
MapLibre. La continuación CPU del plan autorizado llegó a EOS con
404 tokens. La guarda detuvo la operación por pérdida de la lectura
de RSS al cierre. El parser offline aceptó el esquema y el validador
de evidencias rechazó una cita literal. El estado operativo es
`stopped/STOPPED_MEMORY` y la sesión publica el checkpoint CT2L E3.
Recibo final (evidencia local) ·
Chromium sobre E3 (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-catálogo-aceptado"></a>

##### Catálogo aceptado

| Región | Celdas completas de 50 m | Celdas de 25 m | Superficie efectiva |
|---|---:|---:|---:|
| Centro | 1.120 | 0 | 2,8000 km² |
| Retiro | 551 | 0 | 1,3775 km² |
| Total | 1.671 | 0 | 4,1775 km² |

El área efectiva suma celdas completas de 2.500 m². Los perímetros
geográficos delimitan áreas aproximadas, con bordes y exclusiones.
La auditoría contabilizó cero geometrías inválidas y cero IDs
duplicados. Se conservan el `source.osm` piloto y los dos regionales,
sus índices geométricos, la unión lógica Centro–Retiro y el vínculo
entre candidato, geometría, raster 512 × 512 y vector existente.
CLIP conserva la entrada 336 × 336. Las 1.115 celdas históricas de
25 m permanecen fuera del perfil ampliado.
Auditoría (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-trayectoria-conservada"></a>

#### Trayectoria conservada

Se partió de la descripción literal E0 sobre un espacio peatonal
amplio con ladrillo, balcones, soportales, pavimento de piedra y
accesos estrechos. E1 añadió un edificio ornamentado. E2 añadió
accesos irregulares y cubiertos en parte por arcos. E3 incorporó
la poca vegetación y la falta de confirmación de árboles o de su tipo.
Las cuatro consultas inglesas se guardaron completas con 1.671
puntuaciones cada una y su Top-50.
Snapshot del recorrido (evidencia local).

| Ronda | Pregunta literal | Respuesta literal |
|---|---|---|
| Q1 | ¿Qué tipo de edificio destaca por su diseño o material en esta zona? | Destaca un edificio de fachada rojiza con elementos decorativos de piedra clara alrededor de las ventanas y los balcones. Su diseño es más ornamentado que el de los edificios contiguos. |
| Q2 | ¿Cómo describirías la intersección de las calles en esta zona? | Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones. No forman un cruce convencional de cuatro calles, sino que sus accesos están distribuidos de manera irregular entre los edificios. Algunos accesos están cubiertos por arcos. |
| Q3 | ¿Qué tipo de árboles se pueden ver en la zona peatonal? | Veo muy poca vegetación. No puedo confirmar si hay árboles ni decir de qué tipo son. |

La respuesta Q3 fue sintética y se obtuvo usando únicamente la
observación y los turnos del testigo. Los nueve JPEG de Q3 se
verificaron individualmente en orden `I1, I3, I4, I5, I6, I7, I8,
I9, I10`. Los SHA-256 y el hueco de I2 constan en el expediente.
Procedencia del observador (evidencia local) ·
Plan con hashes y orden (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-historial-compacto-y-vetos"></a>

##### Historial compacto y vetos

La versión v5 verifica primero que descripción, turnos, aclaraciones
y respuestas literales coinciden con el transcript del validador.
Luego presenta la observación inicial y, por turno, el dato ya
preguntado y su respuesta. Marca expresiones explícitas de duda con
`Respuesta con incertidumbre`, conserva el literal y pide una
propiedad observable que siga abierta y no se haya preguntado.
La proyección prescinde del bloque acumulado en inglés en Q3.
Mantiene la instrucción v4 y las imágenes en su orden original.

El veto literal sigue activo después de Q1 para el perfil secuencial
parcheado. Interviene sobre los tokens que completarían una pregunta
ya vista. Q3 v5 registró cero pasos enmascarados. El validador conserva
las comprobaciones de formato, repetición literal y equivalencias
contextuales acotadas, como «tipo» frente a «clase» para el mismo
referente anclado. El reconocimiento de incertidumbre es léxico.
La detección de paráfrasis y referentes oblicuos tiene cobertura
limitada. La revisión de Codex durante desarrollo aporta un control
adicional y queda fuera de las sesiones ordinarias y de la campaña.

El resultado nativo v5 procede del runtime privado. La selección
ordinaria queda preparada en el puerto compartido por frontend y
factorial, limitada a Q3 en el perfil `gb10_ats_sequential`.
`ATLAS_DQ_COMPACT_HISTORY=true` y `dq_compact_history: true`
seleccionan el mismo código con el árbol nativo que incorpora los
parches v5 y de veto literal. Q1 y Q2 usan su proyección ordinaria
y las continuaciones archivadas conservan su versión explícita.
La regresión coteja el mensaje de sistema, panel, marcador de
ausencia, respuesta literal, rechazo de divergencias y contrato
operativo común. La factoría real cargada offline confirmó que
la configuración ordinaria y la factorial habilitan el mismo
puerto de preguntas. El plan archivado de Q3 reconstruyó v5
con los nueve JPEG. La configuración activa de 8080 sigue
pendiente de una intervención autorizada.
[Historial y comparaciones](../DialogueVPR/README.md#docs-dq_cierre_flexible-historial-compacto-y-admisión-de-q3) ·
[Proyección](../../../src/tfg_phase0/dq_iterative_context.py) ·
[Pruebas](../../04_integracion_ia/DialogueVPR/tests/test_dq_iterative_context.py) ·
Recibo del puerto compartido (evidencia local).

| Intento archivado | Resultado |
|---|---|
| Q2 con apéndices históricos | 224 tokens. Formato incompleto, repetición temática y cierre del supervisor con telemetría incompleta. |
| Q2 v3 | 124 tokens, 18,626 s. Interrogativa con entrada y calle más ancha sin anclaje acreditado. |
| Q3 v3 | 97 tokens, 16,529 s. Repetición temática de Q1 y referente ambiguo. |
| Q3 v4 | 123 tokens, 18,926 s. Copia literal de Q1. |
| Q3 v4 con veto literal | 126 tokens, 19,043 s. Un paso enmascarado. El añadido «peatonal» mantuvo el mismo dato pedido. |
| Q3 v5 | 105 tokens, 16,407 s. Pregunta admitida sobre arbolado. Tres respuestas completas en E3. |

<a id="04-integracion-ia-f53_e3_refinement_closure-tiempos-y-ranking-ct2l"></a>

##### Tiempos y ranking CT2L

Los cuatro Qwen textuales y CrossText2Loc ejecutaron CUDA en GB10.
Qwen textual usó BF16/SDPA y CT2L FP32 con `direct_mmap_text`.
DQ-Pilot original ejecutó las tres preguntas admitidas con BF16/SDPA,
encoder visual secuencial y cierre del bloque `</question>`.
La pared de la tabla es el intervalo de eventos de la operación API
admitida. En E0 y E2 textual el tramo acaba al llegar a revisión.
El ranking de CT2L mide solo la fase de cosenos.

| Operación | Carga del worker (s) | Generación o ranking (s) | Primer token (s) | Pared API (s) |
|---|---:|---:|---:|---:|
| Qwen E0 | 0,289 | 13,494 | 3,751 | 55,097 |
| CT2L E0 | 4,458 | 0,0058 | — | 34,971 |
| DQ-Pilot Q1 | 9,419 | 52,317 | 6,684 | 94,025 |
| Qwen E1 | 0,267 | 8,872 | 4,008 | 51,453 |
| CT2L E1 | 4,727 | 0,0030 | — | 34,910 |
| DQ-Pilot Q2 | 9,431 | 13,516 | 6,462 | 52,151 |
| Qwen E2 | 0,291 | 10,091 | 4,835 | 48,947 |
| CT2L E2 | 4,553 | 0,0029 | — | 35,059 |
| DQ-Pilot Q3 | 9,342 | 16,407 | 5,966 | 55,543 |
| Qwen E3 | 0,267 | 7,742 | 5,078 | 39,969 |
| CT2L E3 | 4,716 | 0,0066 | — | 25,735 |

La generación acumulada de las etapas admitidas fue de 82,240 s
para DQ-Pilot y 40,198 s para Qwen textual. Las cargas CT2L
sumaron 18,454 s y la búsqueda por coseno 0,0183 s. Las paredes
CT2L sumaron 130,675 s. Los subtotales excluyen los intentos fallidos,
las autorizaciones, las esperas del testigo y las revisiones entre
etapas. Los workers admitidos cerraron con liberación acreditada.
E0 de origen (evidencia local) ·
E1–E3 y recibos (evidencia local).

| Posición | E0 | E1 | E2 | E3 |
|---:|---|---|---|---|
| 1 | C R0005_C0016 · 0,279747 | C R0005_C0016 · 0,270670 | C R0005_C0016 · 0,266324 | C R0005_C0016 · 0,263062 |
| 2 | C R0007_C0023 · 0,262716 | C R0001_C0027 · 0,256436 | C R0004_C0015 · 0,258496 | C R0004_C0015 · 0,257428 |
| 3 | C R0006_C0016 · 0,259716 | C R0004_C0015 · 0,255025 | C R0004_C0016 · 0,251497 | C R0004_C0016 · 0,251432 |
| 4 | C R0007_C0032 · 0,259241 | C R0025_C0029 · 0,252222 | C R0025_C0029 · 0,247755 | C R0005_C0001 · 0,251263 |
| 5 | C R0020_C0030 · 0,257578 | C R0005_C0001 · 0,250487 | C R0005_C0001 · 0,247403 | C R0001_C0027 · 0,250487 |
| 6 | C R0001_C0027 · 0,257072 | C R0006_C0016 · 0,248848 | C R0017_C0012 · 0,245714 | C R0002_C0022 · 0,247545 |
| 7 | C R0017_C0012 · 0,252652 | C R0004_C0016 · 0,248218 | C R0016_C0023 · 0,245441 | C R0017_C0012 · 0,247446 |
| 8 | C R0006_C0023 · 0,251645 | C R0017_C0012 · 0,247029 | C R0007_C0032 · 0,245435 | C R0025_C0029 · 0,247094 |
| 9 | C R0013_C0029 · 0,247660 | C R0007_C0023 · 0,245771 | C R0002_C0022 · 0,244665 | R R0018_C0004 · 0,244552 |
| 10 | C R0008_C0023 · 0,246428 | C R0002_C0022 · 0,244341 | C R0006_C0016 · 0,244411 | C R0007_C0023 · 0,242908 |

C identifica Centro y R identifica Retiro. El prefijo entero y
los cosenos con toda la precisión se conservan en el snapshot.
El resumen espacial archivado de E3 usaba radio 0 m y agrupaba
las posiciones 1, 2 y 3. E3 se presenta como checkpoint con diez
celdas individuales. El agrupamiento final vigente se describe
en el [MVP](../../04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr-agrupamiento-espacial-del-ranking-final).

| Comparación | Jaccard@10 | Jaccard@50 |
|---|---:|---:|
| E0–E1 | 0,3333 | 0,5625 |
| E0–E2 | 0,2500 | 0,4706 |
| E0–E3 | 0,2500 | 0,4286 |
| E1–E2 | 0,6667 | 0,7544 |
| E1–E3 | 0,8182 | 0,6949 |
| E2–E3 | 0,5385 | 0,7857 |

Jaccard mide estabilidad de pertenencia al conjunto Top-K. La sesión
sintética acredita funcionamiento, procedencia y persistencia.
La precisión geográfica requiere los expedientes científicos y su GT
independiente. El diagnóstico de OSM y del fallback visual se
registra al final del expediente.
Cálculo offline (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-f53-cuda"></a>

#### F5.3 CUDA

La operación `ID_LOCAL` llegó al primer
token a los 5,180 s del prefill. El último muestreo llegó a los
72,407 s desde el prefill. La excepción reproducida por lectura de
la traza procede de la comprobación del worker tras `model.generate`
y antes del parser JSON, del esquema y del intercambio con el
supervisor. Con el primer token acreditado, la condición histórica
solo puede fallar por terminación distinta de EOS, por un ID de
razonamiento vetado o por ambos. La salida literal, secuencia de IDs,
longitud, EOS observado, `finish_reason` y estado final de la
gramática quedaron sin persistir. La causa más específica permanece
indeterminada.

El plan fijó 1.635 tokens de entrada, 504 nuevos, caché estática de
2.139 posiciones y 480 s. Transformers admitía EOS 151645 y 151643.
El decodificador ofrecía 151645, según el tokenizer original. El
checkpoint no fijaba EOS forzado ni plazo interno de generación.
El límite de caché cubría entrada más salida y el sello offline
acreditó las máscaras y posiciones iniciales. El proceso salió
con código 1, sin OOM, con cgroup retirado y StageLease liberado.

El control CUDA calificado usó 1.371 tokens de entrada, techo 768
y 2.139 posiciones. Terminó en 161 tokens y EOS 151645 en 25,074 s
con JSON idéntico al CPU, que empleó 204,015 s de generación.
La calificación independiente posterior reprodujo los 161 tokens y
EOS en 25,08 s. El control offline con el prompt E3 y el JSON
positivo reprodujo la aceptación. Otros dos controles mostraron
un prefijo sintético de 504 tokens permitido pero todavía abierto,
y un token `<think>` admisible dentro de una cadena JSON que el
worker vetaría. Ambas pruebas ilustran por qué el recibo histórico
no permite escoger una causa.

El worker CUDA registra ahora un recibo privado de terminación antes
del rechazo. Incluye literal, IDs, límites, caché, estado aceptante,
EOS permitido, motivos y validación de sintaxis y esquema. Exige
EOS con ID 151645 según el autómata sellado, final aceptante y contrato
JSON intacto en el contexto de este tokenizer. Esta instrumentación
queda verificada por replay offline. E3 permanece fuera del alcance
acreditado para CUDA, aunque sus 2.139 posiciones entren en el perfil.
Log CUDA archivado (evidencia local) ·
Controles offline (evidencia local) ·
[Worker](../../../scripts/qwen_gb10_ats_text.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-f53-cpu-y-presupuesto-de-operación"></a>

#### F5.3 CPU y presupuesto de operación

La operación `ID_LOCAL` usó el
decodificador restringido, 1.635 tokens de entrada, máximo 768 y
watchdog de 480 s. `QwenCPUPort.wait` recibió el límite del plan.
Su muestreo invocó la política B del E0 histórico, cuyo reloj
consultó `LIMITS['timeout_seconds'] == 360`. Esa comprobación
levantó `PolicyStop('timeout E0')`. El supervisor la registró
como `STOPPED_MEMORY` y ordenó terminar el worker. El proceso
salió con 143, RAM disponible de unos 87,7 GiB en la muestra de
parada, cgroup retirado y recibo de StageLease completo.

El puerto F5.3 toma el plazo del plan sellado. Docker arma
`timeout --kill-after=2s 480`. El supervisor usa su reloj
monotónico a partir de la confirmación de arranque del contenedor
y pasa el mismo plazo a la comprobación temporal de la política B.
El módulo histórico y sus umbrales permanecen sellados. API y sesión
intercambian un ID de operación y notifican estados asíncronos.
El timeout HTTP del cliente y los keepalives SSE regulan transporte.
La ventana de campaña es una autorización operativa separada.
La cancelación voluntaria usa el evento de sesión y registra
`operator_cancelled` junto a la liberación antes del estado
`USER_CANCELLED`. Un vencimiento del worker o del supervisor
se publica como `TIMED_OUT`. Postflight toma cinco muestras
espaciadas dos segundos, después del cierre. Sus observaciones
verifican proceso, cgroup y StageLease fuera del presupuesto de
inferencia. El plazo de F5.3 conserva los 480 s ya autorizados
en su perfil.

La regresión comprobó un éxito simulado a los 400 s, salida 124
del watchdog, vencimiento en el supervisor, cancelación a los
390 s, cgroup y liberación de StageLease con reinvocación de
reconciliación sin segundo lanzamiento. La reproducción del
snapshot recuperó la sesión, conservó sus 18 recibos y todos
los checkpoints, y verificó API, SSE y persistencia con OSM
simulado y el fallback VLM real aplicado a esa entrada de prueba.
Pasaron 79 pruebas pertinentes de Python y 13 del frontend.
Vite produjo la compilación local.
[Prueba supervisada con reloj simulado](../../../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_supervised_deadline.py) ·
Recibo offline (evidencia local).

El prefill histórico tardó 317,7 s. Sus primeros 96 tokens
mostraron aproximadamente 2,8 tokens/s. Si se repiten esos
tiempos, el watchdog podría vencer con unos 440 tokens generados.
Los 768 tokens son un techo de generación. La operación se
considerará válida solo con EOS, JSON íntegro y admisión de
evidencias. El antecedente no acredita que E3 complete dentro
del nuevo plazo efectivo.

<a id="04-integracion-ia-f53_e3_refinement_closure-ejecución-supervisada-del-plan-e3"></a>

#### Ejecución supervisada del plan E3

Operación `ID_LOCAL`. SHA-256 del
alcance `259d4c1396ccb5928f9a8a29229ad9d15b0b1e7ca0c1b40718bf2eaaa4012699`.
SHA-256 canónico del plan nativo
`43252d5968dc0f68dec6a9480a37c1f1a3a130154a72ffc3bcbfe94b93eff7ca`.
La reconstrucción offline reprodujo ambas huellas. El expediente
sella los datos, código, reservas, intentos y recibos, con una
continuación F5.3 CPU BF16 restringida, un único lanzamiento,
cero reintentos y cero descargas. El backend usa DQ56,
preflight, MemoryGuard, StageLease y postflight.
Expediente verificable (evidencia local) ·
[Lanzador supervisado](../../../scripts/prepare_e3_refinement.py).

El primer arranque de FastAPI falló porque la ruta absoluta superaba
el límite del socket Unix. El registro de sesión quedó en cola y la
reconciliación comprobó ausencia de contenedor, intento o StageLease
para el hash de operación. El servidor enlazó una ruta corta antes
de recuperar el mismo ID y reconstruyó el plan original. El lanzamiento
CPU consumió la autorización una sola vez. No hubo descargas ni
reintentos del worker.
Recuperación de arranque (evidencia local).

| Indicador | Valor observado |
|---|---:|
| Carga del modelo medida por el worker | 0,363 s |
| Prefill medido desde el primer forward hasta el primer token | 187,985 s |
| Primer token desde la llamada a `generate` | 187,988 s |
| Decodificación desde el primer token hasta el retorno | 131,511 s |
| Generación total, incluido el prefill | 319,499 s |
| Pared de la operación API, desde `osm` hasta la parada persistida | 374,993 s |
| Entrada y salida | 1.635 y 404 tokens |
| Fin del worker | EOS, salida Docker 0 |
| Pico de `memory.peak` observado en las fases del worker | 1.579.610.112 bytes |
| Estado del supervisor | `STOPPED_MEMORY` por telemetría obligatoria |

El preflight vivo fue conforme. El periodo medido como prefill
incluye el primer muestreo porque el worker marca el inicio del
forward y la disponibilidad del token. La muestra que detuvo el
supervisor registró `worker_rss` vacío 0,902 s después de
`worker_references_dropped`, con unos 89,6 GiB disponibles,
cero eventos OOM en el cgroup y cero procesos CUDA. El postflight
verificó PID 0, cgroup retirado y StageLease liberado con recibo
ligado al terminal. La política de supervisión quedó en estado
no conforme y el expediente conserva esa decisión.
Métricas y liberación (evidencia local) ·
SSE (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-admisión-de-evidencias-y-reproducción-geométrica-offline"></a>

##### Admisión de evidencias y reproducción geométrica offline

El parser independiente leyó el JSON del worker y confirmó el
esquema nativo. La admisión ordinaria registró
`structurally_valid=false`, `semantically_valid=false` y
`evidence_not_literal`. La extracción escribió «calles estrechas»
y el testimonio dice «Las calles son estrechas». Las dos
comprobaciones corresponden al esquema y al contrato de evidencia
literal, respectivamente.

La reproducción aislada consumió ese mismo literal de salida con la
política ordinaria. Al quedar cero claims elegibles, el verificador
usó su ruta neutral sin consultas al índice STRtree y emitió
`no_eligible_osm_claim`. Conservó los mismos 50 candidatos, el
orden y las puntuaciones CT2L. La política visual obtuvo cero
claims admitidos. Aplicó `no_admitted_visual_claim` y preservó
exactamente los 50 IDs en el orden OSM, con cero inferencias de
Qwen3-VL, cero adquisiciones y cero descargas. El Top-10 de esa
reproducción coincide con el de CT2L E3 y queda como resultado
diagnóstico. El expediente operativo conserva la parada y carece
de `final_ranking`. El GET, la repetición SSE y Chromium
verificaron la lista, las diez celdas MapLibre y el orden exacto
del checkpoint. Se cotejaron las 1.671 puntuaciones de cada una
de las cuatro etapas, la reserva Top-50 y los nueve JPEG mediante
las huellas del plan.
Puntuaciones, rankings y fallback offline (evidencia local) ·
Vista de la sesión (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-perfiles-de-operación-y-alcance"></a>

#### Perfiles de operación y alcance

| Componente | Ordinario 8080 | Efectivo en prueba | Entorno y dependencias | Puesta en operación |
|---|---|---|---|---|
| Qwen3-8B textual | CPU BF16 | GB10 CUDA BF16/SDPA ATS en E0–E3 | Python nativo, Torch 2.11 y Transformers 5.9. El intérprete independiente es seleccionable con un sello propio | Selección CUDA por expediente calificado |
| CrossText2Loc | GB10 CUDA FP32 | GB10 CUDA FP32, 1.671 candidatos por etapa | Contenedor CT2L ARM64, PyTorch, CVG-Text, CLIP ViT-L/14@336 y lector `direct_mmap_text` | Mantener CUDA. El entorno independiente CT2L requiere calificación propia |
| DQ-Pilot | CPU BF16/SDPA | GB10 CUDA BF16/SDPA secuencial en Q1–Q3 | DQ56, PyTorch 2.11, Transformers 5.9, procesador Qwen2.5-VL y checkpoint DQ-Pilot originales | Preparado para sellar Q3 con v5 en frontend y factorial |
| Qwen3-8B F5.3 | CPU BF16 restringido | CPU en H33. CUDA BF16/SDPA estática en paquetes calificados. E3 sin terminal válido | Imagen ARM64 CPU y LM Format Enforcer. CUDA nativa o venv AArch64 sellado con Torch 2.11, Transformers 5.9, lm-format-enforcer 0.11.3 y jsonschema | CPU sobre E3 bajo el plan. Calificar CUDA por expediente |
| Qwen3-VL-8B-Instruct | CPU, una vista máxima | GB10 CUDA BF16/SDPA conjunto, cuatro vistas y 16 veredictos en H33 | Worker DQ56, Torch 2.11 y Transformers 5.9, checkpoint original, encoder reutilizado, gate, OCR y claims | `gb10_ats_joint` en frontend y factorial con hasta cuatro vistas de desarrollo. Presupuesto final sujeto a calibración |
| Verificador OSM | CPU | CPU, STRtree regional EPSG:25830 | Python geoespacial, NumPy 2.5.4, Shapely 2.1.2/GEOS y pyproj | Mantener política y datos regionales |

El frontend funciona con respuesta personal, incluida incertidumbre,
y finalización voluntaria. El factorial usa la misma admisión
operativa y respuestas del observador automatizado a través de
su contrato aislado de descripción, consultas y observaciones.
Rankings, fotos candidatas y GT quedan fuera del canal del observador.
Para reproducir el perfil visual de H33 en frontend se seleccionan
`ATLAS_INTERACTIVE_VLM_PROFILE=gb10_ats_joint`,
`ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS=true` y, de manera provisional,
`ATLAS_INTERACTIVE_VLM_MAX_VIEWS=4`. Los campos factoriales
equivalentes son `vlm_profile`, `vlm_worker` y `vlm_max_views`.
La activación se reserva para un despliegue supervisado posterior.
La consulta de solo lectura al 8080 confirmó el perfil activo
VLM CPU con una vista máxima durante esta preparación.
[H33](../../../docs/EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080) ·
[MVP](../../04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr) · [Observador](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md).

<a id="04-integracion-ia-f53_e3_refinement_closure-auditoría-posterior-del-cierre-cpu-y-de-la-salida-archivada"></a>

#### Auditoría posterior del cierre CPU y de la salida archivada

Las horas de la tabla son CET. El recibo nuevo conserva los tiempos UTC y
monotónicos y verifica los bytes de E0–E3, las puntuaciones de cada etapa, los
turnos, los nueve JPEG, el Top-50, el plan autorizado y su consumo. Vincula
origen, contenedor, postflight y StageLease. El literal tiene SHA-256
`f4ff1eb626b3921ae5ba36fd82fa3035cbe408024c760b050ffc42f1c55401ce`.
El archivo `result.json` tiene SHA-256
`260d468a00e665057ba9d39773eeae2d1f50133204a2fa3fd3491b74f7098bd1`.
La huella del resultado canónico coincide con el recibo del worker.
[Auditor de solo lectura](scripts/audit_f53_cpu_archive.py) ·
Recibo de integridad, memoria y admisión (evidencia local).

| Hora CET | Evidencia registrada |
|---|---|
| 11:03:41,189475 | `generate_returned` registra 404 tokens, EOS y VmRSS de 16.536.580 KiB. Es la última cifra de RSS recuperable del worker. El último token solo queda acotado por este retorno. |
| 11:03:41,746828–11:03:41,752682 | Se registran `worker_references_dropped`, la escritura de `result.json` y la del recibo CPU, en ese orden. Las horas de escritura proceden de los metadatos de los archivos. |
| 11:03:42,077688 | Última muestra viva admitida por MemoryGuard. El veredicto conserva su hora y sus deltas, sin guardar el valor de VmRSS de esa muestra. |
| 11:03:42,648644–11:03:42,696816 | La lectura de `/proc/status` del PID del worker carece de `VmRSS`. El cgroup propio sigue legible, con `memory.events` y `memory.events.local` en cero, sin swap ni reclaim de cgroup. MemoryGuard registra `STOP` por telemetría obligatoria. |
| 11:03:42,759937 | Docker registra `exited`, PID 0, salida 0 y `OOMKilled=false`, 63,121 ms después del fin de la muestra. |
| 11:03:42,890–11:03:51,005 aprox. | El postflight toma cinco muestras. Confirma la retirada del cgroup, la ausencia de CUDA y los contadores globales estables. El recibo StageLease queda escrito hacia las 11:03:51,044. |

La pérdida sucedió con EOS persistido y el worker liberando memoria. La
secuencia acredita la carrera entre la consulta de Docker y la lectura de
`VmRSS`; el estado exacto del PID durante la lectura quedó sin persistir. La
misma familia de carreras apareció al retirar el cgroup de workers DQ56. La
Q2 histórica quedó en `STOPPED_MEMORY` por telemetría de cierre y su pregunta
falló también por formato. Una parada por PSI acumulado sigue siendo una
infracción de recursos. [Cierre existente de DQ56](../../../scripts/dq56_host_close.py) ·
[Q2 histórica](../../../docs/EXPERIMENTS.md#2026-11-30--q2-rechazada-por-formato-y-falta-de-novedad).

El puerto CPU reutiliza la espera, la política B y el postflight de DQ56.
Ante la pérdida aislada de `VmRSS` conserva la muestra original y verifica
el mismo contenedor, el mismo PID de worker muestreado previamente y los
recibos persistidos de EOS y resultado. Si Docker aún está cerrando y
`/proc` acredita que el worker es zombi o ha desaparecido, se permite una
espera de Docker de hasta 0,5 s dentro del watchdog. Se exige salida 0 y
ausencia de OOM. La política B evalúa todos los contadores del cgroup leído
y del host. El postflight ordinario y StageLease siguen siendo obligatorios.
RSS perdido con proceso activo, cgroup incompleto o salida sin confirmar
conserva la decisión conservadora. OOM, RSS excedido y swap conservan
`STOPPED_MEMORY`. El fallo del monitor y la terminación incompleta se
registran con motivos distintos. [Puerto CPU](../../../backend/atlas_api/dialogue_refinement_native.py) ·
[Regresión supervisada](../../../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_supervised_deadline.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-cita-recuperada-y-negativa-pendiente"></a>

##### Cita recuperada y negativa pendiente

`q` es la cita literal. `e4` identifica la entidad `street`; la propiedad
anchura y el valor cualitativo estrecha son una lectura estructurada del
testimonio. La salida E3 dejó esa lectura en la cita y carece de un atributo
de anchura declarado. `r5` es una relación espacial distinta y suministra
el ancla literal del sujeto. El esquema JSON controla formas y valores
permitidos. El prompt ya exige copiar `q` de forma exacta y conservar las
negaciones materiales. La salida del modelo infringió ambas exigencias.

La reparación conservadora trabaja sobre una copia verificable. Admite
artículo y cópula de un enunciado explícito con los mismos tokens, con un
ancla literal única y ligada al mismo sujeto. Conserva el turno, el span
Unicode y el identificador de la relación. Conserva el rechazo ante cambios
de flexión, paráfrasis, falta de ancla, contradicción explícita o duplicación.
En E3 recupera `Las calles son estrechas`, Q2, `[585, 609)`, `e4`, `r5`.
El documento reparado supera la estructura y falla con `negation_lost`.
`r6` cita «No forman un cruce convencional de cuatro calles […]» como
`unknown` con `u=true`, sin declarar una negación en `n`. La falta de
confirmación de árboles de Q3 conserva su ambigüedad. Convertir `r6` en
la negación de `intersects` alteraría la afirmación del testigo. La política
geométrica y los pesos OSM permanecen vigentes. La recuperación de una cita
tampoco crea por sí sola un selector OSM para comprobar anchura.
[Anclaje](../../../src/tfg_phase0/f53_literal_grounding.py) ·
[Casos offline](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_literal_grounding.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-recuperación-y-siguiente-operación"></a>

##### Resultado de la recuperación y siguiente operación

La auditoría acredita bytes, 404 tokens, EOS, JSON nativo, salida 0 y
liberación. Tampoco detecta infracciones en las métricas registradas. El
postflight de host acredita retirada de recursos, pero el supervisor
histórico carece de `memory_postflight` conforme y de confirmación del PID
en el instante de la muestra. La repetición de las métricas disponibles
ajusta solo la parte observable de la política B. Además, la extracción
íntegra aún falla por `negation_lost`. El terminal de origen sigue en
`STOPPED_MEMORY` y el sistema conserva el checkpoint E3.

El diagnóstico privado con el código corregido volvió a producir
`no_eligible_osm_claim` y `no_admitted_visual_claim`. Conservó orden y
puntuaciones de los 50 candidatos con cero inferencias de Qwen3-VL y cero
adquisiciones. Su Top-10 es diagnóstico. API, SSE, lista y MapLibre siguen
acreditados para el checkpoint CT2L archivado. Diagnóstico nuevo (evidencia local).

Si se obtiene un artefacto íntegro con cierre y admisión acreditables, una
reconciliación debe ligar su SHA-256, E3, el Top-50 y el expediente de
origen a un identificador nuevo. La operación derivada revisará la
admisión antes de ejecutar OSM y conservará su política de puntuación.
Registrará el orden, la puntuación y el movimiento de los 50 candidatos.
Con cero claims visuales, aplicará `no_admitted_visual_claim` y comprobará
la igualdad del orden OSM/VLM. El criterio de cierre incluye el GET, la
repetición SSE, persistencia, lista y MapLibre, agrupamiento y recibos de
recursos. El diagnóstico actual carece de los dos requisitos de entrada.

La alternativa pendiente de autorización es una operación F5.3 CPU
independiente sobre el mismo E3, con un plan nuevo que selle un prompt
revisado para distinguir negación literal, relación sin predicado adecuado
e incertidumbre. Se mantiene una sola invocación, EOS y JSON obligatorios,
480 s, cero reintentos, cero descargas y el mismo handoff. Se condiciona el
cierre a admisión textual íntegra y postflight conforme. CUDA sobre E3 y
el despliegue en 8080 tienen sus propias autorizaciones.

<a id="04-integracion-ia-f53_e3_refinement_closure-activación-ordinaria-preparada"></a>

##### Activación ordinaria preparada

La lectura de `GET /api/v1/dialogue/settings` en 8080 confirma DQ-Pilot CPU,
Qwen textual CPU, CrossText2Loc CUDA y VLM CPU de una vista. Para Q3 v5 el
despliegue autorizado deberá apuntar al árbol DQ56 con los parches v5 y de
veto literal, con `ATLAS_DQ_PILOT_PROFILE=gb10_ats_sequential` y
`ATLAS_DQ_COMPACT_HISTORY=true`. El equivalente factorial es
`dq_pilot_profile: gb10_ats_sequential` y `dq_compact_history: true`.
La factoría y `NativeWorkers.question` son comunes. DQ-Pilot genera las
preguntas y el validador local conserva los vetos y la incertidumbre
literal. El usuario responde personalmente y el observador Codex solo
interviene en pruebas con su contrato. La abstención semántica automática
permanece retirada.

El runtime compartido aplica al Top-10 final el mínimo configurable de cinco,
dispersión máxima provisional de 100 m, contacto de borde y EPSG:25830.
Conserva subconjuntos compactos y presenta la unión en escritorio y móvil,
2D y 3D, con interruptor de capa. La configuración queda preparada en el
código cargable de la factoría. Su activación en 8080 se propone después del
cierre F5.3 y queda sujeta a autorización. Los valores conservan carácter
provisional hasta la congelación experimental. Recibo del runtime común (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-latencias-observadas-y-disponibilidad-de-perfiles"></a>

#### Latencias observadas y disponibilidad de perfiles

| Componente | Referencia medida y dispositivo efectivo | Estado en el runtime |
|---|---|---|
| Qwen textual | E0–E3 en GB10. Pared API de 55,097 / 51,453 / 48,947 / 39,969 s. Generación acumulada 40,198 s. | CPU BF16 activo en 8080. CUDA ATS BF16/SDPA acreditado en E0–E3 en el perfil experimental. Activación ordinaria y calificación integral del intérprete propio pendientes. |
| CrossText2Loc | E0–E3 en GB10. Pared API de 34,971 / 34,910 / 35,059 / 25,735 s. 0,0183 s acumulados de cosenos. | CUDA FP32 ordinario activo con `direct_mmap_text`. Calificación completa del entorno independiente pendiente. |
| DQ-Pilot | Q1–Q3 en GB10. Pared API de 94,025 / 52,151 / 55,543 s. Generación acumulada 82,240 s. | CPU ordinario activo. GB10 secuencial con v5 disponible para el alcance de desarrollo acreditado. |
| F5.3 | E3 v4 CPU BF16. Carga 0,337 s, prefill 207,414 s, primer token 207,416 s desde `generate`, decodificación 144,510 s, generación 351,926 s y pared 407,984 s. 423 tokens, EOS, salida 0 y postflight conforme. Terminal semántico `INVALID_F53_EVIDENCE`. Se conserva la referencia histórica de 404 tokens. | CUDA estático independiente calificado en el paquete de control, con 25,08 s de generación. Paquete E3 v5 verificado offline y pendiente de calificación en GB10. |
| Verificador OSM | CPU, H33 con geometría activa 6,137 s. Diagnóstico E3 neutral 0,0012 s, sin acceso al STRtree. | CPU ordinario con EPSG:25830 y política positiva provisional. |
| Qwen3-VL-8B | GB10 CUDA conjunto H33, 100,500 s de pared del worker, cuatro vistas y 16 veredictos. E3, cero inferencias y 0,0023 s de reranking de fallback en CPU offline. | CPU ordinario de una vista. CUDA conjunto acreditado en su ámbito de desarrollo y disponible para un despliegue supervisado. |
| Mapillary | Adquisición y selección en CPU/IO, 15,090 s en H33. Paneles de Q1–Q3, 15,915 / 15,565 / 2,830 s en los tramos `panel→question`. | Fuente ordinaria. La latencia depende de cobertura, caché y red. La auditoría actual reutilizó los nueve JPEG sellados. |
| Agrupamiento espacial | CPU en una reproducción aislada, 0,685 ms de mediana en E3 y 1,253 ms en el control compacto, 30 medidas tras la primera llamada. | Configuración definitiva de código preparada. Los parámetros quedan provisionales hasta congelar el experimento. |

La GPU se reserva para los cinco perfiles de IA según su calificación y
el alcance admitido. OSM, Mapillary, agrupamiento y administración quedan
en CPU. Se comparten los checkpoints originales. La independencia de
`vllm-docker` conserva los cierres de dependencias ya preparados y requiere
calificar los puertos restantes. La calificación CUDA de E3 debe distinguir
EOS ausente, IDs vetados y estado no aceptante con el recibo privado, sin
atribuir una de esas causas al intento sin salida persistida.
[Proyección revisada de las ocho variantes](../PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-con-las-mediciones-de-e3) ·
[Independencia de entornos](../../../docs/TFG_TRABAJO_INDEPENDIENTE.md).

<a id="04-integracion-ia-f53_e3_refinement_closure-ejecución-autorizada-con-el-contrato-de-polaridad-v4"></a>

#### Ejecución autorizada con el contrato de polaridad v4

El titular autorizó un lanzamiento F5.3 CPU restringido sobre E3 con
480 s, 768 tokens nuevos como máximo, preflight vivo, postflight, StageLease
y cero reintentos o descargas. La operación nueva es
`ID_LOCAL`. El alcance tiene SHA-256
`2503d2b4bee4d8e73cbbbe79b493d2960f0f5cfbc3f1f344ed6d86cb0b39e0fe`
y el plan nativo `e39e96907c51daee9838f55ecbd051baba8a915c20db23959cd45807bac5fb6d`.
El origen es la sesión E3 detenida, incluidos sus tres intentos de
refinamiento previos. Sus recibos de liberación se cotejan por hash.
El worker usa un directorio de ejecución nuevo.
Alcance (evidencia local).

El prompt `f53-compact-spatial-v4-polarity` distingue un hecho negado de
la falta de confirmación. Conserva el esquema de la versión anterior
byte a byte en su representación canónica. Un hecho negado debe tener
cita e índice al elemento exacto. Cuando falta un predicado en el
vocabulario, `unknown` conserva el literal bajo la negación correspondiente.
La falta de confirmación exige una ambigüedad anclada y bloquea afirmaciones
o negaciones de lo que solo se duda. La comprobación de alcance usa
marcadores léxicos y exige spans pertenecientes al testimonio. Su cobertura
se limita a las construcciones comprobadas. La geometría y los pesos de
OSM y VLM conservan sus políticas.

Una fixture offline del mismo E3 acreditó el literal de Q2 `[585, 609)`,
la relación `unknown` negada y la incertidumbre de Q3. También confirmó el
rechazo de una inversión positiva, de omitir la duda, de convertirla en
ausencia y de sustituir la cita por una paráfrasis. El plan apunta a la
misma reserva y panel sellados. El preflight vivo fue `PASS_NO_INFERENCE`,
con comprobación de exclusividad, cero procesos CUDA ajenos y ambos
relojes de 480 s. La entrada efectiva tuvo 1.797 tokens.
Prueba offline (evidencia local) ·
[Contrato](../../../src/tfg_phase0/f53_closure_evidence.py) ·
[Supervisor](../../../backend/atlas_api/dialogue_refinement_native.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-operación-v4"></a>

##### Resultado de la operación v4

| Medición | Resultado |
|---|---:|
| Carga del worker CPU BF16 | 0,337 s |
| Prefill hasta primer token | 207,414 s |
| Primer token desde `generate` | 207,416 s |
| Decodificación | 144,510 s |
| Generación total | 351,926 s |
| Pared de API hasta el terminal persistido | 407,984 s |
| Tokens de entrada y salida | 1.797 y 423 |
| Pico de cgroup observado | 1.675.087.872 bytes |

El recibo nativo registra `SUCCEEDED`, EOS y salida Docker 0. La política B
registra 624 decisiones, cero episodios de reclaim y ausencia de parada.
El postflight de memoria está completo, con PID final 0, sin OOM ni CUDA,
cgroup retirado y StageLease liberado. Esta ejecución siguió el cierre
ordinario. La rama de carrera de RSS conserva su acreditación offline.
El SHA-256 de los bytes de `result.json` es
`1e287bbff9d9ba0b35af0eeff2556fd9dd64e52ba9301784b37d3b6d860cc64e`.
Recibo funcional (evidencia local).

El JSON pasó el esquema nativo. `e5` volvió a usar «calles estrechas».
El ancla literal `r6` de Q2 recuperó el span `[585, 609)`, «Las calles
son estrechas». Tras resolver la cita, la validación da `negation_lost`.
La relación `r7` cita la negación del cruce convencional como `unknown`,
sin la entrada `n` que identifica el hecho negado. La relación `r8` incluye
el literal de la falta de confirmación de árboles, pero la salida carece
de la entrada `a` exigida para representar la incertidumbre. Las fixtures
demostraron que el esquema admite las dos representaciones. La generación
real omitió ambas claves opcionales incluso con el prompt revisado.

La sesión queda en `stopped/INVALID_F53_EVIDENCE`, antes de OSM. El VLM
registró cero inferencias porque su etapa no se ejecutó. No hay un Top-10
refinado ni un recibo de fallback visual para este intento. El expediente
derivado preserva los cuatro rankings de 1.671 candidatos, la reserva E3
de 50 y los nueve JPEG. Se cotejaron los tres recibos de intentos anteriores.
API, SSE vivo, replay SSE y persistencia coincidieron. En Chromium local,
escritorio y móvil mostraron el orden, puntuaciones y diez celdas MapLibre
del checkpoint. Se usaron cartografía local y peticiones `GET` o `HEAD`.
Los dos servicios privados se cerraron y 8080 continuó listo.
API (evidencia local) ·
SSE (evidencia local) ·
Chromium (evidencia local) ·
Cierre de servicios (evidencia local).

Se consumió un lanzamiento, con cero reintentos y descargas. La admisión
real sigue siendo requisito para completar OSM y el ranking. Las
composiciones ordinaria prevista y factorial recrearon offline el mismo
runtime para Q3 v5, F5.3 v4 y agrupamiento. Coincidieron la huella del
prompt, el esquema, el panel de nueve JPEG y los límites espaciales.
La puesta en servicio conjunta queda condicionada al cierre operativo y
a la autorización sobre 8080. Equivalencia (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-contrato-de-polaridad-v5-y-candidato-gb10-sobre-e3"></a>

#### Contrato de polaridad v5 y candidato GB10 sobre E3

<a id="04-integracion-ia-f53_e3_refinement_closure-diagnóstico-del-esquema-y-la-salida-de-423-tokens"></a>

##### Diagnóstico del esquema y la salida de 423 tokens

En el JSON compacto del worker, `e` contiene entidades y sus atributos y
`r` contiene relaciones con referencias indexadas. La `n` de raíz es una
lista de negaciones. Cada `t` (`e`, `r` o `a`) indica el tipo de elemento
negado, `i` identifica su posición desde 1 y `q` aporta el literal. La
expansión genera `negations`, resuelve un `target_id` y marca `negated`
en ese elemento. La `a` de raíz contiene ambigüedades con clase `k`, texto
`q` y referencias opcionales. La `n` dentro de una entidad es su nombre
propio y la `a` dentro de ella contiene atributos. `r.p=unknown` indica
que el predicado no está resuelto. `u=true` marca una interpretación
lingüística. Esos dos valores carecen de la función de `n` o `a`.

El esquema v4 exigía únicamente `e` y `r`. LM Format Enforcer 0.11.3
permitía cerrar el objeto y ofrecer EOS con esas dos claves. Aunque el
prompt pedía `n` y `a` cuando procedían, la generación podía omitirlas.
El parser comprobaba forma y referencias. La admisión comprobaba además
que la negación del testimonio estuviera representada y que la duda
tuviera un ancla. El rechazo inicial de la cita impedía llegar a esas
comprobaciones. Al recuperar el span exacto, aparecía `negation_lost`.
La evidencia permite identificar esa divergencia del contrato y la
omisión observada. La decisión interna del modelo al elegir cerrar el
objeto queda indeterminada.

<a id="04-integracion-ia-f53_e3_refinement_closure-auditoría-de-recuperación"></a>

##### Auditoría de recuperación

El auditor reprodujo los hashes del plan autorizado, de E3, del resultado
y del postflight. La revisión de los bytes
`1e287bbff9d9ba0b35af0eeff2556fd9dd64e52ba9301784b37d3b6d860cc64e`
conserva el resultado nativo íntegro, `SUCCEEDED`, EOS y 423 tokens. El
terminal de sesión permanece en `INVALID_F53_EVIDENCE`. Se cotejaron
los cuatro rankings, la reserva, los nueve JPEG y los recibos anteriores
por identidad. La localización de los spans semánticos usa exclusivamente
el testimonio. Q2 `[675, 723)` contiene la negación de la **forma del
cruce**. `r7` cita ese tramo, pero su objeto apunta a «una zona peatonal
amplia». Q3 `[874, 932)` contiene una falta de confirmación de árboles.
`r8` la incorpora como parte de una cita, pero su objeto apunta a «calles
estrechas». Completar `n` y `a` sobre esas referencias produciría una
representación distinta del testimonio. El único cambio de cita
trazable es `[585, 609)`, que conserva «Las calles son estrechas».
Auditoría de 423 tokens (evidencia local).

La auditoría retiene las observaciones literales de negación y duda como
evidencia sin puntuación. El contrato de OSM ya puede marcar un claim
individual como `invalid`, `unverifiable`, `duplicate` o `superseded`
dentro de una extracción globalmente admitida. En una extracción inválida,
aceptar parcialmente el resultado cambiaría la cobertura de admisión, la
frecuencia de resultados neutros y la comparabilidad entre brazos. Esa
política requeriría conformidad explícita, registro de cada descarte y
calibración aparte. La recuperación operativa de los 423 tokens queda
descartada bajo la política vigente. No se creó una operación derivada
de recuperación y el intento de 404 tokens conserva `STOPPED_MEMORY`.

<a id="04-integracion-ia-f53_e3_refinement_closure-corregir-la-omisión-en-generación-y-preservar-el-alcance"></a>

##### Corregir la omisión en generación y preservar el alcance

El esquema v5 exige `e`, `r`, `n` y `a`. Las dos últimas listas pueden
quedar vacías cuando el testimonio carece del marcador correspondiente.
El plan fija `minItems` al número de tramos de negación factual o duda
explícita reconocidos por separado. En E3 los mínimos son uno y uno.
Cada ambigüedad v5 exige una cita. Son
condiciones resueltas antes de generar, con `required` y `minItems`
soportados por el decodificador instalado. Una lista no vacía acredita
presencia estructural. La validación posterior comprueba cada ámbito
literal, la cita, el tipo de negación y el referente del objeto de la
relación. La falta de confirmación solo se conserva en `a`, con su
literal. Las coordinaciones subordinadas a una duda conservan ese
ámbito. Una afirmación explícita puede aportar evidencia si supera el
contrato ordinario. La información no mencionada queda ausente. Las
contradicciones y correcciones sin resolución conservan el tratamiento
neutral de la política geométrica. `unknown` permanece fuera de la
puntuación espacial.

El detector es léxico. Cubre negaciones simples y coordinadas explícitas,
falta de confirmación y marcadores de duda probados en español. La
correferencia abierta y la negación de otro hecho conservan el rechazo
o la neutralidad según el contrato. La prueba offline verifica citas
contiguas, paráfrasis, duplicados, referencias cruzadas y ausencia de
información. No se cambia el rechazo global, los selectores ni los pesos.
[Reglas de alcance](../../../src/tfg_phase0/f53_closure_evidence.py) ·
[Regresión](tests/test_f53_closure_evidence.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-calificación-candidata-en-nvidia-gb10"></a>

##### Calificación candidata en NVIDIA GB10

La prueba con el intérprete AArch64 independiente, el tokenizer original,
LM Format Enforcer 0.11.3 y CUDA oculta verificó los IDs de entrada y la
caché estática con tensores BF16 en CPU. El prompt compacto v5 conserva el
testimonio E3 y precisa 741 tokens efectivos. Con 768 nuevos, la caché
requiere 1.509 posiciones de un máximo calificado de 2.139. Quedan 630
posiciones de margen. El control de lenguaje exacto se completó en 147
tokens de JSON más EOS `151645`. La misma gramática bloqueó la omisión
de `n` o `a`, sus listas vacías cuando son obligatorias, un prefijo
incompleto y la salida histórica de 423 tokens. Los prefijos rechazados
carecieron de estado aceptante o de EOS ofrecido. Transformers configura
`151645` y `151643`. El decodificador solo ofreció `151645`. El worker
mantiene el veto independiente de los IDs `151667` y `151668` y conserva
el recibo de terminación antes de aplicar el rechazo. La causa exacta de
la parada CUDA histórica de E3 sigue indeterminada.
Sonda de gramática y caché (evidencia local).

El paquete `ID_LOCAL`, SHA-256 de alcance
`47aa5926d75732dace404ac925a44cdefe74dbd56b1fad9d43e990647952f62e`,
reconstruye el plan `gb10_ats_static` con checkpoint original, PyTorch 2.11,
Transformers 5.9, BF16 y SDPA. Reutiliza el venv verificado y liga el sello
nuevo a los archivos de las ruedas ya cotejados y al nuevo recibo offline.
Se mantienen DQ56, StageLease, MemoryGuard, preflight vivo, postflight,
480 s, un único lanzamiento y cero reintentos o descargas. El alcance
incluye OSM y Top-10 solo tras admisión y cero lanzamientos VLM con el
estado visual actual. La calificación real queda pendiente de una
autorización específica sobre el alcance. Paquete sellado (evidencia local).

El servicio 8080 sigue con Qwen textual, DQ-Pilot y VLM CPU, y CT2L CUDA.
El objetivo previo a la campaña es GB10 para los cinco perfiles de IA.
OSM, Mapillary y agrupamiento permanecen en CPU. La activación requiere
demostrar el dispositivo efectivo, la integración y la liberación de
recursos, y comparar la configuración de frontend con la factorial.
Las referencias de planificación de 64,29 h y 24,90 h se mantienen
hasta consolidar mediciones CUDA representativas.


<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v5"></a>

#### Resultado de la calificación CUDA v5

El titular autorizó un lanzamiento para el alcance
`47aa5926d75732dace404ac925a44cdefe74dbd56b1fad9d43e990647952f62e`.
La reconstrucción offline reprodujo el alcance y el plan nativo
`6c7436ac35bff426451e049a2d7ac4e2071b4fe57cd42481c0318ca7020e97ee`.
El preflight vivo fue `PASS_NO_INFERENCE`. La operación
`ID_LOCAL` ejecutó un worker en NVIDIA GB10
con el checkpoint Qwen3-8B original, BF16, SDPA, `gb10_ats_static` y el
intérprete independiente. Conservó el presupuesto de 480 s y la caché
estática de 1.509 posiciones sobre una capacidad calificada de 2.139.
La autorización se consumió con un lanzamiento, cero reintentos y cero
descargas. Alcance sellado (evidencia local) ·
Informe verificado (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-terminación-y-admisión"></a>

##### Terminación y admisión

La generación agotó los **768 tokens**. El recibo registra
`stop_reason=token_limit`, EOS ausente, cero tokens vetados, parser no
aceptante y ningún EOS ofrecido al final del prefijo. El JSON termina
en el desplazamiento 2.516, tras una coma en la lista de relaciones.
El prefijo contiene 12 entidades en `e` y nueve objetos completos en
`r`. Quedaron abiertas `r` y la raíz. El modelo no llegó a emitir las
listas obligatorias `n` y `a`, cuyo mínimo sellado era uno por lista.
El presupuesto se agotó mientras seguía enumerando relaciones.
Recibo de terminación (evidencia local) ·
Diagnóstico offline del prefijo (evidencia local).

El worker rechazó la terminación nativa y salió con código 1. El
supervisor registró `FAILED` y el adaptador publicó
`POSTFLIGHT_FAILED` porque la política de postflight exige una salida
limpia del proceso. MemoryGuard registró 115 muestras `OK` y el
postflight acreditó PID 0, cgroup retirado, cero procesos CUDA y
liberación de StageLease. El recibo distingue el fallo de terminación
de EOS prematuro, token vetado, OOM, timeout o fallo de liberación.
La validación semántica quedó sin ejecutar, incluidas citas,
polaridad, negaciones, incertidumbre y referentes. El prefijo se
conserva íntegro y no se completó.
Informe y huellas (evidencia local) ·
Recibo de systemd (evidencia local).

API, SSE en vivo y replay coincidieron con el estado persistido
`stopped/POSTFLIGHT_FAILED`. Permanecen íntegros los cuatro rankings
de 1.671 candidatos, la reserva E3 de 50, los nueve JPEG y los cuatro
recibos anteriores de StageLease. El supervisor se detuvo antes de la
admisión, del verificador geométrico y de la etapa visual. El contador
VLM fue cero y el fallback `no_admitted_visual_claim` quedó sin
aplicar. El Top-10 final, el agrupamiento y la comprobación de ese
cierre en Chromium y MapLibre siguen pendientes. El servidor privado
se cerró y se comprobó la disponibilidad de 8080.
Respuesta API (evidencia local) ·
Replay SSE (evidencia local) ·
Cierre de servicios (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-rendimiento-y-liberación"></a>

##### Rendimiento y liberación

| Medición | GB10 CUDA v5 | CPU, intento de 404 tokens | CPU v4, intento de 423 tokens |
|---|---:|---:|---:|
| Tokens de entrada y salida | 741 / 768 | 1.635 / 404 | 1.797 / 423 |
| Carga medida por el worker | 0,288917 s | 0,363130 s | 0,336691 s |
| Prefill hasta primer token, incluido el muestreo | 5,550763 s | 187,985398 s | 207,414019 s |
| Primer token desde `generate` | 5,535357 s | 187,988296 s | 207,416345 s |
| Decodificación tras primer token | 95,381857 s | 131,511100 s | 144,510017 s |
| Velocidad de decodificación | 8,041362 tokens/s | 3,064380 tokens/s | 2,920213 tokens/s |
| Generación total | 100,917214 s | 319,499396 s | 351,926362 s |
| Pared de la operación API | 144,098512 s | 374,992900 s | 407,984135 s |
| Terminación nativa | Límite de tokens, JSON incompleto | EOS | EOS |
| Terminal API | `POSTFLIGHT_FAILED` | `STOPPED_MEMORY` | `INVALID_F53_EVIDENCE` |

En CUDA, la verificación del checkpoint tardó 9,198800 s. El tramo
de preprocesamiento entre el mapeo de los pesos y el inicio de
prefill duró 1,872587 s e incluye configuración, tokenización,
preparación de la gramática y caché, y transferencia de la entrada.
La carga ATS mide el mapeo de pesos e instalación de parámetros.
La velocidad de generación con prefill fue 7,610198 tokens/s.
La vida del worker fue 117,996593 s. El monitor observó el cgroup
retirado 0,660101 s después de la salida del proceso y el postflight
cerró su última muestra a los 8,871786 s. La pared API se mide desde
la transición `osm` hasta la persistencia del terminal.

El pico del cgroup del worker fue 2.302.885.888 bytes según systemd.
Los pesos originales mapeados por ATS abarcaron 16.381.470.720 bytes.
Son medidas con ámbitos distintos. El rechazo temprano impidió
publicar el pico del asignador CUDA. El postflight sí acredita la
liberación de CUDA. Tiempos, memoria y referencias CPU (evidencia local).

Las tres mediciones corresponden a distintos prompts, esquemas y
longitudes de entrada y salida. Las dos salidas CPU llegaron a EOS
y la CUDA consumió el máximo. Las cifras sirven como referencias
por intento. La campaña conserva sus estimaciones de 64,29 h sin
reutilización y 24,90 h de reutilización ideal hasta disponer de
mediciones representativas de ejecuciones admitidas.

E3 queda abierto. La próxima tarea propuesta es diseñar y verificar
offline un contrato sucesor que reserve espacio para negaciones e
incertidumbres y limite relaciones redundantes con casos de
calibración. El resultado actual no permite anticipar cuántos
tokens habría necesitado para una extracción válida. Cualquier
operación adicional requiere autorización. La consolidación de los
cinco perfiles de IA en GB10, la independencia de vllm-docker y las
pruebas de robustez de F5.3 y DialogueVPR quedan después del cierre
funcional. OSM y agrupamiento conservan su ejecución objetivo en CPU.


<a id="04-integracion-ia-f53_e3_refinement_closure-contrato-v6-y-plan-cuda-sellado"></a>

#### Contrato v6 y plan CUDA sellado

<a id="04-integracion-ia-f53_e3_refinement_closure-auditoría-del-literal-v5"></a>

##### Auditoría del literal v5

El tokenizer original reprodujo el prefijo byte a byte a partir de los
768 IDs del recibo CUDA. La auditoría asignó cada token a la sección y
función con más caracteres en su tramo. Tres tokens cruzan un límite
entre funciones o secciones. En esos casos se conserva la asignación
por cobertura. Los resultados incluyen el formato y la coma final de
la salida incompleta. Auditoría por tokens (evidencia local).

| Zona generada | Citas `q` | Claves, espacios y sintaxis JSON | Otros valores e índices | Total |
|---|---:|---:|---:|---:|
| Raíz | 0 | 9 | 0 | 9 |
| Entidades | 239 | 99 | 15 | 353 |
| Relaciones | 204 | 128 | 74 | 406 |
| **Total** | **443** | **236** | **89** | **768** |

Las doce filas de `e` y las nueve de `r` son distintas como JSON.
Las nueve relaciones repiten la misma firma `left_of_observer(1,2)`
y copian literalmente una cita previa de las entidades. Son **204 tokens
de citas repetidas**, ya incluidos en los **406 tokens del bloque
relacional**. El testimonio carece de una afirmación de izquierda entre
esos referentes. Cambiar la cita no crea una relación nueva y ninguna
de esas nueve filas puede sustentar el refinamiento. El último token
deja esperando otro elemento de `r`. La gramática v5 exigía `n` y `a`
para aceptar el cierre, pero permitía que el prefijo consumiera el
presupuesto antes de visitarlas. Los recibos muestran la secuencia
elegida por el modelo y su efecto. La motivación interna del modelo
queda indeterminada.
Terminación y salida íntegra (evidencia local).

| Entidades v5, en orden | Evidencia conservable y utilidad geométrica vigente |
|---|---|
| e1, zona peatonal etiquetada `park` | La zona es un referente necesario. El literal carece de parque o plaza y de una declaración de contención que admita el selector. |
| e2 y e3, edificios y soportales | El conjunto edificado y sus soportales son observaciones distinguibles. Las citas de rasgos y usos de planta baja no establecen edificios adicionales ni una relación puntuable. |
| e4, pavimento y escasez de vegetación etiquetados `building` | Son rasgos del lugar. El tipo y la entidad generados carecen de apoyo. |
| e5, accesos a calles etiquetados `building` | La conexión entre área y calles es relevante como relación. La cita no identifica un edificio nuevo ni un cruce verificable. |
| e6 y e7, edificio destacado y contraste con los contiguos | El edificio destacado aporta un referente concreto. El contraste arquitectónico puede conservarse con su ancla y el antecedente acreditado. Carece de efecto en la puntuación OSM actual. |
| e8, calles estrechas y desembocadura | Las calles y el espacio son referentes. La llegada desde distintas direcciones puede conservarse como `unknown` interpretado. El literal carece de afirmación de intersección o lateralidad. |
| e9, forma del cruce negada | Debe conservarse la proposición negada con el cruce como objeto y con las calles como antecedente. El fragmento no afirma otro cruce ni la ausencia de calles. |
| e10, accesos cubiertos por arcos | Evidencia literal de accesos y su forma. Falta base para tipificar cada acceso como vía. |
| e11, muy poca vegetación | Observación cualitativa. Carece de selector automático vigente. |
| e12, árboles sin confirmar | Es una incertidumbre que debe permanecer en `a`. El testimonio carece de afirmación de existencia o ausencia de árboles. |

La política vigente considera contención explícita del observador en
parque o plaza bajo sus reglas de selector, revisión y cobertura.
Mantiene neutrales las relaciones `unknown`, interpretaciones, dudas y
referentes sin selector. El testigo E3 conserva un grupo de edificios,
el edificio destacado y las relaciones cartográficas distinguibles,
además de negación e incertidumbre. Sus tres relaciones quedan
`unverifiable`. El control independiente de contención sí aporta una
decisión `eligible` y conserva la deduplicación. El testigo de E3 solo
interviene en la prueba offline.
Decisiones de los controles (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-alternativas-y-contrato-seleccionado"></a>

##### Alternativas y contrato seleccionado

| Alternativa | Resultado del análisis |
|---|---|
| A. Orden | v6 abre `n` y `a` antes de las listas largas. `n` refiere por posición a entidad, atributo o relación declarados después. La expansión valida todas las referencias antes de admitir, incluidas las inversas de `a`. Reordenar v5 por sí solo habría dejado abiertas las listas largas al agotar la salida. |
| B. Reserva | El enforcer LMFE 0.11.3 se combina con un control de avance ASCII. Antes de empezar una fila reserva su anchura máxima, los mínimos restantes de `n` y `a`, los separadores, todos los cierres y un token para EOS. Cada token ordinario permitido añade al menos un carácter. Cuando la reserva impide expandir se puede cerrar con `z="x"`, que provoca rechazo global. |
| C. Representación | Las filas llevan códigos y rangos de piezas del testimonio. El runtime recupera cada cita exacta del turno original y verifica límites, referentes, atributos y topónimos. Los códigos de tipo y predicado reutilizan el vocabulario v5. Se conserva orientación opcional, atributos localizados, dos objetos para `between` y referencias de ambigüedad. |
| D. Cardinalidad | Los mínimos de polaridad derivan de los tramos léxicos detectados en el testimonio. `e` y `r` comparten capacidad y carecen de cuotas fijas elegidas sobre E3. Sus límites efectivos dependen de la anchura derivada del texto y el presupuesto restante. `o` expresa una única orientación. La admisión rechaza filas idénticas y verifica el número de objetos por relación y los índices reales del grafo. |
| E. Máximo total | Se seleccionaron 768 tokens incluido EOS. Las pruebas de capacidad y el testigo validado permiten conservar el techo existente. 1.024 reduce el margen a 57 posiciones, y 1.152 excede la capacidad calificada con este prompt. |

El esquema efectivo exige `n,a,e,t,r,o,z`. Las listas `n` y `a`
mantienen sus mínimos para cada testimonio. `t` lleva atributos con
entidad explícita. El decodificador controla orden, formas de fila y
cierre. Las citas se resuelven como rangos inclusivos y se proyectan
a los literales del contrato anterior. El supervisor valida unicidad
literal, coincidencia de turno, referencias y soporte del predicado
direccional. La admisión ordinaria conserva el rechazo global y
comprueba de nuevo que cada ámbito de negación o incertidumbre esté
anclado. Una salida puede ser sintácticamente completa con `z="x"`
o con referentes equivocados. Esos casos se rechazan antes de OSM.
La gramática controla la forma y el presupuesto. La interpretación
del modelo y la cobertura real de hechos siguen pendientes de
calificación. Una entrada con obligaciones fuera de capacidad queda
bloqueada en la preparación o el control de presupuesto.
[Implementación del contrato](../../../src/tfg_phase0/f53_budgeted_contract.py) ·
[Integración con admisión](../../../backend/atlas_api/dialogue_refinement.py) ·
[Integración con el worker](../../../scripts/qwen_gb10_ats_text.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-verificación-y-coste"></a>

##### Verificación y coste

El intérprete independiente, tokenizer original y LMFE instalado
reprodujeron cinco testigos completos con EOS 151645. Incluyen E3,
negaciones e incertidumbres múltiples, contención, dos participantes
y nombres, atributos, orientación y `between`. El control de E3 usa
**134 tokens JSON y un EOS**. Se rechazaron `n` o `a` ausentes o
vacías, cierre anticipado, JSON truncado, orden incorrecto, espacios
fuera de filas, fila sobredimensionada, EOS prematuro, ambos tokens
vetados y el prefijo histórico de 768 IDs. Los controles de semántica
rechazaron diana incorrecta, referencia inexistente, cruce de turno,
sujeto sin ancla, lateralidad inventada, duplicados y desbordamiento.
Los dos ensayos densos en `e` y `r` comprobaron el esquema y el cierre
en 758 y 749 pasos respectivamente, contando EOS y usando un token
por carácter. En ambos se bloqueó otra fila y se exigió `z="x"`.

Se verificaron máscaras y posición de decodificación con StaticCache
y tensores BF16 en CPU. CUDA permaneció oculta. La regresión de
Python pasó 97 pruebas dirigidas, incluidas las del supervisor y el
agrupamiento. Pytest se tomó de un entorno de pruebas local. La sonda y
el candidato de inferencia usaron el intérprete independiente sellado.
No se cargaron pesos ni se invocó generación con un modelo.
[Sonda reproducible](scripts/probe_f53_budgeted.py) ·
Resultados offline (evidencia local).

Con las mismas evidencias del testigo E3, el formato literal v5 usa
273 tokens con EOS y v6 usa 135. El prompt v6 agrupa índices de cuatro
piezas por turno. Esa presentación reduce la longitud efectiva de
1.567 a 1.058 tokens frente a etiquetar cada pieza. El prompt v5 del
intento anterior tenía 741 tokens efectivos. La diferencia de la
plantilla v6 es de 12 tokens e incluye los tres tokens especiales de
entrada. EOS ocupa una posición de salida dentro del máximo.

| Máximo de salida v6 con EOS | Capacidad requerida | Margen sobre 2.139 | Estado |
|---:|---:|---:|---|
| 640 | 1.698 | 441 | Cabe. Menos margen de generación para otros testimonios. |
| **768** | **1.826** | **313** | **Seleccionado.** |
| 1.024 | 2.082 | 57 | Cabe como cálculo. Queda fuera del techo operativo sellado. |
| 1.081 | 2.139 | 0 | Máximo teórico con esta entrada. |
| 1.152 | 2.210 | −71 | Excede la caché calificada. |

El intento CUDA v5 midió 5,550763 s hasta primer token, 95,381857 s
de decodificación, 8,041362 tokens/s, 100,917214 s de generación y
144,098512 s de pared. Aplicar esa tasa a la longitud del testigo
v6 da aproximadamente 16,7 s de decodificación. Es un cálculo
contrafactual basado en un testigo escrito a mano. El prefill,
la sobrecarga del enforcer y la longitud que producirá el modelo v6
siguen sin medición operativa.
Comparación con las mismas evidencias (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-alcance-pendiente-de-autorización"></a>

##### Alcance pendiente de autorización

- SHA-256 del alcance `0ccf314a7ef1bf6b4ebfc52d574c90e85b1b51f3eb857b0df9c5f570f389bade`.
- SHA-256 del plan nativo `2b2cce2df6b4096eff7a5833b5b0e68a4a504980f7bf0998033364226096ace7`.
- Operación `ID_LOCAL`.
- Perfil `gb10_ats_static`, NVIDIA GB10, Qwen3-8B original, BF16 y SDPA.
  El entorno independiente conserva PyTorch 2.11, Transformers 5.9,
  LMFE 0.11.3 y el lock de ruedas verificado.
- Entrada efectiva de 1.058 tokens. Salida máxima de 768 con EOS.
  Caché estática de 1.826 posiciones y margen de 313. Watchdog de 480 s.
- DQ56, StageLease, MemoryGuard, preflight vivo y postflight de cinco
  muestras. Un lanzamiento F5.3, cero reintentos, descargas y
  lanzamientos VLM en este expediente.
- El plan toma el snapshot E3 del intento CUDA v5. La reconstrucción
  volvió a comprobar los cuatro rankings de 1.671 candidatos, reserva de
  50, nueve JPEG, expediente del diálogo y cinco recibos históricos
  StageLease. El sello liga las salidas íntegras de 404, 423 y 768
  tokens y la sonda offline. La autorización del lanzamiento queda
  pendiente y el marcador de consumo está ausente.

Alcance sellado (evidencia local) ·
Reconstrucción verificada (evidencia local) ·
Sello independiente (evidencia local).

Después de una salida admitida, el alcance permite aplicar OSM con la
política vigente sobre los mismos 50 candidatos y registrar puntuación,
ranking y fallback visual `no_admitted_visual_claim` si sigue
habiendo cero claims admitidos. Después corresponden el Top-10,
agrupamiento, API, SSE, Chromium, MapLibre y la liberación de recursos.
Siguen pendientes la validación en GB10, los casos de calibración
F5.3 y DialogueVPR, la consolidación de los cinco perfiles de IA y el
resto de fases ya ordenadas en el ROADMAP. Las estimaciones de campaña
se mantienen hasta disponer de medidas operativas representativas.

<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v6"></a>

#### Resultado de la calificación CUDA v6

El titular autorizó un lanzamiento para el alcance
`0ccf314a7ef1bf6b4ebfc52d574c90e85b1b51f3eb857b0df9c5f570f389bade`.
La verificación previa reprodujo ese SHA-256, el plan nativo
`2b2cce2df6b4096eff7a5833b5b0e68a4a504980f7bf0998033364226096ace7`
y las huellas de los 41 archivos del plan. El preflight vivo fue
`PASS_NO_INFERENCE`. La operación `ID_LOCAL`
ejecutó un worker en NVIDIA GB10 con Qwen3-8B original, BF16, SDPA,
`gb10_ats_static`, el Python independiente y DQ56. Usó 1.058 tokens
de entrada y una caché de 1.826 posiciones sobre una capacidad
calificada de 2.139. El límite de salida fue 768 incluido EOS, con 313
posiciones de margen y watchdog de 480 s. La autorización se consumió
con un lanzamiento, cero reintentos y cero descargas. El recibo local
de autorización tuvo una vigencia operativa de una hora.
Alcance (evidencia local) ·
Informe cotejado (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-terminación-y-revisión-del-literal"></a>

##### Terminación y revisión del literal

El worker emitió **114 tokens de JSON y un EOS**. El JSON completo pasó
la sintaxis y el esquema de filas en la auditoría offline. El parser
llegó a estado aceptante y ofreció EOS `151645`, que fue el último ID.
La marca fue `z="c"`, con cero tokens vetados y presupuesto restante.
Las listas obligatorias contienen dos filas en `n` y una en `a`.
El recuento usa los IDs observados y el tokenizer original. Cada token
se asignó según la sección que cubre más caracteres, con desempate
por el primer carácter. Catorce tokens cruzaron límites de sección.

| Raíz | Negaciones `n` | Dudas `a` | Entidades `e` | Atributos `t` | Relaciones `r` | Orientación `o` | Marca `z` | EOS | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 22 | 10 | 18 | 28 | 18 | 0 | 2 | 1 | **115** |

```json
{"n":["r1:117-124","r1:131-135"],"a":["a:151-162"],"e":["e:117-124:117-124"],"t":["117:117-124:117-124:117-124"],"r":["a:117:117:117-124"],"o":[],"z":"c"}
```

La expansión del contrato compacto se detuvo en `t[0]` con
`unknown_reference`. El índice de entidad 117 está fuera de rango
porque `e` contiene una sola fila. La relación también usa 117
como sujeto y objeto. El worker conservó el literal y los IDs
antes de salir con código 1. El supervisor registró `FAILED` y
la API publicó `stopped/POSTFLIGHT_FAILED` porque la política
exige una salida limpia. La admisión semántica global del
supervisor quedó sin ejecutar. La auditoría offline reprodujo
el mismo rechazo y cotejó las referencias con el testimonio.

| Sección | Comprobación del contenido |
|---|---|
| `n[0]` | Las piezas 117–124 corresponden al tramo Unicode [675, 723) de Q2, «No forman un cruce convencional de cuatro calles». La cita conserva la negación factual. La diana `r1` codifica `behind` y sus referentes tampoco existen en el grafo. |
| `n[1]` | Las piezas 131–135 corresponden a [752, 790) de Q2, «distribuidos de manera irregular entre». El tramo carece de negación y reutiliza `r1`. |
| `a[0]` | Las piezas 151–162 corresponden a [874, 932) de Q3, «No puedo confirmar si hay árboles ni decir de qué tipo son». La fila conserva la duda literal en `a` con el código `ambiguous_reference`. |
| `e[0]` y `t[0]` | La entidad clasifica el tramo negado como monumento y lo usa como nombre propio. El atributo repite ese tramo como clave, valor y ancla de una entidad inexistente. |
| `r[0]` | El predicado `behind` carece de apoyo en la cita del cruce. |
| Redundancia | Las filas son distintas como cadenas. Hay repetición de la misma diana en `n` y reutilización injustificada de la negación como nombre y atributo. |

El rechazo corresponde a la integridad de referencias de la
extracción. Los recibos acreditan la terminación por EOS,
`z="c"`, ausencia de timeout y OOM, y preflight conforme.
Recibo del literal y de los IDs (evidencia local) ·
Auditoría de tramos y diagnósticos (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-coste-medido-y-comparación-histórica"></a>

##### Coste medido y comparación histórica

| Medición | GB10 CUDA v6 | GB10 CUDA v5 | CPU, 404 tokens | CPU v4, 423 tokens |
|---|---:|---:|---:|---:|
| Entrada / salida | 1.058 / 115 | 741 / 768 | 1.635 / 404 | 1.797 / 423 |
| Carga del worker | 0,258 s | 0,289 s | 0,363 s | 0,337 s |
| Verificación del checkpoint | 9,020 s | 9,199 s | — | — |
| Preprocesamiento desde el mapeo | 1,439 s | 1,873 s | — | — |
| Prefill hasta primer token, incluido muestreo | 4,606 s | 5,551 s | 187,985 s | 207,414 s |
| Primer token desde `generate` | 4,592 s | 5,535 s | 187,988 s | 207,416 s |
| Decodificación tras primer token | 13,280 s | 95,382 s | 131,511 s | 144,510 s |
| Velocidad de decodificación | 8,584 tokens/s | 8,041 tokens/s | 3,064 tokens/s | 2,920 tokens/s |
| Generación total | 17,873 s | 100,917 s | 319,499 s | 351,926 s |
| Pared de la operación API | 58,213 s | 144,099 s | 374,993 s | 407,984 s |
| Terminación nativa | EOS, referencia inválida | Límite, JSON incompleto | EOS | EOS |
| Terminal API | `POSTFLIGHT_FAILED` | `POSTFLIGHT_FAILED` | `STOPPED_MEMORY` | `INVALID_F53_EVIDENCE` |

La generación v6 produjo 85,0 % menos tokens que v5 y redujo
82,3 % la generación total y 59,6 % la pared API. Con respecto a
los intentos CPU, las reducciones fueron 71,5–72,8 % en salida,
94,4–94,9 % en generación y 84,5–85,7 % en pared. Incluido el
prefill, v6 produjo 6,434 tokens/s. Las comparaciones miden
intentos con contratos y salidas diferentes. El prompt real
v6 tiene 317 tokens más que v5. El control offline con las
mismas evidencias había reducido la representación de 273 a
135 tokens con EOS, un 50,5 %. Los 115 tokens reales describen
una extracción rechazada. Siguen vigentes las estimaciones de
64,29 h sin reutilización y 24,90 h de reutilización ideal a la
espera de cierres admitidos representativos.
Comparación offline (evidencia local) ·
Métricas v6 (evidencia local) ·
Referencias v5 y CPU (evidencia local).

El pico del cgroup del worker fue 1.637.163.008 bytes según systemd.
Los pesos originales mapeados por ATS abarcaron 16.381.470.720 bytes.
El pico del asignador CUDA quedó sin medición publicada porque
el rechazo impidió llegar a esa fase de telemetría. MemoryGuard
registró 33 muestras `OK`. El proceso vivió 32,560 s. Tras
la salida, las cinco muestras de postflight empezaron a los
0,125 s y terminaron a los 8,302 s. El recibo acredita PID 0,
cgroup retirado, cero procesos CUDA y liberación de StageLease.
El postflight global estuvo fuera de conformidad por el código
de salida del worker.
Recibo systemd (evidencia local) ·
Verificación de recursos (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-estado-operativo-de-e3"></a>

##### Estado operativo de E3

API, SSE en vivo y replay concordaron con el estado persistido
`stopped/POSTFLIGHT_FAILED`. Se cotejaron las huellas de los
cuatro rankings históricos de 1.671 candidatos, la reserva E3 de
50, los nueve JPEG y cinco recibos históricos de StageLease.
El rechazo detuvo el recorrido antes del verificador OSM. Quedan
pendientes las nuevas puntuaciones de los 50 candidatos, el
fallback visual `no_admitted_visual_claim`, el Top-10 final,
el agrupamiento y las comprobaciones en Chromium y MapLibre en
escritorio y móvil. El contador visual fue cero. La API privada
se cerró, se retiró su socket inerte y 8080 conservó el listener
y la respuesta de disponibilidad HTTP 200.
API (evidencia local) ·
SSE (evidencia local) ·
Cierre de servicios (evidencia local).

E3 y B-11 siguen abiertos. La autorización está consumida. Una
revisión offline de las referencias de entidad y los anclajes de
polaridad constituye la siguiente tarea propuesta y requiere
autorización. La consolidación y el resto de la secuencia del
ROADMAP siguen condicionados por el cierre de E3.

<a id="04-integracion-ia-f53_e3_refinement_closure-referencias-declaradas-y-anclas-de-polaridad-f53-v7"></a>

#### Referencias declaradas y anclas de polaridad F5.3 v7

<a id="04-integracion-ia-f53_e3_refinement_closure-diagnóstico-de-v6"></a>

##### Diagnóstico de v6

Cada fila de `e` declara tipo, tramo literal y nombre opcional.
La posición en la lista asigna `e1`, `e2` y los IDs sucesivos.
Las filas de `t` contienen índice de entidad, tramos de clave y valor
y tramo de evidencia. La expansión agrupa los atributos por entidad y
traduce los índices de `t` al orden final. Las filas de `r` contienen
predicado, sujeto, objetos y evidencia, con marco e interpretación
opcionales. Los participantes son posiciones en `e` o el observador
`0`. La negación refiere al índice de `e`, `t` o `r`. La ambigüedad
admite enlace opcional a `e` o `r`.

En v6, LMFE y la reserva ASCII conocían el formato y el avance por
listas. Los patrones numéricos usaban la anchura derivada del
testimonio. La máscara permitía un entero con esa forma y el expansor
comprobaba después que el índice existiera. Ambas piezas usaban los
mismos índices posicionales. La diferencia estaba en qué comprobaba
cada una. La muestra real tiene una única entidad, un atributo de
entidad 117 y una relación con 117 como sujeto y objeto. `117` es
además la primera pieza del tramo `117-124`, reutilizado como cita,
nombre, clave y valor. Es compatible con una confusión entre los dos
espacios de índices. La secuencia generada carece de información para
atribuirle una causa interna.

`n` abre con la cita exacta de la negación del cruce convencional,
ligada a `r1`. Esa fila codifica `behind` y el tramo carece de un
predicado de posición posterior. El segundo `n` vuelve a ligar
`r1` y cita `131-135`, un fragmento descriptivo sin negación.
El primer caso acredita un ancla textual con diana incorrecta.
El segundo falla incluso como ancla. `a` conserva la falta de
confirmación de árboles en `151-162`. Se reproduce el error
`unknown_reference` en la expansión de `t[0]`.
Salida y tramos archivados (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-contrato-elegido"></a>

##### Contrato elegido

| Mecanismo evaluado | Resultado |
|---|---|
| Enumerar IDs en un esquema previo al texto generado | El esquema desconoce cuántas entidades se declararán. Una cota previa solo limita la anchura del índice. |
| Asignar IDs determinísticamente | v6 ya asignaba IDs por posición. La combinación con una máscara dependiente del prefijo vincula el número a su lista real. |
| Referencias posicionales y enumeración en LMFE durante la decodificación | v7 lee `e,t,r,n,a,o,z`. Al abrir una fila de `t,r,n,a`, usa los recuentos de las listas previas para enumerar los índices permitidos. Los mismos patrones de fila se reutilizan con los valores concretos. |
| Filas autocontenidas | El referente se repite por tipo y mención en cada atributo o relación y la negación se adjunta a su propia fila. La representación reduce referencias posicionales y requiere resolver identidades por mención, repetir tramos en grafos relacionados y reescribir parte de la expansión. |

Con v7, LMFE restringe los enteros de atributos y participantes
a filas declaradas. Solo una relación puede usar `0` para el
observador. Los enlaces de `n` y `a` usan listas ya cerradas.
Los anclajes obligatorios se obtienen del detector léxico existente
y ocupan los primeros lugares de cada lista. `n` solo acepta rangos
de negación detectados. Una negación coordinada puede anclarse a más
de un hecho. `a` admite dudas ancladas y ambigüedades adicionales.
Se reserva el espacio para ambos mínimos desde el inicio. La gramática
permite declarar `_:Q` cuando el modelo carece de una diana
sustentada para una negación. La expansión rechaza esa salida con
`unresolved_negation`. El valor `117` del atributo jamás se
sustituye por un índice supuesto.

La expansión comprueba los tramos exactos, el turno, la presencia
literal del referente de atributos y relaciones, el solapamiento
de enlaces de ambigüedad, participantes repetidos y anclas duplicadas
de entidad. Examina marcadores del predicado y su presencia dentro
del tramo negado cuando corresponde. La validación global vuelve a
comprobar la polaridad y la admisión. La gramática garantiza la
existencia de la fila referida. La interpretación sigue siendo
responsabilidad del modelo y de la validación posterior. Referentes
ambiguos sin evidencia suficiente quedan fuera de admisión.
El detector cubre marcadores explícitos y tiene límites con
correferencia abierta, elipsis o negación implícita. Los marcadores
léxicos son condiciones de apoyo y quedan casos de interpretación
que requieren calificación real. OSM conserva sus selectores, pesos
y rechazo global. Los controles solo usan el testimonio de desarrollo
ya archivado y testimonios sintéticos.
[Gramática, expansión y reserva](../../../src/tfg_phase0/f53_budgeted_contract.py) ·
[Admisión posterior](../../../backend/atlas_api/dialogue_refinement.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-optimización-y-pruebas"></a>

##### Optimización y pruebas

| Testigo, tokens con EOS | v6 | v7 | Filas autocontenidas |
|---|---:|---:|---:|
| E3 | 135 | 135 | 166 |
| Negaciones e incertidumbres múltiples | 97 | 97 | 97 |
| Contención con una entidad | 38 | 38 | 38 |
| Cruce y relación egocéntrica | 67 | 67 | 75 |
| Atributo, orientación y `between` | 81 | 80 | 88 |
| Incertidumbre enlazada | — | 36 | 37 |
| Negación coordinada y atributo negado | — | 78 | 72 |

El tokenizer original midió los siete testigos y sus representaciones
alternativas. Las filas autocontenidas ahorraron seis tokens en un
control con negación coordinada, empataron en dos y usaron más tokens
en los otros cuatro. En E3, los referentes repetidos añadieron 31
tokens. Para v7 se conserva la representación compartida y la expansión
al contrato OSM existente. Se midió el tamaño de la alternativa como
comparación de formato.
Comparación reproducible (evidencia local).

Con LMFE 0.11.3 y el tokenizer original, los siete testigos llegaron
a EOS `151645` y fueron admitidos por la cadena local. Hubo 22
controles de rechazo del decodificador y 28 salidas rechazadas por
la validación aplicada offline, con solapamiento entre ambos conjuntos.
Los casos abarcan una y varias entidades, referencias existentes e
inexistentes, `between`, atributos, duplicados, negación coordinada,
duda, polaridad cruzada, alcance de negaciones, predicados sin respaldo,
JSON truncado y EOS prematuro. Tras un prefijo de atributo `1`
con una sola entidad, LMFE ofreció el separador y vetó todos los
dígitos. El literal v6 reordenado se bloqueó al introducir `117`.
Los casos densos de entidades y relaciones agotaron la reserva y
cerraron con `z="x"` y EOS en 746 y 749 pasos de un carácter. La
expansión rechaza la marca. Se reprodujeron el prompt, IDs, caché
y controles sellados de v6. Pasaron 133 pruebas de regresión.
Se utilizaron máscaras y tensores CPU para verificar la caché, con
CUDA oculta, cero cargas de modelo y cero llamadas a generación.
Controles y prueba de LMFE (evidencia local) ·
Regresión (evidencia local).

Los 115 tokens reales de v6 y los 17,873 s de generación siguen
siendo medidas históricas de un intento rechazado. El testigo v7
de 135 tokens acredita el coste de representar las mismas evidencias
de control. La longitud y latencia operativas v7 quedan pendientes
de inferencia autorizada. El prompt efectivo v7 tiene 37 tokens menos
que v6. Las estimaciones de campaña siguen vigentes.
[Contabilidad histórica](#04-integracion-ia-f53_e3_refinement_closure-coste-medido-y-comparación-histórica).

<a id="04-integracion-ia-f53_e3_refinement_closure-causas-de-fallo-y-cierre"></a>

##### Causas de fallo y cierre

`POSTFLIGHT_FAILED` en v6 conserva el efecto de salida 1 del worker
sobre la política de cierre. DQ56 verificó la liberación y la guarda
de memoria. El recibo de expansión contiene la causa del rechazo.
Para v7, si el cierre, el monitor y la vinculación del recibo a la
operación están verificados, el adaptador publica la causa comprobable.

| Situación | Código futuro |
|---|---|
| Terminación inválida o tokens vetados | `F53_GENERATION_FAILED` |
| Sintaxis JSON o esquema inválidos | `F53_OUTPUT_INVALID` |
| Índice inexistente en la expansión | `F53_INVALID_REFERENCE` |
| Otro fallo de expansión, incluido desbordamiento | `F53_EXPANSION_FAILED` |
| Rechazo de la admisión semántica global | `INVALID_F53_EVIDENCE` |
| Fallo de worker con cierre acreditado y sin recibo de generación | `F53_WORKER_FAILED`, con causa interna indeterminada |
| Fallo de preflight, memoria, plazo o comprobación de liberación | Códigos vigentes, con prioridad sobre el diagnóstico de contenido |
| Postflight no conforme sin causa de contenido acreditada | `POSTFLIGHT_FAILED` |

La política de postflight conserva sus criterios. El nuevo diagnóstico
mantiene el estado operativo detenido y la liberación se acredita
por sus propios recibos. Los estados CPU y CUDA históricos se cotejaron
con los sellos existentes.
[Clasificación futura](../../../backend/atlas_api/dialogue_refinement_native.py) ·
[Regresión de clasificación](../../../fases/05_experimentos/Extractor_Evidencias/tests/test_f53_grounded_failure.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-alcance-cuda-v7-reconstruido-offline"></a>

##### Alcance CUDA v7 reconstruido offline

| Parámetro | Valor |
|---|---|
| Operación | `ID_LOCAL` |
| SHA-256 del alcance | `7ec0645766c7565bfc4247be2ab57d6f415c314f74efa9d9cf872caee4caf831` |
| SHA-256 del plan nativo | `d98bd9f03da8ed1a74dbde9aae8789a855bf23a66d032f20da9a401429d9fc83` |
| Modelo y perfil | Qwen3-8B original, NVIDIA GB10, BF16, SDPA, `gb10_ats_static` |
| Entrada y salida máxima | 1.021 tokens efectivos y 768 tokens de salida incluido EOS |
| KV estática | 1.789 posiciones sobre 2.139 calificadas, margen 350 |
| Entorno | Python AArch64 independiente, PyTorch 2.11, Transformers 5.9, LMFE 0.11.3 |
| Supervisión | DQ56, StageLease, MemoryGuard, preflight vivo pendiente, postflight de cinco muestras, watchdog 480 s |
| Cupo autorizado por solicitar | Un lanzamiento, cero reintentos o descargas, cero VLM para el expediente visual actual |

Se reconstruyó el plan y se verificaron sus 42 archivos, el snapshot
E3, las puntuaciones de los cuatro rankings de 1.671 candidatos,
Q1–Q3 y sus respuestas, el Top-50, los nueve JPEG y seis recibos de
StageLease. Permanecen íntegras las salidas y los estados históricos.
Se archivaron copias con hash original de las siete fuentes v6
editadas para integrar v7. El marcador de consumo y el socket
activo están ausentes. El expediente está pendiente de autorización
expresa y preflight vivo.
Alcance sellado (evidencia local) ·
Reconstrucción verificada (evidencia local) ·
Comprobación de custodia (evidencia local).

E3 conserva su bloqueo de admisión real. Una extracción admitida
habilitará la política OSM sobre los mismos 50 candidatos y la etapa
visual condicionada, el Top-10, agrupamiento, API, SSE, Chromium
y MapLibre. Los perfiles ordinarios y la campaña conservan las
dependencias del ROADMAP.

<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v7"></a>

#### Resultado de la calificación CUDA v7

El titular autorizó un lanzamiento para el alcance
`7ec0645766c7565bfc4247be2ab57d6f415c314f74efa9d9cf872caee4caf831`.
La reconstrucción previa reprodujo el alcance y el plan nativo
`d98bd9f03da8ed1a74dbde9aae8789a855bf23a66d032f20da9a401429d9fc83`.
El preflight vivo fue `PASS_NO_INFERENCE`. La operación
`ID_LOCAL` ejecutó un worker en NVIDIA GB10
con Qwen3-8B original, BF16, SDPA, `gb10_ats_static`, Python independiente
y DQ56. Las 1.789 posiciones KV se reparten entre 1.021 tokens efectivos
de entrada y 768 posibles de salida incluido EOS. Quedaron 350 de margen
sobre la capacidad calificada de 2.139. El watchdog fue de 480 s.
El recibo local fijó una hora de vigencia. Se consumió la autorización
con un lanzamiento, cero reintentos y cero descargas.
Alcance (evidencia local) ·
Informe cotejado (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-terminación-y-admisión-1"></a>

##### Terminación y admisión

La generación emitió **42 tokens de JSON y un EOS**. El JSON completo
pasó sintaxis y esquema de filas. El parser alcanzó estado aceptante y
ofreció EOS `151645`, que fue el último ID. Se comprobaron `z="c"`,
cero vetos y presupuesto restante. El tokenizer original reconstruyó
el literal byte a byte. LMFE reprodujo todos los IDs permitidos sin
cargar pesos ni comenzar otra inferencia.

| Raíz | Entidades `e` | Atributos `t` | Relaciones `r` | Negación `n` | Duda `a` | Orientación `o` | Marca `z` | EOS | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 19 | 0 | 0 | 0 | 10 | 11 | 0 | 2 | 1 | **43** |

La asignación toma la sección que cubre más caracteres de cada token
y usa su primer carácter en caso de empate. Las claves y los
separadores entre valores pertenecen a la raíz. Catorce tokens
cruzaron límites de sección.

```json
{"e":[],"t":[],"r":[],"n":["_:117-124"],"a":["a:151-162"],"o":[],"z":"c"}
```

| Comprobación | Resultado |
|---|---|
| Entidades, atributos, relaciones y referencias | Las tres listas están vacías. La salida carece de referentes evaluables, atributos y relaciones. No se observan IDs numéricos inexistentes ni relaciones inventadas. |
| Negación `n[0]` | Las piezas 117–124 son [675, 723) de Q2, «No forman un cruce convencional de cuatro calles». El ancla es exacta y `_` declara que quedó sin diana. La proposición negada no queda representada en el grafo. |
| Incertidumbre `a[0]` | Las piezas 151–162 son [874, 932) de Q3, «No puedo confirmar si hay árboles ni decir de qué tipo son». El literal conserva la duda con `ambiguous_reference`, sin afirmar ni negar la presencia de árboles. |
| Admisión global | La expansión rechazó `n[0]` con `unresolved_negation`. El validador semántico global quedó sin ejecutar. |

Con `e,t,r` vacías, la máscara permitió únicamente `_` al empezar la
diana de la primera negación y exigió su tramo exacto. El motivo por
el que el modelo cerró vacías las tres listas sigue indeterminado. El
worker salió con código 1. El supervisor registró `FAILED` y la API
publicó `stopped/F53_EXPANSION_FAILED` con detalle
`unresolved_negation`. El terminal distingue la causa de expansión
de agotamiento, fallo de generación, índice inválido, desacuerdo
semántico posterior, OOM, timeout o falta de liberación.
Recibo literal (evidencia local) ·
Verificación de tokens y anclas (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-rendimiento-y-liberación-1"></a>

##### Rendimiento y liberación

| Medición | CPU histórico | CPU v4 | CUDA v5 | CUDA v6 | CUDA v7 |
|---|---:|---:|---:|---:|---:|
| Tokens entrada / salida | 1.635 / 404 | 1.797 / 423 | 741 / 768 | 1.058 / 115 | **1.021 / 43** |
| Carga del worker | 0,363 s | 0,337 s | 0,289 s | 0,258 s | **0,275 s** |
| Verificación de checkpoint | — | — | 9,199 s | 9,020 s | **9,190 s** |
| Preprocesamiento desde el mapeo | — | — | 1,873 s | 1,439 s | **1,453 s** |
| Prefill hasta primer token, incluido muestreo | 187,985 s | 207,414 s | 5,551 s | 4,606 s | **4,306 s** |
| Primer token desde `generate` | 187,988 s | 207,416 s | 5,535 s | 4,592 s | **4,296 s** |
| Decodificación tras primer token | 131,511 s | 144,510 s | 95,382 s | 13,280 s | **4,996 s** |
| Velocidad de decodificación | 3,064 tokens/s | 2,920 tokens/s | 8,041 tokens/s | 8,584 tokens/s | **8,407 tokens/s** |
| Generación total | 319,499 s | 351,926 s | 100,917 s | 17,873 s | **9,292 s** |
| Pared API desde el inicio de F5.3 hasta el terminal | 374,993 s | 407,984 s | 144,099 s | 58,213 s | **50,622 s** |
| Resultado | `STOPPED_MEMORY` | `INVALID_F53_EVIDENCE` | Límite de tokens | `unknown_reference` | **`unresolved_negation`** |

Frente a v6, la salida fue 62,6 % más corta, la generación tardó
48,0 % menos y la pared API bajó 13,0 %. La tasa de decodificación
pasó de 8,584 a 8,407 tokens/s. El menor tiempo de generación
acompaña una salida mucho más corta y semánticamente incompleta.
Los contratos y las longitudes difieren entre intentos. El testigo
offline de 135 tokens acredita el coste de representar un conjunto
de evidencias controlado. Las estimaciones de campaña siguen en
64,29 h sin reutilización y 24,90 h de reutilización ideal, a la
espera de cierres admitidos representativos.
Comparación de intentos (evidencia local).

El pico del cgroup del worker fue **1.634.623.488 bytes** según systemd.
Los pesos originales mapeados por ATS abarcaron 16.381.470.720 bytes.
El pico del asignador CUDA quedó sin medición publicada porque el
rechazo ocurrió antes del recibo final del worker. MemoryGuard
registró 26 muestras `OK`. El worker vivió 24,313 s. Las cinco
muestras de postflight empezaron 0,813 s después de su salida y
terminaron a los 8,970 s. El postflight quedó fuera de conformidad
por la salida 1, con liberación completa acreditada por PID 0,
cgroup retirado, cero procesos CUDA y StageLease libre.
Recibo systemd (evidencia local) ·
Informe funcional (evidencia local).

API, SSE vivo y replay coincidieron con el estado persistido
`stopped/F53_EXPANSION_FAILED`. Permanecen íntegros los cuatro
rankings de 1.671 candidatos, la reserva E3 de 50, los nueve JPEG
y seis recibos históricos de StageLease. El rechazo ocurrió antes
de evaluar la geometría OSM. Quedan pendientes sus puntuaciones y
ranking, la aplicación de la política visual con su fallback
condicional, Top-10 final, agrupamiento y las comprobaciones en
Chromium y MapLibre para escritorio y móvil. Se registraron cero
inferencias VLM. Cerró la API privada y 8080 conservó el listener
y respondió HTTP 200.
API (evidencia local) ·
SSE (evidencia local) ·
Cierre de servicios (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-propuesta-de-contrato-ajustado-a-las-evidencias-de-osm"></a>

##### Propuesta de contrato ajustado a las evidencias de OSM

La etapa toma las decisiones `eligible` y solo asigna peso positivo
a `inside`. El selector automático del modelo busca una contención
explícita del observador, ligada a la mención literal del área, y
veta los referentes negados o con atributos. También se abstiene
cuando la extracción del modelo contiene negaciones. La fuente
determinista independiente usa su criterio vigente de oración
afirmativa inequívoca y pasa por las mismas comprobaciones de
geometría. Las negaciones, las dudas y sus referentes cumplen una
función de admisión y custodia. En el testigo E3 admitido offline,
las tres relaciones eran neutrales. El control de contención
sí produjo una decisión elegible.
[Etapa y pesos](../../../backend/atlas_api/dialogue_refinement.py) ·
Controles de admisión (evidencia local).

Evaluar offline una representación por evidencia con dos usos:

1. Para las afirmaciones que puedan activar el selector vigente,
   emitir conjuntamente el predicado, la clase y mención del área,
   el nombre literal si aplica y el tramo de la afirmación. Preservar
   los atributos que intervienen en un veto y los controles de
   revisión, corrección y deduplicación.
2. Para negaciones y dudas, proveer los rangos léxicos existentes
   antes de la generación. Pedir el hecho negado y sus participantes
   por tramos, o registrar explícitamente una diana sin resolver.
   El expansor asignaría los IDs a partir de las menciones ya
   comprobadas y reconstruiría el contrato ordinario. La validación
   seguiría rechazando globalmente las negaciones sin resolver,
   las interpretaciones sin sustento y el desbordamiento.
   La incertidumbre conservaría su alcance y neutralidad.

Reducir el grafo que el modelo tiene que declarar por adelantado
elimina la dependencia que se observa en v7. El recorte de alcance
debe demostrar equivalencia antes de adoptarse. La variante
autocontenida que repetía todos los participantes del grafo costó 166
tokens frente a 135 en el testigo E3. Una comparación nueva debería
medir el efecto de emitir solo las evidencias que intervienen en
admisión, veto, selección y auditoría. Los controles deben incluir
contención afirmativa, negación de existencia, negación de una
relación con antecedente en el mismo turno, negación coordinada,
duda, correcciones y ambigüedad irresoluble. Cotejar los selectores
y decisiones, la igualdad de puntuaciones y orden para entradas
admitidas, y el rechazo de los controles inválidos.

Esta es una propuesta para revisión. No se preparó un sucesor.
E3 y B-11 siguen abiertos y la autorización v7 está consumida.
La consolidación CUDA y el resto de la secuencia del ROADMAP
conservan su dependencia del cierre.

<a id="04-integracion-ia-f53_e3_refinement_closure-filas-autocontenidas-f53-verificadas-offline"></a>

#### Filas autocontenidas F5.3 verificadas offline

La gramática de v7 permitía cerrar las listas de participantes vacías.
Después exigía el tramo de la negación del cruce, pero solo podía ofrecer
`_` como diana. La salida de 43 tokens reprodujo la negación y la duda
sobre los árboles. El hecho negado quedó sin identificar y provocó el
rechazo global. El motivo por el que Qwen omitió las listas sigue sin
determinarse.

<a id="04-integracion-ia-f53_e3_refinement_closure-uso-ordinario-de-las-evidencias"></a>

##### Uso ordinario de las evidencias

| Paso | Información utilizada |
|---|---|
| Extracción | Menciones, nombres literales, atributos, participantes, predicados, marco, orientación, negaciones e incertidumbre. Se conservan las citas y el turno. |
| Admisión | Esquema, respaldo literal, alcance de polaridad, referente, predicado, revisiones y deduplicación. Una negación sin resolver invalida la salida completa. |
| Selectores | La revisión automática de Qwen exige contención explícita del observador, área admitida y respaldo literal. Cualquier negación en la extracción del modelo impide su selector automático. Atributos, referente negado, incertidumbre y revisiones pueden vetar la evidencia. La fuente literal independiente conserva sus propias reglas y su reconciliación. |
| Geometría | Solo se consultan las afirmaciones `eligible`, con sus selectores y el catálogo regional F3 en EPSG:25830. La reserva de 50 determina las celdas que se evalúan. |
| Puntuación | La política ordinaria asigna peso 1,0 a `inside` elegible, con modo positivo, beta 0,1 y cobertura mínima 0,5. El modo conserva la neutralidad de hechos fuera de cobertura o sin verificación. |
| Trazabilidad y calibración | Se guardan citas, decisiones, negaciones, dudas, vetos y relaciones fuera del selector automático. El marco, la orientación y las relaciones no elegibles quedan disponibles para revisión. El verificador conserva sus predicados y operaciones geométricas. |

El contrato de generación conserva las evidencias necesarias para
calibrar predicados y vetos. Recortar la extracción a contención y
polaridad dejaría fuera relaciones, atributos y marco de referencia.
En E3, una salida limitada a las dos anclas conservaría el fallback
ordinario y perdería dos relaciones neutrales del testigo completo.
Se mantuvo la capacidad de representarlas con el mismo vocabulario y
el mismo adaptador de revisión.

<a id="04-integracion-ia-f53_e3_refinement_closure-representación-elegida"></a>

##### Representación elegida

Una fila de negación declara su cita y la entidad, el atributo o la
relación negada. Una relación declara el predicado, sus participantes
por tipo y tramo literal, y el tramo del hecho. El número 0 designa al
observador. El contrato permite adjuntar un nombre literal y conserva
el marco y el indicador de interpretación. Las dudas van en `a` y
pueden incluir la mención o la relación a la que se refieren. Las filas
`e` se reservan para menciones sueltas.

El código local reconstruye citas y offsets, asigna IDs, reúne
menciones idénticas y expande al contrato común antes de invocar los
validadores existentes. Exige coincidencia de metadatos cuando varias
filas comparten una mención. Rechaza definiciones incompatibles, filas
duplicadas, polaridad duplicada, referencias fuera de evidencia,
tramos que cruzan turnos y predicados sin respaldo según los controles
vigentes. Las citas repetidas en el testimonio siguen sujetas al
resolutor literal común.
[Contrato](../../../src/tfg_phase0/f53_self_contained.py) ·
[Gramática y expansión compartida](../../../src/tfg_phase0/f53_budgeted_contract.py).

La gramática exige participantes dentro de cada fila y reserva espacio
para anclas, filas completas, cierre y EOS. Cuando falta un hecho
obligatorio, solo deja cerrar con `z="x"`, que el worker rechaza.
Una fila de negación carece de sintaxis para una diana vacía. La
validación del expansor también rechaza una salida completa vacía
o con una obligación incumplida si se recibe fuera del decodificador.

| Estado | Tratamiento |
|---|---|
| Hecho interpretado y verificable | El flujo vigente lo somete a admisión, verificador y política de pesos. |
| Hecho interpretado sin verificación geométrica | Conserva participantes y la proposición literal. El predicado `unknown` permite conservar un vínculo expreso fuera del vocabulario, con resultado geométrico neutro. Así se representó la negación del cruce en el testigo de E3. |
| Incertidumbre del observador | Se conserva su alcance literal en `a`, sin afirmar ni negar el hecho. |
| Evidencia inválida | Se rechaza en el control de formato, expansión o admisión, según la causa. |
| Negación sin resolver | Se rechaza globalmente como `unresolved_negation`. |
| Información no mencionada | Queda ausente. |

<a id="04-integracion-ia-f53_e3_refinement_closure-equivalencia-y-alcance-de-la-validación"></a>

##### Equivalencia y alcance de la validación

Los diez testigos admitidos coincidieron con v7 en entidades,
atributos, referentes, predicados, orientación, negaciones, dudas,
selectores y decisiones de admisión con sus vetos. Se cotejaron por
mención y rol porque los IDs internos se asignan por orden de
expansión. Los controles incluyen menciones sueltas, contención,
múltiples entidades, relaciones espaciales, `between`, atributos,
orientación, duda ligada, negación coordinada y vetos por atributo
y corrección.

Se reprodujo la etapa ordinaria de OSM sobre dos reservas históricas,
con F3 local y la política vigente:

- **E0 ordinario.** Coincidieron la afirmación elegible, el selector
  evaluado, las evidencias geométricas y las 50 puntuaciones OSM y
  combinadas. Hubo cuatro ajustes efectivos, con el mismo Top-50,
  Top-10 y ausencia de fallback. La reproducción usa la afirmación
  elegible del archivo. Tres relaciones neutrales de aquella salida
  literal carecen de su referente en la cita según el control
  introducido en v7 y quedan en el expediente original.
- **E3.** Los testigos v7 y de filas conservaron tres decisiones
  neutrales, cero afirmaciones elegibles, las mismas 50 puntuaciones
  y el orden exacto del Top-50 y Top-10. El fallback OSM fue
  `no_eligible_osm_claim`. La reproducción de la política visual con
  ese testigo obtuvo `no_admitted_visual_claim` y cero llamadas a VLM.

El cotejo mide compatibilidad del adaptador con evidencias equivalentes.
La cobertura del extractor automático sigue pendiente de una salida
real. Las máscaras protegen estructura, citas obligatorias y tamaño.
El modelo aún puede elegir un referente equivocado dentro de un tramo,
omitir un hecho opcional o equivocarse sobre una coordinación. Los
detectores vigentes de polaridad y los vetos conservan su alcance.
El expediente E3 sigue detenido en el terminal histórico de v7.
Controles y cotejo OSM (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-comparación-de-representaciones"></a>

##### Comparación de representaciones

Las longitudes usan el tokenizer original y la plantilla del worker.
Las salidas son testigos del expediente E3 con EOS incluido y se
comparan por contenido equivalente, salvo la alternativa de polaridad.

| Representación | Entrada | Salida con EOS | Referencias a otras filas | Decodificación y trazabilidad |
|---|---:|---:|---:|---|
| Literal completa | 790 | 593 | 7 | Copia citas y genera IDs. Repite tramos largos en los hechos. |
| Literal compacta v5 | 741 | 273 | 7 | Genera citas e índices. El intento histórico agotó la salida antes de las listas de polaridad. |
| Compacta v6 | 1.058 | 135 | 7 | Reserva presupuesto y comprueba índices después de generar. |
| Compacta v7 | 1.021 | 135 | 7 | Acota índices a filas previas. Una diana vacía sigue siendo generable. |
| Filas autocontenidas | **976** | **124** | **0** | Incluye participantes y polaridad en la fila. El código asigna IDs tras verificar sus tramos. |
| Solo polaridad, comparación | 976 | 69 | 0 | Conserva las anclas de E3 y pierde sus otras evidencias. |

El diseño inicial de filas con menciones repetidas había costado
166 tokens. La variante elegida incluye cada mención dentro de la
evidencia que la utiliza y reserva la lista de entidades autónomas
para menciones sueltas. Se priorizó que la negación pueda interpretarse,
que el grafo se expanda de forma determinista y que se conserve el
material de calibración. El coste en tokens varía con la cantidad
de participantes compartidos. Como referencia de latencia, a 8,4
tokens/s los 11 tokens de diferencia frente al testigo v7 equivalen
a unos 1,3 s de decodificación. La medición operativa sigue pendiente.
Tokenización, máscaras y tiempos offline (evidencia local).

| Intento histórico | Generación | Pared API |
|---|---:|---:|
| CPU histórico | 319,499 s | 374,993 s |
| CPU v4 | 351,926 s | 407,984 s |
| CUDA v5 | 100,917 s | 144,099 s |
| CUDA v6 | 17,873 s | 58,213 s |
| CUDA v7 | 9,292 s | 50,622 s |

Los 43 tokens de la salida real v7 explican parte de su menor tiempo.
La salida fue rechazada y sigue sin acreditar una mejora funcional.
Se conservan 64,29 h sin reutilización y 24,90 h de reutilización
ideal como estimaciones de campaña hasta disponer de extracciones
admitidas y representativas.

<a id="04-integracion-ia-f53_e3_refinement_closure-decodificador-presupuesto-y-alcance-supervisado"></a>

##### Decodificador, presupuesto y alcance supervisado

Se comprobó la ruta de decodificación del worker en el Python AArch64
independiente con CUDA oculta, PyTorch 2.11.0, Transformers 5.9.0,
LMFE 0.11.3 y el tokenizer original de Qwen3-8B. Se usaron tensores
CPU para comprobar la caché estática. Los diez testigos
pasaron todas las máscaras, el control de terminación y EOS
`151645`. Se verificó el rechazo de diez controles de decodificación
y veinte salidas en expansión o admisión, con solapamiento entre
ambos grupos. Se reprodujeron el agotamiento de v5, el índice
inexistente de v6 y la negación incompleta de v7 mediante sus salidas
archivadas y controles del mecanismo correspondiente.

El control denso cerró con `z="x"` y EOS en 753 posiciones al emitir
un carácter por token. Con la reserva conservadora de filas, el
testigo E3 llegó a EOS con presupuestos de 512 y 768 posiciones.
Los presupuestos de 128, 192 y 256 quedaron fuera de los límites
aceptados por la gramática para el testigo completo. Se mantiene el
presupuesto de 768. Pasaron 133 pruebas de regresión. Las cargas
de pesos, inferencias y descargas fueron cero.
Regresión (evidencia local) ·
Sonda (evidencia local).

| Parámetro | Valor |
|---|---|
| Operación | `ID_LOCAL` |
| SHA-256 del alcance | `68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0` |
| SHA-256 del plan nativo | `bb0bac0276e0e19f33666da08aec1ae0c02150cc6d325531aaac6b3b137688f2` |
| Perfil | Qwen3-8B original, NVIDIA GB10, BF16, SDPA, `gb10_ats_static` |
| Presupuesto | 976 de entrada efectiva y 768 de salida incluidos EOS |
| Caché KV | 1.744 posiciones, 45 menos que v7. Capacidad calificada de 2.139 y margen de 395. |
| Supervisión | DQ56, StageLease, MemoryGuard, preflight vivo pendiente, watchdog 480 s y postflight de cinco muestras cada 2 s |
| Límites | Un lanzamiento F5.3, cero reintentos, descargas o lanzamientos visuales para el expediente sellado |

Se preparó con `--self-contained-rows` y se reconstruyó con
`verify`. Coincidieron 39 activos del plan, los IDs efectivos,
la selección local de imágenes y la capacidad KV. Se cotejaron 616
archivos históricos, siete recibos de StageLease y los hashes
de E0–E3, las puntuaciones de los cuatro rankings de 1.671
candidatos, Q1–Q3 con sus respuestas, el Top-50 y los nueve JPEG.
Se conservaron copias con hash original de los cinco archivos
v7 afectados por la integración. El alcance está sin consumir y el
servicio privado permanece detenido.
Alcance (evidencia local) ·
Reconstrucción (evidencia local) ·
Custodia (evidencia local).

Se requiere autorización expresa sobre ese SHA-256 antes de una
inferencia. El lanzamiento condicionado empieza con preflight vivo.
Si F5.3 es admitida, la continuación aplica OSM y la política
visual al Top-50 histórico. Después publica el Top-10 final y el
agrupamiento y comprueba API, SSE vivo y replay, Chromium, MapLibre
y la liberación de recursos. El rechazo detiene la continuación.
La autorización singular y el preflight siguen pendientes.

<a id="04-integracion-ia-f53_e3_refinement_closure-resultado-en-gb10-con-filas-autocontenidas"></a>

#### Resultado en GB10 con filas autocontenidas

El titular autorizó un lanzamiento para el SHA-256
`68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0`.
Se reconstruyó el plan nativo
`bb0bac0276e0e19f33666da08aec1ae0c02150cc6d325531aaac6b3b137688f2`
antes del lanzamiento. El preflight vivo fue `PASS_NO_INFERENCE`.
DQ56 inició una vez la operación `ID_LOCAL`
con Qwen3-8B original, CUDA en NVIDIA GB10, BF16, SDPA,
`gb10_ats_static`, Python independiente y watchdog de 480 s.
Usó 976 tokens efectivos de entrada y un máximo de 768 de salida.
La caché estática reservó 1.744 posiciones sobre las 2.139 calificadas,
con 395 de margen. Quedó consumida la autorización, con cero
reintentos, descargas e inferencias VLM.
Cotejo previo (evidencia local) ·
Informe funcional (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-salida-y-causa-del-rechazo"></a>

##### Salida y causa del rechazo

```json
{"n":["117-124:e:c@117-124"],"a":["a:151-162"],"e":["a@117-124"],"t":[],"r":[],"o":[],"z":"c"}
```

La salida contiene 60 tokens de JSON y un EOS `151645`. El parser
llegó a estado aceptante y todas las máscaras del decodificador
permitieron la secuencia, con cero tokens vetados y sin
desbordamiento. El tokenizer original y LMFE reprodujeron el literal
offline en el entorno independiente, con CUDA oculta. El JSON
satisface el esquema estructural de filas.

| Raíz | Negación `n` | Duda `a` | Entidad `e` | Atributo `t` | Relación `r` | Orientación `o` | Cierre `z` | EOS | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 18 | 20 | 10 | 10 | 0 | 0 | 0 | 2 | 1 | **61** |

Se atribuye cada token a la sección con mayor número de caracteres.
En empate se usa la sección de su primer carácter. Las claves y los
separadores entre valores pertenecen a la raíz. Catorce tokens cruzan
un límite de sección.

| Fila | Cotejo con el testimonio |
|---|---|
| `n[0]` | Las piezas 117–124 son [675, 723) de Q2, «No forman un cruce convencional de cuatro calles». La cita coincide. La salida representa una supuesta negación de existencia de una iglesia (`e:c@117-124`). La frase niega que las calles formen ese tipo de cruce. |
| `e[0]` | `a@117-124` asigna el tipo puente al mismo tramo. El testimonio no menciona un puente ni una iglesia en esa frase. El expansor rechazó el ancla compartida con tipos incompatibles mediante `conflicting_entity_anchor`. |
| `a[0]` | Las piezas 151–162 son [874, 932) de Q3, «No puedo confirmar si hay árboles ni decir de qué tipo son». La fila conserva la duda como `ambiguous_reference` sin afirmar ni negar la presencia de árboles. |
| Cobertura | La salida carece del antecedente «Las calles» como participante, del cruce como referente y del predicado de formación. Tampoco representa las otras menciones cartográficas del testimonio, como el espacio peatonal y los edificios. |

El conflicto es el primer error observado y detuvo la expansión
antes de producir un grafo admitido o asignar identificadores finales.
La elección de una negación de entidad también es incorrecta por sí
misma. El marcador «No forman» describe una relación y la comprobación
literal de negaciones de existencia no reconoce ese marcador como tal.
Eliminar la fila duplicada dejaría ese error de interpretación.
La admisión semántica global quedó sin ejecutar. El worker salió
con código 1 y el supervisor registró `FAILED`. API, SSE vivo y
replay coincidieron con `stopped/F53_EXPANSION_FAILED` y su detalle.
Literal de F5.3 (evidencia local) ·
Diagnóstico reproducido (evidencia local) ·
API (evidencia local) ·
SSE (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-tiempos-y-recursos"></a>

##### Tiempos y recursos

| Intento | Generación | Pared API | Resultado |
|---|---:|---:|---|
| CPU histórico | 319,499 s | 374,993 s | `STOPPED_MEMORY` |
| CPU v4 | 351,926 s | 407,984 s | `INVALID_F53_EVIDENCE` |
| CUDA v5 | 100,917 s | 144,099 s | Presupuesto agotado |
| CUDA v6 | 17,873 s | 58,213 s | `unknown_reference` |
| CUDA v7 | 9,292 s | 50,622 s | `unresolved_negation` |
| Filas autocontenidas | **11,854 s** | **52,966 s** | `conflicting_entity_anchor` |

| Medición de las filas autocontenidas | Valor |
|---|---:|
| Carga del worker ATS | 0,300 s |
| Verificación del checkpoint | 9,218 s |
| Preprocesamiento desde el mapeo hasta prefill | 1,452 s |
| Inicio de prefill hasta primer token, incluido muestreo | 4,433 s |
| Desde `generate` hasta primer token | 4,422 s |
| Decodificación tras primer token | 7,432 s |
| Decodificación efectiva | 8,074 tokens/s |
| Generación incluida la espera del primer token | 5,146 tokens/s |
| Tiempo de vida del worker systemd | 27,030 s |
| Salida del worker a última muestra de postflight | 8,466 s |

El ahorro de representación se midió offline con evidencias
equivalentes, 124 tokens frente a 135 en el testigo v7. La ejecución
real emitió 61 frente a 43 en v7, empleó 2,562 s más en generación
y 2,344 s más en pared API. Ambos intentos fueron rechazados.
Las estimaciones de campaña siguen en 64,29 h sin reutilización
y 24,90 h con reutilización ideal, pendientes de mediciones
admitidas y representativas.

El pico del cgroup fue de 1.636.929.536 bytes según systemd.
ATS mapeó 16.381.470.720 bytes de pesos. El rechazo adelantó
la salida del worker y el pico del asignador CUDA quedó sin
medición publicada. MemoryGuard registró 28 muestras `OK`.
El postflight registró cinco muestras y quedó fuera de
conformidad por la salida 1, con liberación completa acreditada.
El PID era 0, el cgroup estaba retirado, la lista de procesos CUDA
estaba vacía y StageLease quedó libre. Las muestras empezaron
0,348 s después de la salida. Cerró la API privada y el listener
de 8080 se mantuvo con HTTP 200.
Medición systemd (evidencia local) ·
Cierre de servicios (evidencia local).

El control de custodia cotejó 616 archivos históricos, 39 activos
del plan, siete recibos previos de StageLease, las cuatro listas
de 1.671 puntuaciones, Q1–Q3 con sus respuestas, el Top-50 y los
nueve JPEG. La API sigue publicando CT2L E3. El rechazo precedió
a la geometría OSM y a la política visual. Quedan pendientes sus
puntuaciones y ranking, el Top-10 final, el agrupamiento y las
comprobaciones finales de Chromium y MapLibre. E3 y B-11 siguen
abiertos. La evidencia actual documenta el comportamiento funcional
del flujo y sus guardas. La validación científica queda pendiente.

<a id="04-integracion-ia-f53_e3_refinement_closure-revisión-arquitectónica"></a>

##### Revisión arquitectónica

El resultado separa dos problemas. Las filas eliminaron la dependencia
de referencias generadas entre listas. La máscara siguió permitiendo
asignar un tipo cartográfico a una frase que expresa una proposición
completa. Vetar la repetición habría adelantado un control de
integridad. La decisión central sigue siendo distinguir una negación
de relación de una negación de existencia y recuperar los participantes
textualmente sustentados.

| Alternativa | Qué resuelve y qué queda pendiente |
|---|---|
| Análisis determinista estricto | Puede resolver contención literal, existencia con construcciones explícitas, tramos, nombres y tipos con apoyo léxico directo. Una anáfora o una relación fuera de los patrones se mantiene sin resolver y se aplica el rechazo vigente. Sirve de comparación para cuantificar la cobertura que realmente exige interpretación lingüística. |
| Propuestas de menciones por código y selección semántica acotada | El código propone tramos de mención, tipos sustentados, marcadores de polaridad y los roles permitidos. El modelo selecciona el hecho, decide correferencias y distingue el alcance de la negación entre opciones ancladas. Para E3, las menciones literales candidatas son «Las calles» y «un cruce convencional de cuatro calles». El sentido de «forman» puede conservarse con el predicado `unknown` cuando la relación está sustentada y resulta geométricamente neutra. La cobertura de las propuestas y la selección del antecedente requieren validación. |
| Adjudicación semántica revisada | Un anotador independiente da una referencia para medir cobertura, ambigüedad y errores con el mismo contrato. Adoptarla como entrada de la operación ordinaria cambiaría la procedencia de la extracción y requiere una decisión metodológica expresa. |

Los offsets, citas, tipos con respaldo léxico, deduplicación, IDs,
validación, selectores ordinarios, geometría y puntuación pueden quedar
en código. La selección de un antecedente entre varias menciones, el
alcance de coordinaciones y la clasificación de vínculos fuera de
reglas cerradas son las decisiones que podrían beneficiarse del modelo.
Una interpretación sustentada sin geometría conserva neutralidad.
Una negación sin participantes sustentados mantiene el rechazo global.

El siguiente paso propuesto es cotejar offline el análisis determinista
y las propuestas de menciones frente a testigos autorizados con
negación relacional, negación de existencia, antecedentes competidores,
coordinación, corrección e incertidumbre. Se medirían cobertura de
menciones y roles, falsos candidatos y equivalencia de vetos y OSM
antes de diseñar otro lanzamiento. Esta revisión no produjo un
contrato sucesor. Cualquier operación adicional requiere autorización.

<a id="04-integracion-ia-f53_e3_refinement_closure-revisión-arquitectónica-offline-de-f53"></a>

#### Revisión arquitectónica offline de F5.3

Se evaluaron 17 testimonios de desarrollo autorizados. La muestra
incluyó 10 testigos anotados de filas, tres literales de las
regresiones de OSM, un caso archivado de negación sin referente y
los expedientes H26, H33 y E0 ordinario. Las entradas abarcan entre
4 y 163 piezas léxicas. Los prototipos reciben exclusivamente el
testimonio. La reserva histórica entra solo en la comprobación
posterior de OSM. La evaluación utilizó cero GT, fotografías,
descargas e inferencias nuevas. H38–H61 y las 50 descripciones
definitivas quedaron fuera.
Auditoría por testigo y huellas de las fuentes (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-diagnóstico"></a>

##### Diagnóstico

| Etapa | Hallazgo en la última salida real |
|---|---|
| Extracción | Qwen eligió los tipos `church` y `bridge` para el mismo tramo. El texto nombra un cruce y el sujeto elíptico de «forman» remite a «Las calles» en la oración anterior. La salida omitió ese antecedente y codificó una negación de existencia. Se desconoce qué llevó al modelo a elegir esas etiquetas u omitir el participante. |
| Representación | La gramática permite una letra válida del catálogo seguida de un rango literal. Admite usar la cláusula entera como si fuera una mención. También permite elegir una negación de entidad con el ancla correcta aunque el verbo sea relacional. El cierre y la ausencia de referencias generadas eliminaron fallos de estructura, pero conservan ese margen de interpretación. |
| Expansión | La comprobación de metadatos compartidos detuvo la salida en `conflicting_entity_anchor`. La preservación del mismo rango hizo visible el conflicto. Suprimir la fila duplicada dejaría una diana de negación errónea. |
| Admisión | El fallo precedió a la admisión semántica. La comprobación independiente de polaridad conserva «No puedo confirmar si hay árboles» como duda. «No forman» excluye una negación de existencia en el patrón vigente. El evento real sigue archivado como rechazo previo a OSM. |

F5.3 delega al modelo la segmentación de menciones, su tipificación,
la selección de citas, atributos, participantes, predicados, marco,
negación y duda. El código ya reconstruye offsets, asigna IDs,
deduplica y valida. También puede localizar nombres y tipos con
apoyo léxico, analizar atributos y relaciones mediante patrones
cerrados, detectar anclas de polaridad y construir alternativas
con participantes sintácticamente compatibles. El resolver
antecedentes, separar alcances coordinados y clasificar construcciones
fuera de los patrones exige interpretación semántica o revisión.
En «No forman», el verbo sustenta una negación relacional antes
de resolver su sujeto. El modelo puede quedar limitado a esa
decisión de antecedente.

<a id="04-integracion-ia-f53_e3_refinement_closure-extracción-y-selección"></a>

##### Extracción y selección

- **A · Filas autocontenidas actuales.** Los diez testigos anotados
  se pudieron expandir y admitir. La operación real de E3 falló. Los
  testigos demuestran representabilidad y compatibilidad del contrato.
  La única observación real del formato produjo dos tipos inventados,
  una diana con polaridad mal aplicada y la omisión de la relación
  y sus participantes. Conservó el alcance literal de la duda.
- **B · Reglas estrictas.** Nueve de los diez testigos anotados
  reprodujeron el grafo, la admisión y los vetos. Se recuperaron
  **21 de 25 filas anotadas** y las 21 emitidas coincidieron
  exactamente. Las cuatro omisiones se concentran en E3. Falta
  la entidad suelta, dos relaciones afirmadas y la relación negada.
  El prototipo conservó la duda y devolvió una negación sin resolver.
  La proximidad adicional produjo `near` no verificable con la
  política vigente. El resultado mide concordancia en los testigos
  anotados, con cobertura de referencia del 84 %. Los archivos
  extensos y las menciones sin referencia exhaustiva quedan fuera
  de esa estimación. H26, H33 y E0 ordinario conservaron cláusulas
  fuera de los patrones.
- **C · Propuestas por código y selección semántica.** En E3 el
  catálogo produjo la opción exacta del testigo para el vínculo
  negado entre «Las calles» y «un cruce convencional de cuatro
  calles», con predicado `unknown`, polaridad y cita íntegras. Una
  selección manual para verificar el mecanismo recuperó **dos de
  las cinco filas** anotadas de E3, incluida la duda. Quedaron diez
  cláusulas sin resolver bajo el criterio del prototipo y el
  resultado conserva el bloqueo de completitud. En otra anáfora
  se obtuvo un candidato y ante «Estoy allí» se conservaron los dos
  antecedentes posibles, jardín y parque. En ambos controles
  se conservó la abstención. «No lo veo» quedó sin una mención
  sustentada y se rechazó antes de OSM. El selector solo acepta
  IDs del grupo correspondiente o la abstención. El decodificador
  LMFE del menú bloqueó IDs inventados, claves ajenas y objetos vacíos.

Los testigos textuales cubren parques, plazas, calles, edificios,
contención, proximidad, cruces explícitos, `between`, relaciones
entre entidades, negación de existencia y de relación, correcciones,
incertidumbre, antecedentes abiertos, competición entre antecedentes
y escenas sin evidencia puntuable. Caminos y estanques se probaron
en el verificador con su control geométrico existente de
`highway=path` y `natural=water`. La extracción textual de esas dos
clases carece de un testigo anotado en el conjunto autorizado
examinado. El contrato común puede conservar la cita bajo `other`
porque carece de tipos específicos para ambas. Adoptar selectores
automáticos específicos ampliaría el alcance de la política ordinaria.
[Prototipo](../../../scripts/f53_architecture_offline.py) ·
[Auditoría](../../../scripts/audit_f53_architecture_offline.py) ·
Prueba de máscaras (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-equivalencia-geométrica"></a>

##### Equivalencia geométrica

Los grafos equivalentes de los nueve controles conservaron tipos,
referentes, atributos, polaridad, predicados y vetos, incluidos
los vetos por atributo y corrección. La admisión y la geometría
siguieron la implementación ordinaria. La prueba pasó únicamente
afirmaciones `eligible` al verificador con los mismos pesos, beta
y cobertura mínima.

| Reproducción | Resultado |
|---|---|
| Reserva del E0 ordinario, subconjunto puntuable de B | Misma afirmación `inside` y selector `place=square`, misma geometría sobre F3 y evidencia por candidato. Coincidieron ambas puntuaciones para los 50 candidatos, el Top-50, el Top-10 y la ausencia de fallback. Los cuatro ajustes efectivos coinciden con el archivo. |
| Reserva E3, subconjunto de C con una elección manual | Cero afirmaciones puntuables, misma geometría neutral, ambas puntuaciones, Top-50, Top-10 y `no_eligible_osm_claim` frente al testigo completo. Este subconjunto sigue incompleto para el cierre operativo. |
| Caminos y estanques | El verificador vigente conservó geometría lineal y de área, proximidad entre objetos, distancia mínima y distinción entre soporte, contradicción y falta de verificación. |

La igualdad de la salida OSM para un subconjunto puntuable
acredita compatibilidad. Un testigo con contenido omitido puede
tener la misma puntuación y seguir incompleto. Eventuales estudios
de calibración con atributos o relaciones fuera de los patrones
necesitarán cobertura propia y revisión de sus selectores.

<a id="04-integracion-ia-f53_e3_refinement_closure-complejidad-y-rendimiento"></a>

##### Complejidad y rendimiento

| Aspecto | A · Filas actuales | B · Reglas estrictas | C · Selección acotada |
|---|---|---|---|
| Corrección y cobertura | Diez testigos representables. La ejecución real de E3 fue rechazada por error semántico. | 21/25 filas anotadas. Frases cerradas reproducibles. Conserva abstención para cláusulas abiertas. | La opción exacta de E3 y dos controles pronominales son representables. La selección real y la cobertura completa quedan pendientes. |
| Riesgo y mantenimiento | Tipos y roles generados por Qwen requieren controles posteriores de apoyo literal. | El código controla cada tramo y regla. Sobrecostes de cobertura al extender patrones y léxico. | La selección es auditable. El error se puede localizar en cobertura del catálogo o elección. Hay que mantener patrones, grupos y el criterio de abstención. |
| Dependencias e inferencia | Qwen3-8B, LMFE y GB10 para F5.3 en cada ejecución prevista. | Python y validadores comunes. Cero inferencias F5.3 en los casos certificados. | Mismo núcleo que B. Qwen y LMFE solo si todas las decisiones pendientes disponen de opciones sustentadas. |
| Tokens efectivos | E3 real, 976 de entrada y 61 de salida. Testigo completo, 124 con EOS. Presupuesto sellado, 768. | Cero tokens de modelo. | Menús medidos entre 119 y 371 de entrada y 8–9 de salida con EOS. Longitudes de ejemplos offline, fuera de un plan de lanzamiento. |
| CPU medida | Expansión de testigos, mediana de 0,089 ms. | Reconocimiento y preparación de opciones, mediana de 0,045 ms. E3, 0,454 ms. | Comparte el reconocimiento medido en B. La aplicación de una respuesta cuesta una mediana adicional de 0,0014 ms. |
| Latencia de modelo | 11,854 s de generación y 52,966 s de pared para el intento rechazado de E3. | Cero generación. | A la tasa observada de 8,074 tokens/s, 7–8 pasos tras el primer token equivaldrían a unos 0,9–1,0 s de decodificación. Prefill, carga, guardas y pared real pendientes. |
| OSM y reproducibilidad | El formato vigente entrega evidencia al adaptador común. | Mismos selectores y resultados para evidencia equivalente. Una misma regla y entrada producen los mismos tramos e IDs. | Escoge una opción ligada a texto, IDs y versión del catálogo. La salida operativa sigue necesitando el validador común. |

Se tomaron 120 repeticiones por entrada y se informa la mediana de
las medianas por caso. Las cifras CPU corresponden a las funciones
indicadas. La geometría, los validadores finales, la carga de pesos,
StageLease y postflight quedan fuera de esas mediciones CPU. Pasaron
133 regresiones del repositorio y 57 del adaptador literal y verificador
PGX. El tokenizer original y LMFE se ejecutaron con CUDA oculta en el
Python independiente y sin pesos. Las proyecciones de latencia quedan
fuera de las estimaciones vigentes de campaña.
Regresión (evidencia local) ·
Controles PGX (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-recomendación-y-aprobación-metodológica"></a>

##### Recomendación y aprobación metodológica

Se propone una arquitectura híbrida condicionada, con el análisis
determinista como primera ruta y con el adaptador y los vetos
vigentes en todos los recorridos:

1. **Evidencia inequívoca y cobertura acreditada.** Admitir tras la
   validación común. Una ruta determinista certificada puede evitar
   la inferencia F5.3.
2. **Ambigüedad con opciones sustentadas.** Pasar un grupo cerrado al
   selector y volver a validar el resultado completo. Preservar la
   abstención cuando el antecedente siga abierto.
3. **Evidencia no verificable.** Conservar cita, polaridad, tipo y
   participantes sustentados. Aplicar neutralidad geométrica.
4. **Evidencia inválida o negación sin resolver.** Conservar el rechazo
   global. Un menú parcial y un JSON válido dejan pendiente cualquier
   cláusula material sin cobertura.
5. **Información no mencionada.** Mantenerla ausente. La ausencia de
   un marcador detectable no certifica por sí sola la completitud.

El criterio estricto de cobertura permitió una ruta determinista
en 10 de los 17 testigos. Los otros siete quedaron en abstención,
incluidas las tres entradas con menús parciales. La frecuencia y
el ahorro en el corpus definitivo siguen abiertos. Hace falta
anotación autorizada independiente para validar tanto el salto de
inferencia como la cobertura de candidatos y la prevención de
falsos referentes. No se recomienda un lanzamiento E3 en el
estado actual. El próximo uso de Qwen, si queda justificado y
autorizado, conserva Qwen3-8B original, NVIDIA GB10, BF16, SDPA,
`gb10_ats_static`, Python independiente, DQ56, StageLease,
MemoryGuard, preflight vivo y postflight.

En el factorial, la activación de OSM conservaría su significado y
la selección de DialogueVPR, OSM y VLM seguiría independiente. La
ruta de extracción debe fijarse antes de congelar las variantes.
Se propone registrar testimonio y turnos, versiones de reglas y
catálogo, opción o motivo de abstención, validación y procedencia
de las evidencias. La reutilización necesita incluir esos datos
y el perfil de extracción. El frontend puede conservar los módulos
y estados públicos existentes. El recibo común permitiría distinguir
la ruta ejecutada y la causa de detención en frontend y factorial.

Adoptar el salto de Qwen cambia la procedencia y el perfil de fallos
de F5.3. Requiere aprobación metodológica antes de cualquier
activación. Esta revisión dejó los prototipos fuera del flujo
ordinario, verificó 616 archivos históricos, 39 activos del último
plan y el recibo de liberación y la autorización consumida más
recientes. E3, B-11, las estimaciones de 64,29 h y 24,90 h y las
400 ejecuciones conservan sus dependencias.

<a id="04-integracion-ia-f53_e3_refinement_closure-f53-híbrido-condicionado-aprobado-para-validación-offline"></a>

#### F5.3 híbrido condicionado aprobado para validación offline

El titular aprobó la arquitectura metodológica el 1 de diciembre de
2026. La candidatura queda fuera del flujo ordinario mientras se
valida el control de cobertura. Esta comprobación local produjo 25
de 25 filas anotadas, incluidas las cuatro omitidas en E3. El
validador común acepta ese subconjunto de E3, pero el cierre queda
bloqueado por cinco tramos materiales sin resolver.
[Decisión](../../../docs/DECISIONS.md#2026-12-01--aprobación-metodológica-del-f53-híbrido-condicionado) ·
Auditoría por testigo (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-criterio-reproducible-de-cobertura"></a>

##### Criterio reproducible de cobertura

La entrada consiste en la descripción original y las respuestas
literales admitidas. La computadora local asigna intervalos Unicode y
tramos de palabras a todas las cláusulas, incluidas las que carecen de
filas. Registra el literal, la regla aplicada, las filas, los grupos de
elección y los tramos abiertos. El contrato F5.3 determina qué cuenta
como material: mención cartográfica sustentada, relación espacial,
atributo cartográfico, orientación declarada, corrección, negación o
incertidumbre que pueda cambiar el contenido o la admisión. La auditoría
alteró las descripciones transformadas, el ranking y los 50 IDs de
reserva y obtuvo exactamente el mismo plan de cobertura y selección.
Las anotaciones se usan en la comparación offline después de generar
el plan.

El criterio exige que cada cláusula se ajuste íntegramente a una
construcción reconocida, incluida cualquier coordinación y alcance
de polaridad. Una regla puede cubrir un hecho y una cola de apariencia
acotada que queda en la cita de trazabilidad. Un conector, complemento
o alcance material sin justificar conserva la cláusula abierta.
Para omitir Qwen, cada cláusula debe quedar resuelta o clasificada
mediante una regla de alcance explícita, y las filas resultantes deben
superar la admisión estructural, literal, de referentes, semántica y
de polaridad. El formato vigente rechaza una salida sin filas, incluso
cuando todas las cláusulas son saludos o descripciones fuera de alcance.

| Estado | Consecuencia |
|---|---|
| Resuelta | Cita y filas acreditadas por una construcción cerrada o por una selección sustentada ya aplicada. |
| Pendiente | Al menos un hecho material carece de cobertura o de catálogo suficiente. Se bloquea la extracción. |
| Ambigua | Hay alternativas con cita y roles sustentados. Se puede preparar un menú si todas las obligaciones abiertas tienen grupos. Una abstención sigue abierta y bloquea la admisión. |
| No verificable | El hecho queda resuelto textualmente. La política OSM deja neutra la restricción, por ejemplo por predicado `unknown`, falta de selector o ausencia de umbral calibrado. |
| No puntuable | La cita queda en el registro, por ejemplo aspecto del pavimento, cantidad genérica de vegetación o mera presencia. Las menciones representables pueden pasar al contrato sin crear una restricción geométrica. |
| Inválida | Falló la selección o el validador común. El adaptador devuelve cero decisiones a OSM. |
| Irrelevante | Hay una regla positiva de exclusión como el reconocimiento de un saludo completo. Una cláusula desconocida queda pendiente. |
| No mencionada | El plan deja ausente el hecho, sin inferir su existencia, su ausencia o su tipo. |

El menú usa IDs de grupo derivados del intervalo y IDs de alternativa
en orden literal. En las construcciones acreditadas selecciona
antecedente o participante y conserva el predicado y el alcance que
licencia la cláusula. Los grupos pronominales cubren antecedentes
compatibles del tramo anterior dentro de un mismo turno. Para
`forman` y `constituyen`, el verbo y el complemento fijan la
negación relacional. La ruta determinista solo toma el antecedente
cuando el sujeto previo reconocido es el único plural compatible.
Cada grupo requerido acepta sus IDs o `?`. El sello liga versión,
testimonio, menú y esquema. Una respuesta ajena al sello, parcial,
duplicada o fuera del grupo se rechaza. Si queda alguna obligación
fuera del menú, el expediente se detiene antes de la selección.
[Reconocedor](../../../src/tfg_phase0/f53_literal_plan.py) ·
[Cobertura y catálogo](../../../src/tfg_phase0/f53_hybrid.py) ·
[Adaptador offline](../../../backend/atlas_api/dialogue_refinement_conditioned.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-cuatro-filas-omitidas-por-el-prototipo-anterior"></a>

##### Cuatro filas omitidas por el prototipo anterior

| Testimonio original y tramo | Evidencia esperada y causa anterior | Resolución, polaridad y efecto OSM |
|---|---|---|
| «Me encuentro en una zona peatonal amplia, rodeada de edificios de varias plantas con fachadas de ladrillo rojizo y balcones de hierro» · 1–23 | Relación entre «una zona peatonal amplia» y «edificios de varias plantas». La gramática anterior carecía de la construcción de entorno con cola descriptiva. | El código obtiene los dos participantes explícitos y conserva `unknown` interpretado. La cita de relación llega hasta «plantas» y el registro conserva la cláusula completa. Afirmativa y no verificable con la política vigente. |
| «Destaca un edificio de fachada rojiza con elementos decorativos de piedra clara alrededor de las ventanas y los balcones» · 71–89 | Mención «un edificio» de tipo `building`. El reconocedor anterior carecía de una producción de presencia destacada con complemento visual. | Presencia explícita resuelta por código. La descripción de fachada queda citada para trazabilidad. Sin negación ni duda y sin efecto de puntuación. |
| «Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones» · 103–115 | Relación entre «Las calles» y «el espacio peatonal». La gramática anterior carecía del verbo de acceso y su modificación coordinada. | Participantes explícitos y predicado `unknown` interpretado. «Desembocan» por sí solo carece de una prueba de cruce de perímetros. Afirmativa y sin puntuación. |
| «No forman un cruce convencional de cuatro calles» · 117–124 | Negación relacional con «Las calles» como sujeto y el cruce como objeto. La ruta anterior dejó la negación abierta y el menú simulado recuperó la fila. | El código resuelve el sujeto plural explícito del tramo anterior, único candidato compatible de ese alcance. Conserva la negación de la relación `unknown` y la cita de polaridad. La fila carece de una restricción geométrica elegible. |

El control anterior bloqueó la cobertura de E3 y conservó los cuatro
tramos abiertos. El candidato actual reproduce las cuatro filas exactas
y la duda literal sobre árboles. Esas cinco filas pasan la validación
común como subconjunto de diagnóstico. El adaptador devuelve
`coverage_blocked` y cero decisiones OSM para E3.
Cotejo por fila (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-revisión-de-las-diez-cláusulas-pendientes-de-e3"></a>

##### Revisión de las diez cláusulas pendientes de E3

| Tramo y literal | Resolución y relevancia | Geometría y trazabilidad |
|---|---|---|
| 1–23 · Me encuentro en una zona peatonal amplia, rodeada de edificios de varias plantas con fachadas de ladrillo rojizo y balcones de hierro | Resuelta por código con la mención tipada y la relación de entorno. Los detalles de materiales y balcones se conservan como apariencia. | Predicado de catálogo `unknown` y área peatonal genérica sin selector elegible. Cita completa en el registro. |
| 25–38 · En la planta baja de los edificios hay soportales con arcos y varios establecimientos | Pendiente. «Los edificios» tiene un antecedente plausible en la primera oración y «planta baja» fija un nivel. Falta resolver la identidad del conjunto y el alcance de la relación con los soportales y establecimientos. | La política carece de una restricción de planta y arco para este hecho. Conserva el tramo por su contenido espacial. |
| 40–49 · El suelo está pavimentado con piedra y apenas hay vegetación | No puntuable. Material superficial y cantidad indeterminada de vegetación. «Apenas» conserva escasez, sin afirmar ausencia. | Sin referente OSM individual ni umbral operativo. Conserva la cita completa. |
| 51–69 · Desde este espacio se puede acceder a varias calles más estrechas a través de distintos pasos entre los edificios | Pendiente. La zona peatonal sustenta un antecedente plausible. El trayecto nombra vías, pasos y edificios, con alcance de «entre» y participantes aún abiertos. | La accesibilidad descrita carece de un predicado exacto y no acredita una intersección. Se conserva el tramo entero. |
| 71–89 · Destaca un edificio de fachada rojiza con elementos decorativos de piedra clara alrededor de las ventanas y los balcones | Resuelta por código como mención de edificio. La apariencia corresponde al propio edificio. | Mención aislada sin afirmación OSM puntuable. Cita de fachada en trazabilidad. |
| 91–101 · Su diseño es más ornamentado que el de los edificios contiguos | Pendiente por la referencia posesiva y el anclaje de «contiguos». El edificio destacado es un antecedente plausible. El grado de ornamentación queda fuera del puntaje. | La comparación visual no establece un selector ni una distancia de vecindad. Se conserva el tramo y el posible vínculo. |
| 103–115 · Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones | Resuelta por código. Los participantes están explícitos. La anchura relativa y las direcciones sin rumbo concreto quedan en la cita. | `unknown` para el acceso. Sin sustitución por `intersects` ni puntuación. |
| 128–137 · sus accesos están distribuidos de manera irregular entre los edificios | Pendiente por el posesivo. Las calles y el espacio peatonal sostienen lecturas distintas. El cruce negado queda descartado como referente afirmado. «Entre» carece de los dos objetos identificados que exige el contrato. | Sin geometría verificable de los accesos o de su distribución. La cláusula de contraste se conserva fuera del alcance de la negación. |
| 139–144 · Algunos accesos están cubiertos por arcos | Pendiente por el conjunto de accesos al que remite. La cobertura por arcos es un rasgo visual. Excluir el rasgo del puntaje deja vigente la obligación de resolver el referente. | Sin selector de cobertura por arcos en la política vigente. Cita conservada junto con su dependencia. |
| 146–149 · Veo muy poca vegetación | No puntuable. La cantidad es imprecisa y no identifica una entidad cartográfica ni una negación. | Sin geometría o efecto OSM. Se preserva la cita, incluida la diferencia con la duda posterior sobre árboles. |

Los cinco tramos pendientes conservan los referentes o lecturas
plausibles indicados. Todavía falta una representación cerrada para
todas las obligaciones de esos tramos y E3 no tiene un menú apto para
lanzamiento. La comprobación usó el testimonio para resolver las
cuatro filas. Ranking, fotos y GT quedaron fuera de esa decisión.

<a id="04-integracion-ia-f53_e3_refinement_closure-calificación-offline-y-presupuesto"></a>

##### Calificación offline y presupuesto

| Comprobación | Resultado |
|---|---|
| Extractor literal | 25/25 filas concordantes en diez testigos anotados. Cero filas omitidas o adicionales en ese cotejo, con igualdad de tipos, referentes, polaridad, grafo y vetos. Los controles sintéticos acreditaron camino y estanque bajo el tipo vigente `other`, con las citas originales, y conservaron `near` sin habilitar selectores nuevos. |
| Selección y admisión | 10/17 testigos autorizados (58,8 %) y 10/19 sintéticos (52,6 %) admitidos por la ruta determinista. Hubo 3 derivaciones previstas a catálogo y 12 bloqueos previstos. Cero admisiones deterministas indebidas y cero derivaciones innecesarias contra las expectativas acotadas de la auditoría. Un rumbo inválido superó la gramática y quedó rechazado por la validación común. Una negación sin referente quedó sin resolver y bloqueada. Los tres menús se probaron con elecciones simuladas y abstención. |
| Motor geométrico | La reproducción determinista sobre una reserva de 50 obtuvo exactamente las geometrías, puntuaciones, Top-50, Top-10 y fallback archivados, con cuatro ajustes efectivos. La selección simulada y su referencia explícita produjeron las mismas salidas de OSM en otra comparación sobre la misma reserva. Se comprobaron también los tests del verificador, incluidos caminos y estanques como línea y área. La etapa real OSM de E3 sigue pendiente de admisión. |
| CPU | En 120 repeticiones por entrada, la mediana por caso fue aproximadamente 39 μs para reconocer y enumerar, 0,85 μs para el control de cobertura y 9 μs para construir y sellar el paquete del selector. E3 tomó alrededor de 0,48 ms de reconocimiento y 5 μs de cobertura. |
| Tokenizer y LMFE | En el Python independiente, con CUDA oculta y el tokenizer local de Qwen3-8B, los tres menús ocuparon 190–300 tokens de entrada. Las respuestas de prueba ocuparon 8–14 con EOS para uno o dos grupos. LMFE aceptó la abstención y rechazó IDs ajenos, objetos vacíos e incompletos. |
| Coste estimado | Los ejemplos compactos suman 198–314 posiciones frente a las 2.139 calificadas históricamente. A la tasa archivada de 8,074 tokens/s, 7–13 pasos después del primero equivaldrían a unos 0,9–1,6 s de decodificación. Prefill, carga, guardas y latencia de pared quedan sin medir para esta ruta. |

El control hace un recorrido de las cláusulas y comprueba cada tramo
contra el léxico, los patrones y sus participantes locales. La
construcción del menú depende del número de grupos y alternativas
explícitas. Las expectativas y casos sintéticos son de desarrollo.
El porcentaje observado sirve solo para esos testigos. Se cotejaron
616 archivos históricos, 39 activos del último alcance y su recibo de
liberación. Cero cargas de modelo, inferencias y descargas.
Auditoría (evidencia local) ·
Tokenizer y LMFE (evidencia local) ·
129 regresiones F5.3, refinamiento y factorial (evidencia local) ·
87 comprobaciones de extracción y geometría PGX (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-condiciones-para-el-cierre-operativo"></a>

##### Condiciones para el cierre operativo

La siguiente calificación offline requiere cubrir los cinco tramos
materiales de E3 y verificar el criterio contra nuevas anotaciones
independientes autorizadas. Si queda un grupo viable, se prepara
entonces un alcance singular con tokenizer y LMFE reales, presupuesto
KV, Python independiente, Qwen3-8B original, GB10, BF16, SDPA,
`gb10_ats_static`, DQ56, StageLease, MemoryGuard, preflight vivo y
postflight. La revisión actual no justifica un nuevo lanzamiento.
Una cobertura determinista validada permite proponer el cierre sin
Qwen. La activación en frontend y factorial debe entrar por el mismo
adaptador de refinamiento y registrar la misma versión y procedencia
para la reutilización.

Tras una extracción admitida se aplicarán OSM y la política visual a
los 50 candidatos archivados. Se registrarán los ajustes y, si
procede, `no_admitted_visual_claim` y cero inferencias VLM. El cierre
incluye Top-10, agrupamiento, API, SSE, Chromium, MapLibre y liberación
de recursos. Las estimaciones oficiales de 64,29 h y 24,90 h siguen
vigentes.

<a id="04-integracion-ia-f53_e3_refinement_closure-cobertura-completa-offline-de-e3-con-f53-condicionado-v2"></a>

#### Cobertura completa offline de E3 con F5.3 condicionado v2

El candidato `f53-conditioned-es-v2` reconstruye los cuatro turnos
de E3, cubre sus doce cláusulas y supera la admisión común. Conserva
las cinco filas anotadas y añade tres filas comprobadas con sus
citas: acceso de la zona a las calles, vecindad entre edificios y
ambigüedad del posesivo de accesos. Quedan cinco decisiones OSM
no verificables y cero elegibles. La política visual vigente
obtiene cero afirmaciones admitidas. La comprobación de E3 llega
hasta la admisión offline, previa a una operación de cierre.
Auditoría de v2 (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-resolución-individual-de-las-cinco-cláusulas"></a>

##### Resolución individual de las cinco cláusulas

| Cláusula literal | Entidades, participantes y referentes | Relación, polaridad e incertidumbre | Relevancia, causa previa y resolución |
|---|---|---|---|
| «En la planta baja de los edificios hay soportales con arcos y varios establecimientos» | Grupo de edificios ya introducido como «edificios de varias plantas». Soportales, arcos y establecimientos sin identidad cartográfica individual. | Existencia afirmada con localización en planta baja. Sin negación ni duda. El único grupo plural sustentado en el alcance es el de la oración de entorno. | Se conserva el grupo y la proposición arquitectónica en el recibo. La planta, los arcos y los locales anónimos quedan fuera de las restricciones OSM vigentes. Antes faltaba una producción que vinculase el detalle con su grupo. Resuelta por código. |
| «Desde este espacio se puede acceder a varias calles más estrechas a través de distintos pasos entre los edificios» | «Este espacio» remite a la única zona del observador anclada en ese turno. «Varias calles» es el destino. Los pasos y los edificios describen el trayecto. | Capacidad de acceso afirmada, sin duda epistémica. Ancla del origen y destino, con `unknown` interpretado. «Entre los edificios» aporta un único grupo, sin dos objetos individualizados. | El vínculo es material para F5.3 y no verificable con el predicado vigente. Los detalles de trayecto y anchura quedan en la cita. Antes faltaban la producción de acceso y su anclaje. Si aparece otra zona compatible, se mantiene abierto. Resuelta por código. |
| «Su diseño es más ornamentado que el de los edificios contiguos» | El singular «su diseño» recupera el único edificio destacado de la oración inmediatamente anterior. «Los edificios contiguos» es el otro participante. | Vecindad afirmada y sustentada por «contiguos». El calificativo de diseño es comparativo y visual. Sin negación ni duda. | Se emite `next_to` interpretado y se conserva la comparación en el recibo. La vecindad carece de puntuación ordinaria. Antes faltaba una regla de correferencia para la construcción. Sin un edificio previo anclado, queda bloqueada. Resuelta por código. |
| «sus accesos están distribuidos de manera irregular entre los edificios» | Accesos como conjunto referido y un único grupo de edificios. Dos antecedentes para «sus» sustentados por el vínculo anterior: «Las calles» y «el espacio peatonal». El cruce aparece solo bajo negación. | Distribución afirmada. El posesivo es ambiguo y se conserva en una fila `ambiguous_reference`. El predicado `between` exige dos referencias diferenciadas. | Ambas alternativas tienen IDs y citas distintos y proyectan exactamente la misma fila admitida. El contrato carece de un predicado de posesión de accesos y la lectura elegida carece de efecto sobre F5.3 u OSM. Antes se trataba esa elección como obligación material. El código conserva las dos lecturas en el recibo y la ambigüedad en la extracción común. |
| «Algunos accesos están cubiertos por arcos» | Cuantificador sobre el conjunto de accesos descrito justo antes. Los arcos califican la cobertura del subconjunto. | Rasgo arquitectónico afirmado. «Algunos» cuantifica el conjunto y no expresa duda. La ambigüedad del poseedor sigue registrada en la cláusula anterior. | El antecedente del conjunto queda sustentado y se conserva el literal. La cobertura por arcos queda fuera del catálogo de restricciones OSM. Antes faltaba el anclaje del conjunto. Sin la distribución previa, el código conserva el bloqueo. |

El recibo usa la misma versión de filas autocontenidas y el mismo
validador semántico. La revisión añade reglas acotadas para contextos
de planta, acceso y comparación, con límites de turno y referencias
locales. Mantiene pendiente cualquier construcción residual sin
justificar y separa una entidad nominal ya representada de un
detalle arquitectónico que sólo puede conservarse fielmente en la
traza. La equivalencia de lecturas se acepta cuando las alternativas
licencian la misma fila del contrato y ninguna cambia una decisión
material. Los grupos con proyecciones distintas mantienen la
selección acotada y la abstención. La reserva, las descripciones
transformadas y el GT carecen de intervención en la adjudicación.
[Reconocedor v2](../../../src/tfg_phase0/f53_literal_plan.py) ·
[Adaptador de admisión](../../../backend/atlas_api/dialogue_refinement_conditioned.py).

<a id="04-integracion-ia-f53_e3_refinement_closure-auditoría-de-los-doce-bloqueos-y-el-rechazo-común"></a>

##### Auditoría de los doce bloqueos y el rechazo común

| Testimonio | Causa en v1 y decisión en v2 |
|---|---|
| E3 | Cobertura y catálogo insuficientes para cinco cláusulas mixtas. Admitido offline en v2 mediante referencias ancladas y proyección idéntica para las dos lecturas del posesivo. |
| «No lo veo.» | Negación con pronombre sin referente respaldado. Sin alternativas de sujeto u objeto en ese turno. Bloqueo justificado. |
| «Al otro lado queda una plaza. Estoy junto a ella.» | El origen de «al otro lado» falta. La segunda cláusula tiene una alternativa de correferencia admisible, pero el menú parcial no cubre la primera relación. Bloqueo justificado. |
| H26 autorizado | Gramática insuficiente para entorno mixto, direcciones egocéntricas, salida de calles y relaciones incrustadas. Algunas menciones son claras y parte del aspecto visual queda fuera de alcance. Persisten relaciones materiales sin resolver. Bloqueo justificado. |
| H33 autorizado | Gramática insuficiente para contención con pavimento, varios edificios con modificadores y salida de plaza a calle. El caso puede contener contención puntuable. Hay citas sustentadas, pero cobertura insuficiente y menú parcial inadecuado. Bloqueo justificado. |
| E0 ordinario | La contención de plaza está respaldada. La coordinación posterior contiene una fuente, bancos y fachadas, y deja referencias espaciales a centro y alrededores abiertas. Bloqueo justificado. |
| «Hola. El suelo está pavimentado con piedra.» | Saludo excluible y material superficial conservado. El contrato de filas exige al menos una evidencia representable. El expediente se detiene por salida vacía, con cobertura textual de ambas cláusulas. |
| «Estoy dentro de una plaza. Desde esta zona se accede a varias calles.» | La limitación era del extractor. La plaza es un antecedente anclado y único. V2 admite el acceso como `unknown` y reproduce geometrías, puntuaciones y orden de la contención equivalente. |
| Camino hacia parque coordinado con «no hay un puente» | La negación de existencia se reconoce. El vínculo de aproximación queda sin producción y carece de un predicado calibrado. El subconjunto no cubre toda la evidencia. Bloqueo justificado. |
| Parque que rodea un edificio coordinado con «tal vez haya una plaza» | La incertidumbre está citada correctamente. Falta la relación afirmada de entorno con su alcance completo. El subconjunto no cubre la cláusula. Bloqueo justificado. |
| «Veo una plaza?» | Interrogación sin afirmación respaldada. El signo final impide certificar presencia. Bloqueo justificado. |
| «Hay un jardín y un parque» seguido en otro turno por «Estoy allí.» | Antecedentes plausibles y deíxis no resuelta. La cita común debe pertenecer a un solo turno. El contrato impide sostener el vínculo con esos antecedentes y se conserva el bloqueo. |
| «Miro al norte, rumbo 400 grados.» | Rechazo estructural del esquema literal por rumbo fuera de rango. Conserva `invalid_evidence` y cero decisiones OSM. |

La comprobación adversarial encontró cuatro certificados indebidos
de v1: «Veo un puente No», «El edificio tiene altura no», «Estoy
dentro de un parque, con entrada no» y «Miro al norte, rumbo 180
grados». V2 conserva como abiertos tres marcadores incompletos
de polaridad y una contradicción cardinal. Se añadieron controles
de referentes ausentes, competidores y cambios de turno. El
contraste mide estos testigos de desarrollo y deja pendiente la
validación real del selector en GB10 para los casos que lo requieran.

<a id="04-integracion-ia-f53_e3_refinement_closure-comprobaciones-y-coste"></a>

##### Comprobaciones y coste

En los 36 testimonios conservados y cuatro adversariales nuevos
hubo 22 admisiones deterministas, tres derivaciones a catálogo,
14 bloqueos y un rechazo común. Los doce bloqueos previos se
revisaron individualmente: dos pasaron a admisión y diez
permanecieron bloqueados. Coincidieron 25/25 filas anotadas.
Los controles conservan caminos, estanques, parques, plazas,
calles, edificios, contención, proximidad, intersecciones,
negación, incertidumbre, correferencia, escenas sin puntuación y
equivalencia geométrica. El nuevo control de acceso reprodujo
las geometrías, puntuaciones, Top-50, Top-10 y fallback de la
contención archivada correspondiente.

La mediana por caso fue aproximadamente 39 μs de reconocimiento,
1 μs de control de cobertura y 8,5 μs para construir el paquete
cuando hubo catálogo Qwen. E3 tomó alrededor de 0,52 ms de
reconocimiento y 4 μs de control. El catálogo de trazabilidad de
E3 tiene dos lecturas y cero decisiones que enviar al modelo.
Los otros tres menús emplean 190–300 tokens de entrada y 8–14
de salida incluida EOS, verificados con tokenizer y LMFE locales.
Para E3 se prevén cero tokens y cero posiciones KV de Qwen.
Se cotejaron 616 archivos históricos, 39 activos del intento
anterior y recibos de liberación. Cero inferencias y descargas.
Regresión (evidencia local) ·
Tokenizer y LMFE (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-alcance-de-cierre-operativo-pendiente-de-autorización"></a>

##### Alcance de cierre operativo pendiente de autorización

Se preparó un alcance determinista para una sola continuación
privada de E3. Liga snapshot, testimonio, preguntas y respuestas,
los cuatro rankings de 1.671 resultados, reserva, validación
común, cobertura y nueve JPEG. La operación puede usar los mismos
50 candidatos con OSM y la política visual vigentes. Se espera
`no_eligible_osm_claim`, `no_admitted_visual_claim` y cero
inferencias Qwen y VLM. El orden de reserva queda como criterio
de comprobación, con puntuaciones y orden final calculados por
los componentes vigentes. Se verifican el Top-10, agrupamiento,
API, SSE, Chromium, MapLibre y liberación del expediente privado.
El puerto 8080 queda fuera del alcance.
Alcance (evidencia local) ·
Huella SHA-256 (evidencia local).

<a id="04-integracion-ia-f53_e3_refinement_closure-propuesta-de-gestión-de-fallos-para-la-campaña-factorial"></a>

##### Propuesta de gestión de fallos para la campaña factorial

La sesión ordinaria ya conserva el checkpoint CT2L y el adaptador
factorial incorpora ronda, Top-10 diagnóstico, código de parada,
duraciones e identificadores de los workers. Una parada en F5.3
produce un terminal `failed`. Un refinamiento neutro admitido
mantiene la reserva y alcanza `valid_without_refinement`, con su
fallback y sus recibos. El ejecutor escribe inicio y terminal de
forma persistente, valida su identidad en recuperación y avanza
al siguiente expediente tras un fallo local. Las pausas de
infraestructura o de ventana conservan la sesión y permiten
reanudar la misma identidad sin volver a iniciar una fila terminal.
[Adaptador](../../../backend/atlas_api/factorial_adapter.py) ·
[Ejecución experimental](../PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

Para la congelación del protocolo se propone:

1. Conservar con cada fallo F5.3 el checkpoint CT2L completo y su
   hash, el código y fase del error, la versión, el diagnóstico de
   cobertura y validación y el recibo de liberación. Usar el
   ranking anterior como diagnóstico de CT2L, fuera del resultado
   final experimental de la variante fallida.
2. Contabilizar por separado neutralidad válida, fallo semántico,
   fallo técnico y pausa recuperable. Registrar los fallos en
   el denominador de ejecuciones planificadas. Para las métricas
   geográficas usar la elegibilidad de referencia prevista en el
   protocolo y contabilizar un terminal fallido como ausencia de
   recuperación de la ubicación. Publicar la tasa de finalización
   y, si se informa un análisis condicional, mostrar su denominador.
3. Continuar después de un fallo local con estado confirmado y
   recursos liberados. Pausar ante una guarda común, pérdida de
   custodia o cierre de ventana. Reanudar desde el último inicio
   sellado y la misma sesión, sin relanzar un intento consumido.
4. Fijar antes de la campaña las condiciones uniformes de cualquier
   recuperación. Un reintento futuro autorizado se registra aparte
   y conserva íntegra la medición primaria. El código de fallo, el
   ranking y la referencia de evaluación carecen de intervención en
   la selección de expedientes a recuperar.

El estudio deja la política de rechazo global vigente y conserva
las estimaciones oficiales de 64,29 h y 24,90 h.

## 9. Entradas y salidas

El insumo es el texto literal acumulado con sus bloques revisados. La salida admisible mantiene la correspondencia entre evidencia, cita y uso permitido.

## 10. Integración

<a id="docs-f53_e3_operational_closure"></a>

<a id="docs-f53_e3_operational_closure-cierre-operativo-de-e3-con-f53-determinista"></a>

### Cierre operativo de E3 con F5.3 determinista

El 1 de diciembre de 2026, la sesión privada `ID_LOCAL` terminó en `completed/MAX_ROUNDS`. El resultado experimental de la continuación es `valid_without_refinement`. F5.3 v2 pasó la admisión completa y las políticas vigentes de OSM y VLM conservaron los 50 candidatos y su orden. Hubo una ejecución CPU y cero inferencias de modelos, descargas y reintentos.

Esta continuación parte del checkpoint E3 archivado. Las preguntas, las respuestas, las consultas y las recuperaciones E0–E3 proceden de operaciones históricas separadas. Sus tiempos acumulados excluyen esperas, revisiones y otros intentos. Se conservaron los terminales históricos, incluso los intentos F5.3 rechazados.
Informe con datos completos (evidencia local) ·
Alcance autorizado (evidencia local).

<a id="docs-f53_e3_operational_closure-testimonio-y-recuperación-e0e3"></a>

#### Testimonio y recuperación E0–E3

> Me encuentro en una zona peatonal amplia, rodeada de edificios de varias plantas con fachadas de ladrillo rojizo y balcones de hierro. En la planta baja de los edificios hay soportales con arcos y varios establecimientos. El suelo está pavimentado con piedra y apenas hay vegetación. Desde este espacio se puede acceder a varias calles más estrechas a través de distintos pasos entre los edificios.

| Ronda | Pregunta conservada | Respuesta conservada |
|---|---|---|
| Q1 | ¿Qué tipo de edificio destaca por su diseño o material en esta zona? | Destaca un edificio de fachada rojiza con elementos decorativos de piedra clara alrededor de las ventanas y los balcones. Su diseño es más ornamentado que el de los edificios contiguos. |
| Q2 | ¿Cómo describirías la intersección de las calles en esta zona? | Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones. No forman un cruce convencional de cuatro calles, sino que sus accesos están distribuidos de manera irregular entre los edificios. Algunos accesos están cubiertos por arcos. |
| Q3 | ¿Qué tipo de árboles se pueden ver en la zona peatonal? | Veo muy poca vegetación. No puedo confirmar si hay árboles ni decir de qué tipo son. |

E0 conserva la descripción inicial. E1–E3 añaden sucesivamente las tres respuestas. El informe de datos contiene las cuatro descripciones literales acumuladas y sus cuatro consultas cartográficas en inglés, las 1.671 puntuaciones por etapa, las reservas Top-50 y el cambio de posición y coseno de cada candidato en las seis comparaciones. La respuesta Q3 fue sintética y se archivó con su propia procedencia.
Consultas, rankings y diferencias (evidencia local) ·
Procedencia del observador Q3 (evidencia local).

| Tramo | Candidatos que cambian de posición entre 1.671 | Compartidos en Top-10 | Compartidos en Top-50 |
|---|---:|---:|---:|
| E0 → E1 | 1.667 | 5 | 36 |
| E0 → E2 | 1.664 | 4 | 32 |
| E0 → E3 | 1.664 | 4 | 30 |
| E1 → E2 | 1.647 | 8 | 43 |
| E1 → E3 | 1.659 | 9 | 41 |
| E2 → E3 | 1.654 | 7 | 44 |

Las operaciones históricas admitidas usaron GB10. Qwen textual ejecutó BF16/SDPA con ATS. CrossText2Loc usó CUDA FP32 y `direct_mmap_text`. DQ-Pilot usó BF16/SDPA con encoder secuencial. El ranking CT2L mantuvo la celda Centro R0005_C0016 en primera posición de E0 a E3.

| Etapa histórica | Pared API por etapa, en segundos | Cómputo acumulado admitido |
|---|---|---:|
| Qwen textual E0–E3 | 55,097 / 51,453 / 48,947 / 39,969 | 40,198 s de generación |
| CT2L E0–E3 | 34,971 / 34,910 / 35,059 / 25,735 | 18,454 s de carga y 0,0183 s de cosenos |
| DQ-Pilot Q1–Q3 | 94,025 / 52,151 / 55,543 | 82,240 s de generación |

La pared histórica de E0 y E2 textual acaba al llegar a revisión. El detalle de TTFT, carga y paneles aparece en los recibos históricos.
[Cronología histórica y latencias admitidas](#04-integracion-ia-f53_e3_refinement_closure-tiempos-y-ranking-ct2l).

<a id="docs-f53_e3_operational_closure-admisión-f53-y-refinamientos"></a>

#### Admisión F5.3 y refinamientos

El trabajador reconstruyó las doce cláusulas y cotejó la huella de cobertura y de las filas con el sello. La extracción común contiene ocho entidades, cinco relaciones, una negación relacional y dos registros de ambigüedad. Las ocho filas autocontenidas conservan el testigo de cinco filas y las dos relaciones y la ambigüedad adicionales. El resultado mantuvo citas Unicode, participantes, predicados e incertidumbre.

| Evidencia | Resultado admitido |
|---|---|
| Zona peatonal rodeada de edificios | `unknown`, relación afirmada de entorno con ambos participantes citados. |
| Acceso desde el espacio peatonal a varias calles | `unknown`, relación afirmada con el origen anclado en el mismo turno. |
| Edificio destacado y edificios contiguos | `next_to`, relación afirmada y sustentada por «contiguos». |
| Calles que desembocan en el espacio peatonal | `unknown`, vínculo afirmado con sus dos participantes. |
| «No forman un cruce convencional de cuatro calles» | Negación de la relación `unknown` entre las calles y el cruce. |
| Incertidumbre sobre los árboles | «No puedo confirmar si hay árboles ni decir de qué tipo son». La extracción conserva la duda literal. |
| «sus accesos» | `ambiguous_reference`. Las lecturas «Las calles» y «el espacio peatonal» generan la misma fila admitida. El recibo conserva ambas sin adjudicar el posesivo. |

La coincidencia de las dos proyecciones y la cobertura completa dejaron cero decisiones para Qwen. La extracción y la admisión se basaron en el testimonio. Luego el puerto ordinario de refinamiento recibió la reserva ya fijada.
Filas, citas, participantes, decisiones y huellas (evidencia local).

**OSM.** El adaptador registró cinco decisiones `unverifiable/semantic_review_required`, cero elegibles y cero selectores puntuables. El predicado desconocido, la vecindad fuera del puntaje y la relación negada quedaron trazados. La política exige contención elegible para aportar señal positiva. Se aplicó la rama `no_eligible_osm_claim`, con cero consultas de geometría OSM, ajuste cero en los 50 candidatos y puntuación geométrica nula. El recibo conserva coseno, normalización, puntuación combinada, evidencia y `rank_delta=0` por candidato. Los parámetros del puerto siguieron vigentes, con peso unitario de contención, β de 0,1 y cobertura mínima de 0,5.

**Política visual.** Se registraron cero afirmaciones admitidas, cero tareas y cero ejecuciones VLM. El fallback `no_admitted_visual_claim` conservó el resultado OSM completo, con ajuste visual cero en los 50 candidatos. Las dos etapas produjeron neutralidad válida después de admitir F5.3.
Puntuaciones y orden por etapa (evidencia local).

<a id="docs-f53_e3_operational_closure-ranking-final-y-cartografía"></a>

#### Ranking final y cartografía

| Posición final | Celda canónica abreviada | Similitud coseno |
|---:|---|---:|
| 1 | Centro R0005_C0016 | 0,263062 |
| 2 | Centro R0004_C0015 | 0,257428 |
| 3 | Centro R0004_C0016 | 0,251432 |
| 4 | Centro R0005_C0001 | 0,251263 |
| 5 | Centro R0001_C0027 | 0,250487 |
| 6 | Centro R0002_C0022 | 0,247545 |
| 7 | Centro R0017_C0012 | 0,247446 |
| 8 | Centro R0025_C0029 | 0,247094 |
| 9 | Retiro R0018_C0004 | 0,244552 |
| 10 | Centro R0007_C0023 | 0,242908 |

El agrupamiento vigente publicó cero grupos. El subconjunto contiguo de E3 no alcanza el mínimo de cinco candidatos. La política comprueba adyacencia sin diagonales y hueco máximo de 100 m. La lista conserva diez resultados y el orden exacto de CT2L. Las cifras de la tabla son similitudes de coseno. Se validó que cada centro candidato cae dentro de su polígono canónico. Diez celdas finales en GeoJSON (evidencia local).

La API final coincidió con el snapshot persistido. El SSE conectado en vivo y el replay con `Last-Event-ID` devolvieron los eventos 96–99 en el mismo orden y con el mismo contenido. Chromium comprobó el frontend real a 1440 × 900 y 390 × 844. Validó diez IDs, posiciones, puntuaciones renderizadas, diez celdas MapLibre sobre teselas vectoriales locales, ausencia de grupos y selección sincronizada entre mapa y lista. El navegador usó una imagen local con red externa deshabilitada.
API final (evidencia local) ·
SSE en vivo (evidencia local) ·
Replay SSE (evidencia local) ·
Chromium (evidencia local) ·
Escritorio (evidencia local) ·
Móvil (evidencia local).

<a id="docs-f53_e3_operational_closure-latencia-y-liberación"></a>

#### Latencia y liberación

| Medición de esta continuación | Resultado |
|---|---:|
| Extracción determinista total | 3,120 ms |
| Reconocedor dentro de la extracción | 2,269 ms |
| Control de cobertura dentro de la extracción | 0,008 ms |
| Construcción del catálogo del selector | 0 ms |
| Validación y admisión común | 6,710 ms |
| Verificador OSM neutro | 0,090 ms |
| Geometría y puntuación OSM | 1,299 ms |
| Aplicación de la política visual | 5,391 ms |
| Agrupamiento espacial | 1,201 ms |
| Publicación persistente del resultado | 228,105 ms |
| Preflight DQ56 | 8,331 s |
| Ejecución aislada, incluido arranque y sondeo | 1,212 s |
| Postflight y liberación | 8,182 s |
| Pared de continuación hasta verificar API y SSE | 20,121 s |
| Validación adicional en Chromium | 4,360 s |
| Pared total hasta cierre de los servicios privados | 24,643 s |

La tabla combina tiempos de subfunciones y tiempos envolventes. Las duraciones de cómputo y sus respectivas paredes tienen orígenes distintos.

| Intento F5.3 archivado | Dispositivo efectivo | Generación | Pared API hasta el terminal | Resultado |
|---|---|---:|---:|---|
| Histórico restringido | CPU BF16 | 319,499 s | 374,993 s | `STOPPED_MEMORY` |
| V4 | CPU BF16 | 351,926 s | 407,984 s | `INVALID_F53_EVIDENCE` |
| V5 | GB10 CUDA BF16/SDPA | 100,917 s | 144,099 s | Presupuesto agotado |
| V6 | GB10 CUDA BF16/SDPA | 17,873 s | 58,213 s | `unknown_reference` |
| V7 | GB10 CUDA BF16/SDPA | 9,292 s | 50,622 s | `unresolved_negation` |
| Filas autocontenidas | GB10 CUDA BF16/SDPA | 11,854 s | 52,966 s | `conflicting_entity_anchor` |
| Condicionado v2 | CPU determinista | 0 s | 20,121 s hasta cotejar API y SSE | Admisión completa y refinamiento neutro válido |

Las arquitecturas, contratos y terminales difieren entre filas. La medición determinista cubre un solo caso sin señal OSM elegible. Las estimaciones de campaña siguen en 64,29 h sin reutilización y 24,90 h con reutilización ideal.
[Intentos CPU/CUDA anteriores](#04-integracion-ia-f53_e3_refinement_closure-rendimiento-y-liberación).

La preparación de la API detectó Pillow ausente antes del preflight y del consumo de la autorización. Se conservó ese diagnóstico y se usó Pillow del entorno independiente ya instalado. El worker CPU se ejecutó una vez bajo DQ56 y StageLease. MemoryGuard registró tres observaciones `OK`. Systemd registró 1,679 s de CPU, un pico de memoria del cgroup de 6,7 MiB y cero swap en ese cgroup. El postflight acreditó salida 0, cgroup retirado, cero procesos CUDA y permiso liberado. Se cerraron el navegador y la API privada y se retiró su socket. El servicio de 8080 respondió HTTP 200 antes y después.

Tras el cierre se cotejaron 616 archivos históricos, 39 activos del intento anterior, las cuatro listas completas, las preguntas y respuestas, la reserva, los nueve JPEG y los terminales archivados contra sus huellas. El expediente privado añadió dos etapas de refinamiento y preservó los registros previos.
Monitor y postflight (evidencia local) ·
Systemd (evidencia local) ·
StageLease (evidencia local) ·
Recibo final (evidencia local).

<a id="docs-f53_e3_operational_closure-inventario-y-siguiente-prioridad"></a>

#### Inventario y siguiente prioridad

La consulta de solo lectura al servicio ordinario confirmó perfiles CPU de Qwen textual, DQ-Pilot y VLM, con recuperación CUDA FP32. Los perfiles GB10 de desarrollo conservan sus propios recibos y alcances. El entorno anfitrión geoespacial sigue separado de los entornos de inferencia.

| Componente | Estado, dispositivo y calificación | Python y dependencia de `vllm-docker` | Latencia y trabajo pendiente |
|---|---|---|---|
| Qwen textual | E0–E3 históricos admitidos en GB10 BF16/SDPA. Perfil ATS disponible por configuración. El E3 archivado fijó explícitamente el intérprete independiente. Ordinario en CPU. | Venv DQ56 ARM64 con Torch 2.11 +cu130 y Transformers 5.9. Comprobar la procedencia en todos los puntos de entrada ordinarios y factoriales y retirar el soporte histórico que aún se importe desde `vllm-docker`. | E3 acreditó 7,742 s de generación y 39,969 s de pared. Faltan robustez de actualizaciones y activación ordinaria calificada. |
| CrossText2Loc | Recuperación exhaustiva acreditada y ordinaria en GB10 CUDA FP32 `direct_mmap_text`, con 1.671 puntuaciones por etapa de este expediente. | Imagen fijada para las operaciones acreditadas. Lock propio de NumPy 1.26.4, Torch/TorchVision cu130 y rueda CLIP ya preparados. Falta materializar el entorno propio y cotejar el lanzador y sus importaciones fuera de `vllm-docker`. | E3 acreditó 4,716 s de carga, 0,0066 s de cosenos y 25,735 s de pared. Falta equivalencia binaria y de las 1.671 puntuaciones en el puerto independiente y su paridad factorial. |
| DQ-Pilot | Q1–Q3 históricos admitidos en GB10 BF16/SDPA con encoder secuencial. El paquete del Q3 admitido fijó el runtime independiente. Perfil ordinario CPU. | Venv DQ56 ARM64 acreditado para el paquete Q3. DQ56 histórico usó paquetes de `vllm-docker`. Falta comprobar todos los arranques ordinarios y factoriales y retirar esa ruta del servicio. | Q3 admitido en 16,407 s de generación y 55,543 s de pared. Pendientes robustez de novedad y anclaje, mejoras de carga y activación ordinaria. |
| F5.3 híbrido condicionado | E3 funcional cerrado con determinismo CPU. Perfil Qwen3-8B GB10 BF16/SDPA `gb10_ats_static` calificado previamente en un control, con LMFE y tokenizer locales. | Ruta determinista actual en `.venv-geo`. Rama Qwen con venv DQ56 independiente sellado. Falta acreditar el menú real de selección híbrida bajo ese runtime. | Extracción determinista de E3 en 3,120 ms. Control GB10 aislado anterior de 25,08 s de generación. Pendientes robustez del control de cobertura, diez bloqueos justificados, generalización, gestión de fallos, integración ordinaria, equivalencia factorial y calibración. |
| Qwen3-VL-8B | Perfil conjunto GB10 BF16/SDPA `gb10_ats_joint` acreditado en desarrollo. En E3 se aplicó la política visual en CPU con cero inferencias. Servicio ordinario CPU de una vista. | Venv DQ56 es candidato para el perfil conjunto. Falta calificar el intérprete independiente con procesador, gate y claims reales y cerrar cualquier dependencia de `vllm-docker` en la factoría ordinaria. | H33 acreditó 100,500 s de pared para cuatro vistas y 16 veredictos en GB10. Pendientes robustez, latencia representativa, equivalencia y activación ordinaria. |

La siguiente prioridad es materializar y verificar el entorno propio de CrossText2Loc a partir del lock y la rueda CLIP ya preparados, y auditar los imports efectivos del host, Qwen textual, DQ-Pilot y VLM. El paso de verificación CUDA se preparará de forma aislada y con autorización singular si requiere inferencia. El cotejo comparará los 1.671 cosenos, Top-50 y tiempos por fase con una referencia archivada. El cierre de E3 acredita el recorrido funcional. B-11 sigue abierto para la calificación científica, el observador aislado y la equivalencia del frontend con el ejecutor factorial.
[Entornos, locks y recibos](../../../docs/TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo) ·
[ROADMAP](../../../docs/TFG_COMPLETION_ROADMAP.md#plan-vigente-de-cierre--30-de-noviembre-de-2026).

## 11. Configuración

Fijar la vía de extracción, las reglas y el orden del menú para cada ensayo. En una permutación de control cambiar solo la presentación de las alternativas.

## 12. Dependencias

Se requieren los bloques originales, las decisiones revisadas y las versiones de reglas. El modelo y sus recursos se necesitan únicamente en la rama que lo invoca.

## 13. Dispositivo y justificación

La validación de estructura y citas se ejecuta en CPU. Un resultado determinista se registra separado de una ejecución con modelo.

## 14. Optimizaciones

Comprobar primero las reglas evita invocar al selector para una cláusula ya resuelta. Registrar la vía efectiva permite estimar el ahorro.

## 15. Problemas encontrados

El decodificador puede respetar el formato y producir un hecho inexistente. Una ambigüedad de referente afecta a la validez de la evidencia posterior.

## 16. Soluciones

Exigir correspondencia literal y retener los casos ambiguos. Contrastar el menú en más de un orden y registrar la falta de abstención como fallo.

## 17. Experimentos

Los controles comparan salida libre, salida estructurada, cobertura de reglas y soporte de los traspasos archivados.

## 18. Resultados positivos y negativos

### Criterio de interpretación · desarrollo exterior

La preparación I01–I20 abarca fuentes independientes, anotación asistida y contraste de motores estructurados. Los JSON inválidos y los fallos de LMFE motivaron comprobar separadamente validez del esquema y soporte literal. Una salida que cumple el esquema aún puede inventar un hecho. Para cada cláusula se cotejan cita, referente, polaridad y condición aplicable. La cobertura de tres traspasos archivados pasó de 2/3 a 3/3. Farmacia y asfalto no fuerzan una geometría. En H33 la contención se mantuvo al añadir propiedades visuales. Se conserva el selector condicionado y la vía determinista para aislar el factor VLM.

[Implementación y reproducción](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

Las pruebas distinguen cobertura de reglas, resolución del menú y corroboración geométrica. Un cierre archivado del perfil común H33 siguió la ruta determinista y un H28 E3 archivado se bloqueó por cobertura. La prueba semántica archivada del menú resoluble coincidió con la referencia en ambos órdenes. El caso ambiguo no alcanzó la abstención requerida y deja pendiente la calificación en Atlas. Cierre del contraste (evidencia local) · [Implementación](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md).

El candidato incorpora el control independiente de respaldo locativo en
la admisión que aplica el handoff. Conserva una decisión locativa abierta
solo con una aclaración final y afirmativa en el mismo bloque, referida a
un antecedente único. Un voto sin respaldo pasa a abstención, deja la
cobertura incompleta y conserva exacto el ranking de entrada. El recibo
guarda la opción nativa y las alternativas corroboradas. El prompt y
la gramática del selector conservan sus identificadores. La calificación
protegida debe volver a cotejar los dos órdenes resolubles y la abstención
nativa del control ambiguo. V03 y V07 usan la extracción determinista
visual con OSM desactivado.
[Admisión del selector](../../../backend/atlas_api/dialogue_refinement_selector_candidate.py) ·
Regresión CPU (evidencia local).

La calificación local posterior en GB10 usó el selector vigente con los
tres testimonios ya fijados. Los dos órdenes positivos devolvieron `?` pese
a la referencia independiente favorable a la plaza. El ambiguo devolvió la
abstención esperada. Todos conservaron cero decisiones geométricas y
liberación verificada. La calificación protegida y una selección admitida
en recorrido ordinario siguen pendientes.
[Resultados y recibos](../../../docs/EXPERIMENTS.md#2026-12-09--reactivación-de-gb10-y-serie-h28--h31--h37).

Una prueba de desarrollo añadió el contexto contiguo de cada cláusula
sin alterar el menú. El selector resolvió el orden inverso y se abstuvo
en el directo y en el ambiguo. Los tres terminales se liberaron. La
admisión local del orden inverso dejó dos decisiones de extracción.
Queda pendiente resolver ambos órdenes y acreditar una selección en el
handoff ordinario instalado. El H33 completo siguió la ruta de reglas.
[Control de contexto contiguo](../../../docs/EXPERIMENTS.md#control-del-selector-con-contexto-literal-contiguo) ·
[H33 completo](../../../docs/EXPERIMENTS.md#2026-12-09--contraste-final-v08-de-h33).

## 19. Limitaciones

La mejora sobre tres traspasos es local. La calificación en Atlas requiere mantener también los casos ambiguos y las condiciones de parada.

## 20. Ejecución y reproducción

Tomar la huella del traspaso de la serie, reconstruir sus bloques sin añadir observaciones, aplicar el mismo menú y contrastar cada cita antes de evaluar el refinador.

Los [programas históricos de este componente](scripts) se invocan desde la raíz. Para consultar los parámetros de [`create_f53_technical_fixture.py`](scripts/create_f53_technical_fixture.py) ejecutar `python -B -m fases.05_experimentos.Extractor_Evidencias.scripts.create_f53_technical_fixture --help`. El [índice de movimientos](../../06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva las rutas de las revisiones anteriores.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 11 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-i01-i20-annotation-workflow"></a>Flujo humano I01–I20 · `I01_I20_ANNOTATION_WORKFLOW.md` · `daaeaaff38e9`
- <a id="hist-i01-i20-assisted-annotation"></a>I01–I20-assisted-annotation-v1 · `I01_I20_ASSISTED_ANNOTATION.md` · `7fca8c45ab96`
- <a id="hist-i01-i20-independent-preparation"></a>Preparación del conjunto independiente I01–I20 · `I01_I20_INDEPENDENT_PREPARATION.md` · `0e948fc79280`
- <a id="hist-i01-i20-lmfe-invalid-json-diagnosis"></a>Diagnóstico de JSON inválido en I01-I20 assisted v2 · `I01_I20_LMFE_INVALID_JSON_DIAGNOSIS.md` · `ae97375a21c4`
- <a id="hist-i01-i20-lmfe-v6-cpu-diagnosis"></a>Diagnóstico CPU del fallo LMFE en la anotación v6 · `I01_I20_LMFE_V6_CPU_DIAGNOSIS.md` · `83283d4273fb`
- <a id="hist-i01-i20-remote-acquisition"></a>Adquisición remota I01–I20 · `I01_I20_REMOTE_ACQUISITION.md` · `b6d580e34701`
- <a id="hist-i01-i20-structured-engine-selection"></a>Selección del motor de generación estructurada I01-I20 · `I01_I20_STRUCTURED_ENGINE_SELECTION.md` · `f0c27dc99308`
- <a id="hist-i01-i20-v10-literal-evidence"></a>I01-I20 v10: evidencia literal y spans deterministas · `I01_I20_V10_LITERAL_EVIDENCE.md` · `7492e5c983ad`
- <a id="hist-continuidad-roadmap-1212"></a>Continuidad del desarrollo exterior del TFG · 12 de diciembre de 2026 · `CONTINUIDAD_ROADMAP_1212.md` · `909a324d2ae9`
- <a id="hist-cotejo-automatico-vlm-1212"></a>Cotejo automático de vínculos visuales · `COTEJO_AUTOMATICO_VLM_1212.md` · `5ceccdaa0e1d`
- <a id="hist-validacion-exterior-1211"></a>Evidencia exterior del observador, 11 de diciembre de 2026 · `VALIDACION_EXTERIOR_1211.md` · `1b14eca60042`

</details>
