# D104: latencia del questioner visual

## Estado

`INSTRUMENTACIÓN IMPLEMENTADA`, `PROBADO EN CPU`, `SMOKE PREPARADO`,
`PENDIENTE DE AUTORIZACIÓN GPU` y `NO INTEGRADO EN FREETEXT-V1`.

## Evidencia y causas

Hechos demostrados:

- Qwen3-VL cargó anteriormente en aproximadamente 91 s.
- Una llamada con ocho imágenes y LMFE superó 90 s.
- El panel original procesa 5.632 tokens visuales y 6.139 totales.
- Decodificar ocho JPEG tarda ~41 ms y el processor CPU ~99 ms.

Por tanto JPEG y preprocessing CPU no explican el timeout. Siguen como hipótesis
el prefill visual, constrained decoding en regiones ASK, salida extensa o una
combinación. No se atribuye el timeout a una sola causa sin telemetría GPU.

## Instrumentación

El worker publica `telemetry.json` atómico e incremental con:

- identidad exacta/canónica del perfil;
- etapas de carga, imágenes, multimodal, guidance, generación y validación;
- dimensiones, `pixel_values`, `image_grid_thw`, tokens totales y visuales;
- primer callback LMFE como proxy de final del prefill;
- primer token, tokens parciales, throughput y fin del stream;
- calls y tiempo LMFE;
- memoria CUDA/RAM y etapa exacta de timeout.

No persiste IDs de tokens, texto parcial, prompt, rutas o coordenadas. Escribe en
transiciones, primer token, cada ocho tokens o un segundo.

## Comparación CPU

| Medida | Referencia 8 imágenes | D104 4 imágenes |
|---|---:|---:|
| Candidatos | 6 | 4 |
| Imágenes | 8 | 4 |
| Tokens visuales | 5.632 | 2.816 |
| Tokens totales | 6.139 | 3.054 |
| Texto/control D104 | N/D | 238 |
| Shape visual | `[22528,1536]` | `[11264,1536]` |
| Decode JPEG CPU | ~41 ms | ~16 ms |
| Processor CPU | ~99 ms | ~60 ms |
| Prompt compacto | no | 840 caracteres |

La reducción divide aproximadamente por dos el presupuesto visual. No demuestra
escalado lineal de latencia o conservación de calidad. No se aplica resize extra:
las imágenes cacheadas siguen a 1024 px, patch 16 y merge 2.

## LMFE

Un STOP completo de 60 tokens consume ~233 ms de callback total, mediana ~0,45 ms
y máximo ~148 ms. Esto no explica por sí solo 90 s. Un ASK canónico falla en una
tokenización contextual `.","` que cruza cierre de pregunta/campo. LMFE puede
elegir otra secuencia durante generación, pero es una limitación real que debe
medirse. No se relaja schema ni se desactiva constrained decoding.

## Smoke preparado

- Top-3 protegido y un candidato espacialmente diverso.
- 4 imágenes reales cacheadas, una por candidato.
- Prompt `dialogue-visual-generative-question-compact-v1`.
- `max_new_tokens=256`.
- BF16/SDPA, sin cuantización.
- Una carga, una inferencia, cero retries.
- Sin red, GT, H38-H61 o integración runtime.
- Panel de ocho imágenes conservado para comparación posterior.

Perfil pendiente:
`/tmp/opencode/d104-visual-question-latency-v1/profile.json`.

## Criterios de éxito

1. Primer callback antes del timeout.
2. Al menos un token persistido.
3. ASK/STOP completo.
4. Fracción temporal LMFE cuantificada.
5. Pico CUDA medido.
6. Validación contractual completa.
7. D098 y sesión intactos.

Interpretación: callback tardío implica prefill/visión; callback temprano y LMFE
alto implica decoder; callback temprano y LMFE bajo implica modelo/salida; tokens
sin EOS implican presupuesto o convergencia del schema.

Riesgos: cuatro imágenes pueden omitir diferencias; el streamer mide callbacks
host, no kernels; SIGALRM no es watchdog nativo; algunas tokenizaciones ASK pueden
ser rechazadas; y residencia futura evitaría ~90 s de carga pero no está
autorizada ni integrada.

D103 permanece: FreeText-v1 es la única base y el questioner solo sustituirá el
selector tras validación real.
