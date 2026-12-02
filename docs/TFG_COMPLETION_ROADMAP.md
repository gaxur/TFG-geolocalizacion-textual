# Hoja de ruta permanente para completar el TFG

## Propósito y uso

Este documento es la referencia operativa permanente para terminar el TFG de
geolocalización a partir de descripciones y diálogo. Complementa, pero no
sustituye, el alcance de [PROJECT.md](PROJECT.md), las decisiones de
[DECISIONS.md](DECISIONS.md), el registro de [EXPERIMENTS.md](EXPERIMENTS.md) ni
las instrucciones de [AGENTS.md](../AGENTS.md).

Antes de iniciar trabajo sustancial se debe consultar esta hoja de ruta para
identificar estado, dependencias, restricciones y siguiente tarea. Después de
cada tarea sustancial se debe aplicar el [protocolo de actualización](#protocolo-obligatorio-de-actualización),
sin borrar entradas históricas ni promover propuestas a decisiones aceptadas.

Fecha de auditoría inicial: **2026-11-05**.

El [plan vigente de cierre](#plan-vigente-de-cierre--30-de-noviembre-de-2026)
fija las prioridades, la secuencia y las autorizaciones desde el 30 de
noviembre de 2026. Prevalece sobre cualquier planificación histórica
incompatible. Los hitos fechados conservan el alcance de sus evidencias.
Las [dos líneas vigentes](#dos-líneas-de-trabajo-desde-el-2-de-diciembre-de-2026)
ordenan el siguiente trabajo funcional y la activación experimental.
La [custodia PGX de Centro](#2026-12-02--instalación-de-custodia-acreditada-y-validación-operativa-pendiente)
superó la aceptación administrativa. El
[registro de Atlas y la validación ordinaria](#2026-12-02--registro-de-atlas-y-validación-funcional-ordinaria)
recogen los bloqueos efectivos y los alcances funcionales disponibles.
La [auditoría de MemoryGuard](MEMORYGUARD_GB10_AUDIT.md) está cerrada.
El titular aprobó mantener DQ56 v4. La observación en sombra continúa
sobre las operaciones necesarias y autorizadas. La recuperación
factorial previa a la reserva conserva su propuesta.
Los dos [casos independientes de Qwen](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-qwen-en-los-dos-casos-independientes)
acreditaron ejecución y liberación. Ambos fallaron el formato E0 y el
cotejo encontró una pérdida de visibilidad y una pérdida de precisión
referencial. La [auditoría de F5.3](VALIDACION_FUNCIONAL_ORDINARIA.md#auditoría-de-la-abstención-f53-y-alcance-candidato)
documenta la abstención histórica y un alcance nuevo de dos controles
para autorización propia.

## Dos líneas de trabajo desde el 2 de diciembre de 2026

| Desarrollo funcional | Infraestructura experimental |
|---|---|
| 1. Cerrar la validación independiente de Qwen. Dos ejecuciones completadas, rechazo por formato en ambos casos y fidelidad estricta pendiente. Comparador v4 probado offline. | 1. Completar Atlas y acreditar los canales restringidos desde las unidades instaladas. |
| 2. Calificar F5.3 híbrido. Abstención histórica defendible. Instrucciones candidatas probadas offline y alcance real mínimo sellado para autorización propia. | 2. Autenticar la cuenta personal de ChatGPT y Codex del titular, con CLI y egreso sellados. |
| 3. Validar la nueva trayectoria DialogueVPR. E0 de 458 tokens y 64 vistas locales cotejados. | 3. Acreditar el observador automático, su cuota y sus límites de acceso. |
| 4. Calificar VLM sobre el primer handoff con claims admisibles. | 4. Ejecutar Centro tras autorizar el alcance operativo aplicable. |
| 5. Validar la integración. | 5. Acreditar el ejecutor factorial desatendido. |
| 6. Optimizar latencias con las operaciones necesarias. | 6. Acreditar la reutilización factorial segura. |
| 7. Completar el frontend interactivo definitivo. | 7. Acreditar la custodia científica efectiva. |
| 8. Validar las ocho configuraciones. | 8. Calibrar. |
| | 9. Preparar los 50 expedientes definitivos. |
| | 10. Cerrar B-11 científico. |

La calificación funcional de F5.3 y la nueva escena ordinaria son
independientes de Atlas. Cada trabajo usa sus propios permisos, recibos
y criterios de aceptación. Centro conserva 18 operaciones, 11 lanzamientos
GB10, tres rondas, tres llamadas del observador, encadenamiento de huellas,
checkpoints, vetos terminales, recuperación reproducible y la autorización
histórica de E0 disponible. H38–H61 continúa sellado.

GB10 se mantiene secuencial con Qwen textual BF16, CT2L FP32 con permiso
TF32, DQ-Pilot BF16, selector híbrido F5.3 y Qwen3-VL-8B BF16. En CPU
siguen F5.3 determinista, verificador OSM, agrupamiento y administración.
La calificación CT2L acreditada se reutiliza. Campaña provisional de
64,29 h sin reutilización y 24,90 h con reutilización ideal.

El cierre de ambas líneas precede a la reorganización física de las seis
fases oficiales, la limpieza principal, la documentación técnica exhaustiva,
la regresión y reproducibilidad, PR 1 a `main`, la congelación experimental,
la autorización y ejecución de las 400 corridas, el análisis y PR 2.

## Plan vigente de cierre — 30 de noviembre de 2026

El trabajo se ejecuta en la PGX con la NVIDIA GB10 como única GPU. Se
mantienen las etapas CPU de los perfiles aprobados. La sesión ordinaria
autorizada completó E0, CrossText2Loc y diez fotos de Mapillary.
Q1 quedó rechazada por referirse a una imagen candidata. La autorización
se consumió en esa única sesión. La continuación desde E0 con el
prompt del observador físico pasó la validación automática de Q1.
La revisión funcional detuvo la sesión por falta de novedad.
La continuación autorizada con el prompt v2 completó Q1 y su revisión
dirigida. La respuesta del titular produjo E1 y un nuevo ranking CT2L.
La primera Q2 fue rechazada por formato y falta de novedad. La
continuación desde E1 con v3 pasó esos dos controles y quedó
rechazada por anclaje. La regeneración semántica acotada v4 pasó
la revisión de Codex y publicó Q2. El titular respondió y autorizó
los lanzamientos restantes del mismo recorrido. E2, CrossText2Loc y
el panel de nueve JPEG quedaron acreditados. Q3 v3 fue rechazada por
redundancia temática y ambigüedad. La regeneración v4 autorizada
repitió literalmente Q1. La sesión conserva dos rondas respondidas
y el Top-10 de E2 ha sido comprobado en Chromium.
La importación histórica conserva su bloqueo de custodia.
La calificación científica de B-11 sigue abierta y H38–H61 permanece
sellado.

| Bloque | Orden y criterio de salida |
|---|---|
| **A. Validación funcional** | E3 cerrado en una continuación privada determinista autorizada. F5.3 v2 pasó la admisión global. OSM y la política visual registraron neutralidad válida sobre la misma reserva de 50. API, SSE, Chromium, agrupamiento y liberación quedaron acreditados. B-11 científico y la activación ordinaria siguen pendientes. [Informe operacional](F53_E3_OPERATIONAL_CLOSURE.md). |
| **B. Independencia, integraciones y optimización** | Perfil CT2L independiente GB10 FP32 aceptado para E3, con estudio de latencia offline. Qwen v2 verificó el historial E0–E3 en ambos montajes. Su admisión definitiva requiere validación ciega con nuevos casos. DQ-Pilot v2/v4/v5 conserva tres recibos reales y paridad de peticiones offline. Quedan robustez de DialogueVPR, calificación VLM independiente posterior al diálogo, selector F5.3 e integración de los cinco perfiles. GB10 secuencial conserva la prioridad. La calibración medirá latencia acumulada, estabilidad y equivalencia. OSM, F5.3 determinista, Mapillary y agrupamiento permanecen en CPU. [Inventario y estado vigente](TFG_GIT_INTEGRATION_INVENTORY.md#inventario-operativo-de-los-cinco-modelos). |
| **C. Preparación experimental** | Resolver los requisitos de evaluación y acreditar el observador aislado para B-11. Completar y sellar los seis expedientes de calibración y los 50 definitivos, incluida su exclusión fotográfica. |
| **D. Preparación del repositorio** | Migrar físicamente según las seis fases oficiales, ejecutar la limpieza principal a partir del [inventario de las alternativas descartadas](DQ_CIERRE_FLEXIBLE.md#inventario-previo-a-la-limpieza-principal), completar y contrastar la documentación técnica y superar regresión y reproducibilidad. Revisar, autorizar e integrar PR 1 antes de congelar el commit experimental de `main`. |
| **E. Evaluación definitiva** | Tras acreditar todos los requisitos y recibir autorización expresa, ejecutar V01–V08 sobre las mismas 50 descripciones congeladas en ventanas nocturnas autorizadas. El observador Codex aislado aporta las respuestas de los brazos con diálogo a través del contrato común. Conservar los 400 resultados y analizar las ocho variantes de forma pareada. |
| **F. Cierre** | Incorporar resultados, tablas, gráficas, análisis y límites a las fases 5 y 6. Hacer auditoría y limpieza residual, verificar reproducibilidad e integrar PR 2 con autorización. Avisar al usuario cuando sólo quede su memoria LaTeX. |

### Modos de funcionamiento

- **Interactivo ordinario.** El usuario inicia la sesión en el frontend,
  recibe preguntas de DQ-Pilot admitidas por el validador local y
  responde personalmente en lenguaje natural. Qwen y CT2L actualizan
  la descripción, la lista y el mapa tras cada respuesta admitida.
  Cuando el usuario finaliza o se alcanza el límite de rondas,
  se aplican los refinamientos seleccionados y se muestra el Top-10.
  El frontend funciona sin una sesión externa de Codex.
- **Experimental automatizado.** En las pruebas de desarrollo
  automatizadas y las 400 ejecuciones, Codex aporta las respuestas de
  los recorridos con diálogo como observador simulado aislado. Usa las
  evidencias autorizadas del expediente y entrega un literal sujeto
  al mismo contrato y transición de respuesta. Las preguntas pasan
  por la validación local común y la prueba avanza sin aprobación
  humana de las preguntas. El GT queda reservado al evaluador después
  del cierre sellado.

La revisión semántica con Codex se reserva a la calificación dirigida
y a auditorías de desarrollo con evidencia de procedencia. Sus recibos
se identifican por expediente. El ejecutor automatizado emplea la
misma máquina de estados, generador y etapas que el frontend.
[Arquitectura de los modos](DIALOGUEVPR_TECHNICAL_REPORT.md#22-modos-de-ejecución-y-validación) ·
[Aislamiento del observador](FACTORIAL_SIMULATED_OBSERVER.md).

La separación está probada offline. Sigue pendiente acreditar una
trayectoria real de tres rondas y el cierre en el frontend. La
calificación del observador aislado mantiene sus requisitos de acceso,
procedencia y presupuesto antes de la campaña.

### A. Validación ordinaria con Mapillary

El catálogo Centro y Retiro mantiene sus 1.671 candidatos, reserva de
50 y Top-10 de diálogo y salida. El puerto ampliado construye
`InteractiveMapillary` con los metadatos de ambas zonas y la caché
local. El selector aplica `B_adaptive` con nueve o diez vistas
válidas. DialogueVPR iterativo flexible es la modalidad ordinaria.
Admite hasta tres rondas y hasta dos aclaraciones relacionadas por
ronda, con un máximo de nueve interrogativas. Cada respuesta
actualiza la descripción acumulada y ejecuta Qwen textual y CT2L.
El agrupado y el iterativo original quedan en el expediente histórico.
Mapillary es la única fuente ordinaria de fotografías candidatas.
Las fuentes públicas autorizadas pueden aportar evidencia
independiente al observador científico.

La sesión funcional partió de una descripción nueva, con un único POST
y respuestas del titular. El observador Codex aislado y la exclusión
global sellada siguen siendo requisitos del factorial. La importación
del expediente histórico sigue sujeta al sello propio. Esta prueba
funcional registra transiciones, salidas y liberación de recursos. El
cierre científico de B-11 conserva el criterio de observador aislado.

Se mantendrá MemoryGuard, StageLease, DQ56, preflight, postflight,
una autorización efímera por cada pregunta y cero reintentos
automáticos. Registrar Q1–Q3 cuando correspondan, cada respuesta
literal, la descripción acumulada E1–E3 y cada ranking CT2L. Comprobar
la novedad de todas las interrogativas de Q1 a Q3, el veto de
temporalidad y la admisión de señalización fija. Al terminar,
verificar F5.3, OSM, VLM, Top-10, API, SSE, lista y MapLibre, además
de los recibos de salida y liberación. La continuación mantiene GB10,
BF16, SDPA, encoder visual secuencial, generación multimodal conjunta
y el checkpoint original. El perfil previsto de F5.3 CUDA está sujeto
al presupuesto del texto de E3 y a su preflight. En el recorrido
ordinario, el validador local decide la publicación. Los recibos de
Codex documentan la revisión semántica de la calificación supervisada.
La API y el frontend ordinarios retiran la configuración y las ramas
de abstención semántica. El cierre voluntario, el máximo de rondas,
el panel insuficiente y las detenciones técnicas conservan sus estados.
[Comparación e inventario](DQ_CIERRE_FLEXIBLE.md).

La configuración pasó la comprobación en seco del API con Mapillary,
los tres perfiles CUDA previstos y el supervisor Python independiente.
El arranque previsto usa Uvicorn y un socket local propio. La copia
preparada ya contiene los cambios acumulados del runtime DQ56.
Pasaron 82 pruebas de backend y 13 de frontend. Vite completó la
compilación y el frontend de 8080 respondió por HTTP. La comprobación
dejó cero sesiones, lanzamientos, inferencias y solicitudes a Mapillary.
[Alcance pendiente](../.runtime/mvp-general-development/mapillary-ordinary-20261130/session-scope.pending.json) ·
[Recibo offline](../.runtime/mvp-general-development/mapillary-ordinary-20261130/offline-check.json).

La ejecución real terminó en `INVALID_QUESTION`. DQ-Pilot generó
Q1 con el perfil GB10 secuencial y el Python independiente. El
validador vetó «se ve en la imagen» como referencia interna o ambigua.
Quedaron sin ejecutar la respuesta de Q1, E1–E3, las siguientes
preguntas y los refinamientos. Chromium reprodujo el terminal
y mostró los diez candidatos CT2L de E0 en lista y MapLibre. Los
tres workers liberaron los cgroups y StageLease. El backend privado
se cerró. El alcance real consumió un POST y cero reintentos.
Cualquier nueva ejecución requiere su propia autorización.
[Resultado funcional](EXPERIMENTS.md#2026-11-30--sesión-ordinaria-mapillary-detenida-en-q1) ·
[Informe de la sesión](../.runtime/mvp-general-development/mapillary-ordinary-20261130/functional-report.json).

El prompt revisado explicita que el testigo observa el entorno físico.
El plan de continuación conserva E0, los tokens efectivos, el Top-50
y los diez JPEG registrados, con un UUID nuevo. Preparación y control
de integridad superados offline. Tras la autorización, el preflight
vivo condiciona el único lanzamiento de Q1. Quedan pendientes Q2 y
Q3, el handoff de refinamiento y la comprobación integral.
[Comparación de prompts](EXPERIMENTS.md#2026-11-30--prompt-del-observador-físico-y-continuación-desde-q1) ·
[Alcance pendiente](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/authorization-q1.pending.json).

La continuación autorizada usó el plan `4b7a924d7546`, con un
lanzamiento y cero reintentos. Q1 se refirió al entorno físico y
pasó el validador automático. La pregunta y su aclaración volvieron
a pedir los soportales con arcos ya descritos en E0. La revisión
funcional cerró la sesión y conservó el terminal nativo. E0, las
puntuaciones y las fotos importadas coinciden con el origen.
Chromium reabrió el Top-10 de E0 con lista y MapLibre. Q1 acreditó
liberación y se cerró el API privado. La autorización se consumió.
[Resultado](EXPERIMENTS.md#2026-11-30--continuación-mapillary-desde-q1-detenida-por-falta-de-novedad) ·
[Informe funcional](../.runtime/mvp-general-development/mapillary-q1-observer-20261130/functional-report.json).

La continuación desde E0 reutilizó ese mismo E0 y panel Mapillary con
el prompt v2. El plan `81963908dca7` fijó la revisión de cada interrogativa
antes de pedir una respuesta al testigo. El alcance del recorrido incluye
el cierre Flexible, F5.3, OSM, VLM y el Top-10 final.
[Evidencia offline](EXPERIMENTS.md#2026-11-30--novedad-de-las-interrogativas-desde-q1) ·
[Plan pendiente](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/authorization-q1.pending.json).

El titular autorizó ese plan. Q1 se ejecutó una vez tras el preflight,
con terminal nativo `SUCCEEDED`, revisión semántica `ACCEPTED` y cero
reintentos. La API espera la respuesta a «¿Qué tipo de edificio destaca
por su diseño o material en esta zona?». Se confirmó el Top-10 intacto
y la liberación de recursos. La respuesta habilita E1 y CT2L.
[Resultado](EXPERIMENTS.md#2026-11-30--q1-de-la-continuación-con-novedad-admitida) ·
[Informe de Q1](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/q1-functional-report.json).

La respuesta literal de Q1 quedó registrada. E1 y CT2L terminaron
con cierre verificado y preservaron el E0 archivado. El panel de Q2
quedó apto con nueve vistas Mapillary tras recuperar la configuración
de la fuente. El plan `d70f7e40a191` reúne 3.465 tokens y espera permiso
para un lanzamiento. [Resultado de E1](EXPERIMENTS.md#2026-11-30--e1-y-preparación-supervisada-de-q2).

El titular autorizó el plan. El único lanzamiento produjo una Q2
rechazada por el contrato de formato. Codex constató de forma
independiente que la interrogativa volvía a pedir datos de fachadas y
ornamentos ya descritos. El supervisor detuvo la sesión con
`STOPPED_MEMORY` por telemetría de cierre no disponible y el postflight
confirmó la liberación. El Top-10 de E1 permanece visible en el estado
terminal. [Resultado de Q2](EXPERIMENTS.md#2026-11-30--q2-rechazada-por-formato-y-falta-de-novedad).

La continuación conservó los terminales anteriores. Q2 v3 superó
formato y novedad y quedó rechazada por anclaje. La regeneración v4
autorizada obtuvo Q2 válida. La respuesta literal y Codex permitieron
incorporar E2 como adición fiel. CT2L volvió a puntuar los 1.671
candidatos y el panel quedó sellado con nueve fotos de Mapillary.
Q3 v3 fue rechazada por redundancia temática y ambigüedad. La única
regeneración Q3 v4 copió Q1 y fue vetada por el validador. El cgroup
y StageLease quedaron liberados. Chromium verificó el orden de los
diez candidatos y sus diez celdas MapLibre sobre E2. Se conserva
`INVALID_QUESTION` y la autorización de Q3 está consumida.
[Continuación y propuesta](DQ_CIERRE_FLEXIBLE.md#continuación-supervisada-de-q2) ·
[Resultado de Q3](EXPERIMENTS.md#2026-11-30--regeneración-de-q3-y-conservación-de-e2).

El 1 de diciembre se calificó offline la exclusión literal de preguntas
anteriores y se autorizó una sola operación nueva sobre la misma E2.
En NVIDIA GB10, Q3 pasó la validación local y fue rechazada por Codex
por pedir de nuevo el mismo detalle de Q1. Se acreditaron postflight,
preservación del expediente e igualdad del orden de API, SSE, lista y
las diez celdas MapLibre. Quedan pendientes E3 y el Top-10 final.
El trabajo de caso H33 conserva la validación funcional sin diálogo.
El inventario cartográfico y las fórmulas activas se incorporaron a las
fases 2–4.
[Resultado del ensayo](DQ_CIERRE_FLEXIBLE.md#ensayo-de-exclusión-literal-de-q3) ·
[Fase 2](PHASE2_OSM_SNAPSHOT.md#fuentes-en-la-ampliación-centroretiro) ·
[Fase 3](PHASE3_GEOMETRIC_ASSOCIATIONS.md#consumidores-de-centro-y-retiro) ·
[Fase 4](PHASE4_CLOSURE.md#integración-vigente-en-la-galería-ampliada).

El ensayo sucesor autorizó una sola Q3 GB10 con historial compacto.
La salida sobre arbolado superó el validador local y la auditoría
de desarrollo. Codex registró una respuesta sintética e incierta.
Qwen y CT2L completaron E3. El cierre F5.3 CUDA se rechazó
por terminación incompleta. El cierre CPU autorizado por separado
se detuvo por el límite de 360 s heredado de E0 en la política CPU,
que vence antes del watchdog de 480 s del plan F5.3. Ambos
postflights acreditaron liberación. B-11 conserva el cierre del
diálogo **hasta E3 y CT2L** y sigue abierto hasta los
refinamientos y la calificación conjunta. El siguiente paquete debe
resolver la discrepancia de límites y conservar el mismo E3.
[Expediente E3 y cierres F5.3](EXPERIMENTS.md#2026-12-01--q3-válida-y-e3-con-historial-compacto).

#### Antecedentes de la sesión supervisada y de B-11

La única sesión de desarrollo autorizada contó con un POST de inicio y
cero reintentos. La ventana inicial de 60 s fue conforme. E0 y CT2L
reprodujeron texto, tokens efectivos, orden y puntuaciones de los
1.671 candidatos. Se adquirieron diez fotos y se preparó Q1. La ventana
previa a su permiso registró **+1 µs en PSI global `some`** y cero
incremento en `full`, reclaim directo, swap y OOM. El criterio
predeclarado exigía acumulados sin incremento y vetó la etapa. Q1
quedó sin autorización, claim, preflight vivo de lanzamiento ni
inferencia. Se canceló la sesión privada y se preservó E0 con lista,
MapLibre y SSE. Los dos workers retiraron sus cgroups.
[Resultado, tiempos y recibos](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-sesión-con-ventana-pasiva-de-60-segundos).

La detención anterior durante prefill sigue como referencia distinta:
DQ-Pilot codificó diez vistas, ΔPSI global de 9.905 µs frente al límite
de 2.000 µs, ΔPSI local cero y atribución global indeterminada. La
comparación de las generaciones previas confirma que el perfil CUDA
puede generar. El veto más reciente acredita aplicación del criterio
de selección antes de lanzar y deja sin medir su efecto sobre prefill.
[Comparación técnica](DIALOGUEVPR_TECHNICAL_REPORT.md#21-transición-del-encoder-al-prefill-en-gb10).

La prueba con el almacén privado desechable verificó E0, las 1.671
filas CT2L, Top-50, Top-10, los diez JPEG ordenados y el prompt de
Q1 de 3.421 tokens. Persistió un UUID propio, preparó Q1 como primera
operación y encoló E1 tras una respuesta de prueba. La condición
autorizada de 60 s admite un único pulso de PSI `some` de hasta
100 µs, dentro del límite proporcional DQ56 y con confirmación
limpia en un máximo de 3 s. Los 21 escenarios históricos coinciden.
La observación precede al preflight obligatorio de DQ-Pilot.

La búsqueda dirigida localizó sólo fixtures del contrato
`atlas-global-photo-exclusion/v1`. Se acreditó el soporte textual de
la respuesta histórica y la existencia de la foto reservada del
testigo. E0 proviene de un literal fijado en el lanzador. Está
preparada la extracción automática en custodia. El UID ordinario
disponible corresponde al ejecutor y veta la lectura privada. Al
habilitar un contexto de custodia separado, extraer el borrador,
confirmar el fondo aplicable, generar la proyección y aprobar sus
dos SHA-256. Están preparados el generador y la comprobación de Q1
sin modelos. El
titular confirmó que la autorización anterior carece de vigencia
para la siguiente operación. La nueva solicitud queda pendiente
del sello, el paquete definitivo y la aprobación expresa.

La comprobación de solo lectura de la PGX no acreditó un contexto de
custodia ya autorizado. El UID 1000 pertenece a Docker y DQ56 y CT2L
dependen del daemon. Separar custodio, observador y ejecutor exige un
ejecutor sin escalación y la interfaz acotada de su operador. El
StageLease canónico conserva su único supervisor. Está preparada la
intervención para habilitar las identidades, el socket y transferir
sólo el archivo de desarrollo necesario. La provisión y la calificación
efectiva están pendientes.
[Propuesta para el administrador](PGX_CUSTODIA_OBSERVADOR.md).

La importación real sigue detenida. Quedan pendientes la exclusión
real del panel, la observación de 60 s en vivo, la inferencia, el
Top-10 final, su presentación y la liberación. Si el filtro rechaza
un JPEG, reconstruir únicamente con el selector ordinario y ligar
el nuevo panel a su prompt y tokens efectivos.
[Auditoría y solicitud pendiente](DQ_ITERATIVE_CONTEXT_VALIDATION.md#auditoría-del-manifiesto-y-autorización-pendiente) ·
[Procedimiento de custodia](PHASE5_GEOGRAPHIC_EVALUATION.md#generación-y-sellado-en-custodia).

La trayectoria conserva DialogueVPR flexible, `B_adaptive`, Top-10
y nueve o diez fotos según disponibilidad válida. DQ-Pilot original
con checkpoint original, BF16, SDPA y `gb10_ats_sequential` codifica
en orden y genera sobre el panel conjunto. Es el único generador de
preguntas. Se aplican los validadores existentes, la señalización fija,
los vetos a elementos temporales o redundantes y el historial revisado
para Q2 y Q3, con principales, aclaraciones, respuestas y detalles
desconocidos. El flujo admite la terminación válida prevista en el
protocolo y mantiene desactivada la abstención semántica automática.

| Etapa | Perfil para la validación ordinaria |
|---|---|
| Qwen3-8B textual, E0 y actualizaciones | GB10 BF16 |
| CrossText2Loc tras cada texto admitido | GB10 FP32 |
| DQ-Pilot Q1–Q3 según el protocolo | GB10 BF16, SDPA y encoder secuencial |
| F5.3 y verificador geométrico OSM | CPU, extracción BF16 restringida y geometría vigente |
| Qwen3-VL-8B | GB10 BF16/SDPA, worker conjunto |

El cierre de B-11 exige recorrido ordinario con preguntas válidas,
respuestas fundamentadas, actualizaciones y recuperaciones, Q2 y Q3
con el historial revisado cuando correspondan, F5.3, OSM, VLM, ranking
final y frontend. Cada etapa debe acreditar término y liberación.
Un piloto funcional por recuperación, una validación integral continua
y una validación científica con observador aislado tienen expedientes
y criterios de aceptación propios. Los resultados parciales y las
detenciones permanecen registrados.

El piloto histórico y el observador siguen sujetos a custodia.
El corpus y el piloto público preparados durante ese bloqueo
quedan registrados como antecedentes. La acreditación del observador
aislado continúa pendiente para el cierre científico de B-11.
[Trabajo independiente](TFG_TRABAJO_INDEPENDIENTE.md).

### B. Optimización final y entorno propio

- **Orden vigente desde el 1 de diciembre.** Se acepta la consolidación
  individual dentro de los alcances acreditados. El selector híbrido
  F5.3, VLM posterior a DialogueVPR y la validación ciega de Qwen y
  DQ-Pilot cuentan con dos escenas funcionales de desarrollo selladas.
  Qwen E0 Centro tiene autorización condicionada y está bloqueado por
  custodia efectiva antes del preflight DQ56. CT2L conserva su
  calificación exacta en GB10 y espera una consulta admitida para
  sellar el alcance de Centro.
  [Intervención de custodia](PGX_CUSTODIA_INTERVENCION.md) ·
  [Orden definitivo](#orden-definitivo-vigente).

- F5.3 CUDA está integrado como perfil seleccionable. La prueba
  ordinaria en GB10 pasó con 25,30 s de generación, 76,16 s de pared
  con OSM, los mismos resultados de admisión, puntuaciones y rankings,
  cgroup y StageLease liberados. CPU sigue como valor predeterminado.
  Se conservan las referencias de generación de 204,02 s CPU,
  22,92 s CUDA histórico detenido y 25,07 s CUDA estático completado.
  El límite de desarrollo se fija en 2.139 posiciones y lo verifica
  la tokenización de cada operación. La promoción general requiere
  cubrir más entradas admitidas y calificar el entorno independiente.
  [Evidencias y alcance](TFG_TRABAJO_INDEPENDIENTE.md#f53-en-gb10).
- La reutilización de pesos de Qwen se descarta para esta entrega.
  CT2L separa la última producción textual de F5.3 en V02/V04 y
  V06/V08. Mantener la residencia cruzaría el StageLease y adelantar
  la extracción cambiaría el handoff. Se conservan las equivalencias
  de resultados y los recibos factoriales.
- Tras la integración, medir ahorro de reutilizar embeddings, reducir
  asignaciones y cargas, eliminar tokens verdaderamente innecesarios y
  anticipar fotos. Conservar calidad, prompt, panel y metodología.
  Limitar los demás cambios a mejoras significativas en Mapillary,
  caché, deduplicación, CT2L, geometría OSM, persistencia y ejecutor.
- Conservar en VLM Qwen3-VL-8B-Instruct, worker conjunto, encoder
  reutilizado, gate conservador, claims y OCR, Top-50,
  `original_beta_0.1`, β=0,1, λ=0, Min-Max sobre Top-50, ausencia
  de penalización por falta de fotos y fallback exacto. Fijar
  cobertura y presupuesto tras calibración de coste y precisión.
- Mantener el entorno actual durante A. El inventario de solo lectura
  ya identificó paquetes y ABI de DQ56, la inyección del backend y el
  decodificador local F5.3. Durante el bloqueo se permite instalar en un
  entorno aislado. Tras la calificación, adaptar servicios, scripts,
  workers y DQ56, verificar CUDA y los cuatro modelos principales,
  y medir equivalencia y rendimiento. Comprobar imports y binarios, configuración,
  ejecutables, checkpoints, montajes y endpoints antes de eliminar
  las referencias activas. Las instalaciones grandes requieren
  autorización. El cotejo posterior resolvió 62 paquetes declarados
  y 86 requisitos activos. Nueve paquetes del recibo DQ56 tienen
  un candidato coincidente en caché por metadatos, ABI y `RECORD`.
  La prueba de imports con CUDA oculta confirmó 89 binarios
  mapeados desde el entorno histórico, 16 bajo `nvidia/`.
  [Inventario y cotejo](DQ_ITERATIVE_CONTEXT_VALIDATION.md#inventario-de-paquetes-y-bibliotecas-para-la-migración).

### C. Preparación y calibración

| Partición | Requisito y estado |
|---|---|
| Calibración | Seis ubicaciones independientes, 0/6 admitidas. Priorizar Plaza de España y las alternativas de Estanque Grande. El dato posicional o la incertidumbre pendiente bloquean la admisión. |
| Definitiva | 50 ubicaciones independientes, 0/50 admitidas. Centro y Retiro aportan 25 cada uno, con 8 cortas, 9 medias y 8 largas por zona. Catálogo conjunto de 1.671 sin cuotas regionales de recuperación. |

El cotejo del material local confirma que la copia a resolución
completa de la orilla de Estanque Grande de 2021 contiene coordenadas
EXIF, sin tags de rumbo ni incertidumbre horizontal. Las otras dos
alternativas conservan geotag nominal y requieren original y
evidencia independiente de posición. Plaza de España mantiene el
error reportado por la cámara pendiente de acreditación. El
borrador sintético de Plaza de España ocupa 114 de 300 posiciones
CT2L en español. La composición cartográfica manual y tres
adiciones visibles de ejemplo ocupan 79, 101, 120 y 143 posiciones.
La medición del texto efectivo de Qwen y sus actualizaciones se
reserva a una calificación autorizada.
Las cabeceras originales de dos alternativas de Estanque Grande
contienen coordenadas y carecen de incertidumbre horizontal y
rumbo. Ambas siguen pendientes de acreditación posicional.
[Estado de las fuentes](PHASE5_GEOGRAPHIC_EVALUATION.md#comprobación-local-de-los-originales-y-copias).

El custodio conserva el marco sellado y el orden de reservas. Toda
modificación formal requiere autorización, justificación y procedimiento
predeclarado con reparto, bandas, independencia, sustituciones y sesgo
de cobertura. Se eligen ubicaciones por disponibilidad de evidencia,
sin usar resultados de recuperación. La admisión exige autor, fuente,
URL o ID, licencia, fecha de captura, posición de cámara, incertidumbre
acreditada, orientación disponible, metadatos, SHA-256 y
correspondencia geográfica. Las descripciones son sintéticas, naturales,
en español y se fundamentan en lo observable. Se registran modelo,
instrucciones, fuentes, literal, palabras, tokens y hash. Se comprueba
el límite CT2L de 300 tokens con las actualizaciones, se prepara la
galería privada para revisión personal y se declara la ausencia de
revisión humana independiente.

La exclusión global se verificará sobre los manifiestos definitivos por
ID, fuente, secuencia, SHA-256, huella perceptual, recortes, escalados y
derivados. La correspondencia entre fotos privadas y consultas queda en
custodia. El observador Codex usa sólo preguntas, historial permitido y
evidencia privada del lugar. Debe acreditar segundo UID, grupo de socket,
permisos y separación efectiva de rankings, scores, fotos candidatas,
estimaciones y otros resultados. Se verifica caché, procedencia,
reanudación, cuota y corte nocturno seguro. Los 469–471 créditos son
una estimación histórica provisional. Alta de cuentas, cambios de
permisos y compra de créditos requieren autorización.
[Observador](FACTORIAL_SIMULATED_OBSERVER.md#identidades-permisos-y-presupuesto-de-la-campaña).

Calibrar con los seis expedientes admitidos la calidad de preguntas y
respuestas, el diálogo flexible, OSM y ponderaciones, VLM y cobertura,
reranking, agrupamiento espacial y perfiles CPU/GPU. Elegir la variante
predeterminada mediante criterios predeclarados. Fijar para Flexible
el máximo de nueve interrogativas por consulta, con hasta tres
principales y seis aclaraciones distribuidas en tres rondas. Antes
de congelar registrar el tratamiento de fallos y los denominadores.

### D. Repositorio y PR 1

La reorganización física principal y la limpieza se completan **antes
de las 400 ejecuciones**. Inventariar componentes, rutas, imports,
servicios, documentación, manifiestos, hashes y expedientes históricos.
El mapa de migración asignará código, scripts, configuración, datos,
artefactos, imágenes, tests y resultados a las seis fases oficiales,
con ubicaciones comunes justificadas para componentes transversales.
Actualizar backend, frontend, workers, Nginx, servicios, contratos,
instalación y documentación. Validar las 1.671 imágenes verificadas,
embeddings, manifiestos y comportamiento con regresiones. Custodiar el
GT fuera del pipeline y GitHub y reutilizar los artefactos pesados.

Identificar scripts, tests, configuraciones y duplicados prescindibles
en un inventario de limpieza que preserve la evidencia histórica.
Solicitar autorización antes de eliminarlos. Para cada fase completar y
contrastar con código, configuración, pruebas y recibos la arquitectura,
algoritmos, parámetros, entradas y salidas, contribuciones propias y
externas, experimentos, alternativas, límites y reproducción. El
informe técnico de DialogueVPR debe conservar explícitamente la
evolución CPU/GB10, DQ56, integración, preguntas, validadores, contexto
iterativo, recuperación y mediciones. La memoria LaTeX queda a cargo
del usuario, incluida su compilación.

PR 1 contiene desarrollo, optimización, reorganización y documentación
técnica. Revisar la rama y los cambios locales, `.gitignore`, secretos,
GT, cachés, checkpoints y archivos grandes. Preparar commits y
descripción. Commits, push, creación de PR y merge requieren autorización
expresa en sus etapas. Tras integrar, registrar SHA de `main`, modelos,
datos, dependencias, prompts, configuración, manifiestos y huellas.

#### Estado Git observado el 1 de diciembre de 2026

Ambos directorios debajo de `/home/dataai/Projects/TFG_Marcos/`
son worktrees del mismo repositorio
`https://github.com/gaxur/TFG-geolocalizacion-textual`, remoto
`origin` para fetch y push. La comparación usa las referencias
locales disponibles, con `origin/main` en
`f0666a0aa645c42d744a74d245a60402c4c5ea16` y sin fetch.

| Checkout | Rama y HEAD | Diferencia de commits frente a `origin/main` | Pendientes de push a su upstream | Cambios locales durante el cotejo |
|---|---|---|---:|---|
| `TFG-geolocalizacion-textual` | `main`, `aad227ebf454c446217b8d6d5198befe06673a50`, «docs: add TFG completion roadmap» | 1 detrás y 0 delante | 0 | 64 archivos rastreados modificados y 241 sin rastrear. Incluyen el backend nativo, optimizaciones CUDA, frontend, preparación ampliada, pruebas, documentación y cambios preexistentes en LaTeX. |
| `TFG-geolocalizacion-textual-maplibre-pgx` | `feature/mvp-maplibre-progress-pgx`, `70d740bd38801e99d61604351f91e5f3d7f86ae4`, «feat: integrate browser DialogueVPR workflow» | 1 detrás y 2 delante | 0 | 36 archivos rastreados modificados y 158 sin rastrear. Incluyen adaptadores de diálogo, OSM, VLM, frontend y pruebas de variantes. |

Los dos commits exclusivos de `feature/mvp-maplibre-progress-pgx`
son `fa87300` y `70d740b`. La rama coincide con su upstream
local y su worktree conserva cambios sin commit. Los otros
worktrees son `/tmp/opencode/tfg-integrated-app` en
`feature/integrated-app` (`3d409f7`), `tfg-integrated-clean-pr`
detached (`def1435`), `tfg-pr2-browser-dialogue` en
`review/pr2-browser-dialogue` (`1846376`), `tfg-pr3-freetext-operational`
en `review/pr3-freetext-operational` (`8737f62`) y
`.runtime/dq-flex-batch-development/source-qwen-fidelity-v2`
detached (`3d409f7`). Las restantes ramas locales son
`feat/f510-f511-h11-h25` (`b2316a5`),
`feat/f510-f511-h11-h25-unordered` (`3010c91`) y
`review/pr1-maplibre-pgx` (`fa87300`). Las refs remotas
locales corresponden a `main`, las dos `feature/` y las
tres `review/`.

El recorrido verificado reside en el checkout principal. El
backend nativo y el frontend ampliado están bajo sus directorios
`backend/` y `frontend/`. El adaptador de refinamiento carga
módulos geométricos, extracción híbrida, agregación visual y
runner V4 desde el checkout maplibre-pgx. Los workers GB10 y
el sellado DQ56 están en `scripts/` del checkout principal y
las copias operativas privadas en `.runtime/`.

La rama de salida de la PR 1 definitiva sigue por fijar.
`review/pr1-maplibre-pgx` identifica una preparación anterior
de MapLibre. La PR de cierre requiere reconciliar ambos
conjuntos de cambios sobre una rama de integración con base
`origin/main`, completar la reorganización y validar el diff
antes de publicarla. En esta revisión solo se inspeccionó Git.
[Cierre funcional y módulos activos](PHASE4_CLOSURE.md#integración-vigente-en-la-galería-ampliada).

### E. Requisitos de entrada y campaña

- [ ] Validación integral de DialogueVPR, observador aislado y cierre de B-11.
- [ ] Optimización terminada, F5.3 CUDA calificado o CPU justificado y entorno Python independiente.
- [ ] Admisión desatendida de Qwen textual acreditada con una política común a frontend y factorial, con terminal reproducible para los bloqueos.
- [ ] Seis expedientes de calibración y 50 definitivos admitidos y sellados, exclusión verificada, cuota acreditada y calibración concluida.
- [ ] Reutilizaciones equivalentes acreditadas con procedencia verificable.
- [ ] Reorganización, limpieza principal, documentación técnica contrastada, regresiones y reproducibilidad acreditadas.
- [ ] PR 1 creada, revisada e integrada y commit experimental de `main` identificado con activos y perfiles congelados.
- [ ] Autorización expresa para ejecutar la campaña.

V01–V08 conservan Qwen textual y CT2L, y alternan DialogueVPR, OSM
y VLM como en la [matriz factorial](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).
Se usan N=50 para CT2L, OSM y VLM, K_dialogue=10, K_output=10,
tres rondas principales como máximo y un único espacio de búsqueda
de unos 4,5 km². H33 queda como referencia medida de V04,
587,908 s hasta API y unos 9 min 48 s hasta API y lista. Los nuevos
tiempos favorables, esperados y conservadores por variante requieren
mediciones integrales con supuestos declarados.

La proyección actual con las medidas E0–E3 y tres rondas por brazo con
diálogo estima 64,29 h sin reutilizar y 24,90 h con reutilización ideal,
un ahorro de 39,39 h (61,3 %). Combina la pared F5.3 CPU detenida de E3
con la geometría observada en H33. La sensibilidad CUDA (54,35 h y
19,93 h) aplica solo el delta del control calificado. E3 queda fuera de
esa calificación. Los límites ideales E0 y CT2L
400→50, DialogueVPR 200→50, F5.3 y OSM 200→100 y respuestas Codex
hasta 600→150 requieren equivalencia de entradas, perfiles, estados,
rankings y evidencias. Una entrada VLM que cambia con OSM requiere
revalidación. Cada fila conserva su identidad y fallos. Registrar
inferencias y respuestas nuevas, reutilizaciones, latencia medida,
tiempo de campaña, recursos y cuota. [Proyección y supuestos](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-con-las-mediciones-de-e3).

Las 37 comprobaciones offline nuevas verificaron, con fixtures,
caché del observador ligada al historial, exclusión, reanudación,
gate, claims y composición OSM/VLM. La equivalencia archivada de E0
y CT2L cubre una entrada de desarrollo. Las reutilizaciones de
inferencia entre variantes siguen pendientes de acreditación.
[Verificación dirigida](EXPERIMENTS.md#2026-11-30--comparación-de-prefill-y-admisión-pasiva-en-gb10).

Ejecutar con persistencia y reanudación sobre el commit congelado,
en las ventanas autorizadas y con denominadores y fallbacks
predeclarados. Medir Recall@1/5/10 y Recall@50 inicial, GeoRecall@K a
50 y 100 m, media y mediana de distancia Top-1, región, mejoras,
degradaciones y empates, latencias totales y por etapa, rondas,
preguntas, aclaraciones, tiempo del observador simulado, memoria,
CPU/GPU, fallos, fallbacks y cobertura fotográfica.

### F. Análisis y publicación

Analizar los efectos e interacciones de los tres factores sobre las
mismas 50 ubicaciones, con análisis por longitud, región, dificultad,
cobertura, estabilidad, latencia y errores. Identificar precisión,
latencia, eficiencia y equilibrio de cada variante, y documentar la
ganadora experimental. La variante predeterminada procede de
calibración y su revisión posterior requiere validación independiente.

Completar en fases 5 y 6 resultados, tablas, gráficas, análisis,
limitaciones y reproducción. Después de una auditoría final y limpieza
residual controlada, preparar PR 2 para resultados y cierre. Revisar
archivos publicables y solicitar autorización para las operaciones Git
y el merge. Registrar GitHub actualizado y avisar al usuario para que
finalice personalmente la memoria.

## Índice de las seis fases oficiales del TFG

Las fases oficiales ordenan la documentación, los resultados y la memoria.
Los identificadores técnicos F0–F5.x, P0–P7, A, B, H y D se conservan en
contratos, decisiones y expedientes. La numeración histórica de fases en los
apartados C–M sigue el plan técnico. [Dependencias](#dependencias-y-orden-de-cierre)
y [bloqueos](#riesgos-y-bloqueos-activos) mantienen la trazabilidad de ese plan.

| Fase oficial | Ubicación principal y recursos |
|---|---|
| **1. Estado del arte y técnicas de geolocalización mediante lenguaje natural** | [Estado del arte](STATE_OF_THE_ART.md) y [bibliografía](../latex-memory/bibliografia.bib) para Text-to-Location, VPR, CrossText2Loc, DialogueVPR, CLIP y métodos multimodales. Las alternativas y sus requisitos se recogen en [requisitos de datos y modelos](DATASET_MODEL_REQUIREMENTS.md) y [opciones de indexación](INDEXING_OPTIONS.md). Las contribuciones propias se documentan en las fases 2–6. |
| **2. Obtención y preparación de cartografía OSM de Madrid** | [Snapshot F2](PHASE2_OSM_SNAPSHOT.md), [geometría y asociaciones F3](PHASE3_GEOMETRIC_ASSOCIATIONS.md) y [ampliación](PHASE_MADRID_EXPANSION_PROPOSAL.md). Fuentes Overpass y Geofabrik, D004 y Centro/Retiro, nodos, vías, relaciones, membresías, etiquetas, multipolígonos, CRS 4326/3857/25830, STRtree y control de integridad. Insumos en `data/raw/osm/`, derivados en `data/processed/osm/`, gestión temporal en el expediente Carto de `.runtime/`. |
| **3. Catálogo de candidatos y representaciones geográficas y visuales** | [Catálogo F1](PHASE1_GEOGRAPHIC_CATALOG.md), [contratos visuales F4](PHASE4_VISUAL_CONTRACTS.md), [cobertura Mapillary](MAPILLARY_COVERAGE.md) y [activación de Centro y Retiro](#2026-11-29--activación-nativa-de-centro-y-retiro). La preparación offline fija IDs, cuadrícula de 50 m, raster Mapnik/Carto/PostGIS, embeddings L2, geometría y calidad fotográfica, PNOA y PMTiles. Configuraciones en `config/`, catálogos y mapas materializados en `data/processed/`, manifiestos regionales en el expediente de ampliación. El consumo de estos activos durante inferencia corresponde a la fase 4. |
| **4. Integración de IA para interpretación, recuperación y refinamiento** | [Qwen textual](QWEN.md), [CrossText2Loc](CROSSTEXT2LOC.md), [MVP DialogueVPR](MVP_DIALOGUEVPR.md), [F5.3](PHASE5_GEOGRAPHIC_EXTRACTION.md), [VLM](PHASE_VLM_VISUAL_RERANKING_PLAN.md) y [operación en 8080](#2026-11-29--osm-y-vlm-en-la-ruta-ordinaria). `src/tfg_phase0/` aloja módulos y contratos de inferencia, `backend/atlas_api/` sesiones, SSE, Top-50, agrupamiento Top-10 y composición OSM–VLM, `frontend/` Nginx y MapLibre, `scripts/` supervisión y adquisición y `tests/` comprobaciones funcionales. Comprende Flexible v4, DQ-Pilot, híbrido literal, gate visual, OCR, deduplicación, caché, StageLease, MemoryGuard, CPU/GPU GB10 y rendimiento. Los recibos de integración y Chromium quedan en `.runtime/`. |
| **5. Diseño y ejecución de experimentos** | [Registro de experimentos](EXPERIMENTS.md), [protocolo factorial](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo) y [contratos de evaluación](#interfaces-para-el-factorial-definitivo). Scripts y configuración en `scripts/`, `config/` y `schemas/`. [Convención de resultados](../results/README.md) para reproducir baselines y localizar expedientes, datos brutos, métricas, manifiestos y configuraciones. Distinguir exploración, desarrollo, calibración y evaluación independiente. La comparación de paneles es desarrollo, y el ensayo de integración en 8080 pertenece a la fase 4. |
| **6. Resultados, documentación y memoria** | [Decisiones](DECISIONS.md), [síntesis DialogueVPR](DIALOGUEVPR_THESIS_SYNTHESIS.md), [manual del MVP](MVP.md), [reproducción local](../README.md) y [memoria LaTeX](../latex-memory/main.tex) con bibliografía, capítulos, figuras, TikZ y anexos. Aquí se consolidarán tablas, comparaciones, análisis de errores, limitaciones, discusión, contribuciones y conclusiones. La auditoría física final sigue al cierre funcional y antecede a la entrega. |

El índice refleja las ubicaciones actuales. El bloque D fija la
reorganización física obligatoria previa a la campaña. El mapa de
migración inventariará referencias, rutas, servicios y SHA-256.
Los resultados científicos conservan identidad, partición y
procedencia, y los artefactos temporales se clasifican por fase y
expediente en `.runtime/`.

- **Fase 2.** El cierre Carto y su plan de regeneración constan en el
  [recibo de espacio recuperado](../.runtime/madrid-expansion-final.QfBK57hW/fase-02-limpieza-carto-20261129/disk-receipt.json).
- **Fase 4.** La recuperación supervisada, la prueba F5.3 restringida y Q1
  experimental constan en el [hito de integración](#2026-11-29--reanudación-visual-y-validaciones-de-desarrollo).
  La [consolidación](#2026-11-29--consolidación-de-osm-vlm-y-traza-de-dialoguevpr)
  agrupa los adaptadores de ambos árboles, el lanzador de 8080, la traza
  del worker, las pruebas y sus recibos offline.
- **Fase 5.** La calibración previa al factorial recoge el
  [presupuesto visual de la reserva](PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-del-presupuesto-visual)
  y la [estimación inicial por variante](PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-temporal-por-variante).
  El [piloto de 65 minutos](#2026-11-29--piloto-visual-por-tramos-de-fase-5)
  actualiza cobertura, costes y estimaciones por variante. El
  [observador simulado](FACTORIAL_SIMULATED_OBSERVER.md) sustituye la
  recogida manual durante la campaña definitiva.
- **Fases 4 y 5.** La [evaluación de rendimiento GB10](EXPERIMENTS.md#2026-11-29--rendimiento-de-la-pgx-gb10)
  consolida las latencias observadas, el alcance de los perfiles CUDA y
  la nueva sonda de materialización. Los [escenarios factoriales de referencia](PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos)
  presupuestan cinco tramos del Top-50 y parametrizan el tiempo pendiente
  de DialogueVPR.
- **Fases 4 y 5.** La [calificación supervisada de Qwen3-8B](EXPERIMENTS.md#2026-11-29--calificación-supervisada-de-la-carga-acotada-de-qwen3-8b)
  verificó checkpoint y CUDA BF16 antes del STOP de DQ56. El
  [cotejo de siete referencias](PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración)
  completó procedencia y asignación nominal. La
  [distribución de la cohorte](PHASE5_GEOGRAPHIC_EVALUATION.md#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva)
  está confirmada y queda pendiente su procedimiento metodológico.
- **Fase 4.** La [preparación de cierre](#2026-11-29--preparación-del-cierre-de-fase-4)
  contiene la decisión B-11 y el inventario de integración Git.
  El [ajuste 3D y el filtro previo al gate](#2026-11-29--encuadre-3d-del-retiro-y-geometría-antes-del-gate)
  reúnen los cambios de integración y sus recibos.
- **Fases 4 y 5.** La [integración textual CUDA y la calificación visual](#2026-11-29--integración-textual-cuda-y-calificación-visual-por-tramos)
  reúnen los pares nuevos, la decisión de B‑11 y la preparación de la
  cohorte. La [proyección CUDA](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-factorial-con-los-pares-cuda-de-desarrollo)
  conserva los escenarios anteriores como referencia histórica.
- **Fase 6.** La [validación de la memoria](../latex-memory/VALIDACION.md)
  recoge la distinción entre el recorrido acumulado y las comparaciones
  de desarrollo, con sus límites. La elaboración de la memoria se reserva
  al usuario. El trabajo previo se centra en resultados, tablas, gráficas,
  documentación técnica, organización y auditoría.

## Leyenda de estados

Los estados describen dimensiones diferentes y pueden coexistir.

| Estado | Significado exigido |
|---|---|
| `IMPLEMENTED` | Existe código propio utilizable para el alcance indicado. |
| `TESTED` | Hay pruebas ejecutadas o un smoke registrado; la mera existencia de tests no basta. |
| `EVALUATED` | Se aplicó un protocolo y se obtuvieron métricas sobre datos identificados. Debe indicarse si es development, exploratorio o independiente. |
| `VALIDATED` | Superó el protocolo de validación aplicable. Debe distinguirse validación técnica de científica. |
| `FROZEN` | Configuración, protocolo o artefacto tiene identidad reproducible e inmutable. |
| `BLOCKED` | Falta una dependencia, dato, decisión o autorización identificada. |
| `NOT_STARTED` | No existe todavía implementación o ejecución para ese alcance. |

Prioridades:

- **OBLIGATORIA:** necesaria para poder cerrar y defender el TFG.
- **RECOMENDADA:** aumenta la calidad o solidez, pero admite exclusión justificada.
- **OPCIONAL:** solo se realiza si no compromete evaluación, memoria y entrega.

Un checkbox `[x]` solo indica que el criterio de aceptación de esa tarea concreta
se verificó. No implica que toda la fase esté terminada.

## A. Resumen ejecutivo

El proyecto estudia la recuperación de ubicaciones de Madrid desde descripciones
libres del entorno. OpenStreetMap aporta el catálogo geográfico, sus geometrías y
representaciones raster. CrossText2Loc (CT2L), con pesos preentrenados congelados,
ordena candidatos mediante similitud texto-imagen. Qwen3-8B permite estudiar
reformulaciones `en_cartographic`; una política propia inspirada en DialogueVPR
formula hasta tres preguntas y acumula respuestas humanas. Qwen3-VL se ha probado
como verificador visual experimental, pero no ha demostrado todavía una mejora
geográfica generalizable.

El objetivo final es comparar de forma controlada CT2L, reformulación textual,
diálogo y evidencia visual, y determinar su aportación sobre un conjunto
independiente evaluable. La evaluación con una cámara Mapillary es exploratoria:
no sustituye al ground truth (GT) humano F5.4.

### Configuración definitiva de la reserva y orden de cierre

| Parámetro | Valor y uso |
|---|---|
| M | 1.671 candidatos de Centro y Retiro para sesiones nuevas en 8080. D004 conserva sus 253 candidatos para sesiones históricas y rollback |
| N | 50 candidatos internos en cada ranking, en D004 y en el ámbito ampliado |
| K_dialogue | 10 candidatos de la ronda vigente para DialogueVPR |
| K_output | 10 candidatos del ranking final para el frontend |

CT2L puntúa exhaustivamente los M candidatos tras la descripción inicial y
cada respuesta humana incorporada por Qwen. Cada ronda conserva su ranking,
cosenos y reserva. Al cerrar el diálogo, refinement_result/v1 entrega la
última reserva a OSM. OSM y Qwen3-VL-8B reordenan los mismos 50 IDs y
conservan candidatos sin cobertura. El Top-50 final se persiste y su
prefijo Top-10 se publica en el frontend.

OSM y VLM están conectados como etapas independientes de la ruta ordinaria
en 8080. Las cuatro variantes sin DialogueVPR pasaron fixtures y reproducción
con terminales archivados. La consulta real de desarrollo completó el
ranking final mediante una operación visual sucesora. Su línea base
conserva los tiempos admitidos y el recibo parcial original. Las políticas
siguen en calibración. [Validación funcional](#2026-11-29--reanudación-visual-y-validaciones-de-desarrollo).
B-11 conserva pendiente la ejecución autónoma de DialogueVPR.
La [calificación ATS](#2026-11-29--ats-en-gb10-y-decisión-de-b-11) completó
el prefill textual de Q1 de nueve fotos y se detuvo antes del primer token.
Qwen3-8B y el gate de Qwen3-VL-8B sí completaron sus pruebas acotadas en GB10. D099 fija N = 50 y los ensayos de profundidad
ya ejecutados se conservan como antecedente.
[Decisión D099](DECISIONS.md#d099--reserva-interna-definitiva-de-50-candidatos) ·
[Evaluación](PHASE5_GEOGRAPHIC_EVALUATION.md#evaluación-del-sistema-integrado-con-reserva-top-50).

### Estado por componente

| Componente | Estado real | Evidencia principal | Implicación |
|---|---|---|---|
| CT2L | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnicamente, `FROZEN`; `BLOCKED` para validación final Madrid | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `results/reproductions/crosstext2loc-newyork-osm-gb10-v1/result.json` | Nueva York se reprodujo; Madrid tiene retrieval exhaustivo, no precisión oficial. |
| LLM textual | `IMPLEMENTED`, `TESTED`, `EVALUATED` en development, modelo `FROZEN`; estrategia final `BLOCKED` | [QWEN.md](QWEN.md), [PHASE5_TEXT_TRANSFORMATION.md](PHASE5_TEXT_TRANSFORMATION.md), `src/tfg_phase0/f5_text_transform.py` | `en_cartographic` existe, pero su beneficio no está validado como default. |
| DialogueVPR propio | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, parcialmente `FROZEN` | [INTERACTIVE_DIALOGUE_MVP.md](INTERACTIVE_DIALOGUE_MVP.md), `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`, evaluación Mapillary | No reproduce DQ-pilot; falta evaluación independiente y comparación cartográfica. |
| OSM | `TESTED` como candidato híbrido con casos independientes y evidencia geométrica positiva en H33 | [Comparación híbrida](EXPERIMENTS.md#osm--extracción-híbrida), [casos independientes](EXPERIMENTS.md#osm-y-composición) | Contención elegible en H33. Proximidad sin calibración sigue neutral. Falta la evaluación geográfica antes de congelar la política. |
| VLM | `VALIDATED` funcionalmente en CPU BF16, con cobertura provisional. Comparación CPU/CUDA `BLOCKED` | [Consulta real y recibos](#2026-11-29--reanudación-visual-y-validaciones-de-desarrollo) | Una foto y dos veredictos admitidos en la consulta Top-50. Los 48 veredictos CUDA conservan su expediente separado. |
| Galería D004 de 50 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_50m.json`, bundle F4 | 253 candidatos, referencia reproducible y disponible para expedientes históricos y rollback. |
| Galería ampliada 50 m | F1, F2/F3 local, raster, embeddings y E0 nativo conjunto `VALIDATED` técnicamente | [Activación en 8080](#2026-11-29--activación-nativa-de-centro-y-retiro) | 1.671 celdas en una búsqueda. Activación reversible con almacenamiento por catálogo y acceso a H26. |
| Galería 25 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_25m.json`, bundle F4 | 1.115 candidatos; elección final frente a 50 m pendiente. |
| Evaluación | Matriz factorial de 400 filas `TESTED` offline. Campaña definitiva `BLOCKED` | [Protocolo](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo) | Reparto confirmado y observador simulado probado en fixture. Faltan 50 expedientes independientes, B-11, calificación, calibración y congelación. |
| Memoria LaTeX | Infraestructura `IMPLEMENTED`; compilación histórica; estado actual `BLOCKED` | `latex-memory/main.tex`, `latex-memory/VALIDACION.md` | Capítulo 6 incorpora la limitación de DQ-Pilot; capítulos y anexos todavía incompletos. |
| Reproducibilidad | `IMPLEMENTED`, `TESTED`, parcialmente `VALIDATED` y `FROZEN` en GB10; portabilidad `BLOCKED` | manifests, hashes, [EXPERIMENTS.md](EXPERIMENTS.md), `results/README.md` | Artefactos pesados son locales; falta reproducción limpia/segunda máquina. |
| Entrega y defensa | `NOT_STARTED` / `BLOCKED` | `latex-memory/recursos/FUENTES.md` | Faltan verificación administrativa, memoria final, depósito y presentación. |

## B. Principios metodológicos obligatorios

1. El GT nunca entra en inferencia, generación de consultas, preguntas,
   preselección, retrieval ni reranking.
2. Los rankings no se usan para seleccionar, localizar o fabricar GT.
3. Desarrollo, validación y test se mantienen separados por ubicación y
   procedencia; un conjunto reutilizado para diseñar reglas deja de ser test.
4. No se abren conjuntos sellados sin autorización expresa y protocolo one-shot.
5. Configuración, prompt, modelos, datos, métricas y política se congelan antes de
   evaluar.
6. En cada ablación permanecen constantes los componentes que no son objeto de
   estudio.
7. El usuario aporta las respuestas humanas del frontend. Las pruebas
   automatizadas y el factorial registran el origen simulado de las
   respuestas de Codex y la huella de sus evidencias autorizadas.
8. No se fabrican claims visuales; toda evidencia VLM conserva imagen, hash,
   procedencia, autorización y alcance.
9. La posición de una cámara no se presenta como posición del observador.
10. Una prueba exploratoria o una consulta no constituyen validación general.
11. No se modifican checkpoints, rankings, datasets o políticas congelados.
12. No se ajustan prompts, parámetros o umbrales con resultados del test.
13. Toda ejecución conserva hashes, commits, revisiones, parámetros y
    procedencia.
14. Se documentan resultados positivos, negativos, abstenciones, fallos y
    regresiones.
15. Se separan implementación, comprobación técnica, experimentación y
    conclusiones científicas.
16. Las métricas oficiales de Nueva York, basadas en 100 vecinos elegidos con GT,
    no se atribuyen a búsqueda exhaustiva en Madrid.
17. La ausencia de un objeto en OSM o en una fotografía parcial no demuestra su
    inexistencia ni contradice automáticamente una respuesta humana.

## Secuencia acordada para la integración y evaluación final

1. Cerrar la limpieza y conservar los activos reproducibles. **Completado.**
2. Actualizar el protocolo y validar offline las 400 filas de las ocho variantes.
3. **Validación funcional completada.** Qwen → CT2L → OSM → VLM sobre H33
   con DialogueVPR desactivado, preflight vivo conforme y liberación acreditada.
   La política combinada sigue provisional.
   [H33 integral](EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080).
4. Preparar los activos de Centro y Retiro como una galería lógica de 50 m.
5. Validar la cobertura cartográfica y fotográfica, la recuperación exhaustiva
   y la configuración reversible de la región. Centro y Retiro están activos
   en 8080. La auditoría fotográfica tiene tres rankings reales de desarrollo.
6. Perfil interactivo ampliado activo. Las cuatro variantes sin DialogueVPR
   tienen reproducción por API, SSE y MapLibre con E0 y evidencias archivados.
7. Calificar DialogueVPR exclusivamente en la GB10. El perfil secuencial
   está integrado en la ruta ampliada. El veto de señalización se corrigió
   offline. Queda por calificar el flujo autónomo con el observador aislado.
   [Resultado](#2026-11-30--validación-de-la-pregunta-de-señalización).
8. Validar el pipeline completo con DialogueVPR desde MapLibre en 8080 tras
   la calificación de Q1–Q3. Las operaciones Git de publicación e integración
   requieren autorización expresa.
9. Ejecutar la **fase B, optimización definitiva del pipeline integrado**, con N = 50.
10. Preparar las 50 descripciones y expedientes según la distribución confirmada.
    Calificar Q1–Q3 con el observador aislado en desarrollo, comprobar cuota y
    coste, y congelar políticas, observador, particiones, referencias, métricas
    y ocho variantes.
11. Auditar y completar la documentación técnica de las seis fases antes
    de solicitar autorización expresa para las 400 pruebas desatendidas.
    [Criterios de auditoría](#auditoría-documental-obligatoria-antes-de-la-campaña).
12. Tras el desarrollo y la evaluación, completar el análisis, tablas,
    gráficas, documentación técnica, auditoría, reorganización y limpieza
    definitiva. Incorporar resultados y limitaciones al material técnico ya
    auditado. Solicitar autorización antes de eliminar material.
13. Completar la [publicación final en GitHub](#hito-obligatorio--publicación-final-en-github)
    tras la reorganización, la limpieza y las regresiones conformes.
14. Avisar al usuario de que puede comenzar la elaboración de la
    memoria LaTeX y detener el trabajo antes de modificarla.

### Agrupamiento espacial del Top-10 final

Validado técnicamente en staging y en 8080 con los Top-10 de dos recuperaciones reales.
El radio de desarrollo fue 0 m, con adyacencia y distancia mínima entre
polígonos EPSG:25830. El control dio dos grupos, tres candidatos aislados,
Top-1 en un grupo y una dispersión máxima de 2.797,35 m entre polígonos.
El E0 nativo dio un grupo con Top-1 y Top-2, ocho candidatos aislados y una
dispersión de 3.001,60 m. FastAPI persistió las geometrías y MapLibre mostró
los grupos del mismo Top-10, con una capa conmutable. La calibración del radio continúa pendiente.

Los rankings, la reserva Top-50 y el protocolo factorial de ocho
variantes se conservan. Presentar el resultado como consenso espacial
sin atribuirle una probabilidad no calibrada. Calibrar con datos de
desarrollo antes de congelar el sistema y reservar el GT para evaluación.

### Fase A — Estabilización operativa en GB10

Adelantada a la validación de los modelos. Trabajar secuencialmente bajo
StageLease en PGX compartida. Priorizar una intervención respaldada por
evidencia en F5.3, luego OCR/VLM y después DQ-Pilot. Conservar los modelos,
precisión, entradas, expedientes y las guardas existentes. Versionar los
cambios de prompt autorizados y comprobar su contrato.

Cada operación debe acreditar su preflight vivo, única ejecución, salida
nativa válida, admisión y postflight conforme. Verificar el cierre del
worker, el cgroup retirado, los recursos liberados y StageLease libre
antes de la etapa siguiente. Conservar latencias y medidas por fase.
Una ejecución satisfactoria acredita viabilidad operativa. Antes de
congelar el protocolo se comprobarán ejecuciones consecutivas y consultas
independientes.

Usar carga y descarga controladas. Considerar una sola instancia residente
cuando su vida útil esté cubierta por el mismo StageLease y exista evidencia
de compatibilidad de entradas y de liberación. Mantener separados el
checkpoint, los estados de atención y las evidencias fotográficas por
identidad. El diseño científico, las ocho variantes y el área aprobada se
mantienen.

### Fase B — Optimización definitiva del pipeline integrado

Fase pendiente. Empieza después de la integración y la ampliación de ambas
regiones. Sus resultados informan la congelación, antes de las pruebas
exhaustivas. La comparación antes y después se realiza sobre casos de desarrollo
con el mismo alcance y métricas de calidad y rendimiento.

- Medir la latencia de extremo a extremo y por etapa, además de RAM, CUDA,
  swap y almacenamiento. Evaluar workers residentes donde se pueda garantizar
  exclusividad, límites y liberación.
- Optimizar DQ-Pilot y Qwen textual. Medir tokens de razonamiento, coste del
  procesamiento multimodal, calidad de preguntas y fidelidad de las
  interpretaciones. El [plan consolidado de DialogueVPR](DIALOGUEVPR_OPTIMIZATION_PLAN.md)
  recoge las hipótesis y antecedentes de estos componentes.
- Reducir la inicialización de CT2L y estudiar la reutilización de modelos
  y embeddings. Medir también las consultas geométricas de OSM y la
  inicialización y generación del VLM final.
- Reutilizar fotografías y evidencias cuando coincidan su identidad y
  procedencia. Registrar cualquier cambio de calidad, latencia o estabilidad.

Aceptar cambios solo si el ahorro medido mantiene una precisión, estabilidad y
reproducibilidad justificadas para el protocolo definitivo. Esta fase queda
programada para después de la ampliación.

### Uso interactivo y ciclo de vida de las fotografías

Trabajo pendiente para la integración definitiva y la optimización, antes de
congelar el protocolo y ejecutar las pruebas exhaustivas. La validación
autónoma actual conserva sus autorizaciones experimentales.

- En la **integración definitiva** (paso 6), habilitar un perfil interactivo
  explícito. Una sesión nueva debe iniciar Qwen y CT2L automáticamente,
  permitir entre cero y tres preguntas y conservar historial, rankings y
  cierre voluntario. Probar varias consultas independientes desde el mismo
  navegador con el servicio en marcha. El backend debe autorizar de forma
  automática solo las operaciones admitidas por ese perfil y ligadas a sus
  planes. Mantener preflight, StageLease, supervisión, postflight, límites y
  cancelación. El perfil experimental conserva la autorización de cada
  lanzamiento. Separar la política de conservación del modo de presentación
  normal o testigo.
- Antes de permitir **descargas interactivas** (paso 6), separar una raíz de
  caché interactiva de las fotografías experimentales y sus rutas históricas.
  Indexar por ID Mapillary y variante, y almacenar una vez por SHA-256.
  Mantener referencias activas de DialogueVPR y del VLM hasta que ambos
  terminen. Reutilizar la variante existente solo si satisface la política
  del consumidor. Proteger explícitamente cualquier activo experimental.
- En la **optimización de recursos** (paso 8), validar un límite inicial de
  256 MiB y una caducidad de 24 h desde el último uso, ambos configurables.
  Eliminar primero los objetos inactivos más antiguos. Liberar referencias
  tras cierre o cancelación con los workers cerrados y recuperar temporales
  huérfanos al arrancar tras verificar que no tienen un propietario activo.
  Si las referencias activas agotan el límite, aplazar nuevas descargas.
  Medir bytes físicos, solicitudes al proveedor y reutilización entre rondas
  y componentes. Mantener los expedientes y galerías cartográficas históricos.
- Conservar por sesión el literal, las preguntas y respuestas, la consulta
  acumulada, rankings y puntuaciones, IDs de candidatos y fotografías,
  procedencia y hashes, evidencias textuales y motivo de cierre. Debe poder
  consultarse este historial cuando el JPEG haya caducado. Verificar antes
  de la evaluación que la limpieza nunca alcanza fotos activas ni protegidas.

## Dependencias y orden de cierre

```mermaid
flowchart TD
    P1[CT2L y baselines congelados] --> P2[LLM en_cartographic]
    P1 --> P3[DialogueVPR literal]
    P2 --> P3C[DialogueVPR en_cartographic]
    P2 --> OSM[OSM independiente]
    P2 --> P4[VLM independiente con baseline comparable]
    OSM --> OV[OSM y VLM con DialogueVPR desactivado]
    P4 --> OV
    OV --> FULL[Validación del flujo completo]
    P3C --> FULL
    P3C --> P5[Matriz de ablaciones A0-A5]
    P4 --> P5
    P1 --> P6[25 m frente a 50 m]
    P5 --> P7[Evaluación independiente]
    P6 --> P7
    P7 --> P8[Métricas y conclusiones]
    P1 --> P9[Reproducibilidad]
    P2 --> P9
    P3 --> P9
    P4 --> P9
    P8 --> P10[Memoria LaTeX]
    P9 --> P10
    P10 --> P11[Entrega y defensa]
```

Reglas de dependencia:

- No se ejecuta evaluación antes de congelar protocolo y rankings.
- No se integra VLM sin baseline comparable sin VLM.
- No se usa test para seleccionar hiperparámetros.
- CT2L, preparación de memoria y saneamiento reproducible pueden avanzar en
  paralelo si no abren GT ni cambian protocolos congelados.
- Evaluación independiente, memoria y reproducibilidad son **OBLIGATORIAS**.
- La sensibilidad 25 m es **RECOMENDADA** porque la galería compatible sí existe;
  puede reducirse por recursos con justificación previa.
- GOTPR, TOLoc, HNSW, Milvus y nuevas fuentes visuales son **OPCIONALES**.

## C. Fase 1 — CT2L y baselines

**Objetivo:** conservar un baseline exhaustivo, íntegro y reproducible antes de
añadir LLM, diálogo o VLM.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P1-01 | [x] Congelar checkpoint, CLIP y entorno CT2L | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | Ninguna | Hashes, commits y contexto 300 verificados | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), `config/ct2l_isolated_runtime_cvgtext.json` | 2026-11-05. Revalidar antes de cada campaña autorizada. |
| P1-02 | [x] Materializar embeddings 25 m y 50 m | `IMPLEMENTED`, `TESTED`, `FROZEN` / OBLIGATORIA | P1-01 | 1.115 y 253 embeddings asociados a candidatos únicos | [EXPERIMENTS.md](EXPERIMENTS.md), `config/madrid_f46_retriever.json` | 2026-11-05. No regenerar salvo experimento versionado. |
| P1-03 | [x] Validar recuperación exhaustiva y similitud coseno | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnica / OBLIGATORIA | P1-01, P1-02 | Universo completo, ranks, desempate y repetibilidad | [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `src/tfg_phase0/crosstext2loc_runtime.py` | 2026-11-05. Mantener baseline en toda ablación. |
| P1-04 | [x] Congelar baseline original Madrid de la sesión piloto | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P1-03 | Ranking R0 de 253 candidatos y hash persistido | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/checkpoints/` | 2026-11-05. Reutilizar, no recalcular. |
| P1-05 | [ ] Evaluar A0 sobre conjunto independiente | `BLOCKED` / OBLIGATORIA | P7-02, P7-03 | Rankings sin GT y métricas one-shot sobre consultas elegibles | Pendiente | Siguiente tras congelar dataset independiente. |
| P1-06 | [ ] Cerrar D007, D013 y D016 o documentar límite definitivo | `BLOCKED` / RECOMENDADA | Autores/licencias | Perfil OSM/checkpoint/licencia descritos sin sobreafirmación | [DECISIONS.md](DECISIONS.md), [LICENSES_AND_PERMISSIONS.md](LICENSES_AND_PERMISSIONS.md) | Solicitar decisión/autorización externa cuando proceda. |

## D. Fase 2 — LLM y `en_cartographic`

**Objetivo:** medir la aportación de la reformulación cartográfica inglesa, sin
presuponer mejora y separando el reformulador del LLM opcional de preguntas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P2-01 | [x] Auditar implementación real de `en_cartographic` | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Ninguna | Modelo, prompt, parámetros, topónimos y límites identificados | `src/tfg_phase0/f5_text_transform.py`, `results/generated/dialogue-v3-en-cartographic-preparation-v1/implementation-audit.json` | 2026-11-05. Auditoría cerrada. |
| P2-02 | [x] Congelar protocolo E0–E3 y negaciones de visibilidad | `FROZEN`, no ejecutado / OBLIGATORIA | P2-01, P3-02 | Prompt, inputs, parámetros, hashes y política fail-closed | `results/generated/dialogue-v3-en-cartographic-preparation-v1/` | 2026-11-05. `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`. |
| P2-03 | [x] Implementar materializador y validador semántico específico | `IMPLEMENTED`, `TESTED` CPU / OBLIGATORIA | P2-02 | Tests CPU de entidad, polaridad, alcance, fuga y rondas | `src/tfg_phase0/dialogue_en_cartographic.py`, cuatro CLIs, 54 tests; `results/generated/dialogue-v3-en-cartographic-implementation-v1/` | 2026-11-05. No se ejecutaron modelos. |
| P2-04 | [x] Generar E0–E3 una vez por ronda | `IMPLEMENTED`, `TESTED`, `GENERATED`; revisión parcial / OBLIGATORIA | P2-03 y E0 aprobada | Una salida por E0–E3, cero retries, lineage y modelo/hash registrados | E0 histórica aprobada; E1–E3 en `dialogue-v3-en-cartographic-queries-continuation-v2/`; bundle `dialogue-v3-en-cartographic-queries-composed-v2/` | 2026-11-06. E1–E3 pasan controles automáticos y esperan revisión humana; no ejecutar CLIP/CT2L. |
| P2-05 | [x] Revisar semántica, alucinaciones y pérdida de información | `VALIDATED` humanamente para el piloto / OBLIGATORIA | P2-04 | Revisión ciega a rankings/GT; las cuatro salidas aceptadas o experimento detenido | Cuatro reviews hash-ligadas; bundle `dialogue-v3-en-cartographic-queries-reviewed-v2.json` | 2026-11-06. E0–E3 aprobadas sin cambios. |
| P2-06 | [x] Auditar tokens CLIP y truncamiento | `VALIDATED` técnica / OBLIGATORIA | P2-05 | `truncate=False` pasa y coincide con `truncate=True` en E0–E3 | `dialogue-v3-en-cartographic-clip-audit-v1.json` | 15/28/40/48 tokens; sin truncamiento. |
| P2-07 | [x] Ejecutar CT2L exhaustivo para E0–E3 | `EVALUATED` técnicamente, `FROZEN` / OBLIGATORIA | P2-06, autorización CT2L | 4 rankings de 253 candidatos, misma identidad CT2L | `dialogue-v3-en-cartographic-retrieval-v1.json` | 2026-11-06. Una carga, cuatro retrievals, cero retries. |
| P2-08 | [x] Evaluar A0 frente a A1 y congelar resultados | `EVALUATED` exploratoria / OBLIGATORIA | P2-07 | Métricas, tokens, fallos y comparación pareada | `dialogue-v3-en-cartographic-evaluation-v1.json` y reporte experimental | No hubo mejora uniforme; latencia CT2L por ronda no persistida. |
| DQ-PILOT.41 | [x] Comparar la carga histórica de Qwen con DQ38 | Auditoría documental cerrada; E0 iterativa `BLOCKED` | Evidencia F5.11, C1/C2 histórico e intento 3 | Verificar diferencias de carga y supervisión sin ejecutar modelos | [Informe DQ-PILOT.41](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md) | 2026-11-21. Siguiente: validar trazabilidad de fases en CPU con aprobación; no reabrir el intento 3. |
| DQ-PILOT.42 | [x] Diagnosticar el estado de memoria del host | Auditoría pasiva cerrada; E0 iterativa `BLOCKED` | DQ-PILOT.41 y evidencia de `/proc` y cgroups | Separar ocupación de swap, actividad y atribución observable sin generar carga | [Informe DQ-PILOT.42](DQ_PILOT42_GB10_HOST_MEMORY.md) | 2026-11-21. Siguiente: revisión de `session-7754.scope` con su propietario; no cerrar procesos ni preparar otro intento. |

El LLM usado por la política de preguntas es conceptualmente distinto. En el run
phased literal las preguntas fueron deterministas; no se debe describir A2 como
“sin LLM” sin comprobar la configuración concreta.

## E. Fase 3 — DialogueVPR

**Objetivo:** evaluar el efecto de aclaraciones humanas y separar el contenido de
las respuestas de la estrategia de construcción de consultas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P3-01 | [x] Verificar política de preguntas y claims | `IMPLEMENTED`, `TESTED`, parcialmente `FROZEN` / OBLIGATORIA | P1-03 | Máximo 3 preguntas, ausencia OSM no contradictoria, claims enlazados | `config/interactive_dialogue_multiturn.json`, tests multiturno | 2026-11-05. Política literal preservada. |
| P3-02 | [x] Ejecutar sesión literal R0–R3 | `VALIDATED` funcional, `FROZEN` / OBLIGATORIA | P1-03 | 3 respuestas humanas, 4 rankings exhaustivos, terminal `completed` | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/` | 2026-11-05. No reabrir ni modificar. |
| P3-03 | [x] Evaluar piloto literal con referencia Mapillary | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P3-02 | Métricas por ronda y limitaciones explícitas | `results/generated/dialogue-v3-mapillary-evaluation-v1/` | 2026-11-05. `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`. |
| P3-04 | [x] Ejecutar piloto DialogueVPR `en_cartographic` E0–E3 | `EVALUATED` exploratoria, `FROZEN` / OBLIGATORIA | P2-03 a P2-07 | Mismas preguntas/respuestas congeladas; E-rankings no realimentan preguntas | `dialogue-v3-en-cartographic-retrieval-v1.json` | 2026-11-06. Piloto n=1; no política adaptativa E independiente. |
| P3-05 | [x] Comparar literal frente a cartográfico por turno | `EVALUATED` exploratoria / OBLIGATORIA | P3-04 | E0/R0…E3/R3 con error, Top-K, rank y solapamiento | `dialogue-v3-en-cartographic-evaluation-v1.json` | E0/E1 empeoran; E2/E3 empatan; no generalizable. |
| P3-06 | [ ] Evaluar diálogo en conjunto independiente | Preparación development `IMPLEMENTED`, `TESTED`; resultados `BLOCKED` / OBLIGATORIA | P7-02, P5 freeze | Comparación pareada consulta única / 1 pregunta / 3 preguntas | Cohorte H26/H27/H28/H29/H31/H33/H36/H37 y runner en [DIALOGUE_DEVELOPMENT_COHORT.md](DIALOGUE_DEVELOPMENT_COHORT.md) | 2026-11-09. Ocho casos development predeclarados; faltan respuestas humanas e inferencias autorizadas. No cierra evaluación independiente. |
| P3-CPU-Q1 | [x] Generar y admitir una primera pregunta oficial íntegramente CPU | Q1 real `VALIDATED` funcionalmente; respuesta humana verificada / RECOMENDADA | Autorización Q1 consumida; confirmación lingüística humana persistida | Pregunta validada, cierre verificable, respuesta vinculada y mismo E0, ranking y panel | [DQ_CPU_RESIDENT.md](DQ_CPU_RESIDENT.md#respuesta-q1-verificada-y-e1-pendiente-de-autorización) | Q1 aceptada para el piloto funcional, sin certificar discriminación. |
| P3-CPU-E1 | [x] Interpretar y recuperar tras la respuesta humana Q1 | Qwen y CT2L E1 `VALIDATED` funcionalmente; rankings y comparación `FROZEN` / RECOMENDADA | Autorizaciones Qwen y CT2L consumidas | Qwen real, ranking CT2L real y comparación con E0 trazable en MapLibre | [Ranking E1 y panel Q2](DQ_CPU_RESIDENT.md#ranking-ct2l-e1-publicado-y-panel-q2-en-revisión) | Primer ciclo funcional completado; no evaluado contra GT. |
| P3-CPU-Q2 | [x] Publicar la recuperación literal de Q2 | `IMPLEMENTED`, `TESTED`; respuesta `BLOCKED` hasta revisión perceptual / RECOMENDADA | E1 y panel preservados; salida del modelo `HOST_REJECTED` | Fragmento literal visible en MapLibre, sin respuesta habilitada | [Registro administrativo](DQ_Q2_PSI_RECOVERY.md#recuperación-literal-aplicada-y-publicada) | 2026-11-24. Esperar revisión perceptual y respuesta humanas. |
| P3-DQ-OPT | [ ] Finalizar DialogueVPR en CPU y comparar variantes | C2 PENDIENTE DE AUTORIZACIÓN | Ejecutar C2 una vez y seleccionar perfil | C2 E1 sellado y preflight conforme. H33 preservado | [Plan C2](DQ_MULTIVISUAL_C2_PLAN.md) | Cerrar comparación visual antes de ejecutar Flexible–Batch. |

### Piloto existente que debe conservarse

Resultado: `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`.

| Ronda | Error Top-1 | Rank de celda Mapillary |
|---|---:|---:|
| R0 | 468,699384 m | 72 |
| R1 | 312,680536 m | 172 |
| R2 | 213,150783 m | 166 |
| R3 | 213,150783 m | 167 |

Reducción R0→R3: **255,548601 m**. Es una sola consulta, la referencia es una
cámara Mapillary y no GT humano F5.4. El error Top-1 mejora, pero la recuperación
exacta de la celda no mejora y queda fuera del Top-10. No demuestra mejora general.

## F. Fase 4 — Integración VLM

**Objetivo:** determinar si evidencia visual autorizada aporta información útil y,
solo bajo un contrato posterior, si mejora la recuperación geográfica.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P4-01 | [x] Auditar Qwen3-VL-8B, workers y políticas | `IMPLEMENTED`, `TESTED`, `EVALUATED` development / OBLIGATORIA | Ninguna | Modelo, revisión, Docker, claims, permisos y gates identificados | `src/tfg_phase0/dialogue_visual_evidence.py`, [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. Auditoría incorporada al plan VLM. |
| P4-02 | [x] Congelar Atlas v3 como política development | `FROZEN`, no validada externamente / RECOMENDADA | H26–H37 development | Política y fallback reproducibles, sin abrir H38–H61 | [DECISIONS.md](DECISIONS.md), `results/generated/mapillary/` | No recalibrar con I01–I20. |
| P4-03 | [ ] Completar quality gate real independiente | `TESTED` para rechazo conservador, `BLOCKED` para admisión de la foto OCR / RECOMENDADA | Imágenes autorizadas y runtime supervisado | Cobertura/calidad con protocolo ciego, sin claims ni reranking | [Formato y prueba real](EXPERIMENTS.md#formato-del-gate-visual-y-prueba-cpucuda-acotada) | La corrección acabó con la lista vacía. El gate mantuvo `REVIEW` ante motivos duplicados e incompatibles. |
| P4-04 | [ ] Diseñar ablación A1 vs A4 | `NOT_STARTED` / OBLIGATORIA si se incluye VLM | P2-08, P5-01 | Misma consulta/ranking base; política visual congelada | Pendiente | No usar GT o rankings para elegir imágenes. |
| P4-05 | [ ] Diseñar ablación A3 vs A5 | `NOT_STARTED` / OBLIGATORIA si se incluye sistema completo | P3-05, P5-01 | Evidencia humana y visual separadas; alcance versionado | `vlm-integration-plan.json` | Contrato actual no permite mejora de ranking. |
| P4-06 | [ ] Ejecutar VLM controlado y medir coste/fallos | `BLOCKED` / RECOMENDADA | P4-03 a P4-05, autorizaciones | Cero fuga, abstenciones y regresiones informadas | Pendiente | No reutilizar `AUTH-MADRID-01` fuera de `square`. |
| P4-07 | [ ] Validar efecto geográfico independiente | `BLOCKED` / OBLIGATORIA para afirmar mejora VLM | P7-02, P4-06 | Mejora repetida, sin pérdida de métricas primarias ni regresión material | Pendiente | Si falla, VLM queda como evidencia explicativa opcional. |

El VLM nunca recibe coordenadas Mapillary, celda correcta ni GT. Los intents
`monument`, `church` y `park` requieren autorizaciones visuales específicas; una
imagen autorizada para `square` no se reutiliza automáticamente.

## G. Fase 5 — Matriz de ablaciones

La taxonomía A0–A5 identifica las ablaciones exploratorias que precedieron
al diseño factorial definitivo.

| ID | Configuración | Objetivo | Estado actual |
|---|---|---|---|
| A0 | CT2L | Baseline | `IMPLEMENTED`, piloto `EVALUATED`; evaluación independiente pendiente |
| A1 | CT2L + LLM `en_cartographic` | Aportación del LLM | F5 development `EVALUATED`; Dialogue E0 `BLOCKED` |
| A2 | CT2L + DialogueVPR literal | Aportación de aclaraciones literales | Piloto `EVALUATED` exploratoriamente |
| A3 | CT2L + LLM + DialogueVPR | Diálogo con reformulación | `FROZEN` como plan, ejecución `BLOCKED` |
| A4 | CT2L + LLM + VLM | Aportación visual sin diálogo | Componentes `IMPLEMENTED`; ablación alineada `NOT_STARTED` |
| A5 | CT2L + LLM + DialogueVPR + VLM | Sistema completo | `NOT_STARTED` para efecto geográfico; evidencia paralela diseñada |

### Interfaces para el factorial definitivo

Qwen textual y CT2L son obligatorios. Cada variante usa tres interruptores
independientes para DialogueVPR Flexible, OSM y VLM.

| DialogueVPR | OSM | VLM | Recorrido después de Qwen y CT2L E0 |
|---|---|---|---|
| 0 | 0 | 0 | Top-50 CT2L y su Top-10 |
| 0 | 0 | 1 | VLM |
| 0 | 1 | 0 | OSM |
| 0 | 1 | 1 | OSM → VLM |
| 1 | 0 | 0 | DialogueVPR |
| 1 | 0 | 1 | DialogueVPR → VLM |
| 1 | 1 | 0 | DialogueVPR → OSM |
| 1 | 1 | 1 | DialogueVPR → OSM → VLM |

Las interfaces conservan la descripción original, transcripción, interpretación,
rankings y cosenos CT2L, puntuaciones por módulo, evidencias, latencias, estados
y ranking final. Los adaptadores consumen la misma reserva. Las ocho
combinaciones se probaron con fixtures. La validación de combinaciones reales
sigue las dependencias de la secuencia acordada.

El planificador offline vincula cada uno de los 50 IDs sintéticos con las ocho
variantes. La matriz tiene 400 filas, 50 por variante, y valida la distribución
confirmada de 8 cortas, 9 medias y 8 largas en cada región. Antes de preparar
las descripciones definitivas hace falta cerrar su procedimiento. La independencia
de las 50 ubicaciones se verificará en el conjunto autorizado. Se mantienen
N = 50, K_dialogue = 10, K_output = 10, Recall@K y GeoRecall@K.
En los 200 recorridos D1, Codex responde hasta 600 veces en total desde un
expediente de observación independiente. La abstención automática del generador
sigue excluida. [Contrato y operación](FACTORIAL_SIMULATED_OBSERVER.md).
[Matriz sintética](../../TFG-geolocalizacion-textual-maplibre-pgx/config/factorial_matrix.synthetic.csv) ·
[Protocolo](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo) ·
[Lanzador ordinario](../scripts/run_factorial_runtime.py).

### Fichas de las ablaciones exploratorias A0–A5

| ID | Activos / desactivados | Modelo y política | Galería / entrada | Referencia y métricas | Latencia/coste | Artefactos y limitaciones |
|---|---|---|---|---|---|---|
| A0 | CT2L; sin reformulación, diálogo ni VLM | CT2L congelado; texto original | 50 m principal; sensibilidad 25 m | GT independiente futuro; Mapillary solo piloto | CT2L | F4/R0. No confundir New York con Madrid. |
| A1 | CT2L + reformulador; sin diálogo/VLM | Qwen3-8B `en_cartographic`; prompt congelado | E0, mismas galerías | Misma referencia que A0 | LLM + CT2L; registrar tokens | Protocolo P2. Riesgo de pérdida/alucinación. |
| A2 | CT2L + preguntas/respuestas; sin reformulación cartográfica/VLM | `literal_concatenation`; preguntas deterministas en piloto | R0–R3, 50 m | Por turno | CT2L por ronda + interacción | Puede usar LLM para preguntas en otras configuraciones; verificar antes de etiquetar. |
| A3 | CT2L + Qwen textual + diálogo; sin VLM | E0–E3, visibilidad preservada | 50 m; mismas respuestas | Por turno y frente a A1/A2 | Qwen + CT2L por ronda | Preparación congelada, no ejecutada. |
| A4 | CT2L + Qwen textual + VLM; sin diálogo | Política visual por congelar | Igual a A1 | Geográfica y calidad visual | Qwen + CT2L + VLM | Requiere distinguir evidencia paralela de reranking. |
| A5 | Todos | Política completa congelada antes del test | Igual a A3/A4 | Todas las métricas y coste | Total end-to-end | No implementado como protocolo geográfico final. |

Comparaciones previstas en el diseño exploratorio A0–A5

- A0 vs A1: efecto de reformulación.
- A1 vs A3: efecto del diálogo con la misma construcción cartográfica.
- A2 vs A3: efecto de construcción literal frente a cartográfica.
- A3 vs A5: efecto del VLM añadido al diálogo.
- A1 vs A4: efecto del VLM sin diálogo.
- A0 vs A5: sistema completo, con atribución causal limitada porque cambian varios
  componentes.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P5-01 | [ ] Congelar matriz completa antes de test | `TESTED` offline / OBLIGATORIA | P2, P3, P4 | Ocho variantes 2³, presupuestos fijados y políticas selladas por hash | Protocolo y matriz sintética de 400 filas | Congelar tras integración, optimización y confirmación de la cohorte. |
| P5-02 | [ ] Ejecutar matriz sobre development sin seleccionar con test | `BLOCKED` / RECOMENDADA | P5-01, datos development | Resultados y fallos por brazo | Pendiente | No sustituye evaluación independiente. |
| P5-03 | [ ] Ejecutar los ocho brazos del factorial one-shot | `BLOCKED` / OBLIGATORIA | P7-03 y autorización expresa | 50 ubicaciones por brazo y denominador completo | Matriz offline reproducible | Ejecutar tras congelación y autorización. |

## H. Fase 6 — Resolución espacial 25 m frente a 50 m

| Propiedad | 25 m | 50 m |
|---|---:|---:|
| Candidatos | 1.115 | 253 |
| Manifest | `madrid-pilot-grid-v1-s25-l25` | `madrid-pilot-grid-v1-s50-l50` |
| Manifest SHA-256 | `a23d3f3b...a49f11` | `ad35d5cb...10f2aa` |
| CRS de construcción | EPSG:25830 | EPSG:25830 |
| Publicación de centros | EPSG:4326 | EPSG:4326 |
| Geometría | Celda cuadrada completa en D004 | Celda cuadrada completa en D004 |
| Embeddings CT2L | Disponibles | Disponibles |
| Retrieval exhaustivo | Compatible | Compatible |
| Evaluación oficial | No disponible | No disponible |
| Coste relativo | Mayor | Menor |

El tamaño de celda no es un umbral GeoRecall. La evaluación principal puede
mantenerse en 50 m y usar 25 m como sensibilidad, pero la decisión debe fijarse
antes del test.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P6-01 | [x] Verificar ambas galerías y embeddings | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | P1-01 | Counts, manifests, CRS y bundles verificados | Configuraciones F4 y [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. |
| P6-02 | [ ] Congelar protocolo pareado 25/50 | `NOT_STARTED` / RECOMENDADA | P2/P5 | Mismas consultas, modelos, métricas y referencia | Pendiente | No comparar por igualdad de candidate ID entre galerías. |
| P6-03 | [ ] Ejecutar sensibilidad independiente | `BLOCKED` / RECOMENDADA | P7-02, P6-02 | Tabla pareada, coste y cobertura | Pendiente | Puede omitirse con justificación de recursos. |
| P6-04 | [ ] Resolver D003 | `BLOCKED` / OBLIGATORIA para configuración final | P6-03 o decisión justificada | 50 m principal y/o 25 m sensibilidad declarados | [DECISIONS.md](DECISIONS.md) | Decisión expresa del responsable/tutor. |

## I. Fase 7 — Evaluación independiente

Esta fase es obligatoria para conclusiones generales.

Se mantienen separados:

- **Mapillary exploratorio:** cámara proxy, una consulta, no ciego, no F5.4.
- **Evaluación independiente:** referencias autorizadas, protocolo congelado,
  rankings sin GT y apertura única.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P7-01 | [x] Implementar contratos F5.4 y evaluadores | `IMPLEMENTED`, `TESTED`, `VALIDATED` software / OBLIGATORIA | P1 | Tests de asignación, Recall, GeoRecall y fallos | [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md) | 2026-11-05. |
| P7-02 | [ ] Obtener 50 descripciones con referencia independiente elegible | `BLOCKED` / OBLIGATORIA | Confirmación del reparto, trabajo humano y registro | 50 ubicaciones independientes, una descripción y una referencia evaluable por ubicación | I01–I20 y H26–H37 conservan su alcance histórico | Método y estratos fijados. Pendiente recibir expedientes verificables. |
| P7-03 | [ ] Congelar particiones, ocho variantes, métricas y protocolo | `NOT_STARTED` / OBLIGATORIA | P7-02, P5-01, integración y optimización | Descripciones antes de inferencia, rankings sellados antes de abrir las referencias | Protocolo factorial offline | H38–H61 se mantiene sellado. |
| P7-04 | [ ] Ejecutar el factorial 2³ definitivo | `BLOCKED` / OBLIGATORIA | P7-03 y autorización expresa | 400 ejecuciones con denominador íntegro y resultados pareados por ubicación | Matriz sintética de 400 filas comprobada | Qwen textual y CT2L en los ocho brazos. |
| P7-05 | [ ] Analizar errores y variabilidad | `NOT_STARTED` / OBLIGATORIA | P7-04 | Tabla por consulta, regresiones, cobertura y dependencia | Pendiente | No ocultar casos sin ranking/imagen. |
| P7-06 | [ ] Decidir apertura de H38–H61 | `FROZEN`, `BLOCKED` / OPCIONAL | Política final y autorización expresa | Apertura única, sin tuning posterior | Test sellado | El factorial vigente prepara una cohorte independiente de 50 ubicaciones. |

## J. Fase 8 — Métricas

Métricas obligatorias, cuando sean aplicables:

- Recall@1/5/10 por coincidencia exacta de candidate ID.
- GeoRecall@1/5/10 con umbrales predeclarados.
- Error geográfico Top-1, media y mediana.
- Distancia mínima Top-5 y Top-10.
- Rank del candidato correcto o de la asignación exploratoria claramente etiquetada.
- Número de preguntas y respuestas informativas/no observables.
- Latencia total, LLM, CT2L y VLM.
- Número de cargas y llamadas.
- Tokens de entrada/salida y truncamiento.
- Memoria y coste computacional.

Las métricas por consulta se informan como casos; las agregadas indican
denominador, exclusiones, dispersión y dependencia. Con una sola consulta no se
calculan intervalos de confianza ni se infiere rendimiento general.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P8-01 | [x] Implementar métricas geográficas base | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | P1 | Haversine, Recall, GeoRecall y mínimos Top-K verificados | `src/tfg_phase0/f4_evaluation.py`, tests | 2026-11-05. |
| P8-02 | [ ] Congelar contrato común de las ocho variantes | `NOT_STARTED` / OBLIGATORIA | P5-01, P7-03 | Mismo esquema y 50 ubicaciones por brazo | Pendiente | Incluir costes y llamadas. |
| P8-03 | [ ] Generar tablas y figuras finales | `NOT_STARTED` / OBLIGATORIA | P7-05 | Datos trazables, sin sugerir significación inexistente | Pendiente | Cada figura debe tener fuente y hash. |

## K. Fase 9 — Reproducibilidad y cierre técnico

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P9-01 | [x] Versionar schemas, hashes y contratos principales | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Continua | Validadores y content IDs en fases críticas | `schemas/`, `src/tfg_phase0/`, tests | Mantener en cada cambio. |
| P9-02 | [ ] Ejecutar suite pertinente final | `NOT_STARTED` / OBLIGATORIA | Código final | Tests seleccionados y resultado registrado | Pendiente | No ejecutar modelos como tests unitarios. |
| P9-03 | [ ] Crear inventario portable de artefactos externos | `BLOCKED` / OBLIGATORIA | Decisiones/licencias | Rutas lógicas, hashes y obtención autorizada | `results/README.md`, `checkpoints/README.md` parciales | Eliminar dependencia de rutas absolutas versionadas. |
| P9-04 | [ ] Reproducir experimentos finales desde entorno limpio | `NOT_STARTED` / OBLIGATORIA | P7, P9-03 | Comandos, versiones, outputs y hashes coinciden | Pendiente | Idealmente en segunda máquina; si no, documentar límite. |
| P9-05 | [ ] Auditar errores, fallos y limpieza | `IMPLEMENTED` parcial / OBLIGATORIA | P9-02 | Fail-closed, cero secretos/pesos/datos staged | Runtime phased y guías | Revisar todos los runners finales. |
| P9-06 | [ ] Auditoría final del repositorio | `NOT_STARTED` / OBLIGATORIA | Todas las fases técnicas | Enlaces, Markdown, Mermaid, licencias, secretos, tamaños y estado Git | Pendiente | Antes de entrega de código. |

## L. Fase 10 — Memoria LaTeX

### Estado auditado

| Elemento | Estado real |
|---|---|
| Infraestructura LaTeX | `IMPLEMENTED`; compilación histórica documentada el 2026-10-08 |
| Introducción | Mayormente redactada, pero desactualizada respecto a Madrid actual |
| Estado del arte | Parcial; secciones OSM, SPOT y comparación pendientes |
| Análisis y requisitos | `NOT_STARTED` en contenido; capítulo vacío |
| Diseño | Parcial |
| Implementación | Casi vacío y contiene afirmaciones obsoletas |
| Evaluación | Capítulo vacío |
| Conclusiones | Capítulo vacío |
| Anexos A–C | Vacíos |
| Bibliografía | Parcial; tres citas sin entrada |
| Compilación actual | `BLOCKED`; la validación histórica no cubre el estado presente |
| Normativa tipo B | Recopilación local de fuentes; cumplimiento administrativo no acreditado |

Cada experimento completado crea una tarea de documentación en la memoria: método,
identidades, resultados, limitaciones y relación con objetivos.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / ruta | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P10-01 | [ ] Confirmar título, tipología B, metadatos y situación administrativa | `BLOCKED` / OBLIGATORIA | Dirección/secretaría | Sin `PENDIENTE`; título idéntico al aprobado | `latex-memory/metadata.tex` | Verificar con dirección. |
| P10-02 | [ ] Completar análisis y `tab:requisitos` | `NOT_STARTED` / OBLIGATORIA | Roadmap técnico | Requisitos con IDs y estados verificables | `capitulos/03_analisis.tex` | Resolver referencia rota. |
| P10-03 | [ ] Completar estado del arte y bibliografía | `IMPLEMENTED` parcial / OBLIGATORIA | Fuentes primarias | Sin placeholders ni citas ausentes | `capitulos/02_estado_del_arte.tex`, `bibliografia.bib` | Añadir OSM, SPOT, comparación y claves faltantes. |
| P10-04 | [ ] Actualizar arquitectura y diseño real | `IMPLEMENTED` parcial / OBLIGATORIA | P5 freeze | Diagrama y fronteras actualizados | `capitulos/04_diseno.tex` | Distinguir implementado/propuesto. |
| P10-05 | [ ] Documentar implementación F0–F5, LLM, diálogo y VLM | `NOT_STARTED` en memoria / OBLIGATORIA | P9 | Rutas relativas, contratos, pruebas y procedencia | `capitulos/05_implementacion.tex` | Corregir afirmación de que no hay galería Madrid. |
| P10-06 | [ ] Escribir experimentación y evaluación | `NOT_STARTED` / OBLIGATORIA | P7, P8 | Protocolos, resultados y amenazas trazables | `capitulos/06_evaluacion.tex` | Separar New York, Mapillary y evaluación independiente. |
| P10-07 | [ ] Escribir conclusiones | `NOT_STARTED` / OBLIGATORIA | P10-06 | Objetivos cumplidos/parciales, sin resultados nuevos | `capitulos/07_conclusiones.tex` | Tras cerrar evaluación. |
| P10-08 | [ ] Completar anexos de reproducción, acrónimos e IA | `NOT_STARTED` / OBLIGATORIA | P9, registro de IA | Ningún anexo vacío; coherencia con declaración institucional | `anexos/anexo_a.tex` a `anexo_c.tex` | Registrar uso de agentes y revisión humana. |
| P10-09 | [ ] Crear figuras, tablas y fórmulas finales | `NOT_STARTED` / OBLIGATORIA | P8-03 | Toda figura/tabla citada, explicada y con procedencia | `latex-memory/imagenes/` | Incluir matriz A0–A5 y resultados. |
| P10-10 | [ ] Sanear referencias y compilar limpio | `BLOCKED` / OBLIGATORIA | P10-01 a P10-09 | `latexmk` sin citas/referencias indefinidas; revisión visual | `latex-memory/VALIDACION.md` se actualizará | No compilar en este BUILD. |
| P10-11 | [ ] Verificar normativa tipo B y extensión | `BLOCKED` / OBLIGATORIA | Fuente oficial vigente | Máximo/objetivo confirmado, recuento documentado y formularios identificados | `latex-memory/recursos/FUENTES.md` | Revalidar enlaces y requisitos antes de depósito. |

## M. Fase 11 — Entrega y defensa

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P11-01 | [ ] Revisión científica y editorial final | `NOT_STARTED` / OBLIGATORIA | P10 | Dirección aprueba versión exacta | Pendiente | Incluir revisión de afirmaciones y licencias. |
| P11-02 | [ ] Compilación definitiva y hash del PDF | `NOT_STARTED` / OBLIGATORIA | P11-01 | Build limpio, PDF inspeccionado y SHA-256 registrado | Pendiente | No modificar tras depósito. |
| P11-03 | [ ] Validar normativa, autoría e IA | `BLOCKED` / OBLIGATORIA | P10-11 | Formularios y declaración coherentes | Pendiente | Confirmar Anexos institucionales vigentes. |
| P11-04 | [ ] Preparar entrega de código y reproducción | `NOT_STARTED` / OBLIGATORIA | P9-06 | README final, artefactos permitidos y demo sin secretos | Pendiente | Pesos/datasets fuera de Git. |
| P11-05 | [ ] Preparar demostración reproducible | `NOT_STARTED` / RECOMENDADA | P11-04 | Ruta estable o vídeo/fallback sin red | Pendiente | No depender de servicios no autorizados. |
| P11-06 | [ ] Crear presentación y resumen visual | `NOT_STARTED` / OBLIGATORIA | P11-01 | Problema, aportación, método, resultados, límites y conclusiones | Pendiente | Sin logotipos corporativos no permitidos. |
| P11-07 | [ ] Ensayar defensa y preguntas del tribunal | `NOT_STARTED` / OBLIGATORIA | P11-06 | ≥3 ensayos cronometrados y respuestas sustentadas | Pendiente | Preparar preguntas de protocolo, GT, licencias e IA. |

## Riesgos y bloqueos activos

| ID | Bloqueo | Afecta | Resolución necesaria |
|---|---|---|---|
| B-01 | Cero referencias de cámara admitidas para el protocolo vigente | Evaluación geográfica | Fuentes verificadas, incertidumbre acreditada y revisión personal del titular. |
| B-02 | Reparto confirmado 25/25 con 8/9/8 por región. Procedimiento de la cohorte pendiente | Evaluación independiente | Cerrar selección y referencia geográfica. Preparar los expedientes del observador simulado antes de congelar. I01–I20 conserva su alcance histórico. |
| B-03 | H38–H61 permanece sellado | Test one-shot alternativo | Política final y autorización expresa. |
| B-04 | H26 histórico completado; falta ampliar resultados a la cohorte | A1/A3, P3-06 | Conservar esa trayectoria histórica. La nueva sesión autónoma de H26 está en B-11. |
| B-05 | H27 preparado pero no autorizado | Cohorte development | Revisar y aprobar solicitudes Qwen/CT2L de H27 start. |
| B-06 | VLM no tiene evidencia independiente alineada para todos los brazos | A4/A5 | Imágenes y políticas autorizadas, sin selección por GT/ranking. |
| B-07 | Perfil OSM/licencias/checkpoint abiertos | Reproducibilidad/publicación | Resolver D007/D013/D016 o documentar límite. |
| B-08 | Memoria incompleta y estado de compilación obsoleto | Depósito | Completar P10 y recompilar. |
| B-09 | Normativa/título/tipología no acreditados en repo | Entrega | Confirmación oficial con dirección/secretaría. |
| B-10 | Resuelto en H26 mediante la transferencia exclusiva de la torre textual de CrossText2Loc | E0 validado técnicamente y ranking completo persistido | Conservar el perfil provisional en H26. [Expediente](EXPERIMENTS.md#2026-11-28--recuperación-de-h26-con-transferencia-textual). |
| B-11 | Cierre funcional de E3 verificado desde checkpoints. F5.3, OSM, política visual, Top-10, agrupamiento, API, SSE, Chromium y liberación acreditados. | Validación integral hasta el ranking final con DialogueVPR | Calificar el observador aislado, la generalización de F5.3 y la equivalencia del frontend con el ejecutor factorial. [Cierre funcional](F53_E3_OPERATIONAL_CLOSURE.md). |

## Próxima tarea recomendada

**Cerrar la entrega de instalación para las identidades reales.**
Materializar y verificar los inventarios de montaje por perfil y el
paquete de aceptación con los tres puertos ya adaptados. La
intervención administrativa requiere una autorización única sobre
la huella final y debe terminar con las sondas reales. Qwen E0
permanece pendiente del alcance sucesor y de autorización separada.
[Intervención de custodia](PGX_CUSTODIA_INTERVENCION.md).

## Protocolo obligatorio de actualización

Al terminar cualquier tarea sustancial:

1. Leer esta hoja de ruta y localizar el ID de tarea.
2. Verificar los artefactos producidos, no solo la salida de consola.
3. Comprobar todos los criterios de aceptación.
4. Actualizar el estado usando la leyenda, sin marcar `[x]` si falta algún criterio.
5. Registrar evidencia y rutas de artefactos.
6. Registrar bloqueos nuevos y su alcance.
7. Actualizar dependencias si el trabajo las modifica.
8. Identificar una única próxima tarea recomendada.
9. Indicar autorizaciones necesarias y acciones no autorizadas.
10. Añadir una entrada al historial sin borrar ni reescribir las anteriores.
11. Registrar el experimento en [EXPERIMENTS.md](EXPERIMENTS.md) si hubo ejecución.
12. Registrar en [DECISIONS.md](DECISIONS.md) solo decisiones expresamente
    aprobadas; una propuesta sigue siendo propuesta.
13. Crear o actualizar la tarea correspondiente de la memoria LaTeX.
14. No ejecutar automáticamente la tarea siguiente: recomendarla y esperar
    autorización.

Si una tarea falla:

- mantenerla sin completar;
- registrar fase, fallo, causa conocida y evidencia conservada;
- distinguir fallo científico, contractual, de datos, autorización o
  infraestructura;
- indicar la acción mínima necesaria;
- no borrar artefactos históricos ni repetir automáticamente una inferencia.

## Historial de avances

Las entradas son append-only.

### 2026-11-09 — P3-06/P7-02-DEVELOPMENT-COHORT-01

- **Tarea:** preparar una cohorte development para DialogueVPR y
  `en_cartographic`, priorizando texto antes de VLM.
- **Resultado:** selección predeclarada de H26, H27, H28, H29, H31, H33, H36 y
  H37; 8/8 descripciones humanas congeladas y 8/8 imágenes locales hashadas. Se
  implementaron UI de un turno, validación de respuestas, runner adaptativo y
  pareado, autorizaciones separadas y evaluación post-freeze.
- **Evidencia:** [DIALOGUE_DEVELOPMENT_COHORT.md](DIALOGUE_DEVELOPMENT_COHORT.md),
  `src/tfg_phase0/dialogue_development.py`, seis scripts, tests y artefactos v3.
- **Ejecución:** solo materialización y preflight CPU; 0 respuestas, 0 cargas de
  modelo, 0 inferencias Qwen/CT2L, 0 VLM. Veinticinco tests relevantes pasaron.
- **Decisiones:** H38–H61 no se abrió; I01–I20 no es condición del development;
  no se seleccionaron casos por métricas ni se declara mejora.
- **Bloqueos:** tres autorizaciones v3 siguen pendientes y faltan todas las
  respuestas humanas. P7-02 independiente continúa sin resolverse.
- **Próximo paso:** autorizar Qwen3-8B y CT2L para `start` de H26, renderizar solo
  su turno 1 y obtener una respuesta humana; no ejecutarlo automáticamente.

### 2026-11-09 — P3-06-H26-PREFLIGHT-BLOCKED-01

- **Tarea:** auditar y preparar el primer `start` exclusivo de H26.
- **Resultado:** identidades de cohorte, plan, H26, imagen, Qwen3-8B, CT2L, CLIP,
  galería y embeddings verificadas. `stable-swap-v1` pasó con 0 procesos compute
  y sin actividad de swap en cinco muestras. Se crearon solicitudes H26 de una
  carga/llamada por etapa, todavía no aprobadas.
- **Bloqueo:** `.venv-cvgtext` usa Transformers 4.44.2 y rechaza `qwen3`; el
  entorno Transformers 5.9.0 reconoce Qwen3 pero no contiene CLIP. El runner de
  proceso único no es ejecutable con los entornos host validados.
- **Evidencia:** `results/generated/dialogue-development-h26-start-v1/plan.json`,
  `preflight.json` y dos solicitudes pendientes.
- **Ejecución:** 0 cargas, 0 inferencias, 0 EN0, 0 rankings, 0 preguntas y 0 VLM.
- **Próximo paso:** adaptar el runner a la imagen unificada F5.11 o a workers
  secuenciales aislados; repetir preflight y solicitar autorizaciones nuevas.

### 2026-11-09 — P3-06-H26-RUNTIME-READY-01

- **Tarea:** corregir el runtime H26 sin instalar paquetes ni modificar imágenes,
  checkpoint, prompt, galería o embeddings.
- **Resultado:** backend `f511-ephemeral-sequential-v1`: un contenedor Qwen
  produce EN0 y termina; otro contenedor CT2L valida su hash, produce E0, usa el
  orquestador existente para seleccionar pregunta 1 y termina. El supervisor host
  no importa librerías de modelos.
- **Compatibilidad:** `crosstext2loc-gb10:f511` contiene Python 3.12.3,
  Transformers 5.9.0, `Qwen3Config`, PyTorch y CLIP. Ambos entrypoints alcanzaron
  su frontera CPU con red desactivada, raíz/montajes read-only, cero pesos y cero
  CUDA.
- **Evidencia:** `src/tfg_phase0/dialogue_development_runtime.py`, dos workers,
  tests y `results/generated/dialogue-development-h26-start-v2/`.
- **Preflight:** `H26_RUNTIME_READY_AWAITING_AUTHORIZATION`; gate
  `stable-swap-v1` PASS, 0 procesos compute, Ollama vacío y riesgo residual por
  swap casi llena.
- **Autorizaciones:** dos solicitudes v2 pendientes, una carga/llamada cada una,
  cero reintentos. v1 queda superseded sin modificar sus bytes.
- **Ejecución:** 0 inferencias reales, 0 EN0/E0 reales y 0 preguntas.
- **Próximo paso:** revisión y aprobación explícita de ambas solicitudes v2; no
  ejecutar automáticamente.

### 2026-11-09 — P3-06-H26-ATTEMPT-001-BLOCKED

- **Tarea:** ejecutar el primer `start` real H26 tras aprobación explícita y
  separada de Qwen3-8B y CT2L.
- **Autorizaciones:** aprobadas a las 09:13:48Z, una carga/llamada por etapa, cero
  reintentos; quedan consumidas y no son reutilizables.
- **Resultado:** `stable-swap-v1` inmediato falló con
  `active_swap_fault_reclaim_or_oom`. El runner se detuvo antes del contenedor
  Qwen, como exige el protocolo.
- **Postcomprobación:** swap libre 0 B, RAM disponible 108.461.584.384 B, cero
  procesos compute, cero modelos Ollama, cero contenedores F5.11 y cero outputs en
  `run/`.
- **Ejecución:** 0 cargas Qwen, 0 llamadas Qwen, 0 cargas CT2L, 0 llamadas CT2L,
  0 EN0/E0, 0 preguntas y 0 VLM.
- **Evidencia:** `results/generated/dialogue-development-h26-start-v2/attempt-001-blocked.json`.
- **Próximo paso:** esperar una ventana estable y solicitar autorizaciones nuevas;
  no vaciar swap ni reintentar automáticamente.

### 2026-11-09 — P3-06-H26-STABLE-SWAP-AUDIT-01

- **Tarea:** diagnosticar `active_swap_fault_reclaim_or_oom` sin modificar host ni
  ejecutar modelos.
- **Causa exacta:** el gate rechazó porque al menos uno de seis contadores cambió,
  pero attempt-001 no persistió sus cinco muestras; el contador exacto no es
  recuperable. OOM queda descartado (`oom_kill=0`). Clasificación D para el evento
  exacto, con A confirmada como actividad real intermitente posterior.
- **Evidencia actual:** ventana 18 s con `pgmajfault=+1`,
  `pgscan_kswapd=+229671`, `pgsteal_kswapd=+229574`, PSI avg10 0, RAM disponible
  108,26–108,36 GB y swap libre 4 KiB. Otra ventana observó reclaim directo.
- **Swap:** 17.179.860.992/17.179.865.088 B usados; 219 procesos con `VmSwap`.
  No se detuvieron procesos ni se alteró swap.
- **Validez:** cálculo first/last y fallo cerrado correctos; no se cambian
  umbrales. Se corrige solo trazabilidad: `active_counters` y persistencia atómica
  de muestras antes de abortar.
- **Evidencia:** `stable-swap-diagnostic-v1.json` y
  `stable-swap-diagnosis-v1.json` bajo el directorio H26 v2.
- **Próximo paso:** esperar una ventana extendida estable; después regenerar plan
  y autorizaciones nuevas. No iniciar attempt-002 automáticamente.

### 2026-11-09 — P3-06-H26-EXTENDED-WINDOW-01

- **Tarea:** observar una única ventana extendida nominal de 60 s mediante 31
  muestras cada 2 s, sin inferencia ni cambios del host.
- **Duración:** 60 s nominales entre intervalos; 74,877383 s reales entre primera
  y última muestra por el coste de sondas GPU/Ollama.
- **Resultado:** `MEMORY_WINDOW_UNSTABLE`.
- **Deltas:** `pgmajfault +606`, `pgscan_direct +1.331.545`,
  `pgsteal_direct +1.315.394`, `pgscan_kswapd +11.668.619`,
  `pgsteal_kswapd +11.659.969`; swap-in/out y OOM 0.
- **Presión:** PSI some/full avg10 máximo 15,88; RAM disponible mínima/máxima
  53.611.757.568/108.772.904.960 B, oscilación 55.161.147.392 B.
- **Carga incompatible:** `ollama/llama-server` apareció desde muestra 17 y Ollama
  constó residente/no verificable desde muestra 24. No fue iniciado ni detenido
  por este proyecto.
- **Evidencia:** `extended-memory-window-60s-v1.json` y su resumen; SHA-256 del
  artefacto principal `c3ffb328...cf4865`.
- **Decisión:** no existen condiciones para preparar attempt-002; no se crean
  autorizaciones ni se ejecutan modelos.
- **Próximo paso:** esperar la retirada natural/por propietario de la carga y
  solicitar otra auditoría de 60 s; no repetir automáticamente.

### 2026-11-09 — P3-06-H26-OPS-WINDOW-PLAN-01

- **Tarea:** definir la forma mínima de conseguir una ventana H26 sin nuevas
  modificaciones de infraestructura.
- **Estado actual:** cero procesos compute y `ollama ps` vacío; PSI avg10 0 y
  108.497.776.640 B disponibles. Swap casi llena. El contenedor Ollama sigue
  activo, `unless-stopped` y con puerto 11434 publicado.
- **Propuesta:** reserva exclusiva de 20 min coordinada con el responsable, sin
  peticiones Ollama, trabajos GPU o cargas intensivas desde antes de la auditoría
  hasta cerrar CT2L.
- **Procedimiento:** comprobación instantánea → ventana 60 s → solo si PASS,
  preparar attempt-002 y nuevas autorizaciones → `stable-swap-v1` inmediato →
  H26 start → parada tras pregunta 1.
- **Evidencia:** [H26_PGX_EXECUTION_WINDOW.md](H26_PGX_EXECUTION_WINDOW.md).
- **Bloqueo:** requiere coordinación humana del uso compartido de PGX; el proyecto
  no detiene servicios ni modifica swap.
- **Próximo paso:** solicitar al responsable fecha/hora para la reserva; no lanzar
  automáticamente otra auditoría.

### 2026-11-09 — P3-06-H26-RESERVED-WINDOW-02

- **Tarea:** continuar H26 tras confirmación explícita de una reserva exclusiva de
  20 min, limitada a una auditoría read-only.
- **Resultado:** `MEMORY_WINDOW_UNSTABLE` por `pgmajfault +14`.
- **Aislamiento conseguido:** 31/31 muestras sin procesos compute ni modelos
  Ollama; PSI some/full avg10 máximo 0; reclaim directo, kswapd, swap I/O y OOM
  con delta 0.
- **RAM:** 108.609.290.240–108.776.062.976 B; oscilación 166.772.736 B, dentro
  del límite de 1 GiB. Swap libre 184.320 B, no usada como fallo automático.
- **Duración:** 60 s nominales y 66,540258 s entre primera/última muestra.
- **Evidencia:** `extended-memory-window-60s-v2.json`, SHA-256
  `fbde9aa2...a56f0`, y resumen asociado.
- **Decisión:** no preparar attempt-002, no emitir autorizaciones y no ejecutar
  inferencia. No hubo retry.
- **Próximo paso:** coordinar otra reserva cuando proceda; repetir una única
  ventana y exigir delta cero también en major faults.

### 2026-11-09 — P3-06-H26-STABLE-SWAP-V2-01

- **Tarea:** revisar si 14 major faults globales aislados justificaban bloquear
  H26 pese a tener cero señales concurrentes de presión real.
- **Decisión:** D097 acepta `stable-swap-v2` para H26. `pgmajfault` sigue
  persistido como diagnóstico; bloquean sin cambios swap I/O, reclaim directo,
  OOM, PSI, RAM, GPU ajena y Ollama residente. v1 no se modifica.
- **Justificación:** ventana reservada con 108,61–108,78 GB disponibles, PSI 0,
  oscilación 0,167 GB y deltas cero en todas las señales bloqueantes; un contador
  global de fallos de página no identifica por sí solo riesgo de inferencia.
- **Implementación:** cambio mínimo en el gate, plan explícito y validador que
  rechaza autorizaciones sin `memory_policy=stable-swap-v2`; 30 tests pasan.
- **Attempt-002:** plan `dialogue-h26-start-plan-sha256-79e576...`, SHA-256
  `f0b2d8e1...69fa7`; dos solicitudes pendientes, ninguna aprobación ni inferencia.
- **Próximo paso:** solicitar aprobación separada de Qwen y CT2L; tras ambas,
  ejecutar un único gate v2 y H26 start si pasa.

### 2026-11-09 — P3-06-H26-ATTEMPT-002-START-COMPLETE

- **Tarea:** ejecutar exclusivamente H26 `start` con Qwen3-8B, CT2L y selección
  adaptativa de pregunta tras aprobación explícita.
- **Resultado:** ambos gates v2 pasaron; una llamada Qwen produjo EN0 SHA-256
  `ae631a5c...fd80`; una recuperación CT2L de 253 candidatos produjo E0 SHA-256
  `00b79c9e...f7fe`. Sesión `awaiting_answer`, una ronda y una pregunta.
- **Pregunta:** «Sin cambiar de posición, ¿puedes ver un monumento o elemento
  histórico? Responde sí, no o no puedo comprobarlo.»
- **Interfaz:** `results/generated/dialogue-development-h26-start-v3-attempt-002/turn-001/respond.html`,
  sin rankings, GT, coordenadas o preguntas futuras.
- **Incidencia:** output Qwen `0600 root`; se cambió solo el modo a `0644` en un
  contenedor offline sin GPU. Bytes/hash preservados y Qwen no se repitió.
- **Restricciones:** 0 retries, sin red, GT, VLM, H27–H61 o evaluación.
- **Evidencia:** `result.json`, estado H26 y artefactos de turno.
- **Próximo paso:** obtener la respuesta humana literal y detenerse; no ejecutar
  `answer` sin ella.

### 2026-11-09 — P3-06-H26-ANSWER-01-COMPLETE

- **Respuesta humana literal:** «No, no veo ningún monumento o elemento
  histórico.»; SHA-256 `c8e9d83e...ceea4a6`.
- **Validación:** paquete, H26, turno, pregunta, sesión, literal y hash coinciden;
  procedencia explícita del responsable, sin contexto externo.
- **Interpretación congelada:** `kind=ambiguous`, `informative=false`, sin
  polaridad, aclaración, claim o conflicto. La coma tras «No» impide que el parser
  actual aplique la regla de prefijo `no `; no se corrige retrospectivamente.
- **Efecto:** 0 ES1, 0 EN1, 0 E1, 0 llamadas Qwen/CT2L; E0 se reutiliza sin
  cambios. La política no encontró otra pregunta discriminativa y terminó con
  `stop_reason=no_discriminative_question`.
- **Evidencia:** `turn-001/response.json`, `answer-1-result.json` y
  `run/H26-state-after-answer-1.json`.
- **Resultado:** H26 completado como caso terminal de una sola pregunta; no se
  afirma mejora.
- **Próximo paso:** preparar H27/start con políticas sin cambios y autorizaciones
  nuevas; no iniciarlo automáticamente.

### 2026-11-09 — P3-06-H26-PARSER-CORRECTION-01

- **Defecto:** `interpret_answer` aceptaba `no ` pero no `no, `; la respuesta H26
  quedó falsamente `ambiguous`.
- **Corrección:** D098 reconoce `no` seguido de espacio o coma, después de las
  reglas de incertidumbre. «No sé», «No puedo comprobarlo» y «No se distingue»
  siguen no informativas. 36 pruebas iniciales y 34 de continuación pasaron.
- **Reproducción CPU:** respuesta `partially_informative`, polaridad negativa,
  claim `monument` y ES1 SHA-256 `30103123...2fa4`; 0 inferencias en replay.
- **Inferencia nueva:** una carga/llamada Qwen autorizada intentó EN1. El
  `EnCartographicQueryCompiler` rechazó la salida por `structurally_valid=false`;
  raw no persistido, EN1 no publicado, cero retries. CT2L no se ejecutó.
- **Histórico:** estados ambiguo y E0 conservan hashes originales; no se
  sobrescribieron.
- **Evidencia:** `dialogue-development-h26-corrected-v1/` y
  `round-1-execution-v2/result-blocked.json`.
- **Próximo paso:** iniciar H27 con el parser corregido; no repetir H26 EN1 ni
  modificar prompt/validador usando este caso.

### 2026-11-09 — P3-06-H26-CORRECTED-ROUND-1-COMPLETE

- **Retoma:** nueva llamada Qwen autorizada con persistencia fail-closed. El raw
  conservó correctamente «I cannot see a monument or historical element...».
- **Validador:** rechazó inicialmente `negation_changed` porque `NEGATION_EN` no
  incluía `cannot`. Se corrigió esa evidencia léxica con regresión; el raw se
  revalidó sin repetir Qwen.
- **EN1:** SHA-256 `5e54a018...f473bb`; ES1 SHA-256 `30103123...2fa4`.
- **E1:** recuperación exhaustiva de 253 candidatos, SHA-256
  `cd5b20b0...76afb`.
- **Pregunta 2:** «Sin cambiar de posición, ¿puedes ver una iglesia o lugar de
  culto? Responde sí, no o no puedo comprobarlo.»
- **Estado:** `awaiting_answer`, 2 rondas, 2 turnos, 1 respuesta y 1 claim.
- **Interfaz:** `dialogue-development-h26-corrected-v1/turn-002/respond.html`.
- **Restricciones:** cero retries de modelo, sin GT, VLM, H27–H61 o evaluación.
- **Próximo paso:** obtener respuesta humana turno 2 y detenerse.

### 2026-11-09 — P3-06-H26-ANSWER-02-PREPARED

- **Respuesta literal:** «No, no veo ninguna iglesia ni lugar de culto.»;
  SHA-256 `2a65e624...4ab2d`.
- **Validación:** paquete H26/turno 2 y pregunta congelada coinciden; procedencia
  humana explícita, sin contexto externo.
- **Interpretación:** `partially_informative`, polaridad negativa, claim activo
  `church`; no ambigua tras D098.
- **ES2:** descripción original + negación monumento + negación iglesia, en orden
  cronológico; SHA-256 `88fe76ce...b3d4e`.
- **Inferencia:** 0 llamadas Qwen/CT2L en esta preparación. EN2/E2 son necesarios
  para decidir pregunta 3 o parada.
- **Plan:** `dialogue-h26-corrected-continuation-sha256-a321f1...`, dos solicitudes
  pendientes, cero aprobaciones.
- **Próximo paso:** aprobación explícita separada; no cargar modelos antes.

### 2026-11-09 — P3-06-H26-CORRECTED-ROUND-2-COMPLETE

- **EN2:** SHA-256 `e5e1a79c...f961f`; contiene las negaciones de monumento e
  iglesia. Una llamada Qwen efectiva, cero retries.
- **E2:** ranking exhaustivo 253 candidatos, SHA-256 `beb80fe9...a5a08`.
- **Incidencia:** primer worker CT2L de ronda 2 cargó modelo pero rechazó el
  request antes de retrieval por límite de ronda; 0 llamadas. Se corrigió el
  preflight, se autorizó reanudación CT2L-only y EN2 no se repitió.
- **Pregunta 3:** «Sin cambiar de posición, ¿puedes ver un parque o jardín?
  Responde sí, no o no puedo comprobarlo.»
- **Estado:** `awaiting_answer`, 3 rondas, 3 turnos, 2 respuestas, 2 claims.
- **Interfaz:** `dialogue-development-h26-corrected-v1/turn-003/respond.html`.
- **Próximo paso:** obtener respuesta humana turno 3; después cerrar H26 por
  máximo de preguntas sin forzar otra inferencia.

### 2026-11-09 — P3-06-H26-COMPLETE

- **Respuesta 3:** «No, no veo ningún parque ni jardín.»; interpretación negativa
  informativa y claim `park`.
- **Cierre:** el orquestador se corrigió para aplicar `max_questions=3` antes de
  compilar/retrieval tras la última respuesta. ES3 se materializó en CPU; no se
  generaron EN3/E3 ni se cargaron modelos.
- **Estado:** `completed`, `max_questions_reached`, 3 rondas, 3 turnos, 3
  respuestas y 3 claims negativos.
- **ES3:** SHA-256 `bcb00840...4b69d`; estado final SHA-256
  `4ada2986...59fb`.
- **Trayectoria:** EN0–EN2 y E0–E2 preservados; ejecución original ambigua también
  preservada y separada. No se afirma mejora geográfica.
- **H27:** plan `dialogue-h27-start-plan-sha256-355802...`, dos solicitudes
  pendientes, cero inferencias.
- **Próximo paso:** aprobar o rechazar H27 start; no iniciarlo automáticamente.

### 2026-11-06 — P3-EN-CARTOGRAPHIC-INTEGRATION-01

- **Tarea:** integrar acumulación española, `en_cartographic`, CT2L y selección
  adaptativa de preguntas.
- **Resultado:** contratos y orquestadores CPU para dos protocolos separados:
  `paired_frozen` y `adaptive_en_ranking`. Cada ronda registra ES, EN y ranking;
  no hay chaining inglés ni GT. 42 tests con fakes pasan.
- **Evidencia:** `src/tfg_phase0/dialogue_en_cartographic_integration.py`, schema,
  tests y `results/generated/dialogue-v3-en-cartographic-integration-preparation-v1/`.
- **Decisiones:** no modificar ni reinterpretar el piloto histórico; la nueva
  comparación pareada usa el mismo ES en ambos brazos. La política adaptativa E se
  informa por separado porque cambia la trayectoria de preguntas.
- **Bloqueos:** 0 casos formalmente evaluables y ninguna autorización nueva. El
  piloto n=1 ya ejecutado es solo retrospectivo. H01–H37 podrían usarse para
  development tras recoger respuestas humanas nuevas, no como test independiente.
- **Próximo paso:** recoger/freeze respuestas sobre un conjunto development o
  independiente y emitir autorizaciones nuevas ligadas a ese plan; no reutilizar
  las del piloto.

### 2026-11-06 — P3-SPANISH-ACCUMULATION-AUDIT-01

- **Tarea:** auditar y preparar la acumulación española previa a
  `en_cartographic` para multiquery.
- **Resultado:** el piloto histórico no usa el mismo formato entre brazos: R
  ordena `Ct…C1,D`; E usa `D,C1…Ct`. Qwen reconstruyó cada ronda desde español y
  no encadenó inglés. Se implementó `dialogue-spanish-accumulation-v1` para
  futuras consultas: D primero, aclaraciones cronológicas y primera persona.
- **Evidencia:** `src/tfg_phase0/dialogue_spanish_accumulation.py`,
  `scripts/materialize_dialogue_spanish_accumulation.py` y
  `results/generated/dialogue-v3-spanish-accumulation-audit-v1/`.
- **Decisiones:** no reinterpretar resultados históricos; la comparación futura
  R/E usará el mismo ES(q,t), aunque seguirá combinando efecto de idioma y
  reformulación. Respuestas no informativas se trazan sin inventar claims.
- **Bloqueos:** no existen question packages frozen ni submissions humanas
  revisadas. La interfaz v3 muestra preguntas futuras y debe ser sustituida por
  una UI secuencial antes de afirmar cegado prospectivo.
- **Próximo paso:** completar el paquete humano secuencial y congelar esta política
  en el protocolo antes de recoger respuestas/inferir.

### 2026-11-06 — P7-HUMAN-PACKAGE-01

- **Tarea:** preparar anotación humana I01–I20 para evaluación multi-consulta.
- **Resultado:** paquete local con 20 referencias opacas, ledger/checklist, 12
  pares, 12 bloques, descripciones, diálogo condicionado a preguntas congeladas,
  reviews A/B y adjudicación. Cero outputs humanos y cero elegibles.
- **Evidencia:** `results/generated/dialogue-v3-multiquery-human-package-v3/`,
  `scripts/build_dialogue_multiquery_human_package.py` y schemas multiquery.
- **Decisiones:** no generar preguntas libremente ni respuestas; no fingir firma
  de ledger; no servir geografía, assets originales o H38–H61.
- **Bloqueos:** firma/respuesta del custodio, 12 reviews de pares, 12 reviews de
  bloques, descripciones, preguntas congeladas, respuestas, reviews A/B,
  adjudicación y al menos 12 supervivientes.
- **Incidencia:** v2 se preserva como intento superseded por JavaScript inválido;
  v3 corrige el escape y valida siete interfaces con Node.
- **Próximo paso:** acción humana de ledger y revisión de independencia; no
  ejecutar inferencias.

### 2026-11-06 — P7-MULTIQUERY-PREPARATION-01

- **Tarea:** auditar y preparar una evaluación multi-consulta independiente de
  DialogueVPR literal frente a `en_cartographic`.
- **Resultado:** 0 consultas elegibles. H01–H37 son development/calibración,
  H38–H61 permanece sellado, F5.4 tiene n=0 e I01–I20 tiene 20 referencias
  técnicas pero cero observaciones/anotaciones/diálogos elegibles. Se crearon
  contratos CPU, plantillas humanas y protocolo A0–A3 draft.
- **Evidencia:** `schemas/dialogue_multiquery_*.schema.json`,
  `src/tfg_phase0/dialogue_multiquery.py`,
  `docs/DIALOGUE_MULTIQUERY_HUMAN_ANNOTATION.md` y
  `results/generated/dialogue-v3-multiquery-preparation-v1/`.
- **Decisiones:** no ejecutar Qwen/CT2L con datos incompletos, no contar rondas o
  variantes como consultas independientes y no abrir H38–H61.
- **Bloqueos:** ledger ciego, 12 revisiones de escena, anotaciones/reviews humanas,
  diálogos prospectivos y referencia congelada; mínimo 12 casos elegibles.
- **Próximo paso:** completar gates humanos I01–I20 mediante custodio y paquete de
  anotación; después congelar el protocolo antes de cualquier inferencia.

### 2026-11-06 — P2-05/P2-08-COMPLETE-01

- **Tarea:** revisar E1–E3, auditar CLIP, ejecutar CT2L y comparar R0–R3 con
  E0–E3.
- **Resultado:** cuatro reviews aprobadas; 15/28/40/48 tokens sin truncamiento;
  una carga CT2L y cuatro rankings exhaustivos. E0/E1 empeoran error Top-1 frente
  a R0/R1 (+201,28/+357,30 m); E2/E3 empatan. La celda proxy mejora de rank pero
  nunca entra en Top-10.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-queries-reviewed-v2.json`,
  `dialogue-v3-en-cartographic-clip-audit-v1.json`,
  `dialogue-v3-en-cartographic-retrieval-v1.json`,
  `dialogue-v3-en-cartographic-evaluation-v1.json` y reporte experimental.
- **Decisiones:** no promover `en_cartographic` como superior; conservar ambos
  brazos. Resultado exploratorio de una consulta, no F5.4.
- **Bloqueos:** evaluación independiente multi-consulta; el runner actual no
  persistió latencias CT2L por ronda.
- **Próximo paso:** retomar la evaluación independiente P7; no ajustar el prompt
  con este caso.

### 2026-11-06 — P2-04-CONTINUATION-COMPLETE-01

- **Tarea:** generar E1–E3 tras aprobación de E0 y ensamblar E0–E3.
- **Resultado:** `stable-swap-v1` pasó; Qwen3-8B realizó una carga y tres llamadas.
  E1–E3 superaron el validador v2 y quedaron `pending`. El bundle compuesto
  conserva E0 `reviewed`, lineage completo, dos cargas acumuladas, cuatro llamadas
  y cero retries.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-continuation-preflight-v2.json`,
  `dialogue-v3-en-cartographic-qwen-continuation-authorization-v2.json`,
  `dialogue-v3-en-cartographic-queries-continuation-v2/` y
  `dialogue-v3-en-cartographic-queries-composed-v2/`.
- **Decisiones:** no afirmar una sola carga total; no ejecutar auditoría CLIP ni
  CT2L hasta la revisión humana de E1–E3.
- **Bloqueos:** aprobación humana pendiente de E1, E2 y E3.
- **Próximo paso:** `P2-05`, revisión semántica humana ciega a rankings/GT.

### 2026-11-06 — P2-04-CONTINUATION-BLOCKED-01

- **Tarea:** registrar aprobación humana de E0 y generar E1–E3 mediante contrato
  continuation-v2.
- **Resultado:** E0 se registró como `APPROVED_WITHOUT_CHANGES` y quedó ligada
  por hash al parent histórico. Los 71 tests CPU pasan. `stable-swap-v1` bloqueó
  antes de crear autorización por un proceso compute ajeno de otro proyecto;
  cero inferencias E1–E3.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-e0-human-review-v1.json`
  y `results/generated/dialogue-v3-en-cartographic-continuation-blocked-v2.json`.
- **Decisiones:** no detener el proceso ajeno, no crear autorización innecesaria y
  no crear bundles de continuación o composición parciales.
- **Bloqueos:** PID 2433323, `/home/dataai/Projects/MaJor/.venv/bin/python`, con
  2.513 MiB GPU; el swap sigue casi lleno aunque estable.
- **Próximo paso:** cuando el proceso termine, repetir preflight y solicitar una
  autorización continuation-v2 nueva ligada a review, parent, runner y validador.

### 2026-11-05 — P2-04-VALIDATOR-FIX-01

- **Tarea:** corregir el falso positivo de idioma de E0 y preparar continuación
  E1–E3 sin inferencia.
- **Resultado:** `dialogue-language-evidence-v2` trata palabras compartidas como
  neutrales y exige evidencia inglesa positiva sin español inequívoco. E0 conserva
  exactamente su texto/hash y pasa controles v2 como
  `ELIGIBLE_FOR_HUMAN_REVIEW`; no está aprobada por una persona.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-validator-fix-v2.json`,
  `src/tfg_phase0/dialogue_en_cartographic.py` y
  `scripts/continue_dialogue_en_cartographic.py`; 70 tests CPU pasan.
- **Decisiones:** no modificar el rechazo v1 ni regenerar E0. La continuación usa
  contrato v2, output separado y targets exactos E1–E3. Un bundle compuesto
  exitoso declararía cuatro llamadas en dos cargas, no una sola carga total.
- **Bloqueos:** revisión humana explícita de E0 y autorización nueva de
  continuación; no se creó autorización en este BUILD.
- **Próximo paso:** el responsable revisa E0; si la aprueba, autoriza una carga y
  máximo tres llamadas E1–E3 con cero retries.

### 2026-11-05 — P2-04-REJECTED-01

- **Tarea:** generar E0–E3 con una carga Qwen3-8B tras liberar GPU.
- **Resultado:** `stable-swap-v1` pasó; se cargó el modelo y E0 produjo `I am in
  a plaza surrounded by buildings with balconies.`. El validador fail-closed la
  rechazó por `language_mismatch`; E1–E3 no se intentaron y no hubo retry.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-queries-v1/` y
  `results/generated/dialogue-v3-en-cartographic-qwen-rejected-v1.json`.
- **Decisiones:** conservar el bundle rechazado; no corregir ni aprobar E0 de
  forma automática. `plaza` es inglés válido, por lo que el detector presenta un
  posible falso positivo que exige revisión y versión nueva.
- **Bloqueos:** revisar tests y contrato del detector de idioma sin modificar el
  prompt ni los outputs históricos; después será necesaria autorización nueva.
- **Próximo paso:** nuevo BUILD CPU para corregir/versionar el validador; P2-04
  permanece sin completar.

### 2026-11-05 — P2-04-BLOCKED-01

- **Tarea:** ejecutar una carga Qwen3-8B y cuatro generaciones E0–E3.
- **Resultado:** `stable-swap-v1` bloqueó antes de cargar el modelo por un proceso
  compute ajeno y Ollama con `qwen3.8:latest` residente; cero generaciones.
- **Evidencia:**
  `results/generated/dialogue-v3-en-cartographic-qwen-blocked-v1.json`.
- **Decisiones:** no detener el proceso ajeno, no reintentar y no reutilizar la
  autorización consumida.
- **Bloqueos:** esperar a que el propietario descargue el modelo Ollama y volver a
  verificar GPU, Ollama, memoria y snapshot.
- **Próximo paso:** solicitar una autorización Qwen nueva cuando los recursos estén
  libres; P2-04 permanece sin completar.

### 2026-11-05 — P2-03

- **Tarea:** implementar la rama DialogueVPR `en_cartographic` E0–E3.
- **Resultado:** constructor y fuentes byte-exactas, prompt versionado, validador
  fail-closed, materializador `prepare/fake/real`, auditor CLIP, runner CT2L
  independiente y evaluador E/R implementados; 54 tests CPU pasan.
- **Evidencia:** `src/tfg_phase0/dialogue_en_cartographic.py`,
  `scripts/*dialogue_en_cartographic*.py`, `tests/test_dialogue_en_cartographic.py`
  y `results/generated/dialogue-v3-en-cartographic-implementation-v1/`.
- **Decisiones:** la equivalencia semántica siempre requiere revisión humana; los
  fixtures sintéticos no son resultados científicos; cada fase real exige una
  autorización inmutable separada.
- **Bloqueos:** no existen todavía E0–E3 reales ni auditoría CLIP real; Qwen, CT2L
  y evaluación no se ejecutaron.
- **Próximo paso:** `P2-04`, solo tras revisión y autorización Qwen explícita.

### 2026-11-05 — ROADMAP-01

- **Tarea:** crear la hoja de ruta permanente.
- **Resultado:** inventario inicial de fases P1–P11, matriz A0–A5, dependencias,
  bloqueos y protocolo de actualización.
- **Evidencia:** este documento; auditoría de README, decisiones, documentación,
  código, resultados y `latex-memory/`.
- **Decisiones:** A0–A5 se adopta como taxonomía de seguimiento desde esta fecha;
  no se presenta como convención histórica.
- **Bloqueos:** evaluación independiente y memoria final permanecen abiertos.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P2-02

- **Tarea:** preparar comparación DialogueVPR `literal_concatenation` frente a
  `en_cartographic`.
- **Resultado:** `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`; no hubo
  inferencia.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-preparation-v1/`.
- **Decisiones:** E0–E3 son una rama paralela; preservación de negaciones de
  visibilidad; cero retries.
- **Bloqueos:** falta runner, autorización Qwen y autorización CT2L.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P3-03

- **Tarea:** evaluar la sesión DialogueVPR literal con referencia de cámara
  Mapillary.
- **Resultado:** error Top-1 468,699384→213,150783 m; celda 72→167; sin hit
  Top-10 de celda.
- **Evidencia:** `results/generated/dialogue-v3-mapillary-evaluation-v1/`.
- **Decisiones:** resultado exploratorio, no GT humano F5.4 ni mejora general.
- **Bloqueos:** evaluación independiente pendiente.
- **Próximo paso:** comparación `en_cartographic`.

### 2026-11-05 — P3-02

- **Tarea:** cerrar sesión DialogueVPR v3 literal de tres preguntas.
- **Resultado:** run terminal, cuatro rankings exhaustivos y tres claims activos.
- **Evidencia:** `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`.
- **Decisiones:** run congelado; no reabrir ni modificar.
- **Bloqueos:** sin GT F5.4 enlazado.
- **Próximo paso:** evaluación exploratoria separada, ya completada en P3-03.

### 2026-11-21 — DQ-PILOT.41

- **Resultado:** recuperados los comandos históricos de F5.11 y del smoke de
  coexistencia del 4 de noviembre. Mismos ID de imagen, revisión Qwen y
  argumentos de carga que DQ38. La parada por PSI reciente se verificó en la
  traza; el origen de la presión y la finalización sin esa parada no se conocen.
- **Evidencia:** [comparación y fuentes DQ-PILOT.41](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md).
  C1→C2 histórico sin deltas PSI; presión y crecimiento de swap en C2→C3,
  durante la carga posterior del VLM, no de Qwen textual.
- **Bloqueo y siguiente paso:** E0 iterativa sigue bloqueada. Con aprobación,
  validar trazabilidad de fases con un sustituto acotado en CPU. Sin cambios de
  A/B, GPU ni cuarto intento. Pendiente trasladar el contraste a la memoria
  ([seguimiento](../latex-memory/VALIDACION.md)).

### 2026-11-21 — DQ-PILOT.42

- **Resultado:** la swap sigue casi llena; el principal consumidor observable
  es el grupo de usuario `dataai`, con varios procesos antiguos detenidos.
  El inventario no atribuye los pulsos globales de los intentos a esos procesos.
- **Evidencia:** [estado pasivo y comparación histórica](DQ_PILOT42_GB10_HOST_MEMORY.md).
  Sin cargas sintéticas o GPU de cómputo. No se cambió ningún proceso, contenedor,
  política, kernel o swap.
- **Bloqueo y siguiente paso:** E0 sigue bloqueada. Revisar `session-7754.scope`
  con el propietario para comprobar si guarda trabajo antes de considerar algún
  cierre por separado. Sin cuarto intento. Actualizar el seguimiento en la
  [memoria](../latex-memory/VALIDACION.md).

### 2026-11-23 — STOP de DialogueVPR Q1 oficial (r2)

- **Estado:** `BLOCKED`. La autorización estaba en plazo al comprobarla, pero la
  operación `0de6e547-0865-4ccf-847e-78e5a53b7cd6` ya tenía un lanzamiento
  registrado, un terminal `FAILED` y un recibo de liberación de StageLease.
  El worker anterior falló antes de cargar el modelo (`BACKEND_LOAD_FAILED`, sin
  GPU visible): cero cargas, cero generaciones y ninguna pregunta Q1.
- **Evidencia:** `execution/failure.json`, `supervisor-timing.json` y
  `state/<hash>/decision.json` del paquete r2 en `.runtime/dq-integrated-e0/`;
  recibo de liberación en `.runtime/stagelease/`. El cgroup anterior consta como
  retirado. FastAPI devolvió `FAILED` en `DQ_E0`, sin pregunta.
- **Acción y siguiente paso:** no se adquirió un nuevo StageLease ni se volvió a
  lanzar el worker. Revisar humanamente el STOP; no reutilizar r2 ni ejecutar
  otro paquete sin autorización explícita para ese paquete.

### 2026-11-23 — Q1: contraste con Docker F5.11

- **Estado:** diagnóstico de r2 verificado y distinción de terminales probada
  en CPU en el worktree `feature/integrated-app`. El [MVP F5.11](MVP.md#validación-f511)
  solicitaba GPU mediante Docker; Q1 r2 usó systemd en el host. Tenía nodos
  NVIDIA, pero `~@network-io` denegó el socket Unix de UVM (`EPERM`, CUDA 304).
- **Evidencia:** `failure.json` de r2, trazas locales `dq-cuda304-*`, sonda
  archivada `dq-gb10-integrated-*` y registro de experimentos del worktree.
  El bootstrap actual ya pasó esa sonda en aislamiento. Los dos arranques
  siguientes alcanzaron carga CUDA y terminaron por reclaim directo global.
  74 pruebas CPU aprobadas, una omitida. Sin cambios en lanzador, DQ56 o
  StageLease; sin pesos ni nueva ejecución de modelos.
- **Bloqueo y siguiente paso:** coordinar con el responsable de GB10 una
  ventana reservada de CPU, E/S y GPU y revisar la telemetría de los STOP.
  Cualquier nueva Q1 necesita operación, paquete sellado y aprobación propios
  y preflight bajo StageLease. No se inicia desde este diagnóstico.

### 2026-11-23 — VLM independiente H11: paquete de una generación

- En `feature/integrated-app`: adaptador V4 `IMPLEMENTED` y `TESTED` en CPU
  (49 pasadas, una omitida). Caso development H11 con Top-10 CT2L congelado,
  un JPEG Mapillary existente y un claim. Paquete privado sellado y pendiente;
  lease canónico libre al comprobar, sin adquisición ni inferencia.
- **Siguiente paso:** confirmar ventana con el responsable de GB10 y autorizar
  el smoke V4 por separado de Q1. Evidencias y comando en
  `docs/FINAL_VISUAL_V4_H11_ONE_SHOT.md` del worktree operativo. Ni Q1 ni V4
  pueden comenzar desde esta preparación sin sus autorizaciones propias.

### 2026-11-23 — Prioridad operativa: dos inferencias mínimas en GB10

- **Estado:** ambos modelos tienen evidencia de inferencia real histórica;
  las nuevas ejecuciones independientes están `BLOCKED`. No se abrió el set
  sellado ni se ejecutaron modelos, fixtures o campañas. [Observación de host,
  resultados históricos y paquetes existentes](EXPERIMENTS.md#2026-11-23--validación-mínima-en-gb10-sin-lanzamiento-nuevo).
- **Integración:** `origin/main` (`f0666a0`, PR #4) ya implementa el circuito
  supervisado CPU en FastAPI y MapLibre: descripción e interpretación por
  respuesta, ranking/reserva CT2L, Top-50 posterior al diálogo para el VLM y
  Top-10 final con fallback. El recorrido vivo completo no está validado. No
  se rehízo la integración ni se modificó el supervisor externo.
- **Siguiente paso, no iniciado:** reservar una ventana exclusiva y aprobar el
  plan V4 H11 (incluido el uso local de la foto) y la operación aislada DQ58 por
  separado. Si el sello DQ58 vence, no reutilizarlo. Ejecutar V4 primero y
  DQ-Pilot después del cierre acreditado, con las guardas existentes. Para el
  recorrido real en FastAPI se requiere además una Q1 nueva, ligada a un
  ranking vivo y panel revisado, no el replay H27 ni una operación consumida.

### 2026-11-23 — Prioridad actual: completar una sola sesión real

- **Estado:** conservar E0 real (Qwen, CT2L, reserva Top-20 y panel Mapillary
  admitido y revisado). La sesión quedó `FAILED` en Q1. No hay respuesta
  humana, ranking posterior ni Top-10 visual. El bucle completo sigue
  comprobado solo con fixtures. [Mediciones y evidencias](EXPERIMENTS.md#2026-11-23--sesión-integral-gb10-recuperación-de-e0-y-estado-operativo).
- **Bloqueo:** el usuario autoriza las inferencias del flujo, pero no consta
  ventana exclusiva del host ni autorización operativa para una Q1 nueva.
  La reemisión administrativa debe acreditar el cierre anterior y retener el
  ranking/panel aprobados. El sello nuevo y la autorización del operador
  deben vincular hashes de plan y operación y caducar dentro de la ventana.
- **Siguiente paso, no iniciado:** solicitar la ventana y el visto bueno para
  la reemisión. Reanudar desde Q1, sin repetir E0 ni los smokes aislados.
  Tras cada respuesta humana, usar solo las operaciones autorizadas; sellar
  el VLM sobre el Top-50 final real y verificar su Top-10 en FastAPI y MapLibre.
  No se crearon paquetes ni se tocaron DQ56, StageLease o las guardas.

### 2026-11-23 — Autorización directa y parada técnica de Q1

- **Administración:** la autorización directa del propietario permitió una
  operación sellada de un solo uso. No se identificó una política externa
  que exigiera reservar una ventana. DQ56 y StageLease no se modificaron.
- **Estado:** el preflight oficial pasó y el worker inició la carga, pero DQ56
  detuvo Q1 por reclaim directo global. Cierre y liberación acreditados;
  FastAPI quedó `FAILED` en `DQ_E0`, sin pregunta. E0, ranking y panel se
  conservaron. [Evidencia y métricas](EXPERIMENTS.md#2026-11-23--q1-real-reemitida-por-autorización-directa-stopped_memory).
- **Siguiente paso, no iniciado:** no reintentar automáticamente. El disparador
  observado es el reclaim directo global; no se ha identificado su origen.
  No hubo diálogo ni reranking visual. Si el diálogo llega a completarse,
  derivar el Top-50 del ranking exhaustivo de su última ronda, si está
  disponible, sin recalcular candidatos ni alterar la reserva Top-20 de DQ.

### 2026-11-23 — Diagnóstico focalizado: reclaim global sin atribución

- **Evidencia:** replay CPU confirma que el único disparador fue el delta
  global. Control de 55 s sin actividad de reclaim ni PSI. La serie de Q1
  no midió PSI ni reclaim del cgroup; no prueba presión atribuible al worker
  ni seguridad de continuar. [Mediciones](EXPERIMENTS.md#2026-11-23--diagnóstico-focalizado-del-stop-de-q1).
- **Propuesta, no aplicada:** instrumentar PSI, reclaim y eventos del cgroup
  y PSI acumulado del host; ensayar en CPU una política que conserve las
  paradas inmediatas y trate un pulso global aislado como aviso solo si la
  telemetría local está sana y completa. Parar ante persistencia o presión
  corroborada. Sin cambios de umbrales, política o StageLease.
- **Bloqueo y siguiente paso:** el reemisor debe validar también el postflight
  original cuando este ya acredita la liberación tras un STOP. Probar esa
  rama sin alterar los recibos y pedir aprobación explícita antes de tocar
  la política. Solo después reemitir y sellar Q1 con las mismas entradas E0,
  sin recalcular el ranking. No se inició una nueva ejecución.

### 2026-11-23 — DQ56 v2 y Q1 real: `STOPPED_MEMORY` por PSI acumulado

- **Implementado y probado en CPU:** telemetría host/cgroup verificable,
  aviso provisional por un pulso global aislado y reemisión compatible con
  el postflight original válido. 33 pruebas dirigidas. [Decisión](DECISIONS.md#dq56--tratamiento-del-reclaim-global-durante-la-carga-de-q1).
- **Resultado:** preflight conforme y carga real hasta 102/729; la nueva
  guarda detuvo al observar +15 µs de PSI global acumulado, sin reclaim ni
  presión local observada. Cgroup retirado, StageLease libre con recibo y
  FastAPI en `DQ_E0` fallido; no hubo Q1. [Evidencia](EXPERIMENTS.md#2026-11-23--q1-con-telemetría-dq56-v2-parada-por-psi-global).
- **Siguiente paso, no iniciado:** revisar específicamente el pulso PSI del
  host con la serie ligada al recibo; no reintentar ni reajustar la guarda
  sin nueva autorización. Mantener los artefactos E0. Cuando haya Q1 válida,
  esperar respuesta humana antes de continuar DialogueVPR.

### 2026-11-23 — DQ56 v3: paso del aviso aislado, Q1 aún bloqueada

- **Implementado y probado:** PSI global breve de hasta 100 µs sin
  corroboración puede optar al aviso único ya compartido con reclaim; 25
  pruebas CPU y replay de v2. Los límites de RAM/PSI `avg10` se mantienen.
- **Evidencia real:** se confirmó un pulso de +9 µs sin parar la carga; un
  segundo pulso de 7,397 ms `some` la detuvo en 132/729. El postflight inicial
  alcanzó 0,14 % y la reconciliación oficial liberó StageLease. Sin pregunta.
  [Mediciones y artefactos](EXPERIMENTS.md#2026-11-23--dq56-v3-aviso-psi-confirmado-y-stop-posterior).
- **Siguiente paso, no iniciado:** investigar el episodio global de presión
  con la traza preservada, sin ampliar el margen ni relanzar automáticamente.
  Conservar E0, ranking y panel para la futura Q1.

### 2026-11-23 — DQ-Pilot: carga secuencial comprobada en CPU

- **Implementado:** DQ17 materializa los pesos de sesiones vivas de forma
  secuencial en el worktree operativo; DQ56 v3 y StageLease quedan intactos.
  Tres pruebas CPU con pesos sintéticos confirman tensor/dtype idénticos y
  ausencia de futuros. La traza no atribuye el pulso global a un proceso.
- **Pendiente:** no hay Q1 ni medición GB10 del cambio. Solo tras autorización
  directa nueva, reemitir una operación con E0, ranking y panel intactos y
  sellar el loader nuevo. [Evidencia y procedimiento](DQ56_Q1_SEQUENTIAL_LOAD.md).

### 2026-11-23 — Q1 secuencial probada en GB10, sin completar la carga

- **`TESTED` en GB10, Q1 `BLOCKED`:** un lanzamiento autorizado llegó a
  148/729 tensores en `from_pretrained`. DQ56 v3 detuvo la carga por PSI
  global junto con reclaim directo; no hubo generación ni pregunta. No se
  modificaron DQ56 ni StageLease, ni se recalcularon E0 o CrossText2Loc.
- **Evidencia y cierre:** operación `bb4c7e0d-f3ed-4641-b696-d4f46e8db1dd`;
  trazas, postflight y recibo de reconciliación conservados. StageLease libre;
  FastAPI acreditó el STOP y mantuvo el ranking. [Registro del experimento](EXPERIMENTS.md#2026-11-23--q1-secuencial-en-gb10-stop-durante-la-carga).
- **Siguiente paso, no iniciado:** analizar la presión global a partir de
  la traza conservada, sin cambiar umbrales ni relanzar. Una nueva ejecución
  requiere autorización expresa. Solo tras admitir Q1 válida se mostrará
  en la interfaz y se esperará respuesta humana antes de interpretar de nuevo,
  actualizar el ranking y considerar Q2.

### 2026-11-23 — Ruta directa para Q1: no apta para lanzar

- **Q1 `BLOCKED`:** no se encontró un mandato externo de DQ56 en la
  configuración local consultada. Falta una ruta independiente validada
  que conserve el aislamiento, las guardas de presión y la evidencia de
  cierre exigida para publicar en FastAPI. Una ventana en reposo de 20 s
  sin presión nueva no valida el comportamiento durante `from_pretrained`.
  [Evidencia y alcance](EXPERIMENTS.md#2026-11-23--viabilidad-de-una-ruta-directa-para-q1).
- **Estado y siguiente paso:** StageLease libre; sin reemisión, carga ni
  Q1. Preparar y validar en CPU la omisión de la reserva anticipada del
  allocator como único cambio de carga, sin tocar guardas. No se inició
  esa variante ni se autoriza con esta revisión otro uso de GPU.

### 2026-11-23 — Warmup verificado; Q1 sigue bloqueada

- **Q1 `BLOCKED`:** Transformers 5.9.0 reserva antes de materializar los
  pesos con el mapa `cuda:0`. No ofrece un control soportado que omita solo
  esa reserva. Tres pruebas CPU del loader existente y una comprobación del
  helper sin CUDA superadas. [Resultados](EXPERIMENTS.md#2026-11-23--auditoría-del-warmup-de-dq-pilot-sin-lanzamiento).
- **Estado y siguiente paso:** sin parche, reemisión ni lanzamiento;
  StageLease libre y E0, ranking y panel intactos. Verificar si hay soporte
  upstream para omitir solo el warmup con colocación directa antes de probar
  una versión fijada. No se vuelve a la ruta directa ni se cambia DQ56.

### 2026-11-23 — DQ-Pilot CPU→CUDA: 729 pesos en CPU, Q1 bloqueada

- **`TESTED` en GB10; Q1 `BLOCKED`:** carga secuencial completa y mapeada
  en CPU, seguida de STOP DQ56 por PSI global durante la transferencia CUDA.
  La transferencia no terminó y no se generó Q1. No se alteraron DQ56 ni
  StageLease. [Pruebas, trazas y cierre](EXPERIMENTS.md#2026-11-23--q1-de-cpu-a-cuda-carga-cpu-completa-stop-en-transferencia).
- **Cierre:** StageLease libre por el postflight original; FastAPI admitió el
  fallo y conservó ranking, E0 y panel. Sin reintentos ni casos nuevos.
- **Siguiente paso, no iniciado:** analizar la presión global coincidente con
  la transferencia, sin atribuirla al worker ni cambiar guardas. No se
  autoriza otro intento por este resultado. Cuando se obtenga Q1 válida,
  esperar una respuesta humana antes de recalcular interpretación y ranking.

### 2026-11-23 — DQ56 v4 validada en CPU; Q1 vuelve a parar en transferencia

- **`TESTED`:** 46 pruebas CPU con el aviso acotado de PSI global y las
  guardas críticas intactas. En la única prueba GB10 se verificaron los
  729 pesos en CPU; la transferencia se detuvo por `pswpout` global y
  coincidió con un pulso superior al límite del aviso. Q1 sigue `BLOCKED`.
- **Cierre:** StageLease libre con recibo; FastAPI admitió `STOPPED_MEMORY`
  sin perder las entradas anteriores. [Trazas y métricas](EXPERIMENTS.md#2026-11-23--dq56-v4-stop-por-swap-durante-la-transferencia).
- **Siguiente paso, no iniciado:** investigar la señal global durante la
  transferencia sin relajar swap, PSI ni otras guardas; no relanzar sin
  autorización. Si hay Q1 válida, esperar respuesta humana antes de Q2.

### 2026-11-23 — Lanzador diagnóstico Q1 preparado; autorización pendiente

- **Preparación `TESTED`; Q1 `BLOCKED`:** ruta histórica H27 acreditada,
  no reutilizable como ejecución literal. Diagnóstico separado con 22
  pruebas CPU y preflight oficial GB10 conformes. Plan sellado con E0,
  ranking y panel originales. [Plan, comando y riesgos](DQ_Q1_DIAGNOSTIC.md).
- **Estado y siguiente paso:** StageLease libre, ninguna autorización
  materializada y ninguna inferencia nueva. Esperar aprobación explícita
  del propietario para una sola ejecución; no relanzar ante STOP. Si Q1
  es válida, presentarla y esperar una respuesta humana antes de Q2.

### 2026-11-23 — Diagnóstico Q1 cerrado; transferencia no completada

- **Ejecución `TESTED`; Q1 `BLOCKED`:** único intento autorizado y
  consumido. 729/729 pesos BF16 verificados en CPU. La transferencia
  se detuvo por un segundo pulso de PSI global. No hubo generación.
  [Resultado y evidencia](DQ_Q1_DIAGNOSTIC.md#resultado-de-la-única-ejecución-autorizada-23-de-noviembre-de-2026).
- **Estado y siguiente paso:** worker cerrado, cgroup retirado, StageLease
  libre y fallo aplicado en FastAPI. E0, ranking y panel conservados.
  No hay respuesta humana pendiente. No iniciar otra operación ni cambiar
  guardas con esta autorización; cualquier continuación requiere decisión nueva.

### 2026-11-23 — Propuesta de carga directa con las guardas intactas

- **Q1 `BLOCKED`:** dos pulsos globales separados por 84,28 s interrumpieron
  la transferencia al agotar el aviso único; no hay atribución a una copia
  CUDA concreta. [Contraste con H27 y plan](DQ_Q1_DIAGNOSTIC.md#lectura-focalizada-y-alternativa-propuesta).
- **Siguiente paso, no iniciado:** aprobar preparar la selección de carga
  directa en el worker, validarla en CPU y sellar un plan nuevo antes de
  pedir autorización para una sola ejecución. Sin cambios en guardas,
  StageLease, identificación de sesión ni datos; no se lanzó inferencia.

### 2026-11-23 — Carga directa H27 preparada y sellada

- **Preparación `TESTED`; Q1 `BLOCKED`:** `h27_direct_cuda` seleccionado por
  contrato, nueve pruebas CPU y preflight GB10 conformes. E0, CT2L y panel
  preservados. No se cargó el modelo. [Plan y comando](DQ_Q1_DIAGNOSTIC.md#carga-directa-h27-sellada-para-q1--sin-autorización-de-ejecución).
- **Siguiente paso, no iniciado:** esperar aprobación explícita para
  el ID y hash sellados, repetir preflight y ejecutar una sola vez.
  StageLease libre; no relanzar ni cambiar las guardas ante STOP.

### 2026-11-23 — Última Q1 directa probada y cerrada sin pregunta

- **Ejecución `TESTED`; Q1 `BLOCKED`:** la carga directa H27 no pasó de
  206/729 tensores; STOP por PSI con reclaim directo global antes de
  generación. [Cierre y métricas](DQ_Q1_DIAGNOSTIC.md#resultado-de-la-única-q1-con-carga-directa-h27).
- **Estado y siguiente paso:** autorización consumida, StageLease libre
  tras reconciliación y fallo aplicado en FastAPI. E0, ranking y panel
  intactos. No iniciar otra estrategia ni tocar guardas. Reportar en el
  TFG que H27 fue histórico y esta sesión sigue sin validar DialogueVPR.

### 2026-11-23 — Cierre técnico del bloqueo de DQ-Pilot en GB10

- **Q1 `BLOCKED`:** [tres rutas y cinco trazas contrastadas](DQ_Q1_GB10_TECHNICAL_CLOSURE.md).
  Sin atribución de la presión global ni corrección de bajo riesgo
  respaldada. No procede otra ejecución. H27 queda como evidencia histórica
  de una generación, no como validación del diálogo en esta sesión.
- **Evidencia y siguiente paso:** limitación incorporada al capítulo 6.
  Mantener E0, CT2L, panel y recibos; congelar la cobertura de evaluación
  con artefactos existentes, sin imputar métricas de diálogo a Q1 ausente.
  La tarea de evaluación no se inició; no se abrió otro caso.

### 2026-11-23 — P3-CPU-Q1: preparación íntegramente CPU

- **Resultado:** el propietario priorizó CPU aunque la generación sea lenta.
  Checkpoint oficial íntegro; 3 generaciones multimodales sintéticas BF16/SDPA
  en una sola instancia con KV CPU. No hubo generación oficial.
- **Evidencia:** [sonda, memoria, integración y plan](DQ_CPU_RESIDENT.md).
  FastAPI/MapLibre asíncrono y supervisión probados localmente; SSE nuevo aún
  no desplegado. Q1 conserva el cierre DQ53; falta el contrato para publicar
  mientras el worker queda aparcado entre rondas sin falsear StageLease.
- **Estado:** una reemisión sin carga ni autorización, 90,83 GiB mínimos en
  reposo y StageLease libre; E0, ranking y panel sin recomputar. Sin cambios
  en DQ56, swap/kernel ni apertura H38–H61.
- **Siguiente paso, no iniciado:** autorización explícita para una sola Q1
  oficial CPU del plan sellado; ninguna inferencia automática o posterior.

### 2026-11-23 — P3-CPU-Q1: primera generación oficial en CPU

- **Resultado:** 729/729 tensores en CPU BF16/SDPA y una Q1 nativa en español;
  carga 3,400 s, generación 502,862 s. Cero reintentos y sin CUDA.
- **Evidencia:** [métricas, hashes y artefactos](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado).
  Postflight acreditado, cgroup retirado y StageLease liberado. E0, ranking y
  panel conservados. FastAPI/SSE: `QUESTION_E0`, `waiting_review`.
- **Bloqueo y siguiente paso:** revisión perceptual humana. El flujo real
  exige también traducción supervisada y aceptación humana antes de habilitar
  respuesta, aunque la salida nativa sea ES. No se inició ninguna etapa
  posterior. No acredita mejora geográfica; H38–H61 permanece sellado.

### 2026-11-23 — P3-CPU-Q1: revisión técnica y vista activa

- **Resultado:** Q1 ambigua por orientación y solapamiento parcial con la
  descripción. No hay evidencia de capacidad discriminativa ni decisión humana.
- **Evidencia:** [revisión, contrato y enlace local](DQ_CPU_RESIDENT.md#revisión-perceptual-técnica-y-acceso-en-maplibre).
  Chromium verificó pregunta, cuatro fotos, controles de revisión y diez
  candidatos sobre la sesión real, sin escrituras. SSE y cinco pruebas frontend
  verificados. Sin nuevas inferencias ni respuestas.
- **Siguiente paso:** decisión perceptual humana. Si se acepta, resolver el
  requisito de origen lingüístico antes de habilitar respuesta. No iniciar E1,
  Q2 ni abrir H38–H61.

### 2026-11-23 — P3-CPU-Q1: aceptación funcional e identidad nativa ES

- **Resultado:** aprobación funcional del propietario persistida y separada
  de la valoración técnica ambigua. Borrador `native_es_verified` con texto
  y hash iguales al original; servicio en espera de confirmación lingüística.
- **Evidencia:** [snapshot, contrato y vista activa](DQ_CPU_RESIDENT.md#aceptación-funcional-registrada-e-identidad-es-activa).
  Chromium verificó el botón en la sesión real sin pulsarlo. Sin respuesta
  o inferencia nueva; se preservaron E0, ranking y panel.
- **Siguiente paso:** el usuario confirma el idioma y responde. El backend
  guardará el literal y preparará la interpretación E1 sin lanzar el worker;
  E1 y el resto de operaciones requieren sus autorizaciones propias.

### 2026-11-23 — P3-CPU-E1: respuesta humana y plan Qwen sellado

- **Resultado:** FastAPI y el registro persistente enlazan la respuesta humana
  con la Q1 oficial; solo hay ranking E0. No se usó GT.
- **Evidencia:** [linaje, paquete y preflight](DQ_CPU_RESIDENT.md#respuesta-q1-verificada-y-e1-pendiente-de-autorización).
  Preflight Qwen `PASS` y recursos CT2L auditados. E0 conserva ranking,
  reserva y cuatro fotos servidas con los hashes originales. Sin inferencias.
- **Bloqueo y siguiente paso:** autorización explícita para una ejecución del
  plan Qwen E1. CT2L debe ligarse al resultado real, sellarse y autorizarse
  aparte. Comparación y verificación visual de E1, y preparación de Q2, pendientes.

### 2026-11-23 — P3-CPU-E1: interpretación real admitida

- **Resultado:** una inferencia autorizada Qwen3-8B CPU BF16, `SUCCEEDED`, con
  cierre y StageLease verificados. FastAPI persistió la interpretación y el
  proxy de MapLibre devuelve `CT2L_E1` pendiente, sin cambios en el ranking E0.
- **Evidencia:** [métricas, hashes y plan CT2L](DQ_CPU_RESIDENT.md#interpretación-qwen-e1-completada-y-ct2l-pendiente),
  [registro experimental](EXPERIMENTS.md#2026-11-23--interpretación-qwen-e1-real-tras-respuesta-humana).
- **Bloqueo y siguiente paso:** preflight CT2L preliminar `PASS`; solo falta
  autorización independiente y revalidación inmediatamente antes de ejecutar.
  Sin CT2L E1, comparación, Q2 ni uso de GT.

### 2026-11-23 — P3-CPU-E1: ranking real y contexto Q2

- **Resultado:** una recuperación CT2L real publicada con 253 candidatos y
  reserva Top-20. E0 conservado. 5/10 candidatos en común y 354,13 m entre
  centros Top-1; no son métricas de precisión.
- **Evidencia:** [ranking, comparación, recursos y panel](DQ_CPU_RESIDENT.md#ranking-ct2l-e1-publicado-y-panel-q2-en-revisión),
  [registro experimental](EXPERIMENTS.md#2026-11-23--cross-text2loc-e1-real-y-publicación-del-ranking).
- **Siguiente paso:** revisión humana del panel E1. No existe plan autorizable
  ni nueva pregunta; el lanzador CPU de Q1 aún restringe su alcance a E0.

### 2026-11-23 — P3-CPU-Q2: aprobación E1 y preparación one-shot

- **Resultado:** aprobación explícita del propietario persistida vía FastAPI;
  cuatro fotos comprobadas, ranking y reserva E1 y E0 intactos. El frontend
  muestra la validación de la declaración dentro del modal; Firefox comprobó
  el POST con fixture y la sesión real en lectura.
- **Evidencia:** [recibo, hashes del plan y preflight](DQ_CPU_RESIDENT.md#panel-e1-aceptado-y-plan-q2-sellado-sin-inferencia).
  `PASS_NO_INFERENCE`, sin pesos cargados ni Q2. FastAPI en `DQ_SUPERVISED_PENDING`.
- **Siguiente paso:** esperar autorización independiente para esta única
  operación Q2. Sin GT, Qwen/CT2L adicionales, VLM ni cambios de swap.

### 2026-11-24 — P3-CPU-Q2: revalidación sin inferencia

- **Estado:** FastAPI confirma `pending` / `DQ_SUPERVISED_PENDING` / `DQ_E1`.
  Q1 oficial en CPU y respuesta humana conservadas, Qwen y CT2L E1 completados,
  ranking de 253 candidatos, reserva Top-20 y panel E1 aprobado. Los 23 archivos
  sellados coinciden con `SHA256SUMS`. `r2` era un intento Q1/E0 fallido de la
  misma sesión, no la operación Q1 exitosa ni el plan Q2.
- **Evidencia:** `preflight.cpu.recheck-20261124T075957Z.log` junto al paquete Q2
  sellado: `PASS_NO_INFERENCE` a las 08:00:06 UTC, 97.682.014.208 B de RAM
  disponible mínima, límite de cgroup de 32 GiB, PSI `avg10` 0,00 % y sin deltas
  bloqueantes. Pasó `--validate-only`; sin cargas ni generación, sin unidad de
  inferencia y sin adquirir StageLease de ejecución.
- **Bloqueo y siguiente paso:** FastAPI conserva `eae2a510-9e87-4839-a61a-8df0330c744d`
  como operación Q2. No tiene autorización previa ni caducidad propia: `expires_at`
  pertenece a la autorización externa. No se emite otro UUID ni se modifica el
  plan sellado. Solicitar autorización explícita antes de Q2; no avanzar a Q3.

### 2026-11-24 — P3-CPU-Q2: intento autorizado detenido por PSI

- **Resultado:** `STOPPED_MEMORY` durante `GENERATE_STARTED` por un segundo
  pulso de PSI global. No hay pregunta ni hash de salida. El postflight inicial
  retuvo StageLease; tras retirar el cgroup vacío de la operación, la
  reconciliación acreditó el cierre y liberó StageLease.
- **Evidencia:** [métricas, terminal y recibos](EXPERIMENTS.md#2026-11-24--q2-oficial-en-cpu-stop-durante-la-generación).
  FastAPI admitió el STOP; conserva Q1 y ambos rankings. El proxy de MapLibre
  devuelve el mismo estado `FAILED` / `DQ_E1`, sin pregunta respondible.
- **Bloqueo y siguiente paso:** autorización consumida y sesión detenida en E1.
  Revisión humana del STOP antes de plantear una nueva operación. Sin reintento,
  E2, Q3, VLM ni modificación de guardas o swap.

### 2026-11-24 — P3-CPU-Q2: diagnóstico y propuesta offline

- **Resultado:** DQ56 v4 retiene el primer aviso global durante la operación;
  el siguiente pulso aislado detuvo Q2 pese a la confirmación intermedia. No
  se duplicaron `some`/`full` ni se atribuyó la presión al worker.
- **Evidencia:** [diagnóstico y reemisión propuesta](DQ_Q2_PSI_RECOVERY.md),
  21 casos de replay/sintéticos y 70 pruebas existentes sin inferencias.
- **Bloqueo y siguiente paso:** no hay reemisión administrativa E1 disponible.
  Revisar la propuesta y autorizar por separado la implementación y la
  transición real. Sin cambios en la política operativa ni en la sesión.

### 2026-11-24 — P3-CPU-Q2: guarda CPU y reemisión E1 verificadas

- **Resultado:** guarda CPU implementada, CUDA v4 intacta, 141 pruebas y
  replay dirigido sin inferencias. Reemisión oficial E1 aplicada una sola vez.
- **Evidencia:** [UUID, SHA-256, conservación y preflight](DQ_Q2_PSI_RECOVERY.md#implementación-y-paquete-reemitido).
  Conservados Q1, respuesta humana, Qwen E1, rankings, panel y fallo previo.
  FastAPI pendiente en `DQ_E1`; StageLease libre.
- **Bloqueo y siguiente paso:** falta autorización de generación para el
  nuevo UUID. Alternativa de tres preguntas iniciales reservada para estudio,
  sin implementación, inferencia ni acceso a GT.

### 2026-11-24 — P3-CPU-Q2: salida nativa rechazada por formato

- **Resultado:** la guarda CPU toleró cinco microintervalos y el modelo llegó
  a EOS. El validador rechazó el bloque de pregunta por dos signos `?`.
  No se publicó ni se tradujo ninguna pregunta.
- **Evidencia:** [métricas, fallo y recibos](EXPERIMENTS.md#2026-11-24--q2-reemitida-generación-completa-y-rechazo-de-formato).
  FastAPI consumió `FAILED`; Q1 y E0/E1 intactos, cgroup retirado y lease libre.
- **Bloqueo y siguiente paso:** autorización consumida. Revisión humana del
  rechazo de formato, distinto del STOP de estabilidad anterior. Sin reintento.

### 2026-11-24 — P3-CPU-Q2: candidato de recuperación literal verificado

- **Resultado:** hash de la salida completa y cadena de recibos comprobados.
  Q1 pasa; Q2 íntegra falla por dos interrogativas en el mismo bloque. La
  primera es autónoma, extraíble por bytes sin modificar, y pasa la prueba
  formal aislada; la segunda depende del referente de la primera.
- **Evidencia:** [diagnóstico offline y procedimiento propuesto](DQ_Q2_PSI_RECOVERY.md#diagnóstico-del-rechazo-de-formato-y-recuperación-literal-propuesta).
- **Bloqueo y siguiente paso:** autorización humana del fragmento y de la
  transición administrativa. FastAPI sigue `FAILED / DQ_E1`; no hubo cambios
  de sesión, publicación, inferencia ni reintento.

### 2026-11-24 — P3-CPU-Q2: recuperación literal aplicada

- **Resultado:** registro administrativo y evento 61, sin reclasificar la
  salida original. FastAPI y MapLibre muestran exclusivamente el fragmento
  aprobado, pendiente de revisión perceptual.
- **Evidencia:** [hashes y verificación de publicación](DQ_Q2_PSI_RECOVERY.md#recuperación-literal-aplicada-y-publicada).
  96 archivos de ambos intentos verificados sin cambios; no hay respuesta ni E2.
- **Siguiente paso:** revisión perceptual y respuesta humana desde el frontend.
  Las [variantes A/B/C](DIALOGUEVPR_OPTIMIZATION_PLAN.md) quedan para después de E3.

## Checklist de cierre global

- [x] CT2L y galerías Madrid cerrados técnicamente.
- [x] Qwen3-8B y `en_cartographic` implementados y probados en development.
- [x] Piloto DialogueVPR literal completado y evaluado exploratoriamente.
- [x] VLM implementado y evaluado en development.
- [ ] Comparación DialogueVPR `en_cartographic` ejecutada y congelada.
- [ ] Matriz de ablaciones final congelada.
- [ ] Dataset independiente elegible.
- [ ] Evaluación one-shot completada.
- [ ] Reproducibilidad final auditada.
- [ ] Memoria LaTeX completa y compilada limpiamente.
- [ ] Normativa y expediente administrativo verificados.
- [ ] Entrega, presentación y defensa preparadas.


## 2026-11-24 — Q2 asistida y E2 bloqueado en CT2L

Aprobación explícita y respuesta IA persistidas por FastAPI; formulario recuperable
sin fragmento corregido. Qwen E2 SUCCEEDED (52,412 s); CT2L E2 STOPPED_MEMORY
(23,542 s), sin ranking. Cierre reconciliado, StageLease liberado, E0/E1 intactos.
[Informe, comparación, procedencia y evidencias](DQ_E2_FUNCTIONAL_VALIDATION.md).
Siguiente paso bloqueado: nueva operación CT2L E2 y autorización independiente
tras revisar el STOP; Q3 no tiene UUID/plan y no se ha generado. No repetir Qwen.


## 2026-11-24 — Recuperación administrativa CT2L E2

Única reemisión autorizada: preflight conforme y segundo STOP de memoria,
sin ranking ni Q3. Cierre reconciliado, StageLease libre y terminal admitido
por FastAPI. [Diagnóstico y recibos](DQ_E2_FUNCTIONAL_VALIDATION.md#reemisión-autorizada-de-ct2l-e2).


## 2026-11-24 — CT2L E2 instrumentado, pendiente de autorización

Instrumentación validada offline y preflight real sin inferencia conforme.
[Diagnóstico, UUID, SHA-256 y siguiente paso](DQ_E2_FUNCTIONAL_VALIDATION.md#instrumentación-ct2l-y-preflight-sin-inferencia).


## 2026-11-24 — STOP instrumentado de CT2L E2

STOP por reclaim directo global durante la carga CLIP en CPU. Cierre
reconciliado y recibo admitido. E2 sin ranking y Q3 pendiente.
[Traza y propuesta para revisión](DQ_E2_FUNCTIONAL_VALIDATION.md#resultado-de-la-única-ejecución-instrumentada).


## 2026-11-24 — Guarda de reclaim CT2L validada offline

Replay reproducido y nuevo plan con preflight sin inferencia conforme.
[Política, plan y autorización pendiente](DQ_E2_FUNCTIONAL_VALIDATION.md#política-acotada-de-reclaim-para-ct2l).


## 2026-11-24 — CT2L E2 detenido con la guarda revisada

La primera muestra con reclaim superó los límites durante la carga CLIP
en CPU, con PSI global y local por encima de umbral. Cierre reconciliado
y StageLease libre. [Mediciones y siguiente paso](DQ_E2_FUNCTIONAL_VALIDATION.md#ejecución-única-con-la-guarda-ct2l-revisada).


## 2026-11-24 — Carga CT2L directa preparada para validar

Checkpoint completo verificado y fixture equivalente. Plan de validación
aislado y preflight sin inferencia conforme. [Datos y autorización](DQ_E2_FUNCTIONAL_VALIDATION.md#carga-directa-del-checkpoint-ct2l).


## 2026-11-24 — Carga directa CT2L validada en GB10

253 cosenos y posiciones idénticos a E1, cierre conforme y nuevo E2
preparado sin inferencia. [Mediciones y plan](DQ_E2_FUNCTIONAL_VALIDATION.md#validación-gb10-superada-y-plan-e2-con-carga-directa).


## 2026-11-24 — Ranking CT2L E2 y panel visual Q3

E2 publicado con carga directa validada, 253 candidatos y reserva Top-20.
Panel E2 verificado y pendiente de revisión humana para emitir Q3.
[Ranking, comparación y panel](DQ_E2_RANKING_AND_Q3.md).


## 2026-11-24 — Q3 sellada sin inferencia

Panel E2 autorizado administrativamente para uso funcional. Q3 CPU BF16/SDPA
lista con preflight conforme, pendiente autorización de generación.
[Identificadores y evidencias](DQ_E2_RANKING_AND_Q3.md#autorización-administrativa-y-plan-cpu-de-q3).


## 2026-11-24 — Q3 generada y rechazada por referencia interna

Salida nativa preservada, cierre acreditado y E0/E1/E2 íntegros. FastAPI
no publicó Q3. [Texto, mediciones y bloqueo de E3](DQ_E2_RANKING_AND_Q3.md#generación-q3-y-rechazo-por-referencia-interna).


## 2026-11-24 — Q3 administrativa y Qwen E3 preparado

Reformulación aprobada y respuesta IA persistidas en FastAPI; E0/E1/E2
conservados. [Qwen E3 pendiente de autorización](DQ_E2_RANKING_AND_Q3.md#q3-reformulada-y-qwen-e3-pendiente).


## 2026-11-24 — Qwen E3 persistido y CT2L E3 sellado

Interpretación CPU admitida, cierre acreditado, carga directa y preflight
sin inferencia conformes. [Métricas y plan](DQ_E2_RANKING_AND_Q3.md#qwen-e3-completado-y-ct2l-e3-pendiente).


## 2026-11-24 — Piloto funcional DialogueVPR cerrado en E3

CT2L E3 publicado y sesión completada mediante FastAPI. Firefox verificó
las cuatro etapas en vista local 2D. [Cierre y métricas](DQ_E3_FUNCTIONAL_CLOSURE.md).
[Plan B y experimento inicial](DIALOGUEVPR_OPTIMIZATION_PLAN.md#diseño-de-optimización-tras-el-primer-cierre-e0e3), sin ejecución.


## 2026-11-24 — DialogueVPR Flexible validado offline

Contrato de tres rondas probado con Q2 literal y dobles del controlador hasta
E3. Auditoría de tokens y paneles concluida. Se preparó
`FLEX-CPU-CONCISE-01` con tres pares sellados como borrador.
Pendientes preflight específico y aprobación de ejecución.
[Informe y próximos criterios](DQ_FLEXIBLE_OFFLINE.md).


## 2026-11-24 — FLEX-CPU-CONCISE-01 listo para autorización

Tres planes aislados sellados y preflights CPU conformes con cero inferencias.
La primera ejecución propuesta es E1, pareada con Q2. Queda pendiente la
autorización específica. [Planes y condiciones](DQ_FLEX_CPU_CONCISE_01.md).


## 2026-11-24 — E1 conciso ejecutado y panel Top-10 medido offline

E1 cerró con liberación acreditada y ahorro de generación del 65,79 %.
La revisión ciega quedó preparada. Top-10 E1 tiene 39 JPEG distintos
cribados y seis presentaciones medidas con el processor oficial.
[Resultado, artefactos y próximos criterios](DQ_FLEX_E1_MULTIVISUAL.md).


## 2026-11-24 — Calificación GB10 y perfiles visuales preparados offline

Preflight de host, processor y formas meta conforme. G0 de compatibilidad
CUDA propuesto con autorización separada. Los cinco perfiles E1
reprodujeron los conteos visuales y conservaron los 39 JPEG únicos.
[Expediente técnico](DQ_GB10_QUALIFICATION_E1.md).


## 2026-11-24 — Worker G0 listo para autorización

Sonda sintética dedicada integrada con supervisor, DQ56 y StageLease.
Preflight real sin CUDA conforme y protocolo probado offline. G1–G4
quedan condicionados al resultado de G0.
[Plan ejecutable y trazabilidad](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutable-pendiente-de-autorización).


## 2026-11-24 — G0 GPU completada y carga G1 preparada

CUDA BF16/SDPA verificada con la sonda sintética. DQ56 conforme y cgroup
retirado. G1 sellada con preflight sin CUDA, pendiente de aprobación.
[Recibos y plan](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutada-y-g1-preparada).


## 2026-11-24 — G1 detenida durante transferencia CUDA

El primer shard se verificó y la carga se detuvo tras el hito 32
por PSI global. Tras reconciliar se acreditó la retirada del cgroup
y se liberó StageLease. G2–G4 quedan condicionadas a una carga estable.
[Resultado, telemetría y límites](DQ_GB10_QUALIFICATION_E1.md#g1-detenida-por-dq56).


## 2026-11-24 — G1 pinned preparada tras STOP de PSI

Se reconstruyeron los tamaños y acumulados del shard inicial y se
reprodujo el STOP de DQ56 offline. Preparada una única operación
instrumentada con un búfer pinned reutilizable. Preflight sin CUDA
conforme. [Diagnóstico y plan](DQ_G1_PINNED_DIAGNOSIS.md).


## 2026-11-24 — G1 pinned detenida al comienzo del tercer shard

590 tensores y 1.727 bloques confirmados. STOP por presión de cgroup
con PSI local. Cgroup retirado y StageLease libre. G2–G4 esperan carga
estable. [Resultado y recibos](DQ_G1_PINNED_DIAGNOSIS.md#resultado-del-intento-autorizado-g1-pinned-v2).


## 2026-11-24 — G1 pinned v3 sellada

SHA de los cuatro shards antes de CUDA y reutilización de descriptores
protegidos con read leases. Preflight sin CUDA conforme. Una sola
carga pendiente de autorización.
[Plan v3 y contingencia](DQ_G1_PINNED_DIAGNOSIS.md#g1-pinned-v3-con-verificación-previa).


## 2026-11-24 — G1 pinned v3 detenida y prioridad CPU

Cuatro SHA antes de CUDA, 58 tensores confirmados y STOP por PSI global.
Cgroup retirado y StageLease libre. Se cierra provisionalmente esta
familia de loaders. Próxima prioridad, validar FLEX-ES-CONCISE-01 en CPU.
[Resultado y trazabilidad](DQ_G1_PINNED_DIAGNOSIS.md#resultado-g1-pinned-v3-y-cierre-provisional).

## 2026-11-24 — FLEX-ES-CONCISE-01 E1 sellado

Preflight CPU conforme y revisión ciega lista para incorporar la salida
española. La única siguiente operación pendiente de autorización es E1
FLEX-ES-CONCISE-01. La ampliación visual y la comparación Flexible–Batch
dependen de la evaluación y de sus propios planes.
[Plan y recibos](DQ_FLEX_ES_CONCISE_01.md).

## 2026-11-24 — Resultado FLEX-ES E1

Generación CPU completada, rechazo estructural por bloque adicional y
liberación de StageLease verificada. Ficha de tres brazos preparada,
puntuación humana pendiente. Se conserva el perfil B preprocesado.
Siguiente prueba offline para el cierre de pregunta. Batch especificado
sin carga ni generación.
[Resultado y artefactos](DQ_FLEX_ES_E1_RESULTADO.md).

## 2026-11-24 — FLEX-ES-CONCISE-STOP-01 preparado

Pruebas offline y preflight del ensayo CPU E1 conformes. La única
operación siguiente propuesta requiere permiso específico. El
adaptador multivisual validó B y cuatro mosaicos en el procesador.
[Plan, replay y alcance](DQ_FLEX_ES_CONCISE_STOP_01.md).

## 2026-11-24 — Resultado STOP y preparación multivisual B

Parada y validez estructural confirmadas. Cierre de cgroup acreditado
tras reconciliación y evidencia nativa preservada. Ficha ciega de cuatro
brazos lista para revisión humana. B sellado y pendiente de autorización.
C requiere resultados de B, preflight y permiso propio.
[Resultado y plan ejecutable](DQ_FLEX_ES_STOP_E1_RESULTADO.md).

## 2026-11-24 — Resultado B y autorización C pendiente

B terminó en SUCCEEDED. RSS y presión estables, pregunta validada,
cgroup retirado y StageLease libre. C sellado con 39 fotos y
preflight CPU conforme. [Resultado y plan C](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).

## 2026-11-24 — C detenido y B como base para development

C completó carga y entró en generación, con STOP de la guarda
global antes de una salida conservada. Retirada del cgroup y
liberación acreditadas. B recomendado para comparación con
respuestas humanas. Validador espacial integrado offline y
protocolo Flexible–Batch preparado.
[Resultado, comparación y siguiente fase](DQ_MULTIVISUAL_C_RESULTADO.md).

## 2026-11-24 — Comparación development H33 preparada

Primeras llamadas Flexible y Batch selladas bajo el mismo E0 y
perfil B. Cero inferencias. Pendientes permisos E0, disponibilidad
de testigos y sellado de las etapas posteriores.
[Protocolo y preflights](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

## 2026-11-24 — C2 antes de H33

C2 sellado con veinte fotos y preflight conforme. Flexible y Batch
en H33 esperan el cierre definitivo de la comparación visual.
[Plan, identidad y evidencias](DQ_MULTIVISUAL_C2_PLAN.md).

## 2026-11-24 — Cierre multivisual de DialogueVPR y H33 revalidado

C2 terminó por guarda global durante generación. Cgroup retirado y
StageLease liberado. Seleccionado el perfil visual definitivo B.
H33 conservó los dos planes E0 y pasó la revalidación sin inferencia.
Siguiente paso, permisos específicos y testigos para Flexible–Batch.
Después, validación en development, selección de arquitectura,
documentación exhaustiva e integración frontend.
[Cierre visual](DQ_MULTIVISUAL_CIERRE.md)
· [Par H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

## 2026-11-24 — H33 E0 autorizado y pendiente de testigos

Se verificaron los UUID, los SHA-256 canónicos y la vigencia
de ambas autorizaciones E0, con 2.800 tokens visuales y el E0
compartido. Iniciar Flexible cuando se confirme la disponibilidad
humana. Ejecutar Batch tras acreditar el cierre de Flexible y superar
su preflight. [Protocolo y alcance](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

## 2026-11-24 — H33 Flexible E0 completado

Flexible E0 terminó con una carga y una generación CPU. Cerró
`question_block_closed` con el validador espacial y StageLease
liberado. La primera pregunta espera respuesta literal del testigo
único. Las etapas Qwen y CT2L requieren los datos humanos y sus
permisos. Batch se reserva para la sesión posterior.
[Protocolo H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

## 2026-11-24 — H33 Flexible Q1 humana y Qwen E1 sellado

Respuesta literal atestada y descripción original separada.
Acumulación con la incertidumbre preservada. Qwen E1 CPU pasó el
preflight sin inferencia y espera autorización de una sola llamada.
CT2L y el panel Q2 esperan sus entradas reales. Batch permanece
pendiente de la sesión posterior.
[Continuación H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#continuación-flexible-tras-q1-humana).

## 2026-11-24 — H33 Qwen E1 ejecutado y continuidad detenida por fidelidad

Qwen CPU terminó y liberó StageLease. La interpretación real omitió
detalles de la descripción y de Q1 humana. El filtro semántico impidió
sellar CT2L E1. E0 y Q1 se conservan; la continuación requiere una
decisión explícita sobre la interpretación textual.
[Resultado Qwen E1](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1).

## 2026-11-24 — H33 Qwen E1 fidelidad v2 sellado

El tokenizador del contenedor reprodujo el prompt rechazado con
430 tokens y validó el corregido con 480. La operación v2
`1e8b5b9e-b0a1-4da3-aeae-89362744348a` espera autorización.
La política v2 se aplicará a las futuras actualizaciones textuales
de ambos brazos, con E0 común. La salida v1 queda preservada.
[Diagnóstico y protocolo](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#corrección-de-fidelidad-del-qwen-textual).


## 2026-11-25 — H33 Qwen E1 v2 archivado con rechazo semántico

La única carga y generación CPU autorizadas finalizaron y liberaron
StageLease. La v2 recuperó las observaciones solicitadas pero perdió
el color claro de los ornamentos del edificio rojizo. CLIP admitió
el texto completo con 153 de 300 posiciones. CT2L E1 queda sin
sellar y Q2 pendiente. La vía de continuación propuesta es una
traducción revisada por bloques a partir de los literales,
con una comprobación de cobertura y presupuesto antes del sellado.
[Resultado y evidencias](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1-fidelidad-v2).

## 2026-11-25 — H33 por bloques y CT2L E1 sellado

Componente común implementado y validado offline. El E0 histórico
usaba español. Se tradujeron y revisaron administrativamente el
original y Q1 desde sus literales. El texto aceptado ocupa 153 de
300 posiciones CLIP. CT2L E1 `5bc7fd84-0df4-40e0-9a0b-21d5e19fc855`
queda pendiente de autorización con preflight conforme. El MVP
aún requiere conectar su ciclo de sesión al componente. Tras
autorizar y verificar el terminal de E1, queda preparar el panel
visual B de Q2.
[Implementación y expediente](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#actualización-acumulativa-por-bloques).


## 2026-11-25 — H33 CT2L E1 detenido por variante textual

Se verificaron sellos y vigencia. La descripción acumulada completa
ocupa 153 de 300 posiciones CLIP y pasó el preflight vivo bajo
StageLease. El sello vincula una traducción administrativa fiel,
sin revisión `en_cartographic`. La recuperación y el panel Q2
quedan pendientes de una entrada conforme y de un sello sucesor.
E0 permanece como referencia funcional en español.
[Revisión de variante](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#comprobación-de-variante-antes-de-ct2l-e1).


## 2026-11-25 — H33 adaptación de en_cartographic por bloques

El componente reutiliza la instrucción original F5 y la condición
de visibilidad de DialogueVPR. H33 conserva su E0 histórico en
español. La solicitud A3-E0 archivada estaba pendiente y carece de
salida validada reutilizable. La operación Qwen CPU
`1896697a-c62f-485c-ac49-3daac28ed0ff` quedó sellada para obtener la
base y Q1 en la misma llamada. Su preflight fue conforme y espera
autorización. CT2L E1 y Q2 dependen de los bloques revisados.
[Contrato y expediente](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#h33-e1-pendiente-de-qwen-nativo).

## 2026-11-25 — H33 Qwen cartográfico detenido por la guarda de memoria

La única operación autorizada terminó en `STOPPED_MEMORY` tras dos
episodios de reclaim directo global en 3,503 s. StageLease quedó
libre y el worker no publicó bloques. CT2L E1 y Q2 siguen pendientes.
El próximo intento requiere host estable y otra autorización.
[Resultado y cierre](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#parada-de-memoria-de-qwen-cartográfico-en-h33).

## 2026-11-25 — H33 Qwen por bloques reemitido en CPU

El host pasó el preflight reglado y se verificó el cierre de la
operación anterior. La revisión histórica confirmó generaciones GPU
de Qwen en F5.2b y el MVP. La ruta con las guardas actuales para el
contrato por bloques sigue sin validación GPU. Se conservan el
prompt y la configuración CPU. La operación
`46085742-ba2f-4318-885a-494db0f9a0d2` espera autorización.
[Historial, criterio y preflight](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#reemisión-cpu-tras-comprobar-el-historial-gpu).

## 2026-11-25 — Segunda parada de Qwen por bloques en H33

La reemisión CPU pasó el preflight y se detuvo por reclaim directo
en el cgroup del worker. Se verificó la liberación de StageLease.
El worker no publicó bloques. Se detiene la secuencia de intentos.
CT2L E1 y Q2 quedan pendientes de una nueva decisión operativa.
[Diagnóstico y recibo](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#parada-de-la-reemisión-cpu-de-h33).

## 2026-11-25 — Diagnóstico localizado de los dos STOP de H33

Las barras registran 399/399 pesos antes de ambos STOP. Las fases
de prefill y decodificación no quedaron registradas. Se verificó
reclaim global en el primer intento y reclaim local de 598 páginas
en la reemisión, equivalente a 2,336 MiB recuperados. Ninguna
ruta CPU corregida, GPU supervisada o separación de bloques
quedó justificada con la evidencia actual. Sin nuevo sello.
[Diagnóstico y comparativa](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#diagnóstico-localizado-y-decisión-de-ejecución).

## 2026-11-25 — H33 revisión de supervisión y borrador de telemetría

El patrón de aviso y confirmación de CT2L distingue magnitud y
recurrencia. Los dos STOP de H33 superarían su techo global y la
reemisión también el local. Se preparó y comprobó offline un
parche de telemetría incremental, pendiente de aprobación. Las
guardas y paquetes operativos no se cambiaron. No se sella un
nuevo intento. Para el cierre funcional quedan las rondas
integradas ya completadas y la validación offline del contrato
por bloques. H33 se registra como bloqueo operativo.
[Decisión y pruebas](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#revisión-de-la-guarda-y-propuesta-de-instrumentación).

## 2026-11-25 — Cierre provisional H33 y preparación de integración MVP

H33 conserva E0, Q1 real con el perfil B y respuesta humana.
E1–E3 y Batch quedan pendientes tras los STOP de Qwen por bloques.
Se aplicó la telemetría incremental a un snapshot separado y
pasaron tres comprobaciones offline esenciales. Los paquetes
históricos y guardas se conservaron. La integración MVP parte del
expediente E0–E3 y del contrato por bloques. Se registraron el
inventario, la separación entre evidencia real y offline y el
plan mínimo de backend y frontend. No se ejecutaron modelos.
[Inventario y estado](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#cierre-provisional-e-inventario-de-integración).

## 2026-11-25 — Documentación técnica y síntesis académica de DialogueVPR

Se consolidaron la evolución y los intentos de DialogueVPR, la
arquitectura preferente, las métricas y el estado de validación.
El informe enlaza los artefactos, los contratos y un catálogo
de expedientes históricos. La síntesis reúne las afirmaciones
admisibles, las limitaciones y las propuestas de tablas, fórmulas
y figuras para la memoria. H33 conserva su estado de validación
funcional parcial. No se modificó la memoria LaTeX ni se ejecutaron
modelos. El plan mínimo de integración queda documentado.
[Informe técnico](DIALOGUEVPR_TECHNICAL_REPORT.md)
· [Síntesis académica](DIALOGUEVPR_THESIS_SYNTHESIS.md)
· [Catálogo](DIALOGUEVPR_EVIDENCE_CATALOG.md).


## 2026-11-25 — DialogueVPR Flexible interactivo en el MVP

- **Estado:** implementado y probado offline desde FastAPI, SSE y Chromium.
- **Evidencia:** E0–E3 simulado, bloques acumulativos, reserva Top-50 y ranking
  exhaustivo, modo testigo, reconexión y cancelación. Capturas y pruebas
  reproducibles en [DialogueVPR en el MVP](MVP_DIALOGUEVPR.md).
- **Siguiente paso:** completar el ensamblaje de puertos supervisados para
  una consulta nueva y pedir autorización expresa para la primera validación
  real. H33 permanece en reposo y H38–H61 permanecen cerrados.

## 2026-11-25 — Auditoría de finalización anticipada de DialogueVPR

- **Estado:** verificado con dobles el cierre voluntario en E0, E1 y E2 tras
  una pregunta pendiente. Pasaron las diez pruebas existentes de API.
- **Evidencia:** el contrato original pide una DQ y el MVP carece de una
  abstención automática válida. La auditoría conserva la separación entre
  finalización satisfactoria y fallos de etapa.
- **Propuesta original, archivada:** evaluar la omisión al iniciar
  antes del panel de E0 y una abstención explícita. La decisión de
  alcance del 27 de noviembre cierra esa línea.
  [Auditoría técnica](DIALOGUEVPR_TECHNICAL_REPORT.md#finalización-anticipada-en-flexible).

## 2026-11-25 — Abstención automática experimental en DialogueVPR Flexible

- **Estado:** implementada y probada offline. La variante requiere activación
  explícita y conserva el cierre voluntario y el máximo en E3.
- **Evidencia:** 48 pruebas Python, incluidas la parada con tokenizador
  sintético y la ejecución del runtime parcheado con backend simulado.
  Pasaron las diez pruebas de frontend y la compilación de Vite.
- **Artefactos:** contrato y prompt, parche para un snapshot nuevo, transición
  de sesión y salida interna con ranking, consulta y reserva asociados.
  [Implementación MVP](MVP_DIALOGUEVPR.md#abstención-automática-experimental).
- **Estado final de la línea:** experimento archivado y fuera del
  perfil definitivo. El protocolo original se conserva como evidencia.
  [Protocolo](MVP_DIALOGUEVPR.md#protocolo-mínimo-de-validación-real).

## 2026-11-25 — MVP cartográfico y operador supervisado de DialogueVPR

- El operador prepara y sella operaciones por sesión. La API registra la
  espera de aprobación y proyecta los resultados del supervisor. El host
  verifica los parches de Qwen, validador espacial y abstención Flexible.
- El mapa PMTiles local abre desde el inicio. Chromium con SwiftShader
  verificó las vistas 2D/3D, extrusiones OSM explícitas y el diálogo E0–E3
  con dobles. El perfil real mantuvo la abstención desactivada.
- La primera Qwen E0 quedó sellada y detenida por preflight al detectar
  un proceso CUDA ajeno. Sin cargas de modelos ni autorizaciones emitidas.
  El expediente y las capturas se registran en
  [DialogueVPR en el MVP](MVP_DIALOGUEVPR.md#registro-del-25-de-noviembre-de-2026).
- Siguiente hito real al liberar el recurso: nuevo preflight y autorización
  expresa única de Qwen E0. Después, E1 desde navegador por etapas.


### 2026-11-26 — Cobertura visual adaptativa de DialogueVPR Flexible

- El E0 real conservó el ranking exhaustivo y la reserva al detectar un panel B
  estricto de 9/10. La variante experimental `B_adaptive` conserva las diez
  posiciones, admite una ausencia explícita y mantiene el selector espacial.
- Pendiente de validación real tras autorización de Q1. Comparar 10/10 y 9/10
  con retirada predeclarada de una imagen y medir utilidad, sesgo, recuperación
  y recursos. Incorporar el protocolo y sus resultados a la memoria LaTeX.
  [Perfil y recuperación](MVP_DIALOGUEVPR.md#cobertura-visual-incompleta)

### 2026-11-26 — Recuperación asistida del texto E1 del MVP

- La sesión sintética `0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826` retomó E1
  desde `INVALID_TEXT` con el texto nativo intacto y `replaces` vacío.
  La revisión rechazada, el recibo autorizado y la unidad efectiva siguen
  disponibles junto con el snapshot anterior.
- Pasaron 58 pruebas localizadas y la regresión con el expediente real.
  CLIP usó 86 de 300 posiciones. Se verificaron 142 JSON históricos por
  SHA-256 y se conservaron la respuesta literal, el ranking E0 y su Top-50.
- CT2L E1 `f6ec16b8-18e5-4d78-9523-d39480693c75` pasó el preflight.
  El siguiente paso requiere autorización expresa para un lanzamiento
  con cero reintentos. Queda por evaluar la autonomía en rondas posteriores
  y en sesiones nuevas. [Registro experimental](EXPERIMENTS.md#2026-11-26--recuperación-asistida-del-texto-e1-del-mvp).

### 2026-11-26 — Primer ciclo interactivo E0–E1 del MVP

- CT2L E1 completó el único lanzamiento autorizado. La sesión conserva
  los dos rankings exhaustivos de 253 candidatos y sus reservas de 50.
  La salida mantiene las puntuaciones coseno y la procedencia asistida
  del texto E1. El postflight acreditó la liberación de recursos.
- Chromium verificó la actualización por reproducción del SSE real,
  diez marcadores y geometrías, selección sincronizada y una sola
  respuesta literal en el historial. El panel B_adaptive obtuvo 10/10.
- Q2 quedó preparada con preflight conforme y autorización pendiente.
  Queda pendiente comprobar la correspondencia entre el contrato interno
  `refinement_result` del MVP y `refinement_result/v1` del adaptador OSM
  del worktree maplibre-pgx antes de la integración.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--primer-ciclo-interactivo-e0e1-del-mvp).

### 2026-11-26 — Q2 publicada en el MVP

- DQ-Pilot Q2 `ba746935-a8aa-4dcf-b582-a64e10640d54` completó el único
  lanzamiento autorizado. El postflight acreditó la salida 0, el cierre
  del cgroup y la liberación de StageLease.
- La pregunta nativa pasó el contrato Flexible. Tiene solapamiento
  semántico parcial con las calles ya descritas y margen para precisar
  sus tipos y puntos de salida. Chromium verificó la publicación por SSE
  y el formulario vacío y habilitado. E0, E1 y sus reservas se conservaron.
- La sesión espera la respuesta humana. El operador preparará Qwen E2 con
  el prompt Flexible v3 cuando se reciba esa respuesta. E2 requerirá
  autorización propia. [Registro experimental](EXPERIMENTS.md#2026-11-26--dq-pilot-q2-en-el-mvp).

### 2026-11-26 — Respuesta a Q2 recibida y Qwen E2 sellado

- Se comprobó la respuesta sintética literal, su asociación única con Q2
  y el historial SSE. Los rankings y reservas de E0 y E1 se conservaron.
- E2 se preparó automáticamente con Flexible v3 y preflight conforme.
  El siguiente paso requiere autorización expresa para un único
  lanzamiento con cero reintentos.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--recepción-de-la-respuesta-a-q2-y-sellado-de-e2).

### 2026-11-26 — Qwen E2 rechazado por sustitución injustificada

- El único lanzamiento de Flexible v3 terminó con postflight conforme.
  El texto recoge las siete observaciones nuevas. La propuesta de sustituir
  `0.1` y `1.1` fue rechazada y el último estado válido sigue siendo E1.
- Pendiente resolver el comportamiento autónomo de actualización por
  bloques. La sesión está detenida y CT2L E2 no tiene plan ni autorización.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--qwen-e2-y-protección-de-las-unidades-anteriores).

### 2026-11-26 — E2 recuperado y Flexible v4 desplegado

- El operador recuperó E2 con el texto nativo y conservó el historial del
  rechazo, las unidades E0/E1 y ambas reservas. CLIP confirmó 146 posiciones.
- El contrato ordinario Flexible v4 se probó offline. Conserva v2/v3 y
  deja la decisión sobre correcciones a la revisión con evidencia
  específica. La validación autónoma queda pendiente para E3.
- Siguiente paso sujeto a autorización: un lanzamiento de CT2L E2, sin
  reintentos. [Registro experimental](EXPERIMENTS.md#2026-11-26--recuperación-asistida-e2-y-validación-offline-de-flexible-v4).

### 2026-11-26 — CT2L E2 completado y última pregunta preparada

- CT2L E2 completó la búsqueda exhaustiva, conservó E0 y E1 y liberó los
  recursos. El frontend se verificó en Chromium con SSE real.
- Q3 será la última pregunta de la sesión. El panel B_adaptive de E2
  obtuvo 9/10 y el preflight de Q3 fue conforme. Sigue pendiente un
  único lanzamiento autorizado, con cero reintentos.
- Después de la respuesta literal a Q3, la validación real de Qwen E3
  usará Flexible v4. Se verificó offline el cierre al completar CT2L E3
  con tres preguntas y `refinement_result` con los 50 candidatos de la
  reserva final. [Registro experimental](EXPERIMENTS.md#2026-11-26--ct2l-e2-y-preparación-de-q3-en-el-mvp).

### 2026-11-26 — Q3 publicada y última respuesta pendiente

- DQ-Pilot Q3 `e9b7e51b-d1e5-4dc2-a921-cfc8922567d9` completó el único
  lanzamiento real y el postflight acreditó la liberación de recursos.
  La pregunta nativa pide información nueva sobre arbolado.
- Se conservaron E0, E1 y E2, sus reservas Top-50 y las respuestas
  literales. La sesión espera la última respuesta desde el navegador.
- El operador preparará Qwen E3 con Flexible v4 tras recibirla. La
  inferencia de E3 y CT2L E3 requieren sus propias autorizaciones.
  El cierre llevará `refinement_result` con la reserva final Top-50.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--dq-pilot-q3-en-el-mvp).

### 2026-11-26 — Última respuesta recibida y Qwen E3 sellado

- La respuesta sintética a Q3 consta una sola vez y conserva su literal.
  E0, E1 y E2 y sus reservas Top-50 se mantienen íntegros.
- E3 quedó preparado con Flexible v4 y preflight conforme. El siguiente
  paso requiere autorización expresa para un único lanzamiento a fin de
  validar el contrato ordinario. CT2L E3 tendrá su propia autorización y
  cerrará el diálogo con la reserva final en `refinement_result`.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--recepción-de-la-respuesta-a-q3-y-sellado-de-e3).

### 2026-11-26 — Salida nativa v4 validada y E3 pendiente de revisión

- Qwen E3 produjo texto con el esquema ordinario, sin campos de sustitución,
  y completó el postflight conforme. Los estados válidos de E0 a E2 se
  conservaron, incluidas las recuperaciones asistidas.
- La revisión semántica requerida por el operador impide que esta adición
  se incorpore autónomamente. Se conservó el expediente sin publicar una
  aprobación. CT2L E3 sigue pendiente de una actualización E3 aceptada.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--validación-real-de-la-salida-ordinaria-flexible-v4).

### 2026-11-26 — E3 materializado con aprobación explícita

- La salida nativa Flexible v4 se incorporó literalmente con la
  autorización del usuario y la revisión semántica operativa. Se
  conservaron E0, E1 y E2 y se verificó la consulta oficial con CLIP.
- Pendiente la autorización de CT2L E3 para cerrar con tres preguntas
  y reserva final Top-50 en `refinement_result`. La validación de una
  sesión completamente autónoma queda pendiente.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--incorporación-literal-de-e3-mediante-aprobación-explícita).

### 2026-11-26 — Cierre funcional real de DialogueVPR E0–E3

- CT2L E3 completó la búsqueda exhaustiva y cerró la sesión con
  `MAX_ROUNDS`, tres preguntas y cuatro reservas dinámicas Top-50.
  Se verificaron SSE, el frontend y la reserva final de
  `refinement_result`. CLIP ocupó 200 de 300 posiciones.
- La sesión sintética sin GT ejercitó B_adaptive y Flexible v4. E1
  y E2 incorporaron texto por recuperación asistida. E3 requirió
  aprobación semántica manual. La validación autónoma sigue pendiente.
- Siguientes hitos: resolver la aprobación de adiciones ordinarias,
  ejecutar una sesión autónoma nueva y cerrar DialogueVPR antes de
  integrar OSM y después el VLM.
  La comprobación de contrato OSM se limitó a una proyección offline.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--ct2l-e3-y-cierre-real-de-dialoguevpr).

### 2026-11-26 — Admisión acotada y protocolo de abstención preparados

- Implementada y verificada offline la admisión ordinaria en formas
  bilingües acotadas. Las salidas libres siguen en revisión. El MVP
  activo conserva la configuración anterior hasta un despliegue.
- H36 se predeclaró para un piloto de abstención con una sola
  generación. Piloto cancelado el 27 de noviembre antes de sellar
  o autorizar una operación.
- La entrega offline a OSM conserva datos y procedencia. Queda
  pendiente la verificación geométrica y de afirmaciones antes de
  integrar el adaptador. No se ejecutaron modelos.

### 2026-11-26 — Admisión general y E0 de una sesión nueva preparados

- La sesión de desarrollo permite adiciones nativas de Flexible v4 con
  un recibo auditable. Se distinguen la comprobación acotada, la admisión
  general, la revisión, la corrección, el conflicto y la salida inválida.
- Pasaron 103 pruebas de Python y 10 de frontend. La reproducción offline
  mantuvo E1 y E2 en la vía de revisión y admitió E3 en memoria con 200
  posiciones CLIP. Los 314 JSON históricos conservaron su SHA-256.
- El preflight Qwen E0 de la sesión
  `e5bbb00a-4823-4e6e-9ae8-8815488ea881` es conforme. El siguiente paso
  requiere autorización expresa para un lanzamiento, con cero reintentos.
  El recorrido autónomo con respuesta del usuario y el cierre con
  `refinement_result/v1` siguen siendo los objetivos funcionales.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--admisión-general-offline-y-preflight-de-una-sesión-nueva).


### 2026-11-26 — Consolidación del almacenamiento del TFG

- El worktree MapLibre comparte el entorno CT2L principal por un enlace
  relativo en la ruta local de siempre. Se comprobaron las dependencias,
  los imports y la tokenización CLIP en ambos worktrees.
- El staging F4 referencia las imágenes canónicas tras comprobar los
  SHA-256 de las 1.621 copias. Se conservan las filas de reanudación y
  los manifiestos publicados.
- El diseño histórico de optimización queda en
  [Optimización de DialogueVPR](DIALOGUEVPR_OPTIMIZATION_PLAN.md).
- La sesión de desarrollo conserva Qwen E0 completado y su aceptación
  operativa. CT2L E0 quedó detenido en el preflight anterior. El siguiente
  paso requiere preparar un preflight conforme y una autorización propia
  para CT2L.

### 2026-11-26 — Reanudación del piloto autónomo tras la limpieza

- Qwen E0 ya había concluido con admisión operativa general y postflight
  conforme. La consulta conservada ocupa 60 de 300 posiciones de CLIP.
  La auditoría semántica aprecia dos cambios de matiz en la irregularidad
  de la plaza y la referencia de «enfrente».
- La sesión `e5bbb00a-4823-4e6e-9ae8-8815488ea881` conserva ese E0 y el intento
  CT2L anterior. Su preflight registró un rechazo global de la comprobación
  de recursos sin conservar la muestra que discriminaba la guarda exacta.
- Un recibo local ligado al estado detenido habilitó un nuevo preflight,
  sin repetir Qwen. CT2L E0 `c696c71a-69d5-421e-91f8-8a1fb9d41df1`
  pasó el preflight con 6,57 GiB disponibles y espera autorización
  para un lanzamiento. Cero inferencias nuevas.

### 2026-11-26 — E0 completado y Q1 pendiente de autorización

- La sesión sintética completó CT2L E0 con un solo lanzamiento y cero
  reintentos. Persistió 253 candidatos y la reserva Top-50. El postflight
  acreditó el cierre y la liberación de recursos. Se comprobó la reproducción
  SSE y la sincronización de la lista y el mapa en Firefox.
- El panel B_adaptive de Q1 cubrió 10/10 candidatos. DQ-Pilot
  `876700fa-84a5-438b-8b9c-087a59afb1b3` pasó el preflight sin inferencia
  con abstención automática activa. El siguiente paso requiere autorización
  para un único lanzamiento real. Si genera una pregunta, la respuesta se
  recogerá desde el frontend. El cierre por abstención deja pendiente la
  validación de la actualización textual.
  [Registro experimental](EXPERIMENTS.md#2026-11-26--crosstext2loc-e0-y-preflight-de-dq-pilot-q1).

### 2026-11-27 — Reserva definitiva y handoff offline OSM–VLM

- **Decisión.** N = 50 en D004 y en el ámbito ampliado. K_dialogue y
  K_output quedan en 10. La configuración del operador rechaza otro N
  para sesiones nuevas. Las ablaciones y la optimización usan N fijo.
  [D099](DECISIONS.md#d099--reserva-interna-definitiva-de-50-candidatos).
- **Implementación y prueba.** El proyector del MVP conserva los rankings
  exhaustivos y permite distintos tamaños de catálogo. El adaptador del
  worktree PGX comprueba el Top-50 y la procedencia F1–F4, verifica el
  conjunto completo y lo proyecta a la entrada visual. Un replay de
  lectura del cierre real E3 comprobó 253 candidatos, 50 evaluados por
  OSM y 10 visibles. Carecía de claims revisados, por lo que verificó
  fallback exacto. Pasaron 21 pruebas de API y handoff y 46 del
  verificador. La prueba sintética visual promocionó un candidato del
  puesto 21 al 10 sin modificar el ranking original.
- **Integración pendiente.** Los cambios de DialogueVPR y los de OSM
  siguen en sus árboles respectivos. El futuro PR de DialogueVPR
  comprende API, frontend, supervisión y pruebas de su propio flujo.
  La activación OSM–VLM, selección de fotos, combinación de puntuaciones,
  perfil interactivo y caché requieren validación por separado.
- **Bloqueo actual.** La sesión autónoma conserva Q1 en
  awaiting_authorization. Al retomar, verificar vigencia y preflight
  vivo antes de inferir. El piloto OSM de desarrollo podrá comparar
  cobertura, promociones, degradaciones, fallback y latencia con
  N fijo. La evaluación integrada, ampliación y optimización siguen
  pendientes. Cero inferencias nuevas.

### 2026-11-27 — Componentes offline para el flujo definitivo

- El worktree PGX ejecutó el piloto OSM con cuatro fragmentos anotados
  manualmente del E3 histórico. Conservó los 50 IDs y cosenos, obtuvo
  diez soportes de contención y cambió una entrada del Top-10 con el
  brazo positivo. Validación geográfica y calibración definitiva
  pendientes. El adaptador visual prepara tareas Qwen3-VL-8B y combina
  puntuaciones con N fijo. Inferencia visual real pendiente.
- El perfil interactivo aislado acota la autorización a configuraciones
  aprobadas y a un único plan. La reanudación explícita conserva la
  operación aplazada y delega el lanzamiento en el supervisor. El router
  de recuperación queda sin montar. La caché interactiva implementa
  deduplicación, referencias activas, cuota, caducidad y recuperación
  de temporales en una raíz separada. Activación en el backend pendiente.
  [Admisión](../backend/atlas_api/dialogue_interactive.py) ·
  [Caché aislada](../src/tfg_phase0/interactive_photo_cache.py).
- Seis pruebas nuevas con fixtures. El preflight de Q1 y la sesión
  autónoma se conservaron. Cero inferencias y cero cargas de modelos.

### Capacidad para la ampliación geográfica

Estimación a partir de D004, cuya bbox proyectada ocupa unos 0,753 km².
La cota baja escala la densidad de candidatos completos de D004. La alta
divide la superficie por el área nominal de cada celda. Urbanismo, bordes,
densidad de OSM, recorte y márgenes influyen en los tamaños finales.
D004 conserva su catálogo y artefactos.

| Región nueva | Celdas de 50 m | Celdas de 25 m si se conserva esa variante |
|---|---:|---:|
| Urbana, 3 km² | 1.007–1.200 | 4.440–4.800 |
| Retiro independiente, 1,5 km² | 504–600 | 2.220–2.400 |
| Total adicional | 1.511–1.800 | 6.660–7.200 |

| Componente | Referencia D004 | Estimación adicional |
|---|---|---|
| Galería 50 m | 50,13 MiB para 253 celdas | 300–357 MiB |
| Galería 25 m | 222,20 MiB para 1.115 celdas | 1,30–1,40 GiB |
| Embeddings | 0,76 MiB a 50 m y 3,35 MiB a 25 m | 25–28 MiB si se mantienen ambas |
| OSM F2/F3 | 8,0 MiB de XML; 26.546 geometrías indexables; 18 y 20 MiB de bundles F3 | Orden de 48 MiB de XML, 160.000 geometrías y 226 MiB de F3 en conjunto si escala la densidad. El PBF local de 81 MiB puede reutilizarse si cubre ambas zonas. |
| PMTiles | Unos 60 MiB para el conjunto vectorial, temático y ortofoto local | 120–360 MiB para planificación. Medir recortes reales con zoom y márgenes actuales. |
| Mapillary | Media histórica de 133 kB por foto | 13–26 MiB por Top-50 completo con dos a cuatro fotos, antes de deduplicación. Mantener 256 MiB de cuota interactiva global como referencia. |

Presupuesto incremental de 2,2–2,7 GiB persistentes con ambas mallas.
Prever 2–3 GiB temporales para render, empaquetado y publicación,
con pico orientativo de 4,2–5,7 GiB. Planificar con al menos 8 GiB
libres antes de construir ambas regiones para absorber variación y
mantener margen a los servicios. La variante de 25 m concentra la mayor
parte del volumen. Las cifras no incluyen modelos nuevos ni copias de
D004. Se mantiene N = 50 y ambos K = 10. Delimitaciones y validación
de cobertura pendientes de la auditoría previa a la ampliación.

### 2026-11-27 — Cierre de preparación offline

Se explicaron las 190 indeterminaciones del piloto sin repetir geometría.
Quedó preparado el contrato F5.3 de una llamada al cierre, con admisión
conservadora y fallback. El adaptador visual valida ambos formatos de
solapamiento, vincula los JPEG por hash, descuenta literales ya puntuados
por OSM y calcula presupuestos del primer piloto. Pruebas focalizadas
comprobaron autorización idempotente, cancelación y protección cruzada
de fotos. El perfil interactivo y la limpieza siguen desactivados.
Pendientes la calificación real de extracción, calibración OSM,
validación visual, activación supervisada y auditoría de regiones.

### 2026-11-27 — Q1 detenido por la guarda de memoria

- La operación Q1 `876700fa-84a5-438b-8b9c-087a59afb1b3` pasó el
  preflight vivo y consumió su autorización para un solo lanzamiento.
  La guarda detuvo la carga del modelo con `STOPPED_MEMORY`. El
  postflight confirmó la liberación. Cero reintentos.
- La sesión autónoma conserva E0 con 253 candidatos, Top-50, Top-10 y
  panel B_adaptive 10/10. En ese punto quedaban por validar una
  salida real de Q1 y la incorporación de una respuesta libre.
  Cualquier nuevo lanzamiento requiere una decisión explícita, una
  operación nueva, su autorización y un preflight vivo conforme.
  [Registro experimental](EXPERIMENTS.md#2026-11-27--intento-autónomo-de-dq-pilot-q1).
- La sesión histórica `0a05bd4d-a25d-43d4-90c6-1b0f1b3aa826` del puerto
  8080 queda designada demostración permanente del TFG. Los expedientes
  de `.runtime/mvp-real` y las 28 fotografías selladas que la sesión
  referencia quedan excluidos de toda caducidad y limpieza automática,
  incluida la futura activación de la caché interactiva. Mantener la
  caché en una raíz exclusiva y conservar las referencias y hashes
  históricos. La consulta se sirve desde los resultados persistidos.

### 2026-11-27 — Diagnóstico de la parada de Q1

- La reproducción offline del supervisor sellado confirmó los cuatro
  expedientes. La muestra 17 de Q1 pasó de `OK` a
  `STOP/cgroup_memory_pressure` por un aumento de 7.871 µs tanto en
  PSI `some` como en `full` del cgroup en 1,066 s. En esa muestra
  también hubo PSI global y 64 páginas adicionales de reclaim directo
  global. Con el delta local a cero, la guarda global también detiene.
- El worker seguía en la verificación SHA-256 de los shards. Antes de
  poder cargar los pesos, `memory.stat` mostró 14,24 GiB de caché de
  archivos sin mapear y 28,30 MiB anónimos. El pico de systemd fue
  14,30 GiB sobre 32 GiB. El RSS observado de 45,10 MiB corresponde
  a los procesos del cgroup en esa fase.
- La telemetría acredita presión y reclaim en un intervalo, con cero
  OOM, intercambio y eventos de límite. Su continuidad y la causa
  del reclaim global quedan sin determinar. Se mantienen las guardas.
  La intervención propuesta es identificar la verificación de shards
  en la telemetría y probar offline una lectura menos intensiva con
  integridad SHA-256 y las guardas vigentes. Q1 queda pendiente de una
  verificación segura de la intervención y de una autorización nueva.
- Comprobación de solo lectura de ambas URL, Top-10 con diez polígonos
  por etapa, rankings de 253 candidatos y reservas de 50. Coinciden
  los hashes de los 28 JPEG históricos y los 10 JPEG autónomos. La
  sesión histórica sigue excluida de la limpieza. Cero inferencias
  nuevas y cero reintentos.

### 2026-11-27 — Verificación de shards preparada para validación real

- La estrategia de lectura y las fases de telemetría están implementadas
  en el checkout nativo autónomo. El parche reproducible está en
  [scripts](../scripts/dialogue_cpu_checkpoint_verification.patch).
- Diez pruebas pasaron. Las cuatro trazas conservaron sus veredictos y
  la prueba sintética en ext4 observó menos páginas retenidas en frío.
  Las guardas y StageLease mantienen su comportamiento.
  [Evidencia](EXPERIMENTS.md#2026-11-27--verificación-sha-256-de-q1-con-retención-reducida-de-caché).
- Operación independiente `e3058b44-55b3-4627-aae3-24ab12c7150f`
  con `PASS_NO_INFERENCE`. Espera autorización específica para verificar
  los 17 archivos del checkpoint y observar su residencia inicial,
  presión y liberación. Q1 sigue pendiente de esa evidencia.
- Ambas sesiones respondieron. Coinciden los hashes de los 314 JSON
  históricos, los 28 JPEG servidos por 8080 y el expediente de la
  operación detenida. Cero cargas, inferencias y reintentos.


### 2026-11-27 — Checkpoint verificado y Q1 pendiente de autorización

- La operación `e3058b44-55b3-4627-aae3-24ab12c7150f` verificó los
  17 archivos y 16.600.357.324 bytes con `RWF_DONTCACHE`. La caché
  de los shards estaba parcialmente caliente. El postflight acreditó
  salida 0, cgroup retirado y StageLease liberado.
- Q1 `8f0ce5bb-c07c-4e00-91bf-94f78db806e8` pasó el preflight sin
  inferencia. Se reutilizaron los JPEG y la expectativa del procesador
  sellados, con el historial de la parada preservado. La sesión de
  18088 espera autorización de Q1. La demostración de 8080 permanece
  accesible y conserva sus expedientes y fotografías.
- Cero cargas, procesamiento de fotos, inferencias y reintentos.
  [Telemetría](EXPERIMENTS.md#2026-11-27--verificación-real-de-shards-y-preparación-de-q1).

### 2026-11-27 — Q1 detenida antes del lanzamiento por el runtime activo

- El preflight vivo rechazó el plan autorizado
  `8f0ce5bb-c07c-4e00-91bf-94f78db806e8` por discrepancia de tres hashes
  del código nativo. El proceso de 18088 apunta a `.runtime/mvp-native`
  y el plan utiliza `.runtime/mvp-general-development/native`.
- Q1 quedó detenida antes del claim y del arranque. E0 y el expediente
  previo se conservan. Los puertos 8080 y 18088 están accesibles.
- Siguiente paso pendiente: vincular el servicio de 18088 a su runtime
  sellado y confirmar la vinculación. Cero cargas, inferencias y reintentos.
  [Registro](EXPERIMENTS.md#2026-11-27--q1-bloqueada-en-el-preflight-vivo-por-la-raíz-del-runtime).

### 2026-11-27 — Runtime autónomo vinculado y Q1 preparada

- La API de 18088 se reinició con `.runtime/mvp-general-development/native`
  en `ATLAS_DIALOGUE_NATIVE_ROOT` y `PYTHONPATH`. El propio proceso registró
  las rutas absolutas y verificó los hashes del lanzador CPU, worker,
  implementación, monitor y supervisor contra el nuevo plan. Una alteración
  sintética del hash del worker se rechazó antes de las sondas.
- Q1 `00d51485-9df7-4adb-88b3-93c7cab170a6` pasó el preflight de
  preparación y espera autorización. E0, ranking, reserva y panel
  conservan sus identidades. Los expedientes `STOPPED_MEMORY` y
  `WORKER_INTERRUPTED` permanecen archivados.
- Se retiraron únicamente el contenedor web y la unidad API de la antigua
  demostración de 8080. Sus expedientes y fotos conservaron sus hashes.
  No se inició Q1 ni se repitió la verificación independiente.

### 2026-11-27 — Q1 ejecutada, salida Flexible incompleta

- Q1 `00d51485-9df7-4adb-88b3-93c7cab170a6` superó el preflight vivo,
  la verificación de shards, la carga y el preprocesado visual. La
  generación terminó con una etiqueta de apertura de abstención sin
  contenido ni cierre. El contrato la rechazó y SSE publicó
  `INVALID_ABSTENTION`.
- Postflight y liberación acreditados. La sesión autónoma conserva
  E0, Top-50, Top-10, panel e historial. La demostración histórica
  permanece retirada.
- La validación autónoma de la generación y de las respuestas libres
  sigue pendiente. El siguiente paso es revisar offline el contrato
  de respuesta y la terminación observada. Cero reintentos.
  [Telemetría y resultado](EXPERIMENTS.md#2026-11-27--q1-superó-la-carga-y-terminó-con-abstención-inválida).

### 2026-11-27 — Abstención compacta validada offline y Q1 preparada

- La traza sellada acredita un último token perteneciente al conjunto
  EOS. El ID exacto no se archivó. La nueva telemetría privada lo
  registra de forma explícita.
- `dq-flexible-abstention-v2` conserva el formato de pregunta y reduce
  la abstención a una línea con motivo cerrado y fin por EOS. Las
  cincuenta pruebas focalizadas pasaron y las tres preguntas históricas
  conservaron su proyección.
- Q1 `e73490e2-a600-421a-b29f-68e81065af40` tiene
  `PASS_NO_INFERENCE` desde el servicio activo. La misma sesión espera
  autorización. E0 y los expedientes anteriores permanecen íntegros.
  Cero inferencias, cargas de pesos y reintentos.
  [Diagnóstico y evidencia](EXPERIMENTS.md#2026-11-27--diagnóstico-de-eos-y-abstención-compacta-v2).

### 2026-11-27 — Q1 compacta v2 detenida por referencia a la imagen

- Q1 `e73490e2-a600-421a-b29f-68e81065af40` superó el preflight vivo y
  terminó por cierre estructural de pregunta. El validador rechazó «en
  la imagen» con `question:internal_or_ambiguous_reference`. La salida
  completa y los 98 IDs quedaron archivados.
- SSE y frontend muestran `stopped/INVALID_QUESTION`. La sesión conserva
  E0, el ranking exhaustivo de 253 candidatos, el Top-50, el Top-10 y el
  panel 10/10. Postflight verificado y StageLease liberado.
- La sesión quedó detenida con su última búsqueda válida. La
  publicación autónoma y las respuestas libres quedaron por validar.
  Cero reintentos e inferencias adicionales.
  [Resultado y telemetría](EXPERIMENTS.md#2026-11-27--q1-compacta-v2-detenida-por-referencia-a-la-imagen).

### 2026-11-27 — Q1 preparada con instrucciones dirigidas al testigo

- La revisión de las diez fotos confirmó contrastes visuales posibles y
  limitaciones de encuadre. `dq-flexible-observer-v1` refuerza el anclaje al
  lugar físico, la novedad y la especificidad. El formato histórico, el
  contrato de abstención v2 y las guardas se conservan.
- Q1 `32058224-cfae-4555-b171-436c21fe318c` está sellada y obtuvo
  `PASS_NO_INFERENCE` desde 18088 en la misma sesión. La próxima acción
  requiere autorización para un único lanzamiento real. Cero inferencias.
- Si el próximo resultado vuelve a ser inválido, conservar el último
  ranking y valorar el cierre técnico y el formato histórico. El
  piloto de abstención se canceló posteriormente.
  [Diagnóstico](EXPERIMENTS.md#2026-11-27--q1-preparada-con-instrucciones-dirigidas-al-testigo).

### 2026-11-27 — Q1 de respaldo con generación histórica preparada

- Se recuperó la configuración de pregunta confirmada en las tres
  generaciones históricas. La sesión autónoma conserva E0, los 253
  candidatos, el Top-50, el Top-10 y su panel original. La abstención
  automática queda desactivada en 18088 como configuración operativa.
- El cierre técnico conserva el motivo de rechazo y el último ranking.
  La proyección offline confirmó la compatibilidad de E0 con
  `refinement_result/v1`. El piloto de abstención H36 está cancelado.
- Q1 `a7f18b26-bccd-45b3-beb8-9c9af06d417b` tiene
  `PASS_NO_INFERENCE`. El siguiente paso es obtener autorización para
  un único lanzamiento. Cero inferencias nuevas.
  [Configuración y resultado](EXPERIMENTS.md#2026-11-27--q1-de-respaldo-con-generación-histórica-preparada).

### 2026-11-27 — Q1 histórica interrumpida por MemoryGuard

- La Q1 de respaldo superó el preflight vivo y la carga. MemoryGuard
  la detuvo durante la generación por `cgroup_memory_pressure`. El
  postflight confirmó la liberación y SSE publicó `STOPPED_MEMORY`.
- La sesión conserva E0 y el ranking de 253 candidatos, el Top-50,
  el Top-10 y el panel 10/10. El flujo queda detenido por recursos con
  cero rondas completadas y cero reintentos.
- La validación autónoma de respuestas libres sigue pendiente.
  [Registro y telemetría](EXPERIMENTS.md#2026-11-27--q1-histórica-interrumpida-por-memoryguard).

### 2026-11-27 — Última Q1 histórica preparada tras presión transitoria

- El episodio de PSI y reclaim se concentró en una muestra. Los dos
  controles tenían un uso de memoria similar o superior en la misma
  ventana. La atribución a un proceso no queda acreditada.
- La sesión conserva E0 y la política de cierre. Q1
  `e6f9c94e-8aec-4eeb-8e18-1c0bcafd9e50` obtuvo `PASS_NO_INFERENCE`
  desde 18088. Espera autorización específica para el último intento.
- Si produce una salida inválida o un fallo técnico, termina la
  campaña sobre esta descripción y se prepara una sola sesión
  independiente para validar respuestas libres, sin ejecutarla.
  El piloto de abstención H36 está cancelado.
  [Diagnóstico localizado](EXPERIMENTS.md#2026-11-27--última-q1-histórica-preparada-tras-presión-transitoria).

### 2026-11-27 — Abstención automática excluida del alcance final

- DialogueVPR conserva el prompt histórico, abstención desactivada,
  cierre voluntario, máximo de tres rondas y cierre técnico.
- El piloto de abstención H36 y todas sus tareas de validación se
  cancelaron. El código, el protocolo y las evidencias quedan archivados
  hasta la limpieza final.
- La última parada de la configuración histórica fue `STOPPED_MEMORY`
  con abstención desactivada. El origen exacto queda indeterminado.
  La validación autónoma de respuestas libres conserva la prioridad.
  [Decisión](DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr).

### 2026-11-27 — Última Q1 histórica y cierre de la campaña autónoma

- La última Q1 se detuvo con `STOPPED_MEMORY` durante la generación
  histórica con abstención desactivada. El postflight verificó la
  liberación. E0 y su reserva se conservaron. La campaña sobre esta
  descripción queda cerrada.
- El primer caso de la cohorte predeclarada, H26, quedó preparado como
  única sesión independiente para validar respuestas libres. Su inicio
  requiere autorización. El piloto de abstención H36 permanece cancelado.
  [Resultado y telemetría](EXPERIMENTS.md#2026-11-27--última-q1-histórica-y-cierre-de-la-campaña-autónoma).

### 2026-11-27 — H26 iniciada y detenida en el preflight de Qwen E0

- H26 se inició desde 18088 con su descripción congelada. Qwen E0
  quedó en `PREFLIGHT_FAILED` por PSI excedido antes de lanzar el
  worker. No se emitió solicitud de autorización.
- La validación autónoma de respuestas libres queda pendiente. Se
  conservan las guardas y el cierre definitivo de la campaña anterior.
  [Registro de H26](EXPERIMENTS.md#2026-11-27--h26-iniciada-y-detenida-en-el-preflight-de-qwen-e0).

### 2026-11-27 — H26 recupera el preflight de Qwen E0

- La inspección de la PGX comprobó recursos conformes en la ventana
  observada. La API activa emitió `PASS_NO_INFERENCE` para la operación
  `148e180f-8dce-44f0-92a9-4c8b99f17337` en la misma sesión H26.
- Qwen E0 espera autorización específica. No se arrancaron workers
  ni se cargaron modelos.
  [Diagnóstico y preparación](EXPERIMENTS.md#2026-11-27--h26-recupera-el-preflight-de-qwen-e0).

### 2026-11-27 — Qwen E0 de H26 detenido durante prefill

- El nuevo Qwen E0 pasó el preflight vivo. La política de memoria lo
  detuvo durante prefill con `STOPPED_MEMORY` por actividad global de
  swap. El postflight confirmó la liberación.
- H26 queda detenida antes de la admisión y la recuperación E0.
  La validación autónoma de respuestas libres sigue pendiente.
  [Registro de la ejecución](EXPERIMENTS.md#2026-11-27--qwen-e0-de-h26-detenido-durante-prefill).

### 2026-11-27 — Bloqueo de recursos de la PGX compartida

- H26 queda en `STOPPED_MEMORY`. La validación autónoma de respuestas
  libres sigue pendiente. No se preparó una nueva operación.
- Alternativa propuesta para decidir: reserva coordinada con el
  administrador, observación acotada y guardas vigentes. El VLM final
  conserva pendiente su calificación de recursos en el orden acordado.
  [Comparación técnica](DIALOGUEVPR_TECHNICAL_REPORT.md#bloqueo-recurrente-en-la-pgx-compartida).

### 2026-11-28 — Qwen E0 acreditado y CrossText2Loc E0 listo para autorización

Qwen E0 de H26 completó una generación CPU BF16 con 8/1, admisión general,
auditoría CLIP de 125/300 y postflight conforme. La primera preparación
CrossText2Loc E0 registró `PREFLIGHT_FAILED` sin la muestra que permitiría
identificar el criterio. La instrumentación de preparación conserva ahora
la evidencia de un rechazo. La reanudación manual reutilizó la interpretación
y los recibos en la misma sesión. El único nuevo preflight CT2L resultó
conforme y conserva el contrato D099. Se comprobó offline la compatibilidad
de 8/1 para futuras interpretaciones H26 con Flexible v4. Durante esta
continuación hubo cero lanzamientos e inferencias.
[Experimento y hashes](EXPERIMENTS.md#2026-11-28--preflight-de-reanudación-manual-de-crosstext2loc-e0-en-h26).

**Siguiente paso.** Obtener autorización específica para la operación
`6e01d4ef-0781-4552-8b35-5a5ce897f32a` y una nueva ventana exclusiva PGX
antes de ejecutar CT2L E0. El ranking E0 y la primera pregunta de esta
sesión siguen pendientes.

### 2026-11-28 — CrossText2Loc E0 de H26 detenido por MemoryGuard

En la **VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS**, la
autorización posterior habilitó el lanzamiento en PGX compartida. El
permiso delegado de un uso quedó ligado a la solicitud y a los hashes
de operación, plan y preflight. La operación `6e01d4ef-0781-4552-8b35-5a5ce897f32a`
pasó el preflight vivo. MemoryGuard la detuvo a los 11,44 s de monitorización
durante la transferencia a GPU por un segundo pulso de reclaim directo global.
El replay offline reprodujo el veredicto. Se verificaron el postflight,
la retirada del cgroup y la liberación de StageLease.

Chromium verificó MapLibre, la persistencia del estado tras recarga y los
eventos SSE 36 y 37. Doce pruebas focalizadas pasaron. Se conserva Qwen E0
admitido con 125/300 posiciones CLIP. La fase permanece `BLOCKED` antes del
primer ranking. La siguiente puerta del roadmap es la integración de
DialogueVPR tras completar su validación funcional.
[Registro experimental](EXPERIMENTS.md#2026-11-28--crosstext2loc-e0-de-h26-detenido-por-memoryguard).

### 2026-11-28 — B-10 resuelto, E0 persistido y continuación de Q1

CrossText2Loc E0 completó la recuperación en la misma sesión H26
con CUDA FP32 y transferencia limitada a la torre textual. Se conservaron
la interpretación de Qwen, la auditoría CLIP, D099 y la liberación
supervisada. El perfil se acota a la campaña H26. El panel E0 dispuso de
nueve fotografías válidas. DQ-Pilot llegó a generación y registró una
parada por presión local. Una nueva Q1 verificó THP desactivado en el
worker y se detuvo por reclaim directo local después de 31,49 s de
generación. Ambos postflights acreditaron la liberación. Chromium
recuperó el estado terminal y mostró el Top-10 E0 tras recargar. Q1,
las respuestas simuladas y el handoff quedan en B-11.
[Evidencia de E0 y Q1](EXPERIMENTS.md#2026-11-28--recuperación-de-h26-con-transferencia-textual).

### 2026-11-28 — Paralelismo de DQ-Pilot validado, Q1 sigue en B-11

La sonda del sandbox reprodujo 20/20 hilos predeterminados. Se validó
un perfil 8/1 exclusivo de los workers DQ-Pilot de H26, con OpenMP a
ocho y etapas de visión y prefill registradas por separado. La única
operación autorizada con este cambio completó visión en 16,90 s y se
detuvo tras 48,40 s de prefill textual por una señal global. El
postflight acreditó la liberación. Chromium recuperó el Top-10 de E0
y la parada por SSE. Q1 sigue pendiente en la misma sesión.
[Registro y recibos](EXPERIMENTS.md#dq-pilot-q1-de-h26-con-paralelismo-81).

En paralelo pasaron dos pruebas offline de contratos en el worktree
de OSM. Las fixtures comprobaron la conservación de Top-50, manifiestos
y cosenos en el adaptador, y la entrega al refinador visual con fallback
y fotos parciales. El orden de integración sigue regido por la secuencia
acordada.


### 2026-11-28 — Validación independiente sobre E0 de H26

- **B-11 sigue abierto.** En la última Q1, visión completó en 16,901 s y el
  prefill quedó interrumpido después de 48,402 s. El reclaim y PSI fueron
  globales en la muestra determinante. Las sondas CUDA acreditan compatibilidad
  de GB10 y las rutas directas, secuenciales y CPU→CUDA muestran presión
  durante materialización o transferencia. La memoria unificada no garantiza
  disponibilidad para activaciones y asignaciones temporales. La evidencia
  histórica en CPU valida una generación completa bajo su propia ventana.
  La KV textual estimada en aquel perfil histórico rondaba 293 MiB y no mide
  el pico de prefill. El runtime residente ahorra cargas posteriores, mientras
  que la primera carga y el prefill de cada pregunta siguen siendo necesarios.
  Reutilizar embeddings visuales, prefijos o KV requeriría acreditar
  equivalencia exacta y un efecto medido sobre la presión de memoria. Ninguna
  ruta mixta ni reducción de temporales tiene ese respaldo para H26.
  [CPU residente](DQ_CPU_RESIDENT.md) ·
  [Carga secuencial](DQ56_Q1_SEQUENTIAL_LOAD.md) ·
  [Cierre GB10](DQ_Q1_GB10_TECHNICAL_CLOSURE.md) ·
  [Última Q1](EXPERIMENTS.md#dq-pilot-q1-de-h26-con-paralelismo-81).
- **E0 reutilizado.** La proyección independiente leyó el expediente H26
  y verificó el plan CT2L, los manifiestos y los 253 cosenos. Conservó la
  reserva de 50 y su prefijo de 10. El hash del archivo H26 permaneció
  idéntico. DialogueVPR estuvo desactivado en el expediente derivado.
  [Handoff](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/handoff.json).
- **OSM `IMPLEMENTED` y `TESTED` para fallback real.** Validación de
  cartografía y geometría en EPSG:25830 con STRtree y reserva de 50.
  Los contratos de admisión y geometría pasaron pruebas funcionales. La
  inferencia F5.3 tuvo `STOPPED_MEMORY` al generar. La política OSM de pesos
  provisionales mantuvo el orden y los cosenos de CT2L. Pendiente una
  salida F5.3 real admitida y calibración OSM. La autorización del
  piloto técnico permite comprobar F5.3 fuera de la integración actual.
  [Resultado](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/osm-validation.json).
- **VLM `TESTED` con replay de evidencia real compatible.** Se verificaron
  12 JPEG, su procedencia, compatibilidad espacial y gate de
  solapamiento. Se reutilizaron 48 veredictos de Qwen3-VL-8B sobre cuatro
  literales y 12 candidatos. Con `original_beta_0.1`, nueve candidatos
  cambiaron de posición dentro del Top-50 y el Top-10 quedó idéntico.
  El resto conservó evidencia neutral cuando no tenía cobertura. El OCR
  V4 nuevo se detuvo por MemoryGuard. Pendiente la validación real de
  OCR, calidad visual y recursos. La latencia y memoria históricas siguen
  vinculadas a su ejecución de origen.
  [Replay](../.runtime/independent-refinement/f8d3fd7a-efa6-4f25-b56b-219fa1557744/vlm-replay.json).
- **Composición `IMPLEMENTED` y `TESTED` con fixtures.** Los interruptores
  de los tres módulos conservan la reserva y el fallback exacto. La
  validación real OSM → VLM y la política combinada permanecen pendientes.
  Los dos workers detenidos acreditaron la retirada de sus cgroups y
  liberación de StageLease mediante reconciliación.
  [Registro de operaciones y limitaciones](EXPERIMENTS.md#2026-11-28--osm-y-vlm-independientes-sobre-e0).


### 2026-11-28 — Estabilización operativa adelantada

- **F5.3.** Una operación CPU 8/1 con THP desactivado dentro del worker
  completó el prefill de 660 tokens y alcanzó el primer token en
  122,30 s. El supervisor terminó la decodificación a los 360 s por
  plazo, antes de obtener una salida nativa. La admisión OSM sigue
  pendiente. El postflight acreditó la liberación.
- **OCR.** Una operación reutilizó el lector de 1 MiB y comprobó los
  cuatro hashes con `RWF_DONTCACHE`. El monitor detuvo el worker al
  preparar el procesador por reclaim global. La inferencia, el gate de
  calidad y la captura completa de recursos permanecen pendientes.
  El replay archivado conserva sus 48 veredictos. StageLease quedó libre.
- **DQ-Pilot.** B-11 conserva el prefill textual pendiente. El worker
  ya usa el lector eficiente, el ajuste THP y la instrumentación de
  visión y texto. E0 y sus artefactos siguen disponibles y no se emitió
  otra Q1. La optimización definitiva queda después de la integración
  y la ampliación geográfica.
  [Comparación y recibos](EXPERIMENTS.md#2026-11-28--estabilización-operativa-de-modelos-en-gb10).

### 2026-11-28 — F5.3 con 480 s y OCR con preparación separada

- **F5.3.** El preflight vivo verificó 480 s en Docker y en el supervisor.
  Una generación alcanzó el límite vigente de 768 tokens en 285,80 s.
  La salida truncada quedó archivada y el supervisor la rechazó.
  La admisión OSM y la validación funcional sobre hechos extraídos
  permanecen pendientes. El fallback previo y la reserva Top-50 se
  conservan.
- **OCR.** El procesador completó en 0,230 s. El worker ya había
  inicializado CUDA en el punto de entrada a esa fase. La guarda
  terminó la ejecución durante la carga del modelo, antes del veredicto.
  Se conservan el replay de 48 veredictos y `original_beta_0.1`.
- **B-11.** El truncamiento de F5.3 y el avance del procesador VLM no
  aportan una intervención transferible al prefill textual de Q1.
  E0, ranking y panel de H26 siguen disponibles. Ambos workers nuevos
  tienen recibo de cierre; la integración combinada permanece pendiente.
  [Trazas](EXPERIMENTS.md#2026-11-28--f53-con-480-s-y-seguimiento-de-ocr).

### 2026-11-28 — F5.3 compacto validado y avance parcial de la carga OCR

- **F5.3 y OSM.** Una generación real terminó con EOS y un JSON válido
  de 395 tokens. La expansión preservó el contrato F5.3 y la evidencia
  literal. El recorrido independiente Qwen → CT2L → OSM quedó validado
  funcionalmente para esta entrada, con cero relaciones admitidas,
  250 resultados indeterminados y fallback exacto del Top-50 y Top-10.
  La calibración y la cobertura en otras consultas siguen pendientes.
- **VLM.** El cargador omitió la reserva anticipada y comenzó la
  materialización CUDA. El monitor registró reclaim global y detuvo
  la operación con 138/750 tensores observados en el log. La carga y el
  veredicto OCR permanecen pendientes. Se conserva el replay de 48.
- **B-11.** Q1 se detuvo en CPU durante prefill, después de materializar
  los pesos. La intervención de CUDA no es transferible a esa fase.
  H26, E0 y el panel se conservaron. Ambos workers nuevos acreditaron
  su cierre. [Registro](EXPERIMENTS.md#2026-11-28--f53-compacto-y-carga-visual-sin-reserva-anticipada).

### 2026-11-28 — OCR real en CPU, gate conservador y evidencia OSM positiva

- **F5.3 y OSM.** Se consolidaron el resultado compacto de 395 tokens
  con EOS, 199,19 s de generación y el fallback de los 50 candidatos.
  Se revisaron las cinco relaciones. En el caso de desarrollo H33,
  una anotación manual aportó 12 soportes geométricos, con 38
  pares indeterminados. Cambiaron 45 posiciones y una entrada del
  Top-10. El control vacío conservó los cosenos y el orden exactos.
  La admisión automática positiva y la calibración quedan abiertas.
- **VLM.** El checkpoint BF16 original completó carga, encoder, prefill
  y OCR en CPU ARM64 8/1. El contrato V4 admitió `unverifiable` y se
  verificó la liberación. El gate real sobre la misma foto rechazó
  una salida `ACCEPT` sin `USABLE_SCENE` y aplicó `REVIEW`.
  Los 50 candidatos conservaron el ranking exacto. La cobertura
  de calidad y la equivalencia CPU/CUDA quedan pendientes. Los 48
  veredictos CUDA permanecen disponibles en su expediente.
- **Composición.** El recorrido sobre artefactos reales verificó
  `refinement_result/v1`, la reserva común, puntuaciones separadas
  y el fallback exacto OSM → VLM con DialogueVPR desactivado. Queda
  pendiente la validación activa combinada con evidencia admitida.
- **B-11.** Dos alternativas redujeron el pico RSS de una MLP
  sintética con las dimensiones de Q1 y mantuvieron su salida BF16.
  Ambas aumentaron el tiempo medido. Falta demostrar equivalencia
  y beneficio en el prefill multimodal completo. H26 conserva E0,
  la auditoría, los 253 cosenos y el panel. No se lanzó otra Q1.
  [Experimentos y recibos](EXPERIMENTS.md#2026-11-28--carga-cpu-bf16-y-ocr-real-de-qwen3-vl-8b).

### 2026-11-28 — Q1 por bloques, extracción H33 y formato de calidad

- **B-11.** MLP de 512 tokens validada en una fixture multimodal
  BF16/SDPA con igualdad de máscaras, RoPE, KV, logits y tokens.
  La única Q1 real completó visión y se detuvo por PSI global
  repetida antes del primer token. H26 conserva E0 y el panel.
  [Q1 y cierre](EXPERIMENTS.md#q1-de-h26-con-la-mlp-textual-por-bloques).
- **OSM.** H33 automático completó 537 tokens y cinco relaciones,
  con cero admitidas. El extractor omitió la relación de
  contención que produjo 12 soportes manuales. El fallback
  preservó exactamente el ranking. [H33](EXPERIMENTS.md#extracción-automática-f53-de-h33).
- **VLM.** Se corrigió la lista de motivos vacía en la gramática.
  La salida real siguió siendo incompatible y se mantuvo
  `REVIEW`. Los dos claims emparejados quedaron predeclarados
  y sin ejecutar por falta de una foto admitida. El fallback
  mantuvo `original_beta_0.1`; los 48 veredictos CUDA siguen
  separados. [Gate y par](EXPERIMENTS.md#formato-del-gate-visual-y-prueba-cpucuda-acotada).

### 2026-11-28 — Intervenciones acotadas y preparación del factorial

- **DialogueVPR.** Entradas de 3.236 tokens y nueve imágenes sintéticas
  en CPU BF16/SDPA. La máscara causal, las posiciones multimodales, KV,
  logits y cuatro tokens greedy coincidieron. El pico incremental RSS
  subió 1,38 % en el caso sin padding y bajó 43,26 % con padding. La
  intervención queda fuera del lanzamiento real de H26. [Sonda](EXPERIMENTS.md#b-11--prefill-incremental).
- **OSM y VLM.** La única extracción H33 terminó con EOS y cero
  relaciones admitidas. El gate CPU admitió una fotografía ajena al
  par sellado mediante un JSON coherente y liberó el worker. B-11, la
  cobertura semántica automática OSM y el par visual siguen abiertos.
  [Recibos](EXPERIMENTS.md#2026-11-28--prefill-incremental-f53-semántico-y-calidad-visual-coherente).
- **Ampliación y Top-10.** Delimitaciones provisionales de 3,030 y
  1,535 km². El generador da 1.120 y 551 celdas completas de 50 m
  respectivamente. F4 declara cobertura para las dos áreas con
  margen. El snapshot F2 y el inventario Mapillary solo cubren D004 y
  su margen aplicable. Quedan la auditoría de contenido OSM y la
  adquisición acotada de metadatos Mapillary. Se prepara un resumen
  GeoJSON del Top-10 que agrupa por proximidad y prioriza por tamaño
  y posiciones. El radio de 75 m es de prueba y requiere calibración.
  [Auditoría reproducible](../scripts/audit_madrid_expansion_offline.py) ·
  [Resultado](../.runtime/independent-refinement/f53-spatial-dev.F7da5b0M/madrid-expansion-audit.json) ·
  [Agrupamiento](../src/tfg_phase0/spatial_top10.py).
- **Sesiones y factorial.** Se ejercitaron offline el aplazamiento y
  la admisión ordinaria, la caché aislada, el contrato de refinamiento
  y el plan de 160 filas con identificadores sintéticos. El plan valida
  diez ubicaciones por región y 6/8/6 descripciones por longitud. Qwen
  y CT2L siguen siendo obligatorios y las métricas, N = 50 y ambos
  K = 10 se mantienen. [Matriz](#interfaces-para-el-factorial-definitivo).

### 2026-11-28 — Extracción híbrida y preparación de Centro y Retiro

- **B-11.** Las dos optimizaciones experimentales quedan archivadas.
  Una ventana realmente exclusiva necesitaría coordinación de las cargas
  ajenas. Las rutas GPU e híbridas y el runtime residente existentes
  carecen de evidencia de resolver el primer prefill de H26. El expediente
  vivo conserva E0, CLIP 125/300, los 253 cosenos, Top-50, Top-10 y nueve
  fotos en 8080.
- **OSM.** Piloto híbrido acotado y optativo. En H33 recuperó una
  contención que produjo 12 soportes geométricos, 45 cambios de posición
  y una entrada nueva en Top-10. Las pruebas de negación, ambigüedad,
  corrección y duplicados pasaron. La proximidad cualitativa conserva
  el estado indeterminado. [Validación](EXPERIMENTS.md#osm--extracción-híbrida).
- **VLM.** El plan anterior sigue pendiente con la foto anterior. Se
  selló otro plan para la foto ya admitida. CUDA paró por PSI durante
  la carga, con liberación verificada. El par permanece sin medición
  comparativa. [Recibos](EXPERIMENTS.md#vlm--nuevo-par-sobre-la-fotografía-admitida).
- **Ampliación.** Ocho consultas de metadatos comprobaron disponibilidad
  real en Centro y Retiro. Los recortes del PBF verificaron geometrías
  en las dos zonas. Las teselas de contexto, patrimonio y vegetación
  tienen cabeceras compatibles y una muestra central por zona. La base
  D004 y la ortofoto HD requieren cobertura nueva. La galería de prueba
  suma 1.671 candidatos de 50 m en un único espacio lógico previsto.
  [Auditoría](EXPERIMENTS.md#centro-y-retiro--cobertura-y-coste).
- **Interacción y mapa.** La configuración ordinaria persiste por
  sesión y por handoff. La ruta aislada prueba E0, idempotencia y
  reconexión SSE. El resumen espacial opcional usa distancias entre
  polígonos en EPSG:25830 y se puede entregar a una capa MapLibre ligada
  al Top-10 vigente. La activación, el radio y la cobertura operativa
  siguen pendientes. Se conserva el diseño de 160 filas.

### 2026-11-28 — Consolidación OSM, VLM CPU y preparación de la activación

- **OSM.** Diez casos independientes con correferencias, correcciones,
  contención y proximidad. El híbrido recuperó cuatro relaciones y
  conservó los seis controles neutrales. Los resultados de H33
  conservan 12 soportes, 45 posiciones modificadas y una entrada nueva
  en Top-10. La composición OSM–VLM pasó una fixture con señal positiva
  de ambos adaptadores. La actuación real conjunta requiere evidencia
  admitida sobre el mismo E0. [Validación](EXPERIMENTS.md#osm-y-composición).
- **VLM CPU.** Dos verificaciones reales sobre una foto ya admitida.
  El claim visual produjo `supported` y el control OCR `unverifiable`.
  En el Top-50 sintético el candidato pasó de 11 a 10. Los 49 sin
  foto mantuvieron ajuste cero. Se acreditaron fallback y postflight.
  [Campaña CPU](EXPERIMENTS.md#reranking-cpu-independiente).
- **Perfil interactivo y mapa.** Montaje optativo con persistencia de
  módulos, cierre E0, reanudación SSE y área prioritaria conmutable.
  La capa exige el mismo orden y los mismos IDs del Top-10 vigente.
  La caché deja de reutilizar entradas caducadas sin propietario
  activo y conserva su procedencia. El servicio vivo sigue en 8080.

#### Propuesta de activación de Centro y Retiro

| Región | Límites WGS84 (O, S, E, N) | Área | Celdas 50 m | Tomas con geometría compatible por celda |
|---|---|---:|---:|---:|
| Centro | −3,7185 · 40,4065 · −3,6990 · 40,4230 | 3,030 km² | 1.120 | 710 celdas |
| Retiro | −3,6906 · 40,4075 · −3,6787 · 40,4212 | 1,535 km² | 551 | 444 celdas |

El manifiesto lógico une 1.671 celdas sin solapamiento de área. Las
dos zonas comparten N = 50, K_dialogue = 10 y K_output = 10. En
staging están los manifiestos F1, las selecciones F4, los recortes
del PBF y los inventarios geométricos comprobados con STRtree. Los
assets de contexto, patrimonio y vegetación siguen siendo candidatos
a reutilización. Las nuevas huellas no coinciden exactamente con
las de D004. Se proyectan 345 MB de raster CT2L, 5,3 MB de
embeddings y 39 min + 1,8 min de proceso. El presupuesto orientativo
para teselas es 120–360 MiB. Su tamaño definitivo depende del recorte
y los niveles de zoom. La activación queda condicionada a F2/F3,
render raster, embeddings, mapa base, ortofoto HD y prueba de
cobertura visual. D004 se conserva como región activa.
[Manifiesto lógico](../.runtime/madrid-expansion-staging.thUqch5y/f1/combined-search-manifest.json) ·
[Activos](../.runtime/madrid-expansion-staging.thUqch5y/activation-assets.json) ·
[Auditoría de aptitud](EXPERIMENTS.md#aptitud-fotográfica-y-activos-de-staging).

#### B-11 — Alternativas conservadas

| Alternativa | Evidencia y posible beneficio | Coste, riesgo y requisito |
|---|---|---|
| CPU actual | Carga y visión operativas en H26. Sería viable con una reducción acreditada del primer prefill. | El prefill se detuvo en las configuraciones probadas. Ambas optimizaciones quedan experimentales. |
| GPU | Las rutas directas pueden evitar una instancia CPU completa. | Los ensayos se detuvieron al materializar pesos. Requiere evidencia de carga y generación en el perfil aislado. |
| Híbrida | Una partición de componentes reduciría algunos temporales en un dispositivo. | Las pruebas de DQ-Pilot se detuvieron durante transferencia. La DRAM sigue compartida y pueden coexistir vistas y asignaciones. |
| Residente | Evitaría recargas entre preguntas. | El primer prefill sigue siendo necesario. Requeriría StageLease durante toda la residencia y liberación antes de Qwen/CT2L. |
| Ventana realmente reservada | Reduciría interferencia de cargas ajenas. | La referencia histórica contempla 20 min y coordinación externa. Una reserva por sí sola carece de evidencia de resolver presión local. |
| Otro entorno compatible | Un entorno distinto podría aportar margen y aislamiento. | Falta un candidato disponible con el checkpoint, BF16/SDPA, contratos y telemetría acreditados. |

H26 sigue en E0 con CLIP 125/300, los 253 cosenos, Top-50, Top-10
y nueve fotos. B-11 permanece abierto. El factorial conserva sus
160 filas offline y sus tres módulos opcionales.

### 2026-11-28 — Diseño de 400 ejecuciones y presupuesto de VLM

- **Factorial.** Con Qwen y CT2L obligatorios, las 50 ubicaciones se cruzan
  con las ocho variantes. Las 400 filas sintéticas, las 50 por variante y las
  200 con VLM activo quedaron verificadas offline. El reparto Centro/Retiro
  de 8/9/8 por región queda pendiente de confirmación. La cohorte definitiva
  y la autorización de ejecución siguen pendientes.
- **OSM.** El híbrido conserva su candidatura dentro del mismo factor. En
  diez casos nuevos recuperó tres contenciones elegibles y una proximidad
  neutral, con cero falsos positivos en esos diez casos. H33 conserva doce
  soportes geométricos y 45 cambios de posición. Sigue pendiente la calibración.
- **VLM.** Qwen3-VL-8B-Instruct con checkpoint original y CPU BF16 completó
  dos inferencias en 427,5 s, con RSS máximo de 17,7 GB y postflight conforme.
  El claim visual fue `supported` y el control OCR `unverifiable`. Con
  `original_beta_0.1`, un candidato pasó de 11 a 10, los otros 49 mantuvieron
  ajuste cero y se conservaron los cosenos y el fallback exacto. Es una
  validación real parcial sobre reserva sintética. CPU sigue como perfil
  provisional independiente y los 48 veredictos CUDA siguen archivados por
  separado. [Mediciones](EXPERIMENTS.md#reranking-cpu-independiente).

#### Estimación temporal de la evaluación

El factorial programa 400 recorridos Qwen E0 y 400 recuperaciones CT2L E0
antes de considerar reutilización. Cada módulo opcional se activa 200 veces.
Con hasta tres rondas por brazo de diálogo, el techo es de 600 preguntas,
600 actualizaciones Qwen y 600 recuperaciones CT2L adicionales. El tiempo
incluye la espera por intervención humana, las etapas supervisadas y los
postflights. Sus duraciones se medirán en la región ampliada antes de fijar
un calendario de ejecución. La preparación de activos y el montaje reversible
preceden a la validación, la optimización, la congelación y la campaña final.

El piloto CPU midió 0,485 s en el contador de carga del modelo y 220,22 s y
206,79 s por veredicto. Las trazas archivadas no separan prefill y generación
para estos dos veredictos. La carga medida describe ese runtime y ese estado
de caché. El presupuesto de una consulta debe sumar preparación y carga,
preprocesado visual y prefill, generación y postflight. En el siguiente piloto
se medirán por separado, junto con el tiempo al primer token y las imágenes,
claims y tareas únicas realmente admitidas. Los 213,50 s por veredicto de
la tabla son una media orientativa de dos observaciones, con un único worker.

| Escenario | Candidatos con foto | Fotos por candidato | Claims por foto | Tareas por ejecución | CPU por ejecución | CPU en 200 ejecuciones |
|---|---:|---:|---:|---:|---:|---:|
| Cobertura baja | 5 | 1 | 1 | 5 | 17,8 min | 59,3 h |
| Cobertura intermedia | 15 | 2 | 2 | 60 | 3,56 h | 711,7 h |
| Cobertura alta | 35 | 3 | 3 | 315 | 18,68 h | 3.736,4 h |

Son escenarios de planificación sin deduplicación. El inventario geométrico
de Mapillary no estima el número de candidatos con imágenes admitidas tras
el ranking. Cada tarea se identifica con modelo y revisión, perfil de runtime,
prompt, parámetros, hash de la imagen y claim, además de las condiciones de
admisión y su procedencia. Se deduplicará la inferencia física conservando
cada proyección a candidato, consulta y brazo. Si las cuatro variantes
visuales de cada ubicación pudieran compartir las 60 tareas del escenario
intermedio, la generación más carga de referencia bajaría a unas 178 h.
Las rondas de DialogueVPR, el filtrado de duplicados OSM y cambios en imágenes
o claims pueden impedir la reutilización. El tiempo total de evaluación
sumará las demás etapas y los datos operativos medidos.

La optimización posterior ensayará residencia supervisada durante el uso del
VLM, amortización de carga, lotes acotados, reutilización del preprocesado
visual y de veredictos compatibles, reducción de copias, prompts compactos y
presupuestos de salida acordes al veredicto. La recuperación de CUDA depende
de evidencia de estabilidad, equivalencia y liberación. Mantener metodología,
checkpoint, N = 50 y precisión, con MemoryGuard, StageLease, cgroups,
preflight vivo, postflight y cero reintentos automáticos.

#### E0 compartido con OSM y VLM

Validación técnica real completada para un texto sintético de desarrollo. El
caso se fijó por contención explícita, interpretación Qwen sellada, recuperación
exhaustiva y panel fotográfico E0 local. Se verificaron 253 cosenos y los
recibos Qwen/CT2L. Con DialogueVPR desactivado, la anotación literal de
desarrollo dio cinco soportes OSM y 13 cambios de posición. El gate CPU admitió
una foto Mapillary con pose compatible. El material de fachada dio `unverifiable`
y la presencia de edificio `supported`. Se reutilizó el gate y se omitió el
claim visual de plaza por duplicidad OSM. El ajuste visual de 0,0333 movió una
celda de 10 a 9 respecto a OSM. Cambiaron dos posiciones y se mantuvieron los
diez IDs visibles. El fallback visual reprodujo el orden OSM. Se preservaron
los cosenos y la reserva. `refinement_result/v1` conserva puntuaciones separadas.
Los postflights de las tres operaciones visuales acreditan recursos liberados.
La política combinada sigue provisional y la evaluación geográfica independiente
queda pendiente. [Expediente](../.runtime/independent-refinement/shared-e0.7ASR6HJ8/combined-result.json) ·
[Registro](EXPERIMENTS.md#e0-real-compartido-por-osm-y-vlm).

En este E0, el prefill textual duró 39,44 y 67,58 s, la visión 9,79 y
6,14 s y la generación posterior al prefill 3,44 y 3,01 s. La verificación
del checkpoint empleó unos 8,3–8,5 s por operación. La generación del gate
reutilizado duró 100,0 s. La variación entre entradas impide extrapolar
estas dos verificaciones a la campaña definitiva. El presupuesto anterior
conserva como referencia el piloto de 427,5 s.

#### Materialización y cobertura de Centro y Retiro

Se verificaron F1, las selecciones F4 y el catálogo lógico de 1.671 IDs,
1.120 en Centro y 551 en Retiro. Las delimitaciones suman 4,5657 km² y la
superficie cubierta por celdas completas es de 4,1775 km². Se materializaron
las fuentes WKB del STRtree EPSG:25830 con 5.606 geometrías y el GeoJSON
conjunto. Los mapas de contexto y patrimonio cubren toda la extensión de
ambas regiones en sus zooms respectivos. Se generó y verificó la ortofoto
regional PNOA 2023 HD, con 553 teselas de z14 a z18, 34,07 MB y muestreo a
0,331 m. D004 permanece activa en 8080.
[Manifiesto de recursos](../.runtime/madrid-expansion-preparation.EaJ8Sk8i/assets.json).

La inspección estratificada cubrió 18 miniaturas y conservó los recuentos
de cobertura geométrica potencial, 710 celdas en Centro y 444 en Retiro.
Se clasificaron diez vistas como utilizables, seis limitadas y dos
inutilizables. Cada muestra conserva distancia al polígono, rumbo,
resolución y oclusiones. La aptitud para VLM depende del claim y la de
DialogueVPR del panel completo. Las celdas sin foto quedan en el catálogo.
[Auditoría](../.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos/audit.json) ·
[Revisión visual](../.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos/visual-review.json).

#### Cierre de F2/F3 y preparación de F4

Los XML regionales se derivaron del PBF Geofabrik del 14 de octubre de
2026 a las 20:21:12 UTC. Se cerraron los nodos de todas las vías y las
membresías geométricas locales recuperables. F3 aplica D049 en EPSG:25830
y conserva el contexto de miembros presentes en un salto. Los índices
STRtree reconstruidos desde WKB reprodujeron las intersecciones de las
1.671 celdas. Centro tiene 85.090 geometrías indexadas y 88.216
asociaciones. Retiro tiene 22.372 y 21.872.
[Centro](../.runtime/madrid-expansion-final.QfBK57hW/f3/centro/provenance.json) ·
[Retiro](../.runtime/madrid-expansion-final.QfBK57hW/f3/retiro/provenance.json).

Retiro cerró todas las referencias de geometría requeridas. En Centro
quedan 644 referencias geométricas de tres límites administrativos de
escala autonómica o nacional. Esas relaciones quedaron fuera de la
exportación de multipolígonos. El inventario F2 también conserva los
miembros contextuales fuera del recorte y su procedencia. El cierre se
aplica a la geometría operativa local. F3 mantiene su política de vías y
relaciones de contexto. La auditoría separada validó 9.448 multipolígonos
de Centro y 1.827 de Retiro.
[Auditoría](../.runtime/madrid-expansion-final.QfBK57hW/multipolygons/audit.json).

Antes de Carto se comprobaron 170.001.657.856 B libres en el volumen de
trabajo. Los auxiliares se leen desde archivos sellados. El pico de
importación, la base PostGIS y la descompresión temporal se registran
junto al coste de los PNG. Se preservaron los artefactos D004 y el
expediente H26. B-11 sigue abierto.
[Presupuesto](../.runtime/madrid-expansion-final.QfBK57hW/carto-budget.json).

### Informe de activación reversible de Centro y Retiro

**Staging verificado el 28 de noviembre de 2026.** La galería lógica
de 50 m enlaza 1.120 celdas de Centro y 551 de Retiro. Las dos regiones
comparten la fuente Geofabrik, los contratos F4 y una matriz FP32
conjunta de 1.671 × 768. Los lotes físicos conservan su linaje regional.
Se generaron 299.535.025 B de PNG y 5.296.718 B de bundles de embeddings.
El perfil enlaza los F1, snapshots F2, bundles e índices F3, las
selecciones F4, sus dos pares de manifiestos y el mapa base. También
incluye PNOA 2023 HD con 553 teselas y el catálogo GeoJSON sellado.
[Configuración](../.runtime/madrid-expansion-final.QfBK57hW/activation-profile/profile.json) ·
[Muestra raster](../.runtime/madrid-expansion-final.QfBK57hW/raster-qa/muestra-centro-retiro.png).

| Comprobación | Resultado |
|---|---|
| Recuperación | Una consulta de desarrollo puntuó los 1.671 IDs con un único vector textual. La reserva Top-50 contiene 10 de Centro y 40 de Retiro. El prefijo Top-10 contiene 2 y 8, respectivamente. Normas L2 en tolerancia y cero vectores duplicados. |
| Cartografía | MapLibre cargó el mapa vectorial y las dos ortofotos HD desde PMTiles locales con respuestas HTTP 206. Chromium verificó las dos regiones y el agrupamiento del Top-10 real. |
| OSM | El verificador reconstruyó los índices F3, confirmó un control de intersección en cada región y comprobó los 50 candidatos de la reserva en su región. La prueba preservó los cosenos y el orden e incluyó 41 soportes y 9 resultados no verificables bajo los claims sintéticos de control. |
| Mapillary | El Top-10 real admitió cuatro asignaciones por metadatos, una interior y tres exteriores compatibles. La caché de 18 miniaturas aportó cero vistas al panel de ese Top-10. Las seis agrupaciones sintéticas aportaron entre dos y cinco opciones por metadatos. El mínimo B_adaptive de nueve se conserva. |
| Persistencia y SSE | FastAPI aislado conservó identidad, ranking exhaustivo, reserva, Top-10 y agrupamiento. Tras la reapertura se recuperó el estado y SSE reprodujo el evento pendiente. La prueba usó el ranking CT2L archivado y un doble de Qwen. |

[Ranking](../.runtime/madrid-expansion-final.QfBK57hW/rank/out/expanded-ranking.json) ·
[Navegador](../.runtime/madrid-expansion-final.QfBK57hW/browser-final/verification.json) ·
[OSM](../.runtime/madrid-expansion-final.QfBK57hW/osm-verifier-final.json) ·
[Paneles](../.runtime/madrid-expansion-final.QfBK57hW/panel-final/panel-audit.json) ·
[Sesión](../.runtime/madrid-expansion-final.QfBK57hW/session-final/verification.json).

**Condiciones operativas.** D004 sigue respondiendo en 8080. El worker
nativo de sesiones activas sigue ligado a `madrid-50m`. Cuando se
autorice la activación, montar el perfil ampliado para sesiones nuevas
y comprobar una sesión nativa completa en ese perfil antes de cambiar
el encaminamiento. Cada sesión debe conservar su identidad original,
también cuando cambie el catálogo de resolución por defecto. El retorno a
D004 redirigirá las nuevas sesiones al perfil activo anterior y conservará
los expedientes ampliados. H26 mantiene su E0, CLIP 125/300, 253 cosenos,
Top-50, Top-10 y nueve fotos. B-11 sigue abierto. El panel de esta consulta
ampliada sigue por debajo del mínimo de DialogueVPR. Los tres límites
administrativos incompletos de Centro continúan excluidos de los
multipolígonos. La política OSM–VLM sigue pendiente de calibración.

**Presupuesto de 400 ejecuciones.** Se conservan los 200 usos planificados
de cada módulo opcional, la propuesta 25/25 con 8/9/8 por región y las
métricas Recall@K y GeoRecall@K. En la consulta ampliada CT2L empleó
2,829 s en validar assets, 4,802 s en carga, 0,268 s en codificación y
0,022 s en ordenar todos los cosenos. Extrapolar esa única medición a
400 E0 supone unos 53 min de worker en frío, o 1,94 min de codificación
y ranking con recursos residentes. Con 600 recuperaciones adicionales
como techo por diálogo serían unos 132 min en frío o 4,84 min de
codificación y ranking. Estas cifras dejan fuera admisión, postflight,
Qwen, preguntas, respuestas y módulos opcionales. La latencia de la
campaña dependerá de reutilización de evidencias, carga entre etapas,
caché, residencia supervisada, lotes compatibles y perfiles CPU/GPU.
El piloto CPU de VLM sigue como referencia orientativa. La optimización
y la congelación quedan para fases posteriores.

**Limpieza propuesta.** Conservar los activos fuente y sus ZIP, los
manifiestos y recibos, el Centro en su ruta original, los dos bundles F4,
las pruebas y D004/H26. Tras verificar la activación, se pueden retirar
la base temporal persistida en el paquete `carto-retiro-disk-v2/scratch`
y los directorios parciales de los intentos cerrados que no aparecen en
el perfil. La propuesta preserva los recibos de fallo y requiere una
autorización separada antes de borrar.

### 2026-11-29 — Activación nativa de Centro y Retiro

**Servicio activo en 8080.** La creación de sesiones usa un catálogo conjunto de
1.671 celdas de 50 m, 1.120 del Centro y 551 del Retiro. Se verificaron el perfil
sellado, los manifiestos, el contenido de los 1.671 raster, la correspondencia
uno a uno y la matriz FP32 de 1.671 × 768. Todas las normas L2 estuvieron en
tolerancia y no hubo vectores duplicados. Se conservan el checkpoint original,
la torre visual FP32 de generación, EPSG:25830, N = 50 y ambos K = 10.
Los archivos de los mapas nuevos se publicaron con sus hashes sellados.
[Recibo de activación](../.runtime/mvp-general-development/expanded-interactive/activation-receipt.json).

El fichero `expanded-interactive/active-gallery` elige el catálogo de creación.
Para el retorno reversible, publicar atómicamente el valor `D004` en ese
fichero. Las rutas de lectura y continuación resuelven el expediente por UUID.
Se comprobó el servicio con D004 antes de publicar el selector ampliado. Se
compararon los hashes de los dos expedientes históricos antes y después.
H26 conserva E0, CLIP 125/300, 253 cosenos, Top-50, Top-10 y nueve fotos.
Chromium recuperó su ranking, sus diez celdas y una foto desde el frontend.
Los nueve JPEG servidos por la API coinciden con sus hashes históricos.
El arranque persistente usa Python 3.12 y un socket Unix de ruta relativa,
con dependencias locales y ejecución ordinaria independiente de OpenCode.
[H26 local](http://127.0.0.1:8080/?session=7ba87f0f-d712-4e4b-8b3b-dc0f9f589224#dialogue) ·
[Comprobación del arranque](../.runtime/mvp-general-development/expanded-interactive/persistent-launch-verification.json).

**E0 de desarrollo real.** La sesión `19f9596f-a284-429d-99a1-424a276a93f1`
ejecutó una vez Qwen3-8B, admisión `general`, auditoría CLIP 25/300 y CT2L
exhaustivo con transferencia exclusiva de la torre textual. Persistió los
1.671 cosenos, la reserva Top-50 y el prefijo Top-10. La reserva tiene
10 celdas del Centro y 40 del Retiro. Hubo autorización individual y
postflight conforme para ambos workers. Faltaba Shapely en el intérprete
inicial de la API. Se añadió la dependencia local y se recuperó el resultado
ya comprometido por el supervisor, con cero nuevas inferencias. Chromium
verificó MapLibre, la alternancia 1→0→1 de grupos, la recarga y el replay
SSE con `Last-Event-ID`. El radio permanece en 0 m y el grupo se presenta
como área prioritaria de búsqueda. Un fixture de cinco celdas canónicas por
región verificó el caso de diez candidatos aislados, incluido el Top-1.
Cancelación, recuperación de una operación, errores y reglas de caché
también tienen comprobaciones con fixtures.
[E0 local](http://127.0.0.1:8080/?session=19f9596f-a284-429d-99a1-424a276a93f1#dialogue) ·
[Comprobación de Chromium](../.runtime/mvp-general-development/expanded-interactive/browser-8080.json).

#### Adquisición fotográfica y mínimo B_adaptive

Adquisición por candidato del Top-10 con el radio geométrico vigente de
100 m desde el polígono. Cada consulta localizada tiene una página acotada,
con señal de paginación incompleta. Se aplica orientación, ambigüedad entre
candidatos, distancia a la celda, resolución y contraste y se deduplican
las capturas por contenido. Se conservan autor, licencia, enlace y hashes.
La caché de originales comparte blobs entre consumidores y conserva las
referencias activas. Los derivados usados en paneles quedan vinculados a su
expediente. Se mantienen 24 h de TTL y 256 MiB para la caché de originales.

| Ranking real de desarrollo | Candidatos Centro / Retiro | Compatibles y disponibles tras adquisición | Utilidad visual revisada | Tiempo de red | Bytes de JPEG |
|---|---:|---:|---|---:|---:|
| CT2L archivado | 2 / 8 | 7, todos en Retiro | 7 con contexto de calle o sendero | 15,34 s | 1.185.765 |
| E0 nativo | 1 / 9 | 10, uno en Centro y nueve en Retiro | 9 con contexto, con algunas vistas limitadas. La única vista de Centro es un detalle sin contexto de escena | 18,50 s | 1.258.605 |
| Consulta urbana con interpretación Qwen archivada | 10 / 0 | 9 en Centro | 8 con contexto, con algunas vistas limitadas. Una vista oscura y ocluida carece de contexto suficiente | 16,31 s | 1.110.648 |

En el Top-10 archivado había cuatro asignaciones iniciales. Entre sus seis
huecos, las nuevas consultas encontraron tres celdas con vistas compatibles y
tres sin opción compatible en el alcance de la consulta. El contraste urbano
ejecutó una única recuperación exhaustiva con una interpretación Qwen
archivada y acreditada, sin usar su ranking de D004 ni repetir Qwen. La
consulta localizada añadió dos opciones entre sus tres huecos iniciales.
Los tres paneles reutilizaron 7, 10 y 9 vistas en caché sin red en 0,08,
0,09 y 0,10 s. Las cifras de compatibilidad miden el criterio geométrico
aplicado. La inspección cualitativa de miniaturas realizada por el agente
mide contexto de escena. La utilidad para un claim requiere un gate
separado. De 30 puestos, se obtuvieron
10/13 vistas en Centro y 16/17 en Retiro. Dos paneles alcanzaron nueve
o diez vistas técnicamente válidas. Uno de los tres alcanzó
nueve vistas con contexto tras la revisión visual. La muestra es
insuficiente para estimar la frecuencia por región o cambiar el mínimo.
Se conserva B_adaptive ≥ 9, una vista representativa por candidato y
la neutralidad de los candidatos sin foto. Se usaron 14 consultas
localizadas y 3.555.018 B de JPEG en las tres pruebas.
[Archivado](../.runtime/mvp-general-development/expanded-interactive/mapillary-archived-audit.json) ·
[Nativo](../.runtime/mvp-general-development/expanded-interactive/mapillary-native-audit.json) ·
[Urbano](../.runtime/mvp-general-development/expanded-interactive/urban-photo-coverage/mapillary-audit.json) ·
[Reutilización](../.runtime/mvp-general-development/expanded-interactive/mapillary-cache-reuse.json).

#### Refinamiento y B-11

Se aplicaron los dos índices OSM a los mismos 50 IDs del E0 nativo, con
10 de Centro y 40 de Retiro. El control geométrico sintético produjo 39
soportes y 11 estados no verificables. Se conservó el ranking original.
El control mide compatibilidad estructural. Las conclusiones sobre extracción,
claims y calibración se limitan a los expedientes de cada prueba.
Una extracción real F5.3 terminó con postflight conforme. La salida
compacta quedó fuera del esquema y la vía literal no aportó una
restricción admisible. El fallback OSM conservó exactamente el Top-50.
Sobre una vista interior de Retiro, el gate real CPU BF16 produjo
`ACCEPT/USABLE_SCENE`. Qwen3-VL-8B CPU BF16 verificó el literal «árboles»
con `supported`, en la misma fotografía. La composición
`refinement_result/v1` preservó los 50 IDs y cosenos, guardó por separado
las puntuaciones y aplicó el β provisional de 0,1 para la comprobación.
Tres candidatos cambiaron de posición en la reserva. El control con un
veredicto neutro devolvió exactamente el orden de entrada. Un fixture
ampliado con 50 IDs suprimió el claim marcado como ya puntuado por OSM y
planificó cero tareas visuales. La deduplicación con aportación positiva
real conserva la evidencia D004 anterior. El E0 ampliado carecía de
claims OSM admitidos.
OSM y VLM siguen pendientes de conexión a la ruta interactiva y la
política combinada sigue provisional. Los 48 veredictos CUDA conservan
su expediente separado.
B-11 sigue abierto y la generación de preguntas permanece en pausa. Se
conservan CPU BF16, CUDA, 8/1, RWF_DONTCACHE, THP, MLP por bloques, prefill
incremental, memoria unificada, PSI y reclaim como antecedentes. No se lanzó Q1.
[OSM sobre la reserva nativa](../.runtime/mvp-general-development/expanded-interactive/osm-native-ranking-structure.json) ·
[Admisión F5.3](../.runtime/mvp-general-development/expanded-interactive/refinement-development/hybrid-audit.json) ·
[Composición verificada](../.runtime/mvp-general-development/expanded-interactive/refinement-development/combined-result.json) ·
[Fixture de deduplicación](../.runtime/mvp-general-development/expanded-interactive/refinement-development/dedup-fixture.json).

#### Preparación de la optimización global

| Etapa | Evidencia y siguiente medición |
|---|---|
| Qwen textual | En el E0, unos 39,8 s hasta el primer token y 14,6 s posteriores. Medir arranque, carga, prefill, decode y postflight por separado antes de evaluar residencia segura. |
| CrossText2Loc | 0,167 s de verificación de galería en worker, 4,522 s de carga, 0,276 s de codificación y 0,003 s de ranking. Medir transferencias CPU/GPU fuera del ranking y estimar amortización de carga antes de cambiar la recuperación exhaustiva. |
| DialogueVPR | Mantener la evidencia de B-11 y medir prefill efectivo y memoria compartida con una alternativa justificada. Las preguntas y los turnos condicionan el número de E0–E3. |
| F5.3 y OSM | F5.3 consumió 228,8 s hasta el primer token y 50,9 s hasta terminar la generación. Separar este coste de reconstrucción del STRtree, intersecciones y puntuación. Evaluar reutilizar el índice sellado y extracciones compatibles. |
| Qwen3-VL-8B | El gate CPU BF16 midió 193,3 s de worker y unos 0,44 s de carga instrumentada. Aislar el procesamiento visual, el prefill y el postflight. Evaluar lotes pequeños y reutilizar solo gates y claims de identidad exacta. Conservar expedientes CPU y CUDA independientes. |
| Mapillary y fotografías | Medir peticiones localizadas, descarga, contrastes, duplicados, reutilización y transcodificación secundaria por separado. Priorizar el uso compartido de originales existentes y presupuestos de adquisición. |
| Persistencia y SSE | Medir escritura durable, reconstrucción y replay. Reducir asignaciones temporales antes de proponer cambios de formato. |

Priorizar recorrido completo y medir latencias frías y calientes, memoria,
PSI, reclaim y liberación. Evaluar residencia, lotes y paralelismo bajo las
guardas existentes y sin presupuestar ocupación exclusiva de PGX. Se mantienen
modelos, checkpoints y precisión. Se conservan el factorial de 400
ejecuciones, ocho variantes, 50 ubicaciones, 25 por región, estratos
8/9/8, 50 pruebas por variante, Recall@K y GeoRecall@K. La campaña permanece
cerrada y H38–H61 sigue sellado.

#### Propuesta de limpieza con tamaños

Rutas relativas a `.runtime/madrid-expansion-final.QfBK57hW/`. Los tamaños
son bytes aparentes medidos en lectura. Antes de cualquier retirada,
conservar los recibos, logs y recursos necesarios para reproducir el perfil.

| Ruta | Tamaño | Propuesta |
|---|---:|---|
| `carto-retiro-disk-v2/scratch/pg` | 3.625.298.153 B | PostGIS recuperable desde fuentes y auxiliares sellados. El render final ya usa los bundles materializados. |
| `carto-retiro-disk-v2/scratch/tmp` | 1.270.900.175 B | Descompresión y trabajo temporal de Carto. Conservar los ZIP y los manifests de origen. |
| `carto-render/out` | 229.558.312 B | Conservar el bundle de Centro porque la ruta publicada referencia sus PNG. El subdirectorio parcial `raster/f4-visual-ht5fatpe` dio 0 B medibles. |
| `carto-retiro/out`, `carto-retiro-disk/out`, `carto-retiro-regional-v2/out` | 18.975 B, 9.650 B y 21.439 B | Priorizar preservar logs y recibos. El espacio recuperable es marginal. |
| `carto-retiro-resume/out/raster`, `embed-visual-only/out/embeddings`, `f2-geometry`, `f3` | 299.535.025 B de PNG y 5.296.718 B de bundles de embeddings, más F2/F3 | Conservar los dos pares F4, las fuentes geométricas, la ortofoto y la cartografía compartida. |

La limpieza de estos recursos espera autorización expresa. D004, H26,
expedientes ampliados, artefactos históricos y recursos compartidos quedan
fuera de la propuesta de retirada. PostGIS y los auxiliares de
`carto-retiro-disk-v2/scratch` suman 4.896.198.328 B aparentes.
[Verificación de cierre](../.runtime/mvp-general-development/expanded-interactive/final-verification.json).

### 2026-11-29 — OSM y VLM en la ruta ordinaria

El servicio de 8080 anuncia los dos módulos en Centro y Retiro. Qwen textual
y CrossText2Loc son obligatorios. El cierre de DialogueVPR, cuando proceda,
entrega la ronda vigente a OSM y VLM en ese orden. Ambos controles son
independientes. La API conserva el ranking exhaustivo inicial y publica un
Top-10 final con su agrupamiento EPSG:25830, las posiciones CT2L originales y
las puntuaciones CT2L, OSM y VLM por separado. Los 50 IDs y los cosenos
se conservan en `refinement_result/v1`, junto con el catálogo, los planes,
la procedencia y los terminales. La sesión puede recuperar una etapa opcional
interrumpida por su identidad y sus recibos. Cada inferencia usa autorización
delegada, preflight vivo, StageLease, cgroup y postflight con una ejecución.
La cancelación se propaga al worker propio. Cuando falta evidencia
discriminativa, se conserva exactamente el orden de entrada.

La configuración mantiene Centro y Retiro como catálogo activo de 1.671
celdas de 50 m, con 1.120 y 551 respectivamente, raster y embeddings
sellados, checkpoint original, N = 50 y ambos K = 10. D004 sigue
seleccionable. H26 sigue accesible desde 8080 y los hashes de ambos
expedientes históricos coinciden con los de la activación. La capa MapLibre
con ortofoto HD y el radio provisional de agrupamiento de 0 m conservan
los activos publicados. El lanzador usa los adaptadores PGX del checkout
vecino y el runtime visual CPU BF16 8/1 acreditado. Las rutas se pueden
configurar mediante `ATLAS_INTERACTIVE_REFINEMENT_SOURCE` y
`ATLAS_INTERACTIVE_VLM_CHECKPOINT_RUNTIME`.
[Capacidades verificadas](../.runtime/mvp-general-development/expanded-interactive/ordinary-refinement-validation/service-settings.json) ·
[Nueve JPEG de H26, SSE y frontend activo](../.runtime/mvp-general-development/expanded-interactive/ordinary-refinement-validation/live-verification.json).

| Variante | Resultado funcional con el E0 real archivado |
|---|---|
| A · Qwen + CT2L | Reserva y prefijo exactos de CT2L |
| B · Qwen + CT2L + OSM | F5.3 fuera de esquema. Fallback exacto de los 50 IDs |
| C · Qwen + CT2L + VLM | Veredicto real `supported` para «árboles». Tres posiciones cambian dentro de la reserva |
| D · Qwen + CT2L + OSM + VLM | Fallback exacto de OSM y aplicación del mismo veredicto VLM compatible |

Las cuatro reproducciones comprobaron persistencia, replay SSE, recursos
liberados en los recibos originales y diez celdas con un grupo MapLibre.
Chromium permitió alternar E0 y Final. Pasaron 45 pruebas del backend,
94 de los adaptadores PGX y 11 del frontend. El armado en seco verificó
los planes nativos de F5.3, calidad y veredicto. Un control sintético de
contención admitió un claim y verificó 50 IDs sobre los índices reales,
con cero soportes para esa reserva y 5,15 s de geometría. La reproducción
real archivada consumió cero inferencias nuevas y cero peticiones de red.
Estas comprobaciones quedan fuera de las 400 ejecuciones definitivas.
[API y SSE](../.runtime/mvp-general-development/expanded-interactive/ordinary-refinement-validation/replay-report.json) ·
[Chromium](../.runtime/mvp-general-development/expanded-interactive/ordinary-refinement-validation/browser-report.json) ·
[Planes nativos](../.runtime/mvp-general-development/expanded-interactive/ordinary-refinement-validation/native-preparation.json).

#### Admisión F5.3 del expediente ampliado

La respuesta terminó en EOS y se parsea como JSON. Las claves obligatorias
están presentes y las referencias numéricas caen dentro de las entidades
declaradas. El esquema compacto rechaza `tree_row` en `$.e[1].t`,
`feature` en `$.e[2].t` y `at_end` en `$.r[1].p`. Los índices no
acreditan los roles semánticos de las relaciones. La salida falla antes
de la admisión literal y se conserva tal cual. El adaptador registra el
motivo y la ruta del error. Una salida como `{"e":[],"r":[]}` cumple el
contrato y termina sin hechos puntuables, con un diagnóstico diferente.
La vía literal no detecta una posición elegible en esta descripción. El
experimento híbrido y sus casos positivos previos conservan sus reglas.
El cliente local admite la firma ya usada por ese adaptador para tratar
literales métricos. La admisión ordinaria sigue dando peso exclusivamente
a contenciones elegibles y deja la proximidad neutral. El episodio no aporta
una intervención que justifique una inferencia adicional sobre el mismo texto.

#### Propuesta inactiva de cobertura y tamaño de panel para DialogueVPR

Mantener `B_adaptive` con un mínimo de nueve fotos. Los paneles archivados
de 7, 10 y 9 vistas y la reproducción de caché se conservan. Uno de los
tres paneles llegó a nueve vistas con contexto. La adquisición localizada
mantiene distancia al polígono, orientación, resolución, contraste,
deduplicación, TTL de 24 h y cuota de 256 MiB. La auditoría identifica
ausencia de cobertura en una consulta completa, geometría rechazada,
calidad rechazada y fallos de adquisición. VLM comparte los originales
compatibles y aplica un gate visual independiente. El presupuesto
provisional ordinario es de una vista y hasta cuatro claims admitidos
por consulta. Los candidatos sin fotografía conservan su puntuación de
entrada y siguen en la reserva.

1. Fijar rankings de desarrollo y registrar primero la disponibilidad
   por región y tramo del Top-10. Conservar también los rankings cuyo
   panel queda por debajo de cada tamaño. Registrar compatibilidad, pose,
   secuencia, diversidad de escena y contexto utilizable.
2. Formar subconjuntos anidados de 4, 6, 8, 9 y 10 vistas cuando haya
   cobertura. Mantener representatividad por posición, región y diversidad
   de escena mediante una regla previa. Comparar dentro del mismo ranking
   completo y registrar las celdas sin vista y el sesgo de selección.
3. Evaluar preguntas a ciegas por claridad, capacidad discriminativa,
   respuesta posible del testigo, información nueva y redundancia. Medir
   tokens visuales, primer prefill, TTFT, latencia, pico de memoria, PSI
   y liberación. Documentar las diferencias por disponibilidad. Tratar
   el tamaño como estudio de desarrollo ajeno a la matriz factorial.

B-11 permanece abierto. El paso de visión seguido de una parada en
prefill no acredita que un runtime residente resuelva el primer turno.
La residencia requeriría StageLease durante toda su vida útil. El
perfil híbrido aún carece de evidencia de margen en memoria unificada.
Una ventana reservada reduciría interferencias y necesitaría un
preflight conforme y evidencia de capacidad para el prefill local.
Se conservan los expedientes CPU BF16, CUDA, RWF_DONTCACHE, 8/1, THP,
MLP por bloques, prefill incremental, PSI y reclaim. Se mantiene en
pausa Q1 hasta que una alternativa acredite margen sin cambiar MemoryGuard.
Una única Q1 delegada será la prueba de entrada. Si concluye con
postflight conforme, continuar por el contrato real hasta Q2 y Q3
cuando corresponda, aplicando Qwen y CT2L después de cada respuesta
simulada a partir del texto del testigo y sin consultar GT ni fotos.
La abstención automática queda excluida.

#### Línea base provisional y presupuesto factorial

| Componente | Referencia archivada o medida | Medición que falta en la ruta integrada |
|---|---|---|
| Qwen textual | 39,8 s hasta el primer token y 14,6 s posteriores | Carga, prefill neto, tokens/s, RSS/PSS y desglose del postflight |
| CT2L | 0,167 s de activos, 4,522 s de carga, 0,276 s de texto, 0,003 s de ranking exhaustivo | Transferencias CPU/GPU, memoria del cgroup y tiempo total con guardas |
| F5.3 | 228,8 s hasta el primer token y 50,9 s de generación | Carga, prefill y coste tras amortizar arranque. Verificar tokens/s y pico de cgroup |
| Geometría OSM | 5,15 s para reconstruir los índices regionales y verificar un control sobre 50 IDs | Separar lectura de F2, STRtree, intersecciones y puntuación. Probar carga del índice sellado |
| Mapillary | 15,34–18,50 s en red y 0,08–0,10 s desde caché | Separar páginas, descargas, selección geométrica, decodificación, contraste y transcodificación |
| VLM CPU BF16 | Gate de 193,3 s, un veredicto de 173,0 s, pico RSS de 17,64 GB en el gate | Carga fría/caliente, tokens visuales, prefill, TTFT, tokens/s y transferencias cuando se acredite CUDA |
| Sesión | API y SSE reproducidos con terminales archivados | Medir tiempo total nuevo, cola, persistencia, preflight, postflight, RSS/PSS, `memory.current`, `memory.peak`, PSI y reclaim por cgroup |

Con la referencia de unos 59,4 s por Qwen y CT2L, 400 E0 serían unas
6,6 h de cómputo medido por worker. El techo con 600 rondas adicionales
es de 16,5 h. Si se acredita equivalencia de entrada e identidad, reutilizar
50 E0 entre brazos deja 0,83 h para esa etapa y un techo de 10,7 h junto
con las rondas adicionales. F5.3 suma unas 15,5 h en 200 casos
sin reutilización o 11,7 h con 150 extracciones compatibles.
El escenario de una vista admitida y uno a cuatro veredictos por caso
proyecta unas 20,3–49,2 h para 200 activaciones VLM sin reutilización.
Los casos sin evidencia pueden requerir menos trabajo. Las estimaciones
usan las duraciones observadas y quedan pendientes el coste de las guardas,
la espera humana y las preguntas de DialogueVPR.

Priorizar comparaciones en desarrollo para amortizar cargas, reutilizar
E0, el índice OSM, fotos y veredictos de identidad completa, y agrupar
claims compatibles por imagen. Una segunda pasada puede medir copias,
lotes, presupuestos de tokens, resolución, paralelismo supervisado y
reutilización de embeddings visuales con equivalencia confirmada.
Evaluar residencia y CPU/GPU con las mismas guardas y checkpoints. El
diseño conserva 50 ubicaciones independientes, provisionalmente 25 por
región con 8/9/8 descripciones cortas, medias y largas. Son ocho variantes,
50 pruebas cada una, N = 50, K = 10 en ambas etapas, Recall@K y GeoRecall@K.
Las políticas siguen provisionales, la campaña definitiva permanece
cerrada y H38–H61 sigue sellado.

#### Inventario de limpieza verificado

Rutas relativas a
`/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/.runtime/madrid-expansion-final.QfBK57hW/`.
La medición de bytes aparentes se hizo con los dos árboles montados
en solo lectura y sin red. Los únicos contenedores con montajes directos
de scratch están detenidos. Los manifiestos activos, los F4 de Centro y
Retiro, las capas publicadas, D004 y H26 apuntan a recursos conservados.

| Ruta | Bytes aparentes | Origen, dependencia y conservación |
|---|---:|---|
| `carto-retiro-disk-v2/scratch/pg` | 3.625.429.225 | Clúster PostGIS 16 de Carto y semilla del render reanudado. Regenerable desde el PBF local sellado, Carto v5.9.0, SQL y ZIP de auxiliares. Eliminarlo impide reiniciar los dos contenedores históricos con esa misma base física. El bundle renderizado y los recibos se conservan. |
| `carto-retiro-disk-v2/scratch/tmp` | 1.270.912.463 | Auxiliares descomprimidos y temporales de Carto. Regenerables desde los ZIP existentes. Eliminarlo impide retomar la descompresión anterior. |
| `carto-render/out` y `carto-retiro-resume/out/raster` | 229.558.312 y 299.535.025 | Contienen raster publicados. Se conservan completos, incluidos intermedios parciales, para preservar sus dependencias. |
| `carto-retiro/out`, `carto-retiro-disk/out`, `carto-retiro-regional-v2/out` | 18.975, 9.650 y 21.439 | Conservan recibos e intermedios de intentos cerrados. |
| `embed-visual-only/out/embeddings`, `f2-geometry`, `f3` | 5.296.718 de embeddings más F2/F3 | Embeddings configurados, geometría verificada y fuentes reproducibles. Se conservan sus manifiestos y salidas. |

La retirada se propone solo para `scratch/pg` y `scratch/tmp`. Total
verificado de 4.896.341.688 B aparentes. Se conservan los logs, los ZIP, los
expedientes científicos y los recursos compartidos. Los duplicados
potenciales que quedan fuera de estos dos árboles se conservan hasta
verificar su identidad y dependencias. La retirada queda
pendiente de autorización consolidada.

### 2026-11-29 — Integración nueva y estudio de paneles

#### Fase oficial 2 · Retirada de temporales Carto

Se verificaron las rutas canónicas `carto-retiro-disk-v2/scratch/pg` y
`carto-retiro-disk-v2/scratch/tmp`, los dos contenedores históricos detenidos,
la ausencia de montajes y servicios dependientes y el contenido acotado a
PostGIS y los auxiliares de agua. Dos scripts de orquestación tienen
revisiones posteriores a las del plan original. Los hashes de PBF, ZIP,
SQL, estilo, renderizador y activos coinciden con el plan original. La
versión actual preparó un plan sellado de regeneración desde cero con
preflight conforme, sin arrancar Carto.

Se retiraron exactamente ambos directorios. La lectura en solo lectura
dio 3.625.298.153 B y 1.270.900.175 B aparentes. La suma de 4.896.198.328 B
coincide con el primer inventario del expediente y difiere del total
publicado en la revisión posterior. Se midieron 4.896.460.800 B asignados
y un incremento de 4.896.456.704 B disponibles en el volumen. Se conservaron los insumos para regenerar una base nueva. El arranque
de los contenedores históricos con el mismo clúster físico dejó de estar disponible.

Después de la retirada, 8080 respondió con el mismo SHA-256 del frontend.
Se comprobaron los manifiestos activos de Centro y Retiro y los diez
activos de mapa, el selector y las dos sesiones históricas. H26 conservó
los 253 cosenos de D004, Top-50, Top-10 y sus nueve JPEG servidos con
los hashes archivados.
[Plan de regeneración](../.runtime/madrid-expansion-final.QfBK57hW/fase-02-limpieza-carto-20261129/regeneration-preflight/preflight.json) ·
[Espacio recuperado](../.runtime/madrid-expansion-final.QfBK57hW/fase-02-limpieza-carto-20261129/disk-receipt.json) ·
[Verificación posterior](../.runtime/madrid-expansion-final.QfBK57hW/fase-02-limpieza-carto-20261129/verification-after.json).

#### Fase oficial 4 · Vocabulario y consulta nueva en 8080

En el último expediente rechazado, `tree_row` representaba un objeto
cartográfico que el proyecto reconoce como `natural=tree_row` al construir
la capa de vegetación. El esquema compacto F5.3 no enumera ese tipo.
`feature` era una categoría genérica aplicada a una fuente sin equivalente
inequívoco en la taxonomía admitida. `at_end` expresaba una posición
respecto al extremo de la vía y carece de predicado geométrico equivalente.
El diagnóstico original registró tres infracciones de enum. La versión
`f53-compact-spatial-v3` explicita el vocabulario cerrado y la opción de
omitir o declarar ambigüedad. Se preservaron el prompt v2 reproducible,
los esquemas y el adaptador híbrido. Las 38 pruebas pertinentes pasaron
y el plan histórico se reprodujo bit a bit para sus campos de extracción.
[Comprobación offline](../.runtime/mvp-general-development/expanded-interactive/fase-04-integracion-e2e-20261129/f53-offline.json).

Chromium creó una sola sesión nueva, `91bffb17-35d1-4557-be11-3914b23aca75`.
El relato de desarrollo se redactó antes del ranking, sin ubicación de
referencia ni GT. Se ejecutaron Qwen textual, CT2L exhaustivo, F5.3 y el
gate Qwen3-VL-8B CPU BF16. El E0 persistió 1.671 cosenos, los 50 IDs y su
Top-10. Chromium recuperó el E0 con diez celdas MapLibre y dos grupos,
comprobó su ocultación y restitución y recibió la transición terminal
SSE. La API reprodujo esa transición con `Last-Event-ID`.

F5.3 v3 terminó por EOS y devolvió JSON. El predicado `around` quedó fuera
del enum y el fallback conservó los 50 IDs en el orden CT2L. Se registró
la procedencia literal de «Estoy dentro de una plaza», que el adaptador
híbrido no integra cuando el documento modelo es inválido. Un diagnóstico
offline del literal sobre los 50 candidatos encontró 4 soportes y 46
casos no verificables en 5,34 s, con geometría regional EPSG:25830. La sesión
y su ranking permanecieron intactos.

El gate escribió un `ACCEPT` local, luego el supervisor publicó
`STOPPED_MEMORY` por `telemetry_incomplete`. En la muestra límite, Docker
aún anunciaba ejecución cuando el cgroup ya había desaparecido. El
contenedor salió con código 0 y la liberación quedó acreditada. El
adaptador vuelve a leer el estado cuando faltan métricas locales para
confirmar el cierre; se conserva la decisión de MemoryGuard y la
comprobación del cgroup retirado. La regresión pasó con datos sintéticos
y con la muestra archivada. En producción se verificó el arranque
corregido. El gate de la sesión conserva su terminal original y no se
produjeron claims verificados ni ranking final en esta ejecución. La
deduplicación positiva y la composición se apoyan en la evidencia previa.
[Sesión en 8080](http://127.0.0.1:8080/?session=91bffb17-35d1-4557-be11-3914b23aca75#dialogue) ·
[Chromium](../.runtime/mvp-general-development/expanded-interactive/fase-04-integracion-e2e-20261129/maplibre-readback.json) ·
[Geometría offline](../.runtime/mvp-general-development/expanded-interactive/fase-04-integracion-e2e-20261129/geometry-diagnostic.json) ·
[Reproducción del monitor](../.runtime/mvp-general-development/expanded-interactive/fase-04-integracion-e2e-20261129/visual-monitor-replay.json).

#### Fase oficial 4 · Línea base observada y presupuesto visual provisional

| Tramo de la consulta | Tiempo transcurrido | Medición interna |
|---|---:|---|
| Qwen textual | 118,17 s | Carga 0,34 s, TTFT 45,90 s, 48 tokens, generación 63,15 s y decode 2,73 tokens/s |
| CrossText2Loc | 35,03 s | Activos 0,163 s, carga 4,819 s, codificación 0,298 s y 1.671 cosenos en 0,003 s. Pico CUDA asignado 524 MB |
| F5.3 y OSM | 277,39 s | Carga 0,32 s, TTFT 166,80 s, 174 tokens, generación 218,65 s y decode 3,34 tokens/s. Camino geométrico neutro 0,001 s |
| Mapillary y gate visual | 228,51 s | Adquisición 10,04 s, diez descargas y 1.187.794 B. Verificación de pesos 8,53 s, carga 0,50 s y generación 176,64 s para 13 tokens |
| Total hasta la detención | 659,10 s API · 659,27 s navegador | Seis transiciones persistidas y cinco recibidas en directo por el navegador |

El gate registró RSS pico de 17,70 GB, PSS de 17,62 GB en la muestra más
alta y `memory.peak` de 1,21 GB para el cgroup. F5.3 registró máximos
muestrales de 15,11 GB RSS, 8,05 GB PSS y 1,13 GB en `memory.current`.
CT2L registró hasta 1,12 GB de `memory.current`. Los valores tienen
contabilidades distintas. La traza conserva PSI y reclaim. La muestra
que motivó la parada conservaba PSI global `avg10` de 0 y carecía de
contabilidad local por el cierre. Los recibos acreditan liberación de
los cuatro cgroups. Quedan por medir TTFT visual, el desglose de
procesamiento fotográfico y transferencia CPU/GPU, la telemetría
completa del primer Qwen y el coste de veredictos en una consulta nueva.

El límite ordinario se aplica a **toda la consulta**. La adquisición
empieza en el Top-10 de la ronda CT2L vigente. Escoge como máximo una
vista de un candidato antes del gate. Los claims admitidos después de
deduplicación se limitan a cuatro por consulta. El lote de hasta cuatro
tareas por imagen agrupa carga del worker; los veredictos se generan
por claim. El alcance visual máximo es 1/50 de la reserva, o 2 %, y 1/10
del conjunto de adquisición. Si el gate rechaza la vista, la cobertura
efectiva puede ser cero. La selección prioriza cámara dentro de la celda,
distancia al polígono y rango, con desempate estable por ID. Esa selección
atribuye evidencia de modo asimétrico. Solo el candidato observado puede
ganar bonificación visual. Los demás conservan su puntuación de entrada
y pueden cambiar de posición por desplazamiento. Los 50 IDs se conservan.
Se mantienen CPU BF16 provisional, `original_beta_0.1` y los 48 veredictos
CUDA en su expediente separado.

Para las 400 ejecuciones, la primera prioridad operativa es medir
amortización de arranque y guardas, reutilización de E0 con identidad
acreditada entre brazos y reutilización de F5.3, fotografías, gate o
veredictos compatibles. Repetir 400 E0 al tiempo observado de 153,20 s
equivaldría a unas 17,0 h. Ejecutar 50 E0 compartibles equivaldría a
unas 2,1 h para esa etapa, antes de turnos. F5.3 a 277,39 s en 200
activaciones serían unas 15,4 h. Mapillary y gate hasta el punto medido
en 200 activaciones serían unas 12,7 h antes de veredictos, si todas las
entradas alcanzaran ese punto. Son proyecciones de un recorrido y no
estimaciones de precisión ni latencias congeladas. El prefill domina el
tramo generativo. Se prioriza medir reutilización de procesamiento visual
antes de considerar residencia o lotes. Se conservan las guardas y el
mismo checkpoint.
[Línea base y recibos](../.runtime/mvp-general-development/expanded-interactive/fase-04-integracion-e2e-20261129/baseline.json).

#### Fases oficiales 4 y 5 · Panel de seis vistas y B-11

Se compararon nueve y seis vistas de H26 con el procesador original, sin
cargar pesos. El panel de seis conserva dos fotos en cada intervalo
1–3, 4–6 y 7–10, seis secuencias distintas y al Top-10 completo como
conjunto considerado. El panel original tiene nueve fotos de ocho
secuencias. La regla se fijó por pose, distancia y diversidad de
secuencias. El expediente separado conserva los hashes, la plantilla,
la contabilidad, los criterios de calidad de pregunta y un máximo
propuesto de 12 min para una eventual Q1.

| Medida | Nueve fotos | Seis fotos |
|---|---:|---:|
| Candidatos considerados | 10 | 10 |
| Candidatos con foto | 9 | 6 |
| Tokens visuales | 2.580 | 1.680 |
| Tokens totales de entrada | 3.236 | 2.347 |
| Tensor de píxeles | 48,55 MB | 31,61 MB |
| KV BF16 teórico al final del prefill | 185,57 MB | 134,59 MB |
| Una proyección MLP BF16 teórica sin bloques | 122,61 MB | 88,92 MB |

El procesador oficial verificó forma y orden. El contrato operativo
`B_adaptive` exige al menos nueve vistas y rechaza este panel. La reducción
del 34,9 % de tokens visuales y 27,5 % de contexto no acredita el margen
necesario de prefill en la PGX compartida. La proyección MLP de un bloque
completo de 512 tokens tiene el mismo tamaño en ambos paneles. No hay
mediciones de TTFT, memoria durante inferencia ni calidad de Q1 para seis
vistas. B-11 sigue abierto y la validación autónoma Q1–Q3 queda condicionada
a una configuración acreditada. Se conserva el diseño de 50 ubicaciones,
ocho variantes y 400 ejecuciones, con paneles y presupuesto visual aún
provisionales.
[Protocolo de desarrollo](../.runtime/mvp-general-development/fase-05-paneles-dq-20261129/protocolo.json) ·
[Medición del procesador](../.runtime/mvp-general-development/fase-05-paneles-dq-20261129/processor-study.json).

### 2026-11-29 — Reanudación visual y validaciones de desarrollo

#### Fase oficial 4 · Consulta real completada en 8080

La consulta `91bffb17-35d1-4557-be11-3914b23aca75` alcanzó
`completed / DIALOGUE_DISABLED`. La recuperación autorizada ligó por hash
el terminal anterior, su liberación y la selección fotográfica a una única
operación sucesora. Se reutilizaron Qwen E0, los 1.671 cosenos, Top-50, Top-10,
el terminal OSM y los JPEG seleccionados. El gate previo sigue registrado
como `STOPPED_MEMORY`. El nuevo gate produjo `ACCEPT` y el worker de claims
persistió un `supported` y un `unverifiable`. Los dos procesos salieron con
código 0. El monitor observó `exited` y los recibos documentan postflight
conforme, cgroups retirados y liberación de StageLease.

OSM aplicó fallback exacto de CT2L. El VLM puntuó una vista y dejó neutros
los otros 49 candidatos. El candidato evaluado ya era primero y recibió
un ajuste visual de 0,0333 con `original_beta_0.1`. El orden de los 50 IDs
se mantuvo y se persistieron los componentes de puntuación. Se reprodujo
el evento SSE final con `Last-Event-ID`. Chromium leyó E0 y Final con
10 celdas y dos grupos MapLibre. Los expedientes históricos conservaron
sus SHA-256. [Sesión en 8080](http://127.0.0.1:8080/?session=91bffb17-35d1-4557-be11-3914b23aca75#dialogue) ·
[Recibos y línea base](../.runtime/mvp-general-development/expanded-interactive/fase-04-reanudacion-visual-20261129/baseline-completed.json).

| Tramo | Tiempo observado |
|---|---:|
| Qwen textual | 118,17 s |
| CrossText2Loc exhaustivo | 35,03 s |
| F5.3 y OSM | 277,39 s |
| Adquisición Mapillary original | 10,04 s |
| Gate visual supervisado, ventana muestreada | 258,47 s |
| Worker de dos claims, ventana muestreada | 342,68 s |
| Generación de los dos veredictos, incluida en el worker | 162,15 y 164,05 s |
| Sucesor visual hasta persistencia y SSE, con preflights | 651,51 s |
| Recorrido válido con fotos reutilizadas | 1.082,20 s |
| Recorrido válido sumando la adquisición medida | 1.092,24 s |

La medición parcial previa de 659,10 s sigue identificada. El tiempo de
calendario fue 2.337,92 s con la detención, la pausa operativa y el gate
anterior. El recorrido reconstruido mide la suma de tramos admitidos de
la misma consulta. Quedan sin aislamiento fino el TTFT visual y el coste
de persistencia y supervisión dentro de sus tramos. Para las 400 ejecuciones,
los tiempos de esta consulta proyectan 17,0 h para 400 E0 o 2,1 h con
50 E0 de identidad compartible, 15,4 h para 200 activaciones OSM y 36,8 h
para 200 activaciones visuales con una vista y dos claims. Son escenarios
de desarrollo que dependen de la cobertura, la caché y el trabajo adicional
de DialogueVPR.

#### Fase oficial 4 · Vocabulario F5.3 y fuentes independientes

La prueba real aislada usó Qwen3-8B, el prompt compacto v3 y la misma
imagen Transformers 5.9.0. Se montaron en solo lectura los paquetes
locales LM Format Enforcer 0.11.3 e interegular 0.3.3. La adaptación
del import a Transformers 5.9.0 se limitó a una copia sellada por
hash. `prefix_allowed_tokens_fn` restringió la generación con el JSON
Schema compacto y sus enumeraciones. El tokenizer real aceptó tres
ejemplos y bloqueó seis, incluidos `around`, `tree_row`, `feature` y
`at_end`, con cero inferencias offline. Esta vía evita una gramática
duplicada y aprovecha el contrato existente.

La inferencia única produjo 161 tokens y EOS, con TTFT de 154,94 s,
49,07 s de decode y postflight conforme. Superó los validadores
automáticos literal y estructural. La relación propuesta `next_to` para
«alrededor» quedó como `unverifiable`, sin peso. El mismo literal de
contención produjo dos decisiones elegibles con selectores distintos
porque Qwen etiquetó «plaza» como nombre genérico. Queda por calibrar
la deduplicación de alcances coincidentes y el control de relaciones
semánticas antes de promover la configuración. La verificación regional
offline dio 50 estados `unverifiable` para el selector nominal de Qwen y
cuatro soportes para la fuente determinista. [Compatibilidad](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/decoder-check.json) ·
[Resultado y recibos](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/validated-result.json) ·
[Geometría de ambos selectores](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/constrained-geometry.json).

El híbrido ordinario construía el claim literal, pero condicionaba su
unificación a la validez de Qwen. La variante offline de fuentes
independientes conserva el rechazo íntegro del modelo y admite solo el
claim determinista que supera por sí mismo los validadores existentes.
El caso original conserva la cita y el intervalo Unicode con 4 de 50
soportes geométricos archivados. Los controles de corrección, negación y
JSON inválido mantienen sus reglas. La decisión de adoptar esta política
sigue pendiente. [Propuesta](DECISIONS.md#2026-11-29--admisión-independiente-de-las-fuentes-f53).

#### Fases oficiales 4 y 5 · Optimización y comparación visual

La optimización experimental reutiliza el encoder de la misma foto en
el worker de claims CPU BF16. Comprueba igualdad de tensor y rejilla,
limita la caché a una foto, conserva el prefill de cada claim y no
retiene modelos entre operaciones. En el runtime exacto, una configuración
Qwen3-VL sintética obtuvo igualdad exacta de logits y tokens en tres
generaciones, con una reutilización y una recodificación al cambiar
los píxeles. En el perfil 8B real, una foto y dos claims reprodujeron
exactamente los dos veredictos nativos. El tiempo de inferencia sumado
bajó de 326,21 a 267,98 s (17,85 %) en este par. Hubo una codificación y
una reutilización, RSS pico de 17,71 GB y postflight conforme. El primer
contenedor de calibración falló en el montaje OCI antes de arrancar
el worker. Su recibo acredita cgroup ausente y StageLease liberado.
El montaje corregido pasó la sonda sin inferencia antes de la única
comparación real. [Prueba sintética](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/check-feature-reuse.json) ·
[Reconciliación previa](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse/reconciliation.json) ·
[Comparación real](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse-verified-mount/comparison.json) ·
[Calibración del presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-del-presupuesto-visual).

#### Fases oficiales 4 y 5 · Una Q1 experimental de seis fotos

El perfil experimental `B_six_experimental` se preparó en una copia
aislada del runtime mediante el [parche de contrato](../scripts/dialogue_q1_six_profile.patch).
El [lanzador supervisado](../scripts/run_dialogue_q1_six.py) mantuvo DQ-Pilot,
BF16, SDPA y el prompt histórico. Conservó los diez candidatos y seleccionó
seis vistas de seis secuencias, dos por tramo de rango. El procesador
verificó 1.680 tokens visuales y 2.347 tokens de entrada total, frente a
2.580 y 3.236 del control. H26 conservó su SHA-256 y el contrato ordinario
mantiene el mínimo de nueve fotografías.

El preflight vivo y la validación sin inferencia pasaron con 97,41 GB
disponibles y PSI global `avg10=0`. El único worker verificó los pesos
en 12,62 s y cargó el modelo en 3,23 s. MemoryGuard lo detuvo por
`cgroup_memory_pressure` a los 67,71 s desde el inicio de la verificación
y 51,35 s después del marcador de generación. Los picos muestreados
fueron 18,14 GB de RSS, 15,39 GB de PSS y 8,61 GB de `memory.current`.
En la última muestra, el incremento PSI local fue 2.678 µs, con cero
reclaim directo atribuido al cgroup y deltas globales de 46.772 páginas
escaneadas y 20.956 recuperadas. El supervisor verificó salida por
señal 15, cierre del worker, cgroup retirado y StageLease liberado.

La traza llegó a generación y no registró primer token ni pregunta.
Este perfil no activó la instrumentación de fases condicionada a
las operaciones históricas de H26. Encoder, prefill textual y TTFT
quedaron sin desglose. La calidad de la pregunta queda censurada por
la guarda. B-11 sigue abierto y el diálogo simulado Q1–Q3 continúa
condicionado a un perfil viable. [Resultado y telemetría](../.runtime/mvp-general-development/fase-04-q1-seis-20261129/validated-result.json).


### 2026-11-29 — Consolidación de OSM, VLM y traza de DialogueVPR

#### Fase oficial 4 · Ruta ordinaria consolidada

La línea base funcional sin diálogo conserva la sesión
`91bffb17-35d1-4557-be11-3914b23aca75`. Sus tramos válidos, completados
por reanudación, suman **18 min 12 s** incluida la adquisición original
medida. **10 min 59 s** identifica la medición parcial histórica. Se
conservaron Qwen E0 real, 1.671 cosenos, Top-50, Top-10, terminal OSM,
foto admitida, gate `ACCEPT`, un `supported`, un `unverifiable`,
ranking persistido, SSE, diez celdas MapLibre, dos grupos, postflight
conforme y StageLease libre. La medición continua queda para un ensayo
de optimización ya justificado. [Línea base](../.runtime/mvp-general-development/expanded-interactive/fase-04-reanudacion-visual-20261129/baseline-completed.json).

La admisión Qwen y determinista se ejecuta de forma independiente. La
deduplicación compara turno, intervalo Unicode, literal, referente,
tipo y restricciones espaciales. Cuando el nombre asignado por Qwen
repite el término genérico de la misma mención indefinida, el selector
de clase representa el hecho canónico y la auditoría conserva ambos
selectores y fuentes. El verificador regional EPSG:25830 y STRtree
resuelve su geometría sobre los mismos cincuenta IDs. En la reproducción
offline, la salida válida quedó en un hecho puntuable tras deduplicar y
la salida inválida aportó solo el hecho determinista admisible. Ambas
reprodujeron cuatro soportes geométricos. «Alrededor» quedó sin peso,
y el control sin evidencias mantuvo el orden CT2L exacto. La
ponderación OSM continúa provisional. [Reproducción](../.runtime/mvp-general-development/expanded-interactive/fase-04-consolidacion-20261129/offline-verification.json).

El perfil F5.3 de 8080 monta el decodificador local sellado que produjo
161 tokens y EOS con Qwen3-8B original, CPU BF16, 8/1 y JSON Schema
compacto. El esquema permite omitir relaciones. La admisión semántica
sigue aplicando sus propios validadores. Las variantes previas conservan
sus expedientes. La reutilización del encoder de Qwen3-VL-8B-Instruct
está activa como perfil operativo candidato. Liga el JPEG, checkpoint,
procesador, resolución, transformación, dtype, configuración, tensor
de entrada y embeddings. Cada claim rehace su prefill. El par real
redujo 326,21 a 267,98 s, con un ahorro de 58,23 s (17,85 %) y dos
veredictos nativos idénticos. La identidad reforzada se comprobó en
una fixture BF16 de logits y tokens. [Perfil visual y límites](PHASE_VLM_VISUAL_RERANKING_PLAN.md#selección-acotada-del-runtime-cpu-bf16).

El relevo del backend propio verificó la lectura de ambas sesiones
desde 8080, el SSE final y los SHA-256 de los expedientes. Centro y
Retiro conservan 1.671 candidatos de 50 m, y D004 permanece disponible.
StageLease quedó libre. Chromium reprodujo E0 y Final con diez celdas
MapLibre y dos grupos, en lectura sin nuevas consultas. Pasaron 91
pruebas focalizadas en los adaptadores PGX y 42 en el backend. El relevo
no ejecutó inferencias ni realizó peticiones externas.
[Recibo del servicio](../.runtime/mvp-general-development/expanded-interactive/fase-04-consolidacion-20261129/service-verification.json) ·
[Lectura en Chromium](../.runtime/mvp-general-development/expanded-interactive/fase-04-consolidacion-20261129/maplibre-readback.json).

#### Fase oficial 4 · Decisión de B-11

La traza del worker CPU distingue carga, encoder, prefill textual y
primer token también para operaciones nuevas. Acopia RSS, PSS, memoria
del cgroup, PSI local y global, reclaim y forma, dtype y bytes de los
tensores visibles. El pico y la memoria anónima acotan el coste de los
temporales. El recibo adjunta el motivo del supervisor aunque la
generación quede censurada. Se validaron offline un final normal y
una parada antes de prefill y TTFT. El perfil de inferencia, el código
de MemoryGuard y las políticas de supervisor se conservaron.
[Traza offline](../.runtime/mvp-general-development/expanded-interactive/fase-04-consolidacion-20261129/offline-verification.json).

| Alternativa | Evidencia reutilizada y criterio de avance |
|---|---|
| Runtime residente con StageLease durante toda la residencia | Amortiza cargas tras una primera generación conforme. La carga CPU pasó en 3,23 s en el panel de seis. El primer prefill sigue condicionado por la presión local. La residencia requeriría postflight antes de Qwen y CT2L. |
| Híbrida CPU/GPU | Las transferencias y la materialización CUDA se detuvieron en DQ-Pilot. En GB10, ambos dispositivos comparten DRAM. Hace falta evidencia de que un mapa de capas evita la coexistencia de asignaciones bajo el mismo cgroup. |
| Materialización controlada | La lectura verificada y la carga CPU secuencial pasaron. Los ensayos redujeron temporales en fixtures y la prueba real siguió detenida antes del primer token. Hace falta una reducción medida del pico de prefill con pesos originales. |
| Estados intermedios | Reutilizar visión puede ahorrar codificaciones repetidas de un panel idéntico. Los nuevos rankings alteran fotografías y contexto, y la primera Q1 sigue requiriendo visión y prefill. Un caché KV compartido requeriría igualdad de prefijos y prueba de equivalencia. |
| Ventana reservada | Reduce competencia global. La última sonda tenía 97,41 GB libres y PSI global inicial cero, y se detuvo por presión del propio cgroup. Una reserva sería complementaria a una intervención que reduzca esa presión. |
| Otro entorno compatible | El requisito es un entorno disponible y autorizado con margen local acreditado, mismo checkpoint y perfil, y guardas reproducibles. No consta ese entorno. |

**B-11 permanece abierto.** Se mantiene B_adaptive con nueve fotos como
mínimo. El ensayo de seis vistas y toda su evidencia quedan en Fase 5.
H26 conserva E0, CLIP 125/300, 253 cosenos, Top-50, Top-10 y nueve
fotografías. La continuación autónoma requiere primero una alternativa
que cumpla el criterio anterior y una sola autorización delegada
vinculada a su plan. Una vez viable, el contrato del frontend deberá
recibir respuestas simuladas explícitas basadas en un testigo, con
abstención automática excluida y verificación completa hasta
`refinement_result/v1`, OSM, VLM y ranking final.

#### Fases oficiales 5 y 6 · Calibración y documentación

Se predeclaró una comparación acotada de una vista funcional frente a
hasta cinco vistas estratificadas en una reserva de desarrollo. El
presupuesto temporal desglosa las ocho variantes y conserva separadas
las mediciones reales, extrapolaciones y duraciones del diálogo y
de la respuesta humana aún por medir. H38–H61 siguen sellados y las
400 ejecuciones quedan pendientes. Se conservan las seis fases
oficiales y las rutas históricas del proyecto. [Calibración y presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#comparación-acotada-por-tramos).


### 2026-11-29 — Preparación del cierre de Fase 4

Se aceptan como operativas la ruta ordinaria sin diálogo, F5.3 restringido,
la admisión independiente y deduplicación OSM y la reutilización visual.
La línea base conserva **18 min 12 s acumulados por reanudación** y
**10 min 59 s** como medición parcial histórica. Una medición continua
requiere un recorrido justificado por un cambio de configuración o por
el cierre integral. Centro y Retiro conservan 1.671 candidatos en 8080,
la reserva Top-50, ambos K = 10 y el servicio de D004.

| Criterio oficial de cierre | Estado |
|---|---|
| OSM y VLM operativos | Aceptados en la ruta ordinaria. Sus parámetros científicos quedan en calibración de Fase 5. |
| Configuración reproducible y recursos seguros | Worker sellado, permisos delegados por operación y verificación de liberación bajo las guardas vigentes. |
| Backend y frontend ordinarios | SSE, MapLibre, persistencia y reanudación acreditados en el recorrido previo. |
| DialogueVPR y pipeline completo | Bloqueado por B-11. Falta el recorrido autónomo desde Q1, el paso del handoff y la validación integral con cancelación, reanudación y liberación. |
| Rendimiento | Línea base acumulada disponible. Alcance continuo pendiente de un recorrido nuevo justificado. |

#### B-11 · Decisión de ejecución

| Alternativa | Evidencia favorable y desfavorable | Requisito, coste y riesgo | Probabilidad cualitativa bajo las condiciones actuales |
|---|---|---|---|
| CPU BF16 en PGX | Hubo una Q1 CPU histórica conforme. En H26 se completó visión y el prefill se interrumpió. Con seis vistas tampoco hubo primer token, pese a 97,41 GB disponibles al inicio. | Requiere rebajar o aislar el pico efectivo del prefill de nueve vistas bajo la misma guarda. Recarga y prefill son baratos de preparar, pero otro intento equivalente consume recursos sin aportar una intervención. | Baja en PGX compartida con los perfiles ya probados. |
| CUDA en GB10 | La sonda CUDA fue compatible. Carga directa, secuencial y pinned se detuvieron durante materialización o transferencia. | Requiere margen probado para pesos y activaciones simultáneos. La DRAM unificada sigue acoplando las cargas. Coste alto de materialización y validación. | Baja en GB10. |
| Híbrida CPU/GPU | Una partición podría mover picos de un componente. Los intentos CPU→CUDA interrumpieron la transferencia. | Requiere un mapa de capas con prueba de coexistencia y de liberación. Coste alto de ingeniería con riesgo de copias simultáneas en la misma DRAM. | Baja con la evidencia actual. |
| Runtime residente | Permitiría amortizar las rondas siguientes. En el intento de seis vistas la carga duró 3,23 s y la detención llegó después. | Debe superar el primer prefill y conservar StageLease durante la residencia. Debe liberar antes de Qwen y CT2L de la respuesta. Reduce poco el coste causal observado a cambio de retener memoria. | Baja para resolver Q1. |
| Materialización controlada | Verificación y carga secuencial CPU con pesos originales acreditadas. Los recortes de temporales de MLP tuvieron resultados en fixtures, y el perfil real siguió detenido. | Hace falta una técnica que actúe sobre el pico del prefill completo con equivalencia BF16. Riesgo de aumentar latencia y coste de validación. | Baja con las intervenciones probadas. |
| Ventana realmente reservada en PGX | Puede reducir intermitencias globales. El último STOP fue por presión local de cgroup con PSI global inicial cero. | Coordinación y tiempo reservado con comprobación local. Puede complementar otra intervención con margen acreditado. | Baja por sí sola. |
| Otro entorno compatible con memoria de GPU dedicada | Es la opción que cambia el recurso causal plausible y separa la memoria del acelerador de la DRAM compartida. Falta acreditarla en un recurso disponible. | Requiere acceso autorizado a un entorno CUDA con margen de VRAM y RAM para pesos originales y prefill B_adaptive, checkpoint verificado, trazabilidad local, cgroup, StageLease, preflight y postflight. Coste de provisión y validación. La probabilidad sigue condicionada al margen medido. | Media si se cumplen los requisitos de capacidad y guardas. |

**Decisión.** Priorizar un entorno alternativo autorizado con GPU de memoria
dedicada. La intervención del usuario consiste en identificar y habilitar
un recurso compatible. En ese entorno se calificará el perfil original y
se sellará una única Q1 delegada, con nueve fotos como mínimo. H26, sus
artefactos y las guardas de la PGX quedan preservados. La respuesta
simulada se construirá desde observaciones de testigo ya delimitadas, se
etiquetará y se enviará por el contrato del frontend. Una Q1 conforme
permitirá seguir hasta Q2 y Q3 cuando proceda, con Qwen y CT2L exhaustivo
tras cada respuesta, cierre real, OSM, VLM, ranking, SSE y MapLibre.
La abstención automática permanece excluida.
[Parada del panel de seis](../.runtime/mvp-general-development/fase-04-q1-seis-20261129/validated-result.json) ·
[CPU histórica](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado) ·
[Transferencia CUDA](DQ_G1_PINNED_DIAGNOSIS.md#resultado-g1-pinned-v3-y-cierre-provisional).

#### Integración definitiva de los árboles Git

La referencia local `origin/main` en `f0666a0` tiene el mismo árbol que
`feature/integrated-app` en `3d409f7`. Es la base candidata para
integrar el trabajo pendiente. El `main` local está en `aad227e` y la
rama PGX en `70d740b`. Se localizaron 15 rutas de código,
configuración o pruebas con contenido diferente en ambos árboles
activos. El inventario separa los cambios coincidentes con diferencias
de base para preparar una reconciliación por archivo. Usar las rutas
vivas de 8080 para identificar el origen efectivo de FastAPI, MapLibre,
F5.3 y el worker visual. Preservar los parches de los workers y
sus activos externos mediante manifiestos.

Con autorización Git expresa, preparar una rama aislada desde la base
acreditada, incorporar los cambios operativos de los dos árboles,
resolver los solapamientos y confirmar el alcance con los recibos
existentes y las verificaciones que resulten afectadas. El inventario
es de solo lectura y excluye LaTeX, datos, pesos, credenciales y
expedientes locales. [Inventario Git](../.runtime/mvp-general-development/fase-04-preparacion-cierre-20261129/git-integration-inventory.json).


### 2026-11-29 — Piloto visual por tramos de Fase 5

El lote autorizado terminó en **39 min 29 s** de los **65 minutos**.
Usó la reserva CT2L archivada de la sesión ordinaria y dos claims
literales fijados antes de consultar los resultados. La referencia
funcional del rango 1 se reutilizó con identidad acreditada de foto,
checkpoint, prompts, generación y recibos. Hubo cuatro gates y
ocho veredictos nuevos, repartidos en ocho workers supervisados.
El mismo veredicto físico se proyectó a los brazos que lo compartían.
Se mantuvieron Qwen3-VL-8B-Instruct original, CPU BF16, pesos
verificados, `original_beta_0.1`, StageLease y cero reintentos.
El piloto usó fotografías locales y cero llamadas a Data&AI.
[Plan sellado](../.runtime/mvp-general-development/fase-05-piloto-visual-65min-20261129/plan.json) ·
[Resultado y telemetría](../.runtime/mvp-general-development/fase-05-piloto-visual-65min-20261129/summary.json).

| Tramo | Candidatos elegibles por metadatos / con foto local | Rango y región | Gate | Claims admitidos en el ranking |
|---|---:|---|---|---|
| 1–10 | 8 / 4 | 1, Centro | `ACCEPT` archivado | 1 `supported` y 1 `unverifiable` |
| 11–20 | 5 / 2 | 19, Retiro | `ACCEPT` | 2 `unverifiable` |
| 21–30 | 6 / 1 | 30, Centro | `ACCEPT` | 0. El filtro de distancia al centro descartó la asociación |
| 31–40 | 9 / 3 | 35, Retiro | `ACCEPT` | 2 `unverifiable` |
| 41–50 | 5 / 1 | 41, Centro | `ACCEPT` | 1 `supported` y 1 `unverifiable` |

La revisión técnica por alias, con resultados nuevos ocultos durante
la revisión, coincidió en 5/5 gates y 10/10 veredictos nativos.
El brazo estratificado tuvo cinco fotos admitidas por gate y cuatro
asociaciones efectivas, **8 % del Top-50**, frente al 2 % funcional.
En el rango 30 la distancia fue 99,30 m a la superficie y 124,65 m al
centro. La asociación final exige 100 m al centro, de modo que sus dos
resultados nativos quedaron fuera de puntuación. El gate y los claims
de esa vista consumieron 8 min 53 s. Se conservó la selección original.
El brazo estratificado puntuó positivamente dos candidatos. El rango
41 ascendió al 39 y desplazó dos posiciones. Ambos brazos conservaron
el Top-10, sus dos grupos y la neutralidad de las fotos ausentes o
no elegibles. La reserva conservó los mismos cincuenta IDs.

La consulta carecía de un rótulo literal elegible. La equivalencia OCR
queda pendiente de un caso con texto observable y predeclarado. El
expediente OCR CPU previo se conserva junto con los 48 veredictos
CUDA en sus respectivos perfiles. Este piloto mide cobertura y
funcionamiento en una reserva de desarrollo. Sus desplazamientos carecen
de una referencia geográfica de evaluación.

#### Decisión sobre el presupuesto y el coste del VLM

Cinco vistas secuenciales fueron viables en esta reserva dentro del tope.
El perfil de cinco produjo cuatro asociaciones efectivas y conservó el
Top-10 de la referencia. La referencia funcional de una vista y hasta
cuatro claims sigue provisional. El siguiente cambio a evaluar consiste
en aplicar ambos filtros geométricos existentes antes de iniciar gate y
claims. El recibo identifica **8 min 53 s** de trabajo que ese control
previo habría evitado para esta reserva. La evidencia respalda
priorizarlo frente a ampliar el número de vistas.

Los cuatro workers nuevos de claims computaron una codificación y
reutilizaron una por foto. Se observaron 755,35 s de inferencia de los
gates y 1.279,38 s de inferencia de claims, aproximadamente el 85,9 %
del tiempo total. Las ocho verificaciones de pesos sumaron 67,97 s y
las cargas medidas 3,81 s. La residencia por sí sola ahorraría poco
si solo elimina el loader. El candidato posterior es una única carga
acotada para el gate y los claims compatibles por foto, con los prompts
y la condición `ACCEPT` actuales, reutilización visual con identidad
acreditada y StageLease hasta liberación. Un lote residente multivista,
el gate combinado y OCR requieren equivalencia demostrada antes de
cambiar el perfil. El ensayo actual empleó workers secuenciales.

Los máximos observados fueron 17,76 GB RSS, 17,73 GB PSS y 1,24 GB en
`memory.current`. Las trazas de fase registraron deltas nulos de PSI
local/global y reclaim directo en las ventanas de los workers. Los
ocho postflights fueron conformes y acreditaron cierre, cgroups
retirados y StageLease libre. H26 y la sesión de referencia conservaron
su SHA-256. La agregación y el resumen espacial offline de ambos
brazos se midieron por separado, en torno a 0,1 s.
[Recibo de ejecución](../.runtime/mvp-general-development/fase-05-piloto-visual-65min-20261129/execution.json).

#### Presupuesto actualizado de las ocho variantes

Las cifras de la tabla son **horas por 50 ejecuciones**. El escenario
funcional usa E0 de 153,20 s, OSM histórico de 277,39 s cuando está
activo y VLM de una vista y dos claims estimado en 603,32 s incluida
la adquisición histórica de 10,04 s. La estimación visual usa la
reducción medida del encoder en el par original. El escenario
estratificado proyecta **49 min 22 s de VLM con activos locales**,
sumando al nuevo lote el coste estimado de la vista reutilizada.
La adquisición futura de fotos adicionales queda por medir.

| Variante | Referencia funcional | Diagnóstico de cinco vistas locales |
|---|---:|---:|
| D0-O0-V0 | 2,13 | 2,13 |
| D0-O0-V1 | 10,51 | 43,27 |
| D0-O1-V0 | 5,98 | 5,98 |
| D0-O1-V1 | 14,36 | 47,12 |
| D1-O0-V0 | 2,13 + D | 2,13 + D |
| D1-O0-V1 | 10,51 + D | 43,27 + D |
| D1-O1-V0 | 5,98 + D | 5,98 + D |
| D1-O1-V1 | 14,36 + D | 47,12 + D |

D representa por variante 50 recorridos de una a tres rondas, con
costes separados de pregunta, Qwen E1–E3, CT2L exhaustivo, tiempos de
respuesta humana y persistencia. B-11 mantiene esas mediciones
pendientes. Los 200 recorridos con VLM activo proyectan **33,5 h de
VLM funcional** o **164,6 h** con cinco vistas locales en este
escenario. El coste de preflight y postflight está incluido en las
etapas observadas. Persistencia y SSE integral se aislarán en una
medición continua justificada.

#### Estado de calibración y condiciones de congelación

La sensibilidad OSM sobre los cuatro soportes ya acreditados y la misma
reserva dio 0, 9 y 11 posiciones modificadas con β igual a 0, 0,05 y
0,10. El Top-10 se conservó en los tres casos. La ponderación se
mantiene provisional hasta contar con resultados de desarrollo que
permitan distinguir mejora y regresión geográfica. Se comprobó el
agrupamiento de los dos rankings nuevos a 0 y 25 m. Ambos radios
conservaron dos grupos y seis aislados en este Top-10. Se conserva
0 m como referencia operativa y queda pendiente congelar el radio.
El panel DialogueVPR mantiene el mínimo operativo de nueve vistas y
su calibración depende de poder ejecutar el primer prefill.

La Fase 5 conserva 50 descripciones de 50 ubicaciones independientes,
las mismas en cada variante, con reparto provisional de 25 por
región y 8 cortas, 9 medias y 8 largas en cada una. Qwen textual y
CT2L exhaustivo son obligatorios. Los factores son DialogueVPR flexible,
OSM y VLM. N = 50, K_dialogue = 10 y K_output = 10. Las medidas son
Recall@K y GeoRecall@K. H38–H61 siguen sellados, los parámetros
científicos siguen en calibración y las 400 ejecuciones requieren
autorización expresa.


### 2026-11-29 — Encuadre 3D del Retiro y geometría antes del gate

#### Fase oficial 4 · MapLibre en 8080

Chromium reprodujo el recorte en 2D y 3D. El acceso Retiro fijaba zoom
16,75 sobre una posición interior. La transición a 3D conservaba el
zoom con pitch de 48° y bearing de 18°. El código aplicaba además
un mínimo de 16,25 y límites de navegación contraídos. El estado de
la cobertura del PMTiles comprobaba el viewport dentro del archivo.
Esa comprobación era diferente de medir el perímetro experimental
dentro de la pantalla.

La cámara utiliza los vértices de los polígonos de delimitación del
perfil validado de la API. Retiro mantiene su ámbito experimental,
Centro el suyo y el control de restablecimiento encuadra el conjunto.
Se verifica la proyección real tras aplicar pitch y bearing, con
márgenes para la barra de herramientas y los controles. El espacio
cartográfico de contexto puede ampliarse si el límite del viewport
impide centrar la geometría. El contorno usa un trazo con halo sobre
la cartografía vectorial y PNOA HD. Se conservan las celdas, los grupos
y la navegación posterior. El ámbito lógico de CT2L sigue siendo
Centro y Retiro con 1.671 candidatos. D004 conserva su ruta histórica.

El build y las tres pruebas focalizadas de frontend pasaron. Chromium
verificó Retiro 2D→3D→2D, zoom, desplazamiento, rotación, PNOA HD,
Centro, vista conjunta y D004. La validación se hizo en escritorio
y móvil con sesiones archivadas. El margen mínimo proyectado en 3D
fue de 89 px en escritorio y 52 px en móvil, con pitch de 48° en
ambas vistas y los tres marcadores del Retiro en pantalla. La activación
verificó el puerto 8080, StageLease libre y los hashes de las sesiones históricas. Cero
modelos iniciados en la validación cartográfica.
[Antes](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/before.json) ·
[Después](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/after.json) ·
[Activación](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/activation.json).

#### Fases oficiales 4 y 5 · Geometría y presupuesto visual

La adquisición conserva sus reglas de distancia al polígono,
compatibilidad espacial, orientación y deduplicación. Después
de fijar la selección y antes del gate, el worker comprueba también
los mismos requisitos de procedencia y distancia al centro que ya
usaba el plan multivista. Se aplican las condiciones existentes
y se conserva el orden y el presupuesto de selección. El filtro
funciona con las selecciones persistidas y conserva la verificación
posterior como control de admisión.

La reproducción offline de los cinco insumos sellados conservó
exactamente cuatro asociaciones y ocho veredictos admitidos. Omitió
la vista del puesto 30, clasificada a 99,30 m del polígono y
124,65 m del centro ante el límite vigente de 100 m. La operación
omitida había consumido **8 min 53 s** en gate y claims. Ese valor
es el ahorro potencial para esa entrada, derivado de los recibos
originales. Se mantiene el piloto de 39 min 29 s y su cobertura
efectiva del 8 %, cinco gates positivos, promoción 41→39, Top-10
estable y dos grupos. El movimiento es un resultado funcional de
desarrollo. La equivalencia OCR sigue pendiente y se combinará con
una futura prueba justificada con rótulo literal.
[Reproducción](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/geometry-replay.json) ·
[Piloto](../.runtime/mvp-general-development/fase-05-piloto-visual-65min-20261129/summary.json).

Se mantienen las proyecciones de 33,5 h para el perfil funcional
y 164,6 h para cinco vistas locales en las 200 ejecuciones con VLM.
Siguen en calibración. La generación y el procesamiento visual
explicaron el 85,9 % del piloto. El loader sumó 3,81 s, la verificación
de pesos 67,97 s y la supervisión tuvo su propio coste. La siguiente
opción de runtime es mantener el mismo modelo en un worker acotado
para ejecutar gate y claims de una foto. El gate recibe solo los
píxeles y los claims se ejecutan tras `ACCEPT`. Esto permitiría
compartir la codificación y los costes de arranque sin cambiar los
prompts, el preprocesamiento ni el límite de generación. Una carga
para varias fotos ampliaría la amortización, con mayor duración del
StageLease y requisitos de liberación por foto. Estos candidatos
requieren equivalencia de gate, veredictos y OCR, y comprobación
de picos y liberación, antes de adoptarse. Se conservan el encoder
por foto, N = 50 y el acceso a tramos fuera del Top-10 en calibración.
Quedan vigentes el checkpoint original y la separación del perfil
CPU BF16 respecto a los 48 veredictos CUDA.

### 2026-11-29 — Worker visual conjunto y preparación de Fase 5

**Fase 4.** El perfil optativo reúne gate y claims para una foto bajo un
solo worker supervisado. El gate recibe los píxeles y su prompt técnico.
Solo `ACCEPT` habilita los claims admitidos. La prueba CPU BF16/SDPA 8/1
reutilizó el JPEG y los recibos originales de una fixture de desarrollo.
El gate `ACCEPT/USABLE_SCENE`, el claim de presencia `supported` y el
OCR «Salida» `unverifiable` coincidieron byte a byte con su salida nativa
histórica. Este OCR comprueba la equivalencia del veredicto condicionado al
literal. Hubo una carga y una codificación, con dos reutilizaciones
del encoder. La comprobación del preprocesador posterior al ensayo
demostró igualdad exacta de todos los tensores al reconocer el lote
anidado de una imagen. La prueba real ejecutó tres preprocesamientos.
[Resultados y límites](EXPERIMENTS.md#2026-11-29--gate-y-claims-en-un-worker).

En la ruta optativa se aplica el filtro de geometría antes del worker
conjunto y se reusan los veredictos que coinciden con el plan físico
posterior. Una fixture del recorrido comprobó que una foto lejana no
llegaba al worker y que `REVIEW` no aportaba claims. La prueba real usó
una foto asociada por fixture técnica para la comparación nativa. El
recibo cartográfico ya validado conserva el perímetro completo del
Retiro en 3D, 48°, márgenes de 89 px/52 px, Centro, Retiro, vista conjunta,
D004, 1.671 candidatos y 8080. Los 8 min 53 s son ahorro potencial de
la reproducción histórica, con cuatro asociaciones y ocho veredictos
equivalentes. El perfil conjunto queda optativo. Se conserva la reserva
Top-50 y sigue provisional el presupuesto de vistas.
[Recibo de geometría](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/geometry-replay.json).

**Fase 5.** Se reutilizaron dos entradas OSM y un control de fallback.
Los tres rankings ampliados de desarrollo alimentaron el barrido
espacial en EPSG:25830. El ejecutor completó las 400 filas de software
en dos tramos y evaluó el cierre sellado. La inferencia definitiva
requiere la cohorte y el adaptador autorizados. La cobertura de métricas
geográficas OSM aún es cero para estos expedientes. Se mantienen las
políticas operativas y los tres factores del diseño 2³.
[Calibración y ejecutor](PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-offline-y-ejecutor-factorial).

### 2026-11-29 — Adaptador factorial real y condiciones de cierre

**Fase 4.** La comparación archivada de una foto y dos claims dio
644,95 s conjuntos frente a 696,79 s independientes, incluidos
preflight, carga y postflight. Los tres postflights fueron conformes.
La equivalencia nativa y los 51,84 s favorecen el conjunto en esa
carga acotada. El perfil ordinario separado conserva el menor pico
observado y más casos de estabilidad. La congelación y el presupuesto
visual quedan pendientes.
[Comparación temporal](EXPERIMENTS.md#comparación-temporal-con-los-dos-workers-archivados).

**Fase 5.** El [adaptador](../backend/atlas_api/factorial_adapter.py)
conecta los ocho brazos a las sesiones del catálogo ampliado. Probó
en aislamiento E0–E3, pausa y reanudación sin relanzamientos, handoff
OSM–VLM, falta de panel y fallo técnico. Se preparó el
[procedimiento de selección y referencia](PHASE5_GEOGRAPHIC_EVALUATION.md#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva),
con denominadores fijos. Los archivos de desarrollo H27, H28, H29,
H31, H33, H36 y H37 requieren autorización específica y verificación
de compatibilidad antes de medir precisión con el catálogo ampliado.
Los tres rankings ampliados sostienen análisis de cobertura y
agrupamiento. B-11 bloquea la calificación de los brazos DialogueVPR.
La campaña real permanece sin iniciar.
[Protocolo y lanzador](PHASE5_GEOGRAPHIC_EVALUATION.md#adaptador-del-runtime-ordinario) ·
[Plan offline y control de autorización](../.runtime/mvp-general-development/fase-05-adaptador-factorial-20261129/offline-validation-final.json).

### B-11 — Ficha del entorno CUDA alternativo

**Referencia histórica.** El titular confirma que dispone exclusivamente
de la GB10. La disponibilidad de equipo externo dejó de ser dependencia.

Se mantiene B_adaptive con nueve fotos como mínimo y se conserva H26.
La ficha define un recurso para una única Q1 delegada cuando el
usuario confirme su disponibilidad. El pico real de VRAM de nueve
vistas en una GPU de memoria dedicada queda por medir.

| Requisito | Valor y procedencia |
|---|---|
| VRAM | **GPU CUDA dedicada de clase 48 GiB, con al menos 32 GiB libres verificados.** Los pesos BF16 suman 16.584.414.544 B, aproximadamente 15,45 GiB. El resto debe alojar encoder, activaciones, KV, temporales y allocator. Una carga CUDA parcial en GB10 no midió el pico del panel completo. |
| RAM | Provisión estimada de **64 GiB como mínimo** y **96 GiB recomendados**. La referencia CUDA histórica exigió 40 GiB disponibles en preflight. El launcher CPU de PGX exigió 60 GiB. En el recurso elegido se acreditará el margen disponible con la política aplicable sin relajarla. |
| Plataforma | Linux con cgroups v2 y GPU de memoria dedicada con BF16 nativo. El perfil previo se registró en aarch64 GB10 con DRAM unificada. Un entorno x86_64 o aarch64 alternativo requiere calificar el binario y su backend CUDA. |
| Software de referencia | Python 3.12.3, PyTorch 2.11.0+cu130 con CUDA 13.0 y Transformers 5.9.0 efectivos en el manifiesto. El checkpoint declara Transformers 4.57.1. Verificar el driver compatible con CUDA 13.0, BF16 y SDPA en el equipo real. Fijar versiones y huellas de PyTorch, Transformers, tokenizers, accelerate, safetensors, Pillow, numpy, torchvision, psutil y jsonschema. |
| Modelo y almacenamiento | `graysonggg/dlgpr` revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, arquitectura Qwen2.5-VL, cuatro shards originales en solo lectura, manifiesto `a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2`. Presupuestar **40 GiB libres** para el modelo, runtime y recibos de una Q1, sin contar el catálogo completo. |
| Tiempo | Reservar **20–30 min estimados** para preflight, una Q1 y postflight. La Q1 CPU histórica de cuatro fotos midió 502,86 s de generación y 150,80 s de TTFT, con otro panel y entorno. Aún falta caracterizar la latencia en el recurso alternativo. |
| Seguridad y reproducción | StageLease durante todo el ciclo, MemoryGuard y cgroup con la política aplicable intacta, preflight vivo y postflight, una operación autorizada y cero reintentos. Pesos y fuentes sellados, inferencia local sin red. Recibos de fase, guardas y liberación. El acceso a modelos, fotos y expedientes requiere autorización para el entorno designado. |

La alternativa queda a la espera de la decisión del usuario. Se
preservan la PGX compartida, el servicio 8080 y los expedientes
históricos. [Manifiesto del runtime](../.runtime/mvp-general-development/native-ct2l-text-dq-phase-trace/config/dq_pilot14_gb10_runtime.json) ·
[Q1 CPU histórica](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado).

### Hito obligatorio — Publicación final en GitHub

**Dependencias.** Completar el desarrollo y la evaluación autorizada,
analizar resultados, preparar tablas, gráficas y documentación técnica.
Auditar el repositorio tras esos trabajos. Revisar scripts, pruebas,
archivos temporales, dependencias, configuraciones obsoletas,
artefactos redundantes y documentación duplicada. Preservar código,
pruebas vigentes, resultados científicos, procedencia, decisiones,
manifiestos, configuraciones reproducibles y sesiones históricas.
Presentar una propuesta antes de eliminar material. Organizar por
fases oficiales donde la arquitectura lo permita, actualizar imports,
rutas y referencias, y comprobar regresiones y el pipeline completo.

**Publicación.** Tras la reorganización y limpieza validadas, pedir
autorización expresa. Revisar `git status`, ramas, worktrees, cambios
pendientes y remotos. Verificar `.gitignore`, exclusión de secretos,
tokens, pesos, cachés, temporales y artefactos pesados, y conservar
licencias y atribuciones. Actualizar README, instalación y reproducción.
Preparar los commits y la PR final hacia `main`. Ejecutar CI, resolver
conflictos, integrar la PR y actualizar GitHub. Verificar que `main`
contiene la versión final reproducible.
[Inventario Git conservado](../.runtime/mvp-general-development/fase-04-preparacion-cierre-20261129/git-integration-inventory.json).

Este hito es obligatorio para cerrar el repositorio. Una vez completo,
avisar al usuario de que puede comenzar la memoria LaTeX y detenerse
antes de intervenirla. El diseño de 50 ubicaciones y ocho variantes
se mantiene. H38–H61 y las 400 ejecuciones siguen reservadas.

### 2026-11-29 — Optimización y presupuesto de rendimiento en GB10

**Fase oficial 4.** La prioridad vigente es aprovechar la PGX compartida.
Se verificó el servicio de 8080 en lectura y se conservaron 1.671 candidatos
con CT2L CUDA FP32. El adaptador ahora mide F5.3, filtro geométrico visual,
selección y reutilización fotográfica, gate o worker conjunto, veredictos
restantes y reranking. Pasaron 15 pruebas focalizadas. La sonda Qwen3
sintética BF16/SDPA pasó con pesos, logits y tokens iguales, y la
residencia de páginas pasó de 2.195 a 12 en los archivos temporales.
Calificación CUDA, aplicación al VLM y prueba Q1 permanecen pendientes.
La Q1 de desarrollo conserva la autorización condicional de un lanzamiento,
al menos nueve fotos, prompt y checkpoint originales, DQ56 y cero reintentos.
Si resulta conforme, las respuestas simuladas se etiquetarán y partirán
de observaciones de testigo sin GT ni datos privilegiados de candidatos.
La abstención automática permanece excluida.
[Intervención y secuencia](EXPERIMENTS.md#fase-4--hardware-carga-y-diagnóstico).

**Fase oficial 5.** La referencia válida es **18 min 12 s acumulados
tras reanudación**, con diálogo desactivado. El parcial histórico de
**10 min 59 s** queda separado. La tabla CPU/CUDA distingue perfiles
archivados, operativos y censurados. Los escenarios de 400 filas con
cinco tramos visuales proyectan **165,89–223,36 h**, más el tiempo de
preguntas, adquisición del panel y espera de respuesta. B-11 y la
calificación supervisada CUDA siguen bloqueando los objetivos de
latencia completa. La campaña definitiva sigue pendiente.
[Comparación](EXPERIMENTS.md#fase-5--comparación-cpucuda-y-reloj-del-recorrido) ·
[Escenarios](PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos).

### 2026-11-29 — Calificación CUDA y preparación factorial

**Fase oficial 4.** Se preparó y ejecutó una sola carga del checkpoint
Qwen3-8B original BF16 mediante lectura acotada, bajo autorización
delegada, StageLease y DQ56. El preflight de la unidad verificó cinco
shards y 399 entradas. El worker verificó el SHA del checkpoint e
inicializó CUDA BF16 en la GB10. DQ56 detuvo la materialización en el
primer shard por PSI global. La reconciliación verificó la retirada
del cgroup y liberó StageLease. El terminal sigue `STOPPED_MEMORY`.
La inferencia pareada, F5.3 CUDA, el par visual y Q1 dependen de
evidencia nueva. B-11 sigue abierto con el mínimo operativo de nueve
fotos y la abstención automática excluida.
[Expediente técnico y postflight](EXPERIMENTS.md#2026-11-29--calificación-supervisada-de-la-carga-acotada-de-qwen3-8b).

**Fase oficial 5.** Se cotejaron solo H27, H28, H29, H31, H33, H36 y
H37. Los siete puntos nominales caen en Centro, con precisión desconocida
y rankings en D004. Queda acreditada la cobertura nominal, con 0/7
parejas elegibles para Recall/GeoRecall en Centro–Retiro. Las calibraciones
descriptivas OSM, VLM y de agrupamiento se conservan. El usuario confirmó
8 cortas, 9 medias y 8 largas por zona. El adaptador ordinario conserva
las ocho variantes, los cuatro estados de cierre y el registro de
reanudación ya verificado. Se reutilizó el recibo de validación.
Los presupuestos de 165,89, 184,44 y 223,36 h se mantienen como
proyecciones sin los costes adicionales de DialogueVPR.
[Cotejo y procedimiento](PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración) ·
[Recibo del adaptador](../.runtime/mvp-general-development/fase-05-adaptador-factorial-20261129/offline-validation-final.json).

**Fase oficial 6.** Los hitos de documentación técnica, tablas, gráficas,
reorganización, limpieza autorizada, reproducibilidad, PR, integración
en main y actualización de GitHub siguen ligados al cierre experimental.


### 2026-11-29 — Observador Codex desatendido para el factorial

**Fase 5.** La campaña se identifica como evaluación con observador simulado
informado por evidencias de referencia. Se conserva la matriz de 400 filas y
su distribución confirmada. El [adaptador](../backend/atlas_api/factorial_adapter.py)
entrega Q1–Q3 al [servicio aislado](../src/tfg_phase0/factorial_observer.py),
valida y persiste el literal y usa la transición ordinaria. La caché exige
identidad de pregunta, aclaraciones, contexto, lugar, evidencias y
configuración. Se probaron la reanudación antes de enviar una respuesta
persistida, la separación de campos, los fallos técnicos y la reutilización
entre variantes. Dos sondas reales de Codex CLI con evidencia sintética produjeron
respuestas respaldadas y declararon las aclaraciones que no podían confirmarse.
La segunda recorrió el socket y la caché. Cero llamadas a la API Data&AI. [Protocolo operativo y presupuesto](FACTORIAL_SIMULATED_OBSERVER.md) ·
[Pruebas y mediciones](EXPERIMENTS.md#2026-11-29--validación-acotada-del-observador-simulado).

**Fases 4 y 5.** La GB10 sigue como primera opción. B-11 permanece abierto.
El runtime ampliado aún detiene la etapa de pregunta mediante
`DIALOGUE_RESOURCES_UNQUALIFIED`. Una lectura puntual mostró la GPU libre
de procesos de cómputo, PSI promedio cero y swap disponible 0 MiB. La última
parada supervisada sigue siendo la evidencia de referencia. La siguiente
intervención debe acreditar margen de materialización Qwen3-8B y
Qwen3-VL-8B y prefill de DQ-Pilot bajo DQ56 con el panel operativo original.
La calificación del observador con dos cuentas en el entorno definitivo,
la cohorte, la calibración, la congelación y los permisos siguen pendientes.
Las 400 filas definitivas quedan pendientes y H38–H61 permanece sellado.

**Fase 6.** Tablas, gráficas, documentación, auditoría, reorganización,
limpieza autorizada, PR, integración y actualización de GitHub dependen
del cierre experimental. La memoria LaTeX queda reservada al usuario.


### 2026-11-29 — ATS en GB10 y decisión de B-11

**Fase oficial 4.** La GB10 sigue siendo primera opción. Las tablas de
páginas del host permitieron mapear los pesos originales BF16 mediante
ATS/DLPack sin adjudicar una segunda copia al allocator CUDA. Qwen3-8B
completó un prefill de 22 tokens en 3,58 s con 399 tensores originales
y liberación conforme. Qwen3-VL-8B completó el gate de la misma foto y
prompt que el CPU archivado. Registró 6,75 s de generación frente a
186,96 s del par CPU y la misma decisión estructurada. El candidato de
optimización permanece en desarrollo. El par Qwen E0 de 472 tokens devolvió la misma reformulación nativa,
con 10,16 s CUDA frente a 63,15 s CPU. Se requieren pares estructurados
de Qwen F5.3 y turnos posteriores y pares de claims/OCR multivista para cambiar las
configuraciones operativas. CrossText2Loc sigue CUDA FP32.
[Mediciones y recibos](EXPERIMENTS.md#2026-11-29--carga-ats-y-calificación-supervisada-en-gb10).

**B-11.** La única Q1 ATS con el panel H26 completo de nueve fotos
registró el fin del encoder y del prefill en 1,65 y 3,43 s desde sus
respectivos inicios. DQ56 registró una parada por PSI global antes
del primer token observado. La reconciliación confirmó la liberación
del cgroup y StageLease. La entrada, el prompt, BF16/SDPA, el panel
B_adaptive y el Top-10 se conservaron. H26 histórico sigue en E0.
La continuación Q2/Q3, el observador y el handoff permanecen bloqueados
por la ausencia de una Q1 válida.

**Siguiente recurso para DQ-Pilot.** Calificar una GPU CUDA dedicada
ya disponible de clase 48 GiB, con al menos 32 GiB libres verificados
y 96 GiB de RAM recomendados. El entorno contará con CUDA y PyTorch
compatibles, BF16/SDPA nativos y cgroups v2. DQ56, StageLease y los
preflight/postflight se portan y califican para ese equipo antes de
la única Q1. Se preservan checkpoint, prompt y entradas. Falta
identificar un recurso existente y con acceso autorizado. La orden de
GB10 para Qwen3-8B, Qwen3-VL-8B y CT2L permanece vigente. La opción
residente y los lotes aportan amortización tras acreditar un primer
recorrido y liberación entre procesos. Los runtimes alternativos
necesitarían demostrar la equivalencia de BF16/SDPA, generación y
contratos. [Especificación del recurso](#b-11--ficha-del-entorno-cuda-alternativo).

**Fase oficial 5.** El ejecutor admite corte nocturno con un tiempo
para cerrar la etapa actual. Se probó pausa, reanudación sin relanzar
y cancelación de una etapa propia. El marco peatonal reproducible registra 50 plazas y una criba preliminar
de 166 puntos en Centro y 93 en Retiro a 100 m en EPSG:25830.
Se fijaron también los estratos, semilla, precisión de GT y régimen de
reservas. [Marco de selección](EXPERIMENTS.md#marco-osm-y-plazas-de-adquisición).
La entrega de 50 expedientes reales, las referencias de calibración
y las dos cuentas definitivas siguen pendientes. El presupuesto
conserva 165,89–223,36 h más diálogo. A ocho horas netas son
21–28 noches como parte modelada. Las tarifas oficiales y dos sondas
previas mantienen la extrapolación de 395–397 créditos para
600 llamadas similares de Codex. La cuota de la cuenta definitiva sigue
pendiente. Los 400 recorridos quedan pendientes y H38–H61 permanece
sellado. [Método y escenarios](PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos) ·
[Operación nocturna](FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada).

### 2026-11-29 — Integración textual CUDA y calificación visual por tramos

**Fase oficial 4.** Qwen3-8B ATS quedó integrado como elección explícita
del runtime ordinario. La prueba E0 archivada conserva 6,22× en
generación e igualdad nativa. Tres nuevas operaciones de E1–E3
pasaron supervisión, persistencia y liberación. E1 y E3 coincidieron
con las salidas CPU y E2 conservó la revisión. F5.3 CUDA completó
generación restringida en 22,92 s, con una diferencia en un referente
sujeto a revisión. DQ56 detuvo el terminal por indisponibilidad de
telemetría en el cierre. F5.3 conserva CPU restringido hasta obtener
una calificación CUDA conforme. El servicio 8080 sigue operativo con
1.671 candidatos. CrossText2Loc conserva CUDA FP32 y se preservan
H26, D004 y el sellado H38–H61.
[Medidas y recibos](EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

**Fase oficial 4, VLM.** El gate archivado conserva 27,70× en su
tiempo de generación. El worker conjunto comparable pasó en 46,49 s
supervisados, frente a 644,95 s conjuntos y 696,79 s separados en
CPU. La prueba residente tomó 78,79 s y mantuvo las cuatro vistas
admisibles de cinco tramos, sus ocho claims, las puntuaciones y el
ranking Top-50. El filtro geométrico excluyó la quinta vista.
Los perfiles visuales CUDA siguen en desarrollo. La ruta ordinaria
requiere calificación de su ejecución completa y congelación.

**B‑11.** La última telemetría acredita 729 tensores originales,
nueve fotos, encoder y prefill completados y STOP por PSI global
antes del primer token. Cgroup retirado y StageLease liberado.
La muestra carece de presión local atribuible a una nueva
intervención con suficiente respaldo. Sigue bloqueada la Q1
de DQ-Pilot en GB10. La siguiente prueba queda vinculada a un
equipo autorizado con GPU CUDA dedicada de 48 GiB, 32 GiB libres
verificados y 96 GiB de RAM recomendados. [Ficha del equipo](#b-11--ficha-del-entorno-cuda-alternativo).

**Fase oficial 5.** El presupuesto modelado pasa a **31,70 h, 38,40 h
y 68,36 h**, más los costes pendientes de DialogueVPR y cuota o
latencia definitiva de Codex. La parte modelada ocupa 4, 5 y 9
noches de ocho horas. Las **165,89–223,36 h** quedan como referencia
histórica. Se conservaron 25 plazas por región, con 8 cortas, 9
medias y 8 largas. El cotejo local dejó 0/50 expedientes admitidos.
El observador incorpora un control de cuota y presupuesto que
exige la cuenta definitiva y la verificación de acceso al GT privado.
Sigue provisional la proyección de 395–397 créditos. La ejecución
independiente exige evidencias reales, calificación integral,
calibración y congelación. Las 400 ejecuciones siguen pendientes.
[Tablas por variante](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-factorial-con-los-pares-cuda-de-desarrollo) ·
[Observador](FACTORIAL_SIMULATED_OBSERVER.md).

**Fase oficial 6.** Se mantienen los hitos de análisis, tablas y gráficas,
documentación técnica, reorganización, limpieza autorizada,
reproducibilidad, PR final, integración en main y actualización de GitHub.
La autorización de publicación se recoge en su hito.

### 2026-11-29 — Perfiles CUDA ordinarios y consulta de calificación

**Fase oficial 4.** El runtime ordinario admite `ATLAS_QWEN_TEXT_PROFILE=gb10_ats`
y `ATLAS_INTERACTIVE_VLM_PROFILE=gb10_ats_joint`. El VLM prepara el lote
tras el filtro geométrico y usa una sola carga del checkpoint original en
CUDA BF16 y SDPA. Reutiliza el encoder y el preprocesamiento por vista.
Cada gate precede a sus claims. Se mantienen `original_beta_0.1`, la reserva
Top-50 y el fallback al ranking anterior cuando la evidencia es insuficiente.
`ATLAS_INTERACTIVE_VLM_MAX_VIEWS` fija el límite operativo, provisional hasta
la calibración. El puerto CUDA enlaza resultados, hashes y postflight al
plan ordinario. Se validaron offline los contratos de cinco vistas archivadas.

La única consulta H33 de desarrollo en 8080, con DialogueVPR desactivado,
cerró en `STOPPED_MEMORY` a los **58,50 s** desde el POST. La generación
CUDA de Qwen3-8B duró **18,74 s** y finalizó antes de que se perdiera
telemetría durante su cierre. La API persistió el terminal y SSE permitió
recuperarlo. Quedó acreditada la liberación de recursos. El flujo no alcanzó
CT2L, F5.3, OSM, adquisición fotográfica ni VLM. Se restauraron los perfiles
CPU del servicio. La selección CUDA sigue disponible y pendiente de
calificación en una consulta que llegue al ranking final.

El monitor de cierre acota la carrera entre systemd y el muestreo DQ56.
Solo admite volver a tomar telemetría final si desapareció el cgroup propio
y se verificó la salida limpia de la misma unidad. La guarda conserva sus
umbrales y el postflight independiente sigue siendo obligatorio. La
corrección cubrió offline los casos de telemetría global ausente, worker
vivo, OOM, cgroup todavía presente y guarda final adversa. Se incorporó
al puerto textual, al nuevo VLM y a futuros ensayos F5.3 delegados. F5.3
continúa en CPU restringido y ambos terminales históricos permanecen
detenidos. La consulta cuenta como el único intento. Se mantiene B-11
abierto con la ficha de la GPU dedicada y sin otra Q1 en GB10.
[Recibos y diagnóstico](EXPERIMENTS.md#2026-11-29--consulta-ordinaria-con-los-perfiles-cuda).

**Fase oficial 5.** Se preparó la ficha de recepción de las 50 plazas
existentes y se enlazó su inventario regional fotográfico al sello del
marco. Siguen **0/50** expedientes admitidos y **0/7** pares elegibles
para calibración geográfica ampliada. Se consolidó la sensibilidad
descriptiva de OSM y agrupamiento. Siguen abiertos el presupuesto
visual, el reranking y la congelación metodológica. Queda por acreditar el
cierre con los dos UID definitivos, el GT privado y la cuota y presupuesto
asignados a Codex. Los escenarios parciales **31,70 / 38,40 / 68,36 h** y
el histórico **165,89 / 184,44 / 223,36 h** siguen vigentes como
proyecciones de sus componentes. Los **395–397 créditos** siguen
siendo estimados. Se mantienen sellados H38–H61 y la evaluación final
de 400 ejecuciones sigue pendiente.
[Recepción, calibración y presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#recepción-de-evidencias-y-estado-de-calibración-tras-la-consulta-cuda).

### 2026-11-30 — Frontend de memoria desplegado y calificación CUDA interrumpida

**Fase oficial 4.** Se desplegó en 8080 la compilación del aviso de
memoria. Chromium verificó el aviso histórico, recarga, persistencia,
replay SSE y el orden de un ranking archivado de diez resultados.
La única F5.3 CUDA delegada llegó al primer token y cerró en
`STOPPED_MEMORY` por presión PSI global repetida, con las 36 muestras
disponibles y liberación verificada. Los ensayos históricos mantienen
sus terminales. La rama de retirada limpia del cgroup quedó verificada
offline con MemoryGuard. F5.3 sigue en CPU restringido.

La única consulta H33 continua llegó a `PREFLIGHT_FAILED` en Qwen a
los 8,385 s. Se comprobó su terminal y replay SSE, con cero workers ML
lanzados y cero reintentos. El recibo solo conserva «Preflight no
conforme». Se amplió localmente el registro de criterios del preflight
interactivo para una calificación futura. 8080 recuperó sus perfiles
anteriores y conserva la compilación corregida. Qwen E0 CUDA (6,22×),
gate CUDA (27,70×), VLM conjunto CUDA (46,49 s), VLM conjunto CPU
(644,95 s) y multivista CUDA (78,79 s para cuatro vistas) mantienen
su evidencia parcial. CrossText2Loc sigue CUDA FP32 y OSM sigue CPU.
La selección CUDA de Qwen y VLM queda disponible para desarrollo,
con CPU como elección explícita. B-11 sigue abierto en GB10, con
el panel H26 original de nueve vistas y D004 preservados. Se mantiene
la alternativa de 48 GiB de VRAM, 32 GiB libres y 96 GiB de RAM
recomendados. [Resultados y recibos](EXPERIMENTS.md#2026-11-30--corrección-de-cierre-dq56-y-calificación-cuda-ordinaria).

**Fase oficial 5.** Se cotejó la cobertura fotográfica de los 259 puntos
preliminares sin reasignar las 50 plazas ni abrir H38–H61. Siguen 0/50
expedientes admitidos. El procedimiento combina fuentes autorizadas,
verificación de posición, precisión y orientación, y cotejo literal.
Se propone evaluar textos sintéticos basados en evidencias en una
cohorte independiente de calibración y recabar aprobación antes de
usarlos en la cohorte definitiva. Se consignaron los costes por
variante y los componentes pendientes de DialogueVPR y Codex. Las
proyecciones parciales siguen en 31,70 / 38,40 / 68,36 h y el presupuesto
de Codex en 395–397 créditos provisionales. Faltan las cuentas
definitivas, prueba efectiva de aislamiento, cuota, asignación
presupuestaria y acceso autorizado a expedientes. Los objetivos de
rendimiento quedan abiertos. [Expedientes y presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#preparación-de-expedientes-con-fuentes-visuales-autorizadas) ·
[Dependencias del observador](FACTORIAL_SIMULATED_OBSERVER.md#dependencias-definitivas-pendientes-a-30-de-noviembre-de-2026).

**Fase oficial 6.** Los hitos de reorganización, limpieza autorizada,
validación reproducible, PR final, integración en main y actualización
de GitHub siguen pendientes. El cierre experimental requiere evidencia
de una consulta ordinaria válida y autorización antes de otro ensayo
en vivo. El inicio de la campaña queda pendiente de sus dependencias
y autorización.

### 2026-11-30 — Diagnóstico de admisión y preparación de la recogida

**Fase oficial 3.** Se verificaron los manifiestos activos, sus enlaces a
catálogo y embeddings y los hashes de las **1.671 imágenes cartográficas**
(1.120 Centro, 551 Retiro). Se propone conservar los bundles por región e
identidad bajo `data/processed/visual/madrid-centro-retiro-50m/`. La futura
reorganización debe cotejar los consumidores, el perfil de 8080, el montaje
de los workers y el rollback antes de retirar los originales. Los bundles
siguen en el expediente de ampliación. [Inventario y destino propuesto](../.runtime/mvp-general-development/cierre-tfg-20261130/galerias-fase-03.json).

**Fase oficial 4.** El preflight ordinario conserva localmente criterio,
valor, umbral, motivo, tiempos UTC, muestras, disponibilidad de memoria,
PSI, StageLease y cgroup. Se instrumentaron la preparación y la sonda del
puerto ejecutada por el supervisor inmediatamente antes del claim. Las
pruebas offline verificaron el rechazo por presión y memoria, sonda
interrumpida y lease ocupado. La consulta H33 histórica se conserva en
`PREFLIGHT_FAILED` a 8,385 s y cero workers ML. Su causa específica sigue
indeterminada. Se preparó una sola consulta integral H33 de desarrollo
con DialogueVPR desactivado, condicionada a preflight vivo favorable y
autorización específica vigente antes de enviar el POST. Cada etapa
mantiene sus comprobaciones y cero reintentos. [Plan pendiente](../.runtime/mvp-general-development/cierre-tfg-20261130/ejecucion-integral-pendiente.json).

Se conservan los perfiles seleccionables Qwen3-8B CUDA BF16/SDPA y CPU,
CrossText2Loc CUDA FP32, F5.3 CPU restringido, verificador OSM CPU y
Qwen3-VL-8B CUDA conjunto BF16/SDPA. B-11 sigue siendo el bloqueo prioritario
para Q1. La siguiente alternativa es una GPU CUDA dedicada de 48 GiB en
un equipo autorizado, con al menos 32 GiB libres y 96 GiB de RAM recomendados.

**Fase oficial 5.** Se prepararon seis fichas de calibración independiente,
tres por región, y la revisión por enunciado de textos sintéticos basados
en evidencias reales autorizadas. Faltan posiciones con precisión acreditada,
fotografías autorizadas y un revisor independiente. Siguen 0/7 referencias
históricas elegibles para métricas ampliadas y 0/6 expedientes de calibración
admitidos. Se consolidaron las 50 plazas y la criba de 259 puntos, de los
que 54 tienen una cámara a 25 m o menos. Los 50 expedientes siguen pendientes de asignación,
medición y recogida. El marco, el orden, los estratos y el sello se
verificaron. [Calibración y tabla por plaza](PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-independiente-con-descripciones-sintéticas).

El observador necesita dos UID definitivos y el grupo del socket, un
custodio con evidencias autorizadas y la prueba de aislamiento del GT
sobre esas cuentas. Solo hay una cuenta ordinaria local. También quedan
pendientes la cuota y la asignación de presupuesto. La proyección sigue en
395–397 créditos. Los escenarios de 31,70 / 38,40 / 68,36 h siguen siendo
parciales, con los costes pendientes de DialogueVPR y Codex consignados
por separado. Se mantienen sellados H38–H61. El factorial de ocho variantes,
400 ejecuciones, 200 con diálogo y hasta 600 respuestas queda pendiente de
los expedientes, calibración, congelación y autorización de campaña.
[Dependencias del observador](FACTORIAL_SIMULATED_OBSERVER.md#dependencias-definitivas-pendientes-a-30-de-noviembre-de-2026).

**Fase oficial 6.** El siguiente trabajo de campo es recibir las seis
primeras observaciones y seguir la toma de evidencias por plaza según el
marco sellado. Después se cierran calibración y configuraciones, se evalúa
el factorial y se preparan análisis, tablas, gráficas y documentación técnica.
La reorganización física, auditoría, regresión, PR final, integración en
`main` y actualización de GitHub siguen programadas para el cierre y
requieren las autorizaciones correspondientes.

### 2026-11-30 — H33 integral completado y primeras fuentes de calibración

**Fase oficial 4.** El diagnóstico quedó desplegado. Tras la sonda viva
conforme, la única consulta H33 autorizada completó Qwen CUDA, CT2L
CUDA FP32, F5.3 CPU restringido, OSM CPU y VLM CUDA conjunto de cuatro
vistas con DialogueVPR desactivado. El cliente detectó el terminal en
587,908 s desde el POST. Chromium confirmó el orden de diez resultados
en un máximo observado de 588,48 s y la reapertura verificó las diez
celdas. Hay postflight conforme para las cuatro etapas y cero
reintentos. 8080 volvió a su perfil ordinario CPU y conserva el
diagnóstico desplegado y la sesión persistida. B-11 sigue abierto y
la siguiente alternativa conserva GPU dedicada de 48 GiB, 32 GiB
libres y 96 GiB de RAM recomendados en un equipo autorizado.
[Resultado integral](EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080).

**Fase oficial 5.** Las ocho variantes tienen proyecciones parciales
actualizadas. El total favorable es **31,70 h**, el esperado
**48,22 h** y el conservador **73,56 h**, con DialogueVPR y el ajuste de
Codex aún por medir. Se revisaron seis fotografías con licencia,
fecha, autor y posición y orientación publicadas. Plaza de España
aporta un error EXIF reportado de 4,25 m, un cotejo de perspectiva
y un borrador sintético de 65 palabras. Su admisión requiere revisión
independiente e independencia espacial. Las otras cinco tomas
requieren acreditar la precisión. El total sigue en **0/6** y las
referencias históricas en **0/7**.

Las 50 plazas definitivas conservan marco sellado, distribución 8/9/8
por región y orden de reservas. Siguen **0/50** admitidas. La recogida propuesta concentra
por visita medición GNSS, capturas, orientación y texto humano. El
custodio y el revisor acreditarán la relación entre esa evidencia y
el GT. Queda designar las dos cuentas y el grupo del socket, verificar
el aislamiento con esas identidades y acreditar la cuota y el
presupuesto de Codex. La estimación provisional sigue en 395–397
créditos. Las 400 ejecuciones quedan pendientes de calibración,
congelación y autorización.
[Fuentes de calibración](PHASE5_GEOGRAPHIC_EVALUATION.md#seis-fuentes-visuales-examinadas-para-calibración) ·
[Recogida de campo](PHASE5_GEOGRAPHIC_EVALUATION.md#recogida-de-las-50-observaciones-en-una-visita-por-punto) ·
[Presupuesto actualizado](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-por-variante-tras-el-h33-integral-autorizado) ·
[Comprobaciones del observador](FACTORIAL_SIMULATED_OBSERVER.md#identidades-permisos-y-presupuesto-de-la-campaña).

**Fases oficiales 3 y 6.** Las galerías verificadas permanecen en
sus ubicaciones actuales. La reorganización, auditoría, regresión,
PR e integración se mantienen para el cierre posterior a la evaluación.

### 2026-11-30 — Consolidación de H33 y dependencias de cierre

**Fase oficial 4.** H33 queda validado funcionalmente con DialogueVPR
deshabilitado. Se observaron aproximadamente **9 min 48 s** hasta la
disponibilidad del ranking en la API y la comprobación del orden de sus
diez filas. Las diez celdas se verificaron por reapertura y el instante
de su presentación inicial quedó indeterminado. Se corrigió localmente
el atributo del script de medición y se conservaron los recibos. La
selección definitiva de perfiles sucede después de la calibración y la
validación de DialogueVPR. B-11 queda pendiente de confirmar el equipo
autorizado de 48 GiB de VRAM, con 32 GiB libres y 96 GiB de RAM
recomendados. [Evidencia H33](EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080) ·
[Perfiles](DECISIONS.md#2026-11-30--validación-funcional-de-h33-y-perfiles-para-el-cierre).

**Fase oficial 5.** Plaza de España queda preparada para revisión
independiente con EXIF cotejado en el JPEG original, procedencia
CC0 1.0, contraste angular y borrador de 65 palabras. Siguen **0/6**
admisiones de calibración y **0/50** definitivas. El JPEG de Estanque
Grande reporta 13,12 m de error horizontal y 57,57° de rumbo verdadero
en EXIF. Queda por acreditar la precisión del punto ante el revisor.
[Lectura EXIF](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/precision-exif.json).
El custodio y el revisor deben validar posición, incertidumbre, correspondencia
de la observación e independencia. La recogida definitiva conserva las
25 plazas de cada región, con reparto 8/9/8 y una visita por punto.
[Expediente de Plaza de España](PHASE5_GEOGRAPHIC_EVALUATION.md#plaza-de-españa--expediente-preparado-para-revisión-independiente) ·
[Recogida](PHASE5_GEOGRAPHIC_EVALUATION.md#recogida-de-las-50-observaciones-en-una-visita-por-punto).

La campaña conserva ocho variantes, 400 ejecuciones, N=50,
K_dialogue=10, K_output=10, Recall@K y GeoRecall@K. H38–H61 sigue
sellado. El backend observado tiene UID 1000, pendiente de verificar para
la campaña. Faltan las identidades definitivas, el grupo del socket, el
custodio, el revisor y la acreditación de cuota. Los escenarios parciales
son **31,70 / 48,22 / 73,56 h** y el presupuesto provisional de Codex
es de **395–397 créditos**. El coste de DialogueVPR y el ajuste de Codex
siguen pendientes. El consumo de API Data&AI se registra aparte.
[Presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-por-variante-tras-el-h33-integral-autorizado) ·
[Observador](FACTORIAL_SIMULATED_OBSERVER.md#identidades-permisos-y-presupuesto-de-la-campaña).

**Fases oficiales 3 y 6.** Se conservan las 1.671 imágenes verificadas.
Tras la campaña se analizarán los resultados y se completarán tablas,
gráficas y documentación técnica. Después se hará la reorganización
física por fases, la auditoría y limpieza autorizada, la validación de
reproducibilidad y la regresión. La PR, integración en `main` y publicación
en GitHub requieren autorización expresa. La memoria LaTeX queda a cargo
del usuario.

### 2026-11-30 — Estrategia GB10 y descripciones sintéticas

**Fase oficial 4.** DQ-Pilot codificó las nueve vistas por separado
y entregó sus embeddings en el orden original al único prefill conjunto.
Una sonda CPU BF16/SDPA con pesos sintéticos y la geometría H26 conservó
los embeddings, posiciones, logits, KV y cuatro tokens exactos. El
máximo por llamada de visión pasó de 10.320 a 1.200 filas. En la primera
operación real se alcanzó el primer token y falló el registro del motivo
de parada. Tras corregir y probar ese contrato, una segunda operación
sellada registró **TTFT de 5,99 s, 48,89 s de generación, 438 tokens y
pregunta válida**, con postflight y liberación verificados. Cada plan
permitió un solo lanzamiento con cero reintentos automáticos. La
liberación de bloques libres antes del prefill redujo 65.011.712 B de
reserva CUDA de ese proceso. Falta validar el adaptador de la galería
conjunta, Q2–Q3 y el pipeline integrado con diálogo.
[Prueba y alcance](EXPERIMENTS.md#2026-11-30--q1-gb10-con-codificación-visual-secuencial).

**Fase oficial 5.** El titular autoriza texto sintético basado en fotos
reales para seis expedientes de calibración y 50 definitivos y pasa a
custodiar y revisar personalmente las referencias. Se conserva el marco
sellado, 25/25, 8/9/8 por región, ocho variantes, 400 ejecuciones y
H38–H61 sellado. Las consultas acotadas de Commons y el inventario Mapillary
existente muestran proximidad nominal a 60 de 166 puntos de Centro y
53 de 93 de Retiro, con 15 de las primeras 25 posiciones por región.
Los geotags de Commons pueden corresponder al objeto. El recuento
orienta la búsqueda de evidencias y deja pendiente la viabilidad con
referencias acreditadas. No se asignaron plazas. La alternativa de
orilla de Estanque Grande queda en evaluación. Su incertidumbre aún
no se ha acreditado. El lote conserva seis expedientes, un borrador
de 65 palabras y 114 tokens para Plaza de España, y cero admisiones.
[Protocolo actualizado](PHASE5_GEOGRAPHIC_EVALUATION.md#admisión-de-referencias-y-textos-sintéticos) ·
[Galería privada](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-calibracion.html).

**Observador y presupuesto.** La PGX tiene una cuenta ordinaria
registrada, UID 1000. La cuenta local de Codex mostró 36 % de uso semanal,
reinicio el 1 de diciembre a las 17:00 de Madrid y 0 créditos.
Faltan una identidad de observación separada, el grupo del socket,
la prueba efectiva de aislamiento y asignar cuota de campaña. La
proyección con 56 redacciones, 56 comprobaciones visuales y hasta
600 respuestas es de **469–471 créditos** con el proxy histórico.
El presupuesto parcial de tiempo sigue en **31,70 / 48,22 / 73,56 h**.
[Cuota e identidades](FACTORIAL_SIMULATED_OBSERVER.md#identidades-permisos-y-presupuesto-de-la-campaña).


### 2026-11-30 — DQ-Pilot secuencial en el runtime ordinario

**Fase oficial 4.** `ATLAS_DQ_PILOT_PROFILE=gb10_ats_sequential`
incorpora la codificación de una imagen por llamada y el ordenamiento
original de embeddings al worker ordinario de Q1–Q3. Conserva un prefill y
una generación conjunta por pregunta, checkpoint original, BF16/SDPA,
Flexible `B_adaptive`, Top-10 y un mínimo de nueve fotos. El worker y sus
fuentes quedan ligados al plan, con DQ56, cgroup propio de 32 GiB, límite de
300 s, MemoryGuard, StageLease, preflight y postflight. La Q1 histórica de
nueve fotos sigue acreditada con 5,99 s hasta el primer token, 48,89 s de
generación y 438 tokens. Se conserva el fallo de cierre del primer intento y
la corrección de 22 pruebas. La GPU externa queda como antecedente histórico.
[Integración y experimento](EXPERIMENTS.md#2026-11-30--dq-pilot-secuencial-en-la-ruta-ordinaria) ·
[Informe técnico](DIALOGUEVPR_TECHNICAL_REPORT.md#19-perfil-secuencial-en-el-runtime-ordinario).

Se abrió una sola consulta funcional con un observador simulado predeclarado,
una paráfrasis de H26 de desarrollo. Qwen3-8B CUDA, CrossText2Loc CUDA FP32 y
la adquisición completaron E0 sobre los 1.671 candidatos. La ronda obtuvo
diez fotos. DQ-Pilot produjo una salida cerrada en 22,43 s y 167 tokens,
con TTFT de 6,04 s. El validador rechazó `question:temporary`. Se verificaron
la liberación y la retirada del cgroup. Se reabrió el estado `INVALID_QUESTION`
en Chromium con el frontend de 8080 y con las lecturas de la sesión dirigidas
al socket de cualificación. SSE reprodujo desde `Last-Event-ID: 4` hasta el
terminal. La traza termina a los **216,96 s** de la petición, sin handoff ni
ranking final. El comparador H33 conserva **9 min 48 s** hasta la presentación
Top-10 con OSM y VLM, con otra consulta y sin diálogo. B-11 sigue abierto.
[Recibo y tiempos](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/qualification-summary.json) ·
[Comprobación de 8080](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/browser-stopped.json).

**Fase oficial 5.** Ambos selectores aplican offline la exclusión global
sellada de activos, fuente, secuencia, SHA-256 y huellas de contenido. El
pipeline consume las listas planas sin correspondencias foto–consulta. Los
recortes cubiertos por huella y los derivados revisados se incluyen en la
exclusión. Falta cotejar y sellar los activos privados definitivos. Plaza de
España sigue como expediente prioritario, con dictamen del custodio pendiente.
En Estanque Grande, el geotag original cae 35,23 m dentro del perímetro OSM
por distancia a la orilla. El cotejo acotado encontró dos alternativas fuera
del agua con puntos sellados nominalmente a menos de 25 m. Mantienen
incertidumbre pendiente y ninguna admisión. Se conservan seis expedientes de
calibración, 50 definitivos, 50 descripciones, ocho variantes, 400 ejecuciones,
N=50, K_dialogue=10, K_output=10, Recall@K, GeoRecall@K y H38–H61 sellado.
[Protocolo y fuentes](PHASE5_GEOGRAPHIC_EVALUATION.md#cotejo-acotado-de-fuentes-alternativas-para-estanque-grande).

El observador conserva su contrato desatendido. Se observó un único UID
ordinario, 1000. Falta acreditar el segundo UID, el grupo del socket y el
perímetro de custodia. El dato histórico de Codex de 36 % semanal y saldo
cero no acredita cuota efectiva. La estimación sigue en 469–471 créditos.
Se conservan **31,70 / 48,22 / 73,56 h** como proyección parcial. La medición
ordinaria de Q1 rechazada se registra por separado. Para actualizar las ocho
variantes faltan las rondas admitidas, respuestas de Codex, actualizaciones,
recuperaciones, paneles y supervisión hasta el Top-10 final.
[Observador y administración](FACTORIAL_SIMULATED_OBSERVER.md#actuación-del-administrador-en-pgx) ·
[Presupuesto parcial](PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-por-variante-tras-el-h33-integral-autorizado).


### 2026-11-30 — Validación de la pregunta de señalización

**Fase oficial 4.** El rechazo original `question:temporary` queda
intacto como resultado de la operación. La revisión de la pregunta
archivada y las diez fotos confirmó una señal fija como referente. El
veto léxico confundió el tipo de señal con la presencia de peatones.
La corrección contextual pasó 14 pruebas dirigidas y la reproyección de
cinco salidas archivadas. El worker pasó `--validate-only` con el mismo
panel, prompt, historial y 3.452 tokens de entrada. Un plan nuevo liga la
huella del validador. Se conservan `gb10_ats_sequential`, BF16/SDPA,
Flexible, `B_adaptive`, `K_dialogue=10`, DQ56, MemoryGuard y StageLease.
El servicio de 8080 conserva su configuración desplegada. Se mantiene
pendiente la prueba E0–E3 con el perfil corregido y Codex aislado.
[Experimento](EXPERIMENTS.md#2026-11-30--falso-positivo-en-la-pregunta-de-señalización).

**Fase oficial 5.** Se completó el cotejo visual por enunciado del
borrador de Plaza de España, ligado al JPEG con su hash. Siguen
pendientes la certificación métrica del punto y la revisión personal.
Se conservan seis expedientes de calibración, el reparto 25/25 y
16/18/16 por longitud, 50 descripciones, ocho variantes y 400 filas.
H38–H61 sigue sellado. La exclusión fotográfica se verificará contra
los manifiestos definitivos. Se mantiene la estimación provisional de
469–471 créditos. El administrador debe acreditar segundo UID, grupo
de socket y custodia fuera del alcance privilegiado del ejecutor.
[Expediente de Plaza de España](PHASE5_GEOGRAPHIC_EVALUATION.md#plaza-de-españa--expediente-preparado-para-revisión-independiente) ·
[Actuación del administrador](FACTORIAL_SIMULATED_OBSERVER.md#actuación-del-administrador-en-pgx).

### Auditoría documental obligatoria antes de la campaña

La auditoría técnica se completa después de congelar la configuración y
antes de solicitar autorización para las 400 ejecuciones. Sigue las seis
fases oficiales y coteja cada afirmación operativa con código, versión,
configuración y recibo reproducible. Se documenta el resultado de cada
comprobación y se corrigen lagunas, estados obsoletos y enlaces rotos.

| Fase oficial | Contenido que debe quedar verificado |
|---|---|
| 1 | Fuentes primarias, atribución y diferencias entre métodos publicados y adaptación local. |
| 2 | Fuentes OSM, licencias, snapshots, CRS, geometrías, cobertura y regeneración. |
| 3 | IDs, catálogos, rásteres, embeddings, materialización, cobertura y exclusión de fotografías. |
| 4 | Contratos, etapas, CPU/CUDA y memoria unificada, intentos y fallos, DQ56, encoder secuencial, prompts, validador, latencias, cierre, SSE y frontend. |
| 5 | Particiones, admisión, observador ciego, ocho variantes, métricas, presupuesto, tiempos, fallos y manifiesto congelado. |
| 6 | Inventario técnico, pruebas de reproducción de expedientes, procedencia de resultados y limitaciones acreditadas. |

El acta de auditoría identifica la versión exacta del código y los
artefactos que acompañarán a la solicitud de autorización. Después de la
campaña se añaden análisis, tablas, gráficas y discusión de resultados.
La memoria LaTeX queda a cargo del usuario.

### 2026-11-30 — Piloto funcional hasta E1 y presupuesto de cierre

**Fase oficial 4. B-11 sigue abierto.** Una sola sesión funcional en
GB10 pasó E0, Q1 y su respuesta, y E1 con CT2L exhaustivo. El primer
preflight DQ-Pilot exigió ocultar CUDA al procesador CPU. Se registró
una recuperación manual de la misma operación antes del primer
lanzamiento, conservando el preflight fallido. Q1 cerró con
`policy_compliant=true`. Q2 repitió literalmente la aclaración de Q1 y
el validador retornó `question:redundant`. Los seis workers de modelo
acreditaron liberación. Chromium mostró el terminal y reprodujo SSE.
Quedan pendientes E2, E3, OSM, VLM y Top-10 de esta trayectoria. El
piloto funcional no aporta la validación con observador aislado.
El terminal histórico de señalización conserva `policy_compliant=false`.
Su reproyección offline y 64 pruebas dirigidas quedaron verificadas.
[Evidencias y tiempos](EXPERIMENTS.md#2026-11-30--piloto-funcional-del-perfil-secuencial-hasta-e1).

**Fases 4 y 5. Optimización acotada.** La calificación CUDA de F5.3 se
retoma después del recorrido integral. Se conserva CPU restringido
y la referencia de generación de 204,02 s CPU frente a 22,92 s CUDA
experimental, con aceleración potencial de 8,90× y cierre CUDA aún sin
calificar. La última prueba dejó el checkpoint BF16 ATS y el prefill
conformes y detuvo el decode restringido por PSI global repetido. El
cierre verificado y la ausencia de incrementos locales acotan la fase,
sin identificar su causa exacta. La única intervención propuesta para
una futura prueba supervisada es una caché KV estática local sin
compilación, con capacidad fijada por entrada y límite generativo. Se
comparará con el paquete archivado, bajo el mismo checkpoint, SDPA,
schema y reglas de admisión, y sólo con autorización propia.
[Diagnóstico CUDA](EXPERIMENTS.md#f53-cuda-con-el-paquete-archivado).

La reutilización de pesos de Qwen se evaluará desde E0 para V02/V04
y desde el último bloque textual para V06/V08. La entrada de F5.3
sigue siendo la descripción acumulada que valida el handoff tras
CT2L. Mantener pesos vivos alrededor de CT2L requiere demostrar
exclusión, presión y liberación compatibles con StageLease. El estudio
comparará verificación, mapeo, generación, pared supervisada, memoria,
equivalencia de texto y evidencias y liberación. La ganancia inicial
esperable es el mapeo más la verificación de un checkpoint, frente al
coste adicional de residencia. El mismo modelo durante el diálogo
o el VLM se descarta por el solapamiento de memoria. No se implantó
residencia compartida.

Las optimizaciones de DQ-Pilot quedan tras la validación integral.
Se medirá primero la frecuencia de fotos idénticas y el peso de la
codificación visual en la etapa. Q1 y Q2 tardaron 1,50 y 1,39 s en
codificación, frente a 74,65 y 73,51 s de pared. La caché del encoder
requiere un ahorro de campaña que justifique memoria y persistencia.
Se conservan prompt, fotografías, formato conjunto, BF16 y SDPA. En
VLM se mantienen Qwen3-VL-8B CUDA conjunto, `original_beta_0.1`,
Top-50, gate conservador, claims, OCR y fallback exacto. Cualquier
aumento del presupuesto visual se decide en calibración con coste,
cobertura, Recall@K y GeoRecall@K observados.

**Fase oficial 5.** Se incorporaron las etiquetas V01–V08 al sello
factorial y se conservan las 400 identidades por ubicación y factores.
Los recibos del observador distinguen llamadas nuevas, aciertos de
caché y tiempo efectivo. Con H33 como V04, la proyección parcial de
campaña es 34,01 / 57,67 / 93,56 h por escenarios. El límite modelado
si se acreditan las equivalencias es 14,40 / 23,13 / 36,58 h. La
cota de hasta 150 respuestas principales y unos 172–174 créditos de
Codex incluida la preparación es condicional. API Data&AI se
presupuesta aparte.
[Tabla y equivalencias](PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-de-cierre-y-escenarios-de-reutilización) ·
[Cuota y custodia](FACTORIAL_SIMULATED_OBSERVER.md#identidades-permisos-y-presupuesto-de-la-campaña).

El cotejo conserva 0/6 expedientes de calibración admitidos, seis
fuentes en revisión y el borrador de Plaza de España pendiente de
precisión acreditada y revisión personal. Las 50 plazas definitivas
existen en el reparto 25/25 y 16/18/16, sin asignación de puntos.
El custodio verifica procedencia, licencias, exclusión fotográfica,
contexto y precisión antes de redactar y sellar los textos de campo.
El administrador debe acreditar UID distintos, socket dedicado y
privilegios fuera del almacén de referencia, y la cuenta observadora
debe acreditar cuota. H38–H61 permanece sellado.
[Cotejo de las plazas](PHASE5_GEOGRAPHIC_EVALUATION.md#cotejo-de-las-50-plazas) ·
[Actuación del administrador](FACTORIAL_SIMULATED_OBSERVER.md#actuación-del-administrador-en-pgx).

**Fase oficial 6.** La auditoría exhaustiva de las seis fases se
completa después de la optimización y calibración. La versión
auditada y los perfiles congelados acompañarán a la solicitud de
autorización de las 400 filas. La campaña y la memoria LaTeX quedan
fuera de esta ejecución.

### 2026-11-30 — Historial iterativo revisado y sesión pendiente

**Fase oficial 4.** La Q2 rechazada recibió la aclaración y respuesta
de Q1, E1 y diez vistas actualizadas. Se preparó una copia operativa
del runtime con historial estructurado e instrucción explícita de
novedad para Q2 y Q3. La reproyección offline conserva el rechazo
archivado, la Q1 válida y las guardas. Se preparó el alcance de una
sesión funcional nueva bajo autorización, con el mismo literal E0 y
almacén propio. B-11 permanece abierto hasta verificar el recorrido
integral y el observador aislado. La inspección de solo lectura
confirmó una dependencia del `site-packages` de `vllm-docker` en el
entorno DQ56. [Evidencia, código y operación pendiente](DQ_ITERATIVE_CONTEXT_VALIDATION.md).

**Fase oficial 5.** Se cotejaron las huellas de las seis miniaturas,
la distribución de las 50 plazas y las 400 identidades del plan
sintético. Quedan 0/6 referencias de calibración admitidas y 50
plazas sin asignación. La cuenta local mostró 38 % de la ventana
semanal y saldo 0. El observador definitivo requiere una cuenta
con cuota acreditada y separación efectiva. El presupuesto de
reutilización conserva 23,13 h como límite esperado condicionado.
[Cotejo privado](../.runtime/mvp-general-development/dq-history-offline-20261130/preparacion-experimental.json) ·
[Cuota y equivalencias](PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-de-cierre-y-escenarios-de-reutilización).

### 2026-11-30 — Sesión funcional autorizada detenida por MemoryGuard

**Fase oficial 4.** Un POST, almacén propio y entorno Python vigente.
Se reprodujeron E0 y las puntuaciones CT2L. Tras un veto previo al
lanzamiento de CT2L se conservó el snapshot y se reanudó manualmente
el expediente con su misma entrada. El único worker DQ-Pilot
terminó con `STOPPED_MEMORY` en Q1 antes del primer token. El
incremento de PSI global excedió el límite del monitor, con
cgroup local sin eventos ni presión. Se verificaron liberaciones
y la presentación de E0 en el frontend. B-11 permanece abierto.
La evidencia deja pendiente calificar Q2 y Q3 y completar los
refinamientos y la comprobación del observador aislado.
[Resultado y recibos](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-operación-autorizada).

**Independencia del entorno.** El titular requiere retirar la
dependencia de `vllm-docker` antes del cierre del TFG. Después de
completar la validación integral, se inventariarán los imports y
versiones efectivos de cada servicio y worker. Se preparará un
entorno propio reproducible para ARM64, CUDA y GB10 con los
checkpoints disponibles. Se adaptarán los lanzadores y DQ56,
se cotejarán origen de imports, salidas, latencias y cierres,
y entonces se migrarán las referencias. Las instalaciones
grandes y los cambios en el entorno compartido requieren
autorización previa. El orden de trabajo conserva F5.3 en GB10
y el estudio de reutilización de Qwen tras validar DialogueVPR.

### 2026-11-30 — Importación Q1 comprobada offline

**Fase oficial 4.** El usuario autorizó una única sesión de
desarrollo desde E0 y CT2L persistidos. La comprobación del almacén
privado con puertos de prueba y la comparación de 21 escenarios de
estabilidad terminaron sin cargar pesos. El manifiesto de exclusión
aplicable sigue sin ruta y sello verificados. Se conservó el archivo
histórico y hubo cero sesiones reales y cero inferencias. B-11
permanece abierto. [Validación y recibos](DQ_ITERATIVE_CONTEXT_VALIDATION.md#importación-privada-y-bloqueo-de-exclusión).

**Fases oficiales 4 y 5.** Se vinculó la URL de caché de nueve ruedas
candidatas a los recibos de DQ56. Quedan pendientes la huella del
archivo y la procedencia de instalación. El protocolo Flexible fija
el máximo de nueve interrogativas. La equivalencia factorial requiere
identidad del panel y su historial, además de E0 y CT2L. Los seis
expedientes de calibración siguen pendientes de posición medida y
fotografías autorizadas. [Equivalencia](FACTORIAL_SIMULATED_OBSERVER.md#equivalencia-de-trayectorias).

### 2026-11-30 — Auditoría y preparación de la exclusión fotográfica

**Fases oficiales 4 y 5.** Los recursos de desarrollo revisados
carecen de un manifiesto operativo acreditado. Se prepararon la
generación de borrador en custodia, la verificación de ambos
SHA-256 y del panel archivado, y el expediente pendiente de una
autorización operativa. Se validaron dos pruebas dirigidas con datos
sintéticos. La sesión desde Q1 sigue bloqueada en la acreditación
del fondo aplicable a sus selectores. B-11 permanece abierto.
[Auditoría](DQ_ITERATIVE_CONTEXT_VALIDATION.md#auditoría-del-manifiesto-y-autorización-pendiente).

**Independencia de Python.** Los 16 binarios NVIDIA ya observados
se asignaron a 14 distribuciones del cierre transitivo usando
`RECORD`, versión y tamaño. La comprobación posterior de sus
bytes obtuvo 16 coincidencias SHA-256. Quedan pendientes la
procedencia de instalación y la calificación CUDA.
[Distribuciones](../.runtime/mvp-general-development/dq-q1-import-20261130/nvidia-transitive-owners.json) ·
[Integridad](../.runtime/mvp-general-development/dq-q1-import-20261130/nvidia-transitive-binary-integrity.json).

### 2026-11-30 — Preparación automática del inventario de Q1

**Fases oficiales 4 y 5.** Se ligó por huella la respuesta histórica
a su soporte textual y se localizó la procedencia de la foto
reservada del testigo. El preparador puede recuperar originales,
equivalentes exactos y metadatos en custodia. La prueba del veto de
UID impidió la lectura antes de abrir el archivo privado. Quedan
pendientes un contexto de custodia separado, la revisión de su
inventario, el sello y la autorización de la sesión.
[Recibo de procedencia](../.runtime/mvp-general-development/dq-q1-import-20261130/custody-source-readiness.json).

**Independencia de Python.** PyPI publicó el SHA-256 de las nueve
ruedas candidatas ya cotejadas por nombre y URL. La evidencia
acredita los artefactos que se podrán usar para una instalación
reproducible. Sigue pendiente la prueba de procedencia de la
instalación histórica y la validación del entorno propio.
[Constancia de PyPI](../.runtime/mvp-general-development/dq-q1-import-20261130/published-wheel-sha256.json).

### 2026-11-30 — Custodia y observación en la PGX

**Custodia y observador.** El cotejo de NSS encontró un UID de dominio
adicional con pertenencia a un grupo de administración Linux y sin
autorización acreditada para el TFG. El daemon Docker está activo y su
socket pertenece a un grupo del UID 1000. Se definieron tres cuentas
sin privilegios, el intercambio por socket con UID verificado, la
transferencia acotada de desarrollo y la publicación de la proyección
aprobada. El montaje existente requiere Docker incluso para el preflight
de DQ56 y el StageLease exige el propietario actual. La integración
del ejecutor dedicado debe conservar ambos controles. El acceso a
custodia, la revisión privada, el sello, la calificación de permisos y
la autorización de la sesión quedan pendientes. B-11 sigue abierto.
[Intervención propuesta y comprobaciones](PGX_CUSTODIA_OBSERVADOR.md).

**Entorno propio.** Se verificaron los SHA-256 de los bytes
publicados de las ocho ruedas de Accelerate, jsonschema, NumPy, Pillow,
Safetensors, Tokenizers, TorchVision y Transformers. Los ocho SHA-256
coincidieron con el recibo de PyPI. La comprobación usó un flujo en
memoria sin instalar paquetes. Los bytes de la rueda de Torch de
419.731.115 bytes y la procedencia de la instalación histórica quedan
pendientes. Falta preparar y calificar el entorno independiente según
la secuencia vigente.
[Huellas publicadas](../.runtime/mvp-general-development/dq-q1-import-20261130/published-wheel-sha256.json).

### 2026-11-30 — Trabajo independiente durante el bloqueo de custodia

**Piloto público.** Preparación autorizada. Se verificó el original
público de Commons, se preparó una descripción nueva conforme al
contrato de inicio y se calcularon ambos SHA-256 del borrador de
exclusión del testigo con una huella exacta y seis perceptuales.
Quedan pendientes el corpus candidato cerrado con procedencia y
permisos, su aislamiento efectivo, la aprobación del sello aplicable
y una autorización independiente de lanzamiento. Se mantiene el
expediente histórico y su autorización pendiente.

**F5.3 CUDA.** Una operación autorizada, cero reintentos. El perfil
experimental con StaticCache local de 2.139 posiciones y sin
compilación completó 1.371 tokens de entrada y 161 de salida con EOS.
La generación tardó 25,07 s frente a 204,02 s CPU (8,14× en este par).
JSON crudo y expandido idénticos. La admisión offline reprodujo
cinco decisiones y el mismo claim elegible. Terminal SUCCEEDED con postflight
conforme, cgroup retirado y StageLease liberado. Se conserva CPU en
la ruta ordinaria. La referencia dinámica de 22,92 s mantiene su
alcance histórico. El criterio de política y guardas se conserva.
[Ensayo](EXPERIMENTS.md#2026-11-30--f53-cuda-con-caché-kv-estática-acotada).

**Trazabilidad y repositorio.** El adaptador factorial conserva las
huellas de entrada y resultado por etapa. La comparación offline de
V01–V04 conserva cuatro UUID y distingue la entrada de VLM cuando
interviene OSM. Se evita volver a publicar el índice fotográfico
cuando queda idéntico. Se prepararon la matriz de equivalencia de
Qwen, el procedimiento de entorno independiente y el mapa de las
seis fases, sin reubicar archivos. El lock DQ56/F5.3 fija 68 ruedas
AArch64 y cierra 96 requisitos activos cotejados con los metadatos.
La descarga e instalación aisladas de 2,88 GB se completaron. Se
verificaron las 68 ruedas, incluida Torch. Pasaron pip check, 13
imports y el cotejo de 16 bibliotecas NVIDIA desde el venv propio,
con CUDA oculta. El decodificador publicado y el archivado dieron
listas idénticas de tokens admisibles en 161 prefijos. Quedan
pendientes el sello de sus archivos y la calificación operativa y
de rendimiento con ese venv.
[Resultados y mapa de migración](TFG_TRABAJO_INDEPENDIENTE.md).


### 2026-11-30 — Puerto ordinario F5.3, sello independiente y corpus candidato

**F5.3.** Quedan acreditadas la sonda estática de 25,07 s y la
integración ordinaria posterior de 25,30 s de generación. El cotejo
offline reprodujo las cinco decisiones y ambos rankings y pasó la
validación de errores y persistencia. La prueba ordinaria autorizada
dio 76,16 s de pared para F5.3 más OSM y mantuvo JSON, puntuaciones,
Top-50 y Top-10. Hubo un lanzamiento, cgroup retirado, StageLease
liberado y cero reintentos. El perfil seleccionable sigue acotado a
2.139 posiciones. CPU continúa como alternativa operativa.

**Entorno propio.** Se selló el decodificador con los 161 prefijos
incluido EOS y se verificaron las máscaras y posiciones con tensores
CPU. La comprobación activa autorizada acreditó ELF AArch64, GB10,
Torch con CUDA 13.0, producto matricial, SDPA BF16 y limpieza del
workspace de cuBLAS. Las pruebas del venv se hicieron con cero
modelos. La verificación integral F5.3 usó el entorno operativo.
Quedan por calificar los workers en el entorno independiente, con
CrossText2Loc separado por sus dependencias fijadas. Ningún servicio
activo se migró.

**Piloto público.** El lote candidato de Commons quedó registrado
con 55 JPEG, doce orientaciones declaradas y 55 celdas elegibles de
1.671 al evaluar candidatos individualmente. Una consulta de
cuadrícula sigue sin respuesta. La exclusión del testigo pasó para
los blobs del lote. El proveedor local, la cobertura del Top-10,
el no solapamiento certificado por custodia y el aislamiento
efectivo del ejecutor y los workers siguen pendientes. Se conserva
el recorrido de una sesión pública con F5.3 CPU disponible y
aprobación específica antes de iniciarla. B-11 permanece abierto.

**Campaña y siguiente actuación.** El cotejo aritmético del modelo
esperado conservó 400 filas y dio 47,73 h y 18,16 h en los escenarios
provisionales CUDA. No se promovieron reutilizaciones de inferencia
a resultados acreditados. Pasaron 71 pruebas de regresión. La
siguiente tarea técnica es preparar la inferencia supervisada con
el venv propio bajo una autorización nueva. La acreditación del
aislamiento del piloto depende de la intervención administrativa. La
reorganización física, la auditoría técnica, calibración y PR 1
conservan sus gates anteriores.
[Detalle del trabajo](TFG_TRABAJO_INDEPENDIENTE.md) ·
[Modelo de campaña](PHASE5_GEOGRAPHIC_EVALUATION.md#sensibilidad-de-la-campaña-a-f53-cuda).

### 2026-11-30 — Calificación F5.3 independiente, dependencias y corpus cerrado

**F5.3.** Optimización principal cerrada. Se consumió la autorización
del plan `62c4bfd1d1d1b82fc60627e48659fc57d98edc6854c4462208cb0985b75d1447`.
Un lanzamiento con Qwen3-8B original, BF16, `gb10_ats_static` y 2.139
posiciones produjo 161 tokens y EOS en **25,08 s**. El worker
acreditó procedencia independiente de paquetes y bibliotecas,
cgroup retirado, StageLease liberado, cero procesos CUDA y cero
reintentos. La geometría del proceso padre exigió NumPy 2.5.4 y
se completó en el entorno geoespacial sobre el terminal sellado.
Coincidieron JSON, cinco decisiones, 50 puntuaciones OSM y
Top-50/Top-10. El worker queda calificado para el expediente
probado. La pared integrada independiente queda pendiente.
El lanzador comprueba ahora el entorno geoespacial de forma
separada. CUDA sigue como objetivo y CPU como perfil ordinario
hasta la selección y calificación de la configuración operativa.
[Calificación, alcance y recibos](TFG_TRABAJO_INDEPENDIENTE.md#calificación-supervisada-de-f53-con-python-independiente).

**Entornos.** Se cotejaron las dependencias transitivas de Qwen3,
F5.3, DQ-Pilot, el worker conjunto Qwen3-VL y CT2L, con versiones
y metadatos. Qwen textual y VLM tienen selección explícita de
intérprete. El parche DQ56 del runtime candidato aceptó el
intérprete independiente con CUDA oculta y sin importar modelos.
CT2L conserva su entorno separado, con 50 ruedas de hash
publicado y una rueda CLIP construida desde el commit fijado.
La instalación nueva y el puerto conjunto CT2L en ese entorno
quedan pendientes. Cada modelo conserva sus propias condiciones
de puesta en operación. Ningún servicio activo se sustituyó.
[Dependencias, instalación y reversión](TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo).

**DialogueVPR.** Commons v3 conserva las 55 fotos y añade 30
JPEG. Hay 78/1.671 celdas con cobertura individual y 21
orientaciones declaradas. El puerto ordinario sin red produjo
un panel de control de diez vistas y vetó el grupo sin vistas.
Ninguno de 144 grupos cercanos o dispersos alcanzó nueve. Se
verificaron exclusión del testigo, orden, persistencia y
atribución. Quedan pendientes cobertura suficiente,
no solapamiento certificado y aislamiento efectivo de proceso.
Faltan esos requisitos y una autorización propia antes de la
sesión pública. B-11 conserva el cierre separado del observador
aislado y el expediente histórico.
[Auditoría del corpus y el puerto](TFG_TRABAJO_INDEPENDIENTE.md#commons-cerrado-y-cobertura-de-dialoguevpr) ·
[Actuación administrativa](PGX_CUSTODIA_OBSERVADOR.md#acreditación-pendiente-para-el-corpus-público).

**Campaña.** Se conserva la proyección factorial de 57,67 h,
23,13 h, 47,73 h y 18,16 h y el diseño de 400 filas. El cotejo
de las huellas incluye el panel, historial y resultados por
etapa. El resultado actual no aporta una pared integrada para
actualizar la proyección. La regresión focalizada pasó 89
pruebas, incluida la identidad fotográfica de ambas fuentes y
el acceso API según el modo de sesión. El mapa de migración se
conserva. Calibración, cierre B-11, reorganización física,
auditoría documental, PR 1 y autorización de campaña siguen
siendo requisitos de evaluación.
[Protocolo factorial](PHASE5_GEOGRAPHIC_EVALUATION.md#reutilización-y-pared-en-la-calificación-independiente-de-f53).

### 2026-11-30 — Continuación supervisada con revisión de novedad

**B-11.** El prompt v2 aplica novedad desde Q1. En la continuación
supervisada, la revisión de la principal y las aclaraciones precede a la
petición de respuesta. Una reproducción offline del resultado archivado
confirmó la parada `INVALID_QUESTION` con terminal `SUCCEEDED` preservado.
La nueva Q1 tiene 3.609 tokens efectivos y reutiliza E0, CT2L y el panel con
el mismo orden y hashes. El plan `81963908dca7` espera la autorización del
titular para importar el expediente y ejecutar Q1 una vez si el preflight
es conforme. Las preguntas posteriores conservan sus propios permisos.
[Evidencia](EXPERIMENTS.md#2026-11-30--novedad-de-las-interrogativas-desde-q1) ·
[Plan pendiente](../.runtime/mvp-general-development/mapillary-q1-novedad-20261130/authorization-q1.pending.json).

### 2026-11-30 — Q1 admitida en la continuación autorizada

**B-11.** El preflight verificó el plan `81963908dca7` y sus 33 archivos.
El único lanzamiento de Q1 conservó E0, CT2L y el panel Mapillary.
La validación automática y la revisión semántica admitieron la pregunta.
El postflight acreditó la liberación de recursos. La sesión espera la
respuesta literal del titular para ejecutar E1.
[Evidencia](EXPERIMENTS.md#2026-11-30--q1-de-la-continuación-con-novedad-admitida).

### 2026-11-30 — E1 acreditado y Q2 lista para autorización

**B-11.** E1 incorporó la respuesta literal del titular y CT2L
puntuó los 1.671 candidatos. Se recuperó el panel de Q2 desde el
mismo ranking. El plan `d70f7e40a191` pasó el preflight con nueve
vistas Mapillary y 3.465 tokens. Queda pendiente el permiso para
un lanzamiento de Q2. [Evidencia](EXPERIMENTS.md#2026-11-30--e1-y-preparación-supervisada-de-q2).

### 2026-11-30 — Q2 rechazada tras el lanzamiento autorizado

**B-11.** El plan `d70f7e40a191` se consumió con un lanzamiento y
cero reintentos. La salida nativa se conservó como `HOST_REJECTED`,
con `question:incomplete`. Codex registró por separado la falta de
novedad. El supervisor conservó `STOPPED_MEMORY` por falta de
telemetría al cierre y acreditó la liberación. Permanecen E1 y su
ranking. [Evidencia](EXPERIMENTS.md#2026-11-30--q2-rechazada-por-formato-y-falta-de-novedad).

### 2026-12-01 — E3 consolidada y continuación supervisada pendiente

**Cerrado funcionalmente.** Catálogo de 1.671 celdas de 50 m,
4,1775 km² efectivos. DialogueVPR Q1–Q3 completado en una sesión
con reserva Top-50, 1.671 puntuaciones por etapa y sus nueve JPEG
Mapillary conservados. API, SSE y Chromium verificaron la lista
y diez celdas MapLibre sobre CT2L E3.

**Preparado.** Diagnóstico CUDA offline y recibo de terminación
del worker. La salida histórica de E3 no se conservó y su causa
exacta dentro de la condición de rechazo permanece indeterminada.
El puerto CPU sincroniza el watchdog de 480 s con el supervisor
y conserva las guardas. Pasó la regresión offline de vencimiento,
cancelación y reconciliación. El historial compacto v5 quedó
disponible para Q3 en el código compartido, con activación
explícita sobre el runtime nativo preparado.

**Plan preparado en este hito.** SHA-256
`259d4c1396ccb5928f9a8a29229ad9d15b0b1e7ca0c1b40718bf2eaaa4012699`
para una extracción CPU restringida, con máximo 768 tokens,
480 s, cero reintentos y cero descargas. Tras una extracción válida,
continuar con OSM y aplicar el fallback visual exacto de E3, que
tiene cero claims admisibles. Validar Top-10 final, persistencia,
API, SSE, Chromium, agrupamiento y recursos. H38–H61 conserva
su sello. El resultado de la autorización posterior figura al final
de este historial.
[Informe y controles](F53_E3_REFINEMENT_CLOSURE.md) ·
[Inventario Git](TFG_GIT_INTEGRATION_INVENTORY.md).

#### Auditoría del agrupamiento espacial del Top-10

**Estado durante la auditoría inicial de 8080 para Centro y Retiro.** El backend
calcula `final_ranking.spatial_consensus` a partir de las diez
celdas de 50 × 50 m después de los módulos seleccionados. También
lo calcula y expone para los checkpoints intermedios E0–E3.
El montaje ampliado fija 0 m y el algoritmo acepta componentes
de dos miembros. Ambos polígonos se proyectan a EPSG:25830 para
medir su distancia mínima. El umbral de enlace es 0 m con tolerancia
numérica de 10⁻⁶ m, de modo que se admite el contacto por borde o
vértice. Las componentes conexas se ordenan por cardinalidad, suma
de rangos recíprocos y mejor posición. Se conserva la unión de las
celdas en GeoJSON WGS84, los rangos, la pertenencia del Top-1 y
los candidatos aislados. El máximo de distancia entre polígonos
de cada componente se registra y carece de un límite de admisión.
[Cálculo](../src/tfg_phase0/spatial_top10.py#L11) ·
[Montaje](../backend/atlas_api/main.py#L130) ·
[Top-10 final](../backend/atlas_api/dialogue_catalogs.py#L58) ·
[Checkpoints](../backend/atlas_api/dialogue_interactive_routes.py#L43).

**MapLibre y comprobación.** El contorno de `Área prioritaria de
búsqueda` se puede activar y desactivar en 2D y 3D sobre las
mismas diez celdas. La capa actual comparte estilo para todos
los contornos. El recuento, las posiciones y la pertenencia del
Top-1 están en la API y su presentación por grupo queda pendiente.
Chromium en 8080 reabrió H33 por GET y verificó grupos 4, 3 y 2,
un aislado, diez filas y diez celdas en orden. Confirmó la
alternancia 3→0→3 en ambas vistas y la reaparición de los contornos
mediante comparación de capturas a cámara fija, con un encuadre
en Centro y otro en Retiro. Los cálculos
offline reprodujeron los GeoJSON de H33 final, E0 de desarrollo
y los cuatro checkpoints del diálogo. E3 provisional agrupa
las posiciones 1, 2 y 3. Con cinco como mínimo, H33 final y
ese E3 conservan las diez celdas sin capa de consenso.
[Capas](../frontend/src/dialogue-map.js#L155) ·
[Chromium](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/browser.json) ·
[Comparación de capturas](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/raster-proof.json) ·
[Chromium en Retiro](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/retiro-browser.json) ·
[Capturas de Retiro](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/retiro-raster-proof.json) ·
[Casos y rankings](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/geometry.json).

**Ajuste que se propuso en la auditoría inicial.**

1. Calcular el resumen únicamente al persistir el ranking final
   y limitar la capa al selector final en MapLibre, incluidos
   expedientes archivados con resúmenes intermedios.
2. Evaluar un mínimo configurable de cinco candidatos. Partir de
   componentes conexas por contacto y comparar borde compartido
   con borde o vértice. Probar un límite de dispersión entre
   miembros en EPSG:25830. La prueba de seis celdas en línea
   mostró 200 m entre los polígonos extremos, mientras el grupo
   compacto de seis mostró 50 m con la misma adyacencia. Probar
   estos controles antes de fijar el criterio de compactación.
   Reservar DBSCAN para un contraste posterior si hace falta
   modelar densidad. La conectividad entre puntos núcleo también
   puede prolongar componentes, por lo que la dispersión se
   verifica de forma explícita.
3. Destacar con relleno y contorno la unión de cada componente
   admitida. Diferenciar grupos y mostrar tamaño, posiciones y
   pertenencia del Top-1. Mantener las celdas individuales y su
   selección. Con cero grupos admitidos se conserva la vista
   ordinaria. Usar `Zona de mayor consenso espacial` o
   `Área prioritaria de búsqueda`.
4. Verificar los casos geométricos y Chromium 2D/3D con rankings
   archivados. Cotejar igualdad de candidatos, orden, puntuaciones
   y entradas de Recall@K y GeoRecall@K. El mecanismo es
   interpretativo, con cero inferencias, GT o variantes nuevas.

Esta auditoría conserva el alcance del plan de F5.3, OSM y VLM.
El ajuste queda fuera del camino crítico de esa continuación.

### 2026-12-01 — Continuación E3 ejecutada y agrupamiento final validado

- **Cierre funcional pendiente.** El plan CPU se consumió con un
  lanzamiento y cero reintentos. Tras un problema de arranque del
  socket, se comprobó que aún no se había lanzado el worker y se
  recuperó la misma operación sellada. Llegó a EOS en 404 tokens.
  La guarda registró una muestra RSS faltante y el postflight
  acreditó la liberación. La validación offline confirmó el esquema
  y rechazó una cita literal. El diagnóstico OSM neutral y el fallback
  visual con cero inferencias preservaron el orden de los 50
  candidatos. El expediente operativo conserva CT2L E3, verificado por
  API, SSE y Chromium. E3 permanece fuera del perfil CUDA calificado.
  [Resultado y recibos](F53_E3_REFINEMENT_CLOSURE.md).
- **Agrupamiento implementado y probado offline.** El ranking final
  usa mínimo de cinco, dispersión máxima provisional de 100 m y
  conexión por borde a 0 m. La comprobación de subconjuntos evita
  perder un núcleo compacto con periferia. H33 y E3 quedan sin área
  con el mínimo de cinco. Chromium confirmó el control de dos
  áreas en 2D y 3D, escritorio y móvil. Pasaron 141 pruebas de
  Python, 13 de JavaScript y la compilación Vite. La puesta en
  operación de 8080 sigue separada de la validación aislada.
  [Diseño y comparaciones offline](MVP_DIALOGUEVPR.md#agrupamiento-espacial-del-ranking-final).
- **Historial compacto verificado.** La factoría de runtime y el
  puerto nativo de preguntas son comunes. La prueba offline leyó
  el plan real de Q3 y comprobó v5, el panel de nueve JPEG y la
  configuración factorial equivalente. El frontend conserva la
  respuesta personal. La activación en 8080 queda pendiente.
  [Recibo](../.runtime/mvp-general-development/spatial-top10-final-20261201/compact-runtime-check.json).

### 2026-12-01 — Carrera de RSS, anclaje textual y auditoría de recuperación

- Docker confirma salida 0 a los 63,121 ms del fin de la muestra sin
  `VmRSS`. El expediente verifica SHA-256, E3, EOS, 404 tokens, JSON,
  memoria observada, postflight y StageLease. El puerto CPU reutiliza
  Policy B y el ciclo DQ56. La pérdida de RSS durante inferencia y las
  infracciones de memoria siguen deteniendo la operación.
- El ancla literal de Q2 recupera `Las calles son estrechas` y su span
  `[585, 609)`. La comprobación completa revela `negation_lost`. El
  archivo también carece del postflight de memoria operativo que el
  supervisor exige para admitir. Se conserva `STOPPED_MEMORY`.
- El diagnóstico de solo lectura preservó los 50 candidatos y sus
  puntuaciones. OSM neutral y `no_admitted_visual_claim` dieron cero
  inferencias y descargas. E3 sigue publicado como checkpoint. Queda
  pendiente autorizar una operación F5.3 nueva con prompt revisado,
  un lanzamiento y alcance sellado sobre E3.
- El runtime compartido conserva mínimo cinco, 100 m provisionales,
  contacto de borde y EPSG:25830. La lectura de 8080 confirma DQ-Pilot,
  Qwen textual y VLM CPU, con CT2L CUDA. La activación Q3 v5 requiere el
  árbol DQ56 con los dos parches y el perfil GB10 secuencial. Los perfiles
  CUDA y sus límites quedan documentados junto con las latencias.
  [Auditoría, plan condicionado y perfiles](F53_E3_REFINEMENT_CLOSURE.md#auditoría-posterior-del-cierre-cpu-y-de-la-salida-archivada).

#### Secuencia vigente de cierre

1. Resolver el cierre operativo de F5.3.
   Tras una salida admitida, completar OSM, fallback visual, Top-10 y MapLibre sobre E3.
2. Completar la independencia de los entornos.
3. Consolidar F5.3 CUDA.
4. Consolidar todos los perfiles CUDA ordinarios.
5. Optimizar latencias.
6. Activar la configuración definitiva en 8080 previa autorización.
7. Validar integralmente el frontend y cotejarlo con el factorial.
8. Completar la reutilización factorial.
9. Completar la automatización experimental.
10. Resolver la custodia y el aislamiento del observador.
11. Completar la calibración y la validación de robustez de DialogueVPR.
12. Acreditar las ocho variantes experimentales.
13. Preparar los 50 expedientes definitivos.
14. Cerrar B-11.
15. Reorganizar físicamente el repositorio en las seis fases oficiales.
16. Completar la limpieza principal.
17. Completar la documentación técnica exhaustiva.
18. Ejecutar la regresión y la reproducibilidad.
19. Preparar la rama de integración.
20. Crear PR 1 hacia `main` previa autorización.
21. Integrar previa autorización y congelar el commit y los artefactos.
22. Ejecutar las 400 pruebas previa autorización.
23. Analizar los resultados.
24. Generar tablas y gráficas.
25. Completar la documentación final.
26. Crear PR 2 hacia `main` previa autorización.

La reorganización física, limpieza y documentación técnica quedan
antes de las 400 ejecuciones. La memoria LaTeX conserva el trabajo
local anterior del autor.

### 2026-12-01 — Lanzamiento CPU v4 completado y rechazo de evidencia

- El único lanzamiento autorizado F5.3 CPU restringido cumplió el plazo,
  EOS y JSON nativo. Terminó con 423 tokens, salida 0, MemoryGuard conforme
  y StageLease libre. El cierre histórico de 404 tokens conserva su recibo
  `STOPPED_MEMORY`.
- La cita de Q2 se recuperó en una copia de revisión. Faltan `n` para la
  negación del cruce convencional y `a` para la falta de confirmación de
  árboles. El terminal de sesión `INVALID_F53_EVIDENCE` detuvo el recorrido
  antes de OSM. Cero reintentos, descargas o inferencias VLM.
- API, SSE vivo y replay, persistencia y Chromium verificaron E3. La
  equivalencia de runtime para Q3 v5, F5.3 v4 y límites de agrupamiento
  quedó acreditada offline. 8080 conserva su servicio ordinario.
  [Resultado y recibos](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-operación-v4).

**Siguiente dependencia.** Acreditar una salida con negación e
incertidumbre estructuradas antes de ejecutar OSM y cerrar el Top-10.
Se consumió la autorización para la operación v4. Cualquier nuevo
lanzamiento o intervención en 8080 requiere autorización propia.

### 2026-12-01 — Gramática v5 y paquete CUDA E3 sellado offline

- La auditoría de la salida CPU íntegra comprobó EOS, SHA-256, E3,
  el plan y los recibos de memoria. Las referencias generadas impiden
  reparar de forma segura la negación y la duda. Se conservan los
  terminales históricos y la política de rechazo global.
- La gramática v5 exige `n` y `a` y aplica mínimos según el testimonio.
  El tokenizer y la gramática reales bloquean las omisiones observadas
  y EOS prematuro. La validación conserva el control del literal, la
  polaridad, los referentes y las ambigüedades.
- El expediente CUDA independiente necesita 1.509 de 2.139 posiciones
  con 741 tokens de entrada y 768 de salida máxima. Fue reconstruido
  offline con la caché estática y el mismo checkpoint. La única operación
  candidata requiere autorización expresa, además del preflight vivo.
- Antes de las 400 ejecuciones, demostrar el dispositivo efectivo de
  los cinco modelos de IA en GB10. Completar las seis consultas de
  calibración de DialogueVPR con tasa de primer intento, redundancia
  semántica y literal, referentes, novedad, aclaraciones, incertidumbre,
  completitud, latencia y memoria. Conservar DQ-Pilot original, historial
  compacto v5, encoder secuencial, BF16, SDPA y panel B_adaptive. Codex
  responde en pruebas y el usuario responde en el frontend.
- Se mantienen las referencias de 64,29 h sin reutilizar y 24,90 h de
  reutilización ideal hasta calificar y medir los perfiles CUDA. 8080
  conserva la configuración activa.
  [Auditoría, contrato y alcance](F53_E3_REFINEMENT_CLOSURE.md#contrato-de-polaridad-v5-y-candidato-gb10-sobre-e3).


### 2026-12-01 — F5.3 CUDA v5 agota el presupuesto y E3 sigue abierto

- **Tarea:** bloque A / B-11. El alcance `47aa5926d757` se reconstruyó y
  consumió en un lanzamiento GB10 con preflight vivo conforme, cero
  reintentos y cero descargas. Se mantuvieron GB10, BF16, SDPA,
  checkpoint original, entorno independiente y watchdog de 480 s.
- **Resultado:** 741 tokens de entrada, 768 de salida y 100,917214 s de
  generación. Se agotó el presupuesto dentro de `r`, antes de `n` y
  `a`. EOS ausente, cero vetos y parser no aceptante. El terminal API
  fue `POSTFLIGHT_FAILED` por la salida 1 al rechazar la terminación.
- **Recursos y custodia:** MemoryGuard registró 115 muestras conformes.
  El postflight acreditó retirada del cgroup, cero PID CUDA y liberación
  de StageLease. API y SSE coincidieron con el terminal persistido.
  Se conservaron los rankings E0–E3, los 50 candidatos de reserva, los
  nueve JPEG, los recibos históricos y el servicio de 8080.
- **Bloqueo:** la admisión semántica, OSM, la política visual, el Top-10,
  el agrupamiento y su validación en Chromium y MapLibre quedan pendientes.
  El intento produjo cero inferencias VLM. Las referencias de duración de
  las ocho variantes y la campaña de 400 ejecuciones se mantienen hasta
  acreditar mediciones sobre cierres admitidos.
- **Siguiente tarea propuesta:** autorizar el diseño y la comprobación
  offline de un contrato sucesor que preserve los tramos semánticos
  obligatorios dentro del presupuesto. Un lanzamiento posterior requerirá
  otra autorización sobre el alcance que se selle. El bloque B, las
  calibraciones de robustez y la campaña siguen condicionados por el
  cierre funcional. [Diagnóstico y métricas](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v5).


### 2026-12-01 — Contrato F5.3 v6 verificado offline y sellado

- **Bloque A / B-11.** El análisis del literal v5 asignó 353
  tokens a entidades, 406 a relaciones y 9 a la raíz. Los 204 tokens
  de citas duplicadas en relaciones forman parte de esos 406.
- **Resultado offline.** v6 usa referencias literales y reserva el cierre y EOS.
  Conserva la admisión semántica global. LMFE y tokenizer reales probaron
  cinco testigos completos y dos expansiones densas con rechazo explícito
  por desbordamiento. Pasaron 97 pruebas de regresión. Cero inferencias.
- **Expediente verificado.** `0ccf314a7ef1` reproduce 1.058 tokens de entrada, 768 de
  salida máxima, 1.826 posiciones KV y 313 de margen. GB10, BF16, SDPA,
  entorno independiente, DQ56, StageLease, MemoryGuard, preflight y
  postflight. Watchdog 480 s. Conserva E0–E3 y los recibos históricos.
- **Siguiente paso.** Se requiere autorización expresa para un único lanzamiento v6
  sobre ese SHA-256, con cero reintentos y descargas. El cierre geométrico,
  visual y cartográfico sigue condicionado por la admisión real. La
  consolidación GB10, equivalencia de runtime, robustez de F5.3 y
  DialogueVPR y campaña esperan sus hitos. [Contrato y plan](F53_E3_REFINEMENT_CLOSURE.md#contrato-v6-y-plan-cuda-sellado).

### 2026-12-01 — F5.3 CUDA v6 rechazado por integridad de referencias

- **Bloque A / B-11 abierto.** Se reprodujeron el alcance `0ccf314a7ef1`
  y el plan nativo. Preflight vivo conforme y un lanzamiento en GB10,
  con 1.058 tokens de entrada, 115 de salida, 17,873 s de generación,
  58,213 s de pared, cero reintentos y cero descargas.
- **Resultado.** JSON completo en el esquema de filas, listas `n` y
  `a`, EOS permitido, cero vetos y `z="c"`. El primer fallo fue
  `unknown_reference` en la fila de atributo por el índice 117.
  La auditoría literal detectó una negación sin apoyo y una relación
  inventada. Terminal `stopped/POSTFLIGHT_FAILED` por la salida 1
  del worker. La admisión semántica global quedó sin ejecutar.
- **Evidencia.** MemoryGuard registró 33 muestras `OK`. Se verificó
  la liberación de StageLease, el cgroup, CUDA y la API privada.
  API, SSE vivo y replay concuerdan con la persistencia. Se preservaron
  rankings E0–E3, reserva de 50, nueve JPEG y cinco recibos previos.
  8080 respondió HTTP 200. [Métricas, literal y recibos](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v6).
- **Dependencia y siguiente tarea.** Solicitar autorización para
  revisar offline la distinción entre índices de piezas y entidades
  y el anclaje de polaridad. La autorización v6 está consumida.
  OSM, ranking de los 50, etapa visual, Top-10, agrupamiento y
  verificación final de Chromium y MapLibre quedan condicionados
  a una extracción admitida. Este intento registró cero inferencias
  VLM. Las referencias de 64,29 h y 24,90 h continúan vigentes.

#### Prioridades después del cierre de E3

1. Consolidar F5.3 CUDA.
2. Completar la independencia de vllm-docker.
3. Consolidar todos los modelos de IA en NVIDIA GB10.
4. Optimizar latencias.
5. Validar los componentes de forma individual e integrada.
6. Acreditar la robustez de DialogueVPR.
7. Integrar VLM CUDA en la operación ordinaria.
8. Validar el frontend interactivo.
9. Completar la reutilización factorial.
10. Acreditar la automatización experimental desatendida.
11. Cerrar custodia y calibración.
12. Preparar los 50 expedientes.
13. Completar reorganización física, limpieza y documentación.
14. Tramitar PR 1 y congelar el estado experimental con autorización.
15. Ejecutar las 400 pruebas previa autorización.
16. Analizar resultados y tramitar PR 2 con autorización.

El frontend permitirá seleccionar de forma independiente DialogueVPR,
OSM y VLM y cubrirá las ocho configuraciones. El usuario responderá
personalmente en el frontend. Codex actuará como observador simulado
durante la campaña factorial desatendida mediante el mismo contrato
de ejecución, sin intervención manual. Se acreditará la equivalencia
entre frontend y factorial. H38–H61 permanece sellado. Estos trabajos
conservan su dependencia del cierre operativo pendiente.

### 2026-12-01 — Referencias y polaridad F5.3 v7 verificadas offline

- **Bloque A / B-11.** v6 usaba índices posicionales y comprobaba su
  existencia durante la expansión. v7 declara entidades antes de
  referenciarlas. LMFE enumera los índices de las filas ya cerradas y
  restringe las negaciones a sus anclas explícitas. Se reserva espacio
  desde el inicio para las dos listas de polaridad y el cierre.
- **Pruebas.** Siete testigos admitidos, 22 controles de rechazo con
  LMFE, 28 salidas rechazadas al comprobar las evidencias y 133
  regresiones superadas. Se bloqueó el índice 117 del literal v6
  reordenado y se rechazaron referencias existentes con cita incorrecta.
  El testigo E3 usa 135 tokens con EOS. Las filas autocontenidas
  comparadas usaron 166 para las mismas evidencias. Cero inferencias.
- **Capacidad y custodia.** Alcance `7ec0645766c7` con 1.021 tokens
  efectivos, 768 de salida incluidos EOS, 1.789 posiciones KV, margen
  de 350 y watchdog de 480 s. Se verificaron 42 archivos y seis
  recibos históricos. Se conserva la configuración GB10 independiente,
  las guardas, la política OSM/VLM y el rechazo global.
- **Siguiente tarea.** Solicitar autorización expresa sobre el
  alcance sellado para un único lanzamiento v7 con preflight vivo.
  E3, las prioridades posteriores y las estimaciones de campaña
  mantienen sus dependencias. [Diagnóstico, pruebas y sello](F53_E3_REFINEMENT_CLOSURE.md#referencias-declaradas-y-anclas-de-polaridad-f53-v7).

### 2026-12-01 — F5.3 CUDA v7 rechazado por negación sin referente

- **Bloque A / B-11.** El alcance `7ec0645766c7` se reconstruyó y
  consumió con un lanzamiento GB10 y preflight vivo conforme.
  Se midieron 1.021 tokens de entrada, 43 de salida incluido EOS,
  9,292 s de generación y 50,622 s de pared API. Cero reintentos
  y descargas.
- **Resultado.** JSON completo en el esquema de filas, parser
  aceptante, EOS válido, cero vetos y `z="c"`. El modelo dejó
  vacías las entidades, atributos y relaciones y emitió
  `_:117-124` en la negación. La expansión rechazó
  `unresolved_negation`. API, SSE vivo y replay concordaron
  en `stopped/F53_EXPANSION_FAILED`.
- **Recursos y custodia.** MemoryGuard registró 26 muestras
  `OK`. El postflight acreditó cgroup y CUDA liberados,
  StageLease libre y salida 1 del worker. Se preservaron
  E0–E3, los 50 candidatos de reserva, los nueve JPEG y seis
  recibos anteriores. Cerró la API privada y 8080 respondió
  HTTP 200. Cero inferencias VLM.
- **Siguiente tarea propuesta.** Revisar con el titular un contrato
  por evidencia centrado en contención elegible y polaridad, con
  expansión al contrato común y rechazo global. La implementación
  y cualquier inferencia posterior quedan pendientes de
  autorización. OSM, ranking final, agrupamiento y Chromium siguen
  condicionados a una extracción admitida. Las estimaciones
  de campaña permanecen vigentes. [Resultado y propuesta](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v7).

### 2026-12-01 — Filas autocontenidas F5.3 verificadas y alcance preparado

- **Bloque A / B-11.** Cada hecho declara sus participantes mediante
  tramos literales. El expansor asigna los IDs y reúne menciones
  idénticas. La negación exige una diana completa y se conserva el
  rechazo global de negaciones sin resolver. El verificador, los
  predicados espaciales y la política ordinaria de puntuación
  conservan su alcance.
- **Equivalencia y pruebas.** Diez testigos equivalentes a v7, diez
  controles de rechazo en LMFE, veinte rechazos en expansión o
  admisión y 133 regresiones. Coincidieron las puntuaciones, Top-50,
  Top-10 y fallbacks sobre dos reservas históricas. El testigo E3
  ocupa 124 tokens con EOS. Se comprobaron siete liberaciones de
  StageLease y 616 archivos históricos. Cero inferencias y descargas.
- **Siguiente autorización.** Un lanzamiento GB10 sobre SHA-256
  `68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0`.
  Entrada de 976, salida máxima de 768, KV de 1.744 y margen de 395.
  Se mantienen BF16, SDPA, `gb10_ats_static`, Python independiente,
  DQ56, StageLease, MemoryGuard, watchdog de 480 s y las guardas
  preflight y postflight. El alcance está sin consumir.
- **Cierre pendiente.** Tras una admisión real, ejecutar OSM y la
  política visual sobre los mismos 50 candidatos. Registrar el
  fallback visual y cero inferencias VLM cuando proceda. Publicar
  Top-10 y agrupamiento. Verificar API, SSE, Chromium, MapLibre y
  liberación de recursos. Siguen vigentes las estimaciones de 64,29 h
  y 24,90 h. [Diagnóstico, pruebas y sello](F53_E3_REFINEMENT_CLOSURE.md#filas-autocontenidas-f53-verificadas-offline).

#### Secuencia vigente tras resolver F5.3

1. Cierre funcional completo.
2. Entornos independientes.
3. Consolidación de todos los modelos en NVIDIA GB10.
4. Optimización de latencias.
5. Validación individual e integrada.
6. Robustez de DialogueVPR.
7. Consolidación de VLM CUDA.
8. Frontend interactivo con selección independiente de DialogueVPR, OSM y VLM.
9. Validación de las ocho configuraciones.
10. Reutilización factorial.
11. Automatización experimental desatendida.
12. Codex como observador simulado sin intervención del titular.
13. Custodia y aislamiento.
14. Calibración.
15. Preparación de los 50 expedientes.
16. Cierre de B-11.
17. Reorganización física según las seis fases oficiales.
18. Limpieza principal.
19. Documentación técnica exhaustiva.
20. Regresión y reproducibilidad.
21. PR 1 y congelación experimental.
22. Las 400 ejecuciones, previa autorización.
23. Análisis de resultados y PR 2.

La secuencia depende del cierre de F5.3. La campaña requiere que
todos los componentes estén implementados, optimizados, integrados
y validados. H38–H61 continúa sellado.

### 2026-12-01 — F5.3 con filas autocontenidas rechazada en GB10

- **Bloque A / B-11.** El SHA-256 `68ffadd9ca9c` se reconstruyó y su
  autorización se consumió en un lanzamiento con preflight vivo
  conforme. Qwen3-8B original, BF16, SDPA, `gb10_ats_static`, Python
  independiente, 976 tokens de entrada, máximo de 768 de salida y
  1.744 posiciones KV. Cero reintentos, descargas e inferencias VLM.
- **Salida y terminal.** 61 tokens incluido EOS, JSON y parser
  completos, cero tokens vetados y sin desbordamiento. La salida
  atribuyó al tramo negado los tipos iglesia y puente y omitió la
  relación entre las calles y el cruce. Conservó la incertidumbre
  literal sobre árboles. La expansión rechazó
  `conflicting_entity_anchor` y API/SSE confirmaron
  `stopped/F53_EXPANSION_FAILED` con el mismo detalle.
- **Mediciones y recursos.** 11,854 s de generación y 52,966 s de
  pared API. 28 muestras `OK` de MemoryGuard. Postflight fuera de
  conformidad por salida 1, con liberación completa acreditada.
  Los cuatro rankings, la reserva de 50, los nueve JPEG y los
  recibos históricos se mantienen. El puerto 8080 respondió HTTP 200.
  Las estimaciones de 64,29 h y 24,90 h siguen vigentes.
- **Bloqueo y siguiente paso.** La geometría OSM, la política visual,
  el Top-10 final, el agrupamiento y las verificaciones finales de
  Chromium y MapLibre requieren una extracción real admitida.
  Se propone evaluar primero el alcance de reglas deterministas y
  el uso de menciones sustentadas como opciones para la interpretación
  semántica. Cualquier operación adicional requiere autorización.
  La secuencia posterior y la campaña mantienen sus dependencias.
  [Literal, métricas y alternativas](F53_E3_REFINEMENT_CLOSURE.md#resultado-en-gb10-con-filas-autocontenidas).

### 2026-12-01 — Revisión offline de las arquitecturas F5.3

- **Bloque A / B-11.** Se cotejaron 17 testimonios autorizados.
  Las reglas reprodujeron el grafo y los vetos de nueve de los
  diez testigos anotados. Coincidieron 21 de 25 filas y las 21
  emitidas concordaron con sus referencias en esa muestra.
- **Selector acotado.** El menú de E3 incluyó la relación negada
  correcta. La simulación conservó la duda y dejó diez cláusulas
  pendientes. Los controles de correferencia conservaron la
  abstención. LMFE bloqueó opciones ajenas al catálogo. Cero
  inferencias y descargas.
- **OSM y custodia.** Se reprodujeron las puntuaciones, Top-50,
  Top-10 y fallbacks de dos reservas al pasar evidencias
  puntuables equivalentes. Los controles de caminos y estanques
  conservaron la capacidad geométrica. Se cotejaron 616 archivos
  históricos, 39 activos del último alcance y su liberación.
- **Siguiente decisión.** Solicitar aprobación metodológica para
  una primera ruta determinista certificada, con selección
  semántica condicional y rechazo global. La cobertura completa
  y la selección real de E3 permanecen pendientes. El flujo
  ordinario conserva su alcance y las estimaciones de campaña
  siguen vigentes. [Resultados, límites y propuesta](F53_E3_REFINEMENT_CLOSURE.md#revisión-arquitectónica-offline-de-f53).

### 2026-12-01 — F5.3 híbrido condicionado con aprobación metodológica y control offline

- **Bloque A / B-11.** La arquitectura aprobada exige cobertura acreditada
  y validación común para omitir Qwen. El candidato genera un registro
  por cláusula y un catálogo con IDs y abstención. Los recorridos
  ordinario y factorial deberán compartir el adaptador y su procedencia
  una vez calificado.
- **Cobertura.** Se recuperaron las cuatro filas antes omitidas y
  concordaron 25/25 filas en diez testigos anotados. En 17 testimonios
  autorizados y 19 sintéticos hubo 20 admisiones deterministas,
  tres derivaciones a catálogo, 12 bloqueos y un rechazo por el
  validador común. Las rutas coincidieron con las expectativas
  de desarrollo. Se acreditó la extracción textual de caminos y
  estanques con el vocabulario vigente.
- **Equivalencia y custodia.** Se reprodujeron geometrías, puntuaciones,
  rankings y fallback para evidencia equivalente. Los menús ocuparon
  190–300 tokens de entrada y 8–14 de salida con EOS en pruebas locales
  de tokenizer y LMFE. Se cotejaron 616 archivos históricos, 39 activos
  del último alcance y su liberación. Cero inferencias y descargas.
  H38–H61 y los expedientes definitivos siguen sellados. Las estimaciones
  de 64,29 h y 24,90 h siguen vigentes.
- **Bloqueo y próxima tarea.** E3 conserva cinco tramos espaciales o
  referenciales abiertos, aunque sus cinco filas anotadas pasan la
  validación común como subconjunto diagnóstico. Completar la cobertura
  offline con reglas generalizables y anotación independiente autorizada.
  La activación y cualquier lanzamiento requieren su calificación y,
  para Qwen, autorización singular nueva. El cierre E3, B-11 y las
  400 ejecuciones conservan sus dependencias.
  [Cobertura, análisis por cláusula y comprobaciones](F53_E3_REFINEMENT_CLOSURE.md#f53-híbrido-condicionado-aprobado-para-validación-offline).

### 2026-12-01 — E3 admitido offline y alcance de cierre determinista sellado

- **Bloque A / B-11.** V2 cubre las doce cláusulas de E3 y supera
  la validación común. Conserva las cinco filas anotadas y añade dos
  relaciones y una ambigüedad sustentadas. Las dos lecturas del
  posesivo de accesos proyectan la misma evidencia admitida.
  Quedan cero decisiones pendientes para el modelo, cero
  afirmaciones OSM elegibles y cero afirmaciones visuales admitidas.
- **Auditoría.** Dos de los doce bloqueos anteriores se resuelven
  y diez se mantienen. El rechazo común conserva su terminal.
  Cuatro controles adversariales reproducen falsos certificados
  de v1 que v2 bloquea. En 40 testigos hay 22 admisiones
  deterministas, tres catálogos, 14 bloqueos y un rechazo común.
  Se mantienen 25/25 filas anotadas y la equivalencia geométrica
  y de rankings para evidencia puntuable equivalente.
- **Custodia.** Se cotejaron 616 archivos históricos, 39 activos del
  último alcance, los cuatro rankings de 1.671 resultados, reserva,
  panel y recibos. Cero inferencias y descargas. Los 50 definitivos,
  H38–H61, las 400 ejecuciones, la memoria LaTeX y el servicio
  de 8080 quedan fuera del trabajo operativo de esta etapa.
- **Próxima tarea.** Autorizar una sola continuación determinista
  privada con SHA-256
  `5effaf7ee129eb65c5f0fe90226e856204340ea4645a48806154fc973c5ed007`.
  Aplica OSM y la política visual vigentes sobre la reserva sellada.
  Verifica Top-10, agrupamiento, API, SSE, Chromium, MapLibre y
  liberación con cero inferencias. Se mantiene la secuencia general
  después del cierre funcional, con equivalencia de frontend y
  factorial antes de la campaña. La propuesta de gestión de fallos
  se revisará antes de congelar el protocolo. Las estimaciones de
  64,29 h y 24,90 h siguen vigentes.
  [Análisis, auditoría y alcance](F53_E3_REFINEMENT_CLOSURE.md#cobertura-completa-offline-de-e3-con-f53-condicionado-v2).

### 2026-12-01 — Cierre operativo de E3 desde el checkpoint conservado

- **Bloque A.** La única continuación privada autorizada consumió
  el sello `5effaf7ee129eb65c5f0fe90226e856204340ea4645a48806154fc973c5ed007`.
  F5.3 v2 cubrió las doce cláusulas y pasó la admisión formal y
  semántica. Las dos lecturas del posesivo conservaron la misma
  evidencia admitida.
- **Refinamiento y presentación.** OSM registró `no_eligible_osm_claim`
  y la política visual aplicó `no_admitted_visual_claim`. Ambos
  resultados fueron neutros válidos y conservaron los 50 candidatos.
  API, SSE en vivo y replay, persistencia, Chromium de escritorio
  y móvil y diez celdas MapLibre concordaron. El agrupamiento
  vigente publicó cero grupos.
- **Mediciones y custodia.** Extracción determinista de 3,120 ms,
  admisión común de 6,710 ms y pared de 20,121 s hasta comprobar
  API y SSE. La validación y cierre privados llevaron la pared
  total a 24,643 s. MemoryGuard registró tres observaciones `OK`
  y el postflight acreditó cgroup retirado y StageLease libre.
  Cero inferencias, descargas y reintentos. Se preservaron
  E0–E3, Q1–Q3, las puntuaciones, la reserva, nueve JPEG y los
  recibos históricos. 8080 respondió HTTP 200 antes y después.
- **Próxima tarea.** Completar el entorno independiente de
  CrossText2Loc y verificar el aislamiento de importaciones de
  los perfiles ordinarios. Preparar la comparación sobre
  1.671 puntuaciones con una referencia archivada. Cualquier
  inferencia nueva conserva su autorización propia. Siguen
  pendientes B-11 científico, calificación real del selector
  híbrido en GB10, validación general, integración ordinaria,
  equivalencia factorial y calibración. Se mantienen H38–H61
  sellado y las referencias de 64,29 h y 24,90 h de campaña.
  [Recorrido, resultados e inventario](F53_E3_OPERATIONAL_CLOSURE.md).

### 2026-12-01 — CT2L independiente instalado y calificación sellada

- **Fase oficial 4.** El titular aceptó el cierre funcional de E3 desde
  checkpoints. B-11 científico sigue abierto. CrossText2Loc es el primer
  componente de la secuencia de entornos independientes.
- **Entorno y galería.** CPython 3.12.3 AArch64, PyTorch 2.11.0+cu130,
  TorchVision 0.26.0+cu130, CLIP fijado, NumPy 1.26.4 y Pillow 12.3.0.
  Se usaron 24 ruedas con SHA-256 y 14 distribuciones restauradas con
  cotejo `RECORD`. Pasaron `pip check`, orígenes, comprobación ELF, BPE
  histórico de 182 posiciones y aislamiento CPU DQ56. La galería FP32
  validó las 1.671 filas Centro–Retiro y sus linajes. Cero inferencias y
  descargas. [Entorno, inventario de los cinco componentes y recibos](CT2L_INDEPENDENT_QUALIFICATION.md).
- **Próxima tarea.** Obtener autorización expresa para un único lanzamiento
  bajo el SHA-256 publicado del alcance CT2L. Usar GB10, FP32,
  `direct_mmap_text`, la misma consulta E3, StageLease, MemoryGuard, preflight
  y postflight con watchdog de 240 s. Evaluar los 1.671 cosenos y el orden
  completo con umbrales registrados antes de ejecutar. El vector histórico
  se puede estimar indirectamente. Cero reintentos y respaldo CPU.
  La activación ordinaria y la optimización medida dependen de la admisión.
  Después continuarán los demás entornos según la secuencia definitiva.
  [Protocolo y alcance](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-sellado-del-lanzamiento-autorizado).
- **Dependencias de campaña.** F5.3 condicionado mantiene la rama
  determinista con cobertura completa y validación común. La rama híbrida
  necesita calificación real GB10, validación general, tratamiento de
  fallos, integración, equivalencia factorial y calibración. Siguen vigentes
  H38–H61 sellado, el frontend con ocho configuraciones y respuestas del
  titular, la equivalencia frontend–factorial, el observador simulado, los
  50 expedientes y la congelación previa a la campaña de 400 ejecuciones.
  Se mantienen 64,29 h sin reutilización y 24,90 h con reutilización ideal.

### 2026-12-01 — CT2L independiente detenido por MemoryGuard DQ56

- **Fase oficial 4.** La autorización singular sobre el SHA-256
  `bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0`
  se consumió. Pasó el preflight vivo y se armó un worker DQ56. El
  terminal `STOPPED_MEMORY` se debió a `host_psi_stall_repeated` tras
  incrementos de PSI global de 1.036 y 4 µs en muestras consecutivas.
  El cgroup registró cero presión local, eventos de memoria y OOM.
- **Resultados y custodia.** Se midieron 30,018 s de pared del lanzador,
  10,762 s de vida del worker y 16,230 s de muestreo preflight y
  postflight. Pico de cgroup de 940,42 MiB. El postflight acreditó
  proceso terminado, cgroup retirado, GPU sin procesos y StageLease
  libre. 8080 respondió HTTP 200 antes y después. Cero reintentos,
  respaldo CPU y descargas. La ejecución quedó sin recibo de runtime,
  vector ni cosenos. Siguen pendientes la calificación en GB10 y la
  equivalencia de 1.671 puntuaciones y ranking. Se conserva el cierre
  funcional desde checkpoints de E3 y sigue abierto B-11 científico.
  [Diagnóstico, tiempos e inventario](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-autorizado).
- **Siguiente paso.** Solicitar autorización para un alcance sucesor CT2L
  con trazas por fase durables, mismas guardas y tolerancias, y presupuesto
  explícito de integridad. Su lanzamiento necesitará autorización singular.
  La siguiente prioridad entre modelos es el puerto ATS independiente de
  Qwen3-8B textual con el venv DQ56 instalado. Le siguen DQ-Pilot y Qwen3-VL-8B.
  Se mantienen H38–H61 sellado, los requisitos del factorial y las
  estimaciones de 64,29 h y 24,90 h hasta obtener mediciones representativas.

### 2026-12-01 — CT2L sucesor trazado y sellado offline

- **Fase oficial 4.** Se reprodujo el veto `host_psi_stall_repeated` con
  las 12 muestras del recibo anterior. Los dos incrementos de 1.036 y
  4 µs se observaron con 1,031776 s de separación, sin deltas locales,
  de reclaim directo, swap u OOM. La última evidencia histórica del
  worker es su armado. La atribución de los pulsos y su fase interna
  quedan indeterminadas.
- **Trazas y guardas.** El sucesor escribe eventos monotónicos de inicio,
  finalización y error por fase. El terminal vincula la huella de las
  trazas, que se recuperan también tras una parada. Pasaron nueve
  escenarios de proceso simulados, tres controles de publicación y el
  cotejo exacto con empates sobre 1.671 candidatos sintéticos. Se reutilizó
  el venv instalado. Cero cargas de modelo, inferencias y descargas.
  Se mantuvieron criterios, DQ56, StageLease, MemoryGuard, preflight y
  postflight, GB10 FP32, watchdog de 240 s y cero reintentos o respaldo CPU.
  [Trazas, comprobaciones y recibos](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-sucesor-con-trazas-por-fase).
- **Próxima tarea.** Solicitar autorización singular sobre el SHA-256
  `6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51`.
  La observación pasiva de 60 s respalda la selección de una ventana
  candidata. El preflight vivo conserva la admisión. La equivalencia de
  los 1.671 cosenos y ranking sigue pendiente.
- **Continuidad.** Ante vetos repetidos, preparar offline el puerto ATS
  de Qwen3-8B con el entorno DQ56 instalado y revisar DQ-Pilot y
  Qwen3-VL-8B en ese orden. F5.3 conserva su calificación pendiente.
  El cierre operativo de E3, H38–H61 sellado, los requisitos del factorial,
  B-11 científico abierto y las estimaciones de 64,29 h y 24,90 h se
  conservan.

### 2026-12-01 — CT2L trazado ejecutado y preparación offline de Qwen textual

- **Fase oficial 4.** La autorización sobre
  `6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51`
  se consumió tras preflight conforme. Una carga y una codificación
  CT2L en GB10 FP32, Python 3.12.3 AArch64, PyTorch 2.11.0+cu130
  y CUDA 13.0. El recibo verifica el origen independiente y las
  182 posiciones del texto E3. Cero reintentos, descargas y respaldo CPU.
- **Cotejo técnico.** `DIVERGENT` con error máximo de `1,5731 × 10⁻⁴`
  y medio de `3,0865 × 10⁻⁵`. Se conservan los miembros de los
  Top-10 y Top-50 con Jaccard 1,0, pero cambian cuatro posiciones
  en Top-50 y hay 405 inversiones globales. Se archivó el nuevo
  vector FP32 de 768 componentes. El producto exhaustivo offline
  reprodujo exactamente la salida nueva y sitúa el diagnóstico en
  la representación textual. Se mantiene la limitación del vector
  histórico ausente y la deriva queda por explicar.
- **Admisión y recursos.** `STOPPED_MEMORY` después de que saliera
  el worker con código 0. La traza completa termina en `worker_close`.
  DQ56 registró un aviso por PSI global y la guarda CT2L vetó el cierre
  ante reclaim directo global con cgroup ya retirado. Se acreditó la
  liberación de StageLease y CUDA. 8080 respondió HTTP 200 antes y después.
  La pared fue 30,020 s, con 16,217 s de muestreo y 293,768 ms de
  codificación CUDA. La salida completa queda preservada como evidencia
  diagnóstica. [Resultado y latencias](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-trazado-en-gb10).
- **Qwen textual.** Se cotejaron offline las cuatro operaciones CUDA
  E0–E3 con el venv DQ56 que ya tenían acreditado. Se reconstruyeron
  los contratos del puerto ATS, se verificaron las propuestas, la
  tokenización y el texto admitido, y quedó preparado `runtime.json`.
  Próximo paso de Qwen: cotejo aislado del puerto actual en los puntos
  de entrada ordinario y factorial. La calificación CT2L permanece
  pendiente por divergencia y veto. DQ-Pilot, Qwen3-VL-8B y el selector
  híbrido F5.3 conservan su turno. B-11 científico sigue abierto. H38–H61
  permanece sellado y se mantienen las estimaciones de 64,29 h y 24,90 h.
  [Paquete offline Qwen](../.runtime/mvp-general-development/qwen-text-independent-offline-20261201/offline-proof.json).

### 2026-12-01 — Diagnóstico CT2L y cotejo aislado de Qwen textual

- **CT2L.** Custodia verificada y terminales conservados. El contenedor
  exacto de E3 tenía `TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=1`, PyTorch
  `2.11.0a0+eb65b36914.nv26.02`, CUDA 13.1 y cuBLAS 13.2.1.1.
  El independiente usa `highest`, TF32 desactivado, PyTorch
  `2.11.0+cu130`, CUDA 13.0 y cuBLAS 13.1.0.3. Coinciden CLIP,
  BPE, pesos, cargador, consulta y tokens. Falta aislar la causa
  numérica y acreditar admisión. La reserva conserva miembros y
  cambia cuatro posiciones. En el replay neutro E3 cambian 48 de
  50 scores combinados y coincide el Top-10 ordenado.
- **Memoria.** El último intervalo observado cruza la salida 0
  y acumula 1.067 páginas de reclaim directo global. El cgroup
  retirado activó `missing_live_confirmation` y DQ56 mantuvo
  `STOPPED_MEMORY`. El origen del reclaim queda indeterminado.
  En 31 muestras pasivas posteriores se observaron cero procesos
  CUDA compute, StageLease libre y cero incremento de reclaim,
  swap I/O u OOM. Las guardas conservan los criterios sellados.
- **Qwen textual.** El factorial admite ahora el runtime DQ56 con
  ruta y SHA-256 sellados. Dos montajes independientes reprodujeron
  los contratos, terminales y textos E0–E3 con sus revisiones
  históricas. E0 y E2 necesitan resolución semántica y E1 y E3
  pasan la puerta general. Cero inferencias, descargas o filas
  factoriales. Pasaron 62 pruebas. La activación y la robustez de
  la ruta desatendida siguen pendientes.
- **Próximos hitos.** Cotejar ambos montajes de DQ-Pilot a partir de
  sus tres recibos DQ56 admitidos. Después revisar VLM conjunto,
  cuyo control H33 carece de vínculo al intérprete independiente,
  y la rama selectora F5.3. La propuesta CT2L aísla el permiso
  TF32 de cuBLAS. Su paquete ejecutable requiere revisión y
  autorización singular antes de una codificación. La comparación
  CPU requiere autorización propia. Se mantienen los requisitos
  del roadmap, E3 funcionalmente cerrado, H38–H61 sellado,
  B-11 científico abierto y las estimaciones de 64,29 h y 24,90 h.
  [Informe, recibos y propuesta](CT2L_INDEPENDENT_QUALIFICATION.md#diagnóstico-offline-de-la-divergencia-y-continuidad-de-modelos).

### 2026-12-01 — Contraste TF32 sellado y continuidad offline de DQ56

- **CT2L.** Alcance ejecutable
  `25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.
  Sondas sin CUDA verificaron la política de PyTorch y el contraste de
  overrides. El lanzamiento conservará el control de cuDNN,
  activos, criterios, guardas y presupuesto. El comparador de
  1.671 filas verificó las tres ramas con un caso de prueba.
  Falta autorización singular. Se preservaron resultados,
  recibos y autorizaciones consumidas.
- **Admisión textual.** E0 confundió accesibilidad física con
  incertidumbre epistémica y E2 confundió un contraste negado con
  rectificación. Queda por calificar una admisión por proposición
  con cobertura, literalidad y referencias. El ejecutor ya
  registra fallos textuales como filas fallidas y puede continuar
  según la ventana aprobada. Queda por acreditar la custodia del
  recibo de admisión por fila.
- **DQ-Pilot y VLM.** Ambos montajes ligan el venv por SHA-256.
  DQ-Pilot reprodujo paneles, turnos y Q3 compacto v5. Q1 y Q2 usan
  v3 por defecto frente a v2 y v4 de los recibos admitidos.
  VLM preparado con cuatro vistas de H33 y 16 veredictos archivados
  revalidados. Sigue pendiente la calificación VLM independiente
  posterior a DialogueVPR y la robustez de preguntas.
- **Refinamiento y campaña.** H33 con evidencia activa conserva la
  frontera Top-10 bajo la cota condicional estudiada. El replay
  neutro y el cierre E3 siguen en custodia. Se conservan F5.3
  condicionado v2, H38–H61, B-11 científico abierto y 64,29 h
  y 24,90 h de campaña. Próximo trabajo offline en admisión y
  robustez sin depender del turno de CT2L. Pasaron 47 pruebas.
  Cero inferencias, descargas o filas factoriales nuevas.
  [Alcance y evidencia](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-ejecutable-tf32-y-continuidad-offline-de-dq56).

### 2026-12-01 — CT2L calificado en GB10 y continuidad offline de DQ56

- **CT2L.** Se consumió la autorización singular del alcance
  `25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.
  La única carga y codificación reprodujeron exactamente las 1.671
  similitudes y posiciones históricas con permiso TF32 de cuBLAS.
  DQ56 admitió la publicación y acreditó liberación. El perfil
  GB10 FP32 queda calificado para el contraste sellado. La
  observación del despacho de kernels y la identidad del embedding
  histórico original quedan indeterminadas. Se conservan las trazas
  de ambos intentos y el comparador de tres ramas.
- **Qwen textual.** El comparador clasifica la accesibilidad de E0
  como física y coteja las cinco proposiciones de E2 por separado.
  La cobertura de las demás cláusulas y del historial activo
  sigue abierta. Los controles incluyen negación, incertidumbre,
  referentes, cantidades, relaciones y cobertura en los dos
  sentidos. La política operativa y la gestión de filas fallidas
  dentro de su ventana conservan su alcance.
- **DQ-Pilot y VLM.** Los montajes aislados construyeron las mismas
  peticiones completas Q1 v2, Q2 v4 y Q3 v5. Se conservan los
  diffs y la robustez real queda pendiente de calibración. El plan
  VLM conjunto y los 16 veredictos de H33 permanecen archivados.
  La calificación real queda para después de DialogueVPR y
  requiere claims visuales admisibles y autorización propia.
- **Campaña y custodia.** Se mantienen F5.3 condicionado v2,
  el análisis de sensibilidad de H33, GB10 secuencial como
  primera opción, 64,29 h y 24,90 h de estimación provisional,
  H38–H61 sellado, B-11 científico abierto y 400 ejecuciones
  pendientes de calibración, congelación y autorización.
  Pasaron 105 pruebas offline. El siguiente paso es ampliar y
  comprobar la cobertura de admisión por proposiciones con
  casos nuevos y activos previos verificables.
  [Informe y artefactos](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-contraste-tf32-autorizado) ·
  [Inventario](TFG_GIT_INTEGRATION_INVENTORY.md#calificación-ct2l-y-candidatos-offline).

### 2026-12-01 — Perfil CT2L aceptado y cobertura del historial Qwen cotejada

- **CT2L.** Perfil aceptado para el alcance sellado. Se consolidó
  recuperación exhaustiva, reserva, K y desempates. El estudio
  de latencia separa infraestructura, verificación, carga,
  codificación y publicación. La vista de buffer reprodujo la
  huella original sin copiar 5.133.312 bytes. Toda optimización
  del puerto queda pendiente de integración y regresión.
- **Qwen textual.** El comparador v2 verificó 12, 17, 22 y 25
  proposiciones acumuladas de E0 a E3 con resultado idéntico
  en ambos montajes offline. Los controles cubren retirada
  acotada de una unidad corregida, preservación de hechos y
  reanudación. La prueba factorial distingue el fallo textual
  terminal del cierre de ventana recuperable. La política final
  de admisión requiere una validación independiente de E0–E3.
- **DQ-Pilot.** El candidato v2/v4/v5 conserva los recibos
  efectivos de GB10 BF16/SDPA, intérprete, checkpoint, paneles
  Mapillary, prompts, respuestas y liberación. La robustez
  restante se medirá en calibración.
- **VLM y F5.3.** Ambos planes VLM coinciden en 167 activos
  después de normalizar las rutas privadas. El pliego sellado
  fija los requisitos del handoff postdiálogo con claims
  admisibles y los del selector F5.3 con alternativas
  sustentadas. Cada lanzamiento requiere un alcance ejecutable
  y autorización propios.
- **Regresión y campaña.** Pasaron 156 pruebas offline. Se
  mantienen las estimaciones provisionales de 64,29 h y 24,90 h,
  GB10 secuencial, H38–H61 sellado, B-11 abierto y las
  dependencias del plan de cierre. Cero inferencias y descargas.
  La próxima tarea es preparar y validar un conjunto ciego
  de diálogos bilingües de desarrollo para la admisión Qwen.
  [Informe](CT2L_INDEPENDENT_QUALIFICATION.md#comparador-de-historial-y-preparación-de-calificaciones) ·
  [Inventario](TFG_GIT_INTEGRATION_INVENTORY.md#inventario-operativo-de-los-cinco-modelos).

### 2026-12-01 — Consolidación aceptada y preparación de calificaciones reales

El titular acepta las evidencias dentro de sus alcances acreditados.
Se preservan el cierre de E3, los cuatro rankings exhaustivos, la reserva,
las imágenes, las preguntas y respuestas, F5.3 condicionado v2, los
recibos históricos, la calificación CT2L, los 16 veredictos H33, la
admisión por proposiciones, el pliego anterior, las autorizaciones
consumidas y los estados de error. Las 156 pruebas offline de
consolidación siguen acreditadas. B-11 científico sigue abierto.
[Informe y sellos de preparación](QUALIFICACIONES_REALES_PENDIENTES.md).

- **F5.3 híbrido `IMPLEMENTED` / `TESTED` offline, calificación real
  `BLOCKED`.** Puerto aislado en GB10, BF16/SDPA, tokenizer, LMFE,
  KV y rechazo común comprobados. Falta el caso positivo con testimonio
  autorizado y referencia independiente para materializar el scope
  ejecutable y solicitar un único lanzamiento sobre su SHA-256.
- **VLM postdiálogo `TESTED` offline, calificación real `BLOCKED`.**
  Se verificaron 167 activos por montaje y los cierres históricos
  localizados. H33 conserva 16 veredictos previos. Los cierres con
  Top-50 revisados tienen cero afirmaciones admitidas por la política
  visual. El primer handoff nuevo elegible se sellará con fotos
  autorizadas, presupuesto y guardas para un lanzamiento propio.
- **Qwen textual y DQ-Pilot `TESTED` en los montajes archivados,
  validación ciega y robustez `BLOCKED`.** Se conservan 12/17/22/25
  proposiciones y el candidato Q1 v2, Q2 v4, Q3 v5. El comparador es
  común y la referencia de evaluación queda fuera de su entrada.
  El siguiente paso es recibir y precalificar dos diálogos inéditos
  de desarrollo o calibración. Se agruparán etapas sobre los mismos
  checkpoints admitidos cuando exista evidencia, con permisos y
  recibos por operación. H38–H61 y las 50 descripciones definitivas
  quedan fuera de esta preparación.
- **Latencias y plataforma.** Inventario preparado. Continúan 64,29 h
  sin reutilización y 24,90 h con reutilización ideal. CT2L conserva
  GB10 FP32, permiso TF32 de cuBLAS y búsqueda exhaustiva. La vista
  de buffer evita la copia de 5.133.312 bytes con huella idéntica.
  El tiempo operativo se medirá en una operación necesaria. GB10
  secuencial con StageLease para los cinco modelos, CPU para F5.3
  determinista, OSM y agrupamiento, y CT2L CPU en reserva.
- **Verificación.** 93 regresiones localizadas superadas y verificación
  de preparación de selección, cierre y admisión ciega. Cero inferencias
  y descargas. La campaña sigue pendiente de sus dependencias y permiso.
  [Inventario](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/latency-inventory.json) ·
  [Sellos verificados](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/SHA256SUMS).

#### Orden definitivo vigente

1. Consolidación individual de los modelos.
2. Calificaciones reales pendientes.
3. Optimización de latencias.
4. Validación individual e integrada.
5. Frontend interactivo completo.
6. Validación de las ocho configuraciones.
7. Automatización factorial desatendida.
8. Reutilización factorial segura.
9. Custodia y aislamiento.
10. Calibración.
11. Preparación de los 50 expedientes definitivos.
12. Cierre científico de B-11.
13. Reorganización física según las seis fases oficiales.
14. Limpieza principal del repositorio.
15. Documentación técnica exhaustiva.
16. Regresión y reproducibilidad.
17. PR 1 hacia `main`.
18. Congelación experimental.
19. Las 400 ejecuciones, previa autorización.
20. Análisis de resultados.
21. PR 2.

El frontend de escritorio y móvil conserva DialogueVPR, OSM y VLM
seleccionables, Qwen textual y CT2L obligatorios, respuestas personales,
mapa y lista sincronizados, Top-10 y agrupamiento. El factorial conserva
los mismos modelos, configuraciones, prompts, admisión y refinamientos,
observador simulado con Codex, respuestas automáticas, reutilización
segura, registro de fallos y reanudación por checkpoints sin repetir
filas terminales. Las 400 filas se ejecutarán sin intervención manual
cuando su etapa quede autorizada.

### 2026-12-01 — Dos escenas funcionales de desarrollo preparadas y selladas

- **Escenas `FROZEN` para desarrollo funcional.** Se prepararon Centro
  `dev-7c9f` y Retiro `dev-d4b2` desde dos fotografías locales con
  procedencia. Las dos posiciones publicadas caen en el catálogo
  conjunto de 1.671 candidatos. Las descripciones, vistas del observador,
  referencias semánticas y procedencia tienen huellas propias. No se
  incorporaron a la cohorte definitiva.
- **Custodia y fotografía `TESTED` offline.** Cuatro sondas Landlock
  comprobaron denegaciones efectivas de lectura por rol. El montaje
  real y el socket con sus identidades siguen pendientes de acreditación.
  Se depuraron 64 JPEG Mapillary locales con el filtro común de
  exclusión y se preparó el observador automático. La cobertura Top-10
  sigue ligada a rankings futuros. H38–H61 permanece sellado.
- **Qwen textual `TESTED` offline.** Siete decisiones de contrato
  concordantes con las referencias abiertas tras sellar el recibo.
  Centro cubre cinco proposiciones y tiene un plan E0 nativo sellado.
  Retiro conserva dos cláusulas fuera de cobertura y se reserva su
  inferencia E0. El primer lanzamiento que procede es Qwen E0 Centro
  sobre `a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8`,
  condicionado a custodia del montaje real y preflight DQ56.
- **Sucesores `BLOCKED` por entradas reales.** CT2L independiente
  requiere una consulta admitida y su alcance para entrada nueva.
  DQ-Pilot y Codex esperan ranking, panel y pregunta. F5.3 v2 exige
  cobertura y solo habilita selección cuando haya un menú material.
  VLM espera un handoff postdiálogo con claims y vistas elegibles.
  La matriz registra presupuestos, guardas y autorizaciones por etapa.
- **Custodia de resultados y latencias.** Pasó la verificación de
  los 99 archivos. Cero inferencias y descargas. Se mantienen los
  resultados acreditados, el orden definitivo, B-11 científico
  abierto y 64,29 h / 24,90 h provisionales.
  [Expediente, matriz y sellos](ESCENAS_DESARROLLO_CALIFICACION.md).

### 2026-12-01 — Qwen E0 Centro bloqueado por custodia efectiva

- **Autorización condicionada `BLOCKED`, intacta.** Pasaron las huellas
  del alcance `a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8`,
  de los 99 archivos y de los 30 activos del plan nativo. Faltan las
  identidades y el socket autenticado de custodia. El bootstrap DQ56
  vinculado al plan deja la lectura de archivos fuera de sus guardas. Se detuvo
  antes del preflight vivo, con cero arranques, inferencias, reintentos
  y descargas. [Recibo](../.runtime/mvp-general-development/centro-e0-custodia-20261201/custody-readback.json).
- **Retiro `TESTED` offline y E0 en reserva.** Se reprodujo el veto
  `uncovered_literal` en ambos montajes. Se localizaron carencias
  de anclaje al observador, tipo de entidad, construcción de evento
  y referente espacial elíptico. Se propone una ampliación
  composicional estricta con futuros casos inéditos.
  [Diagnóstico](ESCENAS_DESARROLLO_CALIFICACION.md#diagnóstico-offline-de-la-cobertura-de-retiro).
- **Sucesores condicionados.** El SHA-256 ejecutable de CT2L espera
  el checkpoint Qwen admitido. DialogueVPR espera ranking y panel.
  F5.3 condicionado v2 y el VLM postdiálogo conservan sus criterios
  de elegibilidad. Se documentó una autorización compuesta
  propuesta para una trayectoria de hasta tres rondas. La
  calificación científica de B-11 sigue abierta y las estimaciones
  se mantienen en 64,29 h y 24,90 h.
  [Dependencias y propuesta](ESCENAS_DESARROLLO_CALIFICACION.md#continuación-condicionada-de-centro).
- **Próxima tarea.** Acreditar la custodia desde los contextos
  efectivos del pipeline y el observador en el montaje real. Los
  cambios administrativos requieren autorización propia. Si el
  montaje altera elementos ligados al plan, preparar un alcance
  sucesor para autorización expresa. H38–H61 sigue sellado y la
  campaña definitiva mantiene su autorización pendiente.

### 2026-12-01 — Intervención única de custodia y sucesores offline

- **Custodia `BLOCKED` para operación, preparación ampliada.** Se
  confirmó soporte local de namespaces de usuario y montaje sin
  modelos. Se conservan las identidades propuestas, el socket
  autenticado y StageLease único. El protocolo del observador tiene
  enlace verificable con sesión, autorización y terminal de pregunta.
  Quedaron preparadas las sondas para los contextos efectivos y los
  comandos de la intervención única. Falta completar y acreditar
  el despacho supervisor y el montaje DQ56 por operación.
  [Intervención única](PGX_CUSTODIA_INTERVENCION.md) ·
  [Recibo offline](../.runtime/mvp-general-development/pgx-custody-preparation-20261201/preparation-readback.json).
- **Centro E0 `BLOCKED`.** Alcance
  `a7f3180798d6bad7b1eb2a96075480031b7df1cdec245a917bcfd29ad89175a8`
  y autorización vigentes en su expediente histórico. Cambiar el
  bootstrap para el montaje propuesto exige alcance sucesor y
  autorización expresa. Cero inferencias, descargas, cambios de
  host y reintentos.
- **Retiro `TESTED` como desarrollo offline de v3.** El candidato
  admite cuatro proposiciones del control de Retiro. V2 conserva
  su entrada y resultado. Retiro queda reservado para inferencia
  y queda fuera de la evaluación ciega del candidato v3. Su
  generalización requiere controles inéditos y referencia separada.
  [Comparador candidato](ESCENAS_DESARROLLO_CALIFICACION.md#retiro-como-caso-de-desarrollo).
- **Trayectoria compuesta `PROPOSED`.** Manifiesto de hasta tres
  rondas, 18 operaciones, 11 lanzamientos GB10 y tres llamadas del
  observador, con punto de salida en el handoff y cero reintentos.
  Define encadenamiento de huellas y criterios de continuidad y
  detención. B-11 científico sigue abierto. Se conservan E3, CT2L,
  H38–H61, las 50 descripciones y 64,29 h / 24,90 h de estimación.
  [Manifiesto no ejecutable](../config/development_centre_trajectory_proposal.json).

### 2026-12-01 — Despacho PGX, montaje DQ56 y presupuesto compuesto verificados offline

- **Infraestructura `IMPLEMENTED` / `TESTED` offline.** El despacho
  valida identidad, registro, alcance, presencia de custodia, vigencia,
  reserva única y recuperación. Los tres puertos nuevos se importaron
  en el entorno independiente sin importar los runtimes de modelo.
  El bootstrap mantiene PID, cgroup, montaje privado, entradas de solo
  lectura y salida propia. El ensayo descartable ejecutó las sondas
  DQ56 de sockets, persistió el recibo y verificó por metadatos los tres
  nodos CUDA sin contexto de inferencia.
  [Intervención y evidencia](PGX_CUSTODIA_INTERVENCION.md#integración-offline-de-los-tres-puertos-y-del-bootstrap) ·
  [Recibo offline](../.runtime/mvp-general-development/pgx-custody-dispatch-offline-20261201/readback.json).
- **Custodia efectiva `BLOCKED`.** La comprobación previa del host
  obtuvo cero conflictos de identidades, grupos, rutas y unidades
  dedicadas. Faltan el inventario por perfil, la entrega de instalación
  cerrada y las comprobaciones desde las identidades reales. Se
  conservan los 99 archivos, los 30 activos, E0 Centro y su permiso
  singular sin consumir. El bootstrap nuevo exige alcance sucesor.
- **Trayectoria `PROPOSED`.** Cuatro Qwen, cuatro CT2L, tres
  DQ-Pilot, tres paneles, tres respuestas y un handoff. Seis
  aclaraciones como máximo integradas en los tres paquetes de
  respuesta. La validación offline recorre los 18 slots y aplica
  vetos y encadenamiento de huellas. [Alcance v2](../config/development_centre_trajectory_scope_v2.json).
- **Retiro `TESTED` offline, E0 en reserva.** Se añadieron controles
  bilingües con etiquetas separadas. Se conserva v2 como política
  operativa y v3 como candidato de desarrollo acotado a E0.
  [Controles y presupuesto](ESCENAS_DESARROLLO_CALIFICACION.md#verificación-de-las-18-operaciones-y-casos-bilingües-nuevos).
- **Conservación.** Cero inferencias, descargas y cambios
  administrativos. E3 y CT2L acreditados, H38–H61, la cohorte final,
  B-11 científico y el orden del ROADMAP conservan su estado.
  Las estimaciones siguen en 64,29 h y 24,90 h.

### 2026-12-01 — Paquete administrativo PGX y continuidad de Centro

- **Preparación administrativa `READY_FOR_ADMINISTRATIVE_APPROVAL`.**
  El paquete contiene los perfiles y controles de Centro, dos unidades
  estáticas, instalador, aceptación sin inferencia y reversión con
  diario de objetos. La comprobación sin privilegios encontró cero
  conflictos de identidades, grupos, unidades y rutas. StageLease
  estaba libre y 8080 respondió HTTP 200. Las copias mínimas de
  servicios y guardas importan sin Torch, Transformers ni CLIP.
  Las dos unidades pasan la verificación estática y el instalador
  genera un manifiesto de montaje y cinco vectores de veto válidos
  en un directorio temporal. SHA-256 administrativo
  `96e10973e748bd332636140f637802bbff5e17350749bd15224684c20a5ebcfd`.
  [Intervención](PGX_CUSTODIA_INTERVENCION.md) ·
  [Manifiesto administrativo](../config/pgx_custody_administrative_scope.json) ·
  [Inventario](../config/pgx_custody/inventory.json).
- **Custodia efectiva pendiente.** El recibo exige apertura y
  denegación de archivos reales por identidad, escritura acotada,
  autenticación Unix, autorización alterada, vencida y consumida,
  veto de perfiles nativos, bootstrap DQ56, StageLease compartido,
  muestras MemoryGuard, watchdog, liberación y readback 8080.
  La ventana administrativa requiere autorización expresa.
- **Centro pendiente de alcance operativo.** La preparación sucesora
  vincula el E0 histórico sin consumir al primer slot de la
  autorización compuesta v2. Los manifiestos de montaje de cada
  operación, el recibo de custodia y la sesión fijarán su alcance.
  Antes de armar la trayectoria se deben resolver el arranque en modo
  operativo del servicio supervisor y el enlace del factorial al
  despacho y al observador de sesión.
  [Plantilla sucesora](../config/development_centre_e0_successor_template.json) ·
  [Trayectoria v2](../config/development_centre_trajectory_scope_v2.json).

- **DialogueVPR.** Las tres llamadas cubren una pregunta principal y
  hasta dos aclaraciones ya generadas en cada ronda. Una pregunta DQ
  posterior a una respuesta requiere otra inferencia y, si llama al
  observador, otra solicitud. Las actualizaciones Qwen y CT2L se
  contabilizan por separado. Se conservan las 18 operaciones y los
  11 lanzamientos GB10 del manifiesto v2.
- **Conservación.** El expediente Centro de 99 archivos, los 30 activos
  nativos, las 94 pruebas previas y los dos montajes permanecen en
  sus recibos. V2 sigue operativo y v3 queda como candidato offline
  con el caso Retiro en reserva y sus etiquetas bilingües separadas.
  Se mantienen E3, CT2L, H38–H61 y los controles inéditos y ciegos
  pendientes. Cero inferencias, descargas y cambios administrativos
  durante esta preparación.

#### Secuencia de Centro tras la autorización administrativa

1. Aplicar la intervención administrativa expresamente autorizada.
2. Ejecutar la aceptación real de custodia sin inferencia.
3. Acreditar el aislamiento efectivo y conservar el recibo.
4. Fijar montajes y sellar el alcance sucesor de Centro.
5. Autorizar la trayectoria compuesta con E0 ligado a su primer slot.
6. Ejecutar Qwen E0 y la validación ciega.
7. Ejecutar CT2L E0.
8. Ejecutar DialogueVPR con observador automático.
9. Completar las actualizaciones E1–E3.
10. Sellar el handoff final.
11. Calificar el selector F5.3 híbrido cuando exista evidencia elegible.
12. Calificar el VLM postdiálogo cuando existan claims admisibles.
13. Optimizar y validar la integración.

Se mantiene el orden definitivo de integración, calibración, custodia
científica y B-11, las ocho configuraciones, la reorganización por seis
fases, la limpieza, la documentación, PR 1, la congelación, las 400
ejecuciones previa autorización y PR 2. La estimación sigue en
64,29 h sin reutilización y 24,90 h con reutilización ideal.

### 2026-12-02 — Preflight PGX verificado y acceso administrativo pendiente

- **Autorización administrativa recibida.** El titular autorizó la
  intervención, la aceptación sin inferencias y la reversión acotada para el
  manifiesto `96e10973e748bd332636140f637802bbff5e17350749bd15224684c20a5ebcfd`.
  Se cotejaron 17 entradas del paquete, 13 entradas de conservación y los
  18 archivos de la copia local ya exportada.
  [Manifiesto](../config/pgx_custody_administrative_scope.json).
- **Preflight conforme en `dataai-pgx`.** Cero conflictos declarados por el
  paquete, StageLease libre por prueba del lock y sin registro de titular,
  y HTTP 200 en 8080. La revisión de procesos del TFG y contenedores Atlas
  solo encontró el contenedor web ordinario entre las operaciones revisadas.
  El preflight cotejó también la huella del alcance E0 original.
  [Recibo del preflight](../.runtime/mvp-general-development/pgx-custody-administrative-preflight-20261202.json).
- **Intervención `BLOCKED` por autenticación.** La comprobación de solo
  lectura con `sudo -n` devolvió `sudo: a password is required`. La intervención
  se detuvo antes de instalar. Quedan pendientes las pruebas de aceptación
  desde las identidades reales. Hubo cero cambios administrativos, inferencias
  y descargas. La reversión no procedió.
- **Próxima tarea.** Un administrador autenticado en PGX debe aplicar el
  bloque sellado. El recibo de aceptación sin inferencias habilitará las
  comprobaciones de integración operativa. El sellado del sucesor y de la
  autorización compuesta de Centro depende de acreditar la custodia efectiva.
  [Procedimiento administrativo](PGX_CUSTODIA_INTERVENCION.md#comprobación-y-aplicación-de-la-intervención).

### 2026-12-02 — Instalación de custodia acreditada y validación operativa pendiente

- **Instalación administrativa completada.** El titular ejecutó la intervención
  autorizada y el recibo `EFFECTIVE_CUSTODY_VERIFIED` tiene SHA-256
  `d83a0a330a5630f0eecbd93cd15fc08629363608190fc73af417c11d7d28b98b`.
  Se cotejaron las unidades con el paquete, sus invocaciones activas, los
  sockets en escucha y los UID 996, 995, 994 y 1000. El recibo del runner
  acredita el acceso al socket del observador, cuyo directorio deniega el
  acceso directo al operador. Custodio, observador y runner conservan sus
  grupos dedicados y las denegaciones acreditadas de lectura y escritura.
  [Cotejo de la instalación](../.runtime/mvp-general-development/pgx-effective-custody-readback-20261202.json).
- **Aceptación de custodia superada en `probe_only`.** Se recomputaron los
  sellos del montaje, terminal y liberación de la sonda DQ56 y se cotejaron
  las denegaciones de interlocutor, las dos muestras y el veto de MemoryGuard,
  el timeout del watchdog y la retirada del cgroup. El lock de StageLease
  estaba libre y coincide por dispositivo e inodo con el visto por el
  supervisor. El servicio ordinario devolvió HTTP 200 y conservó el SHA-256
  del preflight. El supervisor tiene capacidades a cero y `NoNewPrivileges`.
  Sus grupos NSS efectivos incluyen `docker` y `sudo`. La aceptación acredita
  acceso al socket Docker y al gestor de usuario para la telemetría y el
  watchdog. La ausencia de acceso general a Docker queda acreditada en la
  vista de las sondas del worker.
  [Recibo de la comprobación](../.runtime/mvp-general-development/pgx-effective-custody-readback-20261202.json).
- **Integración operativa en curso.** El inventario de Python verifica 22.172
  archivos de Qwen y DQ-Pilot, y 18.233 de CT2L. La proyección de tres
  subárboles de Qwen y DQ-Pilot excluye bytecode ajeno a RECORD y reduce
  el cierre a 2.975 montajes. CT2L requiere 10. Los tres montajes de activos
  estáticos con el bootstrap candidato pasaron en namespaces descartables
  con 3.012, 48 y 2.996 entradas respectivamente. Incluyen comprobación por
  metadatos de los tres nodos CUDA, acceso de solo lectura, diez rutas de
  control denegadas, guardas de sockets DQ56 y PID recogido. Quedan los
  montajes con entradas concretas de cada operación y la prueba desde
  el supervisor instalado.
  [Inventario proyectado](../.runtime/mvp-general-development/pgx-operational-runtime-bindings-20261202/bindings.json) ·
  [Sondas de activos](../.runtime/mvp-general-development/pgx-operational-runtime-bindings-20261202/candidate-probes/readback.json).
- **Cambios de proyecto en verificación.** El parche candidato corrige el
  sombreado de argumentos del supervisor, espera el gate publicado antes de
  montarlo de solo lectura y valida los solapamientos por ancestros. Se
  probó el arranque con adaptadores simulados y se rechazó un gate de otro PID.
  Los tres adaptadores se importaron con los runtimes de modelo bloqueados.
  El cliente Unix comprueba el UID del par y solo admite una proyección ligada
  al terminal y al recibo de liberación. Pasaron 42 pruebas PGX y factorial.
  La conexión del factorial al despacho y al observador de sesión queda
  pendiente de la emisión de operaciones derivadas y sus permisos.
  [Correcciones de arranque y montaje](../scripts/pgx_operational_corrections.patch) ·
  [Cliente de despacho](../src/tfg_phase0/pgx_supervisor_client.py).
- **Activación operativa pendiente.** El registro activo de root admite las
  pruebas de custodia y la entrega instalada carece de los tres adaptadores.
  Los puertos nativos deben usar el StageLease compartido visto desde la
  unidad. Hace falta un emisor que compruebe el encadenamiento de cada hijo
  dinámico a la autorización única. DQ-Pilot requiere ligar su sesión nativa
  al UUID del despacho. El observador sigue en modo de custodia y requiere
  identidad operativa, cuota y concesiones por terminal de pregunta.
  Una activación administrativa separada exige autorización expresa sobre
  la entrega versionada, el registro y las dos unidades dedicadas.
- **Centro pendiente de alcance ejecutable.** Se cotejaron las 18 operaciones,
  los 11 lanzamientos GB10 y el sello del E0 histórico sin consumir su
  autorización. La evidencia de aislamiento operativo y la vinculación del
  primer slot son requisitos del SHA-256 ejecutable. F5.3 híbrido, VLM
  postdiálogo y B-11 científico siguen pendientes. Se conservan el cierre
  de E3, CT2L independiente, los comparadores v2 y v3, Retiro en reserva,
  H38–H61 y las previsiones de 64,29 h y 24,90 h. Cero inferencias nuevas y
  cero cambios administrativos durante esta comprobación.
  [Trayectoria v2](../config/development_centre_trajectory_scope_v2.json).

### 2026-12-02 — Preparación versionada de la activación Atlas

- **Instalación de custodia acreditada.** El supervisor conserva el acceso
  al socket Docker y al gestor de usuario de UID 1000. Se preparó un
  puerto de telemetría que admite solo la consulta de inventario y devuelve
  el veredicto de la guarda histórica. Se conserva el veto para contenedores
  del pipeline y el fallo cerrado ante una consulta inválida o indisponible.
  La activación exige aislar esa telemetría y limitar el lanzamiento de
  workers a las invocaciones Atlas acreditadas.
  [Frontera operativa](PGX_ACTIVACION_OPERATIVA.md#frontera-de-docker-y-lanzamiento-de-workers).
- **Factorial y observador preparados para validación.** El despacho coteja
  la sesión y la vinculación emitida por otro UID. Registra una entrega
  antes de enviarla, recupera el terminal sin relanzar y comprueba la
  liberación antes de publicar. El factorial admite los puertos PGX para
  texto, recuperación y preguntas. El observador de sesión exige la
  pregunta exacta, su autorización y el terminal DQ liberado. Quedan
  el emisor protegido de operaciones derivadas, las proyecciones completas
  por etapa, la identidad y cuota del observador, y la validación desde
  los servicios instalados.
  [Puertos del factorial](../backend/atlas_api/dialogue_pgx.py) ·
  [Criterios de validación](PGX_ACTIVACION_OPERATIVA.md#criterios-de-la-próxima-validación-efectiva).
- **Entrega versionada de preparación.** El manifiesto de preparación
  referencia las sondas con activos, el recibo de custodia y el inventario.
  Su estado es `BLOCKED_FOR_ACTIVATION` hasta acreditar los canales efectivos,
  preparar la configuración del observador y completar el registro protegido.
  No se realizaron inferencias, descargas ni cambios administrativos.
  [Manifiesto](../.runtime/mvp-general-development/pgx-activation-preparation-v1-20261202/manifest.json) ·
  [Alcance pendiente y reversión](PGX_ACTIVACION_OPERATIVA.md#alcance-administrativo-y-reversión-que-deben-sellarse).
- **Centro pendiente.** Se conserva el presupuesto de 18 operaciones y
  11 lanzamientos GB10 y la autorización histórica de E0. F5.3 híbrido,
  VLM postdiálogo y B-11 científico siguen pendientes. Se mantienen los
  requisitos de cierre, H38–H61, las 400 ejecuciones bajo autorización,
  y las estimaciones provisionales de 64,29 h y 24,90 h.

### 2026-12-02 — Registro de Atlas y validación funcional ordinaria

- **Atlas operativo pendiente.** El compilador candidato restringe el
  lanzamiento a perfiles, montajes, identificación, dueño y límites
  acreditados. El registro deriva 18 ranuras y 11 despachos, exige una
  reserva, conserva la ventana total y encadena solo terminales admitidos
  con liberación. Pasaron 15 pruebas locales de registro, launcher y
  transportes. El supervisor instalado sigue conectado a Docker y al
  gestor de usuario de UID 1000. Quedan la integración en el intermediario
  y la prueba efectiva desde el servicio, el emisor protegido y los
  montajes por operación. La segunda entrega queda sellada para revisión.
  [Activación](PGX_ACTIVACION_OPERATIVA.md#segunda-entrega-de-preparación) ·
  [Manifiesto de preparación](../.runtime/mvp-general-development/pgx-activation-preparation-v2-20261202/manifest.json).
- **Cuenta personal del observador.** Se verificó el binario Codex nativo
  local y se prepararon el login separado por dispositivo y la consulta
  de ventanas de cuota. Pendientes aprovisionamiento y egreso Atlas
  verificado, login del titular y validación del presupuesto. No se
  consultó una cuenta real ni se inició generación.
  [Procedimiento](PGX_OBSERVADOR_CODEX_PERSONAL.md).
- **Validación ordinaria.** Se preparó un solo E0 Qwen sintético,
  con plan nativo, 456 tokens de entrada, 256 de salida, GB10 BF16 y
  permiso singular pendiente. F5.3 necesita un testimonio autorizado con
  menú positivo y revisión semántica independiente. DialogueVPR puede
  usar una nueva escena ordinaria con respuesta humana y un panel local
  admisible. VLM espera un handoff nuevo elegible. Las latencias se medirán
  en operaciones necesarias. Pasaron 13 pruebas JavaScript del frontend.
  [Alcances ordinarios](VALIDACION_FUNCIONAL_ORDINARIA.md).
- **Conservación.** Cero inferencias, descargas y cambios administrativos.
  Centro conserva el presupuesto 18/11 y su permiso histórico sin
  consumir. E3 y CT2L independiente siguen acreditados. H38–H61, la cohorte
  final, B-11 científico y el orden definitivo de la campaña conservan
  sus requisitos. Siguen vigentes 64,29 h y 24,90 h provisionales.

### 2026-12-02 — Veto de Qwen ordinario y nuevos alcances funcionales

- **Qwen E0 consumido.** SHA-256 verificado. Preflight conforme y
  veto `STOPPED_MEMORY` en prefill con PSI del host de 0,36 %.
  La reconciliación acreditó cierre de la invocación, retirada del
  cgroup, ausencia de PID CUDA y StageLease libre. Sin propuesta ni
  decisión de admisión. La pared hasta el terminal fue 30,359 s.
  [Resultado y latencias](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026).
- **F5.3 híbrido preparado.** Caso sintético con decisión material de
  referente, dos alternativas, referencia previa y verificación
  offline de la caché y el decodificador. Pendiente el permiso de un
  lanzamiento sobre `5ec14ca284bdeba2199259c0e17efa6f5c307aba0c91abeec6095436f59c8b41`.
  [Alcance](VALIDACION_FUNCIONAL_ORDINARIA.md#calificación-híbrida-f53).
- **DialogueVPR y VLM.** Nueva escena, E0 sellado, 64 vistas locales y
  trayectoria dependiente de sus propios recibos. Las rondas usan Q1 v2,
  Q2 v4 y Q3 v5. El primer handoff elegible activará la preparación
  del worker conjunto VLM.
  [Escena y trayectoria](VALIDACION_FUNCIONAL_ORDINARIA.md#escena-ordinaria-y-handoff).
- **Atlas.** Segunda entrega cotejada. Candidato local con publicación
  protegida desde reserva, intermediario con registro de invocación y
  unidad para el veredicto fijo de contenedores. Tres pruebas locales
  aprobadas. La transición y reversión siguen en preparación hasta
  completar el despacho efectivo, los materializadores y el egreso
  del observador. Las unidades instaladas siguen en custodia.
  [Manifiesto y bloqueos](PGX_ACTIVACION_OPERATIVA.md#tercera-preparación-local).

### 2026-12-02 — Auditoría offline de MemoryGuard

- **Política vigente.** Se recomienda conservar DQ56 v4, la corrección de
  cierre y los perfiles actuales. En Qwen E0 el PSI de 0,36 % fue global
  y local. Hubo +15.502 páginas de reclaim directo global y +41.014 µs
  de PSI local en el intervalo decisivo. La candidata conserva su STOP.
- **Candidata versionada y desactivada.** Sobre 87 trazas reproducibles
  pasó de 25 a 24 vetos por un caso CPU usado como diseño. Las 86 trazas
  retrospectivas restantes no cambiaron. Las 86 pruebas dirigidas
  incluyen cierre, memoria, registro Atlas y puertos factoriales.
  [Auditoría, política y resultados](MEMORYGUARD_GB10_AUDIT.md).
- **Siguiente paso funcional.** Validar en sombra durante las operaciones
  necesarias y autorizadas de F5.3, Qwen E0 sucesor, DialogueVPR y VLM
  elegible. Reutilizar la calificación CT2L. La autorización singular
  de F5.3 sigue disponible y los alcances nuevos requieren cotejo y,
  cuando corresponda, permiso expreso.
- **Campaña y Atlas.** Preparar un fallo aplazable con prueba protegida de
  ausencia de reserva y un límite de espera. Conservar reconciliación,
  checkpoints idempotentes, denominador y cero reintentos de terminales
  bajo la autorización actual. El esqueleto de integración Atlas usa el
  mismo evaluador DQ56, y la prueba efectiva, autenticación personal y
  egreso siguen pendientes. Centro conserva 18 operaciones y 11
  lanzamientos GB10 y su permiso histórico de E0. H38–H61 continúa
  sellado. No se han consumido permisos ni lanzado filas de campaña.

### 2026-12-02 — Cierre de MemoryGuard y reanudación ordinaria

- **MemoryGuard cerrado.** El titular mantiene DQ56 v4 y sus umbrales.
  Se conservan 86 pruebas offline, 87 trazas, 6.315 muestras y la
  candidata desactivada. La política operativa registró 25 vetos y nueve
  avisos en el replay de auditoría. La candidata registró 24 y diez.
  [Auditoría](MEMORYGUARD_GB10_AUDIT.md).
- **F5.3 `STOPPED_MEMORY`, calificación pendiente.** El único permiso
  se consumió tras preflight conforme. El veto llegó a 0,964 s del
  prefill, con PSI global 0,18 %, delta local 7.210 µs y reclaim directo
  global +136 páginas. La reconciliación liberó los recursos. La
  candidata reprodujo las 16 decisiones originales en sombra. La
  selección y validación semántica quedaron censuradas.
  [Resultado y recibos](VALIDACION_FUNCIONAL_ORDINARIA.md#calificación-f53-del-2-de-diciembre-de-2026).
- **Siguiente paso autorizado pendiente.** Qwen E0 sucesor conserva el
  caso sintético, los 456 tokens y el plan nativo. El SHA-256
  `a2400b998fe06df77c23f4af82e40503e0db95dab66199a2e8ec561c2e79782c`
  espera autorización singular y preflight vivo. La revisión de
  proposiciones forma parte de su aceptación funcional.
  [Alcance](VALIDACION_FUNCIONAL_ORDINARIA.md#sucesor-de-qwen-textual-e0).
- **DialogueVPR y VLM.** Se cotejaron 30 activos del E0 de 458 tokens y
  las huellas, exclusiones y legibilidad de 64 JPEG. Se conservan Q1 v2,
  Q2 v4, Q3 v5 y la calificación CT2L. Cada descendiente depende de
  terminales admitidos y liberados. VLM espera el primer handoff elegible.
  [Plan](VALIDACION_FUNCIONAL_ORDINARIA.md#trayectoria-ordinaria-verificada).
- **Atlas y campaña.** Cuarta preparación local, 24 pruebas, y verificación
  de los dos servicios en custodia. Pendiente el cableado de los puertos,
  aceptación de límites, montajes y registro, autorización administrativa,
  egreso, binario, autenticación personal y cuota. Centro conserva 18
  operaciones, 11 lanzamientos y su autorización histórica E0 disponible.
  En campaña, se conserva la propuesta de aplazamiento previo a reserva y
  reanudación por recibos. Los intentos adicionales requieren su propio
  alcance. H38–H61, las 50 descripciones definitivas y las 400 filas
  permanecen fuera de estas validaciones.
  [Estado Atlas](PGX_ACTIVACION_OPERATIVA.md#cuarta-preparación-local).

### 2026-12-02 — Sucesor Qwen y ventana pasiva en GB10

- **Qwen textual.** El SHA-256 autorizado coincidió. Se completó un único
  lanzamiento GB10 BF16 SDPA con 456 tokens de entrada, 33 de salida y
  liberación acreditada. La admisión v1 devolvió `admitted`. El cotejo
  independiente dejó pendiente la relación que atribuye los arcos al
  puente. Candidata de admisión general offline con controles de cantidad,
  modalidad, negación, relación, atributos y correcciones explícitas.
  [Recibos y cotejo](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado).
- **Estabilidad.** Ventana pasiva limpia de 31 muestras y dos preflights
  conformes. DQ56 v4 y la candidata en sombra coincidieron en 22 OK.
  Comparación offline de los vetos de Qwen y F5.3 con esta sesión y los
  controles ATS completos. Precondiciones conservadas y presión causal
  indeterminada. Quedan en estudio las alternativas de prefill, memoria
  auxiliar, ciclo de vida y ventanas de baja presión.
  [Comparación y estrategia](MEMORYGUARD_GB10_AUDIT.md#contraste-de-los-dos-vetos-y-el-sucesor-ordinario).
- **F5.3, DialogueVPR y VLM.** Sucesor F5.3 condicionado v2 verificado
  con el mismo menú, anotación y criterios. Pendiente autorización
  singular sobre `6413d6fdc12ac0920440a0c84032fa399813536b34751e3e9263d317ae3aaace`.
  Trayectoria ordinaria de 18 etapas y 11 lanzamientos cotejada con
  E0 de 458 tokens, 64 vistas locales, Q1 v2, Q2 v4 y Q3 v5. El E0
  ordinario requiere permiso propio. Cada ronda actualiza con Qwen y
  recupera con CT2L tras la respuesta. VLM espera el handoff elegible.
  [F5.3 sucesor y trayectoria](VALIDACION_FUNCIONAL_ORDINARIA.md#alcance-sucesor-f53-condicionado-v2).
- **Atlas.** Avance offline de las proyecciones y vinculación de las tres
  identidades nativas con el registro protegido. La integración con el
  intermediario y la aceptación desde los servicios siguen pendientes.
  Centro conserva sus 18 operaciones, 11 lanzamientos y la autorización
  E0 histórica disponible. H38–H61, las descripciones definitivas y la
  campaña quedan fuera del trabajo funcional.
  [Quinta preparación](PGX_ACTIVACION_OPERATIVA.md#quinta-preparación-local).

### 2026-12-02 — Resultado F5.3 y calificación independiente de Qwen preparada

- **F5.3 condicionado v2.** Se consumió el permiso sobre `6413d6fdc12a`.
  Ventana limpia, dos preflights conformes, 215 tokens de entrada, caché
  de 238 y 11 tokens de salida. El selector devolvió `{"p32":"?"}` con
  EOS. La iglesia era la elección de referencia. El resultado fue
  `coverage_blocked` y el control positivo offline pasó el validador
  común. Postflight y StageLease acreditaron liberación. Cero reintentos
  y respaldo CPU. [Recibo](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).
- **Qwen.** Prompt candidato con preservación de proposiciones, referentes
  y alcance. Comparador v3 para ambos montajes con política de terminales
  sin revisión humana obligatoria. Pasaron 112 pruebas, incluidas las 86
  previas. En 23 controles independientes hubo cero falsos positivos,
  dos falsos negativos y una ambigüedad retenida. Alcance textual
  `705c9446a1e79c6ea15bb712e3490b5f61cc759634f2a8528d62136dbcf9ede8`
  pendiente de autorización para un intento por cada uno de dos casos.
  [Diferencias y alcance](VALIDACION_FUNCIONAL_ORDINARIA.md#fidelidad-semántica-general-de-qwen).
- **Memoria, DialogueVPR y VLM.** Ambos sucesores registraron 22 OK DQ56
  con replay en sombra concordante. La estrategia de campaña cuantifica
  el coste de las ventanas y mantiene la causalidad abierta. La trayectoria
  ordinaria conserva 18 etapas, 64 vistas, E0 de 458 tokens y Q1 v2,
  Q2 v4 y Q3 v5. El VLM conjunto espera el handoff con evidencia visual.
  [Coste y muestreo](MEMORYGUARD_GB10_AUDIT.md#ventanas-pasivas-y-coste-en-campaña) ·
  [Continuidad](../.runtime/mvp-general-development/validation-resumption-20261202/dialoguevlm-continuity-20261202.json).
- **Atlas.** 53 pruebas del cableado candidato, con intermediario y
  veredicto fijo de contenedores en los tres puertos. Siguen pendientes
  los resolutores y servicios efectivos, sus denegaciones, el registro y
  los montajes derivados, egreso, aprovisionamiento y autenticación de
  Codex, cuota y alcance administrativo. Centro conserva 18 operaciones,
  11 lanzamientos GB10 y su permiso histórico E0. Se preservan las fases
  posteriores del plan. [Entrega local](PGX_ACTIVACION_OPERATIVA.md#sexta-preparación-local).

### 2026-12-02 — Resultado independiente de Qwen y candidata F5.3 auditada

- **Qwen textual, pendiente de calificación funcional.** Permiso sobre
  `705c9446a1e7` consumido con los dos únicos lanzamientos. Ambos dieron
  `SUCCEEDED`, EOS y liberación. La admisión rechazó ambos por forma JSON.
  El cotejo separado encontró menor precisión del referente «El muro» y
  pérdida de visibilidad del pabellón. Cero reintentos, fallbacks y
  descargas. DQ56 v4 y la sombra coincidieron en 35 y 36 OK.
  [Informes por caso y latencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-qwen-en-los-dos-casos-independientes).
- **Admisión común de texto, candidata offline.** Las reglas de posición
  lateral y humedad elevaron a 12/12 los fieles aceptados en 23 controles.
  Se mantuvieron los 10/10 rechazos incorrectos y la ambigüedad retenida.
  Se conservaron los 112 resultados previos. La regresión conjunta de
  Qwen y F5.3 pasó 253 pruebas. La política desatendida propuesta conserva
  código y denominador de cada terminal sin publicar evidencia no admitida.
  [Resultado offline](VALIDACION_FUNCIONAL_ORDINARIA.md#equivalencias-bilingües-candidatas-v4).
- **F5.3, calificación real pendiente.** La iglesia tiene más apoyo en el
  discurso histórico y queda abierta la proximidad simultánea. El
  validador admite estructuralmente `1` y `2`. `?` respeta el esquema y
  veta la publicación por cobertura. El alcance
  `89e424b1c833be70b4457dddd28440fcc9afe1cba7dd9738de2d841b02f93dcc`
  quedó preparado offline para dos inferencias nuevas, una de selección
  sustentada y una de abstención, pendientes de permiso expreso.
  [Auditoría, controles y sello](VALIDACION_FUNCIONAL_ORDINARIA.md#auditoría-de-la-abstención-f53-y-alcance-candidato).
- **DialogueVPR y VLM, preparación comprobada.** E0, 30 activos, 64 vistas
  locales y 18 etapas conservadas. E0 de 458 tokens, Q1 v2, Q2 v4, Q3 v5,
  Top-50/Top-10 y CT2L ya acreditado. La trayectoria depende de acreditar
  el contrato y la fidelidad textual y de recibir su permiso. El VLM
  postdiálogo depende del primer handoff con evidencia visual admisible.
  [Recibo](../.runtime/mvp-general-development/validation-resumption-20261202/ordinary-trajectory-after-qwen.json).
- **Atlas, aceptación real pendiente.** El PID del supervisor aún tiene
  grupo Docker y montajes del gestor de usuario. Faltan las dos unidades
  restringidas, registro derivado y montajes efectivos, egreso, Codex y
  cuota en el contexto final. Las 53 pruebas y la autorización E0 de
  Centro se verificaron. HTTP 8080 respondió 200. Cero cambios
  administrativos. [Cotejo de las unidades](PGX_ACTIVACION_OPERATIVA.md#cotejo-de-las-unidades-instaladas-tras-qwen).
- **Próxima tarea en la línea funcional.** Resolver conjuntamente el
  contrato E0 de Qwen y la conservación de visibilidad y referentes con
  un diseño predeclarado y controles offline. El nuevo alcance F5.3 se
  puede autorizar de forma independiente. La cohorte científica y el
  presupuesto de las 400 corridas continúan pendientes de autorización.

### 2026-12-02 — Respaldo intermedio de la rama main

- **Código y documentación.** Se integró el estado versionable de los
  checkouts principal y MapLibre PGX. Se cotejaron los árboles auxiliares
  y se conservaron las variantes publicables en el historial. Los
  perfiles candidatos conservan sus permisos y estado de validación.
- **Custodia.** Se excluyeron los activos privados, pesos, entornos,
  referencias reservadas, autorizaciones operativas y las ediciones
  locales de la memoria LaTeX. H38–H61 continúa sellado.
- **Continuidad.** El alcance F5.3 pendiente conserva su SHA-256.
  Las validaciones se pausaron durante el respaldo, con cero
  inferencias. El siguiente paso sigue siendo cerrar el contrato y
  la fidelidad de Qwen y calificar F5.3 con su autorización propia.
  La futura PR 1 y la congelación experimental siguen en el plan.
  [Inventario del respaldo](BACKUP_MAIN_2026-12-02.md).
