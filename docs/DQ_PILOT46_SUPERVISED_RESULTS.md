# DQ-PILOT.46 — Resultados supervisados en FastAPI, validación CPU

El puente de E0 consume las salidas nativas de los workers únicamente después
del commit terminal del supervisor. No ejecuta modelos. Una salida de Qwen
permite **preparar** la siguiente operación CT2L, no ejecutarla; un ranking
aceptado se muestra en el navegador sin iniciar DialogueVPR. Gate A conserva
su recorrido E0–E3; Gate B no está validado con inferencia real.

## Contrato y transiciones

Las definiciones estrictas residen en [el módulo de contrato](../research/dq_pilot_supervised_v1.py).
Los SHA-256 de documentos usan JSON UTF‑8 canónico (claves ordenadas, sin
espacios de separación ni salto final); el hash nativo del archivo de salida
se verifica sobre **sus bytes**, antes de convertirlo a JSON canónico.
Para Qwen, `configuration_sha256` conserva el `plan_sha256` de bytes del supervisor.

| Documento | Campos y autoridad |
| --- | --- |
| `atlas-dq-supervised-registration-v1` | Sesión preparada y hash de su snapshot, hash del literal ES, UUID de operación, modo, hashes de configuración y política por componente, IDs de catálogos visual/embeddings y hash de la lista ordenada de 253 IDs obtenida de un catálogo independiente del ranking. Solo lo publica el operador. |
| `atlas-dq-supervised-operation-v1` | Identidad esperada: sesión, operación, etapa E0–E3, componente, revisión, configuración, política e input SHA. Qwen liga literal original, acumulado, transcript y prompt; CT2L liga el texto, la interpretación y el terminal Qwen aceptados, más galería, universo y datasets. FastAPI no acepta sobrescribir una operación existente. |
| `atlas-dq-supervised-terminal-v1` | Copia de identidades + `operation_sha256`, estado `SUCCEEDED`, `FAILED`, `STOPPED_MEMORY` o `TIMED_OUT`; SHA y salida nativa íntegra solo en éxito. `process` acredita ejecución/PID/salida/OOM; `release` cumplimiento y liberación; `evidence` liga por hash commit, postflight y liberación del worker cuando aplica. Sin GT. |

- Tras el registro, `pending/QWEN_E0` espera el terminal; no significa que Qwen
  se esté ejecutando. Un Qwen válido conserva la interpretación y su recibo,
  mantiene descripción e historial, y pasa a `pending/CT2L_E0` con nuevo UUID.
- CT2L compara idioma/consulta con la interpretación aceptada, comprueba
  checkpoint/datasets, universo, orden, coordenadas y puntuaciones. Conserva
  los 253 resultados y la reserva Top‑20 exacta. La API publica el Top‑10 y el
  estado `waiting_review/AWAITING_DQ_AUTHORIZATION`, sin pregunta ni respuestas.
  La operación fija CVG-Text `6910d2747a94fbe985309bde60cd4732bcbbf50f` y
  checkpoint `d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d`;
  el supervisor verifica además los artefactos de la configuración congelada.
- Un terminal fallido auténtico queda auditado **sin incorporar salida** ni
  habilitar la siguiente operación. Un supuesto éxito incompleto, con salida no
  vinculada o release no acreditado recibe `409` sin cambiar estado ni SSE.
- El alta de este puente se limita a E0. El contrato distingue E0–E3 y rechaza
  las etapas no esperadas; enlazar las rondas supervisadas E1–E3 con respuestas
  reales y DialogueVPR queda para los gates posteriores. El camino de fixtures
  del controlador sigue siendo independiente.

## Integración privada y persistencia

`ATLAS_DQ_SUPERVISED_INBOX` habilita un buzón separado del directorio de sesiones.
Configurar un volumen privado con escritura solo del supervisor y lectura para
FastAPI. No se monta en el worker ni en el frontend; no se activa por defecto
en Compose. Las rutas `/internal/dq-supervised/sessions/<session_id>/` aceptan
solo llamadas directas de loopback sin cabeceras de navegador o proxy; Nginx
rechaza `/internal/`. En Compose, el aviso al backend debe originarse dentro de
su espacio de red privado; no publicar este canal ni confiar en proxies que
puedan otorgar loopback a clientes externos. El límite de confianza es el
operador con escritura en el buzón: un hash no sustituye esa custodia ni
certifica por sí solo un sensor.

El supervisor escribe `registrations/<session_id>.json` o
`terminals/<operation_id>.json` por renombrado atómico. Las llamadas
`POST register-e0`, `GET expected` y `POST terminals/<operation_id>` no aceptan
resultados ni rutas del cliente. FastAPI verifica la operación vigente bajo
lock por sesión; en un solo `session.json` privado guarda la transición, la
evidencia, el recibo y el outbox SSE. Un reenvío idéntico de la misma ronda
devuelve `applied:false` incluso después del reinicio y del archivo de la entrada;
un reenvío divergente o de una etapa anterior recibe `409`. Si el fallo de disco
ocurre antes del renombrado no se publica nada. Si se pierde el acuse tras el
renombrado, el operador reconcilia con el mismo UUID; no vuelve a ejecutar el
worker. SSE usa eventos persistidos y cursor `Last-Event-ID`; el navegador
reconcilia por GET, sin permiso para escribir el buzón.

`from_qwen_postflight` comprueba el resultado nativo DQ32 y la forma de postflight
DQ37/DQ38; el nuevo commit debe añadir la vinculación con la operación y los
hashes de postflight y liberación. No acepta un commit histórico aislado.
`from_ct2l_postflight` conserva la salida nativa del [worker efímero CT2L](../scripts/run_mvp_ephemeral_retrieval_worker.py)
y exige un `atlas-dq-ct2l-postflight-v1` del supervisor: `policy_sha256`, `process`,
`resource_release_verified`, `policy_compliant`, `cuda_pids` y
`worker_close_verified`. Ese worker ya cierra el runtime antes de publicar,
pero su ranking no demuestra la ausencia posterior de procesos CUDA. El
supervisor deberá obtener esa observación y ligarla a su commit antes de publicar.

## Evidencia técnica

- 122 tests Python y 70 subtests aprobados: puente, regresiones del controlador,
  API/spool y replay CPU de las políticas existentes con los artefactos DQ35
  de solo lectura. No se inició ningún worker de inferencia.
- [Pruebas del puente](../tests/test_dq_pilot46_supervised_sessions.py): cierre
  ante STOP PSI, timeout/error, falta de evidencia de release, ranking parcial,
  entrada o hash incorrectos, cruce de sesiones, terminal retrasado, dos
  recepciones simultáneas, reinicio, fallo antes de `rename` y replay SSE.
- [Firefox CPU](../tests/browser_dq_pilot45_cpu.py), con WebGL deshabilitado:
  `python -m tests.browser_dq_pilot45_cpu --supervised` observó en vivo los estados
  Qwen y CT2L pendientes, los diez marcadores 2D, el mismo Top‑10 tras recarga y
  DQ-Pilot pendiente (sin formulario de respuesta). El mismo script sin flag
  pasó el recorrido Gate A E0–E3. No equivale a certificar PMTiles real ni modelos.
- `npm test`: 68 aprobados, 1 omitido (PMTiles real). Validación estática de
  `compose.mvp.yaml` y `compose.app.yaml`; sin build/arranque de contenedores.

## Especificación escrita de la próxima E0 — no materializada

**Sesión objetivo:** una sesión nueva del navegador en un almacenamiento aislado,
con el literal inmutable «Estoy en una plaza amplia rodeado de edificios», SHA-256
`09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b`.
Referencia de procedencia: `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`;
no reabrir ni sobrescribir esa sesión. El ID nuevo, el UUID, el hash del snapshot
y los hashes del paquete se asignarán y verificarán **solo** con permiso de
preparación. La solicitud y el plan llevarán esos vínculos, los SHA de prompt,
transcript, imagen, worker, supervisor, política y manifiesto; la aprobación será
de un solo uso, ligada al paquete exacto y de caducidad explícita.

| Elemento | Fijación propuesta |
| --- | --- |
| Núcleo del worker | [`run_dq_pilot32_qwen_e0_worker.py`](../scripts/run_dq_pilot32_qwen_e0_worker.py), SHA `f095e317e418b88475168ac5752a5957be5a20819c475f5d8ef7bd14fc385b06`, `tokenize`/`generate` intactos. Reutilizar como DQ38, con un envoltorio que valide la identidad nueva; **no** invocar el CLI del intento 3 ni reutilizar su aprobación. |
| Modelo e imagen | `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`, manifiesto `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`, ARM64 `sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`; snapshot local RO. `torch_dtype='auto'`, `device_map='cuda'`, `local_files_only=True`, `trust_remote_code=False`. |
| Generación | Prompt `dialogue-vpr-freetext-qwen-v1`, plantilla sin thinking, greedy, seed 0, 256 tokens nuevos máx., EOS `[151645,151643]`, PAD `151643`, contexto 40960 y sin truncamiento; `temperature`, `top_k` y `top_p` efectivos de la llamada `None`. Una carga, una inferencia, cero retry/fallback. |
| Política y recursos | B explícita `dq-pilot37-qwen-e0-memory-policy-b-v1`, SHA `df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145`; ciclo DQ37 SHA `28b32e2b98af0d8abf1a283521d1fa7342fedba4f216463491484603906e3fe5`. A sigue por defecto global. Timeout controlado 360 s; limpieza adicional si procede. `MemAvailable` ≥40 GiB, dispersión preflight ≤1 GiB, RSS y pico Torch ≤32 GiB cada uno. Son gates, no un límite físico completo de memoria unificada. |
| Aislamiento | Lock exclusivo de GPU existente, un contenedor propio (ID fijado), un dispositivo, sin restart/red/pull/descarga; root y entradas RO, salida privada separada, sin permisos extra ni socket Docker en la API. Mantener límites del contenedor y entorno offline DQ38. No lanzar CT2L, Ollama ni DQ-Pilot en paralelo. |

**Preflight:** cotejar sesión y claim sin reutilizar aprobaciones, todos los hashes
y archivos, opciones Docker y snapshot; verificar la ruta/tokenizer sin cargar
pesos en la preparación autorizada. Antes de la ejecución, repetir preflight y
prestart estrictos vigentes: memoria/PSI, contadores de swap, reclaim y OOM,
identidad/telemetría del cgroup cuando esté vivo, sin CUDA ajena, modelos Ollama
residentes ni lecturas incompletas. Sin excepción por memoria libre aparente.

**Durante/postflight:** STOP ante PSI some/full ≥0,10 % (avg10 o reciente),
swap I/O global, señales de reclaim/swap/OOM del cgroup, OOM global, guardas de
recursos, identidad o telemetría incumplidas, CUDA ajena/Ollama, error o timeout.
B solo contempla el primer reclaim global sin corroboración: segundo incremento
antes de 10 s para el worker; sin referencia/cgroup no se admite la excepción.
Parar únicamente el contenedor propio, forzar salida solo si sigue vivo conforme
al ciclo DQ37; verificar ID, PID 0, no restart, sin CUDA compute, sin OOM para
éxito y `worker-release.json` con ambos contadores Torch en cero. DQ38 se paró
por PSI reciente a 155/399 y no produjo salida aceptable; tener postflight
parcial no cambia ese resultado. No se presume que un nuevo preflight PASS
garantice completar la carga; memoria unificada, muestreo y swap de fondo siguen
siendo riesgos.

**Publicación/aceptación:** conservar `qwen-e0.json`, `worker-telemetry.json`,
`worker-release.json`, `runtime-telemetry.json`, `postflight.json` y commit ligado
al UUID. El supervisor convierte al terminal v1 tras verificar custodia, ejecución
y liberación. FastAPI verifica el registro y el terminal, acepta una vez, y el
navegador muestra interpretación guardada/CT2L pendiente o fallo sin ranking.
Si se supera esta prueba, la continuación CT2L requiere autorización separada,
snapshot de galería `madrid-50m` y su postflight; DQ-Pilot permanece bloqueado.

**Siguiente autorización solicitada:** «Autorizo preparar y verificar en CPU el
paquete E0 descrito en DQ-PILOT.46 para una nueva sesión, con política B intacta
y sin ejecutar GPU ni autorizar CT2L». Luego se mostrarán ID y hashes concretos
para pedir, por separado, una sola ejecución supervisada de Qwen E0. Aquí no se
ha creado el paquete, la sesión objetivo ni ninguna aprobación.

Fuentes: [preparación DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md),
[resultado DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md) e
[integración DQ45](DQ_PILOT45_INTERACTIVE_INTEGRATION.md).
