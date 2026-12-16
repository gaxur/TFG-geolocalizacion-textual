# Fase 1: modelo geográfico y manifest de Madrid

[Generación](scripts/generate_madrid_catalog.py) · [Pruebas de candidatos](tests/) · [Galería y activos de Madrid](../README.md).

## 1. Objetivo

### Alcance

La Fase 1 implementa exclusivamente la construcción determinista del catálogo
geométrico para la bbox piloto D004. No descarga OSM, no genera imágenes, no
calcula embeddings, no ejecuta CrossText2Loc y no utiliza ground truth.

```text
bbox WGS84
  -> proyección EPSG:25830
  -> cuadrícula métrica
  -> centros y celdas
  -> centros y geometrías WGS84
  -> candidate_id estable
  -> manifest versionado
```

## 2. Funcionalidad

Producir una secuencia determinista de celdas completas, centros y vértices que pueda compartirse entre asociación geométrica, renderizado y evaluación.

## 3. Modelo, versión y procedencia

El piloto de Madrid usa la versión `madrid-pilot-grid-v1`. Las cifras de D004 pertenecen a esa delimitación. El catálogo conjunto posterior se identifica en la [fase 3](../README.md).

## 4. Características técnicas

La separación regula la distancia entre centros consecutivos de un eje. El lado determina la superficie representada. Ambos parámetros forman parte de la identidad.

## 5. Arquitectura

La construcción parte de los límites geográficos, pasa por un sistema métrico y devuelve la geometría en coordenadas geográficas.

## 6. Fundamentos

### Cuadrícula y bordes

Las cuatro esquinas de la bbox WGS84 se proyectan a EPSG:25830 y definen el
sobre métrico inicial. Los centros se recorren de sur a norte y, dentro de cada
fila, de oeste a este. Cada celda es un cuadrado en EPSG:25830.

Solo se incluyen celdas cuyo centro y cuatro vértices, transformados de nuevo a
WGS84, están dentro de los límites D004. No se recortan celdas en el borde ni se
crean candidatos con centro fuera del piloto. Esta regla puede dejar una franja
inferior al tamaño de celda sin cubrir junto a los límites.

## 7. Algoritmos y fórmulas

Para una celda cuadrada de lado L, el área proyectada es L². Alrededor del centro se aplican desplazamientos de ±L/2 en cada eje. Comprobar los cuatro vértices después de la transformación inversa.

## 8. Implementación del TFG

### Identidad

El formato físico de Fase 1 es:

```text
<PREFIX>_<CATALOG_VERSION>_G<grid-hash>_S<spacing>_L<cell-size>_R<row>_C<column>
```

Ejemplo:

```text
MADP_MADRID_PILOT_GRID_V1_G<12-HEX>_S025_L025_R0003_C0012
```

Los índices se refieren al grid proyectado antes del filtrado de borde. El ID
depende únicamente de versión, bbox, CRS, algoritmo, spacing, tamaño, fila y
columna. El hash corto identifica esos parámetros de grid y evita reutilizar un
ID si cambia su geometría. No depende de imágenes, embeddings, `scene_id`,
timestamps, memoria o datos de evaluación.

## 9. Entradas y salidas

### Manifest

El manifest cumple [`schemas/manifest.schema.json`](../../../schemas/manifest.schema.json)
y contiene:

- identidad y versión del catálogo;
- bbox, CRS, spacing, tamaño, política de borde y orden;
- provenance con hash canónico de configuración y parámetros;
- centro WGS84 por candidato;
- polígono WGS84 de cada celda;
- fila, columna y centro EPSG:25830;
- referencias futuras a imágenes, embeddings y scenes como `null`;
- `osm_snapshot_id: null`, porque Fase 2 todavía no ha comenzado.

No contiene OSM, imágenes, embeddings, consultas, ground truth ni etiquetas
humanas.

## 10. Integración

Cada imagen y asociación debe remitir a la versión exacta del manifiesto mediante `candidate_id`. Un cambio de paso obliga a revisar los artefactos derivados.

## 11. Configuración

### Configuración

La fuente es [`config/madrid.yaml`](../../../config/madrid.yaml):

- región `madrid_pilot`;
- norte `40.4200`, sur `40.4120`, este `-3.6990`, oeste `-3.7090`;
- entrada y salida geográfica `EPSG:4326`;
- construcción métrica `EPSG:25830`;
- versión `madrid-pilot-grid-v1`;
- prefijo de candidatos `MADP`;
- política de borde `full_cell_within_bbox`.

`candidate_spacing_m` y `cell_size_m` permanecen `null` en la configuración
base. El usuario debe indicar `--spacing-m`; si omite `--cell-size-m`, el lado
de cada celda toma el mismo valor que el spacing. Esto permite generar 25 m y
50 m sin cambiar código ni convertir D003 en una decisión definitiva.

## 12. Dependencias

### Dependencias y precisión

La implementación usa únicamente la biblioteca estándar de Python. Las
transformaciones UTM siguen las ecuaciones WGS84 para la zona 30N; en el área
piloto ETRS89 y WGS84 se consideran equivalentes a la precisión requerida por
una cuadrícula de decenas de metros. Los tests contrastan un punto de referencia
y el round-trip numérico. `jsonschema==4.26.0` es una dependencia exclusiva de
desarrollo para contrastar el manifest con el schema publicado; no participa en
la generación.

## 13. Dispositivo y justificación

La enumeración y proyección son operaciones de CPU. Se puede validar una cuadrícula sin cargar pesos ni imágenes.

## 14. Optimizaciones

Reutilizar el manifiesto por huella entre consumidores evita reconstruirlo con una versión distinta de las bibliotecas de transformación.

## 15. Problemas encontrados

Un cambio de configuración ajeno a la geometría puede alterar una huella global aunque se conserven coordenadas e identificadores.

## 16. Soluciones

Contrastar los parámetros efectivos de F1 y los puntos producidos antes de atribuir una diferencia de huella a una nueva rejilla.

## 17. Experimentos

La comparación piloto mantiene la misma delimitación y cambia el paso y lado de 25 a 50 m.

## 18. Resultados positivos y negativos

En D004 se obtuvieron 1.115 candidatos a 25 m y 253 a 50 m. El criterio de celda completa deja una franja sin centros junto al borde.

## 19. Limitaciones

El tamaño de la celda condiciona la discretización. Por sí solo no mide la precisión de recuperación.

### Próximo paso

La siguiente fase es Fase 2, adquisición y caché de un snapshot OSM con
procedencia. No se inicia como parte de esta implementación.

## 20. Ejecución y reproducción

### Generación

Manifest de 25 m:

```bash
python3 -m fases.03_catalogo.Candidatos.scripts.generate_madrid_catalog \
  --spacing-m 25 \
  --output data/processed/catalog/manifest-25m.json
```

Manifest de 50 m:

```bash
python3 -m fases.03_catalogo.Candidatos.scripts.generate_madrid_catalog \
  --spacing-m 50 \
  --output data/processed/catalog/manifest-50m.json
```

Las comprobaciones locales produjeron:

| Spacing y lado | Candidatos | Tamaño JSON | SHA-256 |
|---|---:|---:|---|
| 25 m | 1115 | 666713 bytes | `14584d8b7e54faa5c99779862dbb9bd6adba40a6eff528c60760e181cae3ec7f` |
| 50 m | 253 | 151837 bytes | `ae4e954d0a6279f89d00bdf387fecfd65c88a6869f4f4f31c49c7d7424497cce` |

Se generaron en una ubicación temporal para validar tamaño y determinismo. No se
añaden al repositorio porque 25 m frente a 50 m continúa pendiente en D003; el
manifest definitivo se elegirá después del experimento correspondiente.

Los hashes anteriores corresponden al commit histórico
`a526a585ae35736248bb90ac8eaa6e671e61589c`, a la política de provenance F1 v1
y al hash canónico de la configuración completa disponible entonces. Son
correctos y reproducibles para esa revisión. La incorporación posterior del
bloque `osm_acquisition` a `config/madrid.yaml` cambió únicamente
`provenance.input_hashes.region_config`; no cambió la cuadrícula, el número u
orden de candidatos, sus identificadores, coordenadas o geometrías.

D051 introduce para los nuevos manifests la política F1 v2. El campo
`provenance.input_hashes.f1_config` identifica solo el subconjunto efectivo de
configuración de F1 y excluye bloques de otras fases. En consecuencia,
`provenance.code_version` pasa a `phase1-manifest-v2`, mientras
`generation.generator_version` permanece `phase1-grid-v1`. Los manifests v2
tienen hashes de fichero nuevos, pero conservan la misma identidad y geometría
del catálogo.

## 21. Evidencias

### Validación

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m unittest tests.test_phase0 tests.test_phase1_catalog
```

Los tests cubren bbox, ambas transformaciones, round-trip, grid no vacío,
unicidad y determinismo de IDs, determinismo de catálogo y serialización,
spacing 25/50, límites, contrato del manifest, campos futuros nulos y ausencia
de dependencia de ground truth.
