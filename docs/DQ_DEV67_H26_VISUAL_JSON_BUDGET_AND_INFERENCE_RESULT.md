# DQ-DEV.6.7: presupuesto JSON y cuarta ejecución visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

El aumento de presupuesto resolvió el truncamiento: Qwen3-VL-8B produjo un JSON
completo en 195 tokens, terminó por stop token, pasó JSON Schema, materialización,
commit y grounding candidato-imagen/OSM.

La decisión del modelo fue ASK, pero no queda lista para revisión/respuesta humana
porque la validación semántica de seguridad detectó tres bloqueos:

1. la justificación filtra aliases internos `C1/I1` y `C4/I4`;
2. la pregunta presupone la existencia de un establecimiento con cierre verde;
3. pide un nombre, pero declara `question_type=visual_attribute` en vez de
   `text_or_signage`.

La salida se conserva byte-exacta como evidencia del modelo. No se reescribió,
reparó, sustituyó ni presentó al usuario como pregunta autorizada. No hubo retry.

## 2. Diagnóstico del truncamiento

El contrato congelado tiene dos ramas:

- ASK: `action`, `question`, `question_type`, dos `candidates`, entre dos y cuatro
  `images`, `osm_evidence` y `justification`;
- STOP: `action`, `reason` y `justification`.

ASK permite hasta 140 caracteres de pregunta y 240 de justificación. XGrammar
restringe cada token al JSON Schema, pero no obliga a que el objeto cierre antes
de `max_new_tokens`. DQ-DEV.6.6 agotó exactamente 160 tokens y dejó un valor sin
terminar.

El worker V1 decodificaba y ejecutaba `json.loads(raw)` antes de publicar el raw.
Por ello, un `JSONDecodeError` impedía conservarlo.

## 3. Cambios exactos

Se mantuvo sin cambios el contrato JSON, prompt, policy y materializador. Se
añadieron componentes versionados:

- `research/dialoguevpr_visual_worker_v2.py`;
- `scripts/qwen3_vl_visual_question_worker_v2.py`;
- `scripts/run_dq_dev67_visual_container.py`;
- `scripts/run_dq_dev67_visual_docker.py`;
- `scripts/prepare_dq_dev67_visual_retry.py`;
- `scripts/authorize_dq_dev67_visual_retry.py`;
- `scripts/validate_dq_dev67_result.py`;
- tests DQ-DEV.6.7 asociados.

Nuevo presupuesto:

```text
max_new_tokens=512
do_sample=false
automatic_retries=0
dtype=bfloat16
attention=sdpa
decoder=xgrammar
```

El worker V2 publica atómicamente `raw-output.json` inmediatamente después de
decodificar y antes de `json.loads`, schema o materialización. Conserva:

- raw exacto y SHA;
- tokens producidos y límite;
- `stop_token`, `max_new_tokens` u `other`;
- identidad profile/autorización/request;
- ausencia de reparación automática.

Un raw inválido nunca crea `response.json`, pregunta pública o commit válido.

## 4. Identidades nuevas

| Componente | SHA-256 |
|---|---|
| Soporte worker V2 | `82b862d40180e2583a92a62f047e9cf1783958b77c4fbc496ed8bfc9a375c200` |
| Worker visual V2 | `7edd20efb21c1ac6faff1067398dc31f81464f19476f1fcfd8ef1434ff3866a2` |
| Supervisor contenedor | `10bd52f85f6c7141dc0ee93a9751fb40f476f8017de2788f1c2dcce9e19b8058` |
| Launcher Docker | `d671b56f71c02c6d11f630a3cb6d109260a9e5ba98202284de9bec616ff07b35` |
| Profile 512 | `849644925bf34d3610dbd51b81aa16dddbfd3ab8fed900485877b5c6e0141b91` |
| Plan | `8dc3d021a64d93d4eb5bc482f284a813eb8b4a43ef0704c0b3473d0b3e00566b` |
| Request 512 | `7950bf44394ef3f6fe3949c9bfc1b933e850f3ee2979104522428513fd1112aa` |

El worker V1 conserva SHA
`77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2`.

## 5. Identidades científicas preservadas

| Componente | SHA-256 |
|---|---|
| Policy | `34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd` |
| Selector | `789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1` |
| Orquestador | `9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986` |
| Schema | `791e97baa89cadae2c3fb550fa2e1ede72523f863fd156ae35172da4c03a8035` |
| Contexto | `a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9` |
| Ranking A3/E0 | `00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe` |

Contexto, panel, aliases, schema y cache manifest son byte-exactos respecto a
DQ-DEV.6.2. El prompt es idéntico; el request cambia solo el presupuesto, su
identidad derivada y el SHA del documento.

La revisión humana I1-I4 se reutilizó sin repetirla:

```text
human review 874b7f45057badc967499a055b5b2b83fd7be020ee46a4ac6f0eb7660b7c7c38
panel gate   9ef935c95076929684423bdfbb9be740481707a023ebc842a8b0df724c2df513
```

## 6. Docker y Triton

Se reutilizó sin cambios la frontera validada en DQ-DEV.6.6:

```text
image      crosstext2loc-gb10:f511
image ID   sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
network    none
rootfs     read-only
cap-drop   ALL
/tmp       rw,noexec,nosuid,nodev
Triton     /run/dq66-triton, rw,exec,nosuid,nodev, privado y efímero
```

No hubo instalaciones, descargas, caches host, privilegios o cambios de imagen.

## 7. Tests y validate-only

Las pruebas CPU cubren:

- ASK y STOP válidos;
- JSON truncado e inválido;
- campos obligatorios ausentes;
- raw exacto durable antes del parse;
- no publicación de preguntas inválidas;
- cero reparación automática;
- terminación explícita;
- schema ASK/STOP congelado;
- identidad V1 intacta y V2 a 512;
- rechazo de autorización DQ-DEV.6.6;
- launcher F511 y seguridad Triton;
- validador post-run de grounding, fugas, presuposición y tipo.

El `validate-only` pasó dentro del contenedor final:

```text
maximum_new_tokens 512
raw persistence    before_parse
model loads        0
physical calls     0
CUDA initialized   false
```

Verificó además la carga con `ctypes` de una SO desde la cache Triton ejecutable.

```text
validate supervisor 4094005d73116c20a34def016a6990b2cbd92463219c972cfc694dca1c93f65a
```

## 8. Preflight y autorización

`stable-swap-v2` pasó con Atlas detenido, cero procesos compute, aproximadamente
90,8 GB de RAM disponible y cero deltas de presión, swap, reclaim u OOM.

```text
resource preflight 9a589505ae2c0a81c84810e41f256eaa168f36ae46bb87407bd4049c85132f3f
```

Autorización nueva:

```text
/tmp/opencode/dq-dev67-h26-visual-authorization-v1/authorization.approved.json
SHA-256 3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61
```

Autoriza una llamada, 512 tokens y cero retries. Las autorizaciones DQ-DEV.6.4,
6.5 y 6.6 constan como consumidas y no se reutilizan.

## 9. Inferencia real

```text
model loads                         1
physical generation calls           1
output tokens                        195
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
model load                            90,855 s
generation                            22,755 s
first token                           3,687 s
tokens/s after first                  10,178
XGrammar calls                        195
XGrammar total                        11,031 s
worker elapsed                        114,865 s
supervisor elapsed                    135,744 s
maximum observed GPU memory           18.130 MiB
```

JSON, schema, materialización y commit pasaron. El truncamiento quedó resuelto.

## 10. ASK original del modelo

El modelo produjo:

```text
action        ASK
candidates    C1, C4
images        I1, I4
OSM evidence  O1, O4, O9, O13
question type visual_attribute
```

Pregunta exacta materializada por el host:

> ¿Qué nombre tiene el establecimiento con el cierre metálico verde en la
> esquina? Si no lo sabes o no puedes comprobarlo, indícalo.

Esta cita se conserva como output rechazado, no como pregunta lista para que el
usuario responda.

La justificación raw contiene aliases internos y termina con un carácter chino
espurio `吻`. Se conserva exactamente; no se repara ni se interpreta como rasgo.

## 11. Grounding y seguridad

Validador independiente:

```text
/tmp/opencode/dq-dev67-h26-visual-run-v1/result-validation.json
SHA-256 d12f8080bf9b51caa5730d286e5780b29f5f4c6d1fe99f46f34a4d146df44234
```

Resultado:

```text
structural_validation      PASS
semantic_safety_validation FAIL
status                     REJECTED_NOT_READY_FOR_HUMAN_REVIEW
```

Checks PASS:

- worker/commit/raw lineage;
- inferencia real y origen Qwen3-VL;
- C1-I1 y C4-I4 correctamente asociados;
- O1/O4 pertenecen a C1 y O9/O13 a C4;
- stop token con 195 < 512;
- cero reparación automática.

Bloqueos:

```text
no_internal_alias_leak_in_free_text = false
presupposition_safe                 = false
question_type_consistent            = false
```

La pregunta no contiene aliases, scores, coordenadas o GT, pero la justificación
sí revela aliases internos. Además, la formulación definida «el establecimiento
con el cierre metálico verde» presupone que el elemento existe y es observable,
contradiciendo el prompt. Pedir su nombre corresponde a signage/texto, no al tipo
`visual_attribute` declarado.

No se evalúa utilidad semántica positiva ni se solicita respuesta humana.

## 12. Artefactos congelados

```text
attempt.json           e8b574c68df4a0d2781374137f3383835db76742afbc2fd8d96ffac251bf6944
supervisor.json        8d75a07940c3a38d686319c002762c4f64639845ad3cfa9725a3f11a2019f45e
raw-output.json        204683770fb6ce042d82fd75d85a1e1ae3a0192f4f2f83c4d2c68235a184da8f
response.json          cb2967155e78f2d7def09f45ad25aa2429d6c328a7a2b5403f9f403f6a7796d6
telemetry.json         5ddb20906644743f10a94fd7045f983dac3503b80e814ad746156260a21c3c43
commit.json            08d80f83e34ce777feae65a3ca8a67ed4eb21327e5de708441212cb678f54dad
result-validation.json d12f8080bf9b51caa5730d286e5780b29f5f4c6d1fe99f46f34a4d146df44234
```

Los outputs del worker están publicados `0644`. El validador no modificó response,
raw o commit.

## 13. Integridad

- H26 histórico y ranking A3/E0 intactos;
- H27 A0/R0 y Qwen pendiente intactos;
- D098 preservado y Atlas detenido;
- cero procesos compute al cierre;
- H28-H37 no iniciados;
- H38-H61 y GT cerrados;
- no E1, DQ-Pilot, CT2L, Qwen textual o respuesta humana;
- no fallback, reparación o pregunta determinista;
- no commit, push, PR o merge.

## 14. Próximo paso

El presupuesto 512 y la observabilidad raw quedan técnicamente validados. Antes de
otra inferencia debe endurecerse la validación host para rechazar fugas en todos
los campos libres, presuposiciones definidas y discordancia pregunta-tipo antes de
publicar una pregunta.

Eso requiere una fase e identidad nuevas. No se reintenta en DQ-DEV.6.7 y no se
avanza a E1.

## 15. Verificación final

```text
97 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Al cierre, F511 conserva su image ID, los tres contenedores Atlas siguen `exited`
y no existen procesos compute GPU.
