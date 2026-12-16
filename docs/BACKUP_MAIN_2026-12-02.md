# Respaldo intermedio de main del 2 de diciembre de 2026

La copia de desarrollo parte de `f0666a0aa645c42d744a74d245a60402c4c5ea16`. Ese commit remoto contiene
exactamente el árbol de `feature/integrated-app` en `3d409f7` y sucede
a `aad227eb`, que era el HEAD del checkout principal. El árbol staged
de `tfg-integrated-clean-pr` también reproduce el árbol publicado una
vez cotejados los archivos. `review/pr1-maplibre-pgx`,
`review/pr2-browser-dialogue` y `review/pr3-freetext-operational` son
antecesoras de la aplicación integrada. Los cambios propios y divergentes
de MapLibre PGX se cotejaron sobre su cabeza `70d740b`. La simulación de
merge en el clon auxiliar reproduce la versión anterior de FreeText.

## Versiones preservadas en el historial

| Origen | Commit de respaldo | Rutas distintas respecto a la base |
| --- | --- | ---: |
| Checkout principal | `b2b95edb2ff69ab65f9d3219130ccf5177267269` | 442 |
| Cambios locales MapLibre PGX | `fe1946508cdaff3ef56a3461b5255226d98dc46d` | 177 |
| Versiones divergentes de los dos commits MapLibre PGX | `4af838037beb66fcaca3b6ebfc0b00be3796a83a` | 20 |
| Desarrollo auxiliar DialogueVPR y GB10 | `c524f4514a0718be86731f7263e1cb7277eab3b3` | 979 |
| Fuentes auxiliares del perfil textual | `5db03c7c181d40287450c75a2369e379c01e91c8` | 5 |
| Candidato offline Atlas v6 | `577018190bcb6e38a9e43a1569fbc8815e3e2e75` | 12 |

Los commits de respaldo son padres del commit de integración. Permiten
recuperar las variantes con colisiones por ruta, incluidas las dos
eliminaciones observadas en el árbol auxiliar. El árbol integrado
conserva los archivos requeridos por los perfiles vigentes. El candidato
Atlas v6 está preservado en su padre identificado en la tabla. Sigue
pendiente su aceptación desde las unidades instaladas.

## Árbol integrado

El respaldo añade cartografía, preparación de catálogos, MapLibre 2D y
3D, agrupamiento, recuperación CT2L, Qwen textual, comparación semántica,
DialogueVPR, F5.3, OSM, VLM, perfiles independientes GB10, supervisión
DQ56, StageLease, infraestructura Atlas y automatización factorial.
Los perfiles ordinario y de aplicación mantienen sus entradas y rutas
de sesión compatibles con sus contratos. Los perfiles candidatos
conservan su condición de desarrollo y quedan sujetos a sus permisos.

Se preservan esquemas, configuraciones reproducibles y evidencias
documentales con hashes. Los enlaces a `.runtime/`, datos y salidas
generadas se consultan en la custodia local. Git conserva código y
metadatos versionables. Las credenciales y entornos privados, pesos,
catálogos y embeddings voluminosos, fotos de observador, referencias
reservadas, GT, autorizaciones operativas concretas, cachés y resultados
privados siguen en su ubicación local. Las dos ediciones de la memoria
LaTeX se conservan en el checkout principal. El alcance F5.3
`89e424b1c833be70b4457dddd28440fcc9afe1cba7dd9738de2d841b02f93dcc`
continúa sellado y pendiente.

El siguiente trabajo del TFG vuelve a la calificación individual de
Qwen y F5.3. Después siguen DialogueVPR, VLM, integración y el cierre
experimental según sus dependencias. Este respaldo es intermedio.
[Hoja de ruta](TFG_COMPLETION_ROADMAP.md) · [Inventario](../fases/06_analisis_documentacion/Reproducibilidad/README.md).

## Regresión de este respaldo

Pasaron 467 pruebas Python y cuatro subpruebas, y 75 pruebas Node.
La comprobación de rangos del PMTiles real quedó omitida en el árbol
aislado. Los dos perfiles frontend compilaron con Vite y produjeron
el aviso de tamaño de chunks. Pasaron los imports de los dos
perfiles API, la sintaxis de los cambios Python, Node y shell, y la
lectura de las configuraciones y los esquemas JSON Schema. Se
verificaron los enlaces del informe y se actualizaron referencias que
ya apuntan a código integrado. Los destinos externos y la evidencia
local de desarrollo requieren sus activos de origen.
