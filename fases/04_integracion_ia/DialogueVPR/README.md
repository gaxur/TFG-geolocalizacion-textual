# DialogueVPR y DQ-Pilot

## 1. Objetivo

Reducir la ambigüedad entre candidatos con preguntas que un testigo exterior pueda responder.

## 2. Funcionalidad

Proponer una propiedad nueva del referente seleccionado, contrastar la pregunta y publicar como máximo tres turnos.

## 3. Modelo, versión y procedencia

DQ-Pilot de graysonggg/dlgpr, revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`. Qwen3-VL-2B revisa en una etapa separada.

## 4. Características técnicas

Visión secuencial, BF16 y SDPA. La planificación de recursos precede a la carga.

## 5. Arquitectura

Registro de observaciones → objetivo semántico → generación → revisión → publicación. Cada resultado conserva su procedencia.

## 6. Fundamentos

Una pregunta informativa distingue posibilidades aún abiertas sin presuponer la respuesta ni cambiar el referente.

## 7. Algoritmos y fórmulas

Eliminar atributos ya cubiertos, exigir observabilidad y diversificar propiedades. La proporción propia es el número de preguntas legítimas generadas por DQ dividido por el total del protocolo.

## 8. Implementación del TFG

El [almacén por etapas de V3](dialogue_phased_runtime.py) conserva la configuración y las instantáneas de cada turno. En la [prueba de recuperación](tests/test_dialogue_fork_recovery.py) se valida una respuesta pendiente, se comprueba la integridad del origen y se exige que el destino empiece sin intentos ni autorizaciones heredadas. El arranque del segundo turno de CT2L con la sesión histórica necesita el expediente original.

La [admisión de proposiciones de texto](dialogue_proposition_history_v3.py) y su [gramática de escena](dialogue_scene_propositions_v3.py) son candidatas de desarrollo. [Condiciones de calificación](../../../docs/ESCENAS_DESARROLLO_CALIFICACION.md). El cambio de ubicación conserva la versión activa.

La política reconstruye el objetivo tras generar y conserva también intentos rechazados y motivos del respaldo. [dq_semantic_targets.py](../../../src/tfg_phase0/dq_semantic_targets.py) · [dq_observation_ledger.py](../../../src/tfg_phase0/dq_observation_ledger.py) · [personal_dq_fallback.py](../../../scripts/personal_dq_fallback.py).

## 9. Entradas y salidas

Entran prefijo, reserva y panel de fotos ordenadas. Sale una pregunta admitida con origen o un estado persistido que exige recuperación.

## 10. Integración

Cada respuesta literal realimenta al intérprete y al recuperador. Una pregunta de catálogo siempre conserva esa atribución.

## 11. Configuración

`dq-preselected-target-v2` desde el primer intento. Objetivo de al menos el 50 % de preguntas propias en doce diálogos y 36 preguntas tras el piloto.

## 12. Dependencias

Exclusión de fotos del testigo, orden del panel, decodificador fijado, revisor separado y controles de infraestructura.

## 13. Dispositivo y justificación

DQ-Pilot se ejecuta exclusivamente en GB10. El revisor trabaja en CPU para mantener separadas generación y admisión.

## 14. Optimizaciones

Esperar una ventana estable evita consumir un intento durante presión de memoria. El objetivo previo reduce propuestas redundantes.

## 15. Problemas encontrados

Los vetos por recursos y las atribuciones ambiguas limitaron el uso efectivo. Repetir una consulta sobre una misma foto no aumenta el número de escenas.

## 16. Soluciones

Verificar liberación, ranking, propósito y prefijo antes de ofrecer una alternativa excepcional. Si falla Qwen o CT2L, persistir y detener el avance.

## 17. Experimentos

Contrastar disponibilidad en C3 por separado de la terna prospectiva. Registrar por turno origen, aceptación, literal y descarte.

## 18. Resultados positivos y negativos

La selección corregida se empaquetó en ambos controladores para V01–V08. La única diferencia de las 36 fuentes compartidas del espejo es `dq_iterative_context.py`, generado desde el revisor corregido. Se rechazaron las 110 alteraciones de archivos, configuración, entorno y autoridad. La simulación recuperó los tres estados pendientes de revisión y sus tres escrituras. La repetición de nueve paneles anteriores y 32 vistas por controlador comprobó las exclusiones propuestas en desarrollo. La admisión de las dos nuevas vistas y la ejecución protegida siguen pendientes. [Resultados del piloto](../../05_experimentos/DialogueVPR/README.md).


C3 produjo tres preguntas propias tras cuatro generaciones. El piloto formal cuenta 1/3. El agregado histórico 26/54 carece de independencia para esa acreditación.

## 19. Limitaciones

Terminó la valoración categórica del titular. El [contraste de desarrollo](../../05_experimentos/DialogueVPR/README.md#alcance-del-referente-y-del-recuento) conserva los motivos de IA separados. El validador exige alcance visible para recuentos en un lugar y un segundo referente inequívoco para relaciones. La revisión local exige cotejo de los dos perfiles antes de desplegarse. La sustitución de Centro y la continuidad de Retiro están sujetas a [custodia, testigo, exclusiones y permisos](../../../docs/INTERVENCIONES_ACREDITACION.md).

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/DialogueVPR/tests/test_dq_semantic_targets.py fases/04_integracion_ia/DialogueVPR/tests/test_dq_observation_ledger.py tests/test_personal_question_review.py
```

## 21. Evidencias

[Serie experimental de DialogueVPR](../../05_experimentos/DialogueVPR/README.md) · [Protocolo del piloto](../../05_experimentos/DialogueVPR/PILOTO_HIBRIDO_GB10_PUNTO_4.md) · Preselección histórica (evidencia local).

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/DialogueVPR/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-dialoguevpr_technical_report"></a>Línea 19 · DialogueVPR en el TFG
- <a id="04-integracion-ia-dialoguevpr_technical_report-1-origen-y-alcance"></a>Línea 465 · 1. Origen y alcance
- <a id="04-integracion-ia-dialoguevpr_technical_report-10-flexible-batch-y-validadores"></a>Línea 708 · 10. Flexible, Batch y validadores
- <a id="04-integracion-ia-dialoguevpr_technical_report-11-qwen-textual-y-acumulación"></a>Línea 795 · 11. Qwen textual y acumulación
- <a id="04-integracion-ia-dialoguevpr_technical_report-12-optimización-de-crosstext2loc"></a>Línea 818 · 12. Optimización de CrossText2Loc
- <a id="04-integracion-ia-dialoguevpr_technical_report-13-guardas-y-telemetría"></a>Línea 835 · 13. Guardas y telemetría
- <a id="04-integracion-ia-dialoguevpr_technical_report-14-piloto-integrado-e0e3"></a>Línea 984 · 14. Piloto integrado E0–E3
- <a id="04-integracion-ia-dialoguevpr_technical_report-15-validación-h33"></a>Línea 1008 · 15. Validación H33
- <a id="04-integracion-ia-dialoguevpr_technical_report-16-matriz-de-estado-e-integración"></a>Línea 1016 · 16. Matriz de estado e integración
- <a id="04-integracion-ia-dialoguevpr_technical_report-17-evaluación-y-trabajo-futuro"></a>Línea 1042 · 17. Evaluación y trabajo futuro
- <a id="04-integracion-ia-dialoguevpr_technical_report-19-perfil-secuencial-en-el-runtime-ordinario"></a>Línea 1220 · 19. Perfil secuencial en el runtime ordinario
- <a id="04-integracion-ia-dialoguevpr_technical_report-21-transición-del-encoder-al-prefill-en-gb10"></a>Línea 1287 · 21. Transición del encoder al prefill en GB10
- <a id="04-integracion-ia-dialoguevpr_technical_report-22-modos-de-ejecución-y-validación"></a>Línea 1399 · 22. Modos de ejecución y validación
- <a id="04-integracion-ia-dialoguevpr_technical_report-23-contraste-de-la-adaptación-multimodal-del-6-de-diciembre"></a>Línea 1454 · 23. Contraste de la adaptación multimodal del 6 de diciembre
- <a id="04-integracion-ia-dialoguevpr_technical_report-4-infraestructura-gb10-y-carga"></a>Línea 541 · 4. Infraestructura GB10 y carga
- <a id="04-integracion-ia-dialoguevpr_technical_report-5-dq-pilot-en-gpu"></a>Línea 558 · 5. DQ-Pilot en GPU
- <a id="04-integracion-ia-dialoguevpr_technical_report-6-dq-pilot-en-cpu-y-control-de-salida"></a>Línea 619 · 6. DQ-Pilot en CPU y control de salida
- <a id="04-integracion-ia-dialoguevpr_technical_report-8-selección-espacial-y-calidad"></a>Línea 666 · 8. Selección espacial y calidad
- <a id="04-integracion-ia-dialoguevpr_technical_report-bloqueo-recurrente-en-la-pgx-compartida"></a>Línea 914 · Bloqueo recurrente en la PGX compartida
- <a id="04-integracion-ia-dialoguevpr_technical_report-comparación-con-la-evaluación-oficial-de-dialoguevpr"></a>Línea 312 · Comparación con la evaluación oficial de DialogueVPR
- <a id="04-integracion-ia-dialoguevpr_technical_report-finalización-anticipada-en-flexible"></a>Línea 737 · Finalización anticipada en Flexible
- <a id="docs-mvp_dialoguevpr"></a>Línea 1580 · DialogueVPR Flexible en el MVP
- <a id="docs-mvp_dialoguevpr-abstención-automática-experimental"></a>Línea 1759 · Abstención automática experimental
- <a id="docs-mvp_dialoguevpr-agrupamiento-espacial-del-ranking-final"></a>Línea 2238 · Agrupamiento espacial del ranking final
- <a id="docs-mvp_dialoguevpr-api-y-navegador"></a>Línea 1661 · API y navegador
- <a id="docs-mvp_dialoguevpr-cierre-funcional-e0e3-del-26-de-noviembre-de-2026"></a>Línea 2134 · Cierre funcional E0–E3 del 26 de noviembre de 2026
- <a id="docs-mvp_dialoguevpr-cobertura-visual-incompleta"></a>Línea 1728 · Cobertura visual incompleta
- <a id="docs-mvp_dialoguevpr-comparación-offline-y-verificación"></a>Línea 2327 · Comparación offline y verificación
- <a id="docs-mvp_dialoguevpr-interpretación-flexible-v4-y-correcciones"></a>Línea 2092 · Interpretación Flexible v4 y correcciones
- <a id="docs-mvp_dialoguevpr-protocolo-mínimo-de-validación-real"></a>Línea 1820 · Protocolo mínimo de validación real
- <a id="docs-mvp_dialoguevpr-registro-del-25-de-noviembre-de-2026"></a>Línea 1962 · Registro del 25 de noviembre de 2026
- <a id="docs-mvp_dialoguevpr-verificación"></a>Línea 1845 · Verificación
