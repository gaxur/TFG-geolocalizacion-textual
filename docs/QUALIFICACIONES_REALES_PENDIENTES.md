# Preparación de las calificaciones reales pendientes

El titular acepta la consolidación individual dentro de los alcances ya
evaluados. La preparación del 1 de diciembre de 2026 preserva E3, los cuatro
rankings con 1.671 puntuaciones por etapa, la reserva Top-50, los nueve JPEG,
las preguntas y respuestas, la calificación CT2L, los recibos de Qwen y DQ56,
los 16 veredictos de H33, F5.3 condicionado v2, la admisión por proposiciones,
el pliego anterior, las autorizaciones consumidas y los terminales fallidos.
Las etapas reales siguen pendientes de datos y de nuevas autorizaciones
singulares. [Cierre E3](F53_E3_OPERATIONAL_CLOSURE.md) ·
[Consolidación](CT2L_INDEPENDENT_QUALIFICATION.md#comparador-de-historial-y-preparación-de-calificaciones).

## Sellos de preparación

| Alcance | Estado y requisito para emitir el SHA-256 ejecutable | SHA-256 de preparación |
|---|---|---|
| Selector F5.3 | Puerto preparado y comprobado offline. Falta un testimonio autorizado con decisión semántica material y referencia independiente. | `a2f0c23f3c8890602221612a1c36807187651db156b8951de27cdd3326dd1627` |
| VLM postdiálogo | Puerto conjunto y gate contrastados en los dos montajes. Falta un handoff postdiálogo elegible y una selección de fotos autorizada. | `aa0f9b6452a0af9413902fbdb86dc5f00ecff2bec581b7df5bf0430caf5e4e83` |
| Admisión Qwen y DialogueVPR | Protocolo ciego y puntuación posterior preparados. Faltan diálogos inéditos autorizados y referencias en custodia. | `9f1eac7af1baa0b7df6276d6357eb39b4598df9669c556f9fa9e7a96088a446a` |

Los tres sellos identifican preparación offline con `execution_ready=false`.
Cada alcance ejecutable tendrá sus propias entradas, huella y autorización.
[Comprobación SHA-256](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/SHA256SUMS) ·
[F5.3](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/f53-preparation.json) ·
[VLM](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/vlm-preparation.json) ·
[Prueba ciega](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/blind-trajectory-preparation.json).

## Selector F5.3 en GB10

El reconocedor v2 compila el menú a partir de los tramos literales del
testimonio. La selección exige cobertura de las cláusulas materiales,
referentes y opciones que produzcan extracciones distintas. La referencia
independiente identifica qué opción respalda cada cita y explica por qué las
demás lecturas pierden apoyo. Una relación, una negación o una incertidumbre
sin resolver conserva el veto global y cero decisiones OSM. Las cláusulas
resueltas por el código pasan por la ruta determinista. Los casos con
obligaciones sin alternativas quedan bloqueados antes de planificar Qwen.

Se comprobaron los handoffs de desarrollo localizados, incluidos H26,
H33 y los dos cierres postdiálogo documentados. E3 ampliado es determinista.
Los demás testimonios inspeccionados carecen de menú positivo completo o
mantienen obligaciones sin resolver. El testigo archivado «Hay un jardín y un
parque. Estoy allí.» admite competidores indistinguibles y sirve para abstención.
El control sintético nuevo comprueba la ejecución del contrato con ambas
negaciones, la incertidumbre, las citas y la correferencia. La selección manual
de un ID en ese control acredita el validador común y el veto, con
`qualification_input=false` en su recibo. [Auditoría del selector](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/f53-preparation.json) ·
[Controles históricos](F53_E3_REFINEMENT_CLOSURE.md#auditoría-de-los-doce-bloqueos-y-el-rechazo-común).

La comprobación offline usó el tokenizer original, LMFE 0.11.3 y el
intérprete independiente con CUDA oculta. La entrada de control ocupó
217 tokens. La elección y la abstención ocuparon 9 tokens incluida EOS.
El máximo de 25 dejó 242 posiciones KV estáticas, dentro de las 2.139
admitidas. Se comprobaron la máscara causal de prefill, la posición y
máscara de continuación, EOS prematuro, claves ajenas, omisiones, valores
fuera de catálogo y claves duplicadas. El puerto verifica identidad del
checkpoint, orígenes instalados, SHA-256 y una única generación en
`gb10_ats_static`, BF16 y SDPA, con 480 s, cgroup de 32 GiB,
StageLease, MemoryGuard, vigilancia DQ56 y liberación al cierre.
El ensayo de guardas rechazó autorización incorrecta, CUDA ajena y
cgroup retenido con fixtures o recibos archivados. El preflight vivo y el
postflight efectivo pertenecen al lanzamiento futuro.
[Prueba de tokenizer y KV](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/f53-selector-verified.json) ·
[Puerto supervisado](../scripts/qualify_f53_selector_supervised.py).

### Preparar el alcance ejecutable F5.3

1. Recibir un testimonio literal de desarrollo o calibración con permiso
   documentado y comprobar su procedencia fuera de los conjuntos reservados.
2. Congelar el testimonio y la anotación independiente. El archivo del
   caso contiene `case_id`, `partition`, `description`, `questions`,
   `answers` y `provenance`. La revisión apunta a ese SHA-256.
3. Ejecutar `prepare` del puerto con `--case`, `--consent` y
   `--reference` desde el intérprete local de la API con CUDA oculta,
   `HF_HUB_OFFLINE=1` y `TRANSFORMERS_OFFLINE=1`. El permiso fija
   `case_sha256`, `allowed_for_selector_qualification` y
   `authorization_reference`. La revisión fija `case_sha256`,
   `independent`, `reviewer_reference`, `rationale` y `choices`.
   El puerto vuelve a validar el caso y genera `scope.json` en un
   directorio privado nuevo. El plan de worker solo lleva testimonio,
   menú y parámetros, con la huella de referencia fuera de la entrada.
4. Revisar el SHA-256 ejecutable y solicitar el permiso del titular para
   un lanzamiento supervisado. La autorización se consume de forma
   exclusiva. El cierre registra veto, fallo o terminal de generación
   con postflight y StageLease. Una reconciliación recupera el estado
   desde los recibos del intento.
5. Contrastar el terminal, el resultado de referencia, todas las cláusulas
   y la validación común después del cierre. Una discrepancia o
   abstención conserva su recibo y deja pendiente la calificación.

## Qwen3-VL-8B después de DialogueVPR

Se cotejaron los **167 activos por montaje** tras normalizar las rutas
privadas. Los planes históricos mantienen el checkpoint original, el
intérprete independiente candidato, cuatro vistas y el gate conservador.
H33 aporta 16 veredictos históricos obtenidos con DialogueVPR desactivado.
El E3 ampliado conserva Top-50 y cero claims, con
`no_admitted_visual_claim` y cero inferencias de VLM. El cierre histórico
de 253 candidatos del 26 de noviembre conserva tres turnos y Top-50.
La aplicación de la política visual vigente también obtiene cero claims.
El cierre anterior con reserva Top-20 documenta otro alcance. Los
handoffs E0 inspeccionados carecen de diálogo.
[Comparación de planes y handoffs](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/vlm-preparation.json) ·
[Cierre del 26 de noviembre](MVP_DIALOGUEVPR.md#cierre-funcional-e0e3-del-26-de-noviembre-de-2026) ·
[Cierre histórico Top-20](DQ_E3_FUNCTIONAL_CLOSURE.md).

En la primera trayectoria elegible se conserva la descripción inicial,
las preguntas y respuestas, la descripción acumulada y el ranking
exhaustivo CT2L. Antes de ejecutar VLM se inmovilizan los 50 candidatos y
su orden, el resultado OSM o la base con OSM desactivado, las geometrías,
las citas de claims admisibles, el filtro de duplicidades, las fotos
Mapillary locales con procedencia, cobertura, autorización y SHA-256,
y el paquete por vista. Se verifica la correspondencia ordinario/factorial
con el mismo materializador. El gate conserva presupuesto de hasta cuatro
vistas y cuatro claims, reserva N=50, K_output=10, β=0,1, λ=0, Min-Max
sobre Top-50, neutralidad sin foto y fallback exacto. Los cambios de
cobertura se registran por candidato.
[Política visual](PHASE_VLM_VISUAL_RERANKING_PLAN.md) ·
[Materializador conjunto](../backend/atlas_api/dialogue_refinement_native.py#L552).

El scope sucesor fija Python independiente, plataforma GB10, BF16,
SDPA, worker `gb10_ats_joint`, watchdog 480 s, DQ56, StageLease,
MemoryGuard, preflight y postflight. La autorización se solicita
sobre su huella exacta para un lanzamiento. Los veredictos admitidos,
la fusión conservadora, el Top-10 publicado y la liberación acreditan
la etapa. Un gate sin vista admitida o el fallback neutral preservan
el resultado OSM del caso. Cualquier adquisición futura requiere
permiso separado y queda fuera de esta preparación.

## Validación ciega y mínimo conjunto de operaciones

El candidato de Qwen textual conserva las 12/17/22/25 proposiciones de
E0–E3 como evidencia de desarrollo. Se congela `dialogue-proposition-history-v2`
antes de recibir el conjunto de evaluación. Un custodio asigna ID opaco,
verifica el permiso y excluye E0–E3, casos usados en el diseño, H38–H61 y
las 50 descripciones definitivas. Conserva etiquetas semánticas,
proposiciones, unidades retiradas y causa prevista en un archivo aparte.
El estado y la propuesta efectiva por ronda entran en la misma función
`assess` para el montaje ordinario y el factorial. El comando `decide`
recibe exclusivamente los dos estados y propuestas por caso y fija el
recibo de cada decisión. Después `score` coteja el recibo con la referencia.
Los controles incluyen parafraseo, omisión, contradicción, corrección,
referentes, cantidad, negación, incertidumbre y hechos previos. Se
registran falsas admisiones, falsos bloqueos, discrepancias entre
montajes, proposiciones y retiradas incorrectas y cambios de historial.
[Comparador](../src/tfg_phase0/dialogue_proposition_history.py) ·
[Operador ciego](../scripts/check_blind_dialogue_admission.py).

Se propone iniciar con dos escenas y respuestas distintas de desarrollo.
La primera trayectoria que cierre con una afirmación visual elegible
y fotos autorizadas permite reutilizar su handoff para VLM, después de
sellarlo. Si aparece una decisión material de F5.3, el mismo testimonio
puede servir para preparar su alcance textual con referencia independiente.
Un caso que cierre por la ruta determinista acredita admisión, OSM y
publicación para ese testimonio. La segunda escena aporta variación real
para Qwen y DQ-Pilot, con su candidato Q1 v2, Q2 v4, Q3 v5, paneles
Mapillary e historial compacto. DQ-Pilot genera todas las preguntas.
La revisión de primera respuesta y de cobertura mide novedad, respaldo en
panel, redundancia, fidelidad literal y el motivo de parada por turno.

Cada turno que avance produce un checkpoint admitido, aprovechable
para acreditar CT2L independiente, el orden del Top-50, el Top-10 y la
liberación antes de la etapa siguiente. Los cinco modelos conservan
GB10 secuencial bajo StageLease. F5.3 determinista, la geometría OSM y
el agrupamiento conservan CPU. Se reutilizan checkpoints equivalentes
cuando coinciden las entradas, política y huellas. Los alcances y
terminales de Qwen, CT2L, DQ-Pilot, F5.3 y VLM conservan sus identidades.
El número de operaciones depende de las rondas justificadas y de la
admisibilidad real de cada opción. El arranque de esta propuesta
requiere escenas y respuestas autorizadas. El registro local conserva
cero expedientes admitidos de calibración y cero de las siete referencias
históricas evaluadas para el montaje ampliado.
[Recepción de calibración](PHASE5_GEOGRAPHIC_EVALUATION.md#recepción-de-evidencias-y-estado-de-calibración-tras-la-consulta-cuda).

## Inventario de latencias

| Componente | Evidencia medida admitida y alcance |
|---|---|
| Qwen textual | E0–E3 de desarrollo en GPU. La pared API fue 55,097 / 51,453 / 48,947 / 39,969 s. El inventario liga carga y generación por etapa a los recibos. |
| CrossText2Loc | Cotejo FP32 con permiso TF32 de cuBLAS y puntuaciones exactas. Codificación CUDA 283,444 ms, carga 2,370 s, preflight 8,111 s, postflight 8,109 s y 28,072 s entre sus primeras y últimas muestras. Persistencia 12,835 ms y publicación atómica 0,045 ms. Son intervalos parciales e inclusivos. |
| DQ-Pilot | Q1 v2, Q2 v4 y Q3 v5 en GB10. Generación 52,317 / 13,516 / 16,407 s. Pared API 94,025 / 52,151 / 55,543 s. |
| F5.3 determinista | E3 admitido, reconocimiento y admisión común alrededor de 9,83 ms, sin generación. La ventana supervisada, publicación y cotejo final de servicios sumaron 24,643 s de pared. |
| F5.3 híbrido | Pendiente medir el selector con una operación admitida y su carga, generación, supervisión y pared. |
| OSM | H33 tiene 6,137 s de geometría activa. E3 es un control neutro. |
| VLM | H33 histórico en una ventana sin diálogo, 100,500 s de worker conjunto y 115,783 s de etapa. Pendiente el tiempo del puerto independiente con handoff postdiálogo. |
| Respuestas del observador | 3,60 s por respuesta es una referencia provisional. Registrar espera, trabajo y resultado contra cuota con escenas nuevas. |
| Reutilización factorial | Registrar por etapa huella, elegibilidad, hit, coste de publicación y pared evitada. Las proyecciones actuales son escenarios. |

La vista de buffer CT2L reprodujo el SHA-256 de la matriz existente
de 1.671 × 768 FP32 y evita materializar una copia de **5.133.312 bytes**.
La operación necesaria siguiente puede medir ambos métodos sobre la
misma matriz, comprobar la igualdad de huellas y registrar fase y
pared. La medición se añade sin una codificación adicional.
La configuración conserva búsqueda exhaustiva, embeddings existentes,
checkpoint original y CPU en reserva. Una eventual distribución
mixta exige equivalencia, estabilidad y ahorro acumulado comprobado,
con las guardas vigentes.

Se conservan **64,29 h sin reutilización** y **24,90 h con reutilización
ideal**. La actualización de las ocho variantes y las 400 filas exige
muestras representativas de las dos rutas F5.3, VLM elegible, respuestas
y reutilización efectiva. El inventario incorpora solo tiempos
funcionales admitidos y escenarios identificados.
[Inventario sellado](../.runtime/mvp-general-development/real-qualifications-preparation-20261201/latency-inventory.json) ·
[Estudio del buffer](../.runtime/mvp-general-development/model-consolidation-20261201/ct2l-offline-io.json).

## Verificación y custodia

Se verificó la huella de los paquetes nuevos, los checksums del expediente
de consolidación, la comprobación por 167 activos visuales en cada montaje,
la capacidad KV en CPU y el veto ante falta de autorización. Pasaron 93
regresiones localizadas y el control sintético de evaluación ciega en dos
fases. La preparación registró cero cargas de modelo, inferencias y
descargas. El alcance del trabajo es local y no requiere ninguna acción
sobre el servicio de 8080, los modelos, la campaña o la memoria.
