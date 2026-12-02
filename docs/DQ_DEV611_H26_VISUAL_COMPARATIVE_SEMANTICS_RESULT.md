# DQ-DEV.6.11: semántica comparativa visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

La policy V5 introdujo scopes explícitos para distinguir observación, comparación
de alternativas y relación espacial local. La única inferencia produjo un JSON
completo y grounded, pero el propio objeto se etiquetó de forma incoherente y
volvió a filtrar aliases en la justificación.

Se recomienda congelar los ajustes automáticos sobre H26. No se presenta la
pregunta, no se solicita respuesta humana y no se ejecuta E1.

## 2. Fallo DQ-DEV.6.10

La pregunta anterior usó «frente a» para unir rasgos procedentes de C1 y C4 como
si coexistieran en una escena. El tipo era `object_presence` y la comparativa no
ofrecía opciones neutrales.

Las imágenes pertenecen a ubicaciones alternativas. Pueden motivar atributos
discriminativos, pero no demuestran relaciones espaciales entre candidatos.

## 3. Policy V5

ASK exige ahora:

```text
question_scope
relation_candidate
```

Scopes:

| Scope | Uso | Reglas |
|---|---|---|
| `single_candidate_observation` | Presencia o atributo observable | `relation_candidate=null`; sin relación espacial |
| `alternative_comparison` | Contraste entre hipótesis | `relation_candidate=null`; sin fusionar escenas; ambas/ninguna/no comprobable |
| `within_candidate_spatial_relation` | Relación dentro de una evidencia | `question_type=spatial_relation`; candidato seleccionado explícito |

Las expresiones «frente a», «entre» o «al lado de» no se prohíben globalmente.
Son válidas únicamente en scope espacial local y con candidato de relación.

Qwen3-VL sigue decidiendo ASK/STOP, scope, tipo, candidato de relación,
evidencias, pregunta y justificación. El host no reclasifica ni reescribe.

## 4. Validación

El host comprueba:

- grounding V3;
- scope y `relation_candidate`;
- coherencia de tipo;
- relación espacial solo dentro de un candidato;
- comparación sin relación cross-candidate;
- opción neutral explícita en comparativas;
- aliases/IDs/GT/ranking/scores;
- integridad textual, utilidad y no reparación.

STOP permanece disponible cuando no existe pregunta fundamentada.

## 5. Tests CPU

Se añadieron casos para:

- presencia y atributo válidos;
- comparación válida con opciones neutrales;
- comparativa cerrada sin neutral;
- coexistencia cross-candidate inválida;
- relación local legítima con «frente a»;
- relación con candidato no seleccionado;
- tipo espacial incoherente;
- scope de observación ocultando relación;
- ASK, STOP y abstención;
- grounding/materialización lossless;
- raw durable y cero reparación;
- regresiones reales DQ-DEV.6.7-6.10;
- infraestructura y autorización consumida.

## 6. Identidades

| Componente | SHA-256 |
|---|---|
| Policy comparativa V5 | `965ffed39f055b4f82707801f5297ba08ee219a096b69f0af31520eef29b8701` |
| Soporte worker V6 | `60079c4031606297a56376767eb01afbfc0d3dd096d56bdbdcf90dea38573a5f` |
| Worker V6 | `992775fc979565b099e1de6a17a834c2519e712a5628fcb2e3bc77ae390a2541` |
| Supervisor contenedor | `d09b8845d0f4a6514db09c57429cbef590da33926dd2e2b039bb5195c86768d9` |
| Launcher | `852d0d76e8e0c6b8eaa66a86c5588938bdd3636b1f7dad986a23afb4a09a0ca1` |
| Schema | `34e5628b38c17171bc961d09e1152cb55e89211aaaba5730a0b1aa5203091e00` |
| Request | `fac485cafde2e7562a37519d82ac407babb576b0a2c204083e2609137a49bfe7` |
| Profile | `177bfd14df592b1415aa98541d7092daacfe96bde2237cf5e2c2cf977697a75f` |
| Plan | `ef10346287ecb1e57ce691c8b0cf575e679a92086b779dbc9e590f64bd3e0b0d` |

Panel, imágenes, ranking, contexto, aliases, grounding V3, materialización directa,
300/500, F511, Triton, BF16, SDPA y 512 tokens permanecen congelados.

## 7. Validate, preflight y autorización

`validate-only` pasó sin GPU/modelo:

```text
c7e7d4401ca0638978c98b10c34ab20c5e55bd0078f99549743127901421cd42
```

`stable-swap-v2` pasó con aproximadamente 97,0 GB disponibles, cero compute y
sin presión/reclaim/swap/OOM:

```text
3408cc122f373cbfcd8d8628b7861facb8e9b91cd2811665b7528c6244b91ca8
```

Autorización final H26:

```text
/tmp/opencode/dq-dev611-h26-visual-authorization-v1/authorization.approved.json
SHA-256 655574a350966921b151e998f21d706ac55a86e14dfe3306082716ab237f3d34
```

Una carga/llamada, 512 tokens, cero retries. Las siete autorizaciones previas
constan consumidas.

## 8. Inferencia real

```text
model loads                         1
physical generation calls           1
output tokens                        204
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
model load                            95,597 s
generation                            23,712 s
first token                           3,776 s
tokens/s after first                  10,185
XGrammar calls                        204
XGrammar total                        11,505 s
worker elapsed                        120,528 s
supervisor elapsed                    141,730 s
maximum observed GPU memory           18.304 MiB
```

## 9. ASK raw rechazado

```text
pair                C1/I1 y C2/I2
C1 OSM              O1-O4
C2 OSM              ninguno
question_scope      alternative_comparison
question_type       spatial_relation
relation_candidate  null
```

Pregunta raw:

> ¿Hay un autobús azul en la calle?

Justificación raw:

> La pregunta permite distinguir si el entorno es una intersección con edificios
> de esquina y fachadas coloridas, como en C1, o una calle estrecha con un autobús
> y edificios más ornamentados, como en C2.

## 10. Validación final

PASS:

- JSON Schema V5;
- grounding V3 C1/I1/O1-O4 y C2/I2/sin OSM;
- integridad textual;
- relation_candidate coherente con null;
- raw durable, stop token 204/512 y cero reparación.

FAIL:

```text
natural_language_no_leaks          alias C1/C2 en justification
question_type_consistent           pregunta de presencia etiquetada spatial_relation
scope_semantics_consistent         scope comparison sin comparación en question
comparison_neutral_when_applicable sin ambas/ninguna/no comprobable
```

La pregunta visible, aislada, es comprensible y no espacial. El objeto completo
es incoherente y no se publica. No se reclasifica ni se elimina el texto interno.

## 11. Artefactos

```text
attempt.json           bce7bd771c7325ffdbaecdccbefdfd235931fe747526536e0921f2ca30ef5103
supervisor.json        1f19902ba7ad050a8efe869f803c9307381b016d77f6ab6755a0104eef4f7a00
raw-output.json        685b21c68ada157c57cd92dafb7ebf17bc7a1874b2c126d15609ce306767e455
failure.json           9f6802847ce10d5d819b2efd9bbda7071318c53c0e15331acdf46a9d6321da32
telemetry.json         b3be3bedfab5d805aba81d40a227f278089edfbb184751ce28838325ea1c6c71
result-validation.json fa4381d115d087f5c1c589cf890b4ef1cb1a9f98881be72b56149b969bef0d71
```

No existen `response.json` ni `commit.json`.

## 12. Recomendación de congelación

```text
REJECTED_POLICY_FREEZE_RECOMMENDED
```

La infraestructura y contratos técnicos funcionan, pero múltiples inferencias H26
han mostrado errores semánticos distintos. Continuar ajustando automáticamente el
mismo caso aumentaría el riesgo de sobreajuste.

Se recomienda:

- no ejecutar más ajustes/inferencias H26 automáticamente;
- congelar este resultado de development;
- revisar la policy en una cohorte development distinta y predeclarada antes de
  considerar continuación;
- mantener H38-H61 sellado;
- no solicitar respuesta humana a esta pregunta;
- no avanzar a E1.

## 13. Verificación final

```text
163 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Al cierre, F511 conserva su image ID, los tres contenedores Atlas siguen `exited`
y no existen procesos compute GPU.
