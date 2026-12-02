# Primer par development Flexible–Batch

**B es el perfil visual definitivo.** Usa Top-10 de CT2L, una foto
por celda a un máximo de 560 px, CPU BF16/SDPA, DQ56 y StageLease.
Flexible conserva el prompt español y la parada
`question_block_closed`. Los dos brazos integran el validador
espacial corregido. Se conservaron los UUID y los planes originales
de H33 tras verificar las imágenes locales, la descripción y el E0
compartidos. La revalidación sin inferencia posterior a C2 pasó
en ambos brazos con 91,06 GiB de RAM mínima para Flexible, 91,05 GiB
para Batch y PSI avg10 de 0,00 %. Se verificaron las autorizaciones
de ambas llamadas E0, vigentes hasta el 25 de noviembre de 2026
a las 23:59 CET. Flexible E0 cerró y la primera respuesta del testigo único está
registrada. Las dos salidas Qwen E1 quedaron archivadas con
rechazo semántico. La v2 recuperó los rasgos priorizados, pero
perdió el color claro de los ornamentos del edificio rojizo.
[Cierre visual](DQ_MULTIVISUAL_CIERRE.md)
· [Revalidación H33](../.runtime/dq-flex-batch-development/preflight.post-c2.json).

## Caso seleccionado y E0 común

**H33, plaza monumental con torre de reloj.** Está en la cohorte
development predeclarada y dispone de descripción humana y
evidencia visual local con SHA-256 verificado. H29 y H31 tenían
respectivamente nueve y seis celdas cubiertas del Top-10 con la
política de selección. H33 tiene diez. La elección usó cobertura
de caché, unicidad física y compatibilidad geométrica. La foto de
testigo se verificó después de seleccionar las diez fotos, incluida
su ausencia del panel de inferencia. La disponibilidad de testigos
humanos sigue pendiente de confirmación.

Se reutiliza el E0 archivado de DQ-DEV.620, CT2L exhaustivo sobre
253 celdas de madrid-50m con la descripción española literal
antes de preguntas. Su ranking y recibo coinciden con el manifiesto
validado. Los parámetros de recuperación y el universo se mantienen
entre brazos. Los dos planes contienen la misma descripción,
ranking, reserva inicial y JPEG en el mismo orden. Se conserva la
configuración generativa, con un máximo de 1.024 tokens por llamada.
Cambian el mensaje de sistema y el delimitador de salida necesarios
para el lote. El contenido visual, la identidad de modelo y la
decodificación greedy del control se mantienen.

El procesador fijado registró 2.800 tokens visuales en ambos brazos.
H33 tiene otras proporciones de imagen que el E1 de B, que aportó
2.720. En H33, Flexible tiene 3.235 tokens totales y Batch 3.263.
[Identidad del par](../.runtime/dq-flex-batch-development/pair.json).


## Revisión del panel visual sellado

La revisión offline reprodujo las diez selecciones de H33 desde el
ranking archivado, el inventario Mapillary y los JPEG de caché.
Confirmó la correspondencia de los diez medios con el prompt de
ambos brazos. Se conserva el panel y los UUID y SHA-256 originales.
La revisión quedó en tres A interiores, dos B exteriores plausibles,
cinco exteriores inciertas y ningún C inequívoco. Las plazas,
fachadas o tramos visibles en una toma exterior pueden quedar fuera
del polígono. Top-1 y Top-8 solo intersectan un extremo de la celda
con la apertura hipotética de 90°. La revisión se limitó a las
fotografías candidatas y no ejecutó inferencias.

El selector H33 recorta a 0,002° de latitud y 0,003° de longitud
alrededor de cada centro. Proyecta posiciones a EPSG:25830,
reconstruye cuadrados de 50 m y usa un radio de 100 m medido desde
el polígono. Para cámaras exteriores de perspectiva, exige una
intersección con área positiva entre el cuadrado y la apertura
hipotética de 90°. Las pruebas de 60° y 120° registran sensibilidad.
Se excluyen asociaciones ambiguas entre las celdas evaluadas.
Orden efectivo por ranking, preferencia interior, distancia al
polígono, calidad de Mapillary descendente, distancia al centro
e ID de imagen. Se requiere JPEG legible, lado menor de al menos
224 px y SHA-256 único en el panel. El identificador de secuencia
se conserva como procedencia. El rumbo y la posición de Mapillary
corresponden a la cámara. La representatividad requiere revisar el
encuadre y las oclusiones, y el rumbo del observador se desconoce.
[Selector](../.runtime/dq-flex-batch-development/select-e0.py)
· [Geometría](../src/tfg_phase0/camera_candidate_spatial.py).

El sellador redimensiona el lado máximo a 560 px y ordena
`I1` a `I10` según el Top-10 de CT2L. Envía `request.json` junto con
diez JPEG individuales. El mensaje multimodal inserta cada imagen
tras su etiqueta de candidato. El backend abre los JPEG en RGB y
aplica el `AutoProcessor` local del checkpoint oficial. Pasa las
entradas tokenizadas y visuales, con las diez rejillas
`image_grid_thw`, a la generación de DQ-Pilot en CPU. Las rejillas
acreditan 2.800 tokens visuales por brazo. La hoja de contacto es
un artefacto de inspección humana.
[Sellador](../.runtime/dq-flex-batch-development/source/scripts/run_dq_development_pair.py)
· [Backend](../.runtime/dq-flex-batch-development/source/research/dq_pilot_gb10_runtime_v1.py)
· [Hoja PNG](../.runtime/dq-flex-batch-development/panel-review/panel-contact-sheet.png)
· [Revisión y mapa](../.runtime/dq-flex-batch-development/panel-review/panel-review.html)
· [Manifiesto](../.runtime/dq-flex-batch-development/panel-review/panel-manifest.json).


### Control técnico de calidad y testigo único

H33 exige JPEG verificable, lado menor original de al menos 224 px
y SHA-256 distinto por vista fuente. El paquete verifica tamaño,
marcadores JPEG y SHA-256 de los derivados de hasta 560 px. El
procesador descodifica los JPEG derivados en RGB. `quality_score`
se recibe del inventario de Mapillary. Se usa tras preferencia
interior y menor distancia al polígono. Nulo ocupa el lugar del
cero. El selector carece de umbral de aceptación del indicador
y de medidores de nitidez, desenfoque, exposición, contraste,
artefactos, oclusión y riqueza de la escena. Una vista afectada
puede ser elegida si supera las condiciones geométricas y de
archivo. La integridad y compatibilidad espacial son condiciones
distintas de la representatividad y utilidad para preguntar.
Mapillary documenta el indicador de calidad visual predicha en
[0, 1]. Cero y nulo pueden corresponder a una captura aún sin
evaluar. El proveedor no publica un desglose que permita
diagnosticar blur general o por movimiento a partir del escalar.
El difuminado de rostros y matrículas se aplica por privacidad.
[Indicador de calidad de Mapillary](https://forum.mapillary.com/t/feedback-wanted-new-quality-score-field-on-mapillary-images-and-sequences/10397)
· [Privacidad en Mapillary](https://help.mapillary.com/hc/en-us/articles/115001770349-Privacy).

La auditoría I20 de referencias aplica a su JPEG guardado, en
resolución nativa, la varianza de la salida de Pillow FIND_EDGES.
Usa el kernel de 3×3 con centro 8 y vecinos −1 y señala varianza
menor de 20 como posible suavidad o uniformidad. Las alertas
adicionales son ≥80 % de píxeles en 0–15 o 240–255 en gris,
desviación estándar global menor de 12 y lado menor de 480 px.
Las alertas son descriptivas. La auditoría permanece fuera de H33.
Los controles dHash de solapamiento y el gate VLM de calidad
con reservas y estados ACCEPT, REVIEW y REJECT quedan fuera del
selector H33. La fórmula dHash reduce la imagen gris a 9×8,
compara vecinos horizontales y usa distancia Hamming entre
huellas de 64 bits.
[Auditoría I20](../scripts/audit_i20_reference_technical_quality.py)
· [Control de solapamiento](../scripts/hash_h26_h37_assets.py)
· [Gate VLM](../src/tfg_phase0/visual_quality_gate.py).

Se archivaron las resoluciones medidas y las observaciones de los
diez JPEG en el HTML y manifiesto de revisión. Las notas son
cualitativas. Las fotos candidatas y sus detalles se reservan
hasta completar ambas sesiones. Se conservaron los JPEG, planes
y resultados espaciales de H33.

El operador confirmó que será el único testigo. El orden de
respuesta quedó fijado en Flexible y después Batch, con una pausa
entre sesiones que se medirá al realizarla. Las preguntas Batch
y las respuestas de Flexible se mantienen fuera de la sesión
del otro brazo. H33 se tratará como comparación funcional con
posible aprendizaje.

## Contratos y pruebas offline

| Paso | Flexible, preferente | Batch |
|---|---|---|
| Primera llamada sellada | Una pregunta principal en E0 y hasta dos aclaraciones relacionadas | Un solo DQ-Pilot en E0 que produce una lista ordenada de una a tres preguntas principales, con aclaraciones opcionales por turno |
| Parada | Cierre de question | Cierre de questions tras el lote completo |
| Respuestas | Una respuesta humana conjunta por ronda | Una respuesta humana conjunta por bloque, presentado en secuencia |
| Actualización | Descripción acumulada, Qwen3-8B textual y CT2L tras cada respuesta | Una actualización Qwen3-8B textual y CT2L tras la última respuesta |
| Siguiente pregunta | Panel B nuevo y actualizado, hasta tres rondas | Preguntas congeladas antes de las respuestas |
| Rankings | E0 y los rankings reales tras cada respuesta, hasta E3 | E0 y ranking final. Intermedios opcionales mediante ejecución real y registrada |

El validador espacial se integró y pasó tanto la proyección nativa
como la supervisada. Admite «Mirando hacia la plaza, ¿…?», conserva
los filtros de referencias internas e interrogativas incompletas
y permite orientaciones con referente. La revisión humana evalúa
la pertinencia y el fundamento espacial. Los expedientes A, B y C
conservan sus validadores sellados.

Batch usa `<questions><question>…</question>…</questions>`.
El criterio inspecciona los tokens generados y espera el cierre
externo. La etiqueta singular y la presencia del cierre en el
prompt no lo disparan. Cada turno se valida con Flexible y el
lote comprueba duplicados entre turnos. Se probaron de una a tres
rondas, cierres partidos en tokens, límites, duplicados, cierres
incompletos y bloques de respuesta indebidos. La prueba con diez
fotos usó el procesador oficial y un decodificador simulado, con
una llamada por brazo. El renderer de testigo mostró solo la
pregunta actual en las tres posiciones probadas. Cero cargas de
pesos, cero generaciones reales y cero respuestas recogidas.
[Prueba de integración](../.runtime/dq-flex-batch-development/offline.receipt.json)
· [Prueba de presentación](../.runtime/dq-flex-batch-development/human-turn.fixture.json).

## Protocolo para la ejecución real

Confirmar dos testigos con acceso equivalente a la misma evidencia
y asignarles un brazo con alias opaco. Si solo hay uno, fijar
el orden de respuesta antes de mostrar las preguntas. Separar las
sesiones con una pausa y ocultar las respuestas del otro brazo.
Registrar el orden y la pausa y tratar el par como prueba funcional
con posible efecto de aprendizaje. La página privada de cada turno muestra descripción,
pregunta actual y evidencia visual del testigo. Mantener fuera
rankings, coordenadas, futuras preguntas y contexto del otro brazo.
Registrar literal, clase, tiempo y atestación. Las opciones de
respuesta incluyen desconocida y no observable.

La primera fase usa las dos llamadas E0 selladas, de forma secuencial.
Se recomienda Flexible primero para habilitar su primer turno, seguido
de Batch cuando el cierre y StageLease estén acreditados. La ficha
de testigo permanece separada del prompt y del panel CT2L. El
[lanzador de entrega](../.runtime/dq-flex-batch-development/prepare-human-turn.py)
acepta solo un terminal conforme. Batch avanza al siguiente turno
cuando llega la respuesta humana atestada del turno anterior.

Después de cada respuesta Flexible, sellar el Qwen textual, la
recuperación CT2L y, si procede, la siguiente llamada visual con
el ranking y panel resultantes. La última respuesta actualiza E3
si se agotaron las tres preguntas. Batch usa una actualización
única tras sus respuestas. Los planes aguas abajo quedan pendientes
de las entradas humanas reales y de su propio sellado y permiso.
El runner development anterior limitado a H26 no se reutiliza
como autorización o punto de entrada H33. Conservar el ranking
completo y la reserva. La reserva inicial de estas operaciones
es Top-20 y el ranking íntegro permite persistir Top-N adicional.

### Métricas y decisión

- Calidad ciega por pregunta, con relevancia, discriminación,
  redundancia, orientación y facilidad de respuesta. Registrar
  preguntas y aclaraciones por turno, y si el testigo contestó
  algo que se pudo incorporar a la descripción.
- Guardar TTFT, DQ-Pilot, Qwen textual, CT2L, tiempo computacional,
  máximos muestreados de memoria y eventos de guardas. Medir espera
  humana y tiempo interactivo total por separado. Anotar las
  llamadas adicionales para rankings Batch bajo demanda.
- Congelar rankings antes de abrir las referencias de evaluación.
  Calcular Recall@1/5/10 cuando exista candidato exacto, GeoRecall@1/5/10
  con umbrales development de 50 y 100 m, distancia Top-1 y posición
  de referencia. Comparar E0 y pasos reales mediante Jaccard@10 y
  cambios de puesto y de pertenencia al Top-10. Evaluar el terminal
  de ambas trayectorias sin seleccionar retrospectivamente la mejor ronda.
- El primer par verifica la operación y la recogida humana. Los
  datos de un solo caso son insuficientes para superioridad general.
  Usar el menor conjunto adicional predeclarado que cubra dudas de
  calidad y latencia. Flexible sigue preferente si el refinamiento
  adaptativo es útil con espera aceptable. Batch es candidato si
  mantiene calidad y refinamiento competitivos con reducción clara
  de tiempo real.

GT queda reservado a la evaluación posterior a la congelación. El
proxy geográfico de la cámara Mapillary tiene precisión desconocida.
La futura integración FastAPI y MapLibre mostrará mapa, descripción,
pregunta, respuesta y progreso, con historial y rankings reales y
detalles técnicos secundarios. La reserva persistida tendrá uso
posterior por OSM y VLM. La documentación exhaustiva queda como
hito posterior a seleccionar y validar la arquitectura.

## Autorización de los dos E0

| Brazo | UUID | SHA-256 canónico del plan | SHA-256 de operación |
|---|---|---|---|
| Flexible | `077c4649-9e41-4688-aa23-9d6bda473124` | `599f36091b845dffa45968b1d7b1998decfee4da2b6d332ebde1c91b739bc00e` | `359be31d4f5d615244e580c64b8428555ca4e5fab1b67158e8a22d308ae1da54` |
| Batch | `1a7dc8a6-f034-43d4-b2f6-34d347356a0d` | `285725a3d3360ce2262cf3265d617bec99907b97f99c28e7ce1e85e144b0dc02` | `5e18ca50efe5601e5b5d60456492ff775c9967138cf13b384ec3f0a55f78f58d` |

Ambos `PASS_NO_INFERENCE` con StageLease libre, PSI avg10 de
0,00 %, cgroup de 32 GiB y RAM disponible mínima de 91,05 GiB para
Flexible y 91,06 GiB para Batch. El supervisor repite el preflight
bajo StageLease. El permiso debe identificar cada UUID y SHA-256
de plan y fijar su caducidad UTC. Cubre una carga y una generación
CPU por brazo, cero reintentos y cero fallback.
[Plan Flexible](../.runtime/dq-flex-batch-development/flexible/packet/plan.pending.json)
· [Preflight Flexible](../.runtime/dq-flex-batch-development/flexible/preflight.cpu.json)
· [Plan Batch](../.runtime/dq-flex-batch-development/batch/packet/plan.pending.json)
· [Preflight Batch](../.runtime/dq-flex-batch-development/batch/preflight.cpu.json).

```bash
# Desde la raíz, con el archivo de aprobación específico de cada brazo.
campaign="$PWD/.runtime/dq-flex-batch-development"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_development_pair run-authorized --arm "${ARM:?flexible o batch}" \
  --authorization "$campaign/$ARM/approval.operator.json" \
  --approved-sha256 "${APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

## Continuación Flexible tras Q1 humana

La respuesta literal quedó atestada y vinculada por hash a Q1 y al
E0 congelado. La descripción original se conserva por separado.
La descripción acumulada incorpora el literal y conserva el
carácter histórico del segundo edificio como impresión visual.
Qwen textual recibe la transcripción literal. Su contrato exige
mantener incertidumbre y usar las preguntas solo como contexto.

Se selló Qwen E1 CPU con un preflight sin inferencia. La
autorización de esta operación cubre una carga, una llamada,
cero reintentos y cero fallback. El sello de CT2L depende del
terminal y texto reales de Qwen y de la revisión de fidelidad.
El adaptador supervisado histórico de CT2L usa CUDA. La
restricción vigente impide activarlo sin autorización expresa
de ese alcance. El plan de continuación conserva la galería,
el universo, el checkpoint, el protocolo exhaustivo y la
reserva del E0 archivado.

El contexto privado de Q2 conserva Q1 y su respuesta humana.
Tras congelar E1, la construcción de su panel reutilizará los
criterios de elegibilidad y orden de B sobre el nuevo Top-10.
El prompt español y Flexible deben buscar información
discriminativa adicional de la escena. El panel y el sello de
Q2 quedan pendientes del ranking real y de la autorización.

### Resultado de Qwen E1

La única carga y generación de Qwen E1 en CPU finalizaron en
`SUCCEEDED` operativo, con recursos liberados. El texto conservó
el edificio rojizo que ya aparecía en la descripción original y
gran parte de sus referentes espaciales. Omitió la amplitud y
el pavimento de la plaza, la relación de proximidad de Q1, las
columnas en la entrada del segundo edificio y la apreciación
sobre su posible carácter histórico. La revisión quedó en
`REJECT_FOR_CT2L`. Se archivaron la salida nativa, el terminal,
la evidencia de memoria y el recibo de cierre. La carga duró
0,36 s y la generación 75,38 s. CT2L E1 y Q2 quedaron sin sellar.
[Revisión semántica](../.runtime/dq-flex-batch-development/flexible/e1/qwen-semantic-review.json).

### Corrección de fidelidad del Qwen textual

El expediente rechazado conserva el prompt original, la salida
nativa, la revisión semántica y el cierre. La reproducción en
el contenedor fijado recuperó los 430 tokens de entrada
registrados por el worker. La plantilla envolvía el prompt en
un único mensaje de usuario y añadía el prefijo de generación.
La descripción original, Q1 y la respuesta literal estaban
completas. El tokenizador tenía `truncation=False`.
La salida archivada contiene 94 tokens al retokenizarla, frente
a un máximo configurado de 256. La telemetría histórica carece
del contador de tokens generados y del motivo de parada.
La evidencia descarta el truncamiento de entrada y no apunta
al límite de salida. El modelo omitió detalles con el texto
completo a su alcance. La instrucción de concisión es una causa
plausible cuya influencia requiere observar la nueva salida.

La revisión `dialogue-vpr-freetext-qwen-v2-fidelity` pide traducir
la descripción original frase por frase, incorporar todos los
turnos humanos y revisar la cobertura antes de emitir el texto.
Pide conservar las relaciones, los atributos y la incertidumbre
asociados a su entidad. Solo permite eliminar redundancias
semánticas exactas. La plantilla, pesos, generación, guardas y
presupuesto permanecen en su configuración anterior. La prueba
offline reprodujo 480 tokens de entrada corregida y comprobó
también un historial completo de tres turnos.

Para las próximas actualizaciones textuales de Flexible y Batch
se fija la misma política v2. Cada llamada se construirá desde
la descripción original inmutable y todos los turnos humanos
disponibles, cronológicos y literales. La interpretación
generada se archiva por separado y no alimenta el texto fuente
de la siguiente ronda. E0 común y los planes visuales previos
conservan sus sellos. El cambio v1 → v2 se registra para la
comparación. CT2L E1 requiere revisión semántica conforme de la
nueva salida. Si persisten pérdidas, se detendrá la secuencia y
se podrá considerar, previa decisión explícita, una traducción
literal revisada por una persona, sin cadena de inferencias.


### Resultado de Qwen E1 fidelidad v2

El 25 de noviembre de 2026 se verificaron el UUID
`1e8b5b9e-b0a1-4da3-aeae-89362744348a`, el SHA-256 canónico del plan
`d654e00604f591f7cd5d2046a9350381d112e54348ced3161ff15ff4fbd0b20d`,
el de la operación
`da0ae4720313cc15d5e245689337f819814cb6b6d0d879d1ae47b78d408ff4e0`
y la vigencia hasta las 22:59 UTC. El preflight vivo bajo StageLease
verificó los activos sellados y la exclusividad del pipeline. Registró
93.055.639.552 B de RAM disponible mínima, PSI avg10 del 0,00 % y
cero deltas bloqueantes. Se completó una carga y una generación CPU
BF16. En 187 evaluaciones de la guarda no hubo alertas ni paradas,
actividad de swap, reclaim directo ni OOM registrados. El máximo del
cgroup leído tras la salida y antes de su retirada fue de 858.128.384 B.
El pico RSS del worker no quedó registrado. Se comprobó la retirada del
cgroup y la liberación de StageLease.
[Revisión y recibos](../.runtime/dq-flex-batch-development/flexible/e1-fidelity-v2/qwen-semantic-review.json).

| Medida | v1 | v2 |
|---|---:|---:|
| Tokens reales de entrada Qwen | 430 | 480 |
| Tokens del texto visible, retokenizados con Qwen | 94 | 150 |
| Tokens generados y motivo de parada | Sin registro | Sin registro |
| Carga | 0,364 s | 0,340 s |
| Generación | 75,377 s | 100,081 s |
| Tokens CrossText2Loc con inicio y fin, sin padding | 99 | 153 |

Las dos entradas llegaron completas, con `truncation=False`, un
contexto de 40.960 tokens y un máximo de 256 tokens nuevos. Las
salidas visibles terminan en frases completas y la retokenización
queda por debajo del máximo configurado. El worker sellado descarta
los IDs generados y el motivo de parada. El posible truncamiento
de salida queda sin confirmación directa. La tokenización CLIP del
runtime de CrossText2Loc se comprobó offline con `truncate=False`,
sin cargar pesos. Para v2 se obtuvieron 151 tokens de contenido y
dos especiales, con 147 posiciones de margen sobre el contexto
efectivo de 300. El truncamiento posterior queda descartado para
este texto.
[Comparación de prompts](../.runtime/dq-flex-batch-development/flexible/e1-fidelity-v2/prompt-comparison.json)
· [Prueba de entrada](../.runtime/dq-flex-batch-development/flexible/e1-fidelity-v2/prompt-offline-receipt.json).

La v1 pedía concisión. La v2 pide traducir frase por frase, cubrir
cada observación de todos los turnos, conservar el alcance de las
incertidumbres y eliminar únicamente redundancias semánticas
exactas. Volvió a incluir la amplitud y las losas claras de la
plaza, mantuvo el edificio rojizo y recuperó la proximidad entre
los edificios, las columnas de la entrada del segundo y su
apariencia de monumento histórico. Conservó esa apariencia como
impresión visual. En la revisión comparada no se detectaron hechos
nuevos. En cambio, al traducir «elementos ornamentales de piedra
clara» como «ornamental stone elements», perdió el color claro
asociado a los ornamentos del edificio rojizo. El detalle es
distinto del color de las losas de la plaza. El terminal operativo
es `SUCCEEDED` y la revisión semántica es `REJECT_FOR_CT2L`.
Se archivó el texto con su rechazo. CT2L E1 quedó sin sellar y Q2
sin generar. Hubo cero reintentos y cero fallback.
[Salida archivada](../.runtime/dq-flex-batch-development/flexible/e1-fidelity-v2/qwen-archive.json).

Para Flexible y Batch, la fuente de cada actualización es la
descripción original inmutable más todas las respuestas humanas
literales en orden cronológico. Las preguntas aportan contexto y
el historial de interpretaciones queda archivado por separado.
Como vía de recuperación para un rechazo, se propone validar una
traducción al inglés de la descripción original una sola vez y
añadir la traducción revisada de cada respuesta literal como
bloque independiente. Cada bloque conserva su vínculo con la
fuente, las correcciones y los calificadores de incertidumbre.
La composición es determinista. Antes de sellar CT2L se revisan
la cobertura y el presupuesto CLIP del texto integrado. H33
mantiene la pausa hasta disponer de una interpretación validada.
[Política textual sellada](../.runtime/dq-flex-batch-development/flexible/e1-fidelity-v2/textual-policy.json).

## Actualización acumulativa por bloques

La reescritura completa hizo depender todos los detalles de cada
generación. Con el mismo historial literal, v1 omitió observaciones
del original y de Q1. V2 recuperó los rasgos revisados y perdió el
color de los ornamentos del edificio rojizo. Los textos rechazados,
los prompts, el cotejo de cobertura, las latencias y los recibos
permanecen en el expediente anterior. Ninguna de esas dos salidas
alimenta la recuperación por bloques.
[Resultado v1 y v2](#resultado-de-qwen-e1-fidelidad-v2).

El componente abre un historial con la descripción original inmutable
y acepta primero una traducción revisada en unidades numeradas. A
partir de ahí, cada propuesta se vincula por SHA-256 al historial
anterior, a los literales de pregunta y respuesta y a su salida
estructurada. Una salida nativa de Qwen lleva los hashes del prompt
y de la salida sin procesar. Las traducciones humanas y administrativas
tienen procedencias propias. La aceptación registra una revisión
vinculada al hash de la propuesta. La revisión comprueba cobertura,
referentes, incertidumbre, negación, apreciaciones, correcciones y
redundancias con los literales como fuente.
[Componente](../src/tfg_phase0/dialogue_text_blocks.py).

Qwen recibe el original, las preguntas y respuestas previas, las
unidades activas con sus identificadores y los nuevos turnos. Devuelve
solo unidades en inglés para esos turnos. La pregunta resuelve
referentes y la respuesta aporta la observación. Se conserva el
literal incluso si la respuesta solo repite una observación y su
bloque queda vacío. Si el testigo corrige una observación, la
propuesta cita los identificadores activos que sustituye. Al aceptar
la corrección, se excluyen de CT2L las unidades sustituidas y sus
versiones anteriores quedan en el historial. La revisión exige
preservar los detalles que la corrección no afecta y detiene la
aceptación si queda una contradicción sin resolver. El contrato
detecta duplicados textuales y objetivos de corrección inválidos.
La revisión de equivalencia semántica y resolución de referentes
corresponde al revisor, con independencia del generador.

| Brazo | Actualización de bloques | Recuperación |
|---|---|---|
| Flexible | E0 parte del original. E1, E2 y E3 añaden un bloque por respuesta a la misma traducción inicial | Una recuperación por ronda con las unidades activas |
| Batch | Usa la misma traducción inicial. Un solo llamado Qwen estructurado para todos los turnos recibidos | Una recuperación al final |

La descripción inglesa se obtiene concatenando las unidades activas
en orden con un espacio. Cada unidad conserva su texto exacto. La
auditoría cuenta el original, cada bloque y la concatenación con el
tokenizador OpenAI CLIP que usa CrossText2Loc. Las 300 posiciones
incluyen inicio y fin. Si el texto no cabe, el recibo registra
`BLOCKED_TEXT_BUDGET` y el sellado se detiene. La deduplicación
semántica se limita a observaciones equivalentes y se revisa antes
de componer la descripción. El E0 histórico en español sigue siendo
la referencia común del par.

El componente reutilizable y el puerto de generación inyectable están
en el código principal. La continuidad supervisada H33 ya los usa
para revisar, materializar y sellar la entrada de recuperación. El
backend FastAPI del MVP sigue con la ruta de recuperación y traducción
por consulta. Su integración queda preparada mediante las operaciones
de creación, interpretación por turno o lote, aceptación y
materialización. Para activarla, el servicio de sesión debe persistir
y verificar el historial, conectar el generador autorizado y exigir
el estado `READY_FOR_CT2L` antes de invocar la recuperación.
[Ruta actual del MVP](../backend/atlas_api/routes/retrieval.py).

### Recuperación administrativa de H33 E1

El recibo del worker de E0 confirma que la referencia archivada
recibió el original en español. Las traducciones E0 de otros
expedientes tienen un SHA-256 de descripción distinto. El expediente
H33 carecía de una traducción E0 inglesa validada para su literal.
Se tradujeron y cotejaron las seis frases del original por separado,
y se tradujo Q1 a partir de su literal atestado. El bloque añade
la contigüidad, la apariencia de monumento histórico por la fachada
y las columnas en la entrada de ese segundo edificio. La apreciación
histórica mantiene su incertidumbre. Los colores y materiales
permanecen asociados a sus entidades. La procedencia de ambos
bloques es administrativa, con cero cargas y cero generaciones.
[Historial revisado](../.runtime/dq-flex-batch-development/flexible/e1-blocks/recovery.json).

| Entrada auditada | Contenido CLIP | Especiales | Posiciones |
|---|---:|---:|---:|
| Traducción original | 118 | 2 | 120 |
| Bloque Q1 | 33 | 2 | 35 |
| Texto acumulado | 151 | 2 | 153 de 300 |

Se comprobaron offline con pruebas específicas el historial exacto
tras una, dos y tres respuestas, la cobertura de incertidumbre y
negación en el texto de prueba, el contexto para resolver referentes,
una corrección dirigida, los duplicados, el lote Qwen en una llamada
simulada, los límites 300 y 301 y la recarga del historial. El caso
real se comprobó con el tokenizador del contenedor fijado y
`truncate=False`, sin cargar pesos.
[Pruebas](../tests/test_dialogue_text_blocks.py)
· [Auditoría CLIP](../.runtime/dq-flex-batch-development/flexible/e1-blocks/clip-budget.json).

CT2L E1 queda sellado con el cargador `direct_mmap` y CUDA. El plan
vincula el historial, la auditoría, el E0 común y los recursos del
recuperador. El adaptador supervisado admite procedencia por bloques
mediante `validated_blocks_sha256`. Mantiene explícita la procedencia
nativa histórica y usa sus guardas y StageLease. El snapshot privado
se obtuvo del runtime anterior aplicando el parche del adaptador.
El lanzador verifica los artefactos locales y repite el preflight
vivo bajo StageLease antes de cualquier arranque autorizado.
[Lanzador](../scripts/run_dialogue_blocks_ct2l.py)
· [Parche de procedencia](../scripts/dialogue_blocks_ct2l_adapter.patch).

- UUID `5bc7fd84-0df4-40e0-9a0b-21d5e19fc855`.
- SHA-256 canónico del plan `3b9eadc193834c49249e19d3c78d27bc4d0de3df069d25a015e0ee85c947677f`.
- SHA-256 canónico de la operación `f0d7a9137c68a09dfb9b4fd6603b365e57c64da2f517a7c860c8365dfeca3945`.
- Preflight `PASS_NO_INFERENCE` con cinco muestras, 86,65 GiB de RAM
  disponible mínima, PSI avg10 de 0,00 %, sin deltas bloqueantes,
  sin procesos CUDA ajenos y StageLease libre. Cero arranques,
  cargas e inferencias.
  [Recibo](../.runtime/dq-flex-batch-development/flexible/e1-blocks/preflight.json).

El permiso pendiente cubre una carga y una recuperación, con cero
reintentos y cero fallback. Tras un terminal válido de E1, el panel
visual B de Q2 se prepara a partir del ranking bajo el protocolo
privado del testigo. La generación de Q2 requiere su propio sello y
autorización.
[Solicitud de autorización](../.runtime/dq-flex-batch-development/flexible/e1-blocks/authorization.request.json).


### Comprobación de variante antes de CT2L E1

El 25 de noviembre de 2026 se verificaron el UUID, los SHA-256
canónicos y la vigencia de la autorización hasta las 22:59 UTC.
El preflight vivo bajo StageLease dio `PASS_NO_INFERENCE`, con
92.984.569.856 B de RAM disponible mínima, PSI avg10 de 0,00 %,
cero deltas bloqueantes y ausencia de procesos CUDA ajenos.
La auditoría offline volvió a ejecutar el tokenizador CLIP con
`truncate=False`. Coincidieron los IDs efectivos y el hash del
texto sellado. La entrada contiene las seis unidades de la
traducción original y las tres de Q1, en el orden validado.
Ocupa 153 de 300 posiciones, incluidos inicio y fin.

La revisión de variante registró `BLOCKED_VARIANT_MISMATCH`.
La traducción administrativa preserva información, referentes,
relaciones espaciales, orientación relativa al observador e
incertidumbre. Su preparación empleó un cotejo de fidelidad
literal. El contrato `en_cartographic` pide una reformulación
centrada en entidades y relaciones cartográficamente
representables, con revisión de los detalles puramente visuales
y del alcance de afirmaciones, negaciones y visibilidad.
El expediente sellado carece de esa revisión. Por ejemplo,
conservó el color de los ornamentos y las esculturas decorativas
como parte del inventario visual completo. En una nueva revisión,
cada detalle debe juzgarse en su contexto y preservarse cuando
su eliminación cambie el significado. El plan se conservó intacto.
La operación quedó sin consumir, con cero arranques, cargas y
recuperaciones. El panel y Q2 quedan pendientes de un E1 válido.
[Contrato `en_cartographic`](../results/generated/dialogue-v3-en-cartographic-preparation-v1/query-construction-contract.json)
· [Recibo de revisión y preflight vivo](../.runtime/dq-flex-batch-development/flexible/e1-blocks/variant-preexecution-review.json).

H33 se conserva como validación funcional. E0 recibió el original
en español. La entrada E1 revisada pertenece a una traducción
administrativa del original y Q1. Una comparación posterior de
los rankings deberá considerar conjuntamente el cambio de idioma
y la información nueva, además de cualquier reformulación
cartográfica que se aplique al sucesor. E0 queda como referencia
común, sin repetición. Flexible y Batch deben usar la misma base
traducida revisada y la misma política de acumulación.

Para los siguientes turnos se mantiene Qwen3-8B con una salida
limitada al nuevo bloque `en_cartographic`, mientras los
literales y los bloques aceptados proporcionan contexto. El
bloque se revisa para conservar relaciones, incertidumbre,
negación, visibilidad y correcciones. CT2L recibe siempre la
concatenación de todas las unidades activas. El prompt de bloques
vigente pide inglés y fidelidad. El siguiente contrato deberá
incorporar explícitamente la variante cartográfica y su revisión
antes de emitir un nuevo sello.

La plantilla local del checkpoint Qwen3-8B admite
`enable_thinking=False`. La prueba offline de ambos valores
confirmó que el valor falso cierra el bloque de razonamiento en
el prefijo de generación. Ese valor ya estaba activo en el
perfil textual H33 y en la ejecución v2. En las siguientes
llamadas autorizadas se deberán persistir los tokens reales de
entrada y los IDs generados antes de decodificar, el motivo de
parada y si se alcanzó el límite. Se medirán por separado la carga
y la generación durante esas llamadas, sin benchmarks adicionales.

Tras H33 quedan pendientes la residencia de CT2L y su galería,
la reutilización de pesos y embeddings, la reducción de
inicializaciones, una posible caché de representaciones visuales
de DQ-Pilot, la separación temporal de encoder visual y prefill,
y la integración global del componente de bloques en el MVP.


### Contrato cartográfico compartido para los bloques

La tarea original es `translate_en_cartographic` de F5.2.
`build_prompt` usa la misma instrucción histórica de reformulación,
preservación de entidades OSM, relaciones, orientación, negaciones,
números y distancias. `protect_toponyms` y `restore_toponyms`
vinculan las menciones protegidas mediante placeholders exactos.
La variante de DialogueVPR añade una condición explícita sobre
visibilidad. No poder observar un elemento desde una posición
no afirma que esté ausente de la zona. Las pruebas históricas
incluyen topónimos, distancias, orientación y negación de
visibilidad. Se conservan el contrato de preparación y sus
ejemplos y comprobaciones previas.
[Instrucción y funciones F5](../src/tfg_phase0/f5_text_transform.py)
· [Contrato DialogueVPR](../results/generated/dialogue-v3-en-cartographic-preparation-v1/query-construction-contract.json)
· [Pruebas F5](../tests/test_phase5_text_transform.py).

El componente de bloques reutiliza la instrucción F5 en una
envoltura JSON. Cada fila identifica un turno. E0 traduce solo
el original español y crea la base común. Flexible añade solo
el turno nuevo de E1 a E3. Batch admite los turnos nuevos en
una única llamada. Las preguntas y el historial resuelven
referentes. Cada salida nativa queda vinculada al prompt y a
las fuentes por hash. La aceptación exige revisión cartográfica
y semántica, y una corrección explícita sustituye las unidades
afectadas. El historial conserva toda la evidencia literal.
Los detalles visuales que ayudan a reconocer una entidad o
relación se preservan aunque OSM no los registre. La aplicación
del contrato tampoco transforma una impresión en una afirmación.
La descripción para CT2L se forma con todas las unidades activas,
y se detiene si supera 300 posiciones CLIP. El lanzador de bloques
exige la variante verificada antes de sellar CT2L.
[Componente](../src/tfg_phase0/dialogue_text_blocks.py)
· [Lanzador CT2L](../scripts/run_dialogue_blocks_ct2l.py).

El perfil CPU de Qwen3-8B conserva BF16, semilla 0, decodificación
determinista, `enable_thinking=False`, sin truncamiento de entrada
y un único intento. El límite habitual es de 256 tokens nuevos.
La preparación conjunta de dos bloques reserva hasta 384 por la
envoltura JSON y las dos salidas. El worker mide tokens de entrada
y de salida antes de decodificar, EOS, llegada al límite, posible
truncamiento, carga, tiempo hasta el primer token y generación.
El lanzador conserva el tiempo total supervisado. Las guardas y
StageLease se reutilizan. El componente está preparado para
consumo desde sesiones del backend del MVP. El MVP aún no lo usa.
Veinticinco pruebas offline cubren la integración cartográfica
existente, el contrato F5, las propuestas por bloques, los
topónimos, la corrección, la vinculación de fuentes, el presupuesto
y la telemetría. Estas comprobaciones no incluyen inferencia real.
[Lanzador Qwen](../scripts/run_dialogue_cartographic_qwen.py)
· [Adaptación del worker](../scripts/dialogue_cartographic_qwen_cpu.patch).

### H33 E1 pendiente de Qwen nativo

El archivo A3-E0 de H33 contenía una solicitud pendiente de
autorización, con el mismo SHA-256 de la descripción española
y uso previsto común para A1. En los expedientes inspeccionados
no se encontró una salida E0 `en_cartographic` validada y
reutilizable. E0 en español permanece como referencia de la
validación funcional y fuente del ranking que originó Q1.
La traducción administrativa y los rechazos v1 y v2 conservan
su procedencia. La operación CT2L anterior queda intacta y sin
consumir, pendiente de sustitución por un nuevo sello cuando
existan ambos bloques nativos revisados.

Se selló una sola carga y una sola generación Qwen CPU. La
solicitud emite por separado la base común y el bloque Q1,
a partir de los literales atestados. El preflight con el
tokenizador registró 666 tokens de entrada y 384 nuevos como
máximo, con `enable_thinking=False` y sin truncamiento. El
preflight de host bajo StageLease dio `PASS_NO_INFERENCE`,
con 92.863.234.048 B de RAM disponible mínima, PSI 0,00 % y sin
deltas bloqueantes. La preparación consumió cero cargas y
generaciones. Tras la autorización y una revisión conforme,
se comprobará el texto completo con CLIP y se sellará CT2L
E1 con `direct_mmap` y CUDA.
[Solicitud Qwen](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen/authorization.request.json)
· [Preflight](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen/preflight.json).

### Parada de memoria de Qwen cartográfico en H33

La operación única `1896697a-c62f-485c-ac49-3daac28ed0ff` verificó
la vigencia, los hashes y el preflight vivo bajo StageLease. La
guarda de memoria del worker CPU la detuvo con `STOPPED_MEMORY` al
detectar un segundo episodio de reclaim directo global 3,503 s
después del primero, dentro de la ventana de 10 s. En la segunda
muestra se añadieron 9.540 páginas escaneadas y 9.535 recuperadas
en el host. Los contadores observados del cgroup del worker no
registraron reclaim directo, swap ni OOM en ese intervalo. El
RSS en la muestra de parada fue de 10.527.320 KiB y el máximo
observado del cgroup fue de 902.934.528 B. El PSI global avg10 fue
0,00 %. El total supervisado fue de 69,799 s. Se verificaron
el cierre del worker, la retirada del cgroup y la liberación de
StageLease.

El worker terminó antes de publicar los bloques o su telemetría
nativa. Los 666 tokens pertenecen a la tokenización previa. El
conteo real del worker, los tokens generados, el motivo de parada
del decodificador, los tiempos de carga, TTFT y generación y el
presupuesto CLIP del resultado quedaron sin medición. La parada
de memoria impidió la revisión semántica. La base común sigue
pendiente, CT2L E1 quedó sin sellar para esta salida y no hubo
reintentos. Para continuar se requiere una nueva operación
autorizada con el mismo contrato y guardas cuando el host esté
estable.
[Recibo de ejecución](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen/execution-review.json).

### Reemisión CPU tras comprobar el historial GPU

F5.2b completó dos ejecuciones reales de Qwen3-8B en la GB10
ARM64, con 18/18 textos por ejecución y revisión humana. Usó el
snapshot `b968826d9c46dd6066d109eabc6255188de91218` de cinco shards
BF16 y el adaptador local Transformers 5.9.0 con Accelerate
1.13.0, PyTorch 2.11.0+cu130 y CUDA 13.0. El cargador usó
`from_pretrained`, `torch_dtype="auto"` y `device_map="cuda"`.
El adaptador delegaba la selección de atención a Transformers.
Con semilla 0, greedy, hasta 256 tokens y `enable_thinking=False`,
la carga duró 82,04 y 89,28 s, la generación media 1,27 s por
variante, y la memoria asignada y reservada tras la carga fue de
16.381.490.176 y 16.385.048.576 B, con pico asignado de
16.425.854.976 B. El artefacto F5.2b identifica el runtime Python
y no fija una imagen Docker.
[Registros F5.2b](PHASE5_TEXT_TRANSFORMATION.md#telemetría-real-y-reproducibilidad).

El MVP F5.11 completó generación textual y recuperación real con
Qwen y CT2L residentes, en la imagen ARM64
`crosstext2loc-gb10:f511`. Su ID coincide con la imagen disponible
hoy. La auditoría histórica identifica PyTorch
`2.11.0a0+eb65b36914.nv26.02`, CUDA 13.1 y Transformers 5.9.0 para
esa imagen. El smoke conjunto registró 18.093.952.512 B asignados y
18.161.336.320 B reservados con ambos modelos cargados. El smoke
de noviembre registró 84,259 s de carga de Qwen C2. Las guardas
históricas muestreaban los extremos de las fases o comprobaban
recursos antes de la siguiente fase. DQ38 reutilizó esos argumentos
de carga en modo aislado y con guardas intrafase. El supervisor
detuvo la carga de Qwen textual en 155 de 399 pesos por PSI global
reciente. El programa supervisado de DialogueVPR adoptó CPU BF16
para aislar la carga textual de CUDA y completar la secuencia con
StageLease. Los éxitos históricos prueban carga y generación GPU.
La ejecución GPU supervisada del contrato actual por bloques
sigue sin validarse. Se aplica el caso C y la GPU textual queda
como optimización futura. No se infirió paridad CPU/GPU.
[Validación MVP](MVP.md#validación-f511)
· [Comparación con DQ38](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md)
· [Ciclo supervisado CPU](DQ_CPU_RESIDENT.md).

La operación interrumpida quedó archivada. En sus dos episodios
la sonda observó reclaim directo en el host, con delta cero
de reclaim directo en el cgroup del worker. El PSI local avg10
fue 0,00 % y los contadores acumulativos locales sí se movieron.
La evidencia no identifica al proceso que originó el reclaim.
Se comprobó el cierre Docker, PID anterior ausente, cgroup retirado
y StageLease libre. El preflight reglado obtuvo cinco muestras en
8,109 s, más tres muestras de la guarda A. RAM disponible mínima
92.967.030.784 B, PSI global avg10 0,00 %, sin deltas de reclaim,
swap u OOM. La GB10 reportó dos procesos gráficos y ningún proceso
CUDA de cómputo. NVML devuelve N/A para memoria total, usada y
reservada. No existe un allocator CUDA propio que medir en el
preflight. El PSI local actual del worker es inaplicable por
retirada del cgroup. En una lectura puntual del cgroup de la
sonda, PSI avg10 some/full fue 0,00 %. No se inició un worker.
[Recibo de reemisión](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/reissue-review.json).

La nueva operación `46085742-ba2f-4318-885a-494db0f9a0d2` conserva
byte a byte la entrada y el recibo de tokenización, así como el
código, el modelo, la imagen, la política de memoria y el límite de
360 s. Sigue siendo una sola carga y una sola generación CPU,
666 tokens de entrada, máximo 384 nuevos, `enable_thinking=False`,
cero reintentos y cero fallback. Queda pendiente autorización.
[Solicitud](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/authorization.request.json)
· [Preflight](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/preflight.json).

### Parada de la reemisión CPU de H33

El 25 de noviembre de 2026 se verificaron los sellos, la vigencia
y la configuración de la operación `46085742-ba2f-4318-885a-494db0f9a0d2`.
El preflight vivo bajo StageLease pasó con 92.885.929.984 B de RAM
disponible mínima, PSI avg10 de 0,00 % y sin deltas bloqueantes.
La guarda detuvo el único arranque con `STOPPED_MEMORY`. El motivo
específico fue reclaim directo en el cgroup del worker. La condición
del código se denomina `reclaim o swap cgroup`. En la muestra de
parada el cgroup registró 598 páginas escaneadas y 598 recuperadas
por reclaim directo, con ocupación de swap cero y sin eventos OOM.
En ese intervalo el host registró además 19.077 páginas escaneadas
y 19.035 recuperadas por reclaim directo, sin actividad swap ni OOM.
El PSI avg10 global y local fue 0,00 %, con deltas acumulativos PSI
globales de 2.722 µs some y 2.712 µs full. La evidencia local acredita
reclaim en el cgroup del worker. Los contadores globales no
identifican el origen del resto de la actividad.

El RSS en la muestra de parada fue de 5.846.284 KiB. El máximo de
cgroup observado por la sonda pasiva fue de 825.999.360 B. Estas
métricas tienen alcances contables distintos. El tiempo total
supervisado fue de 50,735 s. El worker salió con código 143, el
cgroup quedó retirado y StageLease liberado. El worker terminó sin
publicar bloques ni telemetría nativa. Los 666 tokens corresponden a
la tokenización previa. Quedaron sin registro el conteo real de
entrada y salida, la parada del decodificador, la carga, el TTFT y
la generación. Tampoco se pudo validar el contenido ni medir su
presupuesto CLIP. CT2L E1 quedó sin sellar y Q2 sigue pendiente.

Se cierra la secuencia de intentos tras esta segunda interrupción.
Se conservan la comparación histórica CPU/GPU y las mediciones de
F5.2b y MVP como evidencia de configuraciones distintas. El rescate
de Qwen textual en GPU, la reducción de la carga, la residencia
segura de Qwen o CT2L con su galería y la gestión secuencial de
recursos quedan como optimizaciones posteriores a H33.
[Recibo de ejecución](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/execution-review.json)
· [Historial GPU y elección de CPU](#reemisión-cpu-tras-comprobar-el-historial-gpu).

### Diagnóstico localizado y decisión de ejecución

Los logs Docker conservados de ambos intentos por bloques muestran
`Loading weights: 399/399` antes del STOP. Esto acredita la finalización
de la barra de materialización de los pesos. El worker publica la
medición de `from_pretrained` y el TTFT al terminar `generate`. Los dos
procesos se cerraron antes de esa publicación. La evidencia no fija
el retorno del constructor ni el inicio o fin del prefill, el primer
token o el inicio de la decodificación. La fase registrada por la
guarda en ambos casos fue `container_running`.

| Operación CPU | Entrada / máximo nuevo | RAM disponible preflight / STOP, GiB | RSS al STOP, GiB | Cgroup al STOP / pico observado, B | Resultado |
|---|---:|---:|---:|---:|---|
| Qwen v1 | 430 / 256 | 90,988 / — | — | — / — | Carga 0,364 s, generación 75,377 s |
| Qwen v2 | 480 / 256 | 86,665 / — | — | — / 858.128.384 | Carga 0,340 s, generación 100,081 s |
| Bloques, intento inicial | 666 / 384 | 86,618 / 85,925 | 10,040 | 873.050.112 / 902.934.528 | Segundo reclaim global dentro de 10 s |
| Bloques, reemisión | 666 / 384 | 86,507 / 85,982 | 5,575 | 813.551.616 / 825.999.360 | Reclaim directo en el cgroup |

Las cuatro operaciones usaron el mismo snapshot Qwen3-8B, BF16,
Transformers local, `from_pretrained` con `device_map="cpu"`, la misma
imagen ARM64 y la misma guarda B. Ninguna forzó una implementación de
atención distinta. Docker registró `Memory=0`, `MemorySwap=0` y
`MemoryReservation=0` en las cuatro. Los intentos detenidos registraron
`memory.max=max` en el cgroup del worker. `memory.high` quedó sin
capturar. `memory.events` y `memory.events.local` estaban a cero.
Los picos observados corresponden al cgroup y se reportan
separadamente del RSS. Las versiones v1 y v2 completaron la ejecución
con delta cero de reclaim directo, swap I/O y OOM, y sus textos fueron
rechazados por fidelidad. En el worker por bloques cambian la longitud
del prompt, el límite de salida y la instrumentación de primer token.
El archivo histórico no permite aislar el efecto de esos cambios
frente a la actividad de memoria del host.

La guarda permite vigilar un primer incremento global y detiene un
segundo dentro de 10 s. En el primer intento hubo 3,503 s entre los
incrementos, y 10.585 páginas escaneadas y 10.580 recuperadas
globalmente desde la línea base. El reclaim directo local permaneció
a cero. En la reemisión la guarda detectó contadores positivos de
reclaim en el cgroup, antes de aplicar el criterio global. El motivo
registrado es `reclaim o swap cgroup`. Hubo cero swap local y cero
actividad de swap global. Los 598 escaneos y recuperaciones del
cgroup equivalen, cada contador, a 2.449.408 B, o 2,336 MiB, con una
página de 4.096 B confirmada por `getconf PAGESIZE`. El delta del
cgroup en caché de archivos fue −2.449.408 B en ese intervalo. La
contabilidad no identifica el archivo ni el disparador. En la misma
muestra hubo 19.077 páginas escaneadas y 19.035 recuperadas
globalmente. En ambos STOP, PSI avg10 global y local fue 0,00 %,
los contadores acumulativos sí variaron y OOM quedó en cero.
Estas medidas describen reclamación y tiempo de espera, sin
acreditar agotamiento de memoria ni atribuir los eventos globales
a Qwen. Se verificó la liberación de StageLease en ambos casos.
[Recibo comparativo](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/localized-diagnosis.json).

En GB10, los resultados históricos F5.2b y MVP acreditan generación
GPU BF16 con el mismo checkpoint y cargador local de Transformers.
F5.2b registró 82,04 y 89,28 s de carga y unos 1,27 s de generación
por variante. MVP incluyó una carga conjunta con CT2L y condiciones
de supervisión distintas. La GB10 comparte memoria física entre
CPU y GPU. Mover los pesos a CUDA cambia la asignación y el
comportamiento de carga, y no garantiza aislamiento de la presión
del host. En DQ38, el intento GPU aislado y supervisado se detuvo
durante la carga por PSI global reciente, a 155 de 399 pesos.
[Historial GPU](#reemisión-cpu-tras-comprobar-el-historial-gpu)
· [Comparación DQ38](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md).

**Decisión.** No hay una operación nueva técnicamente justificada.
A requeriría identificar una causa corregible y acotada en CPU.
La falta de marcadores de fase es una limitación diagnóstica.
B conserva un cargador conocido, pero la evidencia supervisada
existente no acredita que supere las guardas actuales.
C reduciría la longitud de cada solicitud, con dos cargas del
mismo checkpoint. La fase en que ocurrió el reclaim impide
justificar esa reducción como corrección. La secuencia queda
detenida con el contrato por bloques, CT2L E1 y Q2 pendientes.

### Revisión de la guarda y propuesta de instrumentación

La política B de Qwen distingue presión y reclaim por alcance.
Comprueba RAM disponible (suelo de 40 GiB), RSS del worker (techo
de 32 GiB), identidad, integridad y tiempo de las muestras, PSI
global y local avg10 y PSI reciente some/full, ambos con umbral
0,10 %, además de OOM y swap. Permite un primer pulso de reclaim
directo global con una referencia viva de cgroup. Detiene el segundo
pulso en la ventana de 10 s. En cambio, el primer incremento de
reclaim directo local dispara STOP aunque sea pequeño. El mismo
mensaje cubre otros contadores positivos de swap local o swap
ocupada. La rama no mide la magnitud del reclaim local ni espera
una muestra de confirmación. Lee eventos y el límite máximo del
cgroup, pero la regla histórica de eventos solo evalúa `oom` y
`oom_kill`, con límites operativos adicionales de RAM y RSS.
`memory.high` y `memory.peak` no estaban en esa sonda. Los STOP de
H33 acreditan reclaim e incrementos de PSI acumulado, con swap y
OOM a cero. La RAM y el avg10 en esas muestras no determinan por
sí solos si la presión habría cedido.
[Guarda Qwen archivada](../.runtime/dq-flex-batch-development/source-qwen-cartographic-blocks/scripts/dq_pilot37_memory_policy.py).

CT2L separa umbrales críticos, eventos de límite, swap, OOM,
presión local y magnitud del reclaim. Su ruta supervisada permite
un solo aviso de reclaim pequeño por operación, con RAM mínima de
60 GiB en esa excepción, un techo de 8 MiB global y 2 MiB local y
un intervalo máximo de 2 s. Requiere una muestra viva posterior
limpia. Un aviso pendiente, repetido o sin confirmación detiene
la ejecución. La ruta DQ56 de DQ-Pilot mantiene STOP para presión
local o PSI global corroborado por reclaim. Admite un aviso global
aislado con confirmación en la muestra siguiente, hasta 3 s. La
variante CPU lleva, además, un presupuesto acumulado de 100 µs
para micro-PSI sin señales corroborantes en 10 s. Este presupuesto
trata espera por presión y no concede tolerancia de reclaim local.
El supervisor y StageLease controlan exclusión, identidad, preflight,
arranque autorizado, STOP y liberación. La excepción de un guard
no altera ese ciclo de custodia.
[Guarda CT2L](../.runtime/dq-flex-batch-development/source-ct2l-blocks/research/dq_supervised_ct2l.py)
· [Guarda DQ56](../.runtime/dq-flex-batch-development/source-qwen-cartographic-blocks/research/dq_pilot56_host.py)
· [Pruebas y política DQ56 CPU](DQ_Q2_PSI_RECOVERY.md).

La regla de Qwen es conservadora y poco graduada ante reclaim local
pequeño. Eso no demuestra que estas dos paradas fueran desproporcionadas.
En la muestra decisiva del primer STOP el máximo de scan/steal
global fue 39.075.840 B (37,266 MiB) y el local cero. En el segundo,
el máximo global fue 78.139.392 B (74,520 MiB) y el local 2.449.408 B
(2,336 MiB). Se usa el máximo de los dos contadores para evitar
contar dos veces las mismas páginas. Se evaluaron esas magnitudes
con la clase de CT2L y datos sintéticos, manteniendo su configuración
existente. Ambos intervalos dispararon su techo global y el segundo
también el local. Es una proyección por intervalo. Los historiales
incompletos no permiten un replay fiel de las ejecuciones completas.
Las pruebas sintéticas verificaron aviso y confirmación, STOP por
recurrencia, falta de confirmación al desaparecer el cgroup, muestra
tardía, swap y OOM.
[Contadores originales](../.runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen-reissue/localized-diagnosis.json).

La corrección mínima de diagnóstico es persistir los marcadores de
fase durante la ejecución. Se preparó un parche **sin aplicar** para
el worker de bloques. El boceto escribe un fichero atómico por fase,
con identidad y reloj monotónico, desde la preparación de entradas y
los extremos de `from_pretrained` hasta prefill, primer token,
primera llamada de decodificación, fin de `generate` y retirada de
referencias del worker. Mide en esos puntos `memory.high`,
`memory.max`, `memory.current`, `memory.peak`, swap, PSI y eventos
del cgroup, y señala los archivos no disponibles. El postflight
del supervisor sigue siendo la prueba de liberación efectiva.
El parche se comprobó con `git apply --check` y, en una copia
temporal con dobles, con dos forwards, EOS en el primer token y una
interrupción antes del primer token. Una salida después del primer
token queda diferenciada de una que llegó a otro forward. Quedan
por verificar, antes de cualquier uso operativo, la visibilidad
del cgroup en el contenedor aprobado, el encadenamiento con el
postflight y la supervivencia del último fichero completo ante
un STOP real. No se ejecutó un modelo.
[Parche propuesto](../scripts/dialogue_cartographic_qwen_phase_trace.proposed.patch).

Para una revisión futura de la guarda, la propuesta es evaluar en
modo sombra el patrón de aviso único y confirmación de CT2L,
manteniendo STOP inmediato con swap I/O u ocupación, OOM, eventos
de límite, presión sostenida, magnitud fuera de presupuesto,
recurrencia o telemetría inválida. Mantener los umbrales de PSI y
RAM de Qwen y el control de RSS e identidad. Las holguras y topes
de una excepción exigirían calibración propia antes de formular un
cambio operativo. Entre las pruebas pendientes están los límites
exactos, recurrencia dentro y fuera de ventana, eventos simultáneos,
presión sostenida, contadores regresivos, cambio de cgroup y
conservación del postflight y de StageLease. No se propone subir los
techos de CT2L para admitir los incidentes archivados.

La recomendación es conservar CPU como perfil supervisado de
referencia para Qwen. La ruta GPU histórica conserva el cargador
local validado funcionalmente y queda pendiente de demostrar el
ciclo supervisado. DQ38 se detuvo por PSI reciente por encima del
umbral durante la carga y seguiría siendo un STOP crítico con la
revisión propuesta. Una excepción de reclaim aislado no resuelve
ese fallo. El borrador de telemetría queda pendiente de aprobación
y puede incorporarse a una ejecución funcional futura cuando exista
una corrección técnica que la justifique. No se prepara una
inferencia dedicada a recoger más telemetría. Para cerrar el TFG
sin repetir H33, documentar H33 como bloqueo operativo y basar la
demostración de la cadena en las rondas supervisadas ya completadas
del expediente integrado, junto con las pruebas offline del
contrato por bloques. CT2L E1 y Q2 de H33 quedan pendientes.
[Expediente con recuperación y Q2](DQ_E2_FUNCTIONAL_VALIDATION.md).

## Cierre provisional e inventario de integración

**H33 queda como validación funcional parcial bloqueada por la
supervisión de memoria.** E0 está completado y permanece como
referencia en español. Flexible produjo una Q1 técnicamente válida
con las diez fotografías de B. Se archivó una respuesta humana real
y atestada. Qwen v1 y v2 finalizaron y se rechazaron por fidelidad.
Se implementaron la actualización por bloques y la adaptación
`en_cartographic`, con 25 pruebas offline superadas. Los dos intentos
de generación nativa por bloques se interrumpieron por reclaim,
primero global recurrente y luego local. La traducción administrativa
se conserva como antecedente con su bloqueo de variante. CT2L E1,
Q2, Q3 y la ejecución Batch de H33 siguen pendientes. Se conservan
los planes y artefactos de ambas ramas. El par no aporta una
comparación científica entre Flexible y Batch.

La configuración objetivo mantiene Flexible adaptativo con máximo
de tres rondas, una pregunta principal y hasta dos aclaraciones
relacionadas por ronda. Usa Top-10 de CT2L, una fotografía Mapillary
por candidato, lado máximo de 560 px, DQ-Pilot en CPU BF16/SDPA,
`StoppingCriteria` y el validador espacial corregido. Qwen3-8B
textual usa `en_cartographic` y conserva una base común y los
bloques revisados. CrossText2Loc usa CUDA FP32 y `direct_mmap`.
Cada recuperación recibe la descripción acumulada completa y
exige una auditoría CLIP que incluya inicio y fin en las 300
posiciones. Batch queda implementado como alternativa de lote
con una sola recuperación final y con la misma política textual.

### Aplicación de la telemetría

Se aplicó el parche autorizado al runtime aislado
`source-qwen-cartographic-blocks-traced`. El único archivo cambiado
frente al snapshot previo fue `scripts/run_dq_qwen_cpu_worker.py`.
El runtime previo conserva su código y sus sellos. El parche añade
archivos de fase atómicos con hash de operación y reloj monotónico.
Registra preparación, inicio y retorno de `from_pretrained`,
prefill, primer token, primera llamada de decodificación, retorno
de generación y retirada de referencias. Cada marca lee
`memory.high`, `memory.max`, uso y pico del cgroup, PSI, reclaim
en `memory.stat`, swap y eventos de límite y OOM. El postflight
ya existente sigue acreditando la liberación efectiva de recursos.
Se verificó el diff y se probaron solo tres escenarios con dobles.
El caso completo persistió 11 marcas, EOS en el primer token
persistió 10 y la interrupción simulada antes del primer token
conservó 6. Queda pendiente verificar estas lecturas dentro del
contenedor supervisado en la próxima operación real que se apruebe
por motivos funcionales. No se preparó una operación nueva.
[Worker aplicado](../.runtime/dq-flex-batch-development/source-qwen-cartographic-blocks-traced/scripts/run_dq_qwen_cpu_worker.py)
· [Parche](../scripts/dialogue_cartographic_qwen_phase_trace.proposed.patch)
· [Recibo offline](../.runtime/dq-flex-batch-development/qwen-phase-trace-application.json).

### Componentes reutilizables y tareas pendientes

| Componente | Código y contratos | Evidencia y conexión pendiente |
|---|---|---|
| DQ-Pilot Flexible y Batch | `GeneratedQuestionStop`, `project_batch`, runtime `dq_pilot_gb10_runtime_v1.py` y launcher `run_dq_development_pair.py` | Flexible E0 real con B en H33. El validador espacial y la parada son reutilizables. Batch y su delimitador exterior se comprobaron offline. Conectar preguntas y aclaraciones validadas al estado del MVP. |
| Panel B | `classify_camera_candidate`, `annotate_ambiguity`, selector y sellador actuales | Selección, caché Mapillary, JPEG único y orden comprobados para E0. Reutilizar los criterios al preparar cada panel desde el ranking efectivo. La calidad perceptual y la capacidad discriminativa requieren evaluación. |
| Qwen textual y acumulación | `begin_cartographic`, `cartographic_request`, `cartographic_proposal`, `accept`, `audit_clip` y `run_dialogue_cartographic_qwen.py` | F5.2 y ejecuciones CPU previas acreditan generación textual real. Los bloques nativos cartográficos, su composición y la telemetría nueva tienen pruebas offline. Conectar los literales atestados, la revisión vinculada por hash y la base común al orquestador. |
| CrossText2Loc | `OpenAIClipTextEncoder`, `CrossText2LocRetriever`, `_load_checkpoint_direct` en el snapshot supervisado y `run_dialogue_blocks_ct2l.py` | E0–E3 del expediente integrado y carga directa CUDA FP32 validados con sus entradas. La recuperación H33 con bloques nativos completos sigue pendiente. Integrar la carga directa desde el snapshot probado y exigir `READY_FOR_CT2L`. |
| Supervisión y custodia | `QwenCPUPort`, `DockerCT2LPort`, supervisor DQ53, StageLease y DQ56 | Liberaciones, preflight y terminales acreditados en operaciones reales. Conservar el trabajo fuera de FastAPI, una etapa activa y el circuito durable de autorizaciones y terminales. |
| API y frontend | Backend experimental `dq_supervised_sessions.py`, `freetext_operational.py` y `routes/freetext.py`. MVP principal `backend/atlas_api/main.py`, `routes/retrieval.py` y `frontend/src/api.js`, `main.js` y `map.js` | El expediente integrado acredita FastAPI/SSE y validación en navegador. La API principal mantiene su ruta de recuperación. Trasladar el estado y las proyecciones experimentales, con modo testigo separado de la revisión privada de candidatos. |

Dependencias que se deben fijar al integrar. Imagen ARM64 y
runtime supervisado mediante Docker y cgroups v2,
Transformers/PyTorch para Qwen y DQ-Pilot, CLIP y snapshot
CrossText2Loc para recuperación, catálogos, embeddings, inventario
y medios Mapillary locales, FastAPI y MapLibre. El inventario
de pruebas incluye los validadores de bloques, F5, cartografía y
parada visual, los recibos de no inferencia del par y las
comprobaciones de API, SSE y navegador del expediente integrado.

### Plan mínimo de integración

1. Reutilizar el servicio de sesión experimental detrás de
   FastAPI con una opción de activación. Persistir el original
   inmutable, los turnos literales, la base, sus revisiones y los
   terminales. Probar idempotencia de la respuesta, rechazo de
   hashes divergentes y reanudación desde una etapa detenida.
2. Conectar los tres workers secuenciales mediante el supervisor
   existente. El estado avanza después de recibir un terminal
   conforme y acreditar la liberación. Antes de CT2L se compone y
   audita el texto completo. Tras CT2L, sellar el panel B del
   nuevo ranking y pedir la siguiente pregunta. Cerrar después
   de la recuperación final o del criterio de parada.
3. Reutilizar SSE y su reconexión en el frontend para mostrar
   estado, pregunta actual y envío de respuesta. Durante la
   sesión del testigo, la proyección debe ocultar rankings y
   fotografías candidatas. Probar esta separación, el estado de
   bloqueo y la finalización con terminales archivados o dobles
   antes de pedir una nueva ejecución real.

### Fuentes para la documentación exhaustiva

- **Perfil visual y par H33.** Comparativas A/B/C, cierre C2, selector,
  plan y preflight de ambos brazos, terminal Flexible E0 y recibo Q1.
  [Cierre multivisual](DQ_MULTIVISUAL_CIERRE.md)
  · [Identidad del par](../.runtime/dq-flex-batch-development/pair.json)
  · [Recibo Q1](../.runtime/dq-flex-batch-development/flexible/turn-1/receipt.json).
- **Texto.** Contrato F5.2, cobertura v1/v2, recuperación administrativa
  bloqueada, contrato por bloques, auditorías CLIP y 25 pruebas.
  [Contrato cartográfico](#contrato-cartográfico-compartido-para-los-bloques)
  · [Validación previa de variante](#comprobación-de-variante-antes-de-ct2l-e1)
  · [Pruebas de bloques](../tests/test_dialogue_text_blocks.py).
- **Ejecución y estabilidad.** Histórico F5.2b/MVP, decisión CPU/GPU,
  ambos STOP, alcance de PSI/reclaim y parche de telemetría.
  [Historial Qwen](DQ_PILOT41_QWEN_HISTORICAL_COMPARISON.md)
  · [Diagnóstico H33](#diagnóstico-localizado-y-decisión-de-ejecución)
  · [Recibo de aplicación](../.runtime/dq-flex-batch-development/qwen-phase-trace-application.json).
- **Integración real previa.** Contratos y resultados E0–E3, Q2
  recuperada, Q3 reformulada administrativamente, rankings y pruebas
  de frontend. Sus respuestas y protocolo delimitan el alcance.
  [Validación E2](DQ_E2_FUNCTIONAL_VALIDATION.md)
  · [Cierre funcional E3](DQ_E3_FUNCTIONAL_CLOSURE.md).

Quedan aplazadas la recuperación de Qwen textual en GPU supervisada,
la residencia segura de Qwen y CT2L, la reutilización de galería
y embeddings, la caché de representaciones visuales, la revisión del
control de calidad fotográfica, la calibración de guardas en modo
sombra, el cierre completo de H33 y la comparación Flexible–Batch.
