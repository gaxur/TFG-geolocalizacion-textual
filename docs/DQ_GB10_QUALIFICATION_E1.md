# Calificación GB10 y perfiles visuales E1

Se conserva `FLEX-CPU-CONCISE-01` como candidata de CPU BF16/SDPA.
E1 redujo generación un 65,79 % con un TTFT de 129,47 s. Es un solo
par de desarrollo. La revisión ciega permanece pendiente y los controles
E0/E2 concisos quedan disponibles. [Resultado E1](DQ_FLEX_E1_MULTIVISUAL.md)

## Revisión dirigida de calidad

| Dimensión | E1 conciso | Q2 histórico |
|---|---|---|
| Pertinencia | Pregunta por un edificio de la calle. El tipo o función del edificio podría aportar detalle | Pregunta por el pavimento de la plaza, un rasgo de la escena descrita |
| Discriminación | «What kind of building» deja abierto si se pide función, estilo o material. La separabilidad entre candidatos queda por comprobar | Las opciones de pavimento concretan un contraste. Baldosa o adoquín describen formato y piedra u hormigón describen material, por lo que pueden coexistir |
| Novedad | La descripción ya menciona una esquina de ladrillo con balcones de hierro a la izquierda. El nuevo dato potencial es la función. Q1 ya preguntó por la arquitectura del lado derecho | El pavimento todavía no se había descrito |
| Orientación | El original sigue una calle hacia una plaza y usa izquierda y derecha. La pregunta omite esa referencia y las fotos usan ejes distintos | Usa como referente el pavimento de la plaza. Puede quedar ambiguo si hay más de una superficie |
| Facilidad de respuesta | La formulación puede pedir una tipología que el testigo desconoce. La respuesta anterior ya declaró incertidumbre sobre el estilo arquitectónico | Una respuesta descriptiva o de incertidumbre es viable. Algunas alternativas pueden ser difíciles de distinguir en imágenes |
| Idioma | Inglés con historial español | Español |
| Contrato | Una principal y ninguna aclaración. Forma válida | Una principal y una aclaración opcional sobre el mismo pavimento. Forma válida |

La comparación favorece provisionalmente la novedad y la concreción de Q2.
La calidad, el fundamento visual y la capacidad discriminativa siguen
pendientes de la revisión independiente. [Ficha ciega existente](../.runtime/dq-flexible-concise-01/E1/blind-review/revision.html)

Se congeló la propuesta `FLEX-ES-CONCISE-01` con instrucción explícita de
español aunque las etiquetas del panel estén en inglés. Su huella de mensaje
es `40473a58dacb210db8ca5f0b2798a2f4fd318da5abe93d0e0eea79f2b28bc873`.
Una condición de publicación exige confirmación de español en la revisión
dirigida. Un filtro léxico conservador puede derivar casos dudosos a esa
revisión. La preferencia del prompt no garantiza el idioma del modelo
y el control de publicación evita una inferencia adicional. Se conserva
el texto nativo y se registra abstención si no se valida. El ensayo
técnico GPU usa el mensaje E1 ya medido para aislar el efecto del dispositivo.
[Propuesta ES](../.runtime/dq-gb10-qualification-e1-v1/spanish-prompt.proposal.json)

## G1 detenida por DQ56

La única ejecución G1 `a9a11a6f-6bdf-4175-976b-872e6037938a`
pasó el preflight de lanzamiento. El worker verificó el SHA-256 del
primer shard y alcanzó el hito de **32 de 729 tensores** durante la
copia progresiva CPU→CUDA. Después, DQ56 aplicó
`host_psi_stall_above_isolated_limit` a los **23,757 s** de la primera
muestra de supervisión. El intervalo fue de 1,026 s, con **25.410 µs
`some` y 25.378 µs `full`** de PSI global de memoria. El máximo permitido
para el pulso aislado era 2.000 µs. Los contadores se solapan y se
registran por separado. En la muestra del STOP, PSI `avg10` era 0,00 %,
sin deltas de PSI local, reclaim directo, swap u OOM.

El shard activo fue `model-00001-of-00004.safetensors`. El último
tensor confirmado por el hito 32 corresponde a
`model.layers.2.self_attn.k_proj.weight`. La granularidad del log
deja el tensor activo entre los ordinales 33 y 64
(`model.layers.2.self_attn.o_proj.weight` a
`model.layers.5.self_attn.k_proj.weight`). El resumen conserva la lista
completa en orden. La traza carece de identificación por tensor y
bloque. El PSI es global y establece el motivo de parada. Su origen
concreto queda sin atribuir.

| Métrica | Observación G1 |
|---|---:|
| Primera muestra a STOP | 23,757 s |
| Escritura de aprobación a terminal | 41,867 s |
| Guardia DQ56 | 24 OK, 0 avisos, 1 STOP |
| RAM disponible mínima | 84,49 GiB |
| Cgroup `memory.current` máximo muestreado | 3,49 GiB |
| RSS máximo observado del PID, `VmHWM` | 3,84 GiB en 95 lecturas |
| PSI global `avg10` del postflight inicial | 0,18 % |
| PSI global `avg10` tras reconciliar | 0,00 % |
| RAM disponible mínima tras reconciliar | 91,15 GiB |

El worker, terminado por SIGTERM, quedó sin PID activo. El postflight
inicial retuvo StageLease por PSI global de 0,18 %, superior al límite
del 0,10 %. La reconciliación acreditó la retirada del cgroup y
liberó StageLease. El terminal original permanece en `STOPPED_MEMORY`
y el recibo de liberación posterior queda separado. La parada impidió
generar el recibo de tiempos CUDA, construcción meta, verificación por
shard, transferencia y asignador. Quedan sin medir también el estado
de RoPE, la carga completa y la memoria CUDA restante. No se ejecutaron
forwards, generaciones ni reintentos.

[Resumen y rango de tensores](../.runtime/dq-gb10-g1-executable-v1/summary.json) ·
[Traza de DQ56](../.runtime/dq-gb10-g1-executable-v1/dq56-control/monitor.jsonl) ·
[Log del worker](../.runtime/dq-gb10-g1-executable-v1/dq56-control/worker.log) ·
[Terminal original](../.runtime/dq-gb10-g1-executable-v1/inbox/terminals/a9a11a6f-6bdf-4175-976b-872e6037938a.json) ·
[Recibo de liberación](../.runtime/stagelease/f1328e80d7bbd23682ad674d22858a757e3b52ec9980ab8279fa450ad33032eb.release.json)

G2–G4 siguen condicionadas a una carga estable. Si se autoriza una
calificación posterior, registrar antes de cada copia el shard, la
clave y el rango de bytes, junto con tiempos por fase y muestras
periódicas del asignador. Así se podrá distinguir qué hacía el worker
cuando actuó DQ56. Esta ejecución no autoriza repetir la carga.

## G0 ejecutada y G1 preparada

G0 `47daed8a-b22d-4ffd-b399-88c31b46b317` terminó con
`SUCCEEDED` en una única ejecución. La GB10 anunció capacidad 12.1,
PyTorch 2.11.0+cu130 y CUDA 13.0. La SDPA causal BF16 produjo los valores
esperados. El runtime tardó 677,25 ms en preparar CUDA y la SDPA
midió 4,03 ms por eventos CUDA. La sonda completa en el worker duró
907,49 ms. El pico del asignador fue 144,5 KiB asignados y 2 MiB
reservados. Tras liberar tensores quedaron 0 B asignados.

DQ56 marcó cuatro muestras `OK`, sin deltas de PSI, reclaim directo,
swap u OOM. La RAM disponible mínima observada fue 90,24 GiB y el
máximo muestreado de `memory.current` fue 454.402.048 B. El worker salió
con código 0, se acreditó la retirada del cgroup y se liberó StageLease.
La sonda confirmó el camino CUDA BF16/SDPA sin abrir pesos.
[Recibo G0](../.runtime/dq-gb10-g0-executable-v1/execution/receipt.json) ·
[Monitor DQ56](../.runtime/dq-gb10-g0-executable-v1/dq56-control/monitor.jsonl) ·
[Terminal G0](../.runtime/dq-gb10-g0-executable-v1/inbox/terminals/47daed8a-b22d-4ffd-b399-88c31b46b317.json)

G1 queda limitada a una carga y liberación del checkpoint oficial,
con 300 s de límite, cero forwards y cero generaciones. El worker
construye en meta, verifica SHA-256 de cada shard en el descriptor
que abrirá mediante safetensors, y transfiere desde ese mapeo al
destino BF16 preasignado por bloques de hasta 64 MiB. Registra el
mismo almacenamiento CUDA directamente como parámetro. Mantiene
un shard abierto cada vez, sin un `state_dict` completo en CPU.
Los 64 MiB limitan cada copia, no la asignación de destino por tensor
ni la memoria del driver. Verifica 729 tensores, 728 renombrados y
tres buffers RoPE FP32 reconstruidos. El recorrido CUDA con pesos
y su estabilidad quedan por medir.

Dos fixtures CPU probaron mapeo por descriptor, asignación por
bloques y rechazo de hash o dtype incorrectos. El preflight real
de G1 pasó el aislamiento DQ56 y `PASS_NO_CUDA` con 90,66 GiB de RAM
mínima, PSI avg10 de 0,00 % y cero deltas bloqueantes. Solo leyó
metadatos y cabeceras del checkpoint.

- UUID G1 `a9a11a6f-6bdf-4175-976b-872e6037938a`.
- SHA-256 canónico del plan ejecutable G1
  `d89c55f5351e2bd30d4c4dfb015f157a4472ebe2fee9a045dc453965b632516c`.
- Requiere autorización explícita con esa huella y caducidad, más
  un preflight fresco al reclamar StageLease.

[Plan G1](../.runtime/dq-gb10-g1-executable-v1/packet/plan.json) ·
[Preflight G1](../.runtime/dq-gb10-g1-executable-v1/preflight.json)

## Preparación del worker G0

El worker dedicado pasó `--validate-only` dentro del aislamiento real
de DQ56. DQ53 conserva el preflight al reclamar StageLease, el armado
tras acreditar el cgroup y el postflight con retirada del cgroup.
El terminal específico de G0 exige un recibo técnico ligado a plan,
ejecución y cgroup. Se comprobaron vía fixtures el éxito, recibo
divergente, STOP de memoria, retención del lease sin retirada acreditada
y rechazo de la aprobación con la huella del borrador. Pasaron 16
pruebas y se omitió la histórica de H27.

- UUID `47daed8a-b22d-4ffd-b399-88c31b46b317`.
- SHA-256 canónico del plan ejecutable, para `plan_sha256`
  `71ea2e4bdc461984000cc50ce9772f76136e9a613841c603ec81d35b6f719559`.
- Preflight `PASS_OFFLINE` y worker `PASS_NO_CUDA`. RAM disponible mínima
  90,81 GiB, PSI avg10 0,00 % y sin deltas bloqueantes observados.
- Una sonda, 30 segundos, máximo de 64 MiB de tensores y cero cargas,
  forwards visuales o generaciones. Pendiente autorización expresa
  con caducidad y vinculada al UUID y huella ejecutables.

[Plan ejecutable](../.runtime/dq-gb10-g0-executable-v1/packet/plan.json) ·
[Recibo de preflight](../.runtime/dq-gb10-g0-executable-v1/preflight.json)

## Plan de referencia y comprobaciones iniciales

**DQ-GB10-QUAL-E1-01, G0.** Sonda de un único proceso sobre tensores sintéticos
BF16 y SDPA. Su finalidad es comprobar enumeración de GB10, ejecución real
del kernel, sincronización y liberación. Presupuesto propuesto de 30 s,
hasta 64 MiB de tensores de prueba y cero cargas del checkpoint, forwards
visuales y generaciones. La memoria del contexto CUDA se mide aparte.
La calificación con el panel real de cuatro imágenes sigue a G0.

| Identidad | Valor |
|---|---|
| UUID | `47daed8a-b22d-4ffd-b399-88c31b46b317` |
| SHA-256 del fichero de plan | `5f7e67faffe789266822439598da1feb2fbb7850bf23ef8181f1dfc9130608d6` |
| SHA-256 canónico del plan | `105ac91bf4aeebbaf90aa929d150607ea7e0782456e6126647909e3d94150d5c` |
| SHA-256 del preflight | `ac0eba03b58467da64a537181eae5e2606cfd4a949c4c9f3920c96bff61a4fb0` |
| Solicitud E1 de cuatro imágenes | `7d3a4b482de2ede207bd97dada9b6f33bb55ead80eb78b8d5917499541fd31dc` |

Preflight offline conforme. ARM64, GB10 12.1, driver 580.173.02,
PyTorch 2.11.0+cu130, CUDA de compilación 13.0 y Transformers 5.9.0.
El aislamiento DQ56 pasó su sonda systemd. Cinco muestras observaron
90,08 GiB de RAM libre mínima, PSI avg10 0,00 %, cero deltas bloqueantes
y ausencia de cargas ajenas detectadas. StageLease se observó libre.
El processor oficial reprodujo 4.044 tokens de entrada y los cuatro grids
de E1. PyTorch quedó sin inicializar CUDA. G0 requiere cerrar un worker
dedicado con recibo técnico y comprobar offline su conexión al supervisor
DQ56 y al postflight de StageLease. Después requiere autorización única
con caducidad ligada a la huella del plan ejecutable y preflight fresco
bajo StageLease. [Plan offline](../.runtime/dq-gb10-qualification-e1-v1/plan.pending.json) ·
[Preflight completo](../.runtime/dq-gb10-qualification-e1-v1/preflight.json)

### Carga progresiva y orden de calificación

Los intentos CUDA supervisados se detuvieron por PSI global con reclaim,
por PSI repetido o por swap durante transferencia. La carga CPU→CUDA
había completado 729 pesos mapeados en CPU antes de uno de los STOP.
La directa secuencial quedó en 148/729 y otra directa en 206/729.
Estas trazas justifican probar un patrón de asignación distinto.
La atribución al allocator, al driver o a otra actividad del host
sigue sin establecerse. [Cierre técnico anterior](DQ_Q1_GB10_TECHNICAL_CLOSURE.md)

La comprobación de cabeceras y modelo en `meta` encontró los 729 tensores
BF16 de cuatro shards, con formas exactas y sin parámetros compartidos.
El renombrado oficial fijado de Transformers transforma 728 claves
y conserva una. El modelo en meta declara 728 parámetros BF16 y uno
FP32. El loader debe adoptar el dtype verificado de cada tensor de
origen y comprobar los 729 en destino. Tres buffers RoPE FP32 quedan
fuera de los shards y se reconstruyeron en CPU a partir de la configuración
fijada. Un fixture safetensors BF16 pequeño comprobó que `assign=True`
conserva el almacenamiento mapeado en CPU. El fixture no acredita
asignación ni ahorro en CUDA.

| Etapa | Acción y condición de avance |
|---|---|
| G0 · Runtime | Sonda sintética BF16/SDPA. Registrar versión, capacidad efectiva 12.1, arquitecturas del build, resultados finitos, sincronización, memoria, salida y retirada de cgroup |
| G1 · Carga | Una carga y liberación. Construcción en meta, safetensors mapeado en CPU, renombrado verificado y transferencia sin staging de todo el modelo. Procesar un shard a la vez y liberar referencias de CPU tras asignar el destino. Medir progreso por bytes e identidad de parámetros y buffers. Validar cero tensores meta al final |
| G2 · Visión | Usar cuatro JPEG de E1. Medir processor CPU, transferencia y forward visual por separado. Acreditar orden, grids, formas y embeddings finitos |
| G3 · Prefill y primer token | Medir primer forward multimodal con logits del último token y KV. Separar visión, inyección de embeddings y decodificador textual. Confirmar posiciones multimodales, memoria y TTFT en el streamer |
| G4 · Generación | Continuar desde el primer token hasta EOS, límite 1.024 y raw íntegro. Comparar calidad y TTFT con CPU E1 |

Si G0 supera la sonda, preparar un worker con G1–G4 en el mismo
intento y con alcance completo autorizado de antemano. Cada transición
pasa los controles de identidad y recursos y cualquier STOP aborta el
resto. G2 se mide dentro del primer forward de la misma llamada a
`generate` que alcanza G3 y continúa a G4. Usar hooks sobre el encoder
visual y el decodificador fijados para evitar un forward o prefill de
calentamiento que altere TTFT. El supervisor retiene el mismo StageLease
durante toda la ejecución y exige liberación al cierre. Una autorización
solo para G1 termina al descargar el modelo. G1–G4 quedan en preparación.

Para los shards safetensors, `safe_open` sustituye el patrón
`torch.load(mmap=True)` de CrossText2Loc. Transferir cada tensor BF16 desde
su vista mapeada a su almacenamiento CUDA y asignar ese almacenamiento
al destino meta evita una segunda copia explícita del parámetro en el
modelo. La DRAM unificada no garantiza transferencia sin copia ni
liberación inmediata de páginas o del allocator. Antes de calificar G1
se exige un fixture del loader y una prueba de paridad con la ruta fijada.
No se cambia DQ56 ni StageLease. Cada paso requiere alcance autorizado y evidencia de
conformidad antes de avanzar. [Asignación en PyTorch](https://docs.pytorch.org/tutorials/recipes/recipes/module_load_state_dict_tips.html) ·
[Memoria unificada GB10](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html)

Instrumentar con reloj monotónico para pared y eventos CUDA para tramos
GPU. Medir por separado la preparación CPU, la copia a dispositivo,
el forward visual, el forward del decodificador dentro del prefill y
el TTFT total hasta el streamer. Registrar tanto prefill multimodal
inclusivo como textual para distinguir costes anidados. En generación
medir el tramo posterior al primer token, tokens/s, razón de parada,
RSS, memoria de cgroup y asignador CUDA, PSI, reclaim, swap y OOM.
Añadir número de interrogativas, calidad, discriminación, cobertura,
redundancia y facilidad de respuesta. [Interfaces Qwen2.5-VL](https://huggingface.co/docs/transformers/en/model_doc/qwen2_5_vl)

## Perfiles multivisuales

Los cinco perfiles están sellados a partir de E1 con enlaces de candidato
a fotos y SHA-256 de entradas. Los perfiles B a E reproducen el orden de
grids y el conteo por imagen del inventario original. Se mantienen 39 JPEG
distintos. C10 aporta tres vistas. El panel de 39 imágenes conserva
cobertura parcial explícita. SHA-256 del fichero de perfiles
`4da709a94fd7d84c90665b194d79e104fc56820024dd41ddfc9c1308e7ff2e9e`.
[Perfiles y correspondencia](../.runtime/dq-multivisual-profiles-e1-v1/profiles.json)

| Perfil | Presentación | Imágenes | Visuales | Total |
|---|---|---:|---:|---:|
| A | 4 × 1, control E1 | 4 | 3.774 | 4.044 |
| B | Top-10 × 1, máximo 560 px | 10 | 2.720 | 3.131 |
| C | Top-10 × hasta 4, máximo 448 px | 39 | 6.928 | 7.600 |
| D | Top-10, mosaico por celda de 672 px | 10 | 5.760 | 6.435 |
| E | Top-10 × hasta 4, resolución de caché | 39 | 38.983 | 39.655 |

Las fotos individuales tienen alias como `C07-F2` y se envían agrupadas
por candidato. El mosaico registra cada baldosa en orden por filas
y rellena con gris la cuarta posición de C10. Las huellas del tensor
visual y de IDs fijan lo que entregó el processor. El worker actual
solo admite cuatro imágenes. La validación del processor comprueba
empaquetado y posiciones. La compresión y la interpretación de varias
vistas por candidato siguen pendientes de un ensayo.

| Celda exterior | Distancia foto B a superficie | Revisión prioritaria |
|---|---:|---|
| C02 | 51,5 m | Las vistas combinan calles y plaza. Confirmar el tramo de celda visible antes de usar la primera foto |
| C07 | 7,7 m | La primera vista es de calle y otra es panorámica. Verificar qué rasgos del mismo candidato se conservan entre encuadres |
| C08 | 14,6 m | Hay tomas diferentes de una plaza y sus bordes. Confirmar qué vista muestra la superficie y no solo el entorno amplio |
| C09 | 8,7 m | Revisar solapamiento de recorrido con C03, incluida una perspectiva del mismo eje que puede repetir evidencia |
| C10 | 31,1 m | Tres vistas exteriores únicas, con fachadas y encuadres parciales. Confirmar su relación con la celda antes de preguntar |

El cribado anterior documenta geometría aproximada y revisión de contacto.
Para juzgar visibilidad efectiva, pedir evidencia visible vinculada a la
celda y marcar incertidumbre sin introducir GT. Esta comprobación es
especialmente relevante para B, donde una única vista representa cada
celda. [Hoja de contacto](../.runtime/dq-flex-multivisual-10x4-e1/panel-contact-sheet.jpg)

Orden propuesto tras la revisión ciega. Calificar primero GPU con A.
Después validar B con panel y contexto E1, y C con las primeras fotos
fijadas y el orden intacto. Los brazos A, B y C cambian tanto el número
de vistas como su resolución. Sus diferencias se atribuyen al perfil
completo. Para comprobar agrupación, revisar a ciegas
si las aclaraciones comparten referente y si dos vistas compatibles
aportan evidencia complementaria sin que el modelo las trate como
ubicaciones independientes. Registrar errores de atribución y cobertura.
D queda para contrastar la compresión si C aporta evidencia. E queda
como perfil secundario de alto coste. Ningún perfil generó preguntas
en esta fase.

El contraste geométrico con el inventario E1 volvió a calcular un campo
horizontal hipotético de 60°, 90° y 120°. A 60°, las primeras vistas
de C02 y C10 quedan fuera de la celda, mientras C07-F1, C08-F1 y C09-F1
la intersectan. C02-F2 y F4 mantienen intersección a 60°, aunque están
más lejos. C07-F3 es panorámica. C08 conserva intersección en sus cuatro
vistas. C09-F3 y F4 dependen de un campo más ancho. Las tres vistas de
C10 dependen de un campo de 90° o superior. Son comprobaciones de
sensibilidad geométrica. La visibilidad efectiva en píxeles requiere
aprobación dirigida antes de ejecutar C.

Se conservan separados el prompt histórico con razonamiento completo,
`FLEX-CPU-CONCISE-01` y `FLEX-ES-CONCISE-01`. El histórico sigue
siendo candidato en GPU si cumple el presupuesto interactivo. La
comparación CPU/GPU mantendrá fijo el prompt dentro de cada par.
El resultado de E1 sigue pendiente de revisión ciega de calidad.

La arquitectura preferente conserva Flexible con hasta tres iteraciones.
Cada respuesta conjunta actualiza una vez Qwen textual y CT2L. Top-10 y
hasta cuatro fotos quedan como configuración candidata. Se conserva
Top-50 para el reranker, con verificación OSM en `source.osm`,
Qwen3-VL-8B con dos o cuatro fotos y puntuaciones CT2L, OSM y VLM
separadas. Batch queda condicionado al presupuesto interactivo.
El GT se reserva para evaluación.
