# D106.1: worker GPU preparado y congelado

## Estado

`IMPLEMENTADO`, `PROBADO CON DOBLES CPU`, `PERFIL PENDIENTE`, `CERO GPU` y
`NO INTEGRADO EN FREETEXT-V1`.

## Diferencias D105/D106.1

D105 ejecutaba Qwen3-VL/XGrammar y validaba directamente `validate_compact()`.
D106.1 conserva carga, imágenes, multimodal, XGrammar, timeout, telemetría,
fallback, commit y cleanup, pero sustituye la validación terminal por:

```text
raw generado
→ json.loads
→ Draft 2020-12
→ materialize() D106
→ cláusula host
→ decisión final hash-bound
```

El worker D105 histórico no se modifica.

## Evidencia diagnóstica

`generation-diagnostic.json` se publica localmente con modo 0600 después de decode
y antes de validación. Conserva raw acotado a 4.096 caracteres, SHA del raw
completo, tokens, terminación, métricas XGrammar y estados JSON/Draft/semántica.

No contiene prompt, token IDs, logits, imágenes, secretos o coordenadas. Nunca se
expone como pregunta pública ni implica éxito. En fallo se conserva y no hay
commit. En éxito, `commit.json` liga sus bytes junto a response y telemetría.

## Semántica terminal

ASK válido materializa core, cláusula host, refs compactas/resueltas y hashes.
STOP conserva motivo visual y no añade pregunta. Errores técnicos publican fallback
separado y emergency sidecar.

Éxito exige response, telemetry completed, diagnostic y commit coherente. Un
output-root con artefactos previos se rechaza antes de cargar. Cero retries.

## Pruebas

Se probaron ASK/STOP completos, materialización, refs, longitudes, repetición,
JSON/Draft/materialización inválidos, XGrammar, timeout, carga fake, sidecar raw,
fallback, commit, output-root usado, perfil pendiente y tamper.

```text
109 tests D098-D106.1: PASS
10 tests LMFE aplicables: PASS
2 históricos no ejecutables por raw I01 ausente
```

## Perfil

Perfil: `d1061-qwen3-vl-8b-uncertainty-smoke-20261117-v1`.
Ruta: `/tmp/opencode/d1061-uncertainty-worker-final-v1/profile.json`.
Estado pendiente, `approved=false`, GPU deshabilitada.

| Artefacto | SHA-256 |
|---|---|
| Perfil | `dc3938ed3797db05ac0fc320e012a8cce50a0d5f8ee0d6fa19523f12e4796d35` |
| Contexto | `9da2522a17de91d71870d2ca03346a34a1a8990bf44fa1c5e71e273d38b4cf10` |
| Request | `3e309417a11aaf0b409bb0363ea0d8a78e3ae9d8599bac186462deb0265a6f45` |
| Alias map | `9f8d9abd5029634f5b6ec5a84f893dbecfdbd309395b6efc7f5d42f37ea23bb4` |
| Decision schema | `0309dcf69a9b08f5a657bc34dbcddfc8b27b906122315a99836770dab577c988` |
| Policy | `2f3a6fddee3d192898672bea473cd026561b708da9529d3f82265da6f8f2240f` |
| Execution module | `e7094b46f5d69b627745a5c5ce964708bcdf372a7f6b8913486f0f3f165c4ed9` |
| Materializer | `b82e7a4dfd8a1c05d1ecc60863771a6ad28dcff5a6acec9d5a73f7a194debaa3` |
| Telemetry | `245ae65725f2b6bfa0015832174177101d947c1c628d5808d6f17a18eba9068d` |
| Profile schema | `19d060810c46ce133210daa311157e5944478f668184834d5023e8259e9d8f31` |
| Diagnostic schema | `ea3bfe709d4e55a5f5800cc6f9692d2f5020f093cee4cbdeb1f73b42b8353ad0` |
| Worker | `4120a38c68b793bcbf9414579e968588c6aa9022a746758ee8085fd0d18836dd` |

El perfil D106 CPU anterior `2dc9836d...c396` permanece intacto y no se reutiliza.

## Comando previsto

Tras autorización y materialización aprobada del perfil:

```bash
python scripts/qwen3_vl_uncertainty_question_worker_d106.py \
  --profile /tmp/opencode/d1061-uncertainty-worker-final-v1/profile.json \
  --policy config/dialogue_visual_uncertainty_d106_v1.json \
  --inventory /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/mapillary/d004-buffer100m/inventory.json \
  --model-root /home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8 \
  --root /tmp/opencode/d1061-uncertainty-worker-final-v1 \
  --authorized-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary \
  --output-root /tmp/opencode/d1061-uncertainty-worker-final-v1/run
```

D103 permanece: FreeText-v1 es la única base; no se integra aún el questioner.
