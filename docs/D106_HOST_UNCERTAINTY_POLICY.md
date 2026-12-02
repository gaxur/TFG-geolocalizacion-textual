# D106: incertidumbre garantizada por host

## Diagnóstico D105

D105 generó JSON completo en 49 tokens, pasó XGrammar y Draft, y falló únicamente
en `validate_compact()` porque `q` no contenía unknown/unobservable. No hay
evidencia de otra causa observada en esa ejecución.

## Política

ID: `visual_question_uncertainty_host_v1`.

El modelo genera un núcleo interrogativo de 12-120 caracteres. El host añade
exactamente:

> Si no lo sabes o no puedes comprobarlo, indícalo.

La operación es idempotente. El host no introduce objetos, atributos, relaciones
o entidades visuales. STOP conserva motivos D/C/Q/A y no produce pregunta.

Se persisten core, SHA-256 del core, pregunta final, refs compactas/resueltas,
policy/version, cláusula host y SHA-256 de decisión.

## Validación

Core:

- pregunta simple terminada en un único `?`;
- 12-120 caracteres y contenido lingüístico;
- sin aliases, IDs, coordenadas o ranks;
- no repetición contra cores históricos, retirando solo la cláusula exacta;
- slots/imágenes allowlisted y asociación correcta.

Materialización/final:

- añade solo la cláusula fija;
- no altera core o grounding;
- evita duplicación exacta;
- final máximo 180 caracteres;
- `expected_answer_type=free_text` y decisión hash-bound.

La consistencia referencial no demuestra grounding visual real.

## Presupuesto CPU

Tokenizer Qwen real, XGrammar:

| Salida generada | Tokens | Final chars |
|---|---:|---:|
| STOP | 9 | 0 |
| ASK mínimo | 32 | 67 |
| ASK típico | 35 | 83 |
| ASK máximo sintético | 46 | 133 |

Prompt: 576 caracteres/190 tokens. Gramática: ~6,76 MB. XGrammar cerró todos los
documentos y EOS. Se propone `max_new_tokens=96`, más del doble del ASK máximo,
sin aumentar timeout 90 s.

## Tests

Se cubren core breve/largo, cláusula existente/ausente, duplicación, repetición,
IDs/coordenadas, refs cruzadas/ausentes, STOP, JSON incompleto, fallo de
materialización, hash/version y XGrammar ASK/STOP/EOS.

Son pruebas CPU/replay; no demuestran calidad generativa.

## Perfil pendiente

`d106-qwen3-vl-8b-uncertainty-smoke-20261117-v1` en
`/tmp/opencode/d106-uncertainty-host-final-v1/`.

Mantiene 4 candidatos/imágenes, BF16/SDPA, XGrammar, 96 tokens, timeout 90 s, una
carga/llamada y cero retries. La ruta GPU permanece bloqueada en este incremento
CPU y debe completarse/congelarse antes de solicitar autorización.

D103/FreeText-v1 permanece intacta.
