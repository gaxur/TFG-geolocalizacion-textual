# Cierre funcional de DialogueVPR E0–E3

FastAPI consumió el terminal CT2L E3 y cerró la sesión con
`COMPLETED / max_questions_reached_after_e3`. UUID E3
`2a2e71a1-e4a4-4c69-8772-34e4001c2e46`. Ranking E3 de 253 candidatos,
reserva Top-20 y SHA-256 del ranking
`2e9071c9e2d55ba9d6708ff71dd46e83543a6e077bb49bd9356d4d59d8fde4a6`.
El worker terminó y StageLease quedó libre tras acreditar la retirada del cgroup.

## Rankings

IDs abreviados por sufijo. Cosenos redondeados a seis decimales en esta tabla.
El [JSON íntegro](../.runtime/dq-integrated-e0/ct2l-e3-direct-loader-packet/comparison-e0-e1-e2-e3.json)
conserva valores originales de Top-20 y los 253 cambios de puesto, coseno y centro
por cada par. Las coordenadas pertenecen a candidatos.

| Puesto | E0 | E1 | E2 | E3 |
|---:|---|---|---|---|
| 1 | R0006_C0014 (0.280372) | R0013_C0013 (0.275692) | R0006_C0004 (0.280604) | R0013_C0013 (0.280390) |
| 2 | R0002_C0003 (0.278987) | R0013_C0014 (0.269248) | R0013_C0014 (0.277769) | R0013_C0014 (0.279208) |
| 3 | R0006_C0004 (0.275144) | R0001_C0013 (0.265566) | R0016_C0006 (0.277594) | R0006_C0004 (0.278805) |
| 4 | R0008_C0014 (0.269174) | R0006_C0004 (0.260641) | R0006_C0003 (0.275446) | R0016_C0006 (0.273229) |
| 5 | R0001_C0013 (0.269057) | R0014_C0014 (0.260101) | R0013_C0013 (0.274304) | R0006_C0003 (0.273195) |
| 6 | R0016_C0006 (0.266970) | R0004_C0010 (0.256637) | R0002_C0003 (0.270281) | R0015_C0010 (0.267924) |
| 7 | R0001_C0012 (0.265136) | R0016_C0006 (0.255746) | R0015_C0010 (0.268176) | R0002_C0003 (0.265365) |
| 8 | R0004_C0010 (0.264347) | R0011_C0009 (0.253489) | R0007_C0003 (0.263945) | R0001_C0013 (0.264121) |
| 9 | R0011_C0008 (0.264141) | R0001_C0011 (0.253060) | R0004_C0001 (0.263692) | R0014_C0014 (0.263547) |
| 10 | R0003_C0003 (0.261967) | R0006_C0014 (0.252375) | R0004_C0010 (0.262906) | R0004_C0010 (0.263274) |
| 11 | R0005_C0011 (0.261812) | R0004_C0011 (0.251159) | R0005_C0011 (0.262562) | R0007_C0003 (0.262616) |
| 12 | R0010_C0008 (0.261779) | R0014_C0013 (0.251130) | R0001_C0013 (0.261910) | R0004_C0001 (0.261299) |
| 13 | R0015_C0010 (0.259404) | R0015_C0010 (0.251119) | R0014_C0014 (0.261697) | R0005_C0011 (0.259831) |
| 14 | R0013_C0014 (0.258781) | R0008_C0002 (0.250351) | R0004_C0011 (0.261229) | R0008_C0002 (0.259781) |
| 15 | R0007_C0004 (0.258534) | R0001_C0012 (0.249570) | R0011_C0009 (0.260494) | R0007_C0002 (0.259116) |
| 16 | R0016_C0007 (0.258360) | R0005_C0011 (0.249254) | R0007_C0002 (0.259665) | R0011_C0009 (0.258012) |
| 17 | R0004_C0011 (0.258259) | R0006_C0003 (0.248874) | R0006_C0014 (0.259294) | R0004_C0011 (0.257545) |
| 18 | R0008_C0002 (0.257993) | R0015_C0014 (0.248489) | R0008_C0002 (0.258486) | R0006_C0014 (0.256073) |
| 19 | R0001_C0008 (0.256951) | R0002_C0003 (0.248267) | R0007_C0004 (0.256883) | R0015_C0014 (0.255795) |
| 20 | R0004_C0001 (0.256725) | R0006_C0005 (0.245624) | R0006_C0005 (0.255923) | R0007_C0004 (0.254153) |

| Par | Jaccard@10 | Comunes Top-10 | Comunes Top-20 | Distancia Top-1 | Suben / bajan / iguales |
|---|---:|---:|---:|---:|---:|
| E0-E1 | 0.3333 | 5/10 | 12/20 | 354.13 m | 128 / 116 / 9 |
| E0-E2 | 0.2500 | 4/10 | 13/20 | 498.92 m | 120 / 121 / 12 |
| E0-E3 | 0.3333 | 5/10 | 13/20 | 354.13 m | 119 / 127 / 7 |
| E1-E2 | 0.3333 | 5/10 | 16/20 | 569.71 m | 113 / 127 / 13 |
| E1-E3 | 0.5385 | 7/10 | 16/20 | 0.00 m | 112 / 130 / 11 |
| E2-E3 | 0.6667 | 8/10 | 19/20 | 569.71 m | 118 / 118 / 17 |

- E0-E1. Entran R0013_C0013, R0013_C0014, R0014_C0014, R0011_C0009, R0001_C0011. Salen R0002_C0003, R0008_C0014, R0001_C0012, R0011_C0008, R0003_C0003.
- E0-E2. Entran R0013_C0014, R0006_C0003, R0013_C0013, R0015_C0010, R0007_C0003, R0004_C0001. Salen R0006_C0014, R0008_C0014, R0001_C0013, R0001_C0012, R0011_C0008, R0003_C0003.
- E0-E3. Entran R0013_C0013, R0013_C0014, R0006_C0003, R0015_C0010, R0014_C0014. Salen R0006_C0014, R0008_C0014, R0001_C0012, R0011_C0008, R0003_C0003.
- E1-E2. Entran R0006_C0003, R0002_C0003, R0015_C0010, R0007_C0003, R0004_C0001. Salen R0001_C0013, R0014_C0014, R0011_C0009, R0001_C0011, R0006_C0014.
- E1-E3. Entran R0006_C0003, R0015_C0010, R0002_C0003. Salen R0011_C0009, R0001_C0011, R0006_C0014.
- E2-E3. Entran R0001_C0013, R0014_C0014. Salen R0007_C0003, R0004_C0001.

El centro propio de cada candidato permaneció fijo. La distancia Top-1 mide
el cambio entre las dos celdas seleccionadas, sin evaluar precisión.

## Verificación en navegador

Firefox abrió el historial desde el mapa, seleccionó E0, E1, E2 y E3 y comprobó
que los diez marcadores estaban ordenados según el ranking de cada etapa.
También verificó las tres preguntas, sus tres respuestas, la descripción
acumulada y las etiquetas de recuperación literal Q2, reformulación administrativa
Q3 y dos respuestas asistidas. FastAPI confirma Q1 humana y Q2/Q3 con
`human_attested=false`. Se verificó la vista local 2D del frontend, porque
Firefox headless no ofrecía WebGL2. No se verificó el render WebGL.

## Tiempos y recursos del recorrido completado

| Ronda | Qwen carga / generación (s) | CT2L recuperación (ms) / pared (s) | DQ-Pilot siguiente (s de generación / tokens / primer token) |
|---|---:|---:|---:|
| E0 | 0,339 / 31,956 | 285,195 / 26,454 | Q1 · 502,862 / 438 / 150,801 s |
| E1 | 0,359 / 48,132 | 281,355 / 26,460 | Q2 · 503,396 / 455 / 128,214 s |
| E2 | 0,360 / 52,412 | 265,787 / 31,579 | Q3 · 452,373 / 431 / 111,940 s |
| E3 | 0,366 / 61,104 | 261,838 / 31,598 | — |

Acumulados de las operaciones del recorrido: **1.458,631 s de generación DQ-Pilot**
(24 min 19 s), **193,603 s de generación Qwen** y **116,091 s de pared CT2L**
(1,094 s de codificación y recuperación). Son subtotales por componente y fase.
No incluyen esperas de usuario, intentos previos interrumpidos ni validaciones
aisladas. El tiempo al primer token incluye prefill y otros costes del primer
token que la telemetría histórica aún no separa. Restándolo de la generación,
queda una cola de 352,061 s, 375,182 s y 340,433 s respectivamente.

DQ-Pilot CPU BF16/SDPA generó 0,871, 0,904 y 0,953 tokens/s de extremo a extremo
de generación. Su RSS agregado máximo muestreado fue aproximadamente
17,44/17,44/17,40 GiB. El máximo muestreado de memory.current estuvo cerca
de 2,6 GiB. RSS, memory.current y memoria reservada CUDA describen métricas distintas.

Qwen CPU E0 tuvo RSS máximo histórico de 15.744.332 KiB. E1 y E3 registraron
VmHWM de 15,03 y 13,51 GiB y memory.peak de 0,806 y 0,795 GiB en lecturas
vivas. No se acredita un pico completo para Qwen E2.
Esas lecturas son cotas observadas; no se comparan como picos finales.

CT2L E0 observó un pico de cgroup de 4.939.935.744 B. E1 observó VmHWM
4,63 GiB y memory.peak de 4,51 GiB en sus muestras. Con carga directa,
E2/E3 observaron 2,31 GiB de RSS y hasta 2,01/2,03 GiB de memory.current.
La diferencia de método impide tratar ambos valores del cgroup como una
comparación exacta de picos de kernel.

E3 tardó 2,406 s en verificar recursos, 17,6 ms en mmap, 24,0 ms en
construcción/asignación, 8,915 s en inicialización y transferencia CUDA,
22,4 ms en galería y 261,8 ms en recuperación. RAM disponible mínima
86.94 GiB. PSI global/local 0,00 %. Sin reclaim directo,
swap I/O, OOM, swap local ni avisos. Máximos del asignador CUDA medido al
cambiar de fase: 1,61 GiB asignados y 1,68 GiB reservados.

## Alcance del cierre

Una sesión, Q2 recuperada tras rechazo, Q3 reformulada de forma administrativa
y dos respuestas IA de incertidumbre sin imagen original vinculada. La descripción
original y el historial se conservaron. La prueba acredita transiciones,
procedencia y rankings reproducibles en esta sesión. Sin GT ni tres respuestas
humanas, no estima precisión, mejora ni calidad discriminativa. La carga directa
se validó sobre E1 con cosenos y posiciones idénticos, sin acreditar equivalencia
universal ni igualdad del embedding completo. No se ejecutó el VLM final.

El siguiente trabajo está acotado en el [plan de optimización](DIALOGUEVPR_OPTIMIZATION_PLAN.md#diseño-de-optimización-tras-el-primer-cierre-e0e3).
