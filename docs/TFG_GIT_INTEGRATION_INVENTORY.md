# Inventario para la integración definitiva

## Referencias comprobadas el 1 de diciembre de 2026

| Checkout | Rama y HEAD | Diferencia respecto a la referencia local `origin/main` |
|---|---|---|
| `TFG-geolocalizacion-textual` | `main`, `aad227e` | 0 por delante, 1 por detrás, con modificaciones locales y archivos sin seguimiento |
| `TFG-geolocalizacion-textual-maplibre-pgx` | `feature/mvp-maplibre-progress-pgx`, `70d740b` | 2 por delante, 1 por detrás, con modificaciones locales y archivos sin seguimiento |

El ancestro común de ambos HEAD y la base del delta PGX es
`aad227e`. La referencia local `origin/main` apunta a
`f0666a0aa645c42d744a74d245a60402c4c5ea16` en los dos checkouts.
La consulta de solo lectura a GitHub confirmó ese mismo SHA en
la rama remota `main` durante esta revisión. La coincidencia
queda fechada y se revisará antes de integrar.
[Commit consultado](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/f0666a0aa645c42d744a74d245a60402c4c5ea16).

El inventario local desglosa modificaciones, altas sin seguimiento,
paths exclusivos, coincidencias de bytes comprobadas, rutas con
versiones divergentes, cambios propios de cada HEAD y candidatos
a colisión con el commit remoto. La comparación de datos y rutas
privadas queda en la clasificación por nombre. Los blobs de
expedientes sellados se conservan en su custodia.
El corte inventarió 64 cambios con seguimiento y 246 altas
locales en el activo, y 36 cambios con seguimiento y 168 altas
locales en PGX. La comparación contó 87 versiones divergentes
y una coincidencia de bytes entre paths presentes en ambos.
[Inventario detallado](../.runtime/mvp-general-development/mapillary-e3-refinement-final-20261201/git-inventory.json).

## Componentes y precedencia propuesta

| Componente | Base propuesta | Cotejo y dependencias |
|---|---|---|
| Sesiones y API del perfil ampliado | Checkout activo y lectura de los contratos de `f0666a0` | Colisión por altas del mismo path en `dialogue_sessions.py`, rutas, ejecutores, salud y settings. Preservar recuperación E0–E3, API, SSE, separación normal/experimental y fallos de worker. Revisar qué consumidores conservan las rutas FreeText previas. |
| Frontend | Checkout activo para selector regional, diez celdas, consenso y sesiones actuales. PGX y `f0666a0` para progreso y cobertura de contratos antiguos | Colisión en `api.js`, `main.js`, `map-data.js`, `visuals.js`, Nginx y Compose. Comparar contratos y estado del navegador. Recuperar casos de regresión y mantener una implementación por flujo activo. |
| Extracción y verificación OSM | Política activa en backend y módulos geométricos y semánticos de PGX usados por el puerto | Dependencias `compact_osm_extraction`, `osm_geometry_verifier`, `hybrid_osm_extraction`, `osm_candidate_scoring`, F3 e índices regionales. Integrar con la corrección de timeout, el adaptador de 50 candidatos y la verificación literal. |
| VLM | Puerto nativo del activo más worker, caché y adaptadores PGX | Conciliar `visual_quality_gate.py`, el runner v4, política de scoring, OCR, deduplicación, gates y normalización de Top-50. Probar fallback por etapa y comprobación exacta de orden. |
| DQ-Pilot, Qwen y CT2L | Checkout activo y fuentes nativas más recientes con procedencia comprobada | El código de arranque todavía depende de módulos `research/` y scripts en la copia nativa. Revisar contra la base de `f0666a0`, reconciliar parches y registrar qué archivos del runtime son propios y reproducibles. Conservar DQ56, StageLease, MemoryGuard, hashes y checkpoints congelados. |
| Factorial y observador | Adaptador de sesión y observador del activo, junto con `factorial_execution.py` y dependencias confirmadas en PGX | Mantener el contrato frontend sin Codex y la separación del canal del observador. Conservar matriz, reanudación, sellos, procedencia de respuestas y exclusión de GT. |
| Docs, schemas y pruebas | Consolidación manual de ambas bases siguiendo ROADMAP y los contratos activos | Solapamientos en DECISIONS, EXPERIMENTS, fases, `README.md`, schemas F3/F4/F5 y suites. La fecha de archivo por sí sola no determina la versión correcta. No abordar la memoria LaTeX en esta integración funcional. |

## Artefactos y secuencia de PR 1

- Conservar localmente los tres `source.osm`, índices regionales,
  manifests de identidad, geometrías, rasters, embeddings, JPEG
  Mapillary, rankings y hashes de E0–E3, intentos fallidos,
  snapshots de API, SSE y Chromium, y recibos de recursos.
- Mantener fuera de GitHub pesos y binarios de modelos, datasets,
  corpus y metadatos de custodia, H38–H61, GT, fotos y coordenadas
  de testigos, secretos y `.env`, logs y recibos privados, sockets,
  venvs, ruedas, cachés, galerías, PMTiles grandes y árboles
  `.runtime/` y `runtime/` de ejecución. Publicar manifests,
  huellas y fixtures sanitizados que sean necesarios y tengan
  licencia y procedencia revisadas.
- Tras el cierre funcional y la reorganización autorizada, proteger
  cada delta con inventario y copia local privada. Revisar y
  actualizar la referencia remota con autorización. Partir de la
  cabeza de `origin/main` verificada en ese momento, en una rama de
  integración y un árbol aislado. Incorporar por componentes
  los dos deltas locales y el código propio imprescindible del
  runtime nativo. Resolver solapamientos con las pruebas que fijan
  el comportamiento de cada consumidor.
- Preparar PR 1 con el sistema reproducible, documentación de
  seis fases, regresión offline, alcance de perfiles CUDA, auditoría
  de archivos staged, custodia y calibración requeridas. La apertura
  de PR 1 requiere autorización del titular. Congelar el commit y
  los artefactos para las 400 ejecuciones solo después de ese paso.
  PR 2 recogerá el análisis, las tablas y gráficas tras la campaña.

Esta inspección usó referencias y estados de solo lectura. Los cambios
locales se conservan, incluido el checkout PGX y la memoria LaTeX.

## Calificación CT2L y candidatos offline

| Activo | Custodia o estado para integración |
|---|---|
| Perfil CT2L independiente GB10 FP32, cuBLAS TF32 permitido | Calificado para E3. Conserva checkpoint original, alcance SHA-256, recibos, código sellado y guardas. Integración y dispositivos definitivos quedan para el cierre del bloque B. [Perfil e inventario de huellas](../.runtime/mvp-general-development/dq56-continuity-20261201/ct2l-profile-inventory.json). |
| Evidencia CT2L | Conservar el cotejo de 1.671 IDs, vectores observados de 768 componentes, rankings completos, distribuciones, monitor, traza, preflight, postflight y StageLease. El original del embedding histórico sigue ausente. [Comparación íntegra](../.runtime/mvp-general-development/ct2l-reproducible-20261130/qualification-e3-tf32-20261201/three-way.json). |
| Admisión Qwen por proposiciones | Implementación y pruebas de la cobertura actual. Mantener el recibo E0–E3 en custodia local y calificar cobertura del contexto activo antes de activar la puerta compartida. [Comparador](../src/tfg_phase0/dialogue_propositions.py) · [Recibo offline](../.runtime/mvp-general-development/dq56-continuity-20261201/text-proposition-audit.json). |
| DQ-Pilot v2/v4/v5 | Candidato offline común para los dos montajes. Conservar configuración, auditador y diffs privados. La robustez queda para calibración. [Configuración](../config/dq_prompt_configuration_candidate.json) · [Cotejo](../.runtime/mvp-general-development/dq-prompt-candidate-offline-20261201/prompt-audit.json). |
| VLM conjunto y F5.3 condicionado v2 | Preservar el cotejo offline del VLM, los 16 veredictos y el análisis de H33. Conservar F5.3 determinista y su selector híbrido. La calificación real del VLM sucede después de DialogueVPR. [Evidencia](CT2L_INDEPENDENT_QUALIFICATION.md#vlm-independiente-y-refinamiento). |

## Inventario operativo de los cinco modelos

Se distingue instalación y verificación offline, inferencia real
calificada, integración, validación funcional y validación
científica. Las latencias corresponden a los expedientes indicados.
La validación científica B-11, la calibración y la integración
definitiva de los perfiles nuevos siguen abiertas.

| Componente y dispositivo objetivo | Instalación, entorno y dependencias residuales | Inferencia real o validación funcional acreditada | Latencia archivada | Paridad, admisión y robustez pendientes |
|---|---|---|---|---|
| **Qwen3-8B textual · GB10** | Venv DQ56 instalado y verificado, BF16/SDPA ATS. La referencia ordinaria conserva el perfil CPU previo. Las rutas de dependencias del worker CUDA archivado pertenecen al venv. | E0–E3 de desarrollo con recibos reales e intérprete independiente. | Pared API E0–E3 55,097 / 51,453 / 48,947 / 39,969 s. | Historial completo en ambos montajes con el candidato v2 offline. Faltan validación ciega, decisión de admisión desatendida e integración común. |
| **CrossText2Loc · GB10** | Venv CT2L propio con CLIP y Torch CUDA. El worker calificado resuelve paquetes y bibliotecas en el venv. El ordinario sigue usando la imagen histórica de CT2L. | GB10 FP32 con permiso TF32 de cuBLAS calificado para E3. Igualdad de 1.671 similitudes y orden. El flujo histórico recupera los candidatos E0–E3. | 28,258 s autorización–cierre y 283,444 ms de codificación CUDA. | Migración e integración ordinaria/factorial del puerto calificado. Medir estabilidad y latencia representativa en calibración. CPU en reserva. |
| **DQ-Pilot · GB10** | Venv DQ56 y procesador local Qwen2.5-VL. Los tres recibos vinculan intérprete y dependencias independientes. La referencia ordinaria conserva CPU BF16/SDPA. | Q1–Q3 de desarrollo con DQ56, BF16/SDPA, encoder secuencial y cierre admitido. | Pared de worker 74,975 / 33,359 / 36,330 s. Generación 52,317 / 13,516 / 16,407 s. | Paridad offline del candidato v2/v4/v5, panel, historial y validadores. Faltan robustez semántica, observador aislado en trayectoria completa e integración. |
| **F5.3 condicionado v2 · CPU y GB10** | Ruta determinista CPU y entorno DQ56 con LMFE instalados. Las alternativas históricas de extracción conservan su propia procedencia. Falta un puerto supervisado para el selector de catálogos v2. | Cierre funcional CPU de E3 con cobertura y validación comunes. Control GB10 BF16/SDPA del extractor estático. | CPU E3 9,83 ms en los dos tramos de preparación/admisión. El control CUDA estático registró 25,30 s de generación. | Catálogos y abstención verificados offline. Faltan inferencia real del selector, rechazo global en su integración y paridad de la ruta híbrida. |
| **Qwen3-VL-8B-Instruct · GB10** | Puerto independiente DQ56 BF16/SDPA conjunto, verificado offline. La referencia ordinaria conserva CPU de una vista. H33 conserva la procedencia de su worker histórico. | H33 real con cuatro vistas y 16 veredictos. E3 acredita el fallback neutro. | H33 100,500 s de worker y 115,783 s de etapa en el perfil histórico. | Paridad de planes y activos offline. Falta prueba real del entorno independiente después de DialogueVPR con claims admisibles, robustez e integración. |

La independencia definitiva incluye retirar el uso operativo de
rutas o imágenes heredadas al desplegar los perfiles calificados.
Los cinco perfiles son verificables por ámbito. La instalación
de un entorno y la paridad de un plan en seco aportan evidencia
distinta de su uso efectivo en producción.
[Recibos y perfil CT2L](../.runtime/mvp-general-development/model-consolidation-20261201/models.json) ·
[Auditoría de dependencias](TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo) ·
[Latencias y perfiles de referencia](F53_E3_REFINEMENT_CLOSURE.md#perfiles-de-operación-y-alcance).

La distribución objetivo mantiene en GB10 Qwen textual,
CrossText2Loc, DQ-Pilot, el selector F5.3 cuando proceda y
Qwen3-VL-8B. F5.3 determinista, OSM, agrupamiento y administración
se ejecutan en CPU. StageLease mantiene GB10 secuencial. Si
reaparecen problemas de memoria, decidir según equivalencia,
estabilidad, consumo medido, latencia y frecuencia. La memoria
unificada se mide en cualquier combinación.
