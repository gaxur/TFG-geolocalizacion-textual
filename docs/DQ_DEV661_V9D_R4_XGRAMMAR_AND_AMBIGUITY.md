# DQ-DEV.6.61: V9d-r4, XGrammar y ambigüedad discriminativa

## Resultado

```text
V9D_R4_XGRAMMAR_CPU_VALID
H27_BLOCKED_NO_UNAMBIGUOUS_CONTRAST
```

La causa del objeto ASK incompleto se reprodujo y corrigió en CPU. Sin embargo, la
revisión independiente concluye que K1 no es inequívocamente discriminativo: un
edificio de esquina puede formar parte de un frente continuo. El catálogo r4 queda
vacío y no se prepara una nueva inferencia GPU.

## Diagnóstico XGrammar

En r3 se usó `oneOf` ASK/STOP/ABSTAIN y un patrón negativo con caracteres no ASCII.
La reproducción con tokenizer/modelo/XGrammar exactos mostró:

- el objeto ASK incompleto podía avanzar como prefijo, pero no estaba completed y
  EOS era rechazado;
- el worker no consultaba `GrammarMatcher.is_completed()` como criterio de parada;
  `model.generate` continuó hasta `max_new_tokens`, emitiendo whitespace en un
  estado incompleto;
- un ASK completo escrito en un orden distinto al esperado tampoco era aceptado;
- XGrammar 0.2.1 avisaba que la clase negativa con `¿` se truncaba a ASCII.

La guía restringía logits, pero no garantizaba terminación al cerrar JSON ni
compensaba una unión/orden de propiedades incompatible.

## Contrato r4

V9d-r4 usa un único objeto plano, sin `oneOf`, con todos los campos siempre
requeridos:

```json
{
  "action": "ASK|STOP|ABSTAIN",
  "reason": "NONE|...",
  "contrast_ref": "NONE|K1|...",
  "alternative_A": "",
  "alternative_B": "",
  "neutral_answer": "NONE|No puedo determinarlo",
  "public_question": ""
}
```

El schema exige presencia/tipos. El host aplica invariantes:

- ASK: reason distinto de terminal, K real, A/B declarativas y no vacías, neutral
  exacto, pregunta completa;
- STOP/ABSTAIN: K=NONE, A/B/pregunta vacíos y neutral=NONE;
- grounding, novedad, literalidad y seguridad permanecen.

No hay `reasoning_summary`. No hay regex no ASCII: el host prohíbe `¿?` en A/B.

## Reproducción CPU de gramática

Con Qwen tokenizer, XGrammar 0.2.1 y strict mode:

| Documento | Tokens aceptados | Completed | EOS | Terminated |
|---|---|---|---|---|
| ASK incompleto | no | no | no | no |
| ASK completo | sí | sí | sí | sí |
| STOP completo | sí | sí | sí | sí |

No aparecieron warnings de regex no ASCII.

## Ambigüedad de K1

K1 compara:

- `continuous_frontage` en C2;
- `corner_building` en C1/C3.

Estas propiedades no son mutuamente excluyentes. Un edificio de esquina puede
continuar la alineación de fachadas de una manzana. Una persona podría observar
ambas, por lo que una respuesta no separaría necesariamente los grupos.

Evaluación:

```text
status: AMBIGUOUS_COEXISTENCE
reason: corner_building_can_belong_to_continuous_frontage
mutually_exclusive_practical: false
```

No se inventa otro contraste y no se usa GT.

## Pruebas CPU

- schema plano con todos los required;
- ASK/STOP/ABSTAIN completos;
- ASK incompleto rechazado;
- XGrammar completed/EOS/terminated;
- alternativas declarativas y literalidad;
- grounding y novedad;
- K1 ambiguo y catálogo filtrado vacío;
- ausencia de templates deterministas.

Resultado relacionado: `20 passed`.

## Campaña

No se materializa request generativo ni autorización consumible porque no hay
contrastes admisibles tras revisión.

```text
/tmp/opencode/dq-dev661-v9d-r4-readiness-v1/
status: BLOCKED_NO_UNAMBIGUOUS_CONTRAST
effective loads/inferences: 0/0
```

Presupuesto únicamente hipotético si aparece un contraste futuro:

```text
1 carga
1 inferencia
384 tokens
0 retries/fallback/batching
```

## Próximo paso mínimo

Buscar, en CPU y sin GT, otro contraste de las percepciones existentes que sea
prácticamente incompatible. Si no existe, obtener nuevas evidencias/percepciones de
otro caso development permitido. No ejecutar K1 de nuevo y no relajar la revisión
de ambigüedad.
