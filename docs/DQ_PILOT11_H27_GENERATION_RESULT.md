# DQ-PILOT.11: primera generación visual real sobre H27

## Estado final

```text
DQ_PILOT_H27_GENERATION_EXECUTED
SINGLE_GENERATE_CALL
RAW_OUTPUT_PRESERVED
HOST_VALIDATION_COMPLETED
MODEL_RELEASE_VERIFIED
ASK_PENDING_INDEPENDENT_PERCEPTUAL_REVIEW
```

DQ-Pilot generó una pregunta nativa completa sobre las cuatro imágenes H27. El
formato `<think>/<question>` y los gates textuales pasan. Grounding visual,
capacidad discriminativa, novedad semántica y respondibilidad siguen pendientes
de revisión humana independiente.

No se fabricó respuesta, no se ejecutó answerer, CMPL o CT2L E1 y no se modificó
el ranking.

## Preflight

Identidades:

| Artefacto | SHA-256 |
|---|---|
| Checkpoint manifest | `a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2` |
| Runtime | `54a8ff8c1cac56a59fb414740e64337ef2d11cdc1949e54a7c0ec8ed37685b50` |
| CPU preflight | `113c9df114b8671a68207b41cf014f4930b8b899efe15251e96e5370b05857c3` |
| Request H27 | `9f3dbe76a54acaaa51c2b505c9e62184d2e4c2167f636cc8f3683d301aed9017` |
| Package ciego H27 | `db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60` |
| Lineage privado | `876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b` |

Panel:

```text
I1 C1 1024×768  73e92f80...f7f5
I2 C2 1024×768  a86da6db...2390
I3 C3 1024×768  04acb1dd...1760
I4 C4 1024×512  f4b126b1...1862
```

Los cuatro hashes y orden pasaron. El request declara cero GT, coordenadas,
scores/ranks enviados, CMPL, answerer, traducción o templates.

Processor reproducido antes de cargar:

```text
input_tokens=3967
pixel_values=[14652,1176]
grids=[1,54,74] ×3 + [1,36,74]
rendered prompt SHA=dffabd78...05912
```

Gates dinámicos finales:

```text
RAM disponible: 97.772.924.928 B
PSI some/full avg10: 0/0
Swap usada: 17.179.631.616 B, casi llena y registrada
Procesos CUDA ajenos: 0
GPU: NVIDIA GB10, 0 %, 35 C
Espacio: 5.548.138.496 B
Output preexistente: no
```

## Generación

```text
Modelo: graysonggg/dlgpr@cf5c7b8...
Clase: Qwen2_5_VLForConditionalGeneration
BF16 / SDPA / cuda:0
Model loads: 1
Generate calls: 1
Queries: 1
Rounds: 1
Images: 4
do_sample=false
num_beams=1
max_new_tokens=1024
Retries/fallbacks: 0/0
```

No se usó cuantización, LoRA, FlashAttention, answerer, CMPL, CT2L E1 o GT.

## Resultado nativo

La salida contiene:

```text
<think>...</think>
<question>
What specific feature can be seen on the building to the left of the witness?
</question>
```

Pregunta literal:

> What specific feature can be seen on the building to the left of the witness?

El razonamiento interno tiene 2.128 caracteres y 348 palabras. Se conserva en un
artefacto privado, no se incluye en el package público y no se considera evidencia
científica independiente.

Raw:

```text
Input tokens: 3967
Generated tokens: 465
Último token: 151645 (<|im_end|>)
Terminación: eos_or_stop_token
Raw text SHA: 1005a22bc2478a56e9a99b6cc592d3dea4a2dbdfb75500785ef7291845b36bed
```

Los 465 token IDs se conservan en `raw-output.json`.

## Validación host

| Dimensión | Estado |
|---|---|
| Raw preservado | PASS |
| XML nativo | PASS |
| Think presente y privado | PASS |
| Question presente | PASS |
| Pregunta única/completa | PASS |
| Sin referencias internas | PASS |
| Sin GT/coordenadas/ranks | PASS |
| Sin elementos temporales | PASS |
| Sin alternativas inventadas | PASS |
| Redundancia exacta | PASS |
| Novedad semántica | PENDIENTE REVISIÓN HUMANA |
| Grounding visual | PENDIENTE REVISIÓN PERCEPTUAL |
| Discriminación | PENDIENTE REVISIÓN PERCEPTUAL |
| Respondibilidad | PENDIENTE REVISIÓN PERCEPTUAL |
| Sin contradicciones | PENDIENTE REVISIÓN PERCEPTUAL |

El host no reescribió ni reparó la pregunta.

## Riesgos de la pregunta

1. **Referente ambiguo:** no identifica qué edificio o qué vista sustenta “the
   building to the left”.
2. **Pregunta abierta:** “what specific feature” puede producir respuestas muy
   variables y no dividir limpiamente los cuatro candidatos.
3. **Orientación egocéntrica:** izquierda depende de la orientación del witness y
   puede no corresponder a las cámaras proxy.
4. **Novedad dudosa:** el historial ya menciona edificios y elementos a la
   izquierda/al fondo; el validador automático solo descarta repetición exacta.
5. **Ausencia de contraste explícito:** la pregunta no declara qué diferencias
   positivas observó entre candidatos.

No se considera científicamente válida antes de revisar los cuatro píxeles y la
respondibilidad desde el entorno del usuario.

## Telemetría

| Métrica | Valor |
|---|---:|
| Carga | 90.244,87 ms |
| Processor | 43,62 ms |
| Tiempo a primer token, streamer | 2.705,51 ms |
| Generación total | 42.522,65 ms |
| Tokens generados | 465 |
| Pico CUDA allocated | 17.489.911.296 B |
| Pico CUDA reserved | 18.211.667.968 B |
| CUDA allocated al terminar generación | 16.917.353.472 B |
| CUDA reserved al terminar generación | 18.211.667.968 B |
| Pico RSS proceso | 17.709.514.752 B |
| RAM disponible antes | 97.183.604.736 B |
| RAM mínima observada | 63.311.122.432 B |
| Muestras memoria | 1296 |
| Warnings | 0 |

El TTFT se mide con streamer: el primer `put` corresponde al prompt y el segundo
al primer token generado. Es telemetría host, no métrica interna del kernel.

GB10 usa memoria unificada; no se interpreta CUDA allocated como VRAM físicamente
independiente.

## Liberación

Antes de terminar el proceso, tras GC/empty-cache:

```text
CUDA allocated: 9.568.256 B
CUDA reserved: 39.845.888 B
RSS: 2.410.143.744 B
```

Quedó memoria pequeña asociada a contexto/tensores residuales del proceso. El
proceso terminó y después `nvidia-smi` mostró cero procesos compute, PSI 0 y RAM
disponible recuperada. Por tanto:

```text
PROCESS_EXIT_RELEASE_VERIFIED
PERSISTENT_GPU_LEAK_NOT_OBSERVED
```

No se afirma allocator cero dentro del proceso.

## Revisión humana

Package v2:

`/tmp/opencode/dq-pilot11-h27-review-v2/`.

Interfaz:

`/tmp/opencode/dq-pilot11-h27-review-v2/blind/review.html`.

Comando:

```bash
python -m http.server 8811 \
  --bind 127.0.0.1 \
  --directory /tmp/opencode/dq-pilot11-h27-review-v2/blind
```

Abrir:

`http://127.0.0.1:8811/review.html`.

La UI muestra cuatro imágenes I1–I4, pregunta literal y criterios. No contiene
IDs reales, ranks, GT o think. Exporta JSON y no aprueba automáticamente.

Hashes:

| Artefacto review | SHA-256 |
|---|---|
| Manifest | `99485146ce1fc6610159349a9b5a5a73357cda1b41ed491867d3596340187571` |
| Package | `e4a168702ab242955d0927ee213ace80310009731940067c7b38b4d112f0c782` |
| HTML | `b95cc9795e5de5511b2ce538e5e4f0285723cb26a05c79c5a8d2b07b7ab767f4` |
| Template | `a66dcc0240182a485c9fece4a935c4923ae1ce5f2c1ed1d3cfa1f10e384a5292` |

JavaScript y HTTP smoke de siete recursos: PASS.

## Autorización

Preejecución:

`config/dq_pilot11_h27_generation_authorization.json`, SHA
`6b37406a8cae1486090895318e1d8d9bcbeae061d1ff17238e0fe9ed7d6f4d9d`.

Consumo:

`config/dq_pilot11_h27_generation_authorization.consumed.json`, SHA
`efe06a811641abac3f41368f575facaaf77337cb236171f8c742c20789eb9961`.

```text
authorization_consumed=true
reusable=false
additional_generation_authorized=false
human_answer_used=false
ct2l_e1_used=false
```

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Worker | `15a14ad7d2f43744e616e46e807faaf8cd0ab09c62eb0354dd60d7285dda47fb` |
| Raw JSON | `f9a11fe5c2a2cad5c595689ae169f4ab82fef906d1b37024057b8de634ba7177` |
| Think interno | `10eea41c984257f2185f2b430ca5b57f5916082bba99adb2127b6e978d792bd8` |
| Host outcome | `160598732a60dd5b6577a2051390bb7c1db022198749f8997b3ac5c3b6c6e93c` |
| Validation report | `425af1e4606d8a52bfd67e9f792cb15c1bf351408813f17c2c92abdf886107cf` |
| Telemetría | `365bb01df12323aaa7e2aff10dfd1a0085dc09fab5747fe536b56c26f5298ce1` |
| Release | `ef6759664ba5595b3fc5b41ee66828a876bf2a2fc0c0edc927dfaa7f72dc9eb6` |
| Manifest final | `3aabdb536d786da5b9a2c10f98f9037b16e598952edb46700a53223d55a1e252` |

## Conclusión

Éxito técnico: **sí**. DQ-Pilot ejecutó una generación real y produjo ASK nativo.

Éxito científico: **pendiente**. La pregunta todavía no acredita grounding,
discriminación o utilidad geográfica.

## Próximo paso

Completar la revisión humana ciega. Solo si se aprueba podrá solicitarse una
respuesta humana real bajo otra autorización. No ejecutar CT2L E1 ni continuar el
diálogo automáticamente.
