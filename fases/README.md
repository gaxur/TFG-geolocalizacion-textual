# Las seis fases del TFG

## Finalidad oficial

1. Análisis del estado del arte y estudio de técnicas de geolocalización mediante lenguaje natural.
2. Obtención y preparación de información cartográfica de OpenStreetMap para la ciudad de Madrid.
3. Construcción de un catálogo de ubicaciones candidatas y sus representaciones geográficas y visuales.
4. Integración de modelos de inteligencia artificial para la interpretación textual y recuperación de ubicaciones, y refinamiento de candidatos.
5. Diseño y ejecución de experimentos para evaluar la precisión de recuperación y las limitaciones del sistema.
6. Análisis de resultados, documentación del desarrollo y elaboración de la memoria del Trabajo Fin de Grado.

Los números F1–F5.4 que aparecen dentro de contratos son identificadores técnicos históricos.
La fase 4 agrupa la aplicación y sus modelos. La fase 5 conserva los contrastes y la metodología.
La fase 6 interpreta los resultados y enlaza las evidencias.

El [inventario de rutas](06_analisis_documentacion/Reproducibilidad/rutas.csv) identifica la fase, el componente y la ubicación física anterior y actual de cada entrada de `src`, `tests`, `scripts`, `research`, `docs` y `config`. La [guía de reproducción](06_analisis_documentacion/Reproducibilidad/README.md) explica el alcance comprobado, el archivo de simulaciones y los movimientos todavía condicionados a la acreditación física. Los manifiestos históricos se interpretan con la versión que los produjo.

## Lectura y comprobación de las guías

Los 29 componentes tienen un README principal de 21 apartados. Los apartados 1–7 exponen objetivo, procedencia, arquitectura y método. Del 8 al 16 se localizan implementación, entradas, dependencias, recursos y decisiones técnicas. Del 17 al 21 se distinguen los ensayos, resultados, limitaciones, reproducción y evidencias. Los títulos históricos F1–F5.10 se conservan dentro del bloque correspondiente.

El [verificador](06_analisis_documentacion/Reproducibilidad/verificar_estructura.py) comprueba el orden y la presencia de contenido, las rutas físicas y los destinos directos del inventario. Ejecutarlo desde la raíz con `python3 -IB fases/06_analisis_documentacion/Reproducibilidad/verificar_estructura.py`.

## Correspondencia con las rutas físicas

| Fase | Documentación canónica | Ejecución y activos |
|---|---|---|
| [1. Estado del arte](01_estado_del_arte/README.md) | [Revisión de técnicas](01_estado_del_arte/Tecnicas/README.md) | La reproducción de CrossText2Loc distingue el protocolo de Nueva York de la recuperación exhaustiva en Madrid. [Protocolo y resultados](04_integracion_ia/CT2L/README.md#docs-crosstext2loc). |
| [2. Cartografía OpenStreetMap](02_cartografia_osm/README.md) | [Snapshot de Madrid](02_cartografia_osm/Preparacion/README.md) | [Adquisición](02_cartografia_osm/Preparacion/scripts/acquire_osm_snapshot.py) y [distribución local de datos](../data/README.md). |
| [3. Catálogo de candidatos](03_catalogo/README.md) | [Cuadrícula](03_catalogo/Candidatos/README.md), [asociaciones](03_catalogo/Asociaciones/README.md), [contratos visuales](03_catalogo/Renderizado/README.md) y [cobertura Mapillary](03_catalogo/Mapillary/README.md). | [Generación del catálogo](03_catalogo/Candidatos/scripts/generate_madrid_catalog.py). Los manifiestos de datos identifican geometría, escenas y embeddings. |
| [4. Integración de IA](04_integracion_ia/README.md) | [Perfil común y reproducción](04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion), [DialogueVPR](04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report), [Qwen textual](04_integracion_ia/Qwen/README.md#04-integracion-ia-phase5_text_transformation), [Extractor de evidencias OSM–VLM](04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md), [OSM](04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier), [VLM](04_integracion_ia/Refinamiento/VLM/README.md#04-integracion-ia-phase_vlm_visual_reranking_plan) y [contraste CPU–GB10](05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10). | [Módulos](../src/tfg_phase0), [API](../backend/atlas_api), [frontend](../frontend), [controles y scripts de servicio](../scripts) y [activación Atlas](../docs/PGX_ACTIVACION_OPERATIVA.md). |
| [5. Experimentos](05_experimentos/README.md) | [Evaluación y custodia](05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md), [métricas](06_analisis_documentacion/Metricas/README.md#05-experimentos-phase510_metric_consolidation) y [longitud de descripción](05_experimentos/Qwen/README.md#05-experimentos-description_length_experiments). | [Marco](05_experimentos/Evaluacion_factorial/prepare_factorial_sampling_frame.py), [matriz](05_experimentos/Evaluacion_factorial/prepare_factorial_matrix.py) y [ejecutor operativo](../scripts/run_factorial_runtime.py). |
| [6. Análisis y documentación](06_analisis_documentacion/README.md) | [Inventario para PR 1](06_analisis_documentacion/Reproducibilidad/README.md), [síntesis de DialogueVPR](06_analisis_documentacion/DIALOGUEVPR_THESIS_SYNTHESIS.md) y [síntesis de OSM](06_analisis_documentacion/OSM_GEOMETRY_VERIFIER_THESIS_SYNTHESIS.md). | [Informe geográfico reproducible](06_analisis_documentacion/report_three_variants_geographic_evaluation.py). |

Los contratos en [schemas](../schemas), los perfiles en [config](../config)
y las [pruebas compartidas](../tests) dan servicio a varios componentes.
Las pruebas específicas se ejecutan también desde `fases/`. Los manifiestos y
montajes aún vigentes conservan los puntos de entrada que utilizan en `scripts/`. La [hoja de ruta](../docs/TFG_COMPLETION_ROADMAP.md)
fija el estado vigente y remite a los recibos de cada validación.

La fase 5 conserva el [contraste offline de pesos OSM](05_experimentos/Verificador_OSM/calibrate_osm_archive.py)
con su [entrada histórica](../scripts/calibrate_osm_archive.py).
La fase 6 contiene la [evaluación exploratoria del techo geográfico](06_analisis_documentacion/evaluate_topn_geographic_ceiling.py)
y conserva la [entrada histórica](../scripts/evaluate_topn_geographic_ceiling.py).
El [evaluador de trayectorias DialogueVPR](05_experimentos/DialogueVPR/evaluate_dialogue_development.py)
entra por la fase 5. El [análisis geográfico posterior al sellado](06_analisis_documentacion/evaluate_three_variants_geographic_postfreeze.py)
entra por la fase 6. Sus rutas históricas resuelven al mismo archivo
que las canónicas y conservan la ayuda y los argumentos de ejecución.
[Comando DialogueVPR](../scripts/evaluate_dialogue_development.py) ·
[Comando de análisis geográfico](../scripts/evaluate_three_variants_geographic_postfreeze.py).

Las auditorías de [edificios OSM](02_cartografia_osm/Preparacion/scripts/audit_madrid_osm_buildings.py), [ampliación de Madrid](03_catalogo/Candidatos/scripts/audit_madrid_expansion_offline.py) y [metadatos de Mapillary](03_catalogo/Mapillary/scripts/audit_madrid_mapillary_metadata.py) se ejecutan desde las fases 2 y 3. La fase 3 usa las entradas por módulo desde la raíz del proyecto. Se retiraron los enlaces históricos de seis programas después de verificar los consumidores y el traslado. En la fase 2, la preparación y la auditoría de edificios usan los módulos de `Preparacion/scripts`.

## Verificación y procedencia por fase

| Fase | Entrada y comprobación reproducible | Límite de la evidencia |
|---|---|---|
| 1 | Cotejar las revisiones citadas y el protocolo publicado de CrossText2Loc con [la reproducción propia](04_integracion_ia/CT2L/README.md#docs-crosstext2loc). | La evaluación publicada usa vecinos de la coordenada conocida. La recuperación de Madrid recorre la galería. |
| 2 | Validar el manifiesto OSM, sus hashes y el CRS antes de cargar asociaciones o regenerar teselas. [Snapshot y atribución](02_cartografia_osm/Preparacion/README.md). | Los artefactos cartográficos dependen de la fecha del snapshot y de las licencias por proveedor. |
| 3 | Cotejar catálogo, embeddings congelados e inventario fotográfico por ID, número de filas y huella. [Contratos visuales](03_catalogo/Renderizado/README.md). | La disponibilidad de imágenes por candidato es una medida de cobertura. |
| 4 | Guardar propuesta textual, terminal nativo, liberación, Top-50, Top-10, las transiciones SSE y el resultado del navegador. [Perfil común y liberación](04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion). | Un cierre parcial conserva el último ranking admitido. Las ocho variantes protegidas requieren sus propios recibos en el despliegue. |
| 5 | Verificar el manifiesto factorial y sus 400 identidades antes de ejecutar, y el cierre sellado antes de abrir referencias para métricas. [Particiones y recepción](05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md). | Los expedientes y la calibración permanecen en custodia. La campaña requiere autorización específica. |
| 6 | Aplicar el parche a la base Git registrada, cotejar rutas y permisos, y ejecutar las regresiones de integración. [Inventario y revisión local](06_analisis_documentacion/Reproducibilidad/README.md). | La integración y la congelación efectiva tienen sus propios requisitos de aceptación. |

## Distribución por componentes

Las rutas activas de la tabla son el mapa actual para reproducir el
sistema. La ubicación canónica de cada componente pasa a su fase
cuando el inventario de imports, Compose, montajes, unidades, permisos,
manifiestos, checkpoints y alias permite verificar el traslado en una
copia limpia. Durante ese proceso se conserva una sola fuente por
componente y se mantienen los módulos transversales con consumidores
justificados.

| Fase | Agrupación canónica y criterio |
|---|---|
| 1. Estado del arte | Papers, investigación y análisis por método o modelo. Las referencias apuntan a sus fuentes y licencias. |
| 2. Preparación cartográfica | OpenStreetMap, procesamiento geográfico, sistemas de referencia y preparación de cartografía. Los datos se identifican por manifiesto y fecha de snapshot. |
| 3. Catálogo | Celdas, fotografías y Mapillary, embeddings, representaciones geográficas y visuales y construcción del catálogo. Separar herramientas, activos autorizados y resultados. |
| 4. Integración de IA | Qwen, CT2L, DialogueVPR, Extractor de evidencias OSM–VLM, Verificador OSM, VLM, Frontend, Backend, Infraestructura y Módulos comunes. Cada componente reúne código, configuración, adaptadores y documentación; las API de importación y despliegue se cotejan antes de moverlas. |
| 5. Evaluación experimental | Qwen, CT2L, DialogueVPR, Extractor de evidencias OSM–VLM, Verificador OSM, VLM, Rendimiento CPU–GB10, Calibraciones, Evaluación factorial y Evaluación humana. Las evidencias quedan ligadas por huella y con partición de desarrollo, calibración o evaluación definitiva. |
| 6. Análisis y documentación | Métricas, resultados globales, comparaciones por componente, conclusiones, limitaciones, documentación final y reproducción. |

| Componente de fase 4 | Puntos de entrada vigentes |
|---|---|
| Qwen | [Adaptador nativo](../scripts/pgx_native_qwen.py) · [Transformación textual](04_integracion_ia/Qwen/README.md#04-integracion-ia-phase5_text_transformation). |
| CT2L | [Adaptador nativo](../scripts/pgx_native_ct2l.py) · [Calificación](05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification). |
| DialogueVPR | [Adaptador nativo](../scripts/pgx_native_dq.py) · [Informe técnico](04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report). |
| Extractor de evidencias OSM–VLM | [Reglas CPU y selector GB10](04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md) · [Adaptador nativo](../scripts/pgx_native_f53.py). |
| Verificador OSM | [Extracción geográfica](../src/tfg_phase0/dialogue_osm_extraction.py) · [Verificación geométrica](04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier). |
| VLM | [Adaptador nativo](../scripts/pgx_native_vlm.py) · [Reranking visual](04_integracion_ia/Refinamiento/VLM/README.md#04-integracion-ia-phase_vlm_visual_reranking_plan). |
| Frontend | [Interfaz](../frontend/src/main.js) · [Sesión interactiva](../frontend/src/dialogue-session.js). |
| Backend | [API](../backend/atlas_api) · [Composición](../compose.mvp.yaml). |
| Infraestructura | [Unidades Atlas](../config/pgx_custody) · [Despliegue protegido](../docs/PGX_ACTIVACION_OPERATIVA.md). |
| Módulos comunes | [Implementación y dependencias](04_integracion_ia/Modulos_comunes/README.md) · [Contratos y modelos de datos](../src/tfg_phase0) · [Esquemas](../schemas) · [Pruebas](../tests). |

La preservación agrupa las copias privadas por fase y componente. El inventario central conserva SHA-256, origen, destino y dependencias detectadas. El almacenamiento está en el mismo disco. [Inventario central](../results/generated/preservacion-20261209/inventario-central.json) · [Resumen e inventario de metadatos](../results/generated/preservacion-20261209/resumen-central.json).

Los experimentos tienen sus entradas canónicas en los componentes de la fase 5. [Calibraciones](05_experimentos/Calibraciones/README.md) · [Evaluación factorial](05_experimentos/Evaluacion_factorial/README.md) · [Historial de DQ-Pilot](05_experimentos/DialogueVPR/README.md) · [Generadores visuales](05_experimentos/DialogueVPR/README.md) · [Calidad de vistas Mapillary](05_experimentos/VLM/README.md).
