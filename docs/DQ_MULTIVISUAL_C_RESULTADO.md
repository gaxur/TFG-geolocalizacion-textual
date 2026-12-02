# DialogueVPR multivisual C y selección de perfil

**C terminó en STOPPED_MEMORY. Se recomienda B para cerrar
DialogueVPR en development.** C conserva valor como prueba
interrumpida del perfil de 39 vistas. Su latencia completa y el
efecto de las perspectivas sobre la calidad quedan por medir.

## Alcance y cierre de C

Operación autorizada `68ad658a-e6b0-4c54-8499-eacfe5d0e603`,
con una carga CPU BF16/SDPA y una llamada de generación iniciada.
El supervisor repitió el preflight bajo StageLease y registró
91,15 GiB de RAM disponible mínima, PSI avg10 de 0,00 % y
cero deltas bloqueantes. Se verificaron configuración, hashes,
permiso y caducidad. El worker verificó los shards y el registro
llegó a GENERATE_STARTED tras la carga. Cero reintentos y cero
fallback. La solicitud excluyó GT y metadatos de cámara.

El paquete selló diez candidatos del mismo Top-10 de B,
39 JPEG de hasta 448 px y las diez fotos fuente primarias de B.
Hay cuatro vistas en nueve celdas y tres en C10. Sus 6.928 tokens
visuales y 7.363 totales provienen del recibo del procesador
offline. La operación quedó detenida sin telemetría de generación
completa. Por tanto, queda abierta la compatibilidad real de DQ-Pilot
con 39 entradas en una generación terminada.
[Plan](../.runtime/dq-flex-es-stop-multivisual/C/packet/plan.pending.json)
· [Procedencia](../.runtime/dq-flex-es-stop-multivisual/C/camera-provenance.json).

DQ56 marcó 70 muestras OK y una STOP a 73,19 s desde la primera
muestra. Detectó una lectura de una página de swap a nivel del
host en una ventana de 1,069 s. El contador global aumentó en
una página y el swap usado global descendió 4 KiB. La guardia
registró `host_swap_or_oom` y el supervisor `host_resource_guard`.
Los contadores locales de swap no cambiaron y el monitor no
observó OOM, reclaim directo ni aumento de PSI. La evidencia
global no identifica qué proceso originó el acceso a swap.

El worker terminó con código 15 registrado por el supervisor.
El postflight retiró exclusivamente el cgroup propio vacío,
confirmó su ausencia y liberó StageLease en el mismo intento.
La salida nativa quedó sin producirse. El expediente conserva
el journal, las trazas, el terminal y los recibos.
[Terminal](../.runtime/dq-flex-es-stop-multivisual/C/inbox/terminals/68ad658a-e6b0-4c54-8499-eacfe5d0e603.json)
· [Análisis de C](../.runtime/dq-flex-es-stop-multivisual/C/analysis.json)
· [Recibo de StageLease](../.runtime/stagelease/f6d7145213cc872b8a955b56dc1b66c8036c7fdabc50574c56ddb8bf02dd783e.release.json).

## Comparación A, B y C

| Métrica | A · STOP E1 | B · Top-10 × 1 | C · Top-10 × hasta 4 |
|---|---:|---:|---:|
| Imágenes selladas | 4 | 10 | 39 |
| Tokens visuales / totales de entrada | 3.774 / 4.108 | 2.720 / 3.097 | 6.928 / 7.363 en preflight |
| Carga | 3,38 s | 3,35 s | Completada, duración sin registro |
| TTFT | 130,16 s | 76,60 s | Sin registro |
| Decodificación tras primer token | 109,36 s | 106,06 s | Sin registro |
| Generación | 239,52 s | 182,66 s | Interrumpida |
| Aprobación a terminal inicial | 269,30 s | 221,20 s | 98,60 s hasta STOP y cierre |
| Tokens generados | 139 | 139 | Sin registro |
| Tokens de razonamiento / pregunta | 106 / 21 | 106 / 21 | Sin salida |
| Tokens/s durante generación | 0,580 | 0,761 | Sin registro |
| Tokens/s tras primer token | 1,262 | 1,301 | Sin registro |
| RSS máximo muestreado | 17,42 GiB | 17,47 GiB | 5,18 GiB hasta STOP |
| Memoria máxima muestreada del cgroup | 2,51 GiB | 2,57 GiB | 2,68 GiB hasta STOP |
| RAM disponible mínima | 88,52 GiB | 88,47 GiB | 88,18 GiB hasta STOP |
| Resultado de pregunta | Una interrogativa válida en español | La misma interrogativa de A | No evaluable |
| Motivo de terminación | question_block_closed | question_block_closed | Guardia host de DQ56 |
| Terminal | FAILED por postflight, cierre reconciliado | SUCCEEDED | STOPPED_MEMORY, postflight verificado |

Los tiempos y máximos de C corresponden exclusivamente a
la ventana observada. El RSS parcial no estima el pico de
una ejecución completa. El menor TTFT de B es un resultado
del panel completo, que cambia selección, cantidad y resolución.
Entre B y C también cambian a la vez las perspectivas y resolución.
[B y postflight](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md)
· [A y replay](DQ_FLEX_ES_STOP_E1_RESULTADO.md).

## Calidad y recomendación

A y B entregaron la misma pregunta sobre el centro de una fachada
con soportales. Es una pregunta coherente en español y pide un
detalle nuevo. La revisión dirigida observó que el encuadre
deja incierta la posición de la puerta y, por tanto, su capacidad
discriminativa. En C, los ángulos adicionales de plaza y fachada
son evidencia disponible en el panel. La interrupción deja por
comprobar si el modelo podría aprovecharla. No se puede evaluar
idioma, redundancia, orientación, aclaraciones o utilidad para el
ranking de una salida C ausente. Las vistas de una celda y los
rumbos de cámara se mantienen separados de la perspectiva del testigo.

C figura como salida no evaluable en ambas fichas y no recibe
una puntuación. La pasada textual mantiene códigos opacos.
La visual ofrece las fotos correspondientes a las preguntas
disponibles. El número de vistas puede revelar el perfil.
Queda pendiente la puntuación humana independiente.
[Ficha textual](../.runtime/dq-flex-es-stop-multivisual/C/blind-review/revision-textual.html)
· [Ficha visual](../.runtime/dq-flex-es-stop-multivisual/C/blind-review/revision-visual.html).

B es la base recomendada para el próximo ensayo development
porque amplió la cobertura del ranking, completó la generación
y acreditó cierre con la misma pregunta válida que A. En E1
mejoró el TTFT en 53,56 s y la generación en 56,87 s frente a A.
El rendimiento científico, la utilización de las diez vistas
y el refinamiento de candidatos requieren respuestas humanas y
rankings reales. Cuatro o diez mosaicos quedan como alternativas
para una duda específica sobre cobertura o detalle.

## Incorporación espacial y comparación Flexible–Batch

La corrección de la cláusula inicial se incorporó a una copia
identificada del worker experimental. Se comprobó el recorrido
de validación nativa y proyección supervisada, preservando una
respuesta conjunta y de una a tres interrogativas. El control
rechazó referencias internas, preguntas incompletas, exceso
de interrogativas y redundancia, y admitió referentes
contextualizados y cardinales con revisión semántica.
Los archivos sellados de A, B y C se conservaron.
[Recibo de integración](../.runtime/dq-flex-es-spatial-validator-01/integration.receipt.json)
· [Validador integrado](../.runtime/dq-flex-es-spatial-validator-01/source/research/dq_pilot_flexible_v1.py).

La comparación propuesta congela el mismo E0, panel B,
modelo, configuración y validador en development. H29 se
predeclara como primer caso si hay un testigo con evidencia
autorizada y H31 queda como reserva. Flexible conserva hasta
tres rondas adaptativas. Batch prepara las preguntas en una
llamada y actualiza el ranking con las respuestas humanas
al final. Los rankings intermedios bajo demanda se ejecutan
y se registran aparte. El adaptador Batch, los permisos
específicos y las respuestas humanas están pendientes.

La comparación medirá latencia, calidad ciega, seguridad y
cambios en rankings. Recall, GeoRecall y distancia usarán GT
solo después de congelar los resultados. Flexible queda como
preferencia y la decisión definitiva depende del ensayo
development. [Protocolo de comparación](../.runtime/dq-flex-es-spatial-validator-01/flexible-batch-comparison.pending.json).
