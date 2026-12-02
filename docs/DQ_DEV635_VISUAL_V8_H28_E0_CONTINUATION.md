# DQ-DEV.6.35: continuación real H28/E0 desde CT2L

## 1. Decisión

```text
VISUAL_V8_H28_E0_COMPLETED_WITH_REJECTED_RAW_ASK
```

La continuación reutilizó Qwen E0 sin repetirlo, produjo un ranking CT2L real de
253 candidatos y ejecutó una inferencia Worker V10. El modelo generó un raw ASK,
pero el contrato V6 lo rechazó post-raw por una relación espacial dependiente de
perspectiva. La decisión común publicada es `ERROR`, no ASK.

No se solicitó respuesta humana ni se ejecutó E1.

## 2. Qwen reutilizado

```text
/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1/qwen-text/compiled-query.json
SHA-256 be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992
```

```text
Qwen calls DQ-DEV.6.35: 0
Qwen loads DQ-DEV.6.35: 0
reused_without_modification: true
```

Lineage:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/qwen-reuse-lineage.json
SHA-256 19fce29fdc21207445396161291862f1fd0f5402144e6e93723d9572c5ee6f9f
```

## 3. Autorización y preflight

Autorización efectiva v4:

```text
/tmp/opencode/dq-dev635-h28-e0-continuation-authorization-v4.json
SHA-256 0b50c34e585809ba7af6ed6245c924abc606d9fd9b7739b0608051b7ec62b032
```

Las autorizaciones v1-v3 se supersedieron antes de crear intento por correcciones
fail-closed de contratos de preflight/output. No consumieron inferencias.

Presupuesto:

```text
Qwen textual 0
CT2L 1 call/load
Qwen3-VL 1 call/load
512 tokens visuales máximo
0 retries
0 fallback
```

Preflight actual stable-swap-v2 y chain seams CT2L/V10 pasaron antes de ejecutar.

## 4. CrossText2Loc E0

```text
status SUCCEEDED
candidate_count 253
ranking_method exhaustive_cosine
gallery madrid-50m
scores_preserved true
duration 10.264,23 ms
maximum reported memory 1.954 MiB
calls 1
loads 1
```

Ranking:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/ct2l/ranking.json
SHA-256 7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6
```

El ranking contiene ranks 1–253, candidate IDs, coordenadas y scores originales.
No usa GT y no reutiliza ranking fixture o histórico.

Top-5 observado:

| Rank | Candidate ID | Cosine similarity |
|---:|---|---:|
| 1 | `...R0009_C0001` | 0,2231500447 |
| 2 | `...R0013_C0006` | 0,2223563492 |
| 3 | `...R0011_C0002` | 0,2180144787 |
| 4 | `...R0002_C0003` | 0,2158267200 |
| 5 | `...R0003_C0003` | 0,2132985890 |

## 5. Cobertura visual efectiva

```text
ranking candidates 253
catalogue covered 12
missing visual coverage 241
selected 4
```

Proxies seleccionados siguiendo el ranking nuevo:

| Rank | Candidate ID | Score |
|---:|---|---:|
| 12 | `...R0013_C0005` | 0,2070373893 |
| 14 | `...R0013_C0002` | 0,2047459483 |
| 17 | `...R0008_C0002` | 0,2035999298 |
| 76 | `...R0001_C0010` | 0,1841926128 |

Los 241 candidatos sin cobertura permanecen en el ranking; no fueron descartados.

Contexto:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/visual/package/context.json
SHA-256 35f979a3786837ff1651b96c8647679947c4a0e32ea3381345afeb40b96a4b3c
```

Selection audit:

```text
47bc3469cfb7d78eaf02373fd400c688b143409d47bfe789ba57073b7a2d6765
```

## 6. Qwen3-VL Worker V10

```text
calls 1
loads 1
duration 144.139,80 ms
model load 97.406,50 ms
generation 24.280,64 ms
output tokens 206
maximum reported memory 18.392 MiB
raw-first true
```

Raw persistido:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/visual/worker/raw-output.json
SHA-256 cfeaa97377d044cafe1c998d80a414f54a9f4425d55ab24b1685887bee60a7ed
```

Pregunta raw literal, no publicada:

> ¿Hay un paso de peatones con franjas blancas delante de mí y, a mi izquierda, una farmacia con dos letreros que dicen 'Farmacia'?

Evidencia raw seleccionada:

- C1 / I1 / O1–O8;
- C2 / I2 / O10–O14.

## 7. Rechazo automático

```text
visual_contract_v6:
question:spatial_relation_requires_separate_evidence_contract
```

La pregunta usa `delante de mí` y `a mi izquierda`, relaciones dependientes de la
perspectiva del observador/cámara. También depende de una farmacia y texto exacto,
patrones de riesgo ya identificados por V8.

El raw se conservó antes del rechazo. No hubo reparación, reescritura o fallback.

Failure:

```text
74b41df43e84162d62836da1e5da2edbe86d9f3f893de359b4aeaf1dfc707fa9
```

Telemetry:

```text
5358cd351a0572f22786b0672f9d91f4a8ebb512f9f517615f5d430d3a6ba772
```

## 8. Decisión común

```text
action ERROR
ASK published false
STOP false
ABSTAIN false
```

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/question-policy-decision.json
SHA-256 7fb0cfe9c3e8c1884b0ecc8fd7dffc33584b516a9e7250ec95310453a1d601af
```

No se presenta la pregunta al usuario.

## 9. Consumo físico

| Componente | Calls | Loads |
|---|---:|---:|
| Qwen3-8B | 0 | 0 |
| CT2L | 1 | 1 |
| Qwen3-VL-8B | 1 | 1 |

```text
Total calls 2
Total loads 2
Retries 0
Fallbacks 0
Human answers 0
E1 false
```

## 10. Revisión perceptual

```text
NOT_APPLICABLE_NO_VALID_PUBLISHED_ASK
```

No se creó paquete ciego porque la pregunta fue rechazada contractualmente. El raw
permanece disponible solo como evidencia diagnóstica.

## 11. Artefactos

Run:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-run-v1/
```

| Artefacto | SHA-256 |
|---|---|
| `attempt.json` | `778cfa72b84240a7e92c88037a958337e817dee7d812f52d9d7c117264c6176c` |
| `supervisor.json` | `fb0ebeadb10b9df5b46719fe6f71ce49d8aae97fdc9a6d57d38c5bcef58076ca` |
| `lineage.json` | `ae091f00bb46652591f5d9e4e0ab2025e808b5d18ee9e8859ae91b05646b63ea` |
| CT2L request | `4af0d4cc69aed50236d13592d0a6dd7b7554d88c298d6ac18dc8f5ece858d8a6` |
| CT2L telemetry | `f6a3a96b0ddaea92d147e66b5adef7548f8abf3d491ecee32eb46a4aeeca0796` |
| Visual request | `6ebd82944dab97e7e8e72fda017f965ddaf4b92f8f0f2dc8e55dd2713fd02bb0` |
| Visual profile | `558a4c8d4a1f91c174bd7ef8c33f24ee59d167a2b6b907b3956e1ebd921a21ff` |

Cierre:

```text
/tmp/opencode/dq-dev635-v8-h28-e0-continuation-results-v1/result.json
SHA-256 7a31401b5cdd212624892b058ea4cd221a7af5f667f8781451df9c5a1e5ae684

/tmp/opencode/dq-dev635-v8-h28-e0-continuation-results-v1/manifest.json
SHA-256 793166e4e9be5aa4c9c857205894cb070a4f0de84f0fd7e5cf27d52c6cbd1064
```

## 12. Limitaciones

- H28 es development y contribuyó al diseño V8.
- Solo 12/253 candidatos tienen proxy disponible.
- El panel incluye un candidato de rank 76 por cobertura escasa.
- No existe ASK válido ni evidencia perceptual revisable.
- La pregunta raw confirma que el generador aún puede ignorar restricciones V8;
  el gate evita publicarla, pero no mejora la generación por sí mismo.
- No se evalúa mejora geográfica ni Recall@K.

## 13. Preservación

- Qwen E0 reutilizado sin llamada;
- cero GT y H38-H61 sellado;
- V8 y Worker V10 intactos;
- runtime global desactivado;
- DQ-Pilot/reranker/OSM intactos;
- cero respuesta humana y E1;
- sin commit, push, PR o merge.

H28/E0 termina aquí y no avanza automáticamente.
