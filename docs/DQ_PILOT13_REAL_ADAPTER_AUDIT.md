# DQ-PILOT.13: auditoría e integración estática de adaptadores reales

## Resultado

```text
REAL_ADAPTERS_AUDITED
ITERATIVE_CONTROLLER_INTEGRATION_PREPARED_CPU_ONLY
SPANISH_TRANSLATION_STRATEGY_NOT_SELECTED_NO_LOCAL_MODEL
ACCUMULATED_CONTEXT_VALIDATED_WITH_QUESTION_ANSWER_BINDING
DYNAMIC_CT2L_RETRIEVAL_PRESERVED
REAL_PILOT_NOT_EXECUTED
```

Se auditaron los componentes existentes y se prepararon adaptadores propios para
los seis puertos del controlador. La integración es estática y fail-closed: no se
cargaron modelos, no se usó GPU o red, no se descargó ni instaló nada, no se
recopilaron respuestas y no se ejecutó una trayectoria.

## Inventario y estado

| Puerto | Componente reutilizado | Identidad o política | Estado DQ-PILOT.13 |
|---|---|---|---|
| `InterpreterPort` | FreeText Qwen de `dialogue_freetext_v1.py` | `Qwen/Qwen3-8B`, revisión `b968826d...`, prompt `dialogue-vpr-freetext-qwen-v1` | Adaptador implementado; exige hashes de transcript/prompt e identidad real; no invocado |
| `RetrieverPort` | runtime residente `CrossText2LocRetriever` | checkpoint `d0c2f684...`, CLIP `3035c92b...`, galería completa Madrid 50 m de 253 candidatos | Adaptador implementado; exige envelope completo, universo fijo, datasets y retrieval por ronda; no invocado |
| `PanelPort` | `build_cached_visual_context` | Top-3 protegido más un candidato diverso del Top-20; 4 candidatos y 4 imágenes | Preparación metadata-only; nunca queda lista sin revisión perceptual independiente |
| `QuestionerPort` | host oficial DQ-Pilot | `graysonggg/dlgpr@cf5c7b8...`, cuatro imágenes, prompt nativo, seed 42 | Request genérico preparado; worker genérico y autorización ausentes; no invocado |
| `ValidatorPort` | `validate_native_question` más revisión humana | formato, seguridad, redundancia exacta y gates perceptuales | Implementado; nunca aprueba grounding automáticamente |
| `TranslatorPort` | ninguno adecuado disponible localmente | Marian/OPUS-MT es solo candidato futuro | Bloqueado sin fallback; no se selecciona traductor |

Código: `research/dq_pilot_real_adapters_v1.py`.

## LLM textual y acumulación

El componente real es Qwen3-8B local en modo no-thinking y determinista. El
adaptador reutiliza `render_literal_transcript()` y `build_freetext_prompt()`.
Cada interpretación recibe:

```text
[DESCRIPCIÓN ORIGINAL]
<texto original inmutable>
[TURNO 1 — PREGUNTA]
<pregunta española presentada>
[TURNO 1 — RESPUESTA LITERAL]
<respuesta humana>
```

La pregunta aporta contexto gramatical, pero el prompt prohíbe tratarla como una
observación. Esto evita que «Sí» se procese aislado. Cada ronda reconstruye el
transcript desde la descripción original y los pares literales; no acumula una
salida Qwen anterior ni incorpora `<think>`, píxeles, rasgos DQ-Pilot, candidatos,
coordenadas o GT.

El adaptador comprueba ronda, orden, transcript, prompt, modelo, revisión,
manifest y hash de salida. Conserva `duration_ms`. La validación automática de
F5 detecta errores estructurales, pero no demuestra equivalencia semántica; una
campaña real deberá revisar especialmente negaciones, incertidumbre, correcciones
y contradicciones. No se autoriza otro LLM para reescribir libremente.

## CrossText2Loc

La recuperación usa el runtime F4.6 existente con el checkpoint NewYork-mixed OSM
congelado y los embeddings de Madrid 50 m. Para cada ronda se exige una consulta
nueva `query_id-E<N>`, idioma inglés, `k=253` y ranking exhaustivo. No existe
filtrado por el Top-N anterior.

El adaptador conserva:

- las 253 filas, scores y coordenadas del catálogo;
- IDs de visual/embedding dataset;
- checkpoint y envelope fuente;
- hash del texto interpretado;
- timings internos disponibles;
- universo de candidatos idéntico entre rondas;
- reserva Top-20 ligada por hash al ranking completo.

Los artefactos se escriben bajo `rounds/round-N/`; no se sobrescriben rankings de
otra ronda. La reanudación reutiliza artefactos ya publicados. Queda pendiente
reforzar en una fase operativa la telemetría de truncamiento CLIP a 300 tokens y
ligar una factoría pública a los runtimes actualmente internos del executor.

## Panel Mapillary

La política disponible selecciona Top-3 CT2L y un cuarto candidato diverso del
Top-20, y asigna como máximo una fotografía cacheada por candidato. Es una
**variante Atlas zero-shot**, no la reproducción oficial literal de Top-4.

El panel conserva candidato, rank fuente, imagen, hash, asociación geométrica y
hash del ranking. No usa GT, referencia de evaluación, VLM, píxeles o selección
manual orientada a una pregunta. Cada ronda vuelve a construirlo; no reutiliza
automáticamente el panel anterior.

La metadata no acredita calidad, visibilidad, orientación, panoramas o
representatividad. Por ello el estado real es `prepared_pending_review`. El
controlador incorpora `AWAITING_PANEL_REVIEW` y exige una decisión humana ligada
al hash de panel/ranking antes de DQ-Pilot. Un rechazo termina con el ranking CT2L
actualizado y cero generación. Si no hay 4/4, el panel es insuficiente; no se
rellena manualmente ni se recicla el anterior.

## DQ-Pilot

Se reutilizan checkpoint, runtime ARM64, mensajes nativos y validación de
DQ-PILOT.9–11. El request contiene cuatro imágenes ciegas, historial literal,
configuración determinista y hashes, pero no candidate IDs, ranks, scores,
coordenadas o GT en los mensajes del modelo.

El historial nativo intercala pregunta original inglesa y respuesta humana
literal española. Esto mantiene fidelidad, pero es una adaptación multilingüe del
prompt oficial y se declara variante experimental. No se ha demostrado su
equivalencia con un historial inglés.

El adapter comprueba una biyección C1–C4/I1–I4 y cuatro hashes físicos únicos. El
validador exige que la pregunta proyectada coincida exactamente con `<question>`.
El contenido `<think>` debe permanecer en un artefacto privado; el worker genérico
que aplique esa separación, autorización y telemetría aún no existe. No se
modificó el worker histórico H27.

## Traducción EN→ES

La auditoría local encontró:

- Argos Translate: ausente;
- CTranslate2: ausente;
- Marian/OPUS-MT EN→ES: checkpoint ausente;
- NLLB y M2M100: checkpoints ausentes;
- `sentencepiece`: presente solo en un entorno no específico, sin pesos de
  traducción;
- Qwen3-8B textual: disponible, pesado y no validado para este contrato;
- Qwen3-VL: no autorizado ni necesario para traducir.

Marian/OPUS-MT es un candidato ligero y offline, no una estrategia seleccionada.
Faltan revisión/licencia, revisión inmutable, hashes, autorización de adquisición
y comparación sobre preguntas representativas. `PendingSpanishTranslatorAdapter`
falla antes de presentar una pregunta y no usa Qwen, red, inglés sin traducir o
plantillas como fallback.

El futuro resultado deberá preservar `source_question`, `translated_question`,
identidad y versión, validación y `semantic_repair_performed=false`. Además deberá
probar negación, alternativas, nombres, relaciones espaciales e incertidumbre con
revisión humana.

## Bucle integrado

```mermaid
flowchart TD
    A[Original y pares pregunta-respuesta] --> L[Qwen textual]
    L --> C[CT2L exhaustivo 253]
    C --> R[Ranking y Top-20 de la ronda]
    R --> P[Panel metadata-only 4/4]
    P --> H{Revisión perceptual}
    H -->|rechazo| S[Fin con ranking actualizado]
    H -->|aprobación| D[DQ-Pilot]
    D --> V[Validación y revisión de pregunta]
    V --> T[Traductor local validado]
    T --> U[Respuesta humana literal]
    U --> A
```

Tras la tercera respuesta se ejecutan únicamente Qwen textual y CT2L `round_3`.
No se construye panel ni se llama a DQ-Pilot o traducción. Una petición humana de
parada también incorpora su respuesta y calcula el ranking final actualizado.

## Pruebas CPU

La suite conjunta verifica acumulación pregunta-respuesta, hashes Qwen, envelope
CT2L, catálogo completo, universo fijo, panel dinámico, reserva ligada, revisión
de panel previa, cuatro imágenes únicas, validación nativa, traducción fail-closed,
persistencia, resume, parada anticipada, tercera respuesta y ausencia de GT.

```text
24 passed
py_compile: PASS
JSON: PASS
git diff --check: PASS
GPU/modelos/red/descargas: 0
```

## Riesgos científicos

1. La reformulación completa puede perder matices pese a pasar heurísticas.
2. CT2L opera zero-shot en Madrid con checkpoint de Nueva York.
3. El panel metadata-only no demuestra visibilidad ni representatividad.
4. Top-3 más diversidad difiere del Top-4 oficial de DialogueVPR.
5. Las cámaras Mapillary no representan necesariamente al observador.
6. El historial DQ-Pilot es multilingüe y no ha sido validado.
7. DQ-Pilot no tiene STOP nativo; STOP/ABSTAIN son gates Atlas.
8. No existe traductor local validado.
9. H26–H37 es development reutilizado; no permite una conclusión independiente.

## Borrador del primer piloto real

El borrador selecciona H33, dentro de la cohorte ya abierta. Se excluyen H26 por
diálogo completo, H27 por DQ-Pilot, H28 por V8/V9a, H29/H31/H36 por V9b y H37 por
Direct V1–V3. H33 fue usado en V7, por lo que tampoco es independiente y solo
sirve para integración development. La descripción congelada tiene SHA-256
`46a48440...96322` y se conserva en [HXX_OFFICIAL_INPUTS.md](HXX_OFFICIAL_INPUTS.md#h33).

Configuración propuesta:

- máximo 3 preguntas y 3 respuestas humanas literales;
- hasta 4 Qwen textuales y 4 CT2L exhaustivos;
- hasta 3 paneles/revisiones, 3 DQ-Pilot y 3 traducciones;
- cero retries y fallbacks;
- revisión de panel y pregunta ciegas a GT;
- freeze de los cuatro rankings antes de cualquier evaluación;
- métricas Recall@1/5/10, GeoRecall@10 a 100 m, cambios de rank/Top-N, latencias,
  preguntas válidas y efecto por respuesta.

Presupuesto máximo: 11 llamadas de modelo y 3 respuestas humanas. Como referencias
históricas, DQ-Pilot tardó 90,24 s en cargar y 42,52 s en una generación, con pico
CUDA de 17.489.911.296 B; CT2L H28 registró 7,97 s. No se estima latencia total
porque faltan un traductor y mediciones Qwen comparables, y una política de liberar
modelos entre etapas puede requerir hasta nueve cargas secuenciales.

Artefacto: `config/dq_pilot13_h33_development_pilot.request.json`.

## Dependencias y autorizaciones

Antes de ejecutar se requieren, por separado:

1. seleccionar y validar un traductor EN→ES local; si exige adquisición, autorizar
   revisión, tamaño y descarga;
2. implementar y validar un worker DQ-Pilot genérico con raw/think privado,
   telemetría, release y autorización hash-bound;
3. congelar catálogo, inventario, cache, factories Qwen/CT2L y todos sus hashes;
4. aprobar la trayectoria H33 y su presupuesto como development reutilizado;
5. autorizar cada carga/llamada GPU por etapa;
6. aprobar cada panel antes de DQ-Pilot y cada pregunta antes de traducción;
7. aportar cada respuesta humana real; no sintetizarla;
8. autorizar por separado la evaluación posterior al freeze.

No se debe ejecutar el borrador automáticamente.
