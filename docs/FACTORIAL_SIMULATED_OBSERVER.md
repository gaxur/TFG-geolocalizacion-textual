# Fase 5 · Observador simulado para la evaluación factorial

La campaña mide la geolocalización con un **observador simulado informado por evidencias de referencia**. Se mantienen 50 ubicaciones independientes y una descripción inicial en español por ubicación, congelada para sus ocho brazos. Son 400 ejecuciones, 200 con DialogueVPR Flexible y hasta 600 respuestas. Centro y Retiro aportan cada uno 8 descripciones cortas, 9 medias y 8 largas. Qwen3-8B y CrossText2Loc son obligatorios. DialogueVPR/DQ-Pilot, el verificador OSM y Qwen3-VL-8B son los tres factores. Se mantienen N = 50, K_dialogue = 10, K_output = 10 y Recall/GeoRecall@1/5/10. La abstención automática del generador se mantiene excluida.

El titular revisa personalmente las 50 descripciones oficiales. La [recogida privada](../fases/05_experimentos/Evaluacion_factorial/RECOGIDA_TITULAR.md) distingue la asistencia de ChatGPT de la procedencia de la foto y de las respuestas simuladas. Registrar el método por texto y declarar la ausencia de una segunda revisión humana general. Antes de recibir preguntas, vincular cada hecho adicional a una vista autorizada. Excluir las notas de planificación y las referencias geográficas de la proyección. Conservar la separación de cuentas.
[Admisión vigente](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#admisión-de-referencias-y-textos-sintéticos).

El observador Codex responde durante las pruebas de desarrollo
automatizadas y los brazos con diálogo de la campaña. DQ-Pilot
genera todas las preguntas. El ejecutor usa las mismas transiciones
de sesión y validaciones locales que el frontend de uso personal.
La revisión semántica de preguntas es una operación separada del
testimonio y de la admisión de la campaña. El
[perfil de admisión flexible](#admisión-flexible-en-el-factorial)
persiste y consume un recibo dirigido cuando se configura esa versión.
[Arquitectura de los modos](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-22-modos-de-ejecución-y-validación).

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

El custodio valida los originales y conserva posición, autoría, archivos y correspondencias. El observador de campaña recibe registros de campo derivados de los enunciados autorizados. Codex recibe únicamente el texto de la descripción, preguntas, historial, orientación cuando consta, enunciados con alias locales y fechas. La selección de literales y las abstenciones se comprueban en el servicio. Los originales y sus coordenadas quedan fuera de ese montaje.

Codex selecciona enunciados revisados y marca las partes de la pregunta que no puede resolver. El verificador acepta únicamente literales del expediente con IDs de evidencia válidos. Las partes sin soporte reciben «No puedo confirmar ese detalle con las evidencias disponibles». Se responde así también cuando el expediente carece de enunciados utilizables. El literal se valida con el contrato ordinario `Answer` y se entrega a la transición normal de DialogueVPR. Qwen actualiza la descripción y CrossText2Loc vuelve a consultar la galería exhaustiva, hasta Q3 cuando procede.

## Formato y congelación

En el directorio de originales de custodia, `index.json` es un mapa de ID de consulta a SHA-256 del JSON de `dossiers/<id>.json`. Los paths de evidencias son relativos a ese directorio privado. Cada expediente tiene estos campos.

| Campo | Contenido |
|---|---|
| `query_id`, `description` | ID opaco y descripción inicial exacta |
| `observer_reference` | `latitude`, `longitude`, `accuracy_m`, `source`, `date` |
| `orientation_degrees` | Acimut verificado o `null` |
| `evidence` | Lista de `id`, `kind` (`photo`, `panorama`, `field_record`), `path`, `sha256`, `source`, `date`, `authorized_for_codex` |
| `statements` | Lista de `id`, `literal`, `evidence_ids`, `verified_by` |

Las fechas se expresan en ISO 8601 y la precisión definitiva queda entre 0 y 25 m. La configuración privada `config.json` fija `partition` (`independent_evaluation` en campaña), `runner_uid`, `model`, `cli_version`, `cli_sha256`, `timeout_seconds`, `max_calls`, `max_images` y `max_image_bytes`. Se puede usar `development_fixture` en validación acotada. La ruta definitiva exige los 50 expedientes y dos UIDs dedicados. Las evidencias tienen hash, fuente y fecha. La publicación de la huella del observador vincula los expedientes, prompt, schema, código y versión de Pillow.

El recibo privado conserva la pregunta completa, contexto previo, respuesta, modelo, prompt, huellas, evidencias consultadas, soporte elegido, procedencias, fechas, partes sin confirmar, tokens reportados y latencia. El recibo por variante y ronda enlaza ese resultado privado con la sesión. La caché reutiliza solo con coincidencia exacta de ubicación, descripción, ronda, pregunta completa, historial, expedientes y configuración congelada. Un intento reservado y sin resultado permanece registrado después de una interrupción. Un contexto nuevo tiene presupuesto propio dentro del máximo de la campaña.

El sobre protegido puede estar publicado y el permiso del observador
seguir pendiente o haber caducado. El observador comprueba ese
permiso antes de abrir el expediente. Su rechazo deja la fila en
`awaiting_observer_grant` con la huella de la pregunta y la misma
sesión. Al recibir el permiso, el ejecutor recupera la pregunta
liberada y registra un recibo de respuesta. Los errores que ya
consumieron una operación conservan su terminal. Una regresión local
recorre ambas ventanas y comprueba la identidad de Q1 y del prefijo
de terminales.
[Regresión](../tests/test_factorial_runtime_adapter.py).

Si el ejecutor ya guardó la respuesta antes de una pausa de entrega,
la reanudación coteja el recibo con la identidad del sobre
reconstruida desde el terminal liberado de esa pregunta. Así puede
entregar la misma respuesta aunque el publicador haya retirado el
sobre. Una respuesta nueva sigue requiriendo publicación y permiso
vigente en el observador. La prueba interrumpe el flujo entre guardar
la respuesta y entregarla. Reanuda el mismo expediente, conserva la
operación de Q1 y pausa en Q2 al faltar el permiso de esa ronda.
[Recuperación y prueba](../tests/test_factorial_runtime_adapter.py).

Antes de copiar un prefijo de diálogo o reanudar su refinamiento, el
ejecutor valida las respuestas de origen. Coteja el brazo, la ubicación,
la descripción, la pregunta con sus aclaraciones, el historial literal
y la respuesta de cada ronda. El protocolo histórico compara el
archivo del testigo con la pregunta y la respuesta admitidas. La
regresión bloqueó una alteración del historial de Q2, incluso con
el recibo y la petición vueltos a sellar, antes de iniciar otro VLM.
El cotejo de VLM entre brazos sigue exigiendo identidad de orden,
evidencia y lote. La ausencia de cambios en el Top-10 por sí sola
carece de esa información.

## Permisos individuales en un bloque

La [propuesta](../scripts/run_factorial_runtime.py) se calcula sobre el plan de inferencia, sin referencias geográficas de evaluación. En el bloque exterior de desarrollo los identificadores se indexan por V01–V08. En una campaña autorizada el índice sería el ordinal 000–399 de `runs/`, ya que el nombre de la variante se repite por ubicación. El archivo privado `sessions.json` conserva esos UUID y la huella común. Ninguno equivale a una autorización.

Custodia debe cotejar cada UUID, las entradas y el límite de la sesión antes de dar permiso. El cliente admite en el archivo de canales de propiedad administrativa `session_authorities`, diccionario de UUID a SHA-256 del permiso individual, y `authority_sha256`, huella canónica de ese diccionario. La propuesta omite ambos campos al calcular los UUID. El plan aprobado fija además la huella completa del archivo. Cada solicitud, revisión y respuesta recuperada se valida con la sesión correspondiente. Una autorización de un refinador protegido mantiene su vínculo específico al lote.

**Estado de desarrollo.** El [ensayo](EXPERIMENTS.md#permisos-por-sesión-en-el-cliente-factorial) cubre el cliente y la preparación. El supervisor y el lanzador activos siguen requiriendo el permiso concreto de la sesión. Falta demostrar el relevo efectivo de una a otra con las autorizaciones del emisor. El tope de tres respuestas de V05 corresponde a esa única sesión. Un bloque con cuatro diálogos independientes podría requerir doce. El cliente no emite permisos, cambia límites ni autoriza reutilizaciones.

## Alcance del revisor y de la campaña

**Candidata del 18 de diciembre, pendiente de calificación en PGX.** El [compositor](../fases/04_integracion_ia/Infraestructura/perfil_campana_pgx.py) comprueba el exterior instalado y construye una entrega aparte. Conserva DQ-Pilot v11, el panel variable, el preselector v2, el revisor local de 2B, CT2L CPU FP32 con cuatro hilos y OSM literal. La [finalidad de campaña](../fases/04_integracion_ia/Infraestructura/alcance_campana.py) queda fijada al componer la copia. El [perfil de desarrollo](../src/tfg_phase0/pgx_purpose.py) conserva su texto único y sus permisos originales. En ambas entregas el perfil por sí solo carece de autoridad de ejecución.

Desde el candidato de respaldo, con el exterior instalado en `BASE_V11` y un destino nuevo, se puede componer la copia sin abrir servicios.

```bash
python3 -IB fases/04_integracion_ia/Infraestructura/perfil_campana_pgx.py "$BASE_V11" "$DESTINO_NUEVO"
```

Para reproducir el ensayo de la entrega antes de instalar, usar el [entorno CPU](../fases/06_analisis_documentacion/Reproducibilidad/cpu.lock.txt) con las pruebas del mismo candidato. Trabajar en una copia desechable.

```bash
pruebas="$PWD/fases/04_integracion_ia/Infraestructura/tests"
(
  cd "$DESTINO_NUEVO" || exit 1
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest --rootdir="$PWD" --import-mode=importlib -p no:cacheprovider -q \
    "$pruebas/test_pgx_campaign.py" \
    "$pruebas/test_pgx_reviewed_trajectory.py::test_registered_review_is_read_only_and_requires_two_independent_releases"
)
```

El compositor imprime la huella de `config/dialogue-exterior-campaign.json`. Antes de usarla, administración debe verificar la copia inmutable, los montajes de solo lectura y los roles. Usar la misma raíz para las fuentes nativas y el refinamiento. Montar los datos del perfil de Madrid bajo sus rutas relativas. El inventario exige `pool.json` con contrato `campaign-local-photo-pool/v1`, objetos locales por SHA, `exclusion.json`, las actas de exterior y listas vacías en `centro-metadata.json` y `retiro-metadata.json`. El [lector](../src/tfg_phase0/pgx_campaign.py) coteja fuentes y perfil, bloquea acceso de red a fotos y vuelve a comprobar exclusiones exactas y perceptuales al abrir la caché.

En la configuración del ejecutor, fijar `dq_recovery_policy=dq-flexible-admission-v11-variable-panel`, `dq_compact_history=true`, `qwen_text_prefill_mlp_tokens=256`, `qwen_text_profile=gb10_ats_contextual`, `dq_pilot_profile=gb10_ats_sequential`, `vlm_profile=gb10_ats_joint` y `vlm_worker=joint`. Cada una de las entradas `qwen_text_runtime`, `dq_pilot_runtime` y `vlm_runtime` identifica un original por `path` y `sha256`. Custodia coteja los bytes y el contenido de los dos primeros con los inventarios nativos antes de proyectar. Los montajes en las otras cuentas son de solo lectura. El ejecutor contrasta el tercero con el canal visual.

**Autorización por roles.** El [emisor de custodia](../scripts/pgx_campaign_supply.py) liga cada sesión al texto, consulta, variante y versión. Solo DQ genera Q1–Q3. El [productor](../scripts/pgx_review_producer.py) exige cierres independientes de DQ y de la revisión. Solo una pregunta admitida puede recibir una concesión del [observador](../scripts/run_factorial_observer.py). Tras tres rechazos semánticos liberados en una ronda, se coteja la continuidad de Atlas con el último ranking admitido y los recibos del libro. Se registra un diálogo parcial, con cero a dos turnos completos. Un veto de memoria o un cierre incierto impiden ese atajo. El lote VLM, cuando procede, requiere otro permiso ligado a la petición exacta del traspaso.

La [prueba de software](EXPERIMENTS.md#ensayo-de-la-entrega-exterior-de-campaña) usa datos ficticios. Falta acreditar en PGX la entrega concreta, el relevo entre sesiones, los refinadores y la separación efectiva de las cuentas. La proyección de campaña contiene enunciados literales contrastados con las fuentes en custodia. Comprobarla mediante el [cotejo de manifiestos](../fases/05_experimentos/Evaluacion_factorial/README.md#comprobación-de-las-descripciones-y-la-matriz-independiente), el par del socket, la cuota en vivo y las concesiones. Las tres abstenciones sobre fotos de desarrollo pertenecen al ensayo previo. La ejecución independiente prescinde de la reutilización de prefijos.

### Preguntas exclusivas y contraste positivo de desarrollo

El [compositor de campaña](../fases/04_integracion_ia/Infraestructura/perfil_campana_pgx.py) conserva hasta tres intentos por ronda y retira la selección de una pregunta de catálogo en el tercero. Se permite orientar a DQ-Pilot sobre el atributo. El modelo debe redactar la pregunta. El [emisor](../scripts/pgx_publish_reserved_operation.py) comprueba el paquete antes del despacho y la procedencia al reconciliar la respuesta nativa. Rechaza contingencia, selección de catálogo, respaldo y recuperación literal alternativa. La etiqueta final puede no existir al solicitar la revisión. El vínculo exigido es la entrada nativa cotejada, la salida de DQ liberada y su revisión independiente. Tres rechazos semánticos dejan la última clasificación válida y ningún permiso de respuesta para esa ronda.

En custodia, fijar los hechos visibles antes de conocer las preguntas. Usar enunciados breves en español, con un referente inequívoco y soporte individual. La [proyección](../scripts/run_factorial_observer.py) exige al menos una vista autorizada por enunciado y filtra códigos y fuentes en los literales. Codex selecciona hasta tres enunciados por alias o deja la duda explícita. El relato y el historial de la sesión sirven de contexto. No se entregan la clave de corrección, archivos originales, posiciones, clasificaciones ni datos de otros brazos. Los recibos privados conservan solicitud, pregunta, aclaraciones, historial, respuesta, evidencia y abstenciones. Una recuperación debe reproducir el recibo. Mantener la comprobación de cuenta Pro y gasto adicional deshabilitado. Los [límites de Codex](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) pueden obligar a pausar.

El [contraste retrospectivo](EXPERIMENTS.md#recepción-remota-y-preguntas-propias-de-dq-pilot) acredita que hay soporte para dos respuestas de desarrollo. Para aceptar el servicio, reservar una escena de desarrollo autorizada con hechos y clave de corrección separados antes de iniciar. El revisor independiente debe comprobar la foto, el referente, el dato nuevo y la abstención. Exigir pregunta propia liberada, generación efectiva con la cuenta incluida, proyección sin fugas, respuesta pertinente, recibo y reapertura sin nueva generación. Si no surge una pregunta contestable, conservar el resultado y el pendiente. No inducirla modificando el relato, el banco de hechos o la galería. Las aclaraciones parciales pertenecen al control de contrato. El perfil actual admite una sola pregunta sin aclaraciones por turno.

### Comprobación de concesiones y diálogos parciales

**Candidato del 19 de diciembre.** La revisión previa exigía tres intercambios también para las sesiones cerradas con cero, uno o dos tras los rechazos semánticos previstos. Ahora el [emisor](../src/tfg_phase0/pgx_observer_dispatch.py) vincula el compromiso de campaña a la variante, sesión y permiso, incluso sin intercambios. Si se reabre una pregunta, la [sesión del observador](../src/tfg_phase0/pgx_observer_session.py) conserva la primera marca local de comprobación de esa operación en `*.checked.json` junto a las huellas de operación y concesión. Otra sesión con respuesta recuperada tiene su propia comprobación. El registro carece de respuesta, texto y GT. No acredita la hora del proveedor ni implica una generación.

En custodia, [review_campaign_exchanges](../src/tfg_phase0/observer_custody_review.py) recibe el compromiso del emisor por canal independiente, el UUID, la huella del permiso y el número de rondas del traspaso ya conciliado. Coteja por ronda el sobre, la concesión, el recibo y la marca del observador frente a su copia privada y el vencimiento. Cero intercambios no aportan ninguna respuesta. Mantener el cotejo del traspaso y las liberaciones en el libro de Atlas. [Pruebas de los cuatro recuentos](../fases/04_integracion_ia/Observador/tests/test_observer_custody_review.py) y [recuperación por socket](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_campaign.py).

El enlace de sesión cambia de huella en la entrega nueva. No sustituir módulos en servicio ni reutilizar permisos de otro perfil. Conservar `ca138f1`, el perfil original y los expedientes para el contraste histórico de B-11 con su código correspondiente. `review_in_custody` mantiene los tres intercambios y ninguna de las dos funciones certifica B-11.

## Ejecución prolongada

Cuando quedan variantes y PGX devuelve un resultado de envío desconocido, un permiso divergente, un veto terminal, un fallo de liberación, de memoria, de preflight, una interrupción sin recuperación o una excepción inesperada, el [ejecutor](../src/tfg_phase0/factorial_execution.py) conserva el fallo de la fila y [detiene el despacho](EXPERIMENTS.md#parada-del-bloque-entre-variantes). La salida pública es `paused` con motivo `pgx_dispatch_stopped` y código 3. La supervisión respeta la pausa incluso si [el hijo termina entre la escritura del veto y la devolución del código](EXPERIMENTS.md#interrupción-entre-el-cierre-y-la-pausa). Tras conciliar reservas y permisos, la siguiente invocación autorizada verifica el cierre y prosigue con la fila siguiente. Una falta de cobertura acreditada conserva su tratamiento normal.

**Desarrollo del 15 de diciembre.** El [ejecutor](../scripts/run_factorial_runtime.py) puede reabrir el transporte tras indisponibilidad o falta de cuota con esperas acotadas por la ventana. Coteja permiso y manifiesto antes de volver a entrar. Conserva `observer-waits` con tiempos, estado y enlace al recibo anterior. Un intento de generación pendiente de resultado queda sin repetir. Los errores de identidad y de protocolo quedan fuera de la reconexión automática.

`run` devuelve una línea JSON agregada sin los identificadores del expediente. `completed` significa que todas las filas tienen terminal, incluidos los fallos. `limit_reached` indica el límite solicitado de filas nuevas. Los dos devuelven 0. `paused` devuelve 3 y conserva el motivo público. Un contador `finished` nulo significa que la ventana o el servicio impidió llegar al recuento. El controlador propaga la pausa sin gastar reinicios. Si ya existe el último terminal, la misma orden verifica el conjunto y reconstruye los informes que falten sin solicitar otra respuesta. Para recuperar solo el informe tras caducar la autorización, usar `export-operations`.

El bloque Bash de lanzamiento añade `--supervise` a `run` solo si la autorización incluye `runner_restart_limit` entero positivo. El ejecutor vuelve a validar el permiso. El proceso padre registra el límite de altas y los reinicios bajo `controller`. Admite la pérdida del hijo por SIGKILL sin incremento de cierres por OOM o la salida temporal 75. Un permiso sustituido, el fin de ventana, un error definitivo y una cancelación detienen la recuperación. Se conservan el directorio y las filas empezadas. La muerte del padre o el reinicio del host todavía requieren el supervisor de servicio y la conciliación de Atlas. La prueba local usó un hijo desechable.

Antes de la campaña se levantan el observador y el ejecutor como servicios del host con cuentas separadas, entorno sin credenciales de Data&AI para el observador y un directorio del socket creado para compartir por grupo. Se comprueban la identidad del par, la conectividad, la autorización del observador, la cuota de la cuenta de ejecución, la autenticación guardada de ChatGPT y los permisos de entrada y salida. Los siguientes comandos se distribuyen entre los roles **tras calificar, congelar, integrar y admitir la cohorte**. Usar la raíz de la entrega verificada en cada servicio. El ejecutor recibe `ATLAS_CAMPAIGN_DIALOGUE_SHA256` por un canal de confianza, sin la variable del perfil de desarrollo.

Custodia usa un directorio propio `CUSTODIA`, UID 0 y modo `0700`, sin GT. Conserva la plantilla `development_centre_trajectory_scope_v2.json` como `template.json`, los inventarios `control-assets.json` y `dialogue-assets.json`, `observer.manifest.json`, `observer.budget.json`, `runtime-config.json` y el borrador `channels.json`. En `parameters.json` figuran `operator_root`, `authority`, `starts_at` y `expires_at`. En `services.json` figuran las rutas absolutas privadas `supervisor`, `launcher`, `mounts`, `inboxes`, `grants` y `release_cache`. En `dialogue-assets.json`, `views` asocia la huella de cada JPEG de panel a la del original de la caché. Antes de entregarlo, custodia coteja además el identificador de imagen, el original en el inventario sellado y el dictamen de exterior. El emisor calcula los sellos desde esos originales. En el supervisor, `qwen_text_prefill_mlp_tokens` debe activar el mismo perfil de 256, el socket del intermediario debe coincidir con el del lanzador y el validador de calidad visual debe coincidir con la fuente sellada del ejecutor. El presupuesto exige constancia vigente de uso incluido, como máximo 600 generaciones, sin gasto adicional.

```bash
# Solo después de congelar y admitir los originales. Custodia conserva su propio archivo.
python scripts/run_factorial_observer.py --archive "$ORIGINALES" project --output "$ENTREGA"

# La cuenta del observador recibe solo la entrega y el sello por canal independiente.
# GRANTS es de solo lectura y pertenece al publicador de concesiones.
observador=(python scripts/run_factorial_observer.py --archive "$ENTREGA" --codex "$CODEX_BIN"
            --projection-sha256 "$SELLO_ENTREGA" --session-grants "$GRANTS"
            --grant-publisher-uid "$PUBLISHER_UID")
"${observador[@]}" freeze --manifest "$MANIFEST"
# Transferir el manifiesto sellado a custodia y la copia pública a inferencia.

# Cuenta de inferencia. Proponer identidades sin permisos ni despacho.
python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA" propose-sessions --cohort "$COHORT" \
  --runtime-config "$RUNTIME" --protocol "$PROTOCOL" --observer-manifest "$MANIFEST" \
  --pgx-runtime-config "$PGX_CHANNELS_DRAFT"

# Custodia coteja y recibe proposal.json. Calcula la delegación y revisa sus límites.
python scripts/pgx_campaign_supply.py "$CUSTODIA" --inspect
python scripts/pgx_campaign_supply.py "$CUSTODIA" --project "$SELLO_DELEGACION"

# Inferencia recibe la copia de solo lectura de runtime.json con las 400 huellas.
python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA" prepare --cohort "$COHORT" \
  --runtime-config "$RUNTIME" --protocol "$PROTOCOL" --observer-manifest "$MANIFEST" \
  --pgx-runtime-config "$PGX_RUNTIME_CONFIG"

```

El sello de los canales determina `derivation_authority_sha256` de supervisor y lanzador y `campaign_gpu_window.scope_sha256` del supervisor. Cotejar ambos servicios, con el mismo plazo y propósito `atlas_campaign`. Custodia recibe el `manifest.json` definitivo. La autoridad externa emite `approval.json` para ese manifiesto con `delegation_sha256`, `namespace_sha256`, `profile_sha256`, `starts_at` y `additional_spend_allowed=false` además de los campos de lanzamiento. Inferencia recibe únicamente una copia administrativa legible del permiso. Las huellas de delegación y aprobación se calculan sobre JSON canónico.

Bajo una orden posterior específica, iniciar por separado los procesos siguientes. Primero custodia publica el presupuesto y espera el primer inicio. El operador sigue el buzón. El observador verifica la cuota antes de abrir el socket. El ejecutor puede entrar cuando los servicios estén listos.

```bash
# Custodia de operaciones, UID 0
python scripts/pgx_campaign_supply.py "$CUSTODIA" --supply "$SELLO_APROBACION"
# Operador, UID 1000
python scripts/pgx_review_producer.py --config "$SUPERVISOR" --native-config "$MOUNTS" \
  --campaign "$INBOXES" "$OPERATOR_ROOT"
# Observador, UID 995
"${observador[@]}" serve --socket "$SOCKET" --sha256 "$OBSERVER_SHA"
```

Reabrir con las mismas entradas y los mismos directorios. `RECONCILE_TERMINAL` exige comprobar los originales de custodia antes de continuar. La retirada de un permiso debe alcanzar tanto el registro de operaciones como las concesiones del observador.

El lanzamiento requiere los valores reales de la campaña preparada y su
autorización específica. `STOP_AT` se toma de la ventana autorizada en
formato ISO 8601 con zona horaria. `DRAIN_SECONDS` es el margen de esa
misma ventana. Si una variable de este ejemplo no está definida o está
vacía, el bloque termina antes de invocar el ejecutor.

```bash
(
  set -e
  : "${CAMPAIGN:?Falta el directorio de campaña}" "${PROFILE:?Falta el perfil}" \
    "${PROFILE_SHA:?Falta la huella del perfil}" "${COHORT:?Falta la cohorte sellada}" \
    "${RUNTIME:?Falta la configuración de ejecución}" "${PROTOCOL:?Falta el protocolo}" \
    "${MANIFEST:?Falta el manifiesto del observador}" "${SOCKET:?Falta el socket del observador}" \
    "${PGX_RUNTIME_CONFIG:?Falta el manifiesto PGX}" "${APPROVAL:?Falta la autorización de campaña}" \
    "${STOP_AT:?Falta la hora de cierre autorizada en ISO 8601 con zona horaria}" \
    "${DRAIN_SECONDS:?Falta el margen de drenaje en segundos}"
  reinicio=()
  limite=$(python -IB -c 'import json,sys
with open(sys.argv[1], "rb") as f:
    permiso=json.load(f)
n=permiso.get("runner_restart_limit", 0)
if type(n) is not int or n < 0:
    sys.exit("Límite de reinicio inválido")
print(n)' "$APPROVAL")
  if [[ "$limite" != 0 ]]; then reinicio=(--supervise); fi
  python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
    --profile-sha256 "$PROFILE_SHA" run --cohort "$COHORT" --runtime-config "$RUNTIME" \
    --protocol "$PROTOCOL" --observer-manifest "$MANIFEST" --observer-socket "$SOCKET" \
    --pgx-runtime-config "$PGX_RUNTIME_CONFIG" --approval "$APPROVAL" \
    --stop-at "$STOP_AT" --drain-seconds "$DRAIN_SECONDS" "${reinicio[@]}"
)
```

`run` procesa secuencialmente las filas pendientes. `--maximum-new` permite acotar el tramo. El manifiesto liga la autorización al directorio de ejecución y a la huella del observador. El bloqueo del directorio se obtiene antes de abrir el almacén de sesiones. El JSON de autorización vigente fija `contract: atlas-factorial-campaign-authorization/v1`, `approved`, `scope: definitive_factorial`, `manifest_sha256`, `protocol_sha256`, `observer_sha256`, `maximum_rows: 400`, `automatic_retries: 0`, `dialogue_runtime_qualified`, `observer_transport_retries_authorized`, `vlm_worker`, `authority` y `expires_at` con zona horaria. StageLease, MemoryGuard y los presupuestos de etapas siguen siendo los del runtime ordinario. Una pausa por guarda o autorización pendiente conserva la sesión. Los fallos de una consulta se registran con su etapa y se continúa cuando las guardas lo permiten. Un error compartido de socket, identidad o presupuesto conserva la fila actual en pausa. Reanudar usa el mismo directorio y la misma sesión. Una operación interrumpida sin confirmación del worker mantiene su estado de fallo. Los 400 terminales, incluidos fallos y cobertura insuficiente, participan en el registro y en los denominadores que correspondan. El subcomando `evaluate` exporta las métricas en CSV y los resultados por fila en JSON con el sidecar autorizado.

La configuración PGX de `$PGX_RUNTIME_CONFIG` se fija en `prepare` y se vuelve a cotejar en `run`. La entrega exterior usa CrossText2Loc CPU FP32 de cuatro hilos, OSM literal local y únicamente `vlm-batch` como canal protegido de refinamiento. El manifiesto fija las fuentes nativas, el historial y la geometría regional.

El ejecutor prepara el manifiesto con el mismo bloqueo de escritor que usa al reanudar. Se pueden distribuir tramos cortos mediante `--maximum-new` y `--stop-at` dentro de la vigencia concedida. Conservar directorio, runtime, cohorte, protocolo, observador, permisos y estado de custodia. Al alcanzar el margen de cierre, conservar la fila pendiente. Si caduca la delegación, detener los despachos y conciliar lo reservado. Cambiar su fecha alteraría las 400 huellas. La reanudación tras sustituir una delegación caducada queda fuera de lo verificado.

Una vez cerradas las 400 filas, la cuenta de inferencia puede reconstruir el informe operativo con `export-operations` sin acceso a las referencias. Solo la cuenta de evaluación autorizada a leer el fichero de referencias puede ejecutar la evaluación geográfica.

```bash
python scripts/run_factorial_runtime.py "$CAMPAIGN" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA" evaluate --references "$REFERENCES" --output "$REPORT"
```

La prevalidación lee los 400 terminales, comprueba los ocho brazos de
cada una de las 50 identidades y coteja sus huellas contra el cierre
antes de abrir las referencias geográficas. El export conserva filas
fallidas y cobertura ausente junto con los denominadores explícitos.
[Ejecución y cotejo del manifiesto](../scripts/run_factorial_runtime.py) ·
[Métricas y exportación](../src/tfg_phase0/factorial_execution.py).

### Criterios de campaña para revisar antes de congelar

Cada ubicación conserva el mismo literal en sus ocho variantes. El registro
espera 400 terminales y usa una sola identidad de fila al reanudar. Las filas
en pausa conservan el checkpoint. La reanudación continúa con el mismo
directorio, manifiesto y sesión. Los fallos y coberturas ausentes conservan
su estado y su diagnóstico en el registro. Una fila terminal sin ranking
cuenta como fallo en los indicadores de acierto para los que la referencia
sea elegible y deja vacía la distancia mínima. El cierre técnico con ranking
admitido se evalúa con el orden publicado y su estado de etapa. Las respuestas
inciertas se conservan literalmente y la tasa del diálogo se obtiene de las
admisiones por intento y ronda, con los vetos técnicos en el denominador
operativo.

El evaluador calcula Recall@1/5/10 y GeoRecall@1/5/10 a 25, 50, 100 y
500 m. El recall exacto incluye posiciones asignadas y fuera de cobertura.
Las referencias de borde o precisión insuficiente quedan fuera de ese
indicador según su estado fijado antes de la campaña. GeoRecall usa las
referencias de la cohorte completa. Los efectos e interacciones comparan los
ocho brazos emparejados por ubicación. El análisis abre las referencias solo
después de verificar los 400 terminales y su manifiesto de cierre.
[Denominadores y contrastes](../src/tfg_phase0/factorial_execution.py).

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

Si se pierde el transporte durante el margen y el expediente
conserva una operación protegida recuperable, el ejecutor pausa la
fila. La siguiente ventana coteja la misma operación con Atlas
desde la misma sesión. La prueba de CPU reproduce el corte de
transporte, comprueba que la espera mantiene el expediente y
verifica una única identidad de operación tras reanudar.
[Recuperación y corte absoluto](../tests/test_factorial_runtime_adapter.py).

La exportación publica el CSV de forma atómica y acepta repetir
la evaluación con los mismos datos. Puede completar un CSV
truncado por la versión anterior si el informe JSON coincide y
los bytes ya escritos son un prefijo exacto del CSV. Un conflicto
de contenido conserva los dos archivos para revisión.
[Regresión de exportación](../fases/05_experimentos/Evaluacion_factorial/tests/test_factorial_execution.py).

El lanzador emite una sola invocación `codex exec` por contexto nuevo con soporte disponible. Usa sesiones efímeras, herramientas desactivadas, esquema de salida y un tiempo máximo. La implementación no usa la API Data&AI para observar. Se miden los tokens devueltos por Codex. La CLI con el proveedor OpenAI integrado gestiona reconexiones de transporte y su configuración no admite sobreescribir los límites de ese proveedor. El lanzamiento definitivo exige que su autorización cubra explícitamente ese comportamiento con `observer_transport_retries_authorized`. El ejecutor y el observador aplican cero relanzamientos automáticos de inferencias. [Ejecución no interactiva](https://learn.chatgpt.com/docs/non-interactive-mode) · [Configuración de transporte](https://learn.chatgpt.com/docs/config-file/config-reference).

Las dos sondas reales del 29 de noviembre de 2026 usaron Codex CLI 0.172.0, ChatGPT y GPT-6.2 Sol. Con una vista sintética y dos preguntas, registraron entre 13.072 y 13.112 tokens de entrada y 22 de salida por sonda. La segunda pasó por el socket y comprobó la reutilización sin otra llamada al modelo. Extrapolar 600 llamadas iguales sin caché equivale a unos **395–397 créditos** a la tabla publicada para ese modelo. La cifra es orientativa porque las imágenes, preguntas, historial, modelo, caché y plan alteran la cifra. La tarifa corresponde a velocidad Standard. Para GPT-6.2 Sol, la documentación publica estimaciones variables de 17 a 180 mensajes locales por cinco horas en Plus y Business estándar, con posibles límites semanales. La cuota disponible, el plan y el coste marginal de la cuenta definitiva se verifican en su panel de uso antes de autorizar el lote. Las cifras publicadas sirven para planificar el presupuesto y las pausas de cuota. El runtime local mantiene su presupuesto histórico de 165,89–223,36 h, más preguntas, paneles y respuestas. El flujo puede quedar desatendido varias noches con los perfiles actuales. [Precios y límites de Codex](https://learn.chatgpt.com/docs/pricing) · [Presupuesto del factorial](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#escenarios-gb10-con-presupuesto-visual-por-tramos).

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

**Ruta candidata de uso incluido del 15 de diciembre.** El [servicio](../scripts/run_factorial_observer.py) separa `project`, `freeze` y `serve`. El primer paso valida las 50 posiciones únicas, las cotas declaradas, el inventario y los vínculos a los archivos en custodia. La validación científica y la comprobación fotográfica siguen a cargo del custodio. La transferencia entre cuentas entrega solo el directorio proyectado con dueño UID 995 y modo 0700. El sello de la proyección debe llegar por un canal de confianza. Mantener el índice original en custodia para el evaluador. El sellado local no inicia Codex.

El publicador deposita en el buzón de concesiones `<parent_sha256>.budget.json`, legible por el observador y sin permisos de escritura para grupo u otros. El contrato `atlas-observer-included-only/v1` liga `observer_sha256` al `parent_sha256` del manifiesto de sesión, `maximum_calls` al máximo aprobado y `confirmed_at` y `expires_at` a una ventana con zona horaria. Exige `additional_spend_allowed=false`, la huella `proof_sha256` de la comprobación de cuenta y el sello canónico `sha256` del cuerpo. Un porcentaje de cuota no demuestra ausencia de cargos. Antes de emitir, el publicador debe comprobar que el uso adicional de pago está deshabilitado. Si no puede acreditarlo, no emitir. La lectura de cuota se repite antes de cada generación. Se conservan los intentos incluso si falla la llamada.

La [prueba sintética](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_operational_transport.py) rechazó un permiso caducado, otra identidad, gasto adicional y soporte modificado. El 16 de diciembre el titular comunicó el 91 % semanal disponible. En la [prueba real posterior con Terra Low](EXPERIMENTS.md#activación-de-terra-en-pgx) la ventana primaria indicó un 89 % antes y después. Se mantiene la exigencia de tres intercambios reales de B-11.

El [publicador de desarrollo](../src/tfg_phase0/pgx_observer_dispatch.py) deposita el recibo aprobado antes de esperar el paquete E0. Comprueba que se refiere a un solo expediente y que sigue vigente hasta el fin de ventana. Para cada generación, el servicio contrasta la integridad del recibo antes y después de consultar la cuota y revalida la concesión de la pregunta. Una respuesta persistida se recupera sin otra generación. [Prueba del titular](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) · [Límites de la prueba de sistema](PGX_ACTIVACION_OPERATIVA.md#candidato-del-16-de-diciembre).

### Contrato histórico con reserva monetaria

El contrato siguiente se conserva para reproducir los controles anteriores. La vía de campaña actual exige la entrega de texto con uso incluido y no utiliza esta reserva.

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
Recibo de recepción (evidencia local).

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
cuentas. [Preparación de expedientes](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#preparación-de-expedientes-con-fuentes-visuales-autorizadas).

El arranque del ejecutor comprueba que la configuración protegida
habilite `f53-extraction` y `vlm-batch` antes de abrir el observador o
registrar filas. El manifiesto de prueba puede prepararse offline. El
despacho de una campaña exige ambos perfiles y CT2L CPU FP32 de cuatro
hilos. Cada refinamiento que requiera inferencia presenta su propio
permiso y recibo de liberación. [Ejecutor](../scripts/run_factorial_runtime.py) ·
[Configuración y calificación de los puertos](PGX_ACTIVACION_OPERATIVA.md#reserva-protegida-candidata-para-los-refinamientos).

El expediente interactivo H37 aportó otro control con terminales
reales liberados. El adaptador clasificó el cierre como
`valid_without_refinement`. Los 14 terminales de diálogo y el
resultado neutral de OSM permitieron reconstruir en memoria V05–V08.
Los cuatro brazos conservaron los mismos 50 candidatos y su orden.
El gate de entrada rechazó el expediente por su modo interactivo
y revisión dirigida. El cotejo abrió cero sesiones, modelos y filas
de campaña.
Prefijo y proyecciones H37 (evidencia local).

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

El [escenario con reutilización](../fases/05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md#presupuesto-de-cierre-y-escenarios-de-reutilización)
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
Cotejo de paneles (evidencia local).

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

## Admisión flexible en el factorial

El ejecutor registra la versión de admisión flexible
(`dq-flexible-admission-v1`, `dq-flexible-admission-v2` o
`dq-flexible-admission-v3`) y la
admisión de cada intento junto al identificador de su operación.
La reutilización de prefijos exige coincidencia de política. La
proyección protegida de la pregunta debe corresponder al terminal
liberado y a la entrada de la operación. La revisión dirigida liga
su recibo a la proyección y al panel. Hasta que se recibe, la misma
sesión permanece en `awaiting_question_review`. Al reanudar, el
observador solo recibe la pregunta ya admitida y su contexto literal.

Una regresión en el ejecutor local reprodujo B en Q1, C y A en Q2
y B en Q3. Completó los cuatro rankings, contestó tres preguntas
y registró cuatro intentos. El caso simula terminales protegidos y
se ejecuta en CPU. Otro cotejo aplicó el adaptador a los terminales
reales H29 y H27 y al cierre parcial H31. Conservó los niveles,
los cuatro rankings de cada trayectoria completa, sus 50 reservas
y las condiciones de OSM y VLM. Las pruebas tuvieron cero
lanzamientos de campaña y el observador instalado conserva sus
requisitos de red, identidad y cuota.
[Prueba del ejecutor](../tests/test_factorial_runtime_adapter.py) ·
Proyección de terminales reales (evidencia local).

La reproducción de H33 verificó el caso con cambio efectivo de
orden y obtuvo `succeeded`, además del estado `applied` en la
etapa visual. En H29, la etapa visual también figura como
`applied` y los ajustes conservan el orden. Se registra
`valid_without_refinement` como resultado de la comparación de
órdenes. Los códigos de etapa conservan la evidencia de las
inferencias visuales de los dos casos.
Cotejo de siete terminales y estados de etapa (evidencia local).

### Presupuesto con cuatro V08 completas

Los tiempos de H27, H31, H33 y H29 aportan medianas de 84,50 s
para E0 y 739,00 s para las tres rondas adicionales. El segundo
intervalo incluye paneles, preguntas, actualizaciones textuales y
recuperaciones CT2L, además de la coordinación automática. Las
medianas de testigo, revisión y readmisiones o pausas fueron
18,71, 91,96 y 93,54 s por diálogo, respectivamente.

| Proporción supuesta de lotes visuales con inferencia | Prefijos admitidos (h) | Despachos separados (h) |
|---|---:|---:|
| 0 % | 15,48 | 61,83 |
| 50 % | 18,91 | 65,26 |
| 100 % | 22,33 | 68,69 |

El escenario de prefijos usa 100 E0, 50 diálogos, 100 operaciones
F5.3–OSM y 200 lotes visuales para conservar 400 resultados
independientes. El escenario separado usa 400 E0, 200 diálogos,
200 operaciones F5.3–OSM y 200 lotes visuales. Los intervalos
incluyen las esperas internas registradas y las tres medianas
de intervención. Si cada E0 exigiese madurar otra ventana desde
el primer envío, se añadirían 1,78 h o 7,13 h, respectivamente.

Los escenarios suponen tres rondas concluidas en cada diálogo y
cobertura F5.3 equivalente a la de esta muestra. Un selector híbrido
activo, la frecuencia de cierres parciales y el tiempo del observador
instalado quedan pendientes de medir. Los dos lotes visuales activos
y los dos fallbacks permiten acotar escenarios de coste. La frecuencia
de activación en la campaña sigue por medir. La campaña oficial
permanece en 0/400.
Cálculo y lecturas de origen (evidencia local) ·
[Mediciones de las cuatro V08](../fases/04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion-v08-con-admisión-flexible-e-inferencia-visual-efectiva).

### Proyección actualizada con el H33 cartográfico

La quinta V08 completa aporta una medición con OSM y VLM activos.
Con la misma estructura de prefijos y las intervenciones registradas,
el rango pasa a 15,35–22,36 h desde la admisión. Los despachos separados
quedan en 61,33–68,50 h. Con prefijos, OSM activo y VLM en fallback,
la proyección es 15,52 h. Con VLM activo y OSM en fallback, es
22,20 h. El modelo sigue condicionado a diálogos completos y a la
identidad de los prefijos. El tiempo del selector y el observador
instalados quedan fuera de estos escenarios.
Cálculo con cinco V08 (evidencia local).

Al añadir la sexta ejecución completa, el escenario con prefijos
y atención local quedó entre 15,09 y 21,70 h. El cálculo con igual
peso por escena quedó entre 15,09 y 21,72 h. Agrupa las réplicas
de H33 dentro de una escena y conserva cuatro escenas distintas.
Ambos intervalos son escenarios entre fallbacks y refinamientos
activos, condicionados a obtener diálogos de tres rondas y
prefijos verificados. El modelo deja fuera el inicio protegido,
la cuota del observador, las activaciones híbridas y los cierres
anticipados de la campaña.
Proyección al incorporar el factorial de H33 (evidencia local).

### Presupuesto con siete V08 completas

El presupuesto desde la admisión queda en 14,64–20,85 h con
prefijos verificados y en 58,47–64,84 h con despachos separados.
Con igual peso por escena, el escenario con prefijos queda en
14,86–21,48 h. Se incluyen observación, revisión y readmisiones
locales. Faltan mediciones de ingreso, selector y observador
instalados.
Proyección y supuestos (evidencia local).

El presupuesto con prefijos presupone un brazo base de diálogo
completo por ubicación. Si cinco de los 50 brazos base terminan
antes de E3, pueden requerirse 15 arranques independientes.
Con las medianas de desarrollo y tres rondas completas por
arranque, esos 15 recorridos representan 4,03 h hasta E3.
El tiempo efectivo depende de la etapa alcanzada en cada
recorrido y de los refinamientos posteriores. La frecuencia de
brazos base incompletos de la cohorte sigue por medir.
[Condición de reutilización](../backend/atlas_api/factorial_adapter.py) ·
Medianas desde la admisión (evidencia local).

### Sensibilidad con la V08 H33 de 916,73 s

Con la referencia H33 de 916,73 s y el contraste de 978,45 s hay nueve
V08 completas de cuatro escenas. Con igual peso por escena, las dos
condiciones extremas estiman 14,78–21,38 h con prefijos verificados y
59,05–65,81 h con despachos separados. Incluyen observación, revisión y
readmisiones locales. Esperar una ventana inicial por E0 añadiría 1,78 h
o 7,13 h respectivamente. Los tramos ya contienen las esperas internas
de estabilidad. Quedan por medir el selector y observador protegidos,
la coordinación de campaña y el efecto de los cierres anticipados.
Cálculo y nueve recibos (evidencia local).

### Ejecución privada del adaptador con modelos reales

El brazo de desarrollo H28 `D1-O1-V1`
`ID_LOCAL` entró por el adaptador
factorial ordinario. La API en modo testigo ocultó los rankings,
el área y las operaciones. El adaptador pausó mientras se
preparaban la revisión de Q1 y el recibo del testigo, ligó ese
recibo a la variante y a la pregunta literal y entregó la
respuesta una vez. Qwen y CT2L completaron E1. Las dos Q2
recibieron C por repeticiones y preguntas compuestas. El
ejecutor conservó la misma sesión, el historial literal y ese
terminal técnico. El testigo de desarrollo se comprobó en un
contenedor sin red, con el expediente de observaciones como
única fuente física. La campaña oficial conserva 0/400.
Preselección local (evidencia local) ·
Cotejo del brazo real H28 (evidencia local).

El segundo brazo de desarrollo, H29 `ID_LOCAL`,
usó el literal, el catálogo y la política v2 de la V08 interactiva.
Los dos rankings, E0 y E1, coincidieron en consulta, puntuaciones y orden
de los 1.671 candidatos. Coincidieron por huella y orden las diez fotos
de E0. E1 compartió ocho de nueve. Las peticiones textuales de DQ-Pilot
y el turno contestado fueron idénticos en el tramo común. Q1 se admitió
como B y el adaptador entregó su recibo aislado una vez. Q2 pidió primero
una propiedad genérica y luego combinó el tipo de un edificio impreciso
con sus detalles. Ambos intentos quedaron como C y el cierre conservó
E1. El modo testigo mantuvo privado el Top-10 técnico. El contraste
coteja hasta E1. Las fotos y los recorridos posteriores difieren.
Cotejo del brazo real H29 (evidencia local) ·
Comparación con el interactivo (evidencia local).

### Ejecución H29 con referentes sustentados

El brazo H29 v3 `ID_LOCAL` entró
por el adaptador factorial ordinario en modo testigo. El primer intento
de Q1 combinó dos peticiones y se descartó en la revisión estructural.
El segundo preguntó por la presencia de un conjunto arquitectónico
y se admitió como B. El adaptador pausó, verificó y entregó una sola
vez el recibo del testigo aislado. La respuesta conservó la incertidumbre
sobre ese conjunto. Los 1.671 resultados de E1 conservaron el orden
de E0. Los dos intentos de Q2 reincidieron en la misma observación y
cerraron como C. El segundo volvió a dar por visible el conjunto.
El modo testigo mantuvo privados los rankings, el área y la traza de
operaciones. El recuento oficial sigue en 0/400.
Ejecución del adaptador y recibo vinculado (evidencia local) ·
Cotejo de la sesión (evidencia local).

H29 con v3 `ID_LOCAL` conservó la
misma sesión al pausar por revisión y mientras llegaba el recibo
aislado del testigo. Q1 admitió una B en el segundo intento. Su
respuesta incierta conservó la recuperación. Q2 rechazó dos
preguntas redundantes, con un referente sin apoyo en el segundo
intento. El ejecutor cerró en E1. El caso registra un solo recibo
del observador, 826,72 s hasta el cierre técnico desde la admisión
y 891,18 s desde el primer envío.
Brazo H29 con v3 (evidencia local) ·
Intentos y tiempos (evidencia local).

### Primera V08 completa del brazo factorial v3

El primer arranque factorial de H33 se canceló tras el rechazo de
un marcador de revisión heredado. Se conservaron E0 y los dos
terminales liberados. El segundo alcance usó la revisión flexible
del adaptador desde el inicio. El diagnóstico terminó antes de
generar preguntas o solicitar un recibo al observador. La campaña
oficial permanece en 0/400.
Liberación del diagnóstico (evidencia local).

H33 cartográfico `ID_LOCAL` completó
la variante D1-O1-V1 con el mismo perfil computacional, el literal inicial y
la política v3 del interactivo. Las tres preguntas B se admitieron
al primer intento. Coincidieron las tres respuestas, las consultas
de CT2L, las 1.671 puntuaciones por estado E0–E3, las puntuaciones
de OSM y VLM y el Top-10 final. El adaptador enlazó los tres recibos
de observación a la sesión. Las fotos candidatas, los rankings y
las operaciones quedaron fuera de la vista del testigo. Dos
respuestas inciertas conservaron el ranking y la reserva final
contiene 50 candidatos.
El panel E0 compartió nueve fotos. E1 y E2 compartieron las diez
fotos por orden y huella. La prueba comenzó con la normalización
textual y la cobertura cartográfica ya fijadas. El testimonio
local estaba verificado y la revisión era supervisada.

El Top-10 interno quedó registrado a los 1.082,21 s desde la
admisión y a los 1.146,64 s desde el primer envío según el SSE.
La diferencia observada desde la admisión fue de 82,31 s
respecto al interactivo. La pared automática bajó 8,56 s.
La revisión duró 215,61 s y la observación 1,94 s. E1 entró
directamente en recuperación. El caso acredita la paridad
funcional de los resultados en desarrollo y deja pendiente la
operación desatendida con el observador instalado.
Paridad interactiva y factorial de H33 (evidencia local) ·
Recibos del adaptador (evidencia local) ·
Cotejo cartográfico y visual (evidencia local).

La repetición interactiva posterior completó las tres rondas y
reprodujo además las fotos de los tres paneles y del lote VLM por
huella. Coincidieron los literales, las respuestas, las cuatro
consultas y los rankings. OSM y VLM produjeron las mismas
puntuaciones y el mismo Top-10. Las fuentes de control y
normalización incorporaban las correcciones posteriores. El
tiempo desde la admisión fue 967,69 s y la pared automática
894,20 s. El factorial previo registró 1.082,21 y 864,14 s
respectivamente. La revisión local fue más breve en la repetición.
Paridad de fotos y resultados (evidencia local).

El adaptador vigente reconstruyó dos veces la salida de una copia
del cierre factorial de H33. Validó las 1.671 filas y reprodujo el
JSON diagnóstico byte a byte. El expediente histórico carece del
manifiesto y de los recibos de inicio y cierre de fila del diario
operativo. La prueba de cola interrumpida y reparación de CSV usó
por ello su expediente sintético. Reprodujo el mismo terminal
`Interrupted`, conservó la fila previa y restauró el prefijo del CSV
sin añadir filas ni despachar workers.
Cotejo de recuperación (evidencia local).

## Comprobación de B-11 antes de una trayectoria real

13 de diciembre de 2026. **Pendiente de acreditación real.** La [copia de simulación](../scripts/prepare_factorial_development_candidate.py) solo prepara y contrasta software de desarrollo. Rechaza configuración PGX y no emite autorizaciones. No se convierte en un ejecutor operativo cambiando una bandera.

### Evidencia disponible

En la simulación de ocho brazos se comprueban cuatro estados, tres intercambios, procedencia de la reserva de 50, reutilización de prefijos y ramas de OSM y VLM hasta Top-10. El inventario simulado tiene 256 entradas. Los 52 cambios independientes de B-11 cubren siete campos en cuatro estados, seis campos en tres rondas y seis controles finales. Además se rechazan 52 alteraciones del supervisor, la revisión y la reanudación. Los escenarios conservan 22, 24 o 27 posiciones según el número de intentos y revisiones. El máximo de la traza lógica sigue en 33. Las reaperturas se prueban antes y después de persistir la revisión y al completar cada brazo.

La [prueba de enlace con custodia](../fases/05_experimentos/Evaluacion_factorial/tests/factorial_custody_integration.py) reproduce las ocho ramas y contrasta los tres recibos persistidos con un archivo privado sintético. Se conserva el contenido de dos respuestas y se usa la fórmula de abstención del observador para la tercera. Los nueve controles de esta prueba cambian, por turno, el recibo público con la huella original, ese mismo recibo con la huella de conjunto recalculada y el registro privado resellado. Tras restaurar el registro se recupera el mismo resumen sin llamadas nuevas. No se conecta a un socket ni cambia el UID. Las proyecciones de permisos están caducadas y no son utilizables.

En el [archivo de respuestas](../src/tfg_phase0/factorial_observer.py) se cotejan expediente, intento, selección de literales, soporte, preguntas sin confirmar y respuesta reconstruida. Un historial debe proceder de los turnos ya admitidos. No se permite continuar con una pregunta omitida o un acierto escrito a posteriori. Una abstención por falta de soporte se conserva como tal. Los fallos del servicio se registran aparte. El [recibo](../src/tfg_phase0/factorial_observer_receipts.py) impide confundir publicador, observador y ejecutor. Sin llamada al modelo solo se admite la abstención canónica.

### Compromiso para la revisión privada

En la [versión de desarrollo](EXPERIMENTS.md#cierre-del-emisor-y-recuperación-del-bloque) el [emisor](../scripts/pgx_publish_reserved_operation.py) obtiene el compromiso de los registros propios después de `SETTLED`. [El cálculo](../src/tfg_phase0/pgx_observer_dispatch.py) lee la trayectoria, las reservas y concesiones, los sobres publicados, los tres recibos del ejecutor y las liberaciones. Coteja cada elemento con su terminal. El archivo `state/observer.commitment.json` pertenece al emisor. Vincula `expected_sha256` al permiso y conserva su propio sello. Entregar la huella conjunta por el canal independiente de custodia. El custodio debe usar las tres entregas obtenidas por separado. Mantener el archivo privado y comprobar el momento efectivo del permiso con el registro del servicio. Este cálculo carece de autoridad para acreditar B-11.

### Contabilidad de Q1 después del veto de Q2

La sesión de las 00:41 del 17 de diciembre recuperó Q1. Una nueva V05 completa con la misma solicitud dejaría cinco entregas y tres generaciones acumuladas. Conservar los dos expedientes previos. En la revisión de [uso incluido](../src/tfg_phase0/observer_custody_review.py), pasar la primera generación como `previous_first` y la posterior entrega de caché como `previous_cached_first`. En ambos casos se necesitan el sobre, la concesión y el recibo de aquella sesión. Cada entrega tiene permiso y liberación propios. Las dos recuperaciones deben coincidir con la solicitud original y carecer de anotación de consumo. Las tres respuestas de la última sesión se contrastan con el compromiso independiente del emisor. Registrar los tres consumos físicos una sola vez. [Control con datos artificiales](EXPERIMENTS.md#traslado-de-trece-pruebas-y-cotejo-de-la-entrega-intermedia).

### Contraste de las once entregas protegidas del 17 de diciembre

[V05 y los dos expedientes de Q1](EXPERIMENTS.md#contraste-privado-de-las-tres-respuestas-de-terra-low) reúnen cinco entregas. [V06](EXPERIMENTS.md#v06-con-osm-y-tres-entregas-recuperadas) y [V08](EXPERIMENTS.md#v08-con-retorno-al-orden-de-osm) añaden tres cada una. En los cinco expedientes hay once concesiones y once operaciones distintas para tres solicitudes, una por ronda. GPT-6.1 Terra Low generó tres abstenciones, una por pregunta. Ocho entregas recuperan la abstención correspondiente. Cada coincidencia se comprobó contra la solicitud de la misma ronda y el compromiso del emisor de la trayectoria completada.

El titular ejecutó el contraste de lectura sobre los libros y las concesiones. Para cada turno se comprobaron permiso, sesión, expediente de desarrollo, sobre, operación hija, emisión, reserva y terminal. Las once marcas de modificación de las concesiones preceden o coinciden con las de los terminales. Las once de cierre preceden al vencimiento, con un mínimo de **628,943 s** de margen. Son tiempos del sistema de archivos. Acreditar el instante efectivo de uso requiere el registro del servicio y la revisión independiente de custodia.

El [control común](../backend/atlas_api/dialogue_sessions.py) y el [emisor](../scripts/pgx_session_supply.py) cerraron V08 sin afirmación visual admitida. Se cotejaron el motivo, el terminal del traspaso y el Top-10 procedente del orden OSM. Siguen pendientes el dictamen de identidad, aislamiento y custodia, y la aceptación del alcance de las tres respuestas de origen recuperadas en V08. Si el responsable exige tres generaciones propias de V08 o inferencia visual efectiva en esa misma trayectoria, se necesitará otro expediente de desarrollo autorizado que satisfaga esas condiciones. Conservar el límite actual de tres generaciones consumidas.

### Expediente único para el dictamen independiente

**17 de diciembre, 12:26:48 CET. Dictamen pendiente.** El expediente de custodia (evidencia local) reúne los dos contrastes, la relación de pruebas y una hoja de decisión. La comprobación de integridad identifica la copia. La persona revisora debe contrastar los originales en el entorno reservado antes de firmar por canal independiente.

| Objeto | Comprobación técnica | Límite que debe resolver la revisión |
|---|---|---|
| Origen y uso | Tres solicitudes distintas de Terra Low, tres abstenciones físicas y tres apuntes de cuota. Para cada intento se encuadró la marca de inicio del servicio entre las marcas de concesión y liberación, antes del vencimiento. | Contrastar reloj, procedencia de las marcas y vigencia efectiva en los registros originales. |
| Recuperación | Once concesiones únicas, once liberaciones y ocho entregas desde caché. Q1 comprende el origen y dos recuperaciones en la serie de V05. Q2 y Q3 se generaron en V05. V06 y V08 recuperaron las tres cada una. | Los tiempos de ficheros acotan las recuperaciones. No se dispone de ocho marcas independientes de generación. Resolver si las entregas equivalentes bajo permisos nuevos son admisibles para B-11. |
| Identidad y aislamiento | Coincidencia actual del par Unix, PID principal y usuario de lanzador, supervisor y observador. Se contrastó el espacio de red del observador. | Reconstruir qué identidad tuvo acceso en cada intercambio, las restricciones de montaje y la ausencia de GT, respuestas futuras y canales laterales. El estado actual por sí solo no acredita el histórico. |
| Integridad y recorrido | Se reconstruyeron tres compromisos de emisor sobre los tríos ordenados de sobre, concesión y recibo. Se contrastaron siete Top-10 y 73 salidas con sus terminales. V08 devolvió el orden OSM al faltar una afirmación visual admitida. | Juzgar el alcance de V08 según el criterio previo. V03 y V04 sí ejecutaron VLM. No atribuirle esas llamadas a V08. |

**Contraste adicional del 18 de diciembre.** Se cotejaron las [reservas anterior y posterior a las once entregas](EXPERIMENTS.md#cotas-de-tiempo-de-las-once-entregas-de-b-11) y sus 22 terminales y liberaciones. En las ocho recuperaciones, la reserva siguiente de Qwen precede al vencimiento del permiso de sesión en al menos 614,792 s. Esta cota documental no fija la hora de la concesión del observador. Se conserva el mismo expediente para el dictamen independiente.

**Alcance de la comprobación de vigencia.** Se cotejaron los bytes de los cuatro módulos de sesión, observación, recibos y servicio entre la revisión del observador, el perfil de ejecución y el candidato. El revisor de custodia del perfil coincide con el candidato y añade al anterior el análisis de consumo. Las cuatro funciones previas mantienen su árbol sintáctico.

El [control de sesión](../src/tfg_phase0/pgx_observer_session.py) valida concesión, revocación y plazo al entrar, también al recuperar. El [archivo](../src/tfg_phase0/factorial_observer.py) comprueba de nuevo la concesión después de consultar la cuota cuando va a generar. La rama de caché devuelve el resultado validado antes de esa segunda comprobación. El [servicio](../scripts/run_pgx_session_observer.py) verifica el intercambio y registra la liberación. La marca de inicio precede a la invocación del generador. No equivale a una marca de recepción del proveedor. La [regresión de tres turnos](../fases/04_integracion_ia/Observador/tests/test_observer_custody_review.py) comprueba con datos sintéticos que cambiar de sesión exige concesiones propias incluso con respuestas en caché.

**Alcance del nuevo contraste.** En las [once entregas de cinco revisiones](EXPERIMENTS.md#contraste-de-las-once-entregas-con-los-procesos-nativos) coincidieron por ronda el panel, la pregunta y las entradas y salidas de Qwen cotejadas. Se vincularon 44 eventos de unidades de usuario a 22 invocaciones. Solo se dispone de esas marcas para los trabajadores adyacentes. El responsable independiente debe identificar qué marcas de uso del observador puede autenticar y qué queda indeterminado. Mantener el dictamen en este expediente.

**Utilidad visual.** En las tres preguntas exteriores el observador se abstuvo. Las ocho recuperaciones no amplían la muestra de respuestas propias. La [selección correcta de una afirmación observable](EXPERIMENTS.md#activación-de-terra-en-pgx) corresponde a un control sintético separado. No permite estimar utilidad en una calle. No hay saldo de generaciones en este expediente para otro control. Si se necesitara comprobar esa capacidad en exteriores, reservar una escena de desarrollo autorizada con un atributo visible y otro indeterminado, y fijar las respuestas verificables por separado antes de la consulta.

**Hoja de decisión en blanco.** Identidad y función de quien revisa ____ · fecha y zona horaria ____ · independencia y conflictos declarados ____ · índice y originales examinados ____ · autoridad, tiempo y vigencia ____ · identidad, aislamiento y custodia ____ · equivalencia de las ocho recuperaciones ____ · alcance de V08 ____ · discrepancias y evidencia faltante ____ · decisión motivada (admitir, rechazar o aplazar) ____ · firma o referencia verificable ____.

Ante duda documentar la comprobación que falta. No sustituir la decisión por una nueva generación automática. Mantener fuera del dictamen público las imágenes, los identificadores de sesión, las solicitudes, los valores reservados y las respuestas.

### Orden del control protegido pendiente

1. **Antes de entrar en cola.** El custodio debe admitir un expediente de desarrollo y anclar su manifiesto por canal independiente. Verificar identidad efectiva de cliente, observador, emisor y publicador, permisos sobre el socket, separación de montajes, cuota, presupuesto y vigencia. El pipeline solo recibe la proyección autorizada. Mantener el GT y los vínculos privados fuera del API, workers, revisor e inferencia. Documentar denegaciones desde cada contexto. El permiso de V04 E0 no cubre B-11.
2. **Despacho.** Usar exclusivamente un ejecutor operativo admitido y la autorización del recorrido de desarrollo con diálogo y refinamiento. Cada E0–E3 debe enlazar texto original, entrada admitida, control CLIP, terminal Qwen, ranking, reserva y liberación CT2L o proyección exacta expresamente válida en el perfil. En cada Q1–Q3 ligar pregunta publicada, panel, revisor, terminal y liberación comprobados. Detenerse ante cualquier divergencia.
3. **Intercambio.** Enviar por el canal privado el sobre con sesión, huella de autoridad, terminal de pregunta y solicitud mínima. El servicio verifica UID par, propietario de la concesión, operación, observador y vigencia en el momento del uso. El observador solo devuelve el literal fundamentado o la abstención y el recibo público. Persistirlo antes de avanzar. Una reapertura debe comprobar el prefijo completo, sin duplicar la concesión ni la llamada. Conservar evidencia de presupuesto y hora efectiva en custodia.
4. **Cierre.** Cotejar el traspaso de E3, procedencia y orden de OSM, gate y fallback exacto de VLM, Top-10 y liberación de todas las reservas, incluidas las fallidas. Conservar reclamaciones, terminales y liberaciones individuales. Si hay prefijos compartidos, probar la igualdad de las entradas y la identidad de cada rama. Confirmar que el GT siguió separado.
5. **Conciliación privada.** Solo el custodio aplica [review_in_custody](../src/tfg_phase0/observer_custody_review.py) al archivo validado y al manifiesto de sesión con tres elementos ordenados `envelope`, `grant` y `receipt` por intercambio. La huella independiente se calcula con el serializador canónico `digest` sobre el objeto con `observer_sha256`, `variant` de origen y `exchanges`. Debe proceder del cierre externo del conjunto, nunca de la entrega que se pretende probar. Se comprueba identidad y secuencia, tres operaciones y terminales distintos y concordancia con cada registro privado. No se exportan los elementos ni sus huellas individuales. Exigir tres coincidencias y tres concesiones cotejadas. Esta revisión no autentica por sí sola el UID, la vigencia histórica ni las condiciones de aislamiento.
6. **Dictamen.** El responsable comprueba las constancias de ejecución real, aislamiento, tiempos de concesión, presupuesto y liberación antes de dar por superado B-11. Ante una discrepancia se conserva el expediente pendiente. Las comprobaciones de software siempre devuelven deshabilitada la acreditación automática.

Resultados de integración (evidencia local) · [Pruebas de custodia](../fases/04_integracion_ia/Observador/tests/test_observer_custody_review.py) · [Separación de identidades](PGX_CUSTODIA_OBSERVADOR.md).

### Contrato del canal local comprobado el 13 de diciembre

La [prueba del transporte](../fases/04_integracion_ia/Observador/tests/test_observer_transport_privacy.py) añade un proceso con respuestas sintéticas y un socket Unix temporal de modo 0660. Se comprueba la identidad efectiva del interlocutor por el sistema operativo, el rechazo de un UID inesperado en cada extremo, las dos formas del sobre y la abstención. La prueba positiva usa el mismo UID de desarrollo y carece de credenciales, expedientes y derechos operativos. La identidad separada y la política del montaje real se siguen verificando bajo custodia.

El [observador](../src/tfg_phase0/factorial_observer.py) rechaza claves JSON repetidas, magnitudes no finitas, campos fuera de contrato y respuestas sin el vínculo exigido. Los errores que cruzan el socket se reducen a un conjunto cerrado de códigos, incluso ante mensajes privados inesperados. La comprobación se hace en el emisor antes de escribir y en el cliente antes de devolver. El [cliente por sesión](../src/tfg_phase0/pgx_observer_session.py) conserva la vinculación a la operación y la pregunta. La lectura del permiso comprueba el tamaño observado y la interpretación única del JSON. El control anterior (evidencia local) fallaba en 25 de los 31 contrastes nuevos. Después del cambio (evidencia local) pasaron los 31 y otros 136 controles de observación y custodia. Ninguno aporta una concesión real de B-11.
