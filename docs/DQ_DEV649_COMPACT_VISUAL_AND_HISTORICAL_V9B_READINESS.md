# DQ-DEV.6.49: prueba visual compacta y ruta corta a V9b

## Resultado

```text
NDEV_SYN_V1_COMPACT_VISUAL_PROPOSAL_PENDING_INDEPENDENT_REVIEW
```

Qwen3-VL-8B produjo un JSON completo para `NDEV-SYN-001` mediante una única
inferencia autorizada. La salida superó el contrato automático, pero no está
aprobada ni congelada y presenta riesgos semánticos que requieren revisión visual.

## Diagnóstico de DQ-DEV.6.47

Los seis raw históricos:

- comienzan con `{` y `status=PROPOSED`;
- incluyen `observations` y grounding;
- no alcanzan `description_es`;
- consumen exactamente `512/512` tokens;
- terminan como JSON incompleto.

El fallo fue presupuestario/estructural: el contrato anterior permitía hasta ocho
observaciones y el modelo seguía enumerando claims al agotar el límite. No se
repararon ni promovieron esos fragmentos.

La versión compacta limita a tres observaciones y dos limitaciones, reduce el
prompt y exige cerrar el objeto antes del límite.

## Inferencia one-shot

```text
query: NDEV-SYN-001
model loads: 1
inferences: 1
input tokens: 1049
output tokens: 509/512
margin: 3 tokens
retries: 0
fallback: 0
```

Duraciones:

- carga: 96.584,007 ms;
- generación: 50.817,127 ms;
- supervisor total: 177.991,363 ms;
- pico GPU reportado: 17.420 MiB.

No se observó Ollama concurrente en esta inferencia.

## Propuesta exacta

> La escena muestra una calle con edificios de fachadas distintas, uno con
> balcones de hierro forjado y otro con tono terracota y persianas, además de un
> letrero de tienda visible en la fachada izquierda.

Claims:

| ID | Estado | Claim | Grounding declarado |
|---|---|---|---|
| C1 | OBSERVED | Fachada con balcones de hierro forjado | foreground; edificio derecho y balcones ornamentales |
| C2 | OBSERVED | Fachada terracota con ventanas y persianas | left; edificio izquierdo |
| C3 | OBSERVED | Fachada con letrero de tienda | left; esquina izquierda |

## Revisión crítica

La propuesta es contractualmente completa, pero no debe aprobarse automáticamente:

- C1 afirma material «hierro forjado» mientras la propia limitación dice que no
  puede confirmarse sin inspección detallada;
- C2 afirma tono terracota y reconoce dependencia de iluminación;
- C3 trata un letrero comercial mutable como permanente;
- «La escena muestra» suena a descripción de imagen, no a observación natural de
  una persona situada allí;
- el grounding es autodeclarado por el mismo modelo, no revisión independiente.

Por tanto, los tres claims quedan pendientes de inspección visual. C3 es candidato
claro a rechazo; C1/C2 podrían requerir rebajar material/color conservando solo
forma visible, pero cualquier edición debe crear una versión nueva y revisarse.

Artefactos:

- `/tmp/opencode/dq-dev649-compact-run-v1/worker/NDEV-SYN-001/raw-output.json`;
- `/tmp/opencode/dq-dev649-compact-run-v1/worker/NDEV-SYN-001/proposal.json`;
- `/tmp/opencode/dq-dev649-compact-run-v1/review-package.pending.json`;
- supervisor SHA `a63c6b42e7951c58968f1631b90a44972dbbb6e6192b11d46b869e3523d1b824`.

## Otras cinco imágenes

El worker y materializador aceptan campañas de uno o seis casos. Las otras cinco
pueden ejecutarse con el mismo contrato compacto en una campaña nueva que excluya
`NDEV-SYN-001`, pero no se lanzaron y necesitan autorización explícita separada.
La primera inferencia no debe repetirse.

## Ruta histórica V9b

Se preparó `config/dq_dev649_historical_v9b_pilot.request.json`, sin autorización.

Casos development disponibles:

| Orden | Caso | Ranking CT2L | Evidencias aceptadas |
|---:|---|---|---:|
| 1 | H31 | 253, SHA `4a91bdb4...b851` | 2 |
| 2 | H29 | 253, SHA `8fd71a60...5fa7` | 3 |
| 3 | H36 | 253, SHA `66cfc3bb...a30b` | 3 |

H31 es el piloto one-shot mínimo. Los hashes de ranking, contexto, aliases y cache
manifest se verificaron. D112 marca las vistas seleccionadas como aceptadas,
representativas y técnicamente adecuadas.

Son casos históricos contaminados para development, no evaluación independiente.
No se renombrarán como NDEV y no permiten afirmar rendimiento. H28 queda excluido.

Antes de ejecutar V9b falta una conversión CPU explícita del contexto V7 a los
inputs V9b `accepted-evidence`/F3, sin modificar descripción, ranking, imágenes,
V9b o artefactos congelados. Después deberá solicitarse autorización específica
para una carga y una inferencia H31.

## Próximo paso

1. Revisión visual independiente de la propuesta `NDEV-SYN-001`.
2. Si se desea completar NDEV-SYN-V1, autorizar una campaña compacta de las otras
   cinco imágenes, sin repetir la primera.
3. En paralelo CPU, materializar el package V9b histórico H31.
4. Solicitar aparte una inferencia V9b H31 para obtener una pregunta real.

No se ejecutaron CT2L, V9b, reranker, DQ-Pilot, H38-H61 o I01-I20.
