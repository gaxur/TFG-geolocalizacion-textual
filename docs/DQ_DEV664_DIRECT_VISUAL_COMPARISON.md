# DQ-DEV.6.64: comparación visual directa generativa

## Resultado

```text
DIRECT_VISUAL_V1_IMPLEMENTED_CPU_TESTED_H37_PILOT_PENDING_AUTHORIZATION
```

Se implementó una variante independiente que presenta simultáneamente dos
fotografías Mapillary a Qwen3-VL-8B. El modelo compara, selecciona la diferencia,
forma grupos, genera alternativas, redacta la pregunta y decide ASK/STOP/ABSTAIN.
No existe ontología cerrada ni plantilla de preguntas.

V9d-r4 permanece intacto como baseline.

## Arquitectura

```mermaid
flowchart LR
    R[CT2L E0 completo] --> S[Host selecciona candidatos/fotos aceptadas]
    S --> M[Qwen3-VL: I1 + I2 + contexto]
    M --> O[JSON ASK/STOP/ABSTAIN]
    O --> V[Validación automática]
    V --> P[Revisión perceptual independiente de píxeles]
    P -->|aprobada| H[Respuesta humana]
    H --> E1[Qwen textual + CT2L E1]
```

## Presentación multimodal

El request H37 contiene dos entradas `type=image`, en orden I1/I2, seguidas de un
único prompt. No se sustituye por captions o un prompt solo textual.

El modelo recibe:

- alias opacos C1/C2 e I1/I2;
- descripción original e historial;
- instrucciones de comparación positiva y abstención.

No recibe IDs reales, ranks, scores, coordenadas, OSM o GT.

## Contrato plano

Todos los campos existen en cualquier acción para evitar problemas `oneOf`:

```text
action, reason
candidate_group_A/B
image_A/B
evidence_A/B
same_referent
practical_exclusivity
permanent_A/B
perspective_A/B
alternative_A/B
neutral_answer
public_question
```

ASK exige C1/I1 y C2/I2, evidencia positiva en ambos lados, mismo referente,
exclusividad práctica, permanencia, perspectiva independiente, alternativas
declarativas/literales y neutral exacto.

STOP/ABSTAIN exige aliases NONE y strings vacíos. XGrammar strict mode acepta,
completa y termina el envelope plano con EOS.

## Validación automática

Comprueba:

- correspondencia candidato-imagen;
- aliases únicos y sin candidatos inventados;
- evidencia positiva/no temporal/no basada en ausencia;
- referente espacial explícito;
- permanencia y perspectiva;
- exclusividad declarada;
- novedad frente a descripción/historial;
- alternativas coherentes con evidencias;
- literalidad en la pregunta;
- pregunta simple, neutral y sin referencias internas.

La autoafirmación `MUTUALLY_EXCLUSIVE` no acredita píxeles. Un ASK que pase queda
`contract_valid_grounding_pending_pixel_review`.

## Revisión independiente

El package exige un revisor que inspeccione ambas fotografías y registre:

- grounding A y B;
- mismo referente;
- exclusividad práctica;
- observabilidad por la persona;
- claridad;
- approve/reject/insufficient.

Sin esa revisión no puede presentarse la pregunta ni solicitarse respuesta humana.

## Pruebas CPU

- ASK estructuralmente válido;
- STOP y invariantes terminales;
- alias candidato-imagen cruzado;
- evidencia inexistente/ausencia inferida;
- temporal;
- coexistencia o exclusividad no acreditada;
- referente ausente;
- pregunta proxy;
- alternativa no grounded;
- redundancia;
- review schema independiente;
- XGrammar completed/EOS/terminated;
- variantes previas byte-exactas.

Resultado relacionado: `26 passed`.

## Piloto H37

| Grupo | Rank | Imagen | SHA-256 | D112 |
|---|---:|---|---|---|
| C1/I1 | 1 | `164032475645528` | `f4b126b1...1862` | accept, supported |
| C2/I2 | 2 | `1103156960095151` | `8f68c788...eae7` | accept, limited |

Asociaciones reconstruidas desde ranking exhaustivo y D112. Ambas imágenes se
montan juntas en la inferencia.

Package:

```text
/tmp/opencode/dq-dev664-h37-direct-preparation-v1/
manifest SHA: a31a467da1e7d2853d5dea2d7cd83ea6bac08aed6eb0a507d6e5df145192aed6
```

## Presupuesto pendiente

```text
1 carga Qwen3-VL-8B
1 inferencia multimodal conjunta
2 imágenes
512 tokens máximos
0 retries/fallback/batching
```

Presupuesto efectivo: 0/0. No se ejecutó GPU.

## Riesgos

- mismo modelo percibe y genera, por lo que la revisión pixel independiente es
  obligatoria;
- fotografías proxy pueden no representar toda la ubicación;
- dos rasgos pueden coexistir pese a la explicación del modelo;
- perspectiva Mapillary no equivale a perspectiva del usuario;
- H37 es development histórico, no evaluación independiente.

## Próximo paso

Autorizar una única inferencia multimodal H37. Si produce ASK contract-valid,
materializar revisión ciega de ambas imágenes. Solo una aprobación humana permite
mostrar la pregunta; CT2L E1 queda para una autorización posterior tras respuesta.
