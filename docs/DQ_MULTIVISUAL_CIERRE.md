# Cierre de la experimentación multivisual de DialogueVPR

El perfil definitivo es **B**, Top-10 de CT2L con un JPEG por candidato
y lado máximo de 560 px. C2 terminó en `STOPPED_MEMORY`. Se aplica
la regla acordada de adoptar B tras un fallo de C2. Se cierra la
experimentación visual con esta única ejecución C2. El siguiente paso
es el par Flexible–Batch en H33 con B.

## Ejecución autorizada de C2

Se verificaron el UUID `663c60b4-6a4b-4505-bb55-daac49912fb1`,
el SHA-256 canónico del plan
`4c64761798e954bf675356424a81b25ec1b7b2de0458243b99f462582a45cdfc`
y el de operación
`65066a59d7a41fa2620afc621ecc01d346b83cf162db4c5f42278e5c5db4aa93`.
La autorización estaba vigente hasta el 25 de noviembre a las 23:59 CET.
El preflight obligatorio bajo StageLease confirmó 91,07 GiB de RAM
disponible mínima, PSI avg10 de 0,00 %, cgroup de 32 GiB y cero deltas
bloqueantes. Se completó una carga del checkpoint oficial en CPU
BF16/SDPA y se inició una generación, con cero reintentos y fallback.
[Plan y configuración](DQ_MULTIVISUAL_C2_PLAN.md)
· [Recibo del intento](../.runtime/dq-flex-es-stop-multivisual-c2/C2/analysis.json).

Se decodificaron y verificaron los 20 JPEG sellados y sus fuentes con
SHA-256. Cada candidato del Top-10 tuvo dos vistas consecutivas en
el prompt, de secuencias distintas, con su fotografía primaria de B.
El procesador oficial midió 3.552 tokens visuales y 3.949 totales
en preparación. El worker real alcanzó `GENERATE_STARTED` con ese
paquete. Queda acreditado el inicio de generación con veinte entradas.
La generación completa con ese perfil quedó sin demostrar.
Se conservaron el prompt de sistema español, el historial y los
parámetros del control, Flexible y el criterio `question_block_closed`.
El paquete excluyó GT.
[Selección y procedencia](../.runtime/dq-flex-es-stop-multivisual-c2/selection.json)
· [Journal](../.runtime/dq-flex-es-stop-multivisual-c2/C2/execution/request-journal.json).

DQ56 tomó 76 muestras OK y una STOP a los 79,60 s de su primera muestra.
El contador global `pswpin` subió dos páginas en 1,058 s y el swap
usado global bajó 8 KiB. La guarda registró `host_swap_or_oom`
y el supervisor `host_resource_guard`. Los contadores locales de
swap, reclaim y OOM tuvieron delta cero. La PSI global y local
permaneció en 0,00 % avg10, con cero incremento acumulado en
`some` y `full` durante la ventana. El contador global de swap
carece de atribución por proceso. El supervisor registró terminación
del worker con código 15, retirada del cgroup propio y liberación de
StageLease. Las comprobaciones posteriores de recursos fueron conformes.
[Monitor](../.runtime/dq-flex-es-stop-multivisual-c2/C2/dq56-control/monitor.jsonl)
· [Terminal](../.runtime/dq-flex-es-stop-multivisual-c2/C2/inbox/terminals/663c60b4-6a4b-4505-bb55-daac49912fb1.json)
· [Recibo de StageLease](../.runtime/stagelease/65066a59d7a41fa2620afc621ecc01d346b83cf162db4c5f42278e5c5db4aa93.release.json).

El intento terminó sin salida nativa archivada. La comprobación
independiente se ejecutó y registró `NOT_EVALUABLE` para ambos
validadores, incluido el espacial corregido. El resultado oficial
se conservó. El español, la estructura, la parada de bloque, la
ausencia de `answer` y las propiedades semánticas quedan sin verificar
para C2.
[Comprobación espacial](../.runtime/dq-flex-es-stop-multivisual-c2/C2/spatial-comparison.json).

## Comparación final de A, B y C2

| Métrica | A | B | C2 |
|---|---:|---:|---:|
| Candidatos × fotos | 4 × 1 | 10 × 1 | 10 × 2 |
| Lado máximo de los JPEG | 1.024 px | 560 px | 448 px |
| Tokens visuales / totales de entrada | 3.774 / 4.108 | 2.720 / 3.097 | 3.552 / 3.949, medidos en preparación |
| Carga | 3,38 s | 3,35 s | Completada, sin duración archivada |
| TTFT | 130,16 s | 76,60 s | Sin registro |
| Decodificación tras primer token | 109,36 s | 106,06 s | Sin registro |
| Generación | 239,52 s | 182,66 s | Interrumpida |
| Aprobación a terminal inicial | 269,30 s | 221,20 s | 105,07 s hasta STOP y cierre |
| Tokens generados | 139 | 139 | Sin registro |
| RSS máximo muestreado | 17,42 GiB | 17,47 GiB | 10,38 GiB hasta STOP |
| Memoria máxima muestreada del cgroup | 2,51 GiB | 2,57 GiB | 1,90 GiB hasta STOP |
| RAM disponible mínima | 88,52 GiB | 88,47 GiB | 89,03 GiB hasta STOP |
| PSI avg10 global / local | 0,00 % / 0,00 % | 0,00 % / 0,00 % | 0,00 % / 0,00 % |
| PSI acumulada global some / full | 0 / 0 µs | 5 / 4 µs | 0 / 0 µs |
| Reclaim directo global / local | 0 / 0 | 0 / 0 | 0 / 0 |
| Lecturas / escrituras de swap del host | 0 / 0 | 0 / 0 | 2 / 0 páginas |
| OOM global / local | 0 / 0 | 0 / 0 | 0 / 0 |
| Validez estructural | Pasa | Pasa | Sin salida evaluable |
| Terminación | `question_block_closed` | `question_block_closed` | Guarda DQ56 |
| Terminal | `FAILED` por postflight inicial, cierre reconciliado | `SUCCEEDED` | `STOPPED_MEMORY`, cierre verificado |

La latencia y la memoria de C2 solo cubren el intento parcial. A y B
generaron la misma pregunta en español, sin aclaraciones ni bloque
`answer`. Preguntar por la puerta rectangular añade un atributo
al historial y su referente espacial es el centro de la fachada de
piedra con soportales. La pregunta repite el referente conocido,
mientras que la comprobación de la forma y la posición es nueva.
Puede ser difícil responder si el testigo carece de una vista frontal
completa. La discriminación entre candidatos queda por establecer.
B amplió la cobertura a diez candidatos, cerró en el mismo intento
y redujo TTFT y generación en E1 respecto de A. Los perfiles cambian
simultáneamente la cantidad de vistas y la resolución. A también
cambia la cobertura de candidatos. El efecto de cada factor queda
sin aislar y la calidad de C2 queda indeterminada.
[Resultado A](DQ_FLEX_ES_STOP_E1_RESULTADO.md)
· [Resultado B](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).

Se incorporó C2 a las fichas finales con código opaco y sin
puntuación por ausencia de salida. La puntuación humana independiente
sigue pendiente. La pasada visual puede revelar el perfil por el
número de fotografías.
[Ficha textual](../.runtime/dq-flex-es-stop-multivisual-c2/C2/blind-review/revision-textual.html)
· [Ficha visual](../.runtime/dq-flex-es-stop-multivisual-c2/C2/blind-review/revision-visual.html).

## Archivo de intentos y paso a H33

Se conservan A con cierre reconciliado, B con cierre en el mismo
intento, C interrumpido tras iniciar generación con 39 fotos por
una lectura global de swap, y C2 interrumpido con veinte fotos por
dos lecturas globales. Los terminales y recibos preservan los
intentos originales.
[Archivo de C](DQ_MULTIVISUAL_C_RESULTADO.md)
· [Registro de cierre](../.runtime/dq-flex-es-stop-multivisual-c2/closure.json).

En H33 se verificaron las diez fotografías fuente y los diez JPEG
sellados de cada brazo, su orden común y la evidencia separada del
testigo. Los dos brazos conservaron el E0 archivado y la descripción
literal. Ambos preflights posteriores a C2 dieron `PASS_NO_INFERENCE`
con los mismos UUID y hashes. Se reutilizan los planes originales.
Flexible conserva la prioridad y Batch queda como alternativa.
Quedan pendientes los permisos específicos de los brazos y la
disponibilidad de testigos. GT se reserva para evaluación con rankings
congelados.
[Plan H33 y autorización](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md)
· [Preflights de revalidación](../.runtime/dq-flex-batch-development/preflight.post-c2.json).
