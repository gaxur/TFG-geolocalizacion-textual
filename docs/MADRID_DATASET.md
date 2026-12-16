# Catálogo y evaluación de Madrid

Este documento define la organización de los datos de Madrid. La infraestructura
determinista del catálogo geométrico está implementada en Fase 1 y se documenta
en [PHASE1_GEOGRAPHIC_CATALOG.md](../fases/03_catalogo/Candidatos/README.md). La Fase 2 ha
adquirido y validado el primer snapshot OSM raw de D004, identificado como
`osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141`;
se documenta en [PHASE2_OSM_SNAPSHOT.md](../fases/02_cartografia_osm/Preparacion/README.md) y permanece
fuera de Git. F3 ha materializado el catálogo geométrico asociado. F4 ha
generado primero una fixture de nueve imágenes y después la galería completa de
253 candidatos F1 de 50 m y la galería de 1.115 candidatos F1 de 25 m, ambas con
sus embeddings. También ha ejecutado una comparación técnica de retrieval
exhaustivo, documentada en
[PHASE4_VISUAL_CONTRACTS.md](../fases/03_catalogo/Renderizado/README.md). La evaluación formal
de Madrid sigue pendiente. El piloto utiliza la bounding box fijada en D004; la
extensión definitiva de Madrid continúa pendiente.

F4.3 incorpora el contrato y evaluador reproducible descritos en
[PHASE4_EVALUATION.md](../fases/05_experimentos/CT2L/README.md#hist-phase4-evaluation). El borrador actual registra tres
sondas técnicas de desarrollo y cero referencias geográficas validadas; no es un
dataset de evaluación empírica.

Las variantes lingüísticas controladas de F4.5 se documentan en
[PHASE4_LINGUISTIC_ROBUSTNESS.md](../fases/05_experimentos/Qwen/README.md#hist-phase4-linguistic-robustness). Permanecen
separadas del futuro dataset humano de evaluación.

## 1. Separación de recursos

### Catálogo offline de referencia

El catálogo contiene localizaciones candidatas sobre las que se ejecuta la
búsqueda. Cada entrada debe conservar, como mínimo:

```text
candidate_id
latitude
longitude
```

También conservará la procedencia, la versión/fecha de OSM, la región, las
transformaciones y las representaciones disponibles.

Para CrossText2Loc, una entrada puede asociar:

- imagen OSM y referencia a su embedding visual;
- imagen satelital y referencia a su embedding, únicamente si se incorpora y
  se confirma su fuente y licencia.

Para GOTPR, una entrada puede asociar un OSM Scene Graph y su representación o
índice. La creación de OSM Scene Graphs de Madrid compatibles con el checkpoint
publicado sigue **PENDIENTE DE VALIDAR**; el repositorio oficial no proporciona
todo ese conversor.

Como extensión futura, una entrada podría asociar una o varias imágenes de
calle, satélite o *drone* y embeddings GeoBridge por modalidad. GeoBridge
original no consume la imagen OSM del catálogo. Estos campos no se añaden al
manifest actual: primero deben resolverse D038 (permisos) y D039 (modalidad,
footprint, orientación y transferencia a Madrid).

### Dataset de evaluación

El dataset de evaluación es independiente del catálogo como artefacto lógico.
Contiene descripciones, posición real y metadatos de procedencia. La posición
real solo se utiliza después de la inferencia para calcular métricas.

Una descripción de evaluación no se usa para entrenar ni ajustar los pesos.
Puede corresponder a una localización que también exista en el catálogo: eso es
necesario para medir recuperación. Lo que no puede ocurrir es que el
`ground_truth` se use para preseleccionar candidatos.

## 2. Flujo offline

```text
OSM/Overpass
    ↓
datos vectoriales raw y metadatos
    ↓
normalización y candidatos
    ├── renderizado de teselas → imágenes OSM → embeddings CrossText2Loc
    ├── OSM Scene Graphs → representaciones GOTPR (si se valida el formato)
    └╌ imágenes visuales autorizadas → embeddings GeoBridge (extensión)
```

Overpass devuelve datos OSM, geometrías y etiquetas; no devuelve imágenes
cartográficas ni scene graphs GOTPR. Las imágenes OSM se obtienen mediante un
servicio de teselas/renderizado compatible con el modelo. El script oficial de
CVG-Text usa `contextily` y `tile.openstreetmap.org`, pero contiene una
discrepancia: calcula `img_crop` y guarda `img`. La corrección y la validación
del tamaño/área deben vivir en un wrapper propio.

Los datos raw, procesados, imágenes, embeddings, grafos e índices se mantienen
separados y no se incorporan al repositorio Git.

El recorrido específico desde Madrid hasta la representación visual y su uso
en recuperación se resume así:

```mermaid
flowchart TD
    M[Madrid]
    G[Cuadrícula de celdas]
    O[Mapa OSM]
    C[Celda candidata]
    T[Teselas OSM]
    I[Imagen OSM del candidato]
    E[Encoder CrossText2Loc]
    V[Embedding visual]
    R[Recuperación Top-K]
    S[candidate_id + coordenadas]

    M --> G
    M --> O
    G --> C
    O --> T
    C --> I
    T --> I
    I --> E
    E --> V
    V --> R
    R --> S
```

### Qué generan F1 y F2

F1 y F2 producen recursos distintos e independientes. F1 define **dónde puede
buscar el sistema** mediante una cuadrícula de candidatos; F2 congela **qué
información vectorial de OSM estaba disponible** para la región. Ninguna de las
dos fases crea todavía la asociación entre candidatos y objetos OSM.

#### F1: catálogo geométrico de candidatos

F1 genera un manifest JSON a partir de la bbox del piloto y de una granularidad
indicada explícitamente, por ejemplo 25 m o 50 m. Cada entrada representa una
celda cuadrada estable de la cuadrícula y contiene:

- un `candidate_id` inmutable;
- el centro de la celda en WGS84;
- el centro métrico en EPSG:25830;
- el polígono WGS84 de la celda;
- fila, columna, tamaño y separación de la cuadrícula;
- versión, CRS, bbox, política de borde, hashes y provenance;
- referencias futuras a imágenes, embeddings y scenes, inicialmente `null`.

El manifest se materializa mediante
[`generate_madrid_catalog.py`](../fases/03_catalogo/Candidatos/scripts/generate_madrid_catalog.py). La
configuración base no fija 25 m frente a 50 m porque D003 continúa pendiente;
cada alternativa genera un manifest diferente. Los manifests F1 v2 de 25 m y
50 m están persistidos localmente en `data/processed/catalog/`; D003 mantiene
pendiente cuál se adoptará como resolución definitiva.

F1 no contiene objetos OSM, tags, imágenes, embeddings, consultas, ground truth
ni asociaciones con OSM. Su campo `osm_snapshot_id` permanece `null` y F3 no lo
modificará.

#### F2: snapshot vectorial OSM

F2 genera un directorio de snapshot local e inmutable:

```text
data/raw/osm/snapshots/<osm_snapshot_id>/
  source.osm
  provenance.json
  sha256.txt
```

`source.osm` es la respuesta OSM XML raw. Contiene nodes seleccionados por bbox,
ways que intersectan la bbox, todos los nodes necesarios para completar esos
ways y relations que referencian directamente objetos locales. El snapshot
actual contiene 25.537 nodes, 4.240 ways y 498 relations.

`provenance.json` registra la identidad del snapshot, bbox, consulta, endpoint,
fecha de adquisición, formato, tamaño, SHA-256, licencia, atribución, conteos,
selección y política de clausura. `sha256.txt` permite comprobar la integridad de
`source.osm`.

Los ways están completos respecto a sus `nd ref`. Las relations son solo
contexto parcial y no se expanden: `closure.relations = not_expanded`. F2 no
genera geometrías normalizadas, asociaciones con `candidate_id`, índices,
imágenes, embeddings, scene graphs ni datos de evaluación.

El snapshot actual contiene 25.537 nodes, 4.240 ways y 498 relations. Los
25.537 nodes se descomponen en 23.019 seleccionados por bbox y 2.518 añadidos
para completar ways. Las relations son contexto directo no expandido; sus
members ausentes se contabilizan y no implican corrupción del raw.

### Asociación geométrica materializada por Fase 3

El contrato global está fijado en D050 y se desarrolla en
[PHASE3_GEOMETRIC_ASSOCIATIONS.md](../fases/03_catalogo/Asociaciones/README.md). F3 está
cerrada conforme a [PHASE3_CLOSURE.md](../fases/03_catalogo/Asociaciones/PHASE3_CLOSURE.md).

F3 debe:

1. Recibir un manifest F1 ya materializado.
2. Recibir un snapshot F2 local ya adquirido.
3. Validar schemas, identidades, hashes y compatibilidad de los inputs.
4. Leer nodes, ways y relations desde `source.osm`.
5. Reconstruir geometrías completas de nodes y ways.
6. Aplicar D049 a cada way.
7. Proyectar las coordenadas OSM a EPSG:25830 mediante la transformación de F1.
8. Construir un índice espacial temporal.
9. Asociar muchos-a-muchos los objetos geométricos elegibles y las celdas F1 mediante intersección.
10. Calcular predicados topológicos neutrales.
11. Calcular la distancia desde el centro F1 hasta la geometría OSM completa.
12. Propagar contexto parcial de relations desde members presentes asociados.
13. Escribir un dataset derivado canónico.
14. Registrar provenance, conteos, versiones e integridad.
15. Publicar el dataset de forma atómica e inmutable.

El siguiente diagrama describe la arquitectura implementada para vincular de
forma reproducible el manifest geométrico de Fase 1 con la evidencia del
snapshot OSM local de Fase 2. F3 no consulta
Overpass, no modifica el manifest F1 y registra el vínculo entre ambos inputs
en su propia provenance:

```mermaid
flowchart TD
    F1[Manifest F1<br/>candidate_id y celdas]
    F2[Snapshot F2<br/>OSM XML + provenance]

    V1[Validar manifest e identidad]
    V2[Validar snapshot, hash y closure]
    P[Parsear objetos OSM]
    C[Proyectar WGS84 a EPSG:25830]
    G[Construir geometrías<br/>Point / LineString / Polygon]
    A[Clasificar ways con D049<br/>closed way no implica Polygon]
    I[Índice espacial STRtree]
    X[Intersección exacta<br/>muchos a muchos]
    R[Propagar contexto de relations<br/>solo members presentes]
    O1[osm_objects.jsonl]
    O2[candidate_osm_associations.jsonl]
    O3[relation_context.jsonl]
    PR[provenance.json + hashes]

    F1 --> V1
    F2 --> V2
    V2 --> P
    P --> C
    C --> G
    P --> A
    A --> G
    G --> I
    V1 --> X
    I --> X
    X --> O2
    P --> O1
    X --> R
    P --> R
    R --> O3
    V1 --> PR
    V2 --> PR
    O1 --> PR
    O2 --> PR
    O3 --> PR
```

D049 fija `way_is_area-v1` y la copia versionada de
`osm-polygon-features` utilizada para distinguir áreas, líneas y closed ways
ambiguos. Los `unknown_closed_way` y las áreas inválidas no producen
asociaciones geométricas base. Las relations incompletas de F2 no reciben
geometría propia ni transmiten automáticamente sus tags o semántica a los
member ways.

Bundles F3 reales:

- 50 m: `f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453`;
- 25 m: `f3-madrid-pilot-associations-sha256-902e8edcd7892c4b9f6a686a6573fb5c15bf19858ecf2ce14d09fb687e9e0ffa`.

Son bundles geométricos: no contienen imágenes OSM, embeddings ni un índice de
recuperación CrossText2Loc. Véase el
[acta de cierre de F3](../fases/03_catalogo/Asociaciones/PHASE3_CLOSURE.md).

## 3. Flujo online

```text
descripción + zona
        ↓
LLM → consulta geográfica estructurada
        ↓
OSM/Overpass + consulta estructurada
        ↓
candidate_id preseleccionados
        ├── CrossText2Loc: texto → embedding → representaciones visuales
        ├── GOTPR: texto → Text Scene Graph → OSM Scene Graphs
        └╌ GeoBridge: texto → embedding → imágenes de calle/satélite/drone
        ↓
Top-N
```

La preselección no utiliza las imágenes OSM, las imágenes satelitales ni sus
embeddings. Tampoco elimina físicamente representaciones del catálogo: solo
limita las entradas participantes en esa consulta.

Se conservará un modo de evaluación sin preselección y se medirá la cobertura
del filtro antes de medir Recall@K del recuperador.

## 4. Estado de viabilidad

| Pipeline | Estado | Evidencia | Falta |
| --- | --- | --- | --- |
| Madrid → candidatos → imágenes OSM → embeddings CrossText2Loc → retrieval | VIABLE CON ADAPTACIÓN | `dataset.py`, `model_loader.py`, `evaluate.py` y `download_osm_street.py` del commit auditado de CVG-Text | Fijar checkpoint, validar renderizado y crear índice/manifiesto propios |
| Madrid → candidatos → OSM Scene Graphs → GOTPR → retrieval | EXPERIMENTAL | `scene_graph.py`, `models.py`, `scene_graph_candidates_extraction.py` y `eval_utils.py` de GOTPR | Constructor OSM→scene graph, reglas espaciales, embeddings y compatibilidad del checkpoint |
| Madrid → Street View → VLM | BLOQUEADO/PENDIENTE | APIs y términos oficiales de Google Maps Platform | Confirmar legalmente descarga/procesamiento/caché/uso con VLM |
| Madrid → imágenes satelitales Google → embeddings | BLOQUEADO/PENDIENTE | Términos de Google Maps Platform | Fuente alternativa o permiso específico; no usar como supuesto del MVP |
| Madrid → imágenes autorizadas → embeddings GeoBridge → retrieval/reranking | EXTENSIÓN CONDICIONADA | Encoders y scoring del commit auditado de GeoBridge | D038, carga reproducible del checkpoint y experimento zero-shot D039 |

## 5. Criterio de publicación

El repositorio puede contener código propio, manifiestos sin contenido
restringido, consultas, identificadores, hashes, métricas y documentación. No
deben publicarse claves, checkpoints, imágenes de Google, datasets de terceros
ni índices derivados cuya licencia no permita redistribución.

## Índices espaciales y vectoriales


### Estado y alcance

Este documento describe dos índices para etapas distintas del proyecto:

| Índice | Datos que organiza | Uso previsto | Estado en el TFG |
|---|---|---|---|
| STRtree de Shapely | Geometrías OSM | Acelerar las asociaciones geométricas entre objetos OSM y celdas en F3 | Implementado y validado en F3 conforme a D050 |
| HNSW | Embeddings vectoriales | Posible aceleración aproximada del ranking texto–imagen de CrossText2Loc | Alternativa experimental; no seleccionada ni implementada |

No son intercambiables: STRtree genera pares espaciales candidatos para comprobar
predicados geométricos; HNSW busca vectores próximos. Ninguno reemplaza al otro,
la generación geográfica de candidatos ni la evaluación. La preparación de estos
índices no modifica los pesos congelados de CrossText2Loc.

### STRtree para las asociaciones geométricas de F3

D050 ya fija STRtree como índice espacial temporal de F3. Su propósito es
reducir las comparaciones geométricas: el árbol devuelve las geometrías OSM cuyos
sobres espaciales pueden intersectar una celda; después se comprueba la
intersección exacta con GEOS. El índice no define el resultado canónico: las
asociaciones siguen las reglas geométricas de D050 y se ordenan por identidad
OSM antes de escribirse.

Un patrón de implementación con Shapely 2.x sería:

```python
from shapely import STRtree

# Mantener una correspondencia estable entre cada posición y su objeto OSM.
type_order = {"node": 0, "way": 1}
osm_rows = sorted(osm_rows, key=lambda row: (type_order[row.osm_type], int(row.osm_id)))
osm_geometries = [row.geometry for row in osm_rows]
tree = STRtree(osm_geometries)

for cell in sorted(cells, key=lambda item: item.candidate_id):
    # query devuelve posiciones cuyos sobres envolventes intersectan la celda.
    # Se ordenan antes de ejecutar los predicados exactos.
    positions = sorted(set(int(i) for i in tree.query(cell.geometry)))
    for position in positions:
        osm = osm_rows[position]
        if osm.geometry.intersects(cell.geometry):
            write_association(osm, cell, exact_predicates=True)
```

Es un esquema orientativo que debe adaptarse a los contratos F1/F2 y a D049/D050;
no es código implementado. La producción real deberá además calcular y
serializar los predicados y distancias definidos por D050, propagar el contexto
permitido de relations, validar los outputs y registrar la versión/hash de
Shapely y GEOS. Se fijarán ambas versiones tras el preflight para Python 3.12 y
Linux `aarch64`. No se persistirá el orden interno devuelto por STRtree.

### HNSW como alternativa para la recuperación CrossText2Loc

HNSW podría estudiarse si la comparación exacta de una consulta contra una
galería grande de embeddings visuales se vuelve demasiado lenta. Para vectores
normalizados, el producto escalar equivale a la similitud coseno; un índice HNSW
configurado para producto interno puede aproximar la búsqueda de los vectores de
imagen más similares al embedding de texto. Una implementación local posible es
`hnswlib`; Milvus es otra opción de servicio, pero no se selecciona ninguna en
este documento.

La ruta de referencia seguirá siendo la comparación exhaustiva:

```python
scores = image_embeddings @ text_embedding
topk_positions = scores.argsort()[::-1][:k]
```

Una integración exploratoria con `hnswlib` podría seguir este patrón. Si la
preselección no retiene candidatos, la consulta devuelve una lista vacía y no
invoca el índice.

```python
import hnswlib
import numpy as np

vectors = np.asarray(image_embeddings, dtype=np.float32)
query = np.asarray(text_embedding, dtype=np.float32).reshape(1, -1)

index = hnswlib.Index(space="ip", dim=vectors.shape[1])
index.init_index(max_elements=num_candidates, M=M, ef_construction=ef_construction)
index.add_items(vectors, ids=internal_labels)
index.set_ef(ef_search)

# allowed_labels contiene solo las etiquetas que corresponden a los
# candidate_id admitidos por la preselección geográfica de esta consulta.
labels, distances = index.knn_query(
    query,
    k=min(k, len(allowed_labels)),
    filter=lambda label: int(label) in allowed_labels,
)
similarities = 1.0 - distances[0]  # distancia que devuelve hnswlib en espacio ip
```

El fragmento es ilustrativo, no una configuración aprobada: `M`,
`ef_construction` y `ef_search` deben determinarse mediante mediciones, y el
filtrado por etiquetas depende del backend elegido. Cada etiqueta interna debe
mapearse de forma versionada a un `candidate_id`; también se conservarán el hash
del checkpoint, el preprocesamiento, la dimensión, la métrica, la versión del
índice y sus parámetros.

La restricción geográfica debe aplicarse dentro de la búsqueda aproximada cuando
el backend lo permita. Recuperar primero un Top-K global y filtrar después por
`candidate_id` puede dejar menos de K candidatos válidos y perder buenos
resultados. Si no hay un filtro eficiente para la galería permitida, se usará la
comparación exacta sobre ese subconjunto. Para un catálogo pequeño, esta última
opción es preferible hasta que las mediciones justifiquen el índice.

### Criterios para evaluar HNSW antes de adoptarlo

HNSW permanece como hipótesis de optimización, no como decisión del TFG. Antes
de incorporarlo se deberá:

1. Medir latencia y memoria de la comparación exacta sobre una galería y carga
   representativas.
2. Comparar HNSW con esa misma galería, consultas, checkpoint y preselección.
3. Medir `Recall@K` del índice aproximado frente al ranking exacto, además del
   resultado geográfico de extremo a extremo.
4. Medir el efecto del filtro por `candidate_id`, la latencia de construcción y
   actualización, y el tamaño del artefacto.
5. Registrar versiones, parámetros, hashes y resultados en
   [`EXPERIMENTS.md`](EXPERIMENTS.md).

La coordenada real de una consulta no participará en la construcción de la
galería ni en la preselección. Si las mediciones no muestran una ventaja útil,
se conservará el ranking exhaustivo. El índice, en caso de estudiarse, se
aplicaría solo a embeddings visuales de CrossText2Loc; la extracción vectorial
de GOTPR opera sobre embeddings de grafos y es un componente separado.

### Referencias del proyecto

- [Decisión D050 y contrato F3](../fases/03_catalogo/Asociaciones/README.md): asociaciones
  geométricas y uso del índice espacial temporal.
- [Dataset de Madrid](MADRID_DATASET.md): flujo F1–F3 y preselección online.
- [Requisitos de modelos y datos](DATASET_MODEL_REQUIREMENTS.md): interfaces y
  estado auditado de CrossText2Loc y GOTPR.
