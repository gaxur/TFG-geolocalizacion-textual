# Resultado de FLEX-ES-CONCISE-01 E1

El ensayo del 24 de noviembre de 2026 verificó el permiso y repitió el
preflight bajo StageLease. Se ejecutaron una carga CPU BF16/SDPA y una
generación con cuatro imágenes, sin reintento ni fallback. El modelo llegó
a EOS o al token de parada. El host rechazó el formato y el supervisor
emitió `FAILED`. La transacción conservó íntegra la salida nativa.
UUID `f70cf875-0787-44cc-ba70-7ade2cc7d905`.
[Plan y configuración](DQ_FLEX_ES_CONCISE_01.md)
· [Análisis verificable](../.runtime/dq-flex-es-concise-01/E1/analysis.json)
· [Terminal](../.runtime/dq-flex-es-concise-01/E1/inbox/terminals/f70cf875-0787-44cc-ba70-7ade2cc7d905.json).

## Latencia y recursos

| Variante | Entrada total / visual | Carga medida | TTFT | Decodificación tras primer token | Generación | Tokens generados |
|---|---:|---:|---:|---:|---:|---:|
| Q2 histórico | 4.025 / 3.774 | — | 128,21 s | 375,18 s | 503,40 s | 455 |
| FLEX-CPU-CONCISE-01 | 4.044 / 3.774 | 3,20 s | 129,47 s | 42,73 s | 172,21 s | 55 |
| FLEX-ES-CONCISE-01 | 4.108 / 3.774 | Sin registro separado | 130,94 s | 133,49 s | 264,43 s | 169 |

FLEX-ES redujo la generación **47,47 %** frente a Q2 y tardó **53,56 %
más** que FLEX-CPU-CONCISE-01. Tras el primer token decodificó a
1,259 tokens/s, frente a 1,264 del control conciso. El tiempo total
observado entre la escritura de la aprobación y el terminal fue
293,83 s. La tasa sobre toda la generación fue 0,639 tokens/s.
El registro de fallo acredita una carga y una generación. En la ruta
de rechazo, el runtime conserva metadatos de generación y la
telemetría de carga separada queda sin escribir.

Con el tokenizer fijado, el texto nativo dio 168 tokens sin especiales,
distribuidos en 106 de razonamiento, 21 de pregunta, 23 del bloque
adicional de respuesta y 18 de delimitadores o frontera entre bloques.
El contador de generación fue 169. SHA-256 de los bytes del
archivo nativo `57361b0bd7138e2f75b3522d20cfd12595062fc2ed3e6e7c3f01796b9eaace47`.
[Salida nativa privada](../.runtime/dq-flex-es-concise-01/E1/execution/private/native-output.json)
· [Metadatos](../.runtime/dq-flex-es-concise-01/E1/execution/private/generation-metadata.json).

DQ56 registró 262 muestras `OK`. Máximos muestreados de 17,40 GiB
de RSS agregado y 2,49 GiB de `memory.current`. RAM disponible mínima
de 88,60 GiB. PSI avg10 global y local de 0,00 %, con 1 µs global
acumulado tanto en `some` como en `full`, cuyos contadores se solapan.
Sin incrementos de reclaim directo, actividad de swap u OOM en
los contadores registrados. El supervisor verificó la salida del worker,
la retirada del cgroup y la liberación de StageLease.
[Monitor DQ56](../.runtime/dq-flex-es-concise-01/E1/dq56-control/monitor.jsonl)
· [Recibo StageLease](../.runtime/stagelease/0561b7ad9da52b14946537cbc222dff6cf086809c54544098a2d4adededd931c.release.json).

## Calidad

**Evaluación automática.** `native_output:format_invalid`. El bloque
`<question>` contiene una interrogativa completa. El modelo siguió
generando con `<answer>`, fuera del formato que acepta el host. El
resultado quedó sin publicar. [Decisión del host](../.runtime/dq-flex-es-concise-01/E1/execution/host-decision.json).

**Revisión dirigida del panel y el historial.** Inspección cualitativa
con conocimiento de las variantes. La puerta rectangular es un detalle
nuevo y el anclaje en la fachada con soportales evita una referencia a
izquierda o derecha. La inspección usa las cuatro vistas y el historial,
sin GT.

| Criterio | Q2 histórico | FLEX-CPU-CONCISE-01 | FLEX-ES-CONCISE-01 |
|---|---|---|---|
| Idioma | Español | Inglés | Español |
| Novedad | Consulta el pavimento de la plaza, ausente del historial | El tipo de edificio podría aportar un dato, aunque ya se describió la esquina | La forma y posición de una puerta son nuevas |
| Discriminación | El adoquinado visible en las vistas 2 y 4 se distingue del asfalto de la vista 3. Encuadre insuficiente en la vista 1 | La categoría del edificio queda abierta y depende de identificar el lado | Se ven arcos y soportales en las vistas 2 y 4. El encuadre no permite verificar de forma fiable una puerta rectangular centrada en la fachada concreta |
| Redundancia | La aclaración ayuda, aunque mezcla material y formato y solapa opciones | Vuelve al edificio del lado que el testigo ya caracterizó | Usa los soportales como ancla y pregunta un atributo distinto, sin aclaraciones |
| Ambigüedad | Plaza identificable. Piedra y adoquines pueden coexistir | Izquierda depende del sentido de observación | Fachada identificable por el historial. El centro de una fachada larga puede ser difícil de fijar |
| Facilidad de respuesta | Media-alta si el testigo vio el pavimento | Baja sin una categoría clara o un punto de vista compartido | Sí/no sencillo si se ve la puerta y puede ubicarse su posición |
| Coherencia | Continúa con un elemento de la plaza | Mantiene la escena, con un cambio de idioma | Retoma la fachada sin pedir de nuevo su estilo |
| Utilidad descriptiva | Añade un rasgo del suelo directamente utilizable | Depende de una respuesta específica y de resolver el lado | Puede añadir un detalle concreto de fachada. Su valor discriminativo queda incierto |

**Revisión humana ciega.** La [ficha de tres variantes](../.runtime/dq-flex-es-concise-01/E1/blind-review/revision.html)
está generada y verificada, con orden aleatorio, códigos opacos, preguntas
literales, cuatro vistas e historial común. La clave privada está
fuera de la carpeta de revisión. Quedan pendientes las puntuaciones
de un revisor independiente. El rechazo estructural se conserva
como resultado del brazo completo y la revisión ciega valora por
separado la pregunta literal. Un panel de desarrollo deja por
establecer la equivalencia científica y el efecto sobre los rankings.

## Siguiente experimento

Priorizar una prueba offline de delimitación a nivel de tokens que
termine la decodificación al cerrar un bloque `</question>` válido.
Sobre la salida archivada, el prefijo literal hasta ese cierre pasa
el validador estructural. Esa prueba de prefijo no aplicó un criterio
de parada durante la generación y conserva el terminal `FAILED`.
Antes de una nueva inferencia, cubrir cierres repartidos entre tokens,
cierres ausentes y texto sobrante, con un registro de latencia que
persista incluso si el host rechaza la salida.
[Recibo de la prueba de prefijo](../.runtime/dq-flex-es-concise-01/E1/closed-question-fixture.receipt.json).

Top-10 × 1 a 560 px queda como primer perfil visual ampliado tras
una salida válida y una valoración prometedora. El [perfil B
preprocesado](../.runtime/dq-multivisual-profiles-e1-v1/profiles.json)
tiene diez imágenes y 2.720 tokens visuales. El worker vigente
exige cuatro imágenes y la evaluación oficial elige cuatro por
ronda. El brazo ampliado requiere contrato propio y revisar en
particular la cobertura exterior de C02 y C10. Top-10 × hasta
4 a 448 px conserva 39 fotos únicas y 6.928 tokens visuales.
[Evaluación oficial fijada](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py#L453-L467).

La [propuesta Batch offline](../.runtime/dq-flex-es-concise-01/batch-offline-design.json)
fija la referencia archivada de E0 y la secuencia de preguntas,
respuestas humanas y actualización final. Los rankings intermedios
requieren petición explícita y ejecución real. El adaptador y
la comparación con Flexible quedan pendientes. Se mantiene
Flexible como arquitectura preferente.
