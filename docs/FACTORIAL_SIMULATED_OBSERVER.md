# Fase 5 · Observador simulado para la evaluación factorial

La campaña mide la geolocalización con un **observador simulado informado por evidencias de referencia**. Se mantienen 50 ubicaciones independientes y una descripción inicial en español por ubicación, congelada para sus ocho brazos. Son 400 ejecuciones, 200 con DialogueVPR Flexible y hasta 600 respuestas. Centro y Retiro aportan cada uno 8 descripciones cortas, 9 medias y 8 largas. Qwen3-8B y CrossText2Loc son obligatorios. DialogueVPR/DQ-Pilot, el verificador OSM y Qwen3-VL-8B son los tres factores. Se mantienen N = 50, K_dialogue = 10, K_output = 10 y Recall/GeoRecall@1/5/10. La abstención automática del generador se mantiene excluida.

El titular autoriza descripciones iniciales sintéticas de Codex sobre
fotografías reales en calibración y evaluación. Él mismo custodia y revisa
los expedientes. La ausencia de segunda revisión humana es una limitación
metodológica. Las autorizaciones de acceso del proceso observador y la
separación efectiva de las identidades de Linux mantienen su alcance.
[Admisión vigente](PHASE5_GEOGRAPHIC_EVALUATION.md#admisión-de-referencias-y-textos-sintéticos).

El observador Codex responde durante las pruebas de desarrollo
automatizadas y los brazos con diálogo de la campaña. DQ-Pilot
genera todas las preguntas. El ejecutor usa las mismas transiciones
de sesión y validaciones locales que el frontend de uso personal.
Las ejecuciones automatizadas avanzan sin revisión humana de
preguntas. La evaluación semántica de Codex en expedientes de
desarrollo se registra como auditoría separada del observador que
responde y de la admisión de la campaña.
[Arquitectura de los modos](DIALOGUEVPR_TECHNICAL_REPORT.md#22-modos-de-ejecución-y-validación).

## Expedientes privados e intercambio

El custodio prepara un expediente independiente por consulta con el texto
inicial exacto, la posición de cámara WGS84, incertidumbre y procedencia,
fecha, orientación cuando esté acreditada y vistas autorizadas de esa
posición. El titular revisa la evidencia de cada enunciado. Los nombres
propios se incorporan cuando son observables en la imagen. Las relaciones
egocéntricas requieren orientación conocida y comprobación de perspectiva.
Se conservan las fechas para evaluar cambios del entorno. Antes de congelar
se comprueba la independencia espacial y de procedencia, los derechos de
cada activo, el permiso de procesamiento y el vínculo foto–texto–posición.
H38–H61 permanece sellado.

El servicio del observador se ejecuta bajo una cuenta Linux distinta y sin privilegios. El archivo pertenece a esa cuenta y tiene permisos `0700`. La cuenta del ejecutor accede al socket compartido mediante un grupo dedicado. Ambos extremos comprueban el UID del otro mediante `SO_PEERCRED`. La cuenta de inferencia carece de permisos sobre el archivo privado. El evaluador accede al sidecar de referencia en su propia ejecución, después de verificar el cierre sellado de las 400 filas.

| Del ejecutor al servicio de observación | Del servicio al ejecutor |
|---|---|
| ID opaco, descripción original, ronda, pregunta principal, todas las aclaraciones e historial literal de preguntas y respuestas de esa sesión | Respuesta literal, huellas de trazabilidad, identidad del observador, latencia e indicador de caché |

El archivo privado vincula las evidencias al lugar mediante la referencia. A Codex se le proyectan únicamente descripción, preguntas, historial, orientación cuando consta, enunciados revisados con fechas y fotografías o panorámicas autorizadas. Las imágenes se preparan con orientación EXIF aplicada y se recodifican sin esos metadatos. Las coordenadas, celdas, rankings, puntuaciones, imágenes de candidatos y resultados de otros brazos quedan fuera de ese contexto. Las variantes comparten evidencias de observación solo por identidad exacta de expediente.

Codex selecciona enunciados revisados y marca las partes de la pregunta que no puede resolver. El verificador acepta únicamente literales del expediente con IDs de evidencia válidos. Las partes sin soporte reciben «No puedo confirmar ese detalle con las evidencias disponibles». Se responde así también cuando el expediente carece de enunciados utilizables. El literal se valida con el contrato ordinario `Answer` y se entrega a la transición normal de DialogueVPR. Qwen actualiza la descripción y CrossText2Loc vuelve a consultar la galería exhaustiva, hasta Q3 cuando procede.

## Formato y congelación

En el directorio privado, `index.json` es un mapa de ID de consulta a SHA-256 del JSON de `dossiers/<id>.json`. Los paths de evidencias son relativos a ese directorio privado. Cada expediente tiene estos campos.

| Campo | Contenido |
|---|---|
| `query_id`, `description` | ID opaco y descripción inicial exacta |
| `observer_reference` | `latitude`, `longitude`, `accuracy_m`, `source`, `date` |
| `orientation_degrees` | Acimut verificado o `null` |
| `evidence` | Lista de `id`, `kind` (`photo`, `panorama`, `field_record`), `path`, `sha256`, `source`, `date`, `authorized_for_codex` |
| `statements` | Lista de `id`, `literal`, `evidence_ids`, `verified_by` |

Las fechas se expresan en ISO 8601 y la precisión definitiva queda entre 0 y 25 m. La configuración privada `config.json` fija `partition` (`independent_evaluation` en campaña), `runner_uid`, `model`, `cli_version`, `cli_sha256`, `timeout_seconds`, `max_calls`, `max_images` y `max_image_bytes`. Se puede usar `development_fixture` en validación acotada. La ruta definitiva exige los 50 expedientes y dos UIDs dedicados. Las evidencias tienen hash, fuente y fecha. La publicación de la huella del observador vincula los expedientes, prompt, schema, código y versión de Pillow.

El recibo privado conserva la pregunta completa, contexto previo, respuesta, modelo, prompt, huellas, evidencias consultadas, soporte elegido, procedencias, fechas, partes sin confirmar, tokens reportados y latencia. El recibo por variante y ronda enlaza ese resultado privado con la sesión. La caché reutiliza solo con coincidencia exacta de ubicación, descripción, ronda, pregunta completa, historial, expedientes y configuración congelada. Un intento reservado y sin resultado permanece registrado después de una interrupción. Un contexto nuevo tiene presupuesto propio dentro del máximo de la campaña.

## Ejecución prolongada

Antes de la campaña se levantan ambos procesos como servicios del host con cuentas separadas, entorno sin credenciales de Data&AI para el observador y un directorio del socket creado para compartir por grupo. Se comprueban la identidad del par, la conectividad, la autorización del observador, la cuota de la cuenta de ejecución, la autenticación guardada de ChatGPT y los permisos de entrada y salida. Los siguientes comandos son la secuencia de operación tras la calificación.

```bash
# Cuenta del observador. Exportar MANIFEST a la cuenta de inferencia con lectura.
python scripts/run_factorial_observer.py --archive "$ARCHIVE" --codex "$CODEX_BIN" \
  freeze --manifest "$MANIFEST"
python scripts/run_factorial_observer.py --archive "$ARCHIVE" --codex "$CODEX_BIN" \
  serve --socket "$SOCKET" --sha256 "$OBSERVER_SHA"

# Cuenta de inferencia. Primero se prepara el manifiesto sin ejecutar inferencia.
python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA" prepare --cohort "$COHORT" \
  --runtime-config "$RUNTIME" --protocol "$PROTOCOL" --observer-manifest "$MANIFEST"

# Ejecución futura, tras autorización del manifiesto.
python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA" run --cohort "$COHORT" --runtime-config "$RUNTIME" \
  --protocol "$PROTOCOL" --observer-manifest "$MANIFEST" --observer-socket "$SOCKET" \
  --approval "$APPROVAL" --stop-at "$STOP_AT" --drain-seconds "$DRAIN_SECONDS"
```

`run` procesa secuencialmente las filas pendientes. `--maximum-new` permite acotar el tramo. El manifiesto liga la autorización al directorio de ejecución y a la huella del observador. El bloqueo del directorio se obtiene antes de abrir el almacén de sesiones. El JSON de autorización vigente fija `contract: atlas-factorial-campaign-authorization/v1`, `approved`, `scope: definitive_factorial`, `manifest_sha256`, `protocol_sha256`, `observer_sha256`, `maximum_rows: 400`, `automatic_retries: 0`, `dialogue_runtime_qualified`, `observer_transport_retries_authorized`, `vlm_worker`, `authority` y `expires_at` con zona horaria. StageLease, MemoryGuard y los presupuestos de etapas siguen siendo los del runtime ordinario. Una pausa por guarda o autorización pendiente conserva la sesión. Los fallos de una consulta se registran con su etapa y se continúa cuando las guardas lo permiten. Un error compartido de socket, identidad o presupuesto conserva la fila actual en pausa. Reanudar usa el mismo directorio y la misma sesión. Una operación interrumpida sin confirmación del worker mantiene su estado de fallo. Los 400 terminales, incluidos fallos y cobertura insuficiente, participan en el registro y en los denominadores que correspondan. El subcomando `evaluate` exporta las métricas en CSV y los resultados por fila en JSON con el sidecar autorizado.

Cada noche tiene una hora absoluta de corte en ISO 8601 con zona horaria.
Debe caer dentro de la vigencia de la autorización. El margen de cierre
precede al corte y cubre como mínimo el timeout de Codex más 30 s de
transporte y registro. Con ese margen agotado el ejecutor bloquea nuevas
filas, nuevas llamadas al observador y nuevas etapas del worker. Si una
etapa propia sigue activa en el corte absoluto, el ejecutor solicita su
cancelación ordinaria y espera el recibo de liberación. Esa fila se registra
como fallo técnico y conserva los resultados parciales. El proceso de
liberación puede continuar brevemente tras la hora límite. Si se hizo
una pausa entre etapas, la siguiente ventana usa la misma sesión y sus
terminales comprobados. La espera entre etapas figura en el diagnóstico de
tiempos. La puesta en marcha de cada ventana queda en manos del supervisor
del host y de la autorización elegida para esa ventana.

El lanzador emite una sola invocación `codex exec` por contexto nuevo con soporte disponible. Usa sesiones efímeras, herramientas desactivadas, esquema de salida y un tiempo máximo. La implementación no usa la API Data&AI para observar. Se miden los tokens devueltos por Codex. La CLI con el proveedor OpenAI integrado gestiona reconexiones de transporte y su configuración no admite sobreescribir los límites de ese proveedor. El lanzamiento definitivo exige que su autorización cubra explícitamente ese comportamiento con `observer_transport_retries_authorized`. El ejecutor y el observador aplican cero relanzamientos automáticos de inferencias. [Ejecución no interactiva](https://learn.chatgpt.com/docs/non-interactive-mode) · [Configuración de transporte](https://learn.chatgpt.com/docs/config-file/config-reference).

Las dos sondas reales del 29 de noviembre de 2026 usaron Codex CLI 0.172.0, ChatGPT y GPT-6.2 Sol. Con una vista sintética y dos preguntas, registraron entre 13.072 y 13.112 tokens de entrada y 22 de salida por sonda. La segunda pasó por el socket y comprobó la reutilización sin otra llamada al modelo. Extrapolar 600 llamadas iguales sin caché equivale a unos **395–397 créditos** a la tabla publicada para ese modelo. La cifra es orientativa porque las imágenes, preguntas, historial, modelo, caché y plan alteran la cifra. La tarifa corresponde a velocidad Standard. Para GPT-6.2 Sol, la documentación publica estimaciones variables de 17 a 180 mensajes locales por cinco horas en Plus y Business estándar, con posibles límites semanales. La cuota disponible, el plan y el coste marginal de la cuenta definitiva se verifican en su panel de uso antes de autorizar el lote. Las cifras publicadas sirven para planificar el presupuesto y las pausas de cuota. El runtime local mantiene su presupuesto histórico de 165,89–223,36 h, más preguntas, paneles y respuestas. El flujo puede quedar desatendido varias noches con los perfiles actuales. [Precios y límites de Codex](https://learn.chatgpt.com/docs/pricing) · [Presupuesto del factorial](PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos).

## Alcance científico y requisitos de calificación

La evaluación estima el efecto de las aclaraciones simuladas sobre el ranking. Codex puede seleccionar un enunciado poco pertinente o interpretar mal la imagen. La cobertura incompleta y la fecha de las imágenes, la calidad desigual de las fuentes, la orientación desconocida y las diferencias respecto a la percepción humana condicionan el diálogo. Esas limitaciones y las respuestas sin confirmación se reportarán por ronda y variante. El GT de evaluación se abre para puntuar los resultados sellados. Las respuestas se identifican como simuladas en los recibos.

La Q1 aislada de nueve fotos y la generación ordinaria con diez fotos
están acreditadas en GB10 con DQ56, StageLease y MemoryGuard. La sesión
ordinaria se detuvo por un falso positivo en señalización. La corrección
se comprobó offline. B-11 exige una consulta de desarrollo que complete
las rondas válidas, el handoff OSM/VLM, el Top-10 y la liberación. Para
usar Codex, el expediente debe estar admitido, la separación de
identidades y custodia comprobada y la cuota acreditada. Sigue pendiente
la autorización. [Estado de B-11](TFG_COMPLETION_ROADMAP.md#2026-11-30--validación-de-la-pregunta-de-señalización).

## Comprobación de cuota y recepción de expedientes

La cuenta de observación custodia account-budget.json con permisos 0600.
El recibo privado incluye la huella del manifiesto congelado y registra
la hora de la comprobación y de expiración, los intentos ya contabilizados,
las llamadas que permite la cuenta, el saldo de microcréditos y la reserva
por llamada. Un crédito equivale a un millón de microcréditos.

| Campo del recibo | Valor |
|---|---|
| contract | atlas-observer-account-budget/v1 |
| observer_sha256 | Huella del manifiesto del observador |
| confirmed_at, expires_at | ISO 8601 con zona horaria, a partir de la comprobación de la cuenta definitiva |
| attempts_accounted | Intentos de esa identidad del observador ya descontados del saldo |
| available_calls | Llamadas disponibles acreditadas para el tramo |
| available_microcredits | Saldo asignado a ese tramo en microcréditos |
| reserved_microcredits_per_call | Presupuesto reservado por llamada, teniendo en cuenta imágenes, historial y perfil |
| sha256 | Sello canónico de los campos anteriores |

El preflight del socket verifica que la reserva cubre las llamadas pendientes
dentro del máximo configurado. Cada llamada nueva vuelve a cotejar el recibo
con los intentos reservados. Los errores de presupuesto pausan la campaña.
Las respuestas ya persistidas se recuperan con su huella. Los intentos
interrumpidos conservan su reserva. El proveedor sigue determinando la
cuota efectiva y el saldo. Las 395–397 unidades para hasta 600 respuestas
se conservan como proyección en créditos de las sondas de desarrollo.

La recepción conserva las 50 plazas del marco sellado. La referencia privada
requiere precisión acreditada de hasta 25 m, fecha y fuente. Cada dossier
de campaña exige al menos una vista autorizada y enunciados respaldados.
El archivo público del observador contiene las vinculaciones opacas de
consulta y descripción. La comprobación definitiva exige ejercer cada UID
sobre el socket, comprobar que la cuenta de inferencia carece de lectura
sobre el GT y verificar que el observador solo recibe evidencias del lugar.
Se cotejó el inventario fotográfico local y la precisión de posición
requerida sigue pendiente en las 50 plazas.
[Recibo de recepción](../.runtime/mvp-general-development/fase-05-marco-factorial-20261129/recepcion-expedientes.json).

## Dependencias definitivas pendientes a 30 de noviembre de 2026

El cotejo local encontró un solo UID de usuario en el rango de cuentas
ordinarias. Se conserva el observador validado. El control offline de
cuota y reserva de créditos pasó su prueba existente. La acreditación
efectiva sigue pendiente en las dos cuentas definitivas.

| Dependencia | Evidencia necesaria |
|---|---|
| Cuentas definitivas | UID del ejecutor, UID independiente del custodio/observador y grupo de conexión del socket. |
| Aislamiento del GT | Ruta privada designada y recibo local de lectura desde el custodio, denegación desde el ejecutor e identidad de ambos extremos del socket. La comprobación se realiza con una sonda sin coordenadas reales. |
| Cuota | Acreditación de plan, llamadas disponibles y vigencia en la cuenta de Codex elegida. |
| Presupuesto | Asignación confirmada para el tramo y recibo privado `account-budget.json` ligado al manifiesto cuando exista. Se mantienen los 395–397 créditos como proyección. |
| Acceso a evidencias | Expedientes bajo custodia con vistas autorizadas y enunciados revisados. El observador recibe solo el expediente proyectado según el contrato. |

La cuenta de inferencia recibe el literal de respuesta y los recibos
opacos. Las coordenadas, identificadores de referencia, imágenes de
candidatos y rankings quedan fuera de ese intercambio. Esta comprobación
no hizo llamadas a Codex ni a la API Data&AI, compras ni cambios de
cuentas. [Preparación de expedientes](PHASE5_GEOGRAPHIC_EVALUATION.md#preparación-de-expedientes-con-fuentes-visuales-autorizadas).

### Identidades, permisos y presupuesto de la campaña

El backend actual de 8080 corre con UID 1000. Este dato identifica el
proceso desplegado. Falta designar la cuenta del ejecutor factorial y la
cuenta prevista para el observador, ambas no privilegiadas y con UID
distintos. Hay una sola cuenta ordinaria registrada localmente. El
administrador puede confirmar las cuentas y el grupo designados con
estos comandos de lectura. Los valores en mayúsculas corresponden a las
identidades y rutas que designe el titular o el administrador.

```bash
id -u "$CUENTA_INFERENCIA"
id -u "$CUENTA_OBSERVADOR"
id -Gn "$CUENTA_INFERENCIA"
id -Gn "$CUENTA_OBSERVADOR"
getent group "$GRUPO_SOCKET"

# Cuando existan los dos procesos y el socket del observador.
ps -o pid=,euid=,egid= -p "$PID_INFERENCIA,$PID_OBSERVADOR"
namei -l -- "$RUTA_SOCKET"
stat -c '%F %U %u %G %g %a %n' -- "$RUTA_SOCKET" "$RUTA_GT"

# Sonda inocua existente en ese mismo almacén, sin coordenadas ni GT.
sudo -u "$CUENTA_OBSERVADOR" -- test -r "$SONDA_PRIVADA"
sudo -u "$CUENTA_INFERENCIA" -- test ! -r "$SONDA_PRIVADA"
sudo -u "$CUENTA_INFERENCIA" -- test ! -x "$RUTA_GT"
```

Cada comprobación debe salir con código 0. El socket del observador
debe pertenecer a la cuenta observadora y al grupo designado, con modo
`0660`. El directorio privado requiere propietario observador y modo
`0700`. Los ficheros privados usan `0600`. Los dos extremos del socket
validan el UID efectivo del otro. El titular queda identificado en el
registro de admisión como custodio y revisor personal.

En el entorno de la cuenta observadora, `codex login status` confirma
el modo de autenticación. El titular consulta **Ajustes → Uso** o el
panel de uso de Codex con la cuenta y el espacio de trabajo que se
utilizarán. Registra plan, cuota visible, hora de reinicio y saldo, y
confirma el tope y la vigencia del tramo autorizado. Si el panel solo
muestra porcentajes, el administrador acredita el límite efectivo.
La estimación de 395–397 créditos corresponde a la cuenta de Codex.
El consumo de API Data&AI se registra aparte. El custodio prepara
`account-budget.json` cuando existan cifras asignadas
y un manifiesto sellado. [Autenticación de Codex](https://learn.chatgpt.com/docs/auth?surface=cli) ·
[Consulta de cuota](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).

El 30 de noviembre de 2026 la cuenta local autenticada mostró plan
`prolite`, un 36 % de uso de la ventana semanal, reinicio el 1 de
diciembre a las 17:00 de Madrid y saldo de créditos de 0. La cuota
porcentual disponible no acredita un número de llamadas para la campaña.
Su asignación se verificará en la identidad separada.

La consulta de cuota de la cuenta personal local del 30 de noviembre a
las 13:33 de Madrid observó **38 % de la ventana semanal consumida** y
saldo **0**. El reinicio seguía previsto el 1 de diciembre a las 17:00.
La lectura consultó la cuota sin lanzar una generación. Sigue pendiente
el recibo de capacidad de la cuenta que usará el observador definitivo.

La proyección histórica de 395–397 créditos cubría hasta 600 respuestas.
Para 56 expedientes se estiman 56 redacciones y 56 comprobaciones
visuales con Codex en un escenario de una llamada por paso. Con el coste
por llamada de las sondas históricas, las 112 llamadas añaden unos
74 créditos y la proyección de referencia completa es de 469–471
créditos. El uso real depende de las imágenes y los tokens. Los cotejos
locales de metadatos, cartografía, licencias y huellas carecen de consumo
de Codex. La API Data&AI se presupuesta aparte.

El [escenario con reutilización](PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-de-cierre-y-escenarios-de-reutilización)
supone una trayectoria de diálogo equivalente por ubicación. Con 50
trayectorias y hasta tres turnos, el máximo teórico baja de 600 a
150 peticiones principales. Al sumar las 112 llamadas de redacción y
cotejo, el máximo modelado pasa de 712 a 262 y el proxy de créditos
de 469–471 a aproximadamente **172–174 créditos de Codex**. Estas
cifras carecen de validación de campaña y no acreditan cuota. El
presupuesto operativo seguirá cubriendo peticiones no equivalentes
hasta medir su frecuencia. Los informes distinguirán llamadas nuevas,
respuestas de caché, respuestas sin modelo y tiempos de intercambio.
El coste de API Data&AI para el observador y para las comprobaciones
locales se presupone en cero bajo este protocolo y se registra aparte.

### Equivalencia de trayectorias

La unidad de observación es una respuesta por ronda a una pregunta
principal y sus aclaraciones. Flexible admite hasta tres principales
y seis aclaraciones por consulta. El máximo total es de nueve
interrogativas en tres rondas.

La reutilización de una trayectoria exige la misma descripción, estado
acumulado y tokens efectivos, ranking y puntuaciones, configuración
y prompt. En cada ronda deben coincidir las fotografías asignadas a
cada candidato, su orden, SHA-256 de los bytes y de su origen,
metadatos relevantes, preguntas principales, aclaraciones y respuestas
literales. La identidad se acredita por ronda y por cada una de las
400 filas del registro. Diferencias de panel dejan la trayectoria sin
equivalencia acreditada. Congelar las evidencias fotográficas requerirá
mantener iguales la regla de selección, la procedencia y las exclusiones
del protocolo.

El cotejo de desarrollo registró descripciones y rankings E0 iguales
con paneles diferentes. Se mantienen las proyecciones de 57,67 h sin
reutilización y 23,13 h con reutilización, con un ahorro potencial de
34,54 h (59,9 %). Las estimaciones de tiempo y créditos se actualizarán
al acreditar reutilizaciones. Los resultados distinguen inferencias
nuevas, resultados reutilizados y latencias reconstruidas.
[Cotejo de paneles](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/factorial-panel-equivalence.json).

### Actuación del administrador en PGX

Habilitar dos UID distintos para los procesos de inferencia y observación y
un grupo dedicado al IPC entre ellos. Preparar un directorio de socket
propiedad del observador y del grupo dedicado, con modo `2750` para que el
socket herede el grupo. El servicio aplica `0660` al socket y ambos extremos
verifican el UID del interlocutor mediante `SO_PEERCRED`. Ubicar el archivo
privado bajo un directorio `0700` del observador y archivos `0600`. Verificar
la lectura del observador y su denegación al ejecutor con una sonda inocua.
El socket existente del backend HTTP de 8080 pertenece a otra función.

El UID 1000 observado pertenece a `sudo` y `docker`. Si conserva capacidad
de elevar privilegios sobre el mismo almacén, la prueba de permisos solo
acredita separación en ejecución ordinaria. Para aislar la custodia, el
administrador debe mantener las evidencias fuera del alcance privilegiado del
ejecutor. Puede asignar el proceso de inferencia a una identidad sin
escalación y conservar los lanzamientos supervisados de CrossText2Loc en el
servicio operador existente, con su alcance acotado y sin acceso a las
evidencias. Quedan pendientes el montaje y su prueba efectiva. Esta sesión
no cambió cuentas, grupos, permisos ni el host.
[Comprobación de identidades y permisos](#identidades-permisos-y-presupuesto-de-la-campaña).
