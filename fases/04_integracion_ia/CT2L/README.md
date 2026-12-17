# CrossText2Loc

## 1. Objetivo

Recuperar coordenadas candidatas a partir del texto admitido de Madrid.

## 2. Funcionalidad

Puntuar todas las filas, ordenar, reservar 50 y entregar las primeras diez al panel.

## 3. Modelo, versión y procedencia

CVG-Text `6910d2747a94fbe985309bde60cd4732bcbbf50f`, CLIP ViT-L/14@336px y checkpoint fijado en el cargador.

## 4. Características técnicas

La galería conjunta guarda 1.671 vectores normalizados de 768 componentes FP32 y el identificador de cada celda.

## 5. Arquitectura

El codificador textual comparte el espacio vectorial de los mapas. Cada manifiesto regional vincula índice, imagen, selección y embedding.

## 6. Fundamentos

El coseno compara direcciones de texto y mapa sin atribuir ventaja a una norma mayor.

## 7. Algoritmos y fórmulas

Para consulta t y fila v, `s = (t·v)/(‖t‖₂ ‖v‖₂)`. Orden descendente con desempate determinista. Conservar también el orden exhaustivo.

## 8. Implementación del TFG

El [supervisor V2 de los ensayos de desarrollo](ct2l_supervisor_v2.py) controla una única llamada autorizada. Sus [pruebas locales](tests/test_ct2l_supervisor_v2.py) usan un proceso de prueba y conservan el tratamiento de tiempos de espera y cierres. El despliegue de Atlas sigue su propia revisión registrada.

Se validan linaje de los mapas, normas, identidad de fila, checkpoint y huella de la entrada efectiva. [crosstext2loc_runtime.py](../../../src/tfg_phase0/crosstext2loc_runtime.py) · [ct2l_equivalence.py](../../../src/tfg_phase0/ct2l_equivalence.py) · [dialogue_ct2l_exact.py](../../../backend/atlas_api/dialogue_ct2l_exact.py).

## 9. Entradas y salidas

Entran tokens y galería. Salen puntuaciones por ID, reserva, Top-10 y referencias del origen físico.

## 10. Integración

Qwen precede a cada recuperación. Las preguntas y refinamientos consumen la reserva vigente, sin coordenadas del testigo.

## 11. Configuración

`madrid-centro-retiro-50m`, 1.120 filas de Centro y 551 de Retiro. Hasta 300 posiciones CLIP.

## 12. Dependencias

Matrices NumPy, tokenizador ampliado, pesos fijados y datos verificados de fase 3. La lectura de vectores precalculados puede probarse sin cargar el codificador.

## 13. Dispositivo y justificación

CPU FP32 con cuatro hilos para liberar GB10 durante las etapas de generación.

## 14. Optimizaciones

Tras una abstención, contrastar todos los IDs de tokens, activos y ranking del origen antes de proyectar una recuperación exacta en desarrollo.

## 15. Problemas encontrados

En R3 había coincidencia de longitud con diferencias en los tokens. Dos manifiestos relativos pueden depender de rutas distintas.

## 16. Soluciones

Resolver el linaje completo y bloquear la proyección ante cualquier diferencia. R3 requiere una autorización nueva desde CT2L E1.

## 17. Experimentos

Comparar orden, celdas, rasters y bytes de la matriz tras el cambio de ruta. En F5.9, seleccionar `--series exploratory` o `--series h03_h10` en `rank_f59.py`.

## 18. Resultados positivos y negativos

El cargador conjunto reproduce las dos regiones. La prueba de cambio de checkpoint rechaza mezclar resultados de series.

## 19. Limitaciones

La equivalencia de archivos permite comprobar datos. La proyección protegida requiere además origen físico y terminal aceptados para esa operación.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/CT2L/tests/test_dialogue_ct2l_exact.py fases/04_integracion_ia/CT2L/tests/test_personal_ct2l_exact_rounds.py
```

## 21. Evidencias

[Serie experimental de CT2L](../../05_experimentos/CT2L/README.md) · [Linaje de la galería](../../03_catalogo/madrid-20261014.json) · [Carga conjunta](../../../scripts/validate_expansion_gallery.py).

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/CT2L/README.md`. La numeración corresponde al texto original.

- <a id="docs-crosstext2loc"></a>Línea 25 · CrossText2Loc: entorno, reproducción e interfaz residente
- <a id="docs-crosstext2loc-interfaz-residente-f46"></a>Línea 93 · Interfaz residente F4.6
- <a id="docs-crosstext2loc-resultado-de-la-reproducción-oficial"></a>Línea 67 · Resultado de la reproducción oficial
- <a id="reutilización-exacta-en-el-ejecutor-ordinario"></a>Línea 19 · Reutilización exacta en el ejecutor ordinario
