# F5.3 · Extractor de evidencias

## 1. Objetivo

Convertir el relato en afirmaciones comprobables sobre el entorno.

## 2. Funcionalidad

Distinguir hechos, incertidumbre, relaciones y negaciones. Separar observaciones visuales de predicados geométricos.

## 3. Modelo, versión y procedencia

Reglas F5.3 del TFG y selector condicionado Qwen3-8B con la misma revisión de la guía textual.

## 4. Características técnicas

Cada afirmación conserva turno, cita literal, referente, alcance y canales de comprobación admisibles.

## 5. Arquitectura

Una pasada determinista construye opciones. Cuando procede, el selector resuelve una ambigüedad dentro de un menú sellado.

## 6. Fundamentos

Un hecho visible puede carecer de condición cartográfica. Mantener el dominio observado evita inferir geometría a partir de un color.

## 7. Algoritmos y fórmulas

Para un menú M, aceptar solo una elección perteneciente a M o una abstención. Contrastar la cita con el turno antes de emitirla.

## 8. Implementación del TFG

La comprobación literal y la política híbrida comparten un contrato que impide añadir hechos al relato. [f53_literal_grounding.py](../../../../src/tfg_phase0/f53_literal_grounding.py) · [f53_hybrid.py](../../../../src/tfg_phase0/f53_hybrid.py) · [f53_selector_contract.py](../../../../src/tfg_phase0/f53_selector_contract.py).

## 9. Entradas y salidas

Entran texto, turnos y referencias de recuperación. Salen evidencias vinculadas, exclusiones y abstenciones con motivo.

## 10. Integración

La rama VLM sin OSM dispone de extracción determinista propia. Activar una verificación no activa la otra.

## 11. Configuración

Conservar el modo y presupuesto de selección del perfil. El selector solo interviene ante alternativas materiales admitidas.

## 12. Dependencias

Prefijo bilingüe, reglas de extracción y contrato de serialización. El modo condicionado depende del modelo textual.

## 13. Dispositivo y justificación

CPU para analizar citas y reglas. GB10 BF16 para la selección condicionada que requiere Qwen.

## 14. Optimizaciones

Se limita la consulta al modelo a las opciones ambiguas y se retiene la procedencia común por turno.

## 15. Problemas encontrados

Una lectura libre podía introducir objetos o interpretar una ausencia de confirmación como contradicción.

## 16. Soluciones

Restringir las opciones, mantener la polaridad y abstenerse si falta anclaje literal.

## 17. Experimentos

Reproducir casos de extracción determinista, menús ambiguos y selección fuera del conjunto. Revisar la evidencia antes de medir sus efectos en el ranking.

## 18. Resultados positivos y negativos

El punto 5 quedó cerrado en desarrollo. Las interpretaciones sin cita se rechazan y algunas cláusulas quedan sin predicado geométrico.

## 19. Limitaciones

La cobertura de extracción mide lo recuperado del relato. La posición física se evalúa por separado en fase 5.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_literal_grounding.py fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_f53_hybrid.py
```

## 21. Evidencias

[Serie experimental de Extractor Evidencias](../../../05_experimentos/Extractor_Evidencias/README.md) · [Configuraciones y huellas](../../../../docs/PERFIL_EXTERIOR_1312.md).

## Referencias históricas por línea

[Consultar la revisión archivada](../../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-phase5_geographic_extraction"></a>Línea 29 · F5.3: extracción geográfica estructurada
- <a id="04-integracion-ia-phase5_geographic_extraction-f53b-generación-estructurada-y-evidencias-literales"></a>Línea 399 · F5.3b: generación estructurada y evidencias literales
