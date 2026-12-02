# DQ-DEV.6.66: comparación visual directa v2

## Resultado

```text
DIRECT_VISUAL_V2_CPU_READY_H37_PILOT_PENDING_AUTHORIZATION
```

Se implementó una revisión independiente que mantiene comparación y redacción
libres mediante Qwen3-VL, pero elimina la descripción original del prompt
multimodal. La descripción permanece en host únicamente para validar novedad tras
generar.

No se modificó direct_v1 ni V9d-r4.

## Auditoría del fallo direct_v1

Hechos observados:

- el prompt incluía la descripción H37 completa;
- el input alcanzó 1.472 tokens;
- evidence_A y evidence_B copiaron literalmente el inicio de esa descripción;
- A/B fueron idénticas y truncadas;
- same_referent/permanent quedaron NONE;
- la pregunta contenía dos interrogaciones y repetía información conocida.

La copia no fue solo una hipótesis de prompt: existe coincidencia textual directa
entre descripción, ambas evidencias y alternativas. También hubo fallos de
comparación/selección y redacción. El schema permitió evidencias equivalentes porque
no exigía diferencia semántica explícita.

## Diferencias direct_v1 / direct_v2

| Aspecto | direct_v1 | direct_v2 |
|---|---|---|
| Descripción en prompt | completa | ausente |
| Historial en prompt | sí | no |
| Novedad | prompt + host | solo host post-generación |
| Campos autoafirmados | permanencia/perspectiva/exclusividad | eliminados |
| Diferencia explícita | no | `visual_difference` |
| Evidencia A/B distinta | no exigida | identidad/paráfrasis rechazadas |
| Alternativas distintas | identidad añadida post hoc | identidad/equivalencia rechazadas |
| Revisión pixel | obligatoria | obligatoria y ampliada |

## Prompt exacto

```text
Compara directamente I1 y I2 píxel a píxel. No tienes descripción previa: identifica una diferencia visual positiva entre el mismo referente local de ambas escenas. Devuelve un único JSON plano con todos los campos del schema.
Tú decides ASK, STOP o ABSTAIN. Para ASK usa C1/I1 y C2/I2, evidence_A/B positivas y distintas, visual_difference concreta, alternativas declarativas distintas y neutral "No puedo determinarlo". Ambas alternativas deben aparecer literalmente en una sola public_question. No uses ausencia/falta de visibilidad, elementos temporales, texto/comercios, colores/materiales dudosos, iluminación, orientación izquierda/derecha ni rasgos compatibles simultáneamente. No copies una frase común para ambos lados. No menciones imágenes/candidatos/aliases/ranks/scores en public_question. Si no hay diferencia fiable, STOP/ABSTAIN con aliases NONE y strings vacíos. Qwen selecciona y redacta; no hay ontología ni plantilla.
```

## Envelope XGrammar

Campos planos siempre presentes:

```text
action, reason
candidate_A/B, image_A/B
evidence_A/B
visual_difference
alternative_A/B
neutral_answer
public_question
```

No hay `oneOf`. El envelope STOP se comprobó como accepted/completed/EOS/
terminated con XGrammar exacto.

## Validadores añadidos

- evidencia A/B idéntica;
- paráfrasis detectable mediante conceptos y similitud léxica;
- alternativas idénticas;
- alternativas semánticamente equivalentes detectables;
- grounding alternativa-evidencia mediante tokens/conceptos;
- diferencia vacía o basada en ausencia;
- copia de ambas evidencias desde descripción host-only;
- pregunta doble/incompleta;
- aliases cruzados, temporales, ausencia y proxy.

La diferencia léxica no se considera prueba semántica suficiente. Un ASK que pase
queda `semantic_distinction_pending_pixel_review`.

## Revisión perceptual

La revisión independiente exige:

- evidence A/B grounded;
- mismo referente;
- diferencia real;
- exclusividad práctica;
- perspectiva segura;
- observabilidad por usuario;
- pregunta clara;
- alternativas no ambiguas.

Sin revisión no hay aprobación.

## Pruebas CPU

- evidencias idénticas y parafraseadas;
- alternativas idénticas/equivalentes;
- copia de descripción;
- diferencia válida;
- ausencia inferida;
- pregunta doble;
- ASK/STOP/ABSTAIN;
- XGrammar terminado;
- package H37 de dos imágenes;
- direct_v1 y V9d-r4 byte-exactos.

Resultado relacionado: `25 passed`.

## Piloto H37

```text
/tmp/opencode/dq-dev666-h37-direct-v2-preparation-v1/
manifest: 629e095674f60c214ef6f304930bd9eeb113c6fab6bd899c66d50038f8708f3b
```

Reutiliza exactamente I1/I2 de H37 y sus asociaciones. El modelo ve dos imágenes
juntas y el prompt anterior; la descripción solo aparece en `validation_context`,
no en el prompt.

## Hipótesis falsable

Hipótesis: retirar la descripción completa evita copia y aumenta la probabilidad de
evidencias A/B distintas y grounded en píxeles.

La refutan:

- A/B idénticas o parafraseadas;
- ambas evidencias copiadas del contexto conocido;
- ninguna diferencia positiva;
- STOP/ABSTAIN por falta de diferencia.

## Presupuesto pendiente

```text
1 carga Qwen3-VL-8B
1 inferencia multimodal conjunta
2 imágenes
512 tokens
0 retries/fallback/batching
```

Efectivo: 0/0. No se ejecutó GPU.

## Próximo paso

Autorizar una única inferencia H37 direct_v2. Si ASK pasa el gate automático,
materializar revisión pixel independiente; no solicitar respuesta humana antes.
