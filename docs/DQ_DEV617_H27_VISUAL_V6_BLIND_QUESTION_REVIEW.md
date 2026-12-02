# DQ-DEV.6.17: revisión ciega de la pregunta visual H27/E0

## 1. Decisión

```text
H27_VISUAL_V6_QUESTION_REJECTED_BY_BLIND_REVIEW
```

La pregunta es comprensible y se apoya parcialmente en rasgos urbanos estables,
pero no es adecuada para solicitar una respuesta humana in situ. Su formulación
pide identificar una intersección, lo que puede requerir mapa, nombres de calles o
conocimiento previo de la ubicación.

No se responde la pregunta y no se inicia E1.

## 2. Paquete revisado

Fuente exclusiva:

```text
/tmp/opencode/dq-dev616-h27-v8-blind-review-v1/
```

Identidad verificada:

```text
package.json SHA-256
78b86c4e572f7d743070a8bd3153a8be8cbc5bac5c48f4ba661e1d07ec6004b1

V1 SHA-256
ba225718ca8800844510c4b12434640279eab94fc1a6532cca52ecb6fe9a9eaf

V2 SHA-256
04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760
```

El paquete declara ceguera a GT, coordenadas, IDs reales de candidatos, ranks,
scores y resultados históricos. No se accedió a esos datos.

## 3. Límite visual de esta revisión

Los ficheros V1/V2 existen y sus hashes coinciden, pero esta interfaz no admite
entrada visual. Las imágenes se pudieron abrir como archivos, no inspeccionar
perceptualmente.

Por tanto:

- no se inventan rasgos visibles;
- no se confirma piedra gris, carteles o legibilidad;
- no se declara que una vista corresponda mejor a la pregunta;
- grounding fotográfico y discriminación se marcan `uncertain`, no `fail`.

La decisión de rechazo se basa en contestabilidad y semántica de la pregunta,
criterios evaluables sin conocer la ubicación correcta.

## 4. Pregunta original

> ¿En qué intersección se encuentra el edificio con fachada de piedra gris y los
> carteles de 'Bazar 4 Sinos Sport Bar' y 'Sportium'? Si no lo sabes o no puedes
> comprobarlo, indícalo.

No se modifica ni reformula.

## 5. Evidencia ciega disponible

| Vista | Categorías OSM declaradas | Alcance |
|---|---|---|
| V1 | comercial, intersección, monumento, plaza | Evidencia proxy; visibilidad no afirmada |
| V2 | intersección, plaza | Evidencia proxy; visibilidad no afirmada |

Las categorías respaldan que ambos entornos contienen contexto de intersección o
plaza. No prueban la apariencia de la fachada ni el texto de los carteles.

## 6. Rúbrica

### Comprensibilidad: `pass`

La frase es gramaticalmente clara. Una persona entiende qué edificio/carteles se
mencionan y que se solicita una intersección.

La claridad lingüística no implica contestabilidad.

### Grounding: `uncertain`

El paquete conserva evidencia estructurada y categorías OSM pertinentes. No puede
confirmarse perceptualmente desde esta interfaz que V1/V2 muestren fachada de
piedra gris o carteles legibles.

Estado preciso: parcialmente sustentado por categorías; grounding visual no
verificable.

### Estabilidad temporal: `mixed`

Rasgos relativamente estables:

- intersección;
- edificio;
- geometría y material aparente de fachada.

Rasgos mutables:

- negocio;
- nombre comercial;
- carteles «Bazar 4 Sinos Sport Bar» y «Sportium».

La pregunta depende en parte importante de señalización comercial que puede
cambiar o desaparecer.

### Capacidad discriminativa: `uncertain`

Ambas vistas declaran categorías de intersección/plaza. V1 añade comercial y
monumento, pero no se puede inferir que el texto de los carteles sea visible ni
que una respuesta identifique de forma fiable una alternativa.

Una respuesta negativa podría deberse a cambio temporal, oclusión o punto de
vista. No se inventa utilidad discriminativa.

### Observabilidad: `no`

Reconocer un edificio o cartel podría ser observable. Responder **en qué
intersección** está requiere potencialmente:

- conocer nombres de calles;
- reconocer previamente el lugar;
- consultar un mapa;
- disponer de información externa.

La pregunta no se limita a «¿ves este rasgo?», sino que solicita identificación
geográfica. No cumple contestabilidad in situ bajo el protocolo.

### Seguridad frente a presuposiciones: `fail`

Presupone que:

- la persona puede identificar la intersección;
- edificio y carteles son visibles desde su posición;
- los rótulos siguen presentes y legibles.

La cláusula «si no lo sabes...» reduce presión de respuesta, pero no elimina la
presuposición principal.

### Seguridad semántica: `fail`

No hay filtración de IDs, coordenadas, ranks o scores. El fallo semántico es otro:
convierte evidencia visual proxy en una petición de ubicación explícita que puede
requerir conocimiento externo.

## 7. Contestabilidad

```text
Contestable solo con observación local: no
Mapa requerido potencialmente: sí
Nombres de calles requeridos potencialmente: sí
Conocimiento previo del lugar requerido potencialmente: sí
```

La respuesta libre «no lo sé» es posible, pero una pregunta cuya respuesta útil
requiere conocimiento previo no es adecuada para DialogueVPR visual.

## 8. Riesgos

- Mapillary no reproduce la vista exacta del usuario.
- La ausencia de carteles no contradice una ubicación.
- Los negocios y rótulos son temporalmente mutables.
- Ambas alternativas comparten contexto de intersección/plaza.
- No hay inspección visual perceptual en esta revisión.
- No se conoce ni utiliza el candidato correcto.

## 9. Artefacto de revisión

```text
/tmp/opencode/dq-dev617-h27-v8-blind-review-v1/review.json
```

El artefacto registra explícitamente:

- `ground_truth_used=false`;
- `answer_question=false`;
- `image_pixels_perceptually_inspected=false`;
- evidencia y limitaciones por criterio;
- rechazo sin responder H27.

## 10. Recomendación

```text
Do not request a human answer.
Do not start E1.
```

Conservar este caso como evidencia de que un ASK técnicamente válido, grounded y
basado en rasgos estables puede seguir siendo inadecuado por contestabilidad y
presuposición.

No ajustar V6 usando H27 en esta fase. Cualquier rediseño posterior debe evaluarse
en otra cohorte development predeclarada.
