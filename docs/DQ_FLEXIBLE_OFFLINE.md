# DialogueVPR Flexible y primer experimento CPU

Los [planes operativos y resultados de preflight](DQ_FLEX_CPU_CONCISE_01.md) actualizan el estado del ensayo.

El contrato Flexible está implementado y probado offline en el worktree
operativo `/tmp/opencode/tfg-integrated-app`. Conserva una principal, hasta dos
aclaraciones y una respuesta conjunta por ronda. La prueba del controlador usa
dobles de Qwen y CT2L, conserva E0–E3 con sus rankings y reservas, y guarda el
raw completo en la transacción privada existente. Q2 se proyecta literalmente
como principal y aclaración. Q3 sigue rechazada por referirse a las imágenes.
La proyección candidata contiene hashes de raw, solicitud, panel y ranking.
Antes de exponerla se requiere revisión dirigida del referente común, novedad,
fundamento visual, discriminación y facilidad de respuesta. Las reglas de forma
solo detectan algunos casos de redundancia, ambigüedad y falta de correferencia.
El piloto ya cerrado conserva sus decisiones y procedencias.

## Auditoría de Q1–Q3

Se verificaron los commits privados y hashes de cada solicitud, panel, ranking y
JPEG. El [manifiesto reproducible](../config/dq_flexible_concise_audit_v1.json)
conserva los tres UUID, los hashes completos y los valores sin redondear.
Se usó `tokenizer.json` de la revisión oficial
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` con Tokenizers 0.22.2. Se
reconstruyó el prompt con su plantilla y se comprobaron los totales observados.
Los tokens visuales son la suma de `T×H×W/4` de los cuatro grids. El resto
incluye texto, roles, delimitadores y marcadores de inicio y fin de visión.

| Ronda / panel | Entrada | Visuales | Texto y control | IDs generados | Texto retokenizado | Think | Question | Delimitadores y frontera | Think repetido |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q1 / E0 | 4.340 | 4.144 | 196 | 438 | 437 | 403 | 22 | 12 | 112 |
| Q2 / E1 | 4.025 | 3.774 | 251 | 455 | 454 | 408 | 34 | 12 | 114 |
| Q3 / E2 | 3.723 | 3.441 | 282 | 431 | 430 | 399 | 19 | 12 | 49 |

Cada token retokenizado se atribuye por sus offsets dentro de un bloque. Los
tokens que cruzan una frontera se incluyen con los delimitadores. Las tres
generaciones terminaron por token de parada. La diferencia observada de un
token es compatible con el descarte del EOS al decodificar. Los IDs de salida
individuales no se archivaron. «Think repetido» cuenta posiciones únicas de
apariciones sucesivas de secuencias idénticas de ocho tokens dentro de
`<think>`. Es un indicador literal, que también puede contar frases útiles
repetidas. La valoración de contenido prescindible y su efecto en la calidad
se harán con el ensayo pareado.

| Ronda | Preparación CPU (ms) | TTFT (s) | Cola tras primer token (s) | Generación (s) | Tokens/s generación | Tokens/s tras primer token |
|---|---:|---:|---:|---:|---:|---:|
| Q1 | 56,86 | 150,80 | 352,06 | 502,86 | 0,871 | 1,241 |
| Q2 | 48,35 | 128,21 | 375,18 | 503,40 | 0,904 | 1,210 |
| Q3 | 43,71 | 111,94 | 340,43 | 452,37 | 0,953 | 1,263 |

La preparación histórica mide apertura, RGB y procesador. El reloj de
generación comienza después. TTFT abarca el primer paso completo del modelo.
Falta instrumentar por separado el forward visual, el prefill textual y, para
GPU, la transferencia de entradas. La cola es una resta que puede incluir
decodificación final y trabajo del streamer. El mayor coste medido es esa cola
(70–75 %). El 90–93 % del texto generado corresponde a `<think>`. El
TTFT es el segundo coste dominante. Los tokens visuales representan el 92–95 %
de la entrada, por lo que reducirlos es la primera hipótesis visual para TTFT.
La transformación Qwen y CT2L tras cada respuesta también pesa en la espera
interactiva. El cierre documenta 48–61 s de generación Qwen posterior a una
respuesta y 26–32 s de pared CT2L, además de colas y revisiones.
[Cierre del piloto](DQ_E3_FUNCTIONAL_CLOSURE.md)

## Selección visual actual

| Parámetro | DQ-Pilot del TFG | Evaluación oficial fijada |
|---|---|---|
| Recuperación | CT2L exhaustivo por coseno sobre 253 celdas Madrid-50m, desempate por ID | CMPL/LongCLIP ordena imágenes de la galería por similitud. `--top-k` vale 100 por defecto. BRI usa rango exacto de galería completa |
| Reserva | Top-20 fijo del ranking actual | Se utiliza el ranking Top-K devuelto |
| Panel | Top-3 protegidos y un cuarto del Top-20 que maximiza su distancia geodésica mínima a los ya elegidos. En empate gana el mejor rango | Primeras cuatro entradas del ranking en cada turno, fijado con `indices[:4]` |
| Unidad y cobertura | Cuatro celdas y un JPEG Mapillary por celda, con disponibilidad exigida 4/4 y revisión del panel | Cada entrada es una imagen de galería DQ-Cities. El límite de cuatro se aplica a imágenes, con posible coincidencia de identidad de lugar |
| Fotos y rondas | Caché local, RGB sin transposición EXIF, tres preguntas adaptativas con respuesta humana como objetivo y Qwen textual seguido de CT2L | RGB y JPEG para SGLang, cinco preguntas con answerer simulado a partir de descripciones de referencia. Envío de cuatro imágenes al questioner sin resize explícito en ese cliente. El resize 224×224 bilineal se aplica al retriever |

Los valores 253/20/4/1 y el radio de 100 m están fijados en el adaptador,
expectativa del procesador y solicitud supervisada. El selector genérico sí
parametriza reserva, candidatos protegidos, candidatos del panel, total de fotos,
fotos por candidato y radio. Cambiar los argumentos por sí solo deja
incompatible el contrato DQ-Pilot vigente. El método oficial se verificó en
el checkout local del commit `61f101cd7078d97e592dc3730310c4187929ba12`.
[Evaluación oficial](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/evaluation/dialogue.py)
[Preprocesado oficial del retriever](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/dialogue/retrieval_utils.py)
[Artículo CVPR](https://openaccess.thecvf.com/content/CVPR2026/html/Song_DialogueVPR_Towards_Conversational_Visual_Place_Recognition_CVPR_2026_paper.html)

El inventario se cruza con archivos de caché verificados por tamaño y SHA-256.
La política filtra por radio de ronda y ordena por clase geométrica
(cámara interior, exterior compatible, ambigua, metadatos de orientación
insuficientes, incompatible, no elegible), número de celdas competidoras,
distancia a superficie y centro, mayor calidad metadata, mayor superficie en
píxeles e ID. La clasificación ordena preferencias. No hay un filtro
semántico posterior en ese selector. Cada celda intenta tomar su primera
opción en orden de panel. El mismo ID no se usa dos veces. El selector
genérico intenta una opción adicional de otra secuencia cuando el presupuesto
lo permite, incluso como posible cobertura si la primera opción estaba
ocupada. Con cobertura incompleta, el adaptador cierra la preparación sin
crear la operación; no sustituye la celda por otro candidato de la reserva.
El worker rechaza hashes físicos repetidos dentro del panel. Las
casi duplicadas, la orientación, panoramas y la representatividad se
revisan visualmente. En doce asignaciones hubo diez JPEG distintos por hash.
Los dos JPEG repetidos aparecen entre rondas, sin duplicados dentro de panel.

| Panel | Rangos CT2L en orden de envío | Sufijos de celdas en el mismo orden | Parches fusionados por foto |
|---|---|---|---|
| E0 | 1, 2, 3, 16 | R0006_C0014, R0002_C0003, R0006_C0004, R0016_C0007 | 1.813, 999, 666, 666 |
| E1 | 1, 2, 3, 14 | R0013_C0013, R0013_C0014, R0001_C0013, R0008_C0002 | 777, 999, 999, 999 |
| E2 | 1, 2, 3, 12 | R0006_C0004, R0013_C0014, R0016_C0006, R0001_C0013 | 666, 777, 999, 999 |

Se materializaron cuatro celdas con una foto por celda en cada panel. Los
JPEG archivados miden 1024 px de ancho y 512, 576, 768 o 1365 de alto. El
processor Qwen realiza resize bicúbico por múltiplos de 28, rescale 1/255,
normalización y patch 14 con merge 2. Los tamaños efectivos observados son
1036×504, 1036×588, 1036×756 y 1036×1372. La foto E0 de 1365 px de alto
muestra que «1024» en la adquisición no fija el lado mayor. Se conserva el
panel y el detalle por foto en el manifiesto.

### Comparación visual posterior

| ID | Celdas | Fotos por celda | Total | Control pareado |
|---|---:|---:|---:|---|
| FLEX-VIS-2X1 | 2 | 1 | 2 | Celdas C1 y C4 del 4×1 para conservar contraste espacial |
| FLEX-VIS-4X1 | 4 | 1 | 4 | Control del piloto, mismas cuatro fotos |
| FLEX-VIS-2X2 | 2 | 2 | 4 | Mismas C1 y C4 y primeras fotos que 2×1 |
| FLEX-VIS-4X2 | 4 | 2 | 8 | Mismas cuatro primeras fotos que 4×1 |

Congelar las celdas, el orden y la primera foto para ambas densidades. Una
segunda foto debe añadir visibilidad útil o un punto de vista distinto, de
preferencia de otra secuencia, sin hash duplicado ni casi duplicado en la
revisión. Los paneles incompletos se registran como tales y se excluyen del
par de ese contraste con el denominador visible. Mantener el procesador
constante, medir tokens reales por foto y juzgar si cada añadido aporta
contraste contestable. Probar primero 4×1 frente a 2×1 si domina TTFT. Abrir
las variantes con dos fotos solo ante un problema de cobertura, con
solicitudes y preflight separados. Este diseño está pendiente de ejecución.

## Primer experimento real

**FLEX-CPU-CONCISE-01.** Cambiar solo el mensaje de sistema. Pedir una
frase breve de contraste en `<think>`, una principal centrada en un
detalle observable en `<question>` y hasta dos aclaraciones útiles para
una sola respuesta. Mantener el formato nativo y el presupuesto de
1.024 tokens para poder distinguir concisión de truncamiento. Se conservan
instrucción sembrada (42), historial, fotos, orden, Qwen2.5-VL-7B
DQ-Pilot oficial, one-shot CPU BF16/SDPA, PyTorch CPU 2.11.0 y Transformers
5.9.0 en aarch64, greedy, repetición 1,05, EOS y caché KV. El prompt
conciso añade 19 tokens textuales por caso con respecto al control. La
hipótesis es reducir salida decodificada.

| Pareja | Control archivado | Solicitud borrador SHA-256, prefijo | Orden |
|---|---|---|---:|
| FLEX-CPU-E0 | Q1 `24102f5d`, alto coste visual | `0b9dde16b4cc` | 1 |
| FLEX-CPU-E1 | Q2 `12c0bd04`, principal y aclaración | `71d941b2c6dd` | 2 |
| FLEX-CPU-E2 | Q3 `bdef5167`, referencia interna | `54af8230b55f` | 3 |

Son tres paneles congelados de una misma trayectoria de desarrollo. Sirven
para una decisión de ingeniería inicial y la comparación de regresiones.
Para afirmar generalización se requieren paneles independientes y revisión
humana. Las respuestas y rankings archivados mantienen fijo el contexto de
cada pareja. Ejecutar hasta una generación de la variante por panel como
operaciones aisladas en una raíz nueva, sin avanzar ni reabrir la sesión E0–E3.
Se reutiliza cada control comparable y se aplica el mismo contrato Flexible y
rúbrica a ambos lados offline. Si el runtime, hilos o afinidad resultan
divergentes, etiquetar la comparación como histórica y solicitar controles
contemporáneos aparte. Las trazas existentes no fijan los hilos efectivos.

**Antes de ejecutar.** El validador operativo actual exige el hash del
prompt original. Añadir y verificar en fixture una entrada de ensayo
explícitamente versionada para este único prompt y usar el mismo circuito de
autorización, StageLease, DQ56, cgroup y pre/postflight. Los tres borradores privados están en `.runtime/dq-flexible-concise-01-drafts`
y coinciden con las huellas del manifiesto. Carecen de autorización efectiva
y requieren el preflight específico del worker. Tras verificar el preflight, emitir UUID de
operación nuevos ligados a las tres huellas, build del worker, guardas,
rutas de salida y caducidad. Hace falta autorización expresa para hasta tres
cargas y tres generaciones CPU secuenciales, con cero reintentos, Qwen, CT2L
o VLM en este ensayo. Mantener la política CPU archivada con cgroup de
32 GiB, admisión de 60 GiB y el mecanismo de parada original. Parar antes de
seguir con presión, fallo de guardas o cierre sin acreditar.

**Medición y avance.** Registrar arranque, carga, preparación, transferencia
(si existe), visual forward, prefill, TTFT, IDs de salida o su segmentación
agregada, motivo de fin, decodificación, tokens/s y pared hasta terminal.
Medir RSS/VmHWM, cgroup, señales globales y avisos o STOP. Calificar publicación
previa a reparación y revisar a ciegas claridad, novedad, referente único,
redundancia, discriminación y facilidad de respuesta humana. Cada dimensión usa 0 (fallo), 1 (aceptable) o 2 (clara),
con motivo breve para desacuerdos. Una referencia interna, una premisa sin
fundamento o una aclaración ajena bloquean la publicación. Considerar
avance con ≥30 % de mejora en la mediana de pared de generación, sin caída
de casos publicables en la rúbrica pareada y con equivalente calidad en los
casos publicables. Un recorte por truncamiento invalida el caso. Para la
integración registrar también espera real tras respuesta hasta el ranking,
y el total a la siguiente pregunta cuando corresponda.

## Orden de optimización CPU y GB10

1. Ejecutar primero la comparación del mensaje conciso. Instrumentar una
   llamada visual y el primer forward con relojes monotónicos y sincronización
   en los límites CUDA si se usa GPU. Medir el forward visual anidado y
   distinguirlo del prefill textual y otros costes del primer token. Conservar
   el TTFT original para comparaciones. Si las etiquetas se truncan, revisar
   el formato y el EOS antes de reducir el límite de generación.
2. Si CPU aún incumple, usar el perfil para elegir un único siguiente cambio.
   Con peso en TTFT, comparar 4×1 con 2×1 o probar un tope de píxeles como
   experimento separado. Con peso en decodificación, comparar el ajuste de
   hilos base con un solo ajuste medido dentro del proceso, registrando cpuset,
   intra/inter-op y variables OMP. Mantener BF16/SDPA como control. Cambiar
   kernel solo con evidencia de operadores dominantes y compatibilidad ARM64.
   La cuantización CPU queda detrás por el coste de calificar conversión,
   cobertura de operaciones visuales y calidad. Para reusar entrada visual,
   ligar bytes, orden, processor, dtype y versión. Para reusar KV exigir
   identidad exacta del prefijo, posiciones multimodales y configuración de
   caché. Un nuevo panel invalida reuso por defecto.
3. En GB10, la ruta inicial es BF16/SDPA sobre runtime ARM64 CUDA fijado y
   supervisado. La ruta CPU local cargó los 729 parámetros mapeados. La
   inspección de cabeceras encontró 729 entradas BF16 en cuatro shards y
   correspondencia exacta con el índice. El intento CPU→CUDA llegó a los 729
   pesos CPU y se detuvo en transferencia. La colocación directa histórica
   supervisada tampoco completó. El patrón CT2L de `torch.load(mmap=True)`
   corresponde a su checkpoint PyTorch. DQ-Pilot usa safetensors y requeriría
   verificar un flujo por shard, almacenamiento mapeado CPU, construcción meta,
   asignación de parámetros, buffers materializados y liberación progresiva.
   Evitar una copia CPU de todo el modelo y una reserva CUDA anticipada
   simultánea es una hipótesis para calificar con DQ56, no una equivalencia
   demostrada. Antes de implementar un loader, verificar dispositivo, dtype,
   parámetros, buffers, ausencia de pendientes meta y equivalencia sobre un
   ejemplo de desarrollo. Usar una sonda de carga y liberación, luego un primer
   forward visual/textual y por último una sola generación. Cada etapa requiere
   aprobación propia. Tomar muestras de cgroup y del host, PSI, reclaim,
   swap, DRAM y asignador CUDA. La DRAM de GB10 es compartida y parte de las
   asignaciones CUDA puede escapar a la contabilidad local.
   [Cierre técnico de GB10](DQ_Q1_GB10_TECHNICAL_CLOSURE.md)
   [Guía de NVIDIA](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html)
   [Carga meta y assign en PyTorch](https://docs.pytorch.org/tutorials/recipes/recipes/module_load_state_dict_tips.html)
4. Si BF16 GPU no cumple, calificar un solo backend. vLLM es candidato
   documentado para `Qwen2_5_VLForConditionalGeneration`. Acreditar primero la
   combinación de build ARM64, kernel para GB10, modelo, processor, plantilla,
   grids y EOS. Comparar INT8 o INT4 solo con soporte probado del formato y
   de la ejecución multimodal. Mantener variante cuantizada en artefacto
   propio si se autoriza. El soporte de arquitectura y de un formato por
   separado deja pendiente su combinación con este checkpoint. La residencia
   se ensaya tras acreditar memoria retenida y liberación, con Qwen y CT2L
   secuenciales. Cachear preprocesado o embeddings por hash y orden solo si
   quedan explicados los ahorros y la memoria.
   [Modelos vLLM](https://docs.vllm.ai/en/stable/models/supported_models/)
   [Cuantización vLLM](https://docs.vllm.ai/en/stable/features/quantization/)
   [Guía vLLM para DGX Spark](https://github.com/NVIDIA/dgx-spark-playbooks/blob/main/nvidia/playbook-vllm/README.md)

## Decidir Flexible o Batch

Conservar Flexible si se sostiene la calidad y la novedad entre rondas, la
estabilidad y el presupuesto interactivo acordado. Como umbrales orientativos
para acordar antes de integrar, evaluar hasta 60 s de espera de máquina por
pregunta y hasta 90 s entre respuesta y ranking. En 3–5 paneles informar
mediana, máximo y cada fallo, más el total del diálogo sin tiempo humano.
El 30 % del primer ensayo es un criterio para continuar en CPU. La adopción
en interfaz requiere además medir la espera completa.

Si Flexible sigue fuera del presupuesto tras la primera optimización y el
siguiente cambio de mayor impacto, medir Batch en comparación pareada. Una
sola inferencia sobre E0 genera tres preguntas complementarias, se presentan
secuencialmente, se guardan respuestas y procedencia y se ejecutan Qwen y
CT2L una vez después de la tercera respuesta. Los rankings intermedios se
calculan bajo demanda y su coste se reporta por separado. Comparar espera hasta
primera pregunta, espera acumulada, calidad y complementariedad, facilidad de
respuesta y ranking final sobre paneles con respuestas humanas comparables.
Seleccionar Batch si reduce la espera inicial o acumulada en la práctica,
alcanza el presupuesto acordado y preserva calidad y utilidad suficientes
cuando el usuario prescinde de actualizar el ranking tras cada respuesta.

## Reproducción offline

Desde el worktree operativo y con el Python del entorno DQ fijado, ejecutar
`PYTHONPATH=. python scripts/audit_dq_flexible_baseline.py --checkpoint RUTA_DQ Q1_DIR Q2_DIR Q3_DIR`.
Los tres directorios están dentro de `.runtime/dq-integrated-e0` del repositorio
principal; terminan en los UUID completos del manifiesto y se pasan en orden.
Se emiten métricas, dimensiones y hashes. `--draft-dir` acepta una nueva
ruta con acceso privado y guarda las tres solicitudes borrador. El script lee el almacenamiento
privado y mantiene la salida nativa en su ubicación de origen. Las pruebas
cubren rechazo por forma, Q2, revisión ligada a la proyección,
persistencia privada y tres actualizaciones con E0–E3. Pasaron 66 pruebas dirigidas.
