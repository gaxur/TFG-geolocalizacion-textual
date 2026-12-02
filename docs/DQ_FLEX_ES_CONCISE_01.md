# DialogueVPR en CPU y cierre provisional de GPU

El ensayo **FLEX-ES-CONCISE-01 E1** se ejecutó una vez con autorización.
[Resultado, métricas y revisión ciega](DQ_FLEX_ES_E1_RESULTADO.md).
El plan sellado usa el panel archivado de cuatro JPEG en el mismo orden,
el historial literal de E1 y el checkpoint oficial fijado
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` en CPU BF16/SDPA. Frente a
FLEX-CPU-CONCISE-01, el único cambio en el contenido enviado al modelo
es el mensaje de sistema. Se conservaron greedy, penalización 1,05,
semilla de instrucción 42, caché KV y límite de 1.024 tokens. La solicitud
del modelo excluye GT, coordenadas, rangos y puntuaciones.

## Cierre provisional de GPU

G0 acreditó BF16/SDPA en una sonda sin pesos. G1 original, G1 pinned v2
y G1 pinned v3 quedaron detenidas bajo las condiciones de carga y
protección vigentes. En v3 los cuatro SHA se verificaron antes de CUDA
y DQ56 terminó la operación en `STOPPED_MEMORY` por PSI global tras
confirmar 58 parámetros y 454 bloques. La reconciliación acreditó la
retirada del cgroup y liberó StageLease. La carga íntegra y RoPE en GPU
quedaron sin acreditar. El resultado se circunscribe a estas condiciones
y deja abierta la compatibilidad de DQ-Pilot con GB10.

| Evidencia conservada | Localización |
|---|---|
| G0 BF16/SDPA, configuración, sonda y DQ56 | [Expediente G0](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutada-y-g1-preparada) |
| G1 original, carga progresiva, descriptores y RoPE | [Expediente G1](DQ_GB10_QUALIFICATION_E1.md#g1-detenida-por-dq56) |
| G1 pinned v2 y búfer reutilizable de 8 MiB | [Expediente v2](DQ_G1_PINNED_DIAGNOSIS.md#resultado-del-intento-autorizado-g1-pinned-v2) |
| G1 pinned v3, verificación previa, read leases, código sellado y guardas | [Expediente v3](DQ_G1_PINNED_DIAGNOSIS.md#resultado-g1-pinned-v3-y-cierre-provisional) |

Los expedientes enlazan a los planes, implementaciones, configuraciones,
trazas y recibos privados conservados. Una reapertura requiere una
alternativa claramente diferenciada, evidencia nueva y autorización
específica. La finalización de DialogueVPR continúa por CPU.

## Plan sellado y preflight

| Identidad | Valor |
|---|---|
| UUID | `f70cf875-0787-44cc-ba70-7ade2cc7d905` |
| SHA-256 canónico del plan | `c377478b3677b06922db91650d5f53085351eb7ec72286978dae29e6159dc73a` |
| SHA-256 canónico de la operación | `0561b7ad9da52b14946537cbc222dff6cf086809c54544098a2d4adededd931c` |
| SHA-256 de la solicitud | `e3847d4e7a0cb5a6b653f14ceedb29f5087f2b69b2c8bdeab5b83f31ad3c88a7` |
| SHA-256 del mensaje de sistema | `1e05c14e0c8eccc5abbed3a8c35f504ff5f48b375b8481ffa592a1d981004a3c` |
| SHA-256 de los bytes del preflight | `26975ed38977699c5e39bf59e30a23db50ffb3f2e949e5a84ba269f9d4bedfd3` |

[Plan privado](../.runtime/dq-flex-es-concise-01/E1/packet/plan.pending.json)
· [Solicitud](../.runtime/dq-flex-es-concise-01/E1/packet/request.json)
· [Recibo del procesador](../.runtime/dq-flex-es-concise-01/E1/packet/processor.json)
· [Preflight](../.runtime/dq-flex-es-concise-01/E1/preflight.cpu.json).

El mensaje español exige una pregunta principal sobre un contraste
visual que siga abierto, hasta dos aclaraciones relacionadas cuando
ayuden a una respuesta conjunta, referentes reconocibles en la escena
y un razonamiento breve de una o dos frases. Evita izquierda y derecha
sin punto de vista explícito y menciones a fotos, candidatos o etiquetas.
Se selló esta redacción a partir de la propuesta previa, reforzando la
orientación espacial y la obligación de aportar información nueva.

**PASS_NO_INFERENCE** el 24 de noviembre a las 19:44 CET. Se verificaron
identidades, imágenes, orden, rejillas, plantilla y auxiliares del
checkpoint. El procesador midió 4.108 tokens de entrada, incluyendo
3.774 visuales. El worker pasó `--validate-only` con CPU, sin red,
cgroup de 32 GiB y cero cargas de pesos y generaciones. StageLease
estaba libre. RAM disponible mínima de 91,08 GiB y PSI avg10 de 0,00 %.
Sin deltas bloqueantes de swap, reclaim u OOM en las cinco muestras.
El arranque autorizado comprueba los shards antes de cargar los pesos.

La preparación usa una [copia aislada del runtime integrado](../.runtime/dq-flex-es-concise-01/source/scripts/run_dq_flexible_concise.py)
con la extensión estricta para la sesión española. Sus archivos
relevantes quedan ligados al plan. La rama experimental comparte
la raíz StageLease del repositorio. El supervisor repite el
preflight vivo al reclamar el permiso. El alcance es una carga, una
generación y cero reintentos, con la política CPU histórica. Una parada
conserva el terminal y los recibos. Si el cierre queda interrumpido se
usa `reconcile` sobre el mismo paquete.

La aprobación de un solo uso debe identificar el UUID y el SHA del
plan y fijar la caducidad. Tras recibirla, se materializa
`approval.operator.json` con contrato `atlas-dq53-operator-approval-v1`,
ambos SHA canónicos, `expires_at` ISO-8601 en UTC,
`mode: real`, `maximum_launches: 1` y `approved: true`.
El fichero se serializa con `native_bytes` y se pasa su SHA-256 al lanzador.

```bash
# Desde la raíz del repositorio, tras recibir la autorización específica.
campaign="$PWD/.runtime/dq-flex-es-concise-01"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_flexible_concise run-authorized --spanish-e1 --stage E1 \
  --authorization "$campaign/E1/approval.operator.json" \
  --approved-sha256 "${FLEX_ES_APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

## Comparación pareada y revisión ciega

| Variante | Generación | TTFT | Tokens generados |
|---|---:|---:|---:|
| Q2 histórico | 503,40 s | 128,21 s | 455 |
| FLEX-CPU-CONCISE-01 | 172,21 s | 129,47 s | 55 |
| FLEX-ES-CONCISE-01 | Pendiente | Pendiente | Pendiente |

Guardar TTFT, tiempo tras el primer token, tokens generados, EOS,
tokens/s y tiempo total de operación. Registrar también los máximos
muestreados de RSS y cgroup. Interpretar la latencia junto con la
revisión semántica. Una reducción de tokens por sí sola carece de
valor si pierde novedad, discriminación o facilidad de respuesta.

El [generador de ficha](../.runtime/dq-flex-es-concise-01/prepare-blind-review.py)
ya produjo una [ficha de control de dos brazos](../.runtime/dq-flex-es-concise-01/E1/blind-review-controls/revision.html).
Para la comparación principal se usará un revisor sin exposición previa
a las preguntas. Tras el terminal del tercer brazo, ejecutar el generador
sin argumentos. Presenta el panel y el historial comunes, las preguntas
literales en orden aleatorio y códigos opacos. La clave se conserva en
un archivo privado fuera de la carpeta de revisión.

Puntuar idioma, novedad, discriminación, redundancia, ambigüedad,
facilidad de respuesta, coherencia con el historial y utilidad para
actualizar la descripción. Usar 0, 1 o 2, con evidencia del referente,
una respuesta plausible y el dato nuevo que aportaría. Registrar fallos
de estructura y salidas sin pregunta evaluable, incluido cualquier
terminal sin salida. La validez estructural sirve como control de forma.
La evidencia científica requiere revisión perceptual y semántica y,
para afirmar refinamiento de candidatos, rankings observados. E1 es un
caso de desarrollo.

## Multivisual en CPU

| Perfil | Entradas visuales | Tokens visuales | Uso previsto |
|---|---:|---:|---|
| A · E1 original | 4 JPEG | 3.774 | Control |
| B · Top-10 × 1 a 560 px | 10 JPEG | 2.720 | Primer brazo ampliado |
| C · Top-10 × hasta 4 a 448 px | 39 JPEG únicos | 6.928 | Condicionado al valor demostrado de perspectivas adicionales |
| D · Un mosaico por candidato | 10 mosaicos | 5.760 | Comparación condicional de agrupación y detalle |
| Cuatro candidatos con un mosaico cada uno | 4 mosaicos | Por medir con sus JPEG | Alternativa si persiste el límite práctico de cuatro entradas |

El worker local exige cuatro JPEG únicos, referencias I1–I4 y
correspondencia uno a uno con C1–C4. Los perfiles de diez o más entradas
requieren un contrato experimental explícito del panel, solicitud y
validación. Cuatro mosaicos cumplen el conteo del worker y requieren
verificar la generación, procedencia y legibilidad del nuevo panel.
El [procesador local ya midió A–D](DQ_FLEX_E1_MULTIVISUAL.md#tokens-medidos-con-el-processor-oficial).
El checkpoint es Qwen2.5-VL y la evaluación oficial recorta a cuatro
las imágenes que entrega al questioner por ronda. El código formatea
una imagen por rótulo de candidato. El diseño de datos de
entrenamiento usa cuatro vistas por turno, con una objetivo, una
positiva del mismo lugar y dos negativos difíciles. Esa pareja
acredita exposición a vistas de un mismo lugar. La agrupación explícita
de hasta cuatro perspectivas por cada una de diez celdas requiere
validación de comportamiento. [Diseño y fuentes de entrenamiento](https://arxiv.org/abs/2607.14115)
· [Evaluación oficial fijada](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py#L445-L470).

Tras evaluar E1, el primer perfil ampliado candidato es B. Congelar
celdas y fotos con el ranking archivado y revisar cobertura y vistas
exteriores. Antes de autorizarlo, acreditar presupuesto, orden,
mapeo foto–celda y preflight de su contrato. Tras B, considerar
un contraste acotado con una segunda perspectiva por celda si aporta
evidencia nueva. Pedir al revisor que compruebe si la pregunta
mantiene el mismo referente entre perspectivas y si atribuye un
rasgo a la celda correcta. C y D quedan condicionados a esa evidencia
y a la latencia observada. Un procesador que acepte las imágenes
solo acredita el formato y el presupuesto.

## Flexible y Batch

| Paso | Flexible, preferente | Batch, alternativa |
|---|---|---|
| DQ-Pilot | Hasta tres rondas. Cada una usa el panel de la etapa actual y emite una principal con aclaraciones opcionales | Una llamada en E0 que devuelve hasta tres turnos ordenados, cada uno con una principal y aclaraciones opcionales |
| Respuesta | Una respuesta humana conjunta por ronda | Una respuesta humana conjunta por pregunta principal, en orden y sin regenerarlas |
| Actualización | Qwen textual y CT2L después de cada respuesta. El ranking resultante alimenta el panel siguiente | Una actualización Qwen textual y CT2L tras las respuestas. Ranking intermedio únicamente por petición explícita y mediante ejecución real registrada |
| Evidencia | Historial, panel, ranking y tiempos por ronda | Preguntas fijadas antes de las respuestas, historiales sucesivos, ranking final y cualquier ranking solicitado |

La alternativa Batch necesita un contrato propio para la lista
ordenada de turnos y sus respuestas. El formato Flexible actual
representa una sola respuesta conjunta y no puede codificar tres
turnos independientes. El plan comparativo fija el mismo E0, panel,
checkpoint y criterios de selección visual, con las mismas reglas
para respuestas humanas. Mide latencia de servicio y tiempo de
espera humana por separado, calidad ciega por ronda y utilidad de
los cambios efectivamente observados en el Top-10 y el ranking final.
Conservar el número de llamadas, los paneles, la procedencia y los
rankings reales. Los rankings intermedios de Batch solicitados se
registran con su coste. La arquitectura final se decide con resultados
reales. La ejecución comparativa queda fuera de la autorización E1.
