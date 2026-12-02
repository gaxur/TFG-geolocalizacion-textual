# DQ-DEV.6.40: recuperación del contrato de autorización V9a

## 1. Decisión

```text
VISUAL_V9A_AUTHORIZATION_CONTRACT_READY
```

Supervisor, generador y Worker V11 comparten ahora un único validador de
autorización. Una autorización fixture aprobada atravesó dentro de F511 exactamente
el gate real de Worker V11 y terminó antes de importar Torch, inicializar CUDA o
cargar el modelo.

No se ejecutaron inferencias ni cargas.

## 2. Causa raíz DQ-DEV.6.39

La autorización v2 SHA `a64ec0a9...792be` no contenía:

```text
profile_sha256
request_sha256
```

Worker V11 sí los exigía. El preflight anterior usaba una autorización pending y
retornaba por `--validate-only` antes de validar autorización, por lo que no
reprodujo el gate de ejecución.

La auditoría completa encontró además una identidad de output que debía aclararse:
host y contenedor deben compartir la ruta lógica `/run-output/worker`, mientras el
host usa una ruta física distinta únicamente para comprobar preexistencia.

## 3. Contrato único

Nuevo módulo:

```text
src/tfg_phase0/visual_authorization_v9a.py
SHA-256 57ac73f7eda19caeae71d3268f9629860d8795a4414fb8fc9f85b987a536ae7b
```

Contrato:

```text
visual-v9a-one-shot-authorization-v1
```

Valida:

- campos obligatorios exactos;
- `authorization_id` content-addressed;
- status/approved/GPU;
- manifest runtime;
- profile/request SHA derivados de archivos reales;
- worker/support/policy/outcome SHA desde profile;
- supervisor esperado;
- H28/E0;
- 1 call/load, 512 tokens, cero retries/fallback/batching;
- Qwen textual/CT2L cero;
- GT/H38/E1/human/network false;
- output lógico;
- one-shot, reusable false, consumed false;
- output físico ausente mediante guard separado.

También valida solicitudes pending de presupuesto efectivo cero y propuesta futura
1 VLM, sin convertirlas en autorización.

## 4. Integración compartida

### Worker V11

Worker V11 llama al validador compartido antes de `--validate-only` y antes de:

```text
import torch
CUDA
model load
output creation
```

Recibe explícitamente:

```text
--runtime-manifest-sha256
--execution-supervisor-sha256
```

El profile fija también `authorization_policy_sha256`.

### Supervisor

`scripts/run_dq_dev640_v9a_recovery.py` usa el mismo validador antes de construir
el comando futuro.

### Generador/seam

`scripts/validate_dq_dev640_authorization_seam.py` deriva `profile_sha256` y
`request_sha256` desde bytes reales. No existen constantes independientes.

## 5. Identidades esperadas

Package final v4:

```text
runtime manifest 44c7017781818cce8d8d8388fcabcd874b6c3481d4a6e314bb807d9692f5d842
profile          5eaf12a68be38ae122fdcd9233ac6e6a12c332d2857f05ddb6d4535a0191a26e
request          2d60ff1f3e50812aeb62d4c15a4b2925d1e2e9a013f3e59a3a8310ee6160273a
Worker V11       57d9cbc1a15a00a30d9ce2ba7cd5896ae6338364df5892b66d390cbbd52e0a8f
Supervisor       f2c893b359345fe722ad830e75754e3d74e508fe42c151b8cd6e2a967cf19622
Command builder  384efd8cf2f1feda10196b3e93b867430981196fee8efd9495f74753b2bac8bb
```

## 6. Seam aprobado integral

Fixture de autorización aprobada:

```text
/tmp/opencode/dq-dev640-v9a-approved-fixture-authorization-v4.json
SHA-256 f85ef23fdb0284e59b512333fd706f2b97aa74b0192496e97a50bd3e02205812
```

Está marcada:

```text
authorization_source cpu_seam_fixture_not_execution_authority
one_shot true
reusable false
authorization_consumed false
```

No es una autorización operativa y no debe reutilizarse.

Reporte:

```text
/tmp/opencode/dq-dev640-v9a-approved-fixture-seam-v4.json
SHA-256 cd916157b59f55772d2c3ef5e41541449c5bb5bb7cc185254252e6c5d041ecfb
status PASS
```

Comprobaciones PASS:

- validador compartido host;
- Docker return code;
- marker Worker V11;
- contrato e ID de autorización idénticos;
- approved=true observado dentro del worker;
- profile/request hashes exactos;
- supervisor/policy/worker/presupuesto exactos;
- output lógico `/run-output/worker`;
- output físico ausente;
- sin `--gpus`;
- `cuda_initialized=false`;
- `models_loaded=false`;
- cero output y consumo.

## 7. Pruebas negativas

La matriz fail-closed cubre:

- `profile_sha256` ausente;
- `request_sha256` ausente;
- cualquier campo obligatorio ausente;
- hashes incorrectos;
- profile/request divergentes;
- no aprobado/pending;
- autorización consumida;
- presupuesto excesivo;
- worker/support/policy/outcome divergentes;
- manifest divergente;
- supervisor divergente;
- `authorization_id` incorrecto;
- output preexistente;
- solicitud pending con presupuesto no cero;
- orden del gate anterior a Torch.

Todos fallan antes de model load.

## 8. Recovery prospectivo

```text
/tmp/opencode/dq-dev640-v9a-authorization-recovery-v4/
```

Solicitud pending:

```text
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
qwen_text_calls 0
ct2l_calls 0
qwen3_vl_calls 0
```

Propuesta futura no autorizada:

```text
Qwen3-VL calls 1
Qwen3-VL loads 1
max tokens 512
retries 0
fallback 0
```

Nueva raíz futura vacía:

```text
/tmp/opencode/dq-dev640-v9a-h28-e0-recovery-run-v4
```

El dry-run del supervisor validó el contrato compartido y construyó un único
comando V11 sin iniciar subprocess.

## 9. Identidad final

```text
/tmp/opencode/dq-dev640-v9a-authorization-recovery-final-manifest-v1.json
SHA-256 4c01c7d306aab8bad30e3cfb49b1e71fdd8f336b65e6b7e4fa916372d0068ff9
```

```text
VISUAL_V9A_AUTHORIZATION_CONTRACT_READY
approved false
gpu_authorized false
maximum_calls 0
maximum_model_loads 0
attempt_created false
models_loaded 0
physical_inferences 0
```

## 10. Limitaciones

- Seam aprobado prueba gates e identidades, no inferencia.
- La autorización fixture no es autoridad real.
- V9a sigue sin resultado de modelo válido.
- H28 sigue siendo development.
- Una recuperación real requiere preflight de recursos y autorización explícita
  nueva ligada al manifest final.

## 11. Preservación

- DQ-DEV.6.39 intacto;
- V8/V10 y ranking/panel intactos;
- cero modelos/GPU/inferencias;
- cero GT y H38-H61 sellado;
- cero E1/respuestas;
- sin DQ-Pilot/reranker/OSM;
- sin commit, push, PR o merge.
