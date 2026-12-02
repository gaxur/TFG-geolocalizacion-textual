# DQ-DEV.5.3: corrección Git CVG y readiness A0

## 1. Decisión

```text
READY_FOR_NEW_A0_AUTHORIZATION
```

Se confirmó el fallo DQ-DEV.5.2, se creó un adapter nuevo con
`safe.directory` específico y se verificó `git rev-parse HEAD` dentro del mismo
contenedor sin GPU. Se materializó un nuevo A0/R0 pending. No se ejecutó CT2L,
Qwen, CUDA, `stable-swap-v2` ni una autorización real.

## 2. Diagnóstico confirmado

Artefactos DQ-DEV.5.2:

```text
attempt SHA     7580b4db3a6202be7a00a536d1bf569bc0295f90db81d54110c719c854e04ec7
supervisor SHA  6f652d062fad899dd317b9c30c004cefe550fd854e8a33c949bcd27972503972
request SHA     01cf60c45a7cf07956153c8d7df16bbf77a3950aaa2385cfc9eb654faa319707
authorization   3bfed477aa581439b21dd82c0b2a76a447de45833a752c39939d97a807b2923c
```

El supervisor demuestra:

- `WORKER_PRE_MODEL_FAILED`;
- return code 1;
- cero retries;
- ausencia de `ranking.json`;
- fallo dentro de `_verify_model_resources`;
- `git -C /workspace/resources/external/CVG-Text rev-parse HEAD`;
- Git exit status 128;
- autorización consumida por `attempt.json`.

### Distinción causal

Causa demostrada: el comando Git terminó con 128 durante la verificación de
integridad CVG.

Causa probable antes de DQ-DEV.5.3: el comando Docker omitía `safe.directory`.
No se presentó como solución hasta ejecutar la comprobación real descrita abajo.

## 3. Adapter V5.3

Nuevo archivo, sin modificar V5.1:

```text
scripts/run_dq_dev53_ct2l_adapter.py
SHA-256 f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff
```

Añade exclusivamente al entorno del contenedor:

```text
GIT_CONFIG_COUNT=1
GIT_CONFIG_KEY_0=safe.directory
GIT_CONFIG_VALUE_0=/workspace/resources/external/CVG-Text
```

No usa:

- `git config --global` en host o contenedor;
- `safe.directory=*`;
- cambios de propietario o permisos;
- escritura en CVG-Text.

Conserva:

- backend `docker-f511-observable-v1`;
- imagen `crosstext2loc-gb10:f511`;
- image ID `sha256:0775ff...aff72`;
- red desactivada;
- root filesystem read-only;
- código y recursos read-only;
- solo output writable;
- CLIP `ViT-L-14-336px.pt` read-only;
- supervisor V3 sin cambios;
- cero retries.

## 4. Validación real de Git

Script:

```text
scripts/preflight_dq_dev53_cvg_git.py
SHA-256 7b99d172630c7a243c6acfc8364e82855c5e618870028616c5d8bd7e16ffbf85
```

Artefacto:

```text
/tmp/opencode/dq-dev53-cvg-git-preflight-v1.json
SHA-256 5df8996ead9a2cbd87ee255036f27a0bf89a5027d7b302671a77599d8fcf4a1f
```

Comando ejecutado conceptualmente:

```bash
docker run --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m -e HOME=/tmp -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/workspace/resources/external/CVG-Text -v /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual:/workspace/resources:ro -w /workspace/project --entrypoint git crosstext2loc-gb10:f511 -C /workspace/resources/external/CVG-Text rev-parse HEAD
```

Resultado:

```text
return code  0
stdout       6910d2747a94fbe985309bde60cd4732bcbbf50f\n
stderr       vacío
duration     161,488 ms
commit match true
```

No se solicitó GPU, no se importó Torch, no se inicializó CUDA, no se cargaron
modelos y la red permaneció desactivada.

Esto confirma que el `safe.directory` específico soluciona el fallo Git observado
en DQ-DEV.5.2 para el mismo mount, usuario efectivo, CWD e imagen relevantes.

## 5. Estado del clon CVG

El host también devuelve HEAD:

```text
6910d2747a94fbe985309bde60cd4732bcbbf50f
```

El clon contiene cambios/cachés locales preexistentes (`config.yaml`,
`__pycache__`, `checkpoints/`, `local_data/`). No fueron creados, limpiados,
modificados ni utilizados para afirmar limpieza por DQ-DEV.5.3. El worker sigue
validando commit y hash de `utils.py`, no un worktree Git limpio.

No existe configuración global `safe.directory` en el host.

## 6. Supervisor V3 preservado

```text
research/ct2l_supervisor_v3.py
SHA-256 2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
```

No se modificó. Mantiene universo 253 independiente de orden, scores finitos en
`[-1,1]`, orden `(-score, candidate_id)`, ranks 1–253, coordenadas, hashes
separados, observabilidad e idempotencia.

Worker preservado:

```text
scripts/run_dq_dev2_exhaustive_ct2l_worker.py
SHA-256 d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce
```

## 7. Regresiones CPU

Pruebas añadidas:

1. inyección exacta de las tres variables Git;
2. `safe.directory` exacto;
3. ausencia de wildcard/global;
4. mounts/red/root/output conservados;
5. commit esperado aceptado;
6. commit divergente rechazado;
7. Git rc 128/stderr persistidos;
8. fallo preflight sin CT2L/GPU/modelos;
9. autorización consumida no reutilizable, por regresiones supervisor;
10. idempotencia de fallo, por regresiones supervisor;
11. supervisor V3 sin cambio;
12. ranking 253 reordenado válido.

Resultados seleccionados:

```text
25 tests Git/recovery/supervisor: PASS
```

## 8. Nuevo A0/R0

Raíz:

```text
/tmp/opencode/dq-dev53-a0-recovery-v1/
```

Identidades:

```text
adapter SHA      f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff
supervisor SHA   2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
worker SHA       d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce
plan SHA         b542bdcb85be96cd7f55e253fb3548d1fec971fd1f959b9b8ea47d459f06559e
request SHA      9b114c254a7e0493c436bbd7030747365e5a22d126c674457bd74600e34df425
manifest SHA     72140915ceb24e7c40d914ed1dd0f4b0e6cd833f6ed4ac7683b6d75b5860cc41
call ID          dialogue-call-sha256-eab89af5f660fb4161f8a47e9103a36d0801de4be619b75f57034c325a62f958
Git preflight    5df8996ead9a2cbd87ee255036f27a0bf89a5027d7b302671a77599d8fcf4a1f
CVG commit       6910d2747a94fbe985309bde60cd4732bcbbf50f
```

Estado:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
```

No reutiliza las autorizaciones consumidas `58ceb0d4...a1a2` o
`3bfed477...2923c`, ni autorizaciones A2.

Conserva ES0, universo, checkpoint, CLIP, galería, configuración científica,
imagen y supervisor V3.

## 9. Dry-run

```text
/tmp/opencode/dq-dev53-a0-dry-run-v1/dry-run.json
SHA-256 7e17b693d55c14463cd2931ef9e75cec3d82d6fbf5d85d4484e82829fb84fbad
```

Verificó:

- las tres variables Git exactas;
- mounts y restricciones Docker;
- plan/request/call/hash coherentes;
- autorización no consumida;
- subprocess no iniciado;
- output real `run/` ausente;
- cero CT2L, GPU, Torch, CUDA y modelos.

## 10. Integridad

Permanecen intactos:

- D098, PID GPU 2577213 y sesión activa;
- H26 histórico, ES0–ES3, EN0–EN2, A3/E0–E2;
- DQ-DEV.3, bloqueo DQ-DEV.5 e intento DQ-DEV.5.2;
- supervisor V3 y worker;
- H38–H61, GT y R3/E3;
- A2/H27 no iniciados.

## 11. Comando futuro

No ejecutado. Requiere un nuevo `stable-swap-v2` y autorización aprobada con
`dq_dev53_preflight_sha256` exacto:

```bash
python scripts/run_dq_dev53_ct2l_adapter.py --plan /tmp/opencode/dq-dev53-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev53-a0-recovery-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev53-a0-recovery-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev53-a0-recovery-v1/run
```

No se ejecuta ni se autoriza A0 en esta fase.
