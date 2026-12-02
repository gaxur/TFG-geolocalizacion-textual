# DQ-DEV.6.16: inferencia real V6 con Worker V8 sobre H27/E0

## 1. Decisión

```text
H27_VISUAL_V6_ASK_READY_FOR_BLIND_REVIEW
```

Qwen3-VL-8B produjo un ASK V6 completo. Raw, grounding, seguridad textual,
materialización lossless, sidecar, response, telemetry y commit pasaron. La
pregunta se basa en rasgos estables, no en objetos móviles.

La decisión no afirma todavía utilidad discriminativa, observabilidad o seguridad
de presuposición humanas: esas dimensiones quedan pendientes de revisión ciega.
No se solicita respuesta para E1.

## 2. Autorización

```text
/tmp/opencode/dq-dev616-h27-v8-authorization-v1/authorization.approved.json
SHA-256 7988577cac0cd9809092f3596416f9cfb126e1eee154d5619bbb847fd77fab3a
```

Estado:

```text
OPERATOR_AUTHORIZED
approved=true
gpu_authorized=true
```

Ligada a H27/E0, contrato V6, Worker/finalizador V8, seam CPU, manifest/profile/
protocol/request, Qwen3-VL-8B revisión exacta, una carga/llamada, 512 tokens,
cero retries/fallback y output nuevo. La autorización DQ-DEV.6.14 consumida no se
reutilizó.

## 3. Identidades

| Componente | SHA-256 |
|---|---|
| Contrato V6 | `c8bf0e49912819dff3e54feb04e836054378c95f7443400677c862e53395caec` |
| Finalizador V8 | `8635b9cb13a88f95c67e5bd3996ff0043f1bf4eb9c5de27a79415a468e00dffc` |
| Worker V8 | `3691442401cd2b51db6161d16f3f97d1cdf602e01247907059ef95630ac8c028` |
| Manifest | `24caa1d9bc813b2dc48c5567925c5cb00fba08f220a95b8b71123fff0f6dd98b` |
| Profile | `772044f15a57fb78ec5f84ea76c3a9161b832f2f073067076302f74146e56420` |
| Protocol | `240abb3dfefa964448ba2cabcbba551bbb6af01ae01ddd046c2de85219e87593` |
| Request | `f3956c09e5435d24d1477ab562b14dd0aa06e5347b69b62f6631e2785253b6d4` |
| Ranking H27 | `ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f` |

F511 image ID:

```text
sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
```

## 4. Preflight

```text
/tmp/opencode/dq-dev616-h27-v8-resource-preflight-v1.json
SHA-256 7b8ec988cb0782919f5b7182dd62aed39590e552a9dce78a8357f61625af974c
```

`stable-swap-v2` pasó con:

- Atlas detenido;
- cero procesos compute;
- 96,8-97,3 GB de RAM disponible;
- cero swap-in/out, reclaim, major faults u OOM;
- PSI sin presión;
- F511 exacta;
- output ausente;
- hashes V8/readiness intactos.

## 5. Ejecución

```text
model loads                         1
physical generation calls           1
output tokens                        189
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
fallback                             false
model load                            97,827 s
generation                            21,666 s
first token                           3,376 s
tokens/s after first                  10,282
XGrammar calls                        189
XGrammar total                        10,599 s
worker elapsed                        120,448 s
supervisor elapsed                    141,462 s
maximum observed GPU memory           18.048 MiB
```

La autorización quedó consumida. No hubo segunda llamada.

## 6. Raw output

```json
{
  "action": "ASK",
  "question": "¿En qué intersección se encuentra el edificio con fachada de piedra gris y los carteles de 'Bazar 4 Sinos Sport Bar' y 'Sportium'?",
  "selected_evidence": [
    {
      "candidate": "C1",
      "image": "I1",
      "osm_evidence": ["O1", "O2", "O3", "O4", "O5", "O6", "O7"]
    },
    {
      "candidate": "C2",
      "image": "I2",
      "osm_evidence": ["O8", "O9", "O10", "O11", "O12"]
    }
  ]
}
```

El raw se publicó antes de cualquier parse/validación con write, flush, fsync,
rename atómico y SHA.

## 7. Pregunta exacta

> ¿En qué intersección se encuentra el edificio con fachada de piedra gris y los
> carteles de 'Bazar 4 Sinos Sport Bar' y 'Sportium'? Si no lo sabes o no puedes
> comprobarlo, indícalo.

No se reescribió el núcleo. El host añadió únicamente la cláusula de incertidumbre
congelada.

## 8. Grounding

```text
C1 → I1 → O1-O7
C2 → I2 → O8-O12
```

Las refs están asociadas a su candidato y la materialización conserva árbol
anidado y proyección plana lossless. Las categorías OSM disponibles incluyen:

- V1: commercial, intersection, monument, square;
- V2: intersection, square.

`visibility_claimed=false`: OSM y Mapillary son evidencias proxy, no prueba de
vista exacta desde el observador.

## 9. Validaciones automáticas

```text
JSON Schema V6                  PASS
Contrato V6                     PASS
Grounding                       PASS
Integridad textual              PASS
Seguridad textual               PASS
Raw-first durable               PASS
Materialización lossless        PASS
Modelo real                     PASS
Commit/lineage                  PASS
Cero leaks internos/GT          PASS
Cero retry/fallback             PASS
Fundamento temporal único       false
```

Señal de utilidad geográfica:

```text
classification                     eligible_for_independent_review
stable_features                    edificio, fachada, intersección
temporary_features                 []
temporary_feature_is_sole_basis    false
discriminative_utility             unverified
negative_answer_informativeness    unverified
```

La pregunta no depende de autobuses, coches, peatones, sombras o meteorología.

## 10. Dimensiones pendientes

No se afirma automáticamente:

- que la pregunta distinga realmente C1/C2;
- que el usuario pueda nombrar la intersección;
- que los carteles sean legibles desde su posición;
- que la formulación carezca de presuposición práctica;
- que mejore Recall@K.

Estados:

```text
discriminative_utility  pending_independent_review
observability           pending_independent_review
presupposition_safety   pending_independent_review
human_answer_requested  false
```

## 11. Artefactos

```text
attempt.json
f07cbe06c37b52ce206bec08c1bf96c0e74f77e0493b76aa34528180e56a9962

supervisor.json
e569b5ae4ebc986d5afd8b3c6612e61c9f7f2d69400abd404732f33d47851be6

raw-output.json
58eaaa81101cd1d576ba1cda6bb50eecf49231ede95fc0fc870ad6786bd73942

response.json
c3ecd67e1ad15e993c6623a98968433205b6050a942ad3e19c2645d767f249c2

audit-sidecar.json
e304018f22c342b8c09559c886e44ff0e7236f66d377579b0500dd236a6e7259

telemetry.json
b88401812ff43b17a6ce9082d5a2091f2049951485518e61146a6c00f1fd9751

commit.json
fd2b0a3fe82b45dc31caca9a5f88ef931e0f38045c26e8b1ed4415e43019ae23

result-validation.json
dc94e780003d7b5fd4e7a90d61a3c9c59f0e94a8e005f4809ac80007bfa1ce10
```

## 12. Paquete ciego

```text
/tmp/opencode/dq-dev616-h27-v8-blind-review-v1/
package SHA 78b86c4e572f7d743070a8bd3153a8be8cbc5bac5c48f4ba661e1d07ec6004b1
```

Incluye pregunta, dos vistas proxy renombradas V1/V2, categorías OSM y rúbrica.
Oculta GT, coordenadas, IDs reales de candidatos, ranks, scores e históricos.

Estado:

```text
PENDING_INDEPENDENT_REVIEW
answer_question=false
advance_e1=false
```

No se solicita revisión ni respuesta humana en esta fase; solo queda preparado.

## 13. Decisión final

```text
H27_VISUAL_V6_ASK_READY_FOR_BLIND_REVIEW
```

No E1, no respuesta humana, no CT2L/Qwen textual/DQ-Pilot, no segunda inferencia.
H26 permanece congelado, D098 intacto y H38-H61 sellado.

## 14. Verificación final

```text
37 tests CPU PASS
py_compile PASS
git diff --check PASS
```

Al cierre, Atlas permanece detenido y no existen procesos compute GPU.
