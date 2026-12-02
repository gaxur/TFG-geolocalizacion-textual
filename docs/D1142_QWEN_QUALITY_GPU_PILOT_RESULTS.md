# D114.2: piloto GPU v2 del evaluador de calidad Mapillary

## 1. Resultado ejecutivo

El piloto D114.2 completó una carga y 12 inferencias Qwen3-VL-8B bajo el contrato
D114 con XGrammar verificado dentro del contenedor.

```text
CONTRACT_VALID_12_OF_12
PASS = 8
FAIL = 4
ABSTAIN = 0
ERROR = 0
RETRIES = 0
CONTINUE_VALIDATION
NOT_PROMOTED
NOT_FED_TO_D112
```

La validez contractual queda demostrada en esta muestra. La validez visual es
preliminar: hubo 3 falsos rechazos entre 11 vistas humanamente aceptables. Solo
había una referencia negativa, por lo que cero falsos pases no demuestra seguridad
general.

## 2. Preflight

### Identidades

- request v2 SHA:
  `7cfc2e2a1a5e40ec5ecfe751c8786f79d69a6fd199de3e12135fbe7275aecbfc`;
- image ID:
  `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df`;
- image manifest SHA:
  `54911117a0fec58231cb9b1d53f2f149cd04b5beaefe23cf31b4356ca830b649`;
- preflight SHA:
  `abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39`;
- wrapper SHA:
  `de36603d909c9d6781221b2dcc174803da81da00209bbd701fa6a87d34b7272a`;
- worker base SHA:
  `b1ef3f91a3bf04da693ce0037cc4dcdaf9fb442ba15d15fc50da34b29a5afe9b`.

### Preflight interno

- XGrammar 0.2.1;
- apache-tvm-ffi 0.1.9;
- bindings/adaptador HF hashados;
- tokenizer vocab 151936;
- EOS 151643/151645;
- 985/985 replays;
- 599 combinaciones inválidas;
- 6/6 adversariales ERROR;
- máximo 41 tokens bajo budget 96;
- CUDA no inicializada;
- sin LMFE fallback.

El wrapper fail-fast se ejecutó dentro de la imagen antes de delegar al worker.

### Fixture/autorización

- mismas 12 vistas D114;
- selection ID `d114-sample-sha256-759321dd...e0fbf`;
- fixture SHA
  `22596627422c9bad5e2d83e6b432547d8808a438680107abe14d63cd732a0767`;
- autorización SHA
  `0849c886ad5775937cc905ec73b817917f6ced259d2edf5f4e2da23e999feefc`;
- 12/12 bytes íntegros;
- labels humanas ocultas hasta commit.

### Recursos antes de carga

- RAM disponible ~76,99 GB;
- memory PSI 0;
- swap casi llena sin presión;
- único proceso GPU D098;
- Ollama vacío;
- contenedores/session intactos.

## 3. Ejecución

Modelo:

```text
Qwen/Qwen3-VL-8B-Instruct
revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
BF16 / SDPA / local-only
```

Protocolo observado:

- 1 carga;
- 12 inferencias;
- 1 imagen/inferencia;
- 0 retries;
- XGrammar;
- 96 tokens máximos;
- 0 red/descargas/GT;
- 0 query/candidato/geometría/rank/score;
- 0 relevance/representativeness;
- 0 selector/questioner.

Run ID:

```text
d114-run-sha256-d7ddb132559c56a557b3591b7f5a4d4e6a92dd3b779c484b81bb890d24846284
```

## 4. Persistencia científica

Por cada vista se conservaron:

- raw exacto y SHA;
- tokens y terminación;
- XGrammar metrics;
- validación JSON/schema/invariantes/mapping;
- observation normalizada;
- prediction D113.1;
- commit por vista.

Comprobaciones:

- 12/12 subdirectorios completos;
- hashes de diagnostic/observation/prediction coherentes;
- 12 terminaciones EOS;
- 25-41 tokens;
- 0 errores de validación;
- diagnostics raw modo 0600;
- run/observations/predictions/commits read-only;
- commit global coincide con run SHA.

No se reparó ningún output.

## 5. Distribución de predicciones

| Decisión | Conteo |
|---|---:|
| PASS | 8 |
| FAIL | 4 |
| ABSTAIN | 0 |
| ERROR | 0 |

Observaciones:

| Severidad | Conteo |
|---|---:|
| NONE | 8 |
| SEVERE | 4 |

| Defecto | Conteo |
|---|---:|
| BLUR | 1 |
| OVEREXPOSED | 2 |
| SEVERE_ARTIFACTS | 3 |

Observability fue `FULL` en las 12 vistas.

## 6. Evaluación humana posterior

Las predicciones/commit fueron congelados antes de abrir D111 fase 1.

Referencias:

- 11 `acceptable`;
- 1 `limited`;
- 0 `reject`.

Matriz:

| | Humana positive | Humana negative |
|---|---:|---:|
| PASS | TP=8 | FP=0 |
| FAIL | FN=3 | TN=1 |

Métricas:

| Métrica | Resultado |
|---|---:|
| Valid outputs | 12/12 |
| Invalid outputs | 0 |
| Decision coverage | 12/12 = 100 % |
| PASS precision | 8/8 = 100 % |
| False-pass count | 0 |
| Conditional FPR | 0/1 = 0 %, no concluyente |
| False-fail rate | 3/11 = 27,3 % |
| Selective accuracy | 9/12 = 75 % |
| Abstention | 0 % |
| Error | 0 % |

Wilson descriptivo:

- PASS precision 8/8: 67,6-100 %;
- false-fail 3/11: 9,7-56,6 %;
- accuracy 9/12: 46,8-91,1 %;
- unsafe pass 0/12: 0-24,2 %.

Cero falsos pases no se interpreta como validación: solo existe una negativa.

## 7. Desacuerdos individuales

Tres falsos rechazos:

1. `image_id=466055857982026`, humana `acceptable`:
   - model: `OVEREXPOSED`, `SEVERE_ARTIFACTS`, SEVERE/FULL.
2. `image_id=472175683900469`, humana `acceptable`:
   - model: `SEVERE_ARTIFACTS`, SEVERE/FULL.
3. `image_id=1821224658046069`, humana `acceptable`:
   - model: `OVEREXPOSED`, `SEVERE_ARTIFACTS`, SEVERE/FULL.

Los raws exactos y hashes permanecen en diagnostics 0600. El modelo parece
sobredetectar severidad/artefactos en estas vistas. No se modifica el mapping para
compensarlo retrospectivamente.

El único negativo humano (`limited`) fue detectado como `BLUR` severo y FAIL.

## 8. Recursos reales

| Recurso | Resultado |
|---|---:|
| Carga | 92,60 s |
| Ejecución | 131,64 s |
| Total aproximado | 224,24 s |
| Latencia media | 3.206 ms |
| Mediana | 2.650 ms |
| p90 | 3.987 ms |
| p95/máximo | 5.541 ms |
| Pico CUDA asignado | 17.846.245.888 B |
| Pico CUDA reservado | 17.894.998.016 B |
| Pico RSS | 18.577.666.048 B |
| Red | 0 B |

## 9. Artefactos

| Artefacto | SHA-256 |
|---|---|
| Fixture | `22596627422c9bad5e2d83e6b432547d8808a438680107abe14d63cd732a0767` |
| Autorización | `0849c886ad5775937cc905ec73b817917f6ced259d2edf5f4e2da23e999feefc` |
| Run | `cc7ab14fe3c81dd6708a8f8dfbc1196652d77e1e7794c78f452db2f8b140ade4` |
| Commit | `5e14602646487e5a2e400a88ea2264b4aa9fc35a72b7fc1f8adbe4d6192840ae` |
| Evaluation | `46ec65489e0ee70083799bce6ddc9ad0bd4456081eb872896698615adefcf5b0` |

Evaluation ID:

```text
d1142-evaluation-sha256-814f2c2705873f8e633a69f7aec2979476cb8c76b72eb7d567bf56d8c78b1cb5
```

## 10. Decisión

```text
CONTINUE_VALIDATION
```

Razones:

- criterio contractual 12/12, 0 invalid, 0 retries: PASS;
- decisiones no triviales: 8 PASS/4 FAIL;
- raw/diagnostics completos;
- 0 falsos pases observados;
- pero 3 falsos rechazos y false-fail 27,3 %;
- una sola negativa y muestra de 12;
- no relevance/representativeness;
- no selector/questioner.

Continuar significa ampliar validación de calidad con un conjunto predeclarado y
más negativos, no integrar ni alimentar D112. No se promueve automáticamente.

## 11. Integridad

- D111-D114.1 intactos;
- D112 no modificado/alimentado;
- D113.2 no repetido;
- H38-H61 cerrado;
- DQ-Pilot no ejecutado;
- GPU volvió al único proceso D098;
- contenedores healthy, sin reinicio;
- sesión activa intacta.
