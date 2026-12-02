# D113.1: infraestructura CPU de señales visuales

## 1. Resultado

D113.1 implementa contratos, puerto, caché, compositor, adapter D112 y métricas
para señales visuales por dimensión. Todo permanece offline y fuera del runtime.

Estado:

```text
IMPLEMENTED_CPU
TESTED_SYNTHETIC
CONTENT_ADDRESSED_CACHE_VALIDATED
FAIL_CLOSED_D112_ADAPTER
QWEN_NOT_EXECUTED
NOT_RUNTIME_INTEGRATED
```

Componentes:

- `research/visual_signal_infrastructure_d1131.py`;
- `config/visual_signal_infrastructure_d1131_v1.json`;
- `schemas/visual_signal_prediction_d113.schema.json`;
- `schemas/visual_signal_bundle_d113.schema.json`;
- `schemas/visual_signal_cache_entry_d113.schema.json`;
- `schemas/visual_signal_evaluation_report_d113.schema.json`;
- `scripts/run_d1131_cpu_fixture.py`;
- `scripts/validate_d1131_signal_artifacts.py`;
- `tests/test_visual_signal_infrastructure_d1131.py`.

D112 no se modificó.

## 2. Puerto desacoplado

```python
class VisualEvidenceSignalEvaluatorPort(Protocol):
    @property
    def identity(self) -> EvaluatorIdentity: ...

    def evaluate(
        self,
        *,
        image_path: Path,
        image_sha256: str,
        dimensions: tuple[Dimension, ...],
    ) -> tuple[DimensionOutcome, ...]: ...
```

El evaluador físico no recibe:

- candidate ID;
- query/texto;
- geometría;
- rank/score;
- GT.

La asociación a candidato/imagen lógica se añade después. Esto permite evaluar
los mismos bytes una vez y reutilizarlos para varias asociaciones.

## 3. Estados e invariantes

Estados:

```text
PASS | FAIL | ABSTAIN | ERROR | NOT_IMPLEMENTED
```

Invariantes:

| Estado | Label | Abstention reason | Error code |
|---|---|---|---|
| PASS/FAIL | obligatorio y tipado por dimensión | null | null |
| ABSTAIN | null | obligatorio | null |
| ERROR | null | null | obligatorio |
| NOT_IMPLEMENTED | null | `dimension_not_implemented` | null |

Labels permitidos se separan por dimensión. Un evaluator técnico no puede emitir
`representative`; el schema y el validador lo rechazan.

La identidad `prediction_id` incluye asociación, outcome, evaluator y cache
provenance. La identidad física `task_id` excluye candidato, image ID lógico,
ruta y tiempos.

## 4. Evaluator identity

Registra obligatoriamente:

- evaluator ID/version/implementation;
- dimensiones soportadas;
- modelo/revisión/pesos, si existen;
- hashes de prompt, schema, generación, preprocessing y policy;
- uso de modelo/CPU;
- flags de red, GT, query, candidato y geometría.

D113.1 exige que red, GT, query, candidato y geometría sean `false` para el
evaluator físico.

## 5. Caché content-addressed

Task ID:

```text
image SHA
+ dimensión
+ evaluator identity
+ output schema
+ preprocessing
+ policy
```

Layout:

```text
cache/entries/<2 hex>/<task_id>.json
```

Propiedades:

- lock por task ID;
- JSON canónico;
- publicación atómica y fsync;
- permisos 0600;
- hit idempotente;
- hash del outcome;
- rutas relativas y symlinks rechazados;
- MISS separado de CORRUPT/IDENTITY_MISMATCH;
- caché corrupta falla cerrado y no reejecuta silenciosamente.

El manifest se deriva de las entradas y conserva task ID, path y hashes. Los
sidecars `.lock` incluyen PID/timestamps operativos y quedan fuera de la identidad
científica.

## 6. Screening CPU conservador

`CpuExtremeTechnicalQualityEvaluator` reutiliza las métricas D110:

- decode/dimensiones;
- fracción extrema oscura/clara;
- contraste grayscale;
- varianza de bordes.

Semántica D113.1:

- defecto extremo inequívoco → FAIL;
- posible blur/uniformidad → ABSTAIN;
- cero warnings → ABSTAIN;
- integridad/decode fallido → ERROR;
- nunca PASS.

Esto corrige el riesgo observado en D113: cero warnings produjo seis falsos pases
si se interpretaba como aceptación.

## 7. Compositor de señales

`compose_signal_bundle()` conserva bloques independientes:

```text
technical_quality
stable_urban_relevance
cell_representativeness
```

Mapeo:

- PASS/FAIL → observed;
- ABSTAIN → abstained;
- ERROR → error;
- NOT_IMPLEMENTED → missing.

Reglas:

- una sola predicción por dimensión;
- mismo candidate/image/SHA;
- dimensiones ausentes materializadas como missing;
- geometría separada;
- ningún score agregado;
- confidence no interviene;
- `complete_for_d112_projection=false` si alguna dimensión requerida no es PASS.

## 8. Adapter D112

`project_complete_bundle_to_d112_annotation()` permanece deshabilitado en la
policy D113.1.

Un bundle parcial no genera annotation D112. En particular:

- quality ABSTAIN no es acceptable;
- relevance NOT_IMPLEMENTED permanece missing;
- representativeness NOT_IMPLEMENTED permanece missing;
- no se inventa `final_decision=accept`.

Existe una ruta contractual futura, cubierta por tests, que solo proyecta cuando:

- tres dimensiones PASS con labels D112 compatibles;
- geometría supported/limited;
- policy de proyección explícita y versionada;
- provenance completo.

## 9. Evaluador de métricas

`selective_metrics()` reporta conteos y rates con numerador/denominador:

- TP, FP, TN, FN;
- ABSTAIN, ERROR, NOT_IMPLEMENTED;
- cobertura de decisión;
- false-pass count;
- unsafe-pass rate + Wilson descriptivo;
- precisión PASS;
- FPR condicional;
- false-fail rate;
- selective accuracy;
- unresolved exposure.

`grouped_selective_metrics()` agrupa por:

- candidato;
- SHA físico;
- secuencia.

`latency_cache_metrics()` separa inferencias ejecutadas de cache hits y calcula
p50/p90/p95/max solo sobre ejecuciones reales.

`build_signal_evaluation_report()` une predicciones congeladas y referencias tras
validar claves/hashes exactos. No permite predicciones extra.

## 10. Fixture CPU sintética

Release:

```text
/tmp/opencode/d1131-cpu-fixture-release-v2/
```

Contiene:

- imagen normal con textura;
- copia byte-exacta asociada a otro candidato;
- imagen extremadamente oscura;
- imagen pequeña;
- cuatro asociaciones;
- tres activos físicos.

Resultado:

| Métrica | Resultado |
|---|---:|
| Predicciones | 16 |
| Evaluaciones físicas | 3 |
| Cache hits | 1 |
| Quality ABSTAIN | 2 |
| Quality FAIL | 2 |
| Quality PASS | 0 |
| NOT_IMPLEMENTED | 12 |
| Bundles | 4 |
| Bundles completos | 0 |
| Annotations D112 | 0 |
| Cache entries | 3 |

Report ID:

```text
visual-signal-report-d113-sha256-2a8b790eb152c4813c01682b302224dfdf79aeb26a4da974b05cbbd2f8040027
```

Hashes de la release:

| Artefacto | SHA-256 |
|---|---|
| Policy | `910181a90c62b03722d03c5a2a750451cbbbe7b7fa1e702fbe51e3f8d4b190e4` |
| Fixture | `ac97d2dc91174377ed83798e05b098e15dcff18696cd4a0fc4cc07282c562b87` |
| Predictions | `e2f380b3c0b9f794f890d95fbb4f66b184d5751214cdb7a9966dbbccd92ff249` |
| Bundles | `b27dde67ab3919514189f7789e609346a195447618fa05526d6e95823eeac9d8` |
| Evaluation report | `bbbe3f800df2ac5a7cf2336462be6ca8918755afdd4182e7d4ec4491556a2beb` |
| Cache manifest | `fc1e2c7b26576f04bd0fb675a5daa3c1bb7bd2cc62d5742e9d26c1fd4f9db057` |

Predictions, bundles, report, manifest y entradas cache se reprodujeron byte a
byte. `telemetry.json` conserva tiempos de pared fuera de identidad y puede variar.

## 11. Tests

Pruebas específicas:

- policy CPU/fail-closed;
- invariantes de estados y labels;
- task ID por bytes/config, no asociación/ruta;
- schema y prediction ID;
- cache miss/hit y reutilización por SHA;
- permisos 0600;
- corrupción/identity mismatch y symlink fail-closed;
- CPU nunca PASS;
- separación de dimensiones;
- composer invariante y sin mezclas;
- adapter parcial produce cero annotations;
- contrato futuro completo compatible con D112;
- métricas con denominadores cero;
- agrupación candidato/SHA/secuencia;
- latencia ejecutada separada de caché;
- ausencia de imports de modelos/red/backend/D112/runtime;
- ausencia de rank/score/query/GT en outputs.

Resultado del ámbito D109-D113.1:

```text
84 passed, 4 subtests passed
```

## 12. D113.2 preparado, no autorizado

Request:

`config/d1132_qwen_quality_protocol.request.json`

Estado:

```text
pending_explicit_authorization
approved = false
gpu_authorized = false
```

Alcance propuesto:

- 50 vistas D111;
- Qwen3-VL-8B revisión `0c351dd...`;
- una carga;
- máximo 50 inferencias;
- una llamada por imagen;
- cero retries;
- quality técnica exclusivamente;
- sin relevance, representativeness, selector o questioner;
- sin texto, candidato, geometría, ranks, scores, GT o labels humanas antes del
  freeze;
- REVIEW→ABSTAIN;
- invalid/timeout→ERROR;
- predictions no alimentan D112.

Presupuesto estimado:

| Recurso | Estimación |
|---|---:|
| Checkpoint local | 17.545.917.782 B |
| Carga histórica | 98,35 s |
| Quality 50 × 1,38 s | 69 s |
| Total | ~167,35 s |
| Pico CUDA | ~18,1 GB |
| Pico RSS | ~18,51 GB |
| Red | 0 B |

Gate de evaluación:

- 0 outputs inválidos;
- false-pass count como primaria;
- abstención reportada, nunca reparada;
- no promoción automática;
- revisión humana obligatoria.

No se fija todavía un threshold de precisión/falsos pases mirando resultados no
ejecutados.

El request D113.2 tiene SHA-256
`63be3e851ed1474d16637029a7af9c8c8c4578d88ce4690dc5c21016f3e5b28e`.

## 13. Limitaciones

- fixture sintética, no accuracy científica;
- CPU screening solo detecta extremos;
- relevance/representativeness siguen NOT_IMPLEMENTED;
- adapter automático D112 deshabilitado;
- no evalúa Qwen quality real;
- no integración runtime;
- métricas agrupadas descriptivas;
- no mejora de preguntas/geolocalización demostrada.

## 14. Reproducción

```bash
python scripts/run_d1131_cpu_fixture.py \
  --policy config/visual_signal_infrastructure_d1131_v1.json \
  --fixture config/visual_signal_fixture_d1131_v1.json \
  --prediction-schema schemas/visual_signal_prediction_d113.schema.json \
  --output-root /tmp/opencode/d1131-cpu-fixture-release-v2

python scripts/validate_d1131_signal_artifacts.py \
  --root /tmp/opencode/d1131-cpu-fixture-release-v2
```

El output root debe no existir.

Runtime al cierre: tres contenedores healthy, health live/ready PASS y sesión
activa `waiting_user`, E2, pregunta 3, SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
