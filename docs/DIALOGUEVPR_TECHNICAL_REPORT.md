# DialogueVPR en el TFG

Informe técnico de la transferencia a Madrid y su calificación. Las
secciones históricas documentan la evolución hasta el 25 de noviembre de
2026. Las secciones 19 y 20 recogen la revisión del 30 de noviembre. El
perfil ordinario GB10 integra Flexible `B_adaptive`, DQ-Pilot CUDA con
encoder secuencial, Qwen3-8B textual por bloques y CrossText2Loc CUDA
FP32 con carga directa. El ensayo ampliado acredita E0 y generación de
Q1. B-11 conserva pendiente el recorrido autónomo E0–E3 con refinamiento
y observador aislado. Batch mantiene su alcance de pruebas offline.
[Cierre integrado histórico](DQ_E3_FUNCTIONAL_CLOSURE.md) ·
[Estado de la calificación](#20-validación-semántica-de-la-señalización) ·
[Arquitectura vigente de los modos](#22-modos-de-ejecución-y-validación).

## Índice

1. [Origen y alcance](#1-origen-y-alcance)
2. [Cronología y decisiones](#2-cronología-y-decisiones)
3. [Arquitectura y ciclo de vida](#3-arquitectura-y-ciclo-de-vida)
4. [Infraestructura GB10 y carga](#4-infraestructura-gb10-y-carga)
5. [DQ-Pilot en GPU](#5-dq-pilot-en-gpu)
6. [DQ-Pilot en CPU y control de salida](#6-dq-pilot-en-cpu-y-control-de-salida)
7. [Perfiles multivisuales](#7-perfiles-multivisuales)
8. [Selección espacial y calidad](#8-selección-espacial-y-calidad)
9. [Entrada multimodal](#9-entrada-multimodal)
10. [Flexible, Batch y validadores](#10-flexible-batch-y-validadores)
11. [Qwen textual y acumulación](#11-qwen-textual-y-acumulación)
12. [Optimización de CrossText2Loc](#12-optimización-de-crosstext2loc)
13. [Guardas y telemetría](#13-guardas-y-telemetría)
14. [Piloto integrado E0–E3](#14-piloto-integrado-e0e3)
15. [Validación H33](#15-validación-h33)
16. [Matriz de estado e integración](#16-matriz-de-estado-e-integración)
17. [Evaluación y trabajo futuro](#17-evaluación-y-trabajo-futuro)
18. [Inventario de evidencias y reproducción](#18-inventario-de-evidencias-y-reproducción)
19. [Perfil secuencial en el runtime ordinario](#19-perfil-secuencial-en-el-runtime-ordinario)
20. [Validación semántica de la señalización](#20-validación-semántica-de-la-señalización)
21. [Transición del encoder al prefill en GB10](#21-transición-del-encoder-al-prefill-en-gb10)
22. [Modos de ejecución y validación](#22-modos-de-ejecución-y-validación)

## 1. Origen y alcance

Song et al. (CVPR 2026) formulan el reconocimiento conversacional de lugares. Una descripción inicial puede corresponder a lugares similares. Una pregunta discriminativa (DQ) solicita un rasgo observable que pueda separar candidatos plausibles. El método publicado combina un recuperador multimodal de varios niveles (CMPL), DQ-Pilot y el benchmark DlgQuest-Cities. En su evaluación el generador recibe el historial y cuatro imágenes del recuperador. El protocolo local de transferencia registra cinco rondas oficiales, una pregunta por ronda, respuesta sintética asistida por descripción de referencia y formato nativo `<think>…</think><question>…</question>`. DQ-Pilot parte de Qwen2.5-VL-7B-Instruct. El protocolo registra LoRA SFT con 20.000 ejemplos y LoRA GRPO con 10.000, incluido un objetivo de ganancia de recuperación durante el entrenamiento. [Artículo CVPR](https://openaccess.thecvf.com/content/CVPR2026/html/Song_DialogueVPR_Towards_Conversational_Visual_Place_Recognition_CVPR_2026_paper.html) · [Repositorio oficial DlgPR](https://github.com/Graysonggg/DlgPR) · [Artefactos de entrenamiento](https://huggingface.co/datasets/graysonggg/dlgpr) · [Protocolo fijado en el TFG](../.runtime/dq-flex-batch-development/source/config/dq_pilot1_research_transfer_protocol.json).

Se transfieren los pesos congelados de `graysonggg/dlgpr` en revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, arquitectura `Qwen2_5_VLForConditionalGeneration`. El protocolo fija el repositorio oficial en `61f101cd7078d97e592dc3730310c4187929ba12`. Se distingue la licencia del código (MIT en el protocolo), la tarjeta del checkpoint (Apache-2.0) y los archivos de entrenamiento (CC BY-NC 4.0 según su registro). Los permisos de imágenes y datos se gestionan por separado. La preparación congelada inicialmente marcaba el checkpoint como ausente. Las ejecuciones posteriores fijan revisión y manifiesto verificado en sus paquetes. [Checkpoint oficial](https://huggingface.co/graysonggg/dlgpr) · [Runtime y revisión fijada](../.runtime/dq-flex-batch-development/source/research/dq_pilot_gb10_runtime_v1.py) · [Requisitos y licencias](DATASET_MODEL_REQUIREMENTS.md).

La adaptación usa **CrossText2Loc** de Ye et al. como recuperador texto–OSM en Madrid. La recuperación compara una descripción con los embeddings de un catálogo de celdas. El refinamiento solicita evidencia al testigo, actualiza el texto y vuelve a puntuar el mismo universo. Mapillary aporta fotografías candidatas para formular preguntas. Qwen3-8B textual interpreta las respuestas y compone la consulta inglesa. Los discos, el checkpoint aprobado y el universo de candidatos quedan ligados a la recuperación. La evaluación oficial de CVG-Text tiene un régimen de candidatos distinto, que puede usar vecindad de la coordenada real. Los rankings de Madrid se calculan exhaustivamente sobre su galería sin consultar GT para inferencia. [Artículo CrossText2Loc](https://openaccess.thecvf.com/content/ICCV2025/html/Ye_Where_am_I_Cross-View_Geo-localization_with_Natural_Language_Descriptions_ICCV_2025_paper.html) · [CVG-Text](https://github.com/yejy53/CVG-Text) · [Reproducción original y Madrid](CROSSTEXT2LOC.md).

| Dimensión | Método de referencia | Adaptación del TFG |
|---|---|---|
| Recuperación | CMPL y metodología DlgQuest-Cities | CT2L congelado, galería Madrid 50 m y cosenos exhaustivos |
| Evidencia para preguntar | Cuatro imágenes de candidatos | Mapillary y perfil B de diez vistas elegibles |
| Respuesta | Answerer de evaluación del benchmark | Testigo real previsto, con procedencia separada en pilotos asistidos |
| Estado conversacional | Cinco rondas del protocolo publicado | Hasta tres rondas, Flexible adaptativo o Batch |
| Entrada CT2L | Fuera del método original | `en_cartographic` completo, con base y bloques activos en el diseño preferente |
| Alcance de resultados | Métricas publicadas de los autores | Desarrollo técnico y validaciones funcionales locales |

## 2. Cronología y decisiones

Las fechas corresponden a registros del proyecto. Los códigos de expediente identifican la secuencia cuando la fecha de una prueba independiente no queda acreditada. Los índices enlazan al material de operación para completar parámetros, diagnósticos y estados de cada intento sin duplicar los logs.

| Fase y evidencia temporal | Objetivo, configuración e hipótesis | Resultado, corrección y decisión |
|---|---|---|
| Prototipo de diálogo v1–v3 y P3-02/P3-03 | Mantener estado, respuestas, orientación y presupuesto en el MVP. Añadir evidencia visual bajo runtime separado. | Contratos y pruebas del bucle, trabajadores por fase, parada y recuperación; preparar sesiones reales con controles. [MVP interactivo](INTERACTIVE_DIALOGUE_MVP.md) · [Runtime por fases](DIALOGUE_V3_PHASED_RUNTIME.md) · [Primera sesión](DIALOGUE_V3_FIRST_REAL_SESSION.md) |
| 5–6 nov., P2-03 a P2-08 y P3 | Comparar español literal con composición `en_cartographic` en rondas congeladas. | El piloto literal R0–R3 completó tres respuestas humanas y cuatro rankings. Se corrigieron idioma, alcance de visibilidad y acumulación literal. Las cuatro consultas inglesas revisadas ocuparon 15/28/40/48 posiciones, sin truncamiento. En la comparación exploratoria n=1 con proxy de cámara, E0/E1 empeoraron el error Top-1 frente a R0/R1 en 201,28/357,30 m y E2/E3 empataron. Las cuatro recuperaciones compartieron una carga y quedaron sin latencias por ronda. La evidencia no promovió el inglés como superior. [Roadmap detallado](TFG_COMPLETION_ROADMAP.md#historial-de-avances) |
| 9 nov., H26 y preparación multiquery | Asegurar el arranque, la respuesta española y el recorrido por rondas. Preparar cohorte development. | Preflights bloqueados por recursos, auditoría de swap estable, ventana reservada, continuación corregida tras un fallo de parser y cierre funcional H26. Se preservaron las negaciones de visibilidad, la reanudación CT2L-only tras el rechazo del índice de ronda y los rankings EN0–EN2/E0–E2. El protocolo H26 cerró con ES3 y tres respuestas sin generar EN3/E3. Los planes de cohorte no equivalen a evaluación independiente completa. [Cohorte](DIALOGUE_DEVELOPMENT_COHORT.md) · [Ventana H26](H26_PGX_EXECUTION_WINDOW.md) · [Anotación](DIALOGUE_MULTIQUERY_HUMAN_ANNOTATION.md) |
| Expedientes DQ-DEV | Ensayar ranking exhaustivo y diseño de preguntas, incluidos generadores visuales Qwen3-VL y rediseños antes del perfil final. | Se documentaron errores de validación, entorno y autorización, preguntas débiles o ambiguas, inspección ciega, agrupación de evidencias y perspectivas. Son antecedentes separados de la validación final con checkpoint oficial. El catálogo de expedientes es complemento de esta cronología. [Catálogo histórico](DIALOGUEVPR_EVIDENCE_CATALOG.md) |
| Expedientes DQ-PILOT.1–28 | Auditar procedencia, obtener snapshot, validar ARM64 y separar carga, pregunta, calidad y sesión iterativa. | Después de incidencias de almacenamiento y runtime se registraron cargas y preguntas reales en H27 y fallos de otros intentos GPU. Se separó persistencia y revisión de traducción. H27 acredita una ejecución, con capacidad discriminativa sin validar. [Catálogo histórico](DIALOGUEVPR_EVIDENCE_CATALOG.md) |
| DQ-PILOT.31–53 y auditorías 21 nov. | Introducir una ejecución supervisada y distinguir contabilidad de swap, reclaim y PSI en Qwen E0. | Hubo STOP antes de completar la carga GPU. La auditoría comparó cargas exitosas históricas y fallidas bajo guarda, y la ruta CPU permitió reanudar el recorrido funcional. [Qwen histórico](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md) · [Auditoría del host](DQ_PILOT42_GB10_HOST_MEMORY.md) |
| 23 nov., Q1 integrada | Obtener una pregunta oficial en GB10 con límites, StageLease y telemetría. | Se aislaron fallo de inicialización UVM y STOP por presión en intentos posteriores. Se ensayaron colocación directa y CPU→CUDA. El cierre técnico priorizó CPU, donde se obtuvo Q1 oficial. [Diagnóstico Q1](DQ_Q1_DIAGNOSTIC.md) · [Cierre GPU](DQ_Q1_GB10_TECHNICAL_CLOSURE.md) · [Q1 CPU](DQ_CPU_RESIDENT.md) |
| 23–24 nov., piloto integrado | Completar estados, recuperación y revisión de preguntas. | Q2 tuvo STOP y rechazo de formato, después recuperación literal. Q3 sufrió referencia interna y se reformuló administrativamente. CT2L requirió instrumentación, guarda acotada y carga directa. El ciclo concluyó E3 con procedencia explícita. [Q2](DQ_Q2_PSI_RECOVERY.md) · [CT2L E2](DQ_E2_FUNCTIONAL_VALIDATION.md) · [E3](DQ_E3_FUNCTIONAL_CLOSURE.md) |
| 24 nov., concisión, español y formato | Reducir decodificación, conservar contenido útil y cerrar el bloque de pregunta. | Concisión redujo tokens y generación con TTFT parecido. El prompt español introdujo una salida con `answer`. La parada al cierre conservó la pregunta y evitó ese bloque. [Conciso](DQ_FLEX_E1_MULTIVISUAL.md) · [Español](DQ_FLEX_ES_E1_RESULTADO.md) · [Parada](DQ_FLEX_ES_STOP_E1_RESULTADO.md) |
| 24 nov., G0/G1 y multivisual | Comprobar si GPU podía completar la carga DQ-Pilot y qué cobertura visual cabía en CPU. | G0 sintético pasó. G1 y las variantes pinned pararon. B aumentó candidatos con menor presupuesto que A; C y C2 iniciaron generación y pararon por swap global. Se consolidó B. [GPU](DQ_GB10_QUALIFICATION_E1.md) · [Pinned](DQ_G1_PINNED_DIAGNOSIS.md) · [Perfil final](DQ_MULTIVISUAL_CIERRE.md) |
| 24–25 nov., H33 | Comparar Flexible y Batch con E0 y panel comunes. | Flexible produjo Q1 y recibió respuesta humana. V1/v2 fallaron en fidelidad, la traducción administrativa no cumplió variante y los intentos nativos por bloques pararon. Cierre parcial, parche de fases aplicado en copia aislada. [Expediente H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#cierre-provisional-e-inventario-de-integración) |

## 3. Arquitectura y ciclo de vida

```mermaid
flowchart LR
    T[Testigo] --> UI[MapLibre y formulario]
    UI --> API[FastAPI y servicio de sesión]
    API --> SUP[Supervisor externo]
    SUP --> L[StageLease y guardas]
    SUP --> Q[Qwen textual]
    SUP --> C[CrossText2Loc]
    SUP --> D[DQ-Pilot]
    Q --> SUP
    C --> SUP
    D --> SUP
    SUP --> API
    API --> SSE[Proyección de progreso SSE]
    SSE --> UI
    C --> V[Verificador OSM y reranker futuros]
```

FastAPI conserva el original, el historial, las revisiones, las operaciones esperadas y la aceptación de terminales. Persiste el identificador de ronda, el texto, el ranking y la reserva privada. La emisión SSE anuncia transiciones y progreso, con reconexión y proyección del estado persistido. Un Vite/MapLibre experimental consumió el circuito E0–E3. La ruta principal del MVP sigue siendo la recuperación HTTP de una consulta. La incorporación del servicio conversacional y su proyección de testigo constituye trabajo pendiente. [Backend experimental](../.runtime/dq-flex-batch-development/source/backend/atlas_api/dq_supervised_sessions.py) · [Rutas experimentales](../.runtime/dq-flex-batch-development/source/backend/atlas_api/routes/freetext.py) · [Ruta principal](../backend/atlas_api/routes/retrieval.py) · [SSE y trabajo externo](DQ_CPU_RESIDENT.md).

El archivo de operación esperado contiene identidad de sesión, etapa, modo, configuración e identidad de activos. El plan liga entrada, modelo, scripts, política y entorno por SHA-256 canónico e identifica un UUID de ejecución. Una autorización separada fija hashes, alcance y caducidad. El supervisor vuelve a calcular las huellas, comprueba la exclusividad y repite el preflight bajo el mutex de StageLease. La reclamación persistente impide consumir dos veces una operación. Identifica PID y cgroup propios, arma la entrada y registra la traza. El proceso puede archivar una salida nativa antes de que el supervisor y el validador decidan admitirla. [StageLease](../.runtime/dq-flex-batch-development/source/research/dq_pilot_stage_lease_v1.py) · [Supervisor DQ53](../.runtime/dq-flex-batch-development/source/research/dq_pilot53_supervisor.py).

El postflight comprueba terminación, códigos de salida, ausencia del worker, cgroup, recursos y política. Libera el lease cuando la evidencia es conforme. Una finalización de `generate` puede coexistir con `FAILED` por formato o por postflight. Los expedientes incluyen `SUCCEEDED`, `FAILED`, `STOPPED_MEMORY` y `TIMED_OUT`. La reconciliación vuelve a verificar el cierre e incorpora su recibo sin sustituir el terminal inicial. La recuperación literal de una salida preservada es una intervención administrativa trazable, distinta de regenerar. DQ56 controla servicios de usuario y sus cgroups en rutas visuales. Los perfiles Qwen CPU y CT2L usan workers aislados con su propio cgroup y salida dedicada. [Protocolo Q2](DQ_Q2_PSI_RECOVERY.md) · [Postflight visual A](DQ_FLEX_ES_STOP_E1_RESULTADO.md).

| Worker | Entrada, carga y trabajo | Cierre y alcance |
|---|---|---|
| Qwen3-8B textual | Snapshot local BF16, plantilla sin thinking, entrada tokenizada antes de los pesos. `QwenCPUPort` prepara, arma y monitoriza un worker con la política B. La variante por bloques genera JSON de observaciones. | Resultado nativo y métricas cuando se completan. Postflight de proceso y cgroup. Ruta CPU real antes del contrato nativo por bloques; en H33 por bloques hubo STOP. [Lanzador](../scripts/run_dialogue_cartographic_qwen.py) |
| CrossText2Loc | `DockerCT2LPort` liga recursos, checkpoint, galería y texto completo. `direct_mmap` construye parámetros FP32 y transfiere a CUDA. Recupera sobre la galería exhaustiva. | Ranking, cosenos y reserva validados, retirada de recursos. E2/E3 y equivalencia aislada de ranking E1 acreditados. [Lanzador](../scripts/run_dialogue_blocks_ct2l.py) |
| DQ-Pilot | Carga one-shot CPU BF16/SDPA, panel y solicitud sellados, AutoProcessor, generación y parada por cierre. | Journals, salida nativa, decisión de host y publicación de la pregunta. Hay prototipos residentes y pruebas de coexistencia históricas; el perfil final es secuencial one-shot. [Worker visual](../.runtime/dq-flex-batch-development/source/research/dq_pilot_gb10_runtime_v1.py) |
| Qwen3-VL-8B futuro | Recibirá la descripción y claims verificables, fotografías y evidencia autorizada sobre la reserva Top-50 después del diálogo y del verificador OSM. | Paso previsto. Hay experimentos VLM independientes; el reranker final de esta arquitectura sigue sin integrar. [Integración VLM](PHASE_VLM_INTEGRATION_STAGE1_RESULTS.md) |

Los workers separados desacoplan dependencias, mantienen una sola etapa activa y permiten comprobar la liberación entre Qwen, CT2L y DQ-Pilot. La fase funcional no mantiene modelos simultáneamente residentes. La coexistencia que se observó en F5.11 es una evidencia histórica de otro protocolo. [Historial de coexistencia](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md).

## 4. Infraestructura GB10 y carga

La PGX utiliza ARM64 y NVIDIA GB10, CPU Grace y GPU Blackwell con DRAM compartida. CPU y CUDA mantienen espacios de asignación y contabilidad distintos. Los datos se pueden mapear o materializar y una colocación explícita mediante `.to("cuda")` o copia H2D sigue siendo trabajo. No se suman RSS, cgroup y bytes CUDA como si describieran tres memorias físicas. El stack de DQ G0 publicó PyTorch `2.11.0+cu130` y CUDA 13.0. La imagen histórica `crosstext2loc-gb10:f511` publicó la variante PyTorch NGC 26.02 con CUDA 13.1 en sus registros. La versión que anuncia el driver y la versión con que se construyó PyTorch son mediciones distintas. [NVIDIA GB10](https://build.nvidia.com/spark) · [Nota UMA de NVIDIA](https://nvidia.custhelp.com/app/answers/detail/a_id/5728/kw/device%20selection) · [G0](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutada-y-g1-preparada) · [Imagen histórica](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md).

| Concepto | Consecuencia en el pipeline |
|---|---|
| BF16 y FP32 | Dos y cuatro bytes por elemento respectivamente. Qwen textual y DQ-Pilot usan BF16 en las rutas descritas. El checkpoint CT2L directo preserva FP32. |
| SDPA | Operación de atención por producto escalar escalado. G0 comprobó una SDPA causal BF16 pequeña y el perfil DQ-Pilot CPU fija SDPA. El adaptador Qwen textual histórico delega la atención a Transformers. |
| Tensores, pesos y shards | Los pesos son tensores persistidos. Los shards Safetensors dividen los archivos y permiten verificar huellas y colocar piezas separadas. Una transferencia por bloques de un tensor puede requerir que el tensor destino completo esté reservado. |
| KV cache y prefill | El prefill procesa el contexto inicial y llena estado de atención. La decodificación reutiliza claves y valores para continuar. Longitud del contexto y tokens nuevos afectan costes distintos; TTFT abarca más que ambos conceptos por separado. |
| Pinned y H2D | Un búfer host pinned permite una copia H2D controlada y reutilizable, a costa de ocupar memoria no paginable mientras vive. La sincronización por bloque permite confirmar la copia y acota el progreso reconocido. |
| Meta, mmap y assign | Una arquitectura en `meta` declara formas sin almacenamiento de parámetros ordinarios. `mmap` abre tensor almacenado en archivo y sus páginas pueden materializarse después. `assign=True` instala el almacenamiento de origen en los parámetros y evita una copia sobre pesos ya reservados. Reconstruir buffers que no están en el estado y comprobar ausencia de tensores meta es parte de la carga. |

[Worker G1 y contexto](DQ_GB10_QUALIFICATION_E1.md#carga-progresiva-y-orden-de-calificación) · [CT2L directo](DQ_E2_FUNCTIONAL_VALIDATION.md#carga-directa-del-checkpoint-ct2l) · [PyTorch, módulo y carga de pesos](https://docs.pytorch.org/tutorials/recipes/recipes/module_load_state_dict_tips.html).

## 5. DQ-Pilot en GPU

El histórico H27 (DQ-PILOT.18) completó una generación real, con carga **93,82 s**, generación **42,46 s** y pico CUDA asignado **17,49 GB**. Su pregunta sobre un edificio a la izquierda pasó el contrato de formato y quedó sin validación discriminativa. DQ-PILOT.10 ya había completado una carga GPU de 8.292.166.656 parámetros sin forward. DQ-PILOT.11 produjo una pregunta nativa con las cuatro fotos H27. DQ-PILOT.16 falló antes de abrir el checkpoint. DQ-PILOT.21 reutilizó una carga residente en dos llamadas secuenciales: H27 pasó, H28 se rechazó por referencia interna y su raw no quedó preservado. Esa residencia histórica acredita reutilización limitada y queda fuera del objetivo one-shot actual. El caso prueba posibilidad funcional en las condiciones de aquel expediente. La validación integrada de Q1 encontró un error CUDA 304 de inicialización vinculado al socket UVM bajo seccomp y, tras comparar el entorno Docker F5.11, encontró otros STOP de recursos durante la carga. Las causas se distinguen por operación. [Registro H27 y Q1](EXPERIMENTS.md) · [Diagnóstico Q1](DQ_Q1_DIAGNOSTIC.md).

| Histórico GPU | Carga / TTFT / generación | Memoria y resultado |
|---|---|---|
| DQ-PILOT.10 | 88,986 s / no aplica / no aplica | 16.588.472.320 B reservados al cargar y cero al liberar. Sin processor ni generación |
| DQ-PILOT.11 | 90,245 s / 2,706 s / 42,523 s | 18.211.667.968 B de pico reservado. Q1 H27 materializada |
| DQ-PILOT.16 | Sin carga ni generación | Fallo al entrar en carga. Recursos liberados y fase B bloqueada |
| DQ-PILOT.18 | 93,815 s / 2,645 s / 42,462 s | 18.211.667.968 B de pico reservado. Una generación H27 |
| DQ-PILOT.21 residente | 94,210 s / 2,657 s / 42,203 s, métricas H27 | 17.489.911.296 B allocated / 18.211.667.968 B reserved de pico en H27. H28 reutilizó la carga y se rechazó |

[Fuentes GPU históricas y huellas](DIALOGUEVPR_EVIDENCE_CATALOG.md#registro-de-documentos-del-worktree-operativo).

Antes de las rutas comparadas del cuadro siguiente, Q1 r2 quedó en cero cargas y generaciones por el error CUDA 304. Los dos arranques de carga posteriores registraron reclaim directo global de +114 y +69 páginas en las trazas de referencia. La reemisión auditada con DQ56 v2 paró a 102/729 con +15 µs de PSI acumulado sin reclaim concurrente. DQ56 v3 confirmó un aviso de +9 µs con una muestra limpia y detuvo el segundo pulso de 7,397 ms a 132/729. El postflight inicial de v3 vio 0,14 % y se reconcilió. Estos estados permanecen en el registro y ninguno publicó Q1. [Cronología de Q1 y guardas](TFG_COMPLETION_ROADMAP.md#historial-de-avances) · [Trazas y liberaciones](EXPERIMENTS.md).

| Ruta Q1 bajo supervisión | Progreso y tiempo a STOP desde primera muestra | Señal en intervalo decisivo | RAM mínima / máximo cgroup muestreado |
|---|---|---|---|
| Carga directa secuencial | 148/729, 58,68 s | PSI some/full 25.350/25.211 µs y 34 páginas globales scan/steal | 66,18 / 8,14 GiB |
| CPU→CUDA DQ56 v3 | 729/729 en CPU, transferencia incompleta, 18,61 s | 1.055/1.052 µs, pulso por encima del límite v3 | 86,44 / 1,72 GiB |
| CPU→CUDA v4 | 729/729 en CPU, 19,62 s | 2.933/2.911 µs y una página swap-out | 86,52 / 1,76 GiB |
| CPU→CUDA diagnóstica | 729/729 en CPU, 102,86 s | Segundo pulso 1.740/1.692 µs, sin reclaim ni swap registrados | 71,14 / 5,14 GiB |
| Directa tipo H27 | 206/729, 76,14 s | 117.494/117.222 µs y 32 páginas globales scan/steal | 64,41 / 9,98 GiB |

Estas rutas quedaron sin Q1. Las muestras de ejecución de la comparativa tenían avg10 0,00 %, sin OOM registrado. La sonda captura deltas acumulativos durante el intervalo, y los globales no atribuyen actividad a una tarea. Las variantes difieren en su supervisión y no forman un ensayo controlado de cargadores. [Cierre técnico y operaciones](DQ_Q1_GB10_TECHNICAL_CLOSURE.md) · [Registro de intentos](TFG_COMPLETION_ROADMAP.md#historial-de-avances).

| Calificación aislada | Hardware, método y progreso | STOP / estado y recursos |
|---|---|---|
| G0 sintético | Capacidad CUDA 12.1, microprueba causal BF16/SDPA sin pesos ni `generate`. Preparación 677,25 ms, SDPA 4,03 ms, worker 907,49 ms | Éxito, CUDA pico 144,5 KiB asignados / 2 MiB reservados, 0 asignado al liberar; cuatro muestras conformes sin PSI incremental, reclaim, swap u OOM |
| G1 original | Meta, un shard abierto a la vez y SHA-256 antes de abrir el mapeo; copias hasta 64 MiB; primer shard verificado y último hito 32/729. El rango activo fue 33–64. 2.433.283.072 B reconstruidos hasta hito 32; bytes finales exactos y pico CUDA sin registro | STOP a 23,757 s; PSI global 25.410/25.378 µs, avg10 0,00 %, sin deltas locales, reclaim, swap u OOM en ese intervalo. 3,49 GiB cgroup, RSS 3,84 GiB, RAM mínima 84,49 GiB. Reconciliación tras PSI 0,18 % inicial |
| G1 pinned v2 | Un búfer reutilizable de 8 MiB, bloque por bloque con sincronización y trazas. Dos shards completados, 590 parámetros, 1.727 bloques y 9.959.673.856 B H2D confirmados. Tercer shard pendiente de SHA | STOP a 11,436 s, presión local tras aviso global; PSI local 3.554/3.554 µs, global 26.718/26.614 µs; reclaim global +1.748/+1.702 páginas, sin reclaim directo local, swap u OOM registrados. CUDA pico 9.993.122.304/10.141.827.072 B, cgroup 674.103.296 B |
| G1 pinned v3 | Cuatro SHA antes de CUDA, descriptores protegidos por read leases, búfer de 8 MiB. 58 parámetros y 454 bloques, 3.391.211.520 B H2D. Tensor 59 en staging sin copia iniciada | STOP a 11,435 s, PSI global 129.565/129.565 µs; sin deltas local, reclaim, swap u OOM en el intervalo. CUDA 3,19/3,21 GiB, RSS 4,09 GiB, cgroup 0,61 GiB. Reconciliación tras PSI inicial 1,08 % |

### Ejemplo de transferencia CPU → memoria pinned → CUDA

La hipótesis de G1 pinned era separar la lectura de los pesos desde memoria paginable del envío a CUDA. La *pinned memory* es RAM del host cuyas páginas permanecen fijadas mientras vive el búfer. El siguiente ejemplo reproduce el recorrido con un tensor sintético.

```python
import torch

# 1. Crear un tensor en la memoria convencional de la CPU.
tensor_cpu = torch.randn(1024, 1024, device="cpu")

# 2. Copiar el tensor a pinned memory (RAM del host).
tensor_pinned = tensor_cpu.pin_memory()

# 3. Solicitar la transferencia a CUDA sin bloquear al hilo de CPU.
tensor_gpu = tensor_pinned.to("cuda", non_blocking=True)

# 4. Esperar a que termine antes de reutilizar el origen, si procede.
torch.cuda.synchronize()
```

En G1 pinned v2 y v3, el origen real era un bloque de pesos BF16 leído del shard Safetensors mapeado. El worker reutilizaba un único búfer pinned de 8 MiB, copiaba el bloque a una región del parámetro CUDA ya asignado y sincronizaba únicamente el stream de copia antes de sobrescribir el búfer. Así se acotaba la memoria pinned y se podía confirmar qué bloques habían llegado a CUDA. En el ejemplo, `torch.cuda.synchronize()` espera el trabajo pendiente del dispositivo. En ambos casos la memoria física compartida de GB10 sigue permitiendo distinguir el origen host y el destino CUDA. Las dos ejecuciones se interrumpieron antes de completar la carga, por lo que la hipótesis de estabilidad quedó sin confirmar. [Implementación y trazas de G1 pinned](DQ_G1_PINNED_DIAGNOSIS.md#variante-seleccionada-y-guardas).

G1 planeaba asignar 729 tensores, aplicar 728 renombrados y reconstruir tres buffers RoPE FP32. Las comprobaciones offline de mapeo y reconstrucción no acreditan finalización CUDA. G1, v2 y v3 acabaron antes de RoPE final, forwards o generación. El staging v2 avanzó más; cambiaron las condiciones del host. V3 confirma que verificar shards con los pesos ya residentes no es condición necesaria para un STOP. No quedó demostrado el papel causal del driver, UVM, calentamiento, mapeo de disco o colocación CUDA. Los tres cierres liberaron su cgroup y StageLease tras verificar recursos. G2–G4, visión, prefill y generación quedaban condicionados a completar G1. Se cerró provisionalmente esta línea al disponer del perfil CPU y faltar una corrección respaldada. [G0 y G1](DQ_GB10_QUALIFICATION_E1.md) · [Recibos pinned v2/v3, bytes y SHA](DQ_G1_PINNED_DIAGNOSIS.md).

## 6. DQ-Pilot en CPU y control de salida

| Variante ejecutada | Entrada total / visual | Salida real | TTFT / cola / generación, s | Resultado de host |
|---|---:|---:|---:|---|
| Q1 integrada | 4.340 / 4.144 | 438 | 150,801 / 352,061 / 502,862 | Pregunta oficial en CPU, 3,400 s de carga, aceptación funcional tras revisión |
| Q2 integrada con salida completa | 4.025 / 3.774 | 455 | 128,214 / 375,182 / 503,396 | Formato rechazado; recuperación literal posterior |
| Q3 integrada | 3.723 / 3.441 | 431 | 111,940 / 340,433 / 452,373 | EOS y rechazo de referencia interna, reformulación administrativa |
| FLEX-CPU-CONCISE-01 | 4.044 / 3.774 | 55 | 129,471 / 42,734 / 172,206 | EOS, pregunta inglesa válida en forma |
| FLEX-ES-CONCISE-01 | 4.108 / 3.774 | 169 | 130,94 / 133,49 / 264,43 | Español, bloque `answer`, rechazo estructural |
| FLEX-ES-CONCISE-STOP-01 (A) | 4.108 / 3.774 | 139 | 130,16 / 109,36 / 239,52 | `question_block_closed`, pregunta válida, `FAILED` inicial por cgroup, liberado por reconciliación |
| B E1 | 3.097 / 2.720 | 139 | 76,60 / 106,06 / 182,66 | `question_block_closed`, `SUCCEEDED` |

Q2 tuvo además un intento por PSI que terminó antes de publicar texto. El segundo pulso global de 1 µs llegó 60,72 s después del primero, que había sido confirmado por una muestra limpia. No hubo corroboración local ni swap u OOM en esas observaciones. Una corrección DQ56 CPU para micro-PSI global aislado permitió la siguiente ejecución; su salida completa seguía incumpliendo formato. Q1 tuvo revisión técnica por orientación y solapamiento y aceptación funcional del operador. Q3 preguntó por ventanas usando una referencia a la imagen y se rechazó; la reformulación dirigida al observador se archivó como intervención. [Q1 y Q2](DQ_CPU_RESIDENT.md) · [Recuperación Q2](DQ_Q2_PSI_RECOVERY.md) · [Q3](DQ_E2_RANKING_AND_Q3.md) · [Latencias integradas](DQ_E3_FUNCTIONAL_CLOSURE.md#tiempos-y-recursos-del-recorrido-completado).

El mensaje original permite razonamiento largo antes de la pregunta. El conciso acotó el contraste visual. Frente a Q2, pasó de 408 a 29 tokens de `think` retokenizados y de 455 a 55 tokens de salida real, con TTFT casi igual. La generación cayó 65,79 %, principalmente por la cola de decodificación. El español pidió una justificación breve y pregunta en español, pero generó `answer`. El criterio de cierre evitó ese bloque con la misma pregunta literal y redujo 30 tokens y 24,12 s de decodificación frente al control español sin parada. La auditoría de Q1, Q2 y Q3 atribuyó a think/question 403/22, 408/34 y 399/19 tokens retokenizados, respectivamente. Los tokens repetidos de think según ventanas de ocho fueron 112, 114 y 49. En A y B se retokenizaron 106 tokens de `think` y 21 de pregunta. El resultado de la retokenización puede diferir del contador de `generate`, por delimitadores, EOS y fronteras. El TTFT abarca procesamiento previo al primer token, incluyendo visión y prefill donde corresponda. Los logs históricos carecen de una separación exclusiva del encoder visual. [Concisión](DQ_FLEX_E1_MULTIVISUAL.md) · [Español](DQ_FLEX_ES_E1_RESULTADO.md) · [Parada y comparación](DQ_FLEX_ES_STOP_E1_RESULTADO.md) · [Medición offline](DQ_FLEXIBLE_OFFLINE.md).

## 7. Perfiles multivisuales

Resultados de E1 con el prompt español y el cierre de pregunta. Los tiempos de pared corresponden a escritura de aprobación hasta terminal inicial. En C y C2, entrada visual y total proceden del procesador offline y el worker real acreditó una carga y `GENERATE_STARTED`. ND indica dato sin registro o salida no disponible.

| Perfil | Candidatos / JPEG / lado máx. | Visuales / entrada total | Carga / TTFT / decodificación / generación, s | Salida / pared, s | RSS / cgroup / RAM disponible, GiB | Terminal |
|---|---|---:|---|---|---|---|
| A | 4 / 4 / 1.024 px | 3.774 / 4.108 | 3,38 / 130,16 / 109,36 / 239,52 | 139 / 269,30 | 17,42 / 2,51 / 88,52 | Pregunta válida, `question_block_closed`, `FAILED` por postflight inicial, cierre reconciliado |
| B | 10 / 10 / 560 px | 2.720 / 3.097 | 3,35 / 76,60 / 106,06 / 182,66 | 139 / 221,20 | 17,47 / 2,57 / 88,47 | Misma pregunta válida, `question_block_closed`, `SUCCEEDED` |
| C2 | 10 / 20 / 448 px | 3.552 / 3.949 | Carga completada sin duración / ND / ND / interrumpida | ND / 105,07 | 10,38 / 1,90 / 89,03 parciales | `STOPPED_MEMORY`, dos páginas de swap-in global, salida no evaluable |
| C | 10 / 39 / 448 px | 6.928 / 7.363 | Carga completada sin duración / ND / ND / interrumpida | ND / 98,60 | 5,18 / 2,68 / 88,18 parciales | `STOPPED_MEMORY`, una página de swap-in global, salida no evaluable |

[Comparativa A/B/C2 y terminales](DQ_MULTIVISUAL_CIERRE.md) · [Comparativa A/B/C y terminales](DQ_MULTIVISUAL_C_RESULTADO.md) · [Plan C2](DQ_MULTIVISUAL_C2_PLAN.md).

A y B preguntaron por una puerta rectangular en el centro de la fachada de piedra con soportales, sin aclaración ni `answer`. La forma y posición son un dato nuevo, aunque el centro de la fachada puede ser difícil de identificar y la discriminación entre candidatos sigue sin medirse. B redujo el TTFT en unos 53,56 s y la generación en unos 56,86 s en este E1. El valor de diez vistas es la cobertura de diez candidatos, no un resultado de precisión. Cambian a la vez las imágenes, el número y la resolución. Reducir lado máximo disminuye los parches de cada imagen; diez imágenes pequeñas sumaron menos tokens que cuatro grandes. La suma depende de los grids reales, redimensionado, relación de aspecto y fusión espacial. [Resultado B](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).

Los cuatro perfiles observaron PSI avg10 global y local de 0,00 %. Los deltas globales `some/full` fueron 0/0 µs en A y 5/4 µs en B. En C2 se observaron dos páginas de swap-in global, sin actividad local ni OOM. C registró una. Las paradas preservaron recibo y liberación y no permiten concluir incompatibilidad con 20 o 39 vistas ni evaluar una pregunta ausente. C ofrece hasta cuatro perspectivas, salvo tres en la última celda. C2 conserva la primaria de B y una segunda de distinta secuencia. Se adoptó B al cerrar C2, conforme al criterio operativo acordado. [Guardas y cierre](DQ_MULTIVISUAL_CIERRE.md).

| Comparación con procesador, sin `generate` | Imágenes | Visuales / total del recibo preparatorio |
|---|---:|---:|
| A, control histórico de preparación | 4 | 3.774 / 4.044 |
| B 560 px | 10 | 2.720 / 3.131 |
| C 448 px | 39 | 6.928 / 7.600 |
| D, mosaico 672 px por celda | 10 | 5.760 / 6.435 |
| E, vistas a resolución de caché | 39 | 38.983 / 39.655 |

Los totales de esta tabla pertenecen al mensaje de preparación y pueden diferir de los intentos. D combina vistas por filas y rellena en gris la baldosa faltante de la última celda. La medición del procesador describe capacidad de empaquetado y coste visual, sin evaluar contenido de preguntas. [Perfiles offline y huellas](DQ_GB10_QUALIFICATION_E1.md#perfiles-multivisuales).

## 8. Selección espacial y calidad

**Algoritmo H33.** `prepare(query_id)` carga el E0 exhaustivo de Madrid 50 m, toma diez celdas ordenadas y cruza inventario Mapillary con caché local. Alrededor del centro WGS84 recorta a ±0,002° de latitud y ±0,003° de longitud. Transforma centro y cámara a EPSG:25830, reconstruye cuadrados de 50 × 50 m y comprueba un radio de 100 m medido desde la superficie. Para una celda de centro $c=(x_c,y_c)$, semilado 25 y cámara $p=(x,y)$, mide

$$
d_{pol}=\sqrt{\max(|x-x_c|-25,0)^2+\max(|y-y_c|-25,0)^2},\qquad d_c=\|p-c\|_2.
$$

La pertenencia al cuadrado distingue interior, borde y exterior. El borde pertenece al cuadrado cerrado y se admite como interior en el selector. Se registra bearing al centro, diferencia angular circular y sensibilidad. Tipos equirectangulares, esféricos o cilíndricos toman una rama omnidireccional de política y las cámaras de perspectiva sin rumbo quedan fuera del fallback exterior. Desde la cámara de perspectiva exterior, el criterio efectivo de orientación es el área positiva de intersección entre apertura hipotética de 90° y celda, dentro de 100 m. Se conservan diagnósticos a 60° y 120°. La mera intersección de un extremo puede pasar incluso con el centro fuera del cono. Las asociaciones ambiguas entre celdas del panel se descartan. El orden final es puesto de ranking, preferencia por interior, menor distancia al polígono, `quality_score` descendente, menor distancia al centro e ID de imagen. El fallback exterior elige una vista que cumple esas condiciones para esa misma celda. Sin JPEG elegible o al faltar un candidato, el selector devuelve panel incompleto y el plan queda sin sellar. [Selector `prepare`](../.runtime/dq-flex-batch-development/select-e0.py) · [Geometría y ambigüedad](../src/tfg_phase0/camera_candidate_spatial.py).

```mermaid
flowchart LR
    A["A · cámara dentro del cuadrado"] --> AZ["Vista interior elegible"]
    B["B · cámara fuera, flecha hacia el cuadrado"] --> BZ["Cono solapa el cuadrado"]
    C["C · cámara fuera, flecha hacia fuera"] --> CZ["Cono sin solape"]
```

Para una figura a escala en TikZ se recomienda dibujar el mismo cuadrado en los tres casos, un punto de cámara y su flecha, con cono punteado y área compartida sombreada en B. A muestra pertenencia a la celda, con encuadre pendiente de revisión. C ilustra rechazo geométrico. La flecha de cámara usa metadatos, mientras que la orientación del observador requiere un referente propio. La visibilidad depende además de perspectiva, fachada, obstáculos y encuadre. La revisión de H33 observó **3 interiores, 2 exteriores plausibles, 5 exteriores inciertas y 0 casos C inequívocos**. Se conservan ID de Mapillary, secuencia, relación a la celda, coordenadas de cámara en custodia privada y hashes. Esta clasificación cualitativa no confirma visibilidad efectiva. [Revisión sellada de H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#revisión-del-panel-visual-sellado).

**Filtros activos en H33.** Decodificación JPEG, lado corto de origen de al menos 224 px, verificación SHA-256 y unicidad exacta de la foto en el panel, además de elegibilidad espacial. El sellado vuelve a comprobar integridad y dimensiones. Mapillary define `quality_score` como indicador predictivo de calidad visual en [0,1]. El selector lo usa como ordenación y admite nulo como cero; no aplica corte por calidad, ni descarte automático por desenfoque, oscuridad u oclusión. La revisión cualitativa cubre encuadre y visibilidad con criterios distintos a la integridad del archivo. [Campo Mapillary](https://forum.mapillary.com/t/feedback-wanted-new-quality-score-field-on-mapillary-images-and-sequences/10397) · [Política H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

| Control relacionado | Cálculo y criterio observado | Relación con perfil B |
|---|---|---|
| Auditoría I20 | JPEG original en gris $G$. Contraste $\sigma(G)=\sqrt{\frac1N\sum(G_j-\bar G)^2}$. Fracciones oscuras 0–15 y claras 240–255. Alertas al alcanzar 0,80 de cualquiera, si $\sigma<12$, si lado corto <480 px o si la varianza de bordes <20 | Auditoría independiente. Sin sustitución automática |
| Bordes I20 | `PIL.ImageFilter.FIND_EDGES`, núcleo 3 × 3 centro 8 y vecinos −1. $V_E=\frac1N\sum(E_j-\bar E)^2$ sobre la imagen filtrada de Pillow, con su tratamiento de píxeles y bordes | Indicador de uniformidad o nitidez. Sus valores no se identifican con la varianza del Laplaciano convencional |
| dHash | Gris reescalado a 9 × 8, compara vecinos horizontales y codifica 64 bits. $d_H(a,b)=\operatorname{popcount}(a\oplus b)$. La auditoría H26–H37 envía ≤6 a revisión; el cribado experimental de C excluyó distancias <7 | Complemento separado de la unicidad exacta por SHA-256 |
| Gate visual | `ACCEPT`, `REVIEW`, `REJECT` y reservas ordenadas. Solo `ACCEPT` válido permite utilizar la asociación; conserva índices, hashes, presupuesto y posibles sustituciones | Módulo independiente. El selector de H33 no invoca el gate ni utiliza sus reservas |

[Código auditoría I20](../scripts/audit_i20_reference_technical_quality.py) · [Código dHash](../scripts/hash_h26_h37_assets.py) · [Gate visual y reservas](../src/tfg_phase0/visual_quality_gate.py) · [Cribado C](DQ_FLEX_E1_MULTIVISUAL.md).

## 9. Entrada multimodal

`prepare_pair()` conserva ranking, descripción y orden común de candidatos. Con `resized_jpeg()` comprueba SHA-256 del JPEG fuente, decodifica en RGB y aplica `thumbnail` Lanczos a 560 px manteniendo proporción. El sellador asocia cada `Candidate ID` con alias ordinal de candidato y medio. El panel usa alias `C1`–`C10`; el mensaje nativo los presenta como `Candidate Place 1`–`Candidate Place 10`. Los ficheros sellados son `I1.jpg`–`I10.jpg`. La fuente verificable de correspondencia es el orden y la asociación física registrada en `panel.json`, el ranking y `request.json`. El manifiesto fija SHA-256 y contenido de `media` y coteja sus filas con el prompt. [Sellador `prepare_pair`](../.runtime/dq-flex-batch-development/source/scripts/run_dq_development_pair.py) · [Redimensionado](../.runtime/dq-flex-batch-development/source/scripts/run_dq_e1_multivisual.py).

`grouped_messages()` intercala etiqueta y JPEG individual en el mensaje, junto con contexto e historial permitidos. El backend abre cada JPEG RGB, llama a `AutoProcessor.apply_chat_template()` y prepara `input_ids`, `pixel_values` e `image_grid_thw` para `model.generate()`. Para un grid $(t,h,w)$ con fusión espacial de lado $s$, los tokens visuales corresponden a $t h w/s^2$ en el grid del procesador. La cuenta válida para el paquete es la medida de su expectativa y del procesador. En H33 el panel común tiene 2.800 visuales, 3.235 totales Flexible y 3.263 Batch. [Mensajes agrupados](../.runtime/dq-flex-batch-development/source/research/dq_pilot_e1_multivisual.py) · [Processor y ejecución](../.runtime/dq-flex-batch-development/source/research/dq_pilot_gb10_runtime_v1.py) · [Manifiesto pareado](../.runtime/dq-flex-batch-development/pair.json).

La inspección humana deriva una hoja PNG disponiendo las miniaturas del panel en orden, un HTML con revisión y mapa y un JSON con fuentes, geometría, observaciones y huellas. El expediente conserva `panel-contact-sheet.png`, `panel-review.html` y `panel-manifest.json`. El modelo recibe JPEG independientes. El generador único del PNG y HTML H33 no quedó localizado en las rutas de código consultadas. El auditor multivisual documentado produce una hoja JPG en otro expediente. La trazabilidad H33 se apoya en manifiesto, selector y reproducción offline de correspondencias. La vista de testigo se restringe durante la sesión. [Expediente de panel y procedencia](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#revisión-del-panel-visual-sellado) · [Directorio privado de revisión](../.runtime/dq-flex-batch-development/panel-review/) · [Auditor multivisual](../.runtime/dq-flex-batch-development/source/scripts/audit_dq_multivisual_10x4.py).

## 10. Flexible, Batch y validadores

```mermaid
flowchart TD
    E0[Ranking E0 y panel B] --> F[Flexible genera una pregunta]
    E0 --> B[Batch genera el lote de preguntas]
    F --> R[Respuesta literal]
    R --> X[Bloque nuevo, composición y CT2L]
    X -->|Quedan rondas| F
    X -->|Fin| T[Ranking terminal]
    B --> S[Preguntas y respuestas en secuencia sin cambiar el panel]
    S --> U[Composición y recuperación final]
    U --> T
```

Flexible hace hasta tres rondas de una pregunta principal y hasta dos aclaraciones relacionadas, con respuesta conjunta por ronda. E0 parte de la base, E1 añade Q1, E2 añade Q2 y E3 añade Q3. Tras cada respuesta se actualiza la descripción y CT2L recupera. El siguiente panel depende del resultado nuevo. Batch fija hasta tres bloques de pregunta a partir de E0 en una llamada inicial. Presenta cada bloque tras cerrar el anterior, recoge literales, usa una única actualización textual final y una única recuperación final en el funcionamiento previsto. Los intermedios son opcionales y requieren ejecución real y registrada para aparecer como rankings; permanecen pendientes en H33. Flexible se prefiere por adaptabilidad y control de parada. Batch podría ahorrar esperas de modelo por agrupar llamadas, sin medición pareada que cuantifique el ahorro. [Contrato de los dos brazos](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#contratos-y-pruebas-offline) · [Pruebas del procesador y decodificador simulado](../.runtime/dq-flex-batch-development/offline.receipt.json).

| Caso | Regla de admisión |
|---|---|
| Formato nativo | `think` seguido de `question`; se rechaza `answer`, comentario añadido, pregunta incompleta y exceso de interrogativas |
| Flexible | Una principal y aclaraciones relacionadas, hasta tres interrogativas totales. Se valida estructura y redundancia. |
| Batch | `<questions>` engloba bloques `<question>`; se valida cada turno y se rechazan duplicados entre turnos. El cierre singular no termina el lote. |
| Criterio de parada | `GeneratedQuestionStop` decodifica solo tokens generados. Encuentra un cierre incluso si cruza tokens. Texto de prompt y cierre del formato incorrecto quedan fuera. |
| Espacial | «Mirando hacia la plaza, ¿…?» se admite estructuralmente. «…en la imagen» remite al panel y se rechaza. «¿Qué tipo de edificios rodean la plaza?» tiene entidad de referencia. Izquierda y derecha requieren un eje que el observador pueda reconocer; norte/sur exigen referente o evidencia. |

La referencia egocéntrica corresponde al observador. Una orientación geográfica usa ejes del mapa. El rumbo de cámara pertenece a la captura y puede divergir de ambos. Una relación «junto a», «enfrente de la entrada» o cardinal contextualizada puede separar lugares. El validador corregido conserva estas expresiones y bloquea referencias a las imágenes que el testigo no ve. La admisión sintáctica deja pendiente novedad, claridad, observabilidad y discriminación. Q3 integrada aporta un ejemplo real de rechazo por «imagen» y reformulación posterior como pregunta sobre los edificios que ve el testigo. [Validador Flexible](../.runtime/dq-flex-batch-development/source/research/dq_pilot_flexible_v1.py) · [Batch](../.runtime/dq-flex-batch-development/source/research/dq_pilot_development_batch.py) · [Parada](../.runtime/dq-flex-batch-development/source/research/dq_pilot_question_stop.py) · [Q3 real](DQ_E2_RANKING_AND_Q3.md#generación-q3-y-rechazo-por-referencia-interna).

### Finalización anticipada en Flexible

**Original publicado.** DQ-Pilot analiza las vistas y el historial para formular una DQ. El SFT enseña una pregunta por ejemplo y el GRPO recompensa el formato y la ganancia de recuperación. El prompt de GRPO y el de inferencia piden una pregunta. La expresión regular de recompensa de formato permite un interior vacío, pero ese caso recibe cero en la recompensa de recuperación y en evaluación provoca el fallback `Please output I don't know.` enviado al respondedor sintético. El bucle oficial ejecuta E0 y cinco turnos de pregunta/respuesta por consulta. El número de turnos lo fija el evaluador. El contrato publicado carece de token, etiqueta o acción de abstención y de una decisión de suficiencia de la descripción. El artículo y los ejemplos visibles de pregunta supervisada y GRPO aportan evidencia del objetivo de entrenamiento. La revisión de ejemplos es muestral. [Artículo, §§4.1, 4.3 y 5.1](https://arxiv.org/html/2607.14115) · [Inferencia oficial](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py#L183) · [Bucle de evaluación](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py#L334) · [Prompt GRPO](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/training/grpo/questioner_prompt.txt) · [Recompensas GRPO](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/training/grpo/plugin/plugin.py#L52) · [Ejemplos publicados](https://huggingface.co/datasets/graysonggg/dlgpr).

**Adaptación actual.** El prompt español de Flexible exige una pregunta principal sobre un rasgo visible, discriminativo y pendiente, con hasta dos aclaraciones vinculadas. `GeneratedQuestionStop` corta al reconocer el cierre estructural en los tokens generados. Su expresión regular admite el interior vacío. `question_block_closed` mide el fin de la decodificación. El host valida después el bloque completo, la pregunta y las repeticiones normalizadas. La discriminación, observabilidad y novedad semánticas quedan sujetas a revisión. Batch exige de uno a tres bloques válidos sobre el panel de E0 y corta con `batch_question_block_closed` al cerrar el plural. Puede proponer un lote más corto, con un mínimo de una pregunta y sin reconsiderar el panel tras cada respuesta. Batch permanece fuera de la API Flexible. [Prompt y proyección Flexible](../.runtime/dq-flex-batch-development/source/research/dq_pilot_flexible_v1.py) · [Parada de generación](../.runtime/dq-flex-batch-development/source/research/dq_pilot_question_stop.py) · [Validación del runtime](../.runtime/dq-flex-batch-development/source/research/dq_pilot_gb10_runtime_v1.py) · [Contrato Batch](../.runtime/dq-flex-batch-development/source/research/dq_pilot_development_batch.py).

| Situación | Resultado actual |
|---|---|
| Vistas parecidas, descripción suficiente o modelo sin una pregunta útil | El sistema solicita igualmente una pregunta con un panel válido. Una salida formalmente válida puede pasar la forma aunque carezca de utilidad semántica. Una repetición reconocida se rechaza. |
| EOS solo, pregunta vacía o formato incompleto | El host rechaza la salida. Un bloque vacío puede activar el criterio de cierre y fallar después en la validación. La API usa `INVALID_QUESTION` al rechazar el resultado de pregunta o fallar su proyección. Si el fallo viene del supervisor, conserva el estado de fallo recibido, como `FAILED` o `TIMED_OUT`. |
| Panel B incompleto | `stopped / INCOMPLETE_PANEL`. Se conserva el ranking ya publicado y se omite la inferencia visual. Un panel completo también puede tener rasgos insuficientes para decidir. |
| Fallo de ejecución o memoria | `stopped`, con el código devuelto por el supervisor, `WORKER_INTERRUPTED` ante una excepción del worker o `RELEASE_UNVERIFIED` si procede. `STOPPED_MEMORY` se conserva incluso si la liberación queda por verificar. |
| El usuario elige «Finalizar aquí» | `completed / USER_FINISHED` mediante `POST /sessions/{id}/finish` desde `awaiting_answer`. Puede cerrar en E0, E1 o E2 después de generar Q1, Q2 o Q3 respectivamente, con esa pregunta pendiente en el historial. El cierre temprano durante el procesamiento activo devuelve conflicto. Cancelar sigue el flujo `cancelled / USER_CANCELLED` cuando la cancelación se confirma. |
| Se valida E3 | `completed / MAX_ROUNDS` tras la tercera respuesta y recuperación. Se cierra antes de preparar otro panel. |

El servicio publica el ranking exhaustivo, la consulta acumulada y la reserva interna Top-50 por ronda validada. La vista normal selecciona el último ranking disponible en MapLibre y muestra las rondas que existen. El modo testigo mantiene estos datos en disco y los omite en la vista pública. SSE ya publica y cierra con los estados terminales. En una etapa fallida, `session.round`, `queries[-1]` o `text_state` pueden ir por delante del último ranking válido. El futuro verificador OSM y el reranker Qwen3-VL-8B deben recibir el mismo registro interno de `rankings[-1]`, con ronda, ranking, consulta asociada y reserva. La continuación hacia esos componentes queda pendiente de integración. [Servicio y persistencia](../backend/atlas_api/dialogue_sessions.py) · [FastAPI y SSE](../backend/atlas_api/routes/dialogue.py) · [Vista y mapa](../frontend/src/dialogue-session.js) · [Adaptador supervisado](../backend/atlas_api/dialogue_supervised.py).

**Reanudación manual de Qwen E0 en 18088.** El operador solicita
`POST /sessions/{id}/qwen-e0/prepare` con el UUID del intento detenido por
`STOPPED_MEMORY`. Solo se admite al comienzo de la sesión, sin interpretación
E0 ni operaciones activas, con postflight de liberación verificado, StageLease
libre y sin workers residuales. Quedan registrados la descripción, los eventos,
los intentos y sus autorizaciones previas. La preparación asigna un UUID y un
plan propios, ejecuta el preflight habitual y espera una autorización específica.
Un nuevo intento requiere otra solicitud explícita. El futuro perfil interactivo
ordinario podrá incorporar este mecanismo de recuperación explícita.
[Servicio y persistencia](../backend/atlas_api/dialogue_sessions.py) ·
[Verificación de liberación](../backend/atlas_api/dialogue_native.py).

**Propuesta de la auditoría inicial.**

1. Conservar «Finalizar aquí» y ofrecer «Omitir refinamiento» como opción seleccionada al iniciar. Aplicarla tras persistir E0 y antes del panel y DQ-Pilot, con `completed / USER_FINISHED`. La opción requiere un campo de inicio persistido, la comprobación de idempotencia y un control de interfaz. Ahorra la primera etapa visual. La misma salida interna permite continuar desde E0–E3.
2. Probar por separado un resultado explícito y versionado de pregunta o abstención (`no_useful_question`). Pedir que la decisión use el panel B, la descripción literal y las respuestas previas. Añadir una forma cerrada de abstención al prompt y al contrato del runtime, reconocer su delimitador en `StoppingCriteria` y validar ambas ramas de forma excluyente. La proyección supervisada debe verificar identidad, contexto y liberación como para una pregunta. Solo tras una abstención válida, cerrar como `completed / NO_USEFUL_QUESTION`, sin crear turno ni lanzar otra composición o recuperación. Formular esa decisión requiere ejecutar DQ-Pilot en el panel actual. El ahorro vendría de las etapas posteriores omitidas. El cambio de prompt por sí solo carece de evidencia de fiabilidad.
3. Conservar la validación de `en_cartographic`, la composición por bloques con la descripción acumulada completa, las 300 posiciones CLIP, la reserva Top-N y las condiciones de supervisor, StageLease y postflight. Mantener panel incompleto, salida inválida, fallo y memoria como motivos de detención. Tratar margen de puntuaciones, estabilidad del orden, similitud coseno, redundancia e información discriminativa como señales de análisis. La similitud coseno carece de interpretación como probabilidad calibrada y la estabilidad entre rondas requiere históricos. Dejar los umbrales y el cierre por confianza fuera de esta integración.

**Evidencia y decisión de alcance.** Los dobles acreditaron la persistencia
y los cierres voluntarios en E0, E1 y E2. Para evitar rondas con escaso
contraste se exploraron la abstención XML `dq-flexible-abstention-v1` y
la línea compacta `dq-flexible-abstention-v2` con motivo cerrado. Las
pruebas offline validaron sintaxis y transiciones. En real, la versión
XML produjo una etiqueta incompleta. La v2 y su ajuste de instrucciones
produjeron dos preguntas con referencias internas rechazadas. Quedaron
sin estimar la utilidad, las falsas abstenciones y el ahorro de rondas.
El `STOPPED_MEMORY` de `a7f18b26-bccd-45b3-beb8-9c9af06d417b` ocurrió con
abstención desactivada y su origen exacto sigue indeterminado.
La propuesta de abstención del apartado anterior queda archivada.

La configuración final usa el prompt histórico y
`ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION=false`. Conserva el cierre
voluntario, el máximo de tres rondas y el cierre técnico por pregunta
inválida, con el último ranking válido y su motivo. El piloto de
abstención de H36 se cancela. Las dos versiones experimentales, el
protocolo, las pruebas y los resultados quedan como antecedentes.
[Decisión](DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr) · [Evidencias](EXPERIMENTS.md#2026-11-27--cierre-del-experimento-de-abstención-automática).


## 11. Qwen textual y acumulación

F5.2 `translate_en_cartographic` reformula en inglés las entidades y relaciones cartografiables y preserva negaciones, orientación, distancias, números y topónimos exactos. `protect_toponyms` y `restore_toponyms` ligan marcadores a menciones autorizadas y rechazan sustituciones, omisiones y duplicados. Una traducción convencional puede conservar el significado literal sin aplicar el criterio de reformulación cartográfica. La adaptación por bloques retiene detalles visuales complementarios útiles para identificar entidades o relaciones aunque no figuren en OSM. «No veo X» mantiene la negación de visibilidad desde el punto de vista, sin afirmar inexistencia. «Parece un monumento» conserva incertidumbre. [Implementación F5.2](../src/tfg_phase0/f5_text_transform.py) · [Contrato de construcción](../results/generated/dialogue-v3-en-cartographic-preparation-v1/query-construction-contract.json) · [Pruebas F5](../tests/test_phase5_text_transform.py).

$$
D_i = D_0 \oplus B_1 \oplus \cdots \oplus B_i.
$$

$D_0$ es la base inglesa revisada del original español inmutable. $B_j$ contiene las observaciones nuevas revisadas del turno literal $j$. El operador $\oplus$ concatena en orden las unidades activas con un espacio. Una corrección explícita cita IDs previos en `replaces`; la composición elimina del texto activo las unidades sustituidas y el historial las conserva. Cada aceptación liga fuentes, prompt, revisión y resultado por hash. En modo normal Qwen genera solo el bloque nuevo; para recuperar H33 se selló una única llamada que pide base y Q1 como dos bloques separados. Batch comparte la misma base y puede interpretar los turnos pendientes en una sola llamada estructurada. CT2L tokeniza y codifica de nuevo todo $D_i$. Los embeddings de bloques no se concatenan. [`cartographic_request`, `cartographic_proposal`, `accept` y `audit_clip`](../src/tfg_phase0/dialogue_text_blocks.py) · [Contrato y operación supervisada](../src/tfg_phase0/qwen_cartographic_blocks.py).

| H33 | Entrada real o prevista / máximo nuevo Qwen | Texto visible retokenizado Qwen / CLIP incl. especiales | Resultado |
|---|---:|---:|---|
| V1, reescritura concisa | 430 reales / 256 | 94 / 99 | Omitió amplitud y pavimento de la plaza, proximidad, columnas de la entrada y apariencia histórica del segundo edificio |
| V2, fidelidad frase a frase | 480 reales / 256 | 150 / 153 | Recuperó los rasgos anteriores y perdió el color claro de los ornamentos del edificio rojizo |
| Traducción administrativa por bloques | No aplica | CLIP 120 base, 35 Q1, 153 total | Cotejo literal completo. Rechazo para CT2L por falta de reformulación conforme a `en_cartographic` |
| Qwen nativo cartográfico por bloques | 666 comprobados en preflight / 384, dos intentos | Sin salida para medir | STOP de memoria en ambos casos |

El prompt v1 privilegiaba concisión; v2 pidió cobertura literal, relaciones, todos los turnos y eliminación solo de redundancias exactas. Las entradas v1/v2 entraron completas. El worker de entonces descartó los IDs de salida y motivo de parada, por lo que la retokenización no es un conteo real de generación. La ruta por bloques usa el mismo modelo local BF16, semilla 0, greedy y `enable_thinking=False`. La plantilla sin thinking se comprobó offline y la telemetría preparada captura tokens de entrada/salida, EOS, límite y TTFT cuando el worker completa. [Resultados v1/v2](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1-fidelidad-v2) · [Variante administrativa y rechazo](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#comprobación-de-variante-antes-de-ct2l-e1) · [Prueba conjunta, 25 tests](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#contrato-cartográfico-compartido-para-los-bloques).

El límite efectivo CLIP es **300 posiciones**, incluidos inicio y fin. Se mide el texto final con `truncate=False`; la ruta de bloques bloquea presupuestos mayores y registra el conteo de cada bloque y conjunto. Los conteos aislados duplican los especiales y no sustituyen el conteo conjunto. H33 no acredita una salida nativa cartográfica completa. La estabilidad histórica de Qwen textual en F5.2b (82,04 y 89,28 s de carga GPU y media de 1,27 s por variante) y MVP se midió con sus respectivas entradas y guardas. DQ38 paró en GPU por PSI global durante carga; la adopción de CPU aisló esa fase de CUDA y permitió sesiones supervisadas previas. [Auditoría CLIP y estado](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#actualización-acumulativa-por-bloques) · [Histórico GPU de Qwen](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md).

## 12. Optimización de CrossText2Loc

El cargador histórico abre CLIP TorchScript en CPU, construye e instala pesos iniciales, convierte a FP32 en la ruta CPU, amplía la posición textual y crea la máscara, deserializa el checkpoint completo CT2L y copia encima sus parámetros. Después transfiere a CUDA y valida galería y embeddings. La instrumentación de E2 situó las paradas durante inicialización de `clip.load`. La evidencia no identifica qué operación interna creó la presión. `_load_checkpoint_direct` evita esa carga redundante. Construye la arquitectura CLIP en `meta`, abre el checkpoint completo con `torch.load(..., weights_only=True, mmap=True)`, valida claves, formas y dtype, instala 446 tensores FP32 con `load_state_dict(strict=True, assign=True)` y verifica ausencia de parámetros meta. Reconstruye máscara causal fuera del estado, transfiere a CUDA y abre la galería. La posición de texto es 300 × 768 en el checkpoint fijado `d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d`. La variante alternativa permanece explícita en los launchers. [Diagnóstico y código de carga](DQ_E2_FUNCTIONAL_VALIDATION.md#carga-directa-del-checkpoint-ct2l) · [Runtime directo](../.runtime/dq-flex-batch-development/source-ct2l-blocks/src/tfg_phase0/crosstext2loc_runtime.py).

| Medición | E1 histórico, legacy | Validación E1, directo | E2, directo | E3, directo |
|---|---:|---:|---:|---:|
| Pared, s | 26,460 | 32,666 | 31,579 | 31,598 |
| Recuperación, ms | 281,355 | 309,3 | 265,787 | 261,838 |
| RSS observado, GiB | 4,63 | 2,31 | 2,31 | 2,31 |
| Cgroup, GiB | 4,51, lectura de peak | 2,03, muestra de current | 2,01, muestra | 2,03, muestra |
| Transferencia e inicialización, s | ND | 9,849 | 8,925 | 8,915 |
| Apertura mmap / asignación, ms | No aplica | 18,6 / 24,3 | 18,3 / 23,5 | 17,6 / 24,0 |

En la validación aislada se obtuvieron los **253 cosenos y posiciones idénticos** a E1 histórico, error máximo y medio cero frente a tolerancia 5 × 10⁻⁶. Los Top-1/10/20 coincidieron. Se cotejan cantidad, universo de IDs y cosenos finitos, además de orden y condición de empates. El embedding completo histórico no se guardó. Se conservaron normalización L2, galería e IDs y cálculo exhaustivo. `exhaustive_rank` ordena primero por puntuación descendente y después por ID estable ascendente. La reducción de RSS observado se midió junto a una pared mayor en esa comparación. Las métricas de cgroup tienen métodos distintos y la transferencia incluye materialización de páginas mmap. Estos resultados no se generalizan a otros prompts o stacks. La posible residencia de CT2L ahorraría recargas y reuso de galería, a costa de mantener DRAM durante las otras etapas; sigue pendiente de validación. [Validación y tolerancia](DQ_E2_FUNCTIONAL_VALIDATION.md#validación-gb10-superada-y-plan-e2-con-carga-directa) · [E2](DQ_E2_RANKING_AND_Q3.md#ejecución-y-mejora-de-carga) · [E3 y límites](DQ_E3_FUNCTIONAL_CLOSURE.md) · [Orden exhaustivo](../src/tfg_phase0/f4_retrieval.py).

## 13. Guardas y telemetría

PSI estima tiempo de espera por presión. `some` contabiliza intervalos con alguna tarea esperando y `full` intervalos en que esperan todas las tareas no ociosas del ámbito. Los contadores en microsegundos se solapan. `avg10` es una media suavizada y puede mostrar 0,00 % en un pulso breve. Para una ventana con tiempos en las mismas unidades, la proporción de espera es $\Delta \mathrm{PSI}/\Delta t$. El reclaim directo es reclamación realizada en el camino de asignación y sus contadores de páginas escaneadas y recuperadas se conservan por separado. Host y cgroup delimitan ámbitos de contabilidad, con atribución global limitada. Cero swap I/O significa deltas cero de páginas leídas/escritas y difiere de una ocupación alta. OOM es un evento comprobado del kernel o del contenedor. `STOPPED_MEMORY` es una decisión preventiva de la guarda y puede ocurrir sin OOM. [PSI Linux](https://docs.kernel.org/accounting/psi.html) · [Cgroups v2](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files).

RSS es memoria residente del proceso y puede abarcar páginas compartidas. `memory.current` contabiliza cargos del cgroup y `memory.peak` su máximo cuando está disponible. `memory.high` marca presión y throttling del controlador al cruzar un límite blando; `memory.max` pone el límite duro del cgroup. `memory.events` y `memory.events.local` separan agregado y local. CUDA allocated mide tensores atribuidos al asignador de PyTorch en uso, reserved incluye bloques retenidos por él y excede normalmente allocated. Ninguna de las dos cifras mide todas las asignaciones del sistema; NVML mostró N/A para campos de framebuffer de esta GB10. [Telemetría y atribución](DQ_Q1_GB10_TECHNICAL_CLOSURE.md).

| Política | Evidencia y regla | Cierre |
|---|---|---|
| DQ56, visual | Vigila host y cgroup con aviso global aislado y confirmación limpia en la siguiente muestra, hasta 3 s. DQ56 CPU maneja micro-PSI global no corroborado con presupuesto de 100 µs en 10 s. Presión corroborada, swap/OOM, pérdida de custodia o caducidad del aviso son críticos. | El supervisor confirma retirada efectiva del cgroup. Un cgroup vacío todavía presente puede impedir release y requerir reconciliación. [DQ56](DQ_Q2_PSI_RECOVERY.md) |
| CT2L | Una excepción de reclaim por operación, con ≥60 GiB, ≤8 MiB global y ≤2 MiB local, intervalo ≤2 s, PSI local acotado y siguiente muestra viva limpia. Límite o evento crítico disparan STOP. | La ausencia de confirmación con cgroup retirado no se interpreta como estabilidad. [CT2L](DQ_E2_FUNCTIONAL_VALIDATION.md#política-acotada-de-reclaim-para-ct2l) |
| Qwen B | MemAvailable ≥40 GiB, RSS ≤32 GiB, PSI avg10 y reciente por debajo de 0,10 %, identidad y cgroup válidos. STOP ante swap/OOM o reclaim directo local positivo. El segundo incremento de reclaim directo global dentro de 10 s detiene. | Los recibos distinguen parada, cierre del proceso, limpieza y liberación del lease. [Código Qwen](../.runtime/dq-flex-batch-development/source-qwen-cartographic-blocks/scripts/dq_pilot37_memory_policy.py) |

| H33 Qwen por bloques | RAM preflight / STOP | Reclaim en muestra decisiva | RSS / current local | Estado |
|---|---|---|---|---|
| Inicial | 86,618 / 85,925 GiB | Segundo episodio global a 3,503 s del primero; 9.540 scan / 9.535 steal en el intervalo, cero directo local | 10,040 GiB / 873.050.112 B | STOP, 69,799 s total supervisado |
| Reemisión | 86,507 / 85,982 GiB | 19.077 / 19.035 páginas globales, 598 / 598 locales | 5,575 GiB / 813.551.616 B | STOP, 50,735 s total supervisado |

En la reemisión `getconf PAGESIZE` confirmó páginas de 4.096 B, de modo que las 598 páginas escaneadas y las 598 recuperadas corresponden a 2.449.408 B, **2,336 MiB por contador**. No se suman los contadores. Ocupación swap local, swap I/O y OOM estuvieron en cero, con avg10 global y local 0,00 % y movimientos acumulativos de PSI. `memory.max=max` y no se capturó `memory.high`; los eventos locales quedaron en cero. Ambos logs mostraron barra 399/399, sin confirmación del retorno de `from_pretrained` ni marcas de prefill, primer token o decodificación. Los incrementos globales no se atribuyen a Qwen y el descenso de caché local no identifica archivo ni causa. Los intervalos decisivos habrían superado los topes globales de CT2L, y el segundo también el local. El replay sintético de intervalos no sustituye una traza completa. No se aprobó modificar umbrales. [Diagnóstico comparativo y alternativas](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#diagnóstico-localizado-y-decisión-de-ejecución).

El parche autorizado se aplicó en `source-qwen-cartographic-blocks-traced`. Persiste preparación, entrada/salida de `from_pretrained`, llamada a generación, prefill, primer token, primer forward de decodificación, fin de generación y retirada de referencias. Cada marcador es atómico, ligado a operación y reloj monotónico, y registra uso, pico, límites, PSI, `memory.stat`, swap y eventos/OOM. Si el proceso se interrumpe quedan los archivos completos previos. El release efectivo sigue probándose por postflight. Tres pruebas simuladas consolidaron 11 marcas en el recorrido completo, 10 en EOS inicial y 6 al interrumpir antes del primer token. Las lecturas en el contenedor supervisado siguen pendientes de una operación funcional futura. [Parche](../scripts/dialogue_cartographic_qwen_phase_trace.proposed.patch) · [Recibo de aplicación](../.runtime/dq-flex-batch-development/qwen-phase-trace-application.json).


La separación de la ejecución del encoder visual y del primer forward
textual de DQ-Pilot queda pendiente como mejora futura de instrumentación.

### Verificación SHA-256 de Qwen3-8B con retención reducida

El 27 de noviembre de 2026 se compararon el lector convencional y el lector
`RWF_DONTCACHE` reutilizado de DQ-Pilot. El lector optimizado se ejecutó primero.
Ambos partieron de 3.890.267 de 3.999.397 páginas residentes, con el mismo
recuento inicial en cada uno de los cinco shards. Los SHA-256 de los 14
archivos y del manifiesto coincidieron. Cada lector verificó 16.397.459.696 B.

| Medida | Convencional | `RWF_DONTCACHE`, búfer de 1 MiB |
| --- | ---: | ---: |
| Tiempo | 7,96 s | 7,89 s |
| Pico registrado del cgroup | 459,8 MiB | 30,5 MiB |
| Caché del cgroup al terminar | 426,8 MiB | 72 KiB |
| Páginas de shards residentes al terminar | 3.999.397 | 3.890.267 |

Ambas lecturas completaron con deltas cero de PSI global y local, reclaim
directo, swap y eventos de límite u OOM. El postflight acreditó salida 0,
cgroup retirado y liberación de StageLease. El resultado mide la retención
de caché durante SHA-256. El efecto sobre prefill requiere una ejecución
separada con la instrumentación de Qwen y las guardas vigentes.
[Expediente de la comparación](../.runtime/mvp-general-development/qwen-checkpoint-verification/a06d3943-6466-4892-8112-fd5b562ba9fb/terminal.json).

### Ensayo de paralelismo CPU en Qwen E0 de H26

La verificación SHA-256 con `RWF_DONTCACHE` redujo el pico de cgroup de
459,8 a 30,5 MiB en la comparación controlada. En el siguiente H26, los
3.999.397 folios de los shards estaban residentes al terminar la carga,
pero Qwen se detuvo por PSI durante el primer forward. Los registros
mostraron PyTorch 20 hilos intra-op y 20 inter-op y 60 hilos del proceso.
La actividad simultánea y el origen del reclaim global quedaron sin
atribuir. Los controles satisfactorios archivados carecen de una medida
homóloga de actividad por hilo durante prefill.

El candidato se limita a Qwen E0 de H26. Fija 8 hilos intra-op y 1
inter-op antes de cargar el modelo, con OpenMP limitado a 8 en el
entorno privado del worker. En una prueba sin pesos de la imagen sellada,
ATen usó OpenMP, la configuración de compilación identificó NVPL como
BLAS, la afinidad efectiva fue 0–19 y `cpu.max` fue `max 100000`. Ocho
hilos reducen el paralelismo frente a veinte, con un posible coste en
latencia de prefill y generación. El ensayo mantiene la imagen, BF16,
checkpoint, entrada, prompt, límites y umbrales.

La sonda auxiliar toma PSS, I/O, fallos de página y variaciones de CPU
por hilo durante prefill, con marcas monotónicas enlazadas a la muestra
de la guarda. Un resultado tardío se registra como pendiente y la decisión
de seguridad conserva su curso. La comparación de latencia y la
finalización de E0 quedan pendientes de la autorización específica.

### Bloqueo recurrente en la PGX compartida

Revisión del 27 de noviembre de 2026. La comparación corresponde a los
puertos efectivos de 18088 y al precursor del VLM. El VLM final sobre
Top-50 sigue en preparación y su política de ejecución no está sellada.

| Ruta | RAM, PSI y cgroup | Swap, reclaim, eventos y confirmación |
|---|---|---|
| Qwen3-8B CPU | RAM disponible ≥40 GiB y RSS ≤32 GiB. Sin límite duro propio de 32 GiB en el Docker observado (`memory.max=max`). Preflight general de cinco muestras cada 2 s y política A de tres cada 1 s. PSI global y local avg10 y PSI reciente <0,10 % en política B, con ventana de hasta 10 s. Sondeo vivo con pausa de hasta 0,5 s. | Cualquier aumento global de swap I/O u OOM detiene. También detienen swap local ocupado o activo, reclaim directo local y los eventos `oom` o `oom_kill`. Un pulso de reclaim directo global abre vigilancia de 10 s si el cgroup vivo aporta referencia y pasan las demás comprobaciones. Un segundo pulso en esa ventana detiene. |
| CrossText2Loc supervisado | RAM ≥40 GiB, PSI global y local avg10 <0,10 % y delta local ≤50 ms por intervalo. Preflight de cinco muestras cada 2 s. Pausa de 1 s en ejecución e intervalo válido ≤2 s. El lanzador no fija `memory.max` propio. | STOP por swap/OOM global, swap local ocupado, Docker OOM o eventos `high/max/oom/oom_kill/oom_group_kill`. Un aviso de reclaim por operación, con RAM ≥60 GiB, techo de 8 MiB global/2 MiB local y confirmación viva posterior limpia. Recurrencia, exceso o falta de confirmación detienen. |
| DQ-Pilot CPU | RAM ≥60 GiB en preflight y ≥40 GiB en monitor vivo. Cgroup `MemoryMax=32 GiB`. PSI global/local avg10 <0,10 %. Preflight de cinco muestras cada 2 s y pausa de 1 s en el monitor. | STOP con delta de swap/OOM global, PSI acumulado, reclaim directo o eventos positivos del cgroup, y PSI global acompañado de reclaim directo. El perfil lee ocupación local de swap como telemetría. Un aviso global aislado se confirma en la muestra siguiente dentro de 3 s. Para PSI aislado, el aviso está acotado a 2 ms y 0,20 % del intervalo, y la excepción CPU de micro-PSI tiene un presupuesto acumulado de 100 µs en 10 s. |
| Qwen3-VL-8B precursor | El worker visual aislado usa `stable-swap` antes de arrancar. Cinco muestras cada 2 s, RAM ≥40 GiB, variación ≤1 GiB, PSI some/full global avg10 <0,10 %, CUDA ajena ausente y Ollama vacío. | Delta cero de swap I/O, reclaim directo, OOM y fallos de página mayores. `stable-swap-v2` existe y conserva major faults como diagnóstico, con el resto de bloqueos intactos. El precursor tiene timeout y registra liberación. Carece de monitor continuo equivalente de PSI local, eventos de cgroup y OOM con umbrales sellados para el VLM final. |

Los cuatro episodios corresponden a señales distintas. DQ-Pilot paró
ante PSI local de 5.891 µs, acompañado de reclaim directo global. Otro
DQ-Pilot paró ante `pswpin +2`. El preflight inicial de H26 solo conservó
«PSI excedido» y el valor exacto queda indeterminado. El Qwen E0 de H26
paró durante prefill por `pswpout +15` páginas globales (60 KiB), con
swap local cero, PSI avg10 0,00 % y alrededor de 8 ms de PSI
acumulado. La muestra registró 74.714 páginas escaneadas y 74.556
recuperadas por reclaim directo global, unos 292 MiB por contador sin
sumarlos. El cgroup medía 867,75 MiB y el RSS 944,29 MiB. Las paradas
con worker no registraron OOM ni timeout. La atribución de los
contadores globales queda indeterminada. La evidencia de presión
local indica espera dentro del cgroup y deja abierta su causa. No
se demostró agotamiento de memoria del worker.

Las guardas actuaron conforme a su configuración. El margen de RAM,
un preflight conforme y PSI avg10 bajo pueden coexistir con pulsos
posteriores. La tolerancia a reclaim y micro-PSI de las rutas actuales
no concede tolerancia a swap global. El último evento de Qwen incluye
reclaim material y coincidencia de PSI, por lo que queda fuera de
una excepción para señales leves y aisladas. Estos bloqueos recientes
ocurrieron con abstención automática desactivada.

DialogueVPR dispone de implementación funcional y de una sesión
histórica de tres rondas con intervenciones. Sigue pendiente una
validación real de incorporación autónoma de una respuesta humana
libre. La recomendación operativa es coordinar una única reserva
exclusiva de 20 minutos con el administrador, siguiendo el precedente
de H26. Dentro de la reserva, observar una ventana de 60 segundos sin
modelos, comprobar los deltas pertinentes y aplicar el preflight vivo
actual. La observación añade evidencia de estabilidad y el preflight
conserva su autoridad. Una ventana desfavorable se cierra sin preparar
otra operación. Un lanzamiento posterior requiere autorización
específica. StageLease evita solapamientos del proyecto y el postflight
debe acreditar liberación. La reserva reduce la interferencia y no
garantiza ausencia de actividad del kernel.

Solo si la alternativa operativa resulta inviable se propone evaluar,
con autorización, una política en sombra sobre trazas existentes.
Conservar STOP inmediato ante OOM, eventos de límite, señales locales
corroboradas, RAM insuficiente, PSI sostenido, swap de salida acompañado
de reclaim material y observación inválida. Probar avisos y confirmación
acotada únicamente ante señales aisladas de baja magnitud, con identidad
local acreditada y muestra posterior limpia. Usar los mecanismos
existentes de CT2L y DQ56 como comparadores. El episodio de dos páginas
no fija un umbral. Una excepción futura debe justificar su presupuesto,
detectar recurrencia y presión sostenida, y mantener la protección de
otros usuarios. No se aprobó ningún cambio operativo.

[Política B de Qwen](../.runtime/mvp-general-development/native/scripts/dq_pilot37_memory_policy.py) ·
[Supervisor CT2L](../.runtime/mvp-general-development/native/research/dq_supervised_ct2l.py) ·
[MemoryGuard DQ56](../.runtime/mvp-general-development/native/research/dq_pilot56_host.py) ·
[Preflight del precursor VLM](../scripts/run_dialogue_v3_visual_worker_smoke.py) ·
[Reserva histórica H26](H26_PGX_EXECUTION_WINDOW.md) ·
[Incidentes recientes](EXPERIMENTS.md#2026-11-27--revisión-del-bloqueo-recurrente-de-recursos).

## 14. Piloto integrado E0–E3

Sesión histórica distinta de H33. Conservó 253 celdas por ranking y reserva Top-20. Q1 preguntó por la arquitectura del lado derecho de la calle. La respuesta humana fue «No puedo identificar el estilo arquitectónico. A la derecha veo una fachada de piedra con soportales». Q2 original trató el pavimento y fue recuperada de la salida rechazada por formato, con procedencia literal y aceptación específica. Su respuesta asistida fue «No puedo identificar con seguridad el material del pavimento de la plaza». Q3 preguntó por tipos de ventanas «en las construcciones de la imagen» y el host rechazó esa referencia. Se introdujo la reformulación administrativa «¿Cómo son las ventanas de los edificios que ves?» y la respuesta asistida «No puedo describir con seguridad las características de las ventanas de los edificios». Q2 y Q3 tienen `human_attested=false`; no había imagen original vinculada para esas respuestas. El historial y sus tipos se conservaron. [Q1 y primera respuesta](DQ_CPU_RESIDENT.md) · [Linaje privado de Q1](../.runtime/dq-integrated-e0/qwen-e1-d089b287-packet/q1-to-e1-lineage.json) · [Q2 y procedencia asistida](DQ_E2_FUNCTIONAL_VALIDATION.md#aprobación-procedencia-y-formulario) · [Q3 y reformulación](DQ_E2_RANKING_AND_Q3.md#q3-reformulada-y-qwen-e3-pendiente).

| Ronda | Coseno Top-1 | Qwen carga / generación, s | CT2L recuperación / pared | DQ-Pilot siguiente, s / tokens / TTFT s |
|---|---:|---:|---|---|
| E0 | 0,280372 | 0,339 / 31,956 | 285,195 ms / 26,454 s | Q1 · 502,862 / 438 / 150,801 |
| E1 | 0,275692 | 0,359 / 48,132 | 281,355 ms / 26,460 s | Q2 · 503,396 / 455 / 128,214 |
| E2 | 0,280604 | 0,360 / 52,412 | 265,787 ms / 31,579 s | Q3 · 452,373 / 431 / 111,940 |
| E3 | 0,280390 | 0,366 / 61,104 | 261,838 ms / 31,598 s | — |

| Par | Jaccard@10 | Comunes Top-10 / Top-20 | Distancia entre centros Top-1 | Suben / bajan / iguales |
|---|---:|---:|---:|---:|
| E0–E1 | 0,3333 | 5 / 12 | 354,13 m | 128 / 116 / 9 |
| E0–E2 | 0,2500 | 4 / 13 | 498,92 m | 120 / 121 / 12 |
| E0–E3 | 0,3333 | 5 / 13 | 354,13 m | 119 / 127 / 7 |
| E1–E2 | 0,3333 | 5 / 16 | 569,71 m | 113 / 127 / 13 |
| E1–E3 | 0,5385 | 7 / 16 | 0,00 m | 112 / 130 / 11 |
| E2–E3 | 0,6667 | 8 / 19 | 569,71 m | 118 / 118 / 17 |

El JSON archivado conserva las puntuaciones por celda, posiciones, distancias y cambios completos. Jaccard mide solape y el desplazamiento compara centros de candidatos, sin error geográfico. El final fue `COMPLETED / max_questions_reached_after_e3`, con cgroup retirado y StageLease liberado. Firefox verificó la vista 2D con los cuatro rankings, tres preguntas y respuestas y avisos de procedencia; WebGL2 no se verificó en esa prueba. El trabajo fue secuencial y los subtotales de 1.458,631 s de DQ-Pilot, 193,603 s de Qwen y 116,091 s de pared CT2L excluyen esperas de usuario, intentos fallidos y comprobaciones aisladas. Las intervenciones y la falta de GT limitan el resultado a validación funcional. [Ranking, recibos y Firefox](DQ_E3_FUNCTIONAL_CLOSURE.md) · [Datos comparativos privados](../.runtime/dq-integrated-e0/ct2l-e3-direct-loader-packet/comparison-e0-e1-e2-e3.json).

## 15. Validación H33

En la selección development H29 tenía 9/10 celdas con JPEG elegible, H31 6/10 y H33 10/10. El E0 archivado usa la descripción original en español y una búsqueda de 253 celdas. Flexible y Batch vinculan ese E0, descripción, Top-N y los diez JPEG en el mismo orden. Los preflights de ambos brazos pasaron. Se mantuvo separado el medio del testigo. El diseño cuenta con un testigo único, Flexible antes de Batch y pausa si se completa el par. Aprendizaje y orden serían factores de confusión. [Selección, testigo y sellos](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md) · [Identidad pareada](../.runtime/dq-flex-batch-development/pair.json).

Flexible produjo en E0 una Q1 válida sobre cómo se diferencian los edificios alrededor de la plaza, con una carga y generación CPU, diez JPEG y 2.800 tokens visuales. Terminal `SUCCEEDED`, 150 tokens de salida, `question_block_closed`, carga 3,37 s, TTFT 80,78 s y generación 195,95 s. El testigo entregó una respuesta literal atestada con proximidad entre edificios, apariencia de monumento y columnas de entrada. Los v1/v2 tuvieron omisiones, la recuperación administrativa falló el control de variante y los dos intentos nativos fueron detenidos. CT2L E1 nunca consumió el texto, así que Q2/Q3 y todo Batch quedan pendientes. La comparación E0 español frente a un eventual E1 inglés mezclaría nueva evidencia y cambio lingüístico. El control científico futuro requiere una base equivalente y resultados congelados antes de consultar referencias. [Recibo Q1](../.runtime/dq-flex-batch-development/flexible/analysis.initial.json) · [Respuesta atestada](../.runtime/dq-flex-batch-development/flexible/turn-1/receipt.json) · [Estado y limitaciones](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#cierre-provisional-e-inventario-de-integración).

## 16. Matriz de estado e integración

**Configuración preferente.** Flexible adaptativo, máximo de tres rondas, una principal y hasta dos aclaraciones. Checkpoint DQ-Pilot oficial basado en Qwen2.5-VL-7B, CPU BF16/SDPA, preguntas en español, parada por cierre y validador espacial. Perfil B con Top-10, JPEG Mapillary individual por candidato y lado máximo 560 px. Qwen3-8B textual por bloques en `en_cartographic`, base común y literales inmutables. CT2L CUDA FP32 `direct_mmap`, texto acumulado completo y máximo de 300 posiciones CLIP. Se conserva Batch como alternativa implementada.

| Capacidad | Tipo de validación | Estado y límite |
|---|---|---|
| DQ-Pilot CPU y B H33 | Inferencia real | Q1 técnicamente admitida y respuesta humana. Calidad discriminativa pendiente |
| Perfiles A, B, C y C2 | Inferencia real terminada o parcial | A/B produjeron pregunta. C/C2 interrumpidos; mosaicos D/E solo processor offline |
| GPU DQ-Pilot | Real histórica y sintética, e intentos parciales | H27 en condiciones anteriores y G0 acreditan sus modalidades. Carga supervisada posterior bloqueada |
| Qwen3-8B CPU y GPU | Inferencia real en protocolos previos | V1/v2 con rechazo semántico H33. Ruta GPU actual pendiente de validación bajo guardas |
| Bloques nativos cartográficos y recuperación conjunta | Implementación y pruebas offline | Propuestas, correctivos y auditoría listos. H33 nativo bloqueado |
| Batch visual y textual | Implementación, processor offline y simulación | Falta ejecución real pareada |
| CT2L directo, rankings y reserva | Inferencia real y pruebas offline | Igualdad de ranking en una consulta y uso E2/E3. H33 con bloques sigue sin recuperación |
| Telemetría incremental Qwen | Aplicada a runtime aislado, validada con dobles | Falta comprobación en operación supervisada |
| FastAPI, SSE y MapLibre conversacional | Validación funcional en expediente experimental | Integración en el MVP principal pendiente y vista testigo por conectar |
| OSM geométrico y reranker final | Trabajo futuro de integración | El flujo final todavía queda pendiente |

**Plan mínimo.**

1. Reusar el servicio experimental de sesión detrás de la API principal. Persistir literales, propuestas, revisiones, base común, entradas validadas, transiciones E0–E3 y terminales con ids y hashes, idempotencia y reconexión. Conservar vista y almacenamiento privados de candidatos.
2. Conectar supervisor y workers en secuencia. `audit_clip` habilita CT2L sobre el texto completo. El terminal autorizado actualiza ranking y reserva. Su Top-10 alimenta el selector B, sellado y pregunta siguiente. Acreditar release antes de pasar a otro modelo.
3. Conectar MapLibre a SSE y REST. Mostrar progreso, estado, pregunta activa y formulario de respuesta. Ocultar rankings y fotografías candidatas al testigo. Reservar historial de recuperación y controles privados al operador.
4. Verificar contrato con terminales archivados y dobles para éxito, rechazo semántico, interrupción, idempotencia, desconexión y cierre. Después solicitar una validación funcional real con alcance separado. [Contrato de integración](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#cierre-provisional-e-inventario-de-integración) · [MVP actual](MVP.md).

## 17. Evaluación y trabajo futuro

La evidencia funcional mide integridad de transiciones, salida válida, rotación de candidatos y latencias supervisadas. Una evaluación científica requiere cohorte independiente autorizada, comparación con E0 común, congelación de políticas y rankings antes de usar GT, respuestas de procedencia comparable, control de orden y revisión ciega. Reportar cobertura, pérdidas por falta de fotos, tasas de rechazo y STOP, tiempos de usuario y trabajador por separado, y no equiparar series parciales a tiempos terminales. Para ranking, reportar Recall@k/GeoRecall conforme al protocolo, distancia a referencia si existe y cambios de top con Jaccard. Sus métricas no se sustituyen con desplazamiento entre candidatos. [Cohorte y protocolo](DIALOGUE_DEVELOPMENT_COHORT.md) · [Roadmap de evaluación](TFG_COMPLETION_ROADMAP.md).

Quedan pendientes recuperación GPU de Qwen textual con guardas equivalentes, pruebas de residencia segura y reutilización de galería y embeddings, caché de representaciones visuales, separación experimental de encoder visual y prefill, calibración en modo sombra, evaluación del gate fotográfico, cierre H33, comparación Flexible–Batch y evaluación científica. El verificador geométrico OSM debe revisar relaciones/claims respaldados y registrar ambigüedad. El reranker Qwen3-VL-8B final debe trabajar sobre la última reserva dinámica Top-50 y conservar el ranking de origen, la evidencia visual y las abstenciones. Los experimentos de percepción visual históricos son antecedentes para esos pasos, no la implementación final del reranker. [Optimización prevista](DIALOGUEVPR_OPTIMIZATION_PLAN.md#diseño-de-optimización-tras-el-primer-cierre-e0e3) · [Preparación OSM y VLM](TFG_COMPLETION_ROADMAP.md).

## 18. Inventario de evidencias y reproducción

| Evidencia | Dónde consultar | Qué reconstruye |
|---|---|---|
| Diseño, históricos y fuentes bibliográficas | [Catálogo de expedientes](DIALOGUEVPR_EVIDENCE_CATALOG.md), [roadmap](TFG_COMPLETION_ROADMAP.md), [experimentos](EXPERIMENTS.md), [decisiones](DECISIONS.md) | Hipótesis, orden de pruebas, versiones, preparación, decisiones y resultados descartados |
| Evidencia visual y selección | [Cierre multivisual](DQ_MULTIVISUAL_CIERRE.md), [diagnóstico H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md), [selector](../.runtime/dq-flex-batch-development/select-e0.py) | Elegibilidad, manifestación de orden, preprocessor, foto original, límites, panel y revisión |
| Ejecución GPU DQ | [G0/G1](DQ_GB10_QUALIFICATION_E1.md), [v2/v3](DQ_G1_PINNED_DIAGNOSIS.md), [Q1 integrada](DQ_Q1_GB10_TECHNICAL_CLOSURE.md) | UUID, hashes, shards y trazas de H2D, fases, monitores, límite y release |
| Carga y recuperación CT2L | [E2 funcional](DQ_E2_FUNCTIONAL_VALIDATION.md), [E2 con carga directa](DQ_E2_RANKING_AND_Q3.md), [E3](DQ_E3_FUNCTIONAL_CLOSURE.md) | Resultados completos, equivalencia aislada, ranking Top-N, memoria, latencias, navegador |
| H33 por bloques y memoria | [Expediente](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md), [STOP inicial](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen/execution-review.json), [STOP reemisión](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/execution-review.json), [diagnóstico](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/localized-diagnosis.json) | Semántica, prompts y estilos, archivo de literales y propuesta, tokenización, cgroups, fase ausente y release |
| Pruebas por contrato | [Tests por bloques](../tests/test_dialogue_text_blocks.py), [F5](../tests/test_phase5_text_transform.py), [integración cartográfica](../tests/test_dialogue_en_cartographic_integration.py), [simulación Batch](../.runtime/dq-flex-batch-development/offline.receipt.json), [telemetría](../.runtime/dq-flex-batch-development/qwen-phase-trace-application.json) | Pruebas ya ejecutadas, cobertura y límites de validación |
| Memoria | [Síntesis académica](DIALOGUEVPR_THESIS_SYNTHESIS.md), [bibliografía actual](../latex-memory/bibliografia.bib) | Afirmaciones admitidas, fórmulas, figuras TikZ y selección de tablas |

**Reproducción documental.** Partir del plan de la operación, comparar `expected` con request, activos e identidades, recalcular SHA-256 de ficheros y canónico según su helper, cotejar la autorización y leer preflight, journal, resultado nativo, decisión de host, terminal y recibo de liberación en ese orden. Un replay de terminales prueba la integración, y una simulación prueba condiciones controladas. Cada nuevo consumo de pesos requiere su propio permiso y entorno de datos. Los ficheros bajo `.runtime` y los expedientes del worktree operativo permanecen privados y pueden faltar en un clon limpio. Los documentos de resumen enlazan a sus rutas y huellas originales. Se preserva el acceso restringido a fotografías, candidatos, literales humanos y GT.

Esta actualización es documental. Se consultaron registros existentes y fuentes públicas de procedencia. No se ejecutaron inferencias, no se cargaron modelos y no se cambió el código operativo ni la memoria LaTeX.


## Apéndice de integración del MVP

El recorrido interactivo Flexible E0–E3 está disponible para validación
offline con dobles. La API, los contratos públicos, la reserva, la cartografía
local y las pruebas se detallan en [DialogueVPR en el MVP](MVP_DIALOGUEVPR.md).
El adaptador conserva el contrato de supervisión y la ingesta de fases de
Qwen. El ensamblaje de los puertos reales y la validación supervisada del
perfil optimizado siguen pendientes.

## Handoff de refinamiento y piloto autónomo

En cada turno, Qwen3-8B admite actualizaciones de la descripción por
unidades con procedencia literal. La admisión general acepta adiciones
y aplica el contrato de corrección cuando hay sustituciones. CT2L vuelve
a puntuar todo el catálogo con la consulta actualizada. K_dialogue = 10
fija el panel de preguntas y N = 50 la reserva dinámica. B_adaptive
selecciona fotografías independientes de hasta 560 px con el selector
espacial y registra celdas sin cobertura. K_output = 10 fija el tamaño
de la vista. Al ampliar la región cambia M. El handoff comprueba la
identidad F1/F4 y el ranking exhaustivo contra el catálogo y entrega
texto, turnos, rankings CT2L inicial y final, cosenos y procedencia.
[Proyección offline](../backend/atlas_api/dialogue_handoff.py).

El cierre funcional E0–E3 en el MVP ejercitó Flexible v4, B_adaptive,
FastAPI, SSE y MapLibre con admisión asistida y aprobación manual.
El 27 de noviembre, Q1 de la sesión autónoma quedó bloqueada antes
de reclamar StageLease por un proceso CUDA ajeno. El modo autónomo
aún requiere inferencia real para validar la decisión de preguntar o
abstenerse y, si hay pregunta, la admisión de una respuesta humana.
[Registro de evidencias](DIALOGUEVPR_EVIDENCE_CATALOG.md).

Al completar el piloto, añadir salida nativa, rama observada, tiempos,
tokens, memoria, postflight, estado SSE y evidencia de interacción humana
cuando corresponda.

## Qwen E0 CPU 8/1 y continuidad de H26

Qwen E0 completó 138 tokens por EOS a partir de 606 tokens de entrada.
Con BF16 en CPU, ocho hilos intra-op, un hilo inter-op y OpenMP limitado a
ocho, la carga duró 355 ms, el TTFT fue de 112,69 s y la generación completa
duró 153,12 s. La comprobación del checkpoint usó `RWF_DONTCACHE`.
Al primer token se observaron 15,09 GiB de RSS, 14,39 GiB de PSS de archivo
y 719 MiB de PSS anónima. Ocho hilos acumularon tiempo de CPU en los 89
intervalos comparables. Pasaron la admisión general, el presupuesto CLIP
con 125/300 posiciones ocupadas y el postflight. Estas observaciones
acreditan la ejecución de E0. La atribución causal y el coste del
prefill frente a otros perfiles quedan pendientes de la optimización.
[Registro experimental y recibos](EXPERIMENTS.md#2026-11-27--qwen-e0-de-h26-completado-con-cpu-81).

El perfil se conserva provisionalmente para el Qwen textual de esta única
sesión de H26. La selección del plan y la validación de terminal aceptan
8/1 para las futuras interpretaciones E1–E3 con Flexible v4 y admisión
general. Se reutilizan BF16, `RWF_DONTCACHE` y la instrumentación existente.
Las comprobaciones de compatibilidad fueron offline y las tres rondas
quedan pendientes de las respuestas humanas correspondientes.
[Parche del runtime nativo](../scripts/dialogue_h26_qwen_8x1.patch).

La reanudación manual de CrossText2Loc E0 usa un recibo local ligado al
hash de la sesión detenida y al UUID del intento fallido. Verifica los
expedientes de Qwen, la admisión, el recibo CLIP, la ausencia de workers
residuales y StageLease. El intento anterior queda en el historial de
reanudaciones. El nuevo UUID se guarda con una única preparación y su
propia solicitud de autorización ligada a los hashes de operación, plan
y preflight. El muestreo vigente conserva sus criterios y umbrales.
Cuando falla, el expediente registra el criterio, el valor, el umbral,
la muestra disponible y la hora UTC. El port conserva las muestras
obtenidas antes de una interrupción de la sonda.
[Instrumentación del runtime](../scripts/dialogue_ct2l_preflight_evidence.patch) ·
[Resultado del preflight](EXPERIMENTS.md#2026-11-28--preflight-de-reanudación-manual-de-crosstext2loc-e0-en-h26).

## H26 en PGX compartida y parada de CrossText2Loc E0

La operación sellada de CT2L reutilizó la interpretación E0 y su auditoría
CLIP. El emisor delegado coteja la sesión activa, el componente y su
configuración, la solicitud y las huellas de operación, plan y preflight.
Emite el contrato existente con caducidad de tres minutos y un solo
lanzamiento. El supervisor conserva el preflight vivo, la reclamación
de StageLease, el armado del worker, MemoryGuard y el postflight.
[Emisor H26](../scripts/authorize_h26_functional.py).

El monitor CT2L admitió un pulso acotado de reclaim directo global de
53 páginas y recibió una muestra limpia. La política permite un solo
aviso por operación. Un segundo pulso de 238 páginas durante la
transferencia a GPU produjo `STOPPED_MEMORY`. El replay reprodujo
`reclaim_without_budget`. La telemetría local no observó reclaim, swap
ocupada ni OOM en esa muestra. La causa del reclaim global queda abierta.
El terminal acreditó la liberación con `policy_compliant=false` por la
interrupción durante la ejecución.

Chromium recuperó el estado detenido con MapLibre listo y verificó la
reproducción SSE desde la revisión 35. Esta comprobación cubre el camino
real de interrupción antes del ranking. La publicación de preguntas,
la entrada simulada, las recuperaciones E1–E3 y el handoff de esta
campaña siguen pendientes.
[Medidas y recibos](EXPERIMENTS.md#2026-11-28--crosstext2loc-e0-de-h26-detenido-por-memoryguard).

## Recuperación de CT2L E0 y nuevo límite operativo de Q1

CrossText2Loc mantuvo la implementación de `encode_text`, los pesos
FP32 y los embeddings cartográficos. El nuevo cargador aplica la
transferencia a la torre textual, conserva en CPU la torre visual
mapeada y usa el dtype de su convolución tal como requiere CLIP. La
fixture produjo embeddings, cosenos y posiciones idénticos. En la
ejecución de H26, los 495.286.272 B de parámetros textuales transferidos
permitieron publicar 253 cosenos y la reserva Top-50. El antecedente
satisfactorio de transferencia completa había registrado 9,849 s para
otra consulta. En la nueva operación se observaron 2,259 s. Las medidas
proceden de ejecuciones distintas en el host compartido.
[Validación histórica](DQ_E2_FUNCTIONAL_VALIDATION.md#validación-gb10-superada-y-plan-e2-con-carga-directa) ·
[Validación H26](EXPERIMENTS.md#2026-11-28--recuperación-de-h26-con-transferencia-textual).

DQ-Pilot se detuvo dos veces durante generación. La intervención
intermedia aplicó `PR_SET_THP_DISABLE` al proceso del worker de H26.
El preflight y la traza confirmaron el ajuste y las 45 muestras
registraron cero páginas enormes anónimas. Reapareció reclaim directo
local tras 31,486 s de generación. El ranking y el panel se conservaron
junto con los dos postflights. La persistencia y SSE se verificaron en
Chromium. La generación de preguntas, la admisión de respuestas y el
handoff permanecen pendientes para esta campaña.
[Expediente de Q1](EXPERIMENTS.md#parada-de-q1-con-thp-desactivado-en-el-worker).

## Localización de la tercera parada de Q1

Con 8/1 y OpenMP a ocho, los ganchos de una sola llamada de la torre
visual y del primer forward del decodificador separaron visión de
prefill. El streamer conserva la primera emisión de salida como marca
de primer token. La muestra externa de memoria se correlaciona por
reloj monotónico con esas fases. El muestreo ligero de hilos cada dos
segundos prescinde de `smaps_rollup` y se ejecuta fuera del bucle de
MemoryGuard. El resumen incorpora la liberación del postflight a
partir del recibo del supervisor.

Visión completó en 16,90 s. La guarda detuvo el prefill tras 48,40 s por
reclaim y PSI globales. En esa muestra los deltas locales fueron cero.
El origen de la presión global sigue indeterminado. Las nueve vistas
y el ranking E0 quedan disponibles. La campaña todavía requiere una
generación válida de Q1.
[Medidas, límites y trazas](EXPERIMENTS.md#dq-pilot-q1-de-h26-con-paralelismo-81).

## 19. Perfil secuencial en el runtime ordinario

El perfil `gb10_ats_sequential` se selecciona mediante
`ATLAS_DQ_PILOT_PROFILE` en el operador nativo. El instalador
`prepare_dq_gb10_sequential_runtime.sh` materializa un directorio nuevo a partir
del runtime DQ56 de fase. El servicio usa ese directorio como
`ATLAS_DIALOGUE_NATIVE_ROOT`. El endpoint `/api/v1/dialogue/settings`
identifica el perfil cargado en el catálogo ampliado. La huella de cada plan
vincula el worker, los validadores, los helpers ATS, el panel, el historial y
la configuración del checkpoint. Cada ejecución requiere la autorización
vigente de su plan y operación, con un lanzamiento y cero reintentos.
[Instalador](../scripts/prepare_dq_gb10_sequential_runtime.sh) ·
[Adaptador](../backend/atlas_api/dialogue_native.py).

La sesión conserva el ranking exhaustivo de 1.671 candidatos y la reserva
Top-50. El paquete nativo proyecta la lista completa y el prefijo de 20 sin
reordenar IDs. Las diez posiciones de `B_adaptive` mantienen la selección
Top-10 y la cobertura mínima de nueve fotos. El procesador aplica la
plantilla histórica a las imágenes y turnos literales y verifica orden,
longitud de entrada, cuadrículas `image_grid_thw` y forma de `pixel_values`.
El backend corta `pixel_values` por el producto de cada cuadrícula, ejecuta el
encoder por imagen y recompone la tupla de embeddings en el orden original.
El modelo integra la tupla en un único prefill y genera una sola vez. El
forward nativo conserva la máscara de atención, las posiciones multimodales
y mRoPE de la solicitud completa. El checkpoint original usa BF16 y SDPA.
La equivalencia de embeddings, posiciones, logits, KV y los primeros tokens
se acreditó en la sonda CPU histórica con pesos sintéticos.
[Backend](../scripts/dq_gb10_sequential_backend.py) ·
[Evidencia de equivalencia](EXPERIMENTS.md#2026-11-30--q1-gb10-con-codificación-visual-secuencial).

DQ56 arma el worker en su unidad tras StageLease y el preflight. El límite del
cgroup es 32 GiB y el tiempo supervisado máximo es 300 s. Las fases registran
RSS, PSS, memoria CUDA, cgroup, PSI y reclaim. El cierre requiere el terminal
nativo, el postflight y la retirada del cgroup. Antes de entregar una pregunta
por SSE, el validador coteja cierre, formato, contenido y linaje. La sesión
funcional de 1.671 candidatos llegó a Q1 y recibió `question:temporary`.
La sección 20 documenta el falso positivo del veto.
La única ejecución Q1 válida de referencia conserva el panel de nueve vistas,
los 438 tokens y la liberación confirmada. B-11 permanece abierto a la espera de
una sesión que complete diálogo, OSM, VLM y ranking.
[Medición ordinaria](EXPERIMENTS.md#2026-11-30--dq-pilot-secuencial-en-la-ruta-ordinaria).


## 20. Validación semántica de la señalización

La Q1 del ensayo ampliado pregunta por señales de tráfico. En el panel se
reconocen señales de entrada prohibida y de paso de peatones. El validador
Flexible aplicó el veto de objetos temporales a «peatones» sin considerar
el referente vial de la aclaración. Se conserva el terminal histórico de
rechazo. La reproducción de la salida archivada confirma el paso por el
validador corregido.

El instalador incorpora la corrección a una copia del runtime. El prompt
histórico, la tokenización de la solicitud, las fotografías, la atención y
la generación CUDA se conservan. La operación liga el nuevo código
Flexible a `flexible_contract`. Las referencias a peatones presentes,
vehículos, coordenadas e imágenes y las repeticiones comprobadas mantienen
su rechazo. La revisión de panel y la validación offline establecen la
corrección del caso. La nueva ejecución integral con Codex queda
pendiente de admisión del expediente, aislamiento y autorización.
[Diagnóstico y recibos](EXPERIMENTS.md#2026-11-30--falso-positivo-en-la-pregunta-de-señalización) ·
[Corrección](../scripts/dialogue_dq_fixed_pedestrian_signs.patch).

## 21. Transición del encoder al prefill en GB10

Comparación de los expedientes del 30 de noviembre. «Generó» indica
primer token y salida completa. La admisión de la pregunta se indica
por separado. Las posiciones textuales incluyen el formato del prompt.
Los tokens visuales se calculan como Σ(t·h·w/4) a partir de cada
`image_grid_thw`, con fusión espacial 2×2. Las dimensiones de los
JPEG ordinarios se cotejaron contra el hash de cada solicitud.

| Operación | MemAvailable preflight, mínimo / dispersión (GiB) | Fotos y tokens texto + visión | Carga / visión (s) | Prefill / TTFT (s) | Salida |
|---|---:|---|---:|---:|---|
| Q1 secuencial de nueve vistas | — | 9, 3.236 totales | — / 0,88 | 2,55 / 6,00 | 438 tokens, cierre de bloque |
| Q1 ordinaria, señalización | 86,869 / 0,062 | 10, 552 + 2.900 | 9,20 / 1,30 | 4,10 / 6,05 | 167 tokens, veto histórico `question:temporary` |
| Q1 ordinaria, piloto hasta E1 | 85,693 / 0,035 | 10, 501 + 2.840 | 9,46 / 1,50 | 4,31 / 6,46 | 148 tokens, pregunta admitida, respuesta y E1/CT2L completados |
| Q2 ordinaria, piloto hasta E1 | 84,382 / 0,243 | 10, 592 + 2.840 | 9,26 / 1,39 | 4,08 / 6,12 | 180 tokens, veto `question:redundant` |
| Q1 ordinaria, última detención | 88,731 / 0,068 | 10, 501 + 2.920 | 9,17 / 1,49 | Prefill iniciado / sin primer token | `STOPPED_MEMORY` |

Las cuatro operaciones ordinarias usaron JPEG de 560 px de ancho.
La última tuvo 9×420 px y 1×315 px de alto. Q1 y Q2 del piloto
anterior tuvieron 8×420 px y 2×315 px, y la prueba de señalización
9×420 px y 1×280 px. La última entrada aumentó 80 tokens visuales
respecto de Q1 de E1 con 501 posiciones textuales en ambas. Q2 y
la prueba de señalización completaron el prefill con más posiciones
totales, 3.432 y 3.452 frente a 3.421.
[Nueve fotos y equivalencia](EXPERIMENTS.md#2026-11-30--q1-gb10-con-codificación-visual-secuencial) ·
[Diez fotos, señalización](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/qualification-summary.json) ·
[Piloto hasta E1](../.runtime/mvp-general-development/dq-int-20261130/qualification-summary.json) ·
[Última detención](../.runtime/mvp-general-development/dq-full-20261130/qualification-summary.json).

| Operación | RSS / PSS / cgroup al entrar en prefill (MiB) | Cgroup `file` (MiB) | CUDA asignada / reservada tras encoder (MiB) | Pico CUDA asignada / reservada observado (MiB) | ΔPSI global / local en prefill hasta primer token o veto (µs) |
|---|---:|---:|---:|---:|---:|
| Q1 ordinaria, señalización | 3.426 / 3.255 / 1.684 | 48,5 | 109,1 / 142 | 745,4 / 1.030 | 0 / 0 |
| Q1 ordinaria, piloto hasta E1 | 3.426 / 3.254 / 1.717 | 77,4 | 106,0 / 140 | 723,1 / 1.004 | 0 / 0 |
| Q2 ordinaria, piloto hasta E1 | 3.423 / 3.251 / 1.682 | 48,5 | 107,6 / 140 | 740,7 / 1.024 | 0 / 0 |
| Q1 ordinaria, última detención | 3.412 / 3.242 / 1.715 | 80,1 | 110,7 / 142 | 162,9 / 184, únicamente hasta la marca del encoder | 9.905 / 0 |

Los picos de las generaciones corresponden al primer token y los
de la detención a la última marca CUDA escrita. Los picos muestreados
del cgroup fueron 1.920, 1.956, 1.919 y 1.858 MiB, respectivamente.
En el último caso `some` y `full` crecieron 9.905 µs en la misma
muestra de 1,028 s, sin deltas de reclaim directo, swap o eventos
de memoria. Las tres generaciones mostraron deltas de reclaim directo
y swap de cero en el prefill. La ocupación global de swap al comenzar
la supervisión era aproximadamente 16 GiB en los cuatro casos. El
cgroup local de la detención mantuvo PSI, reclaim y eventos en cero.
`MemAvailable` global bajó de 88,91 a 86,11 GiB durante la
supervisión de la detención. El contador `file` del cgroup incluye
memoria de archivos y shmem según el kernel. Carecemos de
desglose por archivo y de atribución por proceso para la variación
global. Las trazas ATS miden RSS/PSS, cgroup y allocator con alcances
distintos. En las Q1/Q2 que llegaron a generar, se observaron unos
15,5 GiB de PSS al terminar prefill. La detención carece de esa marca.
[Traza y liberación de la detención](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-operación-autorizada).

El encoder entrega una tupla ordenada de embeddings. Transformers
concatena la tupla y usa `masked_scatter` para materializar los
embeddings multimodales. La secuencia completa entra en un único
prefill. En la última entrada los embeddings BF16 fusionados medían
23,39 MiB, la máscara de atención 26,73 KiB y las posiciones mRoPE
106,91 KiB. Los embeddings visuales BF16 concatenados representan
unos 19,96 MiB. `pixel_values` se conserva referenciado en la
entrada de generación mientras cada iteración visual usa su corte.
El primer forward del decodificador crea o llena `DynamicCache`.
El tamaño nominal BF16 de K y V para 3.421 tokens es 187,09 MiB
(28 capas, 4 cabezas KV, 128 elementos por cabeza), excluidas
activaciones, temporales y bloques reservados. Es una estimación por
configuración. La traza carece de desglose del pico por tensor, de
la caché KV efectiva al detenerse y de una medición pareada del
coste de las sincronizaciones. El backend ya sincroniza y libera
bloques CUDA libres entre visión y prefill. La última operación
bajó de 184 a 142 MiB reservados. [Backend y orden del encoder](../scripts/dq_gb10_sequential_backend.py) ·
[Medición por fase](../src/tfg_phase0/dialogue_vpr_phase_trace.py).

El veto acredita un pulso global posterior a la codificación. La
semejanza del estado de entrada al prefill y los deltas locales
observados dejan como hipótesis la variabilidad del host compartido,
incluido un posible efecto de la carga propia, sin atribución a un
worker ni a otro proceso. Los temporales de fusión y las referencias
visuales ofrecen oportunidades de decenas de MiB en principio. La
telemetría disponible carece de evidencia que vincule su duración al
pulso. Se descarta intervenir en tensores, RoPE, SDPA o KV para el
siguiente ensayo, y se mantiene descartado el prefill por bloques.

La única intervención prioritaria es observar una ventana pasiva
inmediatamente anterior al preflight: el perfil ya completó cuatro
generaciones en GB10. Se espera seleccionar condiciones más estables.
La reducción prevista de asignaciones del worker es **0 B** y el
efecto sobre PSI queda indeterminado. El preflight corto de la
sesión detenida también pasó, de modo que una ventana más larga
puede terminar limpia y aun así aparecer presión durante prefill.
Se conservan el perfil científico, las guardas y la atribución por
ámbito. [Plan operativo y comprobaciones](DQ_ITERATIVE_CONTEXT_VALIDATION.md#plan-supervisado-aplicado).

La aplicación del plan completó E0 y CT2L y adquirió diez
vistas. La observación previa al permiso de Q1 registró
un incremento de 1 µs en PSI global `some`, con `full`
y reclaim directo en cero. El criterio de admisión pasivo
vetó la ronda antes de crear su cgroup. La sesión carece
de medidas nuevas de encoder o prefill. La detención previa
de 9.905 µs se conserva separada en la comparativa.
[Resultado de la sesión](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-sesión-con-ventana-pasiva-de-60-segundos).

La revisión posterior propone conservar los 60 s y confirmar un
único incremento pequeño de PSI parcial conforme a las constantes
del guard vigente. Se verificaron offline las huellas y el
reempaquetado de Q1 desde E0, CT2L y panel completos con UUID nuevo.
La selección de ventana y la importación ejecutable esperan
autorización y conservan la instrumentación anterior.
[Propuesta y pruebas](DQ_ITERATIVE_CONTEXT_VALIDATION.md#propuesta-de-admisión-previa-y-sesión-desde-e0-persistido).

## 22. Modos de ejecución y validación

```mermaid
flowchart LR
    U[Usuario] <--> A[Frontend y API]
    O[Observador Codex aislado] <--> F[Ejecutor experimental]
    A <--> S[Sesión DialogueVPR Flexible]
    F <--> S
    S --> T[Qwen textual y CrossText2Loc]
    T --> Q[DQ-Pilot]
    Q --> V[Validación local de la pregunta]
    V --> S
    T -->|al cerrar| R[Refinamientos configurados y Top-10 final]
```

La sesión interactiva comienza con la descripción escrita en el
frontend. DQ-Pilot es el único generador de preguntas. FastAPI publica
una pregunta validada y recibe la respuesta literal del usuario por
`POST /api/v1/dialogue/sessions/{id}/answers`. La respuesta admitida
actualiza la descripción acumulada con Qwen y ejecuta otra búsqueda
exhaustiva con CrossText2Loc. SSE comunica las transiciones y el
frontend presenta el último ranking en mapa y lista. El usuario puede
usar `finish` al recibir una pregunta. El máximo de rondas y el cierre
voluntario llevan al mismo handoff de refinamiento. El último ranking
aceptado se conserva también cuando una etapa falla.

En la ejecución automatizada, `FactorialSessionAdapter` abre el
mismo tipo de sesión y espera `awaiting_answer`. Aplica el tipo
`Answer` al literal del observador y llama a la misma transición de
respuesta. `witness` es una proyección restringida de la API. El
adaptador del observador intercambia un ID opaco, la pregunta, el
historial permitido y el literal de respuesta mediante el socket
autenticado. Las evidencias de observación proceden de su expediente
independiente. El contexto del observador excluye GT, rankings,
puntuaciones e imágenes de candidatos. Los datos de evaluación se
abren después del cierre sellado. [Contrato del observador](FACTORIAL_SIMULATED_OBSERVER.md).

| Control | Aplicación |
|---|---|
| Admisión de pregunta | El runtime verifica la proyección Flexible, el panel, el formato, las referencias vetadas y las repeticiones que cubre el validador. El backend exige un terminal válido y liberado. El frontend presenta el literal que recibe. |
| Actualización textual | Ambos modos aplican la admisión local y el presupuesto CLIP. La política `general` es el valor real predeterminado y la configuración del factorial. La sesión conserva estados explícitos de conflicto, aclaración o rechazo textual. |
| Auditoría semántica | Codex puede evaluar novedad, anclaje y utilidad en desarrollo. La pausa de revisión dirigida está reservada a importaciones de calificación que la activan explícitamente. Las pruebas automatizadas avanzan sin aprobación humana de preguntas y usan la misma admisión local que el frontend. |
| Guardas | Los controles de recursos, preflight, permisos de lanzamiento y postflight siguen perteneciendo al supervisor local. |

El frontend funciona sin Codex. La automatización experimental usa
Codex para aportar respuestas y conserva la procedencia simulada. La
validez operativa acota las salidas que el runtime sabe verificar.
La calidad semántica y la capacidad discriminativa siguen siendo
resultados que deben medirse en desarrollo.
[Servicio de sesiones](../backend/atlas_api/dialogue_sessions.py) ·
[Adaptador factorial](../backend/atlas_api/factorial_adapter.py) ·
[Lanzador de campaña](../scripts/run_factorial_runtime.py).
