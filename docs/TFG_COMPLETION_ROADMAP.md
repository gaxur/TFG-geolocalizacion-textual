# Hoja de ruta permanente para completar el TFG

## Propósito y uso

Este documento es la referencia operativa permanente para terminar el TFG de
geolocalización a partir de descripciones y diálogo. Complementa, pero no
sustituye, el alcance de [PROJECT.md](PROJECT.md), las decisiones de
[DECISIONS.md](DECISIONS.md), el registro de [EXPERIMENTS.md](EXPERIMENTS.md) ni
las instrucciones de [AGENTS.md](../AGENTS.md).

Antes de iniciar trabajo sustancial se debe consultar esta hoja de ruta para
identificar estado, dependencias, restricciones y siguiente tarea. Después de
cada tarea sustancial se debe aplicar el [protocolo de actualización](#protocolo-obligatorio-de-actualización),
sin borrar entradas históricas ni promover propuestas a decisiones aceptadas.

Fecha de auditoría inicial: **2026-11-05**.

## Leyenda de estados

Los estados describen dimensiones diferentes y pueden coexistir.

| Estado | Significado exigido |
|---|---|
| `IMPLEMENTED` | Existe código propio utilizable para el alcance indicado. |
| `TESTED` | Hay pruebas ejecutadas o un smoke registrado; la mera existencia de tests no basta. |
| `EVALUATED` | Se aplicó un protocolo y se obtuvieron métricas sobre datos identificados. Debe indicarse si es development, exploratorio o independiente. |
| `VALIDATED` | Superó el protocolo de validación aplicable. Debe distinguirse validación técnica de científica. |
| `FROZEN` | Configuración, protocolo o artefacto tiene identidad reproducible e inmutable. |
| `BLOCKED` | Falta una dependencia, dato, decisión o autorización identificada. |
| `NOT_STARTED` | No existe todavía implementación o ejecución para ese alcance. |

Prioridades:

- **OBLIGATORIA:** necesaria para poder cerrar y defender el TFG.
- **RECOMENDADA:** aumenta la calidad o solidez, pero admite exclusión justificada.
- **OPCIONAL:** solo se realiza si no compromete evaluación, memoria y entrega.

Un checkbox `[x]` solo indica que el criterio de aceptación de esa tarea concreta
se verificó. No implica que toda la fase esté terminada.

## A. Resumen ejecutivo

El proyecto estudia la recuperación de ubicaciones de Madrid desde descripciones
libres del entorno. OpenStreetMap aporta el catálogo geográfico, sus geometrías y
representaciones raster. CrossText2Loc (CT2L), con pesos preentrenados congelados,
ordena candidatos mediante similitud texto-imagen. Qwen3-8B permite estudiar
reformulaciones `en_cartographic`; una política propia inspirada en DialogueVPR
formula hasta tres preguntas y acumula respuestas humanas. Qwen3-VL se ha probado
como verificador visual experimental, pero no ha demostrado todavía una mejora
geográfica generalizable.

El objetivo final es comparar de forma controlada CT2L, reformulación textual,
diálogo y evidencia visual, y determinar su aportación sobre un conjunto
independiente evaluable. La evaluación con una cámara Mapillary es exploratoria:
no sustituye al ground truth (GT) humano F5.4.

### Estado por componente

| Componente | Estado real | Evidencia principal | Implicación |
|---|---|---|---|
| CT2L | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnicamente, `FROZEN`; `BLOCKED` para validación final Madrid | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `results/reproductions/crosstext2loc-newyork-osm-gb10-v1/result.json` | Nueva York se reprodujo; Madrid tiene retrieval exhaustivo, no precisión oficial. |
| LLM textual | `IMPLEMENTED`, `TESTED`, `EVALUATED` en development, modelo `FROZEN`; estrategia final `BLOCKED` | [QWEN.md](QWEN.md), [PHASE5_TEXT_TRANSFORMATION.md](PHASE5_TEXT_TRANSFORMATION.md), `src/tfg_phase0/f5_text_transform.py` | `en_cartographic` existe, pero su beneficio no está validado como default. |
| DialogueVPR propio | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, parcialmente `FROZEN` | [INTERACTIVE_DIALOGUE_MVP.md](INTERACTIVE_DIALOGUE_MVP.md), `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`, evaluación Mapillary | No reproduce DQ-pilot; falta evaluación independiente y comparación cartográfica. |
| VLM | `IMPLEMENTED`, `TESTED`, `EVALUATED` en development, política Atlas v3 `FROZEN`; `BLOCKED` para generalización | [PHASE_VLM_VISUAL_RERANKING_PLAN.md](PHASE_VLM_VISUAL_RERANKING_PLAN.md), [EXPERIMENTS.md](EXPERIMENTS.md), `results/generated/mapillary/` | Viabilidad técnica demostrada; mejora geográfica general no demostrada. |
| Galería 50 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_50m.json`, bundle F4 | 253 candidatos; configuración principal actual. |
| Galería 25 m | `IMPLEMENTED`, `TESTED`, `EVALUATED` exploratoriamente, artefacto `FROZEN` | `config/madrid_f4_visual_gallery_25m.json`, bundle F4 | 1.115 candidatos; elección final frente a 50 m pendiente. |
| Evaluación | Software `IMPLEMENTED`, `TESTED`, `VALIDATED` técnicamente; evaluación final Madrid `BLOCKED` | [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md), `src/tfg_phase0/f5_ground_truth_evaluation.py` | F5.4 tiene cero observaciones validadas; I01–I20 tiene cero casos elegibles. |
| Memoria LaTeX | Infraestructura `IMPLEMENTED`; compilación histórica; estado actual `BLOCKED` | `latex-memory/main.tex`, `latex-memory/VALIDACION.md` | Capítulos 3, 6 y 7 y anexos están vacíos; referencias/citas pendientes. |
| Reproducibilidad | `IMPLEMENTED`, `TESTED`, parcialmente `VALIDATED` y `FROZEN` en GB10; portabilidad `BLOCKED` | manifests, hashes, [EXPERIMENTS.md](EXPERIMENTS.md), `results/README.md` | Artefactos pesados son locales; falta reproducción limpia/segunda máquina. |
| Entrega y defensa | `NOT_STARTED` / `BLOCKED` | `latex-memory/recursos/FUENTES.md` | Faltan verificación administrativa, memoria final, depósito y presentación. |

## B. Principios metodológicos obligatorios

1. El GT nunca entra en inferencia, generación de consultas, preguntas,
   preselección, retrieval ni reranking.
2. Los rankings no se usan para seleccionar, localizar o fabricar GT.
3. Desarrollo, validación y test se mantienen separados por ubicación y
   procedencia; un conjunto reutilizado para diseñar reglas deja de ser test.
4. No se abren conjuntos sellados sin autorización expresa y protocolo one-shot.
5. Configuración, prompt, modelos, datos, métricas y política se congelan antes de
   evaluar.
6. En cada ablación permanecen constantes los componentes que no son objeto de
   estudio.
7. No se fabrican respuestas humanas ni se usa un LLM como observador sintético
   salvo experimento explícito y separado.
8. No se fabrican claims visuales; toda evidencia VLM conserva imagen, hash,
   procedencia, autorización y alcance.
9. La posición de una cámara no se presenta como posición del observador.
10. Una prueba exploratoria o una consulta no constituyen validación general.
11. No se modifican checkpoints, rankings, datasets o políticas congelados.
12. No se ajustan prompts, parámetros o umbrales con resultados del test.
13. Toda ejecución conserva hashes, commits, revisiones, parámetros y
    procedencia.
14. Se documentan resultados positivos, negativos, abstenciones, fallos y
    regresiones.
15. Se separan implementación, comprobación técnica, experimentación y
    conclusiones científicas.
16. Las métricas oficiales de Nueva York, basadas en 100 vecinos elegidos con GT,
    no se atribuyen a búsqueda exhaustiva en Madrid.
17. La ausencia de un objeto en OSM o en una fotografía parcial no demuestra su
    inexistencia ni contradice automáticamente una respuesta humana.

## Dependencias y orden de cierre

```mermaid
flowchart TD
    P1[CT2L y baselines congelados] --> P2[LLM en_cartographic]
    P1 --> P3[DialogueVPR literal]
    P2 --> P3C[DialogueVPR en_cartographic]
    P2 --> P4[VLM con baseline comparable]
    P3C --> P5[Matriz de ablaciones A0-A5]
    P4 --> P5
    P1 --> P6[25 m frente a 50 m]
    P5 --> P7[Evaluación independiente]
    P6 --> P7
    P7 --> P8[Métricas y conclusiones]
    P1 --> P9[Reproducibilidad]
    P2 --> P9
    P3 --> P9
    P4 --> P9
    P8 --> P10[Memoria LaTeX]
    P9 --> P10
    P10 --> P11[Entrega y defensa]
```

Reglas de dependencia:

- No se ejecuta evaluación antes de congelar protocolo y rankings.
- No se integra VLM sin baseline comparable sin VLM.
- No se usa test para seleccionar hiperparámetros.
- CT2L, preparación de memoria y saneamiento reproducible pueden avanzar en
  paralelo si no abren GT ni cambian protocolos congelados.
- Evaluación independiente, memoria y reproducibilidad son **OBLIGATORIAS**.
- La sensibilidad 25 m es **RECOMENDADA** porque la galería compatible sí existe;
  puede reducirse por recursos con justificación previa.
- GOTPR, TOLoc, HNSW, Milvus y nuevas fuentes visuales son **OPCIONALES**.

## C. Fase 1 — CT2L y baselines

**Objetivo:** conservar un baseline exhaustivo, íntegro y reproducible antes de
añadir LLM, diálogo o VLM.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P1-01 | [x] Congelar checkpoint, CLIP y entorno CT2L | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | Ninguna | Hashes, commits y contexto 300 verificados | [CROSSTEXT2LOC.md](CROSSTEXT2LOC.md), `config/ct2l_isolated_runtime_cvgtext.json` | 2026-11-05. Revalidar antes de cada campaña autorizada. |
| P1-02 | [x] Materializar embeddings 25 m y 50 m | `IMPLEMENTED`, `TESTED`, `FROZEN` / OBLIGATORIA | P1-01 | 1.115 y 253 embeddings asociados a candidatos únicos | [EXPERIMENTS.md](EXPERIMENTS.md), `config/madrid_f46_retriever.json` | 2026-11-05. No regenerar salvo experimento versionado. |
| P1-03 | [x] Validar recuperación exhaustiva y similitud coseno | `IMPLEMENTED`, `TESTED`, `VALIDATED` técnica / OBLIGATORIA | P1-01, P1-02 | Universo completo, ranks, desempate y repetibilidad | [PHASE4_CLOSURE.md](PHASE4_CLOSURE.md), `src/tfg_phase0/crosstext2loc_runtime.py` | 2026-11-05. Mantener baseline en toda ablación. |
| P1-04 | [x] Congelar baseline original Madrid de la sesión piloto | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P1-03 | Ranking R0 de 253 candidatos y hash persistido | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/checkpoints/` | 2026-11-05. Reutilizar, no recalcular. |
| P1-05 | [ ] Evaluar A0 sobre conjunto independiente | `BLOCKED` / OBLIGATORIA | P7-02, P7-03 | Rankings sin GT y métricas one-shot sobre consultas elegibles | Pendiente | Siguiente tras congelar dataset independiente. |
| P1-06 | [ ] Cerrar D007, D013 y D016 o documentar límite definitivo | `BLOCKED` / RECOMENDADA | Autores/licencias | Perfil OSM/checkpoint/licencia descritos sin sobreafirmación | [DECISIONS.md](DECISIONS.md), [LICENSES_AND_PERMISSIONS.md](LICENSES_AND_PERMISSIONS.md) | Solicitar decisión/autorización externa cuando proceda. |

## D. Fase 2 — LLM y `en_cartographic`

**Objetivo:** medir la aportación de la reformulación cartográfica inglesa, sin
presuponer mejora y separando el reformulador del LLM opcional de preguntas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P2-01 | [x] Auditar implementación real de `en_cartographic` | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Ninguna | Modelo, prompt, parámetros, topónimos y límites identificados | `src/tfg_phase0/f5_text_transform.py`, `results/generated/dialogue-v3-en-cartographic-preparation-v1/implementation-audit.json` | 2026-11-05. Auditoría cerrada. |
| P2-02 | [x] Congelar protocolo E0–E3 y negaciones de visibilidad | `FROZEN`, no ejecutado / OBLIGATORIA | P2-01, P3-02 | Prompt, inputs, parámetros, hashes y política fail-closed | `results/generated/dialogue-v3-en-cartographic-preparation-v1/` | 2026-11-05. `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`. |
| P2-03 | [x] Implementar materializador y validador semántico específico | `IMPLEMENTED`, `TESTED` CPU / OBLIGATORIA | P2-02 | Tests CPU de entidad, polaridad, alcance, fuga y rondas | `src/tfg_phase0/dialogue_en_cartographic.py`, cuatro CLIs, 54 tests; `results/generated/dialogue-v3-en-cartographic-implementation-v1/` | 2026-11-05. No se ejecutaron modelos. |
| P2-04 | [ ] Generar E0–E3 una vez por ronda | `BLOCKED` por proceso GPU ajeno / OBLIGATORIA | P2-03, E0 aprobada y GPU libre | Una salida por E0–E3, cero retries, lineage y modelo/hash registrados | E0 aprobada en `dialogue-v3-en-cartographic-e0-human-review-v1.json`; preflight continuation bloqueado por PID 2433323; E1–E3 no generadas | **Esperar fin del proceso ajeno, repetir preflight y crear entonces autorización continuation-v2; no reintentar automáticamente.** |
| P2-05 | [ ] Revisar semántica, alucinaciones y pérdida de información | `NOT_STARTED` / OBLIGATORIA | P2-04 | Revisión ciega a rankings/GT; las cuatro salidas aceptadas o experimento detenido | Bundle E0–E3 revisado | No corregir salidas mirando resultados. |
| P2-06 | [ ] Auditar tokens CLIP y truncamiento | `NOT_STARTED` / OBLIGATORIA | P2-05 | `truncate=False` pasa y coincide con `truncate=True` en E0–E3 | `tokenizer-validation-plan.json` y futuro informe | Si trunca, solicitar política compacta nueva. |
| P2-07 | [ ] Ejecutar CT2L exhaustivo para E0–E3 | `BLOCKED` / OBLIGATORIA | P2-06, autorización CT2L | 4 rankings de 253 candidatos, misma identidad CT2L | Salida prevista `results/generated/dialogue-v3-en-cartographic-retrieval-v1/` | Una carga, cuatro retrievals, cero retries. |
| P2-08 | [ ] Evaluar A0 frente a A1 y congelar resultados | `NOT_STARTED` / OBLIGATORIA | P2-07 | Métricas, latencia, tokens, fallos y comparación B0 pareada | Salida prevista `results/generated/dialogue-v3-en-cartographic-evaluation-v1/` | Abrir referencia solo tras congelar rankings. |

El LLM usado por la política de preguntas es conceptualmente distinto. En el run
phased literal las preguntas fueron deterministas; no se debe describir A2 como
“sin LLM” sin comprobar la configuración concreta.

## E. Fase 3 — DialogueVPR

**Objetivo:** evaluar el efecto de aclaraciones humanas y separar el contenido de
las respuestas de la estrategia de construcción de consultas.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P3-01 | [x] Verificar política de preguntas y claims | `IMPLEMENTED`, `TESTED`, parcialmente `FROZEN` / OBLIGATORIA | P1-03 | Máximo 3 preguntas, ausencia OSM no contradictoria, claims enlazados | `config/interactive_dialogue_multiturn.json`, tests multiturno | 2026-11-05. Política literal preservada. |
| P3-02 | [x] Ejecutar sesión literal R0–R3 | `VALIDATED` funcional, `FROZEN` / OBLIGATORIA | P1-03 | 3 respuestas humanas, 4 rankings exhaustivos, terminal `completed` | `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/` | 2026-11-05. No reabrir ni modificar. |
| P3-03 | [x] Evaluar piloto literal con referencia Mapillary | `EVALUATED` exploratoria, `FROZEN` / RECOMENDADA | P3-02 | Métricas por ronda y limitaciones explícitas | `results/generated/dialogue-v3-mapillary-evaluation-v1/` | 2026-11-05. `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`. |
| P3-04 | [ ] Ejecutar DialogueVPR `en_cartographic` E0–E3 | `BLOCKED` / OBLIGATORIA | P2-03 a P2-07 | Mismas preguntas/respuestas; E-rankings no realimentan preguntas | Protocolo `dialogue-v3-en-cartographic-preparation-v1` | Tras completar P2. |
| P3-05 | [ ] Comparar literal frente a cartográfico por turno | `NOT_STARTED` / OBLIGATORIA | P3-04 | E0/R0…E3/R3 con error, Top-K, rank, solapamiento y latencia | Evaluación futura | No seleccionar prompt con esta consulta. |
| P3-06 | [ ] Evaluar diálogo en conjunto independiente | `BLOCKED` / OBLIGATORIA | P7-02, P5 freeze | Comparación pareada consulta única / 1 pregunta / 3 preguntas | Pendiente | Requiere respuestas humanas prospectivas o protocolo independiente. |

### Piloto existente que debe conservarse

Resultado: `DIALOGUE_V3_MAPILLARY_EXPLORATORY_EVALUATION_PASS`.

| Ronda | Error Top-1 | Rank de celda Mapillary |
|---|---:|---:|
| R0 | 468,699384 m | 72 |
| R1 | 312,680536 m | 172 |
| R2 | 213,150783 m | 166 |
| R3 | 213,150783 m | 167 |

Reducción R0→R3: **255,548601 m**. Es una sola consulta, la referencia es una
cámara Mapillary y no GT humano F5.4. El error Top-1 mejora, pero la recuperación
exacta de la celda no mejora y queda fuera del Top-10. No demuestra mejora general.

### Verificador geométrico OSM offline · 2026-11-26

**Estado** — `IMPLEMENTED` y `TESTED` con fixtures. La integración y la
calibración quedan pendientes. El preflight de Qwen E0 y la validación real de
DialogueVPR siguen pausados durante esta tarea.

| Trabajo existente | Reutilización |
|---|---|
| F1 y F4 | El manifest F1 identifica las celdas de 25/50 m en EPSG:25830. F4 enlaza sus footprints raster en EPSG:3857 y los rankings mediante `candidate_id`. El verificador reconstruye las celdas con `build_candidate_cell` de F3. |
| F2 y F3 | `source.osm` del snapshot F2, carga verificada, tags y normalización métrica D049. F3 ya indexa geometrías asociables con STRtree y calcula intersección, contención, contacto y distancia mínima desde el centro. El módulo consume el inventario normalizado y reutiliza `build_osm_spatial_index`. |
| OSM estructurado v4 | El experimento ya extrae nombres y categorías, combina asociaciones F3 y ensaya reranking. Se reutilizan la normalización textual y los nombres OSM. Los selectores usan etiquetas explícitas y el verificador aplica predicados por claim. |
| Qwen y DialogueVPR | FreeText conserva la transcripción literal, las respuestas humanas, la reformulación cartográfica y un ranking completo por etapa. La reformulación devuelve texto. F5.3 dispone de entidades, relaciones, fragmentos literales, negación y marco de referencia estructurados. Su calidad previa fue insuficiente para una integración automática. |

Véanse [D022, D049 y D050](DECISIONS.md), [el cierre de F3](PHASE3_CLOSURE.md),
[los contratos F4](PHASE4_VISUAL_CONTRACTS.md), [OSM estructurado v4](H26_H37_EXPLORATORY_V4_STRUCTURED_OSM.md)
y [la extracción geográfica F5.3](PHASE5_GEOGRAPHIC_EXTRACTION.md).

```mermaid
flowchart LR
    D[Refinement result E0–E3] --> V[Verificador geométrico]
    F1[Celdas F1 en EPSG:25830] --> V
    F3[Inventario F3 y STRtree] --> V
    C[Claims estructurados] --> V
    V --> R[Evidencias por candidato y orden opcional]
    R -.-> H[Contrato futuro para el VLM]
    M[Evidencia Mapillary] -.-> H
```

#### Contratos

- `refinement_result/v1` conserva descripción original, transcripción literal
  acumulada, respuestas humanas, último ranking válido, etapa final E0–E3 y
  reserva persistente Top-N ordenada. Conserva por separado la reformulación
  cartográfica y el ranking original CT2L cuando se suministran. El adaptador
  recibe el estado FreeText terminal ya verificado y los IDs de una reserva
  externa. E0 con reformulación sigue siendo una etapa de DialogueVPR.
- `Claim` conserva identificador, fragmento literal, procedencia, relación,
  clase de evidencia, negación y marco de referencia. Un selector admite referencia OSM, nombre
  normalizado o alternativas de tags, combinables entre sí. La distancia
  necesita un intervalo explícito en metros. En claims entre objetos, el
  sujeto se vincula al candidato por intersección o por un radio de contexto
  declarado. Las preguntas del diálogo aportan contexto a las respuestas.
  Esta etapa recibe claims de fixture. La adaptación futura debe reutilizar
  extracciones F5.3 validadas cuando existan, mapear entidades a selectores y
  resolver negaciones y ambigüedades antes de generar los claims.
- `osm_geometry_verification/v1` conserva `refinement_result`, el identificador
  del snapshot, la política de geometrías, el CRS y, con el catálogo F1, su
  manifest. Cada candidato de la reserva devuelve su score CT2L si está
  disponible, score OSM opcional y un resultado por claim. Cada resultado
  expone estado, motivo, limitaciones, alcance, referencias y tags OSM, y
  geometría y distancias si proceden. Las geometrías se representan como
  mappings de Shapely con coordenadas métricas en el CRS declarado.
- `vlm_refinement_input/v1` transporta ese resultado y la evidencia Mapillary
  indexada por candidato. Conserva contexto humano, ambos rankings cuando
  están disponibles, geometría OSM y los scores por separado. El consumidor
  debe recorrer la reserva completa, incluidos los candidatos fuera de los
  diez del diálogo. Atlas v3 es la política visual congelada de referencia
  para comparar los ensayos con Qwen3-VL-8B. La evidencia visual conserva
  identidad de imagen, procedencia, cobertura y abstención conforme al
  [contrato visual](../schemas/dialogue_visual_evidence.schema.json) y a los
  permisos vigentes.

#### Predicados y alcance

| Relación | Comprobación de esta versión |
|---|---|
| Dentro de | Para un observador posible, intersección de interiores entre celda y área OSM. Para un objeto, cobertura de su geometría por el área. |
| Fuera de | Requiere referencia OSM explícita. Una parte de la celda puede quedar fuera del área o, entre objetos, las geometrías pueden ser disjuntas. |
| Cerca de, junto a, al lado de | Distancia mínima entre geometrías con umbral explícito. Entre objetos exige que el sujeto esté en el contexto de la celda. |
| Distancia aproximada | Entre objetos se evalúa su distancia mínima respecto al intervalo. Para el observador se acepta un punto posible en la banda cuando se puede demostrar. Si el mínimo queda por debajo y las muestras no alcanzan la banda, se conserva la incertidumbre. |
| Intersección | Contacto geométrico en 2D, incluido el del borde, entre celda y objeto o entre objetos. |
| Conexión o calles que desembocan | Pendiente de una comprobación topológica con nodos y niveles. Un cruce en planta también puede corresponder a niveles separados. |
| Entre o rodeado de | Pendientes de definir las dos o más referencias, el criterio geométrico y las tolerancias. |
| Cardinales o egocéntricas | Una relación cardinal requiere referencias ancladas, un marco explícito y tratamiento de solapes. Izquierda, derecha, delante y detrás requieren una orientación suficiente del observador. Ambas familias se abstienen en esta versión. |

Los cálculos usan EPSG:25830 y la geometría OSM más próxima según D022. La
distancia centro–OSM y el cumplimiento del predicado en el centro son
informativos. Una compatibilidad de la celda puede admitir solo parte de su
superficie y varias evidencias compatibles pueden corresponder a posiciones
distintas dentro de ella. F3 no expande las relaciones OSM ni reconstruye
multipolígonos en este inventario.

`supported` conserva un testigo geométrico. `contradicted` exige geometrías
válidas, referencias OSM explícitas y un fallo demostrable del predicado para
el alcance declarado. `unverifiable` conserva faltas de cobertura o geometría,
casos ambiguos y relaciones sin predicado aplicable. La falta de un objeto o
de una etiqueta en el snapshot se registra como incertidumbre. Colores,
materiales no registrados, apariencia y estados temporales quedan como
evidencias visuales o no cartografiadas. La compatibilidad geométrica acota
posibilidades dentro de la celda.

#### Agregación y próxima integración

CT2L aporta similitud coseno con el raster cartográfico. El verificador
comprueba restricciones explícitas de métrica y topología sobre geometrías
identificadas, incluidas relaciones entre objetos. La agregación experimental
permite un peso por claim y estado y funciona sin pesos por defecto. Cada
claim aporta como máximo una vez por candidato, con independencia del número
de objetos OSM. El orden opcional intercambia solo candidatos de la reserva
con score geométrico dentro de los puestos que ya ocupan en el último ranking.
Los empates conservan su orden previo. El documento de ranking original se
conserva íntegro y el orden propuesto coincide exactamente con el anterior
si no hay aportaciones útiles. Toda la reserva recibe resultados aunque haya
IDs ausentes del ranking suministrado.

Tras incorporar el MVP a `main`, queda pendiente conectar el adaptador de
sesión y los manifests de reserva, validar el mapeo F5.3 a claims y resolver
cobertura, homónimos, umbrales y compatibilidad conjunta. Comparar CT2L, CT2L
con OSM, CT2L con DialogueVPR y OSM, y el sistema completo con VLM sobre
reservas equivalentes. Calibrar los pesos en development antes de probar
generalización. La futura proyección para el modelo visual debe mantener
las restricciones de la política congelada y sus permisos.

**Comprobación offline** — 102 pruebas aprobadas, 35 subpruebas y dos
omisiones por falta de artefactos históricos v4. Se comprobaron celdas
sintéticas, contención, intersección, distancia al borde y al centro,
contradicciones, obstáculos de cobertura, geometrías inválidas, reserva,
fallback exacto y estados E0–E3. Se utilizaron
[`test_osm_geometry_verifier.py`](../tests/test_osm_geometry_verifier.py)
y las suites locales F3, OSM estructurado y FreeText v1. Cero inferencias,
cargas de modelos, uso de GPU y acceso a GT. Implementación en
[`osm_geometry_verifier.py`](../src/tfg_phase0/osm_geometry_verifier.py).

**Síntesis para la memoria** — Se implementó un verificador desacoplado que
contrasta relaciones espaciales de la descripción con las geometrías OSM
cercanas a cada celda candidata. El método reutiliza la proyección métrica
EPSG:25830 y el índice STRtree de F3. Clasifica cada relación como compatible,
contradictoria o no verificable y conserva el ranking de CrossText2Loc y la
reserva para el análisis visual posterior. Las pruebas sintéticas verifican
el comportamiento del algoritmo. Su aportación a la recuperación geográfica
queda pendiente de evaluación.

#### Ampliación offline del verificador · 2026-11-26

**Estado** — Ampliación implementada y probada en CPU. Se comprobó que F2
alimenta F3 y que las galerías CT2L y el PMTiles del frontend comparten el
PBF Geofabrik F4. Se incorporaron predicados con anclajes, topología por nodos
OSM, compatibilidad conjunta conservadora, adaptador F5.3 y una política
experimental con cobertura, desglose y promoción dentro de la reserva.
El [informe técnico](OSM_GEOMETRY_VERIFIER.md) conserva los hashes, el diagrama
de fuentes, la cobertura de etiquetas, las fórmulas, el ejemplo reproducible
y la síntesis para la memoria.

#### Admisión de evidencias OSM e integración offline · 2026-11-26

**Estado** — Se reprodujeron los 30 dictámenes históricos F5.3 desde salidas
archivadas. Los 15 rechazos corresponden a 12 fallos estructurales y tres
semánticos. Cinco de los 15 válidos no extrajeron evidencias. Se preparó
un adaptador con revisión ligada por hash, negaciones e incertidumbre,
correcciones y deduplicación, y ensamblaje offline E0–E3 hacia OSM y VLM.
El [informe de admisión](OSM_GEOMETRY_VERIFIER.md#admisión-de-evidencias-para-la-integración-offline)
recoge los 30 dictámenes por variante, la comparación de estrategias y la
síntesis para la memoria. La vía preparada reutiliza evidencias revisadas y
una regla literal acotada. Su coste adicional en inferencias es cero.

#### Cierre documental del verificador geométrico OSM · 2026-11-26

**Estado** — Desarrollo algorítmico independiente cerrado provisionalmente.
El [informe consolidado](OSM_GEOMETRY_VERIFIER.md), la
[síntesis para LaTeX](OSM_GEOMETRY_VERIFIER_THESIS_SYNTHESIS.md) y el
[catálogo de evidencias](OSM_GEOMETRY_VERIFIER_EVIDENCE_CATALOG.md)
documentan fuentes, predicados, admisión, puntuación y contrato visual.
El [código TikZ](OSM_GEOMETRY_VERIFIER_TIKZ.tex) y el
[prompt de incorporación](OSM_GEOMETRY_VERIFIER_LATEX_PROMPT.md) quedan
disponibles para la futura fase editorial. Los resultados de 113 pruebas
más 35 subpruebas y de 28 pruebas selectivas corresponden a ejecuciones
diferentes y solapadas. Pendientes el piloto de diálogos nuevos, la
calibración, la evaluación geográfica y la activación en el MVP.

## F. Fase 4 — Integración VLM

**Objetivo:** determinar si evidencia visual autorizada aporta información útil y,
solo bajo un contrato posterior, si mejora la recuperación geográfica.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia y artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P4-01 | [x] Auditar Qwen3-VL-8B, workers y políticas | `IMPLEMENTED`, `TESTED`, `EVALUATED` development / OBLIGATORIA | Ninguna | Modelo, revisión, Docker, claims, permisos y gates identificados | `src/tfg_phase0/dialogue_visual_evidence.py`, [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. Auditoría incorporada al plan VLM. |
| P4-02 | [x] Congelar Atlas v3 como política development | `FROZEN`, no validada externamente / RECOMENDADA | H26–H37 development | Política y fallback reproducibles, sin abrir H38–H61 | [DECISIONS.md](DECISIONS.md), `results/generated/mapillary/` | No recalibrar con I01–I20. |
| P4-03 | [ ] Completar quality gate real independiente | `BLOCKED` / RECOMENDADA | Imágenes autorizadas y GPU | Cobertura/calidad con protocolo ciego, sin claims ni reranking | `results/generated/visual-quality-gate-v1/` contiene solo fixture | Requiere autorización específica. |
| P4-04 | [ ] Diseñar ablación A1 vs A4 | `NOT_STARTED` / OBLIGATORIA si se incluye VLM | P2-08, P5-01 | Misma consulta/ranking base; política visual congelada | Pendiente | No usar GT o rankings para elegir imágenes. |
| P4-05 | [ ] Diseñar ablación A3 vs A5 | `NOT_STARTED` / OBLIGATORIA si se incluye sistema completo | P3-05, P5-01 | Evidencia humana y visual separadas; alcance versionado | `vlm-integration-plan.json` | Contrato actual no permite mejora de ranking. |
| P4-06 | [ ] Ejecutar VLM controlado y medir coste/fallos | `BLOCKED` / RECOMENDADA | P4-03 a P4-05, autorizaciones | Cero fuga, abstenciones y regresiones informadas | Pendiente | No reutilizar `AUTH-MADRID-01` fuera de `square`. |
| P4-07 | [ ] Validar efecto geográfico independiente | `BLOCKED` / OBLIGATORIA para afirmar mejora VLM | P7-02, P4-06 | Mejora repetida, sin pérdida de métricas primarias ni regresión material | Pendiente | Si falla, VLM queda como evidencia explicativa opcional. |

El VLM nunca recibe coordenadas Mapillary, celda correcta ni GT. Los intents
`monument`, `church` y `park` requieren autorizaciones visuales específicas; una
imagen autorizada para `square` no se reutiliza automáticamente.

## G. Fase 5 — Matriz de ablaciones

La taxonomía A0–A5 se adopta en esta hoja de ruta a partir de esta fecha. No era
una convención histórica del repositorio.

| ID | Configuración | Objetivo | Estado actual |
|---|---|---|---|
| A0 | CT2L | Baseline | `IMPLEMENTED`, piloto `EVALUATED`; evaluación independiente pendiente |
| A1 | CT2L + LLM `en_cartographic` | Aportación del LLM | F5 development `EVALUATED`; Dialogue E0 `BLOCKED` |
| A2 | CT2L + DialogueVPR literal | Aportación de aclaraciones literales | Piloto `EVALUATED` exploratoriamente |
| A3 | CT2L + LLM + DialogueVPR | Diálogo con reformulación | `FROZEN` como plan, ejecución `BLOCKED` |
| A4 | CT2L + LLM + VLM | Aportación visual sin diálogo | Componentes `IMPLEMENTED`; ablación alineada `NOT_STARTED` |
| A5 | CT2L + LLM + DialogueVPR + VLM | Sistema completo | `NOT_STARTED` para efecto geográfico; evidencia paralela diseñada |

### Ficha obligatoria por configuración

| ID | Activos / desactivados | Modelo y política | Galería / entrada | Referencia y métricas | Latencia/coste | Artefactos y limitaciones |
|---|---|---|---|---|---|---|
| A0 | CT2L; sin reformulación, diálogo ni VLM | CT2L congelado; texto original | 50 m principal; sensibilidad 25 m | GT independiente futuro; Mapillary solo piloto | CT2L | F4/R0. No confundir New York con Madrid. |
| A1 | CT2L + reformulador; sin diálogo/VLM | Qwen3-8B `en_cartographic`; prompt congelado | E0, mismas galerías | Misma referencia que A0 | LLM + CT2L; registrar tokens | Protocolo P2. Riesgo de pérdida/alucinación. |
| A2 | CT2L + preguntas/respuestas; sin reformulación cartográfica/VLM | `literal_concatenation`; preguntas deterministas en piloto | R0–R3, 50 m | Por turno | CT2L por ronda + interacción | Puede usar LLM para preguntas en otras configuraciones; verificar antes de etiquetar. |
| A3 | CT2L + Qwen textual + diálogo; sin VLM | E0–E3, visibilidad preservada | 50 m; mismas respuestas | Por turno y frente a A1/A2 | Qwen + CT2L por ronda | Preparación congelada, no ejecutada. |
| A4 | CT2L + Qwen textual + VLM; sin diálogo | Política visual por congelar | Igual a A1 | Geográfica y calidad visual | Qwen + CT2L + VLM | Requiere distinguir evidencia paralela de reranking. |
| A5 | Todos | Política completa congelada antes del test | Igual a A3/A4 | Todas las métricas y coste | Total end-to-end | No implementado como protocolo geográfico final. |

Comparaciones obligatorias:

- A0 vs A1: efecto de reformulación.
- A1 vs A3: efecto del diálogo con la misma construcción cartográfica.
- A2 vs A3: efecto de construcción literal frente a cartográfica.
- A3 vs A5: efecto del VLM añadido al diálogo.
- A1 vs A4: efecto del VLM sin diálogo.
- A0 vs A5: sistema completo, con atribución causal limitada porque cambian varios
  componentes.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P5-01 | [ ] Congelar matriz completa antes de test | `NOT_STARTED` / OBLIGATORIA | P2, P3, P4 | Ficha completa A0–A5, presupuestos iguales y políticas hashadas | Esta sección es borrador canónico | Actualizar al cerrar cada brazo. |
| P5-02 | [ ] Ejecutar matriz sobre development sin seleccionar con test | `BLOCKED` / RECOMENDADA | P5-01, datos development | Resultados y fallos por brazo | Pendiente | No sustituye evaluación independiente. |
| P5-03 | [ ] Ejecutar brazos aprobados one-shot | `BLOCKED` / OBLIGATORIA | P7-03 | Sin tuning posterior y con denominador completo | Pendiente | Reducir brazos antes del test si recursos no permiten A0–A5. |

## H. Fase 6 — Resolución espacial 25 m frente a 50 m

| Propiedad | 25 m | 50 m |
|---|---:|---:|
| Candidatos | 1.115 | 253 |
| Manifest | `madrid-pilot-grid-v1-s25-l25` | `madrid-pilot-grid-v1-s50-l50` |
| Manifest SHA-256 | `a23d3f3b...a49f11` | `ad35d5cb...10f2aa` |
| CRS de construcción | EPSG:25830 | EPSG:25830 |
| Publicación de centros | EPSG:4326 | EPSG:4326 |
| Geometría | Celda cuadrada completa en D004 | Celda cuadrada completa en D004 |
| Embeddings CT2L | Disponibles | Disponibles |
| Retrieval exhaustivo | Compatible | Compatible |
| Evaluación oficial | No disponible | No disponible |
| Coste relativo | Mayor | Menor |

El tamaño de celda no es un umbral GeoRecall. La evaluación principal puede
mantenerse en 50 m y usar 25 m como sensibilidad, pero la decisión debe fijarse
antes del test.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P6-01 | [x] Verificar ambas galerías y embeddings | `FROZEN`, `VALIDATED` técnica / OBLIGATORIA | P1-01 | Counts, manifests, CRS y bundles verificados | Configuraciones F4 y [EXPERIMENTS.md](EXPERIMENTS.md) | 2026-11-05. |
| P6-02 | [ ] Congelar protocolo pareado 25/50 | `NOT_STARTED` / RECOMENDADA | P2/P5 | Mismas consultas, modelos, métricas y referencia | Pendiente | No comparar por igualdad de candidate ID entre galerías. |
| P6-03 | [ ] Ejecutar sensibilidad independiente | `BLOCKED` / RECOMENDADA | P7-02, P6-02 | Tabla pareada, coste y cobertura | Pendiente | Puede omitirse con justificación de recursos. |
| P6-04 | [ ] Resolver D003 | `BLOCKED` / OBLIGATORIA para configuración final | P6-03 o decisión justificada | 50 m principal y/o 25 m sensibilidad declarados | [DECISIONS.md](DECISIONS.md) | Decisión expresa del responsable/tutor. |

## I. Fase 7 — Evaluación independiente

Esta fase es obligatoria para conclusiones generales.

Se mantienen separados:

- **Mapillary exploratorio:** cámara proxy, una consulta, no ciego, no F5.4.
- **Evaluación independiente:** referencias autorizadas, protocolo congelado,
  rankings sin GT y apertura única.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P7-01 | [x] Implementar contratos F5.4 y evaluadores | `IMPLEMENTED`, `TESTED`, `VALIDATED` software / OBLIGATORIA | P1 | Tests de asignación, Recall, GeoRecall y fallos | [PHASE5_GEOGRAPHIC_EVALUATION.md](PHASE5_GEOGRAPHIC_EVALUATION.md) | 2026-11-05. |
| P7-02 | [ ] Obtener consultas con GT o referencia independiente elegible | `BLOCKED` / OBLIGATORIA | Trabajo humano/ledger | Al menos 12 elegibles para comparación de políticas o protocolo F5.4 aprobado | I01–I20: 20 adquiridas, 0 elegibles | Completar ledger, anotación, revisión y precisión. |
| P7-03 | [ ] Congelar particiones, brazos, métricas y rankings | `NOT_STARTED` / OBLIGATORIA | P7-02, P5-01 | Descripciones antes de modelos; rankings antes de referencia | Protocolo one-shot pendiente | No abrir H38–H61 para resolver development. |
| P7-04 | [ ] Ejecutar A0–A5 o subconjunto preaprobado | `BLOCKED` / OBLIGATORIA | P7-03, autorizaciones | Denominador completo, sin ajustes posteriores | Pendiente | CT2L puro siempre se informa. |
| P7-05 | [ ] Analizar errores y variabilidad | `NOT_STARTED` / OBLIGATORIA | P7-04 | Tabla por consulta, regresiones, cobertura y dependencia | Pendiente | No ocultar casos sin ranking/imagen. |
| P7-06 | [ ] Decidir apertura de H38–H61 | `FROZEN`, `BLOCKED` / OPCIONAL | Política final y autorización | Apertura única, sin tuning posterior | Test sellado no abierto | Preferir I01–I20 elegible si se completa. |

## J. Fase 8 — Métricas

Métricas obligatorias, cuando sean aplicables:

- Recall@1/5/10 por coincidencia exacta de candidate ID.
- GeoRecall@1/5/10 con umbrales predeclarados.
- Error geográfico Top-1, media y mediana.
- Distancia mínima Top-5 y Top-10.
- Rank del candidato correcto o de la asignación exploratoria claramente etiquetada.
- Número de preguntas y respuestas informativas/no observables.
- Latencia total, LLM, CT2L y VLM.
- Número de cargas y llamadas.
- Tokens de entrada/salida y truncamiento.
- Memoria y coste computacional.

Las métricas por consulta se informan como casos; las agregadas indican
denominador, exclusiones, dispersión y dependencia. Con una sola consulta no se
calculan intervalos de confianza ni se infiere rendimiento general.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P8-01 | [x] Implementar métricas geográficas base | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | P1 | Haversine, Recall, GeoRecall y mínimos Top-K verificados | `src/tfg_phase0/f4_evaluation.py`, tests | 2026-11-05. |
| P8-02 | [ ] Congelar contrato común A0–A5 | `NOT_STARTED` / OBLIGATORIA | P5-01, P7-03 | Mismo esquema y denominadores por brazo | Pendiente | Incluir costes y llamadas. |
| P8-03 | [ ] Generar tablas y figuras finales | `NOT_STARTED` / OBLIGATORIA | P7-05 | Datos trazables, sin sugerir significación inexistente | Pendiente | Cada figura debe tener fuente y hash. |

## K. Fase 9 — Reproducibilidad y cierre técnico

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / artefactos | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P9-01 | [x] Versionar schemas, hashes y contratos principales | `IMPLEMENTED`, `TESTED` / OBLIGATORIA | Continua | Validadores y content IDs en fases críticas | `schemas/`, `src/tfg_phase0/`, tests | Mantener en cada cambio. |
| P9-02 | [ ] Ejecutar suite pertinente final | `NOT_STARTED` / OBLIGATORIA | Código final | Tests seleccionados y resultado registrado | Pendiente | No ejecutar modelos como tests unitarios. |
| P9-03 | [ ] Crear inventario portable de artefactos externos | `BLOCKED` / OBLIGATORIA | Decisiones/licencias | Rutas lógicas, hashes y obtención autorizada | `results/README.md`, `checkpoints/README.md` parciales | Eliminar dependencia de rutas absolutas versionadas. |
| P9-04 | [ ] Reproducir experimentos finales desde entorno limpio | `NOT_STARTED` / OBLIGATORIA | P7, P9-03 | Comandos, versiones, outputs y hashes coinciden | Pendiente | Idealmente en segunda máquina; si no, documentar límite. |
| P9-05 | [ ] Auditar errores, fallos y limpieza | `IMPLEMENTED` parcial / OBLIGATORIA | P9-02 | Fail-closed, cero secretos/pesos/datos staged | Runtime phased y guías | Revisar todos los runners finales. |
| P9-06 | [ ] Auditoría final del repositorio | `NOT_STARTED` / OBLIGATORIA | Todas las fases técnicas | Enlaces, Markdown, Mermaid, licencias, secretos, tamaños y estado Git | Pendiente | Antes de entrega de código. |

## L. Fase 10 — Memoria LaTeX

### Estado auditado

| Elemento | Estado real |
|---|---|
| Infraestructura LaTeX | `IMPLEMENTED`; compilación histórica documentada el 2026-10-08 |
| Introducción | Mayormente redactada, pero desactualizada respecto a Madrid actual |
| Estado del arte | Parcial; secciones OSM, SPOT y comparación pendientes |
| Análisis y requisitos | `NOT_STARTED` en contenido; capítulo vacío |
| Diseño | Parcial |
| Implementación | Casi vacío y contiene afirmaciones obsoletas |
| Evaluación | Capítulo vacío |
| Conclusiones | Capítulo vacío |
| Anexos A–C | Vacíos |
| Bibliografía | Parcial; tres citas sin entrada |
| Compilación actual | `BLOCKED`; la validación histórica no cubre el estado presente |
| Normativa tipo B | Recopilación local de fuentes; cumplimiento administrativo no acreditado |

Cada experimento completado crea una tarea de documentación en la memoria: método,
identidades, resultados, limitaciones y relación con objetivos.

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia / ruta | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P10-01 | [ ] Confirmar título, tipología B, metadatos y situación administrativa | `BLOCKED` / OBLIGATORIA | Dirección/secretaría | Sin `PENDIENTE`; título idéntico al aprobado | `latex-memory/metadata.tex` | Verificar con dirección. |
| P10-02 | [ ] Completar análisis y `tab:requisitos` | `NOT_STARTED` / OBLIGATORIA | Roadmap técnico | Requisitos con IDs y estados verificables | `capitulos/03_analisis.tex` | Resolver referencia rota. |
| P10-03 | [ ] Completar estado del arte y bibliografía | `IMPLEMENTED` parcial / OBLIGATORIA | Fuentes primarias | Sin placeholders ni citas ausentes | `capitulos/02_estado_del_arte.tex`, `bibliografia.bib` | Añadir OSM, SPOT, comparación y claves faltantes. |
| P10-04 | [ ] Actualizar arquitectura y diseño real | `IMPLEMENTED` parcial / OBLIGATORIA | P5 freeze | Diagrama y fronteras actualizados | `capitulos/04_diseno.tex` | Distinguir implementado/propuesto. |
| P10-05 | [ ] Documentar implementación F0–F5, LLM, diálogo y VLM | `NOT_STARTED` en memoria / OBLIGATORIA | P9 | Rutas relativas, contratos, pruebas y procedencia | `capitulos/05_implementacion.tex` | Corregir la afirmación sobre la galería Madrid e incorporar la síntesis OSM offline. |
| P10-06 | [ ] Escribir experimentación y evaluación | `NOT_STARTED` / OBLIGATORIA | P7, P8 | Protocolos, resultados y amenazas trazables | `capitulos/06_evaluacion.tex` | Separar New York, Mapillary y evaluación independiente. |
| P10-07 | [ ] Escribir conclusiones | `NOT_STARTED` / OBLIGATORIA | P10-06 | Objetivos cumplidos/parciales, sin resultados nuevos | `capitulos/07_conclusiones.tex` | Tras cerrar evaluación. |
| P10-08 | [ ] Completar anexos de reproducción, acrónimos e IA | `NOT_STARTED` / OBLIGATORIA | P9, registro de IA | Ningún anexo vacío; coherencia con declaración institucional | `anexos/anexo_a.tex` a `anexo_c.tex` | Registrar uso de agentes y revisión humana. |
| P10-09 | [ ] Crear figuras, tablas y fórmulas finales | `NOT_STARTED` / OBLIGATORIA | P8-03 | Toda figura/tabla citada, explicada y con procedencia | `latex-memory/imagenes/` | Incluir matriz A0–A5 y resultados. |
| P10-10 | [ ] Sanear referencias y compilar limpio | `BLOCKED` / OBLIGATORIA | P10-01 a P10-09 | `latexmk` sin citas/referencias indefinidas; revisión visual | `latex-memory/VALIDACION.md` se actualizará | No compilar en este BUILD. |
| P10-11 | [ ] Verificar normativa tipo B y extensión | `BLOCKED` / OBLIGATORIA | Fuente oficial vigente | Máximo/objetivo confirmado, recuento documentado y formularios identificados | `latex-memory/recursos/FUENTES.md` | Revalidar enlaces y requisitos antes de depósito. |

## M. Fase 11 — Entrega y defensa

| ID | Tarea | Estado / prioridad | Dependencias | Criterio de aceptación | Evidencia | Actualización / siguiente acción |
|---|---|---|---|---|---|---|
| P11-01 | [ ] Revisión científica y editorial final | `NOT_STARTED` / OBLIGATORIA | P10 | Dirección aprueba versión exacta | Pendiente | Incluir revisión de afirmaciones y licencias. |
| P11-02 | [ ] Compilación definitiva y hash del PDF | `NOT_STARTED` / OBLIGATORIA | P11-01 | Build limpio, PDF inspeccionado y SHA-256 registrado | Pendiente | No modificar tras depósito. |
| P11-03 | [ ] Validar normativa, autoría e IA | `BLOCKED` / OBLIGATORIA | P10-11 | Formularios y declaración coherentes | Pendiente | Confirmar Anexos institucionales vigentes. |
| P11-04 | [ ] Preparar entrega de código y reproducción | `NOT_STARTED` / OBLIGATORIA | P9-06 | README final, artefactos permitidos y demo sin secretos | Pendiente | Pesos/datasets fuera de Git. |
| P11-05 | [ ] Preparar demostración reproducible | `NOT_STARTED` / RECOMENDADA | P11-04 | Ruta estable o vídeo/fallback sin red | Pendiente | No depender de servicios no autorizados. |
| P11-06 | [ ] Crear presentación y resumen visual | `NOT_STARTED` / OBLIGATORIA | P11-01 | Problema, aportación, método, resultados, límites y conclusiones | Pendiente | Sin logotipos corporativos no permitidos. |
| P11-07 | [ ] Ensayar defensa y preguntas del tribunal | `NOT_STARTED` / OBLIGATORIA | P11-06 | ≥3 ensayos cronometrados y respuestas sustentadas | Pendiente | Preparar preguntas de protocolo, GT, licencias e IA. |

## Riesgos y bloqueos activos

| ID | Bloqueo | Afecta | Resolución necesaria |
|---|---|---|---|
| B-01 | Cero GT humano F5.4 validado | Evaluación oficial Madrid | Recogida/autorización/evidencia/revisión. |
| B-02 | I01–I20 tiene cero observaciones elegibles | Evaluación independiente | Ledger, anotación, revisión, precisión y ≥12 elegibles. |
| B-03 | H38–H61 permanece sellado | Test one-shot alternativo | Política final y autorización expresa. |
| B-04 | Runner Dialogue `en_cartographic` implementado pero sin inferencias autorizadas | A1/A3 | Revisar P2-03 y autorizar separadamente Qwen, tokenización, CT2L y evaluación. |
| B-05 | Autorizaciones GPU separadas pendientes | Qwen y CT2L E0–E3 | Autorizar recursos, intentos y outputs exactos. |
| B-06 | VLM no tiene evidencia independiente alineada para todos los brazos | A4/A5 | Imágenes y políticas autorizadas, sin selección por GT/ranking. |
| B-07 | Perfil OSM/licencias/checkpoint abiertos | Reproducibilidad/publicación | Resolver D007/D013/D016 o documentar límite. |
| B-08 | Memoria incompleta y estado de compilación obsoleto | Depósito | Completar P10 y recompilar. |
| B-09 | Normativa/título/tipología no acreditados en repo | Entrega | Confirmación oficial con dirección/secretaría. |

## Próxima tarea recomendada

**ID:** `P2-04` — Generar una única vez E0–E3 con Qwen3-8B.

**Justificación:** P2-03 ya implementó y probó en CPU el constructor, el validador
fail-closed, el materializador, el auditor CLIP, el runner CT2L y el evaluador. La
generación E0–E3 es el siguiente gate, pero debe revisarse y autorizarse antes de
cargar Qwen.

**Dependencias:** `P2-02` y `P2-03` completadas; usar los contratos de
`results/generated/dialogue-v3-en-cartographic-preparation-v1/` y el readiness de
`results/generated/dialogue-v3-en-cartographic-implementation-v1/`.

**Autorizaciones necesarias:** autorización Qwen3-8B específica e inmutable que
fije plan, contrato, prompt, snapshot recalculado, output, una carga, cuatro
llamadas, cero retries y `stable-swap-v1`. CT2L y evaluación siguen fuera de este
alcance y requerirán autorizaciones posteriores separadas.

**Resultado esperado:** bundle E0–E3 generado una vez que:

- no lea rankings, Mapillary, GT, OSM o VLM;
- preserve entidad, polaridad y alcance de visibilidad;
- quede pendiente de revisión humana aun si pasa validación automática;
- persista prompts, inputs, outputs, identidad del modelo y hashes;
- se detenga sin retry ni fallback ante el primer rechazo.

No se debe iniciar automáticamente P2-04 sin la autorización descrita.

## Protocolo obligatorio de actualización

Al terminar cualquier tarea sustancial:

1. Leer esta hoja de ruta y localizar el ID de tarea.
2. Verificar los artefactos producidos, no solo la salida de consola.
3. Comprobar todos los criterios de aceptación.
4. Actualizar el estado usando la leyenda, sin marcar `[x]` si falta algún criterio.
5. Registrar evidencia y rutas de artefactos.
6. Registrar bloqueos nuevos y su alcance.
7. Actualizar dependencias si el trabajo las modifica.
8. Identificar una única próxima tarea recomendada.
9. Indicar autorizaciones necesarias y acciones no autorizadas.
10. Añadir una entrada al historial sin borrar ni reescribir las anteriores.
11. Registrar el experimento en [EXPERIMENTS.md](EXPERIMENTS.md) si hubo ejecución.
12. Registrar en [DECISIONS.md](DECISIONS.md) solo decisiones expresamente
    aprobadas; una propuesta sigue siendo propuesta.
13. Crear o actualizar la tarea correspondiente de la memoria LaTeX.
14. No ejecutar automáticamente la tarea siguiente: recomendarla y esperar
    autorización.

Si una tarea falla:

- mantenerla sin completar;
- registrar fase, fallo, causa conocida y evidencia conservada;
- distinguir fallo científico, contractual, de datos, autorización o
  infraestructura;
- indicar la acción mínima necesaria;
- no borrar artefactos históricos ni repetir automáticamente una inferencia.

## Historial de avances

Las entradas son append-only.

### 2026-11-09 — MVP-DIALOGUE-MAPLIBRE-PREPARATION-01

- **Tarea:** preparar el MVP MapLibre para recoger sesiones HXX desde navegador.
- **Resultado:** API de catálogo/start/estado/respuesta, validación byte-exacta de
  descripciones oficiales, imagen original hashada, persistencia atómica,
  reanudación y autorización por sesión. El frontend conserva MapLibre/PMTiles,
  mapa 3D, ranking y SSE y añade solo controles DialogueVPR.
- **Validación:** 28 tests Python (2 skips por map assets reales ausentes), 30
  tests Node dirigidos y build Vite PASS. El test Vite Range aislado queda
  bloqueado por límite global de watchers, sin cambiar sysctl.
- **Bloqueos:** faltan cinco map assets originales y conectar/versionar el
  ejecutor secuencial HXX; `ATLAS_DIALOGUE_ENABLED=false` por defecto.
- **Próximo paso:** transferir los map assets desde Windows y aprobar la
  integración del ejecutor real antes de habilitar sesiones oficiales.

### 2026-11-06 — P2-04-CONTINUATION-BLOCKED-01

- **Tarea:** registrar aprobación humana de E0 y generar E1–E3 mediante contrato
  continuation-v2.
- **Resultado:** E0 se registró como `APPROVED_WITHOUT_CHANGES` y quedó ligada
  por hash al parent histórico. Los 71 tests CPU pasan. `stable-swap-v1` bloqueó
  antes de crear autorización por un proceso compute ajeno de otro proyecto;
  cero inferencias E1–E3.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-e0-human-review-v1.json`
  y `results/generated/dialogue-v3-en-cartographic-continuation-blocked-v2.json`.
- **Decisiones:** no detener el proceso ajeno, no crear autorización innecesaria y
  no crear bundles de continuación o composición parciales.
- **Bloqueos:** PID 2433323, `/home/dataai/Projects/MaJor/.venv/bin/python`, con
  2.513 MiB GPU; el swap sigue casi lleno aunque estable.
- **Próximo paso:** cuando el proceso termine, repetir preflight y solicitar una
  autorización continuation-v2 nueva ligada a review, parent, runner y validador.

### 2026-11-05 — P2-04-VALIDATOR-FIX-01

- **Tarea:** corregir el falso positivo de idioma de E0 y preparar continuación
  E1–E3 sin inferencia.
- **Resultado:** `dialogue-language-evidence-v2` trata palabras compartidas como
  neutrales y exige evidencia inglesa positiva sin español inequívoco. E0 conserva
  exactamente su texto/hash y pasa controles v2 como
  `ELIGIBLE_FOR_HUMAN_REVIEW`; no está aprobada por una persona.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-validator-fix-v2.json`,
  `src/tfg_phase0/dialogue_en_cartographic.py` y
  `scripts/continue_dialogue_en_cartographic.py`; 70 tests CPU pasan.
- **Decisiones:** no modificar el rechazo v1 ni regenerar E0. La continuación usa
  contrato v2, output separado y targets exactos E1–E3. Un bundle compuesto
  exitoso declararía cuatro llamadas en dos cargas, no una sola carga total.
- **Bloqueos:** revisión humana explícita de E0 y autorización nueva de
  continuación; no se creó autorización en este BUILD.
- **Próximo paso:** el responsable revisa E0; si la aprueba, autoriza una carga y
  máximo tres llamadas E1–E3 con cero retries.

### 2026-11-05 — P2-04-REJECTED-01

- **Tarea:** generar E0–E3 con una carga Qwen3-8B tras liberar GPU.
- **Resultado:** `stable-swap-v1` pasó; se cargó el modelo y E0 produjo `I am in
  a plaza surrounded by buildings with balconies.`. El validador fail-closed la
  rechazó por `language_mismatch`; E1–E3 no se intentaron y no hubo retry.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-queries-v1/` y
  `results/generated/dialogue-v3-en-cartographic-qwen-rejected-v1.json`.
- **Decisiones:** conservar el bundle rechazado; no corregir ni aprobar E0 de
  forma automática. `plaza` es inglés válido, por lo que el detector presenta un
  posible falso positivo que exige revisión y versión nueva.
- **Bloqueos:** revisar tests y contrato del detector de idioma sin modificar el
  prompt ni los outputs históricos; después será necesaria autorización nueva.
- **Próximo paso:** nuevo BUILD CPU para corregir/versionar el validador; P2-04
  permanece sin completar.

### 2026-11-05 — P2-04-BLOCKED-01

- **Tarea:** ejecutar una carga Qwen3-8B y cuatro generaciones E0–E3.
- **Resultado:** `stable-swap-v1` bloqueó antes de cargar el modelo por un proceso
  compute ajeno y Ollama con `qwen3.8:latest` residente; cero generaciones.
- **Evidencia:**
  `results/generated/dialogue-v3-en-cartographic-qwen-blocked-v1.json`.
- **Decisiones:** no detener el proceso ajeno, no reintentar y no reutilizar la
  autorización consumida.
- **Bloqueos:** esperar a que el propietario descargue el modelo Ollama y volver a
  verificar GPU, Ollama, memoria y snapshot.
- **Próximo paso:** solicitar una autorización Qwen nueva cuando los recursos estén
  libres; P2-04 permanece sin completar.

### 2026-11-05 — P2-03

- **Tarea:** implementar la rama DialogueVPR `en_cartographic` E0–E3.
- **Resultado:** constructor y fuentes byte-exactas, prompt versionado, validador
  fail-closed, materializador `prepare/fake/real`, auditor CLIP, runner CT2L
  independiente y evaluador E/R implementados; 54 tests CPU pasan.
- **Evidencia:** `src/tfg_phase0/dialogue_en_cartographic.py`,
  `scripts/*dialogue_en_cartographic*.py`, `tests/test_dialogue_en_cartographic.py`
  y `results/generated/dialogue-v3-en-cartographic-implementation-v1/`.
- **Decisiones:** la equivalencia semántica siempre requiere revisión humana; los
  fixtures sintéticos no son resultados científicos; cada fase real exige una
  autorización inmutable separada.
- **Bloqueos:** no existen todavía E0–E3 reales ni auditoría CLIP real; Qwen, CT2L
  y evaluación no se ejecutaron.
- **Próximo paso:** `P2-04`, solo tras revisión y autorización Qwen explícita.

### 2026-11-05 — ROADMAP-01

- **Tarea:** crear la hoja de ruta permanente.
- **Resultado:** inventario inicial de fases P1–P11, matriz A0–A5, dependencias,
  bloqueos y protocolo de actualización.
- **Evidencia:** este documento; auditoría de README, decisiones, documentación,
  código, resultados y `latex-memory/`.
- **Decisiones:** A0–A5 se adopta como taxonomía de seguimiento desde esta fecha;
  no se presenta como convención histórica.
- **Bloqueos:** evaluación independiente y memoria final permanecen abiertos.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P2-02

- **Tarea:** preparar comparación DialogueVPR `literal_concatenation` frente a
  `en_cartographic`.
- **Resultado:** `DIALOGUE_V3_EN_CARTOGRAPHIC_PREPARATION_PASS`; no hubo
  inferencia.
- **Evidencia:** `results/generated/dialogue-v3-en-cartographic-preparation-v1/`.
- **Decisiones:** E0–E3 son una rama paralela; preservación de negaciones de
  visibilidad; cero retries.
- **Bloqueos:** falta runner, autorización Qwen y autorización CT2L.
- **Próximo paso:** `P2-03`.

### 2026-11-05 — P3-03

- **Tarea:** evaluar la sesión DialogueVPR literal con referencia de cámara
  Mapillary.
- **Resultado:** error Top-1 468,699384→213,150783 m; celda 72→167; sin hit
  Top-10 de celda.
- **Evidencia:** `results/generated/dialogue-v3-mapillary-evaluation-v1/`.
- **Decisiones:** resultado exploratorio, no GT humano F5.4 ni mejora general.
- **Bloqueos:** evaluación independiente pendiente.
- **Próximo paso:** comparación `en_cartographic`.

### 2026-11-05 — P3-02

- **Tarea:** cerrar sesión DialogueVPR v3 literal de tres preguntas.
- **Resultado:** run terminal, cuatro rankings exhaustivos y tres claims activos.
- **Evidencia:** `results/generated/dialogue-v3-madrid-prueba-visual-01-phased-v4/`.
- **Decisiones:** run congelado; no reabrir ni modificar.
- **Bloqueos:** sin GT F5.4 enlazado.
- **Próximo paso:** evaluación exploratoria separada, ya completada en P3-03.

### 2026-11-09 — MVP-DIALOGUEVPR-RUNTIME-01

- **Tarea:** integrar el runtime secuencial DialogueVPR y preparar H27 desde el
  MVP MapLibre sin ejecutar modelos.
- **Resultado:** `IMPLEMENTED`, `TESTED` y `VALIDATED` técnicamente con dobles y
  smoke HTTP. La API `dialogue-only` no mantiene modelos residentes; lanza Qwen
  y CT2L como procesos efímeros secuenciales, aplica `stable-swap-v2`, persiste
  antes de cada transición y no ejecuta EN3/E3 al cerrar por tres preguntas.
- **Evidencia:** `backend/atlas_api/dialogue_executor.py`,
  `scripts/run_mvp_dialogue_worker.py`, `tests/test_api_dialogue.py`,
  `tests/test_dialogue_executor.py`, [MVP_DIALOGUEVPR.md](MVP_DIALOGUEVPR.md) y
  [HXX_OFFICIAL_INPUTS.md](HXX_OFFICIAL_INPUTS.md). Health, catálogo, imagen H27
  y PMTiles Range respondieron desde Compose en `http://127.0.0.1:8080`.
- **Decisiones:** una autorización sirve para una sola sesión; los hashes de
  cohorte, descripción, imagen y runtime son vinculantes; un fallo queda
  `runtime_error_no_retry` y no se reanuda automáticamente. H26 permanece
  bloqueado y H38–H61 no se incorporaron.
- **Bloqueos:** H27 continúa `PENDING_OPERATOR_AUTHORIZATION`. Durante el smoke
  había un `llama-server` de Ollama ajeno en GPU; no se detuvo ni modificó.
- **Próximo paso:** tras liberar recursos, revisar `stable-swap-v2` y aprobar de
  forma explícita `config/dialogue_h27_session_authorization.request.json`; no
  iniciar H27 automáticamente.

### 2026-11-09 — MVP-MAP-3D-LENGTH-01

- **Tarea:** mejorar navegación/3D MapLibre y preparar experimentos de longitud
  sin ejecutar modelos.
- **Resultado:** `IMPLEMENTED`, `TESTED` y `VALIDATED` técnicamente. La cámara se
  limita a un margen interior del PMTiles visual D004 más 2.000 m, mientras D004 sigue como región
  científica y el botón de centrado usa `fitBounds`. El 3D distingue por color altura explícita, estimación
  `building:levels × 3 m` y fallback visual de 9 m; ninguna estimación se presenta
  como medida. Chromium real observó 19.318 features fuente, 5.278 huellas y 5.278
  extrusiones visibles.
- **Cobertura:** el PMTiles visual cubre D004 más 2.000 m
  (`[-3.7328530, 40.3937753, -3.6751663, 40.4382180]`). Los centros se limitan
  aproximadamente al margen interior de 1.000 m para no mostrar el borde. La bbox científica,
  253 candidatos, embeddings y rankings no cambiaron.
- **Experimentos:** 24 variantes (8 cortas, 8 medias, 8 largas), 48 condiciones
  `literal_concatenation`/`en_cartographic` y conteos CLIP congelados en
  [DESCRIPTION_LENGTH_EXPERIMENTS.md](DESCRIPTION_LENGTH_EXPERIMENTS.md). El
  selector web prepara IDs `X-`; no reutiliza la autorización oficial.
- **Recursos:** GPU sin procesos compute; Ollama `/api/ps` vacío. Solo Xorg y
  GNOME usan GPU gráfica. H27 continúa pendiente y no existe ninguna sesión H27.
- **Próximo paso:** revisión visual humana desde Windows y, después, autorización
  explícita de H27. No iniciar automáticamente variantes ni las 48 condiciones.

### 2026-11-09 — D004-TEXTURED-3D-AUDIT-01

- **Tarea:** incorporar texturas reales en edificios únicamente dentro de D004 si
  existía una vía de bajo riesgo.
- **Resultado:** auditoría completada; integración `BLOCKED`. No hay malla local
  texturizada. El I3S municipal que cubre D004 es geometría blanca extruida; la
  malla municipal JPEG/DDS encontrada está en AZCA y no intersecta D004.
- **Evidencia:** [D004_TEXTURED_3D_FEASIBILITY.md](D004_TEXTURED_3D_FEASIBILITY.md),
  metadata pública ArcGIS, políticas de Google Map Tiles, documentación de
  MapLibre `maplibre-gl-three` y deck.gl `Tile3DLayer`.
- **Decisiones:** no proyectar imágenes Mapillary sin calibración ni presentar
  texturas genéricas como realidad. Google Photorealistic 3D Tiles es la vía
  propuesta, condicionada a facturación, key restringida, atribución dinámica,
  operación online y clipping estricto D004.
- **Bloqueos:** faltan autorización de cuenta/facturación, API key y prueba de
  cobertura. No se incorporó dependencia, credencial ni llamada externa al MVP.
- **Próximo paso:** solo con autorización expresa, crear una prueba Google online
  separada y validar clipping/licencia antes de integrarla.

### 2026-11-10 — MVP-DIALOGUE-MULTI-AUTH-01

- **Tarea:** preparar H28, H29, H31, H33, H36 y H37 para ejecución secuencial
  desde el navegador sin reconfigurar el backend entre sesiones.
- **Resultado:** autorización seleccionada por `query_id` desde directorio,
  consumo único inferido de sesiones persistidas, duplicados HXX bloqueados,
  lock global de transición y catálogo con texto/imagen/estado. H27 se verificó
  terminal con `no_discriminative_question`, una ronda y 253 candidatos.
- **Autorizaciones:** seis documentos `PENDING_OPERATOR_AUTHORIZATION`, mismos
  presupuestos y política `stable-swap-v2`; ninguna inferencia ejecutada.
- **Pruebas:** dobles CPU para selección, pending, consumo, duplicado,
  persistencia/reanudación y `DIALOGUE_BUSY`; frontend muestra H28 pendiente y
  deshabilita Inicio.
- **Próximo paso:** aprobación conjunta explícita de las seis autorizaciones;
  después cada HXX se inicia manualmente y `stable-swap-v2` se ejecuta dentro del
  runtime antes de cada carga Qwen/CT2L.

### 2026-11-10 — DIALOGUE-H27-H37-JOINT-AUDIT-01

- **Tarea:** auditar inferencia, respuestas, preguntas, rankings y evaluación
  geográfica posterior de H27–H37 sin repetir modelos.
- **Resultado:** `AUDITED`, `EVALUATED` development aproximada y reproducible.
  Siete sesiones/hashes válidos, 12 rondas Qwen/CT2L, 12 rankings completos y
  cero EN3/E3. Recall@5 mejoró por H28, Top-1 medio mejoró 7,096 m por H37, pero
  GeoRecall@10(100 m) empeoró por H36; no existe mejora general consistente.
- **Hallazgos:** cinco paradas son repeticiones de intención usada; parser no
  aprovecha detalles libres; A3 se interpreta y persiste, pero no llega a una
  recuperación posterior; `answer_kind` no gobierna la interpretación real.
- **Evidencia:** `results/generated/dialogue-h27-h37-joint-evaluation-v1/`,
  incluyendo inventario, integridad, respuestas, preguntas, rankings, métricas,
  gráficos, recomendaciones y manifest de hashes.
- **Limitaciones:** cámara Mapillary development con precisión desconocida, no GT
  F5.4 ni test independiente; H31 cae en hueco de cobertura 50 m.
- **Próximo paso:** revisar y aprobar qué correcciones se experimentarán antes de
  longitud/conversión; no modificar la política oficial retrospectivamente.

### 2026-11-10 — DIALOGUE-ADAPTIVE-IMPROVEMENTS-01

- **Tarea:** corregir parser libre, repetición de preguntas y aprovechamiento A3
  sin alterar sesiones oficiales.
- **Resultado:** `IMPLEMENTED`, `TESTED` CPU, `NOT_AUTHORIZED` para ejecución real.
  Parser estructurado y seguro, selector híbrido con auditoría y política
  `post-final-answer-retrieval-v1` con E3 condicional y presupuesto 4+4.
- **Compatibilidad:** legado oficial conserva estado v1, máximo 3+3 y ausencia de
  EN3/E3. La política nueva usa estado/publicación v2, solo modo exploratorio y
  autorización independiente pendiente.
- **Evidencia:** `results/generated/dialogue-vpr-adaptive-improvements-v1/`, tests
  de parser, selector, servicio y ejecutor mock E3. Manifest SHA-256
  `bcf2213d8dca3a18e1d10b2d1e451e68be6c9a8f42cb3fe2bba9f9fda9c5270e`.
  No hubo modelos, GT, VLM ni acceso H38–H61.
- **Próximo paso:** revisión humana del parser y autorización explícita de un
  piloto exploratorio; congelar diseño antes de medir geografía development.

### 2026-11-10 — DIALOGUE-ADAPTIVE-H28-PILOT-PREP-01

- **Tarea:** preparar una primera sesión real adaptativa sin ejecutar modelos.
- **Selección:** H28 por regla predeclarada `first_development_query_after_frozen_h26_h27`,
  usando solo orden de cohorte y disponibilidad de activos; sin GT, rankings,
  evaluación o VLM.
- **Resultado:** `X-DIALOGUE-ADAPTIVE-H28-V1`, descripción e imagen H28 hashadas,
  frontend preparado y autorización ligada a ID/texto/imagen/plan/runtime.
- **Estado:** `PENDING_OPERATOR_AUTHORIZATION`; tres intentos pending/ID/texto
  divergentes bloqueados antes de persistencia o modelos. Sesiones oficiales
  byte-idénticas.
- **Próximo paso:** solicitar aprobación explícita; después repetir recursos y
  `stable-swap-v2` inmediatamente antes del inicio manual.

### 2026-11-10 — DIALOGUE-ADAPTIVE-H28-PILOT-AUDIT-01

- **Tarea:** auditar íntegramente el primer piloto adaptativo, congelando primero
  interacción/rankings y abriendo después la referencia development.
- **Resultado:** integridad `PASS`; 3 preguntas, 3 Qwen, 3 CT2L, E0–E2 y ausencia
  de E3. El selector evitó repetición, pero Q1 de heading fue poco respondible y
  A3 nueva no fue reconocida por el parser.
- **Métricas:** adaptativo final mejoró Top-1 frente a oficial (273,116→166,751 m),
  pero empeoró rank exacto (2→7) y perdió Recall@5/GeoRecall@5(50 m). Min Top-10
  quedó en 24,354 m. No hay evidencia de mejora general ni causalidad aislada.
- **Prioridades:** P0 añadir/interpetar intersección y corregir scope espacial;
  P1 deduplicar observaciones y evitar aclaración cardinal no respondible; P1
  revisar grounding de intersección F3.
- **Evidencia:** `results/generated/dialogue-adaptive-h28-pilot-evaluation-v1/`,
  manifest `9f697d27540cde624337e45f7332fe2205b1266f7b5c6b4083fb18d88de8df1e`.
- **Próximo paso:** revisar P0/P1 antes de otro piloto; no cambiar política mirando
  solo el GT de H28 ni ejecutar otra sesión automáticamente.

### 2026-11-10 — DIALOGUE-ADAPTIVE-P0-P1-V2-01

- **Tarea:** corregir pérdidas/scope/deduplicación del piloto H28 y preguntas no
  respondibles, sin ejecutar otro piloto.
- **Resultado:** `IMPLEMENTED`, `TESTED` CPU, `NOT_AUTHORIZED`. Parser v2 con
  entidades P0, relaciones sujeto-predicado-objeto, merge semántico y A3→E3 mock;
  selector descarta heading no respondible e intersección F3 no demostrada.
- **Evidencia:** fixtures byte-exactos A1–A3, 92 tests Python y 35 Node,
  `results/generated/dialogue-vpr-adaptive-improvements-v2/`, manifest
  `41b81d7157a7400202f6f78796844c2f350f824bb8dd98b54280bc5e9e1b7922`.
- **Integridad:** piloto v1 y H26–H37 byte-idénticos; cero modelos, sesiones, GT,
  VLM o H38–H61. Autorización v2 permanece pendiente.
- **Próximo paso:** revisión humana de consultas v2 y, solo con autorización,
  preparar un segundo ID exploratorio; no reutilizar el piloto v1.

### 2026-11-10 — DIALOGUE-ADAPTIVE-V2-READY-01

- **Tarea:** revisión de cierre y preparación operativa del único piloto v2.
- **Resultado:** observaciones/relaciones A1–A3 metodológicamente aceptables tras
  corregir marco entidad-entidad; PGX seleccionado explícitamente a la solicitud
  v2 pendiente y hashes verificados.
- **Evidencia:** [DIALOGUE_ADAPTIVE_V2_VALIDATION_PLAN.md](DIALOGUE_ADAPTIVE_V2_VALIDATION_PLAN.md),
  bundle v2 y tests CPU/mock E3.
- **Hitos restantes:** un piloto v2 y freeze; 48 condiciones longitud ×
  transformación; freeze A0–A3; evaluación independiente P7. No añadir nuevas
  funciones ni VLM antes de esos hitos.
- **Próximo paso:** solicitar aprobación manual del piloto v2; no ejecutar modelos
  automáticamente.

### 2026-11-10 — DIALOGUE-ADAPTIVE-H28-V2-CLOSURE-01

- **Tarea:** auditar y congelar el piloto v2 antes de consultar H28 development y
  cerrar la depuración funcional adaptativa.
- **Resultado:** `VALIDATED` funcional, `EVALUATED` solo en development y
  `FROZEN` como candidata de versión. Hash contractual válido, autorización
  consumida, tres preguntas, tres Qwen, tres CT2L, cero retries, seis gates
  `stable-swap-v2` válidos y 253 candidatos íntegros por ranking. No hay P0.
- **Rondas:** A1 incierta no produjo E1; A2 produjo E2; A3 aportó
  `La Fontanilla` detrás y produjo E3. La numeración física compacta almacena E3
  como ronda 2 y ranking final. Esta limitación P1 queda aceptada sin reabrir el
  parser.
- **Métricas development:** rank exacto v2 8→10→20 y Top-1
  273,116→516,357→273,116 m; E3 pierde Recall@10 y GeoRecall@10 a
  25/50/100 m. No hay mejora geográfica demostrada ni selección retrospectiva.
- **Freeze:** parser `b4447881…`, selector `5e92bec6…`, ejecutor `cba9cd74…`,
  política `95ae34e5…`, máximo 3 preguntas/4 Qwen/4 CT2L, cero retries y
  `stable-swap-v2`.
- **Evidencia:** `results/generated/dialogue-adaptive-h28-v2-evaluation-v1/`,
  pre-GT `5f799e46…` y manifest final
  `954cf62f44a9efe2abe17ecbe890563afb70d597002057a133d7f4485bde72a6`.
- **Bloqueos:** la matriz de 48 está preparada, pero la autorización vigente está
  pendiente y no fija el presupuesto real de 24 Qwen/48 CT2L, runner, outputs,
  hashes o revisión semántica/token CLIP.
- **Próximo paso:** preparar y probar offline el runner batch y una autorización
  inmutable exacta para la matriz; no ejecutar ninguna condición sin aprobación
  expresa posterior.

### 2026-11-11 — DIALOGUE-ORIGINAL-VS-ADAPTIVE-STUDY-01

- **Tarea:** congelar el diseño mínimo A0–A3 antes de nuevas inferencias o
  sesiones humanas.
- **Resultado:** `DESIGNED`, `NOT_AUTHORIZED`, `NOT_EXECUTED`. Se inventariaron
  nueve sesiones íntegras: siete oficiales y H28 adaptativo v1/v2, tratados como
  un solo caso exploratorio. A0/A1 están disponibles en siete HXX; el replay CPU
  A2 detecta nueve estados elegibles pendientes de ranking.
- **Cohorte:** H27/H29/H31/H33/H36/H37 forman la comparación prospectiva por
  pertenencia e integridad; H28 queda fuera de selección final por haber servido
  para depuración, no por sus métricas. H38–H61 permanece sellado.
- **Presupuesto:** ejecutar primero A2 con 9 Qwen + 9 CT2L y cero interacción. A3
  requiere como máximo seis sesiones, 18 respuestas, 24 Qwen y 24 CT2L. Total
  máximo adicional: 33+33, cero retries y `stable-swap-v2`.
- **Criterio:** prioridad lexicográfica GeoRecall@10(50/100 m), Recall@10,
  distancia mínima Top-10, regresiones y coste. En empate gana la configuración
  más simple; A3 no se presume superior.
- **Evidencia:**
  `results/generated/dialogue-vpr-original-vs-adaptive-study-v1/`, manifest
  `0e44c9dfccf3a4ea8d1e8362a6c867fd17b121d9e7eb0c8149b96928a1329ab8`.
- **Matriz de 48:** permanece íntegra, pendiente y ortogonal; no se ejecutó ni se
  usará para atribuir efectos de parser, selector o diálogo.
- **Próximo paso:** revisión humana ciega de `a2_offline_replay.json` y, solo tras
  congelar el runner/outputs y aprobar su autorización, ejecutar A2 una vez. No
  iniciar A3 automáticamente.

### 2026-11-11 — DIALOGUE-A2-SEMANTIC-AUDIT-BLOCKED-01

- **Tarea:** revisar humanamente los nueve estados ES de A2 antes de implementar
  runner o autorizar inferencias, sin GT, referencias ni métricas.
- **Resultado:** `BLOCKED`. Solo H28-T1 y H36-T1 son válidos tal como están;
  H28-T2, H33-T1, H36-T2 y H36-T3 se excluyen por scope/duplicación/provenance;
  H37-T1–T3 quedan bloqueados por contradicción acumulada y pérdida semántica.
- **Integridad:** no se modificaron parser, selector, replay, sesiones ni manifest
  padre `0e44c9df…`; el informe es un addendum separado. Cero modelos, runner,
  dry-run, autorizaciones nuevas o sesiones.
- **Presupuesto:** propuesta histórica 9+9 no aprobable; presupuesto autorizado
  0+0. No se reduce automáticamente a dos jobs porque no completaría una
  comparación terminal de cohorte.
- **Evidencia:**
  `results/generated/dialogue-vpr-original-vs-adaptive-study-v1/A2_HUMAN_SEMANTIC_AUDIT.md`
  y `a2_semantic_audit.json`.
- **Próximo paso:** decisión expresa entre cancelar A2, reducirlo reconociendo su
  límite, o autorizar una rematerialización offline versionada. No implementar
  runner ni aprobar la solicitud histórica mientras permanezca el bloqueo.

### 2026-11-11 — DIALOGUE-A2-CANCELLED-A3-PREPARED-01

- **Tarea:** cerrar A2 y preparar la cohorte prospectiva A3 sin inferencia.
- **A2:** `CANCELLED_SEMANTIC_VALIDATION_FAILED`. Replay y auditoría permanecen
  intactos; la solicitud histórica 9+9 sigue pendiente/no aprobable; no se
  ejecutan los dos estados aislados y no existe evidencia de mejora o regresión
  del parser.
- **A3:** `PREPARED_NOT_AUTHORIZED_NOT_EXECUTED` para H27→H29→H31→H33→H36→H37.
  H28 queda exploratorio y fuera de selección. Seis planes y autorizaciones
  individuales pending ligan ID, descripción, imagen, plan y runtime congelado.
- **Presupuesto:** máximo agregado 24 Qwen + 24 CT2L, tres preguntas por sesión,
  cero retries y `stable-swap-v2`; no se permite sustitución de HXX ni selección
  retrospectiva de ronda.
- **Envolvente:** catálogo adaptativo multi-ID fail-closed, consumo único,
  binding de activos y validación en persistencia de 253 candidatos, ranks,
  scores, universo y hash. Parser, selector, ejecutor y política permanecen
  byte-idénticos.
- **Validación:** 41 tests Python, 35 Node, build Vite, `py_compile` y Compose
  PASS. Catálogo real muestra seis IDs pending con imágenes válidas y rechaza
  inicio sin crear sesión. Cero modelos o sesiones A3.
- **Evidencia:** `results/generated/dialogue-vpr-a3-prospective-evaluation-v1/`,
  manifest `24d8b27b03306dfc2d9411a327048864651c7e1fd817c04a2cc0c4f119eb848d`.
- **Próximo paso:** revisión y aprobación expresa de una copia operativa de H27;
  no aprobar ni iniciar automáticamente ninguna sesión.

### 2026-11-11 — DIALOGUE-A3-H27-AUDIT-P0-BLOCKED-01

- **Tarea:** auditar y congelar ciegamente la primera sesión prospectiva A3-H27
  antes de preparar H29.
- **Integridad:** `PASS` contractual/mecánico. Sesión
  `056b53da4164ef31c2361c8ed3b5e53dcd49d0be6521f9f9127309a30c25c1e5`,
  autorización consumida una vez, tres preguntas/respuestas, cuatro Qwen y cuatro
  CT2L, cero retries, sin Q4, 8/8 gates y 8/8 supervisores válidos; cuatro
  rankings exhaustivos de 253 candidatos.
- **Semántica:** `P0 FAIL`. A3 corrige comercio a izquierda/no derecha, pero E3
  conserva simultáneamente derecha e izquierda; se pierde la relación comercio
  frente al instituto y los IDs de `target_response`/merge son inconsistentes.
  A1 además sobreafirma certeza y pierde detalles del instituto.
- **Freeze:** E3 permanece ranking terminal real, sin seleccionar otra ronda ni
  abrir GT. Evidencia en `results/generated/dialogue-vpr-a3-h27-audit-v1/`;
  freeze `644da41b748e23a5d6f4bb68c98dfb92c67951e89607007d26d22d0877dba5ff`,
  manifest `6fa97bf2b8b4e52b6ccbb156096f9b8116681c591904594323cf43f11906c1cd`.
- **Bloqueo:** H29 queda `NOT_PREPARED_DUE_TO_H27_P0`; su solicitud congelada
  continúa pending y no se creó copia operativa. H27 no puede reiniciarse.
- **Próximo paso:** decisión metodológica expresa sobre la continuidad de A3 ante
  P0 semántico. No modificar automáticamente parser/selector ni preparar H29.

### 2026-11-11 — DIALOGUE-ADAPTIVE-P0-REMEDIATION-V3-01

- **Tarea:** una única remediación P0 aislada, sin alterar v2 ni continuar su
  cohorte.
- **Causa raíz:** v2 trata la dirección opuesta como enriquecimiento, no reconoce
  instituto/relación copulativa y persiste IDs locales antes de renumerarlos.
- **Resultado:** `IMPLEMENTED`, `CPU_VALIDATED`, `NOT_AUTHORIZED`. Parser
  `deterministic-structured-answer-v3`, política propuesta
  `post-final-answer-retrieval-v3` y ejecutor paralelo materializan referencias
  antes de persistir, sustituyen una dirección solo con corrección inequívoca y
  conservan `commercial in_front_of institute` con antecedente único.
- **Evidencia:** replay H27 deja comercio-derecha inactivo, comercio-izquierda
  activo y relación preservada; 41 tests Python, 35 Node, build y comprobaciones
  estáticas PASS. Bundle:
  `results/generated/dialogue-vpr-adaptive-p0-remediation-v3/`, manifest
  `ed28f9136f858413ddff0f011289f2252176a63c04ea160fe2905efb463ac261`.
- **Integridad:** sesiones, parser, selector, ejecutor, política, autorizaciones,
  rankings y freezes v2 byte-idénticos. Cero modelos, sesiones, GT, VLM o apertura
  H38–H61.
- **Continuidad:** cohorte A3-v2 interrumpida tras H27; autorizaciones v2 H29–H37
  no son reutilizables. v3 requeriría protocolo, cohorte y autorizaciones nuevas;
  máximo propuesto para seis consultas: 24 Qwen + 24 CT2L. DialogueVPR original
  permanece como fallback de coste cero y menor complejidad.
- **Próximo paso:** revisión metodológica del protocolo v3 propuesto. No activar,
  seleccionar cohorte ni crear autorizaciones automáticamente.

### 2026-11-11 — DIALOGUE-V3-FUNCTIONAL-H27-PREP-01

- **Tarea:** preparar una única validación funcional dirigida H27-v3 antes de
  decidir cualquier cohorte.
- **Resultado:** `PREPARED_NOT_AUTHORIZED_NOT_EXECUTED`. API, servicio y frontend
  registran `post-final-answer-retrieval-v3`, `AdaptiveDialogueExecutorV3`, parser
  v3 y contratos de sesión públicos v3 sin sustituir v2. Los workers reales se
  heredan, pero no se ejecutaron.
- **Selección:** H27 development por ser el caso que motivó la remediación; no
  selecciona configuración, no es independiente y H38–H61 sigue sellado.
- **Criterios:** integridad mecánica, referencias persistentes, incertidumbre,
  correcciones y relaciones ejercitadas naturalmente, ES/EN fieles y ranking
  terminal real. Capacidades no aparecidas se registran
  `NOT_NATURALLY_EXERCISED`, no validadas.
- **Presupuesto:** una sesión, máximo 3 preguntas, 4 Qwen, 4 CT2L, cero retries,
  `stable-swap-v2`, sin GT/VLM/H38–H61 y consumo único.
- **Validación:** 44 tests Python, 36 Node, build, sintaxis y contratos PASS;
  catálogo/Chromium muestran H27-v3 pending con activos correctos e Inicio
  deshabilitado. Cero modelos y sesiones.
- **Evidencia:**
  `results/generated/dialogue-vpr-adaptive-v3-functional-validation-v1/`,
  manifest `a8296a5fdaa19d590aba20b2b23e1a8e7cf57bae9506ccf88f746162541e4ee8`.
- **Próximo paso:** revisión y autorización expresa de esta única solicitud. No
  aprobar, ejecutar ni iniciar una cohorte automáticamente.

### 2026-11-11 — DIALOGUE-V3-FUNCTIONAL-H27-RESET-02

- **Tarea:** preservar el primer intento funcional H27-v3 fallido y preparar un
  reinicio limpio sin reutilizar su autorización.
- **Fallo anterior:** autorización consumida y sesión
  `9be449b61d8f43f1925c13a2ec3037847dda489938c8fea7df7b33adca788adb`
  congelada como `runtime_error_no_retry`. E0 terminó; el gate previo a Qwen del
  segundo turno bloqueó por Ollama `qwen3.8:latest` residente y `pswpin=35`.
- **Resultado:** nuevo ID `X-DIALOGUE-V3-FUNCTIONAL-H27-02` y autorización
  `atlas-dialogue-v3-functional-h27-02`, ambos independientes. Estado
  `BLOCKED_EXTERNAL_GPU_PROCESS_PENDING_AUTHORIZATION`; no se creó sesión ni se
  ejecutaron modelos durante el reset.
- **Evidencia:** `results/generated/dialogue-vpr-adaptive-v3-functional-h27-reset-02/`,
  manifest `ae074f17d133dd8956a880971ca47e41e1ba4ac829c1be8a4309cd27505bc6fa`,
  request pending `9c3b7d53a8ae0841e06ceadc03992ade8d8b561ec2bf6e6ca8dc7c1c19ff9364`.
- **Bloqueo actual:** PID externo 3948401, `/usr/lib/ollama/llama-server`, 36.271
  MiB; no detener ni modificar. El MVP muestra solo `-02` pending con Inicio
  deshabilitado.
- **Próximo paso:** cuando Ollama/GPU queden libres, repetir `stable-swap-v2` y
  solicitar aprobación expresa de `-02`; no reutilizar `-01`.

### 2026-11-12 — DIALOGUE-V3-FUNCTIONAL-H27-02-AUDIT-01

- **Tarea:** auditoría final mecánica y semántica de la única validación funcional
  H27-v3-02, congelada antes de GT.
- **Mecánica:** `PASS`. Sesión
  `816815ee9ad771b1681025f145d08c46ad8f30494f14c9f3c07a970bb0db9acc`,
  tres preguntas/respuestas, tres Qwen y tres CT2L, cero retries, sin Q4, seis
  gates/supervisores válidos y tres rankings exhaustivos de 253 candidatos. El
  ranking terminal real es el físico 2, lógico E3.
- **Semántica:** `BLOCKED_SEMANTIC_P0`. La respuesta natural del turno 2 sitúa el
  espacio peatonal en la entrada del instituto previo; v3 crea un instituto
  duplicado, no enlaza el antecedente y deja `relations=[]`. `target_response`
  mantiene además certeza asserted frente a observación incierta (P1).
- **Cobertura:** corrección direccional y supersesión no aparecieron naturalmente,
  por lo que quedan `NOT_NATURALLY_EXERCISED`. IDs globales, ausencia de
  contradicción activa y fidelidad EN respecto de ES sí pasan.
- **Freeze:** sin GT ni métricas, sin reselección de ronda. Evidencia en
  `results/generated/dialogue-vpr-adaptive-v3-h27-02-audit-v1/`; freeze
  `c6df537338b7c242692cec5af1e553e309cd871d3c354b3886c1eeca99ca1936`,
  manifest `e890c29f32a31206ba0e419e3ddfce605ec08d469664373711cc236482d9b0fa`.
- **Decisión recomendada:** no abrir una cohorte prospectiva v3 ni otra iteración
  de parser. Para cerrar el TFG, detener el desarrollo adaptativo y conservar
  DialogueVPR original como baseline/configuración principal, salvo nueva
  decisión metodológica expresa.
- **Próximo paso:** cerrar documentalmente DialogueVPR y retomar el siguiente hito
  ya aprobado del ROADMAP; no ejecutar automáticamente ninguna campaña.

### 2026-11-12 — DIALOGUEVPR-FINAL-CLOSURE-01

- **Tarea:** cerrar formalmente el linaje adaptativo, auditar la arquitectura real
  del original y restaurarlo como configuración principal antes de VLM.
- **Adaptativo:** `CLOSED_BLOCKED_SEMANTIC_P0`. v1/v2/v3 se conservan como
  prototipos reproducibles; no v4, nuevas cohortes o autorizaciones. La envolvente
  usa `ATLAS_DIALOGUE_ADAPTIVE_ENABLED=false`, oculta filas adaptativas y rechaza
  inicios antes de sesión/modelos, sin borrar código o resultados.
- **Original:** `IMPLEMENTED`, `TESTED`, `EVALUATED_DEVELOPMENT`, configuración
  principal/baseline. Qwen transforma ES→EN; CT2L recupera 253 candidatos; Top-20
  se agrupa a 75 m; F3 selecciona preguntas cerradas; las respuestas se reducen
  principalmente a polaridad de la familia. Máximo real 3 preguntas y 3+3; la
  última respuesta no genera retrieval.
- **Evaluación A0/A1:** Recall@5 0/7→1/7, Recall@10 1/7→1/7, Top-1 medio
  449,768→442,672 m y GeoRecall@10(100 m) 4/7→3/7. No hay mejora uniforme; cámara
  Mapillary proxy, n=7 development, H31 con hueco exacto de catálogo.
- **MVP:** 53 tests Python, 36 Node, build, sintaxis, Compose y Chromium PASS;
  original seleccionado, adaptativo visible como cerrado, MapLibre/PMTiles ready,
  cero modelos/sesiones nuevas.
- **Evidencia:** `results/generated/dialogue-vpr-adaptive-final-closure-v1/`,
  manifest `ed3f32ef6db5decdaec49ab5606e46eb69430f24d24661187e1bd30af73f4a7c`.
- **Limitación:** original admite texto libre sintácticamente, pero su parser no
  comprende lenguaje libre general, múltiples observaciones, direcciones o
  relaciones. Se mantiene por estabilidad y menor complejidad, no por superioridad
  geográfica demostrada.
- **Próximo paso:** preparar/revisar autorización y runner de la matriz congelada
  de 48 condiciones longitud × transformación. No ejecutar automáticamente ni
  integrar VLM antes de cerrar ese hito textual.

### 2026-11-12 — DIALOGUEVPR-FREETEXT-V1-DESIGN-01

- **Tarea:** implementar una última variante aislada de diálogo literal y preparar
  un piloto H27 separado de la matriz textual.
- **Resultado:** `IMPLEMENTED_CPU_VALIDATED_NOT_INTEGRATED_NOT_AUTHORIZED`.
  FreeText-v1 conserva descripción y Q/A byte-exactas en orden, usa un prompt
  Qwen específico y ejecuta E0–E3 con retrieval exhaustivo; no importa parser
  semántico ni crea claims/observaciones/relaciones locales.
- **Preguntas:** presencia/observabilidad F3 positiva, orientación solo desde span
  humano, relación abierta solo entre entidades humanas con soporte individual,
  y preguntas de rasgo/proximidad cualitativa condicionadas. Intersección,
  curvatura y final de calle quedan auditadas y descartadas sin topología/LOS.
- **Piloto:** H27 four-way A0/A1/A2/A3. A0 y A1 oficiales son reutilizables y
  coinciden; A2 v3 es reutilizable pero `BLOCKED_SEMANTIC_P0`; A3 FreeText queda
  pending. Comparación descriptiva development, no causal ni independiente.
- **Matriz de 48:** permanece separada, hash `cfd54ee9…`; estudia longitud ×
  transformación sin diálogo. Presupuesto estático correcto 24 Qwen + 48 CT2L;
  la autorización histórica 24 sesiones 3+3 debe sustituirse antes de ejecutar.
- **Validación:** 59 tests Python, 37 Node, build, sintaxis, contratos, Compose y
  Chromium PASS; POST real bloqueado con 503, cero modelos/sesiones.
- **Evidencia:** `results/generated/dialogue-vpr-freetext-v1-h27-comparison-design/`,
  manifest `8f7d9d5f36910ecef2105ed698e2b5a92890ce751b3bb09640145353de361c01`.
- **Próximo paso:** revisar integración de servicio/ruta persistente y autorización
  independiente del único H27 A3. No aprobar ni ejecutar automáticamente.

### 2026-11-12 — DIALOGUEVPR-FREETEXT-V1-INTEGRATION-01

- **Tarea:** integrar FreeText-v1 en backend/UI como servicio aislado y preparar
  H27 sin autorizar ni ejecutar.
- **Resultado:** `INTEGRATED_CPU_VALIDATED_PENDING_OPERATOR_AUTHORIZATION`.
  Namespace API propio, autorización/consumo único, persistencia hashada,
  recuperación GET, SSE observado, snapshots Top-10 E0–E3 e interfaz con
  transcript literal y mapa. Original/adaptativos no cambian semánticamente.
- **Seguridad:** servicio deshabilitable, pending bloquea antes de sesión/modelo,
  lock global + filesystem, respuesta persistida antes de transición, rankings
  privados de 253 validados y cero retries. Workers efímeros secuenciales con
  `stable-swap-v2` antes de cada carga.
- **Pruebas:** 62 Python, 39 Node, build, sintaxis, contratos, Compose, API/SSE y
  Chromium PASS. Catálogo/imagen H27 correctos, POST 503, root de sesiones vacío,
  original principal, adaptativo cerrado y FreeText pending/deshabilitado.
- **Recursos:** preflight informativo PASS, RAM mínima 101,56 GB, PSI/deltas 0,
  GPU/Ollama vacíos; swap libre mínima ~340 KB, riesgo residual que exige repetir
  gate antes de cada carga.
- **Evidencia:** diseño
  `results/generated/dialogue-vpr-freetext-v1-h27-comparison-design/`, manifest
  `e35953e33481db8e5cd33cc51ae4e225f9e0b70acd81820f25f4fe30dcb9c891`;
  integración `results/generated/dialogue-vpr-freetext-v1-h27-integration-v1/`,
  manifest `3d2c0cb88e90a1cb4bd4a81321819d1156457c8955a06bd9528553d66da2a1e7`.
- **Próximo paso:** revisión de recursos y aprobación explícita de una copia
  operativa del único piloto H27. No iniciar automáticamente ni extender a otras
  consultas.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-H27-AUTH-PREFLIGHT-01

- **Tarea:** revisar recursos y autorización operativa del único piloto H27 sin
  aprobar, consumir o ejecutar.
- **Resultado:** `H27_FREETEXT_READY_FOR_EXPLICIT_OPERATOR_APPROVAL`. Worktree,
  manifests, plan, imagen y sesión ausente verificados; copia operativa pending
  reemitida con identidad runtime base completa, sin modificar el request padre.
- **Recursos:** `stable-swap-v2` informativo PASS: RAM mínima 101,58 GB,
  variación 48,24 MB, PSI/deltas 0, GPU/Ollama vacíos. Swap libre mínima ~340 KB,
  riesgo residual crítico; repetir gate antes de aprobar y cada carga.
- **MVP:** API/frontend healthy, catálogo H27 pending, imagen/hash correctos, SSE
  conectado, POST 503 antes de sesión/modelos, root FreeText vacío; Chromium
  muestra panel pending/deshabilitado, original principal y MapLibre ready.
- **Autorización:** padre `7dd63497…`; copia operativa pending `4eeb2c41…`,
  máximo 3 preguntas/4+4, cero retries, consumo único y sin GT/VLM/H38–H61.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-h27-authorization-preflight-v1/`,
  manifest `e37000fadc4ae82bd20322b7e61f5d08ed46ea174cb0ab58164a0eebea375f77`.
- **Próximo paso:** aprobación explícita del operador sobre una nueva copia
  `approved=true` con UTC real. No habilitar ni iniciar automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-H27-JSON-INCIDENT-01

- **Tarea:** diagnosticar respuesta no JSON tras el inicio manual sin repetir una
  operación irreversible.
- **Clasificación:** caso E. Backend consumió autorización, creó sesión, ejecutó
  Qwen+CT2L E0 y persistió Q1; Nginx aplicó timeout genérico 120 s a
  `/dialogue-freetext/` y devolvió HTML 504 antes de la cabecera JSON. Frontend
  intentó `response.json()` y perdió el `session_id` local.
- **Sesión recuperada:** `dialogue-freetext-b23259ca-4213-46ef-b301-588553d9e47b`,
  `awaiting_answer`, E0 completo/253 candidatos, Q1 pendiente, hash contractual
  `b2c7ac88c5f39c93f39260eabd5b3beb294ff1cd7ac534b8f11520d2297142da`.
- **Corrección:** timeout Nginx específico 900 s; errores HTML/502–504 se marcan
  `UPSTREAM_RESPONSE_LOST`; reconciliación pilot→session_id→GET sin segundo POST;
  recarga recupera desde `pilot.session_id` aun sin localStorage.
- **Validación:** 22 Python, 41 Node, build y Compose PASS; Chromium limpio
  recupera E0/Q1 y crea puntero local sin POST. Cero modelos/sesiones nuevas en
  auditoría.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-h27-json-error-audit-v1/`.
- **Próximo paso:** continuar manualmente la sesión existente con A1; no reiniciar,
  reautorizar ni repetir Inicio. Si falla reconciliación, detener y auditar.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-H27-FOUR-WAY-EVAL-01

- **Tarea:** congelar la sesión terminal FreeText, auditar ES→EN sin GT y evaluar
  H27 A0/A1/A2/A3 solo después del freeze.
- **Mecánica:** `PASS`. Sesión
  `208a50877e42d69384185d90b1ca1fae935843aef536479741b69fcbf0f4950a`,
  tres preguntas/respuestas, E0–E3, cuatro Qwen y cuatro CT2L, cero retries,
  8/8 gates/supervisores y cuatro rankings de 253 candidatos. Terminal E3
  `3d55e2a9223fb396e4dcb7d670ce9ceb4029c40e23d82b659b7d94e7b2d6d25d`.
- **Semántica:** E0 fiel; E1/E2 con pérdidas/alteraciones; E3 no supera fidelidad
  estricta porque Qwen cambia «en frente mío» por «in front of the store»,
  introduciendo una relación monumento–comercio no expresada. Negación y
  correcciones no ejercitadas.
- **Geografía H27 development:** A0/A1 rank 47, A2 rank 43, A3 rank 3; A3 logra
  Recall@5/@10, Top-1 63,896 m y mínimo Top-10 23,216 m frente a 93,040 m de
  A0/A1. Mejora observada en n=1 Mapillary proxy, no causal ni generalizable.
- **Freeze:** pre-GT
  `a08b1e0cd7c2cd05def54e0165e4a95dff42de7254578d6ee30a62729c612dd5`,
  manifest freeze `a9a01b7db0f020d1dcf4ed8a1d2de0076275c9924fbb09f28d4f85b6bd7f5f75`.
  Evaluación final en
  `results/generated/dialogue-vpr-freetext-h27-four-way-evaluation-v1/`, manifest
  `2dcf4d1213499608df4bdefaa6acf3b833457daeb9a21ac155a6babfe658d679`.
- **Decisión:** `STOP_FREETEXT_NO_EXTENSION`. La mejora geográfica del único caso
  no compensa el fallo semántico E3; no extender automáticamente a otras consultas.
- **Próximo paso:** retomar la matriz textual independiente de 48 condiciones,
  previa autorización estática correcta; no ejecutar automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-SEMANTIC-DESIGN-01

- **Tarea:** diseñar una alternativa v2 centrada en fidelidad semántica, sin
  nuevas inferencias ni cambios en FreeText-v1.
- **Resultado:** `FREETEXT_V2_SEMANTIC_DESIGN_CPU_VALIDATED_PENDING_REAL_EVALUATION`.
  Se elige arquitectura A+C: prompt espacial estricto + verificador bilingüe
  determinista fail-closed antes de CT2L. Se descarta por ahora una IR persistente
  para no reintroducir parser/coreferencia/merge del adaptativo.
- **Verificador:** invariantes con spans para entidades/nombres, sujeto/predicado,
  marco/referente, negación, incertidumbre, cuantificadores, distancias y
  correcciones. Resultado `pass/fail/unknown`; revisión humana siempre obligatoria,
  `unknown` nunca autoaprueba y `pass` no afirma equivalencia completa.
- **Evidencia CPU:** 15 tests v1/v2/servicio PASS; diez casos solicitados más
  mutaciones de referente, incertidumbre y cuantificador. El defecto H27 E3
  congelado se detecta como fallo sin GT/rankings. Cero modelos/sesiones.
- **Planes:** comparación real v1/v2 futura en development excluyendo H27 de
  selección cuantitativa; matriz de 48 estática intacta; evaluación interactiva
  separada con respuestas humanas frescas. H38–H61 sellado.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-semantic-design-v1/`, manifest
  `bc47696a6f14b8c9e519b09ec2e1f87a82bf25bcdc5f04a403aa1d007f58a0d1`.
- **Próximo paso:** revisión metodológica y preparación de una autorización real
  v1/v2 semántica sobre development. No integrar v2, ejecutar modelos ni aprobar
  experimentos automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-SEMANTIC-PILOT-PREP-01

- **Tarea:** congelar un piloto pareado Qwen3-8B v1/v2 centrado exclusivamente en
  fidelidad semántica, sin CT2L, GT ni nuevas sesiones.
- **Dataset:** 12 entradas fijas y ordenadas: 10 textos humanos development fuera
  de H27 (tres descripciones oficiales y siete respuestas/transcripts) y dos
  controles sintéticos declarados para corrección/distancia. H27 excluido;
  H38–H61 sellado; hashes y procedencia por registro.
- **Protocolo:** mismo transcript por brazo, prompts v1/v2 hashados, generación
  determinista, orden contrabalanceado por hash, revisión ciega A/B y clave
  sellada. Verificador `pass/fail/unknown` con spans; siempre revisión humana,
  sin reparación ni retry.
- **Presupuesto:** exactamente 24 llamadas Qwen (12+12), máximo cuatro cargas
  secuenciales, cero CT2L/VLM/retries y `stable-swap-v2` antes de cada carga.
- **Validación:** 16 tests CPU PASS; dataset/manifests y regeneración
  deterministas; sesiones, FreeText-v1 y matriz de 48 byte-idénticos; cero
  modelos/autorizaciones consumidas.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-semantic-pilot-preparation-v1/`,
  manifest `84a178814e0461908a0a2d39251ceb7868daf360723c46ce92d8660857fcc935`,
  autorización pending `39802bc7ca77b3da390e756dba8514bce3fd808aac98dbdb172baf82145ef3d7`.
- **Próximo paso:** revisión del dataset/cegado/umbrales y autorización explícita.
  No ejecutar ni implementar continuación automática.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-SEMANTIC-EXEC-FREEZE-01

- **Tarea:** auditar y congelar runner/schedule/cegado/decisión antes de solicitar
  autorización adicional, sin ejecutar Qwen.
- **Hallazgo:** el criterio original `/12` contradecía la exclusión decisoria de
  dos controles sintéticos. Se congela población primaria de 10 humanos,
  manteniendo umbrales absolutos v2≥4 y v1≤1; sintéticos separados, sin evidencia
  positiva y con veto solo ante regresión crítica exclusiva de v2. Se declara
  dependencia por query/session y sensibilidad agrupada.
- **Freeze técnico:** schedule exacto de 24 intentos/4 cargas, 12 por brazo,
  orden intrapareja congelado; runner `validate-only` y verificador hashados;
  paquete ciego sin HXX/brazos y clave A/B en subdirectorio sellado.
- **Estado:** `SEMANTIC_PILOT_FROZEN_AWAITING_OPERATOR_APPROVAL`. Worker real de
  grupo y revisores aún bloqueantes; autorización operativa pending, 0 llamadas,
  cargas o reservas.
- **Recursos:** preflight informativo PASS: RAM mínima 100,67 GB, variación
  29,42 MB, PSI/deltas 0, GPU/Ollama vacíos; swap libre ~348 KB, repetir gate.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-semantic-pilot-v1/`, manifest
  `7c0a032964a2bef92f826a455a596f750e826b48c4b8428a5e1686b7015d4459`,
  autorización pending `bf9b148101468149f2292151a342cbda3a120fc6af76e26a100c623cacfc6552`.
- **Próximo paso:** implementar/congelar worker real de grupo, asignar revisores y
  solicitar aprobación adicional explícita. No ejecutar automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-SEMANTIC-OPERATIONAL-01

- **Tarea:** cerrar bloqueos técnicos de ejecución sin consumir autorización ni
  ejecutar inferencias.
- **Implementación:** worker Qwen por grupo, ledger atómico de intento único,
  supervisor de process group, consumo global no reutilizable y gate
  `stable-swap-v2` antes de cada una de las cuatro cargas.
- **Semántica:** 24 generaciones máximas, cero retries; reservas sin terminal
  verificable quedan `uncertain` y nunca vuelven a `pending`.
- **Validación CPU:** 39 tests y 2 subtests PASS; `py_compile` y
  `git diff --check` PASS. Cero modelos, sesiones o autorizaciones consumidas.
- **Revisión:** dos slots independientes pendientes; una revisión individual es
  posible, sin acuerdo interevaluador y con resultado preliminar para ese criterio.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-semantic-pilot-operational-v1/`.
- **Estado:** `FREETEXT_V2_SEMANTIC_PILOT_OPERATIONAL_READY_PENDING_APPROVAL`.
- **Próximo paso:** revisión humana del paquete y aprobación explícita mediante
  copia inmutable de la autorización. No ejecutar automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-SEMANTIC-EXECUTION-01

- **Autorización:** confirmación explícita del operador; copia aprobada inmutable
  SHA-256 `1bb779f65b948068088e6a4f8c9903eeaadb7b7d71473ac3974129abee0448d0`.
  El request pending original conserva SHA-256 `90effed4ad16aec90437b5ae96ce1e0b5c439bfc17ddec5e1aad3d0db36eab20`.
- **Ejecución:** 24/24 generaciones reales completadas, 12 por brazo, cuatro
  cargas, cero retries, fallos o estados inciertos. Cero CT2L, VLM, sesiones,
  GT y matriz de 48.
- **Recursos:** cuatro gates `stable-swap-v2` PASS; RAM disponible mínima
  100.361.912.320 bytes, deltas bloqueantes 0, GPU/Ollama vacíos. Swap libre
  mínima 348.160 bytes; riesgo residual conservado.
- **Cegado:** 12 pares A/B materializados mediante finalizador custodial; clave no
  expuesta a revisores ni utilizada para interpretación. Revisores R1/R2 siguen
  pendientes y no se declara ganador.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-semantic-pilot-execution-v1/`,
  manifest SHA-256 `f25a6f0434bc4986abdb909543e7ebc40ccb43d0305921f95f5ba8f1f89415ce`.
- **Estado:** `FREETEXT_V2_SEMANTIC_PILOT_EXECUTED_AWAITING_BLIND_REVIEW`.
- **Próximo paso:** asignar uno o preferentemente dos revisores reales y congelar
  sus evaluaciones antes de descegar. No abrir la clave ni decidir automáticamente.

### 2026-11-13 — DIALOGUEVPR-FREETEXT-V2-BLIND-REVIEW-UI-01

- **Tarea:** preparar interfaz local independiente para revisión humana ciega de
  P001-P012, sin modelos, GT, verificador visible ni descegado.
- **Interfaz:** texto español y salidas A/B simétricas; ocho dimensiones 0-2 por
  salida, errores críticos, preferencia, observaciones, navegación y autosave
  aislado por fuente/slot/revisor. Exportación JSON solo tras completar 12 casos.
- **Persistencia:** validador CPU y congelación inmutable por slot R1/R2; no existe
  todavía `reviews/` ni se han creado evaluaciones ficticias reales.
- **Pruebas:** Node 4/4, Python 3/3 y Chromium CDP PASS en imagen local con red
  desactivada y montaje read-only exclusivo del bundle.
- **Evidencia:**
  `results/generated/dialogue-vpr-freetext-v2-blind-review-v1/`.
- **Estado:** `FREETEXT_V2_BLIND_REVIEW_UI_READY_AWAITING_HUMAN_REVIEW`.
- **Próximo paso:** configurar R1 y opcionalmente R2 reales, completar y congelar
  sus exportaciones. No descegar ni calcular ganador automáticamente.

## Checklist de cierre global

- [x] CT2L y galerías Madrid cerrados técnicamente.
- [x] Qwen3-8B y `en_cartographic` implementados y probados en development.
- [x] Piloto DialogueVPR literal completado y evaluado exploratoriamente.
- [x] VLM implementado y evaluado en development.
- [x] Piloto DialogueVPR adaptativo v2 auditado y congelado funcionalmente.
- [ ] Comparación completa de longitud × transformación ejecutada y congelada.
- [ ] Matriz de ablaciones final congelada.
- [ ] Dataset independiente elegible.
- [ ] Evaluación one-shot completada.
- [ ] Reproducibilidad final auditada.
- [ ] Memoria LaTeX completa y compilada limpiamente.
- [ ] Normativa y expediente administrativo verificados.
- [ ] Entrega, presentación y defensa preparadas.
### 2026-11-13 — DIALOGUEVPR-THREE-VARIANTS-THREE-LENGTHS-DESIGN-01

- **Cierre semántico:** `SEMANTIC_PILOT_COMPLETED_HUMAN_REVIEW_WAIVED`; 24/24
  generaciones, cero fallos/retries, verificador disponible, sin puntuaciones
  humanas, ganador ni equivalencia demostrada.
- **Auditoría:** v1 está integrado interactivamente; v2 existe como prompt y
  verificador batch, no como flujo CT2L interactivo; `en_cartographic` es una
  transformación sin diálogo separada.
- **Matriz:** baseline 8×3=24 rankings; replay FreeText sobre siete consultas,
  3 longitudes, 2 prompts y E0…Et=114 rankings. Total 138 físicos, 66 terminales.
- **Presupuesto:** máximo 138 Qwen y 138 CT2L; seis outputs Qwen largos son solo
  candidatos a cache tras identidad exacta; cero rankings reutilizados asumidos.
- **Metodología:** GT solo post-freeze; H38-H61 sellado; replay no se presenta
  como interacción real ni baseline-vs-FreeText como efecto causal de prompt.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-design-v1/`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_DESIGN_READY_PENDING_AUTHORIZATION`.
- **Próximo paso:** decidir cache hits, etapas intermedias, replay corta/media y
  política ante fallos semánticos; después implementar/congelar workers batch. No
  ejecutar automáticamente.
### 2026-11-13 — DIALOGUEVPR-THREE-VARIANTS-THREE-LENGTHS-OPERATIONAL-01

- **Tarea:** materializar infraestructura batch sin ejecutar modelos ni GT.
- **Schedule:** 138 tareas deterministas, 24 baseline, 57 v1 y 57 v2; cuatro
  grupos/cargas de 24, 54, 54 y 138 tareas.
- **Caché:** seis E0 largos H29/H31/H36 pasan identidad completa y quedan
  `VERIFIED_REUSABLE`; máximo 132 Qwen nuevas y 138 CT2L.
- **Workers/ledger:** Qwen por brazo y CT2L residente batch; raw antes de
  validación; ledger inmutable `PLANNED→RESERVED→terminal`; cero retry; fallos
  semánticos etiquetados y no bloqueantes según decisión experimental.
- **Recursos:** `stable-swap-v2` antes de cada una de cuatro cargas; gate histórico
  no reutilizable y swap libre crítica como riesgo pendiente.
- **Validación:** 10 tests CPU PASS, `py_compile` y `git diff --check` PASS;
  validate-only sin modelos, reservas, ledger ni consumo.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-operational-v1/`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_OPERATIONAL_READY_PENDING_AUTHORIZATION`.
- **Próximo paso:** revisión del schedule/hashes/riesgo y creación de autorización
  aprobada inmutable. No ejecutar inferencias automáticamente.
### 2026-11-13 — DIALOGUEVPR-THREE-VARIANTS-THREE-LENGTHS-AUTHORIZATION-01

- **Decisión:** operador `operator-local` aprueba explícitamente la campaña exacta
  solo para dejarla preparada; no autoriza ejecución automática en este turno.
- **Autorización:** copia inmutable
  `results/generated/dialogue-vpr-three-variants-three-lengths-authorization-approved-v1.json`,
  SHA-256 `e15bf7576974670907985700e643882970ee17d00726fc4e7a1530ae0054bfa1`.
- **Presupuesto:** 138 tareas lógicas, seis cachés Qwen, máximo 132 Qwen nuevas,
  138 CT2L/rankings de 253 candidatos, cuatro cargas y cero retries/VLM/sesiones.
- **Controles:** schedule y código operacional hashados; GT prohibido, H38-H61
  sellado, `stable-swap-v2` antes de cada carga y parada fail-closed.
- **Estado:** `consumed=false`; no existe consumo, ledger ni run; cero modelos
  cargados o workers ejecutados.
- **Estado global:** `THREE_VARIANTS_THREE_LENGTHS_AUTHORIZED_AWAITING_EXECUTION`.
- **Próximo paso:** una orden posterior separada puede iniciar el comando congelado.
  No iniciar automáticamente.
### 2026-11-13 — DIALOGUEVPR-THREE-VARIANTS-EXECUTION-PREFLIGHT-BLOCKED-01

- **Solicitud:** ejecutar una única vez la campaña autorizada de 138 tareas.
- **Checks PASS:** autorización/schedule/código/caché 6/6, run/ledger/consumo
  ausentes, rutas de pesos/config/checkpoint presentes, GPU sin procesos y Ollama
  vacío. Swap libre informativa 983.040 bytes; gates reales no iniciados.
- **Bloqueo:** el entorno fijado declara `.venv-cvgtext/bin/python`, pero ese
  intérprete no existe. El preflight contractual termina con
  `CT2LEnvironmentError: intérprete CT2L ausente o fuera del entorno fijado` antes
  de importar Torch/CLIP o inicializar CUDA.
- **Acción:** campaña detenida antes del comando autorizado. Autorización sigue
  `consumed=false`; cero ledger, reservas, Qwen, CT2L, VLM o retries.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-execution-preflight-blocked-v1.json`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_AUTHORIZED_BLOCKED_BEFORE_EXECUTION`.
- **Próximo paso:** restaurar exactamente el entorno CT2L fijado y repetir todo el
  preflight. No cambiar intérprete ni crear entorno automáticamente sin orden.
### 2026-11-13 — CT2L-ISOLATED-ENVIRONMENT-RESTORATION-01

- **Autorización específica:** copia local de 4,5 GiB aprobada tras auditar disco,
  cachés, versiones y fuente; cero descargas de red.
- **Origen:** virtualenv contractual verificado del checkout original copiado al
  worktree aislado; CVG-Text clonado limpiamente desde su object store local en
  commit `6910d274...`. Las fuentes no se modificaron ni se usan directamente.
- **Entorno:** `.venv-cvgtext/bin/python`, Python 3.12.3; Torch 2.11.0+cu130,
  torchvision 0.26.0+cu130, NumPy 1.26.4, Pillow 12.3.0, CLIP 1.0, ftfy 6.3.1,
  regex 2026.9.29 y tqdm 4.70.1. Procedencia CLIP PEP 610/commit PASS.
- **Validación:** preflight contractual `CT2L_ISOLATED_ENV_CPU_PASS`; CUDA 13.0,
  GB10 capability 12.1 e imports PASS sin cargar modelos; matriz y workers
  validate-only PASS, sin reservas o consumo.
- **Disco:** 4.890.210.304 bytes consumidos; 38.738.599.936 bytes disponibles,
  filesystem al 96 %. Riesgo de capacidad pendiente.
- **Condición operativa:** el comando futuro debe invocarse con
  `.venv-cvgtext/bin/python`; `python` de la shell apunta a un entorno ajeno sin
  CLIP. No se modifican runner ni hashes autorizados.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-environment-restoration-v1.json`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_ENVIRONMENT_RESTORED_READY_FOR_EXECUTION`.
- **Próximo paso:** repetir recursos/gates e iniciar la campaña solo mediante una
  orden separada. No consumir automáticamente.
### 2026-11-13 — THREE-VARIANTS-EXECUTION-FAILED-NO-RETRY-01

- **Disco:** 38,736 GB libres y 56,8 M inodos; estimación conservadora <4 GiB
  para campaña/temporales más margen intocable de 16 GiB. Escritura, `fsync` y
  publicación por hardlink PASS.
- **Preflight:** autorización/schedule/código/cache 6/6, entorno CT2L, pesos,
  GPU/Ollama y dependencias PASS. Swap libre 147.456 bytes; gate real 1 PASS con
  RAM mínima 101,30 GB, PSI/deltas swap/reclaim/OOM 0.
- **Ejecución:** autorización consumida una vez. La primera carga Qwen baseline
  falló en `AutoTokenizer.from_pretrained` antes de pesos y antes de reservar una
  tarea: incompatibilidad `tokenizers` al leer `tokenizer.json` (`ModelWrapper`,
  línea 757479). No se reintentó.
- **Ledger:** seis cachés Qwen `COMPLETED`; 132 Qwen nuevas y 138 CT2L siguen
  `PLANNED`; cero `RESERVED`, `FAILED` o `UNCERTAIN`, cero rankings.
- **Conteos:** 0 inferencias Qwen nuevas, 0 CT2L, 0 rankings/filas, una carga
  intentada, un gate PASS, cero retries/VLM/sesiones/GT.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-execution-v1/`,
  manifest parcial SHA-256
  `8585276df76d4d595789cc4fd485837ca1eccdd6a703a59141e4160d77144f01`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_EXECUTION_FAILED_NO_RETRY`.
- **Próximo paso:** auditar compatibilidad Qwen/tokenizers y diseñar una nueva
  autorización; la autorización consumida no permite reanudar ni repetir.
### 2026-11-13 — THREE-VARIANTS-DUAL-RUNTIME-RECOVERY-01

- **Causa raíz:** v1 usó `.venv-cvgtext` para Qwen; Transformers 4.44.2 /
  Tokenizers 0.19.1 no parsean el tokenizer Qwen actual. Falló antes de pesos y
  reservas; autorización v1 consumida y no reutilizable.
- **Qwen candidato:** `/home/dataai/Projects/vllm-docker/.venv/bin/python`, Python
  3.12.3, Transformers 5.9.0, Tokenizers 0.22.2 y stack de
  `requirements-f52-qwen.txt`. Compatibilidad estática + evidencia histórica;
  ruta histórica exacta no demostrada. Entorno externo solo lectura.
- **CT2L:** `.venv-cvgtext/bin/python` permanece contractual e intacto.
- **Cambio:** nuevo preflight y orquestador sucesor exigen dos entrypoints
  explícitos y distintos; workers/prompts/schedule permanecen sin cambios.
- **Campaña v2:** run-root nuevo, autorización nueva pending, 138 tareas, seis
  cachés, máximo 132 Qwen/138 CT2L, cuatro cargas y cero retries. Se declara nueva
  campaña autorizable, no retry oculto.
- **Validación:** 15 tests, `py_compile`, `git diff --check`, preflight dual y
  validate-only sucesor PASS; tokenizer/modelos no cargados, cero ledger/consumo.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-recovery-v1/`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_RECOVERY_READY_PENDING_AUTHORIZATION`.
- **Próximo paso:** revisión y aprobación explícita de la autorización sucesora.
  No ejecutar ni abrir tokenizer automáticamente.
### 2026-11-13 — THREE-VARIANTS-SUCCESSOR-AUTHORIZATION-01

- **Decisión:** `operator-local` aprueba explícitamente execution-v2 solo para
  dejarla preparada; no autoriza ejecución automática en este turno.
- **Autorización:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-successor-authorization-approved-v1.json`,
  SHA-256 `87fab6d319d89e22ae3696adb0ea20bbfc0aa931d98be34c821d7f914d89d771`.
- **Runtimes:** Qwen externo read-only
  `/home/dataai/Projects/vllm-docker/.venv/bin/python`; CT2L contractual
  `.venv-cvgtext/bin/python`. Sustitución por PATH prohibida.
- **Presupuesto:** 138 tareas, seis cachés, máximo 132 Qwen/138 CT2L, 138
  rankings de 253, cuatro cargas, cero retries/VLM/sesiones.
- **Riesgos aceptados:** tokenizer Qwen aún no abierto dinámicamente en v2, swap
  libre crítica, filesystem 96 %, entorno Qwen externo, parada ante gate/worker,
  y autorización v1 consumida/no reutilizable.
- **Estado:** `approved=true`, `consumed=false`; no existe run-root v2, ledger,
  consumo, tokenizer cargado ni inferencia.
- **Estado global:**
  `THREE_VARIANTS_THREE_LENGTHS_SUCCESSOR_AUTHORIZED_AWAITING_EXECUTION`.
- **Próximo paso:** una orden posterior separada puede iniciar el comando dual.
  No ejecutar automáticamente.
### 2026-11-13 — THREE-VARIANTS-EXECUTION-V2-COMPLETE-01

- **Campaña sucesora:** execution-v2 autorizada y consumida una vez con runtimes
  separados: Qwen `vllm-docker/.venv`, CT2L `.venv-cvgtext`.
- **Resultado:** 138/138 Qwen lógicos `COMPLETED` (132 nuevos + 6 cachés),
  138/138 CT2L `COMPLETED`, 138 rankings × 253 = 34.914 filas, universo común;
  cero pendientes, fallos, inciertos o retries.
- **Recursos:** cuatro gates/cargas PASS. RAM disponible mínima 101,18 GB,
  variación máxima 202,63 MB, swap libre mínima 147.456 bytes y deltas
  swap/reclaim/OOM 0. Pico GPU no persistido (`NOT_RECORDED`).
- **Tiempos:** pared 1.307,110 s; Qwen nuevo acumulado 966,549 s; CT2L retrieval
  acumulado 2,002 s. Cargas: 256,778 / 508,177 / 496,988 / 12,014 s.
- **Fidelidad:** etiquetas automáticas conservadas (91 fail, 23 pass, 24 baseline),
  sin bloquear retrieval, reparar o regenerar. No implican ganador.
- **Freeze:** outputs/raw/rankings congelados pre-GT en
  `results/generated/dialogue-vpr-three-variants-three-lengths-execution-v2/`,
  manifest SHA-256 `17d92b63f76bb361a64317c58f57382e9563583a9f1b31575b0ee06129f62e63`.
- **Controles:** cero GT, H38-H61, VLM o sesiones; sin modelos/procesos residentes
  al cierre. Execution-v1 permanece intacta.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_EXECUTED_AWAITING_GEOGRAPHIC_EVALUATION`.
- **Próximo paso:** preparar y autorizar evaluación post-freeze con GT. No abrir GT
  ni calcular métricas automáticamente.
### 2026-11-13 — THREE-VARIANTS-GEOGRAPHIC-EVALUATION-PREPARATION-01

- **Freeze auditado:** execution-v2 manifest `17d92b63...`, 1.132 artefactos,
  138 rankings × 253 = 34.914 filas, sin pendientes/fallos/inciertos y sin GT.
- **Referencia prevista:** cámara Mapillary proxy del observador, EPSG:4326,
  precisión desconocida, no GT F5.4. Proyección/distancias en EPSG:25830.
- **Métricas:** Recall@1/5/10 y MRR solo con asignación exacta válida; GeoRecall
  K=1/5/10 a 25/50/100 m; distancia primaria punto→geometría cuadrada y centro
  separado como diagnóstico; Jaccard, transiciones, etapas y latencias.
- **Comparaciones:** baseline por longitud, v1/v2 pareado en 57 transcripts/etapas,
  baseline-terminal descriptivo, 72 transiciones y estratos semánticos.
- **Implementación:** núcleo métrico puro y evaluador post-freeze. Validate-only
  verifica rankings pero rechaza rutas GT; loader GT exige autorización aprobada,
  hashes y paquete H26-H37 aislado antes de leer referencias.
- **Validación:** 15 tests sintéticos PASS, `py_compile`/`git diff --check` PASS;
  GT real abierto 0, inferencias 0.
- **Bloqueo:** faltan materializar y hash-ligar campaña/selección H26-H37 aisladas;
  no se inventan rutas o hashes y no puede aprobarse aún.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-geographic-evaluation-preparation-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_GEOGRAPHIC_EVALUATION_PREPARED_PENDING_AUTHORIZATION`.
- **Próximo paso:** localizar/materializar paquete development aislado sin parsear
  H38-H61, fijar hashes y solicitar aprobación explícita. No abrir GT automáticamente.
### 2026-11-13 — THREE-VARIANTS-GT-SOURCE-RESOLUTION-BLOCKED-01

- **Descubrimiento metadata-only:** contratos, scripts, autorizaciones e identidades
  históricas localizados; `results/generated/mapillary/` y campaña/selección/seal
  materiales no existen en este worktree. No se abrió checkout original/caché.
- **Identidades esperadas no verificadas localmente:** selección `6118ce8b...`,
  anotaciones `da6ffbd6...`, seal `f6b51f12...`. No se presentan como hashes
  recalculados ni se inventan rutas.
- **Aislamiento v2:** extractor streaming nuevo requiere autorización antes de
  abrir, parsea exactamente H26-H37, se detiene tras H37, no usa glob/read_bytes
  del contenedor y confía el full hash al seal autorizado.
- **Validación:** 19 tests sintéticos PASS; trampa heldout no leída hasta EOF,
  H38 infiltrado rechazado, pending bloquea antes de ruta; validate-only geográfico
  PASS con GT real abierto 0 y métricas reales 0.
- **Autorización:** solicitud pending de materialización, no de evaluación; requiere
  que operador monte/proporcione rutas reales, verifique seal y autorice lectura
  H26-H37. H38-H61 e inferencia prohibidos.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-gt-source-resolution-v1/`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_GT_SOURCES_BLOCKED`.
- **Próximo paso:** proporcionar/montar artefactos materiales exactos y solicitar
  autorización explícita de lectura development. No abrir fuentes automáticamente.
### 2026-11-13 — THREE-VARIANTS-GT-SOURCE-LOCATION-AUDIT-01

- **Checkout original read-only:** se auditaron solo cuatro rutas explícitas con
  `lstat`; sin recursión/globbing. Los tres archivos development existen, son
  regulares/no symlink y sus hashes coinciden exactamente.
- **Fuentes:** selección 12.030 B SHA `6118ce8b...`; anotaciones congeladas
  131.353 B SHA `da6ffbd6...`; seal 716 B SHA `f6b51f12...`.
- **Contenedor:** directorio original existente. Solo `os.scandir` nivel uno. El
  seal metadata-only identifica `selection-plan.json`, 35.669 B, SHA declarado
  `5dfb02fb...`, estado `sealed_unopened`; no se abrió ni rehashó.
- **Plan:** no copiar contenedor. Tras autorización, copiar únicamente selección,
  anotaciones y seal a un directorio nuevo del worktree, con hash pre/post y
  publicación atómica; lectura development/evaluación requieren autorizaciones
  posteriores separadas.
- **Controles:** cero coordenadas, valores GT, H38-H61, modelos, evaluación o
  copias; checkout original no modificado.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-gt-source-location-audit-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_GT_SOURCES_LOCATED_PENDING_MATERIALIZATION_AUTHORIZATION`.
- **Próximo paso:** solicitar aprobación explícita para copiar los tres archivos
  independientes verificados. No leerlos/materializarlos automáticamente.
### 2026-11-13 — THREE-VARIANTS-GT-OPAQUE-MATERIALIZATION-01

- **Aprobación:** `operator-local` autoriza copia opaca de exactamente tres
  archivos H26-H37, sin deserialización, coordenadas o métricas.
- **Materialización:** 144.099 bytes: selección 12.030 B SHA `6118ce8b...`,
  anotaciones 131.353 B SHA `da6ffbd6...`, seal 716 B SHA `f6b51f12...`.
- **Método:** hash origen pre/post, streaming binario, destino hash, stage + fsync +
  `renameat2(RENAME_NOREPLACE)`. Inodos independientes; cero overwrite.
- **Exclusiones:** contenedor compartido, acquisition-plan, annotation dirs,
  imágenes/cachés no copiados ni abiertos. Original sin cambios.
- **Controles:** `files_deserialized=0`, coordenadas/GT/H38-H61 no leídos,
  métricas/modelos 0. Copias aún no autorizadas para acceso de referencia.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-gt-materialization-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_GT_MATERIALIZED_AWAITING_REFERENCE_ACCESS_AUTHORIZATION`.
- **Próximo paso:** solicitar autorización separada para deserializar exclusivamente
  H26-H37, validar freeze/contratos y preparar la autorización de evaluación. No
  leer las copias automáticamente.
### 2026-11-13 — THREE-VARIANTS-REFERENCE-ACCESS-PREPARATION-01

- **Scope:** futura lectura única de las dos copias development + seal metadata,
  extracción de H26/H27/H28/H29/H31/H33/H36/H37 y sidecar sin métricas.
- **Contrato:** verifica autorización/hashes antes de deserializar; exige H26-H37
  completo development, correspondencia/ID Mapillary únicos, freeze/revisión,
  cámara WGS84/proxy precisión desconocida y rechaza cualquier H38-H61.
- **Geografía:** EPSG:25830, `assign_reference` por celda, borde/huecos explícitos,
  geometría primaria y centro diagnóstico; nearest-center nunca identidad exacta.
- **Sidecar:** schema cerrado de ocho registros, hashes/procedencia, accuracy
  desconocida y controles `metrics/rankings/models=false`.
- **Validación:** 24 tests sintéticos PASS; validate-only verifica catálogo/manifest
  sin abrir copias (`files_deserialized=0`, coordenadas/métricas false).
- **Autorización:** request pending SHA `e079e06d...`; permite sidecar, prohíbe
  métricas, inferencia, rankings y H38-H61. No se solicita aprobación automática.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-reference-access-preparation-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_REFERENCE_ACCESS_PREPARED_PENDING_AUTHORIZATION`.
- **Próximo paso:** solicitar aprobación explícita para deserializar development y
  generar sidecar. No ejecutar automáticamente.
### 2026-11-15 — THREE-VARIANTS-REFERENCE-SIDECAR-FAILED-01

- **Autorización:** `operator-local` aprobó una deserialización development y la
  autorización SHA `307ffe94...` se consumió una vez.
- **Ejecución:** hashes/copias PASS; selección `h26-h37-isolated-selection-v1`
  válida. La campaña `remote-mapillary-campaign-v2` contiene 12 observaciones
  H26-H37 development/frozen, pero no tiene `partition/query_ids` top-level.
- **Fallo:** lector exigía esos campos top-level y abortó con
  `ValueError: campaña no es exactamente H26-H37` antes de sidecar.
- **Resultado:** `references.json` ausente; cero métricas, rankings, modelos o
  H38-H61. Inspección posterior limitada a claves, IDs, particiones y lifecycle;
  sin imprimir coordenadas. Cero retry.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-reference-sidecar-v1/`,
  manifest parcial SHA-256
  `cd1b8cc4e97a88f34108999446a9905bae6e1334462dd77d702f11c2d9b03f37`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_REFERENCE_SIDECAR_FAILED_NO_RETRY`.
- **Próximo paso:** adaptar lector al contrato real, nuevas pruebas/hashes y nueva
  autorización; no reutilizar la consumida.
### 2026-11-15 — THREE-VARIANTS-REFERENCE-SIDECAR-SUCCESSOR-PREP-01

- **Fix:** lector v2 conserva scope top-level de selección, pero para campaña
  `remote-mapillary-campaign-v2` deriva scope de exactamente 12 observaciones
  H26-H37 ordenadas; exige development/frozen/revisión/freeze por registro.
- **Sin relajación:** contrato, 12 IDs/orden/unicidad, correspondencia cámara,
  rol Mapillary, posición/accuracy y seal siguen obligatorios; H38 aborta.
- **Publicación:** solo ocho IDs experimentales; H30/H32/H34/H35 validados pero
  omitidos. Geometría/centro/nearest policy sin cambios.
- **Linaje:** lector/materializador v1, autorización consumida y bundle fallido
  intactos. Sidecar v2 usa run/output nuevo y autorización nueva pending.
- **Validación:** 38 tests PASS; reproduce estructura real sin scope top-level y
  rechaza ausencia/duplicado/orden/ID/partición/freeze/cámara/contrato/auth.
  Validate-only sucesor PASS con `files_deserialized=0`.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-reference-sidecar-successor-preparation-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_REFERENCE_SIDECAR_SUCCESSOR_PREPARED_PENDING_AUTHORIZATION`.
- **Próximo paso:** revisión y aprobación explícita de la nueva solicitud. No
  generar sidecar automáticamente.
### 2026-11-15 — THREE-VARIANTS-REFERENCE-SIDECAR-V2-MATERIALIZED-01

- **Autorización sucesora:** `operator-local`, SHA `3bcc3329...`, consumida una
  vez; autorización v1 no reutilizada.
- **Resultado:** lector v2 validó selección top-level y 12 observaciones de
  `remote-mapillary-campaign-v2`; publicó H26/H27/H28/H29/H31/H33/H36/H37.
- **Asignación:** 7 `assigned`; H31 `outside_catalog_coverage`, identidad exacta
  nula. Nearest-center no usado como identidad.
- **Validación:** schema, ocho IDs, exclusión H30/H32/H34/H35 y H38-H61,
  correspondencia/cámaras únicas, CRS 4326/25830, Mapillary/accuracy unknown PASS.
- **Controles:** cero rankings/métricas/modelos; coordenadas no impresas;
  H38-H61 sellado.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-reference-sidecar-v2/`,
  sidecar SHA `50c1c7d6...`; manifest SHA-256
  `f9924e70995ef623df0a1eed8f40c15853028ff5376cec7a15d89afa0bbade3e`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_REFERENCE_SIDECAR_MATERIALIZED_PENDING_GEOGRAPHIC_EVALUATION_AUTHORIZATION`.
- **Próximo paso:** preparar/aprobar evaluación geográfica post-freeze con este
  sidecar; no calcular métricas automáticamente.
### 2026-11-15 — THREE-VARIANTS-GEOGRAPHIC-EVALUATION-PREFLIGHT-BLOCKED-01

- **Preflight PASS:** execution-v2/sidecar/manifests/código hashados; 1.132
  artefactos, 138 rankings ×253 =34.914 filas y universo común; destino ausente.
- **Bloqueo:** evaluador congelado `f55652...` acepta `--campaign/--selection` y
  recarga referencias; no acepta `reference-sidecar-v2/references.json`.
- **Decisión:** no crear autorización ni pasar rutas alternativas. Se detiene antes
  de abrir coordenadas/métricas conforme al contrato solicitado.
- **Necesidad:** adaptador/evaluador sucesor hashado que consuma solo sidecar v2,
  preserve núcleo métrico/H31 y tenga pruebas/autorización nuevas.
- **Controles:** cero autorización, GT interpretado, métricas, modelos o H38-H61.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-geographic-evaluation-preflight-blocked-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_GEOGRAPHIC_EVALUATION_BLOCKED_CONTRACT_MISMATCH`.
- **Próximo paso:** preparar evaluador sidecar-native; no ejecutar evaluación
  automáticamente.
### 2026-11-15 — THREE-VARIANTS-GEOGRAPHIC-SIDECAR-EVALUATOR-PREP-01

- **Corrección:** nuevo loader/evaluador sidecar-native consume únicamente
  `references.json` + manifest/schema; CLI exige `--references` y no acepta
  `--campaign/--selection`. Evaluador/núcleo anteriores intactos.
- **Preflight:** validate-only hashea sidecar sin deserializar, verifica 1.132
  artefactos/138 rankings/34.914 filas y no crea output/métricas.
- **H31:** outside coverage, exact Recall/MRR null/excluido del denominador exacto;
  distancias/GeoRecall permanecen computables; nearest-center prohibido.
- **Matriz:** nueve combinaciones, 57 pares v1/v2, 72 transiciones; mismas
  definiciones métricas del núcleo congelado.
- **Validación:** 38 tests sintéticos PASS; hash/manifest/IDs/auth/CLI/metricas,
  `py_compile` y `git diff --check` PASS.
- **Autorización:** request pending SHA `9d585fea...`; cero consumo, deserialización,
  métricas, modelos, H38-H61 o output.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-geographic-evaluation-sidecar-successor-preparation-v1/`.
- **Estado:**
  `THREE_VARIANTS_THREE_LENGTHS_GEOGRAPHIC_EVALUATION_SIDECAR_SUCCESSOR_PREPARED_PENDING_AUTHORIZATION`.
- **Próximo paso:** revisión/aprobación explícita de evaluación sidecar-native. No
  ejecutar automáticamente.
### 2026-11-15 — THREE-VARIANTS-GEOGRAPHIC-EVALUATION-COMPLETE-01

- **Autorización:** `operator-local`, SHA `ffcc3a22...`, consumida una vez;
  evaluador sidecar-native, cero inferencias/retries.
- **Cobertura:** 138 rankings/filas métricas; nueve celdas terminales; 57 pares
  v1-v2, 72 transiciones y 42 baseline-terminal.
- **Exactitud:** H31 outside coverage, Recall/MRR null. Denominadores terminales:
  baseline 7/8 y FreeText 6/7. Ninguna celda obtiene Recall@1.
- **Terminal:** v1-medium R@5 1/6, R@10 2/6, MRR 0,114, Geo@10/100 5/7;
  baseline-medium R@10 2/7, Geo@10/100 5/8. V2 terminal no obtiene R@10;
  Geo@10/100 3/7 medium/long y 2/7 short.
- **Pares v1→v2:** Top-1 12 mejoras, 14 degradaciones, 31 sin cambio;
  delta medio -25,804 m. Geo@10/100: 8 promociones, 9 degradaciones, 40 sin
  cambio. No hay dominancia consistente.
- **Evolución:** 16 mejoras/11 degradaciones/45 sin cambio Top-1; 5 promociones y
  7 degradaciones Geo@10/100. Baseline-terminal es descriptivo por información
  adicional del diálogo.
- **Metodología:** cámara Mapillary proxy unknown accuracy, distancia geometría
  EPSG:25830, centro diagnóstico, no F5.4; sin tests de independencia ni ganador.
- **Evidencia:**
  `results/generated/dialogue-vpr-three-variants-three-lengths-geographic-evaluation-v1/`,
  evaluation SHA `23475fe6...`, manifest SHA-256
  `262e57ba12df3fe370d40223ac8e6482bad17cb57fe3aa30b857ca88908f15e4`.
- **Estado:** `THREE_VARIANTS_THREE_LENGTHS_GEOGRAPHIC_EVALUATION_COMPLETED`.
- **Próximo paso:** interpretar científicamente junto a fidelidad/limitaciones y
  decidir sin extrapolar a H38-H61. No abrir heldout automáticamente.
### 2026-11-15 — DIALOGUEVPR-CONFIGURATION-CANDIDATE-01

- **Auditoría:** nueve celdas terminales, 57 pares v1-v2, 72 transiciones,
  fidelidad/latencia y arquitectura MVP revisadas sin GT fuente/modelos.
- **Candidata propuesta:** FreeText-v1 + descripción media, política actual de
  preguntas/E0-E3, pero con identidad nueva, provisional y default off.
- **Evidencia:** lidera development en R@10 2/6, MRR 0,114, Geo@10/100 5/7,
  Top-1 222,028 m y Min10 74,087 m; evolución 5 mejoras/2 degradaciones Top-1.
- **Riesgos:** 6/7 etiquetas terminales automáticas fail, n=7, H27 development,
  replay contrafactual, no independencia, latencia Qwen 8,031 s y no heldout.
- **V2:** no recomendada como primaria: 0/6 R@10, pérdidas exactas/geográficas
  frente a v1 y 7/7 fail terminal; menor Top-1 medio no es consistente por consulta.
- **Fallback:** baseline en_cartographic medio como control robusto no interactivo.
- **Integración:** unificar apps/Settings/capabilities, policy registry FreeText,
  binding server-side a variant medium, SSE, persistencia/recovery y MapLibre;
  PRs separados de saneamiento, contratos, UI y habilitación.
- **Evidencia:** `results/generated/dialogue-vpr-configuration-decision-v1/`.
- **Estado:** `DIALOGUEVPR_CONFIGURATION_CANDIDATE_PROPOSED_PENDING_APPROVAL`.
- **Próximo paso:** aprobación explícita antes de congelar/configurar o implementar.
  No iniciar automáticamente.
### 2026-11-15 — FREETEXT-MEDIUM-PROVISIONAL-MVP-PREPARATION-01

- **Aprobación:** `operator-local` aprueba FreeText-v1 medium como candidata
  provisional/default-off; sin afirmación de superioridad ni inferencia.
- **Identidad:** policy `dialogue-vpr-freetext-v1-medium-provisional`, v1 literal,
  ocho variantes medium hash-ligadas, E0-E3, madrid-50m/253 y zero retry.
- **Backend:** policy registry/catálogo, start v2 fail-closed, FreeText opcional en
  factory, capabilities/SSE coherentes. V1 sigue compatible; medium no inicia.
- **Frontend:** catálogo/selector provisional, recovery pointer v2, SSE por variante,
  snapshots MapLibre, responsive/ARIA y `--accent` corregido.
- **Pruebas:** backend 43, frontend 44, build Vite, smoke Chromium medium y E2E
  fake general PASS; py_compile/diff-check PASS. Cero modelos.
- **Git:** rama correcta; 2 commits sobre main, 85 archivos committed en diff;
  worktree con 25 tracked modificados y 112 untracked. PR directo no seguro.
- **PRs:** (1) saneamiento/capabilities, (2) contratos/policy medium default-off,
  (3) UI/MapLibre/SSE/recovery; habilitación real separada.
- **Estado:** `FREETEXT_MEDIUM_PROVISIONAL_IMPLEMENTED_DEFAULT_OFF`.
- **Próximo paso:** consolidar procedencia/commits y revisar cada bloque antes de
  stage/push/PR. No habilitar ni publicar automáticamente.

### 2026-11-15 — FREETEXT-V1-OPERATIONAL-FRONTEND-01

- **Tarea:** implementar el frontend final para descripciones arbitrarias con la
  política prevista `dialogue-vpr-freetext-v1-operational`, sin modelos ni cambios
  de resultados congelados.
- **Resultado:** `IMPLEMENTED` y `TESTED` de forma aislada. Contratos v2 de inicio
  y respuesta con `client_operation_id`, cabecera `Idempotency-Key`, binding de
  turno/pregunta, prioridad operacional cuando el catálogo la publique, recovery
  por política/sesión, reconciliación por `GET`, historial de eventos opcional y
  compatibilidad de lectura con FreeText v1 histórico. Medium sigue default-off.
- **UI:** descripción principal usada una vez, chat accesible, estados reales sin
  porcentajes, etapas E0–E3, deltas ordinales con cautela explícita, actualización
  incremental del mapa y chat visible a 390 px.
- **Pruebas:** 48 tests Node PASS; build Vite PASS; smoke Chromium fake aislado
  `FREETEXT_OPERATIONAL_BROWSER_PASS` en la imagen local
  `atlas-mvp-browser-check:local`. Cero modelos, sesiones reales o GT.
- **Bloqueo:** el backend actual aún no publica la política operacional, campos de
  idempotencia/binding ni `/sessions/{id}/events`; el frontend los detecta y no
  simula su disponibilidad en producción.
- **Próximo paso:** implementar y probar separadamente el contrato backend
  operacional antes de habilitar la política en `/dialogue-freetext/pilots`; no
  ejecutar modelos ni activar medium automáticamente.

### 2026-11-15 — MVP-FREETEXT-V1-OPERATIONAL-BACKEND-01

- **Tarea:** implementar el backend de producto FreeText-v1 para descripciones
  españolas arbitrarias, separado de pilotos, cohortes e imágenes.
- **Resultado:** `IMPLEMENTED` y `TESTED` en CPU con ejecutores falsos. La política
  versionada `dialogue-vpr-freetext-v1-operational` queda desactivada por defecto,
  reutiliza el runtime Qwen→CT2L E0–E3 y no habilita GT, VLM ni H38. Se preservan
  la identidad histórica `dialogue-vpr-freetext-v1` y medium provisional.
- **Persistencia:** sesiones, descripción original, transcript, artefactos de
  prompt/modelo, rankings, latencias, idempotencia de create/answer y eventos
  públicos append-only. Al arrancar, una operación `running` sin evidencia
  terminal pasa a `unknown` sin reintento; `completed` permanece intacta.
- **API:** catálogo, creación, consulta, respuesta, historial de eventos y replay
  SSE con `Last-Event-ID`; `create_app` es el punto único para retrieval, diálogo
  y FreeText opcional.
- **Validación:** 28 tests backend dirigidos PASS, `py_compile` PASS y
  `docker compose config --quiet` PASS. Cero modelos ejecutados y cero cambios en
  resultados congelados.
- **Bloqueos:** falta validación integrada autorizada con runtime real; no debe
  interpretarse la comprobación con dobles como resultado geográfico.
- **Próximo paso:** revisar contratos/UI de producto y autorizar por separado un
  smoke real si se desea; no habilitar ni ejecutar modelos automáticamente.
### 2026-11-15 — MVP-FREETEXT-OPERATIONAL-E0-REAL-01

- **Producto:** política nueva `dialogue-vpr-freetext-v1-operational` para texto
  español libre; API unificada, workers Qwen→CT2L secuenciales, E0-E3, sesiones,
  idempotencia, eventos durables/SSE y recuperación. Medium sigue default-off.
- **Frontend:** chat, estado real, eventos/reconciliación, historial E0-E3, cambios
  de ranking, MapLibre incremental, recovery policy-scoped y responsive/ARIA.
- **Tests:** backend 72 PASS (2 deselected por fixtures CT2L ausentes), frontend 50
  PASS, build, Compose, smokes Chromium operativos/policy y E2E fake general PASS.
- **E2E real autorizado:** una sesión E0, 1 Qwen + 1 CT2L, gates PASS, ranking 253,
  Top-10 y pregunta persistidos, estado `waiting_user`, cero respuestas/retries.
  Latencia E0 125,282 s. Browser inicial perdió SSE y descubrió/reparó recovery;
  check posterior recuperó esa misma sesión, mostró E0, Top-10 y pregunta y pasó
  sin nuevo POST ni nueva inferencia.
- **Evidencia:** `results/generated/mvp-freetext-operational-v1/`, session SHA
  `add10a2c...`. Runtime/session no se versiona.
- **Estado:** `MVP_FREETEXT_OPERATIONAL_IMPLEMENTED_E0_REAL_VALIDATED`.
- **Pendiente:** validación real E1-E3 con respuestas humanas y autorización
  separada; no inferir esos turnos a partir del E0 validado.

### 2026-11-15 — MVP-PHASE1-CLOSURE-AUDIT-01

- **E0:** sesión/ranking/prompt/Qwen/pregunta/eventos internamente consistentes;
  253 ranks/IDs únicos, estado `waiting_user`, un request/output/gate/supervisor
  por modelo. La evidencia es compatible con cero duplicados, pero no append-only.
- **Limitaciones:** falta `expires_at`, binding autorización-sesión, captura SSE
  raw y verificación independiente del universo contra catálogo en el bundle.
  La sesión E0 no se continúa.
- **Latencia:** 125.281,777 ms; Qwen envelope 109.590 ms, CT2L 15.686 ms,
  generación Qwen 2.897,170 ms y retrieval+close CT2L 173,791 ms. No atribuir
  residuos no instrumentados a inferencia.
- **PR:** #1/#2 clean sin blockers detectados; #3 bloqueada por autorización no
  enforceable, pérdida de `/retrievals` al activar, SSE Nginx publicado incorrecto,
  límite 1.200/2.400 divergente, browser fake no integrado y registros incompletos.
- **E1-E3:** plan nuevo con sesión nueva, tres respuestas humanas y autorización
  pendiente; cero ejecución en esta tarea.
- **Evidencia:**
  `results/generated/mvp-phase1-closure-preparation-v1/`.
- **Estado:** `PHASE_1_CLOSURE_BLOCKED_PENDING_PR3_REMEDIATION_AND_REAL_E1_E3`.
- **Próximo paso:** remediar PR3 y solicitar autorización E1-E3. No fusionar PR3,
  no iniciar VLM y no ejecutar automáticamente la tarea siguiente.

### 2026-11-16 — MVP-PR3-REMEDIATION-01

- **Rama segura:** `review/pr3-freetext-operational`; checkout original y worktree
  científico no limpiados ni reseteados.
- **Autorización:** env ya no autoriza. Archivo exacto server-side, hash-bound,
  expiry, scope E0-E3, budgets 4/4/3/0, receipt `reserved/bound`, consumo único,
  locks cross-process y revalidación por etapa.
- **API:** `/retrievals` preservado con Qwen/CT2L efímeros secuenciales; mismo
  `model_gate` que FreeText; `PDEATHSIG` evita workers huérfanos.
- **SSE/UI:** Nginx FreeText unbuffered 900 s, keepalive, replay y GET recovery;
  límite descripción 2.400 y respuestas 1.200; sesión consumida recuperable.
- **Pruebas:** backend 60 PASS; frontend 41 PASS +1 skip externo; Vite/Chromium,
  Nginx+Chromium, `nginx -t/-T`, Compose, py_compile y diff-check PASS.
- **Git:** commits `54202e2` y `8324f85`, push a PR #3; cero resultados/runtime/datos/modelos/
  autorizaciones aprobadas/secretos incluidos. Ninguna PR fusionada.
- **Evidencia:** `results/generated/mvp-pr3-remediation-v1/` y documentos
  versionados `docs/PR3_REMEDIATION_*`, `docs/E1_E3_REAL_EXECUTION_PLAN.md`.
- **Estado:** `PR3_REMEDIATED_PENDING_REAL_E1_E3_VALIDATION`.
- **Próximo paso:** solicitar autorización separada y ejecutar sesión nueva E1-E3
  con tres respuestas humanas. No iniciar VLM automáticamente.

### 2026-11-16 — MVP-FREETEXT-E0-E3-REAL-VALIDATION-01

- **Autorización:** `operator-local`, execution ID
  `mvp-phase1-e0-e3-20261116-02`, SHA `ff828741...84d015`, descripción SHA
  `a3cdc6ea...f5468`, consumption receipt bound y no reusable.
- **Sesión:** `freetext-operational-cd5f78ff-4c6b-4df9-8828-196f140af776`,
  estado `completed`, final E3, tres respuestas humanas literales y cero retries.
- **Inferencia:** 4/4 Qwen y 4/4 CT2L; ocho gates PASS, ocho supervisores rc=0;
  4 rankings ×253 candidatos; no pregunta 4.
- **Hashes ranking:** E0 `d3f402fc...e3e48`; E1 `5d495035...e36c1`; E2
  `88666553...dfa6f`; E3 `3e23d382...ea70a`.
- **Recovery/SSE:** recarga deliberada tras E1; replay Last-Event-ID 7 devolvió
  eventos 8–13; GET reconciliado; recovery terminal E0-E3/Top-10/transcript PASS.
- **Latencias:** 129.555,355 + 135.178,414 + 134.660,920 + 131.639,596 =
  531.034,285 ms.
- **Controles:** GT/VLM/referencias/H38-H61 false; autorización previa superseded
  sin consumo; exactamente cuatro idempotencias completed y eventos 1–25.
- **Evidencia:** `results/generated/mvp-freetext-operational-e0-e3-real-v1/`,
  manifest SHA `37cfa80d...a582`.
- **Estado:** `PHASE_1_DIALOGUEVPR_REAL_E0_E3_VALIDATED`.
- **Próximo paso:** revisión y merge secuencial PR1→PR2→PR3 con merge commits;
  no fusionar automáticamente ni iniciar VLM sin autorización posterior.

### 2026-11-26 — Verificador geométrico OSM offline

- **Resultado** — Módulo independiente sobre F1/F3, contratos de refinamiento y
  entrega visual, evidencias por claim, y agregación optativa.
- **Validación** — 102 pruebas aprobadas, 35 subpruebas y dos omisiones por
  artefactos v4 ausentes. Las pruebas se ejecutaron en CPU con fixtures locales.
- **Bloqueos** — Qwen E0 sigue pausado. La integración y calibración OSM quedan
  pendientes de un MVP incorporado a main y de validación del adaptador con
  sesiones y catálogo del piloto.
- **Siguiente paso OSM** — Tras incorporar el MVP, probar la proyección de
  estados terminales y manifiestos Top-N con datos autorizados antes de conectar
  el verificador. El [diseño y la síntesis para la memoria](#verificador-geométrico-osm-offline--2026-11-26)
  documentan el alcance de esta entrega.

### 2026-11-26 — Procedencia, geometría conjunta y puntuación OSM

- **Resultado** — Se amplió el verificador independiente con predicados,
  intersección conjunta, adaptación F5.3, valoración trazable y entrega
  ampliada para el VLM. [Diseño, límites y síntesis](OSM_GEOMETRY_VERIFIER.md).
- **Comprobación** — 113 pruebas y 35 subpruebas aprobadas en CPU. Dos
  omisiones por artefactos históricos v4. Hashes y cobertura de etiquetas
  contrastados con artefactos locales.
- **Próximo paso OSM** — Tras incorporar el MVP, ligar el catálogo F3 y el
  manifiesto de reserva a estados terminales y comprobar el adaptador con
  observaciones autorizadas. La calibración, la validación geográfica y la
  integración visual permanecen pendientes.

### 2026-11-26 — Admisión de evidencias y adaptador offline OSM

- **Resultado** — Auditoría reproducible de F5.3, admisión conservadora
  vinculada al literal y a la revisión, y adaptador para E0–E3 con manifiestos,
  Top-N, contribuciones y fallback.
- **Validación** — Reproducción de los 30 hashes de prompt y dictámenes
  históricos desde sus artefactos, más 28 pruebas selectivas de admisión y
  ensamblaje en CPU.
- **Próximo paso OSM** — Tras incorporar el MVP a main, probar un conjunto
  pequeño de sesiones autorizadas con revisión semántica y cartográfica.
  Comparar baseline y un β positivo predeclarado. La prueba de una extracción
  terminal adicional, la evaluación geográfica y la conexión al MVP
  quedan para autorizaciones separadas.

### 2026-11-26 — Cierre documental offline de OSM

- **Resultado** — Informe consolidado, síntesis académica, fórmulas
  contrastadas con el código, catálogo de evidencias, cuatro figuras TikZ
  propuestas y prompt para la futura incorporación a la memoria.
- **Comprobación** — Revisión de código y referencias sin nuevas
  inferencias, cargas de modelos ni ejecución de las suites históricas.
- **Siguiente validación** — Con autorización, pilotar E0–E3 con
  descripciones nuevas y comprobar fidelidad, cobertura y efectos de un
  valor positivo predeclarado de β_OSM antes de la evaluación geográfica.

### 2026-11-27 — Entrada offline de DialogueVPR al verificador geométrico

N = 50 definitivo para OSM y Qwen3-VL-8B, también tras ampliar la región.
Los dos cortes visibles y de preguntas son Top-10. Se verificó el
handoff del E3 histórico contra el catálogo y cartografía locales.
Fallback exacto con 50 candidatos, y 46 pruebas focalizadas aprobadas.
Quedan pendientes el piloto con evidencia revisada, la calibración
con N fijo y la integración en la ruta activa.
[Contrato y piloto](OSM_GEOMETRY_VERIFIER.md#entrada-del-mvp-y-piloto-del-sistema-integrado).

### 2026-11-27 — Piloto geométrico con literales y adaptador visual

El piloto E3 ejecutó geometría sobre Top-50 con el snapshot local y una
anotación manual trazable. Validó conservación de candidatos y cosenos
y comparó baseline, contribución positiva y contradicciones explícitas.
El adaptador visual reutiliza recibos de calidad y solapamiento, selección
multivista, tareas atómicas Qwen3-VL-8B y agregación de evidencia. La
configuración histórica de Atlas v3 permanece congelada. La combinación
y el fallback se comprobaron con veredictos sintéticos. Quedan la
calibración con evidencia revisada y la validación visual real.
[Detalles del piloto](OSM_GEOMETRY_VERIFIER.md#selección-de-evidencias-y-comprobación-offline-del-piloto).

### 2026-11-27 — Preparados extracción F5.3 y piloto visual integrado

El adaptador de cierre prepara una única llamada de Qwen3-8B con esquema
F5.3 y fallback conservador. El adaptador visual acepta los recibos de
solapamiento históricos y anidados, compara hashes, evita sumar de nuevo
un literal con contribución OSM y calcula el presupuesto del plan.
Pruebas offline focalizadas. Extracción, calibración y ejecución real
pendientes. [Cobertura y pilotos](OSM_GEOMETRY_VERIFIER.md#desglose-de-las-190-indeterminaciones-de-e3).
