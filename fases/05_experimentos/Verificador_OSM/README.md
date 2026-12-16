# Experimentos de verificación OSM

## 1. Objetivo

Medir qué aporta la geometría cartográfica al orden de los candidatos recuperados mediante texto.

## 2. Funcionalidad

Contrastar tres decisiones por separado. Determinar si hay evidencia utilizable, si se sostiene en el mapa y si modifica el ranking.

## 3. Modelo, versión y procedencia

La serie H26–H37 conserva la comparación entre v3, v4 y las políticas v5. La [implementación vigente](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md) fija las reglas aplicables a nuevos ensayos.

## 4. Características técnicas

Las entradas exigen una versión de catálogo y asociaciones coherente con la galería. Las evidencias deben conservar referente y soporte literal.

## 5. Arquitectura

El extractor entrega las afirmaciones admisibles. La consulta geométrica devuelve señales por candidato. La política de combinación produce el nuevo orden.

## 6. Fundamentos

Una vía puede cruzar una celda aunque sus nodos extremos estén fuera. La asociación geométrica evita reducir esa relación a la coincidencia entre puntos.

## 7. Algoritmos y fórmulas

Examinar masa de evidencia, cobertura, contribución OSM y similitud de CT2L. Comparar por consulta el primer puesto y el conjunto de los diez primeros.

## 8. Implementación del TFG

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog"></a>

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-catálogo-de-evidencias-del-verificador-geométrico-osm"></a>

### Catálogo de evidencias del verificador geométrico OSM

Este inventario documenta el corte del 26 de noviembre de 2026. Las rutas
se interpretan desde la raíz del worktree MapLibre/PGX salvo cuando se
indica el repositorio hermano. Los SHA-256 de código y manifiestos se
calcularon sobre archivos locales en este cierre. Los hashes de XML, PBF,
PMTiles e histórico de extracción proceden de las auditorías ya registradas
en el [informe](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier). La validación de un manifiesto
acredita su identidad y sus enlaces, con un alcance distinto del de una
ejecución sobre diálogos reales.

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-afirmaciones-y-evidencia-directa"></a>

#### Afirmaciones y evidencia directa

| Afirmación | Funciones o contrato | Prueba o límite |
|---|---|---|
| F1 y F2 se comprueban antes de construir las geometrías. La consulta usa F3 en memoria. | `load_verified_f3_inputs`, `normalize_osm_geometries`, `build_osm_spatial_index`, `OSMGeometryVerifier.from_f3_inputs` y `verify_catalog`. | `test_verifier_builds_from_f3_fixture_and_queries_without_reopening_xml` bloquea la reapertura del XML durante la consulta. |
| Las distancias son métricas sobre geometrías EPSG:25830. Se distingue el centro de la celda. | `_observer_predicate`, `_object_predicate` y `_check`. [Decisiones D022, D049, D050 y D052](../../../docs/DECISIONS.md) · [Cierre F3](../../03_catalogo/Asociaciones/PHASE3_CLOSURE.md). | Fixtures de distancia, geometría inválida, intersección, dentro/fuera, bandas y anclajes. |
| La conectividad directa exige nodo común. Los accesos a plaza cuentan calles con nombres distintos. | `_evaluate_network` y `_grade` en el verificador. Los IDs de vía proceden de las referencias F3.2. | `test_topology_requires_nodes_and_counts_distinct_named_street_ends`. El resultado no acredita acceso ni posibilidad de giro. |
| Los cardinales de cuadrícula y el rodeamiento puntual son computables bajo parámetros explícitos. | `_evaluate_additional`, `_cardinal_region`, `_between_region` y `_evaluate_surroundings`. | Fixtures de anclas puntuales, marco de cuadrícula, tags y cobertura angular. |
| Las restricciones conjuntas comparten referente y conservan testigos comprobados. | `_observer_option`, `_joint`, `distance_regions` y `assess_joint`. | Fixtures de prueba común, regiones disjuntas, correferencia, límite y datos incompletos. La fracción de área es diagnóstica. |
| La puntuación separa masa, cobertura, suma OSM y coseno CT2L. | `EvidenceWeight`, `ScoringPolicy`, `claim_signature`, `_support_strength`, `_contributions` y `score_verification`. | `synthetic_scoring_example`, pruebas de deduplicación, continuidad, empate, reserva y fallback. |
| La preparación deja fuera claims inválidos o sustituidos y mantiene la trazabilidad del literal. | `prepare_reviewed_f53`, `review_payload_sha256`, `prepare_literal_evidence`. Designa la revisión y su contexto por hash. | Fixtures de negación, incertidumbre, anclaje, corrección, alias, duplicado y bandas. La regla E0 tiene alcance limitado. |
| El adaptador compone el resultado final sin activar workers. | `RefinementResult.from_freetext_state`, `OSMRefinementAdapter.refine`, `load_cartographic_provenance` y `OSMRefinement.to_vlm_input`. | Fixtures E0–E3, reserva y rankings íntegros, claim con testigo, manifests locales y rechazo de enlaces cruzados. |
| La precisión geográfica y la integración operativa están pendientes. | [Roadmap](../../../docs/TFG_COMPLETION_ROADMAP.md) · [Protocolo](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier-protocolo-funcional-y-geográfico). | Las pruebas de existencia de testigos, orden y contratos son validación funcional. |

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-contratos-configuraciones-y-referencias-de-desarrollo"></a>

#### Contratos, configuraciones y referencias de desarrollo

| Contrato o configuración | Referencia y alcance |
|---|---|
| F1 y F2 | [Manifest F1 y generación de catálogo](../../03_catalogo/Candidatos/README.md) · [snapshot F2](../../02_cartografia_osm/Preparacion/README.md). El catálogo fija los IDs y la geometría de celdas. |
| Identidad F3 | [f3_provenance.schema.json](../../../schemas/f3_provenance.schema.json), [f3_identity.py](../../../src/tfg_phase0/f3_identity.py), [f3_osm_object.schema.json](../../../schemas/f3_osm_object.schema.json), [f3_association.schema.json](../../../schemas/f3_association.schema.json) y [f3_relation_context.schema.json](../../../schemas/f3_relation_context.schema.json). Los IDs de bundles archivados se distinguen de la identidad D052 reconstruida por el adaptador para sus inputs efectivos. |
| F4 | [configuración F4.6](../../../config/madrid_f46_retriever.json), [manifest visual](../../../schemas/f4_visual_manifest.schema.json), [manifest de embeddings](../../../schemas/f4_embedding_manifest.schema.json) y [fuente OSM F4](../../../schemas/f4_osm_source.schema.json). Se comprueban selección, hash F1 y vínculo de embeddings al manifest visual sin abrir matrices. |
| F5.3 | [Contrato de extracciones](../../../schemas/f5_geographic_extraction_set.schema.json), [comparación](../../../schemas/f5_geographic_extraction_comparison.schema.json), [prompt y validadores](../../../src/tfg_phase0/f5_geographic_extraction.py). En modo histórico, los fragmentos en crudo de F5.3b no llevan offsets y estos se resuelven antes de validar. |
| Integración | `refinement_result/v1`, `osm_geometry_verification/v1` y `vlm_refinement_input/v1` en [osm_geometry_verifier.py](../../../src/tfg_phase0/osm_geometry_verifier.py). [Adaptador](../../../src/tfg_phase0/osm_refinement_adapter.py) para snapshot, linaje F1–F4, orden y entrega visual. `refinement_result/v1` conserva ambas descripciones, preguntas, respuestas, etapa y reserva. El ranking CT2L inicial se conserva si se suministra. |
| Política de puntuación | `AggregationPolicy` es la opción anterior de pesos firmados explícitos. `ScoringPolicy` aporta fusión por coseno, cobertura y trazabilidad. Los parámetros de `synthetic_scoring_example` son una fixture. |
| Diseño conversacional previo | [Informe técnico DialogueVPR](../../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report), [síntesis](../../06_analisis_documentacion/DIALOGUEVPR_THESIS_SYNTHESIS.md) y [catálogo](../DialogueVPR/README.md#04-integracion-ia-dialoguevpr_evidence_catalog), en el repositorio hermano. |

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-artefactos-de-datos-y-pruebas"></a>

#### Artefactos de datos y pruebas

| Artefacto o referencia | SHA-256 | Evidencia que acredita |
|---|---|---|
| `data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141/source.osm` | `f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141` | F2 Overpass, 6 de octubre, cobertura D004. Hash registrado anteriormente. |
| `provenance.json` junto a `source.osm` | `9ae085b6bf3b5a8fb08b3249abb6c8a0570a5ec5aeccc5495796b315b883704a` | Consulta, fecha, tamaño y cierre. |
| `data/raw/osm/f4_sources/madrid-geofabrik-20261014/source.osm.pbf` | `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8` | Fuente F4 regional del 14 de octubre para CT2L y PMTiles. Hash registrado anteriormente. |
| `provenance.json` junto al PBF | `dff044685808f284a69b2dc37337037d514dedcacd126d9ac7ec070e1d3b936d` | Identidad del extracto, URL de distribución, fecha y licencia. |
| `results/generated/map-assets-context-2000m/madrid-context-2000m.pmtiles` | `c170faa62cf5e664d3481f19bca0efe86dc9e1df8ea7c981479b3d81de61e2ba` | Archivo de contexto configurado en MapLibre. Hash registrado anteriormente. |
| `madrid-context-2000m.pmtiles.provenance.json` junto al PMTiles | `b9d170226d1320d010e18e74c2c18edf57005f4ec50add23537664252cbaec22` | Enlace con el PBF, perfil MVT y hash declarado del archivo. |
| `extractions.json` del lote F5.3b final | `69bb8b92eb9a21073549f435ad68696fa7d224b6e32c44ba9494169ea679ace8` | Reproducción histórica de 30 dictámenes y 30 hashes de prompt. [ID y tabla por variante](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier-auditoría-del-lote-histórico-f53b). |

Los bundles F3 archivados se encuentran bajo
`data/processed/osm/<osm_snapshot_id>/<f3_dataset_id>/`. Para 25 m el ID
es `f3-madrid-pilot-associations-sha256-902e8edcd7892c4b9f6a686a6573fb5c15bf19858ecf2ce14d09fb687e9e0ffa`
y su `provenance.json` tiene SHA-256
`528e2cee3388e6e1f889dd2ab19387ffe5b1e6c5a3e4f4ebc4f3d5c31d5a2da8`.
Para 50 m el ID es
`f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453`
y el SHA-256 de procedencia es
`d637f6ef3f2168f7cdcf52412cd04c94bd0adb199e584f65b34841a4e9fbc7ea`.
`osm_objects.jsonl` es la fuente del recuento F3. El informe conserva
los 29.777 registros de objeto, 26.546 indexables y la cobertura por tag.
El árbol de búsqueda se construye a partir de geometrías en memoria.

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-cadena-de-manifest-por-galería"></a>

##### Cadena de manifest por galería

Las rutas de carpeta visual y embeddings se obtienen de
[config/madrid_f46_retriever.json](../../../config/madrid_f46_retriever.json)
usando `galleries.madrid-25m` o `galleries.madrid-50m`. Los hashes son de
los manifiestos, selecciones o catálogo, según señala la fila.

| Galería | F1 catálogo | F4 selección | F4 manifest visual | F4 manifest de embeddings |
|---|---|---|---|---|
| 25 m | `a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11` | `e5f28809d3fb85277a4211c6871ce165aacc0a15a69e7393bbd6299672acb5f0` | `f4b1f0e61a9a1c1ff13548a5de158f7ad3ece5e8391cf0c347bab7fd598e8cef` | `88439910b7e520e3750a9bff3cdb8535d8d5327954081fba0633a04dad634066` |
| 50 m | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` | `2758a291222646cc84ec1ee1bcbfd69759a066d968129d202f457754de712389` | `a31724ab8a5f8f9beb30f81fe50a36489214f898ec25ac8ad93f839871b90996` | `836fe1b23ce3a4809114a885b2e6e89cd58918af5012c23e47cde1afd6587a35` |

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-versiones-de-código-inspeccionadas"></a>

##### Versiones de código inspeccionadas

| Archivo | SHA-256 del corte |
|---|---|
| [osm_geometry_verifier.py](../../../src/tfg_phase0/osm_geometry_verifier.py) | `ff39db7fed634acab938f097d56bcdd987f0e9a9f8ae0487c68bf75aac9523dc` |
| [osm_observer_compatibility.py](../../../src/tfg_phase0/osm_observer_compatibility.py) | `7361b242289106f7aaf9e7ec5db879d21d2be1760630effa247d5064b4f3894c` |
| [osm_candidate_scoring.py](../../../src/tfg_phase0/osm_candidate_scoring.py) | `2fda76d69510c9f06a20c006a67789ef21d7f1e654cc277f3cf2803e500e9f64` |
| [osm_f53_adapter.py](../../../src/tfg_phase0/osm_f53_adapter.py) | `4149f867877589214c01d1cf68bc90c553641983939f857c88b707898172ff1d` |
| [osm_refinement_adapter.py](../../../src/tfg_phase0/osm_refinement_adapter.py) | `ca8b09b1c87f21aef120e1d369be772df9d8c12d7f99fa23e8866bcac01b63a6` |
| [f5_geographic_extraction.py](../../../src/tfg_phase0/f5_geographic_extraction.py) | `256eb7b82cda4e1da34ded29e90d70f301fce1316550fe431569172561648738` |
| [test_osm_geometry_verifier.py](../../04_integracion_ia/Refinamiento/Verificador_OSM/tests/test_osm_geometry_verifier.py) | `345f0588605dc81c214525204236a651176130674ca23c7e2951b82c367976fd` |

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-ejecuciones-ya-documentadas"></a>

##### Ejecuciones ya documentadas

| Ejecución | Alcance y exclusiones | Resultado |
|---|---|---|
| Desarrollo inicial | `test_osm_geometry_verifier.py` más F3, OSM estructurado y FreeText v1. | 102 pruebas y 35 subpruebas aprobadas, con dos omisiones. Corte anterior, incluido solo como historial. |
| Ampliación de predicados y reranking | `test_osm_geometry_verifier.py`, `test_phase3_inputs.py`, `test_phase3_geometry.py`, `test_phase3_associations.py`, `test_phase3_relations.py`, `test_structured_osm_reranking.py` y `test_dialogue_freetext_v1.py`. | 113 pruebas y 35 subpruebas aprobadas. Dos omisiones del archivo `test_structured_osm_reranking.py`, por ausencia del artefacto y del manifest históricos v4. |
| Admisión F5.3 e integración | `test_osm_geometry_verifier.py`, `test_phase5_geographic_extraction.py` y `test_f53_extraction_diagnostics.py` bajo el filtro de abajo. | 28 aprobadas, 35 fuera de filtro. Fixtures sintéticas, XML pequeño en temporal y manifests locales. |
| Auditoría histórica | `parse_resolve_and_validate_extraction` y reconstrucción con `build_literal_evidence_prompt` sobre las salidas archivadas. | 30/30 dictámenes y 30/30 hashes de prompt reproducidos. 15 aceptados, 15 rechazados, cinco aceptados vacíos. |
| Cierre documental | Contraste de fórmulas, referencias y sintaxis estructural de los fragmentos. | Cero nuevas inferencias, cargas de modelos o ejecuciones de las suites. |

Las cifras de distintas ejecuciones se solapan. Las dos omisiones por
artefactos ausentes y los 35 casos fuera de filtro tienen causas distintas.
El filtro registrado para la última ejecución fue:

```text
f53 or literal_e0 or dialogue or f3_fixture or refinement_adapter or fallback
or evidence_span or literal_evidence or negation or egocentric or structural_and_semantic
```

<a id="04-integracion-ia-osm_geometry_verifier_evidence_catalog-uso-posterior-en-la-memoria"></a>

#### Uso posterior en la memoria

El `source.osm`, las teselas, los rasters y los embeddings tienen
procedencia propia. Para la memoria son suficientes los IDs, hashes
y referencias de este catálogo. Los datos de OSM conservan la
atribución ODbL que figura en los manifiestos. Las celdas, evidencias y
resultados de la tabla de doce candidatos son sintéticos. La futura
validación funcional comprobará diálogos nuevos, y la evaluación
geográfica se documentará en otro protocolo. [Síntesis](../../06_analisis_documentacion/OSM_GEOMETRY_VERIFIER_THESIS_SYNTHESIS.md).

## 9. Entradas y salidas

Se parte de una reserva ordenada y evidencias estructuradas. La salida incluye los identificadores reordenados, sus puntuaciones y los casos de abstención.

## 10. Integración

V02 y V06 permiten medir el efecto de OSM sin intervención visual posterior. V04 y V08 requieren guardar la salida intermedia antes del VLM.

## 11. Configuración

Conservar la revisión de la política, sus pesos y cualquier protección del primer puesto. No ajustar parámetros sobre los resultados de la cohorte oficial.

## 12. Dependencias

Las asociaciones, fuentes regionales, sistema de referencia y orden del catálogo se verifican en la [fase 3](../../03_catalogo/Asociaciones/README.md).

## 13. Dispositivo y justificación

La comprobación geométrica es de CPU. Si el extractor emplea un modelo, medir su ejecución y su liberación por separado.

## 14. Optimizaciones

Limitar el análisis a la reserva permite evitar consultas a posiciones fuera de la lista. Cualquier reutilización exige la misma evidencia y los mismos parámetros.

## 15. Problemas encontrados

La ausencia de un elemento en el mapa puede reflejar falta de cobertura. Reordenar de manera agresiva también puede empeorar un primer resultado válido.

## 16. Soluciones

Comparar políticas de abstención y protección frente a la misma salida CT2L. Conservar el número de degradaciones aunque mejore el promedio.

## 17. Experimentos

El ensayo de doce consultas compara los aciertos a 50 m en los cortes 1, 5 y 10. El caso H33 comprueba además la diferencia entre modificar la reserva y modificar la salida visible.

## 18. Resultados positivos y negativos

### Criterio de interpretación · desarrollo exterior

En las doce consultas exploratorias H26–H37 se compararon orden CT2L, evidencia visual v3, geometría estructurada v4 y políticas v5. A 50 m, CT2L dio 0/0/3 aciertos en @1/@5/@10 y v4 dio 1/2/6. La media Top-1 de v4 fue 355,34 m frente a 382,76 m de CT2L, con tres degradaciones respecto de Atlas v3. Proteger el primer puesto dejó nueve abstenciones y 0/1/3. Son resultados de exploración, sujetos a selección. En H33, 16 posiciones de la reserva cambiaron y el Top-10 se conservó. El [análisis histórico](Analisis/) y la calibración de pesos mantienen su propia procedencia.

[Implementación y reproducción](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

## 19. Limitaciones

La selección exploratoria y el análisis de varias políticas sobre los mismos casos impiden considerar esta serie una estimación independiente.

## 20. Ejecución y reproducción

Recuperar el manifiesto de la serie y cruzar los candidatos con la política aplicada. Contar mejoras, empates, empeoramientos y abstenciones por consulta antes de resumirlos.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 5 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-h26-h37-exploratory-v3-plan"></a>Exploratory-v3: evidencia visual discriminativa · `H26_H37_EXPLORATORY_V3_PLAN.md` · `4ce4aca9a07c`
- <a id="hist-h26-h37-exploratory-v4-structured-osm"></a>Exploratory-v4: reranking geográfico estructurado OSM/F3 · `H26_H37_EXPLORATORY_V4_STRUCTURED_OSM.md` · `7a71bc5ae9d1`
- <a id="hist-h26-h37-exploratory-v5-reliable-reranking"></a>Exploratory-v5: reranking fiable con evidencia OSM/F3 y visual · `H26_H37_EXPLORATORY_V5_RELIABLE_RERANKING.md` · `059173e8143d`
- <a id="hist-phase5-synthetic-osm-benchmark"></a>F5.5c: benchmark sintético OSM · `PHASE5_SYNTHETIC_OSM_BENCHMARK.md` · `d2c08fac51a9`
- <a id="hist-post-v5-complementarity-and-independent-validation"></a>Auditoría CT2L–OSM/F3 y validación independiente posterior a v5 · `POST_V5_COMPLEMENTARITY_AND_INDEPENDENT_VALIDATION.md` · `bac04c4e17c0`

</details>
