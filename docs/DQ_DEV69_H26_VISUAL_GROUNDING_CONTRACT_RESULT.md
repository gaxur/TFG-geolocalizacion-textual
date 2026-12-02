# DQ-DEV.6.9: contrato de grounding visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

El contrato V3 resolvió los dos bloqueos objetivo de DQ-DEV.6.8:

- todas las imágenes y evidencias OSM quedaron asociadas al candidato correcto;
- la justificación no contiene aliases internos.

El ASK no puede publicarse porque la pregunta y la justificación alcanzaron
exactamente sus límites de caracteres y terminaron como fragmentos incompletos.
Además, el adaptador de compatibilidad al materializador V1 rechazó las nueve refs
OSM válidas porque el contrato antiguo tenía un límite global de ocho.

No hubo reparación, retry, response o commit. La pregunta no se presenta al
usuario y no se avanza a E1.

## 2. Causa de DQ-DEV.6.8

El schema anterior restringía:

```text
candidates      aliases globalmente válidos
images          aliases globalmente válidos
osm_evidence    aliases globalmente válidos
```

No expresaba que la imagen y cada referencia OSM dependieran del candidato
seleccionado. JSON Schema validó O1-O8 aunque O5-O8 pertenecían a C3 y el par era
C1/C2. Esa relación solo se detectó post-run.

La justificación era texto libre y, pese al prompt, repitió `I1`. El validador V2
la rechazó correctamente, pero XGrammar no podía impedirlo sintácticamente.

## 3. Contrato grounding V3

ASK usa ahora:

```json
{
  "action": "ASK",
  "question": "¿...?",
  "question_type": "object_presence",
  "selected_evidence": [
    {
      "candidate": "C1",
      "image": "I1",
      "osm_evidence": ["O1"]
    },
    {
      "candidate": "C3",
      "image": "I3",
      "osm_evidence": ["O5"]
    }
  ],
  "justification": "..."
}
```

El ejemplo documenta forma, no una salida obligatoria.

El schema materializado contiene una rama `oneOf` por candidato. Cada rama fija:

- `candidate` mediante `const`;
- únicamente sus imágenes autorizadas;
- únicamente sus aliases OSM autorizados.

Asociaciones H26 reales:

| Candidato | Imagen | OSM permitido |
|---|---|---|
| C1 | I1 | O1-O4 |
| C2 | I2 | ninguno |
| C3 | I3 | O5-O8 |
| C4 | I4 | O9-O13 |

C2 puede participar con imagen y array OSM vacío; no se inventan refs.

## 4. Límites de JSON Schema y validación host

XGrammar/JSON Schema impide directamente imagen u OSM de otro candidato dentro
de cada objeto. No garantiza por sí solo candidatos distintos entre objetos ni
refs globalmente no repetidas en objetos separados.

El host valida además:

- exactamente dos candidatos distintos;
- imágenes distintas y asociadas;
- OSM sin duplicados;
- pertenencia candidato-imagen-OSM;
- campos naturales sin aliases/IDs/GT/ranking/scores;
- coherencia semántica V2;
- intención discriminativa conservadora en la justificación.

No elimina evidencia, no reordena, no transforma la pregunta y no genera texto.

## 5. Prompt V3

El prompt exige `selected_evidence` anidado y explica que cada objeto solo puede
usar la imagen y OSM de su candidato. La justificación debe explicar el contraste
en lenguaje natural sin referencias internas ni afirmar visibilidad exacta.

Qwen3-VL sigue decidiendo ASK/STOP, el par, evidencias, tipo, pregunta y
justificación. No existe un segundo generador determinista.

## 6. Identidades

| Componente | SHA-256 |
|---|---|
| Grounding/prompt V3 | `6fe82755bc2a2db7065644bd4ef71534cbe1ad3a50e0a791c4a72f399fd60ada` |
| Soporte worker V4 | `69751cbae3271e71dee538af819e835ddb7d8c3e1a221620e328222af3328048` |
| Worker V4 | `92ddb47fc40cd3b8f95edcf3ba3d722fa3cca92445b8a89dd9c89f2c84486db6` |
| Supervisor contenedor | `0060df71b9d05a1d37a3bb2caedc4d125572ac82e5ef51444a799e156951027f` |
| Launcher | `394ad8d89ca1e0826acf2076b3b5d9428686cbbe6d3bcbaf5aec426ca6e862d5` |
| Schema V3 | `23340150ede6bfd2552dc9f37e385a22c8c960ce129f4f8d1feee1e8ecf9de2c` |
| Request | `853ae8d9af568f3354ccab0877d7d6d06c1433ca2db3ae69198e1756873a3dad` |
| Profile | `b5b6a544b5fe76b7bc6f0388718c565cc0a4691c6b81d768bd4aaa293274cbc5` |
| Plan | `2a5de194e98722b3537a7bf36c6294cdedb360f0c045324bfa0e8f9630690d30` |

Panel, contexto, aliases y fotografías siguen byte-exactos. Se mantienen F511,
modelo/revisión, BF16, SDPA, XGrammar, Triton y 512 tokens.

## 7. Tests CPU

Las pruebas cubren:

- OSM correcto para ambos candidatos;
- OSM de tercer candidato;
- imagen no asociada;
- candidatos/imágenes/OSM repetidos;
- aliases estructurados permitidos;
- aliases en justificación rechazados;
- utilidad discriminativa clara/no clara;
- STOP;
- referencia inexistente;
- JSON incompleto y raw durable;
- cero reparación;
- incompatibilidad de los raws DQ-DEV.6.7/6.8 con schema V3;
- Docker/Triton/512 y autorización DQ-DEV.6.8 consumida.

El resultado final se registra en la sección 14.

## 8. Validate y preflight

`validate-only` pasó dentro de F511:

```text
schema V3/XGrammar       PASS
Triton SO probe          PASS
maximum_new_tokens       512
model loads              0
physical calls           0
CUDA initialized         false
```

```text
validate supervisor 2acc77bb2b8f639ba2481c9b17adfa80d99be9988b5a37bc270e1e9f05eed08e
```

`stable-swap-v2` pasó con aproximadamente 97,2 GB disponibles, cero compute y
sin deltas de PSI, swap, reclaim u OOM:

```text
507f73ac960b473a36a27c883d5103667904def60c065b1adef854499e8b5530
```

## 9. Autorización

```text
/tmp/opencode/dq-dev69-h26-visual-authorization-v1/authorization.approved.json
SHA-256 879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d
```

Una carga/llamada, 512 tokens, cero retries. Las cinco autorizaciones anteriores
constan consumidas y no se reutilizan.

## 10. Inferencia real

```text
model loads                         1
physical generation calls           1
output tokens                        257
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
model load                            89,525 s
generation                            28,663 s
first token                           3,544 s
tokens/s after first                  10,195
XGrammar calls                        257
XGrammar total                        14,159 s
worker elapsed                        120,366 s
supervisor elapsed                    139,641 s
maximum observed GPU memory           18.130 MiB
```

## 11. Resultado raw

El modelo eligió:

```text
action   ASK
pair     C1/I1 y C4/I4
C1 OSM   O1, O2, O3, O4
C4 OSM   O9, O10, O11, O12, O13
type     other_visual
```

El schema y grounding V3 pasan. La justificación no contiene aliases internos y
expresa intención de contraste.

Pregunta raw exacta:

> ¿En qué tipo de calle se encuentra: una con edificios de fachadas curvas y
> balcones negros, o una con edificios rectos y fachadas de tonos n

No se publica: tiene 140 caracteres exactos y termina en el fragmento «tonos n».

La justificación tiene 240 caracteres exactos y termina en «y f». Ambas cadenas
alcanzaron sus límites de schema, aunque la generación global terminó por stop
token con 257/512 tokens.

## 12. Fallo del adaptador legado

El contrato V3 permite hasta ocho refs por candidato. La salida contiene cuatro
refs para C1 y cinco para C4, todas válidas. El adaptador las aplanó y llamó al
materializador V1, cuyo schema antiguo limita el array global a ocho.

Resultado:

```text
VisualQuestionPolicyError: schema ... is not valid under any schema
flattened OSM count: 9
```

Este fallo no invalida el grounding V3; demuestra una incompatibilidad del
adaptador de compatibilidad. No se corrige post-autorización ni se reintenta.

## 13. Artefactos y validación

```text
attempt.json           8be014cc5f22965f56163714531e995b035bb711482eedd48ca70d5c60e57f9d
supervisor.json        cde4e9cda1469019f78b4a74ca41ce8e5c09888a8f0d686c62e6340e8b206120
raw-output.json        8d5bd7548df8dd2879bdfdeac73857e95a4852851d4ab89852050a12223e9674
failure.json           86682164b8711f7fa5a26717106b2fb44dca18c433a5f966d172d56068808edc
telemetry.json         740ecbefd38a453e55f2d42352dcb904f1cfc01d1c7c790de1e52cb66c31246c
result-validation.json 8d5b051acc5796876c2a59950993452012ab0d3a260bd3ab49c4946f47cad72b
```

Validación:

```text
JSON Schema V3                  PASS
nested grounding V3             PASS
justification without aliases   PASS
candidate-image-OSM             PASS
discriminative intent           PASS
natural language complete       FAIL
legacy adapter compatibility    FAIL
```

No existen `response.json` ni `commit.json`.

## 14. Integridad y próximo paso

H26 histórico, H27, D098, H28-H37 y H38-H61 permanecen intactos. Atlas está
detenido y no hay compute. No se ejecutó E1, DQ-Pilot, CT2L adicional, Qwen
textual, fallback, reparación o segunda inferencia.

DQ-DEV.6.9 resuelve el grounding y las referencias internas. Una fase futura
debería materializar V3 directamente sin revalidar contra V1 y prevenir campos
naturales pegados a sus máximos de longitud. No se inicia automáticamente.

## 15. Verificación final

```text
129 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Al cierre, F511 conserva su image ID, los tres contenedores Atlas siguen `exited`
y no existen procesos compute GPU.
