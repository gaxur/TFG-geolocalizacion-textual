# Fase 4 · Integración de los componentes de IA

## Frontera de ejecución

[Observador aislado](Observador/README.md) · [Variables y versiones](../../docs/PERFIL_EXTERIOR_1312.md) · [Pruebas pareadas](../05_experimentos/README.md). La guía que abre cada componente fija el uso actual. La fase 5 conserva las comparaciones de cada serie. La distribución histórica de FreeText y el perfil factorial de desarrollo requieren sus propias dependencias.

La aplicación interpreta la descripción con Qwen y recupera candidatos con
CrossText2Loc. Cuando se activa DialogueVPR, cada respuesta vuelve a pasar por
ambos pasos. El extractor prepara evidencia del relato admitido para las etapas
OSM y VLM activadas. El backend entrega el ranking y el progreso al frontend.
[Perfil común, dependencias y reproducción](Infraestructura/README.md) ·
[Cierre técnico y alcance](PHASE4_CLOSURE.md).

| Componente | Referencia principal |
|---|---|
| Intérprete textual y fidelidad | [Qwen](Qwen/README.md) |
| Recuperación exhaustiva y reutilización exacta | [CrossText2Loc](CT2L/README.md) |
| Generación, revisión y continuidad de preguntas | [DialogueVPR](DialogueVPR/README.md) |
| Cobertura de evidencias del relato | [Extractor OSM–VLM](Refinamiento/Extractor_Evidencias/README.md) |
| Verificación geométrica | [OSM](Refinamiento/Verificador_OSM/README.md) |
| Verificación fotográfica y ajuste de ranking | [VLM](Refinamiento/VLM/README.md) |
| API, sesiones y workers | [Backend](Backend/README.md) |
| Controles interactivos, progreso y mapas | [Frontend](Frontend/README.md) |
| Permisos, reservas y liberación | [Infraestructura](Infraestructura/README.md) · [Activación Atlas](../../docs/PGX_ACTIVACION_OPERATIVA.md) |
| Contratos y dependencias compartidos | [Módulos comunes](Modulos_comunes/README.md) |
| Respuesta automatizada y aislamiento | [Observador](Observador/README.md) |
