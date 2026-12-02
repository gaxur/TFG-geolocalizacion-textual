# DQ-DEV.6.58: V9d-r2 con selección generativa por contrast_ref

## Resultado

```text
V9D_R2_CONTRAST_REF_READY_H27_ONE_GENERATION_PENDING_AUTHORIZATION
```

Se añadió una revisión contractual independiente. V9c y V9d históricos permanecen
sin cambios. El host construye todos los contrastes admisibles, pero no elige cuál
preguntar ni redacta la pregunta. Qwen selecciona `contrast_ref` y genera
alternativas/pregunta, o devuelve STOP/ABSTAIN.

## Contrato generativo nuevo

```json
{
  "action": "ASK",
  "contrast_ref": "K1",
  "alternative_A": "...",
  "alternative_B": "...",
  "neutral_answer": "No puedo determinarlo",
  "public_question": "...",
  "reasoning_summary": "..."
}
```

El modelo ya no puede enviar grupos o evidence_refs libres. El host resuelve grupos
y evidencias desde K1 después de que Qwen lo seleccione.

## Catálogo de contrastes

`build_contrast_catalogue` usa exclusivamente observaciones verificadas y exige:

- misma familia;
- valores positivos distintos;
- candidatos/grupos no solapados;
- evidence_refs reales;
- novedad semántica;
- cobertura faltante neutral.

No crea contrastes de ausencia. `level` frente a `level` queda excluido por
construcción.

## Contraste H27 disponible

El catálogo real contiene exactamente uno:

```text
K1
family: building_configuration
A: continuous_frontage -> C2 -> E6
B: corner_building -> C1,C3 -> E2,E4
confidence: HIGH
plausibility: HIGH
```

Bases visuales:

- A: «Fachada continua sin interrupciones»;
- B: «Edificio que ocupa esquina con fachada en dos direcciones» y
  «Edificio con esquina visible en el plano».

La descripción H27 menciona fachadas y edificios, pero no frente continuo ni
edificio en esquina. La novedad usa equivalencias específicas, no coincidencia de
palabras genéricas.

## Validación

Después de generar, el host comprueba:

- K existente;
- valores y grupos admisibles derivados del catálogo;
- alternativa A compatible con value_A;
- alternativa B compatible con value_B;
- novedad;
- pregunta simple y sin referencias internas/proxy;
- alternativas completas y literales en la pregunta;
- ausencia de temporales.

Los fallos semánticos y de literalidad se registran por separado. No se reescribe
la pregunta.

## Pruebas CPU

- catálogo H27 contiene solo K1;
- `level` vs `level` rechazado;
- grupos solapados nunca se materializan;
- contrast_ref inexistente rechazado por schema;
- alternativa incompatible rechazada;
- referencia a imagen rechazada;
- literalidad A/B comprobada por separado;
- contraste conocido eliminado;
- STOP y ABSTAIN válidos;
- Qwen sigue siendo selector/redactor;
- V9d original conserva hash.

Resultado relacionado: `28 passed`.

## Request preparado

```text
/tmp/opencode/dq-dev658-h27-v9d-r2-preparation-v1/
manifest SHA: ef4fbe013d08d71de5164ab7fd796817193a8c02a4be05ee5d1b5e9e5281f9c4
```

Reutiliza las tres percepciones H27 ya obtenidas; no ejecuta percepción nueva.

## Presupuesto pendiente

```text
Qwen3-VL-8B
1 carga
1 inferencia generativa
384 tokens máximos
0 percepciones
0 retries/fallback/batching
```

Presupuesto efectivo: 0 cargas, 0 inferencias. No se ejecutó GPU.

## Próximo paso

Autorizar una única inferencia H27 V9d-r2. Si Qwen selecciona K1 y redacta una
pregunta válida, preparar revisión perceptual. No solicitar respuesta humana antes
de esa revisión.
