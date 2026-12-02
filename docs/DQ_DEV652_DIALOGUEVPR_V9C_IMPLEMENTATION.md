# DQ-DEV.6.52: DialogueVPR V9c con percepción separada

## Resultado

```text
V9C_IMPLEMENTED_CPU_TESTED_H27_PILOT_PREPARED_NOT_AUTHORIZED
```

V9c separa explícitamente percepción, asociación, comparación y formulación. Es
opcional y no está habilitada por defecto. No se modificaron V8, V9a, V9b ni
Workers V10/V11/V12.

## Arquitectura

```mermaid
flowchart LR
    I1[Imagen candidata A] --> P1[Percepción VLM independiente]
    I2[Imagen candidata B] --> P2[Percepción VLM independiente]
    P1 --> A[Asociación host candidato-imagen]
    P2 --> A
    R[Ranking CT2L 253] --> A
    D[Descripción e historial] --> C[Comparador host]
    A --> C
    C -->|contraste fiable y nuevo| Q[Pregunta determinista]
    C -->|sin contraste| S[STOP]
    Q --> F[QuestionPolicyPort / FreeText-v1]
```

## Percepción independiente

`research/dialoguevpr_visual_v9c.py` define un schema compacto. Cada llamada ve:

- una fotografía;
- un alias opaco;
- prompt y schema perceptual.

No recibe candidato, ranking, score, OSM, GT u otras imágenes.

El vocabulario está cerrado por familias/valores:

- terminación de calle;
- pendiente observable;
- forma de intersección;
- escaleras, soportales o pasaje cubierto;
- configuración de edificios;
- plaza o espacio abierto.

No existen valores positivos formulados como ausencia. Cada observación conserva
estado, permanencia, dependencia de perspectiva, confianza y base visual breve.
Solo `OBSERVED + permanent + NONE + HIGH/MEDIUM` es elegible.

## Asociaciones deterministas

`VisualContextBuilderV9c` verifica bytes, tamaño y SHA antes de crear la asociación
host. El VLM no propone ni modifica:

- candidato;
- rank o score;
- imagen;
- hash;
- OSM.

`associate_perceptions` rechaza outputs sin una asociación host existente. Los
scores permanecen host-only y sirven únicamente como desempate tardío al elegir
entre comparaciones ya fiables.

## Comparación

`select_comparison`:

1. descarta no verificable, ambiguo, temporal o dependiente de perspectiva;
2. descarta candidatos fuera de Top-20;
3. elimina valores ya conocidos por equivalencias semánticas explícitas;
4. agrupa valores positivos de la misma familia por candidato;
5. exige dos grupos no solapados;
6. prioriza equilibrio, cobertura de candidatos y después score CT2L;
7. devuelve STOP si no existe contraste.

La falta de cobertura no se convierte en evidencia negativa.

## Formulación pública

`formulate_question` usa plantillas host y etiquetas enumeradas. No usa generación
lingüística adicional. Así garantiza:

- alternativas completas;
- neutral `No puedo determinarlo`;
- pregunta breve y en español;
- ausencia de referencias a imágenes, candidatos o rankings.

Ejemplo de fixture:

> ¿La calle continúa recta o desemboca en una plaza?

Alternativas: `Continúa recta`, `Desemboca en una plaza`,
`No puedo determinarlo`.

## Integración

`VisualV9cQuestionPolicyAdapter` implementa `QuestionPolicyPort`. Reutiliza el
bucle FreeText-v1 existente, por lo que una pregunta aprobada puede seguir el
recorrido E0→respuesta humana→Qwen textual→CT2L E1→siguiente pregunta/STOP.

No se cambió el default de `create_app`, el frontend o el reranker Top-N.

## Pruebas CPU

Las pruebas cubren:

- asociación candidato-imagen y hash;
- request perceptual sin candidato/rank/score;
- rechazo de `AMBIGUOUS`, `NOT_VERIFIABLE` y perspectiva dependiente;
- novedad respecto a descripción/respuestas;
- cobertura desconocida neutral;
- comparación equilibrada y desempate por scores host-only;
- alternativas completas y neutral;
- STOP sin contraste;
- integración con `QuestionPolicyPort` y FreeText;
- hashes byte-exactos V8/V9a/V9b/V10/V11/V12.

Resultado relacionado: `42 passed`.

## Piloto H27

H27 es el único caso permitido entre H27/H33/H37 con dos vistas adecuadas para
percepción independiente:

| Alias V9c | Candidato | Rank | Imagen | SHA-256 |
|---|---|---:|---|---|
| I1 | `...R0010_C0010` | 3 | `1073198773173279` | `04acb1dd...1760` |
| I2 | `...R0016_C0014` | 12 | `164032475645528` | `f4b126b1...1862` |

Ambas son D112 `final_accept`, relevantes, representativas y de secuencias
distintas. Se excluyó la imagen rank 1 por calidad limitada y representatividad
parcial. H33 solo tenía una vista aceptada y H37 ninguna.

Package:

```text
/tmp/opencode/dq-dev652-h27-v9c-preparation-v1/
manifest SHA-256:
310cf159b9bde3c8c0651a570b2c2dc38737b76c7f582e15200941d05a17af85
```

Cada `I1.request.json`/`I2.request.json` contiene una sola imagen opaca, prompt y
schema. `host-associations.json` conserva candidato, rank, score y procedencia sin
exponerlos al VLM.

## Presupuesto pendiente

```text
Qwen3-VL-8B-Instruct
1 carga
2 inferencias perceptuales independientes
256 tokens máximos por imagen
0 retries
0 fallback
0 batching
0 calls para comparación/formulación
```

Presupuesto efectivo: 0 cargas, 0 inferencias. Solicitud:

`/tmp/opencode/dq-dev652-h27-v9c-preparation-v1/authorization.request.json`

No se ejecutó GPU, CT2L, V9b, reranker, DQ-Pilot, H38-H61 o I01-I20.

## Próximo paso

Autorizar específicamente una carga y dos inferencias perceptuales H27. Después,
ejecutar comparación/formulación CPU. Solo una pregunta automática válida pasará a
revisión perceptual; no se solicitará respuesta humana antes de esa revisión.
