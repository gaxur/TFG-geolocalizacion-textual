# D115: relevancia y representatividad visual Mapillary

## 1. Resultado ejecutivo

D115 implementa en CPU la frontera de señales y la orquestación offline S2-A sin
modificar D112. La mecánica de selección, alternativas, diversidad y proyección
al core D112 está lista y probada. La capacidad semántica automática no está
completa: metadata y geometría no pueden demostrar relevancia ni
representatividad visual.

```text
CPU_CONTRACTS_IMPLEMENTED
ASSOCIATION_AWARE_REPRESENTATIVENESS_READY
SEQUENCE_AWARE_RESERVE_ORDER_READY
S2A_ORCHESTRATION_READY
D112_CORE_UNCHANGED
AUTOMATIC_RELEVANCE_NOT_IMPLEMENTED
AUTOMATIC_REPRESENTATIVENESS_NOT_IMPLEMENTED
AUTOMATIC_SELECTION_0_OF_18
HUMAN_DEVELOPMENT_CEILING_13_OF_18
NEEDS_VALIDATED_SEMANTIC_EVALUATORS
```

La decisión final es que S2-A **no puede seleccionar directamente** con evidencia
metadata-only. Necesita una dependencia adicional concreta: evaluadores visuales
validados de relevancia estable y representatividad candidato–imagen. Mientras
falten, el resultado correcto es `insufficient_visual_evidence`.

## 2. Auditoría inicial

### D111

D111 aporta 18 candidatos y 50 vistas development con:

- SHA, image ID y sequence ID;
- interior/exterior, distancia, orientación/FOV y ambigüedad;
- resolución, warnings CPU, dHash y quality score proveedor;
- etiquetas humanas separadas de calidad, relevancia y representatividad;
- compatibilidad geométrica posterior;
- single reviewer y reutilización development.

Las etiquetas son útiles como referencia retrospectiva y techo de implementación,
no como capacidad automática ni validación independiente.

### D112

`MapillaryEvidenceSelectorV2` ya implementa:

- validación offline y prohibición de GT/query/rank/score;
- interior estricto y fallback exterior con guard 15 m;
- orientación, unicidad y warnings de exterior;
- señales externas obligatorias;
- matching global con capacidad física uno por SHA;
- máxima cobertura y prioridad determinista;
- una primaria por candidato;
- insuficiencia explícita y ranking_effect `none`.

Sin annotations externas selecciona 0/18. No clasifica píxeles ni produce señales.

Hashes D112 preservados:

| Artefacto | SHA-256 |
|---|---|
| Core | `5654315063720daf3ea14aa4cea59ed8b3bb32738ff7f92a0cba387f86144be6` |
| Policy | `ac6a1782c3cd6133efac388590892878bd71ac2f038a11ba6dd8831104af4087` |
| Release | `3148820a9d3d4d3a959d27332c58dcf7b7851c7a12f32acce963941b83631517` |

### D113.1

D113.1 ya aporta:

- estados PASS/FAIL/ABSTAIN/ERROR/NOT_IMPLEMENTED;
- prediction/bundle IDs;
- cache content-addressed image-only;
- compositor sin score agregado;
- geometría separada;
- proyección D112 fail-closed y deshabilitada;
- métricas selectivas por candidato/SHA/secuencia.

La identidad física image-only es correcta para quality y relevancia intrínseca.
No es correcta para representatividad: una misma imagen puede representar una
celda y no otra.

### D114.8

La política conservadora quality:

- preserva PASS/ABSTAIN/ERROR;
- degrada SA panorámico y OE no corroborado de FAIL a ABSTAIN;
- nunca crea PASS;
- permanece offline y no integrada.

En D111, tras overlay D114.8:

- 32/50 quality PASS;
- 9 FAIL;
- 9 ABSTAIN.

La búsqueda de alternativas es necesaria; no debe relajarse quality.

## 3. Separación de dimensiones

| Dimensión | Identidad | ¿CPU metadata puede PASS? | Estado D115 |
|---|---|---|---|
| Calidad técnica | image SHA | Solo D114+D114.8, no metadata sola | Implementada/frozen |
| Relevancia estable | image SHA | No | NOT_IMPLEMENTED |
| Representatividad | candidate+image+geometry | No | NOT_IMPLEMENTED |
| Diversidad | candidate+SHA/sequence/dHash | Sí como proxy | Implementada |
| Geometría | association materializada | Sí para compatibilidad, no visibilidad | Reutilizada D112 |

No se infiere relevancia de quality ni representatividad de interior/FOV.

## 4. Qué metadata puede afirmar

CPU determinista puede validar:

- integridad contractual, SHA y decode;
- duplicado exacto por SHA;
- near-duplicate proxy por dHash;
- misma/diferente secuencia;
- interior, distancia y compatibilidad angular materializadas;
- orden estable, presupuesto y capacidad física;
- ausencia de inputs prohibidos.

No puede afirmar:

- existencia de entorno urbano estable suficiente;
- utilidad visual semántica;
- visibilidad real de una celda;
- representatividad de esa celda;
- complementariedad semántica entre secuencias.

Por tanto, metadata-only emite `NOT_IMPLEMENTED`, no PASS.

## 5. Implementación D115

Componentes:

- `research/mapillary_visual_signals_d115.py`;
- `config/d115_mapillary_visual_signals_s2a.json`;
- `schemas/d115_association_visual_signal_prediction.schema.json`;
- `schemas/d115_stable_relevance_observation.schema.json`;
- `schemas/d115_cell_representativeness_observation.schema.json`;
- `scripts/run_d115_cpu_development.py`;
- `tests/test_mapillary_visual_signals_d115.py`.

### Relevancia metadata-only

`metadata_relevance_prediction()` produce exclusivamente:

```text
decision = NOT_IMPLEMENTED
abstention_reason = dimension_not_implemented
source = metadata_only_no_semantic_pass
```

Nunca PASS/FAIL semántico.

### Representatividad association-aware

La identidad incluye:

```text
candidate_id
image_sha256
geometry_source_sha256
policy_sha256
```

Esto evita reutilizar incorrectamente una predicción entre celdas. El evaluador
metadata actual registra candidate/geometry usados, pero devuelve
`NOT_IMPLEMENTED`.

### Diversidad

`duplicate_diversity_screen()`:

- mismo SHA → FAIL `exact_duplicate`;
- dHash a distancia <=6 → ABSTAIN `near_duplicate_review`;
- resto → PASS `distinct_screen`.

Es un screen de redundancia, no un gate semántico. Un near-duplicate no bloquea
por sí solo la única primaria válida; ordena reservas después de vistas distintas.

### Orden de reservas

Por candidato:

1. interiores estrictas, round-robin por secuencia;
2. interiores restantes;
3. exteriores proxy, round-robin por secuencia;
4. exteriores restantes;
5. geometría no elegible solo para trazabilidad.

Secuencia distinta es preferencia de diversidad, no evidencia de
complementariedad.

## 6. Flujo S2-A offline

1. Recibe candidatos y oportunidades D112-compatible.
2. Compone quality D114+D114.8.
3. Exige relevance PASS.
4. Exige representativeness PASS association-aware.
5. Registra diversidad y orden de alternativas.
6. Solo un bundle completo puede proyectarse explícitamente.
7. La proyección construye annotations compatibles con D112.
8. Llama al core D112 sin modificarlo.
9. Conserva todos los candidatos y `ranking_effect=none`.
10. Cualquier missing/ABSTAIN/ERROR/NOT_IMPLEMENTED produce ineligibilidad.

La proyección permanece deshabilitada por defecto en policy D115.

## 7. Resultados CPU sobre D111

Release:

```text
/tmp/opencode/d115-cpu-development-v1/
manifest SHA-256 3f0aab5d562bbaab63a0b1e1579a5864df4617a5281cd1a68a7dd81382cd01f1
```

### Capacidad automática real

| Métrica | Resultado |
|---|---:|
| Candidatos | 18 |
| Oportunidades | 50 |
| Relevance NOT_IMPLEMENTED | 50 |
| Representativeness NOT_IMPLEMENTED | 50 |
| Bundles completos | 0 |
| Seleccionados | 0 |
| Insuficientes | 18 |

Run ID:

```text
d115-s2a-sha256-ffc656eb325845c1cc5c8b5a20e2c4a622ff3b6ed3677b8cb45c81e615d690c6
```

Reasons dominantes:

- 50 `stable_urban_relevance:not_implemented`;
- 50 `cell_representativeness:not_implemented`;
- 9 quality FAIL;
- 9 quality ABSTAIN.

### Techo humano development

Se inyectaron únicamente las etiquetas D111 congeladas como prueba mecánica, no
como capability automática:

| Métrica | Resultado |
|---|---:|
| Asociaciones completas | 37/50 |
| Candidatos selected | 13/18 |
| Insuficientes | 5/18 |
| Interiores | 11 |
| Exteriores proxy | 2 |

SHA del resultado:

```text
3b4f14d7c9e3b0aa024f0f9719c994bf7fadc3ea1ee52fa7ee72fe924d699f95
```

Reproduce el perfil D112 esperado usando su core inmutable. Demuestra que la
orquestación está lista, no que los clasificadores estén implementados.

## 8. Pruebas

Regresiones D115 cubren:

- policy fail-closed;
- relevance metadata nunca PASS;
- representativeness task identity cambia por candidato;
- schema association-aware;
- cualquier dimensión no PASS impide selección;
- quality ABSTAIN salta a alternativa completa;
- señales completas proyectan al D112 inmutable;
- round-robin por secuencia;
- near-duplicate como proxy, no gate absoluto;
- matching global y capacidad física heredados D112;
- invariancia a orden e identidad canónica;
- rechazo recursivo de GT/query/rank/score;
- ranking_effect none.

Suite combinada D112/D113/D114.8/D115:

```text
55 passed
```

## 9. Dependencia adicional concreta

Para seleccionar automáticamente se requieren dos evaluadores visuales:

### Relevancia estable, image-intrinsic

Observación preparada:

```json
{
  "stable_environment_visible": "YES|NO|UNCERTAIN",
  "usable_urban_context": "SUFFICIENT|LIMITED|ABSENT|UNCERTAIN",
  "transient_content_dominance": "NONE|PARTIAL|DOMINANT|UNCERTAIN",
  "observability": "FULL|PARTIAL|NONE|UNKNOWN"
}
```

Puede usar la caché image-only D113.1.

### Representatividad candidato–imagen

Observación preparada:

```json
{
  "candidate_region_visibility": "CLEAR|PARTIAL|ABSENT|UNCERTAIN",
  "frame_coverage": "SUFFICIENT|LIMITED|INSUFFICIENT|UNCERTAIN",
  "proxy_exterior_support": "SUPPORTED|UNSUPPORTED|NOT_APPLICABLE|UNCERTAIN",
  "observability": "FULL|PARTIAL|NONE|UNKNOWN"
}
```

Debe usar task identity association-aware. Geometría puede contextualizar/gatear,
pero no producir PASS por sí sola.

## 10. Campaña VLM preparada, no autorizada

Request:

`config/d115_visual_semantic_signals_gpu.request.json`

Estado:

```text
pending_explicit_authorization
approved = false
gpu_authorized = false
```

Presupuesto propuesto sobre 50 vistas D111 development:

- una carga;
- máximo 50 relevance image-only;
- máximo 50 representativeness association-aware;
- máximo 100 calls;
- 96 tokens/call;
- cero retries;
- ~392 s central, techo 600 s;
- CUDA estimada 18,19 GB;
- cero red/descargas/GT/query/rank/score;
- labels ocultas hasta commit;
- no selector/questioner durante inferencia;
- no alimentación automática D112.

Este request solo prepara la dependencia. No se ejecutó GPU.

## 11. Limitaciones

- 0/18 no mide calidad del selector; mide ausencia honesta de semántica automática.
- El techo 13/18 usa single-reviewer development.
- Guard exterior 15 m sigue siendo development.
- FOV perspective es hipotético en muchos casos.
- dHash y sequence son proxies, no independencia/complementariedad semántica.
- Provider quality score solo desempata tarde.
- D114.8 reduce cobertura y no está validada independientemente.
- Los schemas de observación están preparados, no validados con outputs reales.
- No se demuestra mejora de preguntas o geolocalización.

## 12. Decisión

```text
S2A_MECHANICS_IMPLEMENTED
NEEDS_VALIDATED_SEMANTIC_EVALUATORS
```

S2-A no puede implementarse directamente como selector automático útil con CPU
metadata. La dependencia concreta y acotada es validar relevance image-intrinsic
y representativeness association-aware. No se prolonga D115 con heurísticas que
inventen PASS.

Una vez existan esas señales:

1. ejecutar composición offline;
2. buscar alternativas por secuencia/interior;
3. proyectar solo bundles completos;
4. comparar S0/S2-H/S2-A con el mismo questioner;
5. mantener CT2L intacto y fallback ante insuficiencia;
6. decidir después si se continúa DQ-Pilot.

No se integra en DialogueVPR ni se inicia la siguiente fase automáticamente.
