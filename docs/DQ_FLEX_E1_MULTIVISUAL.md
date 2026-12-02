# Resultado E1 de concisión y preparación multivisual

El ensayo autorizado `dd99aee9-428b-45a1-9334-7fe42c81e248` del
[plan FLEX-CPU-CONCISE-01](DQ_FLEX_CPU_CONCISE_01.md) terminó en
`SUCCEEDED` tras una carga y una generación CPU BF16/SDPA. StageLease
registró la retirada del cgroup y la liberación. La
[salida nativa privada](../.runtime/dq-flexible-concise-01/E1/execution/private/native-output.json)
quedó íntegra y el registro
[analysis.json](../.runtime/dq-flexible-concise-01/E1/analysis.json)
conserva la comparación. El piloto y los archivos de control E0–E3 se
usaron como fuentes de solo lectura.

## Comparación con Q2 histórico

| Métrica | Q2 histórico | E1 conciso |
|---|---:|---:|
| Generación | 503,396 s | 172,206 s |
| TTFT | 128,214 s | 129,471 s |
| Tiempo tras primer token | 375,182 s | 42,734 s |
| Entrada total / visual | 4.025 / 3.774 | 4.044 / 3.774 |
| Tokens generados | 455 | 55 |
| Think / question retokenizados | 408 / 34 | 29 / 13 |
| Tokens/s desde inicio de generación | 0,904 | 0,319 |
| Tokens/s tras primer token | 1,210 | 1,264 |
| Máximo muestreado de RSS agregado | 17,44 GiB | 17,41 GiB |
| Máximo muestreado de cgroup `memory.current` | 2,56 GiB | 2,54 GiB |

**Ahorro del 65,79 % (331,190 s)**, por encima del objetivo de cribado
del 30 %. La cola de decodificación aportó 332,448 s de ahorro. El TTFT
aumentó 1,258 s. Los 400 tokens de salida evitados explican la mejora
principal. La generación terminó por EOS. El runtime del modelo ocupó
175,483 s incluida la carga. Desde la escritura de la aprobación hasta
el terminal transcurrieron aproximadamente 201,2 s, incluidos preflight,
supervisión y cierre.

DQ56 marcó 175 muestras `OK`. El PSI avg10 global y del cgroup fue
0,00 %, con deltas acumulados de PSI, reclaim directo, swap y OOM de
cero en la ventana observada. El mínimo de RAM disponible registrado
fue 88,10 GiB. RSS y `memory.current` son máximos muestreados de métricas
distintas.

> What kind of building is located on the left side of the street?

Flexible aceptó la forma con una principal, cero aclaraciones y una sola
respuesta conjunta. La pregunta salió en inglés pese al contexto en
español. La frase «left side of the street» exige verificar si el testigo
dispone de un eje común. La novedad frente al diálogo, el fundamento en
las fotos, la discriminación y la redundancia semántica quedan pendientes
de revisión. Complementariedad de aclaraciones es N/A para una sola
interrogativa. La ficha ciega muestra las dos preguntas en orden
aleatorizado, el mismo panel y el mismo historial, con la clave separada.
[Ficha para revisión ciega](../.runtime/dq-flexible-concise-01/E1/blind-review/revision.html)

## Top-10 y hasta cuatro fotos por celda

Se tomó el Top-10 del ranking CrossText2Loc E1 archivado y se cruzó
con inventario Mapillary D004 y caché local. El cribado comprobó
vigencia local, tamaño, SHA-256, decodificación, dimensiones, exposición
y contraste. Se conservan cámaras interiores o exteriores con
compatibilidad geométrica sin ambigüedad según la política del panel,
dentro de 100 m de la superficie de cada celda. La selección prioriza
interior, diversidad de secuencia y orientación, distancia y calidad
metadata. Cada JPEG se usa una sola vez en el panel. Se descartaron
similitudes dHash con distancia menor que 7. La menor distancia entre
las 39 fotos conservadas fue 15. El cribado perceptual y las geometrías
permiten preparar el experimento. La visibilidad efectiva de la celda y
la calidad para preguntar se comprueban en revisión dirigida.

| Celda | ID abreviado | Registros técnicos elegibles en caché | JPEG seleccionados | Secuencias conocidas |
|---|---|---:|---:|---:|
| C01 | R0013_C0013 | 17 | 4 | 4 |
| C02 | R0013_C0014 | 7 | 4 | 3 |
| C03 | R0001_C0013 | 27 | 4 | 3 |
| C04 | R0006_C0004 | 29 | 4 | 4 |
| C05 | R0014_C0014 | 18 | 4 | 2 |
| C06 | R0004_C0010 | 27 | 4 | 4 |
| C07 | R0016_C0006 | 26 | 4 | 4 |
| C08 | R0011_C0009 | 14 | 4 | 4 |
| C09 | R0001_C0011 | 20 | 4 | 4 |
| C10 | R0006_C0014 | 4 | 3 | 3 |

C10 tiene dos IDs con el mismo SHA-256 entre sus cuatro registros.
Las 39 fotos seleccionadas incluyen 12 interiores, 27 exteriores
compatibles y 5 panorámicas. C02, C07, C08, C09 y C10 dependen de vistas
exteriores. C05 tiene variedad de ángulos limitada en tres vistas de
calle. La hoja muestra también dos vistas del mismo recorrido con
dirección parecida entre C03 y C09, separadas por 78 m. Distinto JPEG
y distinta posición pueden conservar elementos redundantes. La
distorsión de las panorámicas y las sombras de algunas fachadas limitan
la revisión de detalle a baja resolución. Queda por revisar sobre
cada celda qué encuadre aporta evidencia visual y qué vistas conviene
descartar. [Inventario, atribuciones y trazabilidad](../.runtime/dq-flex-multivisual-10x4-e1/audit.json) ·
[Hoja de contacto privada](../.runtime/dq-flex-multivisual-10x4-e1/panel-contact-sheet.jpg)

### Tokens medidos con el processor oficial

| Panel | Imágenes al processor | Tokens visuales | Entrada total | Entrada más 1.024 | Memoria contabilizada |
|---|---:|---:|---:|---:|---:|
| Fotos a resolución de caché | 39 | 38.983 | 39.655 | 40.679 | 18,30 GiB |
| Fotos con lado máximo 560 px | 39 | 10.800 | 11.472 | 12.496 | 16,30 GiB |
| Fotos con lado máximo 448 px | 39 | 6.928 | 7.600 | 8.624 | 16,03 GiB |
| Mosaicos 672 px, uno por celda | 10 | 5.760 | 6.435 | 7.459 | 15,94 GiB |
| Hasta dos fotos a 560 px por celda | 20 | 5.540 | 6.041 | 7.065 | 15,92 GiB |
| Una foto a 560 px por celda | 10 | 2.720 | 3.131 | 4.155 | 15,72 GiB |

El processor CPU de la revisión fijada aceptó todos los casos y confirmó
el conteo de marcadores de imagen. Cada foto se agrupa bajo una celda explícita
(`C01-F1` y sucesivas) y los mosaicos fijan el orden de lectura por
filas. Se prueba el contexto E1 real. El tope posicional de texto del
checkpoint es 128.000. Contextos de rondas futuras deben pasar su propio
presupuesto antes de autorizarse. El worker DQ-Pilot vigente tiene un
contrato de cuatro imágenes. La ampliación requiere un perfil de entrada
experimental con preflight y validación explícita.

La última columna suma 15,45 GiB de shards BF16, `pixel_values` del
processor y KV BF16 teórica a capacidad de entrada más 1.024 tokens,
con 57.344 bytes KV por token. La cifra excluye activaciones, temporales
de atención y visión, asignador, buffers adicionales y reserva de
cgroup. El contexto más grande tiene **10,3×** los tokens visuales
del E1 ejecutado y una caché KV estimada de 2,17 GiB. Su latencia y
pico de memoria continúan por medir. GB10 comparte DRAM. El margen real
requiere calificar carga y prefill con DQ56 por separado. La resolución
completa en CPU amplifica precisamente la espera al primer token
que dominó E1. Los mosaicos reducen tokens y sacrifican resolución de
cada vista. La vista individual a 560 px permite un primer control
sin combinar fotos. [Qwen2.5-VL y presupuesto visual](https://github.com/QwenLM-corp/Qwen2.5-VL/blob/main/README.md) ·
[Memoria compartida en DGX Spark](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html)

## Decisión y arquitectura propuesta

1. Cerrar la revisión ciega de E1, con evaluación expresa del idioma y del
   referente espacial. Si la calidad es aceptable, E0 y E2 quedan como
   pares pendientes de autorización para comprobar la mediana. Si la
   calidad falla, calificar el mensaje antes de gastar los dos pares.
   Como el TTFT sigue en 129,47 s, la prioridad de rendimiento es
   calificar carga y prefill de GPU GB10 de forma controlada.
2. Preparar **Top-10 × 1 a 560 px** como primer brazo multivisual,
   sujeto a revisar las vistas exteriores y a validar una entrada de diez
   imágenes. Comparar después con Top-10 × 2 a la misma resolución si
   la segunda perspectiva aporta evidencia. Reservar las 39–40 vistas
   para un escalado con preflight propio si la cobertura lo justifica.
   El diseño admite hasta tres iteraciones con una principal y hasta dos
   aclaraciones relacionadas por iteración. Cada respuesta conjunta
   actualiza Qwen textual y CT2L. Se persisten ranking, historial,
   reserva e identidades visuales de cada etapa.
3. La arquitectura futura usa Top-10 CT2L para DialogueVPR y persiste
   Top-50 para el reranker. Incorpora un verificador geométrico con
   `source.osm` y Qwen3-VL-8B con dos o cuatro fotos por candidato.
   Conserva puntuaciones CT2L, OSM y VLM separadas, con procedencia.
   El GT se reserva para evaluación y para estratificar casos de
   desarrollo después de congelar candidatos y fotos. El modelo
   recibe el contexto visual y de diálogo sin GT. Esta fase generó
   únicamente E1 conciso. El panel ampliado solo se preprocesó.
