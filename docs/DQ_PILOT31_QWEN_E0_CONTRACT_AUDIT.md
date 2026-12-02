# DQ-PILOT.31 — Auditoría del contrato Qwen E0

**Estado: detenido antes de regenerar una autorización ejecutable.**

| Aspecto | Preparador del piloto | Worker FreeText existente |
|---|---|---|
| Contrato | `dq-pilot28-qwen-e0-request-v1` | `atlas-dialogue-freetext-qwen-worker-request-v1`, también usado por FastAPI |
| Vinculación | ID de sesión, hash de descripción, transcript, prompt, identidad y restricciones | Comprueba versión del prompt y hashes de transcript y prompt; recibe modelo y salida por CLI. No comprueba sesión ni manifiesto esperado antes de cargar. |
| Generación | Greedy, `temperature=null`, 256 tokens, sin thinking | `GenerationConfig()` fija semilla 0 y `temperature=0.0`; la llamada a Transformers usa `temperature=None`. No hay contradicción numérica demostrada: son capas distintas. El worker no consume la configuración del paquete. |
| Tokens y contexto | No fija EOS, PAD, top-p, top-k ni límite de entrada | Hereda opciones del modelo/runtime; no comprueba el presupuesto de contexto. Si la plantilla rechaza `enable_thinking`, vuelve a invocarla sin ese argumento. La semilla no garantiza determinismo estricto en CUDA. |
| Salida | Prevé resultado, telemetría, liberación y cierre | Escribe atómicamente texto FreeText en inglés y raw; rechaza salida vacía, >2400 caracteres o que empiece por bloque de código o JSON. No emite los otros tres artefactos. |

El lanzador histórico `scripts/run_dq_dev631_h28_e0.py` usa Docker sin red y modo offline, y fija 360 s para Qwen. Su timeout mata el cliente Docker, no acredita la parada del contenedor; el flujo está ligado a otra autorización y continúa con CT2L. No se puede reutilizar como lanzador E0 aislado. Tampoco queda demostrada para esta sesión la aplicación de los límites de memoria, PSI, swap, reclaim, OOM, CUDA ajena o la liberación del proceso.

El paquete de DQ-PILOT.30 se conserva sin cambios. Tiene `approved=false` y `gpu_authorized=false`, y no debe utilizarse para ejecutar. Para el nuevo contrato hay que fijar la configuración efectiva a partir del snapshot y del runtime históricos, separar el adaptador de los consumidores FreeText existentes y verificar un lanzador E0 aislado con parada explícita y comprobación postflight. Después corresponde regenerar y probar el paquete en CPU antes de pedir autorización.
