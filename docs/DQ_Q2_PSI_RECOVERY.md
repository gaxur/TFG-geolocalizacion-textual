# Q2 oficial en CPU: diagnóstico del STOP y propuesta de recuperación

**Estado:** guarda CPU implementada y reemisión administrativa aplicada, sin
inferencias. El diagnóstico original se conserva abajo. Sesión
`dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`; operación consumida
`eae2a510-9e87-4839-a61a-8df0330c744d`.

## Causa y alcance de la evidencia

DQ56 v4 usa `max(Δsome, Δfull)` por intervalo, no la suma. `some` y `full`
son medidas solapadas; no permiten reconstruir episodios exactos, pero aquí
ambas avanzaron 1 µs en los mismos dos intervalos. El primero abrió el aviso
`isolated_host_psi_stall_pending`, confirmado por la siguiente muestra limpia.
Esta confirmación borra `pending`, pero no `warning_at`. El segundo pulso,
60,72 s después, entró en `host_psi_stall_repeated`, que el supervisor tradujo
a `STOPPED_MEMORY` / `host_resource_guard`. La regla acumula avisos durante toda
la operación, no distingue su separación temporal y no exigió corroboración
para el segundo pulso. `some` y `full` no se contabilizaron por duplicado.

Q1 tuvo 486 muestras sin cambios de PSI global o local y completó su generación;
Q2 tuvo 191 muestras hasta el STOP. Ambas usaron aproximadamente 17,45 GiB de
RSS y 2,6 GiB de `memory.current` muestreado. Para Q2 no hubo aumento de PSI
local, reclaim directo global/local, eventos de límite, swap I/O ni OOM; el
mínimo de `MemAvailable` fue 88,15 GiB y `avg10` fue 0,00 % global/local en
las muestras. El STOP fue desproporcionado respecto a **la evidencia observada**;
no demuestra que todos los pulsos sean inocuos ni atribuye estos a DQ-Pilot.
Las diferencias de RSS no explican el contraste Q1/Q2: sí lo explica la rama
de repetición global, reproducida con las trazas.

## Propuesta CPU: presupuesto rodante solo para microincrementos globales

- Conservar límites actuales: 60 GiB disponibles en preflight CPU, suelo de
  40 GiB en ejecución, `memory.max` de 32 GiB, STOP con PSI `avg10` global o
  local ≥0,10 %, eventos de memoria locales, swap I/O u OOM, reclaim con PSI,
  señales locales y telemetría inválida. No cambiar watchdog, cierre,
  postflight, StageLease ni el tratamiento v4 de pulsos mayores y reclaim.
- Después de las comprobaciones duras, clasificar como diagnóstico únicamente
  PSI **global** no corroborado: worker aún activo, sonda completa, misma
  identidad de cgroup, sin deltas locales ni de contadores globales, ningún
  aviso pendiente de v4, intervalo ≤3 s y `max(Δsome, Δfull)` positivo y no
  superior a `min(100 µs, 0,20 % del intervalo)`. Registrar los dos deltas
  originales y la clasificación; no alterar la telemetría cruda.
- Acumular el máximo de cada intervalo elegible en una ventana móvil de 10 s
  de reloj monotónico. Cobrar entero un intervalo que solape el borde;
  aceptar hasta 100 µs en la ventana y parar si se supera. Los intervalos
  antiguos dejan de pesar, pero no se reinicia el aviso v4 para otras señales.
- Los 100 µs, 3 s y 0,20 % proceden de los límites v4 ya utilizados para
  reconocer pulsos aislados. Los 10 s alinean la ventana con el horizonte de
  `avg10`, sin confundir la suma móvil con el promedio suavizado del kernel.
  El presupuesto total de 100 µs equivale a 0,001 % de 10 s: es un filtro
  conservador de eventos mínimos, no un umbral de peligro calibrado en GB10.
  Fuera de esta excepción, v4 sigue decidiendo. Los dos pulsos observados no
  se usan para justificar ampliar esos límites.

## Validación fuera del runtime

Prototipo aislado en `/tmp/opencode/dq-q2-psi-offline-replay.py`, SHA-256
`79b34273fb6493757554a749f4410bf1e101c2ce4ee6ce74bde4d0a02bb7e275`.
Lee solo las dos trazas `dq56-control/monitor.jsonl` de Q1/Q2. La muestra final
de Q1 se reproduce con salida acreditada por su postflight, no inferida de
la ausencia de cgroup. **21 casos**: v4 reproduce Q1 sin STOP y Q2 detenida en
la muestra 191; la propuesta no para en ninguna de las trazas disponibles,
ni con 180 pulsos sintéticos de 1 µs separados por 1 s. Sí para por 60+60 µs
en la misma ventana, presión sostenida global/local, baja RAM, swap, OOM,
eventos de límite, reclaim corroborado, reemplazo de cgroup y falta o
retroceso de telemetría. Retiene la regla de repetición v4 para pulsos mayores.

**70 pruebas existentes** de supervisor, StageLease, postflight y reemisión
Q1 aprobadas con fixtures, 2 excluidas (procesador oficial y prueba de
namespace real). Cubren exclusión concurrente, persistencia del lease tras
SIGKILL, cgroup vacío frente a retirado y reemisión con recibos. No validan
una reemisión Q2 aún no implementada ni prueban cómo habría terminado la
generación tras la muestra 191.

## Recuperación sin repetir Q1 ni E1

FastAPI consumió el terminal Q2 (`f66732b346334a5df17ced0464a94635dab7d5d5d8975d4601f8ec9b71ac7526`).
Antes de la reemisión, el estado persistido conservaba turno 1, interpretación
Qwen E1, ranking y reserva E1, panel aprobado y recibo del fallo; `expected`
era `null`. El CLI administrativo del worktree integrado solo admitía E0.
La transición aprobada amplía ese CLI a E1, sin editar `session.json` a mano.

1. Tras aprobación, extender la transición administrativa a E1 bajo los
   mismos locks (StageLease → sesión), con pruebas en fixtures: exigir Q2
   fallida y consumida, sin pregunta ni operación pendiente; verificar
   historial, E1, panel, JPEG y recibos. Reconstruir el plan CPU histórico con
   el *builder* CPU: se comprobó que reproduce exactamente el plan y SHA;
   `launch_plan` genérico difiere en `execution_variant` y `timeout_seconds`.
   Verificar identidad, PID cero, ausencia física del cgroup y recibo; la
   unidad `exited` puede conservar `ControlGroup` como metadato aunque la ruta
   ya no exista. No aceptar un cgroup vacío que siga existiendo.
2. Hacer la reemisión atómica e idempotente, con un UUID administrativo y un
   UUID nuevo de operación, vinculados al recibo anterior. Actualizar solo
   estado pendiente, operación esperada y evento/registro de reemisión.
   Comparar los artefactos antes y después; el intento original y sus hashes
   no se reescriben. Probar rechazo con recibos truncados, estado cambiado,
   lease ocupado, artefactos divergentes y solicitudes duplicadas.
3. Sellar un paquete CPU nuevo con la política aprobada ligada por hash,
   mismo checkpoint, contexto E1, historial, panel y generación one-shot.
   Ejecutar solo preflight sin inferencia y emitir UUID/SHA. La inferencia
   requiere autorización independiente con caducidad y preflight vivo bajo
   StageLease. Publicar solo tras cierre verificado; parar para revisión y
   respuesta humana antes de E2 o Q3. No se propone reutilizar la aprobación
   consumida ni cambiar la configuración global o la swap.

## Implementación y paquete reemitido

- `research/dq_pilot56_host.py` incorpora `CPUMemoryGuard`; únicamente
  `CPUPort` (`scripts/run_dq_cpu_resident.py`) la selecciona. Los deltas
  crudos se conservan. La nueva etiqueta de monitor es
  `atlas-dq56-cpu-micro-psi-v1`. El puerto CUDA conserva `MemoryGuard` v4.
  No se cambiaron límites, StageLease, el criterio de postflight ni el host.
- `scripts/reissue_dq_q1.py --stage E1` valida los recibos, la autorización
  consumida y el plan CPU histórico, reconstruye el linaje a partir de los
  terminales de Qwen, CT2L y Q1 sin inferencia y exige retirada física del
  cgroup. La transición es atómica, está ligada a un ID administrativo y
  no habilita E2. No fue necesario reiniciar FastAPI.
- **141 pruebas dirigidas aprobadas**, dos deseleccionadas. El replay con
  las clases de producción mantuvo Q1 sin STOP (486 muestras); para Q2, v4
  paró en la 191 y la guarda CPU solo registró diagnóstico en las muestras
  134 y 191. Sin pesos cargados ni inferencia. No predice el resto de Q2.
- Reemisión registrada a las `08:20:40 UTC`; UUID
  `12c0bd04-9eb7-41b8-8b87-73b0b674d955`, SHA-256 del plan
  `ddabf532207e231d0b511cd0699bfaa9cf0f718ce4bfcde54b1510c001c432f2`.
  Paquete privado `.runtime/dq-integrated-e0/dialoguevpr-q2-12c0bd04-9eb7-41b8-8b87-73b0b674d955/`.
  `reissue-link.json` vincula el fallo original; los 42 archivos del intento
  anterior y cuatro recibos/buzón verificaron su hash sin cambios. El contexto,
  los rankings, el panel y los cuatro JPEG del nuevo paquete son los mismos.
  El SHA global de sesión cambió al registrar estado y evento, no por cambiar
  descripción, historia ni artefactos. El plan liga por hash el adaptador y
  el lanzador CPU revisados.
- `preflight.cpu.json`: `PASS_NO_INFERENCE` a las `08:21:27 UTC`, con
  97.584.222.208 B disponibles como mínimo, PSI `avg10` 0,00 %, sin deltas
  bloqueantes, sandbox comprobado y límite de 32 GiB. Sin cargas ni tokens.
  FastAPI espera `pending` / `DQ_SUPERVISED_PENDING` / `DQ_E1`; StageLease
  libre y sin autorización de generación. Propuesta de caducidad de la futura
  autorización: `2026-11-24T20:00:00Z` (21:00 CET).

## Alternativa futura, no implementada

Si otro intento autorizado falla por estabilidad, evaluar por separado una
adaptación experimental: tres preguntas en una sola inferencia inicial E0,
presentación y registro secuenciales de preguntas y respuestas humanas,
una única pasada Qwen textual y CT2L tras la tercera respuesta, rankings
E1/E2 bajo demanda para evaluación y reranker VLM final sobre la reserva
Top-N persistente. Las preguntas posteriores no se adaptarían al historial;
no equivale al método iterativo original ni está autorizada su ejecución.

## Diagnóstico del rechazo de formato y recuperación literal propuesta

La operación reemitida `12c0bd04-9eb7-41b8-8b87-73b0b674d955` terminó la
generación (455 tokens, EOS). Se verificó SHA-256 del texto decodificado
`32b3dfb0fbcdb12f7da39482a5e0ddd820fa6df350ca56d13d42216ef22e30c8` y la cadena
de commits de salida privada, decisión, terminal consumido y StageLease.
El original completo se conserva en `execution/private/native-output.json`
del paquete reemitido. No se copió el bloque `<think>` al registro público.

Q1 tenía dos bloques bien delimitados y un único `?` final en `<question>`.
Q2 tiene la misma envoltura y dos interrogativas seguidas dentro de un único
`<question>`. Los cierres están en los caracteres 51 y 115 del contenido del
bloque, excluidos los saltos de línea exteriores. El parser extrae el bloque
correctamente; `question:not_single_complete` procede del contrato local, no
del parseo ni de DQ56. En el código oficial `61f101cd7078d97e592dc3730310c4187929ba12`,
`evaluation/dialogue.py` pide una sola pregunta, pero extrae el bloque no
vacío sin contar signos. No se cambió el contrato operativo.

La primera interrogativa es autónoma y se puede extraer literalmente (bytes
UTF-8 `[1933,1986)`, SHA-256
`f3b949abd621dff71a8e60e2c073c50a9f04ac63d2b7451cf17cb86d244d2a3b`).
La segunda es una aclaración dependiente del referente de la primera; está
completa en puntuación, pero no es otra pregunta autónoma ni añade otro tema.
En replay, el validador real aceptó Q1 íntegra y rechazó Q2 íntegra; los dos
fragmentos aislados pasaron la comprobación formal en memoria. Esa comprobación
no equivale a aceptación semántica, perceptual o del terminal histórico.

Propuesta: conservar el parser de la envoltura y la cardinalidad del flujo
automático. Distinguir como diagnóstico los bloques bien formados con varias
interrogativas completas; devolver fragmentos exactos con offsets para
revisión, sin seleccionar automáticamente ni promover casos ambiguos,
truncados o con etiquetas anidadas. La recuperación, si se aprueba, deberá
ser una transición administrativa distinta de la reemisión de inferencia:

1. Verificar `FAILED / DQ_E1`, ausencia de operación pendiente, historial,
   panel, cierre y terminal `HOST_REJECTED`; cotejar el original y el recibo.
2. Vincular aprobación explícita, ID idempotente, UUID fallido, SHA del
   terminal y del texto original, offsets, hash del fragmento literal y regla
   de extracción. Comprobar que el fragmento sigue ligado al E1 sellado.
3. Persistir de forma atómica un registro separado de recuperación, sin
   promover el terminal fallido a `SUCCEEDED` ni alterar la salida original.
   Si se autoriza publicar, presentar como «fragmento literal recuperado de
   una salida rechazada», con revisión perceptual e identidad ES humana antes
   de habilitar respuesta. No iniciar E2 ni emitir una autorización de modelo.

La transacción nativa ya está cerrada y su recuperación ordinaria devuelve
el terminal existente; no hay un mecanismo operativo para esta excepción.
Esperar la revisión del fragmento y autorización antes de implementar o aplicar
la transición. No hubo inferencia, recuperación real ni publicación.

## Recuperación literal aplicada y publicada

El propietario autorizó exclusivamente «¿Qué material se usa para el pavimento
en la plaza?» y confirmó que está en español. El CLI local
`scripts/recover_dq_q2_literal.py` del worktree integrado verificó el UUID, la
operación y el plan sellados, E0/E1, historial, panel, los cuatro JPEG, el
terminal consumido `FAILED`, el cierre de StageLease y la cadena nativa
`HOST_REJECTED`. Comprobó los dos hashes aprobados y la coincidencia exacta de
los bytes UTF-8 `[1933,1986)` con el primer fragmento del bloque `<question>`.

La transición idempotente guardó un registro de recuperación separado del
terminal original, junto con el evento `DQ_Q2_LITERAL_RECOVERED` (61). ID
administrativo `7fb3012a-d0fe-421e-9656-c9c620a1d63e`, SHA-256 del registro
`9e45a10b4d503e8e4e030c5e54203428f3be3ce1007f310e9d7d7f4bb121e776` y del
terminal consumido `a6f1d37e8d46415f77c964ca5dc1ac670a8fd0931346247027f08d32f27e6896`.
Se verificaron sin cambios 96 archivos de los dos intentos Q2 (incluidos
los recibos de StageLease y los del buzón), además del historial, rankings,
reservas y paneles del snapshot. No se publicó el razonamiento privado.

FastAPI y el proxy devolvieron `AWAITING_QUESTION_REVIEW` / `QUESTION_E1`.
En [MapLibre local](http://127.0.0.1:18780/#dq-session=dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51),
Firefox verificó el texto visible con la etiqueta de fragmento recuperado de
una salida rechazada, el control de revisión, las cuatro imágenes decodificadas
y diez candidatos. No verificó WebGL. El formulario real sigue cerrado. Solo
la rúbrica perceptual aprobada lo habilita; se usa la confirmación ES ya
registrada, sin traducir ni generar. La transición a respuesta se probó con
fixtures, no en la sesión real. No se preparó ni ejecutó E2.

La aclaración excluida se conserva íntegra en la salida privada original y se
discute como motivación para la [optimización futura](DIALOGUEVPR_OPTIMIZATION_PLAN.md).
