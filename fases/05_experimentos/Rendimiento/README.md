# Rendimiento y reproducción CPU–GB10

## 1. Objetivo

Medir el tiempo hasta recibir un resultado utilizable y localizar los costes que condicionan una ejecución completa.

## 2. Funcionalidad

### Criterio de interpretación · desarrollo exterior

La variable principal es el tiempo de pared desde el registro hasta el Top-10 visible en una consulta nueva. Se separan TTFT, espera, preflight, mapeo, generación, revisión y liberación. Los antecedentes DQ56, perfiles concisos y residencia CPU no cambian la restricción GB10. La caída histórica de generación de 65,79 % en un par E1 coexistió con TTFT de 129,47 s. El control efectivo actual tardó 1.045,20 s y la generación sumó 24,31 s. Priorizar las transiciones.

[Desglose y límites](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md) · [Comparador sin despacho](contrastar_ronda.py). Desde la raíz, `PYTHONPATH=. python3 -B fases/05_experimentos/Rendimiento/contrastar_ronda.py .runtime/mvp-general-development/disponibilidad-1312` contrasta la propuesta contra el control. Los cuatro cortes de prefijo de `fases/05_experimentos/Rendimiento/tests/test_development_round_trial.py` simulan una interrupción entre hijos. Un corte con un hijo en vuelo exige conciliación externa.

[Implementación y reproducción](../../04_integracion_ia/Infraestructura/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

La mejor pared V08 de desarrollo sigue en 916,73 s desde la admisión. La trayectoria usa recuperaciones exactas en E2 y E3 y conserva tres preguntas admitidas y Top-10 final. La resta de 309,03 s de esperas deja 607,70 s en ese cálculo aritmético. Una medición nueva debe incluir las esperas reales, los vetos y el cierre. Recibo V08 (evidencia local) · Desglose (evidencia local).

## 3. Modelo, versión y procedencia

Cada medida pertenece a una combinación de modelo, política de carga, revisión del controlador, dispositivo y estado inicial. Registrar esos identificadores con la muestra.

## 4. Características técnicas

Distinguir arranque en frío, proceso residente, tiempo hasta el primer token y duración completa. Conservar también los picos de memoria y los motivos de parada.

## 5. Arquitectura

Desde la solicitud hasta la salida visible intervienen el registro, la admisión, los trabajadores, las revisiones y las liberaciones. La contabilidad incluye las esperas observadas.

## 6. Fundamentos

La resta entre dos marcas del mismo reloj da el intervalo de pared. Sumar etapas solapadas puede contarlo dos veces.

## 7. Algoritmos y fórmulas

Para un bloque completo sumar los intervalos exclusivos y las esperas externas al cómputo. Una proyección conserva la identidad de origen y su coste de consulta se mide por separado.

## 8. Implementación del TFG

<a id="docs-app_performance_and_ux_audit"></a>

<a id="docs-app_performance_and_ux_audit-auditoría-de-rendimiento-y-experiencia-de-la-aplicación"></a>

### Auditoría de rendimiento y experiencia de la aplicación

<a id="docs-app_performance_and_ux_audit-alcance"></a>

#### Alcance

La auditoría compara el MVP residente con la aplicación FreeText integrada sin
ejecutar una inferencia nueva. Se usó en lectura una sesión iniciada por el
operador y ya persistida en `atlas-app-state`. No se respondió esa sesión ni se
abrió GT, VLM o H38-H61.

<a id="docs-app_performance_and_ux_audit-medición-e0-real"></a>

#### Medición E0 real

Sesión observada:
`freetext-application-ID_LOCAL`.

| Componente | Tiempo observado | Evidencia |
|---|---:|---|
| E0 completo | 134,813 s | `latency_ms.transitions` |
| Qwen, eventos running→completed | 119,296 s | eventos 3–4 |
| Generación Qwen interna | 3,046 s | `freetext-en-0.json` |
| Carga de pesos Qwen | ~93 s | supervisor, 399 pesos |
| CrossText2Loc, eventos running→completed | 15,491 s | eventos 5–6 |
| Resource gates mínimos | 16 s/E0 | dos gates, 5 muestras y 4 esperas de 2 s |
| Ranking | 253 candidatos; Top-10 público | `ranking-0.json` y sesión pública |

Los eventos demuestran que el Top-10 y la primera pregunta existían en backend
al terminar E0. La ausencia percibida procedía del recovery/frontend, que no
reabría SSE tras recargar una sesión `pending/running` y ocultaba errores.

<a id="docs-app_performance_and_ux_audit-diferencia-con-el-mvp-original"></a>

#### Diferencia con el MVP original

El MVP original mantenía CrossText2Loc y, si se habilitaba, Qwen residentes en el
lifespan de FastAPI. La aplicación integrada usa procesos efímeros por etapa para
garantizar liberación de GPU:

- hasta cuatro cargas Qwen;
- hasta cuatro cargas CrossText2Loc;
- dos resource gates por etapa;
- persistencia durable e idempotencia adicionales.

La búsqueda exhaustiva residente de CrossText2Loc está históricamente en
milisegundos; la mayor diferencia actual es la carga/descarga de modelos, no la
similitud coseno ni el catálogo.

<a id="docs-app_performance_and_ux_audit-optimización-implementada"></a>

#### Optimización implementada

D098 v2 incorpora un executor residente lazy: Qwen y CT2L se cargan al primer
uso, no al arrancar Compose, y se reutilizan entre E0-E3 y sesiones. Un único
`ModelGate`, un lock residente y un worker Uvicorn impiden concurrencia GPU. Cada
carga física tiene su preflight propio y la telemetría vive en sidecars fuera de
los rankings científicos. E0 v2 fue ejecutado posteriormente por el operador y confirmó convivencia
Qwen/CT2L; E1 reutilizó Qwen, pero la salida fue rechazada por validación antes de
CT2L. El recorrido E1-E3 completo sigue pendiente.

Los máximos de carga del perfil permanecen como unidades conservadoras de
presupuesto. Las cargas físicas se observan por separado en sidecars
`eN-qwen-runtime.json` y `eN-crosstext2loc-runtime.json`; normalmente solo E0
debe cargar y E1-E3 deben registrar `cache_hit=true`.

<a id="docs-app_performance_and_ux_audit-correcciones-funcionales"></a>

#### Correcciones funcionales

- Recovery reabre SSE para sesiones `pending/running`.
- Reconexiones quedan ligadas a generación y `session_id`.
- Errores FreeText son visibles.
- La operation ID se elimina tras creación confirmada.
- Una sesión terminal ofrece «Nueva búsqueda» sin borrar estado backend.
- E0 cambia a mapa/resultados en móvil y conserva el último ranking válido.
- El mapa es dominante; DialogueVPR queda en sidebar o panel móvil.

<a id="docs-app_performance_and_ux_audit-política-3d-visual"></a>

#### Política 3D visual

La capa MapLibre usa, en orden:

1. `height` OSM numérica explícita;
2. `building:levels × 3 m` como estimación visual;
3. 9 m como fallback visual.

`min_height` se respeta cuando existe. Colores diferentes distinguen altura
explícita, niveles y fallback. La regla solo afecta al estilo MapLibre: no cambia
PMTiles, catálogo, asociaciones, embeddings ni rankings. Chromium observó 4.800
extrusiones visibles y 8.031 features fuente en la cámara del despliegue final.
El recuento varía con teselas, zoom y encuadre y no es un censo de edificios.

<a id="docs-app_performance_and_ux_audit-evidencia-visual"></a>

#### Evidencia visual

- [Escritorio con MapLibre 3D](../../04_integracion_ia/Frontend/capturas/integrated-app-desktop-3d.png).
- [Vista móvil responsive](../../04_integracion_ia/Frontend/capturas/integrated-app-mobile.png).

Las capturas fueron producidas por Chromium sobre la sesión persistida, sin POST
ni inferencia. La comprobación automática validó dimensiones, ausencia de
overflow, Top-10, pregunta, canvas y extrusiones; este agente no dispone de
capacidad de inspección visual de píxeles, por lo que queda pendiente la revisión
humana estética desde Windows.

## 9. Entradas y salidas

La traza recoge marcas de etapa, resultado de admisión, uso de recursos, referencia a la operación y estado de salida. El resumen conserva duración y recuentos por variante.

## 10. Integración

El [análisis factorial](../../06_analisis_documentacion/latencia_factorial.py) contrasta recorridos y verifica los orígenes antes de comparar costes.

## 11. Configuración

Separar la ejecución física independiente de una configuración con reutilización. Documentar la política de respuestas del observador y la vigencia de cada ventana.

## 12. Dependencias

Las comparaciones de consumo requieren el mismo alcance de cgroup y la misma forma de obtener el máximo. Las series anteriores conservan las limitaciones de su monitor.

## 13. Dispositivo y justificación

<a id="04-integracion-ia-estudio_experimental_cpu_gb10"></a>

<a id="04-integracion-ia-estudio_experimental_cpu_gb10-estudio-experimental-cpugb10"></a>

### Estudio experimental CPU–GB10

<a id="04-integracion-ia-estudio_experimental_cpu_gb10-presupuesto-previo--2-de-diciembre-de-2026"></a>

#### Presupuesto previo · 2 de diciembre de 2026

El estudio parte del E0 ordinario admitido del expediente `dialoguevpr-ordinary-stable-memory-r3-20261202`, la calificación CT2L E3 y el paquete de memoria de DQ56 v4. El corpus definitivo, H38–H61, Centro E0 histórico y el GT quedan fuera del estudio. Los relojes del experimento empiezan al registrar el presupuesto. El límite es de ocho horas de trabajo, con expedientes de trayectoria de hasta 90 minutos cada uno. La espera de respuestas humanas se registra aparte y dentro de la vigencia del expediente. Tras caducar un expediente se verifica su estado durable antes de continuar.

| Configuración solicitada | Prioridad y operación nueva presupuestada |
|---|---|
| A · GB10 secuencial | Línea base archivada. Los dos vetos CT2L E0 consumen el intento original y su único reintento. |
| B · GB10 con residencia selectiva | Hasta cuatro escalones supervisados: Qwen + CT2L, Qwen + DQ-Pilot, CT2L + DQ-Pilot y el trío. Cada escalón admite hasta tres cargas y seis inferencias secuenciales. Estudiar primero la reutilización Qwen/F5.3 y añadir VLM solamente con un presupuesto de memoria acreditado. |
| C · CT2L y F5.3 en CPU | Primera candidata para recuperar el E0 con CT2L FP32, cuatro hilos y el perfil CPU declarado. GB10 para Qwen, DQ-Pilot y VLM. Si el selector F5.3 CPU carece de puerto acreditado, queda como rama de contraste. |
| D · F5.3 en CPU | Condicionada a la estabilidad de CT2L GB10 con residencia y a la calificación del selector F5.3 CPU. |
| E · Qwen, CT2L y F5.3 en CPU | Alternativa si se reproduce un veto de Qwen en GB10 con entradas comparables. |
| F · Respaldo CPU | Referencias archivadas por componente. Probar de forma dirigida si el puerto aislado y la latencia lo permiten. |
| Híbrida con selector F5.3 GB10 | Variante de C con CT2L en CPU y selector F5.3 bajo demanda en GB10 cuando corresponda. OSM, geometría, agrupamiento y las operaciones deterministas de F5.3 se mantienen en CPU. |

Máximo de 24 cargas y 36 inferencias adicionales para calificación por componente y residencia, incluidos los reintentos y la incorporación condicional de VLM. Máximo de cuatro expedientes de trayectoria, uno de selección desde el E0 admitido y tres de acreditación, al menos uno en frío. Cada expediente admite hasta 18 operaciones E0–E3, 11 cargas y 11 inferencias de diálogo, más hasta dos cargas y cuatro inferencias para selector F5.3 y VLM. Los totales de estudio son 76 cargas y 96 inferencias. Solo se permite un nuevo intento justificado por condición fallida y dentro de esos totales. Los terminales previos conservan sus consumos. El número de rondas queda limitado a tres por expediente. DQ-Pilot genera las preguntas y su publicación suspende el avance hasta recibir una respuesta humana.

Los ensayos de residencia requieren una única autoridad de StageLease que abarque carga, espera acotada, inferencias serializadas y liberación, con supervisión DQ56 continua y verificación del cgroup propio. Los puertos históricos se verifican antes de reutilizarlos. Antes de cada incorporación deben conocerse el techo del cgroup, su `memory.current`, el mínimo `MemAvailable` del preflight y el peor incremento observado con un alcance comparable. Debe quedar margen para el siguiente pico, sus temporales y la reserva exigida por el perfil. Una incógnita crítica impide el escalón. Los resultados del asignador CUDA, RSS y cgroup se atribuyen a su ámbito y se interpretan sobre la misma memoria unificada. No se fuerza un OOM.

Se exige postflight conforme, liberación del cgroup y StageLease, caducidad verificable y cero terminales de memoria en las trayectorias acreditadas. Cada comparación mantiene entradas, checkpoint, perfil, panel y presupuestos de generación. La admisión conserva gramática y fidelidad Qwen, galería exhaustiva y desempate CT2L, Top‑50/Top‑10, procedencia de fotos y claims, y los controles de F5.3, OSM y VLM. CT2L CPU FP32 se evalúa como perfil propio mediante repetición, composición y orden de Top‑50 y efectos en los refinamientos. Se conservan las tolerancias y el veredicto del contraste CPU–GB10. Un veto de memoria, recurso sin verificar, frontera de custodia no reproducible o fallo de admisión suspende el escalón. Solo se retoma desde un checkpoint admitido con huella cotejada y liberación demostrada. Se descarta la alternativa que requiera un cambio administrativo o de los umbrales de MemoryGuard.

## 14. Optimizaciones

### Comparación pendiente tras recuperar GB10

Qwen textual y DQ-Pilot ocupan juntos 714,19 s, el 77,9 % de la pared
medida. CT2L ocupa 51,26 s, la preparación de paneles 25,40 s, el
extractor determinista con OSM 6,11 s y VLM 106,50 s. Los intervalos
de esas etapas suman 903,46 s. Los 13,27 s restantes incluyen
observación, revisión y coordinación fuera de esos estados. Las
esperas de estabilidad se contabilizan dentro de sus etapas.

| Orden | Cambio o contraste a medir | Igualdad y evidencia exigidas |
|---|---|---|
| 1 | Baseline nueva con readmisión automática, proyección exacta CT2L y guardas vigentes. Comparar por separado el reloj desde el primer envío y desde la admisión. | Registrar tiempo por transición SSE, carga/verificación de pesos, TTFT, generación, CPU de preparación, espera, observación y liberación. Conservar 1.671 resultados por ranking, 50 en reserva y Top-10 final. |
| 2 | Evitar cálculos CT2L repetidos y readmitir terminales liberados por identidad. Comparar dos ejecuciones físicas E0/E1 más E2/E3 proyectadas con la alternativa física. | Texto cartográfico y tokens idénticos, misma galería y cosenos, mismo orden y enlace de Q3 con la proyección E2. Cada divergencia usa el camino físico. |
| 3 | Comparar cargas aisladas de Qwen y selector con reutilización supervisada del mismo checkpoint compatible. Probar primero un Qwen textual con un menú corto. | Misma versión, tokenizer y BF16, cachés por operación, una autoridad, presupuesto de memoria y caducidad de la residencia. Medir carga, primera salida, memoria y retirada. Abstención y fidelidad deben pasar por separado. |
| 4 | Reducir reintentos de DQ-Pilot mediante la admisión y el historial ya corregidos. Verificar el efecto del monitor continuo y del preflight reutilizable. | Dos intentos por ronda, preguntas A/B observables y controles C, panel sellado, ventana de estabilidad válida, sin vetos ni reutilización de permisos. |
| 5 | Reutilizar preparación visual exacta o veredictos de un lote ya liberado. | Igualdad de vistas, orden, prompts, gate, claims, versiones y atribución de evidencia. Cotejar ajustes y fallback con el mismo ranking base. |

Mantener la referencia de 600 s como objetivo. Alcanzarla desde 916,73 s
requeriría reducir 316,73 s. Incluso restando aritméticamente los 309,03 s
de espera quedarían 7,70 s por reducir. Los ensayos emparejados fijan cada
entrada antes de ejecutar y registran medianas, número de operaciones y
recuperaciones. Una mejora aislada requiere una V08 completa para
atribuirle un efecto de extremo a extremo.

## 15. Problemas encontrados

Una espera por autorización puede dominar la latencia. Descontarla retrospectivamente no predice cuánto tardará la versión desatendida.

## 16. Soluciones

Instrumentar el inicio y fin de la espera y comprobar una sesión nueva con permisos efectivos. Registrar cuánto duró hasta el cierre aunque el resultado quede vetado.

## 17. Experimentos

<a id="docs-app_test_results"></a>

<a id="docs-app_test_results-resultados-de-pruebas-de-la-aplicación"></a>

### Resultados de pruebas de la aplicación

- Backend/API/admisión/Compose/regresiones: `83 passed`.
- Frontend: `50 passed`, `1 skipped` por PMTiles unitario opcional.
- Vite build: PASS con warning de chunk MapLibre existente.
- `APP_DISABLED_BROWSER_PASS`: stack real, perfil pendiente, MapLibre y cero POST.
- `APP_FLOW_BROWSER_PASS`: API fake, creación, Q1-Q3, E0-E3, mapa estable y recarga.
- `FREETEXT_NGINX_INTEGRATION_PASS`: SSE incremental/replay/GET.
- `nginx -t`, Compose config, `py_compile` y `git diff --check`: PASS.

Los fakes validan integración y contratos, no inferencia real. No se cargaron
Qwen, CrossText2Loc ni VLM en esta integración.

<a id="docs-app_test_results-prueba-gpu-autorizada"></a>

#### Prueba GPU autorizada

- Sesión: `freetext-application-ID_LOCAL`.
- Resultado: `failed`, `runtime_error_no_retry`, antes de cargar Qwen.
- Reserva durable: E0, 1 Qwen, 1 CT2L y 1 pregunta; sin refund ni retry.
- Causa: resource gate no pudo consultar Ollama desde la red interna (`URLError`).
- Modelos residentes después del fallo: ninguno.
- Corrección posterior: sidecar allowlist `resource-monitor` para `/api/ps`.
- Repetición automatizada por el agente: no ejecutada; requiere autorización
  nueva. El uso interactivo iniciado por el operador sigue cubierto por D098.

Una sesión interactiva posterior iniciada por el operador verificó el fix del
resource monitor y completó E0: 134,813 s, 253 candidatos exhaustivos, Top-10 y
primera pregunta. Qwen ocupó 119,296 s por eventos (3,046 s de generación) y
CrossText2Loc 15,491 s. El agente no la respondió. Antes del runtime residente,
la sesión se archivó íntegramente (manifest `a06e6401…`) y quedó `unknown` con
motivo `runtime_identity_superseded_no_retry`; no es completed ni failed. E1-E3
no se revalidaron.

<a id="docs-app_test_results-runtime-residente-v2"></a>

#### Runtime residente v2

- Perfil: `freetext-application-pgx-20261116-v2`.
- Executor identity SHA-256: `6f7adaab8e667cc66fea0cbd1c43f5e019d478fb3da6faee74a95a0e507048d6`.
- Startup: readiness `resident-sequential-lazy-v1`, cero POST y cero modelos.
- CPU: cargas fake Qwen/CT2L únicas, cache hits E1, cierre, contratos CT2L,
  supersession e idempotencia.
- GPU v2: E0 y un intento E1 fueron ejecutados posteriormente por el operador;
  Qwen/CT2L coexistieron en E0. E1 Qwen fue cache hit y su salida fue rechazada
  por validación antes de CT2L. No se afirma todavía E1-E3 completo.

<a id="docs-app_test_results-corrección-sse-de-subcomponentes"></a>

#### Corrección SSE de subcomponentes

- Causa: `E0_qwen: completed` se trataba como fin global y cerraba EventSource.
- Corrección: eventos `E0-E3_(qwen|crosstext2loc)` nunca cierran SSE; solo límites
  globales de sesión reconcilian y publican snapshots/preguntas.
- GET `pending/running`: reabre SSE con el último event ID.
- Carrera GET-running/historial-terminal: segundo GET antes de reabrir.
- `APP_FLOW_BROWSER_PASS`: recarga durante E0 y E2, E0-E3, nueva búsqueda y fallo
  E1 posterior conservando exactamente el Top-10 previo.
- `FREETEXT_NGINX_INTEGRATION_PASS`: Qwen completed → CT2L running/completed →
  E0 waiting_user, desconexión y reanudación `after=2`, sin POST duplicado.
- Chromium real: sesión final `failed` recuperada con 10 candidatos E0, último
  evento E1 failed y cero POST.
- `DESIGN_MODAL_RESPONSIVE_PASS`: mapa 70,9 %, sidebar 29,1 %, modal nativo con
  foco, bottom sheet móvil, composer y cero overflow.

## 18. Resultados positivos y negativos

<a id="04-integracion-ia-resultados_estudio_cpu_gb10"></a>

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-resultados-del-estudio-experimental-cpugb10"></a>

### Resultados del estudio experimental CPU–GB10

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-perfil-común-de-desarrollo-para-las-ocho-variantes"></a>

#### Perfil común de desarrollo para las ocho variantes

CrossText2Loc CPU FP32 con cuatro hilos es el perfil de desarrollo
seleccionado para las ocho variantes nuevas. La misma entrada E3 de H33
midió 26,81 s en CPU y 83,39 s en GB10, de los que 53,53 s fueron espera
de estabilidad. Coincidieron el orden Top-10 y la composición Top-50.
La máxima diferencia absoluta de coseno fue 0,0002245. Una entrada nueva
en H26 E0 midió 25,90 s hasta liberación y recorrió las 1.671 celdas con
el montaje sin dispositivos CUDA. El perfil se asigna a ejecuciones
futuras y las variantes históricas conservan los dispositivos medidos
en sus recibos. H26 E1, H28 E0 y H28 E1 también acreditaron CPU con 26,97 s,
26,01 s y 31,17 s. V01, V03 y V04 aportaron tres medidas de E0 con
el mismo perfil. La mediana de los ocho despachos es 25,95 s.
La aceptación de las ocho variantes bajo el perfil común
permanece pendiente. Paridad H33 E3 (evidencia local) ·
Perfil sellado de H26 (evidencia local) ·
Muestra de ocho despachos (evidencia local).

| Etapa | Dispositivo del perfil |
|---|---|
| Traducción Qwen | GB10 BF16 con ATS y cierre explícito |
| CrossText2Loc | CPU FP32 con cuatro hilos y las mismas 1.671 celdas |
| DQ-Pilot | GB10 BF16, visión secuencial y MLP 512 |
| F5.3 determinista y OSM | CPU, con abstención ante evidencia insuficiente |
| F5.3 híbrido elegible | Selector GB10 y reutilización de Qwen cuando el plan acredite entrada y ejecución compatibles |
| VLM | GB10 BF16, gate y claims conjuntos |
| Normalización, comparación, agrupamiento y validadores | CPU |

La observación continua conserva el umbral de 60 s de estabilidad. La
recuperación del mismo preflight ante invalidación se limita a una ventana
completa nueva, antes del claim y con la autorización original vigente.
Las pruebas controladas cubren un segundo veto, la falta de una primera
ventana y la existencia de claim, ejecución o liberación. La medición
del impacto operativo de esta renovación automática queda pendiente.
Regresión acotada (evidencia local).

Sustituir en el presupuesto de H33 sus cuatro despachos CT2L por
cuatro despachos CPU de 26,81 s reduciría el subtotal supervisado de
18 min 52 s a 15 min 21 s con los demás despachos atendidos al mismo
coste. Es un contraste de presupuesto con el caso archivado. La
medición se acumula sobre consultas nuevas para distinguir la mejora
de CT2L de los cambios en las esperas, preguntas y refinamientos. El
objetivo de 3–5 min de pared necesita avances adicionales fuera de
esta sustitución. [Desglose de H33](../../../docs/TFG_COMPLETION_ROADMAP.md#2026-12-04--acreditación-desde-checkpoints-y-perfil-cpu).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-diagnóstico-por-evidencia"></a>

#### Diagnóstico por evidencia

| Hallazgo | Evidencia y alcance |
|---|---|
| CT2L E0, primer `STOPPED_MEMORY` | El worker completó una carga y un forward en GB10. El veto registró PSI local `some/full` de 2.117/2.117 µs, PSI global de 1.896/1.865 µs y 1.034 páginas escaneadas y recuperadas por reclaim directo global. Se observaron al menos 87,83 GiB disponibles y un pico muestreado de 1.081,54 MiB de cgroup. El origen del reclaim global permanece indeterminado. |
| CT2L E0, segundo `STOPPED_MEMORY` | Un pulso global de 984/966 µs dejó una confirmación pendiente. El cgroup desapareció durante el cierre y se registró `cgroup_telemetry_unavailable`. El proceso cerró con código cero y el postflight acreditó la liberación. La confirmación que necesitaba DQ56 quedó ausente. |
| Qwen E0, veto previo a la admisión | Dos micropulsos globales coincidieron con el prefill y la llegada al primer token. El PSI local, reclaim directo y swap I/O mantuvieron sus contadores. El despacho posterior del mismo E0 registró 32 muestras conformes y admitió la salida. Los pulsos ocurrieron antes de la descarga. |
| Swap y agotamiento | Los vetos observados preservaron 15,99 GiB de swap ocupada, con deltas de lectura y escritura cero y sin OOM. Las muestras implican inactividad de swap y amplio margen global durante esos intervalos. |
| Inicialización CUDA | El CUDA 304 anterior quedó vinculado a `EACCES` en el nombre de un hilo propio bajo el namespace. La sonda y Qwen operativo con el montaje corregido acreditaron inicialización. Es un fallo distinto de los vetos de memoria. |
| Pendientes de identificación causal | La fragmentación, el tamaño de las asignaciones temporales, el KV, las copias visuales, el mapeo de páginas y la transición de workers siguen como factores a contrastar. Los recibos carecen de un par controlado con varios modelos residentes y de atribución por tensor o kernel del reclaim. |

[Contraste y terminales CT2L](../../../docs/EXPERIMENTS.md#2026-12-02--contraste-cpu-y-gb10-y-recuperación-de-ct2l-e0) · [Pulsos de Qwen](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md#correlación-de-los-pulsos-de-memoryguard-con-las-fases-de-e0) · [Recuperación CUDA](../../../docs/EXPERIMENTS.md#2026-12-02--cuda-recuperado-con-dq56-landlock-y-pid-privado).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-memoria-y-latencia-medidas-por-componente"></a>

#### Memoria y latencia medidas por componente

`ND` indica que el recibo carece de una medida comparable. Pico de cgroup significa máximo entre muestras. Los bytes mapeados ATS, el asignador CUDA, el cgroup, RSS y `MemAvailable` describen ámbitos que se solapan sobre GB10. La tasa de decodificación usa `(tokens emitidos − 1)/(generación − TTFT)` cuando el mismo recibo contiene las tres medidas.

| Componente y caso | Residencia, pico y margen del host | Carga y preparación | Inferencia, TTFT y decodificación | Pared y estado |
|---|---|---|---|---|
| Qwen textual GB10, E0 admitido | 15,26 GiB de pesos mapeados ATS, sin incremento del asignador CUDA al registrar los pesos. Pico cgroup 1.687,01 MiB, mínimo disponible 87,74 GiB. PSI, reclaim directo y swap I/O con deltas cero. Reposo persistente ND. | 9,146 s de verificación, 0,282 s de mapeo. | 8,753 s, TTFT 4,020 s, 6,97 tokens/s posteriores al primer token. | 49,31 s entre muestras extremas del supervisor. 1 salida admitida. |
| CT2L GB10 FP32 con permiso TF32, E0 | Picos de 1.081,54 y 867,79 MiB de cgroup. Mínimos disponibles 87,83 y 87,98 GiB. | Referencia E3 de 2,370 s de carga y 2,329 s incluidos de transferencia. | Referencia E3 de 0,283 s de encoder. Ambos E0 hicieron cómputo sin publicar ranking. | 18,39–18,42 s del intento a la decisión. 0 admitidos, 2 `STOPPED_MEMORY`. |
| CT2L CPU FP32, mismo E0 | Pico 398,56 MiB de cgroup. Mínimo disponible 89,37 GiB, 49,37 GiB sobre el suelo del host y 23,61 GiB hasta el tope del grupo. PSI, reclaim directo, swap I/O y OOM sin deltas. | 5,726 s de preparación, 0,038 s de carga mapeada. | 0,205 s de encoder y liberación de referencias, 0,030 s de ranking y persistencia. | Worker 5,999 s y 23,66 s del sello a la decisión. Una salida de 1.671 candidatos válida y liberada. Un fallo previo de importación antes de cargar pesos, cero `STOPPED_MEMORY`. |
| DQ-Pilot residente GB10, H27/H28 archivados | Reposo CUDA de 15,45 GiB asignados y 16,96 GiB reservados. Pico de la primera petición de 16,29 GiB asignados. Quedaron 9,13 MiB asignados tras liberar referencias y el cierre del proceso acreditó liberación completa. | Una carga de 94,210 s, un procesador de 0,065 s registrado para H27. | Dos generaciones secuenciales. H27, 42,203 s y TTFT 2,657 s. H28 quedó rechazada por contrato sin artefacto íntegro. | Una salida pública de dos. Monitor continuo conforme, cero veto de memoria. Es otro perfil de carga frente al secuencial ATS vigente. |
| DQ-Pilot GB10 BF16/SDPA secuencial, referencias admitidas | Reposo, pico y margen comparables ND. | Encoder visual de Q1 1,35 s. | Q1/Q2/Q3 52,317/13,516/16,407 s. TTFT Q1 6,69 s. | Pared de worker 74,975/33,359/36,330 s en referencias de desarrollo. |
| F5.3 selector híbrido GB10, un control sintético | 15,26 GiB de pesos ATS. Pico de 1.628,05 MiB de cgroup y 63,61 MiB del asignador CUDA. Mínimo 87,86 GiB. Deltas PSI, reclaim directo y swap I/O en cero. | 9,028 s de verificación, ≈0,264 s de mapeo en la marca de fase y 1,748 s del mapeo al prefill. | 5,749 s, TTFT 4,537 s, 8,25 tokens/s posteriores al primero. | 37,455 s del despacho al terminal. Cómputo completado y liberación verificada, selección positiva inadmitida en ese control. Otros dos controles acreditan selección inequívoca y abstención. |
| VLM GB10, control de gate de una vista | Pico 2,02 GiB de cgroup y 330 MiB del asignador CUDA. Reposo y margen ND. | 0,630 s de mapeo tras verificación. | 6,75 s, TTFT 5,35 s, 1,93 tokens/s incluyendo la espera inicial. | Gate equivalente a CPU en la misma foto, prompt y esquema. H33 archivado, cuatro vistas y 16 veredictos en 100,500 s de worker y 115,783 s de etapa. |

[Qwen y comparaciones archivadas](../DialogueVPR/README.md#hist-dialoguevpr-optimization-plan) · CT2L CPU nuevo (evidencia local) · [DQ-Pilot residente](../DialogueVPR/README.md#docs-dq_pilot21_gpu_resident_phase_b_result-monitor-continuo-y-residencia) · [F5.3](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53) · [VLM](../CT2L/README.md#docs-ct2l_independent_qualification-vlm-independiente-y-refinamiento).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-qwen-textual-y-f53-híbrido"></a>

##### Qwen textual y F5.3 híbrido

Los dos workers reales verificaron el mismo manifiesto SHA-256 `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570` para los cinco shards y el resto del checkpoint. Coinciden los siete hashes de archivos de configuración y tokenizer, la ruta, las versiones Torch y Transformers, y la construcción Qwen3 BF16/SDPA ATS. Cada recibo registró 399 alias y 16.381.470.720 bytes de pesos.

El contraste conjunto ejecutó Qwen textual y el control positivo de F5.3, en ese orden, con **una instancia, un mapeo de los pesos y dos inferencias secuenciales**. Los punteros de los parámetros permanecieron idénticos y cada salida reprodujo su referencia byte a byte. F5.3 empezó con una caché KV estática vacía del tamaño sellado. Un primer arranque había fallado antes de cargar pesos por un activo del verificador textual resuelto de forma distinta en el supervisor y el worker. El único reintento conservó exactamente el inventario ordinario más los activos de la prueba.

| Medida de la operación conjunta | Evidencia |
|---|---|
| Una carga | 9,016 s de verificación, 0,264 s de mapeo de 15,26 GiB, 399 alias y cero incremento del asignador CUDA al registrar los pesos. |
| Qwen textual | 8,672 s de generación, TTFT 3,938 s, 34 tokens y 6,97 tokens/s posteriores al primero. La referencia en proceso propio midió 8,753 s y TTFT 4,020 s. |
| Transición Qwen → F5.3 | 4,122 s desde el fin de Qwen al prefill de F5.3, con 2,091 s de reposo instrumentado. En el reposo, 1.599,27 MiB de cgroup, 8,13 MiB asignados y 22 MiB reservados por CUDA. |
| F5.3 | 1,429 s de generación, TTFT 0,154 s, 12 tokens y 8,63 tokens/s posteriores al primero. El mismo control positivo en su propio proceso registró 5,891 s y TTFT 4,583 s, con exactamente 12 tokens. |
| Pico y margen | 1.721,05 MiB de pico muestreado en cgroup y 119,29 MiB de pico del asignador CUDA. Mínimo `MemAvailable` 87,58 GiB. Hubo 37 muestras `OK` con deltas cero de PSI local y global, reclaim directo, I/O de swap y OOM. |
| Cierre | 0,659 s desde el fin de F5.3 a la liberación de referencias y 57,59 s del sello a la decisión. 8,13 MiB seguían asignados en proceso tras desmontar los pesos. El postflight acreditó cgroup retirado y StageLease libre. |

Se evita una segunda verificación y un segundo mapeo. La reducción de TTFT se observó en este par. La prueba combina residencia y calentamiento de CUDA, bibliotecas y asignador, por lo que queda indeterminada la aportación individual de cada factor. El efecto de residencia sobre la frecuencia de vetos requiere repeticiones con el mismo diseño. Esta ejecución acredita dos tareas sobre un único modelo y una sola ventana de supervisión.

[Implementación del contraste](../../../scripts/qualify_qwen_shared_residency.py) · Terminal conjunto (evidencia local) · Control positivo F5.3 (evidencia local) · Sesión Qwen admitida (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-crosstext2loc-y-refinamientos"></a>

##### CrossText2Loc y refinamientos

El contraste E3 utiliza el mismo texto, galería, pesos y desempate. CPU conservó la composición de Top‑50 y el Top‑10 ordenado. En Top‑50 cambiaron cuatro posiciones, con dos inversiones y un puesto de desplazamiento máximo. El máximo absoluto de coseno en toda la galería fue 1,573 × 10⁻⁴. Dentro de Top‑50 fue 9,322 × 10⁻⁵, que se tradujo en 0,002151 de diferencia máxima tras Min-Max sobre esa reserva. Se conservan el veredicto `equivalence_criteria_not_met` y las tolerancias históricas. El conjunto de geometrías elegibles de E3 coincide, mientras que los refinamientos sensibles al orden o a la puntuación reciben entradas diferentes. En el cierre E3 archivado se aplicó el fallback neutro. Falta comparar la salida de refinamientos activos con el mismo caso y todos los claims elegibles.

Métricas Top‑50 y huellas (evidencia local) · [Cotejo histórico](../../../docs/EXPERIMENTS.md#2026-12-02--contraste-cpu-y-gb10-y-recuperación-de-ct2l-e0).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-continuación-real-del-e0-y-bloqueo-de-q1"></a>

#### Continuación real del E0 y bloqueo de Q1

El candidato conservó el E0 Qwen existente y reutilizó el CT2L CPU liberado. El panel `B_adaptive` encontró evidencia elegible en tres de diez candidatos con el inventario cerrado. Con autorización expresa del titular se consultaron siete páginas de Mapillary, con autoría y miniatura en la misma respuesta. Tres vistas vinieron del inventario y se incorporaron siete JPEG, 736.040 bytes en total. El panel de diez vistas pasó la exclusión fotográfica y se conservó sellado para ambas operaciones de DQ-Pilot. La consulta usó solo las celdas del ranking de desarrollo. Informe de adquisición (evidencia local).

El primer arranque DQ-Pilot se detuvo por ausencia de `dq_pilot_runtime_manifest_v2.schema.json` en su vista de solo lectura. El reintento incorporó ese schema y el lector ATS sellado que también faltaba del inventario. El worker avanzó hasta `AUTHORIZATION_SCOPE_MISMATCH` porque el preparador local emitió `images=4` para una petición `B_adaptive` de diez imágenes. Cada intento tuvo seis muestras DQ56 conformes, cero cargas y cero generaciones. Los dos cgroups se retiraron y StageLease quedó libre. Q1 no llegó a publicarse. Primer terminal (evidencia local) · Reintento (evidencia local).

El lanzador de desarrollo enlaza el preparador archivado y sellado que corresponde al montaje. Se verificaron las huellas de los diez JPEG y se reutilizaron los terminales de Qwen, CT2L CPU y el panel desde el checkpoint. Dos ajustes del controlador previos al despacho corrigieron la comprobación de la proyección CT2L y el enlace al recibo del panel anterior. El único despacho real de esta recuperación emitió `images=10`, pasó la validación del worker y cargó los pesos en 9,490 s. DQ56 ordenó parar al comienzo del prefill. La traza alcanzó el primer token a los 7,543 s antes de que terminara el proceso. Ese token se observó 5,365 s después del veto y Q1 quedó sin publicar. Alcance y procedencia (evidencia local) · Terminal (evidencia local).

El supervisor obtuvo 29 muestras `OK` y una `STOP` por `host_psi_stall_above_isolated_limit`. En esa muestra, el host añadió 11.736/11.639 µs de PSI `some/full`, con cero incrementos locales, reclaim directo global, swap I/O y OOM. Entre el inicio y fin del prefill, la traza de fases registró incrementos de PSI local y global, 10 páginas escaneadas y recuperadas por reclaim directo local y 31.689/29.036 globales. Esa ventana se extiende más allá del veto. El mínimo del host fue 87,44 GiB y el máximo de cgroup entre muestras del supervisor, 1.743,91 MiB. El postflight inicial observó ocupación CUDA agregada tras el cierre del proceso y retuvo StageLease. La reconciliación oficial comprobó cero contextos, cgroup retirado y lease libre, conservando el veto original. Monitor (evidencia local) · Reconciliación (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-residencia-simultánea-de-qwen3-y-dq-pilot-en-gb10"></a>

#### Residencia simultánea de Qwen3 y DQ-Pilot en GB10

Se priorizó este par porque Qwen3 y DQ-Pilot comparten el intérprete sellado y CT2L requiere un entorno distinto. El alcance se selló antes del lanzamiento con dos cargas, tres inferencias secuenciales, 240 s de ejecución y cero reintentos. La adaptación reutilizó los cargadores ATS, un worker con los dos inventarios exactos de solo lectura y los activos sellados de entrada, una unidad DQ56 y una sola autoridad StageLease. Conservó Landlock, PID privado, los controles de ocupación y el límite de cgroup de 32 GiB. La única adaptación del cargador visual comprueba que la configuración de hilos ya inicializada por Qwen coincide con la requerida por DQ-Pilot. Alcance sellado (evidencia local).

Qwen textual y F5.3 terminaron su generación en secuencia antes de incorporar DQ-Pilot. Se observaron 86,82 GiB disponibles en el host, 1,61 GiB en el cgroup y una muestra DQ56 `OK` vigente. El gate reservó 19,45 GiB para el checkpoint DQ-Pilot y 4 GiB de auxiliares incluidos en esa cifra. El margen restante sobre el suelo del host y por debajo del techo de cgroup fue de 27,37 y 10,95 GiB respectivamente. Se volvió a comprobar el margen y el monitor antes de generar la pregunta.

La traza acredita 399 tensores CUDA de Qwen3 y 729 de DQ-Pilot mapeados a la vez, con 14,13 GiB de RSS de shards Qwen al iniciar el solapamiento. El par mantuvo los dos modelos cargados al menos 16,45 s hasta el veto. El primer token DQ-Pilot se observó dentro del tramo de coexistencia, cuando el RSS del proceso alcanzó 30,84 GiB. El RSS agregado incluye pesos y otras asignaciones. Los contadores del cgroup y del asignador CUDA tienen ámbitos distintos, y la prueba carece de un desglose por checkpoint al cierre. Prueba del mapeo simultáneo (evidencia local).

| Medida con el mismo panel y prompt DQ-Pilot | Bajo demanda | Con Qwen residente |
|---|---:|---:|
| Carga DQ-Pilot, incluida verificación | 9,490 s | 9,351 s |
| TTFT DQ-Pilot observado en traza | 7,543 s, durante la parada | 7,138 s, antes del veto |
| F5.3 TTFT | 4,583 s, control positivo separado | 0,247 s, control previo a cargar DQ-Pilot |
| Mínimo `MemAvailable` del monitor | 87,44 GiB | 85,86 GiB |
| Pico de cgroup entre muestras DQ56 | 1.743,91 MiB | 1.959,93 MiB |
| Reclaim directo local/global en la ventana de prefill DQ-Pilot | 10/31.689 páginas escaneadas | 0/0 páginas |
| Muestras DQ56 | 29 OK y 1 STOP | 60 OK, 1 WARNING y 1 STOP |
| PSI global que activó el veto, `some/full` | 11.736/11.639 µs | Aviso 584/583 µs, confirmación intermedia estable y segundo pulso de 0/1 µs |
| Swap I/O y OOM | Deltas cero | Deltas cero |
| Postflight y resultado | Reconciliado, 0 de 1 preguntas admitidas | Reconciliado, 0 de 1 preguntas admitidas |

El prefill residente registró cero reclaim directo. Ambas ejecuciones sufrieron un veto y necesitaron reconciliar la ocupación CUDA del cierre. Los pulsos ocurrieron mientras el worker seguía vivo. La reconciliación resolvió un problema posterior de confirmación de liberación y preservó la decisión de MemoryGuard. Con una ejecución por perfil, el efecto causal de la residencia queda indeterminado. Las cifras de TTFT describen tramos parciales. La latencia íntegra, el ahorro efectivo de transiciones y la reproducibilidad de una salida admitida DQ-Pilot siguen sin estimarse. Las salidas Qwen/F5.3 de este segundo ensayo carecen de un terminal de admisión por el veto conjunto. Monitor residente (evidencia local) · Terminal (evidencia local) · Liberación conciliada (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-decisión-provisional-por-configuración"></a>

#### Decisión provisional por configuración

| Configuración | Carga simultánea demostrada | Resultado operativo | Estado |
|---|---|---|---|
| A · Qwen/F5.3, DQ-Pilot y VLM GB10 bajo demanda, CT2L CPU | Una instancia GB10 por operación. | E0 y CT2L admitidos, panel 10/10 y DQ-Pilot detenido por PSI al comenzar el prefill. | Candidata híbrida de desarrollo, pendiente de Q1 y tres trayectorias completas. |
| B · Qwen/F5.3 y DQ-Pilot residentes, CT2L CPU y VLM bajo demanda | Dos modelos simultáneos durante al menos 16,45 s. | DQ-Pilot alcanzó el primer token y terminó en `STOPPED_MEMORY`. | Capacidad de dos modelos demostrada en un alcance acotado. Validación operativa fallida. |
| C · Qwen/F5.3, CT2L y DQ-Pilot residentes en GB10, VLM bajo demanda | Escalón aplazado. | CT2L requiere un intérprete distinto y acumuló dos vetos aislados con margen. | Requiere acreditar primero Qwen + CT2L con custodia y supervisión de ambos procesos. |
| D · Qwen/F5.3, DQ-Pilot y VLM residentes en GB10, CT2L CPU | Escalón aplazado. | El par previo recibió un veto y el incremento residente de VLM carece de presupuesto comparable. | Se detuvo el escalado antes de cargar VLM. |

El máximo estable de modelos distintos permanece indeterminado. El par Qwen3/DQ-Pilot acredita una capacidad observada de dos modelos cargados y cero trayectorias completas. El lanzamiento por operación sigue como candidata de desarrollo. DQ-Pilot permanece como único generador de preguntas. La publicación supervisada espera la liberación de la unidad. Integrar Qwen/F5.3 residente en el pipeline requiere conservar la configuración por tarea, comprobar el aislamiento y las cachés por petición, y acreditar cuánto tiempo se gana entre etapas reales. Quedan pendientes Q1 admitida, las respuestas humanas de E1–E3, F5.3, OSM, VLM y Top-10 final. La acreditación exige tres trayectorias completas, incluido un arranque en frío y ejecuciones consecutivas.

El cotejo de los entornos locales encontró diferentes archivos `RECORD` de Torch y TorchVision entre Qwen/DQ-Pilot y CT2L. Qwen presenta Torch `2.11.0`, TorchVision `0.26.0` y NumPy `2.3.5`. CT2L presenta `2.11.0+cu130`, `0.26.0+cu130`, NumPy `1.26.4` y la rueda CLIP ausente en Qwen. Juntar ambos en un intérprete alteraría al menos uno de los perfiles acreditados. La alternativa con procesos separados necesita que el supervisor reconozca de forma inequívoca cada contexto CUDA propio y que la custodia siga limitando a cada worker a sus entradas. [Comprobación de orígenes CT2L](../../../scripts/ct2l_independent_worker.py) · [Ocupación agregada con verificación de procesos propios](../../../scripts/run_dialoguevpr_cuda_recovered.py).

El respaldo CPU de DQ-Pilot conserva un sandbox histórico que monta el host completo en solo lectura. El alcance ordinario actual exige el inventario cerrado de archivos, por lo que esa ruta queda fuera de esta continuación hasta acreditar un montaje CPU compatible. [Puerto CPU histórico](../../../scripts/run_dq_cpu_resident.py).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-q1-v2-en-cpu-con-el-panel-sellado"></a>

#### Q1 v2 en CPU con el panel sellado

Se reutilizaron el backend histórico BF16/SDPA con 8/1 hilos, el E0 Qwen, el ranking CT2L CPU y los diez JPEG en el mismo orden. El worker quedó dentro del montaje cerrado PGX, con DQ56 v4, StageLease, PID privado, Landlock y una vista sin dispositivos NVIDIA. El procesador reprodujo los 3.148 tokens de entrada, el prompt Q1 v2 y el panel exacto. Dos arranques acreditaron liberación antes de cargar pesos tras detectar la ausencia de `pending.json` y `host-target.json` en la vista. Se corrigieron esas dos entradas y se ejecutó una carga y una generación con el permiso sellado, sin repetir Qwen ni CT2L. Alcance CPU (evidencia local).

| Medida | Q1 CPU |
|---|---:|
| Verificación de los cuatro shards | 9,171 s |
| Carga de 729 tensores | 3,622 s |
| Encoder visual | 111,347 s |
| TTFT | 462,468 s |
| Generación completa | 556,681 s y 348 tokens |
| Pared del despacho, incluido preflight y liberación | 599,639 s |
| Mínimo de RAM disponible del host | 87,07 GiB |
| Pico de cgroup entre muestras | 1.550,00 MiB |
| DQ56 | 574 OK, un aviso de PSI global de 1 µs confirmado, cero STOP |
| Reclaim directo, I/O de swap y OOM | Deltas cero en las muestras del supervisor |

El terminal nativo fue `SUCCEEDED` y el postflight conforme acreditó cgroup retirado y StageLease libre. El validador automático aceptó el cierre del bloque interrogativo. La revisión dirigida observó que el modelo pedía clasificar el relato eligiendo entre diez escenas, repetía una de las opciones y dejaba sin formular una pregunta concreta al observador físico. El checkpoint funcional conserva E0, el ranking y el panel con `INVALID_QUESTION`. La prueba establece viabilidad computacional para una generación CPU y deja pendiente la validez de Q1. La alternativa se detuvo tras este único ensayo con pesos. Telemetría (evidencia local) · Veredicto funcional (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-diagnóstico-comparado-y-presupuesto-de-dq-pilot"></a>

#### Diagnóstico comparado y presupuesto de DQ-Pilot

La petición CPU y Q1 histórica usaron el mismo sistema v2, la plantilla oficial de Qwen2.5-VL y diez vistas intercaladas con `Candidate Place 1` a `Candidate Place 10`. Ambas cerraban el turno `user` con la observación española y su acumulada en inglés. Los contenidos y las huellas de las diez vistas diferían. La instrucción v2 «Presenta como opciones los rasgos» convivía con diez etiquetas que el modelo convirtió en una lista de escenas. La salida completa repitió tres veces «un sendero con árboles y setos» y trató al testigo en tercera persona. Las diferencias de panel y relato, junto con el cambio de dispositivo, impiden atribuir causalidad a un solo factor mediante esta comparación.

| Petición | Formato observado | Resultado histórico |
|---|---|---|
| Q1 CPU v2 | Diez vistas numeradas, 3.148 tokens, texto bilingüe | Clasificación del relato en diez alternativas. Revisión `INVALID_QUESTION`. |
| Q1 GB10 v2 | Diez vistas numeradas, 3.609 tokens, texto bilingüe | Preguntó por el edificio que destacaba por diseño o material. |
| Q2 GB10 v4 | Nueve vistas y marcador en la celda sin foto, 3.159 tokens, pregunta y respuesta previas | Preguntó por la intersección de las calles. |
| Q3 GB10 v5 | Nueve vistas y marcador en la celda sin foto, 3.250 tokens, observaciones y datos ya preguntados | Preguntó por el tipo de árboles visibles. |

Las cuatro peticiones fijaron greedy, un haz, repetición 1,05, caché activa, máximo 1.024 tokens y los mismos EOS. El candidato v6 reutiliza las instrucciones concisas y ancladas, presenta las vistas sin rótulos ni opciones numeradas y coloca una petición directa en segunda persona tras las observaciones literales y los datos ya preguntados. El orden, las huellas de JPEG, las cuadrículas, la forma del tensor visual, los roles, la plantilla y la generación se conservaron. Los tokens del candidato fueron 2.944, 3.347, 3.067 y 3.246 respectivamente. El procesador oficial verificó las cuatro peticiones offline. Cero cargas de pesos y cero generaciones de v6. Auditoría del candidato (evidencia local) · [Parche del runtime](../../04_integracion_ia/Observador/parches/dialogue_dq_unnumbered_observer.patch).

El presupuesto propuesto admite **hasta cuatro generaciones**. Primero, una Q1 GB10 BF16/SDPA secuencial con v6 y el panel Q1 sellado de diez vistas. La operación contrasta el prefill con 204 tokens menos, una ventana previa estable de 60 s, StageLease libre, ausencia de GPU ajena y todas las comprobaciones DQ56 v4. Se requiere sellar el código v6 en la vista cerrada y verificar que el worker reproduce la petición. Si GB10 termina por veto o falta una condición técnica, se permite una Q1 CPU BF16/SDPA con v6 y el mismo panel, con 30 min de worker. Una primera Q1 válida permite como máximo una Q2 y una Q3 con v6 fijo y respuestas humanas admitidas. Se registra un máximo de una generación por ronda o dispositivo según esa ruta. Una salida inválida por contenido, un segundo veto o una liberación sin acreditar detienen esta serie. Cero reintentos automáticos. La revisión exige una pregunta dirigida al testigo, una propiedad física concreta pendiente, contraste visible y novedad frente al historial. Se conservan las guardas y el límite de cgroup. El ensayo simultáneo Qwen/DQ-Pilot queda archivado como veto y la siguiente prueba propuesta usa DQ-Pilot solo. Presupuesto y huellas (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-validación-independiente-sin-dialoguevpr"></a>

#### Validación independiente sin DialogueVPR

El caso H33 conserva Qwen GB10 y CT2L GB10 FP32 del recorrido admitido. Se recompuso su reserva de 50 candidatos con los refinamientos correspondientes a cada variante. Se volvió a ejecutar OSM CPU, con geometría y scoring en 4,986 s y el resultado F5.3 archivado ligado al prompt y al esquema originales. El F5.3 determinista condicionado se probó también en Retiro. La cobertura fue insuficiente y el brazo OSM devolvió exactamente el orden CT2L. El checkpoint híbrido de desarrollo Qwen GB10 y CT2L CPU FP32 produjo además un Top-10 V01 y su resumen espacial usando exclusivamente las etapas admitidas de E0.

| Variante | Resultado de desarrollo H33 |
|---|---|
| V01 | Top-10 CT2L a partir del E0 admitido. |
| V02 | OSM reprodujo todas las puntuaciones y desplazó 29 posiciones en la reserva. El Top-10 mantuvo su orden. |
| V03 | VLM GB10 completó cuatro veredictos de «plaza» en cuatro vistas con gate `ACCEPT`. Doce tareas coincidieron con las de V04 y se reutilizaron por identidad física. Top-10 completo. |
| V04 | Se conservó el resultado integral archivado y se verificó la misma salida tras recomponer el orden OSM. Su Top-10 difiere de V03. |

El nuevo despacho VLM consumió una carga, cuatro gates y cuatro veredictos. Tres vistas dieron `supported` y una `unverifiable`. Hubo 55 muestras `OK` en 54,866 s entre muestras extremas, sin veto y con cgroup retirado y StageLease liberado. Se conservaron β = 0,1, λ = 0, el gate conservador y el fallback exacto. Los resultados acreditan la composición funcional de las cuatro ramas sobre H33. La acreditación del perfil híbrido completo sigue pendiente de recorridos nuevos con evidencia activa y guardas conformes. Resultados y órdenes (evidencia local) · Recibo VLM (evidencia local).

En la instancia privada, la API supervisada rechazó con 409 iniciar diálogo en pausa y mantuvo disponibles OSM y VLM. La comprobación recuperó el Top-10 real, reprodujo SSE 5 y 6 y verificó el 404 estructurado de una sesión ausente. Chromium validó el frontend actualizado contra esa instancia y los recursos cartográficos de 8080. Observó DialogueVPR deshabilitado, los controles OSM y VLM disponibles, diez filas en el orden de la API, diez celdas MapLibre y cero POST. También pasó la reapertura en el perfil publicado de 8080, que mantiene su configuración computacional anterior. La batería JavaScript pasó 76 pruebas y se verificó el build. API privada (evidencia local) · Controles en Chromium (evidencia local) · Ranking y mapa (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-ejecución-sellada-de-q1-v6"></a>

#### Ejecución sellada de Q1 v6

Se recuperaron Qwen E0, CT2L CPU FP32 y los diez JPEG sellados. El worker
verificó el prompt de 2.944 tokens en cada dispositivo. Las dos operaciones
usan los perfiles BF16/SDPA con DQ56 v4, StageLease y vista cerrada. Pasó la
ventana estable de 60 s de GB10. DQ56 registró el veto durante el prefill.
El worker cerró el bloque interrogativo después del STOP. La salida GB10
queda en custodia.
Recibo GB10 (evidencia local) ·
Recibo CPU (evidencia local).

La [correlación posterior de los relojes](#04-integracion-ia-resultados_estudio_cpu_gb10-revisión-de-q1-y-presupuesto-sucesor)
rectifica la fase atribuida inicialmente al veto.

| Perfil | Generación | MemoryGuard | Liberación |
|---|---|---|---|
| GB10 ATS secuencial | 44 tokens en 11,148 s. Primer token a 6,835 s desde el inicio de generación. | 29 OK y un STOP por presión del cgroup. Pico muestreado de 1.795,64 MiB. | Cgroup retirado. Terminal reconciliado y StageLease libre. |
| CPU BF16/SDPA | 46 tokens en 451,008 s. Primer token a 438,681 s. Despacho total de 492,769 s. | 468 OK y un aviso de PSI global. Pico muestreado de 1.557,34 MiB. | Terminal nativo conforme, cgroup retirado y StageLease libre. |

La Q1 de CPU preguntó por el tipo de pavimento, una propiedad pendiente
que distingue superficies del panel. La forma impersonal incumple el
criterio sellado de segunda persona directa. La revisión de Codex registró
`INVALID_QUESTION` y mantuvo E0, el ranking y el panel como último
checkpoint admisible. Se consumieron dos cargas y dos generaciones. Las
plazas de Q2 y Q3 dependían de una Q1 admitida y de respuestas literales.
Cero respuestas, nuevos turnos, adquisiciones y modificaciones del prompt.
Revisión dirigida (evidencia local).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-continuación-híbrida-de-h33-a-v01v04"></a>

#### Continuación híbrida de H33 a V01–V04

Se verificó y reutilizó el E0 GB10 publicado de H33. Una nueva recuperación
CT2L CPU FP32 produjo 1.671 filas bajo DQ56. El Top-10 CT2L coincidió en
orden y los 50 candidatos de reserva coincidieron en composición. El worker
duró 5,983 s y el despacho 23,657 s. Se observaron nueve muestras `OK`,
pico de cgroup de 392,92 MiB y liberación verificada.

F5.3 condicionado bloqueó las seis cláusulas fuera de reglas. OSM CPU
devolvió el orden de entrada. V03 y V04 reutilizaron los mismos 16 veredictos
GB10 tras cotejar cada tarea física. V01–V03 conservaron los Top-10
históricos. V04 cambió de orden al aplicar el fallback OSM y terminó con
el mismo Top-10 que V03. Los dos resultados de V04 quedan ligados a sus
respectivos recorridos. Se conservaron el gate, β = 0,1 y λ = 0.
Recibo CT2L (evidencia local) ·
Cuatro cierres (evidencia local).

La API privada y Chromium verificaron en lectura diez filas y diez celdas
MapLibre por variante, los controles independientes y la reanudación SSE.
Se usaron los resultados de la continuación con cero POST de inferencia.
La sintaxis Nginx y la línea base de 8080 pasaron las comprobaciones del
procedimiento de publicación. Quedan los recorridos completos sobre el
backend híbrido, incluido un caso con selección F5.3 y OSM efectivos, y
las tres trayectorias de acreditación.
API (evidencia local) ·
Chromium (evidencia local) ·
[Publicación y reversión](../../../docs/MVP_PGX_DEPLOYMENT.md#publicación-acotada-del-perfil-híbrido-en-8080).

<a id="04-integracion-ia-resultados_estudio_cpu_gb10-revisión-de-q1-y-presupuesto-sucesor"></a>

#### Revisión de Q1 y presupuesto sucesor

La pregunta histórica CPU fue «¿Qué tipo de superficie pavimentada se
puede observar en el entorno?». El relato ya indicaba que el espacio
estaba pavimentado. El tipo de superficie seguía pendiente, era visible
para un testigo y podía distinguir entre candidatos con superficies
diferentes. El observador puede contestar describiendo el pavimento con
sus propias palabras, incluida la incertidumbre sobre el material. El
único rechazo registrado fue la segunda
persona directa. Se conserva `INVALID_QUESTION` en el expediente v6.
Veredicto histórico (evidencia local).

DialogueVPR orienta la pregunta hacia una diferencia visual que permita
resolver incertidumbre. DQ-Pilot optimiza el formato y la mejora de
recuperación. En la implementación original, el evaluador extrae el
contenido de `<question>` y lo entrega al testigo. Ni ese extractor ni
las recompensas publicadas comprueban persona gramatical. En el recorrido
admitido del proyecto, Q1 preguntó qué edificio destacaba, Q2 pidió
describir una intersección y Q3 preguntó qué tipos de árboles se podían
ver. Q1 y Q3 ilustran que se puede responder sin segunda persona directa.
[Paper](https://arxiv.org/html/2607.14115v1#S4.SS3) ·
[Implementación original](https://github.com/Graysonggg/DlgPR/blob/main/evaluation/dialogue.py) ·
[Preguntas y respuestas históricas](../Extractor_Evidencias/README.md#docs-f53_e3_operational_closure).

El criterio del sucesor admite formas personales, impersonales y
elípticas inteligibles. Exige una propiedad física pendiente, un referente
claro para el observador, contraste visual entre candidatos, ausencia de
redundancia o presuposición infundada, y que la respuesta sea obtenible
desde la posición del testigo. El testigo puede declarar incertidumbre.
Una pregunta existencial como «¿Hay árboles junto al monumento?» supera
la revisión si cumple esas condiciones. Nueve regresiones comprobaron la
proyección literal y la aplicación del veredicto dirigido. Incluyeron
tres preguntas históricas independientes y rechazos por clasificación,
redundancia, presuposición y datos inaccesibles. El revisor aporta la
evaluación semántica y el validador comprueba su recibo.
Regresiones (evidencia local).

La pregunta GB10 histórica fue «¿Qué tipo de superficie pavimentada se
puede ver en el entorno?». La salida queda en custodia bajo
`STOPPED_MEMORY`. El stop de DQ56 se registró 0,449 s después del inicio
del prefill, 4,433 s antes del primer token y 8,757 s antes de acabar la
generación. El worker completó los 44 tokens al cerrar `</question>`
por `question_block_closed`. El token final 29 no era EOS. Las referencias
se liberaron 9,453 s después del STOP. El cgroup registró 8.783 µs de PSI
`some` y `full` y una página recuperada en segundo plano, con deltas cero
en reclaim directo local, swap y OOM. Hubo 64 páginas de scan y steal
directos globales y 87,14 GiB disponibles en la muestra de veto.
El postflight reconcilió el cgroup retirado, la salida de proceso 9 y
StageLease libre. Hay telemetría de las fases y del terminal. La demora
entre el STOP y el fin del trabajo muestra una ventana de cancelación
durante la inferencia. Las muestras no acreditan un fallo de capacidad
ni atribuyen la presión a la retirada de recursos.
Cronología y huellas (evidencia local).

El manifiesto sucesor liga el E0 admitido, CT2L CPU FP32 con 1.671 filas,
Top-50 y diez vistas selladas. Conserva v6, el procesador de 2.944 tokens,
greedy y DQ56. Registra un despacho GB10 y un respaldo CPU condicionado.
El techo autorizado permitía una segunda generación GB10 si se acreditaba
una diferencia técnica relevante. No se programó una repetición idéntica.
Sello sucesor (evidencia local).

## 19. Limitaciones

El contraste de software comprueba orden y continuidad. Para modificar las previsiones de 128,25 h y 39,70 h se necesitan mediciones protegidas representativas, incluido el observador.

## 20. Ejecución y reproducción

Partir de la sesión cerrada, verificar los recibos y agrupar por bloque y variante. Ejecutar el comparador sin despacho indicado en el apartado 2. Contrastar el total con las marcas exteriores.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 7 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-dq56-q1-memory-observation"></a>DialogueVPR Q1 — Observación lateral de memoria en GB10 · `DQ56_Q1_MEMORY_OBSERVATION.md` · `c169c234ce12`
- <a id="hist-dq56-q1-sequential-load"></a>Q1: materialización secuencial bajo DQ56 · `DQ56_Q1_SEQUENTIAL_LOAD.md` · `6adafc7f4e84`
- <a id="hist-dq-cpu-resident"></a>DQ-Pilot en CPU: prueba dirigida y primera Q1 real · `DQ_CPU_RESIDENT.md` · `755fb9af05d5`
- <a id="hist-dq-flex-cpu-concise-01"></a>FLEX-CPU-CONCISE-01 listo para autorización · `DQ_FLEX_CPU_CONCISE_01.md` · `4d7a82c3effb`
- <a id="hist-dq-gb10-qualification-e1"></a>Calificación GB10 y perfiles visuales E1 · `DQ_GB10_QUALIFICATION_E1.md` · `572d49b31ee4`
- <a id="hist-dq-q1-gb10-technical-closure"></a>DQ-Pilot en GB10: cierre técnico del bloqueo de Q1 · `DQ_Q1_GB10_TECHNICAL_CLOSURE.md` · `46f28c4e89d1`
- <a id="hist-dq-q2-psi-recovery"></a>Q2 oficial en CPU: diagnóstico del STOP y propuesta de recuperación · `DQ_Q2_PSI_RECOVERY.md` · `8632a18dbe22`

</details>
