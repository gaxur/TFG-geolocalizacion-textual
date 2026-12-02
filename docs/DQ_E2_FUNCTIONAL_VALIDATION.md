# Q2 asistida y E2: interpretación completada, CT2L detenido

Estado real: **E2 incompleto; Q3 no preparada ni generada**. No existe ranking E2, ni UUID/SHA de Q3.

## Aprobación, procedencia y formulario

Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`. Aprobación explícita del propietario registrada mediante
`POST /internal/dq-supervised/sessions/{id}/owner-question-review`, sin repetir Q2.
La revisión anterior contenía «Declaración de prueba desde diagnóstico local.»;
se conserva y se añade `owner_confirmation` de alcance funcional, sin ratificar
su rúbrica perceptual. Solicitud y recibo en `e2-functional-validation/owner-approval-*.json`.

Respuesta exacta: **No puedo identificar con seguridad el material del pavimento de la plaza**.
Persistida por `POST /api/v1/dialogue-freetext/sessions/{id}/answers`, con
`human_attested=false`, `kind=ai_assisted`, autor Codex, fuente
`original_query_image_unavailable`, `functional_validation_only=true` y autorización
expresa del propietario. No hay imagen original vinculada a esta sesión textual;
no se consultaron imágenes candidatas para responder ni GT/referencias.

Corrección localizada: al recuperar por localStorage sin fragmento, el modal no
se abría y la vista retiraba el formulario. `adoptFreeTextSession` abre el modal
al recuperar la sesión o cambiar a una nueva pregunta/revisión; no lo reabre
por cada render. Firefox verificó formulario visible al volver sin fragmento.
El historial muestra la etiqueta «asistida por IA (validación funcional)».
El contrato rechaza atestación humana junto a procedencia IA, uso de candidatos
y referencias a imagen sin hash. La preparación CPU Q3 admite esta procedencia
explícita sin falsear el historial; no modifica DQ56.

Validación: 24 pruebas Python y 6 frontend aprobadas; después, 3 pruebas dirigidas
de procedencia/aprobación/persistencia aprobadas. No hay commit/push/PR.

## Descripción acumulada e interpretación

```text
Veo una calle estrecha que desemboca en una plaza. A la derecha hay una fachada de piedra con soportales; a la izquierda, una esquina de ladrillo con balcones de hierro.
Respuesta 1: No puedo identificar el estilo arquitectónico. A la derecha veo una fachada de piedra con soportales.
Respuesta 2: No puedo identificar con seguridad el material del pavimento de la plaza
```

Salida literal Qwen3-8B E2:

```text
A narrow street opens into a plaza. On the right side, there is a stone facade with porticos; on the left, a brick corner with iron balconies. The architectural style on the right side cannot be identified. The material of the plaza's pavement cannot be determined with certainty.
```

Operación Qwen: `e94e554a-1719-4025-9284-a0056aac0fcf`.
Plan SHA-256: `c0d4d604318296934b2f4934c0db6057c791485cc8f454dad3ab68d0c0e01e7a`.
Una carga CPU BF16 y una inferencia, sin reintentos. Carga **0,360 s**;
generación **52,412 s**. No se instrumentó duración total de pared del comando.
SHA-256 del texto: `840bfbf02c0a998ba45974a06b67fecc5f8ea47c0d885e55854e1740ccd36ef0`.
Terminal SUCCEEDED consumido por FastAPI, con cierre y StageLease verificados.

## CT2L E2: bloqueo y cierre

Operación `930581d5-26a4-4398-849a-8a5d47a90fa9`.
Plan SHA-256: `a0b9af197cc3a01f03a41deb23b9bf6a782866627379fe84a578790f7dcadac0`.
Mismos activos, checkpoint y galería madrid-50m (253 candidatos) que E1;
reserva prevista Top-20. Preflight vivo y autorización one-shot consumida.

Resultado **STOPPED_MEMORY / host_resource_guard**, **23,542 s** de pared del
supervisor. No hay `result.json` ni ranking ni tiempo de inferencia acreditado.
Postflight: PSI global avg10 hasta **0,54 %**, mínimo MemAvailable 95.119.400.960 B,
sin CUDA residual ni OOM; exit 143 y PID 0. El monitor CT2L no persiste la muestra
exacta que disparó el STOP; no se atribuye causalidad a un proceso concreto.
La guarda DQ56 CPU revisada permanece intacta y no es la guarda de esta ruta CT2L.

La reconciliación oficial acreditó cierre/liberación y liberó StageLease;
conserva el terminal fallido original. FastAPI y el proxy MapLibre reflejan
`failed / CT2L_E2`. La interpretación Qwen E2 y ambos rankings previos permanecen.
No se reintenta con la autorización consumida. Hace falta una nueva operación
CT2L autorizada y preflight conforme; no repetir Qwen, E0/E1 o Q1/Q2.
Sin ranking E2 no se puede construir su panel ni sellar una operación Q3 válida.

El disco estaba lleno al comenzar las pruebas. Con aprobación técnica explícita
se vació solo la caché pip (6.762,9 MB), sin desinstalar paquetes o borrar pesos,
rankings o evidencias. Después había unos 6,4 GiB disponibles.

## Comparación disponible E0/E1

Rankings y reservas conservados; snapshots públicos iguales antes/después.
E2 **no disponible**. No se presentan valores inventados ni se recalculan E0/E1.
IDs abreviados por sufijo del catálogo común:

| Puesto | E0 | Coseno E0 | E1 | Coseno E1 |
|---|---|---:|---|---:|
| 1 | R0006_C0014 | 0.280372 | R0013_C0013 | 0.275692 |
| 2 | R0002_C0003 | 0.278987 | R0013_C0014 | 0.269248 |
| 3 | R0006_C0004 | 0.275144 | R0001_C0013 | 0.265566 |
| 4 | R0008_C0014 | 0.269174 | R0006_C0004 | 0.260641 |
| 5 | R0001_C0013 | 0.269057 | R0014_C0014 | 0.260101 |
| 6 | R0016_C0006 | 0.266970 | R0004_C0010 | 0.256637 |
| 7 | R0001_C0012 | 0.265136 | R0016_C0006 | 0.255746 |
| 8 | R0004_C0010 | 0.264347 | R0011_C0009 | 0.253489 |
| 9 | R0011_C0008 | 0.264141 | R0001_C0011 | 0.253060 |
| 10 | R0003_C0003 | 0.261967 | R0006_C0014 | 0.252375 |

Solapamiento Top-10: **5/10**. Jaccard@10: **0.333333**.
Distancia Haversine entre centros Top-1: **354.13 m**.
La comparación histórica completa de posiciones y cosenos de los 253 candidatos
se conserva en `ct2l-e1-f730b0ec-packet/comparison-e0-e1.json` (128 suben,
116 bajan, 9 permanecen). Los centros de candidatos son datos de la galería,
no coordenadas de referencia. Estos cambios no acreditan mejora de precisión.

Artefactos privados bajo `.runtime/dq-integrated-e0/` del repositorio principal:
`e2-functional-validation/`, `qwen-e2-packet/`, `qwen-e2-worker/`,
`ct2l-e2-packet/`, `ct2l-e2-worker/` y diario oficial `state/`.
Sin GT, H38–H61, VLM final, optimización DQ-Pilot o variantes Flexible/Batch.


## Reemisión autorizada de CT2L E2

La transición administrativa del worktree operativo registró el UUID
`b938e5f4-88bc-4a81-87e2-8d39e89631a7` y el SHA-256 del plan
`2255d266fd1480affa75616bc82c70ea9076c1f71c10521cab8d759c21c5e864`.
El paquete privado `ct2l-e2-recovery-packet/` conserva el enlace al plan,
terminal y recibo de liberación anteriores. El supervisor oficial consumió la
autorización de un solo uso, con caducidad a las 20:00 UTC, tras superar el
preflight bajo el bloqueo de StageLease. Se conservaron Qwen E2, el historial,
los rankings y reservas previos y todos los activos CT2L. Guardas intactas.

| Medida | Intento anterior | Nueva operación |
|---|---:|---:|
| PSI global avg10 en cinco muestras de preflight | 0,00 % | 0,00 % |
| PSI global avg10 en postflight | 0,54 → 0,24 % | 1,44 → 0,65 % |
| MemAvailable mínima preflight | 88,58 GiB | 90,97 GiB |
| MemAvailable mínima postflight | 88,58 GiB | 91,02 GiB |
| Reclaim directo entre último preflight y primer postflight, páginas escaneadas/recuperadas | +112.038 / +110.228 | +13.632 / +13.630 |
| Cambios pswpin, pswpout, OOM en ese intervalo | 0 | 0 |
| Duración de pared del supervisor | 23,542 s | 23,573 s |

Ambas operaciones salieron con código 143, PID 0 y sin OOM de Docker. No
produjeron ranking. CT2L activa la misma rama ante RAM bajo el suelo, PSI
global avg10 ≥ 0,10 % o un cambio en los contadores bloqueantes de swap I/O,
reclaim directo u OOM. Su diario registra la rama, pero carece de muestras del
bucle de espera. Por ello es imposible determinar qué predicado disparó cada
STOP o reconstruir PSI local, pico de memoria o swap por cgroup. Los valores
de postflight se midieron después de salir el contenedor. El swap global
ocupaba casi 16 GiB y se mantuvo estable dentro de cada intento. Los pulsos
coincidieron con la ventana de arranque de CT2L en ambos casos, sin evidencia
por proceso suficiente para atribuirlos.

La reconciliación de la segunda operación acreditó la retirada del cgroup,
RAM disponible mínima de 90,99 GiB y PSI máximo de 0,03 %. StageLease quedó
libre y se registró el terminal en FastAPI. El proxy de MapLibre confirmó
`failed / CT2L_E2` con E0/E1 y ambos turnos idénticos a la proyección anterior.
E2 sigue sin ranking, panel ni plan Q3. Se agotó el único nuevo intento
autorizado. Antes de plantear otro, conviene medir la actividad global y del
cgroup durante el arranque con un observador de solo lectura y vincular la
muestra exacta al veredicto, sin cambiar los umbrales.

## Instrumentación CT2L y preflight sin inferencia

Los 23,5 s medidos incluyen preparación y cierre. El diario sitúa el veredicto
a 5,286 y 5,313 s de registrar la identidad del contenedor. En E0 y E1, la
misma diferencia fue 8,387 y 8,375 s. Las cinco muestras de cada preflight y
postflight cubren unos 8,1 s por bloque. Los fallos coinciden con una ventana de
arranque similar, pero el diario histórico carece de marcadores del worker.
La secuencia es contenedor y gate, verificación local, carga CLIP y CT2L en CPU,
transferencia a CUDA, galería y embeddings, codificación y ranking. Ni la
fase exacta ni el estado de caché se pueden reconstruir retrospectivamente.
Coinciden imagen, configuración, checkpoint, CLIP, galería y código de los
cuatro intentos históricos comparados.

La instrumentación conserva hasta 16 muestras recientes en monitor.json y
registra todas las condiciones que disparan el STOP en verdict.json. Recoge
MemAvailable, PSI global/local some y full, contadores globales, memoria y
eventos del cgroup, reclaim local y memoria de swap del cgroup. El worker
publica su última fase y, cuando CUDA ya está inicializado, contadores de su
asignador PyTorch. Son lecturas parciales de memoria unificada. La sonda
conserva la cadencia y los umbrales existentes. 15 pruebas y 5 subpruebas offline
pasaron, incluida una combinación de PSI y reclaim que conserva ambas causas.

PSI mide tiempo de espera, por lo que un 0,10 % global aislado no acredita
agotamiento ni atribución. Si la traza demuestra un pico de arranque aislado
y sin corroboración local, se propone convertir esa primera muestra en aviso y
confirmar al siguiente muestreo, conservando STOP inmediato por RAM baja, swap
I/O, OOM, límites del cgroup o corroboración local. Presión persistente detendría
la ejecución. No se instaló ese cambio. En GB10 CPU y GPU comparten DRAM;
MemAvailable y el asignador de PyTorch describen partes distintas del estado.
Ver documentación de PSI del kernel y notas de memoria unificada de NVIDIA.
La ruta CPU es plausible por construcción. CLIP (0,87 GiB) y el checkpoint
(1,60 GiB) ya se leen en CPU antes de la transferencia. Los tamaños en disco
no acotan el pico. Falta validar CPU FP32 con un caso de desarrollo sin GT,
medir pico y tiempo, y comparar cosenos y posiciones con GPU antes de usar CPU
en E2/E3. No hay diagnóstico de fallo CUDA específico ni ensayo CPU real.

Operación instrumentada `f8dd545c-f1cc-4899-927a-4592abc9e39d`.
SHA-256 canónico del plan `9dcdd4ce096c340c8ac747ad1452321c0103ceb7317a451edb01520d697d881e`.
Paquete `ct2l-e2-instrumented-packet/`. Preflight PASS_NO_INFERENCE bajo el
bloqueo de StageLease: 97.696.215.040 B disponibles como mínimo, PSI 0,00 %,
sin deltas bloqueantes, CUDA ajena ni Ollama. Se comprobó por el proxy que
historial y E0/E1 siguen iguales. Pendiente autorización explícita de un
solo uso vinculada al UUID y SHA del plan, con preflight vivo al ejecutar.

## Resultado de la única ejecución instrumentada

La operación `f8dd545c-f1cc-4899-927a-4592abc9e39d` superó el preflight vivo y
terminó en STOPPED_MEMORY en 23,574 s de pared. La guarda observó +1.069
páginas en cada contador global pgscan_direct y pgsteal_direct, frente al
criterio de cualquier delta distinto de cero. Ambos contadores cuentan
escaneo y recuperación y no se suman como páginas distintas. El PSI avg10
global y local se mostraba a 0,00 % cuando decidió el STOP.

El STOP se produjo a 5,466 s del arranque del contenedor, aproximadamente
2,15 s después del marcador load_clip_cpu, con la verificación de recursos
marcada aproximadamente en el segundo 0,82 y la carga CLIP en el 3,31. No
hubo marcadores de carga del checkpoint CT2L, transferencia CUDA, galería o
inferencia. El cgroup registró +194 páginas escaneadas y recuperadas, y
43.029 µs acumulados de PSI some/full. Hubo presión local breve además
de la global. Las mediciones se capturan en instantes distintos y no permiten
atribuir el resto de páginas a un proceso particular. MemAvailable al STOP
88,08 GiB y mínimo observado 86,89 GiB. memory.current pasó de un máximo
muestreado de 3,34 GiB a 3,06 GiB. Sin swap del cgroup, sin incrementos
globales de swap I/O, sin eventos de límite u OOM y sin contadores del
asignador CUDA publicados. El PSI global del primer postflight fue 0,18 %.

La reconciliación acreditó cgroup retirado y StageLease libre. FastAPI admitió
el fallo, y MapLibre conserva E0/E1 y el historial. El paquete conserva el
permiso consumido y los recibos, y el worker conserva monitor.json. No hay
ranking E2, panel E2 ni plan Q3.

Para revisión separada se propone exigir corroboración sostenida para el
reclaim aislado con margen amplio y sin señales duras. Registrar aviso en el
primer intervalo y detener si hay reclaim en dos intervalos consecutivos o
presión sostenida. Mantener parada inmediata por RAM baja, swap I/O, OOM o
eventos de límite y conservar el umbral PSI vigente para el primer cambio.
Validar previamente con replay de trazas y casos de crecimiento de presión.
También conviene revisar si puede evitarse una carga intermedia de CLIP
sin cambiar el checkpoint, con comprobación de equivalencia. Una ruta CPU
seguiría haciendo la carga que activó la guarda; cambiar el dispositivo
por sí solo no aborda lo observado. No se aplicó ninguna de estas propuestas.


## Política acotada de reclaim para CT2L

El arranque permite un único aviso, previa lectura válida, con al menos
60 GiB disponibles y una muestra de seguimiento en un máximo de 2 s. Acepta
hasta 8 MiB globales y 2 MiB locales en páginas de reclaim directo, y hasta
50 ms de incremento local de PSI acumulado por intervalo. Usa el máximo
de pgscan_direct y pgsteal_direct dentro de cada ámbito. Los ámbitos se
comprueban por separado. Un intervalo limpio cierra el aviso sin reponer el
presupuesto, y cualquier segundo delta provoca STOP. Los 60 GiB añaden
20 GiB de margen al suelo de 40 GiB. Los topes se redondearon por encima del
episodio medido (4,18 MiB globales, 0,76 MiB locales, 43,029 ms de stall local).
Son límites conservadores para este piloto, no una calibración general del GB10.

El PSI global o local a partir de 0,10 %, RAM por debajo de 40 GiB, swap I/O,
swap local, OOM, eventos high/max/OOM, telemetría incompleta o tardía y
reclaim excesivo detienen la ejecución. Los fallos del worker conservan
su tratamiento previo. Si el worker sale con el aviso pendiente y el cgroup
ya se retiró, no se acepta como confirmación. DQ56, StageLease, postflight,
galería, imagen, dispositivo y configuración de CT2L siguen iguales.

getconf PAGESIZE devolvió 4.096. El replay de las seis muestras reprodujo
el STOP anterior por +1.069 páginas en cada contador global. La nueva guarda
registra un aviso (+194 páginas locales). La traza termina en el STOP
original, por lo que se ensayó el siguiente intervalo con dos muestras
sintéticas. La limpia confirmó y la que añadió reclaim detuvo.
30 pruebas dirigidas aprobadas y una omitida, sin modelos. Incluyen
StageLease, cierre, publicación y postflight. Archivo privado de replay
reclaim-policy-offline-replay.json en el paquete instrumentado precedente.

Operación pendiente 5116e97f-181a-439a-9fc4-9de6d8329581. SHA-256 del
plan 1d96e2f9fd36d44644990ad74c08d6f57b2d76bcee37a6982361dfe43a9fe28d.
Preflight PASS_NO_INFERENCE, 97.648.574.464 B disponibles como mínimo,
PSI 0,00 %, sin procesos CUDA ajenos, Ollama ni deltas bloqueantes.
Plan y recibos en ct2l-e2-reclaim-policy-packet. MapLibre confirma E0/E1
e historial íntegros. Falta autorización de una ejecución real.

Una futura ruta residente podría reutilizar CLIP, CT2L y la galería
entre rondas si el presupuesto de DRAM permite coexistir con los demás
stages. Antes de adoptarla hay que medir pico y memoria retenida, controlar
propiedad y liberación de recursos y comprobar equivalencia de cosenos
y posiciones. Esta optimización no se implementó.


## Ejecución única con la guarda CT2L revisada

Operación `5116e97f-181a-439a-9fc4-9de6d8329581`, plan SHA-256 `1d96e2f9fd36d44644990ad74c08d6f57b2d76bcee37a6982361dfe43a9fe28d`.
Preflight obligatorio conforme y autorización consumida una vez.
STOPPED_MEMORY a 6,434 s del arranque, 24,462 s de pared.
El marcador load_clip_cpu se emitió a 3.321 s. La primera muestra
con reclaim ya activó varias paradas. No se concedió el aviso y no se
observó persistencia ni recurrencia en el monitor.

| Condición | Valor | Umbral |
|---|---:|---:|
| PSI global avg10 | 0,18 % | 0,10 % |
| PSI local avg10 some/full | 0,36 % | 0,10 % |
| PSI local acumulado en el intervalo some/full | 62,092 / 62,033 ms | 50 ms |
| Reclaim global escaneado / recuperado | 100.310 / 100.213 páginas | 8 MiB (2.048 páginas) |
| Reclaim local escaneado / recuperado | 723 / 720 páginas | 2 MiB (512 páginas) |

La RAM libre al STOP fue 87,82 GiB y el cgroup ocupaba 2,86 GiB
(máximo muestreado 3,78 GiB). Sin swap local, cambios en I/O de swap,
OOM ni eventos de límite. Ninguna traza acredita atribución de todo
el reclaim global. Se confirmó presión local en la fase de carga CLIP
antes de transferir el modelo a CUDA o preparar la galería.

El contenedor salió con PID 0 y código 143. La reconciliación acreditó
cgroup retirado y StageLease libre. FastAPI admitió el fallo. MapLibre
conserva E0/E1 y los turnos. No se produjo ranking E2, panel ni plan Q3.
Los recibos se conservan en el paquete privado ct2l-e2-reclaim-policy-packet
y las muestras en monitor.json del worker de la operación.

Se recomienda aislar la apertura/deserialización y la construcción/conversión
de CLIP en CPU antes de plantear otra ejecución real. La ruta actual hace
clip.load en CPU y conversión FP32 antes de cargar el checkpoint CT2L, que
después se instala con comprobación de claves completas. Conviene estudiar
una carga que reduzca copias temporales (por ejemplo, construir desde
metadatos de arquitectura y cargar directamente el checkpoint CT2L si la
equivalencia de parámetros, buffers y cosenos se comprueba). Primero medir
en un caso de desarrollo; el marcador existente no distingue los pasos
internos de clip.load. No se propone ampliar los umbrales ni cambiar de
dispositivo para este episodio. No se introdujo el cambio ni se reintentó.


## Carga directa del checkpoint CT2L

CLIP original es un archivo TorchScript. La ruta histórica lo deserializa
en CPU, construye e inicializa otra arquitectura, instala sus pesos
(con conversión de componentes a FP16 en build_model), lleva ese modelo a
FP32 en clip.load CPU, expande la posición textual y construye su máscara.
Una segunda llamada a float, ya en FP32, no convierte de nuevo. Después
torch.load deserializa el checkpoint CT2L en CPU y copia sus tensores sobre
los parámetros; a continuación se transfiere el modelo FP32 a CUDA y se
validan y cargan galería y embeddings. El STOP observado cae en clip.load,
por lo que no identifica si lo dispara la lectura, construcción, copia
o conversión internas. La ruta directa elimina esas operaciones iniciales.

Comprobación offline con el checkpoint real: SHA-256
d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d,
formato ZIP compatible con mmap, 446 claves de 428.115.457 elementos FP32,
formas y claves idénticas a la arquitectura CLIP fijada en meta; sin buffers
registrados y posición textual de 300 x 768. Se reconstruye en CPU la máscara
causal fuera del state_dict. La ruta optativa usa weights_only, mmap y
assign=True estricto; rechaza discrepancias y tensores meta residuales.
Mantiene la transferencia FP32, la tokenización y el preprocesado original.
La ruta antigua sigue siendo la predeterminada y no hay fallback automático.

Fixture pequeña del mismo CLIP: igualdad exacta de parámetros, alias del
almacenamiento del checkpoint, embeddings, cosenos y orden; una clave
faltante se rechaza. 30 pruebas y 5 subpruebas offline aprobadas.
El ranking histórico E1 no contiene el embedding textual completo.
Se comparará la proyección de 253 cosenos y todas las posiciones con
tolerancia absoluta de 5e-6 (margen pequeño para cómputo FP32 sobre el mismo
GPU). Una inversión solo se admite si ambas separaciones están dentro de
esa tolerancia. La proyección no certifica la igualdad del vector completo.

Validación candidata independiente de FastAPI, con la consulta de desarrollo
y el ranking E1 ya persistido como referencia. UUID
12b0de31-e5e0-45f1-bfbb-ec8f8a4288c2, SHA-256 del plan de validación
822d19bf6902dfe75b7d40a6a9ef79fddd9279dc14521a8fe6c76410449e3282
y del plan de lanzamiento
2ae48ff2beb4e0f26210f7cb12d58fb9ebb1640d9ad0dfc1bdfb34b561ff1e96.
PASS_NO_INFERENCE con StageLease libre, PSI 0,00 % y 97.624.403.968 B
disponibles. El paquete privado ct2l-direct-loader-validation requiere
autorización one-shot. No se cargó el modelo real ni se ejecutó inferencia.
El registro phases.jsonl guarda los tiempos y el máximo RSS de proceso
en cada marcador; monitor.json conserva las sondas de la guarda vigente.
La medición real de memoria y equivalencia de ranking queda pendiente de
esa única validación. Solo tras éxito y cierre verificable se preparará E2.

Una instancia residente evitaría recarga, pero ocuparía DRAM compartida
durante las fases Qwen3-8B y DQ-Pilot. Los contadores del asignador CUDA
solo cubren su memoria. Antes de mantener la instancia entre rondas habría
que medir cuánto retiene y si deja margen para cada modelo incluso con
ejecución secuencial. No se implementó residencia.


## Validación GB10 superada y plan E2 con carga directa

La única ejecución aislada autorizada (12b0de31-e5e0-45f1-bfbb-ec8f8a4288c2)
pasó el preflight vivo, terminó SUCCEEDED y liberó StageLease con cgroup
retirado. Se reutilizó el ranking E1 persistido. Los 253 cosenos tuvieron
error absoluto máximo y medio 0, frente a la tolerancia de 5e-6. Coinciden
las 253 posiciones y los Top-1, Top-10 y Top-20, con cero inversiones y
cero cruces por empate. Esta comparación no acredita igualdad del vector
textual completo, ausente del artefacto E1.

| Fase de la ruta directa | Duración |
|---|---:|
| Verificación de recursos e imports de carga | 2,513 s |
| Apertura mmap y deserialización de metadatos | 18,6 ms |
| Arquitectura meta, validación, asignación y máscara | 24,3 ms |
| Inicialización y transferencia CUDA, incluida materialización de páginas mmap | 9,849 s |
| Galería y embeddings | 23,0 ms |
| Codificación y recuperación | 309,3 ms |
| Pared, incluidos preflight y postflight | 32,666 s |

Mínimo MemAvailable 87,01 GiB; RSS máximo del worker 2,31 GiB;
máximo muestreado de memory.current 2,03 GiB. CUDA asignada/reservada
hasta 1,61/1,68 GiB en los marcadores. PSI global/local 0,00 %, sin
deltas de reclaim directo, swap I/O u OOM, sin swap local ni aviso de
guarda. Los máximos muestreados no sustituyen los picos de kernel.

E1 histórico tardó 26,46 s de pared, con 4,63 GiB de VmHWM observado y
4,51 GiB de memory.peak registrado durante la toma de muestras. La
validación directa tardó 6,21 s más en total y redujo a la mitad el RSS
observado. La comparación de cgroup tiene métodos de medida distintos.
No se aisló el coste de las faltas de página o de CUDA por separado.

E2 quedó preparado mediante transición administrativa tras cerrar la
validación. UUID aeb113ff-798c-44b9-b675-b49ef6ef8227 y SHA-256 del plan
96ff88b9d3f99345f7e616260e3079677c7d21d22498d00545cb0b9fe4e518f2.
El paquete ct2l-e2-direct-loader-packet vincula los recibos del intento
previo y de la validación. El nuevo plan liga todos los activos del
cargador validado y mantiene la entrada E2 anterior. PASS_NO_INFERENCE,
StageLease libre, 90,90 GiB disponibles como mínimo y PSI 0,00 %.
MapLibre confirma CT2L_E2 pendiente, E0/E1 e historial íntegros.
Pendiente autorización de una única ejecución real de este plan E2.
