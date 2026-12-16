# Backend y API de sesión

## 1. Objetivo

Coordinar cada consulta desde el registro hasta la publicación de su resultado.

## 2. Funcionalidad

Validar la variante, persistir turnos, supervisar despachos y recuperar el último estado confirmado.

## 3. Modelo, versión y procedencia

API FastAPI del proyecto y controladores personales del perfil exterior del 13 de diciembre. FreeText v9b se reproduce en su revisión histórica.

## 4. Características técnicas

Sesiones por identidad de consulta, operaciones por etapa y revisiones publicadas vía SSE.

## 5. Arquitectura

Una capa de control valida entradas y recibos. Los trabajadores ejecutan las etapas en serie y liberan recursos antes de la siguiente.

## 6. Fundamentos

La idempotencia requiere recuperar un efecto confirmado incluso si se pierde su respuesta HTTP.

## 7. Algoritmos y fórmulas

Vincular operación, sesión, revisión y liberación. Ante repetición devolver el efecto persistido solo si coincide la identidad completa.

## 8. Implementación del TFG

La transferencia entre etapas conserva literal y procedencia. El adaptador factorial comprueba la identidad de la ejecución. [dialogue_handoff.py](../../../backend/atlas_api/dialogue_handoff.py) · [factorial_adapter.py](../../../backend/atlas_api/factorial_adapter.py) · [dialogue_passive_window.py](../../../backend/atlas_api/dialogue_passive_window.py).

## 9. Entradas y salidas

Llegan solicitudes, respuestas y recibos. Se devuelven revisiones, preguntas o un estado pendiente que explica el bloqueo.

## 10. Integración

El frontend se reconecta al estado persistido. El supervisor y el observador utilizan canales y autoridades separados.

## 11. Configuración

Presupuestos independientes para E0–E3 y Q1–Q3. El reintento HTTP conserva el presupuesto consumido de la operación.

## 12. Dependencias

FastAPI, almacenamiento de sesiones, sockets de servicio, control de recursos y configuración de la variante.

## 13. Dispositivo y justificación

CPU para validación y persistencia. Los trabajadores conservan el dispositivo propio de cada componente.

## 14. Optimizaciones

Confirmar antes de notificar y reutilizar el último efecto evita duplicar llamadas durante la recuperación.

## 15. Problemas encontrados

El cierre entre revisión y publicación y las respuestas perdidas podían causar repeticiones. La inyección histórica de FreeText difiere de la clase actual.

## 16. Soluciones

Recuperar el recibo por operación, validar el prefijo y separar la regresión histórica en una copia desechable.

## 17. Experimentos

Interrumpir después de escribir y antes de revisar. Comprobar el orden al reabrir y el veto de un recibo alterado.

## 18. Resultados positivos y negativos

La simulación recupera efectos escritos y pendientes. Un error sin clasificar conserva el prefijo y bloquea el despacho.

## 19. Limitaciones

Una operación protegida necesita autorización y liberación propias. Los permisos consumidos permanecen agotados.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider tests/test_personal_8080_gateway.py fases/04_integracion_ia/Infraestructura/tests/test_development_review_recovery.py tests/test_factorial_runtime_adapter.py fases/04_integracion_ia/Backend/tests/test_api_mvp1.py
```

La [comprobación HTTP](verificar_http.py) reúne las rutas de [MVP.1 y MVP.3](../../../docs/MVP.md).
Cada solicitud identifica una sola galería del piloto. Los tests usan un cliente
local con recuperación y transformación simuladas. El programa de línea de
comandos se reserva a una API piloto ya autorizada. Genera solicitudes reales.

## 21. Evidencias

[Diseño pareado y controles](../../05_experimentos/Evaluacion_factorial/README.md) · [Despliegue](../../../docs/MVP_PGX_DEPLOYMENT.md).

## Antecedente de integración y autorización de E1–E3

El cierre de la antigua PR3 unificó API y acceso por Nginx, revisó la persistencia, la concurrencia y el canal de eventos, y mantuvo la autorización acotada a la política y los archivos verificados. El control de entonces dio 60 pruebas de backend y 41 de frontend superadas. Se omitió una prueba de PMTiles por falta del recurso externo. No se ejecutaron modelos en esa remediación. El estado registrado fue `PR3_REMEDIATED_PENDING_REAL_E1_E3_VALIDATION`.

El plan de una sesión nueva exigía E0 propio, conservar el recibo de consumo anterior a la operación y continuar sin reiniciar turnos ya publicados. No constituye un permiso. Para el flujo actual mandan el [perfil exterior](../../../docs/PERFIL_EXTERIOR_1312.md) y la [validación funcional ordinaria](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md). Las aprobaciones antiguas no cubren la evaluación factorial.
