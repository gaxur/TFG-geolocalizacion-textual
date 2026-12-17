# Verificación visual con VLM

## 1. Objetivo

Contrastar observaciones de calle con fotografías elegibles de cada candidato.

## 2. Funcionalidad

Buscar soporte visual, controlar correspondencia y abstenerse ante vistas insuficientes.

## 3. Modelo, versión y procedencia

Qwen/Qwen3-VL-8B-Instruct, revisión `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, pesos congelados.

## 4. Características técnicas

Hasta cuatro vistas por entrada, prefill MLP por bloques de 256 y trazabilidad de la selección.

## 5. Arquitectura

Exclusión de fotos → control de vistas → contraste de afirmaciones → decisión conservadora sobre el orden.

## 6. Fundamentos

La visibilidad depende de encuadre, fecha y oclusión. Una imagen que no permite observar un atributo exige abstención.

## 7. Algoritmos y fórmulas

Bajo el control de admisión, `s = base + β · evidencia_positiva`, β = 0,1 y λ = 0. Si se veta el ajuste se devuelve el orden exacto recibido.

## 8. Implementación del TFG

El refinamiento enlaza fotografía y candidato y conserva el ranking previo para restaurarlo sin recomputar puntuaciones. [dialogue_visual_refinement.py](../../../../src/tfg_phase0/dialogue_visual_refinement.py) · [private_photo_exclusion.py](../../../../src/tfg_phase0/private_photo_exclusion.py).

## 9. Entradas y salidas

Entran hechos admisibles, panel elegible y ranking. Salen soporte, motivo de decisión y orden de salida.

## 10. Integración

La base puede incorporar OSM. El VLM conserva el efecto geométrico previo cuando devuelve el ranking de entrada.

## 11. Configuración

Mantener el perfil ATS conjunto, máximo de vistas y política de exclusión vinculada al expediente.

## 12. Dependencias

Mapillary y sus permisos, revisión de vistas, procesador fijado, F5.3 y control de procedencia.

## 13. Dispositivo y justificación

GB10 para la inferencia multimodal. CPU para aplicar exclusiones y comprobar el orden de retorno.

## 14. Optimizaciones

El prefill acotado y la selección previa de vistas controlan el consumo durante la codificación.

## 15. Problemas encontrados

Se detectaron riesgos por correspondencia dudosa, oclusión y derivados de una foto testigo.

## 16. Soluciones

Comprobar exclusiones antes del panel y vetar el ajuste si la señal, calidad o correspondencia resulta insuficiente.

## 17. Experimentos

Comparar el orden de entrada con la salida en aceptación, veto, abstención y error, también tras OSM.

## 18. Resultados positivos y negativos

Punto 7 cerrado en desarrollo. El retorno exacto conserva el orden anterior. Las vistas sin soporte útil dejan el resultado sin cambios.

## 19. Limitaciones

La calidad del panel limita el contraste. Una verificación favorable por sí sola no acredita una mejora de precisión.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Refinamiento/VLM/tests/test_dialogue_visual_refinement.py fases/04_integracion_ia/Modulos_comunes/tests/test_private_photo_exclusion.py
```

## 21. Evidencias

[Serie experimental de VLM](../../../05_experimentos/VLM/README.md) · [Cobertura visual](../../../03_catalogo/Mapillary/README.md).

## Referencias históricas por línea

[Consultar la revisión archivada](../../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Refinamiento/VLM/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-phase_vlm_visual_reranking_plan"></a>Línea 17 · Plan del verificador visual final y antecedentes
- <a id="04-integracion-ia-phase_vlm_visual_reranking_plan-selección-acotada-del-runtime-cpu-bf16"></a>Línea 766 · Selección acotada del runtime CPU BF16
