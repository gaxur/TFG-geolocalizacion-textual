# DQ-DEV.5.4: resultado de recuperación H26 A0/R0

## 1. Decisión

```text
FAILED_WITH_OBSERVABLE_DIAGNOSTICS
```

Se ejecutó una única llamada A0/R0 autorizada. Git y la verificación de recursos
pasaron, el modelo se cargó en CPU, pero la transferencia a CUDA falló por falta
de memoria. No se generó ranking, no hubo retry y no se inició A2/R1.

## 2. Identidades

Antes de autorizar coincidieron:

| Artefacto | SHA-256 |
|---|---|
| Adapter V5.3 | `f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff` |
| Supervisor V3 | `2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c` |
| Worker | `d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce` |
| Plan | `b542bdcb85be96cd7f55e253fb3548d1fec971fd1f959b9b8ea47d459f06559e` |
| Request pending | `9b114c254a7e0493c436bbd7030747365e5a22d126c674457bd74600e34df425` |
| Manifest | `72140915ceb24e7c40d914ed1dd0f4b0e6cd833f6ed4ac7683b6d75b5860cc41` |

Call ID:

```text
dialogue-call-sha256-eab89af5f660fb4161f8a47e9103a36d0801de4be619b75f57034c325a62f958
```

ES0, los 253 IDs, checkpoint, CLIP, `utils.py`, región, runtime config, imagen y
ausencia de output previo también pasaron.

## 3. Preflights

### Git CVG actual

```text
/tmp/opencode/dq-dev54-cvg-git-preflight-v1.json
SHA-256 57b27a23bb53b969897347b761599938740378414f6240a8b62c923f11cbcd33
```

Resultado sin GPU:

```text
return code 0
commit 6910d2747a94fbe985309bde60cd4732bcbbf50f
stderr vacío
```

### Recursos

```text
/tmp/opencode/dq-dev54-a0-authorization-v1/resource-preflight.json
SHA-256 c675c56d61b9cc5b486cbdf4692533ae2d0039da6e294750140ef135e2b750fa
```

`stable-swap-v2` pasó antes de la carga:

- D098 único PID GPU permitido: 2577213, 17.817 MiB;
- Ollama vacío;
- RAM disponible 61.858.418.688–62.270.308.352 B;
- span RAM 411.889.664 B;
- PSI some/full bajo umbral en las cinco muestras;
- deltas swap-in/out, direct reclaim, OOM y major faults = 0;
- sesión D098 intacta.

El gate es un gate de presión host previo; GB10 no expone capacidad GPU
libre/total verificable por la ruta NVML usada. Por ello el PASS no demostraba
que una segunda carga CUDA cupiera junto a D098.

## 4. Autorización

```text
/tmp/opencode/dq-dev54-a0-authorization-v1/authorization-ct2l.approved.json
SHA-256 b3b8990cdecc5094689230ec75a4167e9f7505a589f6eb665891e4746eb7c406
```

Autoriza una llamada A0/R0 y queda consumida por `attempt.json`. No autoriza
Qwen, A2, H27, retry, GT o referencias.

## 5. Runtime y comando

Se ejecutó exactamente:

```bash
python scripts/run_dq_dev53_ct2l_adapter.py --plan /tmp/opencode/dq-dev53-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev54-a0-authorization-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev54-a0-authorization-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev53-a0-recovery-v1/run
```

Runtime:

- `docker-f511-observable-v1`;
- image `crosstext2loc-gb10:f511` / `sha256:0775ff...aff72`;
- red none;
- root/código/recursos read-only;
- solo output writable;
- CLIP con basename contractual;
- `safe.directory` CVG específico process-only;
- cero retries.

## 6. Resultado

```text
status:              FAILED
failure_kind:        WORKER_PRE_MODEL_FAILED (clasificación genérica)
fase real:           transferencia del modelo a CUDA
return code:         1
supervisor duration: 7020,037 ms
wall clock:          7,48 s
host max RSS:        24.956 KiB
timeout:             false
stdout bytes:        0
stderr bytes:        2650
ranking:             ausente
```

La etiqueta genérica `WORKER_PRE_MODEL_FAILED` se debe a que el worker no emite
marcadores de fase. El traceback permite una clasificación más precisa:

```text
load_model_components
→ model.eval().to(config.device)
→ torch.AcceleratorError: CUDA error: out of memory
→ ModelCompatibilityError: no se pudo cargar CrossText2Loc
```

Git ya había pasado y los pesos estaban cargados/verificados en CPU. El fallo
ocurrió al mover el modelo a CUDA, antes de cualquier retrieval.

## 7. Artefactos

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `dad215adeebea92bd69141105c035c8f6b2f9cef3d2f4f13aa7af3646d453db3` |
| `supervisor.json` | `4b83ddf3c0ba50d3351a2d9c8c280371a5fe622a4310eb4adc5ec1cc332400be` |
| `worker-request.json` | `04746da23cb01d6aba7f3c644c7887f215e345be3a52ccd9c2d3f6578ba3d624` |
| stderr | `340a32337ad36c419aafee17b760085843f345dd84a4fcec29d5398b94970733` |
| monitor | `80202f210071492de6b083002821a27e10ec5fec2ddf3029d63a46c160e2490f` |

No existe `ranking.json`.

## 8. Recursos durante el intento

```text
/tmp/opencode/dq-dev54-a0-authorization-v1/execution-monitor.json
```

- 8 muestras durante 8,18 s;
- único PID GPU observado: D098 `2577213, 17817`;
- ningún segundo PID llegó a registrarse antes del OOM;
- RAM disponible mínima 58.160.721.920 B;
- swap libre mínima 151.552 B;
- PSI some/full avg10 máximo 2,17 durante la carga fallida.

Tras el fallo, PSI descendió; no hubo terminación o modificación de D098. La
presión transitoria es evidencia operativa y no se atribuye a un retrieval, que
nunca comenzó.

## 9. Idempotencia

La recuperación del intento fallido mediante el supervisor pasó con un executor
que habría abortado si fuese invocado:

```text
IDEMPOTENT_FAILURE_RECOVERY_PASS
executor_invoked = false
```

La autorización está consumida y no puede reutilizarse.

## 10. Ranking y Top-10

No existe ranking ni Top-10. No procede validar scores, universo observado o
métricas. No se consultó GT.

## 11. Integridad

Después del intento:

- D098 único PID GPU, 17.817 MiB;
- contenedores healthy;
- sesión `waiting_user`, pregunta 3;
- session SHA `7e0d6878...012da`;
- main/compose/perfil sin cambios;
- H26 histórico SHA `4ada2986...59fb`;
- DQ-DEV.3, DQ-DEV.5 y DQ-DEV.5.2 intactos;
- no A2, H27, Qwen, GT, H38–H61 o R3/E3.

## 12. Corrección mínima demostrable

El bloqueo actual es de capacidad CUDA concurrente, no de Git, contrato o datos.
No se debe forzar mediante OOM, eviction, terminación de D098, offloading,
cuantización o cambio de modelo.

Antes de otro intento se requiere:

1. una ventana GPU exclusiva en la que D098 no esté activo por razones externas
   a este flujo, sin detenerlo automáticamente; o
2. una medición autorizada que demuestre capacidad CUDA suficiente para
   coexistencia en el estado real.

Después deberá ejecutarse un preflight nuevo, plan/request/autorización nuevos y
una única llamada. No se inicia A2/R1 automáticamente.
