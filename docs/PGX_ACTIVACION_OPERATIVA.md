# Preparación de la activación operativa Atlas

## Estado al 2 de diciembre de 2026

La instalación de custodia está acreditada. El supervisor y el observador
activos siguen en modo de custodia. La entrega de preparación reúne código,
inventarios y pruebas para la activación. Su manifiesto tiene estado
`BLOCKED_FOR_ACTIVATION` y autoriza cero acciones administrativas. La entrega
contiene pruebas locales y de montaje, con la aceptación efectiva pendiente.
[Instalación acreditada](PGX_CUSTODIA_INTERVENCION.md) ·
[Cotejo](../.runtime/mvp-general-development/pgx-effective-custody-readback-20261202.json).

## Frontera de Docker y lanzamiento de workers

El supervisor efectivo usa UID 1000. El grupo suplementario `docker` y la
conexión al socket constan en la evidencia real. La unidad monta también
los dos sockets del gestor de usuario de ese UID. La apertura de un socket
Unix en un montaje de solo lectura permite enviar peticiones al servicio.
Ocultar el socket del daemon deja pendiente verificar el canal de lanzamiento
del gestor de usuario y las vistas de otros procesos del mismo UID.

La guarda histórica usa Docker para vetar la presencia de contenedores
con nombres o imágenes que coincidan con DQ-Pilot, CrossText2Loc o el
worker de diálogo. Los tres adaptadores nativos ejecutan sus workers
aislados sin contenedores. El puerto candidato fija una única consulta
HTTP `GET /containers/json?all=0` al socket local. El supervisor recibe
un veredicto; el código de telemetría conserva los filtros históricos y
trata un error del inventario como impedimento al lanzamiento.
El puerto valida al interlocutor por UID y descarta marcos ajenos al
contrato. Las pruebas usan un daemon sintético.
[Telemetría](../src/tfg_phase0/pgx_container_inventory.py).

Para desplegarlo, el contexto que tiene acceso al daemon debe quedar
separado del supervisor, el ejecutor, el observador y los workers. También
falta un puerto que limite el uso del gestor de usuario a las invocaciones
Atlas acreditadas. Debe preservar los límites de cgroup, reloj, cancelación
y recuperación. Debe validar antes de lanzar, identificar el cgroup y la
invocación propios y limitar la retirada a esa identidad registrada. Una
prueba desde el supervisor y el worker debe demostrar la denegación efectiva
de los canales generales. Se conservan las comprobaciones del host y de GPU.
[Sonda de canales](../scripts/pgx_probe_operational_channels.py).

## Despacho, factorial y observador

La entrega incluye la propuesta de arranque, el gate de montaje, la
validación de solapamientos, los tres adaptadores nativos y el inventario
Python proyectado. El parche sucesor añade la salida original validada de
Qwen y una vinculación explícita entre la sesión nativa DQ y el UUID
registrado en PGX. Los archivos del paquete administrativo conservan sus
huellas.

El puerto del factorial coteja la operación y la autoridad con una
vinculación publicada por otro UID. Registra la intención antes de enviar
una única solicitud de ejecución. Una operación reservada se reconcilia con
el supervisor y una entrega ambigua se detiene. La proyección se admite
tras comprobar los recibos de terminal y liberación. El factorial puede
usar un permiso del observador ligado a la sesión, la pregunta exacta y el
terminal DQ liberado. Su recibo conserva la huella de ese permiso para las
reanudaciones. Este camino se habilita mediante los puertos del factorial.
[Puertos PGX](../backend/atlas_api/dialogue_pgx.py) ·
[Cliente de supervisor](../src/tfg_phase0/pgx_supervisor_client.py).

Para la activación quedan pendientes el emisor de operaciones derivadas de
la autorización compuesta, las proyecciones completas de cada etapa en el
factorial, la vinculación al StageLease compartido y el despliegue de los
montajes por operación. El índice activo de root se selló con operaciones
de prueba de custodia. Las huellas de las etapas posteriores de Centro
dependen de las salidas y recibos aceptados. La raíz de confianza operativa
debe admitir esa derivación sin conceder al runner escritura en el índice
ni permisos de lanzamiento fuera de la trayectoria aprobada.

El observador instalado usa el entorno `custody_only` con red privada.
La futura configuración requiere una identidad Codex dedicada a
`atlas-observer`, binario y versión sellados, cuota acreditada y salida de
red aprobada para ese contexto. Los permisos de preguntas se emiten tras su
admisión. El contrato de petición transmite descripción, pregunta e
historial admitido. El frontend ordinario conserva el flujo de respuestas
humanas.

## Criterios de la próxima validación efectiva

| Comprobación | Criterio y evidencia |
|---|---|
| Identidades y canales | Cotejar UID, grupos secundarios, capacidades, sockets y montajes de los PID efectivos. Rechazar conexiones generales a Docker y gestores de unidades desde el supervisor y los workers. Rechazar UID ajeno e inventario de contenedores ausente o inválido. |
| Datos y escritura | Mostrar apertura de todos los activos permitidos y salida escribible propia. Registrar denegaciones sobre GT, fotos y referencias privadas, credenciales ajenas y rankings desde el observador. |
| Lanzamiento y CUDA | Usar los tres perfiles y el lanzador real con una entrada de prueba que compruebe metadatos de CUDA y montaje sin cargar modelos. Verificar los filtros DQ56 y que la sonda no obtiene acceso general a Docker. |
| Recursos | Comparar el lock común de StageLease por dispositivo e inodo, probar exclusión y muestreo MemoryGuard, y comprobar el timeout del watchdog, el fin del PID y la retirada del cgroup. |
| Publicación | Rechazar terminal alterado, recibo de liberación ausente y salida de otra sesión. Recuperar el terminal ya registrado sin volver a lanzar. |
| Observador | Admitir solamente la pregunta autorizada con recibo DQ, rechazar otro UID, alteraciones y permisos vencidos, y verificar la reutilización del recibo. Usar un caso de aceptación que no invoque generación. |
| PGX ordinaria | Cotejar HTTP 200 y SHA-256 del cuerpo de 8080, StageLease libre al cierre y las dos unidades dedicadas. |

## Alcance administrativo y reversión que deben sellarse

La preparación no modifica archivos del sistema, permisos o servicios.
El alcance futuro debe limitar los destinos a una entrega nueva y versionada
bajo `/opt/atlas-tfg/releases/`, su registro protegido y la configuración
Atlas imprescindible. Las dos unidades existentes son las únicas candidatas
para una actualización de servicio. Los UID 996, 995 y 994, el manifiesto y
el recibo de custodia se conservan. Los checkpoints, embeddings y catálogos
se referencian en origen. El preflight de seguridad debe acreditar el
lanzador y la telemetría antes de poner a los perfiles en modo operativo.

La reversión deberá restaurar byte por byte los archivos Atlas sustituidos,
retirar únicamente la entrega nueva mediante un diario de objetos con
huellas y volver a levantar las dos unidades con la configuración de
custodia previa. El cierre debe cotejar StageLease y 8080 y conservar los
diarios. El impacto previsto se limita a la ventana de las unidades Atlas,
CPU y disco de las sondas y ocupación breve de StageLease durante su prueba.
Queda excluido del alcance administrativo el reinicio de la PGX o Docker,
la detención de contenedores, procesos e inferencias ajenas, los cambios de
NVIDIA, CUDA, swap, sudoers o permisos generales, las cuentas preexistentes
y el servicio 8080. El riesgo residual principal es una delegación
demasiado amplia al gestor de usuario y la separación incompleta de los
procesos con el mismo UID.

El manifiesto de preparación registra las piezas verificables y los
bloqueos. El bloque Bash administrativo y la autorización de ejecución
quedan pendientes hasta disponer del lanzador limitado, las configuraciones
de identidad y red, y el emisor de operaciones derivadas. La siguiente
versión debe incluir los archivos exactos de destino, su modo, dueño, huella,
diario, comandos y reversión. F5.3 y VLM siguen sujetos a su calificación y a
la misma frontera de autorización.

## Centro y campaña

La trayectoria de Centro conserva 18 operaciones y 11 lanzamientos GB10,
con cuatro Qwen, cuatro CT2L, tres DQ-Pilot, tres paneles, tres llamadas del
observador y el handoff. Se mantiene la autorización histórica de E0 sin
consumir. El sello ejecutable exige la aceptación efectiva de los perfiles.
La futura incorporación de F5.3 y VLM debe poder usar la misma frontera,
dejando cada perfil sin habilitar hasta acreditar y autorizar su alcance.
No se ha iniciado la campaña. [Estado del TFG](TFG_COMPLETION_ROADMAP.md).

## Segunda entrega de preparación

El registro candidato expide las ranuras de una autorización compuesta desde
un estado privado. Los materializadores reciben solo la ranura, los recibos
de padres admitidos y los insumos fijos. El registro comprueba el perfil,
el límite de memoria y tiempo, el ámbito firmado, el máximo de un intento
y la ventana total. Una ranura admitida se recupera mediante sus recibos.
Un veto o la falta de prueba de liberación impiden avanzar. Un ensayo
local recorrió las 18 ranuras y los 11 despachos previstos sin lanzar
workers. Quedan la publicación protegida y la verificación efectiva de
los materializadores y sus proyecciones.
[Registro derivado](../src/tfg_phase0/pgx_derived_ledger.py).

El compilador del intermediario permite peticiones con sesión, identificador
de operación y verbo fijo. Construye el lanzamiento con programa, watchdog,
cgroup, límites y filtros DQ56 fijos. Exige una reserva, la huella exacta
del montaje reconstruido y el titular de StageLease correspondiente.
Las consultas y la retirada verifican el ID de invocación, el PID y el
cgroup propios. Pasó el rechazo de un comando aportado por el cliente
y de un cambio de montaje en pruebas locales. Falta integrar este
compilador en el intermediario efectivo y acreditar que los procesos
del supervisor solo ven sus canales restringidos, también entre contextos
de Linux con el mismo UID. Los servicios activos conservan sus modos
de custodia.
[Política de lanzamiento](../src/tfg_phase0/pgx_host_launch_policy.py).

El procedimiento personal de Codex fija el binario nativo local y un
directorio de credenciales del UID 995. La sonda de cuota usa solo el
protocolo de cuenta y emite ventanas, sin datos de identidad. El egreso
restringido, la autenticación y la capacidad de la cuenta en el contexto
final siguen pendientes. La validación funcional ordinaria puede avanzar
con permisos de desarrollo separados. Sigue pendiente el manifiesto
administrativo definitivo con comandos ejecutables, archivos, permisos
y reversión contrastados.
[Cuenta personal del observador](PGX_OBSERVADOR_CODEX_PERSONAL.md) ·
[Validación funcional](VALIDACION_FUNCIONAL_ORDINARIA.md).

## Tercera preparación local

Se cotejaron el SHA-256 `d5a79318f12d5850517aa7d55ea3cc50e02041ffd000ce2de1bdc5ac4905bb03`
y los siete archivos de la segunda entrega. El candidato conserva en
disco la intención de lanzamiento antes de llamar al gestor y solo
consulta o cancela una invocación acreditada. El puerto verifica UID
y pertenencia del interlocutor vivo al cgroup del supervisor. El
registro publica la vinculación factorial y el despacho desde la
reserva derivada, con huella de entrada e identidad nativa.
[Intermediario](../src/tfg_phase0/pgx_restricted_launcher.py) ·
[Registro](../src/tfg_phase0/pgx_operational_registry.py).

La unidad candidata expone el veredicto fijo del inventario de
contenedores. El endpoint comprueba UID y cgroup del supervisor.
Tres pruebas locales verificaron reserva y vinculación, rechazo de
relanzamiento y cancelación de otra invocación, y rechazo de un
interlocutor fuera del cgroup del supervisor. La verificación de
sintaxis de la unidad devolvió cero. El host conserva activas las dos
unidades de custodia y 8080 respondió HTTP 200 con la huella registrada.
[Unidad candidata](../config/pgx_custody/atlas-tfg-container-inventory.service) ·
[Recibo local](../.runtime/mvp-general-development/pgx-activation-preparation-v3-20261202/checks.json).

El manifiesto candidato enumera archivos con sus destinos, dueños,
modos, huellas y el procedimiento de reversión a los estados anteriores.
Para el sello administrativo definitivo quedan el cableado de los
tres puertos DQ56 al intermediario, la denegación de canales generales
desde los servicios, las proyecciones y montajes de las 18 ranuras, los
puertos efectivos del factorial y el egreso del observador. La
aceptación instalada requiere su propio alcance administrativo.
El estado sigue en `BLOCKED_FOR_FINAL_ADMINISTRATIVE_APPROVAL`.
[Manifiesto y reversión](../.runtime/mvp-general-development/pgx-activation-preparation-v3-20261202/manifest.json).

## Acoplamiento de MemoryGuard y recuperación

La auditoría local fija el SHA-256 del puerto DQ56 instalado como
referencia. La versión candidata se ejecuta offline y conserva los
contratos de espera, watchdog y liberación. La futura validación en
sombra debe recibir muestras del supervisor con huella de versión y
alcance. Si se autoriza más adelante un cambio efectivo, se fijará en el
registro protegido por perfil junto con identidad, montaje y límite.
Frontend y factorial recibirán el terminal común con prueba de
liberación. El aplazamiento automático propuesto exige prueba del
supervisor de ausencia de reserva y lanzamiento. Se mantiene la
preparación de autenticación personal y egreso restringido.
[Auditoría y recuperación factorial](MEMORYGUARD_GB10_AUDIT.md#recuperación-nocturna-para-400-filas).

## Cuarta preparación local

El cliente candidato coteja UID del socket y del interlocutor,
operación de despacho e identidad nativa de invocación. En la prueba
local, el intermediario rechazó una segunda ejecución y una retirada
cuando cambió el ID de invocación. Se corrigió en una copia de
preparación el sombreado de las opciones de arranque al construir los
tres adaptadores. Pasaron 24 pruebas locales de lanzamiento, registro,
recepción y puertos factoriales. [Cliente](../src/tfg_phase0/pgx_launcher_client.py) ·
[Manifiesto y comprobaciones](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-preparation-v4/manifest.json).

El cotejo de solo lectura confirmó Observer y Supervisor activos en
custodia. El Supervisor conserva el grupo Docker y los sockets del
gestor de usuario. La unidad de inventario figura sin instalar. La
preparación definitiva depende de conectar los puertos nativos al
intermediario, validar el registro, las proyecciones y montajes
efectivos, y verificar la denegación de los canales de control desde
el servicio instalado. La lectura confirmó el UID 995 y la red
privada del Observer. Quedan pendientes el binario de destino, egreso
acotado, autenticación del titular, cuota y alcance administrativo.
La reversión queda circunscrita a los archivos y unidades propios de
Atlas. Centro conserva 18 operaciones y 11 lanzamientos GB10 y su
autorización histórica E0 disponible.

## Quinta preparación local

La copia candidata vincula el UUID Atlas a la identidad nativa de
Qwen, CT2L y DQ-Pilot en el registro derivado, la política del
intermediario y los tres adaptadores. El modo operativo del supervisor
candidato carga el registro protegido de operaciones derivadas y exige
la autoridad sellada. El bootstrap candidato coteja el gate con el PID,
la operación y el montaje. Las copias conservan las huellas de las
fuentes citadas por expedientes ya sellados.

Las proyecciones locales verifican el formato y huella de Qwen, el
ranking CT2L completo y su reserva para el handoff, y el límite de
aclaraciones de la pregunta DQ-Pilot ligada al panel. Pasaron 49
pruebas locales, incluidas dos sondas de montaje en namespace con y
sin nodos de dispositivo visibles y cero inferencias. Se conservan las
24 pruebas previas. La quinta preparación usa datos sintéticos.
[Manifiesto candidato](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-preparation-v5/manifest.json) ·
[Proyecciones](../backend/atlas_api/dialogue_pgx_projection.py).

El cotejo de solo lectura volvió a encontrar ambos servicios en
custodia, el grupo Docker y los sockets de usuario en el supervisor,
y el inventario de contenedores sin instalar. Quedan el cableado de
preflight, arranque, consulta, parada y reconciliación al intermediario,
la denegación efectiva de Docker y de los gestores de usuario, y la
aceptación de los puertos, materializadores, registros y montajes desde
las unidades instaladas. La candidatura carece de autorización para
instalación. El observador aún requiere aprovisionamiento de Codex,
egreso restringido, autenticación personal y cotejo de cuota. El
manifiesto administrativo definitivo depende de esas comprobaciones y
de la reversión acotada a los archivos y unidades de Atlas. Centro
conserva 18 operaciones, 11 lanzamientos GB10 y su permiso histórico
E0 disponible.
[Cotejo de servicios](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-preparation-v5/readback.json).

## Sexta preparación local

En la copia candidata, Qwen, CT2L y DQ-Pilot comparten el cliente
del intermediario para preflight, arranque, consulta de invocación y
parada. Reutilizan el muestreo DQ56 del host y reciben el veredicto fijo
del inventario de contenedores. El preflight liga el UUID Atlas, el
registro protegido, el plan nativo, la autorización vigente y la unidad
ausente a la sonda de aislamiento. La consulta previa mantiene libre la
reserva. El supervisor operativo candidato exige al arrancar una prueba
de denegación de los canales de control generales. Pasaron 53 pruebas
locales, incluidas las 49 conservadas y las dos sondas de montaje sin
inferencia.
[Manifiesto de la sexta preparación](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-preparation-v6/manifest.json).

La lectura de servicios confirma que el Supervisor instalado conserva
el grupo Docker y los sockets del gestor de usuario. Para la aceptación
efectiva quedan por aprovisionar las identidades y resolutores de reserva,
montaje y aislamiento del intermediario real, instalar el veredicto
fijo de contenedores y comprobar denegaciones desde Supervisor y worker.
También queda por validar la publicación derivada desde el registro
protegido instalado. La prueba debe incluir el acceso indirecto entre
procesos con el mismo UID. Esas comprobaciones requieren el alcance
administrativo de la entrega.

Coincide la huella del Codex ARM64 local. El binario bajo la raíz del
servicio y el namespace de egreso del Observer siguen pendientes de
aprovisionamiento. La sonda de cuota verificó una respuesta sintética.
Quedan la autenticación personal y la cuota real en el contexto
restringido. El manifiesto de preparación liga los archivos candidatos,
el camino a la aceptación y la reversión acotada a objetos y unidades de
Atlas. El manifiesto administrativo definitivo espera los destinos y
dueños efectivos y la autorización correspondiente. Centro conserva 18
operaciones, 11 lanzamientos GB10 y su permiso histórico sin consumir.
[Cotejo de servicios, CLI y cuota sintética](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-preparation-v6/readback.json).

## Cotejo de las unidades instaladas tras Qwen

Se verificaron las huellas del registro de 53 pruebas locales y de los
doce archivos del cableado candidato. La lectura efectiva distingue
la custodia instalada de esa entrega. El PID activo del supervisor
pertenece al grupo `docker` y la unidad conserva los dos montajes
del gestor de usuario de UID 1000. El observador sigue con red privada
y `AF_UNIX` como única familia. Las unidades del lanzador restringido
y del inventario de contenedores figuran `not-found`. El kernel admite
`SO_PEERPIDFD`, empleado por el filtro del interlocutor candidato. La
lectura HTTP local de 8080 devolvió 200 y registró la huella del cuerpo.
[Recibo efectivo](../.runtime/mvp-general-development/validation-resumption-20261202/atlas-installed-readback-after-qwen.json).

La aceptación queda condicionada al aprovisionamiento de ambos canales
y a la ejecución de las sondas en las unidades de destino. El plan de
aceptación conserva estos puntos de control.

| Componente | Evidencia que falta para el manifiesto definitivo |
| --- | --- |
| Cableado e intermediario | Identidad efectiva separada, socket y cgroup del interlocutor acreditados, resolutores de reserva y montaje y sonda de aislamiento por perfil. |
| Supervisor y workers | Denegación efectiva de Docker y de los gestores de usuario y sistema, también entre contextos con UID compartido. Inventario limitado al veredicto fijo y sonda de arranque, consulta y parada de la propia unidad. |
| Registro y operaciones | Emisor protegido y recibos de reserva, proyección y liberación. Reconstrucción de un montaje por operación, cotejo de activos y denegaciones desde la vista instalada. |
| Observador y Codex | Binario sellado bajo la entrega y namespace de egreso restringido. Login personal del titular y lectura de cuota desde ese mismo contexto. |
| Manifiesto y reversión | Dueños, modos, huellas y unidades finales. Diario que permita retirar la entrega y restaurar solo los objetos Atlas afectados. |

Centro conserva 18 operaciones y 11 llamadas GB10. El sello del E0
histórico coincide y su operación carece de reclamación StageLease.
Hubo cero cambios administrativos y cero lanzamientos de Centro.
