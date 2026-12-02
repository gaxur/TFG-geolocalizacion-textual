# DQ-DEV.6.22: recuperación del runner de campaña visual V7

## 1. Decisión

```text
VISUAL_V7_CAMPAIGN_READY_FOR_NEW_AUTHORIZATION
```

La incompatibilidad del entorno DQ-DEV.6.21 quedó corregida y verificada mediante
un arranque real F511 sin acceso GPU. La campaña nueva permanece detenida y solo
dispone de una solicitud de autorización no aprobada.

## 2. Causa raíz

El intento histórico H28 contiene en su comando efectivo:

```text
HOME=/tmp/dq621-home
HF_HOME=/tmp/dq621-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/dq621-torchinductor
```

El contrato congelado `dq-dev66-triton-cache-policy-v1` exige:

```text
HOME=/tmp/dq66-home
HF_HOME=/tmp/dq66-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/dq66-torchinductor
TRITON_CACHE_DIR=/run/dq66-triton/cache
```

El gate del contenedor rechazó correctamente la divergencia antes de cargar el
modelo. El intento H28 conserva SHA-256
`44abb58675bf4da8bd48568c33517b645eaf81cb019f75e566f32b70e61919a9`.

## 3. Corrección

`config/dq_dev66_triton_cache_policy.json` es la única fuente de verdad para las
cuatro rutas. No se modificó el contrato; conserva SHA-256
`c04bdfa9877f05cb529b34fd3579af9efbb360454322cbac28c415ea767a88c0`.

El módulo `scripts/dq_dev622_environment.py` carga ese JSON, verifica primero su
hash congelado y deriva tanto los argumentos `-e` como los mounts `tmpfs`. El
launcher no contiene literales `dq66-home`, por lo que no mantiene una copia
divergente. El entrypoint vuelve a validar el entorno efectivo dentro de Docker.

No se alteraron F511, modelo, generación, prompt, schema, V7 o Worker V9.

## 4. Identidad final

| Componente | Ruta | SHA-256 |
|---|---|---|
| Contrato de entorno | `scripts/dq_dev622_environment.py` | `2a0832ceeb4d4140dfc845f402fe80f3fe896274282fe3e628627b3db8e7bbcf` |
| Runner de preflight/campaña | `scripts/run_dq_dev622_visual_campaign.py` | `0235c83be696a795bcc4aeffea85e6b354cac76b14efc10432fea81642a32b8e` |
| Entrypoint de contenedor | `scripts/run_dq_dev622_visual_container.py` | `158673e49d035fe6074865b85be6c84b781439c33cf769b17f77b49bfa126d89` |
| Materializador | `scripts/prepare_dq_dev622_visual_campaign.py` | `f8ef0e2cbe69d58503ea61961d58d6deb4139c1d1e911599de485e8181d85a60` |
| Worker V9 congelado | `scripts/qwen3_vl_visual_question_worker_v9.py` | `5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7` |
| Support V9 | `research/dialoguevpr_visual_worker_v9.py` | `b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7` |
| Policy V7 | `research/dialoguevpr_visual_answerability_v7.py` | `8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52` |

Docker permanece fijado a `crosstext2loc-gb10:f511`, ID
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.
Las dependencias XGrammar 0.2.1 y tvm-ffi 0.1.9 se montan read-only y se verifican
por identidad dentro del contenedor.

## 5. Preflight equivalente

El constructor `docker_command` es común a `validate` y a una ejecución futura.
Conserva imagen, red, filesystem, capacidades, tmpfs, variables, mounts,
dependencias, entrypoint y argumentos del worker. Las únicas diferencias son:

- `validate` no añade `--gpus all`;
- el entrypoint añade `--validate-only` al mismo Worker V9;
- no se crea autorización por consulta ni `attempt.json`;
- el recorrido se detiene inmediatamente antes de model load.

El preflight verifica en el contenedor el entorno efectivo, mounts, escritura y
fsync, carga de una biblioteca compartida desde la caché Triton ejecutable,
dependencias, Worker V9, policy V7, modelo/revisión/snapshot, protocolo, cohorte,
rankings e inputs H28.

Resultado final:

```text
/tmp/opencode/dq-dev622-v7-preflight-v4/preflight.json
SHA-256 1f986556650fc9f509a8f5f56d9d3410f7bab3e7b950042226a0600bd74c4928
status PASS
returncode 0
cuda_initialized false antes y después de Worker V9
model_loads 0
physical_inferences 0
generated_tokens 0
gpu_requested false
authorization_consumed false
attempt_created false
```

El primer preflight preservado (`v1`) validó correctamente entorno, mounts e
identidades, pero bloqueó por pérdida del argumento `--profile` al delegar. El
segundo (`v2`) pasó tras corregir esa delegación. `v3` añadió la comprobación
efectiva `torch.cuda.is_initialized()` antes y después del worker. La identidad
final `v4` añadió la regresión que bloquea una solicitud pending antes de entrar
en `execute`. No se sobrescribió ninguno.

## 6. Pruebas CPU

Diez regresiones específicas cubren:

- HOME, HF_HOME y TORCHINDUCTOR_CACHE_DIR incorrectos;
- configuración completa correcta;
- divergencia launcher/worker;
- identidad de runner o protocolo divergente;
- output preexistente;
- autorización consumida;
- ausencia de autorización;
- ausencia de `--gpus` en validate y presencia exclusiva en execute.

Todas fallan antes de cualquier consumo one-shot. Resultado específico:
`11 passed`; conjunto pertinente DQ-DEV.6.18-6.22: `55 passed`.

## 7. Campaña nueva

```text
/tmp/opencode/dq-dev622-v7-campaign-v4/manifest.json
SHA-256 dbbe36467581be120ebd55463b5c23886b74202242e07461e8ddcbff67e5be48
```

Mantiene N=6 y el orden H28/H29/H31/H33/H36/H37. H28 no se excluye. Los seis
paquetes fueron copiados byte a byte desde DQ-DEV.6.21; prompts y schemas son
idénticos. Los outputs futuros apuntan a `/tmp/opencode/dq-dev622-v7-runs-v4`,
que no existe.

Identidades congeladas:

| Artefacto | SHA-256 |
|---|---|
| Protocolo | `d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9` |
| Cohorte | `57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc` |
| Rankings | `94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9` |
| Modelo snapshot | `c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe` |

## 8. Solicitud de autorización

```text
/tmp/opencode/dq-dev622-v7-campaign-v4/authorization.request.json
SHA-256 b9fb29e16f19811a746ccf7d775ab88ff3a53bdc9452892a65c97e87b887bf31
status PENDING_NEW_EXPLICIT_AUTHORIZATION
approved false
gpu_authorized false
authorization_consumed false
```

No se creó autorización aprobada. Las autorizaciones históricas
`10490ddf...32b` y `b19c3e9d...553` no se reutilizaron.

## 9. Preservación y auditoría

- Atlas permaneció detenido y hubo cero procesos compute antes y después;
- no se solicitó GPU al runtime Docker;
- no se cargó Qwen3-VL ni se generaron tokens o preguntas;
- no se creó intento de campaña ni se consumió autorización;
- DQ-DEV.6.21, H28, H26/H27, D098 y H38-H61 no se modificaron;
- no se ejecutaron CT2L, E1, respuestas humanas, retries o fallback.

## 10. Limitaciones

El preflight demuestra el recorrido común hasta la frontera inmediatamente previa
a model load. No valida CUDA, carga de pesos ni generación, porque hacerlo
contradiría el alcance sin GPU. H28 se usó como paquete representativo para la
frontera común; no se ejecutaron seis validates independientes. La ejecución
futura sigue requiriendo autorización explícita nueva y un preflight operativo
vigente ligado a esta identidad.

## 11. Verificación

```text
11 tests DQ-DEV.6.22 PASS
55 tests pertinentes DQ-DEV.6.18-6.22 PASS
py_compile PASS
Docker F511 validate-only PASS
SHA-256 PASS
git diff --check PASS
```

La suite amplia `tests/test_dq_dev6*.py` produjo `214 passed, 1 failed`: el único
fallo es un test histórico DQ-DEV.6.0 que aún exige ausencia del ranking H28,
condición invalidada de forma intencionada por DQ-DEV.6.20 antes de esta fase. No
se modificó ese test ni se atribuye el fallo a la recuperación del runner.

La fase se detiene aquí. No se inicia la siguiente tarea ni una inferencia.
