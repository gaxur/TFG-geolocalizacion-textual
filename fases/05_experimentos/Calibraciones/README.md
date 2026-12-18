# Calibraciones y recepción de expedientes

La referencia de cámara requiere pose, sistema de coordenadas, fecha, incertidumbre y una comprobación independiente reservada al custodio. El ajuste y el control se registran por separado. La cartografía municipal y las fotos públicas acotan hipótesis, y las correspondencias de cámara, fecha e incertidumbre siguen sujetas a recepción. [Protocolo de evaluación](../PHASE5_GEOGRAPHIC_EVALUATION.md#verificaciones-pendientes-para-la-recepción-de-las-seis-calibraciones).

## 1. Objetivo

Acreditar seis referencias exteriores cuya posición efectiva de cámara sea verificable y que puedan mantenerse separadas de los ensayos previos.

## 2. Funcionalidad

Comprobar individualmente la procedencia de la toma y conjuntamente la cobertura espacial, la independencia y la distribución de longitudes.

## 3. Modelo, versión y procedencia

La referencia corresponde a una posición de cámara y una fecha. Los inventarios públicos, apoyos y panoramas conservan su propia procedencia.

## 4. Características técnicas

Se requieren tres referencias por región, una por intervalo de longitud. El radio de incertidumbre de la posición se limita a 25 m.

## 5. Arquitectura

El colaborador documenta la toma, la revisión independiente contrasta la postura y custodia coteja las exclusiones antes de liberar la vista permitida.

## 6. Fundamentos

Una coordenada del objeto descrito no determina la posición del observador. La visibilidad de un hito tampoco fija por sí sola la orientación ni la distancia.

## 7. Algoritmos y fórmulas

Restar a la distancia entre centros los dos radios de incertidumbre. Exigir un límite inferior de 100 m en cada par. Con radios de 25 m se necesitan 150 m entre centros.

## 8. Implementación del TFG

El [validador de separación](validar_separacion.py) contrasta posiciones y permite comprobar la cobertura de la retícula. Las comprobaciones documentales siguen a cargo del revisor.

## 9. Entradas y salidas

La recepción privada asocia el original, fecha, localización, incertidumbre, método y prueba de contraste. La salida pública se limita al resultado agregado.

## 10. Integración

### Cierre B-11

**Alcance de esta sección.** El sellado de los 50 expedientes corresponde al cierre científico autorizado tras la congelación técnica y la integración verificadas. Antes se acredita el [recorrido operativo de B-11](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente) con un expediente de desarrollo. La recepción de las seis calibraciones es independiente de ambos actos.

1. El custodio confirma el orden de las fichas y la disponibilidad de cada punto. Si una visita invalida un punto, aplica el procedimiento de sustitución del marco antes de asignar.
2. Una persona puede aportar la observación literal desde el lugar con fecha, condiciones y consentimiento. Para una referencia remota admisible, el custodio aplica la reconstrucción y el cotejo por frase del protocolo. Verifica procedencia e identidad y almacena el literal resultante bajo un ID opaco.
3. El custodio registra coordenadas, CRS, incertidumbre, método y el recibo de separación en el expediente geográfico. Comprueba también las exclusiones y la independencia de la referencia.
4. El custodio coteja una a una las identidades de ficha, texto y referencia. Sella las dos colecciones con SHA-256, comprueba los 25 expedientes válidos por región y cierra B-11 cuando estén cumplidos los controles del protocolo.
5. Desarrollo recibe solo el recuento y las huellas en el informe de congelación. Inferencia y observación reciben los permisos y las vistas que les correspondan tras autorizar el manifiesto definitivo.

Mantener el reparto provisional por región de 8 cortas, 9 medias y 8
largas. La versión para revisión personal puede identificarse en custodia
como `descripciones-textuales-definitivas-50.jsonl`, con un ID opaco y el
texto literal por línea. La tabla de correspondencias, las coordenadas y
las evidencias originales permanecen en el expediente custodiado. Exportar
el mismo conjunto de literales a las ocho variantes y sellarlo por separado
de las referencias. El nombre describe la entrega prevista. El expediente
todavía carece de 50 testimonios acreditados y de acta de sellado.

[Guía de recorrido](../PHASE5_GEOGRAPHIC_EVALUATION.md#guía-de-campo-para-una-recogida-en-dos-recorridos) · [Separación del marco](../PHASE5_GEOGRAPHIC_EVALUATION.md#sensibilidad-de-separación-para-la-recepción-de-campo) · Comprobación nominal (evidencia local).

Las herramientas de preparación y comprobación viven con este componente. [Cotejo regional](audit_expanded_development_references.py) · [Calibración espacial Top-10](calibrate_spatial_top10.py).

## 11. Configuración

Reservar en cada región una descripción de 25–45 palabras, otra de 55–85 y otra de 100–140. Fijar la clase antes de consultar los resultados.

## 12. Dependencias

La vía digital depende de una fuente autorizada, trazabilidad de la cámara y un control independiente. La vía delegada necesita originales medidos y la misma calidad de evidencia.

## 13. Dispositivo y justificación

La comprobación geográfica es local y usa CPU. El acceso a las referencias de posición se mantiene fuera de los trabajadores de inferencia.

## 14. Optimizaciones

Comprobar primero conteos regionales y distancias mínimas permite descartar una fuente insuficiente antes de solicitar imágenes.

## 15. Problemas encontrados

Las etiquetas GPS disponibles carecen de una cota suficiente para acreditar la cámara. Un inventario de ubicaciones nominales puede ser incompleto en una región.

## 16. Soluciones

<a id="propuesta-de-toma-actual-sin-viaje-del-titular"></a>

### Referencias exteriores sin viaje del titular

**Solicitud digital preparada el 17 de diciembre.** Pedir primero los originales y sus registros a un custodio que ya disponga de mediciones. Para información municipal existe el [trámite de reutilización del Ayuntamiento de Madrid](https://datos.madrid.es/pages/solicita-datos). La disponibilidad de poses medidas, su licencia, su coste y los plazos siguen sin confirmar. No se ha cursado ninguna solicitud. La respuesta municipal no se presupone para el día 21.

> Para una calibración universitaria, ¿disponen de seis vistas exteriores reutilizables, tres de Centro y tres de Retiro, con original o copia autorizada y registro contemporáneo del centro de cámara? Para cada vista se necesita fecha, identificación de la toma, sistema de referencia, método de medida, orientación cuando proceda, corrección del desplazamiento al objetivo, cota horizontal documentada de hasta 25 m y evidencia para un contraste independiente. Deben quedar al menos 100 m entre posiciones una vez descontadas las dos incertidumbres. Interesan únicamente opciones gratuitas y sin datos personales. Indiquen las condiciones de uso y cómo facilitar los datos al custodio por canal reservado.

Custodia reserva por región una escena para cada longitud, comprueba los 15 pares y las exclusiones externas y separa el control independiente del ajuste. Solicitar tomas delegadas solo para las plazas sin prueba digital suficiente. No liberar originales ni mediciones al recuperador.

**Recomendación del 16 de diciembre.** Usar una única devolución remota de un colaborador que pueda documentar seis tomas, tres por región. Vincular cada original a la medida contemporánea del centro de cámara o a su desplazamiento medido desde un punto conocido. Reservar un control independiente y documentar fecha, método e incertidumbre antes de revisar la separación mínima. La [red topográfica municipal](https://datos.madrid.es/id/dataset/300190-0-topografia) permite identificar apoyos de referencia. La ficha de un apoyo por sí sola no determina la posición del objetivo en una fotografía. Usar la [hoja agrupada existente](../../../docs/INTERVENCIONES_ACREDITACION.md#una-sola-devolución-pendiente-de-custodia) sin repetir las valoraciones de diálogo.

**Método aprobado el 13 de diciembre. 0/6 admitidas.** Priorizar la vía digital. El titular puede mantener la custodia a distancia. Para cada banda se puede sustituir la reconstrucción histórica por una toma exterior con evidencia suficiente del centro de cámara. Una medición directa autorizada resuelve los casos donde la evidencia digital sea insuficiente. Se conserva el [protocolo de independencia](../PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-independiente-con-descripciones-sintéticas).

| Vía | Evidencia necesaria para cada toma | Decisión |
|---|---|---|
| Digital completa | Vista exterior reciente fechada y autorizada. Identidad, posición de cámara trazable en la fecha de captura, método e incertidumbre acreditada, referencias fijas distinguibles y control independiente reservado. | Viable caso a caso. Descartar si solo se conoce el objeto fotografiado, un geotag sin precisión demostrada, una orientación dudosa necesaria para el texto o varias posiciones posibles incompatibles con la cota. |
| Toma delegada | Persona autorizada en el punto asignado, foto original y medición directa contemporánea del centro de cámara o de su proyección al suelo. Registrar el desplazamiento del receptor si lo hay. Segundo contraste independiente. | Preferente si faltan pruebas digitales. Agrupar las seis tomas y revisar a distancia. El encargado de la toma no valida su propio trabajo como contraste independiente. |
| Reconstrucción histórica | Mantener las [21 lecturas y ocho controles](#mediciones-y-revisión-independiente) de las seis fotos anteriores si se conserva ese procedimiento. | Archivada. No se exigen las lecturas antiguas a una fuente nueva. El validador histórico solo interpreta su hoja. |

**Cierre de la búsqueda digital de este lote.** En los metadatos de adquisición recuperados para 128 fotografías con coordenadas GPS, 96 tenían hora GPS y ninguna aportaba un error horizontal explícito de posición. Las 14 entradas con DOP se mantienen como información geométrica. Para convertir esa magnitud en incertidumbre hace falta conocer también el error de observación, como explica el [manual GNSS de la ESA](https://gssc.esa.int/navipedia/GNSS_Book/ESA_GNSS-Book_TM-23_Vol_I.pdf#page=162). La ausencia de una etiqueta en la descarga no demuestra que falte en el original. En Retiro, entre las nueve tomas de 2023 en adelante, la mejor distancia mínima nominal entre tres es 53,91 m. Incluir 2022 proporciona 32 ternas nominales de al menos 100 m, aún sin cota de error ni independencia acreditada. El intervalo temporal es un diagnóstico de cobertura.

**Precisión de las referencias de calle.** La [documentación de Panoramax](https://docs.panoramax.fr/pictures-metadata/quality_score/) explica que la precisión publicada puede estimarse a partir de DOP, GPS diferencial o valores predeterminados del equipo. Un valor bajo en `quality:horizontal_accuracy` del [catálogo](https://docs.panoramax.fr/federated-catalog/data_export/) no basta para justificar el radio de una cámara concreta. Exigir la procedencia de la medición por toma, el desplazamiento y el control independiente. No se importaron imágenes de este servicio.

**Mínimo para continuar.** Un solo lote de seis originales exteriores autorizados, tres por región. Vincular cada toma fechada a una medición contemporánea del centro de cámara o de su proyección, con sistema de referencia, desplazamiento medido y cota final justificada de hasta 25 m. Reservar un punto de control independiente del ajuste. Exigir al menos 100 m entre posiciones tras descontar ambos radios y comprobar las demás exclusiones bajo custodia. Puede recogerlo una persona local autorizada. Mantener una banda corta, media y larga por región y entregar al desarrollo únicamente los resultados de admisión por código.

#### Panorámicas de calle

**Contraste documental del 17 de diciembre.** Las [Jornadas de Geodatos municipales de 2025](https://geojornadas.madrid.es/jornadas-geodatos-2025/escuchando-el-latido-de-los-datos/) mencionan la captura móvil para el [Gemelo Digital](https://gemelo.madrid.es/es/). El [proyecto de presupuesto municipal de 2027, tomo 2.1, página 55](https://www.madrid.es/UnidadesDescentralizadas/Presupuestos/PresupuestosAnuales/Ppto2027/Proyecto2027/FicherosProyecto2027/Tomo_2_1_proyecto_2027.pdf#page=55) incluye un indicador de escaneado móvil. Estas fuentes describen capacidad y planificación. No aportan los originales reutilizables con centro óptico, incertidumbre y control por toma. Se mantienen las seis mediciones pendientes. No se descargaron imágenes ni se enviaron solicitudes.

La ficha municipal del [Inventario de Ciudad](https://gemelo.madrid.es/es/evd-inventario-de-ciudad) describe la captura desde vehículos, las imágenes y las nubes de puntos. En la consulta del 17 de diciembre no se identificaron en esa ficha seis tomas fechadas de Centro y Retiro con la posición de cada cámara, su incertidumbre y una medición independiente. La disponibilidad de una representación tridimensional no determina por sí sola el origen de la imagen. Se mantiene la vía de consulta técnica.

El Ayuntamiento incluye [imágenes panorámicas y LiDAR para el inventario urbano](https://www.madrid.es/UnidadesDescentralizadas/OficinaDigital/Nav_OfDigital/ficheros/IA_PrincipalesCasosUso.pdf#page=13) en la documentación del gemelo digital. El 16 de diciembre no se encontró en ese documento una entrega reutilizable con fecha, posición del centro óptico y cota de error para seis tomas de ambas regiones. El archivo [Street View Sequences](https://svsdataset.github.io/) incluye Madrid, con imágenes del periodo 2007–2018. Esa antigüedad impide acreditar la vigencia exterior de las escenas actuales.

Si se opta por la [vía municipal de reutilización](https://datos.madrid.es/pages/solicita-datos), solicitar primero el inventario técnico de imágenes recientes de ambas regiones con licencias de uso, identificador estable, fecha, referencia espacial, posición de cámara y método de estimación del error horizontal por toma. Pedir la distinción entre el centro de cámara y el receptor del vehículo y la disponibilidad de controles independientes. Seleccionar después las posibles vistas con la regla de separación, sin consultar resultados del buscador. No se han enviado solicitudes ni descargado imágenes. La opción de seis tomas delegadas sigue disponible.

#### Cobertura de cámaras municipales

El [conjunto Tráfico. Cámaras del Ayuntamiento de Madrid](https://datos.madrid.es/dataset/202088-0-trafico-camaras/information), de la Dirección General de Gestión y Vigilancia de la Circulación, publica posiciones de cámaras fijas bajo CC BY 4.0. Su [ficha técnica](https://datos.madrid.es/dataset/202088-0-trafico-camaras/resource/202088-1-trafico-camaras/download/202088-1-trafico-camaras.pdf) explica la identificación de cada cámara y la fecha de captura. La posición nominal por sí sola no acredita el error de posición, la altura ni la orientación del centro óptico. No se descargaron imágenes.

El 16 de diciembre se comprobó el [KML municipal](https://datos.madrid.es/dataset/202088-0-trafico-camaras/resource/202088-0-trafico-camaras), de 239.212 bytes, SHA-256 `26fda6927275b0ef5c9a964fdfc6e30c4e7725a16b00e8190be74101d978faf2`. La versión servida estaba fechada a las 17:40:05 UTC y puede variar. Elaboración propia sobre los 357 puntos distintos. Transformación al plano del proyecto y cruce con los límites de las celdas del catálogo, sin usar GT.

| Región | Posiciones dentro | Disco completo si el radio fuese 25 m | Tríos con distancia nominal ≥150 m en cada par de esos discos |
|---|---:|---:|---:|
| Centro | 15 | 13 | 253 |
| Retiro | 2 | 1 | 0 |

El margen de 25 m es una hipótesis para analizar cobertura. Los tríos no cuentan asignaciones de longitud ni avalan tomas. En Centro se podría estudiar una sustitución parcial si se aporta una cota trazable del soporte y el desplazamiento del objetivo, captura fechada y autorizada, perspectiva compatible con el protocolo y contraste independiente. En Retiro ni siquiera las posiciones nominales dan tres ubicaciones. Sigue haciendo falta otra fuente o toma delegada. Evitar cualquier texto o rasgo derivado de rótulos del sistema, identificadores y coordenadas.

Para repetir la criba en la raíz sobre un fichero local, ejecutar `python3 -IB fases/05_experimentos/Calibraciones/validar_separacion.py --inventario-kml < CCTV.kml`. El programa verifica la cartografía con el manifiesto, ignora los enlaces a imágenes y solo devuelve el resumen y la huella. Mantener el inventario público separado de las referencias reservadas.

#### Qué se puede comprobar en gabinete

El [Geoportal de Madrid](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CARTOGRAFIA_PRECISION) ofrece cartografía de precisión 1:500 en EPSG:25830. Consultar la cobertura efectiva en `17_ZONA_CARTOGRAFIA_PRECISION_P.SHP` y la procedencia de la geometría. La [ortofoto verdadera de 2025](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2025_10_20_VC) permite contrastar elementos visibles desde arriba con 10 cm de tamaño de píxel. Los [vuelos anuales del IGN](https://pnoa.ign.es/pnoa-imagen/ortofotos-pnoa-anuales) ayudan a comprobar la fecha pertinente. El IGN distingue [resolución y error cuadrático medio](https://pnoa.ign.es/pnoa-imagen/especificaciones-tecnicas-pnoa-anual-y-otros-productos). Ninguna de esas cifras acota por sí sola el error de una cámara peatonal. Comprobar si dos productos comparten el mismo vuelo o ajuste antes de considerarlos independientes. Confirmar fecha, permisos y cobertura por punto. Seis recortes del WMS se conservan para contraste local.

Una posibilidad sencilla es identificar en la toma un punto estable a ras del suelo medido respecto a la cámara y cotejarlo con una geometría levantada de forma independiente. Conservar la medida de esa relación y el control aparte. En arbolado denso, calles estrechas, obras o ante ambigüedad, pedir otra evidencia directa o usar la reserva predeclarada. Un mapa de la fachada o una captura del visor sin vínculo con la cámara dejan la comprobación pendiente.

#### Seis referencias alternativas de la Red Topográfica de Madrid

Se cotejaron el [inventario municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL), la capa de visuales, los croquis y las fotos de las reseñas. Datos del Ayuntamiento de Madrid, edición de junio de 2026. Se conservaron las fechas de revisión particulares de las reseñas. Los pares X e Y de seis marcas coinciden con el CSV a la precisión publicada y quedan dentro del marco regional. Se descartó la combinación de las marcas 7665 y 193 por tener solo 80,56 m entre ellas. La alternativa tiene un mínimo de 424,02 m entre marcas en los 15 pares.

Son referencias públicas propuestas. El GT de las cámaras sigue sin determinar. El error medio cuadrático de la señal topográfica no se puede atribuir a la toma de la reseña. El trípode aparece delante del fotógrafo. No usar la imagen como testimonio experimental ni el centro del trípode como posición de cámara. Custodia contrasta primero la independencia, las exclusiones y la vigencia de los apoyos. Si una foto digital fechada permite medir la separación de cámara y clavo con incertidumbre acotada, verificarla con un segundo apoyo independiente. En su defecto, una persona autorizada puede documentar una toma nueva desde la acera o el paseo, centrada sobre la señal o con desplazamiento medido. No ocupar la calzada.

| Banda | Sector propuesto | Vínculo a comprobar y control independiente |
|---|---|---|
| Centro corta | Jacinto Benavente | Identificar clavo y esquina del murete. Reservar la esquina del alcorque. |
| Centro media | Paseo de Bailén | Localizar el punto entre muro y fuente. Contrastar con la esquina de la acera. |
| Centro larga | Lavapiés | Vincular la posición al borde del parque infantil y contrastar con el registro del suelo. |
| Retiro corta | Acera de Alfonso XII | Exigir coincidencia entre acera, verja y base de farola. Comprobar la esquina del registro eléctrico. |
| Retiro media | Rosaleda | Contrastar borde, esquina de la escalera y la marca del pavimento. |
| Retiro larga | Paseo de Fernán Núñez | Referir al bordillo desde el paseo. Contrastar con la base de la farola y revisar posibles cambios del arbolado. |

El control no puede ser uno de los apoyos usados en el ajuste. Los radios de incertidumbre y las distancias se validan de nuevo con las posiciones reales de las cámaras, incluyendo el error de transferencia. La propuesta conserva las seis bandas y permite descartar o sustituir cualquier toma antes de su admisión. El titular no necesita viajar.

**Nuevo contraste del 15 de diciembre.** Origen de los datos, Ayuntamiento de Madrid, [Red Topográfica de Madrid](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) y [condiciones de reutilización](https://datos.madrid.es/pages/condiciones-generales-ayuntamiento-de-madrid). Edición de 1 de junio de 2026. El [CSV](https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/CARTOGRAFIA/RED_TOPOGRAFICA/RTM.csv) servido con fecha de modificación de 28 de julio ocupa 2.821.709 bytes. Contiene 5.285 registros, frente a los totales descritos en el metadato de la red. Se usaron solo las filas efectivamente disponibles. Cálculo local del lote (evidencia local) con las huellas, la procedencia y las fichas públicas, fuera de los montajes de inferencia.

Se encontraron 64 marcas sin indicador de túnel en la retícula de Centro y 15 en la de Retiro. Se compararon dos alternativas para el apoyo de Bailén manteniendo los otros cinco apoyos. Las dos conservan al menos dos visuales recíprocas por marca en el CSV. La distancia mínima nominal entre apoyos es 424,023 m. Si los centros coincidieran con las marcas y los radios fueran de 25 m, los 15 pares tendrían una separación inferior acotada por 374,023 m. Es un supuesto de planificación. Confirmar vigencia, visibilidad, desplazamiento, cotas y separación con las mediciones de las tomas reales. No se asignó ningún vértice a una cámara.

La [captura municipal de Plaza Mayor](https://www.madrid.es/portales/munimadrid/es/Inicio/El-Ayuntamiento/Notas-de-prensa/El-Ayuntamiento-disena-un-Visor-3D-de-la-Plaza-Mayor-para-mostrar-el-escaneado-mas-detallado-realizado-hasta-ahora-a-sus-fachadas-y-soportales/?vgnextchannel=6091317d3d2a7010VgnVCM100000dc0ca8c0RCRD&vgnextfmt=default&vgnextoid=9e88c41c7dc8d810VgnVCM2000001f4a900aRCRD) incluye imágenes esféricas y escaneado estático. La densidad de puntos publicada no da la incertidumbre de la posición de cada cámara. No se acreditaron estaciones y controles por toma a partir del [visor](https://experience.arcgis.com/experience/079587285e6b4ed8a1cdbc6b38eca742/page/INICIO/). No se descargaron imágenes. La opción de una única toma de datos delegada para el lote sigue abierta.

#### Propuesta de visita delegada con seis apoyos de superficie

El segundo cotejo geométrico (evidencia local) del 16 de diciembre identifica una debilidad en los dos planes anteriores. En Retiro larga, las dos visuales recíprocas del punto de Fernán Núñez forman un ángulo agudo de solo **0,129°**. Ser distintas y no exactamente colineales resulta insuficiente para obtener un buen contraste transversal.

Se mantuvieron cinco apoyos del plan con Sol y el carril bici de Bailén. De las cinco sustituciones de Retiro larga que mejoran el peor ángulo y superan los filtros geométricos, se propone la más cercana cuya reseña menciona acera. Está en Alfonso XII con Claudio Moyano, a 332,322 m de la marca inicial. No se modifica la asignación de reservas. La selección de visuales (evidencia local) maximiza el seno al cuadrado del ángulo por marca. Cada referencia se evaluó con pares recíprocos de la red municipal sin indicador de túnel.

| Medida en gabinete | Resultado |
|---|---:|
| Apoyos principales y auxiliares distintos | 6 y 12 |
| Ángulo agudo en Retiro larga | 27,958° |
| Menor ángulo de los seis pares | 20,160° |
| Menor separación nominal entre apoyos | 677,078 m |
| Cota inferior de los 15 pares al descontar 66 m de desplazamiento y 25 m de incertidumbre por toma | 495,078 m |
| Cámaras acreditadas | 0/6 |

El orden de visita (evidencia local) minimiza la suma de segmentos rectos entre las seis marcas. Entre las 720 permutaciones de la alternativa se obtienen 4.498,9 m pasando por las bandas media, corta y larga de Centro y después larga, corta y media de Retiro. La cifra no estima distancia a pie ni acredita acceso, conservación o visibilidad actuales. Las hojas de apoyo se encuentran bajo custodia, separadas del CSV de cámaras.

En cada punto hace falta medir la posición efectiva de cámara y justificar su cota. Una visual usada en el ajuste queda excluida como comprobación independiente. Si se usan ambas, reservar otro control. Recalcular región y separación con las mediciones reales y las particiones reservadas. Los 66 m son un margen de planificación, no una tolerancia para admitir una toma.

#### Alternativa de superficie del 16 de diciembre

En la red municipal citada arriba, dos visuales recíprocas del apoyo de Jacinto Benavente tienen informado el campo de túnel. En la planificación exterior se apartaron esas visuales. Tras contrastar las 5.285 filas, 29 alternativas de Centro cumplían los filtros de gabinete para ambas opciones de Bailén. Se propone estudiar el apoyo de Puerta del Sol junto a Carretas. El cambio de apoyo no modifica la hoja en custodia, las reglas de selección ni el orden de las reservas.

| Opción de Bailén con Sol | Apoyos auxiliares distintos | Margen mínimo al borde | Desplazamiento común de planificación | Separación inferior de los 15 pares |
|---|---:|---:|---:|---:|
| Hacia Cuesta de San Vicente | 14 | 108,148 m | 83 m | 208,022 m |
| Junto al carril bici | 15 | 104,423 m | 79 m | 216,022 m |

El cálculo reproducible (evidencia local) conserva resultados agregados (evidencia local). Cada apoyo principal tiene por lo menos dos visuales recíprocas sin indicación de túnel y una pareja no colineal en planta. Falta comprobar su visibilidad actual y su calidad para una medición. La separación hipotética se obtiene restando a 424,022 m dos veces el desplazamiento de planificación más 25 m de incertidumbre total por toma. Esos 25 m deben incluir el error de transferencia. Ninguna cámara está situada mediante este cálculo.

La hoja recibida (evidencia local) sigue sin posiciones acreditadas. Al usar `--cobertura`, el [validador](validar_separacion.py) ya impide marcar el lote listo si algún disco de incertidumbre está enteramente fuera del catálogo. Los casos en el borde exigen revisión individual. Se mantienen los requisitos de procedencia, independencia y control reservado.

#### Control de las fuentes y la recepción a distancia

Las seis fotografías extraídas de las reseñas topográficas tienen 1.224 × 824 píxeles. La copia incrustada no proporciona EXIF de posición, focal, modelo o fecha aprovechable. La fecha de revisión de la ficha y el error del clavo no determinan estos datos de la toma. El [inventario de cámaras municipales](https://datos.madrid.es/dataset/202088-0-trafico-camaras) y su [ficha técnica](https://datos.madrid.es/FWProjects/egob/Catalogo/Transporte/Trafico/Ficheros/Estructura_C%C3%A1maras.pdf) ofrecen otra vía de localización. El corte local del KML del 13 de diciembre contiene 357 entradas. Quince caen en el rectángulo de Centro y dos en el de Retiro. Estos rectángulos no acreditan el distrito. El conjunto no aporta una cota por cámara suficiente para aceptar las seis posiciones. Se conserva solo como contraste de cobertura de desarrollo. No se usará la disponibilidad de cámaras para elegir la cohorte oficial.

En el entorno de custodia se puede aplicar el control estructural al CSV de seis tomas.

```bash
python3 -IB fases/05_experimentos/Calibraciones/validar_separacion.py --recepcion < "$HOJA_PRIVADA"
```

El control devuelve agregados de trazas y pares. Comprueba los estratos, radios, sellos, identificadores y fechas con zona. Rechaza reutilizar el ajuste como control y permite compartir la política de exclusión. La autenticación del revisor, el contraste de la pose y la independencia entre particiones exigen comprobar las fuentes. Un lote completo solo está listo para ese cotejo.

El custodio puede cruzar el mismo lote con posiciones de desarrollo, pilotos y reservas ya autorizadas, sin incluir nombres, fotografías ni identificadores. En la copia privada de trabajo, proyectar únicamente las columnas `sistema,x_o_longitud,y_o_latitud,incertidumbre_m` en EPSG:25830. Incluir el radio acreditado de cada referencia histórica aunque supere 25 m. La cota máxima de 25 m sigue vigente en las seis cámaras nuevas.

```bash
python3 -IB fases/05_experimentos/Calibraciones/validar_separacion.py \
  --recepcion --referencias "$PROYECCION_RESERVADA" < "$HOJA_PRIVADA"
```

Para cotejar también el material recibido, añadir `--archivos "$LISTA_PRIVADA"` a la orden anterior. La lista local contiene exclusivamente las rutas a los archivos designados, una por línea, sin repetir la política común de exclusión. Se comprueban por SHA-256 los originales, lecturas, controles reservados y exclusiones de la hoja sin duplicar archivos. Se rechazan enlaces, sustituciones, huellas ajenas y repeticiones. La salida informa de totales. No incluir rutas, originales ni coordenadas en Git. La [prueba del lote](tests/test_separacion_calibracion.py) usa 19 archivos artificiales. El balance de la hoja disponible (evidencia local) sigue en cero posiciones acreditables.

##### Recepción de dos registros conjuntos

El [formato agrupado aprobado](../../../docs/DECISIONS.md#2026-12-18--recepción-de-dos-registros-conjuntos) permite recibir una sola vez el registro de medidas y otro de control independiente. Conservar la plantilla original. En la copia de `tomas.csv`, repetir en las seis filas el SHA-256 del primer archivo en `lecturas_sha256` y el del segundo en `control_reservado_sha256`. Las fotos mantienen sus seis huellas distintas. Con una política de exclusión común, la lista de archivos tiene nueve rutas distintas. La modalidad individual sigue vigente.

Los originales agrupados son dos CSV UTF-8 con cabecera única, seis filas en cualquier orden y hasta 1.000.000 de bytes por registro en este lector. Los dos deben identificar la toma mediante `id_opaco`, `fecha_con_zona` de la captura y `foto_sha256`. Conservar los valores de la hoja, incluidos decimales y zona horaria. Mantener el instante del control separado del de la captura.

| Registro | Columnas adicionales que se cotejan con la hoja |
|---|---|
| Lecturas | `sistema`, `x_o_longitud`, `y_o_latitud`, `incertidumbre_m`, `metodo`, `justificacion_cota` |
| Control independiente | `revisor_independiente`, `cotejo_y_discrepancia` |

```bash
python3 -IB fases/05_experimentos/Calibraciones/validar_separacion.py \
  --recepcion --registros-conjuntos --archivos "$LISTA_PRIVADA" \
  --cobertura --referencias "$PROYECCION_RESERVADA" < "$HOJA_PRIVADA"
```

Para evitar transcribir las seis lecturas y los seis controles, añadir `--incorporar-csv "$LECTURAS" "$CONTROL"` a la orden anterior. Las dos rutas deben figurar literalmente en `LISTA_PRIVADA`. La hoja conserva el código opaco, la huella de foto y la fecha con zona de cada toma. El [validador](validar_separacion.py) enlaza las filas por código, coteja foto y fecha e incorpora en memoria los ocho campos adicionales y dos huellas por toma. Rechaza discrepancias, omisiones y duplicados. Conserva intactos los tres originales. La medición y su control deben proceder de responsables independientes.

La función `huellas_extractos` permite reproducir en custodia el SHA-256 de cada extracto. Usa la lista JSON formada por el nombre del campo de huella, la huella del archivo íntegro y la fila completa, con claves ordenadas, separadores compactos y UTF-8. El informe devuelve solo el recuento y la huella de las doce huellas ordenadas y concatenadas. Cotejar el origen, el permiso, la documentación de la medida, la discrepancia y la independencia en los originales. El resultado `listo_para_cotejo` permite iniciar esa revisión. Una transcripción de una hoja de planificación carece de valor como medición.

Cuando el catálogo de Madrid esté disponible, añadir `--cobertura` a la misma orden para cotejar el disco de incertidumbre con la retícula de la región declarada. Se validan los tres manifiestos y la continuidad de las dos retículas. La salida solo incluye recuentos de discos contenidos, exteriores, de borde incierto y ausentes. Un contacto exterior puntual se reserva para revisión. El diagnóstico no modifica la regla de los 100 m ni acredita ninguna posición. Plantilla pendiente (evidencia local) y pruebas (evidencia local).

El campo `cruce_reservado` resume seis comparaciones por referencia, con la misma regla de 100 m. Una fila de control incompleta invalida el cálculo. Un conflicto, una separación indeterminada o una toma ausente deja el lote pendiente. El resultado depende del inventario aportado. Solo custodia puede confirmar su cobertura, el origen de las posiciones y la ausencia de coincidencias de serie o de derivados.

#### Cobertura digital de los seis sectores

La comprobación local (evidencia local) utiliza las etiquetas públicas históricas y los 663 polígonos de `17_ZONA_CARTOGRAFIA_PRECISION_LT_P.shp`, nombre efectivo de la capa poligonal LT en el ZIP municipal. Se comprobaron los CRC, la proyección y las seis miniaturas de partida. Las ortofotos de los seis sectores (evidencia local) muestran 200 m por lado a 600 píxeles. La resolución de entrega es de unos 33 cm por píxel. La menor separación nominal de los 15 pares es 266,34 m. Faltan radios de incertidumbre acreditados y el cotejo con las demás particiones. La selección de la toma debe seguir el orden de custodia.

| Sector y banda | Cobertura LT en la etiqueta histórica | Alternativa digital y mínima intervención si falla |
|---|---|---|
| Centro · Puerta Cerrada · corta | Fuera | Cruce y alineaciones distinguibles, suelo en sombra. Buscar toma con posición de cámara vinculada al borde de acera. Si falta, medir desde dos referencias fijas y reservar un control. |
| Centro · Plaza de España · media | Dentro, a 15,5 m del límite | Priorizar una toma fechada con registro de cámara y vínculo verificable a los cruces de paseo. Comprobar la geometría concreta del sector y reservar un punto independiente. |
| Centro · Plaza de la Paja · larga | Fuera, a 4,9 m del límite | Una toma posterior a la obra evita reconstruir el drenaje de 2020. Acreditar su relación con esquinas y pavimento actuales. |
| Retiro · Don Enrique II · corta | Fuera | Las copas impiden deducir la cámara respecto a la estatua. Verificar primero la independencia con las reservas aplicables. Priorizar una toma medida con apoyo en un cruce despejado. |
| Retiro · Palacio de Cristal · media | Fuera | El contorno de la orilla permite contraste. La posición requiere una vista autorizada con enlace medido a un hito fijo de esa orilla. |
| Retiro · Estanque Grande · larga | Fuera | Los bordes y la esquina de los paseos son visibles. Elegir una toma de tierra firme con posición documentada o medirla en el paseo. Descartar poses ambiguas. |

Fuente de los datos cartográficos y ortofotos, Ayuntamiento de Madrid. Cartografía de 1 de noviembre de 2026 y vuelo de la Comunidad de Madrid de septiembre y octubre de 2025. [Condiciones municipales](https://datos.madrid.es/pages/condiciones-generales-ayuntamiento-de-madrid). Las distancias son cálculos locales en EPSG:25830. La presencia en una capa no certifica el año de cada elemento, la cámara ni el contraste independiente.

Para evitar el cálculo manual, [validar_separacion.py](validar_separacion.py) lee directamente la plantilla existente en custodia. Usa EPSG:25830 y radios positivos de hasta 25 m. Una fila sin medición deja sus pares pendientes. La salida solo incluye recuentos, sin ubicaciones ni claves. Un resultado favorable bajo los radios introducidos no acredita su procedencia ni cubre las demás particiones. Ejemplo sin datos, desde la raíz.

```bash
python3 -IB fases/05_experimentos/Calibraciones/validar_separacion.py < .runtime/intervencion-1312/Plantilla-calibracion-propuesta.csv
```

#### Procedimiento para las seis referencias

1. **Fijar el orden.** El titular registra en custodia el marco y orden de reservas aprobados, causas de exclusión y sustitución dentro del mismo estrato antes de consultar rankings. Conservar la semilla 20261129 y documentar cualquier enmienda al marco. No desplazar puntos para aprovechar fotos disponibles. Una corta de 25–45 palabras, una media de 55–85 y una larga de 100–140 en Centro, y lo mismo en Retiro. Usar una copia de la plantilla vacía de seis filas (evidencia local) exclusivamente bajo custodia.
2. **Verificar la referencia digital o encargar la toma.** Conservar el original digital y el registro de posición mediante una fuente trazable. Si se necesita una medición directa, entregar al colaborador solo el código y encargo autorizados para cada parada. Desde el exterior, registrar fecha y hora con zona, autor y permiso, foto original amplia, posición de la cámara, sistema de referencia, instrumento, método, lecturas originales y precisión reportada. Si se usa orientación, documentar rumbo, norte de referencia e incertidumbre. Tomar vistas complementarias solo desde la misma posición y fecha. Guardar originales y SHA-256 por canal privado. Si no se alcanza el punto, documentarlo sin improvisar otro.
3. **Reservar el contraste.** Por ejemplo, usar como medida primaria la posición GNSS documentada y como control ajeno a ella distancias medidas a hitos estables, localizados en cartografía independiente. El revisor contrasta la solución sin usar el control para ajustar. Registrar método, correspondencias, ambigüedad, discrepancia, fecha del soporte, errores de lectura, transformación, desplazamiento y justificación de la cota horizontal total ≤25 m. Repetir la misma lectura o promediar un sesgo no demuestra la cota. Si hay discrepancia sin explicar, dejar pendiente. Si se reajusta, hace falta otro control reservado.
4. **Comprobar independencia.** Con posiciones en EPSG:25830 y radios acreditados usar el [límite inferior](../PHASE5_GEOGRAPHIC_EVALUATION.md#sensibilidad-de-separación-para-la-recepción-de-campo) `max(0, d − r₁ − r₂) ≥ 100 m` en los 15 pares y frente a desarrollo, pilotos y reservas aplicables. Si la cota es inconcluyente, mejorar medición o aplicar la sustitución predeclarada. Custodia comprueba los registros autorizados y vuelve a cotejar al admitir la cohorte futura. Mantener independientes los dos pares campo–gabinete y los casos de diálogo. No se han seleccionado ubicaciones oficiales.
5. **Admitir y comprobar.** Excluir fotos, secuencias y derivados de DialogueVPR y VLM. Separar GT, archivos y correspondencias. Para el texto sintético usar solo vistas saneadas con nombre opaco y banda. Revisar cada afirmación, longitud y límite de 300 tokens de CT2L. El titular revisa personalmente referencia y texto. El [contraste de calibración](../PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-independiente-con-descripciones-sintéticas) requiere su propia autorización. Separar recepción, admisión y resultados. El contraste con observador espera a su acreditación.

**Alcance.** El cambio afecta solo a las seis calibraciones. Mantener el piloto de dos pares y las 50 plazas separados. Las secciones históricas conservan los criterios que se aplicarían a las fotos antiguas si se recuperan.

## 17. Experimentos

### Recepción comprobada el 9 de diciembre

El cotejo del manifiesto, el índice y 50 fichas verificó sus huellas, la
identidad y el orden de cada plaza. Hay 25 fichas de Centro y 25 del Retiro,
con 8 cortas de 25–45 palabras, 9 medias de 55–85 palabras y 8 largas de
100–140 palabras por región. Las bandas corresponden a plazas de la muestra.
Las 50 fichas figuran como `pendiente_asignacion`, con punto y adjuntos
vacíos. El esquema guarda la banda y ocho controles de recepción, con cero
recibos vinculados y sin un campo de texto literal. Las hojas de recepción
tienen vacíos los IDs de originales, la exclusión y la revisión personal
en las 50 filas. Las 21 filas de calibración carecen de lecturas, revisor,
original marcado y comprobación de correspondencia.
Cotejo por recuentos y huellas (evidencia local).

El titular ejecutó esta lectura bajo `atlas-custody` y confirmó que el nombre
`descripciones-textuales-definitivas-50.jsonl` está ausente. El registro
de recepción mantiene cero textos definitivos asentados y cero expedientes
asignados o admitidos. Este comando comprueba el nombre canónico.

```bash
sudo -u atlas-custody /usr/bin/find /srv/atlas-tfg/atlas-custody -xdev \
  -type f -name descripciones-textuales-definitivas-50.jsonl \
  -exec /usr/bin/wc -l -- {} \; -exec /usr/bin/sha256sum -- {} \;
```

El 9 de diciembre el titular comunicó el resultado autenticado del inventario general con cero ficheros examinados, cero candidatos, dos directorios excluidos, cero ficheros sobre límite y cero errores. El despliegue declara dos hijos directos. El directorio `development` pertenece a root y conserva una referencia de desarrollo de Centro. El directorio `results` está excluido por nombre y dedicado a la custodia de resultados. Ambos son ajenos al canal de recepción de los 50 literales. Esta identificación procede del manifiesto de instalación y de los filtros del programa. La salida agregada carece de nombres y el contenido de esos directorios permanece en custodia. [Inventario de instalación](../../../config/pgx_custody/inventory.json) · [Filtros del inventario](audit_custody_descriptions.py).

#### Borradores y revisión personal

Desde la raíz del proyecto, ejecutar el inventario bajo la cuenta de custodia.
La salida contiene identificadores opacos, formatos, tamaños, huellas y
recuentos por archivo y carpeta opaca. Reconoce JSON, JSONL, NDJSON, CSV y TSV,
incluidos conjuntos de un archivo por descripción. Cuenta líneas de TXT y MD
y enumera por formato documentos de oficina, PDF y archivos empaquetados. Una
huella corresponde al archivo completo. Un campo literal reconocido o una
línea de texto se registra como indicio de borrador, sujeto a revisión. Las
tablas incompletas aparecen con su recuento observado. Para archivo opaco o
formato sin parsear, el número de descripciones queda sin valor.

```bash
audit=fases/05_experimentos/Calibraciones/audit_custody_descriptions.py
sudo -u atlas-custody /usr/bin/python3 -I -B - < "$audit"
```

El inventario excluye la bóveda de Centro E0 en `results`, H38–H61, las
rutas identificadas como reservadas o de referencias, los enlaces y los
montajes ajenos. Los errores y los ficheros que superan los límites de
lectura se contabilizan. Se puede comunicar únicamente el JSON del inventario.
La revisión personal se ejecuta en el terminal del titular, con el
`candidate_id` y el `sha256` cotejados en la salida. Muestra la ruta privada
y, en formatos estructurados reconocidos, solo los literales con IDs opacos.
Para los demás formatos, la ruta permite abrir el original bajo custodia.
La salida de revisión permanece en el terminal personal.

```bash
sudo -u atlas-custody /usr/bin/python3 -I -B - --review "$candidate_id" "$file_sha256" < "$audit"
```

La ruta de entrega y revisión personal de la compilación final será
`/srv/atlas-tfg/atlas-custody/descripciones-textuales-definitivas-50.jsonl`.
El custodio materializa allí el lote revisado con modo `0600`. Cada línea
contiene el ID opaco y el literal. La correspondencia con los puntos y las
referencias geográficas se sella en un expediente de custodia separado.
La revisión final se hace en la terminal personal tras materializar el lote.

```bash
sudo -u atlas-custody /usr/bin/env LESSSECURE=1 /usr/bin/less -- \
  /srv/atlas-tfg/atlas-custody/descripciones-textuales-definitivas-50.jsonl
```

Para cada plaza, completar la asignación del marco, la fuente y el permiso,
la posición con incertidumbre, la perspectiva y fecha, el texto literal y
su trazabilidad, la independencia, la exclusión fotográfica y el dictamen
del custodio. El titular coteja el literal con su original y confirma que
se conserva el reparto por región y longitud antes de sellarlo. La tabla
de correspondencias y las coordenadas quedan en el expediente geográfico.
[Código del inventario](audit_custody_descriptions.py).

#### Alternativa de recepción remota para revisión

Priorizar un testigo local independiente con una toma original fechada
desde el punto asignado, rumbo registrado, descripción literal y medida
de posición con incertidumbre. Puede entregar desde Madrid sin que el
titular tenga que viajar. El custodio sella los originales y coteja por
separado la geometría, los referentes persistentes y la exclusión
fotográfica. La vía de gabinete admite un literal sintético de Codex sobre
una vista saneada, fechada y autorizada, con revisión humana posterior.
El redactor accede a la vista y a la banda de longitud. El custodio
separa posición, cartografía y metadatos e impide que esas vistas y
sus derivados alimenten la recuperación. Se conservan las incertidumbres
del encuadre.

Para la referencia independiente, el catálogo municipal aporta
levantamientos en EPSG:25830 a escalas de 1:250 a 1:1.000. El PNOA anual
aporta fechas y contraste planimétrico y su LiDAR permite cotejar cotas,
descartando las fuentes que carezcan de correspondencia temporal. El
custodio conserva fecha, licencia, pose, incertidumbre propagada y un
control independiente de los elementos usados en el ajuste. Los planos
y las ortofotos sirven para verificar geometría y fecha. Los detalles
visuales y las oclusiones requieren la vista original correspondiente.
[Levantamientos municipales](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
[Ortofoto anual](https://pnoa.ign.es/pnoa-imagen/ortofotos-pnoa-anuales) ·
[Especificaciones LiDAR](https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas).

El titular autorizó el contraste del método remoto de acreditación de la
pose en dos pares, uno por región. La ampliación a las 50 plazas requiere
otro acuerdo tras medir el error y examinar los dos dictámenes ciegos.
Se conserva el reparto 25/25 y 8/9/8 por región, los ocho controles
de admisión por ficha y la revisión de los literales desde
`atlas-custody`. [Protocolo y responsables provisionales](../PHASE5_GEOGRAPHIC_EVALUATION.md#encargo-y-responsabilidades-provisionales).

##### Circuito propuesto para obtener los expedientes

| Responsable | Entrega por plaza | Comprobación antes de admitir |
|---|---|---|
| Custodio | ID opaco, orden del marco, región y banda de longitud. Asigna el punto y conserva su coordenada privada. | Mantiene 25 puntos por región y respeta el orden de sustitución sellado. Comprueba exclusiones y la separación de 100 m donde la exige el marco. |
| Testigo local | Original de la vista, fecha, permiso, método y lecturas de la posición, rumbo si procede y un literal propio en español. Vincula cada afirmación observable a una toma o a la observación directa. | La pose describe el punto del observador, con incertidumbre acreditada de hasta 25 m. La ficha conserva lo que el testigo vio y qué aspectos quedaron indeterminados. |
| Redactor remoto con acceso solo a la vista saneada | Literal en español a partir de una vista independiente, sin ranking ni coordenadas. Señala en el original los detalles que sustentan el texto. | Fecha, pose y licencia verificadas por custodia. Una segunda persona coteja referentes, visibilidad, afirmaciones y negaciones. Las vistas ausentes u ocultas se conservan como incertidumbre. |
| Revisor geográfico | Posición, CRS, fecha, método, lecturas e incertidumbre. Contrasta al menos un referente que no entró en el ajuste de pose. | Vincula la vista y la posición con una fuente topográfica o una medición independiente. Comprueba la cobertura y calidad de esa fuente en la fecha del caso. |
| Titular | Dictamen sobre el texto literal y su procedencia desde la cuenta de custodia. | Equilibrio 16 cortas, 18 medias y 16 largas. Los 50 literales y la tabla geográfica se sellan por separado y se comprueba su correspondencia por ID. |

La primera entrega se puede obtener encargando a una persona en Madrid
las tomas y lecturas que requieren campo, con las láminas existentes para
agrupar las comprobaciones. Priorizar Don Enrique II frente a plaza 24,
Estanque Grande y la correspondencia del drenaje de Plaza de la Paja.
En paralelo, el custodio busca candidatos en el archivo recibido y en el
índice de vistas fechadas. Del cruce previo surgieron 33 puntos del Centro
y 21 del Retiro con una cámara archivada a 25 m o menos. La pose y la
independencia todavía se acreditan punto por punto. Mantener en las seis
calibraciones los puntos de ajuste, los controles y los umbrales de la
tabla de mediciones. [Cobertura observada](../PHASE5_GEOGRAPHIC_EVALUATION.md#preparación-de-expedientes-con-fuentes-visuales-autorizadas).

El piloto de campo y gabinete por región detalla las dos paradas de
desarrollo, la revisión ciega y los criterios para decidir sobre la
ampliación. [Piloto autorizado y condiciones para la ampliación](../PHASE5_GEOGRAPHIC_EVALUATION.md#piloto-propuesto-de-campo-y-gabinete-por-región).

Las 21 condiciones de la tabla corresponden a las seis
reconstrucciones del método anterior. La fila 4 admite una comprobación de
gabinete con el punto 3D archivado y la pose de la fila 1. Las filas 2–3,
6, 8–9, 12 y 20 pueden combinar cartografía o fotografías fechadas con el
contraste de correspondencia y la medida pendiente. Con las fuentes actuales,
las filas 1, 5, 7, 10–11, 13–19 y 21 necesitan una toma o medición de campo.
Completar varias filas durante la misma visita conserva sus referencias y
controles independientes.

Para Plaza de la Paja, la memoria de inversión de febrero de 2021 documenta
actuaciones de control de escorrentías. La memoria de ejecución identifica
el contrato **101/2021/01880**. Esto permite solicitar al custodio el plano
del estado previo y el plano ejecutado del drenaje por número de expediente.
La identidad geométrica con la marca de 2020 sigue pendiente. El índice de
levantamientos municipales permite comprobar cobertura y fecha antes de usar
una lámina topográfica como apoyo. La búsqueda por denominación en el índice
no devolvió una entrada con los nombres de Plaza de la Paja, Costanilla de San
Andrés, Estanque Grande o Palacio de Cristal. Una entrada con otro nombre
todavía podría cubrir el área. Cada sustitución de referencia que cambie
el protocolo requiere revisión del titular antes de aplicarse.
[Memoria de inversión](https://www.madrid.es/UnidadesDescentralizadas/JuntaDeGobierno/ProyectosNormativos/Modificaciones%20presupuestarias/ficheros/Expediente%20SC%2012%2C7%20%282295%29.pdf#page=4) ·
[Memoria de ejecución](https://www.madrid.es/UnidadesDescentralizadas/Presupuestos/EjecucionPresupuestaria/MemoriasCumplimientoObjetivos/Ficheros/MCO_2021_Volumen_2.pdf#page=8) ·
[Índice de levantamientos](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL).

La nota municipal del 29 de noviembre de 2021 concreta que el proyecto
preveía sustituir las rejillas existentes por drenajes lineales y repavimentar
la Costanilla de San Andrés. Para las filas 11 y 12, el contraste de gabinete
puede usar los planos del estado previo y de obra ejecutada junto con una
vista fechada anterior a la reforma. Una medida actual del drenaje requeriría
acreditar primero que corresponde a la marca de 2020. Con la documentación
pública localizada sigue pendiente esa identidad geométrica.
[Proyecto de remodelación del Ayuntamiento](https://www.madrid.es/portales/munimadrid/es/Inicio/Actualidad/Noticias/Mas-espacio-para-el-peaton-y-recuperacion-de-zonas-verdes-en-la-plaza-de-la-Paja/?vgnextchannel=a12149fa40ec9410VgnVCM100000171f5a0aRCRD&vgnextfmt=default&vgnextoid=4b27252dbbb6d710VgnVCM2000001f4a900aRCRD).

El anexo del estudio municipal de terrazas de 2022 aporta una segunda
fuente para las filas 11 y 12. La página 9 muestra dos rejillas antes de
las obras, una junto a bolardos y otra al pie del arbolado. Las páginas
9 y 10 muestran después la plaza con bandas de adoquín. Las láminas 2 y 3
en las páginas 7 y 8 sitúan las terrazas y el entorno de la Costanilla de
San Andrés a escala 1:300. La evidencia permite identificar referentes
persistentes para cotejar en gabinete y preparar la visita. Las fotos
aportan fecha relativa a la reforma y los planos describen la ordenación
de terrazas. Sigue pendiente ligar la rejilla marcada en el original de
2020 a la documentación de obra y acreditar sus extremos o su pérdida.
La copia consultada tiene SHA-256
`fa49ef414751c2be11d1c22f7121f6cd4e9dee40e6f7d508a58fd9c42d87b929`.
[Anexo del estudio 71 EOC 01.01](https://transparencia.madrid.es/UnidadesDescentralizadas/UDCBOAM/2019Junio/Areas/Vicealcaldia/2022/21-07-15%20ANEXO-%20Estudio%20de%20ordenaci%C3%B3n%20conjunta%20Plaza%20de%20la%20Paja%20.pdf#page=9).

Para solicitar el expediente **101/2021/01880**, pedir los planos de estado
previo y obra ejecutada del drenaje de Plaza de la Paja y Costanilla de San
Andrés, con fecha, sistema de referencia y escala, el acta de recepción y las
fotografías marcadas de antes y después que consten en el expediente. Las
ortofotos anuales pueden ayudar a alinear las fuentes por fecha. La
correspondencia exacta de la rejilla requiere la pieza marcada en el original.
[Solicitud de acceso a información pública municipal](https://sede.madrid.es/portal/site/tramites/menuitem.1f3361415fda829be152e15284f1a5a0/?vgnextchannel=23a99c5ffb020310VgnVCM100000171f5a0aRCRD&vgnextfmt=default&vgnextoid=48422ee1f6851510VgnVCM2000000c205a0aRCRD) · [Ortofotos anuales del IGN](https://pnoa.ign.es/pnoa-imagen/ortofotos-pnoa-anuales).

El Palacio de Cristal sigue cerrado por restauración. Las filas 19–21
pueden comprobarse desde la orilla pública si se ven los referentes y se
puede reproducir la toma. Si el vallado impide una comprobación, registrar
el punto accesible, la obstrucción y la fecha. Una vista archivada o una
planta métrica solo puede sustituir la comprobación si el custodio acredita
la correspondencia, la fecha y la incertidumbre necesarias.
[Estado de las sedes del Retiro](https://www.museoreinasofia.es/visita/sedes-parque-retiro/).

### Mediciones y revisión independiente

El orden de la tabla coincide con la hoja de campo. La primera visita del
Retiro debe resolver **Don Enrique II frente a la plaza 24** y el **límite
de 25 m del marco en Estanque Grande**. En Centro conviene comprobar primero
si el drenaje de 2020 de Plaza de la Paja conserva correspondencia y si se
puede reconstruir la escena. Siete filas tienen apoyo parcial y tareas
mixtas, doce se derivan a campo con las fuentes disponibles, una admite
revisión remota y una requiere un antecedente histórico además de campo.

| Fila y lugar | Elemento, medida y procedimiento | Precisión y evidencia que se entrega | Vía y efecto en la admisión |
|---|---|---|---|
| 1 · Plaza de España | Reproducir el encuadre con M2 y el borde de la jardinera. Medir posición, altura del objetivo y rumbo. | Referencia horizontal ≤25 m con incertidumbre acreditada, altura registrada y rumbo con incertidumbre. Foto general, lecturas y marcas del bordillo y M2. | Campo. El rumbo EXIF contradice el ajuste y la pose bloquea la calibración. |
| 2 · Plaza de España | Usar la base municipal de M2 tras identificar el apoyo. Vincular base, unión del farol central y coronación. Medir alturas relativas. | Verificar variación en el ajuste con ≤20 px RMS y control de cúpula ≤60 px. Entregar detalle de brazos, placa si existe, método y cotas con incertidumbre. | Mixta. La base está contrastada entre levantamientos. Las alturas y la identidad visual del remate bloquean el ajuste. |
| 3 · Plaza de España | Marcar la terminación de la jardinera en el original y el trazado 3D de 2022. Medir un segundo punto terrestre transversal. | El borde reproyectado debe cruzar la banda de la lámina. Adjuntar ambas marcas, medidas y datum de altura. | Mixta. El trazado de 2022 acota el borde. Falta la correspondencia física y el segundo apoyo. |
| 4 · Plaza de España | Revisar en gabinete la marca de cúpula de la Real Compañía Asturiana de Minas con el punto 3D archivado. Reservarla fuera del ajuste. | Residuo ≤60 px en la lámina empleada. Devolver la marca independiente y el cálculo con la pose recibida. | Remota. El control bloquea la calibración si falla. Puede revisarse sin medir la cúpula en campo. |
| 5 · Puerta Cerrada | Reproducir desde el sector sureste la placa y las dos caras. Levantar cámara, rumbo y altura. | Posición ≤25 m con incertidumbre y encuadre reproducible. Entregar original y lecturas vinculadas a la placa. | Campo. Las hipótesis de orientación y la discrepancia del remate impiden admitir la pose. |
| 6 · Puerta Cerrada | Ligar las tres esquinas inferiores del zócalo al contorno municipal y medir la cota del suelo al pie. | Identificar las mismas esquinas en planta y foto. Entregar coordenadas, cotas, incertidumbres y detalles marcados. | Mixta. El contorno municipal ayuda en planta. La cota y su pieza física se verifican en sitio. |
| 7 · Puerta Cerrada | Medir cotas relativas de la arista superior de la cornisa en las caras visibles, con el mismo cero que el zócalo. | Declarar error vertical y distancia de observación. Fotografiar las caras y marcar la arista y la base usadas. | Campo. La nube disponible acota el pedestal y deja abierta la correspondencia de la cornisa. |
| 8 · Puerta Cerrada | Cotejar la arista superior del anillo con su geometría municipal. Medir la cruz completa desde suelo común, como control reservado. | Propagar los errores de cota y marcado y reevaluar el remate frente al límite del ensayo de 200 px. Entregar perfil y lecturas. | Mixta. El anillo tiene geometría municipal. El remate falla por amplio margen y requiere verificación. |
| 9 · Puerta Cerrada | Confirmar el portal 13 con el Callejero y medir el extremo de la rejilla transversal ligada a la toma. Mantener ambos como controles. | Marcar umbral y extremo exacto en la lámina. Entregar original de detalle, sistema, incertidumbre y fecha. | Mixta. El portal está localizado. La capa consultada deja la rejilla pendiente. |
| 10 · Plaza de la Paja | Reproducir el fondo y desnivel de 2020. Levantar cámara, rumbo y cota desde referencias persistentes. | Posición ≤25 m con incertidumbre. Entregar perfil local, foto repetida y referencias fechadas. | Campo. La reforma y el rumbo EXIF obligan a contrastar la reconstrucción. |
| 11 · Plaza de la Paja | Ligar el drenaje de 2020 a una fuente anterior a la reforma de 2021. Medir sus dos extremos o su eje y longitud si persiste, y un segundo referente terrestre transversal. | Entregar fuente histórica fechada, croquis con ambas marcas e incertidumbre horizontal y vertical. Si desapareció, documentar la pérdida para que custodia evalúe otra vista. | Archivo histórico y campo. Las fuentes recuperadas acotan una franja. Sin correspondencia acreditada queda abierta la pose de 2020. |
| 12 · Plaza de la Paja | Repetir la vista de la Costanilla de San Andrés y registrar continuidad o sustitución del drenaje. Usar un control fuera del ajuste. | Vista antes y después con escala, fecha y marcado del mismo borde o motivo documentado de pérdida. | Mixta. Fotos y planos datan el acceso. La persistencia y el control físico quedan por comprobar. |
| 13 · Estanque Grande | Reproducir la panorámica de 2026 desde la pose municipal. Medir cámara y distancia al punto del marco. | La incertidumbre de la pose debe permitir situar todo el intervalo a un lado de 25 m. Entregar coordenadas, incertidumbre y panorama de contraste. | Campo prioritario. El intervalo archivado de 24,22–26,04 m cruza el límite. |
| 14 · Estanque Grande | Medir una segunda arista inequívoca al pie del pilar para comprobar la pose. Reservar la de la fila 15. | Marcar base y arista en panorámica y ortofotos. Registrar coordenadas y error transversal compatible con el control de 1,50°. | Campo. Cubierta y sombra impiden trasladar al suelo los píxeles de la ortofoto. |
| 15 · Estanque Grande | Medir la base de la arista exterior del pilar norte junto al paso. Reproyectar fuera del ajuste. | Residuo ≤1,50°. A 37,52 m son unos 0,98 m transversales para todo el presupuesto de error. Entregar medición EPSG:25830 y marca precisa del rayo. | Campo. La planta histórica y la nube orientan la identificación. Falta cotejar la arista construida. |
| 16 · Don Enrique II | Medir cámara, rumbo y distancia al eje de la estatua. Verificar de forma independiente la plaza 24. | Posición ≤25 m y separación de 100 m con incertidumbres de ambos puntos. Entregar foto, lecturas y cálculo en custodia. | Campo prioritario. Puede obligar a sustituir una ficha antes de asignar el marco. |
| 17 · Don Enrique II | Identificar desde el suelo el banco recortado y medir su extremo y orientación. | Entregar extremos, acimut e incertidumbre y una foto que vincule banco y estatua. La proyección debe resolver la correspondencia del extremo. | Campo. Los puntos de inventario carecen de extremos válidos para decidir entre los bancos compatibles. |
| 18 · Don Enrique II | Medir la base del tronco contiguo al banco con estatua y seto visibles, reservada como control. | Foto general y detalle, marca de la base, fecha, coordenadas e incertidumbre. | Campo. Es el control independiente de identidad y pose. |
| 19 · Palacio de Cristal | Reproducir la vista de la orilla, con rumbo geográfico y posición. Medir altura del objetivo. | Posición ≤25 m con incertidumbre. Entregar original, marcas de escalinata y orilla, rumbo y lectura de cámara. | Campo. Los rayos calculados con el EXIF archivado carecen de intersección compatible. |
| 20 · Palacio de Cristal | Identificar el jarrón por el canto deteriorado y la unión de balaustrada. Medir su posición respecto a la escalinata. | Medir base, unión y eje de la escalinata con incertidumbres. Adjuntar una vista que muestre los tres o planta métrica inequívoca. | Mixta. Hay correspondencia visual en las dos vistas cercanas. Sigue por acreditar su posición física. |
| 21 · Palacio de Cristal | Localizar el surtidor respecto a la escalinata y determinar si corresponde al central o a uno secundario. Mantenerlo fuera del ajuste. | Adjuntar vista fechada, eje o centro del surtidor y posición con incertidumbre. Si está apagado, documentar la identidad con soporte fechado. | Campo. La foto de septiembre confirma el surtidor, con posición física aún abierta. |

Cada fila que conserva una condición abierta bloquea la calibración
correspondiente dentro del protocolo vigente. Las seis calibraciones y
los 50 expedientes completos condicionan el inicio de la campaña. Salvo
los límites explícitos de la tabla, la incertidumbre de los puntos de
apoyo se declara y se propaga sobre el criterio de pose y sus controles.
La resolución del raster, el geotag y la dispersión de una simulación se
conservan como datos distintos de la incertidumbre de cámara.

Entregar al custodio originales fechados con zona horaria, lámina numerada,
método y repetición de lectura, coordenadas y CRS, cota y datum vertical,
rumbo y norte de referencia, incertidumbres y correspondencia o causa de
pérdida. Medir ajuste y control por separado. La exclusión fotográfica
requiere aportar procedencia, original, fecha, licencia o consentimiento
y hashes para contrastar vistas exactas, derivadas y secuencias con el
histórico en custodia. Láminas (evidencia local) ·
[Fuentes y umbrales de calibración](../PHASE5_GEOGRAPHIC_EVALUATION.md#comprobaciones-remotas-y-mediciones-pendientes) ·
[Separación del marco](../PHASE5_GEOGRAPHIC_EVALUATION.md#sensibilidad-de-separación-para-la-recepción-de-campo).

## 18. Resultados positivos y negativos

El inventario municipal dio 15 posiciones nominales en Centro y dos en Retiro. Retiro no permite formar la terna ni siquiera antes de descontar la incertidumbre. La recepción sigue en 0/6.

## 19. Limitaciones

La independencia visual, la habilitación de uso y el contraste reservado requieren evidencias adicionales a la distancia geométrica.

## 20. Ejecución y reproducción

### Fichas y verificación previa de los recibos de custodia

La entrega de desarrollo del 12 de diciembre incluye seis fichas A4 (evidencia local) y una copia local con cálculo de intervalos (evidencia local). Las dos se generan a partir de la tabla anterior. Empezar por las filas 16 y 13 en Retiro y por el antecedente de la fila 11 en Centro. Las magnitudes introducidas en la copia HTML viven solo en la pestaña. Exportar el JSON en custodia antes de cerrarla.

El diagnóstico comprueba la estructura, los sellos declarados de lectura y cotejo y los límites preexistentes. En las filas mixtas, la marca de reserva se refiere al elemento rotulado en la ficha. Por ejemplo, la fila 3 reserva el borde de la jardinera. El segundo apoyo transversal se documenta por separado. La fila 8 reserva el remate de la cruz. La decisión sobre la correspondencia física y la aceptación del expediente sigue a cargo del custodio. Una huella bien formada no prueba el contenido de un acta.

* Para Estanque Grande introducir la distancia al marco y su incertidumbre propagada. Si el intervalo incluye valores a ambos lados de 25 m, el diagnóstico conserva la incidencia. El ejemplo publicado 25,13 ± 0,91 m produce 24,22–26,04 m.
* Para Don Enrique II introducir la incertidumbre de la pose, la distancia a la plaza 24 y el radio de esa referencia. El límite inferior conservador resta ambos radios. Una cota inferior de al menos 100 m acredita la separación numérica en este cálculo. Si la cota superior queda por debajo de 100 m, aparece conflicto. El resto queda indeterminado.
* Los controles geométricos se comparan con los umbrales registrados. La banda del borde, la identidad de las marcas y las correspondencias históricas requieren cotejo documental. Registrar la procedencia de la medición, los controles independientes y la evidencia de incertidumbre en las actas de origen.

Desde la raíz del proyecto, se puede regenerar el material vacío sin abrir ninguna colección.

```bash
umask 077
cal=fases/05_experimentos/Calibraciones
destino=$(mktemp -d)
python3 -B "$cal/calibration_cards.py" > "$destino/fichas.html"
python3 -B "$cal/check_calibration_receipts.py" --plantilla > "$destino/hoja.json"
python3 -B "$cal/check_calibration_receipts.py" --comprobar "$destino/hoja.json" --solo-resumen
```

Completar en la identidad de custodia las huellas SHA-256 de las actas correspondientes, de cada lectura y de su cotejo independiente, así como las confirmaciones y el uso en el ajuste. El diagnóstico recibe únicamente las magnitudes previstas y las huellas. Conservar fotografías, coordenadas y testimonios en sus expedientes originales. Solo el resumen agregado puede pasar al control de preparación. La plantilla vacía devuelve 21 filas pendientes, 0 de 6 para revisión y ninguna autorización de campaña. Estos seis casos de calibración quedan separados de las cincuenta consultas definitivas.

En las fichas, **Exportar medidas** guarda un JSON local sin actas. **Reanudar medidas** permite volver a abrir ese mismo archivo, incluso desde una hoja parcialmente rellenada. Solo completa casillas vacías. Si alguna magnitud difiere, el archivo supera 32 KiB, cambia la estructura de la plantilla o contiene actas, huellas o campos adicionales, se descarta la importación entera. Se exige el formato original de la exportación. El diagnóstico de expedientes completos se ejecuta por separado en custodia.

#### Independencia de las lecturas entre fichas

El [diagnóstico](check_calibration_receipts.py) coteja conjuntamente las 21
filas de los seis lugares. Si una huella de lectura reaparece como cotejo,
se comparte entre lugares o vincula un control reservado con un ajuste, se
señalan las fichas afectadas y se contabiliza una sola huella en conflicto.
Se permite un acta de cotejo común a varias filas. La salida omite las huellas
de las lecturas. El estado listo para revisión requiere todavía la lectura
de los originales por la identidad de custodia.

#### Cotejo opcional de la hoja después de la revisión independiente

[El verificador de actas](verify_calibration_review.py) permite detectar cambios
posteriores en la lectura, el original marcado, el uso en el ajuste, la
incertidumbre, las seis actas del lugar o la asignación del control. Funciona
con los documentos de diagnóstico y revisión. Las imágenes y la identidad
personal permanecen en custodia.

1. Dentro de custodia, completar la hoja según el protocolo y calcular el
   diagnóstico numérico. Conservar los controles 3, 4, 8, 9, 12, 15, 18 y 21
   fuera del ajuste. Conservar la lista de roles anterior a las mediciones.
2. Generar un borrador privado nuevo. El programa crea el fichero con modo
   0600 y rechaza sobrescrituras.
3. Quien coteja debe contrastar cada lectura con el original marcado. Antes
   de cerrar el acta, registrar en cada fila la huella de ese original y dos
   referencias opacas distintas para lectura y cotejo. Usar identificadores
   aleatorios de custodia de 32 bytes en hexadecimal y guardar su relación
   con los responsables fuera de ambos documentos. Un acta de cotejo común
   puede cubrir varias filas. La referencia de cada fila vincula también
   la incertidumbre y las actas de su lugar.
4. Custodia conserva los dos archivos y la huella SHA-256 del acta cerrada
   en su registro de revisión. Para verificar una recepción, obtener la huella
   de ese registro por un canal independiente. Calcularla desde la copia que
   se está revisando anularía la protección contra sustituciones.
5. Conservar en el lado de inferencia únicamente el resumen agregado. El
   recuento de filas vinculadas incluye filas vacías si coinciden. El de
   fichas completas exige además diagnóstico favorable, responsables distintos
   y huellas de originales marcados. El programa no acredita la identidad
   personal, la calidad de la lectura ni la independencia real del cotejo.
   Estas verificaciones y la admisión corresponden a custodia.

```bash
umask 077
cal=fases/05_experimentos/Calibraciones
python3 -B "$cal/verify_calibration_review.py" "$destino/hoja.json" \
    --borrador-privado "$destino/revision.json"
# Después de la revisión independiente, en el entorno de custodia.
python3 -B "$cal/verify_calibration_review.py" "$destino/hoja.json" \
    --acta "$destino/revision.json" --huella-acta "$HUELLA_REGISTRADA"
```

## 21. Evidencias

### Expedientes históricos conservados

| Calibración | Aporte remoto | Medición o contraste pendiente de recepción |
|---|---|---|
| Plaza de España | Apoyo M2 priorizado por ortofoto, sombra y nube municipal | Cámara y altura, remate, bordillo y cúpula reservada |
| Puerta Cerrada | Geometría pública del zócalo y la plaza | Encuadre, alturas y controles de bordillo, cruz, portal y rejilla |
| Plaza de la Paja | Cartografía anterior y posterior a la reforma | Correspondencia temporal del drenaje, posición, desnivel y control meridional |
| Estanque Grande | Pose municipal aproximada y aristas candidatas | Reproyección de cámara, segunda arista y control norte medido |
| Don Enrique II | Estatua e inventario público de bancos | Cámara y distancia, extremo y orientación del banco, tronco de control |
| Palacio de Cristal | Contraste de elementos de balaustrada y ortofoto | Cámara y rumbo, jarrón y unión de balaustrada, surtidor de control |

Las hojas de recepción fijan 21 filas de calibración y 50 fichas provisionales, con 25 por región. El custodio puede incorporar evidencias independientes por fila según el método y la incertidumbre declarados. La admisión es por expediente completo y queda pendiente para las seis calibraciones y las 50 descripciones. Hoja de mediciones (evidencia local) · Recibo con huellas (evidencia local).
