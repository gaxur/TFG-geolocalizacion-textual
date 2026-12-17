# Cohorte development para DialogueVPR y `en_cartographic`

## Alcance

Este incremento prepara una campaña textual de desarrollo posterior a
`DIALOGUE_V3_EN_CARTOGRAPHIC_INTEGRATION_COMPLETE`. No repite el piloto
histórico, no abre H38–H61, no usa I01–I20 y no ejecuta VLM.

La cohorte sirve para observar el comportamiento de DialogueVPR y
`en_cartographic` sobre varias consultas. Sigue siendo development y no puede
sustituir una evaluación independiente.

## Selección predeclarada

La selección se fijó en
[`config/dialogue_development_h26_h37_cohort.json`](../../../config/dialogue_development_h26_h37_cohort.json)
antes de ejecutar nuevas inferencias o recoger respuestas. No se consultaron
rankings DialogueVPR ni métricas para elegir casos.

| Consulta | Estrato de escena |
|---|---|
| H26 | Intersección residencial y comercio identificable |
| H27 | Vía de varios carriles y edificio monumental |
| H28 | Calle curva, paso de peatones y farmacia |
| H29 | Arco, soportales y plaza |
| H31 | Pasaje cubierto y comercio identificable |
| H33 | Plaza monumental y torre con reloj |
| H36 | Calle comercial estrecha |
| H37 | Calle peatonal, museo y mural |

Criterios: descripción humana española congelada, imagen local con SHA-256,
escena exterior, diversidad estructural y de pistas, menor redundancia y menor
dependencia de elementos temporales. Se excluyeron H30, H32 y H35 por
redundancia dentro de esta cohorte y H34 porque su pista dominante es una obra
temporal. Estas exclusiones no expresan rendimiento esperado.

Las ocho consultas tienen descripción e imagen disponibles. La referencia es
una cámara Mapillary de precisión desconocida y solo se abrirá tras congelar los
rankings. No equivale a la posición exacta de una persona.

## Recogida secuencial

[`fases/05_experimentos/DialogueVPR/scripts/render_dialogue_development_turn.py`](scripts/render_dialogue_development_turn.py)
genera un paquete HTML para un único turno. Presenta:

- imagen con identidad y hash conservados en `turn.json`;
- descripción española original;
- pregunta DialogueVPR actual;
- respuesta literal y clase `affirmation`, `negation`, `unknown`,
  `unobservable`, `ambiguous` o `stop`.

La página no incluye coordenadas, rankings, GT ni preguntas futuras. Cada
respuesta enlaza `package_id`, consulta, turno y SHA-256 del literal. No exige
revisión A/B ni adjudicación, pero sí atestación humana y ausencia de contexto
externo. Una pregunta posterior solo se materializa después de incorporar la
respuesta y calcular el nuevo ranking.

## Ejecución preparada

El runner
[`scripts/run_dialogue_development.py`](../../../scripts/run_dialogue_development.py)
reutiliza los contratos y componentes existentes:

- `dialogue-spanish-accumulation-v1`;
- `dialogue-en-cartographic-integration-v1`;
- `EnCartographicQueryCompiler`;
- `AdaptiveEnCartographicDialogueOrchestrator`;
- `run_paired_frozen_trajectory()`.

Los modos `start` y `answer` realizan una transición adaptativa cada vez y
persisten el estado. El modo `paired` consume una acumulación española ya
congelada. Los imports y cargas de Qwen3-8B y CT2L ocurren solo después de
validar autorizaciones, hashes y el gate `stable-swap-v1`.

La preparación canónica está en:

```text
results/generated/dialogue-development-h26-h37-v3/cohort.json
results/generated/dialogue-development-h26-h37-execution-v3/plan.json
results/generated/dialogue-development-h26-h37-execution-v3/authorization-qwen3_8b.request.json
results/generated/dialogue-development-h26-h37-execution-v3/authorization-ct2l.request.json
results/generated/dialogue-development-h26-h37-execution-v3/authorization-post_freeze_evaluation.request.json
```

Las tres solicitudes están pendientes y no reutilizan autorizaciones históricas.
El preflight declaró cero modelos cargados y cero VLM ejecutados. Los intentos v1
y v2 quedan superseded: v1 usaba rutas absolutas y no exponía aún el modo pareado;
v2 conservó un hash de runner obsoleto y rutas absolutas en las solicitudes.

## Evaluación posterior

[`evaluate_dialogue_development.py`](evaluate_dialogue_development.py)
solo acepta trayectorias que declaren rankings congelados antes de acceder a la
referencia. Informa todas las rondas; no selecciona retrospectivamente la mejor
mediante GT.

Métricas preparadas:

- Recall@1/5/10 cuando exista candidato exacto asignable;
- GeoRecall@1/5/10 para umbrales predeclarados;
- distancia Top-1 y mínima Top-1/5/10;
- posición del candidato exacto o proxy;
- mejora, empeoramiento o empate entre rondas;
- delta de posición y Jaccard@10;
- resultados por consulta/ronda y agregados por ronda.

## Estado y siguiente acción

Hay 8 consultas, 8 imágenes y 8 descripciones, pero 0 respuestas DialogueVPR.
Por ello P3-06 continúa bloqueada para resultados y P7-02 continúa bloqueada
para evaluación independiente. La siguiente acción es autorizar Qwen3-8B y CT2L
para el primer `start` de H26 con el plan v3, generar su paquete de turno y obtener una respuesta
humana literal. No se autoriza automáticamente esa acción desde esta preparación.

## Preflight H26

El preflight del 9 de noviembre de 2026 verificó cohorte, H26, imagen, snapshot
Qwen3-8B, CT2L, CLIP, galería de 253 candidatos, embeddings, política y recursos.
El gate `stable-swap-v1` pasó con cero procesos compute y cero actividad de swap
durante cinco muestras, aunque la swap sigue casi llena y conserva riesgo
residual.

La ejecución quedó bloqueada antes de solicitar aprobación. El runner host carga
Qwen y CT2L en un proceso: `.venv-cvgtext` tiene Transformers 4.44.2 y no reconoce
`model_type=qwen3`; el Python con Transformers 5.9.0 reconoce Qwen3, pero no tiene
CLIP. La imagen unificada `crosstext2loc-gb10:f511` sí está disponible y fue
validada históricamente, pero el runner H26 todavía no la usa.

Se preparó un plan H26 estricto en
`results/generated/dialogue-development-h26-start-v1/`: una carga y una llamada
por modelo, cero reintentos, sin referencias, GT, coordenadas, H38–H61 o VLM. Sus
solicitudes permanecen pendientes y no deben aprobarse hasta implementar y
rehashar una frontera compatible. No existen EN0, ranking E0, pregunta o página
humana de H26.

## Anotación humana del ensayo multiconsulta


### Estado

Plantilla de recogida prospectiva. No contiene respuestas ni autoriza inferencia.

### Instrucciones

1. La persona recibe únicamente la descripción/escena autorizada y la pregunta
   del turno actual.
2. No ve rankings, candidatos, mapas, OSM, coordenadas, GT, predicciones ni
   preguntas futuras.
3. Responde literalmente con información observable. Puede responder que no
   puede comprobarlo; no debe inferir inexistencia por ausencia visual.
4. Cada respuesta conserva texto, hash, turno, intención y timestamp.
5. La interpretación automática y el claim derivado se almacenan por separado y
   nunca sustituyen el literal humano.
6. Una segunda revisión verifica correspondencia pregunta–respuesta y cegado.
7. Las respuestas se congelan antes de generar consultas, rankings o abrir la
   referencia geográfica.

### Elegibilidad

Una consulta solo es elegible cuando descripción, preguntas y respuestas están
completas, atestadas como humanas, revisadas y congeladas. La referencia
geográfica se conserva en un sidecar separado bajo custodia. Se requieren al
menos 12 consultas elegibles para ejecutar la comparación de políticas prevista.

### Exclusiones

Se excluyen respuestas simuladas, prefijadas para smoke tests, generadas por LLM,
producidas viendo rankings/GT o sin evidencia/contexto atribuible a la misma
observación. H38–H61 permanece sellado y no forma parte de esta recogida.
