# DQ-DEV.5.2: ejecución H26 A0/R0 con supervisor V3

## 1. Decisión

```text
FAILED_WITH_OBSERVABLE_DIAGNOSTICS
```

Se ejecutó exactamente una llamada autorizada A0/R0. Terminó antes de cargar el
modelo y antes de publicar ranking. No hubo retry ni se inició A2/R1.

## 2. Identidades

Las identidades congeladas pasaron antes de autorizar:

| Artefacto | SHA-256 |
|---|---|
| Supervisor V3 | `2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c` |
| Adapter V5.1 | `1db9ef6a75c2861b313008d1f113ad53961ee126c743938164447cf9dd936f88` |
| Worker | `d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce` |
| Plan | `9a1682619d0f36651eaf99b37dca8b217bbb7189a8725c709f4682d6792f160b` |
| Request pending | `d3ec533f7ce9e724fae8df5dacfa80f50aa52fc11f89e2a69dab19b5a8987b07` |
| Manifest | `b31ca60200286abfdf15eed3e089ef8579e793c38176c9d19e7a404be77bb76b` |

Call ID:

```text
dialogue-call-sha256-eaf5f294d0f9ffdf4ac86f712b1a3d5e6e4ae8950efbd82e9700c6c1201b2fc2
```

También se verificaron ES0 `92501094...be4b`, los 253 IDs únicos, checkpoint,
CLIP, CVG `utils.py`, configuración, imagen y ausencia de `run/` previo.

## 3. Preflight

El preflight actual quedó en:

```text
/tmp/opencode/dq-dev52-a0-authorization-v1/resource-preflight.json
SHA-256 4fcd97d3a479a92e6dd6926bc958cf40c4ed677a4a918fad493d55fc5685599c
```

Resultado `PASS`:

- D098 único PID GPU permitido: 2577213, 17.817 MiB;
- Ollama vacío;
- RAM disponible 65.992.024.064–66.022.866.944 B;
- span RAM 30.842.880 B;
- PSI some/full avg10 < 0,10;
- deltas swap-in/out = 0;
- deltas direct scan/steal = 0;
- delta OOM = 0;
- delta major faults diagnóstico = 0;
- sesión D098 intacta.

El preflight de imagen sin `--gpus` verificó Python 3.12.3 y presencia de Torch,
CLIP, NumPy, worker, checkpoint y basename `ViT-L-14-336px.pt`, sin importar
Torch ni inicializar CUDA.

## 4. Autorización

```text
/tmp/opencode/dq-dev52-a0-authorization-v1/authorization-ct2l.approved.json
SHA-256 3bfed477aa581439b21dd82c0b2a76a447de45833a752c39939d97a807b2923c
```

La autorización se limita a una llamada A0/R0, enlaza el preflight y queda
consumida por `attempt.json`. No autoriza Qwen, A2, H27, GT, referencias o retry.

## 5. Comando ejecutado

```bash
python scripts/run_dq_dev51_ct2l_adapter.py --plan /tmp/opencode/dq-dev51-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev52-a0-authorization-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev52-a0-authorization-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev51-a0-recovery-v1/run
```

Runtime materializado:

- `docker-f511-observable-v1`;
- `crosstext2loc-gb10:f511`;
- image ID `sha256:0775ff...aff72`;
- `--network none`;
- root read-only;
- código/recursos/CLIP read-only;
- solo `/run-output` writable;
- cero retries.

## 6. Resultado observable

```text
status:             FAILED
failure_kind:       WORKER_PRE_MODEL_FAILED
return code:        1
supervisor duration: 1467,997 ms
wall clock:         1,94 s
host max RSS:       24.776 KiB
timeout:            false
stdout bytes:       0
stderr bytes:       2211
ranking created:    false
```

Artefactos:

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `7580b4db3a6202be7a00a536d1bf569bc0295f90db81d54110c719c854e04ec7` |
| `supervisor.json` | `6f652d062fad899dd317b9c30c004cefe550fd854e8a33c949bcd27972503972` |
| `worker-request.json` | `01cf60c45a7cf07956153c8d7df16bbf77a3950aaa2385cfc9eb654faa319707` |
| stderr | `3f0820715133abeffa0300009e4df7ce4449bd9502635a08330a3cdd74932100` |

No existen `ranking.json` ni validación V3 de resultado.

## 7. Fase y causa

Fase exacta:

```text
CrossText2LocRetriever.load
→ OpenAIClipTextEncoder.load
→ load_model_components
→ _verify_model_resources
→ git -C /workspace/resources/external/CVG-Text rev-parse HEAD
```

El comando Git devolvió código 128 y el runtime elevó:

```text
ResourceIntegrityError: no se pudo verificar el entorno del modelo
```

Esto ocurrió antes de cargar pesos/modelo en GPU. El monitor nunca observó un
segundo PID GPU.

La configuración Docker V5.1 omitió las variables `safe.directory` que los
comandos F511 históricos ya incluían. El stderr propio de Git no se conserva
dentro de `CalledProcessError`, por lo que no se afirma su texto exacto; sí están
demostrados el comando, exit 128 y fase de integridad.

## 8. Monitor de recursos

```text
/tmp/opencode/dq-dev52-a0-authorization-v1/execution-monitor.json
SHA-256 feec83825cc20a7ed4942c80c83d20714351d973ace92e8d01af13780ab4f20c
```

- 2 muestras durante 2,05 s;
- único estado GPU observado: D098 `2577213, 17817`;
- RAM disponible mínima 66.010.423.296 B;
- swap libre mínima 151.552 B;
- PSI some/full máximo 0;
- no segundo proceso GPU observado.

## 9. Validación e idempotencia

No procede validar 253 candidatos, Top-10, hashes de orden/scores o idempotencia
de éxito porque no existe ranking. La idempotencia de fallo queda protegida por
`attempt.json`: la autorización está consumida y no se relanza.

## 10. Integridad

Después del fallo:

- D098 sigue como único PID GPU, 17.817 MiB;
- contenedores healthy;
- sesión `waiting_user`, pregunta 3;
- session SHA `7e0d6878...012da`;
- main/compose/perfil D098 conservan hashes;
- H26 histórico conserva SHA `4ada2986...59fb`;
- DQ-DEV.3 y bloqueo DQ-DEV.5 conservan hashes;
- no A2, H27, Qwen, GT, H38–H61 o R3/E3.

## 11. Siguiente corrección mínima

Una fase posterior debe:

1. crear adapter nuevo que añada al contenedor:
   - `GIT_CONFIG_COUNT=1`;
   - `GIT_CONFIG_KEY_0=safe.directory`;
   - `GIT_CONFIG_VALUE_0=/workspace/resources/external/CVG-Text`;
2. validar CPU-only `git rev-parse HEAD` dentro del contenedor y exigir commit
   `6910d274...1218`;
3. congelar nuevos adapter/plan/request/call ID;
4. ejecutar nuevo `stable-swap-v2`;
5. solicitar autorización nueva;
6. no reutilizar `3bfed477...2923c`;
7. no iniciar A2/R1 automáticamente.

No se realiza esa corrección ni una segunda ejecución en DQ-DEV.5.2.
