# CT2L E2 con carga directa y panel de Q3

CT2L E2 terminó correctamente y FastAPI persistió el ranking completo de 253
candidatos y la reserva Top-20. El proxy de MapLibre conserva las rondas E0, E1
y E2 con el historial intacto. StageLease quedó libre.

Operación E2 `aeb113ff-798c-44b9-b675-b49ef6ef8227`. SHA-256 del plan
`96ff88b9d3f99345f7e616260e3079677c7d21d22498d00545cb0b9fe4e518f2`.
El ranking publicado tiene SHA-256 `8b4a9deba08a75ab13023f99e6dd3ca7ab3c83ecbacf56e9e94ab0c171c57fd7`.

## Comparación descriptiva E0/E1/E2

Los IDs se abrevian por sufijo. Los valores impresos se redondean a seis decimales.
El JSON conserva valores originales, distancias por puesto y cambios para los 253
candidatos, incluidos movimientos de posición y cosenos por par de etapas.

| Puesto | E0 (coseno) | E1 (coseno) | E2 (coseno) |
|---:|---|---|---|
| 1 | R0006_C0014 (0.280372) | R0013_C0013 (0.275692) | R0006_C0004 (0.280604) |
| 2 | R0002_C0003 (0.278987) | R0013_C0014 (0.269248) | R0013_C0014 (0.277769) |
| 3 | R0006_C0004 (0.275144) | R0001_C0013 (0.265566) | R0016_C0006 (0.277594) |
| 4 | R0008_C0014 (0.269174) | R0006_C0004 (0.260641) | R0006_C0003 (0.275446) |
| 5 | R0001_C0013 (0.269057) | R0014_C0014 (0.260101) | R0013_C0013 (0.274304) |
| 6 | R0016_C0006 (0.266970) | R0004_C0010 (0.256637) | R0002_C0003 (0.270281) |
| 7 | R0001_C0012 (0.265136) | R0016_C0006 (0.255746) | R0015_C0010 (0.268176) |
| 8 | R0004_C0010 (0.264347) | R0011_C0009 (0.253489) | R0007_C0003 (0.263945) |
| 9 | R0011_C0008 (0.264141) | R0001_C0011 (0.253060) | R0004_C0001 (0.263692) |
| 10 | R0003_C0003 (0.261967) | R0006_C0014 (0.252375) | R0004_C0010 (0.262906) |
| 11 | R0005_C0011 (0.261812) | R0004_C0011 (0.251159) | R0005_C0011 (0.262562) |
| 12 | R0010_C0008 (0.261779) | R0014_C0013 (0.251130) | R0001_C0013 (0.261910) |
| 13 | R0015_C0010 (0.259404) | R0015_C0010 (0.251119) | R0014_C0014 (0.261697) |
| 14 | R0013_C0014 (0.258781) | R0008_C0002 (0.250351) | R0004_C0011 (0.261229) |
| 15 | R0007_C0004 (0.258534) | R0001_C0012 (0.249570) | R0011_C0009 (0.260494) |
| 16 | R0016_C0007 (0.258360) | R0005_C0011 (0.249254) | R0007_C0002 (0.259665) |
| 17 | R0004_C0011 (0.258259) | R0006_C0003 (0.248874) | R0006_C0014 (0.259294) |
| 18 | R0008_C0002 (0.257993) | R0015_C0014 (0.248489) | R0008_C0002 (0.258486) |
| 19 | R0001_C0008 (0.256951) | R0002_C0003 (0.248267) | R0007_C0004 (0.256883) |
| 20 | R0004_C0001 (0.256725) | R0006_C0005 (0.245624) | R0006_C0005 (0.255923) |

| Par | Jaccard@10 | Coinciden Top-10 | Coinciden Top-20 | Entre centros Top-1 | Suben / bajan / se mantienen |
|---|---:|---:|---:|---:|---:|
| E0-E1 | 0.3333 | 5/10 | 12/20 | 354.13 m | 128 / 116 / 9 |
| E0-E2 | 0.2500 | 4/10 | 13/20 | 498.92 m | 120 / 121 / 12 |
| E1-E2 | 0.3333 | 5/10 | 16/20 | 569.71 m | 113 / 127 / 13 |

- E0-E1. Entran R0013_C0013, R0013_C0014, R0014_C0014, R0011_C0009, R0001_C0011. Salen R0002_C0003, R0008_C0014, R0001_C0012, R0011_C0008, R0003_C0003.
- E0-E2. Entran R0013_C0014, R0006_C0003, R0013_C0013, R0015_C0010, R0007_C0003, R0004_C0001. Salen R0006_C0014, R0008_C0014, R0001_C0013, R0001_C0012, R0011_C0008, R0003_C0003.
- E1-E2. Entran R0006_C0003, R0002_C0003, R0015_C0010, R0007_C0003, R0004_C0001. Salen R0001_C0013, R0014_C0014, R0011_C0009, R0001_C0011, R0006_C0014.

Los desplazamientos comparan centros de celdas candidatas. Cada candidato mantiene
su propio centro en los tres rankings. Sin GT, estos cambios no miden precisión.

## Ejecución y mejora de carga

La carga directa elimina la carga redundante de CLIP. Construye la arquitectura en
`meta`, abre el checkpoint completo mediante `mmap` e instala los 446 tensores FP32
con `strict=True` y `assign=True`. Reconstruye la máscara causal y usa la misma
transferencia CUDA y galería. La validación aislada igualó los 253 cosenos y
posiciones de E1, con un RSS observado de 2,31 GiB frente a 4,63 GiB del E1 histórico.
El PSI global y local fue 0,00 % en esa validación. Es un resultado para esa
consulta e infraestructura. El vector textual completo no estaba persistido y el
rendimiento requiere más mediciones para separar caché, lectura y transferencia.

E2 tardó **31,579 s** de pared. Verificación 2,482 s, mmap 18,3 ms,
construcción/asignación 23,5 ms, inicialización y transferencia CUDA 8,925 s,
galería 22,3 ms y recuperación 265,8 ms. RSS máximo 2,31 GiB, máximo muestreado
del cgroup 2,01 GiB, RAM disponible mínima 87,09 GiB, CUDA asignada/reservada
hasta 1,61/1,68 GiB. PSI global/local 0,00 %, sin avisos, reclaim directo,
swap I/O ni OOM. Evidencias bajo `.runtime/dq-integrated-e0/ct2l-e2-direct-loader-packet/`.

## Panel Q3

El panel E2 contiene cuatro JPEG verificados por SHA-256 y decodificados desde
el proxy MapLibre. Selección sobre la reserva Top-20 con caché local de Mapillary.
Preprocesado oficial en CPU: 3.723 tokens y tensor visual 13.764 × 1.176.
SHA-256 del panel `ac7252bf62cae74a132db778c3bd149eefa3ee3d659c0b3aaa28c650f4804120`.

- I1, puesto 1, R0006_C0004, 1024 × 512. [Procedencia Mapillary](https://www.mapillary.com/app/?pKey=511149953394106). SHA-256 `3b5e75de3c6ac4843135eb889378b0f50da598160a465ae0a53f0779c74554a5`.
- I2, puesto 2, R0013_C0014, 1024 × 576. [Procedencia Mapillary](https://www.mapillary.com/app/?pKey=131045819536628). SHA-256 `de0c3207e7728db812cad7dfbc829c37b79f8bb18af1c39bffb0105f6b8142cf`.
- I3, puesto 3, R0016_C0006, 1024 × 768. [Procedencia Mapillary](https://www.mapillary.com/app/?pKey=1300330838302610). SHA-256 `35b32ec225bddcfa0eac47b1c5bb3952460a14d8b3885eaf47f6c0aa1067ac64`.
- I4, puesto 12, R0001_C0013, 1024 × 768. [Procedencia Mapillary](https://www.mapillary.com/app/?pKey=2389661497909212). SHA-256 `e6782c0d6c51b5f15be40af0d7ee2eda1ff2845886f5baf5c6cbcb4c8bd81430`.

FastAPI espera la revisión humana del panel para emitir la operación de Q3.
La comprobación realizada aquí es de integridad, procedencia y disponibilidad.

Firefox headless seleccionó E0, E1 y E2 y comprobó el historial visible.
Las cuatro fotos E2 cargaron y el control de revisión del panel estaba disponible.

## Autorización administrativa y plan CPU de Q3

FastAPI registró el consentimiento del propietario para usar el panel E2 en
la validación funcional, ligado al SHA-256 del panel, al ranking y a las
cuatro imágenes verificadas. El registro conserva
`perceptual_human_review=false` y se guarda por separado de `panel_review`.
Se preservaron E0, E1, E2, sus puntuaciones y el historial de Q1/Q2 con la
procedencia de las respuestas.

Q3 tiene UUID `bdef5167-0e28-432f-9a70-6f716ba3701a` y SHA-256 del plan
`3a3e880e8999684609fe3112833edc09a5db6de13a3eefa7ac6cc9718742d93c`. DQ-Pilot oficial CPU BF16/SDPA, una sola ejecución
sin residencia, con la guarda DQ56 CPU revisada y el contrato de salida vigente.
Preflight `PASS_NO_INFERENCE` con StageLease libre, 32 GiB de límite del cgroup,
97,562,509,312 B de RAM disponible mínima, PSI 0,00 %, sin
deltas bloqueantes y cero llamadas de generación. Pendiente autorización de
generación. Caducidad propuesta `2026-11-24T20:00:00Z` (21:00 CET).
MapLibre devuelve `DQ_SUPERVISED_PENDING / DQ_E2` sin Q3 publicada.

El runtime oficial conserva la salida nativa completa en el artefacto
privado antes de validar o proyectar la pregunta. Las posibles aclaraciones
se conservarán con el bloque original incluso si se rechaza la salida.
Una eventual recuperación de fragmento requerirá su propia transición.

La preparación de nuevas operaciones CT2L supervisadas prefiere
`direct_mmap`. `--loader legacy` permite elegir la ruta anterior de forma
explícita. Los paquetes sellados conservan su perfil.


## Generación Q3 y rechazo por referencia interna

La única operación autorizada `bdef5167-0e28-432f-9a70-6f716ba3701a` pasó el preflight vivo
y generó 431 tokens en CPU BF16/SDPA, con EOS. La salida nativa completa
se comprometió en privado antes de validar. Su SHA-256 es
`20b3617a912dfb978e4cd23139655b2898a007a71e103dc8a84f478098e2aee0`. El bloque contiene una sola interrogativa
en español y ninguna aclaración adicional:

> ¿Cuáles son los tipos de ventanas en las construcciones de la imagen?

SHA-256 literal `9f7fe4156c82e3d8712c3c313c95cd3a49b6baf39189d095380e2c9d89d6a207`. Rango UTF-8
`[1871,1942)`.
El contrato rechazó `question:internal_reference` por
`imagen`. El terminal privado es `HOST_REJECTED`
y FastAPI consumió `FAILED / DQ_E2`, sin pregunta pública ni formulario.
No hay fragmentos autónomos adicionales para recuperar por selección literal.
La pregunta aporta un detalle de ventanas distinto del pavimento de Q2,
aunque se solapa con el tema arquitectónico de Q1. El referente visual
es ambiguo para quien responde y no se acredita discriminación.

Generación 452,373 s, 0,953 tokens/s, tiempo al primer token 111,940 s,
preprocesado 43,7 ms y supervisor 482,204 s. La carga de 729 tensores está
acreditada, pero el tiempo aislado de carga no se persistió al rechazar
la salida. 438 muestras; RSS agregado máximo 17,40 GiB, cgroup máximo
muestreado 2,46 GiB y RAM disponible mínima 88,26 GiB. PSI global y local
0,00 % avg10. DQ56 toleró dos microintervalos, 2 µs acumulados y 2 µs
como máximo en la ventana. Sin reclaim directo, swap I/O u OOM.
El worker salió con PID 0, el cgroup se retiró y StageLease se liberó.
MapLibre conserva E0, E1, E2 y los turnos anteriores. No hubo reintento,
fallback, Qwen E3 ni CT2L E3. El próximo paso requiere decidir si se
autoriza un tratamiento administrativo de una Q3 reformulada para que
pueda revisarse y responderse.


## Q3 reformulada y Qwen E3 pendiente

FastAPI registró mediante transición administrativa el texto aprobado «¿Cómo
son las ventanas de los edificios que ves?», SHA-256
`2d51f3d45efaf40a2b0971327e88cd46fdfa31ca7cb83b9355956dc6a064ed17`.
Se conservó la salida nativa, el rechazo y los recibos. La procedencia
es `administrative_reformulation`, sin revisión perceptual humana. Firefox
verificó que la etiqueta y el formulario eran visibles antes de responder.

Sin imagen original vinculada, la respuesta exacta fue «No puedo describir
con seguridad las características de las ventanas de los edificios»,
`ai_assisted` y `human_attested=false`. No se usó Mapillary para responder.
La sesión preserva procedencia de preguntas y respuestas; el prompt oficial
usa el historial literal. El piloto valida funcionamiento, no eficacia
científica con tres respuestas humanas.

Qwen E3 CPU pendiente, UUID `321c97fd-76d9-4be6-9aa9-5a49cf25a7f9`
y SHA-256 del plan `08a5373580a55bc56b08fdd90445f7e31297231d8fc807439d318c6f63c90562`.
La primera comprobación preliminar no cumplió todas las guardas; una
nueva medición diagnóstica estable pasó sin inferencia (PSI 0,00 %, sin
deltas bloqueantes, 97.593.241.600 B disponibles como mínimo).
El lanzador debe repetir el preflight vivo con el permiso de un solo uso.
CT2L E3 se prepara tras admitir el terminal Qwen E3. E0, E1 y E2 intactos.


## Qwen E3 completado y CT2L E3 pendiente

Qwen3-8B en CPU BF16 interpretó las tres respuestas en una sola operación.
FastAPI persistió el texto de SHA-256 `a4dbcd374eea6637da669b6e82da20fbae0c414c37dcbcc691d1f9b5a8a5ddcf`:

> A narrow street opens into a plaza. On the right side, there is a stone facade with porticos; on the left, a brick corner with iron balconies. The architectural style on the right side cannot be identified. The material of the plaza's pavement cannot be identified with certainty. The characteristics of the windows on the buildings cannot be described with certainty.

Conserva las observaciones originales y las tres incertidumbres. El historial
incluye la procedencia de la reformulación administrativa y ambas respuestas IA.
Carga 0,366 s, generación 61,104 s y pared 93,082 s. 420 tokens de entrada.
118 decisiones de memoria, PSI reciente global y local 0,00 %, sin deltas
de reclaim, swap I/O u OOM. Lectura viva: VmHWM del proceso 13,51 GiB y
memory.peak del cgroup 0,795 GiB hasta ese instante. No se acreditan picos
finales con esa lectura. Contenedor cerrado, cgroup retirado y StageLease libre.

CT2L E3 quedó sellado con la carga directa validada, los mismos hashes de
activos que E2 salvo el destino, la misma galería y presupuesto de candidatos.
UUID `2a2e71a1-e4a4-4c69-8772-34e4001c2e46` y SHA-256 del plan `e255fc3c5a53b3ea6f5f8ffe90e5dc4337d9e89d87bbc727627b850d04c9e2bf`.
Preflight `PASS_NO_INFERENCE`, 97,502,404,608 B de RAM
disponible mínima, PSI 0,00 %, sin deltas bloqueantes ni CUDA ajena. El proxy
MapLibre confirma `CT2L_E3` pendiente con E0/E1/E2 y los tres turnos intactos.
Falta autorización individual de ejecución; no se ha generado el ranking E3.
