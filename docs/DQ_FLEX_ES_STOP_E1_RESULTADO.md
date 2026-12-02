# Resultado FLEX-ES-CONCISE-STOP-01 E1 y plan multivisual B

Una carga y una generación CPU autorizadas para
`11f916f2-3f65-4c5d-8254-fa4350fdd899`. El preflight repetido bajo
StageLease registró 91,17 GiB de RAM disponible mínima y PSI avg10
de 0,00 %. El worker acabó con código 0, el host aceptó la estructura
y el motivo de generación fue `question_block_closed`. Se conservó
entero el bloque de pregunta junto al de razonamiento. El texto nativo
terminó al cerrar `question` y no emitió `answer`. El servidor aplicó
el mismo prompt, historial, checkpoint y validador que en el
[control sellado](DQ_FLEX_ES_CONCISE_STOP_01.md).

El primer postflight vio el cgroup vacío pero presente. El supervisor
emitió `FAILED` y retuvo StageLease por `host_cgroup_not_removed`.
El runtime había cerrado y el monitor registró `SUCCEEDED` como
veredicto de ejecución del worker. Tras verificar el lease, la unidad,
el identificador de invocación, el código de salida y la ausencia de
procesos, se retiró exclusivamente el cgroup vacío de esta ejecución.
La reconciliación acreditó el cierre y liberó StageLease. Se conserva
el terminal original como `FAILED`. Se consumió una carga y una
generación, con cero reintentos, cero fallback y cero GT.
[Análisis](../.runtime/dq-flex-es-concise-stop-01/E1/analysis.json)
· [Terminal](../.runtime/dq-flex-es-concise-stop-01/E1/inbox/terminals/11f916f2-3f65-4c5d-8254-fa4350fdd899.json)
· [Recibo de liberación](../.runtime/stagelease/75eac4247669d44aec31b3a0bc90f4b7d937027b8c29d233c9900ec6a0b76fe2.release.json).

## Métricas del intento autorizado

| Variante | Generación | TTFT | Decodificación tras primer token | Tokens generados |
|---|---:|---:|---:|---:|
| Q2 histórico | 503,40 s | 128,21 s | 375,18 s | 455 |
| FLEX-CPU-CONCISE-01 | 172,21 s | 129,47 s | 42,73 s | 55 |
| FLEX-ES-CONCISE-01 | 264,43 s | 130,94 s | 133,49 s | 169 |
| FLEX-ES-CONCISE-STOP-01 | 239,52 s | 130,16 s | 109,36 s | 139 |

Carga CPU de 3,38 s, con 729 parámetros mapeados. Tiempo interno del
runtime de 243,43 s y 269,30 s entre la escritura de la aprobación y
el terminal inicial. La reconciliación de recursos se realizó después.
La entrada fue de 4.108 tokens, de los que 3.774 fueron visuales.
A partir del primer token, 1,262 tokens/s. La retokenización atribuye
106 tokens al razonamiento, 21 a la pregunta y 12 a delimitadores
y fronteras.

Frente a FLEX-ES-CONCISE-01, se midieron 30 tokens generados menos,
24,12 s menos de decodificación y 24,91 s menos de generación
(9,42 %). El replay había estimado 29 tokens de texto retokenizado
y 23,04 s. La cuenta generativa incluye la diferencia observada
de un token entre la salida del control y su retokenización.
El ahorro real de decodificación superó la estimación en 1,08 s.
La parada produjo la misma pregunta literal. La generación fue
52,42 % más rápida que Q2 y 39,09 % más lenta que FLEX-CPU.
[Metadatos privados](../.runtime/dq-flex-es-concise-stop-01/E1/execution/private/generation-metadata.json)
· [Salida nativa](../.runtime/dq-flex-es-concise-stop-01/E1/execution/private/native-output.json).

DQ56 registró 239 muestras `OK`. RSS agregado máximo muestreado
de 17,42 GiB y `memory.current` máximo de 2,51 GiB. RAM disponible
mínima de 88,52 GiB. PSI avg10 global y de cgroup de 0,00 %, sin
deltas de PSI, reclaim directo, swap u OOM en los contadores observados.
[Monitor DQ56](../.runtime/dq-flex-es-concise-stop-01/E1/dq56-control/monitor.jsonl).

## Forma, calidad y corrección espacial

El intento real produjo una interrogativa en español y cero
aclaraciones. Las combinaciones de dos y tres interrogativas
relacionadas quedaron verificadas offline. La revisión dirigida
identifica una puerta rectangular como detalle nuevo y testeable
de una fachada ya descrita. La expresión «en su centro» exige que
el testigo pueda reconocer el conjunto de la fachada. Las vistas
permiten contrastar soportales y arcos, con evidencia insuficiente
sobre la posición exacta de la puerta. El resultado es prometedor
para un piloto de más cobertura. Queda sin demostrar su capacidad
para mejorar el ranking. STOP y su control español se presentan
con sus textos literales y cuentan como la misma pregunta cuando
se interpreta la evidencia de calidad.

La [ficha ciega de cuatro brazos](../.runtime/dq-flex-es-concise-stop-01/E1/blind-review/revision.html)
contiene panel, historial y preguntas con códigos opacos. Incluye
novedad, discriminación, redundancia, orientación, facilidad de
respuesta y utilidad para refinar la descripción o el ranking. La
puntuación humana independiente permanece pendiente. La decisión
estructural y la publicación supervisada se conservaron como
resultados distintos.

Tras cerrar STOP, se preparó una [corrección localizada del validador](../.runtime/dq-flex-es-spatial-validator-01/spatial-validator.patch)
fuera del código sellado de STOP y B. La corrección permite la
cláusula previa «Mirando hacia la plaza, ¿…?», conserva el texto
literal, aplica los filtros al conjunto y la detección de
redundancia al cuerpo interrogativo. Pasó doce casos offline, con
referentes espaciales, una a tres interrogativas, rechazo de
referencias internas, preguntas incompletas, exceso de
interrogativas y redundancia. Los puntos cardinales conservan
su requisito de evidencia semántica.
[Recibo del validador](../.runtime/dq-flex-es-spatial-validator-01/offline.receipt.json).

## Siguiente experimento real

B terminó en SUCCEEDED. [Resultado y plan C](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).
La configuración sellada usó el Top-10 archivado con una
foto de hasta 560 px por celda, 2.720 tokens visuales y 3.097 totales.
Conserva checkpoint, CPU BF16/SDPA, mensaje de sistema español,
historial, parámetros generativos y criterio de parada de STOP.
Cambian el panel y su empaquetado. El ranking, la reserva y la
asociación de cada foto se ligan al plan. Las coordenadas, el
rumbo calculado y la secuencia se usan en el estudio de
procedencia y vistas complementarias, fuera del prompt. Se
conserva la revisión dirigida de cobertura para C02, C07, C08,
C09 y C10. [Configuración y metadatos](DQ_FLEX_ES_CONCISE_STOP_01.md#mapillary-y-multivisual).

La ampliación experimental valida los conteos de B y C, los
grupos, los JPEG únicos y el presupuesto de contexto. Mantiene el
contrato histórico de cuatro imágenes para las demás sesiones.
El supervisor sella el número autorizado de entradas. La prueba
de integración verificó el paso de diez imágenes por el backend
CPU con el procesador oficial y un decodificador simulado.
La comprobación del grupo C verificó nueve candidatos con cuatro
fotos y uno con tres. El worker oficial y los datos publicados se
calificaron en el régimen original de cuatro, de modo que B
mide compatibilidad real y C comprobará el uso de perspectivas.
[Fixture integrado](../.runtime/dq-flex-es-stop-multivisual/B/backend-fixture.receipt.json).

El puerto experimental añade un cierre limitado a un cgroup propio
acreditado y vacío, con el worker terminado y StageLease asociado.
Repite después el postflight para acreditar retirada. Un fixture
probó que el cierre rechaza un lease ajeno. DQ56 y StageLease
conservan sus implementaciones y guardas originales.
[Fixture de cierre](../.runtime/dq-flex-es-stop-multivisual/B/cgroup-fixture.receipt.json).

| Identidad de B | Valor |
|---|---|
| UUID | `ef9d56bc-602e-4336-bba3-76a27f4fee8c` |
| SHA-256 canónico del plan | `2b7e20e5824a036247eba77c039d9e0b80b9cf56bfdb7c0eb38356a67e2da9ac` |
| SHA-256 canónico de la operación | `67600445876226056f395b1cce2a1e3652433f5997c348c6154c7cf31986c98c` |
| SHA-256 del archivo de preflight | `8b07e950d301d111a971a6e25142a39e3fc68b03d2e949c74c3b03ac30caf2aa` |

`PASS_NO_INFERENCE` con StageLease libre, 91,00 GiB de RAM
disponible mínima, PSI avg10 de 0,00 % y cgroup de 32 GiB.
El supervisor repite el preflight bajo StageLease. El permiso de
B debe cubrir una carga y una generación CPU, con cero
reintentos y cero fallback. [Plan B](../.runtime/dq-flex-es-stop-multivisual/B/packet/plan.pending.json)
· [Preflight B](../.runtime/dq-flex-es-stop-multivisual/B/preflight.cpu.json).

```bash
# Desde la raíz del repositorio, con la aprobación específica de B.
campaign="$PWD/.runtime/dq-flex-es-stop-multivisual"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_e1_multivisual run-authorized --profile B \
  --authorization "$campaign/B/approval.operator.json" \
  --approved-sha256 "${FLEX_B_APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

Tras B, evaluar aceptación, latencia, presión y evidencia visual
antes de sellar C. El lanzamiento real de C con **39 JPEG únicos
a 448 px y 6.928 tokens visuales** se mantiene como hito antes de
elegir la arquitectura. El perfil C tiene adaptación supervisada
y requiere un terminal B conforme, revisión de calidad, su propio
preflight y autorización. Cuatro mosaicos y 2.304 tokens visuales
quedan como alternativa si falla la admisión superior a cuatro
entradas. Diez mosaicos y 5.760 tokens visuales se reservan para
evaluar agrupación y pérdida de detalle cuando haya evidencia
de que aporta valor. Flexible sigue como preferencia y Batch
como alternativa pendiente de comparación real.
