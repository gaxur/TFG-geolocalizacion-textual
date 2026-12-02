# Verificador geométrico OSM del TFG

**Corte documental del 26 de noviembre de 2026.** Desarrollo algorítmico
independiente cerrado provisionalmente. Los predicados, la admisión de
evidencias, la compatibilidad conjunta y el reranking se han comprobado
offline. El piloto sobre diálogos nuevos, la calibración y la integración
con el MVP quedan pendientes.

- [Fuentes y arquitectura](#procedencia-cartográfica-comprobada)
- [Predicados y prueba conjunta](#predicados-y-abstención)
- [F5.3 y admisión](#admisión-de-evidencias-para-la-integración-offline)
- [Puntuación y ejemplo](#puntuación-independiente-y-orden-propuesto)
- [Resultados y protocolo](#resultados-disponibles-y-validación-pendiente)

La [síntesis para la memoria](OSM_GEOMETRY_VERIFIER_THESIS_SYNTHESIS.md)
incluye las fórmulas LaTeX y la distribución editorial. El [catálogo de
evidencias](OSM_GEOMETRY_VERIFIER_EVIDENCE_CATALOG.md) liga las afirmaciones
a funciones, manifiestos y ensayos.

## Motivación y alcance

CrossText2Loc (CT2L) recupera celdas mediante similitud entre el embedding
del texto y el de un raster cartográfico. La rasterización aplica selección
de capas, simbología, jerarquía de rótulos, recorte y remuestreo. Puede
omitir etiquetas o distorsionar el detalle visible. El raster carece de
los identificadores de nodo de las vías y de una representación explícita
de sus relaciones métricas. La similitud puede recoger esas relaciones de
forma indirecta. El verificador prueba restricciones concretas sobre
geometrías identificadas y conserva la evidencia utilizada.

DialogueVPR añade observaciones humanas que pueden aclarar la consulta. La
admisión conserva el literal y las correcciones, y produce restricciones
aptas para el verificador. OSM aporta distancia, contención, conectividad
cartografiada y compatibilidad de varias restricciones. Un futuro
Qwen3-VL-8B podrá tratar aspectos visibles, como apariencia y condiciones
de observación. La combinación se mantiene como hipótesis experimental.

## Procedencia cartográfica comprobada

| Consumo | Fuente y artefactos locales | Preparación |
|---|---|---|
| Verificador | `data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141/source.osm`, 8.420.815 bytes, SHA-256 `f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141` | Snapshot F2 de Overpass, endpoint `https://overpass-api.de/api/interpreter`, adquirido el 6 de octubre de 2026 a las 08:52:43.930134 UTC. D004 abarca latitudes 40.4120–40.4200 y longitudes −3.7090–−3.6990. La consulta solicitó nodos y vías de la bbox, nodos de las vías y relaciones de contexto con `out meta qt`. |
| CT2L, galerías Madrid de 25 m y 50 m | `data/raw/osm/f4_sources/madrid-geofabrik-20261014/source.osm.pbf`, distribuido como `madrid-261014.osm.pbf`, 85.306.514 bytes, SHA-256 `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8` | Extracto regional de Geofabrik con datos del 14 de octubre de 2026 a las 20:21:12 UTC. La importación en PostGIS alimentó Mapnik 3.1.0 con OSM Carto 5.9.0. Los manifests registran un recorte norte arriba EPSG:3857 a z18, 256 píxeles nativos y PNG RGB 512 × 512. Los bundles de embeddings enlazan ambos manifests por ID y SHA-256. |
| Basemap configurado en el frontend | `results/generated/map-assets-context-2000m/madrid-context-2000m.pmtiles`, 12.068.745 bytes, SHA-256 `c170faa62cf5e664d3481f19bca0efe86dc9e1df8ea7c981479b3d81de61e2ba`, servido en `/map-context/` | El sidecar declara el mismo PBF Geofabrik F4. El procesador vectorial genera PMTiles v3 con MVT comprimido, margen de 2.000 m y zoom 11–17. Las celdas superpuestas se sirven como GeoJSON derivados de F1. |

`data/raw` del worktree apunta al directorio hermano
`/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/raw`. Se
contrastaron los hashes de los tres archivos de la tabla, los manifests de las
dos galerías y ambos sidecars de procedencia. El frontend y CT2L comparten el PBF
F4. El verificador deriva de la captura Overpass F2, con otra fecha, extensión y
proceso de selección. Las capas de MapLibre y los rasters de CT2L son derivados
distintos del PBF. `data/processed/map-assets/madrid.pmtiles` corresponde al
basemap histórico de margen 250 m. La auditoría del frontend se realizó sobre
código, montaje Compose y artefactos locales.

Fuentes del proyecto. [F2 y su snapshot](PHASE2_OSM_SNAPSHOT.md),
[configuración de galerías](../config/madrid_f46_retriever.json),
[verificación F4 y render](PHASE4_VISUAL_CONTRACTS.md),
[procesador vectorial](../scripts/build_madrid_pmtiles.py),
[configuración MapLibre](../frontend/src/map.js) y [montaje Compose](../compose.mvp.yaml).

```mermaid
flowchart LR
    Q[Overpass D004 · 6 oct] --> XML[F2 source.osm]
    XML --> F3[Preparación F3 · tags, geometrías y nodos de vía]
    F3 --> J[STRtree y verificador en memoria]
    F1[Manifest F1 · celdas y candidate_id] --> J
    F1 --> M[Recortes CT2L]
    F1 --> G[Celdas GeoJSON]
    P[Geofabrik Madrid · 14 oct · F4 PBF] --> R[PostGIS · Mapnik · OSM Carto]
    R --> M --> E[Embeddings de mapa y ranking CT2L]
    P --> T[Generador MVT · PMTiles de contexto]
    G --> F[MapLibre]
    T --> F
    E --> J
```

### Qué pasa del XML a la consulta

`load_verified_f3_inputs` verifica F1 y F2, carga la consulta congelada y
`parse_osm_inventory` conserva IDs y tipos, tags, coordenadas de nodos,
referencias ordenadas de vías y miembros de relaciones con rol y presencia.
El XML contiene atributos editoriales `changeset`, `timestamp`, `uid`, `user` y
`version`. El inventario utilizado por F3 omite esos atributos. D049 transforma
las coordenadas a EPSG:25830 y clasifica geometrías. Los objetos inválidos, las
relaciones contextuales y los nodos añadidos únicamente para completar vías
carecen de entrada directa en el índice.

`OSMGeometryVerifier.from_f3_inputs` reutiliza
`normalize_osm_geometries` y `build_osm_spatial_index`. Conserva como
complemento los IDs ordenados por vía del inventario F3.2. `verify_catalog`
usa `build_candidate_cell`. Una vez construido el verificador, cada consulta
usa solo memoria. El flujo offline actual prepara F3 desde el XML en la
inicialización. El bundle F3 en disco contiene `osm_objects.jsonl` con tags,
rol, estado y bbox, `candidate_osm_associations.jsonl` con predicados
y distancia al centro, y `relation_context.jsonl` con relaciones de contexto.
El JSONL de objetos carece de geometría completa y de secuencias de nodos.
El flujo de consulta usa las geometrías Shapely del inventario normalizado.
Véanse [D022, D049 y D050](DECISIONS.md), [cierre F3](PHASE3_CLOSURE.md) y
[serialización F3](../src/tfg_phase0/f3_serialization.py).

### Diferencias temporales y de cobertura

F2 y F4 difieren en fecha, selección y cobertura. Un mismo ID tipado puede
cambiar de geometría, nombre, etiquetas o nodos entre capturas. Los elementos
añadidos, eliminados o reemplazados pueden tener otros IDs. La proximidad
al borde de D004 y las relaciones sin expandir en F2 reducen observabilidad.
En una futura ampliación conviene producir F3, el raster y el PMTiles desde
un mismo extracto inmutable y fechar e identificar cada derivado. Hasta
entonces conviene etiquetar la divergencia, medirla en correspondencias por
tipo e ID y separar casos con cobertura parcial, especialmente antes de
habilitar penalizaciones.

## Arquitectura y cobertura de metadatos

Una celda F1 identifica una zona de la galería y proporciona una geometría
poligonal y un centro representativo. Solo el polígono delimita las posiciones
compatibles del observador. El STRtree recorta por proximidad o intersección
el conjunto de geometrías asociables. Sobre los resultados se vuelven a aplicar
los predicados y selectores de identidad, nombre o etiqueta. Las referencias
explícitas por ID se resuelven en el inventario. Las pruebas devuelven
distancias en metros en EPSG:25830. El centro aporta un diagnóstico separado.

Conteos por presencia de etiqueta, obtenidos en una pasada por el XML F2 y una
por `osm_objects.jsonl` del bundle F3. El denominador XML es 30.275 elementos
(25.537 nodos, 4.240 vías, 498 relaciones). El JSONL F3 tiene 29.777
nodos y vías y 26.546 geometrías con estado válido según los criterios del
índice. Las relaciones tienen un artefacto separado. Un elemento puede aparecer
en varias filas. La proporción de presencia de una etiqueta no mide la
exhaustividad de OSM ni la prevalencia real de ese atributo. Para altura,
niveles, materiales y partes conviene medir también el denominador de
edificios base elegibles, una vez definido su esquema de deduplicación.

| Etiqueta | XML | F3 nodos y vías | Indexables | Uso y fiabilidad para la valoración |
|---|---:|---:|---:|---|
| `name` | 2.618 | 2.470 | 2.379 | Nombre común. Refuerza un topónimo explícito con contexto geométrico. Homónimos y variantes conservan incertidumbre. |
| `alt_name` | 32 | 25 | 25 | Alias. Coincidencia positiva si el texto lo identifica, con riesgo de alias múltiples y homónimos. |
| `official_name` | 30 | 26 | 25 | Denominación oficial. Evidencia fuerte con entidad y contexto compatibles, cobertura escasa. |
| `name:es` | 76 | 66 | 64 | Variante española. Útil para equiparar nombres explícitos. |
| `building` | 1.310 | 1.039 | 1.039 | Clase de edificio. Un edificio cercano es frecuente y merece evaluar su baja discriminación. |
| `amenity` | 1.151 | 1.142 | 1.139 | Equipamiento o uso. Un lugar de culto requiere además la geometría y, para afirmar iglesia, una clasificación compatible. |
| `tourism` | 279 | 268 | 267 | Atracción, museo u obra. Apoya identidad o categoría concreta. |
| `historic` | 112 | 101 | 97 | Monumento, memorial u otra categoría histórica. Combinar con nombre y distancia si el texto los especifica. |
| `heritage` | 0 | 0 | 0 | Designación patrimonial. Neutral con esta fuente. |
| `leisure` | 73 | 72 | 72 | Parque, jardín u ocio. Un polígono de parque permite comprobar contención. |
| `natural` | 499 | 498 | 498 | Rasgo natural. `natural=water` aparece cinco veces en los tres conteos y puede identificar agua mediante geometría. |
| `landuse` | 6 | 6 | 6 | Uso del suelo. Apoyo contextual con cobertura limitada. |
| `highway` | 1.206 | 1.200 | 1.130 | Clasificación de vía. Sirve para predicados con nodos compartidos. `highway=pedestrian` tiene 181 / 181 / 179 registros. |
| `water` / `waterway` | 0 / 0 | 0 / 0 | 0 / 0 | Tipo de agua o cauce. Ausentes aquí. Para estanques puede estudiarse `natural=water` y la geometría disponible. |
| `man_made` | 28 | 28 | 28 | Infraestructura. La categoría refuerza un objeto explícito cuando su geometría lo permite. |
| `barrier` | 291 | 291 | 284 | Valla, muro o barrera. Un recinto requiere un área cerrada válida, con identidad explícita para contradicciones. |
| `place` | 29 | 20 | 18 | Lugares y plazas. Un nodo apoya identidad y proximidad. La contención y los accesos exigen un área. |
| `height` | 10 | 10 | 10 | Altura declarada. Escasa y sujeta a unidades y semántica de medición. |
| `building:levels` | 1.767 | 1.599 | 1.599 | Número de niveles. Puede apoyar una comparación literal. La conversión a metros requiere un modelo aparte. |
| `building:part` | 1.434 | 1.340 | 1.340 | Parte de edificio. Útil para tipos y alturas específicas. Una parte y su edificio no cuentan como coincidencias independientes. |
| `building:material` | 41 | 36 | 36 | Material declarado. Puede respaldar una coincidencia registrada y sigue sujeto a cobertura y revisión visual. |
| `building:colour` | 172 | 136 | 135 | Color registrado. Equiparar «rojizo» y una etiqueta concreta requiere normalización validada. |
| `roof:shape` | 104 | 95 | 95 | Forma de cubierta. Apoyo a una descripción específica del tejado. |
| `surface` | 627 | 622 | 620 | Pavimento o superficie. Distinguir la vía observada de las adyacentes. |
| `width` | 8 | 8 | 8 | Anchura declarada. Verificar unidad y segmento antes de comparar. |
| `access` | 107 | 107 | 106 | Acceso declarado. Puede depender de modo, horario y restricciones adicionales. |
| `pedestrian` | 0 | 0 | 0 | La clasificación peatonal relevante aparece como valor de `highway`. |
| `bridge` / `tunnel` | 0 / 180 | 0 / 180 | 0 / 180 | Etiquetas de paso a distinto nivel. Las diferencias observadas introducen cautela. |
| `layer` / `level` | 200 / 91 | 196 / 91 | 189 / 90 | Nivel relativo o planta. Útiles para abstenerse ante topología ambigua. |
| ID OSM y refs de nodos | 30.275 / vías con refs | 29.777 / refs solo en F3.2 | 26.546 / complemento en memoria | Identidad tipada y topología para enlaces directos. El ID fortalece la vinculación de un claim, sin aportar puntos por sí mismo. |

Los selectores existentes consumen IDs, nombres normalizados y pares
`clave=valor` explícitos. El predicado semántico `attribute_equals`
respalda un valor literal en un objeto identificado y local. Guarda el par
exacto y la geometría. Un valor ausente o distinto produce incertidumbre,
incluidos atributos de fachada. Este mecanismo verifica el dato registrado.
Aspecto visible, condición temporal y detalles ausentes corresponden al VLM
o quedan sin verificar. Una reducción de valoración requiere una restricción
contradicha con geometría o topología suficiente.

Las etiquetas genéricas y topónimos pueden estar representados en los rasters
CT2L, de modo que su señal puede ser redundante. Distancias, contención,
adyacencias con IDs de nodo, incompatibilidad y región común aportan
comprobaciones explícitas sobre restricciones. F3 permite derivar superficie,
longitud, orientación y distribución. Esta versión usa distancias, relaciones
topológicas y superficie de la región conjunta. Longitud, orientación física y
densidad quedan para claims con unidades, objeto y definición explícitos.
El número de elementos solo interviene si la descripción pide un mínimo, como
las calles de una plaza. El recuento de metadatos por sí mismo es neutral.

El manifest PMTiles declara, entre otros, `name`, `building`, `building:levels`,
`building:part` y `height` en edificios, y `highway`, `name` y `ref` en transporte.
El estilo y los derivados pueden transformar campos y representar el mismo
objeto en múltiples teselas. Esta auditoría mide cobertura de F2/F3 y campos
declarados en F4, sin extrapolar los conteos del piloto al PBF regional.

## Predicados y abstención

Los predicados existentes mantienen los contratos originales de contención,
exterior, contacto/intersección, proximidad, distancia aproximada y relaciones
entre objetos. Una prueba fallida contradice solo cuando los referentes
necesarios se anclaron por ID, la geometría es utilizable y el fallo se demuestra
para el alcance. En proximidad, consulta STRtree con `dwithin`. La distancia
mínima usa las entidades reales [D022](DECISIONS.md). En una banda aproximada
se usa continuidad de la distancia sobre la celda conectada. El mínimo es
exacto en 2D y la mayor distancia muestreada certifica cuánto del intervalo
es alcanzable desde ese mínimo. La distancia a un punto fijo de la geometría
OSM elegido cerca del centro da una cota superior segura para toda la celda
mediante el máximo en sus vértices. Así se puede descartar un intervalo
completamente por encima de la cota, sin localizar al observador en el centro.

| Predicado | Geometría y datos | Resultado y límites |
|---|---|---|
| `inside` | Área válida. | Para el observador exige intersección de interiores de la celda y el área. Entre objetos, el área debe cubrir al sujeto. En el centro se comprueba contención estricta. |
| `outside` | Referente por ID y, para el observador, área válida. | Hay una posición posible si el área no cubre toda la celda. Entre objetos se exige que sean disjuntos. |
| `intersects` | Celda y objeto o dos geometrías. | La intersección incluye el contacto con el borde. Entre objetos se evalúa su geometría completa. |
| `near` y `next_to` | Distancia mínima de celda u objeto a la geometría destino. | Soporte dentro de `[0,h]`. Para el observador el mínimo puede estar en el borde y el centro aporta un diagnóstico separado. |
| `approximate_distance` | Banda explícita `[l,h]`, geometría destino y, para el observador, celda conectada. | Entre objetos se comprueba si el mínimo cae en la banda. En la celda el mínimo y el máximo muestreado pueden certificar un punto en la banda. Un mínimo superior a `h` o una cota superior inferior a `l` permiten descartar el intervalo con referentes anclados. Si las cotas no bastan, queda indeterminado. |
| `between` | Dos anclas puntuales distintas, identificadas por ID, y semianchura explícita. Corredor de extremos planos del segmento entre ambas. | Soporte por punto posible de celda o cobertura del objeto sujeto. Región disjunta contradice con los anclajes válidos. Áreas como referentes, solapes parciales para sujetos cartográficos y semianchura sin configurar quedan indeterminados. |
| `north_of`, `south_of`, `east_of`, `west_of` | Marco explícito `grid`, referente con ID y margen en metros. Semiplano estricto pasado el extremo del referente en el eje pertinente. | Una celda con un punto en el semiplano admite la condición. Para objetos se exige que toda su geometría quede del lado indicado. Ausencia de punto posible contradice con geometrías válidas. Un objeto que cruza el borde es indeterminado. Quedan pendientes el norte geográfico no declarado en cuadrícula y la conversión egocéntrica. |
| `connected_to` | Dos líneas `highway` identificadas, con secuencias de IDs de nodo. Se comprueba nodo compartido y se contrastan `layer`, `level`, `bridge` y `tunnel`. | Nodo compartido con grado compatible respalda unión directa cartografiada. Dos vías con secuencias conocidas y sin nodo compartido contradicen esa unión directa. Faltas de secuencia o discrepancia de grado quedan indeterminadas. No se evalúa un camino intermedio ni posibilidad de giro, acceso o circulación. |
| `streets_into` | Plaza poligonal identificada, anillo OSM y mínimo pedido. Las líneas de calle se buscan por contacto, y deben tener un extremo en un nodo de contorno compartido con grado compatible y algún tramo fuera del área. | Soporte por un mínimo de nombres normalizados distintos. Tramos del mismo nombre aportan una vez. Pocos extremos, vías sin nombre, plazas de punto, relaciones multipoligonales y entradas geométricas sin nodo quedan indeterminadas. La falta de extremos registrados no penaliza. |
| `surrounded` | Ancla puntual identificada, huellas de área, radio, mínimo de huellas distintas y ángulo máximo configurables. Se mide la mayor separación circular entre rumbos a los puntos más próximos de las huellas. | Soporte si el mínimo y el ángulo se cumplen. Incumplimiento queda indeterminado por cobertura. Es una comprobación de distribución angular del ancla. Para una plaza poligonal o un observador sin punto fijado queda pendiente una definición sobre el área. |
| Relaciones múltiples | Los predicados admiten dos referentes con sujeto, un conjunto de calles o huellas y restricciones del observador con entidades compartidas. | Los grafos arbitrarios de objetos, visibilidad, accesibilidad vial y direcciones egocéntricas se mantienen indeterminados. |

Parámetros de distancias, ángulos y mínimos provienen del claim o de una
configuración experimental. La versión evita decidir tolerancias universales.

### Compatibilidad conjunta del observador

Se evalúan restricciones posicionales y se conservan los resultados
individuales. Como definición del problema, cada opción de un claim define una región `R_jb` y, si procede, una
asignación de entidad textual a ID OSM. La búsqueda recorre las combinaciones
coherentes `b` y calcula

$$
S_b = C \cap \bigcap_{j=1}^{m} R_{jb}, \qquad
S = \bigcup_{b\ \mathrm{coherente}} S_b .
$$

La celda es `C` y `m` es el número de restricciones consideradas. La implementación
busca testigos en regiones calculables y usa envolventes exteriores para
descartar casos cuando dispone de una prueba suficiente. Dos menciones
con el mismo ID de entidad deben elegir el mismo objeto. Para «dentro» se
interseca con el área OSM, y para «fuera» se resta el área. Para proximidad y
bandas métricas se usan buffers y diferencias para buscar candidatos a
testigo. El punto elegido debe satisfacer todos los predicados originales,
incluidas desigualdades y bordes. La envolvente exterior métrica usa la bbox de la geometría ampliada por el extremo superior de la banda. Con extremo superior cero se usa la geometría directamente. Una zona vacía tras
la aproximación poligonal del buffer, por sí sola, deja el caso indeterminado.

Se devuelve `supported` con un testigo comprobado mediante los predicados
originales y sin restricciones pendientes.
`contradicted` exige una envolvente vacía para todas las combinaciones
coherentes de referentes explícitos y sin datos pendientes. Alternativas de
categoría, geometría insuficiente, referencia conflictiva, ambigüedad textual
o presupuesto de combinaciones agotado producen `unverifiable` si no hay
demostración completa. Una dependencia con una relación entre objetos se
marca pendiente. Las relaciones entre objetos independientes se verifican
aparte. `joint_max_combinations` controla coste de enumeración y la cifra
por defecto de 256 es un límite de cómputo. Se adjuntan el testigo, los IDs
empleados, las restricciones pendientes y la fracción de superficie de la
región aproximada de búsqueda. Una línea o un punto puede satisfacer la
conjunción con área cero. La superficie es un diagnóstico geométrico.

Ejemplo sintético sobre una celda de 10 × 10 m. Un parque ocupa
`[0,4] × [0,10]` y la primera plaza `[6,10] × [0,10]`. Ambos claims
«dentro» tienen soporte individual y la conjunción contradice con ambos IDs
anclados. Una segunda plaza en `[2,8] × [2,8]` da testigo compartido, con
12 m² de búsqueda en 100 m². Para un parque ambiguo, compartir el mismo
ID textual evita usar un parque para «dentro» y otro para «fuera».

## Admisión de evidencias para la integración offline

### Auditoría del lote histórico F5.3b

Identidad del lote  
`f5-geographic-extractions-sha256-c110cd05c53f9fe55850a1a978656ec52cde4b78dcf3829f6603d23ba9702d4f`  
SHA-256 de `extractions.json`  
`69bb8b92eb9a21073549f435ad68696fa7d224b6e32c44ba9494169ea679ace8`.

El lote contiene seis casos técnicos F5.2 y cinco variantes por caso. Sus
metadatos declaran `Qwen/Qwen3-8B` con modelo y tokenizer en revisión
`b968826d9c46dd6066d109eabc6255188de91218`, adaptador
`transformers-qwen3-v1` y estrategia `guided_schema_literal_evidence`.
La generación histórica usó un intento, máximo 512 tokens nuevos, semilla 0,
temperatura 0, sin muestreo y sin modo de razonamiento. El prompt
`f53b-literal-evidence-v1` exige JSON guiado, IDs declarados, fragmentos exactos
y únicos sin offsets, negaciones con objeto explícito y conservación del
marco del observador. El resolvedor añade los offsets Unicode. La variante
F5.3 base pedía los offsets a Qwen. Se reconstruyeron los 30 hashes del prompt
y se reprodujeron los 30 dictámenes a partir de las salidas guardadas con
`build_literal_evidence_prompt` y `parse_resolve_and_validate_extraction`.
La diferencia entre versiones se aplica antes de validar. Ningún rechazo
del lote se atribuyó a una incompatibilidad de versiones u offsets.

| Caso `f52-technical-…-es` | ES original | ES cartográfico | EN convencional | EN topónimo preservado | EN cartográfico |
|---|---|---|---|---|---|
| `square` | V | V | V | V | V |
| `park` | V vacío | V vacío | V vacío | V vacío | V vacío |
| `gran-via` | V | V | V | V | V |
| `negation` | N | N | N | N | N |
| `cardinal` | C | C | C | C | C |
| `relative` | J | J | E | E | E |

`V` supera los validadores. `N` registra la negación, pero la enlaza a `e1`
sin declarar la entidad. La observación negativa existe en los cinco JSON
crudos y queda inutilizable al rechazar el registro. `C` usa nombres de tipo
`station` y `square` como IDs, deja la lista de entidades vacía y aporta dos
objetos a `north_of`. En los crudos el marco cardinal aparece como `unknown`.
El validador se detiene en la estructura y no llega a emitir un issue
semántico por el marco. `J` termina en una coma con un array todavía abierto.
La salida guardada no permite confirmar por qué terminó allí. `E` declara
sujeto y entidades, pero marca ambas relaciones egocéntricas como `unknown`.
La orientación del observador podía seguir siendo desconocida y el marco de
la relación debía ser `egocentric`.

**Conteos.** Hubo 12 fallos estructurales, incluidos dos JSON inválidos, y tres
rechazos semánticos después de superar estructura. Por código, hay cinco
`unknown_negation_target`, cinco `unknown_relation_reference` y cinco
`relation_requires_one_object`, dos `invalid_json` y seis
`egocentric_frame_mismatch` en tres registros. No hubo errores de literalidad
o unicidad del fragmento en el lote final. Cinco válidos emitieron
`no_geographic_content`. La revisión manual de los válidos encontró omisiones
sistemáticas. `square` retiene la plaza y «cerca de», y pierde la calle
estrecha. `park` pierde el parque, la avenida y la relación. `gran-via` retiene
«entre» y sus dos referentes, omite los edificios y, según la variante, cambia
`street` a `road` o `square` a `other`. Algunos nombres son expresiones
genéricas, como «plaza» y «a square». No se constató una entidad física nueva
en esos casos. El lote no permite medir preservación de incertidumbres ni
correcciones humanas. La tasa 15/30 mide aceptación contractual de variantes
repetidas. Todo registro está marcado para revisión humana.

### Contrato e implementación

La fuente afirmativa es la descripción original y las respuestas humanas
literales, con offsets en su concatenación y turno 0–3. Las preguntas y el
texto `en_cartographic` acompañan la sesión para contexto y cotejo. Los
claims quedan ligados a un fragmento humano verificable. `refinement_result/v1`
puede transportar preguntas y la proyección opcional de bloques revisados,
además de sus textos, respuestas, etapa final y los dos rankings. La copia
hermana contiene `dialogue_text_blocks.py` y su historial de unidades
`turno.índice` con `replaces` y revisión ligada por hash. El worktree del MVP
usa la transcripción literal FreeText. El adaptador acepta la proyección
de bloques como contexto y no convierte su traducción en una evidencia nueva.

Se reutilizan el contrato F5.3 y `Claim`. La preparación conserva extracción,
referentes, tipo, nombre, atributos, fragmentos, marco, negación, revisión,
ronda y decisiones. Un review identifica los claims aceptados y las
sustituciones, y vincula contexto, extracción, selectores y parámetros por
SHA-256. Las categorías o IDs OSM y la correferencia se revisan en ese paso.
Se comprueban además offsets, topónimos en su evidencia, señales literales del
predicado, incertidumbre y ámbito de correcciones. Esto es un filtro
conservador con léxico acotado, sujeto a revisión para referencias implícitas
y negación de alcance complejo. Los atributos visuales y las orientaciones
egocéntricas quedan retenidos para revisión sin contribución OSM automática.
El filtro permite unidades métricas en fragmentos literales en el modo
revisado. Una banda explícita debe incluir la distancia citada y queda
vinculada a la revisión. Los validadores históricos mantienen su modo por
defecto sin este cambio.

Las decisiones de admisión son `invalid`, `unverifiable`, `eligible`,
`superseded` y `duplicate`. `eligible` significa que puede evaluarse
geométricamente. OSM determina después `supported`, `contradicted`
o `unverifiable` por candidato. Un documento incompatible se rechaza con un
motivo auditable. Los claims inválidos, retirados por una corrección o
duplicados quedan fuera de la verificación. Un claim válido e incierto puede
acompañar la salida como indeterminado y aporta cero. Una corrección requiere
turno posterior, indicio textual o negación literal del mismo claim, y sustitución revisada. Si queda sin
resolver, la propuesta se conserva sin aportar puntuación. La deduplicación
opera sobre la restricción activa además de la agrupación del scorer.

`OSMRefinementAdapter` ensambla `refinement_result/v1`, evidencia preparada,
verificación, ranking y `vlm_refinement_input/v1`. Reutiliza un índice F3,
mantiene la reserva completa, ambos rankings y las contribuciones, y vincula
la salida a F1, al snapshot F2 y a la identidad derivada F3 según D052. Comprueba
la cadena de manifests visual y embeddings F4, y el sidecar PMTiles cuando
se suministra. Las comprobaciones de manifiestos leen metadatos, sin abrir
matrices de embeddings ni regenerar cartografía. El resultado conserva el
SHA del PBF y del archivo PMTiles declarados por sus manifiestos. Si no hay
una aportación válida, se preserva el orden anterior.

### Estrategias y arquitectura recomendada

| Estrategia | Inferencias adicionales | Coste, fidelidad y compatibilidad |
|---|---:|---|
| A. Reutilizar F5.3 | 0 | Coste de CPU y revisión de hashes y claims. Reproducible para el mismo literal y versión. Cobertura escasa para sesiones nuevas. Validez contractual y preservación de negaciones, incertidumbre y correcciones requieren revisión. |
| B. Salida conjunta de Qwen por ronda | 0 llamadas nuevas | Añade tokens de entrada o salida en E0–E3 y condiciona latencia y memoria de la llamada actual. Acopla una posible falla estructural al texto que necesita CT2L. Puede compartir contexto, con riesgo de alterar el texto, sus matices y la reproducibilidad del ranking. Requiere validar el nuevo contrato antes de adoptarlo. |
| C. Una extracción al cierre | +1 por sesión seleccionada | Procesa una vez todo el diálogo y sus correcciones, con prompt y contexto más largos. Evita bloquear el ranking previo. Requiere medir tokens, latencia, memoria y fidelidad semántica. Los fragmentos e IDs siguen sujetos a validación. |
| D. Reglas deterministas | 0 | CPU y memoria acotadas, fácil de reproducir. Una regla E0 reconoce una frase literal de parque o jardín. Las frases negativas, hipotéticas, dependientes de preguntas y las sesiones con respuestas requieren otra fuente revisada. |
| E. Híbrida conservadora | 0 en el flujo preparado. +1 solo si se autoriza C como brazo separado. | Reusar A si coincide el contexto, y D si entra en el alcance literal. En los demás casos se conserva el ranking. Puede pilotar C tras el cierre sin cambiar los workers ni `en_cartographic`. |

El lote histórico registró 4,86–50,97 s por extracción, 92,22 s de carga y
un pico de 16.523.289.600 bytes asignados. Son cifras del ensayo histórico.
El máximo de 512 tokens de salida es un límite configurado. El consumo
efectivo de tokens y el coste marginal de B o C sobre diálogos reales quedan
por medir.

## Puntuación independiente y orden propuesto

La política anterior suma pesos firmados explícitos por claim y puede ordenar
los puestos que ya tenían score OSM. Sigue disponible. La nueva política
offline añade deduplicación, normalización común a la consulta, cobertura,
desglose y combinación con el ranking DialogueVPR. Los factores quedan bajo
control de la política experimental, con penalización desactivada salvo
configuración explícita.

Para un claim `j`, la masa `a_j` es el producto de peso, relevancia,
especificidad, fiabilidad de extracción, fiabilidad cartográfica y
discriminación. Cada factor pertenece a `[0,1]`. Se agrupan firmas de
predicado equivalentes y se admiten grupos explícitos para observaciones
correlacionadas. En un grupo con estados determinados homogéneos se conserva la mayor
magnitud de contribución, a continuación la mayor masa y finalmente el
orden de entrada. Si coexisten `supported` y `contradicted`, el grupo se
excluye del numerador y de la cobertura aunque la penalización valga cero.
Los claims con masa cero se excluyen del cálculo. La evidencia conjunta tiene un grupo optativo. Puede ensayarse como
sustitución de términos correlacionados o como ablation con peso separado.

$$
D = \sum_g \max_{j \in g} a_j,\qquad
v_j(c)=
\begin{cases}
 +k_j(c) & \text{éxito geométrico o semántico explícito},\\
 -\lambda_j & \text{contradicción justificada en política firmada},\\
 0 & \text{incertidumbre o política que desactiva la contribución}.
\end{cases}
$$

$$
S_{\mathrm{OSM}}(c) = \frac{\sum_{g\in\mathcal{H}(c)} a_{j_g}v_{j_g}(c)}{D},\qquad
q(c) = \min\!\left(1,\frac{\sum_{g\in \mathcal{H}(c)}\max_{j\in V_g(c)} a_j}{D}\right).
$$

`j_g` es la contribución seleccionada del grupo, `k_j` es la intensidad de
soporte en `[0,1]`, `λ_j` es la magnitud de penalización configurada en
`[0,1]` y `q` es cobertura ponderada. `V_g(c)` son las evidencias de
masa positiva con estado determinado en el grupo. `H(c)` son los grupos
cuyo conjunto `V_g(c)` es no vacío y tiene un único estado. La cobertura
usa la mayor masa del grupo determinado, que puede pertenecer a una evidencia
distinta de la seleccionada para puntuar. `D` es constante en la consulta. Las
evidencias ponderadas e indeterminadas conservan su parte del denominador.
Los claims retirados antes de verificar quedan fuera de la suma. Que una sola evidencia
sea verificable no produce automáticamente una puntuación máxima. El
resultado conserva separadamente soporte, contradicción, contribuciones
neutrales e incertidumbre. Con `D=0` queda sin score OSM.

El mínimo y máximo de coseno del ranking inmediatamente anterior dentro
de la reserva se usan en `s_CT2L = (cos − min) / (max − min)`. Una constante
usa 0,5. Se conserva el coseno original y el último coseno DialogueVPR.
La hipótesis implementada, con signo o solo soporte, es

$$
S_{\mathrm{combinado}}(c)
= s_{\mathrm{CT2L}}(c) +
\begin{cases}
\beta_{\mathrm{OSM}} S_{\mathrm{OSM}}(c), & q(c)\text{ definido y }q(c)\ge q_{\min},\\
0, & \text{en otro caso}.
\end{cases}
$$

`β_OSM ≥ 0` controla la magnitud de la influencia y `q_min` permite exigir
cobertura mínima. Se ordenan establemente todos los candidatos de la reserva
en sus puestos previos. Los demás puestos permanecen fijos. Los empates
retienen el orden de entrada. Si falta un candidato de la reserva en el último
ranking, se conserva exactamente el orden previo. Mezclar cosenos de etapas
distintas alteraría la escala. También hay fallback exacto cuando todos los
ajustes son cero o cuando todos son iguales. Los scores combinados registrados
en un fallback son diagnósticos. El índice de posición y la reserva íntegra
siguen disponibles. Los scores sirven para comparar candidatos de una
consulta bajo una política fija y no tienen interpretación probabilística.

**Distancia continua opcional.** Sea `d*` la distancia preferida y `s` una
escala positiva. Si un claim está respaldado, se calcula el residuo `r` entre
`d*` y el intervalo alcanzable certificado, recortado al intervalo del claim.
`k = max(0, 1 − r/s)` es un decaimiento lineal y queda en cero si el
intervalo certificado está vacío. Los predicados entre objetos usan su
distancia mínima. Las distancias de 25, 30 y 40 m se distinguen en la
fixture con banda [20,50], ideal 30 y escala 20. Con una celda de unos 2 m
de ancho sus intensidades son aproximadamente 0,851, 1 y 0,5. A 80 y 150 m
el intervalo se contradice para el objeto explícito. Un umbral genérico
de «cerca» usa soporte binario salvo que se configure otra preferencia.
La banda binaria preserva tolerancia explícita. Un decaimiento por tramos
es interpretable, pero sensible a la escala. Un decaimiento suave
exponencial o gaussiano puede compararse después, fijando su escala y
verificando calibración. La cota superior permite descartar incompatibilidad. Se usa una distancia alcanzada para certificar el soporte continuo.

**Alternativas para el protocolo.** Conteo binario uniforme para medir la
ganancia de la geometría sola. Agregación positiva para exposición a cobertura
incompleta. Agregación firmada para medir el valor añadido de contradicciones
ancladas. Comparar intensidad continua, rareza controlada y compatibilidad
conjunta. La rareza puede estimarse como apoyo por claim sobre observaciones
comparables en un catálogo fijado de antemano, con denominador y cobertura
reportados. Una estimación sobre Top‑N está condicionada por CT2L. Solo
evaluar ponderación por frecuencia si su muestra es suficiente y separada
del test. Los atributos raros con evidencia débil o incompleta permanecen
neutrales o con masa baja. La implementación acepta un factor discriminativo
declarado y deja desactivada su estimación automática. Para fusión comparar
la referencia lineal con mezcla convexa de escalas comparables, fusión de
rangos y promociones condicionadas por cobertura. La fusión de rangos reduce
la dependencia de la escala a cambio de descartar márgenes. Penalizar
solo contradicciones ancladas puede conservar evidencia útil con cobertura
variable. En todos los brazos conservar el baseline intacto y medir
degradaciones, además de ascensos.

### Ejemplo sintético reproducible

La función `synthetic_scoring_example` del [test](../tests/test_osm_geometry_verifier.py)
crea doce celdas, un recinto, dos parques, edificios y un monumento nominal.
`E` es exterior del recinto `way/1`, `P` contención en parque `leisure=park`,
`B` cercanía a `building=yes` a ≤3 m y `M` cercanía a ≤5 m del monumento
`name=Monumento de prueba` y `historic=monument`. El duplicado de `B`
se verifica de forma individual y aporta cero a la agregación. `U0` significa
evidencia indeterminada, `+` soporte y `−` contradicción. Las cuatro
contribuciones de la tabla están en escala bruta. `D=2,15`, `β=0,35`,
`q_min=0`. Δ positiva indica ascenso. El coseno mostrado se conserva idéntico
en ambos rankings de la fixture.

| ID | Inicial | Coseno | CT2L normalizado | E / P / B / M | Cobertura | OSM | Combinado | Final | Δ | Causa principal |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| c01 | 1 | 1,00 | 1,000 | −0,40 / U0 / U0 / U0 | 0,186 | −0,186 | 0,935 | 2 | −1 | Celda completamente dentro del recinto explicitado. |
| c02 | 2 | 0,99 | 0,909 | +0,40 / +0,60 / +0,15 / U0 | 0,535 | +0,535 | 1,096 | 1 | +1 | Parque y proximidad de edificio. |
| c03 | 3 | 0,98 | 0,818 | +0,40 / U0 / +0,15 / U0 | 0,256 | +0,256 | 0,908 | 3 | 0 | Soporte genérico, separable del topónimo. |
| c04 | 4 | 0,97 | 0,727 | +0,40 / U0 / +0,15 / U0 | 0,256 | +0,256 | 0,817 | 4 | 0 | Soporte genérico. |
| c05 | 5 | 0,96 | 0,636 | +0,40 / U0 / +0,15 / U0 | 0,256 | +0,256 | 0,726 | 5 | 0 | Soporte genérico. |
| c06 | 6 | 0,95 | 0,545 | U0 / U0 / U0 / U0 | 0,000 | 0,000 | 0,545 | 6 | 0 | Celda ausente. La contribución permanece neutral. |
| c07 | 7 | 0,94 | 0,455 | +0,40 / U0 / +0,15 / U0 | 0,256 | +0,256 | 0,544 | 7 | 0 | Soporte genérico. |
| c08 | 8 | 0,93 | 0,364 | +0,40 / U0 / +0,15 / U0 | 0,256 | +0,256 | 0,453 | 8 | 0 | Soporte genérico. |
| c09 | 9 | 0,92 | 0,273 | +0,40 / U0 / U0 / U0 | 0,186 | +0,186 | 0,338 | 9 | 0 | Exterior verificado. |
| c10 | 10 | 0,91 | 0,182 | +0,40 / U0 / U0 / U0 | 0,186 | +0,186 | 0,247 | 11 | −1 | Desplazado por el ascenso de c12. |
| c11 | 11 | 0,90 | 0,091 | +0,40 / U0 / U0 / U0 | 0,186 | +0,186 | 0,156 | 12 | −1 | Desplazado por el ascenso de c12. |
| c12 | 12 | 0,89 | 0,000 | +0,40 / +0,60 / U0 / +1,00 | 0,930 | +0,930 | 0,326 | 10 | +2 | Ancla específica más parque. |

c12 tiene menos respaldos crudos que c02 contando el duplicado genérico y más
masa OSM por el topónimo y la restricción métrica. c06 puede ser desplazado por
otros candidatos si los parámetros cambian, aunque su propia contribución
sigue en cero. Un claim de fachada sin etiqueta registrada también aporta
cero. La política de pesos vacía conserva exactamente c01…c12. El mismo test
cubre un intervalo métrico, contradicción, duplicados, cobertura, empates y
reserva incompleta. Estos ejemplos prueban el mecanismo con datos sintéticos.

### Trazabilidad y entrega al VLM

`CandidateScore` conserva ID, scores y puestos original y DialogueVPR, escala
normalizada, soporte, contradicción, cobertura, ajuste, score combinado,
puesto y Δ. Cada contribución enlaza por `claim_id` con el resultado
geométrico, que retiene fragmento, IDs, tags, geometrías, distancias, motivo y
limitaciones. El resultado conjunto conserva las asignaciones relevantes.
`ScoredVerification` registra ID y parámetros de política, denominador,
orden y razón de fallback. El ranking CT2L inicial si se suministró, el último ranking DialogueVPR, el orden propuesto por OSM y la reserva completa viajan
hacia `vlm_refinement_input/v1` junto con Mapillary por candidato y las
descripciones y respuestas humanas.

Atlas v3 aporta la referencia visual congelada para Qwen3-VL-8B. Para una
comparación futura, ensayar un sumando `β_VLM S_VLM` calibrado por separado
cuando la política visual y permisos lo permitan. Agrupar por identidad del
claim y referenciar qué modalidad lo apoya. Un topónimo compartido entre OSM
y foto debe aportar una sola contribución neta o una regla de corroboración
predeclarada. Detalles visuales y relaciones verificadas solo por topología
pueden ser complementarios. La proyección para el modelo visual debe
respetar la política congelada y sus restricciones sobre campos de localización
y permisos. [Referencia Atlas v3](H26_H37_VLM_IMPROVEMENT_DIAGNOSIS.md).

## Resultados disponibles y validación pendiente

| Evidencia | Resultado registrado | Alcance |
|---|---|---|
| Suite de geometría, F3, OSM estructurado y FreeText v1 | 113 pruebas y 35 subpruebas aprobadas en esa ejecución. Dos omisiones por falta de un expediente y un manifest históricos v4. | CPU. Geometrías sintéticas, XML F2 pequeño y contratos locales. |
| Suite selectiva de admisión e integración | 28 pruebas aprobadas. 35 quedaron fuera del filtro. | CPU. F2 sintético pequeño, manifiestos reales F1–F4 de la galería de 50 m y sidecar real del PMTiles. Ensamblaje E0–E3 con fixtures, incluido un claim que llega a la comprobación geométrica y al contrato visual. |
| Auditoría de fuentes y etiquetas | Hashes de F2, PBF F4 y PMTiles de contexto comprobados en etapas anteriores. Se contaron 26.546 geometrías indexables. | Datos cartográficos locales del piloto. Evidencia de identidad y disponibilidad. |
| Reproducción F5.3b | 30 dictámenes y 30 hashes de prompt reproducidos, 15 aceptados y 15 rechazados. Cinco aceptados vacíos. | Revisión de salidas archivadas. |
| Ejemplo de orden sintético | c02 pasa de 2.º a 1.º, c01 de 1.º a 2.º y c12 de 12.º a 10.º para los parámetros de la fixture. | Doce candidatos fabricados. La tabla detalla pesos y cambios. |

Las ejecuciones de 113 y 28 pruebas incluyen casos en común, por lo que se
informan por separado. El cierre documental no repite las suites ni la
auditoría histórica. El contraste con manifiestos reales no acredita que
los predicados mejoren la localización sobre diálogos reales. La
calibración de β y pesos, el uso operativo y la evaluación mediante GT
quedan pendientes. [Referencia de las ejecuciones](OSM_GEOMETRY_VERIFIER_EVIDENCE_CATALOG.md).

### Protocolo funcional y geográfico

1. Seleccionar un piloto autorizado de desarrollo con dos sesiones por
   etapa terminal E0–E3, incluyendo descripciones nuevas ausentes de F5.3.
   Cubrir negación, incertidumbre, corrección, alias ambiguo, distancia,
   abstención y conjunción. Revisar primero la fidelidad del literal, la
   referencia OSM, el marco y los testigos. Conservar también los casos sin
   claims.
2. Congelar reserva, último ranking, revisión, fuentes, tolerancias y
   política antes de comparar el mismo conjunto con `β_OSM=0` y un único
   valor positivo predeclarado. Registrar tasas de evidencia válida y
   verificable, soportes y contradicciones, Jaccard@10, entradas y salidas
   del Top-10, promociones, degradaciones, fallback exacto y tiempo por
   etapa. Un brazo firmado adicional requiere evidencia documental que
   justifique penalizaciones.
3. Si faltan claims en diálogos nuevos, ensayar como brazo separado una
   única extracción estructurada de los literales al cierre por sesión.
   Medir cobertura y fidelidad nuevas, tokens, memoria y latencia frente a
   reutilización revisada y regla E0. Los workers y `en_cartographic`
   actuales permanecen como referencia.
4. Separar la validación funcional de una evaluación geográfica posterior
   autorizada. Congelar el protocolo antes de usar GT y medir Recall@K,
   GeoRecall@K y error Top-1 en una cohorte independiente. H38–H61
   permanece sellado. Solo tras esta validación se valorará activar el
   adaptador en el MVP y combinarlo con Qwen3-VL-8B.

## Entrada del MVP y piloto del sistema integrado

El adaptador offline consume la proyección refinement_result/v1 de un
diálogo completado. Vincula F1 y F4 con los manifiestos usados para
construir la procedencia F1–F4, comprueba ambos rankings exhaustivos y
exige la última reserva Top-50 en orden CT2L. N se mantiene al ampliar el
ámbito a unos 4,5 km². El índice F3 reutilizado conserva EPSG:25830 y
STRtree. OSM evalúa los 50 candidatos y mantiene los cosenos separados
de sus contribuciones, cobertura, razones y cambios de posición.

El modo literal determinista se limita a afirmaciones que puede fundamentar.
Para otras relaciones, reutilizar F5.3 revisado y ligado al mismo
contexto. Las referencias egocéntricas ambiguas, negaciones que requieran
una interpretación espacial adicional y carencias de cobertura producen
evidencia indeterminada. El orden de fallback coincide con CT2L en la
reserva. El handoff visual pasa los mismos 50 IDs en orden OSM y mantiene
ambos rankings exhaustivos, claims, contribuciones y procedencia aunque
algunos candidatos carezcan de fotos.

### Piloto de desarrollo

Usar primero el cierre E0–E3 del MVP como fixture funcional de solo
lectura y una muestra de consultas de desarrollo abiertas con
observaciones y claims F5.3 ya revisados. Usar square, park y gran-via
para los casos de admisión y mantener en el piloto de ranking solo
consultas que tengan además un ranking exhaustivo del mismo catálogo. Incluir casos de soporte,
contradicción, falta de cobertura y ambigüedad. Comparar la misma
descripción y ranking CT2L con OSM desactivado y con una política
conservadora de soporte. Congelar la lista y las tolerancias antes del
piloto. Seleccionar pesos con desarrollo y conservar la decisión aparte
de Atlas v3.

Exigir exactamente los mismos 50 IDs, cosenos intactos, evidencias con
procedencia, celdas sin cobertura conservadas, fallback exacto y orden
determinista. Medir cobertura por afirmación y candidato, latencia de
índice y consulta, promociones y degradaciones, entradas desde fuera
del Top-10 y frecuencia de fallback. Revisar causas de promociones y
degradaciones antes de habilitar scoring en el flujo principal. Reservar
el GT para puntuar resultados congelados cuando existan referencias
admitidas. Piloto operativo y calibración pendientes.

### Selección de evidencias y comprobación offline del piloto

| Procedencia | Pista | Uso admisible |
|---|---|---|
| F5.3b, square ES original, r1 | «junto a una calle estrecha» asociado a Plaza Mayor | Rechazar la relación por referente discordante. La entidad Plaza Mayor está respaldada para el texto original. |
| F5.3b, park ES original | El texto describe parque y avenida | Extracción estructural válida y vacía. Sin afirmación geométrica reutilizable. |
| F5.3b, gran-via ES original, r1 | «Estoy entre Gran Vía y una plaza con varios edificios» | Fragmento válido para revisar la relación entre referentes. La plaza es genérica. Mantener indeterminado sin IDs de ambas geometrías y tolerancia revisados. |
| Anotación manual E3 | Contención en plaza, calles que salen, árboles cerca de fachadas y negación de obstrucción | Solo puntúa la contención. Los otros fragmentos conservan la procedencia y permanecen indeterminados. |
| Fixtures sintéticas | Proximidad y bandas métricas, intersección, conectividad, compatibilidad conjunta, ausencia, ambigüedad y negación | Cobertura funcional. Mantener separadas del piloto sobre datos locales y de las salidas F5.3b. |

Las tres filas F5.3b se revisaron sobre el lote histórico
SHA-256 69bb8b92eb9a21073549f435ad68696fa7d224b6e32c44ba9494169ea679ace8.
Ningún literal coincide con el contexto E3. Los controles sintéticos
están en la [suite geométrica](../tests/test_osm_geometry_verifier.py).
La [anotación E3](../config/osm_mvp_e3_pilot.json) se vincula al contexto
por SHA-256 y a la observación por turno y offsets literales. El
[lanzador](../scripts/run_osm_development_pilot.py) recibe el handoff por
stdin y escribe la comparación por stdout. Su ayuda enumera los
manifiestos F1/F4, región, snapshot F2, reglas y anotación requeridos.

Comprobación del 27 de noviembre. Se procesaron los 50 candidatos del
E3 funcional sobre cartografía D004 en EPSG:25830. Hubo 10 soportes de
contención y 190 verificaciones indeterminadas, con 9,2 ms en la fase de
verificación, excluida la construcción del índice y la carga de
manifiestos. Se preservaron los cosenos y los 50 IDs. El brazo positivo
cambió una entrada del Top-10. El brazo de contradicciones coincidió con
él porque la anotación no habilitó ninguna contradicción explícita.
La prueba sintética del piloto verificó una penalización habilitada y
neutralidad por ausencia. Los pesos del JSON son parámetros del piloto.
La comprobación mide funcionamiento y cambios de orden, sin GT ni
estimación de mejora geográfica.

### Desglose de las 190 indeterminaciones de E3

| Afirmación y entidad | Relación | Soportes | Indeterminadas | Causa demostrable |
|---|---|---:|---:|---|
| Observador en plaza peatonal amplia | Contención, plaza genérica | 10 | 40 | Diez celdas tienen un testigo geométrico compatible con un área etiquetada como plaza. En las otras cuarenta no hubo soporte. La afirmación genérica carece de un referente único que permita declarar incompatibilidad. |
| Dos calles salen de esquinas opuestas | Conectividad entre vías y plaza | 0 | 50 | Indeterminada en la anotación, antes de la geometría. Faltan referencias inequívocas y una correspondencia entre las esquinas descritas y nodos del borde. |
| Árboles medianos cerca de fachadas | Proximidad árbol–edificio | 0 | 50 | Indeterminada antes de la geometría. Faltan entidades identificadas y banda de distancia. Altura aparente y distribución de árboles corresponden a verificación visual. |
| Ningún árbol bloquea entradas | Negación de obstrucción, árbol–entrada | 0 | 50 | Indeterminada antes de la geometría. La ausencia de un árbol inventariado no prueba que una entrada sea transitable ni que esté despejada en la vista. |

El resumen existente permite contar causas previas al verificador y
contención con y sin soporte. Carece de razones por candidato para
dividir los cuarenta casos de contención entre ausencia de etiqueta
place=square, ausencia de área, geometría inválida o falta de
intersección. Estas categorías existen en el contrato y quedan como
diagnóstico no cuantificado. Peatonalidad y anchura no se puntuaron.
La puerta de asociación para calles exige IDs y nodos compartidos.
Esa limitación de implementación es deliberada, y el snapshot además
puede omitir vías, árboles o atributos. Ninguna de estas ausencias
acredita contradicción. No se identificó un fallo de geometría en los
resultados conservados.

### Extracción F5.3 después del cierre

El [adaptador de cierre](../src/tfg_phase0/dialogue_osm_extraction.py)
prepara una sola llamada a la revisión de Qwen3-8B ya usada en el proyecto.
Reutiliza el esquema literal F5.3. El prompt conserva entidades,
relaciones, marco, negaciones e incertidumbre. Un mapa de intervalos
vincula descripciones y respuestas a sus turnos. El validador resuelve
offsets a partir de fragmentos únicos y registra IDs, texto y motivo de
admisión. Las preguntas de DialogueVPR quedan fuera del prompt.

La admisión automática inicial se limita a contención literal del
observador en una plaza o parque. Una relación ambigua, egocéntrica,
negada o que requiera un umbral o asociación sin acreditar queda
indeterminada. La deduplicación y el control de correcciones se
reutilizan de F5.3. Salida vacía, inválida o sin afirmaciones elegibles
conlleva fallback al orden CT2L. Flexible v4 conserva su ruta actual.

El primer piloto de extracción debe usar el cierre E3 funcional como
control con anotación manual y los tres originales F5.3b como controles
de fidelidad. Cada cierre obtiene una llamada independiente, con prompt
y esquema ligados al contexto, máximo de 768 tokens y cero reintentos.
Separar calidad de la extracción y cobertura OSM posterior. Contrastar
referentes, negaciones y turnos contra los literales. Exigir cero
admisiones de fragmentos ajenos o cardinalizaciones sin respaldo.
Registrar salida nativa, fallos, fallback, tokens y tiempo. Carga y
generación quedan para una operación supervisada y autorizada.

### Calibración acotada

Usar E3 como control funcional. Preseleccionar H26, H29 y H33 de
desarrollo por sus tipos de escena. Admitir cada caso únicamente si
existen ranking exhaustivo, Top-50, literal exacto y revisión de
afirmaciones para la misma sesión y galería. Una consulta sin esos
elementos queda fuera de la comparación de calidad. Mantener un control
de cobertura ausente y fallback. Fijar el listado a partir de esos
criterios antes de evaluar y conservar la cartografía y orden de entrada.

Evaluar las tres políticas del lanzador con un único valor de beta,
una puerta de cobertura y un peso de contradicción predeclarados.
Los casos con contradicción requieren referentes inequívocos, evidencia
explícita y habilitación por afirmación. Registrar por política cobertura,
soporte, contradicción, indeterminación, promociones, degradaciones,
Jaccard y cambios de Top-10, latencia y fallback. Persistir resultados
antes de que el evaluador separado calcule Recall y GeoRecall con
referencias de desarrollo admitidas. H38–H61 queda sellado. El resultado
de E3 es funcional y los parámetros siguen sin calibrar.
