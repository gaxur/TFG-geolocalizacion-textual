# Fase 5 · Diseño y ejecución experimental

El protocolo factorial aplica ocho configuraciones a las mismas 50
descripciones. Qwen y CrossText2Loc son obligatorios. DialogueVPR, OSM y VLM son
los tres factores binarios. Las referencias geográficas quedan en custodia
hasta cerrar los resultados técnicos. Los expedientes de desarrollo y la
calibración conservan sus propios registros y criterios.
[Protocolo y custodia](PHASE5_GEOGRAPHIC_EVALUATION.md) ·
[Marco, matriz y reanudación](Evaluacion_factorial/README.md) ·
[Calibraciones](Calibraciones/README.md) · [Métricas](../06_analisis_documentacion/Metricas/README.md).

| Contrastes | Registro por componente |
|---|---|
| Fidelidad y recuperación | [Qwen](Qwen/README.md) · [CrossText2Loc](CT2L/README.md) |
| Preguntas y continuidad | [DialogueVPR](DialogueVPR/README.md) |
| Cobertura y refinamientos | [Extractor](Extractor_Evidencias/README.md) · [OSM](Verificador_OSM/README.md) · [VLM](VLM/README.md) |
| Recursos y latencia | [Rendimiento](Rendimiento/README.md) |

La [evaluación humana](Evaluacion_humana/README.md) separa las anotaciones, el protocolo de recogida y las limitaciones de las referencias. Las pruebas de software de cada método se encuentran en su propio directorio `tests/`. Los informes y las medidas son evidencias experimentales.

El registro experimental reúne comandos, hashes, resultados, limitaciones y
enlaces a los recibos privados. La hoja de ruta recoge el estado de aceptación
de la cohorte, el observador y la campaña.
[Experimentos](../../docs/EXPERIMENTS.md) ·
[Hoja de ruta](../../docs/TFG_COMPLETION_ROADMAP.md).
