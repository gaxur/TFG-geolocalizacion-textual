# Qwen textual

## 1. Objetivo

Preparar una consulta inglesa fiel al relato exterior del testigo.

## 2. Funcionalidad

Acumular la descripción inicial y hasta tres respuestas, conservar su literal y traducir las observaciones admitidas.

## 3. Modelo, versión y procedencia

Qwen/Qwen3-8B, revisión `b968826d9c46dd6066d109eabc6255188de91218`, sin ajuste de pesos.

## 4. Características técnicas

BF16 con SDPA, salida por unidades en E0–E3. Se conserva la traducción nativa junto a cada reparación.

## 5. Arquitectura

El constructor del prefijo alimenta al modelo. Dos controles de fidelidad preceden a la entrega al recuperador.

## 6. Fundamentos

Una traducción puede ser fluida y perder una restricción espacial. La unidad de contraste es el hecho con su polaridad, referente e incertidumbre.

## 7. Algoritmos y fórmulas

Exigir correspondencia unívoca antes de recuperar una unidad. Contar `n = len(ids_CLIP)` incluyendo inicio y fin y bloquear si n supera 300.

## 8. Implementación del TFG

El registro enlaza índices de origen y destino, atributos y correcciones. Una sustitución hipotética ayuda a detectar contradicciones. [qwen_evidence_recovery.py](../../../src/tfg_phase0/qwen_evidence_recovery.py) · [qwen_bilingual_alignment.py](../../../src/tfg_phase0/qwen_bilingual_alignment.py).

## 9. Entradas y salidas

Entran texto y turnos confirmados. Salen consulta admitida, texto nativo, advertencias, índices y procedencia o bloqueo explícito.

## 10. Integración

CT2L recibe el texto validado. El extractor puede volver al original para citar una relación.

## 11. Configuración

Perfil `gb10_ats_contextual`, prompt `dialogue-en-cartographic-observations-units-v11` y referencia recuperable `en_cartographic`.

## 12. Dependencias

Tokenizador del checkpoint, decodificador fijado y tokenizador ampliado de CLIP. La huella del prompt forma parte del ensayo.

## 13. Dispositivo y justificación

GB10 para mantener el perfil BF16 probado. CPU para contrastar unidades y longitudes sin otra carga.

## 14. Optimizaciones

Revalidar el prefijo acumulado y corregir solo unidades identificables evita regenerar toda la consulta ante una omisión recuperable.

## 15. Problemas encontrados

Se observaron avisos espurios por anchuras aproximadas y riesgo de perder colores, cantidad, orientación o negación.

## 16. Soluciones

`qwen-evidence-recovery-dev-v2` recupera hechos y `qwen-exterior-alignment-dev-v2` coteja el conjunto. Una discrepancia sin resolver conserva el último prefijo válido.

## 17. Experimentos

Comparar el texto nativo con la propuesta, revisar cada diferencia y comprobar los tokens efectivos en cada turno.

## 18. Resultados positivos y negativos

El ajuste de anchura resolvió el aviso en la pareja histórica. El desbordamiento sigue deteniendo la recuperación.

## 19. Limitaciones

La equivalencia lingüística por sí sola resulta insuficiente para reutilizar un ranking. No se trunca la consulta.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Qwen/tests/test_qwen_evidence_recovery.py fases/04_integracion_ia/Qwen/tests/test_qwen_bilingual_alignment.py fases/04_integracion_ia/Qwen/tests/test_qwen_literal_preservation.py
```

## 21. Evidencias

[Serie experimental de Qwen](../../05_experimentos/Qwen/README.md) · [Configuraciones y huellas](../../../docs/PERFIL_EXTERIOR_1312.md).

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Qwen/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-phase5_text_transformation"></a>Línea 1200 · F5.2: transformación textual local y rankings independientes
- <a id="docs-qwen"></a>Línea 64 · Qwen3-8B: integración técnica en F5
- <a id="docs-qwen-91-f52b-transformación"></a>Línea 982 · 9.1. F5.2b: transformación
- <a id="docs-qwen-93-f53"></a>Línea 1041 · 9.3. F5.3
