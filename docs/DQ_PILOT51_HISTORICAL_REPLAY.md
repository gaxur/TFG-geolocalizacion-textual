# DQ-PILOT.51 — Reproducción local de CT2L y DialogueVPR oficiales

## Caso seleccionado y verificación

**H27 A0/R0** de [DQ-DEV.60](DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md): búsqueda exhaustiva CT2L de 253 celdas de `madrid-50m`, texto ES literal sin Qwen. [DQ-PILOT.17](DQ_PILOT17_RUNTIME_CONTRACT_RECOVERY.md) enlaza ese mismo ranking y un panel Mapillary ciego a la solicitud oficial reproducida en [DQ-PILOT.18](DQ_PILOT18_GPU_PHASE_A_RESULT.md), con `graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` (Qwen2.5-VL-7B). No se consultaron GT ni casos excluidos. No se ejecutaron modelos ni se adquirieron datos nuevos.

| Artefacto | SHA-256 |
|---|---|
| Plan CT2L (configuración, entrada y universo congelados) | `d8f3126642624ea4823aab23ff7bb296ccb2fe0ca846af6852d7b89309f23b3e` |
| Registro terminal SupervisorV3 CT2L | `ce6ae903ff0eb9a6fa0a27592cb55cbed7367f76547a04fe91a62a42fe22bbcc` |
| Ranking CT2L original, 253 filas | `ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f` |
| Universo de IDs / orden / puntuaciones originales | `c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356` / `3a6b35d0c0f57ad53b8aabe4ee623e31466f6b0c554fbad0caa580b0e4dfbf52` / `17280f68c6432c4ec50945bad30deb93d6af82170e811a70f876151236cd1fd7` |
| Reserva Top-20 derivada de las primeras filas, no reordenada | `0b0fecb837997db556df21b1b1f37fcf292dad8bb25fa75ed707e72d4fa579d0` |
| Panel Mapillary / linaje privado | `db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60` / `876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b` |
| Solicitud ciega oficial / configuración de ejecución normalizada | `bc0552fc3c15262c82dd171706e1a30e3ae03415fbb6e382a92960c29ec18fad` / `52eb8f0c4ce7a83f31110b6f8eb48b081e85b2da295fecffb8c8dd1f8c2fea13` |
| Manifiesto final / resultado público oficial EN | `4730d13ab2e1742997cb05c9b016a19711b147089282712fc75070a89fd90fb1` / `b606016e38b75d9a827f4a3047114a363cc373f513bed409b3035495702d9523` |

Mapillary: **puestos 1, 2, 3 y 12**, todos en la reserva. I1/I3 son vistas externas asociadas; I2/I4, fotos interiores a su celda. Se cruzan ID de candidato, puesto, alias, ID Mapillary, bytes, longitud y SHA en ranking, linaje, panel, solicitud y manifiesto. La solicitud original al modelo solo lleva el historial y evidencia con alias: no incluye coordenadas, puntuaciones ni puestos. Los cuatro JPEG verificados son:

| Alias / puesto | SHA-256 (JPEG) |
|---|---|
| I1 / 1 | `73e92f80a032afcfc382976c876bd699504c407c2cb03bd6009fb763a0fef7f5` |
| I2 / 2 | `a86da6dbda80cfaa0e3e83f50763fa4d089d0d59c271ef884b68ad63acd32390` |
| I3 / 3 | `04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760` |
| I4 / 12 | `f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862` |

La tabla de rutas y hashes anclados está en [el adaptador](../backend/atlas_api/dq_historical_replay.py). Se lee la pregunta del resultado público, no una regeneración ni una salida cruda: «What specific feature can be seen on the building to the left of the witness?». La evidencia acredita identidad y procedencia, no capacidad discriminativa ni validez perceptual. No se encontró una traducción Qwen archivada verificable para esa pregunta exacta.

## Puente y uso local

El adaptador reutiliza el validador SupervisorV3 y las rutas iterativas de estado, decisiones de traducción, respuestas y SSE. La reproducción es opt-in: `ATLAS_DQ_ITERATIVE_ENABLED=true`, `ATLAS_DQ_ITERATIVE_SESSION_ROOT` en un directorio privado separado y `ATLAS_DQ_HISTORICAL_ROOT` apuntando a la raíz **local** de las rutas fijadas (en esta comprobación, `/tmp/opencode`). No configurar los modos operacionales ni montar un buzón supervisado para una estación de revisión. Arrancar solo FastAPI y Vite en loopback con `VITE_ATLAS_UI_MODE=app`. No publicar el servicio ni montar el árbol completo de trabajo en un contenedor. Si se empaqueta posteriormente, montar solo los subárboles H27 necesarios en lectura y verificar atribución, cambios de imagen y condiciones de [licencias](LICENSES_AND_PERMISSIONS.md). El visor no redistribuye JPEG con el código; enlaza cada fuente y su licencia. No se añade una identidad de autor sin verificar.

- **Alta:** `POST /iterative/historical-replays` reserva ID de operación propio y crea sesión independiente; sus fuentes se verifican antes de habilitar el caso. Se escribe `execution_mode=historical_replay`, `supervised=false`, `gpu_used=false`, `search_executed=false`. Las rutas reales no aceptan esta sesión ni esta operación como entrada a workers.
- **Persistencia:** las 253 filas y la reserva original quedan privadas en la sesión; el navegador recibe el Top-10 y el panel verificado con referencias de medios de esa sesión. La actualización de estado, el recibo idempotente y los eventos se escriben en una única sustitución atómica bajo bloqueo.
- **Revisión:** se muestra EN archivada. Un operador puede aportar ES **manual, no Qwen**; luego debe declarar y aprobar explícitamente esa traducción concreta. Decisión y pares de hashes son propios de la sesión. No se afirma validación formal. Si no hay traducción o se rechaza, no se habilita la respuesta.
- **Respuesta:** se conserva literalmente y se recupera tras recarga. Termina la reproducción sin E1, sin alterar ranking ni descripción de inferencia. No constituye una nueva salida de Qwen, CT2L ni DQ-Pilot.

## Verificación y pendientes

Se probaron hashes, asociaciones de fotos, rechazos de operaciones cruzadas o pretendidamente reales, idempotencia, fallo de escritura sin SSE, reinicio y reanudación SSE. Firefox automatizado comprobó Top-10 y los cuatro JPEG reales, borrador/decisión/respuesta de prueba, SSE con cursor y dos recargas. Se usó el mapa 2D de respaldo con WebGL deshabilitado; **no** se verificaron en esta tarea el render WebGL ni teselas PMTiles reales. Las regresiones de navegador DQ45 (E0–E3) y DQ46 (terminales simulados) también pasaron, sin confundir fixtures con inferencia real.

Para repetir las verificaciones del caso histórico desde la raíz del repo:

```sh
ATLAS_DQ_HISTORICAL_TEST_ROOT=/tmp/opencode PYTHONPATH=.:src python -m pytest -q tests/test_dq_pilot51_historical_replay.py
PYTHONPATH=.:src python -m tests.browser_dq_pilot45_cpu --historical /tmp/opencode
npm --prefix frontend test
```

**Gate B real sigue bloqueado.** Qwen debe entregar primero un terminal real E0 aceptado por FastAPI con salida íntegra y liberación verificada; se conserva la decisión de [DQ50](DQ_PILOT50_E0_MEMORY_DECISION.md). CT2L necesita su propia autorización y terminal unido a esa salida Qwen. Para reemplazar la reproducción por DQ-Pilot nuevo falta incorporar al puente supervisado la preparación de panel de la reserva vigente, su revisión, el terminal oficial ligado a sesión/ronda/panel/ranking y su liberación, y la traducción Qwen con aprobación por pregunta. El visor ya consume las proyecciones de ranking, medios, pregunta y revisión; el nuevo productor debe respetar esos contratos, no reinterpretar la reproducción como E0 y no arrancar E1 desde ella.

**Siguiente acción:** revisión humana local de la pregunta EN frente a los cuatro JPEG de H27 y, solo si es utilizable, aportar y revisar su traducción manual para esta reproducción. No inicia modelos ni desbloquea Gate B.
