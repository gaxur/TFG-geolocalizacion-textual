# Propuesta de ortofotografía PNOA para MapLibre

## Estado

La propuesta no activa satélite ni modifica D014. D015 continúa `PENDIENTE DE
VALIDACIÓN` hasta aprobación expresa. No se descargaron ni almacenaron teselas.

## Fuente oficial comprobada

El capabilities consultado es:

`https://www.ign.es/wmts/pnoa-ma?SERVICE=WMTS&REQUEST=GetCapabilities`

Declara un servicio WMTS 1.0.0 del IGN/CNIG con:

- capa `OI.OrthoimageCoverage`;
- formatos JPEG y PNG;
- matriz `EPSG:3857`, compatible con MapLibre;
- niveles hasta 19;
- ortofotos PNOA de máxima actualidad, con mosaicos de distinta fecha y
  resolución de 25 o 50 cm;
- Sentinel-2 a escalas pequeñas;
- `Fees: No se aplican condiciones`;
- `AccessConstraints: CC BY 4.0 scne.es`.

La fecha y resolución concretas no pueden inferirse del servicio global. Antes de
congelar D004 se debe consultar la capa de mosaico/metadatos y registrar los vuelos
que cubren cada tesela.

## Propuesta técnica

1. Crear un downloader offline que calcule las teselas EPSG:3857 necesarias para
   D004 y niveles previamente aprobados, con límite de tamaño y sin peticiones en
   runtime.
2. Conservar capabilities, URLs de GetTile, fecha de descarga, cabeceras HTTP,
   matriz, filas/columnas, SHA-256 y metadatos de vuelo/resolución.
3. Empaquetar las teselas en un PMTiles raster local nuevo, sin mezclarlo con el
   PMTiles vectorial OSM.
4. Servirlo por Nginx con Range y atribución visible `IGN/CNIG, PNOA, CC BY 4.0`
   más la atribución concreta exigida por `scne.es`.
5. Añadir `Mapa | Satélite` solo después de revisar almacenamiento, caché y
   redistribución del paquete concreto y aprobar D015.
6. Mantener candidatos, celdas, edificios y vegetación como overlays vectoriales;
   la ortofoto no entra en inferencia ni altera rankings.

## Bloqueos

- D014 excluye satélite del MVP inicial.
- Falta aprobación expresa de D015.
- Falta verificar el texto completo de atribución de `scne.es` y las condiciones
  de redistribución de una caché/PMTiles derivada.
- Falta congelar fecha y resolución efectiva sobre D004.
- Falta fijar niveles, tamaño esperado y política de actualización.

Por estos motivos no es correcto conectar ahora el WMTS remoto desde el navegador
ni publicar un paquete de teselas.
