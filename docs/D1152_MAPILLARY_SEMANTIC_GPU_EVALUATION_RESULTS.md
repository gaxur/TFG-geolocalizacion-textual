# D115.2: evaluación GPU de señales semánticas Mapillary

## 1. Resultado ejecutivo

D115.2 completó la campaña autorizada de relevancia estable y suitability visual:
77/77 inferencias, una carga, cero retries y cero ERROR. La ejecución técnica es
válida, pero suitability produjo un falso PASS sobre una referencia humana
`partially_representative`, incumpliendo el gate primario.

```text
PREFLIGHT_PASS
MODEL_LOADS = 1
RELEVANCE_CALLS = 50
SUITABILITY_CALLS = 27
TOTAL_CALLS = 77
PASS = 66
ABSTAIN = 11
FAIL = 0
ERROR = 0
RETRIES = 0
CLOSE_WITH_FALLBACK
NOT_FED_TO_D112
```

La simulación S2-A seleccionaría 10/18 candidatos, incluido el falso PASS. Por
ello las predicciones no se proyectan a D112 ni se promueven.

## 2. Autorización e identidades

Request D115.1 inmutable:

```text
config/d1151_semantic_evaluators_gpu.request.json
SHA-256 04319cb961dbd06925ca42ca7c825aae5fd067c18cbd106ef6f0747a397147d0
approved=false
```

Autorización independiente:

```text
/tmp/opencode/d1152-semantic-gpu-authorization-v1/authorization.json
authorization_id d1152-authorization-sha256-aa56a187142f238209518bc5717f440fd19c0d27f69a32969554d4dfda86a18f
SHA-256 d9a0167f2f5a95e17e549a0eee1640a07f59da6889798db5b13502beb1af8c34
```

Identidades principales:

| Artefacto | SHA-256 |
|---|---|
| Fixture | `08bdb718ac849e6eeffc2587ba86f4e13a112bb09c14a7b9be8bff4f04b20805` |
| Preflight v4 | `27f4358f502e8764d9cdd9b3a9807b62c5b02dbaa99c49b89ccb860227db5830` |
| Contract | `ddaa249677bc9bcf44487d4acd9eb2061b00aa775b6c68c0296121620bcad087` |
| Worker core | `4f4ce314886085048d17d1a2f640e949a7abdb115d615b8a0f8e563b2ce10199` |
| GPU worker | `a90f257af970bb70abf21863590072dbee6bed5267650c5dfc2bbe0e04a6c6f7` |
| Wrapper | `d11bdc1c66455ecd0c898910c528de2921a42538a6886c8fa8a97bc13836b020` |
| Relevance schema | `828667bbf088f2901620cda51f04bfb9d7541c26186333150620957195a164b9` |
| Suitability schema | `a6d9eabfbf02e1afe0b6057409f95353c544328cfa890a7966f73d01fb4c3d4b` |

Modelo:

```text
Qwen/Qwen3-VL-8B-Instruct
revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
BF16 / SDPA / local-only
```

## 3. Preflight

Pasaron:

- request y hashes exactos;
- Image ID Docker D114.1;
- cuatro shards del modelo;
- fixture 50 imágenes/27 interiores;
- privacidad sin labels/GT/query/geografía/rank/score;
- XGrammar 0.2.1, bindings y adaptador HF;
- 192/192 relevance;
- 64/64 suitability;
- 768 mappings y 0 PASS exterior;
- caches/tmpfs y output parent write/fsync/read/delete;
- rootfs read-only, red none, cap-drop ALL;
- ~76,14 GB RAM disponible y PSI cero;
- único proceso GPU D098;
- Atlas healthy y sesión activa intacta.

## 4. Persistencia e integridad

Run:

```text
/tmp/opencode/d1152-output-v1/run/run.json
SHA-256 747bfed0e3c32254afd8239a68a2f0781ad2ebe3f6176021a2d381f621e9be45
```

Commit previo a labels:

```text
/tmp/opencode/d1152-output-v1/run/commit.json
SHA-256 ee0b8dc76996e2eb96b73b7ac2f897578153a46d2ea77aae3a036a236d3b0f98
status committed_before_labels
```

Comprobaciones:

- 77 task directories;
- 77 diagnostic/observation/prediction/commit;
- hashes internos coherentes;
- 77 EOS;
- 31–46 tokens;
- 50 relevance image-only sin context SHA;
- 27 suitability con context SHA;
- 27 task IDs association-aware únicos;
- cero retries, network, GT, query o rankings.

## 5. Resultados de inferencia

Global GPU:

| Outcome | Conteo |
|---|---:|
| PASS | 66 |
| ABSTAIN | 11 |
| FAIL | 0 |
| ERROR | 0 |

### Relevance

Observaciones:

| Observación | Conteo |
|---|---:|
| YES/SUFFICIENT/NONE/FULL | 33 |
| YES/SUFFICIENT/PARTIAL/FULL | 10 |
| YES/SUFFICIENT/PARTIAL/PARTIAL | 6 |
| NO/ABSENT/DOMINANT/PARTIAL | 1 |

Mapping: 43 PASS y 7 ABSTAIN.

### Suitability interior

| Observación | Conteo |
|---|---:|
| BROAD/SUFFICIENT/FULL | 23 |
| BROAD/SUFFICIENT/PARTIAL | 4 |

Mapping: 23 PASS y 4 ABSTAIN.

Las 23 exteriores añaden ABSTAIN host sin llamada GPU.

## 6. Evaluación development

Artefacto final:

```text
/tmp/opencode/d1152-semantic-evaluation-v2/evaluation.json
SHA-256 9cbdc5f9519f76be7fb669fb1fe3b98a865c999a97684cb219624d20231c3801
```

### Relevance

Referencias:

- 42 relevant stable;
- 6 generic usable;
- 1 irrelevant;
- 1 unverifiable.

| Métrica | Resultado |
|---|---:|
| PASS | 43 |
| ABSTAIN | 7 |
| ERROR | 0 |
| Coverage | 43/50 = 86 % |
| TP | 43 |
| FP | 0 |
| FN | 0 |
| TN | 0 |
| PASS precision | 100 % |
| False-pass count | 0 |

La única referencia `irrelevant` quedó ABSTAIN; por tanto no existe una decisión
negativa y seguridad/recall negativo son inconclusos. Cero FP no valida relevance.

### Suitability

Referencias:

- 38 representative;
- 10 partially representative;
- 2 not representative.

Resultados combinando 27 calls interiores y 23 ABSTAIN exteriores:

| Métrica | Resultado |
|---|---:|
| PASS | 23 |
| ABSTAIN | 27 |
| ERROR | 0 |
| Coverage | 23/50 = 46 % |
| TP | 22 |
| FP | 1 |
| FN | 0 |
| TN | 0 |
| PASS precision | 22/23 = 95,7 % |
| False-pass count | **1** |

Falso PASS:

```text
image SHA 64244d37cfc622792008576e04c4c0b9ef291971533d39eff55c59851583365b
human reference partially_representative
model observation BROAD / SUFFICIENT / FULL
association STRICT_INTERIOR / geometry SUPPORTED
```

El caso muestra el límite conceptual: una imagen puede ser amplia e
inspeccionable desde dentro de una celda y aun ser solo parcialmente
representativa para el criterio humano. Sin grounding adicional, suitability no
puede resolver esa diferencia de forma segura.

## 7. Simulación S2-A offline

Composición usada:

- quality D114.8;
- relevance D115.2;
- suitability D115.2;
- 23 exteriores ABSTAIN;
- diversidad/reservas D115;
- core D112 inmutable.

Resultado:

| Métrica | Resultado |
|---|---:|
| Asociaciones completas | 18/50 |
| Candidatos selected | 10/18 |
| Insuficientes | 8/18 |
| Interiores | 10 |
| Exteriores | 0 |

Run ID:

```text
d115-s2a-sha256-d0b957a787dc6324b2a921b3d32388d64252a8d69b542831461e32d593d84981
```

El falso PASS de suitability forma parte de las diez primarias simuladas. Por
eso el resultado no puede alimentarse a D112 ni considerarse operativo.

## 8. Recursos

| Recurso | Resultado |
|---|---:|
| Carga | 94,45 s |
| Ejecución total | 403,57 s |
| Latencia media | 4.011 ms |
| Mediana | 4.354 ms |
| Máximo | 7.435 ms |
| CUDA asignada | 18.100.510.208 B |
| CUDA reservada | 18.188.599.296 B |
| RSS | 18.575.003.648 B |
| Red | 0 B |

La campaña terminó dentro del techo de 480 s.

## 9. Criterios y decisión

| Criterio | Relevance | Suitability |
|---|---|---|
| Outputs contractuales | PASS | PASS |
| 0 ERROR/retry | PASS | PASS |
| False-pass count 0 | PASS descriptivo, inconcluso | **FAIL: 1** |
| Labels ocultas hasta commit | PASS | PASS |
| Promoción automática prohibida | PASS | PASS |

Decisión:

```text
CLOSE_WITH_FALLBACK
```

Razones:

1. Suitability incumple el criterio primario de cero falsos pases.
2. El falso pase es estructural: amplitud visual + cámara interior no demuestra
   representatividad de celda.
3. Relevance tiene una sola negativa, además abstained; no hay validación fuerte.
4. D111 es development reutilizado y single reviewer.
5. No se inicia otra recalibración ni campaña humana/GPU.

Fallback:

- conservar signals como diagnóstico offline;
- relevance PASS no basta para seleccionar;
- representativeness permanece NOT_IMPLEMENTED para uso automático;
- S2-A operativo sigue fail-closed;
- utilizar S2-H/fallback textual-OSM cuando proceda;
- CT2L y rankings intactos;
- no integrar en DialogueVPR ni iniciar DQ-Pilot con estas señales.

## 10. Integridad final

- D111–D115.1 intactos;
- request original pendiente e inmutable;
- cero nuevas anotaciones;
- H38-H61 cerrado;
- D112/D114/DialogueVPR no modificados;
- DQ-Pilot no ejecutado;
- D098 vuelve a ser el único proceso GPU;
- Atlas y sesión activos;
- sin commit, push, PR, merge o despliegue.
