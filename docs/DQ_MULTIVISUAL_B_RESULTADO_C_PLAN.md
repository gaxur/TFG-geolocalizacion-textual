# DialogueVPR multivisual B y plan C

B terminó en SUCCEEDED con una carga y una generación CPU. El
preflight bajo StageLease registró 91,13 GiB de RAM disponible mínima,
PSI avg10 de 0,00 % y cero deltas bloqueantes. Se acreditaron diez
entradas, una por celda del Top-10 archivado, con JPEG originales
identificados por SHA-256 y derivados sellados a un máximo de 560 px.
Procesador y worker coincidieron en orden de rejillas, 2.720 tokens
visuales y 3.097 totales. [Análisis](../.runtime/dq-flex-es-stop-multivisual/B/analysis.json)
· [Terminal](../.runtime/dq-flex-es-stop-multivisual/B/inbox/terminals/ef9d56bc-602e-4336-bba3-76a27f4fee8c.json).

## Comparación medida

| Métrica | A · STOP E1 | B · Top-10 × 1 |
|---|---:|---:|
| Imágenes | 4 | 10 |
| Tokens visuales / totales | 3.774 / 4.108 | 2.720 / 3.097 |
| Carga | 3,38 s | 3,35 s |
| TTFT | 130,16 s | 76,60 s |
| Decodificación tras primer token | 109,36 s | 106,06 s |
| Generación | 239,52 s | 182,66 s |
| Tiempo interno del runtime | 243,43 s | 186,55 s |
| Aprobación a terminal inicial | 269,30 s | 221,20 s |
| Tokens generados | 139 | 139 |
| Razonamiento / pregunta retokenizados | 106 / 21 | 106 / 21 |
| RSS agregado máximo muestreado | 17,42 GiB | 17,47 GiB |
| Memoria del cgroup máxima muestreada | 2,51 GiB | 2,57 GiB |
| RAM disponible mínima | 88,52 GiB | 88,47 GiB |
| Motivo de parada | question_block_closed | question_block_closed |
| Terminal | FAILED, cierre reconciliado | SUCCEEDED |

B redujo la generación 56,87 s (23,74 %) y el TTFT 53,56 s (41,15 %).
La decodificación posterior disminuyó 3,31 s, con 1,301 tokens/s
en B frente a 1,262 en A. B cambia simultáneamente la selección,
el número de candidatos y la resolución, con 1.054 tokens
visuales menos. El resultado corresponde a ese conjunto de
cambios. Los tiempos hasta terminal miden el cierre inicial.
[Control A y replay](DQ_FLEX_ES_STOP_E1_RESULTADO.md#métricas-del-intento-autorizado).

DQ56 registró 186 muestras OK. PSI avg10 de 0,00 % global y
del cgroup, con 5 µs acumulados globales some y 4 µs full,
contadores solapados. Deltas de PSI local, reclaim directo,
swap y OOM de cero. [Monitor B](../.runtime/dq-flex-es-stop-multivisual/B/dq56-control/monitor.jsonl).

## Postflight y corrección del ciclo de vida

En A el worker había salido con código 0 y MainPID=0. La
unidad transitoria seguía en exited y su cgroup existía con
populated=0. El supervisor exigía su retirada y emitió FAILED.
El registro permanece intacto. Un proceso activo o un grupo
poblado impiden el cierre. Un grupo vacío aún presente requiere
acreditar su retirada. Un fallo al acreditar identidad, ausencia
de procesos, retirada o guardas retiene el lease.

El puerto de B ya sellado reconoció el estado vacío y verificó
unidad, invocación, lease y ausencia de procesos. Retiró solo
el cgroup propio vacío y repitió las cinco muestras del postflight.
Esta comprobación acotada evita depender de que la unidad transitoria
pierda espontáneamente su grupo. Se conservaron las guardas de memoria.
El supervisor acreditó la retirada y liberó StageLease en el mismo
intento, sin reconciliación posterior.
[Recibo de retirada](../.runtime/dq-flex-es-stop-multivisual/B/dq56-control/owned-cgroup-cleanup.json)
· [Recibo StageLease](../.runtime/stagelease/67600445876226056f395b1cce2a1e3652433f5997c348c6154c7cf31986c98c.release.json).

## Calidad y perspectivas

La salida nativa conservó los bloques think y question. El host
aceptó una interrogativa en español y cero aclaraciones. La
pregunta fue idéntica a A. Consulta un atributo nuevo de una
fachada conocida, sin referencias internas. El centro de una
fachada sigue siendo impreciso si el testigo no ve el frente
completo. El detalle exacto de la puerta y su posición quedan
sin resolver en las vistas. La ejecución acreditó diez entradas
y la pregunta deja sin observar una mejora de discriminación.

La revisión dirigida distingue la entrada de C02-F1, el encuadre
cercano de fachada de C01-F1, la panorámica C04-F1 y las vistas
parciales de C08-F1 y C10-F1. Las perspectivas C02-F2/F4 y C10-F2/F3
aportan otros ejes y detalles de acceso y fachada. C08-F2/F3
amplían la vista de la plaza. Los encuadres pueden mostrar áreas
distintas de una misma celda y el menor tamaño puede ocultar
detalles. C comprobará si las perspectivas complementarias
permiten formular rasgos discriminativos bien atribuidos.
[Hoja de contacto y metadatos](DQ_FLEX_ES_CONCISE_STOP_01.md#mapillary-y-multivisual).

La revisión de cinco brazos usa una primera pasada textual
con códigos opacos y una segunda pasada con las fotos de
cada pregunta. El distinto número de fotos puede revelar
el tipo de panel en la pasada visual. La clave permanece
privada y la puntuación humana sigue pendiente.
[Ficha textual](../.runtime/dq-flex-es-stop-multivisual/B/blind-review/revision-textual.html)
· [Ficha visual](../.runtime/dq-flex-es-stop-multivisual/B/blind-review/revision-visual.html).

El [parche del validador espacial](../.runtime/dq-flex-es-spatial-validator-01/spatial-validator.patch)
conserva los 12 casos offline. La aplicación en seco al worker
ampliado fue conforme. Su incorporación posterior queda como
cambio identificado, con validación y sellado propios. B y el
plan C sellado usan el validador histórico.

## Plan ejecutable C

C se ejecutó una vez con autorización. [Resultado y cierre](DQ_MULTIVISUAL_C_RESULTADO.md).

C conserva el Top-10 y las diez fotos fuente primarias de B.
Añade perspectivas hasta 39 JPEG únicos, con cuatro en nueve
celdas y tres en C10. Se verificaron SHA-256, lado máximo de
448 px, orden y agrupación por celda. El procesador oficial
midió **6.928 tokens visuales y 7.363 totales**. Con el límite
de salida de 1.024 tokens, el presupuesto posicional de 8.387
queda por debajo de los 128.000 configurados. El consumo con
39 vistas durante la inferencia se medirá bajo DQ56.

La procedencia conserva coordenadas calculadas, rumbo calculado,
secuencia y posición respecto de la celda. El rumbo pertenece
a la cámara. Los metadatos de procedencia quedan fuera del prompt.
Se mantienen checkpoint, CPU BF16/SDPA, historial, mensaje español,
Flexible y parada de B. C mide el efecto combinado de añadir
perspectivas y reducir la resolución sobre el mismo Top-10.
La evaluación oficial de referencia usa cuatro entradas por
ronda y B acreditó diez en el worker experimental. La
compatibilidad real de 39 imágenes queda pendiente de C.
[Procedencia C](../.runtime/dq-flex-es-stop-multivisual/C/camera-provenance.json)
· [Plan sellado](../.runtime/dq-flex-es-stop-multivisual/C/packet/plan.pending.json).

| Identidad de C | Valor |
|---|---|
| UUID | `68ad658a-e6b0-4c54-8499-eacfe5d0e603` |
| SHA-256 canónico del plan | `026323869da801fe27ebf652a5221f53dabbe30114be41a3d1706f6d509869e8` |
| SHA-256 canónico de operación | `f6d7145213cc872b8a955b56dc1b66c8036c7fdabc50574c56ddb8bf02dd783e` |
| SHA-256 del preflight | `062640f5d0552c22d51e2b54bbd1fc45774fca522a9aea52be3421804bb82d1b` |

PASS_NO_INFERENCE el 24 de noviembre de 2026 a las 20:29 CET.
StageLease libre, 90,98 GiB de RAM disponible mínima, PSI avg10
de 0,00 % y cgroup de 32 GiB. El worker pasó --validate-only.
C queda sin ejecución y requiere UUID, SHA-256 y caducidad UTC,
para una carga y una generación CPU, cero reintentos y cero
fallback. El supervisor repetirá el preflight bajo StageLease.
[Preflight C](../.runtime/dq-flex-es-stop-multivisual/C/preflight.cpu.json).

```bash
# Desde la raíz del repositorio, con la aprobación específica de C.
campaign="$PWD/.runtime/dq-flex-es-stop-multivisual"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_e1_multivisual run-authorized --profile C \
  --authorization "$campaign/C/approval.operator.json" \
  --approved-sha256 "${FLEX_C_APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

Cuatro mosaicos quedan como alternativa de 2.304 tokens visuales
ante un límite efectivo de entradas. Diez mosaicos quedan reservados.
Flexible sigue como preferencia y Batch como alternativa pendiente
de comparación.
