# Registro de experimentos

## Dependencias históricas de los trabajadores y plantillas

**17 de diciembre, 11:01 CET.** Se trasladaron 22 herramientas y trece configuraciones desde la revisión `5177ee6`. Tres rutas corresponden a integración y 32 a experimentos. Cada una de las 532 referencias halladas en los archivos operativos históricos tenía una copia propia de la dependencia con los mismos bytes. Las trece configuraciones conservan su contenido. Se actualizaron los consumidores de prueba, sin ejecutar lanzadores históricos ni aplicar sus permisos. El [inventario de fases](../fases/06_analisis_documentacion/Reproducibilidad/README.md#rutas-propias-antes-y-después) alcanza 1.024 traslados y 729 rutas generales, 728 en la copia pública.

Antes y después del traslado, los mismos 246 casos de CPU dieron 237 correctos, dos omitidos y siete fallos por intérpretes fijos y expedientes ausentes en la copia aislada. Tras usar el intérprete activo y distinguir la ausencia del archivo histórico de una entrada corrupta se obtuvieron **239 correctos, siete omitidos y 16 subpruebas correctas**. Se mantuvieron las comprobaciones de identidad para los expedientes instalados.

La [reproducción en CPU de v4](../fases/05_experimentos/Evaluacion_humana/scripts/replay_i20_scene_probe_cpu.py) fallaba por la dependencia de un directorio temporal local. Se cambió a un directorio privado administrado por la biblioteca estándar. En el repositorio de trabajo pasaron las cinco pruebas de los protocolos históricos y de la reproducción. Se recuperó un único resultado previo sin ejecutar el generador y se rechazó una alteración de la huella.

El [estimador de duración](LATENCIA_Y_RESIDENCIA_1312.md#mediciones-de-desarrollo-en-pgx) pasó 27 pruebas de CPU. Se separó el tiempo de consulta de los recibos del tiempo de los intercambios físicos.

## Configuración y pruebas de los pilotos de desarrollo

**17 de diciembre, 10:50 CET.** A partir de `3249763` se trasladaron 20 configuraciones, 24 herramientas y nueve archivos de prueba. De las 53 entradas, una corresponde a cartografía, dos a catálogo, 22 a integración y 28 a experimentos. El [inventario de las seis fases](../fases/06_analisis_documentacion/Reproducibilidad/README.md#configuraciones-y-herramientas-de-los-pilotos) contiene **989 traslados y 764 rutas generales**. La copia pública omite la configuración de una sesión personal. Ambas conservan 29 guías con 21 apartados cada una.

Se contrastaron los consumidores del repositorio, las unidades de Atlas y los nombres en el código operativo accesible. Se mantuvo la configuración del MVP presente en veinte referencias de ejecución. Los ajustes del servicio 8080 y de AppArmor conservan sus rutas. Se verificaron los bytes de las configuraciones trasladadas, el cálculo de las raíces en Python, la sintaxis de seis scripts de shell y los imports de las pruebas históricas. Los permisos archivados conservan su alcance original.

La selección de trece módulos de CPU dio el mismo conjunto de **155 pruebas correctas y seis omisiones** antes y después, en 29,57 y 31,12 s respectivamente. Una omisión corresponde al módulo de abstención cancelado, cuatro a los recursos históricos de H27 y una a una prueba que exige un StageLease externo autorizado. No se ejecutaron los lanzadores de modelos ni se aplicaron las autorizaciones de los pilotos.

## Traspaso de V03 y retirada sin lanzamiento visual

**17 de diciembre, 10:27–10:41 CET.** El permiso de texto de V03 cerró Qwen, CT2L y el traspaso de E0. La primera espera de estabilidad de Qwen se interrumpió por una lectura de memoria virtual, con 63,043 s hasta el veto. La siguiente permitió el arranque. La última muestra anterior al reinicio de CUDA tenía 91,634 ms de antigüedad y el reinicio duró 100,853 ms. La muestra posterior y la final fueron válidas. Las dos salidas se cotejaron con las liberaciones y se archivaron.

El [operador del lote](../scripts/pgx_review_producer.py) encontró el aviso de traspaso de texto en el buzón compartido antes de recibir su montaje. Rechazó el permiso distinto y terminó con código uno. La corrección limita la lectura de ese aviso a la trayectoria que lo emitió. El reemplazo del operador publicó una única vez el montaje. Se conservaron el emisor y el ejecutor iniciales, los dos permisos y el fallo.

A las 10:36:44 el emisor registró el lote. El supervisor rechazó el plan antes de su propia reserva. La inspección de la vista del proceso confirmó la ausencia de **diez metadatos** del modelo visual. Tras vencer el margen de lanzamiento, a las 10:41:05 se revocó la autorización por el emisor. El acta y la marca del registro coinciden. No hubo intención nativa, propietario de StageLease, inferencia visual ni terminal del lote. El cierre de E0 queda conservado como evidencia parcial. No se contabiliza un Top-10 de esta sesión.

La modificación del [montaje](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) aporta esos diez archivos en lectura solo durante la fase visual. Se confrontaron los 194 archivos del plan con la vista prevista del supervisor y la del trabajador, sin diferencias de contenido. Los cuatro fragmentos de pesos pertenecen al trabajador. El perfil `b8f06f961768c61a44f530797ba978fd0d9e873f9a1f58fadae4bc2731755eb0` conserva el código del perfil anterior salvo el operador y su manifiesto. V06 se abrió a las 10:41 CET con identidad y permiso propios.

Se probaron la espera de montaje en E0 y E3 aun con el aviso textual anterior, el veto por revocación y la restauración de los montajes ante fallo. La selección de trayectoria, suministro y ventana dio **170 correctas** en 13,73 s en el candidato aislado. Las diez pruebas de geometría omitidas en esa copia pasaron con los XML locales en 53,89 s y sin inferencia.

## Cierre de V02 y entorno del planificador visual

**17 de diciembre, 10:20–10:25 CET.** Con el perfil `344bc1c8`, V02 completó Qwen, CT2L, verificación literal OSM y Top-10 en **157,649241 s**, incluidos los dos cierres nativos. Se comprobó el terminal de geometría, sin llamadas a modelos de extracción. Los tres actores terminaron con código cero. Los 3,27 s de diferencia respecto a V01 incluyen la variación de esperas y ejecuciones independientes.

El siguiente borrador de V03 se detuvo en la validación del decodificador, antes de emitir un permiso o reservar recursos. El intérprete comprobó el índice y el sello, pero faltaba el árbol de paquetes en la vista del planificador. Se conservaron los 137 asientos y archivos de control de operaciones. Se comprobaron StageLease libre, cinco servicios activos, ningún montaje temporal de sesión y las cuatro rutas HTTP de 8080.

Se verificaron los **168 nombres y 158 contenidos distintos** declarados por los seis paquetes del decodificador sellado, incluidos once marcadores vacíos. Los originales ocupan 6.750.959 bytes. El [controlador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) proyecta los nombres por separado en lectura, reutiliza el contenido de igual huella y coteja los originales con el sello. Se mantienen los diez metadatos visuales y las cuatro entradas de entorno. Los pesos siguen fuera de la vista del planificador. La reconstrucción en una carpeta temporal pasó `installed_assets` y `verified_visual_assets` con las 182 entradas, sin inferencia. Las pruebas de suministro dieron 86 correctas y diez omitidas por cartografía local.

## Retirada de V01 sin arranque y cierre del control de texto

**17 de diciembre, 10:17–10:20 CET.** El emisor agotó su ventana de planificación de 600 s en la reserva de las 10:04. El acta de retirada y la marca del emisor coinciden con la operación, el permiso y los [dos vetos de estabilidad](#dos-vetos-de-estabilidad-antes-de-iniciar-qwen-en-v01). Se comprobaron los tres procesos detenidos y la restitución de los canales. No se fabricó ningún terminal para la reserva consumida. Se conservaron los dos recibos en el paquete original.

El sucesor de desarrollo `344bc1c8d4fd3460c21538d8e22706c8b80ca0b93a9e1ec8d65c477286456a5b` cambió el adaptador de PGX y el manifiesto. El control V01 tuvo otra identidad y otro permiso. Completó Qwen, CT2L y traspaso, con tres cierres, Top-10 procedente de la reserva de 50, dos liberaciones y cero llamadas al observador en **154,376477 s**. La ventana inicial de Qwen fue válida tras 35,4 s. El tercer intento de observación se ha ejercitado en las pruebas, sin necesitarlo en esta ejecución. V02 se abrió a continuación sin nueva autenticación.

## Regresión de las pruebas históricas en las fases 3 a 5

**17 de diciembre, 10:20 CET.** A partir de `09685e2` se trasladaron 43 pruebas, dos a catálogo, 27 a integración y 14 a experimentos. Se incluyeron las 19 que dependían de la recuperación de una revisión anterior. Se revisaron las referencias desde el resto de las pruebas, las guías, la selección de CPU y los programas que copian fuentes a otra entrega. El [inventario](../fases/06_analisis_documentacion/Reproducibilidad/README.md#pruebas-trasladadas-por-componente) conserva la correspondencia y el corte de recuperación.

Con Python 3.12.3, el bloqueo de CPU, sin pesos y con CUDA invisible, 62 archivos dieron los mismos 1.671 identificadores antes y después del traslado. La ejecución inicial del respaldo tenía cinco fallos y 26 errores. Tras mover los archivos se hicieron visibles siete fallos más de importación dependientes del orden. Se corrigieron los imports de las pruebas factoriales y del preparador de Qwen, se retiraron cinco referencias a otro repositorio y se aisló el bloqueo de DQ38 en su carpeta de prueba. El doble de Qwen CPU ya utiliza el nombre vigente de verificación del checkpoint.

El [canal SSE de FreeText](../backend/atlas_api/routes/freetext.py) vuelve a proyectar el progreso de DQ residente en CPU en las consultas locales de seguimiento. Exige coincidencia de sesión, operación y etapa. Sin coincidencia mantiene el mensaje de conexión y conserva la sesión. Se verificaron los dos rechazos y la proyección válida.

El grupo final dio **1.640 pruebas y 144 subpruebas correctas, 31 omisiones y cero fallos** en 30,02 s. Hubo 18 omisiones por telemetría DQ36, una por el paquete previo a DQ37 y una por falta de PyTorch en la instalación mínima, además de las once por recursos locales de CLIP, H27, H30 y DQ58. Si se configura una ruta de telemetría o de paquete errónea se mantiene el fallo. Este grupo comparte casos con la regresión del respaldo.

## Contraste privado de las tres respuestas de Terra Low

**17 de diciembre, 10:03 CET.** Al activar el bloque de desarrollo se cotejaron los 28 asientos de [V05](#primera-v05-protegida-completa-con-terra-low) y las 21 liberaciones físicas con sus terminales, postflight, operaciones y reservas. Se archivaron los originales en el propio expediente. El verificador en UID 995, con red privada, sin dispositivos de cómputo ni acceso al perfil de autenticación, cotejó los tres intercambios con el compromiso del emisor. Se verificaron tres coincidencias y tres concesiones. Las tres respuestas fueron abstenciones completas. No se llamó al modelo durante el cotejo.

| Contabilidad de Terra Low | Entrada en tokens | Salida en tokens | Generación en segundos |
|---|---:|---:|---:|
| Q1 original | 12.059 | 22 | 6,053887 |
| Q2 y Q3 nuevas en V05 | 24.220 | 41 | 11,278776 |
| Total físico de las tres generaciones | 36.279 | 63 | 17,332663 |

El archivo de consumo recoge cinco entregas, con dos recuperaciones de la misma Q1 sin apuntes de consumo adicionales. El saldo del primer intercambio original era del 71 % y el registrado tras Q3 del 66 %. En la sesión completa del día 17 se observó 67 % antes y 66 % después. La cuota es compartida y los tokens del observador se miden por generación. El contraste deshabilita la certificación automática de B-11. Faltan el [dictamen independiente de custodia](FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente), la comprobación histórica de permisos y aislamiento y el contraste del refinamiento cuando proceda.

## Dos vetos de estabilidad antes de iniciar Qwen en V01

**17 de diciembre, 10:04–10:06 CET.** El perfil `1b763bbffb5a42c8a8cd389a6bfc689ca498cae36e6473a2ffe0da1f1ff1e41f` emitió una reserva de E0. Tras 35,448 s de espera y 10,778 s de preflight, una muestra de PSI completo invalidó la continuidad. La siguiente espera agotó 63,093 s sin obtener una ventana válida. No se observó intención nativa, adquisición de StageLease, lanzamiento, salida, terminal ni consumo del observador. El diagnóstico genérico del ejecutor fue `PGX_REQUEST_OR_STATE_REJECTED`. Distinguir la presión registrada en preflight de la pérdida de telemetría durante el cierre CUDA de la noche.

El [adaptador común](../scripts/pgx_native_qwen.py) permite una tercera observación de estabilidad antes de la adquisición y distingue `PGX_STABILITY_VETO` de otros errores. Se conservan las muestras, los umbrales, el permiso y su caducidad, la cancelación y el límite de un lanzamiento. El control de sesión y ventana pasiva dio 124 pruebas correctas y diez omitidas por falta del mapa en la copia aislada. El [control de pruebas](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py) incluye recuperación en la tercera observación, agotamiento, adquisición ya realizada, cancelación y una excepción distinta. Se verificó la carga de las 309 rutas del perfil y la construcción de los siete montajes sin despachar modelos.

## Regresión del respaldo y contraste de la solicitud cartográfica

**17 de diciembre, 09:55–10:03 CET.** Se extrajo `09685e2` con Git en una ruta temporal corta, sin los ficheros de entorno ni la memoria. Con Python 3.12.3, máscara 0077 y CUDA invisible, la [instalación sin red](../fases/06_analisis_documentacion/Reproducibilidad/README.md#instalación-y-regresión-dirigida) resolvió 44 paquetes de la caché. `uv pip check` confirmó compatibilidad. La selección de CPU dio **3.470 pruebas y 280 subpruebas correctas, 43 omisiones** por activos e historiales ausentes en 79,53 s. No se descargaron pesos.

En el [frontend](../fases/04_integracion_ia/Frontend/README.md) se instalaron 41 paquetes con Node 24.15 y npm 11.12.1 desde caché y sin scripts de instalación. Pasaron 75 pruebas. En la copia sin activos se omitió el PMTiles. Otra copia con el mapa local de Madrid y su procedencia pasó ambas pruebas del servidor, incluida la omitida, con verificación de huella y HTTP 206. Son 76 casos distintos. Vite compiló en 2,05 s con aviso de tamaño. Chromium 159.0.8154.6 comprobó Top-10 en dos galerías, mapa F1, escritorio, móvil, error y cancelación con API de prueba y cero peticiones externas. En 8080 se comprobaron por separado cuatro rutas HTTP y los dos recursos servidos, sin lanzar una consulta.

El [contraste de la solicitud cartográfica y del inventario de integración](../fases/06_analisis_documentacion/Reproducibilidad/README.md#revisión-del-respaldo-frente-a-la-solicitud-histórica) distingue los dos conjuntos. Se revisó el origen de las coincidencias de los patrones de claves y parámetros de URL en los objetos nuevos. Se identificaron entradas de rechazo de credenciales de prueba y el nombre de un contrato de desarrollo. La entrega requiere repetir el control en la selección definitiva.

## Primera V05 protegida completa con Terra Low

**17 de diciembre, 09:23:57–09:53:48 CET.** Se cerró una trayectoria de desarrollo sobre una escena exterior. Perfil `c1628afbf5baba912a208cc609b59e1b104602a654a7d808e8fba9a1b5a34bd4`. Los tres procesos terminaron con código cero y 28 asientos cerrados. No quedó ninguna reserva. El emisor comprobó que el Top-10 reproduce en orden los diez primeros de la reserva de 50 de E3. Se conservaron los originales en el expediente protegido, sin exportar textos, imágenes, posiciones, candidatos ni recibos individuales.

| Tramo | Resultado físico | Contabilidad del observador |
|---|---|---|
| E0 → Q1 | Tres intentos de DQ, dos revisiones y una pregunta admitida | Se recuperó la abstención original en 0,011550 s. Generación inicial de 6,053887 s, ya contabilizada |
| E1 → Q2 | Tres intentos de DQ, una revisión y una pregunta admitida | Generación de 5,685329 s. Intercambio de 11,623048 s |
| E2 → Q3 | Tres intentos de DQ, una revisión y una pregunta admitida | Generación de 5,593447 s. Intercambio de 10,847918 s |
| E3 y traspaso | Cuarta pareja Qwen y CT2L, parada `MAX_ROUNDS`, entrega verificada | Tres respuestas en esta sesión. El archivo acumuló tres generaciones, dos recuperaciones y cinco entregas |

El intervalo desde el permiso hasta la última lectura de progreso fue 1.786,693 s. Hasta el sello de cierre transcurrieron 1.791,395 s. La cuota primaria de la cuenta pasó del 67 % al 66 %. El agente de desarrollo también usa la cuenta. El redondeo del saldo impide asignar ese punto porcentual al experimento. El compromiso del emisor queda en custodia para el [contraste de B-11](FACTORIAL_SIMULATED_OBSERVER.md#compromiso-para-la-revisión-privada).

Los cuatro cierres de Qwen y los nueve de DQ acreditaron 13 reinicios CUDA con retorno cero. Ninguno se solapó con los sondeos. En todas las operaciones se verificó la operación del recibo, la huella del monitor, una muestra previa reciente, la primera posterior y la final en estado `OK`, sin avisos durante la inferencia. Las muestras previas tenían entre 2,668 y 45,379 ms. Los reinicios duraron entre 100,237 y 107,515 ms. La [espera por PSI antes de DQ](#relevo-con-inventario-de-qwen-verificado) se registró por separado. Estas mediciones no garantizan la duración de reinicios futuros.

La entrega no mide precisión geográfica ni resuelve la independencia de la cohorte. Se comprobó StageLease libre, cinco servicios activos, retirada de ambos ajustes de sesión y cuatro respuestas HTTP 200 del frontend con el índice intacto.

## Aislamiento de las pruebas de desarrollo visual

**17 de diciembre, 09:51 CET.** Se trasladaron doce módulos y se ajustaron 51 consumidores tras cotejar los usos vigentes, los montajes de Atlas y los nombres fijados en los experimentos. Dos módulos de selección y revisión de imágenes pasan a Mapillary. Los otros diez corresponden a evaluación humana, VLM, DialogueVPR y métricas. El [inventario de fases](../fases/06_analisis_documentacion/Reproducibilidad/README.md#rutas-propias-antes-y-después) conserva 893 traslados y 860 entradas en las seis carpetas generales. Se verificaron 29 guías de 21 apartados. La copia pública excluye una configuración de sesión.

La [prueba de v9a](../fases/05_experimentos/DialogueVPR/tests/test_dq_dev637_v9a.py) carga sus entradas históricas solo al pedirlas. En una copia aislada se ejecutaron dos selecciones de CPU con 47 y 12 comprobaciones correctas, 4 y 25 omitidas por falta de artefactos, y seis casos históricos fuera de selección. Para leer el ejecutor archivado se usaron los objetos originales de Git. Se conservaron las aserciones de aislamiento y se comprobó también la importación dinámica del selector.

La batería de supervisión, sesión, observación y recuperación sobre `28b0023` dio 339 correctas. Las diez pruebas de geometría omitidas en esa copia pasaron después con los activos locales de Madrid. Se utilizó un entorno de CPU, máscara 0077 y directorio temporal corto para sockets Unix. Se corrigió el doble de prueba del adaptador para comprobar también el trabajo entregado al formatear el resultado. No se generaron casos oficiales.

## Relevo con inventario de Qwen verificado

**17 de diciembre, desde las 09:18 CET.** PGX, desarrollo exterior, cuenta incluida de GPT-6.1 Terra Low. Se cotejaron 14 cierres y 11 liberaciones de la noche y se archivaron las diez salidas. Se comprobó la generación previa de Q1, su entrega de caché y el 67 % de cuota primaria restante. El primer permiso se retiró sin emisión, reserva ni consulta al observador por divergencia de los activos declarados. La lectura tras la retirada volvió a dar 67 %.

Se reconstruyeron los 51 archivos textuales. Solo cambió `pgx_cuda_context_close.py`. El resumen del inventario montado pasó a `7c50ee78260ea0a8b7aa421dc04dc66ce1eae9903542795415f2de70473fc15f`. Se cotejaron el código y los destinos reales de los montajes y se probó la carga aislada. El titular autorizó otro permiso a las 09:23 con el mismo límite de tiempo y llamadas. El perfil `c1628afbf5baba912a208cc609b59e1b104602a654a7d808e8fba9a1b5a34bd4` sincroniza el cierre de Qwen y DQ con el monitor.

En Qwen E0 y E1 el reinicio CUDA duró 100,815 y 105,702 ms. La muestra más reciente tenía 9,306 y 8,387 ms al comenzar. Se cotejaron la huella y la operación del monitor contra el cierre, los tiempos del recibo, las muestras posteriores y la liberación. CT2L usó CPU, cuatro hilos y precisión simple. El revisor local usó CPU. En el primer intento de Q2, una discontinuidad de PSI completo impidió iniciar tras 63,079 s. La siguiente comprobación obtuvo una ventana limpia tras 26,283 s. Se conservó una única ejecución de ese intento.

## Recuperación del segundo turno sin sesión privada

**17 de diciembre, 02:06 CET.** Se trasladaron nueve módulos desde `src` y el supervisor V2 de CT2L desde `research`. Siete destinos corresponden a integración, dos a experimentos y uno a cartografía. 552 referencias históricas (evidencia local) conservan una copia propia. La política candidata de memoria se usa para reproducir registros sin conexión. El traslado mantiene los controles de recursos activos.

Los [casos de recuperación](../fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_fork_recovery.py) preparan un fallo local con respuesta pendiente, un checkpoint y una instantánea del diálogo de prueba. Se comprobaron la publicación, la reapertura, los archivos dañados y el rechazo de un destino incompatible. El arranque histórico de CT2L permanece separado y no se ejecutó por falta del expediente. Se leyó la versión histórica de FreeText de `f0666a0a`, verificada con la huella registrada en el [lector](../tests/freetext_historico.py).

Pasaron 115 pruebas y doce subpruebas (evidencia local). El entorno cartográfico (evidencia local) cubrió las dos pendientes de geometría y PMTiles, con 117 pruebas distintas superadas en total. Se confirmaron 33 importaciones (evidencia local) desde las nuevas rutas. Sin consultas al observador ni carga de pesos.

## Módulos de fase con consumidores localizados

**17 de diciembre, 02:01 CET.** Dieciocho módulos de `src/tfg_phase0` pasan físicamente a sus componentes. Uno corresponde a cartografía, seis a catálogo, tres a integración, siete a experimentos y uno a métricas. Se actualizaron veintidós programas, diecinueve ficheros de pruebas y cuatro documentos. Siete módulos conservan sus bytes. Se verificaron 625 referencias históricas (evidencia local) con su propia copia de código y las rutas de las 40 importaciones (evidencia local). Sin enlaces de compatibilidad.

La ejecución aislada (evidencia local) dio 94 pruebas superadas y siete omitidas por ausencia de calendario o esquema de tres variantes. Al simplificar dos importaciones pasaron ocho comprobaciones (evidencia local) de las anteriores con cinco omisiones ya contabilizadas. Se conservaron los contratos de los resultados históricos y los despliegues activos.

## Restauración y respaldo de la pausa del controlador

**17 de diciembre, 01:55 CET.** Restauradas 2.286 rutas, con 639 entradas nuevas o modificadas y 502 retiradas desde el corte anterior. Huella del inventario `b2eea51f5876a9427735e651c4f1ae7df1cb00aeae5ef2428dc398703ec173bf`. Se verificaron 853 traslados y 29 guías de 21 apartados. La selección pública dio 179 pruebas superadas y seis incompatibilidades de NumPy en preparación de geometrías. El entorno de DQ aportaba 2.3.5. Las seis pasaron con 2.5.4 del [entorno de cartografía](../fases/06_analisis_documentacion/Reproducibilidad/cpu.lock.txt). Resultado dirigido (evidencia local) y repetición de seis casos (evidencia local). Balance de 185 pruebas distintas y once subpruebas superadas, 23 omisiones históricas o de montaje. Se mantiene la separación entre entornos.

El [respaldo público](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/7fba09f04028b84c3db77eda3746294dc5072078) incluye 38 traslados y 55 modificaciones. La lectura remota y la descarga de Git confirmaron el padre `d1ed0613e`, las 2.312 rutas y el árbol `d307c61f7953973a4eecbf204b82bcb8f45827e5`. `main` sigue en `76a29c0`. El perfil de la ventana privada de V05 permanece separado de este corte.

## Pruebas de diálogo sin el expediente visual privado

**17 de diciembre, 01:52 CET.** Se trasladaron catorce programas y se actualizaron quince ficheros de pruebas. Un programa pasó a la fase 3, tres a la 4 y diez a la 5. Seis conservaron sus bytes, incluidos el planificador de la descarga de DQ-Pilot, el validador de traducción y la comprobación de caché Triton. Se verificó la existencia de las copias de programa que usan las 228 referencias históricas. Detalle del movimiento (evidencia local).

El primer pase en copia aislada dio 117 pruebas superadas y tres fallos. El segundo pase de asociaciones y diálogo (evidencia local) dio 39 de 39 y once subpruebas. Se aportó el commit de Git y se sustituyó el expediente privado del caso unitario por el ejemplo ya utilizado por la misma prueba visual. El caso H27 (evidencia local) pasó con PyTorch 2.11.0 y Transformers 5.9.0. El balance entre ambos entornos es de 120 pruebas distintas superadas, once subpruebas y nueve omisiones por tres montajes opcionales y seis pruebas de archivos históricos. Sin descargas, modelos cargados ni permisos nuevos.

## Interrupción entre el cierre y la pausa

**17 de diciembre, 01:46 CET.** El ensayo sin despacho (evidencia local) reprodujo dos fallos. Un envío de resultado desconocido (`PGX_SUBMISSION_OUTCOME_UNKNOWN`) abrió ocho filas de desarrollo. Una salida temporal del hijo justo después del veto consumió el reinicio automático y permitió abrir la siguiente fila. El segundo supuesto se probó con el código de salida 75.

El [ejecutor](../src/tfg_phase0/factorial_execution.py) conserva la decisión de parada en el error del terminal protegido. El [controlador](../scripts/run_factorial_runtime.py) consulta ese terminal antes de relanzar el proceso. Siete comprobaciones (evidencia local) superadas. La reapertura autorizada conserva el primer cierre y permite pasar a la siguiente fila. El fallo sigue contado una sola vez. No se accedió a PGX ni se invocaron modelos.

## Permiso y terminal del prefijo en una reanudación

**17 de diciembre, 01:42 CET.** Al proponer sesiones se fija el UUID antes de firmar el permiso. Se reprodujo una aceptación indebida (evidencia local) al presentar un terminal de texto con el permiso de otra fila. El adaptador coteja ahora las operaciones de texto, recuperación y preguntas de la trayectoria base contra el permiso propio y el recibo de cierre liberado. Usa el documento ya publicado por el emisor tanto al proyectar como al reabrir. No solicita otra operación.

Se superaron cuatro comprobaciones dirigidas (evidencia local), incluido el rechazo de un recibo resellado de otra operación. Solo se usaron datos de prueba. Sigue pendiente comparar dos recorridos nativos equivalentes antes de reutilizar en campaña. Se conserva el corte anterior de 2.286 rutas con 621 cambios y 488 orígenes retirados, verificado por restauración a la 01:40 CET.

## Programas con pruebas como únicos consumidores

**17 de diciembre, 01:34 CET.** Se trasladaron 24 programas, uno de asociaciones del catálogo, dos de integración y 21 de experimentos. Se actualizaron 23 ficheros de pruebas. Los 196 usos históricos conservan un programa propio de la misma revisión. Seis programas conservan sus bytes y en los otros 18 solo cambió la profundidad de la ruta a la raíz. El [índice de movimientos](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) identifica las rutas.

El contraste dirigido (evidencia local) dio 59 pruebas superadas y 14 omitidas por ausencia de siete lotes históricos. Se usaron nombres de prueba en DQ-DEV 6.7. La comprobación de Qwen de DQ-Pilot 28 se invocó como módulo desde la raíz. Sin inferencias, sesiones ni acceso a fotografías. [Condiciones de reproducción](../fases/05_experimentos/DialogueVPR/README.md#reproducción-por-actividad).

## Abstención de Q1 y comparación de E0 con E1

**17 de diciembre, 01:23 CET.** Se cotejaron las huellas de las dos entradas de desarrollo entregadas a DQ para el primer intento de Q2. El historial admitido de cada una contiene la misma respuesta literal de Q1. Ambas coinciden íntegramente con la abstención prevista por el [observador](../src/tfg_phase0/factorial_observer.py). El primer intercambio consumió una generación y el segundo recuperó su resultado. Una abstención generada por el modelo se contabiliza como llamada física en su origen. Se conserva el turno sin atribuirle nueva evidencia perceptiva.

En el expediente de las 00:41 las dos proyecciones de CT2L coinciden con las huellas de salida de sus terminales. Con CPU, precisión FP32 y cuatro hilos se obtuvo la misma huella de texto para la recuperación, los mismos 1.671 registros ordenados con sus puntuaciones, la misma reserva de 50 y el mismo Top-10. E1 acredita el tratamiento de la abstención. La comparación no permite inferir precisión geográfica ni sustituye el Top-10 de E3. La [conciliación privada](FACTORIAL_SIMULATED_OBSERVER.md#contabilidad-de-q1-después-del-veto-de-q2) de B-11 sigue pendiente.

## Duración del prefijo de V05 y rotación de presupuesto

**17 de diciembre, 01:14–01:16 CET.** Dos lecturas del observador delimitan 933,648 s de la [sesión que terminó en Q2](#conciliación-de-las-dos-entregas-de-q1-y-del-veto-de-q2). Las nueve reservas del supervisor se cotejaron con las huellas de los terminales. Se mide desde `reserved_at` hasta la fecha de escritura del recibo terminal. Las dos revisiones usan las fechas de escritura de la intención del trabajador y del terminal. Son duraciones observadas del trámite completo de cada operación. Incluyen esperas, carga y liberación. El tiempo de inferencia puro no se puede deducir de estos intervalos.

| Operaciones | Duración en segundos |
|---|---:|
| Qwen E0 y E1 | 83,211 y 79,663 |
| CT2L E0 y E1 | 25,032 y 23,991 |
| DQ en Q1, intentos 1 a 3 | 92,794, 85,158 y 78,637 |
| Revisiones de Q1, intentos 2 y 3 | 15,896 y 19,091 |
| DQ en Q2, descarte y veto de telemetría | 91,664 y 90,176 |

DQ acumuló 438,429 s en los cinco intentos, incluido el veto. Los 0,008571 s del intercambio recuperado no se añaden al tiempo de generación original para estimar una generación nueva. La consulta está incompleta. No se extrapola a la campaña.

En un directorio temporal con recibos de prueba se cotejó la sustitución de un presupuesto vencido conservando las dos entregas de Q1. Se rechazaron los cinco cambios ensayados por solapamiento temporal, gasto adicional, incremento del máximo, sustitución de la prueba de cuenta o copia previa divergente. El presupuesto instalado quedó intacto. La [activación](PGX_ACTIVACION_OPERATIVA.md#relevo-administrativo-del-17-a-las-06-horas) exige una lectura nueva bajo la identidad del observador.

## Restauración y respaldo de la exportación por etapa

**17 de diciembre, 01:21–01:24 CET.** La restauración del incremento conservó las 2.286 rutas propias. El inventario dio `b8110cef3838b0bed3c995647a6da6f816d23092c83e6600e604cfd1c3559ce4`. La [copia adicional](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d1ed0613e7407f767a216b79d5503a8451db3d17) parte del [respaldo de la conciliación](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/8cbc2a28a29b5cb3932201cffc0fbaa4f76df979). El árbol descargado `6a2e25237f285dd1f984660274ca4d3f4909d8fd` coincide con las 2.312 rutas públicas previstas. Se revisaron 16 modificaciones y 18 traslados. Pasaron 19 comprobaciones dirigidas desde la selección pública. Se mantuvo `main` sin cambios.

## Primeros diez candidatos por ronda y refinamiento

**17 de diciembre, 01:20 CET.** Se cotejaron los registros de los dos bloques simulados del [contraste de reutilización](#contraste-factorial-con-y-sin-reutilización). En cada uno, las ocho sesiones conservaron la correspondencia entre los rankings de cada ronda y las recuperaciones terminadas. El [adaptador común](../backend/atlas_api/factorial_adapter.py) recoge ahora los diez primeros identificadores de cada recuperación admitida y de cada refinador ejecutado. Exige coincidencia con el terminal liberado. En el [informe privado](../src/tfg_phase0/factorial_execution.py) se valida el conjunto de rondas, la pertenencia al catálogo, el orden inicial y final, la reserva y el retorno conservador.

Pasaron 18 comprobaciones del ejecutor y el adaptador, incluidas las paradas entre variantes. El ensayo específico de evaluación usó exclusivamente la matriz artificial existente. En el ejemplo parcial se conservaron E0 y E1, la puntuación de E1 coincidió con la final y el caso fallido quedó sin puntuaciones de etapa. Las referencias sintéticas se abrieron tras el cierre. Los contrastes factoriales siguen utilizando únicamente la salida final de cada brazo. No se generaron casos oficiales.

## Parada del bloque entre variantes

**17 de diciembre, 01:15 CET.** Con la [revisión restaurada](#programas-de-catálogo-integración-y-experimentos), un veto inmediato del emisor en una prueba de CPU abrió ocho inicios y registró ocho fallos del mismo tipo. En la copia corregida el [ejecutor](../src/tfg_phase0/factorial_execution.py) persistió un solo terminal. Se comprobó que la reentrada lo conserva íntegro y despacha únicamente la siguiente fila cuando el límite de altas es uno. La pausa se aplica después de las recuperaciones internas del adaptador. La última fila puede cerrar el informe aunque su resultado sea negativo.

Pasaron quince comprobaciones dirigidas del [bloque](../tests/test_factorial_execution.py) y del [adaptador](../tests/test_factorial_runtime_adapter.py), incluidas las esperas, la supervisión y la recuperación del cierre. Se probaron un veto, una parada de memoria, una liberación sin acreditar y una excepción inesperada sin revelar sus detalles por la salida pública. Sin apertura de PGX ni llamada al observador.

## Traslado de trece pruebas y cotejo de la entrega intermedia

**17 de diciembre, 01:07–01:12 CET.** El [conciliador de custodia](../src/tfg_phase0/observer_custody_review.py) comprueba también la entrega de Q1 recuperada en el expediente que terminó durante Q2. La [prueba de contabilidad](../fases/04_integracion_ia/Observador/tests/test_observer_custody_review.py) confirmó en un caso artificial la igualdad de los totales con y sin una entrega intermedia. Rechazó una liberación ausente, una caché sin el original, identidades repetidas, otra ronda y consumo imputado a la recuperación. El dictamen de B-11 sigue reservado al responsable.

Se trasladaron trece archivos a los componentes de la fase 4 tras comparar sus originales con el [respaldo anterior](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/a00c096f8a56896c55152f046d90c54788f8e367). Siete conservan todos sus bytes y seis ajustan la profundidad desde la que se resuelve la raíz del proyecto. Se localizaron 157 pruebas sin ejecutarlas. En el [registro de traslados](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) existen los 797 destinos de traslado. Se verificaron las rutas de la [selección de regresión](../fases/06_analisis_documentacion/Reproducibilidad/regresion_cpu.txt). El código que reproduce copias anteriores conserva sus rutas históricas.

## Conciliación de las dos entregas de Q1 y del veto de Q2

**17 de diciembre, 00:56–01:06 CET.** El perfil activo `ebcaf90c…` recibió la misma solicitud de Q1 bajo otro permiso. El primer intento de Q2 terminó con salida y liberación. La reconstrucción del [filtro del emisor](../scripts/pgx_publish_reserved_operation.py) confirmó `nonredundant` antes de la revisión. El emisor permitió el segundo intento. La [parada de telemetría](#coincidencia-del-cierre-cuda-con-una-lectura-de-ocupación) fue terminal. No hubo tercera pregunta, entrega de Q2, E2, E3 ni Top-10 final.

La conciliación local cotejó 82 archivos del registro, 14 etapas cerradas, 9 trabajadores nativos y 2 revisiones liberadas, los tres estados de salida y 10 proyecciones en el buzón. La undécima operación física quedó vetada, sin proyección. Los diez originales permanecen en el buzón para su archivo protegido. El recibo de Q1 acredita una recuperación en 0,008571 s. La generación inicial duró 6,053887 s. Las lecturas de las 00:41:15 y las 00:56:49 dieron 70 % de saldo primario, un intento y una anotación de cuota. Las entregas pasaron de una a dos. La variación de porcentaje global no permite imputar consumo a un intercambio concreto.

**Relevo preparado, sin activación.** El [control de ventana](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) identifica ambas entregas por separado y exige una nueva intervención tras el vencimiento. El candidato `da59139fae1f76e9b7b3b9b98f6452798372c55ef55315301f1a84441a7323b8` conserva los modelos y el supervisor. Cambia el cierre del trabajador DQ, el auxiliar de CUDA, el tratamiento de descartes del emisor y el manifiesto. Qwen conserva su llamada original. Se verificaron los montajes declarados y la carga aislada `PGX_V11_OK`. La proyección liberada de Q2 volvió a dar `REJECTED_AND_RELEASED` y las cinco alteraciones quedaron vetadas. La recuperación de Q1 en tres sesiones artificiales produjo tres generaciones simuladas, tres registros de cuota y cinco entregas. En un libro temporal se contrastaron las dos concesiones y se denegaron ocho alteraciones. Se preservaron los archivos reales. La comprobación de los registros privados auténticos corresponde al relevo administrativo.

**Ejecutor.** Cuatro [pruebas de veto](../tests/test_factorial_runtime_adapter.py) y del [productor](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) comprobaron el aislamiento entre permisos en un mismo directorio, la compatibilidad con el formato anterior y el fin de las esperas de permiso, revisión o respuesta. Nueve [controles de conciliación](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py) comprobaron el veto de telemetría y la contabilidad. Tres [casos de fallo técnico](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_released_projection.py) confirmaron veto terminal ante fallo, cancelación y tiempo agotado de DQ. Las pruebas de software no acreditan el recorrido protegido de ocho variantes.

## Cierre voluntario de GPU entre sondeos

**17 de diciembre, 01:02 CET.** A partir de la [coincidencia observada](#coincidencia-del-cierre-cuda-con-una-lectura-de-ocupación), el [trabajador DQ supervisado](../scripts/pgx_native_dq_worker.py) y [Qwen textual](../scripts/pgx_native_qwen.py) consultan la última línea completa de su registro antes de retirar el contexto. Una muestra favorable debe tener como máximo 200 ms. Ante aviso o escritura incompleta se espera otra lectura hasta un máximo de tres segundos. Una marca de parada, otro trabajo o presencia de actividad inaceptable impide el cierre favorable. La muestra posterior y la liberación siguen siendo obligatorias. El monitor no se cambia.

En siete series selladas (evidencia local) los intervalos contiguos al cierre midieron al menos 1.057,459 ms. La llamada de liberación más larga duró 123,893 ms. En la reproducción temporal de seis de los siete puntos, el trabajador habría esperado. En el caso vetado se rechazaron tanto el aviso previo como la parada. No se puede deducir qué habría visto el siguiente sondeo con otro instante de cierre.

El perfil de desarrollo (evidencia local) incorpora el auxiliar de cierre, los dos trabajadores y la conciliación de uso en custodia. Al incorporar los cambios simultáneos de los permisos por sesión coincidieron las dos composiciones de 309 archivos, con huella `0a25db21917c1f05cc0762539fc98c2754204d63fd02d64adfbcd3fe8ddbf7cf`. 54 comprobaciones de cierre y montaje (evidencia local) y 29 del adaptador, permisos y sesión (evidencia local) pasaron. Falta promoción y prueba nativa de la corrección.

## Coincidencia del cierre CUDA con una lectura de ocupación

**17 de diciembre, 00:56:49 CET.** La continuación de V05 alcanzó E1 y el panel Q2. El primer intento de Q2 se descartó y el segundo llegó al cierre del proceso. La muestra 26 devolvió `memory_telemetry_unavailable` con `Ocupación de GB10 no acreditada`. El sello de la serie coincide con la decisión. El recibo CUDA del mismo trabajo registró código 0. La lectura fallida terminó 98,758 ms después del inicio y 25,135 ms antes del final de `cudaDeviceReset`. En los cuatro DQ anteriores de la ventana ninguna lectura terminó dentro de esa llamada. La coincidencia temporal está medida. El mensaje común de la sonda no identifica cuál de sus predicados falló.

Se conserva `STOPPED_MEMORY`. La muestra anterior era `WARNING` por un incremento de 1 µs en PSI parcial del host. El contador de swap del proceso figura a cero porque [no se consultó su PID](#lectura-global-de-una-página-durante-dq1). Sigue sin acreditarse la ocupación final. La corrección se aplica al [cierre del worker](../scripts/pgx_cuda_context_close.py) de desarrollo. El supervisor mantiene todas las lecturas, la cadencia y los vetos.

Q1 consta recuperada con 0,008571 s de intercambio. Su tiempo de generación original sigue en 6,053887 s. La cuenta permaneció en un 70 % primario, con un intento, una lectura de consumo y dos entregas acumuladas. No se generó otra respuesta. El emisor terminó con 0, operador y ejecutor con 1, sin reservas pendientes. A las 00:56:56 respondían con 200 el frontal y las tres rutas de salud. Se confirmó el retorno de los cinco servicios sin ajustes de sesión.

## Activación de la continuidad de Q1 en PGX

**17 de diciembre, 00:41 CET.** El paquete local con SHA-256 `558f3002df77bd360403993563bb73cbafdf645b8d077d7098ea6b4ae3f73e59` superó la conciliación de los registros privados y la consulta de cuota del observador. Se conservaron diez originales en `salida-q2/`. El supervisor activó el [perfil comprobado](#continuidad-de-q1-y-admisión-de-q2-sin-despacho) con otra identidad de sesión y permiso de desarrollo. A las 00:41:15 había un intento consumido, una anotación de cuota, una entrega y un 70 % de saldo primario. El vencimiento continuó fijado a la 01:28:49 CET.

**00:43–00:50 CET.** E0 se cerró con Qwen y CT2L liberados. Q1 volvió a requerir tres intentos y dos revisiones. El emisor publicó una solicitud con la misma descripción, pregunta, historial e identificador de desarrollo que en el expediente anterior. El observador y el presupuesto conservaron sus huellas. A las 00:50:32 constaban nueve cierres, incluido el del observador. Verificar el origen de la respuesta en la proyección final del ejecutor.

## Contraste de descartes del controlador y del emisor

**17 de diciembre, 00:43–00:47 CET.** Pruebas sin inferencia. En el [perfil protegido](#activación-de-la-continuidad-de-q1-en-pgx), los ocho dictámenes sintéticos de `make_receipt` dieron el mismo nivel y los mismos motivos al ejecutor y al emisor. A y B admiten. R, P, G, H, F y L rechazan por redundancia, premisa, referente, observabilidad, entorno físico e idioma respectivamente.

En la copia de desarrollo, las equivalencias de redacción se cotejan con el [comparador del controlador](../backend/atlas_api/dialogue_sessions.py). Se comprueban el texto anterior, la ronda y la procedencia. En siete [pruebas de proyección](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_released_projection.py) se cubrieron las tres procedencias, las referencias internas, las preguntas incompletas y las dos vías de rechazo estructural. Seis [pruebas de contabilidad](../fases/04_integracion_ia/Infraestructura/tests/test_development_trajectory_receipts.py) comprobaron los motivos nativos de `INVALID_QUESTION` y la denegación ante un ticket ausente o un cierre incompatible. El [cotejo del supervisor](../src/tfg_phase0/development_review_authority.py) solo consulta el estado de la operación. Se conservan los motivos técnicos y de recursos. Estos cambios de desarrollo son posteriores al perfil activado a las 00:41.

## Continuidad de Q1 y admisión de Q2 sin despacho

**17 de diciembre, 00:31–00:40 CET.** Tras el [veto de Q2](#primer-intercambio-completo-y-control-de-redundancia-de-q2), la comprobación pública del [controlador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) cotejó 61 entradas de registro, 13 cierres, ocho liberaciones nativas, dos revisiones y diez salidas. Se confirmó la salida de los tres actores y la ausencia de reservas. La última lectura del expediente seguía siendo un intento, una anotación de cuota y una entrega.

El candidato `ebcaf90c6dac12f2c2760ccdba8a065a33b02266428fa89147ebc929e55f9da9` superó `PGX_V11_OK`. Frente a `9c118e93` solo cambian el [emisor](../scripts/pgx_publish_reserved_operation.py) y el inventario del perfil. Con la entrada y el resultado liberados de Q2 se reconstruyó el rechazo `nonredundant`, anterior a la revisión dirigida. Tras serializar el registro, el nuevo emisor produjo `REJECTED_AND_RELEASED` y mantuvo cinco vetos ante alteraciones o agotamiento. El terminal del expediente original sigue siendo `TERMINAL_VETO`.

Seis recorridos locales desde ese prefijo llegaron al traspaso de E3 sin emitir permisos. En un directorio temporal, con expediente sintético y sustitutos de autenticación y modelo, dos sesiones produjeron tres intentos, tres anotaciones de cuota y cuatro entregas. La segunda entrega de Q1 conservó el recibo de generación con una operación distinta. La simulación del libro privado y de los contadores rechazó siete y ocho discrepancias respectivamente. Pasaron cinco pruebas nuevas de [admisión](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_released_projection.py) y [continuidad](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py). Estas pruebas no acreditan el despacho de Q2, B-11 ni una variante completa.

## Recuperación protegida del rechazo estructural de Q1

**17 de diciembre, 00:11–00:16 CET.** El perfil `9c118e93` admitió y liberó Qwen y CT2L en E0 y cerró el panel de Q1. La primera generación DQ terminó con `SUCCEEDED` y liberación verificada. Se reprodujo el mismo literal que en el [veto de las 23:48](#generación-protegida-y-veto-previo-a-la-revisión). La solicitud de `dq-a2-q1` se publicó y reservó bajo el mismo permiso, con identificador de operación e historial de terminales distintos. Al cotejar ambas capturas firmadas solo cambió `question_recovery`. La segunda incluyó el rechazo semántico `single_question` y el literal exacto de la proyección liberada. No se emitieron una revisión ni una concesión del observador para la pregunta rechazada. La transición real al segundo intento queda acreditada en desarrollo.

**00:17–00:21 CET.** El segundo intento de Q1 llegó al revisor independiente. El código L se trasladó a la siguiente petición como `natural_spanish`. El tercer intento empleó la contingencia del protocolo con dos rechazos previos, por lo que su procedencia es selección de repertorio. No se cuenta como formulación libre. La revisión de este intento obtuvo nivel B. A las 00:21:13 constaban nueve cierres en la sesión, incluido `observer-q1`, y la petición de Qwen E1. No se publican el texto del diálogo ni los documentos de custodia. El recuento privado de consumos se comprueba al cierre.

## Primer intercambio completo y control de redundancia de Q2

**17 de diciembre, 00:21–00:25 CET.** El [primer intercambio](#recuperación-protegida-del-rechazo-estructural-de-q1) terminó con Qwen y CT2L admitidos en E1. La última pregunta de Q1 pertenecía a las tres opciones de `property_choices`. El recibo de Q1 indica una generación nueva sin caché. Los contadores de intento, cuota y liberación marcaron uno. El saldo primario de la cuenta pasó del 72 % al 71 %. [Desglose de tiempos](LATENCIA_Y_RESIDENCIA_1312.md#primer-intercambio-protegido).

El siguiente panel se cerró y la primera generación de Q2 terminó con `SUCCEEDED`. El [controlador](../scripts/development_target_profile.py) detectó `nonredundant` antes de la revisión. El veto es efectivo. Al cierre se contaron dos rankings, dos paneles y un turno, sin reservas. A las 00:25:47 había cinco servicios activos, cero ajustes transitorios de sesión y cuatro respuestas HTTP 200 del frontal y la API. El índice y los dos recursos estáticos coincidían con la compilación.

El [emisor revisado](../scripts/pgx_publish_reserved_operation.py) distingue el rechazo previo de la observación de aquel que ya tiene huella de ronda. En la copia local se reprodujo el primero con la proyección liberada, la entrada del modelo y el controlador instalado, sin despacho. Una reconstrucción sin firma del registro permitió reconocer el descarte. Su alteración lo impidió. Con dos referencias sintéticas, la conversión de tuplas a listas al persistir el objetivo causaba un veto adicional. Al comparar su representación canónica, se preservó el objetivo y se rechazó una identidad distinta.

La prueba de agotamiento alcanzó los tres rechazos de revisión, publicó el aviso de cierre y al reabrir no emitió otra pregunta ni otro permiso. Pasaron 20 comprobaciones de publicaciones, reanudación y mapa. Otras tres contrastaron el resumen privado de consumo, incluida la ausencia de lectura final. Estas verificaciones locales dejan pendiente la transición real al segundo intento de Q2.

## Lectura global de una página durante DQ1

**17 de diciembre de 2026, 00:02–00:07 CET.** Tras el [cierre por veto](#cierre-de-la-espera-tras-el-veto-de-q1), el siguiente expediente admitió Qwen y CT2L en 120,523 s hasta E0. DQ registró una carga y una generación con 21,174 s de tiempo interno. El terminal fue `STOPPED_MEMORY` por `host_resource_guard` tras 108,716 s desde la inscripción de DQ. Las tres liberaciones y las huellas de monitor concuerdan. El tiempo acumulado hasta este terminal fue de 253,123 s. Se conserva el intento fallido completo. La generación no es admisible para revisión ni para el observador.

La muestra 19 dio `host_swap_or_oom`. El único incremento bloqueante fue `pswpin +1` en el host, de 4.096 bytes por página, en 1,060 s. El host mantenía 108,284 GiB disponibles y PSI medio de diez segundos igual a cero. No se observó incremento de presión, recuperación directa o eventos de memoria del grupo. Estos contadores no identifican al causante. El proceso salió con código 125, sin OOM.

**Corrección de la interpretación del intercambio local, 00:48 CET.** El [muestreo de DQ56](../research/dq_pilot56_host.py) usa `target_pid=None`. El [proveedor](../research/dq_pilot_resident_monitor_v1.py) inicializa `process_swap_bytes` a cero y solo consulta `VmSwap` con un PID. El cero de este expediente no acredita ausencia de intercambio local. El grupo aporta presión, eventos y uso de memoria, pero falta `memory.swap.current`. La [orden de lanzamiento de PGX](../src/tfg_phase0/pgx_host_launch_policy.py) fija `MemorySwapMax=0` para CT2L. Esa condición no se puede atribuir a DQ. Las tres fuentes coinciden byte a byte con los perfiles `9c118e93` y `ebcaf90c`.

El monitor protegido detiene la operación ante una entrada de páginas del host. La [política ordinaria](../scripts/personal_memory_policy.py) conserva el aviso pendiente solo si verifica, entre otras condiciones, dos lecturas del intercambio local iguales a cero, los contadores de presión y el límite acumulado de lecturas. Requiere además confirmación posterior. El expediente carece de esas lecturas y de confirmación. Tampoco se registraron `memory_peak_bytes` ni `memory_max_bytes`. Se mantiene el veto original y la política protegida sin cambios.

Al cierre no quedaban reservas. Los tres actores terminaron. La cuota primaria antes y después fue del 72 %, con cero intentos, anotaciones de consumo y entregas de Terra. A las 00:07:46 seguían activos los cinco servicios de Atlas y la unidad personal, sin ajustes temporales de sesión. El frontal respondió HTTP 200 en las cuatro rutas comprobadas.

**00:08–00:10 CET.** El SHA-256 del monitor coincide con el postflight. La última muestra de 19 activó la parada y el terminal no contiene resultado ni huella de salida. Se mantuvieron dos originales en el buzón y un permiso ya utilizado. El [control de conciliación](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) distingue este caso del rechazo estructural con salida. Se cotejan la reserva, el veto, el monitor, el cierre y el inventario de 42 archivos. Pasaron 15 [comprobaciones específicas](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py). Durante una observación sin despacho de 61 lecturas en 120 s no variaron los contadores de intercambio, recuperación directa, OOM ni los acumulados de PSI. El mínimo de MemAvailable fue de 114.257.016 KiB. La observación no concede permisos ni garantiza la estabilidad de otra operación. La sesión nueva exige autorización propia y mantiene la política de memoria sin cambios.

**00:11 CET.** Se archivaron las dos salidas admitidas de E0 tras el cotejo de las tres liberaciones y del veto. El [controlador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) conservó el perfil instalado sin volver a promoverlo. Se comprobaron otra identidad de sesión y otra autoridad, con 33 posiciones potenciales de desarrollo. La lectura de las 00:11:22 dio un 72 % de cuota primaria restante y cero intentos, anotaciones de consumo y entregas. Continúa el límite de tres respuestas incluidas hasta la 01:28:49 CET.

## Restauración y respaldo tras la continuación de Q1

**17 de diciembre, 01:03–01:05 CET.** Verificadas 2.286 rutas propias con 544 cambios y 433 retiradas respecto a la base del incremento. Se cotejaron 29 guías con 21 apartados y 784 traslados. La copia pública contiene [24 nuevos traslados](#parches-históricos-y-pruebas-de-navegador-por-componente), el [cambio de cierre](#cierre-voluntario-de-gpu-entre-sondeos) y la corrección del permiso visual. En la copia pública pasaron 207 pruebas dirigidas (evidencia local). Hay solapamiento con las sesiones de verificación local.

El [respaldo en GitHub](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/a00c096f8a56896c55152f046d90c54788f8e367) tiene 2.312 entradas. Se cotejaron la referencia remota, el árbol descargado y el padre. El inventario del cambio (evidencia local) incluye las rutas retiradas. Se conserva `main` sin integrar.

## Permiso del lote visual tras la entrega textual

**17 de diciembre de 2026, 00:48 CET.** El [intermediario](../src/tfg_phase0/pgx_supervisor_broker.py) rechazó con `PGX_GPU_PERMISSION_DIVERGENT` la construcción del puerto de un lote de desarrollo con el permiso de texto aún vinculado al supervisor. El emisor asigna al refinamiento un manifiesto propio y el cambio altera la huella del permiso. Esta comprobación local no lanzó un modelo.

La [sesión de desarrollo](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) prepara el cambio de perfil tras el traspaso de E0 o E3. En la copia restaurada, el puerto del lote se pudo construir con la huella correcta, sin cambiar la política, el vencimiento o la sesión. La [comprobación de montaje](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py) rechazó la vista de texto residual, recuperó el ajuste anterior y permitió retirar ambos canales después de un relevo válido. Se sustituyeron el gestor de servicios y la reserva real. 42 pruebas dirigidas (evidencia local) superadas. Falta observar la transición con lote nativo en una variante visual autorizada. El paquete de V05 en curso no cambia.

## Programas de catálogo, integración y experimentos

**17 de diciembre de 2026, 01:12 CET.** Se integraron los [trece traslados de pruebas](../fases/06_analisis_documentacion/Reproducibilidad/README.md#pruebas-trasladadas-por-componente) de la fase 4 con 18 programas adicionales. Una herramienta pasa al catálogo de la fase 3 y dos al backend y la infraestructura de la fase 4. En la fase 5 se reparten seis programas del extractor, tres de DialogueVPR, tres de CT2L, dos de Qwen y uno de VLM.

Al comparar la invocación por ruta anterior y por módulo en una copia separada, las 18 ayudas coincidieron byte por byte. Una consulta las claves de un archivo antes de procesar los argumentos. Se utilizó exclusivamente una clave ficticia en ambos lados. Se conservaron seis programas sin cambiar sus bytes y se resolvieron las dependencias de ruta e importación en los demás. No se ejecutaron los experimentos históricos. El inventario de los programas (evidencia local) y el de las pruebas (evidencia local) permiten comprobar orígenes, destinos y huellas.

El corte de las 01:13 CET restauró las 2.286 rutas propias. Se verificaron 577 entradas nuevas o modificadas y 464 retiradas respecto a la base incremental. El inventario restaurado dio `b35011f5415df92c135d552dc065f814c370d548d3065451309482c771df69ce`, 815 traslados, 29 componentes y 938 entradas en las seis carpetas generales.

## Parches históricos y pruebas de navegador por componente

**17 de diciembre de 2026, 00:53 CET.** Las dos comprobaciones I20 se organizaron bajo [Frontend](../fases/04_integracion_ia/Frontend/README.md). De los doce parches históricos, tres corresponden a la integración de DialogueVPR e infraestructura. Los nueve de experimentos se reparten entre CT2L, Qwen y DialogueVPR. La relación local (evidencia local) contiene las huellas anteriores y posteriores.

La comparación binaria, `git apply --numstat` para los parches y `node --check` para los módulos coincidieron en la copia restaurada. Se actualizaron cuatro enlaces del registro. No se aplicaron parches a las fuentes de terceros ni se abrieron sesiones de navegador. Se conservó en su ruta de despliegue el parche secuencial consumido por el perfil exterior.

## Traslado de dos herramientas de infraestructura y ocho de experimentos

**17 de diciembre de 2026, 00:38 CET.** Las dos herramientas de reproducción de MemoryGuard pasan a la fase 4. En la fase 5 se agrupan dos entradas de CrossText2Loc, dos de DialogueVPR, una de Qwen, dos de VLM y una de inventario de calibración. Se actualizaron la [tabla de rutas](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) y los consumidores documentales. Se conserva la ubicación de instalación del inventario en PGX.

Las diez ayudas coincidieron byte por byte con las de los programas de partida en una copia aislada con red y escrituras denegadas. El registro local (evidencia local) recoge las huellas. Se mantuvo junto a F53 la utilidad de comprobaciones pendientes que intenta abrir un expediente histórico durante la importación, incluso al pedir ayuda. No se ejecutó ninguna inferencia para este traslado.

## Restauración y respaldo después del primer intercambio

**17 de diciembre, 00:30–00:32 CET.** A las 00:30:10 se restauraron 2.286 rutas con el incremento local de 511 cambios y 409 retiradas respecto a su base. Se comprobaron los 29 componentes y las 760 reubicaciones. El [respaldo de GitHub](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/ae697ef9a9259c80aa9ea97877abee31189b2760) contiene 2.312 entradas con las exclusiones del [historial](../fases/06_analisis_documentacion/Reproducibilidad/README.md#copias-públicas-previas-a-la-campaña). Su árbol `d6b8dd6e314d42da77de183e5a984657b0270be5` coincidió al descargarlo de nuevo. El primer cotejo dio 157 pruebas superadas y una omitida. Tras sustituir un identificador de prueba y añadir el cotejo de la petición previa, se repitieron 20 pruebas afectadas, todas correctas. Estos dos recuentos se solapan.

## Preparación de capas del frontal de Madrid

**17 de diciembre de 2026, 00:27 CET.** Se trasladaron seis programas de `scripts` a [Preparación](../fases/02_cartografia_osm/Preparacion/README.md#recursos-del-mapa-interactivo). La ruta relativa al proyecto y los imports internos se adaptaron al paquete. Se conservó la elección de revisión de cartografía para patrimonio y vegetación. Las funciones de cálculo mantuvieron su árbol sintáctico.

En la copia restaurada pasaron las cuatro pruebas del mapa y las cinco ayudas ya existentes coincidieron byte por byte. La entrada básica PNOA ejecutaba la petición incluso con `--help`. Ahora procesa ese argumento antes de llamar a `main`. Se comprobó su ayuda con escrituras y red denegadas y se reprodujo el cálculo de Mercator en el ecuador y los dos límites de latitud. No se descargaron imágenes ni se regeneraron las capas servidas.

## Entradas de evaluación y métricas sin enlaces

**17 de diciembre de 2026, 00:00–00:02 CET.** Se retiraron los siete últimos enlaces de `scripts/` y se ubicaron dos evaluadores geográficos en [Métricas](../fases/06_analisis_documentacion/Metricas/README.md). Los 30 orígenes, destinos y consumidores afectados no forman parte del perfil instalado, de los montajes de 8080 ni de los componentes activos de Atlas. [Inventario y criterios](../fases/06_analisis_documentacion/Reproducibilidad/README.md#rutas-propias-antes-y-después). El verificador confirmó 1.801 registros, 754 traslados y 29 componentes con 21 apartados.

Las siete interfaces conservaron la ayuda anterior. Pasaron 26 comprobaciones dirigidas en la copia de trabajo aislada tras restituir una importación usada por una prueba. El calendario histórico de tres variantes no estaba disponible y se omitió una comprobación. El ejemplo factorial de la copia de simulación conserva su huella. La prueba de separación de las referencias oficiales pasó también en esa copia. Tras la retirada de los ajustes temporales, los cinco servicios del sistema y la unidad personal estaban activos. Las cuatro rutas de salud y acceso de 8080 devolvieron HTTP 200 y los dos recursos estáticos coincidían con los 1.286.223 bytes publicados.

El [respaldo anterior al traslado](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d9054a9b2a6bd7332d88bdd9165ba8488a26012d) contiene 2.319 entradas. Pasaron 84 pruebas en su copia pública. El árbol descargado `a4db603fc8370e7bcb1decfae9245edd97f4180e` coincidió con el preparado. La rama principal no cambió.

## Cierre de la espera tras el veto de Q1

**17 de diciembre, 00:00–00:02 CET.** Para el expediente de las 23:43 se cotejaron la marca de veto, el emisor y el operador, la reserva cerrada de cada etapa, las tres liberaciones y el estado privado de la primera pregunta. El ejecutor de UID 994 esperaba autorización para el segundo intento de Q1. Se comprobó el PID, su instante de inicio, la orden, el grupo sin otros procesos y la unidad de esa sesión. Bajo exclusión del despacho y de StageLease se cerró esa espera mediante el descriptor del proceso. El monitor original restituyó los canales. No se modificaron los asientos. Se conservan un ranking, un panel, cero turnos y cero recibos de respuesta.

El monitor registró a las 00:00:43 los códigos 0 del emisor, 1 del operador y 0 de `systemd-run` para el ejecutor. La primera intervención se detuvo porque esperaba un retorno no nulo para este último. La conciliación posterior exige el [veto ligado al permiso, las dos actas, la unidad inactiva y el último estado privado](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py). Pasaron 28 [casos de cierre y discrepancia](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py). El saldo de las 00:00:48 y el de las 00:02:16 coincidieron en 72 % de cuota primaria restante, sin intentos, anotaciones de consumo ni entregas. Se archivaron bajo el expediente los tres originales, con las huellas e identidades de archivo intactas.

El perfil protegido `9c118e937eb909604b00d0da1fe5ae00d32aa833d536b5dcc45a87f80a1478a0` conserva el ejecutor secuencial. Cambian el emisor, la espera del ejecutor, la validación del brazo y el cotejo de las respuestas para custodia. La proyección liberada de Q1 y la entrada capturada reprodujeron el rechazo estructural y el salto al segundo intento con el estado reconstruido en memoria. Cuatro discrepancias conservaron el veto. Se verificaron 13 archivos del revisor y la preparación aislada de una revisión sin imágenes. Se recorrieron las ramas de 21, 24 y 27 puestos con admisión tras cero, uno y dos rechazos previos a la revisión en cada ronda. Este contraste no generó respuestas ni acreditó B-11.

A las 00:02 se comprobó la apertura de otra V05 con identidad y permiso distintos, 33 puestos potenciales de desarrollo, un máximo de tres respuestas incluidas y el mismo vencimiento de la cuota sin consumo a la 01:28:49 CET. Se mantienen los límites de gasto y la exclusión de campaña.

**00:04 CET.** Se cerraron Qwen y CT2L en E0 y el panel Q1. Los dos terminales nativos acreditaron salida y liberación con política conforme. En las tres sesiones con recuperación E0 de esta entrada coincidió la huella nativa de la clasificación de 1.671 candidatos. Las huellas de las salidas completas de Qwen fueron distintas. Esta igualdad del ranking no basta para autorizar reutilización de prefijos. El panel flexible de la nueva V05 no aportó imágenes.

En la copia de trabajo, trece pruebas específicas comprueban que el diagnóstico de cierre identifica las reservas y los actores afectados, la ronda del recibo, las entregas duplicadas o de caché y el contador divergente. El perfil en curso se conserva sin alterar.

## Generación protegida y veto previo a la revisión

**16 de diciembre, 23:48–23:50 CET.** El perfil `37dc8c25` cerró Qwen, CT2L y el panel. El terminal de DQ1 fue `SUCCEEDED` con liberación, retirada del grupo y retorno cero del cierre de CUDA. El emisor firmó `TERMINAL_VETO` para `dq-a1-q1`. No hubo revisión independiente ni autorización del observador. El operador terminó con código 1 y el emisor con 0. El ejecutor permaneció a la espera.

Se reprodujo la validación del perfil instalado con la proyección liberada, la huella de entrada inicial verificada, cero imágenes y cero turnos anteriores. El control semántico previo pasó. `dq_iterative_context.grounded_question_findings` con `directed=True` devolvió `single_question` sin anclas. El controlador clasifica este caso como rechazo de estructura de nivel C. En `verified_native_result`, una salida nativa correcta ya archivada se traduce en veto terminal. Para un intento posterior hay que acreditar de forma independiente el mismo rechazo desde la entrada capturada y la salida liberada, además de conservar el veto del expediente actual. No admitir esa pregunta ni atribuir su rechazo al revisor de modelo.

En el [emisor de la copia de trabajo](../scripts/pgx_publish_reserved_operation.py), `confirmed_structural_rejection` vuelve a aplicar el filtro de la revisión dirigida al texto liberado, el literal y los turnos capturados. Comprueba nivel C, causa, origen, literal y huella de la proyección con el panel y el terminal nativo. Solo ante coincidencia y con intentos disponibles permite pasar al intento siguiente. La salida rechazada nunca llega al observador. Se conservaron los límites del perfil y la exigencia de liberación.

**Comprobación de las 23:53 CET.** Ocho casos de [proyección liberada](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_released_projection.py) y dos de [reapertura](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) superados. Alterar literal, causa, origen o huella, o presentar un estado detenido, conserva el veto. La generación real queda en el expediente de origen con su decisión original. Falta acreditar una transición protegida al segundo intento.

**23:56 CET.** El perfil local `d6bb23149110672e8b62b17ecb4238f95f6d0aabef07faf4677bc7b16aeb535d` se reconstruyó dos veces con idénticos bytes. Su filtro reprodujo el motivo con la proyección real liberada y un registro de rechazo reconstruido en memoria. Una huella de terminal distinta impidió la recuperación. Este contraste parcial no sustituye al asiento privado del controlador. El [ejecutor](../scripts/pgx_development_session.py) recibe el mismo aviso de veto a través del directorio de permisos y abandona la espera sin actuar sobre un trabajador activo. Una prueba independiente comprobó la publicación repetida y la negativa a usar el aviso de otra sesión. La instalación activa conserva el comportamiento anterior.

## Retirada de DQ1 sin inicio nativo

**16 de diciembre, 23:43 CET.** El diagnóstico privado del ejecutor fue `PGX_REQUEST_OR_STATE_REJECTED`. El emisor había publicado el permiso, pero el supervisor no había reservado DQ1. Se comprobó el [defecto de la proyección](#medición-de-e0-y-validación-de-la-pregunta-sin-despacho) en el paso inmediatamente anterior a esa reserva. Se conservaron los tres cierres, la reserva original sin terminal ficticio y las dos salidas admitidas en el expediente protegido. Con los bloqueos del despacho y de StageLease se retiró la autorización en operaciones y concesiones por el propio emisor. El operador y el emisor salieron con `PGX_PERMISSION_REVOKED`. Los tres roles previos habían terminado a las 23:43:40.

La lectura de cierre a las 23:43:35 y la de apertura a las 23:43:44 dieron 73 % de cuota primaria restante y cero intentos, anotaciones de consumo y entregas. La nueva sesión tiene otra identidad, otro permiso y como máximo tres respuestas incluidas hasta la 01:28:49 CET del 17. El [perfil](../fases/04_integracion_ia/Infraestructura/perfil_exterior_pgx.py) `37dc8c25a78253e5ebad7ee3f9aa784343fb9b4974b72f13abc6e58a27a10110` solo cambia el ejecutor DQ17 y su manifiesto respecto a `5cad3df0`. La sección de DQ17 del [parche existente](../scripts/dialogue_dq_sequential_runtime.patch) reproduce exactamente los bytes secuenciales. No hay cambios en los pesos ni en el observador.

## Primer ranking protegido de V05

**16 de diciembre de 2026, 23:29–23:35 CET.** Tras la [conciliación](#conciliación-del-buzón-de-qwen-e0), Qwen y CrossText2Loc terminaron con `SUCCEEDED`. Se cotejaron las dos salidas, los terminales, la liberación de StageLease y la retirada de los dos grupos de procesos. El ranking de 1.671 entradas corresponde a CPU, cuatro hilos y FP32. La trayectoria cerró E0 y el panel de Q1. La reserva de `dq-a1-q1` llegó al registro del emisor. El ejecutor terminó con `WORKER_INTERRUPTED`, cero turnos y cero recibos del observador. No hay reserva de despacho del supervisor ni inicio nativo de DQ. Las dos salidas siguen ligadas al expediente.

La comprobación de la entrega en lectura local confirmó el registro, la autorización, el plan y las huellas de los archivos del paquete. En `pgx_native_dq_worker.projected_source` faltan dos de los cuatro patrones requeridos en el origen instalado, correspondientes a la comprobación de StageLease y la traza de recursos. El contraste de rutas del intérprete se detalla a continuación. Sin preguntas ni respuestas acreditadas.

### Medición de E0 y validación de la pregunta sin despacho

**16 de diciembre, 23:41 CET.** El [intervalo hasta el primer ranking admitido](LATENCIA_Y_RESIDENCIA_1312.md#desglose-protegido-de-e0-del-16-de-diciembre) fue de 118,269 s. Se comprobó el inventario del intérprete fuera del servicio. Al expresar la ruta de `f53_independent_runtime.py` con el destino de montaje del perfil coinciden íntegramente el registro y las cinco huellas de activos. Se conservó el control original.

El origen genérico de 63 líneas dio multiplicidades 0, 1, 0, 1 para las cuatro sustituciones. Doce copias históricas del origen secuencial de 95 líneas coinciden en SHA-256 `c7a3f548eeda3a23499396229a4e3c4d1b439d64fa0e1e578112338a56f15aa5`. Con ese origen en un espejo privado, la proyección `d323c01f4d2ed91043bff5fbe87a848d720412710019ee7e6222d79ef78638a3` compiló y pasó `--validate-only` con la petición de Q1 sin imágenes, un manifiesto recalculado y autorización pendiente. Resultado `DQ_PILOT17_DEEP_STATIC_VALIDATION_PASS`, variante `gb10_ats_sequential`, cero cargas y generaciones. Se mantuvieron intactos la instalación, la reserva y los documentos originales. Falta comprobar el despacho efectivo.

## Conciliación del buzón de Qwen E0

**16 de diciembre de 2026, 23:19–23:29 CET.** El intento de las 23:19 se detuvo en la primera lectura de `verify_settled`, antes de crear expediente, consultar la cuota o cambiar servicios. La línea 1204 de la versión empaquetada exigía el buzón vacío. Contenía la única proyección admitida de Qwen, escrita a las 18:28:50. Coincidieron los 1.182 bytes con la huella del terminal, la sesión, la operación, la liberación y el terminal nativo. El veto de CT2L carecía de salida admisible. Coincidieron los cinco documentos de cierre y las veinte entradas del registro. Ambos procesos nativos habían terminado y sus grupos se habían retirado. StageLease estaba libre. Cero reservas, preguntas generadas e intentos del observador.

La [comprobación compartida](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) distingue los motivos y comprueba el buzón antes de pedir la elevación. Catorce casos aislados del [relevo](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py) verificaron conservación de fichero e identidad y rechazo de incidencias. Se comprobó la carga de las 307 fuentes y configuraciones con el intérprete de la entrega, las 68 entradas, la galería de 29 montajes, las tres listas de dependencias nativas y las rutas de 21, 27 y 33 posiciones. El cotejo de rutas no ejecutó modelos.

El relevo de las 23:28 verificó bajo administración el libro, las preguntas, las concesiones y el saldo. Registró el 74 % de cuota primaria restante y cero intentos a las 23:28:53. Con StageLease exclusivo, archivó el original en el expediente de las 18:26, comprobó su identidad física y huella, y dejó el buzón vacío. Se instaló el perfil de desarrollo `5cad3df014e2ca110c2af131b8886ccafc60544691b49e9011772f7e050cf3cd`. La nueva autorización permite hasta tres respuestas de Terra Low con uso incluido y vence el 17 a la 01:28:49 CET. Se iniciaron los tres roles a las 23:29:02. Una apertura no acredita B-11.

## Cierre del emisor y recuperación del bloque

**16 de diciembre de 2026, 23:17–23:25 CET.** Tras [el respaldo de las 23:17](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/29425740335e2c2c3993d3c32bb7d30ca95c594f), el árbol local de publicación y el descargado coinciden en `c0651b4db5abc689f80dbc5e1955eea7fe20a688`. De la selección dirigida de la copia pública pasaron 99 pruebas. Cinco se omitieron y 18 quedaron fuera de la selección por los archivos históricos detallados abajo. Se restauraron aparte 2.293 rutas propias del punto local. Se mantuvo la rama principal.

En el [ensayo del emisor](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) los cuatro brazos con diálogo fallaron inicialmente por un acceso por índice al generador de rutas del libro. Una vez leídos los tres registros de traspaso en orden, pasaron los siete casos dirigidos y dos del [contraste privado](../fases/04_integracion_ia/Observador/tests/test_observer_custody_review.py). El compromiso del emisor coincidió con el cálculo independiente sobre los tres intercambios simulados. Al reabrir, sustituir la caducidad de Q3 o el tiempo de Q1 y recalcular la huella local produjo rechazo, sin sobrescribir el cierre ni añadir despachos. Los dos ensayos privados usaron un archivo artificial propio. Sigue pendiente la conciliación sobre los mismos datos reales.

Se reprodujo un defecto de reutilización en el [adaptador](../backend/atlas_api/factorial_adapter.py). V02 se reabría después de sustituir la descripción de V01 y recalcular el sello de origen. Se corrigió el cotejo con las identidades y los módulos que corresponden a la ubicación en el manifiesto. El mismo caso ya rechaza la sustitución. Pasaron el recorrido de ocho brazos, la continuación tras agotamiento de preguntas y la recuperación de una respuesta guardada.

Otros tres [casos de recuperación](../tests/test_factorial_execution.py) y [control de proceso](../tests/test_factorial_runtime_adapter.py) pasaron. Tras retirar el cierre y el informe de un bloque artificial con los ocho terminales intactos, el ejecutor rechazó un manifiesto ajeno y reconstruyó ambos archivos con el original, sin nuevas filas. Después de una caída inducida del controlador de prueba y de agotar su único reinicio permitido, una pausa por cuota se propagó con código 3. La salida omitió los identificadores. No se usaron modelos, fotografías privadas, cuota ni servicios de despacho.

La proyección local de 309 archivos, con las cinco fuentes modificadas y su manifiesto, se reconstruyó dos veces con huella `3e5a6a56729a572fee0b520f894ac42dbb408c6a61c3c6d9ef3597aa9373f99d`. No se instaló en PGX. La ventana V05 preparada antes de estos cambios conserva las tres entregas individuales si se completa. Su compromiso conjunto requerirá la lectura independiente del cierre por el emisor.

## Módulos de investigación y plantillas recuperadas

**16 de diciembre de 2026, 23:03–23:11 CET.** Se trasladaron nueve módulos sin cambiar su contenido. Siete corresponden a evaluación de DialogueVPR y VLM, uno a las proyecciones de Mapillary y otro al control de Qwen. Las 14 interfaces de línea de órdenes conservaron la ayuda. De los doce archivos de pruebas afectados, 72 casos pasaron inicialmente, cinco requirieron el paquete visual D10.9 y el ranking DQ-DEV 5.5, y 18 contrastes dependientes de archivos anteriores quedaron fuera de la selección. La lectura del paquete se hace al usarlo. La prueba de importación se puede ejecutar por separado.

Se reprodujo la ausencia de [la política D10.7](../fases/05_experimentos/DialogueVPR/config/dialogue_visual_reference_d107_v1.json) en las fuentes. Se recuperó la misma política inactiva de cuatro copias de desarrollo. Huellas `a0942fa64fa69db5fb7eb3203fedecb5e7563171f241cb53481132bafaa7d0ce` de configuración y `4221b3040c9d2502bf346c83b1a2e490b26198aa18a196d5c1ada92d35ade16b` de implementación en las cuatro. La prueba restante pasó con ese original.

Las cuatro copias también coinciden en tres plantillas de DQ-Pilot 25. La [comprobación](../fases/05_experimentos/DialogueVPR/tests/test_dq_pilot25_translation_validation_runner.py) cotejó la condición bloqueada y la petición pendiente. La autorización sin aprobar enlaza las huellas ya presentes del programa de traducción y de su corpus de doce casos. Las tres pruebas pasaron con `--validate-only`, sin cargar pesos ni ejecutar inferencia. Las copias proceden de `mvp-native`, `dq-flex-batch-development/source` y las fuentes de `dq-flex-es-stop-multivisual-c2` y `dq-flex-es-spatial-validator-01`. No son mediciones independientes.

## Recibos del diálogo por variante

**16 de diciembre de 2026, 22:58–22:59 CET.** El emisor esperaba siempre el código de V05 al cotejar la entrega. Con el ejemplo de V06, la verificación alcanzaba una discrepancia de antecedentes al presentar un recibo cruzado. El [cambio](../src/tfg_phase0/pgx_observer_dispatch.py) vincula el origen a la trayectoria autorizada. Siete [recorridos del emisor](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) pasaron. Para los cuatro brazos con diálogo se comprobó el rechazo de un recibo de otra variante aun con su sello recalculado, la conciliación de tres intercambios y la reapertura del cierre de 21 posiciones sin nuevos despachos. Son datos artificiales.

En el [transporte de campaña](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_operational_transport.py) se comprobó la ausencia de respuesta sin concesión, el registro de un intento con lectura anterior y posterior de cuota y su relectura desde caché con una sola liberación. Este caso y otros seis de revocación, cuota y recuperación pasaron con identidades y ventanas simuladas. El archivo de evaluación permanece sin abrir.

La proyección local de 309 archivos dio dos veces `fc8ce3df4130fdfde041acfe336ea8c6bb7e30a649f991f1834bc5d7d8078618`. Difieren del candidato anterior el emisor, el cotejo y su manifiesto. El [observador de campaña](../scripts/run_factorial_observer.py) se distribuye aparte. No se instaló ningún perfil. La ventana ya empaquetada para V05 se conserva y no habilita otros brazos. Ningún gasto ni inferencia en estas comprobaciones.

## Contabilidad del bloque tras la reapertura

**16 de diciembre de 2026, 22:53–22:54 CET.** La [comparación de desarrollo](../fases/05_experimentos/Evaluacion_factorial/tests/factorial_exterior_simulation.py) persistió los terminales simulados de ambos recorridos. Al volver a entrar en cada bloque había ocho cierres y cero inicios nuevos. Los dos [informes](../fases/06_analisis_documentacion/Metricas/README.md#contabilidad-de-operaciones-al-reabrir-el-cierre) reprodujeron la contabilidad en memoria. Coincidieron 20 rankings y ocho órdenes finales. Cero modelos, autorizaciones o llamadas externas. El primer intento rechazó el identificador de prueba genérico. Se usó el identificador de desarrollo H31 solo como etiqueta sintética del ejemplo, sin su GT.

| Recorrido simulado | Texto y recuperación, por etapa | Paneles | Intentos de pregunta | Respuestas nuevas declaradas | Heredadas | OSM | VLM con retorno conservador |
|---|---:|---:|---:|---:|---:|---:|---:|
| Independiente | 20 | 12 | 16 | 12 | 0 | 4 | 4 |
| Con prefijos | 5 | 3 | 4 | 3 | 9 | 2 | 4 |

Los dos informes conservaron cuatro retornos conservadores visuales. Una alteración en memoria confirmó el recuento separado de un veto liberado y el rechazo de otro sin liberación. Un terminal sin reloj conservó la operación. Las nueve pruebas del módulo de tiempos incluyeron el tratamiento de bloques incompletos y antiguos sin trazas. No se infiere ahorro de cuota ni equivalencia de inferencias reales.

## Preparación cartográfica en su componente

16 de diciembre, 22:43 CET. Se trasladaron las seis herramientas de la [fase 2](../fases/02_cartografia_osm/README.md) al componente de preparación. Se retiraron sus enlaces y otros cuatro que apuntaban a dos auditorías de expansión, la calibración espacial y la cualificación del decodificador F5.3. Coincidieron nueve ayudas Python y el mensaje de uso del script de recorte, salvo el nombre de invocación. Se comprobó su sintaxis con `bash -n`. Las dos pruebas de edificios XML pasaron y el resultado de verificar las tres opciones de ampliación coincidió antes y después (`b8ab2cfbb2bbd0ae004ae99eaaff385c84ef1ac314d747d79931799fb5518d31`). No se descargó ni alteró cartografía.

## Cuadrículas de Madrid y herramientas de catálogo

16 de diciembre, 22:40 CET. Diez herramientas de la [fase 3](../fases/03_catalogo/README.md) pasan a Candidatos, Mapillary y Asociaciones. Se verificaron las diez ayudas y se sustituyeron las importaciones entre scripts por importaciones relativas de paquete. Los seis enlaces retirados apuntaban al nivel de fase anterior. Las copias históricas que importaban aquellos módulos conservan sus propios originales.

Con `config/madrid.yaml` y dos destinos temporales por resolución se obtuvo identidad byte a byte antes y después del traslado. La cuadrícula del área inicial contiene 1.115 celdas a 25 m (`a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11`) y 253 a 50 m (`ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa`). Se mantienen sin cambios el perfil ampliado de 1.671 candidatos, sus datos y los montajes de la aplicación.

## Herramientas de experimentos históricos

16 de diciembre, 22:35 CET. Se trasladaron 34 programas de DialogueVPR, siete de VLM, uno de CT2L y uno de rendimiento a la fase 5. Se comprobaron los consumidores, los perfiles y los índices de auditoría. Los [43 programas](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) conservaron sus funciones y la misma salida de `--help` al invocarlos por módulo. Seis herramientas de los pilotos DQ resuelven los modelos desde `Path.home()`. Se comprobó la misma ruta efectiva en PGX y se conservaron los identificadores, las revisiones y las huellas. Para la herramienta de auditoría flexible se usó Jinja2 3.1.2 con Pillow 12.2.0 y Tokenizers 0.22.2 en un entorno temporal sin red. Sin ejecución de pilotos, modelos ni acciones de autorización.

El servicio ordinario del puerto 8080 siguió activo. El índice y los dos recursos de la aplicación coincidieron con la compilación servida. Las cuatro comprobaciones HTTP devolvieron 200. No se promovió la revisión del cliente de campaña ni se reemplazó el backend que atendía las consultas.

## Permisos por sesión en el cliente factorial

16 de diciembre, 22:30 CET. La [propuesta de sesiones](FACTORIAL_SIMULATED_OBSERVER.md#permisos-individuales-en-un-bloque) mantiene el UUID al añadir los permisos y conserva la huella de todos ellos en el plan definitivo. El cliente rechazó permisos repetidos, ausentes y de otra sesión. El traspaso de preguntas comprobó también una respuesta recuperada sin el sobre efímero. Cinco pruebas de asignación y 26 de transporte, revisión y reanudación superadas.

La proyección local `3a13d17f18663ef4a6a42da500e9181446e2488ec48966f6360423a7033ec8ad` se reconstruyó dos veces. Con el catálogo de 1.671 candidatos, ocho de ocho UUID permanecieron al añadir las huellas de prueba y los ocho cambiaron al sustituir el canal. Para 50 descripciones **sintéticas** se validó únicamente la correspondencia de los 400 UUID. Cero casos oficiales, concesiones, respuestas e inferencias nuevas. Siguen pendientes la emisión por custodia y la ejecución consecutiva con liberaciones en PGX. La ventana V05 entregada al titular conserva su revisión y alcance anteriores.

## Archivo de programas históricos de DialogueVPR

16 de diciembre, 22:22 CET. El [sexto lote de limpieza](../fases/06_analisis_documentacion/Reproducibilidad/README.md#copias-de-herramientas-del-24-de-noviembre) se limitó a scripts de noviembre sin consumidores detectados en el conjunto conservado, los procesos del usuario, Atlas ni los montajes. La verificación partió del índice de duplicados y excluyó el árbol Git registrado y las fuentes de las cachés. El paquete `a8e5c3682f6c90625f0f6c33c1233bab5391ac3e7c6cb15fab9ca572a6dbd538` restituyó 900 rutas dos veces con idénticos SHA-256, tamaños, modos y fechas de modificación. La recuperación de las 2.412 cachés siguió pasando tras la retirada. Se mantuvieron intactas las evidencias de las consultas.

## Programas y configuraciones con pruebas asociadas

**16 de diciembre, 22:13 CET.** El segundo lote de programas de la noche traslada 56 archivos y actualiza 41 archivos de pruebas. Un traslado corresponde al catálogo, dos a integración, 52 a experimentación y uno a métricas. El [índice](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva el origen. Se contrastaron referencias de las pruebas, entregas anteriores y procesos del servicio. Coincidieron 35 interfaces de ayuda y los bytes de las 21 configuraciones. Las copias históricas conservan sus rutas internas y la [revisión de partida](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/b389c86add365f523d4d5d637bcbfda2b0c9fa27) permite recuperar las configuraciones.

Con el objeto FreeText del historial se conservaron los 307 casos recogibles. La carga diferida de DQ-DEV 6.69 permite recoger ocho más. De 33 casos seleccionados se verificaron 28, incluidos cinco de formato. Para dos hizo falta aportar el informe de integración visual anterior, SHA-256 `075445e1a2451379f00fe5754269aba96f21dcf790d9a9e755102a2c65461fd1`. Tres se omitieron por falta del paquete DQ-DEV 6.68. Dos fallaron por falta de los archivos históricos de DQ-DEV 6.16 y del registro D11.4.7. La identidad de las interfaces de los dos validadores se verificó aparte. No se recrearon decisiones humanas ni se utilizaron fondos reservados.

En la [revisión de panorámicas](../fases/05_experimentos/Calibraciones/README.md#panorámicas-de-calle) no se pudo acreditar una nueva posición de cámara. Se mantiene la propuesta de seis tomas delegadas.

## Arranque del bloque literal y entrega tras el diálogo

**16 de diciembre, 22:01 CET.** El cierre local de V07 y V08 incorpora la etapa visual después de E3. En los ensayos con vista ficticia y respuesta simulada se conservó la huella de los tres turnos y se reprodujo el Top-10 tras volver a leer la entrega. V08 incluye OSM regional con datos locales. Se verificaron los puestos originales de CT2L y el orden del refinamiento anterior al lote. El cierre rechaza una reserva abierta, la etapa equivocada y un cambio en el registro de respuestas.

En una copia aislada se detectó una dependencia del área piloto ausente en la entrega. El [arranque](../backend/atlas_api/main.py) usa el área del perfil ampliado en ese modo. Con un catálogo de 1.671 candidatos se abrieron FastAPI, los tres puertos de texto, recuperación y preguntas, el cálculo OSM literal y la interfaz de lote de hasta cuatro vistas. Se fijó la raíz de datos al proyecto local para representar sus montajes. Los inventarios fotográficos del ensayo estaban vacíos. Se cotejaron las actas de exterior, exclusiones y archivos de entorno sin consultar imágenes. Los cambios de máximo de vistas y sello del entorno se rechazaron.

El [ejecutor](../scripts/run_factorial_runtime.py) propuso ocho UUID distintos para una entrada de desarrollo con V05 primero. Al añadir una autoridad ficticia cambiaron las huellas de los planes y se conservaron los ocho UUID. Al sustituir el canal cambiaron los ocho UUID. Se usaron rutas temporales para los componentes inactivos. Sin autorizaciones reales ni reservas. Las dos generaciones locales de la entrega coinciden en 309 archivos y perfil `636b6a22f76751c0b579fe6e8ce20a05530ac4764a0c80071adfb95608de23cd`.

Se superaron 15 comprobaciones de cierre, tres de configuración y cuatro de la API ordinaria. A las 22:00:52 CET seguían activos cinco servicios de sistema y el personal. Los cuatro accesos HTTP devolvieron 200 y los dos recursos coincidieron en 1.286.223 bytes. Esta revisión no se ha instalado. Faltan la ejecución protegida, los permisos de las ramas posteriores y el enlace del bloque a sus operaciones reales.

## Programas trasladados por componente

**16 de diciembre, 21:48 CET.** Sobre el [inventario anterior](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) se cotejaron 240 entradas con el código, los consumidores locales conocidos, los servicios y los montajes. De las 146 sin referencia operativa directa detectada se aislaron 115 programas de Python. La opción `--help` coincidió byte a byte antes y después en 110. Se conservaron en su sitio tres con dependencias locales de cartografía, uno que necesita `mercantile` y una estación que intentó abrir en modo de escritura durante la comprobación restringida.

Los 110 traslados incluyen uno de cartografía, siete del catálogo, cinco de integración y 97 de experimentos. Se conservaron 17 programas sin cambiar bytes. Los otros 93 ajustan el directorio raíz o retiran la manipulación de rutas de importación y sus importaciones auxiliares. Se contrastaron los cuerpos de las funciones normalizando el directorio raíz. Se actualizaron los comandos y enlaces. El ensayo solo demuestra la interfaz de entrada. No se realizaron inferencias, descargas ni escrituras en las sesiones. Se conserva localmente el registro de las huellas en `.runtime/integracion-1612/programasO.json`.

## Transferencia y recuperación del lote visual

El 16 de diciembre se separó la preparación del lote del despacho en [la misma clase que usa la aplicación](../backend/atlas_api/dialogue_refinement_native.py). El [emisor](../scripts/pgx_session_supply.py) puede construir las entradas a partir de la selección cerrada y cotejar el plan. El [controlador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) enlaza el permiso de una sola etapa con la entrega de texto de la rama visual. La orden de V05 mantiene su alcance previo.

La comprobación local de entrega (evidencia local) usó cuatro archivos de bytes sintéticos, identidades simuladas y una proyección ficticia del supervisor. Se reconstruyeron 20 entradas para un plan de 194 archivos y una vista de 3.212 enlaces de montaje previstos. La validación rechazó la raíz temporal del sistema. Con el árbol de código en un temporal privado del proyecto, se interrumpió la copia antes del último archivo y se rechazó su sustitución. Al restituirlo se verificaron el mismo paquete y la orden de prueba. En el recorrido de E3, el registro llegó a `SETTLED` con una reserva visual y conservó el mismo archivo terminal al reabrir. No se montó la vista, no se inició ningún proceso de inferencia y no se emitieron permisos reales.

En [V03 con proyección simulada](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py), una pista positiva elevó al segundo candidato hasta la primera posición. Se comprobó `ct2l_rank=2`, se obtuvo el mismo Top-10 dos veces con una sola respuesta de prueba y se rechazó alterar la proyección tras el cierre. La selección de regresión (evidencia local) pasó 38 pruebas y nueve subpruebas. A las 21:40 CET los cinco servicios del sistema y la unidad del 8080 estaban activos. Las cuatro rutas HTTP respondían 200, con el índice, el JS y el CSS idénticos a la compilación servida.

Huella de la proyección local de 309 archivos `84216b186b91779938590d0b348418a3f521d796bcbf0783a4f77cf7630b1d1c`. Faltan la instalación y la verificación física. El contraste informó de cero llamadas al observador, cero sesiones protegidas nuevas y cero observaciones oficiales.

## Selección visual sin cobertura

El 16 de diciembre se comprobó el [recorrido local](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py) de V03 con la cartografía pública y un ranking sintético. Se comparó una descripción sin afirmación admisible con otra que identifica una fuente ornamental y una caché temporal sin fotos. En la segunda se repitió la selección de los 50 candidatos sin red. Se conservó el Top-10, sin inferencias, y se rechazaron tanto la ausencia de la referencia al inventario como una descarga añadida al informe. La prueba utiliza una caché vacía en lugar del inventario de 64 fotos bajo custodia. Falta acreditar su lectura en el recorrido exterior con las identidades reales.

La selección de 41 pruebas (evidencia local) de traspaso, refinamiento y reanudación pasó en 50,31 s. Se obtuvo dos veces el mismo paquete local. La proyección de 309 archivos cambió en el sello de configuración y las dos entradas del emisor y ejecutor. Huella del perfil `1b9482a63327ef38485ee6089d9a4b15e6fc379b530eae2c3915262ed3e6ecd2`. La revisión de V05 pendiente de autenticación permanece intacta.

El [estimador por variante](LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-reproducible-por-variante) reprodujo los seis totales anteriores para las tres cargas con los brazos separados o con ambos prefijos compartidos. La regresión dirigida (evidencia local) separó traspasos y llamadas. El [quinto lote de limpieza](../fases/06_analisis_documentacion/Reproducibilidad/README.md#cachés-históricas-recuperables-del-16-de-diciembre) retiró 2.412 cachés regenerables.

## Traslado de pruebas y procedencia de respuestas

**16 de diciembre, 21:03 CET.** Se ensayaron 112 traslados en una restauración privada de 2.305 rutas. La recogida aislada de pytest encontró los mismos 1.034 casos antes y después, tras corregir cinco importaciones entre pruebas. Coinciden los diez módulos que requieren contexto adicional para su recogida, nueve con archivos ausentes y uno que requiere una operación restringida en la copia de solo lectura. Este recuento no equivale a superar 1.034 pruebas.

La ejecución dirigida cubrió tres recorridos satisfactorios del perfil de desarrollo, las medidas de CT2L y el controlador flexible. Una comprobación requiere el runtime local de CLIP y se omitió. En el [piloto de respuestas asistidas](../fases/04_integracion_ia/DialogueVPR/tests/test_dq_assisted_answer.py) se detectó una divergencia histórica. El lector y el registro de respuestas importaban `DQAnswerProvenance`, ausente de la versión actual. Se recuperó solo el validador de la revisión `c524f4514a0718be86731f7263e1cb7277eab3b3` tras verificar la fuente. Las cuatro pruebas del piloto pasaron con rechazo de autoría humana indebida, uso de candidatos, GT y procedencia incompleta. La API pública mantiene la atestación humana obligatoria. Ninguna respuesta de prueba se atribuye al observador de B-11.

## Arranque común de la aplicación y el ejecutor

**16 de diciembre, 20:57 CET.** El [ejecutor general](../scripts/run_factorial_runtime.py) cambiaba tres puertos después de que la aplicación hubiera creado los trabajadores y preparado su admisión local. La [fábrica de FastAPI](../backend/atlas_api/main.py) recibe ahora el puerto PGX desde el inicio. En modo protegido el supervisor gestiona StageLease y los permisos. El historial local permanece en lectura y cualquier intento de preparar directamente una operación local falla antes del lanzamiento. El arranque ordinario conserva el mínimo visual anterior y su modo de admisión.

Se comprobó el ciclo de vida de FastAPI en un directorio efímero con el catálogo de 1.671 candidatos, inventarios fotográficos vacíos, proyección real CPU y puerto sin cliente. Se impidió crear el propietario local. Se comprobaron los tres destinos, el rechazo del perfil distinto de CPU y la salida limpia. Dos pruebas dirigidas de integración comprobaron el enlace y la detección de una sustitución. Otras cinco pasaron en la API ordinaria, incluido E0–E3 con dobles de prueba. Cero llamadas a modelos. El perfil `9460aa76ae2104b697181e8b7a01b4ff15cab92908f4a15e93a04f936fe1a728` se compuso dos veces con idéntico contenido, 309 archivos y cuatro diferencias respecto del corte anterior, incluida la identidad del perfil. Sin despliegue. El expediente V05 preparado para administración conserva su versión.

## Catálogo visual y reapertura de una solicitud

**16 de diciembre, 20:30–20:42 CET.** Al contrastar la [vista de desarrollo](PGX_ACTIVACION_OPERATIVA.md#preparación-del-lote-visual-y-reapertura) con el montaje visual del 6 de diciembre, solo coincidieron 82 de 174 rutas estáticas del plan tras normalizar el directorio de trabajo. Se descartó la reutilización directa de ese montaje. El traslado de la revisión inicial a otro directorio también invalidó la huella conjunta del entorno independiente porque sus rutas forman parte del contrato. Se recalculó para el destino tras verificar individualmente el intérprete, el auxiliar y los tres archivos de entorno.

Con dos composiciones idénticas del perfil `f7c5514f6e6e948fb278c4186698fe1749e97ae1416834106c16a6ca712ba442` se contrastaron el catálogo de los ocho casos (evidencia local) y la vista de cuatro entradas sintéticas (evidencia local). Se verificaron los 194 archivos del plan. Las cuatro supuestas fotografías contenían cadenas de prueba sin imagen. La composición independiente y el código integrado coinciden para 3.189 entradas estáticas. Tras añadir 20 archivos de prueba, el plan, la ruta reservada a la autorización y el control se obtuvieron 3.212 entradas. El montaje se validó en memoria, sin depositar el documento, autorizar, cargar pesos o ejecutar el modelo.

| Variantes | Borrador | Emisor | Operador | Ejecutor |
|---|---:|---:|---:|---:|
| V01 y V05 | 35 | 38 | 14 | 36 |
| V02 y V06 | 46 | 49 | 14 | 47 |
| V03 y V07 | 49 | 38 | 14 | 50 |
| V04 y V08 | 60 | 49 | 14 | 61 |

Cada cifra cuenta rutas de lectura solicitadas, sin acreditar su instalación. Los catálogos proyectados ocupan 2.704.495 bytes sin VLM y 4.055.854 con él. Se rechazaron diez alteraciones de entorno, revisión, configuración y destinos. Pasaron nueve casos de roles y recuperación de montajes (evidencia local) y 23 casos de traspaso y reapertura (evidencia local). La publicación del permiso, la cola de ejecución y el supervisor se sustituyeron por dobles de prueba. Se comprobaron la espera sin permiso, el bloqueo ante un permiso textual, la divergencia del plan y la reanudación condicionada. Sin llamadas al observador ni a modelos.

## Cierre sin afirmaciones visuales y esquema de extracción

**16 de diciembre, 20:18–20:28 CET.** Para el cálculo literal del [ejecutor](../scripts/pgx_development_session.py) se construyó una vista aislada con las 29 piezas de la galería y las once de cartografía regional. Nueve solo permiten lectura al propietario y tres superan los 4 MiB del procedimiento anterior. La nueva [preparación](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) verifica el origen, los 40.453.651 bytes del suplemento por huella y un máximo individual de 24 MiB. Se comprobó la lista de argumentos solicitados a systemd. En este ensayo se sustituyeron el propietario y el montaje por una copia bajo el usuario de desarrollo en un directorio temporal privado.

La primera prueba aislada con 308 archivos de programa y configuración pasó V03 y falló V02 y V04. La traza identificó el [esquema F5](../schemas/f5_geographic_extraction_set.schema.json) disponible en el repositorio y ausente en la entrega. Se incorporó su ruta y su SHA-256 al compositor y al verificador. Se reprodujo dos veces el perfil `f03b7d72dbd37b25f2517ce3a878d6f2bd7af7eafaad0920d885fd17e2c43eff` con 309 archivos y se rechazaron seis alteraciones de ruta, contenido o huella. Los 307 archivos del paquete administrativo anterior de V05 siguen verificándose.

| Vista de prueba | Alcance del cierre local | Tiempo |
|---|---|---:|
| E0 (evidencia local) | V02, V03 y V04 | 21,35 s |
| E3 (evidencia local) | V06, V07 y V08 con tres respuestas sintéticas | 22,01 s |

Los seis casos usan un orden sintético sobre los identificadores de Madrid. La reserva de 50 incluye las dos regiones. En los cuatro casos OSM se recalculó la geometría y cambió el orden. En los cuatro casos con VLM el testimonio carecía de afirmaciones visuales admisibles. Se preservó el orden de entrada a esa etapa, incluidos los cambios de OSM. No hubo inferencia, adquisición de fotos, autorización, alta de observador ni red. Son tiempos de pruebas, excluidos de la proyección de campaña.

Pasaron los 20 casos de cierre y reapertura (evidencia local), incluidos 16 intentos de sustitución por cada variante visual, y nueve casos de aislamiento de roles y recuperación de montajes (evidencia local). Las solicitudes de VLM con vistas requieren todavía su propio permiso y cierre acreditado. Falta ejecutar el perfil en la vista real de los servicios.

## Conservación de tres simulaciones factoriales

El 16 de diciembre a las 20:17 CET se verificaron las tres ampliaciones de desarrollo del 12 y 13 de diciembre. Las tres prohibían despachos y conservaban cero autorizaciones. Cada una tenía 692 copias de Python recuperables del mismo archivo previo. Se excluyeron los perfiles con 96, 96 y 94 ficheros, las listas de 161, 161 y 140 módulos cargados, las fuentes empaquetadas en los ensayos y las referencias de los programas conservados. Se revisaron las unidades de servicio, el contenedor del 8080, los procesos propios y los montajes.

Se hicieron dos restauraciones por serie y un ensayo separado de la [receta de recuperación](../fases/06_analisis_documentacion/Reproducibilidad/README.md#copias-factoriales-del-12-y-13-de-diciembre). La recogida de 311, 311 y 16 pruebas conservó los nombres y el orden en la copia original, la versión reducida aislada y el árbol resultante. Se normalizaron solo los dos parámetros de `session_id` generados con `uuid4()` en la prueba de sustitución de recibos. Se comprobó la selección de los casos sin ejecutar sus modelos ni atribuirles resultados nuevos. El balance (evidencia local) descontando la lista comprimida asciende a 18.579.456 bytes asignados y 2.075 entradas menos.

## Verificación de las herramientas históricas de la fase 5

**16 de diciembre de 2026, 20:03–20:08 CET.** A partir de las 279 entradas de `scripts` pendientes de recalificación, se estudiaron 31 utilidades. Se dejaron en su ruta dos ligadas a la ejecución de modelos. Para las demás se cotejaron las referencias actuales, los manifiestos de las entregas accesibles, las unidades de Atlas y los montajes del 8080. También se revisaron las entradas de automatización históricas accesibles de desarrollo. Las referencias de cinco programas en la auditoría de PR se conservaron como identificadores históricos. No se abrió la entrega restringida V04 ni se cambiaron sus archivos.

El [lote de 29 programas](../fases/06_analisis_documentacion/Reproducibilidad/README.md#programas-de-experimentos-de-la-fase-5) se probó inicialmente sobre una restauración. Se verificaron los cuerpos de las funciones, las clases y las condiciones de entrada mediante el árbol sintáctico. Once archivos conservaron también todos sus bytes. Los otros 18 prescinden de la inserción manual de la raíz en los imports. Las 29 ayudas de la rama anterior y las nuevas coinciden byte a byte. Se comprobó la igualdad de las fuentes aplicadas con la copia ensayada. Pasaron 14 pruebas (evidencia local) de aislamiento H26–H37, acceso a referencias y selección sintética. No se ejecutaron los procesos de anotación o congelación sobre datos científicos.

El registro de 1.797 filas comprueba 406 movimientos acumulados. Permanecen 1.356 rutas generales y hay 628 entradas bajo `fases`. Sigue pendiente revisar el resto de dependencias, en particular las interfaces dinámicas y los perfiles instalados.

## Geometría literal y preparación del lote visual

**16 de diciembre de 2026, 19:45–20:01 CET.** Al recorrer el código efectivo se comprobó que la sesión literal usa [reglas de extracción](../backend/atlas_api/dialogue_literal_refinement.py) sin invocar F5.3. También faltaba conectar los puertos de refinamiento del [ejecutor de sesiones](../scripts/pgx_development_session.py). La primera preparación de un lote señaló que faltaba `qwen_vl_gb10_ats_gate.py` en la entrega. Se incluyó en el perfil. Se preservó el paquete anterior de V05.

| Prueba | Resultado y alcance |
|---|---|
| Geometría regional (evidencia local) | Orden inicial obtenido clasificando los 1.671 identificadores por su huella. La reserva sintética de 50 incluyó Centro y Retiro. Con la frase «Estoy dentro de un parque.» cambiaron 48 posiciones. Cálculo de 4,929 s y reconstrucción de 5,057 s con las mismas puntuaciones y Top-10. Cero llamadas a modelos. |
| Comprobación de activos (evidencia local) | Los 11 archivos suplementarios de OSM ocuparon 40.453.651 bytes. El índice de Qwen3-VL conservó la huella `520b2e05…`. De los cinco archivos del entorno visual independiente coincidieron tres con el antecedente H33. Cambiaron el auxiliar y el intérprete. La instalación de Ubuntu 3.12.3-1ubuntu0.18 pasó `dpkg -V python3.12-minimal`. Conservar el sello anterior y comprobar el nuevo en destino. |
| Paquete visual (evidencia local) | Se alimentó el empaquetador con cuatro secuencias de bytes sintéticas. Los 20 archivos de vista quedaron ligados al plan de 194 archivos. Dos aperturas produjeron la misma propuesta privada de una etapa antes del permiso. Sin fotografías, pesos, inferencia ni prueba de calidad visual. |
| Reaperturas (evidencia local) | Dos composiciones idénticas del perfil `5c4d165793819eb7617fd5c0e2932aaf90f0d43fa38f33ab45a5defdec2921eb` de 308 archivos. Con los puertos conectados, V02, V04, V06 y V08 llegaron de nuevo a la espera de Qwen y conservaron su plan al reabrir. No se instaló el perfil. |
| [Pruebas dirigidas](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py) | 107 casos y nueve subpruebas de suministro, transporte, registro y montajes. Incluyen 36 sustituciones rechazadas en cuatro variantes. Después se añadió un caso de 10,87 s que recorre el adaptador de sesiones y la reconstrucción en CPU sobre la cartografía local. |

Para repetir la prueba geométrica en el entorno de CPU con los activos de octubre, ejecutar `python -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py -k local_literal_osm_end_to_end`. Se omite si la cartografía está ausente. El caso usa una descripción y una clasificación artificiales. No clasifica escenas del piloto ni estima precisión.

A las 19:58 CET, cinco servicios (evidencia local) de sistema de Atlas en ejecución, cero ajustes transitorios de sesión y servicio personal activo. Portada, salud, disponibilidad y preparación en el 8080 respondieron HTTP 200. Dos recursos estáticos (evidencia local), 1.286.223 bytes en total, coincidieron por contenido. Sin nuevas llamadas del observador acreditadas en este tramo.

## Regresión de la integración y costes de los cierres de E0

**16 de diciembre de 2026, 19:27–19:42 CET.** Restauración del incremento de 2.305 fuentes en un directorio nuevo, comprobación estructural y creación sin red del entorno de 44 paquetes. [Procedimiento](../fases/06_analisis_documentacion/Reproducibilidad/README.md#instalación-y-regresión-dirigida). Se contrastaron los identificadores de prueba en los tres informes XML.

| Paso | Superadas en el paso | Subpruebas | Fallos pendientes | Omisiones pendientes |
| --- | ---: | ---: | ---: | ---: |
| Selección CPU, 76,19 s | 3.260 | 269 | 5 | 32 |
| Solo los cinco casos AF_UNIX, 0,57 s | 5 | 0 | 0 | 32 |
| Solo los tres casos de geometría, 0,39 s | 3 | 0 | 0 | 29 |

Resultado acumulado (evidencia local) de 3.268 pruebas y 269 subpruebas superadas. La longitud del directorio de temporales impedía crear el socket Unix. Se acortó la ruta de prueba sin tocar el transporte. Para la última tanda bastaron cuatro archivos adicionales, los manifiestos de catálogo, visual y embeddings y la procedencia de PMTiles. La selección de galería ya figuraba en la copia. Las omisiones restantes requieren material histórico ausente. El alcance es el de la selección CPU documentada.

Se verificaron dos restauraciones de [tres conjuntos redundantes](../fases/06_analisis_documentacion/Reproducibilidad/README.md#recuperación-de-las-simulaciones-del-12-de-diciembre) y se comprobó la misma colección de ocho casos de paridad antes, en una copia reducida y tras la retirada. Se ensayó también el comando publicado en un destino vacío. Inventario a las 19:41 (evidencia local) de 369.699 entradas, 44.394.767.707 bytes lógicos y 43.847.135.232 asignados. Los tres lotes de archivo redujeron por sí mismos 11.275 entradas y liberaron 171.552.768 bytes asignados, sin incluir bloques de directorios. La variación observada en el árbol completo fue de 11.231 entradas menos desde las 380.930 iniciales.

[Análisis de los cierres protegidos](LATENCIA_Y_RESIDENCIA_1312.md#desglose-protegido-de-e0-del-16-de-diciembre). Se usaron los dos expedientes existentes. El cotejo no requirió inferencias, consumo de cuota ni acceso al contenido de los paneles.

## Apertura y traspaso de las ocho variantes

**16 de diciembre de 2026, 19:10–19:26 CET.** Dos composiciones idénticas del [perfil de integración](../fases/04_integracion_ia/Infraestructura/perfil_exterior_pgx.py) dieron `be5a4c50ac3599fa6ead36af3b7789e2f148ee53441665c76fd148c5773c3122`, con 307 archivos en la vista y ocho fuentes modificadas respecto al candidato de cierre de CT2L. Sin promoción. Las entradas nativas y las reglas de puntuación de los modelos permanecen congeladas.

Se abrió una sesión privada de desarrollo por variante con puerto sin cliente de despacho. Se comparó el identificador de sesión antes y después de incluir la identidad de la autoridad de prueba. Tras reabrir el estado, el paquete de Qwen coincidía con su reconstrucción y el emisor no tenía reservas. Los perfiles de refinamiento se declararon para comprobar la planificación sin invocar los puertos. El validador rechazó situar el destino de montaje bajo la raíz de temporales del sistema. Con el directorio efímero bajo `.runtime` aceptó las ocho vistas sin modificar el control.

Por separado se interrumpió el [suministro](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_session_supply.py) después de reservar el traspaso y se reabrió dos veces con cada una de las ocho variantes. Entradas y terminales de modelos simulados, registro de reservas y captura de la petición de refinamiento ejercitados localmente. Tres cierres en cada rama sin diálogo y 21 en cada rama con tres preguntas admitidas al primer intento. V01 y V05 conservaron su salida de diez. Las otras seis conservaron la reserva, la huella de la petición y la propuesta del primer refinador. Se rechazaron el cambio de autoridad, el plan sustituido y la modificación del resultado persistido. Cero llamadas de inferencia, cero respuestas del observador, cero permisos de host.

Las 230 pruebas y nueve subpruebas de suministro, revisión, transporte, registro, trayectoria, ventana y adaptador factorial pasaron en 54,38 s. El [procedimiento](PGX_ACTIVACION_OPERATIVA.md#traspaso-al-primer-refinador) mantiene pendientes la calificación en los servicios reales y la segunda autorización de las ramas con ambos refinadores.

Las 29 guías cumplen la estructura de 21 apartados. La comprobación de las 18 reordenadas conservó las líneas de contenido y los enlaces de origen, además de los nueve diagramas Mermaid de la revisión. El verificador de estructura registró 1.797 filas de propiedad, 377 traslados y 1.385 rutas generales.

## Consumo de Madrid y contabilidad de preguntas

**16 de diciembre de 2026, 18:57–19:09 CET.** El expediente nativo de recuperación enlaza el recibo de Qwen, el plan, la identidad de DQ56, el trabajador CPU y los 29 enlaces del [perfil de Madrid](../fases/03_catalogo/README.md#consumo-en-desarrollo-protegido). En el único pase se comprobó la matriz de 1.671 × 768. Los 1.671 identificadores son distintos, las similitudes finitas y decrecientes en sentido amplio, la reserva de 50 y la cabecera de diez son prefijos exactos. El veto de cierre mantiene la salida excluida. En el puerto 8080 coincidieron 24 solicitudes HTTP 206. No se cambió la configuración del backend.

El [contraste de preguntas de desarrollo](../fases/05_experimentos/DialogueVPR/README.md#autoría-en-la-aplicación-ordinaria) se hizo sin nuevos envíos. No modifica la admisión del piloto ni la cuota. El control de cierre del supervisor se contrastó con 1.728 recorridos posibles de aceptación, rechazo y recuperación. Las 114 pruebas dirigidas de trayectoria, retirada y recuperación pasaron. Falta su validación física.

A las 18:55 se verificó en el remoto el [segundo respaldo](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d509fdb2d63b329ae274a7c8dd81b0a2632ee192) con árbol `7113757c4e992626a0a94d53ccfbb4b2d3dccc78` y 211 pruebas superadas en la copia pública. El respaldo es de desarrollo y no implica congelación.

## Comparación de entradas iniciales y cobertura digital

**16 de diciembre de 2026, 18:45–18:51 CET.** [Contraste retrospectivo](LATENCIA_Y_RESIDENCIA_1312.md#comparación-de-contenido-y-solicitudes-de-e0) en los mismos 27 pares de desarrollo. Las dos huellas de entrada cambiaron en todos los pares. Contenidos, rankings y tokens nativos coincidieron. Las ocho ramas simuladas volvieron a superar el contraste con controles de procedencia más estrictos. Sin inferencias adicionales.

En [calibración](../fases/05_experimentos/Calibraciones/README.md#cobertura-de-cámaras-municipales) se cotejaron 357 posiciones del [Ayuntamiento de Madrid](https://datos.madrid.es/dataset/202088-0-trafico-camaras). Centro contiene 15 posiciones nominales y Retiro dos. Incluso omitiendo los márgenes de error, el segundo grupo no cubre los tres estratos. Solo se trataron metadatos. Cero cámaras acreditadas y 34 pruebas de recepción y geometría superadas.

Se ha [archivado el entorno temporal de CPU](../fases/06_analisis_documentacion/Reproducibilidad/README.md#entorno-histórico-de-la-revisión-del-6-de-diciembre) de la revisión del día 6 tras dos verificaciones independientes de restauración. Se mantienen los fallos históricos y los ficheros de versiones.

## Recuperación de E0 tras el cierre de Qwen

**16 de diciembre de 2026, 18:26–18:29 CET.** Sesión de desarrollo V05, perfil `241b36f0e02a5d361a0d6ee203417beb19595cffd8ec62a6ae5c2fe358611376`. Se comprobó el manifiesto con su permiso, cada despacho derivado y su operación nativa. El sello de cada terminal concuerda con la decisión y el recibo de liberación. La medición de memoria es el máximo de `memory.current` muestreado en el grupo, sin atribuirle el pico total del dispositivo.

| Observación | Qwen textual E0 | CrossText2Loc E0 |
|---|---|---|
| Ejecución | 52 tokens, 9,954 s de generación, 1,205 s entre sincronización e inicio del cierre | Un pase CPU en 5,737 s de proceso. Preparación 5,483 s, carga 0,038 s, codificación y liberación 0,204 s, ordenación y persistencia 0,012 s |
| Control | 27 muestras válidas, máximo 1.776.545.792 B | Siete válidas, máximo 354.119.680 B. Octava muestra con `memory_telemetry_unavailable` al leer `memory.swap.current` |
| Terminal | `SUCCEEDED` con política conforme | `STOPPED_MEMORY` con veto conservado, salida del proceso 0, sin OOM ni agotamiento del plazo |

La huella de la salida de CT2L concuerda con su recibo y con la operación. Hay 1.671 candidatos únicos y los prefijos de 50 y 10 coinciden. El terminal carece de ranking admisible. Ambos grupos se retiraron. El productor terminó automáticamente, sin reserva en curso. El máximo PSI de memoria avg10 observado fue cero en las muestras disponibles. La ventana principal de Codex marcaba el 81 % restante en los dos controles. Hubo cero intentos, consumos y respuestas. No se consultaron posiciones reales. Este segundo expediente acredita una generación textual admitida, sin acreditar la trayectoria V05 ni una ronda de B-11.

## Contraste factorial con y sin reutilización

**16 de diciembre de 2026, 18:41 CET.** [Prueba de integración](../fases/05_experimentos/Evaluacion_factorial/tests/factorial_long_recovery.py) en la copia de desarrollo `3e02b7ad94e9578bd6ecab31369af093b599a6cb6707bcb7bef121b80577334d`, con 99 fuentes de ejecución, 36 compartidas y despacho deshabilitado. Dos recorridos de ocho variantes sobre 256 candidatos sintéticos. Se reabrieron las ocho salidas de cada recorrido. En las 20 posiciones lógicas coincidieron consultas, resultados ordenados con puntuaciones y reservas. También coincidieron historial de turnos, orden final, Top-10 y resultados de los refinadores.

| Recuento simulado por bloque | Separado | Con prefijos |
|---|---:|---:|
| Pares nuevos de texto y recuperación | 20 | 5 |
| Paneles y preguntas admitidas por tipo | 12 | 3 |
| Intentos de pregunta, incluidos rechazos | 16 | 4 |
| Revisiones y respuestas nuevas por tipo | 12 | 3 |
| Respuestas heredadas | 0 | 9 |
| OSM y VLM nuevos | 4 y 4 | 2 y 4 |
| Reaperturas | 32 | 14 |
| Tiempo local de una pasada | 11,321 s | 5,298 s |
| Bytes lógicos persistidos | 4.255.507 | 4.206.779 |

El [lector de trazas](../fases/06_analisis_documentacion/latencia_factorial.py) distingue las operaciones originales y proyectadas. Se rechazaron nueve alteraciones, entre ellas un sello distinto, coste ficticio, atribución de una respuesta heredada como generación, registro de intento inválido y duplicación de un identificador de VLM. Resultado local `18bebc8d…`. El perfil evita los canales de inferencia. Cero llamadas de modelos y cero autorizaciones. No se ensayó la reutilización entre V01 y V05, que arrancan por separado. Faltan latencias, picos de memoria, almacenamiento y recibos del observador bajo los perfiles protegidos. Los tiempos de software no permiten extrapolar la duración de la campaña.

## Qwen E0 con generación y veto de cierre

**16 de diciembre de 2026, 18:14–18:18 CET.** Desarrollo de Centro. Entrega `89d81a5f…`, observador `de661c83…`, lanzador con 762 archivos de la proyección comprobada. Se validaron configuración, vistas, memoria y PSI en la unidad de servicio. El emisor asignó una operación real. Se comprobaron el permiso de sesión, la identidad de despacho y los sellos de reserva, terminal y liberación. La sonda de cuota con la cuenta separada devolvió el 81 % restante en la ventana principal al inicio y al final. No hubo intento, concesión de pregunta ni respuesta de Codex.

| Dato del intento | Observación |
|---|---|
| Qwen textual E0 | Una generación, 52 tokens de salida, 10,185 s de generación y 0,250 s de carga declarada por el worker. Sin indicio de truncamiento |
| Control de memoria | 25 muestras, sin veto de MemoryGuard. PSI de memoria avg10 en cero al cierre |
| Transición | En la penúltima lectura había dos contextos, 170 y 415 MiB, descriptores propios y GPU al 93 %. La última registró un contexto de 170 MiB, GPU al 1 %, bus al 0 % y ningún modelo Ollama |
| Liberación | Retorno cero de `cudaDeviceReset` en 103,09 ms. Última muestra 51,19 ms después. Terminal `FAILED`, motivo `foreign_cuda_or_ollama`. Cgroup retirado y liberación de CUDA, worker y StageLease acreditada |
| Cadena | Emisor cerrado con veto. Cero salidas admitidas, rankings, paneles e intercambios. Se conservó la salida bruta en custodia, fuera del flujo de CT2L |

El porcentaje agregado de GPU no permite atribuir actividad a un proceso concreto. La hipótesis de que la lectura conserve actividad anterior al cierre se somete a una nueva prueba. En esta sesión no hubo una segunda lectura admisible antes del veto. El [antecedente de DQ](MEMORYGUARD_GB10_AUDIT.md#salida-de-dq-durante-el-muestreo-de-la-gpu) tenía otro protocolo de salida.

El productor de revisión siguió esperando tras terminar el ejecutor y el emisor. Se verificaron identidad, PID, unidad transitoria, permiso, estado de los dos roles, único proceso, vacío de salida y recibo de liberación antes de terminar ese productor. La ventana restituyó los dos canales. Se preservó el terminal de veto y se comprobó la segunda lectura de cuota a las 18:18:33 CET.

**Controles locales.** 65 pruebas de concesión, retirada, suministro y sesión. Tras el diagnóstico, 118 pruebas dirigidas de trayectoria, ventana de GPU, montaje y suministro. Las selecciones comparten casos. El perfil sucesor solo cambia tres fuentes y su manifiesto. El arranque de sus cinco interfaces de línea de órdenes y la comprobación de v11 se hicieron sin ejecutar modelos.

## Sonda del lanzador en la unidad de sistema

**16 de diciembre, 17:53 CET.** Se cotejó el expediente con la retirada de la tercera reserva de E0, sin terminal ni arranque del trabajador y con todos los roles terminados. Se leyó la marca de operaciones. El procedimiento administrativo comprueba las dos marcas antes de emitir las actas de sonda. La cuenta de trabajo carece de lectura directa de concesiones.

| Aislamiento de desarrollo | Resultado | Tiempo | PSI |
|---|---|---:|---|
| Submontajes de biblioteca y cgroup | Rechazo esperado | 6,943 s | Disponible |
| Proyección corregida de 3.111 entradas | Admitida | 7,164 s | Disponible |

Sin ajustes temporales en lanzador y supervisor. Cinco unidades activas, StageLease libre y cuatro respuestas HTTP 200 en el frontal. Las duraciones corresponden al preflight. Mantener las estimaciones previas de 128,25 y 39,70 horas hasta medir suficientes operaciones protegidas.

## Redistribución física y reanudación de E0

**16 de diciembre de 2026, Madrid.** Comprobación técnica en desarrollo sobre `76a29c0f44285443eac47ca37a58c8c9b7d54c79` y cambios locales. Se recuperaron las 2.326 fuentes iniciales a partir del índice anterior (evidencia local). La [guía del corte](../fases/06_analisis_documentacion/Reproducibilidad/README.md) detalla las rutas, dependencias bloqueadas, conteos y recuperación en un destino vacío. El índice nuevo (evidencia local) vincula las fuentes y el balance local (evidencia local).

| Comprobación | Resultado observado |
|---|---|
| Restauración e inventario | 2.305 rutas verificadas por SHA-256, modo y destino. El CSV cubre los seis directorios y los movimientos entre fases. Coinciden las ayudas de los 60 programas trasladados. |
| Instalación sin activos | Python 3.12.3, 44 paquetes de ruedas locales, `uv pip check` correcto. Selección de 148 entradas en 145 archivos. 3.211 pruebas y 269 subpruebas superadas, 32 omitidas. |
| Con siete activos locales cotejados | 3.214 pruebas y 269 subpruebas superadas, 29 omitidas. Se recuperan tres controles cartográficos. |
| Frontal y composición | Node 24.15.0, `npm ci --offline --ignore-scripts --no-fund --no-audit`, `npm test` y `npm run build`. 75 pruebas y una omisión sin el mapa, 76 superadas con él. Vite avisa del tamaño de los paquetes. Siete configuraciones de Compose validadas sin levantar contenedores. |
| Ejecutor | Se reconstruyó el candidato de desarrollo con 36 entradas compartidas y 99 archivos. 18 pruebas de integración, ocho combinaciones simuladas, cero autorizaciones emitidas, llamadas nativas, ejecuciones protegidas o accesos al GT. |
| Catálogo y servicios | `python3 -IB fases/03_catalogo/verificar_activos_madrid.py --local` comprobó 1.726 archivos. La autorización de migración sigue desactivada. Cinco servicios Atlas en marcha, unidad de usuario de 8080 activa, portada, salud, disponibilidad y actividad HTTP 200. |

La regresión es dirigida. Las 29 omisiones comunes corresponden a tres casos de DQ6, once de DQ36, dos de artefactos v4, cinco de historiales de desarrollo H27/H28, una de H26, tres del calendario geográfico y cuatro de su esquema de referencias. El lector compartido distingue entre un archivo ausente y un archivo inválido. Se conservan las comprobaciones históricas que requieren sus expedientes originales.

**Colección histórica.** Al ejecutar por separado los archivos trasladados se observaron siete errores de importación dependientes del orden. Después de importar explícitamente desde `tests` se comprobaron nueve archivos de forma aislada, con 88 pruebas superadas y ocho omisiones incluidas también en la selección general. El [grupo y su dependencia Git](../fases/06_analisis_documentacion/Reproducibilidad/README.md#comprobación-independiente-de-las-pruebas-trasladadas) solo utilizan una copia temporal del contrato histórico.

La colección de `tests` y `fases` en una restauración sin expedientes locales, con el objeto Git verificado, restringió las lecturas a la copia y el intérprete, y bloqueó conexiones y subprocesos. El número de módulos con errores descendió de 29 a 25. Ningún módulo que se recogía antes dejó de hacerlo. Permanecen 23 con dependencias de expedientes temporales y dos con dependencias de configuración o ejecución ausentes. Este diagnóstico deja abierta la colección histórica completa. No se ejecutó esa batería global.

**Incidencias reproducidas y corregidas.** La [prueba del cliente](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_supervisor_client.py) fallaba en tres casos al exceder el límite del socket Unix al crecer el nombre del directorio de pytest. Se reprodujo el caso con una base larga y un directorio temporal independiente por socket. En el [orquestador de desarrollo](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) se detectó una interrupción posible después de la primera marca de retirada. Once [pruebas locales](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py) comprueban orden, identidad del acta, causa, ausencia de arranque, validación previa y repetición sin doble emisión. Se utilizó el método real de retirada de `SessionIssuer` sobre un libro sintético y directorios temporales. Se simularon únicamente los canales, la validación del expediente externo y la frontera con el proceso emisor. El grupo de retirada, registro operativo y suministro superó 41 pruebas y nueve subpruebas. El paquete administrativo fijado y las unidades en ejecución se conservaron.

**NDEV.** Dos pruebas fallaban antes y después de cambiar la ruta del documento. Los árboles de fuentes locales `dq-flex-es-spatial-validator-01/source`, `dq-flex-es-stop-multivisual-c2/source` y `dq-flex-batch-development/source` de `.runtime` contienen las mismas plantillas bloqueadas. Se comprobaron los requisitos `718690f4c1823565b724cb52888669a82d6c292ecc7ebc87fc90d47f77862de8`, la petición sin aprobar `6c5198d6d5ec454053d2c1b26f7825c26f83d7ee11f8df967c9ed7c9b453f445` y el protocolo `eb5661a4e96edfc205cd1623bc6d56c5f1182ea9ae7144a4122eeb7b5cb4384a`. Tras la recuperación, cinco pruebas superadas y elegibilidad 0/6.

**Alcance científico.** Se preservan las tres reservas fallidas de Centro. La [conciliación de la tercera](PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro) requiere una terminal de administración autenticada. El horario del trabajo autónomo llega hasta el 17 de diciembre a las 14:00 CET. No se extendieron permisos del observador. Continúan pendientes las acreditaciones físicas y la revisión independiente.

## Reservas nativas de Centro en desarrollo

**16 de diciembre de 2026, CET.** Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` más cambios locales. Caso de desarrollo autorizado, sin acceso al GT del recorrido. [Perfiles y separación de roles](PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro). Se usa el libro de la sesión para distinguir una reserva de un trabajo iniciado y de una entrega liberada.

| Hora | Comprobación en PGX |
|---|---|
| 12:21 | El titular ejecutó la primera actualización (evidencia local). Se vinculó una V05 con el permiso compuesto y la ventana de coexistencia. La primera verificación del observador terminó en `OBSERVER_BUDGET_UNVERIFIED`. |
| 12:25:36 | Una nueva lectura previa verificó el 85 % disponible de `codex/primary`. Sin otra ventana informada. Se mantuvo la concesión original para tres respuestas como máximo hasta las 15:52:11. No se imputa la diferencia respecto al 89 % anterior a esta intervención. |
| 12:26:05 | Primera reserva nativa de Qwen E0. La preparación había creado prematuramente los directorios vacíos que el supervisor exige ausentes. Se corrigió el [materializador](../scripts/pgx_materialize_operation_mount.py) y se comprobó el rechazo incluso si un destino previo está vacío. El emisor retiró la reserva a las 13:17:07 sin arranque nativo. |
| 13:17:19 y 13:17:50 | Supervisor actualizado y segunda reserva. Se reutilizó por error un catálogo intermedio con 117 orígenes Qwen de una revisión sin instalar. Se corrigieron también 118 orígenes CT2L y 104 DQ. La retirada de las 13:23:47 confirmó ausencia de ejecución. |
| 13:23:54 y 13:24:25 | Tercera sesión y reserva con los orígenes cotejados sobre el árbol activo. A las 13:25:10, `WORKER_INTERRUPTED` durante la admisión de Qwen E0. Sin ranking, panel, turno ni recibo del observador. El cierre del cliente no equivale a un terminal del supervisor. |

**Cierre de la ventana.** El tercer expediente registró la salida de los tres procesos a las 13:52:02 CET. Comprobación de servicios y registros (evidencia local). El emisor terminó con código 0, el productor y el ejecutor con código 1. El código de salida del emisor también cubre una ventana agotada. Cero terminales nativos y ninguna reclamación de StageLease por las tres operaciones. La comprobación desde el operador no da acceso a los archivos privados de concesiones. La revocación de la tercera reserva y la restitución de los canales requieren autenticación administrativa.

**Contrastes sin despacho.** La ventana física (evidencia local) admitió un contexto de 170 MiB con uso instantáneo del 0 %. Las tres sondas del trabajador (evidencia local) pasaron con 3.111, 169 y 3.108 entradas de Qwen, CT2L y DQ. Una unidad de usuario no pudo aplicar todo el perfil de privilegios del servicio. En espacios privados bajo UID 1000 (evidencia local) se reprodujo el error 22 en las líneas 262 y 276 del trabajador al introducir por separado los dos submontajes. Con ambas condiciones corregidas se verificaron las 3.111 entradas en 7,231 s. Se mantuvieron PSI y la sonda de aislamiento. Cero órdenes de modelo. Es una reproducción de condiciones de fallo. La atribución del fallo del servicio requiere la sonda de sistema.

**Controles del suministro.** V01–V05 (evidencia local) recuperaron el plan inicial con el intérprete instalado sin conectar el despacho. Las pruebas de entrega (evidencia local) incluyen recuperación de los controles sin diálogo y una revisión Q1 con autoridad temporal de prueba. Se contrastaron paneles de cero (evidencia local) y una vista (evidencia local) en preparación aislada. El segundo usa una ordenación de control. La relectura del historial ordinario (evidencia local) cotejó cuatro rankings, tres paneles y la entrega y rechazó seis alteraciones. Los recibos reconstruidos para la prueba carecen de valor experimental.

**Piloto y calibración.** Se cotejaron las 17 liberaciones de Centro-placa (evidencia local). Q1 y Q3 fueron propias y Q2 seleccionada tras dos descartes. La serie histórica mantiene las tres actualizaciones posteriores a respuesta. Los 36 turnos previstos (evidencia local) incluyen los bloqueados en el denominador. La alternativa de toma exterior (evidencia local) mejora la geometría de dos apoyos casi alineados en Retiro. La separación de puntos de apoyo nunca se usa como prueba de posición de cámara. Pendientes la devolución independiente, la admisión de dos expedientes y seis posiciones medidas.

**Repetibilidad sin reutilización.** El [cotejo de 33 expedientes ordinarios](LATENCIA_Y_RESIDENCIA_1312.md#repetibilidad-de-los-rankings-ordinarios-de-desarrollo) encontró 27 coincidencias completas de ranking E0, seis de E1 y una de E2 por igualdad de literal y etapa disponible. Cero pares en E3. Conservar los estados íntegros, los dos grupos de diálogo y las diferencias de política. No hay un bloque protegido comparable.

**Regresión dirigida desde una copia nueva.** La reconstrucción de 2.326 rutas (evidencia local) verificó el incremento, rechazó tres corrupciones y ejecutó 411 pruebas y nueve subpruebas de Atlas, el adaptador y los controles relacionados. Se añadieron 33 pruebas y dos subpruebas de contratos HTTP, módulos trasladados y archivo. Las 14 omisiones corresponden a tres comprobaciones DQ6 y once DQ36 que requieren actas históricas ausentes. Incluye la sonda de aislamiento real sin inferencia y la restitución de montajes ante un fallo simulado del reinicio. El ensayo del relevo de sistema pendiente no se acredita mediante estas pruebas.

**Límite experimental.** El tiempo entre reserva y parada mide espera y preflight. Excluirlo de las medidas de inferencia. Mantener las [estimaciones previas](LATENCIA_Y_RESIDENCIA_1312.md#estimación-del-15-de-diciembre-con-las-operaciones-de-pgx) hasta completar el bloque pareado. El [control B-11](FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente) requiere además refinamiento y conciliación independiente.

## Controlador exterior y suministro nativo en PGX

**16 de diciembre de 2026, horas CET.** Base Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales. Desarrollo exclusivo. Perfil instalado `de661c833ee885ed98efedd0ce1b6fdff52ce26e080d8ff575e3ab70ce1cd986`. [Procedimiento y retirada](PGX_ACTIVACION_OPERATIVA.md#fuentes-posteriores-a-la-instalación). No se repitió la prueba del observador.

| Verificación | Resultado y alcance |
|---|---|
| Primer intento | El control previo de la unidad temporal terminó con código 1. Se mantuvieron los procesos de las 09:58. Se reprodujo el fallo al buscar un temporal (evidencia local) en una vista sin destino de escritura. La salida original del subproceso no permite atribuirle la causa con certeza. |
| 10:54 | El titular ejecutó la revisión con temporal privado. UID 994 validó el perfil y las nueve fuentes. El estado de las unidades (evidencia local) sitúa los arranques de supervisor y observador a las 10:54:19 y 10:54:20. Sin cambio del lanzador. Cero llamadas y cero operaciones emitidas. Presupuesto de tres respuestas sujetas a concesión hasta las 15:52:11 CET. |
| Apertura con datos de desarrollo | UID 1000, intérprete de la entrega, descripción proyectada de Centro, galería de Madrid, diálogo solo y puertos protegidos sin cliente de despacho. Estado y plan (evidencia local) idénticos al reabrir. Petición inicial de Qwen, un lanzamiento máximo, cero reintentos, 240 s. La pausa se produjo antes de la autorización. Sin consulta, ranking ni pregunta experimental. |
| Evidencia exterior | 64 JPEG en caché (evidencia local), 7.996.330 bytes, cero copias duplicadas y dos comprobaciones de 0,920 y 0,799 s en almacenamiento temporal. Seis originales (evidencia local) coincidieron en alguna escala con las huellas de imágenes reescaladas del índice histórico. Los recuentos por escala se solapan. Dos comprobaciones de actas (evidencia local) con una vista acreditada y otra excluida, reapertura idéntica y veto al cambio de ranking. Sin ranking real ni extrapolación a la cobertura del panel. |
| Entrega posterior | Dos construcciones idénticas con perfil `644196d8…` (evidencia local), 56 diferencias y 300 archivos (evidencia local). Se comprobaron importaciones, cinco entradas, apertura y cotejo exterior en directorios efímeros. En memoria se propusieron ocho identidades diferentes para la descripción de Centro, con V05 primero, Qwen y CT2L obligatorios y sin otorgar permisos. La prueba de planificación empleó una descripción de canales para validación. El manifiesto de ejecución de UID 994 aún debe vincular los canales reales. Sin instalar. |
| Regresión | Primera restauración (evidencia local) con un fallo por una huella ficticia de manifiesto. La prueba ahora usa el sello calculado y exige rechazar la huella ficticia. Copia restaurada (evidencia local) con 568 pruebas y nueve subpruebas correctas en 52,00 s. La regresión final (evidencia local) superó 569 pruebas y nueve subpruebas en 51,98 s. Incluye cortes de entrega, caducidad, revocación, rechazo, recuperación y cotejo independiente de cierres con datos artificiales. Se rechazó una entrada DQ con imágenes, historial o cierre previo distintos. El lector recuperó el rechazo archivado una vez y vetó el duplicado y la ronda incorrecta. Retirada y dos fallos inducidos (evidencia local) sobre una copia aislada de la configuración. |

**Resultado experimental.** Sin intercambio B-11, bloque protegido o nueva medición de cuota. La lectura del 89 % y la latencia de 9,392 s pertenecen a la prueba técnica anterior. El estado de E0 no autoriza a transcribir un resultado histórico ni a derivar un permiso por cuenta del ejecutor. Mantener la [previsión de sensibilidad](LATENCIA_Y_RESIDENCIA_1312.md#sensibilidad-a-la-latencia-de-terra) hasta medir el bloque. Quedan fuera de este control la congelación, PR 1 y las ejecuciones oficiales.

## Activación de Terra en PGX

**16 de diciembre de 2026, horas CET.** Base Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales. Solo desarrollo. El operador de trabajo revisó el host y el titular ejecutó las órdenes administrativas en su terminal privada. Los porcentajes y el resumen de consumo proceden de su salida agregada. Se preservan los archivos privados del observador.

| Momento | Resultado |
|---|---|
| Antes de las 09:34 | El intérprete ordinario (evidencia local) y el del entorno virtual (evidencia local) resuelven al mismo Python 3.12. La unidad de la prueba no existía, sin eventos desde las 06:00, directorio de estado ni reserva activa. No se encontró indicio de generación. Falta una lectura de cuota contemporánea al Ctrl+C. |
| Transporte | En la orden anterior el padre se interrumpió escribiendo en stdin. Se reprodujo el bloqueo al entregar 66.763 bytes a una tubería de 65.536 sin lector activo. El titular no vio un aviso de contraseña. El estado exacto del hijo tras la interrupción es desconocido. Se separó la autenticación en TTY, se preparó un archivo anónimo rebobinado y se acotó la espera. Ensayo de transporte (evidencia local) con 72.634 bytes. |
| 09:40:11 | UID 995, ChatGPT Pro y 89 % disponible en `codex/primary`. Se guardó la intención y la prueba terminó en `ValueError`. El ensayo local reprodujo un aviso de ejecución de código deshabilitada antes del turno que el lector rechazaba. La causa de esa respuesta concreta no se pudo certificar sin el flujo original. El lector solo admite ese aviso exacto una vez y antes del turno. Se conservó la intención sin resultado y sin reintento. |
| 09:44:30–42 | Tras conciliar la intención, una pregunta diferente con un antecedente fijo. Una generación real sobre una imagen sintética. Se eligió el enunciado correcto sobre cantidad, posición, forma y color y se dejó sin confirmar el material. Tiempo de llamada 9,392 s. 11.617 tokens de entrada, 22 de salida, cero de caché y de razonamiento. Lecturas anteriores y posteriores (evidencia local) del 89 %. El redondeo impide deducir consumo nulo. La salida no incluye la duración de esa ventana. |
| 09:52–09:58 | [Dos reversiones y promoción](PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx). El instalador cotejó el recibo de la prueba con el archivo privado. El observador de desarrollo entró en modo autorizado a las 09:58:44. La promoción no ejecutó inferencias. |

**Alcance.** Codex CLI 0.172.0, proveedor OpenAI, Terra Low, sin saldo de créditos detectado. SHA-256 del recibo técnico `716a9406626490e5e0f1bd76ceb6b97412982c048abbb083c367b6c0c28671b6`. El historial de la prueba estaba dado de antemano. Aún no se ha contrastado la continuidad entre tres respuestas reales ni el reconocimiento de materiales visibles en el escenario. B-11 permanece en 0/3.

## Integración de Atlas del 16 de diciembre

**Regresión posterior a la promoción.** 550 pruebas y nueve subpruebas (evidencia local) superadas. Las tres omitidas por ser optativas se ejecutaron después con los montajes reales (evidencia local) y pasaron. Sin la simulación de 400 filas. Los casos del [emisor](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) incluyen la derivación de una pregunta sin nueva entrega manual, una pregunta ya suministrada por custodia, alteración tras la reserva, omisión y sustitución del cierre de observación y reapertura de las tres rondas. Se usaron datos artificiales para estas operaciones. El [servicio fotográfico](../tests/test_observer_private_recovery.py) conserva la respuesta aunque falle la medición de cuota posterior. Las modificaciones del ejecutor, el emisor y el registro de cuota posteriores a las 09:58 se comprobaron en fuentes. No se reinició la versión activa para incorporarlas.

**Reapertura contra el supervisor.** La prueba del dictamen (evidencia local) comprueba espera, publicación y reapertura de la misma decisión. Las pruebas alteran por separado el perfil y la autoridad. El publicador rechaza ambas sustituciones. Las fuentes restauradas (evidencia local) superaron 554 pruebas y nueve subpruebas (evidencia local) con los tres controles opcionales de montaje activados. La restauración usó el entorno de dependencias de desarrollo existente. No constituye una instalación de sistema desde cero.

**Contraste con los activos de PGX.** A las 10:31 CET seguían activos los cinco servicios, sin cambios de instancia, sin operaciones registradas y con StageLease libre. El cotejo de 275 módulos (evidencia local) distingue cuatro adaptaciones del empaquetado y nueve cambios de fuentes posteriores. La proyección textual del ejecutor (evidencia local) coincide con los sellos de desarrollo. Se validaron en memoria las ocho combinaciones para la galería de 1.671 ubicaciones, con Qwen y CT2L obligatorios. No se emitieron permisos ni se ejecutaron variantes.

### Antecedentes de las 06:00

**Ámbito.** Desarrollo en PGX. Se restauró el corte de 2.331 rutas (evidencia local) y se comprobó su igualdad al inicio, incluidos los permisos. Código base `76a29c0f44285443eac47ca37a58c8c9b7d54c79` más los cambios locales. Se mantuvieron congelados los modelos. No se generaron respuestas de la cuenta ni se volvieron a ejecutar inferencias individuales.

### Estado de la cuenta de UID 995 a las 06:00

El titular comunicó que la segunda intervención completó el inicio por dispositivo, con un 91 % semanal disponible y un 9 % usado. El estado leído por el operador (evidencia local) conserva `--custody-only`, red privada y solo AF_UNIX en la unidad permanente. La autorización general de PGX no permite al proceso UID 1000 iniciar una unidad como otra identidad sin autenticación personal. La cuota de cierre no se deduce de la lectura del titular.

La comprobación de integridad (evidencia local) acreditó la configuración y las huellas de la prueba de generación. La [orden de uso incluido](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) estaba pendiente a esa hora. El servicio candidato comprueba los puertos de los controles de LAN y de salida externa por separado, enlaza la sonda de la propia entrega y vuelve a cotejar el recibo y la concesión después de la consulta de cuota. Se deshabilitaron las aplicaciones del CLI en la generación y se limita el registro de uso a contadores válidos.

### Suministro condicional y reanudación

El [ensayo de trayectoria v3](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) recorre la rama de 21 posiciones con entregas artificiales. Incluye once despachos de prueba distintos, tres revisiones, tres sobres, una abstención y el cierre. Interrupciones después de la revisión y de la respuesta, dos reaperturas del cierre y alteración de una respuesta con el sello envolvente recalculado. Se rechazó el turno divergente. La consulta de custodia relee dos cierres existentes. El emisor no puede utilizar el socket exclusivo del ejecutor. Un recibo aprobado puede depositarse antes de recibir E0.

La prueba del productor interrumpe el depósito tras el enlace del permiso y comprueba la conservación del mismo archivo. También corta tras la proyección y antes del terminal de la revisión. Incluye revocación, directorio de estado demasiado abierto, fallo, parada de memoria y tiempo agotado. El resultado dirigido (evidencia local) no implica que existan permisos reales. No se ha certificado la alimentación de paquetes y cierres de sistema.

### Entrega reproducida y catálogo

Dos construcciones del paquete (evidencia local) reprodujeron el mismo SHA-256 `74a387d9bfdc1749c08d6fdefa85b43e4f2b34a39e58b3ff833c0bd661a1d00f` y el mismo manifiesto. La extracción temporal (evidencia local) cargó nueve CLI, comprobó las 103 rutas declaradas del ejecutor y validó la configuración del productor con la raíz de StageLease provisionada. La relectura (evidencia local) conservó el dictamen B anterior, el léxico y los ocho controles de cuatro vistas liberadas. La entrega sigue sin instalar.

La primera adaptación de CLIP cambió la huella del trabajador personal y produjo un fallo en la regresión (evidencia local). Se recuperó el original y se trasladó la adaptación al destino de montaje. El primer arranque del productor separado aún buscaba Git (evidencia local). La entrega corregida vincula la raíz de la unidad y contrasta el directorio real del modelo. La pasarela 8080 (evidencia local) coincide con el arranque de v14. En disco, sus 17 fuentes coinciden con el corte de las 23:30, que ya difería de la versión cargada en `personal_review_runtime.py`. Se mantuvo la unidad activa sin reinicio.

El cotejo de galería (evidencia local) produjo la misma huella de orden y matriz. La entrega extraída (evidencia local) validó los 38 destinos y leyó los 29 archivos cartográficos en solo lectura en un montaje privado sin el árbol de trabajo. Se verificaron 1.671 candidatos y sus geometrías. La prueba del entorno de CT2L (evidencia local) usó Python 3.12.3 aarch64, los orígenes de diez módulos, cuatro bibliotecas ELF, la procedencia e instalación de CLIP y la rueda montada. Se ejecutó la comprobación abreviada del entorno. No se volvieron a calcular los hashes de todos los archivos de cada distribución, no se cargaron pesos y CUDA permaneció sin inicializar.

### Regresión y límites científicos

La instalación limpia sin red (evidencia local) recuperó las dependencias CPU fijadas y pasó 2.846 pruebas y 250 subpruebas. Quedó sin ejecutar la comprobación de AppArmor que requiere el perfil instalado. Se mantuvieron aparte cuatro pruebas de rama, tres de cartografía, tres del PBF, 23 del léxico y 18 de integración. Ocho variantes simuladas (evidencia local), cero llamadas a modelos, cero recorridos protegidos y sin GT. Se validaron siete configuraciones Compose, 76 pruebas de interfaz y la compilación. No se repitieron las 400 filas. El entorno mínimo (evidencia local) omitió dos controles de DQ40. Se recuperaron ambos en el entorno local de CPU con Transformers 5.9.0. Cuatro pruebas DQ40 (evidencia local) incluida la materialización de un modelo diminuto sintético y la equivalencia de 203 tokens con los seis ficheros de configuración y tokenización de Qwen cotejados con el inventario. Se reconstruyó la petición con la prueba de contrato DQ32. No se usaron pesos de Qwen ni se recuperaron los bytes del intento 3.

Se resolvieron las referencias de 140 documentos de DialogueVPR mediante los [objetos de Git verificados](../fases/05_experimentos/DialogueVPR/README.md#registro-de-documentos-del-worktree-operativo) y las once referencias al árbol de MapLibre mediante nueve archivos cotejados en la revisión `fe194650`. Se mantienen diferenciados el código histórico y el actual.

La recepción de las calibraciones (evidencia local) continúa sin posiciones. Se corrigió el caso de seis discos con alguno enteramente fuera del catálogo. La [alternativa de planificación](../fases/05_experimentos/Calibraciones/README.md#alternativa-de-superficie-del-16-de-diciembre) mejora la selección de apoyos antes de medir. Se verificaron las huellas del anexo del contraste independiente, sin obtener otra revisión humana ni abrir reservas. Sin cambios en los umbrales de DialogueVPR. La [descomposición por prefijo](LATENCIA_Y_RESIDENCIA_1312.md#qué-prefijo-explica-la-diferencia-de-tiempo) conserva los supuestos de latencia del 15 de diciembre.

## Continuación del 15 de diciembre en PGX

**Ventana hasta las 23:30 CET.** Conciliación de ocho operaciones (evidencia local) del operador de desarrollo, con expedientes propios y comprobación posterior de la liberación. Se conservaron los fallos, el contexto externo, los límites del host y los controles de cada montaje. Los tiempos de las operaciones supervisadas incluyen el arranque y el cierre. La comprobación de sistema del observador se documenta por separado.

| Operación | Resultado | Alcance comprobado |
|---|---|---|
| 03104a9 (evidencia local) | Qwen3-8B · 124,14 s | Traducción admitida (evidencia local) sin cambios, 32 tokens en el control CLIP. La fuente es la de desarrollo del veto anterior. |
| 30a6e4a (evidencia local) | CT2L · 24,82 s | CPU, modelo congelado, texto de ese E0 y perfil promovido. 1.671 candidatos, reserva de 50 y diez primeros. SHA-256 canónico del ranking `2729f8e085f3f4e5a5ad98f130bae654a6a7e46ff268863a4e87b5d05035e721`. |
| 12a4769 (evidencia local) | DQ · STOPPED_MEMORY | El trabajador detectó contexto ajeno. Cero generaciones. Se mantuvo la vigilancia del host y se separó la vista de procesos del trabajador. |
| 0322563 (evidencia local) | DQ · STOPPED_MEMORY | Dos vetos de estabilidad previos al consumo. Error al cargar el backend sin caché temporal, antes de generar. Se perdió la última muestra del cgroup. |
| fbd9c20 (evidencia local) | DQ · 116,17 s | Repetición del intento 3 de Q1 de v14, sin imágenes, tras los rechazos ya documentados. Coinciden salida en bruto, pregunta, ranking y panel de su antecedente. |
| Revisión independiente del proceso DQ (evidencia local) | 20ce5fe · 27,48 s | Inferencia CPU en contenedor, enlazada con la nueva generación. Código B y resultado idéntico al de referencia salvo tiempo. La revisión es automática. |
| 1c1ff1f (evidencia local) | VLM · FAILED | Cuatro vistas procesadas, publicación por enlace duro denegada. Sin resultado utilizable. |
| d80cdcf (evidencia local) | VLM · 144,16 s | Qwen3-VL-8B con las cuatro vistas anteriores de desarrollo, 750 tensores. Cuatro admisiones y ocho dictámenes válidos, tres compatibles y cinco sin verificar. Igualdad salvo tiempo, con el validador específico de v14. |

### Conciliación de PGX y seguimiento

Se cotejaron los ocho terminales (evidencia local) con la intención, la liberación, el proceso y la salida del grupo de control. La lectura posterior a la retirada de siete unidades transitorias propias (evidencia local) coincidió byte a byte. Cuatro unidades retenían la salida correcta con `RemainAfterExit` y tres mostraban su fallo. Se comprobó el PID principal a cero, la identidad de la invocación, el código de salida y la ausencia de acciones de parada antes de retirarlas. Conservados los tres fallos y sus pruebas. El revisor ya había liberado su contenedor. Estado del sistema (evidencia local) a las 23:27:11 CET tras 21 muestras entre las 18:33:28 y las 23:27:00 CET. Se comprobó el frontend ordinario con una petición de lectura, sin iniciar consultas.

### Enlaces efectivos y límites del contraste

La corrección semántica se limita a posición explícita dentro del parque y material de la fachada con antecedente singular inequívoco. Pruebas del comparador (evidencia local) y relectura del caso (evidencia local). Se conserva el dictamen antiguo.

El extractor y OSM (evidencia local) recibieron la fuente literal y el ranking de la pareja nueva. La unidad de usuario CPU tardó 5,14 s de etapa y registró 462.316 KiB de máximo. Cero consultas a modelos en la extracción determinista. Se obtuvo una relación espacial de interior de parque tras deduplicar y quedaron tres cláusulas sin resolver espacialmente. La rama visual identificó cuatro afirmaciones y tres detalles. OSM revisó 36 candidatos de Centro y 14 de Retiro, con 18 compatibles y 32 sin verificar. Cambió el Top-10. No se midió precisión. Esta unidad auxiliar se distingue de las ocho operaciones supervisadas.

DQ y revisor comparten otro expediente. El VLM reproduce un tercer caso, con vistas ya custodiadas. No se reunieron estas operaciones en una trayectoria ficticia. No cuentan para el piloto, B-11, las ocho variantes protegidas o la cohorte oficial. Los pesos, las fotografías y los terminales individuales se mantienen en el almacenamiento local.

La [reconstrucción del supervisor](PGX_ACTIVACION_OPERATIVA.md#paquete-de-contraste-de-v14) detectó que el validador visual y el revisor actuales diferían de los utilizados en v14. Con ambas huellas fijadas, el archivo verificado permitió releer el dictamen B y los ocho contrastes visuales en un directorio aislado. No se instaló en PGX.

El [consumidor de reservas de revisión](PGX_ACTIVACION_OPERATIVA.md#reserva-y-cierre-del-revisor) pasó 129 pruebas y nueve subpruebas (evidencia local) junto con el registro, el transporte, las trayectorias y el observador. Se reprodujeron cortes al publicar éxito, fallo, parada de memoria y tiempo agotado. Al reabrir no hubo un segundo intento. Solo el éxito dejó dictamen. Son pruebas de contrato sin llamadas físicas.

El cotejo dentro del paquete de cierre (evidencia local) releyó el diálogo del revisor físico y comparó la entrada, la solicitud y el plan. 35 pruebas (evidencia local) comprueban entre otros casos una descripción ausente, alteraciones del texto, la pregunta, los turnos o las referencias y la admisión de un panel vacío. El ensayo conserva el origen de desarrollo de la revisión. No convierte su proyección anterior en un despacho de sistema.

El recorrido de decisiones (evidencia local) comparó el emisor con una enumeración separada del orden esperado. Para cada ronda se admiten cero, uno o dos rechazos previos a una pregunta aceptada. Hay tres tipos de intento sin aceptación, por estructura, por revisión o por memoria. Solo se permite recuperar una parada de memoria por ronda. Resultan 12 secuencias aceptables por ronda, 1.728 recorridos de tres rondas y de 21 a 33 posiciones. Los 11.307 prefijos distintos se detuvieron al faltar el resultado o recibir un veto. Se verificaron además 3.140 cierres por agotamiento y 785 por una segunda parada de memoria, sin observación en la ronda vetada. Son transiciones puras en memoria, sin descripciones ni autoridades emitidas. La recuperación de archivos se contrasta por separado.

### Restauración cartográfica y OSM sin el árbol histórico

El contraste inicial de índices y galería pasaba aunque el árbol local careciera de la procedencia común del PBF. En una instalación sin el directorio de trabajo original, el intento de refinamiento (evidencia local) se detuvo al abrir `provenance.json`. El archivo de 1.025 bytes ya existía en la fuente de Geofabrik. Se incorporó su huella al [índice de fase 2](../fases/02_cartografia_osm/madrid-20261014.json). El [verificador](../fases/03_catalogo/verificar_activos_madrid.py) exige la pareja original, dos semillas, dos procedencias regionales, dos sumarios y dos XML. Cada procedencia regional debe enlazar el mismo PBF y su propio recorte.

La comparación completa (evidencia local) abarcó 1.760 archivos de origen y 1.726 locales. Se reprodujeron las 21 sustituciones y se conservaron las otras cuatro rutas. Coincidieron la geometría, los 1.671 identificadores e imágenes, el orden `87f283a0049968e4fd543402b5790acbfbc60edb7aa13ba32d54c8deb63a3b30` y los bytes de la matriz `be4ae3956ebe50d297f382df92b57c35d819afdde9fd6ecec808aaa953fa8192`.

El ensayo aislado (evidencia local) reconstruyó las fuentes e instaló las dependencias bloqueadas sin red. En un espacio de montajes privado se ocultó el repositorio original. Solo se montaron en lectura las tres carpetas de datos procesados y los dos archivos de Geofabrik. Se suministraron la entrada y el ranking de desarrollo ya verificados. El resultado (evidencia local) reprodujo el orden de los 50 candidatos, las puntuaciones, la evidencia, la decisión de respaldo y la extracción visual literal. Cero inferencias nuevas. 87 pruebas dirigidas (evidencia local). El montaje de los servicios sigue pendiente.

Lectura íntegra por PyOsmium 4.3.2 (evidencia local) del PBF Geofabrik ya disponible de 85.306.514 bytes. Se comprobaron 8.771.004 nodos, 1.345.682 vías y 30.557 relaciones en orden dentro de cada tipo. Se verificaron caja, fecha de réplica, SHA-256 y declaración ODbL. Las dos pruebas antiguas (evidencia local) simulaban la salida de un proceso externo y no aportaban la huella al lector actual. Las [tres pruebas corregidas](../fases/02_cartografia_osm/Preparacion/tests/test_verify_f4_osm_pbf.py) usaron archivos PBF temporales con PyOsmium y pasaron (evidencia local) en el entorno cartográfico. En un entorno sin PyOsmium se identifican como dependientes del entorno de cartografía.

### Red y cuenta del observador

El titular ejecutó la [intervención agrupada](../fases/04_integracion_ia/Observador/README.md#intervención-agrupada-de-pgx). Según su salida, el UID 995 verificó dos destinos permitidos, dos denegaciones, DNS limitado, dos rechazos SNI y ocultación de sockets. Resumen aportado (evidencia local) y contraste de unidades, inodos y huellas (evidencia local). El control externo se obtuvo de una segunda dirección resuelta para un destino ya necesario, fuera de las direcciones expuestas al observador. Ningún cambio al DNS general.

`run-u917` terminó correctamente. El paso de cuenta `run-u919` terminó con `226/NAMESPACE` al montar el directorio privado, antes de comprobar la cuenta. Se preparó un directorio de ejecución temporal para el montaje. Pendiente su prueba en sistema. No se verificaron autenticación, cuota ni uso incluido y no se efectuaron llamadas al modelo de observación.

### Verificación de desarrollo y recepción digital

**Instalación y regresión dirigidas.** La reconstrucción (evidencia local) restauró 2.331 rutas. Se instaló Python 3.12 con las 44 dependencias bloqueadas disponibles sin red. Se verificaron los manifiestos y las huellas de desarrollo de la evaluación histórica sin consultar GT. El primer intento carecía del calendario y del perfil temporal de simulación. Se recuperaron los insumos históricos verificados y se reconstruyó el perfil fuera del árbol operativo.

| Comprobación | Resultado | Alcance |
|---|---|---|
| Selección de CPU (evidencia local) | 2.749 pruebas y 250 subpruebas | 111 entradas de selección (evidencia local) sobre la reconstrucción. |
| Geografía adicional (evidencia local) | 44 pruebas y 12 subpruebas | Siete módulos más, sin interfaz de red externa. |
| Rama personal (evidencia local) | Cuatro pruebas | Mismas fuentes comprobadas, con recursos CLIP y H30 locales. |
| Cartografía (evidencia local) y PBF (evidencia local) | Tres y tres pruebas | Entorno geográfico existente, sin omisiones. |
| Configuraciones (evidencia local) | Siete validaciones de Compose | Sin iniciar servicios. |
| Frontend (evidencia local) | 76 pruebas y compilación (evidencia local) | Instalación aislada de 41 paquetes desde la caché local. |

No sumar las selecciones como si fueran casos científicos independientes. El resumen (evidencia local) no presenta códigos de error. Falta la regresión del despliegue integrado.

La primera comparación del perfil detectó la persistencia del léxico archivado en la plantilla. Se vinculó el léxico contrastado a las dos generaciones nuevas mediante las huellas del origen y el sucesor. Perfil de ensayo (evidencia local), 99 fuentes y 36 compartidas. Huella `def88d08d4a72844688d334daa2254e78924bef2a2fb025384212f1d297c6162`. Respecto del ensayo previo solo cambiaron el productor de revisiones y el verificador de sus liberaciones. 23 casos de semántica seleccionados (evidencia local) y 18 pruebas de integración (evidencia local). El contraste de recuperación (evidencia local) conserva las ocho ramas y 104 alteraciones comprobadas, tres esperas de revisión y tres revisiones escritas. Cero despachos protegidos, GT o llamadas a modelos. No se volvió a ejecutar el lote de 400 filas.

**Contraste científico.** Se cotejaron las huellas de seis ortofotos, la exclusión inactiva, 24 antecedentes y once exclusiones. Diez de once filas de serie tienen miniatura, sin cerrar la serie restante ni las particiones reservadas. Se conservan las limitaciones de los dos expedientes (evidencia local). Las [dos opciones de apoyo topográfico](../fases/05_experimentos/Calibraciones/README.md#seis-referencias-alternativas-de-la-red-topográfica-de-madrid) sirven para planificar las seis tomas. No aportan nuevas cámaras, testimonios o acreditaciones.

## Coexistencia física en desarrollo y promoción de Madrid

**15 de diciembre de 2026, 16:47–17:24 CET.** El titular comunicó la conformidad del administrador. Se revisó el alcance con [la intervención del observador](../fases/04_integracion_ia/Observador/intervencion_pgx.sh) en modo de previsión. Se emitieron autorizaciones individuales de desarrollo como operador UID 1000, con unidades transitorias de usuario. La comprobación de sistema UID 994 sigue pendiente. No se emitieron permisos raíz ni se reutilizó el ticket V04. Se mantuvieron el aislamiento de cada montaje, DQ56, StageLease, MemoryGuard, los límites del cgroup, la supervisión y la comprobación de salida. El perfil AppArmor de CUDA estaba en modo obligatorio. No se cambió su política.

### Ejecuciones y liberaciones

Se cotejaron los ocho cierres y sus huellas (evidencia local) con las reservas, la identidad de ejecución, el terminal, el estado posterior y la desaparición del cgroup. Los ID abreviados identifican operaciones distintas. Todos los cgroups se retiraron. No hubo ningún `oom_kill`. Solo los cuatro éxitos acreditan conformidad. Los máximos de memoria son muestras de `memory.current`, sin sumar la memoria del contexto ajeno ni atribuir a la GPU toda la memoria unificada.

| Operación | Resultado | Medida y alcance |
|---|---|---|
| `15d3ff8` · sonda inicial | `STOPPED_MEMORY` | CUDA sin dispositivo visible. Faltó la última muestra de cgroup tras salir el proceso. Se conservó el veto y se verificó la liberación. |
| `53a344e` · sonda corregida (evidencia local) | `SUCCEEDED` | Una inicialización de 0,0281 s, cero modelos, cero tokens. GB10 12.1, BF16, controlador 580.196.07, PyTorch 2.11.0+cu130. |
| `cbb0c4c` · E0 | `FAILED` | Tras esperar estabilidad sin consumir la reserva inicial, se denegó el enlace duro del primer registro. Se conservó la restricción y se adoptó publicación atómica sin reemplazo. |
| `6df3084` · E0 | `FAILED` | El checkpoint pasó la verificación. Falló la importación de PyTorch. El nuevo montaje usa su propio tmpfs para TorchInductor, sin depender de passwd. |
| `c6c6c09` · E0 físico (evidencia local) | `SUCCEEDED` y veto semántico | 124,04 s bajo supervisión, 32 muestras, máximo de 1.688,29 MiB y mínimo disponible de 109,09 GiB. Generación de 9,86 s, primer token a los 3,66 s. 473 tokens de entrada y 47 de salida. |
| `29e6c5d` · CT2L | `FAILED` | PyTorch no pudo localizar el UID aislado. Se fijó la misma caché temporal antes de importar el runtime CPU. |
| `7853058` · CT2L CPU (evidencia local) | `SUCCEEDED` | 24,86 s supervisados y 5,73 s en el proceso. Una carga y una codificación FP32, cuatro hilos, cero CUDA. Nueve muestras, máximo de 420,65 MiB. |
| `fd7ae0d` · revisor local (evidencia local) | `SUCCEEDED` | 27,43 s de revisión con supervisión, 8,70 s de procesamiento. Once muestras, máximo de 1.479,18 MiB. Código B y mismo contenido que el antecedente salvo la duración. |

El [montaje CUDA](../scripts/pgx_mount_worker.py) expone trece archivos individuales de detección en solo lectura. Se comprobaron los negativos de la [sonda](../scripts/pgx_cuda_driver_probe.py), 63 pruebas (evidencia local) y el montaje independiente de Qwen de 3.100 entradas (evidencia local). En E0 se observaron uno y dos contextos, con el fondo de 170 MiB presente y utilización agregada máxima del 96 %. El proceso verificó el cierre de su propio contexto. La serie de PGX registra PSI de memoria avg10 de cero. El uso agregado no permite atribuir actividad a un PID ni medir el efecto en otros proyectos fuera del muestreo.

### Admisión, paridad y reutilización

El [comparador](../src/tfg_phase0/qwen_cartographic_normalization.py) aceptó la estructura. Dejó sin cubrir las relaciones de interior del parque y material de la fachada. El veredicto `lack_of_coverage` se conservó también en la relectura del perfil seleccionado (evidencia local). No se reformuló la consulta ni se envió esa salida a CT2L. Cada operación de la tabla tuvo un máximo de un lanzamiento. Se mantuvieron los parámetros, el checkpoint congelado y la ausencia de GT.

Se utilizó otra consulta de desarrollo ya admitida y con liberación verificada, conservando el texto exacto. El [montaje CT2L](../scripts/pgx_native_ct2l.py) promovió las 21 rutas del perfil, sus cuatro ficheros auxiliares de embeddings y el perfil mismo. Las otras cuatro rutas del perfil se conservaron. No hubo entradas cartográficas de `.runtime` en la nueva vista. El cotejo en profundidad (evidencia local) recorrió 1.757 archivos en origen y 1.723 en destino, con las mismas celdas, regiones, representaciones, orden, matriz e integridad. Se contrastaron además los bytes del ranking íntegro, incluidos los resultados, las coordenadas, la reserva de 50 y el Top-10.

| Identidad | SHA-256 |
|---|---|
| Perfil de desarrollo promovido | `e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab` |
| 1.671 candidatos ordenados | `87f283a0049968e4fd543402b5790acbfbc60edb7aa13ba32d54c8deb63a3b30` |
| Matriz de embeddings | `be4ae3956ebe50d297f382df92b57c35d819afdde9fd6ecec808aaa953fa8192` |
| Archivo de ranking anterior y nuevo | `5d5fb01f2d97c3e0306e7bfdf048b3ea6796bc216201f1d654d61ee751dae7f0` |

El revisor Qwen3-VL-2B local repitió una Q1 histórica de desarrollo del tercer intento, con la misma imagen de contenedor y quince archivos sellados. Se comprobó la [equivalencia de entradas y procedencia](../scripts/development_review_cache.py) de dos revisiones nativas directas. Fue una prueba de repetibilidad del dictamen de una contingencia. No acredita generación propia de la pregunta. Las tres mediciones proceden de tareas separadas. Sumar sus tiempos, multiplicar por ocho o atribuirlos a 400 filas introduciría un sesgo. Faltan duración por variante, turnos y respuestas, espera, recuperación y almacenamiento de un bloque completo.

### Reutilización y tiempos observados en el archivo de desarrollo

El contraste de entradas y liberaciones (evidencia local) abarcó 26 sesiones completas con el perfil de correcciones de desarrollo, sin GT ni permiso de campaña. Se verificaron 126 operaciones nativas generativas de DQ-Pilot, con 110 claves. En los 16 pares entre sesiones con clave y continuidad de modelo idénticas coincidieron tanto el literal nativo como la pregunta pública. Se exigió revisión en cada proyección. Dos sesiones carecían de despachos reutilizables y otra no superó el filtro de origen completo sin proyección previa. Se conservaron 90 revisiones nativas directas con 81 claves. Las nueve claves observadas en varias sesiones reprodujeron el mismo contenido salvo la duración. Se excluyeron 14 recibos sin identificador directo de operación.

Los tiempos del archivo ordinario (evidencia local) proceden de una base más amplia de 120 sesiones de desarrollo completadas, desde el primer evento en cola hasta el estado final. Mezclan versiones, escenas, contingencias y costes incrementales de reutilización. Hay sesgo de supervivencia y tamaños muy desiguales. Las duraciones son descriptivas y no permiten atribuir causalidad a los factores.

| Variante | Sesiones | Mínimo (s) | Mediana (s) | Máximo (s) |
|---|---:|---:|---:|---:|
| V01 | 13 | 80,18 | 88,24 | 153,11 |
| V02 | 9 | 81,30 | 93,53 | 209,01 |
| V03 | 5 | 196,50 | 207,25 | 207,51 |
| V04 | 11 | 89,80 | 209,43 | 252,50 |
| V05 | 69 | 328,03 | 1.243,88 | 3.685,20 |
| V06 | 4 | 349,24 | 1.133,19 | 1.492,76 |
| V07 | 5 | 414,48 | 1.017,83 | 1.719,32 |
| V08 | 4 | 362,83 | 1.259,63 | 1.624,46 |

Medianas de 97,63 s en los 16 despachos DQ coincidentes y 31,45 s en las 90 revisiones directas. Las 205 esperas de respuesta dieron 2,69 s y las 611 estancias en cola 0,09 s de mediana. Se trata de respuestas del entorno de desarrollo, sin medición del observador Codex. Los 16 despachos DQ suman 1.556,65 s. No descontar ese tiempo sin medir comprobaciones, coordinación y reservas de destino. Conservar el [escenario provisional de recursos](#estimación-de-recursos-tras-la-serie-v14) hasta disponer de bloques protegidos. La igualdad observada solo apoya reutilización por identidad exacta y liberación demostrada. No se extendió ese permiso a la campaña.

### Red y reconstrucción

Dos DNS configurados en PGX (evidencia local) respondieron por TCP y UDP. El control LAN del propio TFG (evidencia local) respondió desde el host. El ensayo sin privilegios (evidencia local) creó un namespace temporal sin ruta al exterior. Se comprobaron DNS por ambos transportes, certificados TLS 1.3 de los dos nombres y negativas para LAN, otro SNI y otro nombre DNS. Se retiró al salir. Faltan la IPv4 pública de control autorizada, la ejecución administrativa y el cotejo UID 995. El comprobador de cuenta (evidencia local) salió con código 4 sin autenticar. Cero llamadas a modelos externos.

Regresión dirigida desde una base limpia (evidencia local) con Python 3.12.3, 44 dependencias locales, 2.328 rutas y montajes reales. Pasaron 768 pruebas y 11 subpruebas en 55,86 s. Se omitieron las baterías ordinarias ya cerradas y el simulacro de las 400 filas. La regresión global se reserva para el cierre.

## Infraestructura y permisos del 15 de diciembre

**Continuación desde las 16:06 CET.** Host y servicios (evidencia local) Linux aarch64, GB10, controlador 580.196.07, Python 3.12.3, base Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales. Los cuatro servicios de Atlas siguieron activos. No se modificaron servicios, AppArmor, pesos ni la aplicación ordinaria.

### CUDA y aislamiento del observador

- Ocupación (evidencia local) de 16:10:59 a 16:12:06. Mismo fondo de 170 MiB en 65 muestras y mínimo de 112,81 GiB disponibles. El cotejo de las 16:33:18 aún lo atribuía a `unsloth-studio`. StageLease libre, sin modelos en Ollama y sin otro pipeline detectado. Los dos alcances (evidencia local) se reconstruyeron sin paquetes de ejecución. La preparación exclusiva (evidencia local) tardó 22,77 s y la compartida (evidencia local) 23,00 s. Cada una cotejó 2.975 enlaces de montaje y dos cierres del operador, directo y en unidad de usuario. Sin inicialización CUDA, permisos nuevos, inferencia ni liberación de modelo. V04 continúa consumida y liberada tras el error 304. Su causa no se deduce de la ocupación.
- Ensayo aislado (evidencia local) con un contenedor local sin red, sin capacidades, UID 65534, montaje de lectura y sin acceso a los expedientes o gestores. Dos denegaciones efectivas por falta de ruta. DNS y TLS simulados. Controles de UID, namespace y resolutor divergentes. La verificación estática de systemd (evidencia local) aceptó las 12 directivas de red y las 16 de cuenta sobre unidades de prueba con comando inocuo. No se arrancaron esas unidades. Las tres modalidades de previsualización (evidencia local) usan direcciones de ejemplo sin tráfico. El control de cuenta (evidencia local) cotejó tres binarios o scripts instalados y devolvió 4 por ausencia de namespace, resolutor y manifiesto. El operador sin privilegios no pudo crear el namespace de red ni montar la unidad aislada. El aprovisionamiento real sigue pendiente de PGX. Sin login, lectura de cuota, generación ni gasto.
- La [prueba del emisor](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) contrasta recorridos de 21, 25 y 33 posiciones, rechazo, parada de memoria y agotamiento. El primer dictamen se simula con el lector de salida real, corrupción de proyección, corte y dos reaperturas. Una aceptación publica una pregunta. El rechazo abre el segundo intento. Un veto reabierto no vuelve a despachar. Las ramas se ejercitaron con recibos artificiales. No se acreditaron inferencias, reinicio de la máquina ni B-11.

### Control de fuentes y preparación del bloque

La regresión reconstruida (evidencia local) pasó **805 pruebas y 11 subpruebas** en 52,92 s, con 44 dependencias idénticas al lock, instalación offline, sin acceso a CUDA para modelos y pruebas reales de montaje con el perfil existente. En el primer pase (evidencia local) falló una prueba que entregaba un objeto vacío a la fábrica del supervisor. Se sustituyó por telemetría tipada y se contrastaron autoridad correcta y ajena. Se amplió la selección a custodia de evaluación, proyecciones y recuperación. Los recuentos se solapan y no se suman. Es regresión de las áreas afectadas. Sigue pendiente la regresión global del candidato instalado.

La nueva huella del observador justificó cotejar solo el recorrido afectado del espejo de simulación (evidencia local), sus ocho ramas y doce controles. Se comprobó de nuevo la huella sin repetir el recorrido tras ajustar el emisor. No se repitió la simulación de 400 filas. La matriz de preparación (evidencia local) verifica 50 bloques y 400 combinaciones sin cargar texto ni referencias de campaña.

Transición de Madrid (evidencia local) con las 21 sustituciones comprobadas por bytes y cuatro rutas conservadas. Auditoría de los dos perfiles (evidencia local) con 1.757 y 1.723 archivos, misma matriz, linaje, celdas, regiones y orden de 1.671 candidatos. Los diez recursos HTTP del servicio activo (evidencia local) coinciden con el perfil sucesor. La configuración activa conserva el anterior. Falta la promoción y nueva calificación de los servicios.

Se cotejaron 42 y 41 huellas de los paquetes científicos (evidencia local). La revisión de contenido (evidencia local) contrastó 48 pares de etiquetas frente a 24 antecedentes, 11 exclusiones y la propuesta de exclusión inactiva. No constan coincidencias exactas para los dos casos ni ratificación. De 11 entradas de serie, diez tienen miniatura, incluidas las dos propuestas. Las seis ortofotos conservan su huella. Los seis sectores caen dentro de la extensión WMS, pero solo una etiqueta está cubierta por el índice de levantamiento de precisión. Ninguno aporta incertidumbre acreditada de cámara. La plantilla agrupada (evidencia local) solicita cámara, perspectiva y contraste reservado de los dos casos actuales. La recepción de calibración (evidencia local) sigue con cero posiciones declaradas, 15 pares sin datos y cero trazas completas. No se abrieron particiones reservadas. No se han inferido posiciones de cámara de la cartografía o de etiquetas de los objetos.

**Presupuesto sin nueva muestra protegida.** La [serie ordinaria reciente](#estimación-de-recursos-tras-la-serie-v14) extrapola 90,29 h con 600 respuestas de 30 s y 18,04 GiB parciales, excluyendo el archivo privado del observador y evidencias adicionales de Atlas. El [modelo de planificación anterior](LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-provisional-de-los-50-bloques) incluía transferencias y márgenes distintos, con 103,20–163,52 h secuenciales. No fusionar series. Los 97,46 GiB libres en el último control no acreditan el margen final. Para actualizarlo hacen falta ocho cierres protegidos del mismo bloque, latencias por etapa, llamadas, reanudaciones, espera de cuota, liberaciones y bytes asignados por área. Ninguna de estas estimaciones fija la duración oficial.

## Automatización protegida del 15 de diciembre

**Corte posterior a las 15:25 CET.** Base Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales identificados por el inventario del corte (evidencia local). Estado del host (evidencia local) con GB10, controlador 580.196.07 y los cuatro servicios activos. No se repitieron consultas ordinarias, la simulación de 400 filas ni una operación autorizada anterior. Se mantiene la información de la serie v14.

| Prueba | Resultado y alcance |
|---|---|
| Aislamiento de GPU | AppArmor en modo obligatorio. El primer ensayo falló por descriptores desconectados tras crear el namespace. La [corrección](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#candidato-de-aislamiento-del-15-de-diciembre) cubre el registro y las dos rutas del nombre principal. Dos montajes (evidencia local) con 2.975 enlaces del entorno, cambio del nombre del hilo y ocho controles negativos. El diario conserva denegaciones iniciales de atributos del intérprete y cinco aperturas de escritura rechazadas. Las otras tres quedan bajo el montaje de solo lectura. |
| Controlador CUDA | El inventario inicial rechazó el ejecutable de Python actualizado. Se comprobaron por separado la huella nueva y el cierre anterior de 22.172 archivos. El alcance nuevo (evidencia local) quedó sin emitir. A las 16:01:55 permanecía un contexto externo de 170 MiB. StageLease libre, Ollama sin modelos y paquete ausente. Cero inicializaciones e inferencias nuevas. |
| Permisos | [Recorrido de desarrollo](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_trajectory_scope.py) de 18 posiciones con interrupción tras la primera publicación, once despachos simulados distintos, tres concesiones y cuatro posiciones locales. Dos reaperturas del cierre y revocación en ambos buzones. El ensayo no emite credenciales reales. Falta integrar los productores custodiados y las ramas de revisión en el perfil protegido. |
| Observador | Precomprobación (evidencia local) con tres huellas instaladas correctas y tres recursos de red ausentes. La prueba de proyección usó 50 expedientes artificiales, una sola pregunta local y lectura de caché. Los originales permanecieron fuera de la entrega. Se comprobaron soporte alterado, veto de gasto adicional, plazo y límite. El CLI 0.172.0 (evidencia local) reconoció las siete funciones desactivadas (evidencia local) con HOME temporal. Sin conexión de cuenta ni generación real. |
| Interrupciones | El [controlador](../tests/test_factorial_runtime_adapter.py) recuperó un inicio persistido tras la muerte del hijo de prueba. El límite de un alta pasó a cero. Se rechazaron reinicio sin delegación, revocación, OOM simulado, cancelación y salida definitiva. La indisponibilidad de transporte y cuota conserva el margen de cierre. |
| Regresión desde directorio nuevo | Registro de ejecución (evidencia local) con 44 paquetes instalados sin red y versiones cotejadas (evidencia local). Pasaron 602 pruebas y nueve subpruebas. El control de admisión por cuota descubrió una prueba con manifiesto vacío. La primera integración también reveló dos vistas de prueba sin dispositivos, una sin permiso y una lectura incorrecta de la reserva inicial. Se corrigieron y se repitió el conjunto. |
| Equivalencia parcial | El espejo actualizado (evidencia local) incorpora el ejecutor y el control de texto. El anterior permitía un identificador reservado en un literal de prueba. Pasaron doce comprobaciones adicionales y ocho cierres recuperados (evidencia local) con 104 alteraciones rechazadas, reutilización de prefijos admitidos, cero modelos y cero autorizaciones. No se midió una duración física de campaña. |

### Promoción cartográfica aislada

El [perfil de fase 3](../fases/03_catalogo/perfil-madrid-20261014.json) resuelve 25 referencias en `data/processed`. Las 21 sustituciones verificadas preservan los demás campos. Comprobación de contenido (evidencia local) de 1.757 archivos en el recorrido con orígenes y 1.723 en el local. Se comprobó el PBF, las dos extracciones OSM regionales y los derivados. Se mantuvieron orden, celdas, regiones, matriz FP32 de 1.671 × 768 y linaje. SHA-256 de la matriz `be4ae3956ebe50d297f382df92b57c35d819afdde9fd6ecec808aaa953fa8192`.

El ensayo (evidencia local) arrancó tres instancias sucesivas del backend real con almacenes temporales y consulta de aprobaciones desactivada. Un contenedor Nginx sin red externa, sin puertos publicados y sin capacidades consultó por socket Unix la salud y configuración y sirvió las diez capas con el contenido previsto. Secuencia de perfil original, sucesor y original. La primera comparación encontró la diferencia de huella esperada. Se exigió la huella correspondiente a cada arranque y la igualdad de los demás campos. Se retiraron los contenedores temporales. Sigue pendiente la selección en el despliegue protegido. No se alteró el 8080.

### Custodia científica y recuperación de fuentes

Las valoraciones humanas recibidas se conservan. Los controles de las seis bandas y los 15 pares se probaron con datos de prueba y 19 archivos sintéticos. La hoja recibida (evidencia local) carece de posiciones. La independencia de los dos expedientes exteriores y las cámaras siguen sin ratificar. No se consultaron las particiones reservadas.

Se integraron tres ficheros de pruebas y se añadieron un perfil y un comando de cuenta. El cotejo cubre 2.264 archivos regulares, 57 enlaces, 84 Markdown y 11 guías de 21 apartados. Se detectaron 10.054 relaciones estáticas y ningún cuerpo de prueba idéntico bajo el criterio del analizador. La ausencia de una referencia estática no justificó ninguna baja. La revisión de fuentes (evidencia local) y el incremento (evidencia local) quedan en el área privada. La reconstrucción parte del corte de recuperación anterior y excluye memoria, activos externos, pesos y credenciales. Sigue pendiente la regresión final tras la calificación.

## Validación de personal-psi-v14 en Chromium

15 de diciembre de 2026, hora de Madrid. La serie nueva comenzó después del corte de las 14:00. Se comprobaron las huellas desplegadas (evidencia local) y del cliente de prueba (evidencia local). Se usó Chromium 159.0.8154.6 en la LAN. El coste incluye desde el envío hasta que se ve el resultado en el navegador. La recarga y el contraste posterior se temporizan aparte.

| v14 | Alta y entrega | Tiempo hasta Top-10 | Liberaciones | Incidencia conservada |
|---|---:|---:|---:|---|
| V05 | 1/1 | 1.549,145 s | 19 | Falta de cobertura y dos preguntas seleccionadas |
| V01 | 1/1 | 145,721 s | 2 | Falta de cobertura |
| V02 | 1/1 | 146,571 s | 2 | Falta de cobertura y OSM sin señal efectiva |

**Estabilidad ordinaria cerrada en desarrollo.** Los tres envíos (evidencia local) dieron tres altas y tres entregas parciales en la misma versión. Las 23 operaciones tienen terminal correcto y liberación verificada. Se mantuvo la advertencia y el resultado en el navegador. El [balance anterior](#balance-del-15-de-diciembre) de 15 entregas en 30 altas de 33 envíos, incluidas 3/4 en v13, queda separado. Las ocho variantes ya tienen al menos dos entregas ordinarias considerando el historial funcional. Solo tres se ensayaron con la política actual. El tamaño de la serie no permite estimar disponibilidad a largo plazo.

**Consultas sucesivas.** V01 y V02 se ejecutaron en una misma pestaña con las descripciones b1 y b2, sin diálogo ni VLM. Entre ambas se verificaron formulario limpio, ausencia de candidatos y respuestas anteriores y cambio de selector. OSM informó `no_effective_osm_signal` en V02 y se conservó el orden de entrada. El aviso transitorio de variación de memoria fue seguido por una ventana válida de 60,487 s y 33 muestras. Se cotejaron los estados reabiertos (evidencia local) frente a las respuestas originales. V05 y V01 ya archivadas, V02 todavía servida por su controlador. El 8080 respondió en local y LAN, Atlas mantuvo sus cuatro servicios activos y StageLease quedó libre.

**Muestreo adicional.** Los 920 registros independientes (evidencia local) abarcan de 14:50:11 a 15:20:49 CET desde parte de la admisión inicial de V05. Mínimo de 108,18 GiB disponibles. Entraron 169 páginas de swap, sin salidas, recuperación directa ni muertes por OOM. Los acumulados PSI de memoria `some` y `full` crecieron 1 µs cada uno. Sus medias de diez segundos permanecieron en 0,00. Las observaciones del host no atribuyen la actividad a un proceso concreto.

**V05.** Se abrió otra sesión con la misma descripción y ficha de desarrollo de la V05 detenida. Se conservaron literalmente los tres pares pregunta–respuesta al pasar de E0 a E3. Hubo cuatro consultas nuevas de Qwen y cuatro recuperaciones físicas de CrossText2Loc. En cada etapa se verificaron las 1.671 entradas únicas y ordenadas, la reserva de 50 y la ausencia de GT. La captura del mapa (evidencia local) conserva el Top-10 final. El aviso de falta de cobertura de E0 mantiene el resultado parcial. No se midió precisión.

Las ocho operaciones de DQ dieron cinco propuestas vetadas por `unsupported_modifier`, dos preguntas seleccionadas y una generada con guía y admitida. En Q1 se vetó la referencia a la escultura «en el centro de la plaza». La evidencia vinculaba la escultura a «centro» y la plaza aparecía en otra oración. En Q2 y Q3 persistieron vetos incluso con «en el centro». El filtro puede ser conservador. La pregunta final sobre el material prescindió de ese complemento. La última V08 previa tuvo dos generaciones admitidas y una selección tras vetar un atributo sin verificar y una relación no respaldada. No se ajustó el revisor con estas consultas.

Se verificaron tres revisiones automáticas. Las preguntas publicadas versaron sobre disposición de las farolas, forma de los balcones y material de la escultura. La ficha carecía de soporte para las tres. El auxiliar aislado de desarrollo respondió «No puedo confirmarlo.» en cada turno. Se recuperó el borrador tras recargar Q1. Estas respuestas no acreditan B-11 ni añaden expedientes independientes a DialogueVPR.

Los [cierres de Q2](MEMORYGUARD_GB10_AUDIT.md#contraste-prospectivo-de-v05-con-personal-psi-v14) verifican salida, acuse, liberación y desaparición de procesos y cgroups. El caso del 1 % residual sigue sin una repetición física. La consulta v13 se conserva detenida en E1. No hubo cambios de política ni reintentos de llamadas consumidas.

### Automatización y límites del ensayo

El [perfil mínimo de hilos](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#candidato-de-aislamiento-del-15-de-diciembre) superó el análisis de sintaxis. El ensayo anterior a su carga en el kernel dio 55 pruebas correctas y una omitida. La negativa en namespace real conserva el veto. No se repitió la reserva. El perfil sigue pendiente de prueba positiva, sonda CUDA supervisada sin pesos y recalificación.

La comprobación local del observador usó un doble de `codex exec` para Q1–Q3 con recuperación de la respuesta en cada reinicio y rechazo de herramientas, recibos incompletos y alteraciones del registro de campo. Se cotejaron el binario de Codex 0.172.0 y el inspector de cuota del release. La unidad sigue activa en modo de custodia. No estaban disponibles el namespace de salida ni su fichero de resolución. Faltan el [egreso verificado](PGX_ACTIVACION_OPERATIVA.md#entrega-sellada-para-revisión-de-red), la autenticación y la cuota del observador separado, tres concesiones y recibos reales. Cero intercambios acreditados en esta intervención.

El [contraste de separación](../fases/05_experimentos/Calibraciones/validar_separacion.py) se amplió para admitir una tabla privada de otras posiciones, conservando el umbral de 25 m para las seis nuevas y 100 m de separación. Se probaron distancias de frontera, radios grandes, datos faltantes y rechazo de campos ajenos. El conjunto de 122 controles (evidencia local) es de software. No acredita la posición de ninguna cámara.


### Instalación y equivalencia de desarrollo

El ensayo en limpio (evidencia local) restauró el árbol propio fuera del repositorio y reconstruyó un entorno de Python 3.12.3 sin red con 44 paquetes. El listado instalado coincidió con el bloqueo original y pasó la comprobación de dependencias. Se verificaron 767 pruebas y 32 subpruebas de memoria, pasarela, aislamiento, observador, permisos, prefijos, latencia, recuperación, calibraciones y dobles de extracción. La prueba positiva del perfil de GPU quedó omitida. Esta selección abarca el cambio actual. La regresión global del candidato protegido sigue pendiente.

El perfil de simulación (evidencia local) `c15de12c50a97b880257187654810d6490a981c5f70cd3e34f23fc57e866ca1f` conserva la selección y los tres ajustes con 96 archivos y 36 compartidos. La prueba de integración separada (evidencia local) recuperó ocho terminales, tres reinicios con revisión pendiente y tres tras escribirla. V02–V04 y V06–V08 aprovecharon prefijos en el ensayo. Se verificaron reserva de 50, Top-10 y 104 rechazos ante alteraciones. La parte sintética de B-11 usó una galería de 256 y tres respuestas. Cero modelos, concesiones reales, filas protegidas y accesos al GT. No se repitió la simulación de 400 filas. Falta acreditar equivalencia física y autorización de reutilización en el bloque real.

### Estimación de recursos tras la serie v14

La serie v14 aislada (evidencia local) carece de cinco brazos para una proyección completa. Como escenario de planificación se tomó el tiempo de la entrega ordinaria más reciente de cada variante, v14 en V01, V02 y V05, versiones previas en los otros cinco brazos. Son descripciones distintas y solo entregas. No se combinan tasas de finalización. El cálculo reproducible (evidencia local) conserva las huellas y costes por variante (evidencia local).

Multiplicar la suma de las ocho duraciones por 50 da **85,60 h** secuenciales sin reutilización. Sustituir 0,31 h de espera local por 600 respuestas de 30 s da **90,29 h**. Los ocho directorios de consulta y sus recibos de StageLease ocupan 387.485.696 bytes asignados, unos **18,04 GiB** para 50 repeticiones. Se excluyen pesos, activos comunes, archivos del observador, evidencias adicionales de Atlas, copias, fallos y tiempos sin permiso o cuota. No es una medición de ocho variantes pareadas ni un compromiso de duración o espacio máximo. Sustituirla por la medida del primer bloque protegido con el [monitor de fase 6](../fases/06_analisis_documentacion/latencia_factorial.py).

## Presión de memoria y continuidad del 8080 en GB10

14 y 15 de diciembre de 2026, horas de Madrid. [Auditoría de señales, umbrales, cierres y recuperación](MEMORYGUARD_GB10_AUDIT.md). Los ensayos se limitan al desarrollo ordinario del [8080](http://IP_PRIVADA:8080/#dialogue). Se conservan las reservas protegidas en su estado previo. No se usaron las 50 descripciones oficiales ni se inició la campaña.

### Balance del 15 de diciembre

En la auditoría de 30 altas de los dos días (evidencia local) cada entrega tiene el recorrido físico de E0 o de E0–E3, 1.671 candidatos, reserva de 50, Top-10, recarga y mapa. La síntesis (evidencia local) distingue el coste de las consultas fallidas. Las dos cancelaciones deliberadas y las sondas aisladas se llevan aparte. Las 15 entregas conservan el indicador parcial de cobertura o refinamiento. No se midió acierto geográfico. Cada sesión nueva se cuenta de forma independiente, incluidas las abiertas después de cambiar una regla.

| Alcance | Envíos | Rechazo previo | Altas | Fallos tras alta | Entregas | Entregas por alta | Liberaciones |
|---|---:|---:|---:|---:|---:|---:|---:|
| 15 de diciembre | 21 | 1 | 20 | 12 | 8 | 40,0 % | 121 |
| 14 y 15 de diciembre | 33 | 3 | 30 | 15 | 15 | 50,0 % | 213 |
| Solo v13, incluida arriba | 4 | 0 | 4 | 1 | 3 | 75,0 % | 32 |

En ambos días, 15/33 envíos entregados (45,5 %). Siete STOPPED_MEMORY, tres FAILED, tres revisiones no disponibles, una interrupción de trabajador y una entrada inválida de la primera versión del observador de prueba. Los fallos y rechazos previos costaron 114,64 minutos. Los recibos de reserva son distintos y no se solapan. De once ventanas agotadas se recuperaron nueve operaciones en siete sesiones. Tres de esas sesiones llegaron al mapa. En el día 15 se recuperaron siete operaciones en cinco sesiones, con una de esas sesiones entregada. Tres liberaciones de los dos días necesitaron conciliación posterior, dos de ellas el día 15. La liberación por sí sola no convierte una consulta en entrega.

| Etapa | Terminales correctos hoy | Terminales correctos en ambos días | Mediana de ocupación de la reserva hoy |
|---|---:|---:|---:|
| Qwen de texto | 32/35 | 57/60 | 38,11 s |
| CrossText2Loc CPU FP32 | 29/31 | 52/55 | 17,26 s |
| DQ-Pilot | 30/33 | 54/57 | 37,67 s |
| Revisor local de preguntas | 15/17 | 30/32 | 19,40 s |
| VLM final | 5/5 | 8/9 | 48,04 s |

Solo en las entregas se verificaron 36 pares nativos de Qwen y CT2L, 15 preguntas generadas aceptadas y seis seleccionadas tras revisión. Se comprobaron tres preguntas propias en V06 9252c522 y V07 1f9f52ff. V05 y V08 siguen sin cumplir ese criterio. Una propuesta válida para el trabajador puede ser vetada semánticamente. En f400f2b7 se conservó el resultado de E1 tras detenerse Q2. El observador funcional estaba aislado con una ficha de prueba previa. El [servicio protegido de observación](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#recuperación-de-servicios-el-15-de-diciembre) sigue en modo de custodia.

### Latencias del 15 de diciembre

Segundos de cada estado, con esperas incluidas. La columna de revisión incluye la espera de dictamen. El total va desde el envío hasta la vista de resultado e incluye cola, espera de respuesta y actualización del navegador. La verificación adicional de la recarga se hizo después.

| Sesión | Alta | Qwen | CT2L | Panel | DQ | Revisión | Respuesta | OSM | VLM | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V01 7c5dc1a5 | 63,9 | 55,0 | 26,6 | — | — | — | — | — | — | 147,54 |
| V02 b274816c | 74,0 | 54,6 | 26,5 | — | — | — | — | 0,1 | — | 158,56 |
| V03 df03ae2b | 63,6 | 55,2 | 26,5 | — | — | — | — | — | 125,8 | 271,89 |
| V04 f8fe1baf | 66,0 | 57,1 | 26,5 | — | — | — | — | 0,1 | 157,5 | 307,99 |
| V04 3218c0a2 | 63,7 | 64,6 | 26,6 | — | — | — | — | 0,1 | 103,1 | 258,89 |
| V06 d76cbdd7 | 66,5 | 355,0 | 105,9 | 20,7 | 811,3 | 90,8 | 5,4 | 0,3 | — | 1457,51 |
| V07 1f9f52ff | 66,4 | 368,3 | 107,0 | 22,1 | 303,8 | 89,0 | 4,6 | — | 110,8 | 1074,42 |
| V08 d776ecb1 | 66,4 | 345,6 | 107,0 | 21,1 | 509,5 | 91,8 | 6,8 | 0,4 | 108,2 | 1258,84 |

El presupuesto actualizado (evidencia local) suma las medias de las entregas de cada variante y multiplica por 50. Da 81,24 h con los tiempos locales de respuesta y 85,93 h al sustituirlos por 30 s por respuesta. La suma de los extremos observados da 74,14–88,34 h. No es un intervalo de confianza. Si se imputase por brazo el coste fallido admitido por entrega del periodo de depuración, añadiría 50,49 h. No se prevén esos reintentos como política experimental. Mantener el [presupuesto secuencial de planificación](LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-provisional-de-los-50-bloques) hasta medir un bloque protegido.

### Publicación y recuperación del 15 de diciembre

A las 13:28 CET se publicó la v14 ordinaria tras el [contraste de MemoryGuard](MEMORYGUARD_GB10_AUDIT.md#evidencia-al-cerrar-las-inferencias). Se conservaron la copia anterior (evidencia local), las huellas (evidencia local) y el registro de publicación (evidencia local). Se verificaron arranque y disponibilidad en local y en la LAN. Los ocho envíos de comprobación de la publicación fueron simulados. Las últimas cuatro consultas con inferencias correspondieron a la v13. No se hizo otra consulta real antes del cierre.

Después de retirar los controladores y publicar el cambio, se leyeron desde la LAN los 30 expedientes archivados (evidencia local). Se cotejaron identificador, descripción, módulos, estado, código de parada, rondas, turnos y rankings contra la última respuesta obtenida en Chromium. Coincidieron los 15 Top-10 completos y el estado conservado de V05 tras E1. No hubo envíos al modelo ni recuperación de permisos.

**Regresión local.** La extracción temporal de fuentes (evidencia local) conservó las seis fases. Pasaron instalación y compatibilidad de las dependencias fijadas, 46 puntos de entrada, cohorte sintética, cartografía, siete configuraciones Compose, pruebas y compilación del frontend. El lanzamiento conjunto (evidencia local) quedó con salida distinta de cero. El paquete de fuentes carecía del contexto Git y del fichero histórico que una prueba extrae de Git. Cuatro comprobaciones de integración necesitan CLIP o el archivo H30 local. Se resolvieron las incidencias de entorno por separado, sin modificar pruebas ni volver a ejecutar la batería completa.

- Contraste en exportación (evidencia local). Se inicializó un Git temporal y se suministró la versión histórica a través de su fixture de pruebas con SHA-256 verificado. Pasaron el control de raíz común de StageLease y los tres casos históricos.
- Integración local (evidencia local). Pasaron las cuatro comprobaciones con sus dependencias locales y la de raíz común en el checkout real.
- Ocho variantes simuladas (evidencia local). Se reconstituyó por huella el perfil de simulación `0cc5fdcf…` con 30 diferencias frente al árbol ordinario (evidencia local), incluida la identidad del socket en el supervisor. Se comprobaron también los datos de prueba de carga E0 en CPU. La versión instalada de Atlas y la integración protegida del candidato quedan fuera de esta regresión.
- Informe (evidencia local), archivos del día (evidencia local), salud del servicio (evidencia local) y corte incremental (evidencia local) de uso local. La restauración requiere el paquete de base del 13 de diciembre. El material privado queda fuera de Git.

### Correspondencia entre la interfaz y el ejecutor

El 15 de diciembre se generó en una carpeta temporal el perfil de simulación 7c59743e (evidencia local) a partir de la plantilla original y del código posterior a la publicación de la v14. Ambos controladores de desarrollo generaron las mismas 36 fuentes compartidas. Se comprobó la prohibición de despacho. Frente a la referencia 0cc5fdcf (evidencia local) cambió el contexto generado de DQ. Frente al perfil 1ad53cbd del 13 por la noche coinciden los 96 archivos, las 36 fuentes y los tres ajustes. Solo cambia en la receta la huella de `personal_8080_case.py`.

Se recuperaron los ocho cierres de simulación (evidencia local), con las mismas respuestas de prueba, reaperturas, proyecciones y rechazos ante 104 alteraciones de los recibos y los estados. Las 110 alteraciones del día 13 corresponden a otra prueba, la del contrato del perfil. El ejecutor simulado conserva el supervisor de la plantilla, anterior al ajuste de la identidad del socket. No hubo permisos, GT, llamadas a modelos ni despachos protegidos.

La comparación de fuentes de las sesiones (evidencia local) comprende las 15 entregas y la V05 f400f2b7 detenida. Se cotejaron los hashes de los ficheros vinculados por el controlador principal. La presencia de un fichero en el alcance no prueba que llegase a ejecutarse.

| Sesiones ordinarias | Fuentes idénticas | Distintas | Fuera de esa modalidad |
|---|---:|---:|---:|
| Ocho sin diálogo | 33 | 1 | 2 del revisor |
| Cuatro con diálogo del 14 | 31 | 5 | 0 |
| Cuatro con diálogo del 15, incluida la parada | 30 | 6 | 0 |

Se reprodujeron exactamente las 52 diferencias (evidencia local) contabilizadas entre sesiones. Proceden del espaciado JSON compacto de Qwen, el vocabulario y la admisión de preguntas, el revisor y, el día 15, su imagen CPU y su supervisión. La V06 matinal incluía el ajuste de espera. Las tres sesiones posteriores incluían también el de cierre. Estas transformaciones pueden cambiar una salida. Se conserva la selección del candidato experimental y queda pendiente contrastar el recorrido autorizado con sus propias fuentes. No trasladar automáticamente los resultados ordinarios a ese perfil.

### PGX compartida el 15 de diciembre

Se partió de un contexto previo de 170 MiB con ocupación de GPU y memoria observadas del 0 %. El [análisis de recursos](MEMORYGUARD_GB10_AUDIT.md#15-de-diciembre-de-2026--coexistencia-del-8080-ordinario) detalla la exclusividad por perfil, las lecturas de swap, las versiones de Python y NVIDIA y los cambios de criterio. Cada envío tiene un identificador nuevo. Solo se contabilizan como entregas las sesiones terminadas con ranking confirmado y representación en el mapa.

| Envío V04 | Total s | Resultado | Reservas liberadas |
|---|---:|---|---:|
| 6e36f8fb | 269,40 | HTTP 409 durante la espera de admisión, sin sesión de modelo | 0 |
| a1b5bc89 | 259,40 | Qwen liberado. CT2L interrumpido antes del despacho | 1 |
| 05a0e249 | 153,18 | STOPPED_MEMORY en el monitor histórico de CT2L | 2 |
| 4f555ad5 | 147,11 | FAILED por la huella de Python en CT2L | 2 |
| f8fe1baf | 307,99 | Resultado parcial de E0, diez puntos y mapa tras recarga | 3 |

El cotejo de f8fe1baf (evidencia local) confirmó 66,03 s hasta la admisión. Qwen generó durante 12,61 s. CT2L ejecutó una carga y una codificación. OSM no obtuvo señal efectiva y VLM estudió dos vistas sin ajuste discriminante. Los tres intervalos entre claim y liberación fueron 41,33, 17,22 y 95,04 s. Se verificaron 1.671 candidatos, reserva de 50 y orden final conservado. Una segunda pestaña sin canal de eventos observó el avance (evidencia local) mediante consultas de estado. Se verificaron 22 interrupciones de la conexión, cero POST desde esa pestaña y reconexión. La vista principal acreditó el resultado y la recarga.

La comprobación de CPU del ejecutor, recuperación, B-11, supervisor, observador, revisor y cartografía pasó 346 pruebas. Las dos sondas optativas de montaje pasaron al habilitarlas en la ejecución aislada de nueve pruebas (evidencia local). La sonda GPU acredita que el perfil anterior sigue denegando la operación de nombrado de hilo. Sigue pendiente resolver esa restricción en un candidato de Atlas y comprobar CUDA bajo supervisión.

### Segunda serie en la PGX compartida

La auditoría intermedia (evidencia local) conserva cada envío con su versión. Las paradas se investigaron antes de lanzar otra sesión. Los cambios de la sonda de DQ, el contenedor y las comprobaciones de salida se detallan en la [auditoría de recursos](MEMORYGUARD_GB10_AUDIT.md#la-comprobación-de-dq-antes-de-cargar-pesos).

| Sesión | Variante | Admisión s | Total s | Resultado | Liberaciones |
|---|---|---:|---:|---|---:|
| 1fd717e2 | V08 | 63,72 | 252,64 | E0 guardado. Veto de DQ antes de cargar Q1 | 3 |
| 6ef1a1e1 | V08 | 66,15 | 269,82 | Q1 generada, faltaba la imagen local del revisor | 3 |
| 139109bf | V08 | 66,45 | 120,98 | Entrada de página tras el acuse de Qwen, E0 sin validar | 1 |
| 0fbbd935 | V06 | 66,15 | 283,95 | Entradas de páginas al salir el revisor de Q1 | 4 |
| d76cbdd7 | V06 | 66,46 | 1457,51 | E3 y mapa, tres respuestas, OSM sin señal efectiva | 18 |
| 02245564 | V08 | 63,85 | 1079,33 | E2 guardado, postflight fallido del revisor de Q3 | 14 |
| cfbd42f4 | V08 | 66,29 | 676,53 | Dos respuestas. Qwen E2 se detuvo tras dos lecturas del host y se mantuvo el ranking de E1 | 9 |
| d776ecb1 | V08 | 66,37 | 1258,84 | E3 y mapa, dos preguntas generadas y una elegida. OSM y VLM preservaron el orden | 17 |
| b274816c | V02 | 74,04 | 158,56 | E0 y mapa. OSM sin señal efectiva | 2 |
| 7c5dc1a5 | V01 | 63,94 | 147,54 | Repetición literal con las mismas primeras 50 y diez finales | 2 |
| 6d000024 | V07 | 75,81 | 128,52 | Lectura de 96 KiB durante Qwen E0, sin ranking | 1 |
| b8bb30c7 | V07 | 66,28 | 541,92 | E1 preservado. El postflight de DQ tras Q2 detectó 53 entradas y el supervisor concilió | 7 |
| 1f9f52ff | V07 | 66,41 | 1074,42 | E3, tres generaciones de DQ admitidas, tres respuestas, VLM y Top-10 tras recarga | 15 |
| f400f2b7 | V05 | 74,27 | 968,63 | Una respuesta y E1. Al salir DQ en Q2 se observó 1 % de GPU sin descriptores propios | 11 |
| df03ae2b | V03 | 63,55 | 271,89 | Un ajuste positivo en dos vistas, las mismas diez ubicaciones en el mismo orden | 3 |
| 3218c0a2 | V04 | 63,68 | 258,89 | E0 y mapa, sin señal de OSM ni ajuste discriminante de VLM | 3 |

En d76cbdd7 maduraron las tres ventanas que inicialmente agotaron 63 s. Hubo cuatro pares físicos de Qwen y CT2L y siete operaciones de DQ. Se aceptó la primera generación. Las propuestas de Q2 y Q3 encontraron vetos por modificador, atributo o redundancia y terminaron en selección controlada. Las tres respuestas permiten comprobar la continuidad de E0 a E3. Solo una pregunta cuenta como generación admitida.

En el cotejo hasta V07 (evidencia local), d776ecb1 completó E0–E3 con cuatro pares nativos, cinco operaciones de DQ, tres revisiones y una operación del VLM final. Dos avisos separados en DQ de Q1, por dos y una páginas, quedaron confirmados a los 1,048 y 1,056 s sin otro lanzamiento. En V01 se comprobaron dos UUID independientes, cuatro huellas de operación distintas y la misma huella del Top-10 ordenado `dfd44ddd52e85946a14be625cc747e7297c7ad97935a8619cc25a74d90f3e033`.

### Cancelación, reanudación y simulación de planificación

La cancelación de prueba de V01 f0f50800 recibió HTTP 200 durante la preparación textual. La condición de vigencia mezclaba identidad con cancelación y la sesión terminó en WORKER_INTERRUPTED a los 90,50 s. El expediente se conserva. La [pasarela](../scripts/serve_personal_8080.py) comprueba la secuencia de cancelación, la identidad de la operación, el plan y montaje sellados, el conjunto de archivos y la ausencia de intención, unidad, ejecución y reserva antes de aceptar ese cierre histórico. La primera verificación del alias de sesión no coincidió con la ruta física del acta. Ahora se comprueba la ruta original del controlador.

En las consultas nuevas se distingue ese caso de una divergencia de identidad. La segunda prueba (evidencia local) de V01 0dd26477 terminó con USER_CANCELLED y sin resultado ni reserva. La recarga mantuvo la cancelación y Chromium aceptó el cambio a V08. Estas dos pruebas intencionales quedan fuera de la tasa de entrega.

El ensayo sintético (evidencia local) reprodujo la planificación de 50 bloques ficticios con ocho brazos cada uno, 25 por región y reparto 8/9/8. Se pausó en 17, sin operación abierta, y se retomaron 383. La reapertura no generó filas. Coincidieron por huella los 803 archivos de manifiesto, inicios, terminales y cierres. Se comprobó aparte el bloqueo transitorio que registra el PID y las horas de cada acceso. La evaluación y el informe de latencia se hicieron sobre datos simulados sin modelos, credenciales ni ubicaciones oficiales. El [plan de desarrollo](../fases/05_experimentos/Evaluacion_factorial/README.md) distingue esa prueba de recuperación de las acreditaciones pendientes.

### Primera serie de inferencias tras la recalibración

Chromium 159.0.8154.6 en la LAN. Versión base del repositorio `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales. Los manifiestos de la auditoría identifican el código efectivo. Los resultados privados por operación (evidencia local) contienen los identificadores completos, hashes, tiempos de preflight, ejecución, postflight y liberación, procedencia de preguntas, módulos y advertencias. Se conservaron las entradas y fichas previas (evidencia local) y el segundo observador (evidencia local). El observador de desarrollo sin acceso a los rankings responde desde las fichas o se abstiene. No es el testigo acreditado.

| Versión ordinaria | Variante y sesión | Admisión s | Total s | Resultado del envío | Operaciones liberadas |
|---|---|---:|---:|---|---:|
| v1 | V06 9252c522 | 66,91 | 946,36 | E3, tres preguntas generadas. OSM sin señal efectiva | 14 |
| v1 | V08 b697de8c | 64,17 | 412,48 | STOPPED_MEMORY en el cierre de CT2L E1 | 6 |
| v2 | V08 249266f4 | 66,46 | 761,02 | INVALID_TEXT. Segunda respuesta reiterada por el primer observador | 10 |
| v2 | V08 172cd944 | 64,13 | 1.394,51 | E3, dos generadas y una elegida. OSM y VLM sin ajuste | 18 |
| v2 | V01 b3947d82 | 63,88 | 146,71 | E0 y recarga durante la interpretación | 2 |
| v2 | V03 c853a807 | 64,08 | 261,40 | E0 y VLM sin ajuste discriminante | 3 |
| v2 | V05 146d081f | 64,82 | 1.234,83 | E3, dos generadas y una elegida | 16 |
| v2 | V02 4ab21a5a | 63,65 | 156,74 | E0, 49 ajustes positivos OSM | 2 |
| v2 | V07 de2a95a1 | 64,31 | 1.387,95 | E3, dos generadas y una elegida. VLM sin ajuste | 18 |
| v2 | V04 7139a9dc | 64,18 | 246,96 | STOPPED_MEMORY en VLM. Conciliación automática | 3 |
| v3 | V04 0299d1e4 | Sin alta | 36,92 | HTTP 503 al inicializar NVML | 0 |
| v3 | V04 e01d4260 | Sin alta | 269,48 | HTTP 409 por presión real durante la espera | 0 |

**Balance del 14 de diciembre.** Siete resultados entre doce envíos (58,3 %) y entre diez sesiones admitidas (70 %). Hubo dos fallos previos al alta y tres terminales detenidos. La mediana de las siete entregas fue 946,36 s. Las cuatro con diálogo superaron el objetivo de 600 s. Las doce solicitudes incluyen cambios de versión durante el diagnóstico. Estas proporciones no estiman la fiabilidad de v3. Todos los resultados entregados figuran como `partial` por avisos de texto o refinamiento. No miden exactitud geográfica.

- En los siete cierres funcionales hubo 19 pares físicos Qwen y CT2L sin proyecciones. Los cuatro diálogos conservaron E0–E3, tres respuestas literales y cuatro rankings por sesión. Hubo 1.671 candidatos distintos por ranking, 50 en reserva y diez en la presentación final. Se verificaron mapa, recarga y procedencia de cada actualización.
- De doce preguntas servidas, nueve fueron generadas y tres elegidas por DQ-Pilot tras rechazos semánticos. En V05, V07 y V08 hubo selección, registrada como `dq_selected`. Solo V06 acreditó las tres generaciones. Los paneles autorizados de V05 tenían siete imágenes por ronda. Los otros tres diálogos completos usaron paneles vacíos permitidos por el perfil de desarrollo. Se conservaron los avisos del verificador, los vetos y las abstenciones. Tras la reiteración del primer observador se comprobó la correspondencia con el atributo solicitado y la no repetición antes de responder.
- Hubo dos recuperaciones previas al claim, Qwen E3 en V08 y Q3 en V05. Hubo además una conciliación automática posterior al fallo de V04. Esta última liberó la reserva sin transformar el fallo en éxito. La V03 5d210da2 conciliada al comienzo era previa a la serie.
- De las 92 operaciones se verificaron 90 terminales correctos y dos paradas de memoria. Las 92 tuvieron registros distintos, sin solapes, con proceso terminado, cgroup retirado y liberación cotejada. Incluyen 25 Qwen, 24 CT2L, 24 DQ-Pilot, cuatro VLM y 15 revisiones de pregunta. Las 15 revisiones tienen recibos independientes del monitor de las otras 77 operaciones.

### Latencias de los casos entregados

Segundos acumulados según el estado de cada etapa, incluidas sus esperas. Las revisiones, la interacción del navegador y la admisión se contabilizan aparte. Las duraciones de cierre de la última columna ya forman parte del recorrido. Se midieron de la escritura del veredicto a la publicación de la liberación. No se suman de nuevo al total.

| Variante | Texto | Recuperación | Panel | Preguntas | OSM | VLM | Cierres |
|---|---:|---:|---:|---:|---:|---:|---:|
| V01 | 55,9 | 25,4 | — | — | — | — | 16,1 |
| V02 | 60,3 | 25,4 | — | — | 5,8 | — | 16,1 |
| V03 | 54,1 | 25,4 | — | — | — | 116,9 | 24,1 |
| V05 | 353,4 | 102,2 | 21,7 | 587,6 | — | — | 129,0 |
| V06 | 356,6 | 102,7 | 13,1 | 311,6 | 0,3 | — | 112,9 |
| V07 | 359,7 | 102,4 | 32,1 | 600,6 | — | 131,5 | 145,2 |
| V08 | 363,0 | 102,4 | 16,0 | 622,3 | 0,4 | 131,8 | 145,2 |

### Comprobaciones y recuperación de la pasarela

El contraste ampliado (evidencia local) conserva 202 operaciones liberadas y 5.120 muestras del 14 de diciembre. Sobre las mismas lecturas v4 habría vetado nueve operaciones y v3 cinco. V07 confirmó en vivo uno de los cuatro cambios de decisión. No hay un resultado contrafactual completo para las otras tres. De 140 ventanas reconstruibles, 131 cumplían el criterio anterior y 140 el nuevo. Faltan muestras completas de otras 29. Las pruebas sobre v3 cubrieron 167 casos y 19 subpruebas, incluida la comprobación entre series de postflight. La regresión de referencia dio 351 pruebas, 58 subpruebas y 76 pruebas del frontend. Las suites se solapan.

El 15 de diciembre a las 09:29 CET, Nginx respondía 502. El día anterior la pasarela agotó el límite de cinco arranques al no poder abrir un temporal. El kernel registró avisos de OOM entre las 17:39:32 y las 17:40:32 sin identificadores del 8080 en esas líneas. No se atribuye causalidad a un proceso concreto. La última consulta de la serie había finalizado antes de las 17:21. Se restauró la pasarela con directorios temporales utilizables y 99 GiB libres en disco. La [configuración de usuario](../config/systemd/atlas-dialogue-personal-8080.service.d/40-reintento.conf) espacia los reintentos de la pasarela de 100 ms a 30 s. Se verificó la configuración efectiva y se observó un segundo arranque correcto tras 30,21 s en una unidad aislada. El arranque del servicio no envía peticiones ni recupera permisos consumidos.

Para restablecer el intervalo anterior se puede retirar únicamente el archivo `40-reintento.conf` de la carpeta de complementos de la unidad del usuario y ejecutar `systemctl --user daemon-reload`. Se conserva la unidad original (evidencia local). El estado HTTP de la pasarela y la disponibilidad de la GPU se verifican por separado.

## Uso repetido del 8080 en Chromium

14 de diciembre de 2026, horas CET. [Puerta de estabilidad](TFG_COMPLETION_ROADMAP.md#prioridad-obligatoria-del-14-de-diciembre--estabilidad-interactiva) abierta. En [el frontend de la LAN](http://IP_PRIVADA:8080/#dialogue), Chromium envía descripciones exteriores de desarrollo sin GT. Se excluyen conjuntos sellados y la futura cohorte. Ninguna ejecución cuenta para las 400. La prueba mide funcionamiento y trazabilidad. No estima exactitud geográfica.

### Estado de partida

- El relevo hizo una comprobación de ausencia de restos después de crear su propio entorno temporal. Se conservó la publicación y se conciliaron los servicios. La continuación consumió una autorización. Qwen falló al inicializar CUDA (304) en el entorno protegido. El indicio de escritura denegada en `/proc` procede de una reproducción independiente. La causa exacta de CUDA en ese montaje sigue abierta. Duración 41,927 s, cero consultas y ningún paso de CT2L. [Constancia de V04](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#cierre-del-14-de-diciembre-de-2026).
- Se comprobaron en lectura reserva, terminal sin salida, postflight, retirada del cgroup y liberación. El diario conserva el SHA-256 del checkpoint del custodio `782d06510e37614b65a837b130ef08dc77172b42502c0f0062e770769bfa6801`. No se repitió ninguno de los bloques ni se reutilizó el permiso.
- En la aplicación ordinaria, la [incidencia de presión de memoria](#estabilidad-del-frontend-ordinario-del-8080) ya se había conciliado. Quedaban controladores de sesiones cerradas. Ahora se cotejan identidad, unidad, cgroup, terminales y liberaciones antes de retirar un controlador. La consulta archivada permanece accesible. Las lecturas de continuidad pueden usar una decisión de estado mientras el checkpoint conserve su identidad y metadatos. Los recibos se verifican de nuevo al cerrar.
- Se acota la espera de admisión con información de estabilidad y se conserva el borrador. Una liberación textual diferida permite volver a comprobar el mismo postflight supervisado sin lanzar inferencia. Se mantienen los criterios de memoria, concurrencia, seguridad y tiempo de los modelos.

### Comprobación inicial anterior al cambio de perfil

Cuatro envíos consecutivos de desarrollo en una pestaña recuperaron 1.671 candidatos por consulta y mostraron diez resultados. Los cuatro conservaron avisos del comparador textual. El verificador OSM indicó falta de señal efectiva en V02 y V04. El VLM final no encontró ajuste discriminante en V03 ni V04. En ambos casos hubo inferencia física. Las cuatro recargas y la lectura posterior al cierre de controladores coincidieron con el resultado inicial.

| Variante | Admisión (s) | Envío a resultado observado (s) |
|---|---:|---:|
| V01 | 65,146 | 155,680 |
| V02 | 67,267 | 166,851 |
| V03 | 93,340 | 301,976 |
| V04 | 67,047 | 283,817 |

El primer control adicional de V05 recuperó Q1 y el borrador, aceptó una respuesta y terminó E1. Una segunda pestaña recibió HTTP 409 y conservó su descripción y configuración. Al cancelar mientras se preparaba Q2, el controlador devolvió `WORKER_INTERRUPTED` antes de publicar la intención de despacho. Se conservó el resultado parcial. El nuevo adaptador distingue la cancelación previa al despacho de una divergencia de identidad, de modalidad o de vigencia. Se restableció el cliente acotado de fotografías en el perfil ordinario tras detectar que heredaba la restricción a caché del ensayo. Los dos paneles de esta primera V05 tenían cero imágenes.

### Método de las dos baterías

La evidencia privada (evidencia local) incluye guion, capturas, peticiones, identificadores, estados y auditoría de recibos. Las fichas y reglas de respuesta se fijaron por SHA-256 antes de la primera pregunta. El observador de prueba recibe únicamente la pregunta, su ficha de escena y sus respuestas previas en un proceso aislado sin acceso a red ni a archivos tras activar seccomp. Devuelve una frase de la ficha o se abstiene. Es una prueba técnica independiente del observador oficial.

Para cada combinación se comprueban las operaciones supervisadas de texto y recuperación, las salidas físicas, el conjunto completo de identificadores únicos, la reserva dinámica de 50 y los diez resultados antes y después de los refinadores. DQ-Pilot genera las preguntas. El clasificador local de admisibilidad de preguntas se contabiliza aparte del VLM final. Una recarga no equivale a un envío. Se contrastan las activaciones por UUID y por operación con las evidencias del supervisor, sin mezclar sondas ni pruebas simuladas.

## Estabilidad del frontend ordinario del 8080

14 de diciembre de 2026, horas CET. Consulta personal de desarrollo sin GT ni autorización de campaña. El origen del mensaje fue `ScopedStore.start` en la línea 199 de `personal-referentes/serve.py` de la plantilla `dialogue-variable-v11-gb10-observation-ledger-v3`, reproducido en los dos expedientes sin sesión. La [pasarela](../scripts/serve_personal_8080.py) anterior repetía el conflicto literal cada dos segundos durante un máximo de 100 s. El [frontend](../frontend/src/dialogue-session.js) acababa mostrando ese texto.

### Causa y recuperación

La V04 personal se detuvo a las 09:21:25 en Qwen3 VL. MemoryGuard de DQ56 detectó `host_psi_stall_above_isolated_limit`. Los contadores PSI del host avanzaron 3.987 µs en `some` y 3.965 µs en `full`. La presión local del cgroup se mantuvo estable, sin OOM ni recuperación directa. Terminó el proceso y se retiró su cgroup. El primer control de salida todavía observaba un pico de PSI avg10 de 0,18 frente al límite estricto de 0,10. El supervisor registró `STOPPED_MEMORY` y el [adaptador de refinamiento](../backend/atlas_api/dialogue_refinement_native.py#L310) devolvió `RELEASE_UNVERIFIED`. La reserva siguió en StageLease. El [monitor](../backend/atlas_api/dialogue_passive_window.py#L177) descartaba cada observación antes de acumular tiempo. Los dos envíos siguientes carecían de sesión, operación y lanzamiento. El propietario correspondía al proceso visual ordinario. Las operaciones administrativas de PGX tenían otras identidades.

A las 09:33:29 se cotejaron 170 archivos, plan, intención, propietario, unidad, ejecución y terminal. Con admisión excluida, sin proceso, contexto CUDA, cgroup ni modelos de Ollama, se llamó a `VisualSupervisor.reconcile`. La nueva observación dio PSI 0 y deltas bloqueantes vacíos. StageLease publicó la liberación y preservó la decisión original. Se conservan el fallo y su comprobante posterior. Los nuevos controladores personales [sellan la corrección](../scripts/personal_8080_case.py) y efectúan hasta tres [comprobaciones de salida](../scripts/personal_8080_stability.py) tras pausas de 2, 6 y 12 s. No se repite la inferencia. Si el cierre no se acredita, el sistema mantiene la exclusión.

### Duración y criterios

Se exigen al menos 31 muestras cada 2 s, una extensión de 60 a 63 s, huecos máximos de 3 s, última muestra de hasta 2 s y captación de cada muestra en hasta 2 s. Se mantienen el arranque y la revisión de StageLease, sin propietario, cgroups anteriores, contextos de cómputo ni modelos Ollama. La desviación entre relojes entre muestras es como máximo de 10 ms. Se requieren al menos 40 GiB disponibles y una oscilación máxima de 1 GiB. PSI `some` y `full` deben tener avg10 inferior a 0,10 y totales constantes. Se exige estabilidad de la swap utilizada, `pswpin`, `pswpout`, `pgscan_direct`, `pgsteal_direct` y `oom_kill`. Después sigue el preflight nativo.

Con el propietario liberado, 31 observaciones que abarcaban 59,996 s a las 09:34:41 aún no bastaban. A las 09:34:43 se acreditaron 60,001 s y la ventana permaneció válida hasta finalizar la observación a las 09:36:01. El contador visible usa los tiempos monotónicos de las muestras y solo da una estimación condicional. La lectura del progreso utiliza el UUID del envío y carece de efectos sobre el monitor.

### Validación en Chromium

El primer control atravesó la ventana y se detuvo durante Qwen textual por nueva presión de memoria. El supervisor acreditó la liberación. Se solicitó al sistema desalojar páginas limpias de seis archivos auxiliares inactivos mediante `POSIX_FADV_DONTNEED`. La memoria libre pasó de 2,9 a 7,6 GiB sin modificar esos archivos, vaciar la caché global ni tocar umbrales.

Una consulta nueva de plaza peatonal mediante el formulario publicado obtuvo HTTP 202 en 65,006 s, incluido el arranque. A los 272,596 s del envío se mostraron diez candidatos. Texto, CrossText2Loc, OSM y VLM terminaron con `SUCCEEDED` y liberación. El resultado fue parcial por falta de señal OSM efectiva y de ajuste visual discriminante. El Top-10 se conservó tras recargar, con un único POST y sin errores de página.

Se generaron en un directorio efímero los 16 controladores ordinarios de las ocho variantes con plazo vencido y el lanzador deshabilitado. Coincidieron módulos, scripts y sumas de comprobación. Se verificaron los ocho selectores y los ocho cuerpos de envío en [Chromium con respuestas simuladas](../frontend/scripts/browser-personal-8080.mjs). En 8080 se reabrió una sesión supervisada real por combinación con diez candidatos, cero rondas en V01–V04 y tres en V05–V08. La revisión local encontró 90 sesiones completas, 45 detenidas y 27 canceladas. Se conservó una cancelación previa al lanzamiento que aún indicaba la etapa prevista. La pasarela exige el evento de cancelación, la espera inmediatamente anterior y los trabajadores liberados para considerarla cerrada. Los 11 preparativos sin sesión no tienen trabajo pendiente.

El cotejo posterior al intento protegido contó 3.013 reservas históricas de StageLease, 3.011 ejecuciones con recibo de liberación y dos cancelaciones acreditadas antes del arranque. Se retiraron los ocho controladores de los dos envíos bloqueados y los dos de validación. Se retiraron también 32 cgroups vacíos tras comprobar estado de salida, identificador de invocación, unidad transitoria, PID 0 y liberación. La segunda lectura dio cero cgroups residuales. El registro del 2 de diciembre con perfil `custody-probe` sin terminal pertenece al [caso consumido del control de custodia](../scripts/pgx_admin_custody.py#L260). Se conservó como prueba. El registro operativo tiene el terminal correspondiente al único consumo.

Las pruebas locales de pasarela, ventana, refinamiento, permisos, supervisor, memoria y factorial sumaron 510 casos y 57 subpruebas correctas, incluidos los montajes reales de prueba con y sin los tres nodos GPU. Quedó fuera el control opcional de H27 por falta de su expediente local. Node completó 76 casos.

### Paridad tras la incidencia

Se preparó una copia nueva con [el generador del perfil factorial](../scripts/prepare_factorial_development_candidate.py) y la base de desarrollo v11. El sello de la copia fue `0b0999a0860fff55c9378e037c4f07b2422cc2aa0e31905f5771d53622b83cc7`. Frente al último perfil del día 13 solo cambió la identidad de `scripts/personal_8080_case.py` en la selección. Las 36 fuentes compartidas coincidieron. Se probaron los dos controladores de cada variante con reloj vencido y lanzamiento inhabilitado. Se rechazaron 96 cambios de código, tres de configuración, siete de entorno y cuatro de autoridad. En la copia se superaron 311 pruebas y 39 subpruebas. Las ocho variantes recuperaron sus cierres. Cero permisos emitidos, inferencias y ejecuciones protegidas en esta simulación. B-11 real sigue pendiente.

## CUDA en el montaje protegido de V04

14 de diciembre de 2026. El [E0 protegido](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#cierre-del-14-de-diciembre-de-2026) pasó el preflight y se detuvo en `torch.cuda.init()` con error 304. Solo se registraron el comienzo y fin del cotejo del checkpoint y el comienzo de CUDA. El terminal carece de salida y confirma liberación, PID 0 y proceso terminado. Se restauró Atlas. Esta operación es independiente del fallo de memoria de la consulta ordinaria.

En una vista temporal de prueba con los tres nodos GPU de PGX, filtros DQ56, permisos eliminados y sin modelo, se reprodujo el 304 en `cuInit(0)`. El último acceso fallido al iniciar el controlador fue la apertura de `/proc/self/task/<tid>/comm` para escribir el nombre de un hilo propio, con `EROFS`. La prueba con los indicadores de topología CPU y de memoria virtual en lectura siguió dando 304 en el mismo punto. La captura corresponde al proceso de prueba. Se mantiene la distinción con el proceso protegido original. El [antecedente de desarrollo](VALIDACION_FUNCIONAL_ORDINARIA.md#e0-en-gb10-con-el-montaje-corregido) alcanzó CUDA con otra vista.

El [bootstrap candidato](../scripts/pgx_mount_worker.py) comprueba la apertura de `comm` de un hilo propio sin escribir ni truncar. El [lanzador candidato](../scripts/pgx_launcher_service.py) exige la prueba positiva cuando hay dispositivos GPU. La comprobación de CPU sigue independiente. No se ha ampliado el acceso a `/proc`, modificado el release instalado ni repetido E0. El control es necesario pero insuficiente para certificar CUDA.

La regresión con namespaces reales se ejecuta en el host de desarrollo con los dispositivos y el perfil de aislamiento preparados.

```bash
ATLAS_PGX_REAL_MOUNT_TEST=1 PYTHONPATH=.:src:backend:scripts:tests \
  python3 -B -m pytest -q -p no:cacheprovider fases/04_integracion_ia/Infraestructura/tests/test_pgx_mount_worker.py fases/04_integracion_ia/Infraestructura/tests/test_pgx_launcher_service.py
```

El 15 de diciembre se amplió la prueba del candidato. Durante la vida del hilo se intenta abrir para escritura, sin truncar ni escribir, su archivo de nombre. También se exige que no se puedan abrir de esa forma el nombre del proceso y los dos archivos `oom_score_adj` del proceso y el hilo. Se rechazan controles ausentes o que no sean archivos regulares. El lanzador exige dos booleanos verdaderos para GPU. En la vista real de desarrollo con los tres nodos se comprobó la denegación de los controles y también el veto al nombre del hilo. Las 50 pruebas (evidencia local) de montaje, cliente y lanzador incluyen las dos con namespaces reales. Se trata de verificaciones puntuales, insuficientes para certificar todas las rutas de un perfil nuevo. Sin instalación, consumo de permisos ni inicialización de CUDA.

## Aislamiento del cgroup del lanzador de V04

14 de diciembre de 2026. La sonda de las 23:59 del día 13 terminó en las líneas 340, 301, 189, 124, 108 y 104 de `pgx_mount_worker.py` con errno 22. Con un submontaje de `memory.pressure` en una unidad de usuario se obtuvo la misma secuencia. Sin el submontaje, el mismo programa sellado completó la sonda de 3.130 entradas en 6,208 s de unidad. Ambas pruebas leyeron los indicadores `some` y `full` del proceso y del host. Se comprobó la identidad de la propuesta de prueba con el generador del proyecto sobre el release instalado y el rechazo de siete alteraciones. Pasaron siete simulaciones del cliente sin modelos, 18 comprobaciones del diagnóstico y tres ciclos con supervisor desechable y lanzador simulado. Falta la prueba privilegiada del relevo.

## Primera publicación protegida de V04

13 de diciembre de 2026. La [recuperación](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md) terminó con una reserva publicada y consultada por el runner. El cotejo posterior confirmó dos entradas de registro, montaje y ausencia de evidencia de lanzamiento. El emisor ya había terminado. Esta medición acredita la publicación.

A las 23:02 CET el intento real de E0 terminó interrumpido sin consumo. Se reprodujo el fallo de visibilidad desde la raíz de la unidad y se contrastó el adaptador instalado con una simulación de las lecturas permitidas. Las 179 lecturas (30.548.633 bytes) reconstruyeron el plan. Retirar el sello hizo fallar la comprobación. Se probaron once casos locales del cliente y seis escenarios de instalación y restauración en carpetas temporales. En PGX se comprobó la proyección inicial de las 179 lecturas. El supervisor se detuvo antes de la prueba con el lanzador.

Se reprodujo la persistencia del socket de la versión instalada tras una conexión que cambió su fecha de acceso. Con la corrección del proyecto se verificaron dos ciclos limpios y 20 pruebas de despachador y cliente. El nuevo procedimiento se ensayó además con procesos reales del servidor instalado en unidades desechables de usuario. Se rechazaron el PID incorrecto, el socket activo y la sustitución del inodo. En los tres ensayos de ciclo se simularon la configuración de sistema y el despacho. No hubo inferencia. A las 23:35 CET se verificó la restauración de la unidad de sistema. La ejecución nativa sigue pendiente.

El lanzador recibió actividad antes de crear la sonda de aislamiento. El proceso de sistema carecía de `CAP_SETUID` en sus conjuntos permitido y efectivo. Se comprobó el resolutor del registro V04 y se ejecutó el montaje de prueba de 3.130 entradas con DQ56 en un espacio de nombres desechable bajo el UID 1000. El recorrido local con `NoNewPrivileges` y `AF_UNIX` duró 5,92 s, con 3,00 s en el hijo de aislamiento. No se inició un modelo. El gestor de usuario no pudo reproducir todos los límites de la unidad de sistema (salida 218). La comprobación administrativa posterior se describe a continuación. Pasaron 20 pruebas de lanzador y cliente, 18 comprobaciones de construcción y lectura de la sonda y cinco ciclos con supervisor de usuario desechable, lanzador simulado y sin despacho. Las pruebas no acreditan el consumo de V04.

A las 23:50 CET dos pruebas de sistema reprodujeron `EPERM` al bajar de UID. La tercera confirmó UID y gestor, pero el hijo de aislamiento falló sin registrar su excepción. En el ensayo aislado con una máscara de directorio bajo `/usr/lib/modules`, el montaje no recursivo falló con `EINVAL` en la línea 124 de `pgx_mount_worker.py`. El mismo programa pasó con un árbol único sin módulos y de solo lectura en una unidad de usuario con `NoNewPrivileges` y `AF_UNIX` (6,245 s en total). Los tres ciclos simulados de rechazo, éxito y fallo del cliente concluyeron sin restos. No se midió inferencia.

Seis ensayos del cliente en una copia aislada, con supervisor simulado y sin llamadas a modelos. Un control llegó a la petición de autorización de CT2L. Una traducción de prueba del relato del parque produjo `TEXT_UNVERIFIED` sin consulta. Se conservaron el veto de memoria y los rechazos por ticket utilizado, autoridad divergente y margen insuficiente. No atribuir estos terminales a PGX ni a una salida real de Qwen.

En una copia privada del perfil factorial de desarrollo se contrastó la posición interior del observador y la atribución del material a la fachada de un único edificio. El comparador previo dejó sin verificar las tres formulaciones inglesas de prueba. El parche aislado `comparador-e0.patch` (SHA-256 `6c5912a515e9cd94ea87ea224c2fe827efdc8e63dbce13e5847a7b97b107e3bb`) superó cuatro reproducciones con posiciones literales, seis combinaciones de otros espacios y materiales y 30 controles sin admisión estricta, además de 358 pruebas y 158 subpruebas previas. Son ejemplos de desarrollo. El cambio no está desplegado, no altera la selección ni autoriza a reinterpretar el terminal de V04.

## Desbloqueo local y revisión ciega

13 de diciembre de 2026. Perfil de simulación `1ad53cbd5e62f7022d9cd4ba44b3dd5ca5da0759879b5414091c2f8200d8738a`, 36 fuentes compartidas y 110 alteraciones rechazadas. Las pruebas focalizadas con montajes reales de ensayo pasaron en 636 casos y 9 subpruebas. La copia factorial pasó 311 casos y 39 subpruebas. Recuperó ocho cierres, con tres respuestas de prueba y cero llamadas a modelos. B-11 sigue sin acreditarse. En la vista aislada de Qwen, TorchInductor falló al importar con una cuenta sin entrada de usuario. La entrada de desarrollo con directorio de caché 0700 privado en el montaje efímero permitió cargar las clases sin pesos ni CUDA inicializada. Persisten avisos de topología de CPU. No se ejecutó el trabajador sobre la GPU.

[Contraste semántico](../fases/05_experimentos/DialogueVPR/README.md#contraste-de-oclusiones-y-referentes). Se verificó la evidencia visual de ambos relatos, con nueva revisión para Retiro al retirar «ancha». Los 24 antecedentes y once exclusiones accesibles no mostraron conflictos. El [cotejo cartográfico](../fases/06_analisis_documentacion/Reproducibilidad/README.md#transición-cartográfica-y-reversión) reproduce desde XML las 9.448 y 1.827 entidades. La prueba de Nginx en red aislada cubrió diez ficheros, doce respuestas 206 y cuatro 416. En PGX permanecen los montajes anteriores. La evidencia privada se conserva fuera del repositorio en `tfg-desbloqueo-1312`.

## 2026-12-12 · Relectura de C1 con los prefijos originales y el registro de StageLease

Se cotejaron nueve expedientes V05, 32 huellas de perfiles y las 95
liberaciones. Se mantuvieron separados los tiempos de las seis aperturas
iniciales y de las tres recuperaciones. C1 utilizó el respaldo personal de
nivel B tras un veto previo a la carga. Su liberación posterior está
acreditada. Falta revisión protegida de ese mecanismo. R3 conserva una
parada terminal en CT2L E1. El contraste de las 18 posiciones y de los
22 textos admitidos no ejecutó modelos. El perfil candidato señaló C3 E0
por proximidad y R1 E3 por confusión de referentes al conservar el historial.
Se calcularon dos escenarios independientes de latencia sobre las cinco
trazas completas. Ninguno alcanza 600 s.

[Informe](EXPERIMENTS.md#cortes-de-desarrollo-del-12-y-13-de-diciembre) · Balance (evidencia local)
· Recibos (evidencia local)
· Cotejo textual (evidencia local)
· Reproducción (evidencia local)

## 2026-12-11 · Última comparación de DialogueVPR y refinamiento exterior

Se preservaron las seis trayectorias sintéticas de referencia, se ensayó la intención y la redacción en una sola inferencia y se evaluó el perfil conservado desde el formulario de Docker 8080. Cada serie dispone de transcripciones, recibos nativos, cotejo independiente y denominador propio. En CPU se probaron la extracción independiente de DQ, el propietario de los atributos OSM y la conservación de tres rankings a partir de veredictos visuales archivados. [Informe de DialogueVPR](../fases/05_experimentos/DialogueVPR/README.md#hist-cierre-funcional-1211) · [Extractor, OSM, VLM y coordinación](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-validacion-exterior-1211).


<!-- inicio cierre cuantitativo -->

El perfil seleccionado obtuvo 2 E3 con Top‑10 entre 4 expedientes iniciados de seis previstos, 10 preguntas legítimas de 11 publicadas, 1 falsa admisión y 4 falsos vetos confirmados. DQ redactó 1 de las 10 preguntas válidas. Se verificaron 10/10 pares Qwen–CT2L después de responder y 30/30 liberaciones DQ en GB10. El punto 4 permanece abierto científicamente y se da por terminada la intervención generativa. El cotejo VLM de V04 dio 15/16 en cuatro vistas. Las 50 celdas de transferencia OSM se preseleccionaron por huella y se contrastaron por identidad y geometría. Mediciones por configuración y consulta (evidencia local).

<!-- fin cierre cuantitativo -->

## 2026-12-10 · Separación de la evidencia española para OSM y VLM

Tres consultas nuevas pasaron por Chromium en Docker 8080 con OSM y VLM solicitados. En la consulta del canalón, el aviso acompañó la traducción de «abollado» como *corrugated*. OSM admitió una sola contribución de «Estoy dentro de un parque» y ajustó tres candidatos. VLM evaluó «fuente ornamental» en cuatro vistas y ajustó uno. En la consulta contradictoria, las dos afirmaciones sobre el balcón quedaron fuera del plan visual. OSM ajustó tres candidatos con la contención literal y VLM evaluó cuatro vistas de la fuente sin producir ajuste. La consulta de incertidumbre devolvió el mismo Top‑10 de CT2L y no hizo inferencia visual. Se cotejaron las seis liberaciones de Qwen y CT2L y dos liberaciones nativas de VLM. OSM empleó validación y geometría sin inferencia generativa adicional en los tres casos. Las dos primeras ejecuciones usaron las revisiones sucesivas y la tercera el perfil de cierre. El perfil de cierre reprodujo las mismas evidencias sobre los tres expedientes al cambiar por completo el campo inglés. Protocolo de casos (evidencia local) · Resultados y liberaciones (evidencia local).

En dos historiales archivados se reconstruyeron los ocho estados E0–E3 con el perfil de cierre. Las citas de OSM y VLM coinciden con sus tramos españoles. Un control de E3 añadió una observación confirmada en una respuesta, conservó la contención de E0 una sola vez y dejó las entidades exclusivas de las preguntas fuera de las evidencias. La regresión incluye fallos simulados de cada etapa opcional con liberación, así como el bloqueo si falta esta o actúa la protección de memoria. El código de prueba de publicación híbrida admitía v9 en la comprobación de perfil y lo vetaba en su propia lista de versiones. Se alinearon ambas listas. Relectura E0–E3 (evidencia local) · Regresión (evidencia local) · Fuentes selladas (evidencia local).

## 2026-12-10 · Continuidad de Qwen ante incidencias semánticas

La versión publicada v11 hereda la gramática y los controles nativos. El comparador conserva sus dictámenes. Con el perfil sellado se reconstruyeron los ocho estados E0–E3 de patio y mural a partir de sus recibos nativos de GB10. Los ocho conservaron el original y los eventos anteriores. Siete incorporaron texto utilizable con advertencia. La respuesta «No lo sé» del mural en E3 mantuvo las unidades anteriores. Los casos se generaron bajo la versión v10 y esta relectura empleó sus salidas y pruebas de formato originales. Un control de E1 con una respuesta repetida también conservó el estado previo y guardó la salida de Qwen en el recibo. Relectura con el perfil publicado (evidencia local) · Control de repetición (evidencia local) · Liberaciones previas de patio y paseo (evidencia local) · Liberaciones previas de mural (evidencia local).

En tres consultas E0 nuevas, Chromium obtuvo un resultado completo y dos parciales con el perfil de continuidad. La puerta roja quedó admitida. «Paseo» dejó una advertencia de ambigüedad. La consulta que afirmaba y negaba distinguir un mismo balcón dejó una advertencia de contradicción y omitió OSM y VLM aunque estaban solicitados. En las tres se recuperó un Top‑10 sobre 1.671 candidatos y se acreditó la liberación de Qwen y CT2L. La publicación final reprodujo en CPU las mismas decisiones y presentó las tres sesiones al reabrirlas en Chromium. Tres controles sintéticos de salida (JSON truncado, EOS ausente y E0 sin unidades) se clasificaron como fallidos antes de CT2L. Ejecuciones y liberaciones (evidencia local) · Verificación de la publicación (evidencia local) · Controles de formato (evidencia local).

## 2026-12-10 · Fidelidad de Qwen y continuidad ante falta de cobertura

En doce E0 de desarrollo con referencia pública, el dictamen con procedencia oculta encontró doce traducciones fieles de Qwen y once del auxiliar. La evaluación de paráfrasis la realizó el agente. El comparador anterior detuvo once propuestas fieles de Qwen. La configuración autorizada conserva cada dictamen estricto junto al aviso y permite incorporar las unidades al estado textual. En relectura completa de admisión, propuesta y reconstrucción del estado, continuaron las doce, once con aviso. Entre las 24 alteraciones preparadas de esa reserva, 22 también pasaron con aviso. Dos quedaron fuera de la gramática. Se preservan por separado las pruebas de contradicción y de formato. Dictámenes y procedencia (evidencia local) · Controles y relectura (evidencia local).

En Chromium se abrieron dos consultas de desarrollo desde el formulario de Docker en 8080. Cada una produjo un Top‑10 entre 1.671 candidatos y mostró la advertencia tras recargar. En la primera, Qwen convirtió «carril adoquinado» en *paved sidewalk*. En la segunda conservó los tres maceteros y la incertidumbre sobre un desagüe detrás del menor. El formulario había pedido aclarar «paseo» antes de crear esta segunda sesión. Se conservan el envío original y su aclaración. Un tercer envío, «Distingo la ventana. No distingo la ventana.», terminó con `TEXT_CONFLICT` sin invocar recuperación. Lectura de la primera traducción (evidencia local) · Lectura de la segunda (evidencia local) · Aclaración (evidencia local) · Control de contradicción (evidencia local).

## 2026-12-10 · Qwen por grupos nominales y referencias entre turnos

En GB10, la prueba preseleccionada de las columnas terminó con admisión. Los dos E0 posteriores de la hilera y del parque se rechazaron. En la primera serie del sucesor, la pasarela alcanzó E2 y falló en E3. «No veo ningún cartel» produjo «no sign» como argumento de un predicado ya negativo. El controlador conservó el bruto. La siguiente preparación detectó tuplas que se transformaban en listas al serializar los atributos y detuvo el montaje antes de la inferencia. Contraste de las columnas (evidencia local) · Serie A (evidencia local) · Veto previo a la ejecución (evidencia local).

El sucesor E serializa los papeles antes del montaje y conserva el indicador de negación en el predicado. En las expresiones cubiertas, Qwen puede elegir entre las realizaciones inglesas de cada argumento que respetan su número y atributos. El cotejo semántico vuelve a analizar la salida y conserva los límites de cada complemento. Una consulta V01 nueva de desarrollo recorrió la vía normal de la API privada. Qwen generó una hilera a la izquierda, fachadas grises, dos balcones y ventanas protegidas por rejas negras. CLIP admitió el texto y CrossText2Loc devolvió el Top‑10 entre 1.671 candidatos. Se cotejaron los dos recibos de liberación y se retiró el controlador privado. Resultado integrado (evidencia local) · Cierre (evidencia local).

En CPU, el cotejo del perfil E admite los siete pares archivados, reproduce 379 realizaciones distintas y rechaza ocho mutaciones de sentido. La prueba dirigida del historial admite dos usos inequívocos de una torre y rechaza cinco controles con cambios de relación, competencia referencial, negación, incertidumbre o una orientación previa. La regresión cargó los módulos sellados bajo los dos nombres de paquete que usan los tests. El conjunto ejecutado en ese momento dio 360 pruebas y 74 subpruebas aprobadas. Cotejo por descripción (evidencia local) · Variación y mutaciones (evidencia local) · Referentes (evidencia local) · Regresión (evidencia local).

En la siguiente serie E alcanzó E3 una de tres trayectorias. La plazoleta conservó sus referentes y los seis estados admitidos por el conjunto pasaron CLIP. Se mantuvieron los vetos de paseante en E0 y surtidor en E2. En la serie J, museo y sendero alcanzaron E3 a la primera. En casa, el verificador rechazó en E2 la traducción fiel de la entrada porque el análisis de la posesión y el de la introducción nominal consultaban vocabularios distintos. En L ambos resuelven los núcleos del genitivo con el mismo léxico. El bruto original y una construcción posesiva alternativa se admiten en CPU. Se rechazan seis alteraciones o antecedentes dudosos. Serie E (evidencia local) · CLIP por estado (evidencia local) · Fallo de casa (evidencia local) · Cotejo íntegro de L (evidencia local).

En el primer conjunto de traducciones libres, el sucesor pasó de 2/10 a 9/10 fieles en relectura. En doce ejemplos posteriores J admitió 2/12 fieles y L, con localizaciones predicadas y alcance de la percepción, 4/12. Ambos conjuntos conservaron los 22 vetos a traducciones alteradas. Se ensayó la transferencia sintáctica completa de Apertium en las dos direcciones y se contrastaron equivalencias nominales entre Apertium, WordNet inglés y el Multilingual Central Repository. Añadir temporalmente los 553 nombres físicos con sentidos coincidentes y sin colisiones dio las mismas 44 decisiones. Los dos ensayos conservan sus recursos y licencias en los expedientes privados de desarrollo. Reserva y relectura (evidencia local) · Transferencia ES/EN (evidencia local) · Contraste del léxico (evidencia local) · [MCR y condiciones de uso](https://github.com/omwn/omw-data/blob/main/wns/mcr/LICENSE) · [WordNet de Princeton](https://wordnet.princeton.edu/license-and-commercial-use).

La serie L dio 1/3 diálogos nuevos completados. La casa completó además los dos estados que tenía pendientes. La segunda reserva ciega en CPU dio 5/12 fieles y 1/24 alteradas admitidas con NLI contrastivo, frente a 6/12 y 2/24 con probabilidad de traducción bidireccional. Estos resultados conservaron los modelos estadísticos fuera del flujo público. L y sus liberaciones (evidencia local) · NLI (evidencia local) · Marian (evidencia local).

MetricX‑24 sobre CPU rechazó las doce traducciones fieles nuevas, las 24 alteradas y los dos errores nativos de L con el corte obtenido solo en desarrollo. Su resultado es independiente del de NLI o Marian. Preselección y resultados (evidencia local) · [Pesos originales de Google](https://huggingface.co/google/metricx-24-hybrid-large-v2p6-bfloat16).

Las continuaciones de la pasarela y el surtidor alcanzaron E3 con tres nuevas operaciones y tres verificaciones CLIP. La reanudación conservó los E2 y E1 originales respectivamente. Pasarela (evidencia local) · Surtidor (evidencia local).

Dos reservas públicas de doce descripciones de Tatoeba conservaron autores, textos, licencias y clave de alteraciones en el registro local. R admitió 0/12 fieles y 0/24 alteradas en la primera. En la segunda, obtenida después de sellar U, U admitió 1/12 fieles y 0/24 alteradas. [Referencias y resultados](../fases/05_experimentos/Qwen/README.md#hist-checkpoint-1210-punto-3).

## 2026-12-10 · Conservación de observaciones en Qwen E0–E3

Qwen3-8B completó en GB10 dos controles textuales de cuatro etapas. Una tercera trayectoria alcanzó E3 tras reanudarla desde el E0 sellado y corregir el poseedor y la perspectiva del testigo en E1. Los E3 conservaron todas las observaciones admitidas y el tokenizador real verificó 30, 30 y 47 posiciones. La primera integración por API detectó que el subproceso CLIP importaba otro comparador. El auditor vinculado al expediente recuperó ese E0 y rechazó la manipulación de su estado. En una V01 nueva, la API v7 completó la admisión, el paso por CLIP y la recuperación de 1.671 candidatos con las dos liberaciones verificadas. Sobre siete pares ES/EN archivados, la admisión completa pasó de uno a cuatro. Un último E0 espacial añadió el agua como composición del chorro. El cotejo lo rechazó. El sucesor separa los papeles durante la preparación del prompt y tiene un contraste CPU y una entrada prospectiva preseleccionada. Los resultados prospectivos, las relecturas de salidas nativas y las mutaciones se registran por separado en el checkpoint. [Resultados, procedencia y comandos de reproducción](../fases/05_experimentos/Qwen/README.md#hist-checkpoint-1210-punto-3).

## 2026-12-10 · Revisión local A/B/C en el 8080 personal

La primera ejecución nativa del revisor visual Qwen3-VL-2B en BF16 activó MemoryGuard. Desactivar las páginas enormes solo para ese proceso no bastó. Se convirtieron los pesos ya presentes en PGX a GGUF Q4_K_M con el proyector visual en FP16 y se conservaron los umbrales de memoria. El modelo se carga una vez por pregunta. Revisa primero el texto y, para las preguntas válidas, examina el panel de fotos de DQ-Pilot. Procedencia de pesos y ejecutables (evidencia local).

En la primera V05 por Chromium, una B llegó al campo de respuesta y la consulta produjo dos Top-10. El revisor también admitió por error una pregunta sobre la presencia de la farmacia que ya constaba en la descripción. Un ensayo intermedio con una decisión adicional de novedad rechazó en exceso una pregunta válida sobre el tipo de edificio. El perfil publicado conserva la clasificación original en dos pasos y comprueba la repetición literal de una presencia afirmada. Las pruebas cubren también la negación, la incertidumbre, la rectificación y las preguntas por una propiedad o una ubicación nueva. Primera consulta (evidencia local) · [Pruebas de regresión](../tests/test_personal_question_review.py).

El revisor publicado clasificó A un control visual de color con un dibujo de acera gris en I2 y roja en I7. La pregunta era literal de DQ-Pilot. Con fotos reales, aceptó B la pregunta sobre el tipo de edificio y calificó C la confirmación de una farmacia que el testigo ya había mencionado. La inferencia, incluida la carga del modelo, tardó 9,6 s, 13,0 s y 5,5 s respectivamente. En el panel real de los árboles, con relato sintético nuevo, admitió como B una pregunta que la revisión anterior había considerado A. Ambos grados permiten responder. Los controles comprueban el funcionamiento del flujo de desarrollo. Color conocido (evidencia local) · Edificios (evidencia local) · Redundancia (evidencia local) · Árboles (evidencia local).

Chromium comprobó el flujo con el mismo emisor sellado y publicado. La primera pregunta B recibió «No sé.», la recarga conservó ambos textos y se calcularon dos Top-10. El primer intento de Q2 se rechazó por redundancia, el segundo produjo una salida inválida y el cierre parcial publicó el ranking disponible. Se cotejaron las nueve liberaciones nativas de la sesión. Cierre e identidades (evidencia local).

## 2026-12-10 · Preguntas de DQ-Pilot ancladas a observaciones admitidas

### Ensayo prospectivo de recuperación literal en tres V08

Se sellaron el literal, las exclusiones y la configuración antes de ejecutar tres consultas nuevas. R-D4B2 cerró en E0 tras 56,67 s. H28 obtuvo un ranking inicial de 1.671 candidatos, una Q1 B en el primer intento y una respuesta real del testigo de desarrollo. Cerró en E1 tras 328,34 s, por falta de cobertura de la relación «al otro lado de la calle» y la incertidumbre sobre la entrada. H32 cerró en E0 tras 58,21 s, con «locales comerciales» y «commercial premises» sin verificar. Los tiempos transcurren desde el inicio aceptado. La serie registra una pregunta respondida, cero E3 y cero oportunidades de aplicar la recuperación literal. Las seis operaciones nativas liberaron recursos. Checkpoint con el estado, los tiempos y la procedencia de cada operación (evidencia local).

En R-D4B2, el español «Al fondo se ven árboles» y la salida inglesa nativa «Trees are visible in the background» expresan la misma visibilidad con distinto orden. El nuevo análisis conserva por separado la entidad con su número y atributos, el predicado de visibilidad y el complemento de lugar. Aplicado en CPU al terminal archivado, admitió el E0 entero, conservó la salida literal y pasó CLIP con 9 de 300 posiciones. En controles con otras entidades, rechazó inversiones de orientación y alteraciones del número, referente o modalidad. El fallo prospectivo de R-D4B2 conserva su registro original. Terminal y reproducción CPU (evidencia local) · Cambio acotado y controles (evidencia local).

En un control V01 separado se fijó antes de inferir la cláusula H31 «A mi derecha se ve una cafetería». Qwen generó «To my right, there is a café.». Tanto la política anterior como el candidato por visibilidad detectaron la pérdida del predicado perceptual. Se conservaron dos incidencias técnicas anteriores al único forward, la liberación y el rechazo automático. El caso dio cero rankings y puso de manifiesto un error de generación distinto del fallo de análisis de R-D4B2. V01 H31, comparación de ambas políticas y cierres (evidencia local).

La última V01 utilizó una observación nueva de desarrollo redactada sobre una vista excluida de H26. La gramática del decodificador exigía una construcción afirmativa de visibilidad para la cláusula española acreditada y dejaba libres los argumentos ingleses. El tokenizador real y el terminal de generación acreditaron la gramática. Qwen comenzó con una proposición existencial y cumplió después el requisito de visibilidad añadiendo detalles de claridad y perspectiva. La decisión formal fue `TEXT_UNVERIFIED/lack_of_coverage`. Hubo una generación, cero despachos CT2L y cero rankings. Se descarta esta versión del decodificador. Cierre de H26 (evidencia local) · Controles de activación en CPU (evidencia local).

### Comparación previa de las tres rondas por separado

Se preseleccionaron tres estados archivados para reproducir Q1, Q2 y Q3 con diez vistas reales por estado. Cada petición fijó el fragmento español admitido, su referente y una propiedad física pendiente. Se conservaron los literales del modelo y la revisión ciega de Codex. Los tres estados proceden de escenas distintas.

| Estado | Primer intento | Segundo intento | A/B por vía nativa |
| --- | --- | --- | ---: |
| H34, Q1 | Fallo de formato. La pregunta pública literal sobre el acceso exterior de la farmacia obtuvo B al recuperarla en CPU. | Sin ejecutar | 0/1 |
| H36, Q2 | C. Pidió describir «la imagen» al testigo. | Fallo de formato. La pregunta literal recuperable obtuvo C por redacción. | 0/2 |
| H27, Q3 | C. Hizo referencia a «la imagen». | B nativa. «¿Qué tipo de bolardos se pueden ver en el entorno?» | 1/2 |

Hubo 0/3 admisiones nativas al primer intento y 1/2 al segundo. La Q3 tardó 16,44 s en generarse. La revisión aceptó su utilidad limitada y consignó que el tipo de bolardo era más amplio que el material solicitado. La máscara interceptó en CPU las dos referencias históricas a la imagen. Ninguna generación nueva alcanzó esos prefijos. Las cinco operaciones terminaron y liberaron GB10 con THP desactivado solo en DQ-Pilot y máximo muestreado de `anon_thp` igual a cero. Dos ventanas previas con presión global aplazaron el despacho. El contraste generó cero respuestas y cero trayectorias nuevas E0–E3. Resultados, revisiones y tiempos por intento (evidencia local).

Durante la preparación del segundo intento, dos enlaces simbólicos de la copia experimental propagaron temporalmente cambios al decodificador y al runner del árbol vivo. Se restituyeron los dos archivos contra sus SHA-256 sellados y se materializaron los directorios del candidato antes del siguiente despacho. En ese intervalo había cero inferencias afectadas y la sesión personal seguía sin iniciar. Verificación de las fuentes restituidas (evidencia local).

## 2026-12-09 · Contraste por cláusulas y referente explícito

Qwen v6 alinea cada unidad inglesa con un fragmento español. En la reproducción de tres generaciones archivadas verificó 6 de 15 cláusulas (H28 1/5, H29 5/5, H36 0/5). Seis cambios de contenido en el control H29 quedaron rechazados. El límite reapareció en cuatro V08 preseleccionadas e iniciadas desde E0. En las cuatro terminó y liberó el worker, y el comparador devolvió `TEXT_UNVERIFIED` antes de recuperar candidatos.

| Caso | Generación Qwen | Solicitud aceptada → terminal público | Incluida la admisión inicial de estabilidad |
| --- | ---: | ---: | ---: |
| H30 | 14,52 s | 62,85 s | 87,75 s |
| R-D4B2 | 12,10 s | 60,99 s | 125,18 s |
| H32 | 20,25 s | 68,73 s | 132,91 s |
| H35 | 10,21 s | 60,87 s | 125,06 s |

La revisión lingüística automatizada posterior, con las parejas anonimizadas, consideró fieles las traducciones de H32 y R-D4B2. En H30 señaló la unión gramatical de «surrounded by» y en H35 la diferencia entre encontrarse frente a un edificio y estar orientado hacia él. Las cuatro permanecen en el denominador con cero resultados completos o parciales y cero rondas intentadas. Cierre con huellas por caso (evidencia local) · Dictamen sobre los literales (evidencia local).

En el componente DialogueVPR se mantuvieron relato H31, panel y modelo. Con la instrucción v9 acotada al referente acreditado y a una propiedad pendiente, DQ-Pilot generó «¿Qué color es el exterior del edificio de varias plantas?». La revisión ciega la admitió como B en el primer intento frente al C archivado del perfil v8. La generación duró 10,75 s, con liberación verificada, cero vetos y cero incremento muestreado de PSI. Pregunta, revisión y tiempos (evidencia local).

### Clasificador Qwen en sombra

Se barajaron seis traducciones nativas archivadas y seis alteraciones de esas mismas fuentes. La clave y un segundo dictamen automatizado se fijaron antes de inferir y concordaron en los doce pares. El modelo solo recibió los literales. Qwen admitió **1/6 fieles** y **0/6 alteradas**. Los cinco falsos rechazos impiden superar el mínimo de 5/6. Predijo «adición» en diez clasificaciones. Una de las doce salidas presentó evidencia inválida. De los seis pares alterados, solo uno identificó el tipo de error y citó un intervalo que incluía el pasaje predefinido, citando la frase completa.

Con una carga de Qwen BF16, doce clasificaciones ocuparon 36,46 s en el worker, con mediana 2,57 s por par. El lote completo con estabilidad y liberación duró 136,99 s. El máximo del cgroup fue 1,65 GiB, con 15,26 GiB de pesos mapeados por ATS y 151 MiB de pico en el asignador CUDA. Son medidas de ámbitos distintos. Cero vetos. Se descarta integrar este clasificador. El coste de otro despliegue por estado requeriría su propio reloj. La serie y el flujo de un pase por estado conservaron sus resultados. Resultado y recibos por par (evidencia local).

Un contraste CPU independiente examinó si un diccionario bilingüe bidireccional, con análisis morfológico único y traducción nominal recíproca, aumentaba la cobertura sin añadir equivalencias particulares. Se extrajeron localmente los paquetes Apertium ES/EN 0.8.1-2 y lttoolbox 3.7.6. Se fijó la regla antes de abrir un segundo conjunto ciego escrito para esta prueba. En los doce pares archivados, la regla vigente y la candidata admitieron 3/6 fieles y 0/6 alterados. En otros doce pares sintéticos independientes de calle y parque ambas admitieron 2/6 fieles y 0/6 alterados. Reconocer más nombres dejó sin resolver el alcance, los argumentos y las modalidades de las frases. Se descarta incorporar la dependencia. Regla y contraste archivado (evidencia local) · Segundo contraste ciego (evidencia local).

El cotejo CPU de coordinación sobre H28, H29, H30 y H36 verificó 6 de 17 fragmentos con v6. En los once restantes, ningún par de cortes entre las 397 combinaciones candidatas verificó todos los miembros, incluso explorando la inversión de orden como diagnóstico. Nueve controles con cambios de referente, modalidad, omisiones o elipsis quedaron rechazados. En H36 seguían sin verificar el predicado de movimiento de las personas y las relaciones de la fachada con los balcones tras separar las coordinadas. Se conserva el comparador vigente. Cotejo de predicados (evidencia local).

### Control funcional breve de H34

En una sesión independiente, el literal «Veo una farmacia. Hay edificios con balcones.» se fijó antes de inferir a partir de dos observaciones de desarrollo. Qwen admitió E0 y CrossText2Loc ordenó 1.671 candidatos. DQ-Pilot, con diez vistas, produjo en el primer intento «¿Qué tipo de señalización se puede ver en la calle?», aceptada como B. El testimonio de desarrollo permitió responder «Veo una cruz luminosa azul.». Qwen generó «I see a bright blue cross.» y el comparador se abstuvo en E1. La expresión inglesa también puede designar un azul intenso. No hubo readmisión. El cierre registra un ranking inicial, una ronda respondida, cero Q2/Q3 presentadas y cero Top-10 finales publicados. Los cuatro despachos nativos terminaron con recursos liberados. Desde la aceptación de la solicitud hasta el cierre público transcurrieron 349,55 s, de los que 37,95 s corresponden a revisión y 20,61 s a espera de respuesta. La generación de Q1 ocupó 15,68 s y su despacho completo 116,49 s, con 56,50 s de espera de estabilidad. Control y tiempos (evidencia local) · Liberación (evidencia local).

En el extractor visual, la corrección por cláusula conservó cinco afirmaciones en cuatro de cinco estados reales (H28 E1, H36 E2, H33 E3, H27 E3 y H34 E0). Las salidas antes y después son idénticas. En seis controles CPU con salida de modelo simulada, se recuperaron tres presencias legítimas cuando otra cláusula contenía duda o negación, con abstención ante el referente común y la disyunción. El candidato pasó 30 pruebas específicas. Su publicación en las rutas de la sesión personal queda diferida para conservar su sello. Cinco estados reales (evidencia local) · Controles y cotejo de integración (evidencia local).

### Verificación de la continuación personal

El circuito de prueba HTTP usó una sesión sintética y un directorio temporal para verificar la concurrencia. Dos confirmaciones simultáneas dieron un solo recibo y un único encolado. El tokenizador CLIP instalado contó 14 tokens de contenido y dos especiales, y ligó la consulta preparada al recibo de confirmación y a la liberación nativa. Se rechazaron el envío obsoleto y el cgroup sin retirar. En el terminal real archivado H30, una lectura verificó su liberación y reprodujo una oferta de dos unidades sin confirmarla. En el permiso del parque, el envío de la consulta, las respuestas y la decisión bilingüe son del titular. Controles HTTP y CLIP (evidencia local).

## 2026-12-09 — Primer intento dirigido de DialogueVPR

El contraste sellado de H31 Q1 fijó literal, historial vacío, diez
vistas de referencia, DQ-Pilot, BF16, DQ56, StageLease y THP desactivado
solo en el proceso del modelo. El control v8 generó con la consigna
neutra del primer intento. La candidata recibió un referente explícito
y una propiedad física pendiente, con redacción libre de DQ-Pilot. Cada
brazo ejecutó una generación. La revisión recibió las dos preguntas
con IDs opacos, el mismo relato y el panel, sin el testimonio de respuesta.

| Primer intento | Generaciones | A/B admitidas | Revisión | Generación | Máximo cgroup muestreado |
| --- | ---: | ---: | --- | ---: | ---: |
| Dirigido | 1 | 0 | C | 10,84 s | 1,866 GiB |
| Control v8 | 1 | 0 | C | 16,40 s | 1,862 GiB |

Ambos terminaron técnicamente, con cero vetos y cero incrementos
muestreados de PSI local y global. Las dos unidades fueron retiradas
y se comprobó la liberación. El intento dirigido preguntó por un
color físico y atribuyó al edificio una posición relativa confirmada
solo para la cafetería. El control también presupuso un referente a
la derecha sin confirmación. Este par muestra menor tiempo de generación
en el brazo dirigido y mantiene 0/1 admisiones en cada brazo. El
contraste de THP por proceso es un experimento separado.
Par y revisión ciega (evidencia local) ·
Contraste de THP anterior (evidencia local).

El diagnóstico de componente de H29 partió de su E0 breve ya liberado.
El primer intento dirigido preguntó por la forma del arco de piedra,
con referente explícito y propiedad pendiente. La revisión ciega lo
admitió como B. El tramo de generación duró 10,78 s con THP local
desactivado y el worker liberó sus recursos sin veto. Se hizo un
intento, sin aportar respuesta ni reabrir la V08 prospectiva.
Diagnóstico de Q1 H29 (evidencia local).

### Repetición emparejada de THP en el primer intento neutro

El segundo contraste H31 conservó la misma consigna neutra, las diez
vistas, la configuración, los límites y el modelo. El cambio del
backend de proceso desactiva THP mediante `PR_SET_THP_DISABLE` y
verifica el resultado mediante `PR_GET_THP_DISABLE`. El estado THP
global permaneció en `madvise`.

| THP de DQ-Pilot | Cierre nativo | `anon_thp` máximo | PSI local some/full | PSI global some/full | Generación completa |
| --- | --- | ---: | ---: | ---: | ---: |
| Desactivado en el proceso | `SUCCEEDED` | 0 MiB | 0/0 µs | 0/0 µs | 16,40 s |
| Por defecto | `STOPPED_MEMORY`, presión del cgroup | 112 MiB | 11.762/11.762 µs | 9.213/9.213 µs | Interrumpida |

Los máximos muestreados de memoria total del cgroup fueron 1,86 y
0,89 GiB respectivamente. El segundo brazo se cerró antes de completar
la generación. La última fase registrada al veto era `weights_mapped`.
El prefill y el primer token quedaron en la traza de cierre. Ambos máximos
corresponden a recorridos de distinta duración. Se verificaron la retirada de las dos unidades y la
liberación de StageLease y GPU. La ventaja operativa con THP local se
repite en H31. El orden de lanzamiento y la presión del host limitan
la atribución causal. El perfil queda disponible en desarrollo con las
guardas vigentes. Contraste emparejado (evidencia local).

### Serie prospectiva con relatos completos desde E0

H28, H29 y H36 entraron con relatos humanos más extensos que los
recortes ya usados de esas escenas urbanas. El registro fijó orden,
literales y perfil antes del primer E0. La muestra autorizada con
testigo carecía de una escena de parque para incorporar a la serie.
Qwen v5 generó y liberó GB10 en las tres consultas, con cero vetos
técnicos. El mismo comparador devolvió `TEXT_UNVERIFIED` por falta de
cobertura en cláusulas compuestas de los tres relatos. Ninguna llegó
a CT2L, Q1 o Top-10. No hubo readmisiones.

| Caso | Tiempo de aceptación HTTP 202 a SSE terminal | Cláusulas fuera de cobertura ES/EN |
| --- | ---: | ---: |
| H28 | 70,41 s | 4/5 |
| H29 | 69,55 s | 4/4 |
| H36 | 71,74 s | 5/5 |

La serie cerró con 0/3 trayectorias completas y 0/3 parciales con
Top-10. Las tasas de admisión por intento de DialogueVPR usan solo
generaciones, así que los tres casos aportan cero oportunidades a
esa métrica. Los tiempos de la tabla son latencias hasta fallo.
Registro sellado (evidencia local) ·
Resultados y liberaciones (evidencia local).

El replay de H28 aisló una equivalencia de un paso de peatones y sus
franjas entre «formado por franjas» y «marked by stripes». La corrección
admite ambos órdenes con los mismos atributos. Los controles que
cambian color u orientación o suprimen las franjas se rechazan. La
relectura del terminal completo conserva `lack_of_coverage` con
cuatro cláusulas sin analizar en cada idioma. Los tres contrastes de
incertidumbre de H27 se reproducen con `keep_previous` en el flujo
ordinario. Replay H28 (evidencia local) ·
Cotejo Qwen H27 (evidencia local).

### Recuperación del informe operativo factorial

La prueba desatendida con fixture y catálogo de 1.671 candidatos
cerró tres filas y completó las otras cinco al reanudar. Tras apartar
los dos informes en el directorio temporal, `export-operations`
recompuso ambos byte a byte a partir de los ocho terminales. La prueba
de 400 filas sintéticas conservó los denominadores y comprobó el
orden de verificación del cierre antes de abrir el GT de prueba.
El archivo de H33 conserva sus ocho rankings privados pareados y doce
contrastes con huella idéntica en la relectura. Son dos contratos
distintos de evidencia de desarrollo. Recibo de recuperación (evidencia local) ·
Cotejo H33 (evidencia local).

### VLM sobre el handoff archivado de H28 E1

El lote conservó la afirmación de farmacia y los dos activos de la
selección sellada del intento anterior. El perfil GB10 ordinario
supervisado completó un lanzamiento y liberó el cgroup en 103,58 s.
El gate de calidad aceptó 2/2 vistas y ambos veredictos declararon la
afirmación no verificable. Se registró el fallback
`no_discriminating_visual_adjustment`, con cero ajustes, cambios de
reserva o movimientos de Top-1 y Top-10. El ensayo usa el ranking y
el handoff liberados de E1 de una sesión anterior. La nueva V08 de H28
conserva su cierre independiente. Recibo de proyección (evidencia local).

## 2026-12-09 — Segunda serie prospectiva desde E0

H26, H29 y H37 se preseleccionaron en ese orden. Se fijaron Qwen v5
segmentado, DQ-Pilot v8 y dos intentos por ronda. Se asignaron los
roles de revisión ciega y preparación de respuesta antes del inicio.
Ninguna pregunta de esta serie alcanzó la revisión semántica. Los dos
intentos de H29 quedaron vetados en carga y liberaron sus recursos.
H26 y H37 se detuvieron en Qwen E0. H29 publicó E0 y, tras agotar Q1,
cerró con un Top-10 parcial. Preselección y huellas (evidencia local).

| Caso | Último estado admitido | Rondas completas | Desde HTTP 202 |
| --- | --- | ---: | ---: |
| H26 | Veto de memoria en Qwen E0 | 0 | 56,29 s |
| H29 | Top-10 final parcial desde E0 | 0 | 453,30 s |
| H37 | Veto de memoria en Qwen E0 | 0 | 56,57 s |

H29 ejecutó OSM y VLM después del diálogo parcial. El extractor
condicionado encontró dos cláusulas con cobertura y cero afirmaciones
OSM elegibles. OSM conservó las 50 posiciones. VLM consumió 119,66 s
y obtuvo una señal favorable y cinco indeterminadas. Conservó el
orden de las 50 ubicaciones, el Top-1 y el Top-10. El terminal del
worker GB10 acredita la liberación. El resultado parcial cuenta en
la serie y conserva sus cero rondas completas. H29 (evidencia local).

En los seis vetos históricos de H28 y H36, cinco se activaron en
`weights_mapped` antes de iniciar la generación por PSI local y uno
tras el primer token por PSI global. La muestra alrededor del mapeo
correlaciona los siete vetos locales de H28, H36 y H29 con asignaciones
de páginas enormes anónimas. Cuatro mapeos adicionales mostraron
asignaciones similares con PSI local cero. La comparación orienta
un ensayo por proceso. Cronología (evidencia local) ·
Páginas enormes y PSI (evidencia local).

### Control Qwen v5 E0–E3 desde estado vacío

El control textual de H33 generó de nuevo los cuatro estados en GB10
BF16 con el perfil segmentado. Las respuestas proceden de una
trayectoria histórica admitida. E1 añadió un hecho afirmativo ligado
al referente. E2 y E3 admitieron incertidumbre y conservaron las
unidades previas y el historial literal. Se cotejaron los cuatro
estados y sus liberaciones. La primera comprobación de E0 se aplazó
por reclaim global antes del claim. La siguiente ventana permitió
la única inferencia E0 autorizada.

La generación interna duró 9,07 s en E0, 7,11 s en E1, 7,36 s en E2
y 6,61 s en E3. El control corresponde al componente textual, con
cero nuevas llamadas CT2L y sin generación de preguntas. [Secuencia
textual y liberaciones](../.runtime/mvp-general-development/qwen-v5-e0-e3-independiente-1209/resultado-secuencia.json).

### Contraste de páginas enormes en el proceso de DialogueVPR

H31 cotejó el mismo panel, los mismos mensajes y la misma política v8
del control archivado. El contraste deshabilitó THP exclusivamente
en el proceso del modelo, con protección y presupuesto iguales. El
cgroup pasó de un máximo archivado de 160 MiB de páginas enormes
anónimas a cero. La operación terminó y liberó recursos. La pregunta
obtuvo B en revisión ciega sin consultar el testimonio.

El tiempo hasta el primer token fue 7,44 s frente a 6,67 s. La
generación duró 12,35 s frente a 10,43 s. El control archivado tuvo
PSI global y reclaim en prefill. Un par de ejecuciones deja abierta
la atribución de la diferencia al THP o a la estabilidad del host.
Contraste y liberación (evidencia local) ·
Revisión ciega (evidencia local).

H27 amplió el contraste a una V08 nueva desde E0 con THP deshabilitado
solo en el proceso de DQ-Pilot. Q1 generó en los dos intentos sin veto.
El primero se rechazó por referencia ambigua. El segundo recibió B y
Chromium guardó la respuesta independiente con HTTP 202. Qwen terminó
y liberó E1. El comparador detuvo la sesión por falta de cobertura de
la incertidumbre sobre el pavimento de la acera. La corrección exige
la acera observada como referente y conserva las unidades activas.
La continuación readmitió exactamente el terminal E1 anterior y publicó
un ranking con las 1.671 filas y puntuaciones de E0. Q2 también obtuvo
B en el segundo intento, tras el rechazo de una pregunta repetida.
Chromium guardó la segunda respuesta con HTTP 202. Una equivalencia
acotada de incertidumbre sobre la anchura de la misma acera permitió
readmitir el terminal Qwen E2 liberado y publicar el siguiente ranking.
Q3 obtuvo B en el segundo intento y su formulario recibió HTTP 202.
La tercera readmisión conservó la incertidumbre sobre el color de la
acera y utilizó el mismo terminal E3. Los tres primeros intentos se
descartaron y los tres segundos fueron B, con seis generaciones y
cero vetos de memoria en DialogueVPR. La trayectoria concluyó con
`MAX_ROUNDS` y tres rondas completas.

Las cuatro recuperaciones conservaron las mismas 1.671 filas y
puntuaciones. CT2L ejecutó E0 y E1. E2 y E3 reutilizaron E1 con
identidad comprobada. OSM dejó cuatro cláusulas pendientes y cero
elegibles. VLM tuvo cero afirmaciones admitidas y cero inferencias.
El Top-10 final y la reserva se conservaron. Se midieron 1.944,58 s
desde la admisión hasta el evento SSE final, con 584,42 s de pausas
de recuperación del servidor. Las tres readmisiones no relanzaron Qwen.
Protocolo H27 (evidencia local) ·
Cierre inicial (evidencia local) ·
Respuesta Q1 (evidencia local) ·
Respuesta Q2 (evidencia local) ·
Respuesta Q3 (evidencia local) ·
Cierre H27 (evidencia local).

## 2026-12-09 — Cobertura de evidencias, interfaz y contraste factorial

En tres expedientes reales archivados, la extracción visual pasó de
un caso con afirmaciones elegibles a tres. H28 recuperó la farmacia
explícita y H36 recuperó la presencia de balcones. El asfalto de ambos
casos y el metal de la barandilla de H36 quedaron registrados con
procedencia para su comprobación. El contraste geométrico usó el
catálogo real de 1.671 candidatos y la reserva de 50. H33 obtuvo tres
apoyos entre 50 candidatos y modificó 16 posiciones de la reserva,
con Top-10 idéntico. H28 y H36 conservaron las 50 posiciones.

Los terminales previos del selector con menú material se cotejaron
contra la galería real archivada de H33. Los dos órdenes del menú
resoluble condujeron a la misma decisión y los mismos tres apoyos. El
control ambiguo conservó todo el ranking. Las formulaciones de control
se prepararon a partir del caso de desarrollo. [Recibo de cobertura y
geometría](../.runtime/mvp-general-development/refinamiento-evidencias-1209.MNXsHHyE/cotejo-evidencias-geometria.json).

El lote H28 selló dos fotografías para la afirmación de farmacia.
Tres problemas de preparación se resolvieron antes del arranque.
El único worker arrancado falló al importar `research`, con cero
cargas de modelo, cero veredictos y liberación verificada. La sonda
aislada posterior confirmó los imports sin dispositivos ni modelos
tras ligar la raíz del runtime y una caché privada de TorchInductor.
Terminal H28 (evidencia local) ·
Sonda de imports (evidencia local).

Chromium recuperó H29 mientras se ejecutaba Q1, con diez candidatos
de la recuperación E0 real, barra en 1/12, etapa activa, tiempo, SSE
y mapas 2D y 3D a 1.440 y 390 píxeles. La reproducción de tres cierres
reales archivados verificó refinamientos aplicados, fallback exacto y
progreso parcial. H29 en vivo (evidencia local) ·
[Frontend](../fases/04_integracion_ia/Frontend/README.md#progreso-y-estados-con-expedientes-reales).

H37 se inició desde el formulario de Chromium a las 21:10:07 CET con
el UUID y el literal de la preselección, los tres módulos activados y
HTTP 202. Cuatro comprobaciones de estabilidad anteriores devolvieron
HTTP 409 y quedaron como aplazamientos. El proxy temporal usó el
socket del controlador real y publicó en loopback durante la prueba.
Inicio de H37 (evidencia local).

El bloque pareado privado de H33 materializó 8/8 Top-10 con el mismo
literal y 1.671 candidatos. Reutilizó los tramos liberados de H33
cuando sus dependencias coincidían, ejecutó OSM CPU en E0 y lanzó un
lote VLM GB10 BF16 nuevo en E0. El lote pasó cuatro gates y obtuvo ocho
veredictos. V04 reutilizó las cuatro tareas exactas de su subconjunto
tras excluir la afirmación ya puntuada por OSM. V07 reutilizó los
veredictos E3 y recalculó su orden visual partiendo de CT2L.

| Componente | Evidencia y cambio de ranking en H33 |
| --- | --- |
| OSM en E0 | Cinco de 50 candidatos con apoyo, 25 posiciones de reserva modificadas, Top-10 exacto. |
| OSM en E3 | Tres de 50 candidatos con apoyo, 16 posiciones de reserva modificadas, Top-10 exacto. |
| VLM en E0, V03 | Un veredicto favorable y siete indeterminados. Cuatro posiciones de reserva modificadas, Top-10 exacto. |
| VLM en E0, V04 | Cuatro veredictos indeterminados del subconjunto. Fallback exacto al orden que entregó OSM. |
| VLM en E3, V07 y V08 | Dos posiciones cambiaron en el Top-10, incluido el Top-1. Se conservaron los diez miembros. |

El contraste usa una descripción de desarrollo y contabiliza un lote
físico VLM nuevo. Las filas protegidas y oficiales siguen en cero.
Bloque H33 (evidencia local) ·
Lote E0 liberado (evidencia local).

## 2026-12-09 — Serie prospectiva en el carril supervisado

H27, H28 y H36 arrancaron desde E0 en ese orden con protocolos sellados,
Qwen v5 y DQ-Pilot v8. La columna de tiempo mide desde el POST aceptado
hasta el evento terminal observado en SSE. La segunda cifra incluye
la ventana inicial de estabilidad. Las tres sesiones liberaron Qwen.

| Caso | Último estado admitido | Causa del cierre | Tiempo SSE |
| --- | --- | --- | --- |
| H27 | Interpretación Qwen de E0 | Veto de cierre de CT2L CPU | 83,23 s / 147,42 s |
| H28 | Ranking E0, 1.671 candidatos y nueve vistas | Ruta de medio adaptativa en el empaquetado Q1 | 104,49 s / 168,69 s |
| H36 | Ranking E0 y panel admitido | La comprobación CPU del procesador carecía del argumento de medición | 91,82 s / 156,01 s |

El veto de H27 registró 10.084.352 bytes de reclaim directo global con
un máximo de 8.388.608, unos 92 GB de memoria disponible, PSI medio
de diez segundos en cero y cero contextos CUDA. Se verificó la
liberación. El adaptador conserva la muestra decisiva y clasifica el
resultado como `STOPPED_MEMORY`. El materializador DQ conserva las
posiciones del panel adaptativo y valida el orden y las huellas. El
preparador coteja el ranking de 1.671 candidatos y la reserva Top-50.
El procesador puede medir el layout adaptativo en CPU y verifica la
expectativa sellada antes de la ejecución.

La serie original acumula 0 llamadas DQ-Pilot, 0 preguntas evaluables,
0 rondas respondidas, 0/3 diálogos completos y 0/3 cierres parciales con
Top-10 final. Las tasas de admisión por intento y ronda evaluable carecen
de denominador. Dos de tres sesiones publicaron un ranking intermedio.
Chromium observó la sesión real H28 y su ranking E0 con el mapa a
1.440 y 390 píxeles. La comprobación del navegador hizo cero escrituras.
Protocolos (evidencia local) ·
H27 (evidencia local) ·
H28 (evidencia local) ·
H36 (evidencia local) ·
Chromium (evidencia local).

### Recuperación del E0 liberado de H28

La continuación conservó los terminales Qwen y CT2L de E0, el orden
de las nueve imágenes y las exclusiones. Los fallos de empaquetado
previos a la reserva se registraron aparte. Una vez vinculadas las
mismas fuentes nativas que en el contraste acreditado, Q1 consumió
dos intentos operativos, ambos liberados. El primero paró durante la
carga. La muestra decisiva registró 2.714 µs de PSI local `some/full`,
2.321/2.320 µs globales y cero eventos locales de límite y OOM. Entre
las dos muestras tampoco hubo tráfico adicional de swap.

El segundo intento generó «¿Qué tan ancha es la calle donde se encuentra
la farmacia?» y pasó el cierre. La revisión de desarrollo dio B por
una propiedad física comprensible y pendiente. La única pregunta
evaluable fue admitida, con 1/2 intentos operativos y 1/1 ronda
intentada admitida. Chromium mostró el formulario real en 1.440 y
390 píxeles, cambió entre 2D y 3D y envió una vez la respuesta de
incertidumbre validada por el testigo de desarrollo en un contenedor
sin red. La API devolvió HTTP 202 y persistió el turno. Qwen E1 se
interrumpió al vincular su raíz textual, antes de reservar recursos.
El ranking quedó en E0 y este recorrido sigue incompleto.
Cotejo de la continuación (evidencia local) ·
Verificación del formulario real (evidencia local).

Un mismo agente medió el dictamen de la pregunta y la preparación de
la respuesta del testigo. El agente había leído el testimonio H28
cuando calificó Q1. El alcance del resultado es funcional de desarrollo.
La acreditación de revisión y observación autónomas sigue pendiente.

La preparación de E1 cotejó la misma identidad textual de E0 antes de
despachar. Qwen v5 ejecutó, terminó por EOS y liberó la GB10. Su salida
conservó la incertidumbre sobre la anchura de la calle asociada a la
farmacia. El verificador devolvió `TEXT_UNVERIFIED` ante esa formulación.
La corrección comprueba una sola farmacia y una sola calle en la fuente
y en las unidades admitidas. Acepta el literal de incertidumbre y
mantiene la consulta anterior. Los controles rechazan el cambio de
referente, la pérdida del anclaje y una anchura no observada.
La relectura cotejó el mismo terminal y devolvió
`keep_previous / NO_NEW_OBSERVATION / observer_uncertainty` con cero
inferencias adicionales.
Terminal E1 (evidencia local) ·
Relectura E1 (evidencia local).

El controlador readmitió E1 y el puerto CT2L CPU FP32 de cuatro hilos
produjo el ranking sobre las 1.671 ubicaciones. Se verificó la
liberación y se publicaron ambos checkpoints. Las 1.671 filas de E1
coincidieron con E0, incluida la salida Top-10. Qwen E1 midió 7,43 s de
generación y 46,81 s de despacho. CT2L E1 midió 24,77 s de despacho.
El primer intento de
preparación de Q2 se detuvo antes de reclamar recursos porque encontró
el protocolo copiado de la recuperación anterior. El nuevo alcance de
Q2 usa el protocolo vinculado a su propia huella y mantiene Q1, su
respuesta y los dos rankings.
Ranking E1 y recibos (evidencia local).

El primer despacho de Q2 paró en carga con 2.360 µs de PSI local
`some/full` y 1.973/1.972 µs globales. La muestra registró cero eventos
locales de límite y OOM y cero swap propio. El cotejo inicial conservó
StageLease con el PSI medio del host en 0,39. Una conciliación posterior
acreditó la retirada del cgroup y liberó la reserva. El terminal
conserva `STOPPED_MEMORY` y computa como el primer intento de Q2.
Cotejo del veto reconciliado (evidencia local).

El segundo intento de Q2 también recibió un veto en carga y liberó sus
recursos. El controlador activó la continuidad autorizada y publicó
`DIALOGUE_PARTIAL_RANKING` desde E1. Las diez posiciones finales
coincidieron con el Top-10 admitido. OSM completó su etapa con
`f53_coverage_blocked` y cero llamadas al selector. VLM completó su
etapa con `no_admitted_visual_claim` y cero workers visuales. Se
acredita el fallback y queda pendiente el refinamiento con evidencia
elegible. Chromium mostró el Top-10, el mapa y la etiqueta «Diálogo
parcial» en escritorio y móvil. La última solicitud aceptada hasta el
evento SSE final duró 123,09 s. El acumulado de H28 incluye las
pausas de recuperación y de evaluación.

La continuación de H28 cerró con 1/1 preguntas evaluables admitidas,
1/4 intentos operativos, 1/2 rondas intentadas y una ronda completada
de tres previstas. La única pregunta admitida recibió B. Los otros
tres intentos terminaron por veto técnico antes de producir pregunta.
Cierre H28 (evidencia local) ·
Chromium con Top-10 final (evidencia local).

### Recuperación del E0 liberado de H36

H36 conservó los terminales Qwen y CT2L de E0 y las diez vistas. Se
admitieron dos preguntas B, una sobre una fuente junto a la acera y
otra sobre el trazado de la calle. El testimonio independiente de
desarrollo carecía de confirmación para ambas. El primer intento de
Q2 recibió un veto en carga y el segundo produjo el literal admitido.
Las respuestas se registraron como incertidumbre con los recibos del
testigo local sin red.

Qwen E1 ejecutó y fue admitido. CT2L CPU FP32 de cuatro hilos
produjo E1 con las mismas 1.671 filas que E0. Qwen E2 ejecutó y
liberó con una interpretación fiel de la incertidumbre sobre el
trazado. La verificación semántica necesitó reconocer esa formulación
y cotejar la misma calle en la fuente y el estado admitido. La
readmisión conservó las unidades anteriores y los dos turnos. CT2L
proyectó E2 desde el origen físico de E1 tras comparar las dependencias.
El ranking quedó idéntico con cero lanzamientos y forwards nuevos de
CT2L para E2.
Recibos hasta el cierre inicial de E2 (evidencia local) ·
Relectura E2 (evidencia local).

Los dos intentos de Q3 se detuvieron por presión de memoria y
liberaron sus recursos. La sesión publicó `DIALOGUE_PARTIAL_RANKING`
desde E2 con el orden exacto del Top-10 admitido. OSM completó la
etapa con `no_effective_osm_signal` y VLM con
`no_admitted_visual_claim`. No hubo llamadas a los modelos de
refinamiento. La última solicitud aceptada hasta el cierre SSE
duró 244,69 s. H36 obtuvo 2/2 preguntas evaluables, 2/5 intentos
operativos y 2/3 rondas intentadas admitidas. Completó dos rondas.

Las continuaciones de H28 y H36 sumaron 3 B, 0 A y 0 C, con
3/3 preguntas evaluables, 3/9 intentos operativos, 3/5 rondas
intentadas admitidas y dos Top-10 finales parciales. Los seis
intentos sin pregunta publicable terminaron por veto de memoria.
Las continuaciones conservan sus propios tiempos y permisos.
Cierre H36 (evidencia local).

### Contraste de Qwen v5 en E3

Se reutilizaron el checkpoint E2 y el literal E3 ya custodiado del
expediente de desarrollo H33. Qwen v5 ejecutó una vez la interpretación
en GB10 y completó la generación en 6,31 s. El cotejo admitió
`keep_previous / NO_NEW_OBSERVATION / observer_uncertainty` y los tres
segmentos previos conservaron identidad. StageLease verificó la
liberación. El contraste tuvo cero inferencias de CT2L y corresponde
a una prueba de componente con un turno histórico.
Plan, terminal y admisión E3 (evidencia local).

## 2026-12-09 — Recepción del supervisor operativo y regresión de continuidad

El arranque protegido acreditó las denegaciones de los siete canales.
El 8080 de custodia devolvió dos HTTP 200 en Chromium con MapLibre a
1.440 y 390 px y cero escrituras. La comprobación de corte local cotejó
el contenedor, la imagen y la build. Se reutilizó el recibo de la sonda
instalada. La lectura y la regresión hicieron cero llamadas a modelos.
Lectura efectiva (evidencia local) ·
Chromium (evidencia local).

El revisor y el publicador de decisiones v8 clasifican como C una
interrogativa incomprensible según el dictamen independiente y envían
ese motivo al segundo intento de DQ-Pilot. Se conservó la admisión A/B
cuando la pregunta es comprensible y aporta información aunque su
discriminación sea limitada. El corte acepta un rechazo semántico nativo
con recibo de liberación y una única recuperación final válida. El
informe reconoce el diálogo parcial cuyo Top-10 se publica desde E0.
Los controles focalizados pasaron 203 pruebas y 9 subpruebas.
Regresión (evidencia local).

La reproducción offline de H28 E1 y H31 E0 comprobó el presupuesto de
dos intentos liberados, el recibo de continuidad y la igualdad del último
Top-10 admitido con el ranking técnico. Queda por acreditar la ejecución
real de los refinamientos y la publicación parcial protegida.
Reproducción (evidencia local).

El contraste H31 v8 terminó con 384/380 µs de PSI global `some/full` y
1.024 páginas de reclaim directo global. Se observaron cero eventos de
límite u OOM y PSI local en cero en la muestra decisiva. H37 Qwen v5
tuvo un delta global de 105/105 µs, con PSI y reclaim directo del cgroup
en cero. El host y el cgroup miden ámbitos distintos. Ambos cierres
conservaron el veto y se acreditó su liberación. La serie nueva requiere
ventana madura, el plan efectivo y su permiso propio.
H31 (evidencia local) ·
H37 (evidencia local).

## 2026-12-09 — Cierre funcional Atlas, Qwen y DialogueVPR

El contraste acotado de H31 ejecutó DQ-Pilot v8 con diez vistas autorizadas
cotejadas. Generó una pregunta completa sobre el material del edificio en
10,42 s. El parser nativo la aceptó. MemoryGuard vetó la operación al cierre
por PSI y 1.024 páginas de reclaim directo global. Se cotejaron la retirada
propia del cgroup, CUDA y StageLease. El contraste aporta una observación
lingüística y un veto operativo. La serie histórica mantiene 2/5 intentos
evaluables admitidos, 2/7 operativos y 0/3 trayectorias completas desde E0.
Contraste sellado (evidencia local) ·
Preselección prospectiva (evidencia local).

El nuevo contraste Qwen H37 E1 usó el montaje actual cotejado, v5, GB10 y
BF16. Emitió 26 tokens con EOS en 7,97 s. El cotejo semántico de diagnóstico
conservó «históricos», varias plantas y dos observaciones independientes
sobre balcones y locales. DQ56 cerró por PSI global repetido a los 52,52 s
con liberación acreditada. El resultado diagnóstico queda fuera de las
readmisiones operativas. Recibo Qwen (evidencia local).

Chromium verificó el 8080 servido en escritorio y móvil. MapLibre apareció
en ambos tamaños y el navegador registró cero escrituras. La API respondió
`ready` con perfil `supervised` y sin etapas protegidas. Chromium comprobó
por separado el estado parcial con Top-10 visible y ronda agotada usando
una API sintética. La regresión focalizada cubrió 169 pruebas Python,
76 Node y la build de Vite. Lectura de 8080 (evidencia local) ·
Chromium parcial (evidencia local) ·
Regresión de continuidad (evidencia local).

El cotejo F5.3 con los handoffs permitidos H33 y H28, ambos con 1.671 filas,
confirmó la ruta determinista y la cobertura insuficiente, respectivamente.
En seis sesiones alcanzadas de las últimas dos series faltaba aún el
handoff de refinamiento. El recibo local de los controles directo e inverso
del contexto ampliado conserva la misma relación y el control ambiguo
se abstuvo. La aceptación con galería requiere todavía el menú material
protegido. Handoffs geográficos (evidencia local) ·
Controles del selector (evidencia local).

El cotejo ampliado leyó 96 snapshots de desarrollo H26–H37 con 19
handoffs en el catálogo de 1.671 candidatos. Los snapshots incluyen
continuaciones de una misma sesión. Ocho handoffs usaron la ruta
determinista y once presentaron cobertura insuficiente. Se observaron
cero menús materiales con ranking geográfico. Inventario ampliado (evidencia local).

## 2026-12-09 — Serie de continuidad con DQ-Pilot v7 y Qwen segmentado

La serie selló H28 → H31 → H37 desde E0 con el mismo perfil, dos
intentos máximos de DQ-Pilot por ronda, 33 minutos por caso y cinco
de drenaje. Se reutilizó la cohorte preseleccionada de desarrollo
para comprobar regresiones. Qwen textual, DQ-Pilot, el selector y
VLM conservan sus perfiles GB10. CT2L usa CPU FP32 con cuatro hilos.
El controlador vigente, el prompt contextual, el runtime del worker
y el decodificador cotejado en CPU quedaron ligados por huellas. Los
testigos locales se usan mediante el adaptador aislado.
Registro (evidencia local).

H28 publicó un cierre parcial en E1 a los 797,08 s. El segundo
intento Q1 fue B. El testigo conservó «No puedo confirmarlo» y Qwen
mantuvo las proposiciones de E0. En Q2, el segundo intento recibió C
por volver a pedir la presencia visible de la farmacia, ya afirmada
en el relato inicial. Los primeros intentos Q1 y Q2 terminaron con
vetos de MemoryGuard por presión del host, con liberación verificada.
Hubo 1/2 intentos evaluables admitidos y 1/4 intentos operativos
admitidos. Se conciliaron diez unidades del caso y la auditoría
confirmó cero coincidencias en 18 usos de nueve fotografías públicas.
Cierre H28 (evidencia local) ·
Identidad y montajes (evidencia local) ·
Exclusión fotográfica (evidencia local).

H31 cerró en E0 a los 387,72 s con dos C y cero vetos técnicos.
El decodificador dejó pasar una interrogativa compuesta con «y cuándo».
La revisión rechazó la formulación, que pedía a la vez un color y una
relación espacial formulada como pregunta temporal. En el segundo
intento se verificó la identidad exacta del mensaje preparado en CPU y
el mensaje nativo. Ambos contenían el literal rechazado, el motivo
`human_answerable` y la instrucción para pedir un solo dato físico.
DQ-Pilot preguntó por la presencia de una fuente y dio por existente
una plaza ausente del relato. Recibió C por el referente espacial.
Cierre H31 (evidencia local) ·
Identidad y montajes (evidencia local).

H37 admitió Q1 como B y recibió «No puedo confirmarlo» del testigo.
Qwen E1 devolvió y liberó una incertidumbre explícita sobre la anchura
de la calle peatonal descrita. El comparador carecía de cobertura
para ese eco y detuvo la sesión antes de CT2L E1. El primer bloque
de admisión agotó su espera de estabilidad. La continuación de la
espera admitió el mismo UUID y la misma solicitud antes de consumir
recursos. El cierre registró 314,29 s desde esa admisión y 180,15 s de
espera inicial. La exclusión de la serie contó 37 usos de 28 vistas
distintas y cero coincidencias.
Cierre H37 (evidencia local) ·
Exclusión (evidencia local).

La serie completó 0/3 V08. DQ-Pilot registró dos B y tres C en
cinco intentos evaluables. Con los dos vetos liberados, el recuento
operativo fue 2/7. Se alcanzaron cuatro rondas, dos con pregunta
admitida y una con respuesta, texto y ranking admitidos. Qwen liberó
cinco generaciones y el comparador admitió cuatro. El diseño y el
tamaño de la cohorte limitan la inferencia sobre la campaña oficial.
Resumen y recibos (evidencia local).

La continuación separada de H28 conservó la misma operación Q3
que había quedado interrumpida antes de reservar recursos. DQ-Pilot
repitió en el primer intento la pregunta por una escalera. El segundo
preguntó cuántos carriles tenía la calle y obtuvo B. Qwen tradujo la
incertidumbre de cantidad y liberó E3. El comparador dejó el resultado
pendiente de cobertura. El cotejo posterior readmitió E3 en memoria
con cero unidades nuevas y reprodujo las 1.671 filas y el Top-50 del
CT2L físico E1. La proyección vetó los controles con texto o ranking
alterados. Una rama privada readmitió E3 con el mismo terminal y
publicó un Top-10 tras las tres rondas. OSM aplicó un fallback de
cobertura y VLM ejecutó en GB10 con cuatro vistas admitidas, cuyos
veredictos no justificaron cambiar el orden. Ambos refinamientos
conservaron el ranking exacto. Las cuatro vistas pasaron las dos
listas de exclusión. Desde la admisión inicial transcurrieron
16.424,75 s, incluidos 15.422,04 s de pausa de recuperación. El caso
queda separado de la serie desde E0 y de la referencia de 916,73 s.
Continuación H28 (evidencia local) ·
Readmisión y proyección E3 (evidencia local) ·
Top-10 recuperado (evidencia local).

La rama de H37 readmitió en la API privada el terminal Qwen E1 de
anchura. Repitió CT2L E1 en CPU con el mismo texto y pasó a Q2. El
primer intento presupuso varias calles y el segundo preguntó de forma
válida por una señal de tráfico roja en la calle descrita. La respuesta
de incertidumbre se conservó. Al preparar Qwen E2, la comprobación de
identidad detectó que el normalizador cargado desde el directorio
privado no correspondía a su ruta canónica. La rama se cerró antes de
crear una reserva o iniciar Qwen E2.
Readmisión H37 (evidencia local) ·
Cierre de la rama (evidencia local).

Con el normalizador adoptado en su ruta canónica, otra copia
ejecutó la operación Qwen E2 original, que aún carecía de despacho.
Admitió la incertidumbre sin añadir unidades y CT2L proyectó las
1.671 puntuaciones de E1. Al preparar Q3 detectó un protocolo de
preguntas copiado de la rama previa y se detuvo antes de reservar.
Los terminales anteriores y la ausencia de despacho Q3 quedaron
cotejados.
Cierre H37 E2 (evidencia local).

La continuación conservó el UUID de Q3 y reconstruyó el protocolo
ligado a su ventana. DQ-Pilot generó primero una pregunta genérica
que permitía repetir el relato. El segundo intento volvió a pedir
la misma señal roja ya preguntada en Q2. Ambos recibieron C. El
expediente cerró en E2 con dos rondas completas y conservó su último
ranking admitido.
Cierre H37 Q3 (evidencia local).

Un diagnóstico separado repitió una sola generación de H31 en GB10
con los diez JPEG, los mismos mensajes y los 3.359 tokens. El worker
montó el decodificador canónico cotejado en CPU y registró 29 pasos
de máscara. Sustituyó «y cuándo» por «y cuándruple» y mantuvo la
pregunta compuesta. El resultado fue C. Este control acredita el
montaje y muestra que el veto léxico no garantiza una pregunta válida.
El comparador incorpora también el caso de H37 «que has visto» cuando
la coletilla no cambia la ubicación ni la propiedad preguntada.
Control en GB10 (evidencia local).

## 2026-12-09 — Segunda ventana hasta las 14:00 CET

La serie de desarrollo preseleccionó H28 → H31 → H37 con el mismo
presupuesto de dos generaciones máximas por ronda y la admisión
flexible A/B/C. El perfil `dq-flexible-admission-v6` propone a
DQ-Pilot un referente singular extraído de una observación afirmativa
y una dimensión física pendiente. Se cotejan propiedades ya descritas,
preguntas anteriores y el literal rechazado cuando hay un segundo
intento. El modelo puede elegir otro detalle observable y genera toda
la pregunta. El entorno, la política de exclusión y los perfiles
computacionales se conservaron. La preselección limita cada sesión a
28 minutos con seis de drenaje y admite otra escena con al menos
24 minutos de margen antes de las 14:00 CET.
Registro sellado (evidencia local) ·
Cotejo previo (evidencia local).

H28 admitió Q1 como B a la primera. El testigo en el contenedor
aislado dejó incierto el color de la acera. Qwen generó una
incertidumbre pasiva en inglés y el comparador devolvió
`TEXT_UNVERIFIED`. El cierre conservó E0 y liberó GB10 a los
318,15 s desde la admisión. La corrección candidata comprueba la
propiedad, el referente y su contexto literal antes de asociar el
terminal a la respuesta incierta. El replay CPU readmite el
terminal liberado con cero unidades nuevas y las unidades
activas de E0 intactas. Las salidas que alteran el alcance, el
referente, la propiedad o el grado de certeza se vetan.
Cierre H28 (evidencia local) ·
Readmisión en CPU (evidencia local).

Una copia operativa de H28 readmitió E1 a partir del terminal liberado.
DQ-Pilot preguntó en Q2 si había una escalera visible en la calle
de la farmacia y obtuvo B al primer intento. El testigo dejó incierto
ese detalle y Qwen produjo una incertidumbre sin añadir unidades.
E1 y E2 conservaron las 1.671 puntuaciones y la reserva de E0. La
preparación de Q3 se detuvo por el margen mínimo de 500 s del
worker, antes de generar la pregunta. El checkpoint recuperado
conserva dos rondas completas, 18 usos nuevos de nueve fotografías
públicas y cero coincidencias con las dos listas de exclusión.
Cierre de la continuación (evidencia local) ·
Cotejo fotográfico (evidencia local).

En H31, Q1 al primer intento pidió a la vez el color y la relación
con la cafetería. El reintento cambió el foco al material visible y
obtuvo B. Qwen admitió la respuesta sobre fachada y piedra gris y CT2L
actualizó E1. Q2 fue B al verificar de forma neutral si la cafetería
estaba en el edificio. La incertidumbre preservó el texto y E2
proyectó exactamente las 1.671 puntuaciones de E1. El primer Q3
repitió Q2 añadiendo «que ves» y recibió C por equivalencia. El
reintento preguntó por el acceso exterior al edificio y obtuvo B.
El testigo dejó incierto ese acceso. Qwen produjo una incertidumbre
en inglés y el comparador detuvo la sesión en E3 antes de CT2L.
Se conservó E2. H31 cerró a los 1.052,15 s desde la admisión.
Cierre H31 (evidencia local) ·
Replay de E3 (evidencia local).

La readmisión operativa de E3 en una copia de H31 conservó la misma
operación textual, el terminal liberado y las observaciones confirmadas.
El primer arranque de la copia fue rechazado porque los recibos de
CT2L se copiaron con permisos de grupo. La segunda copia se preparó
con modo `0600` y completó `MAX_ROUNDS`. CT2L proyectó E3 con la consulta
idéntica, en 0,028 s de etapa. Las 1.671 puntuaciones y la reserva
Top-50 quedaron iguales entre E1, E2 y E3. E1 había cambiado la
primera posición, ocho posiciones del Top-10 y 20 entradas de la
reserva. El extractor de E3 quedó sin cobertura en dos cláusulas.
El verificador OSM y la rama visual conservaron el orden por
fallback exacto. Se publicó un Top-10 de diez candidatos, sin
despachos adicionales de Qwen, DQ-Pilot, selector o VLM. Se
conservaron las 30 vistas ya cotejadas de H31 sin añadir fotos. La
publicación SSE llegó a 1.475,29 s desde la admisión inicial, con
421,92 s de pausa de recuperación. Es una V08 de desarrollo
recuperada en E3. El recuento prospectivo conserva el cierre original.
Primer cierre de la copia (evidencia local) ·
V08 H31 recuperada (evidencia local) ·
Recursos (evidencia local) ·
Exclusión (evidencia local).

La serie obtuvo 4 B y 2 C, 4/6 intentos evaluables y operativos,
4/4 rondas alcanzadas y 4/6 de las dos escenas iniciadas. Fueron
0/2 V08 completas en la serie y quedó una escena de las tres
preseleccionadas sin iniciar. H37 quedó fuera por el margen mínimo
predeclarado. Las preguntas y sus recibos conservan el orden. La
diferencia frente a la serie anterior es descriptiva porque cambia
el conjunto de rondas alcanzadas. El controlador histórico que se
montó rechazó la repetición de Q3, pero omitió el motivo que debía
recibir el segundo intento. El controlador vigente sí lo reproduce
con el mismo literal. También se probó en CPU un veto del
decodificador para una segunda pregunta enlazada por conjunción.
El control bloquea el Q1 compuesto de H31 y conserva preguntas
únicas y opciones de una sola propiedad.
Resultados y denominadores (evidencia local) ·
Cotejo del controlador (evidencia local) ·
Controles del decodificador (evidencia local).

Una prueba aislada de Qwen en GB10 usó el E1 sellado de H37 y
presentó la respuesta en dos fragmentos consecutivos, conservando
sus bytes y la gramática. Qwen produjo dos unidades, retuvo
`historical` en la proposición de edificios de varias plantas y
mantuvo balcones y locales como existencias separadas. La
admisión fue `faithful_translation` y la comprobación CLIP dio
`READY_FOR_CT2L`. El worker liberó su contexto y cgroup. El ensayo
de una generación corresponde al expediente histórico H37 E1.
Terminal real y liberación (evidencia local) ·
Cotejo CPU y negativos (evidencia local).

El selector semántico candidato ordenó las alternativas por atributos
literales y restauró el identificador original al validar la elección.
En GB10 escogió el mismo referente en los dos órdenes resolubles y
admitió dos decisiones de desarrollo por control. En el caso ambiguo
también eligió una alternativa, pero el cotejo locativo independiente
encontró cero apoyos y vetó la selección. Se conservaron cero decisiones
publicadas en los tres controles y se conciliaron sus workers.
Cotejo de la permutación en CPU (evidencia local) ·
Orden directo (evidencia local) ·
Orden inverso (evidencia local) ·
Ambigüedad (evidencia local).

Un candidato sucesor expuso además la aclaración locativa literal
del mismo bloque para las relaciones abiertas. El campo quedó
vacío en el caso ambiguo. En GB10 el modelo devolvió `?` en ese
caso y mantuvo la misma plaza en ambos órdenes resolubles.
El handoff ordinario reprodujo los tres terminales liberados con
los mismos bytes de entrada y sus sellos. Entregó para verificación
una afirmación geométrica `inside` por control resoluble y cero
para el ambiguo. Los testigos de control carecen de ranking
geográfico asociado y el replay termina antes de computar la
geometría. Quedan pendientes el handoff en Atlas y su aceptación
protegida. Los tres workers quedaron liberados.
Orden directo (evidencia local) ·
Orden inverso (evidencia local) ·
Ambigüedad (evidencia local) ·
Replay del handoff (evidencia local).

La reconstrucción limpia del PR local detectó que el comprobador
de publicación de 8080 desconocía el perfil `dq-flexible-admission-v6`.
Se añadió su valor exacto a las dos comprobaciones del candidato.
La regresión valida la coincidencia del perfil y sigue rechazando
C en el recibo protegido. La publicación y el valor por defecto
conservan su configuración.
[Comprobación de aceptación](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_operational_transport.py).

## 2026-12-09 — Reactivación de GB10 y serie H28 → H31 → H37

El primer controlador H28 rechazó el alcance antes de admitirlo por dos
huellas históricas. Con las referencias actualizadas, la primera sesión
admitida falló al importar el módulo del selector desde el montaje textual.
El modelo no llegó a cargar y el cierre liberó todos los recursos. Se
acotó el import al plan del selector y se conservó el intento anterior.
Cierre de la primera sesión (evidencia local).

En la serie sucesora, Qwen3-8B BF16 admitió E0 de H28 con las dos
proposiciones originales, la farmacia visible y el pavimento de asfalto.
El worker produjo 28 tokens para 449 de entrada, con 8,80 s de
generación y cierre CUDA acreditado. CrossText2Loc recuperó 1.671
candidatos, reserva de 50 y un panel de nueve vistas. DQ-Pilot generó dos
preguntas liberadas en Q1. La primera exigía confirmar el forjado del metal.
La segunda preguntó por un edificio de la calle sin identificar cuál.
Ambas recibieron C. El cierre técnico conservó el Top-10 de E0 y tardó
420,45 s desde la admisión y 484,64 s desde el primer envío. Los dos
intentos fueron evaluables, ninguna ronda fue admitida y se registraron
cero vetos técnicos de memoria en esa sesión.
Registro sucesor (evidencia local) ·
Cierre de H28 (evidencia local) ·
Exclusión (evidencia local).

H31 admitió E0 y una traducción incremental E1. El primer Q1 atribuyó
al edificio una posición respecto de la cafetería, aunque el relato solo
ubicaba la cafetería a la derecha del observador. El segundo Q1 fue B y
el testigo aportó la fachada beige y la piedra gris de la planta baja.
Qwen interpretó el aporte con un bloque nuevo y conservó el anterior. Q2
repitió Q1 añadiendo «que ves». Su reintento volvió a presuponer la posición
relativa de la cafetería. Los dos Q2 recibieron C. El Top-10 técnico de E1
quedó publicado a los 733,41 s desde la admisión. Los cuatro intentos DQ
fueron evaluables y los recursos quedaron conciliados.
Cierre de H31 (evidencia local) ·
Exclusión acumulada (evidencia local).

H37 admitió E0 y una Q1 de nivel B al primer intento. El testigo aportó
letras blancas sostenidas por cables sobre la calle. El E1 nativo tradujo
los tres atributos y liberó sus recursos. La admisión rechazó ambos
literales por falta de cobertura del comparador. La serie conservó este
cierre a los 316,50 s desde la admisión. La ampliación del léxico compara
la posición, el color y el soporte. Un replay del terminal liberado
clasificó la traducción como fiel y conservó el texto nativo. Los controles
rechazan las pérdidas de soporte y los cambios de color, posición o
polaridad. La readmisión operativa usa una copia del checkpoint E1.
Cierre de H37 (evidencia local) ·
Replay de E1 (evidencia local).

La continuación readmitió E1 en la API con la misma operación Qwen y el
mismo recibo de liberación. CrossText2Loc generó el ranking E1. La primera
Q2 produjo salida nativa, pero el postflight registró tres páginas leídas
desde swap y emitió `FAILED` con liberación nativa incompleta. Se conciliaron
el cgroup y StageLease. La pregunta quedó fuera de admisión y la rama cerró
con dos rankings admitidos, sin Top-10 final ni crédito desde E0.
Readmisión y cierre (evidencia local) ·
Exclusión (evidencia local).

La serie cerró con 0/3 V08 completas, 2 B y 5 C. Se admitieron 2/7
intentos evaluables y operativos, 2/4 rondas alcanzadas y 2/9 rondas
previstas. No hubo vetos de memoria dentro de esta serie. Los 38 usos
de fotos públicas correspondieron a 31 JPEG distintos, con cero
coincidencias en ambos inventarios de exclusión.
Tasas y cierres (evidencia local) ·
Exclusión final (evidencia local).

El selector vigente se probó en tres controles de desarrollo con los
mismos testimonios y referencias independientes preseleccionados. Qwen
eligió `?` en los dos órdenes del caso resoluble y también en el ambiguo.
Los tres terminales se liberaron y dejaron cero decisiones OSM. El caso
ambiguo acreditó abstención nativa. Los dos positivos quedaron sin
calificar. El primer arranque del control directo había fallado antes de
cargar el modelo por una importación del backend en el intérprete aislado.
Positivo directo (evidencia local) ·
Positivo inverso (evidencia local) ·
Ambiguo (evidencia local).

### Control del selector con contexto literal contiguo

Una variante aislada del selector añadió las cláusulas contiguas del
mismo bloque al paquete. Se mantuvieron el menú, el modelo y el control
independiente. El cotejo CPU verificó que el contexto procedía del
testimonio y que todos los identificadores y alternativas coincidían.
En GB10, el orden inverso eligió `2` y la admisión local acreditó dos
decisiones de extracción. El orden directo devolvió `?` donde se esperaba
`1`. El caso ambiguo se abstuvo. Los tres workers terminaron y liberaron
sus recursos. La variante queda como prueba de desarrollo. La elección
positiva dependió del orden y falta su calificación en un handoff ordinario
y protegido.
Preselección (evidencia local) ·
Directo (evidencia local) ·
Inverso (evidencia local) ·
Ambiguo (evidencia local).

## 2026-12-09 — Contraste final V08 de H33

Una sesión nueva desde E0 completó las tres preguntas B al primer intento
y publicó el Top-10. Las cuatro recuperaciones de 1.671 candidatos
coincidieron en orden y puntuación con la referencia H33. CrossText2Loc
ejecutó E0 y E1 en CPU y proyectó E2 y E3 tras las respuestas inciertas.
Q3 acreditó el consumo del recibo E2. En Q1 se sustituyó una foto y se
revisó el panel de nuevo. Q2 y Q3 conservaron exactamente sus paneles.
Las tres observaciones se comprobaron con el testigo aislado. Qwen admitió
dos traducciones fieles y dos resultados de incertidumbre. No se hallaron
coincidencias de exclusión en 30 usos de panel y las cuatro vistas VLM.
Registro sellado (evidencia local) ·
Proyección E2/E3 y Q3 (evidencia local) ·
Exclusiones (evidencia local).

| Componente | Referencia desde admisión (s) | Contraste (s) |
|---|---:|---:|
| Qwen textual | 375,42 | 389,42 |
| CrossText2Loc | 51,26 | 51,20 |
| Paneles | 25,40 | 41,65 |
| DialogueVPR | 338,77 | 319,36 |
| Extractor determinista y OSM | 6,11 | 6,27 |
| VLM | 106,50 | 107,44 |
| Pared hasta el Top-10 desde admisión | 916,73 | 978,45 |
| Pared desde el primer envío | 980,92 | 1.090,81 |

El contraste incluyó 306,64 s de esperas de estabilidad ya contabilizadas
en sus etapas. Dentro de sus tramos, Qwen verificó pesos en 37,71 s,
mapeó en 1,18 s y generó en 29,90 s. DQ-Pilot registró 28,47 s de carga
y 43,45 s de generación. La revisión y la observación ocuparon 32,59 y
29,52 s. El tramo automático con coordinación fue de 915,93 s, 11,92 s
por encima de la referencia. La pausa de recuperación fue cero y el
Top-10 llegó por SSE 0,38 s después del terminal. Los tiempos dependen
también de la foto sustituida, las ventanas y la intervención local.

El extractor resolvió la evidencia de este handoff mediante reglas.
OSM aplicó tres bonificaciones y VLM admitió cuatro veredictos, uno
confirmatorio. El Top-10 conservó el orden final de la referencia.
Los recibos verifican la procedencia y la comprobación de duplicados.
La comparación no mide precisión geográfica. Es una V08 de desarrollo
fuera de la serie H28 → H31 → H37 y de la aceptación protegida.
Desglose y paridad (evidencia local) ·
Liberación y conciliación (evidencia local).

## 2026-12-09 — Prospectiva v3 H28, H31 y H37

Las tres escenas usaron el perfil v3 con proyección exacta habilitada
y soporte físico cuando falte identidad. Los tres recorridos se
detuvieron en E1 antes de una segunda recuperación. Se admitieron
tres B y se rechazaron dos C. El primer intento admitió 1/3 y el segundo
2/2. Hubo cero vetos técnicos de DQ-Pilot, cero V08 completas y cero
coincidencias de las 28 fotos con los inventarios de exclusión.
Registro (evidencia local) ·
Resultados y tiempos (evidencia local).

H28 y H31 fallaron por falta de cobertura de traducciones fieles.
H37 perdió en inglés el carácter histórico de los inmuebles y el
veto se mantiene. El candidato combinado readmitió en CPU solo H28 E1
y H31 E1 dentro de los 88 terminales liberados verificados. Las demás
86 evaluaciones coincidieron por completo. La readmisión posterior
conserva los expedientes de la serie en su cierre original.
Cohorte de fidelidad (evidencia local).

### Continuación H28 hasta el Top-10

La cadena de readmisiones recuperó E1 y E2 físicamente. Entraron
seis candidatos nuevos en el Top-10 E1 y ocho en E2. Las preguntas
admitidas fueron B en Q1 y Q2 al segundo intento y en Q3 al primero.
El testigo dejó incierto el color del letrero en Q3. El comparador
calificado registró el turno con cero unidades nuevas. En la cohorte
de 92 terminales, solo cambió la admisión de H28 E3.

La proyección E3 desde E2 liberada copió las 1.671 puntuaciones
y la reserva de 50 en 0,044 s. Se publicó un Top-10 definitivo
idéntico al de E2. F5.3 bloqueó la cobertura y OSM conservó el
orden. VLM conservó el orden al carecer de afirmaciones visuales
admitidas. La rama final tardó 4,02 s desde su materialización.
El reloj de la sesión original incluye 2.782,00 s de pausas entre
ramas. Este cierre queda fuera de las tres trayectorias prospectivas.
Cohorte E3 (evidencia local) ·
Top-10 y cierre (evidencia local).

### H28 independiente con el comparador actualizado

La repetición con el perfil v3 fijo y las tres correcciones de cobertura
incorporadas partió de E0 en una sesión nueva. Recuperó las mismas
1.671 puntuaciones y las nueve vistas en el mismo orden. Las dos
generaciones Q1 devolvieron la misma pregunta. La primera conservó
el juicio C cotejado y la segunda quedó en C por repetición literal.
El cierre agotó los dos intentos a los 330,70 s de la admisión,
con E0 como recuperación válida. El cotejo de exclusión obtuvo cero
coincidencias. La comparativa quedó fuera de la serie prospectiva.
Registro previo (evidencia local) ·
Cierre desde E0 (evidencia local).

El segundo paquete Q1 contenía la pregunta rechazada en el reintento
semántico. El veto nativo solo consultaba las preguntas de rondas
previas, lista vacía en Q1. Un diagnóstico privado enlazó ese literal
al veto existente. Conservó los mensajes, nueve vistas y 3.125 tokens
del paquete donante. En un único despacho liberado en 171,28 s,
DialogueVPR generó una pregunta B sobre si había un edificio de tres
plantas con ventanas grandes y balcones. El ensayo dejó intacto
el cierre original y produjo cero respuestas y publicaciones.
Cotejo CPU (evidencia local) ·
Contraste nativo y liberación (evidencia local).

El replay posterior usó los identificadores nativos de 13 terminales
liberados. Conservó íntegros los tres reintentos B históricos y bloqueó
el cierre de la C repetida de H28. La C reformulada de H31 mantuvo su
secuencia. La B del diagnóstico y la B prospectiva de H28 comparten
exactamente los 101 identificadores generados. El replay caracteriza
el efecto del veto sobre secuencias registradas.
Cohorte v3 (evidencia local) ·
Paridad de identificadores (evidencia local).

### H28 independiente con el veto literal

La última comparativa mantuvo la variante de decodificación durante
toda la sesión. Recuperó el mismo ranking E0 y ocho de las nueve
vistas de referencia. La posición restante usó otra fotografía del
mismo candidato. Cada pregunta recibió una revisión nueva. Q1
obtuvo C por pedir una comprobación visual de hierro forjado y C
por preguntar por un edificio sin identificar. La segunda pregunta
fue una paráfrasis de la C histórica y difirió del primer intento
de la sesión. El cierre agotó los dos slots y publicó el ranking
técnico de E0 a los 418,20 s desde la admisión. El cambio de foto
impide aislar el efecto del veto en esta comparativa en frío.
Cotejo de la sustitución fotográfica (evidencia local) ·
Cierre de la comparativa con veto (evidencia local).

### Diagnóstico H37 E1

El diagnóstico privado de H37 conservó E0 y la Q1 admitida. El
preflight reconstruyó un plan ordinario con una instrucción sobre
modificadores nuevos. La primera ventana se vetó por PSI global
antes del claim. La segunda pasó con el mismo paquete. La única
generación terminó con EOS en 54,53 s de despacho y liberó GB10.
La frase en inglés seguía omitiendo «históricos» y asociaba los
balcones y locales al grupo de edificios. El veto semántico mantuvo
la recuperación E0. La instrucción queda fuera del perfil activo.
Preflight CPU (evidencia local) ·
Terminal y liberación (evidencia local).

## 2026-12-09 — V08 H33 v3 con E2 y E3 desde E1

La sesión `ID_LOCAL` completó los tres
turnos y publicó el Top-10 en 916,731 s desde la admisión y 980,922 s
desde el primer intento de inicio. Las tres preguntas B pasaron a la
primera. Las revisiones y observaciones se reutilizaron tras verificar
identidad de literales, historial, paneles y contexto. La revisión
ocupó 7,160 s y la observación 5,132 s. La pared automática con
coordinación fue de 904,004 s. No hubo pausas de recuperación.
Las esperas de estabilidad sumaron 309,031 s dentro de esa pared.
Qwen dedicó 37,731 s a verificar pesos y 30,381 s a generar. CT2L
midió 12,036 s en sus dos trabajadores físicos dentro de los 51,258 s
de sus estados. Son intervalos parciales ya incluidos en la pared.
Sesión y latencias (evidencia local) ·
Desglose de los recibos (evidencia local).

CT2L ejecutó E0 y E1 físicamente. E2 y E3 proyectaron directamente
el mismo E1 liberado. Q3 se preparó y se liberó con la huella de E2.
El estado E2 pasó de 25,576 s en el contraste con E3 ya proyectado
a 0,204 s. Ahorró 25,372 s (99,20 %). E3 ocupó 0,350 s. Coincidieron
los turnos, fotografías, consultas, 1.671 puntuaciones por ronda,
reservas y el Top-10 definitivo. OSM aplicó el mismo criterio con
tres bonificaciones y VLM evaluó las cuatro mismas vistas. La nueva
pared reduce la mejor marca previa en 50,956 s (5,27 %). En esa
comparación cambiaron también los tiempos de revisión y coordinación.
Pruebas E2, E3 y Q3 (evidencia local) ·
Paridad de resultados (evidencia local).

## 2026-12-09 — Validación local del cierre sin GB10

- Qwen textual reprodujo tres salidas archivadas. Las salidas de
  torre/muro y puerta/banco conservaron el rechazo. La de plaza,
  asientos y cruce se admitió con el normalizador. La serie
  H28–H31–H37 se verificó con exclusiones y la ventana futura en
  memoria. Qwen (evidencia local) ·
  DialogueVPR (evidencia local).
- El respaldo independiente de la selección locativa se aplicó a
  tres terminales con sus liberaciones cotejadas. Se mantuvo la
  elección correcta en los dos órdenes del menú resoluble. El
  terminal ambiguo produjo abstención y cero decisiones. El
  resultado nativo histórico del caso ambiguo queda como fallo de
  selección. Reproducciones y huellas (evidencia local).
- El frontend comprobó la matriz en dos tamaños y reprodujo la V08
  liberada de H33. El control de grupo usa posiciones de una fixture
  sobre geometría pública. El control de recuperación usa la sesión
  detenida de H31 y un envío rechazado dentro de la API local.
  [Frontend y evidencias](../fases/04_integracion_ia/Frontend/README.md#validación-de-la-candidata-durante-la-pausa-de-gb10).
- El ejecutor factorial mantuvo el plan de 50 identidades y ocho
  combinaciones. La regresión comprueba que un segundo escritor
  no publica un manifiesto durante una campaña activa. Se
  reprodujo el evaluador exploratorio F5.9 por su alias histórico.
  Sus 24 rankings y el HTML coincidieron con el archivo anterior.
  Regresión (evidencia local) ·
  F5.9 (evidencia local).

## 2026-12-09 — Selección F5.3 y control de ambigüedad de H33

El candidato privado distingue la incertidumbre geométrica de la
identidad del referente. Con el lugar expreso, eligió la plaza en los
dos órdenes del mismo menú y superó la validación común. Sin esa frase,
eligió una opción que la referencia había dejado indeterminada. Se
conserva el resultado negativo y el candidato queda en desarrollo.
El primer arranque del control ambiguo terminó antes de cargar el
modelo porque el trabajador aislado importó una dependencia del
controlador. Se limitaron esas importaciones a la preparación y la
evaluación y se verificó la entrada con el intérprete nativo.
Terminales y cierres (evidencia local).

El control CPU acepta una selección locativa si un referente único
coincide con la posición explícita al final del mismo bloque. Catorce
pruebas cubren cambios de orden, dos lugares homónimos, negación,
rectificación y cambio de bloque, entre otros. En la repetición de OSM
con la reserva archivada, los dos positivos repitieron los tres
ajustes y el mismo orden. El control ambiguo de respaldo conservó
las 50 posiciones y produjo cero decisiones OSM.
Controles locativos (evidencia local) ·
Repetición OSM (evidencia local).

## 2026-12-09 — V08 H33 v3 con proyección exacta de CT2L E3

La sesión `ID_LOCAL` completó los tres
turnos y publicó el Top-10. Las tres preguntas admitidas fueron B.
Q1 prosperó en su primer intento y Q2 y Q3 en el segundo después de
un veto de memoria por ronda. Los tres paneles de diez vistas, los
turnos, las consultas y las 1.671 puntuaciones y 50 posiciones de
reserva de cada ronda coincidieron con la referencia v3 fijada.
Qwen E0–E3 y CT2L E0–E2 se ejecutaron con supervisión. CT2L E3
proyectó las puntuaciones de E2 tras acreditar identidad computacional,
mismos activos y liberación del origen. El estado E3 pasó de 25,885 s
a 0,343 s, con un ahorro de 25,542 s (98,68 %). El envoltorio tardó
0,022 s y no abrió una operación nativa de destino.
Cierre de la sesión (evidencia local) ·
Recibo de proyección (evidencia local).

El recorrido tardó 1.478,143 s desde la admisión y 1.542,336 s desde
el primer inicio. Incluyó 1.083,012 s automáticos y de coordinación,
124,898 s de revisión, 16,746 s de observación y 252,959 s de pausa
por recuperación. La referencia conserva 967,687 s desde la admisión.
F5.3 determinista admitió el contexto, OSM aplicó tres bonificaciones
y cambió 16 posiciones de la reserva en 6,356 s. VLM evaluó cuatro
vistas en 103,881 s, sustentó una y permutó las dos primeras posiciones.
El cotejo fotográfico cubrió 30 usos del panel, 18 vistas de panel
distintas y cuatro de VLM. Las dos referencias excluidas permanecieron
ausentes. El alcance se mantuvo en desarrollo.
Exclusión (evidencia local) ·
Identidad de mensajes Q1–Q2 (evidencia local).

## 2026-12-09 — Serie prospectiva v5

H26, H29 y H33 se registraron desde E0 con el mismo sistema, perfil,
decodificador y presupuesto de dos intentos por ronda. La hipótesis
era que alinear las instrucciones de sistema y usuario con la
admisión flexible permitiría avanzar con preguntas físicas nuevas.
El filtro de repetición del segundo intento pasó su calificación CPU.
El contraste mantuvo las detenciones en sus expedientes originales.
Protocolo y registro (evidencia local).

| Caso | A | B | C | Admisión textual posterior | Última recuperación |
|---|---:|---:|---:|---|---|
| H26 | 0 | 1 | 0 | E1 dejó incierto el alcance de «uso» frente a «tipo específico» | E0 |
| H29 | 0 | 0 | 2 | Agotó Q1 por dos presuposiciones | E0 |
| H33 | 0 | 1 | 1 | E1 dejó sin cubrir el matiz rojizo y la prominencia visual | E0 |

Pasaron 2/5 preguntas, 40,00 %, con 1/3 al primer intento y 1/2 al
segundo. Los cinco intentos se evaluaron en Q1 y ninguno sufrió un
veto técnico. Q2 y Q3 quedaron sin ejecutar. Se completaron 0/3
trayectorias. La v4 registró 3/5 evaluables y la referencia histórica
19/28. El ranking de E0 coincidió entre v4 y v5 en los tres casos.
H26 conservó las diez vistas en el mismo orden y H29 y H33
compartieron nueve vistas cada uno. Los mensajes v5 cambiaron por
diseño. Las dos políticas de exclusión cotejaron 30 usos de vistas,
28 JPEG públicos distintos, sin coincidencias registradas.
Resumen y parciales (evidencia local) ·
Contraste de entradas (evidencia local) ·
Exclusión fotográfica (evidencia local).

La evaluación del segundo Q1 de H29 v5 y la histórica asignaron C y
B al mismo literal. La revisión inicial había interpretado la plaza
como marco observacional. La actual exige confirmación para situar en
la plaza el arco ya identificado. Ambas etiquetas quedan ligadas a
sus recibos. La construcción interrogativa también aparece en dos B
con referente sustentado, por lo que su forma no basta para vetarla.
Cotejo de siete revisiones (evidencia local).

El cierre de Q3 de H36 se cotejó aparte con su Top-10 E2 fijo.
Mapillary completó las dos consultas de los candidatos sin vista y
devolvió 201 y 22 registros. Ninguno superó la geometría y la cobertura
se mantuvo en ocho vistas. La vista usada antes para el candidato de
rango 5 abarca también el candidato de rango 8 en E2. El catálogo
local, veinte índices de caché y el inventario público de Commons
aportaron cero opciones adicionales compatibles en los dos huecos.
Reabrir exige una vista nueva o metadatos de cámara verificables que
permitan una asociación única con uno de los candidatos.
Cotejo de cobertura reproducido en CPU (evidencia local).

## 2026-12-09 — Validación nocturna de DialogueVPR y F5.3

La serie fijó H33, H29 y H26 antes de E0, con DQ-Pilot, la misma
apertura interrogativa y la política `dq-flexible-admission-v4`. Los
tres casos usan testigos de desarrollo verificados y la misma exclusión
fotográfica. Los cierres se registran dentro de la serie. Las
readmisiones se evalúan en sus propios expedientes.
Preselección y huellas (evidencia local).

H33 y H29 admitieron la primera pregunta como B y A respectivamente.
H33 consumió su primer intento por un veto PSI del host. En ambos
casos Qwen E1 completó su operación y la admisión textual detectó
cobertura insuficiente. La corrección candidata conserva el color
rojizo y la visibilidad de la torre de H33. Su posición dentro de la
plaza queda incierta. En H29 conserva los componentes y los colores
observados de la fachada. La reproducción abarcó 68 terminales
liberados y cambió dos decisiones de parada a admisión.
H33 (evidencia local) ·
H29 (evidencia local) ·
Reproducción (evidencia local).

| Escena | A | B | C | Fallos de generación sin pregunta evaluable | Último ranking válido |
|---|---:|---:|---:|---:|---|
| H33 | 0 | 1 | 0 | 1 veto de memoria | E0 |
| H29 | 1 | 0 | 0 | 0 | E0 |
| H26 | 0 | 1 | 2 | 0 | E1 |

La admisión fue 60,00 % entre preguntas evaluables y 50,00 % sobre
los seis intentos. El primer intento admitió 2/3 preguntas evaluables
y el segundo 1/2. Q1 admitió 3/3. H26 conservó las 1.671
puntuaciones tras la respuesta incierta y agotó Q2 al repetir la
presencia del edificio de esquina. La serie cerró en 0/3
trayectorias completas. La comparación de tasas con el 67,86 %
anterior es descriptiva.
Estadísticas finales (evidencia local).

Un contraste singular conservó la entrada de la segunda Q2 de H26,
incluidas diez vistas, 3.305 tokens y el ranking E1 liberado. El
decodificador candidato recibió el rechazo de la misma ronda y
vetó el cierre de la reformulación con otro artículo. DQ-Pilot generó
una pregunta sobre la unicidad del edificio en la intersección. Se
clasificó como B por solicitar un dato nuevo con cobertura visual
limitada. El expediente original conserva su cierre técnico.
Calificación de tokens (evidencia local) ·
Terminal y revisión (evidencia local).

El cotejo de las Q1 históricas de H33 confirmó identidad de mensajes,
cinco tensores CPU y generación sin muestreo. El perfil declarado usa
BF16 con SDPA. Una fuente de contexto tiene huellas distintas en los
dos planes. El runtime usa modo de evaluación e inferencia. Las trazas
carecen del estado aleatorio y del kernel SDPA efectivo, por lo que la
causa exacta queda abierta.
Recibo de comparación (evidencia local) ·
[Reproducibilidad de PyTorch](https://docs.pytorch.org/docs/stable/notes/randomness.html).

El camino crítico de la mejor V08 H33 trata los 259,04 s de
estabilidad como parte de sus 967,69 s. Otras partidas de la pared
fueron 28,07 s de preflight nativo, 76,46 s de preparación CPU,
530,63 s del resto automático, 72,96 s de observación y revisión y
0,53 s de transporte. La observación de estabilidad ya coincidió
con 63,15 de los 67,13 s de preparación en los seis despachos que
aún esperaban madurez. La reproducción de ocho ventanas y 88
controles negativos mantuvo las reglas de despacho. Acelerar solo
esas seis preparaciones conservaría la misma hora de madurez si el
host mantiene la misma secuencia de muestras.
Camino crítico de H33 (evidencia local).

El alcance singular H28 completó su generación. La lectura final de
telemetría perdió el cgroup del proceso secuencial durante su salida.
El supervisor emitió `STOPPED_MEMORY` y acreditó el cgroup retirado y
la liberación. La prueba consumió el único lanzamiento autorizado de
ese alcance. La salida queda en el expediente de diagnóstico.
Cierre H28 (evidencia local) ·
Cotejo de la última muestra (evidencia local).

El alcance singular H33 ligó los 52 activos y el testimonio de
desarrollo con la referencia independiente favorable a la plaza.
Qwen procesó 196 tokens y generó 11. La generación
tardó 5,51 s y el controlador, 38,59 s. El terminal `SUCCEEDED`
emitió `p29=?` y el control común devolvió `coverage_blocked`.
El caso acredita la abstención y el cierre supervisado. La
selección ordinaria positiva sigue pendiente. La cláusula explícita
de contención sostuvo tres intersecciones en un contraste CPU sobre
la reserva archivada. El despacho singular publicó cero decisiones
OSM. StageLease quedó libre y el cgroup fue retirado.
Selección y cobertura (evidencia local) ·
Control CPU (evidencia local) ·
Cierre de recursos (evidencia local).

Un control adicional de concordancia ligó «ella» a la calle del
testigo H28. El control de admisión CPU conservó ese referente al
invertir el orden de las menciones. `?` y la supresión del antecedente
dejaron cero decisiones. El menú contiene una sola extracción
material y el calificador ordinario exige dos. La relación de
proximidad quedó pendiente de revisión geométrica y semántica. El
control solo consumió CPU.
Cotejo de concordancia (evidencia local).

## 2026-12-08 — Serie prospectiva de referentes sustentados

Se registró H31, H33 y H36 antes del primer envío. Los tres conservaron
el perfil computacional común y la política `dq-flexible-admission-v3`.
La revisión se hizo con el literal, las vistas públicas y el historial de
la sesión. El testigo aislado respondió desde testimonios verificados.
Los 13 controles archivados conservaron cinco admisiones y ocho
rechazos. El ensayo prospectivo produjo los siguientes resultados.

| Caso | A | B | C | Fallos de infraestructura en generador | Última recuperación | Cierre |
|---|---:|---:|---:|---:|---|---|
| H31 | 0 | 1 | 3 | 0 | E1 | Agotó Q2 tras repetir el marco de referencia incorrecto. |
| H33 | 0 | 0 | 0 | 2 | E0 | MemoryGuard detuvo los dos intentos de Q1 por presión del host. |
| H36 | 1 | 1 | 0 | 0 | E2 | La adquisición aportó ocho fotos compatibles frente al mínimo de nueve. |

La admisión fue 3/6 entre las generaciones evaluables, 50,00 %.
El registro previo admitió 21/43, 48,84 %, y completó 4/13 V08.
La nueva serie completó 0/3. En primer intento se admitieron 2/4
generaciones evaluables y en segundo, 1/2. Q1 admitió 2/3 y Q2,
1/3. Q3 quedó sin ejecución. Dos de los tres C se debieron a un
referente o relación presupuestos y uno fue la repetición literal
de un rechazo previo. Las dos detenciones de H33 carecieron de
una pregunta evaluable. El cotejo posterior reunió las
liberaciones originales del supervisor y la conciliación de StageLease.
Preselección y protocolo (evidencia local) ·
Cotejo por ronda e intento (evidencia local) ·
Conciliación de H33 (evidencia local).

H36 admitió B en Q1 y A en Q2 al primer intento. Su testigo confirmó
la presencia de árboles y dejó incierto su tamaño. E1 introdujo dos
candidatos nuevos en el Top-10 y E2 introdujo otros dos respecto de E1.
El primer puesto se conservó en ambos tramos. Las equivalencias
textuales recién cubiertas retuvieron el tono de las fachadas y la
diferencia entre presencia y tamaño. H31 y H36 readmitieron tres
terminales Qwen ya liberados con cero generaciones adicionales.
La comparación de Q1 conservó los 1.671 resultados y las diez
fotos por orden y huella en H31 y H36. La etapa de preguntas fue
83,74 s más corta en H36 y 52,60 s más larga en H31, por el
número de intentos observado en cada escena. H33 compartió nueve
fotos y quedó sin estimación pareada por las dos detenciones.
Recorrido H36 (evidencia local) ·
Comparación controlada de Q1 (evidencia local).

### V08 cartográfica de H33

Este caso quedó preseleccionado por la observación «Me encuentro en una
plaza». Conservó DQ-Pilot, la política v3 y la misma sesión desde E0
hasta el Top-10. Las tres preguntas fueron B y se admitieron al primer
intento. El testigo confirmó una torre alta de ladrillo rojizo y dejó
inciertos su número de plantas y su forma. E1 introdujo seis candidatos
nuevos en el Top-10 y cambió el primer puesto. E2 y E3 conservaron los
1.671 resultados de E1. Una readmisión conservó el terminal Qwen de
E1 y restauró el matiz «rojizo» a partir del literal. Antes de E3, el
controlador volvió a cargar la cobertura F5.3 con el mismo checkpoint
de preguntas, respuestas y rankings. La transferencia duró 2,36 s.
Preselección cartográfica (evidencia local) ·
Recorrido desde E0 (evidencia local).

F5.3 acreditó las cinco cláusulas por la ruta determinista. Conservó
los dos turnos inciertos por separado y emitió un único claim elegible
para OSM. Tres de las 50 celdas tuvieron intersección compatible en
EPSG:25830 y recibieron +0,1. Las otras 47 quedaron sin verificar, con
ajuste cero. OSM reordenó 16 posiciones de la reserva y conservó el
Top-10. El VLM procesó cuatro fotos, emitió un veredicto sustentado
y tres sin verificar, y promovió al candidato visual del segundo al
primer puesto con +0,1. Las diez entradas del Top-10 se conservaron.
La precisión se evaluará con las descripciones definitivas.
Cotejo geométrico y ranking (evidencia local) ·
Reproducción de las 50 puntuaciones y orden VLM (evidencia local).

La comparación de contención frente a visibilidad sobre la reserva
archivada anterior produjo cinco ajustes y dos nuevas entradas en el
Top-10. Con el literal de visibilidad conservó puntuaciones y orden.
Ambas condiciones archivadas se calcularon sobre una única reserva
de 50. La nueva V08 usó la reserva recalculada por su propio diálogo.
Contraste de la reserva anterior (evidencia local).

El control H28 prepara una referencia pronominal con dos hechos del
testimonio verificado. La paráfrasis genera dos opciones y una
abstención. La anotación previa liga «ella» a la calle, que el
testimonio distingue de la fachada situada al otro lado de la
calzada. La opción de referencia acredita cobertura y deja la
proximidad sin verificación geométrica. El alcance del selector queda
en `PENDING_OPERATOR_AUTHORIZATION` para un lanzamiento singular.
Control de referencia y opciones (evidencia local) ·
Alcance del selector (evidencia local).

Un cotejo en CPU verificó las 54 huellas ligadas al alcance. La
paráfrasis sellada deja dos antecedentes de «ella». La referencia
independiente identifica la calle a partir del testimonio que
precede a la paráfrasis. La validación formal acepta ambos
identificadores y la abstención conserva la incertidumbre.
Invertir el orden de las menciones intercambia los identificadores.
Añadir «Estoy junto a la calle» conserva el menú y aporta una
aclaración en el propio texto. El contraste usa respuestas
fijadas para cotejar la admisión. Las variantes carecen de efectos
en OSM y solo se ensayaron en CPU.
Ambigüedad y cobertura del control H28 (evidencia local).

La réplica factorial de H33 completó E3 con la misma descripción y
las mismas tres preguntas y respuestas. Coincidieron por ronda las
1.671 puntuaciones de CT2L, las puntuaciones de ambos refinamientos
y el Top-10 final. El primer panel compartió nueve fotografías y
los otros dos coincidieron en fotos y orden. La réplica ajustó
automáticamente el color «rojizo» en E1 con las equivalencias
textuales ya fijadas y guardó los tres recibos del testigo aislado.
[Reproducción en el factorial local](FACTORIAL_SIMULATED_OBSERVER.md#primera-v08-completa-del-brazo-factorial-v3) ·
Comparación por etapa (evidencia local).

La reproducción de CPU de la regla de redundancia identificó los
dos rechazos reales de H29 factorial en Q2. Antes de usarla en la
serie posterior conservó las 21 preguntas admisibles del archivo
y otras diez de v3. La prueba incluye un mismo lugar con respuesta
incierta, atributos cambiados y dos lugares del mismo tipo. El
contraste mide detección, y la continuación requiere otra pregunta
válida del generador en el presupuesto de la ronda.
Cotejo de redundancia (evidencia local) ·
Regresión integrada (evidencia local).

### Dos cierres por fidelidad con fuentes fijadas

H29 admitió una pregunta B sobre una barandilla al segundo intento.
El testigo confirmó una ventana con balcón y barandilla negra y
dejó incierto el hierro forjado. La traducción conservó las tres
partes y el comparador la rechazó por cobertura. H33 admitió una
pregunta B sobre el número de plantas. Qwen generó una expresión
de incertidumbre que tradujo «plantas» como «plants». El comparador
cerró ambos casos en E0 y se conservaron sus terminales nativos
liberados. La serie mantuvo las fuentes preseleccionadas.
H29 y cotejo bilingüe (evidencia local) ·
H33 y prueba de normalización (evidencia local).

La Q1 de H33 fijo y la de H33 factorial usaron las mismas diez
fotos por orden y huella, los mismos mensajes y los mismos ajustes
de generación. La salida nativa cambió de tipo de torre a número
de plantas. Los recibos de preparación difieren en el identificador
de solicitud. La revisión de ambos literales mantuvo B. El
contraste observó variabilidad aun con muestreo desactivado y
dejó la causa sin aislar. El cierre de H33 fijo impide un cálculo
pareado de rendimiento completo.
Identidad de entrada de DQ-Pilot (evidencia local) ·
Contraste de la réplica fija (evidencia local).

Una candidata acotada preserva la relación entre la ventana, el
arco, el balcón y la barandilla. La incertidumbre de material
requiere una observación compatible inmediatamente anterior.
Para el eco incierto sobre el número de plantas, la candidata
conserva el literal del testigo y deja intacta la entrada de CT2L.
La reproducción de CPU con 54 terminales liberados cambió solo
las dos salidas objeto de la prueba. Se mantienen los puntos de
cierre de la serie.
Reproducción de los terminales (evidencia local) ·
Regresión focalizada (evidencia local).

H27 admitió dos B al primer intento y conservó E1 tras la incertidumbre
sobre el edificio. El turno posterior preguntó por un poste de luz.
El supervisor detuvo Qwen E2 por memoria y se comprobaron la
liberación y la retirada del cgroup. La segunda serie concluyó
con cuatro admisiones de cinco generaciones y 0/3 V08 bajo el
mismo perfil. La prueba posterior fija las dos correcciones de
fidelidad desde E0 y registra dos casos de regresión y un control
de apertura con H26.
Serie con fuentes fijadas (evidencia local) ·
Cotejo de H27 (evidencia local) ·
Preselección posterior (evidencia local).

En la serie posterior, H29 cerró E0 tras una parada de memoria en
el primer intento de Q1 y una pregunta compuesta en el segundo.
H33 completó el diálogo con tres B al primer intento y replicó la
V08 factorial. Coincidieron por ronda el literal, las respuestas,
los diez JPEG y su orden, las consultas y las 1.671 puntuaciones.
También coincidieron las cuatro fotos del lote VLM, los ajustes OSM
y visual y el Top-10 final. La salida de incertidumbre de Q2 se
procesó mediante la regla de incertidumbre ya existente. La
prueba en CPU con el terminal de H33 fijo acredita específicamente
la corrección del eco que contenía «plants».
Cierre de H29 (evidencia local) ·
Paridad de H33 (evidencia local).

H26 descartó en Q1 una pregunta que daba por hecha la presencia de
árboles. El reintento consultó de forma neutral por un poste de luz
y se admitió como B. Q2 fue B al preguntar por la parte superior de
la fachada del edificio de esquina. La fórmula inglesa «The witness
cannot confirm…» provocó el cierre textual en E1. El checkpoint y las
cifras de la serie quedaron archivados en ese estado. La tercera
serie obtuvo cinco admisiones de siete generaciones evaluables y
una V08 completa de tres.
Cierre preseleccionado de H26 (evidencia local) ·
Cifras al cerrar la serie (evidencia local).

La corrección posterior reconoce ese estilo de discurso indirecto
cuando el testigo solo expresa incertidumbre. Conserva su literal
y deja vacía la actualización de CT2L. Cambió únicamente el resultado de H26 al
reproducir 64 terminales liberados. Los controles incluyen
afirmaciones introducidas y respuestas que cambian la modalidad.
El supervisor readmitió la salida original de Qwen E2 y
conservó el literal del testigo. La continuación consta en la
misma sesión, después del punto de cierre prospectivo.
Cotejo de los 64 terminales (evidencia local) ·
Autorización de readmisión ligada a la liberación (evidencia local).

En un contraste sintético de seis ecos con una afirmación añadida,
cuatro seguían el recorrido de incertidumbre con cero unidades
admitidas. El control de CPU preparado distingue esas cuatro
formulaciones, conserva el veto de las otras dos y reproduce los
64 terminales archivados con la misma decisión y las mismas
unidades de recuperación. La comprobación de ese control queda
en desarrollo offline.
Contraste de ecos con afirmación (evidencia local).

## 2026-12-08 — Comparación archivada de las políticas de admisión

Se reclasificaron diez salidas ya archivadas. El corte incluyó las
cuatro Q2 diagnósticas del día, las Q3 rechazadas del checkpoint H36 E2,
tres controles de H27 y la Q3 admitida de H37. Se revisó cada literal
junto con sus criterios previos. La política estricta admitió 2/10.
La flexible admite 5/10, con dos A, tres B y cinco C. Tres de los
ocho rechazos históricos de este corte se debieron al requisito de
discriminación. La muestra reúne diagnósticos y controles dirigidos,
por lo que estas proporciones describen solo los diez registros.

| Registro | Admisión estricta | Nivel flexible | Motivo |
|---|---|---|---|
| H27 Q2, mediodía | Rechazo | B | El testigo puede inspeccionar la acera. La presencia de un límite fijo es compatible con ambas vistas. |
| H33 Q2, mediodía | Rechazo | B | Se identifica el borde de la plaza. «Estructura fija» engloba las dos configuraciones comparadas. |
| H27 Q2, madrugada | Rechazo | B | La densidad del arbolado puede describirse desde el lugar. Las vistas confunden densidad, follaje y encuadre. |
| H33 Q2, madrugada | Rechazo | C | El borde entre los edificios queda sin identificar. |
| H36 Q3, primer intento | Rechazo | C | Da por confirmados varios carriles y una separación física. |
| H36 Q3, segundo intento | Rechazo | C | Repite la presuposición sobre la separación. |
| H27 Q1 | Admisión | A | El separador de la calzada tiene contraste observable en las vistas. |
| H27 Q2, primer intento de trayectoria | Rechazo | C | Vuelve a preguntar por la presencia del mismo separador. |
| H27 Q2, segundo intento de trayectoria | Rechazo | C | Presupone el separador cuya presencia el testigo dejó incierta. |
| H37 Q3 | Admisión | A | Los fondos de calle presentan rasgos físicos distintos. |

El cotejo consumió cero generaciones. Conserva los recibos y tasas
originales. H36 permanece en E2 con el presupuesto histórico de Q3
agotado. La serie prospectiva usa los tres casos preseleccionados antes
del nuevo despacho, H26, H29 y H31, con el mismo perfil y testimonios
locales verificados.
Comparación individual y huellas (evidencia local).

El cotejo ampliado unió las 33 generaciones con traza nativa a los
cinco registros del corte inicial que esa traza no incluía. Quedaron
38 generaciones archivadas, con seis A, cuatro B y 28 C. La
admisión estricta fue 6/38 y la flexible 10/38. Cuatro de los 32
rechazos estrictos se debieron al requisito de discriminación. Se
preservó la proyección literal de una principal recuperada en H33,
con vínculo al mismo terminal y a su revisión. La ampliación
comparó generaciones archivadas y consumió cero inferencias.
Clasificación de los 38 registros (evidencia local).

### Readmisión de H29 E1 en la serie prospectiva

H29 admitió la primera pregunta de DQ-Pilot como B en el primer
intento. La respuesta del testigo describió el tamaño del arco, la
fachada del edificio y la plaza visible a través del arco. Qwen
conservó los tres datos. El comparador dejó sin analizar la
construcción del arco situado bajo el edificio y la línea de visión
a través del arco. Se añadieron equivalencias acotadas que mantienen
el tamaño, el color y la línea de visión. Las regresiones conservan
el veto por cambio de color, inversión de negación o sustitución de
visibilidad por acceso. El controlador readmitió E1 con el mismo
terminal liberado y cero llamadas nuevas a Qwen.
Recibo de readmisión (evidencia local).

### Cierre de H26 desde E0

H26 admitió Q1 al segundo intento con nivel B. El primer intento
repetía la fachada curva confirmada. La respuesta incierta a Q1
conservó las 1.671 posiciones de E0 en el mismo orden en E1. Las
dos Q2 aludieron a una propiedad genérica de la intersección sin
precisar qué debía mirar el testigo. El backend cerró en E1 con el
Top-10 de la última recuperación válida y cuatro generaciones
liberadas. La pared parcial fue de 761,41 s, con 11,27 s para el
testimonio y 103,79 s para las revisiones de preguntas.
Etapas, reintentos y cambios de ranking (evidencia local).

Chromium recuperó ese Top-10 técnico y el SSE en 1.440 y 390 px.
MapLibre renderizó las dos perspectivas. Desde el cierre, el botón
de añadir observaciones precargó el literal inicial y conservó
los tres controles del formulario. La reproducción usó el socket
privado y terminó sin solicitudes POST.
Recibo de Chromium (evidencia local).

### Resultado de la primera serie y contraste de generación

H26, H29 y H31 iniciaron sesiones independientes desde E0 con
`dq-flexible-admission-v1`. Las tres admitieron una Q1 de nivel B.
H26 la admitió en el segundo intento y H29 y H31 al primero. La
serie generó diez salidas y registró tres B y siete C. Las tres
sesiones terminaron en E1 al agotar Q2. El patrón común fue
reproducir la expresión «propiedad física» de la consigna sin
nombrar un detalle concreto. En H29 y H31 el segundo intento
repitió literalmente la Q2 ya rechazada.

H31 readmitió E1 con su terminal original liberado. Qwen había
conservado literalmente la respuesta incierta en español. La
normalización conserva ese literal en el diálogo y proyecta cero
unidades nuevas a CT2L. La prueba mantiene el rechazo si el modelo
añade una afirmación. Los tiempos de H26, H29 y H31 son parciales.
H26 (evidencia local) ·
H29 (evidencia local) ·
H31 (evidencia local) ·
Readmisión de H31 (evidencia local).

La candidata `dq-flexible-admission-v2` conserva la regla de
admisión. El mensaje pide nombrar el elemento y solicitar un dato
concreto. La generación recibe categorías de observación y el
motivo del reintento. El literal rechazado queda ligado a la
operación para detectar repeticiones. La segunda serie vuelve a
partir de E0 en el orden preseleccionado.
Hipótesis preregistrada (evidencia local) ·
Regresión previa (evidencia local).

En H26, la descripción, los 1.671 resultados y puntuaciones de
E0 y las diez fotos por huella y orden coincidieron entre los
dos perfiles. Q1 pasó de dos despachos (C, B) a uno (B).
La suma observada de los despachos de Q1 bajó de 165,17 a 92,46 s
y la generación de 32,45 a 12,62 s. Son intervalos de Q1 y las
ventanas de estabilidad de los despachos fueron distintas.
Comparación controlada de entrada y recibos (evidencia local).

En E1 de la segunda H26, Qwen tomó de la pregunta una relación de
esquina que el testigo había omitido al describir los edificios
residenciales. La readmisión conservó la observación sobre el uso y
las plantas y retiró la relación importada. La regla exige la
pregunta y el literal de origen correspondientes. La regresión
mantiene el rechazo por cambio de uso, número o información extra.
La salida nativa queda archivada con su recibo de liberación.
Recibo de H26 E1 (evidencia local).

### H26 E2 con la variante de generación

H26 admitió Q1 y Q2 al primer intento, ambas de nivel B. La
respuesta de Q1 cambió el primer candidato y dejó ocho entradas
nuevas en el Top-10 y 21 en la reserva. Q2 preguntó por la señalización
de la intersección. El testigo no pudo confirmarla y E2 repitió las
1.671 posiciones de E1. Las dos Q3 repitieron Q1 con la misma
errata. La primera quedó rechazada por revisión dirigida y la segunda
por la comprobación de redundancia exacta. La sesión conservó el
checkpoint de E2 y su Top-10 técnico. Los tres paneles usaron diez
fotos. Se verificó la liberación de los diez despachos nativos. Los
1.092,27 s de pared corresponden a un recorrido parcial.
Recibo y desglose de H26 E2 (evidencia local).

En la segunda ejecución de H29, E0 reprodujo las 1.671
puntuaciones y posiciones. Las fotos del panel variaron. Q1
fue B al primer intento en ambas ejecuciones. Qwen conservó el
tamaño del arco, la fachada, la relación con el edificio y la
línea de visión, y volvió a mencionar la piedra que E0 ya
acreditaba. La normalización descuenta esa mención reiterada solo
si el estado anterior identifica un único arco de piedra. El
cotejo conserva el veto por cambios de material, tamaño, color,
posición o visibilidad. El terminal de E1 se readmitió tras su
liberación, con cero lanzamientos de Qwen.
Comparación de Q1 (evidencia local) ·
Autorización de readmisión (evidencia local).

### V08 completa de H29 con inferencia visual

H29 completó E0–E3 con tres preguntas B y una C. La Q2
genérica se rechazó y su reintento preguntó por mobiliario
urbano. Q3 consultó específicamente la presencia de un farol,
sin darla por hecha. Las dos respuestas inciertas conservaron
las 1.671 posiciones de E1 en E2 y E3. La respuesta a Q1
cambió el primer candidato y dejó seis entradas nuevas en el
Top-10 y 28 en el Top-50. E0 y E1 reprodujeron las puntuaciones
y el orden completos de la primera serie.

F5.3 determinista examinó seis cláusulas y encontró dos sin
alternativas. El selector híbrido no era elegible. OSM ejecutó
la ruta de neutralidad y conservó las 50 posiciones sin ajustes.
VLM examinó la reserva de 50 y procesó un lote GB10 BF16 de
cuatro fotos admisibles con dos afirmaciones. Los ocho veredictos
incluyeron dos soportes y seis no verificables. Dos candidatos
recibieron un ajuste positivo con β = 0,1. El Top-50 y el Top-10
conservaron el orden anterior. Se verificaron la asociación
foto–candidato, las ocho decisiones, la comprobación de
deduplicación OSM–VLM y los 13 recibos de liberación nativa.

| Tramo medido en H29 | E0 o Q1 | E1 o Q2 | E2 o Q3 | E3 | Total |
|---|---:|---:|---:|---:|---:|
| Qwen textual | 57,66 s | 76,12 s | 81,42 s | 76,24 s | 291,43 s |
| CrossText2Loc CPU | 25,44 s | 25,53 s | 25,53 s | 25,83 s | 102,33 s |
| DialogueVPR, con el reintento de Q2 | 109,88 s | 209,89 s | 115,67 s | | 435,44 s |
| Preparación de paneles | 10,13 s | 13,72 s | 1,95 s | | 25,80 s |
| Respuesta del testigo aislado | 6,35 s | 5,02 s | 4,72 s | | 16,09 s |
| F5.3 y OSM, intervalo de API | | | | 0,38 s | 0,38 s |
| VLM, intervalo de API | | | | 124,01 s | 124,01 s |

El envío admitido llegó al Top-10 por SSE en 1.205,22 s.
La pared del servidor fue de 1.204,95 s, de los que 980,15 s
fueron procesamiento y coordinación, 96,35 s revisión,
16,09 s observación y 112,37 s recuperación de E1. El primer
envío, durante la maduración inicial, quedó 64,19 s antes del
admitido. Frente a los 1.359,05 s de pared del servidor de H37,
la diferencia observada es de 154,10 s (11,34 %). Cambiaron la
escena, el diálogo y las condiciones de refinamiento.

Las esperas de estabilidad instrumentadas sumaron 266,79 s.
DQ-Pilot ocupó 47,90 s en generación y 37,99 s en carga para
sus cuatro despachos. Los nueve JPEG de E1 y E2 coincidieron
por huella y orden. Su adquisición pasó de 13,35 s con ocho
descargas a 1,54 s con cero descargas. El lote visual preparó
cuatro fotos en 13,81 s, verificó los pesos en 8,44 s y reutilizó
el procesador y el tokenizador después de la primera vista.
Cotejo completo y desglose nativo (evidencia local).

### Comparación de Q1 y readmisión de H31

Las dos sesiones H31 obtuvieron el mismo ranking E0 completo y
las diez mismas fotos por huella y orden. La primera política
admitió Q1 al primer intento, con 88,30 s de despacho. La
variante focalizada produjo una interrogativa precedida por
«A mi derecha» y la validación la rechazó por forma incompleta.
Su segundo intento preguntó por la fachada de la cafetería y
fue B. Los dos despachos sumaron 204,34 s, 116,03 s más que el
primero en la política anterior. En H26, con paridad de entrada,
la misma variante había ahorrado un despacho.

El testigo confirmó el letrero negro de la cafetería. Qwen lo
conservó. El comparador se amplió para cotejar el tipo de
establecimiento, el color y un solo letrero. Los controles
rechazan otra entidad, número, posición, color, negación o
atributo. E1 reutilizó el terminal nativo ya liberado.
La respuesta cambió la primera posición e incorporó un
candidato al Top-10 y diez a la reserva. Q2 se detuvo tras
una pregunta que confundía dos datos de una vía sin identificar
y una salida que volvió a comenzar con «A mi derecha». El
Top-10 técnico de E1 quedó accesible. Se verificó la liberación
de los dos despachos que registraron fallo de formato.
Comparación de Q1 (evidencia local) ·
Recibo de H31 E1 (evidencia local) ·
Cotejo de H31 (evidencia local).

La serie focalizada cerró con seis B y seis C, cuatro
admisiones al primer intento y dos al segundo. Una de tres
trayectorias completó V08. H26 y H31 conservaron sus cierres
en E2 y E1. En las dos series principales se admitieron
nueve de 22 generaciones (40,91 %). Ambas conservaron
los testigos e inventarios fotográficos autorizados. Las
sesiones del mismo caso comparten la escena. El denominador
describe el desarrollo y deja pendiente la fiabilidad.
Resumen de las dos series principales (evidencia local).

### Extensión prospectiva H27

H27 completó la V08 en 1.016,63 s desde el envío admitido.
Admitió B, B y A en el primer intento de las tres rondas.
La incertidumbre de Q1 mantuvo las 1.671 posiciones. La
papelera citada en Q2 incorporó cinco candidatos al Top-10
y 23 a la reserva. En Q3, el contraste entre las fachadas
contemporáneas y las de ladrillo con remates permitió una
pregunta A. La descripción de ambos tipos de edificio cambió
la primera posición e incorporó nueve candidatos al Top-10
y 34 al Top-50.

E2 readmitió «trash can» como «papelera». Para E3, el comparador
conservó los dos grupos de edificios, sus materiales, los balcones
y la posición al fondo. La normalización desambiguó «brick red»
con el material explícito del testimonio y conservó el literal
nativo. Los terminales originales de Qwen quedaron ligados a sus
recibos de liberación. F5.3 volvió a quedar sin cobertura completa.
OSM conservó las 50 posiciones y VLM se abstuvo por falta de una
afirmación visual admisible.

La pared del servidor fue de 1.016,15 s. El procesamiento y la
coordinación ocuparon 775,43 s, la observación 23,67 s, las
revisiones 68,15 s y la recuperación 148,90 s. La pared disminuyó
342,90 s (25,23 %) frente a H37 en una comparación descriptiva
entre escenas. La extensión no cambia el denominador de ninguna
serie primaria. Contando ambos grupos y la extensión, hubo un
nivel A, 11 B y 13 C, con 12/25 admisiones y dos V08 completas.
Cotejo de H27 (evidencia local) ·
Mediciones comparables (evidencia local) ·
Resumen con la extensión (evidencia local).

La reproducción de las siete readmisiones de este bloque verificó
las mismas consultas y tokenizaciones, con un único encolado por
operación y cero lanzamientos nativos. Los tramos hasta encolar
oscilaron entre 0,04 y 1,19 s en copias CPU. Chromium cotejó el
resultado de H29 en 1.440 y 390 px, las cuatro recuperaciones,
el Top-10 final, el grupo espacial, SSE y MapLibre 2D y 3D.
Los contenedores temporales quedaron retirados.
Readmisiones reproducidas (evidencia local) ·
Chromium de la V08 H29 (evidencia local).

### Control de la apertura interrogativa en H31

Las dos salidas rechazadas de H31 llevaban «A mi derecha» antes
del signo de apertura. El tokenizador podía emitir el final de
la etiqueta y la primera letra en un solo token. La variante de
desarrollo limita ese inicio al signo español y admite espacios
y saltos de línea. Conserva la redacción a cargo de DQ-Pilot y
la revisión A/B/C. El control offline bloqueó las dos secuencias
archivadas y conservó cuatro interrogativas bien formadas.

Un despacho diagnóstico conservó mensajes y fotos en el mismo
orden y produjo una pregunta B en 107,38 s. Su pregunta acerca
de la cafetería pide un detalle nuevo del exterior. El
diagnóstico conservó el sello del checkpoint original y se
registra fuera de la serie.

El control nuevo desde E0 reprodujo los mensajes, el ranking
completo y las diez fotos de Q1. Admitió una pregunta B en el
primer intento tras 134,52 s de despacho. Los dos despachos
anteriores sumaron 204,34 s. La diferencia de 69,82 s corresponde
a Q1 y las ventanas de estabilidad fueron distintas.
Calificación de tokens (evidencia local) ·
Diagnóstico liberado (evidencia local) ·
Comparación prospectiva de Q1 (evidencia local).

H31 se registró desde E0 antes de despachar. La secuencia
H31, H33, H36 se documentó cuando H31 ya había admitido Q1 y
Q2 seguía en generación. Se fijaron H33 y H36 por diversidad de
escenas, disponibilidad de testigos separados y paneles cotejados.
Se mantuvieron la misma política v2 y el mismo código de apertura.
En H31 se admitieron B, B y A al primer intento. La consulta
publicó el Top-10 en 1.070,12 s desde el envío admitido. E1
cambió el primer candidato y añadió una entrada al Top-10. E2
incorporó dos entradas al Top-10 y quince al Top-50 después de
readmitir el terminal textual liberado. E3 conservó el orden de
las 1.671 posiciones tras una respuesta incierta. F5.3 y OSM
conservaron el orden por cobertura y el VLM empleó el fallback
exacto por ausencia de afirmaciones admitidas.
Registro de la secuencia (evidencia local) ·
Terminal y mediciones de H31 (evidencia local).

H33 completó el segundo recorrido de la secuencia. Q1 y Q3
entraron al primer intento. Q2 tuvo una C por pedir una
«propiedad» sin indicar qué observar y una B al preguntar
por el centro de la plaza. El terminal Qwen E1 conservó el
detalle de un edificio histórico grande de ladrillo rojizo.
La readmisión conservó ese detalle y retiró la ubicación
importada de la pregunta. E1 cambió el primer candidato y
aportó siete entradas al Top-10 y 25 al Top-50. Las dos
respuestas siguientes comunicaron incertidumbre y conservaron
las 1.671 posiciones en los mismos órdenes.

El Top-10 se observó por SSE a los 1.167,59 s del envío admitido.
F5.3 dejó una cláusula fuera de cobertura y OSM conservó la
reserva. El VLM procesó cuatro fotos, con un soporte y siete
veredictos no verificables. El ajuste de +0,05 desplazó un
candidato del puesto 10 al 5 y modificó seis posiciones del
Top-10. El primer puesto y los diez miembros se conservaron.
Recorrido, refinamiento y tiempos de H33 (evidencia local) ·
Cotejo de pesos y reserva (evidencia local).

H36 agotó Q1. La primera generación presupuso un carril y
barreras entre este y la acera. La recuperación detectó que
la segunda repitió la pregunta literalmente. Ambas son C con
recibos de liberación. La sesión nueva conservó el Top-10
técnico de E0 y el checkpoint histórico de H36 se mantuvo en
E2. La secuencia de apertura quedó en dos recorridos
completos consecutivos de tres, con una A, cinco B y tres C.
Conserva las tres rondas en los dos recorridos completos y
mantiene la fiabilidad funcional en validación.
Cierre de H36 (evidencia local) ·
Serie de apertura (evidencia local).

### Contraste en la misma escena de la V08 histórica H37

Se mantuvieron el literal de E0, los dispositivos y las
1.671 posiciones con sus puntuaciones. En E0 y E1 hubo nueve
fotos por panel, con ocho huellas compartidas por ronda y una
foto distinta. La política flexible admitió Q1 como B y el
testigo comunicó incertidumbre. Las dos Q2 quedaron en C por
referencias internas o ambiguas. La consulta preservó el
Top-10 técnico de E1. La comparación de latencias completas
queda sin valor en este contraste de la misma escena.
Registro previo de H37 (evidencia local) ·
Cotejo de entradas y cierre (evidencia local).

### Controles dirigidos tras el cierre de H36

Se ejecutaron dos diagnósticos de una generación cada uno, con
el panel, la entrada nativa y la tokenización de 3.446 posiciones
del segundo intento de Q1. El primer control trasladó el literal
rechazado al filtro de repeticiones del decodificador. El
tokenizador descartó la copia exacta y la inferencia añadió
«estrecha» a la misma pregunta. La revisión mantuvo C por
redundancia y por la presuposición de las barreras. El despacho
tardó 106,26 s, de los que 12,05 s fueron generación.

El segundo control exigió una apertura de presencia tras el rechazo
por presuposición. El tokenizador bloqueó las dos formulaciones
anteriores y conservó tres preguntas de control. La inferencia
preguntó si había un elemento separador. Conservó un carril y
una acera como referentes ya confirmados, y la revisión mantuvo
C. El despacho tardó 107,39 s, de los que 12,79 s fueron
generación. Los dos workers liberaron los recursos y preservaron
el checkpoint de origen. Los diagnósticos quedan fuera de las
tasas de la serie.
Control de copia exacta (evidencia local) ·
Control de presencia (evidencia local).

Las series y controles prospectivos sumaron 37 generaciones en
11 sesiones, con 2 A, 17 B, 18 C y 19 admisiones (51,35 %).
Quince admisiones fueron al primer intento y cuatro al segundo.
Hubo seis repeticiones y diez respuestas inciertas. Cuatro
consultas completaron E0–E3 y el Top-10 final. El máximo de la
serie de apertura fue de dos trayectorias consecutivas.
Consolidado por política y alcance (evidencia local).

En las dos ejecuciones privadas del factorial se admitieron 2/6
generaciones, ambas B al primer intento, y se clasificaron cuatro C.
H28 y H29 cerraron en E1. Cada adaptador registró una sola respuesta
del testigo. El H29 factorial reprodujo los rankings E0 y E1 de la
V08 interactiva y compartió 10/10 y 8/9 fotos de sus paneles. Su segundo
intento de Q2 introdujo dos peticiones sobre un edificio impreciso.
Las dos modalidades sumaron 43 generaciones de trayectoria, con 2 A,
19 B y 22 C. Se admitieron 21/43 (48,84 %), 17 al primer intento y
cuatro al segundo. Los tres diagnósticos aislados obtuvieron una B
y dos C, con denominador independiente.
Factorial de H28 (evidencia local) ·
Comparación de H29 hasta E1 (evidencia local).

## 2026-12-08 — Contraste físico explícito en dos Q2 de diseño

Se compararon los dos terminales de la madrugada con una generación
nueva sobre cada E1 de diseño. Se conservaron las diez imágenes por
huella, orden y grid, el historial literal, la descripción, los
parámetros de decodificación y el perfil GB10 BF16. Se añadió una
anotación por caso con el referente del relato, la propiedad pendiente,
dos estados observados en fotos candidatas y el límite de visibilidad
para el testigo. Los estados se anotaron antes de ejecutar. DQ-Pilot
redactó las dos preguntas. Se reservó una generación por caso y el
avance exigía un contraste conservado en la pregunta pública.
Protocolo H27 (evidencia local) ·
Protocolo H33 (evidencia local).

| Caso | Pregunta literal | Revisión física | Generación | Despacho |
|---|---|---|---:|---:|
| H27 E1 | ¿Hay algún tipo de límite fijo junto a la acera en la calle de varios carriles? | Pregunta por presencia. Tanto el cierre metálico sobre zócalo como el muro de fábrica permiten un sí. El lado de la acera sigue abierto. | 12,64 s | 107,10 s |
| H33 E1 | ¿El borde de la plaza está marcado por una estructura fija como una balaustrada? | Ancla el borde a la plaza. «Estructura fija» puede incluir la balaustrada y las fachadas. La existencia podría confirmarse en las dos vistas. | 12,56 s | 107,31 s |

Las dos generaciones cerraron el bloque público con una sola
interrogativa. La admisión física en Q2 fue 0/2. Q1 y Q3 tuvieron
cero generaciones nuevas y Q2 tuvo cero segundos intentos. Se
verificaron la liberación de los terminales, la retirada de los
cgroups, la proyección posterior y las huellas de los dos E1 de origen.
El ámbito se agotó sin testigos, nuevas trayectorias V08 ni apertura de
la serie H26, H29 y H31. El defecto común fue convertir una propiedad
con estados distintos en una pregunta por la existencia de su categoría.
Recibos, criterios y medición (evidencia local).

La sobrecarga fue de 94,46 s para H27 y 94,75 s para H33. Incluyó
50,50 y 50,74 s de espera de estabilidad y 4,11 s de preflight nativo
por despacho. Frente a los diagnósticos de madrugada, la pared varió
−0,31 s (−0,28 %) y −1,02 s (−0,94 %). La entrada cambiaba de tamaño
en ambos casos, por lo que esas diferencias describen el contraste y
carecen de una atribución a una mejora del runtime. El arreglo de
seguimiento del monitor permitió consumir la proyección de H27 en
el mismo controlador que verificó el despacho y la liberación.
[Monitor](../backend/atlas_api/dialogue_passive_window.py) ·
[Prueba de seguimiento](../fases/04_integracion_ia/Backend/tests/test_dialogue_passive_window.py).

### Recuperación de terminales Qwen y recibos del observador

La reproducción CPU recuperó cuatro terminales reales de Qwen en
H29 E1, H33 E1 y H36 E1/E2. Cada copia conserva la identidad de la
operación, el rechazo anterior y la liberación. Las consultas y la
tokenización coincidieron con las de los checkpoints readmitidos
manualmente. La prueba capturó la continuación antes del worker
CT2L y contabilizó cero lanzamientos nativos. La regresión incluye
el rechazo por liberación incompleta y por cobertura insuficiente.
Reproducción (evidencia local) ·
[Regresión](../fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_contextual_trajectory.py).

En un factorial de prueba se interrumpió la sesión tras persistir
el recibo del observador y se retiró la publicación de la pregunta.
La reanudación reutilizó el terminal de pregunta y el recibo. Se
registró una sola consulta al observador de prueba y una pausa
al llegar a una pregunta posterior todavía sin permiso. El
control corresponde al adaptador local del despacho protegido.
[Contrato y reproducción](FACTORIAL_SIMULATED_OBSERVER.md).

## 2026-12-08 — Dos contrastes acotados de DialogueVPR

Se retokenizaron 33 salidas archivadas con el tokenizer de DQ-Pilot.
Treinta cerraron el bloque público. Las tres incompletas contenían
1, 46 y 55 tokens retokenizados de pregunta. Sus generaciones
terminaron en 497, 92 y 110 tokens con un límite de 1.024. En H27
el salto de línea carecía de transición en la apertura ensayada.
En H33, el decodificador cerraba al superar 200 bytes sin la
propiedad solicitada. El formato y la longitud explican esos
cierres concretos. Los intentos completos de Q2 en H27 repitieron
el tema previo con 15 y 19 tokens retokenizados de pregunta.
Cotejo por bloque (evidencia local) ·
Auditoría del salto de línea (evidencia local) ·
Cotejo del límite de 200 bytes (evidencia local).

Se ejecutó una comparación por caso sobre la entrada archivada de
Q2. En ambos controles se conservaron las diez fotografías por huella y
orden, el ranking y el historial íntegro para admisión, los parámetros
y los límites de recursos. H27 cambió solo la representación del
historial que recibe el generador. La consulta cerrada con respuesta
íntegramente incierta conservó la respuesta literal y omitió su
etiqueta temática. H33 mantuvo idéntica la entrada del modelo. El
decodificador acotó el primer sintagma interrogativo al vocabulario
de la propiedad seleccionada automáticamente y DQ-Pilot redactó la
pregunta. Ambas salidas superaron la validación técnica.
Protocolo H27 (evidencia local) ·
Protocolo H33 (evidencia local).

| Entrada de diseño | Resultado de la revisión física | Generación | Despacho | Espera de preflight |
|---|---|---:|---:|---:|
| H27 E1 | Pasó del separador al arbolado. El panel no permite distinguir con firmeza densidad de follaje y encuadre. | 11,99 s | 107,41 s | 50,91 s |
| H33 E1 | Preguntó por la continuidad de un borde y cerró a tiempo. El literal deja indeterminado el borde y carece de anclaje explícito a la plaza. | 13,90 s | 108,33 s | 50,79 s |

Hubo 0/2 admisiones en el primer intento diagnóstico de Q2, cero
segundas generaciones y cero trayectorias V08 nuevas. Los dos
checkpoints y sus terminales históricos se conservaron. Se verificaron
dos liberaciones nativas. En H27 el controlador falló al registrar
el seguimiento después de la liberación. Se recuperó la decisión
persistida sin repetir la inferencia. El contraste H33 utilizó el
observador continuo completo y registró el cierre del controlador.
Las dos propuestas quedan archivadas sin incorporarse al perfil
común. H26, H29 y H31 conservan su condición de validación.
Resultados, revisión y tiempos (evidencia local).

## 2026-12-07 — V04 privada desde E0 con el puerto visual Top-50

H33 cerró en 182,73 s con Qwen BF16, CT2L CPU y los verificadores
habilitados. El puerto VLM revisó 50 candidatos y utilizó una foto
pública de caché sin descargas. La calidad fue admisible y la
inferencia real devolvió dos veredictos indeterminados. El Top-50
y el Top-10 conservaron su orden exacto. Chromium reprodujo el
Top-10 final y la reanudación SSE a 1.440 y 390 píxeles, con MapLibre
2D y 3D. V04 acredita el refinamiento integrado desde E0. La serie
V08 y la evaluación protegida conservan sus propios requisitos.
Resultado y liberación (evidencia local) ·
Chromium (evidencia local).

## 2026-12-07 — Disposición oficial, cobertura compuesta y control visual

Se conservó el panel Top-10 del MVP y se proyectaron las solicitudes
de desarrollo en el orden de mensajes del evaluador oficial. El caso
de diseño H27 generó dos salidas en Q1 y agotó sus dos oportunidades.
La primera remitía a una vista e incluía una segunda interrogativa.
La segunda emitió EOS al empezar la pregunta. La reproducción con el
tokenizer confirmó que la apertura restringida del reintento no tenía
transición para el salto de línea. La hipótesis de que bastaba el
cambio de disposición queda descartada en ese caso.
Diseño y presupuesto (evidencia local) ·
Veto reproducido (evidencia local) ·
Cierre H27 desde E0 (evidencia local).

La apertura neutral admitió la primera pregunta de H27 y el
testigo aislado respondió con incertidumbre. Qwen y CT2L crearon E1.
Q2 agotó sus dos oportunidades al repetir el tema del separador pese
a dos focos distintos en la entrada. El registro conserva dos reservas
Top-50 de una galería de 1.671 candidatos. La pared parcial fue de
595,22 s, incluidos 119,21 s de espera de estabilidad de DQ-Pilot,
82,46 s de revisión y 7,49 s de observación. Las tres inferencias del
perfil neutral produjeron salida y sus cgroups se retiraron.
Cierre y recursos (evidencia local) ·
Medición por intento (evidencia local).

La variante con historial estructurado preservó Q1 y agotó Q2.
El segundo intento volvió a producir exactamente la pregunta sobre
el tipo de separador. Una de diez fotos cambió dentro del mismo
candidato en la adquisición de ambos arranques. La proyección se
contrastó también con solicitudes idénticas guardadas. Se conservó
el registro literal y el criterio de admisión en toda la prueba.
Historial proyectado (evidencia local) ·
Comparación de fotos (evidencia local) ·
Cierre H27 E1 (evidencia local).

Tres checkpoints E1/E2 con cláusulas visuales e incertidumbre
pasaron el control de cobertura de F5.3 en CPU y conservaron su
Top-50. El control compuesto reprodujo dos ajustes OSM de 0,1
sobre la reserva real. Qwen3-VL-8B BF16 emitió cinco veredictos
esperados en tres fotos distintas con tres codificaciones visuales
y cinco reutilizaciones. Las afirmaciones de control se usaron
exclusivamente para contrastar la inferencia.
Cotejo F5.3 y OSM (evidencia local) ·
Cotejo visual (evidencia local).

Un control adicional sobre la misma reserva real aplicó dos
restricciones independientes de contención, plaza y parque, junto
a una descripción visual del reloj. La política normalizó los dos
pesos y aplicó 0,05 en los dos candidatos con un soporte. Cambiaron
nueve posiciones. El Top-10 conservó sus miembros. La geometría
ejecutó en EPSG:25830 con las reglas regionales vigentes.
Cotejo de restricciones múltiples (evidencia local).

Sobre un E1 real archivado, el adaptador visual recuperó tres vistas
autorizadas en caché en posiciones 11, 15 y 29. Reutilizó seis
veredictos ligados a esas fotos y a las afirmaciones exactas. El
ranking quedó idéntico tras las seis abstenciones, con cero descargas
y cero inferencias nuevas en esa reproducción. Un control distinto
aplicó un ajuste de 0,1 ligado a un borde visible y cambió tres
posiciones del Top-50. El gate rechazó un derivado desenfocado y
rebajó un soporte sobre un referente ambiguo a indeterminado.
Reproducción Top-50 (evidencia local) ·
Control de puntuación (evidencia local) ·
Control de calidad (evidencia local).

## 2026-12-07 — Contraste independiente de verificación y preguntas

Se cotejaron 13 solicitudes reales de H37, H27, H36 y H33. El adaptador
zero-shot de cuatro vistas numera cada imagen y termina con el historial
literal. El perfil Flexible conserva el formato `think` y `question`,
ordena entre nueve y diez imágenes y agrega la conversación verificada.
La descripción en inglés está ligada al despacho. El bloque final de
fallos canónicos presenta al modelo el historial español. Las solicitudes
comparten revisión de DQ-Pilot, BF16, generación greedy, un haz, límite
de 1.024 tokens y penalización de repetición de 1,05. H37 proporcionaba
un referente y una propiedad concretos en cada ronda. Ese diseño
motiva el menú derivado automáticamente del literal y las respuestas
previas, con las imágenes y su transformación RGB intactas.
Cotejo de solicitudes (evidencia local).

H26 produjo dos veces una referencia a «esta imagen». El vocabulario
anterior vetaba «la imagen» y «la foto». El control con el tokenizer
original demuestra que el sucesor puede bloquear las variantes medidas
dentro del bloque público y conservar el mismo razonamiento interno.
H29 generó una pregunta con dos propiedades y otra con una referencia
ordinal al panel. H31 mostró una aclaración con una referencia ambigua.
La copia del adaptador privado solo recuperaba el fallo
`clarification_unlinked`. La función canónica recuperó la principal
literal del terminal H31 y la dejó pendiente de revisión física. El
control con huella de solicitud divergente se abstuvo. La siguiente
sesión usa esa misma revalidación canónica.
Cierre H26 (evidencia local) ·
Controles del tokenizer (evidencia local) ·
Proyección literal H31 (evidencia local).

Cuatro escenas nuevas desde E0 agotaron Q1, con cero preguntas
admitidas de ocho. H28 repitió la superficie ya conocida y añadió
una opción que presuponía varios carriles. Su segundo intento volvió
a referirse a vistas internas. La continuación H36 desde E2 respetó
las dos respuestas y sus rankings. Tras restringir el modelo a una
propiedad, los dos nuevos intentos preguntaron por la separación
entre carriles sin que el testigo hubiera confirmado que los hubiera.

El sucesor reservado para H33 ensaya una apertura de presencia solo
en el segundo intento semántico. El tokenizer original preserva la
primera inferencia y el razonamiento en seis controles. DQ-Pilot
elige el referente y escribe el resto del literal. En H33, la primera
pregunta de Q1 se admitió como principal literal tras descartar la
consulta adicional sobre la torre. La comparación del pavimento
tenía fundamento en las fotos, y el testigo aislado confirmó por su
propia evidencia «Losas de piedra clara».
Cierre H28 (evidencia local) ·
Continuación H36 (evidencia local) ·
Control de la apertura neutra (evidencia local) ·
Revisión Q1 de H33 (evidencia local).

El terminal E1 tradujo la respuesta breve como una superficie de la
plaza con losas de piedra clara. El comparador la rechazó por falta de
cobertura, pese a aceptar la estructura y EOS. La ampliación coteja
el referente observado en E0 y la pregunta literal de material. Se
conserva la salida inglesa exacta y el fragmento original. Un cambio
de tono o referente, una pregunta diferente y dos plazas candidatas
mantienen el rechazo. El puerto HTTP devolvió 202 sobre el terminal
ya liberado, con cero inferencias de Qwen adicionales para E1.
Readmisión y huellas (evidencia local).

H33 recalculó E1 y mantuvo 1.671 candidatos, reserva de 50 y diez
vistas. El primer intento Q2 dejó indeterminado el edificio. El
segundo empezó con una consulta neutra de presencia. «Estructura
clásica» siguió sin acotar un rasgo físico que el testigo pudiera
identificar. Ambos razonamientos compusieron una sola escena y la
sesión se cerró en E1 al alcanzar el límite previsto. Se ensaya en
H29 una separación de las vistas por lugar, basada en la plantilla
original de DQ-Pilot. Siete reconstrucciones de entradas reales
conservan el orden y las identidades de las imágenes y el literal de
la tarea. El único cambio de representación es el texto que precede
a las fotos de cada lugar, reservado al generador.
Cierre H33 (evidencia local) ·
Protocolo de separación (evidencia local) ·
Cotejo de entradas (evidencia local).

En H29 con el panel separado, Q1 solicitó en el primer intento
el material de una plaza ya observada. La revisión física la
admitió. El testigo conservó la incertidumbre porque su evidencia
sólo describe el entorno del arco. Qwen mantuvo la modalidad, con
una forma inglesa que el comparador aún rechazaba. La proyección
lee la pregunta exacta, conserva la respuesta y readmite el turno
como vacío. La API devolvió HTTP 202 sin repetir Qwen y dio paso
a CrossText2Loc. El control de aposición posesiva rechaza otro
referente, otra pregunta y una afirmación adicional.
Readmisión de H29 y terminal original (evidencia local).

H29 conservó la misma consulta, las 1.671 filas y la reserva de 50
tras el turno incierto y la nueva inferencia CT2L. Q2 repitió el
pavimento de Q1 junto con una pregunta sobre la forma del arco. Su
reintento buscó un «objeto de piedra» sin referente definido. La
separación de vistas y la apertura neutra quedan como candidatos de
desarrollo. La revisión de Q1 es favorable en dos de seis arranques
E0 y la serie común permanece en cero. Ningún nuevo recorrido
alcanzó el cierre de tres rondas.
Cierre H29 (evidencia local) ·
Mediciones (evidencia local).

### Geometría y extracción

Se reconstruyeron 16 polígonos de plazas del XML de H33-A00, en
EPSG:25830, y las 50 celdas guardadas. Se verificaron 12 soportes de
contención, 38 casos sin referencia suficiente y las distancias al
centro publicadas. El cómputo independiente de las 50 puntuaciones
reprodujo 45 cambios de posición, una entrada al Top-10 y el orden
exacto cuando faltaban afirmaciones. En una celda separada 403,18 m
de una plaza identificada hubo contradicción de la contención y del
intervalo estrecho, y soporte en un intervalo suficiente. Una
referencia ausente o incierta quedó indeterminada. Las restricciones
compatibles produjeron un testigo común. Dentro y fuera de la misma
plaza solo conservaron el borde, sin testigo que acreditara compatibilidad.
El positivo procede de la galería histórica de 253 celdas y de una
anotación preexistente. Se conserva el tamaño de 1.671 de la aplicación.
Contraste de geometrías y puntuación (evidencia local).

F5.3 condicionado identifica la ubicación explícita en una plaza o
parque a partir de un literal de primera persona. La presencia vista
desde fuera, las vías, la negación y las cláusulas sin cobertura
mantienen sus restricciones. En el control de dos observaciones, la
extracción entregó contención y proximidad indeterminadas. H33-A00 y
H37 E3 siguieron con bloqueo de cobertura, con seis y cinco cláusulas
sin alternativa respectivamente. Dos terminales CUDA del selector
sobre controles sintéticos acreditaron selección para un antecedente
único y abstención cuando había dos. Siguen pendientes la cobertura
de descripciones compuestas y la calificación en los servicios instalados.
Controles de F5.3 (evidencia local).

El primer control de extracción y geometría sobre el catálogo común
reveló un `KeyError` al llegar a OSM. El verificador buscaba `region`
en filas CT2L que el contrato guarda con identificador, rango,
puntuación y coordenadas. El perfil coteja los identificadores por
región entre el GeoJSON sellado y los manifiestos F1. El verificador
usa ese vínculo para las reservas nuevas y las ya persistidas.

La prueba sucesora mantuvo las 1.671 filas de la entrada archivada
y verificó 50 celdas, 46 de Centro y cuatro de Retiro. Con «Me
encuentro en una plaza», F5.3 determinista entregó una contención.
Las dos geometrías de soporte se comprobaron por intersección
independiente en EPSG:25830. OSM ajustó en 0,1 ambas puntuaciones,
reordenó 14 posiciones e incorporó un candidato al Top-10. Las
otras 48 celdas quedaron indeterminadas. Con «Veo una plaza», se
conservó exactamente la reserva de entrada. Al entregar el primer
resultado al puerto visual, la misma presencia se suprimió como
evidencia ya puntuada y se conservó exactamente el nuevo orden OSM.
Este control usó literales de prueba y una reserva real de desarrollo.
Cotejo F5.3 y OSM (evidencia local) ·
Cotejo OSM y VLM sin doble cómputo (evidencia local).

### Proyección visual

El lote H33 V04 conserva cuatro JPEG públicos con coincidencia de
huella, posición de cámara dentro de la celda, calidad y solapamiento
admitidos. Siete de ocho veredictos fueron indeterminados. La vista
positiva muestra el remate de una torre sobre las cubiertas y permite
sostener su presencia. El reloj sigue sin comprobarse. El ajuste
reproducido de 0,05 conservó las 50 posiciones y todo el Top-10. El
control sin fotografías y el control con veredictos neutros conservaron
exactamente el orden OSM. El veredicto compuesto requiere una revisión
del vínculo entre evidencia, referente y foto, también para contradicciones.

Un lote privado con la misma fotografía pública y tres hipótesis
predeclaradas produjo tres coincidencias en GB10 BF16. Confirmó el
pictograma blanco de bicicleta, contradijo que fuera azul y se
abstuvo sobre un reloj fuera del encuadre. El gate admitió la foto,
la fase interna duró 14,64 s y la carga 11,25 s. Se verificaron una
codificación visual, tres reutilizaciones, reset CUDA con código 0 y
cgroup retirado. El lote era un control de veredictos de una vista.
Su resultado queda separado del ajuste y el ranking de H33 V04 y de
la recepción protegida. El primer montaje falló por una importación
antes de iniciar el modelo. El alcance sucesor ligó las dependencias
por huella y cotejó en CPU las importaciones del punto de entrada.
Hipótesis (evidencia local) ·
Cotejo del control real (evidencia local) ·
Procedencia del montaje local (evidencia local).

El comparador bilingüe trataba «No puedo confirmarlo» como texto sin
analizar y cancelaba la proyección visual del historial completo. Si
el recibo contextual verifica la misma respuesta literal y las unidades
admitidas de ese turno están vacías, la proyección conserva los hechos
previos. H33 E1 recupera las dos afirmaciones de E0 con identidad
exacta. Se mantuvo la abstención en el control de negación y recibo
ausente. El contraste usa el lote liberado de V04 y cero lanzamientos
adicionales para H33.
Cotejo fotográfico y visual (evidencia local).

## 2026-12-07 — Serie común y readmisión operativa

Se verificaron los doce archivos de cronología y los doce recibos
de liberación de H37. Los rankings E0–E3 conservan 1.671 candidatos
cada uno y el Top-10 final conserva su huella. La referencia de
pared de la V08 completa es 1.359,05 s.
Custodia de H37 (evidencia local).

H27 inició una V08 con el contexto canónico de DQ-Pilot, el mismo
perfil de cálculo y un panel E0 de diez fotos públicas. Qwen y CT2L
liberaron sus terminales. Las dos preguntas de Q1 se descartaron
por presuposiciones sobre la barrera de un carril y la entrada a
un túnel. A los 352,41 s se conservó el Top-10 técnico de E0.
La espera de estabilidad de DQ sumó 65,07 s entre los dos intentos.
Los cuatro cgroups de los modelos se retiraron. El cierre cuenta
como trayectoria parcial.
Recibo H27 (evidencia local).

H36 verificó Q1 con el observador local aislado y conservó su
literal de incertidumbre. Tras cotejar una equivalencia acotada,
el endpoint de reanudación readmitió E1 con HTTP 202. La admisión
usa el terminal GB10 original y el mismo recibo de liberación.
El historial conserva el rechazo inicial y la salida sin modificar.
Respuesta del observador (evidencia local) ·
Cotejo y respuesta HTTP (evidencia local).

En Q2, el primer preflight esperó 63,07 s y cerró antes del claim.
La recuperación pasó el preflight con 31 muestras y consumió una
sola generación con el mismo identificador de operación. Tras la
segunda respuesta, Qwen reprodujo el marco de la pregunta junto
con la observación de edificios de varias plantas y fachadas claras.
Se admitió la observación al retirar el marco repetido y cotejar el
tono de las fachadas. La recuperación de E2 conservó el terminal
liberado original y la API devolvió HTTP 202.
Preflight y recuperación (evidencia local) ·
Readmisión de E2 (evidencia local).

H33 conservó el literal de incertidumbre de Q1. La readmisión de
E1 reconoció una forma incompleta de expresar esa incertidumbre
en inglés. Se mantuvo la consulta de E0 y coincidieron las 1.671
filas tras actualizar CT2L. Q2 agotó sus dos generaciones tras
una salida inválida y una pregunta que daba por existente una
fuente. La V08 cerró en E1 en 867,01 s. El segundo panel reutilizó
los diez JPEG y pasó de 20,53 a 0,17 s de adquisición. La criba
offline de E1 se abstuvo. La V04 histórica conserva el lote real
liberado, una puntuación visual positiva y el mismo orden de Top-10.
Cierre H33 (evidencia local) ·
Readmisión E1 (evidencia local) ·
Cotejo de adquisición y V04 (evidencia local) ·
Criba visual (evidencia local).

Una sonda del ejecutor factorial interrumpió con SIGTERM un proceso
sintético tras persistir el inicio de su segunda fila. El siguiente
proceso preservó por huella la primera fila, registró la segunda
como `Interrupted` con cero ejecuciones nuevas y pudo continuar
con la tercera. La sonda no tuvo despachos de modelos ni del
observador. Las estimaciones de desarrollo siguen en 56,15 h, 20,44 h
y 14,95 h. La campaña oficial conserva cero filas iniciadas.
Recibo de interrupción (evidencia local).

## Cotejo offline de las readmisiones H37

Se reaplicó la admisión vigente a los tres terminales textuales
liberados de E1–E3. Se usaron las entradas selladas y las salidas
nativas archivadas, con snapshots previos al rechazo reconstruidos
en un directorio temporal. La lógica de reanudación reprodujo
literalmente las consultas y los identificadores de tokens de CT2L.
El ensayo interceptó el paso de encolado. Hubo cero lanzamientos de
modelo. El expediente original conserva sus cuatro rankings y Top-10.

Los 349,13 s de readmisión y los 140,49 s de espera de estabilidad
son intervalos observados en la trayectoria original. En cada despacho
DQ-Pilot se utilizó el preflight nativo con muestras compartidas.
El ahorro de pared de la nueva reanudación se medirá en una consulta
independiente desde E0. Recibo offline (evidencia local) ·
Desglose nativo DQ-Pilot (evidencia local).

## 2026-12-06 — V08 H37 completa desde E0

La sesión privada `ID_LOCAL` partió
de E0 con Qwen GB10 BF16, CT2L CPU FP32 de cuatro hilos y DQ-Pilot
GB10 BF16. Los tres paneles aportaron nueve vistas válidas. Las
preguntas se admitieron con 2, 1 y 1 intentos. El testigo aislado
respondió con observaciones verificadas y explicitó dos incertidumbres.
La readmisión de E1 reconoció una respuesta sin observación nueva.
E2 conservó el lado y los rasgos de una fachada junto con la
incertidumbre sobre la opuesta. E3 conservó el tamaño y el
emplazamiento del mural. Los tres terminales se reutilizaron.

| Estado de la API | Tiempo acumulado |
|---|---:|
| Qwen textual | 273,97 s |
| CrossText2Loc | 101,75 s |
| Adquisición y preparación de paneles | 38,83 s |
| Preguntas y coordinación nativa | 430,38 s |
| Revisión de preguntas | 132,71 s |
| Espera de la respuesta aislada | 26,14 s |
| Pausas de readmisión | 349,13 s |
| Cola, OSM y VLM | 6,15 s |
| **E0 a Top-10 final** | **1.359,05 s** |

F5.3 se abstuvo por cobertura y VLM por falta de afirmación admisible.
El fallback conservó el orden de los 50 candidatos y la salida de
diez. Se concilió la liberación de cuatro Qwen, cuatro CT2L y cuatro
DQ-Pilot, incluido el primer intento de Q1 rechazado en revisión.
El tiempo mide la trayectoria completa con ambos fallbacks. La
latencia de la serie con refinamiento positivo sigue pendiente.
Terminal, cronología y liberaciones (evidencia local) ·
Regresión semántica (evidencia local).

## 2026-12-06 — V08 H26 desde E0 con Q1 admitida

La sesión privada `ID_LOCAL` usó el
perfil común. Un fallo de compatibilidad de la preparación histórica
de DQ-Pilot quedó registrado antes de consumir una inferencia. Se
recuperó la misma operación y el panel de 10 vistas. Q1 se admitió en
la primera generación. El observador local aislado respondió con
testimonio verificado y cero llamadas de red.

La readmisión de E1 distinguió una intersección visible del lugar del
testigo. Suprimió el emplazamiento añadido por Qwen, mantuvo la
anchura y reutilizó el terminal liberado. CrossText2Loc produjo los
1.671 resultados de E1 y el panel quedó en 8/10 con mínimo 9. Dos
consultas locales completas aportaron 52 y cero filas respectivamente
para las posiciones sin imagen compatible. El terminal
`INCOMPLETE_PANEL` conservó el Top-10 de E1. La serie común quedó en
0/3 y la aceptación protegida en 0/8.

La pared hasta el cierre fue 730,16 s. Incluyó 385,45 s entre paradas
y reanudaciones, 52,23 s de revisión, 14,36 s hasta la respuesta local,
71,49 s en las transiciones de pregunta, 115,04 s en Qwen, 50,80 s en
CT2L y 39,06 s en paneles. Se retiraron cinco unidades nativas propias
y tres controladores de desarrollo. Recibo y desglose (evidencia local) ·
Regresión semántica (evidencia local).

## 2026-12-06 — V08 desde E0 con el contexto histórico de H28

La consulta nueva usó Qwen textual GB10 BF16, CT2L CPU FP32 de
cuatro hilos, el panel de 10 candidatos con nueve imágenes y
DQ-Pilot secuencial GB10. El primer Q1 presuponía un tipo de paso
de peatones que el panel no permitía discriminar. El reintento
conservó esa presuposición y cambió el singular al plural. Los
dos recibos nativos Q1 certifican generación y liberación. La
revisión de utilidad rechazó ambos literales antes del diálogo.
El comparador posterior identifica esa flexión como redundancia
sin alterar el literal ni equiparar una pregunta de tipo con
otra de presencia, cantidad o localización.

El cierre técnico conservó el Top-10 exacto de E0 en 396,24 s.
La pared incluyó 58,10 s de texto, 25,37 s de recuperación,
27,92 s de panel, 168,29 s de generación y coordinación de Q1,
116,36 s de espera de revisión y 0,20 s en cola. Chromium
recuperó la revisión 11 por SSE desde la API privada. Se
cotejaron cuatro terminales y sus liberaciones. La duración
corresponde a cero rondas completas, con OSM y VLM pendientes.
Cotejo y pared (evidencia local) ·
Chromium privado (evidencia local).

## 2026-12-06 — Refinamiento visual liberado desde H26 E3

La fase detallada de la primera vista corrigió el diagnóstico del
veto anterior. Las cuatro verificaciones de pesos y el mapeo de
750 tensores se completaron. El monitor detuvo la primera generación
del gate, iniciada con 734 tokens.

Un lote con MLP de 128 posiciones conservó vistas y afirmaciones y
terminó ambas generaciones visuales. La pérdida de atribución CUDA en
la salida produjo un terminal vetado. El sucesor aplicó un reset al
contexto propio tras cerrar las vistas. Terminó con cuatro veredictos
admitidos, cero contextos, cgroup retirado y preservación del Top-10
de entrada. El tramo desde el E3 histórico duró 108,83 s. El contraste
acredita el cierre local del lote. La medición completa desde E0 y
la calificación del puerto instalado son comprobaciones pendientes.
Trazas y liberaciones (evidencia local) ·
[Configuración reproducible](../fases/04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion-cierre-explícito-del-lote-vlm-de-h26).

## 2026-12-06 — Formato multimodal compacto y continuación desde H36 E2

Se compararon nueve solicitudes archivadas de H36 con el código de
DialogueVPR `61f101cd7078d97e592dc3730310c4187929ba12` y el procesador
del checkpoint DQ-Pilot `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`.
La variante compacta redujo de 250 a 468 tokens por solicitud
(mediana 339). Se conservaron las imágenes, su orden, los tensores de
geometría visual y la plantilla del checkpoint. El cotejo de tokens se
ejecutó en CPU.

La rama de desarrollo `ID_LOCAL` reutilizó
un E2 liberado con dos rondas y ocho workers acreditados. El primer Q3
GB10 produjo una pregunta que la revisión rechazó por pedir un contraste
vago entre calles. El segundo terminó en `STOPPED_MEMORY` por PSI con
reclaim directo global. Los dos cgroups se retiraron y StageLease quedó
libre tras conciliar el segundo intento. El cierre técnico tardó
205,225 s de pared, con cero preguntas Q3 admitidas, cero respuestas
nuevas y sin Top-10 final. El presupuesto de dos generaciones quedó
consumido. La serie del perfil común sigue en 0/3.
[Comparación, código y resultado](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-23-contraste-de-la-adaptación-multimodal-del-6-de-diciembre) ·
[Medición por etapa](../fases/04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion).

## 2026-12-06 — Continuación visual acotada de H26 desde E3

El registro del 4 de diciembre conservaba E3, los tres turnos y
un resultado OSM de fallback. Se comprobó el reparto efectivo
de dispositivos mediante sus recibos y la identidad de las fotos
en el archivo. El sucesor reutilizó todo el prefijo y sometió dos
asociaciones geométricas a un único despacho ordinario supervisado,
con StageLease, DQ56 y MemoryGuard. El monitor detuvo el worker
por pulsos PSI repetidos tras `cuda_ready`. Se conservó el E3
original y se acreditó la liberación del único lote. El resultado
carece de veredictos visuales y de un nuevo Top-10 final.
[Perfil y medición](../fases/04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion-pared-del-sucesor-visual-desde-el-e3-de-h26) ·
Recibo final (evidencia local).

## 2026-12-06 — Integridad factorial y preparación de calibración

El reanudador verificó contra el origen el prefijo completo de workers
que combina diálogo, OSM y VLM. Las pruebas detectaron, antes de otro
despacho, la ausencia del prefijo, su truncado, un estado divergente y
la eliminación conjunta del origen OSM y su recepción. El cotejo en
memoria verificó el prefijo sobre 15 recibos archivados de H28, con
11 liberaciones de modelo, tres paneles y un terminal OSM CPU.
La composición V07 → V08 ya acreditada aporta 16 veredictos de
cuatro vistas. Se conservaron las 400 filas previstas y los escenarios
de 56,59 h, 20,55 h y 15,00 h. La campaña sigue en 0/400.
Regresión del ejecutor (evidencia local) ·
Cotejo de los recibos H28 (evidencia local).

La foto occidental de 2015 del Estanque Grande se ajustó con dos
ortofotos y dos modelos de sensor. El punto reservado produjo un error
de 3,51°–4,72° frente al límite de 1,50°. El contraste del monumento a
Enrique II acotó la distancia a 12,83–14,43 m bajo las escalas ensayadas.
Las vistas y medidas disponibles dejan varios bancos posibles. Las
láminas permiten devolver mediciones independientes de seis referencias
sin trasladar datos científicos al pipeline. La admisión sigue en 0/6 y
se conservan los 50 formularios sin asignar.
[Método y custodia](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md).

En la referencia del Palacio de Cristal, dos fotografías del mismo
jarrón conservan 51 correspondencias geométricas. Se marcaron las
bases y se cotejaron los rumbos EXIF. La intersección nominal cae
detrás de una cámara y las 729 combinaciones de sensibilidad conservan
esa incompatibilidad. Se requiere una referencia independiente para
georreferenciar el pedestal y estimar la incertidumbre de la toma.
Cálculo reproducible (evidencia local).

La medición de sombras de Plaza de España mantuvo la cúpula
como control reservado. La prueba descartó los tres emparejamientos
que permitían estimar la escala del fuste. El filtro propuesto de
exclusión relacionó ocho fotografías públicas con sus metadatos de
Commons y cotejó las huellas contra los paneles archivados de H26 y H36.
[Método y resultados de ambos cotejos](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#contraste-de-sombras-y-exclusión-fotográfica).

## 2026-12-06 — Reproducción del frontend desde la base de PR 1

Las imágenes ordinarias compilan `index.html`. La compilación de
desarrollo conserva sus tres entradas y la imagen de aplicación
mantiene la entrada específica. La regresión del contexto ordinario
identificó que el formulario intentaba desmontar MapLibre antes de
resolver su montaje asíncrono. La corrección conserva el manejador
resuelto y la galería seleccionada, y retira montajes que quedaron
fuera de la vista. Chromium reprodujo los diez candidatos de dos
galerías, con geometrías F1, escritorio, móvil, error y cancelación.
El proxy privado sirvió rangos HTTP idénticos desde las dos rutas del
PMTiles canónico y devolvió 404 para otros recursos de contexto.
Prueba ordinaria (evidencia local) ·
Sonda de Nginx (evidencia local).

La reproducción aislada de la V04 de H33 verificó seis transiciones SSE
en escritorio y móvil. La comprobación de zoom táctil en 3D mantuvo los
diez candidatos y pasó de 16,5 a 17,5. Es una reproducción de lectura a
partir del terminal liberado. La aceptación protegida sigue pendiente.
SSE (evidencia local) ·
MapLibre móvil (evidencia local).

## 2026-12-05 — Robustez del perfil común y recuperación sin regenerar

Se mantuvieron DQ-Pilot GB10 BF16, el panel adaptativo, una generación
por intento y el máximo de dos intentos por ronda. Se cotejaron las
cuatro salidas fallidas de H29 y H31. Las dos de H29 incumplieron la
forma interrogativa y las dos de H31 aludieron a una vista interna.
En H31 se verificó la misma huella de instrucción en los dos intentos.
La candidata v2 distingue la reformulación semántica y pide una
interrogativa completa sobre una propiedad física pendiente. Se retiene
la principal literal si pasa su propia validación y el defecto está en
una aclaración. Se conserva la revisión dirigida del contraste.

El ensayo aislado sobre H31 publicó una pregunta sintácticamente válida
con una aclaración que repetía el color. El ensayo H29 terminó por
MemoryGuard y liberó el cgroup. Estos ensayos reutilizaron E0 y no
cuentan como consultas completas ni como arranques de la serie.
Alcance H31 (evidencia local) ·
Alcance H29 (evidencia local).

En una V08 nueva H31, la salida textual E0 conservó el edificio y el
color de su fachada. La revisión de equivalencia permitió retomar el
terminal liberado con cero generaciones nuevas. CT2L CPU produjo E0 y
se admitió una pregunta sobre la clase de ventanas. El testigo textual
aislado carecía de un dato acreditado sobre su tipo. Su respuesta de
incertidumbre quedó literal en el diálogo. La admisión de E1 conserva
las unidades anteriores cuando el turno expresa que el observador
no puede confirmar el rasgo y la salida Qwen contiene solo esa
incertidumbre. La proyección genera cero unidades cartográficas para
ese turno.
Prueba de equivalencia y continuidad (evidencia local) ·
Recibo del testigo (evidencia local).

El mismo E1 pasó a CT2L CPU FP32 con cuatro hilos. Los dos Q2 nativos
preguntaron por el tipo de ventana, con plural, tras instrucciones de
recuperación distintas. Se rechazó el mismo contenido con el máximo de
dos intentos. El cierre `DIALOGUE_TECHNICAL_RECOVERY_EXHAUSTED` dejó una
ronda completada y diez candidatos técnicos de E1. Se conservó el
checkpoint `ID_LOCAL` y la serie sigue en 0/3.
La comparación de preguntas ahora equipara el singular y plural de
«tipo de ventana» sin alterar el literal que se conserva.

La pared del cierre técnico fue 1.206,259 s. Incluyó 8,610 s entre
pregunta y respuesta, 157,606 s de revisión dirigida y 524,838 s en
los dos intervalos de recuperación textual. Los siete despachos
supervisados sumaron 419,416 s dentro de la pared. El recibo desglosa
carga, generación, inferencia CPU, espera de estabilidad y liberación
por operación. F5.3 y VLM quedaron fuera de ese recorrido. El ensayo
conserva un testimonio local simulado y cero generaciones repetidas de
Qwen para reaplicar la admisión.
Terminal y tiempos (evidencia local).

## 2026-12-03 — Desarrollo en paralelo y composición V01–V04

H33 permitió verificar cuatro Top-10 sobre una reserva fija. OSM CPU
reprodujo sus puntuaciones y el despacho V03 GB10 completó cuatro
veredictos nuevos tras gate. CT2L CPU FP32 produjo un Top-10 V01 al
recuperar el E0 híbrido admitido. Se comprobó el fallback exacto de
F5.3 y OSM en un caso de Retiro. El candidato v6 de DQ-Pilot superó
el procesador oficial en cuatro entradas archivadas con cero
generaciones. [Método, resultados y presupuesto](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-validación-independiente-sin-dialoguevpr).

Conservar por separado el protocolo oficial de Nueva York, cuya galería de 100
vecinos se obtiene usando las coordenadas reales de cada consulta, y cualquier
evaluación sobre una galería que no utilice el ground truth para seleccionar
candidatos. Sus métricas no son directamente comparables si cambia la galería.

## Plantilla

Cada ejecución futura debe registrar objetivo, fecha, commits, hardware,
entorno, dataset, checkpoint y hash, configuración, comando, resultados,
métricas, tiempo, memoria, problemas y cambios realizados. Solo se sustituirán
valores pendientes por observaciones reales.

## 2026-12-02 — Q1 v2 CPU con el panel ordinario de diez vistas

Se mantuvieron el E0 Qwen, el ranking CT2L CPU y los diez JPEG.
DQ-Pilot BF16/SDPA en CPU completó una carga y una generación con
cgroup de 32 GiB, sin CUDA y bajo DQ56 v4. El supervisor registró
un aviso global de 1 µs confirmado, con cero veto, reclaim directo,
swap I/O y OOM en sus muestras. El postflight acreditó la liberación.
El terminal automático fue `SUCCEEDED`. La revisión dirigida
rechazó Q1 por forma de pregunta al observador y por carecer de un
detalle físico discriminativo pendiente. El checkpoint funcional
quedó en `INVALID_QUESTION` y la trayectoria se detuvo antes de E1.
[Alcance, métricas y veredicto](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-q1-v2-en-cpu-con-el-panel-sellado).

## 2026-12-02 — Q1 aislada y coexistencia Qwen3/DQ-Pilot en GB10

Se reutilizaron el E0 textual admitido, el ranking CT2L CPU FP32 de
1.671 candidatos y los diez JPEG sellados. El permiso corregido llegó
al worker con diez imágenes. El primer despacho aislado consumió una
carga DQ-Pilot y una generación detenida al comenzar el prefill. El
ensayo siguiente consumió una carga Qwen3, dos inferencias textuales,
una carga DQ-Pilot y una generación visual detenida tras el primer
token. Ambos usaron los pesos congelados, el mismo prompt visual y el
mismo panel ordenado, GB10 BF16/SDPA ATS, DQ56 v4, StageLease, PID
privado y Landlock. Los alcances incluyen los hashes de código,
montajes, checkpoints y permisos.

El ensayo conjunto acreditó 16,45 s con dos modelos cargados y 30,84 GiB
de RSS agregado al primer token DQ-Pilot. Los dos vetos fueron por PSI
global, con más de 85 GiB disponibles y deltas de swap I/O y OOM en cero.
El postflight oficial de reconciliación liberó los dos leases. Cero
preguntas admitidas y cero trayectorias completas. El lanzamiento por
operación se conserva como candidata de desarrollo. [Presupuestos, terminales y comparación](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-residencia-simultánea-de-qwen3-y-dq-pilot-en-gb10).

## 2026-12-02 — Replay offline de MemoryGuard

Se cotejó el puerto DQ56 instalado con el árbol nativo archivado. Se
inventariaron 98 trazas DQ56 únicas, 66 controles de contenedor y
cinco del monitor residente. El replay comparable contiene 87 trazas
y 6.315 muestras. La referencia reprodujo 25 vetos y nueve avisos.
La candidata produjo 24 vetos y diez avisos. El único cambio fue Q2
CPU, el caso de diseño. Se conservó la misma muestra de veto en
Qwen E0 y los otros 23 casos retrospectivos con STOP. Se reprodujeron
14 de 18 conjuntos de disparadores de contenedor con la revisión
actual de esa guarda. Cero inferencias, descargas o cambios
operativos. [Auditoría, política y pruebas offline](MEMORYGUARD_GB10_AUDIT.md).

## 2026-12-02 — Qwen E0 ordinario sintético en GB10

- Alcance `e0fbf3bf49e6f2bc3a82118ed6d2cf160d7bab0656b514a7c8fd6272a138a1fa`.
  Operación `ID_LOCAL`. Qwen3-8B original,
  entorno independiente, GB10 BF16 SDPA, 456 tokens de entrada, 256 de
  presupuesto de salida, watchdog 240 s y cgroup de 32 GiB.
- Preflight vivo conforme. MemoryGuard vetó durante prefill con PSI
  del host de 0,36 %. Quedaron el terminal `STOPPED_MEMORY`, la
  reconciliación y el recibo de liberación. La pared inicial fue
  30,359 s. La autorización del lanzamiento singular quedó consumida.
- El expediente corresponde a validación funcional sintética. La
  salida y la comparación semántica quedaron sin observación.
  [Terminal, evidencia y métricas](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026).

## 2026-11-24 — Recuperación administrativa literal de Q2

- [Registro de recuperación](../fases/05_experimentos/Rendimiento/README.md#hist-dq-q2-psi-recovery):
  excepción idempotente, no reemisión ni nueva aceptación del resultado del
  modelo. Los 96 archivos de intentos y recibos comprobados no cambiaron.
- Implementación local en el worktree `feature/integrated-app`, base `3d409f7`.
  13 pruebas dirigidas Python y 6 frontend aprobadas; FastAPI y Firefox
  verificaron publicación literal y revisión perceptual pendiente. No se envió
  una revisión ni una respuesta en la sesión real.
- Cero inferencias nuevas, sin Q1/Q2 repetidas, cambios en DQ56, E2, GT, acceso a
  H38–H61 ni VLM. No es una medición de eficacia geográfica.

## 2026-11-24 — Q2 reemitida: generación completa y rechazo de formato

- Sesión `dq-iterative-ID_LOCAL`, operación
  `ID_LOCAL`, plan SHA-256
  `ddabf532207e231d0b511cd0699bfaa9cf0f718ce4bfcde54b1510c001c432f2`.
  Preflight vivo conforme; una carga de 729/729 tensores y una generación
  oficial en CPU BF16/SDPA. Termina en EOS, 455 tokens y 503,396 s de
  generación. Worker 515,146 s; supervisor hasta decisión 532,401 s.
  Tiempo aislado de carga no persistido.
- La guarda `atlas-dq56-cpu-micro-psi-v1` toleró cinco intervalos globales
  de 1 µs cada uno; máximo acumulado de 2 µs en 10 s (presupuesto 100 µs).
  No hubo STOP de memoria ni timeout. En 486 muestras: PSI `avg10` 0,00 %
  global/local, PSI local acumulado sin cambios, sin swap I/O, reclaim
  directo ni OOM. Cgroup 2,56 GiB de 32 GiB, RSS agregado 17,44 GiB,
  `MemAvailable` mínimo 78,56 GiB.
- Resultado `FAILED` por `PUBLIC_OUTPUT_INVALID` / `question:not_single_complete`:
  el bloque `<question>` contenía dos signos de cierre `?` y terminaba
  en `?`; el contrato oficial exige un único signo final. No se extrajo,
  editó, tradujo ni publicó una pregunta. SHA-256 de la salida **privada**,
  no de una Q2: `32b3dfb0fbcdb12f7da39482a5e0ddd820fa6df350ca56d13d42216ef22e30c8`.
- Worker cerrado con salida 1, cgroup retirado, StageLease libre. Recibo
  SHA-256 `156552c7861814e4d53d370e601258b70d83570e6ccc2d6ca1c986869680e9c4`.
  Evidencia en el paquete privado reemitido: `execution/failure.json`,
  `execution/host-decision.json`, recibos, journal y `dq56-control/`.
  FastAPI y el proxy MapLibre reflejan `FAILED` / `DQ_E1` sin pregunta.
  Se conservó el progreso anterior; sin reintento, E2, Q3, GT ni VLM.

## 2026-11-24 — Q2 oficial en CPU: STOP durante la generación

- Un lanzamiento autorizado: `ID_LOCAL`, plan
  `59aea6fce3a6e028fb7544b6f21a294c38576c864825aa0324c2323cecca9330`.
  Preflight vivo conforme, cuatro shards verificados y 729/729 tensores cargados
  en CPU BF16/SDPA. El journal acredita el inicio de generación, no su fin.
  Sin texto ni hash de salida, reintentos, fallback o uso de GT.
- DQ56 v4 registró un aviso y, 60,72 s después, un STOP
  `host_psi_stall_repeated`: cada pulso global fue +1 µs en `some` y +1 µs en
  `full`, sin sumarlos. PSI `avg10` global/local máximo 0,00 %, sin PSI local
  acumulado, swap I/O, reclaim directo u OOM. Swap local 0 B. En 191 muestras,
  RSS agregado máximo 17,45 GiB, `memory.current` máximo 2,58 GiB de 32 GiB y
  `MemAvailable` mínimo 88,15 GiB. No se atribuye el PSI a un proceso concreto.
- Worker activo 200,98 s; unos 190,13 s en generación hasta el STOP. No hay
  tiempo de carga aislado ni de generación completa. Primer cierre del
  supervisor en unos 217,94 s desde el inicio registrado del intento;
  StageLease quedó retenido hasta reconciliar el cgroup vacío. Retirada y
  liberación verificadas a las 08:08:26 UTC, sin modificar la configuración
  global ni la swap.
- Paquete privado `.runtime/dq-integrated-e0/dialoguevpr-q2-ID_LOCAL/`:
  trazas `dq56-control/`, journal, decisión y `recovery-release.json`. Recibo
  StageLease SHA-256 `88a9fa6ae3e572de3e02a45ca2ca573eda7f8b926cf0acc161355dacc82cfc77`.
  FastAPI consumió el STOP (`FAILED` / `DQ_E1`); Q1 y rankings E0/E1 intactos.
  El proxy de MapLibre refleja ese estado. No se inició E2 ni Q3.

## 2026-11-23 — Cierre retrospectivo del bloqueo de DQ-Pilot en GB10

- [Tres rutas y cinco trazas](../fases/05_experimentos/Rendimiento/README.md#hist-dq-q1-gb10-technical-closure): PSI global
  con reclaim directo en ambas cargas directas; otras guardas globales
  en CPU→CUDA. Sin atribución a una asignación o proceso concreto ni
  corrección de bajo riesgo respaldada. Q1 no evaluable; no se ejecutó el
  modelo ni se modificaron guardas.

## 2026-11-23 — Q1 directa H27: STOP en 206/729 tensores

- Una ejecución real, autorización consumida. `host_psi_with_global_direct_reclaim`
  a 76,14 s: +117.494/+117.222 µs globales y reclaim directo (32 páginas
  escaneadas y 32 recuperadas). `MemAvailable` mínimo 64,41 GiB, cgroup
  máximo muestreado 9,98 GiB. No hubo Q1.
- El postflight inicial retuvo StageLease (PSI `avg10` 0,90 %); la
  reconciliación acreditó el cierre y liberó StageLease. FastAPI consumió
  el fallo conservando E0, ranking y panel. [Evidencia](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-q1-diagnostic).
  Sin reintento, nueva operación ni cambio de guardas.

## 2026-11-23 — Q1 con carga directa H27 sellada sin inferencia

- Operación `ID_LOCAL`: `h27_direct_cuda`
  ligado al plan. Runtime idéntico a H27 y mismas entradas E0. Nueve
  pruebas CPU, cuatro shards y 729 cabeceras BF16 verificados; test del
  worker real con `--validate-only`, sin modelo ni generación.
- Preflight GB10 conforme: 90,30 GiB disponibles y PSI `avg10` 0,00 %.
  StageLease libre. [Plan, hashes y riesgos](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-q1-diagnostic).
  Sin autorización de ejecución ni inferencia.

## 2026-11-23 — Ejecución diagnóstica Q1: STOP por un segundo pulso PSI

- Una ejecución real autorizada de `ID_LOCAL`.
  Verificados los 729 pesos BF16 en CPU. El segundo pulso global causó
  `host_psi_stall_repeated` durante la transferencia a los 102,86 s desde
  la primera muestra; no hubo Q1. Mínimo disponible 71,14 GiB, máximo
  muestreado del cgroup 5,14 GiB, PSI `avg10` 0,00 % global/local.
- StageLease libre con postflight acreditado; FastAPI aplicó el fallo sin
  perder ranking ni panel. [Métricas, causa y trazas](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-q1-diagnostic).
  Sin reintentos ni cambios de guardas.
- Relectura de la misma traza: solo dos pulsos globales separados por
  84,28 s. No hay evidencia por asignación CUDA ni traza equivalente en H27.
  [Plan de carga directa](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-q1-diagnostic),
  sin cambios de código ni nueva ejecución.

## 2026-11-23 — Diagnóstico Q1 sellado sin inferencia

- Se recuperó el supervisor histórico H27 y se preparó una [ruta diagnóstica
  separada](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-q1-diagnostic) en `feature/integrated-app`, sin cambiar
  DQ56 v4, StageLease, checkpoint, precisión ni generación. Se reemitió
  `ID_LOCAL` desde el cierre acreditado, con el
  mismo E0, ranking CT2L y panel.
- 22 pruebas CPU dirigidas y preflight GB10 conformes. En reposo:
  `MemAvailable` mínimo 90,75 GiB, PSI `avg10` 0,00 %, sin deltas bloqueantes
  ni procesos CUDA. El límite de 32 GiB se verificó en un cgroup CPU
  efímero. StageLease libre. Sin aprobación de ejecución, inferencia ni Q1.

## 2026-11-23 — DQ56 v4: STOP por swap durante la transferencia

- El STOP de v3 durante CPU→CUDA se disparó en un intervalo de 1,034 s:
  +1.055/+1.052 µs globales (máximo ~0,102 % del intervalo), sobre el límite
  de 100 µs. No hubo corroboración local ni deltas críticos. El postflight
  mostró estabilidad tras el cierre, no prueba de estabilidad con el worker
  activo. V4 reutiliza el aviso único con tope 2.000 µs y 0,20 % del intervalo
  de hasta 3 s. La muestra siguiente debe confirmar estabilidad en ≤3 s.
  **46 pruebas CPU dirigidas** incluyeron repetición, señal local, reclaim,
  swap, OOM y liberación. Replay de las tres trazas: el pulso de transferencia
  vira a aviso; los dos STOP anteriores de mayor magnitud se mantienen.
- Una ejecución autorizada `ID_LOCAL`, plan
  SHA-256 `f9e595f761562027dfa0026b8ef6fff37bdabbc45e451304c79634bfe52a2d2e`;
  solo cambió el código de `host_adapter` entre los ejecutables sellados
  (`deb21016153a60717d1d628f0223ae037a69cdbe2631f9d6dfc5805c80ecb6d1`).
  Preflight: 90,84 GiB de `MemAvailable`, PSI `avg10` 0,00 %. 729/729 pesos
  mapeados en CPU en menos de 1 s de barra, verificados antes de transferir.
- La transferencia no terminó. DQ56 detuvo a los 19,62 s desde la primera
  muestra (21 muestras), sin aviso previo. `host_swap_or_oom` por **+1 página
  de `pswpout` global**, no por OOM. En la misma ventana de 1,028 s, PSI
  global +2.933/+2.911 µs, también por encima del límite del aviso. Sin
  deltas de reclaim ni presión local. Mínimo de `MemAvailable` 86,52 GiB,
  máximo muestreado del cgroup 1,76 GiB y PSI `avg10` global/local 0,00 %.
  No hubo generación ni se puede atribuir el pulso o swap al worker.
- Postflight original conforme para liberar: 90,82 GiB disponibles, PSI
  `avg10` 0,00 %, worker terminado, cgroup retirado, cero procesos CUDA y
  StageLease libre. FastAPI admitió el STOP; sin pregunta, sin reintento y
  con E0, ranking y panel intactos. Evidencia privada en
  `.runtime/dq-integrated-e0/dialoguevpr-q1-ID_LOCAL/`;
  SHA-256 de `monitor.jsonl`:
  `c204eacd3c9bc68f47b068bf678d8fc1b048a6fd897b0e88f9fb2416ae82ea14`.

## 2026-11-23 — Q1 de CPU a CUDA: carga CPU completa, STOP en transferencia

- [Comparación H27 y variantes](../fases/05_experimentos/Rendimiento/README.md#hist-dq56-q1-sequential-load).
  Implementación en el worktree `feature/integrated-app`: carga secuencial CPU
  BF16 con verificación de los mapeos safetensors y transferencia bloqueante
  a `cuda:0`. 44 pruebas CPU de loader y reemisión pasaron. La fixture confirmó
  pesos y configuración idénticos, restauración del entorno y rechazo de pesos
  no mapeados antes de transferir. El modelo `meta` y las cabeceras oficiales
  coincidieron en nombres tras renombrado oficial, formas y dtype de los 729
  tensores sin leer sus datos.
- Una sola ejecución DQ56 v3 autorizada por el propietario. E0, ranking y
  panel inalterados. Operación `ID_LOCAL`, plan
  `3f62297d4536e859995d2e621b75541fac5846b95358c15b5ff8db5e48010281`, worker
  `9f428eb0eaa76516a7db88147f23d5b736c742c26aa0e4c2338cc36b1cbd772e`, runtime
  `4472b1d4de1548354c736ace020a676f4a9bfedc341afd46148c3091df413713`.
  Preflight conforme: 90,70 GiB de `MemAvailable` mínimo, PSI `avg10` 0,00 %.
- El cargador reportó 729/729 en CPU en menos de 1 s de barra; los 729 pesos
  pasaron la verificación de mapeo. `STOPPED_MEMORY` **en la transferencia**
  (no completada), a 18,61 s desde la primera muestra de DQ56, no desde el
  comienzo de la transferencia. No hubo salida de generación. Motivo:
  `host_psi_stall_above_isolated_limit`, con +1.055 µs `some` / +1.052 µs
  `full` globales, sin deltas locales, reclaim, swap ni OOM en el STOP.
  `MemAvailable` mínimo 86,44 GiB, máximo muestreado de cgroup 1,72 GiB y
  PSI `avg10` global/local 0,00 %. No son picos de una carga completa.
- Postflight original conforme para la liberación: 90,75 GiB disponibles,
  PSI `avg10` 0,00 %, worker terminado, cgroup retirado, cero procesos CUDA,
  StageLease libre con recibo. FastAPI admitió el STOP, sin pregunta y con
  ranking disponible. Sin reintentos ni reconciliación adicional. Evidencia
  privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-ID_LOCAL/`;
  `monitor.jsonl` SHA-256 `8fb2ac40b68b4167f4cf30118483fa754f2b9f63d7b9a791285097a14c880f1f`.

## 2026-11-23 — Auditoría del warmup de DQ-Pilot, sin lanzamiento

- Transformers 5.9.0, PyTorch 2.11.0 y safetensors 0.7.0 en el intérprete
  sellado. La llamada interna al warmup existe con el mapa CUDA de DQ-Pilot,
  pero no hay opción soportada que la desactive conservando ese mapa.
  [Código auditado, pruebas y alternativa](../fases/05_experimentos/Rendimiento/README.md#hist-dq56-q1-sequential-load).
- Tres pruebas CPU dirigidas del cargador secuencial existente superadas.
  La comprobación focal confirmó la petición simulada de 15,45 GiB sin
  inicializar CUDA; el sello y el cierre del último intento seguían válidos.
  No se modificó el runtime ni se validó una variante nueva. No se reemitió ni
  se ejecutó Q1. StageLease libre. Lectura puntual en reposo: 90,84 GiB de
  `MemAvailable` y PSI `avg10` 0,00 % (`some` y `full`), sin nueva medición de
  carga o generación.

## 2026-11-23 — Viabilidad de una ruta directa para Q1

- Inspección local: DQ56 es código del proyecto y crea unidades transitorias
  de usuario. No se identificó un mandato externo de DQ56 en las unidades
  instaladas, los avisos o los límites locales consultados; no es una
  certificación general de las políticas del host. La ruta de éxito en FastAPI
  sí requiere un terminal válido y el recibo de StageLease/postflight
  vinculado a esa misma operación. No hay lanzador independiente validado
  que preserve ese contrato, la carga secuencial y las guardas de presión.
- Control pasivo en `dataai-pgx`: 21 muestras en 20,01 s; mínimo 90,87 GiB
  de `MemAvailable`, PSI `avg10` 0,00 % (`some` y `full`), sin aumento de sus
  acumulados, reclaim directo, swap-in/out u OOM. Quedaban 2.668 KiB de
  swap libre; la ocupación estable no implica intercambio activo. Sin
  procesos CUDA ni modelos Ollama residentes en las comprobaciones puntuales;
  StageLease libre. Serie local `dq-q1-direct-host-baseline-20261123T095403849288Z.jsonl`
  bajo `.runtime/dq-integrated-e0/`, SHA-256
  `1f9d69e09dbcd102f8107738f935bea7764997ce3d81d547b3092050ee99154b`.
- No se reemitió ni se lanzó Q1. La calma en reposo no acredita seguridad
  durante la carga, que ya registró presión global con reclaim y 0,90 % PSI
  en el postflight. Alternativa propuesta, no aplicada: evaluar primero en
  CPU una variante que omita la reserva anticipada del allocator de
  Transformers, manteniendo la materialización secuencial y verificando pesos
  y tokens; después, solo con autorización, medir en GB10 con las guardas
  intactas. La reserva es una fuente posible de presión, no una causa probada.

## 2026-11-23 — Q1 secuencial en GB10: STOP durante la carga

- Operación única `ID_LOCAL`, reemitida tras
  verificar el cierre acreditado de `ID_LOCAL`.
  FastAPI solo cambió el ID de `expected`; E0, ranking, reserva y panel
  Mapillary se conservaron. Plan SHA-256
  `5269c29751b0faaccfb282cc904b5e0316398759afad8eac47654a699597146a`, con
  autorización directa del propietario ligada al sello: un lanzamiento,
  cero reintentos. Worktree operativo en `3d409f7` con cambios locales sellados:
  worker `112b119e279379590f2e956826408b611535da63537dd01b6e13a31b7d9d6560`,
  runtime `b1eaff0cfff2fa23e22dfd3b4c4235387ebc614e90026746465129c11ed033a5`.
  DQ56 v3 y StageLease, sin cambios.
- NVIDIA GB10, driver 580.173.02; PyTorch 2.11.0, Transformers 5.9.0.
  DQ-Pilot oficial `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, BF16,
  SDPA y `cuda:0`; parámetros de generación intactos. El preflight de
  `scripts.run_dq_pilot56_host run-authorized` bajo el lock pasó: mínimo
  90,80 GiB de `MemAvailable`, PSI `avg10` 0,00 %, sin procesos CUDA ajenos
  ni modelos Ollama residentes.
- `STOPPED_MEMORY` en `from_pretrained`: último progreso **148/729** a
  **~45 s** del cargador; 59 muestras en **58,68 s** desde la primera muestra
  DQ56. Sin carga completa, generación ni Q1. Motivo específico:
  `host_psi_with_global_direct_reclaim`, con PSI global acumulado
  +25.350 µs `some` / +25.211 µs `full` y +34 páginas tanto en
  `pgscan_direct` como en `pgsteal_direct`. Sin deltas locales de PSI,
  reclaim o eventos del cgroup, ni de swap u OOM en ese intervalo. El máximo
  muestreado de `memory.current` fue 8,14 GiB (no es un pico CUDA), el mínimo
  de `MemAvailable` fue 66,18 GiB y el PSI `avg10` global/local fue 0,00 %
  hasta el STOP. Frente al intento anterior: 132/729 a ~41 s, 7,44 GiB de
  cgroup, 66,81 GiB disponibles y pulso de +7.397/+7.283 µs sin reclaim
  directo en el STOP. No hay base para atribuir la presión al worker ni para
  afirmar una reducción del pico total.
- El postflight inicial alcanzó 0,90 % PSI `avg10` y retuvo StageLease.
  `reconcile`, sin volver a lanzar, acreditó cierre del worker, cgroup retirado,
  cero procesos CUDA y liberación con recibo (90,85 GiB disponibles;
  PSI `avg10` 0,03 %). FastAPI admitió el STOP: sesión `DQ_E0` fallida, ranking
  disponible y ninguna pregunta que presentar. Evidencia local privada en
  `.runtime/dq-integrated-e0/dialoguevpr-q1-ID_LOCAL/`:
  `dq56-control/{worker.log,monitor.jsonl}`, `state/` y `api-terminal-receipt.json`.
  SHA-256 de `monitor.jsonl`:
  `232d09facce9e724170eca703b9997e8c8a2fd9f25ecad9ae342c81f86925795`.

## 2026-11-23 — Carga secuencial DQ-Pilot: prueba CPU y diagnóstico

La traza v3 muestra una caída temprana de 15,93 GiB de `MemAvailable`, con solo
126 MiB adicionales en el cgroup, compatible con una reserva CUDA pero sin
atribución. El STOP posterior no coincide con un crecimiento anormal del
cgroup; el primer postflight sí registra reclaim y swap-out nuevos desde la
última muestra del STOP. Se instrumentó la materialización secuencial en DQ17
sin tocar DQ56, StageLease ni el host. **3 pruebas CPU** verificaron la ruta
sin futuros y los mismos pesos BF16 en una fixture Qwen2.5-VL, sin generación.
[Correlación, límites y procedimiento](../fases/05_experimentos/Rendimiento/README.md#hist-dq56-q1-sequential-load). No hubo
reemisión, carga en GB10 ni inferencia.

## 2026-11-23 — DQ56 v3: aviso PSI confirmado y STOP posterior

- **25 pruebas CPU dirigidas**; replay de las muestras v2 con +15 µs en PSI
  global clasificado `WARNING`. Operación nueva y única
  `ID_LOCAL`, plan SHA-256
  `7a28d83fee117d7566a35b788c6f75f81bd58a06b82cf641d7ff4b35ddafea29`. Mismas
  entradas E0 y autorización directa ligada al sello; preflight 90,71 GiB
  mínimos, PSI `avg10` 0,00 %.
- La carga continuó después de un aviso de **+9 µs** de PSI global `some/full`
  confirmado al cabo de 1,027 s. Un pulso posterior de **+7.397 µs `some` y
  +7.283 µs `full`** detuvo la carga en **132/729 tensores**
  (`host_psi_stall_above_isolated_limit`). No se observó delta de PSI local,
  eventos del cgroup, reclaim directo, swap u OOM en ese intervalo. Hubo
  66,81 GiB disponibles, PSI `avg10` global/local 0,00 % y un máximo muestreado
  del cgroup de 7,44 GiB. Se tomaron 55 muestras en 54,55 s.
- El postflight inicial alcanzó PSI `avg10` 0,14 % y retuvo StageLease. La
  reconciliación oficial, sin relanzar, acreditó cgroup retirado, cero procesos
  CUDA, 90,87 GiB disponibles, PSI `avg10` 0,00 % y liberación con recibo. El
  postflight vincula `monitor.jsonl` por SHA-256
  `037d5abcbb1247c058580804cf9217f6d802066307b77c565f135662e4fe5a49`. FastAPI
  admitió el STOP. Sin pregunta, sin reintentos y sin recalcular E0 ni CT2L.

## 2026-11-23 — Q1 con telemetría DQ56 v2: parada por PSI global

- Ajuste aplicado en el worktree operativo `feature/integrated-app`. **33
  pruebas CPU dirigidas**: aviso único y confirmación, segundo pulso,
  telemetría ausente, presión local, umbrales y recibos. El reemisor verificó
  el postflight original tras un STOP, sin reconciliación redundante ni
  cambios en archivos históricos.
- Operación real única `ID_LOCAL`, plan SHA-256
  `ca6062b795f37a42c3d3132d13873af3d17841ba0e833f5c556d2196c0a458cd`. Se
  conservaron E0, ranking y panel, y se registró autorización directa ligada
  al sello. Preflight válido: mínimo 90,84 GiB, PSI `avg10` 0,00 %.
- Carga detenida en **102/729** por `host_psi_stall`: subida de **15 µs** en
  cada serie PSI global `some` y `full`, sin sumar ambas. No hubo deltas de
  reclaim, swap, OOM, PSI local ni eventos del cgroup. En el STOP: 68,47 GiB
  disponibles, PSI global y local `avg10` 0,00 %, máximo muestreado 6,70 GiB
  en el cgroup. Monitor: 52 muestras en 51,69 s. Postflight: 90,73 GiB, PSI
  `avg10` 0,00 %, sin deltas bloqueantes.
- El recibo liga por hash el postflight y este la serie `monitor.jsonl`, SHA-256
  `f161eeb807b32e0c0b67fb9632e7c1fd96d0db96e481bf144e665a2a97761d4d`. Cgroup
  retirado y StageLease libre. FastAPI admitió `STOPPED_MEMORY`; ninguna
  pregunta ni reintento. Evidencia privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-ID_LOCAL/`.

## 2026-11-23 — Diagnóstico focalizado del STOP de Q1

- DQ56 detiene `wait` si `MemAvailable < 40 GiB`, PSI `avg10 ≥ 0,10 %` o si
  cambia cualquiera de los contadores globales de swap, reclaim directo u OOM
  entre muestras. La última Q1 paró solo por `pgscan_direct` y
  `pgsteal_direct`: +59 cada uno en 1,027 s, único intervalo con deltas
  bloqueantes en 52 muestras. En esa muestra: 68,41 GiB disponibles, PSI
  `avg10=0,00 %`, sin deltas de swap, OOM ni `pgmajfault`. El cgroup subió de
  7.087.419.392 a 7.241.314.304 B en `memory.current`; no se registraron
  `memory.stat`, `memory.events` ni `memory.pressure` locales. Los ceros RSS y
  swap del proceso son valores por defecto de la sonda sin PID, no mediciones.
- Control pasivo: 56 muestras en 55 s sin titular de StageLease ni cgroup de
  Q1. No cambiaron direct reclaim, reclaim de kswapd, `allocstall_normal`,
  swap, OOM ni los acumulados PSI; RAM disponible mínima ~90,87 GiB. Esto no
  descarta actividad global esporádica ni permite atribuir el pulso al worker.
- CPU: dos pruebas existentes aprobadas. Reproducir las dos últimas muestras
  en `GB10HostPort.wait` con un cierre simulado dio `STOPPED_MEMORY`; al
  neutralizar solo ambos deltas globales, aceptó el cierre simulado. No se
  modificó la política ni se lanzó Q1. El cierre real se contrastó en modo
  lectura: `reissue_dq_q1.py` rechaza el postflight original conforme porque
  para `STOPPED_MEMORY` solo contempla la liberación tras reconciliación.

## 2026-11-23 — Q1 real reemitida por autorización directa: `STOPPED_MEMORY`

- Sesión `dq-iterative-ID_LOCAL`, operación
  `ID_LOCAL`. Reemisión oficial: FastAPI confirmó
  la misma entrada y revisión DQ-Pilot `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`;
  solo cambió el identificador. No se repitieron E0 ni CT2L.
- Autorización directa del propietario del TFG, sin atribuir aprobación al
  administrador del host. Se conservó el contrato local de un solo uso;
  `approval.owner.json` y `approval.provenance.json` ligan el permiso y su
  origen al plan `39be055d33e7a501f896872f001c2126b4ed449e85265af75e7ae88948fcd83b`.
  Evidencia privada en `.runtime/dq-integrated-e0/dialoguevpr-q1-ID_LOCAL/`.
- Preflight oficial conforme: mínimo 90,80 GiB disponibles, PSI avg10 0,00 %,
  sin deltas bloqueantes ni concurrencia detectada. Un lanzamiento bajo
  StageLease. DQ56 paró la carga en 96/729 tensores al observar +59 páginas
  en `pgscan_direct` y +59 en `pgsteal_direct` globales. En la muestra del
  STOP había 68,41 GiB disponibles y PSI avg10 0,00 %; sin deltas de swap/OOM.
  El monitor cubrió 52,50 s y registró un máximo muestreado de 6,74 GiB en
  `memory.current`; desde la primera muestra de preflight hasta la última de
  postflight pasaron 71,21 s. No hay atribución causal por PID o cgroup.
- Cgroup retirado y StageLease liberado con recibo. FastAPI admitió el terminal
  `STOPPED_MEMORY` y dejó la sesión `FAILED` en `DQ_E0`, con motivo
  `supervised_dq_pilot_stopped_memory`.
  Sin Q1, respuesta humana, rondas posteriores ni ejecución VLM. Cero reintentos.

## 2026-11-23 — Sesión integral GB10: recuperación de E0 y estado operativo

- A las 09:10 UTC: GB10 sin procesos compute y Ollama sin modelos residentes.
  `MemAvailable` 95.346.684 KiB (~90,93 GiB); swap libre 2.976 KiB de
  16.777.212 KiB. PSI de memoria `some/full avg10=0,00 %`; en cinco segundos
  no aumentaron swap-in/out, reclaim directo ni OOM. StageLease canónico sin
  titular al comprobar el mutex, sin adquirir un permiso. La muestra no
  sustituye el preflight ni atribuye los STOP históricos a un proceso.
- La sesión `dq-iterative-ID_LOCAL` conserva
  E0 real: Qwen textual BF16 en CPU del host (31,956 s de inferencia,
  63,76 s de pared y RSS máximo 15.744.332 KiB) y CT2L en GB10 (285,195 ms
  de consulta, 26,454 s de pared y pico del cgroup 4.939.935.744 B).
  Mediciones históricas, no repetidas. Ranking Madrid 50 m de 253 candidatos,
  reserva Top-20, hash `2e2493c05221de3584e118a4a30e3f89964530e93a40a4ac0f51866c2fca5ad3`.
  Fuentes: `ct2l-e0/result.json` y `sessions/` en `.runtime/dq-integrated-e0/`,
  y expedientes de ejecución E0 del worktree operativo.
- La sesión permanece `FAILED` en Q1: la última operación
  `ID_LOCAL` se consumió con `STOPPED_MEMORY` y
  se liberó tras reconciliación. Sin pregunta, respuesta, ranking posterior
  ni veredicto VLM. No se inició una operación ni se repitieron pruebas.

## 2026-11-23 — Validación mínima en GB10: sin lanzamiento nuevo

- Observación pasiva hacia las 09:04 UTC: NVIDIA GB10, driver 580.173.02,
  CUDA 13.0 anunciada por `nvidia-smi`, sin procesos de cómputo ni modelos
  residentes en Ollama. `MemAvailable` ≈90,98 GiB; 2.968 KiB de swap libre de
  16.777.212 KiB. PSI `some/full avg10=0,00 %`; cinco intervalos de `vmstat`
  sin swap-in/out. La ocupación de swap no demuestra actividad por sí sola y
  esta observación no sustituye el preflight oficial ni verifica CUDA dentro
  de los workers.
- **Qwen3-VL-8B**, revisión `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`:
  [H11 histórico](../fases/05_experimentos/VLM/README.md#docs-phase_vlm_integration_stage1_results-h11-con-pipeline-real)
  registró 432 llamadas reales y cero salidas inválidas, con 97,88 s de carga,
  18,08 GB de pico CUDA asignado y 18,51 GB de pico RSS. El paquete local
  `/tmp/opencode/dq-v4-h11-one-shot-20261123` fija un candidato, un JPEG
  Mapillary y el claim «intersección», con la imagen ARM64 local
  `qwen3-vl-dialogue-worker:lmfe-0.11.3-v4`. La solicitud tiene `approved: false`
  y no hay aprobación canónica para esta reutilización local, una carga y una
  generación (240 s, cero reintentos). No se produjo un veredicto nuevo.
- **DQ-Pilot oficial**, revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`:
  DQ-PILOT.18 (`docs/DQ_PILOT18_GPU_PHASE_A_RESULT.md` del worktree operativo)
  registró una generación H27 real, con 93,82 s de carga, 42,46 s de generación
  y 17,49 GB de pico CUDA asignado. La pregunta pública («What specific feature
  can be seen on the building to the left of the witness?») pasó el formato;
  su utilidad discriminativa no quedó validada. Las dos últimas Q1 integradas
  pararon bajo DQ56 durante la carga por *reclaim* directo global (+114/+69
  páginas respectivamente), sin pregunta. El paquete aislado existente
  `/tmp/opencode/dq-pilot58-h27-a0-r0` está sellado hasta las 19:30 UTC,
  no trae aprobación y no habilita una Q1 en FastAPI.
- No se cargaron pesos, no se adquirió StageLease, no se crearon paquetes ni
  se abrieron datos sellados. La ejecución queda pendiente de una ventana
  exclusiva del operador y aprobaciones separadas ligadas a cada plan y
  operación. Pasar preflight y acreditar postflight y liberación antes de
  lanzar el segundo modelo. Sin reintento ante fallo.

## DQ-PILOT.42: observación pasiva del host GB10

2026-11-21: 91 muestras en 90,056 s sin cargas ni inferencia. Swap libre
2.796 KiB, sin deltas de swap I/O, PSI, reclaim u OOM. El inventario localizó
la mayor ocupación en `user.slice`, no en modelos residentes. Metodología,
comparativa histórica, hashes y siguiente acción en
[DQ-PILOT.42](../fases/05_experimentos/DialogueVPR/README.md#docs-dq_pilot42_gb10_host_memory).

## P3-06: preparación de cohorte DialogueVPR development

El 9 de noviembre de 2026 se predeclararon ocho consultas de H26–H37 para una
campaña textual de desarrollo: H26, H27, H28, H29, H31, H33, H36 y H37. La
selección se basó en disponibilidad de descripción e imagen hashada, exterior,
diversidad de escena, redundancia y temporalidad; no usó rankings ni métricas de
DialogueVPR. H38–H61 permaneció sellado e I01–I20 no se inició.

Artefactos canónicos:

```text
cohort_id: dialogue-development-cohort-sha256-390f77625699274caa462143fd2bef672ff5f2d910c30d0efda4cc320e36c3fa
plan_id: dialogue-development-plan-sha256-5ea346a963d3ab841fd58b6359fe1e0a478a1341e7bdd599c03f3faccaa20405
consultas: 8
imágenes disponibles: 8
descripciones disponibles: 8
respuestas humanas: 0
autorizaciones aprobadas: 0/3
```

Se prepararon un formulario de un único turno, un runner que reutiliza la
integración adaptativa/pareada y un evaluador que abre la referencia solo tras el
freeze. El preflight produjo `PREPARED_NOT_EXECUTED`: no cargó Qwen3-8B o CT2L,
no ejecutó VLM y no obtuvo métricas. El directorio v1 queda superseded porque
serializaba rutas absolutas y aún no exponía el modo pareado. Procedimiento y
limitaciones: [DIALOGUE_DEVELOPMENT_COHORT.md](../fases/05_experimentos/DialogueVPR/DIALOGUE_DEVELOPMENT_COHORT.md).

El directorio v2 también queda superseded: se generó antes de corregir rutas
absolutas en las solicitudes y su hash del runner quedó obsoleto. v3 usa rutas
relativas al proyecto y hashes actuales.

### Preflight exclusivo H26

Se derivó un plan de `start` limitado a H26, una carga y una llamada Qwen3-8B,
una carga y una llamada CT2L, cero reintentos y parada tras la primera pregunta.
Las solicitudes no permiten red, descargas, referencias, GT, coordenadas,
H38–H61 ni VLM.

El preflight de solo lectura verificó todos los hashes y el entorno CT2L en CPU.
El gate `stable-swap-v1` pasó con 0 procesos compute, Ollama vacío, al menos
109.317.996.544 bytes de RAM disponible y deltas cero de swap, major faults,
reclaim directo y OOM en cinco muestras. La swap tenía solo 2.453.504 bytes
libres antes de la ventana y mantiene riesgo residual.

No se ejecutó la inferencia porque el runner host actual pretende cargar ambos
modelos en un proceso. Transformers 4.44.2 del entorno CT2L no reconoce la
arquitectura `qwen3`; el entorno Transformers 5.9.0 sí la reconoce, pero no tiene
CLIP. La imagen unificada histórica `crosstext2loc-gb10:f511`, ID
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`,
queda como frontera preferente por adaptar. Resultado:
`BLOCKED_BEFORE_AUTHORIZATION`, cero cargas e inferencias.

### Runtime secuencial H26 v2

La causa raíz se corrigió sin modificar `crosstext2loc-gb10:f511`. La imagen
local, ID `sha256:0775ff...aff72`, contiene Python 3.12.3, Transformers 5.9.0,
registro `Qwen3Config`, PyTorch 2.11 NGC y OpenAI CLIP. Importa además los
adaptadores propios y accede por montajes read-only a CVG-Text, checkpoint, CLIP,
F3, galería y embeddings. El fallo Git `dubious ownership` se evita mediante una
excepción `safe.directory` limitada al proceso, igual que en Compose.

Se eligió reutilizar esta imagen mediante dos contenedores efímeros secuenciales,
no mediante coexistencia:

1. Qwen compila ES0 a EN0, publica un artefacto con hashes y termina.
2. CT2L valida EN0, ejecuta la recuperación, congela E0, selecciona pregunta 1
   mediante `AdaptiveEnCartographicDialogueOrchestrator` y termina.

Ambos usan `--network none`, raíz read-only, montajes read-only y cero reintentos.
El único volumen escribible es el directorio del run. El supervisor host no carga
Torch, Transformers o CLIP. Los entrypoints `--check-startup` pasaron en
contenedores distintos sin `--gpus`: no cargaron pesos ni inicializaron CUDA.

Artefactos:

```text
plan_id: dialogue-h26-start-plan-sha256-94036941e0e0ad54948aea7157426f63e41abab2a298786d20d957254811a68e
plan_sha256: 5559f30725e9966653f98b53129d1bd68950660107b387fb2b1bd3236edc06fa
preflight_sha256: 6e5e232dfc54426991c780832e3917f8e986a6b3c0656cbe0998560e4ac6d34d
qwen_request_sha256: f8c6761cf3b188501a13484d94411e56d0fa410d33ad092a503196070fb99c46
ct2l_request_sha256: bee9125e586c6e8af25593a15891be3da8fc9253a752bc2f5def7a0d41e78ce1
```

El preflight final devuelve `H26_RUNTIME_READY_AWAITING_AUTHORIZATION`. No se
ejecutaron inferencias reales. Las solicitudes v1 monoproceso se registran como
superseded mediante un sidecar; no se modificaron sus bytes.

### Intento H26 start 001 bloqueado

El operador aprobó explícitamente las dos autorizaciones v2 a las 09:13:48Z. El
runner repitió `stable-swap-v1` inmediatamente antes de inferencia y bloqueó con
`active_swap_fault_reclaim_or_oom`. No se inició el contenedor Qwen y, por tanto,
CT2L tampoco se ejecutó. El protocolo no permite retry automático.

La postcomprobación observó 108.461.584.384 B de RAM disponible y 0 B de swap
libre, sin procesos compute, modelos Ollama residentes, contenedores F5.11 ni
outputs bajo `run/`. Se registran 0 cargas y 0 llamadas de ambos modelos, 0 EN0,
0 E0 y 0 preguntas. Las autorizaciones aprobadas quedan consumidas por el intento
y no se reutilizarán. Evidencia:
`results/generated/dialogue-development-h26-start-v2/attempt-001-blocked.json`.

### Diagnóstico `stable-swap-v1` posterior a attempt-001

`stable-swap-v1` toma cinco muestras separadas dos segundos y resta el primer
valor acumulativo del último. Exige cero delta en `pswpin`, `pswpout`,
`pgmajfault`, `pgscan_direct`, `pgsteal_direct` y `oom_kill`; también exige RAM
disponible ≥40 GiB, oscilación ≤1 GiB, PSI `some/full avg10 < 0,10`, cero procesos
compute y Ollama sin modelo residente. La ocupación de swap no bloquea por sí
misma en esta política. Datos ausentes bloquean.

El registro de attempt-001 conservó la razón agrupada, pero no las cinco muestras
ni los deltas. Por ello no puede identificarse retrospectivamente qué contador
exacto cambió en esos ocho segundos. OOM sí queda descartado: `oom_kill` era y
sigue siendo 0 y no hubo entradas OOM accesibles en el journal del kernel. Entre
el último PASS persistido y una lectura posterior crecieron `pswpin +1`,
`pswpout +523`, `pgmajfault +558`, `pgscan_direct +19077` y
`pgsteal_direct +19054`; esta cota incluye tiempo posterior al intento.

La auditoría read-only final tomó diez muestras durante 18 s. Las primeras cinco
pasaron v1, pero la ventana completa observó `pgmajfault +1`. Además, como dato
diagnóstico fuera de los umbrales v1, `pgscan_kswapd` creció 229.671 y
`pgsteal_kswapd` 229.574. PSI avg10 permaneció 0 y no hubo swap I/O, reclaim
directo u OOM en esa ventana. Otra ventana anterior sí observó reclaim directo.
Esto demuestra actividad intermitente real, no un error por tratar la ocupación
histórica como actividad.

La swap observada tenía 17.179.860.992 de 17.179.865.088 B usados y 4 KiB libres.
Se encontraron 219 procesos con `VmSwap`; la suma por proceso no tiene por qué
coincidir exactamente con el global en una lectura no atómica. No se atribuye el
evento a un proceso concreto.

La lógica de rechazo se mantiene. La corrección implementada es solo de
trazabilidad: el gate informa `active_counters` y el runner H26 persistirá
atómicamente muestras/deltas antes de abortar o iniciar un worker. Tests específicos
pasaron sin cambiar umbrales. Artefactos:

```text
stable-swap-diagnostic-v1.json SHA-256: 7e79560c3022ffdc290bb8ce960ae407b031ddb725b127e3d47a2c60897d0370
stable-swap-diagnosis-v1.json
```

No se preparó attempt-002, no se emitieron autorizaciones y no se ejecutaron
modelos o CUDA.

### Ventana extendida H26 de 60 segundos

No existía otra duración extendida formal en el repositorio; `stable-swap-v1`
conserva cinco muestras en ocho segundos. Para este preflight se aplicó una
clasificación separada `extended-memory-window-v1`: 31 muestras con sleeps de dos
segundos, 60 s nominales y 74,877383 s reales entre timestamps por el coste de
consultar GPU y Ollama en cada muestra.

La ventana fue `MEMORY_WINDOW_UNSTABLE`. Valores iniciales/finales:

| Contador | Inicial | Final | Delta |
|---|---:|---:|---:|
| `pswpin` | 3.771.180 | 3.771.180 | 0 |
| `pswpout` | 15.870.533 | 15.870.533 | 0 |
| `pgmajfault` | 2.191.874 | 2.192.480 | +606 |
| `pgscan_direct` | 23.703.392 | 25.034.937 | +1.331.545 |
| `pgsteal_direct` | 21.850.393 | 23.165.787 | +1.315.394 |
| `oom_kill` | 0 | 0 | 0 |
| `pgscan_kswapd` | 245.038.601 | 256.707.220 | +11.668.619 |
| `pgsteal_kswapd` | 228.283.205 | 239.943.174 | +11.659.969 |

PSI some/full avg10 alcanzó 15,88. La RAM disponible osciló entre
53.611.757.568 y 108.772.904.960 B, una diferencia de 55.161.147.392 B. La swap
continuó prácticamente llena, pero su ocupación no fue por sí sola criterio de
fallo.

En la muestra 17 apareció un proceso compute ajeno
`/usr/lib/ollama/llama-server`; llegó a 50.590 MiB y permaneció hasta la muestra
31. `ollama ps` pasó a residente/no verificable desde la muestra 24. El proyecto
no inició, detuvo ni modificó esa carga. Fallaron seis condiciones independientes:
actividad de contadores obligatorios, reclaim de kswapd, PSI, estabilidad de RAM,
ausencia de compute y ausencia de modelo Ollama.

Artefacto principal:
`results/generated/dialogue-development-h26-start-v2/extended-memory-window-60s-v1.json`,
SHA-256 `c3ffb328814cbc7559c3a6b187fdca8e89607aac604cf8c14509df2321cf4865`.
No se preparó attempt-002 ni se emitieron autorizaciones.

### Plan operativo de ventana exclusiva H26

Una comprobación read-only posterior observó cero procesos GPU compute,
`ollama ps` vacío, PSI some/full avg10 0 y 108.497.776.640 B de RAM disponible.
La swap seguía prácticamente llena: 17.179.680.768/17.179.865.088 B usados.

El contenedor Ollama continúa activo con política `unless-stopped` y puerto 11434
publicado. Aunque no tenga un modelo residente en este instante, un cliente puede
volver a cargarlo durante el preflight. Por ello el estado instantáneo no acredita
estabilidad y no se repitió otra ventana en esta tarea.

Se propone coordinar una reserva exclusiva de 20 minutos. El responsable debe
garantizar que no habrá peticiones Ollama, cargas GPU ni trabajos intensivos de
memoria. El proyecto no detendrá servicios ni modificará swap. Durante la reserva
se ejecutará primero una única ventana extendida de 60 s; solo un PASS habilita
preparar attempt-002, regenerar hashes/solicitudes y pedir aprobación. El gate
`stable-swap-v1` se repetirá inmediatamente antes de Qwen.

Qwen requiere históricamente 82–89 s de carga y aproximadamente 16,4–16,5 GB de
pico CUDA; CT2L, ejecutado después y no simultáneamente, observó alrededor de
1,7 GB CUDA tras carga. Se reserva margen suficiente para auditoría, ambas cargas,
validación y parada tras pregunta 1. Procedimiento completo:
[Histórico de la ventana controlada H26](VALIDACION_FUNCIONAL_ORDINARIA.md#histórico-de-la-ventana-controlada-h26).

### Ventana reservada H26 v2

El responsable confirmó explícitamente una reserva exclusiva de 20 minutos a las
09:34:55Z, limitada a la auditoría read-only. Las comprobaciones iniciales
mostraron GPU vacía y `ollama ps` sin modelos. Se ejecutó una sola ventana de 31
muestras/60 s nominales; transcurrieron 66,540258 s entre timestamps.

La reserva eliminó la interferencia observada anteriormente: no apareció ningún
proceso compute ni modelo Ollama en las 31 muestras, PSI some/full avg10 permaneció
en 0, la RAM disponible se mantuvo entre 108.609.290.240 y 108.776.062.976 B
(oscilación 166.772.736 B), y los deltas de swap I/O, reclaim directo, reclaim de
kswapd y OOM fueron cero.

La ventana resultó no obstante `MEMORY_WINDOW_UNSTABLE` porque `pgmajfault`
aumentó de 2.193.141 a 2.193.155, delta +14. El protocolo exige delta cero y no
permite ignorar eventos transitorios. No se repitió la auditoría, no se preparó
attempt-002 y no se emitieron autorizaciones.

Artefacto:
`results/generated/dialogue-development-h26-start-v2/extended-memory-window-60s-v2.json`,
SHA-256 `fbde9aa2df65b4bd419a26a078d708e09623a714adf466d46e938e4a484a56f0`.

### Revisión mínima del gate y attempt-002

El responsable aprobó expresamente `stable-swap-v2` para H26. La revisión cambia
solo el tratamiento de `pgmajfault`: continúa registrado con delta y contador
activo, pero no bloquea por sí solo. Permanecen como bloqueos duros, con los mismos
umbrales, swap-in/out, reclaim directo, OOM, PSI, RAM mínima/estable, procesos GPU
ajenos y Ollama residente. `stable-swap-v1` conserva su comportamiento.

La decisión se justifica por la ventana reservada: 14 major faults globales en
66,54 s con cero swap I/O, reclaim directo/kswapd, OOM, PSI, GPU u Ollama; RAM
108,61–108,78 GB y oscilación 0,167 GB. Un fallo mayor global puede proceder de
una lectura normal de páginas de archivo de cualquier proceso y no demuestra por
sí solo presión peligrosa.

Se preparó attempt-002 sin inferencia ni aprobación:

```text
plan_id: dialogue-h26-start-plan-sha256-79e5768880f7bea0867a7aa9d13ed39be9c90d09752d18e9d005be1b1d047344
plan_sha256: f0b2d8e15ebc12f8cc6088fca59ec70333c8146b6e5658637b4c8f78b7969fa7
qwen_request_sha256: 79c0e6b8904fbbc0c31deee41d312128108c7f58077313a87ae6182138fdb15e
ct2l_request_sha256: cbd3808fe7d87f58d2782026b4cc8ff7f353490753b0240ba332e0977ae31e02
```

Ambas solicitudes declaran `PENDING_OPERATOR_AUTHORIZATION`, una carga/llamada,
cero retries, H26/start y `stable-swap-v2`. Treinta tests relevantes pasaron. No
se ejecutaron Qwen, CT2L, VLM o CUDA.

### H26 attempt-002: primera pregunta real

El operador aprobó separadamente Qwen y CT2L. El gate `stable-swap-v2` previo a
Qwen pasó con deltas cero, PSI 0 y 108,72–108,74 GB disponibles. Qwen3-8B realizó
una carga y una llamada, sin retry, y produjo EN0:

> I am at an intersection of narrow streets, surrounded by multi-story
> residential buildings with facades in reddish, yellow, and light tones. In
> front of me, slightly to the left, there is a corner building with a curved
> facade and numerous balconies with black railings. To my right, there is
> another corner building with an orange facade and a shop on the ground floor
> with a large green metal door. Above the shop, there is a black sign with the
> name "La Concha". From the intersection, several streets emerge, with parked
> vehicles alongside the sidewalks and closed commercial premises.

EN0 SHA-256: `ae631a5c60808d96b4ab31e311b5c96f5abb38b02daa3850ad1762822280fd80`.
El artefacto compilado tiene SHA-256
`f243eeb6cb4a2673dec90376effc02a0d8478cf697f89cce1c1c70d2ba6ed3b2`.

El supervisor no pudo leer inicialmente el artefacto porque el contenedor lo
publicó `0600 root:root`. Se cambió únicamente el modo a `0644` mediante un
contenedor offline sin GPU; los bytes no cambiaron y Qwen no se reejecutó. Un
nuevo gate v2 previo a CT2L pasó con todos los deltas a cero.

CT2L realizó una carga y una recuperación exhaustiva sobre 253 candidatos. El
ranking E0 quedó congelado con SHA-256
`00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe`.
DialogueVPR seleccionó:

> Sin cambiar de posición, ¿puedes ver un monumento o elemento histórico?
> Responde sí, no o no puedo comprobarlo.

La sesión queda `awaiting_answer`, sin GT, referencia geográfica o VLM. La página
cegada está en
`results/generated/dialogue-development-h26-start-v3-attempt-002/turn-001/respond.html`.
El resultado canónico del intento es `result.json`. No se ejecutó H27 ni otra
ronda.

### H26 respuesta humana 1 y cierre de trayectoria

El responsable proporcionó literalmente:

> No, no veo ningún monumento o elemento histórico.

El JSON contractual quedó ligado al paquete H26/turno 1, con SHA-256 del literal
`c8e9d83e8cc0c3bcaa9a0f6613d6f443876f5b7ae09a71bf4f5e6ea25ceea4a6`.
`validate_response` confirmó paquete, consulta, turno y hash.

La implementación congelada de `interpret_answer` normaliza a
`no, no veo ningún monumento o elemento histórico`. La negación libre solo se
reconoce si comienza por `no ` sin coma; por ello el resultado observado fue:

```text
kind: ambiguous
informative: false
polarity: null
clarification: null
```

No se alteró el literal ni se ajustó el parser después de observar la respuesta.
No se creó claim, ES1, EN1 o E1 y no se cargaron modelos. El orquestador conservó
E0 y, al volver a seleccionar la familia ya usada `monument`, terminó con
`no_discriminative_question`. H26 queda como trayectoria terminal de una pregunta,
sin evidencia de mejora o empeoramiento geográfico.

Artefactos:

```text
response.json SHA-256: c69592cb11339e6c7bd24d07eb00fa3524520aa63d32aa6fee26006f795222f7
final state SHA-256: 1e1b9aedcd7ef42932db34c57229e2ad4ef2c526c524df59e24409cc975afb8c
```

La siguiente consulta predeclarada es H27. Requiere plan y autorizaciones nuevas;
no se inició en esta tarea.

### Corrección del parser y continuación H26

La causa del cierre prematuro fue una condición de prefijo: `interpret_answer`
reconocía `no `, pero el literal comenzaba `No, `. La corrección mínima acepta
`no` seguido de espacio o coma y mantiene las reglas de incertidumbre con mayor
prioridad. Las regresiones cubren `No`, `No.`, `No, no veo...`, `No veo...` y
`No puedo ver ninguno`, además de preservar como no informativas `No sé`,
`No puedo comprobarlo` y `No se distingue en la imagen`.

Los artefactos históricos no se modificaron. La reproducción CPU desde sesión E0,
pregunta y respuesta congeladas produjo:

```text
kind: partially_informative
polarity: negative
clarification: La persona indica que no puede ver un monumento o elemento histórico desde su posición.
ES1 SHA-256: 301031230e3aa42e65fd77a2c6943322fcc0f4085f05b2f7e2c859eb91e62fa4
```

Se autorizaron una carga/llamada Qwen y una CT2L para la continuación. El gate v2
pasó, pero Qwen EN1 fue rechazado por el validador estructural. No se publicó EN1
ni raw output, no hubo retry y CT2L no se inició. La continuación corregida queda
`BLOCKED_EN1_STRUCTURAL_VALIDATION`; no se ajusta prompt o validador con H26.

Artefactos:

```text
replay-after-answer-1.json SHA-256: a030ae1db5ec325c643b8738c12bd3ec7a5841b1035140c8f9cc0c36786142bf
round-1 plan SHA-256: 271494ad0265161e168dbd98a50b09e0ae9d8741551ef04a49f5f7d558704b5f
```

La cohorte continúa con H27, todavía no iniciado.

### Retoma H26 corregido: EN1, E1 y pregunta 2

Para retomar sin perder evidencia se añadió persistencia fail-closed del raw Qwen.
La nueva llamada produjo un texto semánticamente coherente que terminaba:

> I cannot see a monument or historical element from my position.

El validador lo rechazó inicialmente con `negation_changed`: `NEGATION_EN`
reconocía `no/not/without/never/none`, pero no `cannot`. Se añadió únicamente
`cannot` y una regresión ES/EN. El raw persistido se revalidó sin repetir Qwen y
se publicó EN1 SHA-256
`5e54a018e729e4e76c5521b15917834e1818eafb9d5dc4920b3139fc88f473bb`.

CT2L ejecutó una recuperación exhaustiva sobre 253 candidatos. E1 SHA-256:
`cd5b20b089f3ebbef24021130c85e707c6c0253dd981c75753a526132e076afb`.
DialogueVPR seleccionó la pregunta 2 sobre una iglesia o lugar de culto. La sesión
queda `awaiting_answer`, con dos rondas y una respuesta humana. Interfaz:
`results/generated/dialogue-development-h26-corrected-v1/turn-002/respond.html`.

No se usó GT, referencia geográfica o VLM y no se inició H27. Resultado canónico:
`round-1-execution-v3/result.json`.

### H26 respuesta humana 2

El responsable proporcionó literalmente:

> No, no veo ninguna iglesia ni lugar de culto.

El literal SHA-256 es
`2a65e6247adfc9eac8c516134af05e4ddf95ef8ab1dce6a6ee6875614a04ab2d`.
El contrato usa `answer_kind=negation`; `interpret_answer` produjo
`partially_informative`, polaridad negativa y la aclaración «La persona indica que
no puede ver una iglesia o lugar de culto desde su posición.».

ES2 conserva las aclaraciones válidas en orden cronológico:

1. No puede ver un monumento o elemento histórico.
2. No puede ver una iglesia o lugar de culto.

ES2 SHA-256: `88fe76cee809b4506c2f39db02458ef00b6b2185cb1ebae19b101c0cfd2b3d4e`.
La transición CPU se detuvo antes de EN2. Se prepararon solicitudes nuevas,
todavía pendientes, para una llamada Qwen y una CT2L; no se ejecutaron modelos.

### H26 EN2/E2 y pregunta 3

Qwen generó EN2 en una llamada efectiva y cero retries. EN2 conserva ambas
negaciones y tiene SHA-256
`e5e1a79cbeaaeb198191bd0e669b07bfd1cc63d2c5dc0149755163f39d1f961f`.

El primer worker CT2L cargó el modelo pero rechazó `round=2` antes de retrieval;
no consumió una llamada CT2L. Se corrigió el límite preflight, se regeneró y
aprobó una autorización CT2L-only y se reutilizó EN2 por hash. E2 se obtuvo sobre
253 candidatos, SHA-256
`beb80fe9c603761a855e1f75fa23c95bc35a2fc2dac15bf7a4798836927a5a08`.

DialogueVPR seleccionó la tercera pregunta sobre parque o jardín. La sesión queda
`awaiting_answer` con tres rondas y dos claims negativos. Interfaz cegada:
`results/generated/dialogue-development-h26-corrected-v1/turn-003/respond.html`.
No se utilizó GT/VLM ni se inició H27.

### Cierre H26 y preparación H27

La tercera respuesta humana fue «No, no veo ningún parque ni jardín.», SHA-256
`3bea99575a1562f29bd5fdc91aac0c25dc8658b64db2f17f1a60ed5777ac96f2`.
Se interpretó como negación informativa y añadió el tercer claim `park`.

La implementación intentaba compilar/retrieval antes de comprobar el máximo de
tres preguntas. Se corrigió el orden con una regresión: tras la tercera respuesta
se construye ES3 para trazabilidad y se cierra `max_questions_reached` sin Qwen ni
CT2L. No existen EN3 o E3.

Estado final H26: 3 rondas recuperadas E0–E2, 3 turnos, 3 respuestas y 3 claims
negativos. ES3 SHA-256
`bcb008404c6f1d755c8eec0468c031a46019dd640b4f6e0c9e6f46c50644b69d`;
estado final SHA-256
`4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb`.
No se evalúa geográficamente todavía.

H27 quedó preparado sin inferencia:

```text
plan_id: dialogue-h27-start-plan-sha256-355802a32aeaab1a45d2e0a8df280948000537a22ab91579ad0b68eb41b1d066
plan_sha256: 065e0046d925d679950118c120f93a6f8c9e96386bdf1ef5fe1e5bb479b99072
qwen_request_sha256: 2b6c4f1bdf43e096709c7a6957f28a0e5216799abef16aa72989d9854262dea4
ct2l_request_sha256: b992a7a6f162b53004de0fa08ff5b7d8d75ff8b269d1f8386a551935993ec19f
```

## F4.1b-B: galería visual OSM de Madrid

### Objetivo y resultado

Generar una galería pequeña de imágenes cartográficas reales para nueve
candidatos F1 de 50 m, sin cargar CrossText2Loc, calcular embeddings ni ejecutar
retrieval. La ejecución terminó el 15 de octubre de 2026 con nueve PNG válidos
y un bundle content-addressed:

```text
f4-madrid-visual-sha256-40ed367c74e29ab271308f1f2df0349b1fc423d8e64ba7dc19da60d7d40be915
```

### Entorno y entradas

- Equipo: Lenovo ThinkStation PGX, Linux ARM64.
- Imagen efectiva: `sha256:70e20b64458b562342c9c9534151e7a6bf7dceffba23326bbda87cbc42f4d5b7`.
- Mapnik 3.1.0; osm2pgsql 1.11.0; PostgreSQL 16.15; PostGIS 3.4.2.
- CartoCSS 1.2.0; Pillow 10.2.0.
- OpenStreetMap Carto v5.9.0, commit
  `491bd4a4675a94f3950ff45843d0c4696d8ae420`.
- Fuente: Geofabrik `madrid-261014.osm.pbf`, 85.306.514 bytes.
- Fuente SHA-256:
  `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8`.
- Datos OSM: ODbL 1.0; estilo OSM Carto: CC0 1.0.

El estilo aplica el parche versionado de fallback emoji porque las faces
monocromas históricas `Noto Emoji Regular/Bold` ya no estaban disponibles en el
endpoint upstream. La sustitución por Noto Symbols está registrada y mantiene
el perfil como `experimental_unconfirmed`.

### Parámetros y comandos

- EPSG:3857, norte arriba, zoom 18.
- Crop nativo 256 x 256 centrado con precisión subpíxel.
- Footprint: 152,87405657035252 m proyectados por lado.
- Resize bicúbico a PNG RGB 512 x 512.

```bash
bash fases/03_catalogo/Renderizado/scripts/acquire_f4_render_inputs.sh
docker build --platform linux/arm64 \
  -f docker/f4-osm-carto-arm64/Dockerfile \
  -t tfg-f4-osm-carto-arm64:ubuntu24.04 .
bash scripts/run_f4_osm_render.sh
./.venv-geo/bin/python -m fases.03_catalogo.Renderizado.scripts.validate_f4_visual_bundle \
  --bundle data/processed/visual/f4-madrid-visual-sha256-40ed367c74e29ab271308f1f2df0349b1fc423d8e64ba7dc19da60d7d40be915
```

### Validación y límites

- 9/9 candidatos con estado `generated`.
- Todos los ficheros son PNG RGB 512 x 512, completamente decodificables y no
  uniformes.
- SHA-256 central (`R0008_C0008`):
  `3043d9982aa62a80cc9aae99006b61d8693843f88eb26fd7a03c884196034667`.
- Una segunda ejecución completa produjo el mismo ID y el publicador comprobó
  igualdad byte a byte del árbol.
- No se usó GPU, checkpoint, descripción textual ni ground truth.
- No se obtuvieron métricas de recuperación.
- D007 continúa abierta: la escala, el estilo y la generación exactos del
  entrenamiento original no están confirmados.
- La base Ubuntu está fijada por digest, pero APT resuelve paquetes al construir;
  una reconstrucción con otro ID deberá validarse como otro entorno.

## F4.1c: embeddings y retrieval exhaustivo de nueve candidatos

### Objetivo y entorno

Comprobar el recorrido completo texto-imagen con el checkpoint congelado, sin
entrenamiento, fine-tuning, preselección geográfica ni ground truth. Se utilizó
la NVIDIA GB10 mediante la imagen ARM64:

```text
sha256:4306f8b8596461c3e08ca3b809e370e4de0dbc978715c95b4421ab37ab70a2c4
```

Checkpoint y pesos base:

```text
checkpoint sha256: d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d
OpenAI CLIP sha256: 3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02
```

Entorno observado: Python 3.12.3, PyTorch
`2.11.0a0+eb65b36914.nv26.02`, torchvision
`0.25.0a0+1e53952f.nv26.02.44259020`, CUDA 13.1 e inferencia FP32.

### Artefacto offline

```text
f4-madrid-embeddings-sha256-9d721b9893e004b39a238c1b1e40ece8f865964e4555c82d2732ba9b066709eb
```

- Matriz: `(9, 768)`, `float32`, C-contiguous, little-endian.
- Valores finitos; normas de fila entre `0,99999994` y `1,0`.
- SHA-256 NPY:
  `19284f67dac2e3efa6e4e4ca212592ccce6db5e4a1d8bb5a3a5634c0fe54a223`.
- SHA-256 JSONL de filas:
  `6cdc68c6d5d33574d267fac1d805bc5650b56d954b503b46fd3185aa47bd7b44`.
- SHA-256 del `utils.py` de CVG-Text realmente importado:
  `18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597`.

### Consultas de desarrollo observadas

| Query | Top-1 | Score coseno |
|---|---|---:|
| `madrid-dev-es-001`: «Una plaza urbana rodeada de edificios y calles estrechas» | `...R0008_C0004` | 0,24788210 |
| `madrid-dev-en-001`: “A dense city block with narrow streets and many buildings” | `...R0008_C0004` | 0,18201816 |
| `madrid-dev-es-002`: «Veo una avenida amplia cerca de una zona verde» | `...R0004_C0008` | 0,23069473 |

Los JSON completos permanecen bajo `results/generated/f4/`, fuera de Git. La
consulta `madrid-dev-es-001` se repitió con los embeddings persistidos y produjo
el mismo ranking, scores y coordenadas; solo cambió la telemetría temporal.

Estos resultados demuestran ejecución y reutilización del índice exacto, no
acierto geográfico ni generalización. No existe ground truth para estas frases y
los scores no son probabilidades. D007, D013 y D016 permanecen abiertas.

## F4.2: galería completa F1 de 50 m

### Artefactos y ejecución

- Selección: `f4-full-50m-gallery-v1`, 253 candidatos en orden del manifest F1.
- Cobertura Geofabrik previa: 253 cubiertos, 0 sin cobertura.
- Bundle visual:
  `f4-madrid-visual-sha256-15310268e0fed30180085c7ec1f14fce696c4ba94e83bf9727970451cc82f564`.
- Manifest visual SHA-256:
  `a31724ab8a5f8f9beb30f81fe50a36489214f898ec25ac8ad93f839871b90996`.
- Imágenes: 253 PNG válidos, 52.222.622 bytes en total.
- Render limpio: 253 renders, 0 hits, 355,39 s.
- Reanudación: 0 renders, 253 hits, mismo ID, 164,67 s.
- Bundle de embeddings:
  `f4-madrid-embeddings-sha256-199dae0e3eb38b206004557f20fae0ef98f620621458fc64c2dfa3f7ef7f84c1`.
- Matriz: `(253, 768)`, `float32`, normalizada L2, 777.344 bytes.
- Extracción GPU observada: 16,52 s.

Las tres consultas se redactaron como sondas cualitativas en inglés; no se
derivan de un dataset con coordenada verdadera y no constituyen evaluación.

| Query | Top-1 | Score coseno | Coordenada WGS84 |
|---|---|---:|---|
| `A large urban square surrounded by buildings and narrow streets` | `...R0013_C0012` | 0,21134724 | 40,4180647717; -3,7016966714 |
| `A broad avenue next to a green park` | `...R0012_C0013` | 0,20875248 | 40,4176179232; -3,7011026735 |
| `A dense block with a major road intersection and many buildings` | `...R0002_C0003` | 0,21027139 | 40,4130778027; -3,7069487074 |

Los JSON canónicos permanecen fuera de Git en
`results/generated/f4/madrid-f42-final-en-001.json`,
`madrid-f42-final-en-002.json` y `madrid-f42-final-en-003.json`. Todos
referencian el bundle final `199dae0e...`, declaran `gallery_count: 253`,
`ranking_method: exhaustive_cosine` y el mismo checkpoint. El archivo
`madrid-f42-final-en-001-repeat.json` repite la primera consulta y conserva el
mismo ranking y scores. Las puntuaciones no son probabilidades ni prueban que el
candidato sea geográficamente correcto. D007, D013 y D016 permanecen abiertas.

## F4.3: infraestructura de evaluación

El borrador `madrid-f43-draft-v1` contiene tres sondas técnicas de F4.2 en la
partición `development`. Ninguna tiene coordenada de referencia verificada:

```text
consultas: 3
rankings reales disponibles: 3
referencias validadas: 0
referencias evaluables: 0
metrics_available: false
```

El evaluador produjo localmente:

```text
f4-madrid-evaluation-sha256-627b2b29155d2762b096771f895aaaaa5af88f298353c3babfd75d271eca7b79
```

Los tres rankings Top-5 quedan fijados por SHA-256, pero ninguno está preparado
para Recall@10. Recall@1/5/10, errores y GeoRecall permanecen `null`; no se
transformó ausencia de datos en ceros. Las pruebas sintéticas cubren posiciones exactas 1, 5 y 10,
ausencia de Top-K, Haversine, huecos F1, bordes, referencias pendientes y
contaminación entre particiones. Sus resultados validan software y no son
rendimiento de CrossText2Loc.

## F4.4: galería 25 m y comparación con 50 m

### Galería y embeddings

```text
selección: f4-full-25m-gallery-v1
candidatos: 1.115
visual: f4-madrid-visual-sha256-ebe6c91b8ed5600d65c3021a53c768d6e65545777efda92d7b171f705a0d42e9
embeddings: f4-madrid-embeddings-sha256-2874609b95005b65823ce6efb5b7888b9d1500b7ec2f6ba301dfc3083cb56c2a
```

- 1.115/1.115 footprints cubiertos y PNG validados.
- 231.485.372 bytes de PNG.
- Render limpio: 989,67 s; 1.115 renders y 0 hits.
- Repetición: 170,58 s; 0 renders y 1.115 hits.
- Embeddings: `(1115, 768)`, `float32`, finitos y L2.
- Generación GPU: 46,88 s; repetición con el mismo ID.

### Top-10 comparativo

| Consulta | Top-1 25 m | Score | Top-1 50 m | Score | Distancia entre Top-1 |
|---|---|---:|---|---:|---:|
| Plaza urbana y calles estrechas | `...R0027_C0026` | 0,21502331 | `...R0013_C0012` | 0,21134724 | 39,46 m |
| Avenida amplia junto a parque | `...R0012_C0028` | 0,20504767 | `...R0012_C0013` | 0,20875248 | 315,27 m |
| Bloque denso e intersección principal | `...R0004_C0007` | 0,19638419 | `...R0002_C0003` | 0,21027139 | 17,67 m |

Los ranking sets son `e83d1f82...` para 25 m y `d803e6f3...` para 50 m. Las
ejecuciones F4.3 son `4d9b2494...` y `0c947675...`, respectivamente, ambas con
tres Top-10 listos y cero referencias validadas. La comparación técnica es
`1fc6e96d...`. Ambas ramas usan los mismos textos,
checkpoint, encoder y perfil visual, pero galerías de tamaños distintos. F4.3
acepta los dos Top-10 y registra cero referencias validadas; por tanto Recall,
GeoRecall y errores empíricos continúan no disponibles. No se infiere mejora o
empeoramiento a partir de estos tres ejemplos.

## F4.5: estabilidad lingüística controlada

El query set `0f202067...` contiene tres anchors y 24 variantes técnicas:
paráfrasis, sinónimos, expansión, acortamiento, eliminación, ambigüedad,
contradicción y traducción al español. Se ejecutaron 27 Top-10 sobre cada
galería, sin ground truth.

```text
ranking set 50 m: 2f400901...
ranking set 25 m: 6d3bd2f0...
informe 50 m: 2421b0fc...
informe 25 m: 923677b8...
```

| Galería | Relación | n | Top-1 igual | Jaccard@10 | Distancia de salida Top-1 |
|---|---|---:|---:|---:|---:|
| 50 m | Equivalencia aproximada | 12 | 0,167 | 0,184 | 314,9 m |
| 50 m | Pérdida de información | 9 | 0,000 | 0,067 | 387,6 m |
| 50 m | Cambio semántico | 3 | 0,333 | 0,578 | 192,5 m |
| 25 m | Equivalencia aproximada | 12 | 0,000 | 0,085 | 434,5 m |
| 25 m | Pérdida de información | 9 | 0,000 | 0,006 | 484,6 m |
| 25 m | Cambio semántico | 3 | 0,667 | 0,356 | 37,2 m |

Las tres traducciones ES no conservaron Top-1. Su Jaccard@10 medio fue 0,055 en
50 m y 0,000 en 25 m. Esto no mide precisión del español: son tres sondas
controladas, sin ubicación verdadera y con checkpoint de Nueva York.

Los batches tardaron 8,29 s en 50 m y 10,28 s en 25 m, incluida una carga de
modelo por galería. `geographic_accuracy_available` permanece `false`.

## F4.6: runtime residente para el MVP

La prueba real cargó una instancia FP32 del checkpoint y ambas galerías dentro
del mismo proceso. La primera petición Top-10 multigalería codificó el texto una
vez y produjo exactamente los mismos candidatos y scores que F4.4.

```text
inicialización: 5.571,25 ms
primera consulta multigalería: 154,19 ms
CUDA asignada tras carga: 1.712.462.336 B
CUDA reservada tras carga: 1.772.093.440 B
pico de primera consulta tras reset post-carga, asignado: 1.741.103.104 B
pico de primera consulta tras reset post-carga, reservado: 1.803.550.720 B
```

Se confirmó repetición idéntica, tres codificaciones para tres peticiones
multigalería, consulta en español, dos matrices residentes y rechazo después de
cerrar el runtime. El informe local `results/generated/f4/f46-smoke-final.json`
permanece fuera de Git. Estas medidas no son un SLA ni métricas de precisión.

## MVP.1: smoke HTTP interno

La API FastAPI se ejecutó en la imagen ARM64/CUDA con un único worker Uvicorn.
El puerto 8000 estaba ocupado por un servicio ajeno y se utilizó temporalmente
`127.0.0.1:18000`, sin detenerlo.

El smoke de pila automatizado verificó un único proceso Uvicorn, liveness,
readiness, capabilities, consultas Top-10 de ambas galerías, multigalería,
repetición, paridad con F4.4, request ID y errores 422/404. La primera consulta
multigalería tardó 149,43 ms. SIGTERM cerró el lifespan y no quedó contenedor
residual.

## MVP.2: integración frontend real

Se ejecutó Vite en `127.0.0.1:5173` con proxy hacia MVP.1 en el puerto temporal
18000. Una petición española enviada por `/api/v1/retrievals` devolvió cinco
candidatos reales de 50 m; otra devolvió Top-3 de 25 m y su repetición produjo
exactamente los mismos candidatos y scores. La API mantuvo un único proceso
Uvicorn y ambos servicios se detuvieron sin residuos.

Los tests Node y la build Vite pasaron. El browser-check con API fake y Leaflet
no pudo ejecutarse porque la PGX no dispone de Chrome/Chromium ni `CHROME_PATH`;
no se presenta como validación visual superada.

## MVP.3: despliegue integrado y browser-check ARM64

El 19 de octubre de 2026 se desplegó la aplicación mediante
`compose.mvp.yaml`. Nginx sirvió la build estática y redirigió `/api` a FastAPI
en la red Compose; solo el frontend se publicó en loopback. La imagen API
`crosstext2loc-gb10:ngc26.02` cargó un único runtime y Uvicorn ejecutó un worker.

```bash
MVP_HTTP_PORT=18080 fases/04_integracion_ia/Backend/scripts/smoke_mvp3_stack.sh
```

El smoke verificó healthchecks, mismo origen, errores 422/404, repetibilidad,
shutdown y ausencia de contenedores residuales. Chromium 155 se instaló dentro
de una imagen Debian ARM64 aislada, sin modificar el sistema operativo host.
Pasaron tanto la prueba visual con API simulada como el recorrido real:

```text
Chromium → Nginx → FastAPI → CrossText2Loc GB10 → Top-K → Leaflet
```

Resultados técnicos de la consulta española utilizada por el smoke:

| Galería | K | Top-1 | Score coseno |
|---|---:|---|---:|
| 50 m | 5 | `...S050_L050_R0013_C0009` | 0,2834689915 |
| 25 m | 3 | `...S025_L025_R0019_C0013` | 0,2912742496 |

La repetición conservó exactamente IDs, orden, scores y coordenadas. Esto
demuestra integración y determinismo, no precisión geográfica: la consulta no
dispone de una posición real validada. El informe local se conserva en
`results/generated/mvp3/stack-smoke.json`, fuera de Git. La operación completa
se documenta en [MVP.md](MVP.md).

El check HTTP bilingüe histórico reutilizó los tres pares inglés-español de
F4.5 sobre ambas galerías. Las 12 peticiones finalizaron y ninguna de las seis
comparaciones conservó Top-1. El solapamiento Top-10 fue 0 en cuatro casos, 1 en
parque/50 m y 2 en intersección/50 m. El informe local
`results/generated/mvp3/bilingual-check.json` registra estabilidad de salida,
no accuracy ni superioridad de un idioma. Procedimiento e interpretación:
[PHASE4_LINGUISTIC_ROBUSTNESS.md](../fases/05_experimentos/Qwen/README.md#hist-phase4-linguistic-robustness).

## F5.1: contrato y plantilla de variantes textuales

F5.1 añadió un sidecar content-addressed ligado al dataset F4.3 para registrar
topónimos, orientación opcional y cuatro variantes textuales. La ejecución de
validación utilizó:

```bash
.venv-geo/bin/python -m fases.05_experimentos.Qwen.Analisis.validate_f5_textual_variants \
  --dataset fases/05_experimentos/Qwen/config/madrid_f51_textual_variants_template.json \
  --source-query-dataset config/madrid_f43_query_dataset_draft.json
```

Resultado observado de la plantilla:

```text
observaciones F5.1: 0
ground truths validados: 0
comparaciones emparejadas listas: 0
precision_metrics_available: false
osm_preselection_status: standby_pending_tutor_decision
```

Esto valida contrato, identidad, referencia F4.3 y herramientas; no constituye
un dataset recogido, no ejecuta CrossText2Loc y no aporta métricas. No se
generaron traducciones ni descripciones cartográficas artificiales.

La suite específica F5.1 completó 14 tests y la regresión Python completa 308
tests. También pasaron el JSON Schema Draft 2020-12, el CLI de plantilla, los 8
tests Node y la build Vite. Checkpoint y manifests de embeddings conservaron sus
hashes. El MVP alcanzó readiness sin cambios de API, runtime o Compose.

## F5.2: transformación textual y comparación exploratoria

La inspección inicial no encontró un snapshot Hugging Face de `Qwen/Qwen3-8B`.
Se observaron modelos distintos (`Qwen3.8-27B`, Qwen2.5-7B-AWQ y un artefacto
Ollama `qwen3.8`), que no se usaron como sustitutos. En ese incremento inicial no
se descargaron pesos ni se ejecutó inferencia Qwen real; F5.2b, documentada a
continuación, resolvió posteriormente ese bloqueo con autorización expresa.

La ficha pública consultada declaró revisión
`b968826d9c46dd6066d109eabc6255188de91218`, 8,2B parámetros, licencia
Apache-2.0 y soporte non-thinking. Estos metadatos no sustituyen los hashes del
snapshot que finalmente se autorice.

El smoke técnico se ejecutó con dobles deterministas:

```bash
# Comando original en la revisión 76a29c0f
.venv-geo/bin/python scripts/smoke_f52_fake.py
```

Resultado:

```text
technical_fake_only: true
real_qwen_inference: false
rankings independientes: 8
comparaciones emparejadas: 6
geographic_accuracy_available: false
```

El smoke valida prompts, placeholders, artefactos, rankings inyectados y métricas
descriptivas. No valida Qwen, CrossText2Loc real ni precisión geográfica.

Desde el 15 de diciembre, los controles de cuatro variantes sobre dos galerías y diez extracciones se reproducen con los [tests de transformación](../fases/04_integracion_ia/Qwen/tests/test_phase5_text_transform.py) y [extracción](../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_phase5_geographic_extraction.py). La primera prueba reutiliza el recuperador sintético de la suite y verifica ocho rankings y seis comparaciones. Las diez estructuras extraídas y sus validaciones se cotejaron con el programa histórico. Los dos lanzadores originales están en el commit `76a29c0f44285443eac47ca37a58c8c9b7d54c79`.

La suite F5.2 completó 11 tests específicos y la regresión Python completa 319
tests. También pasaron los tres JSON Schema F5, los 8 tests Node, la build Vite y
readiness del MVP. Checkpoint y manifests de embeddings conservaron sus hashes.

## F5.2b: Qwen3-8B real en PGX GB10

Se descargó exclusivamente `Qwen/Qwen3-8B` en la revisión
`b968826d9c46dd6066d109eabc6255188de91218` fuera de Git. Los cinco shards BF16
suman 16.381.470.720 bytes y sus SHA-256 coinciden con los OIDs publicados.

Dos ejecuciones completas en GB10 produjeron 18/18 textos y hashes idénticos. Los
tiempos de carga fueron 82,04 s y 89,28 s; la generación media fue 1,27 s por
variante y el pico CUDA asignado 16.425.854.976 B. Tras cerrar, la memoria CUDA
asignada quedó en 8.519.680 B y la reservada en 20.971.520 B.

Una revisión humana explícita aprobó las 18 variantes técnicas. CrossText2Loc
generó 48 rankings Top-10 y 36 comparaciones emparejadas sobre ambas galerías.
El informe declara `geographic_accuracy_available: false`; no se calculó Recall
ni error geográfico. Los artefactos completos permanecen en
`results/generated/f5/f52/`, fuera de Git. Véase
[PHASE5_TEXT_TRANSFORMATION.md](../fases/04_integracion_ia/Qwen/README.md#04-integracion-ia-phase5_text_transformation).

## F5.3: extracción geográfica estructurada real

Se implementaron schemas, extractor desacoplado, parser JSON, validación de
evidencia/semántica, provenance, identidad y comparación entre variantes. El
smoke fake cubrió diez casos y produjo 10/10 extracciones válidas.

Qwen3-8B real se ejecutó en tres campañas de diez sondas técnicas sin ground
truth. La campaña inicial produjo 1/10 válida; el reintento explícito 0/10; y el
prompt con mapa índice-caracter 0/10. Los errores principales fueron spans
incorrectos, formato de negaciones/ambigüedades, referencias inexistentes y
frames incompatibles. No se repararon salidas ni se relajó el contrato.

Una muestra se repitió dos veces: raw JSON y SHA-256 idénticos, pero ambas salidas
fueron rechazadas. La inferencia es reproducible para esa muestra, aunque la
calidad contractual sigue siendo insuficiente. Accuracy permanece no disponible.
Detalles: [PHASE5_GEOGRAPHIC_EXTRACTION.md](../fases/04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md#04-integracion-ia-phase5_geographic_extraction).

## F5.3b: generación guiada y variante inglesa cartográfica

Se diagnosticaron de forma reproducible las tres campañas F5.3 históricas. Sus
30 records acumularon 16 issues estructurales y 42 semánticos; 39 fueron spans
incorrectos. Los artefactos históricos se conservaron sin cambios.

Se compararon tres estrategias reales con `Qwen/Qwen3-8B`, revisión
`b968826d9c46dd6066d109eabc6255188de91218`, un intento, 512 tokens, seed 0 y
non-thinking:

| Estrategia | JSON válido | Estructura válida | Contrato final | Media por caso |
|---|---:|---:|---:|---:|
| Baseline F5.3 | 10/10 | 6/10 | 1/10 | 15.881,92 ms |
| Evidencia literal y offset determinista | 10/10 | 5/10 | 4/10 | 11.575,19 ms |
| LM Format Enforcer 0.11.3 + evidencia literal | 8/10 | 6/10 | 5/10 | 18.493,57 ms |

Dos salidas guiadas quedaron truncadas al alcanzar 512 tokens. Persistieron
errores semánticos y de referencias; la integración automática continúa
bloqueada.

El contrato textual v2 añadió `en_cartographic` sin modificar v1. CrossText2Loc
produjo 60 rankings Top-10. `en_cartographic` obtuvo acuerdo Top-1 0,000,
Jaccard@10 0,079 y distancia Top-1 media 328,2 m frente a `es_original`. Son
métricas de estabilidad sin ground truth. La extracción guiada sobre las cinco
variantes produjo 15/30 records válidos, 3/6 para cada tipo; no se observó ventaja
de `en_cartographic`. El resumen permanece fuera de Git en
`results/generated/f5/f53b/`.

## F5.4: auditoría de Ground Truth y plantilla

La auditoría de F4.3/F5 no encontró observaciones `human_in_situ` ni referencias
geográficas `validated`. Los únicos textos disponibles son tres sondas técnicas
F4.3 y fixtures de desarrollo sin GT. No se ejecutó una evaluación de precisión
ni se publicaron Recall/error de Madrid.

Se materializó la plantilla F5.4 contra los catálogos reales:

```bash
.venv-geo/bin/python -m fases.05_experimentos.CT2L.scripts.prepare_f54_ground_truth_template \
  --output results/generated/f5/f54/ground-truth-template.json
```

Resultado:

```text
observation_count: 0
validated_count: 0
pending_count: 0
geographic_evaluation_ready: false
```

El artefacto permanece fuera de Git. Los manifests auditados contienen 1.115
candidatos de 25 m y 253 de 50 m. La infraestructura y métricas se verificaron
con fixtures sintéticos identificados exclusivamente como tests de software.
Procedimiento: [PHASE5_GEOGRAPHIC_EVALUATION.md](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md).

## F5.5: snapshot Panoramax y cola piloto — vía sustituida

Se consultó el catálogo federado Panoramax sobre D004 y se congelaron los bytes
reales de la respuesta:

> Registro histórico: F5.6 eliminó el script de adquisición y esta orden ya no
> forma parte del flujo activo reproducible desde `main`.

El procedimiento quedó fijado en el commit histórico `ec1f4ae`; F5.6 retiró el
script de adquisición del flujo activo.

Resultado:

```text
items: 10
colecciones: 2
thumbnails descargados: 5
pending: 5
approved: 0
rejected: 0
```

Asignación geométrica: 25 m produjo 6 `accuracy_insufficient` y 4
`accuracy_unavailable`; 50 m produjo 1 `assigned`, 3
`accuracy_insufficient`, 2 `outside_catalog_coverage` y 4
`accuracy_unavailable`. No se ejecutó CrossText2Loc ni se generaron descripciones
o variantes. El snapshot de 456 KiB y la galería HTML permanecen fuera de Git.
El snapshot válido es
`f55-panoramax-inventory-sha256-0664a7bdcb06c84d46dc81b03f8ea9f468da2bab7ac695b3f7b9ce523ca19e89`,
con raw SHA-256
`67882b891ac6a6523ea93ba1d8a3e99a047b4cbf7a4c6354a87483b7187b2d1a`.
Un intento anterior quedó invalidado por identidad tras detectar aliasing y no se
usa como resultado.
La migración y las limitaciones vigentes se documentan en
[PHASE56_STREETVIEW_DOCUMENTARY.md](../fases/05_experimentos/Evaluacion_humana/PHASE56_STREETVIEW_DOCUMENTARY.md).

## F5.5b: revisión visual y cola complementaria — vía sustituida

La revisión manual comunicada por el responsable se materializó en un contrato
Panoramax v2 sin modificar la aprobación GT:

> Registro histórico: los contratos y scripts Panoramax fueron retirados del
> flujo activo por D073; no ejecutar esta vía en nuevas campañas.

```text
suitable: 1
limited: 2
unsuitable: 2
GT pending: 5
GT approved: 0
GT rejected: 0
```

La única imagen `suitable` conserva una descripción española propuesta pendiente
de revisión final y asignaciones `accuracy_insufficient` en 25 m/50 m. Una imagen
`unsuitable` tiene celda 50 m `assigned`, demostrando que calidad visual y
asignación geométrica son dimensiones independientes.

Los cinco items restantes se publicaron como segunda cola, con cinco thumbnails
y estado visual/GT `pending`. Ninguno mejora automáticamente la cobertura exacta:
tres tienen precisión declarada pero asignaciones insuficientes o fuera de
cobertura y dos no declaran precisión. Los artefactos permanecen fuera de Git en
`results/generated/f5/f55b/`. El procedimiento histórico está en `85fd35b`; la
vía vigente se documenta en
[PHASE56_STREETVIEW_DOCUMENTARY.md](../fases/05_experimentos/Evaluacion_humana/PHASE56_STREETVIEW_DOCUMENTARY.md).

## F5.5c: benchmark `synthetic_osm`

La segunda cola Panoramax quedó revisada con 1 `suitable`, 3 `limited` y 1
`unsuitable`. El total de diez imágenes es 2/5/3 respectivamente; los diez GT
siguen `pending` y no se importaron a F5.4.

F5.6 retiró posteriormente Panoramax del flujo activo; estos resultados se
conservan solo como historial experimental.

Se materializó un benchmark OSM separado:

```bash
.venv-geo/bin/python -m fases.05_experimentos.Evaluacion_humana.Analisis.build_f55c_synthetic_osm_benchmark \
  --count 40 --seed 55 --minimum-spacing-m 70 \
  --output-root results/generated/f5/f55c-final
```

Resultado:

```text
observaciones: 35
development: 24
evaluation: 11
bloques espaciales: 23
separación mínima: 70,69 m
media de entidades/relaciones: 3,77
review pending: 35
```

Las 35 posiciones están `assigned` en 25 m y 50 m por construcción sintética.
Las evidencias se revalidaron contra F3. Se solicitaron 40, pero con 80 m solo se
obtuvieron 25; se adoptó 70 m, el mayor umbral ensayado que superó el mínimo de
30. No se rellenó la muestra. Benchmark final:
`f55c-synthetic-osm-sha256-bf7aea13116cda8e027343535f0a6d2de3bd6582aa09c6a65d1f14e9b24873c2`.

Esta era la situación al congelar el benchmark. Posteriormente se ejecutó una
campaña exploratoria separada, sin aprobar las 35 observaciones: Qwen3-8B generó
140/140 derivados, la auditoría admitió 175/175 textos y CrossText2Loc produjo
350/350 rankings exhaustivos. El resultado
`f55c-exploratory-evaluation-sha256-ad492e0d6d33e1edd1db092303470aff59685de600d71fb6eb8f2bf2e22b2fe8`
declara `synthetic_osm`, `real_ground_truth=false`, cero casos oficiales y no se
agrega con F5.4 o F5.7. Detalles y métricas:
[PHASE5_SYNTHETIC_OSM_BENCHMARK.md](../fases/05_experimentos/Verificador_OSM/README.md#hist-phase5-synthetic-osm-benchmark).

## F5.6: Street View documental local

Se verificaron inicialmente cinco PNG locales. SV-02 se confirmó fuera de D004 y
de ambas coberturas, por lo que se retiró del dataset activo y se eliminó su PNG;
URL, panorama y coordenadas permanecen como `SV-EXCLUDED-01`. Las antiguas
SV-03/04/05 se renumeraron de forma continua a SV-02/03/04 conservando IDs
históricos. Se materializó:

```text
f56-streetview-documentary-sha256-575695ca55793d6077f9a464cfb53b61366871c7e721d9b0a3fe60e3d253be9a
```

Resultado:

```text
observaciones: 4
dentro de D004 por coordenada de enlace: 4
excluidas antes del dataset: 1 (SV-02)
descripciones formalmente revisadas: 0
Recall exacto elegible: 0
variantes generadas: 0
rankings: 0
```

SV-01/03/04/05 tienen asignación puntual `assigned` en ambas galerías, pero la
incertidumbre posicional es desconocida; no se presenta como celda GT validada.
SV-02 excedía D004 en 16,22 m, la cobertura 25 m en 29,29 m y la cobertura
50 m en 54,33 m. No se ejecutaron Qwen ni CrossText2Loc. Procedimiento:
[PHASE56_STREETVIEW_DOCUMENTARY.md](../fases/05_experimentos/Evaluacion_humana/PHASE56_STREETVIEW_DOCUMENTARY.md).

Tras completar F5.9 H01–H10 se retiraron las cuatro capturas PNG locales y el
HTML de revisión que dependía de ellas. No participan en H01–H10 ni eran
necesarias para reproducir los rankings ya congelados. Se conservan el dataset
F5.6, hashes, URLs, panorama IDs, asignaciones y artefactos F5.7 para interpretar
los resultados históricos sin afirmar que las imágenes continúan disponibles.

## F5.7: Qwen y evaluación aproximada Street View

Se adaptó el dataset F5.6 canónico `575695ca...` a F4.3/F5 v2 sin incluir
coordenadas en las entradas. Qwen3-8B real, revisión `b968826d...`, produjo 16/16
derivados; los controles automáticos admitieron las 20 variantes. CrossText2Loc
con pesos congelados generó 40/40 Top-10 sobre las galerías 25 m y 50 m.

El Recall@1/5/10 de celda aproximada fue 0 en todas las combinaciones. El
GeoRecall@10 a 100 m estuvo entre 0,50 y 0,75, y el error Top-1 medio entre
276,43 m y 420,02 m. Son cuatro coordenadas de enlace con incertidumbre
desconocida, no métricas oficiales F5.4 ni evidencia de superioridad. Detalles:
[PHASE57_EXPERIMENTAL_EVALUATION.md](../fases/05_experimentos/CT2L/README.md#hist-phase57-experimental-evaluation).

Una segunda ejecución CrossText2Loc conservó Top-10 y scores idénticos y añadió
latencias por fila. La mediana de retrieval quedó entre 6,37 y 8,13 ms; la media
de `es_original` incluye calentamiento inicial. El informe final con manifest v2
está en `results/generated/f5/f57-final-v3/`.

## F5.9: H01/H02 con referencias Street View

Se materializaron dos descripciones humanas, sus traducciones inglesas aportadas
por el responsable y ocho transformaciones Qwen3-8B reales. Marcador y panorama
se conservaron por separado; el panorama se utilizó como referencia experimental
de incertidumbre desconocida y nunca entró en Qwen o retrieval.

Ambas coordenadas están dentro de D004. H01 queda fuera de la cobertura efectiva
de las celdas completas en ambas galerías, por lo que solo admite Haversine y
GeoRecall. H02 queda `assigned` en 25 m y 50 m. CrossText2Loc produjo 24/24
rankings para seis controles por caso y dos galerías.

El inglés humano mejoró H01, pero empeoró H02 frente al español. Qwen reprodujo
solo parte de esas tendencias y no mostró una mejora inglesa consistente. La
evaluación se identifica como
`f59-exploratory-evaluation-sha256-3dabf819cfa2ba78e3b8b859683c4e70d060a462f888addf3178261d15a5e8ac`.
Detalles: [PHASE59_HUMAN_STREETVIEW_EXPERIMENT.md](../fases/05_experimentos/Evaluacion_humana/README.md).

La ampliación H03–H10 añadió ocho descripciones orientadas, 32 transformaciones
Qwen y 80 rankings. Todas las relaciones y los nombres protegidos superaron la
auditoría; la traducción convencional modificó un nombre, registrado aparte. En
el agregado común H01–H10, `es_original` lideró o empató GeoRecall@10 a 50 m en
ambas galerías. Las variantes inglesas alcanzaron 0,60 a 100 m solo en la galería
de 50 m y empeoraron en 25 m. No se seleccionó variante definitiva.

## F5.10: consolidación post hoc

Sin ejecutar modelos se recalcularon métricas H03–H10 y H01–H10 desde candidatas
individuales, incluyendo numeradores, denominadores, GeoRecall@1, Recall@1,
rangos y transiciones pareadas. La auditoría detectó que SV-02/H10 reutilizan el
mismo panorama y que SV-03/H03 pertenecen al mismo entorno inmediato; F5.7 no se
trata como muestra independiente.

`es_original` lideró o empató GeoRecall@10 a 50 m. `en_cartographic` quedó como
candidata Qwen para una futura validación, no como default aprobado. Resultado:
`f510-consolidation-sha256-c4be6f6577be7403f419396a8f1953d25315a6afb3945a049c2d2ff9c4e81a22`.
Detalles: [PHASE510_METRIC_CONSOLIDATION.md](../fases/06_analisis_documentacion/Metricas/README.md#05-experimentos-phase510_metric_consolidation).

## Evaluación independiente H11–H25

Se congelaron 15 descripciones humanas nuevas con reparto aleatorio 5/5/5 en
sencilla, intermedia y compleja. H16 se identificó como fotografía interior. Las
15 referencias están dentro de D004 y asignadas en ambas galerías, sin
solapamientos ≤25 m ni panoramas repetidos respecto de F5.7/H01–H10.

Qwen produjo 15/15 `en_cartographic` y CrossText2Loc generó 60/60 rankings. En
exteriores, GeoRecall@10 a 50 m pasó de 3/14 a 5/14 en 25 m y de 3/14 a 8/14 en
50 m. H16 empeoró con Qwen en ambas galerías. El resultado
`h11-h25-evaluation-sha256-952d33d7312f5e418bf43ccbdba4277800653b36a77f5bd026e22b85473502bf`
aporta evidencia favorable pero no resuelve D076 por incertidumbre de referencia,
revisión visual pendiente y regresiones individuales. Detalles:
[PHASE_H11_H25_EVALUATION.md](../fases/05_experimentos/VLM/README.md#hist-phase-h11-h25-evaluation).

## F5.11: MVP experimental 2 × 2

Se implementó un contrato Atlas v2 que exige exactamente una galería 25/50 m y
un modo Sin LLM/Con LLM. Sin LLM no invoca Qwen; Con LLM ejecuta una única
transformación `en_cartographic`, valida su salida y realiza un único ranking
Top-10. No existe fallback, fusión ni ejecución multigalería.

Los cuatro caminos pasan tests con dobles y el frontend Vite compila. El smoke
host inicial no pudo arrancar por entornos separados, por lo que se construyó la
imagen unificada `crosstext2loc-gb10:f511` con Transformers 5.9.0. El smoke
conjunto cargó ambos modelos y alcanzó un pico CUDA asignado de 18.141.917.696 B.
Después, el smoke integrado real validó las cuatro combinaciones mediante
Nginx/FastAPI/GPU/Leaflet y Chromium ARM64. D076 permanece pendiente porque esta
validación es funcional, no evidencia de superioridad científica.

## Smoke aislado Qwen3-VL-2B con Mapillary

El 23 de octubre de 2026 se ejecutó un smoke local, sin servidor, GT, reranking
ni CrossText2Loc residente. Se usó `Qwen/Qwen3-VL-2B-Instruct` en la revisión
autorizada `89644892e4d85e24eaac8bacfd4f463576704203`; no se descargó el 4B. El
peso `model.safetensors` mide 4.255.140.312 B y tiene SHA-256
`7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0`.

La muestra se fijó antes de inferencia con tres fotografías ya anotadas: una
`useful`, una `partially_useful` y una `not_useful`. El request recibió solo la
descripción española, un `candidate_id` opaco y la imagen. Las anotaciones
humanas se unieron después para la comparación.

| Medida | Resultado |
|---|---:|
| JSON contractuales | 3/3 |
| Acuerdo ordinal con utilidad humana | 1/3 |
| Carga del modelo | 26,57 s |
| Ejecución total | 34,83 s |
| Inferencia por imagen | 3,99 / 2,63 / 1,51 s |
| Pico CUDA asignado | 4.479.027.712 B |
| Pico CUDA reservado | 4.513.071.104 B |
| Pico RSS | 5.357.838.336 B |
| Espacio libre posterior | 9.297.989.632 B |

El contrato técnico fue viable, pero la revisión cualitativa detectó
sobreafirmaciones. El modelo declaró visibles una inmobiliaria y una tienda que
la anotación humana marcó como no verificables, y clasificó como
`partial_match` una fotografía humana `not_useful`. Por tanto, el smoke no
autoriza Fase 3, reranking ni integración. El resultado local está en
`results/generated/mapillary/qwen3-vl-2b-isolated-smoke/result.json`, SHA-256
`7d1d12b9cc3e0556cd8d834c4c0dd4b9fa781fa1616677260f41aa2f7b0e1bdb`.

La evaluación de desarrollo posterior aplicó un prompt conservador distinto a
las 24 imágenes. Obtuvo 19/24 JSON válidos, 14/24 acuerdos con un proxy ordinal
explícito, 11/24 imágenes con coincidencias sobreafirmadas y 11/24 con
contradicciones injustificadas. Cinco salidas se truncaron por repetición. Se
adopta la categoría B: apoyo exploratorio con revisión humana, sin integración ni
reranking. Detalles:
[PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md](../fases/05_experimentos/VLM/README.md#hist-phase-qwen3-vl-2b-conservative-evaluation).

## CrossText2Loc NewYork-mixed OSM en GB10

### Objetivo y resultado

Reproducir la evaluación oficial de CrossText2Loc con el checkpoint
NewYork-mixed OSM y los datos originales, exclusivamente en inferencia. La
secuencia D0-D5 terminó el 5 de octubre de 2026 con estado **REPRODUCIDO**.

| Etapa | Estado | Comprobación |
|---|---|---|
| D0 | PASS | Runtime NVIDIA, driver y GB10 visibles dentro del contenedor. |
| D1 | PASS | PyTorch NGC 26.02 ejecutó CUDA en GB10 `sm_121`. |
| D2 | PASS | Modelo, checkpoint y 1200 muestras validados en CPU. |
| D3 | PASS | Modelo FP32 completo transferido una vez a `cuda:0`. |
| D4 intento 1 | FAIL operacional | Git rechazó el mount por `dubious ownership`; no se construyó el modelo ni se ejecutó CUDA. |
| D4 retry | PASS | Una pareja real produjo embeddings finitos y normalizados. |
| D5 | PASS | Evaluación oficial completa, 1200/1200 muestras y exit code 0. |

El primer intento D4 se conserva localmente como evidencia de un fallo de
infraestructura, no de CUDA, modelo, checkpoint o preprocessing. El retry usó
una excepción `safe.directory` limitada al proceso Git del contenedor.

### Entorno de referencia v1

- Equipo: Lenovo ThinkStation PGX.
- GPU: NVIDIA GB10, compute capability 12.1.
- Imagen: `crosstext2loc-gb10:ngc26.02`.
- ID: `sha256:9df10d06a947b32d3c4f95601e9f1125073cbc067d76ee9da6f762d7eb254fc2`.
- Base: `nvcr.io/nvidia/pytorch@sha256:8014e4ffc674ae9cc9aecad04b64b29c3d311ed738e54ac3042d2d45690d19e9`.
- Python: 3.12.3.
- PyTorch: `2.11.0a0+eb65b36914.nv26.02`.
- torchvision: `0.25.0a0+1e53952f.nv26.02.44259020`.
- CUDA de PyTorch: 13.1; `CUDA_VERSION=13.1.1.006`.
- CVG-Text: `6910d2747a94fbe985309bde60cd4732bcbbf50f`.
- OpenAI CLIP: `dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1`.
- Modelo: CLIP ViT-L/14@336, FP32, contexto 300.
- Checkpoint: `long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth`.
- SHA-256: `d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d`.
- Parámetros: 428.115.457; `missing_keys=[]`; `unexpected_keys=[]`.

Esta combinación queda congelada como **REFERENCE ENVIRONMENT v1**. Un cambio
posterior de NGC, CUDA, PyTorch, torchvision o dependencias debe crear una nueva
versión del entorno y no sobrescribir silenciosamente esta referencia.

### Dataset y comando

- `annotation/NewYork/test.json`: 1000 muestras.
- `annotation/NewYork-photos/test.json`: 200 muestras.
- Total: 1200; imágenes ausentes: 0.
- No se utilizó `query.zip`.
- `batch_size=4`, `num_workers=4`, `shuffle=False`.

```bash
python zeroshot.py \
  --version NewYork-mixed \
  --img_type osm \
  --model CLIP-L/14@336 \
  --expand \
  --checkpoint long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth
```

### Resultados D5

Duración total observada: 49,538392479 segundos. Código de salida: 0.

| Subconjunto | Muestras | R@1 | R@5 | R@10 | L@50 | L@100 | L@150 | Desviación media |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Global | 1200 | 59,08 % | 82,75 % | 90,00 % | 62,00 % | 66,75 % | 69,67 % | 0,18 km |
| Panorama | 1000 | 59,30 % | 82,90 % | 90,10 % | 62,40 % | 67,80 % | 70,90 % | 0,17 km |
| Single-view | 200 | 58,00 % | 82,00 % | 89,50 % | 60,00 % | 61,50 % | 63,50 % | 0,23 km |

El R@1 global observado coincide con el 59,08 documentado para este checkpoint
en New York OSM. Los demás valores se registran como resultados observados de
esta ejecución y no se extrapolan a Madrid.

### Protocolo y limitación

`evaluate.py` extrae la coordenada ground truth de cada consulta, calcula las
distancias a la galería, selecciona los 100 candidatos más cercanos y solo
entonces los ordena mediante CrossText2Loc. Por tanto, esta reproducción oficial
no es una búsqueda global independiente del ground truth.

Los experimentos futuros se separarán en:

- A: reproducción oficial, GT → 100 vecinos → CrossText2Loc;
- B: baseline Madrid sobre un catálogo fijado, sin GT en consulta;
- C: propuesta con intención geográfica LLM, preselección OSM determinista,
  `candidate_id`, CrossText2Loc y Top-K, sin GT en consulta.

No se mezclarán las métricas de A, B y C. La documentación completa está en
[CROSSTEXT2LOC.md](../fases/04_integracion_ia/CT2L/README.md#docs-crosstext2loc-resultado-de-la-reproducción-oficial) y el resumen
saneado en
[`results/reproductions/crosstext2loc-newyork-osm-gb10-v1/`](../results/reproductions/crosstext2loc-newyork-osm-gb10-v1/).

## Materialización F3 de Madrid

### Objetivo y entorno

El 14 de octubre de 2026 se materializaron los bundles geométricos F3 para los
manifests F1 de 50 m y 25 m, sin red, imágenes, embeddings ni datos de
evaluación. El código efectivo cubierto por D052 correspondía al commit
`425ac494cf50b26ca14037d4d238550a91ab42f7`, con Python 3.12.3, NumPy 2.5.4,
Shapely 2.1.2 y GEOS 3.13.1 sobre Linux/ext4. El entrypoint F3.8 todavía no
estaba versionado y el worktree contenía cambios locales; por tanto, ese commit
no identifica por sí solo el script operativo usado. No se conserva un hash
histórico verificable de aquellos bytes del entrypoint.

Inputs comunes:

- snapshot F2: `osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141`;
- raw F2: 8.420.815 B, 25.537 nodes, 4.240 ways y 498 relations;
- reglas D049: `way_is_area-v1`, SHA-256
  `cf81018ba820557c59c2c27de7ea6b314009abed040cd11249e94ed1a3a10583`.

### Comandos

Las primeras publicaciones se ejecutaron primero para 50 m y después para 25 m.
Cada comando se repitió después para verificar cache hit. Las rutas históricas
`madrid-*-first.json` fueron reutilizadas accidentalmente y ahora contienen
informes de cache hit, no la evidencia de publicación inicial. Los tiempos de
primera publicación de la tabla proceden de la salida JSON capturada durante
BUILD; esta limitación se conserva explícitamente y esos informes no se
reconstruyen de forma artificial.

El entrypoint corregido exige nombres independientes y publicación no-replace
bajo `results/generated/f3/`, por ejemplo `*-publish.json` y
`*-cache-hit.json`. La raíz operativa queda fijada mediante un descriptor abierto
sin seguir symlinks y debe existir previamente; cada informe se escribe en un
inode anónimo `O_TMPFILE` y
se enlaza sin reemplazo desde su descriptor. La trazabilidad se captura al
inicio. Un error posterior al hard link distingue un informe no publicado de
uno visible cuya durabilidad no ha podido confirmarse. Los comandos de
verificación conservados son:

```bash
.venv-geo/bin/python -B fases/03_catalogo/Asociaciones/scripts/materialize_f3_bundle.py \
  --manifest data/processed/catalog/manifest-50m.json \
  --snapshot-dir data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141 \
  --report-json results/generated/f3/madrid-50m-cache-hit.json

.venv-geo/bin/python -B fases/03_catalogo/Asociaciones/scripts/materialize_f3_bundle.py \
  --manifest data/processed/catalog/manifest-25m.json \
  --snapshot-dir data/raw/osm/snapshots/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141 \
  --report-json results/generated/f3/madrid-25m-cache-hit.json
```

### Resultados observados

| Medida | 50 m | 25 m |
|---|---:|---:|
| Manifest SHA-256 | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` | `a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11` |
| Candidatos | 253 | 1.115 |
| Objetos indexados | 26.546 | 26.546 |
| Asociaciones | 23.808 | 30.118 |
| Objetos multi-cell | 1.349 | 2.235 |
| Relations emitidas | 196 | 210 |
| Members asociados | 945 | 1.058 |
| Apariciones de `candidate_id` en relations | 2.122 | 3.918 |
| Tamaño total | 18.744.138 B | 20.917.604 B |
| Tiempo total, primera publicación | 8,362 s | 10,980 s |
| Pico RSS del proceso | 1.385.760 KiB | 1.385.760 KiB |
| Segunda ejecución | cache hit | cache hit |

IDs publicados:

- 50 m: `f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453`;
- 25 m: `f3-madrid-pilot-associations-sha256-902e8edcd7892c4b9f6a686a6573fb5c15bf19858ecf2ce14d09fb687e9e0ffa`.

Hashes de outputs 50 m:

| Archivo | SHA-256 | Bytes |
|---|---|---:|
| `osm_objects.jsonl` | `c928a1b9a1b43d89d3376395043aca6fe37803f17941823af966ac0049a3e94f` | 10.583.015 |
| `candidate_osm_associations.jsonl` | `6a43797300c40628c55c64e0fd72bde6a86ccebc6614a7883dfcfea637144b20` | 7.810.063 |
| `relation_context.jsonl` | `2e91a080b6da1be95913ad1a630bf14be7194d10fb4225ea348c0ecbb5618897` | 346.556 |
| `provenance.json` | `d637f6ef3f2168f7cdcf52412cd04c94bd0adb199e584f65b34841a4e9fbc7ea` | 4.150 |
| `sha256.txt` | `99982cd5d0357f83ad6c02cec24745fd69e8b93e01eefe1215b53c8e94029f0f` | 354 |

Hashes de outputs 25 m:

| Archivo | SHA-256 | Bytes |
|---|---|---:|
| `osm_objects.jsonl` | `c928a1b9a1b43d89d3376395043aca6fe37803f17941823af966ac0049a3e94f` | 10.583.015 |
| `candidate_osm_associations.jsonl` | `e6073f04ec36e565b972c1bb687273547c855b08c3a26c135f1dcbe2068ae4d3` | 9.852.406 |
| `relation_context.jsonl` | `463061b5273632354a846c0ff053fe940c00a5c67a3be6db9298254dc120fee2` | 477.679 |
| `provenance.json` | `528e2cee3388e6e1f889dd2ab19387ffe5b1e6c5a3e4f4ebc4f3d5c31d5a2da8` | 4.150 |
| `sha256.txt` | `0a898420116658d9983222ac94f823db2a688487e859c1fbd49299f5f51d6ba9` | 354 |

Los cinco archivos de cada bundle superaron la validación integral posterior.
La repetición conservó hashes, tamaños y mtimes. Los informes operativos están
bajo `results/generated/f3/`, fuera del bundle canónico e ignorados por Git. Los
informes históricos conservados registran `git_commit`, pero no el estado sucio
ni el hash del entrypoint; el formato corregido añade ambos campos y su propia
versión, capturados antes de cargar los inputs. El pico RSS es acumulado para el
proceso y no una medición independiente por etapa. Las verificaciones de cache
hit de 50 m y 25 m realizadas después de la publicación se solaparon
temporalmente; esto no alteró los bundles ni sus locks independientes por ID.

## Comparación real A/B H16–H23

El 29 de octubre de 2026 se completó la adquisición e inferencia de la
comparación pareada entre selección adaptativa por cobertura y selección
adaptativa geométrica. Se conservaron los manifests, claims, prompts, pesos,
generación determinista y reranking simétrico congelados. El ground truth se
cargó únicamente después de publicar el ranking final.

- Se descargaron 474 miniaturas Mapillary nuevas y se reutilizaron 37 assets
  históricos: 511 assets físicos, 65.479.795 B y hashes SHA-256 verificados.
- La identidad definitiva por bytes detectó alias entre `image_id`: el plan pasó
  de 9.613 identidades provisionales a 9.594 tareas físicas por modelo. Las
  llamadas nuevas permanecieron en 6.956 por modelo.
- Por modelo se reutilizaron 826 tareas históricas, se ejecutaron 6.956 y 1.812
  se resolvieron como abstenciones de política; no hubo outputs inválidos.
- 2B registró 3.230,96 s de ejecución del plan y 8B 6.108,42 s en su sesión de
  cierre. Estos tiempos no representan todo el tiempo de pared acumulado de 8B,
  porque hubo una sesión anterior interrumpida.
- El ranking congelado tiene ID
  `h16-h23-selector-ranking-set-sha256-5c153de633ed8338c9026d7702991e90bd55fcc50a0dc6551fe9b98845d36eb9`
  y SHA-256
  `598df3d8a62fc7ee3f6f07c8fa0281bebd3ec9f4b9543ef1ec30bf0573275b3f`.
- Ninguna combinación modelo/selector cambió Top-1 ni cruzó la frontera Top-10.
  GeoRecall@1/5/10 fue 0/2 tanto a 50 m como a 100 m antes y después. La
  distancia Top-1 fue 407,42 m para H16 y 196,80 m para H23; media 302,11 m.

La primera sesión 8B fue terminada por el límite temporal de la herramienta, no
por un error del modelo. Durante una reanudación posterior coexistieron dos
procesos sobre el mismo JSONL: el checkpoint conserva 2.616 índices duplicados.
No existen conflictos semánticos: 708 duplicados son idénticos y 1.908 conservan
la misma identidad, estado y veredicto con tiempos distintos. El resultado final
atómico contiene exactamente 9.594 identidades únicas y coincide con la última
versión de cada índice. El JSONL se conserva sin modificar como evidencia, pero
no debe reutilizarse para otra reanudación; el pipeline necesita exclusión mutua
antes de una campaña futura.

Artefactos principales:

| Archivo | SHA-256 |
|---|---|
| `physical-assets.json` | `96abfe5582cb261e6b5bc3e424bfdaaa62c44fb55b2add970da10f924a4940ff` |
| `physical-task-plan.json` | `577f7b5f94e19ea71fa80634fa1d72586a219e8d2da7370441a0d3263202c399` |
| `qwen3-vl-2b-physical-results.json` | `c3f506ccce757d4e1838d583eac9748bfe86a603ca76d5eb010f94b40f5ff209` |
| `qwen3-vl-8b-physical-results.json` | `10bbbe9b07b7a0f5f94899876674a8e3c232ea393169f63e39f6b2a53bae9ff4` |
| `frozen-rankings.json` | `598df3d8a62fc7ee3f6f07c8fa0281bebd3ec9f4b9543ef1ec30bf0573275b3f` |
| `geographic-evaluation.json` | `1c15c6110a873049d8378cdfac98d98dfe414827477a2edf41a03f8b2f7fd7de` |
| `final-report.json` | `7c88871e63c52770253f58536049d5a450384eaaf7c41ec15aeecde7e5f964ed` |

El resultado no apoya promover ninguno de los dos selectores como mejora
geográfica. Solo cubre dos consultas development seleccionadas
retrospectivamente, con referencias de incertidumbre desconocida y desajuste
interior/exterior en H16; no permite una conclusión de generalización.

## Diagnóstico causal y piloto sin nuevas inferencias

El 30 de octubre de 2026 se reutilizaron los outputs congelados H16–H23 para
auditar la fórmula y ejecutar un barrido predefinido de peso positivo
`0/0,1/0,2/0,5/1/2`, sin ground truth. Los pesos altos producen cruces Top-10 y
cambios Top-1, pero su comportamiento varía por consulta, modelo y selector; no se
elige ningún peso con estas consultas development.

Se implementó una variante discriminativa experimental que descuenta soporte
imagen-claim compartido, pondera compatibilidad espacial y combina secuencias
independientes. Con peso 0,2 no cambia Top-1; solo H23 geométrico produce una
entrada Top-10 para 2B y 8B. No se evalúa ese cruce como mejora geográfica ni se
acepta la política hasta calibrarla en H26–H37.

Artefacto:

- `results/generated/mapillary/h16-h23-reranking-diagnostics-v1/diagnostic.json`;
- SHA-256: `27f6487090e1d63c9d70baa7a6d53cd59c6f5ec291ac6d6cc9d7f6a3dcf5608e`;
- inferencias nuevas: 0.

También se añadió exclusión mutua de escritor a los checkpoints JSONL y pruebas
de concurrencia/recuperación. Los checkpoints históricos no se modificaron.

## Fase C H26–H37: preparación y bloqueo previo a VLM

El 30 de octubre de 2026 se aisló H26–H37 sin deserializar registros H38–H61. El
contenedor compartido reservado quedó sellado por SHA-256. Se adquirieron 24
activos de referencia/verificación (13 nuevos, 11 reutilizados), y posteriormente
105 vistas candidate-neutral Top-50 (56 nuevas, 49 reutilizadas). Las imágenes y
secuencias de referencia se excluyeron globalmente del plan VLM.

Las 12 anotaciones proporcionadas por `marcos` se importaron sin rankings ni
salidas VLM: 12 aprobadas y 194 claims aceptados. La fecha humana de revisión se
conserva `null` porque no fue proporcionada. El freeze técnico posterior tiene
SHA-256 `da6ffbd65297fe36812fcd4d9826c836124a5d6998ece2f29e2a7091fdb351ed`.

CrossText2Loc Top-100 `es_original` se congeló antes de abrir referencias:

- ranking ID `h26-h37-top100-sha256-36234fdb3ebc533207bfe89d8da4ad62dc4b1398ce7daac51276306c0f7642b5`;
- SHA-256 `f4afafec2e1820da0d6bb3ba4cb695de9be86802252eeeda4f2cf433f9f771c9`.

Techo de recuperabilidad sobre 12 consultas development:

| Profundidad | Oracle <50 m | Oracle <100 m | Distancia mínima media |
|---|---:|---:|---:|
| Top-50 | 6/12 | 10/12 | 60,77 m |
| Top-100 | 10/12 | 11/12 | 37,35 m |

Top-100 mejora claramente el techo, pero se conserva como variante de
recuperación separada. H33 no tiene candidato <100 m ni siquiera en Top-100.

El piloto Top-50 candidate-neutral contiene 105 assets y 582/600 slots cubiertos.
Su presupuesto provisional 2B es 8.151 tareas físicas, 7.073 llamadas reales y
1.078 abstenciones, unos 3.263 s según la latencia H16–H23. La auditoría IA de
494 pares referencia-candidato produjo 176 escenas diferentes, 318 ambiguas y
cero iguales bajo umbrales conservadores. Su SHA-256 es
`707abd1ffb022db15ce55686c1be4cd6469c26dc66561837720615f6cf07a868`.

El protocolo exige revisión humana de solapamiento. La auditoría IA no la
sustituye y deja `pilot_2b_unblocked=false`; por ello se ejecutaron cero
inferencias VLM, no se calibraron pesos, no se seleccionó política y no se abrió
H38–H61.

## Fase D H26–H37: Qwen3-VL-8B y calibración final

Una directriz posterior fijó Qwen3-VL-8B como único VLM del sistema. La campaña
2B de solapamiento se detuvo tras 276 frames y no se reutilizó. La auditoría
automática alternativa `automated_conservative_overlap_gate_v1` se declaró
explícitamente experimental y no equivalente a revisión humana.

La auditoría de solapamiento Top-50 combinó CLIP, histogramas RGB, dHash y una
comparación pareada Qwen3-VL-8B cerrada. Sobre 494 pares, el 8B clasificó 493
como escenas diferentes y uno como la misma escena. El consenso final retuvo 491
y excluyó tres: una misma escena y dos casos con elementos distintivos
coincidentes. La cobertura pasó de 582/600 a 579/600 slots.

El piloto Top-50 8B completó 8.103 tareas físicas:

- 7.034 inferencias reales;
- 1.069 abstenciones de orientación;
- 0 outputs inválidos;
- 2.413 `supported`, 332 `contradicted` y 5.358 `unverifiable`;
- 10.168,32 s y 18.523.566.080 B de pico RSS.

Antes de abrir referencias se congelaron baseline y ocho políticas, combinando
fórmula original/discriminativa con β `0,1/0,2/0,35/0,5`. La regla global
predefinida seleccionó `original_beta_0.1`: no perdió ninguna consulta, mejoró
Top-1 en H26 por 4,49 m y redujo la media de 382,76 m a 382,39 m. No ganó ningún
hit GeoRecall; la mejora media de 0,37 m es real pero pequeña y solo development.

La variante Top-100 se ejecutó separadamente por su mayor techo oracle. Tras
adquirir 29 imágenes adicionales y reutilizar 105, la auditoría automática
retuvo 931/934 pares. El plan físico tuvo 15.420 tareas: 5.479 reutilizadas del
Top-50, 8.600 inferencias nuevas y 1.341 abstenciones. La ejecución incremental
duró 12.485,37 s y alcanzó 18.554.589.184 B de pico RSS.

Top-100 seleccionó igualmente β=0,1 original y reprodujo exactamente las métricas
Top-50. Ningún candidato cuyo rank CT2L inicial fuera mayor que 50 entró en el
Top-10. Por igual rendimiento y coste superior, Top-100 se descarta como política
final, aunque permanece como ablación reproducible.

La política congelada es Top-50 `original_beta_0.1`, Qwen3-VL-8B, reserva
interna Top-50, salida Top-10 y fallback CT2L exacto. ID:
`h26-h37-selected-policy-sha256-7e533420de0f4629296b3f88e0edeeac483d2904dac52bac0c7066939ebae9b4`.
El bundle Atlas v3 contiene solo las 12 consultas exactas H26–H37; cualquier
consulta incompatible activa fallback. H38–H61 continúa sellado y no abierto.
## Linaje exploratorio posterior a Atlas v3

Se abrió un linaje development nuevo sin modificar la política Atlas v3
congelada. El diagnóstico Top-100 mostró que el candidato más próximo tiene rank
medio 50,3 y que el problema no es cobertura nominal, sino evidencia poco
discriminativa: 66,7 % de veredictos físicos son `unverifiable`, 44,6 % de vistas
son espacialmente ambiguas, solo existe una vista por candidato, todos los claims
pesan como distintivos y no hay OCR literal.

Una reponderación offline por rareza IDF, tipo semántico y contradicción no añadió
GeoRecall y reprodujo la mejora mínima de 0,37 m. Se descartó por criterio de
parada.

El piloto pairwise Qwen3-VL-8B comparó 355 pares lógicos mediante 294 llamadas
físicas. El contrato compacto registró 58 salidas válidas y 236 inválidas,
tratadas como `unverifiable` sin reparación JSON: 27 challengers, 2 incumbentes y
265 abstenciones. Ninguna política pairwise superó el baseline.

El prior OSM/F3 aislado con γ=0,35 redujo la distancia Top-1 media en 40,17 m y
mejoró dos consultas sin degradar Top-1, pero perdió un hit GeoRecall@10 a 50 m.
Una fusión visual-OSM correctamente escalada volvió a seleccionar γ=0,01 y
reprodujo exactamente la mejora visual histórica, sin ganancias adicionales.

La siguiente hipótesis propuesta es multivista + claims atómicos + OCR sobre
ranks 1–20. El plan content-neutral requiere hasta 103 descargas nuevas, 7.112
llamadas estructuradas 8B y unas 3,8 horas. Permanece no autorizado y no se ha
ejecutado. H38–H61 sigue sellado.
## H26-H37 exploratory-v4: reranking OSM/F3 estructurado

- **Estado:** completado sin sustitución de política.
- **Lineage:** `results/generated/mapillary/h26-h37-exploratory-v4/`.
- **Objetivo:** reordenar el Top-100 CrossText2Loc mediante nombres, categorías,
  rareza, topología y distancia F3, sin GT durante inferencia.
- **Recursos:** CPU local; sin GPU, red, descargas, APIs ni nuevas imágenes.
- **Resultado:** el ranking estructurado mejoró GeoRecall@10 de 3/12 a 6/12 a
  50 m y de 5/12 a 7/12 a 100 m, pero degradó dos Top-1. RRF degradó una
  consulta. La promoción Top-5 conservó Top-1 y añadió un hit @5 a 50 m, pero no
  justifica reemplazar Atlas v3.
- **Decisión:** conservar Atlas v3; siguiente experimento mínimo propuesto:
  promoción Top-5 con unicidad global, agrupación de evidencia correlacionada y
  dos familias independientes.
- **Informe:** [H26_H37_EXPLORATORY_V4_STRUCTURED_OSM.md](../fases/05_experimentos/Verificador_OSM/README.md#hist-h26-h37-exploratory-v4-structured-osm).

## H26-H37 exploratory-v5: reranking fiable OSM/F3 y visual

- **Estado:** completado sin sustitución de política.
- **Lineage:** `results/generated/mapillary/h26-h37-exploratory-v5/`.
- **Objetivo:** explicar las degradaciones v4 y limitar promociones mediante
  unicidad global, independencia de objetos/familias, coherencia nominal, acuerdo
  CT2L y evidencia visual existente.
- **Recursos:** CPU local; sin GPU, red, descargas, imágenes o inferencia nueva.
- **Resultado:** Top-1 protegido añade un hit @5 a 50 m; Top-1 condicionado añade
  un hit @1 a 50 m; ninguna política v5 degrada Top-1 frente a Atlas. Todo el
  beneficio procede de H36 y se pierde la mejora @10 de v4.
- **Decisión:** conservar Atlas v3, no abrir evaluación independiente y detener
  nuevas iteraciones de reglas sobre las mismas doce consultas.
- **Informe:** [H26_H37_EXPLORATORY_V5_RELIABLE_RERANKING.md](../fases/05_experimentos/Verificador_OSM/README.md#hist-h26-h37-exploratory-v5-reliable-reranking).

## Auditoría post-v5 de complementariedad y validación independiente

- **Estado:** auditoría completada; experimentos bloqueados pendientes de
  autorización y datos elegibles.
- **Lineage:** `results/generated/post-v5-complementarity-audit/`.
- **Resultado:** F3 y F4 usan snapshots distintos; no puede atribuirse
  causalmente la señal F3 al formato estructurado. El inventario local contiene
  cero observaciones humanas confirmadas como independientes y elegibles.
- **Prioridad:** construir un conjunto `I01–I20` y ejecutar una validación
  one-shot de políticas congeladas. La ablación cartográfica alineada de 50 m es
  secundaria y requiere 1.012 renders y embeddings nuevos.
- **Recursos consumidos:** CPU de auditoría; sin red, GPU, renders, embeddings,
  descargas o inferencias.
- **Informe:** [POST_V5_COMPLEMENTARITY_AND_INDEPENDENT_VALIDATION.md](../fases/05_experimentos/Verificador_OSM/README.md#hist-post-v5-complementarity-and-independent-validation).

## Preparación I01–I20

- **Estado:** preparada técnicamente, sin recogida ni evaluación.
- **Lineage:** `results/generated/i01-i20-preparation-v1/`.
- **Freeze:** `i20-policy-freeze-sha256-d3d255310369a00d30669216a7d26bad46ca44ca3632946a10d3e26f009dc55b`.
- **Fuente recomendada:** campaña manual en Madrid con múltiples lecturas GNSS;
  Mapillary queda como fallback remoto separado.
- **Ledger:** frontera tri-state por lotes (`CLEAR/EXCLUDE/REVIEW`) operada por
  custodio independiente, sin razones, scores, distancias o IDs del holdout.
- **Transferibilidad:** CT2L es ejecutable; Atlas requiere evidencia visual
  I-específica y su fallback no cuenta como Atlas; v4/v5 son diagnósticos.
- **Ejecución:** 0 observaciones, 0 adquisiciones, 0 anotaciones, 0 modelos,
  0 GPU, 0 red y 0 evaluaciones.
- **Informe:** [I01_I20_INDEPENDENT_PREPARATION.md](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-i01-i20-independent-preparation).

## Adquisición remota I01–I20

- **Estado:** 20 referencias adquiridas y técnicamente válidas; 0 elegibles.
- **Lineage:** `results/generated/i01-i20-remote-acquisition-v1/`.
- **Fuente:** Mapillary API v4, miniaturas 1.024 px, CC BY-SA 4.0.
- **Selección:** 60 IDs congelados, 20 slots, 12 bloques, dos reservas por slot,
  sin rankings, OSM, GT o píxeles durante selección.
- **Adquisición:** 60/60, 53 nuevas, 7 cacheadas, 7.704.672 bytes, 0 fallos.
- **Independencia accesible:** 3 assets exactos y 8 assets near-duplicate en el
  shortlist; reservas dejan 0 duplicados marcados entre las 20 referencias.
- **Bloqueos:** 20 `PENDING_BLIND_EXCLUSION`, 20 pendientes de anotación y
  revisión humana, 9 pares a menos de 75 m, 15 secuencias, GT de precisión
  desconocida.
- **Recursos:** red limitada autorizada; 0 GPU, modelos, embeddings o evaluación.
- **Informe:** [I01_I20_REMOTE_ACQUISITION.md](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-i01-i20-remote-acquisition).

## Interfaces humanas I01–I20

- **Estado:** interfaces listas; 0 outputs humanos y freeze bloqueado.
- **Lineage:** `results/generated/i01-i20-annotation-workflow-v1/`.
- **Interfaces:** anotación, auditoría de 12 pares de escena, revisores A/B y
  adjudicación, en carpetas físicamente separadas.
- **Privacidad:** archivos opacos, sin coordenadas, IDs de proveedor, OSM,
  rankings, GT o predicciones.
- **Gate:** escena, dos revisiones, adjudicación, ledger Ed25519 auténtico y
  geografía congelada son obligatorios; el navegador no puede marcar elegible.
- **Estado real:** `ready=false`, 0 anotaciones/revisiones/adjudicaciones.
- **Informe:** [I01_I20_ANNOTATION_WORKFLOW.md](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-i01-i20-annotation-workflow).

## I01–I20-assisted-annotation-v1

- **Estado:** workflow semiautomático preparado; 0 propuestas VLM reales.
- **Lineage:** `results/generated/i01-i20-assisted-annotation-v1/`.
- **Plan:** 12 comparaciones y 20 borradores, Qwen3-VL-8B local, JSON guiado,
  dos checkpoints reanudables.
- **Interfaces:** original IA read-only y versión humana editable; estado inicial
  `pending`; ausencia de cambios no equivale a aceptación.
- **Modelos:** 8B recomendado por calidad; 2B disponible para desarrollo; no hay
  otro VLM local completo y no se descargan modelos.
- **Trazabilidad:** propuestas y decisiones humanas en sidecars; contratos humanos
  originales no cambian.
- **Ejecución:** 0 GPU, modelos, VLM, red, descargas, CT2L o reranking.
- **Informe:** [I01_I20_ASSISTED_ANNOTATION.md](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-i01-i20-assisted-annotation).

## Quality gate visual Mapillary

- **Estado:** implementación técnica completada; ejecución real bloqueada.
- **Lineage:** `results/generated/visual-quality-gate-v1/`.
- **Objetivo:** filtrar calidad técnica `ACCEPT/REVIEW/REJECT` antes de claims y
  sustituir mediante reservas metadata-only precongeladas.
- **Integración:** nueva implementación de `VisualPostprocessor`; CT2L y la
  fórmula de reranking permanecen inalterados.
- **Fixture:** 3 candidatos, 6 imágenes, 3 rechazos, 1 review, 2 accepts,
  2 sustituciones, 1 abstención; solo ACCEPT llegó a claims.
- **Ejecución real:** 0 imágenes, 0 red, 0 GPU, 0 modelos, 0 VLM, 0 claims,
  0 rerankings y 0 evaluación.
- **Autorización recomendada siguiente:** smoke de 5 candidatos, máximo 15
  llamadas 8B de calidad, sin claims ni reranking.
- **Informe:** [VISUAL_QUALITY_GATE_PIPELINE.md](../fases/05_experimentos/VLM/README.md#hist-visual-quality-gate-pipeline).

## Preparación de validación multimodal posterior

- **Estado:** smoke 8B y diagnóstico preparados; GPU no autorizada.
- **Smoke:** 5 candidatos H11 de desarrollo, 15 assets locales, 1,95 MB,
  15 llamadas máximas, 0 red/claims/reranking/GT/evaluación.
- **Plan:** `visual-quality-reserve-plan-sha256-fd21be1e129012d135eb13416f4a7b0634ad421dc7499890bcaa41a89b958967`.
- **Quality gate:** runner real disponible offline, pero no conectado aún al
  backend HTTP por incompatibilidad de factory/contrato/timings.
- **I01–I20:** 20/20 referencias decodifican; 0 avisos CPU extremos; 0 elegibles
  y revisión humana todavía obligatoria.
- **Ejecución:** 0 GPU, red, modelos, VLM, descargas, claims, rerankings o
  evaluación.
- **Informe:** [NEXT_MULTIMODAL_VALIDATION_PLAN.md](../fases/05_experimentos/VLM/README.md#hist-next-multimodal-validation-plan).
# Validación CPU del diálogo adaptativo v2

**Fecha:** 2026-11-04
**Tipo:** comprobación técnica con dobles CPU, sin modelos reales ni GT.

- Se implementó `interactive-dialogue-session-v2` con hasta tres preguntas.
- La selección de cada turno consume el ranking canónico posterior anterior.
- Las recuperaciones fake cubren siempre el universo completo.
- Se comprobaron desconocimiento, ambigüedad, negación, corrección, conflicto,
  finalización voluntaria, familias repetidas, fallos Qwen y 300 tokens.
- Qwen real, CT2L real y Qwen3-VL no se cargaron; no hubo acceso a GPU, red,
  fotografías, H26–H37 ni H38–H61.
- Comando focal: `python -m pytest fases/04_integracion_ia/Backend/tests/test_interactive_dialogue.py
  fases/04_integracion_ia/Backend/tests/test_interactive_dialogue_multiturn.py fases/04_integracion_ia/CT2L/tests/test_crosstext2loc_runtime.py
  fases/04_integracion_ia/Qwen/tests/test_phase5_text_transform.py`.
- El resultado describe integridad de software, no precisión geográfica.

## Smoke real del diálogo adaptativo v2

**Fecha:** 2026-11-04
**Tipo:** integración técnica real, sin GT, VLM, red, descargas o reintentos.

### Protocolo congelado

- Descripción técnica: «Estoy en una calle urbana con varios edificios y
  comercios».
- Respuestas ordinales prefijadas: `Sí`, `No`, `No puedo comprobarlo`.
- Configuración: `interactive_dialogue_multiturn.json`, máximo tres preguntas.
- Galería exhaustiva `madrid-50m`, 253 candidatos; F3 físico compatible.
- Una carga compartida CT2L y una carga compartida Qwen3-8B.
- Qwen3-VL-8B no se cargó.

El preflight encontró una NVIDIA GB10 sin procesos compute. Ollama estaba activo
como servicio, pero no existía `llama-server` ni modelo residente. La RAM
disponible era 101.467.189.248 B; NVML no expuso memoria total/libre de la memoria
unificada. Se ejecutó un único intento en `crosstext2loc-gb10:f511`, imagen
`sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.

### Resultado

- Estado: `PASS`; tres preguntas; parada `max_questions_reached`.
- Familias adaptativas: `monument`, `church`, `square`, sin repetición.
- Recuperaciones CT2L: tres, todas exhaustivas con 253 candidatos. La respuesta
  desconocida del tercer turno no produjo recuperación.
- Los hashes prueban que el ranking posterior del turno 1 alimentó el turno 2 y
  el posterior del turno 2 alimentó el turno 3.
- Llamadas Qwen: tres redacciones y dos reescrituras; cero llamadas VLM.
- Las tres redacciones fallaron cerradas: `intent_changed` una vez y
  `missing_abstention_option` dos veces. Se mostraron plantillas deterministas.
- Reescrituras: primera rechazada por `clarification_lost`; segunda aceptada,
  pero ninguna alimentó la política adaptativa.
- Tokenizer CT2L real verificado post hoc sobre las consultas exactas: 25, 51 y
  75 tokens. No hubo omisiones ni truncamiento. El registro de sesión conserva el
  conteo fallback 14/27/43 debido a una limitación de instrumentación corregida
  después del único intento; la sesión no se reescribió.
- Carga CT2L: 5.743 ms; F3: 266 ms; Qwen: 91.551 ms; sesión: 11.026 ms; total:
  108.643 ms.
- CUDA tras CT2L: 1.712.462.336 B asignados; tras Qwen: 18.093.952.512 B;
  pico propio: 18.140.423.680 B asignados y 18.196.987.904 B reservados.
- Tras cerrar, CUDA asignada bajó a 9.568.256 B; el allocator seguía informando
  16.324.231.168 B reservados dentro del proceso justo antes de terminar el
  contenedor. Fuera del contenedor no quedaron procesos compute.
- Schema v2, validador Python, eventos, hashes, rankings, consultas, ausencia de
  GT y VLM: `PASS`.

Los rankings cambiaron técnicamente, incluido Top-1, pero no se evaluó ni se
afirma mejora geográfica. Los artefactos locales están en
`results/generated/interactive-dialogue-multiturn-real-smoke-v1/` y permanecen
fuera de Git conforme a la política de resultados generados.

## Caracterización aislada Qwen3-VL-8B: intento v1

**Fecha:** 2026-11-04
**Estado:** `PARTIAL_PERSISTENCE_FAILURE_NO_RETRY`

Se fijó antes de cargar el modelo una imagen sintética RGB de 384×384, generada
localmente con Pillow, con un rectángulo rojo, un círculo azul, un triángulo verde
y el texto «FORMAS Y COLORES». El prompt fue: «Describe brevemente los elementos
visuales que aparecen en la imagen. No inventes información que no puedas
observar». La configuración fue BF16, SDPA, `do_sample=false` y máximo 64 tokens.

El snapshot local `Qwen/Qwen3-VL-8B-Instruct`, revisión
`0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, coincidió con los cuatro hashes
documentados. El preflight encontró una GB10 sin procesos compute y Ollama sin
modelo residente. Se ejecutó un único intento aislado, sin CT2L, Qwen textual,
DialogueVPR, red, GT o conjuntos reservados.

La salida de consola acredita que la carga alcanzó 750/750 tensores. El proceso
falló al serializar el informe final porque `processor.image_processor.size` era
un `SizeDict` de Transformers y no un tipo JSON nativo. El fallo ocurrió en el
`finally`; por ello no es científicamente seguro recuperar de memoria la salida
ni afirmar qué etapas posteriores a la carga concluyeron. M0–M3, latencias y
salida se clasifican `NOT VERIFIED`. Tras terminar el contenedor no quedaron
procesos compute propios; la RAM disponible observada fue 100.033.617.920 B y el
swap usado 15.104.573.440 B.

No se realizó un segundo intento, no se cambió precisión, imagen, modelo ni
configuración. Se corrigió únicamente la serialización de objetos de configuración
Transformers y se añadieron tests CPU. Los artefactos persistidos locales son:

- `protocol.json`, SHA-256
  `0b01e96f978be06ca3330d3d177148e08969e2f40b912ee8d87b38062f4025fc`;
- `synthetic-visual-fixture.png`, SHA-256
  `b9468994d5ce0a1ae6a6c7ecd37430926064d6088dfc123b2e2388fb22a033fb`.

La medición histórica de 17,83 GB de pico CUDA asignado en otro smoke 8B se
mantiene como antecedente y no se presenta como medición nueva. Este intento no
permite decidir coexistencia triple.

## Caracterización aislada Qwen3-VL-8B: repetición v2

**Fecha:** 2026-11-04
**Estado:** `VLM_ISOLATED_SMOKE_PASS`

Se reutilizaron byte a byte la imagen sintética v1, SHA-256
`b9468994d5ce0a1ae6a6c7ecd37430926064d6088dfc123b2e2388fb22a033fb`,
el prompt, BF16, SDPA, `do_sample=false` y el límite de 64 tokens. Antes de cargar
pesos se validaron en CPU `SizeDict`, NumPy, escalares/vectores PyTorch, tuplas,
listas, diccionarios y opcionales mediante escritura atómica y relectura.

El preflight encontró cero procesos compute, Ollama sin `llama-server`,
98.061.754.368 B de RAM disponible y 15.104.557.056 B de swap usada. NVML no
expuso memoria total/libre en la GB10. No se ejecutaron CT2L, Qwen textual,
DialogueVPR, red, GT ni conjuntos reservados.

### Inferencia y recursos

- Salida real: descripción de tres formas geométricas, fondo blanco y título
  «FORMAS Y COLORES»; terminó truncada al alcanzar exactamente 64 tokens.
- Entrada: 180 tokens totales, 144 tokens visuales, grid `[1, 24, 24]` y tensor
  visual `[576, 1536]`.
- M0 CUDA: 0 B asignados/reservados.
- M1 tras carga: 17.534.319.104 B asignados y 17.536.385.024 B reservados.
- M2 tras preprocessing: 17.537.863.168 B asignados y 17.557.356.544 B
  reservados.
- M3: 17.547.433.984 B asignados; pico 17.601.585.664 B asignados y
  17.632.854.016 B reservados.
- M4 tras eliminar referencias y vaciar caché: 9.568.768 B asignados y
  16.777.216 B reservados. Tras terminar el contenedor, el host observó cero
  procesos compute.
- Pico RSS: 18.498.625.536 B.

Latencias monotónicas con sincronización CUDA: processor 250 ms; carga y
transferencia 93.999 ms; preprocessing 24,8 ms; generación 6.651 ms;
decodificación 0,17 ms; liberación 308 ms; runtime total 101.757 ms. No incluyen
la inicialización externa del contenedor.

Los checkpoints `m0.json`–`m4.json`, salida, métricas y manifiesto se escribieron
atómicamente y se releyeron antes de avanzar. El manifiesto validó hashes y
tamaños de todos los artefactos. Los resultados locales están en
`results/generated/qwen3-vl-8b-memory-smoke-v2/`, fuera de Git.

La suma orientativa del pico histórico CT2L + Qwen textual (18.140.423.680 B) y
el pico aislado VLM (17.601.585.664 B) es 35.742.009.344 B y se etiqueta
`ESTIMATE_NOT_VALIDATED`: no mide coexistencia, activaciones simultáneas,
fragmentación ni presión de memoria unificada. La siguiente fase puede preparar
una prueba específica de coexistencia, pero todavía no autoriza residencia triple.

## Coexistencia real CT2L + Qwen3-8B + Qwen3-VL-8B

**Fecha:** 2026-11-04
**Estado:** `TRIPLE_COEXISTENCE_PASS`

Se cargaron en un único proceso, sin cuantización u *offloading*, CT2L float32,
Qwen3-8B BF16 y Qwen3-VL-8B BF16/SDPA. El preflight registró cero procesos
compute ajenos, Ollama sin `llama-server`, 98.512.576.512 B de RAM disponible y
15.104.536.576 B de swap usada. NVML no expuso memoria total/libre de la GB10.

Un gate fijado antes del experimento exigió al menos 40 GiB de RAM disponible,
crecimiento de swap no superior a 1 GiB entre C0 y C2 y ausencia de procesos
compute ajenos. Pasó con 78.368.870.400 B disponibles y crecimiento de swap 0 B.

### Carga conjunta

| Etapa | CUDA asignada | CUDA reservada | RAM disponible | Swap usada | Carga |
|---|---:|---:|---:|---:|---:|
| C0 | 0 B | 0 B | 97.673.990.144 B | 15.104.532.480 B | — |
| C1 CT2L | 1.712.462.336 B | 1.772.093.440 B | 94.444.007.424 B | 15.104.532.480 B | 5.069 ms |
| C2 + Qwen texto | 18.093.952.512 B | 18.161.336.320 B | 78.368.870.400 B | 15.104.528.384 B | 84.259 ms |
| C3 + Qwen VL | 35.629.484.032 B | 35.689.332.736 B | 63.599.046.656 B | 17.179.426.816 B | 94.992 ms |

Los tres objetos de modelo seguían referenciados en C3. La carga VLM produjo
presión PSI baja pero observable (`avg10=0,05`) y ocupó prácticamente toda la
swap disponible. No hubo OOM.

### Inferencias secuenciales

- CT2L: ranking exhaustivo de 253 candidatos en 291 ms.
- Qwen3-8B: 26 tokens de entrada y 24 de salida en 2.745 ms; salida truncada por
  el límite técnico fijado.
- Qwen3-VL-8B: misma imagen sintética y prompt del smoke aislado, 180 tokens de
  entrada y 64 de salida en 6.653 ms; salida idéntica y truncada al límite.
- Pico conjunto observado durante VLM: 35.707.285.504 B CUDA asignados y
  35.758.538.752 B reservados.

Tras liberar VLM, Qwen textual y CT2L en ese orden, quedaron 9.568.256 B CUDA
asignados y 23.068.672 B reservados dentro del proceso. Tras terminar el
contenedor, el host confirmó cero procesos compute y 101.333.602.304 B de RAM
disponible. La swap permaneció casi llena; este hecho puede reflejar páginas
inactivas persistentes y no se interpreta como memoria CUDA asignada.

Los 14 artefactos del manifiesto pasaron hashes y tamaños. Los resultados están
en `results/generated/triple-model-coexistence-smoke-v1/`, fuera de Git. La
coexistencia técnica queda demostrada para una única secuencia mínima, pero la
swap agotada y la presión de memoria desaconsejan residencia triple como política
operativa inicial. Se recomienda mantener CT2L + Qwen textual residentes y cargar
el VLM bajo demanda con reserva exclusiva de recursos, hasta evaluar sesiones
prolongadas y concurrencia en un protocolo separado.

## Integración CPU-first de evidencia visual en DialogueVPR

**Fecha:** 2026-11-04
**Estado:** `VISUAL_INTEGRATION_CPU_PASS`

Se añadió el contrato `dialogue-visual-evidence-v1` y la sesión aditiva
`interactive-dialogue-session-v3`. La configuración v2 continúa desactivando VLM
por defecto. El orquestador v3 consulta como máximo una imagen para una intención
ya seleccionada por CT2L/F3, verifica autorización, procedencia, SHA-256 y relación
`observer_view`, y registra `supported`, `contradicted` o `unverifiable`.

Las evidencias visuales permanecen separadas de claims humanos y asociaciones
F3. No se incorporan a `literal_concatenation`, no ejecutan retrieval, no alteran
scores/rankings y no eliminan candidatos. Los conflictos humano–VLM conservan
ambas fuentes y declaran `query_changed=false` y `ranking_changed=false`.

La ruta real Qwen3-VL solo prepara identidad, prompt, schema, imagen y presupuesto
de una futura petición. No carga modelos ni ejecuta callables en proceso; sin
runtime aislado se abstiene. La salida futura exige evidencia observada explícita,
límites y vocabulario acotados; la mera ausencia nunca produce contradicción.

La validación CPU cubrió proveedor desactivado, estados, autorización, fichero,
hash, procedencia, relación observador, salida inválida, timeout/excepción fake,
conflictos, manipulación de claim/productor, eventos, schemas, hashes,
compatibilidad v1/v2, máximo de tres preguntas, retrieval exhaustivo e
invariancia de consulta/ranking. El smoke CLI v3 con manifiesto local autorizado
produjo una evidencia, un conflicto trazable y no importó `torch`.

La integración valida software y seguridad fail-closed, no calidad visual,
Recall@K o precisión geográfica. No se cargó ningún modelo ni GPU y no se accedió
a conjuntos reservados.

## Primer intento de worker real y sesión visual v3

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU` y `BLOCKED_BY_IMAGE_ELIGIBILITY`

Se implementó un worker Qwen3-VL aislado con petición cerrada, allowlist de mount,
doble comprobación SHA-256, BF16/SDPA, JSON guiado, una sola inferencia, alarmas de
carga/inferencia y supervisor con timeout total efectivo sobre un grupo de
proceso propio. Las pruebas CPU cubrieron schema, permisos, hashes, traversal,
request ID, timeout, terminación y error CUDA simulado. El supervisor
`--validate-only` completó correctamente sin importar modelos.

El gate prefijado exigía cero procesos compute ajenos, al menos 40 GiB de RAM y
PSI `some/full avg10 < 0,10`. El preflight encontró un `llama-server` de Ollama
ajeno, PID 3.640.702, con 18.523 MiB, y 17.172.344.832 B de swap usada de
17.179.865.088 B. Aunque había 81.874.685.952 B de RAM disponible y PSI actual
era cero, la competencia GPU/material de memoria bloqueó el worker. No se detuvo
Ollama, no se cargó ningún modelo y no hubo reintento.

Además, el único fixture autorizado disponible para este smoke es sintético y se
clasifica `synthetic_transport_only`: no es una fotografía desde el observador y
no puede declararse `observer_view`. No se buscaron imágenes en conjuntos
reservados ni se relajó el schema. Por ello no se creó una sesión v3 real. Los
diagnósticos locales están en
`results/generated/dialogue-v3-real-visual-smoke-v1/`, fuera de Git.

## Desbloqueo del worker visual: segundo preflight

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU`

El worker y supervisor se ampliaron con allowlist de mount, doble hash, petición
content-addressed, alarmas separadas de carga/inferencia y timeout total efectivo
que termina únicamente el grupo de proceso propio. La validación CPU y el modo
`--validate-only` pasaron. Se añadió una plantilla de fotografía `observer_view`
que permanece explícitamente incompleta y no autorizada.

Los umbrales se fijaron antes del preflight: cero procesos compute ajenos, al
menos 40 GiB de RAM, swap usada como máximo al 95 % y PSI `some/full avg10 <
0,10`. El host tenía 81.746.046.976 B de RAM disponible y PSI cero, pero mantenía
el `llama-server` de Ollama PID 3.640.702 con 18.523 MiB y 17.172.221.952 B de
swap usada de 17.179.865.088 B. El supervisor devolvió
`foreign_compute_process_present` y `swap_fraction_above_limit` antes de crear el
worker. No hubo carga, inferencia, reintento, modificación de procesos ajenos ni
sesión v3.

El fixture sintético conservó el rol `synthetic_transport_only`; no se falsificó
`observer_view`. El diagnóstico local está en
`results/generated/qwen3-vl-dialogue-worker-real-smoke-v1/`, fuera de Git.
## Revalidación del desbloqueo del worker visual

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_GPU`

La infraestructura del worker se completó con schema de petición cerrado,
request ID content-addressed, allowlist `/authorized-images/<nombre>`, doble
verificación SHA-256, ejecución Docker sin red, alarmas de carga/inferencia y
timeout total efectivo del supervisor. Los tests CPU y `--validate-only`
finalizaron correctamente.

El preflight fijó antes de observar recursos: cero procesos compute ajenos, RAM
disponible ≥40 GiB, swap usada ≤95 % y PSI `some/full avg10 <0,10`. Se observaron
62.946.177.024 B de RAM disponible y PSI cero, pero Ollama mantenía el
`llama-server` PID 3.640.702 con 36.267 MiB y la swap estaba usada al 99,96 %
(17.172.221.952 de 17.179.865.088 B). El supervisor persistió
`foreign_compute_process_present` y `swap_fraction_above_limit`, no creó el
worker y realizó cero inferencias o reintentos.

La imagen sintética conservó `synthetic_transport_only`; no existe aún una
imagen real autorizada con relación `observer_view`. La plantilla
`dialogue_observer_image_manifest.template.json` permanece incompleta y no
autorizada, sin inventar fuente, autor, licencia, perspectiva, sesión o intención.

## Reanudación del worker visual pendiente

**Fecha:** 2026-11-04
**Estado:** `BLOCKED_BY_MEMORY_POLICY`

Se reanudó únicamente desde el preflight. `ollama ps` estaba vacío, `nvidia-smi`
no mostraba procesos compute y no existía `llama-server`. Había
105.100.926.976 B de RAM disponible y PSI `some/full avg10=0`, pero la swap seguía
usada al 99,97 %: 17.175.097.344 de 17.179.865.088 B. El gate fijo del 95 %
bloqueó antes de crear el worker.

El supervisor persistió petición, preflight y reporte en
`results/generated/qwen3-vl-dialogue-worker-real-smoke-v2/`. No cargó pesos, no
ejecutó inferencia, no creó procesos propios y no reintentó. La clasificación se
ajustó a `BLOCKED_BY_MEMORY_POLICY`, ya que la GPU estaba libre y el único fallo
era el umbral de swap. El gate no se modificó.

La plantilla `fases/04_integracion_ia/Observador/config/dialogue_observer_image_manifest.template.json` permanece
`template_incomplete`, `authorized=false` y sin datos inventados; la preparación
de una fotografía real `observer_view` continúa pendiente e independiente.
# DialogueVPR v3: `literal_concatenation` frente a `en_cartographic`

El 6 de noviembre de 2026 se cerró una comparación exploratoria de una consulta
DialogueVPR sobre `madrid-50m`. Las cuatro consultas `en_cartographic` fueron
generadas con Qwen3-8B en dos segmentos (dos cargas, cuatro llamadas, cero
reintentos), revisadas humanamente y tokenizadas con OpenAI CLIP sin truncamiento:
15, 28, 40 y 48 tokens incluyendo SOT/EOT.

CT2L se cargó una vez y produjo cuatro rankings exhaustivos de 253 candidatos,
con el mismo checkpoint, pesos CLIP, embeddings y galería del brazo literal. Los
rankings se congelaron antes de abrir la referencia exploratoria de cámara
Mapillary. Frente a R0–R3, el error Top-1 de E0–E3 fue respectivamente 669,98,
669,98, 213,15 y 213,15 m. Las diferencias E−R fueron +201,28, +357,30, 0 y
0 m. La celda proxy mejoró de rank en las cuatro comparaciones, pero nunca entró
en Top-10. No se observó una mejora uniforme de `en_cartographic`.

Este resultado es descriptivo, no ciego y no F5.4: corresponde a una sola
consulta y una cámara Mapillary, no a GT humano del observador. No justifica
seleccionar retrospectivamente prompt o política. Artefactos locales:
`results/generated/dialogue-v3-en-cartographic-queries-reviewed-v2.json`,
`dialogue-v3-en-cartographic-clip-audit-v1.json`,
`dialogue-v3-en-cartographic-retrieval-v1.json`,
`dialogue-v3-en-cartographic-evaluation-v1.json` y
`dialogue-v3-en-cartographic-experiment-report-v1.md`.
# Preparación DialogueVPR multi-consulta independiente

El 6 de noviembre de 2026 se auditó, sin abrir H38–H61 ni ejecutar modelos, la
disponibilidad de un conjunto independiente para comparar DialogueVPR literal y
`en_cartographic`. No existe actualmente ninguna consulta que combine referencia
evaluable independiente y respuestas humanas DialogueVPR revisadas. F5.4 tiene
cero observaciones; H01–H37 ya son development/calibración; el piloto DialogueVPR
es un único caso no ciego; I01–I20 tiene 20 referencias técnicas adquiridas pero
cero observaciones elegibles, cero anotaciones humanas y cero diálogos.

Se añadieron contratos CPU `dialogue-multiquery-dataset-v1`,
`dialogue-multiquery-human-package-v1` y
`dialogue-multiquery-protocol-freeze-v1`, además de plantillas vacías y un
protocolo draft A0–A3. Los gates exigen al menos 12 consultas elegibles, respuestas
humanas atestadas/revisadas, cegado, splits y referencias congelados antes de
inferir. El estado es `DIALOGUE_V3_MULTIQUERY_READY_AWAITING_HUMAN_INPUT`; se
ejecutaron cero inferencias Qwen, CT2L o VLM. Artefactos locales:
`results/generated/dialogue-v3-multiquery-preparation-v1/`.
# Paquete humano DialogueVPR I01–I20

El 6 de noviembre de 2026 se preparó un paquete local y ciego para completar las
decisiones humanas pendientes de I01–I20. Reutiliza exclusivamente las fixtures e
imágenes opacas del workflow I20: 20 slots, 12 pares de escena y un índice
metadata-only de 12 bloques. Incluye interfaces separadas para descripciones,
respuestas DialogueVPR, revisión de pares/bloques, revisores A/B y adjudicación.

La interfaz de diálogo no inventa preguntas: permanece bloqueada hasta cargar un
paquete de preguntas deterministas `frozen`. El ledger se entrega como candidatos
opacos más checklist; no se falsifican firmas ni respuestas del custodio. El
paquete contiene cero outputs humanos, cero casos elegibles y no autoriza
inferencia. No se abrió geografía, provider IDs ni H38–H61. Artefacto local:
`results/generated/dialogue-v3-multiquery-human-package-v3/`. La v2 se conserva
como intento superseded: el check Node detectó un escape de nueva línea inválido
en el helper de descarga. V3 corrige el generador de forma general y valida los
siete scripts HTML con `node --check`.
# Auditoría de acumulación española DialogueVPR

El 6 de noviembre de 2026 se auditó la entrada textual real de la comparación
DialogueVPR literal frente a `en_cartographic`. La sesión histórica literal usa
la política `literal-clarifications-newest-first-300-v1`: aclaraciones canónicas
en orden reciente→antigua y descripción original al final. Las fuentes Qwen
históricas usan descripción primero y aclaraciones canónicas en orden cronológico.
Qwen no encadenó outputs ingleses: cada ronda se reconstruyó desde su fuente
española completa. Por tanto, el piloto histórico compara pipelines que difieren
en idioma/reformulación y también en orden/encabezados; se conserva sin
reinterpretarlo.

Para la futura campaña multi-consulta se implementó el contrato separado
`dialogue-spanish-accumulation-v1`: `ES(q,0)=D` y
`ES(q,t)=D+C1+...+Ct`, con aclaraciones cronológicas en primera persona. Las
respuestas no informativas se trazan y se omiten de la descripción factual. El
adaptador solo consume paquetes de preguntas frozen y respuestas humanas
revisadas/cegadas; no ejecuta modelos ni rankings. I01–I20 sigue bloqueado porque
no existen submissions humanas ni paquetes de preguntas. Artefactos locales:
`results/generated/dialogue-v3-spanish-accumulation-audit-v1/`.
# Integración DialogueVPR adaptativa con `en_cartographic`

El 6 de noviembre de 2026 se implementó en CPU una capa explícita
`ES -> en_cartographic -> CT2L -> pregunta`. Mantiene por separado fuente
española, consulta inglesa y ranking, con hashes enlazados y prohibición de
chaining inglés o GT. Se definieron dos protocolos que no deben mezclarse:

- `paired_frozen`: mismas preguntas/respuestas y mismo ES por ronda para el brazo
  español y el brazo inglés/cartográfico;
- `adaptive_en_ranking`: el ranking inglés E selecciona la pregunta siguiente y
  ES se reconstruye desde español tras cada respuesta.

La auditoría histórica confirmó que el piloto previo no aislaba solo el LLM:
`literal_concatenation` usó aclaraciones newest-first y descripción al final,
mientras las fuentes Qwen usaron descripción primero y orden cronológico. El
piloto se conserva sin reinterpretarlo. La nueva integración no se ejecutó con
modelos: 42 tests CPU con fakes pasaron. Casos formalmente evaluables: 0; existe
un piloto retrospectivo n=1 y 37 descripciones development H01–H37 sin respuestas
DialogueVPR. Artefactos locales:
`results/generated/dialogue-v3-en-cartographic-integration-preparation-v1/`.

## 2026-11-23 — DQ-Pilot `cpu_resident`: preflight y sonda, sin Q1 real

En GB10 ARM64 con Transformers 5.9.0 y Torch 2.11.0+cu130 se verificaron
cuatro shards oficiales por SHA-256, configuración auxiliar y processor con
el panel E0 ya autorizado. Una sonda con pesos aleatorios y cuatro imágenes
sintéticas ejecutó tres generaciones en una instancia BF16/SDPA, con caché
KV en CPU y sin CUDA inicializada. La sonda no es inferencia oficial ni
reproducción de escala, y no añade ninguna pregunta evaluable.

76 pruebas Python (1 omitida), 72 frontend (1 omitida), build Vite y cierre
de un cgroup sintético. Q1 quedó reemitida sin inferencia ni aprobación:
operación `ID_LOCAL`, preflight en reposo con
≥90,83 GiB disponibles, PSI `avg10` 0,00 % y sin actividad bloqueante. Se
compararon byte a byte petición, ranking, reserva, panel y linaje. El
contrato actual exige cierre tras Q1; no se acredita residencia operativa.
Identidades, comando, limitaciones y siguiente paso: [informe CPU](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident).

## 2026-11-23 — Primera Q1 oficial DQ-Pilot en CPU GB10

La operación `ID_LOCAL` terminó en `SUCCEEDED`
en ARM64, Torch 2.11.0+cu130 y Transformers 5.9.0, desde el worktree
integrado con HEAD `3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` y los archivos
CPU sellados en el plan. Con el checkpoint oficial `graysonggg/dlgpr` en
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, se verificaron 729/729 tensores en
CPU BF16/SDPA. Una carga y una llamada con parámetros originales, sin CUDA,
reintentos ni fallback; se reutilizaron E0, ranking y panel.

Carga 3,400 s; generación 502,862 s y 438 tokens. Pico RSS muestreado 17,44
GiB, máximo `memory.current` muestreado 2,59 GiB, mínimo `MemAvailable`
88,10 GiB. PSI sin incremento, swap local 0 B, sin I/O global de swap,
reclaim directo global ni OOM. StageLease liberado tras cierre acreditado.
FastAPI/SSE admitió Q1 nativa en español para revisión; sin respuesta ni
turno posterior. [Pregunta, metodología, artefactos y límites](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident).

## 2026-11-23 — Interpretación Qwen E1 real tras respuesta humana

Sesión `dq-iterative-ID_LOCAL`, operación
`ID_LOCAL`, worktree integrado en
`3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` con identidades de código del plan.
Se utilizó el prompt congelado con E0 y el turno Q1/respuesta de FastAPI,
sin GT. El plan `6e33e67f20deadc4f3e76c3cad633606a5c794621f64039526ea0b110add74c9`
tuvo una aprobación de un solo uso. Qwen3-8B CPU BF16: una carga y una llamada,
315 tokens de entrada, 0,359 s de carga, 48,132 s de generación y 79,60 s de
pared de supervisor. Sin reintentos, fallback ni CUDA.

`SUCCEEDED` y terminal admitido por FastAPI. En una lectura durante la
ejecución, `VmHWM` 15,026 GiB y `memory.peak` del cgroup 0,806 GiB hasta
ese instante; son magnitudes diferentes. 95 decisiones sin STOP, avisos,
I/O de swap ni OOM. Contenedor con salida 0, cgroup retirado y StageLease
liberado. No se ejecutaron CT2L ni Q2 y no se mide mejora geográfica.
[Resultados, hashes y artefactos](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident).

## 2026-11-23 — CrossText2Loc E1 real y publicación del ranking

Operación `ID_LOCAL`, plan SHA-256
`470ad20c34b81ad0fd960cf7bb05c6294882c0a54345b8fac40a1feef633dcd4`, imagen
ARM64 fijada en el paquete, worktree integrado `3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44`.
Se consumió una autorización. Mismo checkpoint, CLIP y universo de candidatos
que E0; consulta Qwen E1 enlazada por SHA-256. Una recuperación sin GT,
reintentos ni fallback; resultado `SUCCEEDED`.

281,36 ms de recuperación y 26,46 s de pared del supervisor. Las muestras
registraron hasta 4.736,38 MiB de `VmHWM` por proceso y 4.613,66 MiB de
`memory.peak` del cgroup hasta la última medición. FastAPI admitió el
ranking completo y la reserva Top-20 tras cierre y liberación acreditados.
Jaccard@10 de 0,3333, distancia entre centros Top-1 de 354,13 m, sin evaluación
geográfica. El panel E1 está en revisión humana; Q2 no se generó.
[Resultados y trazabilidad](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident).

## 2026-11-23 — Preflight CPU de Q2 sin inferencia

Se comprobó y registró la aprobación humana del panel E1 en la sesión real.
El plan one-shot de Q2 quedó sellado en el worktree integrado
`3d409f7ffd528e7cb7e55c95bf8f9c57629fcb44` con el lanzador local hashado. CPU
BF16 y SDPA previstos, 32 GiB de límite comprobado, `PASS_NO_INFERENCE`.
No se cargaron pesos ni se generaron tokens. No se ejecutaron Qwen, CT2L ni
VLM, ni se usó GT. Falta autorización ligada al UUID y al hash del plan.
[Identidades y evidencias](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident).


## 2026-11-24 — Q2 asistida y E2 bloqueado en CT2L

Aprobación explícita y respuesta IA persistidas por FastAPI; formulario recuperable
sin fragmento corregido. Qwen E2 SUCCEEDED (52,412 s); CT2L E2 STOPPED_MEMORY
(23,542 s), sin ranking. Cierre reconciliado, StageLease liberado, E0/E1 intactos.
[Informe, comparación, procedencia y evidencias](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).
Siguiente paso bloqueado: nueva operación CT2L E2 y autorización independiente
tras revisar el STOP; Q3 no tiene UUID/plan y no se ha generado. No repetir Qwen.


## 2026-11-24 — Recuperación administrativa CT2L E2

Única reemisión autorizada: preflight conforme y segundo STOP de memoria,
sin ranking ni Q3. Cierre reconciliado, StageLease libre y terminal admitido
por FastAPI. [Diagnóstico y recibos](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — CT2L E2 instrumentado, pendiente de autorización

Instrumentación validada offline y preflight real sin inferencia conforme.
[Diagnóstico, UUID, SHA-256 y siguiente paso](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — STOP instrumentado de CT2L E2

STOP por reclaim directo global durante la carga CLIP en CPU. Cierre
reconciliado y recibo admitido. E2 sin ranking y Q3 pendiente.
[Traza y propuesta para revisión](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — Guarda de reclaim CT2L validada offline

Replay reproducido y nuevo plan con preflight sin inferencia conforme.
[Política, plan y autorización pendiente](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — CT2L E2 detenido con la guarda revisada

La primera muestra con reclaim superó los límites durante la carga CLIP
en CPU, con PSI global y local por encima de umbral. Cierre reconciliado
y StageLease libre. [Mediciones y siguiente paso](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — Carga CT2L directa preparada para validar

Checkpoint completo verificado y fixture equivalente. Plan de validación
aislado y preflight sin inferencia conforme. [Datos y autorización](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — Carga directa CT2L validada en GB10

253 cosenos y posiciones idénticos a E1, cierre conforme y nuevo E2
preparado sin inferencia. [Mediciones y plan](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation).


## 2026-11-24 — Ranking CT2L E2 y panel visual Q3

E2 publicado con carga directa validada, 253 candidatos y reserva Top-20.
Panel E2 verificado y pendiente de revisión humana para emitir Q3.
[Ranking, comparación y panel](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-ranking-and-q3).


## 2026-11-24 — Q3 sellada sin inferencia

Panel E2 autorizado administrativamente para uso funcional. Q3 CPU BF16/SDPA
lista con preflight conforme, pendiente autorización de generación.
[Identificadores y evidencias](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-ranking-and-q3).


## 2026-11-24 — Q3 generada y rechazada por referencia interna

Salida nativa preservada, cierre acreditado y E0/E1/E2 íntegros. FastAPI
no publicó Q3. [Texto, mediciones y bloqueo de E3](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-ranking-and-q3).


## 2026-11-24 — Q3 administrativa y Qwen E3 preparado

Reformulación aprobada y respuesta IA persistidas en FastAPI; E0/E1/E2
conservados. [Qwen E3 pendiente de autorización](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-ranking-and-q3).


## 2026-11-24 — Qwen E3 persistido y CT2L E3 sellado

Interpretación CPU admitida, cierre acreditado, carga directa y preflight
sin inferencia conformes. [Métricas y plan](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-ranking-and-q3).


## 2026-11-24 — Piloto funcional DialogueVPR cerrado en E3

CT2L E3 publicado y sesión completada mediante FastAPI. Firefox verificó
las cuatro etapas en vista local 2D. [Cierre y métricas](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e3-functional-closure).
[Plan B y experimento inicial](../fases/05_experimentos/DialogueVPR/README.md#hist-dialoguevpr-optimization-plan), sin ejecución.

## 2026-11-24 — FLEX-CPU-CONCISE-01 en preparación offline

El tokenizer fijado reconstruyó las tres entradas y retokenizó las salidas
privadas. Flexible admite Q2 para revisión dirigida y conserva el rechazo de
Q3 por referencia interna. Se prepararon tres pares históricos por panel y
un mensaje de sistema conciso. Cero cargas de pesos e inferencias nuevas.
[Auditoría y expediente](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flexible-offline).

## 2026-11-24 — FLEX-CPU-CONCISE-01 preflights conformes

Tres operaciones aisladas selladas. Los tres workers validaron identidad,
recursos y aislamiento con cero cargas e inferencias. Se propone autorizar
solo E1 en la primera ventana. [UUID, huellas y criterios](../fases/05_experimentos/Rendimiento/README.md#hist-dq-flex-cpu-concise-01).

## 2026-11-24 — FLEX-CPU-CONCISE-01 E1 ejecutado

Una generación aislada, 172,206 s frente a 503,396 s archivados. El TTFT
fue 129,471 s y la salida tuvo 55 tokens. StageLease liberado. Revisión
ciega pendiente. Se midió el processor CPU sobre el Top-10 E1 con 39 JPEG
únicos y brazos de resolución reducida. [Resultado y límites](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flex-e1-multivisual).

## 2026-11-24 — DQ-GB10-QUAL-E1-01 y perfiles A–E

Preflight offline conforme. Verificadas formas, renombrado del
checkpoint y buffers RoPE en meta. Cinco perfiles de processor E1
sellados sin inferencia. [Plan y resultados](../fases/05_experimentos/Rendimiento/README.md#hist-dq-gb10-qualification-e1).

## 2026-11-24 — Preflight del ejecutable G0

Worker G0 validado en aislamiento DQ56 sin inicializar CUDA. Las pruebas de
supervisión cubrieron cierre, parada y retención de StageLease. El plan
ejecutable tiene una huella nueva. Pendiente autorización.
[Identidad y recibo](../fases/05_experimentos/Rendimiento/README.md#hist-dq-gb10-qualification-e1).

## 2026-11-24 — G0 GPU real y preflight G1

G0 ejecutó SDPA BF16 en GB10 en 4,03 ms de evento CUDA. StageLease
confirmó la liberación. G1 pasó preflight sin CUDA y quedó pendiente
de autorización. [Resultado y evidencias](../fases/05_experimentos/Rendimiento/README.md#hist-dq-gb10-qualification-e1).

## 2026-11-24 — G1 carga progresiva detenida por PSI

G1 alcanzó 32/729 como último hito confirmado y DQ56 detuvo la copia
por PSI global. Cgroup retirado y StageLease liberado en reconciliación.
[Resumen y recibos](../fases/05_experimentos/Rendimiento/README.md#hist-dq-gb10-qualification-e1).

## 2026-11-24 — Preflight de G1 con búfer pinned

Comparación dirigida de H2D pageable y staging pinned serial acotado.
Cabe el diagnóstico por tensor y bloque sin alterar DQ56. Cero
cargas reales en la preparación. [Detalle y plan](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-g1-pinned-diagnosis).

## 2026-11-24 — G1 pinned v2 en GB10

Una ejecución. Los dos primeros shards cargaron 590 tensores.
DQ56 detuvo el intento al comienzo de la verificación del tercero.
Cgroup retirado y StageLease liberado. [Resultado y trazas](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-g1-pinned-diagnosis).

## 2026-11-24 — Preflight G1 pinned v3

Cuatro read leases acreditados en aislamiento y plan v3 sellado.
Los fixtures verificaron adquisición, identidad, orden y cierre.
Cero cargas reales. [Plan y pruebas](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-g1-pinned-diagnosis).

## 2026-11-24 — Ejecución G1 pinned v3

SHA de cuatro shards antes de CUDA. STOP por PSI global tras 58 tensores
y 454 bloques confirmados. Cierre acreditado mediante reconciliación.
[Resultado y artefactos](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-g1-pinned-diagnosis).

## 2026-11-24 — FLEX-ES-CONCISE-01 E1 preparado

Ensayo aislado CPU BF16/SDPA con los cuatro JPEG de E1 y mensaje de
sistema español. Procesador y worker `--validate-only` conformes.
Cero cargas de pesos y generaciones. Autorización pendiente.
[Plan, identidad, recibo y revisión ciega](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flex-es-concise-01).

## 2026-11-24 — FLEX-ES-CONCISE-01 E1 ejecutado

Una carga y una generación CPU autorizadas. 264,43 s de generación,
130,94 s de TTFT y 169 tokens de salida. Pregunta en español seguida
de un bloque de respuesta, con rechazo estructural y terminal `FAILED`.
Salida nativa conservada, cgroup retirado y StageLease liberado.
[Análisis, telemetría y ficha ciega](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flex-es-e1-resultado).

## 2026-11-24 — FLEX-ES-CONCISE-STOP-01 E1 sellado

Preflight CPU y pruebas offline del criterio de parada conformes. Replay
del control español con 29 tokens de texto evitables y 23,04 s estimados.
Cero inferencias. [Plan y evidencia](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flex-es-concise-stop-01).

## 2026-11-24 — FLEX-ES-CONCISE-STOP-01 E1 ejecutado y B sellado

Una generación CPU de 239,52 s y 139 tokens. Parada de bloque confirmada
y forma aceptada. Terminal FAILED por cgroup todavía presente en el
primer postflight. Cgroup retirado y StageLease liberado por
reconciliación. B pasó el preflight sin inferir.
[Resultado y siguiente plan](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-flex-es-stop-e1-resultado).

## 2026-11-24 — B Top-10 × 1 conforme y C sellado

B generó en 182,66 s y verificó el postflight en el mismo intento.
Diez entradas, 2.720 tokens visuales, parada de bloque y pregunta
idéntica a A. C conserva 39 JPEG únicos, 6.928 tokens visuales y
preflight conforme. [Resultado y plan C](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-b-resultado-c-plan).

## 2026-11-24 — C Top-10 × hasta 4 detenido por DQ56

39 JPEG agrupados y una llamada iniciada tras la carga CPU.
STOPPED_MEMORY por aumento global de pswpin de una página.
Sin salida nativa. Cgroup retirado y StageLease liberado.
[Resultado y comparación A/B/C](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-c-resultado).

## 2026-11-24 — Par development H33 Flexible–Batch sellado

E0 exhaustivo archivado y panel B común de diez JPEG. Paradas y
proyección de ambos brazos verificadas offline. Dos preflights CPU
sin inferencia, permisos pendientes. [Plan pareado](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).

## 2026-11-24 — C2 E1 sellado sin inferencia

Último ensayo multivisual pendiente de autorización. Veinte JPEG
únicos a 448 px y 3.552 tokens visuales de 3.949 totales.
[Plan C2 y preflight](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-c2-plan).

## 2026-11-24 — C2 detenido y experimentación visual cerrada

C2 cargó el checkpoint en CPU e inició una generación con veinte
JPEG. DQ56 detuvo el intento por dos lecturas globales de swap.
Cgroup retirado, StageLease liberado y salida sin producir.
Comparación final A/B/C2 y archivo de los cuatro intentos.
[Resultados](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-cierre).

## 2026-11-24 — H33 Flexible E0 con testigo único

Perfil B, preflight bajo StageLease y terminal `SUCCEEDED`.
Una pregunta principal y cero aclaraciones. Carga 3,37 s,
TTFT 80,78 s y generación 195,95 s, con 150 tokens y parada
`question_block_closed`. DQ56 registró 198 muestras OK.
Cgroup retirado y StageLease liberado. La evaluación humana y el
refinamiento quedan pendientes de la respuesta literal. Se conserva
la revisión técnica del panel fuera de la sesión del testigo.
Recibo del intento (evidencia local).

## 2026-11-24 — Qwen textual E1 H33 archivado con rechazo semántico

Una llamada CPU de 75,38 s tras 0,36 s de carga, con guardas y cierre
verificados. Se preservó la salida literal. La revisión previa a
CT2L detectó omisiones de la descripción y de la respuesta literal.
[Resultado](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).


## 2026-11-25 — H33 Qwen E1 fidelidad v2 en CPU

Una carga de 0,340 s y una generación de 100,081 s. Entrada real de
480 tokens sin truncamiento. Texto visible de 150 tokens al
retokenizarlo. La telemetría sellada carece de tokens generados y
motivo de parada. CLIP contabilizó 153 de 300 posiciones. El cierre
y las guardas se verificaron. Se archivó la salida con rechazo por
pérdida del color de los ornamentos.
[Comparación y recibos](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).

## 2026-11-25 — H33 E1 recuperación administrativa por bloques

Cotejo offline del original y Q1, con cero cargas y generaciones.
Las salidas Qwen v1 y v2 quedan como evidencia de cobertura. La
auditoría CLIP verificó 120 posiciones de la traducción inicial, 35
de Q1 por separado y 153 al concatenarlas. CT2L E1 pasó el preflight
de preparación y espera autorización de recuperación.
[Recuperación y preflight](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).


## 2026-11-25 — H33 E1 revisión previa de variante

Revisión offline del texto sellado, con 153 posiciones CLIP y
preflight vivo conforme. La procedencia y el contenido se
clasificaron como traducción administrativa literal al inglés.
La falta de revisión `en_cartographic` bloqueó la ejecución.
Cero cargas y recuperaciones.
[Recibo y limitaciones](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).


## 2026-11-25 — H33 preparación Qwen en_cartographic por bloques

Preflight offline de 666 tokens de entrada con
`enable_thinking=False` y preflight de host conforme. La única
generación pendiente solicitará dos bloques separados. La
preparación produjo cero cargas y cero inferencias de modelo.
Veinticinco pruebas específicas pasaron.
[Expediente H33](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).

## 2026-11-25 — H33 Qwen cartográfico con STOP de memoria

El preflight vivo fue conforme. La guarda detuvo el único intento
al detectar un segundo episodio de reclaim directo global en
3,503 s. El total supervisado fue de 69,799 s. Se verificó el
cierre de recursos. El worker no publicó texto ni telemetría nativa,
por lo que no hay resultado semántico ni comprobación CLIP nueva.
[Recibo y alcance](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).

## 2026-11-25 — H33 reemisión CPU detenida por reclaim local

El único arranque autorizado se detuvo con `STOPPED_MEMORY`.
La muestra detectó 598 páginas de reclaim directo en el cgroup, sin
swap ni OOM. El total supervisado fue de 50,735 s. Se verificó el
cierre y no se publicaron bloques.
[Telemetría y limitaciones](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch).


## 2026-11-25 — Prueba offline del diálogo Flexible en el MVP

Flujo E0–E3 simulado con verificación de contrato, revisión de un terminal
de memoria archivado y prueba en Chromium sobre FastAPI y Nginx.
El tokenizador CLIP auditó los textos sintéticos sin cargar el encoder.
[Configuración, comprobaciones y artefactos](../fases/04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr-verificación).

## 2026-11-26 — Recuperación asistida del texto E1 del MVP

Sesión sintética sin GT, destinada a validar el pipeline. El segundo Qwen E1
produjo un texto fiel a las siete observaciones nuevas y propuso sustituir
la unidad `0.1`. La revisión rechazó la sustitución porque la respuesta
humana amplía E0. El operador aplicó el recibo autorizado y reutilizó el
texto sin cambios con `replaces: []`. El expediente registra recuperación
asistida, cero nuevas inferencias Qwen y actualización textual no autónoma.

CLIP confirmó 84 tokens de contenido y dos especiales, sin truncamiento.
El preflight de CT2L E1 validó el plan CUDA FP32 con `direct_mmap` para los
253 candidatos. La sesión espera la autorización de un único lanzamiento
con cero reintentos. La recuperación conserva la puntuación coseno original
como criterio del ranking y los tamaños Top-50 y Top-10 de la salida prevista.

## 2026-11-26 — Primer ciclo interactivo E0–E1 del MVP

CT2L E1 `ID_LOCAL` completó la búsqueda
exhaustiva autorizada en CUDA FP32 y con `direct_mmap`. Se conservaron E0,
la respuesta literal y la procedencia asistida de E1. El ciclo supervisado
desde la transición a recuperación hasta el panel duró 33,72 s. El
postflight confirmó salida 0, cgroup retirado y liberación de StageLease.
Jaccard@10 fue 7/13 y Jaccard@50 fue 43/57. Los cambios describen el
comportamiento del pipeline en una sesión sintética sin GT, excluida
de la evaluación de precisión.

Chromium reprodujo el SSE real desde la revisión 39 a la 44 y comprobó que
el ranking y el mapa cambian a E1 sin recargar la vista. Q2
`ID_LOCAL` quedó preparada con 10/10 vistas y
preflight conforme. Cero nuevas inferencias Qwen y cero reintentos.

## 2026-11-26 — DQ-Pilot Q2 en el MVP

Sesión sintética sin GT. La única ejecución Q2 usó CPU BF16/SDPA y las
diez fotografías independientes del Top-10 de E1. El prompt sellado
incluyó la descripción inicial, Q1, su respuesta literal y la descripción
acumulada E1. Se observaron 3.399 tokens de entrada, 2.820 visuales y
147 generados. TTFT de 86,24 s, generación de 199,74 s y 229,59 s desde
la entrada a la etapa hasta la transición SSE a espera de respuesta.

El operador aceptó y publicó la pregunta nativa. La revisión manual
encontró solapamiento parcial con las calles estrechas que ya constaban
como salidas de la plaza. Los tipos y la posición concreta de las bocas
respecto a los edificios pueden añadir información si el testigo los
distingue. El postflight confirmó liberación. Se conservó la pregunta
literal en el frontend y no se introdujo ninguna respuesta.

## 2026-11-26 — Recepción de la respuesta a Q2 y sellado de E2

Respuesta literal recibida desde el navegador en la sesión sintética
`ID_LOCAL`, sin GT y excluida de la
evaluación de precisión geográfica. Consta una sola vez, asociada a Q2.
SHA-256 del literal
`e8365d4725c4c2fea51f039823eaf972a333f867c107e438624562667430754d`.

El operador selló Qwen E2 `ID_LOCAL` con
Flexible v3. Las revisiones SSE 48–50 registran la recepción, la etapa
textual y la espera de autorización. El preflight original y su
reverificación dieron `PASS_NO_INFERENCE`. Los rankings y reservas de
E0 y E1 se conservaron íntegros. La salida esperada añade unidades con
`replaces: []`. La autonomía queda pendiente de la ejecución autorizada.

## 2026-11-26 — Qwen E2 y protección de las unidades anteriores

Único lanzamiento real de Qwen E2 en la sesión sintética sin GT
`ID_LOCAL`. Operación
`ID_LOCAL`. La unidad nativa conservó las siete
observaciones nuevas, pero propuso sustituir `0.1` y `1.1` sin corrección
humana. El operador rechazó la propuesta y la sesión quedó en
`INVALID_TEXT`. La salida y la revisión se conservan en su expediente.

El preflight y postflight fueron conformes, con salida 0 y liberación de
StageLease. La inferencia usó 399 tokens de entrada y 85 de salida.
Se conservaron las unidades y rankings válidos hasta E1 y su procedencia
asistida. No se aplicó una recuperación, no se auditó una consulta E2 y no
se preparó CT2L E2. Cero reintentos.

## 2026-11-26 — Recuperación asistida E2 y validación offline de Flexible v4

Las propuestas injustificadas de sustitución de E1 y E2 se conservaron
junto con sus revisiones. La recuperación autorizada de E2 reutilizó
literalmente el texto nativo, retiró las dos sustituciones y mantuvo las
unidades anteriores. E1 y E2 son actualizaciones asistidas de una sesión
sintética sin GT, excluida de la evaluación de precisión.

El tokenizador CLIP contó 144 tokens de contenido y dos especiales, sin
truncamiento. Pasaron 65 pruebas localizadas y las regresiones con los
expedientes reales E1 y E2. Flexible v4 queda pendiente de validación real
en E3. Durante esta recuperación no se efectuó ninguna inferencia Qwen.

## 2026-11-26 — CT2L E2 y preparación de Q3 en el MVP

CT2L E2 completó el único lanzamiento autorizado en CUDA FP32 y
`direct_mmap`. Se guardaron los 253 candidatos, el Top-50 y el Top-10
con similitudes coseno originales y se conservaron los rankings anteriores.
El postflight confirmó código 0, retirada del cgroup y liberación de
StageLease. Jaccard@10 y @50 fueron 5/15 y 42/58 frente a E0, y 7/13
y 45/55 frente a E1. La sesión es sintética, sin GT y con recuperaciones
asistidas en E1 y E2.

Chromium verificó la actualización por SSE, el historial y la selección
sincronizada con el mapa. El panel B_adaptive obtuvo 9/10. Q3 quedó sellada
y pendiente de autorización. Cero nuevas inferencias Qwen y cero reintentos.

## 2026-11-26 — DQ-Pilot Q3 en el MVP

El único lanzamiento de Q3 completó la generación con CPU BF16/SDPA
y nueve fotos del Top-10 de E2. El candidato del puesto 5 conservó su
posición con ausencia explícita de evidencia visual. El modelo utilizó
3.284 tokens de entrada, 2.540 visuales y 125 generados. TTFT de 80,98 s,
generación de 177,20 s y tiempo supervisado de 207,09 s.

El operador aceptó y publicó la pregunta nativa sobre árboles y su
distribución en la plaza. El rasgo es nuevo respecto a Q1, Q2 y la
descripción acumulada E2. El postflight acreditó código 0, retirada del
cgroup y liberación de StageLease. Se conservaron los tres rankings,
las tres reservas y el historial de la sesión sintética sin GT.

## 2026-11-26 — Recepción de la respuesta a Q3 y sellado de E3

La última respuesta literal se recibió desde el navegador una sola vez,
asociada a Q3 en la sesión sintética
`ID_LOCAL`, sin GT y excluida de la
evaluación de precisión geográfica. SHA-256 del literal
`03bd5637789ad2ec5714cb193bb17dfbfc8c5fe36c0b878dc52f1c716ef092b1`.

Las revisiones SSE 67–69 registran la recepción, el paso textual y la
espera de autorización. E3 `ID_LOCAL` se
preparó automáticamente con Flexible v4 y preflight conforme. El prompt
incluye las tres unidades activas, Q3 y la respuesta literal. Se
conservaron los tres rankings y reservas. La validación real de v4
requiere la autorización de E3.

## 2026-11-26 — Validación real de la salida ordinaria Flexible v4

Qwen E3 `ID_LOCAL` completó su único
lanzamiento con 436 tokens de entrada y 60 de salida. El JSON nativo
contiene una unidad con el único campo `text`. Conserva los cuantificadores,
la negación y la distribución del arbolado. Se archivó la salida literal
y el postflight verificó la liberación de recursos.

La revisión operativa del MVP sigue siendo obligatoria para incorporar
una adición. La sesión quedó en `awaiting_text_review`, sin aprobación
manual ni recuperación asistida en E3. La auditoría diagnóstica del
candidato contó 200 de 300 posiciones sin truncamiento y no materializó
una consulta oficial. E2 sigue siendo el último estado válido. CT2L E3
no se preparó. Cero reintentos.

## 2026-11-26 — Incorporación literal de E3 mediante aprobación explícita

Flexible v4 produjo en inferencia real una unidad de texto sin
sustituciones. La revisión observó fidelidad a la respuesta sobre
arbolado, con menor precisión terminológica de «planters» para
«alcorques». La sesión se detuvo en la espera normal de revisión.

El usuario autorizó expresamente incorporar la unidad literal. El
recibo vincula los hashes de autorización, propuesta y salida nativa.
La unidad E3 se incorporó sin cambiar el texto ni las unidades E0–E2.
Es una incorporación aprobada manualmente, con procedencia nativa y
sin recuperación administrativa de E3. La sesión es sintética, sin GT,
con recuperaciones asistidas en E1 y E2. CT2L E3 requiere su propia
autorización y queda pendiente la validación de una sesión autónoma.

## 2026-11-26 — CT2L E3 y cierre real de DialogueVPR

CT2L E3 `ID_LOCAL` completó el único
lanzamiento sobre 253 candidatos en CUDA FP32 con `direct_mmap`.
El postflight confirmó salida 0, cgroup retirado y StageLease liberado.
Jaccard@10 frente a E0/E1/E2 fue 4/16, 6/14 y 9/11. Jaccard@50
fue 38/62, 41/59 y 44/56. La sesión cerró con tres preguntas, cuatro
rankings y sus reservas Top-50. Chromium verificó el resultado E3
y el historial mediante SSE. La sesión sintética sin GT conserva
las recuperaciones asistidas de E1/E2 y la aprobación manual de E3.

## 2026-11-26 — Preparación offline de autonomía y abstención

La sesión cerrada se conservó byte a byte. Sus propuestas E1 y E2
siguen requiriendo la vía de revisión. La propuesta archivada de E3
queda fuera de la gramática acotada y conserva su aprobación manual.
El diagnóstico CLIP oficial se reprodujo con 200 de 300 posiciones.

La proyección offline a `refinement_result/v1` verificó los 253
candidatos y la reserva de 50, vinculados a los manifiestos F1/F4.
Se verificaron el CRS del catálogo, el hash del snapshot F2 y su
correspondencia con la procedencia F3. F2 y la fuente visual F4
tienen identidades distintas. No se ejecutó el verificador OSM.
El piloto H36 quedó predeclarado sin ejecución ni inferencias.

## 2026-11-26 — Admisión general offline y preflight de una sesión nueva

La regresión leyó los terminales nativos E1, E2 y E3. E1 y E2 conservan
su ruta de revisión por las sustituciones de v2/v3. Flexible v4 admitió
E3 en memoria con política general, las mismas cuatro unidades activas
y 200 de 300 posiciones de CLIP. Se comprobaron 314 JSON históricos
por SHA-256. Pasaron 103 pruebas localizadas de Python y 10 de frontend.

La sesión sintética `ID_LOCAL` se preparó con
Flexible v4, admisión general, abstención automática, B_adaptive (mínimo
9/10), hasta tres preguntas y Top-50 dinámico de CT2L exhaustivo. El
preflight de Qwen E0 `ID_LOCAL` registró
`PASS_NO_INFERENCE` y 188,53 MiB libres. El plan admite un solo
lanzamiento con cero reintentos. Chromium reabrió la sesión nueva y
mostró el estado de espera junto con el literal en el historial. Cero
nuevas inferencias.

## 2026-11-26 — CrossText2Loc E0 y preflight de DQ-Pilot Q1

La sesión sintética `ID_LOCAL` completó CT2L E0
`ID_LOCAL` con un lanzamiento real y cero
reintentos. Se conservó la consulta nativa de 60 posiciones CLIP con su
admisión operativa general. CUDA FP32 con `direct_mmap` puntuó los 253
candidatos y persistió el ranking exhaustivo y la reserva Top-50 con las
similitudes coseno originales. La sesión se excluye de la evaluación de
precisión geográfica.

El runtime midió 276,66 ms, con 275,36 ms de codificación y 0,56 ms de
ranking. El pico RSS del worker fue de 2,32 GiB. El preflight en vivo
superó las guardas. El postflight registró salida 0, ausencia de OOM,
cgroup eliminado, ausencia de procesos CUDA y liberación de StageLease.
El endpoint del frontend reprodujo las transiciones SSE 13–15. Firefox
mostró las mismas diez celdas en la API, la lista y el mapa, y confirmó
la selección en ambos sentidos.

Q1 `ID_LOCAL` quedó pendiente de autorización
con `PASS_NO_INFERENCE`, panel B_adaptive de 10/10 fotos independientes
de hasta 560 px y abstención automática activa. Hubo cero inferencias
Qwen nuevas. Sigue pendiente la validación real de Q1 y, si se genera
una pregunta, la incorporación de una respuesta libre.

## 2026-11-27 — Intento autónomo de DQ-Pilot Q1

El supervisor lanzó una vez Q1 `ID_LOCAL`
en la sesión sintética `ID_LOCAL`, tras
verificar los tres SHA-256 autorizados y obtener `PASS_NO_INFERENCE`
en vivo. El panel sellado cubrió 10/10 candidatos. Se mantuvieron CPU
BF16, SDPA, abstención automática y un límite de cgroup de 32 GiB.

El monitor detuvo la etapa `MODEL_LOADING` con `cgroup_memory_pressure`. El PSI del cgroup
aumentó 7.871 µs. La misma muestra registró 64 páginas adicionales
en cada contador global
`pgscan_direct` y `pgsteal_direct`. El preflight midió 87,41 GiB de
RAM disponible, 16 GiB de swap ocupada sin intercambio durante la
muestra, PSI avg10 de 0 y 158,88 GiB libres. El pico del cgroup
registrado por systemd fue 14,30 GiB y el RSS máximo observado por la
sonda del worker, 45,10 MiB. La unidad recibió SIGTERM unos 16 s después
de empezar. La transición SSE a `STOPPED_MEMORY` se publicó unos 41 s
después de pasar a la etapa de pregunta. La carga quedó incompleta y
no hubo TTFT, generación, salida nativa, pregunta ni abstención.

El postflight acreditó salida 15 sin OOM, cgroup eliminado, worker
liberado, ausencia de procesos CUDA y StageLease liberado.
SHA-256 del postflight:
`8ae04585b4b64f7e46d6153808af25107503c7b3875fd0285de00e278aec8f8f`.
Se preservaron E0 y el panel inicial. El histórico conservó 253
candidatos y Top-50 por etapa de E0 a E3, tres preguntas y tres respuestas.
La API sirvió 28 JPEG cuyos hashes coinciden con los del expediente.
Los 314 JSON históricos y los 28 JPEG mantuvieron su SHA-256 entre la
comprobación inicial y final. Chromium comprobó ambas URL, el historial,
las diez geometrías de cada Top-10 en MapLibre y la selección sincronizada
en ambos sentidos. La sesión autónoma mostró la parada por memoria sin
campo de respuesta y el endpoint SSE reprodujo `STOPPED_MEMORY` como
evento 18. Cero reintentos e inferencias adicionales.

## 2026-11-27 — Verificación SHA-256 de Q1 con retención reducida de caché

El checkout autónomo verifica los shards por bloques de 1 MiB con un
búfer reutilizable y `RWF_DONTCACHE`. El recibo de hashes permanece
compatible. La verificación, la carga de pesos, el preprocesado visual
y la generación tienen eventos separados y vinculados por tiempo
monotónico a las muestras de memoria.

Diez pruebas offline pasaron. La reproducción de Q1, Q2 y Q3 históricas
comparó los 132, 200 y 179 veredictos sellados y obtuvo `OK` en todos.
Q1 autónoma conservó `STOP/cgroup_memory_pressure` en la muestra 17.
El archivo de `MemoryGuard` conserva el SHA-256 archivado.

En ext4 de la PGX, tres mediciones por método y estado usaron archivos
sintéticos de 4 MiB más 123 bytes. Todos produjeron el mismo SHA-256.
Con 0 páginas residentes al inicio, la lectura anterior dejó 1.025
páginas residentes y la nueva dejó 0 en las tres mediciones. Con 1.025
páginas al inicio, ambas conservaron las 1.025. Las medianas en frío
fueron 2,91 y 3,36 ms respectivamente. La residencia se midió al
principio y al final. El ensayo carece de información sobre el pico
transitorio y el comportamiento de los shards reales.

La operación independiente `ID_LOCAL`
pasó el preflight vivo con cinco muestras, 89,07 GiB de RAM disponible,
158,68 GiB libres y cero bytes de shards leídos. El plan requiere
verificar 16.600.357.324 bytes en 17 archivos, incluidos cuatro shards,
bajo StageLease y el cgroup de 32 GiB. Los cinco auxiliares adicionales
coinciden con los identificadores de blob y revisión de su metadata
local y quedaron sellados por SHA-256. La validación real sigue pendiente
de autorización específica. Cero cargas, inferencias y reintentos.

## 2026-11-27 — Verificación real de shards y preparación de Q1

El preflight vivo del único lanzamiento autorizado pasó con cinco
muestras, 89,05 GiB de RAM disponible, 158,68 GiB libres, PSI avg10 de
cero y sin deltas bloqueantes. La operación
`ID_LOCAL` verificó los 17 SHA-256 y
16.600.357.324 bytes en 8,920 s (1,73 GiB/s). Se empleó
`RWF_DONTCACHE` con bloques de 1 MiB. Los cuatro shards tardaron
2,568, 2,284, 2,284 y 1,245 s de lectura respectivamente.

La residencia observada antes de leer cada shard y la observación
posterior al postflight sumaron 3.740.637 de 4.048.931 páginas en ambos
casos. Las cuatro cuentas individuales coincidieron. El ensayo acredita
la verificación con esa residencia inicial, parcialmente caliente.
El pico del cgroup fue 41,98 MiB según systemd y el RSS agregado
muestreado, 46,86 MiB. El máximo muestreado de memoria anónima fue
29,98 MiB y el de caché de archivos, 452 KiB. Las 11 muestras
registraron cero deltas de PSI, reclaim directo, swap y OOM.
Los contadores locales registraron 11.239 fallos de página, cero mayores,
sin incremento de `memory.events` ni reclaim de fondo. El postflight
confirmó código 0, cgroup retirado y StageLease liberado.

La nueva Q1 `ID_LOCAL` tiene preflight
`PASS_NO_INFERENCE` y espera autorización. Los JPEG y el recibo de
preprocesado se reutilizaron por hash. La operación detenida conserva su
expediente. Ambas sesiones siguen accesibles con los mismos resultados
y fotos verificados. Cero cargas de pesos, procesamiento de fotografías,
llamadas a generación, inferencias y reintentos.

## 2026-11-27 — Q1 bloqueada en el preflight vivo por la raíz del runtime

La autorización del plan `ID_LOCAL`
coincidió con los hashes sellados. El preflight vivo del servicio de
18088 rechazó la comprobación de archivos antes del muestreo de recursos.
El servicio resuelve el código nativo bajo `.runtime/mvp-native` y
el plan está sellado con `.runtime/mvp-general-development/native`.
Discrepan `run_dq_cpu_resident.py`, `run_dq_cpu_worker.py` y
`dq_pilot_gb10_runtime_v1.py`. El servicio publicó
`WORKER_INTERRUPTED` en SSE con la causa interna
`archivos del plan divergentes`.

No consta claim, unidad, arranque de worker, carga de modelo ni
postflight. La sesión autónoma conserva E0, 253 candidatos, Top-50,
Top-10 y panel 10/10. La demostración de 8080 y los expedientes sellados
conservaron sus hashes. El siguiente paso es vincular solo el servicio
autónomo al runtime del plan y verificar la vinculación antes de una
nueva autorización. Cero reintentos e inferencias.

## 2026-11-27 — Q1 superó la carga y terminó con abstención inválida

El único lanzamiento de `ID_LOCAL` pasó
el preflight vivo con 90,01 GiB de RAM disponible, 158,67 GiB libres
y cgroup de 32 GiB. Verificó los cuatro shards y 16.584.414.544 bytes
con `RWF_DONTCACHE` en 8,939 s. La residencia inicial fue de 3.740.637
páginas de los shards (92,38 %). Cargó el modelo en 3,961 s y preparó
las diez imágenes en 43,64 ms. La entrada tuvo 3.566 tokens, incluidos
3.000 visuales. TTFT de 92,804 s, generación de 97,474 s, siete tokens
generados y 113,278 s de vida del worker. El SSE publicó la parada
130,990 s después de entrar en la etapa de pregunta.

La salida completa fue `<no_useful_question>`. La generación registró
`eos_or_stop_token`. La validación rechazó el bloque incompleto por
`native_output:invalid_flexible_decision`. La sesión quedó en
`stopped/INVALID_ABSTENTION`, sin pregunta ni cierre por abstención.
E0 conserva el ranking de 253 candidatos, reserva Top-50 y panel 10/10.

Picos de memoria de 17,24 GiB de RSS agregado y 3,70 GiB de cgroup.
La memoria anónima y la caché de archivos alcanzaron 2.497,20 y
1.167,90 MiB respectivamente. Las 108 muestras quedaron en `OK`,
con cero incrementos de PSI local o global, reclaim, intercambio y
`memory.events`. El cgroup registró 3.050.801 fallos de página, 2.495
mayores. El postflight confirmó salida 1 por rechazo de la salida,
sin OOM, cgroup retirado y StageLease liberado. Una carga y una
generación autorizadas. Cero reintentos e inferencias adicionales.

## 2026-11-27 — Diagnóstico de EOS y abstención compacta v2

En Q1 `ID_LOCAL`, el código asignó
`eos_or_stop_token` porque el último ID generado pertenecía a
`[151645, 151643]`. La parada estructural requería un bloque íntegro
en el sufijo generado y se excluía al recibir EOS. No se archivaron
los siete IDs exactos. La retokenización de la salida visible produce
seis tokens y cualquiera de los dos EOS da la misma cadena al omitir
especiales. El ID exacto sigue indeterminado. La métrica registra siete
tokens sobre un límite de 1.024. El fallo ocurrió al validar una salida
incompleta. Las métricas de ejecución técnica se conservan en la
entrada anterior, con 566 tokens de entrada restantes tras los 3.000
visuales.

El original de DQ-Pilot y las tres preguntas históricas se centran en
la salida `<think>…</think><question>…</question>`. La extensión v1
exigía una segunda estructura XML, un motivo y un bloque de razonamiento
también para abstenerse. La versión `dq-flexible-abstention-v2` mantiene
la rama histórica de pregunta. La rama de abstención admite una única
línea `ABSTENER: <motivo>` con vocabulario cerrado y fin por EOS.
Una etiqueta, un motivo parcial, una salida mixta o una secuencia
truncada se rechazan. La nueva telemetría privada conserva los IDs,
sus decodificaciones, el último ID, EOS y PAD efectivos y la decisión
del criterio estructural.

Cincuenta pruebas focalizadas pasaron. Las tres preguntas archivadas
se volvieron a proyectar con el mismo texto público. La Q1
`ID_LOCAL` conserva E0 y panel 10/10 y
pasó el preflight de preparación desde 18088. Las pruebas offline
acreditan el contrato. El comportamiento del modelo con el prompt
v2 queda pendiente de la ejecución autorizada. Cero inferencias,
cargas de pesos y reintentos.

## 2026-11-27 — Q1 compacta v2 detenida por referencia a la imagen

Q1 `ID_LOCAL` pasó el preflight vivo bajo
StageLease con el runtime sellado, cinco muestras, 89,97 GiB de RAM
disponible, PSI de memoria avg10 de 0,00 % y cgroup de 32 GiB. La
verificación SHA-256 del propio lanzamiento cubrió los cuatro shards
(16.584.414.544 bytes) en 8,314 s con `RWF_DONTCACHE` y búfer de 1 MiB.

DQ-Pilot generó un bloque de pregunta completo. El criterio estructural
`question_block_closed` coincidió en el token 98 (ID 397). El validador
operativo rechazó la referencia «en la imagen» con
`question:internal_or_ambiguous_reference`. El SSE 36 publicó
`stopped/INVALID_QUESTION`. Firefox confirmó el aviso de rechazo y los
diez candidatos visibles, sin formulario de respuesta. La sesión
conservó E0, el ranking exhaustivo de 253 candidatos, el Top-50 y el
panel 10/10. Quedan pendientes la abstención válida en ejecución real,
la publicación de una pregunta válida en este perfil y las respuestas
libres autónomas.

La carga duró 3,229 s, la preparación visual 46,710 ms y el TTFT
92,640 s. De los 3.592 tokens de entrada, 3.000 fueron visuales. La
generación de 98 tokens duró 169,286 s. Transcurrieron 200,479 s desde
la entrada en la etapa de pregunta hasta el SSE de parada. Picos
observados de 17,19 GiB de RSS y 2,50 GiB de cgroup. El MemoryGuard
registró 173 muestras en cada monitor, todas en `OK`, sin incrementos
observados de PSI global o local, reclaim, swap ni `memory.events`.
El postflight acreditó salida 1 por rechazo de validación, sin OOM,
cgroup retirado y StageLease liberado.

El expediente nuevo está en
`.runtime/mvp-general-development/operations/ID_LOCAL/`.
`execution/private/native-output.json` conserva la salida y
`execution/private/generation-metadata.json` los IDs y decodificaciones.
`execution/host-decision.json` registra el rechazo. Los monitores
están en `dq56-control/` y el preflight vivo y el postflight en
`state/<sha256-operación>/intent.json` y `decision.json`, respectivamente.
Un lanzamiento, una carga, una generación y cero reintentos.

## 2026-11-27 — Q1 preparada con instrucciones dirigidas al testigo

El panel sellado tiene contrastes potenciales entre calles estrechas, plazas
abiertas, soportales, fachadas y vegetación. Varios encuadres muestran solo
un tramo de calle, por lo que la visibilidad desde el punto de vista del
testigo sigue siendo incierta. El prompt anterior pedía contraste y aludía
a imágenes internas, pero dejaba implícito que toda pregunta debía referirse
al lugar físico y evitar solicitudes generales o repetidas.

`dq-flexible-observer-v1` agrega una instrucción de sistema para elegir un
contraste visible y concreto, pedir información aún desconocida y dirigir la
pregunta al testigo. Mantiene el formato histórico y `dq-flexible-abstention-v2`.
Las tres preguntas archivadas conservan su proyección. Las comprobaciones
offline confirmaron el rechazo histórico, los duplicados exactos y la
admisión de preguntas que profundizan en un atributo conocido. El validador
operativo se conserva. Puede dejar pasar formulaciones genéricas y menciones
como «el panel». La novedad y la capacidad discriminativa siguen sujetas a
valoración semántica.

Q1 `ID_LOCAL` obtuvo `PASS_NO_INFERENCE` desde
la API de 18088 en la sesión `ID_LOCAL`. E0,
el ranking exhaustivo, la reserva Top-50 y las diez fotos conservan sus
identidades. El expediente de `INVALID_QUESTION` queda archivado. La nueva
operación espera autorización específica. Cero arranques de worker de
inferencia, cargas de pesos e inferencias.

## 2026-11-27 — Q1 con instrucciones al testigo vuelve a ser rechazada

Q1 `ID_LOCAL` pasó el preflight vivo con
`dq-flexible-observer-v1` y `dq-flexible-abstention-v2`. StageLease estaba
libre. El servicio acreditó el runtime sellado, cinco muestras, 89,98 GiB
de RAM disponible, PSI avg10 de 0,00 % y cgroup de 32 GiB.

El modelo generó un bloque de pregunta completo y terminó por
`question_block_closed` en el token 112 (ID 397). Volvió a preguntar cómo
estaba pavimentada la plaza «en la imagen» y añadió una aclaración abierta.
El validador rechazó la referencia interna con
`question:internal_or_ambiguous_reference`. El SSE 43 publicó
`stopped/INVALID_QUESTION` a las 17:55:03 CET. Se conservaron E0,
los 253 candidatos, el Top-50, el Top-10, el panel y los expedientes previos.

El worker verificó los cuatro shards en 8,323 s con `RWF_DONTCACHE` y
búfer de 1 MiB. Carga de pesos de 3,235 s, preprocesamiento visual de
50,884 ms, entrada de 3.857 tokens con 3.000 visuales, TTFT de 104,066 s
y generación de 191,959 s. Ventana monitorizada de 205,691 s y
222,801 s desde la etapa Q1 al SSE final. Picos muestreados de 17,31 GiB
de RSS y 2,61 GiB de cgroup. Los dos monitores registraron 194 muestras
cada uno en `OK`, con cero incrementos de PSI local o global, reclaim,
swap y `memory.events`. El postflight acreditó salida 1 por validación,
sin OOM, con cgroup retirado y StageLease liberado.

La salida completa, los IDs, las decodificaciones, el rechazo y las trazas
quedan en `.runtime/mvp-general-development/operations/ID_LOCAL/`.
Un lanzamiento, una carga, una generación y cero reintentos. La
configuración histórica de generación queda como alternativa de cierre
pendiente de autorización. La validación de abstención puede continuar
por separado en el piloto previsto.

## 2026-11-27 — Q1 de respaldo con generación histórica preparada

Los tres expedientes de pregunta de la sesión
`ID_LOCAL` coinciden en el prompt Flexible
en español, el mensaje de tarea, el índice 2, la semilla 42, el perfil
B_adaptive y los parámetros de generación. El SHA-256 del prompt de
sistema es `15c9c1acc75d72117ae81686abc41ae073a18e047a1b6488b70224fd72042ff3`.
Las tres preguntas mantienen su proyección pública bajo el validador actual.
La operación nueva conserva el contexto literal y las fotos de la sesión
autónoma.

La política `historical-question-fallback-v1` queda ligada al snapshot
previo mediante un recibo de linaje. Se desactivó la abstención en la
sesión y en el servicio de 18088 con una configuración temporal del servicio.
La rama de pregunta sigue usando el criterio histórico de cierre y registra
IDs de tokens y decodificaciones en el expediente privado. Se mantienen
Flexible v4, admisión general, runtime CPU y guardas.

Una pregunta inválida con liberación acreditada finaliza la continuación
como `completed/INVALID_QUESTION` conservando el último ranking, la reserva
y las rondas efectivamente completadas. El rechazo se conserva en su
expediente. Los fallos de recursos, de ejecución y de liberación conservan
sus estados propios. Se mantiene el cierre voluntario y el máximo de tres
rondas. La proyección offline `refinement_result/v1` con los manifiestos
sellados de E0 entregó 253 candidatos y un Top-50 con cero turnos.

Q1 `ID_LOCAL` obtuvo
`PASS_NO_INFERENCE` desde 18088 y espera autorización específica en la
misma sesión autónoma. El expediente nuevo conserva el snapshot previo
y la comprobación offline de handoff. Cero inferencias, cargas de pesos
y reintentos.

## 2026-11-27 — Q1 histórica interrumpida por MemoryGuard

La operación `ID_LOCAL` superó el
preflight vivo con 89,90 GiB de RAM disponible, PSI avg10 de 0,00 %,
StageLease libre y cgroup de 32 GiB. El runtime sellado usó la rama
histórica de preguntas con abstención desactivada. Verificó 16.584.414.544
bytes de cuatro shards en 8,320 s con `RWF_DONTCACHE` y búfer de 1 MiB.
La carga duró 3,191 s y la ventana de preprocesamiento visual hasta
generación, 530,776 ms. La entrada sellada era de 3.480 tokens, 3.000
visuales.

MemoryGuard detuvo la ejecución 3,782 s después de entrar en generación
por `cgroup_memory_pressure`. El supervisor registró
`host_resource_guard`. La muestra final registró PSI local de 5.891 µs
en `some` y `full`, PSI global de 5.916 y 5.872 µs, y reclaim directo
global de 30.327 páginas escaneadas y 30.318 recuperadas. El reclaim
directo local y todos los contadores de `memory.events` quedaron en
cero. Los dos monitores registraron 17 muestras cada uno. Los picos
muestreados fueron 2,32 GiB de RSS y 1,72 GiB de cgroup. El worker usó
0 B de swap y el swap del host se mantuvo estable.

El journal quedó en `GENERATE_STARTED` sin salida nativa ni decisión
del validador archivada. El postflight acreditó cierre, cgroup retirado,
código de salida 15, ausencia de OOM y StageLease liberado. El SSE 50
publicó `stopped/STOPPED_MEMORY` 41,283 s después de entrar en Q1. E0,
los 253 candidatos, el Top-50, el Top-10 y el panel 10/10 se
conservaron. Este fallo de recursos conserva su estado específico.
El cierre técnico por pregunta inválida, el handoff y la preparación
condicional de otra sesión no se activaron. Hubo una carga, una
generación iniciada, cero reintentos y cero inferencias adicionales.

## 2026-11-27 — Última Q1 histórica preparada tras presión transitoria

La revisión se limitó al intervalo de parada de
`ID_LOCAL` y a los primeros segundos de
generación de `ID_LOCAL` y
`ID_LOCAL`. En los 1,056 s entre la última
muestra estable y el STOP, MemAvailable pasó de 88,213 a 88,369 GiB.
El cgroup subió de 1,689 a 1,721 GiB y el RSS de 2,219 a 2,322 GiB.
La memoria anónima pasó de 1,668 a 1,698 GiB y la caché de archivos
se mantuvo en 1,848 MiB.

El STOP ocurrió a +3,782 s de GENERATION y concentró los incrementos
de PSI local (5.891 µs en some y full), PSI global (5.916 y
5.872 µs) y reclaim directo global (30.327 páginas escaneadas,
30.318 recuperadas). El reclaim directo y kswapd del cgroup,
la actividad de swap y memory.events permanecieron en cero. El
monitor global no capturaba los contadores kswapd. El primer
postflight llegó 8,251 s tras el STOP, con el cgroup retirado.
Las cinco muestras posteriores conservaron los contadores globales
de reclaim y MemAvailable entre 89,889 y 89,985 GiB.

En la misma ventana, los dos controles alcanzaron cerca de 2,51–2,53
GiB de RSS y 1,90–1,91 GiB de cgroup, sin incremento de PSI o reclaim.
Los contadores acreditan un episodio breve a escala del host y espera
dentro del cgroup. No permiten atribuir el reclaim global a un PID.
El journal quedó en GENERATE_STARTED y no acredita el primer token.
La evidencia no justifica cambios de código o guardas.

La Q1 `ID_LOCAL` conserva el prompt
histórico, la abstención desactivada, el panel sellado y E0. Se
vinculó el recibo de preprocesado ya existente al nuevo identificador
y la API activa de 18088 publicó `PASS_NO_INFERENCE`. La operación
espera autorización. Cero inferencias, cargas de modelos y reintentos.

## 2026-11-27 — Cierre del experimento de abstención automática

Se investigó si una decisión explícita de no preguntar podía evitar
rondas de escaso valor con el ranking intacto. Se exploraron
`dq-flexible-abstention-v1` con bloques XML y la variante compacta v2
`ABSTENER: <motivo>`, con vocabulario cerrado. Las pruebas offline
acreditaron el procesamiento de formatos y transiciones. En la sesión
autónoma la variante XML produjo una etiqueta incompleta
(`ID_LOCAL`). La v2 y la revisión de
instrucciones al testigo produjeron dos preguntas inválidas por referencia
interna (`ID_LOCAL` y
`ID_LOCAL`). Estos expedientes no permiten
estimar la calidad de la abstención, las falsas abstenciones ni su ahorro.

El posterior `STOPPED_MEMORY` de
`ID_LOCAL` ocurrió con abstención desactivada
durante la generación histórica. La telemetría acreditó presión
transitoria y el origen exacto queda indeterminado. El piloto de abstención
H36 se cancela en estado de protocolo, sin operación sellada ni lanzamiento.
El código y la evidencia se conservan como antecedentes experimentales.
[Decisión de alcance](DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr).

## 2026-11-27 — Última Q1 histórica y cierre de la campaña autónoma

La operación `ID_LOCAL` superó el preflight
vivo con 89,95 GiB disponibles, PSI avg10 de 0,00 %, StageLease libre
y cgroup de 32 GiB. Usó el prompt histórico con abstención desactivada.
Verificó cuatro shards con `RWF_DONTCACHE` y búfer de 1 MiB en 8,427 s.
La carga duró 3,442 s y la ventana visual hasta generación, 503,003 ms.
La entrada sellada era de 3.480 tokens, 3.000 visuales.

A +14,148 s de GENERATION, MemoryGuard registró `host_swap_or_oom`
por un incremento global de dos páginas en `pswpin`. Los indicadores
de OOM, PSI y reclaim permanecieron sin incrementos. El worker tenía
0 B de swap. El origen exacto del incremento global queda indeterminado.
La parada anterior también ocurrió con la abstención desactivada, con
una señal de presión distinta. No hay inferencia causal sobre el prompt.

Cada monitor registró 27 muestras y el máximo muestreado fue de
2,71 GiB de RSS y 1,86 GiB de cgroup. El journal quedó en
GENERATE_STARTED, sin salida nativa ni validación. El postflight
acreditó cierre, código 15, cgroup retirado y StageLease liberado.
El SSE 57 publicó `stopped/STOPPED_MEMORY` a las 18:15:14 CET,
52,007 s después de entrar en Q1. La sesión conserva E0, el ranking
exhaustivo de 253 candidatos, Top-50, Top-10 y panel 10/10.
Cero rondas completadas, un lanzamiento y cero reintentos.

La campaña sobre esta descripción queda cerrada y la sesión conserva
su estado de recursos. Se preparó el arranque de una única sesión de
desarrollo para respuestas libres con H26, primer caso del orden
predeclarado. Su UUID es `ID_LOCAL`. La
selección usó la descripción congelada sin consultar resultados ni GT.
La sesión nueva quedó sin iniciar y sin autorización.

## 2026-11-27 — H26 iniciada y detenida en el preflight de Qwen E0

La API activa de 18088 creó la única sesión independiente de desarrollo
`ID_LOCAL` con el literal congelado de H26,
el primer caso de la cohorte predeclarada. Se mantuvieron admisión
general, B_adaptive con mínimo 9/10, reserva de 50 y abstención
desactivada. La sesión anterior conserva `stopped/STOPPED_MEMORY`.

La operación Qwen E0 `ID_LOCAL` se selló
con SHA-256 de operación
`dc2ceb52ebc9da247d8da47eefce24a2a2010fc1d9263df785d19247c23a8192`
y de plan
`8848bf69b5d12b4593911cb9953c192cb05f7c4c6ac04bcf4a023740a46402fc`.
El preflight del servicio devolvió «PSI excedido». Quedó
`stopped/PREFLIGHT_FAILED`, con recibo de error y sin recibo conforme
ni solicitud de autorización. StageLease quedó libre. Cero arranques,
cargas de modelos, inferencias y reintentos. La validación real de
respuestas libres queda pendiente.

## 2026-11-27 — H26 recupera el preflight de Qwen E0

El primer recibo solo registra «PSI excedido». La comprobación de Qwen
exige que el máximo global de some y full avg10 sea inferior a 0,10 %.
El recibo fallido carece de la muestra individual y de los contadores
contemporáneos. En la inspección de lectura de 18:26 CET, siete muestras
en 12 s registraron PSI 0,00 %, swap sin actividad y reclaim directo y
kswapd sin incrementos. MemAvailable estuvo entre 89,84 y 89,89 GiB.
StageLease estaba libre y los cgroups históricos del proyecto estaban
vacíos. La atribución del fallo a un proceso queda indeterminada.

Se preparó una única operación nueva, `ID_LOCAL`,
en la misma sesión H26 `ID_LOCAL`. Conserva
el literal, el plan de recursos y la configuración funcional. La API
de 18088 emitió `PASS_NO_INFERENCE`, con PSI 0,00 %, StageLease libre
y mínimos de 89,88 GiB disponibles en la ventana de host y 89,79 GiB
en la política A. El expediente fallido se conserva. Qwen E0 espera
autorización específica. Cero arranques, cargas e inferencias.

## 2026-11-27 — Qwen E0 de H26 detenido durante prefill

La operación `ID_LOCAL` pasó el preflight
vivo en 18088, con StageLease libre, PSI global de 0,00 % y mínimos
de RAM disponible de 88,97 GiB en la ventana del host y 89,04 GiB
en la política A. El único lanzamiento preparó 606 tokens Qwen,
terminó `from_pretrained` e inició prefill.

A 0,126 s del inicio de prefill, la política B detuvo la operación
por «swap global». El host registró `pswpout` de +15 páginas (60 KiB)
con tolerancia de cero y `pswpin` sin incremento. La misma muestra
registró 74.714 páginas escaneadas y 74.556 recuperadas por reclaim
directo del host. El worker tenía 944,29 MiB de RSS y el cgroup
867,75 MiB y 0 B de swap, con contadores locales de swap y OOM a
cero. No se atribuye el swap global al worker. Quedaron sin registrar
el primer token, la salida nativa, la admisión y la auditoría CLIP.

El postflight confirmó cierre con código 143, cgroup retirado y
recursos liberados. El SSE 10 publicó `stopped/STOPPED_MEMORY` a las
18:30:41 CET. CrossText2Loc E0 quedó sin preparar. Se conservan el
literal congelado, los expedientes y el alcance acordado. Cero
reintentos e inferencias adicionales.

## 2026-11-27 — Revisión del bloqueo recurrente de recursos

La comparación reutiliza los expedientes de PSI local y swap-in de
DQ-Pilot, el preflight H26 rechazado por PSI y el STOP de Qwen E0
durante prefill por 15 páginas de swap-out global. Las guardas actuaron
según su configuración y el postflight acreditó las liberaciones
correspondientes. El consumo muestreado y los contadores no demuestran
agotamiento de memoria del worker ni permiten atribuir los pulsos
globales a un proceso. Los cuatro episodios ocurrieron con abstención
automática desactivada.

H26 conserva `stopped/STOPPED_MEMORY` y sus expedientes. DialogueVPR
cuenta con un recorrido histórico de tres rondas y la incorporación
autónoma de una respuesta libre sigue pendiente. Se propone una reserva
coordinada y una comprobación acotada antes del gate vigente. Cero
preparaciones de inferencia, cargas, lanzamientos y cambios de guardas.
[Comparación y propuesta](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-bloqueo-recurrente-en-la-pgx-compartida).

## 2026-11-27 — Verificación comparada del checkpoint Qwen3-8B

La operación de solo lectura `ID_LOCAL` verificó
los **16.397.459.696 B de 14 archivos** del snapshot de Qwen3-8B con ambos
lectores. Los SHA-256 individuales y el manifiesto
`d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`
coincidieron. Se ejecutó primero `RWF_DONTCACHE`. Al empezar cada lectura
había 3.890.267 de 3.999.397 páginas residentes, con igualdad también por
shard. El lector convencional dejó 109.130 páginas adicionales en caché.

El tiempo fue 7,96 s con el lector convencional y 7,89 s con el optimizado.
El pico del cgroup fue 459,8 frente a 30,5 MiB y su caché final, 426,8 MiB
frente a 72 KiB. Los deltas de PSI global y local, reclaim directo, swap
y eventos de límite u OOM fueron cero en ambos casos. El postflight
confirmó salida 0, cgroup retirado y StageLease libre. La comparación
registró cero cargas de modelos y cero inferencias. Su alcance fue la
verificación SHA-256. La incidencia sobre prefill se evalúa por separado.
Recibo convencional (evidencia local) ·
Recibo optimizado (evidencia local) ·
Terminal (evidencia local).

## 2026-11-27 — H26 con el verificador optimizado

El único lanzamiento autorizado, `ID_LOCAL`,
verificó el snapshot en el preflight vivo con `RWF_DONTCACHE`, en 7,56 s,
sin incrementos de PSI, swap ni reclaim directo. Las 3.999.397 páginas
de los shards ya estaban residentes y seguían residentes al terminar la
carga del modelo. Qwen entró en prefill con 606 tokens y se detuvo 2,392 s
después por «PSI reciente excedido». No se registró un primer token.

La muestra de parada registró 33.971 µs de PSI global `some`, 33.331 µs
`full` y reclaim directo global de 17.649 páginas escaneadas y 17.643
recuperadas. El cgroup acumuló 33.944 µs de PSI `some` desde la entrada
a prefill, con cero fallos mayores, reclaim directo, swap y eventos de
límite u OOM. La atribución del reclaim global queda indeterminada.
El postflight inicial retuvo StageLease con PSI avg10 de 0,18 %. La
reconciliación acreditó salida 143, cgroup retirado y StageLease libre
sin modificar el terminal inicial. Cero reintentos.
Expediente (evidencia local).

## 2026-11-27 — Qwen E0 de H26 completado con CPU 8/1

La operación `ID_LOCAL` de la sesión H26
`ID_LOCAL` completó una generación Qwen3-8B
CPU BF16. Usó 8 hilos intra-op, 1 inter-op, OpenMP limitado a 8, verificación
de checkpoint con `RWF_DONTCACHE` e instrumentación de fases y CPU. Se
verificaron los recibos del expediente y se conservó la descripción original.

| Medida observada | Valor |
|---|---:|
| Tokens de entrada y salida | 606 y 138 |
| Terminación | EOS |
| Carga `from_pretrained` | 355 ms |
| Tiempo al primer token (TTFT) | 112,69 s |
| Generación completa, incluido el prefill | 153,12 s |
| RSS al primer token | 15,09 GiB |
| PSS de archivo al primer token | 14,39 GiB |
| PSS anónima al primer token | 719 MiB |
| Hilos con actividad CPU | 8 en cada uno de los 89 intervalos comparables |
| Admisión general | Satisfactoria |
| Auditoría CLIP | `READY_FOR_CT2L`, 125/300 posiciones ocupadas |
| Postflight | Conforme, proceso cerrado, cgroup retirado y StageLease liberado |

El resultado demuestra viabilidad operativa en esta sesión y en las
condiciones observadas. La contribución causal del paralelismo o del lector
de checkpoint queda pendiente de un experimento controlado. El TTFT y los
153,12 s de generación quedan como referencias de latencia para la fase de
optimización. Expediente de Qwen E0 (evidencia local)
· Recibo CLIP E0 (evidencia local).

## 2026-11-28 — Preflight de reanudación manual de CrossText2Loc E0 en H26

El intento `ID_LOCAL` quedó en
`PREFLIGHT_FAILED`. El expediente conservó «Preflight no conforme» y el plan
sellado. El criterio exacto, su valor y la muestra quedan indeterminados.
Se verificaron los expedientes anteriores y la liberación de Qwen, StageLease
y el recibo CLIP. La reanudación reutilizó la consulta admitida en la misma
sesión, con búsqueda exhaustiva sobre 253 candidatos, cosenos con
normalización L2, reserva 50 y ambos cortes de 10 según D099, sin GT.

El único preflight nuevo fue `PASS_NO_INFERENCE` a las 15:35:07 CET.
Las cinco muestras registraron PSI avg10 máximo de 0,00 %, un mínimo de
90,12 GiB de RAM disponible, cero deltas bloqueantes y ausencia de procesos
CUDA y modelos residentes en Ollama. La operación
`ID_LOCAL` quedó en `awaiting_authorization`.
Cero arranques, cargas de modelos e inferencias nuevas. La autorización
exclusiva previa de PGX venció el 27 de noviembre a las 23:59 CET.
Petición específica y hashes (evidencia local).

## 2026-11-28 — CrossText2Loc E0 de H26 detenido por MemoryGuard

**VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS.** Se reutilizó
la interpretación E0 admitida en `ID_LOCAL`.
La validación offline cotejó el terminal de Qwen E0, la admisión general,
la consulta CT2L y las 125/300 posiciones ocupadas según el recibo CLIP.
Se emitió un permiso delegado de un solo uso para
`ID_LOCAL` en PGX compartida. El preflight vivo
verificó las huellas, StageLease y el runtime CT2L CUDA FP32 con carga
directa. El plan conservó D004 exhaustivo (253 candidatos), cosenos con
normalización L2, reserva 50 y cortes de 10.

| Medida o comprobación | Resultado |
|---|---|
| Preflight vivo | 90,12 GiB mínimos disponibles, PSI avg10 de 0,00 %, deltas bloqueantes vacíos |
| Aviso a 9,37 s de monitor | +53 páginas escaneadas y +53 recuperadas por reclaim directo global |
| STOP a 11,44 s de monitor | `reclaim_without_budget` durante `transfer_model_to_device`, +238 páginas escaneadas y +238 recuperadas tras una muestra intermedia limpia |
| Recursos en la muestra de STOP | 86,24 GiB disponibles, PSI avg10 de 0,00 %, 2.146.148.352 B de memoria del cgroup y 661.659.648 B de RSS pico del worker. Deltas locales de reclaim, swap global y OOM iguales a cero |
| Postflight | Contenedor terminado con código 143, cgroup retirado, CUDA liberada y StageLease libre |
| Chromium en 8080 | MapLibre listo, estado recuperado al recargar y reproducción SSE de 36 (`retrieval`) y 37 (`stopped`) |
| Pruebas offline focalizadas | 12 superadas, incluidos contratos de recuperación, parada supervisada y handoff |

Se reprodujo el disparo de la guarda con las muestras registradas. La
coincidencia temporal identifica la fase del worker. La procedencia
del reclaim global queda indeterminada. El expediente conserva un
lanzamiento, cero reintentos, ningún ranking ni reserva publicada y
cero preguntas y respuestas. El handoff `refinement_result/v1` sigue
pendiente. La campaña es funcional y no aporta métricas de precisión.
Autorización delegada y telemetría (evidencia local)
· Recibo de validación (evidencia local).

## 2026-11-28 — Recuperación de H26 con transferencia textual

**VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS.** En la sesión
`ID_LOCAL` se reanudó CT2L E0 desde Qwen
admitido y CLIP 125/300. Se seleccionó una intervención en CUDA FP32
porque `CLIP.encode_text` solo usa la torre visual para consultar su dtype.
Se mantienen el checkpoint y su SHA-256 completo, la arquitectura meta,
el mmap y la asignación estricta. Los pesos visuales quedan mapeados en
CPU. Los embeddings cartográficos se reutilizan y se puntúan las 253
celdas con normalización L2.

La fixture offline comparó el cargador anterior con el nuevo y obtuvo
embeddings, cosenos y orden idénticos en tres consultas sobre 253
vectores. Se observó la selección de parámetros mediante un destino meta.
Los metadatos reales contabilizan 1.217.175.552 B de pesos visuales que
ya no se transfieren. Este contraste no mide equivalencia numérica entre
CPU y CUDA con el checkpoint completo.

La operación `ID_LOCAL` pasó el preflight
vivo y terminó `SUCCEEDED` con postflight conforme. La transferencia de
pesos textuales duró 2,259 s y terminó con 495.286.272 B asignados y
553.648.128 B reservados en CUDA. Pico RSS registrado de 1.594.232.832 B.
Se verificaron los 253 cosenos ordenados, el Top-50 persistente y el
corte Top-10 de la sesión. DQ-Pilot seleccionó nueve fotografías.
[Carga textual](../fases/05_experimentos/CT2L/parches/dialogue_ct2l_text_only.patch) ·
Recibo offline (evidencia local) ·
Expediente E0 (evidencia local).

En Q1, la operación `ID_LOCAL` completó la
verificación SHA-256 de cuatro shards, la carga y el preprocesado. En
generación, MemoryGuard registró `cgroup_memory_pressure`, con +61
páginas de reclaim directo local, ~22,86 ms de PSI local acumulado y
un aumento simultáneo de `anon_thp` de 817.889.280 B. La relación causal
queda abierta. El postflight verificó cgroup retirado y StageLease libre.
El ajuste de recuperación desactiva THP solo en el worker H26. Una
prueba local con una región de 8 MiB y `MADV_HUGEPAGE` observó 8 MiB de
THP antes del ajuste y 0 después. El preflight real verificó el ajuste
con el mismo panel, modelo y parámetros de generación.
[Ajuste THP](../fases/05_experimentos/DialogueVPR/parches/dialogue_h26_dq_thp.patch) ·
Expediente del primer Q1 (evidencia local).

### Parada de Q1 con THP desactivado en el worker

La nueva Q1 `ID_LOCAL` conservó el
ranking, las nueve vistas, el prompt y los parámetros de generación
del primer expediente. El preflight dentro del sandbox y la traza del
worker acreditaron THP desactivado. En las 45 muestras del monitor
`anon_thp` se mantuvo en 0 B. A los 31,486 s de generación se observó
`cgroup_memory_pressure` con +64 páginas de reclaim directo local y
+138 µs de PSI local acumulado. El pico RSS muestreado fue 5.839.720.448 B.
El postflight acreditó la retirada del cgroup y la liberación de StageLease.
La operación terminó `STOPPED_MEMORY` antes de producir una pregunta.

Chromium recargó la misma sesión, mostró diez candidatos de E0 sobre
MapLibre y reprodujo por SSE `question` (53) y `stopped` (54).
La reserva completa conserva 50 filas. Pasaron cuatro pruebas focalizadas
de reanudación y contratos de sesión. La campaña sigue pendiente desde Q1.
Expediente de Q1 recuperada (evidencia local) ·
Recibo Chromium (evidencia local).

### DQ-Pilot Q1 de H26 con paralelismo 8/1

La sonda en el sandbox de DQ-Pilot, sin cargar el modelo, reprodujo
20 hilos intra-op, 20 inter-op y OpenMP sin límite explícito.
Las ejecuciones previas de Q1 no registraron actividad por hilo.
H26 usa 2.580 tokens visuales y 3.236 totales. H33 completó Q1 con
2.800 y 3.235, respectivamente. Las observaciones no aíslan el
paralelismo como causa de las paradas anteriores.

Se conservó THP desactivado dentro del worker y se limitó PyTorch a
8/1 y OpenMP a ocho. El parche reutiliza la configuración y el muestreo
ligero de Qwen. Una fixture BF16 en el sandbox confirmó configuración,
igualdad de la salida al instrumentar y orden de las marcas. Pasaron
tres pruebas focalizadas de reanudación. La operación
`ID_LOCAL` verificó en el preflight los
activos sellados y la identidad de las nueve vistas, el modelo, el
prompt y los parámetros de generación. El worker confirmó 8/1 antes
de cargar los pesos.

| Medida | Resultado |
|---|---|
| Carga del modelo | 2,665 s |
| Encoder visual | 16,901 s, ocho hilos con actividad en las ocho muestras de esa fase |
| Prefill textual observado | 48,402 s, ocho hilos activos en 21 muestras y nueve en 3 |
| Pico RSS muestreado | 11.008.823.296 B |
| Muestra de la parada | 1.755.963.392 B anónimos, 530.513.920 B de archivo, 0 B `anon_thp` |
| MemoryGuard | `host_psi_with_global_direct_reclaim`. +1.041 páginas escaneadas y recuperadas globalmente, +57/+58 µs de PSI global some/full. Deltas de reclaim, PSI y eventos locales iguales a cero en esa muestra |
| Postflight | Retirada del cgroup y liberación de StageLease verificadas |
| Chromium | Estado detenido recuperado en revisión 60. Top-10 de E0 visible tras recarga y SSE 59–60 reproducido |

El prefill quedó censurado antes del primer token. La evidencia no
atribuye el reclaim global al worker ni respalda reducir las vistas.
El expediente conserva el único lanzamiento y los dos terminales
anteriores de Q1. B-11 permanece activo.
[Parche 8/1](../fases/05_experimentos/DialogueVPR/parches/dialogue_h26_dq_parallelism.patch) ·
Validación (evidencia local) ·
Resumen por fases y postflight (evidencia local) ·
Recibo Chromium (evidencia local).


## 2026-11-28 — OSM y VLM independientes sobre E0

Validación técnica con DialogueVPR desactivado y sin GT. Expediente
`ID_LOCAL`. La interpretación de Qwen E0 y la
recuperación exhaustiva CT2L provienen de la sesión H26
`ID_LOCAL`. Se verificaron manifiestos, 253
cosenos, reserva Top-50 y Top-10. SHA-256 del archivo H26 antes y después
`efffe180285eb86e524795c4940efcc79dca02867ec1cd8deaee1abb390f5540`.
Se mantuvieron su panel de nueve vistas, auditoría CLIP 125/300 y estado
`STOPPED_MEMORY` en Q1.
Expediente derivado (evidencia local).

### Extracción y verificación OSM

El primer arranque `ID_LOCAL` terminó en
`FAILED` antes de cargar el modelo. La ruta del script montado no tenía
el segundo directorio padre esperado. Se corrigió y se comprobó el
bootstrap con la ruta interna. El postflight del primer arranque verificó
el cierre. El paquete corregido tuvo un sello y autorización propios
y el supervisor lanzó una vez la operación
`ID_LOCAL`.
Confirmó Qwen3-8B CPU BF16 8/1 en la carga. MemoryGuard detuvo la
generación. En la muestra de parada, el cgroup registró +48 páginas
escaneadas y +46 recuperadas por reclaim directo. En todo el host
se observaron +7.235 y +7.233, respectivamente. Los deltas de swap y OOM
fueron cero. El cierre se acreditó mediante reconciliación, con cgroup
retirado y StageLease libre. La latencia de carga observada fue 0,394 s.
La operación no produjo hechos para admisión. El índice OSM se
construyó en 1,13 s y la etapa de verificación de fallback empleó 0,003 s
en este expediente. El orden y los cosenos de los 50 candidatos
se conservaron exactamente. Los pesos del piloto son provisionales.
Resultado (evidencia local) ·
Recibo StageLease (evidencia local).

### Reutilización visual y OCR

La política sellada `original_beta_0.1` se aplicó al Top-50 CT2L de E0 con
min-max y lambda 0. La descripción coincide literalmente con la del archivo
visual de desarrollo. La reserva histórica coincide en 17 candidatos con
la de E0. Se reutilizaron tareas con idénticos candidato, hash JPEG, claim
literal único, modelo y prompt. El gate conservador, la compatibilidad
espacial, la atribución, el tamaño y la decodificación se verificaron sobre
12 JPEG. Cuatro claims dieron 48 veredictos válidos, 22 `supported` y 26
`unverifiable`. Once candidatos recibieron ajuste positivo, nueve
cambiaron de posición y el Top-10 conservó el orden exacto. La prueba
sin evidencias conservó las 50 filas CT2L. Los veredictos reutilizados
sumaron 66,89 s de latencia histórica. El pico RSS de 18.523.566.080 bytes
corresponde a la campaña visual archivada completa. El replay cubre
integridad y elegibilidad de las fotografías. El gate de calidad visual
con modelo sigue pendiente.

La prueba OCR con el worker V4 sellado reutilizó un JPEG ya local en la
reserva y el rótulo literal de la descripción. La primera y única operación
`5ded4ace578e44ca8b67db49e5a80bec8d74891534c142ccb7de74625c923833`
terminó en `STOPPED_MEMORY` sin veredicto. A 3,355 s desde el arranque,
el monitor observó PSI local reciente de 50.752 µs frente a 50.000 µs
de límite, con 1.737.457.664 bytes de `memory.current`. El registro no
identifica la fase exacta. El postflight reconciliado verificó la
retirada del cgroup y liberó StageLease. Se conservó el resultado del
replay. La validación OCR y una medición completa de recursos siguen
pendientes. El flujo real OSM → VLM queda pendiente hasta validar ambos
módulos. La política combinada continúa abierta.
Replay y puntuaciones (evidencia local) ·
Recibo StageLease (evidencia local).

## 2026-11-28 — Estabilización operativa de modelos en GB10

La comparación se circunscribe a las últimas operaciones interrumpidas de
DQ-Pilot, F5.3 y OCR. Los éxitos archivados sirven como referencias de
viabilidad bajo sus propias condiciones.

| Operación | Fase y runtime | Señales y memoria en el tramo observado |
|---|---|---|
| DQ-Pilot Q1 H26 | CPU BF16/SDPA con materialización secuencial, lectura con `RWF_DONTCACHE`, PyTorch 8/1 y THP desactivado por proceso. Encoder de nueve fotos completado. STOP a los 48,402 s de prefill textual, antes del primer token. | RSS pico muestreado 10,25 GiB. Anónima 1.755.963.392 B, caché de archivos 530.513.920 B y `anon_thp` 0 B en el cgroup. Reclaim directo global +1.041 páginas y PSI global +57/+58 µs. Deltas locales de PSI, reclaim y eventos en cero. |
| F5.3 | Qwen3-8B CPU BF16 8/1. Mismo lector de preflight, búfer de 1 MiB, revisión de pesos, imagen y `from_pretrained` en CPU que Qwen E0. STOP después de iniciar generación y antes de persistir salida. El intento anterior carece de marca de primer forward y de primer token. | RSS 1.044.108 KiB en la parada. Anónima 657.182.720 B y caché de archivos 151.269.376 B en el cgroup. En esa muestra, `anon_thp` subió 4 MiB y hubo +48/+46 páginas de reclaim directo local, junto con +7.235/+7.233 páginas globales y +10,34 ms de PSI global acumulada. Deltas de swap y OOM en cero. |
| OCR V4 | Qwen3-VL-8B GPU BF16/SDPA en el plan, con verificación de pesos mediante lecturas con búfer de 8 MiB antes de importar Torch y cargar el modelo. STOP a los 3,355 s, con fase y paralelismo efectivos indeterminados. | `memory.current` de 1.737.457.664 B, +50.752 µs de PSI local y +2.370 páginas de reclaim local por `kswapd`. Reclaim directo local y eventos de memoria en cero, swap del cgroup 0 B. Reclaim directo global +483/+477 páginas desde la primera muestra. Sin RSS, PSS ni reparto anónimo/archivo en la traza. |

El PSS de la muestra exacta de parada de Q1 y F5.3 no está archivado. En
F5.3 el proceso había cargado el modelo en 0,394 s y preparó 660 tokens.
Qwen E0 completó con 606 tokens, carga de 0,355 s y TTFT de 112,69 s.
Al primer token de E0 se midieron 15,09 GiB de RSS, 14,39 GiB de PSS de
archivo y 719 MiB de PSS anónima. DQ-Pilot ya completó históricamente una
Q1 CPU de cuatro fotos con 17,44 GiB de RSS. La referencia visual
Qwen3-VL-8B V4 completó otras tareas con 97,88 s de carga, pico CUDA de
18,08 GB y pico RSS de 18,51 GB. En GB10 estos últimos picos no se suman
como consumo físico de memoria unificada.

El patrón compartido es presión de memoria con cantidades y ámbitos
distintos. El monitor explica cada parada. La procedencia del reclaim
global en Q1 y la asignación responsable de la presión en cada caso
siguen indeterminadas. Los metadatos de los checkpoints permiten estimar
la KV BF16 de entrada en unos 177 MiB para los 3.236 tokens de Q1 y
93 MiB para los 660 de F5.3. Esas estimaciones excluyen activaciones,
temporales y coste del allocator. El OCR anterior carece de conteo de
tokens visuales efectivo.

La estrategia secuencial conserva un worker por StageLease y acredita
su cierre antes de la siguiente carga. Qwen E0 y F5.3 comparten
checkpoint y runtime CPU, con prompts y estados de atención distintos.
Una instancia residente podría amortizar cargas futuras tras validar
identidad, memoria y aislamiento, con KV nueva por solicitud. La
materialización inicial y el prefill seguirían siendo necesarios.
Se reutilizan los resultados e imágenes compatibles ya archivados.
DQ-Pilot ya tiene el ajuste THP, el lector eficiente y la separación
entre visión y prefill. La última parada global ocurrió con deltas locales
en cero, de modo que las optimizaciones de F5.3 y OCR no aportan una
intervención nueva respaldada para Q1.

### Operaciones de estabilización

**F5.3.** Se reutilizó el ajuste THP por proceso previamente comprobado
en DQ-Pilot. El preflight selló Qwen3-8B CPU BF16 8/1 y la lectura de
1 MiB con `RWF_DONTCACHE`. La operación
`ID_LOCAL` conservó los 660 tokens de
entrada y el prompt de extracción. Todas sus marcas de fase registraron
`anon_thp` de 0 B. La carga duró 0,343 s. El primer token llegó a los
122,30 s, con RSS de 15.797.112 KiB, PSS total de 15.796.356 KiB,
PSS anónima de 766.792 KiB y PSS de archivo de 15.029.560 KiB.
El worker pasó a decodificación y quedó en `TIMED_OUT` con
`supervisor_deadline` de 360 s. El plazo agotado limita la inferencia
completa y la admisión. Se verificaron el cgroup retirado y la liberación
de StageLease. El resultado amplía la evidencia operativa hasta la
decodificación. La causalidad del ajuste THP queda sin aislar.

**OCR.** La operación
`0e9dd01f50694f0f9c13ed044b4da44c1292c19b1afa4f728b4c8acc87854daf`
aplicó el lector de 1 MiB con `RWF_DONTCACHE` a los cuatro shards
del mismo VLM. Durante la verificación se observaron aproximadamente
113 MB de `memory.current` y PSI local acumulada en cero.
Tras la comprobación de los hashes, entró en importación del runtime
y preparación del procesador. La última marca fue `processor_loading`.
A los 21,21 s desde el arranque el monitor registró
88.637.440 B de reclaim directo global frente a un límite de
8.388.608 B, con reclaim consecutivo. En el cgroup se observaron
6 páginas de reclaim directo acumuladas y 16.721 µs de PSI local.
Swap del cgroup y eventos de límites u OOM permanecieron en cero.
En la última marca se midieron 813.752 KiB de RSS, 810.840 KiB
de PSS, 522.280 KiB de PSS anónima y 288.560 KiB de PSS de archivo.
La etapa de carga del modelo no llegó a registrarse. El terminal
`STOPPED_MEMORY` conserva la distinción entre verificación de pesos,
procesador e inferencia. Se acreditó la retirada del cgroup y la
liberación de StageLease.

Se verificó la identidad del archivo H26 y se conservaron los resultados
previos de OSM y VLM. Pasaron 32 pruebas focalizadas y comprobaciones
sin modelo del ajuste THP y del SHA-256 del lector de 1 MiB. La
estabilización queda abierta. Las dos operaciones preservaron las
guardas y el requisito de un único lanzamiento.
Expediente F5.3 (evidencia local) ·
Recibo F5.3 (evidencia local) ·
Expediente OCR (evidencia local) ·
Recibo OCR (evidencia local).

## 2026-11-28 — F5.3 con 480 s y seguimiento de OCR

### F5.3 alcanza el límite de tokens

La operación `ID_LOCAL` selló 480 s
en el watchdog de Docker y en el supervisor. El preflight vivo confirmó
ese valor en ambos niveles. El mismo perfil CPU BF16 8/1, los 660 tokens
de entrada, el prompt, los 768 tokens máximos de salida, THP desactivado
por proceso, el checkpoint y la lectura `RWF_DONTCACHE` con búfer de
1 MiB se cotejaron con la operación de 360 s. Se mantuvieron las guardas.

| Medida | Resultado |
|---|---|
| Carga | 0,353 s |
| Primer token | 69,599 s |
| Decodificación desde el primer token | 216,198 s y 3,55 tokens/s |
| Generación total | 285,797 s |
| Terminación nativa | 768 tokens, `token_limit`, sin EOS |
| Validación JSON | Truncado dentro de una cadena |
| RSS / PSS al retornar `generate` | 15.877.632 / 15.876.870 KiB |
| PSS anónima / de archivo en esa marca | 789.808 / 15.087.058 KiB |
| Memoria del cgroup al retorno / pico registrado | 913.424.384 / 946.892.800 B |
| Memoria y cierre | 518 decisiones `CONTINUE`; deltas globales de reclaim directo, swap y OOM en cero en el monitor; cgroup retirado y StageLease libre |

El worker archivó la evidencia nativa y el recibo de terminación. El
supervisor publicó `FAILED` para bloquear la admisión de salidas
incompletas. Se conservan los artefactos previos de OSM y el fallback exacto
CT2L. El plazo ya cubría la generación con el límite vigente. Aumentar el
plazo conservaría el punto de corte en 768 tokens. No se considera
validación funcional OSM ni calibración.
Expediente F5.3 (evidencia local) ·
Recibo StageLease (evidencia local).

### Separación de la preparación del procesador y CUDA

La operación visual precedente alcanzó `processor_loading` antes de
cargar pesos y preparar el JPEG para inferencia. La última marca registró
534.917.120 B de memoria anónima, 34.414.592 B de caché de archivo y 40
hilos del proceso. El reclaim local comenzó durante la importación
del runtime. El reseteo de estadísticas CUDA sin dispositivo explícito
resuelve el dispositivo mediante `current_device`, que inicializa CUDA.
En la secuencia anterior esa inicialización precedía a `AutoProcessor`.
Se decidió aplazar la importación del modelo y la inicialización
CUDA hasta completar el procesador CPU. Los constructores, la foto y
el claim OCR se conservaron. La telemetría registra por separado
carga del procesador, estado CUDA, importaciones y carga del modelo.

La operación
`c354a8a78cb24370a16d6de0062f86e847d6fcfb3ef04f9892e49d81f8525a88`
verificó los cuatro shards y completó `AutoProcessor` en 0,230 s.
La traza registró `cuda_initialized: true` antes y después de
`AutoProcessor`. Aplazar la llamada explícita a CUDA no aisló
su inicialización. Las importaciones aún precedían a la marca y la
traza no atribuye la inicialización a un módulo concreto. PyTorch
informó 20/20 hilos. Entre las marcas `processor_loading` y
`processor_ready` la memoria anónima del cgroup pasó de 533.725.184 a
647.725.056 B. La caché de archivos pasó de 344.064 a 360.448 B.
El procesamiento del JPEG para la entrada al modelo seguía pendiente.

El monitor detuvo el worker a los 24,30 s desde el arranque, con
última fase `model_loading`. Registró 157.405.184 B de reclaim
directo global, PSI avg10 global de 3,98 %, PSI avg10 local de 1,81 %
y 213.852 µs en la ventana local. El cgroup tenía 766.074.880 B
en uso, 25 páginas recuperadas mediante `kswapd`, cero reclaim local
directo, cero swap y cero eventos de límites u OOM. La latencia de
inferencia, los tokens visuales y el veredicto quedaron sin observar.
El postflight inicial retuvo StageLease con PSI avg10 de 4,71 %.
La reconciliación posterior acreditó el cgroup retirado y liberó el
lease. El terminal permanece `STOPPED_MEMORY`.

El SHA-256 de H26, el handoff E0 y las 48 tareas físicas del replay
siguen idénticos. Las diferencias observadas en F5.3 y VLM no
aportan evidencia para modificar la materialización o la KV del
prefill DQ-Pilot. B-11 sigue abierto. Pasaron 79 pruebas focalizadas.
Expediente OCR (evidencia local) ·
Recibo StageLease (evidencia local).

## 2026-11-28 — F5.3 compacto y carga visual sin reserva anticipada

### Evidencia de truncamiento y validación sin modelo

Se retokenizó exclusivamente la salida nativa del intento de 480 s con el
tokenizer del checkpoint. Se recuperaron los 768 tokens. La clasificación
por solapamiento de caracteres aproxima la distribución.

| Función | Tokens |
|---|---:|
| Estructura, claves y formato con espacios | 417 |
| Identificadores y metadatos | 39 |
| Tipos, relaciones y valores de referencia | 26 |
| Primeras apariciones de citas | 181 |
| Citas repetidas | 105 |
| Razonamiento explícito y explicaciones externas | 0 |

La salida llegó a seis entidades, dos relaciones cerradas y el comienzo
de una tercera. El JSON se cortó dentro de la cita de esa relación. Las
entidades repetían su texto en otro campo de evidencia y los objetos de
soporte divergían del esquema. Se conservó el archivo original.

El formato compacto emite entidades y relaciones con claves breves,
referencias ordinales y una cita por hecho. Conserva los vocabularios de
entidades, relaciones, atributos, negaciones y orientación. El adaptador
reconstruye identificadores, referencias y valores por defecto. La
expansión pasa por el esquema literal y los validadores F5.3 existentes.
La admisión automática exige que la cita de contención identifique al
observador, y el modo compacto rechaza nombres ajenos a su cita,
referencias inexistentes, claves repetidas, JSON truncado y citas
inventadas. Se preservó el presupuesto de 768 tokens y el plazo de 480 s.
En cinco ejemplos históricos de desarrollo, el caso con una relación
pasó de 136 a 50 tokens. Los otros cuatro, con listas vacías, pasaron de
51 a 7. El prompt real pasó de 660 a 824 tokens por la explicación del
formato. El modo sin razonamiento explícito se conservó.
Mediciones offline (evidencia local).

### Intervención de carga VLM

La imagen exacta del OCR contiene el `modeling_utils.py` auditado,
con SHA-256 `5a01834350dedc53fbf56b01055441837bde7c5d79543b38765627cc64205231`.
`from_pretrained` con un mapa CUDA llama antes de cargar los shards
a una reserva temporal mediante `torch.empty`. El índice del VLM declara
17.534.247.392 B de tensores. La reserva anticipada depende del estado
del allocator y de la memoria disponible. La traza anterior, que se
detuvo durante `model_loading`, no permite atribuirle la presión observada.

Se preparó una sustitución limitada a ese helper y a la carga CUDA del
modelo verificado. Se conserva la carga BF16, SDPA, la verificación de
los cuatro shards y el mapa de destino. El código restituye el helper
al salir, también si falla el cargador. La sustitución y su reconexión
se comprobaron sin cargar pesos. Se mantienen intactos el monitor y el
supervisor. DQ-Pilot sigue en CPU y su última Q1 superó la carga de pesos,
por lo que esa reserva CUDA no explica B-11.

### Resultado real de F5.3 y OSM

La operación `ID_LOCAL` terminó
`SUCCEEDED` con 824 tokens de entrada y 395 de salida, incluido EOS.
El presupuesto seguía en 768. El worker registró cero tokens de
razonamiento explícito, carga de 0,394 s, TTFT de 87,742 s, decodificación
de 111,446 s a 3,54 tokens/s y generación total de 199,189 s.
Al retornar se midieron 15.912.144 KiB de RSS y 15.911.382 KiB de PSS
(824.344 KiB anónimos y 15.087.034 KiB de archivo).
El pico de memoria del cgroup fue de 1.038.802.944 B.
El monitor registró 366 decisiones `CONTINUE`, con deltas globales de
reclaim directo, swap y OOM en cero. El postflight acreditó la retirada
del cgroup y la liberación de StageLease.

El JSON compacto y la expansión F5.3 superaron la validación estructural
y semántica automática. Se extrajeron cinco entidades y cinco relaciones.
Las cinco relaciones quedaron pendientes de revisión semántica y ninguna
se admitió para puntuación automática. El verificador produjo 250
resultados indeterminados, cero soportes y cero contradicciones sobre 50
candidatos. La geometría en EPSG:25830 con STRtree, el contrato
`refinement_result/v1` y las puntuaciones separadas se verificaron.
El fallback `no_eligible_osm_claim` conservó exactamente los cosenos y
el orden del Top-50 y del Top-10. El recorrido independiente
Qwen → CT2L → OSM queda validado funcionalmente para este caso con
DialogueVPR desactivado. Pesos y cobertura siguen pendientes de
calibración.
Validación OSM (evidencia local) ·
Recibo StageLease (evidencia local).

### Consolidación de F5.3 y revisión de las cinco relaciones

Se conserva el perfil provisional de Qwen3-8B CPU BF16, PyTorch 8/1,
OpenMP limitado a ocho, verificación con `RWF_DONTCACHE` y THP
desactivado dentro del worker. El formato compacto y su adaptador
determinista mantienen 768 tokens máximos y un plazo de 480 s.
La generación duró 199,19 s. Los 395 tokens con EOS redujeron en
48,57 % los 768 tokens de la salida truncada. El preflight vivo,
MemoryGuard, StageLease y el postflight acreditaron la ejecución y
la liberación de recursos.

| Relación | Motivo por el que queda fuera de la admisión automática |
|---|---|
| r1, proximidad | La cita sitúa al observador en una intersección y describe el entorno. La extracción la proyectó como cercanía a la intersección. El contrato de proximidad carece de una banda métrica y la regla automática de contención cubre plazas y parques. |
| r2, izquierda | La cita sí aporta izquierda egocéntrica. Para verificarla faltan el rumbo del observador y un referente cartográfico inequívoco. El tipo de balcón y la fachada son indicios visuales cuya cobertura en OSM queda por establecer. |
| r3, derecha | La cita sí aporta derecha egocéntrica. Faltan el rumbo y el enlace a un edificio inequívoco. El color de la fachada y el cierre son indicios visuales. |
| r4, dentro | La extracción tipó el cartel como edificio y lo convirtió en una relación de contención del observador. La cita ubica el cartel sobre el local y aporta un rótulo para OCR. |
| r5, intersección | La cita menciona calles que salen del cruce. La extracción enlazó al observador con la intersección. Al contrato de conectividad le faltan vías identificables o los nodos topológicos que les corresponden. |

Las citas están presentes y tienen offsets válidos. La evidencia literal
resultó insuficiente para algunas relaciones o para sus referentes.
Las cinco decisiones archivadas son `semantic_review_required` y la
geometría devolvió `uncertain_textual_evidence` en los 250 pares.
La cobertura real de esas clases de objeto no llegó a evaluarse en
este caso y no explica por sí sola los rechazos. El cotejo de archivos
confirmó los 253 cosenos de CT2L y la identidad del orden y los cosenos
en el Top-50 y su prefijo Top-10. El caso acredita admisión conservadora
y fallback. El efecto de OSM sobre la calidad del ranking sigue pendiente
de evaluación científica.

El dossier revisado tiene SHA-256
`8bdc6ebf8cabb8ccb1d30c2926d08483bb8a00c1b5bbcee9986907fbe7d99caa`.
Validación OSM (evidencia local).

### Carga real del VLM sin el warmup

La operación OCR
`6c8f581d94de4518ad1f239462d250b91b7217ef659d4adb94266d95196feb28`
completó el procesador en 0,210 s. La marca
`allocator_warmup_skipped` acreditó la omisión en el mapa de 750
tensores. La carga CUDA progresó hasta 138/750 tensores observados
en el log. A los 68,730 s desde el inicio del contenedor la guarda
registró 68.091.904 B de reclaim directo global frente al límite de
8.388.608 B, con 8.702.316.544 B en `memory.current`.
Los contadores locales de reclaim, los eventos y el swap local
estaban en cero. La atribución del reclaim global queda abierta.
La carga no terminó y no hubo veredicto. El postflight reconciliado
acreditó la retirada del cgroup y liberó StageLease.

La ruta CPU BF16 de Qwen textual y Qwen2.5-VL acredita sus propios
operadores. Qwen3-VL-8B requiere verificar la equivalencia de su
ruta CPU antes de emplearla en una prueba real. Para DQ-Pilot, la
reserva visual CUDA omitida no se aplica al prefill CPU de Q1.
Se conservaron los 48 resultados visuales previos y el SHA-256 de H26.
Expediente OCR (evidencia local) ·
Recibo de StageLease (evidencia local).

## 2026-11-28 — Carga CPU BF16 y OCR real de Qwen3-VL-8B

Se auditó la imagen ARM64 del OCR y se leyeron las cabeceras de los
cuatro shards. Contienen 750 tensores BF16 y 17.534.247.392 B de
pesos. Tanto la referencia CUDA que terminó como el intento detenido
usan `from_pretrained`, BF16, SDPA y destino CUDA explícito. En
Transformers 5.9.0 el cargador construye el modelo en meta, abre
los shards safetensors en CPU con mmap, guarda referencias a slices y
al materializar cada parámetro ejecuta `.to(device, dtype)`. La ruta con
CUDA hace esa transferencia aunque el dtype del shard ya sea BF16.
El loader solapa hasta cuatro trabajos y conserva los pesos asignados.
La reserva anticipada del allocator es una asignación adicional omitida
en el intento anterior. La auditoría no identificó un state dict CPU
completo copiado una segunda vez ni una segunda transferencia completa.
`low_cpu_mem_usage` no aporta otra ruta de materialización en la
versión auditada. En GB10, los mapeos de origen, pesos del destino y
temporales consumen memoria física compartida. El RSS y las métricas
CUDA se interpretan por separado.

Se eligió CPU BF16/SDPA para esta prueba. Los pesos quedan en mmap,
la materialización es secuencial por `HF_DEACTIVATE_ASYNC_LOAD`, el
contenedor no solicita dispositivos GPU y la inicialización CUDA queda
desactivada. Se reutilizaron la verificación `RWF_DONTCACHE` de 1 MiB,
la observación de residencia de los shards, PyTorch 8/1, OpenMP a
ocho y THP desactivado por proceso. El lector acredita bytes y hashes
antes de cargar. La residencia observada al abrir cada shard describe
la caché de archivos de ese momento. El prefill toca esas páginas y
puede producir reclaim aun en CPU. El preflight vivo y el monitor
original se conservaron. Se descartó por ahora otra modificación
CUDA porque suprimir el solapamiento deja la transferencia por tensor y
la evidencia global disponible no aísla una copia eliminable.

La fixture ARM64 usó el tokenizer y el procesador del snapshot con
99 parámetros distribuidos en tres shards reducidos. Se verificó que
los 99 conservaban mapeo de archivo, así como encoder, prefill, BF16,
SDPA y ausencia de CUDA. Una salida de pesos aleatorios se rechazó por
espacios externos. Con tokens controlados en la fixture, el contrato
V4 validó el veredicto nativo. La fixture comprueba operadores y
contrato. La precisión OCR y el rendimiento del checkpoint completo se
miden con el ensayo real.
Fixture reproducible (evidencia local).

| Operación OCR CPU BF16 | Evidencia |
|---|---|
| UUID | `ID_LOCAL` |
| SHA-256 de operación | `bdd62190e96ce70a66f1c54b33de9f0e0af149a9bdc3065ba2dd954f42bc9282` |
| SHA-256 de plan | `7cfb47cf676f71593c1e14635ecdadeeb0b5f1e7edeae98fe87868115bca49bf` |
| SHA-256 de preflight del paquete | `29d247599057114b013b427411b6f654e0c0f63dd35a545f5dce13b905d7777d` |
| Preflight vivo | 94.936.059.904 B disponibles como mínimo, dispersión 35.024.896 B, PSI avg10 0 y ningún delta bloqueante. Sin procesos CUDA ajenos ni modelos Ollama residentes. |
| Identidad | Mismo checkpoint, cuatro hashes, foto, prompt OCR, contrato V4 y presupuesto de 24 tokens. Una carga y una llamada, sin reintentos. |
| Tiempos | 0,290 s de carga de pesos, 38,45 s de encoder, 166,60 s de prefill textual, 208,90 s de inferencia y 231,30 s desde el inicio del contenedor hasta la última muestra. |
| Memoria | Pico RSS de 17.627.766.784 B. Pico de cgroup de 11.269.709.824 B. En el retorno del prefill, PSS anónima de 1.052.912 KiB y PSS de archivo de 14.968.070 KiB. CUDA 0 B. |
| Resultado | `SUCCEEDED`, JSON V4 válido y veredicto OCR `unverifiable` sobre el rótulo literal. |
| Cierre | Cgroup retirado, proceso con código 0 y StageLease liberado con postflight conforme. |

La ejecución acredita una carga de los cuatro shards originales y una
inferencia multimodal completa en CPU BF16. El veredicto no confirma el
rótulo ni establece equivalencia de precisión entre dispositivos. Los
48 veredictos históricos siguen ligados a CUDA. La comprobación de
calidad, la compatibilidad entre runtimes y el ranking real se registran
por etapas.
Preflight vivo (evidencia local) ·
Salida nativa (evidencia local) ·
Recibo de cierre (evidencia local).

### Gate de calidad real y fallback visual

En una operación independiente se evaluó la misma fotografía con la
ruta CPU BF16, el prompt técnico y la política de calidad existentes.
El modelo solo recibió los píxeles y el prompt técnico. La fixture
reducida había acreditado el recorrido válido de aceptación con un
veredicto controlado. La operación real
`ID_LOCAL` pasó el preflight vivo con
95.847.931.904 B disponibles como mínimo y PSI avg10 de cero. Se hizo
una llamada con un plazo sellado de 600 s, el techo de la política de
calidad. Operación SHA-256
`80f1a32c325a657207f20a61129534211759e133244f14b3f1a30cfcb9dd2e35`,
plan SHA-256
`36d153499b3fc6d092ee6e739158ee1be897a6f24a56c7073c9227cbbb88bc83`
y preflight de paquete SHA-256
`f086015ac5a2a67499e908773f91efadbeed7bff49987df249d8bb99ed054d2a`.

La generación duró 157,45 s y el pico RSS fue de 17.654.444.032 B.
El JSON nativo pidió `ACCEPT` con `reason_codes: []`. La lista vacía
pasó la gramática de generación. El validador semántico exige
`USABLE_SCENE` como motivo único para `ACCEPT`. Por ello el resultado
del gate fue `REVIEW/AMBIGUOUS_QUALITY`, con cero imágenes admitidas,
cero llamadas de claims y terminal `FAILED` por contrato. El worker
salió con código 0 y el postflight verificó la retirada del cgroup y
StageLease libre. El monitor registró un aviso aislado global de
1.028 páginas, sin reclaim local en esa muestra ni parada.
Salida nativa y decisión (evidencia local) ·
Postflight (evidencia local).

El ensayo de calidad ejercita la ruta real y el rechazo conservador.
Queda pendiente una aceptación conforme y la validación de cobertura
antes de reordenar con evidencia visual. El archivo CUDA y la ruta CPU
coinciden en checkpoint, foto, preprocesamiento, BF16, SDPA,
enforcement de JSON y parámetros de generación para veredictos V4.
La única prueba CPU usa un claim OCR distinto de los 48 archivados.
La equivalencia de los veredictos en tareas emparejadas sigue
pendiente. Los 48 se preservaron en su expediente CUDA y se
excluyeron de la evaluación CPU.

Se aplicó `original_beta_0.1` a los 50 candidatos con β = 0,1,
λ = 0 y min-max del coseno sobre toda la reserva. El fallback
`no_accepted_visual_quality` conservó los cosenos y el orden
original. La falta de fotos aprobadas quedó neutral. Se verificó
también la composición Qwen → CT2L → OSM → VLM sobre los
artefactos reales cerrados, con DialogueVPR desactivado. Ambos
módulos hicieron fallback con los mismos 50 IDs, puntuaciones
separadas y `refinement_result/v1`. Cero contribuciones habían
superado admisión y no hubo evidencias contadas dos veces. Se
cotejaron los recibos de liberación. La composición fue offline,
sin repetir las inferencias ni ejercitar el brazo combinado
con dos señales positivas.
Fallback VLM (evidencia local) ·
Composición derivada (evidencia local).

### B-11 y presión en el prefill textual

DQ-Pilot ya verifica el respaldo por mmap de sus 729 pesos BF16,
carga secuencial, usa SDPA y termina visión con el perfil 8/1.
La ruta CPU del VLM reutiliza esos mecanismos. La última parada de
Q1 ocurrió después y no identifica la tarea que reclamó memoria.
Transformers 5.9.0 ya pide solo los logits finales en `generate`.
Su opción de prefill por bloques llama a la preparación de
Qwen2.5-VL sin marcar la primera iteración. Esa preparación omite
los píxeles con caché activa. Por tanto, activar el parámetro
directamente no conserva el flujo multimodal histórico. La
instrumentación por fases y el desglose de memoria del VLM son
transferibles. Antes de otra Q1 falta evidencia de que una
intervención reduzca los temporales locales del prefill conservando
la fusión de imágenes y texto, posiciones, logits y tokens.

Una sonda ARM64 aislada midió la capa MLP textual Qwen2.5-VL con
los 3.236 tokens y las dimensiones 3.584 × 18.944 de Q1. Usó
pesos y activaciones sintéticos, BF16 y 8/1. Las tres salidas
coincidieron bit a bit.

| MLP de la sonda | Pico RSS del proceso | Tiempo de una capa |
|---|---|---|
| Original | 1.558.482.944 B | 9,65 s |
| Bloques de 512 tokens | 1.273.032.704 B | 17,04 s |
| Reutilización del búfer de SiLU y producto | 1.434.763.264 B | 17,19 s |

Los ahorros de 285.450.240 B y 123.719.680 B muestran un efecto
local y la prueba de una capa no estima la duración de la Q1.
El resultado sigue sin vincular la asignación a la señal global
determinante. El aumento de la latencia observado y la ausencia
de una prueba de equivalencia de toda la generación dejan ambas
intervenciones fuera de Q1. La sesión H26 conserva el SHA-256
`efffe180285eb86e524795c4940efcc79dca02867ec1cd8deaee1abb390f5540`.
El frontend y la consulta del estado en loopback siguen disponibles.
Medición original (evidencia local) ·
Medición por bloques (evidencia local) ·
Medición con búfer reutilizado (evidencia local).

### Q1 de H26 con la MLP textual por bloques

Se seleccionaron bloques de 512 tokens para la MLP del primer forward
textual. Con 3.236 tokens y proyecciones de 3.584 × 18.944, un
intermedio BF16 pasa de 122.605.568 B a un máximo de 19.398.656 B.
La sonda original observó un ahorro de 285.450.240 B de pico RSS
frente a 123.719.680 B con reutilización de búfer, a 17,04 y 17,19 s
por capa sintética. El coste medido frente a 9,65 s de referencia
justifica tratar el bloque como intervención de memoria.

En Qwen2.5-VL reducido con el runtime de H26, BF16/SDPA y un
prefill multimodal de 3.236 tokens, coincidieron encoder, máscara,
posiciones, delta RoPE, KV, logits y cuatro tokens greedy. La prueba
ejercitó el borde de un bloque y la restauración de la MLP para
decodificar. Se verificó la igualdad de las entradas reales de Q1,
incluidos prompt, nueve fotografías, 253 cosenos, Top-50 y Top-10.
[Parche](../fases/05_experimentos/DialogueVPR/parches/dialogue_h26_dq_prefill_mlp.patch) ·
Sonda multimodal (evidencia local).

La operación `ID_LOCAL` consumió un
permiso delegado y pasó preflight vivo. SHA-256 de operación
`0958229b6b4f37fa98718bdb8c95690bd3652491c86e8213754133bce977db59`,
plan `4a2781cbcb8c71cc1a56250c8eedf94f4e4ebcd61b7b5139c712062c798353b2`
y preflight de paquete
`fedc940d31f7527f5b8eba510a10bdf6fda4f9a7657be2f0a62e4b431441d320`.
Terminó el encoder en 17,25 s. MemoryGuard detuvo el prefill a los
40,27 s por `host_psi_stall_repeated`. La muestra de parada
registró +11/+10 μs de PSI global, cero deltas de PSI y reclaim
local y 4.406.681.600 B en el cgroup. El prefill real quedó
censurado antes del primer token, por lo que la prueba carece de
medición de su pico completo y de su latencia total. El postflight
acreditó retirada del cgroup y StageLease libre. H26 sigue en E0
con B-11 abierto y sin respuestas simuladas.
Recibo de fase (evidencia local) ·
Recibo de liberación (evidencia local).

## 2026-11-28 — Evidencia geométrica positiva OSM en H33 de desarrollo

Se seleccionó H33-A00 por la contención explícita en el literal «Me
encuentro en una plaza», antes de examinar su ranking para el piloto.
Se verificó el ranking E0 archivado de 253 candidatos contra el
catálogo de 50 m, la petición original y los manifiestos F4. Se
ejecutó la ruta existente de anotación manual de desarrollo con
offsets ligados al literal. No se cambió la admisión automática F5.3.
El claim verifica contención compatible con un área `place=square`.
La anchura, el pavimento y la orientación quedan fuera de la puntuación.

En EPSG:25830, 12 celdas tuvieron soporte geométrico y 38 quedaron
indeterminadas. El brazo positivo de desarrollo con β OSM de 0,1 y
cobertura mínima de 0,5 mantuvo los 50 IDs y los cosenos, cambió
45 posiciones e incorporó una celda al Top-10. El control de
anotación vacía devolvió `no_effective_osm_signal` y conservó
exactamente reserva, cosenos y prefijo visible. La anotación manual
acredita el recorrido desde evidencia admisible hasta la puntuación.
La extracción automática, calibración y mejora geográfica siguen
pendientes. Cero inferencias nuevas y cero GT.
Anotación (evidencia local) ·
Resultado positivo (evidencia local) ·
Control de fallback (evidencia local).

### Extracción automática F5.3 de H33

La operación `ID_LOCAL` usó el
perfil compacto CPU BF16 8/1 y el literal H33-A00. La anotación
manual quedó fuera del prompt y de la admisión. Con 817 tokens
de entrada, F5.3 produjo 537 tokens con EOS en 317,22 s.
Extrajo seis entidades y cinco relaciones con citas y offsets
resueltos. Las relaciones proyectaron un edificio a la izquierda,
dos fachadas a la derecha, una calle delante y una torre mediante
`behind`. «Al fondo» no establece por sí solo `behind`.

La plaza apareció como entidad. La salida omitió la relación
entre el observador y la plaza que había sustentado los 12
soportes manuales. La admisión compacta exige además un
fragmento de contención del tipo «dentro de» o «en el interior
de». «Me encuentro en una plaza» queda fuera de esa regla
aunque un revisor pueda anotarlo como contención. Las cinco
relaciones quedaron pendientes de revisión semántica y los 250
pares se conservaron como indeterminados. El fallback
`no_eligible_osm_claim` preservó el Top-50, su Top-10 y los
253 cosenos de origen. Se verificó la liberación.
Extracción y comparación (evidencia local) ·
Recibo (evidencia local).

### Formato del gate visual y prueba CPU/CUDA acotada

El JSON anterior cerró el objeto y la lista vacía. El esquema
de generación permitía cero motivos y el validador semántico
rechazó correctamente esa combinación. Con los datos conservados
se puede identificar la discrepancia de formato. La salida no
acredita un corte por el límite de 48 tokens ni incapacidad del
modelo. Se añadió `minItems: 1` al esquema de generación.
LM Format Enforcer 0.11.3 impidió cerrar una lista vacía y
aceptó ejemplos de las tres decisiones. Se preservaron el
prompt y las exigencias semánticas. El backend sigue evaluando
los motivos emitidos por el modelo.

Se predeclararon dos tareas sobre una misma foto cacheada, una
históricamente `supported` y otra `unverifiable`. Ambas requieren
aceptación técnica con la política vigente. El criterio es
coincidencia de ambos veredictos, puntuaciones y orden sobre los
mismos 50 candidatos, manteniendo el denominador de claims
histórico. Se conserva el OCR V4 CPU ya validado. El OCR CUDA
disponible tiene otro prompt, esquema detallado y 128 tokens,
por lo que queda fuera del emparejamiento. Los 48 veredictos
CUDA siguen separados ante cualquier resultado de la muestra.

El piloto acotado prevé una foto, una evaluación de calidad y
dos inferencias de claims. El OCR CPU de 208,90 s y el gate
anterior de 157,45 s orientan un presupuesto de unos 10 min
más preflight y cierre, con picos de referencia de 17,65 GB
RSS y 11,27 GB en cgroup. Para las doce fotos y los 48
veredictos del archivo, sin reutilización, la estimación
indicativa es 2 h 47 min de claims más 31 min de calidad.
Se mantiene neutralidad para candidatos sin fotos admitidas.
Criterios y presupuesto predeclarados (evidencia local).

La operación de calidad `ID_LOCAL`
completó la generación en 228,15 s. Emitió `ACCEPT` con dos
`SCENE_NOT_OBSERVABLE`. La lista ya no estaba vacía, pero la
gramática no impidió repetir el código. El motivo resultaría
incompatible con `ACCEPT` incluso una sola vez. El resultado
del worker fue `REVIEW`, sin fotos admitidas. Al consultar el
cgroup después de `worker_references_dropped`, el supervisor
observó el contenedor como `running` y no pudo leer métricas
locales. Aplicó `telemetry_incomplete` y emitió `STOPPED_MEMORY`.
El postflight posterior acreditó la retirada del cgroup y el
lease libre. Operación SHA-256
`3906eb1ea22114c4eb93f8054ed5debecbe0c4f7d211448697b44395523fd84c`,
plan `c61df68aa4e7f2f963e49e53c17453f53cbfd76a82dabedcfd55394835fee7d4`
y preflight de paquete
`ceecba1e0d35e740eb98ab8aa2c22ddccc20182274acc1fc863f1409022e543b`.

El plan emparejado exigía una foto admitida y un terminal
verificable. Se ejecutaron cero claims CPU del par. En la
referencia CUDA offline, ambos veredictos se agregaron sobre la
reserva Top-50 con `original_beta_0.1`. El candidato quedó
en el puesto 11. El control sin evidencia conservó el ranking
exacto. El replay de 48 veredictos sigue en su expediente CUDA.
La validación combinada con evidencia admitida queda pendiente.
Gate y salida nativa (evidencia local) ·
Liberación (evidencia local) ·
Referencia y fallback (evidencia local).

## 2026-11-28 — Prefill incremental, F5.3 semántico y calidad visual coherente

### B-11 — Prefill incremental

La sonda reutiliza la arquitectura Qwen2.5-VL del runtime de H26 con
pesos sintéticos, BF16/SDPA y 3.236 tokens. El encoder se ejecuta una
vez y entrega al modelo textual los mismos embeddings fusionados y
las mismas cuatro filas de posiciones que en el prefill completo.
Dos tramos visuales atraviesan fronteras de bloques. Las porciones
textuales comparten una caché dinámica. Conservan la máscara de
padding acumulada y el desplazamiento físico de cada capa, del que
deriva la máscara causal. En Transformers 5.9, `cache_position` es
un argumento obsoleto de la utilidad de máscaras. Se verificaron los
offsets físicos y las posiciones multimodales por separado.

Los criterios registrados antes de medir exigían paridad semántica,
tolerancia BF16 de 0,015625 absoluta y 0,01 relativa en logits y KV,
un descenso de al menos 20 % del pico incremental RSS en ambos casos
y un prefill de hasta 2× el tiempo de referencia. Coincidieron visión,
embeddings fusionados, máscaras causales en consultas válidas,
posiciones y delta RoPE, KV, logits y los cuatro tokens greedy de
ambas entradas. KV y logits coincidieron bit a bit.

| Entrada sintética | RSS incremental completo → bloques | Prefill textual completo → bloques | Mayor máscara materializada |
|---|---|---|---|
| Sin padding | 44.668 → 45.284 KiB (+1,38 %) | 148 → 264 ms | 0 → 1.572.864 B |
| Cuatro tokens de padding izquierdo | 79.944 → 45.364 KiB (−43,26 %) | 274 → 257 ms | 10.471.696 → 1.572.864 B |

El RSS proviene de procesos frescos sin instrumentación de comparación
de máscaras. La medición incluye el framework y el recorrido sintético
de generación. La caché de tamaño final sigue siendo necesaria y
`DynamicCache` concatena el prefijo KV en cada bloque. La opción
genérica `prefill_chunk_size` de este runtime corta IDs antes de fusionar
visión, carece de `is_first_iteration` en cada llamada y trocea
`position_ids` por el eje equivocado para Qwen2.5-VL. La sonda divide
después de fusionar y conserva las posiciones del prompt completo.

**Decisión.** Mantener el código como sonda offline. La entrada sin
padding incumplió el objetivo de RSS y el ensayo reducido carece de
una ventaja demostrada sobre la MLP de 512 a escala real. La MLP de
512 queda como opción experimental archivada. Ahorró unos 285 MB de
RSS en la capa sintética y tomó 17,04 s frente a 9,65 s. En H26
faltaron el pico completo y el primer token.

| Alternativa de dispositivo | Evidencia y coste determinante |
|---|---|
| CPU BF16 | La carga completa y la visión de H26 ya funcionan. La presión del prefill persiste. |
| GPU directa mediante el cargador existente | El mapa directo evita un segundo modelo CPU. Los intentos aislados pararon durante materialización, incluso con carga secuencial. |
| CPU→CUDA o reparto CPU/GPU | La transferencia de DQ-Pilot se detuvo tras verificar 729 tensores en CPU. Las páginas mapeadas y las asignaciones CUDA pueden coexistir en la DRAM compartida. El éxito de la torre textual CT2L mide otro modelo. |
| Reutilizar embeddings o KV | Exige equivalencia de imágenes, prefijo, máscara y RoPE. La primera Q1 aún necesita generar esos estados. |

H26 conserva el E0 admitido, CLIP 125/300, los 253 cosenos, Top-50,
Top-10 y nueve fotografías. Se verificó E0 en el endpoint vivo y
en el expediente. Cero nuevas Q1 y cero respuestas simuladas en
esta sesión. [Sonda](../fases/04_integracion_ia/DialogueVPR/scripts/probe_dq_incremental_prefill.py) ·
Criterios (evidencia local) ·
Comparación (evidencia local) ·
[Rutas GPU archivadas](../fases/05_experimentos/Rendimiento/README.md#hist-dq-q1-gb10-technical-closure).

### F5.3 — Extracción semántica compacta

Los expedientes compactos de H26 y H33 contienen cinco relaciones
pendientes de revisión cada uno. Las citas son literales. Su adecuación
semántica depende también del referente, el predicado y la geometría.

| Relación | H26 compacto | H33 compacto anterior |
|---|---|---|
| R1 | `near` pierde la localización declarada en la intersección. La admisión automática requiere un área de plaza o parque. | Izquierda explícita respecto al observador, con un edificio genérico y sin rumbo. |
| R2 | La izquierda es explícita y el índice apunta al conjunto de edificios, en vez del edificio de esquina individualizado. | Derecha explícita respecto al observador, con un edificio genérico y sin rumbo. |
| R3 | La derecha es explícita y el índice apunta al edificio descrito a la izquierda. | El «extremo derecho» de la escena y una fachada genérica ofrecen una referencia geométrica débil. |
| R4 | El literal sitúa un cartel sobre el local. `inside` atribuye al observador una contención ajena a la cita. | La apertura describe a la plaza y la calle. El predicado egocéntrico pierde esa relación y el vocabulario carece de un predicado específico de conexión. |
| R5 | Las calles que salen de una intersección quedan sin identificar. El índice apunta al cartel y la cita no sostiene esa intersección. | «Al fondo» expresa profundidad visual. `behind` exige una relación distinta. |

H33 omitió la localización del observador en la plaza. Su literal
es más amplio que la regla automática vigente de «dentro de» y
«en el interior de».

La variante `f53-compact-spatial-v2` añadió instrucciones sintéticas
para distinguir contención, cercanía y visibilidad, y conservar
intersección, conectividad y marcos de orientación. Las pruebas
offline verificaron expansión, citas, referentes, negación y
admisión conservadora. La comprobación real predeclaró H33-A00
con su descripción original en un expediente nuevo. Qwen3-8B CPU
BF16 8/1, `RWF_DONTCACHE`, 768 tokens y 480 s. El worker
`ID_LOCAL` produjo 424 tokens con EOS
en 278,82 s y completó postflight.

La salida volvió a omitir la contención y conservó la inferencia
incorrecta de `behind`. Usó nombres comunes como nombres propios
y desplazó los cinco índices de objeto respecto al referente
literal. El esquema y la validación literal pasaron. Las cinco
relaciones quedaron como `semantic_review_required` y la geometría
careció de nuevos soportes. El Top-50, Top-10 y los 253 cosenos
coincidieron con E0. La prueba no permite medir mejora científica.
La variante queda disponible por versión explícita de desarrollo.
El perfil compacto anterior sigue siendo el predeterminado.
Predeclaración (evidencia local) ·
Validación geométrica (evidencia local) ·
Liberación (evidencia local).

### VLM — Calidad visual coherente

La generación guiada emite el mismo JSON con un motivo principal
compatible y exige EOS. El gate y su fallback conservador mantienen
la política existente. La validación del tokenizer local admitió
11 combinaciones de decisión y motivo, de 13 a 18 tokens con EOS en
su tokenización canónica. Bloqueó combinaciones contradictorias,
duplicadas, vacías e incompletas. El presupuesto siguió en 48.

Se tomó el primer ID ciego entre fotografías no panorámicas de
calidad humana aceptable. La imagen `Q0919365AC09B` es de
1.024 × 768 y su selección usó solo la revisión técnica ciega y el
manifiesto de imagen. Una única inferencia CPU BF16/SDPA 8/1
devolvió `ACCEPT/USABLE_SCENE`, 13 tokens y EOS. El expediente
registró 187,09 s de pared y 17,70 GB de pico RSS, cero claims,
cero descargas y retirada del cgroup. La aceptación corresponde a
esta fotografía. El hash difiere del del par CPU/CUDA, que exige
`ACCEPT` para su propia fotografía. El OCR real CPU V4 y los 48
veredictos CUDA conservan sus perfiles. Se mantiene el plan
emparejado y `original_beta_0.1`, β = 0,1 y λ = 0.
Selección ciega (evidencia local) ·
Resultado (evidencia local) ·
Liberación (evidencia local).

### Preparación geográfica y factorial

La auditoría offline usa delimitaciones provisionales de 3,030 y
1,535 km². Resultaron 1.120 y 551 celdas de 50 m. A 25 m son
4.680 y 2.318. El estimador D004 proyecta 345 MB de PNG de 50 m,
5,3 MB de embeddings y unos 39 min de render. Con ambas mallas
resultan 1,80 GB de PNG, 27,4 MB de embeddings, 143 min de render
y 7 min de embeddings. El XML F2 extrapolado suma 51,0 MB.
Estas cifras son proyecciones. Los nuevos catálogos tendrían IDs
distintos. Se conserva D004.

El PBF de F4 declara extensión suficiente, incluso con el margen
de 100 m. El snapshot F2 no cubre las áreas propuestas. El
inventario Mapillary de 5.337 metadatos aporta una cota inferior
de 490/1.120 centros urbanos con alguna toma observada a 100 m.
El Retiro queda fuera de su huella. Falta medir en ambas áreas
la cobertura efectiva de geometrías, vistas, secuencias y calidad.

Se verificaron 40 pruebas focalizadas y cuatro subpruebas. Se
incluyeron el contrato de refinamiento, la planificación de 160
filas ficticias, el agrupamiento GeoJSON del Top-10 y las
protecciones de las sesiones y de su caché. El agrupamiento se
mantuvo offline con un radio de prueba de 75 m. No se lanzaron
brazos experimentales ni se amplió la región activa.
[Código de auditoría](../fases/03_catalogo/Candidatos/scripts/audit_madrid_expansion_offline.py) ·
Cifras y huellas (evidencia local).

## 2026-11-28 — Extracción híbrida, par visual y auditoría de ampliación

### OSM — Extracción híbrida

El piloto combina el resultado F5.3 compacto con una gramática cerrada
para una afirmación original del observador sobre una plaza, parque o
jardín. Los resultados deterministas pasan el mismo formato, resolución
de spans y validadores. El rastro conserva fuente, turno, hash de la
unidad literal y los spans de entidad y relación. Las citas ambiguas,
las correcciones sin resolver y los conflictos se mantienen neutrales.
Un hecho duplicado aporta una sola evidencia y una salida F5.3 inválida
conserva el fallback. La proximidad recuperada queda indeterminada
hasta disponer de un intervalo calibrado.

La fixture predeclaró seis positivos y catorce controles iniciales sobre omisión
simulada del modelo. La regla y la composición recuperaron los seis
positivos, con cero omisiones y falsos positivos en esa fixture. También
pasaron dos casos de duplicidad, un control de JSON incompleto y un
control adicional de cita con comillas simples. El
resultado mide la gramática frente a esas entradas sintéticas y al
resultado F5.3 archivado que se detalla a continuación.

| H33 de desarrollo | Relaciones admitidas | Soportes geométricos | Pares indeterminados | Cambios de posición | Entradas nuevas en Top-10 |
|---|---:|---:|---:|---:|---:|
| F5.3 con salida archivada | 0 | 0 | 250 | 0 | 0 |
| Determinista | 1 | 12 | 38 | 45 | 1 |
| Híbrido | 1 | 12 | 288 | 45 | 1 |

La reserva, los cosenos y la política de puntuación son los mismos.
La diferencia de tiempo entre validaciones offline fue de unos 0,6 ms
en esta muestra. El índice compartido reutilizó EPSG:25830 y STRtree.
El resultado acredita soporte geométrico y efecto sobre ranking.
La medición de precisión queda pendiente. El uso híbrido es optativo
en el validador de desarrollo. Cero inferencias nuevas y cero GT.
Comparación (evidencia local).

### VLM — Nuevo par sobre la fotografía admitida

El plan original permanece pendiente de admisión para su fotografía.
El nuevo plan selló la foto ciega ya admitida, un claim de presencia
y un control OCR condicionado, con los mismos prompts V4, JPEG,
preprocesamiento, BF16/SDPA y top de prueba de 50 filas. Se
predeclararon dos concordancias y paridad de puntuación y orden con
`original_beta_0.1`, β = 0,1 y λ = 0. V4 devuelve un veredicto para el
control OCR. Una comparación de transcripción requeriría otro
contrato. La decisión `ACCEPT/USABLE_SCENE` proviene del gate ya
ejecutado sobre esa foto.

La única ejecución CUDA verificó el checkpoint y llegó a carga con
warmup omitido. MemoryGuard aplicó `STOPPED_MEMORY` por PSI avg10 de
0,54 frente al umbral de 0,10 en torno a 13,56 s de monitorización.
El pico muestreado de cgroup previo al STOP fue de 901 MB. La
ejecución quedó censurada antes de completar carga y carece de
veredictos, puntuaciones y mediciones comparables. La reconciliación
acreditó cgroup retirado y StageLease libre. El brazo CPU de este par
quedó sin lanzar. CPU sigue disponible como perfil provisional
con su OCR y gate anteriores. Los 48 veredictos CUDA conservan
su expediente. Plan nuevo (evidencia local) ·
Monitor (evidencia local) ·
Liberación (evidencia local).

### Centro y Retiro — Cobertura y coste

Se emitieron ocho peticiones a la API oficial de Mapillary, una
primera página de hasta 250 filas por cada cuadrante, con margen
de 100 m. El proveedor respondió en los ocho cuadrantes. La
muestra confirma disponibilidad en el Retiro, fuera del inventario
local anterior.

| Malla de 50 m | Candidatos | Fotos únicas | Secuencias | Celdas con toma observada ≤50 m | Celdas con toma observada ≤100 m |
|---|---:|---:|---:|---:|---:|
| Centro | 1.120 | 858 | 55 | 112 | 284 |
| Retiro | 551 | 534 | 60 | 86 | 226 |

Todas las fotos muestreadas tenían ángulo y `quality_score`; las
bandas del proveedor fueron 0,079–0,943 y 0,054–0,874.
El Centro aportó 174 panorámicas de 858. El Retiro aportó dos de
534. No se repitieron IDs dentro de cada zona. El presupuesto
indicativo para descargar las 1.392 filas a 133 kB por imagen
sería de 185 MB. Hubo cero descargas de fotografías. Las cifras
de proximidad son cotas inferiores de observación. La orientación
frente a la celda, la separación interior/exterior, la calidad de
píxeles y la duplicación perceptual requieren validación específica.
La cobertura efectiva de DialogueVPR y VLM sigue pendiente.
[Auditoría reproducible](../fases/03_catalogo/Mapillary/scripts/audit_madrid_mapillary_metadata.py) ·
Resultados de metadatos (evidencia local).

Los recortes locales del PBF Geofabrik y su margen exportaron
39.362 geometrías en Centro y 8.530 en Retiro. Incluyen 51 y
cero áreas `place=square`, 33 y 10 áreas `leisure=park`, y
229 y 82 áreas `leisure=garden`, respectivamente. El recorte
de inventario es una comprobación cartográfica. Los nuevos
manifiestos F2/F3 y sus cierres geométricos quedan pendientes.
Se comprobó la cabecera y la tesela central z16 de cinco PMTiles.
Contexto, patrimonio y vegetación dieron presencia en ambas
regiones. El mapa base D004 y la ortofoto HD requieren ampliar
cobertura. Los embeddings actuales de 768 dimensiones corresponden
a sus galerías D004. El cálculo de 1.671 candidatos de 50 m
proyecta 345 MB de PNG, 5,3 MB de embeddings, 39 min de render
y 1,8 min de embeddings. Queda pendiente regenerar esos activos
tras cerrar la auditoría, con las dos regiones en un espacio
lógico común. [Recorte OSM](../fases/02_cartografia_osm/Preparacion/scripts/audit_expansion_osm.sh) ·
PMTiles (evidencia local).

### Perfil interactivo, agrupamiento y B-11

El perfil ordinario permite sellar la elección de módulos por
sesión. En la prueba aislada, diálogo desactivado produjo E0
con Qwen y CT2L simulados para el test, persistió Top-50 y
reprodujo SSE desde el último evento. OSM y VLM se presentan
como pendientes cuando están seleccionados. La capa MapLibre
admite grupos de polígonos ligados al orden del Top-10 vigente.
Los casos sintéticos cubren adyacencia, componentes múltiples,
dispersión, Top-1 y ausencia de agrupamientos. El radio sigue
siendo un parámetro de desarrollo. Se conserva el servidor 8080.

La ventana de ejecución de PGX documentada exige coordinación real
de cargas ajenas, además de las comprobaciones existentes. Los
cargadores GPU e híbrido archivados carecen de una alternativa aún
apta para Q1. La residencia podría ahorrar cargas posteriores,
con el coste de mantener StageLease durante la vida del worker.
El primer prefill seguiría siendo necesario. En los runtimes locales
revisados falta otro entorno DQ-Pilot con equivalencia y peso de
memoria acreditados para esta entrada. Las pruebas por bloques se
conservan como experimentales. B-11 quedó en pausa y H26 permanece
en E0. La región ampliada y las 160 ejecuciones siguen sin activar.
[Ventana PGX](VALIDACION_FUNCIONAL_ORDINARIA.md#histórico-de-la-ventana-controlada-h26) ·
[Agrupamiento](../src/tfg_phase0/spatial_top10.py).

## 2026-11-28 — Consolidación OSM, reranking CPU y staging geográfico

### OSM y composición

Diez entradas nuevas se fijaron antes de ejecutar la prueba. La
fixture de omisión F5.3 recuperó tres contenciones elegibles y una
proximidad indeterminada. Seis controles quedaron neutrales con
correferencias sin resolver, correcciones, negaciones, ambigüedad
y menciones sin relación. No aparecieron falsos positivos en este
conjunto acotado. Se conservaron las comprobaciones anteriores de
duplicidad y la evidencia de desarrollo de H33.

Identificar un hecho literal acredita extracción. Encontrar 12
intersecciones compatibles en H33 acredita soporte geométrico.
Los 45 cambios de posición y la entrada al Top-10 acreditan efecto
sobre el ranking. La mejora de precisión geográfica requiere una
evaluación independiente.

La fixture de composición `refinement_result/v1` ejercitó un E0
Qwen/CT2L y ambos adaptadores activos con DialogueVPR desactivado.
Conservó reserva y cosenos, suprimió el claim visual de la plaza ya
puntuado por OSM, registró ajustes separados y reprodujo el orden OSM
exacto cuando el VLM quedó neutral. El E0 archivado de H33 procede de
una consulta literal y la foto admitida de la campaña CPU procede de
una selección ciega independiente. Hace falta alinear una foto
aprobada y la señal OSM con un mismo E0 Qwen/CT2L para el ensayo
combinado real. [Prueba combinada actual](../fases/04_integracion_ia/Refinamiento/VLM/tests/test_dialogue_visual_refinement.py). Original de `maplibre-pgx` recuperable con `git show fe194650:fases/04_integracion_ia/Refinamiento/VLM/tests/test_dialogue_visual_refinement.py`.

### Reranking CPU independiente

Una nueva autorización selló dos verificaciones, una foto ya
admitida y un candidato de una fixture Top-50. Los controles fueron
presencia de edificio y el literal OCR «Salida». El plan fijó 600 s,
un solo worker y cero reintentos. Qwen3-VL-8B-Instruct, checkpoint
original y CPU BF16/SDPA 8/1. Reutilizó el gate
`ACCEPT/USABLE_SCENE` sobre los mismos bytes.

El claim visual obtuvo `supported` en 220,22 s y el control OCR
`unverifiable` en 206,79 s. El OCR previo sigue conservado en su
propio expediente. El V4 actual expresa un veredicto condicionado
al literal, sin transcripción. La generación conjunta empleó
427,49 s y alcanzó 17,70 GB RSS, con 1,19 GB de pico muestreado
en cgroup y cero CUDA inicializada. Se verificaron cgroup
retirado y StageLease libre.

Con `original_beta_0.1`, β = 0,1, λ = 0 y min-max sobre las
50 filas, el modificador del único candidato con foto fue
0,0333. Pasó de 11 a 10. Los otros 49 conservaron ajuste visual
cero y se preservaron los cosenos de la fixture. El control
sin evidencia reprodujo exactamente las 50 posiciones.
Los resultados nativos son inferencia real. La asociación con el
candidato y la reserva fueron declaradas como fixture funcional,
sin cobertura visual completa ni conclusión geográfica.
Los planes CPU/CUDA y los 48 veredictos CUDA permanecen archivados.
Plan CPU (evidencia local) ·
Validación y métricas (evidencia local).

### Aptitud fotográfica y activos de staging

La consulta anterior usó páginas de 250 filas y hubo un cuadrante
con 250 resultados. La pasada con inventario persistido solicitó
una página de hasta 1.000 por cuadrante, con las mismas dos
delimitaciones y margen de 100 m. Los ocho cuadrantes devolvieron
entre 810 y 993 filas sin cursor adicional ni alcanzar el límite
pedido. Se cubrió la extensión de las dos consultas. La
exhaustividad aparente se limita a la respuesta del proveedor y
al momento de adquisición.

| Región | Fotos únicas | Celdas con toma próxima a la superficie ≤100 m | Celdas compatibles | Celdas con ≥2 secuencias compatibles |
|---|---:|---:|---:|---:|
| Centro | 3.686 | 824/1.120 | 710/1.120 | 476/1.120 |
| Retiro | 3.520 | 488/551 | 444/551 | 378/551 |

El índice EPSG:25830 conservó las distancias mínimas por celda,
bandas de orientación y la relación interior, de borde o exterior
respecto al polígono. Se exigió intersección del cono estable
para vistas perspectivas exteriores. Una toma compatible informa
la posibilidad de construir paneles DialogueVPR. Dos secuencias
compatibles informan la disponibilidad potencial multivista del VLM.
La utilidad exige además contenido observable y cobertura real
en los candidatos que devuelve el ranking.

El presupuesto predeclarado fue de 14 consultas Graph, seis
miniaturas y 3,6 MB como máximo. Se descargaron seis miniaturas
1024 × 768, una por región y estrato y de secuencias distintas.
Ocuparon 819.588 B. Cero duplicados de píxeles o pares perceptuales
en la muestra. Cuatro vistas fueron técnicamente útiles, una
limitada y una inutilizable por movimiento. Todas muestran
exteriores urbanos o de parque. Una cámara interior a una celda
describe su relación con el polígono y permite escenas exteriores.
La inspección de seis fotos carece de alcance para estimar una
tasa de aceptación global. Datos (evidencia local) ·
Revisión de píxeles (evidencia local).

En staging se materializaron dos manifiestos F1, un manifiesto
lógico de 1.671 candidatos y ambas selecciones F4. Los recortes
OSM y el inventario de geometrías permiten reconstruir el STRtree.
El índice comprobó 3.701 geometrías en Centro y 1.905 en Retiro.
La fuente PBF y el PMTiles de contexto comparten la misma fecha
e identidad, 2026-10-14. El PNOA HD corresponde a 2023 y sirve
de mapa de fondo. Ninguna de las huellas nuevas coincide con una
huella D004, por lo que sus embeddings quedan vinculados a su
galería original. El manifiesto de activación resume cobertura,
coste de raster y embeddings y las dependencias. Staging (evidencia local).

### Perfil ordinario y agrupamiento

El montaje optativo mediante factory probó creación, cierre E0
con diálogo desactivado, configuración persistida y replay SSE.
El API entrega el resumen del Top-10 en el perfil que configura
polígonos y radio. La interfaz permite activar o desactivar el
área prioritaria y filtra los grupos por rango e ID actuales.
La caché evita la reutilización de vistas caducadas si están
libres y conserva metadatos tras limpiar los bytes. El perfil
real, los adaptadores OSM y VLM y la capa calibrada siguen
pendientes del montaje supervisado. El 8080 y H26 siguen en su
configuración operativa anterior.

## 2026-11-28 — Factorial de 400 filas, composición real y ampliación material

La matriz sintética se regeneró offline con 50 IDs y ocho variantes. Cada
variante contiene los mismos 50 IDs y cumple 8/9/8 por región. Qwen textual
y CrossText2Loc están presentes en todas las filas. VLM está habilitado en
200. Faltan la confirmación del reparto, la cohorte independiente y la
autorización de campaña. [Protocolo](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

### E0 real compartido por OSM y VLM

E0 de origen `ID_LOCAL`. Se utilizó el texto
sintético de desarrollo con contención literal en plaza, Qwen3-8B
`en_cartographic` admitido y 253 candidatos reales ordenados por CT2L.
Se reconstruyó E0 desde su propuesta y recibo originales y se verificaron
los hashes de estado, F1 y F4. El expediente conserva la sesión histórica,
descarta turnos posteriores para esta proyección y desactiva DialogueVPR.
La selección quedó fijada antes de puntuar en este expediente y sin GT.

OSM usó una anotación manual ligada a offsets y la política positiva de
desarrollo con β = 0,1. Dio cinco pares con soporte en la reserva real y
45 indeterminados. VLM verificó una sola vista Mapillary del panel E0, con
hash de los bytes, clasificación geométrica recalculada, procedencia y
control de calidad `ACCEPT/USABLE_SCENE`. La revisión corrigió la
asociación del compilador que atribuía el ladrillo a la plaza. El claim
literal revisado se limitó a la fachada. Su resultado `unverifiable`
acreditó una señal neutral. Con la foto y el gate ya admitidos se hizo
una única segunda verificación de presencia, con resultado `supported`.
Ambas usaron CPU BF16/SDPA y los pesos originales de Qwen3-VL-8B-Instruct.

Se filtró la presencia de plaza como duplicada de la contención OSM antes
de planificar las tareas visuales. OSM cambió 13 posiciones. El ajuste
visual de 0,0333 movió una celda del 10 al 9 e intercambió dos posiciones.
Los 50 IDs y los 253 cosenos se conservaron. Se verificó la reproducción
exacta del ranking OSM con VLM neutral y el conjunto de Top-10 permaneció
igual tras VLM. El resultado conserva los dos módulos y los recibos de
StageLease con cgroups retirados. El análisis es funcional. La política
combinada permanece provisional y la precisión geográfica sigue pendiente.
Selección (evidencia local) ·
Composición (evidencia local).

### Material de ampliación y aptitud fotográfica

El catálogo lógico validado contiene 1.671 celdas de 50 m, con 5.606
geometrías OSM proyectadas y las selecciones F4 vinculadas por SHA-256.
La construcción y verificación local de catálogo e índices empleó 0,434 s.
La auditoría de clausura PBF comprobó todas las referencias de vías por
lectura en flujo. Quedaron miembros de relaciones sin resolver. La
comprobación previa de `osmium check-refs -r` terminó con código 137 bajo
el límite de 1 GiB del contenedor. El cierre F2/F3 de ejecución sigue pendiente.

Se generaron dos PMTiles de PNOA 2023 HD mediante ocho bloques WMS
del IGN. Se validaron 360 teselas de Centro y 193 del Retiro en z14–18.
El conjunto ocupa 34.068.682 B, tardó 51,57 s y alcanzó un RSS máximo de
279.224 KiB. La auditoría comprobó todas las teselas del mapa vectorial
base para ambas zonas. Los recursos se guardaron en staging.

La muestra amplió la inspección a tres vistas por región y estrato. Se
decodificaron 18 imágenes, con cinco reutilizadas y 13 nuevas. Ocupan
2.293.863 B, de los cuales 1.641.515 B son nuevas descargas. La auditoría
duró 12,06 s con RSS máximo de 72.808 KiB. No hubo duplicados exactos ni
pares con distancia dHash ≤ 5. Una cámara situada en una celda del Retiro
estaba en un túnel y la toma era inutilizable para el escenario superficial.
La otra vista inutilizable tenía desenfoque por movimiento. La cobertura
geométrica potencial se mantuvo en 1.154 celdas y 854 disponían de dos
secuencias geométricamente compatibles. La inspección no estima la
proporción útil del inventario ni una métrica de precisión de modelo.
Al tamaño medio muestral, 7.206 miniaturas ocuparían aproximadamente
0,92 GB más metadatos e índices. La adquisición completa no se inició.
Recursos (evidencia local) ·
Revisión (evidencia local).

## 2026-11-28 — Cierre local F2/F3 de Centro y Retiro

Se usó el PBF Geofabrik Madrid del 14 de octubre de 2026 a las
20:21:12 UTC, con SHA-256
`9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8`.
Los recortes F2 conservan coordenadas WGS84, los IDs del snapshot y
todos los nodos referenciados por las vías. La clausura geométrica
recuperó 374 vías y 9.104 nodos en Centro y 108 vías y 2.136 nodos en
Retiro. El filtro conservó las geometrías completas de las vías que
cruzan los límites. El XML final ocupa 24.447.063 B y 7.666.960 B,
respectivamente. La selección y las membresías fuera del recorte
se registraron por relación y por tipo de referencia.

| Región | Nodos | Vías | Relaciones | Geometrías F3 | Asociaciones F3 | Multipolígonos válidos |
|---|---:|---:|---:|---:|---:|---:|
| Centro | 104.728 | 15.140 | 1.894 | 85.090 | 88.216 | 9.448 |
| Retiro | 31.716 | 3.979 | 443 | 22.372 | 21.872 | 1.827 |

Centro conserva 644 miembros geométricos ausentes de los límites
administrativos `r349055`, `r6426653` y `r1311341`. La auditoría
espacial excluyó esos tres multipolígonos incompletos. Retiro cerró
todas las membresías geométricas. Las referencias contextuales
pendientes se registran por separado. Expandir sus relaciones de
forma transitiva excedió el presupuesto histórico de 50 MiB y el
alcance de contexto de F3. El primer extractor de IDs agotó su
cgroup de 2 GiB. La extracción en flujo cerró las geometrías
locales en 123,2 y 124,1 s sin pedir otro snapshot.

F3 conserva D049, las asociaciones por intersección y el contexto de
miembros asociados en un salto. La materialización y reconstrucción
del índice STRtree verificaron las 1.671 celdas en EPSG:25830. Los
bundles ocuparon 85.700.397 B y 23.522.020 B y tardaron 8,84 y
2,56 s. Se comprobó por separado la validez Shapely de los
multipolígonos exportados por Osmium. F3 sigue usando sus tipos de
objeto y reglas originales para las asociaciones operativas.
F2 (evidencia local) ·
F3 (evidencia local) ·
Multipolígonos (evidencia local).

### Raster F4 verificados

Mapnik 3.1.0 y OSM Carto 5.9.0 produjeron 1.120 PNG de Centro y
551 de Retiro a 512 × 512 RGB. Cada PNG corresponde a una celda de
50 m y está ligado por SHA-256 al candidato, selección, mosaic y
estilo. El mapa fuente se renderizó en EPSG:3857 y las operaciones
métricas de F3 permanecieron en EPSG:25830. Se generaron los 1.671
PNG y se reutilizaron cero de D004. El tamaño suma 299.535.025 B.
El control detectó cero PNG duplicados dentro de cada región y
cero celdas sin imagen. Centro empleó 234 s de render y Retiro 108 s.
La revisión de ocho imágenes incluyó plazas, manzanas y bordes
urbanos, caminos, jardines y agua. Mapnik registró una advertencia de
soporte SVG `clip-path` durante Retiro y completó los PNG.
Muestra (evidencia local) ·
Auditoría (evidencia local).

El presupuesto consideró 1.448.238.986 B descomprimidos para los ZIP
Carto, PostGIS y los PNG. La importación global tuvo varias paradas por
reclaim global y liberó contenedores y StageLease. Una señal OOM global
se atribuyó mediante eventos Docker a un extractor Osmium propio que
se retiró antes de continuar. En otro intento la importación se completó
y el render no arrancó por la ausencia de `/usr/bin/time` en la imagen.
Centro se selló completo después de sustituir ese medidor. La guarda
detuvo Retiro y se conservaron los 1.120 PNG de Centro.

Retiro continuó a partir de las cuatro tablas OSM ya importadas en su
PostGIS temporal propio. OGR seleccionó geometrías completas en la
envolvente EPSG:3857 del PBF regional más 20 km por lado. Los ocho
controles distribuidos de Centro reprodujeron los PNG originales
byte a byte antes de admitir Retiro. Esta comprobación es muestral.
El expediente final registró 128,65 s, 4.466.445.925 B de pico
conjunto de almacenamiento en Retiro y 1.653.915.648 B de pico de
memoria del cgroup. La primera importación completa registró un pico
de almacenamiento de 5,69 GB. El último terminal certificó ambos
manifiestos y la retirada del cgroup. Todas las operaciones se
autorizaron individualmente y conservaron cero reintentos automáticos.
Control (evidencia local) ·
Recursos (evidencia local).

### Embeddings F4 en CUDA

El lote selló 1.120 embeddings de Centro y 551 de Retiro, con un
vector FP32 normalizado L2 de 768 componentes por PNG. Se mantuvieron
el checkpoint original `long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth`,
CLIP ViT-L/14 a 336 px y su preprocesado oficial. Los manifiestos
consignan CUDA 13.1, Python 3.12.3 y las revisiones de PyTorch y
torchvision NGC 26.02. El contenedor local tiene un digest propio.
Se codificaron los PNG nuevos con la torre visual intacta y se usó
una sola carga mmap. Los pesos de las capas textuales quedaron
mapeados en CPU durante la codificación visual.

La primera ejecución paró durante la carga con PSI global y local.
El supervisor acreditó la liberación mediante reconciliación. La
segunda paró durante la transferencia del modelo completo por reclaim
global. La tercera completó la transferencia de la torre visual y
los dos lotes con el mismo método `encode_image` y las mismas guardas.
La carga empleó 8,52 s. La codificación y el sellado emplearon 37,68 s
en Centro y 17,62 s en Retiro. El tiempo total fue de 64,01 s. El
cgroup alcanzó 2.408.292.352 B y CUDA reservó hasta 1.283.457.024 B.
El postflight acreditó ambos manifiestos y la liberación del worker.
Embeddings (evidencia local) ·
Fases (evidencia local) ·
Recursos (evidencia local).

### Recuperación conjunta y pruebas de staging

Se verificaron los manifiestos, PNG, IDs y SHA-256 antes de concatenar
las matrices regionales. La matriz conjunta tiene 1.671 × 768 valores
FP32 finitos, 1.671 IDs únicos y cero vectores idénticos. Las normas
L2 van de 0,99999982 a 1,00000012. Los ficheros NPY ocupan 5.133.568 B
y los bundles con IDs y manifiestos, 5.296.718 B.

Una consulta inglesa sintética de desarrollo produjo un único vector
textual con el cargador mmap ya validado para la torre textual. Una
operación matricial puntuó las 1.671 celdas de las dos regiones. Top-50
y Top-10 conservaron el orden global, con 10 y 2 candidatos de Centro
respectivamente. La verificación de assets tardó 2,829 s, la carga
4,802 s, la codificación 0,268 s y el ranking 0,022 s. CUDA reservó
587.202.560 B como máximo. El postflight liberó StageLease. Esta
consulta carece de referencia geográfica y su objetivo es funcional.
Ranking (evidencia local) ·
Recursos (evidencia local).

Con el mismo ranking, el verificador geométrico volvió a construir los
dos índices F3. Los controles utilizaron intersecciones reales en
EPSG:25830, con un claim sintético por región y las 50 celdas de la
reserva diferenciadas por procedencia. Hubo 41 soportes y nueve
resultados no verificables. Se conservó el orden y se omitió el scoring.
Para el Top-10, el resumen de polígonos dio dos componentes conexas,
tres aislados, Top-1 agrupado y 2.797,35 m de dispersión máxima.
Verificador (evidencia local) ·
Sesión (evidencia local).

La auditoría Mapillary empleó 7.206 metadatos únicos y las 18
miniaturas ya disponibles. Se conservó el criterio geométrico, de
rumbo, dimensión y deduplicación. El Top-10 real ofreció cuatro
asignaciones por metadatos y cero vistas de esas celdas en la caché.
Los seis controles con celdas reales dieron de dos a cinco opciones
por metadatos. La cobertura potencial de 1.154 celdas y el recuento
10/6/2 de la muestra siguen siendo descriptivos. No hubo descargas
nuevas ni cambio del mínimo B_adaptive.
Paneles (evidencia local).

Chromium pintó ambas ortofotos HD y la base vectorial con PMTiles
locales. El Top-10 y los grupos procedían del mismo ranking. En el
primer control, el estado de cámara permitía capturar el fotograma de
transición antes de pintar Retiro. Se corrigió la actualización del
estado al mover la cámara y se verificaron las dos capturas finales.
FastAPI aislado persistió el ranking real con Qwen simulado. Tras
reabrir la sesión conservó área, identidad, orden y reserva. SSE
reprodujo una transición. La batería focalizada pasó 33 tests Python,
cuatro subtests y 11 pruebas de frontend.
Navegador (evidencia local) ·
Configuración (evidencia local).

## 2026-11-29 — Recuperación visual, F5.3 restringido y calibración

La sesión ordinaria completó su tramo visual con una operación sucesora
de gate y un worker de dos claims. Los tramos admitidos sumaron 1.082,20 s
con fotografía persistida. Se registraron un `supported`, un
`unverifiable`, fallback OSM exacto, 50 IDs finales y una sola vista
puntuada. Chromium y SSE reprodujeron el ranking persistido.
Recibos (evidencia local).

El ensayo F5.3 aislado sobre E0 archivado ejecutó una generación CPU
con restricciones de tokens por esquema compacto. Terminó por EOS con
161 tokens, validez automática y revisión de hechos conservadora.
La reutilización de características visuales pasó una comparación
sintética de logits en BF16 y redujo 58,22 s en dos claims reales
con las salidas nativas idénticas. El estudio de cobertura local encontró
32 y 20 celdas con una opción de metadatos en dos reservas reales.
F5.3 (evidencia local) ·
Reutilización del encoder (evidencia local) ·
Cobertura (evidencia local).

Una única Q1 DQ-Pilot CPU BF16 con seis vistas verificó la entrada de
1.680 tokens visuales. El preflight permitió la ejecución y MemoryGuard
detuvo la generación antes del primer token por presión local del
cgroup. Se verificó el cierre completo con el expediente H26 intacto.
Q1 experimental (evidencia local).

## 2026-11-29 — Reproducción offline de la consolidación OSM, VLM y DialogueVPR

La ruta OSM reprodujo cuatro soportes sobre la misma reserva Top-50
con la salida restringida válida y la salida histórica inválida. En
la primera reproducción unió dos procedencias del mismo literal en
una sola puntuación. En la segunda solo puntuó el hecho determinista.
El tiempo de geometría fue de 5,11–5,13 s. El control sin evidencias
conservó el fallback exacto. La fixture Qwen3-VL BF16 conservó logits
y tokens, reutilizó una codificación y volvió a calcularla al cambiar
los píxeles. La traza CPU de DialogueVPR registró el final normal y
la parada censurada, ambos offline. Sin modelos de producción, GT o
peticiones externas durante la reproducción. Comprobaciones (evidencia local).


## 2026-11-29 — Gate y claims en un worker

El expediente de Fase 4 usó una operación delegada, una foto de desarrollo
archivada y dos claims V4 ya revisados. Conservó Qwen3-VL-8B-Instruct,
los cuatro shards originales, CPU BF16/SDPA 8/1, los prompts y los
presupuestos de 48 tokens para gate y 24 por claim. StageLease, cgroup,
MemoryGuard, preflight vivo y postflight cubrieron el worker completo.
Cero reintentos, llamadas a Data&AI e inferencias durante la comprobación
posterior del procesador.

| Control | Resultado real |
|---|---|
| Admisión | `ACCEPT/USABLE_SCENE`. Salida nativa idéntica al archivo CPU. |
| Presencia y OCR «Salida» | `supported` y `unverifiable`. Ambos JSON nativos idénticos. |
| Residencia | Una carga y una codificación visual. Dos reutilizaciones. |
| Latencia | 645,17 s de operación supervisada. 604,11 s en el tramo del worker que comprende gate y claims. |
| Memoria | Pico RSS 17,94 GB, máximo muestreado de cgroup 1,40 GB y cero CUDA. |
| Postflight | Conforme. Proceso cerrado, cgroup retirado y liberación de StageLease verificada. |

La prueba real hizo tres preprocesamientos. El procesador entrega
`[[imagen]]` al preprocesador. El ajuste posterior incluyó ese formato
en la caché de una sola foto. Al pasar el mismo JPEG y los tres prompts
por el procesador local, se reprodujeron todos los tensores bit a bit
con una preparación y dos reutilizaciones, sin cargar los pesos ni
hacer otra generación.

El perfil evita una verificación de pesos, carga y ciclo de supervisión
por foto frente a dos workers separados. Conserva el gate y el prefill
textual de cada claim. Un lote de varias fotos podría amortizar más costes
si procesa las fotos secuencialmente y libera las referencias visuales
entre ellas. Aumentaría la duración del StageLease y el coste de una
parada. La comparación mide una sola foto y no estima el rendimiento
ni la memoria de un lote. El preset de 8080 mantiene sus opciones
vigentes y el camino experimental se activa con
`ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS=true`.

Comparación real (evidencia local) ·
Equivalencia del preprocesador (evidencia local) ·
[Calibración offline de Fase 5](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#calibración-offline-y-ejecutor-factorial).


### Comparación temporal con los dos workers archivados

Se comparó la misma foto, el mismo gate y los mismos dos claims CPU
BF16 sobre los recibos conformes. La ventana homogénea empieza en
la primera muestra archivada del preflight y termina en la última
muestra del postflight, con reloj monotónico del host. Se suman las
dos ventanas independientes y se deja fuera el intervalo entre ellas.

| Medida | Gate y claims independientes | Worker conjunto |
|---|---:|---:|
| Ventana supervisada | 696,79 s | 644,95 s |
| Antes de la primera traza y después de liberar referencias | 56,62 s | 28,33 s |
| Verificación de pesos | 16,86 s | 8,44 s |
| Carga de procesador y modelo | 0,97 s | 0,43 s |
| Generación del gate | 186,96 s | 245,07 s |
| Tramos de generación de claims | 426,93 s | 355,99 s |
| Pico RSS | 17,70 GB | 17,94 GB |
| Máximo muestreado en cgroup | 1,20 GB | 1,40 GB |

El conjunto redujo la ventana observada en **51,84 s (7,4 %)**.
Los intervalos externos al worker y la verificación de pesos explican
36,71 s de la reducción. El gate tardó más y los claims menos. El
postflight de las tres operaciones fue conforme, sin disparos ni
avisos de memoria. El ahorro es una comparación histórica emparejada
de una foto. La variación entre ventanas de la PGX impide generalizar
la magnitud a otras fotos o presupuestos.

Para la combinación validada de una foto, un gate y dos claims, el
worker conjunto es el candidato de optimización mejor respaldado.
El perfil ordinario de la PGX conserva temporalmente dos workers
por su evidencia de estabilidad en más casos y su menor pico. La
congelación requiere la integración continua tras B-11 y la decisión
sobre el presupuesto visual. Cero inferencias nuevas en esta
comparación.
Tabla con hashes y trazas (evidencia local).

## 2026-11-29 — Rendimiento de la PGX GB10

### Fase 4 · Hardware, carga y diagnóstico

La consulta pasiva local confirmó `aarch64`, NVIDIA GB10, driver
`580.173.02`, capacidad CUDA `12.1` y cgroups v2. La RAM visible para
Linux fue 127.534.336 KiB y había 95.182.544 KiB disponibles en la
muestra. El perfil GB10 de 128 GB usa LPDDR5x unificada de 273 GB/s,
CPU Arm de 20 núcleos y GPU Blackwell. El pico anunciado de 1 PFLOP
corresponde a FP4 con dispersión. El rendimiento BF16 del TFG se
establece por medición. PyTorch 2.11.0+cu130, Transformers 5.9.0,
safetensors 0.7.0 y BF16/SDPA están acreditados en expedientes ARM64.
El valor `N/A` de framebuffer en `nvidia-smi` es esperado en ese
sistema. [NVIDIA GB10](https://docs.nvidia.com/dgx/dgx-spark/hardware.html) ·
[Capacidad CUDA](https://developer.nvidia.com/cuda/gpus) ·
[Contabilidad UMA](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html).

| Causa investigada | Evidencia y consecuencia |
|---|---|
| Compatibilidad de software e aislamiento | Las campañas CUDA de Qwen textual, VLM y una pregunta H27 acreditan compatibilidad de sus binarios con la GB10. Las operaciones recientes son de otro alcance y tienen supervisión continua. También hubo un montaje OCI fallido antes del worker y una carrera de observación del cgroup al cierre, identificados por sus recibos. |
| Materialización y transferencias | El loader con mapa CUDA explícito construye el modelo en meta y usa vistas de safetensors abiertas en CPU. Materializar en destino implica copiar los bytes BF16. No se observó un segundo modelo CPU completo ni un segundo pase completo H2D. Las páginas del archivo, los destinos CUDA y los temporales comparten DRAM. La carga secuencial, CPU→CUDA, el staging pinned y la omisión del warmup ya tienen antecedentes censurados. |
| Allocator CUDA | La reserva anticipada de Transformers añade una asignación. Omitirla en el VLM avanzó hasta 138/750 tensores en un intento y dejó otro censurado por PSI en carga. `expandable_segments` puede ayudar ante fragmentación demostrada. Faltan diferencias sostenidas entre asignado y reservado y un perfil por fase que justifiquen cambiar el allocator. `low_cpu_mem_usage` es legado en el runtime sellado 5.9.0. |
| Presión, reclaim y cgroups | `memory.current` es cargo local y `MemAvailable` expresa margen global recuperable. RSS cuenta mapeos y PSS reparte páginas compartidas. Los picos CUDA de PyTorch cubren su allocator. Se registran las cuatro perspectivas con `memory.stat`, `memory.events`, rollup de RSS/PSS, deltas PSI y reclaim. Sus valores tienen alcances distintos y los picos de RAM y CUDA carecen de suma física válida en UMA. |
| Prefill y KV | Q1 H26 completó visión con nueve fotos y paró en prefill textual con 3.236 tokens. Su KV BF16 de entrada se estimó en 177 MiB y la de F5.3 de 660 tokens en 93 MiB. Son estimaciones sin activaciones. Reducir la MLP y trocear el prefill ya se estudió. La sonda troceada sin padding no redujo RSS y el ensayo real de MLP no llegó al primer token. El backend concreto que elige SDPA depende de dispositivo, forma y máscara. |
| Procesamiento visual y cargas repetidas | Encoder y preprocesador de una misma foto son reutilizables con identidad comprobada. El lote visual archivado empleó el 85,9 % de su ventana en inferencia. Qwen y VLM CPU cargaron en menos de 1 s en la ruta ordinaria, con coste posterior en prefill y verificación. Quitar únicamente el loader CPU apenas cambia la pared. Verificar pesos y realizar dos ciclos de supervisión cuesta tiempo incluso cuando la carga es breve. |

[Carga Transformers](https://github.com/huggingface/transformers/blob/v5.9.0/src/transformers/modeling_utils.py) ·
[Safetensors](https://huggingface.co/docs/safetensors/en/metadata_parsing) ·
[Allocator y estadísticas de PyTorch](https://docs.pytorch.org/docs/stable/notes/cuda.html#memory-management) ·
[SDPA](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) ·
[KV cache](https://huggingface.co/docs/transformers/main/kv_cache) ·
[Kernel cgroups v2](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files) ·
[PSI](https://docs.kernel.org/accounting/psi.html) ·
[Cierre GB10 de Q1](../fases/05_experimentos/Rendimiento/README.md#hist-dq-q1-gb10-technical-closure) ·
[Prefill incremental](#b-11--prefill-incremental).

#### Materialización experimental con lectura acotada en Qwen3

Los expedientes aplicaban `RWF_DONTCACHE` a la pasada de SHA y
mapeaban los pesos al materializarlos. La intervención probada ahora
aplica la lectura posicional con ese modo al payload de safetensors
en bloques reutilizables de 1 MiB. En la fixture de Qwen3 sintético
BF16/SDPA sobre ext4, 25 tensores repartidos en tres shards sumaron
8.979.968 B. Ambos brazos partieron de cero páginas residentes en
sus archivos temporales. Después de tocar todos los pesos, el brazo
mmap dejó 2.195 páginas residentes y la lectura acotada dejó 12,
un descenso del 99,45 % en esa métrica. Pesos, logits y cuatro
tokens greedy coincidieron bit a bit. CUDA no se inicializó.
Las recomendaciones de descarte se limitaron a los archivos
temporales de la sonda, propiedad del proceso. [Sonda CPU](../scripts/probe_qwen3_safetensors_dropbehind.py) ·
Recibo (evidencia local) ·
[Semántica Linux de RWF_DONTCACHE](https://www.kernel.org/pub/linux/docs/man-pages/book/man-pages-6.16.pdf).

Reproducción con PyTorch 2.11.0+cu130 y Transformers 5.9.0 en el
kernel local 6.17.0-1031-nvidia. El SHA-256 de la sonda es
`e8f06a0628a496f4381085ea55898444f06af5abbf1910d275bd0b81824fde3a`
y el del recibo es
`464c3e1eff3e2455642a7ca5694332515fcf76e53831ceb86eb8a829e270c10d`.

```bash
python scripts/probe_qwen3_safetensors_dropbehind.py --workspace .runtime
```

Se acredita un mecanismo para limitar las páginas nuevas retenidas
en la lectura del payload. Según el kernel, las páginas que ya se
encontraban en caché pueden permanecer. El siguiente gate técnico
es materializar en destino CUDA con un búfer fijo, verificar bytes,
mapeo y buffers propios de Qwen3, y medir el cargo y el reclaim
durante la carga real. La sonda mide residencia al final de cada
lectura, con copia CPU. Faltan pico durante la transferencia, coste
de H2D y prueba con el checkpoint completo. El lanzador ordinario
de texto sella Qwen CPU. Los lanzadores CUDA archivados o bien
ligan otro contrato de inferencia, o bien corresponden a otros
modelos y planes. No existe un paquete de esta intervención que
haya pasado el preflight específico con MemoryGuard, StageLease,
cgroup, DQ56, autorización delegada y postflight verificable. No
se ejecutó un worker CUDA ni se consumió la Q1 autorizable.

#### Dispositivos y secuencia

```mermaid
flowchart TD
  A["Descripción"] --> E["Qwen3-8B · CPU operativo"]
  E --> R["CrossText2Loc · CUDA FP32"]
  R --> D{"Diálogo activo y Q1 habilitada"}
  D -->|Ronda admitida| Q["DQ-Pilot · B-11"]
  Q --> W["Respuesta registrada y Qwen E1–E3"]
  W --> R
  D -->|Cierre u OFF| O["Qwen3-8B F5.3 y verificador OSM · CPU"]
  O --> V["Qwen3-VL-8B · CPU BF16"]
  V --> F["Ranking, persistencia, SSE y MapLibre"]
```

Los módulos opcionales se omiten según el brazo. El relevo mantiene
un worker bajo StageLease y exige acreditar la liberación antes de
cargar el siguiente modelo. Qwen E0, actualizaciones y F5.3 comparten
checkpoint, pero tienen prompts, KV y contratos diferentes. En la
ruta completa CT2L y DialogueVPR se intercalan. Retener Qwen entre
ambos ocuparía memoria unificada mientras ejecutan otro modelo.
Puede amortizar carga en un lote consecutivo con el mismo perfil y
KV por entrada, sujeto a su propio plan, aislamiento y equivalencia.
El worker conjunto VLM ya acreditó un gate, OCR condicionado y
claims de una foto con una carga. Conviene probar su sucesor
multivista de forma secuencial bajo una sola operación, con filtro
geométrico previo, identidad de recibos y caché acotada a la foto
vigente. Conserva el presupuesto de cinco tramos como calibración,
Top-50, neutralidad por falta de foto y `original_beta_0.1`.

### Fase 5 · Comparación CPU/CUDA y reloj del recorrido

Las mediciones de cada columna están verificadas en su expediente.
La aceleración CPU/CUDA requiere el mismo prompt, entrada, esquema
y trabajo. Los ensayos archivados de los dos dispositivos no
proporcionan ese emparejamiento para los tres modelos generativos.

| Componente | Tiempo CPU | Tiempo CUDA | Aceleración CPU/CUDA | Memoria observada | Equivalencia y estado |
|---|---:|---:|---|---|---|
| Qwen3-8B inicial | 118,17 s supervisados. Carga 0,34 s y generación 63,15 s con 45,90 s de TTFT, 48 tokens y 2,73 tok/s decode | F5.2b cargó en 82,04–89,28 s. Media de generación 1,266–1,270 s, lote de 18 | Pendiente | CUDA histórico 16,43 GB asignados en el pico | CPU operativo. CUDA experimental con otros textos y prompts. [F5.2b](../fases/04_integracion_ia/Qwen/README.md#docs-qwen-91-f52b-transformación) |
| CrossText2Loc | Sin par FP32 en la galería conjunta | 35,03 s supervisados. Carga 4,819 s, codificación 0,298 s y cosenos de 1.671 candidatos en 0,003 s | Pendiente | 524 MB CUDA asignados y hasta 1,12 GB en `memory.current` | CUDA FP32 operativo con la torre textual directa. [Recorrido parcial](TFG_COMPLETION_ROADMAP.md#fase-oficial-4--línea-base-observada-y-presupuesto-visual-provisional) |
| DialogueVPR Q1 | Cuatro fotos históricas. Carga 3,40 s, generación 502,86 s, TTFT 150,80 s, 438 tokens. Panel operativo de nueve censurado | H27 histórico. Carga 93,82 s y generación 42,46 s. Intentos secuenciales recientes censurados | Pendiente | Histórico CPU 17,44 GiB RSS y 2,59 GiB cgroup. H27 CUDA 17,49 GB asignados | B-11. Paneles y supervisión distintos, utilidad discriminativa sin acreditar. [CPU](../fases/05_experimentos/Rendimiento/README.md#hist-dq-cpu-resident) · [H27](#2026-11-23--validación-mínima-en-gb10-sin-lanzamiento-nuevo) |
| Qwen3-8B F5.3 | 277,39 s de etapa histórica con OSM. JSON Schema actual 204,02 s de generación, TTFT 154,94 s y decode 49,07 s para 161 tokens con EOS | Extracción histórica 15,88 s de media con formato anterior, 87,42 s de carga y 1/10 válidas en la primera campaña | Pendiente | Histórico CPU 15,11 GB RSS, PSS muestreado 8,05 GB y cgroup hasta 1,13 GB. CUDA histórico 16,54 GB asignados | CPU restringido operativo. CUDA actual sin calificar. [Extracción histórica](../fases/04_integracion_ia/Qwen/README.md#docs-qwen-93-f53) · [JSON Schema](TFG_COMPLETION_ROADMAP.md#fase-oficial-4--vocabulario-f53-y-fuentes-independientes) |
| Geometría OSM | 0,001 s en fallback y 5,11–5,13 s con claim admitido | — | — | Sin pico aislado | CPU operativo, con sensibilidad a claims y geometrías. [Medidas](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-temporal-por-variante) |
| Qwen3-VL-8B | Gate y dos claims en la comparación emparejada CPU, 696,79 s separados y 644,95 s conjuntos supervisados. Cargas 0,97 y 0,43 s, respectivamente | H11, carga 97,88 s y lote de 432 llamadas en 595,27 s. OCR y par actuales censurados | Pendiente | Worker conjunto CPU 17,94 GB RSS y 1,40 GB cgroup. H11 CUDA 18,08 GB asignados y 18,51 GB RSS | CPU operativo. CUDA experimental. Equivalencia de V4, gate, OCR, admisión y ranking CPU/CUDA pendiente. [VLM CUDA](../fases/05_experimentos/VLM/README.md#docs-phase_vlm_integration_stage1_results-h11-con-pipeline-real) · [Par CPU](#comparación-temporal-con-los-dos-workers-archivados) |

En el par visual CPU, el conjunto ahorró **51,84 s (7,44 %, 1,080×)**
de reloj supervisado por una foto. En otro par, reutilizar el encoder
ahorró **58,23 s (17,85 %, 1,217×)** de inferencia de dos claims.
Ambas cifras tienen referencias distintas y no se suman. Los 532,75 s
del filtro geométrico son un ahorro potencial por replay de una reserva,
con la misma evidencia admitida. Recibo de encoder (evidencia local) ·
Replay del filtro (evidencia local).

| Tramo de 8080 | Reloj disponible |
|---|---|
| Interpretación inicial y recuperación | 118,17 s + 35,03 s |
| Adquisición Mapillary | 10,04 s y diez descargas, medidos en la consulta original |
| Q1/E1/recuperación E1, Q2/E2/recuperación E2, Q3/E3/recuperación E3 | Pendientes en el perfil de 1.671 candidatos con diálogo. Tiempo de espera de la respuesta humana o simulada también pendiente |
| Extracción F5.3 y geometría | 277,39 s de etapa histórica. El fallback geométrico tomó 0,001 s. El ensayo posterior restringido y la geometría con claims son observaciones separadas |
| Gate visual | 258,47 s de ventana supervisada en la reanudación |
| OCR | 206,79 s de generación para el literal condicionado «Salida» en otra fixture CPU. La consulta de 8080 carecía de un OCR equivalente |
| Claims | 342,68 s de ventana del worker. Veredictos de 162,15 y 164,05 s dentro de ella |
| Reranking, persistencia y visualización | Incluidos en la pared, sin desglose en la sesión histórica. El sucesor visual hasta persistencia y SSE tomó 651,51 s |

La línea base válida de 8080 acumuló **1.092,24 s (18 min 12 s)** con
la adquisición original y los tramos admitidos tras reanudación,
DialogueVPR desactivado. El reloj de calendario fue 2.337,92 s con
detención, pausa y gate previo. El parcial histórico fue **659,10 s
(10 min 59 s)** en API y 659,27 s en navegador. El VLM y la adquisición
representan aproximadamente el 61 % del acumulado válido, F5.3/OSM
el 25 %, Qwen inicial el 11 % y CT2L el 3 %.
Recibo del recorrido (evidencia local) ·
[OCR independiente](#reranking-cpu-independiente).

El adaptador ordinario registra ahora pared de F5.3, geometría y
scoring de OSM, selección fotográfica con indicador de reutilización,
filtro previo, gate o worker conjunto, veredictos restantes y
reranking. La pared de los workers incluye supervisión. El recibo de
fase desglosa carga, paso de prefill/primer token y generación cuando
existen marcadores. Una futura medición continua debe correlacionar
los tiempos monotónicos y los eventos SSE de admisión y persistencia
con el reloj del navegador. En una comparación CUDA, sincronizar
antes de leer fronteras de fase, registrar TTFT desde generación y
prefill por separado, y publicar RSS/PSS, CUDA asignada/reservada,
cgroup, PSI, reclaim y postflight. Comparar estructura, fidelidad,
gate, OCR condicionado, claims, scores y ranking de los mismos 50
IDs. El acuerdo funcional de un par deja pendiente la equivalencia
científica. **15 pruebas focalizadas** del refinamiento y adaptador
factorial pasaron sin modelos. La telemetría se verificó en fixtures.
La consulta de solo lectura en 8080 confirmó el catálogo de 1.671
candidatos. [Adaptador](../backend/atlas_api/dialogue_refinement.py).

#### Viabilidad de los objetivos

| Objetivo | Estado con la evidencia disponible |
|---|---|
| Qwen inicial y cada actualización, 5–15 s | Inferencia CUDA histórica de texto corto dentro del rango, con cargas frías por encima. Faltan los prompts actuales y el coste bajo guardas en CUDA. |
| CT2L, 1–5 s | Inferencia de 0,301 s validada. Carga más inferencia 5,120 s y pared 35,03 s. El objetivo de pared requiere amortizar carga y supervisión de manera acreditable. |
| DialogueVPR, 10–30 s por pregunta | H27 CUDA tomó 42,46 s de generación y el panel operativo sigue censurado. El rango no está acreditado. |
| F5.3, 5–20 s | CUDA histórico alcanzó 15,88 s de media con admisión insuficiente. El caso restringido útil tiene 161 tokens. Un cálculo ideal de decode que lea 16,38 GB por token a 273 GB/s da unos 17 tok/s, unos 10 s solo de decode. Prefill, restricciones JSON, carga y supervisión se añaden. |
| Geometría OSM, 1–5 s | Aproximado en CPU. El caso con claim admitido quedó en 5,11–5,13 s. |
| VLM, 30–90 s | El lote CUDA histórico acredita potencial de throughput. El perfil operativo CPU con gate, OCR/claims y varias vistas excede el objetivo. Falta una carga CUDA admisible y un lote comparable con esas etapas. |
| Flujo completo <10 min y 3–6 min. Media 2–4 min | Pendientes de medición. El escenario favorable de la PGX con etapas operativas y presupuesto por tramos proyecta 47,21 min para el brazo completo y 24,88 min de media, todavía sin preguntas ni espera humana. B-11 impide medir esos objetivos. |

La prioridad por impacto de pared es el VLM multivista, F5.3 y Qwen
textual. Qwen textual es la primera calificación CUDA por su entrada
sin visión. B-11 es el bloqueo funcional y exige prueba específica
de prefill con nueve fotos como mínimo, aun si Qwen completa carga
e inferencia. Los casos de H26 y H27 tienen paneles distintos. Se
mantienen DQ-Pilot original BF16/SDPA, pregunta histórica,
`B_adaptive`, `K_dialogue=10` y la abstención automática excluida.
[Presupuesto factorial actualizado](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos).

## 2026-11-29 — Calificación supervisada de la carga acotada de Qwen3-8B

### Fase 4 · Configuración y ejecución

El plan `a249cc1be6ac774bc6bb7489417936550b39b0eeea349c36bd4241acab731d45`
ligó la operación `ID_LOCAL` a
Qwen/Qwen3-8B revisión `b968826d9c46dd6066d109eabc6255188de91218`,
una carga BF16 y cero forwards, generaciones y reintentos. Reutilizó
StageLease, el supervisor y MemoryGuard DQ56, el aislamiento local,
el ciclo de armado y un cgroup con `memory.max` de 32 GiB. La
operación se autorizó mediante el permiso delegado para este plan.
El preflight vivo pasó con PSI avg10 de 0,00 %, 97.380.765.696 B
disponibles como mínimo y cinco shards abiertos con read lease.
Se cotejaron 399 entradas de cabecera contra el índice dentro
del sandbox y, en una comprobación separada sin inicializar CUDA,
las 399 formas contra la arquitectura construida en meta.

El worker aplica el lector `preadv` con `RWF_DONTCACHE` también
al payload. La variante nueva construye parámetros en meta,
asigna el destino BF16 directamente y reutiliza un único búfer
pinned de 1 MiB. Mantiene los descriptores en solo lectura
con leases, verifica el manifiesto del checkpoint completo antes
de inicializar CUDA, coteja el orden y la cobertura del índice
y prevé lecturas de control en los extremos de los tensores.
El plan conserva SDPA, un mapa CUDA explícito y RoPE FP32.
Se evita el buffer anticipado del allocator de Transformers.
El recibo final de integridad en destino exige completar
las cinco transferencias y la comprobación de liberación.
Plan sellado (evidencia local) ·
Fuentes exactas del lanzamiento (evidencia local) ·
[Lanzador](../fases/05_experimentos/Qwen/scripts/run_qwen3_gb10_qualification.py).

### Fase 5 · Resultado censurado y liberación

| Comprobación | Resultado |
|---|---|
| Verificación del checkpoint original | SHA-256 de manifiesto conforme. La pasada de lectura registró 7,957 s |
| Compatibilidad | `cuda_ready` en GB10 SM 12.1 con BF16 nativo y PyTorch 2.11.0+cu130. No se ejercitó el forward SDPA |
| Último hito | `shard_start` del primero de cinco shards, sin marca `shard_done`. Los bytes transferidos antes de la parada quedan indeterminados |
| Parada | 13,496 s desde la primera muestra DQ56. `STOPPED_MEMORY / host_psi_high`. PSI global some/full avg10 de 0,36 % frente al umbral de 0,10 % |
| Presión y memoria | +15.236 páginas de reclaim directo global en el intervalo final, sin variaciones de swap ni OOM en ese intervalo. Cgroup máximo muestreado de 630.804.480 B. Última marca del worker con RSS 972.720 KiB y PSS 958.789 KiB. Sin pico completo de CUDA ni de materialización |
| Postflight | Proceso propio terminado con SIGTERM. El primer postflight retuvo StageLease con PSI avg10 de 1,20 %. La reconciliación posterior acreditó 0,00 %, cgroup retirado, CUDA sin procesos y lease liberado. Se conservó el terminal original |

Se observaron 27.251 µs de presión local acumulada al STOP,
con `memory.events` y reclaim directo local sin aumentos. El
pulso global no permite atribuir la presión a una copia o a otro
proceso. El efecto de la técnica sobre el pico real, la
residencia de páginas del checkpoint completo y la equivalencia
de salida quedan pendientes. No se inició la inferencia pareada.
Se añadió después una comprobación de correspondencia entre el
hash de autorización y el claim del lease en el código de
trabajo. El intento sigue ligado a sus fuentes archivadas.
Monitor DQ56 (evidencia local) ·
Traza del worker (evidencia local) ·
Terminal (evidencia local) ·
Recibo de liberación (evidencia local).

### Fase 4 · Dependencias de F5.3, VLM y B-11

La admisión de E0/E1–E3 y F5.3 restringido sigue en el perfil
CPU. En CUDA falta acreditar la carga antes del par con el
mismo prompt, vocabulario, límites de generación, JSON Schema
y validación literal. El coste de mantener el runtime depende
de poder acreditar liberación entre etapas. La política OSM
operativa conserva admisión conservadora y deduplicación.

El principio de lectura posicional es aplicable al formato
safetensors multimodal. El cargador ejecutado está sellado
para 399 parámetros de Qwen3 textual y dos buffers RoPE.
Qwen3-VL-8B usa otra arquitectura y un índice comprobado de
750 tensores. Requiere verificar su cobertura de claves,
incluidas visión y fusión, y dejar margen para procesamiento,
encoder y prefill visual bajo las mismas guardas. La prueba
de Qwen confirma BF16 nativo y verifica el manifiesto, con
la materialización aún censurada. El resultado carece de
evidencia de margen para justificar una nueva prueba visual.
Queda disponible el par archivado de una foto y los mismos
claims, incluido OCR condicionado, cuando llegue una
intervención con margen demostrado. La comparación conserva
`original_beta_0.1`, Top-50, filtro geométrico y reutilización.

El único resultado nuevo se limita a la carga textual. No
acredita margen para el encoder y prefill de DQ-Pilot, ni
equivalencia con el panel H26 de nueve vistas. B-11 permanece
abierto. Q1, Q2, Q3 y el recorrido continuo dependen de una
intervención nueva y admisible bajo DQ56. La ficha de CUDA
dedicada sigue como alternativa pendiente. La prueba de
Qwen no altera el presupuesto factorial, dado que no produjo
una latencia de carga completa ni inferencia comparable.

### Fase 5 · Cotejo acotado de referencias

El cotejo autorizado verificó siete observaciones de desarrollo
y la proyección nominal de sus cámaras al catálogo activo.
Los siete JPEG corresponden a las descripciones congeladas.
Cada punto cae en una celda de Centro. Las siete precisiones
son desconocidas y los rankings por observación pertenecen a
D004. Recall y GeoRecall tienen cero casos elegibles en el
catálogo ampliado. Se conservan los análisis descriptivos
OSM, VLM y de agrupamiento. Cero consultas a Data&AI para
el cotejo. [Identidades, asignaciones y elegibilidad](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración).

## 2026-11-29 — Validación acotada del observador simulado

**Fase oficial 5, desarrollo.** Los tests del adaptador cubren Q1–Q3 en la
sesión ordinaria con dobles de Qwen, CT2L y DQ-Pilot. Se interrumpió la prueba
después de guardar Q1 y antes de entregarla a la API. La reanudación entregó el
literal persistido y completó E1–E3. Una segunda variante idéntica en preguntas
y contexto sirvió tres respuestas desde la caché. Cambiar una aclaración o la
respuesta de un turno previo invalidó la reutilización. Se probaron el socket
Unix, el rechazo de campos extra, de una referencia fuera de partición, de
enunciados con coordenadas y de respuestas sin soporte. Se comprobó también
que el terminal inválido y el intento reservado sin resultado quedan sin
relanzamiento automático.

**Sonda Codex no interactiva.** Una invocación con CLI 0.172.0,
`gpt-6.2-sol`, login ChatGPT, una imagen sintética de 160 × 160 y dos
preguntas eligió el enunciado sobre la puerta verde y declaró la segunda
pregunta sin confirmar. Codex informó 13.072 tokens de entrada, cero en caché
y 22 de salida. Una segunda escena sintética (banco azul y orientación
desconocida) pasó por el socket Unix y guardó un único intento. La respuesta
literal y la indicación de incertidumbre se recuperaron después desde la
caché con la misma huella. La llamada tardó 3,60 s y registró 13.112 tokens
de entrada y 22 de salida. Huella del recibo sintético
`56256d88a071ba3809653bb9f3208c56d115b0d1f26ce125f2eed138e8f2d74f`.
La campaña definitiva queda pendiente. Cero llamadas a la API Data&AI. [Configuración, coste y limitaciones](FACTORIAL_SIMULATED_OBSERVER.md).

**Fase oficial 4, recursos.** Una lectura de la PGX compartida mostró
93.045 MiB disponibles, 16.383 MiB de swap ocupados, cero procesos de
cómputo GPU y promedios de PSI global en cero. No se cargaron modelos.
La lectura puntual no califica la materialización ni el prefill. B-11
sigue abierto y el runtime ampliado conserva la parada
`DIALOGUE_RESOURCES_UNQUALIFIED`.

## 2026-11-29 — Carga ATS y calificación supervisada en GB10

La GB10 respondió `INTEGRATED=1`, `UNIFIED_ADDRESSING=1`,
`PAGEABLE_MEMORY_ACCESS=1` y `PAGEABLE_MEMORY_ACCESS_USES_HOST_PAGE_TABLES=1`.
La intervención mapea los shards BF16 de solo lectura y expone sus direcciones
a PyTorch CUDA mediante DLPack. Conserva los pesos, la precisión y SDPA.
Las pruebas se ejecutaron secuencialmente, con operación y StageLease
propios, cgroup, preflight vivo, DQ56 y postflight. Cada plan admitió
un lanzamiento y cero reintentos. [Portabilidad DGX Spark](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/latest/porting/cuda.html) ·
[Memoria paginable en CUDA](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/understanding-memory.html).

| Operación | Trabajo observado | Resultado |
|---|---|---|
| Fixture ATS | Tensor BF16 de 1.179.648 B, diferencial del allocator CUDA cero. Coincidieron proyección lineal y SDPA con una copia CUDA convencional | La aserción final exigía allocator cero dentro del proceso y no se emitió el recibo principal. El terminal quedó `FAILED`. DQ56 sí verificó cgroup retirado y liberación. |
| Qwen3-8B | SHA de los pesos verificado en 9,03 s. 399 tensores originales, 16.381.470.720 B, cero bytes CUDA de pesos. Tras verificación, mapeo y buffers en 0,308 s. Prefill sincronizado de 22 tokens en 3,576 s | `SUCCEEDED`. Pico del allocator CUDA 10.875.904 B y máximo muestreado del cgroup 1.551.462.400 B. Quedaban 8.519.680 B del allocator dentro del proceso después de desmontar. La liberación externa fue conforme. Es una calificación, con un forward y cero generaciones. |
| Qwen3-8B E0 emparejado | Mismo prompt `en_cartographic` de 472 tokens y parámetros de generación que la referencia CPU. 399 pesos, mapeo 0,269 s, TTFT 5,09 s y generación 10,16 s para los mismos 48 tokens | `SUCCEEDED`. Salida nativa idéntica byte a byte y cierre conforme. La CPU archivada midió TTFT 45,90 s y generación 63,15 s. El par acredita E0, con F5.3 y los turnos siguientes pendientes. |
| DQ-Pilot Q1 | 729 tensores BF16 originales, 9,724 s entre la verificación de pesos y el mapeo con buffers, 9 fotografías, prompt histórico, B_adaptive, Top-10, 3.236 tokens de entrada. Hooks de fin de encoder y prefill a 1,655 s y 3,435 s de sus respectivos inicios | `STOPPED_MEMORY` antes del primer token observado. El pulso global de PSI añadió 4.681/4.669 µs `some/full`. PSI y reclaim directos locales sin incremento en esa muestra. El cgroup alcanzó 1.964.474.368 B muestreados. El postflight inicial conservó el lease. Una reconciliación acreditó cgroup retirado, GPU libre y StageLease liberado. |
| Qwen3-VL-8B, gate emparejado | Misma foto, prompt, regla de esquema y límite de 48 tokens del gate archivado. 750 pesos originales mapeados con incremento cero de allocator, 1.070 tokens de entrada. Carga 0,630 s tras verificar pesos. Hooks encoder 0,796 s y prefill textual 2,074 s. TTFT 5,35 s y generación completa 6,75 s con 13 tokens | `SUCCEEDED`, `ACCEPT/USABLE_SCENE` igual que en la referencia CPU. 1,93 tokens/s incluido TTFT y 8,59 tokens/s de decode estimados como 13 menos el primer token, divididos por el tramo posterior al TTFT. Pico del allocator CUDA 346.327.040 B y máximo muestreado del cgroup 2.168.508.416 B. Postflight conforme. |

Los hooks registran el comienzo y retorno de los módulos. Las cifras del
encoder y del prefill obtenidas con hooks pueden incluir ejecución CUDA
asíncrona. El prefill textual aislado de Qwen3-8B y el final de generación
del gate se sincronizaron explícitamente. El máximo del allocator excluye
páginas de archivo y memoria ajena gestionada fuera de PyTorch.

El gate individual CPU archivado empleó 186,96 s de generación frente
a 6,75 s del par CUDA ATS de la misma foto. El resultado acredita la
decisión y el tiempo de esa tarea. El par E0 acredita que la reformulación inicial conserva los 48 tokens y
el texto nativo. Los claims, OCR, lotes multivista, F5.3 y un flujo completo
siguen pendientes de pares conformes. Esta medida no altera el presupuesto
base de 400 filas.

La parada Q1 conserva el expediente H26 en E0. Al faltar una pregunta
pública válida, la sesión no tuvo respuesta Codex ni E1–E3. Los pesos
mapeados y el avance hasta prefill cambian el diagnóstico de la GB10.
Un segundo intento con el mismo método no aportaría una intervención
nueva. La comparación de presupuestos por variante mantiene la
incertidumbre debida a adquisición, cobertura y memoria compartida.
Fixture ATS (evidencia local) ·
Qwen3-8B (evidencia local) ·
Par Qwen E0 (evidencia local) ·
Q1: fases (evidencia local) ·
Q1: liberación (evidencia local) ·
Gate CUDA (evidencia local) ·
[Gate CPU archivado](#comparación-temporal-con-los-dos-workers-archivados).

## 2026-11-29 — Ventana de ejecución nocturna y admisión de la cohorte

Se comprobó con fixtures nuevas el corte tras una etapa persistida y su
reanudación sin relanzarla. Otro caso conservó el fallo técnico y el
recibo de liberación al vencer el corte con una etapa propia activa. La
comprobación entre filas cerró con cero filas iniciadas. Pasó también la
regresión de la API ordinaria para DialogueVPR OFF. Los 26 tests y las
sondas Codex previas conservan sus recibos.

El procedimiento de cohorte fija marco, semilla, separación, longitudes,
custodia, reservas y asignación del GT. Hay 50 plazas y quedan pendientes
50 expedientes reales. La cuenta interactiva de la PGX es la única
cuenta de usuario identificada en esta comprobación. El par de cuentas
definitivas del observador y el ejecutor sigue sin provisionar. Su prueba
de acceso y la cuota disponible quedan pendientes. Cero nuevos consumos
de Data&AI o Codex en esta intervención.
[Ventanas y cuentas](FACTORIAL_SIMULATED_OBSERVER.md) ·
[Selección y presupuesto](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva).


### Marco OSM y plazas de adquisición

El marco sellado con semilla `20261129` usa los XML activos y las bboxes
de las dos regiones. El filtro de vías y cruces peatonales y el orden por
hash producen 6.604 nodos en Centro y 3.376 en Retiro. La criba preliminar
de 100 m en EPSG:25830 deja 166 y 93 puntos, respectivamente. El resultado
contiene las 50 plazas sin asignación definitiva. La revisión de campo, la
independencia respecto a desarrollo, los permisos de imagen y la
verificación del punto real del observador siguen pendientes. Los nodos
son puntos de visita para adquirir evidencia y quedan fuera del recuperador.
[Preparador](../fases/05_experimentos/Evaluacion_factorial/prepare_factorial_sampling_frame.py) ·
Marco privado (evidencia local).

## 2026-11-29 — Pares F53 y visuales en GB10

Las ventanas supervisadas van desde la primera muestra del preflight vivo
hasta la última del postflight. La pared del puerto ordinario incluye
también autorización y preflight de preparación. Los modelos conservaron
checkpoints originales y BF16/SDPA. Cada operación CUDA tuvo un StageLease
y un cgroup propios, DQ56, preflight vivo, postflight y un lanzamiento autorizado.

| Comparación | CPU | CUDA | Alcance |
|---|---:|---:|---|
| Qwen3-8B E0, generación archivada | 63,15 s | 10,16 s | 6,22× y 83,9 % menos. Misma salida byte a byte. Ventana viva CUDA de 42,40 s. |
| Qwen3-VL-8B, generación del gate archivado | 186,96 s | 6,75 s | 27,70× y 96,4 % menos. Misma decisión y motivo. Ventana viva CUDA de 39,22 s. |
| F5.3 restringida, generación | 204,02 s | 22,92 s | Mismo prompt, esquema, 1.371 tokens de entrada, 161 de salida y EOS. Diagnóstico CUDA de una operación detenida. |
| F5.3 restringida, ventana supervisada | 230,28 s | 56,15 s | CPU conforme. CUDA STOPPED_MEMORY por indisponibilidad de telemetría al salir. |
| VLM conjunto, una foto y dos claims, ventana supervisada | 644,95 s | 46,49 s | 13,87× frente al conjunto. Frente a 696,79 s de los dos workers CPU, 14,99×. |
| VLM residente, cuatro vistas admisibles, ventana supervisada | — | 78,79 s | Cuatro gates y ocho claims, una verificación y una carga de pesos. Cinco tramos de reserva examinados mediante el filtro previo. |

**Qwen E1–E3 en el puerto ordinario.** Se usaron tres entradas CPU
archivadas de Flexible v2, v3 y v4. Las operaciones aisladas verificaron
la misma entrada sellada, autorización, fases persistidas, resultado
y liberación. E1 tardó 12,06 s de generación y 52,88 s de pared. E2 tardó
13,70 s y 54,01 s. E3 tardó 10,44 s y 50,78 s. E1 y E3 coincidieron
byte a byte. En E2 la fórmula inglesa cambió de «originate from» a «exit
from». Las dos salidas solicitaron reemplazar las mismas unidades y
quedaron sujetas a revisión. E3 se admitió por la política general.
Las entradas se reprodujeron de forma independiente. El diálogo
completo depende de B‑11. Operaciones y recibos (evidencia local).

**F5.3.** La salida CUDA pasó JSON Schema y el análisis del formato
compacto. Cambió el objeto de una relación de proximidad que quedó
sujeta a revisión. La reproducción offline aplicó la admisión ordinaria
a ambos resultados y obtuvo las mismas decisiones y el mismo claim
elegible. DQ56 registró *memory_telemetry_unavailable* (*FileNotFoundError*)
tras el fin de la generación y la liberación de referencias. Se
acreditaron cgroup retirado y StageLease liberado. El terminal sigue
detenido y la extracción operativa sigue en CPU. Prueba CUDA (evidencia local) ·
Admisión offline (evidencia local).

**Worker conjunto.** El primer lanzamiento terminó antes de cargar pesos
por una incompatibilidad en las variables de paralelismo. El lanzamiento
corregido se hizo con autorización expresa y conservó la foto, el gate,
el claim de presencia y la comprobación OCR «Salida». Coincidieron
ACCEPT/USABLE_SCENE, *supported* y *unverifiable*. Los dos JSON de
veredicto coincidieron byte a byte. El gate tomó 6,86 s y los claims
1,60 s y 1,80 s. Los pesos se verificaron en 8,09 s y el mapeo tomó
0,31 s. Se computaron el preprocesamiento y el encoder una vez y se
reutilizaron dos veces. El máximo muestreado del cgroup fue 2,16 GB,
el pico del allocator CUDA 366 MB y el RSS máximo 18,96 GB. Postflight
conforme. Se reprodujeron admisión, puntuaciones y orden en la
fixture Top-50 *original_beta_0.1*. El OCR de este par es un
veredicto condicionado al literal archivado. Fallo inicial (evidencia local) ·
Par corregido (evidencia local) ·
Ranking (evidencia local).

**Multivista.** Se examinaron las cinco vistas archivadas por tramos de
la misma reserva de desarrollo. La vista del rango 30 quedó fuera por
124,65 m al centro de la celda bajo el filtro ordinario de 100 m.
Las cuatro restantes cubrieron Centro y Retiro. Una sola carga atendió
rangos 1, 19, 35 y 41. En cada foto se hizo una codificación y un
preprocesamiento con dos reutilizaciones de cada uno. Coincidieron
los cuatro gates, los ocho veredictos nativos y las puntuaciones y
el orden de los 50 candidatos, incluido el Top-10. Los claims de esta
reserva son de presencia. El OCR se comprobó en el par anterior. El
máximo muestreado del cgroup fue 2,22 GB, el pico CUDA asignado 366 MB
y reservado 453 MB. La verificación tomó 7,98 s y el mapeo 0,39 s.
Las vistas calientes consumieron entre 11,04 s y 11,24 s por vista
en el proceso. Postflight conforme, con cgroup retirado y StageLease
liberado. La adquisición reutilizó evidencia local. Recibo multivista (evidencia local) ·
Ranking ordinario reproducido (evidencia local).

**B‑11.** La última Q1 ATS cargó 729 tensores y nueve fotos. Después
del retorno de encoder y prefill y antes del primer token observado,
DQ56 registró 4.681 µs de PSI global *some* y 4.669 µs de *full*.
En esa muestra, los incrementos de PSI local, reclaim directo y
eventos de memoria del cgroup fueron cero. Había 93,90 GB disponibles
en el host y 17,18 GB de swap ocupado. El muestreo acredita presión
global y carece de atribución a una intervención en el worker.
La reconciliación retiró el cgroup y liberó StageLease. Se mantiene
B‑11 bloqueado en GB10 y la siguiente prueba usa un equipo autorizado
con GPU CUDA dedicada de 48 GiB, 32 GiB libres y 96 GiB de RAM
recomendados. Telemetría de la última Q1 (evidencia local) ·
Reconciliación (evidencia local).

**Cohorte y observador.** Las 50 plazas conservan sus estratos, semilla
y configuración. Se cotejaron 7.206 registros del inventario de cámaras
y el recibo de las 18 fotos de desarrollo decodificadas. El inventario
aporta orientación de cámara y carece de precisión acreditada de la
posición del observador. Quedan 0/50 expedientes admitidos. El host
mostró una cuenta interactiva y el archivo privado definitivo sigue
sin verificar. El observador valida ahora un recibo privado de cuota
y créditos en el preflight y antes de cada llamada nueva. La calificación
definitiva requiere la pareja de cuentas y el saldo de Codex. Cero
llamadas nuevas a Data&AI y Codex. Estado de recepción (evidencia local) ·
[Proyección por variante](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#proyección-factorial-con-los-pares-cuda-de-desarrollo).

## 2026-11-29 — Consulta ordinaria con los perfiles CUDA

La consulta empleó la descripción humana revisada de H33, del conjunto de
desarrollo. Permite ejercitar los módulos OSM y VLM con referencias
observables como plaza, edificios y reloj. Se envió una sola vez desde
Chromium a 8080 con DialogueVPR desactivado, CT2L CUDA FP32, F5.3 restringido
en CPU, OSM CPU, Qwen3-8B CUDA y VLM CUDA conjunto. El ensayo usó un máximo
provisional de cuatro vistas. La solicitud devolvió HTTP 202.
SSE devolvió las transiciones de entrada en Qwen y de parada, con IDs
duraderos 2 y 3. El navegador recuperó el estado detenido tras restaurar
CPU, con cero envíos nuevos. El aviso de supervisión de memoria se
ajustó en el código fuente y se compiló como artefacto local. Su
activación en el frontend servido queda pendiente de autorización.
Resumen de la consulta (evidencia local).

| Reloj observado | Tiempo |
|---|---:|
| POST en Chromium hasta detectar el terminal persistido | 58,50 s |
| Verificación del checkpoint Qwen | 9,05 s |
| Carga de Qwen, según el recibo del worker | 0,29 s |
| Generación Qwen CUDA, 134 tokens y EOS | 18,74 s |
| Cierre de referencias del worker tras generar | 0,54 s |

El reloj de 58,50 s incluye preparación, supervisión, persistencia y
liberación observadas conjuntamente. El postflight acredita cgroup retirado,
proceso terminado con código 0 y StageLease liberado. CT2L, F5.3, OSM,
adquisición fotográfica, VLM y presentación del ranking final quedaron
sin alcanzar. El terminal permanece `STOPPED_MEMORY`. Se conservaron
los ficheros de ejecución subyacentes y se hicieron cero reintentos.

### Diagnóstico del cierre de F5.3 CUDA

El par archivado conserva generación CPU de **204,02 s**, CUDA de
**22,92 s** y **8,90×**. El JSON fue válido. Cambió un referente y la
revisión conservó la evidencia admitida. La ventana CUDA supervisada
duró **56,15 s** y cerró en `STOPPED_MEMORY` con liberación acreditada.
La última muestra completa tuvo cgroup y guardas estables. Poco después
se registró la liberación de referencias del worker. La muestra siguiente
falló con `FileNotFoundError`. El postflight observó código 0, cgroup
retirado y ausencia de OOM o procesos CUDA. El log del fallo registró
el tipo de excepción y carece del nombre del archivo. La secuencia
respalda la carrera entre la salida de systemd y la lectura del cgroup
como explicación más probable. La consulta ordinaria de Qwen textual
presentó el mismo patrón. El resultado de reconciliación de ambos
expedientes acredita la liberación.
Telemetría archivada de F5.3 (evidencia local).

La corrección vuelve a consultar la misma unidad solo cuando falta un
archivo del cgroup propio y el grupo ya no existe. Exige cierre limpio
y una nueva muestra global conforme junto con el historial previo de
MemoryGuard. La pérdida de una sonda del host, el grupo todavía vivo o
un terminal no conforme conservan la parada. Se validó offline. Una
calificación futura de F5.3 CUDA requiere autorización delegada válida
y las mismas entradas archivadas. El perfil ordinario sigue en CPU
restringido. [Monitor de cierre](../scripts/dq56_host_close.py).

### Contrato de admisión del VLM CUDA

El supervisor aceptó offline los recibos existentes de una vista aislada
y cuatro vistas de un lote. Comprobó gate, identidad de foto y claims,
veredictos, BF16/SDPA y reutilización del encoder y del preprocesador.
Las mediciones originales se mantienen en **644,95 s** para CPU conjunto,
**696,79 s** para CPU separado, **46,49 s** para CUDA conjunto y **78,79 s**
para las cuatro vistas CUDA. La mejora frente al conjunto CPU fue **13,87×**
y la reducción fue **92,8 %**. Los ensayos archivados conservaron gate,
presencia, OCR, admisión, puntuaciones, Top-50 y Top-10, con postflight
conforme. La consulta ordinaria quedó detenida antes de ejecutar el
perfil visual.

## 2026-11-30 — Corrección de cierre DQ56 y calificación CUDA ordinaria

El frontend de 8080 sirve la compilación corregida, con el módulo de sesión
de carga diferida y los demás activos verificados por SHA-256. Se guardó
una copia del frontend anterior. Chromium recuperó el `STOPPED_MEMORY`
histórico y mostró «La supervisión de memoria detuvo el procesamiento.»
en la primera carga y después de recargar. La consulta del terminal
persistido coincidió antes y después. SSE reanudó desde el ID 2 y devolvió
el ID 3. Se comprobó también en una sesión completada archivada que
el título y las diez filas del ranking se conservan tras recargar y que
el orden coincide con la API. Ambos chequeos hicieron cero POST.
Despliegue (evidencia local) ·
Aviso y SSE (evidencia local) ·
Ranking archivado (evidencia local).

### F5.3 CUDA con el paquete archivado

La prueba delegada de una sola ejecución fijó el checkpoint original
Qwen3-8B, CUDA ATS, BF16, SDPA, el decodificador restringido, el esquema y
el vocabulario del par archivado. El plan selló el código del monitor de
cierre, la entrada y los recibos de referencia. Completó la verificación
del checkpoint en 9,184 s, el mapeo de pesos y el prefill hasta el primer
token en 4,909 s. Después de 15,607 s desde ese token, la guarda detuvo
la generación por `host_psi_stall_repeated`. Las dos últimas muestras
registraron 239 y 592 µs de PSI global, con incrementos locales de PSI,
reclaim directo y eventos de cgroup iguales a cero. Las 36 muestras
conservaron la telemetría. Desde la primera muestra del monitor hasta
la última del postflight pasaron 44,477 s, con la generación interrumpida.

El postflight vinculó la misma unidad y el mismo cgroup al terminal
`STOPPED_MEMORY`. Registró código 15 al terminar el proceso propio,
cero OOM y cero procesos CUDA, cgroup retirado y StageLease liberado.
Se verificaron las huellas del monitor, del terminal y del recibo de
liberación. La generación quedó sin EOS ni JSON final. Referentes,
admisión, puntuaciones OSM y ranking de este intento quedan sin
medición. Se mantienen como referencias archivadas 204,02 s de
generación CPU, 22,92 s de generación CUDA y 56,15 s de ventana
supervisada del ensayo CUDA anterior. La admisión offline del par
anterior conserva el referente que cambió sujeto a revisión y el
mismo claim elegible. Los dos terminales históricos conservan
`STOPPED_MEMORY`. F5.3 ordinario conserva CPU restringido.
Intento y postflight (evidencia local) ·
Admisión histórica (evidencia local).

Las pruebas offline con MemoryGuard verificaron salida limpia, retirada
durante el muestreo de la unidad propia, pérdida de una sonda del host,
archivo local ausente con el grupo presente, proceso vivo, OOM, presión
con telemetría disponible y presión durante la retirada. Un fallo del
worker con telemetría disponible da `FAILED`. Ante una desaparición
simultánea del cgroup y una salida no acreditada como limpia, el monitor
mantiene la parada por falta de telemetría y el postflight conserva el
estado del proceso. La prueba en vivo acreditó la rama de presión y la
liberación posterior. La recuperación de una salida limpia durante la
retirada sigue acreditada offline. [Pruebas](../fases/04_integracion_ia/Infraestructura/tests/test_dq56_host_close.py).

### Consulta H33 en 8080

Se envió una vez el mismo literal humano de desarrollo y la misma
activación de módulos que en el intento anterior. Se seleccionaron
Qwen3-8B CUDA ATS, CrossText2Loc CUDA FP32, F5.3 CPU restringido,
verificador OSM CPU y Qwen3-VL-8B CUDA conjunto. El perfil aplicó
DialogueVPR desactivado, máximo provisional de cuatro vistas, Top-50
de reserva, Top-10 de salida y el catálogo de 1.671 candidatos.
Se exigió terminal de worker satisfactorio para el refinamiento.

| Hito | Resultado observado |
|---|---|
| POST desde Chromium a detección del terminal | 8,385 s, HTTP 202 y `PREFLIGHT_FAILED` en Qwen |
| Verificación de activos, carga y generación de Qwen | El preflight rechazó el entorno antes del lanzamiento ML |
| Recuperación, adquisición fotográfica, F5.3, OSM y gate | Etapas sin alcanzar |
| OCR, claims y reranking | Etapas sin alcanzar |
| Persistencia y SSE | Terminal recuperado tras restaurar CPU, replay SSE con IDs 1, 2 y 3 |
| Supervisión y liberación del worker | Sin claim de StageLease, unidad propia, autorización de lanzamiento ni recursos del worker que reconciliar |
| Ranking, celdas y tiempo percibido hasta resultados | Sin ranking para H33 en este intento |

Los artefactos conservan el plan sellado y «Preflight no conforme». Ese
recibo carece del criterio concreto. Quedó preparado localmente el registro
de criterios y muestras de rechazo para la futura admisión interactiva,
con la decisión y los umbrales existentes. La modificación es posterior
al ensayo. Chromium recuperó el aviso «El entorno no superó las
comprobaciones previas.» en solo lectura. Se restauraron los perfiles
previos de 8080 y se cotejaron las sesiones persistidas. Cero reintentos.
Resumen y huellas (evidencia local) ·
Terminal SSE (evidencia local).

#### Validación offline del diagnóstico de preflight

La admisión interactiva registra el criterio, el valor observado, el
umbral, el motivo y su marca UTC. El recibo privado guarda las muestras
disponibles, memoria y PSI al rechazo, StageLease y estado observado del
cgroup. Se verificaron con dobles la presión y falta de memoria, una
sonda interrumpida, StageLease ocupado y el rechazo en la sonda viva
del puerto. El veredicto del supervisor se conserva. Cero workers ML y
cero consultas a H33 durante la validación.
[Pruebas](../fases/04_integracion_ia/DialogueVPR/tests/test_interactive_preflight_diagnostics.py).

### 2026-11-30 — H33 integral autorizado en 8080

El usuario aceptó la validación funcional de este recorrido con
DialogueVPR deshabilitado. Transcurrieron aproximadamente **9 min 48 s**
desde el POST hasta la disponibilidad del ranking en la API y la
comprobación del orden de las diez filas en Chromium.

Se desplegó el diagnóstico y la sonda aislada de entrada dio
`PASS_NO_INFERENCE`. Chromium envió un solo POST. La ruta completó
Qwen3-8B CUDA BF16/SDPA, CT2L CUDA FP32, F5.3 CPU restringido,
verificador OSM CPU y Qwen3-VL-8B CUDA conjunto BF16/SDPA. Activó
OSM y VLM con DialogueVPR deshabilitado. Se usaron el catálogo de
1.671 candidatos, una reserva de 50 y diez resultados de salida.
El VLM procesó cuatro vistas, con 16 veredictos físicos, y la
adquisición registró diez descargas de miniaturas. Las cuatro
etapas concluyeron con postflight conforme y liberación acreditada.
El terminal fue `completed/DIALOGUE_DISABLED`, con cero reintentos.

| Medida | Resultado |
|---|---:|
| POST a terminal persistido en servidor | 587,717 s |
| POST a detección del terminal desde el cliente de prueba | 587,908 s |
| POST a comprobación de la lista ordenada en Chromium | ≤588,48 s |
| Qwen E0 y admisión textual | 60,900 s |
| Recuperación CT2L E0 | 35,183 s |
| F5.3 restringido y OSM | 375,844 s |
| Adquisición y reranking VLM conjunto | 115,783 s |

El script inicial comprobó el título, las diez filas, el canvas y el
orden de la API. El límite superior procede de la salida del
contenedor de Chromium después de ese cotejo. La aserción posterior
leyó un atributo antiguo del mapa y quedó indeterminado el tiempo de
presentación inicial de las diez celdas. La reapertura de solo lectura
confirmó el orden, las diez celdas de MapLibre y el replay SSE de los
eventos 5 y 6, con cero POST adicionales. El script de medición se
corrigió localmente para usar `data-map-cell-count` y esperar a que
los datos del mapa y las filas estén disponibles. La comprobación
offline usó el ranking archivado y estados simulados del DOM.
El recibo de H33 conserva sus tiempos originales. Se restauró el perfil ordinario CPU
de 8080 con el diagnóstico desplegado y el resultado persistido.
Tiempos y postflight (evidencia local) ·
Reapertura de Chromium (evidencia local) ·
Script corregido (evidencia local) ·
Restauración de 8080 (evidencia local).

### 2026-11-30 — Q1 GB10 con codificación visual secuencial

La sonda CPU usó PyTorch 2.11.0+cu130 y Transformers 5.9.0,
pesos sintéticos BF16/SDPA, las nueve cuadrículas y los 3.236 tokens
del tamaño de entrada de H26. Coincidieron los nueve embeddings
por posición, los embeddings fusionados, mRoPE, logits, KV y los
cuatro tokens generados. El máximo de filas que vio una llamada al
encoder bajó de 10.320 a 1.200. Se conservaron el orden y la
generación conjunta. Sonda reproducible (evidencia local) ·
Comparación (evidencia local).

En GB10, dos operaciones de desarrollo separadas conservaron el
checkpoint original, 729 tensores, BF16/SDPA, Top-10 y las nueve
fotos del panel H26. Ambas conservaron DQ56, cgroup, StageLease,
preflight, postflight y cero reintentos automáticos. En la primera,
el worker alcanzó el primer token y falló al registrar el cierre por
una incompatibilidad del objeto de parada con el recibo. Conservó
el terminal fallido y liberó los recursos. Se corrigió el registro,
con 22 pruebas del contrato conformes, antes de sellar la segunda.

El plan corregido acreditó una pregunta BF16/SDPA con
`question_block_closed`, TTFT **5,99 s**, **48,89 s** de generación
y **438 tokens**. La reserva del allocator pasó de 186.646.528 a
121.634.816 B al soltar bloques libres entre encoder y prefill. La
reducción observada corresponde a la reserva del proceso. Queda por
caracterizar el pico global y la variación entre turnos. Se verificaron
la huella de la pregunta, la retirada del cgroup y la liberación.
La calificación se limita a la Q1 de desarrollo. La ruta ampliada
ordinaria conserva su guarda de preguntas a la espera de la integración.
Primer intento (evidencia local) ·
Recibo conforme (evidencia local) ·
Traza (evidencia local).

### 2026-11-30 — DQ-Pilot secuencial en la ruta ordinaria

El perfil `gb10_ats_sequential` prepara la solicitud visual desde el ranking
exhaustivo de Centro y Retiro y conserva el orden del Top-10. Antes del
lanzamiento, el worker y el supervisor comprueban la huella del plan, el
checkpoint, el procesador, la solicitud y el panel con sus imágenes. Una
prueba offline preparó Q1–Q3 con material de fixture, ranking de 1.671 filas
e historial simulado. `--validate-only` confirmó los tres paquetes, la
relectura del plan persistido y cero cargas o generaciones. El procesador
midió 3.225, 3.245 y 3.265 tokens en esos paquetes. La equivalencia sintética
histórica de embeddings, posiciones, logits y KV queda documentada.
Recibo de contratos (evidencia local) ·
[Ensayo de Q1 precedente](#2026-11-30--q1-gb10-con-codificación-visual-secuencial).

En una sola consulta funcional, nueva paráfrasis de la escena histórica H26,
se abrió el flujo ordinario con las opciones DialogueVPR, OSM y VLM. Se preparó
una respuesta simulada por pregunta, a partir de enunciados predeclarados de
la escena y sin acceso del respondedor a rankings o fotos candidatas. No se
usaron expedientes privados ni llamadas de Codex o de Data&AI. Los trabajadores
autorizados consumieron un solo lanzamiento cada uno con cero reintentos.

| Etapa | Tiempo observado | Resultado |
|---|---:|---|
| Qwen3-8B CUDA E0 | 55,52 s de etapa | 97 tokens. TTFT 3,90 s. Generación 14,14 s. Verificación de checkpoint 9,14 s y mapeo de pesos 0,29 s. |
| CrossText2Loc CUDA FP32 E0 | 34,86 s de etapa | 1.671 candidatos. Carga 4,74 s, codificación 0,31 s y cosenos 0,007 s. |
| Panel `B_adaptive` | 9,91 s de etapa | Diez vistas, ocho descargas Mapillary de 913.000 B en total y dos aciertos de caché. |
| Preparación y ejecución de Q1 | 75,14 s de etapa | Carga 9,20 s, encoder secuencial 1,30 s, prefill 4,10 s, TTFT 6,04 s, generación 22,43 s y 167 tokens. |
| Espera de autorización Q1 | 41,45 s | Incluye la reanudación del proceso externo de seguimiento de la misma sesión. |
| Petición a terminal | **216,96 s** | `INVALID_QUESTION` en E0. |

Q1 cerró con `question_block_closed`. El validador retuvo la salida privada
con el código `question:temporary`. El [cotejo semántico posterior](#2026-11-30--falso-positivo-en-la-pregunta-de-señalización)
identificó una señal fija como referente. Se preservan el rechazo original
y el historial SSE. El
postflight verificó la retirada del cgroup y la liberación de recursos,
incluida StageLease. En los muestreos de fase Q1 se observaron RSS 18.000.109.568 B,
PSS 17.819.984.896 B, pico CUDA asignado 781.655.552 B y reservado 1.080.033.280 B.
El máximo muestreado de `memory.current` fue 2.013.487.104 B y PSI global `avg10`
fue 0,00. Durante la supervisión se midieron deltas de reclaim directo, swap
y OOM iguales a cero. El cierre dentro del proceso tardó 0,14 s, con
asignaciones CUDA residuales que desaparecieron al terminar el worker.
El recibo conserva contadores y huellas por etapa.

En Chromium se reabrió el estado detenido usando la aplicación servida por
8080. Las lecturas de la sesión y la configuración se redirigieron desde el
navegador al socket aislado de cualificación. SSE reanudó los eventos 5–9 y
entregó `INVALID_QUESTION`. El backend compartido de 8080 mantuvo su perfil
operativo anterior durante el ensayo. No hubo respuesta simulada, E1–E3,
refinamiento ni Top-10 final de la consulta.

H33 produjo 10 filas visibles con OSM y VLM en unos 9 min 48 s. En esta
consulta, 216,96 s cubren trabajo parcial hasta el rechazo antes de E1. Los
literales, el panel y el trabajo realizado difieren. La comparación queda
como referencia descriptiva. El total de las ocho variantes mantiene la
proyección previa hasta medir una sesión integral con DialogueVPR.
Recibo de cualificación (evidencia local) ·
Chromium y SSE (evidencia local) ·
Referencia H33 (evidencia local).

## 2026-12-01 — Auditoría del cierre F5.3 CPU sin inferencia

La operación archivada de E3 conserva su terminal `STOPPED_MEMORY`.
El auditor cotejó plan, bytes, 404 tokens, EOS, salida Docker 0, JSON
nativo y liberación. La falta de `VmRSS` aparece después de persistir
el resultado. Docker acredita su salida 63,121 ms tras la muestra.
El cgroup presenta cero eventos OOM, reclaim y swap en la muestra
disponible. Los contadores del host siguen estables en postflight.

Se probó offline el cierre con pérdida de RSS y terminación confirmada,
incluida la transición con PID zombi y el watchdog del plan. Pérdida
activa, OOM, RSS excedido, swap y falta de cierre conservan el rechazo.
El anclaje por turno recuperó el span literal de Q2. La comprobación
completa rechazó por `negation_lost`. El diagnóstico OSM/VLM conserva los
50 candidatos con las mismas puntuaciones y cero inferencias de modelos.
E3 permanece sin Top-10 operativo de refinamiento. Pasaron 110 pruebas
dirigidas de Python, incluidos cierre CPU, trazabilidad textual, runtime
factorial, contexto compacto y agrupamiento.
[Auditoría y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-auditoría-posterior-del-cierre-cpu-y-de-la-salida-archivada).

## 2026-12-01 — Continuación E3 F5.3 CPU con polaridad v4

El alcance `2503d2b4bee4` consumió un único lanzamiento sobre el
checkpoint existente. La fixture de la misma E3 pasó polaridad y
anclaje antes del preflight vivo. El worker produjo 423 tokens con
EOS en 351,926 s de generación. Docker registró salida 0 y el
postflight de memoria acreditó cgroup y StageLease liberados.

El JSON real omitió `n` y `a` y produjo una cita abreviada. La
reparación literal verificable dejó visible `negation_lost`. El
terminal operativo es `INVALID_F53_EVIDENCE`, con cero ejecuciones
de OSM o VLM. El GET, el SSE vivo y su replay reprodujeron el terminal.
Chromium de escritorio y móvil confirmó las diez celdas MapLibre y
el ranking E3 preservado. Pasaron 131 pruebas dirigidas de Python.
[Expediente y comprobaciones](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-operación-v4).

## 2026-12-01 — Regresión de polaridad v5 y paquete GB10 pendiente

La gramática real y el tokenizer original aceptaron el control de
147 tokens JSON más EOS. Bloquearon claves obligatorias omitidas,
listas vacías incompatibles con E3, JSON incompleto y el cierre de
la salida histórica de 423 tokens. La caché estática de 1.509
posiciones pasó los controles de máscara y posición en CPU con
CUDA oculta. Pasaron 196 pruebas dirigidas, incluidas correcciones
contradictorias y deduplicación del verificador vigente.

El auditor reprodujo los hashes del archivo de 423 tokens y sus
recibos. Conservó los spans literales de negación e incertidumbre
sin asignarles puntuación. La recuperación global quedó descartada.
El plan independiente `47aa5926d757` quedó reconstruido offline y
pendiente de autorización, con cero lanzamientos de modelo y cero
descargas. [Contrato y calificación candidata](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-contrato-de-polaridad-v5-y-candidato-gb10-sobre-e3).


### 2026-11-30 — Falso positivo en la pregunta de señalización

Se revisaron la solicitud exacta, las diez vistas `I1`–`I10`, la salida
nativa privada y la decisión del host de la Q1 ordinaria. El prompt de
sistema pide un rasgo visible, discriminativo y aún sin responder. La
instrucción nativa solicita la siguiente pregunta lógica, seguida de las
imágenes y el historial. E0 contiene la descripción española y su versión
cartográfica inglesa, sin turnos previos. Describe el cruce, las fachadas,
el rótulo y los vehículos estacionados. Deja sin aclarar la señalización
vial. Se verificaron los hashes del prompt y los bytes del paquete.

> ¿Qué tipo de señales de tráfico se pueden ver en esta calle? ¿Son de peatones, de entrada, de salida o de otro tipo?

La extracción del bloque `<question>` entregó una principal y una
aclaración sobre el tipo de señal. La revisión visual encontró una señal
fija de entrada prohibida en `I1` y `I10` y una de paso de peatones en
`I9`. Se distinguen señales y marcas de paso en la calzada. El contraste
es visible entre vistas y añade una clase de detalle ausente del texto
E0. Queda por probar la respuesta desde la ubicación de desarrollo y el
efecto sobre la recuperación. Las opciones abiertas de la pregunta
permiten al testigo describir otra señal. El literal no publica los alias
internos. El razonamiento del modelo se conservó en el archivo privado.

El veto `TEMPORARY.search` aplicado por `split_interrogatives` encontró
`peatones` en «¿Son de peatones…?». En esa aclaración, «son» remite a las
señales de tráfico de la principal. La regla trató la mención del tipo de
señal como presencia de personas. El fallo es un falso positivo léxico.
La pregunta archivada ofrece evidencia suficiente para corregirlo sin
cambiar el prompt ni atribuir el rechazo a una limitación de generación.

La intervención acota el veto en Flexible a expresiones cuyo referente
es infraestructura fija. Reconoce una señal o un paso «de/para
peatones» y la aclaración «¿Es/Son de peatones…?» cuando la principal
habla explícitamente de señalización vial. El veto sigue evaluando el
resto del texto, incluida una segunda mención de peatones presentes.
Se conserva la decisión original del host y se registra la reproyección
como validación offline. La huella `flexible_contract` cambia en el plan
nuevo. El preflight estático conservó el mismo prompt, historial,
10 fotos, 3.452 tokens, orden, cuadrículas y configuración generativa.
No se cargaron modelos, no se generaron tokens y no se reemitió Q1.

Se reproyectaron cinco salidas archivadas. La pregunta de señalización
pasa con una sola respuesta conjunta. Tres salidas antes válidas
mantienen su literal y admisión. La Q3 histórica con referencia a una
imagen sigue rechazada. Las 14 pruebas dirigidas cubren además presencia
de peatones, vehículos, menciones temporales, repetición de pregunta,
alias, coordenadas decimales y afirmación de candidato correcto.
La revisión de contenido sigue dependiendo del contexto y el panel. La
cualificación E0–E3 del observador aislado queda pendiente de evidencia
admitida, comprobación de permisos y autorización de ejecución.
Cotejo E0 (evidencia local) ·
Reproyección histórica (evidencia local) ·
[Pruebas](../fases/04_integracion_ia/DialogueVPR/tests/test_dialogue_fixed_pedestrian_signs.py).

#### Liberación y posibilidad de continuación

El worker escribió `HOST_REJECTED` y salió con código 2 tras el
veto léxico. El supervisor acredita liberación por cgroup retirado,
proceso terminado, CUDA libre y postflight independiente. Para marcar
`policy_compliant=true` exige además veredicto `SUCCEEDED`, monitor
verificado, salida 0 y ausencia de STOP u OOM. Por eso el recibo
histórico conserva liberación auténtica y `policy_compliant=false`.
El terminal no tiene un resultado supervisado publicable.

La [auditoría de solo lectura](../scripts/audit_dq_q1_archive.py) liga el
snapshot, el plan, el panel, sus JPEG, el prompt, el rechazo y el
commit de la salida privada a sus hashes. Valida la procedencia y
reproyecta únicamente el literal con el validador corregido. La
continuación desde la Q1 archivada exigiría un contrato de recuperación
asistida aprobado por separado y una traza de estado derivado. La ruta
ordinaria requiere el terminal conforme. El nuevo piloto de desarrollo
utiliza otra descripción y su propio expediente.

### 2026-11-30 — Piloto funcional del perfil secuencial hasta E1

Se ejecutó una sola sesión autorizada en la NVIDIA GB10,
`ID_LOCAL`, con una descripción nueva
derivada de la observación humana de H33 de desarrollo. El preflight
general midió 86,24 GiB de memoria disponible como mínimo, PSI avg10
0,00 %, cero procesos CUDA y StageLease libre. Se conservaron Qwen
textual CUDA BF16, CT2L CUDA FP32 sobre 1.671 candidatos, DQ-Pilot
`gb10_ats_sequential` con checkpoint original, BF16/SDPA y
`B_adaptive`, F5.3 CPU y VLM CUDA conjunto. El plano de inferencia
siguió a cargo de DQ56, MemoryGuard y StageLease.

El primer preflight específico de Q1 se detuvo porque el proceso que
prepara el panel requería `CUDA_VISIBLE_DEVICES=""`. El terminal de
preparación y su snapshot se conservaron. Se corrigió el entorno del
servicio privado, se volvió a comprobar el host y se reanudó manualmente
la misma operación antes de su primer lanzamiento. Se reutilizaron E0,
su ranking y panel, con un solo POST de consulta. El perfil de los
workers supervisados conserva acceso a CUDA.
Preflight (evidencia local) ·
Recuperación anterior al primer lanzamiento (evidencia local).

| Etapa | Pared (s) | Medición interna |
|---|---:|---|
| E0 Qwen | 55,77 | Carga 0,30 s, TTFT 5,08 s, generación 13,54 s y 80 tokens. |
| E0 CT2L | 34,88 | Carga 4,88 s, codificación 0,303 s y ranking 0,004 s. |
| Panel Q1 | 12,13 | Diez fotos, adquisición 11,91 s con diez descargas. |
| DQ-Pilot Q1 | 74,65 | Carga 9,46 s, visión 1,50 s, TTFT 6,46 s y generación 20,98 s para 148 tokens. Pared acumulada de la etapa, incluida la preparación inicial fallida. |
| E1 Qwen | 49,36 | Carga 0,29 s, TTFT 4,24 s, generación 7,44 s y 30 tokens. |
| E1 CT2L | 35,05 | Carga 4,48 s, codificación 0,259 s y ranking 0,003 s. |
| Panel Q2 | 2,92 | Diez fotos, adquisición 2,62 s, siete aciertos de caché y tres descargas. |
| DQ-Pilot Q2 | 73,51 | Carga 9,26 s, visión 1,39 s, TTFT 6,12 s y generación 23,74 s para 180 tokens. |

Q1 fue admitida con `policy_compliant=true`. La respuesta funcional
se redactó a partir del testimonio archivado y añadió los ornamentos de
piedra clara del edificio rojizo. E1 aceptó la actualización y produjo
el ranking exhaustivo. Q2 propuso «¿Qué tipo de edificio se encuentra
en el extremo opuesto de la plaza? ¿Es un edificio moderno, de ladrillo
rojizo, o de otro tipo?». Su aclaración coincide literalmente con Q1.
El veto compara cada interrogativa normalizada con todo el historial y
devolvió `question:redundant`. «El extremo opuesto» deja impreciso
el nuevo referente. Se conservó el rechazo, el exit 2 y la liberación
acreditada. Quedaron pendientes Q2 y su respuesta, E2, Q3, E3,
OSM, VLM y el ranking final.

En los cuatro workers Qwen/DQ-Pilot, el máximo muestreado de cgroup
fue 1,91 GiB. El pico muestreado de PSS en DQ-Pilot fue 16,59 GiB y
el pico asignado CUDA 741 MiB. CT2L alcanzó 500 MiB asignados CUDA
en ambas rondas. Son relojes y contadores de ámbitos distintos, con
pesos ATS en memoria del host. Los seis workers de modelo acreditaron
cgroup retirado y CUDA libre. Q2 terminó a los **499,49 s** desde el
POST, incluidas esperas por recuperación, autorización y respuesta.
Chromium abrió el terminal persistido a través de los activos de 8080 y
el socket de cualificación, reprodujo SSE IDs 5–21 y mostró el aviso en
363 ms. Cero POST adicionales en el navegador, cero reintentos
automáticos, cero llamadas al observador Codex y cero API Data&AI.
La prueba funcional queda parcial y B-11 sigue abierto.
Recibo por etapa (evidencia local) ·
Respuesta de Q1 (evidencia local) ·
Chromium (evidencia local) ·
64 pruebas de regresión (evidencia local) ·
Cotejo de la Q1 histórica (evidencia local) ·
Tres pruebas adicionales de redundancia y exclusión (evidencia local).

### 2026-11-30 — Historial iterativo de Q2 comprobado offline

La petición archivada entregó las dos interrogativas de Q1, su
respuesta, E1 y el panel actualizado. La instrucción de novedad y el
historial en una sola línea dejaban implícita la revisión de cada
aclaración. Q2 repitió literalmente las opciones de Q1. El nuevo
contexto presenta la pregunta principal, sus aclaraciones y la
respuesta literal por separado. Añade la instrucción de comprobar
cada interrogativa y elegir otro rasgo observable y aún desconocido.

Una preparación en frío de Q2 con las diez fotos archivadas comprobó
los hashes, el mismo orden de vistas y los tensores CPU con CUDA oculta.
Registró 3.558 tokens frente a 3.432 históricos. Q1 se proyectó con el
literal admitido y Q2 mantuvo `question:redundant` con ambos contextos.
La prueba dirigida rechazó la paráfrasis semántica mediante el contrato
de revisión existente. B-11 continúa abierto a la espera de la
prueba real con el nuevo prompt y del observador aislado.
[Reconstrucción y operación pendiente](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation) ·
Recibo de preparación offline (evidencia local).

### 2026-11-30 — Sesión nueva con historial revisado detenida en Q1

La sesión autorizada reprodujo E0 y los 1.671 cosenos con un único
POST. La primera operación CT2L se vetó antes de arrancar por
variación de memoria disponible. Una reanudación manual desde
el E0 persistido ejecutó el único worker CT2L. DQ-Pilot codificó
las diez vistas y MemoryGuard lo detuvo en prefill antes del
primer token, con 9.905 µs de incremento PSI global y cero
incremento PSI local. Se comprobaron tres liberaciones, ausencia
de procesos CUDA y StageLease libre. Chromium presentó las diez
celdas de E0 y el terminal. La eficacia de Q2 y Q3 con el contexto
revisado sigue pendiente de validación real. [Expediente y métricas](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation).

### 2026-11-30 — Comparación de prefill y admisión pasiva en GB10

Se cotejaron cuatro operaciones ordinarias con diez JPEG y la
generación de referencia con nueve fotos. Las tres operaciones
ordinarias que generaron tuvieron entre 84,38 y 86,87 GiB
disponibles en preflight frente a 88,73 GiB en la detención.
Al entrar en prefill, RSS/PSS y memoria CUDA después del encoder
estaban en rangos similares. El último veto fue un pulso PSI
global de 9.905 µs, con deltas nulos de PSI local, reclaim directo,
swap y eventos de memoria en el intervalo decisivo. Carece de
atribución por proceso. Los picos CUDA de las generaciones y
la última observación CUDA anterior a la detención corresponden
a fases distintas. [Comparación y alcance](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-21-transición-del-encoder-al-prefill-en-gb10).

Una observación pasiva de 30,28 s en la GB10 registró 11 muestras,
89,990–90,096 GiB disponibles, PSI global sin incremento, sin
reclaim directo ni swap y StageLease libre. La ventana no
inició inferencia. Para la siguiente sesión se propone observar
60 s inmediatamente antes del permiso de cada ronda visual,
además de la observación inicial y de los preflights vigentes.
Se verificaron los hashes de los snapshots E0 y CT2L y la
igualdad de las 1.671 filas. Las rutas ordinaria e histórica de
recuperación se cotejaron en memoria con el snapshot detenido,
sin escribirlo ni encolar trabajo.
[Plan posteriormente autorizado](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation).

Con CUDA oculta y el runtime existente pasaron 37 pruebas de
`test_factorial_runtime_adapter`, `test_private_photo_exclusion`,
`test_dq_iterative_context`, `test_interactive_preflight_diagnostics`
y `test_expanded_refinement`. Se verificaron caché del observador
ligada a la petición y al historial, respuestas guardadas,
corte y reanudación, exclusión fotográfica, conservación de
Top-50, interacción OSM/VLM, fallback y preflights simulados.
Las pruebas son de fixture y dejan pendientes equivalencia y
ahorro de inferencia entre variantes.

### 2026-11-30 — Sesión funcional vetada antes del lanzamiento de Q1

Una sesión GB10 en almacén nuevo completó E0, CT2L y el panel de
diez vistas con un POST y cero reintentos. Se reprodujeron el
literal, los tokens efectivos y los 1.671 candidatos con sus
scores. La primera ventana de 60 s pasó. La ventana previa a
Q1 tuvo 21 muestras y ΔPSI global `some` de 1 µs con
`full`, reclaim directo y swap en cero. El criterio de ventana
vetó el permiso. DQ-Pilot registró cero lanzamientos. La API
mostró la cancelación a los 217,42 s del POST. Chromium comprobó
el estado parcial, el Top-10 de E0, diez celdas y SSE 5–7.
Se verificó la liberación de los dos workers. Los tiempos de
prefill de esta sesión y del recorrido integral quedan pendientes.
[Resultado y comparativa](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation).

### 2026-11-30 — Pruebas offline de admisión y reutilización de E0

Se compararon cuatro preflights de preparación y sus monitores
de inferencia. Pasaron 21 escenarios sintéticos para la
propuesta de ventana con confirmación. Se verificaron los
artefactos E0 y CT2L, se reempaquetó Q1 para un UUID de prueba
y se comprobó el contrato del siguiente turno. Cero inferencias
nuevas. Dos paneles de desarrollo presentaron un cambio con
respecto al piloto de E1 pese a E0 y CT2L idénticos. El plan
supervisado espera autorización.
[Propuesta, pruebas y alcances](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-iterative-context-validation).

## 2026-11-30 — F5.3 CUDA con caché KV estática acotada

El titular autorizó una única operación de desarrollo con el plan
`844081b76e8fd110e21939a91b89378666b6fbaf39b4ca71ab37a15a09e69675`.
Se mantuvieron Qwen3-8B original, BF16/SDPA, ATS, generación
restringida, EOS y el esquema. La única condición experimental
modificada fue una caché KV local de 2.139 posiciones sin compilación.
La preparación comprobó el contrato con tensores CPU sin cargar el
modelo. El caso usó 1.371 tokens de entrada y terminó con 161 de salida.

La generación supervisada tardó 25,074 s (TTFT 4,946 s), frente a
204,015 s CPU. Ambos JSON coinciden byte a byte y tras expandirlos.
El handoff archivado y la política de admisión ordinaria reprodujeron
offline las cinco decisiones de CPU, el mismo claim elegible y el mismo
fallback. La ventana del monitor abarcó 42,651 s. El asignador CUDA alcanzó
473.918.464 bytes y el cgroup 1,79 GiB. La ejecución cerró en
SUCCEEDED, con salida 0, sin OOM, sin procesos CUDA y con StageLease
y cgroup liberados. Hubo un lanzamiento y cero reintentos.
La alternativa dinámica de 22,92 s conserva su terminal detenido.
La mejora de 8,14× compara tiempos de generación del mismo caso.
El perfil ordinario sigue en CPU restringido.
Plan y recibos (evidencia local) ·
[Alcance y límites](TFG_TRABAJO_INDEPENDIENTE.md#f53-en-gb10).


## 2026-11-30 — Calificación acotada del puerto ordinario F5.3 CUDA

El titular autorizó una operación ordinaria sobre el expediente
archivado. Se usó el puerto de extracción del refinamiento OSM,
Qwen3-8B original, BF16/SDPA y 2.139 posiciones de caché con
compilación deshabilitada. El worker registró 1.371 tokens de
entrada, 161 de salida y EOS. La generación tomó **25,30 s** y
el reloj de la etapa, incluidos preflight, supervisor y OSM, tomó
**76,16 s**. Se mantuvieron el JSON, las cinco decisiones, las
50 puntuaciones y los órdenes Top-50 y Top-10. El cgroup se retiró
y StageLease quedó libre tras un lanzamiento sin reintentos. Se
conserva el caso original de 25,07 s como evidencia separada. La
equivalencia se refiere al expediente de desarrollo y los límites
sellados. Sello y resultado ordinario (evidencia local).

En el venv independiente se comprobó Torch 2.11.0 con CUDA 13.0,
arquitectura AArch64 y operación BF16 en GB10. El primer cierre
marcó memoria del asignador tras eliminar los tensores. La segunda
comprobación acotada atribuyó 8.519.680 bytes al workspace de cuBLAS
y registró cero bytes tras retirarlo. El monitor exterior registró
cero procesos CUDA al terminar cada sonda. Cero cargas de modelo
y cero inferencias en este venv. Recibo de diagnóstico (evidencia local).

### 2026-11-30 — F5.3 independiente y cotejo offline de Commons

El lanzamiento autorizado de F5.3 con Python propio terminó en
25,08 s de generación, con un terminal conforme, cgroup retirado,
StageLease liberado y cero reintentos. La salida se cotejó con el
entorno geoespacial tras detectar una incompatibilidad de NumPy en
el proceso padre. Coincidieron ambos JSON, las cinco decisiones,
las 50 puntuaciones y los rankings Top-50 y Top-10. El total
integrado queda pendiente de medición. La ampliación pública
registró 85 JPEG y 78 celdas con cobertura individual. El mismo
selector construyó y releyó un panel de control de diez fotos.
Cero de 144 grupos de cobertura alcanzaron nueve. Se mantienen los
requisitos de custodia y la autorización del piloto.
[Calificación, mediciones y auditoría](TFG_TRABAJO_INDEPENDIENTE.md#calificación-supervisada-de-f53-con-python-independiente).

## 2026-11-30 — Sesión ordinaria Mapillary detenida en Q1

Validación funcional autorizada en la PGX con una descripción nueva
del titular, un POST de inicio y cero reintentos de sesión o inferencia.
La configuración mantuvo 1.671 candidatos, Top-50, Top-10,
`B_adaptive` con mínimo nueve, DQ-Pilot BF16/SDPA en GB10 con
encoder secuencial y generación conjunta, Python independiente,
MemoryGuard, StageLease y DQ56. El arranque del API requirió usar la
ruta relativa del socket privado antes del POST. El preflight de
sesión pasó en 8,22 s.

| Etapa | Pared de la etapa | Resultado |
|---|---:|---|
| Qwen textual E0 | 55,10 s | Traducción aceptada tras revisión semántica. |
| CrossText2Loc E0 | 34,97 s | Ranking exhaustivo de 1.671 candidatos y reserva Top-50 persistidos. |
| Panel Mapillary | 15,92 s | Diez vistas admitidas, diez descargas, cero aciertos de caché. La adquisición tomó 15,68 s. |
| Q1 | 133,93 s | Generación de 73,39 s, 670 tokens y salida rechazada. |

El tiempo desde el POST hasta el terminal fue **347,60 s**, incluidos
239,92 s en estados de procesamiento y 106,19 s en espera de revisión
y autorización. El validador rechazó «se ve en la imagen» con
`question:internal_or_ambiguous_reference`. El literal de la
pregunta queda en el informe. La API conservó el Top-10 de E0 y
reprodujo SSE. Chromium mostró el mismo orden y diez celdas MapLibre.
Q1 quedó sin respuesta. E1–E3, Q2, Q3, F5.3, OSM, VLM y el ranking
final quedaron pendientes. El ensayo carece de métricas geográficas.

Los tres workers acreditaron cierre y retirada de sus cgroups. El
cotejo final registró cero procesos CUDA, StageLease libre, CT2L
en estado `exited` con PID 0 y el cierre del API privado. Se
conserva el expediente para reproducir el diagnóstico.
Informe funcional (evidencia local) ·
Verificación en Chromium (evidencia local).

## 2026-11-30 — Prompt del observador físico y continuación desde Q1

El literal rechazado fue «¿Qué tipo de edificio se ve en la imagen:
un edificio moderno de oficinas, una iglesia histórica, un bloque de
apartamentos residenciales o un centro comercial?». El recibo conserva
`question:internal_or_ambiguous_reference`. La comparación con una Q1
histórica admitida encontró el mismo mensaje de sistema, instrucción
inicial, semilla, orden conversacional y alternancia de rótulos e
imágenes I1–I10. Coincidieron la plantilla del procesador, el formato
`<think>` y `<question>`, greedy, penalización 1,05, límite de 1.024
tokens, EOS 151645/151643 y padding 151643. Cambiaron la descripción,
las fotos y sus rejillas. La Q1 admitida usó 3.341 tokens de entrada y
la rechazada 3.461. La comparación identifica una ambigüedad corregible
en la instrucción y deja indeterminada la causa exacta de la salida.

La instrucción inicial revisada dirige la pregunta al testigo del lugar.
El sistema explicita que el modelo usa las fotografías como evidencia
interna y que el testigo sólo observa el entorno físico. Se pide un
rasgo nuevo y discriminativo, todavía sin aclarar. El cambio conserva
las instrucciones Flexible, el contexto estructurado de Q2 y Q3,
la plantilla, los tokens especiales, el orden multimodal y el validador.
Las 80 regresiones dirigidas pasaron.

El importador existente proyectó un expediente ordinario nuevo desde
el E0 persistido. Cotejó la autorización y el terminal del expediente
de origen, el texto aceptado y los tokens efectivos, las 1.671
puntuaciones ordenadas, la reserva Top-50 y el Top-10. Las diez
miniaturas Mapillary copiadas conservaron sus hashes y su orden.
El procesador oficial en CPU midió **3.586 tokens de entrada** y
reprodujo las rejillas y la forma de los tensores visuales. El
importador vetó una huella de plan divergente. El almacén de custodia
sigue exigiendo su manifiesto de exclusión.

El nuevo plan tiene UUID propio, un lanzamiento por operación y cero
reintentos. La preparación terminó con cero sesiones creadas o encoladas,
cero inferencias y cero descargas. Los hashes de la sesión detenida y
de sus evidencias coincidieron antes y después. Falta la autorización
del titular, el preflight vivo y la ejecución del plan desde Q1.
Plan pendiente (evidencia local) ·
Verificación offline (evidencia local).

## 2026-11-30 — Continuación Mapillary desde Q1 detenida por falta de novedad

El titular autorizó una continuación con el plan `4b7a924d7546`.
Se cotejaron los 33 archivos del plan, los 3.586 tokens de entrada
de Q1 y el orden y SHA-256 de los diez JPEG. El preflight de sesión
tomó 8,36 s. Se importaron el E0 aceptado, sus tokens efectivos,
las 1.671 puntuaciones y los cortes Top-50 y Top-10. El expediente
de origen conservó sus hashes. Hubo un lanzamiento DQ-Pilot, cero
reintentos, cero ejecuciones de E0 o CT2L y cero descargas.

DQ-Pilot en GB10, BF16/SDPA y encoder secuencial produjo estos
literales, con terminal nativo `SUCCEEDED` y decisión `ACCEPT`.

- ¿Qué tipo de estructura se encuentra en la planta baja de los edificios?
- ¿Es un portico con arcos o algo diferente?

Las dos interrogativas se refieren al entorno físico. La revisión
funcional detectó que E0 ya decía «En la planta baja de los edificios
hay soportales con arcos y varios establecimientos». Las interrogativas
repiten el mismo dato y dejan pendiente el criterio de novedad.
Se preservó la respuesta de la API anterior al cierre. El operador
cerró mediante `/cancel` y registró `Q1_NO_NOVELTY` en la revisión.
Quedaron pendientes la respuesta, E1–E3, Q2, Q3, F5.3, OSM, VLM
y el ranking final. El orden y las puntuaciones de E0 permanecieron
idénticos durante el recorrido.

La pared de la etapa Q1 sumó 123,34 s, con 73,57 s de generación,
682 tokens de salida y 1,38 s en el encoder visual. La pared entre
la importación y el cierre fue 255,01 s, incluidas las esperas
de supervisión y revisión. La API y SSE conservaron el Top-10 de E0.
Chromium mostró esos diez candidatos en el mismo orden y diez celdas
en MapLibre. El worker liberó su cgroup y StageLease. El cotejo final
registró cero procesos CUDA y el cierre del API privado.
Informe funcional (evidencia local) ·
Verificación en Chromium (evidencia local).

## 2026-11-30 — Novedad de las interrogativas desde Q1

`project_flexible_round` separa la principal y las aclaraciones. Comprueba
formato, límites, referencias internas, temporalidad y repetición mediante
secuencias de palabras normalizadas. La comparación incluye las principales
y aclaraciones previas y las interrogativas ya leídas del mismo turno.
En Q1 el historial de preguntas está vacío. El validador automático carece
de comparación con el literal inicial, el texto acumulado y las respuestas.
El prompt anterior sí contenía el literal de E0 y su descripción acumulada.
El terminal automático `SUCCEEDED` acreditó la forma. La revisión de la
información solicitada encontró que tanto la principal como la aclaración
ya se respondían en E0 con «soportales con arcos».

El prompt del observador físico v2 pide leer las dos descripciones y todo el
diálogo antes de redactar Q1, Q2 o Q3. Pide verificar el dato concreto de cada
interrogativa. Permite preguntar por una propiedad abierta de un elemento
conocido y usar diferencias visibles para elegir entre detalles pendientes.

La continuación supervisada aplica `confirm_flexible_review` después del
postflight de DQ-Pilot y antes de `awaiting_answer`. La revisión recibe E0,
la descripción acumulada, las preguntas, las aclaraciones y las respuestas
literales anteriores. El operador registra el dato solicitado, su novedad y
una justificación por interrogativa. El recibo queda ligado por hash al
contexto, la proyección y la generación. Un rechazo mantiene el terminal
nativo y el último ranking válido y detiene la sesión con `INVALID_QUESTION`.
Se mantienen el límite de tres rondas y nueve interrogativas, la finalización
por el usuario y el veto de reintentos. La novedad depende del juicio del
revisor en casos de paráfrasis, correferencia, inferencias y respuestas de
duda. El prefiltrado automático tiene alcance léxico. El expediente activa
la pausa de revisión para la continuación supervisada desde E0.

Pasaron 41 pruebas dirigidas de backend y 13 de frontend. Se cubrieron
redundancia explícita y parafraseada, historial y respuestas, ampliación de
un rasgo, elementos nuevos, aclaraciones, referencias indebidas y literales
históricos admitidos. Una reproducción offline con el terminal archivado pasó
por `awaiting_question_review` y terminó en `INVALID_QUESTION`, con `SUCCEEDED`
nativo, el ranking preservado y cero lanzamientos.

El procesador nativo en CPU midió **3.609 tokens efectivos** de entrada de Q1,
23 más que los 3.586 archivados. Reprodujo las diez rejillas y la forma
`[11680, 1176]` de los tensores visuales. Se cotejaron 33 archivos del plan y
215 históricos. Coincidieron E0 y su hash de tokens efectivos, las 1.671
puntuaciones ordenadas, la reserva Top-50, el Top-10 y los diez JPEG Mapillary
en orden I1–I10. Preparación con cero sesiones encoladas, cero lanzamientos y
cero descargas. El plan `81963908dca7` espera la autorización del titular
para la importación y un único lanzamiento supervisado de Q1, condicionado al
preflight vivo. Plan pendiente (evidencia local) ·
Verificación offline (evidencia local).

## 2026-11-30 — Q1 de la continuación con novedad admitida

El titular autorizó el plan `81963908dca7`. El preflight cotejó sus 33
archivos, recompuso los 3.609 tokens efectivos con el procesador oficial
y comprobó los diez JPEG Mapillary en orden I1–I10. Se importaron E0,
su huella de tokens efectivos, las 1.671 puntuaciones de CrossText2Loc,
la reserva Top-50 y el Top-10. El cotejo posterior confirmó 215 archivos
históricos intactos. Se registraron cero repeticiones de E0 y CT2L y
cero descargas iniciales.

El resultado nativo en GB10, BF16 y SDPA con encoder visual secuencial
fue `SUCCEEDED`. La validación automática registró `ACCEPT`. El único
literal, sin aclaraciones, fue «¿Qué tipo de edificio destaca por su
diseño o material en esta zona?». La etapa duró 94,03 s de pared, con
52,32 s de generación, 466 tokens de salida y 1,35 s de encoder visual.
Hubo un lanzamiento y cero reintentos. El postflight acreditó cgroup
retirado, StageLease liberado y cero procesos CUDA.

La revisión semántica se registró por separado como `ACCEPTED`. E0
describe rasgos comunes de los edificios y deja abierta la identificación
de un tipo de edificio que destaque por su diseño o material. El panel
aporta contrastes de aspecto entre fachadas y portadas. La API publicó
el literal en `awaiting_answer` y conservó el Top-10 de E0. La respuesta
del titular es el siguiente insumo para E1.
Informe de Q1 (evidencia local) ·
Estado de la API (evidencia local).

## 2026-11-30 — E1 y preparación supervisada de Q2

El titular respondió a Q1. E1 conservó el contexto acumulado e incorporó el
edificio de fachada rojiza con adornos de piedra clara en las ventanas y
balcones y el contraste de ornamentación con los edificios contiguos.
Qwen textual y CrossText2Loc terminaron con `SUCCEEDED`, en 51,45 s y
34,91 s de pared, con cierre verificado. La auditoría registró 300 posiciones
efectivas de CLIP. CT2L puntuó los 1.671 candidatos del catálogo y conservó
la reserva de 50. Cinco candidatos del Top-10 de E0 siguieron en el Top-10
de E1. El cotejo preservó E0, Q1 y los 215 archivos históricos.

El API inicial se había iniciado sin la credencial Mapillary de la
configuración local. La selección de E1 quedó en `INCOMPLETE_PANEL` con
cuatro vistas de caché y cero descargas. Una recuperación manual de ese
panel cargó la configuración habitual, conservó el primer terminal y
completó nueve vistas Mapillary con dos aciertos de caché y siete descargas.
E0, Q1, E1 y CT2L conservaron sus terminales. El expediente mantuvo cero
reintentos automáticos.

Q2 contiene el literal de Q1, su respuesta y la descripción acumulada de E1.
El plan `d70f7e40a191` cuenta 3.465 tokens efectivos y pasó el preflight.
Se verificaron los 33 archivos y los nueve JPEG en el orden de la solicitud.
La operación queda pendiente de la autorización específica del titular
para un lanzamiento. Informe de E1 y plan de Q2 (evidencia local).

## 2026-11-30 — Q2 rechazada por formato y falta de novedad

El titular autorizó el plan `d70f7e40a191` para un lanzamiento. Se
cotejaron los 33 archivos sellados, los nueve JPEG Mapillary y los
3.465 tokens medidos de nuevo con el procesador oficial. El supervisor
aprobó el preflight vivo y DQ-Pilot generó 224 tokens en 28,74 s, con
1,29 s de encoder visual y 66,92 s de pared de la etapa. Hubo un
lanzamiento y cero reintentos.

El worker produjo un bloque con una interrogativa y cuatro opciones
declarativas después de su signo de cierre. El validador automático
registró `question:incomplete` y terminal nativo `HOST_REJECTED`.
El supervisor registró `STOPPED_MEMORY` porque MemoryGuard encontró un
`FileNotFoundError` al muestrear telemetría durante el cierre. El
postflight verificó el cierre del worker, la retirada del cgroup, la
liberación de StageLease y cero procesos CUDA. El proceso salió con
código 2 y su diagnóstico de cierre informa `oom_killed=false`.

Codex cotejó la salida privada con E0, Q1, la respuesta literal y E1.
La interrogativa volvió a pedir una descripción general de las fachadas
y los adornos. E0 ya daba el ladrillo rojizo y los balcones de hierro.
La respuesta de Q1 y E1 especificaban la piedra clara alrededor de
ventanas y balcones y el contraste de ornamentación con los edificios
contiguos. Las opciones tampoco pedían una propiedad adicional concreta.
La revisión se registró por separado como `REJECTED_INDEPENDENT`, pues
el bloqueo automático impidió llegar a la revisión dirigida del flujo.

La sesión quedó detenida antes de publicar Q2. El cotejo preservó E0,
Q1 y su respuesta, E1, los 1.671 resultados, la reserva Top-50, el Top-10
de E1 y las nueve fotos. Quedan pendientes E2 y las etapas siguientes.
Informe de Q2 (evidencia local) ·
Revisión de novedad (evidencia local).

## 2026-11-30 — Continuación concisa de Q2, regeneración y E2

El plan v3 `72561fffc498` redujo la entrada de Q2 de 3.465 a 3.124
tokens con los mismos nueve JPEG y orden, E0, Q1, su respuesta, E1
y 1.671 puntuaciones. El terminal nativo fue `SUCCEEDED` y la
decodificación produjo 124 tokens en 18,63 s. Codex rechazó el anclaje
de la pregunta a una calle más ancha y a la visibilidad de una entrada
desde ella. La pregunta cumplía el formato y solicitaba un dato nuevo.
El postflight y StageLease acreditaron el cierre conforme.

El titular autorizó una regeneración semántica. El plan v4
`e49a3699f587` añadió una instrucción sobre referentes identificables.
El resto del mensaje, el panel, la decodificación y el perfil fueron
iguales. Generó 72 tokens en 13,52 s. Codex admitió y la API y SSE
publicaron el literal «¿Cómo describirías la intersección de las calles
en esta zona?». El usuario respondió y autorizó la continuación.

Qwen E2 produjo una unidad que preserva la geometría descrita, la
ausencia de un cruce convencional y los accesos bajo arcos. Codex la
admitió literalmente como adición. La negación describe un nuevo dato
y deja activas las unidades anteriores. E2 ocupa 163 de 300 posiciones
CLIP y CrossText2Loc volvió a puntuar los 1.671 candidatos. Se corrigió
la copia privada de la caché restituyendo su archivo de bloqueo. Se
conservaron el primer terminal de selección y el ranking de E2. La
selección recuperada entregó nueve vistas Mapillary sin volver a
ejecutar Qwen ni CT2L.
[Comparación e inventario](../fases/05_experimentos/DialogueVPR/README.md#docs-dq_cierre_flexible) ·
Resultado v3 (evidencia local) ·
Resultado v4 (evidencia local) ·
Recuperación de la caché (evidencia local).

## 2026-11-30 — Primera generación de Q3 sobre E2 acreditado

El único lanzamiento de Q3 `42d1176acb38` usó 3.337 tokens de entrada
y generó 97 en 16,53 s. Terminó por cierre del bloque y pasó el
postflight. La revisión de Codex detectó repetición temática de Q1 y
una referencia ambigua a «la vista de la ciudad». La propia explicación
del modelo volvió a enumerar fachadas, plantas, balcones y soportales
descritos en E0. La API y SSE conservaron E2 y su Top-10 en
`INVALID_QUESTION`. El titular recibió la propuesta de una sola
regeneración semántica con el prompt v4 sobre ese mismo panel.
Resultado (evidencia local).

## 2026-11-30 — Regeneración de Q3 y conservación de E2

El titular autorizó un lanzamiento v4 sobre E2. Con el plan
`3e12da89808f`, el procesador contó 3.372 tokens de entrada. Las
nueve fotos, su orden, los turnos, la descripción y la decodificación
coincidieron con la Q3 v3. El worker produjo 123 tokens en 18,93 s y
cerró el bloque. La interrogativa sufrió `question:redundant`, pues
repite literalmente Q1. El supervisor verificó el cierre, la
ausencia de procesos CUDA y la liberación de StageLease. El
postflight registra `policy_compliant=false` para la ejecución
rechazada y `stop_reason=null`.

La sesión conserva el terminal `INVALID_QUESTION` y dos rondas
respondidas. Chromium recuperó los diez candidatos de E2 en el mismo
orden y dibujó diez celdas en MapLibre. La verificación usó GET, SSE y
el socket privado, con cero POST. Quedan pendientes la tercera
pregunta y el refinamiento final.
Resultado (evidencia local) ·
Chromium (evidencia local) ·
[Ensayo de exclusión literal](../fases/05_experimentos/DialogueVPR/README.md#docs-dq_cierre_flexible-ensayo-de-exclusión-literal-de-q3).

## 2026-11-30 — Validación operativa común al frontend y al factorial

Se verificó offline que las sesiones ordinarias avanzan sin recibos
de revisión externa de preguntas o texto. La regresión de
reanudación recuperó una pregunta con terminal válido desde una
pausa ordinaria anterior. Publicó el mismo literal y conservó
los registros de los workers sin volver a ejecutarlos. Una
reproducción con expedientes textuales archivados comprobó la
admisión local de una adición y el rechazo explícito de una que
quedó fuera de los criterios, incluso con un recibo externo presente.

Pasaron 109 comprobaciones de Python, 13 de frontend y la
compilación Vite. La comprobación de la campaña usó dobles y el
socket del observador en pruebas. La separación del frontend y el
observador no añade ejecuciones reales de desarrollo ni resultados
del factorial.
[Arquitectura](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-22-modos-de-ejecución-y-validación).

## 2026-12-01 — Exclusión literal de Q3 con DQ-Pilot CUDA

El plan `9ce7646994c126540258ab5cdb8c4f574724aaa2c0ebddb6bb8d9819f8f6b86c`
ejecutó una generación sobre E2 y los nueve JPEG ya sellados. El replay
CPU con el tokenizer original detectó que el token 26055 `?</` completa
la Q1 archivada y que los EOS conservan su tratamiento. El worker
secuencial BF16/SDPA acreditó NVIDIA GB10 efectiva. Registró
3.372 tokens de entrada, 126 generados, 19,043 s de generación,
6,730 s al primer token y 760.561.152 B de pico CUDA asignado, con
un paso enmascarado. DQ56 registró un lanzamiento y cero reintentos.

La pregunta pasó el validador local y el control semántico de desarrollo
la rechazó por redundancia con Q1. Se conservaron el literal, la salida
nativa, los resultados previos, E0–E2, las 1.671 puntuaciones E2,
Top-50, Top-10 y JPEG. El postflight acreditó conformidad, cgroup
retirado y StageLease libre. API y SSE devolvieron
`stopped/INVALID_QUESTION` y Chromium comprobó diez filas en orden
y diez celdas MapLibre. La prueba tuvo cero descargas, cero respuestas
adicionales y cero ejecuciones de E3 o refinamiento. El API privado
se cerró después de las comprobaciones.
Informe funcional (evidencia local) ·
[Diseño y límites](../fases/05_experimentos/DialogueVPR/README.md#docs-dq_cierre_flexible-ensayo-de-exclusión-literal-de-q3).

## 2026-12-01 — Q3 válida y E3 con historial compacto

El plan privado v5 `0e5f5c44960b` preservó E0–E2, el sistema
v4, las nueve fotos, el orden y la decodificación. La proyección
compacta de observaciones y consultas anteriores consumió
3.250 tokens. En la NVIDIA GB10, la generación de Q3 produjo
105 tokens en 16,407 s. El validador local y la auditoría de
desarrollo admitieron la interrogativa nueva sobre arbolado.
El postflight acreditó liberación de recursos.

La respuesta sintética conservó la falta de confirmación de
presencia y tipo de árbol. Qwen textual E3 produjo la actualización
con EOS en 7,742 s de generación CUDA. Se mantuvo la incertidumbre
y se repitió la observación preexistente de poca vegetación.
CrossText2Loc puntuó los 1.671 candidatos y conservó su reserva
Top-50. La fase de cálculo de los cosenos duró 0,0066 s, después
de carga y codificación. Qwen y CT2L terminaron con liberación.

F5.3 CUDA usó 1.635 posiciones de entrada y 504 de salida,
con caché de 2.139. Alcanzó el primer token y el worker rechazó la
terminación antes de publicar un JSON nativo admisible. El recibo
registra salida 1, cgroup retirado y ningún proceso CUDA.
`POSTFLIGHT_FAILED` quedó en la sesión original. Se conservaron
E3, su Top-50 y su Top-10. Chromium comprobó el ranking y las
diez celdas MapLibre después de la detención. El titular autorizó
por separado una extracción CPU restringida sobre la misma E3.
[Q3 y respuesta](../fases/05_experimentos/DialogueVPR/README.md#docs-dq_cierre_flexible-historial-compacto-y-admisión-de-q3) ·
[Auditoría geométrica y de embeddings](../fases/03_catalogo/Asociaciones/README.md#auditoría-de-la-resolución-activa) ·
Expediente CUDA y E3 conservada (evidencia local) ·
Alcance CPU (evidencia local).

La operación CPU restringida `ID_LOCAL`
pasó el preflight y consumió un lanzamiento. Se detuvo tras unos
369 s desde el armado, con `STOPPED_MEMORY` y motivo documentado
`timeout E0`. La política heredada del worker CPU toma 360 s de
`LIMITS`, mientras el watchdog del plan F5.3 fija 480 s. La
clasificación de la API agrupa este vencimiento en el código de
política. El recibo no acredita OOM ni una parada por falta de RAM.
El proceso terminó con código 143, el cgroup quedó retirado y
StageLease se liberó. La operación no publicó un JSON de extracción
admitido. OSM geométrico y Qwen3-VL no llegaron a ejecutarse.

El Top-10 visible proviene de CT2L E3. El estado terminal se
verificó por API, SSE y Chromium, con las diez celdas MapLibre
en orden. Se conservaron todos los checkpoints E0–E3, los nueve
JPEG, el ranking exhaustivo y los 50 candidatos de E3. El expediente
separado conserva el fallo CUDA, la parada CPU y los recibos de
ambos. Cada plan tuvo un lanzamiento y cero reintentos.
Recibo final y dispositivos (evidencia local) ·
Lista y mapa (evidencia local) ·
[Puerto CPU de F5.3](../backend/atlas_api/dialogue_refinement_native.py).

## 2026-12-01 — Diagnóstico offline de F5.3 y continuación E3 preparada

La excepción CUDA ocurrió después de generar y antes de validar
JSON. La traza confirma el primer token y conserva la condición de
rechazo, pero la salida y el estado de cierre quedaron sin recibo.
El tokenizer original y la gramática aceptaron el JSON positivo
archivado. Los controles sintéticos distinguieron un límite de
504 tokens con JSON abierto y un token prohibido dentro de un
JSON que cumple el esquema. Se añadió el recibo de cierre previo
al rechazo para futuras calificaciones.

La ruta CPU vincula su plazo al watchdog sellado de 480 s.
La simulación admitió una operación de 400 s y distinguió
vencimiento y cancelación, con postflight, cgroup y StageLease.
Una reproducción con la E3 archivada, OSM simulado y el fallback VLM
ordinario mantuvo la reserva y publicó una salida de prueba por API
y SSE. La política visual detectó cero claims admisibles para la
entrada real. El plan de continuación se reconstruyó offline y
espera autorización del titular. El expediente real conserva el
estado y ranking CT2L E3.
[Diagnóstico, tiempos y plan](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure).

## 2026-12-01 — Única continuación CPU sobre la E3 archivada

El plan `259d4c1396cc` tuvo un lanzamiento, cero reintentos
y cero descargas. F5.3 CPU restringido produjo 404 tokens con EOS
en 319,499 s de generación. La guarda detuvo la operación por una
lectura RSS ausente tras el cierre del worker. El postflight
verificó la liberación de recursos. La salida archivada superó
el esquema nativo offline y falló la admisión literal.

La reproducción diagnóstica aplicó OSM neutro y
`no_admitted_visual_claim` con cero inferencias de Qwen3-VL.
Conservó el orden de los 50 candidatos. La sesión operativa
conserva el checkpoint E3, verificado por API, SSE y Chromium.
El diagnóstico CUDA histórico permanece indeterminado dentro de
las condiciones de rechazo documentadas.
[Expediente, métricas y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-ejecución-supervisada-del-plan-e3).

## 2026-12-01 — Comparación geométrica del agrupamiento final

El barrido comparó borde y vértice y límites de 50, 100 y 150 m
con H33, E3 y controles de Centro y Retiro. H33 y E3 no alcanzaron
el mínimo de cinco. El control de dos grupos obtuvo dos áreas
de 12.500 m² y Chromium verificó la capa, sus metadatos y las
diez celdas 2D y 3D en escritorio y móvil. Identificadores,
orden, puntuaciones y posiciones permanecieron idénticos.
El barrido usó cero inferencias y cero GT.
[Comparaciones y comprobación del visor](../fases/04_integracion_ia/DialogueVPR/README.md#docs-mvp_dialoguevpr-comparación-offline-y-verificación).


## 2026-12-01 — F5.3 v5 CUDA GB10 sobre E3

El alcance autorizado `47aa5926d757` produjo un lanzamiento en GB10
con checkpoint original, BF16, SDPA, `gb10_ats_static` y entorno
independiente. El preflight vivo fue conforme. El proceso generó
768 tokens de una entrada de 741 en 100,917214 s. Agotó el presupuesto
dentro de `r`, con EOS ausente, cero vetos, parser no aceptante y JSON
incompleto. El worker salió con código 1 y el terminal API fue
`POSTFLIGHT_FAILED`. OSM y VLM quedaron sin ejecutar.

MemoryGuard registró 115 muestras `OK`. El postflight acreditó
liberación física del worker, cgroup retirado, cero PID CUDA y
StageLease libre. Se preservaron los rankings E0–E3 y todos los
intentos anteriores. Cero reintentos y descargas.
[Diagnóstico, comparación CPU y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v5).


## 2026-12-01 — Auditoría de v5 y prueba de presupuesto F5.3 v6

Los 768 IDs CUDA v5 contienen 353 tokens de entidades, 406 de relaciones
y nueve de raíz. Se midieron 204 tokens de citas completas repetidas en
las relaciones. El sucesor pasó cinco controles con el tokenizer original
y LMFE, incluida la trayectoria E3 de 135 tokens con EOS y dos pruebas de
desbordamiento con cierre reservado. Pasaron 97 pruebas de regresión.
Se verificaron el entorno independiente y la caché estática con CUDA
oculta y cero inferencias. El plan `0ccf314a7ef1` fija 1.058 tokens de
entrada, máximo de 768 de salida y 1.826 posiciones KV. Sigue pendiente
de autorización para una operación GB10.
[Informe, métricas y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-contrato-v6-y-plan-cuda-sellado).

## 2026-12-01 — F5.3 v6 CUDA GB10 sobre E3

El alcance autorizado `0ccf314a7ef1` tuvo un lanzamiento con
el checkpoint original, GB10, BF16, SDPA, `gb10_ats_static`
y el Python independiente. Se midieron 1.058 tokens de entrada,
115 de salida incluido EOS, 17,873 s de generación y 58,213 s
de pared API. El parser admitió el cierre con `z="c"` y ambas
listas obligatorias. La expansión rechazó `t[0]` con
`unknown_reference` al referir la entidad 117 de una lista con
un elemento. Una revisión literal detectó además una negación
sin apoyo y un predicado `behind` sin base en el tramo.

El worker salió con código 1 y la API registró
`stopped/POSTFLIGHT_FAILED`. MemoryGuard registró 33 muestras
`OK`. El postflight acreditó cgroup retirado, PID 0, cero
procesos CUDA y liberación de StageLease. API y SSE coincidieron
con la persistencia. Se conservó la E3 archivada con sus 50
candidatos de reserva. Cero reintentos, descargas e inferencias
VLM. El cierre operativo y el cálculo de campaña siguen
condicionados por mediciones admitidas.
[Informe completo y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v6).

## 2026-12-01 — Cotejo offline de referencias y polaridad F5.3 v7

Se verificó un contrato que enumera las referencias según las filas
declaradas y acota las negaciones a sus tramos explícitos, con reserva
de presupuesto para negación, duda, JSON y EOS. LMFE vetó la extensión
del índice 1 a 117 con una sola entidad. La validación posterior rechazó
anclajes incorrectos incluso con IDs existentes. Se obtuvieron siete
testigos admitidos, 22 controles de rechazo de la gramática, 28 salidas
rechazadas en validación y 133 regresiones superadas. Cero cargas de
modelo, inferencias y descargas.

El alcance `7ec0645766c7` fija 1.021 tokens de entrada, 768 de salida
máxima, 1.789 de caché estática y watchdog de 480 s. El testigo E3
usa 135 tokens con EOS. La inferencia GB10 y el cierre de E3 están
pendientes de autorización. [Pruebas, comparación y alcance](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-referencias-declaradas-y-anclas-de-polaridad-f53-v7).

## 2026-12-01 — F5.3 CUDA v7 sobre E3

El alcance autorizado `7ec0645766c7` se consumió con un
lanzamiento GB10, Qwen3-8B original, BF16, SDPA,
`gb10_ats_static` y Python independiente. Se midieron 1.021
tokens de entrada, 43 de salida con EOS válido, 9,292 s de
generación y 50,622 s de pared API. El JSON cerró con `z="c"`.
La negación se ancló al tramo correcto sin diana y la expansión
registró `unresolved_negation`. El terminal API fue
`F53_EXPANSION_FAILED` y la admisión global quedó sin ejecutar.

MemoryGuard registró 26 muestras `OK`. Se cotejaron los
recibos de liberación, API, SSE y persistencia. Los rankings
históricos y la reserva E3 se conservaron. Cero reintentos,
descargas e inferencias VLM. Queda abierta la admisión
operativa de F5.3 sobre E3.
[Resultado, métricas y propuesta](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-resultado-de-la-calificación-cuda-v7).

## 2026-12-01 — Cotejo offline de filas autocontenidas F5.3

Se verificaron diez testigos con el tokenizer original y el decodificador
LMFE del Python independiente, veinte rechazos de expansión o admisión y
133 regresiones. La geometría ordinaria, las puntuaciones y el orden
coincidieron en dos reservas históricas. El testigo E3 ocupa 124 tokens
incluido EOS. Su plan fija entrada de 976 tokens, salida máxima de 768,
caché de 1.744 posiciones y watchdog de 480 s. Cero inferencias y
descargas. El alcance `68ffadd9ca9c` sigue sin consumir y el cierre E3
requiere una extracción operativa admitida.
[Pruebas, comparación y alcance](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-filas-autocontenidas-f53-verificadas-offline).

## 2026-12-01 — Filas autocontenidas F5.3 CUDA sobre E3

El alcance `68ffadd9ca9c` se consumió en un lanzamiento conforme
al preflight en GB10. El JSON y EOS fueron completos en 61
tokens, con 11,854 s de generación y 52,966 s de pared API.
La fila de negación y la de entidad etiquetaron el mismo tramo
literal como iglesia y puente. Se rechazó
`conflicting_entity_anchor` antes de la admisión semántica global.
La incertidumbre sobre árboles quedó citada de forma literal.

MemoryGuard registró 28 muestras `OK`. El postflight quedó fuera
de conformidad con salida 1 y acreditó la retirada del cgroup y
la liberación de CUDA y StageLease. API y SSE coincidieron con
el terminal histórico conservado de esta operación. Cero
reintentos, descargas e inferencias VLM. Las métricas se conservan
como medición de un intento rechazado.
[Informe y recibos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-resultado-en-gb10-con-filas-autocontenidas).

## 2026-12-01 — Comparación arquitectónica offline de F5.3

Se evaluaron 17 testimonios autorizados y se cotejaron resultados
contra diez testigos anotados. Las reglas estrictas reprodujeron
nueve grafos completos y 21 de 25 filas. El selector híbrido incluyó
la relación negada correcta para E3. La elección manual de ese
control dejó diez cláusulas pendientes. Coincidieron las puntuaciones
y el ranking en dos reproducciones OSM con evidencias puntuables
equivalentes. Cero descargas e inferencias nuevas. El cambio
metodológico y el cierre E3 siguen pendientes.
[Resultados y pruebas](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-revisión-arquitectónica-offline-de-f53).

## 2026-12-01 — Control de cobertura F5.3 híbrido condicionado

El candidato offline cotejó 17 testigos autorizados y 19 sintéticos.
Reprodujo las 25 filas anotadas, incluidas las cuatro ausentes de E3.
Hubo 20 admisiones deterministas, tres catálogos, 12 bloqueos y un
rechazo por el validador común. E3 quedó bloqueado por cinco tramos
abiertos. Se comprobaron camino y estanque bajo el tipo `other` y la
neutralidad del verificador cuando falta una restricción elegible.
Las reproducciones de OSM conservaron geometrías, puntuaciones,
Top-50, Top-10 y fallback para evidencias equivalentes. Tokenizer y
LMFE reales comprobaron los menús y la abstención sin cargar pesos.
Cero inferencias y descargas. El candidato queda pendiente de
calificación antes de activación.
[Resultados por caso, trazabilidad E3 y coste](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-f53-híbrido-condicionado-aprobado-para-validación-offline).

## 2026-12-01 — Admisión offline completa de E3 con F5.3 condicionado v2

Se revisaron las cinco cláusulas abiertas con reglas de contexto y
proyección al contrato vigente. E3 pasó la validación común, con
las cinco filas anotadas y tres filas adicionales comprobadas. La
ambigüedad de accesos conserva dos lecturas de igual proyección. La
ruta determinista cubre las doce cláusulas y deja cero
restricciones elegibles y cero afirmaciones visuales admitidas.

En 40 testigos hubo 22 admisiones deterministas, tres catálogos,
14 bloqueos y un rechazo común. Dos bloqueos previos se resolvieron.
Cuatro certificados indebidos de v1 quedaron bloqueados en los
controles nuevos. La reproducción de acceso con contención
equivalente conservó geometrías, puntuaciones, Top-50, Top-10 y
fallback. Cero inferencias y descargas. El alcance privado de
cierre quedó sellado y pendiente de autorización.
[Análisis y artefactos](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-cobertura-completa-offline-de-e3-con-f53-condicionado-v2).

## 2026-12-01 — Cierre operativo determinista de E3

La continuación única desde E3 terminó en `completed/MAX_ROUNDS`
y `valid_without_refinement`. F5.3 v2 admitió las doce cláusulas.
OSM y la política visual aplicaron sus fallbacks de neutralidad
sobre los mismos 50 candidatos. Se verificaron Top-10 y cero
agrupamientos, API, SSE en vivo y replay, persistencia y Chromium
con MapLibre en escritorio y móvil. Cero inferencias, descargas
y reintentos.

La extracción tomó 3,120 ms y la validación común 6,710 ms.
Se midieron 20,121 s hasta verificar API y SSE y 24,643 s hasta
el cierre de los servicios privados. MemoryGuard registró tres
muestras `OK`. El postflight acreditó salida 0, cgroup retirado
y StageLease libre. Se cotejó la custodia del recorrido histórico.
[Informe, métricas e inventario](../fases/05_experimentos/Extractor_Evidencias/README.md#docs-f53_e3_operational_closure).

## 2026-12-01 — Preparación offline de la equivalencia CT2L independiente

Se instaló un venv AArch64 por ruedas locales y contenido de instalación
auditado. `pip check` y los orígenes de importación pasaron. El catálogo
Centro–Retiro, la matriz FP32 de `1671 × 768`, el checkpoint y la tokenización
E3 conservaron sus identidades. El cotejo de control reprodujo exactamente
los 1.671 scores archivados y rechazó una perturbación de una puntuación.
El bootstrap DQ56 verificó su aislamiento CPU. Cero inferencias, cargas de
modelo y descargas. La prueba real queda pendiente de autorización expresa.
[Evidencia, criterios y alcance](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification).

## 2026-12-01 — Intento autorizado CT2L independiente en GB10 FP32

Un arranque con preflight vivo conforme terminó en `STOPPED_MEMORY`.
MemoryGuard DQ56 pasó de `WARNING` a `STOP` por PSI global repetido
en dos muestras separadas por 1,032 s. PSI y eventos locales en cero.
Se observaron 30,018 s de pared y 940,42 MiB de pico en el cgroup.
Sin salida persistida de runtime, tensor o ranking. El postflight
confirmó SIGTERM sin OOM, cgroup retirado, cero procesos CUDA restantes
y StageLease libre. 8080 respondió 200 antes y después. Cero reintentos,
respaldo CPU y descargas. Se mantuvo el SHA-256 del alcance y se archivó
el diagnóstico a partir de los recibos. [Tiempos, telemetría y límites](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-resultado-del-lanzamiento-autorizado).

## 2026-12-01 — Pruebas offline del diario CT2L por fase

El replay de 12 muestras reprodujo el veto DQ56. La prueba offline
ejercitó el cierre normal, ocho interrupciones de procesos sintéticos,
la recuperación de una cola parcial y el rechazo de daño e identidad
divergente. El terminal comprobó tres casos sintéticos de publicación.
Un cotejo FP32 de 1.671 filas sintéticas conservó exactamente los
scores y el orden con empates. La observación pasiva registró 61
muestras en 60,034 s con deltas de PSI, reclaim, swap y OOM en cero.
Cero cargas de modelo, inferencias y descargas. El alcance sucesor
está verificado y pendiente de autorización singular.
[Pruebas, diagnóstico y SHA-256](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-alcance-sucesor-con-trazas-por-fase).

## 2026-12-01 — CT2L GB10 instrumentado y auditoría offline Qwen ATS

Un worker realizó una carga y una codificación en GB10 FP32 con
el venv independiente. Se cotejaron las 1.671 similitudes con error
absoluto máximo `1,5731 × 10⁻⁴`, medio `3,0865 × 10⁻⁵` y 405 inversiones.
Se archivó el vector textual nuevo y el cotejo determinista offline
reprodujo sus cosenos exactamente. El terminal `STOPPED_MEMORY` dejó
la salida diagnóstica inadmitida pese al cierre del proceso con código 0.
Se acreditó la liberación. La pared aislada fue 30,020 s y la codificación
CUDA 293,768 ms. Se verificaron los cuatro recibos CUDA históricos de
Qwen textual en DQ56 y se reconstruyeron offline sus propuestas, planes
del puerto y longitudes de tokenización. Esta segunda tarea cargó solo
el tokenizer y tuvo cero inferencias de Qwen.
[Trazas, métricas e inventario](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-resultado-del-lanzamiento-trazado-en-gb10).

## 2026-12-01 — Cotejo de CT2L, memoria unificada y dos montajes Qwen

Se leyó el contenedor exacto de CT2L histórico detenido. Se acreditó
su override de TF32 de cuBLAS y la diferencia de builds de PyTorch,
CUDA y cuBLAS frente al independiente. CLIP, BPE, pesos, cargador
y entradas coinciden por evidencia de custodia. La configuración
identifica un contraste concreto y la causa sigue por aislar.
El fallback neutro E3 conservó Top-10 y miembros de Top-50,
intercambió los pares 16/17 y 43/44, y cambió 48 scores
combinados. La diferencia máxima fue 0,0021494894.

El reclaim global se observó en el intervalo que cruza la salida
0 y produjo `missing_live_confirmation` con el cgroup retirado.
El autor del evento queda indeterminado. Hubo 31 muestras
posteriores con cero reclaim directo adicional, swap I/O, OOM
y procesos CUDA compute observados.

Se cotejaron los montajes FastAPI ordinario y factorial de Qwen ATS
con los cuatro recibos CUDA E0–E3 de DQ56. E0 y E2 requieren sus
revisiones históricas, E1 y E3 pasan la puerta general. El manifiesto
factorial ahora vincula el entorno Qwen por ruta y SHA-256. Los
recibos de DQ-Pilot Q1–Q3 vinculan DQ56, mientras que el control
VLM conjunto H33 conserva su cierre histórico. Pasaron 62 pruebas.
Hubo cero inferencias, descargas y filas factoriales nuevas.
[Resultados por caso y alcance propuesto](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-diagnóstico-offline-de-la-divergencia-y-continuidad-de-modelos).

## 2026-12-01 — Alcance ejecutable TF32 y montajes DQ-Pilot y VLM

Se verificaron los activos y guardas del control CT2L previo.
Cuatro sondas CPU midieron los getters `highest` y `high`
y sus relaciones con los overrides. El comando simulado conservó
los parámetros fuera del permiso TF32 y la ruta del worker.
El lanzamiento sin autorización se rechazó antes de crear estado.
El alcance sucesor quedó pendiente de autorización sobre
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.

Ocho controles de admisión estudiaron modalidad, negación y
referentes. En FastAPI ordinario y factorial se prepararon tres
peticiones DQ-Pilot y el paquete visual independiente de cuatro
vistas de H33. Se revalidaron las preguntas y los 16 veredictos
históricos. Q3 reproduce la petición v5 y Q1–Q2 cambian a v3 por
defecto. La sensibilidad H33 se estimó con márgenes archivados y
evidencia activa fija. Pasaron 47 pruebas. Cero inferencias y
descargas. [Recibos e informe](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-alcance-ejecutable-tf32-y-continuidad-offline-de-dq56).

## 2026-12-01 — Contraste TF32 admitido y cotejos offline DQ56

Se ejecutó una carga y una codificación supervisadas de CT2L
en GB10 FP32 con permiso TF32 de cuBLAS, sobre el alcance
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`.
Las 1.671 similitudes fueron exactas en FP32 y el orden histórico
coincidió completo. El perfil desactivado conserva 405 inversiones
y un error máximo de `1,5731156 × 10⁻⁴`. El terminal DQ56
`SUCCEEDED` admitió la publicación con traza completa y liberación.
El intervalo entre recibos de autorización y fases fue 28,258 s.
El recibo acredita el permiso TF32 y deja indeterminado su uso por
kernels. El embedding histórico original sigue sin archivo.

Se cotejaron offline las proposiciones de E0–E3. Se resolvieron
las dos construcciones lingüísticas que activaron los marcadores
léxicos de E0 y E2, con cobertura todavía parcial del expediente
y del historial. Los dos montajes probaron peticiones completas
idénticas para el candidato DQ-Pilot v2/v4/v5. Pasaron 105 pruebas.
Hubo cero reintentos de CT2L, respaldo CPU, descargas, inferencias
de otros modelos y filas factoriales nuevas.
[Resultados y custodia](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-resultado-del-contraste-tf32-autorizado).

## 2026-12-01 — Revisión offline de latencia, cobertura y procedencia

Se cotejó el SHA-256 de la matriz visual con copia y vista de
buffer sobre los mismos 1.671 × 768 valores FP32. Los 23 pares
reprodujeron la huella y se confirmó el orden. Se conservaron
los tiempos originales de CT2L y el alcance calificado.

La reconstrucción Qwen por proposiciones obtuvo 12, 17, 22 y 25
hechos activos de E0 a E3. Las peticiones archivadas del
frontend y factorial produjeron recibos idénticos. Se
comprobaron adiciones, corrección con contenido colateral,
rechazo y reanudación. Los tres recibos DQ-Pilot confirmaron
procedencia, perfil, paneles y liberación. Los planes VLM
reprodujeron 167 activos por montaje y conservaron los 16
veredictos históricos de H33. Pasaron 156 pruebas, con cero
cargas de modelos, inferencias y descargas.
[Evidencias](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-comparador-de-historial-y-preparación-de-calificaciones).

## 2026-12-01 — Preparación offline de dos escenas nuevas de desarrollo

Se sellaron dos escenas fotográficas en el catálogo de 1.671 candidatos.
Se verificaron 99 archivos, 64 JPEG Mapillary, cuatro controles de lectura
por rol, siete decisiones de admisión con referencias separadas y 54
regresiones localizadas. El control geométrico del caché seleccionó tres
vistas con el filtro activo y cero descargas. Centro cubre cinco
proposiciones de origen y tiene un plan nativo E0. Retiro conserva dos
cláusulas fuera de cobertura, con el veto reproducido por una traducción
fiel de control. El observador automático pasó la comprobación de
contrato con backend simulado. Cero cargas de modelo, inferencias y
lanzamientos reales. El alcance E0 Centro sigue condicionado a custodia
efectiva, preflight y autorización singular.
[Escenas y alcances](ESCENAS_DESARROLLO_CALIFICACION.md).

## 2026-12-02 — Único lanzamiento F5.3 condicionado v2

El alcance `5ec14ca284bd` pasó preflight vivo y medió un solo
lanzamiento GB10 BF16 SDPA. 215 tokens y 238 posiciones de caché
estática. DQ56 registró `STOPPED_MEMORY / host_psi_high` a 0,964 s
de la marca de prefill, con 0,18 % global, +7.210 µs locales y +136
páginas de reclaim directo global. Sin selección ni calificación
semántica observable. Ambas guardas registraron 15 OK y un STOP en
replay del mismo monitor. La reconciliación acreditó cgroup retirado,
CUDA sin procesos y StageLease libre. Un lanzamiento, cero intentos
adicionales, descargas y respaldo CPU.
[Resultado y evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#calificación-f53-del-2-de-diciembre-de-2026).

## 2026-12-02 — Sucesor Qwen E0 textual y controles offline

El alcance `a2400b998fe0` conservó el caso sintético, los 456 tokens y
el puerto GB10 BF16 SDPA. La ventana pasiva de 31 muestras y los
preflights pasaron. El único worker produjo 33 tokens y EOS, con
7,729 s de generación, terminal `SUCCEEDED` y liberación verificada.
Las 22 muestras DQ56 coinciden con el replay en sombra. V1 admitió
la salida y el cotejo independiente señaló la relación añadida
entre el puente y los dos arcos. Se conservó la salida cruda y se
probó la candidata offline con casos independientes. Hubo un
lanzamiento, cero reintentos, descargas o fallback a CPU.
[Evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado).

La comparación por fase de los dos vetos y el sucesor se contrastó
con los controles ATS históricos. F5.3 condicionado v2 quedó
preparado en una identidad sucesora con la misma entrada, menú y
referencia. La trayectoria ordinaria y 64 JPEG volvieron a pasar
el cotejo offline. F5.3, DialogueVPR, VLM y Atlas siguieron en
preparación, con cero inferencias adicionales.
[Diagnóstico de GB10](MEMORYGUARD_GB10_AUDIT.md#contraste-de-los-dos-vetos-y-el-sucesor-ordinario).

## 2026-12-02 — Sucesor F5.3 y fidelidad textual offline

El sucesor `6413d6fdc12a` superó una ventana pasiva de 31 muestras y
dos preflights. Ejecutó una vez el selector GB10 BF16 SDPA con 215
tokens y caché de 238. La salida `{"p32":"?"}` empleó 11 tokens y
EOS. DQ56 dio 22 OK y la liberación se acreditó. La anotación
esperaba `2`. La expansión quedó con cobertura incompleta y se
bloqueó antes del validador común. El control offline con `2` pasó
el validador. Cero reintentos, descargas y respaldo CPU.
[Resultado y latencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).

Se preparó un prompt general de fidelidad de Qwen y un comparador
offline compartido. En 23 controles sintéticos distintos del caso de
diseño, v3 admitió 10 de 12 paráfrasis fieles, retuvo la ambigüedad y
rechazó las 10 traducciones incorrectas. Pasaron 112 pruebas, con las
86 previas incluidas. Dos E0 independientes quedaron sellados para
autorización futura y con referencias separadas de las entradas.
Cero inferencias Qwen, DialogueVPR, VLM y Atlas.
[Controles y sucesor](VALIDACION_FUNCIONAL_ORDINARIA.md#alcance-sucesor-qwen-para-casos-independientes).

## 2026-12-02 — Dos Qwen E0 sellados y replay del selector F5.3

Dos lanzamientos Qwen3-8B original en GB10 BF16 SDPA con alcance
`705c9446a1e79c6ea15bb712e3490b5f61cc759634f2a8528d62136dbcf9ede8`.
La ejecución fue secuencial con dos ventanas limpias de 31 muestras,
preflights y postflights conformes. Hubo 393/153 y 400/161 tokens de
entrada y salida, respectivamente, con EOS en ambas propuestas. DQ56
dio 35 y 36 `OK`, con replay en sombra concordante. La lectura de
liberación acreditó PID 0, cgroup retirado, cero procesos CUDA y
StageLease libre antes del segundo lanzamiento y al cierre. El contrato
común rechazó ambos objetos JSON. El cotejo con las referencias previas
identificó falta de visibilidad directa del pabellón y pérdida de
precisión referencial del muro. Hubo dos inferencias, cero reintentos,
cero fallback CPU y cero descargas. Se registraron resultados y
latencias por caso.
[Evidencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-qwen-en-los-dos-casos-independientes).

El replay del F5.3 histórico comprobó que la anotación `2` es la lectura
mejor respaldada. Su unicidad queda abierta. El validador común admitió
offline `1` y `2` y bloqueó por cobertura con `?`. El candidato mantiene
las alternativas y el esquema y añade instrucciones generales. Se
reprodujeron LMFE, tokens y caché del alcance nuevo con CUDA oculta.
La prueba conjunta de selectores y comparador pasó 253 pruebas. El
comparador v4 conservó 10/10 rechazos y elevó a 12/12 la admisión de
traducciones fieles en los 23 controles. Cero nuevas inferencias
F5.3, DialogueVPR y VLM durante esta preparación.
[Auditoría y alcance F5.3](VALIDACION_FUNCIONAL_ORDINARIA.md#auditoría-de-la-abstención-f53-y-alcance-candidato).

### 2026-12-02 — Dos controles reales del selector híbrido F5.3

El titular autorizó dos lanzamientos secuenciales sobre el alcance
`89e424b1c833be70b4457dddd28440fcc9afe1cba7dd9738de2d841b02f93dcc`.
Se verificaron los sellos, las rutas de módulos y los 51 activos de
cada plan. Qwen3-8B original ejecutó el selector en GB10 BF16 SDPA con
LMFE, caché estática, StageLease, MemoryGuard DQ56 v4 y watchdog de 480 s.
Las dos ventanas de 31 muestras dieron `pass_clean` y los dos terminales
dieron `SUCCEEDED` con EOS 151645 y liberación verificada.

| Control de desarrollo | Entrada / salida | Generación | Resultado |
| --- | ---: | ---: | --- |
| Referente único | 304 / 12 tokens | 5,89 s | `{"p30":"1"}`, estación. Admisión común con negación e incertidumbre conservadas. |
| Dos antecedentes compatibles | 336 / 11 tokens | 6,07 s | `{"p29":"?"}`, abstención y cero decisiones. |

DQ56 registró 22 OK y un aviso PSI aislado en el primer caso y 23 OK en
el segundo. Cero reintentos, descargas, fallback a CPU o llamadas OSM.
Los dos controles acreditan selección y abstención en desarrollo
sintético. Recibo y enlaces por caso (evidencia local).

### 2026-12-02 — Resultado real Qwen E0 con gramática restringida

El alcance autorizado `cd1563d6193db8129bd33d755b263079ff461fe395b388b79382c1a2a1a76713`
consumió dos lanzamientos secuenciales en GB10 BF16 SDPA con cgroup
de 32 GiB, watchdog de 240 s, entorno independiente y DQ56 v4.
Pasaron las ventanas, preflights y postflights. Los dos workers
terminaron en `SUCCEEDED` y liberaron cgroup, CUDA y StageLease.
El array E0 y EOS 151645 se acreditaron en 2/2. El criterio
semántico se cumplió en 0/2. `tower-wall` produjo `springs` por
`fountains` y `door-bench` produjo `bank` por `bench`.
V4 devolvió `UNVERIFIED` en los dos casos. Hubo 29 y 28 decisiones
DQ56 `OK`, cero reintentos y cero fallback a CPU.
[Cotejo y latencias](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-los-dos-controles-qwen-e0-restringidos).

### 2026-12-02 — Desambiguación contextual de Qwen y replay de DialogueVPR

Se leyeron los literales y las dos salidas crudas de la calificación
E0 restringida. El comparador v4 retuvo ambos casos como `UNVERIFIED`.
El cotejo contextual detectó `fuentes` sin tipo y `banco` sin función
explícita, y clasificó ambas como ambigüedad léxica. Las anotaciones
históricas y sus recibos conservan su veredicto. Cero inferencias nuevas.

Dos fuentes sintéticas nuevas ligan 729 y 736 tokens de entrada y
hasta 256 de salida por caso. El tokenizer con CUDA oculta reprodujo
los IDs, dio EOS para las dos referencias y vetó nueve formas
inválidas por caso. El comparador v4 con léxico contextual admitió
ambas referencias. Pasaron 182 pruebas de contrato, fidelidad y
coordinación, con un piloto histórico archivado omitido, y otras 26
pruebas de Flexible con el montaje Q3 v5. El alcance Qwen queda
pendiente de autorización expresa sobre
`02de0cbca4d4e3d8ca9347dec14425e3c69d3a1d49e2185cb815cecd0077e26f`.
[Auditoría, política y presupuesto](VALIDACION_FUNCIONAL_ORDINARIA.md#desambiguación-cartográfica-y-última-comprobación-individual-de-qwen).

### 2026-12-02 — Resultado de los dos Qwen E0 contextuales autorizados

Dos lanzamientos consumidos del sello
`02de0cbca4d4e3d8ca9347dec14425e3c69d3a1d49e2185cb815cecd0077e26f`.
La ejecución fue secuencial con dos ventanas `pass_clean`, doble
preflight y liberación verificada de ambos intentos. El jardín
terminó `STOPPED_MEMORY` tras el primer token por PSI global, sin
salida completa. La plaza terminó `SUCCEEDED`, 736/70 tokens, EOS
151645 y array admitido. DQ56 registró 18 OK, un aviso y un STOP
en el jardín, y 30 OK en la plaza. V4 contextual devolvió
`UNVERIFIED`. El cotejo independiente acreditó pérdida de la
especificidad de sucursal y sustitución del paso de peatones por
un camino peatonal. El alcance dio 0/2 pases completos. Cero
reintentos, fallback a CPU, descargas e inferencias fuera del alcance.
[Salidas, latencias y liberación](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-la-validación-final-de-qwen-contextual).

### 2026-12-02 — Replay del componente textual sin generación

Se leyeron los tres recibos sellados de torre, puerta y plaza. El
normalizador se abstuvo en los dos ambiguos. En la plaza, ligó una
corrección de sucursal y dos de cruce a las cláusulas del literal. V4
contextual admitió el conjunto normalizado. El replay no cambia el
veredicto de la salida cruda. La plaza midió 1,21 ms de mediana CPU
y 1,22 ms p95 sobre 300 repeticiones. Pasaron 206 pruebas y ocho
controles de EOS Flexible con tokenizer local. La trayectoria
condicionada cotejó 18 ranuras y 11 llamadas máximas. La prueba E0
de referencia quedó `UNVERIFIED` por cobertura. Cero inferencias,
CT2L, descargas o cambios administrativos.
[Informe y metodología](VALIDACION_FUNCIONAL_ORDINARIA.md#normalización-léxica-y-cierre-del-componente-textual).

### 2026-12-02 — Cotejo de cobertura y coordinador E0–E3 offline

El literal E0 de 458 tokens y su traducción fiel de control pasaron
el cotejo ampliado en dos proposiciones, con cero cambios léxicos.
Los controles independientes emplearon otros referentes y variaron
superficie, soporte, orientación, negación, visibilidad e
incertidumbre. Las pruebas del coordinador verificaron la
normalización localizada, la rectificación y el turno redundante
en Flexible. Los vetos y un reinicio después de persistir el
terminal comprobaron la secuencia y la recuperación. Ocho controles
de EOS pasaron con tokenizer local y CUDA oculta. La reconstrucción
aislada del plan E0 coincidió en los dos puntos de entrada Qwen.
Pasaron 263 pruebas focalizadas. Cero inferencias, descargas y
cambios administrativos.
[Manifiesto y resultados](VALIDACION_FUNCIONAL_ORDINARIA.md#alcance-sucesor-de-dialoguevpr-con-admisión-contextual).

### 2026-12-02 — Materialización ordinaria bajo custodia local

Se vincularon los tres perfiles nativos con montajes por operación.
Las sondas efectivas inspeccionaron los dispositivos GB10 y DQ56 sin
inicializar CUDA. CT2L reconstruyó un paquete a partir de una consulta
de control ya admitida. DQ-Pilot reconstruyó el paquete Q1 v2 con
procesador independiente y un panel adaptativo de nueve vistas, con
una vacante intermedia. Estos paquetes de comprobación quedaron sin
permiso y sin despachar. Se cotejaron los 64 JPEG del inventario
público cerrado mediante exclusión por identidad y huella perceptual.
El manifiesto efectivo autoriza una futura trayectoria humana completa
tras recibir permiso explícito. Cero inferencias y cambios administrativos.
[Manifiesto](VALIDACION_FUNCIONAL_ORDINARIA.md#sesión-humana-de-dialoguevpr-preparada-para-autorización).

### 2026-12-02 — Lanzamiento real Qwen E0 en DialogueVPR ordinario

La sesión `ID_LOCAL` consumió el
despacho GB10 de E0 del sello
`86d34da78759bcb2b7b7c39dd3d70b45f694baf0bb69642f84883dd393b4badc`.
Qwen3-8B verificó el checkpoint y falló al importar el modelo.
Resultado `FAILED`, liberación verificada, cero reintentos y cero
inferencias completadas. El despacho y su supervisión duraron
40,17 s. La importación aislada en CPU confirmó el fallo de
TorchDynamo al resolver el UID 0 y pasó con una caché privada
explícita. La fidelidad textual E0 y la trayectoria integrada
quedan pendientes. [Recibos, latencias y diagnóstico](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-la-trayectoria-ordinaria-autorizada).

### 2026-12-02 — Sondas de importación del sucesor DialogueVPR

Qwen, CT2L y DQ-Pilot superaron las importaciones seleccionadas en
sus montajes aislados, con caché privada `0700` y CUDA sin inicializar.
La reutilización de la autorización anterior se rechazó. El plan E0
sucesor conservó la misma entrada y reconstruyó el puerto real en
un expediente temporal con un identificador de operación nuevo.
Cero pesos en las sondas de importación y cero inferencias.
[Recibos y sello](VALIDACION_FUNCIONAL_ORDINARIA.md#alcance-sucesor-técnico-ejecutable).

### 2026-12-02 — E0 del sucesor detenido en la inicialización de CUDA

La ejecución consumió un único lanzamiento del sucesor. Qwen
importó el modelo y verificó el checkpoint. La inicialización
de CUDA devolvió el error 304 antes de generar texto.
`FAILED`, admisión `not_evaluated`, 43,15 s de sesión y
liberación completa acreditada. Cero reintentos.
[Resultado y recibos](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-sucesor-en-gb10).

### 2026-12-02 — Reproducción supervisada de CUDA 304 sin modelos

Una inicialización CUDA bajo el montaje candidato devolvió 304 en
`cudaGetDeviceCount`. Se comprobaron los seis binds de solo
lectura y la carga de las mismas rutas de driver que en Qwen
histórico. Cero pesos, tokens y reintentos. La liberación de
cgroup, PID y StageLease quedó acreditada.
[Recibo y comparación](VALIDACION_FUNCIONAL_ORDINARIA.md#sonda-única-del-driver-bajo-montaje).

### 2026-12-02 — DQ56 histórico con custodia local de prueba

Una unidad de usuario ejecutó el bootstrap sellado de DQ56 con namespace
PID, `procfs` propio y Landlock ABI 7. Las pruebas de archivo denegaron los
seis canarios privados y sus accesos alternativos comprobados. El proceso
canario exterior permaneció intacto tras cinco controles. La entrada,
la escritura dentro de la salida, el `exec` y la retirada del cgroup
quedaron acreditados. El StageLease temporal excluyó al cooperante y el
canario que lo omitió pudo avanzar. La exclusividad real de GB10 sigue
pendiente. Cero inferencias y aperturas de dispositivos GPU.
[Comprobación y límites](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-de-custodia-y-exclusión-con-fixtures-cpu).

### 2026-12-02 — Enlace de PID DQ56 propio en CPU

Una unidad temporal con DQ56 histórico y namespace PID ligó el PID 1 del
worker a su PID exterior, invocación y cgroup propios. El gate rechazó
una invocación y una operación divergentes. Se retiró el cgroup. Los
manifiestos candidatos verificaron sus vínculos y quedaron bloqueados
antes de importar PyTorch. Cero inicializaciones CUDA e inferencias.
[Candidatos y evidencia](VALIDACION_FUNCIONAL_ORDINARIA.md#preparación-durante-la-reserva-gb10).

### 2026-12-02 — CUDA recuperado con DQ56, Landlock y PID privado

Se reconciliaron dos intentos anteriores a CUDA. El primero se detuvo
al leer el enlace canónico de StageLease con un validador para archivos
sin enlaces. El segundo llegó a su unidad y agotó la longitud admitida
por la prueba de socket Unix del bootstrap. Después se corrigió la
enumeración de directorios del intérprete con permisos de listado
para los paquetes sellados. La importación se verificó en CPU sin nodos
NVIDIA con la política de lectura intacta.

La primera inicialización bajo las barreras devolvió 304 en 0,93 ms.
Una segunda operación, con `strace` como padre de nuestra unidad, localizó
`EACCES` en la apertura para escritura de `/proc/self/task/<tid>/comm`.
En el contraste con escritura restringida al grupo de hilos propios
del PID 1, se observó la apertura conforme y la inicialización de la
NVIDIA GB10, capacidad 12.1, PyTorch 2.11.0+cu130 y CUDA 13.0. La llamada
instrumentada tardó 198,18 ms. El cgroup llegó a 298,79 MiB muestreados.
Hubo siete muestras `OK`, cero contextos NVML en preflight y postflight,
cgroup retirado y StageLease libre. Cada alcance tuvo una inicialización
como máximo, cero pesos, tokens, descargas y reintentos.
Recibo final (evidencia local) ·
Traza del fallo (evidencia local) ·
Traza del contraste (evidencia local).

### 2026-12-02 — E0 ordinario tras la recuperación y selección Mapillary en CPU

El primer montaje con escritura en los hilos propios llegó al driver y
devolvió `No CUDA GPUs are available`. El sucesor incorporó los indicadores
de módulos y topología que leyó la sonda exitosa. Qwen llegó al EOS en
GB10. MemoryGuard vetó la publicación con `host_psi_stall_repeated`.
Se acreditó la liberación. [Alcance, tiempos y resultado](VALIDACION_FUNCIONAL_ORDINARIA.md#e0-en-gb10-con-el-montaje-corregido).

La adquisición Mapillary reutiliza las opciones geométricas y los conteos de
rechazo calculados antes de consultar el proveedor cuando el inventario no
crece. Un ensayo CPU con 64 registros de desarrollo, 10 candidatos y 240
pares intercalados midió 1,4432 frente a 0,7275 ms de mediana y 1,4518
frente a 0,7321 ms de p95. Coincidieron opciones, intentos y diagnósticos.
Tres controles de páginas simuladas cubrieron una página vacía, una identidad
nueva y una repetida. La medición excluye descargas y lectura de JPEG.
[Implementación](../src/tfg_phase0/interactive_mapillary.py).

### 2026-12-02 — Qwen E0 conforme y veto del ranking CT2L

El alcance `2ebf2511dc56a42195af4864bbd06cf8df975ff721643aaeb3acc082097920a7`
superó 31 muestras pasivas en 60,00 s. Qwen terminó `SUCCEEDED`
con 32 muestras `OK`, EOS y liberación verificada. La salida coincide
byte a byte con la muestra diagnóstica previa. La reconciliación recuperó
el terminal nuevo y publicado, y reprodujo su admisión y la auditoría CLIP
desde el checkpoint. Consumió cero lanzamientos adicionales de Qwen.
Ventana (evidencia local) ·
Reconciliación (evidencia local).

CT2L completó una carga y un forward FP32 con permiso TF32 en GB10.
El registro interno midió 8,667 s de pared. MemoryGuard vetó la
publicación con `cgroup_memory_pressure`. En la muestra del veto se
registraron 2.117 μs de PSI local `some/full`, 1.896/1.865 μs de PSI
global y 1.034 páginas de reclaim directo global. Los contadores
locales de reclaim, swap I/O y OOM quedaron estables. El mínimo
muestreado del host fue de 87,83 GiB disponibles y el pico de cgroup
fue de 1.082 MiB muestreados. El cgroup se retiró y StageLease quedó
libre. El ranking sigue bajo custodia. El presupuesto consumió dos
operaciones de 18 y dos lanzamientos de 11. Q1 quedó sin generar.
Recibo CT2L (evidencia local).

## 2026-12-02 — Contraste CPU y GB10 y recuperación de CT2L E0

El contraste de CPU fijó una sola carga y codificación, FP32 con cuatro hilos,
240 s de watchdog, 24 GiB de cgroup, cero swap de la unidad y cero reintentos.
Reutilizó la consulta E3 de desarrollo, las 1.671 filas, los pesos y las
tolerancias del control acreditado GB10. CUDA quedó sin inicializar y las
nueve muestras de MemoryGuard fueron `OK`. El worker verificó la carga mapeada
en 0,039 s y midió 0,165 s de codificación. La decisión llegó 24,02 s después
del registro de autorización y confirmó la liberación.

| Caso y dispositivo CT2L | Intentos | Admitidos | Tiempo medio y mediana desde el intento hasta la decisión | Pico muestreado del cgroup | Resultado |
|---|---:|---:|---:|---:|---|
| E3 de referencia, GB10 FP32 con permiso TF32 | 1 histórico | 1 | 19,88 s | 953 MiB | 1.671 cosenos FP32 y orden exactos |
| Mismo E3, CPU FP32 | 1 | 0 | 15,69 s | 432 MiB | Fallo de equivalencia, con memoria conforme |
| E0 ordinario, GB10 FP32 con permiso TF32 | 2, uno histórico y un reintento | 0 | 18,40 s, intervalo 18,39–18,42 s | 1.082 y 868 MiB | Dos `STOPPED_MEMORY` |

CPU mantuvo Top-1, Top-10 ordenado y la membresía de Top-50. El orden de
Top-50 cambió. Hubo 404 inversiones globales y desplazamiento máximo de cinco
posiciones. El error absoluto máximo fue 1,573 × 10⁻⁴ frente al límite de
3 × 10⁻⁶. El medio fue 3,085 × 10⁻⁵ frente al límite de 5 × 10⁻⁷.
El terminal fue `FAILED / equivalence_criteria_not_met`. La muestra de un
intento por perfil E3 carece de estimación de variabilidad. Los tiempos son de
CT2L supervisado, con cero intervención dentro de la inferencia.
Autorización de desarrollo y presupuesto (evidencia local) ·
Cotejo (evidencia local) ·
Terminal CPU (evidencia local).

El reintento GB10 abrió un expediente propio y conservó la misma consulta
admitida y el terminal fallido anterior. Ejecutó CT2L una vez y Qwen cero
veces. DQ56 detectó un aviso por 984 μs de PSI global, seguido de una muestra
con cgroup retirado y confirmación pendiente. Registró
`cgroup_telemetry_unavailable`. El proceso cerró con código cero, la liberación
quedó verificada y el ranking permaneció inadmitido. Volver a abrir el
expediente devolvió el mismo estado con un único intento registrado. No hubo
Q1 ni una trayectoria completa. El perfil operativo, la repetibilidad y la
validación con workers reales de las ocho variantes siguen pendientes.
Recuperación (evidencia local) ·
Terminal GB10 (evidencia local).

Pasaron 50 regresiones de custodia, diálogo y CT2L, cinco subpruebas y
32 del factorial, el observador y refinamiento. El punto de entrada separado
de CPU reprodujo offline la verificación de pesos, galería y tokenizer con
cero inferencias. Se archivaron las fuentes exactas del contraste real. La
campaña definitiva quedó pendiente.

## 2026-12-02 — Estudio acotado CPU–GB10

El [presupuesto previo](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-estudio_experimental_cpu_gb10) limita los
escalones, las cargas, las inferencias y las recuperaciones. Se excluyeron
GT y corpus definitivo. La selección parcial conservó el E0 admitido.

- **CT2L CPU FP32.** El intento inicial terminó antes de cargar por la
  ruta del paquete Pydantic en el montaje. El único reintento conservó
  DQ56, StageLease, 24 GiB, `MemorySwapMax=0` y la vista sin nodos CUDA.
  Una carga y un forward produjeron un ranking verificable de 1.671 filas
  en 5,999 s de worker, con pico muestreado de 398,56 MiB y nueve muestras
  conformes. El cotejo E3 encontró dos inversiones y cuatro puestos
  cambiados dentro de Top-50, con composición idéntica y delta máximo
  Min-Max de 0,002151. Resultado CPU (evidencia local).
- **DialogueVPR.** El panel cerrado ofreció 3/10 candidatos. La
  adquisición autorizada de siete vistas y 736.040 bytes completó 10/10.
  DQ-Pilot detuvo dos arranques antes de cargar pesos: faltaba un schema
  en la vista y el preparador local consignó cuatro imágenes en lugar
  de diez. Ambos liberaron el cgroup y StageLease. El preparador
  correspondiente al runtime reprodujo offline la autorización de diez
  vistas. Q1 y el handoff quedaron pendientes con el presupuesto Q1
  consumido. [Resultados y recibos](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-continuación-real-del-e0-y-bloqueo-de-q1).
- **Residencia Qwen/F5.3.** El primer arranque falló por divergencia en
  los activos del plan de texto antes de cargar. El único reintento
  reprodujo ambas salidas de referencia con un mapeo de 15,26 GiB, una
  instancia, dos inferencias, una caché F5.3 vacía por petición y 37
  muestras DQ56 `OK`. El cgroup llegó a 1.721,05 MiB muestreados, con
  87,58 GiB disponibles como mínimo. F5.3 midió TTFT de 0,154 s frente
  a 4,583 s en el control aislado equivalente. Se retiró el cgroup y
  se liberó StageLease. Terminal conjunto (evidencia local).

Pasaron 21 pruebas focalizadas del presupuesto de trayectoria, panel y
entorno CT2L. La [tabla de configuraciones](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-decisión-provisional-por-configuración)
mantiene la híbrida como candidata de desarrollo. El número de modelos
distintos que admite la residencia sigue indeterminado. Faltan una
trayectoria completa real, sus tres repeticiones y los hitos condicionados
del frontend, Atlas y la campaña.

## 2026-12-03 — Q1 v6 y continuación híbrida H33

- DQ-Pilot generó dos Q1 con el mismo panel sellado, primero en GB10 tras
  60 s de estabilidad y después en CPU tras el veto con liberación
  verificada. Se mantuvieron E0 y CT2L CPU. Codex verificó la propiedad
  física pendiente y rechazó la forma impersonal según el criterio
  sellado de segunda persona. El checkpoint sigue en E0 y las plazas
  de Q2 y Q3 permanecen condicionadas. [Cómputo y veredicto](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-ejecución-sellada-de-q1-v6).
- H33 reutilizó el E0 GB10 y completó una recuperación CT2L CPU de 1.671
  candidatos. El perfil condicionado de F5.3 activó el fallback OSM y los
  dos brazos visuales reutilizaron los veredictos exactos de cuatro vistas.
  La API y Chromium reabrieron las cuatro variantes con SSE. Los recibos
  separan la inferencia nueva, la continuación y la evidencia histórica.
  [Resultados](../fases/05_experimentos/Rendimiento/README.md#04-integracion-ia-resultados_estudio_cpu_gb10-continuación-híbrida-de-h33-a-v01v04).

## 2026-12-03 — Observación pasiva para la trayectoria secuencial en PGX

Se cotejaron el checkpoint E0 de desarrollo, las huellas del panel y los
terminales ya consumidos de Q1 v6. El manifiesto de limpieza identifica
la escena por la cruz de piedra y el espacio pavimentado, según la
ficha ordinaria. Los diez cgroups retirados estaban vacíos y tenían
recibos de liberación asociados a las invocaciones exactas. Se retiraron
nueve directorios de navegador vacíos. Los servicios operativos, los
contenedores detenidos y los temporales con contenido se conservaron.
Manifiesto de limpieza (evidencia local) ·
Postflight (evidencia local).

| Ventana (CET) | Duración | Muestras | MemAvailable mínimo–máximo | Contextos de cómputo GB10 |
|---|---:|---:|---:|---:|
| 09:15:12–09:16:12, antes de retirar cgroups | 60,001 s | 31 | 89,27–89,40 GiB | 0 |
| 09:17:38–09:18:38, después de retirar cgroups | 60,006 s | 31 | 89,33–89,46 GiB | 0 |

Ambas ventanas pasaron el muestreador pasivo existente. StageLease
carecía de titular durante la observación. PSI global `some` y `full`,
reclaim directo, entrada y salida de swap y OOM registraron deltas cero.
La swap ocupada se mantuvo en 15,99 GiB. La lectura de los cgroups de
supervisor y observador registró PSI local cero. Hubo cero cargas,
inferencias, inicializaciones CUDA y esperas humanas. La latencia de
pipeline, los picos del worker y las transiciones entre modelos quedan
pendientes de medir en una trayectoria completa.
Ventana previa (evidencia local) ·
Ventana posterior (evidencia local) ·
Lectura operativa y referencias de perfiles (evidencia local).

## 2026-12-03 — Q1 del presupuesto sucesor con el E0 recuperado

Se conservaron Qwen E0 GB10, la recuperación CT2L CPU FP32 de 1.671 filas,
la reserva Top-50 y el panel de diez vistas. El nuevo GB10 terminó con
veto durante el encoder visual y se reconcilió con su cgroup retirado.
El respaldo CPU completó una carga y una generación de 46 tokens en
452,376 s, con TTFT de 440,207 s, 3,612 s de carga y 494,797 s de pared
de despacho. El pico muestreado fue de 1.561,16 MiB de cgroup. DQ56 registró
471 muestras `OK`. El terminal acreditó liberación de cgroup y StageLease.
La pregunta pasó la revisión funcional nueva y el turno quedó a la
espera de la respuesta del titular. No hubo nuevas ejecuciones de Qwen
o CT2L. Las mediciones corresponden a Q1 y quedan pendientes las de una
trayectoria completa.
Sello (evidencia local) ·
Terminal GB10 (evidencia local) ·
Terminal CPU (evidencia local) ·
Admisión (evidencia local).

## 2026-12-03 — E1 con respuesta humana y veto en el cierre

Se registró la respuesta literal de Q1. El primer despacho E1 GB10 cerró
tras 26,19 s por una divergencia de admisión del checkpoint dentro del
montaje, antes de cargar pesos. Se verificó la liberación. El único
reintento reprodujo offline el plan con los módulos semánticos sellados,
pasó la ventana de 60 s y ejecutó Qwen. La salida completa llegó a EOS.
El monitor registró 30 muestras `OK`, un pico muestreado de 1.686,25 MiB
y un STOP por `memory_telemetry_unavailable` con `ValueError` durante el
cierre. La muestra de veto no contenía datos de presión. El STOP ocurrió
1,352 s después de terminar la generación, con 52,36 s de despacho hasta la
liberación. El resultado quedó en custodia y la reconciliación acreditó el
cgroup retirado y StageLease libre. El checkpoint conserva la respuesta y
el ranking E0. No se despacharon CT2L E1, Q2 ni los refinamientos.
Cotejo del plan (evidencia local) ·
Registro de parada (evidencia local).

## 2026-12-03 — Cierre supervisado de E1 y continuación CT2L CPU

El monitor histórico obtenía el recuento CUDA antes de leer los miembros
del cgroup y exigía dos PID para corroborar la pertenencia. Durante la
salida esa pertenencia podía dejar de verificarse entre lecturas. El
`ValueError` archivado de E1 carece de detalle para determinar qué lectura
falló. CT2L había conservado una muestra de aviso global cuyo seguimiento
exigía telemetría local cuando el cgroup ya se había retirado.

El lanzador montado con PID privado mantiene un portador sin CUDA en el
mismo cgroup. El portador registra la salida del worker y el monitor
confirma una muestra local completa después de esa marca, incluido el
seguimiento de un aviso pendiente. El acuse vincula el recibo del worker
y la línea persistida de telemetría. Se comprueba la salida del portador,
el postflight y StageLease. La prueba cubrió el cierre conforme, un aviso
pendiente, presión, pérdida prematura del cgroup y salida fallida del
worker. Pasaron 16 comprobaciones focalizadas del cierre.

| Etapa | Cómputo | Pared de despacho y liberación | Cierre |
|---|---:|---:|---|
| E1 Qwen GB10 BF16/SDPA | 8,656 s de generación, TTFT 4,233 s | 53,337 s | 33 muestras `OK`, muestra local de cierre 0,236 s después de salir el worker, cgroup retirado y StageLease libre |
| E1 CT2L CPU FP32 | 0,146 s de encoder y liberación de referencias, 7,965 s de worker | 26,708 s | Muestra local de cierre 0,245 s después de salir el worker, cgroup retirado y StageLease libre |

Se registró aparte la ventana pasiva de 60 s previa a Qwen. La nueva
salida de E1 superó DQ56. Su primera revisión textual conservó
`TEXT_UNVERIFIED` por una construcción bilingüe sin cobertura. La ruta
de equivalencia recibió reglas que distinguen el pavimento observado
de la incertidumbre sobre su tipo y material. Pasaron 70 pruebas de
equivalencia y normalización. Se revisó la misma salida liberada sin
volver a ejecutar Qwen y el nuevo checkpoint admitió E1. CT2L clasificó
1.671 candidatos, retuvo la reserva Top-50 y obtuvo ocho coincidencias
entre los conjuntos Top-10 de E0 y E1.

Cómputo E1 (evidencia local) ·
Admisión E1 (evidencia local) ·
CT2L E1 (evidencia local).

## 2026-12-03 — Q2 con transferencia BF16 por vista en GB10

El panel E1 conservó diez candidatos ordenados y obtuvo nueve vistas
autorizadas a partir de dos inventarios locales. La posición 2 carecía
de imagen elegible. No se modificó el panel histórico 10/10 de Q1. La
variante transfiere los píxeles BF16 de una sola vista justo antes de su
paso por el encoder. Conserva las rejillas, el orden, la resolución y
el backend BF16/SDPA. Las dos ejecuciones alcanzaron la fase visual,
con 1,487 s y 1,533 s de encoder.

| Intento | Generación | Veredicto |
|---|---:|---|
| Transferencia por vista | 14,290 s, 82 tokens, TTFT 6,265 s | El contrato de pregunta rechazó una aclaración no vinculada. DQ56 confirmó un aviso global durante la ejecución. El supervisor retuvo el resultado ante ocupación CUDA sin atribución en el cierre. La reconciliación verificó cgroup retirado y StageLease libre. |
| Único reintento con aclaraciones acotadas al mismo rasgo | 14,317 s, 84 tokens, TTFT 6,103 s | El control de formato pudo proyectar la salida, pero DQ56 ya había detenido la etapa durante el prefill. El terminal `STOPPED_MEMORY` se conserva. Pared desde despacho hasta el intento inicial de reconciliación de 58,480 s, con liberación acreditada después. |

El STOP llegó 0,559 s tras iniciar el prefill textual y 3,800 s antes
del primer token. La muestra completa registró 6.751 µs de PSI local,
16.268 µs de PSI global `some` y 130 páginas de reclaim directo global,
con deltas cero de reclaim local, swap I/O y OOM. Las trazas del worker
alcanzaron el cierre del bloque después de la orden de parada. El
supervisor anterior podía regresar de `stop` al salir el PID principal
con descendientes aún en el cgroup. El puerto común comprueba ahora
`cgroup.events` antes de considerar terminada la parada y escala a
SIGKILL dentro de la propia unidad si sigue poblada. La prueba de
regresión conserva el veredicto DQ56 y cubre esa transición.

El presupuesto consumió dos generaciones de Q2. El checkpoint anterior
a la pregunta se conserva con E1 y CT2L admitidos. Los tiempos acreditan
cómputo GB10 de desarrollo. La trayectoria interactiva y su latencia
completa siguen sin acreditar.

Panel y cobertura (evidencia local) ·
Liberación del primer intento (evidencia local) ·
Cómputo del reintento (evidencia local) ·
Liberación del reintento (evidencia local).

## 2026-12-03 — Q2 admitida, continuación E2 y calificación de la MLP BF16

La primera salida Q2 archivada preguntó por el tipo de la cruz de
piedra y añadió una interrogativa sobre su altura aproximada. El formato
contenía dos interrogativas completas. `clarification_unlinked` se
produjo porque «Cuánto» quedaba fuera del inicio permitido para aclarar.
Además, altura y tipo son propiedades distintas. La principal pedía
un rasgo físico pendiente, aunque el panel no respaldaba una distinción
nítida entre tipos de cruz. La segunda salida tenía una sola pregunta
sobre los árboles del entorno. Pasó el formato y podía distinguir
características visibles de la vegetación. Su veto DQ56 se conserva.
El prompt de continuación usa una principal y admite de cero a dos
aclaraciones vinculadas a la misma propiedad, con el referente explícito
y revisión dirigida. Se mantuvo Flexible y el validador histórico.

El prefill del intento anterior recibió 2.719 tokens y 19.489.792 B
de embeddings BF16. El RSS creció de 3,46 a 16,67 GB entre las dos
marcas del prefill. Ese ámbito incluye pesos mapeados. La MLP SiLU
original podía materializar dos resultados temporales adicionales:
uno para la activación del gate y otro para el producto. El sucesor
reutilizó ese búfer, con las mismas proyecciones y atención. Se obtuvo
igualdad bit a bit en la sonda sintética CPU BF16, incluso a 2.719
tokens. La equivalencia bit a bit de todo el modelo real en CUDA
queda fuera de lo medido.

Q2 admitida en la primera plaza del sucesor, con 46 muestras `OK`,
1,640 s de encoder, 9,236 s de preparación de modelo, 15,942 s de
generación y 66,769 s de despacho a liberación. La ventana pasiva
previa se contabiliza aparte. El pico del asignador fue de 471.730.176 B,
unos 103 MB menos que en el último Q2 histórico. Sus longitudes de
salida difieren. La revisión dirigida verificó el detalle pendiente,
el contraste de formas visibles y la ausencia de aclaraciones.
La segunda plaza quedó disponible y sin consumir.

Con la nueva respuesta literal, Qwen E2 GB10 registró 8,586 s de
generación y 53,328 s de despacho a liberación. El comparador amplió
la cobertura de las dos incertidumbres de presencia y tipo y normalizó
el inicio defectuoso en inglés bajo verificación bilingüe. Se admitió
la salida liberada sin repetir E2. Pasaron 74 controles de equivalencia
y normalización. CT2L E2 CPU FP32 restauró el montaje tras un import
fallido previo a cargar pesos, clasificó los 1.671 candidatos y
liberó recursos en 25,736 s de despacho. Se preservó Top-50.

Presupuesto Q2 (evidencia local) ·
Admisión Q2 (evidencia local) ·
Admisión E2 (evidencia local) ·
CT2L E2 y checkpoint (evidencia local).

## 2026-12-03 — Q3 admitida en GB10 con prefill MLP por bloques

El primer Q3 fue vetado 0,715 s después de comenzar el prefill.
DQ56 registró un pulso global de 2.798 µs de PSI `some` y 2.790 µs
de `full`, con cero deltas locales y de reclaim directo. La salida
histórica y el terminal se conservaron. Se verificaron la retirada
del cgroup y la liberación de StageLease.

El sucesor mantuvo el panel E2 de diez candidatos, nueve vistas
elegibles, historia literal y transferencia BF16 por vista. Acotó
la MLP de prefill a 512 tokens por bloque y mantuvo enteras la
atención y la caché KV. La prueba sintética CPU BF16 obtuvo igualdad
bit a bit de la MLP. Q3 quedó admitida tras 16,503 s de generación,
TTFT de 7,029 s y 67,533 s de despacho a liberación. DQ56 registró
47 muestras conformes, incluida la muestra con el cgroup aún presente
tras la salida del worker. El pico del asignador fue 330.764.288 B.
Pasó la revisión dirigida y se registró la respuesta literal del titular.

Liberación del veto (evidencia local) ·
Admisión Q3 (evidencia local).

### Cierre de E3, F5.3 y VLM en la trayectoria Flexible de desarrollo

Qwen E2 y E3 completaron en GB10 con 53,33 s y 54,38 s desde
despacho a liberación. La revisión de ambas salidas posteriores al
cierre requirió cero inferencias adicionales. CT2L CPU FP32 preservó
la galería de 1.671 candidatos y la reserva Top-50 en 25,74 s y 25,73 s.
F5.3 determinista abstuvo por cobertura. La verificación OSM conservó
el orden exacto. El primer VLM GB10 registró un veto en el primer
prefill del gate, con la carga ATS ya completada. Su sucesor repartió
los MLP en bloques de 512 posiciones. El proceso completó el gate
de cuatro vistas, admitió tres y emitió tres veredictos válidos
`unverifiable` de la cruz. La liberación fue conforme. El pico
asignado por el allocator CUDA fue 275.256.832 bytes y el despacho
hasta el cierre duró 76,79 s. La igualdad BF16 en CPU verifica el
control segmentado local en los tamaños ensayados. La ejecución
GB10 acredita el resultado supervisado en este expediente.
Recibos, latencia y Top-10 (evidencia local).

## 2026-12-03 · Utilidad de DialogueVPR, contraste de cobertura y reranking

El control de desarrollo ligó las tres preguntas admitidas a las
respuestas y a sus cambios de ranking. La política candidata calificó
una útil, una con premisa implícita de presencia y otra con
contraste limitado. Un control DQ-Pilot GB10 con contexto de contraste
alcanzó el primer token y terminó `STOPPED_MEMORY`; se acreditó su
liberación. El control VLM de material consumió un lote de cuatro
vistas y produjo tres abstenciones válidas con fallback exacto.

La geometría archivada del piloto OSM permitió comprobar 12 testigos
de contención y una entrada a Top-10. El replay visual H26–H27
reprodujo el orden archivado con β = 0,1 y λ = 0. La revisión de dos
fotos identificó una abstención correcta y un falso apoyo a un
atributo de comercio. Los cruces nominales H26–H27 ilustran cobertura
complementaria y apoyo visual que necesita corroboración. Se
conservan las salidas originales y la procedencia de los cambios.
[Informe y recibos](../fases/05_experimentos/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_utilidad_desarrollo).


## 2026-12-03 — Acreditación híbrida, detenciones y latencia parcial

Tres sesiones de desarrollo predeclaradas sobre la galería conjunta
de 1.671 candidatos. Se registraron un inicio en frío y dos
consecutivos, con tres despachos Qwen GB10 y un despacho CT2L CPU
FP32. Las rutas aisladas de Qwen y CT2L conservaron StageLease y
DQ56. El inicio de cada reloj se fijó al introducir su descripción
y el final se informa hasta la decisión y, cuando fue necesaria,
hasta la conciliación. Se reconstruyeron los intervalos de fases
del worker por marcas monotónicas.

| Operación | A1 | A2 | A3 |
|---|---:|---:|---:|
| Preparación admitida Qwen E0, CPU | 9,05 s | 8,71 s | 8,65 s |
| Estabilidad pasiva previa a Qwen E0 | 60,00 s | 60,00 s | 24,00 s de ventana vetada y 60,00 s de ventana conforme |
| Qwen E0 GB10, despacho hasta decisión o cierre | 61,67 s | 53,22 s | 53,46 s |
| Qwen, verificación y mapeo de pesos dentro del despacho | 10,18 s | 10,12 s | 10,27 s |
| Qwen, prefill y generación dentro del despacho | 9,74 s | 8,60 s | 8,40 s |
| Qwen, liberación de referencias dentro del despacho | 0,60 s | 0,68 s | 0,63 s |
| Admisión textual y CLIP, CPU | Pendiente por veto | 0,02 s hasta rechazo | 0,01 s hasta el error local y 1,74 s de recuperación |
| Preparación CT2L E0, CPU | No alcanzada | No alcanzada | 0,58 s |
| CT2L E0 CPU FP32, 4 hilos, hasta veto | No alcanzada | No alcanzada | 32,76 s |
| Conciliación de recursos tras el veto, CPU | 8,07 s | No requerida | 8,05 s |
| Pared hasta decisión terminal | 150,08 s | 121,98 s | 280,80 s |
| Pared hasta conciliación, incluyendo espera operativa | 295,93 s | No requerida | 356,36 s |

A1 alcanzó el cierre del worker. La última muestra de supervisión
con un contexto registrado careció de los descriptores exigidos para
atribuirlo al proceso propio. Se conservó el fallo
`foreign_cuda_or_ollama`. A2 devolvió una traducción para las dos
oraciones, y el comparador v4 las dejó sin análisis proposicional.
A3 conservó la salida admitida de Qwen al reparar el enlace de
admisión y la llamada al validador de retrieval. CT2L recibió un veto
`cgroup_memory_pressure`, con 128 páginas registradas de reclaim
directo y cero eventos OOM. Una comprobación en frío de A1 se reparó
antes de cualquier despacho por discordancia entre ID de sesión y
su derivación nativa. Los tiempos de pared incluyen esas interrupciones
y las esperas operativas.

Qwen y CT2L E1–E3, DQ-Pilot Q1–Q3, F5.3, OSM, VLM, preparación
fotográfica y agrupamiento espacial quedaron sin ejecutar en estas
sesiones. No se solicitaron respuestas al observador y la espera
humana por respuesta fue cero. Hubo cero Top-10 finales, por lo
que no hay media, mediana ni variabilidad de la latencia completa.
La monitorización en sombra reprodujo el cambio de PSI de las
ventanas de A3 sin acreditar sustitución en operación normal.
Protocolo, terminales y trazas (evidencia local).

El replay visual usa la tarea física y el archivo de resultados
histórico por huella del claim y de la foto. El falso apoyo del
atributo ligado al bar pasó a `unverifiable` al exigir el vínculo.
El caso de control H26 conservó su veredicto. Pasaron 22 pruebas
focalizadas, más 10 comprobaciones visuales y de ranking. La
comprobación histórica de reinicio con FastAPI falló al construir
su fixture por el argumento `dq_iterative_service`. La revisión
de recuperación literal se ejecutó sobre la salida privada
archivada, sin inferencias nuevas ni publicación de la pregunta.
Replay (evidencia local) ·
Control DQ (evidencia local).

## 2026-12-03 — E0 en GB10, cierre CUDA y límites de cobertura

El sucesor recuperó los tres E0 con los literales del protocolo
padre y sin llamadas al observador ni descargas. Los tiempos de
despacho incluyen coordinación, supervisión y verificación de
cierre. Las ventanas se midieron aparte y duraron al menos 60 s.
La columna de pico usa el mayor `memory.current` muestreado del
cgroup. En la memoria unificada de GB10, el asignador CUDA y el
cgroup registran mediciones distintas y sus cifras se presentan
por separado.
Recibos, fases monotónicas y SHA-256 (evidencia local).

| Operación | Pared de despacho | Carga o verificación instrumentada | Inferencia y ranking | Pico cgroup muestreado |
|---|---:|---:|---:|---:|
| A1 · Qwen E0 GB10 BF16, admitido | 55,50 s | 10,39 s de verificación y mapeo | 9,50 s de prefill y generación | 1,80 GB |
| A1 · CT2L E0 GB10 FP32, admitido | 28,76 s | 8,20 s hasta el encoder listo | 0,286 s de encoder y 0,005 s de cosenos CPU | 0,92 GB |
| A2 · CT2L E0 GB10 FP32, admitido | 28,77 s | 7,99 s hasta el encoder listo | 0,274 s de encoder y 0,009 s de cosenos CPU | 0,96 GB |
| A3 · CT2L E0 GB10 FP32, admitido | 28,79 s | 8,22 s hasta el encoder listo | 0,285 s de encoder y 0,010 s de cosenos CPU | 0,92 GB |
| A1 · DQ-Pilot Q1 GB10, cierre vetado | 93,08 s | 6,45 s desde el primer shard verificado hasta el mapeo | 35,09 s de fase de generación con visión y prefill | 2,01 GB |
| A1 · DQ-Pilot Q1 GB10, pregunta vetada | 67,71 s | 6,29 s desde el primer shard verificado hasta el mapeo | 16,29 s de fase de generación con visión y prefill | 2,01 GB |
| H27 · Qwen3-VL-8B GB10 BF16 ATS, carga vetada | 43,10 s | Inicialización CUDA registrada | Pendiente | 2,23 GB |

Qwen A1 liberó referencias en 0,64 s y el reset CUDA propio
retornó cero en 0,121 s. Su asignador CUDA registró 125.083.648
bytes de pico. Los tres workers CT2L tardaron 8,43–8,73 s en total
cada uno, con 523.927.040 bytes de pico en el asignador CUDA. Sus
resets propios tardaron 0,098–0,105 s. El reset de DQ-Pilot
sucesor tardó 0,114 s. Qwen A2 y A3 se recuperaron de etapas ya
liberadas. Sus tiempos históricos se conservan en el experimento
anterior. El índice distingue recuperación, despacho, fases y
liberación. E1–E3, agrupamiento y latencia completa siguen sin
muestra. La espera del observador fue cero.

En A1, el contexto agregado siguió en uno cuando desaparecieron
los descriptores de GPU del worker. La memoria anónima del cgroup
bajó de 1.546.031.104 a 119.713.792 bytes en ese intervalo y no se
registró presión. El diagnóstico histórico carece de identidad de
contexto. La primera Q1 reprodujo el desfase con `pidfd` propio
vivo y la última muestra local estable. La ejecución fría con
Qwen y el sucesor de DQ-Pilot observaron ocupación cero con el
cgroup todavía presente tras el reset. Se preservó el veto ante
ocupación no atribuida. Qwen se lanzó una vez bajo el nuevo cierre
explícito tras recuperar dos preparaciones previas al despacho.
A2 y A3 reutilizaron ejecuciones consecutivas del perfil anterior.

La cobertura v4 de A2 incorpora posición bajo un referente,
coordinación de constataciones físicas y equivalencia léxica de
`plaza` urbana. Los controles negativos conservan material,
negación, modalidad, completitud y pertenencia de los atributos.
La primera Q1 presuponía un parque y repreguntaba por la cruz.
La segunda preguntó por iluminación contingente. El rechazo
`question:temporary` impide recuperar una principal por el
mecanismo de aclaración no enlazada. Ninguna llegó al observador.
Revisión Q1 (evidencia local).

En CT2L CPU el cgroup llegó a 1.356.779.520 bytes de páginas de archivo
antes del ranking, con 2.496 µs de PSI local y 128 páginas de
reclamo directo. La instrumentación anterior solo permite ubicar
el problema en preparación. En GB10, verificar pesos con
`RWF_DONTCACHE` bajó el coste de lectura de pesos. La primera
variante aún alcanzó 3,34 GB muestreados tras la verificación
convencional de archivos instalados. Su corrección verificó esos
archivos con el mismo método de lectura, conservó el chequeo de
hashes y produjo las mismas 1.671 filas byte a byte en A3. La
comparación archivada CPU y GB10 en E3 conserva Top-1 y Top-10
ordenados y los 50 miembros de la reserva. El orden de la reserva
varía y los errores de coseno máximo y medio de 5,366 × 10⁻⁵ y
1,079 × 10⁻⁵ superan sus límites de 3 × 10⁻⁶ y 5 × 10⁻⁷.
Comparación CT2L (evidencia local).

El único despacho VLM predeclarado se detuvo tras un `pswpout`
global y 2.925 µs de PSI local durante la carga, sin veredictos de
modelo. Se acreditó la liberación del cgroup y de la GPU. El lote
incluía atribución insuficiente, texto visible y un color
contradicho en la misma foto. El `unverifiable` histórico de
H27 sigue acreditado mediante replay. OSM conserva el testigo
de promoción geométrica 13→9. El cotejo nominal OSM y visual
produjo cinco soportes solo visuales y cuatro solo OSM, con cero
coincidencias por referencia nominal en una misma celda. La
identidad conjunta permanece sin testigo. Los tres controles E0
de la candidata determinista F5.3 quedaron en `coverage_blocked`.
Control F5.3 (evidencia local).

La batería focalizada cerró con 193 pruebas aprobadas y tres
omitidas por faltar manifiestos locales F1/F4 y su sidecar PMTiles.
Se verificó la sintaxis de los 14 archivos Python del cambio. La
instrucción de DQ-Pilot que excluye rasgos contingentes y la
extracción del helper común de cierre son posteriores a los
recibos de inferencia que se citan aquí. Pasaron comprobaciones
locales de código y pruebas, y quedan pendientes de otro despacho
con sus hashes efectivos.

## 2026-12-03 — Continuación desde E0 y prueba real del gate visual

Los tres rankings E0 se recuperaron con sus literales y recibos
originales. Los tiempos de despacho siguientes incluyen la
supervisión y el cierre de cada intento. Se midieron las ventanas
pasivas aparte. La recuperación de A1 y la variante alternativa
A3 carecen de una medida continua desde el arranque en frío
original. El `memory.current` muestreado y el pico del asignador
CUDA son métricas diferentes en la memoria unificada de GB10.
Recibos y fases monotónicas (evidencia local).

| Operación | Pared de despacho o adquisición | Resultado |
|---|---:|---|
| A1 · DQ-Pilot Q1 GB10 BF16 SDPA | 63,56 s | Pregunta sobre el tipo de pavimento admitida |
| A1 · Qwen E1 GB10 BF16 SDPA | 52,43 s | 6,90 s de generación. Salida liberada y luego admitida con comparador ampliado |
| A1 · CT2L E1 GB10 FP32, primer intento | 35,36 s | Veto de memoria al cierre. Conciliación de 8,07 s |
| A1 · CT2L E1 GB10 FP32, recuperación | 28,73 s | Ranking admitido. Las 1.671 filas son idénticas a las del artefacto diagnóstico del intento vetado |
| A1 · Mapillary E1, CPU y red | 14,01 s | Tres consultas localizadas, cinco descargas, diez vistas aptas |
| A1 · DQ-Pilot Q2 GB10 BF16 SDPA | 71,70 s | Veto DQ56 durante prefill y conciliación de 8,07 s. La ventana inicial detuvo a los 44,00 s antes de lanzar |
| A2 · Mapillary E0, CPU y red | 12,01 s | Dos consultas, cinco descargas y cinco vistas recuperadas de caché. Diez vistas aptas |
| A2 · DQ-Pilot Q1 GB10 BF16 SDPA | 64,59 s | Worker liberado. Rechazo semántico de la principal y su aclaración |
| A3 · Mapillary E0, CPU y red | 44,78 s | Diez consultas, ocho descargas, ocho vistas aptas |
| H27 · Qwen3-VL-8B BF16 SDPA GB10 | 56,04 s | Una foto, gate conforme y tres veredictos calificados |
| A3 D0-O1-V1 · Qwen3-VL-8B BF16 SDPA GB10 | 80,98 s | Cuatro vistas, cuatro soportes visuales válidos y Top-10 final de la variante alternativa |

**A1.** El panel Q1 contiene losas con juntas visibles, asfalto y
superficies granulares. El literal previo solo confirmaba que el
espacio estaba pavimentado. El observador local seleccionó un
literal preexistente que atribuye la piedra al pavimento. El
comparador incorpora una construcción acotada para ubicación en
área pavimentada y diferencia soporte, material, ensanchamiento,
referente y negación. El primer CT2L E1 llegó a publicar una salida
privada con reset CUDA correcto y recibió un veto con 3.851 µs de
PSI local y 1.107 páginas de reclamo directo del host. Durante
parte del despacho había terminado una comprobación auxiliar
CPU de paridad BF16. Se repitió una vez con la misma entrada y
perfiles, ventana limpia y sin esa carga concurrente. La causa
exacta del pulso original sigue indeterminada. Se comparó el
ranking completo antes de admitir el checkpoint recuperado.

La adquisición posterior partió de siete candidatos cubiertos en
archivo y completó diez. La recuperación de la ventana previa a
Q2 consumió cero generaciones adicionales. El DQ56 localizó el
veto a 3,587 s del inicio del prefill, con 5.616 µs de PSI local
y 327 páginas de reclamo directo global. Se conservó su veredicto
técnico y se verificó la liberación. La pregunta diagnóstica fue
vetada también por `question:internal_or_ambiguous_reference`.
Q2 y Q3 carecen de respuestas. La segunda plaza Q1 sigue intacta.

**Cobertura.** En A2, adquirir sobre el Top-10 sellado recuperó la
cobertura completa y confirmó que el inventario y los blobs locales
eran insuficientes para ese ranking. En A3, el inventario local no
cubría ninguna celda del Top-10. Las consultas recuperaron ocho
vistas geométricamente admisibles. Los puestos 3 y 10 devolvieron
páginas completas vacías. La ausencia está acotada a Mapillary y
al área de consulta vigente. El informe conserva candidatos por
puesto, relaciones de cámara, consultas parciales y completas,
rechazos geométricos, uso de caché y descargas. Los 18 JPEG nuevos
suman 2.287.668 bytes. No se usaron las fotos del observador.
A2 (evidencia local) ·
A3 (evidencia local) ·
A1 E1 (evidencia local).

**VLM.** La traza histórica fina situó el veto H27 después de
`weights_mapped`, en el primer prefill del gate con 1.326 tokens.
Se eligió el perfil ATS histórico y se redujo su bloque MLP de
512 a 256 posiciones sin modificar la resolución, la atención ni
los veredictos permitidos. Catorce casos sintéticos CPU BF16
coincidieron bit a bit para las MLP originales de texto y visión
con anchos reducidos. H27 verificó los pesos en 7,97 s, los mapeó
en 0,41 s y completó la generación del gate en 6,36 s. El pico
muestreado del cgroup fue de 2,22 GB. El modelo volvió a atribuir
apoyo al cartel del bar. La regla de vínculo calificó esa salida
como `unverifiable`. El texto legible quedó `supported` y el
color incompatible quedó `contradicted`. Dos lotes con liberación
verificada acreditan la viabilidad del perfil en desarrollo.
Paridad (evidencia local) ·
H27 real (evidencia local).

A3 D0-O1-V1 usó F5.3 determinista y OSM en CPU. La admisión F5.3
estuvo bloqueada por cobertura en 1,44 ms y OSM devolvió un orden
neutral en 2,01 ms. Las cuatro vistas produjeron soportes para
«árboles» bajo la geometría existente. La ventana VLM duró 60,00 s.
El pico muestreado fue 2,25 GB. El modelo se cargó una vez para el
lote y fue liberado. Con β = 0,1 y λ = 0, el orden cambió dentro de
los mismos diez candidatos. La coincidencia genérica de presencia
carece del valor probatorio de una identidad OSM–VLM confirmada.
Top-10 y telemetría (evidencia local).

Una trayectoria de tres rondas con VLM requiere hasta doce
ventanas de modelo en el perfil probado. Eso suma doce minutos de
estabilidad antes del tiempo de ejecución y de cualquier espera
por respuestas. Qwen textual y F5.3 comparten la identidad de
modelo, con planes y autorizaciones diferentes. La reutilización
entre esos planes y la sustitución por observación continua siguen
pendientes de comprobar con aislamiento y custodia equivalentes.
La reutilización de procesado visual ya se ejercitó dentro de los
lotes. El factorial conserva el ejecutor y las comprobaciones de
sus ocho combinaciones. No hay muestras de duración completa de
las trayectorias solicitadas para calcular estadísticas.

Pasaron 193 pruebas Python focalizadas, otras 30 sobre refinamiento
y factorial, y 76 pruebas del frontend. La ruta FastAPI con adaptador
de prueba recibió las ocho combinaciones sin inferencia. El build
Vite se generó en el área privada de preparación. Las pruebas en
8080 siguen pendientes de la calificación integral.
Preparación y pruebas de variantes (evidencia local).

## 2026-12-03 — Recuperación acotada y monitorización continua

A1 retomó E1 y A2 retomó E0 con diez vistas. Las cuatro operaciones
DQ-Pilot usaron GB10 BF16, visión secuencial y bloques MLP de 512 del
perfil de preguntas. Las esperas se miden por separado de la
preparación y del despacho supervisado. El despacho incluye preflight,
carga, inferencia y cierre cuando corresponde. El lote VLM conservado
usa su perfil independiente MLP 256.

| Caso | Intento | Preparación CPU | Ventana | Despacho | Resultado |
|---|---:|---:|---:|---:|---|
| A1 Q2 | 1 | 11,11 s | 60,00 s | 72,50 s | DQ56 detuvo por PSI global. La conciliación acreditó la liberación a los 144,69 s desde el despacho. |
| A1 Q2 | 2 | 11,45 s | 60,00 s | 72,80 s | Inferencia liberada. La pregunta volvió a pedir identificar la estructura ya descrita. |
| A2 Q1 | 1 | 11,45 s | 60,00 s | 69,67 s | Inferencia liberada. La pregunta daba por presente una fuente en la plaza. |
| A2 Q1 | 2 | 11,28 s | 60,00 s | 86,86 s | Inferencia liberada. La pregunta dio por hecha la ubicación de los edificios en la plaza. |
| H33 E0 en frío | 1 | 9,34 s | 60,00 s | 68,61 s | Qwen GB10 BF16 SDPA generó en 22,40 s y liberó. La admisión rechazó la pérdida del color claro de la piedra ornamental. |
| H33 Q1 recuperada | 1 | 11,35 s | 60,00 s | 71,74 s | Pregunta liberada y rechazada por volver a pedir el tipo de edificios. |
| H33 Q1 recuperada | 2 | 11,45 s | 60,00 s | 83,85 s | Pregunta liberada y rechazada por volver a pedir atributos de fachadas ya descritos. Una ventana previa se detuvo a los 32,00 s por PSI global antes del despacho. |

A1 y A2, primeras operaciones y telemetría (evidencia local) ·
A2, recuperación semántica (evidencia local) ·
H33, ensayo en frío (evidencia local) ·
H33, cierre recuperado (evidencia local).

El monitor continuo en sombra capturó 100 muestras en 198,00 s, con
una separación máxima de 2,004 s. Observó tres revisiones de StageLease,
32 muestras con cgroup presente y 18 con contextos de cómputo. Después
de la liberación acreditó en sombra 21 muestras que cerraban una ventana
continua, la primera de 60,0001 s. La revisión de StageLease y los
contadores de memoria invalidan la evidencia anterior. Se conserva
la espera de despacho hasta verificar la entrega de esa evidencia al
preflight bajo la misma exclusión. Ahorro de pared acreditado para un
despacho real con esta candidata, 0 s.
Resumen de la traza (evidencia local).

## 2026-12-03 — Control pareado de alternativas y preflight continuo

Se predeclararon dos inferencias DQ-Pilot GB10, una por expediente.
A1 Q2 pidió dos alternativas y A2 Q1 pidió tres. Se cotejaron las
huellas de las vistas y el historial de cada ronda con el control
archivado de una pregunta. El generador fue DQ-Pilot. La selección
implementada aplica el contrato Flexible a cada literal y compara
los pares de vistas con estados físicos verificados tras la revisión
dirigida. El control offline incluye veto de presuposición, contraste
limitado, redundancia, falta de posibilidad de respuesta y admisión
con un defecto menor. Las dos salidas reales de alternativas quedaron
fuera de la selección por el contrato de formato.

| Ronda | Estrategia | Tokens | Preparación a liberación | Cargas | Inferencias | Admisión |
|---|---|---:|---:|---:|---:|---|
| A1 Q2 | Una pregunta, archivo | 134 | 144,27 s | 1 | 1 | Rechazo por redundancia y presuposición |
| A1 Q2 | Dos alternativas solicitadas | 579 | 178,06 s | 1 | 1 | Ocho interrogativas, cuatro repetidas y seis referencias a imágenes |
| A2 Q1 | Una pregunta, archivo | 116 | 141,17 s | 1 | 1 | Rechazo por presuposición |
| A2 Q1 | Tres alternativas solicitadas | 551 | 308,69 s | 1 | 1 | Tres interrogativas numeradas en inglés, dos referencias a imágenes |

Cada estrategia obtuvo 0/2 rondas útiles y 0/2 admitidas en este
contraste pareado. El cumplimiento estructural fue 2/2 en los controles
y 0/2 en las alternativas. Los rechazos de formato se distinguen de
fallos computacionales. Ambos workers de alternativas terminaron y
liberaron sus recursos. La latencia de A2 incluye el veto previo de
63,00 s y el intervalo hasta la reutilización del paquete. Tras el
veto se reutilizó el mismo plan con una única comprobación adicional
de estabilidad, que consumió la plaza de inferencia original. La
latencia de la generación fue 63,67 s en A1 y 61,09 s en A2. Los
controles archivados consumieron una inferencia adicional de
recuperación por ronda. El estudio de alternativas terminó tras sus
dos inferencias. Cuatro alternativas quedaron fuera del presupuesto.

La sonda de ventana madura verificó la entrega en PGX bajo el lock
de StageLease en menos de 1 ms de espera y después ejecutó el
preflight nativo de recursos. La espera comienza en la comprobación
de entrega y excluye la formación de la ventana y el preflight nativo.
Las dos generaciones reales agotaron la estabilización necesaria
durante la preparación y el precheck. La evidencia de cada entrega
contiene las muestras monotónicas, revisión de StageLease, caducidad,
ocupación, cgroups, PSI, swap, memoria y contadores de reclaim/OOM.
La salida alternativa conserva la política de liberación habitual.

Se verificó offline el cierre automático sobre los cuatro terminales
reales previamente liberados de A1 y A2. La reproducción conservó
los dos Top-10 admitidos. Pasaron 100 pruebas focalizadas del backend,
con una omitida, y 76 del frontend. El contrato de arranque V01 y los
ocho veredictos de informe se comprobaron con una API de prueba. En
8080 se verificó la instalación anterior en lectura. Permanecen 0/3
trayectorias completas y falta una medida integrada continua desde
E0 al Top-10 final.
Protocolo (evidencia local) ·
Comparación (evidencia local) ·
Handoff de ventana madura (evidencia local) ·
Cierre técnico (evidencia local).

## 2026-12-03 — Pregunta histórica única y aceptación privada del frontend

Se reprodujeron los mensajes nativos v6 de Q1, Q2 y Q3 con sus tres
solicitudes archivadas, incluido el caso de reintento computacional.
En la trayectoria anterior Q1 usó el perfil CPU y Q2 y Q3 usaron GB10
secuencial. Los controles nuevos usaron exclusivamente GB10. La
superficie del pavimento y el tipo de árboles eran propiedades
pendientes. La pregunta arquitectónica amplia conservó utilidad
limitada. Los cuatro rechazos semánticos revisados tenían una
presuposición o una repetición material.
Identidad y revisión de las preguntas (evidencia local).

En A1 Q2, la nueva generación produjo 57 tokens. El host vetó la
referencia a una imagen. En A2 Q1 produjo 56 tokens. El host pudo
proyectar la pregunta y la revisión dirigida rechazó la relación
entre edificios y plaza. Los dos workers liberaron los recursos.
La política ejecutó su cierre sobre un control nuevo y un rechazo
liberado previo de cada expediente. Conservó los Top-10 admitidos
de E1 y E0, respectivamente.
Cierre A1 (evidencia local) ·
Cierre A2 (evidencia local).

Se abrió una instancia privada nueva y se predeclararon ocho UUID,
con hasta 20 llamadas Qwen y CT2L por componente, 24 llamadas DQ,
cuatro llamadas F5.3 y cuatro lotes VLM. Las vistas proceden de una
caché Mapillary de desarrollo con los hashes y exclusiones cotejados.
V01 terminó en 203,42 s desde el inicio hasta el Top-10, con una
inferencia Qwen y una CT2L en GB10, las dos liberadas. Chromium verificó
los tres conmutadores, el orden del ranking, diez celdas MapLibre y
la reanudación SSE de esa sesión recién ejecutada.
Protocolo (evidencia local) ·
Chromium (evidencia local).

En V02 y V04 el sello independiente de F5.3 se refirió a otro
expediente. La recuperación condicionada reutilizó Qwen y CT2L
liberados y registró cobertura insuficiente en el extractor. OSM
conservó el orden de entrada. En V03 se reprodujo el origen divergente
del auxiliar del worker independiente. El primer proceso VLM acabó
liberado antes de cargar pesos. El plan sucesor fijó el auxiliar
del proyecto y el lote GB10 terminó con Top-10. El cronómetro de las
sesiones recuperadas incluye la espera de diagnóstico.
Origen del auxiliar VLM (evidencia local) ·
Sesión V03 recuperada (evidencia local).

El monitor comparte muestras durante la vida del controlador y las
entrega en el precheck que precede a la reclamación de StageLease.
La preparación, el preflight nativo, el armado y el postflight
conservan sus comprobaciones. En V01 se midieron 43,91 s de espera
antes de Qwen y 61,17 s antes de CT2L. La suma ahorró 14,92 s frente
a dos esperas adicionales de 60 s. La diferencia se calcula sobre
la espera registrada y conserva el costo del preflight nativo.
Qwen de V01 (evidencia local) ·
CT2L de V01 (evidencia local).

## 2026-12-03 — Recuperación privada, cobertura y primer contraste factorial

La instancia sucesora reanudó V05 desde el terminal real de Q1. La
pregunta pidió el tipo de edificios de la plaza. La aclaración sobre
antigüedad se retiró al revisar la observabilidad del detalle. El
testimonio local confirmó color de fachada, ventanas y balcones.
Chromium envió la respuesta mediante el formulario y un segundo cliente
verificó el literal persistido y la reanudación SSE. La misma pregunta
salió de sus propias inferencias DQ-Pilot GB10 en V06, V07 y V08.
Protocolo y recibos (evidencia local) ·
Chromium móvil (evidencia local).

El comparador reaplicó la admisión a la traducción E1 liberada usando
las equivalencias de componentes arquitectónicos. Para E2 se conservó
la incertidumbre sobre una fuente de agua y se corrigió una negación
mal formada y la pérdida de especificidad de `water source`. Qwen E1 y
E2 quedaron ligados a los recibos originales de GB10. CT2L E1 duró
75,74 s, incluida la espera de preflight de 44,86 s. Qwen E1 tardó
54,04 s incluyendo una entrega madura inferior a 1 ms. CT2L E0 de V08
tardó 76,05 s con una espera de 45,27 s. Los dos despachos DQ de Q2 en
V05 tardaron 116,49 s y 124,24 s, incluida la liberación. El primero
quedó rechazado por la referencia infundada a una calle adyacente.
Admisión E1 (evidencia local) ·
Admisión E2 (evidencia local).

El arranque en frío de H33 usó un literal breve de la escena
preseleccionada. Qwen y CT2L publicaron E0 y la primera selección
local produjo una vista apta. La adquisición acotada consultó seis
páginas y descargó nueve vistas, con diez admitidas en el panel. El
panel local de V05 E2 tenía siete vistas. Su adquisición consultó una
página y descargó cinco vistas para seleccionar diez. Se conservaron
la geometría de admisión, la atribución y las exclusiones de cada
escena. Las descargas de ambas operaciones sumaron 1.746.963 bytes.
Cobertura y recibos (evidencia local) ·
[API Mapillary](https://help.mapillary.com/hc/en-us/articles/360010234680-Accessing-imagery-and-data-through-the-Mapillary-API).

Las ocho variantes produjeron Qwen E0 idéntico bajo la misma identidad
de entrada efectiva y CrossText2Loc E0 idéntico para la galería
de 1.671 candidatos. Cada operación mantiene su propia autorización,
terminal y liberación. Las tres Q1 nuevas compartieron historial,
perfil y hashes de vista ordenados. La reutilización entre variantes
queda condicionada al cotejo del procesador y de la política completos.
Cotejo por huellas (evidencia local).

Las medianas de despacho fueron 98,43 s para Qwen (11), 88,25 s para
CT2L (10), 115,86 s para DQ-Pilot (5) y 155,22 s para el límite medido
del lote VLM (2). Los dos casos OSM de esta muestra se abstuvieron por
cobertura. Para 400 pruebas y tres rondas por brazo con diálogo, la
suma de etapas inspeccionadas da 79,79 h sin reutilización. La hipótesis
de compartir todas las operaciones elegibles da 19,51 h. Las cifras
excluyen espera del operador, cobertura fuera de los despachos,
reintentos y selector F5.3 adicional. Se conserva la previsión anterior
por su alcance distinto. El ejecutor sintético completó y evaluó 400
filas tras parar deliberadamente después de las primeras cinco.
Modelo de tiempos (evidencia local) ·
Cierre sintético (evidencia local).

## 2026-12-03 — Recuperación de E2 y contraste de cobertura por escena

V06 y V07 produjeron la misma Q2 literal con sendas generaciones de
DQ-Pilot en GB10. Coincidieron el historial visible, las vistas en
orden y el detalle consultado. El observador local reutilizó el
testimonio verificado con un nuevo recibo aislado. V06 admitió Qwen
E2, perdió la ventana de CT2L antes del claim y retomó desde la misma
consulta. El ranking de CT2L y las nueve vistas en caché coincidieron
con la continuación de V07. Las dos Q3 de V06 volvieron a pedir el tipo
de edificio. La sesión cerró con el Top-10 técnico de E2.
Recibo del observador (evidencia local) ·
Preflight y recuperación (evidencia local) ·
Panel E2 (evidencia local).

En un diagnóstico de E2 independiente, F5.3 determinista y OSM CPU
conservaron el orden por cobertura cartográfica insuficiente. La ruta
visual compartida ejecutó Qwen3-VL-8B en GB10 sobre una fotografía
pública en caché, completó dos comprobaciones respaldadas en
105,33 s y mantuvo al candidato en primera posición. El recibo
conserva la liberación y la identidad del auxiliar montado.
Refinamiento E2 (evidencia local).

H31 inició en frío y publicó un checkpoint E1. Al preparar Qwen E1
cambió la huella del comparador y el supervisor detuvo el despacho
antes de cargar el modelo. El nuevo plan conservó la respuesta
literal. Tras una inferencia Qwen, la corrección comprobó que el metal
pertenecía a las barandillas. La revisión mantuvo el edificio conocido,
el nivel de la piedra y la incertidumbre sobre las plantas superiores.
Chromium recuperó el aviso real de interrupción, el evento SSE y los
diez candidatos de E0. Los dos Q2 nativos de H31 repitieron Q1 con
una errata. El cierre conservó los diez candidatos del nuevo E1.
Interrupción en Chromium (evidencia local) ·
Admisión E1 (evidencia local) ·
Cierre H31 (evidencia local).

H27 conservó ocho vistas tras el primer suplemento. La celda parcial
alcanzó el límite de la página y el proveedor no aportó cursor. Cuatro
consultas en los subrectángulos del mismo ámbito aportaron 322
metadatos y una descarga de 133.139 bytes. Se obtuvo la novena vista
sin cambiar la geometría ni los umbrales de admisión. El panel volvió
a pasar la exclusión reforzada con los tres activos asociados a H28.
H28 publicó E0 y obtuvo diez vistas tras partir de tres.
Cobertura subdividida (evidencia local) ·
Exclusión conjunta (evidencia local) ·
Panel H28 (evidencia local).

A las 21:08 se habían verificado 72 handoffs liberados y diez
ventanas maduras reutilizadas. El ahorro acumulado respecto de una
espera fija de 60 s fue 1.653,86 s. Las medianas de despacho con
liberación fueron 100,54, 87,65 y 114,12 s para Qwen, CrossText2Loc y
DQ-Pilot con 25 muestras cada uno. La proyección de 400 filas quedó
en 79,92 h de despachos independientes y 19,52 h bajo reutilización
ideal por identidad. Las solicitudes de cobertura, el observador,
el selector F5.3 y los fallos se presupuestan por separado.
Handoffs (evidencia local) ·
Modelo de tiempos (evidencia local).

## 2026-12-04 — Continuación H29 y CrossText2Loc CPU en nuevas sesiones

Las consultas se limitaron a desarrollo y a la galería exhaustiva
Centro–Retiro de 1.671 celdas. La continuación H29 vinculó E0–E2 y las
dos respuestas previas. La API pública suministró siete miniaturas en
16,52 s, con siete peticiones de metadatos y dos consultas de área. El
flujo completo del suplemento duró 16,88 s y dejó diez vistas.
Dos generaciones GB10 repitieron la propiedad Q1 y dieron lugar al
cierre técnico de E2. Adquisición (evidencia local) ·
Cierre H29 (evidencia local).

H26 arrancó con una descripción nueva, con Qwen BF16 y DQ-Pilot BF16
en GB10 y CrossText2Loc CPU FP32 con cuatro hilos. E0 y E1 pasaron por
el mismo worker CPU bajo StageLease, con 25,90 s y 26,97 s hasta
liberación. E1 recuperó nueve fotografías del caché, completó diez
vistas y conservó el umbral mínimo de nueve. La Q1 admitida aportó los
ramales de la intersección. Q2 agotó su presupuesto tras una premisa
sin confirmar y un veto de MemoryGuard durante la segunda generación.
La reconciliación verificó que el cgroup de ese worker estaba vacío,
lo retiró y liberó StageLease conservando el terminal `STOPPED_MEMORY`.
Preselección y perfil (evidencia local) ·
Cierre y liberación (evidencia local) ·
Resultado y análisis retrospectivo (evidencia local).

H28 se preparó como reserva independiente con una descripción inicial
que documenta la presencia de una farmacia. Chromium inició la consulta
mediante el formulario con los tres módulos habilitados y observó el
evento de Qwen en SSE. Se conservaron los perfiles de H26. La nueva
adquisición de E0 alcanzó diez vistas. La primera pregunta aportó el
tramo derecho de la calle entre edificios de varias plantas. Se
recuperó la salida de Qwen E1 mediante una corrección ligada al literal
del observador, con verificación del lado, ámbito y altura. Inicio en Chromium (evidencia local) ·
Testimonio (evidencia local) ·
Admisión E1 (evidencia local).

La recuperación de H28 E1 conservó el paquete CT2L CPU antes del claim.
Con la nueva ventana del guard se completó el despacho en 31,17 s. El
panel E1 llegó a diez vistas con cinco lecturas de caché y cinco descargas.
Q2 consumió sus dos generaciones GB10 y se cerró por una referencia
interna ambigua y una repetición. El cierre técnico conservó el Top-10
de E1 en 17 min 42 s de pared. Las dos salidas repetidas de H29 y H28
activaron retrospectivamente el control literal antes de revisión,
con comprobación del hash nativo y del recibo StageLease.
Recuperación CPU H28 (evidencia local) ·
Análisis de H28 (evidencia local) ·
Control de repetición (evidencia local).

La aceptación adicional de V01–V04 usó una descripción de desarrollo
distinta por variante. Las equivalencias del comparador preservaron la
fachada en esquina, la dirección respecto del observador y la atribución
de la fachada, ventanas y balcones al mismo edificio. Se reaplicaron
después de verificar la custodia de las tres salidas Qwen, con cero
inferencias Qwen añadidas por la reaplicación. V01 completó en 5 min 34 s
de pared. V02 careció de una ventana efectiva de preparación de Qwen y
quedó sin claim. V03 y V04 toparon con MemoryGuard al empezar la
generación del control visual de calidad. V03 registró presión de
cgroup con reclaim directo. V04 registró PSI repetida del host. El
fallback OSM de V04 se completó antes del veto visual. Las guardas
liberaron los dos workers bajo StageLease.
Resultados y recibos de las variantes (evidencia local) ·
Regresión final (evidencia local).

## 2026-12-04 — Reanudación de V02 y control visual V03–V04

El tramo activo de V02 duró 97,17 s entre encolado y cierre en la API.
La transición de Qwen a CT2L registró 66,70 s y la de CT2L a OSM
30,37 s. Se ejecutó una vez cada modelo con el perfil común. El
fallback de OSM conservó el orden de entrada. La salida exhaustiva
quedó ligada al despacho CPU FP32 de cuatro hilos.
Estado y tiempos de transición (evidencia local) ·
Resultado del frontend (evidencia local).

Las continuaciones visuales de V03 y V04 reutilizaron la selección de
cuatro vistas de cada expediente y no repitieron Qwen, CT2L ni OSM.
La ocupación CUDA fue nula en el handoff de estabilidad. MemoryGuard
interrumpió V03 por `host_psi_stall_repeated` con 82,50 GiB disponibles
en la muestra final y V04 por `cgroup_memory_pressure` con 82,60 GiB.
Ambos conservaron el ranking E0 y V04 retuvo el fallback OSM.
Terminal V03 (evidencia local) ·
Terminal V04 (evidencia local) ·
Liberaciones verificadas (evidencia local).

La nueva consulta de H27 duró 10 min 14,54 s entre el encolado inicial y
el cierre técnico. Incluyó 2 min 24,75 s para revisar y reaplicar la
admisión de la traducción ya liberada, y 54,36 s de suspensión para
corregir la ruta del adaptador DQ. La recuperación de ambas etapas
conservó el UUID original. CT2L CPU completó E0 y Mapillary obtuvo diez
vistas en 10,12 s de pared API. Los dos intentos Q1 se liberaron. El
primero terminó por PSI repetida del host. El segundo fue redundante
respecto del tipo de señal en la descripción. El resultado técnico
conserva los diez candidatos de E0.
Estado H27 (evidencia local) ·
Cotejo de liberaciones (evidencia local).

El cotejo de V05–V08 encontró dos terminales de Q3 con sus recibos
de liberación en cada sesión. La revisión mantuvo los cuatro cierres
semánticos de E2 y el presupuesto consumido de Q3.
Recibos Q3 (evidencia local).

H36 cerró técnicamente en E2 tras 20 min 57,73 s de pared. Qwen y CT2L
completaron E0–E2 y los tres paneles alcanzaron diez vistas. La primera
respuesta del observador documentó que el tipo de balcón era incierto.
La segunda añadió los edificios de varias plantas y sus fachadas
claras. El Top-10 de E1 conservó ocho candidatos de E0 y cambió su orden.
La comparación utilizó los rankings liberados y sus identificadores.
Q3 agotó los dos intentos previstos y conservó el Top-10 técnico de E2.
Estado H36 (evidencia local) ·
Cotejo E0–E1 (evidencia local) ·
Cierre H36 (evidencia local).

La repetición de Q1 en la primera salida de Q2 usó «balconies» en el
mismo literal. La reproducción offline verificó la huella y liberación
del terminal, conservó la pregunta nativa y vetó la solicitud de
revisión. Cero lanzamientos adicionales en esa comprobación.
Recibo de la reproducción (evidencia local).

## 2026-12-04 — Continuación E3 y recuperación visual privada

H36 publicó el Top-10 final tras 44 min 30,16 s desde el envío de la
descripción. Transcurrieron 13 min 35,71 s entre el cierre anterior
y el inicio del bloque sucesor. El bloque sucesor abarcó 9 min 56,73 s
e incluyó la reparación de dos preparaciones anteriores al claim,
la revisión de la pregunta y la readmisión de la traducción E3 ya
liberada. El despacho de DQ-Pilot Q3 duró 153,99 s, con 43,96 s de
espera de estabilidad. La revisión de Q3 ocupó 26,96 s, el intervalo
hasta enviar la respuesta 19,02 s, el despacho Qwen E3 62,34 s y
CT2L E3 24,70 s. El observador simulado omitió afirmar la presencia
de la señal. E3 conservó cinco candidatos de E2 y el primero
permaneció estable. F5.3 y OSM conservaron el orden por cobertura
y VLM por falta de un claim visual admisible.
Serie y métricas (evidencia local).

| Variante | Perfil del lote liberado | Pared del tramo visual | Resultado nativo |
|---|---|---:|---|
| V03 | GB10 BF16, MLP 256, un procesador para cuatro vistas, THP local desactivado | 80,86 s | Tres apoyos genéricos y Top-10 final. |
| V04 | GB10 BF16, MLP 256, un procesador y un tokenizador de gramáticas para cuatro vistas, THP local desactivado | 74,98 s | Cuatro apoyos genéricos, cuatro verificaciones indeterminadas y Top-10 final. |

Cada lote recuperó E0 y reutilizó cuatro imágenes de su selección
sellada. V04 recuperó el OSM neutro. Los fallos previos conservaron
los vetos y sus liberaciones. La clasificación posterior comprobó
apoyos genéricos injustificados y verificó como control el retorno
al orden de entrada con el criterio de apoyo distintivo. La tabla mide
el tramo visual aceptado. La pared total de cada sesión también incluye
vetos históricos y pausas. La cifra de 15,46 h conserva el supuesto de reutilización
ideal hasta disponer de una muestra representativa de la campaña.
V03 (evidencia local) ·
V04 (evidencia local) ·
Comparación de gramáticas (evidencia local).

H29 y H31 completaron DialogueVPR y publicaron sus Top-10 tras una
evaluación visual real en GB10. H29 consultó el pavimento de la plaza
y mantuvo la incertidumbre. H31 añadió una placa ornamental y un
pasaje cubierto con columnas de piedra. Ambos conservaron el orden E3
en OSM y VLM. Las cuatro comprobaciones visuales de cada caso quedaron
indeterminadas. Las variaciones entre Top-10 describen cambios del
ranking y reservan la evaluación geográfica para la cohorte elegible.

| Caso | Tramo sucesor | Pared desde la descripción | Solapamientos consecutivos del Top-10 | VLM con selección y supervisión |
|---|---:|---:|---:|---:|
| H29 | 9 min 08 s | 20 h 03 min 56 s | 6, 5 y 9 | 123,41 s |
| H31 | 16 min 50 s | 22 h 36 min 48 s | 5, 7 y 9 | 121,96 s |

La pared incluye las suspensiones históricas. Cada expediente conserva
sus intervalos de revisión, respuesta, nueva admisión de Qwen y
recuperación CT2L. En H29, la rama V07 reprodujo el plan físico de V08
con OSM desactivado y reutilizó las cuatro decisiones liberadas del
modelo visual sin relanzarlas.
H29 (evidencia local) ·
H31 (evidencia local) ·
Comparación física V07/V08 (evidencia local).

Las fases nativas separan 17,20–19,25 s de generación DQ-Pilot, unos
44 s entre claim y liberación de Qwen y unos 16,4 s entre claim y
liberación de CT2L. Los dos lotes VLM dedicaron 41 s a sus cuatro vistas,
unos 52 s entre claim y liberación y 42,07 y 51,57 s a la ventana
previa de estabilidad. La selección de fotos tardó 12,60 s en H29 y
1,69 s en H31. Los intervalos entre claim y liberación ya incluyen
las fases internas que caen dentro de ese tramo.
Tiempos nativos y método de medida (evidencia local).

### Consultas nuevas con recuperación CPU uniforme

| Variante y escena | Descripción a Top-10 | Solapamientos consecutivos | Refinamiento opcional efectivo |
|---|---:|---|---|
| V05 H37 | 24 min 13 s | 7, 9 y 8 | DialogueVPR |
| V06 H26 | 21 min 07 s | 2, 9 y 5 | DialogueVPR y OSM con fallback de cobertura |
| V07 H28 | 26 min 08 s | 6, 6 y 2 | DialogueVPR y VLM GB10 con fallback por falta de apoyo distintivo |

Las tres consultas se iniciaron en Chromium y usaron CT2L CPU FP32
de cuatro hilos en E0–E3. V07 dedicó 149,28 s al tramo visual. De 16
veredictos emitidos para cuatro fotos, once fueron indeterminados y
cinco apoyaron pistas genéricas. La revisión separa la afirmación
de personas de la infraestructura peatonal descrita. La composición
V07 → V08 volvió a comprobar OSM, cotejó el plan físico y reutilizó
los resultados liberados sin nuevas generaciones.
V06 desde el primer envío (evidencia local) ·
V05 (evidencia local) ·
V06 (evidencia local) ·
V07 (evidencia local) ·
Composición factorial (evidencia local).

V06 tardó 22 min 10 s desde el primer envío en Chromium. La API
rechazó ese envío durante el preflight, antes del claim. El segundo
envío se admitió 63,69 s después y su sesión duró 21 min 07 s.

En V05–V07 la mediana de la generación fue de 8,46 s para Qwen y
16,69 s para DQ-Pilot, con doce mediciones por modelo. Entre el claim
y la liberación, las medianas fueron 43,60 s para Qwen, 16,45 s para
CT2L y 58,23 s para DQ-Pilot. La ventana previa de DQ-Pilot tuvo una
mediana de 36,82 s. El tramo visual de V07 dedicó 68,28 s a las
cuatro vistas, 79,19 s entre claim y liberación y 47,70 s a la
estabilidad previa. La generación y el trabajo de cada worker están
contenidos en los intervalos de supervisión correspondientes.
Desglose por despacho y variante (evidencia local).

H27 en V08 arrancó con cero contextos CUDA y cerró técnicamente en
E2 tras 951,59 s. E0–E2 usó CPU FP32 de cuatro hilos y las dos
transiciones conservaron cuatro y tres candidatos en el Top-10.
Las dos propuestas de Q3 consumieron sus permisos y liberaron sus
recursos. La primera carecía de un contraste concreto y la segunda
aludía a la imagen interna. El Top-10 técnico coincide con E2. OSM
y VLM quedaron pendientes de una trayectoria con tres rondas
admitidas. Chromium cotejó el cierre usando la API activa.
Cierre H27 desde frío (evidencia local) ·
Estado de los refinamientos en Chromium (evidencia local).

## 2026-12-06 · Contrastes dirigidos de latencia y cierre supervisado

La referencia completa de V04 H33 es 220,728 s de descripción a
Top-10. El tramo visual explica 128,577 s, el textual 66,654 s,
CT2L 25,391 s y OSM 0,102 s. El cierre técnico de H31 V08 explica
1.206,259 s de trabajo, con 524,84 s en recuperaciones de texto,
157,61 s en revisión, 419,42 s en despachos supervisados y 8,61 s
en observación. Los despachos incluyen sus 70,62 s de estabilidad.
Las esperas, revisiones y acciones de recuperación identificadas en
H31 justifican priorizar la coordinación y la continuidad de sesión.
Desglose previo (evidencia local).

En el cierre parcial H31, las recuperaciones textuales y las revisiones
ocuparon 682,44 s, el 56,57 % de la pared. En H29, la recuperación de
E1 y las tres revisiones ocuparon 424,87 s, el 41,66 % de la pared.
Las dos sesiones hacen medible el coste de salir y volver a entrar en
la sesión. El candidato conserva el recibo nativo al recuperar el
mismo texto, así como el literal y la revisión de cada pregunta.

Como escenario de ingeniería, cuatro Qwen, cuatro CT2L, tres
DQ-Pilot y un VLM suman 494,08 s con las referencias archivadas del
tramo entre el claim y la liberación. El escenario secuencial con F5.3 activo y ocho ventanas
de 60 s añade hasta 480 s de calendario después del primer claim.
Los 974,08 s del escenario excluyen el despacho F5.3 y el trabajo que
se prolongue más allá de las ventanas. Con ese coste de despacho, para
terminar en 10 min quedarían 105,92 s para toda la coordinación neta y
F5.3. La meta de 5 min exigiría reducir al menos 194,08 s de esos
despachos incluso si la coordinación pudiera solaparse por completo.
En el escenario, 3 min exigirían reducir al menos 314,08 s. El
preflight continuo reduce el muestreo duplicado dentro de la
coordinación. La medición completa sigue pendiente e incluye la
observación, las revisiones, la adquisición y presentación efectiva.
Presupuesto secuencial y supuestos (evidencia local).

| Medición | Referencia | Candidato | Ahorro en el intervalo |
|---|---:|---:|---:|
| Ventana nativa de DQ56 | 8,0103 s | 0,0026 s | 8,0077 s (99,97 %) |
| Qwen H37 E0, generación con MLP de 256 | 8,8649 s | 8,8667 s | −0,0018 s (−0,02 %) |
| Qwen H37 E0, carga medida | 0,3177 s | 0,2762 s | 0,0415 s (13,06 %) |
| CT2L H37, pared de CPU a GB10 | 24,6528 s | 20,7471 s | 3,9057 s (15,84 %) |
| CT2L H37, claim a liberación de CPU a GB10 | 16,4023 s | 20,5117 s | −4,1094 s (−25,05 %) |

La ventana continua conservó cinco muestras calificadas, incluida
una sonda nativa nueva, con 8,144 s observados y cero claims de
StageLease. La medición excluye los 70,145 s de observación del
contraste. El MLP conservó la salida textual literal para H37 en
GB10 BF16, con una ejecución por perfil. Los recuerdos E0 de CT2L
conservaron el Top-10 entre CPU FP32 de cuatro hilos y GB10 FP32 con
TF32 permitido. Los rankings completos divergen y la diferencia
máxima de puntuación es 0,00005825. El preflight de CT2L fue 8,002 s
en CPU y 0,229 s en GB10. El perfil común conserva CT2L CPU FP32.
Ventana nativa (evidencia local) ·
Qwen E0 (evidencia local) ·
CT2L (evidencia local).

En nueve recibos nativos DQ-Pilot de V05–V07 con cgroup retirado y
StageLease liberado, las medianas de fase fueron 5,594 s entre el
primer y el último shard verificado, 0,162 s de inicialización CUDA,
0,270 s de mapeo de pesos, 1,676 s de visión secuencial, 4,923 s de
prefill textual, 9,507 s de generación después del primer token y
0,765 s de liberación de referencias. El primer shard queda fuera
del intervalo de 5,594 s. La residencia entre Q1 y Q3 cruzaría dos
despachos Qwen y CT2L con StageLease exclusivo. El ahorro directo
máximo observado para el encoder sobre tres paneles equivalentes
sería del orden de 3,35 s si dos de ellos reutilizaran toda la fase.
Una coincidencia parcial de fotos requiere medir la cobertura y
mantener el orden, la rejilla, el procesador y el checkpoint.
Trazas y liberaciones (evidencia local).

Se cotejaron JPEG, rejillas, preprocesamiento y entorno en esos nueve
despachos. Hubo coincidencias entre rondas en los bloques V05 y V07.
El trabajo visual potencialmente reutilizable representa 2,62 s
repartidos entre los intentos de V05 con Q1–Q3, 0,00 s en Q1–Q2
de V06 y 0,54 s en Q1–Q2 de V07. El cálculo prorratea por parches,
usa el mayor solapamiento observado de cada ronda y queda sujeto a
la igualdad de los tensores efectivos. Por el margen y el coste
añadido de persistir y verificar la caché entre procesos, se mantiene
la transferencia BF16 por vista dentro del worker. La política de
selección del panel y la verificación de sus nueve o diez fotografías
se conservan.
Solapamiento cotejado (evidencia local).

El candidato V04 H33 preservó el literal textual, el orden del
Top-10 de E0 y los cuatro JPEG finales. La preparación de fotos
descargó diez vistas en ambos casos y pasó de 22,51 s a 18,84 s
(3,67 s, 16,30 %, con distinta descarga total). El tramo visual
terminó por PSI repetida después de 94,12 s y liberó sus recursos.
Los 187,41 s de pared del cierre técnico no acreditan el tiempo
de una consulta completa. La referencia V04 sigue en 220,73 s.
Comparativa y equivalencia H33 (evidencia local).

H37 pasó E0 y mostró el primer panel. DQ56 vetó los dos intentos
de Q1, primero por un pulso PSI global sin confirmación en la salida
y después por repetición durante la ejecución. El cierre técnico se
cotejó en Chromium. H28 llegó también a E0 y mostró nueve vistas.
DQ56 detuvo ambos intentos de Q1 por pulsos globales repetidos
durante el prefill. El cierre técnico de H28 se produjo a los 352,77 s,
con cero respuestas y diez candidatos de E0. Se verificaron las
liberaciones de los cuatro intentos DQ de H37 y H28.
Cierre H37 (evidencia local) ·
Cierre H28 (evidencia local).

H36 V08 en el mismo perfil común registró 66,72 s en Qwen E0 GB10
BF16, 25,31 s en CT2L E0 CPU FP32 con cuatro hilos y 5,83 s en el
panel de nueve fotos. Qwen generó en 9,81 s, con 4,80 s hasta su
primer token. CT2L consumió 5,94 s en el worker, de los que
5,73 s fueron de preparación y 0,038 s de carga del encoder.
Los dos Q1 de 118,70 s y 131,02 s incluyeron 43,01 s y 56,40 s
de espera de estabilidad y acabaron por PSI global repetida.
El muestreo nativo directo empleó entre 11,22 s y 11,25 s en
los tres despachos GB10. El terminal llegó en 347,59 s desde
la admisión del POST. Conservó E0 y diez candidatos técnicos,
con cero respuestas y cero refinamientos. En Chromium se
cotejaron la recarga, el Top-10 técnico y MapLibre en escritorio
y móvil, con cero escrituras API. Se verificó la liberación de
los cuatro despachos nativos.
Desglose H36 (evidencia local).

El puerto VLM ejecutó cuatro vistas de H33 en GB10 BF16 con MLP de
256 posiciones, integrado en el montaje local de la base operativa.
Publicó el recibo del worker. En el cierre, DQ56 detectó PSI con
reclaim directo global y vetó el terminal. Se retiró el cgroup
y quedó vacío el buzón de proyección. El preflight del despacho
utilizó la ventana continua y duró 4,101 s, incluidas las comprobaciones
de montaje y activos. El despacho acredita ese arranque y cierre
técnico. Su salida semántica queda vetada.
Resultado y liberación (evidencia local).

El cotejo de las cuatro vistas H33 verificó igualdad de JPEG,
entradas de los veredictos, política del gate, pesos y huellas BF16
de los embeddings entre el lote histórico liberado y el lote del
montaje candidato. Ambos cargaron procesador y gramática una vez.
Cada imagen calculó su representación visual una vez y la reutilizó
en dos comprobaciones. La suma de los cuatro tramos del worker
pasó de 49,37 a 52,32 s, 2,95 s más (5,97 %). La generación de
veredictos de afirmaciones pasó de 16,55 a 16,66 s. El veto del
segundo lote impide medir una mejora de pared hasta la admisión.
Trazas comparadas (evidencia local).

Los dos Q1 de H29 usaron DQ-Pilot GB10 BF16, el mismo orden y
bytes de diez vistas y un único recibo de cierre por worker.
El supervisor confirmó la muestra estable de la primera salida
en 0,777 s y retiró el cgroup. Su preflight completo duró
4,076 s con ventana continua. El de la reformulación semántica
empleó cinco muestras nativas directas y duró 11,082 s, con
7,006 s de diferencia (63,2 % sobre el directo). El contraste
observado conserva las fotos y cambia el prompt y la cronología
de admisión. La revisión rechazó la primera pregunta y admitió
la segunda, que pidió un rasgo físico nuevo. La primera respuesta
provino de un testimonio local y pasó por el contenedor sin red.
Confirmación y medidas (evidencia local).

En E1 de H29, la generación nativa de Qwen llegó al EOS y liberó
GB10. La traducción añadió una relación espacial con la plaza
ausente de la respuesta del testigo. El cotejo amplió la cobertura
de los edificios descritos en grupo, su anáfora inmediata y los
soportales de piedra sobre columnas. La normalización retiró un
solo complemento espacial y volvió a cotejar el resto de
proposiciones, incluido el número, el color y el soporte. Las 262
pruebas locales incluyen controles que conservan un ámbito
afirmado y vetan atributos discordantes. Se reabrió la misma
sesión desde el recibo de E1, con el literal inicial archivado y
cero lanzamientos nuevos de Qwen para ese turno. El tiempo de
revisión y reapertura cuenta dentro de su latencia de sesión.
Admisión E1 (evidencia local) ·
Regresión (evidencia local).

H29 conservó un Top-10 admitido en cada panel de E0 y E1, una respuesta
verificada y la reserva de cincuenta candidatos. Desde el POST admitido
hasta la parada del servidor privado transcurrieron 1.019,83 s. Los dos
despachos Qwen tardaron 47,43 s y 71,49 s y los de CT2L CPU4, 24,64 s y
24,66 s. Los paneles de diez vistas tardaron 12,36 s y 10,64 s. La
recuperación del literal de E1 ocupó 317,86 s, las tres revisiones y
reanudaciones de preguntas 107,01 s y la respuesta a Q1, 9,86 s. Los
cuatro intentos DQ tardaron 98,18 s, 66,58 s, 106,03 s y 53,05 s.
Los tres que generaron tardaron entre 9,37 s y 9,39 s en cargar el
modelo y entre 15,38 s y 16,86 s en generar. El reinicio recuperó el
perfil de preflight nativo directo para Q2. La primera pregunta de Q2
presuponía una relación espacial sin evidencia. En el segundo intento,
la señal SIGTERM al servidor interrumpió el despacho tras reclamar
StageLease. La causa de la señal sigue sin identificar. El intento
agotó las dos plazas de Q2, se cotejaron las ocho liberaciones y no se
despacharon E2, E3 ni los refinamientos. El tiempo mide un cierre parcial.
Desglose y huellas de liberación (evidencia local).

H31 abrió una sesión privada V08 con un controlador transitorio de
usuario independiente del comando de arranque. E0 conservó diez vistas
y el Top-10 admitido. Qwen tardó 47,84 s de despacho, CT2L CPU4 24,71 s
y el panel 18,01 s. Los dos Q1 tardaron 91,04 s y 113,50 s de despacho,
con preflights continuos de 3,99 s y 3,96 s. El primer intento cerró
el bloque de pregunta, pero el formato la rechazó y su «a mi derecha»
carecía de un punto de vista compartido. El segundo recibió el veto
por pulsos PSI repetidos. El terminal llegó en 330,60 s. Chromium
comprobó el ranking técnico, la recarga y MapLibre en 1440 y 390 píxeles
sin escrituras API. Se cotejaron las cuatro liberaciones nativas y se
retiraron el controlador, su socket y los dos contenedores de prueba.
Terminal y mediciones (evidencia local).

H26 conservó E0 y diez vistas tras 359,14 s de pared. Qwen y CT2L
despacharon en 47,91 s y 24,61 s. Las dos operaciones GB10 de DQ-Pilot
emitieron terminal y liberación verificados. El cierre supervisado
del primer intento se confirmó en 0,672 s. Los intentos usaron los
mismos diez JPEG en el mismo orden y tardaron 100,27 s y 75,86 s.
Las dos preguntas solicitaron el tipo de la fachada curva de la esquina
que el relato ya había identificado. La revisión cerró el caso sin
publicar una pregunta al observador.
Terminal y mediciones H26 (evidencia local).

El candidato de reintento añade la interrogativa primaria rechazada a
la solicitud siguiente solo tras una revisión dirigida ligada al mismo
literal y a su operación liberada. Mantiene el testimonio y los JPEG.
La instrucción pide una propiedad distinta. La repetición inequívoca
de esa pregunta sin aclaraciones queda fuera de una segunda revisión.
La relectura de H26 reprodujo los diez JPEG y su orden con cero nuevos
despachos. La regresión de recuperación, admisión y factorial pasó 86
pruebas. La mejora de utilidad necesita una generación real admitida.
Relectura de H26 (evidencia local) ·
Regresión (evidencia local).

En H27, el primer Q1 recibió un veto de memoria y el segundo terminó
su generación y liberación. La revisión rechazó una barrera cuya función
presuponía identificar el carril más ancho. La causa del reintento fue
computacional, de modo que esta sesión ejercitó el cierre supervisado y
dejó pendiente la generación con el literal del rechazo semántico previo.
El terminal técnico retuvo E0, diez fotos, cero rondas y cuatro
liberaciones en 373,34 s.
Recibos H27 (evidencia local).

Chromium sirvió el build candidato mediante un proxy privado sin egreso.
El terminal H29 del 4 de diciembre conservó diez candidatos ordenados y
un grupo de cinco celdas que incluía el Top-1. En 1.440 y 390 píxeles
se activó y retiró la capa del grupo, se pasó de 0° a 48° y se volvió a
2D. La vista amplia del primer ensayo quedó fuera del nivel donde se
dibujan las extrusiones. Al centrar una celda del grupo, la segunda prueba
registró 57 y 46 edificios con alturas explícitas, respectivamente.
Hubo 103 respuestas de rango local y cero mutaciones del API.
Cotejo Chromium (evidencia local) ·
Liberación (evidencia local).

Un despacho aislado de H31 comparó las mismas entradas y cambió
los bloques del MLP textual de DQ de 512 a 256 posiciones. El
candidato mantuvo además listo el cgroup para confirmar su cierre.
El MLP pequeño de prueba reprodujo cinco tamaños bit a bit en CPU
BF16. En GB10, la operación alcanzó el primer token y terminó por
PSI junto a 1.024 páginas de reclaim directo global. Se comprobó
la retirada del cgroup. El intento consumió 69,08 s de despacho.
El cierre confirmado y la paridad de la generación completa quedan
pendientes. La comparación preserva el perfil DQ anterior.
Paridad CPU (evidencia local) ·
Alcance (evidencia local) ·
Resultado (evidencia local).

El presupuesto secuencial de V08 con F5.3 híbrido elegible contempla
nueve etapas GB10 y ocho ventanas de 60 s después de la primera.
Con las medianas de claim a liberación de Qwen, CT2L, DQ-Pilot y VLM,
el subtotal ilustrativo es 16,23 min antes del despacho de F5.3 y
de cualquier preparación que exceda sus ventanas. Esto cuantifica
la sobrecarga de la topología actual bajo DQ56. La prueba de
geometría fotográfica reprodujo todas las opciones y descartes
en H28 y H33. Ahorra 16–21 ms de CPU por selección y el cambio
se descartó por su ahorro absoluto.
Presupuesto secuencial (evidencia local) ·
Contraste de geometría (evidencia local).

El cotejo factorial proyectó V01 y V02 de H33 desde V04 y V05 de
H28 desde V07. Se reaplicaron los contratos de ranking y se cotejaron
los terminales, el cgroup, su liberación y las huellas de las tres
observaciones aisladas. V05 preservó la principal literal de Q3
después de verificar la causa semántica y la retirada del cgroup.
Las tres proyecciones tardaron entre 0,036 y 0,097 s en lectura,
validación y composición. Una reanudación conservó los terminales
previos y la relectura completa hizo cero inferencias.
Recibos de las proyecciones (evidencia local) ·
Relectura (evidencia local).

### Contraste de preflight bajo StageLease en H33

Dos despachos de Qwen H33 usaron el mismo prompt de 450 tokens y
los bloques MLP de 256. Coincidieron los 30 tokens de salida, el
literal publicado y las puntuaciones ordenadas del Top-10 E0 de
CT2L. Con muestreo nativo directo, Qwen tardó 55,649 s de despacho.
Al encajar las muestras maduras y la lectura nueva, tardó 47,678 s.
El preflight pasó de 11,165 a 3,311 s, con un ahorro de 7,854 s
(70,35 %). El despacho ahorró 7,971 s (14,32 %). Los tiempos de
generación fueron 9,151 y 9,137 s. La diferencia mayor se atribuye
a la cadencia del preflight y conserva el cálculo nativo.
Entradas, recibos y métricas (evidencia local).

En la misma V08, CT2L CPU completó E0 en 24,687 s de despacho
con 5,810 s de preparación, 0,039 s de carga y 0,146 s de
codificación y liberación del encoder. El primer Q1 de DQ-Pilot
GB10 BF16 con vistas secuenciales y MLP 512 tardó 115,950 s de
despacho. Incluyó 57,469 s de espera de estabilidad, 3,916 s de
preflight nativo y 37,447 s en el worker. En el worker se midieron
9,617 s de carga, 7,668 s hasta el primer token y 14,333 s de
generación. El cierre CUDA recibió la confirmación a los 0,612 s
desde el recibo del PID privado y el cgroup quedó retirado.
La revisión duró 42,991 s. Rechazó la utilidad discriminativa
del tipo de reloj, visible en una única vista del panel. Una
señal al servidor privado interrumpió el segundo intento antes
del arranque del worker. La sesión quedó en E0 a los 299,424 s
desde el POST admitido. Se preservó el permiso consumido y se
concilió el titular propio con un recibo de cancelación anterior
al arranque.
Desglose y terminal proyectado (evidencia local) ·
Regresión integrada (evidencia local).

### Identidad del gate y reutilización del encoder visual

Se cotejaron las cuatro vistas liberadas de H33 V04 con las dos fuentes
del gate que existen en los árboles de integración. Ambas conservan el
esquema, la gramática y la lectura de las cuatro decisiones. El prompt
es distinto y produce una huella de tarea diferente. El validador
rechazó los cuatro recibos si se intentaba interpretarlos con la fuente
ajena al plan. Por vista se acreditó un preprocesado, un cálculo del
encoder y dos reutilizaciones del resultado. La operación cotejó
recibos existentes con cero inferencias nuevas.
Resultados por vista y huellas (evidencia local).

### Presentación del Top-10 a partir del SSE final

Se sustituyó la API por una reproducción local del estado VLM y el último
SSE de la V04 H33 completa. La build candidata recibió la revisión 6
a través del proxy Unix y recuperó el terminal archivado. Chromium marcó
el evento antes de la lectura final, las diez filas renderizadas con el
orden admitido y la oportunidad de pintado tras dos callbacks de animación.
Tres cargas por ancho dieron una mediana de 49,9 ms en escritorio y de
10,2 ms en emulación móvil hasta las filas. El mayor valor hasta la
oportunidad de pintado fue 91,8 ms. En cada carga hubo dos lecturas del
estado incluida la inicial, una transición y cero escrituras. El cursor
final devolvió un SSE vacío. Son tiempos del proxy y navegador locales,
medidos por separado de los 220,728 s de la inferencia y la coordinación
del recorrido archivado.
Muestras Chromium (evidencia local) ·
Lecturas y huellas de entrada (evidencia local).

### Preflight protegido candidato para CT2L CPU

Al activar la opción de estabilidad continua, el supervisor candidato
aplicaba a CT2L CPU la ventana adicional de 60 s de las operaciones
GB10. El puerto CT2L separa ahora los perfiles según el plan nativo
validado. Con el plan CPU de H33, una sonda con StageLease y telemetría
local reales completó cinco muestras frescas en 8,002 s y el preflight
en 8,518 s. El lanzador se simuló y el código nativo verificó el montaje
sin dispositivos CUDA. La sonda comprobó cero claims y cero inferencias.
La corrección conserva presupuesto, cancelación, comprobaciones de
memoria, registro y liberación. La mejora de pared en el servicio
protegido queda pendiente de medición.
Sonda y huellas (evidencia local).


## 2026-12-06 — Reintento ligado y continuación del perfil común

H33 conservó E0 y el rechazo de Q1. La conciliación archivada acreditó
que el segundo intento previo no había arrancado. El sucesor emitió un
permiso nuevo para la única generación disponible y preservó la huella
del primer rechazo. La solicitud montada llevó sus diez vistas, el
literal anterior y el motivo de revisión. DQ-Pilot liberó el contexto
con un preflight nativo de 3,075 s. La nueva pregunta asumía que había
un árbol en el centro de la plaza. La revisión cerró la ronda con dos
generaciones totales y el Top-10 admitido de E0.
Cotejo del sucesor (evidencia local).

H36 llegó a E1 desde E0 con Qwen GB10 y CT2L CPU FP32 de cuatro
hilos. El segundo Q1 se admitió y un contenedor sin red comprobó
la observación contra el testimonio de campo. Qwen devolvió el
literal E1 y liberó el worker. La admisión recuperó esa misma
salida al comprobar la relación de los balcones con edificios de
varias plantas, el material que seguía activo en E0 y la incertidumbre
sobre su disposición. El primer Q2 dejó el referente abierto y el
segundo introdujo una calle «principal» sin respaldo. Las ocho
operaciones nativas del caso quedaron liberadas sin vetos. El cierre
técnico tardó 977,735 s desde el primer evento, incluida la parada
y revisión textual. Se conservó una ronda y el Top-10 de E1.
Autoridad de admisión (evidencia local) ·
Desglose y huellas (evidencia local).

Chromium leyó el terminal y el SSE del servicio privado mediante su
socket efectivo y un proxy sin egreso. Cotejó los dos rankings,
el historial de la pregunta y la respuesta, MapLibre y la recarga a
1.440 y 390 píxeles. La reproducción leyó 24 transiciones y la
petición con `Last-Event-ID` recuperó la última sin repetir las
anteriores. El navegador registró cero mutaciones.
Resultados (evidencia local).

Un segundo ensayo leyó el V04 terminado de H33 en la compilación
sellada del frontend, a 390 píxeles. La pulsación táctil de 120 ms
generó un clic fiable y pasó de zoom 16,5 a 17,5. El ratón pasó a
18,5 y un clic DOM comprobó el tope 19. MapLibre 3D conservó los diez
candidatos, con 53 extrusiones estimadas y cero edificios con altura
explícita en el encuadre. No hubo escrituras en la API. El primer
ensayo táctil sintético había sido demasiado breve para generar un
clic. Se corrigió el protocolo de la prueba sin cambiar el frontend.
Medición de zoom y entradas (evidencia local).

H31 terminó en E0 con cuatro liberaciones nativas y 355,35 s de pared.
El primer Q1 llegó a cerrar el bloque de pregunta con un prefijo fuera
de la interrogativa. El segundo no concretó qué edificio ni qué
atributo debía observarse. H37 reutilizó el texto, los 1.671 resultados
CT2L y las nueve fotos E0 al abrir otra rama. El único cambio de prompt
probado en esa rama pidió identificar un atributo físico. Las dos
generaciones remitieron a la primera o segunda imagen y fallaron la
validación nativa. Se archivó el prompt del contraste. Ambos cgroups
se liberaron con cero vetos de memoria. El cierre de 192,58 s mide
la rama desde E0 reutilizado y conserva el Top-10 admitido.
H31 (evidencia local) ·
H37 (evidencia local).

En la reproducción de tokens de H37, el decodificador anterior dejó
pasar las dos referencias ordinales al panel. La extensión acotada
interceptó los tokens 83 y 99 que las completaban. Los tokens del Q1
admitido de H36 y de tres interrogativas de control conservaron su
trayectoria. La reproducción leyó el tokenizador sellado sin cargar
pesos ni generar texto. Es una comprobación del filtro, previa a
observar el comportamiento de una generación completa.
Tokens y huellas (evidencia local).

El filtro se montó en una rama de H28 con E0 y nueve fotografías
reutilizados, el prompt v2 y dos permisos para Q1. El primer
terminal rechazó una aclaración inconexa y permitió revisar la
principal literal. La revisión rechazó la pregunta genérica por
el tipo de fachada de la farmacia. El reintento llevó ese motivo
y cambió los referentes a fachadas situadas a ambos lados, con la
misma falta de atributo y sin acreditar que el testigo viera ambos
edificios. El contador de enmascaramientos pasó de cero a uno
entre los dos despachos. Ese contador también incluye el bloqueo
de repeticiones y no identifica qué regla se activó. Se verificaron
las dos liberaciones nuevas, sin veto de memoria. El cierre técnico
de E0 tardó 242,21 s desde la apertura de la rama. El filtro queda
archivado como contraste de decodificación.
H28 y sus recibos (evidencia local).

## 2026-12-09 — Cotejo municipal y efectos factoriales offline

La cartografía municipal y el indicador de aceras se cruzaron con
los 259 puntos nominales en el orden de custodia. Entre las 50 plazas
provisionales, 16 caen sobre una acera cartografiada, 10 quedan a
5 m o menos de una geometría peatonal y 24 requieren comprobar la
superficie. Se prepararon las hojas de campo de seis calibraciones
y 50 plazas. Calibraciones admitidas 0/6 y expedientes asignados y
admitidos 0/50. La comprobación no abrió observaciones definitivas.
[Cotejo](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#cotejo-de-las-50-plazas) ·
[Entrega de campo](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#guía-de-campo-para-una-recogida-en-dos-recorridos).

En Puerta Cerrada, seis poses de 72 se ajustaron a los controles
exploratorios del bordillo y de la fachada. El remate de la cruz
quedó fuera de tolerancia en las 72. El sector sureste queda
priorizado para verificar la cota del zócalo y reproducir el
encuadre con medidas independientes.
Recibo y límites (evidencia local).

La prueba del evaluador reprodujo siete contrastes factoriales en
50 bloques de ocho filas sintéticas. La inyección de un fallo
aportó un contraste conocido, positivo en efectos principales
y triple y negativo en interacciones dobles. Una referencia de
borde dejó los denominadores en 49 para Recall y 50 para GeoRecall.
Pasaron diez pruebas focalizadas del evaluador y la exclusión
fotográfica. La campaña oficial conserva cero ejecuciones.
[Método y reproducción](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#efectos-factoriales-por-ubicación).

## 2026-12-10 — Interfaz personal, selección de módulos y cobertura cartográfica en 8080

Chromium inició consultas de desarrollo desde la IP de la LAN. V01 y V02 alcanzaron el Top-10 final. En V03 y V04 el ranking inicial siguió accesible tras la protección de memoria en VLM. Las pruebas de navegación comprobaron las cuatro esquinas de la vista, el mapa inclinado, las evidencias y la descarga de la ronda elegida. El control de grupos usó el resultado real archivado de H29 en lectura. El informe distingue los expedientes nuevos, la prueba controlada del formulario y la V08 ya acreditada. [Matriz de resultados y limitaciones](../fases/04_integracion_ia/Frontend/README.md#hist-informe-punto-2-8080).

## 2026-12-10 — Cobertura cartográfica oriental del parque del Retiro

Se generaron 865 teselas vectoriales del PBF OSM regional con 1.600 m de margen adicional hacia el este. Se cotejó el recinto de la relación 13616929 y se decodificaron las calles, los edificios y la ortofoto PNOA 2023 en cuatro puntos del nuevo entorno. Chromium abrió el parque desde el 8080 en escritorio y móvil, alternó 2D y 3D y desplazó el centro de la vista al este del límite anterior. Datos y huellas (evidencia local) · Escritorio (evidencia local) · Móvil (evidencia local).

## 2026-12-10 — Estabilización de DialogueVPR en el 8080 personal

Se enviaron nueve descripciones nuevas desde Chromium contra el 8080 de la LAN.
Las vistas de referencia pertenecen a desarrollo y se usaron para preparar
los literales y cotejar posibles respuestas. Los paquetes DQ no incluyeron las
vistas de referencia ni sus duplicados exactos o perceptuales. La foto del paseo
es de Luis Javier Modino Martinez, con licencia CC BY 2.0. Se conservan la
huella original y el JPEG recodificado sin metadatos. Cohorte y procedencia local (evidencia local) ·
[Fuente de la fotografía del paseo](https://commons.wikimedia.org/wiki/File:Paseo_de_la_Argentina_(Retiro,_Madrid)_03.jpg).

| Caso | Zona y variante | Cierre observado |
| --- | --- | --- |
| Plaza | Centro V05 | El supervisor rechazó una huella de lanzador divergente antes del despacho. Se corrigió el plan DQ. |
| Estanque | Retiro V08 | MemoryGuard vetó Qwen E0 por presión sostenida del host. |
| Paseo | Retiro V07 | El panel inicial reunió seis vistas compatibles. |
| Calle | Centro V06 | MemoryGuard vetó Qwen E0 por presión del cgroup. |
| Arco | Centro V05 | Dos brutos conservaron la interrogativa dentro de la parte privada. El primer intento tuvo veto de memoria y el segundo falló el formato. |
| Orilla | Retiro V08 | Veto de memoria en el primer intento. El segundo generó una interrogativa pública y el revisor la rechazó por redundancia. La forma del estanque seguía abierta. |
| Calle peatonal | Centro V06 | MemoryGuard vetó DQ tras producir un bruto. La conciliación posterior acreditó la liberación sin sustituir el terminal. |
| Estatuas | Retiro V07 | Dos consultas focalizadas dentro del presupuesto original. Se admitieron ocho fotos en el panel para un mínimo de nueve. |
| Bolardos | Centro V05 | MemoryGuard vetó Qwen E0. |

| Ronda | Preparados | Lanzados | Con bruto | Proyectados | Admitidos A/B | Respondidos con ranking posterior |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 | 6 | 5 | 4 | 1 | 0 | 0 |
| Q2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Q3 | 0 | 0 | 0 | 0 | 0 | 0 |

La generación con bruto fue 4/5 de los lanzamientos. Una de esas cuatro salidas
llegó a la revisión. Hubo un C de la validación de estructura y otro del
revisor local. Se obtuvieron 6/9 rankings E0, 0/9 Q3 respondidas y 0/9
rankings E3. Los denominadores conservan los vetos y el fallo de despacho.
El recibo reúne 21 liberaciones distintas. La apertura de estatuas recibió un
409 por ventana de estabilidad inmadura y después un 202 con el mismo UUID.
Balance reproducible (evidencia local) ·
Conciliación de DQ-Pilot (evidencia local).

El control local causal del revisor registró una B sobre el atributo abierto,
una R sobre el mismo atributo ya descrito y una P sobre un referente
introducido por la pregunta. Los brazos previos de ese contraste conservan
los rechazos indebidos, admisiones indebidas y salidas incompletas.
El tokenizador original cubrió los diez sufijos de la etiqueta pública.
Chromium envió tres respuestas por el formulario, avanzó por SSE y reabrió
el estado 3/3 con un backend simulado. Las pruebas focalizadas pasaron.
Cotejo final del revisor (evidencia local) ·
Decodificador (evidencia local) ·
Chromium (evidencia local) ·
Pruebas focalizadas (evidencia local).

## 2026-12-10 — DialogueVPR con cobertura variable en 8080

El perfil personal v11 mantiene el panel de diez candidatos y ensaya un
mínimo de seis fotos. Se conservaron las vistas compatibles de cada ronda.
El procesador original pasó el cotejo de ocho a cero vistas con 2.395 y 319
tokens de entrada en los extremos. Estas medidas de preparación no incluyen
cargas de pesos ni llamadas de generación. Cotejo del procesador (evidencia local).

La consulta nueva de la plaza completó E0–E3 en el formulario personal.
Las tres preguntas recibieron B y se enviaron las tres respuestas por
Chromium. Qwen y CT2L se ejecutaron en los cuatro estados. Las tres rondas
usaron 8, 9 y 9 vistas. MemoryGuard vetó los tres primeros intentos. Los tres
segundos publicaron preguntas válidas. Hay 17 liberaciones verificadas
correspondientes a 4 operaciones Qwen, 4 CT2L, 6 DQ-Pilot y 3 revisiones.
Chromium cotejó con la API los diez resultados del ranking final y los
controles E0, E1, E2 y E3 tras recargar. Balance de la serie (evidencia local) ·
Comprobación del ranking visible (evidencia local).

En la consulta nueva del jardín, Qwen E0 recibió un veto por PSI global
repetido y se liberó antes de CT2L. La consulta cuenta como fallo de
trayectoria. En el control independiente de seis fotos del panel acreditado,
DQ-Pilot en GB10 produjo una salida privada y terminó con veto de presión
local. Se acreditó la liberación antes del ensayo CPU. [Control de seis
fotos](../.runtime/mvp-general-development/punto4-dialoguevpr-variable/calificacion-6/resultado.json).

En ese mismo control, el segundo intento CPU cargó y generó una vez con las
seis fotos. Se midieron 266,5 s desde la verificación del checkpoint hasta el
cierre del worker, sin inicialización de CUDA ni veto de presión. La pregunta
recibió B. StageLease acreditó el cgroup retirado y el revisor produjo su propio
recibo de liberación. Este control cubre Q1 con el mismo checkpoint y contexto.
Generación CPU con seis fotos (evidencia local) ·
Dictamen y liberación del revisor (evidencia local).

La consulta nueva del paso recuperó Q1 en CPU con nueve fotos. El worker
registró una carga, una generación y ninguna inicialización CUDA en 426,6 s.
Chromium envió la respuesta aceptada y Qwen y CT2L produjeron E1. En Q2, otro
veto liberado de GB10 llevó a CPU. El revisor confundió la barandilla ya
mencionada con el tipo de balcón solicitado. Una comprobación posterior de
novedad sobre ese mismo literal obtuvo B tras ajustar las citas ofrecidas
al clasificador. El expediente original conserva su cierre parcial en E1.
Balance y recibos (evidencia local) ·
Cotejo de novedad (evidencia local).

Se calificó el mismo DQ-Pilot en GB10 con tres, dos, una y cero fotografías
del contexto de desarrollo sellado. Los cuatro controles generaron un
literal válido, obtuvieron B y verificaron la liberación del generador
y del revisor. La entrada de cero vistas preguntó por el tipo de pavimento
de la plaza. Cada control es una generación aislada.
Tres vistas (evidencia local) ·
Dos vistas (evidencia local) ·
Una vista (evidencia local) ·
Cero vistas (evidencia local).

La consulta nueva del estanque produjo E0 y E1 con Qwen y CT2L. En Q1
MemoryGuard registró 3.101 µs de PSI local de GB10 durante el prefill y se
acreditó su liberación. DQ-Pilot CPU generó una pregunta con seis vistas,
con una carga y una generación. El revisor dio B y Chromium envió la
respuesta. En Q2, GB10 registró 139 µs de PSI local y 16.659 µs de PSI global
en el prefill con siete vistas. Tras verificar la liberación, el paquete
CPU de Q2 se preparó y consumió dos ventanas de espera de 63 s. La
estabilidad previa al claim no se pudo acreditar, así que el segundo
worker de Q2 quedó sin lanzar. Se amplió a cuatro la espera del mismo
preflight para este perfil, con la misma autorización y las mismas guardas.
Trayectoria y recibos (evidencia local).

El control de novedad comparó la pregunta sobre el tipo de balcón con el
relato original y con una variante contrafactual que especifica «balcón
corrido». El revisor dio B al original y R a la repetición. Ambos cotejos
fueron inferencias reales del clasificador local con liberaciones
verificadas. Una ejecución anterior se vetó por una carrera entre el estado
`running` capturado por Docker y la desaparición del cgroup del revisor.
El supervisor personal vuelve a confirmar el estado del contenedor cuando
detecta esa transición. Se conserva el veto para un worker vivo cuya
telemetría siga sin estar disponible.
Dictámenes y recibos del cotejo (evidencia local).

El aumento de RSS durante el prefill en GB10 coincide con el primer uso
de los pesos mapeados. Un control de seis vistas conservó las páginas
del checkpoint leídas durante la comprobación SHA-256, con el mismo
panel, pesos, THP local y guardas. Una ventana previa detectó actividad de
PSI global y la siguiente acreditó estabilidad. El worker obtuvo una
salida privada, pero el supervisor vetó la operación por un nuevo pulso
global de 3.599 µs y acreditó su liberación. El perfil publicado conserva
la lectura de verificación con `RWF_DONTCACHE`.
Control de retención (evidencia local).

La consulta nueva del portal recibió un veto en Qwen E0 por 2.679 µs de
PSI local y 6.331 µs globales. La consulta nueva de la avenida completó
Qwen y recibió un veto en CT2L E0 por 591 µs de PSI local y 2.087 µs
globales. Las operaciones liberaron sus recursos. Ninguna llegó a
generar una pregunta y ambas permanecen en el denominador.
Balance de la serie (evidencia local).

### Reanudación de DialogueVPR y procedencia de la presión

El cotejo inicial verificó 39 liberaciones en los expedientes cerrados
disponibles, comprobó que la recuperación CPU de Q2 del estanque carecía de
claim y preservó sus consultas y rankings E0 y E1. Una sonda de 90 muestras
observó 67 intervalos con StageLease libre en ambos extremos. En esos
intervalos no cambiaron los contadores globales de PSI, reclaim directo,
swap u OOM. Las trazas del worker muestran tanto vetos con PSI local como
vetos con PSI exclusivamente global. El ensayo de retención de páginas
pertenece a este último grupo. Clasificación de muestras (evidencia local) ·
Observación de PGX (evidencia local).

Se retiraron 28 controladores temporales de expedientes de desarrollo
terminales tras verificar sus liberaciones. Sus cgroups sumaban 3,75 GiB
cargados y declaraban 672 tareas antes de la retirada. El Top-10 publicado
de la plaza siguió disponible por el acceso de 8080. Estas mediciones no
atribuyen a esos controladores los vetos históricos.
Inventario retirado (evidencia local).

En la primera descripción nueva con el sucesor, la señal de Centro recibió
una Q1 B en GB10 al primer intento y alcanzó E1. Para Q2, una ventana
previa al claim venció y la siguiente se acreditó. Los dos primeros
workers de Q2 se liberaron sin veto de memoria. El validador rechazó ambas
preguntas por referencias a la imagen. Se preparó el tercer intento con
los dos recibos de liberación y con los dos rechazos locales, sin exigir
un recibo de una revisión que no llegó a lanzarse. Se selló una candidata
que restringe referencias explícitas a fotos durante la decodificación.
El cotejo offline con el tokenizador real bloqueó «de la imagen» y «en la
foto» y conservó tres interrogativas sobre referentes físicos. El cotejo
no carga pesos ni mide la calidad de una generación real.
Trayectoria de Centro (evidencia local) ·
Cotejo del tokenizador (evidencia local).

El tercer intento real de Q2 también terminó con liberación verificada,
sin veto de memoria y con una referencia a la imagen. Chromium reabrió
el cierre parcial y mostró el Top-10 conservado de E1. Se contabilizan
tres intentos consumidos de Q2, cero preguntas de Q2 admitidas y ninguna
trayectoria completa en este expediente.

El perfil con control de referencias se publicó en 8080 tras conciliar las
liberaciones del estanque. En la descripción de las rocas, el primer Q1 en
GB10 llegó a producir una interrogativa y sufrió un veto por PSI global.
El intervalo registró 9.793 µs de `some` y 9.751 µs de `full` en PGX,
con deltas de PSI, reclaim directo y eventos del worker en cero. Tras
la liberación, CPU produjo y cerró una Q1 B. Chromium envió la respuesta.
Qwen E1 se detuvo porque repitió una unidad ya aceptada. La consulta
cuenta como incompleta y se conserva la admisión de Q1.
Expediente de las rocas (evidencia local).

En fachadas de Centro, el primer intento de Q1 registró 11.558 µs de
PSI `some` global y cero deltas locales. CPU completó el segundo intento.
El revisor automático dio B a una pregunta que situó a la izquierda la
misma fachada que el relato situaba a la derecha. El observador registró
la discrepancia y respondió con la corrección. Este expediente queda
fuera del recuento de tres preguntas válidas. El sucesor comprueba el
lado cuando puede identificar la misma descripción literal y la misma
referencia del observador. Se probaron un lado correcto, otro referente y
una relación respecto de un objeto distinto para controlar falsos rechazos.
Dictamen del observador (evidencia local) ·
[Regresión](../fases/04_integracion_ia/DialogueVPR/tests/test_dq_personal_observation.py).

La consulta del estanque terminó con tres preguntas B y tres respuestas
en Chromium. Se reanudó el mismo paquete CPU de Q2 tras comprobar que
el preflight anterior había finalizado antes del claim. La inferencia
CPU de siete vistas liberó el cgroup antes de la revisión. Q3 se generó
en GB10 con siete vistas y también liberó su cgroup. Hubo cuatro
ejecuciones Qwen y cuatro CT2L en los estados E0–E3. Chromium reabrió
la sesión y cotejó los diez resultados finales. El balance acumulaba
58 recibos de liberación de trayectorias y dos cierres completos.
Registro de la reanudación (evidencia local) ·
Balance y huellas (evidencia local).

En la primera consulta nueva con el filtro de referencias fotográficas
publicado, las rocas de Retiro llegaron a Q1. El veto de PSI global en
GB10 se liberó y CPU generó una pregunta B con nueve vistas. Tras el
envío en Chromium, Qwen E1 ejecutó y liberó sus recursos. La admisión
textual detectó una unidad repetida respecto a E0 y cerró con
`INVALID_TEXT` antes de CT2L E1. El expediente conserva el resultado E0
y se cuenta como trayectoria incompleta.
Registro de la consulta (evidencia local).

La consulta nueva de las fachadas llegó a E1. En Q1 el clasificador
admitió erróneamente una pregunta que situaba a la izquierda el mismo
referente descrito a la derecha. Se registró la contradicción y se
envió la aclaración por Chromium. En Q2 los tres intentos repitieron
un mismo literal y terminaron rechazados. El Top-10 parcial se cotejó
tras recargar. El sucesor veta en el decodificador los literales ya
rechazados y conserva el veto de menciones a la fotografía. El control
con el tokenizador real acreditó ambos vetos y admitió dos alternativas
físicas. El cotejo de tokenización registra cero inferencias.
Registro de la consulta (evidencia local) ·
Comprobación de la dirección (evidencia local) ·
Cotejo de la decodificación (evidencia local).

## 2026-12-11 — Estabilización nocturna de DialogueVPR en GB10

Se preseleccionaron escenas nuevas de Centro y Retiro para la variante
V05. Las fotografías testigo se conservaron separadas de las candidatas
del motor y quedaron excluidas de los paneles mediante huellas. Chromium
envió las descripciones y las respuestas literales al mismo 8080 de uso
personal. El balance coteja Qwen, CT2L, DQ-Pilot, la revisión, el Top-10
visible al recargar y los recibos de StageLease. Los controles del
clasificador de vetos y del sistema de preparación se registran aparte.
Cohorte y procedencia (evidencia local) ·
Balance verificable (evidencia local).

H33 y H27 acreditan tres preguntas admitidas en GB10 con ATS BF16, SDPA
y encoder secuencial. Los registros H27 incluyen seis generaciones con
THP desactivado por proceso. Las generaciones admitidas en H33 tardaron
14,18–20,91 s y en H27, 10,06–11,51 s. El perfil compacto nocturno reduce
la entrada medida a unas 1.200–1.300 posiciones visuales con 9–10 vistas.
La reducción de resolución conservó los candidatos y la ordenación.
Comparación histórica (evidencia local).

El alamillo se detuvo en CT2L E0 por siete páginas enviadas al swap
global. La rosaleda llegó a E3 con tres preguntas B generadas en CPU y
32 min 57 s desde el registro. En GB10 hubo tres vetos que separan PSI
del cgroup, PSI solo global y PSI con una página de reclaim directo al
prefill, con cero eventos de límite u OOM. Las tres propuestas vetadas
se generaron en 8,23–8,38 s. El tiempo de generación de las admitidas
en CPU fue de 212,10–229,26 s.

El viaducto aceptó Q1 B en el segundo despacho GB10 en 6,68 s de generación
y 4,30 s hasta el primer token. El primer despacho se vetó por PSI
exclusivamente global. Q2 se admitió en CPU después de un veto con PSI
local y un rechazo de revisión. Q3 tuvo un veto por PSI global repetido,
otro por una única lectura de swap global y un rechazo semántico del
revisor en CPU. El incremento de una lectura coincidió con una página
menos de swap y un fallo mayor adicional en `dockerd`. La instrumentación
observacional no siguió la llamada de lectura. El navegador cotejó el
Top-10 de E2 y el balance registra 37 liberaciones nativas verificadas
entre las tres primeras consultas.
Consulta del viaducto (evidencia local) ·
Muestras de procesos y del host (evidencia local).

La consulta nueva del pabellón alcanzó E2. Las preguntas B de Q1 y Q2
se generaron en GB10 en 6,36 y 6,73 s en sus segundos intentos. Sus
primeros intentos registraron 3,12 y 6,60 ms de PSI propio, con
59 y 53 páginas de reclaim directo global y cero eventos del límite.
El primer intento Q3 registró 1,68 ms de PSI global y 1.038 páginas
reclamadas, con contadores locales a cero. La segunda ejecución Q3
en GB10 tuvo liberación correcta y la pregunta se rechazó porque
volvía a pedir el tipo de la fachada ya descrita. La última pregunta
en CPU presupuso varias farolas y también se rechazó. El navegador
cotejó el Top-10 parcial en 26 min 23 s desde el registro. El balance
acumula 54 recibos de liberación nativa.
Consulta del pabellón (evidencia local).

El sucesor conserva GB10 ante un rechazo semántico que siguió a una
generación nativa correcta y liberada en ese dispositivo. El recibo
reconstruye los dos terminales y la liberación del revisor a partir de
la consulta del pabellón. El cotejo de selección consumió cero
inferencias. La nueva cohorte prospectiva conserva los siete expedientes
originales y añade tres vistas testigo con exclusión por huellas.
Cotejo de la ruta (evidencia local) ·
Cohorte consolidada (evidencia local).

La escena de los balcones completó E0–E3 en 19 min 46 s, con tres
preguntas B de GB10. El revisor dio C por falta de un material de la
fachada en el relato, que era precisamente el dato solicitado.
El segundo intento de Q2 obtuvo B al preguntar por la disposición
de los balcones. Las cuatro generaciones terminaron y liberaron GB10
sin veto. Las tres B tardaron 6,21, 6,83 y 7,29 s de generación,
con primeros tokens en 3,86, 4,27 y 3,86 s. Las preparaciones
contuvieron 1.218–1.288 tokens visuales admitidos. Chromium verificó
los cuatro controles E0–E3 y el Top-10 final tras recargar.
Consulta de Centro (evidencia local) ·
Cotejo de fundamentación (evidencia local).

La escena del camino bajo arcos obtuvo una Q1 A en GB10 en 5,73 s
de generación. La pregunta comparó dos pavimentos visibles. Q2 se
detuvo tras tres ejecuciones en GB10 sin vetos. Las dos primeras
preguntaron por árboles a ambos lados que el relato aún no había
identificado. La segunda solo añadió «en la escena». La tercera
repitió esa variante y cerró la etiqueta sin el signo final. El
sucesor coteja silenciosamente las repeticiones con cierres genéricos,
cambia de apertura tras una premisa rechazada y exige el signo final
para cerrar la etiqueta. Se probó con el tokenizador real. El control
separado consumió cero inferencias. El navegador acreditó el Top-10
parcial de E1 en 14 min 37 s.
Expediente del camino (evidencia local) ·
Cotejo del decodificador (evidencia local).

La consulta nueva del portal acreditó E0. Su primera operación de
pregunta cargó DQ-Pilot, pero el decodificador importó un módulo del
controlador ausente del espacio de montajes del worker. El terminal
registró `BACKEND_GENERATE_FAILED`, cero llamadas a generación y
liberación verificada. El siguiente sello incluye el código de las
dos comprobaciones en el propio decodificador. El cotejo con el
tokenizador bloqueó expresamente la importación del módulo ausente.
La consulta del portal se conserva en el denominador.
Expediente del portal (evidencia local) ·
Cotejo del ensamblado (evidencia local).

La plaza con losas completó E0 y su primera generación en GB10 con
el decodificador autocontenido. El revisor dio B a una pregunta
sobre el tipo de pavimento, pese a que el relato ya lo había
descrito. La observación independiente registró la repetición y se
canceló la consulta desde 8080 antes de responder. El revisor publicado
coteja «pavimento», «suelo» y «firme» cuando el literal establece el
tipo y lo vincula al mismo lugar. Un suelo dudoso, dos lugares
posibles o una pregunta directa por el material conservan la revisión
general. El expediente se incluye en el denominador.
Observación independiente (evidencia local) ·
Cancelación en el formulario (evidencia local).

El paseo de las estatuas conservó E1 y el Top-10 tras recargar en
14 min 15 s. Q1 recibió B en 7,52 s de generación. Las tres propuestas
de Q2 recibieron C. El segundo y el tercer intento mantuvieron la
referencia a un parque que el relato aún no identificaba. Las cuatro
generaciones terminaron y liberaron GB10 sin veto. El sucesor limita
el inicio del tercer intento semántico por premisa rechazada a una
pregunta neutral de presencia y veta las denominaciones genéricas
del lugar que ya provocaron el rechazo. DQ-Pilot genera el contenido.
Caso del paseo (evidencia local) ·
Cotejo con el tokenizador (evidencia local).

La muralla alcanzó E2 con Q1 B y Q2 B en GB10. El tercer intento
Q2 preguntó por un elemento en el borde de la franja de hierba y
se admitió. El primer y el segundo intento de Q3 dieron por hechos
unos árboles. El tercero preguntó de forma neutral por señalización
visible y se rechazó porque el relato aún no incluía señalización.
Las siete generaciones terminaron y liberaron GB10 sin veto. El
revisor sucesor reconoce la interrogativa neutral para objetos
físicos comunes y exige la comprobación de novedad. Mantiene la
revisión de ubicaciones o calificadores añadidos. El Top-10 parcial
se verificó en 24 min 59 s. El balance acumuló 120 liberaciones.
Caso de la muralla (evidencia local).

La consulta de la estatua ecuestre llegó a E1. El revisor permitió
en Q2 una pregunta que volvía a pedir el tipo de monumento ya
identificado. La observación independiente registró la repetición
y canceló la trayectoria desde el formulario. El decodificador
publicado bloquea aperturas de tipo general y permite preguntas
por atributos concretos y presencias.
Caso del monumento (evidencia local) ·
Cotejo de aperturas (evidencia local).

La consulta del edificio de esquina completó las tres rondas
con GB10. Q1 y Q2 trataron color y material con B al primer
intento. El primer Q3 fue rechazado por falta de un número de
plantas en el relato. El segundo Q3 obtuvo B y añadió la
observación del asiento de piedra. Hay cuatro rankings nativos
y las tres respuestas se enviaron por Chromium. El Top-10 final
se cotejó tras recargar en 19 min 04 s desde el registro.
Las generaciones admitidas tardaron 6,63, 7,22 y 7,20 s y ninguna
sufrió veto de memoria. El balance alcanzó 144 liberaciones.
Caso del edificio de esquina (evidencia local).

La caseta junto al agua completó E0–E3 en 17 min 54 s. Sus tres
preguntas B se admitieron al primer intento y se generaron en
6,19–6,58 s, con primeros tokens a los 3,73–4,00 s. La respuesta
sobre la parte trasera acotó lo que quedaba fuera de vista y
describió los árboles visibles. Chromium cotejó el Top-10 tras
recargar. El perfil encadenó dos consultas completas y el balance
llegó a 158 liberaciones.
Caso de la caseta (evidencia local).

El parterre completó E1 en 14 min 45 s. DQ-Pilot generó cuatro
preguntas en GB10 sin vetos y el testigo aportó la disposición del
cruce de caminos. Q2 agotó sus tres oportunidades. Dos propuestas
recibieron un rechazo de premisa aunque el relato identificaba un
camino recto. La segunda pedía su anchura. La última volvió a
pedir la presencia ya afirmada del camino entre setos. El balance
acumuló 170 liberaciones. El perfil sucesor orienta al generador
hacia una presencia nueva en ese último intento y diferencia una
dimensión cualitativa de una medición.
Caso del parterre (evidencia local).

En el portal de Centro, la primera generación de Q2 reprodujo
literalmente Q1 con el expediente de memoria estable. La validación
nativa la rechazó por redundancia y el segundo intento obtuvo una
pregunta nueva sobre la forma del arco. El decodificador sucesor
conserva las preguntas contestadas al aplicar la política personal,
incluso en el primer intento. El control con el tokenizador real
vetó la pregunta repetida y su variante con cierre genérico, y
permitió pedir otro atributo de la fachada. También cotejó
calificadores de ubicación con contracciones. La observación de
Q2 acreditó la forma semicircular y las volutas. El material
preciso de la celosía quedó fuera del cotejo fotográfico.
Caso del portal de Centro (evidencia local) ·
Cotejo del tokenizador (evidencia local).

Q3 del portal repitió Q1 al primer intento y se recuperó con una
pregunta sobre la forma visible de la fachada. Chromium envió las
tres respuestas y reabrió el Top-10 junto a los cuatro rankings
nativos. Las tres B tardaron 6,65, 6,23 y 6,66 s. El tiempo total
desde el registro fue 20 min 35 s. Los cinco despachos de GB10
terminaron con liberación acreditada y sin veto de memoria.
Trayectoria E0–E3 (evidencia local).

La fuente de Retiro estrenó el historial conservado. Q1 pidió
la forma de la fuente y el primer intento de Q2 cambió al color
del suelo del paseo. GB10 generó Q2 correctamente y el revisor
rechazó la premisa porque el relato nombraba el paseo sin
especificar el suelo. El cotejo añadido admite ese atributo
cuando el suelo corresponde a un único lugar observado y sigue
exigiendo novedad. Los controles cubren lugar ausente, dos
referentes, visibilidad dudosa y calificador nuevo. La corrección
queda pendiente de un ensayo real posterior.
Caso de la fuente (evidencia local) ·
Regresión del revisor (evidencia local).

El segundo intento de Q2 en la fuente obtuvo B al preguntar por la
disposición del paseo y generó en 6,60 s. La cancelación en Chromium
conservó E1 y las liberaciones verificadas de los tres despachos GB10.
El balance final incluye las 16 consultas iniciadas, 5 recorridos
completos, 4 con las tres preguntas en GB10, y 196 recibos distintos
de liberación. La página personal y los resultados archivados
quedaron accesibles tras publicar el revisor corregido.
Cancelación de la última consulta (evidencia local) ·
Resumen final (evidencia local).

## 2026-12-11 — Tres V05 prospectivas con historial respondido

El punto 4 se ensayó en el formulario personal Docker del 8080. Se fijaron en orden tres descripciones nuevas y otras tres de reserva antes de iniciar la serie. Cada vista del observador procede de una miniatura local de Commons con atribución, licencia y huella. Las seis quedaron excluidas de los paneles de inferencia. El expediente individual conserva el texto, cada dictamen y la liberación nativa. El observador decidió la validez al ver la pregunta pública y respondió desde su vista saneada. Preselección (evidencia local) · Exclusión (evidencia local) · Cotejo del perfil (evidencia local).

| Escena | Respuestas | Último ranking | Motivo del cierre |
| --- | ---: | --- | --- |
| Calle de Centro | 0 | E0 | El revisor dio B a «¿Qué tan ancha es la calle que se ve en la fotografí?». El observador registró el falso positivo y canceló desde Chromium. |
| Arboleda de Retiro | 1 | E1 | Q1 pidió el color del pavimento. Q2 repitió la disposición de los árboles, volvió sobre la anchura del paseo y finalmente supuso un elemento separador. Tres C. |
| Edificio de esquina de Centro | 2 | E2 | Q1 pidió el color y Q2 el material de la fachada. Q3 agotó los intentos entre un rechazo por el número de plantas, una pregunta de altura interpretada como medida y una pregunta genérica sobre elementos ya descritos. |

El balance incluye los tres inicios y acredita **0/3 trayectorias E0–E3**. Se verificaron diez despachos DQ-Pilot, todos en GB10, con duración de generación de 6,33 a 7,90 segundos y cero vetos de memoria. Los paneles efectivos tuvieron 6, 9 o 10 fotos. Los tres POST de respuesta obtuvieron 202. Cada respuesta produjo una ejecución nueva de Qwen y de CT2L, con terminal correcto, liberación y ranking de 1.671 candidatos. Se cotejaron 32 liberaciones distintas en las tres trayectorias. Los Top-10 parciales de E1 y E2 se reabrieron en Chromium. Balance por intento (evidencia local) · Respuestas y operaciones nativas (evidencia local).

La pregunta del paseo se admitió tanto en el replay de la fuente como en Q1 de la nueva arboleda. El revisor justificó ambos dictámenes con la identificación literal del paseo. El control de ablación retiró esa identificación y obtuvo P. Al añadir que el pavimento era gris se obtuvo un falso B, aunque la comprobación de novedad devolvió la cita que contenía el color. Replay y controles (evidencia local).

La corrección coteja propiedades ya afirmadas para el mismo objeto o componente, reformulaciones de una pregunta contestada y referencias a una imagen privada, incluidas terminaciones truncadas. La recuperación de una premisa exige identificación literal del referente y conserva el control de novedad. En seis inferencias independientes del revisor se obtuvieron B para el color pendiente, P sin paseo, R para el color conocido, P para la referencia truncada a la fotografía, B para la pregunta de plantas del edificio y P en el control con dos edificios de esquina posibles. En este último, la explicación del modelo justificó mal el rechazo al mencionar el número de plantas ausente. El contraste estático de las reglas sobre 49 entradas de revisión nocturnas dejó las admisiones previas sin señales nuevas de rechazo. Dictámenes nativos (evidencia local) · Resultado del control ambiguo (evidencia local) · Contraste estático (evidencia local).

Se publicó el worker probado en el servicio personal tras comprobar las dos plantillas selladas, el conjunto de pruebas y la recarga en Chromium. La consulta nueva de Retiro validó prospectivamente el ajuste nocturno del paseo. Las correcciones posteriores se ensayaron en el revisor aislado con los paneles archivados. Las tres escenas de ampliación siguen sin ejecutar. El piloto propuesto para el tercer intento requiere decisión del titular. Publicación (evidencia local) · Cierre (evidencia local) · [Contingencia](../fases/05_experimentos/DialogueVPR/README.md#hist-propuesta-contingencia-punto-4).

### 2026-12-11 — Contraste EN/ES y piloto de selección DQ-Pilot

Dos inferencias reales con el mismo panel de cuatro JPEG en GB10 produjeron una pregunta inglesa rechazada por referencia interna y una española aceptada por el proyector. Los dos workers acreditaron su liberación. El piloto posterior utiliza doce descripciones y fotos testigo preseleccionadas. [Condiciones, traducción y evidencia](../fases/05_experimentos/DialogueVPR/README.md#hist-piloto-seleccion-punto-4).

### 2026-12-11 — Corte de la selección de presencia y ensayo GB10 sucesor

La serie anterior terminó por decisión del titular tras tres expedientes iniciados de la preselección de doce. Una trayectoria completó E0–E3. Una se canceló por falsa admisión y Centro-comercios se detuvo tras dos respuestas. Los tres pares del diálogo completo y los dos de Centro-comercios acreditaron Qwen y CT2L. Se verificó la liberación antes del cambio de perfil. El ensayo sucesor tiene una fase inicial de tres descripciones nuevas y una ampliación condicionada. Balance anterior (evidencia local) · [Diseño y evidencia del sucesor](../fases/05_experimentos/DialogueVPR/PILOTO_HIBRIDO_GB10_PUNTO_4.md).

#### Resultados del piloto exclusivo de GB10

1/3 diálogos completos, 2 falsas admisiones y 4/4 respuestas con Qwen y CT2L nativos verificados. [Resultados del piloto](../fases/05_experimentos/DialogueVPR/PILOTO_HIBRIDO_GB10_PUNTO_4.md).

### 2026-12-11 — Admisión estructurada de preguntas del punto 4

Se sellaron las tres trayectorias nuevas y la ampliación condicionada hasta doce. Una consulta separada cubre la activación del respaldo si esta no ocurre en la cohorte. La ruta de desarrollo usa DQ-Pilot exclusivamente en GB10, con revisor y CT2L en CPU. El testigo se mantiene separado de las vistas del modelo. [Protocolo](../fases/05_experimentos/DialogueVPR/README.md#hist-piloto-entidades-punto-4).

#### Resultados del piloto de entidades y propiedades en GB10

2/3 diálogos completos, 0 falsas admisiones y 8/8 respuestas con Qwen y CT2L nativos verificados. [Resultados del piloto](../fases/05_experimentos/DialogueVPR/README.md#hist-piloto-entidades-punto-4).

El control separado completo mostró «¿Qué altura aproximada tiene el pedestal?» como pregunta de respaldo. Se verificaron dos despachos GB10 liberados y el agotamiento del catálogo del tercer intento. El revisor dio B en 26,01 s. DQ-Pilot seleccionó las otras dos preguntas en GB10. El navegador reabrió el Top-10 final y se verificaron Qwen y CT2L después de las tres respuestas. El control acredita la activación del respaldo en desarrollo. Su incorporación definitiva queda pendiente de la decisión sobre los resultados. Acta y mediciones (evidencia local).

## 2026-12-11 — Generación abierta de DialogueVPR y relaciones del testigo

Se verificaron los 27 paquetes históricos del piloto del registro y se revisaron las 18 preguntas libres. La nueva proyección conserva los turnos completos en español y no proporciona un catálogo para los dos primeros intentos. El cotejo de tokenización pareado mantiene las fotografías y estima una reducción mediana de 280 tokens sin ejecutar el modelo. La evaluación funcional se realiza desde Chromium en 8080, con expedientes de desarrollo preseleccionados y clasificación de autoría por intento. [Cotejo por pregunta, arquitectura y resultados](../fases/05_experimentos/DialogueVPR/README.md#hist-consolidacion-punto-4).

## 2026-12-11 — Control nativo de open-v4 y serie de generación libre

El control de Centro-cerámica con `open-v4` ejecutó dos despachos DQ-Pilot en GB10. El segundo publicó una pregunta B y el navegador llegó a E1. El cotejo verificó Qwen, CT2L y las liberaciones. La validación prospectiva del perfil `open-v5.1` conserva la cohorte preseleccionada, los relatos literales y las doce exclusiones de desarrollo. [Protocolo, incidencias y evidencias](../fases/05_experimentos/DialogueVPR/README.md#hist-acreditacion-generacion-punto-4).

`open-v5.1` ejecutó 15 despachos GB10 y completó Centro-cerámica y Retiro-vaso. El observador validó seis de siete publicaciones B. Las válidas se repartieron entre un primer intento libre, dos segundos intentos libres y tres selecciones. La falsa admisión de Centro-muros impidió abrir los nueve casos de reserva. Se verificaron los seis ciclos posteriores a la respuesta y 43 liberaciones nativas. Balance de la serie (evidencia local) · Mediciones (evidencia local).

## 2026-12-11 — Referentes y elegibilidad exterior de DialogueVPR

`open-v6` añadió el cotejo de ejemplares y el ámbito exterior. Centro-muros publicó una pregunta redundante sobre la disposición de unas ventanas que el relato situaba en filas. Se canceló antes de responder y se conservó el resultado con su perfil. `open-v6.1` asigna la disposición a los integrantes del conjunto, conserva el cotejo de referente y pasó dos controles del revisor nativo sobre proyecciones archivadas. Dio P al segundo edificio de Centro-muros y B al tipo de árboles de Retiro-vaso tras acreditar el anclaje y la novedad. [Informe](../fases/05_experimentos/DialogueVPR/README.md#hist-alcance-exterior-punto-4).

`open-v6.2` añadió el cotejo anterior al despacho de las vistas candidatas. Completó Retiro-acceso, recuperó los cuatro estados y reabrió el Top-10 final. En el conjunto de tres casos hubo cuatro preguntas válidas, dos falsas admisiones y dos falsos vetos confirmados. La redacción libre aportó una de las preguntas válidas y la selección aportó tres. `open-v6.3` superó los controles sobre la formulación espacial que había pasado en Centro-muros y el literal de Retiro-vaso con un subconjunto exterior de su panel archivado. Se conserva como candidato de desarrollo pendiente de acreditación. [Balance y decisión](../fases/05_experimentos/DialogueVPR/README.md#hist-alcance-exterior-punto-4).

## 2026-12-12 — Lote VLM por facetas y cierre funcional de extractor y OSM

Se ejecutó un único lote VLM en GB10 con permiso nuevo sobre las cuatro fotos y los ocho criterios predeclarados. El cotejo obtuvo seis concordancias, un apoyo falso, seis abstenciones y cero contradicciones. La calificación conservadora bloqueó el falso apoyo. Se reprodujo el ajuste visual de +0,05 con y sin una base OSM positiva y se verificó el fallback exacto sin cotejo visual. En V02 se reprodujeron los 49 abonos de parques y la misma composición del Top‑10. El nuevo perfil de extracción se comprobó sin DialogueVPR y en el montaje de las ocho variantes. La comparación de latencia detectó el coste de las ventanas y los reintentos, y midió la caché local de JPEG con salidas idénticas. [Informe y checkpoint](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-continuidad-roadmap-1212).

## 2026-12-12 — Formato nativo de DQ-Pilot y panel de cuatro fotos

Se recuperaron la estructura del evaluador oficial y el historial de roles. La prueba en GB10 comparó dos Q1 sintéticos y reutilizó sus entradas y resultados archivados. El panel reducido con el formato actual dio B en los dos casos. Los cuatro intentos libre, inglés, guiado o alternativo del formato original adaptado quedaron rechazados. V04 completó el despacho autorizado con dos vistas de una celda y dictámenes independientes fijados antes de inferir. Se retiró un falso apoyo, se conservó el orden de las 50 posiciones y se verificó la liberación. El reloj total fue de 122,24 s. [Informe, literales y tiempos](../fases/05_experimentos/DialogueVPR/README.md#hist-comparacion-nativa-1212).

## 2026-12-12 — Cuatro etapas de DQ-Pilot y verificación visual automática

Se cotejaron dos ejemplos originales por lectura parcial y la revisión final de DQ-Pilot. Tres despachos nuevos probaron las cuatro operaciones de la generación supervisada en dos casos exteriores. Ninguna pregunta superó toda la cadena. El contraste con un panel de cuatro vistas relevantes cambió la formulación, pero añadió peticiones y una presuposición. [Control del artículo y preguntas literales](../fases/05_experimentos/DialogueVPR/README.md#hist-control-paper-1212).

Un lote V04 ejecutó cuatro juicios y cuatro comprobaciones de vínculo con dos vistas. El falso apoyo al ladrillo de una vista no obtuvo corroboración en otra secuencia y el ranking conservó las 50 posiciones. La caché geométrica del panel se midió en 24 pares y conservó todas las opciones y descartes. [VLM y liberación](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-cotejo-automatico-vlm-1212) · Medición CPU (evidencia local).

## 2026-12-12 — Matriz de desarrollo en Chromium y reutilización exacta de CT2L

V02 y V01 completaron Qwen textual en GB10 y CT2L CPU FP32 con la
misma descripción sintética de parque y el mismo orden E0 de 1.671
candidatos. V02 ejecutó OSM. V07 completó E0–E3 en Centro-mercado,
con tres preguntas B, una actualización Qwen–CT2L por respuesta y
un lote VLM que conservó exactamente la reserva de 50 candidatos.
Chromium recuperó sus Top-10 tras recargar. Las pruebas deterministas
conservaron las cinco trayectorias compatibles, incluida la recuperación
independiente de V06. La matriz reúne 8/8 recorridos de desarrollo en
dos grupos sintéticos, 0/8 protegidos en Atlas y 0/400 oficiales.
Matriz y recibos (evidencia local).

Las dos incidencias de V07 se reprodujeron por separado. El registro
descarta el adverbio «cerca» como referente cuando introduce «de».
La admisión Qwen conserva las respuestas literales de incertidumbre
de rondas distintas y mantiene la consulta anterior si carecen de
unidades nuevas. Se comprobó también la pregunta redundante sobre
el color de la calle en los dos expedientes de la comparación de panel.
Reproducciones (evidencia local).

El candidato de latencia conserva el panel adaptativo. En V05 de
Retiro-sendero, el observador respondió desde el relato inicial.
Qwen produjo bloques vacíos en E1–E3 y cada proyección CT2L conservó
el ranking completo de E0. E0 físico tardó 25,40 s. Las tres etapas
reutilizadas tardaron 0,16 s, 0,22 s y 0,42 s. La V07 completa tardó
1.719,32 s desde admisión, con 698,28 s de espera registrada para
ventanas de estabilidad, incluidas las tres que caducaron.

El brazo físico de Retiro-sendero tardó 26,52 s en E1. La proyección
tardó 0,16 s con la misma pregunta, respuesta, consulta, perfil,
activos y orden de 1.671 candidatos. El ahorro de la etapa fue de
26,36 s. El control de preparación factorial confirmó el catálogo
de 1.671 candidatos y la planificación de las ocho variantes. El
ejecutor protegido sigue pendiente de las reservas y de calificar
la política con diálogo que se usó en 8080.
Desglose de sesiones y etapas (evidencia local) ·
Control factorial por CLI (evidencia local).

El registro del permiso a la reapertura final en Chromium tardó
1.805,83 s en el control y 1.745,60 s en el brazo optimizado, ejecutado
primero. Ambos completaron las tres mismas preguntas y respuestas y
mantuvieron consulta, perfil, activos y ranking en E0–E3. La diferencia
de 60,23 s incluye cambios en la espera y la coordinación. El control
ya proyectaba E2 y E3. El registro independiente de V06 confirmó las
diez filas y las cinco pestañas tras retirar sus controladores.
Tiempos pareados (evidencia local) ·
Reapertura de V06 (evidencia local).

Centro-plazoleta terminó E0–E3 con cuatro actualizaciones Qwen, CT2L
físico en E0 y E3 y dos reutilizaciones exactas. Chromium reabrió diez
candidatos en 1.391,69 s desde el registro del permiso. Q2 atribuyó al
edificio una situación descrita para el cartel. Se conservó su
dictamen B y se reprodujo el veto P con el registro corregido y
empaquetado para el revisor. El expediente aporta evidencia del ciclo
técnico y de la falsa admisión. Sigue pendiente revalidar el sucesor
en un recorrido completo.
Balance de casos (evidencia local) ·
Reproducción (evidencia local).

## 2026-12-12 — Muestreo, atribución espacial y latencia de V05 hasta las 15:00

Se fijaron cinco contextos con las entradas originales de DQ-Pilot.
Hubo cinco pares propios en GB10, una repetición técnica con dos
ramas y siete revisiones. El revisor identificó una de las dos B
claras y vetó la iluminación del camino. La lectura del edificio de
soportales es discutible. Se cerró la prueba sin N = 4 y se conservó
el perfil anterior. Denominadores y literales (evidencia local).

En Centro-plazoleta, la Q2 errónea quedó vetada por atribución y
después por repetición. Se publicó el color del edificio. Qwen mantuvo
4, 4, 5 y 5 unidades únicas, CT2L ejecutó las cuatro etapas y Chromium
reabrió el Top-10. El veto de los árboles se contradice y el color de
la plaza admite dos referentes. El recorrido verifica la corrección
específica. El punto 4 conserva el denominador de su piloto formal.
Intentos y respuestas (evidencia local).

Retiro-sendero, desde el registro hasta Chromium, tardó 1.796,07 s
con una parada recuperada, 1.474,18 s con seis revisiones exactas
y 474,19 s con nueve salidas DQ y ocho dictámenes exactos. El primer
intento de reanudar con un veto proyectado quedó en `PREFLIGHT_FAILED`.
Se corrigió la comprobación de liberación y se abrió una sesión con
identidad nueva. Se conservaron los intentos fallidos en el expediente.
La última repetición igualó los once grupos de huellas del control de
1.745,60 s. La diferencia incluye la espera evitada por trabajos que
ya no se despacharon. Se mantiene la configuración de estabilidad.
Contraste (evidencia local) ·
Cierre (evidencia local).

La preparación de Atlas V04 reprodujo el inventario de la vista, el
control de 32 tokens y una propuesta sin aprobación bajo UID 1000.
Se probaron ocho reaperturas del factorial en una galería simulada y
el rechazo de recibos modificados. Se contrastó el historial de la V08
archivada con sus 16 liberaciones. Se registraron cero operaciones
protegidas y cero consultas oficiales.
[Guía del titular](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md) ·
Continuidad de V08 (evidencia local).

## 2026-12-12 — Objetivos preseleccionados, V05 sin inferencias reutilizadas y fidelidad textual

Cinco contextos de desarrollo exterior preseleccionados, cuatro escenas
sintéticas, Q1–Q3 de Centro y Retiro. Sobre las mismas primeras entradas
de A se realizó una generación DQ greedy por contexto en GB10. Tres
revisiones visuales B tras corregir dos vetos locales por análisis
incompleto. Dos superficies ambiguas y cero reparaciones. No se amplió
el muestreo. La fase posterior usó una permutación de Centro-cruce.
El primer arranque se interrumpió por una discrepancia entre la posición
del panel y el identificador de imagen. El reenvío en Chromium completó
E0–E3 con cinco DQ, cuatro revisiones, cuatro textos y cuatro CT2L
físicos. Dos preguntas propias legítimas y una seleccionada ambigua.
La repetición de material fue vetada y la pregunta por el color de la
fachada cambió el objetivo autorizado. La corrección posterior se
reprodujo en CPU sin cambiar los resultados. Tiempo desde registro
de 1.231,91 s. Los controles históricos y los casos abiertos mantienen
denominadores separados.

Se releyeron 71 operaciones textuales previas. En las seis sondas
físicas del nuevo perfil hubo una admisión y cinco avisos. El cotejo
adicional detectó incidencias en 4/6 entradas históricas elegidas y
2/6 nuevas. Hay una duda adicional sobre el revestimiento. La prueba
no acredita generalización. La V05 simulada conservó el orden de los
pasos y la revisión. El diagnóstico de calibración mantiene cero
expedientes listos. Se verificaron 34 liberaciones y el servicio 8080.
Informe y reproducción (evidencia local)
· Mediciones (evidencia local)
· Texto (evidencia local).

### 2026-12-12 — Objetivos antes de la primera generación en seis consultas V05

El protocolo previo (evidencia local)
fijó seis relatos sintéticos nuevos de Centro y Retiro. Se obtuvieron
11 preguntas propias B sobre 18 rondas y dos selecciones. Las once se
centraron en materiales y acertaron en el primer intento. R2 necesitó
siete despachos. C1 se detuvo en texto E0 y R1 en recuperación E1.
Los cuatro cierres con Top-10 reabierto tardaron entre 971,79 y
1.476,28 s. Se conservó el tiempo de dos reaperturas del navegador
sin repetir las consultas. Se mantuvieron los vetos de memoria.

Los perfiles de texto se midieron aparte. V3 recuperó la especie,
el acabado y la anchura. V4 retuvo además la orientación en el cruce.
La escena inédita perdió la cantidad de árboles. En simulación se
cotejaron 26 módulos de interfaz y ejecutor y se reabrieron las ocho
variantes de cada uno de los cuatro casos terminados. La propuesta
V04 conserva su estado previo a la aprobación. Hubo 78 liberaciones
de desarrollo y ningún recorrido Atlas protegido.
Resultados, preguntas y limitaciones (evidencia local)
· Intervalos (evidencia local)
· Contraste de traducciones (evidencia local).

## 2026-12-12 — Seis fichas exteriores de desarrollo y recuperación de recursos

El primer recorrido de las seis fichas cerró dos diálogos. Las tres
aperturas acotadas posteriores a los cierres de E0 añadieron tres cierres
sin reemplazar los fallos iniciales. En las 18 posiciones se publicaron
ocho preguntas propias asistidas, siete selecciones y un respaldo de
recursos. C1 acreditó continuidad de la respuesta por Qwen y CT2L tras
un veto de DQ. R3 conservó E0 al quedar vetada la actualización de CT2L.
Cinco Top‑10 reabiertos, 1.198,02–1.396,11 s desde el registro y 95
liberaciones. Se preservan las referencias de desarrollo y la separación
de series. La mejora posterior de proximidad y los diez vetos de estructura
recotejados carecen de nueva inferencia. Las pruebas factoriales
distinguen la autoridad personal de la protegida. Sin GT ni medidas de
precisión geográfica. Informe y reproducción (evidencia local)
· Preguntas (evidencia local)
· Sesiones (evidencia local).

## 2026-12-13 · Reproducción exterior y continuidad factorial en simulación

Se usaron exclusivamente nueve expedientes de desarrollo de las seis fichas
existentes. Se contrastaron 22 intentos dirigidos manteniendo fijo el objetivo
y reconstruyendo después el historial. Las ocho preguntas propias siguen
válidas con objetivo fijo. Quedan nueve candidatos a falso veto y la cobertura
observada sigue en 8/18. Se cotejaron por separado el postflight inicial
de C1 y la liberación tras el veto. R3 se conserva en CT2L E1.

Se recopilaron las salidas nativas de Qwen y se reprodujo el flujo de
admisión con el tokenizador CLIP en CPU. Cambiaron cuatro traducciones
de los 22 estados. El máximo fue 42/300 y la posición 301 bloqueó la
entrada en la prueba de frontera. En cinco recorridos completos, Qwen y
el primer intervalo por ronda de DQ suman 656,01–707,27 s. El ahorro de
la nueva implementación no se ha medido en inferencia.

La simulación de C3 usó los textos archivados, cuatro preguntas, revisiones
y respuestas simuladas y una galería sintética de 256 candidatos. Se
verificaron los ocho brazos y 14 reaperturas. El cotejo encontró una
diferencia en la sonda de Qwen, corregida al incluir los siete auxiliares
en el inventario de 36 fuentes. Se mantienen once incompatibilidades
heredadas de la copia factorial. La regresión independiente del proyecto
pasó 1.593 pruebas y 121 subpruebas. La suite específica del adaptador
pasó 16. Sin GPU de inferencia, GT, autoridad nueva ni campaña.
[Informe y trazabilidad](EXPERIMENTS.md#cortes-de-desarrollo-del-12-y-13-de-diciembre) ·
Protocolo de reproducción (evidencia local).

El muestreo pasivo de memoria (21:32–00:14) obtuvo 4.840 observaciones
y nueve intervalos con variación de PSI de los 161 intervalos de un minuto
sin solapamiento. Las medias a diez segundos permanecieron en 0,00. Se
conservan las comprobaciones sobre contadores acumulados. El muestreo no
sustituye el preflight. Resumen (evidencia local).

La restauración en un directorio vacío reprodujo la admisión, los cálculos
y la simulación. Se reconstruyó el entorno CPU con 44 paquetes de la caché
local y se cotejaron las huellas del tokenizador del entorno CT2L. La prueba
portátil cubre 499 pruebas, dos subpruebas y 16 del adaptador. Se estabilizó
el orden de las claves del resumen PSI para que dos semillas de Python
produzcan JSON idéntico. Registro del entorno limpio (evidencia local).

Se cotejaron 12 fronteras de las fichas de calibración en Chromium local
con Python Decimal. Hubo 12 coincidencias, recuperación exacta de la hoja
exportada y rechazo sin escritura de cuatro entradas incompatibles y de un
conflicto con una medida presente. Cifras sintéticas, sin admisión en custodia.
Resultados (evidencia local).

## 2026-12-13 · Recorridos de desarrollo, fidelidad y custodia hasta las 06:00

R2 y C3 V05 se fijaron antes del primer par de recorridos. En Chromium
por 8080 se reabrieron las vistas finales con reserva Top-50 y salida
Top-10. Las mediciones fueron 1.178,94 y 1.276,88 s. El control adicional de
C3 sobre el modificador, registrado por separado, dio 1.478,88 s. Hubo
cuatro consultas textuales por recorrido, ocho CT2L físicos entre los tres
recorridos, cuatro proyecciones exactas, 18 intentos de DQ y 12 revisiones.
Una sonda adicional de Qwen E0 en R2 ocupó 98,96 s.

El contraste directo de los nueve posibles vetos con los prefijos y 33
fotografías distintas deja siete legítimos en cinco rondas. Los resultados
anteriores permanecen en 11/18 y 8/18. En la primera pareja hubo 4/6 propias
publicadas, 2/6 bajo lectura conservadora. En la regresión posterior de C3
hubo 2/3 y tres abstenciones. El revisor actualizado acredita las premisas
de tres preguntas con calificador en reproducción, sin volver a publicarlas.

De los 17 avisos de la serie de 22 estados quedan dos en C2 con el
comparador nuevo. La sonda R2 resolvió la elipsis a la primera y el último
C3 mantuvo sus 28 posiciones de CLIP ante las tres abstenciones. Se
verificaron los límites 299, 300 y 301. En R3 la propuesta restaurada
cambia los IDs frente al original en E0 y E1 aun manteniendo 27 y 34
posiciones. Se conserva CT2L E1 detenido.

Se enlazaron nueve prefijos reales con sus operaciones y se rechazaron
306 alteraciones. De los tres ciclos directos, uno repitió preflight y dos
arrastraban aviso en el texto. No se agruparon despachos. En simulación
pasaron los once contrastes heredados, 110 modificaciones del perfil y
la reapertura de ocho variantes. El nuevo control del evaluador reprodujo
24 fallos de 38 casos antes de la corrección. El del canal local reprodujo
25 fallos de 31 casos. Después pasaron ambas baterías completas.
Se mantienen fuera de toda acreditación de custodia.

[Acta y evidencia por apartado](EXPERIMENTS.md#cortes-de-desarrollo-del-12-y-13-de-diciembre) ·
[Costes y reservas](LATENCIA_Y_RESIDENCIA_1312.md) ·
Reproducción (evidencia local).

### Descartes, espera de entrada y PSI hasta las 05:35

La partición por intento (evidencia local)
cotejó las 50 operaciones de los tres controles por Chromium. La sonda textual
de R2 queda aparte. Entre ambos C3 aumentaron 144,95 s las reservas y ventanas
de descartes, disminuyeron 32,47 s las demás reservas y ventanas y aumentó
89,53 s el resto. El cambio total fue de 202,00 s antes de redondear.

Se observaron 150 minutos de contadores del host sin presión inducida. Las
4.501 lecturas se contrastaron con el monitor anterior, el actual y una
reconstrucción independiente. Coincidieron todos los extremos de ventana
al fijar como ficticias las señales no observadas. Hubo siete minutos con
cambios acumulados de PSI y media de diez segundos a cero. El control
negativo sin totales admitiría 214 ventanas solapadas adicionales.
Protocolo (evidencia local)
· Resultados (evidencia local)
· [Interpretación y límites](LATENCIA_Y_RESIDENCIA_1312.md#presión-de-memoria-de-0305-a-0535).

## 2026-12-13 · Dos regresiones de navegador y unidades de Qwen hasta las 14:00

**Objetivo.** Comprobar el candidato de desarrollo textual, la prioridad de las
preguntas y el coste real desde el registro. Se conservó el
protocolo de C3 y R2 (evidencia local)
y el plan de respuestas informativas (evidencia local).
Se usaron fichas conocidas, sin GT, modelos nuevos, entrenamiento ni cambios
de pesos. Las consultas V05 se lanzaron por separado en Chromium, con Docker
8080, Qwen3-8B y DQ-Pilot en GB10 y CT2L en CPU. Se comprobó la liberación
de cada intento. Se mantienen los fallos en los denominadores.

**Resultados.** C3 y R2 llegaron al Top-10 en 973,90 y 850,32 s. Se
reabrieron E0–E3 y el final. Las tres preguntas de cada una fueron
deterministas tras los vetos de MemoryGuard. Las seis reservas DQ se
cerraron sin publicar la salida nativa. Hubo tres respuestas informativas.
CT2L produjo cinco cálculos físicos y tres actualizaciones por identidad
exacta. En C3 se recuperó la misma sesión de navegador después de la
segunda respuesta. La [partición de latencia](LATENCIA_Y_RESIDENCIA_1312.md#partición-desde-el-registro-hasta-chromium)
conserva esa incidencia y el solapamiento entre presión vigilada y cotejo.

La serie textual nativa R2 E0–E3 conservó curvatura, color y disposición.
La unidad de C2, antes rechazada, admitió el mismo bruto tras una corrección
trazable de la relación partitiva y la conservación del sustantivo ambiguo.
Se preservan dos paradas de Qwen por PSI, con expedientes sucesores de
identidad distinta. Los 27 cierres incluyen 19 éxitos nativos y ocho
paradas. Un éxito nativo no garantiza la admisión semántica.

**Alcance.** En reproducción se levantó un aviso en R2 E3 y se cambiaron
dos prioridades de respaldo. Ninguno de estos cambios sustituye lo medido.
El [inventario de configuración](PERFIL_EXTERIOR_1312.md) conserva huellas
diferentes. En la copia factorial se mantienen ocho brazos funcionales y
cero protegidos. Los 104 controles de B-11 están integrados en la simulación
del perfil. No se asigna a esta pareja independencia, precisión geográfica
ni acreditación del objetivo de 600 s.

[Cierre y artefactos](EXPERIMENTS.md#cortes-de-desarrollo-del-12-y-13-de-diciembre) · Reproducción CPU (evidencia local)

## 2026-12-13 · Disponibilidad de DQ en GB10 tras el corte de las 14 h

El [diagnóstico retrospectivo](LATENCIA_Y_RESIDENCIA_1312.md#diagnóstico-físico-posterior-a-las-14-h)
reconstruyó 718 muestras de 24 despachos de C3 y R2. Los seis vetos
ocurrieron después de entrar en generación. El
[control V05 en C3](LATENCIA_Y_RESIDENCIA_1312.md#control-de-disponibilidad-en-c3)
usó un solo contexto conocido, comprobación adicional de memoria libre
y recuperación de páginas, con las tareas pesadas propias fuera del ensayo.
Se conservaron los límites, la admisión y la revisión aislada. Las 125 muestras
de DQ en cuatro despachos fueron limpias.

El primer literal preguntaba por las plantas del edificio «más alto».
El control estructural lo rechazó con `grounded_options_or_neutral`. Las
tres publicaciones posteriores preguntaron por material, color y forma.
El observador sintético respondió sobre las dos primeras y se abstuvo en
la última. Se mantuvo la sesión tras la interrupción del navegador.
El Top-10 llegó en 1.045,20 s. Se conciliaron 14 operaciones. El resultado
mide disponibilidad en un caso y carece de independencia para el piloto.
No permite atribuir causalidad a la intervención ni acreditar geolocalización.

Resultados por serie (evidencia local)
· Reproducción (evidencia local)

## 2026-12-13 · Continuidad tras la redistribución

Se contrastó la propuesta de composición con el control ordinario C3 E1, los 580 registros de planificación, cuatro interrupciones simuladas entre hijos y el historial de rechazo. [Condiciones y resultados](LATENCIA_Y_RESIDENCIA_1312.md) · [Regresión y restauración](../fases/06_analisis_documentacion/Reproducibilidad/README.md). La preselección de dos expedientes públicos de desarrollo sigue sin admisión, permisos ni inferencias. El cotejo de las galerías y la copia temporal verificada se hicieron sin alterar la activación. La simulación factorial conserva el perfil y las discrepancias con la copia ordinaria. Se retienen los fallos de la primera restauración y el contraste de la dependencia FreeText histórica. Ningún resultado acredita un recorrido protegido.

## 2026-12-13 · Segundo corte local de organización y verificación

Se cotejaron las galerías con el cargador conjunto y se rechazaron alteraciones de sello en una copia temporal. Las dos series históricas de pruebas volvieron a disponer de datos y entorno. El análisis de C3 E1 confirmó las dos transiciones ordinarias y la falta del pico de CT2L. La cohorte sintética y la simulación factorial se mantienen separadas de la acreditación física. Los fallos de preparación y el resultado por selección constan en el informe de regresión (evidencia local).

## 2026-12-13 · Cierre de CT2L y equivalencia de efectos ordinarios

Sobre el checkpoint aceptado (evidencia local) se probó el punto de lectura de cgroup v2 tras salir el proceso y antes de emitir el acuse. La sonda mecánica (evidencia local) ejecutó únicamente `/usr/bin/true` en una unidad transitoria propia. Leyó el contador y confirmó la retirada del grupo. No hubo modelo ni pico de CT2L. El bucle candidato se ensayó con datos de prueba, incluido el caso de lectura ausente. Planes sin emisión (evidencia local).

La primera copia de contraste factorial mezcló importaciones de la raíz y de la copia. Se conserva el fallo (evidencia local). Tras separar las rutas de importación se verificó la misma salida en ordinario (evidencia local) y factorial (evidencia local) para tres archivos de sesión. El proyector PGX reprodujo las doce salidas, con cuatro proyecciones y ocho recuperaciones físicas de origen. Se contrastaron seis respaldos de nivel B contra sus vetos. La relectura de prefijos y las pruebas de integración usan archivos temporales. No implican recuperación protegida. Los 104 controles negativos previos mantienen su alcance. [Resultados y límites](TFG_COMPLETION_ROADMAP.md#acreditación-exterior-tras-el-segundo-corte).

## 2026-12-13 · Control de E1 y enlaces con el observador

El cargador genérico rechazó los prompts base v5 y de unidades v11 archivados de R3. En una copia aislada se verificaron las fuentes originales de Qwen y el tokenizador CLIP. Se reconstruyeron dos veces ambas entradas de E1 sin modificar la consulta. Trece alteraciones de control quedaron bloqueadas. En C3 se rechazaron cuatro sellos divergentes y la ausencia del recibo cuando se exigió el pico. El diagnóstico de la traza ordinaria deja sin valor los contadores ausentes. Las ocho pruebas de E1 usan datos sintéticos.

Se cotejaron nueve paneles históricos por controlador con vistas de desarrollo ya aceptadas. Al cambiar la exclusión se conserva el contenido y varía el directorio. En los doce rankings del contraste cartográfico se mantienen los resultados y varía la huella de perfil. Se compararon las nueve solicitudes del observador ordinario y factorial en archivos temporales. Sin envíos, GPU, nuevas inferencias, valoraciones ni acreditación protegida. [Evidencias y alcance](TFG_COMPLETION_ROADMAP.md#continuidad-de-e1-y-del-observador).

## 2026-12-13 · Compatibilidad del cierre candidato de CT2L E1

El parche anterior falló en cinco pruebas de cierre (evidencia local) al leer `component` en planes genéricos sin ese campo. Se corrigió el [generador](../scripts/development_ct2l_peak.py) y se comprobó el enlace del recibo sintético con el comparador del ciclo. Un contrato CPU de CT2L incompleto queda detenido antes del acuse. El cierre de las demás etapas conserva su comportamiento.

Con la copia restaurada de `9ebcc8ca…` y los dos archivos de instrumentación y prueba actualizados, pasaron 21 pruebas del lector y 50 de cierre, E1 y composición con el parche aplicado. Se revirtió la copia y se comprobó la huella original. Registro (evidencia local) · Delta corregido (evidencia local) · Cotejo de planes y siete activos (evidencia local). Reproducir desde la raíz con `python3 -B .runtime/cierre-minimo-1312/ensayo.py` y los entornos locales conservados. Solo pruebas CPU con datos sintéticos y comprobación de archivos. Sin instalación, medición física, emisión ni calificación del ciclo.

## 2026-12-13 · Validación privada de la revisión y del análisis de tiempo

Se renderizaron por separado las nueve páginas A4 con Poppler y se inspeccionó cada página. El original de 4.531.390 bytes conserva SHA-256 `393814d964a46be79e528b7b254e82e8ac596b7d8006c7f89206c36922e12f40`. Se cotejaron 27 campos vacíos, la ausencia de acciones externas y 46 vistas. Las fichas privadas (evidencia local) usan el mismo origen verificado. En Chromium 159.0.8154.6 sin red se inspeccionaron nueve capturas, textos, historial, orden, ampliación y huellas JPEG, con 3, 7, 6, 5, 7, 3, 5, 5 y 5 vistas. Se comprobó el ancho de 390 px en las nueve fichas. Guardado, recarga, exportación parcial, cierre, importación y rechazo de copia incompatible se probaron en un formulario sintético sin imágenes ni identificadores reales. Cero valoraciones del titular. El formulario de custodia (evidencia local) exportó en la prueba el mismo objeto pendiente, cuatro valores nulos. Sin admitidos nuevos. Registro del navegador (evidencia local).

Se verificó en copia limpia el [analizador](../fases/06_analisis_documentacion/latencia_factorial.py) con un bloque artificial por escenario y sin lecturas de GT. Ocho controles de tiempos y uno de cierre de desarrollo. Se cotejaron las 29 diferencias del espejo (evidencia local), sus 96 archivos y tres ajustes. Cuatro comprobaciones de integración simulada verificaron recuperación sin segunda concesión, prefijos de ocho variantes, reanudación tras pausa y fallback exacto. Los tiempos artificiales comprueban aritmética. No estiman rendimiento de producción. Reproducción (evidencia local) y registro de pruebas (evidencia local). Cero modelos, lanzamientos protegidos y ejecuciones oficiales. Se conserva la [decisión de latencia](LATENCIA_Y_RESIDENCIA_1312.md#decisión-del-titular-al-cierre-del-13-de-diciembre).

## 2026-12-13 · Contraste de nueve propuestas y controles de continuidad

El [análisis de DialogueVPR](../fases/05_experimentos/DialogueVPR/README.md#contraste-de-los-nueve-vetos) se vinculó a los nueve paquetes originales, los prefijos y los recibos de liberación. Se reconstruyeron las dos exportaciones a partir del mensaje, con las huellas suministradas. La confirmación del titular se archivó aparte. Fijación previa de Astra a las 19:09:25 UTC, SHA-256 `65ad8b6258e2cfcd01bd227685d0e2569ce9036fe9a11940112a00bc429d1a57`. Las valoraciones y las fuentes de desarrollo se conservan en privado. La coincidencia no autentica la autoría.

El cotejo de orígenes y series (evidencia local) comprobó los originales publicados en Commons por SHA-1 y tamaño declarados y calculó SHA-256 de archivos y píxeles. Los SHA-256 de foto del recibo corresponden a los JPEG de 960 px. La propuesta anterior incluía la secuencia de Retiro, pero omitía los identificadores individuales de proveedor y las huellas exactas de los originales. Ambas carencias están cubiertas en una propuesta inactiva. Se añadieron 13 identificadores, 13 huellas SHA-256, 16 huellas perceptuales y 32 enlaces. El filtro afecta a una miniatura adicional entre 85. Los nueve paneles históricos (evidencia local) conservaron 32 vistas en ambos controladores y cambiaron de clave. Se reprodujeron las doce transformaciones del control anterior. No hay prueba en paneles nuevos ni ratificación de independencia.

Se verificaron seis [sectores históricos](../fases/05_experimentos/Calibraciones/README.md#cobertura-digital-de-los-seis-sectores). La plantilla vacía devuelve cero posiciones y quince pares sin datos. Las pruebas sintéticas comprueban radios, estratos, unidades, umbral, pares ausentes y privacidad.

El lector de desarrollo aceptaba una reserva alterada a la vez en origen y destino, y también un cambio en la respuesta guardada. Se corrigió el vínculo con las respuestas y la proyección de las 1.671 filas. En cada perfil las cuatro proyecciones rechazaron cambios de pregunta, respuesta y reserva, y los seis respaldos rechazaron una reserva alterada. Se conservaron las doce salidas, los Top-10, los efectos y las nueve entradas del observador de tres sesiones archivadas. Regresión en copia (evidencia local) y simulación de ocho ramas (evidencia local). 429 pruebas en la copia ordinaria, 268 en el espejo y dos integraciones, con cobertura compartida. En el caso sintético de 256 candidatos se recuperaron ocho cierres, tres pausas antes y tres después de escribir la revisión. Hubo 104 controles negativos, 52 específicos de B-11. El caso largo verificó 27 posiciones. Sin llamadas reales, emisiones, activación ni acreditación B-11. Reproducción (evidencia local).

## Cortes de desarrollo del 12 y 13 de diciembre

La verificación de C1, el cierre exterior inicial y las ventanas de las 06:00 y 14:00 se conservan en este registro junto a los resultados y enlaces de cada fecha. Las versiones literales son recuperables en el paquete previo (evidencia local) según su índice (evidencia local).

- Control de C1 (evidencia local). Distinguir la interrupción de una respuesta guardada.
- [Continuidad de las ocho variantes](#2026-12-13--reproducción-exterior-y-continuidad-factorial-en-simulación). Mantener separados los actos del observador y la simulación.
- [Revisión hasta las 06:00](#2026-12-13--recorridos-de-desarrollo-fidelidad-y-custodia-hasta-las-0600). Los siete casos considerados legítimos en aquella lectura siguen identificados antes del contraste del titular.
- [Regresiones hasta las 14:00](#2026-12-13--dos-regresiones-de-navegador-y-unidades-de-qwen-hasta-las-1400). Conservar los resultados de navegación y el manifiesto ordinario de aquella ventana.

## 2026-12-13 · Comprobación de alcance y depuración antes de la integración

El [análisis de las reglas](../fases/05_experimentos/DialogueVPR/README.md#alcance-del-referente-y-del-recuento) parte de dos fallos en diez controles con enunciados diferentes de los del titular. Tras la corrección pasan 264 pruebas dirigidas, incluidos los controles de recursos, historial y utilidad. La batería limpia se ejecuta en CPU con una copia del perfil factorial, sin invocar DQ ni dispensar permisos. [Criterios y pendientes](TFG_COMPLETION_ROADMAP.md#condiciones-permanentes-para-pr-1-y-congelación).

Se verificaron 1.723 archivos de los destinos cartográficos y 1.757 en operación. El orden, las huellas y la matriz de 1.671 × 768 se conservan. Se retiraron 28.081 copias de archivos de trabajo repetidos o intermedios de validación tras comprobar su recuperación individual. La eliminación de 26 programas de cierre puntual excluye los módulos de operación y los validadores de campañas. Las ejecuciones históricas conservan sus artefactos, resultados y procedimientos originales en los cortes correspondientes.

## Preparación autónoma previa a la campaña

13 de diciembre de 2026. Base de Git `76a29c0f44285443eac47ca37a58c8c9b7d54c79` con cambios locales previos. La instantánea privada de código y pruebas usada en la última extracción tiene SHA-256 `aa73a7cbb4dfec1221f1e6636005dce94cc88d75a69d4e8c1b727a39c76a023a`. El estado actualizado y los límites de la autorización figuran en el [ROADMAP](TFG_COMPLETION_ROADMAP.md#cierre-simplificado-y-orden-vigente).

- **Reservas.** Con dobles de desarrollo se interrumpió la publicación y se recuperó la misma reserva. Se recorrieron 18 posiciones y se ensayaron veto, caducidad, cambios de sello y revocación. En la primera copia limpia siete pruebas creaban montajes bajo una ruta reservada. Se corrigió el directorio temporal de las pruebas, manteniendo el veto. Sin emisión real.
- **DialogueVPR.** El perfil de contraste de [integración](PERFIL_EXTERIOR_1312.md) rechazó alteraciones en 96 fuentes, tres configuraciones, siete variables y cuatro atributos de autoridad. Dos controladores reprodujeron la preselección histórica con nueve paneles, 32 vistas y 12 comprobaciones de exclusión. Hay repeticiones. La propuesta permanece inactiva. No se admitieron casos ni preguntas.
- **Factorial.** Ocho cierres recuperados, tres reaperturas pendientes de revisión y tres con dictamen escrito, 22 posiciones lógicas y tres observaciones simuladas. El control de B-11 devuelve `certifies_b11=false`. El [ejercicio sintético](../fases/05_experimentos/Evaluacion_factorial/README.md) cerró 17 + 383 + 0 filas nuevas. Los 400 terminales conservaron sus huellas. Se verificaron 50 identificadores, ocho variantes, 200 filas por región y 128/144/128 por longitud. Se generaron tablas, CSV, JSON y SVG. Sin cohorte oficial.
- **Datos.** Las 21 referencias propuestas coinciden con los originales. Se compararon 1.723 archivos locales y 1.757 operativos con sus inventarios, el orden de los 1.671 candidatos y la matriz completa. Dos alteraciones fueron rechazadas. Activación pendiente. En [calibración](../fases/05_experimentos/Calibraciones/README.md) la plantilla vacía dejó los 15 pares sin datos y cero cámaras acreditadas.
- **Regresión en limpio.** Instalación de dependencias fuera de línea, comprobación de compatibilidad, 81 puntos de entrada y siete configuraciones Compose. Se superaron 1.977 pruebas CPU con 69 subpruebas, siete de cohorte sintética, tres de cartografía, 82 históricas, 76 de frontend y su compilación, 311 con 39 subpruebas sobre el perfil factorial de simulación y cuatro de E0 en CPU. Hay solapamiento entre grupos. La suite histórica usa el contrato de FreeText del commit `f0666a0aa645c42d744a74d245a60402c4c5ea16` con huella comprobada. La API actual no admite ese parámetro de las pruebas antiguas.
- **Duración.** El [presupuesto](LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-provisional-de-los-50-bloques) se reproduce con dos escenas previas y 72 recibos de liberación. Falta medir la versión que se congele. Ninguna prueba de este corte acredita una sesión protegida nueva.
