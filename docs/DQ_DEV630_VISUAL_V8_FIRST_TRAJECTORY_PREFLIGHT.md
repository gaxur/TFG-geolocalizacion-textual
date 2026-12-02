# DQ-DEV.6.30: preflight de la primera trayectoria visual V8

## 1. Decisión

```text
VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION
```

H28/E0 queda propuesta y preparada, pero no autorizada. El presupuesto efectivo
es cero, no existe intento y la raíz futura no se creó.

No se ejecutaron Qwen3-8B, CT2L o Qwen3-VL.

## 2. Selección de consulta

Política predeclarada:

```text
maximum_verified_visual_coverage_then_frozen_cohort_order_v1
```

Criterios:

1. ranking válido de 253 candidatos;
2. cache y plan íntegros;
3. al menos dos proxies visuales;
4. máxima cobertura visual;
5. desempate por orden congelado de cohorte;
6. cero GT, resultados geográficos o resultados perceptuales.

| Consulta | Cobertura | Ranking 253 | Integridad | Orden congelado |
|---|---:|---|---|---:|
| H28 | 4 | PASS | PASS | 1 |
| H29 | 3 | PASS | PASS | 2 |
| H31 | 2 | PASS | PASS | 3 |
| H33 | 4 | PASS | PASS | 4 |
| H36 | 3 | PASS | PASS | 5 |
| H37 | 2 | PASS | PASS | 6 |

H28 y H33 empatan con cuatro proxies. H28 se selecciona por el orden congelado,
no por resultados previos.

```text
Consulta propuesta: H28
Etapa: E0
Alcance: exploratorio development, no validación independiente
```

H38-H61 permanece sellado.

## 3. Plan E0

```text
/tmp/opencode/dq-dev630-v8-h28-e0-preparation-v1/plan.json
```

El flujo futuro exige procesos estrictamente secuenciales:

```text
persistir descripción original
→ Qwen3-8B en_cartographic E0
→ liberar Qwen3-8B
→ CT2L exhaustivo E0 nuevo
→ liberar CT2L
→ construir panel desde ese ranking nuevo
→ Worker V10 una vez
→ liberar Qwen3-VL
→ persistir decisión común
→ preparar revisión ciega si ASK
→ detenerse antes de respuesta humana/E1
```

No se permite coexistencia de modelos, batching, retry, red o fallback generativo.

El ranking H28 histórico SHA
`28f897e8c1dd088308ff4f6076bf4eca2bd3d154fcb84c810c58dfac5d8ff771`
solo demuestra capacidad/integridad. La futura ejecución debe producir una
reformulación `en_cartographic` y un ranking E0 nuevos.

## 4. Preflight actual

### Recursos

```text
/tmp/opencode/dq-dev630-resource-preflight-v1.json
SHA-256 a61d2b50dce3e35c7094bd885eb23a544981d2ca2df6036891c20a038493083c
```

Resultado `stable-swap-v2`:

- Atlas detenido;
- Ollama sin modelos;
- cero procesos compute;
- RAM disponible mínima `97.007.214.592` bytes;
- RAM disponible máxima `97.076.129.792` bytes;
- span `68.915.200` bytes;
- PSI verificado;
- deltas de swap/reclaim/OOM cero.

La GB10 informa memoria dedicada total/libre como `N/A` por memoria unificada. No
se inventa VRAM libre; se exige ejecución secuencial y un preflight inmediatamente
anterior a una futura ejecución.

### Qwen3-8B textual

```text
/tmp/opencode/dq-dev630-qwen-text-snapshot-preflight-v1.json
SHA-256 119efdaf2b613d044a334796ea4719f1def432e553aaa5324822876379f79466
```

Verificado sin Torch/Transformers/GPU:

- modelo `Qwen/Qwen3-8B`;
- revisión `b968826d9c46dd6066d109eabc6255188de91218`;
- manifest `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`;
- cinco shards y 399 tensors;
- 16.381.470.720 bytes lógicos;
- Apache-2.0;
- cero modelos cargados.

### CrossText2Loc

El `--check-startup` CPU verificó:

```text
checkpoint d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d
CLIP       3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02
CVG commit 6910d2747a94fbe985309bde60cd4732bcbbf50f
gallery    madrid-50m exactamente una
models_loaded false
cuda_initialized false
```

El plan H28 fija también runtime config, región, `utils.py`, universo 253 y F511.

### Qwen3-VL y runtime V8

```text
Runtime final DQ-DEV.6.29:
227095329cfde966b335c6a3c43d56633c6e254055a1fffc8c66cb3ee48c7c3a

Policy V8:
3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73

Worker V10:
3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546

Docker F511:
sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
```

Perfil, catálogo de 12 candidatos, cache Mapillary y hashes pasaron. El runtime
continúa desactivado y el selector F3 legacy sigue por defecto.

### Informe consolidado

```text
/tmp/opencode/dq-dev630-v8-h28-e0-preflight-v1.json
SHA-256 875b1a4aa93c3607aecb30c2b1212f30106cc11dc92655387e9200346e42c23f
status PASS
```

## 5. Recursos estimados

Estimaciones, no mediciones de la futura ejecución:

| Componente | Evidencia disponible |
|---|---|
| Qwen3-8B | 16.381.470.720 bytes lógicos de tensores |
| CT2L H28 | latencia histórica 7.967,35 ms |
| Qwen3-VL | 17.884–18.468 MiB observados |
| Qwen3-VL load | 92.994,53–99.339,58 ms observados |

No se autoriza ni presupone que los tres modelos coexistan. Deben cargarse y
liberarse secuencialmente.

## 6. Presupuesto físico propuesto

```text
Qwen3-8B textual  máximo 1 call / 1 load
CT2L              máximo 1 retrieval / 1 load
Qwen3-VL-8B       máximo 1 call / 1 load
Visual tokens     máximo 512
Retries           0
Fallback          0
Batching          false
```

Estos límites no están autorizados.

Solicitud actual:

```text
/tmp/opencode/dq-dev630-v8-h28-e0-preparation-v1/authorization.request.json

status PENDING_NEW_EXPLICIT_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
human_answers_permitted false
e1_permitted false
```

No reutiliza autorizaciones históricas.

## 7. Persistencia preparada

La raíz futura, actualmente ausente, es:

```text
/tmp/opencode/dq-dev630-v8-h28-e0-run-v1
```

El plan exige conservar:

- descripción original;
- transcript E0;
- request/raw/reformulación/telemetría Qwen textual;
- request/ranking exhaustivo/telemetría CT2L;
- contexto, aliases, schema, cache y auditoría visual;
- request/profile Worker V10;
- raw, telemetry, response, sidecar, commit o failure V10;
- decisión común ASK/STOP/ABSTAIN/ERROR;
- lineage y supervisor;
- paquete ciego si existe ASK.

Raw Qwen3-VL debe persistirse antes del postprocesamiento.

## 8. Revisión ciega

La plantilla permanece vacía hasta existir un ASK:

```text
status NOT_MATERIALIZED_UNTIL_ASK
review_performed false
answer_question false
advance_e1 false
```

Oculta GT, coordenadas, candidato correcto, ranking, scores e históricos. STOP,
ABSTAIN y ERROR no generan una pregunta ficticia.

No se solicita respuesta humana en E0. E1 requiere respuesta real y autorización
separada.

## 9. Comando exacto futuro

```bash
/home/dataai/Projects/vllm-docker/.venv/bin/python /tmp/opencode/tfg-integrated-app/scripts/run_dq_dev630_visual_e0.py --mode execute --plan /tmp/opencode/dq-dev630-v8-h28-e0-preparation-v1/plan.json --authorization /tmp/opencode/dq-dev630-v8-h28-e0-preparation-v1/authorization.request.json --resource-preflight /tmp/opencode/dq-dev630-resource-preflight-v1.json --output-root /tmp/opencode/dq-dev630-v8-h28-e0-run-v1
```

Este comando no puede ejecutarse con la solicitud actual. El runner exige una
autorización posterior aprobada y además bloquea expresamente `execute` hasta que
un supervisor posterior quede ligado a esa nueva identidad.

## 10. Validate-plan-only

Se ejecutó exclusivamente:

```text
DQ_DEV630_PLAN_VALIDATION_PASS
subprocess_started false
models_loaded 0
physical_inferences 0
authorization_consumed false
output_created false
```

No existe `attempt.json` ni raíz de ejecución.

## 11. Identidad final

```text
/tmp/opencode/dq-dev630-v8-h28-e0-final-manifest-v1.json
SHA-256 3d6e2cb3c6d7956139b5650119d7588c1ea4c419e9d2cf30281907364cb31b56
```

Estado:

```text
VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
attempt_created false
models_loaded 0
physical_inferences 0
human_answers_requested 0
e1_executed false
```

## 12. Riesgos y bloqueos

- H28 es development y contribuyó al diseño V8; no valida generalización.
- Solo 12/253 candidatos tienen proxy en el catálogo runtime.
- La GB10 usa memoria unificada y no informa VRAM dedicada libre.
- El estado de recursos debe revalidarse justo antes de ejecutar.
- El supervisor de ejecución real todavía debe ligarse a una autorización nueva.
- El ranking E0 futuro debe ser nuevo; no puede reutilizarse el histórico.
- Un ASK requiere revisión perceptual antes de presentarlo a una persona.
- E1 y respuestas humanas no están autorizados.
- H38-H61 sigue sellado.

## 13. Solicitud de decisión

Para avanzar se requiere una autorización expresa nueva que, como máximo, permita
exclusivamente H28/E0 con:

```text
1 Qwen3-8B textual
1 CT2L exhaustivo
1 Qwen3-VL-8B
1 carga máxima por modelo
0 retries
0 fallback
sin respuesta humana
sin E1
```

La autorización debe enlazar el manifest final, plan, preflight, perfil runtime,
workers, modelos, destinos y presupuesto. Superar el preflight no concede permiso.

## 14. Preservación

- cero inferencias y cargas;
- cero GPU compute;
- selector legacy activo;
- DQ-Pilot no implementado;
- comparación no iniciada;
- Verificador OSM/reranker intactos;
- V7/V8/resultados históricos intactos;
- GT no usado;
- H38-H61 sellado;
- sin commit, push, PR o merge.

DQ-DEV.6.30 se detiene a la espera de decisión del operador.
