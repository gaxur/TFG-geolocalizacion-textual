# Verificador geométrico OSM

## 1. Objetivo

Contrastar relaciones espaciales del relato dentro de las ubicaciones recuperadas.

## 2. Funcionalidad

Medir distancia, intersección y contención, y explicar la contribución de cada objeto.

## 3. Modelo, versión y procedencia

Verificador del TFG basado en geometrías de OpenStreetMap y corte regional de Madrid del 14 de octubre de 2026.

## 4. Características técnicas

Medición en metros en EPSG:25830. Intercambio geográfico en EPSG:4326. Se conserva la región de origen.

## 5. Arquitectura

El adaptador F5.3 filtra los predicados, el índice suministra objetos y el puntuador opera en la reserva.

## 6. Fundamentos

La información OSM es incompleta. Solo una contradicción observable con geometría pertinente puede contribuir en contra.

## 7. Algoritmos y fórmulas

Sumar soporte y contradicción normalizados. Si la cobertura alcanza el umbral, `s = base_normalizada + β_OSM · suma` según la política. Si resulta insuficiente, el ajuste es cero.

## 8. Implementación del TFG

La puntuación conserva masa, especificidad, fiabilidad y motivo del movimiento de cada candidato. [osm_geometry_verifier.py](../../../../src/tfg_phase0/osm_geometry_verifier.py) · [osm_candidate_scoring.py](../../../../src/tfg_phase0/osm_candidate_scoring.py) · [osm_f53_adapter.py](../../../../src/tfg_phase0/osm_f53_adapter.py).

## 9. Entradas y salidas

Entran hechos, asociaciones regionales y reserva Top-50. Salen contribuciones, orden y razones de neutralidad.

## 10. Integración

Se aplica sobre el ranking válido de la ronda final. El VLM puede recibir la salida si se eligieron ambos factores.

## 11. Configuración

Usar la política y cobertura de la revisión fijada. Los coeficientes de ensayos históricos pertenecen a sus propios manifiestos.

## 12. Dependencias

Índices verificados de fase 3, geometrías, procedencia F2 y transformaciones métricas coherentes.

## 13. Dispositivo y justificación

CPU por tratarse de operaciones de índice y geometría sin codificación neuronal.

## 14. Optimizaciones

Restringir las consultas a la reserva y reutilizar asociaciones por celda evita repetir el procesamiento del recorte completo.

## 15. Problemas encontrados

En Centro faltan referencias en el borde del recorte. Una etiqueta ausente deja indeterminado el predicado.

## 16. Soluciones

Mantener el orden de entrada si faltan puntuaciones, la señal es uniforme o carece de efecto. Registrar la causa.

## 17. Experimentos

Probar predicados con geometría conocida y comparar cobertura, ajustes y orden con el control.

## 18. Resultados positivos y negativos

El punto 6 quedó cerrado en desarrollo. La falta de cobertura mantiene resultados neutrales en parte de los casos.

## 19. Limitaciones

La reserva limita los cambios de orden. Los candidatos descartados en recuperación quedan fuera del refinamiento.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Refinamiento/Verificador_OSM/tests/test_osm_geometry_verifier.py
```

## 21. Evidencias

[Serie experimental de Verificador OSM](../../../05_experimentos/Verificador_OSM/README.md) · [Asociaciones](../../../03_catalogo/Asociaciones/README.md) · [Recortes](../../../02_cartografia_osm/madrid-20261014.json).

## Referencias históricas por línea

[Consultar la revisión archivada](../../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Refinamiento/Verificador_OSM/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-osm_geometry_verifier"></a>Línea 17 · Verificador geométrico OSM del TFG
- <a id="04-integracion-ia-osm_geometry_verifier-auditoría-del-lote-histórico-f53b"></a>Línea 327 · Auditoría del lote histórico F5.3b
- <a id="04-integracion-ia-osm_geometry_verifier-ejemplo-sintético-reproducible"></a>Línea 565 · Ejemplo sintético reproducible
- <a id="04-integracion-ia-osm_geometry_verifier-predicados-y-abstención"></a>Línea 244 · Predicados y abstención
- <a id="04-integracion-ia-osm_geometry_verifier-protocolo-funcional-y-geográfico"></a>Línea 646 · Protocolo funcional y geográfico
- <a id="04-integracion-ia-osm_geometry_verifier-puntuación-independiente-y-orden-propuesto"></a>Línea 457 · Puntuación independiente y orden propuesto
