# DQ-Pilot en CPU: prueba dirigida y primera Q1 real

## Evidencia previa al intento oficial

Antes del [intento oficial](#resultado-del-único-intento-autorizado), la
viabilidad solo estaba respaldada por sondas y cargas previas. El checkpoint local oficial
`graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` coincide en sus
cuatro SHA-256 y en la configuración auxiliar. Las cargas históricas ya
verificaron 729/729 tensores BF16 mapeados en CPU. Los STOP de las rutas
CUDA no acreditaron un OOM, y H27 fue una generación CUDA, no CPU.

En la GB10 ARM64 (`bf16`, `svebf16`), PyTorch 2.11.0+cu130 y Transformers
5.9.0 superaron tres llamadas en una instancia **sintética** de Qwen2.5-VL:
cuatro imágenes sintéticas, procesador oficial, convolución 3D, operaciones
de indexación y fusión imagen/texto, SDPA, decodificación y caché KV BF16
en CPU. Los pesos de la sonda eran aleatorios y de tamaño reducido; la
variante real no reduce pesos, arquitectura ni presupuesto de generación.
La sonda no reproduce el tamaño ni mide el pico del checkpoint oficial.

No se identificó un operador requerido incompatible en la sonda. El sandbox
no monta dispositivos NVIDIA/DRM, tiene namespaces privados y bloquea
sockets, y el worker impide la inicialización CUDA de PyTorch. El monitor
externo consulta el host por separado; no coloca pesos ni tensores en CUDA.
Una sonda inicial con el profiler de PyTorch intentó consultar el recuento
CUDA, sin inicializarla ni asignar memoria; la sonda final usa dispatch CPU
sin ese profiler. La carga/generación oficial completa solo se podrá verificar
durante Q1. No se descargó ni redistribuyó material; rigen las limitaciones
de [licencias](LICENSES_AND_PERMISSIONS.md).

## Memoria y aislamiento

| Partida | Estimación o límite |
|---|---|
| Pesos oficiales BF16 | 16.584.333.312 bytes = 15,45 GiB (8.292.166.656 parámetros) |
| KV textual BF16, hasta 4.340 + 1.024 tokens | ≈293 MiB (`2 × 28 capas × 4 cabezas KV × 128 × 2 bytes × 5.364`) |
| Píxeles procesados | ≈74 MiB si FP32 (`16.576 × 1.176`); antes de la representación BF16 |
| Un tensor oculto visual BF16 | ≈40 MiB (`16.576 × 1.280`); no es el total de activaciones |
| Atención visual si SDPA cae a matemáticas explícitas | Una matriz FP32 de 16 cabezas y 7.252 parches ronda 3,13 GiB; puede haber más de un temporal. El pico real de activaciones, logits y allocator no se ha medido. |
| Límite y admisión de Q1 | 32 GiB en cgroup propio, ≥60 GiB `MemAvailable` al admitir; en ejecución se mantienen las guardas DQ56 v4. |

El cgroup limita el worker y sus auxiliares; `MemAvailable` no equivale a su
RSS ni garantiza margen con actividad ajena. Se registran RSS, memoria del
cgroup, PSI local/global, swap y OOM. La swap estaba casi llena en reposo;
no se toca y sus deltas siguen bajo las guardas vigentes. El supervisor
limita señales al cgroup identificado y exige cierre antes de liberar
StageLease. Timeout sellado de 14.400 s (4 h) para esta operación, configurable
en `prepare` antes de autorizar; sin timeout HTTP de inferencia. No hay retry
ni fallback.

## Implementación y continuidad

El motor `research/dq_pilot_cpu_resident.py` está en el worktree local
`feature/integrated-app`: `device_map=None`, safetensors locales y secuenciales,
mmap BF16, `sdpa`, sin transferencia. Reutiliza el prompt, processor,
validación nativa y parámetros de generación del runner oficial del TFG.
Puede mantener la misma instancia para tres trabajos serializados y usa una
caché KV nueva por pregunta. Residente significa conservar la instancia y
sus mapeos, no fijar páginas con `mlock`. La prueba de residencia con tres
trabajos y la evicción por presión se hicieron con dobles; la sonda de
operadores generó tres veces con un checkpoint sintético, no con el oficial.

Q1 usa ese motor en **modo one-shot**: el contrato FastAPI/DQ53 vigente solo
publica una pregunta tras probar el cierre del proceso, cgroup y StageLease.
Conservar el worker con ese recibo sería una declaración falsa; mantener el
StageLease activo impediría también ejecutar interpretación y CT2L en la ronda
siguiente. No se cambian esos contratos ni se usa el modo residente en vivo.

El trabajo se ejecuta fuera de FastAPI. El canal SSE proyecta únicamente la
fase del trabajo de la operación vigente (carga, procesado, generación,
cierre), sin publicar razonamiento ni invalidar E0, ranking o panel. En
MapLibre se mantiene la sesión y se puede reconectar; los terminales siguen
siendo los persistidos, no los mensajes SSE. El cambio SSE está probado y
compilado, pero no se ha redeplegado en el servicio activo.

Para habilitar residencia operativa, hace falta diseñar un recibo **de trabajo
concluido** distinto del recibo **de cierre de proceso**, y supervisión de un
único cgroup CPU aparcado con vigilancia durante espera humana, interpretación
y CT2L. Cada turno necesita nueva autorización vinculada a las entradas; ante
presión, cancelación o pérdida de supervisor se detiene y no recarga solo. No
se habilita con esta Q1 ni se mantiene una falsa liberación del worker.

Si Q1 es válida, pasar por revisión visual y traducción/revisión ES del flujo
vigente, mostrarla en MapLibre y esperar respuesta humana. Acumular en español,
reinterpretar y recuperar con CT2L después de cada respuesta, también después
de Q3. Q2 y Q3 se autorizan por separado y usan los rankings y paneles de su
ronda. Qwen3-VL-8B queda reservado al reranking posterior y nunca pregunta.

## Operación preparada y sellada

- Operación `24102f5d-20d6-4ed7-b5d7-a7a821d0c847`.
- SHA-256 de la operación: `a63c88bcd00081dba9c15fc5497fcffa054ac500e9fb745f86c56732c84968e1`.
- SHA-256 del plan: `3edcd5eba1194b77791660c72f80c8a4c7560d8e9bee28a87a9a395adad63cce`.
- Paquete privado: `.runtime/dq-integrated-e0/dialoguevpr-q1-24102f5d-20d6-4ed7-b5d7-a7a821d0c847/`.
- El ranking E0 público conserva SHA-256 `2e2493c05221de3584e118a4a30e3f89964530e93a40a4ac0f51866c2fca5ad3`.
- SHA-256 de los bytes nativos conservados: petición `2235e195a4c583c532565520f4c13212e68f4a8e237daa5b99da12cb7b02dc5a`, panel `21b9126d82ebb228266ca311dbd0d6bdbcf211313b27d496bbb9f8bb80ba0f1b`, ranking `c60353bd3217e07b9e8edbd477548e1f80e0b5d79ea71af7571e37ab9fe39939`. No se recalcularon E0 ni CT2L.
- `preflight.cpu.json` SHA-256 `e980282dc7b5a524c818f01d089b070937504ec12679515c522246ce79a95097`: 90,83 GiB mínimos disponibles, PSI `avg10` 0,00 %, sin deltas bloqueantes y límite de cgroup comprobado. StageLease libre; `worker_validate_only` pasó dentro del sandbox con cero cargas/inferencias. Este margen es en reposo.
- Pruebas: 76 Python aprobadas y 1 omitida; 72 frontend aprobadas y 1 omitida; Vite compilado; cancelación de una unidad systemd sintética con cgroup retirado.

Solo tras la aprobación explícita del propietario se crea `approval.owner.json`
canónico (`atlas-dq53-operator-approval-v1`, ambos SHA-256, `mode: real`,
`maximum_launches: 1`, `approved: true`, caducidad UTC). Sellar su SHA-256 y
ejecutar **una sola vez** desde el worktree integrado; el supervisor repite
preflight antes de consumir la autorización y abrir el gate de carga.

```bash
cd /tmp/opencode/tfg-integrated-app
MAIN=$(git worktree list --porcelain | awk 'NR==1 { print $2 }')
Q1="$MAIN/.runtime/dq-integrated-e0/dialoguevpr-q1-24102f5d-20d6-4ed7-b5d7-a7a821d0c847"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -B \
  -m scripts.run_dq_cpu_resident run-authorized --package "$Q1" --api-port 18779 \
  --authorization "$Q1/approval.owner.json" \
  --approved-sha256 "${Q1_APPROVAL_SHA256:?falta el SHA sellado de la aprobación}"
```

Durante la ejecución se puede cancelar desde el supervisor (TERM/INT) o con
el marcador `dq56-control/cancel.requested` del paquete **una vez iniciado**.
Si hay STOP o fallo, conservar trazas, cierre y terminal sin repetir. Si se
interrumpe el consumo o cierre, usar `reconcile` con el mismo paquete, nunca
volver a `run-authorized`. Tras el cierre verificado, aplicar el terminal
mediante `POST /internal/dq-supervised/sessions/{session_id}/terminals/{operation_id}`
y conservar E0, ranking y panel. No se autoriza ninguna inferencia posterior.

## Resultado del único intento autorizado

El 23 de noviembre de 2026, la operación sellada terminó en `SUCCEEDED`:
**729/729 tensores en CPU, BF16/SDPA, una carga y una generación, cero
reintentos y sin CUDA**. Se verificaron antes de aprobar los 24 archivos del
plan, las cuatro imágenes, los cuatro shards y la identidad de E0/ranking/panel.
El SHA-256 de `approval.owner.json` es
`456ba90ae733706b93144c4821394ed6ae3aeb7c4df3bd67610e49e6ab65870b`.
El supervisor repitió el preflight y registró 90,92 GiB mínimos disponibles.

> ¿Qué tipo de arquitectura se puede ver claramente en el lado derecho de la calle?

Es el texto exacto en la salida nativa del checkpoint oficial, sin traducción.
Las fachadas del panel ofrecen contrastes visuales pertinentes, pero «tipo de
arquitectura» es amplio, «lado derecho» depende de la orientación y la
descripción inicial ya menciona piedra y soportales. No se certifica poder
discriminativo ni novedad sin revisión humana y respuesta.

| Medida | Resultado |
|---|---:|
| Carga del modelo (sin hashes previos) | 3,400 s |
| Generación (438 tokens) | 502,862 s |
| Latencia al primer token | 150,801 s |
| Pico RSS agregado muestreado | 17,44 GiB |
| Máximo `memory.current` muestreado (límite: 32 GiB) | 2,59 GiB |
| Mínimo `MemAvailable` durante la monitorización | 88,10 GiB |

En 486 muestras, PSI `some`/`full` global y local tuvo `avg10` máximo de
0,00 % y delta acumulado de 0 µs. La swap global estaba ocupada (16,00 GiB
redondeados), sin I/O ni cambio de ocupación; la del cgroup fue 0 B. No se
observó reclaim directo global ni reclaim local ni OOM. Se observaron 17
fallos mayores globales y 15 locales, sin STOP. El RSS incluye mapeos; el
máximo muestreado de `memory.current` es la memoria cargada al cgroup, no
un pico de kernel ni una medida del tamaño del checkpoint.

Postflight: salida 0, cgroup retirado, cierre del worker verificado y StageLease
liberado con recibo; no se observaron PID CUDA y el sandbox no daba acceso a sus
dispositivos. FastAPI admitió el terminal (`HTTP 200`) para revisión en
`QUESTION_E0`; SSE emitió los eventos 43–44. El campo `original_en` contiene
la pregunta española literal. No se publicó como pregunta respondible en
MapLibre: el contrato real exige revisión perceptual y una traducción
supervisada con aceptación humana incluso en este caso. No se acreditó
renderizado en navegador. Estado: `waiting_review`, sin pregunta pendiente de
respuesta. No se inicia traducción ni otro turno con esta autorización.

Evidencia local en el paquete privado sellado: `execution/telemetry.json`,
`execution/generation-projection.json`, `dq56-control/{monitor,cpu-memory}.jsonl`
y `state/<sha-operación>/decision.json`; recibo
`.runtime/stagelease/<sha-operación>.release.json`. El razonamiento nativo
completo permanece privado.

## Revisión perceptual técnica y acceso en MapLibre

**Valoración: ambigua; capacidad discriminativa no demostrada.** Esta es una
revisión técnica, no una decisión humana. No se usó ground truth. Se contrastó
la descripción inicial con las cuatro imágenes de la pregunta persistida
(`generation_sha256`: `8242b7e574b782c33a6643fe74529410b02fae8f5d3c3864869ccce82018dc43`),
ligadas al panel y ranking E0 de la operación sellada.

| Criterio | Observación |
|---|---|
| Referencia «lado derecho» | La descripción permite interpretar la derecha al mirar hacia la plaza, pero Q1 no fija esa orientación. Un recorte y dos panoramas no comparten necesariamente el eje de marcha del observador. |
| Visibilidad y contraste | I1 (puesto 1) muestra una fachada blanca ornamentada; I2 (puesto 2), una fachada más austera al lado derecho de una vista de calle; I3 (puesto 3), una plaza con un edificio de ladrillo y piedra; I4 (puesto 16), un cruce con locales y fachadas de otro carácter. Son diferencias entre vistas, no confirmaciones ni descartes de las celdas. |
| Discriminación | Una descripción de un detalle visible podría separar algunas vistas. «Tipo de arquitectura» no pide un rasgo concreto ni fija la escala de la respuesta, por lo que no se acredita discriminación reproducible. |
| Novedad | Hay solapamiento parcial: la observación ya menciona una fachada derecha de piedra con soportales. No da un estilo arquitectónico, pero una respuesta razonable podría repetir esos mismos rasgos. |
| Posibilidad de respuesta | Una persona que conserve la orientación puede describir lo que ve; no es razonable exigir que nombre un estilo especializado. Sin orientación compartida la respuesta puede ser ambigua. |

La revisión humana está disponible en el [MapLibre local](http://127.0.0.1:18780/#dq-session=dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51).
El enlace recupera una sesión existente, no crea otra. Se comprobó con
Chromium sobre Vite `18780` y FastAPI `18779`: texto nativo exacto, cuatro
fotos cargadas, diez candidatos en el mapa y controles de aceptación/rechazo;
sin campo de respuesta ni peticiones de escritura. SSE sirvió los eventos
43–44 a través del proxy. Se eliminó de la etiqueta visual la suposición
de que la salida oficial es inglesa; el nombre de campo histórico
`original_en` no cambió. Cinco pruebas frontend pertinentes pasaron.

En la revisión inicial el revisor humano podía dejar constancia de las limitaciones y rechazar;
solo debe aceptar si puede confirmar todos los criterios, incluida la
discriminación y la respuesta desde la perspectiva de la persona. No se ha
marcado ningún criterio ni enviado una decisión en ese momento. Aceptar la revisión
perceptual **no** habilita el formulario de respuesta por sí solo.

### Contrato lingüístico anterior y diseño de identidad

Constatación técnica: la salida publicada para revisión ya es española
(`source_question_sha256`: `dfc677e97499e923517b72284b302b1c6713b3e23b746cd7d08080d294c7d71d`).
No se registró una aceptación lingüística humana. En modo real,
`manual_translation` rechaza incluso un texto idéntico; tras la revisión
perceptual se exige un terminal de `qwen_translation` validado y el origen
`supervised_qwen` en `translation_decision`. Solo `accept_for_this_technical_pilot`
desde `AWAITING_TRANSLATION_REVIEW` habilita `AWAITING_USER`.

**Diseño:** añadir un origen explícito `native_es_verified`
al contrato, sin emitir un terminal Qwen ficticio. Desde `AWAITING_TRANSLATION`,
tras una revisión perceptual aprobada y con política habilitada, el servicio
persistiría un borrador de identidad a partir de la pregunta oficial ya
persistida, sin aceptar texto sustitutivo. La declaración lingüística humana
se ligaría a sesión, ronda, hash de generación y hash del texto; se exigiría
igualdad exacta de bytes y hashes entre origen y texto para el usuario. El
borrador pasaría por la decisión humana existente, con origen visible y sin
llamada a modelos. Mantener Qwen obligatorio para las demás salidas reales.
Verificar con fixtures rechazo de hash/ronda divergente, igualdad de bytes,
ausencia de respuesta antes de decisión y preservación del campo original.

### Continuación tras una respuesta real

El flujo supervisado existente valida turno, ID y hash de Q1, guarda la
respuesta humana literal, actualiza la descripción española acumulada y crea
la operación esperada de interpretación E1 **sin iniciar el worker**. Tras
autorizaciones independientes se admitirían interpretación, CT2L, ranking y
reserva E1 y, después, se prepararía la evidencia para Q2. No hay respuesta
real aún y no se ejecutó ni preparó una inferencia posterior. La residencia
no forma parte de la publicación de Q1: para turnos futuros se distinguiría
un recibo de trabajo terminado del recibo de proceso cerrado, con vigilancia
del cgroup durante la espera. No se cambia el ciclo DQ56/StageLease.

## Aceptación funcional registrada e identidad ES activa

El propietario aceptó expresamente Q1 para continuar el piloto funcional, no
como validación científica. FastAPI registró la decisión desde su ruta interna
de revisión, en el snapshot de la sesión con alcance `functional_owner_only`,
ligada a generación, texto, panel y cuatro imágenes. No se marcaron como
aprobados los criterios de la rúbrica perceptual. La evaluación técnica
«ambigua» sigue siendo independiente.

El origen `native_es_verified` ya está implementado y desplegado. La ruta
interna prepara un borrador a partir del texto oficial persistido, sin recibir
un texto nuevo ni iniciar Qwen. Comprueba sesión, ronda, revisión previa y
hashes. La decisión lingüística conserva el flujo existente: exige confirmación
humana explícita y vuelve a comprobar igualdad exacta de texto y hashes antes
de pasar a `AWAITING_USER`. Las traducciones efectivas reales siguen exigiendo
`supervised_qwen`; las sesiones anteriores no requieren migración.

En la sesión real `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`, el
borrador de identidad se guardó en `AWAITING_TRANSLATION_REVIEW`, SHA-256
`149d64990ad30eaeb6ace4e4fe2ccae9ac7ab41c847d570c33fc48d3191546d5`. Un GET
posterior confirmó que E0/ranking/panel no cambiaron. Chromium verificó sobre
MapLibre la aceptación funcional visible, el botón **Confirmo que está en
español y quiero responder**, las cuatro fotos y diez candidatos; no hizo
peticiones de escritura. El formulario real sigue cerrado hasta ese clic. El
paso a `AWAITING_USER` se comprobó en una prueba aislada, no en la sesión real.
No se envió respuesta ni se ejecutaron modelos.

## Respuesta Q1 verificada y E1 pendiente de autorización

FastAPI devolvió la sesión real anterior en `LLM_INTERPRETATION` / `QWEN_E1`.
El evento 48 registra la respuesta humana a las 12:21:31.069 UTC del 23 de
noviembre. La operación de envío fue
`freetext-answer-e19f2b98-749b-469c-99f5-434d7d55b591`: su registro de
idempotencia coincide con el literal y el ID/hash de Q1. El recibo oficial
`24102f5d-20d6-4ed7-b5d7-a7a821d0c847`, la confirmación `native_es_verified`
y el turno contienen la misma pregunta. No hay terminal o ranking E1.

- Paquete privado: `.runtime/dq-integrated-e0/qwen-e1-d089b287-packet/`.
  `q1-to-e1-lineage.json` separa E0, Q1, respuesta, acumulación y transcripción
  con sus hashes. La pregunta es contexto del prompt, no una observación.
- Qwen textual CPU BF16: operación `d089b287-1faa-4376-9e8d-343206341307`,
  SHA-256 `7f952a39893c7e7c209e4e16b7f7b925cef528a26f8d1b1783fa49810a3057f0`;
  plan SHA-256 `6e33e67f20deadc4f3e76c3cad633606a5c794621f64039526ea0b110add74c9`.
  `SHA256SUMS` SHA-256 `32421494c651faf5c6d8a88b7e47987fb119563ebe79e4eace48b21b668c7f7c`.
  Presupuesto: una carga, una inferencia, sin reintentos ni fallback.
- Preflight preliminar `PASS`: snapshot Qwen verificado, imagen local ARM64,
  cgroup v2, 97.540.784.128 B disponibles, PSI `avg10` de 0,00 %, sin CUDA ajena,
  modelos Ollama ni deltas bloqueantes. Sin adquirir StageLease ni iniciar
  workers. El supervisor repite los controles vivos antes del único arranque.
- CT2L: hashes de checkpoint, CLIP, galería y configuración coinciden con E0;
  el código de supervisión `host` y `lifecycle` difiere del paquete histórico
  y sus hashes actuales se han registrado. No se sella todavía CT2L E1:
  FastAPI necesita el terminal Qwen real para emitir la consulta y su ID.
- El proxy de MapLibre devuelve el historial con la respuesta y el Top-10 E0;
  se conservan 253 candidatos y la reserva Top-20. Las cuatro fotos E0 siguen
  accesibles y sus bytes coinciden con los hashes, pero la respuesta de sesión
  ya no incluye el panel E0 como evidencia de la ronda activa. No se verificó
  el renderizado nuevo en Chromium.

Falta autorización expresa de Qwen E1 ligada a los hashes del plan y la
operación. CT2L E1 necesitará otra autorización tras sellarse. Q2 se preparará
solo después de completar y verificar E1; no se genera automáticamente.

## Interpretación Qwen E1 completada y CT2L pendiente

El propietario autorizó la operación Qwen E1 sellada. El supervisor repitió
el preflight y consumió el permiso de un solo uso. Qwen3-8B
`b968826d9c46dd6066d109eabc6255188de91218` realizó una carga y una
inferencia real en CPU BF16, sin reintentos, fallback, CUDA ni GT. El texto
conservó las pistas originales y la imposibilidad de identificar el estilo;
repitió el detalle de los soportales. No se corrigió la salida.

| Evidencia | Resultado |
|---|---|
| Carga, generación y pared del supervisor | 0,359 s; 48,132 s; 79,60 s |
| Memoria observada en una lectura viva | `VmHWM` del worker 15,026 GiB; `memory.peak` del cgroup 0,806 GiB hasta esa lectura, no pico final. El RSS incluye mapeos y no equivale a memoria cargada al cgroup. |
| Monitor de memoria | 95 decisiones, PSI reciente máximo 0,00 % global/local; sin I/O de swap, reclaim directo, OOM, avisos ni STOP |
| Cierre | Contenedor `exited`, código 0, PID 0, cgroup retirado y StageLease liberado con recibo |
| SHA-256 del texto | `fa8e4a8ab8dcf4f96baf0953ed6b1f91fcc84a39ae7b8f72c025cde1810f78dd` |
| SHA-256 del resultado y del terminal | `0c0108be7ec7a40af7485d67e4db071fe90eecbc058417ed4b9c59e3647e1400`; `afce69f863dae52ba2de1a4ba37b837ef6f72fa009ce76176ebcbed9746f7514` |

FastAPI admitió el terminal y emitió los eventos 49–50. El contrato frontend
validó la respuesta real del proxy de MapLibre: `CT2L_E1` pendiente, Q1
respondida, Top-10 E0 intacto y ninguna Q2. No se verificó en navegador.

CT2L E1 está preparado para una autorización independiente: operación
`f730b0ec-18bd-444a-9701-993c0250134b`, SHA-256 de la operación
`b9829f80eeae6db80ae1f209a31b89e0671b4c9099499363a464fe26da2214dc` y del plan
`470ad20c34b81ad0fd960cf7bb05c6294882c0a54345b8fac40a1feef633dcd4`.
El paquete `.runtime/dq-integrated-e0/ct2l-e1-f730b0ec-packet/` liga la consulta
al terminal real Qwen y fija la galería `madrid-50m` de 253 candidatos, sin GT.
Preflight preliminar `PASS`, sin adquirir el lease ni arrancar CT2L. La
comparación E0/E1 y la preparación de Q2 siguen pendientes.

## Ranking CT2L E1 publicado y panel Q2 en revisión

La operación real `f730b0ec-18bd-444a-9701-993c0250134b` ejecutó una única
recuperación exhaustiva tras superar el preflight vivo bajo StageLease. Usó
la interpretación Qwen E1 literal, el mismo checkpoint, CLIP, configuración
y galería de 253 candidatos de E0. Sin GT, reintentos ni fallback.

- Ranking E1 de 253 filas: SHA-256
  `20d02560bf8107a554a0e11ebd12875e6fb26cd3a6d60d72e3c7878c4fb6fdb4`;
  reserva Top-20 SHA-256
  `e85b1e7e83b0e69e5b3d95365385a39008f1e76c79ee76f1b8a5e9fbdaa698c3`.
  Comparación de los 253 candidatos, con posiciones y cosenos, en
  `.runtime/dq-integrated-e0/ct2l-e1-f730b0ec-packet/comparison-e0-e1.json`.
- Top-1: `R0006_C0014` → `R0013_C0013` (sufijos del catálogo 50 m).
  Los centros están separados 354,13 m (Haversine), no es error geográfico.
  Top-10: cinco candidatos en común, cinco entradas, cinco salidas;
  Jaccard@10 = 5/15 = 0,3333. Suben 128 candidatos, bajan 116 y 9 conservan
  puesto. Los cosenos usan la misma escala, pero con dos consultas distintas:
  sus diferencias no estiman confianza ni acreditan mayor precisión.
- El cálculo CT2L reportó 281,36 ms, incluidos 280,12 ms de codificación.
  El supervisor tardó 26,46 s de pared. En 16 muestras se observaron máximos
  de 4.736,38 MiB de `VmHWM` por proceso y 4.613,66 MiB en `memory.peak` del
  cgroup hasta la última muestra, no VRAM. Exit 0, cgroup retirado, sin procesos
  CUDA residuales y StageLease liberado con recibo.
- FastAPI admitió el ranking y el Top-20 E1, sin tocar E0. El contrato del
  frontend consume ambos rankings y registra Qwen y CT2L como completados.
  Las cuatro fotos E0 conservan sus hashes. Firefox headless verificó E1
  seleccionado al abrir, cambio E1 → E0 → E1, diez resultados por ronda,
  el literal de Q1 respondida y cuatro imágenes E1 decodificadas. No se
  verificó WebGL ni se encontró Chromium local. Los eventos de finalización
  se comprobaron por API; el navegador muestra el siguiente estado de revisión.

**Q2 no generada.** Se conservó el historial literal de Q1 y su respuesta y
se preparó el panel vigente desde la caché local de Mapillary, sin red: puestos
1, 2, 3 y 14 del Top-20 E1. El preprocesador oficial en CPU obtuvo 4.025 tokens,
`pixel_values=[15096,1176]`, sin cargar pesos ni generar. FastAPI admitió el
panel en `AWAITING_PANEL_REVIEW`, SHA-256
`7a92e1cdafdf272aebef682608683b59b4a280624792571213ccfea07fd0b380`.
Antes de emitir una operación Q2 se requiere la revisión humana del panel.
El CLI CPU utilizado para Q1 también valida explícitamente `E0` y el nombre
`dialoguevpr-q1-*`; hay que extender y verificar ese alcance para E1 antes
de sellar el plan CPU de Q2. No se creó una aprobación, UUID ni plan de Q2.

## Panel E1 aceptado y plan Q2 sellado sin inferencia

El propietario aprobó únicamente el panel E1 de esta sesión en la conversación.
Se comprobó la identidad del último informe, los cuatro IDs Mapillary y los
bytes servidos por FastAPI y por Vite. El `POST /panel-reviews` persistió la
declaración con esa procedencia, sin clic en la sesión real y sin autorizar
inferencia. El identificador de contenido del panel revisado es
`7a92e1cdafdf272aebef682608683b59b4a280624792571213ccfea07fd0b380`.
El SHA-256 del panel ya aprobado, que incorpora el recibo, es
`3329d33252dba4be3a730b72e970e75c3fede56d7c2d12747aba770967b38091`.
El SHA-256 canónico de la decisión persistida es
`2a01443e5f65c99b6e6ae105699adf0145f82e473cb788ab747e461743de9a3c`.

| Vista | ID Mapillary | SHA-256 de la foto |
|---|---|---|
| I1 | `432018555429598` | `59de94dde02840e26be356903a2c6c949668bb6104a4a9e890082f9f26d0ff26` |
| I2 | `1808890773347306` | `a1529cf83a7b820de21034dae23890ab961a7643ae591212f069ce46ced414b8` |
| I3 | `2389661497909212` | `e6782c0d6c51b5f15be40af0d7ee2eda1ff2845886f5baf5c6cbcb4c8bd81430` |
| I4 | `284824823192165` | `97a4c4ba5cc2c347c5b4749f3e638fe1c2403c64e1dd9f61e4027356bb021c85` |

FastAPI está en `DQ_SUPERVISED_PENDING` / `DQ_E1`. El frontend no enviaba
la petición si faltaba la declaración y avisaba mediante un *toast* global
detrás del diálogo modal. Se marca el campo como obligatorio y se muestra
la validación en el propio control. El ID del POST usa el helper existente
para que la falta de `crypto.randomUUID` no interrumpa el evento. Se conservó
el endpoint y el tratamiento de la respuesta. Firefox comprobó el POST y
la transición con una fixture aislada; en la sesión real, solo GET: cuatro
fotos decodificadas, ranking E1 y aviso de autorización pendiente. No se
certificó WebGL en headless.

- Operación `eae2a510-9e87-4839-a61a-8df0330c744d`, SHA-256
  `e45d5f58984a7698df2fb8e2f730f5d7419ea1b8c3f01b5c9c7fc1a96132cd7e`.
- SHA-256 del plan canónico:
  `59aea6fce3a6e028fb7544b6f21a294c38576c864825aa0324c2323cecca9330`.
- Evidencia privada: `.runtime/dq-integrated-e0/dialoguevpr-q2-eae2a510-9e87-4839-a61a-8df0330c744d/`.
  Contiene `panel-review.receipt.json`, `q2-lineage.json`, `packet/plan.pending.json`,
  `preflight.cpu.json` y `SHA256SUMS` (23 archivos). El historial nativo conserva
  descripción, Q1 oficial y respuesta humana literal. Qwen E1 se vincula por su
  terminal y por su coincidencia literal con la consulta CT2L E1, no como
  observación adicional en el prompt DQ. E0 y ambos rankings quedaron intactos.
- Lanzador común E0/E1/E2: valida conteo y hashes de respuestas humanas y
  reconstruye la solicitud para exigir coincidencia exacta. Conserva checkpoint,
  CPU BF16, SDPA, sandbox sin CUDA, StageLease y guardas de memoria. El plan
  permite un lanzamiento, sin reintento ni fallback.
- Preflight `PASS_NO_INFERENCE`: 97.305.182.208 B disponibles, límite de
  cgroup de 32 GiB, worker `--validate-only`, cuatro shards comprobados por
  hash, sin cargar pesos ni generar. El preprocesado oficial verificó 4.025
  tokens y `pixel_values=[15096,1176]`. 23 pruebas Python aprobadas, 2 omitidas;
  5 pruebas frontend aprobadas y compilación Vite correcta.

No existen generación, terminal ni autorización de inferencia Q2. El
supervisor debe repetir el preflight bajo StageLease tras recibir una
autorización independiente ligada a esta operación y este plan.
