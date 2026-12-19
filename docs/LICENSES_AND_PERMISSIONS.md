# Licencias y permisos de software y datos

## Fotografías abiertas para la preselección

**19 de diciembre de 2026 · Revisión privada.** Conservar en custodia autor, procedencia, versión, original, atribución, licencia, cambios y alcance autorizado. Las licencias abiertas cubren la copia y el uso conforme a sus términos. La [guía de Creative Commons sobre IA](https://creativecommons.org/cc-license-guidance/) explica su alcance en materia de derechos de autor. Revisar por separado derechos de terceros, privacidad, acceso, tratamiento por el proveedor y publicación. La revisión de miniaturas públicas no habilita automáticamente la transferencia de originales.

- [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). Usar la ficha y licencia exactas y respetar las [pautas de la API](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines). Se conservan atribuciones también para CC0. Respetar los avisos y el crédito de CC BY y CC BY-SA e indicar modificaciones. La distribución de adaptaciones bajo CC BY-SA exige respetar CompartirIgual.
- [Panoramax](https://docs.panoramax.fr/how-to-contribute/use-panoramax/) y [OSM España](https://openstreetmap.es/blog/2026/panoramax-espana/). Verificar por registro la instancia, productor, secuencia, licencia y transformaciones de la versión pública. En las tomas examinadas figura [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es). Comprobar posibles cargas cruzadas.
- [KartaView](https://kartaview.org/terms). Las condiciones para imágenes remiten a CC BY-SA 4.0 y al crédito «© Grab and KartaView Contributors». No se incorporaron imágenes ante la restricción del acceso consultado.

## Recepción remota de referencias del 19 de diciembre de 2026

La [guía privada de recogida](../fases/05_experimentos/Evaluacion_factorial/RECOGIDA_TITULAR.md) separa autorización para el TFG, tratamiento con el proveedor y publicación. Conservar autor, archivo y versión, fecha, origen, licencia o permiso, atribución, cambios y alcance. Revisar privacidad de terceros antes del tratamiento. Para colaboradores se proporciona un texto de solicitud que requiere contestación efectiva. La selección de una opción en el libro no acredita derechos de terceros.

[Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) exige comprobar el archivo concreto. La [ayuda de Mapillary](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data) enlaza [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es). Su [página de términos](https://www.mapillary.com/terms) pidió autenticación. La confirmación del piloto previo no concede por sí sola el nuevo uso. No se descargaron imágenes. Las [directrices de Google](https://about.google/brand-resource-center/products-and-services/geo-guidelines/) y la [política de la API](https://developers.google.com/maps/documentation/streetview/policies) fundamentan la exclusión de Street View de esta recogida. La detección por cadenas es una alerta auxiliar. Custodia debe revisar la procedencia real.

## Matriz de auditoría (actualizada: 19 de octubre de 2026)

Esta matriz distingue usar, modificar, almacenar, generar derivados, publicar
y redistribuir. Una URL pública o un checkpoint descargable no implica que
todas esas acciones estén autorizadas.

| Recurso | Fuente oficial | Uso | Licencia | Datos/pesos | Redistribución | Estado | Acción pendiente |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Datos OSM | [OpenStreetMap](https://www.openstreetmap.org/copyright) | Catálogo, filtros y derivados geográficos | ODbL 1.0, con atribución | Almacenables; registrar snapshot y procedencia | Condicionada por ODbL y tipo de obra/base derivada | PERMITIDO CON CONDICIONES | Revisar obligaciones del artefacto concreto publicado. |
| Geofabrik Madrid PBF | [Geofabrik Downloads](https://download.geofabrik.de/europe/spain/madrid.html) | Fuente local de render F4 | Datos OSM bajo ODbL 1.0 | Almacenado localmente con fecha, tamaño y SHA-256 | Condicionada por ODbL | PERMITIDO CON CONDICIONES | Mantener atribución y revisar antes de distribuir el PBF o derivados. |
| OpenStreetMap Carto | [Repositorio oficial](https://github.com/openstreetmap-carto/openstreetmap-carto) | Estilo cartográfico F4 | CC0 1.0, incluido el diseño cartográfico | Clon externo y XML compilado locales | Permitida por CC0; los datos y assets conservan sus licencias | PERMITIDO CON CONDICIONES | Fijar v5.9.0, registrar parche tipográfico y assets. |
| MapLibre GL JS | [Repositorio oficial](https://github.com/maplibre/maplibre-gl-js) | Renderer cartográfico local del frontend | BSD-3-Clause | Paquete NPM `maplibre-gl@6.16.0` fijado en `frontend/package-lock.json` | Sí, conservando copyright, condiciones y disclaimer | IMPLEMENTADO | Comprobar cambios de licencia al actualizar major. |
| PMTiles JavaScript | [Repositorio oficial](https://github.com/protomaps/PMTiles) | Lectura browser de archivos PMTiles mediante HTTP Range | BSD-3-Clause | Paquete NPM `pmtiles@4.5.0` fijado en `frontend/package-lock.json`; archive local `madrid.pmtiles`, SHA-256 `b267ebc4bb8de10e0ec0c7e6ba024793cb5ce0bc11dfb951cd6d9fe25541e093` | El software puede redistribuirse con avisos; la base derivada conserva obligaciones ODbL | IMPLEMENTADO; ARCHIVE OSM LOCAL | Revisar el paquete derivado y la atribución antes de distribuir datos o archive. |
| Perfil `madrid-osm-explicit-height-v1` | Código propio `fases/02_cartografia_osm/Preparacion/madrid_osm_cartography.py` y `fases/02_cartografia_osm/Preparacion/scripts/build_madrid_pmtiles.py` | Teselas MVT/PMTiles locales; alturas únicamente desde tags OSM numéricos explícitos | Código propio, licencia de redistribución del repositorio no declarada; datos derivados OSM ODbL 1.0 | Archive local `data/processed/map-assets/madrid.pmtiles` y provenance sidecar; hashes, capas y extensión registrados | Uso local académico con atribución; redistribución del archive no aprobada hasta revisar obligaciones ODbL del paquete | IMPLEMENTADO PARA USO LOCAL CON CONDICIONES | Mantener provenance/attribution y revisar el archive concreto antes de publicarlo. |
| Preparación cartográfica Python | PyOsmium, Shapely, NumPy, mapbox-vector-tile, PMTiles y Mercantile | Auditoría PBF y generación MVT offline en venv aislado | PyOsmium BSD-2-Clause; Shapely BSD-3-Clause; NumPy BSD-3-Clause/0BSD/MIT/Zlib/CC0; encoder MVT MIT; PMTiles Python BSD-3-Clause; Mercantile BSD | Versiones fijadas en `requirements-cartography.txt`; no pertenecen a la imagen del MVP | Conforme a licencias de paquetes; no extiende derechos sobre los datos OSM | IMPLEMENTADO PARA PREPARACIÓN LOCAL | Conservar el lock y las licencias de terceros al reproducir o redistribuir herramientas. |
| Mapnik | [Repositorio oficial](https://github.com/mapnik/mapnik) | Motor de render F4 | LGPL-2.1 | Dependencia del contenedor ARM64 | Conforme a LGPL-2.1 | PERMITIDO CON CONDICIONES | Conservar versión e imagen efectiva. |
| Fuentes Noto/Hanazono/DejaVu | Paquetes Ubuntu 24.04 | Etiquetas del estilo F4 | Licencias por paquete/archivo, incluidas OFL y licencia DejaVu | Copias locales dentro del entorno de render | No redistribuir el conjunto sin revisar avisos individuales | PERMITIDO PARA USO INTERNO CON CONDICIONES | Conservar hashes; revisión específica antes de publicar el bundle visual. |
| `osm-polygon-features` | [Repositorio upstream](https://github.com/tyrasd/osm-polygon-features) | Reglas offline para interpretar closed ways en F3 | CC0-1.0 | Copia exacta de `polygon-features.json` v0.9.2 permitida | Permitida por CC0-1.0 | PERMITIDO | Conservar commit, hash, licencia y procedencia; no presentar la tabla como norma oficial de OSM. |
| NumPy / Shapely / GEOS | [NumPy](https://numpy.org/), [Shapely](https://github.com/shapely/shapely) y [GEOS](https://libgeos.org/) | Normalización geométrica F3 | NumPy y Shapely: BSD-3-Clause; GEOS: LGPL-2.1-or-later | Bibliotecas locales; sin datos ni pesos | Conforme a las licencias incluidas en las distribuciones | PERMITIDO CON CONDICIONES | Fijar NumPy 2.5.4, Shapely 2.1.2 y registrar GEOS 3.13.1 empaquetado en el wheel. |
| Overpass API | [Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API) | Adquisición/adaptación de OSM | Datos devueltos bajo ODbL; servicio sujeto a política de uso | Cache local razonable y reproducible | Datos según ODbL; no se redistribuye el servicio | PERMITIDO CON CONDICIONES | Respetar límites del endpoint y atribuir OSM. |
| Wikidata | [Wikidata](https://www.wikidata.org/wiki/Wikidata:Copyright) | Enriquecimiento opcional | CC0 para datos estructurados | Almacenables; revisar fuentes enlazadas | Posible para CC0 | PERMITIDO CON CONDICIONES | Mantener procedencia y revisar contenido externo. |
| Código GOTPR | [GitHub](https://github.com/donghwijung/GOTPR) | Extensión de retrieval por grafos | MIT | No cubre automáticamente pesos/datasets | Sí para código, conservando aviso MIT | PERMITIDO CON CONDICIONES | Auditar cada artefacto no incluido en MIT. |
| Checkpoints/datos GOTPR | Recursos enlazados por GOTPR | Extensión GOTPR | No determinada por MIT | Uso, almacenamiento y derivados no confirmados | No redistribuir por defecto | NO CONFIRMADO | Obtener licencia/autorización específica. |
| Código CVG-Text | [GitHub](https://github.com/yejy53/CVG-Text) | Recuperador del MVP mediante wrappers | No localizada | No aplica a datos/pesos | No copiar/modificar/publicar sin permiso | PENDIENTE DE AUTORES | Resolver D016. |
| Checkpoints/dataset CVG-Text | [Hugging Face](https://huggingface.co/CVG-Text/CrossText2Loc) y recursos oficiales | Inferencia CrossText2Loc | No confirmada | Uso y embeddings pendientes | No redistribuir por defecto | PENDIENTE DE AUTORES | Resolver D013 y D016. |
| Código GeoBridge | [GitHub](https://github.com/MiliLab/GeoBridge) | Extensión opcional | No localizada | No cubre pesos/datos | No copiar o publicar adaptación | PENDIENTE DE AUTORES | Resolver D038. |
| Checkpoint GeoBridge | [Hugging Face](https://huggingface.co/Son12s/GeoBridge) | Inferencia opcional | No declarada | `best_net.pth`, 6,87 GB; uso/derivados no confirmados | No redistribuir | PENDIENTE DE AUTORES | Confirmar uso académico y embeddings. |
| GeoLoc | [Hugging Face](https://huggingface.co/datasets/Son12s/GeoLoc) | Datos de referencia de GeoBridge | Paper anuncia CC BY-NC-SA 4.0; release sin card/licencia | Dos RAR *drone*; no vistas de Google | No asumir hasta delimitar cobertura y atribución | PENDIENTE DE AUTORES | Confirmar alcance de licencia por archivo. |
| OpenAerialMap | [OAM](https://openaerialmap.org/legal/) | Posible fuente *drone*/aérea | CC BY 4.0 | Descarga/procesamiento con atribución | Sí, cumpliendo CC BY 4.0 | PERMITIDO CON CONDICIONES | Conservar titular, fuente y metadata por imagen. |
| IGN/CNIG PNOA WMTS | [Capabilities oficial](https://www.ign.es/wmts/pnoa-ma?SERVICE=WMTS&REQUEST=GetCapabilities) | Propuesta de fondo aéreo local para MapLibre | El capabilities declara CC BY 4.0 `scne.es` y sin tasas | No se descargaron teselas; el mosaico combina fechas y resoluciones de 25/50 cm | Caché y PMTiles derivados pendientes de revisión específica | VIABLE COMO PROPUESTA; NO INTEGRADO | Resolver D015, atribución completa, fecha/resolución D004 y condiciones de almacenamiento/redistribución antes de adquirir. |
| Wikimedia Commons | [Commons](https://commons.wikimedia.org/) | Fuente suplementaria de fotografías geolocalizadas | Licencia por archivo; metadata estructurada CC0 | Descarga permitida según licencia efectiva de cada file | Variable por archivo | VIABLE CON REVISIÓN INDIVIDUAL | Exigir `type=camera`, autor/licencia, precisión y revisión; no usar Object location como GT. |
| Mapillary | [API](https://help.mapillary.com/hc/en-us/articles/360010234680-Accessing-imagery-and-data-through-the-Mapillary-API) y [licencia](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data) | Fuente principal candidata para evidencia VLM | Imágenes declaradas CC BY-SA 4.0 | Inventario, cobertura y piloto local de 24 miniaturas completados; selección remota H26-H61 v2 de 79 IDs solo metadata, fuera de Git | Imágenes/adaptaciones compartidas requieren atribución y, cuando corresponda, ShareAlike; IA no autorizada expresamente en el texto revisado | NUEVA ADQUISICIÓN NO AUTORIZADA | Autorizar por separado los 79 IDs, roles, retención, transferencia privada e inferencia fija 2B/8B antes de descargar. |
| KartaView | [Servicio](https://kartaview.org/) | Posible evidencia F5.5 | CC BY-SA 4.0 en términos OpenStreetCam antiguos | API pública observada sin cobertura D004 | Condiciones actuales y atribución requieren aclaración | NO VIABLE EN D004 ACTUALMENTE | Reconsultar cobertura y términos antes de reconsiderar. |
| Google Street View | [Política oficial](https://developers.google.com/maps/documentation/streetview/policies) | Referencias documentales F5.6/F5.7 y coordenadas de panorama F5.9 | Términos contractuales, no licencia abierta | Capturas manuales F5.6 retiradas localmente tras F5.9; se conservan metadatos, no imágenes | No publicar imágenes/derivados por defecto | METADATOS DOCUMENTALES; PERMISOS DE EVALUACIÓN PENDIENTES | Conservar URL/panorama/hash históricos; no inferir precisión; no readquirir o procesar imágenes sin revisar condiciones. |
| Google Maps/Earth satélite | [Términos oficiales](https://cloud.google.com/maps-platform/terms) | Satélite opcional/GeoBridge | Términos contractuales | No asumir descarga, cache, transformación o embeddings | No redistribuir | PENDIENTE DE PROVEEDOR | Elegir fuente alternativa o autorización. |
| Futuro proveedor satelital | Por seleccionar | Extensión satelital | Por revisar | Por revisar | Por revisar | NO CONFIRMADO | Resolver D015 antes de adquirir datos. |
| LLM/VLM externo | Proveedor por seleccionar | Parsing o verificación | Según cuenta/modelo | Retención y salidas dependen del contrato | No publicar entradas/salidas/pesos sin revisar | NO CONFIRMADO | Auditar al seleccionar proveedor. |
| Qwen3-8B | [Hugging Face](https://huggingface.co/Qwen/Qwen3-8B) | Transformación textual local experimental F5.2 | Apache-2.0 en ficha y snapshot | Snapshot local de revisión `b968826d...`; 5 shards verificados por SHA-256, fuera de Git | No redistribuir pesos desde este repositorio; conservar licencia y procedencia | VALIDADO PARA USO LOCAL CON CONDICIONES | Mantener revisión/hashes; revisar de nuevo antes de redistribuir o cambiar modelo. |
| Qwen3-VL Instruct 2B/4B/8B | [Hugging Face](https://huggingface.co/collections/Qwen/qwen3-vl-68d2a7c1b8a8afce4ebd2dbe) y [repositorio oficial](https://github.com/QwenLM/Qwen3-VL) | VLM local candidato para verificación visual | Apache-2.0 declarado en fichas y repositorio | Solo 2B descargado y ejecutado localmente en revisión `89644892...`; 4B/8B no descargados | No redistribuir pesos; conservar licencia, revisión y hash | 2B VALIDADO SOLO PARA SMOKE LOCAL; INTEGRACIÓN BLOQUEADA | Mejorar calidad de evidencia antes de ampliar; no autoriza reranking. |
| LM Format Enforcer | [GitHub](https://github.com/noamgat/lm-format-enforcer) | Generación JSON guiada experimental F5.3b | MIT | Dependencia Python opcional, versión 0.11.3; no contiene pesos | Sí, conservando licencia MIT | VALIDADO PARA USO LOCAL CON CONDICIONES | Mantener versión fijada y shim documentado para Transformers 5.9. |
| DialogueVPR y DQ-Pilot | [Código oficial fijado](https://github.com/Graysonggg/DlgPR/blob/61f101cd7078d97e592dc3730310c4187929ba12/LICENSE), [checkpoint fijado](https://huggingface.co/graysonggg/dlgpr/blob/cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40/README.md) | Generación de preguntas y comparación con el evaluador original | MIT para el código y Apache-2.0 declarado para el checkpoint SFT+GRPO | Inferencia local con pesos fijados. Las fotografías del TFG se revisan por su procedencia y licencia propia. | Conservar atribución, licencia y procedencia por recurso | USO LOCAL VALIDADO CON CONDICIONES | Revisar por separado los términos de DlgQuest-Cities y GSV-Cities antes de usar sus datos. |
| TOL/TOLoc | [GitHub](https://github.com/WHU-USI3DV/TOL) | Refinamiento opcional | No localizada en revisión previa | Pesos/datos por revisar | No copiar o redistribuir por defecto | PENDIENTE DE AUTORES | Solicitar autorización si se integra. |
| MLLM Retriever | Publicación/recurso oficial pendiente de normalizar | Alternativa opcional | No auditada | Por revisar | Por revisar | NO CONFIRMADO | Identificar artefactos y licencia antes de uso. |

La matriz base anterior mantiene su fecha de revisión histórica (19 de octubre de
2026). Las entradas nuevas de MapLibre, PMTiles y el contrato del profile local
son una revisión focalizada del 6 de noviembre de 2026. El archive OSM/PMTiles no está
materializado en este checkout; su licencia/provenance concreta permanece
pendiente de verificar antes de distribuirlo.

Fuentes oficiales consultadas: [OSM Copyright](https://www.openstreetmap.org/copyright),
[Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API),
[Wikidata Copyright](https://www.wikidata.org/wiki/Wikidata:Copyright),
[términos de Google Maps Platform](https://cloud.google.com/maps-platform/terms),
[términos EEE](https://cloud.google.com/terms/maps-platform/eea),
[CVG-Text](https://github.com/yejy53/CVG-Text) y
[GOTPR](https://github.com/donghwijung/GOTPR),
[GeoBridge](https://github.com/MiliLab/GeoBridge),
[GeoLoc](https://huggingface.co/datasets/Son12s/GeoLoc) y
[OpenAerialMap](https://openaerialmap.org/legal/), y
[`osm-polygon-features`](https://github.com/tyrasd/osm-polygon-features) y
[Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B). La tabla no constituye asesoramiento
jurídico; las condiciones aplicables a una cuenta o recurso concreto deben
confirmarse antes de publicar.

La infraestructura de Fase 2 materializa D043-D048 sin haber realizado una
adquisición real. Antes de usar el endpoint se comprobará su política vigente;
el raw continuará fuera de Git y la publicación de provenance o derivados se
revisará según ODbL.

**Proyecto:** localización geográfica a partir de descripciones textuales en Madrid  
**Fecha de revisión:** 14 de octubre de 2026

**Estado:** guía de cumplimiento para el desarrollo y la memoria del TFG

Este documento registra las condiciones observadas en los repositorios y fuentes que se prevé utilizar. No sustituye una revisión jurídica ni una autorización escrita de los titulares de derechos. La fecha es relevante porque los autores pueden añadir o modificar una licencia posteriormente.

## Conclusión operativa

El código de [GOTPR](https://github.com/donghwijung/GOTPR) se puede reutilizar bajo la licencia MIT que incluye su repositorio, conservando el aviso de copyright y el texto de la licencia.

GeoBridge permanece como extensión opcional y no puede considerarse todavía una
dependencia reutilizable. En el commit auditado no existe archivo de licencia y
los metadatos públicos del modelo y de GeoLoc no declaran una licencia. La
declaración CC BY-NC-SA 4.0 del artículo para GeoLoc debe aclararse respecto a
los dos archivos *drone* publicados y no cubre automáticamente el código, los
pesos ni contenido de Google.

En [CVG-Text](https://github.com/yejy53/CVG-Text),
[GeoBridge](https://github.com/MiliLab/GeoBridge) y
[TOL](https://github.com/WHU-USI3DV/TOL) no se observa una licencia de software
abierta en los commits/repositorios revisados. Que el código esté publicado en
GitHub permite consultarlo y hacer un fork dentro de GitHub conforme a las
funciones de la plataforma, pero no concede por sí solo permiso general para
copiarlo, modificarlo, redistribuirlo o incorporarlo a otro proyecto.

Por ello, GOTPR puede ser una dependencia reutilizable del proyecto. CVG-Text y TOL pueden estudiarse como referencias; antes de reutilizarlos se debe aclarar la licencia o autorización para el uso concreto. El carácter académico o local de una ejecución no acredita por sí solo permiso. No consta en este documento ninguna autorización individual recibida.

## Estado de cada repositorio

| Recurso | Estado observado | Uso permitido con la información actual | Acción necesaria |
|---|---|---|---|
| [GOTPR](https://github.com/donghwijung/GOTPR) | Declara MIT en `license.txt`. | Usar, estudiar, modificar e integrar el código, incluida una posible redistribución, manteniendo los avisos de MIT. | Conservar `license.txt`, añadir atribución y revisar por separado checkpoints, datasets y dependencias. |
| [CVG-Text](https://github.com/yejy53/CVG-Text) | No se observa licencia de software en el repositorio. | Consultar el código y citar el trabajo. La copia, modificación o redistribución no queda autorizada por el repositorio público. | Pedir autorización escrita a los autores si se va a copiar o redistribuir código. Revisar también las condiciones de los checkpoints y de las imágenes. |
| [GeoBridge](https://github.com/MiliLab/GeoBridge) | No incluye licencia en el commit `636c413c...`; pesos y dataset tampoco declaran licencia en sus metadatos de Hugging Face. | Consultar y citar. No asumir permiso para integrar código, ejecutar los pesos o generar/publicar derivados. | Consultar a los autores; resolver por separado los términos de la fuente de imágenes. |
| [TOL](https://github.com/WHU-USI3DV/TOL) | No se observa licencia de software en el repositorio. | Estudiar la propuesta y citarla. No asumir permiso para integrarlo, modificarlo o redistribuirlo. | Pedir autorización escrita antes de incorporarlo como módulo o publicar una versión adaptada. |

La ausencia de una licencia no significa que el software sea de dominio público. En general, se aplica el copyright por defecto y los derechos permanecen en los autores. Véase la explicación de [GitHub sobre repositorios sin licencia](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).


## Qué permite la licencia MIT de GOTPR

La licencia MIT permite utilizar el código de GOTPR, modificarlo, combinarlo con código propio y redistribuirlo, siempre que se incluya el aviso de copyright y la licencia MIT. También permite un uso académico y comercial.

Esto se aplica al código cubierto por esa licencia. No implica automáticamente que tengan la misma licencia:

- los checkpoints descargados desde servicios externos;
- los datos de KITTI360Pose u otros datasets;
- las imágenes incluidas o descargadas por el proyecto;
- las dependencias de Python;
- los modelos de terceros, como CLIP o modelos de lenguaje.

El proyecto debe conservar una copia de la licencia de GOTPR y registrar las versiones o commits utilizados. No se debe presentar el código adaptado como si fuera completamente original.

## CVG-Text y CrossText2Loc

El repositorio de CVG-Text contiene el código de CrossText2Loc, scripts de evaluación y referencias a checkpoints. La página del repositorio describe cómo obtener el dataset y los checkpoints, pero no muestra una licencia abierta para el código.

Para el TFG se recomienda el siguiente tratamiento:

1. Confirmar las condiciones que permiten ejecutar y evaluar el modelo; no asumir que el uso local resuelve la ausencia de licencia.
2. Citar el artículo, el repositorio y el checkpoint utilizado.
3. Mantener el código original en su repositorio de origen y guardar en el proyecto únicamente los adaptadores propios, configuraciones y scripts escritos desde cero cuando sea posible.
4. No subir al repositorio del TFG una copia completa de CVG-Text, sus checkpoints ni imágenes de terceros.
5. Solicitar permiso si se necesita copiar funciones, modificar archivos del repositorio y publicar esa adaptación como parte del TFG.

El repositorio indica además que las imágenes originales de Street View y de Google Maps no se redistribuyen con el dataset y que deben recuperarse mediante las APIs correspondientes. Por tanto, no se deben incluir esas imágenes en el repositorio público ni en una distribución del dataset sin revisar sus condiciones de uso.

## Uso de Google Street View o Google Maps con un VLM

Google Street View sigue siendo la fuente prevista de fotografías reales para verificar los candidatos del sistema definido en [PROJECT.md](PROJECT.md). Su incorporación está pendiente de confirmar las condiciones del flujo concreto; no se considera libre de restricciones ni universalmente prohibida por tratarse de inferencia.

Hay que distinguir inferencia con un modelo fijo, evaluación de modelos y entrenamiento o ajuste. Verificar si un edificio coincide con una descripción no equivale automáticamente a validar un modelo. Si esas imágenes se emplean para medir o mejorar el sistema, se debe describir también ese uso experimental en la consulta al proveedor.

Las condiciones EEE, sección 3.3.2(c), restringen usar contenido para mejorar modelos, incluyendo entrenamiento, pruebas, validación y ajuste. Esa cláusula no basta para resolver cualquier uso de inferencia. También deben revisarse extracción, almacenamiento, contenido derivado y envío a terceros. El contrato aplicable depende de la cuenta y de las condiciones particulares. Fuentes: [términos EEE](https://cloud.google.com/terms/maps-platform/eea), [términos generales](https://cloud.google.com/maps-platform/terms) y [condiciones específicas](https://cloud.google.com/maps-platform/terms/maps-service-terms).

Borrar una imagen después de procesarla no autoriza el procesamiento ni la descarga. Tampoco pagar la API o seguir las instrucciones de CVG-Text concede permisos adicionales. La política del proyecto es aclarar el uso antes de activar esta integración y obtener autorización contractual si resulta necesaria.

La consulta debe describir la API, cuenta, finalidad académica, inferencia sin entrenamiento, evaluación prevista, proveedor del VLM, transferencia y retención de imágenes, resultados derivados y publicación. No consta todavía una respuesta que confirme este flujo.

Si no puede utilizarse Google, se estudiarán fotografías propias u otra fuente con permisos adecuados. Renderizar mapas OSM permite preparar entradas cartográficas de CrossText2Loc, pero no sustituye la evidencia fotográfica de fachadas, materiales o relojes. El cambio de fuente deberá documentarse.

La política oficial de Street View Static API consultada para la planificación
del reranking indica que el prefetch, indexación, almacenamiento o caché de
contenido están generalmente prohibidos, con excepción explícita del panorama
ID. También exige atribución y cumplimiento de los términos aplicables a la
cuenta, incluidos los específicos del EEE cuando corresponda. Esto refuerza que
Google Street View permanezca bloqueado para construir una galería local VLM
hasta recibir una aclaración contractual del flujo exacto.

Wikimedia Commons permite reutilización según la licencia de cada fichero, con
atribución y posibles obligaciones ShareAlike; además deben revisarse privacidad,
personality rights y exactitud de los metadatos. Mapillary declara las imágenes
bajo CC BY-SA 4.0, licencia que permite reproducción y adaptación, pero eso no
sustituye las condiciones de acceso de la API. El proyecto implementó solo el
cliente de metadatos y la medición offline: no ha registrado una aplicación,
configurado un token, llamado a la API ni descargado imágenes. La guía
[MAPILLARY_COVERAGE.md](../fases/03_catalogo/Mapillary/README.md) fija el punto de autorización, la
protección de credenciales y la trazabilidad. Mapillary permanece condicionado
hasta revisar los términos efectivos de aplicación y medir cobertura real.

La cobertura metadata-only se midió con una bbox ampliada y particionada. El
piloto conserva una selección de 24 IDs y exige `--confirm-terms-reviewed`. La
persona titular proporcionó esa confirmación y las 24 miniaturas se adquirieron.
Mapillary continúa **CONDICIONADO** para la futura inferencia IA y cualquier
ampliación o publicación.

### Fuentes públicas de calibración del 6 de diciembre

Las fotografías de contraste de Enrique II, Plaza de la Paja y
Palacio de Cristal conservan autor, fecha, revisión de Commons,
licencia y huellas por archivo. Para el marcado, las láminas
privadas atribuyen los recortes y señalan las anotaciones. Los
originales, derivados y ortofotos utilizados para el contraste
permanecen en custodia, fuera del contexto de construcción y de
las galerías de inferencia. Las condiciones de atribución y de
reutilización se consultan por activo antes de cualquier entrega
externa. El metadato de geolocalización se conserva por separado de
la evaluación de precisión.
[Fuentes y método](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#segunda-lectura-del-estanque-grande-enrique-ii-y-palacio-de-cristal) ·
[Plaza de la Paja](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#acceso-meridional-de-plaza-de-la-paja-antes-de-la-reforma).

El suplemento preparado para custodia liga cada variante de exclusión
con su página y revisión de Commons. Cinco originales coinciden con
el SHA-1 del proveedor. Para las tres miniaturas del Palacio de
Cristal se conserva el SHA-256 de los bytes usados y el SHA-1 del
original publicado como metadato separado. Los derivados de prueba
se usaron en el cotejo local con el filtro perceptual.
Registro de procedencia del suplemento (evidencia local).

### Revisión final previa a las miniaturas Mapillary

**Fecha de consulta:** 23 de octubre de 2026.

Hechos verificados en fuentes oficiales accesibles:

- La [página oficial de licencia de Mapillary](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data)
  declara que todas las imágenes se comparten bajo CC BY-SA 4.0 y permite
  observar, distribuir y modificar las imágenes con atribución. Proporciona como
  modelo título/enlace de la imagen, usuario/enlace de perfil y enlace a la
  licencia.
- La [página oficial de acceso API](https://help.mapillary.com/hc/en-us/articles/360010234680-Accessing-imagery-and-data-through-the-Mapillary-API)
  confirma que Mapillary ofrece una API propia para interactuar con sus datos y
  remite a la documentación completa de la API.
- CC BY-SA 4.0 permite reproducción y adaptación. Si se comparte material
  adaptado, deben mantenerse atribución, indicación de cambios y ShareAlike. La
  licencia no concede por sí sola derechos de privacidad, imagen, marca u otros
  derechos de terceros.

Conclusiones limitadas al material verificable:

| Actividad | Estado | Fundamento o condición |
|---|---|---|
| Inspección manual privada de 24 miniaturas | COMPATIBLE CON LA LICENCIA DE IMAGEN | Reproducción privada y análisis; conservar procedencia y atribución. |
| Conservación local académica | COMPATIBLE CON LA LICENCIA DE IMAGEN | No publicar automáticamente; mantener autor, enlace, licencia y hashes. |
| Anotación estructurada propia | COMPATIBLE EN PRINCIPIO | No debe reconstruir ni redistribuir innecesariamente la fotografía. |
| Inferencia futura con Qwen3-VL fijo | NO PROHIBIDA POR CC BY-SA; INTERPRETACIÓN CONDICIONADA | Los términos resumidos no autorizan expresamente IA; no equivale a permiso para entrenar ni redistribuir. |
| Publicación de imágenes o adaptaciones | PERMITIDA CON CONDICIONES | Atribución y ShareAlike cuando proceda; revisar otros derechos por imagen. |
| Descarga de 24 imágenes individuales mediante API oficial | CONTEMPLADA SEGÚN TEXTO REVISADO POR EL TITULAR | La sección 11 aportada contempla descargar imágenes individuales y alojarlas con atribución visible y enlace a Mapillary. |

No se interpretó el fallo inicial de acceso a los términos como autorización. La
descarga permaneció bloqueada hasta recibir la confirmación expresa posterior
del titular, registrada en esta misma revisión.

Para desbloquear la descarga, la persona titular de la aplicación debe revisar
en una sesión autenticada los términos enlazados desde su panel y confirmar por
escrito para el registro experimental que permiten: (1) solicitar mediante API
las 24 miniaturas seleccionadas a 1.024 px; (2) conservarlas localmente durante
el TFG; (3) inspeccionarlas y anotarlas manualmente; y (4) procesarlas después
con Qwen3-VL de pesos fijos, sin entrenamiento, redistribución automática ni
dataset público. También debe anotar cualquier límite o condición adicional.

La persona titular confirmó expresamente en la sesión del 23 de octubre de 2026
que revisó las condiciones aplicables a su aplicación y no identificó
facturación ni restricciones adicionales incompatibles con el piloto descrito.
Con esa confirmación se ejecutó el descargador con
`--confirm-terms-reviewed`: 24/24 miniaturas de 1.024 px fueron adquiridas y
ninguna falló. Permanecen en `results/generated/`, fuera de Git.

La sección 11, según el texto revisado por el titular, contempla descargar
imágenes individuales y alojarlas en servidores propios con atribución visible y
enlace a Mapillary. Las secciones 3 y 5 mantienen aplicables la licencia del
contenido y el uso de interfaces oficiales; la sección 12 puede añadir
condiciones si el uso pasa a ser comercial; y la sección 23 permite términos
adicionales. Este registro no generaliza la autorización a descarga masiva,
entrenamiento, eliminación de difuminado, reidentificación, navegación en tiempo
real ni publicación de un dataset.

El texto revisado no menciona expresamente procesamiento mediante IA. Considerar
compatible la inferencia local futura con Qwen3-VL de pesos fijos es una
interpretación limitada basada en CC BY-SA y en la ausencia de una restricción
adicional incompatible identificada por el titular, no una autorización textual
específica para IA.

## TOL y el refinamiento futuro

TOL es una referencia técnicamente pertinente para una posible ampliación, cuya compatibilidad debe comprobarse: su pipeline trabaja con consultas textuales, teselas OSM y poses, y contiene una fase de recuperación y otra de localización fina. El repositorio documenta una estructura de datos con carpetas de imágenes, textos, poses OSM y poses textuales.

La compatibilidad técnica no equivale a permiso legal. Mientras el repositorio no incluya una licencia abierta que cubra el código, el plan recomendado es:

- citar TOL como trabajo relacionado;
- estudiar su arquitectura y sus formatos;
- confirmar las condiciones aplicables antes de ejecutar una prueba local;
- no copiar código ni redistribuir checkpoints sin permiso;
- pedir autorización antes de integrarlo en el código del TFG o publicar una adaptación.

Si se obtiene autorización, debe conservarse el mensaje o documento de autorización junto con el proyecto y describir en la memoria qué partes se reutilizaron y bajo qué condiciones.

## OpenStreetMap y datos derivados

OpenStreetMap distribuye sus datos bajo la [Open Data Commons Open Database License (ODbL)](https://www.openstreetmap.org/copyright). Se debe documentar la procedencia de datos y derivados. La atribución y las obligaciones sobre bases de datos derivadas deben revisarse según el artefacto y su publicación; no todos los mapas, grafos y programas reciben automáticamente la misma licencia. Una base derivada hecha pública puede requerir ofrecerla bajo ODbL.

En la memoria y en cualquier aplicación o material publicado debe aparecer, como mínimo, una atribución equivalente a:

> © OpenStreetMap contributors. Datos disponibles bajo la Open Database License (ODbL). https://www.openstreetmap.org/copyright

También deben conservarse la fecha de descarga, la consulta o área utilizada, la versión o fuente de los datos y cualquier transformación aplicada. Las teselas raster, estilos cartográficos, imágenes satelitales y servicios de terceros pueden tener condiciones adicionales a las de los datos OSM.

### Estado al cierre de F3

| Escenario | Estado operativo |
|---|---|
| Uso interno académico del snapshot F2 y bundles F3 | Admitido dentro del alcance documentado, conservando provenance, hashes y atribución. |
| Publicación del código propio | Separada de ODbL; publicar código no autoriza automáticamente distribuir datos OSM o derivados. |
| Distribución pública del snapshot F2 | Pendiente de definir y revisar un paquete con atribución, referencia a ODbL, provenance y acceso al raw. |
| Distribución pública de bundles F3 | No aprobada todavía; requiere revisar el artefacto concreto y acompañarlo de atribución y avisos de licencia. |
| Visualización pública con datos OSM | Requiere atribución visible, legible y próxima al mapa o resultado mostrado. |
| Generación de imágenes cartográficas para F4 | Requiere revisar datos, estilo, proveedor, caché, almacenamiento y redistribución. |

El cierre [PHASE3_CLOSURE.md](../fases/03_catalogo/Asociaciones/PHASE3_CLOSURE.md) acepta F3 para uso interno y
continuidad técnica, no como paquete público autónomo. Los bundles F3 identifican
su snapshot fuente por ID y hash, pero una futura distribución deberá añadir un
README o NOTICE externo con la atribución y las condiciones aplicables; no se
modifica retrospectivamente el contrato D052.

La política vigente del servidor estándar `tile.openstreetmap.org` exige
atribución, identificación y respeto de caché, y no permite descarga masiva o
prefetch para uso offline. La galería visual de F4 deberá utilizar un proveedor
que autorice el flujo previsto o un renderizador propio. Fuente oficial:
[Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).

## Reglas `osm-polygon-features`

La política D049 utiliza una copia exacta de
[`osm-polygon-features`](https://github.com/tyrasd/osm-polygon-features) con la
siguiente procedencia:

```text
release: v0.9.2
commit: 069a46416629ddbe84390c7a3ccc600fe73ee706
file: polygon-features.json
size: 2753 bytes
sha256: cf81018ba820557c59c2c27de7ea6b314009abed040cd11249e94ed1a3a10583
license: CC0-1.0
```

El repositorio y `package.json` de esa revisión declaran CC0-1.0 y no se
observó una licencia diferente para el fichero de reglas. La copia se conserva
sin modificar junto con el texto de licencia y una nota de procedencia en
`third_party/osm-polygon-features/v0.9.2/`. CC0 no exige atribución, pero el TFG
mantiene autor, fuente, versión, commit y hash por trazabilidad científica.

Esta licencia corresponde a la tabla de reglas, no a los datos cartográficos.
El snapshot y los datos OSM continúan bajo ODbL 1.0 y mantienen su atribución y
sus condiciones propias. La documentación de OSM Wiki consultada durante la
auditoría no forma parte del recurso ejecutable de F3 ni se copia en él.

## Dependencias geométricas de F3

El preflight de F3.3 fija `NumPy==2.5.4` y `Shapely==2.1.2` para CPython
3.12/Linux `aarch64`. El wheel oficial de Shapely comprobado es
`shapely-2.1.2-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.whl`,
de 2.988.308 bytes y SHA-256
`0bd308103340030feef6c111d3eb98d50dc13feea33affc8a6f9fa549e9458a3`.

El wheel incluye y carga GEOS 3.13.1 y GEOS C API 1.19.2, en lugar de una copia
GEOS del sistema. NumPy y Shapely declaran BSD-3-Clause; GEOS declara
LGPL-2.1-or-later. Las versiones de Shapely y GEOS se registrarán en provenance
F3 y formarán parte de su identidad algorítmica conforme a D050.

## Checkpoints, datasets e imágenes

Antes de redistribuir cualquier artefacto, hay que comprobar su licencia individual. La licencia del repositorio no cubre automáticamente los recursos descargados desde Hugging Face, Google Drive, Baidu, Google Maps, Google Street View u otros servicios.

La política recomendada para este TFG es:

- descargar los checkpoints para uso local cuando sus condiciones lo permitan;
- no incluir los pesos en el repositorio Git del TFG salvo que su licencia lo permita expresamente;
- guardar un enlace al origen, la fecha de descarga, el identificador de versión y la licencia;
- no redistribuir imágenes de Google Street View o Google Maps;
- publicar únicamente los metadatos y scripts propios necesarios para reproducir el proceso, salvo que las licencias permitan compartir los datos.

## Cómo solicitar permiso

La persona u organización a la que hay que solicitar permiso depende del recurso que se quiera utilizar:

| Recurso | Destinatario recomendado | Canal de contacto |
|---|---|---|
| Código de GOTPR | Autores o mantenedores del repositorio, aunque su código ya declara MIT | [Issues de GOTPR](https://github.com/donghwijung/GOTPR/issues) o el perfil institucional de los autores |
| Código y checkpoints de CVG-Text/CrossText2Loc | Autores o mantenedores de CVG-Text | [Issues de CVG-Text](https://github.com/yejy53/CVG-Text/issues) y los perfiles de los autores enlazados desde el repositorio |
| Código, checkpoint y GeoLoc de GeoBridge | Autores o mantenedores de GeoBridge | Correos del paper y [Issues de GeoBridge](https://github.com/MiliLab/GeoBridge/issues); borrador de consulta local en `docs/MAILS.md` (no versionado) |
| Código y checkpoints de TOL/TOLoc | Autores o mantenedores de TOL | [Issues de TOL](https://github.com/WHU-USI3DV/TOL/issues) y los perfiles institucionales enlazados desde el repositorio |
| Datos de OpenStreetMap | No se solicita permiso individual a cada autor; se cumplen ODbL y las condiciones de uso de OSM | [Página oficial de copyright y licencia de OSM](https://www.openstreetmap.org/copyright) |
| Google Street View o Google Maps | Google Maps Platform, mediante el proyecto y la cuenta de Google Cloud que utilizarían la API | [Asistencia de Google Maps Platform](https://developers.google.com/maps/support) dentro de Google Cloud Console |

Para Google Street View o Google Maps no basta con escribir a los autores de CVG-Text. Ellos pueden autorizar el uso de su código o explicar su configuración, pero no pueden conceder derechos sobre imágenes propiedad de Google. La consulta debe dirigirse a Google Maps Platform Support desde la consola de Google Cloud asociada al proyecto de API. Google indica que las solicitudes de soporte se crean desde la página de asistencia de Google Maps Platform en Cloud Console; normalmente se necesita ser propietario, editor o tener permisos de soporte del proyecto. La respuesta debe solicitar expresamente confirmación para descargar, procesar con un VLM, validar resultados, refinar coordenadas, almacenar temporalmente y eliminar después las imágenes.

Si la cuenta de la API pertenece a la universidad, debe intervenir también el administrador del proyecto de Google Cloud o el responsable institucional de la cuenta. El administrador institucional puede tramitar la consulta, pero no conceder derechos de Google. Soporte es una vía de aclaración y derivación al equipo competente, no una garantía de excepción contractual; una excepción debe proceder de una parte facultada y quedar formalizada. La documentación de [soporte](https://developers.google.com/maps/support) indica que sus responsables de escalado no pueden conceder excepciones a términos. No se debe publicar información privada, claves API ni archivos con datos personales en una issue.

La solicitud debe especificar:

- nombre y finalidad académica del TFG;
- repositorio y archivos que se quieren reutilizar;
- si se copiará, modificará o solo ejecutará el código;
- si el código adaptado se publicará y dónde;
- si se redistribuirán checkpoints, imágenes o datasets;
- cómo se citará a los autores;
- qué licencia se pretende aplicar al código propio.

## Registro que debe conservar el proyecto

Se recomienda crear y mantener una tabla de terceros con estas columnas:

| Recurso | URL | Commit o versión | Licencia | Uso realizado | Atribución | Evidencia del permiso |
|---|---|---|---|---|---|---|
| GOTPR | URL del repositorio | Pendiente | MIT | Código y adaptadores | Sí | `license.txt` |
| CVG-Text | URL del repositorio | Pendiente | No localizada | Referencia; ejecución pendiente de aclaración | Prevista | No consta autorización recibida |
| GeoBridge | URL del repositorio/modelo | `636c413c...` / `959a40ce...` | No localizada para código/pesos | Extensión opcional; solo auditoría | Prevista | No consta autorización recibida |
| GeoLoc | URL del dataset | `cb3de0ca...` | CC BY-NC-SA 4.0 anunciada en paper; no declarada en release | No descargado | Prevista | Alcance pendiente de autores |
| TOL | URL del repositorio | Pendiente | No localizada | Referencia o futura ampliación | Prevista | No consta autorización recibida |
| OpenStreetMap | URL de copyright | Fecha de descarga | ODbL | Datos, imágenes o grafos derivados | Sí | Metadatos de descarga |
| Google Street View / Google Maps | [Google Maps Platform](https://cloud.google.com/maps-platform/terms) | Fecha de consulta | Términos de Google Maps Platform | Verificación fotográfica con VLM prevista; uso concreto pendiente de aclaración | Según contrato y API | Confirmación pendiente; autorización adicional si procede |

Mientras se aclaran los permisos, puede avanzarse en código propio y componentes con licencia compatible. Publicar adaptadores propios o enlaces no concede derechos sobre los componentes externos ni resuelve sus condiciones de ejecución. Se conservarán las licencias y autorizaciones efectivamente verificadas, diferenciándolas de solicitudes pendientes.

## Estado respecto al roadmap actual

La Fase 0 se ha implementado únicamente con código propio de contratos,
schemas, validadores y provenance. No se han descargado checkpoints, imágenes,
datasets ni datos OSM durante esta fase.

La independencia del proveedor LLM está aceptada. El proyecto seleccionará
posteriormente un proveedor compatible con el JSON Schema, calidad,
reproducibilidad, latencia y coste requeridos. Esa elección deberá revisar las
condiciones de entrada, salida, retención y publicación del proveedor.

Las licencias no bloquean el desarrollo de adaptadores propios, geometría,
loaders, validadores o métricas con fixtures. Sí condicionan estas etapas:

- CrossText2Loc no se integrará definitivamente hasta resolver D007, D013 y
  D016;
- GOTPR permanece condicionado por D011 y por las licencias de sus artefactos;
- satélite permanece fuera del MVP por D014 y depende de D015;
- Street View/VLM, diálogo y TOLoc son extensiones posteriores sujetas a sus
  propias condiciones.
- GeoBridge es una extensión opcional por D036; su uso depende de D038 y D039,
  y no habilita por sí mismo imágenes de Google ni embeddings derivados.

Las fases 5 y 6 pueden avanzar mientras se espera la respuesta de los autores de
CVG-Text. Ninguna fase debe copiar, modificar o redistribuir código, pesos o
datos de `external/` sin comprobar las condiciones correspondientes.
