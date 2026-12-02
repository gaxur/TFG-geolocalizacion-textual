# D113.2: piloto Qwen3-VL-8B para calidad técnica

## 1. Resultado ejecutivo

El piloto autorizado ejecutó una carga Qwen3-VL-8B y 50 inferencias físicas sobre
las 50 vistas D111, sin red, descargas, GT, contexto de candidato, geometría,
rankings, scores o etiquetas humanas. Las predicciones se congelaron antes de
abrir la revisión D111.

Resultado:

```text
TECHNICAL_EXECUTION_COMPLETED
SCIENTIFIC_QUALITY_GATE_FAILED
48/50 ERROR
2/50 ABSTAIN
0 PASS
0 FAIL
NOT_ELIGIBLE_FOR_D112
```

El fallo no es GPU ni de carga. El modelo generó 48 combinaciones de decisión y
reason codes incompatibles con el contrato estricto. No se repararon, reinterpretaron
o reintentaron.

D113.2 no demuestra calidad predictiva ni mejora frente al screening CPU. La
variante exacta debe detenerse. Cualquier revisión de prompt/schema sería un nuevo
experimento con identidad y autorización nuevas.

## 2. Preflight

### Request

```text
config/d1132_qwen_quality_protocol.request.json
SHA-256: 63be3e851ed1474d16637029a7af9c8c8c4578d88ce4690dc5c21016f3e5b28e
```

Límites:

- una carga;
- máximo 50 inferencias;
- una llamada por imagen;
- cero retries;
- quality-only;
- sin selector/questioner/relevance/representativeness.

### Modelo

- `Qwen/Qwen3-VL-8B-Instruct`;
- revisión `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`;
- ruta local exacta;
- 17.545.917.782 B;
- cuatro shards con hashes históricos verificados;
- BF16, SDPA, local-only;
- cero descargas.

### Imágenes

- 50/50 disponibles;
- 50 IDs y SHA únicos;
- 6.342.781 B;
- tamaño/SHA verificados;
- fixture ciega sin labels, candidates, queries o geometría.

### Recursos

Antes de la carga:

- RAM disponible ~76,3 GB;
- memory PSI avg10/60/300 = 0;
- swap casi llena pero sin presión activa;
- único proceso GPU: API D098 PID 2577213, 17.817 MiB;
- Ollama sin modelos;
- contenedores healthy;
- sesión activa intacta.

## 3. Incidente de preflight v1

La primera invocación terminó antes de importar Torch, cargar modelo o inferir.
La comprobación de privacidad interpretaba al revés los booleanos: `false`
significaba que el campo prohibido estaba ausente.

Se registró:

```text
model_loads = 0
physical_inferences = 0
retries = 0
```

El worker se corrigió, recibió nueva identidad y se generó una autorización v2.
No se reutilizó la autorización v1. No fue un retry de inferencia.

Worker final SHA:
`238a6aeccac17a296b8f419a258bd61793d1f0347f7488e30065c71fa51bfc9e`.

## 4. Ejecución física

### Identidad

```text
fixture_id:
d1132-fixture-sha256-00a18b1f8350a5e5cff87b47c4494551110c0ef17e93dbdeb02a978c656f1830

authorization_id:
d1132-authorization-sha256-aabad08b59f297ea32bb965d505ac8c7008fb2ba4236b0e2b0e98f90dd46b906

predictions_id:
d1132-predictions-sha256-7d4c510b22aa86079d81043a6dd9eecfe2737e7f7dadee5e417b21b0396eb23b
```

### Protocolo observado

- 1 carga;
- 50 inferencias;
- 0 retries;
- 0 red/descargas;
- human labels no usadas;
- candidate IDs, query, geometría, ranks, scores y GT no usados;
- relevance/representativeness/selector/questioner no ejecutados.

### Salida

| Estado | Conteo |
|---|---:|
| Valid | 2 |
| ERROR | 48 |
| ACCEPT válido | 0 |
| REJECT válido | 0 |
| REVIEW válido | 2 |

Errores contractuales:

| Mensaje | Conteo |
|---|---:|
| `ACCEPT exige USABLE_SCENE único` | 39 |
| `REVIEW sin ambigüedad explícita` | 6 |
| `decisión de calidad incompatible` | 3 |

Los dos outputs válidos:

- `REVIEW [BLUR, PARTIAL_SCENE]`;
- `REVIEW [OBSTRUCTED_LENS, PARTIAL_SCENE]`.

Ambos se mapearon a ABSTAIN.

## 5. Evaluación humana posterior

Las predicciones se comprometieron antes de cargar
`d111-phase1-locked.json`. Después se realizó el join por SHA.

Referencias humanas entre errores:

- 43 acceptable;
- 4 limited;
- 1 reject.

Referencias de las dos abstenciones:

- una acceptable;
- una limited.

Métricas:

| Métrica | Resultado |
|---|---:|
| Total | 50 |
| TP / FP / TN / FN | 0 / 0 / 0 / 0 |
| Decision coverage | 0/50 = 0 % |
| Abstention | 2/50 = 4 % |
| ERROR | 48/50 = 96 % |
| False-pass count | 0, no interpretable sin PASS |
| Unsafe-pass rate | 0/50, trivial |
| PASS precision | N/A |
| Conditional FPR | N/A |
| False-fail rate | N/A |
| Selective accuracy | N/A |

No se presenta `false_pass_count=0` como éxito: el modelo no produjo decisiones
PASS válidas.

Comparación CPU:

- CPU warning screen: cobertura 100 %, 6 falsos pases;
- Qwen gate: cobertura 0 %, 48 errores y 2 abstenciones.

Ninguno es apto para alimentar D112.

## 6. Recursos reales

| Recurso | Medición |
|---|---:|
| Carga modelo | 98,61 s |
| Ejecución 50 vistas | 206,80 s |
| Total aproximado | 305,41 s |
| Latencia media por vista | 2.160 ms |
| Mediana | 1.774 ms |
| p90 | 3.344 ms |
| p95 | 4.061 ms |
| Máximo | 4.192 ms |
| Pico CUDA asignado | 18.089.137.664 B |
| Pico CUDA reservado | 18.184.404.992 B |
| Pico RSS | 18.552.766.464 B |
| Red | 0 B |

## 7. Artefactos y hashes

| Artefacto | SHA-256 |
|---|---|
| Fixture | `33eb6284e285dfd433a3e3723fd3255ea29e00b0be1d08c1382e4c6b52723050` |
| Authorization v2 | `546171918223e6fa05725c2c18da8656cb04af6d093e94771059fd33d01ebbad` |
| Predictions | `bfa66fb51e689138450a39ddc865168b865b4beedbee2f6001d600ecf9010e0f` |
| Commit | `e6560d7cbb9bb74e99a5cfe4d72f6ce7d05012ea22ece4759be62b56386e852c` |
| Evaluation | `6bb04c6f8eac7930035838ddfe76f0beedc868168ef8ae4aa6b81d3acbc704e8` |

Evaluation ID:
`d1132-evaluation-sha256-579af6edcf640179cf485982e94edc95f339c578d6f19396025e58187822c553`.

## 8. Decisión

La variante D113.2 exacta no continúa:

- incumple el gate de 0 outputs inválidos;
- 96 % son errores contractuales;
- cobertura de decisión es 0 %;
- no puede estimarse precisión de PASS;
- no puede alimentar D112;
- no justifica integración o promoción.

No se recomienda relajar el parser ni reparar salidas retrospectivamente. Una
posible continuación sería diseñar un contrato estructurado más simple donde la
decisión y razones sean coherentes por construcción, validarlo en CPU/tokenizer y
solicitar una autorización nueva. Esa tarea no forma parte de D113.2.

## 9. Limitaciones

- 50 vistas development y un revisor;
- class imbalance: solo seis negatives;
- prompt/schema no demostraron cumplimiento robusto;
- no relevance o representativeness;
- no selector/questioner/geolocalización;
- un modelo/prompt/decoder concreto;
- no generalización.

## 10. Integridad

D112 no recibió predicciones. D109-D113.1 permanecen intactos. No se abrió
H38-H61 ni se ejecutaron CT2L, FreeText, DialogueVPR o DQ-Pilot. La API D098,
contenedores y sesión permanecieron activos e intactos.
