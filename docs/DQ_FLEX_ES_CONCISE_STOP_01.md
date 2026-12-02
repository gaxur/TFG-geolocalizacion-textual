# FLEX-ES-CONCISE-STOP-01 E1

El plan se ejecutó una vez con autorización.
[Resultado, cierre y siguiente plan](DQ_FLEX_ES_STOP_E1_RESULTADO.md).
El plan conserva los cuatro JPEG, su orden, el historial, el mensaje español y los parámetros del
control FLEX-ES-CONCISE-01. Se compararon las solicitudes completas y
solo difieren las identidades de petición y sesión. La única intervención
en la generación es la parada en el cierre de pregunta. El checkpoint
fijado sigue en CPU BF16/SDPA, con DQ56 y StageLease. El terminal
`FAILED` y la salida nativa de la operación anterior siguen intactos.
[Resultado del control](DQ_FLEX_ES_E1_RESULTADO.md).

## Implementación y replay

[GeneratedQuestionStop](../.runtime/dq-flex-es-concise-stop-01/source/research/dq_pilot_question_stop.py)
implementa `StoppingCriteria`. Aplica el comparador de cadenas de
Transformers al sufijo generado a partir de la longitud real de
`input_ids`. Solo cuando coincide la etiqueta decodifica el sufijo
completo para confirmar los bloques `think` y `question` delimitados.
El criterio espera el cierre de todo el bloque, incluso si contiene dos
aclaraciones. El host conserva la validación de forma, referencias,
redundancia y relación de las aclaraciones y el requisito de revisión
semántica. Una salida con una sola palabra interrogativa siguió
rechazada en la prueba.

El cierre aislado se tokeniza como `[522, 7841, 29]`. En contexto
aparecieron variantes tras `?`, un espacio y un salto de línea.
También se probó la descomposición de la etiqueta en cuatro piezas.
Cuando un token de cierre incorpora caracteres de la etiqueta
siguiente, el worker conserva ese sobrante exacto en
`question_stop_token_overhang`. El texto entregado al validador
contiene entero el bloque de pregunta. La prueba de integración
confirmó el caso de un token que añade `<` y la diferencia entre
`question_block_closed` y el motivo histórico `eos_or_stop_token`.
El criterio también distingue los casos en los que EOS o el límite
de generación llegan antes del cierre.

| Archivo reproducido | Tokens retokenizados | Hasta el cierre | Tokens de texto evitados | Tiempo de decodificación estimado |
|---|---:|---:|---:|---:|
| Q2 histórico | 454 | 454 | 0 | 0 s |
| FLEX-CPU-CONCISE-01 | 54 | 54 | 0 | 0 s |
| FLEX-ES-CONCISE-01 | 168 | 139 | 29 | 23,04 s |

Los 29 tokens se estiman retokenizando el texto archivado, que no
incluye el EOS. La proyección usa 1,259 tokens/s observados tras
el primer token. Se espera medir por separado el efecto real en
TTFT y generación. El replay con los criterios compuestos dio
0,115 ms por paso como máximo entre las medias de sus casos, sin
contar la inicialización ni ejecutar el modelo. Los tres prefijos
pasaron el validador Flexible actual. El control español completo
conserva su rechazo histórico.

Las pruebas cubrieron uno, dos y tres interrogativas, el cierre
presente solo en el prompt, un cierre cruzado con el prompt, un
cierre partido, texto incompleto, EOS anticipado, límite de tokens
y referencias internas. La prueba de integración pasó por el
backend CPU y el procesador real con un decodificador simulado y
las cuatro fotos. Cero cargas de pesos y cero inferencias reales.
[Replay](../.runtime/dq-flex-es-concise-stop-01/E1/replay.receipt.json)
· [Integración](../.runtime/dq-flex-es-concise-stop-01/E1/backend-fixture.receipt.json).

## Orientación y ficha ciega

El contrato actual conserva las expresiones espaciales del historial.
Acepta izquierda, derecha, delante, detrás y puntos cardinales en
preguntas bien formadas. La pertinencia de la relación requiere
comprobar qué estaba establecido en la descripción y a qué marco
pertenece. Las referencias internas como «en la imagen de la derecha»
se rechazan. Una dirección cardinal sin fundamento puede superar la
forma y requiere revisión dirigida.

- **Egocéntrica.** Vincular la izquierda, la derecha, el delante o el detrás al observador y a una dirección o hito establecido.
- **Geográfica.** Conservar una orientación cardinal aportada por el testigo o sustentada por referencia cartográfica. No convertir en cardinal una dirección relativa sin evidencia.
- **Cámara.** El rumbo de adquisición pertenece a la fotografía. Puede variar entre fotos de la misma celda y se conserva como metadato de procedencia.
- **Entre elementos.** Se pueden preguntar posiciones relativas entre edificios, fachadas, plazas, parques y vías aunque falte el rumbo del testigo.

El validador actual tiene una restricción formal independiente de estas
palabras. Rechaza «Mirando hacia la plaza, ¿…?» porque el signo de
apertura no empieza el bloque. Acepta la misma orientación dentro de
`¿…?`. Se probó una [corrección localizada independiente](../.runtime/dq-flex-es-concise-stop-01/spatial-clause-preview.py)
que conserva la cláusula previa y mantiene el rechazo de referencias
internas. El ensayo STOP conserva el mensaje y el validador históricos.

[La ficha ciega ampliada](../.runtime/dq-flex-es-concise-stop-01/blind-spatial-review/revision.html)
contiene las tres preguntas ya disponibles, el panel común y los
criterios de relaciones espaciales y perspectiva. Las puntuaciones
humanas siguen pendientes. El contraste dirigido previo sitúa Q2
como pregunta de pavimento con opciones parcialmente solapadas,
FLEX-CPU como pregunta en inglés con un lado sin ancla clara y
FLEX-ES como detalle nuevo de una fachada conocida cuya visibilidad
no es concluyente. El número de interrogativas y la forma son
comprobaciones automáticas. La latencia y los tokens se incorporan
al revelar la clave. La evidencia científica requiere rankings
observados y referencias geográficas reservadas para evaluación.

## Mapillary y multivisual

El cruce offline del inventario D004-buffer100m con los 39 JPEG
en caché acreditó 39 coordenadas calculadas, 39 rumbos calculados
`computed_compass_angle` y 39 IDs de secuencia. Hay 34 imágenes
en perspectiva y cinco equirectangulares. Doce cámaras estaban
dentro de su celda candidata y 27 fuera. El inventario no registra
rumbo original, campo de visión efectivo ni incertidumbre del rumbo.
La asociación al perímetro y los ángulos hipotéticos disponibles en
la auditoría anterior sirven para revisar cobertura. No acreditan
visibilidad de un elemento. Tampoco fijan rumbo ni posición del testigo.
[Recibo de metadatos](../.runtime/dq-flex-es-concise-stop-01/multivisual.offline.json).

| Celda | Observación dirigida de la hoja de contacto | Implicación para B |
|---|---|---|
| C02 | F1 muestra un tramo peatonal y una fachada recortada. F2 y F4 ofrecen otros ejes | Confirmar que F1 encuadra la celda. La intersección depende del campo visual supuesto |
| C07 | F1 es un eje de calle. F3 muestra un espacio abierto en panorámica | Revisar qué rasgos se mantienen entre encuadres y el grado de oclusión |
| C08 | F1 muestra un monumento en primer plano, con parte de la plaza al fondo | El monumento aporta un rasgo visible. Revisar cuánto espacio queda oculto o fuera de cuadro |
| C09 | F1 repite parcialmente el eje de calle de C03. F2–F4 cambian entorno y encuadre | Una vista sola puede aportar evidencia redundante entre celdas |
| C10 | Las tres vistas muestran fachada, escaparate o torre desde fuera | Cobertura parcial. La asociación de F1 necesita verificación dirigida |

[Hoja de contacto](../.runtime/dq-flex-multivisual-10x4-e1/panel-contact-sheet.jpg)
· [Sensibilidad geométrica](DQ_GB10_QUALIFICATION_E1.md#perfiles-multivisuales).

| Perfil | Entradas al procesador | JPEG fuente únicos | Tokens visuales |
|---|---:|---:|---:|
| A · E1 original | 4 | 4 | 3.774 |
| B · Top-10 × 1 a 560 px | 10 | 10 | 2.720 |
| C · Top-10 × hasta 4 a 448 px | 39 | 39 | 6.928 |
| D · Diez mosaicos | 10 | 39 | 5.760 |
| Alternativo · Cuatro mosaicos C01–C04 | 4 | 16 | 2.304 |
| E · Resolución de caché | 39 | 39 | 38.983 |

El [adaptador offline](../.runtime/dq-flex-es-concise-stop-01/prepare-multivisual.py)
valida agrupación, orden y SHA de los JPEG. Verificó el presupuesto y
las rejillas B y cuatro mosaicos con el procesador y el mensaje español
en CPU. B midió 3.097 tokens totales y cuatro mosaicos 2.638. A, C,
D y E conservan las mediciones archivadas. Los mosaicos del alternativo
usan la selección C01–C04 del Top-10, que difiere del panel A.
El worker supervisado y su contrato de admisión siguen exigiendo cuatro
entradas. La evaluación oficial selecciona cuatro y formatea una por
candidato. Los datos de entrenamiento del questioner se construyeron
con cuatro vistas por turno. El procesador de Qwen2.5-VL acredita una
interfaz válida para más entradas, mientras que el comportamiento
fuera del régimen de entrenamiento queda por medir.
[Evaluación oficial fijada](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py#L453-L467).

B precede a C. Un futuro plan requiere habilitar el contrato
supervisado para el formato agrupado y acreditar identidad y visibilidad
del panel. Medir TTFT y calidad distinguiendo el cambio simultáneo de
resolución y número de candidatos al comparar A con B. Una evaluación
agrupada posterior comprobará si el modelo atribuye un rasgo a la celda
correcta, distingue candidatos y reconoce evidencia complementaria entre
vistas. Un eventual prompt con metadatos dispondrá de una variante
propia, con un identificador por perspectiva y rumbos de cámara
separados del marco del testigo. La selección puede usar diversidad
de secuencias y encuadres, sin filtrar por una orientación supuesta.

## Plan ejecutable y autorización

| Identidad | Valor |
|---|---|
| UUID | `11f916f2-3f65-4c5d-8254-fa4350fdd899` |
| SHA-256 canónico del plan | `f6d83f7a45be8c4f95448bac651df946a1f76c87d9641b4a6ebdd2ead5939618` |
| SHA-256 canónico de la operación | `75eac4247669d44aec31b3a0bc90f4b7d937027b8c29d233c9900ec6a0b76fe2` |
| SHA-256 del archivo preflight | `b484593cc40592de92ed2ad819d99a1fa6cd26f5d650a616051275320e0cc4d0` |

`PASS_NO_INFERENCE` el 24 de noviembre de 2026 a las 20:06 CET.
StageLease libre, cgroup de 32 GiB y RAM disponible mínima de 90,93 GiB.
PSI avg10 de 0,00 % y muestra estable sin deltas bloqueantes. El worker
pasó `--validate-only` en su sandbox. Preprocesado de 4.108 tokens,
3.774 visuales, sin GT. [Plan](../.runtime/dq-flex-es-concise-stop-01/E1/packet/plan.pending.json)
· [Preflight](../.runtime/dq-flex-es-concise-stop-01/E1/preflight.cpu.json).

Se requiere permiso expreso por UUID, SHA canónico del plan y caducidad
UTC. Ámbito de una carga CPU, una generación E1, cero reintentos y cero
fallback. Al reclamar StageLease, el supervisor repite el preflight.
El fichero de aprobación se materializa una vez recibido el permiso,
con el contrato y la serialización descritos en el
[plan de control](DQ_FLEX_ES_CONCISE_01.md#plan-sellado-y-preflight).

```bash
# Desde la raíz del repositorio y tras recibir el permiso específico.
campaign="$PWD/.runtime/dq-flex-es-concise-stop-01"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_flexible_concise run-authorized --stop-e1 --stage E1 \
  --authorization "$campaign/E1/approval.operator.json" \
  --approved-sha256 "${STOP_APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

## Integración y evaluación posterior

Flexible conserva hasta tres rondas, con una respuesta humana conjunta
por ronda. Cada respuesta actualiza la descripción con Qwen3-8B
textual y vuelve a ejecutar CT2L. Persistir el ranking completo, la
reserva, sus puntuaciones, la descripción y el historial. El ranking
actualizado prepara el siguiente panel hasta E3. El plan sellado solo
cubre la llamada E1 y deja pendiente la evaluación del ciclo completo.

[Batch](../.runtime/dq-flex-es-concise-01/batch-offline-design.json)
mantiene una sola generación sobre E0, respuestas humanas sucesivas,
actualización final Qwen textual y CT2L y rankings intermedios reales
bajo demanda. La comparación mide tiempo, llamadas, calidad,
redundancia, aprovechamiento de respuestas, refinamiento, Recall@K,
GeoRecall@K, distancia y estabilidad. El GT se reserva para evaluar
resultados congelados. Flexible se mantiene como preferencia hasta
disponer de resultados comparables.

La arquitectura futura enlaza Qwen3-8B textual, CT2L, DialogueVPR,
reserva persistente Top-50, verificación geométrica OSM mediante
`source.osm`, reranking Qwen3-VL-8B y ranking final. Mantiene
separadas posiciones de celda, cámara y observador, los rumbos
de los dos últimos y las puntuaciones CT2L, OSM y VLM. Queda
documentada para la fase posterior. Se preservan las fuentes,
planes, pruebas y evidencias para la documentación exhaustiva
de DialogueVPR.
