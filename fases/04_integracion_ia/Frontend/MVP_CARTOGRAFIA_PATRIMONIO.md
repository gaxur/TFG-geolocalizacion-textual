# Patrimonio, alturas y ortofotografía del MVP

## Estado desplegado

El visor del MVP se abre en `http://localhost:8080/`. **Mapa** es la vista inicial. El selector **Mapa / Satélite** es independiente de **2D / 3D**. El cambio de estilo activa o desactiva una capa de la misma instancia de MapLibre y conserva centro, zoom, inclinación, orientación, selección, marcadores, celdas e historial de la sesión.

El mapa ocupa aproximadamente el 74 % del ancho en el escritorio de referencia. La cabecera única y el panel plegable separan conversación y candidatos. En móvil, el panel queda debajo del mapa y ambos tienen espacio propio. Los controles ofrecen zoom, giro, inclinación, pantalla completa, cuadrícula, edificios, estimaciones y encuadre de candidatos. El mapa normal puede abrirse leyendo el manifiesto local si la API de diálogo está caída. El modo testigo conserva su tratamiento específico para ocultar candidatos. [Interfaz, persistencia y operador supervisado](../DialogueVPR/README.md#docs-mvp_dialoguevpr)

### Cartografía vectorial y cobertura

El visor usa [MapLibre GL JS y el protocolo PMTiles](https://maplibre.org/maplibre-style-spec/sources/). Nginx sirve los archivos de `data/processed/map-assets/` desde `/map-assets/`. El conjunto procede del PBF local de OpenStreetMap fechado el 14 de octubre de 2026. Las huellas y sus partes, patios presentes en los polígonos, calles peatonales, plazas, parques y agua utilizan geometrías del extracto. La capa de detalle contiene 13.182 árboles y 83 fuentes marcados en OSM, visibles desde el zoom 16,6.

El mapa intenta `madrid-heritage.pmtiles`, después `madrid-context.pmtiles` y finalmente `madrid.pmtiles` cuando los archivos anteriores faltan. El margen vectorial pasó de 250 m a 2 km alrededor de D004. La vista inclinada usa una inclinación inicial de 48°, un máximo de 54° y un zoom mínimo de 16,25 cuando se dispone del contexto ampliado. La cámara se limita al interior de la cobertura ampliada para dejar margen alrededor del encuadre. En 2D se restablecen los límites de navegación del mapa base. Ninguno de esos ajustes amplía el catálogo de candidatos ni cambia los datos que consume la inferencia.

### Edificios y alturas

En 2D y 3D los edificios convencionales usan gris `#BFC3C8` y el patrimonio usa `#858B93`. Los contornos en planta son `#A4A9B0` y `#686E75`, respectivamente. El sombreado distingue las caras por su orientación. La procedencia de la altura sigue en la ficha y no determina el color.

El visor utiliza `fill-extrusion` en 3D y aplica estas reglas, en orden:

1. Usa el valor métrico válido de `height` o `building:height`, con una base compatible de `min_height` cuando consta. La ficha lo presenta como **altura declarada en OSM**. Su método de adquisición puede ser desconocido.
2. Usa **3 m por planta** si `building:levels:aboveground` o, en su defecto, `building:levels` da un número positivo y utilizable. La implementación acepta hasta 60 plantas y requiere que la altura resultante supere la base.
3. Usa una **altura orientativa** de **9 m** cuando faltan datos utilizables, o de **3 m** para garajes, cobertizos y cubiertas. Si hay una base positiva más alta, añade un volumen de al menos 3 m sobre esa base. Un ajuste visual estable de hasta 0,4 m separa superficies orientativas coplanares. El dato original permanece como desconocido en las teselas.

La ficha del edificio distingue los tres casos. El menú **Capas → Alturas estimadas** permite ocultar tanto las estimaciones por plantas como las orientativas. **Edificios** controla toda la capa. En el PBF auditado, la huella duplicada de la relación OSM 4545711 se representa en volumen por sus partes.

Los atributos patrimoniales permanecen consultables. La regla histórica usa `historic` con valores `building`, `castle`, `palace`, `monument`, `fort`, `city_gate` o `manor`, `building=historic|castle|palace`, o un valor afirmativo en `heritage` o `heritage:operator`. Una parte íntegramente contenida en una huella etiquetada puede heredar el atributo. La categoría religiosa por sí sola no activa la regla.

| Ámbito | Geometría | Total | Patrimoniales | Altura explícita válida OSM | Estimación a partir de plantas | Sin altura utilizable en origen |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D004 + 250 m | Edificios | 3.517 | 32 | 6 | 735 | 2.776 |
| D004 + 250 m | Partes | 2.510 | 98 | 105 | 2.346 | 59 |
| D004 + 2 km | Edificios | 19.212 | 82 | 30 | 4.201 | 14.981 |
| D004 + 2 km | Partes | 11.908 | 219 | 303 | 11.316 | 289 |

El PMTiles anterior ya exportaba alturas válidas, sus fuentes, bases, plantas y `building:part` cuando existían. En el PBF del ámbito de 250 m figuraban `building:min_level` en 1 edificio y 122 partes, `roof:height` en 43 partes, `roof:levels` en 182 edificios y 14 partes y `roof:shape` en 20 edificios y 152 partes. `min_height` figuraba en 53 partes. El PMTiles de presentación conserva las etiquetas originales también bajo `tag:*`, junto con `height_provenance`. El [JSON de procedencia](../../../data/processed/map-assets/madrid-heritage.pmtiles.provenance.json) recoge todos los recuentos.

## Vista Satélite de Centro y Retiro

El perfil ampliado carga `madrid-centro-pnoa-2023-hd.pmtiles` y
`madrid-retiro-pnoa-2023-hd.pmtiles`, ambos derivados de PNOA 2023
y servidos localmente. La cobertura vectorial de contexto comprende
las dos zonas. Sus extrusiones se basan en atributos OSM del PBF
regional y la selección aérea usa una capa ráster independiente.
[Inventario, fechas y huellas](../../02_cartografia_osm/Preparacion/README.md#fuentes-en-la-ampliación-centroretiro) ·
[Implementación del mapa](../../../frontend/src/dialogue-map.js).

## Obtención de la vista Satélite histórica de D004

La imagen es una ortofoto aérea oficial de **PNOA 2023** para Madrid. Se solicitó el mismo recorte de aproximadamente **4,4 km²** mediante [el WMS anual del IGN](https://pnoa.ign.es/web/portal/pnoa-imagen/visualizadores-y-servicios-web). El GSD nativo indicado en el catálogo para Madrid es de 25 cm. La versión almacenada inicialmente era un JPEG de 3.072 × 2.790 de unos 0,72 m/píxel y 3,10 MB. La versión actual alcanza **0,331 m/píxel** en el recorte. [Estado PNOA Madrid](https://pnoa.ign.es/pnoa-imagen/estado-del-proyecto) · [Condiciones IGN](https://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf)

| Dato | Valor efectivo |
| --- | --- |
| API y versión | WMS 1.3.0, operación `GetMap`, en `https://www.ign.es/wms/pnoa-historico` |
| Parámetros | `LAYERS=PNOA2023`, `CRS=EPSG:3857`, `FORMAT=image/jpeg` |
| Límites geográficos | Oeste −3,717°, sur 40,407°, este −3,691°, norte 40,425° |
| Descarga de preparación | Cuatro cuadrantes de 3.328 × 3.026 píxeles, 10,58 MB en total |
| Producto local | `madrid-pnoa-2023-hd.pmtiles`, 538 teselas WebP de 512 píxeles, niveles 14–18, 34,65 MB |
| Licencia y crédito | CC BY 4.0. Obra derivada de PNOA 2023 CC BY 4.0 scne.es |

[El script de alta resolución](../../../fases/02_cartografia_osm/Preparacion/scripts/prepare_madrid_pnoa_hd.py) calcula el BBOX de cada cuadrante en Web Mercator, valida la respuesta JPEG y limita cada descarga a 6 MiB. Forma un mosaico local, lo recorta a la cuadrícula de teselas, conserva transparencia fuera de los límites y guarda las teselas y sus niveles de vista general en PMTiles. [El manifiesto](../../../data/processed/map-assets/madrid-pnoa-2023-hd.json) conserva las cuatro URL de petición, tamaños, resoluciones y hashes SHA-256. La descarga ocurre durante la preparación; una vez instalados los archivos, el navegador recibe únicamente recursos del MVP.

MapLibre usa una fuente ráster para el PMTiles HD. El visor toma el JPEG anterior como respaldo cuando el HD no está disponible, mediante una fuente de imagen georreferenciada. Fuera del recorte queda visible la cartografía vectorial. La capa aérea queda bajo las extrusiones y sobre el mapa base, con las etiquetas y candidatos visibles. El recorte no amplía la cobertura al Retiro. Para una ampliación futura se puede recortar otro WMS o un COG a la región elegida y empaquetarlo con la misma técnica. [Ortofoto municipal de 2023](https://datos.madrid.es/dataset/300740-0-ortofoto-cubierta-mosaico)

## APIs y entrega al navegador

| Solicitud | Función |
| --- | --- |
| `GetMap` del IGN | Descarga los cuatro bloques de la ortofoto HD durante la preparación offline del recurso. No requiere token. |
| `GET /map-assets/map-assets.json` | Declara la región, capas esperadas y catálogos de geometrías. |
| `GET /map-assets/cells-50m.geojson` y `cells-25m.geojson` | Entregan los polígonos de las celdas. El visor cruza los identificadores del ranking con esas geometrías. |
| `HEAD /map-assets/*.pmtiles` y `GET` con `Range` | Comprueban el tamaño y leen porciones del PMTiles vectorial o aéreo. Nginx responde con `206 Partial Content` y `Content-Range` para rangos válidos. |
| `GET /map-assets/madrid-pnoa-2023-hd.json` | Entrega procedencia, cobertura, tamaño y resolución del archivo aéreo. |
| `GET /api/v1/dialogue/settings` | Indica si el diálogo está disponible y si el origen es simulado o supervisado. |
| `GET /api/v1/dialogue/sessions/{id}` y `GET /api/v1/dialogue/sessions/{id}/events` | Entregan el estado público de la sesión y sus transiciones SSE. El visor actualiza el ranking y los marcadores al avanzar la revisión. |
| `GET /api/v1/health/ready` | Comprueba la disponibilidad del servicio. |

Las rutas para crear sesiones, enviar respuestas, finalizar, cancelar y consultar evidencia visual autorizada se describen en la [referencia de la API de diálogo](../DialogueVPR/README.md#docs-mvp_dialoguevpr-api-y-navegador).

## Fuentes para mejorar las alturas

| Fuente pública | Cobertura, propiedades y formato | Coste y vía local |
| --- | --- | --- |
| Catastro INSPIRE Buildings | Madrid por WFS y ATOM municipal. El GML 2D extendido incluye huellas, partes y `numberOfFloorsAboveGround` cuando consta. La documentación no acredita una cota métrica generalizada. La resolución y precisión de una altura de tejado no aplican al atributo de plantas. | Acceso público bajo licencia INSPIRE propia, con cita al Catastro y condiciones de reutilización. Usar WFS acotado y medir el volumen antes de elegir un ZIP municipal. Cruce espacial de huellas con revisión para divisiones distintas. Complejidad media. Publicar atributos derivados en MVT/PMTiles. [Servicios y licencia](https://www.catastro.hacienda.gob.es/webinspire/index.html) · [Datos de edificios](https://www.catastro.hacienda.gob.es/webinspire/documentos/Conjuntos%20de%20datos.pdf) |
| PNOA LiDAR, tercera cobertura | La tabla oficial registra vuelo madrileño marzo–mayo de 2024 y nube NPC02 publicada. Especificación general: 5 puntos/m² mínimos, RMSE Z ≤10 cm y precisión planimétrica estimada ≤25 cm. La clasificación distingue suelo y edificios. Ficheros de 1 km² y formato LAS 1.4, distribuido según catálogo. La precisión de la nube no certifica una altura por huella. | Descarga pública bajo condiciones IGN compatibles con CC BY 4.0. Un área de 4,5 km² representa al menos unas 22,5 millones de muestras a la densidad nominal. El tamaño comprimido exacto depende de los ficheros que intersectan la zona. Recorte, clasificación y percentiles por huella producen atributos locales para PMTiles. Complejidad alta. [Estado Madrid](https://pnoa.ign.es/web/portal/pnoa-lidar/tercera-cobertura) · [Especificaciones](https://pnoa.ign.es/web/portal/pnoa-lidar/especificaciones-tecnicas) · [Productos](https://pnoa.ign.es/pnoa-lidar/productos-a-descarga) |
| MDT y MDS del CNIG | COG de 0,5 m para tercera cobertura y alternativas de 2 m de segunda cobertura. El catálogo publicó MDS provisional de Madrid. Para el par se deben confirmar intersección, versión y campaña de cada fichero sobre D004. El RMSE Z de la malla de tercera cobertura es ≤15 cm según especificación general. | Licencia IGN compatible con CC BY 4.0. Dos recortes float32 de 4,5 km² a 0,5 m ocuparían unos 144 MB sin comprimir, antes de incluir márgenes o teselas completas. Alinear rejillas, calcular MDS−MDT y filtrar patios, arbolado y bordes. La altura resultante es calculada. Complejidad media. [Modelos CNIG](https://centrodedescargas.cnig.es/CentroDescargas/modelos-digitales-elevaciones) · [MDS publicado en Madrid](https://centrodedescargas.cnig.es/CentroDescargas/novedades?codSerie=MDS50) |
| Ayuntamiento de Madrid | MDS fotogramétrico urbano de 2023, con teselas COG de 1 km² y malla de 10 cm o mosaico COG a 1 m. El catálogo publica el paso de malla, sin una precisión vertical aplicable directamente a la altura de cada edificio. El Geoportal publica ámbitos y mallas para verificar el recorte. | CC BY 4.0 y acceso público. A 10 cm un recorte de 4,5 km² sería de unos 1,8 GB sin comprimir para una banda float32. El mosaico a 1 m reduciría ese volumen a 18 MB sin comprimir. Necesita MDT compatible. Ese piloto es más sencillo que reconstruir una malla de ciudad. [MDS municipal](https://datos.madrid.es/dataset/300731-0-cartografia-elevaciones-mds) · [Geoportal](https://geoportal.madrid.es/) |

Los volúmenes anteriores son presupuestos teóricos, no tamaños descargados. La propuesta pendiente de aprobación es delimitar un solo cuadrante de D004 y comprobar si hay un par MDT/MDS de la misma campaña con acceso por rangos. Calcular la mediana y un percentil alto de las alturas relativas dentro de cada huella erosionada, guardar fecha, método, cobertura y calidad, y comparar con una muestra de alturas explícitas. Los metadatos distinguirían mediciones validadas, alturas registradas, alturas calculadas, estimaciones por plantas y alturas desconocidas. El MVP conserva por ahora las categorías OSM, plantas y desconocida.

## Límites del 3D y despliegue

Un mapa inclinado proyecta capas planas. `fill-extrusion` levanta polígonos verticales con su base y altura. La ortofoto aporta el aspecto aéreo sobre el suelo y esas extrusiones conservan las superficies grises. Fachadas texturizadas, vegetación volumétrica y tejados detallados requieren geometría o imágenes oblicuas adecuadas, sus licencias y una malla procesada. CityGML y CityJSON permiten intercambiar modelos semánticos y 3D Tiles distribuir mallas texturizadas o nubes. CesiumJS podría servir como visor de un futuro conjunto autorizado. En esta fase se mantiene MapLibre y el suelo sigue plano. [Capas MapLibre](https://maplibre.org/maplibre-style-spec/layers/) · [CityGML](https://www.ogc.org/standards/citygml/) · [CityJSON](https://www.ogc.org/standards/cityjson/) · [3D Tiles](https://www.ogc.org/standards/3dtiles/) · [CesiumJS](https://cesium.com/platform/cesiumjs/)

### Reproducción y validación

Los scripts escriben archivos derivados bajo `data/processed/map-assets/` y requieren un destino sin los artefactos que van a generar. Conserva los archivos publicados al preparar una nueva versión. Las galerías F1 y el PBF original quedan separados.

| Script o archivo | Función |
| --- | --- |
| [`fases/02_cartografia_osm/Preparacion/scripts/build_madrid_patrimonio.py`](../../../fases/02_cartografia_osm/Preparacion/scripts/build_madrid_patrimonio.py) | Reutiliza el generador PMTiles del checkout hermano `TFG-geolocalizacion-textual-maplibre-pgx`, recupera etiquetas del PBF local y crea el PMTiles de presentación y su auditoría. Usa el entorno cartográfico con Osmium, Shapely, Mercantile, los codificadores MVT y PMTiles. |
| [`fases/02_cartografia_osm/Preparacion/scripts/prepare_madrid_pnoa_hd.py`](../../../fases/02_cartografia_osm/Preparacion/scripts/prepare_madrid_pnoa_hd.py) | Prepara la ortofoto actual con Python, Mercantile, Pillow y PMTiles. Ejecutar `python scripts/prepare_madrid_pnoa_hd.py` con esos paquetes disponibles. |
| [`fases/02_cartografia_osm/Preparacion/scripts/prepare_madrid_pnoa.py`](../../../fases/02_cartografia_osm/Preparacion/scripts/prepare_madrid_pnoa.py) | Genera el JPEG de respaldo y su manifiesto con la biblioteca estándar de Python. |
| [`dialogue-map.js`](../../../frontend/src/dialogue-map.js) y [`dialogue-session.js`](../../../frontend/src/dialogue-session.js) | Cargan fuentes y estilos, calculan el volumen representado y sincronizan mapa, controles y sesión. |
| [`nginx.conf`](../../../frontend/nginx.conf), [`vite.config.js`](../../../frontend/vite.config.js) y [`compose.mvp.yaml`](../../../compose.mvp.yaml) | Sirven los recursos locales, incluidas peticiones HTTP Range, en producción y en vista previa. Compose usa un montaje de solo lectura para la cartografía. |
| [`browser-dialogue-check.mjs`](../../../frontend/scripts/browser-dialogue-check.mjs) | Comprueba el visor en Chromium. La prueba con `MVP_MAP_ONLY=true` consulta el despliegue sin crear sesiones. |

En el proyecto Compose existente, el operador supervisado del host permanece activo. Se reconstruye y recrea solo Nginx con el frontend nuevo mediante el socket del operador y el montaje de la cartografía:

```bash
export ATLAS_MVP_MODE=real MVP_API_REPLICAS=0 MVP_BIND_HOST=127.0.0.1 MVP_HTTP_PORT=8080
export MVP_FRONTEND_IMAGE=atlas-dialogue-frontend:vegetation MVP_FRONTEND_CONTAINER_NAME=atlas-dialogue-real-web
docker compose -p atlas-dialogue-real -f compose.mvp.yaml config --quiet
docker compose -p atlas-dialogue-real -f compose.mvp.yaml build frontend
docker compose -p atlas-dialogue-real -f compose.mvp.yaml up -d --no-deps --force-recreate frontend
curl -fsS http://localhost:8080/api/v1/health/ready
curl -fsSI -H 'Range: bytes=0-127' http://localhost:8080/map-assets/madrid-pnoa-2023-hd.pmtiles
```

La entrega de la ortofoto HD pasó 10 pruebas JavaScript, el build de Vite y la prueba de lectura de Chromium con SwiftShader. Se verificaron las cuatro combinaciones del mapa, la lectura por rangos de la ortofoto HD, la rotación y los volúmenes estimados. El recorrido de conversación E0–E3 y la conservación de la selección al cambiar de estilo se validaron con sesiones simuladas en la fase de integración de Satélite. En el último redespliegue se comprobaron los hashes de las sesiones y expedientes, con cero inferencias reales y cero cargas de modelos.

Capturas anteriores al cambio patrimonial (captura local en `frontend/test-results/dialogue-patrimonio/before/`) · Satélite HD en 2D (captura local en `frontend/test-results/dialogue-ortofoto-hd/15-ortofoto-2d.png`) · Satélite HD en 3D (captura local en `frontend/test-results/dialogue-ortofoto-hd/14-ortofoto-3d.png`) · Detalle de la nueva ortofoto (captura local en `frontend/test-results/dialogue-ortofoto-hd/16-satelite-detalle.png`)

## Vegetación 2D y 3D

El archivo `madrid-vegetation.pmtiles` es independiente del mapa vectorial
y del catálogo de candidatos. [build_madrid_vegetacion.py](../../../fases/02_cartografia_osm/Preparacion/scripts/build_madrid_vegetacion.py)
lo genera del mismo PBF local mediante el entorno cartográfico existente.
Las posiciones de los árboles proceden de nodos OSM. Las alineaciones se
dibujan sobre las líneas que registra OSM. El visor usa los polígonos
vectoriales originales para parques, jardines, césped, zonas arboladas,
caminos y estanques, junto con las fuentes y los detalles existentes.

### Auditoría del margen de 2 km

| Dato del PBF | Registros dentro del contexto |
| --- | ---: |
| Árboles individuales `natural=tree` | 13.182 |
| Alineaciones `natural=tree_row` | 209 |
| Alturas declaradas utilizables | 102 |
| Diámetros de copa declarados utilizables | 15 |
| Árboles con ambas dimensiones | 15 |
| `species` / `leaf_type` / `leaf_cycle` | 234 / 1.420 / 283 |
| `genus` / `circumference` | 165 / 59 |
| `leisure=park` / `leisure=garden` | 210 / 870 |
| `landuse=grass` / `natural=grassland` | 700 / 2 |
| `natural=wood` / `landuse=forest` / `natural=scrub` | 2 / 14 / 60 |

El PMTiles patrimonial anterior ya contenía las superficies verdes y
los centros de los árboles como puntos, con clase e identificador. La
fuente nueva conserva además las alineaciones, las dimensiones declaradas
y las etiquetas botánicas de la tabla. Las áreas por categoría pueden
solaparse. [Auditoría y procedencia local](../../../data/processed/map-assets/madrid-vegetation.json)

Se verificó que la geometría OSM del **Parque del Retiro** (relación
13616929, aproximadamente 1,18 km²) está íntegramente comprendida en
el contexto vectorial. El extracto registra **369 árboles individuales**
dentro de ese polígono. Esa cifra describe la cobertura del inventario
OSM. Las zonas sin puntos conservan sus superficies verdes y caminos.
La cobertura del recorte aéreo PNOA y la región científica D004
permanecen como en la entrega anterior.

### Representación y rendimiento

En 2D se usan símbolos de copa discretos y tonos distintos para parques,
jardines, césped, bosque y matorral. En 3D MapLibre representa cada árbol
con un tronco marrón y dos niveles de copa verde. Se eligieron extrusiones
poligonales de pocos vértices, agregadas por tesela, con un gradiente
vertical. El visor usa la implementación existente de MapLibre, sin
modelos GLB por árbol ni texturas adicionales. [Especificación de la capa de extrusión](https://maplibre.org/maplibre-style-spec/layers/#fill-extrusion)

La altura y el diámetro de copa se toman por separado del dato declarado
en OSM cuando son numéricos, positivos y plausibles para el icono. Las
dimensiones ausentes se muestran de forma simbólica, con 7 m de altura
y 4,5 m de diámetro de copa. Al pulsar un árbol, la ficha distingue
posición registrada, altura declarada o simbólica y diámetro declarado o
simbólico. La forma de copa y el tronco son símbolos del visor.

Desde el zoom 16,2 se dibujan los detalles de árbol y, en 3D, el usuario
puede desactivar el volumen mediante **Capas → Vegetación 3D**. Esta
preferencia se mantiene al cambiar de dimensión o fondo durante la sesión.
La fuente ocupa 1,32 MB y sus teselas de niveles 16 y 17 se consultan
por rangos según el encuadre. Los datos cartográficos, candidatos y
edificios quedan en sus propias capas. En el interior de la cobertura se
conservan el centro y el zoom al cambiar de dimensión. El visor acerca
las vistas por debajo de 16,25 al activar el 3D y puede desplazar el
centro cerca de un borde para proteger la cobertura de la vista inclinada.

### Código que genera y dibuja los volúmenes en 3D

**Generación de las piezas del árbol.** El proceso Python toma el punto
proyectado del nodo OSM. Con el diámetro de copa calcula tres polígonos
octogonales, uno para el tronco y dos para la copa. Cada pieza guarda
`base` y `top` en metros respecto al suelo. Después
`build_mvt_tiles()` codifica las geometrías en teselas MVT y
`Writer.write_tile()` las empaqueta en `madrid-vegetation.pmtiles`.
[Geometría de los árboles](../../../fases/02_cartografia_osm/Preparacion/scripts/build_madrid_vegetacion.py#L48-L84) · [Empaquetado de las teselas](../../../fases/02_cartografia_osm/Preparacion/scripts/build_madrid_vegetacion.py#L152-L175)

```python
for part, radius, floor, top in (
    ("trunk", max(.16, min(.5, diameter * .065)), 0, .38),
    ("crown", diameter / 2, .35, .79),
    ("top", diameter * .34, .79, 1),
):
    geometry = point.buffer(radius, quad_segs=2)
    if not inside.covers(geometry):
        geometry = geometry.intersection(coverage)
    feature("node", node.id, "tree_volume", geometry,
            {"part": part, "base": round(height * floor, 3), "top": round(height * top, 3)})
```

**Carga y extrusión en MapLibre.** `addProtocol('pmtiles', protocol.tile)`
registra el acceso a los archivos PMTiles. `loadVegetation()` valida el
manifiesto y la cabecera del archivo antes de devolver la URL
`pmtiles://…`. Al cargar el estilo, `addVegetationLayers(map, vegetation)`
registra la fuente vectorial y crea una capa `fill-extrusion` para cada
pieza. El filtro `part` selecciona el tronco o el tramo de copa y las
expresiones `['get', 'base']` y `['get', 'top']` leen las cotas de cada
polígono. Los volúmenes se dibujan desde el zoom 16,2.
[Registro del protocolo](../../../frontend/src/dialogue-map.js#L51-L56) · [Fuente y capas](../../../frontend/src/dialogue-map.js#L353-L395) · [Invocación al cargar el estilo](../../../frontend/src/dialogue-map.js#L770-L783)

```js
map.addSource(VEGETATION, { type: 'vector', url, minzoom: 16, maxzoom: 17 });
// Aquí también se registran las capas de puntos y alineaciones.
for (const [id, part, color] of TREE_VOLUMES) {
  map.addLayer({
    id, type: 'fill-extrusion', source: VEGETATION, 'source-layer': 'tree_volume', minzoom: TREE_DETAIL_ZOOM,
    filter: ['==', ['get', 'part'], part], layout: { visibility: 'none' },
    paint: {
      'fill-extrusion-color': color, 'fill-extrusion-base': ['get', 'base'],
      'fill-extrusion-height': ['get', 'top'], 'fill-extrusion-vertical-gradient': true,
    },
  }, before);
}
```

**Activación desde el visor.** `setMode()` inclina la cámara y llama a
`applyCurrentData()`, que alterna los símbolos de árbol en 2D y los
volúmenes en 3D. El botón **Retiro** y `?vista=retiro` invocan
`showRetiro()`. Esta función activa la vegetación y pasa el encuadre fijo
a `selectViewport('3d', RETIRO_VIEW)`, que llama a `map.setMode()`.
[Visibilidad de las capas](../../../frontend/src/dialogue-map.js#L837-L842) · [Cambio de modo](../../../frontend/src/dialogue-map.js#L968-L1007) · [Acceso al Retiro](../../../frontend/src/dialogue-session.js#L528-L547)

```js
if (vegetation) {
  map.setLayoutProperty(TREE_POINTS, 'visibility', current.mode === '2d' ? 'visible' : 'none');
  for (const [id] of TREE_VOLUMES) {
    map.setLayoutProperty(id, 'visibility', current.mode === '3d' && current.vegetationVisible ? 'visible' : 'none');
  }
}
```

**Extrusión de edificios.** Los edificios usan otras capas
`fill-extrusion` sobre la fuente vectorial `madrid-local`. El visor
registra capas separadas para alturas explícitas y estimadas. La
expresión `top` usa la altura declarada o, en la capa estimada, los
niveles disponibles o el valor por tipo de edificio. `floor` fija la
cota inferior. [Cálculo de alturas y registro de capas](../../../frontend/src/dialogue-map.js#L181-L203)

```js
map.addLayer({
  id, filter, type: 'fill-extrusion', source: 'madrid-local',
  'source-layer': 'building', minzoom: 14, layout: { visibility: 'none' },
  paint: {
    'fill-extrusion-color': buildingColor, 'fill-extrusion-height': top,
    'fill-extrusion-base': floor, 'fill-extrusion-opacity': 1, 'fill-extrusion-vertical-gradient': true,
  },
});
```

### Verificación en Chromium

El botón **Retiro** abre el parque en 3D con la capa de árboles activada
y el fondo vectorial. El enlace directo para repetir el encuadre es
[`http://localhost:8080/?vista=retiro`](http://localhost:8080/?vista=retiro).
El encuadre es un acceso del visor y deja la sesión, el ranking y el
catálogo científico en su estado previo.
Captura de Chromium del acceso Retiro (captura local en `frontend/test-results/dialogue-vegetacion/retiro/24-acceso-retiro-3d.png`)

En el Retiro, Chromium dibujó 161 árboles OSM en el encuadre 3D de
prueba. Durante un giro breve de esa vista, Chromium con SwiftShader
registró aproximadamente **28 FPS con árboles y 33 FPS con la capa 3D
desactivada**. Es una muestra puntual con renderizado por software.
También se verificaron la ortofoto con árboles 3D, el selector de capas y
la selección de candidatos en una sesión simulada. El despliegue del
frontend respondió con HTTP 200 y sirvió la vegetación por rangos con
HTTP 206.

Antes, Retiro en 3D (captura local en `frontend/test-results/dialogue-vegetacion/before/21-retiro-3d.png`)
· Después, Retiro en 2D (captura local en `frontend/test-results/dialogue-vegetacion/after/20-retiro-2d.png`)
· Después, Retiro en 3D (captura local en `frontend/test-results/dialogue-vegetacion/after/21-retiro-3d.png`)
· Vegetación sobre ortofoto (captura local en `frontend/test-results/dialogue-vegetacion/after/22-vegetacion-ortofoto-3d.png`)
· Candidatos y vegetación, sesión simulada (captura local en `frontend/test-results/dialogue-vegetacion/simulation/23-candidatos-y-vegetacion.png`)
