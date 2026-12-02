# DQ-PILOT.32 — Worker y lanzador exclusivos para Qwen E0

**Preparado y verificado en CPU; pendiente de autorización del operador.** Este paso no ejecutó inferencia ni realizó cambios en el estado durable de FastAPI.

El adaptador `scripts/dq_pilot32_e0_contract.py` reconstruye transcript y prompt desde la descripción durable y valida íntegramente la solicitud original. Emite `dq-pilot32-qwen-e0-worker-request-v1` para el worker exclusivo, sin modificar el contrato de FreeText existente. El lanzador relee la sesión desde FastAPI antes del intento; el worker comprueba la copia vinculada, el plan, la autorización y la reserva montados en solo lectura, y recalcula el SHA-256 del manifiesto completo antes de cargar pesos.

La imagen histórica ARM64 se fija por ID; su Transformers 5.9.0 reconoció EOS `[151645, 151643]` y PAD `151643`. El contexto se limita a 40.960 posiciones del modelo; se rechaza en vez de truncar. En la imagen, el prompt real ocupó 203 tokens y la plantilla aplicó `enable_thinking=false` sin fallback. Se fija decodificación greedy, semilla 0 para Python y Torch, 256 tokens nuevos y `temperature`, `top_k`, `top_p` nulos en Transformers. El `0.0` de `GenerationConfig` histórico representa la política del adaptador, no la temperatura enviada a Transformers. No se promete determinismo bit a bit en CUDA.

## Ejecución y parada

- Una operación, un contenedor por sesión, un intento, una carga y una inferencia. Exclusión local con `flock`, reserva exclusiva por sesión y marcador del worker sin sobreescritura. La reserva se conserva tras fallo; no se reintenta. La aprobación debe usar un archivo separado y no caducado, con hashes, sesión y flags coincidentes; no se firma criptográficamente y presupone un operador local de confianza con acceso a Docker. Conservar la reserva y no reutilizar la aprobación tras una limpieza del host.
- La imagen no se descarga. Docker aísla la red del worker, monta solo su código, paquete, checkpoint Qwen y directorio privado de salida. La consulta Ollama se efectúa en el host por loopback, sin redirecciones. No hay acceso a GT ni continuación a CT2L.
- Deadline de operación de 360 s desde el arranque de Docker, con alarma en el host y respaldo en el worker. Al expirar se inicia la detención y se verifica el estado Docker; si sigue activo se solicita `kill`. El tiempo de parada y verificación es adicional al deadline. Si Docker o la telemetría no confirman la liberación, se registra fallo, no se publica un resultado exitoso y no se reintenta.
- Gate de memoria disponible ≥40 GiB, variación preflight ≤1 GiB, PSI `avg10` <0,10, y límite observado de RSS del worker de 32 GiB. Durante y después se comprueban contadores de swap, reclaim directo y OOM, procesos CUDA ajenos, y ausencia de modelos residentes en Ollama. El pico asignado por Torch se registra y se rechaza un resultado >32 GiB. RSS, presión host y pico asignado son controles por muestreo o comprobaciones posteriores, no una reserva ni un límite duro de memoria unificada. El gate falla si falta la telemetría; los falsos positivos por actividad ajena no dan permiso para alterar otros servicios.
- Resultado y artefactos privados en `/tmp/opencode/dq-pilot32-state/`: interpretar `qwen-e0.json` como resultado aceptado solo si `terminal-commit.json` indica `COMPLETED` y coincide su SHA-256. El resultado no adelanta el estado de la sesión durable ni dispara otra etapa.

## Evidencias

- 15 pruebas automatizadas CPU de contrato y ciclo de vida, incluidas alteración, caducidad, consumo, bloqueo concurrencial, red, rechazo de CT2L, timeout y fallo de liberación.
- Validación de la solicitud real y manifiesto completo sin cargar pesos; prueba del tokenizer y plantilla en la imagen fijada sin CUDA. Prueba Docker de timeout con proceso CPU resistente a SIGTERM: `Running=false`, `Pid=0`, código `137`.
- La sesión `dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97` permanece byte por byte igual que en DQ-PILOT.30. El paquete original permanece intacto y no es aceptado por el lanzador nuevo.
- Paquete pendiente: `/tmp/opencode/dq-pilot32-qwen-e0.4UzNqm/pending/`. Próximo paso: autorización explícita y acotada a sus hashes, seguida de preflight en vivo. Ninguna otra etapa quedó autorizada.
