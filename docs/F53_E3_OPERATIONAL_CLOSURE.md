# Cierre operativo de E3 con F5.3 determinista

El 1 de diciembre de 2026, la sesión privada `3b4dee82-4f30-444a-826a-78fc6956a6c2` terminó en `completed/MAX_ROUNDS`. El resultado experimental de la continuación es `valid_without_refinement`. F5.3 v2 pasó la admisión completa y las políticas vigentes de OSM y VLM conservaron los 50 candidatos y su orden. Hubo una ejecución CPU y cero inferencias de modelos, descargas y reintentos.

Esta continuación parte del checkpoint E3 archivado. Las preguntas, las respuestas, las consultas y las recuperaciones E0–E3 proceden de operaciones históricas separadas. Sus tiempos acumulados excluyen esperas, revisiones y otros intentos. Se conservaron los terminales históricos, incluso los intentos F5.3 rechazados.
[Informe con datos completos](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/consolidated-report.json) ·
[Alcance autorizado](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/scope.json).

## Testimonio y recuperación E0–E3

> Me encuentro en una zona peatonal amplia, rodeada de edificios de varias plantas con fachadas de ladrillo rojizo y balcones de hierro. En la planta baja de los edificios hay soportales con arcos y varios establecimientos. El suelo está pavimentado con piedra y apenas hay vegetación. Desde este espacio se puede acceder a varias calles más estrechas a través de distintos pasos entre los edificios.

| Ronda | Pregunta conservada | Respuesta conservada |
|---|---|---|
| Q1 | ¿Qué tipo de edificio destaca por su diseño o material en esta zona? | Destaca un edificio de fachada rojiza con elementos decorativos de piedra clara alrededor de las ventanas y los balcones. Su diseño es más ornamentado que el de los edificios contiguos. |
| Q2 | ¿Cómo describirías la intersección de las calles en esta zona? | Las calles son estrechas y desembocan en el espacio peatonal desde distintas direcciones. No forman un cruce convencional de cuatro calles, sino que sus accesos están distribuidos de manera irregular entre los edificios. Algunos accesos están cubiertos por arcos. |
| Q3 | ¿Qué tipo de árboles se pueden ver en la zona peatonal? | Veo muy poca vegetación. No puedo confirmar si hay árboles ni decir de qué tipo son. |

E0 conserva la descripción inicial. E1–E3 añaden sucesivamente las tres respuestas. El informe de datos contiene las cuatro descripciones literales acumuladas y sus cuatro consultas cartográficas en inglés, las 1.671 puntuaciones por etapa, las reservas Top-50 y el cambio de posición y coseno de cada candidato en las seis comparaciones. La respuesta Q3 fue sintética y se archivó con su propia procedencia.
[Consultas, rankings y diferencias](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/consolidated-report.json) ·
[Procedencia del observador Q3](../.runtime/mvp-general-development/mapillary-q3-compact-history-20261201/q3-observer-provenance.json).

| Tramo | Candidatos que cambian de posición entre 1.671 | Compartidos en Top-10 | Compartidos en Top-50 |
|---|---:|---:|---:|
| E0 → E1 | 1.667 | 5 | 36 |
| E0 → E2 | 1.664 | 4 | 32 |
| E0 → E3 | 1.664 | 4 | 30 |
| E1 → E2 | 1.647 | 8 | 43 |
| E1 → E3 | 1.659 | 9 | 41 |
| E2 → E3 | 1.654 | 7 | 44 |

Las operaciones históricas admitidas usaron GB10. Qwen textual ejecutó BF16/SDPA con ATS. CrossText2Loc usó CUDA FP32 y `direct_mmap_text`. DQ-Pilot usó BF16/SDPA con encoder secuencial. El ranking CT2L mantuvo la celda Centro R0005_C0016 en primera posición de E0 a E3.

| Etapa histórica | Pared API por etapa, en segundos | Cómputo acumulado admitido |
|---|---|---:|
| Qwen textual E0–E3 | 55,097 / 51,453 / 48,947 / 39,969 | 40,198 s de generación |
| CT2L E0–E3 | 34,971 / 34,910 / 35,059 / 25,735 | 18,454 s de carga y 0,0183 s de cosenos |
| DQ-Pilot Q1–Q3 | 94,025 / 52,151 / 55,543 | 82,240 s de generación |

La pared histórica de E0 y E2 textual acaba al llegar a revisión. El detalle de TTFT, carga y paneles aparece en los recibos históricos.
[Cronología histórica y latencias admitidas](F53_E3_REFINEMENT_CLOSURE.md#tiempos-y-ranking-ct2l).

## Admisión F5.3 y refinamientos

El trabajador reconstruyó las doce cláusulas y cotejó la huella de cobertura y de las filas con el sello. La extracción común contiene ocho entidades, cinco relaciones, una negación relacional y dos registros de ambigüedad. Las ocho filas autocontenidas conservan el testigo de cinco filas y las dos relaciones y la ambigüedad adicionales. El resultado mantuvo citas Unicode, participantes, predicados e incertidumbre.

| Evidencia | Resultado admitido |
|---|---|
| Zona peatonal rodeada de edificios | `unknown`, relación afirmada de entorno con ambos participantes citados. |
| Acceso desde el espacio peatonal a varias calles | `unknown`, relación afirmada con el origen anclado en el mismo turno. |
| Edificio destacado y edificios contiguos | `next_to`, relación afirmada y sustentada por «contiguos». |
| Calles que desembocan en el espacio peatonal | `unknown`, vínculo afirmado con sus dos participantes. |
| «No forman un cruce convencional de cuatro calles» | Negación de la relación `unknown` entre las calles y el cruce. |
| Incertidumbre sobre los árboles | «No puedo confirmar si hay árboles ni decir de qué tipo son». La extracción conserva la duda literal. |
| «sus accesos» | `ambiguous_reference`. Las lecturas «Las calles» y «el espacio peatonal» generan la misma fila admitida. El recibo conserva ambas sin adjudicar el posesivo. |

La coincidencia de las dos proyecciones y la cobertura completa dejaron cero decisiones para Qwen. La extracción y la admisión se basaron en el testimonio. Luego el puerto ordinario de refinamiento recibió la reserva ya fijada.
[Filas, citas, participantes, decisiones y huellas](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/execution/result.json).

**OSM.** El adaptador registró cinco decisiones `unverifiable/semantic_review_required`, cero elegibles y cero selectores puntuables. El predicado desconocido, la vecindad fuera del puntaje y la relación negada quedaron trazados. La política exige contención elegible para aportar señal positiva. Se aplicó la rama `no_eligible_osm_claim`, con cero consultas de geometría OSM, ajuste cero en los 50 candidatos y puntuación geométrica nula. El recibo conserva coseno, normalización, puntuación combinada, evidencia y `rank_delta=0` por candidato. Los parámetros del puerto siguieron vigentes, con peso unitario de contención, β de 0,1 y cobertura mínima de 0,5.

**Política visual.** Se registraron cero afirmaciones admitidas, cero tareas y cero ejecuciones VLM. El fallback `no_admitted_visual_claim` conservó el resultado OSM completo, con ajuste visual cero en los 50 candidatos. Las dos etapas produjeron neutralidad válida después de admitir F5.3.
[Puntuaciones y orden por etapa](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/consolidated-report.json).

## Ranking final y cartografía

| Posición final | Celda canónica abreviada | Similitud coseno |
|---:|---|---:|
| 1 | Centro R0005_C0016 | 0,263062 |
| 2 | Centro R0004_C0015 | 0,257428 |
| 3 | Centro R0004_C0016 | 0,251432 |
| 4 | Centro R0005_C0001 | 0,251263 |
| 5 | Centro R0001_C0027 | 0,250487 |
| 6 | Centro R0002_C0022 | 0,247545 |
| 7 | Centro R0017_C0012 | 0,247446 |
| 8 | Centro R0025_C0029 | 0,247094 |
| 9 | Retiro R0018_C0004 | 0,244552 |
| 10 | Centro R0007_C0023 | 0,242908 |

El agrupamiento vigente publicó cero grupos. El subconjunto contiguo de E3 no alcanza el mínimo de cinco candidatos. La política comprueba adyacencia sin diagonales y hueco máximo de 100 m. La lista conserva diez resultados y el orden exacto de CT2L. Las cifras de la tabla son similitudes de coseno. Se validó que cada centro candidato cae dentro de su polígono canónico. [Diez celdas finales en GeoJSON](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/final-cells.geojson).

La API final coincidió con el snapshot persistido. El SSE conectado en vivo y el replay con `Last-Event-ID` devolvieron los eventos 96–99 en el mismo orden y con el mismo contenido. Chromium comprobó el frontend real a 1440 × 900 y 390 × 844. Validó diez IDs, posiciones, puntuaciones renderizadas, diez celdas MapLibre sobre teselas vectoriales locales, ausencia de grupos y selección sincronizada entre mapa y lista. El navegador usó una imagen local con red externa deshabilitada.
[API final](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/final-api.json) ·
[SSE en vivo](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/live-sse.txt) ·
[Replay SSE](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/replay-sse.txt) ·
[Chromium](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/chromium.json) ·
[Escritorio](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/desktop.png) ·
[Móvil](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/mobile.png).

## Latencia y liberación

| Medición de esta continuación | Resultado |
|---|---:|
| Extracción determinista total | 3,120 ms |
| Reconocedor dentro de la extracción | 2,269 ms |
| Control de cobertura dentro de la extracción | 0,008 ms |
| Construcción del catálogo del selector | 0 ms |
| Validación y admisión común | 6,710 ms |
| Verificador OSM neutro | 0,090 ms |
| Geometría y puntuación OSM | 1,299 ms |
| Aplicación de la política visual | 5,391 ms |
| Agrupamiento espacial | 1,201 ms |
| Publicación persistente del resultado | 228,105 ms |
| Preflight DQ56 | 8,331 s |
| Ejecución aislada, incluido arranque y sondeo | 1,212 s |
| Postflight y liberación | 8,182 s |
| Pared de continuación hasta verificar API y SSE | 20,121 s |
| Validación adicional en Chromium | 4,360 s |
| Pared total hasta cierre de los servicios privados | 24,643 s |

La tabla combina tiempos de subfunciones y tiempos envolventes. Las duraciones de cómputo y sus respectivas paredes tienen orígenes distintos.

| Intento F5.3 archivado | Dispositivo efectivo | Generación | Pared API hasta el terminal | Resultado |
|---|---|---:|---:|---|
| Histórico restringido | CPU BF16 | 319,499 s | 374,993 s | `STOPPED_MEMORY` |
| V4 | CPU BF16 | 351,926 s | 407,984 s | `INVALID_F53_EVIDENCE` |
| V5 | GB10 CUDA BF16/SDPA | 100,917 s | 144,099 s | Presupuesto agotado |
| V6 | GB10 CUDA BF16/SDPA | 17,873 s | 58,213 s | `unknown_reference` |
| V7 | GB10 CUDA BF16/SDPA | 9,292 s | 50,622 s | `unresolved_negation` |
| Filas autocontenidas | GB10 CUDA BF16/SDPA | 11,854 s | 52,966 s | `conflicting_entity_anchor` |
| Condicionado v2 | CPU determinista | 0 s | 20,121 s hasta cotejar API y SSE | Admisión completa y refinamiento neutro válido |

Las arquitecturas, contratos y terminales difieren entre filas. La medición determinista cubre un solo caso sin señal OSM elegible. Las estimaciones de campaña siguen en 64,29 h sin reutilización y 24,90 h con reutilización ideal.
[Intentos CPU/CUDA anteriores](F53_E3_REFINEMENT_CLOSURE.md#rendimiento-y-liberación).

La preparación de la API detectó Pillow ausente antes del preflight y del consumo de la autorización. Se conservó ese diagnóstico y se usó Pillow del entorno independiente ya instalado. El worker CPU se ejecutó una vez bajo DQ56 y StageLease. MemoryGuard registró tres observaciones `OK`. Systemd registró 1,679 s de CPU, un pico de memoria del cgroup de 6,7 MiB y cero swap en ese cgroup. El postflight acreditó salida 0, cgroup retirado, cero procesos CUDA y permiso liberado. Se cerraron el navegador y la API privada y se retiró su socket. El servicio de 8080 respondió HTTP 200 antes y después.

Tras el cierre se cotejaron 616 archivos históricos, 39 activos del intento anterior, las cuatro listas completas, las preguntas y respuestas, la reserva, los nueve JPEG y los terminales archivados contra sus huellas. El expediente privado añadió dos etapas de refinamiento y preservó los registros previos.
[Monitor y postflight](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/execution/decision.json) ·
[Systemd](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/systemd-worker-close.txt) ·
[StageLease](../.runtime/stagelease/43fbe0c0695a20bdac0c83fc0675109b27055f7de78d32d81fb8a47d3ae7e560.release.json) ·
[Recibo final](../.runtime/mvp-general-development/f53-e3-conditioned-closure-offline-20261201/operational/closure-receipt.json).

## Inventario y siguiente prioridad

La consulta de solo lectura al servicio ordinario confirmó perfiles CPU de Qwen textual, DQ-Pilot y VLM, con recuperación CUDA FP32. Los perfiles GB10 de desarrollo conservan sus propios recibos y alcances. El entorno anfitrión geoespacial sigue separado de los entornos de inferencia.

| Componente | Estado, dispositivo y calificación | Python y dependencia de `vllm-docker` | Latencia y trabajo pendiente |
|---|---|---|---|
| Qwen textual | E0–E3 históricos admitidos en GB10 BF16/SDPA. Perfil ATS disponible por configuración. El E3 archivado fijó explícitamente el intérprete independiente. Ordinario en CPU. | Venv DQ56 ARM64 con Torch 2.11 +cu130 y Transformers 5.9. Comprobar la procedencia en todos los puntos de entrada ordinarios y factoriales y retirar el soporte histórico que aún se importe desde `vllm-docker`. | E3 acreditó 7,742 s de generación y 39,969 s de pared. Faltan robustez de actualizaciones y activación ordinaria calificada. |
| CrossText2Loc | Recuperación exhaustiva acreditada y ordinaria en GB10 CUDA FP32 `direct_mmap_text`, con 1.671 puntuaciones por etapa de este expediente. | Imagen fijada para las operaciones acreditadas. Lock propio de NumPy 1.26.4, Torch/TorchVision cu130 y rueda CLIP ya preparados. Falta materializar el entorno propio y cotejar el lanzador y sus importaciones fuera de `vllm-docker`. | E3 acreditó 4,716 s de carga, 0,0066 s de cosenos y 25,735 s de pared. Falta equivalencia binaria y de las 1.671 puntuaciones en el puerto independiente y su paridad factorial. |
| DQ-Pilot | Q1–Q3 históricos admitidos en GB10 BF16/SDPA con encoder secuencial. El paquete del Q3 admitido fijó el runtime independiente. Perfil ordinario CPU. | Venv DQ56 ARM64 acreditado para el paquete Q3. DQ56 histórico usó paquetes de `vllm-docker`. Falta comprobar todos los arranques ordinarios y factoriales y retirar esa ruta del servicio. | Q3 admitido en 16,407 s de generación y 55,543 s de pared. Pendientes robustez de novedad y anclaje, mejoras de carga y activación ordinaria. |
| F5.3 híbrido condicionado | E3 funcional cerrado con determinismo CPU. Perfil Qwen3-8B GB10 BF16/SDPA `gb10_ats_static` calificado previamente en un control, con LMFE y tokenizer locales. | Ruta determinista actual en `.venv-geo`. Rama Qwen con venv DQ56 independiente sellado. Falta acreditar el menú real de selección híbrida bajo ese runtime. | Extracción determinista de E3 en 3,120 ms. Control GB10 aislado anterior de 25,08 s de generación. Pendientes robustez del control de cobertura, diez bloqueos justificados, generalización, gestión de fallos, integración ordinaria, equivalencia factorial y calibración. |
| Qwen3-VL-8B | Perfil conjunto GB10 BF16/SDPA `gb10_ats_joint` acreditado en desarrollo. En E3 se aplicó la política visual en CPU con cero inferencias. Servicio ordinario CPU de una vista. | Venv DQ56 es candidato para el perfil conjunto. Falta calificar el intérprete independiente con procesador, gate y claims reales y cerrar cualquier dependencia de `vllm-docker` en la factoría ordinaria. | H33 acreditó 100,500 s de pared para cuatro vistas y 16 veredictos en GB10. Pendientes robustez, latencia representativa, equivalencia y activación ordinaria. |

La siguiente prioridad es materializar y verificar el entorno propio de CrossText2Loc a partir del lock y la rueda CLIP ya preparados, y auditar los imports efectivos del host, Qwen textual, DQ-Pilot y VLM. El paso de verificación CUDA se preparará de forma aislada y con autorización singular si requiere inferencia. El cotejo comparará los 1.671 cosenos, Top-50 y tiempos por fase con una referencia archivada. El cierre de E3 acredita el recorrido funcional. B-11 sigue abierto para la calificación científica, el observador aislado y la equivalencia del frontend con el ejecutor factorial.
[Entornos, locks y recibos](TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo) ·
[ROADMAP](TFG_COMPLETION_ROADMAP.md#plan-vigente-de-cierre--30-de-noviembre-de-2026).
