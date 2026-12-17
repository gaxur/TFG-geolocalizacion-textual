# Cierre técnico de F4

## Resultado histórico de F4.6

F4 queda técnicamente cerrada para integración en el MVP mediante la interfaz
residente descrita en [CROSSTEXT2LOC.md](CT2L/README.md#docs-crosstext2loc-interfaz-residente-f46).

Se verificó en NVIDIA GB10:

- una única carga del checkpoint;
- dos galerías residentes, 25 m y 50 m;
- una sola codificación textual para una petición multigalería;
- Top-10 con IDs, WGS84 y similitud coseno;
- igualdad exacta con los rankings F4.4 existentes;
- repetición determinista de candidatos y scores;
- consulta inglesa y española;
- rechazo de consultas tras `close()`;
- memoria CUDA real después de carga y consulta.

El smoke local está en `results/generated/f4/f46-smoke-final.json`, fuera de Git.

## Frontera con el MVP y F5

El primer backend consumía `CrossText2LocRetriever` y reutilizaba el
modelo ni el ranking. MVP.1 añadió FastAPI, MVP.2 conectó Leaflet y MVP.3 cerró
el despliegue mediante `compose.mvp.yaml`; véase
[MVP.md](../../docs/MVP.md). Estas capas permanecen fuera del
alcance científico del cierre histórico. La integración posterior se describe
en los apartados siguientes.

El cierre es técnico, no empírico: no demuestra precisión de geolocalización en
Madrid. Permanecen abiertas D007, D013, D016, D024, D029 y D030.

## Integración vigente en la galería ampliada

```mermaid
flowchart TD
    A[Descripción literal] --> B[Qwen3-8B textual produce E0]
    B --> C[CT2L puntúa los 1671 candidatos]
    C --> D{DialogueVPR activo y quedan turnos}
    D -->|Sí| E[Panel Mapillary Top-10 y pregunta DQ-Pilot]
    E --> F[Validación local y respuesta del observador]
    F --> G[Qwen actualiza la descripción]
    G --> C
    D -->|Cierre válido| H[Último ranking válido y reserva Top-50]
    H --> I{OSM activo}
    I -->|Sí| J[F5.3 y evidencia literal]
    J --> K[Verificación OSM y reranking Top-50]
    I -->|No| L{VLM activo}
    K --> L
    L -->|Sí| M[Selección Mapillary, gate y claims]
    M --> N[Reranking visual Top-50]
    N --> O[Top-10 final y API SSE]
    L -->|No| O
```

Qwen textual y CT2L son obligatorios. Con diálogo desactivado se refina
E0. Con diálogo activo se refina la última ronda válida admitida, hasta
E3. Se admite finalizar voluntariamente. Una pregunta rechazada en
validación dirigida puede terminar la sesión con el último ranking público
y sin completar el refinamiento. Cada E admitida tiene su coseno nativo
y Top-50. La galería completa se vuelve a puntuar tras cada actualización
textual admitida y la composición posterior reordena los mismos 50
candidatos de la **última** reserva, con corte de presentación en diez.
El panel de preguntas usa los diez mejores de la ronda en curso.
[Sesiones](../../backend/atlas_api/dialogue_sessions.py) ·
[Handoff expandido](../../backend/atlas_api/dialogue_handoff.py) ·
[Activos de Fase 3](../03_catalogo/Asociaciones/README.md#consumidores-de-centro-y-retiro).

En `project_expanded_refinement`, el handoff conserva la descripción
literal, las preguntas y respuestas, la transcripción, el texto
cartográfico de Qwen, el estado de bloques, los rankings inicial y final
de CT2L y su linaje. CT2L lee el texto cartográfico. F5.3 extrae de E0
literal y de las respuestas de la última ronda válida. VLM compila sus
claims de esos mismos literales. Ambos refinamientos reciben los
rankings a través de sus adaptadores. El verificador OSM y el
reranker visual producen puntuaciones nuevas sin reescribir los cosenos.

| Variante | CT2L y diálogo | OSM | VLM | Top-10 |
|---|---|---|---|---|
| V01 | E0 → reserva E0 | Desactivado | Desactivado | CT2L E0 |
| V02 | E0 → reserva E0 | Literal E0, F5.3 y CT2L E0 → ranking OSM | Desactivado | OSM, o CT2L E0 si el ajuste es neutro |
| V03 | E0 → reserva E0 | Desactivado | Literal E0 y fotos del Top-10 CT2L, puntúa Top-50 E0 | VLM, con conservación del orden si el ajuste es uniforme |
| V04 | E0 → reserva E0 | Literal E0, F5.3 y CT2L E0 → ranking OSM | Literal E0, fotos del Top-10 CT2L y ranking/puntuación OSM → ranking visual | Compuesto OSM + VLM |
| V05 | E0 y diálogo → última reserva CT2L | Desactivado | Desactivado | Último CT2L |
| V06 | E0 y diálogo → última reserva CT2L | Original y respuestas, F5.3 y último CT2L → ranking OSM | Desactivado | OSM, o último CT2L si el ajuste es neutro |
| V07 | E0 y diálogo → última reserva CT2L | Desactivado | Original y respuestas, fotos del último Top-10 CT2L → ranking visual Top-50 | VLM o último CT2L |
| V08 | E0 y diálogo → última reserva CT2L | Original y respuestas, F5.3 y último CT2L → ranking OSM | Original y respuestas, fotos del último Top-10 CT2L y resultado OSM → ranking visual | Compuesto OSM + VLM |

El frontend ordinario valida y publica mediante el runtime local.
El usuario responde y puede terminar la sesión. El adaptador factorial
usa el mismo contrato de preguntas y respuestas y la misma admisión local.
Su observador recibe el expediente de testigo con acceso aislado y
carece de acceso al ranking, fotos candidatas y GT del pipeline. La
revisión dirigida de Codex pertenece a la calificación de desarrollo.
La prueba del adaptador acredita equivalencia operativa offline. La
equivalencia de configuración sellada de la campaña, la custodia aislada
y la congelación siguen pendientes. El ensayo del veto literal se ejecutó
en un runtime privado y queda fuera de los perfiles ordinario y factorial
vigentes. [Modo ordinario y factorial](DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-22-modos-de-ejecución-y-validación) ·
[Adaptador](../../backend/atlas_api/factorial_adapter.py) ·
[Prueba](../../tests/test_factorial_runtime_adapter.py) ·
[Protocolo de evaluación](../05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

### F5.3 y admisión de evidencia

F5.3 ejecuta el mismo checkpoint original **Qwen3-8B** de Qwen textual.
La etapa textual produce inglés cartográfico para recuperación. El
worker F5.3 tiene otro objetivo, prompt, presupuesto y estado KV.
`ExpansionRefinement.osm` usa `prepare_extraction` con
`f53-compact-spatial-v3` y un JSON Schema compacto. El texto exacto
incluye original y respuestas, separados mediante intervalos por turno.
Las preguntas, la traducción, los candidatos y el GT quedan fuera del
texto de extracción.

| Clave del JSON | Contenido |
|---|---|
| `e` | Entidades numeradas desde 1 con tipo `t`, cita `q`, nombre literal opcional `n` y atributos cartográficos `a` de clave y valor. Tipos `street`, `road`, `intersection`, `square`, `park`, `building`, `church`, `station`, `bridge`, `river`, `monument`, `other`, `unknown`. |
| `r` | Predicado `p`, sujeto `s`, objetos `o`, cita y marco opcional `f`. El índice 0 indica observador. Incluye proximidad, contención, intersección, `between`, cuatro cardinales, cuatro direcciones egocéntricas y `unknown`. |
| `n` | Negación explícita de entidad, relación o atributo, con referencia y cita. |
| `o` | Orientación cardinal o rumbo explícito del observador, con cita. |
| `a` | Ambigüedad, tipo incierto, relación incompleta o información insuficiente. |

La gramática restringe los tokens admisibles mediante
`prefix_allowed_tokens_fn` y el decodificador local del plan basado
en LM Format Enforcer. El
supervisor liga el prompt y el esquema por huella y coteja EOS, formato,
claves únicas, vocabulario y referencias. `expand_compact_output`
restituye IDs y campos derivados y el contrato literal resuelve spans
únicos. `finalize_hybrid_extraction` y `prepare_reviewed_f53` comprueban
citas exactas, referentes del mismo turno, cue textual de la relación,
negación, incertidumbre, correcciones y duplicación por firma del
predicado. Un JSON conforme puede contener un hallazgo sin admisión
semántica. Los claims requieren anclaje y los parámetros que demanda su
predicado. En la ruta ordinaria se conservan de forma independiente
las contenciones observacionales literales admitidas por reglas, incluso
si el JSON del modelo es inválido. Una salida inválida, ambigua, sin
citas, de mera visibilidad, con propiedades no cartográficas o con
correferencia indeterminada no proporciona un ajuste. Si ninguna fuente
conserva evidencia admisible, la reserva se mantiene exacta.

Las referencias al antiguo árbol `maplibre-pgx` de esta sección se pueden recuperar desde la revisión `fe1946508cdaff3ef56a3461b5255226d98dc46d`. Sus nueve ficheros coinciden por SHA-256 con los del árbol citado. Usar `git show fe194650:ruta` desde la raíz con la ruta del enlace sin el prefijo `../../`. Los enlaces locales llevan a las versiones del proyecto actual, siete de ellas modificadas desde ese corte. Correspondencia de huellas (evidencia local).

[Puerto F5.3](../../backend/atlas_api/dialogue_refinement_native.py) ·
[Extracción y evidencias literales](Refinamiento/Extractor_Evidencias/README.md#04-integracion-ia-phase5_geographic_extraction) ·
[Formato compacto y lógica híbrida](../../src/tfg_phase0/compact_osm_extraction.py) ·
[Admisión y deduplicación](../../src/tfg_phase0/hybrid_osm_extraction.py).

El perfil ordinario predeterminado es CPU BF16 restringido. El perfil
seleccionable CUDA `gb10_ats_static` usa BF16, SDPA y caché KV estática
local sin compilación. Se mide con el tokenizer original
`entrada efectiva + máximo de salida ≤ 2.139`, con máximo de salida
de hasta 768 y dentro del contexto del checkpoint. Capacidad y SHA-256
de IDs se sellan y verifican en el worker. El caso calificado tiene
1.371 posiciones de entrada y 768 de salida permitida. La memoria K/V
teórica es $2 × 36 × 8 × 128 × 2.139 × 2$ bytes, unos 150 MiB, más
el espacio de trabajo real. E2 archivado ocupó 1.593 posiciones y
dejaría 546 de salida. E3 necesita su propio cálculo y comprobación de
calificación. Una entrada fuera del perfil admitido se asigna a CPU
al preparar su operación.

| Configuración acreditada | Generación | Alcance del recibo |
|---|---:|---|
| CPU restringido | 204,02 s | Referencia emparejada |
| CUDA experimental | 22,92 s | Generación terminada, terminal detenido al cierre |
| CUDA KV estática | 25,07 s | Worker y liberación conformes |
| CUDA en puerto ordinario | 25,30 s | 76,16 s de pared de la etapa con OSM |
| CUDA con Python independiente | 25,08 s | Worker conforme. OSM completado por replay del resultado sellado |

El worker independiente se calificó con NumPy 2.3.5. La geometría
exige NumPy 2.5.4, Shapely 2.1.2 y GEOS 3.13.1. Un primer supervisor
heredó NumPy 2.3.5 y se detuvo al entrar en OSM tras la liberación CUDA.
La preparación vigente comprueba el supervisor geoespacial en
`.venv-geo` y ejecuta el worker en su entorno sellado independiente.
Los 68,56 s reconstruidos hasta el terminal del worker independiente
y los 5,00 s del replay geométrico son medidas distintas. Su pared
integrada continua sigue por medir. CPU/CUDA coincidieron en la
admisión, las 50 puntuaciones y los rankings en ese expediente.
[Recibos CPU/CUDA y entorno independiente](../../docs/TFG_TRABAJO_INDEPENDIENTE.md#f53-en-gb10) ·
[Worker y capacidad](../../scripts/qwen_gb10_ats_text.py) ·
[Recuperación sin inferencia](../05_experimentos/Extractor_Evidencias/scripts/recover_f53_independent_qualification.py).

### Verificación y puntuación OSM

`OSMGeometryVerifier` reconstruye el índice STRtree en EPSG:25830
sobre las geometrías asociables de F3. Puntos, líneas, polígonos y
multipolígonos válidos se proyectan desde WGS84. El índice busca por
`dwithin` y filtra por nombre normalizado, etiquetas o ID OSM
`node/`, `way/`, `relation/`. Los IDs ligados permiten identificar el
objeto exacto. Los selectores de clase pueden encontrar varios objetos.
Las geometrías incompletas, ausentes, ambiguas y las relaciones no
resueltas quedan indeterminadas. Una etiqueta ausente queda neutral.
El centro de F1 se registra como referencia y se conserva la distancia
mínima a la **geometría**, independiente de la distancia de centro a centro.
[Código geométrico](../../src/tfg_phase0/osm_geometry_verifier.py) ·
[Fuentes y normalización](../03_catalogo/Asociaciones/README.md#consumidores-de-centro-y-retiro).

| Restricción | Predicado implementado y alcance |
|---|---|
| Existencia y atributos | Se resuelve el selector en el contexto. Una afirmación puede confirmar una etiqueta exacta sobre un ID ligado. Una mención aislada aporta cero a la política ordinaria. |
| Contención del observador | `cell.relate_pattern(target, "T********")` prueba intersección de interiores. `target.contains(center)` es un diagnóstico. Una celda puede ser compatible aunque su centro quede fuera. |
| Intersección y contención entre objetos | `intersects` y `covers` sobre geometrías completas disponibles. `outside` usa disyunción para objetos o la existencia de una parte de celda no cubierta. |
| Proximidad y bandas métricas | Para celda $C$ y geometría $G$, $d_{\min} = \min_{x \in C,y \in G}\lVert x-y\rVert$. Si excede el máximo, la restricción falla para el objeto ligado. El centro o un vértice pueden certificar el extremo inferior de la banda por continuidad. Una cota superior conservadora puede excluirlo. Cuando las muestras no resuelven la banda, queda indeterminada. `near` y `next_to` requieren límite inferior cero y umbral explícito o procedente de política calificada. |
| Orientaciones, entre y posición conjunta | El motor contempla direcciones cardinales sobre ejes de la proyección y `between` con objetivos ligados y tolerancia. La búsqueda de un testigo conjunto usa regiones y muestras acotadas con estado indeterminado cuando procede. Izquierda, derecha, delante y detrás del testigo requieren un marco verificable. La política ordinaria no puntúa estas relaciones. |
| Cruce y conexiones entre calles | Una intersección geométrica puede incluir vías a distinto nivel. `connected_to` comprueba nodo OSM compartido y compatibilidad de nivel en vías ligadas. `streets_into` cuenta nombres distintos con extremos que terminan en un nodo del perímetro de la plaza. Predicados implementados para desarrollo, fuera del vocabulario nativo de F5.3 y de la ponderación ordinaria. |
| Distribución | `surrounded` compara cobertura angular y hueco angular máximo de huellas distintas en torno a un ancla puntual con radio explícito. Requiere parámetros fijados y queda fuera de la ponderación ordinaria. |

El verificador registra `supported` ante un testigo geométrico;
`contradicted` ante incompatibilidad demostrada de geometrías
ligadas; y `unverifiable` ante incertidumbre, falta de geometría o
selector abierto sin testigo. Los estados conservan limitaciones,
objetos, tags y distancias. La extracción puede detectar más clases que
las usadas en el scoring. La política activa
`osm-positive-provisional` puntúa únicamente `inside` elegible con
peso 1, beta 0,10, cobertura mínima 0,50 y peso conjunto ausente.

En `score_verification`, $c_i$ es el coseno del último CT2L y
$m_i=(c_i-\min c)/(\max c-\min c)$ sobre Top-50. Si los
cosenos son iguales, $m_i=0{,}5$. La masa de una evidencia $j$ es
$w_j$ por relevancia, especificidad, fiabilidad de extracción y OSM
y capacidad discriminativa. En el perfil ordinario todos esos factores
valen 1 para los claims ponderados. El denominador $D$ suma la mayor
masa de cada grupo de predicado o grupo explícito, común a toda la
reserva. Cada grupo elige una contribución determinada de mayor valor
absoluto y masa. Un conflicto de signos en el mismo grupo queda
neutral. Sea $a_{ig}$ ese valor para el candidato $i$. En positivo
es $w_j$ para soporte y 0 para contradicción o ausencia. El modo
firmado seleccionable admite $-w_j$ por la fuerza de contradicción
configurada. El motor permite decaimiento lineal de soporte por
exceso respecto a la distancia preferida, inactivo en la política actual.

La cobertura $h_i$ es la suma de las masas máximas determinadas
por grupo, dividida por $D$ y acotada a 1. Se reporta
$O_i=\sum_g a_{ig}/D$ si $D>0$. La puntuación de orden es
$S_i=m_i+0{,}10·O_i$ cuando la cobertura alcanza 0,50, y $m_i$
en caso contrario. Si $D=0$, el valor OSM se presenta ausente y el
ajuste es cero. Se ordena establemente de mayor a menor, con desempate
por posición de entrada. Si el ajuste es cero o uniforme, se conserva
el orden de entrada exacto. Los candidatos ausentes o indeterminados
pueden bajar de posición relativa por las promociones de otros. La
puntuación no tiene calibración probabilística.
[Implementación de puntuación](../../src/tfg_phase0/osm_candidate_scoring.py) ·
[Pruebas del verificador](Refinamiento/Verificador_OSM/tests/test_osm_geometry_verifier.py) ·
[Política activa](../../backend/atlas_api/dialogue_refinement.py).

### Evidencia y reranking visual

Qwen3-VL-8B-Instruct evalúa **una fotografía y un claim por veredicto**.
`visual_claims` construye afirmaciones determinísticas mediante
`compile_atomic_claims_v2` a partir del original y respuestas
literales. Admite presencia y texto visible, conserva spans y elimina
duplicados por tipo y texto. El compilador general tiene atributos
y relaciones de orientación. El adaptador ordinario limita el alcance
por falta de verificación fiable de esos casos. Su filtro conservador
devuelve cero claims si encuentra negación o incertidumbre en alguna
observación, incluso cuando otra parte del texto contiene datos
afirmativos. La descripción inglesa acumulada y las puntuaciones
anteriores se usan en la aplicación y su handoff. El modelo visual
recibe la foto y el contenido de la tarea, sin coordenadas, puntuaciones
ni una descripción completa para juzgar de una vez.

El gate usa `quality_prompt` y JSON Schema con `decision` y
`reason_codes`. Evalúa nitidez, exposición, oclusión de lente y
observabilidad técnica de la foto. Solo `ACCEPT/USABLE_SCENE` habilita
claims. `REVIEW` por calidad ambigua o parcial se trata como no
admitido. `REJECT` requiere motivo técnico severo. Una escena genérica
puede pasar. El gate evalúa la foto antes de comprobar un objeto.
Cada vista evaluada consume un hueco de su presupuesto. El flujo
ordinario no repone automáticamente una vista tras el gate. Esta
función visual sigue activa en los perfiles VLM y es independiente del
cierre de preguntas de DialogueVPR.
[Selección y ejecución](../../backend/atlas_api/dialogue_refinement.py) ·
[Gate y esquema](../../src/tfg_phase0/visual_quality_gate.py) ·
[Contratos de fotografía](../03_catalogo/Asociaciones/README.md#consumidores-de-centro-y-retiro).

`compact_atomic_verification_prompt` pide evidencia visual específica
para `supported`, incompatibilidad visible para `contradicted`, y
`unverifiable` para oclusión, encuadre parcial, duda o texto ilegible.
La salida contiene veredicto, frase observada, `ocr_text` y
limitaciones. OCR es lectura condicionada por el claim con el mismo
Qwen3-VL. El analizador compara el literal legible normalizado para
admitir soporte y exige texto explícito cuando corresponde. Una
inferencia fallida queda neutral, igual que una evidencia no verificable.
[Prompt y parser de claims](../../src/tfg_phase0/visual_reranking.py) ·
[Runner V4](../../scripts/run_visual_fixture_v4.py).

`prepare_visual_refinement` suprime un claim marcado como ya puntuado
y los que coinciden con evidencia OSM efectivamente aplicada, por
literal normalizado o por inclusión del span de presencia en el mismo
turno. Con fallback OSM se conserva la evidencia visual disponible.
Una evidencia complementaria se agrega y una coincidencia suprimida
aporta cero al VLM, incluso cuando los modelos podrían discrepar.
No hay resolución semántica general de paráfrasis ni un árbitro
OSM–VLM. El solapamiento implementado pasó pruebas de contrato y H33
registró la supresión de «plaza». Su cobertura y efecto sobre la
precisión quedan por calibrar.
[Plan, supresión y fusión](../../src/tfg_phase0/dialogue_visual_refinement.py) ·
[Prueba](Refinamiento/VLM/tests/test_dialogue_visual_refinement.py).

**Fórmula vigente.** El perfil histórico `original_beta_0.1` se
implementa en el adaptador mediante `beta_visual=0.1` y penalización
efectiva $\lambda=0$. Para cada claim se agrupan veredictos válidos
por secuencia o, si falta secuencia, por imagen. Una secuencia con
apoyo y contradicción queda en conflicto. Si las secuencias
determinadas discrepan, el claim también queda en conflicto.
El peso $v_j$ vale 0,5 para un claim genérico y 1 para uno distintivo.
$V_i=\sum_{j:\mathrm{supported}}v_j/\sum_jv_j$, con denominador 1
si la lista está vacía. La evidencia negativa se registra como
fracción de pesos contradichos y no resta puntuación. La existencia de
fotos sin soporte no aporta señal. La entrada $B_i$ es el combinado
OSM si la etapa OSM se aplica sin fallback, o el Min-Max CT2L sobre la reserva
si OSM está desactivado o en fallback. La puntuación de orden es
$F_i=B_i+0{,}10·V_i$ cuando hay al menos un veredicto válido, y $B_i$
en caso contrario. El orden es estable y se conserva exactamente si
todos los ajustes visuales son iguales. Por ello, sin foto, sin gate
admitido, sin claims o con puntuación uniforme se conserva el orden.
Con cobertura parcial, un candidato sin respaldo conserva su ajuste
cero y puede cambiar de posición relativa.
[Agregación por secuencia](../../src/tfg_phase0/visual_reranking.py) ·
[Fusión exacta](../../src/tfg_phase0/dialogue_visual_refinement.py).

**Presupuesto y dispositivo.** Consultado el 1 de diciembre de 2026,
`/api/v1/dialogue/settings` en 8080 anunciaba Qwen textual CPU,
CT2L CUDA FP32, DQ-Pilot CPU BF16/SDPA y VLM CPU con una vista máxima.
F5.3 usa CPU por defecto. El servicio conserva perfiles seleccionables
CUDA. Los expedientes autorizados pueden fijar otro perfil. En el
adaptador ampliado se buscan fotos para hasta diez celdas del **Top-10
CT2L**, se devuelve como máximo una por celda, y hay hasta diez páginas
locales y doce peticiones de miniatura. Los gates se aplican hasta el
límite de vistas configurado, de 1 a 10 en el código. Con cuatro claims
como máximo por consulta, el presupuesto de generaciones es $T + A·J$,
donde $T$ es la cantidad de gates, $A$ los `ACCEPT` y $J$ los
claims ejecutables. En 8080 implica como máximo un gate y cuatro
veredictos. H33 fijó cuatro vistas y realizó cuatro gates y 16
veredictos. Las cuatro vistas son un presupuesto calificado de
desarrollo. Un piloto archivado tomó vistas de tramos de los 50 y
demostró una promoción de 11 a 10 en reproducción. La adquisición
ordinaria actual no entrega señal visual directa a candidatos que
quedaron fuera del Top-10 CT2L. Para promoverlos por respaldo visual
haría falta una vista admitida para ellos, como en la prueba por tramos.
OSM sí puede promoverlos en la ruta actual. El presupuesto de campaña
queda por calibrar. [Configuración del servicio](../../backend/atlas_api/main.py) ·
[Prueba H33](../../docs/EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080) ·
[Prueba por tramos](../../docs/EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

En CUDA conjunto, el worker verifica y mapea pesos BF16 por ATS,
confirma NVIDIA GB10 y SDPA, prepara una foto y codifica visión una vez
por contexto visual. Gate y claims mantienen prompts y prefill textual
propios. Los claims reutilizan preprocesado y features del encoder de
la foto. El worker multivista conserva pesos dentro de la operación,
procesa las vistas secuencialmente y separa cachés por vista. La caché
de JPEG persiste con huellas. Los features permanecen en la operación.
DQ56, cgroup, MemoryGuard y StageLease acreditan el fin del trabajo y la
liberación. El dispositivo efectivo se obtiene de las trazas, terminales
y recibos de cada operación.

| Medición archivada | CPU | CUDA GB10 |
|---|---:|---:|
| Generación del gate en su par | 186,96 s | 6,75 s |
| Una vista, gate y dos claims, ventana supervisada en worker conjunto | 644,95 s | 46,49 s |
| Misma vista y tareas con workers CPU separados | 696,79 s | — |
| Cuatro vistas admitidas, cuatro gates y ocho claims, ventana supervisada | — | 78,79 s |
| H33, adquisición y VLM de cuatro vistas con 16 veredictos, pared | — | 115,783 s |

[Worker conjunto](../../scripts/qwen_vl_gb10_ats_joint.py) ·
[Reutilización del encoder](../../src/tfg_phase0/qwen_visual_feature_cache.py) ·
[Mediciones comparables y cierre](../../docs/EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

| Operación archivada | Perfil solicitado | Dispositivo comprobado |
|---|---|---|
| Qwen textual E2 `ee8099e7…` | `gb10_ats`, BF16/SDPA | NVIDIA GB10 efectiva en traza CUDA (evidencia local) |
| CT2L E2 `4eadc07f…` | `direct_mmap_text`, CUDA FP32 | Ranking exhaustivo y memoria CUDA observada (evidencia local) |
| DQ-Pilot Q3 `1b79e96a…` | `gb10_ats_sequential`, nueve vistas, BF16/SDPA | NVIDIA GB10 efectiva en traza de fases (evidencia local) |
| F5.3 en H33 `c1c5d295…` | CPU restringido | CPU BF16 en recibo del worker (evidencia local) |
| F5.3 independiente `7cbbeafb…` | `gb10_ats_static`, BF16/SDPA | NVIDIA GB10 efectiva en traza CUDA (evidencia local) |
| Qwen3-VL-8B en H33 `f0f2e580…` | `gb10_ats_joint`, cuatro vistas, BF16/SDPA | NVIDIA GB10 efectiva en traza del worker (evidencia local) |

### Perfiles de 8080, desarrollo y factorial

El 1 de diciembre se cotejaron `GET /api/v1/dialogue/settings`
y las variables efectivas del proceso restaurado tras H33.
El puerto 8080 conserva los valores de la restauración. Qwen textual,
F5.3 y VLM usan CPU. VLM tiene una vista máxima y el modo conjunto
CPU no está seleccionado. DQ-Pilot anuncia CPU en ese proceso,
mientras el puerto de preguntas del catálogo ampliado exige
`gb10_ats_sequential` para lanzar una pregunta. El perfil privado
de Q3 seleccionó CUDA y el recibo acreditó la GB10.

| Componente | Ruta ordinaria observada | Ruta de desarrollo y última evidencia | Entorno y dependencia residual | Antes de congelar |
|---|---|---|---|---|
| Qwen3-8B textual | CPU BF16, `en_cartographic`, entorno del worker histórico | `gb10_ats`, CUDA BF16/SDPA, E3 autorizado | E3 usa el Python propio DQ56 sellado. La ruta CPU histórica conserva su imagen y manifiestos. | Calificar en el perfil común E0 y actualizaciones y fijar revisión e intérprete. |
| CrossText2Loc | CUDA FP32, `direct_mmap_text` | Mismo perfil, 1.671 puntuaciones E3. CLIP con el backend PyTorch del checkpoint, sin selección SDPA del worker Qwen. | Imagen ARM64 de CT2L y dependencias de su lock. Entorno separado de Qwen, con NumPy 1.26.4 de referencia. El puerto conjunto independiente requiere calificación propia. | Preservar el mismo orden y puntuaciones con la galería fija. |
| DQ-Pilot original | CPU BF16/SDPA anunciado. Las preguntas del catálogo ampliado exigen el perfil secuencial CUDA. | `gb10_ats_sequential`, GB10 BF16/SDPA, encoder visual secuencial y generación conjunta. Q3 autorizada con v5. | La Q3 usa Python propio DQ56 sellado. La copia histórica conserva el runtime DQ56 anterior. | Fijar la misma política de pregunta y aprobación local en ambos modos. |
| Qwen3-8B para F5.3 | CPU BF16 con salida restringida, perfil histórico del worker | `gb10_ats_static`, GB10 BF16/SDPA, 2.139 posiciones máximas, validación de JSON. | Supervisor `.venv-geo`; el worker CUDA independiente usa NumPy 2.3.5 y el sello LMFE de su paquete. La alternativa CPU conserva el decodificador e imagen histórica. | Definir admisión de CUDA por capacidad y evidencia de calificación, con CPU restringido para el resto. |
| Qwen3-VL-8B | CPU BF16/SDPA, una vista, gate y claims separados | `gb10_ats_joint` en GB10 BF16/SDPA, probado en H33 con cuatro vistas. | H33 califica la ruta conjunta y su runtime de referencia. El venv propio soporta una configuración candidata, pendiente de acreditar su recorrido visual completo. | Seleccionar CUDA en ambos modos cuando la combinación entorno, worker y presupuesto esté calificada. |
| Geometría OSM | CPU, GEOS/STRtree, `EPSG:25830` | Mismo motor en las operaciones de CUDA F5.3. Atención y BF16 no aplican a geometría. | `.venv-geo`, NumPy 2.5.4, Shapely 2.1.2, GEOS 3.13.1. Sin dependencia de vllm-docker en este motor. | Conservar el enrutamiento regional y congelar la política tras la calibración. |

El venv propio DQ56 usa CPython 3.12, Transformers 5.9.0,
PyTorch 2.11.0 con CUDA 13.0 y el driver del host. Los recibos
de la ejecución, y no las etiquetas del API, acreditan uso de
dispositivo. La eliminación de la dependencia histórica de
`vllm-docker` se verifica por componente y por perfil mediante
orígenes Python y bibliotecas cargadas. El éxito de una etapa
independiente no transfiere su calificación a los demás workers.
Las rutas de contenedor verificadas de Qwen CPU y CT2L fijan
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`
(`crosstext2loc-gb10:f511`). El intérprete histórico DQ56 de
`/tmp/opencode/venvs/dq-pilot-arm64-v1` fue creado a partir del
Python de `vllm-docker/.venv` con paquetes de sistema habilitados.
Los perfiles independientes de Q3 y Qwen E3 usan el venv propio
sellado en el checkout principal. El motor de geometría conserva
su intérprete separado.
[Dependencias y entornos](../../docs/TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo) ·
[Cotejo de orígenes](../../scripts/f53_independent_runtime.py).

H33 fue una ventana de desarrollo con restauración posterior de
8080 a CPU. El worker conjunto CUDA está integrado y se
acreditó con hasta cuatro vistas en ese expediente. En el
presupuesto de cuatro vistas y hasta cuatro claims por consulta,
el máximo es cuatro gates y 16 veredictos de claim, 20
generaciones si todas las vistas y claims pasan. El perfil
ordinario actual tiene techo de un gate, cuatro veredictos y
cinco generaciones. Se conserva el filtro de pose, formato,
caché y duplicación. Cada vista requiere `ACCEPT/USABLE_SCENE`.
Un candidato sin vista admisible conserva un ajuste visual cero.

El runner factorial implementado acepta perfil de VLM y modo
de worker por configuración sellada, fija una vista en
`native_environment` y deja F5.3 en su perfil por defecto.
La campaña definitiva todavía no corre. Para promover la ruta
CUDA a 8080 se debe fijar la raíz de runtime ya calificada,
seleccionar `gb10_ats_joint` con reutilización visual y verificar
la configuración, los recibos y el fallback del candidato de
despliegue. Mantener el límite de una vista hasta que se apruebe
otro presupuesto. La selección que se congele deberá quedar
identificada en frontend y factorial junto con sus fuentes,
presupuesto, gate, OCR, deduplicación, fórmula y rollback.
[Runner factorial](../../scripts/run_factorial_runtime.py) ·
[Configuración conjunta](../../backend/atlas_api/dialogue_refinement_native.py) ·
Restauración de 8080 tras H33 (evidencia local).

### Expediente autorizado H33

H33 fue una validación de desarrollo en 8080, diálogo desactivado.
La descripción literal conservada dice «Me encuentro en una plaza
amplia y pavimentada con losas de piedra clara. A mi izquierda se
levanta un edificio de fachada blanca con balcones y soportales
sostenidos por columnas de piedra. A mi derecha destaca un gran
edificio histórico de ladrillo rojizo con ventanas altas, balcones
y elementos ornamentales de piedra clara. En el extremo derecho
también observo una fachada monumental de piedra gris con
esculturas decorativas y varias banderas junto a su entrada.
Delante de mí, la plaza se abre hacia una calle por la que circulan
vehículos. Al fondo sobresale una torre alta de ladrillo rojizo
con un reloj.»

El JSON de F5.3 pasó estructura y semántica del contrato. Las cinco
relaciones de perspectiva «izquierda», «derecha» en dos oraciones,
«delante» y «al fondo» quedaron `semantic_review_required` y sin
peso. La regla literal admitió `inside` con `place=square`. Se
consultaron áreas `way/7971927` y `way/1057036687`. Las tres celdas
con soporte intersecaron el interior y tenían centro exterior. Su
distancia mínima a la geometría fue 0 m. OSM cambió 29 posiciones
dentro de Top-50, con tres promociones directas.

| Celda | OSM ID | CT2L → OSM | Coseno | Min-Max | OSM | Combinado OSM |
|---|---|---:|---:|---:|---:|---:|
| R0026_C0021 | way/7971927 | 23 → 13 | 0,246870 | 0,202752 | 1 | 0,302752 |
| R0025_C0021 | way/7971927 | 47 → 31 | 0,233207 | 0,016780 | 1 | 0,116780 |
| R0034_C0010 | way/1057036687 | 48 → 32 | 0,232971 | 0,013572 | 1 | 0,113572 |

Mapillary descargó diez JPEG válidos y el presupuesto eligió cuatro.
Los cuatro gates dieron `ACCEPT/USABLE_SCENE`. Se suprimió «plaza»
porque OSM la puntuó. La tabla abrevia las huellas SHA-256. Cada claim
no enumerado como soporte fue `unverifiable`. Los 16 veredictos
incluyeron ocho soportes y ocho indeterminados. H33 carecía de un
claim de texto visible. El par autorizado del worker con el literal
«Salida» dio `unverifiable` en CPU y CUDA y acreditó el recorrido
OCR condicionado.

| Celda | ID Mapillary / SHA-256 abreviado | Pose | Claims con soporte |
|---|---|---|---|
| R0022_C0006 | 1947342109221417 / `1459aa7fe030` | Interior | edificio, calle |
| R0022_C0007 | 160637359315826 / `ee0661575743` | Exterior compatible | edificio, balcones, banderas |
| R0026_C0008 | 1819282898837867 / `be0e1ed771aa` | Exterior compatible | edificio |
| R0026_C0009 | 965208862711563 / `63c171704341` | Interior | edificio, balcones |

El orden del Top-10 de CT2L, OSM y VLM fue el siguiente. VLM modificó
cuatro puntuaciones y conservó las 50 posiciones. Las celdas están
abreviadas por sufijo, con valores redondeados a seis decimales.

| Puesto CT2L / OSM / VLM | Celda | Coseno CT2L | Min-Max y combinado OSM | Visual | Combinado final |
|---:|---|---:|---:|---:|---:|
| 1 | R0022_C0006 | 0,305441 | 1,000000 | 0,4 | 1,040000 |
| 2 | R0022_C0007 | 0,294365 | 0,849234 | 0,8 | 0,929234 |
| 3 | R0027_C0013 | 0,278400 | 0,631935 | 0 | 0,631935 |
| 4 | R0026_C0008 | 0,274936 | 0,584779 | 0,2 | 0,604779 |
| 5 | R0021_C0006 | 0,272178 | 0,547231 | 0 | 0,547231 |
| 6 | R0026_C0009 | 0,268094 | 0,491654 | 0,4 | 0,531654 |
| 7 | R0016_C0006 | 0,267432 | 0,482631 | 0 | 0,482631 |
| 8 | R0025_C0008 | 0,267105 | 0,478186 | 0 | 0,478186 |
| 9 | R0027_C0012 | 0,258861 | 0,365967 | 0 | 0,365967 |
| 10 | R0021_C0007 | 0,257664 | 0,349673 | 0 | 0,349673 |

Expediente H33 íntegro con evidencias y rankings (evidencia local) ·
API, tiempos y postflight (evidencia local) ·
Par OCR archivado (evidencia local).

### Estado científico

El primer verificador aprovechaba asociaciones y etiquetas de D004.
El ranking estructurado exploratorio H26–H37 llegó a 6/12 aciertos
GeoRecall@10 a 50 m frente a 3/12 CT2L, y 7/12 frente a 5/12 a
100 m. Ese perfil también empeoró casos individuales y la mejora
dependió de pocas consultas. El sucesor conservador v5 obtuvo un
acierto nuevo en Top-1 a 50 m, ligado a H36, y mantuvo 3/12 y
5/12 en Top-10. El puerto ampliado actual usa F5.3 compacto,
evidencia literal independiente y la política positiva de contención
descrita arriba.
[OSM estructurado v4](../05_experimentos/Verificador_OSM/README.md#hist-h26-h37-exploratory-v4-structured-osm) ·
[Reranking fiable v5](../05_experimentos/Verificador_OSM/README.md#hist-h26-h37-exploratory-v5-reliable-reranking).

El VLM pasó de comparaciones 2B/8B y verificación atomic de conjuntos
preparados a Qwen3-VL-8B fijo con gate previo, OCR condicionado,
deduplicación con OSM y combinación aditiva sobre la reserva. El
worker CUDA conjunto añadió reutilización de preprocesado, visión
y pesos por consulta.
[Historia visual](../05_experimentos/VLM/README.md#hist-phase-h01-h25-vlm-geographic-evaluation) ·
[Optimización](../../docs/EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

El pipeline ampliado está implementado y la ejecución H33 con
DialogueVPR desactivado acredita su funcionamiento. OSM ha pasado
controles geométricos de las dos regiones y equivalencia CPU/CUDA de
F5.3 en un expediente acotado. VLM ha pasado gates, claims, OCR
condicionado, reutilización en CUDA y validación de API/Chromium. H33
confirma ajustes y promociones internas de OSM, y un Top-10 igual en
las tres etapas. En H11, el mejor candidato tenía error superior a
50 m y cinco vistas no mejoraron GeoRecall frente al Top-10 de
entrada. Las series exploratorias y replays parciales muestran que
hay señal y promociones puntuales. Los siete expedientes cotejados
para la evaluación ampliada tenían 0/7 pares elegibles con ranking
de Centro–Retiro y GT de precisión conocida. Ningún recibo de aquí
acredita una mejora de precisión para la galería activa.

Los pesos, radios, umbrales, techo F5.3, cobertura y presupuesto visual,
equivalencia de validadores de campaña y protocolo de observación
siguen pendientes de congelación o calibración según corresponda.
OSM tiene ausencias de etiquetas, geometrías parciales y relaciones
que dependen de la posición y orientación desconocidas del testigo.
Mapillary tiene cobertura desigual y el VLM depende de pose, visibilidad,
nitidez y fidelidad de cada veredicto. Los fallbacks dan neutralidad en
ausencia de señal. La equivalencia de resultados CPU/CUDA mide
reproducibilidad en su alcance y se registra aparte de las métricas
geográficas. [Evaluación visual H01–H25](../05_experimentos/VLM/README.md#hist-phase-h01-h25-vlm-geographic-evaluation) ·
[Calibración y galería ampliada](../../docs/TFG_COMPLETION_ROADMAP.md#estado-de-calibración-y-condiciones-de-congelación) ·
[Diseño factorial](../05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md).

## Diseño histórico del diálogo y la reserva

### Estado

Esta página conserva el diseño histórico y el ensayo inicial 2B. La
[hoja de ruta vigente](../../docs/TFG_COMPLETION_ROADMAP.md#configuración-definitiva-de-la-reserva-y-orden-de-cierre)
sitúa DialogueVPR antes de OSM y del VLM final con una reserva Top-50
íntegra en ambos verificadores.

### Arquitectura objetivo

```mermaid
flowchart TD
    U[Descripción del usuario] --> L[LLM / representación estructurada]
    L --> C[CrossText2Loc y recuperación geográfica]
    C --> T[Top-10 activo + reserva Top-N]
    T --> M[Fotografías Mapillary]
    M --> V[VLM: evidencias atómicas]
    V --> A[Agregación y reranking]
    A --> F[Descarte reversible y sustitución experimental]
    F --> Q{¿Ambigüedad relevante?}
    Q -->|Sí| D[DialogueBot: pregunta discriminativa]
    D --> U2[Respuesta del usuario]
    U2 --> L
    Q -->|No| O[Ranking final y coordenadas candidatas]
```

El flujo puede iterar, con límites de turnos, presupuesto visual y condiciones
de parada. Diálogo y VLM son opcionales cuando la evidencia inicial sea
suficiente.

### Fase 2: reranking, descarte y sustitución

Funciones diferenciadas:

- **verificación:** decidir claims observables;
- **reranking:** cambiar orden sin alterar el conjunto;
- **filtrado:** ocultar temporalmente según una regla explícita;
- **descarte:** retirar del conjunto activo conservando auditoría y reversión;
- **sustitución:** incorporar desde una reserva congelada;
- **nueva recuperación:** volver a ejecutar retrieval con una consulta actualizada.

El descarte nunca puede basarse en ausencia, `unverifiable`, confianza declarada
o relaciones egocéntricas sin orientación. Exige contradicción atómica validada,
trazabilidad por fotografía y evaluación de falsos descartes. Los candidatos
retirados permanecen en los artefactos.

El diseño vigente aplica una reserva dinámica Top-50. La recuperación
exhaustiva puede incorporar candidatos de cualquier posición anterior y
el GT se reserva para evaluar resultados.

Criterio de entrada: un verificador que demuestre validez contractual y
contradicciones suficientemente fiables en development. El 2B actual no lo
cumple.

### Fase 3: DialogueBot

El DialogueBot debe formular preguntas que separen candidatos, no pedir datos
genéricos. Entradas posibles:

- ambigüedades y claims no verificables;
- diferencias OSM/visuales entre candidatos activos y reserva;
- orientación o sentido desconocidos;
- rótulos potencialmente legibles por el usuario.

Salidas:

- pregunta discriminativa y evidencia que la motiva;
- respuesta normalizada con procedencia;
- actualización de descripción/consulta estructurada;
- nueva recuperación, ampliación o verificación cuando proceda.

Debe limitar turnos y finalizar cuando la ganancia esperada no justifique coste o
esfuerzo. No se implementa todavía. Se estudiará con texto original y
`en_cartographic`, sin asumir mejora.

### Fase 4: variantes y ablaciones

| Variante | Componentes |
|---|---|
| V0 | CrossText2Loc |
| V1 | LLM + CrossText2Loc |
| V2 | CrossText2Loc + VLM |
| V3 | LLM + CrossText2Loc + VLM |
| V4 | CrossText2Loc + VLM + DialogueBot |
| V5 | LLM + CrossText2Loc + VLM + DialogueBot |

Cuando sea viable se añadirán diálogo sin VLM, reranking, descarte, sustitución y
recuperación ampliada como ablaciones separadas.

Métricas:

- Recall@1/5/10, distancia Top-1, media/mediana y transiciones;
- acuerdo visual, falsas coincidencias/contradicciones, abstenciones, cobertura,
  descartes correctos y falsos descartes;
- candidatos nuevos, paso desde fuera del Top-10, recuperación/pérdida de
  candidatos relevantes;
- turnos, preguntas útiles, ambigüedades resueltas y mejora atribuible al diálogo;
- latencia, memoria, imágenes y llamadas por componente.

Development, calibración y test deben estar separados. Modelos, prompts, reglas,
pesos y políticas se congelan antes del test. Respuestas simuladas de diálogo se
declaran y no incorporan GT.

### Fase 5: generalización geográfica

Dos alternativas posteriores:

1. ampliar Madrid, regenerando catálogo, OSM, imágenes, embeddings, consultas y
   cobertura Mapillary;
2. preparar una segunda zona urbana independiente y evaluar sin reajuste.

No se ejecuta ninguna ampliación en la fase actual.

### Modelo visual alternativo

Una comparación futura con Qwen3-VL-8B usaría las mismas imágenes, claims,
contratos y métricas. Requiere autorización expresa, estimación de disco/RAM/VRAM
y no presupone superioridad. No se descargan pesos adicionales ahora.

### Dependencias y orden

1. Corregir y validar el contrato visual en un nuevo conjunto de desarrollo.
2. Evaluar contradicciones y falsos descartes antes de reranking/descarte.
3. Implementar reserva y sustitución solo después del verificador.
4. Implementar DialogueBot después del flujo visual controlado.
5. Ejecutar ablaciones con configuración congelada.
6. Evaluar generalización en Madrid ampliado o segunda zona.
