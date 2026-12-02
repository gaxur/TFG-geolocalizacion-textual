# DQ-DEV.6.20: rankings CT2L exhaustivos y cohorte V7

## 1. Decisión

```text
V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION
```

Se materializaron y validaron los seis rankings A0/R0 exhaustivos predeclarados.
Cada ranking contiene los 253 candidatos y sus similitudes originales. La
selección visual objetiva posterior declaró elegibles las seis consultas.

No se ejecutó Qwen3-VL, Qwen textual, DQ-Pilot, E1, respuestas humanas o GT.

## 2. Plan y autorización

Plan predeclarado:

```text
/tmp/opencode/dq-dev619-v7-readiness-v4/ranking-plan.json
SHA-256 a80a4302e0da97dcf2d3f42e8b6d98b9192ba63d0cb5dfde415123be7108cd2c
```

IDs y orden:

```text
H28, H29, H31, H33, H36, H37
```

Autorización agregada:

```text
/tmp/opencode/dq-dev620-ct2l-authorization-v1/authorization.approved.json
SHA-256 20354a197d042039d421f5070ad72b6c6c5d8f96f6f4e2a0dc67eeec88c01257
status=OPERATOR_AUTHORIZED
approved=true
gpu_authorized=true
```

Límites:

- seis llamadas/cargas máximas;
- una llamada por consulta;
- cero retries;
- sin batching;
- VLM/Qwen textual/E1/DQ-Pilot/GT prohibidos.

Se derivaron seis autorizaciones one-shot ligadas al mismo preflight y a los call
IDs históricos. No se reutilizaron autorizaciones visuales.

## 3. Reproducibilidad A0/R0

```text
Modelo      CrossText2Loc/NewYork-mixed-OSM
Revisión    6910d2747a94fbe985309bde60cd4732bcbbf50f
Checkpoint  d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d
CLIP        3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02
Galería     madrid-50m
Candidatos  253
Método      exhaustive_cosine
Tie-break   candidate_id_ascending
Idioma      es
```

Identidades:

| Componente | SHA-256 |
|---|---|
| Adapter | `f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff` |
| Worker | `ae13453a5519b95b755ebac029fe226a8e94d5b968559481f268103c4e9f887b` |
| Supervisor | `2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c` |
| Runtime config | `38b845fb7aae7c855333c6e6db476923961ed4a75e97b7d1c2527cc2f84be935` |
| Región | `57235c8badbf3c4e1d855076796e18fc58eb1313471ec51a8a28b1531c442a99` |
| Universo IDs | `c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356` |

No se usó HNSW, Top-50/100 histórico, reranking VLM/OSM o reformulación Qwen.

Los planes históricos se reutilizaron byte-exactos. Sus outputs predeclarados
estaban ausentes. Un intento inicial de clonar planes con output nuevo fue
rechazado en dry-run porque `transition_id` incluye `output_root`; se preservó el
contrato original en lugar de alterar call IDs silenciosamente.

## 4. Preflight

```text
/tmp/opencode/dq-dev620-ct2l-resource-preflight-v1.json
SHA-256 90ec2c6b2ee03f4e69fef845309ae7b67979e09f6f57e2948a5349eea67636e4
```

`stable-swap-v2` pasó:

- Atlas detenido;
- cero procesos compute;
- aproximadamente 97,4 GB de RAM disponible;
- PSI sin presión;
- cero swap-in/out, reclaim, major faults y OOM;
- F511 exacta;
- seis outputs ausentes.

## 5. Ejecución

Las seis llamadas se ejecutaron secuencialmente y sin retry:

| Consulta | Latencia supervisor/campaña ms | Ranking SHA-256 | Estado |
|---|---:|---|---|
| H28 | 7967,35 | `28f897e8c1dd088308ff4f6076bf4eca2bd3d154fcb84c810c58dfac5d8ff771` | VALID |
| H29 | 7974,34 | `8fd71a60a3dbd23ab8a9d799e52d3cb3cb86949eddf9f7d42496e67d0ec45fa7` | VALID |
| H31 | 8006,71 | `4a91bdb44d656f0f4541606de229a1b6aafbd4de7291d95425a7616f5f4db851` | VALID |
| H33 | 7743,28 | `a27e00b896afcfcdcb25b0c0700a3eb161b5eee6f79d516f1d1d57a401318c90` | VALID |
| H36 | 8051,40 | `66cfc3bbc97547ee4a27156c7845a12c5b98ffa8110614c5c342e568573fa30b` | VALID |
| H37 | 7825,58 | `8a1f05eaf7683c7de4169f8cddb602cd6dc1a5276cb7c8b94864727eac95647b` | VALID |

```text
calls started/completed 6/6
automatic retries      0
technical failures     0
```

## 6. Validación de rankings

Cada ranking pasó:

- 253 candidatos distintos;
- ranks consecutivos 1-253;
- universo exacto congelado;
- scores finitos en [-1,1];
- scores no crecientes;
- tie-break reproducible;
- latitud/longitud válidas como metadatos de candidato;
- call ID exacto;
- método/galería correctos;
- cero GT/referencias/H38-H61/red;
- publicación atómica 0644/no-clobber.

No hubo empates exactos en ninguna consulta.

Manifest:

```text
/tmp/opencode/dq-dev620-v7-cohort-v1/rankings-manifest.json
SHA-256 94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9
status=ALL_VALID
```

## 7. Selección visual objetiva

Criterios aplicados después de congelar rankings:

- ranking 253 válido;
- cache íntegra;
- asociación `spatially_unique`;
- `camera_inside_candidate` o `camera_outside_view_compatible`;
- quality metadata ≥ 0,5;
- SHA de imagen distinto;
- secuencia distinta;
- cero GT/referencias/píxeles/outputs VLM.

Resultado:

| Consulta | Evidencias elegibles | Evidencias excluidas | Estado |
|---|---:|---:|---|
| H28 | 4 | 0 | ELIGIBLE |
| H29 | 3 | 1 | ELIGIBLE |
| H31 | 2 | 2 | ELIGIBLE |
| H33 | 4 | 0 | ELIGIBLE |
| H36 | 3 | 1 | ELIGIBLE |
| H37 | 2 | 2 | ELIGIBLE |

Los seis IDs permanecen en el denominador. No se seleccionó por dificultad o
resultado esperado.

## 8. Cohorte congelada

```text
/tmp/opencode/dq-dev620-v7-cohort-v1/cohort.json
SHA-256 57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc
```

```text
denominador       6
rankings válidos  6
consultas elegibles 6
IDs H28,H29,H31,H33,H36,H37
ground_truth_used false
h38_h61_opened    false
```

## 9. Protocolo visual posterior

```text
/tmp/opencode/dq-dev620-v7-cohort-v1/visual-protocol.json
SHA-256 d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9
status=PREPARED_PENDING_SEPARATE_VISUAL_AUTHORIZATION
```

Presupuesto futuro:

```text
máximo 6 llamadas/cargas VLM
una llamada por consulta
512 tokens
0 retries
0 fallback
```

Revisión perceptual independiente, sin GT. Métricas con denominador completo:
ASK/STOP/ABSTAIN/fallo, validez estructural/semántica, contestabilidad,
discriminación potencial, temporal-only y grounding.

No se ejecutó evaluación visual en esta fase.

## 10. Artefactos principales

```text
Campaign manifest
e7cb5baf33fe4d62d08e08bf9cbbebcbd27fb0202d99d0b7620a9ca300fca68c

Aggregate authorization
20354a197d042039d421f5070ad72b6c6c5d8f96f6f4e2a0dc67eeec88c01257

Derived authorizations
7be73f50a8e5a207e7468bdb7c8b77213600db41b57372570a2e2f3582f05a3f

Campaign run
56e814594d2ce4ebc02d236b0dc570e7edb26fcd0e672a07ed551719f82da49d

Finalization manifest
d6a275f26bf69b1bde29a710284ead9aba2957aa01b9950441a2f3e1ec22dbee
```

## 11. Limitaciones

- Rankings corresponden a transferencia Madrid zero-shot con checkpoint New York;
  no son métricas de precisión.
- Coordenadas de filas son metadatos de catálogo, no GT usado en retrieval.
- Evidencia Mapillary proxy no demuestra visibilidad.
- Quality score metadata no sustituye revisión perceptual.
- Cohorte development; H38-H61 continúa sellado.
- No se ha ejecutado V7 sobre estos casos.

## 12. Preservación

- H26/H27 y todas las policies V5/V6/V7 intactas;
- D098 intacto, Atlas detenido;
- H38-H61/GT cerrados;
- sin Qwen3-VL, Qwen textual, DQ-Pilot, E1 o respuestas humanas;
- cero retries/batching;
- no commits, push, PR o merges.

## 13. Decisión final

```text
V7_COHORT_READY_FOR_VISUAL_AUTHORIZATION
```

El siguiente paso requiere autorización visual nueva y específica. No se inicia
automáticamente.

## 14. Verificación final

```text
26 tests CPU PASS
py_compile PASS
git diff --check PASS
```

Los seis rankings están publicados `0644`. Atlas permanece detenido y no existen
procesos compute GPU al cierre.
