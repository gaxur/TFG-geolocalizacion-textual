# DQ-PILOT.38 — Resultado real del tercer intento Qwen E0

## Resultado: FAILED durante la carga, por PSI reciente

El usuario autorizó exclusivamente el intento
`qwen-e0-attempt-3-e22638ec-a5e1-42c2-8750-674e16f1f974` de la sesión
`dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97`. Se comprobaron los tres
hashes autorizados y la política B exacta; el lanzador se invocó **una sola vez**.
Se mantuvieron código, prompt, generación, umbrales, timeout y aislamiento.
No hubo retry, fallback, descarga, red del worker, GT, CT2L ni DQ-Pilot.

Preflight vivo PASS. Comenzó la carga real en CUDA de
`Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`, pero B activó STOP por
**PSI reciente global del host**. Último progreso registrado: **155/399 elementos,
39 %, tiempo parcial del cargador 00:46**. No es porcentaje de memoria ni tiempo
definitivo de carga. **No existe salida E0 ni inferencia completada.**
`REAL_QWEN_E0_EXECUTED` y finalización correcta de Qwen E0 no se declaran.

## Secuencia y medidas reales

Fechas UTC del **2026-11-20**; muestras con relojes UTC/monotónico y fin de lectura.
Los contadores se muestrean, no se leen atómicamente. Logs de progreso con buffer:
el timestamp de su volcado no equivale al instante de cada elemento cargado.

| Evento / métrica | Valor |
| --- | --- |
| Preflight vivo, 3 muestras | 18:16:47.202585–18:16:49.302390; PASS |
| MemAvailable preflight | 92,218–92,237 GiB; sin CUDA compute ni Ollama residente |
| Inicio del contenedor | 18:16:49.512932186 |
| Primera muestra con CUDA del worker | 18:17:00.823702, PID 2606540 |
| Última muestra aceptada | 18:17:46.729540 |
| Muestra STOP | 18:17:47.273588; fin de lectura 18:17:47.306877 |
| Intervalo desde la muestra anterior | 0,544049 s |
| Fin del contenedor | 18:17:50.739086038, ExitCode 137, OOMKilled=false |
| Duración del contenedor | 61,226 s |
| Duración total del lanzador | 71,503 s, incluida validación/preflight/parada |
| Timeout 360 s | No alcanzado |
| Muestras durante la fase | 106, incluida prestart y muestra STOP |
| MemAvailable mínima observada | 67,554 GiB, superior al gate de 40 GiB |
| RSS máximo muestreado del worker | 8,553 GiB, inferior al gate de 32 GiB |
| `memory.current` máximo muestreado del cgroup | 8,307 GiB |
| MemAvailable postflight | 91,355 GiB |
| Comprobación posterior del operador | 91,406 GiB; CUDA compute vacío/PID del worker ausente |

Carga definitiva, inferencia y pico allocator CUDA: **no disponibles**. El worker
fue detenido dentro de `from_pretrained`, antes de persistir tiempos de carga,
`worker-telemetry.json` y `worker-release.json`. No se sustituyen esos tiempos por
duración del contenedor ni se presenta RSS como pico CUDA.

## Condición STOP y episodios B

Ventana reciente real: referencia **18:17:37.380265**, duración **9,893319 s**.

| Señal | Delta de totales | PSI reciente | Umbral |
| --- | --- | --- | --- |
| Host some | 56.866 µs | **0,574792 %** | ≥0,10 % → STOP |
| Host full | 56.862 µs | **0,574752 %** | ≥0,10 % → STOP |
| Cgroup some/full | 0/0 µs | 0/0 % | Sin incremento observado |

Se reproduce exactamente `100 × delta_total_us / elapsed_us`, con los extremos
reales de muestras dentro de 10 s. `avg10` seguía en 0 para host/cgroup: el STOP
procede de totales recientes, no de avg10 ni de una confusión porcentaje/fracción.

En el mismo intervalo observado, reclaim directo global `pgscan_direct=+67` y
`pgsteal_direct=+67`; swap-in/out y OOM global permanecen sin incremento. Los
contadores válidos de reclaim/swap/OOM del cgroup y swap ocupado permanecen cero.
Scan/steal son dos contadores distintos, no 134 páginas sumadas.

**Episodios de vigilancia: 0.** La señal PSI supera un gate inmediato antes de
evaluar la excepción de primer reclaim; B no autoriza vigilancia con PSI excedido.
El fallo permanece latched en postflight aunque posteriormente el host se recupere.
El contador PSI global no identifica por sí solo al causante; cgroup cero tampoco
descarta presión relacionada con CUDA unificada. No se atribuye causalidad.

## Terminación, liberación y sesión

Contenedor propio: `dq-pilot38-qwen-e0-e22638ec-a5e1-42c2-8750-674e16f1f974`.
ID `69fb09ae2a8a4e59cbd8bfe0df09e3763c56a4f45055f2c0473f855b05e21815`.
Inspección: red `none`, restart `no`, `Running=false`, `Restarting=false`, PID 0.
Postflight y verificación posterior del operador confirman CUDA compute vacío
y ausencia del PID 2606540. No se modificaron contenedores ajenos.

- `container_termination_verified=true`.
- `cuda_release_observed=true`.
- `worker_release_verified=false`: no registro interno Torch, no se inventa.
- `resource_release_verified=false`, `policy_compliant=false`, `verified=false`.

El release global falso **no indica contenedor aún vivo**: conserva el STOP y la
falta de evidencia interna Torch. Intento cerrado mediante reserva exclusiva,
claim y terminal FAILED; aprobación no reutilizable. No cuarto intento preparado
o autorizado. Los archivos históricos pending/aprobación no se editan para
alterar sus flags inmutables; la reserva/terminal acreditan su uso y cierre.

Sesión original intacta byte por byte: `waiting_authorization/QWEN_E0`, sin ranking.
SHA bytes `6e5987ca08037f4e2022a33b9b3da2e740741897dc42f07178f8028927811188`.
La descripción y su SHA permanecen originales. El flag durable histórico
`gpu_used=false` no describe el intento separado, que sí inició CUDA/carga.
Intentos FAILED 1 y 2 y todo el código/paquete autorizado conservan hashes.

## Evidencia y siguiente paso

Paquete original intacto:
`/tmp/opencode/dq-pilot38-qwen-e0-20261120T180859Z/pending/`.
Hashes exactos: [preparación DQ38](DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md).
En el directorio padre: aprobación/evidencia del operador, invocación única,
stdout/stderr, logs e inspect Docker, postflight del operador,
`execution-result-audit.json` e índice `execution-evidence.hashes.json`.
El índice de preparación no se sobrescribe.

Salida técnica persistente:
`/tmp/opencode/dq-pilot38-state/dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97/attempts/qwen-e0-attempt-3-e22638ec-a5e1-42c2-8750-674e16f1f974/`.
Conserva entradas autorizadas, marcador worker, telemetría, postflight, release y
terminal FAILED. No `qwen-e0.json`, salida simulada o ranking.

**Siguiente paso no iniciado:** decisión del usuario sobre este fallo PSI antes
de cualquier nueva preparación o modificación de seguridad. No se relajan gates
ni se inicia otra auditoría/inferencia automáticamente. CrossText2Loc E0/253
continúa pendiente de E0 válida y autorización separada; DQ-Pilot sigue pendiente.
Frontend/Compose no modificados; no H33/H38–H61, commits, push o PR.
