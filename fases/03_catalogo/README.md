# Fase 3 · Catálogo de candidatos geográficos y visuales

## Galería activa de Centro y Retiro

**Comprobación tras instalar Atlas.** El 16 de diciembre se cotejaron 2.078 archivos del árbol de ejecución instalado y se cargó la galería desde ese intérprete con el perfil y datos de desarrollo. Orden, celdas, 1.671 filas y 768 componentes FP32 (evidencia local) coincidieron. Se preservan las fuentes históricas aún referenciadas por la custodia. Falta observar la misma vista de solo lectura al despachar una operación real del sistema.

**Montaje de la sesión protegida.** El cotejo del supervisor (evidencia local) identifica los 29 enlaces de solo lectura del catálogo. Las 21 rutas cambiadas y las cuatro que conservan el origen coinciden con el perfil `e8a4f2cf…`. Se verificaron 1.671 celdas, orden, procedencia de las regiones y la matriz conjunta FP32 de 1.671 × 768. Los [perfiles de preparación archivados](../06_analisis_documentacion/Reproducibilidad/README.md#consolidación-del-16-de-diciembre) quedan fuera de ese montaje. Antes de retirar un origen hay que verificar la lectura en el trabajador CT2L, el servicio ordinario y la reversión.

[Índice de fase 3](madrid-20261014.json) · [Insumos de fase 2](../02_cartografia_osm/madrid-20261014.json) · [Comprobación de integridad](verificar_activos_madrid.py).

El índice fija las dos cuadrículas de 50 m, ocho derivados de asociación e índice, selectores, manifiestos de imagen, filas y matrices. Las 1.120 y 551 filas de 768 componentes FP32 conservan el orden del catálogo. Los PNG se resuelven desde sus manifiestos. Los 24 ejemplares Mapillary de preparación permiten contrastar procedencia, sin representar la selección futura de paneles.

Ejecutar desde la raíz `python3 -B fases/03_catalogo/verificar_activos_madrid.py` con los datos locales. Una discrepancia detiene el cotejo. El indicador `compared` distingue una comparación con huella de referencia de una medición de integridad inicial. La vista personal intenta Retiro Este además de los diez archivos de activación. Esta capa amplía la visualización y deja intacta la galería. [Construcción F3](Asociaciones/scripts/materialize_expansion_f3.py) · [Preparación de mapas](Candidatos/scripts/prepare_expansion_map_profile.py) · [Auditoría de paneles](Mapillary/scripts/audit_expansion_panels.py).

Los destinos del índice están materializados. El [inventario de fase 6](../06_analisis_documentacion/Reproducibilidad/README.md) detalla el cotejo mediante el cargador real y la transición protegida pendiente. La aplicación continúa leyendo los orígenes.

**Entrega del 16 de diciembre.** `python3 -IB fases/03_catalogo/verificar_activos_madrid.py --montajes-ct2l` exporta un manifiesto de 29 archivos de solo lectura con rutas relativas. Incluye los 25 del perfil y cuatro ficheros auxiliares de embeddings. El [preparador de montajes](../../scripts/prepare_pgx_runtime_bindings.py) conserva el inventario histórico, valida los orígenes y acepta la raíz extraída de la entrega de Madrid para CT2L CPU. Remite la rueda de CLIP a un destino bajo esa raíz. Se comprueba su contenido sin duplicar la rueda.

En la prueba de la entrega (evidencia local) se verificaron 38 entradas estáticas. Se leyeron los 29 archivos de la galería desde `data/` con el árbol original oculto. Las celdas, el orden de los 1.671 candidatos y la matriz coinciden con el perfil anterior. El cambio de 21 rutas del perfil y la conservación de otras cuatro implican 26 cambios en los enlaces de montaje al incluir el perfil y los auxiliares. La preparación de escenas nuevas lee la geometría de fase 3. Conservar los orígenes históricos hasta cambiar, recalificar y probar la reversión de los servicios que aún los montan.

| Etapa | Entrada y resultado | Referencia |
|---|---|---|
| Cuadrícula | Configuración de Madrid, CRS y resolución; catálogo con IDs estables y reglas de borde. | [Contrato](Candidatos/README.md) · [Generador](Candidatos/scripts/generate_madrid_catalog.py) |
| Asociaciones OSM | Catálogo y snapshot; relaciones espaciales por candidato con procedencia y huellas. | [Contrato](Asociaciones/README.md) · [Política de geometrías](Asociaciones/PHASE3_WAY_GEOMETRY_POLICY.md) · [Cierre](Asociaciones/PHASE3_CLOSURE.md) |
| Galería de CrossText2Loc | Render cartográfico y manifiesto por celda; imágenes, embeddings y selección compatibles. | [Contratos visuales y reproducción](Renderizado/README.md) · [Modelo](../04_integracion_ia/CT2L/README.md) |
| Fotografías de calle | Inventario de cobertura y evidencia elegible conforme a los permisos y las exclusiones. | [Cobertura Mapillary](Mapillary/README.md) · [Verificación visual](../04_integracion_ia/Refinamiento/VLM/README.md) |

Los manifiestos indican la región, la resolución, la identidad de cada fila y
las huellas de los activos. Las galerías de evaluación se fijan antes de
recuperar candidatos. El perfil vigente y las rutas locales de datos se
documentan en las guías de integración.
[Activos y ubicación](../../data/README.md) ·
[Perfil común](../04_integracion_ia/Infraestructura/README.md) ·
[Evaluación y custodia](../05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md).

Las herramientas se ejecutan desde la raíz, por ejemplo con `python3 -m fases.03_catalogo.Candidatos.scripts.stage_madrid_expansion --help`. [Preparación de la ampliación](Candidatos/scripts/stage_madrid_expansion.py) · [Materialización](Candidatos/scripts/materialize_madrid_expansion.py) · [Entradas de la construcción](Candidatos/scripts/prepare_expansion_assets.py) · [Idoneidad fotográfica](Mapillary/scripts/audit_expansion_photo_fitness.py). La [regresión de cuadrículas](../../docs/EXPERIMENTS.md#cuadrículas-de-madrid-y-herramientas-de-catálogo) usa las resoluciones históricas del área inicial.

La [estimación de ampliación](Candidatos/scripts/audit_madrid_expansion_offline.py) trabaja con el inventario local y calcula áreas y cobertura. La [auditoría de metadatos de Mapillary](Mapillary/scripts/audit_madrid_mapillary_metadata.py) consulta páginas por cuadrante cuando se autoriza el acceso. El ensayo de traslado solo comprobó sus funciones locales y la ayuda. No adquirió fotografías.

## Datos locales sin activación

El [perfil sucesor de Madrid](perfil-madrid-20261014.json) resuelve 25 rutas en `data/processed`. Sustituye 21 rutas y conserva otras cuatro. Su SHA-256 es `e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab`. El verificador coteja este perfil también en modo local. El contraste del 15 de diciembre (evidencia local) conserva el orden y la matriz. [CT2L y OSM](../../docs/EXPERIMENTS.md#enlaces-efectivos-y-límites-del-contraste) consumieron las rutas promovidas en desarrollo. Con el árbol de origen comprueba además cada sustitución y descubre cambios ajenos a las rutas. El [ensayo de cambio y restauración](../../docs/EXPERIMENTS.md#promoción-cartográfica-aislada) pasó en una instancia aislada. El 8080 y Atlas conservan los perfiles instalados.

### Consumo en desarrollo protegido

El 16 de diciembre se comprobó el manifiesto real del pase de CPU con el perfil `e8a4f2cf…`, orden `87f283a0…` y matriz `be4ae395…`. El [expediente de recuperación](../../docs/EXPERIMENTS.md#consumo-de-madrid-y-contabilidad-de-preguntas) enlaza los archivos promovidos. Sigue excluido por el veto de telemetría.

El contenedor del 8080 lee `data/processed/map-assets` en solo lectura. Se comprobaron los primeros y últimos 127 bytes y los tamaños declarados de los diez archivos del perfil web y las dos capas de Retiro Este. La verificación de rangos no prueba por sí sola el contenido intermedio. El backend instalado conserva dependencias históricas. Mantener los orígenes mientras haya consumidores activos.

El directorio `data/processed/03_catalogo/madrid-20261014` contiene 1.697 archivos en lectura. El índice distingue `origen`, `destino` y SHA-256. Los datos comunes de `data/processed/map-assets`, el PBF de Geofabrik y su `provenance.json` conservan sus rutas. El [ensayo sin el árbol histórico](../../docs/EXPERIMENTS.md#restauración-cartográfica-y-osm-sin-el-árbol-histórico) comprueba también el uso de los datos por el refinamiento. Ejecutar `python3 -B fases/03_catalogo/verificar_activos_madrid.py --local` desde la raíz para comprobar el conjunto sin depender de `.runtime`. El mismo comando sin `--local` verifica el despliegue de origen. Consultar el [procedimiento de transición y reversión](../06_analisis_documentacion/Reproducibilidad/README.md#transición-cartográfica-y-reversión).

## Asociación espacial y adquisición fotográfica

El estudio de D004 comparó la posición de cámara, la celda de 50 m y su centro en EPSG:25830. Se consideró la intersección del sector de vista con todas las celdas competidoras. La etiqueta de cámara no tenía precisión horizontal declarada. Las orientaciones desconocidas y las vistas incompatibles se registraron por separado.

De 99 asociaciones de 41 imágenes distintas, 21 situaban la cámara dentro de la celda, 38 resultaban incompatibles bajo la orientación supuesta y 40 compatibles pero ambiguas. Se compartían 23 imágenes. Había competencia en todas las asociaciones. Para aperturas hipotéticas de 60°, 90° y 120° se obtuvieron 39, 41 y 48 intersecciones positivas en las vistas de perspectiva. Ningún ángulo equivale a una medición de cámara.

La selección v2 preparó 79 identificadores a partir de metadatos locales. La autorización histórica de 24 miniaturas no se amplía por analogía. Verificar el alcance, credenciales externas, términos y atribución antes de adquirir imágenes. Mantener el inventario de identidades y derivados separado de los testimonios. [Cobertura y política de selección](Mapillary/README.md) · [Procedencia](../../docs/LICENSES_AND_PERMISSIONS.md).
