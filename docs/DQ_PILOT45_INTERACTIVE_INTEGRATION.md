# DQ-PILOT.45 — Integración interactiva sin GPU

Se conectó el progreso del controlador iterativo con la sesión FastAPI, SSE y el
mapa. La aplicación puede mostrar cada Top‑10 en cuanto se guarda el ranking,
sin esperar a la pregunta. Las esperas de revisión no se presentan como cómputo
activo. El flujo completo se prueba con una simulación explícita; el MVP de
producción sigue bloqueando la inferencia y solo permite preparar una sesión.

## Qué se reutiliza y en qué estado está

| Pieza | Evidencia y estado |
|---|---|
| Qwen3‑8B textual | [F5.11](MVP.md) y el smoke del 4 de noviembre completaron Qwen con CT2L residente en GB10. La salida para CT2L es texto `en_cartographic`, no coordenadas inferidas ni un grafo nuevo. El E0 supervisado sigue **bloqueado**: [DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md) paró dentro de la carga y no produjo `qwen-e0.json`. |
| CrossText2Loc | Inferencia GPU y ranking exhaustivo real de 253 celdas ya comprobados en [DQ-DEV.6.0](DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md). Reutilizar checkpoint NewYork-mixed OSM `d0c2f684…`, CLIP, revisión CVG y artefactos Madrid 50 m del [inventario DQ26](../config/dq_pilot26_local_artifact_inventory.json). El ranking de la sesión E0 nueva aún no existe. |
| DialogueVPR oficial | `graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` (DQ-Pilot, Qwen2.5‑VL‑7B): [una pregunta real](DQ_PILOT18_GPU_PHASE_A_RESULT.md) y [dos llamadas con una sola carga](DQ_PILOT21_GPU_RESIDENT_PHASE_B_RESULT.md), la segunda rechazada por el host. El spool [DQ25](DQ_PILOT25_MAIN_COMPOSE_AND_REAL_INFERENCE_PREPARATION.md), la [transacción privada DQ22](DQ_PILOT22_PRIVATE_PERSISTENCE_RECOVERY.md) y el adaptador de panel dinámico existen. Falta probar el spool con un panel de una **sesión nueva** y autorizar una tercera llamada: el lease congelado actual solo admite dos. |
| Mapillary | El panel usa el ranking actual y la reserva, no coordenadas verdaderas. El inventario DQ26 registra caché local; no garantiza cuatro fotos aptas para cualquier Top‑20 nuevo. Mantener procedencia, hashes, revisión perceptual de panel/pregunta, licencia y atribución. Si falta cobertura, terminar con el último ranking válido; no descargar ni sustituir por fotos o preguntas ficticias. |
| Traducción Qwen EN→ES | Existen salidas reales históricas y una revisión holística, pero [la traducción no está formalmente validada](DQ_PILOT26_USER_TRANSLATION_REVIEW_STATUS.md). El piloto conserva EN y ES con sus hashes. Solo la aceptación humana de esa traducción permite abrir la pregunta ES; no promueve al traductor. Rechazar/no resolver conserva el ranking sin ofrecer la pregunta. |
| API, sesiones y navegador | Se reutilizan [controlador y puertos DQ23](DQ_PILOT23_ITERATIVE_PIPELINE_PREPARATION.md), FastAPI, volumen durable, SSE, vistas Top‑10 y MapLibre/PMTiles. El [mapa real se verificó en DQ26](DQ_PILOT26_CARTOGRAPHY_AND_INTERACTIVE_FRONTEND.md); en DQ45 el navegador usa vista 2D local sin WebGL ni PMTiles. Recargar y consultar estado no vuelve a ejecutar modelos. Tras reiniciar el backend se pueden leer los resultados, pero no se reconstituye automáticamente el runtime para continuar una sesión. |
| Compose MVP | [`compose.mvp.yaml`](../compose.mvp.yaml) mantiene Nginx y FastAPI sin GPU, con volumen privado, `/api` mismo origen y proxy SSE. Producción no inyecta `controller_factory` ni habilita el modo fixture. El Compose de cinco servicios queda como arquitectura propuesta, no como despliegue activado. |

## Cambios y cobertura técnica

- El [servicio de sesión](../backend/atlas_api/dq_iterative_sessions.py) emite SSE de componentes y publica el Top‑10 cuando el controlador confirma ranking durable. `waiting_review` es una frontera SSE, no un estado de ejecución. La proyección distingue `prepare_only`, `cpu_fixture` y `real`, conserva original y acumulada, y no publica raw, razonamiento ni fotos privadas.
- El [frontend](../frontend/src/main.js) habilita el envío al escribir, reconcilia rankings y revisiones mediante GET sin repetir operaciones, mantiene accesible la revisión bilingüe y muestra la descripción acumulada, historial, tamaño y hash del ranking, similitudes coseno y marcadores de candidatos. No equipara similitud con probabilidad.
- El [test HTTP](../tests/test_dq_pilot45_session_flow.py) recorre tres aprobaciones y respuestas. Verifica orden Qwen→CT2L→DQ y hashes de panel/ranking nuevos, E0–E3 con **253 filas puntuadas y reserva completa Top‑20** cada vez, solo Top‑10 en HTTP, no preguntarle al usuario antes de aprobación, no llamar a DQ en E3, reproducción SSE por cursor y lectura desde otra instancia. Una aprobación piloto no puede declarar validación formal pasando campos extra.
- El [test Firefox](../tests/browser_dq_pilot45_cpu.py) utiliza el frontend auténtico, FastAPI, controlador y SSE por Vite; solo los puertos de modelos y panel son fixtures. No verifica renderizado PMTiles, Nginx en vivo ni acierto geográfico. Las pruebas separadas del spool verifican el commit ligado por hash y timeout; no demuestran conexión GPU.

Resultado: **77 tests Python**, **68 tests frontend** y 1 omitido (PMTiles real),
build Vite y `docker compose -f compose.mvp.yaml config --quiet` correctos.
Firefox headless completó E0–E3, verificó diez marcadores, cambio de Top‑1 y
recarga en revisión y al final. Puede repetirse con
`python -m tests.browser_dq_pilot45_cpu` desde la raíz (Firefox/geckodriver y las
dependencias locales de Vite/FastAPI; sin levantar Compose).

## Arquitectura propuesta: GPU por etapas, sin residencia triple

```mermaid
flowchart LR
    U[Navegador y MapLibre] --> N[Nginx]
    N <--> A[FastAPI CPU y SSE]
    A <--> V[Sesiones y commits durables]
    V <--> S[Supervisor con autorización y lease GB10]
    S --> Q[Worker Qwen textual y traducción]
    S --> C[Worker CrossText2Loc]
    S --> D[Worker oficial DQ-Pilot]
```

Primero reutilizar supervisor de host y contenedores efímeros; después trasladar
los tres workers a servicios opt-in de Compose, uno activo a la vez. El API no
monta el socket Docker ni los pesos. Montar entrada/artefactos de solo lectura,
salida privada por operación y solo la proyección necesaria para FastAPI. El
supervisor emite un terminal ligado a sesión, ronda, entrada y hashes de
artefacto; reserva de un solo uso, timeout, sin red ni retries, política A/B
intacta y liberación verificada antes de ceder el lease. Un timeout o STOP no se
convierte en éxito ni autoriza la etapa siguiente.

La ruta DQ38 no queda conectada por el mero hecho de montar un volumen: su
**resultado privado** de intento no es el envelope del puerto Qwen iterativo.
El siguiente trabajo de integración CPU debe verificar terminal, release y hashes
de sesión, prompt y modelo, y proyectar el resultado aceptado al contrato existente;
igual para CT2L completo. Hacerlo con fixtures de terminal positivo/negativo antes
de habilitar el controlador real en FastAPI. No reutilizar índices ni permisos
consumidos. El spool DQ ya ofrece el patrón, no un adaptador universal.

No mantener modelos cargados durante la primera espera humana. DQ ya demostró
residencia aislada para dos llamadas; su carga costó ~94 s y el pico histórico
reservado fue 18.211.667.968 B. Eso hace útil estudiar una residencia acotada,
pero no demuestra que sea segura durante Qwen/CT2L/traducción ni que el lease
sirva para tres preguntas. No iniciar concurrencia con el VLM: hace falta
validar lease, exclusión, caducidad y liberación antes de decidir retenerlo.

## Gates y primera prueba real

| Gate | Estado y criterio |
|---|---|
| A · API/frontend | Recorrido CPU con fixtures explícitas. Cartografía canónica/PMTiles y Nginx tienen evidencia previa, no revalidados en navegador DQ45. |
| B · E0 LLM→CT2L | **Bloqueado** por E0. Tras cerrar el puente CPU, una E0 nueva y aislada, con salida/release verificados; posteriormente una CT2L separada ligada al texto aceptado, con galería completa de 253. |
| C · Pregunta oficial | Solo tras B: autorizar una generación oficial sobre panel nuevo, exactamente ligado al ranking/Mapillary y revisado. Verificar contrato, revisión perceptual y traducción Qwen con autorización propia y revisión bilingüe de esa pregunta. |
| D · Bucle real | Solo tras C: una respuesta real debe cambiar el transcript que consume Qwen, pasar por CT2L y alimentar la siguiente pregunta con el nuevo ranking. Ampliar hasta tres solo con lease/autorizaciones compatibles. |
| E · Navegador real | Solo tras D: mismo flujo desde navegador, sin fixtures y con PMTiles/celdas canónicas, recuperación tras recarga, errores y Top‑10 final. |
| F · Compose GPU | Solo tras E: perfiles, exclusión, comunicación, persistencia, memoria y parada de servicios del proyecto. |

**Candidato para B (diseño, no preparado ni ejecutado):** reutilizar el núcleo
`tokenize`/`generate` del [worker DQ32](../scripts/run_dq_pilot32_qwen_e0_worker.py)
que ya invoca el [worker DQ38](../scripts/run_dq_pilot38_qwen_e0_worker.py). La
imagen histórica exacta fue `crosstext2loc-gb10:f511`, ID
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`;
reutilizar el snapshot `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`,
manifest `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`,
tokenizer y generación E0 (sin thinking, greedy, semilla 0, máximo 256 tokens).
La ruta histórica y la actual ya comparten familia de carga BF16 en CUDA e
imagen/revisión; no hay justificación para introducir otro loader, usar el
wrapper histórico directamente ni copiar sus privilegios. No se acredita
identidad byte a byte de los shards de todos los runs históricos.

El fallo de DQ38 fue el STOP de B por PSI reciente del host (~0,575 % frente a
0,10 %), no un OOM Docker ni un timeout. No consta que el historial sin el mismo
monitor tolerase con seguridad una presión equivalente. Mantener B exacta:
360 s, una carga/una inferencia, mínimos de memoria y máximos de RSS y Torch según
el contrato (40 GiB `MemAvailable`, 32 GiB RSS y 32 GiB pico Torch), sin procesos
GPU de otros componentes en esa etapa. La memoria es unificada; los picos Torch
históricos no se suman a la RAM como un recurso independiente. Si el preflight
no pasa o B vuelve a parar, no avanzar ni intervenir en el host.

**Autorización necesaria, por separado:** primero permiso expreso para preparar
un paquete nuevo (no reutilizar el CLI ni la aprobación exclusivos del tercer
intento). Tras presentar los hashes exactos de sesión, descripción, solicitud,
prompt/tokenizer, imagen, código y política, aprobación nueva de **una** carga y
**una** inferencia Qwen E0 en GB10, sin CT2L, VLM, descargas ni retries. Solo con
una E0 aceptada y liberación acreditada, pedir aprobación independiente para una
recuperación CT2L E0/253 ligada a su texto. Esta tarea no materializó el paquete,
no inició GPU y no cambió las políticas, recursos compartidos ni artefactos históricos.
