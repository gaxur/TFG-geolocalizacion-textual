# DQ-Pilot en GB10: cierre técnico del bloqueo de Q1

**Sesión actual: `BLOCKED` antes de Q1. No procede otra ejecución.** Se
contrastaron cinco trazas archivadas de tres rutas, el registro histórico
H27 y el diario disponible en las ventanas correspondientes. Solo se
hicieron lecturas; no hubo carga del modelo ni cambios del host.

## Evidencia de ejecución

El tiempo de STOP se mide desde la primera muestra del monitor. Los
incrementos PSI `some`/`full` corresponden al intervalo del STOP (≈1 s)
y no se suman. Los máximos de cgroup son muestras de `memory.current`.

| Ruta y operación | Último progreso / STOP | PSI global `some` / `full` | Otra señal global al parar | `MemAvailable` mínimo / cgroup máximo (GiB) |
| --- | --- | --- | --- | ---: |
| Directa secuencial, `bb4c7e0d` | 148/729; 58,68 s | +25.350 / +25.211 µs | Reclaim directo: 34 páginas escaneadas y 34 recuperadas | 66,18 / 8,14 |
| CPU→CUDA v3, `a23e1f54` | 729/729 en CPU; 18,61 s | +1.055 / +1.052 µs | Ninguna; pulso por encima del límite de v3 | 86,44 / 1,72 |
| CPU→CUDA v4, `ef177d66` | 729/729 en CPU; 19,62 s | +2.933 / +2.911 µs | Una página de swap-out, no OOM | 86,52 / 1,76 |
| CPU→CUDA diagnóstica, `81d263b4` | 729/729 en CPU; 102,86 s | +1.740 / +1.692 µs | Segundo pulso, 84,28 s tras el primero; sin reclaim ni swap | 71,14 / 5,14 |
| Directa tipo H27, `5a83a914` | 206/729; 76,14 s | +117.494 / +117.222 µs | Reclaim directo: 32 páginas escaneadas y 32 recuperadas | 64,41 / 9,98 |

Ninguna ruta completó la carga CUDA ni generó Q1. En las muestras de
ejecución, PSI `avg10` global/local fue 0,00 % y no se observó OOM ni una
señal local equivalente. En ambos postflights iniciales de carga directa
PSI global `avg10` llegó a 0,90 %. En la última ejecución, `some` equivale
al 11,4 % del intervalo de 1,031 s: el promedio suavizado no invalida ese
pico. Los 64,41 GiB se midieron antes del STOP (65,21 GiB al parar). El
criterio no fue agotar RAM, alcanzar el límite local ni gastar el aviso
único: fue PSI global con reclaim directo. En CPU→CUDA no se observó esa
combinación; actuaron otras guardas globales.

No es una comparación causal entre loaders: cambiaron la supervisión y
el tiempo observado, y no hay repeticiones controladas. Son ejecuciones
truncadas, no picos de carga completa ni una medición de rendimiento.

## Interpretación y atribución

- **Hipótesis mejor apoyada:** presión transitoria del host coincidente con
  la colocación CUDA, compatible con la demanda combinada de asignaciones
  CUDA, reserva anticipada (rutas directas), caché de los shards y actividad
  del kernel/driver. El PSI y reclaim globales no identifican la tarea que
  los produjo. CPU→CUDA se detuvo también sin el warmup de colocación
  directa: el warmup no explica todos los STOP. No se acreditó una copia,
  asignación `cudaMallocManaged`, migración UVM ni defecto del driver.
- **Contabilidad:** en GB10 CPU y GPU comparten DRAM. `MemAvailable` estima
  el margen global sin swap e incluye memoria potencialmente recuperable;
  `memory.current` mide el consumo cargado al cgroup. No se pueden restar
  para deducir «memoria del driver», ni sumar RAM y CUDA como dos pools.
  El pico CUDA reservado por PyTorch en H27 (16,96 GiB) no mide todo el
  consumo del host. Una consulta de solo lectura con el driver 580.173.02
  devolvió `N/A` para total/usada/libre de framebuffer en `nvidia-smi`:
  no es cero ni una medición de la ejecución pasada. Faltan series alineadas
  de asignaciones del allocator/driver y reclaim por tarea.
- **Concurrencia:** no se observaron procesos CUDA ajenos ni modelos
  Ollama en las muestras. StageLease no excluye actividad CPU, del kernel
  o entre muestras. El diario disponible no registró OOM, Xid ni fallos
  de asignación en las ventanas revisadas. Las entradas de cron y del
  notificador de firmware en esas ventanas amplias quedaron fuera de los
  intervalos activos, sin coincidencia con los pulsos. El diario no es
  un perfil de memoria por proceso y no descarta actividad concurrente.

Fuentes de interpretación: [PSI de Linux](https://docs.kernel.org/accounting/psi.html),
[controlador cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files)
y [notas de memoria unificada de NVIDIA DGX Spark](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html).
Valores de la sesión: [experimentos](EXPERIMENTS.md) y [registro Q1](DQ_Q1_DIAGNOSTIC.md).
H27 produjo una pregunta con el mismo checkpoint en otras condiciones de
supervisión; no tiene traza continua comparable ni valida el diálogo completo.

## Decisión y continuidad

No hay una corrección específica de bajo riesgo respaldada por los datos.
No se justifica cambiar cargador, allocator, driver, swap ni guardas. No
programar otra ejecución. Solo reconsiderar si nueva evidencia vincula
una asignación o tarea con el reclaim y permite una intervención acotada,
verificable y autorizada.

Cerrar como **fallo de ejecución antes de Q1**, no como mala pregunta ni
como mejora igual a cero. Conservar E0, ranking CT2L, panel y recibos.
El siguiente paso del TFG es congelar la tabla de cobertura de la evaluación
con los artefactos existentes: separar resultados comparables, el piloto
histórico y el protocolo pendiente de Madrid; marcar DQ-Pilot de esta
sesión como no evaluable. No incorporar casos nuevos ni atribuir mejora
al diálogo sin respuestas y rankings posteriores.
