# D114: rediseño del quality gate Mapillary automático

## 1. Alcance y resultado

D114 rediseña el contrato técnico de calidad que falló en D113.2. Esta fase es
exclusivamente CPU: no ejecuta Qwen, GPU, descargas, selector D112 o runtime.

Estado:

```text
CONTRACT_REDESIGNED
CPU_VALIDATED
XGRAMMAR_TOKENIZER_REPLAY_PASS
D1131_COMPATIBLE
GPU_PILOT_PREPARED_NOT_AUTHORIZED
```

Resultado clave:

> El modelo ya no genera una decisión. Solo genera observaciones técnicas; el
> host deriva PASS/FAIL/ABSTAIN de forma total y determinista.

## 2. Diagnóstico D113.2

D113.2 produjo 48/50 ERROR porque prompt, schema y parser no expresaban el mismo
contrato:

- prompt: semántica general de ACCEPT/REVIEW/REJECT;
- schema/LMFE: forma y enums, sin coherencia entre campos;
- parser: reglas adicionales ocultas al decoder.

Errores congelados:

| Error | Conteo |
|---|---:|
| ACCEPT sin `USABLE_SCENE` único | 39 |
| REVIEW sin `PARTIAL_SCENE`/`AMBIGUOUS_QUALITY` | 6 |
| Decisión incompatible genérica | 3 |

Los raw outputs no se persistieron en D113.2: solo existen mensajes del parser.
No es posible reconstruirlos ni reinterpretarlos. D114 no usa sus predicciones
como entrada y no modifica sus métricas.

El fallo fue de diseño contractual, no de GPU/carga/JSON básico. Pedir al modelo
decisión y motivos redundantes generó inconsistencias.

## 3. Contrato D114

### 3.1. Output del modelo

```json
{
  "defects": [],
  "severity": "NONE",
  "observability": "FULL"
}
```

El modelo no emite:

- PASS/FAIL/ABSTAIN/ERROR;
- ACCEPT/REVIEW/REJECT;
- confianza;
- candidato/query/geometría/relevancia/representatividad.

### 3.2. Defectos

Lista única, máximo cuatro:

- `BLUR`;
- `UNDEREXPOSED`;
- `OVEREXPOSED`;
- `LOW_CONTRAST`;
- `OCCLUDED`;
- `OBSTRUCTED_LENS`;
- `SEVERE_ARTIFACTS`.

### 3.3. Severidad

```text
NONE | LIMITED | SEVERE | UNKNOWN
```

### 3.4. Observabilidad

```text
FULL | PARTIAL | NONE | UNKNOWN
```

`SCENE_NOT_OBSERVABLE`, `PARTIAL_SCENE` y `AMBIGUOUS_QUALITY` dejan de ser
reason codes redundantes: se representan mediante `observability` y `severity`.

## 4. Combinaciones y mapping host

Reglas schema:

| Defectos | Severidad | Observabilidad | Resultado host |
|---|---|---|---|
| Vacío | NONE | FULL | PASS |
| Vacío | NONE | PARTIAL | ABSTAIN |
| Vacío | UNKNOWN | FULL/PARTIAL/UNKNOWN | ABSTAIN |
| No vacío | LIMITED/UNKNOWN | FULL/PARTIAL/UNKNOWN | ABSTAIN |
| No vacío | SEVERE | FULL/PARTIAL/NONE/UNKNOWN | FAIL |

Mapping:

```text
infraestructura/JSON/schema/invariante inválido -> ERROR
severity == SEVERE                         -> FAIL/reject
defects vacío + NONE + FULL               -> PASS/acceptable
resto válido                              -> ABSTAIN
```

Solo existe una combinación PASS.

Combinaciones inválidas, sin reparación:

- defecto no vacío + NONE;
- defects vacío + LIMITED/SEVERE;
- observability NONE sin SEVERE;
- defectos duplicados o desconocidos;
- propiedades extra, incluido `decision`;
- Markdown, trailing prose, JSON incompleto;
- terminación por `max_new_tokens`.

## 5. Parser y persistencia

Core:

- `research/automatic_quality_contract_d114.py`;
- `research/automatic_quality_worker_d114.py`.

El parser exige:

1. terminación EOS/stop permitida;
2. raw <=512 caracteres;
3. JSON estricto sin whitespace externo/Markdown/prosa;
4. exactamente tres campos;
5. schema Draft 2020-12;
6. invariantes por `oneOf`;
7. mapping host total;
8. cero defaults, deduplicación o repair;
9. cero retries.

El worker CPU-inyectable persiste antes de aceptar:

- raw exacto y SHA;
- truncamiento/persisted chars;
- output tokens y presupuesto;
- termination reason;
- decoder/metrics;
- estado de validación y error code;
- observation normalizada si válida;
- prediction D113.1;
- commit con hashes.

Un raw inválido se conserva pero produce ERROR y nunca observation aceptada.

## 6. Compatibilidad D113.1

Mapping:

| D114 | D113.1 technical_quality |
|---|---|
| PASS | `PASS / acceptable` |
| FAIL severo | `FAIL / reject` |
| LIMITED/PARTIAL/UNKNOWN | `ABSTAIN` |
| Fallo | `ERROR` con code tipado |

Quality PASS no completa relevance o representativeness. El compositor D113.1
mantiene bundle incompleto y el adapter D112 sigue sin proyectar annotation.

## 7. Validación CPU exhaustiva

Artefacto:

```text
/tmp/opencode/d114-quality-contract-cpu-release/validation.json
```

Resultados:

| Métrica | Resultado |
|---|---:|
| Combinaciones exhaustivas | 1.584 |
| Válidas | 985 |
| Inválidas | 599 |
| PASS | 1 |
| FAIL | 392 |
| ABSTAIN | 592 |
| Documentos válidos XGrammar completos | 985/985 |
| Adversariales ERROR | 6/6 |
| Mínimo tokens | 15 |
| Máximo tokens | 41 |
| Máximo caracteres | 127 |
| Presupuesto propuesto | 96 tokens |
| Reserva | 55 tokens |

Se usó el tokenizer local exacto Qwen3-VL-8B, sin cargar pesos ni GPU.
El setup XGrammar se mide como telemetría observacional de consola y queda fuera
del JSON científico para preservar reproducción byte-exacta.

SHA-256 de la validación CPU final:

```text
72db05e540d91a59c4533c6ade72b9dd33b8d79677392b9f28feebaa9a6cd0f7
```

El presupuesto satisface el gate predeclarado:

```text
maximum valid <= 56
reserve >= 40
```

## 8. Tests

La suite cubre:

- combinaciones válidas/invalidas;
- exactamente una ruta PASS;
- FAIL severo y ABSTAIN leve/parcial/unknown;
- strict JSON y termination fail-closed;
- invariancia al orden de defects;
- prompt sin decisión ni contexto científico;
- corpus exhaustivo/token budget/XGrammar;
- adapter D113.1;
- raw/diagnostic/prediction/commit;
- invalid raw conservado como ERROR;
- max tokens ERROR;
- output root usado rechazado;
- policy GPU no autorizada.

Resultado:

```text
74 passed, 9 subtests passed
```

## 9. Piloto GPU preparado, no autorizado

Request:

`config/d114_quality_gpu_pilot.request.json`

Estado:

```text
pending_explicit_authorization
approved = false
```

Submuestra:

- 12 vistas D111 seleccionadas mecánicamente;
- labels ocultas hasta commit;
- development, no independiente.

Límites:

- una carga;
- 12 inferencias;
- una llamada por imagen;
- cero retries;
- max 96 tokens;
- XGrammar;
- raw/diagnóstico/commit obligatorios;
- sin selector/questioner/relevance/representativeness;
- sin query/candidato/geometría/rank/score/GT;
- no alimentar D112.

Presupuesto estimado usando D113.2 real:

| Recurso | Estimación |
|---|---:|
| Carga | 98,61 s |
| 12 × p95 4,061 s | 48,73 s |
| Total | ~147,34 s |
| Máximo pared | 300 s |
| Pico CUDA | ~18.184.404.992 B |
| Pico RSS | ~18.552.766.464 B |
| Red | 0 B |

Aceptación técnica:

- 12/12 contractualmente válidos;
- 0 invalid;
- 0 retries;
- raw diagnostics completos;
- distribución PASS/FAIL/ABSTAIN reportada;
- comparación humana tras freeze;
- cero promoción automática.

Parada:

- identidad/preflight/recursos;
- primer fallo contractual sistémico;
- >2 errores en primeras 5 llamadas;
- presión o proceso GPU ajeno;
- contexto/red prohibidos;
- fallo de persistencia.

## 10. Riesgos

- Qwen puede seguir etiquetando mal severidad aunque el contrato sea válido;
- contract validity no implica accuracy;
- LIMITED/UNKNOWN reducen cobertura por diseño;
- un solo revisor y development reutilizado;
- 12 vistas solo validan viabilidad inicial;
- quality sigue sin relevance/representativeness;
- no prueba mejora de selector/preguntas/geolocalización.

## 11. Plan D115-D118

### D115 — relevancia, distintividad y representatividad

**Objetivo:** tres señales separadas: stable relevance, intrinsic/panel
distinctiveness y cell representativeness. No score único.

**Archivos previstos:** core/policy/schema/runners/tests e informe D115 en
`research/`, `config/`, `schemas/`, `scripts/`, `tests/`, `docs/`.

**Dependencias:** D114 GPU validada si se usa quality automática; D113.1; D111
labels; geometría hash-bound. Query/rank/score/GT prohibidos.

**CPU:** contratos, tokenizer/schema/adversariales, dimensión aislada, cache y
determinismo.

**GPU propuesta:** una carga, máximo 150 calls (50×3), cero retries, solo tras
autorización. Pico <=19 GiB, pared <=20 min.

**Métricas:** coverage/abstain/error, TP/FP/TN/FN, false passes, precision,
false-fail, grupos candidato/SHA/secuencia, latencia.

**Aceptación:** outputs válidos, cero falsos pases en negativas/unverifiable,
seguridad antes de cobertura. Dimensión fallida queda NOT_ELIGIBLE.

**Parada:** mismatch, contexto prohibido, >2 errores primeras 10, presión GPU,
contract failure sistémico.

### D116 — S2 automática y búsqueda escalonada

**Objetivo:** alternativas A0 abstain, A1 CPU+geometry, A2 señales completas, A3
guard exterior y A4 distintividad solo como desempate. Una vista por candidato.

**Dependencias:** predicciones D114/D115 congeladas; D112 inmutable; compositor
D113.1.

**Tests CPU:** missing/abstain/error ineligible, matching global, interior→otras
interiores→secuencias→exteriores→abstención, determinismo, no ranking/GT.

**Métricas:** selected/insufficient, false selections, selector precision, recall
S2-H, interior/exterior, reemplazos, redundancia, panel slots, coste.

**Aceptación:** 0 false selections, 0 selección con dimensión faltante, candidatos
preservados, determinismo. Después cobertura.

**Presupuesto:** CPU <=60 s/replay, RAM <=2 GiB, GPU/red 0.

**Parada:** primer false selection, fuga o no reproducibilidad.

### D117 — comparación S0/S2-H/S2-A con V1

**Objetivo:** mismo questioner/prompt/modelo, cambia solo selector/fuente de
señales.

**Dependencias:** S2-A D116 congelada y autorización separada; revisión ciega.

**GPU:** una carga, máximo 24 inferencias (8 paneles×3), cero retries, <=19 GiB,
pared <=30 min.

**Métricas:** validez, ASK/STOP apropiado, grounding, discriminación,
respondibilidad, presuposición, referencias internas, panel incompleto, tokens y
latencia. No geolocalización.

**Aceptación:** denominador completo, revisión ciega, 0 preguntas sobre vistas no
aceptadas, no regresión en grounding/respondibilidad. Decisión humana expresa.

**Parada:** contaminación, output/persistencia sistémicos, presión, >20 % inválidos
en primeras cinco.

### D118 — integración DialogueVPR

**Objetivo:** integrar solo policy promovida, opcional y disabled por defecto.

**Dependencias:** decisión D117 `PROMOTE_S2A`, perfil D098 nuevo, licencias,
artefactos hashados, presupuesto coexistencia medido.

**Diseño:** validación startup sin modelos, carga lazy, selected/insufficient,
fallback textual, ranking/score intactos, caché read-only, circuit breaker.

**Tests CPU:** disabled exacto, config/hash/path, fallback, ranking invariante,
idempotencia/SSE/concurrencia/cuotas/capabilities/regresión FreeText.

**GPU smoke:** separado, una carga/una llamada, nueva autorización; cero inferencia
al despliegue.

**Aceptación:** disabled preserva runtime byte a byte, habilitado no altera Top-10,
fallback completo, cero red/retries/startup inference.

**Parada:** cambio ranking, fuga, corrupción, readiness incorrecto, presión,
perfil no aprobado o retry.

## 12. Gate global

D115 no comienza automáticamente. Si D114 GPU falla, se detiene el linaje quality
o se rediseña con otra identidad. Si D115 no valida todas las dimensiones, D116
se abstiene. Si D116 no produce S2-A segura, D117 se reduce. D118 requiere
decisión humana explícita tras D117.
