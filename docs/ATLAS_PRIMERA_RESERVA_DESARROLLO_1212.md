# Primera reserva protegida de Atlas en desarrollo

<a id="siguiente-intervención-del-titular"></a>

## Ventanas de GPU en desarrollo

**Estado posterior a la autorización del 15 de diciembre.** Se completaron la sonda compartida (evidencia local) y el E0 con cierre CUDA (evidencia local) con el operador de desarrollo, sin cambiar el perfil cargado ni reiniciar servicios. El comparador no validó dos relaciones. [Resultados y límites](EXPERIMENTS.md#coexistencia-física-en-desarrollo-y-promoción-de-madrid). Ambas sondas y las reservas de E0 están consumidas. Se retiró la vía de reemisión. El titular solo necesita la [intervención de red](../fases/04_integracion_ia/Observador/README.md#intervención-agrupada-de-pgx) cuando se disponga del control exterior. Las alternativas y tiempos que siguen explican la planificación anterior. No ejecutar de nuevo esos pasos.

### Plan histórico del 15 de diciembre

El 15 de diciembre se identificó un único contexto anterior de `unsloth-studio` mediante el PID del contenedor y del proceso CUDA. Serie de 65 lecturas (evidencia local) en 67,005 s con 170 MiB constantes, utilización de GPU y memoria del 0 % en cada muestra y mínimo disponible de 112,81 GiB en la GB10. El [modo Default de NVIDIA](https://docs.nvidia.com/deploy/nvidia-smi/index.html#compute-mode) admite varios contextos. La observación no identifica el origen del error 304 ni garantiza inactividad entre muestras.

**Diagnóstico.** El veto absoluto proviene de la admisión y la verificación de retorno a cero del perfil protegido. Es conservador para la capacidad observada. Tiene valor para la atribución de consumo, la detección de procesos residuales y el control experimental. El aislamiento de archivos, red, identidades y cgroups, el límite de memoria y StageLease del TFG se mantienen en ambas vías. No hay un requisito del controlador de vaciar la GPU durante varios días.

**Opción aplicada en desarrollo.** [Política de coexistencia acotada](../src/tfg_phase0/pgx_shared_gpu.py) con ventana, autorización ligada a la huella y comprobación del fondo al cerrar.

El recuento y los MiB no identifican por sí solos a un proceso que sustituya a otro con igual asignación. Tampoco separan el porcentaje de trabajo simultáneo. PGX debe confirmar que puede mantener ese fondo estable y aceptar este límite de atribución. No se propone acceso del trabajador a procesos ajenos. El [supervisor](../scripts/pgx_supervisor_service.py) admite como candidato una ventana independiente `development_gpu_window` ligada al permiso de derivación, con estabilidad continua. No hereda la sonda. Antes de promoverlo, verificar también desde el UID del servicio que puede realizar todas las lecturas del driver, el arranque y la recuperación. Mantener el veto por defecto y las reservas separadas para refinamientos.

**Alternativa descartada para estas pruebas.** No se solicitó exclusividad ni cambios en servicios de otros proyectos.

| Tramo | Reserva orientativa |
|---|---|
| Sonda sin pesos | Preparación medida en 22,77–23,00 s. Dos ventanas de cinco lecturas cada 2 s y una de salida suman al menos 24 s de espera. Con 60 s de trabajador, unos 107 s más coordinación. Prever 3 minutos y disponer de 5 si se retrasa el cierre. |
| Nuevo Qwen E0 tras recalificar | Otra ventana. Para planificar, 60 s de estabilidad, hasta 240 s de trabajador y verificación de liberación. Reservar unos 6–7 minutos más la preparación y la revisión que falten. |
| Recuperación y etapas siguientes | CT2L usa CPU FP32. El perfil actual también comprueba ocupación durante su operación. Prever otro tramo similar si conserva esa exigencia. DQ dispone de hasta 300 s por intento. Los refinamientos tienen su propia reserva. |

Son márgenes de planificación. El único límite inferior de la sonda identificado por temporización son los intervalos obligatorios más trabajo efectivo. No existe aún una duración observada de un bloque protegido completo. Las ventanas pueden separarse. La campaña actual necesitaría cumplir la política vigente en cada etapa vigilada, incluidas sus liberaciones. No se exige inactividad externa durante pausas sin operación. Compartir en campaña requiere validar antes la atribución, la estabilidad, la comparabilidad de latencias y un permiso específico tras congelar. La opción de desarrollo carece de autoridad oficial.

## Candidato de aislamiento del 15 de diciembre

**Carga completada a las 15:26:49 CET.** El perfil temporal [atlas-tfg-cuda-v1](../config/pgx_custody/atlas-tfg-cuda-v1.apparmor) está en modo obligatorio. Huella SHA-256 `ee97ed609bbed861dfcf225ea6090dede00a341f778c4c1ce2936733e7dd037b`. La carga administrativa ya se hizo. El estado de lectura (evidencia local) y el cierre (evidencia local) permiten cotejar la etiqueta, los servicios y la versión de controlador. El fallo 304 de V04 se conserva como terminal consumido y liberado.

El [montaje](../scripts/pgx_mount_worker.py) aplica el perfil mediante `aa-exec` para GPU. El permiso de escritura de [comm](https://man7.org/linux/man-pages/man5/proc_pid_comm.5.html) opera en el árbol de tareas del propio proceso. El nombre del líder queda protegido también por su alias en `task`. Las entradas de control son de lectura. El registro privado de systemd conserva dos descriptores de salida con `O_APPEND`, verificados contra el mismo inode. La ruta interior queda en solo lectura. En CPU se mantiene el montaje anterior.

**Resultado de las sondas.** La [prueba del namespace](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_mount_worker.py) y el montaje completo sin pesos (evidencia local) acreditaron escritura y relectura en un hilo propio. Se denegaron ambos nombres del líder, los dos ajustes de OOM, memoria, atributos, planificación y borrado de referencias. Sin el perfil también se denegó el cambio del hilo. Se probaron tuberías y salida de unidad de usuario, PID, mapas de UID, DQ56, capacidades nulas, testigo excluido y retirada del montaje. Este resultado corresponde al operador de desarrollo. No acredita todavía el lanzador de sistema de Atlas ni `torch.cuda.init()`.

1. Conservar el alcance exclusivo actualizado (evidencia local) y contrastar el inventario del intérprete con el de la futura entrega. La [sonda supervisada](../fases/04_integracion_ia/Infraestructura/scripts/run_pgx_cuda_driver_probe.py) admite `--prepare` con un archivo privado nuevo. Verifica 22.172 archivos, incluidos los dos sellos de Python antes y después de la actualización de Ubuntu. Un cambio de fuentes exige preparar otro alcance.
2. Solo para la alternativa exclusiva, en una ventana libre de contextos CUDA externos, comprobar StageLease, exclusión del pipeline y ausencia de modelos en Ollama. El operador autorizado puede ejecutar el bloque inferior exclusivamente para la sonda sin pesos. Vuelve a verificar los montajes y el preflight antes de emitir la autorización nativa de cinco minutos. Un paquete existente impide repetir el lanzamiento. Ante un fallo conservar el paquete y conciliar el estado antes de seguir.
3. Exigir inicialización única, GB10, BF16, ATS, cierre y liberación verificados. Recalificar el montaje y las fuentes con custodia y el intermediario de sistema. Solo entonces emitir un E0 nuevo de desarrollo por la vía autorizada. Verificar texto antes de CT2L. No repetir designación, publicación, continuación ni consumo de V04. R3 permanece aparte.

```bash
PYTHONPATH=.:src:backend:scripts:tests \
  .runtime/mvp-general-development/ventana-1400-1312/entorno/bin/python -B \
  fases/04_integracion_ia/Infraestructura/scripts/run_pgx_cuda_driver_probe.py .runtime/atlas-pgx-1512/exclusiva.json \
  --run-approved-sha256 3641a5ee06a7f87a2f42bd34e89aa10eb06de330cf2ea1bb3243f1517b467571
```

**Restauración.** Se comprobó la desaparición de ambos procesos de prueba y de sus montajes. La etiqueta no se asigna a un ejecutable global. El perfil sigue cargado para la calificación pendiente. Si se abandona el ensayo, administración debe comprobar que ya no hay procesos asociados y validar la huella con `bash .runtime/cierre-1512/cargar-perfil.sh --comprobar`. Para retirarlo, usar `sudo /usr/sbin/apparmor_parser -RK config/pgx_custody/atlas-tfg-cuda-v1.apparmor` y comprobar que la transición explícita ya falla. No se ha ejecutado la retirada. Véanse la [sintaxis](https://manpages.ubuntu.com/manpages/noble/man5/apparmor.d.5.html) y el [analizador](https://manpages.ubuntu.com/manpages/noble/man8/apparmor_parser.8.html).

## Cierre del 14 de diciembre de 2026

**V04 protegida detenida y liberada.** La reserva inicial caducó sin despacho a las 00:09:22 CET. Su sucesora se publicó una vez a las 09:50 y se consumió una vez. No repetir ninguno de los bloques iniciales, la emisión ni la continuación. El fallo de Qwen impide pasar a CT2L.

La sonda de aislamiento pasó. El primer bloque se detuvo antes del consumo porque volvía a exigir la ausencia del directorio temporal que acababa de crear. Se conservó la publicación y se movió el cotejo de ausencia al instante anterior a la preparación. El bloque de continuación exigió la misma operación, la misma autorización, los recibos de origen y publicación y las 179 lecturas exactas. No incluía funciones de emisión.

El runner verificó `PENDING → PREFLIGHT_OK → PENDING` y consumió solo Qwen E0. La observación de estabilidad pasó con 33 muestras. A las 09:56 la inicialización de CUDA terminó con error 304. El supervisor devolvió `FAILED`, liberación verificada y cero consultas. Duración desde la reanudación de 41,927 s. Se verificaron las dos unidades restauradas, sus sockets, el cgroup retirado y la disponibilidad del 8080. Conservar el checkpoint `782d06510e37614b65a837b130ef08dc77172b42502c0f0062e770769bfa6801` y el recibo de despacho `b4bb4c8375dfb74f1e5849ee153389fd6cf8c90c86f12b7ecffbc3437965c8a8`.

El [diagnóstico de CUDA](EXPERIMENTS.md#cuda-en-el-montaje-protegido-de-v04) reprodujo el fallo en una sonda local. El candidato detecta el problema antes de consumir el permiso. Sigue pendiente acreditar una vista compatible y una sonda supervisada sin pesos, conservar el veto en custodia y obtener un permiso nuevo para una operación de desarrollo distinta. Ninguno de estos pasos permite reusar la operación gastada.

## Recuperación de servicios el 15 de diciembre

Las cuatro unidades del sistema estaban cargadas e inactivas tras el reinicio, sin arranque automático. A las 12:46:11 CET el titular arrancó inventario, lanzador y supervisor. La preparación del observador se detuvo con FileExistsError en la apertura exclusiva de `custody-probe.txt`. El intento de generar un informe de error en un directorio de solo lectura fue posterior. Se conservó el archivo reconocido, por su propietario, como `custody-probe.1797335261949604082.prev`. El arranque del observador quedó verificado a las 12:47:42. Las cuatro unidades (evidencia local) estaban activas. La sonda del observador (evidencia local) registró UID 995, acceso a literal y vista, diez denegaciones de lectura y doce de escritura. Figuran el GT de desarrollo y el proyectado entre las denegaciones.

En el [candidato](../scripts/pgx_accept_custody.py) solo el observador archiva el testigo anterior si es un archivo regular privado propio, de contenido exacto, sin enlaces ni sustitución del destino. Se exige de nuevo la creación exclusiva y el control de denegaciones. Se verificaron arranques sucesivos y rechazo de sustituciones en un directorio temporal (evidencia local). La versión instalada sigue necesitando el archivo libre en el próximo arranque. No se reiniciaron los servicios para probar el candidato. Los sockets del inventario, lanzador y supervisor fueron visibles desde la cuenta de trabajo. La cuenta no tiene acceso al socket del observador. El modo `custody_only` no permite observación generativa ni acredita B-11.

## Comprobación del candidato el 15 de diciembre

La [sonda ampliada](EXPERIMENTS.md#cuda-en-el-montaje-protegido-de-v04) sigue rechazando la vista anterior antes de consumir permisos. Se comprobaron también tres denegaciones de escritura, manteniendo el montaje y la unidad instalados. Para una operación de desarrollo distinta se requiere una vista de GPU aprobada con permiso limitado al nombre del hilo propio, comprobar el aislamiento y las denegaciones, recalificar el montaje con la versión instalada de NVIDIA y validar la inicialización de CUDA supervisada sin pesos. La recuperación de la interfaz personal no acredita este cambio para Atlas.

## Designación local y reserva acotada del 13 de diciembre

**Reserva publicada el 13 de diciembre de 2026.** El administrador completó la recuperación. El gestor de sistema verificó el aislamiento y la credencial antes de emitir. El emisor efímero terminó correctamente. Se cotejaron la autorización, el montaje, la reserva única, la publicación y la alineación de las tres configuraciones. El runner consultó `PENDING` y el cotejo local de las 22:42 CET no detectó lanzamiento. Conservar la copia de las configuraciones y la delegación inactiva. No repetir la instalación, emisión ni publicación.

El ticket inicial permitía el consumo por `atlas-runner` (UID 994) mediante el supervisor para Qwen E0 de desarrollo. Caducó el 14 de diciembre a las 00:09:22 CET. El cliente exige más de 300 segundos disponibles antes de despachar. Ante caducidad, terminal previo, divergencia, veto o ausencia de liberación, conservar el diario y conciliar. Una parada de texto impide avanzar a CT2L. Una consulta válida requiere una autorización nueva para la recuperación. Ningún resultado de la sonda acredita una variante completa.

### Interrupción previa al consumo

El 13 de diciembre a las 23:02:29 CET el cliente conservó el checkpoint `6e8021d38ebd7bbccd39a692e4604be4afa7c339c3945fca8d4b0ed44c455c68` y la detención `WORKER_INTERRUPTED`. El supervisor devolvió `PENDING`. No se encontró reserva de consumo del despachador, inicio nativo ni resultado liberado. `liberada=false` indica ausencia de un recibo de liberación. La reserva de publicación y la intención privada del cliente tienen funciones distintas.

La validación de la instantánea de Qwen en la vista efectiva del supervisor falló por ausencia del directorio. La unidad solo veía StageLease bajo `/home`. El cliente de conciliación exige que el UID 994 coteje el motivo privado con el rechazo del supervisor antes de cambiar nada. Si el motivo no coincide, se conserva la interrupción. El administrador puede habilitar únicamente las 179 lecturas cotejadas con el plan, el sello del decodificador y el montaje. No se incluyen los cinco fragmentos de pesos. Se conserva el aislamiento del directorio personal.

El 13 de diciembre a las 23:16 el runner cotejó la interrupción y confirmó `PGX_REQUEST_OR_STATE_REJECTED` antes de consumir el ticket. Los dos arranques de las 23:16:30 y 23:17:36 fallaron con `PGX_SOCKET_ALREADY_PRESENT`. El mensaje de restauración del primer procedimiento de conciliación era incorrecto. Se retiraron los archivos temporales, pero el supervisor quedó en `failed`. El operador archivó el único socket inactivo de la unidad tras comprobar la identidad, ausencia de procesos y respuesta `ECONNREFUSED`. Se conservaron los diarios. El arranque ordinario requiere autenticación administrativa en PGX.

El [despachador](../src/tfg_phase0/pgx_supervisor_dispatch.py) del proyecto conserva el control del inodo, permisos, propietario y cambios del socket sin depender de la fecha de acceso. La instalación sellada sigue con su código original. El procedimiento sucesor local `tfg-v04-socket` coteja el UID y PID del servidor mediante `SO_PEERCRED`, la instancia de systemd y los montajes. Solo retira un resto de esa instancia tras parada verificada y rechazo de conexión. Tras una parada sin consumo o con terminal conciliado, exige una comprobación efectiva del supervisor restaurado.

El 13 de diciembre a las 23:35 CET se verificaron el socket, la vista de 179 lecturas y la restauración del supervisor original. El runner volvió a recibir `PGX_REQUEST_OR_STATE_REJECTED` en la prueba de transporte. La actividad del socket y directorio de estado del lanzador concuerda con la llegada de la petición. El directorio de sondas seguía sin cambios. No aparecieron reserva del despachador, inicio nativo ni salida de Qwen.

La unidad del [lanzador](../config/pgx_custody/atlas-tfg-launcher.service) permite cinco capacidades. El proceso tenía `CapBnd=0xe3` y `CapPrm=CapEff=0x63`. Le faltaba `CAP_SETUID` para pasar de root al usuario de trabajo antes de consultar el gestor. El error público agrupa varias excepciones. El diario no permite atribuirle una excepción privada concreta. El [código del proyecto](../scripts/pgx_launcher_service.py) comprueba ahora el contexto efectivo antes de servir. El paquete instalado conserva la versión sellada.

El procedimiento local `tfg-v04-lanzador` exige reproducir la denegación sin ese permiso y probar el descenso a UID y GID 1000 sin grupos adicionales ni capacidades efectivas, permitidas, heredables o ambientales. Antes de cambiar servicios comprueba el gestor y el montaje en una unidad transitoria. Si se necesita un ajuste de arranque, se limita al permiso declarado para el cambio de identidad. Se eliminan los conjuntos ambiental y heredable antes de entrar en Python. Se conservan el límite de capacidades, `NoNewPrivileges` y las restricciones del servicio.

A las 23:50 CET el control y la base devolvieron `DESCENSO_EPERM`. El arranque acotado alcanzó `DESCENSO_OK` y `GESTOR_OK`. La comprobación de aislamiento falló antes de reiniciar servicios. La prueba desechable reprodujo `EINVAL` al montar el árbol de bibliotecas con una máscara interior sobre los módulos. El código instalado descarta el detalle de la salida de error del hijo, por lo que queda por confirmar la causa en la unidad de sistema. El procedimiento sucesor `tfg-v04-aislamiento` conserva la protección del kernel, proyecta las bibliotecas necesarias sin módulos en un único árbol de lectura y exige que pase la sonda antes de intervenir. No cambia las bibliotecas del sistema, el montaje sellado del trabajador ni la autorización.

Solo el UID 994 puede conciliar el mismo ticket con la intención y el checkpoint previstos. Se exigen preflight conjunto y segunda lectura pendiente. Se preservan el checkpoint y los eventos originales. Máximo de una ejecución sin reintentos nativos. Se comprueba la ausencia de actividad o una liberación concordante antes de retirar la vista temporal y restaurar las unidades. Si hay una reserva sin terminal, conservar el estado para conciliación. A partir de las 00:01 CET del día 14 el bloque rechaza el inicio. No usar los bloques anteriores ni volver a emitir.

### Relevo de V04 el 14 de diciembre

A las 23:59:35 CET del día 13 la sonda de sistema confirmó el descenso de UID y el gestor. Superó las bibliotecas y falló con `EINVAL` en la línea 189 del trabajador instalado, al montar el cgroup. En el espacio de montajes del lanzador se observó un submontaje escribible de `memory.pressure` en un cgroup de solo lectura. En una unidad de usuario desechable se reprodujo el fallo y se comprobó la corrección. La vista de bibliotecas se retiró. Los dos servicios originales siguieron activos, sin reserva del despachador ni actividad nativa de E0.

El bloque privado `tfg-v04-relevo` exige el vencimiento anterior y la consulta desde UID 994. Conserva el ticket, los registros, el paquete, la intención y el checkpoint interrumpido. `PENDING` por sí solo no acredita vigencia. El ajuste temporal del lanzador usa `MemoryPressureWatch=skip` para omitir el montaje escribible que el proceso Python no utiliza. Exige `MemoryAccounting=yes`, `ProtectControlGroups=yes` y la lectura de PSI del cgroup y del host. El supervisor conserva la vigilancia, los límites y los vetos de memoria.

Solo tras la sonda sin inferencia y la comprobación de la credencial puede el runner producir otra solicitud de desarrollo para la misma entrada. La delegación nueva dura 90 minutos y permite una sola operación E0 de 240 segundos y 32 GiB sin reintentos. Cambian el UUID de operación y sus huellas derivadas. El emisor dinámico, el operador, el publicador y el runner mantienen sus funciones separadas. Las configuraciones de autoridad se proyectan en lectura dentro de las unidades. La restauración requiere ausencia de actividad o recibo terminal concordante. La acreditación sigue pendiente hasta recibir evidencia de sistema.

### Antecedentes de la autoridad

**Origen de la autoridad.** El [instalador del proyecto](../scripts/pgx_install_operational_base.py#L135) genera la aceptación inicial de Atlas sin operaciones. La huella de los bytes de esa aceptación coincide con la autoridad inicial en el supervisor instalado y en la solicitud conservada. El [contrato de derivación](../src/tfg_phase0/pgx_trajectory_scope.py#L129) coteja manifiesto, sesión, autorización, vigencia y formato de la huella. El [libro](../src/tfg_phase0/pgx_derived_ledger.py) y el despachador fijan la huella del permiso. El [control nativo](../research/dq_pilot53_supervisor.py#L77) coteja además el plan individual. El recibo de custodia documenta la separación de cuentas y recursos. Ninguno de estos artefactos nombra un firmante externo ni contiene una delegación inicial para ejecutar E0.

La designación compete al administrador autorizado para dirigir estas unidades y conceder el uso de los recursos de PGX. Si la delegación del titular incluye ambas funciones, puede realizarla localmente. La mera pertenencia a un grupo, la titularidad académica y el acceso a sudo no demuestran ese alcance. Las políticas del host conservan su fuerza. El procedimiento usa autenticación local y una delegación escrita por root. El [emisor](../fases/04_integracion_ia/Infraestructura/emisor_atlas.py) se ejecuta con identidad dinámica separada, sin red ni acceso al runner, con la delegación entregada por systemd y salida por canal privado. El instalador comprueba identidad, operación y artefactos. No confiere capacidad de emisión al runner.

<a id="reanudar-una-instalación-parcial"></a>

### Recuperación completada de la instalación parcial

El 13 de diciembre a las 22:27 CET el administrador creó el directorio de delegación protegido por root y los tres archivos de instalación. Se verificaron propietario, modos y SHA-256 del emisor, entrada Qwen y catálogo. El directorio privado solo puede cotejarlo el administrador. No aparecieron autorización, recibo, montaje, reserva ni ticket. El segundo intento tomó la rama de activación. La prueba de ausencia de los dos directorios de la línea 35 devolvió 1 antes de instalar el aviso de error y antes de sudo. El modo de comprobación habría impreso su mensaje final. No utilizar el bloque inicial en este estado.

En systemd 255 se reprodujo el rechazo de la propiedad transitoria `RestrictAddressFamilies=none` al enviarla por separado. El validador de unidades estáticas no detectó esa incompatibilidad. El sucesor mantiene la red privada, la identidad dinámica, los dispositivos privados y las demás restricciones. Bloquea las llamadas de red con `SystemCallFilter=~@network-io` y `SystemCallErrorNumber=EPERM`. El gestor de usuario admitió la lista de propiedades y paró al intentar asignar la identidad dinámica. La sonda reducida de usuario, con entrada inocua, verificó tres denegaciones de sockets. La credencial de esa sonda no estaba montada en solo lectura. El procedimiento exige probar el montaje de solo lectura y la identidad dinámica reales en el gestor de sistema antes de emitir.

La ejecución de sistema superó la sonda. Se conservaron los tres archivos y la delegación anterior, cuya ventana de inicio había caducado. Root cotejó el estado parcial. Se utilizó una nueva delegación de 90 minutos en `reanudacion-v1` para una única llamada de hasta 240 s y 32 GiB, sin reintentos. Tras el respaldo se reiniciaron solo el lanzador y el supervisor. Se verificaron ambos controles y la consulta desde la identidad del runner. Los bloques del 12 de diciembre se conservan como antecedentes y no se deben ejecutar sobre esta reserva.

Las huellas SHA-256 del procedimiento ejecutado fueron `a38931995a22410ae38b4e393b2d7cca6b6faf65ba8c4469cd4c21569a4b2a2a` para `reanudar-v04.sh` y `d0345e360cf4f53f866f4900392553ec1c7b34a9e2c6d791be3b6ba9e8bc1d79` para `reanudar.py`.

## Estado comprobado el 12 de diciembre de 2026

El titular instaló y cotejó el cliente privado `root:atlas-runner 0640` con SHA-256 `7b20ab57be407884b07ede16d7cdc5ea6e0c824a854d8a2c9b7eb987f7f11d3d`. Las cuatro unidades están activas. La preparación y el cotejo coinciden byte a byte tanto para CLIP (32 posiciones sin CUDA) como para la solicitud de texto. Conservar `.runtime/diario-primera-v04.vR1FuLOr`, el UUID `ID_LOCAL` y la operación `ID_LOCAL`. **No repetir los bloques de instalación, preparación ni propuesta.**

La propuesta `qwen-e0` existe y su recibo se reprodujo con el release instalado. Se encuentra en `SEALED_FOR_APPROVAL`, con `approved=false`, sin cotejo de credenciales ni emisión, reserva o ejecución. El archivo `pending.json` describe el plan nativo. Falta el ticket publicado para comprobar `PENDING`. El manifiesto es `3e680f03aa71492c4869bc8aefb5e28fe04d7b4d7c3f7f7a332267ba7594f314`. El límite de texto es una llamada, 240 s y 32 GiB. Huellas y recibos contrastados (evidencia local).

## Antecedentes del procedimiento manual

**Calificación terminada y delta aceptado expresamente el 12 de diciembre de 2026.** El titular ejecutó el bloque temporal. Su recibo tiene SHA-256 `5ffbffd068b4dffdb21e9f2e159f225618d40d94fcdb66f5e70c730daf090aea`. El arranque bajo UID 994 abrió la vista en lectura, cotejó 1.671 candidatos, CLIP de 32 posiciones y el puerto de refinamiento. Cero llamadas y CUDA sin inicializar. El delta de ejecución aceptado es `51c50e1a416f43564a164556022f27d519b470f8539af96f9929eee19031e411`. Se conserva la decisión (evidencia local) y el parche (evidencia local). No repetir `titular.sh`, la solicitud ni el aprovisionamiento. La copia de integración se instala en un directorio nuevo del release con nombre `v04-<sello>`, mediante el bloque siguiente tras recibir la entrega. El release original conserva sus bytes.

### Entrega que debe solicitar el titular

La entrega manual solo corresponde a una autoridad que utilice el canal alternativo.

El **emisor de autorizaciones de la instalación Atlas en PGX** controla la autoridad y el catálogo de montajes. El operador local materializa el montaje. Root reserva y publica. El runner UID 994 consume el ticket mediante el supervisor. La instalación consultada no identifica un destinatario personal ni expone un servicio de solicitud o firma. Si el titular desempeña también el rol de emisor, debe actuar con la autoridad legítima y el material de publicación del despliegue. El acceso a sudo por sí solo no acredita ese rol.

Entregar por el canal administrativo de PGX la solicitud de revisión (evidencia local). Señala las rutas locales de `document.json`, `request.json` y `pending.json` y sus identidades. El emisor debe cotejar esos originales en la máquina y entregar al operador archivos nuevos, de lectura local, por un canal de confianza. Mantener el cliente privado, los permisos, la sesión y el diario fuera del chat. No transferir los pesos ni el tar.

| Entrega | Cotejo requerido |
|---|---|
| Permiso compuesto vigente | Manifiesto canónico `3e680f03aa71492c4869bc8aefb5e28fe04d7b4d7c3f7f7a332267ba7594f314`, UUID de V04, autoridad de origen verificable y vencimiento con margen para preparar y ejecutar E0. La reserva requiere como mínimo 240 s vigentes. |
| Autorización nativa y SHA-256 del archivo | Operación nativa `9140b84584ff2d7989419214b0f420a1937b5d3aad2a29d5aaa6a7520074627e`, plan `6b806084108bdd43cf76539b79723b3fdd35b42deaad1cd44018d5385f3c3cc3`, modo real, un lanzamiento y cero reintentos. El sello interior de la autorización y el del archivo son distintos. |
| Catálogo y SHA-256 del archivo | Bootstrap del lanzador instalado, aislamiento, rutas excluidas, directorio efectivo de paquetes, perfiles obligatorios y montaje revisado de `qwen-text` con intérprete, entrada e índice de pesos exactos. |

### Terminal única tras recibir la entrega

En la cuenta del titular y con el equipo libre, usar Bash desde el proyecto. El primer bloque comprueba los sellos sin sudo, sin emitir ni lanzar. Las cinco entradas son las rutas absolutas y los sellos recibidos. El emisor debe confirmar por el canal de confianza la procedencia del permiso compuesto.

```bash
set -euo pipefail
umask 077
cd $TFG_ROOT
export atlas_v04="$PWD/.runtime/mvp-general-development/continuacion-1500-1212/atlas-v04"
export atlas_v04_journal="$PWD/.runtime/diario-primera-v04.vR1FuLOr"
bloc="$PWD/.runtime/mvp-general-development/cierre-1212/atlas"
printf '%s  %s\n' 990ec1fbb8ee9ebf42e87d1f45a42d58aa15e82b0c7b71c00001c67cde7d5db6 "$bloc/TITULAR.sha256" | sha256sum --strict -c -
bash "$bloc/intervencion.sh" cotejar
read -r -p 'Ruta del permiso compuesto > ' atlas_e0_permission
read -r -p 'Ruta del archivo de autorización nativa > ' atlas_native_approval
read -r -p 'SHA-256 del archivo nativo > ' atlas_native_approval_sha256
read -r -p 'Ruta del catálogo > ' atlas_mount_catalog
read -r -p 'SHA-256 del catálogo > ' atlas_mount_catalog_sha256
export atlas_e0_permission atlas_native_approval atlas_native_approval_sha256 atlas_mount_catalog atlas_mount_catalog_sha256
bash "$bloc/intervencion.sh" entrega
```

Solo con `credentials_checked=true`, autenticarse una vez en esa terminal. El bloque de reserva instala la copia separada y llama al emisor local del libro para `qwen-e0`. La revisión de entrega previa y el recibo de reserva son distintos.

```bash
bash "$bloc/intervencion.sh" reservar
atlas_e0_record=$(cat "$atlas_v04_journal/emision.path")
atlas_reserva="$atlas_e0_record/reservation.json"
atlas_reserva_sha256=$(cat "$atlas_v04_journal/reserva.sha256")
```

Continuar en la misma terminal con [la alineación custodiada de las tres configuraciones](PGX_ACTIVACION_OPERATIVA.md#primer-permiso-de-consulta-tras-preparar-el-buzón-del-runner). Guardar el directorio de reversión de root y cambiar exclusivamente las tres huellas de autoridad por `approved_permission`. Comprobar ambos `--check-config` y los reinicios acotados del lanzador y supervisor con StageLease libre. **Para publicar usar solo el comando siguiente**. Incluye la consulta de estado bajo UID 994 y se detiene antes de la inferencia.

```bash
bash "$bloc/pending.sh" publicar
```

Tras una publicación ya registrada, usar exclusivamente `bash "$bloc/pending.sh" estado` para releer el ticket. Ante una escritura parcial, reserva previa, huella discrepante, unidad activa ajena o pérdida de vigencia, conservar el estado y conciliar con el emisor antes de cualquier reanudación. Evitar una segunda emisión. Si el emisor ha autorizado una sonda independiente, [cotejarla](PGX_ACTIVACION_OPERATIVA.md#sonda-del-despacho-instalado-con-reserva-intacta). La continuación de E0 requiere el ejecutor protegido con las rutas del delta aceptado, el ticket y la nueva autoridad, en el directorio de sesión original. El calificador de lectura no es un ejecutor. No habilitar aprobación automática ni un segundo puerto 8080. CT2L, OSM y VLM requieren sus propias reservas. Los apartados históricos que siguen no se ejecutan como parte de esta intervención.

## Registro histórico de aprovisionamiento

Los tres pasos siguientes están terminados para esta sesión. Se conservan para trazabilidad.

### Preparar el cliente privado

Ejecutar desde la raíz de este proyecto en la PGX con StageLease libre y el 8080 listo. El bloque usa los perfiles que anuncia el supervisor e instala exclusivamente el JSON ausente. El backend usa un socket privado y conserva la custodia del supervisor sobre StageLease. El preflight de VLM requiere además que el bootstrap instalado y el plan admitan el delta visual sellado. [Configuración de refinamientos](PGX_ACTIVACION_OPERATIVA.md#reserva-protegida-candidata-para-los-refinamientos).

```bash
set -euo pipefail
umask 077
cd $TFG_ROOT
sudo -v
systemctl is-active atlas-tfg-{launcher,supervisor,container-inventory,observer}.service
test -f .runtime/stagelease/lease.lock
flock -s .runtime/stagelease/lease.lock /usr/bin/test ! -e .runtime/stagelease/owner.json
atlas_cuda_pids=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)
test -z "$atlas_cuda_pids"
curl -fsS http://127.0.0.1:8080/api/v1/health/ready | jq -e '.status == "ready"'
atlas_supervisor=/opt/atlas-tfg/etc/supervisor-operational.json
atlas_client=/opt/atlas-tfg/etc/interactive-runtime.json
atlas_client_draft=$(mktemp "$PWD/.runtime/atlas-runner-v04.XXXXXXXX")
jq -ec --argjson uid "$(id -u dataai)" '
  select(.runner_uid == 994 and (.refinement.profiles | sort) == ["f53-extraction","vlm-batch"])
  | {contract:"atlas-interactive-pgx-runtime/v1", supervisor_socket:.socket,
     supervisor_outbox:.outbox, dispatch_bindings:"/opt/atlas-tfg/etc/runner-bindings",
     supervisor_uid:$uid, dispatch_publisher_uid:0, timeout_seconds:540,
     authority_sha256:.derivation_authority_sha256,
     retrieval_profile:{device:"CPU",dtype:"float32",threads:4},
     refinement_profiles:.refinement.profiles, refinement_packets:.packets}' \
  "$atlas_supervisor" > "$atlas_client_draft"
sudo /usr/bin/test ! -e "$atlas_client"
(
  atlas_client_stage=$(sudo /usr/bin/mktemp /opt/atlas-tfg/etc/.interactive-runtime.XXXXXXXX)
  trap 'sudo /usr/bin/rm -f -- "$atlas_client_stage"' EXIT
  sudo /usr/bin/install -o root -g atlas-runner -m 0640 -- "$atlas_client_draft" "$atlas_client_stage"
  sudo /usr/bin/ln -T -- "$atlas_client_stage" "$atlas_client"
)
sudo -u atlas-runner /usr/bin/test -r "$atlas_client"
sudo -u atlas-runner /usr/bin/test -x /opt/atlas-tfg/etc/runner-bindings
sudo /usr/bin/sha256sum -- "$atlas_client"
```

### Cotejar el parque V04 antes de emitir

La vista V04 se prepara **después del bloque «Preparar el cliente privado»**, en la misma terminal del titular. El bloque siguiente abre únicamente la solicitud inicial de texto en una unidad puntual. Esta unidad termina sin ejecutar inferencias. No inicia una segunda interfaz en 8080. No invocar los scripts de V01 ni utilizar los recibos de ensayo. El UUID previsto de V04 es `ID_LOCAL`. OSM y VLM están activos en su configuración, DialogueVPR queda desactivado.

La entrega vincula el manifiesto del release `operational-control`, los 26 archivos del catálogo y los paquetes ya instalados del auditor de tokens. Se necesitan unos 11 GB temporales libres entre el diario privado, la copia protegida y la vista extraída. El archivo temporal reproducible tiene 3.546.664.960 bytes y SHA-256 `f7e65a2083265d6dc81d5d1fd2db394f14506fa92e8ae7d21ec0ec1e050ff3d5`. El instalador comprueba el archivo antes de extraerlo. La unidad de prueba usa dispositivos y red privados. La cuenta del runner recibe la vista en lectura y su directorio privado de sesiones en escritura. Ningún permiso del directorio de StageLease se modifica.

Reservar la preparación para una pausa de inferencias. El constructor consulta el bloqueo de StageLease en modo compartido y no bloqueante al verificar las fuentes y como máximo cada 8 MiB en los ficheros grandes. Cierra el descriptor antes de la lectura. El script comprueba de nuevo StageLease, CUDA, Atlas y 8080 entre la preparación, la copia, la extracción y las sondas. Estos controles detectan solapamientos, sin garantizar exclusión continua. Si falla el empaquetado, conservar el diario e identificar la última etapa completa antes de reanudar. Se comprobó el corte de lectura y se reprodujo el mismo SHA-256 sin inferencias.

```bash
set -euo pipefail
umask 077
cd $TFG_ROOT
atlas_v04="$PWD/.runtime/mvp-general-development/continuacion-1500-1212/atlas-v04"
(cd "$atlas_v04" && sha256sum --strict -c TITULAR.sha256)
export atlas_v04_journal=$(mktemp -d "$PWD/.runtime/diario-primera-v04.XXXXXXXX")
printf 'Diario V04 en %s\n' "$atlas_v04_journal"
bash "$atlas_v04/solicitud-titular.sh" preparar
bash "$atlas_v04/solicitud-titular.sh" cotejar
```

Deben coincidir las dos lecturas del tokenizador de control, de 32 posiciones, sin inicialización CUDA, y las dos solicitudes `text`, ronda 0, con el mismo UUID de operación. La unidad comprueba el catálogo de 1.671 candidatos, la reserva de 50 y el estado `awaiting_authorization`. Si se interrumpe el aprovisionamiento, conservar el diario y cotejar el estado antes de reintentar. No utilizar `preparar` sobre una vista previa. El directorio instalado es `/srv/atlas-tfg/project-view/primera-v04` y la sesión queda en `/srv/atlas-tfg/atlas-runner/primera-v04/sessions`.

La comprobación local reprodujo el auditor y el preparador con UID 1000 y un publicador de prueba sin conexión. El supervisor instalado devolvió `ATLAS_CONTROL_CONFIG_OK` el 12 de diciembre. El control de configuración coteja la estructura y el montaje. La sonda de instalación venció el día 10 y no vale para ningún despacho. No usar esa sonda en una orden de preflight. El titular ya comprobó el acceso del UID 994 al cliente y la preparación del parque.

### Preparar y emitir la ranura de texto V04

La propuesta ya se preparó. Se puede consultar el recibo existente con estas lecturas.

```bash
atlas_draft=$(cat "$atlas_v04_journal/propuesta.path")
jq -e '.slot=="qwen-e0" and .approved==false and .status=="SEALED_FOR_APPROVAL"' "$atlas_draft/propuesta.json"
```

Comprobar el primer recibo en el diario. El cotejo usa el contrato, el presupuesto, el plan, el normalizador y el paquete del release instalado. Un fallo obliga a detener el procedimiento y conservar el estado.

```bash
jq -e '.slot=="qwen-e0" and .proposal_checked and (.credentials_checked|not) and
       (.issued|not) and (.reserved|not) and (.launched|not)' "$atlas_v04_journal/propuesta-cotejada.json"
```

Antes de autorizar la emisión, calificar el arranque protegido con el auditor y el catálogo exactos bajo UID 994. La unidad que crea la solicitud solo prueba la preparación. El delta de arranque separado necesita revisión y aceptación del titular para integrarse. El permiso de la trayectoria ordinaria del primer E0 queda circunscrito al contrato instalado y a esa V04.

## Credenciales nuevas y emisión

Referencia del procedimiento interno invocado desde la terminal única. No ejecutarlo adicionalmente.

Entregar al emisor los recibos y huellas de esta propuesta. En la terminal del titular, asignar las cinco variables siguientes a los archivos y sellos **nuevos** entregados por el emisor. El permiso compuesto ha de corresponder al manifiesto, la operación, la sesión y la vigencia aprobados. La autorización nativa y el catálogo de montajes se cotejan por separado. El script instala la autorización sin sobrescribir una anterior, materializa el montaje y crea el diario raíz. Llama al libro de autorizaciones del release instalado para emitir y reservar exclusivamente `qwen-e0`.

```bash
export atlas_e0_permission="${atlas_e0_permission:?Ruta del permiso compuesto}"
export atlas_native_approval="${atlas_native_approval:?Ruta de la autorización nativa}"
export atlas_native_approval_sha256="${atlas_native_approval_sha256:?SHA-256 de la autorización nativa}"
export atlas_mount_catalog="${atlas_mount_catalog:?Ruta del catálogo de montajes}"
export atlas_mount_catalog_sha256="${atlas_mount_catalog_sha256:?SHA-256 del catálogo}"
bash "$atlas_v04/emitir-titular.sh"
atlas_e0_record=$(cat "$atlas_v04_journal/emision.path")
atlas_reserva="$atlas_e0_record/reservation.json"
atlas_reserva_sha256=$(cat "$atlas_v04_journal/reserva.sha256")
printf '%s  %s\n' "$atlas_reserva_sha256" "$atlas_reserva" | sudo /usr/bin/sha256sum --strict -c -
```

El segundo recibo, `entrega-cotejada.json`, refleja el examen **previo** del permiso compuesto con ventana suficiente para los 240 s de E0, del plan nativo, de la aprobación y de los montajes. Debe indicar `credentials_checked=true` e `issued=false`, `reserved=false`, `launched=false`. Solo el libro y el manifiesto `reservation.json` cotejado prueban la reserva. Si se interrumpe el proceso y ya existe una aprobación, un montaje o un registro parcial, conservarlos y conciliar con el emisor incluso si todavía falta `emision.path`. Cuando exista, usar esa ruta junto con la carpeta de la operación. Evitar cualquier segunda emisión o copia del permiso. Las etapas siguientes son [alinear las tres huellas y comprobar la reversión](PGX_ACTIVACION_OPERATIVA.md#primer-permiso-de-consulta-tras-preparar-el-buzón-del-runner), [publicar el ticket](PGX_ACTIVACION_OPERATIVA.md#publicación-puntual-cuando-el-emisor-entregue-el-manifiesto) y [cotejar el estado desde UID 994](PGX_ACTIVACION_OPERATIVA.md#sonda-del-despacho-instalado-con-reserva-intacta). Comprobar `PENDING` y solo con permiso de sonda válido, `PREFLIGHT_OK` seguido de `PENDING`. El preparador puntual no reanuda el despacho. Antes de consumir, calificar el backend ejecutor con el puerto protegido desde el arranque, las dependencias del auditor, el mismo catálogo, el mismo directorio de sesiones, el ticket y la autoridad alineada. Comprobar el bootstrap y las reservas independientes de CT2L, OSM y VLM antes de esas etapas. Después de emitir, la retirada exige conciliar el libro y el ticket, archivar la vista y restaurar el diario de configuraciones bajo control del titular.

Inventario de intervención (evidencia local) · Prueba del auditor (evidencia local) · Solicitud simulada (evidencia local) · Propuesta simulada sin autoridad (evidencia local).

El candidato histórico de mediodía incorpora el puerto
PGX antes de construir los workers. Pasó el arranque aislado del
backend y el factorial y guardó una solicitud V04 de prueba en
`awaiting_authorization`. Para la comprobación administrativa utilizar exclusivamente el delta de la sección inicial, ajustado a las huellas instaladas. El release instalado conserva su huella actual.
Delta, huellas y regresión (evidencia local).

## Resumen de los controles de emisión y publicación

La secuencia resume los pasos anteriores y su continuación. Cada ranura se emite una sola vez.

1. **Realizado para esta sesión.** Abrir la consulta exterior V04 en el backend privado y conservar su checkpoint `awaiting_authorization` y su UUID. Verificar los módulos OSM y VLM y el catálogo de 1.671 candidatos. La solicitud pendiente debe ser `text`, ronda 0. Crear una propuesta en un directorio nuevo. [Bloque de propuesta](PGX_ACTIVACION_OPERATIVA.md#propuesta-sin-autoridad-efectiva).
2. El emisor entrega el permiso compuesto vigente, la autorización nativa y la identidad del catálogo de montajes. Una vez cotejados con el UUID, paquete, presupuesto y rol, materializar el montaje y emitir la ranura. La CLI devuelve el manifiesto raíz y su SHA-256. [Emisión desde el release instalado](PGX_ACTIVACION_OPERATIVA.md#emisión-puntual-con-el-release-instalado).
3. El titular verifica el manifiesto, guarda una copia de las tres configuraciones en el diario raíz y alinea `derivation_authority_sha256` en lanzador y supervisor con `authority_sha256` en el backend. Usar exactamente `approved_permission` de la emisión. Validar ambos `--check-config` y reiniciar solo lanzador y supervisor con StageLease libre. [Comandos de cotejo, reversión y reinicio](PGX_ACTIVACION_OPERATIVA.md#primer-permiso-de-consulta-tras-preparar-el-buzón-del-runner).
4. Publicar mediante `pgx_publish_reserved_operation.py` con el manifiesto verificado. Desde UID 994, comprobar `PENDING` y, si el emisor reservó una sonda independiente, `PREFLIGHT_OK` y vuelta a `PENDING`. Reanudar el checkpoint con el mismo UUID y cotejar el terminal, retirada del cgroup, CUDA y StageLease. Emitir permisos nuevos para continuar hasta el Top-10. [Comando de publicación](PGX_ACTIVACION_OPERATIVA.md#publicación-puntual-cuando-el-emisor-entregue-el-manifiesto).
5. Continuar con las ocho variantes bajo el ejecutor factorial de desarrollo. Comprobar el observador bajo UID 995 y sus autorizaciones, la custodia del GT, el uso único, la persistencia, la reanudación, los fallos y la liberación. Mantener el estado de campaña en 0/400 hasta autorización expresa. [Custodia del observador](PGX_CUSTODIA_OBSERVADOR.md).

## Reversión

Con los workers de la operación conciliados y StageLease libre, retirar el backend privado. Si hubo publicación, archivar juntos el ticket, los dos registros de la ranura y el diario de emisión. Restaurar los tres JSON desde la copia de root y repetir los dos reinicios y comprobaciones. Si se retira también el aprovisionamiento inicial, archivar el JSON que creó el bloque solo después de comprobar que su huella coincide con la original o con la versión restaurada desde el diario. Verificar los cuatro estados activos, el 8080 en LAN y loopback y la retirada de los cgroups de la prueba. [Procedimiento de retiro](PGX_ACTIVACION_OPERATIVA.md#primer-permiso-de-consulta-tras-preparar-el-buzón-del-runner).

Para archivar el JSON inicial antes de cualquier emisión, o tras
conciliar y restaurar esa versión desde el diario, ejecutar en la
misma terminal autenticada con el borrador original.

```bash
set -euo pipefail
: "${atlas_client_draft:?Ruta del borrador original generado por el bloque inicial}"
atlas_client=/opt/atlas-tfg/etc/interactive-runtime.json
test -f .runtime/stagelease/lease.lock
flock -s .runtime/stagelease/lease.lock /usr/bin/test ! -e .runtime/stagelease/owner.json
sudo /usr/bin/cmp -- "$atlas_client_draft" "$atlas_client"
atlas_client_archive=$(sudo /usr/bin/mktemp -d /var/lib/atlas-tfg-runner-runtime.XXXXXXXX)
sudo /usr/bin/mv -- "$atlas_client" "$atlas_client_archive/interactive-runtime.json"
sudo /usr/bin/sha256sum -- "$atlas_client_archive/interactive-runtime.json"
systemctl is-active atlas-tfg-{launcher,supervisor,container-inventory,observer}.service
curl -fsS http://127.0.0.1:8080/api/v1/health/ready | jq -e '.status == "ready"'
```

## Continuar el bloque factorial de ocho brazos

El candidato aislado de desarrollo ya prepara las ocho variantes con la política exterior v11 y el catálogo de 1.671. La prueba integral con galería artificial de 256 candidatos, puertos simulados y los textos de Centro-plazoleta ejercitó el publicador de revisiones, los reintentos, los tres intercambios del observador, la reutilización de prefijos y las ocho reaperturas. Conserva bloqueado el arranque real. La incorporación al release necesita acreditar los terminales bajo el publicador de confianza, el revisor autorizado y sus liberaciones. La primera V04 usa los componentes ya instalados para preparar el E0 sin diálogo. Prueba de integración (evidencia local).

El candidato vuelve a leer las liberaciones de generación y revisión por separado al publicar y al reanudar. Las pruebas locales simulan esta autoridad. El contrato ordinario de 18 posiciones no cubre los reintentos y las revisiones de v11. En las trazas se midieron 27, 31 y 32 pasos lógicos, con una cota de 33 antes de refinamientos. Son necesidades del contrato, sin derecho a ejecutar. Alinear ranuras, timeouts, identidad del cliente del supervisor y recibos de cada etapa en una nueva propuesta antes de habilitar los brazos con diálogo. Un fallo parcial no permite repetir una posición gastada.
Recuento por sesión (evidencia local).

El montaje del CLI de referencia de mediodía con el catálogo de 1.671 candidatos confirmó el
contrato `factorial-development-block/v1` y el rechazo de `run` sin
PGX. Su política admitida en el ensayo fue `dq-flexible-admission-v9-clause`.
El CLI de referencia rechazó `dq-flexible-admission-v11-variable-panel`, que es la
política del recorrido personal conservado. El normalizador Qwen
visible en `operational-control` tiene además otra huella. La primera
V04 permite cotejar E0, CT2L y los refinamientos sin DialogueVPR. Para
acreditar los brazos con diálogo, el emisor debe ligar al montaje el
registro y el revisor del candidato y probar los recibos de Qwen y CT2L
de E1–E3 con los permisos de observación de cada ronda.
Resultado de la preparación local (evidencia local).

Tras la primera reserva y la calificación del observador, usar un
directorio privado del runner y exactamente un expediente de
`development_fixture`. Preparar primero el manifiesto. El perfil
del ejecutor fija las huellas del catálogo, el runtime, el protocolo,
el observador y la configuración PGX factorial. Esta última incorpora
el sobre de preguntas y el UID de su emisor, además de los puertos de
refinamiento. La configuración interactiva anterior corresponde al
backend privado de uso humano. [Contratos del ejecutor](FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada).

Desde una terminal del runner con los activos y permisos entregados
por el emisor, indicar rutas absolutas y una ventana autorizada con
zona horaria. El ensayo empieza con una fila. Usar el mismo directorio
para reanudar, con los permisos vigentes y los terminales conservados.

```bash
set -euo pipefail
: "${ATLAS_PYTHON:?Intérprete instalado del ejecutor}"
: "${ATLAS_CHECKOUT:?Raíz de código de solo lectura del ejecutor}"
: "${ATLAS_DEV_RUN:?Directorio privado nuevo de desarrollo}"
: "${ATLAS_PROFILE:?Perfil de catálogo aprobado}"
: "${ATLAS_PROFILE_SHA:?SHA-256 del perfil}"
: "${ATLAS_DEV_COHORT:?JSON de una escena de desarrollo}"
: "${ATLAS_DEV_RUNTIME:?Configuración aprobada del runtime}"
: "${ATLAS_DEV_PROTOCOL:?Protocolo de desarrollo}"
: "${ATLAS_OBSERVER_MANIFEST:?Manifiesto de un expediente development_fixture}"
: "${ATLAS_FACTORIAL_PGX:?Configuración raíz factorial}"
atlas_command=("$ATLAS_PYTHON" "$ATLAS_CHECKOUT/scripts/run_factorial_runtime.py"
               "$ATLAS_DEV_RUN" --profile "$ATLAS_PROFILE" --profile-sha256 "$ATLAS_PROFILE_SHA")
atlas_inputs=(--development-block --cohort "$ATLAS_DEV_COHORT"
              --runtime-config "$ATLAS_DEV_RUNTIME" --protocol "$ATLAS_DEV_PROTOCOL"
              --observer-manifest "$ATLAS_OBSERVER_MANIFEST"
              --pgx-runtime-config "$ATLAS_FACTORIAL_PGX")
"${atlas_command[@]}" prepare "${atlas_inputs[@]}"
jq -e '.contract == "factorial-development-block/v1" and (.jobs|length) == 8' \
   "$ATLAS_DEV_RUN/manifest.json"

: "${ATLAS_OBSERVER_SOCKET:?Socket aprobado del observador}"
: "${ATLAS_DEV_APPROVAL:?Permiso del emisor para el manifiesto de ocho filas}"
: "${ATLAS_DEV_STOP_AT:?Cierre ISO 8601 con zona horaria}"
: "${ATLAS_DEV_DRAIN:?Margen de supervisor y observador en segundos}"
"${atlas_command[@]}" run "${atlas_inputs[@]}" \
   --observer-socket "$ATLAS_OBSERVER_SOCKET" --approval "$ATLAS_DEV_APPROVAL" \
   --stop-at "$ATLAS_DEV_STOP_AT" --drain-seconds "$ATLAS_DEV_DRAIN" --maximum-new 1
```

Antes de ampliar, cotejar el estado de la primera fila, sus terminales
liberados y la identidad de la sesión. Las otras siete requieren sus
ranuras y los permisos de observación que correspondan. Una vez
cerradas, `"${atlas_command[@]}" export-operations` reconstruye el
informe de operación a partir de sus terminales sin abrir el sidecar
geográfico. Los fallos conservan su propia fila y su recibo.
