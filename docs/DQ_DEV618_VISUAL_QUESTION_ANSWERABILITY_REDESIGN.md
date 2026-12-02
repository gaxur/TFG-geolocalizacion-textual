# DQ-DEV.6.18: rediseño de contestabilidad visual

## 1. Decisión

```text
VISUAL_ANSWERABILITY_REDESIGN_RECOMMENDED
```

Se propone una policy V7 posterior a V6 que mantiene el contrato mínimo y añade
instrucciones/gates de contestabilidad observacional. Es un prototipo CPU no
integrado en el worker/runtime.

No se ejecutaron GPU, modelos, CT2L, Qwen textual, E1 o DQ-Pilot. H26 y H27
permanecen congelados y se usan únicamente como regresiones históricas.

## 2. Diagnóstico H27

La pregunta H27 pasó:

- JSON y schema V6;
- grounding candidato-imagen-OSM;
- integridad textual;
- ausencia de aliases, coordenadas, scores y GT;
- estabilidad automática: edificio, fachada e intersección;
- raw-first, materialización lossless y commit.

Fue rechazada porque preguntaba:

> ¿En qué intersección se encuentra...?

Ese enunciado no pide solamente reconocer un rasgo. Puede exigir identificar una
ubicación, conocer nombres de calles, consultar un mapa o reconocer previamente
el lugar.

V6 marcaba `user_answerability=unverified`, correctamente, pero no tenía un gate
determinista para solicitudes explícitas de conocimiento geográfico externo.

## 3. Separación de garantías

| Dimensión | Gate determinista posible | Revisión perceptual/independiente |
|---|---|---|
| Sintaxis/schema | Sí | No necesaria |
| Grounding estructural | Sí | No prueba visibilidad |
| Leaks/GT/coordenadas | Parcialmente sí | Casos lingüísticos complejos |
| Texto completo | Sí | No necesaria |
| Identificación geográfica externa | Conservadoramente sí | Ambigüedades |
| Objeto temporal único | Conservadoramente sí | Contexto real |
| Presuposición | Señales parciales | Sí |
| Grounding fotográfico | No | Sí, visión real |
| Observabilidad in situ | No plenamente | Sí |
| Discriminación | No plenamente | Sí |

No se atribuye el rechazo a grounding fotográfico incorrecto: esta revisión no
inspeccionó perceptualmente las imágenes.

## 4. Principio de contestabilidad

La persona no tiene por qué conocer su ubicación. Una pregunta visual debe poder
responderse observando o recordando el entorno, sin:

- mapa;
- coordenadas;
- nombres de calles;
- nombre del barrio;
- identificación previa del lugar.

Formas orientativas:

- «¿Ves...?»;
- «¿Hay...?»;
- «¿Puedes observar...?»;
- «¿La calle tiene...?»;
- «¿El edificio presenta...?»;
- «¿La intersección tiene...?».

No son plantillas obligatorias. Preguntas abiertas como «¿Cómo es la fachada que
ves?» son válidas porque solicitan descripción observable, no ubicación.

## 5. Diseño V7 propuesto

V7 mantiene exactamente el schema mínimo V6:

- ASK: acción, pregunta y evidencia anidada;
- STOP: acción y razón;
- ABSTAIN: acción y razón.

No reintroduce type, scope, relation candidate o justification.

Cambios limitados a:

1. prompt con principio explícito de observación sin conocimiento geográfico;
2. gate host de contestabilidad;
3. señales diagnósticas de genericidad, estabilidad y respuesta negativa;
4. rúbrica perceptual obligatoria para propiedades no decidibles.

Qwen3-VL sigue generando la pregunta. El host solo acepta/rechaza; no reformula.

## 6. Gate host V7

Rechazos conservadores:

- «¿En qué intersección/calle/barrio/lugar...?»;
- «¿Cómo se llama la calle/intersección...?»;
- «¿Dónde estás/te encuentras...?»;
- coordenadas, código postal o dirección;
- presuposiciones definidas inequívocas;
- relación espacial proxy prohibida por V6;
- objeto móvil como único fundamento.

Preguntas elegibles para revisión:

- presencia/atributo observable;
- descripción abierta del entorno;
- infraestructura estable;
- señalización fija, con temporalidad y legibilidad aún pendientes.

Una pregunta observable pero genérica no se rechaza automáticamente. Se marca:

```text
genericity=requires_discriminative_review
discriminative_utility=unverified
```

## 7. Estabilidad temporal

Prioridad:

- geometría vial e intersecciones;
- edificios/fachadas;
- arquitectura/balcones;
- monumentos y estructuras permanentes.

Cautela:

- comercios, carteles, toldos y señalización mutable.

Rechazo como fundamento único:

- vehículos, peatones, sombras y meteorología.

Se distingue autobús móvil de parada señalizada. Una respuesta negativa nunca se
interpreta automáticamente como exclusión:

```text
negative_answer_interpretation=non_exclusionary_due_to_proxy_occlusion_and_time
```

## 8. Responsabilidades

### Prompt

- explicar que el usuario puede desconocer su ubicación;
- favorecer observación y estabilidad;
- permitir STOP/ABSTAIN;
- considerar sí/no/no sé/no puedo comprobarlo;
- prohibir descarte por ausencia móvil.

### Host

- schema, grounding, leaks e integridad;
- gate conservador de conocimiento externo;
- señal temporal;
- no reparación ni reclasificación.

### Revisión perceptual

- visibilidad real en proxy;
- legibilidad;
- observabilidad probable;
- utilidad discriminativa;
- presuposición contextual;
- estabilidad no resoluble lexicalmente.

### Preparación de evidencia

- asociaciones geométricas únicas;
- imágenes/cache/licencias/hash;
- diversidad de secuencia;
- categorías OSM;
- no afirmar visibilidad.

## 9. Prototipo CPU

```text
research/dialoguevpr_visual_answerability_v7.py
SHA-256 8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52
```

Incluye:

- `answerability_signal()`;
- `validate_answerability_v7()`;
- `build_prompt_v7()`;
- razones de rechazo explícitas;
- señales no autoritativas para revisión.

No está conectado al worker, backend o frontend y no autoriza inferencia.

## 10. Fixtures y regresiones

```text
tests/test_dq_dev618_answerability_v7.py
SHA-256 f3b54e16666b4a6a821d2ef08a527a038ad5d0e73bda93e79f896251760fbf21
```

Casos:

- identificar intersección/calle/ubicación/coordenadas;
- presencia y atributo observables;
- descripción abierta válida;
- pregunta observable pero genérica;
- cartel comercial mutable;
- autobús móvil frente a parada estable;
- relación espacial no sustentada;
- interpretación no excluyente de «no»;
- STOP y ABSTAIN;
- regresión H27 rechazada;
- H26 conservado solo como historia, no objetivo.

Resultado ampliado:

```text
56 tests CPU PASS
py_compile PASS
git diff --check PASS
GPU/model loads/inferences 0
```

## 11. Limitaciones

- Patrones lingüísticos no cubren toda la semántica española.
- Una pregunta observacional puede seguir siendo imposible por oclusión.
- «Cartel fijo» no garantiza permanencia o legibilidad.
- Genericidad y discriminación requieren comparar evidencia perceptualmente.
- Mapillary no es la vista exacta del usuario.
- Una respuesta negativa puede reflejar tiempo/perspectiva, no ausencia.
- No se demuestra mejora de ASK ni de retrieval.

## 12. Evaluación futura fuera de H26/H27

No reutilizar H26/H27 para ajustar V7.

Procedimiento propuesto:

### Fase A: rankings

1. Predeclarar IDs entre H28-H37 antes de ejecutar modelos.
2. Ejecutar CT2L solo bajo autorización separada.
3. Congelar rankings completos de 253 candidatos y hashes.
4. No abrir GT ni H38-H61.

### Fase B: elegibilidad visual

1. Aplicar criterios metadata/geometry/cache predeclarados.
2. Exigir mínimo dos candidatos con evidencia única.
3. Exigir SHA/secuencias distintas y calidad técnica.
4. Excluir por dependencia objetiva, nunca por facilidad de pregunta.
5. Congelar cohorte antes de VLM.

### Fase C: piloto V7

1. Una llamada por consulta, cero retries/fallback.
2. Informar ASK/STOP/ABSTAIN/fallo con denominador completo.
3. Aplicar gates automáticos.
4. Someter ASK a revisión perceptual real, ciega a GT.
5. No solicitar respuestas/E1 hasta aceptar la policy en más de un caso.

El conjunto H38-H61 permanece sellado.

## 13. Criterios de aceptación

Antes de diálogo humano:

- 100 % grounding estructural;
- cero leaks/GT/coordenadas;
- cero relaciones proxy inseguras;
- cero preguntas que exijan ubicación externa;
- cero preguntas temporales-only;
- texto completo;
- revisión perceptual de observabilidad/presuposición/discriminación;
- denominador completo y fallos informados.

No se fija una tasa mínima de ASK sin datos independientes. STOP/ABSTAIN válidos
no son fallos.

## 14. Preservación

- V5/H26 intacto;
- V6/H27 y Worker V8 intactos;
- raw, revisiones, hashes y decisiones preservados;
- D098 intacto, Atlas detenido;
- H38-H61 sellado;
- sin GT, GPU, CT2L, Qwen textual, DQ-Pilot o E1;
- sin preguntas nuevas.

## 15. Decisión final

```text
VISUAL_ANSWERABILITY_REDESIGN_RECOMMENDED
```

V7 se recomienda como diseño para evaluación futura fuera de H26/H27. No se
integra ni ejecuta automáticamente.
