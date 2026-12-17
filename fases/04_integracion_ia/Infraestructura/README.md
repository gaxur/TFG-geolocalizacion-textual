# Infraestructura de ejecución

## 1. Objetivo

Ejecutar cada etapa con recursos acotados y conservar el servicio Atlas durante las consultas.

## 2. Funcionalidad

Programar la carga, comprobar la autorización de operación, vigilar el trabajo, descargar y conciliar la liberación.

## 3. Modelo, versión y procedencia

Perfil GB10 de desarrollo del 13 de diciembre. La versión de cada modelo y el contenedor figuran en el inventario del perfil.

## 4. Características técnicas

StageLease exclusivo, MemoryGuard, PSI, DQ56, cgroups, watchdog, preflight y postflight.

## 5. Arquitectura

Para la acreditación, seguir las [ventanas de GPU](../../../docs/ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#ventanas-de-gpu-en-desarrollo), la [intervención agrupada de PGX](../Observador/README.md#intervención-agrupada-de-pgx) y el [contrato condicional del emisor](../../../docs/PGX_ACTIVACION_OPERATIVA.md#emisión-condicional-con-revisión-independiente). Se conserva la configuración de los cuatro servicios hasta recalificar cada cambio.

**Qué pertenece al TFG.** El proyecto define Atlas, los contratos de trayectoria, la reserva por sesión, el publicador, el registro, la revisión, el observador y las cinco unidades `atlas-tfg-*`. Systemd, permisos del sistema de archivos, identidades, grupos, cgroups, espacios de nombres, GPU y autorización de sudo se comprueban en el host. La instalación local aplica estas condiciones a Atlas. No consta que el contrato de Atlas sea una norma general para otros trabajos de PGX. La pertenencia a los grupos sudo y Docker no acredita la función de emisor.

La [designación local de la primera reserva](../../../docs/ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#designación-local-y-reserva-acotada-del-13-de-diciembre) vincula el [emisor efímero](emisor_atlas.py) a una única operación. El instalador crea una aceptación sin operaciones. La identidad administrativa se acredita en el host, se acota por delegación de root y se separa del proceso de emisión mediante systemd. El administrador completó la activación en PGX el 13 de diciembre. El runner comprobó una única reserva pendiente para Qwen E0. La huella de un fichero por sí sola no acredita su origen.

**Perfil exterior en PGX.** El [compositor](perfil_exterior_pgx.py) reúne las fuentes de desarrollo y el [actualizador](actualizar_exterior_pgx.py) comprueba la entrega base. La [activación de las 10:54 CET](../../../docs/PGX_ACTIVACION_OPERATIVA.md#fuentes-posteriores-a-la-instalación) afecta únicamente a supervisor y observador. Desde las 13:17 CET el supervisor usa `89d81a5f…`. El [orquestador de Centro](sesion_exterior_pgx.py) prepara los roles, vincula permiso, ventana compartida y catálogo y comprueba la retirada de una reserva sin ejecución. El [emisor](../../../scripts/pgx_session_supply.py) coteja cada derivación con la solicitud y el cierre anterior. Ver [estado de las reservas, incidencias y recuperación](../../../docs/PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro).

**Suplemento regional.** La [sesión exterior](sesion_exterior_pgx.py) comprueba una lista de once archivos cuando se solicita la rama literal con OSM. Deriva la raíz de la galería a partir de las 29 correspondencias exactas y rechaza otro origen. El directorio privado de la sesión aísla las copias con modo 0640 y grupo del ejecutor. Solo el preparador del borrador, el emisor y el ejecutor reciben las once rutas de solo lectura. El operador de los modelos y los servicios generales conservan sus montajes. El [procedimiento](../../../docs/PGX_ACTIVACION_OPERATIVA.md#traspaso-al-primer-refinador) distingue el montaje solicitado de la comprobación bajo cada identidad real.

**Lote visual y reanudación.** El [compositor de vistas](sesion_exterior_pgx.py) reutiliza el entorno independiente de Qwen y sustituye los archivos del modelo por los propios de Qwen3-VL. Vincula únicamente las fuentes de la revisión proyectada. La selección de metadatos de los procesos preparatorios excluye los pesos. El [procedimiento](../../../docs/PGX_ACTIVACION_OPERATIVA.md#preparación-del-lote-visual-y-reapertura) separa las responsabilidades del planificador, del emisor y del proceso de inferencia.

Entre E0 o E3 y un lote visual, el supervisor exige la huella del permiso del lote. La sesión de desarrollo cambia únicamente su perfil con StageLease libre, coteja el fichero montado bajo el PID efectivo y conserva el lanzador. La [comprobación local](../../../docs/EXPERIMENTS.md#permiso-del-lote-visual-tras-la-entrega-textual) cubre el retroceso si sigue montado el perfil textual.

**Emisión acotada en desarrollo.** [SessionIssuer](../../../src/tfg_phase0/pgx_operational_registry.py) recorre en orden el [libro de la sesión](../../../src/tfg_phase0/pgx_derived_ledger.py). El emisor fija el permiso compuesto y su autoridad por un canal de confianza. Cada paso verifica el UUID, el manifiesto, los terminales anteriores y el tiempo para completar la etapa. Una reserva pendiente conserva su identidad al volver a publicar. Un veto interrumpe la derivación. La revocación impide nuevas admisiones y permite consultar, cancelar y conciliar lo ya iniciado.

El [publicador](../../../scripts/pgx_publish_reserved_operation.py) conserva el modo puntual. La opción de desarrollo `--derive-sha256` compara con el sello canónico independiente de un lote de custodia. El contrato `atlas-custodian-reservation/v1` contiene `issuer_sha256`, `config` y `material` además de `contract`. No genera el permiso superior, autorizaciones nativas ni catálogos de montaje. La huella comprueba integridad y requiere un origen autenticado. El runner no debe preparar el lote, elegir su huella ni acceder al libro. El parámetro no está instalado en V04. Falta integrar los proveedores de material y de terminales verificados, conciliar permisos entre sesiones y acreditar el servicio por ventana con el emisor legítimo. [Primera entrega](../../../docs/ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md).


El muestreador pasivo propone el momento. La ventana nativa, el supervisor y el emisor conservan decisiones independientes.

## 6. Fundamentos

En memoria unificada el espacio disponible puede requerir recuperar páginas. Importan la memoria libre y la presión durante todo el intervalo.

## 7. Algoritmos y fórmulas

Muestrear cada 2 s. Exigir 60–63 s continuos, huecos de hasta 3 s, al menos 4 GiB libres y estabilidad en PSI, reclamación, paginación, swap y OOM.

## 8. Implementación del TFG

Para reconstruir el [paquete del supervisor con v14](../../../docs/PGX_ACTIVACION_OPERATIVA.md#paquete-de-contraste-de-v14), pasar los dos ficheros históricos a `--perfil-v14` en [preparar_supervisor_operativo.py](preparar_supervisor_operativo.py). Guardar el manifiesto que produce y usar `check` en [instalar_supervisor_operativo.py](instalar_supervisor_operativo.py) para verificar sin instalar. No intercambiar revisores o validadores entre perfiles.

La ventana nativa contrasta también dispersión, MemAvailable, PSI avg10, reloj, lease, procesos, GPU y cgroups. [development_dq_headroom.py](../../../scripts/development_dq_headroom.py) · [dialogue_passive_window.py](../../../backend/atlas_api/dialogue_passive_window.py) · [development_round_trial.py](../../../src/tfg_phase0/development_round_trial.py).

El [perfil exterior de desarrollo](perfil_exterior_pgx.py) incluye el control de calidad de las vistas y solo permite el despacho del lote por el supervisor. En el [traspaso](../../../docs/PGX_ACTIVACION_OPERATIVA.md#traspaso-al-primer-refinador), custodia reconstruye la geometría literal del [verificador OSM](../Refinamiento/Verificador_OSM/README.md). La entrega conserva por separado los costes de CPU y las llamadas a modelos. El lote requiere una nueva autorización, incluso al reabrir una sesión que ya terminó la parte textual y aún no tenía permiso visual.

## 9. Entradas y salidas

Entran telemetría y límites. Salen motivos de veto o recibos de operación y descarga. Una lectura favorable carece de autoridad de emisión.

## 10. Integración

Atlas mantiene el puerto 8080. Cada etapa necesita trazabilidad del preflight al postflight y liberación antes del siguiente hijo.

## 11. Configuración

Secuencia por ronda, sin solapes. La propuesta C3 E1 reserva drenaje y separa la revisión de la pregunta.

## 12. Dependencias

Linux con cgroup v2, supervisor, observador, inventario de contenedores, Docker y manifiestos de montaje de la operación.

## 13. Dispositivo y justificación

CPU para los controles. GB10 queda reservada al componente autorizado. Programar copias y compactaciones fuera de inferencia.

## 14. Optimizaciones

Estabilizar primero el host permitió recuperar disponibilidad de DQ. La composición sigue como propuesta con presupuesto y reversión.

## 15. Problemas encontrados

El monitor de CT2L conservó muestras de `memory.current` y el grupo desapareció al liberar. Quedó sin registrar el máximo del núcleo.

## 16. Soluciones

Requerir `memory.peak` tras la salida del proceso y antes de retirar el grupo, unido a dispositivo, inodo y operación. Contrastar la traza de ambos intervalos con dos relojes.

## 17. Experimentos

El control ordinario C3 E1 y los cuatro puntos de corte simulados sirven para comprobar el comparador sin emisión.

## 18. Resultados positivos y negativos

El [despliegue de desarrollo del 16 de diciembre](../../../docs/PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx) superó el arranque en las tres identidades de servicio y la prueba de canales bajo UID 994 tras dos reversiones. El emisor y el productor pasaron la comprobación de configuración. Las primeras reservas Qwen E0 demostraron la vinculación de permiso y ventana y la publicación nativa. La primera detención se produjo por crear los destinos antes del preflight. La segunda conservó rutas de otra revisión. La tercera llevó la vista corregida hasta la comprobación de aislamiento. Queda el recorrido efectivo del bloque.

Ambos intervalos ordinarios muestran estabilidad. El pico sigue sin acreditar y la composición carece de medición física.

En el [primer despacho protegido de Qwen](../../../docs/EXPERIMENTS.md#qwen-e0-con-generación-y-veto-de-cierre) se acreditaron lanzamiento y liberación. El resultado quedó vetado. La [ventana administrativa](sesion_exterior_pgx.py) distingue una reserva sin ejecutar de un terminal negativo, comprueba los montajes efectivos y conserva los recibos de cuota por sesión.

En la sesión siguiente se [admitió Qwen y se vetó CT2L](../../../docs/EXPERIMENTS.md#recuperación-de-e0-tras-el-cierre-de-qwen). La corrección de cierre y el [candidato de traspaso](../../../docs/PGX_ACTIVACION_OPERATIVA.md#traspaso-al-primer-refinador) tienen autorizaciones separadas. Este último solo se ha compuesto y ensayado fuera de los servicios.

## 19. Limitaciones

El permiso ordinario no habilita composición ni residencia. Se necesitan supervisión calificada y autorización específica para el ensayo.

## 20. Ejecución y reproducción

Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho.

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Backend/tests/test_dialogue_passive_window.py fases/04_integracion_ia/Infraestructura/tests/test_memory_guard_candidate.py fases/05_experimentos/Rendimiento/tests/test_development_round_trial.py
```

## 21. Evidencias

[Mediciones y límites](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md) · [Despliegue protegido](../../../docs/PGX_ACTIVACION_OPERATIVA.md) · Intervalos C3 E1 (evidencia local).

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Infraestructura/README.md`. La numeración corresponde al texto original.

- <a id="04-integracion-ia-perfil_comun_y_reproduccion"></a>Línea 19 · Perfil común y reproducción del recorrido de Madrid
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-cierre-explícito-del-lote-vlm-de-h26"></a>Línea 1046 · Cierre explícito del lote VLM de H26
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-cotejo-del-vlm-y-presupuesto-de-pared-del-perfil-secuencial"></a>Línea 928 · Cotejo del VLM y presupuesto de pared del perfil secuencial
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-dependencias-y-montajes-de-la-revisión-local"></a>Línea 797 · Dependencias y montajes de la revisión local
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-latencia-completa-de-la-v08-h37"></a>Línea 1116 · Latencia completa de la V08 H37
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-latencias-del-diagnóstico-de-q2-del-8-de-diciembre"></a>Línea 238 · Latencias del diagnóstico de Q2 del 8 de diciembre
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-pared-de-la-rama-q3-desde-el-e2-de-h36"></a>Línea 983 · Pared de la rama Q3 desde el E2 de H36
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-pared-del-sucesor-visual-desde-el-e3-de-h26"></a>Línea 1017 · Pared del sucesor visual desde el E3 de H26
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-readmisión-automática-en-desarrollo-supervisado"></a>Línea 307 · Readmisión automática en desarrollo supervisado
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-readmisión-de-un-terminal-liberado-en-h36"></a>Línea 266 · Readmisión de un terminal liberado en H36
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-v08-con-admisión-flexible-e-inferencia-visual-efectiva"></a>Línea 367 · V08 con admisión flexible e inferencia visual efectiva
- <a id="04-integracion-ia-perfil_comun_y_reproduccion-v08-de-h33-con-apoyo-cartográfico-y-visual"></a>Línea 517 · V08 de H33 con apoyo cartográfico y visual
