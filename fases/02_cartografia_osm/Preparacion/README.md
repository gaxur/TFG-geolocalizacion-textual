# Diseño de Fase 2: snapshot OSM reproducible

El [índice de la fase](../README.md) registra el corte activo de Centro y Retiro y el método de comprobación. La [propuesta de ampliación](PHASE_MADRID_EXPANSION_PROPOSAL.md) conserva los criterios previos. Los [tests cartográficos](tests/) comprueban la preparación sin modificar los originales.

## 1. Objetivo

Obtener una fuente geográfica que permita repetir el catálogo de Madrid incluso si OSM cambia más adelante.

### Estado

La Fase 2 está **implementada y validada** con fixtures locales y con la primera
adquisición real autorizada de la bbox D004. El snapshot raw permanece fuera de
Git y está identificado por contenido. Las decisiones canónicas son D043-D048
de [DECISIONS.md](../../../docs/DECISIONS.md).

## 2. Funcionalidad

### Alcance aprobado

- D043 fija Overpass como fuente primaria para una adquisición controlada de la
  bbox D004 y excluye su uso como dependencia query-time.
- D044 fija OSM XML como raw inmutable y prohíbe sobrescribir snapshots.
- D045 define los mínimos de integridad y provenance.
- D046 separa raw, derivados, imágenes, embeddings e índices y excluye el raw
  voluminoso de Git.
- D047 vincula catálogo y preselección al snapshot y excluye ground truth,
  imágenes, embeddings e índices de Fase 2.
- D048 fija endpoint configurable, consulta limitada, bordes, timeouts,
  reintentos, identidad content-addressed, escritura atómica y validación. La
  consulta inicial con clausura `>>` quedó sustituida antes de existir un
  snapshot real, después de intentos fallidos HTTP 429 y 504 que no demuestran
  causalidad pero sí motivaron revisar su expansión.

La bbox continúa siendo la definida en D004:

```yaml
north: 40.4200
south: 40.4120
east: -3.6990
west: -3.7090
```

## 3. Modelo, versión y procedencia

### Fuentes en la ampliación Centro–Retiro

El `source.osm` original de D004 sigue en su ubicación y coincide byte a
byte con el SHA-256 arriba indicado. Para la galería ampliada se produjeron
**dos nuevos archivos `source.osm`**, uno para Centro y otro para Retiro.
Ambos se obtuvieron localmente del mismo PBF regional de Geofabrik ya
disponible. Cada región tiene un recorte PBF intermedio y su propio XML
con cierre geométrico. El perfil activo referencia los dos XML regionales
por separado. En sus manifiestos y activos no figura un `source.osm`
combinado. La unión de las dos regiones es la del catálogo de candidatos.

Las rutas de esta tabla son relativas a
`$TFG_ROOT/`. Los tamaños
están en bytes y las huellas son SHA-256 cotejadas con el contenido local.
La fecha de adquisición o materialización se toma del expediente cuando
consta. En los PMTiles vectoriales el fichero de procedencia identifica
la versión del dato de origen y la fecha local indica la publicación del
artefacto en este checkout.

| Ruta | Procedencia y cobertura | Fecha | Formato, tamaño y SHA-256 | Uso y estado |
|---|---|---|---|---|
| `data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141/source.osm` | Overpass, bbox D004 de aproximadamente 0,75 km² | 2026-10-06 08:52:43 UTC | OSMXML · 8.420.815 · `f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141` | Snapshot original histórico y reproducible de D004 |
| `data/raw/osm/f4_sources/madrid-geofabrik-20261014/source.osm.pbf` | Geofabrik `madrid-261014.osm.pbf`, extracto regional Madrid. Datos a 2026-10-14 20:21:12 UTC | 2026-10-15 08:35:22 UTC | OSM PBF · 85.306.514 · `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8` | Fuente común activa de preparación geométrica, ráster de IA y cartografía vectorial |
| `.runtime/madrid-expansion-staging.thUqch5y/osm/centro-source.osm.pbf` | Recorte local Centro del PBF regional | 2026-11-28 | OSM PBF · 1.502.659 · `e9fa8a5161a3d98a65a4d3d72b96b0b8fc459c4ea445ad9b94eac4a8261969f6` | Semilla intermedia del XML Centro |
| `.runtime/madrid-expansion-staging.thUqch5y/osm/retiro-source.osm.pbf` | Recorte local Retiro del mismo PBF | 2026-11-28 | OSM PBF · 445.681 · `b00e1bda581be46b5815f045da82570bd8428fb2a365c38ab7c4082fb0257ace` | Semilla intermedia del XML Retiro |
| `.runtime/madrid-expansion-final.QfBK57hW/f2-geometry/osm-madrid-expansion-centro-osmxml-sha256-30e03db99f180b2144e735aa55df88fcb79be1dd00cf35afa8d9e274589277c1/source.osm` | Centro ampliado, derivado del PBF regional y de su semilla Centro. W −3,7185 S 40,4065 E −3,699 N 40,423 | 2026-11-28 | OSMXML · 24.447.063 · `30e03db99f180b2144e735aa55df88fcb79be1dd00cf35afa8d9e274589277c1` | Snapshot geométrico activo Centro |
| `.runtime/madrid-expansion-final.QfBK57hW/f2-geometry/osm-madrid-expansion-retiro-osmxml-sha256-3694cdd8c2eddd2e103fdc7a5ba80b2a744d08f19684f7cde4492c3933ab541b/source.osm` | Retiro, derivado del PBF regional y de su semilla Retiro. W −3,6906 S 40,4075 E −3,6787 N 40,4212 | 2026-11-28 | OSMXML · 7.666.960 · `3694cdd8c2eddd2e103fdc7a5ba80b2a744d08f19684f7cde4492c3933ab541b` | Snapshot geométrico activo Retiro |
| `.runtime/madrid-expansion-staging.thUqch5y/f1/combined-search-manifest.json` | Cuadrículas regionales Centro–Retiro, 1.671 IDs | 2026-11-28 | JSON · 140.213 · `09d4383363669b6bedb5ef9b01693d4b927fac63ba11ef8436abd1c84641723c` | Catálogo lógico activo |
| `.runtime/madrid-expansion-final.QfBK57hW/f3/centro/index-source.jsonl` | Normalización de F2 Centro a EPSG:25830 | 2026-11-28 | JSONL con WKB · 11.291.391 · `20cb5bf5ebb466f4bfa34015ec2f11723c811ce91f80e600939e1e2fb71d19a3` | Fuente archivada para reconstrucción y auditoría del índice regional |
| `.runtime/madrid-expansion-final.QfBK57hW/f3/retiro/index-source.jsonl` | Normalización de F2 Retiro a EPSG:25830 | 2026-11-28 | JSONL con WKB · 3.033.072 · `152ec1d96fd8e59150a13eeed583639da72a3957303f15eede97fcf4ec045c20` | Fuente archivada para reconstrucción y auditoría del índice regional |
| `data/processed/map-assets/cells-centro-retiro-50m.geojson` | Polígonos WGS84 de los mismos 1.671 IDs | 2026-11-29, publicación local | GeoJSON · 1.045.887 · `5abbd1a44fc239a16ae9f63a9f6d63fa0afa1828aee3e70a37e17822a6e8d9c4` | Celdas activas del visor |
| `data/processed/map-assets/madrid-context.pmtiles` | Geofabrik, ventana D004 + 2 km que cubre Centro y Retiro | 2026-11-26 | PMTiles MVT · 12.068.745 · `c170faa62cf5e664d3481f19bca0efe86dc9e1df8ea7c981479b3d81de61e2ba` | Base declarada en el manifiesto ampliado y alternativa del visor |
| `data/processed/map-assets/madrid-heritage.pmtiles` | Geofabrik, misma ventana, con atributos patrimoniales y de altura | 2026-11-26 | PMTiles MVT · 13.246.419 · `cf76400ecee83a12b135dd28dd97406c42e34228672b76550828ac8e8d9d9773` | Primera opción del visor cuando la procedencia y el archivo son admisibles |
| `data/processed/map-assets/madrid-vegetation.pmtiles` | Geofabrik, capa de detalle de árboles y fuentes, D004 + 2 km | 2026-11-26 | PMTiles MVT · 1.324.535 · `fa42c20fa3c1ea59f21d527e384e515805dab0a33ee63673f955bf4567914dff` | Capa de presentación 2D y 3D |
| `data/processed/map-assets/madrid.pmtiles` | Geofabrik, D004 + 250 m | 2026-11-09 | PMTiles MVT · 1.961.605 · `b267ebc4bb8de10e0ec0c7e6ba024793cb5ce0bc11dfb951cd6d9fe25541e093` | Base histórica de D004 y respaldo de cobertura más estrecha |
| `data/processed/map-assets/madrid-centro-pnoa-2023-hd.pmtiles` | Ortofoto oficial PNOA 2023 del IGN, Centro | 2026-11-29, publicación local | PMTiles ráster · 23.315.446 · `57df5b33e32a2beddd65b051fe99264338006fc65d53bad027f12de99fdf2a7c` | Capa aérea activa de Centro |
| `data/processed/map-assets/madrid-retiro-pnoa-2023-hd.pmtiles` | Ortofoto oficial PNOA 2023 del IGN, Retiro | 2026-11-29, publicación local | PMTiles ráster · 10.753.236 · `29db17b8466bd8e42a9d8010b48a19f02a5a2029d041a0243b24f4fcde4e1fc9` | Capa aérea activa de Retiro |
| `data/processed/map-assets/madrid-pnoa-2023-hd.pmtiles` | PNOA 2023, recorte aéreo del visor D004 | 2026-11-26 | PMTiles ráster · 34.652.000 · `cd2722fee225f1c2a3328d55c28adb00cc2266c3c38d97950d1fa6351a655738` | Recurso histórico y respaldo de D004 |

Cada directorio F3 regional contiene además `osm_objects.jsonl`,
`candidate_osm_associations.jsonl`, `relation_context.jsonl` y
`provenance.json`. Centro registra 85.090 geometrías indexadas y 88.216
asociaciones. Retiro registra 22.372 y 21.872. El PostGIS 16 de
`.runtime/madrid-expansion-final.QfBK57hW/carto-retiro-disk-v2/scratch/pg`
fue un clúster de trabajo de Carto de 3.625.429.225 B según el inventario
previo a la limpieza. El expediente lo identifica como intermedio
regenerable y no publica un SHA-256 para el directorio. La aplicación
consume PNG y embeddings ya materializados.
[Provenance del PBF](../../../data/raw/osm/f4_sources/madrid-geofabrik-20261014/provenance.json) ·
Perfil sellado (evidencia local) ·
[Inventario Carto](../../../docs/TFG_COMPLETION_ROADMAP.md#fase-oficial-2--retirada-de-temporales-carto).

La ampliación recuperó del PBF regional los nodos de vías y las
membresías geométricas locales. En Retiro se cerraron todas las referencias
geométricas requeridas. En Centro quedaron 644 referencias de tres
límites administrativos de ámbito autonómico o nacional. Esos límites
quedaron fuera de los multipolígonos operativos. Las referencias
contextuales externas siguen en la procedencia. La materialización
identifica objetos por tipo e ID, preserva orden y roles de miembros y
audita por separado los anillos admitidos. Los recortes conservan su
linaje regional aunque el cierre de vías o relaciones traiga miembros
de fuera de la bbox. [Materialización](scripts/close_expansion_osm_references.py) ·
Auditoría de multipolígonos (evidencia local).

La cadena de recuperación usa **PBF Geofabrik → importación local
PostGIS/osm2pgsql → Mapnik 3.1.0 con OSM Carto v5.9.0 → PNG por celda
→ encoder visual CT2L → embeddings**. La de verificación usa **PBF
→ XML por región → geometría F3 y STRtree**. La del visor usa **PBF
→ teselas MVT en PMTiles**, más **GeoJSON F1** y ortofoto PNOA independiente.
Los productos OSM ampliados comparten fecha de datos y SHA-256 del PBF.
La cobertura del PMTiles de contexto abarca las dos bbox. El recorte,
el esquema de capas y las etiquetas que renderiza Carto difieren del
inventario geométrico. D004 combina su antiguo Overpass con fuentes de
presentación Geofabrik de otra fecha. La fotografía de calle tiene fecha,
pose y cobertura propias.
[Preparación y consumidores de Fase 3](../../03_catalogo/Asociaciones/README.md#consumidores-de-centro-y-retiro) ·
[Render de ampliación](../../../scripts/run_expansion_carto_worker.sh) ·
[Mapa, ortofoto y 3D](../../04_integracion_ia/Frontend/MVP_CARTOGRAFIA_PATRIMONIO.md).

## 4. Características técnicas

La resolución de los nodos de una vía y la de los miembros de una relación se contabilizan por separado. Mantener el XML original permite distinguir ausencias en origen de pérdidas durante el procesado.

## 5. Arquitectura

### Flujo implementado

```text
configuración de adquisición versionada
  → consulta Overpass exacta para D004
  → respuesta OSM XML temporal
  → validación estructural y conteos
  → escritura atómica del raw inmutable
  → SHA-256 y tamaño
  → provenance
  → osm_snapshot_id
```

Las fases posteriores consumirán el raw local o derivados explícitos. No se
consultará Overpass durante cada petición de usuario.

## 6. Fundamentos

Un objeto que atraviesa la delimitación puede depender de vértices exteriores. Preservar esas referencias permite reconstruir la geometría antes de decidir si corresponde a una celda.

## 7. Algoritmos y fórmulas

Para el piloto se calcula el total de nodos como suma de los seleccionados en el rectángulo y los añadidos para completar vías. Contrastar el total con los identificadores únicos del XML.

## 8. Implementación del TFG

### Almacenamiento

La organización conceptual fijada por D044-D048 es:

```text
data/raw/osm/snapshots/<osm_snapshot_id>/
  source.osm
  provenance.json

data/processed/osm/<osm_snapshot_id>/
  ... derivados posteriores ...
```

El raw y su provenance local no se incorporan a Git. Ningún derivado
sobrescribirá el raw.

## 9. Entradas y salidas

### Contenido raw

La adquisición preserva nodes y ways locales, completa todos los nodes de esos
ways y conserva como contexto las relations que los referencian directamente.
No expande todos los members de relations ni subrelations; las referencias
ausentes son válidas y se contabilizan por tipo. No aplica un vocabulario
semántico ni filtra categorías por su utilidad prevista.

Los `nd ref` de ways siguen siendo obligatoriamente resolubles. Para relations,
los members conservan tipo, referencia y role; los objetos presentes se cuentan
como resueltos y los ausentes como `unresolved_relation_members` separados por
`node`, `way` y `relation`.

La provenance separa los conteos seleccionados como `node_bbox`,
`way_bbox_intersection` y `relation_context`, además de los nodes exteriores
añadidos para completar ways. El SHA-256 de la consulta corregida es
`11b8fe8f8b781c2fbceb1e24def956321ff141ffe1e5b09ffa14d0ff4df36145`.

## 10. Integración

El [catálogo de asociaciones](../../03_catalogo/Asociaciones/README.md) recibe la versión de la región y el origen del recorte. El identificador de un XML de Centro no es intercambiable con el de Retiro.

## 11. Configuración

### Operación fijada

D048 es la referencia canónica para la consulta Overpass QL exacta, selección
`local`, completitud de ways, contexto parcial de relations, endpoint
configurable, timeouts, reintentos, formato de
`osm_snapshot_id`, publicación atómica y validaciones. Este documento no duplica
esos parámetros.

Antes de cualquier adquisición futura se deberá volver a comprobar la política
y disponibilidad vigentes del endpoint y obtener autorización de ejecución. La
publicación de provenance o derivados seguirá requiriendo la revisión ODbL de
D045-D046. El éxito de esta adquisición no autoriza nuevas llamadas de red.

## 12. Dependencias

Para reabrir el piloto basta la copia identificada por su huella. Para reconstruir la ampliación se necesita el PBF regional de partida y las herramientas de recorte indicadas en la materialización.

### Licencia

Los datos OSM están bajo ODbL 1.0. Cualquier memoria o publicación deberá incluir
una atribución equivalente a:

> © OpenStreetMap contributors. Datos disponibles bajo la Open Database License
> (ODbL). https://www.openstreetmap.org/copyright

La publicación de raw o bases derivadas requerirá revisar las obligaciones del
artefacto concreto conforme a
[LICENSES_AND_PERMISSIONS.md](../../../docs/LICENSES_AND_PERMISSIONS.md).

## 13. Dispositivo y justificación

La extracción y verificación se ejecutan en CPU. El volumen del PBF y los ficheros intermedios condicionan espacio y tiempo de lectura.

## 14. Optimizaciones

Resolver un identificador local comprobado permite evitar una segunda solicitud HTTP y conserva la fecha de captura.

## 15. Problemas encontrados

La inclusión de relaciones aporta contexto parcial. Contabilizar miembros sin resolver evita atribuir al recorte una cobertura topológica completa.

## 16. Soluciones

### Provenance mínima

D045 exige registrar fuente, endpoint, UTC de adquisición, bbox, consulta,
formato, tamaño, SHA-256, versión del mecanismo, conteos, licencia, atribución y
resultado de la adquisición. La provenance no contendrá credenciales ni
convertirá una URL pública en autorización de redistribución.

## 17. Experimentos

### Snapshot real de D004

La primera adquisición válida con la consulta limitada de D048 terminó en un
único intento HTTP 200:

| Campo | Valor observado |
|---|---|
| `osm_snapshot_id` | `osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141` |
| Raw SHA-256 | `f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141` |
| Tamaño raw | 8.420.815 bytes |
| Adquisición UTC | `2026-10-06T08:52:43.930134Z` |
| Endpoint | `https://overpass-api.de/api/interpreter` |
| Backend observado en el preflight | `gall.openstreetmap.de` |
| Query SHA-256 | `11b8fe8f8b781c2fbceb1e24def956321ff141ffe1e5b09ffa14d0ff4df36145` |
| Intentos / HTTP final | 1 / 200 |

Conteos registrados:

| Grupo | Conteos |
|---|---|
| Objetos | 25.537 nodes; 4.240 ways; 498 relations |
| Selección | 23.019 `node_bbox`; 4.240 `way_bbox_intersection`; 498 `relation_context` |
| Cierre de ways | 2.518 `added_way_nodes` |
| Members resueltos | 380 node; 1.594 way; 2 relation |
| Members no resueltos | 3.285 node; 10.167 way; 40 relation |

Los 25.537 nodes son exactamente los 23.019 seleccionados por bbox más los
2.518 añadidos para completar ways. Todos los `nd ref` de ways están resueltos.
Los `unresolved_relation_members` no indican corrupción: son referencias
esperables porque las 498 relations se conservan como contexto y
`closure.relations = not_expanded`. No se afirma que esas relations estén
completas.

La validación confirmó XML y provenance válidas, conteos coincidentes,
`sha256.txt` correcto, correspondencia entre `osm_snapshot_id` y SHA-256 raw,
publicación atómica y ausencia de temporales o locks residuales. Un acceso
posterior por `--snapshot-id`, sin habilitar red, produjo cache hit y conservó
idénticos los hashes de `source.osm`, `provenance.json` y `sha256.txt`.

## 18. Resultados positivos y negativos

El cierre de vías resolvió todas sus referencias. Quedaron miembros de relaciones sin resolver. El acceso posterior a la caché conservó los tres archivos de la captura.

## 19. Limitaciones

### Fuera de alcance

Fase 2 no incluye:

- procesamiento geométrico de Fase 3;
- renderizado, tiles o imágenes OSM;
- CrossText2Loc o embeddings;
- índice geoespacial o preselección;
- LLM, GOTPR, VLM o diálogo;
- ground truth o datos de evaluación.

D007 permanece pendiente y no se modifica.

## 20. Ejecución y reproducción

### Recursos del mapa interactivo

Estos programas preparan capas para el frontal. El recorte de OSM que consumen los modelos mantiene el procedimiento de la sección siguiente. Desde la raíz se puede consultar la ayuda de cada programa sin generar activos.

```bash
python3 -m fases.02_cartografia_osm.Preparacion.scripts.build_madrid_map_assets --help
python3 -m fases.02_cartografia_osm.Preparacion.scripts.build_madrid_pmtiles --help
python3 -m fases.02_cartografia_osm.Preparacion.scripts.build_madrid_patrimonio --help
python3 -m fases.02_cartografia_osm.Preparacion.scripts.build_madrid_vegetacion --help
python3 -m fases.02_cartografia_osm.Preparacion.scripts.prepare_madrid_pnoa --help
python3 -m fases.02_cartografia_osm.Preparacion.scripts.prepare_madrid_pnoa_hd --help
```

Patrimonio y vegetación admiten `--generator-root .` para elegir el código del árbol actual. Para reproducir las capas anteriores hay que conservar la revisión del generador original, ubicado por defecto en el árbol hermano con sufijo `-maplibre-pgx`. La generación de teselas requiere `mercantile` y `pmtiles`.

Los programas de ortofoto pueden descargar imágenes del IGN al ejecutarse sin `--help`. Antes de usarlos hay que revisar tamaño, destino y [condiciones de uso](../../../docs/LICENSES_AND_PERMISSIONS.md). El [frontal](../../04_integracion_ia/Frontend/MVP_CARTOGRAFIA_PATRIMONIO.md) documenta las capas, su procedencia y el resultado en el navegador.

### Materialización

- `config/madrid.yaml` contiene los parámetros operativos fijados por D048.
- `schemas/osm_snapshot.schema.json` define la provenance versionada.
- `src/tfg_phase0/osm_snapshot.py` genera la consulta, valida OSM XML, aplica la
  política de reintentos, construye la provenance y publica snapshots
  inmutables.
- [Adquisición de snapshots](scripts/acquire_osm_snapshot.py) validó una
  adquisición real autorizada y un cache hit exclusivamente local.
- `fases/02_cartografia_osm/Preparacion/tests/fixtures/osm/valid.osm` y `fases/02_cartografia_osm/Preparacion/tests/test_phase2_osm_snapshot.py` validan el
  flujo sin Internet mediante transporte inyectado.

Los tests no invocan el transporte real. Cualquier nueva adquisición continúa
requiriendo una autorización separada.

## 21. Evidencias

Conservar por zona el XML, la procedencia y el índice de huellas fuera de Git. Las [pruebas locales](tests/) permiten contrastar el lector sin repetir la adquisición.
