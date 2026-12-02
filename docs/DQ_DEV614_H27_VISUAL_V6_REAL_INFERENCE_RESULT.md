# DQ-DEV.6.14: gate de autorización del piloto V6 H27/E0

## 1. Decisión

```text
H27_VISUAL_V6_BLOCKED_BY_AUTHORIZATION
```

No existe una autorización humana aprobada para ejecutar Qwen3-VL-8B sobre
H27/E0. La solicitud congelada permanece explícitamente pendiente:

```text
status         PENDING_NEW_EXPLICIT_AUTHORIZATION
approved       false
gpu_authorized false
```

Por tanto, la fase se detiene antes de `stable-swap-v2`, creación de intento,
Docker GPU, carga de modelo o inferencia. No se fabrica una aprobación a partir de
la orden de preparar y ejecutar condicionalmente tras una aprobación futura.

## 2. Solicitud pendiente

```text
/tmp/opencode/dq-dev613-v6-evaluation-v4/authorization.request.json
SHA-256 662ae306083e63e0e5af1c14b4ab2b119a6cdc5587d039080f212207125e9943
```

La solicitud limita una futura ejecución a:

- H27/E0;
- Qwen3-VL-8B congelado;
- contrato V6;
- una carga;
- una llamada física;
- cero retries;
- cero fallback;
- cohorte, protocolo, profile y request hash-bound.

La autorización Mapillary histórica no se reutiliza: declara
`allow_fixed_qwen3_vl_8b_inference=false`.

## 3. Identidades verificadas

| Artefacto | SHA-256 |
|---|---|
| Contrato V6 | `c8bf0e49912819dff3e54feb04e836054378c95f7443400677c862e53395caec` |
| Worker support V7 | `b37d4983a0c7ad7752f6ed96878a103d4f301c364947f899b72d68438cfb4483` |
| Adaptador iterativo V6 | `0f7b7da5f20993d6d562cb1b86616dacab2bb027b770de9a0ff55902f18f2ccd` |
| Worker V7 | `93df1727a91bfa8072d8a7f8ee5aadeb88b71b1c83bc546de82c3373da81f96b` |
| Manifest v4 | `c7a1bd7e7035f32a1602153471108225af62ef9e9b30e7e516240bc526efb440` |
| Protocolo | `5df805eae9ddb131ac5ecc52b6c73b703b235c69d8e4b789296f5574f4c0bebd` |
| Cohorte | `5af39fbd7d0afa5710859c053842313a93f3cdd02c5dbcba8fcc4960e7d82d45` |
| Profile | `9084ead4dd168d7b6b2b5fa45e8c29f621a9eca065f7d3222657201ece8d5b77` |
| Request | `f3956c09e5435d24d1477ab562b14dd0aa06e5347b69b62f6631e2785253b6d4` |
| Schema V6 | `4f1df569ac9f0db80c12acee29a2f39ecb38365e62df1f5ba9da99610309e233` |
| Contexto | `636f22a9650d840362189880369b2dc36889879bc4b86c746d5b4431dd9e6ad9` |
| Aliases | `afc5093e4b8fd6c07224fbfc4433f46d2e4143345cccb4c43987c00820fbaae8` |

La raíz autoritativa preparada es:

```text
/tmp/opencode/dq-dev613-v6-evaluation-v4/
```

## 4. Alcance H27 congelado

```text
query                 H27/E0
ranking SHA           ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f
candidatos elegibles  3
imágenes elegibles    3
asociaciones ambiguas excluidas 1
```

Las tres imágenes tienen bytes y secuencias distintos. La selección se realizó
con metadatos, geometría y cache, sin GT, referencias, píxeles u outputs VLM.
Ranking, panel y asociaciones no se modificaron en esta fase.

## 5. Estado operativo

```text
model loads          0
physical inferences  0
GPU attempts         0
automatic retries    0
fallback             false
raw output           ausente
decision             ausente
question             ausente
```

Los tres contenedores Atlas permanecen detenidos y no hay procesos compute GPU.
No se ejecutó CT2L, Qwen textual, E1, DQ-Pilot o H38-H61.

No se repitió `stable-swap-v2`: la autorización es un gate anterior y ya bloquea
la ejecución. Un preflight de recursos realizado ahora caducaría antes de una
aprobación futura y no habilitaría GPU.

## 6. Revisión independiente

La rúbrica permanece congelada, pero no se crea paquete de revisión porque no
existe pregunta ni evidencia seleccionada por una inferencia V6 real. No se
solicita revisión de calidad ni respuesta humana.

## 7. Condición mínima para continuar

Se requiere una aprobación humana explícita que produzca un artefacto nuevo,
inmutable y verificable con:

```text
status=OPERATOR_AUTHORIZED
approved=true
gpu_authorized=true
```

Debe ligar exactamente solicitud, manifest, protocolo, cohorte, profile, request,
worker, modelo, output nuevo, una carga, una llamada y cero retries/fallback.

Después, y no antes:

1. ejecutar `stable-swap-v2` actual;
2. comprobar Atlas detenido y cero compute ajeno;
3. verificar los hashes v4 y output ausente;
4. consumir una única autorización;
5. ejecutar una llamada física;
6. congelar ASK/STOP/ABSTAIN/fallo;
7. detenerse sin E1.

No se inicia ese procedimiento automáticamente.

## 8. Continuación autorizada y ejecución real

Posteriormente, el operador autorizó expresamente una única inferencia H27/E0.
Se materializó una autorización nueva:

```text
/tmp/opencode/dq-dev614-h27-v6-authorization-v1/authorization.approved.json
SHA-256 e19efef2ae3161a1e5cc1638b718a5089103ef1d1daffd8ffdd851d7258209ff
status=OPERATOR_AUTHORIZED
approved=true
gpu_authorized=true
```

La autorización liga manifest, protocolo, cohorte, profile, request, schema,
contexto, aliases, cache, worker, soporte V7, contrato V6, launcher, supervisor,
modelo, output nuevo, una carga, una llamada, 512 tokens, cero retries y cero
fallback.

## 9. Preflight posterior a autorización

`stable-swap-v2` pasó:

```text
/tmp/opencode/dq-dev614-h27-v6-resource-preflight-v1.json
SHA-256 29f19b91b41c317af13774434f16381903c235eff32d5994a05d0d50f834efa0
```

Condiciones:

- Atlas detenido;
- cero procesos compute;
- aproximadamente 97,35 GB de RAM disponible;
- cero deltas de swap, reclaim, major faults u OOM;
- PSI sin presión;
- F511 image ID exacta;
- output ausente antes del intento;
- H38-H61, GT, CT2L, Qwen textual y E1 prohibidos.

## 10. Resultado de la única llamada

```text
H27_VISUAL_V6_FAILED
```

Se ejecutó una carga y una generación física. La autorización quedó consumida.
No hubo retry ni fallback.

Telemetría:

```text
model loads                         1
physical generation calls           1
generated tokens observed            189
maximum new tokens                   512
generation stream ended              true
automatic retries                    0
model load                            94,571 s
generation                            21,747 s
first token                           3,429 s
tokens/s after first                  10,265
XGrammar calls                        189
XGrammar total                        10,604 s
worker elapsed                        117,285 s
supervisor elapsed                    136,298 s
maximum observed GPU memory           18.048 MiB
```

## 11. Fallo técnico

```text
TypeError: process_raw_output_v7() got an unexpected keyword argument 'context'
```

Etapa:

```text
post_generation_worker_integration_before_raw_persistence
```

El wrapper dinámico V7 reemplazó el import y nombre de función, pero no sustituyó
el argumento legado `context=context`. El soporte V7 exige `history=`. Python
evalúa la llamada antes de entrar en `process_raw_output_v7`, por lo que no llegó
a ejecutarse `preserve_raw_output`.

Consecuencias:

- JSON/token stream generado, pero raw textual no persistido;
- no `audit-sidecar.json`;
- no `response.json` ni `commit.json`;
- sin decisión ASK/STOP/ABSTAIN validable;
- utilidad geográfica y revisión independiente no aplicables.

`validate-only` no cubría la rama post-generación. Los tests anteriores probaban
directamente el soporte V7, no la expansión completa del wrapper dinámico. Se
añade una regresión CPU que documenta la discrepancia; el worker congelado no se
modifica en esta fase y no se repite GPU.

## 12. Artefactos de ejecución

```text
attempt.json
0693b5da3dfa53a2e777b0590a81e7c31292eaea6f1eaa03247a566b8a7af1d7

supervisor.json
2c14ad457aadc9531b8e9f756896e32f90cb0660cfae4f1da6a065a29340ec38

failure.json
32004288f4d026d2f64c2830f1fb3816b5c7d3fe1561e672fd90ab51bd3b5798

telemetry.json
b5b600c7a9c7b289badf795aff9680825c03b6943e5e3d78bf04d92c079ebf45
```

No existe raw output recuperable ni pregunta. No se prepara paquete ciego y no se
solicita respuesta humana.

## 13. Estado final

- autorización `e19efef2...209ff` consumida;
- una carga y una llamada física;
- cero retries/fallback;
- Atlas detenido y cero compute al cierre;
- H26 congelado;
- H27 ranking/evidencias intactos;
- D098 intacto;
- H38-H61 sellado;
- no E1, CT2L, Qwen textual o DQ-Pilot.

Una futura corrección requiere worker/identidades/autorización nuevas y un seam
CPU que ejecute la llamada post-generación expandida. No se inicia automáticamente.

## 14. Verificación final

```text
23 tests CPU PASS
py_compile PASS
git diff --check PASS
```

Al cierre, Atlas permanece detenido y no existen procesos compute GPU.
