# Fase 2 · Preparación cartográfica OpenStreetMap

## Madrid · corte de datos del 14 de octubre de 2026

El [índice de fase 2](madrid-20261014.json) vincula el PBF de Geofabrik (ODbL), los recortes de Centro y Retiro, los XML regionales, la semántica y los multipolígonos. D004 se conserva como referencia independiente. Las cajas geográficas y el instante UTC identifican el área adquirida. Una referencia no resuelta en el borde del recorte no demuestra ausencia de un objeto.

Desde la raíz, `python3 -B fases/03_catalogo/verificar_activos_madrid.py` vuelve a leer los originales y comprueba su uso por el catálogo. Centro conserva 644 referencias geométricas ausentes y Retiro cero. Los miembros pendientes de relaciones se contabilizan aparte en el índice. Para reproducir la preparación, consultar [auditoría de recortes](audit_expansion_osm.sh), [inspección de edificios](audit_madrid_osm_pbf_buildings.py), [cierre de referencias](close_expansion_osm_references.py) y [alternativas de adquisición](verify_madrid_expansion_options.py). La auditoría no requiere descargas ni escrituras sobre la cartografía.

Esta fase documenta el snapshot inicial D004 y la ampliación a Centro y Retiro.
El contrato fija la cobertura, las fuentes, las huellas, la procedencia y el
almacenamiento local. Sus manifiestos alimentan las asociaciones geométricas de
la fase 3 y el verificador OSM.
[Snapshots y operación fijada](Preparacion/README.md) ·
[Activos locales](../../data/README.md) · [Catálogo](../03_catalogo/README.md) ·
[Verificador](../04_integracion_ia/Refinamiento/Verificador_OSM/README.md).

El adquirente y su ruta histórica comparten la misma fuente. Para reproducir la
preparación, comprobar primero la fecha, la extensión y el SHA-256 del snapshot
indicado en el manifiesto. El control de edificios PBF y las dependencias del
entorno cartográfico se mantienen en el repositorio junto con el registro de
atribución y condiciones de uso.
[Adquirente](acquire_osm_snapshot.py) ·
[Ruta histórica](../../scripts/acquire_osm_snapshot.py) ·
[Edificios del XML](audit_madrid_osm_buildings.py) ·
[Control de edificios del PBF](audit_madrid_osm_pbf_buildings.py) ·
[Integridad del PBF](../../scripts/verify_f4_osm_pbf.py) ·
[Dependencias](../../requirements-cartography.txt) ·
[Licencias y permisos](../../docs/LICENSES_AND_PERMISSIONS.md).

## Datos locales sin activación

El directorio `data/processed/02_cartografia_osm/madrid-20261014` contiene 13 archivos en lectura, incluidos ambos sumarios regionales `sha256.txt` necesarios para el refinamiento OSM. El índice distingue `origen`, `destino` y SHA-256. Los datos comunes de `data/processed/map-assets`, el PBF de Geofabrik y su `provenance.json` conservan sus rutas. El [ensayo sin el árbol histórico](../../docs/EXPERIMENTS.md#restauración-cartográfica-y-osm-sin-el-árbol-histórico) comprueba también el uso de los datos por el refinamiento. Ejecutar `python3 -B fases/03_catalogo/verificar_activos_madrid.py --local` desde la raíz para comprobar el conjunto sin depender de `.runtime`. El mismo comando sin `--local` verifica el despliegue de origen. Consultar el [procedimiento de transición y reversión](../06_analisis_documentacion/Reproducibilidad/README.md#transición-cartográfica-y-reversión).
