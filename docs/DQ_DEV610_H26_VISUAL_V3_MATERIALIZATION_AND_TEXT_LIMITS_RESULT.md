# DQ-DEV.6.10: materialización V3 y límites textuales H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

Los dos objetivos técnicos se resolvieron:

- materialización V3 directa, sin revalidar contra V1 y sin perder nueve refs OSM;
- límites 300/500 con pregunta y justificación completas.

El ASK no queda listo para una persona porque formula «frente a» como relación
entre rasgos procedentes de dos candidatos alternativos, no de una misma escena,
y mantiene `question_type=object_presence`. Tampoco ofrece explícitamente
ambas/ninguna/no comprobable como respuesta neutral.

La salida se conserva sin reescritura. No se solicita respuesta y no se ejecuta
E1.

## 2. Diagnóstico DQ-DEV.6.9

El objeto V3 era estructuralmente válido y grounded, pero el adaptador lo aplanó y
lo pasó al materializador V1. Nueve refs válidas excedían el límite global V1 de
ocho.

La pregunta y justificación alcanzaron exactamente 140/240 caracteres y acabaron
en fragmentos. La generación global no estaba truncada: terminó por stop token
con 257/512 tokens.

## 3. Materialización V3 directa

Nuevo contrato público:

```text
dialoguevpr-visual-question-decision-v3
```

Conserva:

- `selected_evidence` anidado por candidato;
- todas las refs OSM;
- proyección plana `candidate_refs`, `image_refs`, `osm_refs` para consumidores;
- IDs resueltos;
- pregunta y justificación literales;
- modelo y procedencia;
- cláusula de incertidumbre host sin reescritura semántica.

La proyección plana se marca:

```json
{
  "contract": "visual-question-flat-refs-v1",
  "lossless": true,
  "osm_ref_count": 9
}
```

La conversión explícita a V1 rechaza decisiones con más de ocho refs mediante
`legacy_v1_projection:lossy_conversion_required`; nunca trunca listas.

## 4. Límites textuales

```text
question maxLength      300
justification maxLength 500
max_new_tokens          512
```

El prompt pide preferentemente menos de 180/300 caracteres y siempre frases
completas. Los máximos no implican por sí solos rechazo.

La integridad se valida por contenido:

- pregunta simple terminada en `?`;
- justificación con puntuación final;
- ausencia de fragmentos terminales;
- campos completos;
- comparativas con opción ambas/ninguna/no comprobable;
- controles semánticos y grounding previos.

No se trunca ni completa texto automáticamente.

## 5. Compatibilidad

Los consumidores existentes leen campos planos y no imponen ocho refs. V3 publica
esos campos de forma lossless junto al árbol anidado.

No se declara compatible una conversión V1 que requiera descartar evidencia. La
interfaz backend no está activada y D098 permanece sin VLM.

## 6. Identidades

| Componente | SHA-256 |
|---|---|
| Materialización/prompt V4 | `7ccb55f2c37a1981e3a78a6805670b31e9bcf435f8bbc17d814f3be890600aa8` |
| Soporte worker V5 | `eadf4e5173c3648a46f84c09a64254be945aded934e1a7b2ff290e85b0cf32a5` |
| Worker V5 | `e9c6fbe0bb35235c7c765f0d00d056400588f975dce3bcabe0020285ad089343` |
| Supervisor contenedor | `2680030a449005ff0715e033f78ad0e980ffd08f344c2a44c32fdf9ad3e53b38` |
| Launcher | `b72b9f57142dd442c6a92c54403e2a227622844f6582f5bd03408078e622883e` |
| Schema 300/500 | `f76521d40e8440518df26885fc48b353fac8dfec27ef00abccba415af696fb64` |
| Request | `c8fcd9b6893357e6bc2b8d23bc58c3a627b18b53236a8e3574e54651062e0b2e` |
| Profile | `f15b0d5736f7739b7881d413e1b2e34be33a6a5687ab454dfe9dc8b4ad331b09` |
| Plan | `4be89b43a6450e7968cf0a3e7188958e9312b3138834f728e7de91a05262550c` |

Panel, contexto, aliases, imágenes y ranking permanecen intactos.

## 7. Tests CPU

Se cubrieron:

- materialización con nueve y más de ocho refs globales;
- asociaciones por candidato;
- incompatibilidades, duplicados y refs inexistentes;
- textos completos por encima de 140/240;
- límites schema 300/500;
- pregunta/justificación truncadas o fragmentadas;
- comparativa válida y sin salida neutral;
- ASK, STOP y abstención;
- raw durable y no reparación;
- proyección plana lossless;
- rechazo de conversión V1 con pérdida;
- regresiones reales DQ-DEV.6.7-6.9;
- infraestructura Docker/Triton y autorización consumida.

## 8. Validate, preflight y autorización

`validate-only` pasó dentro de F511 con schema 300/500, materializador directo,
XGrammar y Triton, sin carga/modelo/GPU:

```text
6b842fe3dc395551a95067b999b5c2ff58c1acb7a8ead2b2e2be7ceced0238ea
```

`stable-swap-v2` pasó con aproximadamente 97,5 GB disponibles, cero compute y
sin PSI, swap, reclaim u OOM:

```text
6618f84816b48032e33095e42c59fdcdaec36b42a67d4a7c3444031c151b0486
```

Autorización:

```text
/tmp/opencode/dq-dev610-h26-visual-authorization-v1/authorization.approved.json
SHA-256 6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2
```

Una carga/llamada, 512 tokens, cero retries. Las seis autorizaciones anteriores
constan consumidas.

## 9. Inferencia real

```text
model loads                         1
physical generation calls           1
output tokens                        248
maximum new tokens                   512
termination reason                   stop_token
automatic retries                    0
model load                            96,126 s
generation                            27,914 s
first token                           3,626 s
tokens/s after first                  10,173
XGrammar calls                        248
XGrammar total                        13,753 s
worker elapsed                        125,348 s
supervisor elapsed                    146,079 s
maximum observed GPU memory           18.136 MiB
```

La ejecución publicó response y commit correctamente.

## 10. ASK producido

```text
pair     C1/I1 y C4/I4
C1 OSM   O1-O4
C4 OSM   O9-O13
type     object_presence
```

Pregunta exacta materializada:

> ¿Hay un edificio con fachada curva y balcones negros frente a uno con fachada
> anaranjada y cierre metálico verde? Si no lo sabes o no puedes comprobarlo,
> indícalo.

Justificación:

> La pregunta contrasta la presencia de un edificio con fachada curva y balcones
> negros frente a uno con fachada anaranjada y cierre metálico verde, permitiendo
> distinguir entornos urbanos distintos mediante elementos arquitectónicos y
> comerciales específicos.

Ambos textos están completos, puntuados, sin aliases, IDs, GT, coordenadas,
ranking, scores o caracteres espurios.

## 11. Validación final

Checks PASS:

- JSON Schema 300/500;
- grounding V3 y asociaciones;
- materialización V3 directa;
- proyección lossless con nueve refs;
- integridad textual;
- inferencia real/commit/raw lineage;
- ausencia de reparación;
- stop token con 248/512.

Bloqueos:

```text
question_type_consistent             FAIL
no_cross_candidate_spatial_relation  FAIL
comparative_allows_neutral_answer    FAIL
```

La expresión «frente a» presenta como relación espacial conjunta dos rasgos que
proceden de candidatos alternativos. Las imágenes proxy no sustentan que ambos
edificios estén enfrentados en una misma escena. Si se interpretase literalmente
como relación, el tipo debería ser `spatial_relation`, no `object_presence`.

Además, la comparativa no ofrece explícitamente ambas, ninguna o no comprobable;
la cláusula host solo cubre incertidumbre general.

No se reescribe la pregunta ni se modifica el tipo.

## 12. Artefactos

```text
attempt.json           8d180a24dae10db7be676a22d2a12d0c46af5145da5ee85d020fe3254e8d982d
supervisor.json        6db56757eac3fd79b9c9550f6f9525089ed9383756414066698f5622ee080f59
raw-output.json        754900c876816c2e6965f51b5650a81bd8f020e4963f15cb91430799f6a72f36
response.json          6155606793eea85f9ddcc4a9c460bd5dc9d16313fc563dc7eaca21a4115b251a
telemetry.json         0a4c2c06756b6c7098bd653e2fa0aaaabd7ebab8485f9edd2319409af0c09d35
commit.json            4f5578a7d9938b2c882b0376b00953220fdfc23c3e534a30ec38bc52a72891e5
result-validation.json 203295734072483276f941ebcb2c0d47b7caf31bf619e2828e9120b8d72044b2
```

## 13. Integridad y próximo paso

H26 histórico, H27, D098, H28-H37 y H38-H61 permanecen intactos. Atlas está
detenido y no hay compute. No se ejecutó E1, DQ-Pilot, CT2L adicional, Qwen
textual, fallback, reparación o segunda inferencia.

DQ-DEV.6.10 resuelve materialización y límites. El bloqueo restante es semántico:
evitar comparativas que fusionen alternativas de candidatos como una relación de
una sola escena y exigir opciones neutrales explícitas. Requiere identidad nueva;
no se inicia automáticamente.

## 14. Verificación final

```text
146 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Al cierre, F511 conserva su image ID, los tres contenedores Atlas siguen `exited`
y no existen procesos compute GPU.
