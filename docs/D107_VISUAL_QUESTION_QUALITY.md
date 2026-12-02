# D107: calidad de pregunta y grounding humano

## Diagnóstico D106.1

Pregunta: «¿Dónde está el paso de cebra en la imagen?».

| Dimensión | Evaluación |
|---|---|
| Estructura | Válida: ASK, JSON/Draft/semántica/commit PASS |
| Naturalidad | Gramaticalmente comprensible |
| UX | Inadecuada: usuario no ve la imagen candidata |
| Grounding referencial | Válido: C1/C2, I1/I2 allowlisted y asociados |
| Grounding visual | Pendiente de revisión humana de píxeles |
| Discriminación | Plausible, no demostrada |
| Presuposición | «Dónde está el paso» presupone existencia |

No se afirma corrección visual.

## Política

ID `dialogue_visual_reference_policy_d107_v1`, versión 1.0.0.

- ACCEPT: sin referencias al medio/internas; solo aptitud textual.
- TRANSFORM: eliminación exacta de un único adjunto `en la/esta/esa
  imagen|foto|fotografía` antes de `?`, seguida de revalidación D106 completa.
- REJECT: comparaciones de imágenes, ordinales/posiciones del panel, predicados
  dependientes del medio, candidatos/ranking/aliases, múltiples spans o cambios
  semánticos necesarios.

No se permite sustituir «imagen» por «entorno», añadir «cerca de ti», cambiar
«dónde» por «hay» o resolver pronombres.

D106.1 se clasifica TRANSFORM:

```text
Origen: ¿Dónde está el paso de cebra en la imagen?
Propuesta: ¿Dónde está el paso de cebra?
```

Sigue `publishable=false` por presuposición y grounding/discriminación pendientes.

## Paquete humano

Ruta: `/tmp/opencode/d107-grounding-review-d1061-v1/`.

- Package: `d107-review-package-sha256-bf75a57fc9e627094104d9f54cbd820928b4e30fc9cfab1fbefdf760c3df3c60`.
- I1 SHA: `ae30b0a320d462466f4526e1f37f1738a641565062f047d1003118096a58e476`.
- I2 SHA: `d83aa2f0ee79879986d0698c14ce06628895f71b60298c27d3c9607839afb53f`.
- Copias byte-exactas con licencia/atribución.
- Sin GT, coordenadas, scores, IDs reales de candidato o review de modelo.

Estado: `pending_human_review`. No se ha realizado revisión humana.

## Criterios de aceptación

Solo aceptar si una persona confirma:

1. paso de cebra visible en I1 e I2;
2. diferencia comprobable entre candidatos;
3. pregunta respondible in situ;
4. presuposición segura;
5. oclusión/calidad suficientes;
6. justificación escrita.

`unverifiable` no contradice, pero bloquea aceptación. Una reescritura humana debe
registrarse aparte, no como TRANSFORM automático.

## Resultado humano

No disponible. `review.json` permanece completamente `pending`.

## Riesgos y siguiente paso

Regex puede tener falsos positivos/negativos; eliminar locativo no resuelve
presuposición; cámara no equivale a observador; presencia compartida no implica
discriminación. El siguiente paso es revisión humana real I1/I2. Solo si pasa debe
ampliarse D107 a un pequeño conjunto development antes de proponer integración.
