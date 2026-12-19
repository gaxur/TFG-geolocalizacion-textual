# Preparación de la activación operativa Atlas

**19 de diciembre.** La [lectura administrativa y el plan de continuidad](MANTENIMIENTO_PGX_1912.md) dejan la reserva intacta. Las órdenes siguientes solo se aplican al arranque original. No repetir el muestreo ni autenticar un cierre hasta acreditar el reposo. Tras un cambio autorizado de arranque se requiere el procedimiento específico bajo custodia.

## Punto de reanudación tras siete cierres protegidos

**18 de diciembre.** Conservar V01–V06 y V08, [las once entregas](FACTORIAL_SIMULATED_OBSERVER.md#expediente-único-para-el-dictamen-independiente), los retiros y los intentos detenidos. El perfil instalado de referencia es `3d018f8869445d74907b5736c1a200baa5bd64a1a3358edaa4f10b2b48f5c962`. La orden del 17 y los tres relevos utilizados el 18 están consumidos. No volver a presentarlos. El límite de tres generaciones está consumido. Quedan separados los [tres primeros intentos](EXPERIMENTS.md#cierre-de-tres-intentos-de-v07-del-18-de-diciembre) y la [cuarta apertura](EXPERIMENTS.md#cuarta-apertura-de-v07-y-bloqueo-de-la-liberación).

### Próxima orden de desarrollo en PGX

**Solo cierre del cuarto intento.** La comprobación de salida detectó un 96 % de utilización agregada. Coordinar la revisión con administración y mantener la terminal original abierta. No se permite tomar la reserva, detener otras cargas ni cambiar los controles de admisión. Desde la raíz, verificar las huellas (evidencia local) y el estado. Esta consulta local no requiere sudo.

```bash
sha256sum --strict -c .runtime/atlas-v07-resguardo-1812/SHA256SUMS && bash .runtime/atlas-v07-resguardo-1812/cerrar.sh --comprobar
```

Solo con lectura compatible, el titular puede autenticar la recuperación (evidencia local) una vez en otra terminal. El control previo vuelve a comprobar la identidad de la unidad y el reposo antes de pedir la contraseña. El cliente de UID 994 consulta el estado y solicita al supervisor la recuperación del mismo despacho.

```bash
sha256sum --strict -c .runtime/atlas-v07-resguardo-1812/SHA256SUMS && bash .runtime/atlas-v07-resguardo-1812/cerrar.sh
```

Exigir la decisión de fallo sin salida, la observación de recuperación, la identidad de la liberación y la relectura del terminal. La retirada del permiso solo procede tras ese cotejo. Los dos registros de revocación, la salida de los actores, los canales originales y la continuidad sin apertura pendiente deben concordar. Si llega una salida parcial, conservar los recibos y revisar el punto alcanzado antes de cualquier otra actuación.

### Intervención única para la franja estable

**En espera de administración de PGX.** El [muestreo de las 10:45](EXPERIMENTS.md#contraste-de-la-telemetría-y-de-la-orden-de-desarrollo) registró un retroceso de 96,387 s del último sello NVML y utilización agregada persistente del 96 %. Pedir a administración que contraste la cronología de GB10 con su telemetría y la ocupación prevista. Reservar 225 minutos estables para una estimación de 152 minutos de desarrollo, además del tiempo de cierre si sigue pendiente. Los vetos previos fueron dos lecturas de intercambio global y dos episodios de presión en el grupo de Qwen. No deducir reposo solo de la memoria disponible. Mantener las protecciones y todos los procesos ajenos.

El paquete local (evidencia local) está separado de las cuatro órdenes consumidas. Solo el titular puede activar la nueva orden en una terminal de PGX. El primer control es de lectura. Con reserva pendiente llama al diagnóstico del resguardo original y devuelve código 10. En ese caso prevalece el mensaje del diagnóstico. Si informa de reposo pendiente, detenerse aquí aunque el diagnóstico original devuelva cero. La orden conjunta solo continúa si el diagnóstico de esa reserva concluye expresamente que el cotejo es compatible.

```bash
d=.runtime/atlas-v07-franja-1812
sha256sum --strict -c "$d/SHA256SUMS" && bash "$d/ventana.sh" --comprobar
```

**Solo después de resolver el contraste con PGX**, con reposo compatible, franja confirmada y una vez vencida la vigencia anterior (desde el 18 a las 11:24:33 CET), ejecutar una vez desde la raíz. Si solo se dispone de reposo para el cierre, usar el procedimiento anterior y reservar esta orden para la franja completa.

```bash
d=.runtime/atlas-v07-franja-1812
sha256sum --strict -c "$d/SHA256SUMS" && bash "$d/ventana.sh" --bloque 225
```

Si continúa la reserva, la orden coteja las huellas y el reposo y llama una vez al `cerrar.sh` original. Si el cierre ya está acreditado, pasa a cotejar los justificantes. Exige la copia de continuidad, terminal y liberación, retirada del permiso, canales restituidos y comprobaciones privadas antes del bloque. No se solicita retirar StageLease a mano. La autenticación se realiza en la terminal, nunca por chat. El plazo del bloque se calcula después del posible cierre. El controlador rechaza una orden que rebase el 22 de diciembre a las 23:00 UTC.

El primer arranque exige cero filas y cuatro aperturas conciliadas. Tras un veto con reserva o apertura pendiente, conservar el diario, el monitor y los recibos y detenerse. Una pausa limpia admite `--reanudar 225` tras vencer la autorización anterior. Si el fallo ocurre después del octavo cierre, `--exportar` solo coteja y reconstruye la exportación desde los cierres, sin emisión de permisos ni inferencias. Verificar de nuevo el índice antes de cualquier modo. Las simulaciones de continuidad se distinguen de la prueba física pendiente.

### Condiciones de una serie posterior

Estas opciones corresponden a la nueva orden de desarrollo. El resguardo original sigue limitado al cierre.

La serie empieza por V07, con diálogo, sin OSM y con control VLM tras E3. Si procede el lote, exigir la propuesta ligada a la sesión, permiso propio, estabilidad y liberación. Si se conserva el orden previo, registrar la causa. Después se recorren V01, V02, V03, V04, V05, V06 y V08. Los siete cierres anteriores sirven de referencia. Se conservan sus originales.

| Opción | Alcance y condición de admisión |
|---|---|
| `--comprobar` | Sin sudo ni despacho. Verifica huellas, perfil, inventario, planes, referencias y ausencia de titular de StageLease. |
| `--bloque 225` | Para acreditar una sola orden se exigen ocho cierres del mismo identificador de ejecución. |
| `--reanudar 225` | Solo tras expirar el permiso previo y comprobar un prefijo limpio de una a siete filas, sin operación abierta. Continúa por la primera pendiente. Completar en varias órdenes no acredita el bloque autónomo. |

**Antes de abrir.** Verificar otra vez identidad del par del socket, cuota, perfil, registros, custodia, servicios ordinarios, StageLease y coexistencia. El consentimiento exige terminal del titular y autenticación en menos de cuatro minutos. Un permiso sucesor conserva el tope acumulado y prohíbe gasto extra. Solo se emite tras vencer el anterior y con libros conciliados. Si faltase tiempo en una vigencia de hasta dos horas, el controlador puede esperar sin recursos experimentales y rotar dentro de la ventana autorizada. Sin margen para cerrar la rama, se detiene antes de abrirla.

**Durante la serie.** Calcular los recorridos por separado. Exigir solicitudes idénticas a las de origen para recuperar los tres turnos de cada variante con diálogo, con sesión, operación y concesión nuevas. Ante divergencia, detener. La [comprobación local](EXPERIMENTS.md#ensayo-local-de-la-orden-de-ocho-variantes) usa dobles de prueba. Falta observar en PGX las doce recuperaciones y la rotación real del permiso bajo una orden.

**Si se interrumpe.** El registro privado `continuidad-1712.json` marca la apertura antes de emitir. Tras el cierre, guarda las huellas de estado, ámbito, permiso, cierre y registro. No relanzar si cambia el registro o queda una apertura pendiente. Conservar la última etapa, conciliar permisos, terminales, reservas y liberaciones y comprobar la restitución de los servicios. La conciliación de un fallo interno, un acceso caducado o una nueva ventana fuera del plazo pueden necesitar al administrador. Este procedimiento solo cubre el expediente de desarrollo. Las 400 filas requieren autorización y presupuesto específicos.

## Relevo tras la reclamación de V04

El [trabajador visual de V03](EXPERIMENTS.md#primer-lote-vlm-protegido-con-v03) cerró con cuatro vistas. En la primera V04 se produjo una [cancelación antes del arranque](EXPERIMENTS.md#reserva-visual-de-v04-fuera-de-plazo-antes-del-arranque) del lote. Conservar su acta, la marca de revocación y el enlace archivado del titular de StageLease. El permiso ya está consumido. No volver a presentar ese expediente.

El relevo conserva los cinco cierres previos y comienza con V08 por el alcance de B-11. Se exigen 38 minutos disponibles para abrir una rama con diálogo y lote visual y trece para un control con lote visual. Esta reserva de tiempo corresponde a la intervención del día 17. El permiso vence a las 12:39 CET y se impiden nuevas aperturas desde las 12:15.

## Alcance del bloque del 17 de diciembre

Las sesiones cerradas de V05, V01 y V02 se conservan. Se retiró la [reserva visual sin lanzamiento de V03](EXPERIMENTS.md#traspaso-de-v03-y-retirada-sin-lanzamiento-visual). Su marca de revocación impide presentar de nuevo la operación. Verificar los dos libros, el registro de operaciones, las liberaciones y las salidas antes de cambiar de sesión. El traspaso de E0 o E3 puede preceder a una autorización distinta para un único lote.

El bloque de desarrollo autorizado a las 10:41 CET empieza por V06. La autorización del observador sigue limitada a tres generaciones acumuladas, ya realizadas. Cada recuperación necesita una petición idéntica y una concesión nueva. La primera ventana termina a las 11:18:02 CET. La orden del titular permite emitir un sucesor solo después del vencimiento y de la conciliación sin reservas, hasta las 12:39 CET, sin abrir variantes desde las 12:15. Las órdenes administrativas contienen vinculaciones privadas y se excluyen del respaldo.

**Pausa de las 11:09 CET.** [V06 cerrada](EXPERIMENTS.md#v06-con-osm-y-tres-entregas-recuperadas) con tres recuperaciones, 21 liberaciones y cero generaciones del observador. Los canales se restituyeron antes de esperar al vencimiento. El relevo solo puede realizarse con presupuesto conciliado, registro inalterado, servicios en reposo y comprobación actual de la cuenta.

## Vigencia de las autorizaciones del día 17

La ventana de las 06:00 venció sin ejecución. El primer relevo autorizado a las 09:18 archivó las diez salidas de la noche y se detuvo antes de emitir la primera operación. Se revocó ese permiso. Se comprobó el asiento de retirada y se cerró el proceso que esperaba la emisión. El [expediente de las 09:23](EXPERIMENTS.md#relevo-con-inventario-de-qwen-verificado) conserva el presupuesto de tres generaciones físicas acumuladas y el vencimiento del día 17 a las 11:18:02 CET. Las órdenes anteriores quedan fuera de uso.

El [preflight del emisor](../scripts/pgx_development_session.py) reconstruye el inventario textual en su montaje antes de aprobar la sesión. El [despacho](../scripts/pgx_publish_reserved_operation.py) lo coteja de nuevo al recibir el plan real. Si la divergencia aparece en la primera entrega sin asientos, se comunica el veto a ambos lectores. Conservar el diagnóstico original y comprobar el libro antes de cualquier intervención.

## Relevo administrativo del 17 a las 06 horas

La sesión de las 00:41 ha terminado. Se conserva el [veto de telemetría del segundo intento de Q2](EXPERIMENTS.md#conciliación-de-las-dos-entregas-de-q1-y-del-veto-de-q2). Las órdenes anteriores se han consumido. No lanzar otro expediente sobre ellas. El paquete privado de relevo queda fuera de Git. La comprobación sin despacho pasó con el registro actual y el perfil activo `ebcaf90c…`. La activación de `da59139f…` requiere una actuación explícita desde una terminal local del titular. El límite de la intervención nocturna termina a las 06:00 CET.

| Momento | Comprobación o acción |
|---|---|
| Antes de cambiar el despliegue | Verificar de nuevo registro, recibos y reservas, exclusión de StageLease, servicios y perfil. Comprobar el libro privado de ambas entregas de Q1, permisos distintos, mismo resultado y ausencia de gasto en la recuperación. |
| Nueva autorización del titular | Entre las 06:00 y antes de las 07:15 CET del día 17. El cierre máximo es a las 08:00 CET. Acreditar cuota incluida, cuenta verificada y saldo positivo. Conservar el presupuesto vencido. El límite acumulado es tres generaciones, de las que ya se utilizó una. |
| Única sesión nueva de desarrollo | Archivar las diez salidas sin sobrescribirlas. Conceder otra identidad y otro permiso. Exigir la misma solicitud de Q1. La recuperación no autoriza a repetir la generación. El veto de recursos impide reabrir el trabajador anterior. |
| Cierre | Cotejar el Top-10 contra la reserva de E3, los tres recibos y todas las liberaciones. Si se completan las dos generaciones nuevas quedarán tres intentos y cinco entregas acumuladas. Conservar el compromiso del emisor para [revisión independiente de B-11](FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente). |

El permiso de V05 excluye el bloque de ocho variantes y la campaña. Si cambia un sello, existe otra reserva o falta margen, conservar el estado y detener la intervención. No repetir el paquete tras una activación parcial.

## Traspaso al primer refinador

El [primer ensayo de apertura](EXPERIMENTS.md#apertura-y-traspaso-de-las-ocho-variantes) contemplaba una solicitud de F5.3 para cada variante OSM. El [perfil literal revisado](EXPERIMENTS.md#geometría-literal-y-preparación-del-lote-visual) conserva el testimonio y ejecuta el cálculo regional por reglas. Solo una operación que requiera un modelo necesita su permiso nativo. El orquestador administrativo de la ventana V05 sigue limitado a esa variante.

| Variantes | Operación tras CT2L en el perfil literal | Entrega que debe validar custodia |
|---|---|---|
| V01 y V05 | Cierre directo | `top10.json`, E0 o E3 |
| V02 y V06 | Verificación regional en CPU | `top10.json` con los rangos CT2L, las puntuaciones OSM y la ordenación comprobada |
| V03 y V07 | Lote visual sobre la reserva original | `e0.json` o `e3.json` y propuesta VLM si hay lote |
| V04 y V08 | Verificación regional en CPU y preparación del lote visual | `e0.json` o `e3.json` con el resultado OSM ligado a la entrada de VLM |

El [ejecutor exterior](../scripts/pgx_development_session.py) coteja los dos XML, dos sumas de comprobación, dos semillas, la procedencia común, las reglas de polígonos, la auditoría y dos exportaciones de parques. Estas once entradas complementan los montajes cartográficos existentes de CT2L. Antes de promover el perfil hay que proyectarlas en solo lectura para los roles que calculan o comprueban la variante. Se conservan las rutas de los datos. El perfil de V05 ya empaquetado no consume este suplemento.

El [emisor](../scripts/pgx_session_supply.py) comprueba el recibo de E0 o E3, el historial y la operación OSM. Reproduce el cálculo sin publicar archivos en el directorio del ejecutor. Exige coincidencia de las 50 puntuaciones, evidencia, orden y terminal liberado con cero llamadas de modelo. En V02 y V06 coteja la salida completa del Top-10. En V04 y V08 rechaza un lote construido sin ese resultado. Los perfiles históricos que realmente solicitan una extracción F5.3 conservan su propio permiso de una sola etapa.

En V03, V04, V07 y V08, `vlm_assets` pertenece a la configuración de los canales de desarrollo. Vincula el directorio del modelo y la huella de su índice, el entorno independiente, la huella de sus archivos y el número de vistas entre una y cuatro. La identidad de la sesión incorpora la configuración y las rutas de la proyección efectiva. El lote requiere `vlm-batch` y un directorio de paquetes verificado. Seleccionar solo material del conjunto cerrado y desactivar la adquisición por red. El perfil usa el cierre explícito de CUDA. El [puerto del ejecutor](../backend/atlas_api/dialogue_pgx.py) conserva la solicitud en privado. El observador no recibe estos documentos.

Cuando se requiere un lote, la entrega de E0 o E3 conserva su sello. El emisor reproduce la selección, genera las entradas y conserva una propuesta en `refinement.proposal.json`. El permiso de una etapa fija el plan, la sesión y la caducidad de la ventana original. La propuesta por sí sola carece de autoridad. El controlador de desarrollo solo contempla esta continuación en una rama visual expresamente seleccionada.

En las cuatro variantes visuales el [cierre local probado](EXPERIMENTS.md#cierre-sin-afirmaciones-visuales-y-esquema-de-extracción) solo admite `no_admitted_visual_claim` si se reconstruye el plan vacío. Comprueba el historial admitido, el terminal local, las 50 puntuaciones y el orden previo completo. Si las huellas coinciden, publica `top10.json` con cero llamadas visuales. Rechaza los fallos de adquisición, la sustitución del plan o la existencia de una autorización. El recuento de inferencias físicas permanece en cero.

Con una pista admisible y sin vistas, [V03 en local](EXPERIMENTS.md#selección-visual-sin-cobertura) conserva `no_quality_admitted_view`. Para cerrar por este motivo el emisor exige reproducir la selección del conjunto cerrado de la sesión, respetar las exclusiones y la geometría y comprobar que el plan carece de tareas. Solo el tiempo de selección puede variar. El expediente conserva la lectura original. Falta acreditar el acceso al inventario sellado en el despliegue.

El suplemento de once archivos de OSM requiere también el esquema de extracción geográfica, incluido en el perfil a partir de la revisión `f03b7d72…`. El código de preparación de sesiones contempla V06 y comprueba su combinación de refinadores. Los accesos administrativos vigentes siguen limitados a la revisión anterior de V05. Ninguna prueba de esta sección sustituye el montaje real ni concede cuota al observador.

## Preparación del lote visual y reapertura

En V03, V04, V07 y V08, `visual_profile` recibe el perfil textual del mismo catálogo, las fuentes verificadas y la identificación del modelo visual. Comparte las dependencias del intérprete. Sustituye la selección de pesos y metadatos de Qwen textual. Incluye la caché visual y todos los módulos hermanos que comprueba el plan nativo. Verifica los diez metadatos por su huella conjunta y la relación de cuatro partes por el índice del modelo. La comprobación de los tensores y el cierre de CUDA pertenecen al proceso de inferencia supervisado.

El borrador, el emisor y el ejecutor reciben los diez metadatos y cuatro archivos de entorno en modo de lectura. El intérprete y el listado de dependencias mantienen sus orígenes. El descriptor del entorno y el sello del decodificador se copian al directorio privado de la sesión, con comprobación previa. No se monta el directorio completo del modelo.

Al encontrar `pending-refinement.json`, el [ejecutor de desarrollo](../scripts/pgx_development_session.py) exige la misma sesión, el mismo plan de campaña de desarrollo y el último traspaso de E0 o E3. El [cotejo](../scripts/pgx_session_supply.py) vincula el identificador original del paso visual con el del lote, la entrada OSM cuando corresponda y los archivos de la solicitud. La ausencia de publicación conserva la pausa. El permiso de la operación textual no sirve para el lote. La reanudación llama a la sesión existente sin repetir el alta ni la comprobación de cuota del observador. Una interrupción sigue sujeta al límite de recuperación de la operación protegida.

El [operador](../scripts/pgx_materialize_operation_mount.py) comprueba las cinco entradas de cada vista y publica el paquete completo antes de depositar la orden. El [emisor](../scripts/pgx_publish_reserved_operation.py) comprueba el recibo y la liberación del supervisor. La sesión retoma la operación cuando existe su permiso. El emisor reproduce el cálculo del ranking con la proyección liberada, comprueba los puestos de CT2L y conserva `top10.json`. La propuesta original sigue disponible para cotejo.

El [primer ensayo](EXPERIMENTS.md#catálogo-visual-y-reapertura-de-una-solicitud) cubrió el catálogo local y las decisiones de reanudación. El [segundo](EXPERIMENTS.md#transferencia-y-recuperación-del-lote-visual) comprobó la copia interrumpida, el registro y la lectura de la salida con identidades simuladas. El [cierre local de V07 y V08](EXPERIMENTS.md#arranque-del-bloque-literal-y-entrega-tras-el-diálogo) usa el mismo traspaso que V03 y V04. Mantiene los contadores de recuperación, paneles, turnos y recibos del observador, y lee el código de parada del proceso reanudado. Cuando falta un lote necesario, el control impide dar la variante por cerrada. La orden de V05 sigue limitada a esa rama. El bloque aún requiere permisos efectivos y validación física.

## Comprobación de la trayectoria y vigencia

Para declarar V05 completa, el [controlador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) coteja la autorización de desarrollo, las reservas y terminales del emisor con los pasos efectivamente elegidos. Hay 33 posiciones potenciales. Con tres aciertos al primer intento se cierran 21. Una pregunta rechazada por DQ no pasa a revisión. Si la rechaza el revisor se conservan ambos recibos. Cada ronda debe alcanzar una revisión favorable antes de la observación. Comprobar las cuatro recuperaciones, tres paneles, tres respuestas nuevas con sus liberaciones, el traspaso final y la ausencia de reservas. Un veto de E0 deja su expediente intacto.

**Cierre del 17 a las 00:25 CET.** [Q1 consumida y veto previo a la revisión de Q2](EXPERIMENTS.md#primer-intercambio-completo-y-control-de-redundancia-de-q2). El [candidato de continuidad](EXPERIMENTS.md#continuidad-de-q1-y-admisión-de-q2-sin-despacho) exige conservar las diez salidas y el libro completo, cotejar la generación bajo el usuario del observador y comprobar la cuenta antes de cambiar el perfil. Tras una nueva admisión de Q1, solo una entrada idéntica puede recuperar la respuesta, con operación y permiso distintos. El cierre exige entonces una entrega recuperada, dos respuestas nuevas y tres generaciones en total. El vencimiento permanece fijado a la 01:28:49 CET. Una vez vencido, la orden deja de ser válida.

**Relevo del 17 a las 00:11 CET.** Se utilizó el paquete de [conciliación del veto de memoria](EXPERIMENTS.md#lectura-global-de-una-página-durante-dq1). No repetir la orden. No se volvió a emitir la operación vetada ni se cambió la tolerancia de intercambio del host. La V05 sucesora comenzó con cero consumos.

**Relevo del 17 a las 00:02 CET.** Los dos paquetes de cierre de Q1 ya se usaron. El [expediente con veto](EXPERIMENTS.md#cierre-de-la-espera-tras-el-veto-de-q1) conserva cuatro cierres y los tres originales. El ejecutor salió de la espera y se restituyeron los canales antes de la nueva autorización. No repetir las órdenes. Cualquier recuento debe separar la generación nativa, el filtro local, la revisión independiente y la respuesta con recibo.

**Relevo del 16 a las 23:43 CET.** La [reserva del emisor para DQ1](EXPERIMENTS.md#retirada-de-dq1-sin-inicio-nativo) se conserva con acta de retirada y marcas de revocación en las dos ubicaciones. El mensaje de reserva pendiente del monitor anterior corresponde a la conservación del asiento. La sesión sucesora solo se inicia cuando han salido todos los roles. El paquete de las 23:43 ya se utilizó. No repetir ninguna de las tres órdenes.

**Relevo del 16 a las 23:28 CET.** Los paquetes de las dos intervenciones ya se utilizaron. No repetirlos. La [conciliación del buzón](EXPERIMENTS.md#conciliación-del-buzón-de-qwen-e0) corrigió el rechazo de la proyección admitida de Qwen sin modificar reservas ni borrar evidencias. La lectura sin privilegios coteja el alcance previo, el permiso, el registro, los recibos, los actores y la salida prevista. La parte administrativa vuelve a comprobarlos y contrasta además el libro, las preguntas y los dos registros de cuota. Solo tras verificar la cuenta y las liberaciones traslada el original a `salida-e0/` dentro del expediente anterior. El cambio de perfil sigue exigiendo buzón vacío.

La autorización anterior venció a las 20:14:22 CET sin intentos y se archivó. La nueva vence a la 01:28:49 CET del 17. El límite es de tres generaciones sin gasto adicional. Un fallo obliga a comprobar el estado de cada reserva antes de decidir el paso siguiente. No ampliar ni volver a emitir una concesión consumida.

## Cierre de la recuperación de E0

La [segunda sesión](EXPERIMENTS.md#recuperación-de-e0-tras-el-cierre-de-qwen) acredita la admisión de Qwen y el veto posterior de CT2L. El [adaptador de recuperación](../scripts/pgx_native_ct2l.py) consultaba el uso de intercambio después de la lectura de cierre de DQ56. La desaparición del archivo de cgroup interrumpió la serie. El candidato `5cad3df0…` lee antes el contador y contrasta dispositivo e inodo con la muestra local. Si el grupo ya se ha retirado exige la confirmación de salida limpia y la ausencia del grupo. Una lectura positiva, la pérdida de telemetría en vivo, un aviso sin resolver o un cambio de identidad mantienen el veto. Se conservan los umbrales, el aislamiento, la política de coexistencia y la comprobación de liberación.

La intervención administrativa verifica los registros de los dos despachos, los permisos, el archivo de cuota y las liberaciones antes de cambiar la versión. El relevo solo contempla un veto terminal de E0 sin consumos y sin reservas. El presupuesto original vigente de tres respuestas sigue ligado al mismo vencimiento. Si caduca hace falta acreditar una ventana distinta. No se prolonga la autorización del observador al ampliar la intervención humana.

## Primera generación protegida de Qwen

El [orquestador de desarrollo](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) usa la proyección de bibliotecas ya validada. Antes del despacho verifica los procesos del lanzador y el supervisor, sus archivos de configuración efectivos, los montajes de solo lectura y ambas fuentes de PSI. Una autorización nueva requiere intervención administrativa expresa, control de cuota con UID 995, archivo sin intentos y conservación de los recibos anteriores. El instalador ordinario sigue rechazando presupuestos caducados. El observador comprueba el perfil y las ventanas disponibles antes de cada generación.

El [intento de las 18:14 CET](EXPERIMENTS.md#qwen-e0-con-generación-y-veto-de-cierre) produjo un resultado vetado. Su conciliación requiere que el terminal del emisor concuerde con el del supervisor y que la liberación corresponda a la misma operación. Está prohibido tratarlo como un E0 sin ejecución. El perfil sucesor `241b36f0…` separa el último cálculo de la liberación y comunica el veto al productor. La entrega conserva la configuración de cuenta y verifica el mismo presupuesto de tres respuestas que vence a las 20:14:22 CET. Su paquete de intervención está vinculado a ese cierre y no admite otro presupuesto.

## Retirada y aislamiento del 16 de diciembre

La reserva anterior quedó retirada a las 17:53:47 CET. Se comprobó el acta de cierre, la coincidencia del permiso y la marca del registro de operaciones. La sonda de sistema solo se ejecuta tras verificar las dos marcas con administración. El directorio de concesiones permanece restringido al operador ordinario. Las dos actas de la sonda son de UID 0. No volver a emitir la reserva ni repetir el cierre.

El perfil inicial reprodujo `PGX_LAUNCH_ISOLATION_UNVERIFIED`. La vista corregida verificó el aislamiento y la disponibilidad de PSI. La restauración del canal ordinario mantiene los ajustes de sesión retirados. La siguiente ventana deberá aplicar la vista corregida y verificarla en ejecución real. El [registro](EXPERIMENTS.md#sonda-del-lanzador-en-la-unidad-de-sistema) separa estos controles de una inferencia. Las instrucciones de la sección siguiente documentan la operación anterior.

## Sesión protegida de Centro

**16 de diciembre, desarrollo.** La base `117071e2…` conserva su intérprete. El supervisor recibió primero `c4eabe88…` y a las 13:17 CET la revisión de 307 archivos (evidencia local) con SHA-256 `89d81a5ff7fd7af8b8a2ff8b9bab71ddf9935d447a79545c62d2ea09af8679d7`. El observador conserva la entrada de `de661c83…`. Los ajustes de systemd están en `/run`. Comprobar la configuración efectiva tras cualquier reinicio. El [registro de ejecución](EXPERIMENTS.md#reservas-nativas-de-centro-en-desarrollo) distingue los intentos y la evidencia de cada nivel.

1. El [orquestador](../fases/04_integracion_ia/Infraestructura/sesion_exterior_pgx.py) comprueba la entrega base, el perfil activo y los orígenes del catálogo. Prepara por separado proyección, canales, manifiesto y permiso. Activa los montajes de la sesión en supervisor y lanzador con StageLease libre. Se conserva el contexto de GPU preexistente bajo la política de coexistencia. Las identidades de la sesión se fijan antes de emitir. Las credenciales y la fotografía privada siguen en el ámbito de UID 995.
2. El [ejecutor de desarrollo](../scripts/pgx_development_session.py) de UID 994 conserva estado y solicitudes. El [productor](../scripts/pgx_review_producer.py) de UID 1000 prepara el material nativo y el [emisor](../scripts/pgx_publish_reserved_operation.py) comprueba el alcance delegado, la solicitud y el plan antes de reservar. La firma de una configuración por sí sola no concede un despacho. Los destinos de ejecución deben seguir ausentes hasta la admisión.
3. El [suministro](../scripts/pgx_session_supply.py) vincula las derivaciones al cierre y a la ronda. Las vistas requieren coincidencia con el acta de la escala correspondiente. El revisor usa la ventana acotada y coteja el literal y el origen. Una pregunta admitida habilita el sobre de observación. En V05 son necesarias las cuatro parejas texto–recuperación y los tres turnos. El cierre coteja candidatos, orden, valores, reserva de 50 y salida de diez.
4. En V01–V04 el control de texto exige dos operaciones nativas en E0 sin conceder una pregunta. El traspaso de V01 puede ser final. Para V02–V04 la pausa anterior a los permisos propios de OSM, VLM o ambos conserva el prefijo. V06–V08 requieren también su refinamiento. Mantener el bloqueo de la campaña y la identidad de cada rama.

**Conciliación obligatoria.** Si una etapa queda reservada sin terminal, preservar expediente, paquete, libro y registro. Antes de retirar una reserva de E0, comprobar los sellos, la ausencia de intención nativa, reclamación, ejecución, terminal, salida y StageLease. El emisor registra la revocación en operaciones y concesiones y se comprueba la salida de los roles antes de restituir los canales. Un permiso retirado o vencido no admite una nueva ejecución. Si existe actividad nativa, conciliar el resultado y las liberaciones en lugar de aplicar la retirada de E0 sin ejecución.

**Sonda de aislamiento.** La prueba local (evidencia local) reproduce por separado los submontajes de bibliotecas y presión. El ajuste previsto en la unidad del lanzador restringe la vista de bibliotecas a una proyección de solo lectura y evita el submontaje individual de presión. Mantiene el cgroup de solo lectura, contabilidad de memoria, lecturas PSI de grupo y host, política de dispositivos y aislamiento de red. Exigir la comprobación en la unidad de sistema antes de admitir otra reserva. La prueba utiliza dos entradas inertes en lugar de solicitud y autorización y no llama al canal de despacho.

**Cierre de la ventana del 16 de diciembre.** A las 13:52:02 CET terminaron los tres procesos. El estado tras el vencimiento (evidencia local) conserva tres libros, dos revocaciones, tres reservas sin terminal y cero reclamaciones en StageLease. El tercer permiso ha vencido y el lanzador y el supervisor conservan sus ajustes de sesión. El vencimiento impide nuevas admisiones y no sustituye al acta de retirada.

Desde la raíz de la copia de PGX, el único paso que requiere una terminal de administración autenticada para ese expediente es el siguiente. Verificar los dos archivos contra el índice local de cierre (evidencia local).

```bash
sha256sum --strict -c .runtime/atlas-1328-1612/CIERRE.sha256 &&
bash .runtime/atlas-1328-1612/cerrar.sh --conciliar
```

La opción `--prever` ya se comprobó sin privilegios. El paquete fijado conserva las versiones del orquestador, del actualizador y de la entrega. `--conciliar` verifica la ausencia de ejecución y la concordancia de los dos registros de autoridad. Retira los dos ajustes de sesión, comprueba los cinco servicios e intenta reproducir el rechazo y la corrección en una unidad temporal. Conservar el acta y ambas salidas de la sonda. No inicia una sesión, carga de pesos ni generación. Si cambia un sello, existe actividad o no coincide el fallo, detener el relevo y revisar la evidencia. La orden de apertura anterior ya no es válida.

En las fuentes de trabajo se añadió después la comprobación de los canales ya restituidos y el rechazo de entradas de despacho residuales en la sonda. La regresión local del relevo (evidencia local) inyectó un fallo de reinicio y comprobó una reapertura sin intervención sobre el gestor real. Estos cambios de orquestación posteriores no se aplicaron a los servicios.

**Vigencia de las instrucciones.** El límite de la intervención nocturna es el 17 de diciembre a las 06:00 CET. El presupuesto de V05 vence antes. La orden para promover la corrección de Q2 se utilizó a las 00:41 CET y no se debe repetir. La [prueba de retirada parcial](../fases/04_integracion_ia/Infraestructura/tests/test_retirada_e0.py) usa dos registros temporales.

**Alcance de las instrucciones antiguas.** Las órdenes de instalación o retirada que siguen pertenecen a los cortes que indican. No se pueden encadenar sobre una sesión abierta ni restituir directamente el perfil de las 10:54 con el supervisor posterior. Comprobar primero las reservas y concesiones y usar el paquete que corresponda a la cadena efectiva. No recuperar los permisos de esta ventana para otra.

## Activación del observador en PGX

**Actualización del 16 de diciembre a las 10:54 CET.** [Controlador exterior v11 en PGX](#fuentes-posteriores-a-la-instalación). Están instaladas las nueve fuentes de la revisión posterior a las 09:58. Se conservaron la cuenta, la concesión temporal de uso incluido, los límites y la entrega base. El emisor todavía carece de una sesión v3 de Centro vinculada a los roles del sistema.

**Promoción de desarrollo verificada el 16 de diciembre a las 09:58 CET.** El titular ejecutó la revisión con `/run` privado. Se verificaron los procesos, sus UID y el arranque en modo autorizado (evidencia local). La descripción histórica de la unidad todavía menciona custodia. La invocación efectiva usa `--codex`, el manifiesto sellado y el perfil de una fotografía saneada. La prueba de los dos canales se ejecutó como UID 994. No se han publicado operaciones ni preguntas de B-11.

| Componente | Evidencia |
|---|---|
| Entrega | Dos construcciones idénticas (evidencia local) con 2.079 archivos. SHA-256 `117071e24bc95fa763a6ed90b4b923681e0e4e6b254f19e1c77060fa26ebc08b`. Nueve puntos de entrada (evidencia local) verificados antes de instalar. El campo `installed` en la prueba de construcción pertenece al momento anterior a la promoción. |
| Identidades | Comprobación de sistema (evidencia local). Lanzador UID 0 con descenso al operador, supervisor UID 1000, ejecutor UID 994 y observador UID 995. Inventario y egreso conservaron sus instancias. |
| Observación | [Terra Low y uso incluido](EXPERIMENTS.md#activación-de-terra-en-pgx). Tres llamadas como máximo, sujetas a concesión y comprobación en vivo. El presupuesto creado en el primer intento de promoción conserva el vencimiento del 16 de diciembre a las 15:52:11 CET. Un proceso activo después del vencimiento no autoriza a generar. |
| Madrid | Cotejo de la versión instalada (evidencia local) con las fuentes de datos de desarrollo. Montaje de prueba (evidencia local) sin acceso al árbol original. Faltan los montajes y el despacho por operación. |

### Incidencias y reversión de la promoción

A las 09:52 falló el cambio de identidad del lanzador. A las 09:55 el observador detectó un socket administrativo visible. En ambos casos se repuso la configuración previa antes de corregir. El [instalador](../fases/04_integracion_ia/Infraestructura/instalar_supervisor_operativo.py) comprueba el descenso al operador sin capacidades y oculta los sockets de gestión con un montaje privado de `/run`. Conserva el espacio de red y la resolución de Atlas. Véanse [privilegios de ejecución de systemd](https://man7.org/linux/man-pages/man5/systemd.exec.5.html) y [setpriv](https://man7.org/linux/man-pages/man1/setpriv.1.html).

La versión de desarrollo coexiste con la anterior. Los tres ajustes de servicio en `/run/systemd/system` son transitorios. Si sigue activo el ajuste exterior, retirarlo primero con el procedimiento del apartado siguiente y comprobar que se recupera el servicio de las 09:58. Para retirar después la base de desarrollo, únicamente con StageLease libre, sin reservas ni operaciones y tras comprobar la versión, el administrador puede ejecutar desde la raíz `bash .runtime/atlas-0932-1612/verificar-y-promover.sh --restaurar`. Se cotejan paquete, instalador y archivos de configuración. No repetir la promoción para renovar presupuesto. Una restauración ante fallo de arranque no acredita la recuperación de una sesión científica interrumpida.

### Fuentes posteriores a la instalación

La comparación inicial (evidencia local) identificó nueve cambios tras la promoción. El [compositor](../fases/04_integracion_ia/Infraestructura/perfil_exterior_pgx.py) identifica esas rutas en `CURRENT`. El paquete activado incorpora el ejecutor, el adaptador, los dos publicadores, la entrada del observador y los contratos de ejecución, observación, revisión y refinamiento. El conjunto de 51 cambios con sus dependencias (evidencia local) produce 296 módulos y dos configuraciones. SHA-256 del perfil activo `de661c833ee885ed98efedd0ce1b6fdff52ce26e080d8ff575e3ab70ce1cd986`.

El [actualizador](../fases/04_integracion_ia/Infraestructura/actualizar_exterior_pgx.py) conserva el intérprete y el árbol base. Los ajustes transitorios de systemd montan los directorios de código y configuración en solo lectura para el supervisor. El observador solo recibe su nuevo punto de entrada. El lanzador conserva el arranque de las 09:58. La prueba previa con UID 994 comprobó el perfil y las nueve fuentes. El control posterior (evidencia local) cotejó módulos, unidades y huella de entrada del observador en modo autorizado. Un ejecutor nuevo necesita la misma vista de código y la variable `ATLAS_DEVELOPMENT_DIALOGUE_SHA256` fijada a la entrega autorizada.

**Comprobación y retirada.** Desde la raíz de PGX, `bash .runtime/atlas-1044-1612/actualizar.sh --prever` coteja el paquete conservado sin reiniciar servicios. Para una retirada autorizada, con StageLease libre y sin operaciones o concesiones pendientes, el administrador puede ejecutar `bash .runtime/atlas-1044-1612/actualizar.sh --retirar`. El archivo de aplicación y reversión usa la revisión sellada al instalar. Mantenerlo junto a `actualizacion.gz`, con SHA-256 `7bc98879a389545b4d59048db2301d49adbe7487aa826e770b618cadfcf36c3f`. Se ensayaron en una copia temporal (evidencia local) la retirada, la recuperación tras dos fallos y el bloqueo con trabajo pendiente. La retirada de las unidades activas sigue sin ejecutarse.

### Dependencias para la primera pregunta real

La apertura de desarrollo (evidencia local) usó la proyección textual permitida, el perfil de 1.671 candidatos, tres puertos protegidos y un cliente sin capacidad de despacho. UID 1000 recuperó el estado y reprodujo el plan Qwen E0 en un temporal. El control de entrada devolvió `awaiting_authorization`. Los ficheros temporales de la prueba no son un expediente reanudable de UID 994.

1. **Distinguir la copia de trabajo.** La revisión posterior (evidencia local) está construida y ensayada sin instalar. Añade el depósito privado de solicitudes, la [admisión de imágenes](../fases/04_integracion_ia/Infraestructura/suministro_exterior_pgx.py), la propuesta de UUID y el suministro nativo. Las actas sirven solo para la imagen exacta. La ausencia de una coincidencia deja la vista fuera del panel. Falta acreditar el panel que resulte del ranking real y el pase de sus imágenes a DQ y al revisor.
2. **Sellar una sesión.** El modo `propose-sessions` de [ejecución factorial](../scripts/run_factorial_runtime.py) propone ocho UUID de desarrollo con V05 primero. El cálculo excluye el campo de autoridad para evitar la dependencia circular. El manifiesto de ejecución y los permisos sí vinculan la configuración completa. Custodia debe verificar la proyección, el perfil exterior, la exclusión, el conjunto cerrado, las vistas de recursos y las huellas de los activos. Debe ligar un permiso nuevo al supervisor, lanzador, emisor y ejecutor y habilitar la ventana de GPU correspondiente. El registro de operaciones sigue vacío. Mantener cerradas las reservas anteriores.
3. **Depositar y comprobar.** En el [emisor de sesión](../scripts/pgx_publish_reserved_operation.py), `native_mounts` fija el catálogo por ruta y huella. La modalidad `runner_evidence` enlaza los directorios privados de estado y solicitudes de UID 994, con activos Qwen y CT2L fijados en `native_assets`. Solo una delegación superior que incluya `native_scope` permite derivar el permiso para el plan cotejado. El [productor](../scripts/pgx_review_producer.py) recibe `--native-config` y materializa el paquete y el montaje como UID 1000. El emisor compara los bytes antes de reservar. La revisión de fuentes deriva Qwen y CT2L y admite órdenes nativas previamente cotejadas para DQ. Antes de entregar el permiso DQ comprueba la ronda, el historial literal, la consulta, el cierre de recuperación, la identidad del panel y las huellas ordenadas de sus vistas. Al recuperar busca el intento activo o el rechazo archivado. Rechaza una operación duplicada, otra ronda o una solicitud sustituida. El fallo de memoria de v11 conserva el veto. Faltan la producción continua de panel, DQ, revisión y entrega final, además de los permisos específicos de F5.3 y VLM en sus ramas.
4. **Conciliar.** Custodia relee el terminal del supervisor, la proyección liberada, la solicitud y el estado. El [dictamen](../scripts/pgx_publish_question_review.py) exige la pareja de cierres de generación y revisión. Para la pregunta admitida, cotejar el literal, el historial y el expediente. `observer.answer_receipts` y `observer.release_cache` enlazan respectivamente los recibos de UID 994 y las constancias de UID 995. Un registro incompleto o sustituido impide el cierre. Los archivos con rankings y paneles permanecen fuera del observador. Mantener separados DQ propio, selección y respaldo.
5. **Ventana.** Una reserva debe caber en el plazo restante. Al vencer el permiso, conciliar los recibos existentes, detener nuevas admisiones y conservar las intenciones sin resultado. El arranque del servicio y la reapertura del ejecutor no amplían el plazo ni el máximo de tres respuestas. El [registro](EXPERIMENTS.md#controlador-exterior-y-suministro-nativo-en-pgx) distingue la prueba técnica anterior y los resultados de B-11.

Los apartados siguientes documentan el corte previo de las 06:00 y los antecedentes. Las órdenes de preparación anteriores no corresponden a la versión activa.

## Candidato del 16 de diciembre

**Situación a las 06:00, anterior a la promoción.** El titular había confirmado la autenticación. La unidad permanecía en custodia. El [cambio de estado](#activación-del-observador-en-pgx) queda registrado por separado.

El paquete de desarrollo (evidencia local) contiene 2.078 archivos, incluidas 274 fuentes Python propias. Dos construcciones independientes produjeron los mismos bytes. Coinciden 166 fuentes con el supervisor instalado, difieren 59 y faltan 49 en el instalado. La comprobación de configuración (evidencia local) cubre los nueve puntos de entrada y 103 rutas declaradas del ejecutor. El resultado solo acredita la construcción y la configuración ensayada.

### Comprobación y orden de promoción en PGX

Ejecutar desde la raíz de la copia de PGX. La orden de lectura funciona sin privilegios.

```bash
python3 -IB fases/04_integracion_ia/Infraestructura/instalar_supervisor_operativo.py check \
  --archive .runtime/atlas-0600-1612/supervisor-operativo.tar.gz \
  --sha256 74a387d9bfdc1749c08d6fdefa85b43e4f2b34a39e58b3ff833c0bd661a1d00f
```

1. **Conservar y cotejar.** Registrar las unidades, las rutas de arranque y sus configuraciones antes de cambiar nada. Verificar StageLease libre, ausencia de operaciones en curso y la copia de recuperación. Mantener la entrega activa. La orden `install` del instalador inicial exige destinos nuevos y no actualiza la base existente.
2. **Preparar la entrega paralela como administrador.** Revisar la raíz de StageLease del manifiesto, las vistas privadas de cada rol y la política del lanzador. Mantener CT2L CPU y el perfil PID de DQ. El [preparador](../fases/04_integracion_ia/Infraestructura/preparar_supervisor_operativo.py) usa el trabajador CT2L verificado junto al revisor de v14. Solo en la copia empaquetada sustituye las tres consultas de StageLease a Git por la raíz provisionada del manifiesto. La prueba del entorno CT2L (evidencia local) comprobó también la rueda CLIP en solo lectura y las dos huellas de Python. No reemplazar el inventario histórico ni la pasarela de 8080.
3. **Autorizar una sesión nueva.** Recalificar el perfil exterior, las exclusiones y la vista de [Madrid](../fases/03_catalogo/README.md#galería-activa-de-centro-y-retiro). Sellar un único registro de campo autorizado de desarrollo con identificadores de sesión inéditos. Usar directorios nuevos del publicador con modo 2750, propietario root y grupo de lectura del rol destinatario. Separar las concesiones para `atlas-observer` de los sobres para `atlas-runner`. El publicador del observador y `question_publisher_uid` del ejecutor deben ser 0. No reasignar los buzones de la intervención anterior.
4. **Vincular cuenta y ventana.** Bajo UID 995, calcular el manifiesto con `run_pgx_session_observer.py` en modo `--manifest-only` junto a `--codex`, la vista privada y `--publisher-uid 0`. Fijar `observer_manifest` y `observer_budget` en la trayectoria v3 y autorizar el documento exacto. Custodia entrega `observer.manifest.json` y `observer.budget.json` en `inputs` antes de E0. El [recibo](FACTORIAL_SIMULATED_OBSERVER.md#comprobación-de-cuota-y-recepción-de-expedientes) cubre toda la ventana, de tres a seis llamadas autorizadas y ningún gasto adicional. La generación más la sonda de 46 s debe caber en 120 s. El emisor publica el recibo antes de esperar el primer paquete. Arrancar el observador en el espacio de red provisionado, con `--codex` y `--manifest-sha256`, solo al verificar la coincidencia.
5. **Comprobar el productor antes de consumir.** Con `R` igual al directorio absoluto de la entrega revisada y `CFG` a la configuración del supervisor propiedad de root, ejecutar como UID 1000 `"$R/venv/bin/python" -IB "$R/scripts/pgx_review_producer.py" --config "$CFG" --check-config`. El ensayo local usó `/opt/atlas-tfg/etc/supervisor-operational.json`. No concede permisos ni ejecuta modelos.
6. **Suministrar y conciliar.** Las órdenes siguientes describen las entradas privadas tras la promoción. Aún faltan los documentos autorizados y una sesión acreditada con las identidades reales. El emisor usa el manifiesto, el permiso y la configuración de custodia sellados externamente. El productor necesita su directorio privado 0700 y una carpeta por intento con `input/panel.jpg` e `input/dialogue.json`. El runner UID 994 conserva el acceso exclusivo al socket de despacho. No dar acceso a Docker al runner ni al supervisor de estado.

```bash
# En el contexto de custodia de sistema ya autenticado
"$R/venv/bin/python" -IB "$R/scripts/pgx_publish_reserved_operation.py"   "$SESION_PRIVADA" --session-sha256 "$SELLO_EXTERNO"

# En el contexto separado del operador de revisión UID 1000
"$R/venv/bin/python" -IB "$R/scripts/pgx_review_producer.py" --config "$CFG" \
  --consume "$MANIFIESTO_V3" "$PERMISO" "$ENTRADAS" "$TRABAJO"
```

**Criterio para mantener la promoción.** Antes de autorizar un bloque, comprobar la secuencia completa de permisos, liberaciones, las tres respuestas verificadas en custodia, la reanudación sin dobles envíos y los fallos terminales. Aún falta la coordinación física de estas entradas. No usar la sonda anterior ni V04 para probarla. Ante divergencia, detener nuevas admisiones, revocar la ventana por su acta, conciliar los recibos y esperar la liberación. Volver a las unidades, rutas y configuraciones anteriores con el observador en custodia. No retirar la cuenta privada, las reservas ni los diarios para forzar una repetición. La reversión del servicio tras promover sigue sin ensayarse.

### Qué entrega el emisor v3

El campo `review_client` del documento sellado contiene `state`, `outbox` y `supervisor_uid` del supervisor. El emisor autenticado en sistema coteja en lectura solo los dos terminales vinculados al descriptor registrado y la proyección cuya huella figura en el cierre de revisión. [Lector](../src/tfg_phase0/pgx_supervisor_client.py) y [supervisor](../src/tfg_phase0/pgx_supervisor_dispatch.py) comparten el verificador de ambos terminales. El socket no admite al emisor. Se mantienen los permisos privados del directorio de estado.

El [productor](../scripts/pgx_review_producer.py) admite un permiso nativo completo `review_approval` dentro de la entrega de custodia y su `review_approval_sha256` sobre los bytes canónicos con salto de línea. El depositante verifica la reserva y el plan antes de publicarlo una sola vez. Si custodia solo proporciona la huella debe existir el original del operador. El aviso `.ready.json` nunca sustituye el permiso. No recrear un original perdido después de comenzar. El adaptador coteja de nuevo el contenido, la intención, los archivos y el límite de un lanzamiento.

Para cada `observer-qN` admitida, la entrega `.verified.json` incluye `observer_result`. El [verificador](../src/tfg_phase0/pgx_observer_dispatch.py) contrasta el recibo con la pregunta, el sobre, el manifiesto y la huella del turno público incluida la respuesta. La revisión siguiente exige los mismos turnos en orden. Los [ensayos de recuperación](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_reviewed_trajectory.py) utilizaron entradas artificiales. No se ha acreditado la generación de los permisos originales ni la alimentación continua con los datos del sistema.

## Emisión condicional con revisión independiente

**Corte físico del 15 de diciembre.** El [registro del operador](EXPERIMENTS.md#continuación-del-15-de-diciembre-en-pgx) distingue E0 enlazado con CT2L y OSM, DQ enlazado con una revisión y el VLM sobre otras cuatro vistas. El egreso ya se verificó con UID 995. La autenticación posterior y el cambio pendiente de servicio se recogen en el [corte del 16](#candidato-del-16-de-diciembre). No se repiten ni la sonda consumida ni V04.

**15 de diciembre de 2026 · candidato de desarrollo.** El [generador](../src/tfg_phase0/pgx_reviewed_trajectory.py) produce un borrador v3 ligado a la plantilla y al perfil de diálogo. El borrador local (evidencia local) solo ilustra la estructura con la huella de simulación. Para operar hacen falta entradas completas de custodia, sesión nueva, huella del perfil recalificado, tiempos vigentes y autorización del documento exacto. No se puede transferir el permiso de las 18 posiciones ni el de V04. Administración revisa por separado el [entorno de GPU](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#ventanas-de-gpu-en-desarrollo) y la [red](../fases/04_integracion_ia/Observador/README.md#intervención-agrupada-de-pgx).

El [publicador](../scripts/pgx_publish_reserved_operation.py) distingue `atlas-custodian-reviewed-session/v1` con `review_client` del contrato anterior. El diseño del 15 contemplaba el socket del supervisor. El [lector del 16](#qué-entrega-el-emisor-v3) mantiene el socket exclusivo del ejecutor. El libro recorre la rama que determinan los terminales cerrados. Cada intento usa una reserva diferente. Un reinicio vuelve a leerla. No se reenvía una pregunta porque falte un resultado de red.

| Cierre verificado | Siguiente efecto permitido |
|---|---|
| Qwen y CT2L en E0 o tras respuesta | Construir el panel de la ronda siguiente o cerrar E3. |
| DQ rechazado por estructura o repetición | Registrar el rechazo del verificador y gastar el intento. Omitir la revisión semántica y avanzar solo si quedan intentos. |
| Parada por memoria con liberación | Una recuperación por ronda dentro de los tres intentos. Un segundo veto o el agotamiento cierran la rama. |
| DQ apto | Emitir la solicitud independiente ligada al terminal, la pregunta exacta, el panel, el contexto, el perfil y la autoridad. El buzón de custodia entrega la solicitud y el presupuesto junto a la reserva. |
| Revisión A o B | Contrastar de nuevo los dos terminales y liberaciones con el supervisor. Vincular el permiso de observación a la pregunta literal y su revisión, sin aclaraciones. |
| Revisión C | Conservar el motivo y pasar al siguiente intento si queda presupuesto. Sin llamada de observación. |
| Veto terminal, divergencia o evidencia ausente | Recuperar el veto sin otra publicación, denegar la divergencia o esperar material de confianza dentro de ventana. |

El máximo para tres rondas nativas es de 33 posiciones, con cuatro Qwen, cuatro CT2L, tres paneles, nueve DQ, nueve revisiones, tres observaciones y una entrega final. Si se aceptan los primeros intentos son 21. El límite de 6.840 s suma máximos de cada posición, sin holgura extra. Se comprueba el tiempo restante antes de reservar. La revisión CPU propone 180 s y 4 GiB por intento. Los 17 pasos bajo el supervisor de la GB10 incluyen cuatro CT2L de CPU. No interpretar las 29 llamadas lógicas máximas como inferencias medidas.

### Reserva y cierre del revisor

En v3, la emisión escribe primero un descriptor `<sha256>.review.json` ligado a generación, sesión, autorización, custodia, plan y reserva. El contenido de la pregunta sigue en el buzón privado. Para ese identificador el supervisor admite únicamente una consulta de estado. Rechaza envío, recuperación por despacho y cancelación. Antes de responder valida el terminal DQ y, si existe, la liberación distinta de la revisión.

1. El [productor CPU](../scripts/personal_review_runtime.py) puede construir el plan mediante `prepare_review`. La reserva debe identificar los mismos ficheros, modelo, política y límites. Antes de ejecutar `review_reserved` debe existir el permiso nativo exacto del operador. La entrega `.ready.json` por sí sola carece de autoridad. Antes de reservar se exige una descripción inicial y un listado de referencias únicas con sus huellas, que puede estar vacío. Antes de lanzar se relee el diálogo de entrada. Deben coincidir descripción, turnos, pregunta y referencias en orden. Se contrasta también la huella de esos bytes con el plan. El productor consulta el cierre DQ y la revisión pendiente, serializa el acceso y permite solo el intento 1. Ante una intención persistida, el supervisor nativo concilia el contenedor existente.
2. El [publicador de la revisión](../src/tfg_phase0/development_review_authority.py) coteja plan, intención, decisión, recibo StageLease, salida, cgroup y proceso. Publica el resultado privado antes del terminal de estado. Si se interrumpe entre ambas escrituras solo acepta los mismos bytes al reabrir.
3. El emisor contrasta los dos cierres y lee la proyección liberada. Puede completar esa posición sin otro archivo `.verified.json`. Si ya existe, debe coincidir. Se verifica la reserva también al publicar una observación tras reiniciar. Un fallo terminal independiente acreditado consume la posición con veto, sin dictamen. Lo pendiente continúa en espera hasta el límite. Una evidencia divergente impide pasar al observador.

**Alcance comprobado.** Pruebas del productor y el emisor (evidencia local) con datos artificiales y un socket local. Pruebas del puerto DQ (evidencia local). Solo el perfil `dq-question` usa el namespace PID adicional del lanzador. Se comprueba dos veces la filiación del PID 1 con el proceso principal, antes y después de registrar su pidfd. La telemetría y la liberación permanecen en el host. La comprobación de funcionamiento físico en desarrollo usó el montaje del operador.

El mismo [productor](../scripts/personal_review_runtime.py) consume `review-aN-qR.input.json` y `.ready.json` mediante `consume_reserved_review`. Comprueba la carpeta y el propietario de custodia, la sesión, la ronda, el permiso de una sola ejecución, la reserva, la huella de la entrega y los dos cierres. Solo acepta el directorio StageLease del host. El permiso revocado bloquea una nueva admisión. El cierre ya medido puede terminar de publicarse sin lanzar. Un fallo, parada de memoria o vencimiento con liberación verificada se publica sin salida. No hay pregunta autorizada en esos casos.

El reloj monotónico queda ligado a la entrega y al arranque del sistema. Si la interrupción precede al segundo sello temporal, se incluye la espera de recuperación. Si cambia el arranque en ese intervalo o el éxito excede el presupuesto, no se acepta una duración inventada. Con el segundo sello se reproduce el mismo recibo sin llamar al modelo. Las pruebas locales (evidencia local) fuerzan un corte antes del terminal de cada desenlace, incluida la interrupción tras guardar el dictamen. Se usaron expedientes artificiales.

**Límite operativo.** El servicio actual sigue sin este candidato. Faltan la activación del productor por el operador de confianza, el suministro de permisos nativos de sesión, el ensayo con las identidades reales y la recuperación integrada. No conceder acceso al socket Docker al runner ni al supervisor de estado. Las proyecciones exactas, el respaldo excepcional, los prefijos compartidos y los refinamientos requieren sus propias evidencias y rutas previamente autorizadas. Ningún fallo concede esas ramas por defecto.

### Paquete de contraste de v14

El [preparador](../fases/04_integracion_ia/Infraestructura/preparar_supervisor_operativo.py) admite `--perfil-v14 VALIDADOR REVISOR`. Los dos ficheros deben coincidir con las huellas fijadas en el código. En este perfil forman pareja el validador del árbol de trabajo de v14 y el trabajador de la entrega personal conservada. El perfil por defecto produce otro par. El lanzador debe contrastar por separado su propia política de procesos y el supervisor debe cotejar el validador con el manifiesto visual al abrir y cerrar.

El paquete local (evidencia local) pasó la verificación sin instalar con 2.044 ficheros, 241 del proyecto. SHA-256 `078306e7eaf0225715bd6e772b9b10c8d3b07cc985e577bec6c9d498bb8e41a2`. La relectura aislada (evidencia local) comprobó la imagen del revisor, el dictamen B, la política DQ, el léxico y las ocho comprobaciones sobre cuatro vistas. Usó resultados liberados y no generó respuestas nuevas. El archivo corresponde al corte de la prueba. Si cambian las fuentes, formar y comprobar otro paquete antes de promover.

El contraste de entregas (evidencia local) identifica la entrada efectiva `pgx_launcher_service_ct2l_cpu.py` en la base v2 y el supervisor en `operational-control`. De 241 rutas del proyecto se cotejaron las fuentes del árbol de trabajo con el supervisor instalado. Coincidieron 170, diferían 55 y faltaban 16. Con el validador y el trabajador de v14 se obtuvieron 169 coincidencias, 56 diferencias y 16 ausencias frente al paquete final del ensayo.

El intermediario de lanzamiento debe conservar CT2L CPU y la política de procesos de DQ. La rama de revisión pertenece al supervisor. Un ensayo aislado encontró la dependencia ausente (evidencia local) al intentar cargar el perfil de diálogo con la selección del lanzador. Ahora el registro rechaza una reserva de revisión en preflight antes de cargar ese perfil. El ensayo (evidencia local) repitió la denegación con 31 fuentes en un directorio temporal, sin permisos privilegiados. Se superaron 175 pruebas y nueve subpruebas (evidencia local). Las 31 fuentes cubren el ensayo, no constituyen una lista completa de instalación.

La verificación del archivo no cambia el servicio instalado. La orden de instalación inicial exige un destino nuevo. Conservar la entrega activa y la posibilidad de volver a ella. Para sustituirla hay que cotejar también el lanzador, el perfil completo, los permisos de las dos identidades y el retiro de las reservas. No reutilizar el permiso anterior.

## Suministro de una sesión de desarrollo del 15 de diciembre

**Candidato sin instalar.** Para el orden vigente consultar la [sonda de aislamiento](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#candidato-de-aislamiento-del-15-de-diciembre). Los procedimientos V01 y V04 que siguen son históricos. El consumo de V04 acabó en fallo 304 con liberación verificada.

El [publicador](../scripts/pgx_publish_reserved_operation.py) admite `--session-sha256` sobre una especificación de custodia `atlas-custodian-session/v1`. Requiere el sello canónico por un canal externo, la autoridad del emisor, la configuración privada del libro, el directorio de entradas y los buzones de preguntas. Solo el custodio publica. Los nombres de las posiciones proceden del manifiesto. El ejecutor no puede indicar un fichero de entrada ni ampliar los límites.

| Entrega de confianza | Comprobación y efecto |
|---|---|
| `<posición>.input.json` | Liga permiso, posición, historial y material. El despacho nativo coteja el plan, el permiso y el montaje. Panel y traspaso tienen una señal local. Cada pregunta requiere recibo previo admitido y liberado, petición exacta y concesión propia que no exceda la ventana. |
| `<posición>.verified.json` | Vincula los sellos de emisión y reserva a las pruebas de salida, decisión, terminal y liberación. El [libro](../src/tfg_phase0/pgx_derived_ledger.py) comprueba el recibo del supervisor cuando procede. Un veto termina la trayectoria. |
| Reapertura | El [coordinador](../src/tfg_phase0/pgx_operational_registry.py) serializa escritores. Concilia primero la reserva existente. Si consta la publicación, espera al verificador. Solo espera por evidencia ausente, sin fabricar resultados. |
| Revocación | El mismo comando con `--revoke-sha256` y la huella del acta de revocación escribe marcas en operaciones y, si hay diálogo, en concesiones. Tras una interrupción entre directorios repetir la misma acta y verificar ambas marcas. Se conserva la conciliación de efectos anteriores. |

La prueba reprodujo 18 posiciones de la trayectoria v2 y el corte tras la primera publicación. Los resultados del verificador y los envíos nativos se simularon. El manifiesto de refinamiento se limita a su propia etapa. Falta integrar los productores de material y evidencia con el servicio, acreditar el suministro continuo y calificar las ramas condicionales de revisión y veto de v11. Las 18 posiciones no autorizan los 33 efectos lógicos posibles. La orden de ejecución de campaña sigue fuera de alcance.

## Continuación de la sesión V04 del 12 de diciembre

El titular completó la calificación en UID 994 y aceptó expresamente la integración aislada del delta para V04. La sesión, la operación y la propuesta sellada se conservan. El 13 de diciembre se completó la [recuperación y publicación de V04](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md). El runner comprobó el estado pendiente y el intento de consumo quedó [interrumpido antes del lanzamiento](ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md#interrupción-previa-al-consumo). Conservar el ticket y los límites de la operación sin repetir la emisión. No repetir los bloques iniciales de V01 ni el aprovisionamiento o la calificación de V04.

## Abrir la primera solicitud V01 como atlas-runner

El titular ya acreditó el acceso a `runner-bindings`. La intervención
pendiente crea una vista de solo lectura con los 26 archivos del catálogo
ampliado (53.263.812 bytes), aprovisiona el JSON de arranque y abre la V01
de desarrollo prevista por el backend instalado. La cuenta de trabajo es
`dataai` y la escritura en `/opt/atlas-tfg/etc` corresponde a root.

En una terminal administrativa de PGX ejecutar desde el checkout:

```bash
set -euo pipefail
cd $TFG_ROOT
atlas_entrega="$PWD/.runtime/mvp-general-development/frontend-inicio-supervisado.AHydrOI9"
printf '%s  %s\n' \
  d2bbaa04deac008a5853dfa7776acd05ce2088477ab88d12353566ace5f78f62 "$atlas_entrega/aprovisionar-v01.sh" \
  c6eab4279468802d17a8011e75bd4b6a4ee38210691ad13a7aaad2f789594135 "$atlas_entrega/vista-atlas-v01.tar.gz" |
  sha256sum --strict -c -
bash "$atlas_entrega/aprovisionar-v01.sh"
```

El paquete se coteja de nuevo bajo root antes de extraerlo. La vista se
instala en `/srv/atlas-tfg/project-view/primera-v01`. El comando comprueba
los bytes como UID 994 y ejecuta el backend en una unidad puntual con
`ProtectHome`, red privada y dispositivos privados. Usa las clases reales
`ExpansionSessions` y `PGXWorkerPort` para solicitar el primer ticket. No
dispone de un puerto de inferencia. El script devuelve `checkpoint` y
`request`. Una segunda ejecución antes de emitir conserva los UUID.
El control CPU con la identidad del publicador simulada produjo un
checkpoint real del backend, conservó la misma operación al reabrirlo,
y el preparador reconstruyó `SEALED_FOR_APPROVAL`. La preparación de la
reserva ahora reconoce la política textual escrita por ese backend y
rechaza una política distinta. La verificación como UID 994 en PGX queda
pendiente de la ejecución del bloque del titular.

En esa misma terminal, preparar la propuesta para el emisor. El script guarda un borrador privado con permisos 0600 e imprime su ruta y las huellas de operación y manifiesto. El bloque detallado siguiente realiza la misma operación.

```bash
printf '%s  %s\n' 73973457025401fd3c8da8fd8ced7e4209898564a3fe1acbca8537de613b9274 "$atlas_entrega/preparar-propuesta-v01.sh" | sha256sum --strict -c - &&
  bash "$atlas_entrega/preparar-propuesta-v01.sh"
```

```bash
set -euo pipefail
umask 077
atlas_entrega="$PWD/.runtime/mvp-general-development/frontend-inicio-supervisado.AHydrOI9"
atlas_e0_checkpoint=/srv/atlas-tfg/atlas-runner/primera-v01/sessions/ID_LOCAL.json
atlas_python=/opt/atlas-tfg/releases/operational-control/venv/bin/python
export ATLAS_PGX_TEXT_RELEASE=/opt/atlas-tfg/releases/operational-control
export ATLAS_QWEN_TEXT_RUNTIME="$PWD/.runtime/mvp-general-development/f53-qualification-independent-final-20261130/runtime.json"
export ATLAS_QWEN_TEXT_RUNTIME_SHA256=fb104008c3531ae343eec748d9f6e5786984d817e0f779b4d4c0b7fed1dd40b1
export ATLAS_QWEN_MODEL_PATH=$HOME/models/hf/Qwen3-8B-b968826d9c46
export ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS=256
atlas_supervisor=/opt/atlas-tfg/etc/supervisor-operational.json
atlas_draft=$(mktemp -d "$PWD/.runtime/atlas-primera-propuesta.XXXXXXXX")
sudo cat "$atlas_e0_checkpoint" > "$atlas_draft/checkpoint.json"
jq -ec 'select(.status=="awaiting_authorization" and (.workers|length)==1)
  | .workers[0].approval_scope | select(.operation.stage=="text" and .operation.round==0)' \
  "$atlas_draft/checkpoint.json" > "$atlas_draft/request.json"
atlas_custody=$(jq -er .custody_receipt "$atlas_supervisor")
atlas_custody_sha=$(sha256sum "$atlas_custody" | cut -d' ' -f1)
atlas_packets=$(jq -er .packets "$atlas_supervisor")
"$atlas_python" -IB scripts/prepare_pgx_text_scope.py \
  --request "$atlas_draft/request.json" --checkpoint "$atlas_draft/checkpoint.json" --packets "$atlas_packets" \
  --normalizer "$ATLAS_PGX_TEXT_RELEASE/src/tfg_phase0/qwen_cartographic_normalization.py" \
  --custody-receipt-sha256 "$atlas_custody_sha" \
  --budget-template "$PWD/.runtime/mvp-general-development/continuidad-qwen-real-20261202/dialoguevpr-autorizacion-compuesta-candidata.json" \
  --output "$atlas_draft/document.json" | tee "$atlas_draft/propuesta.json"
atlas_e0_pending=$(jq -er 'select(.approved == false and .slot == "qwen-e0") | .pending' "$atlas_draft/propuesta.json")
```

Conservar la propuesta y entregarla al emisor con sus huellas. Sus
entradas para la emisión son el permiso compuesto vigente, la autorización
nativa y el catálogo de montajes revisado para este release. Los bloques
de **Propuesta sin autoridad efectiva**, **Emisión puntual con el release
instalado** y **Primer permiso de consulta tras preparar el buzón del
runner** materializan el montaje, emiten la reserva, alinean las tres
huellas y publican el ticket. La sonda y la inferencia requieren ese ticket,
su vigencia y el perfil completo del ejecutor. El backend instalado para
ejecución ordinaria instancia un `StageLease.for_host()` local antes de
instalar el puerto PGX. En el release sellado no existe el checkout que
esa llamada intenta resolver. Antes de reanudar el despacho conviene
calificar el arranque del backend ejecutor desde el UID 994 con el
transporte protegido y el auditor CLIP del perfil. El acceso a la raíz
StageLease privada pertenece al supervisor.

Para retirar el aprovisionamiento **antes de la emisión**, una vez cerrada
la unidad puntual:

```bash
bash "$atlas_entrega/aprovisionar-v01.sh" retirar
```

Se archivan la vista y el checkpoint en un directorio privado de
`/var/lib` y se retira el JSON solo si lo creó este procedimiento y sus
bytes siguen intactos. Una vez emitida la reserva procede primero su
conciliación y la retirada del ticket por el emisor.

Script de intervención (evidencia local) ·
Paquete de vista (evidencia local) ·
Propuesta de ensayo CPU (evidencia local).

## Preparar y emitir el primer permiso E0

El lanzador, el supervisor y el publicador operativos están instalados.
El registro derivado está vacío y el buzón del runner ya existe. Para
esta intervención basta una consulta de desarrollo V01 y una reserva
`qwen-e0`. Abrir la consulta una sola vez en el backend protegido
privado, inicialmente con la huella de instalación. El checkpoint
`awaiting_authorization` contiene el UUID de operación creado por el
backend. El servicio previo de `127.0.0.1:8080` puede seguir activo.
La consulta debe conservar el UUID y el directorio de sesiones al
volver a arrancar el backend con la huella aprobada.

### Configuración inicial del runner

La vista de código y catálogo de solo lectura y el directorio privado
de trabajo deben estar disponibles para `atlas-runner`. El backend
arranca como ese usuario sobre un socket Unix propio y recibe el path
del JSON raíz en `ATLAS_INTERACTIVE_PGX_RUNTIME_CONFIG`. Su entorno
aprobado debe declarar el catálogo ampliado, CT2L CPU FP32 de cuatro
hilos, Qwen `gb10_ats_contextual` y los assets sellados del paquete.
El JSON de arranque inicial para la sonda V01 se obtiene de las unidades
instaladas. Contiene únicamente los puertos de texto, recuperación y
preguntas. Ejecutar el bloque solo si aún no existe el JSON de trabajo.

```bash
set -euo pipefail
umask 077
atlas_supervisor=/opt/atlas-tfg/etc/supervisor-operational.json
atlas_backend_runtime=/opt/atlas-tfg/etc/interactive-runtime.json
atlas_runner_draft=$(mktemp "$PWD/.runtime/atlas-runner-config.XXXXXXXX")
/usr/bin/jq -ec '{contract:"atlas-interactive-pgx-runtime/v1", supervisor_socket:.socket,
  supervisor_outbox:.outbox, dispatch_bindings:"/opt/atlas-tfg/etc/runner-bindings",
  supervisor_uid:1000, dispatch_publisher_uid:0, timeout_seconds:540,
  authority_sha256:.derivation_authority_sha256,
  retrieval_profile:{device:"CPU",dtype:"float32",threads:4}}' "$atlas_supervisor" > "$atlas_runner_draft"
sudo /usr/bin/test ! -e "$atlas_backend_runtime"
sudo /usr/bin/install -o root -g atlas-runner -m 0640 -- "$atlas_runner_draft" "$atlas_backend_runtime"
sudo -u atlas-runner /usr/bin/test -r "$atlas_backend_runtime"
sudo -u atlas-runner /usr/bin/test -x /opt/atlas-tfg/etc/runner-bindings
```

Comprobar el backend desde la identidad efectiva y el socket de la
sesión. Guardar la huella del JSON antes del arranque. La publicación
general incorpora después los dos perfiles de refinamiento protegidos.

### Propuesta sin autoridad efectiva

El operador prepara el paquete Qwen textual contextual con el plan y
el montaje del perfil instalado. El `pending.json` corresponde al UUID
exacto del checkpoint. `custody_receipt` y `packets` proceden de la
configuración efectiva del supervisor. Los permisos y UUID archivados
pertenecen a sus sesiones anteriores.

En la raíz del proyecto, fijar `atlas_e0_checkpoint` al checkpoint privado
de la consulta V01. `atlas_python` es el intérprete del perfil local
aprobado y su entorno de imports debe ser el del worker nativo. Usar
`ATLAS_QWEN_MODEL_PATH`, `ATLAS_QWEN_TEXT_RUNTIME`, su `_SHA256` y, si el
perfil lo declara, `ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS=256`. Guardar la
propuesta y sus huellas en un directorio nuevo del operador.

```bash
set -euo pipefail
umask 077
: "${atlas_e0_checkpoint:?Checkpoint privado de la primera consulta}"
: "${atlas_python:?Intérprete local del proyecto}"
atlas_draft=$(mktemp -d "$PWD/.runtime/atlas-primera-propuesta.XXXXXXXX")
atlas_supervisor=/opt/atlas-tfg/etc/supervisor-operational.json
sudo /usr/bin/cat "$atlas_e0_checkpoint" > "$atlas_draft/checkpoint.json"
/usr/bin/jq -ec '
  select(.status == "awaiting_authorization") | .workers[-1].approval_scope |
  select(.operation.stage == "text" and .operation.round == 0)' \
  "$atlas_draft/checkpoint.json" > "$atlas_draft/request.json"
atlas_custody=$(/usr/bin/jq -er .custody_receipt "$atlas_supervisor")
atlas_custody_sha=$(sha256sum "$atlas_custody" | cut -d' ' -f1)
atlas_packets=$(/usr/bin/jq -er .packets "$atlas_supervisor")
export ATLAS_PGX_TEXT_RELEASE=/opt/atlas-tfg/releases/operational-control
atlas_normalizer="$ATLAS_PGX_TEXT_RELEASE/src/tfg_phase0/qwen_cartographic_normalization.py"
"$atlas_python" -B scripts/prepare_pgx_text_scope.py \
  --request "$atlas_draft/request.json" --checkpoint "$atlas_draft/checkpoint.json" --packets "$atlas_packets" \
  --normalizer "$atlas_normalizer" --custody-receipt-sha256 "$atlas_custody_sha" \
  --budget-template "$PWD/.runtime/mvp-general-development/continuidad-qwen-real-20261202/dialoguevpr-autorizacion-compuesta-candidata.json" \
  --output "$atlas_draft/document.json" | tee "$atlas_draft/propuesta.json"
atlas_e0_pending=$(/usr/bin/jq -er .pending "$atlas_draft/propuesta.json")
```

El recibo esperado contiene `approved: false` y el resumen SHA-256
canónico del documento. La plantilla anterior aporta solo el presupuesto
y el orden del coordinador ordinario. La descripción, la sesión, la
operación y los hashes del paquete proceden exclusivamente del E0 nuevo.
El emisor comprueba el recibo, la autorización nativa del paquete y la
huella del montaje y entrega un permiso compuesto vigente para ese
documento. La autorización identifica la sesión, el manifiesto canónico,
la autoridad que lo firma y la caducidad. La emisión siguiente solo
tramita la ranura `qwen-e0`.

El emisor entrega además `atlas_native_approval`, con la autorización
nativa del plan cotejado. `atlas_mount_catalog` y
`atlas_mount_catalog_sha256` identifican un catálogo de montajes
revisado para el release instalado y el directorio `packets` efectivo.
El operador `dataai` materializa el montaje con ese catálogo y conserva
las huellas de la autorización y los bytes montados.

```bash
set -euo pipefail
: "${atlas_e0_pending:?pending.json antes cotejado}"
: "${atlas_native_approval:?Autorización nativa del emisor}"
: "${atlas_native_approval_sha256:?Huella de la autorización nativa}"
: "${atlas_mount_catalog:?Catálogo de montajes para el release instalado}"
: "${atlas_mount_catalog_sha256:?Huella del catálogo revisado}"
printf '%s  %s\n' "$atlas_native_approval_sha256" "$atlas_native_approval" | sha256sum --strict -c -
atlas_packet_dir=$(dirname -- "$atlas_e0_pending")
test ! -e "$atlas_packet_dir/authorization.operator.json"
/usr/bin/install -m 0600 -- "$atlas_native_approval" "$atlas_packet_dir/authorization.operator.json"
"$atlas_python" -IB - "$ATLAS_PGX_TEXT_RELEASE" "$atlas_e0_pending" "$atlas_mount_catalog" \
  "$atlas_mount_catalog_sha256" "$atlas_native_approval_sha256" <<'PY'
from hashlib import sha256
import os
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from scripts.pgx_materialize_operation_mount import OperationMounts
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, must

uid = os.geteuid()
pending, catalog = map(Path, sys.argv[2:4])
packet = decode(bounded_file(pending, uid, limit=1024**2))
expected, plan = packet['expected'], packet['plan']
mounts = OperationMounts(catalog, sys.argv[4], publisher_uid=catalog.stat().st_uid, packet_uid=uid)
must(mounts.packets == pending.parent.parent, 'PGX_MOUNT_PACKET_DIVERGENT')
view = mounts.materialize(session=expected['input']['state']['query_id'], profile='qwen-text',
                          expected=expected, plan=plan, native_approval_sha256=sys.argv[5])
print(sha256(view).hexdigest())
PY
```

### Emisión puntual con el release instalado

Fijar `atlas_e0_permission` al permiso compuesto entregado por el
emisor. El bloque copia solicitud, documento y permiso a un diario
nuevo de root, coteja el paquete de la ruta efectiva y crea una emisión
y una reserva durables. Devuelve la ruta y el SHA-256 del manifiesto
para el publicador. Mantener el backend privado detenido entre la
publicación y el preflight si se quiere sondear esta misma reserva
antes del consumo. El checkpoint debe estar guardado y StageLease libre.

```bash
set -euo pipefail
: "${atlas_draft:?Directorio de la propuesta revisada}"
: "${atlas_e0_permission:?Permiso compuesto entregado por el emisor}"
: "${atlas_e0_pending:?Paquete nativo aprobado en la ruta efectiva}"
atlas_control=/opt/atlas-tfg/releases/operational-control
atlas_e0_record=$(sudo /usr/bin/mktemp -d /var/lib/atlas-tfg-reserva-e0.XXXXXXXX)
sudo /usr/bin/install -m 0600 -o root -g root -- "$atlas_draft/request.json" "$atlas_e0_record/request.json"
sudo /usr/bin/install -m 0600 -o root -g root -- "$atlas_draft/document.json" "$atlas_e0_record/document.json"
sudo /usr/bin/install -m 0600 -o root -g root -- "$atlas_e0_permission" "$atlas_e0_record/permission.json"
sudo "$atlas_control/venv/bin/python" -IB - "$atlas_control" "$atlas_e0_record" "$atlas_e0_pending" <<'PY'
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from scripts.pgx_mount_worker import validate
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_operational_registry import MOUNT_LIMIT
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must

record, pending = map(Path, sys.argv[2:])
launcher = decode(bounded_file(Path('/opt/atlas-tfg/etc/launcher-operational.json'), 0))
supervisor = decode(bounded_file(Path('/opt/atlas-tfg/etc/supervisor-operational.json'), 0))
document, permission, request = (decode(bounded_file(record / name, 0)) for name in
                                 ('document.json', 'permission.json', 'request.json'))
operation = request['operation']
inputs = document['fixed_inputs']
uid = launcher['supervisor_uid']
custody = sha256(bounded_file(Path(supervisor['custody_receipt']), 0)).hexdigest()
raw = bounded_file(pending, uid, limit=1024**2)
packet = decode(raw)
expected, plan = packet['expected'], packet['plan']
native, plan_sha = digest(expected), digest(plan)
bound_native_session('qwen-text', expected, operation['session_id'])
folder = Path(launcher['packets']) / native
must(launcher['packets'] == supervisor['packets'] and pending == folder / 'pending.json'
     and pending.resolve(strict=True) == pending and inputs['custody_receipt'] == custody
     and inputs['native_scope'] == sha256(raw).hexdigest() and inputs['e0_native_plan'] == plan_sha
     and inputs['e0_input'] == operation['input_sha256'] and plan['operation_sha256'] == native
     and expected['operation_id'] == operation['operation_id'] and expected['stage'] == 'E0'
     and operation['stage'] == 'text' and operation['round'] == 0 and operation['source'] == 'supervised'
     and document['session_id'] == operation['session_id'], 'PGX_FIRST_TEXT_PACKET_DIVERGENT')
approval = bounded_file(folder / 'authorization.operator.json', uid)
mount = bounded_file(folder / 'mount.json', uid, limit=MOUNT_LIMIT)
view = decode(mount)
validate(view)
must(view['operation_sha256'] == native and view['bootstrap_sha256'] == launcher['bootstrap_sha256'],
     'PGX_LAUNCH_MOUNT_DIVERGENT')
os.umask(0o077)
state = record / 'state'
state.mkdir(mode=0o700)
authority = digest(permission)
material = {'profile': 'qwen-text', 'input_sha256': inputs['e0_input'], 'plan_sha256': plan_sha,
            'native_operation_sha256': native, 'native_approval_sha256': sha256(approval).hexdigest(),
            'mount_sha256': sha256(mount).hexdigest()}
ledger = DerivedLedger(state, document, permission, approved_manifest=permission['manifest_sha256'],
                       approved_permission=authority, custody_sha256=custody,
                       materialize=lambda *_: material, verify_result=None)
issued = ledger.issue('qwen-e0')
reserved = ledger.reserve('qwen-e0', issued['sha256'])
manifest = {'document': str(record / 'document.json'), 'permission': str(record / 'permission.json'),
            'state': str(state), 'approved_manifest': digest(document), 'approved_permission': authority,
            'custody_sha256': custody, 'operations': supervisor['derived_operations'],
            'bindings': '/opt/atlas-tfg/etc/runner-bindings', 'packets': str(folder.parent),
            'packet_uid': uid, 'slot': 'qwen-e0', 'envelope': operation}
must(manifest['operations'] == launcher['derived_operations'], 'PGX_OPERATION_DIVERGENT')
path = record / 'reservation.json'
sealed = canonical_bytes(manifest) + b'\n'
fixed_file(path, sealed)
print(json.dumps({'reservation_path': str(path), 'reservation_sha256': sha256(sealed).hexdigest(),
                  'operation_sha256': issued['dispatch']['approval']['operation_sha256'],
                  'reserved_sha256': reserved['sha256']}))
PY
atlas_reserva="$atlas_e0_record/reservation.json"
atlas_reserva_sha256=$(sudo /usr/bin/sha256sum "$atlas_reserva" | cut -d' ' -f1)
```

Una emisión interrumpida conserva su diario para conciliación. Después
de verificar el manifiesto, alinear los tres consumidores con el
apartado siguiente y publicar el ticket. La sonda como `atlas-runner`
debe devolver `PENDING → PREFLIGHT_OK → PENDING` antes de levantar el
backend privado para que procese Qwen E0. Al reiniciarlo, conservar
`ATLAS_EXPANSION_RUNTIME`, `api.sock`, el catálogo, la política y el
UUID. El backend detecta el ticket en el `ready_file` persistido y
reanuda la operación. Las etapas siguientes requieren sus propias
concesiones. [Preflight sin consumo](#sonda-del-despacho-instalado-con-reserva-intacta) ·
[Reanudación](../backend/atlas_api/dialogue_sessions.py).

La reproducción local verificó el E0 de un checkpoint sintético v5 con
el intérprete del release instalado, la vista de montaje, la publicación
idempotente, el rechazo de otro UUID y la retirada del ticket. El
resolutor de preflight se comprobó con una sonda local simulada. La
aceptación operativa requiere el contexto efectivo del runner y del
lanzador. La sonda de custodia instalada del 9 de diciembre caduca el
10 de diciembre a las 18:59:57 CET. La sonda caducada requiere nueva autorización antes de usarla en el despachador. En el release instalado, `--check-config` solo valida la configuración, el registro y la estructura del montaje de la sonda. El 12 de diciembre la comprobación local como UID 1000 devolvió `ATLAS_CONTROL_CONFIG_OK` sin invocar el despachador. Este control no renueva el permiso. Recibo (evidencia local).
Recibo local (evidencia local).

## Primer permiso de consulta tras preparar el buzón del runner

El buzón `/opt/atlas-tfg/etc/runner-bindings` existe con propietario
`root:atlas-runner` y modo `2750`. El directorio de operaciones del
supervisor sigue en `/opt/atlas-tfg/etc/operational-v2/operations`.
El publicador escribe tickets `0640` en el buzón. El runner conserva
el acceso al socket de supervisión y la cuenta con UID 994.

La huella `derivation_authority_sha256` del supervisor activo corresponde
al `acceptance.json` de la instalación, con `operations: []`. Para el
primer permiso de texto, recuperación o pregunta, el emisor tiene que
expedir y reservar la operación, y entregar el manifiesto custodiado
y su SHA-256. El lanzador, el supervisor y el backend de la sesión
deben reconocer la huella canónica `approved_permission` resultante.
Los tres consumidores cotejan el ticket y la operación exacta. La
sonda instalada de custodia tiene su propio registro.

El titular puede cotejar los permisos y las dos configuraciones efectivas
desde una terminal con `sudo` autenticado. La salida contiene estados
agregados y las rutas de ambos registros.

```bash
atlas_base_sha=$(sha256sum /opt/atlas-tfg/etc/operational-v2/acceptance.json | cut -d' ' -f1)
sudo -u atlas-runner /usr/bin/test -x /opt/atlas-tfg/etc/runner-bindings
stat -c '%U:%G %a %n' /opt/atlas-tfg/etc/runner-bindings
sudo /usr/bin/jq -s --arg base "$atlas_base_sha" '
  {launcher_pinned_to_installation: (.[0].derivation_authority_sha256 == $base),
   supervisor_pinned_to_installation: (.[1].derivation_authority_sha256 == $base),
   launcher_refinement_profiles: (.[0].refinement_profiles // []),
   supervisor_refinement_profiles: (.[1].refinement.profiles // []),
   operations: map(.derived_operations)}' \
  /opt/atlas-tfg/etc/launcher-operational.json \
  /opt/atlas-tfg/etc/supervisor-operational.json
```

El emisor debe ligar el manifiesto de la primera reserva a `operations`
en ese registro y a `bindings` en el buzón nuevo. Tras instalar las
configuraciones autorizadas, cotejar la huella antes de publicar.

```bash
: "${atlas_reserva:?Ruta absoluta del manifiesto raíz de emisión}"
: "${atlas_reserva_sha256:?SHA-256 del manifiesto entregado por el emisor}"
printf '%s  %s\n' "$atlas_reserva_sha256" "$atlas_reserva" |
  sudo /usr/bin/sha256sum --strict -c - &&
sudo /usr/bin/jq -e '
  .operations == "/opt/atlas-tfg/etc/operational-v2/operations" and
  .bindings == "/opt/atlas-tfg/etc/runner-bindings" and
  (.approved_permission | test("^[a-f0-9]{64}$"))' "$atlas_reserva" &&
atlas_permission=$(sudo /usr/bin/jq -er .approved_permission "$atlas_reserva") &&
sudo /usr/bin/jq -s --arg permission "$atlas_permission" '
  {launcher_aligned: (.[0].derivation_authority_sha256 == $permission),
   supervisor_aligned: (.[1].derivation_authority_sha256 == $permission),
   backend_aligned: (.[2].authority_sha256 == $permission)}' \
  /opt/atlas-tfg/etc/launcher-operational.json \
  /opt/atlas-tfg/etc/supervisor-operational.json \
  /opt/atlas-tfg/etc/interactive-runtime.json
```

Si ambas unidades siguen ancladas a la huella de instalación, el
administrador guarda las tres configuraciones en un diario nuevo de root.
Edita `derivation_authority_sha256` en las dos unidades y `authority_sha256`
en el backend con el valor cotejado de `atlas_permission`. El reinicio
requiere StageLease libre y las operaciones del proyecto conciliadas.

```bash
atlas_launcher=/opt/atlas-tfg/etc/launcher-operational.json
atlas_supervisor=/opt/atlas-tfg/etc/supervisor-operational.json
atlas_backend_runtime=/opt/atlas-tfg/etc/interactive-runtime.json
atlas_control=/opt/atlas-tfg/releases/operational-control
atlas_journal=$(sudo /usr/bin/mktemp -d /var/lib/atlas-tfg-permiso-inicial.XXXXXXXX)
sudo /usr/bin/cp -a -- "$atlas_launcher" "$atlas_supervisor" "$atlas_backend_runtime" "$atlas_journal/"
printf '%s\n' "$atlas_permission"
sudoedit "$atlas_launcher" "$atlas_supervisor" "$atlas_backend_runtime"
(
  set -euo pipefail
  for atlas_config in "$atlas_launcher" "$atlas_supervisor"; do
    atlas_saved="$atlas_journal/$(basename -- "$atlas_config")"
    sudo /usr/bin/jq -se '
      length == 2 and (.[0] | del(.derivation_authority_sha256)) ==
                      (.[1] | del(.derivation_authority_sha256))' "$atlas_saved" "$atlas_config"
  done
  sudo /usr/bin/jq -se --arg permission "$atlas_permission" '
    all(.[]; .derivation_authority_sha256 == $permission)' "$atlas_launcher" "$atlas_supervisor"
  sudo /usr/bin/jq -se --arg permission "$atlas_permission" '
    length == 2 and (.[0] | del(.authority_sha256)) == (.[1] | del(.authority_sha256)) and
    .[1].authority_sha256 == $permission and .[1].dispatch_bindings == "/opt/atlas-tfg/etc/runner-bindings"' \
    "$atlas_journal/interactive-runtime.json" "$atlas_backend_runtime"
  sudo -u atlas-runner /usr/bin/test -r "$atlas_backend_runtime"
  sudo /usr/bin/python3 -IB \
    /opt/atlas-tfg/releases/operational-v2/scripts/pgx_launcher_service_ct2l_cpu.py \
    --config "$atlas_launcher" --check-config
  sudo -u dataai "$atlas_control/venv/bin/python" -IB "$atlas_control/scripts/pgx_supervisor_service.py" \
    --config "$atlas_supervisor" --check-config
)
```

Tras `PGX_LAUNCHER_CONFIG_OK` y `ATLAS_CONTROL_CONFIG_OK`, reiniciar el
lanzador primero y comprobar ambas unidades. El diario queda en
`atlas_journal`.

```bash
sudo /usr/bin/systemctl restart atlas-tfg-launcher.service &&
sudo /usr/bin/systemctl restart atlas-tfg-supervisor.service &&
/usr/bin/systemctl is-active atlas-tfg-launcher.service atlas-tfg-supervisor.service
```

Si falla la comprobación previa, restaurar los archivos. Si falla el
reinicio o se retira el permiso, con operaciones conciliadas y StageLease
libre restaurar los archivos y repetir el reinicio del bloque anterior.

```bash
sudo /usr/bin/cp -a -- "$atlas_journal/launcher-operational.json" "$atlas_launcher"
sudo /usr/bin/cp -a -- "$atlas_journal/supervisor-operational.json" "$atlas_supervisor"
sudo /usr/bin/cp -a -- "$atlas_journal/interactive-runtime.json" "$atlas_backend_runtime"
```

Continuar con la [publicación puntual](#publicación-puntual-cuando-el-emisor-entregue-el-manifiesto).
En una reserva separada de preflight, esperar `PENDING → PREFLIGHT_OK
→ PENDING` con el cliente ejecutado como `atlas-runner`. Para una
consulta en espera, el backend consume el ticket por su flujo normal.
La comprobación de la consulta identifica los puertos efectivos y el
primer terminal liberado. Para revertir, detener el backend privado y
conciliar primero la operación. Archivar después el ticket y los dos
registros de la operación antes de restaurar las tres configuraciones.
El diario conserva el estado y el permiso originales de la emisión.

```bash
set -euo pipefail
: "${atlas_e0_record:?Diario raíz de la reserva emitida}"
: "${atlas_operation_sha:?Huella devuelta por el publicador}"
atlas_operation_id=$(sudo /usr/bin/jq -er .envelope.operation_id "$atlas_e0_record/reservation.json")
[[ "$atlas_operation_sha" =~ ^[0-9a-f]{64}$ && "$atlas_operation_id" =~ ^[0-9a-f-]{36}$ ]]
atlas_archive=$(sudo /usr/bin/mktemp -d "$atlas_e0_record/retirada.XXXXXXXX")
sudo /usr/bin/mv -t "$atlas_archive" -- \
  "/opt/atlas-tfg/etc/runner-bindings/$atlas_operation_id.json" \
  "/opt/atlas-tfg/etc/operational-v2/operations/$atlas_operation_sha.json" \
  "/opt/atlas-tfg/etc/operational-v2/operations/$atlas_operation_sha.launch.json"
```

Para consultas humanas sucesivas queda pendiente una delegación que
admita permisos caducables por UUID. La huella actual fija un permiso
compuesto en los tres consumidores. Los permisos `DerivedLedger`
incluyen el UUID de sesión y producen huellas distintas. La candidata
de delegación debe verificar la identidad del emisor, limitar a una
sesión simultánea, ligar perfil, modalidad, operación y presupuesto a
cada UUID y comprobar el vencimiento al reservar y lanzar. El ensayo
de aceptación incluiría la revocación y el rechazo de un permiso de
otra sesión. La revisión de preguntas queda ligada a su propio
decisor. El observador factorial conserva su despliegue propio.

La calificación visual requiere cotejar también el bootstrap del
lanzador con los montajes nuevos. El candidato configura la caché
privada de TorchInductor en la entrada VLM aislada. La prueba de
montaje acreditó los imports de Qwen3-VL con cero modelos cargados.
El bootstrap instalado conserva la huella de su acta anterior. La
primera reserva de texto puede calificarse antes de ese delta visual.
Sonda del bootstrap candidato (evidencia local).

## Atlas operativo y reservas pendientes del 9 de diciembre

La unidad efectiva `atlas-tfg-supervisor.service` está activa desde las
19:00 CET con `operational-control`. El titular acreditó los 2.027
archivos, los 2.280 elementos del release y la sonda intacta de cero
inferencias. La lectura independiente cotejó el registro de la sonda,
las siete denegaciones del arranque y la presencia del fragmento CT2L CPU.
El recibo del titular caduca el 10 de diciembre a las 18:59:57 CET.
Lectura efectiva y recibo (evidencia local).

El publicador queda instalado como una operación puntual de root, con la
misma huella que el candidato local. `operations` y `bindings` del
registro derivado tienen cero entradas. La CLI requiere un manifiesto
custodiado y una ranura ya emitida y reservada para la operación exacta.
El siguiente punto administrativo es la emisión y publicación de los
permisos reales y el aprovisionamiento del cliente privado. El titular
ya completó los pasos de instalación, activación y sonda que aparecen en
las secciones históricas. [Publicación del ticket](#activación-y-comprobación-del-primer-ticket-humano).

El backend con identidad `atlas-runner` necesita un directorio de
vinculaciones publicado por root y legible por el runner. El directorio
actual y su padre son `root:dataai` con modo `2750` y el runner carece del
grupo `dataai`. En el aprovisionamiento del cliente, dar lectura solo al
buzón de tickets del runner. Una ruta hermana con propietario `root`,
grupo `atlas-runner` y modo `2750` permite mantener la frontera de
operaciones y paquetes. El publicador admite un destino `bindings`
distinto del registro `operations`. Cotejar el manifiesto efectivo y el
socket del backend antes de arrancar la primera variante.

Para texto, recuperación y preguntas, el launcher, el supervisor y el
cliente esperan la huella exacta del permiso compuesto. El contrato
vigente liga cada permiso a una sola sesión. Un conjunto de sesiones requiere que la
autoridad custodiada registre los permisos de cada sesión y emita las
operaciones con su identidad y presupuesto propios. El publicador de
montajes consume reservas ya creadas. Para ofrecer consultas humanas
autónomas queda pendiente acordar y activar la delegación acotada al
emisor, con caducidad y límite por sesión. La revisión de preguntas v8
requiere además su decisor independiente. El observador factorial
conserva su propia identidad, egreso, autenticación, cuota y concesiones.
[Cliente y registro](../backend/atlas_api/dialogue_pgx.py) ·
[Permiso y ranuras](../src/tfg_phase0/pgx_derived_ledger.py) ·
[Configuración del observador](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

### Publicación puntual cuando el emisor entregue el manifiesto

Desde la terminal del titular, asignar `atlas_reserva` al archivo raíz
aprobado que el emisor haya preparado para una operación real. Cotejar
su huella con la del recibo de emisión. La sonda `custody-probe` tiene
otro alcance. El comando usa el release activo y publica solo la ranura
emitida para ese manifiesto. El `jq` conserva el recibo de publicación.

```bash
set -euo pipefail
: "${atlas_reserva:?Ruta absoluta del manifiesto raíz de la reserva real}"
: "${atlas_reserva_sha256:?Huella del manifiesto facilitada por el emisor}"
[[ "$atlas_reserva" = /* ]]
atlas_control=/opt/atlas-tfg/releases/operational-control
printf '%s  %s\n' "$atlas_reserva_sha256" "$atlas_reserva" |
  sudo /usr/bin/sha256sum --strict -c -
atlas_operation_sha=$(sudo "$atlas_control/venv/bin/python" -IB \
  "$atlas_control/scripts/pgx_publish_reserved_operation.py" "$atlas_reserva" |
  jq -er 'select(.published == true) | .operation_sha256 | select(test("^[a-f0-9]{64}$"))')
atlas_session=$(sudo /usr/bin/jq -er .envelope.session_id "$atlas_reserva")
atlas_runtime_config=/opt/atlas-tfg/etc/interactive-runtime.json
printf '%s %s\n' "$atlas_session" "$atlas_operation_sha"
```

La comprobación del runner es `status` sobre la sesión y la huella
devuelta. El estado esperado antes del despacho es `PENDING`. El
publicador actual termina después de registrar montaje y ticket. Para
revertir una reserva, el emisor concilia primero cualquier consumo y
archiva sus objetos del registro conforme al manifiesto de intervención.
Una cancelación del supervisor requiere una invocación propia activa.
Para recuperar el 8080 tras un corte se usa el `rollback` documentado.
[Consulta desde el runner](#sonda-del-despacho-instalado-con-reserva-intacta) ·
[Corte y reversión del 8080](#ocho-consultas-humanas-y-corte-local).

El observador continúa con su unidad de custodia. La acción personal
es seguir el bloque de autenticación y cuota cuando estén montados el
namespace, el resolver y la política aprobados. El preflight de egreso
comprueba el contexto real de UID 995 y sus destinos controlados. La
reversión de red pertenece al aprovisionador que entrega esas reglas.
[Egreso efectivo](#entrega-sellada-para-revisión-de-red) ·
[Inicio de sesión y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

## Instalación acotada del supervisor operativo

Se preparó el paquete local `atlas-supervisor-operativo.tar.gz`. Incluye
225 fuentes, la unidad de `atlas-tfg-supervisor.service`, un intérprete
anclado a `/usr/bin/python3.12` y 22 distribuciones verificadas. El manifiesto
enumera 2.027 archivos con sus huellas. El instalador deriva la configuración
operativa de los recibos de custodia y la configuración efectiva del lanzador.
Conserva el mismo inode de StageLease y habilita los intermediarios Unix.
El supervisor usa un socket propio en
`/srv/atlas-tfg/supervisor-ipc/supervisor-operational.sock` y la unidad conserva
red privada, control Unix y denegaciones efectivas en `ExecStartPre`.
La resolución de StageLease usa la ruta de custodia autorizada dentro del
montaje. El supervisor puede arrancar sin acceso a Git ni al checkout bajo
`ProtectHome=tmpfs`.

La prueba previa validó los imports, la unidad renderizada y la sonda de
cero inferencias `PENDING → PREFLIGHT_OK → PENDING` en un árbol temporal.
La instalación efectiva requiere autenticación local. El diario raíz queda
en `/var/lib/atlas-tfg-supervisor-operational-install/journal.json` y contiene
el manifiesto de destinos, la huella de la unidad anterior, el inode de
StageLease y la sonda propia de aceptación. El lanzador CT2L y el observador
quedan en sus configuraciones instaladas durante esta intervención.
Paquete (evidencia local) ·
Inventario (evidencia local) ·
Huellas (evidencia local) ·
Ensayo temporal (evidencia local).

Ejecutar en la PGX desde la raíz del proyecto. `install` escribe los
destinos y verifica su configuración con el UID operativo. La única
acción que recarga y arranca la unidad es `activate`, que vuelve a
verificar el manifiesto y el diario. Tras el arranque, la sonda se
comprueba con el UID de `atlas-runner` y su recibo queda en `preflight.json`
junto al diario. Su permiso caduca 24 horas después de materializarlo.

```bash
cd $TFG_ROOT
atlas_dir=.runtime/mvp-general-development/cierre-funcional-1209
atlas_installer=fases/04_integracion_ia/Infraestructura/instalar_supervisor_operativo.py
atlas_sha=ed8f3fc47708ff25e28e2fc29f63fb30702ce31df1bb9581f364f7d58d14e1f3
atlas_installer_sha=9ba6a09fff4908c1296f0a6dfa647a9624e73eba2b9e9eb53d4896a18454700d
printf '%s  %s\n' "$atlas_installer_sha" "$atlas_installer" |
  sha256sum --strict -c - &&
sha256sum --strict -c "$atlas_dir/SHA256SUMS-atlas" &&
  sudo /usr/bin/python3 -IB "$atlas_installer" install \
    --archive "$atlas_dir/atlas-supervisor-operativo.tar.gz" --sha256 "$atlas_sha"
```

Con `ATLAS_SUPERVISOR_INSTALL_VERIFIED` y la sonda todavía vigente:

```bash
sudo /usr/bin/python3 -IB "$atlas_installer" activate
```

Para revertir la instalación, con StageLease libre:

```bash
sudo /usr/bin/python3 -IB "$atlas_installer" rollback
```

La reversión coteja los destinos, recupera la unidad de custodia y archiva
el release y sus recibos. El publicador firmado está incluido como
`scripts/pgx_publish_reserved_operation.py`. Cada inferencia protegida
requiere su propia reserva derivada y el montaje coincidente. La sonda
estática de instalación se materializa con un manifiesto propio de cero
inferencias. Los permisos de inferencia, el cotejo del selector con galería
real y las ocho variantes se comprueban después de la sonda instalada.
[Publicación de reservas](#activación-y-comprobación-del-primer-ticket-humano).

## Estado tras instalar el delta CT2L CPU

El titular confirmó los 384 objetos de staging, `DELTA_CHECKED`,
`PGX_LAUNCHER_CONFIG_OK` y la instalación de 13 destinos. La
lectura posterior cotejó once huellas legibles con el delta y con
el candidato de 484 rutas. `atlas-tfg-launcher.service` ejecuta
`/opt/atlas-tfg/releases/operational-v2/scripts/pgx_launcher_service_ct2l_cpu.py`
con `ct2l-cpu.conf`. Las cuatro unidades están activas, con supervisor y
observador en custodia. 8080 devuelve `ready` y `atlas_dispatch: null`.
Los directorios protegidos de operaciones y bindings están vacíos.
Lectura efectiva (evidencia local).

### Cotejo autenticado del diario y de la configuración

El titular ejecutó el cotejo y devolvió `installed_verified: 13` y
`PGX_LAUNCHER_CONFIG_OK`. Se registraron las huellas del manifiesto raíz
de staging y del diario de instalación. El delta CT2L CPU queda
verificado. La lectura posterior confirmó el supervisor y el observador
en custodia y la ausencia del release y la configuración del supervisor
operativo. La siguiente intervención es materializar esa entrega y
cotejar su diario antes de activar la unidad.
Recibo aportado por el titular (evidencia local).

Este es el comando de reproducción desde la raíz del proyecto. Lee los 13 destinos,
los originales conservados para reversión y la configuración efectiva
comparada con staging. Ejecuta `--check-config` sobre el lanzador
instalado. Debe devolver `installed_verified: 13` y
`PGX_LAUNCHER_CONFIG_OK`. Es de solo lectura y carece de reversión.

```bash
atlas_readback=.runtime/mvp-general-development/cierre-sin-gb10-1209/atlas/cotejar-delta-instalado.py
printf '%s  %s\n' 581a1d638b5d662be48ed5ca4b7cd94d511d9aab202949b4c18e324406d5cf14 "$atlas_readback" |
  /usr/bin/sha256sum --strict -c - &&
  sudo /usr/bin/python3 -IB - < "$atlas_readback"
```

### Supervisor, publicador y sonda sin inferencias

El binario de `ExecStartPre` ya tiene una copia raíz en
`/opt/atlas-tfg/releases/operational-v2/scripts/pgx_probe_operational_channels.py`.
Su SHA-256 `74213359a65a4db0acd835b80d944c4bcd2deaa438496eba30a51a6053d0ff6e`
coincide con la del candidato. La unidad operativa espera esa misma
fuente bajo `operational-control`, raíz aún ausente. El intérprete
y la clausura de 21 distribuciones ya pasaron el cotejo local. La
entrega operativa debe ligar las fuentes sucesoras del supervisor,
adaptadores y publicador al entorno reproducido, configurar el recibo
de custodia, las rutas de los dos intermediarios y StageLease, y
preservar las restricciones de la unidad. Las huellas del delta
activo no dependen de la nueva corrección de admisión del extractor.
Manifiesto del entorno (evidencia local) ·
[Unidad candidata](../fases/04_integracion_ia/Infraestructura/atlas-tfg-supervisor-operational.service).

La lectura al recuperar GB10 confirmó la huella de `ExecStartPre` en
`operational-v2`, la ausencia de `operational-control` y las unidades vivas
en custodia. El primer traslado corresponde al aprovisionamiento autorizado
del supervisor y su diario. El contenido de la entrega debe incorporar la
corrección de `scripts/f53_independent_runtime.py` probada en H28. El montaje
textual valida el sello de su entorno sin cargar módulos del selector.
Readback (evidencia local) ·
Regresión en el candidato (evidencia local).

La lectura del host en la sesión posterior confirmó que faltan ambos
destinos. El staging de 384 objetos corresponde a la intervención del
lanzador y el manifiesto de 1.770 archivos acredita las dependencias de
Python. Queda por localizar la entrega autorizada que fija el instalador,
las huellas de ambos destinos y el diario de reversión del supervisor.
El titular puede cotejar el estado sin intervenir sobre el servicio.

```bash
sudo /usr/bin/stat -c '%U:%G %a %n' -- \
  /opt/atlas-tfg/releases/operational-control/venv/bin/python \
  /opt/atlas-tfg/etc/supervisor-operational.json
/usr/bin/systemctl show atlas-tfg-supervisor.service -p ActiveState -p ExecStart
curl -fsS --noproxy '*' --max-time 10 http://127.0.0.1:8080/api/v1/health/ready |
  /usr/bin/jq '{status, atlas_dispatch}'
```

Tras materializar y cotejar el manifiesto raíz del supervisor con su diario,
la activación de la unidad se comprueba así. Se sustituye únicamente la
unidad propia de supervisor. El observador conserva su perfil de custodia.
El proceso de arranque ejecuta las denegaciones de `ExecStartPre`.

```bash
sudo /usr/bin/test -x /opt/atlas-tfg/releases/operational-control/venv/bin/python &&
sudo /usr/bin/test -r /opt/atlas-tfg/etc/supervisor-operational.json &&
sudo /usr/bin/systemd-analyze verify /etc/systemd/system/atlas-tfg-supervisor.service &&
sudo /usr/bin/systemctl daemon-reload &&
sudo /usr/bin/systemctl restart atlas-tfg-supervisor.service &&
/usr/bin/systemctl show atlas-tfg-supervisor.service -p ActiveState -p ExecStartPre -p ExecStart &&
sudo /usr/bin/journalctl --unit=atlas-tfg-supervisor.service --lines=20 --no-pager
```

El resultado esperado incluye el ejecutable de `operational-control`,
UID 1000, capacidades a cero y denegaciones efectivas. Para revertir el
arranque, restaurar la unidad de custodia desde su copia autenticada en el
diario de esa intervención y ejecutar `sudo systemctl daemon-reload` y
`sudo systemctl restart atlas-tfg-supervisor.service`. Cotejar
`--custody-only`, las cuatro unidades activas y 8080 `ready`.

El primer ticket debe corresponder a una sonda propia de aceptación, sin
backend pendiente, fuera de las sesiones de evaluación, con vigencia y
montaje acreditados. El perfil estático `custody-probe` exige una entrada
vigente en el registro estático raíz y un montaje `devices: []`. Su
`preflight` valida el plan y devuelve `models: 0`. El publicador derivado
tramita etapas nativas de la reserva autorizada. Mantener el ticket de
la sonda separado de los tickets de inferencia. Tras publicar por el
mecanismo que corresponda, el runner usa exclusivamente `status`,
`preflight` y `status`, con igualdad del recibo final y el original.
El retiro de un ticket pendiente corresponde al emisor. La operación
debe conservarse en `PENDING` si la sonda se realiza.
[Publicador y activación](#activación-y-comprobación-del-primer-ticket-humano) ·
[Comando de comprobación del runner](#sonda-del-despacho-instalado-con-reserva-intacta).

## Lectura efectiva y nuevo cierre del 9 de diciembre

Esta sección conserva el cotejo anterior a la instalación del delta.

El directorio `/var/lib/atlas-tfg-staging-pr1-v3-20261209` existe con
propiedad `root:root` y modo `0700`. La cuenta de trabajo requiere
autenticación para leer el manifiesto. El supervisor y el observador
siguen activos en custodia. El lanzador operativo de base carece del
fragmento CT2L CPU. Chromium comprobó el 8080 servido a 1.440 y
390 px, MapLibre y dos respuestas HTTP 200. La lectura no observó
perfiles protegidos ni hizo escrituras.
Recibo del navegador (evidencia local).

El cotejo independiente del sucesor de 277 rutas localizó 23
objetos de staging con bytes distintos, ligados a 15 fuentes, y
cuatro altas fuera de aquel inventario. Los 30 módulos importados
por la sonda de configuración, el lanzador combinado y el
fragmento CT2L conservan sus bytes entre esas revisiones. Frente
a la base viva, diez archivos de esa clausura requieren su propio
cotejo y sustitución con diario. Si cambia el bootstrap instalado,
su SHA-256 en la configuración debe acompañar el cambio.
Delta completo (evidencia local) ·
Cotejo frente a la base viva (evidencia local).

### Resultado aportado por el titular

La lectura administrativa confirmó `STAGED_FOR_VALIDATION`, la base
`76a29c0`, los 384 objetos y las 16 diferencias históricas. La huella
de la configuración en staging es
`7fd53e659491aafb7ec458c119114c458ac972d84fb48faabc2dbc6ffbd91048`.
La huella del parche coincide con la del inventario de staging. Los
30 módulos del cierre del lanzador siguen cotejados con el candidato
local de cierre.
Recibo del titular (evidencia local).

El titular completó la intervención y registró el fragmento efectivo
con la salud de 8080. Para el estado actual se usa el
[cotejo del diario y la configuración](#cotejo-autenticado-del-diario-y-de-la-configuración).

### Comprobación administrativa de solo lectura

Desde la raíz del proyecto, ejecutar el cotejo de los 384 objetos
a partir del manifiesto raíz y el `--check-config` de staging.

```bash
atlas_cotejo=.runtime/mvp-general-development/cierre-operativo-1209/atlas/cotejar-root.sh
printf '%s  %s
' 4641629e462e1254dfb8345e0df29e5433772b4ad5d0e6a312f211b5245237a3 "$atlas_cotejo" |
  /usr/bin/sha256sum --strict -c - &&
  /usr/bin/bash "$atlas_cotejo"
```

El comando resume el estado del manifiesto, su huella y la salida
de la sonda. No necesita reversión. La activación posterior exige
el inventario operativo, el diario de reversión y el permiso con
la operación propia y su caducidad.

La [unidad operativa de fase 4](../fases/04_integracion_ia/Infraestructura/atlas-tfg-supervisor-operational.service)
se renderizó con la raíz StageLease instalada y pasó el cotejo de
systemd. El archivo de `ExecStartPre` está en la base operativa y
requiere instalar la copia verificada en `operational-control`.
La comprobación de denegaciones corre dentro de la unidad con UID
1000. El arranque del supervisor necesita un entorno Python aislado
bajo la entrega operativa. El Python del sistema carece de FastAPI,
Shapely y NumPy. El registro derivado protegido sigue sin una
reserva vigente de aceptación. Para el observador siguen pendientes
el namespace, el resolutor, los destinos de las sondas de red y
la comprobación de autenticación y cuota desde su UID.
[Preparación de servicios](#activación-y-comprobación-del-primer-ticket-humano) ·
[Red y reversión](#entrega-para-la-intervención-del-4-de-diciembre).

### Delta CT2L CPU del lanzador

El delta de 13 destinos reutiliza el lanzador y el fragmento ya
cotejados. El instalador comprueba el staging raíz, los hashes
vivos, el registro derivado vacío y StageLease libre. Después
guarda un diario, aplica solo esos 13 destinos, ejecuta
`--check-config` con los bytes instalados y reinicia el lanzador y
el inventario. El modo `check` solo hace lecturas y toma brevemente
el bloqueo. La prueba de aplicación y reversión se ejecutó en un
árbol temporal. La instalación efectiva requiere el manifiesto raíz
confirmado y la autenticación local.

```bash
atlas_delta=.runtime/mvp-general-development/cierre-operativo-1209/atlas/delta-ct2l-administrativo.py
printf '%s  %s\n' ae7f971645ab5a2d6c9e688b290088b8bd3f76cd64dac1fd8bc84fe2f1901c79 "$atlas_delta" |
  /usr/bin/sha256sum --strict -c - &&
  sudo /usr/bin/python3 -IB "$atlas_delta" check
```

Con el cotejo raíz, la huella y `DELTA_CHECKED` acreditados,
`sudo /usr/bin/python3 -IB "$atlas_delta" install` aplica el delta.
`sudo /usr/bin/python3 -IB "$atlas_delta" rollback` restaura
la base desde `/var/lib/atlas-tfg-delta-ct2l-pr1-20261209/journal.json`.
La activación del supervisor operativo y la reserva propia siguen los
pasos posteriores del runbook.

Se reunió un entorno CPU de 21 distribuciones con 1.770
archivos verificados. El cierre de imports incluye supervisor,
adaptadores Qwen, CT2L, DialogueVPR, F5.3 y VLM, y validadores
del backend. El servicio instalado requiere materializar esta
clausura y fijar sus montajes de solo lectura vinculados a los
planes operativos. Manifiesto de dependencias (evidencia local) ·
Comprobación de imports (evidencia local).

## Staging del candidato verificado del 9 de diciembre

Ejecutar como `dataai` en la terminal de `dataai-pgx`. El comando
materializa el staging del candidato v3 en
`/var/lib/atlas-tfg-staging-pr1-v3-20261209`. El manifiesto de
staging raíz queda en `manifest-root.json` dentro del directorio.
La base de trabajo es el candidato de 272 rutas con parche
`c0cdb8e12cc37bc63425c90ef9e77f22c5eae614031876e34550170c9ec66558`.
Cotejo de las 16 huellas completas (evidencia local).

```bash
cd $TFG_ROOT
atlas_script=.runtime/mvp-general-development/auditoria-pr1-1209/materializar-staging-atlas.sh
printf '%s  %s\n' ec72bed5d92fa4f8ba3d4580da0ec05a7dd15d15897329e5805f7dcedaaacc08 "$atlas_script" |
  /usr/bin/sha256sum --strict -c - &&
  sudo -v &&
  /usr/bin/bash "$atlas_script"
```

`sudo -v` autentica la sesión local. El script comprueba la huella
del inventario de entrada y de cada archivo leído, vuelve a leer las
copias raíz y genera un manifiesto con origen, destino provisional,
modo y huella. Prepara una copia de la configuración del lanzador con
los dos perfiles de refinamiento. El último comando verifica esa copia
con el lanzador combinado en `--check-config`. La salida esperada es
`STAGED_FOR_VALIDATION`, `root:root 700` para el directorio,
`root:root 600` para el manifiesto y `PGX_LAUNCHER_CONFIG_OK`.
Queda preparado para validar la operación futura. Los servicios y
sus archivos instalados quedan fuera de esta intervención.
Script inspeccionable (evidencia local).

La reversión retira el directorio provisional de su ruta de trabajo y
conserva el manifiesto bajo otro nombre, sin reiniciar servicios.

```bash
atlas_staging=/var/lib/atlas-tfg-staging-pr1-v3-20261209
sudo /usr/bin/mv -nT -- "$atlas_staging" "$atlas_staging.retirado.$(/usr/bin/date -u +%Y%m%dT%H%M%SZ)"
```

Para el cambio efectivo, el lanzador combinado tiene huella
`3856abeae71f0e26d3c057951fdc1e07fb2acecbc68929035ceff821b196774f`.
El fragmento `ct2l-cpu.conf` tiene huella
`f4e42afefb53bfe9ab404686a194722e30618dd9789a62ca447db9464b8d71c0`.
La instalación conjunta exige cotejar también las dependencias del
intermediario. La clase `OperationalRegistry` instalada en la base
carece del parámetro `refinement_profiles` que usa el lanzador combinado.
La unidad de custodia del supervisor ejecuta un `ExecStartPre` que
abre Docker y los sockets generales del gestor de usuario. Para el
modo operativo debe instalarse un fragmento que garantice las
denegaciones desde la propia unidad. El diario debe guardar la
configuración, los módulos y los fragmentos previos antes de
sustituirlos. La reversión restaura esos objetos, recarga systemd y
coteja las unidades de custodia y la salud de 8080.
[Alcance de instalación y reversión](#alcance-administrativo-y-reversión-que-deben-sellarse).

El publicador operativo toma la reserva y el montaje de un
`DerivedLedger` vigente. Los permisos estáticos de custodia encontrados
caducaron el 2 de diciembre y los directorios instalados de operaciones
y bindings estaban vacíos. El nuevo manifiesto de staging registra
archivos. La publicación del ticket requiere el permiso del plan, el
manifiesto de reserva raíz y su autoridad verificada. La modalidad
`custody-probe` pertenece al registro estático y el publicador derivado
tramita etapas nativas. Una vez instalado el fragmento protegido y
publicado el ticket de sonda, ejecutar como `atlas-runner` las tres
lecturas del mismo ticket. El criterio es `PENDING`, `PREFLIGHT_OK`,
`PENDING`, con igualdad del recibo de estado antes y después.
[Publicación del ticket](#activación-y-comprobación-del-primer-ticket-humano) ·
[Comando de comprobación del runner](#sonda-del-despacho-instalado-con-reserva-intacta).

## Reanudación del carril humano

La revisión del 8 de diciembre a las 23:40 CET confirmó los cuatro
servicios activos y el puerto 8080 en `ready` con origen `supervised`.
El lanzador ejecuta `operational-v2` sin el fragmento CT2L CPU.
El supervisor y el observador siguen en custodia. Coincidieron la
huella del lanzador instalado, las dos del delta CT2L y las 65 del
candidato administrativo local. La autorización del titular consta en
el encargo. `sudo -n -l` requiere contraseña y el primer paso sigue
siendo aportar el manifiesto raíz y el staging custodiado por root.
Recibo y próximo paso (evidencia local).

El cotejo de las huellas previstas tras ambos deltas de staging
encontró 50 rutas coincidentes y 15 divergentes respecto al árbol
de trabajo de las 23:45. Entre ellas están el controlador, la
admisión de DialogueVPR y el worker de VLM. El manifiesto de
intervención debe ligar las fuentes, los bindings y la versión
de DialogueVPR que se usarán en la aceptación, además de las
huellas de la interfaz y del gestor de corte.
Comparación de fuentes y huellas de publicación (evidencia local).

El cotejo del lanzador conjunto sobre la revisión ensayada del 9 de
diciembre verificó 280 fuentes principales, siete del complemento y la
misma build ordinaria de Chromium. El inventario histórico presenta
16 divergencias. El léxico cartográfico añadido al cotejo y las
huellas nuevas del comparador y del normalizador deben quedar ligados
al manifiesto raíz junto con el destino del lanzador y el fragmento
`ExecStart`. El cotejo aplicó el parche al índice privado y reprodujo
las sondas de configuración con datos de prueba.
Cotejo actualizado de staging (evidencia local).

Chromium recuperó H28 E3 desde el cierre ordinario publicado.
En escritorio y móvil mostró las tres respuestas, los cuatro
rankings y el Top-10 final, que coincide con E3. La interfaz indicó
que OSM y VLM conservaron el orden por falta de evidencia suficiente.
El replay usó el build ensayado, MapLibre 2D y 3D y un socket Unix
privado. Registró cero solicitudes POST y retiró navegador y proxy.
Chromium con H28 (evidencia local).

La candidata ordinaria incluye la recuperación del borrador de respuesta
al recargar el enlace de la misma sesión y ronda. Chromium reprodujo la
pérdida del borrador en la build anterior y su recuperación en escritorio
y móvil, sin trasladar el texto entre sesiones o rondas.
La build se preparó junto al Nginx del corte. Chromium reprodujo H33 en un
proxy aislado. Recuperó SSE, tres turnos y el Top-10 final, y mostró
MapLibre 2D y 3D a 1.440 y 390 píxeles. La prueba hizo cero POST.
El modo `verify-protected-variants` coteja el mismo perfil y los mismos
recibos que comprueba `publish`, con solicitudes de solo lectura.
En la prueba sintética detectó la falta de un recibo en V08 y una
versión discrepante de DialogueVPR. La aceptación instalada sigue
en 0/8.
Candidato y huellas (evidencia local) ·
Recuperación del borrador (evidencia local) ·
Chromium con H33 (evidencia local) ·
Prueba por socket Unix (evidencia local).

La lectura de las 19:53 CET del 8 de diciembre confirmó `ready`
en 8080 con origen `supervised`. La respuesta carecía del campo
`atlas_dispatch` y la aceptación protegida seguía en 0/8. Se
cotejaron las dos huellas locales del delta CT2L. La intervención
empieza con la ruta absoluta de staging custodiada por root y
el manifiesto administrativo de la reserva. Después se cotejan
el delta y `ExecStart`, se activan supervisor y publicador y se
obtiene `PREFLIGHT_OK` sobre la reserva `PENDING`. El corte
reversible requiere la calificación instalada de F5.3 y VLM y
ocho sesiones nuevas protegidas. La instalación del observador
requiere su propia identidad, namespace, DNS, egreso, autenticación
y cuota.
Lectura operativa y huellas del delta (evidencia local).

La revisión local de la interfaz agrupa las transiciones SSE y
reanuda la lectura si la respuesta del API queda por detrás del
evento. Chromium recibió las revisiones 28–30 de H33, comprobó
que el API devolvía transitoriamente la revisión 27 y reconectó
desde esa revisión hasta cargar la 30. El Top-10 final y MapLibre
2D y 3D se comprobaron a 1.440 y 390 píxeles. Otra reproducción
interceptó las ocho variantes en ambos tamaños y mostró el
ranking técnico conservado de H26 al detenerse. Las pruebas
usaron una interfaz local aislada y solicitudes interceptadas.
SSE y Top-10 en Chromium (evidencia local) ·
Secuencia de revisiones (evidencia local) ·
Controles V01–V08 y cierre técnico (evidencia local).

Tras la readmisión de H26, la reproducción privada comprobó
el Top-10 técnico de E2 y el mensaje de recuperación agotada
en ambos tamaños. El botón de observaciones abrió una nueva
descripción con el literal inicial en el campo enfocado. La
prueba cerró con cero solicitudes POST.
Cierre E2 y borrador de observaciones (evidencia local).

La lectura de las 15:14 CET del 8 de diciembre cotejó las dos huellas
locales del delta CT2L. 8080 respondió `ready` y mantuvo
`atlas_dispatch` nulo. La base instalada sigue requiriendo el staging
absoluto y el manifiesto raíz aprobados para instalar el delta y
activar el supervisor y el publicador. El observador conserva
pendientes namespace, DNS, egreso, identidad y cuota.
Recibo de lectura (evidencia local).

La lectura de las 18:24 CET confirmó que 8080 respondía
`ready` con `atlas_dispatch` nulo y la aceptación protegida
seguía en 0/8. Chromium privado cotejó H33, incluidos los
seis cambios de posición del Top-10 visual, con SSE y MapLibre
2D y 3D en 1.440 y 390 píxeles.
Lectura de 8080 (evidencia local) ·
Reproducción privada de H33 (evidencia local).

A las 19:05 CET la API de 8080 seguía en `ready` con origen
`supervised`. La respuesta de salud y la de ajustes carecían del campo
`atlas_dispatch`. El lanzador conservó su `ExecStart` y tanto el
supervisor como el observador seguían en custodia. La lectura volvió a
cotejar las dos huellas del delta y registró la aceptación protegida
en 0/8.
Recepción operativa al cierre (evidencia local).

La siguiente intervención empieza cuando el titular o la
administración entreguen la ruta absoluta del staging ya custodiado
por root y el manifiesto raíz aprobado que vincula la reserva.
Los archivos que se cotejan son `pgx_launcher_service.py` y
`ct2l-cpu.conf` del delta existente. Se mantiene la secuencia de
la tabla, incluido `PREFLIGHT_OK` sobre una reserva `PENDING`
antes de las inferencias. El carril del observador sigue su entrega
de namespace, DNS, egreso, autenticación personal y cuota.
Cotejo local del delta y estado de los servicios (evidencia local) ·
[Entrega del observador](#actuación-para-el-observador-y-el-factorial).

La lectura del 8 de diciembre a las 02:05 CET confirmó el mismo
`ExecStart` de base en `operational-v2`, supervisor y observador en
`--custody-only`, y 8080 en `ready` con `atlas_dispatch` nulo. La
cuenta de trabajo sigue solicitando contraseña de sudo. Queda por
recibir la ruta absoluta de staging y el manifiesto raíz aprobado.
La tabla de intervención y sus verificaciones se aplican tras
esa recepción.
Lectura del host (evidencia local).

El cotejo de las 17:45 CET del 7 de diciembre confirmó `ready` en 8080,
`atlas_dispatch: null`, las cuatro unidades activas y el requisito
de contraseña de sudo. El prefijo operativo y las tres rutas de red
del observador seguían ausentes. La siguiente entrada es la ruta
absoluta de staging consignada en el manifiesto raíz aprobado.
Recibo de lectura (evidencia local).

El cotejo del 7 de diciembre confirmó las cuatro unidades activas,
el lanzador en `operational-v2` y el supervisor y el observador en
custodia. Las dos huellas del delta CT2L coinciden con la copia local.
La salud de 8080 devolvió `ready` y los ajustes devolvieron
`atlas_dispatch: null`. La cuenta necesita contraseña de sudo y
`/opt/atlas-tfg/releases/operational-control` sigue ausente. El
manifiesto del administrador debe aportar la ruta absoluta de staging
y el manifiesto raíz de la reserva de aceptación. Tras esas entregas,
los bloques siguientes se ejecutan en el orden de la tabla.
Lectura de unidades, rutas y 8080 (evidencia local) ·
Verificación del delta local (evidencia local).

El recibo de las 21:57:56 CET del 6 de diciembre acreditó la base
`operational-v2`, supervisor y observador en custodia, y 8080 `ready`.
En la reanudación a las 22:02, `sudo -n -l` exigió contraseña, y el
prefijo `/opt/atlas-tfg/releases/operational-control` y el socket del
publicador seguían ausentes. La intervención empieza con la ruta
absoluta de staging que identifique el manifiesto administrativo.
Recibo de custodia (evidencia local).

| Orden | Responsable y ejecución | Recibo esperado y reversión |
|---|---|---|
| 1. Staging | Administración local. Leer la ruta aprobada e inspeccionar dueños y permisos con el bloque siguiente. | Directorio absoluto custodiado por root. |
| 2. Huellas CT2L | Verificar las dos sumas con el mismo bloque. | Dos líneas `OK`. |
| 3. Delta CT2L | [Instalar el script CPU y el fragmento](#comprobación-previa-y-aplicación-del-delta-ct2l-cpu). | El script de base queda disponible para revertir. |
| 4. ExecStart | Ejecutar el cotejo del `ExecStart` al final del mismo bloque. | Lanzador activo, fragmento y script CPU efectivos. |
| 5. Supervisor y publicador | [Preparar telemetría](#aplicación-de-la-telemetría-en-staging), [admisión](#admisión-y-reintentos-en-staging) y [activar supervisor e inventario](#activación-y-comprobación-del-primer-ticket-humano). El publicador es puntual y se ejecuta como root. | Supervisor operativo, observador en custodia y `published: true`. |
| 6. Preflight | Runner aprobado. [Sondear la misma operación antes y después](#sonda-del-despacho-instalado-con-reserva-intacta). | `PREFLIGHT_OK`, reserva `PENDING` y cero inferencias. |
| 7. F5.3 y VLM | [Preparar y calificar cada perfil](#reserva-protegida-candidata-para-los-refinamientos) desde el supervisor instalado. | Preflight, terminal, liberación y proyección de `f53-extraction` y `vlm-batch`. |
| 8. Ocho consultas humanas | [Arrancar V01–V08 una por una](#ocho-consultas-humanas-y-corte-local) por el socket y responder como testigo cuando proceda. | Ocho Top-10 nuevos con sus recibos. |
| 9. 8080 | [Validar y publicar reversiblemente](#ocho-consultas-humanas-y-corte-local) tras el cotejo en Chromium. | Proxy híbrido en `127.0.0.1:8080`, salud y reversión. |

Ejecutar el cotejo de staging antes de instalar el delta. La variable
debe provenir del manifiesto administrativo y señalar el directorio que
contiene los dos archivos. El estado esperado es propietario root, acceso
de escritura exclusivo de root y ambas sumas correctas.

```bash
set -euo pipefail
cd $TFG_ROOT
read -r -p 'Ruta absoluta del staging CT2L en el manifiesto aprobado: ' atlas_approved_release
: "${atlas_approved_release:?Directorio raíz consignado en el manifiesto aprobado}"
[[ "$atlas_approved_release" = /* ]]
sudo /usr/bin/test -d "$atlas_approved_release"
sudo /usr/bin/namei -l -- "$atlas_approved_release/pgx_launcher_service.py" "$atlas_approved_release/ct2l-cpu.conf"
sudo /usr/bin/stat -c '%U:%G %a %n' -- "$atlas_approved_release" \
  "$atlas_approved_release/pgx_launcher_service.py" "$atlas_approved_release/ct2l-cpu.conf"
printf '%s  %s\n' \
  976e5862fba8e36b0d33e992329ce50f089bf8c09b1b044d9311e983498a27fb "$atlas_approved_release/pgx_launcher_service.py" \
  f4e42afefb53bfe9ab404686a194722e30618dd9789a62ca447db9464b8d71c0 "$atlas_approved_release/ct2l-cpu.conf" |
  sudo /usr/bin/sha256sum --strict -c -
```

Las ocho sesiones están propuestas. Cada operación nativa requiere
un ticket propio. Una petición pendiente conserva su identidad en el
checkpoint del backend. La red, la credencial personal y la cuota
se tramitan para el [carril del observador](#actuación-para-el-observador-y-el-factorial).

### Ocho consultas humanas y corte local

Fijar `atlas_hybrid_socket_dir` al directorio con el `api.sock` del
backend privado aprobado. El manifiesto de aceptación conserva el orden,
el UUID y la huella de cada literal. Arrancar primero V01 y repetir el
bloque con V02 a V08 tras cotejar y cerrar cada sesión anterior.

Fijar `ATLAS_HYBRID_DQ_POLICY` a la versión que acredite el manifiesto
aprobado. La prueba anterior corresponde a
`dq-physical-contrast-bounded-v2`. La flexible requiere el controlador
y el worker cualificados, sus huellas en el manifiesto y las revisiones
de preguntas trazables durante la aceptación.

```bash
set -euo pipefail
: "${atlas_hybrid_socket_dir:?Directorio aprobado con api.sock}"
: "${ATLAS_HYBRID_DQ_POLICY:?Versión de DialogueVPR del manifiesto aprobado}"
export ATLAS_HYBRID_DQ_POLICY
atlas_acceptance="$PWD/.runtime/mvp-general-development/cierre-1206-2100/aceptacion-humana-propuesta"
atlas_acceptance_manifest="$atlas_acceptance/alcance-propuesto.json"
read -r -p 'Variante que se va a abrir, V01 a V08: ' atlas_variant
atlas_row=$(jq -ce --arg variant "$atlas_variant" '.slots[] | select(.variant == $variant)' "$atlas_acceptance_manifest")
atlas_session=$(jq -er '.id' <<< "$atlas_row")
atlas_description="$atlas_acceptance/$(jq -er '.description_file' <<< "$atlas_row")"
python3 -IB - "$atlas_description" "$(jq -er '.description_sha256' <<< "$atlas_row")" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

literal = Path(sys.argv[1]).read_bytes()
if not literal.endswith(b'\n') or sha256(literal[:-1]).hexdigest() != sys.argv[2]:
    raise SystemExit("El literal de aceptación difiere del manifiesto")
PY
curl -fsS --noproxy '*' --max-time 10 --unix-socket "$atlas_hybrid_socket_dir/api.sock" \
  http://localhost/api/v1/dialogue/settings |
  jq -e --arg dq_policy "$ATLAS_HYBRID_DQ_POLICY" '
    .available and .source == "supervised" and .interactive_available
    and .profile.retrieval == "CrossText2Loc/CPU/FP32/direct_mmap_text"
    and .profile.atlas_dispatch_stages == ["osm", "question", "retrieval", "text", "vlm"]
    and .profile.dq_recovery_policy == $dq_policy
    and .profile.vlm_max_views == 4' >/dev/null
./scripts/cutover_mvp_hybrid_8080.sh start-variant \
  "$atlas_hybrid_socket_dir" "$atlas_variant" "$atlas_session" "$atlas_description"
```

En V05–V08, el operador actúa como testigo mediante el formulario.
El endpoint admite el mismo envío desde el socket. Esperar
`awaiting_answer` y usar el número de la pregunta y la respuesta literal
verificada de esa sesión.

```bash
curl -fsS --noproxy '*' --max-time 10 --unix-socket "$atlas_hybrid_socket_dir/api.sock" \
  "http://localhost/api/v1/dialogue/sessions/$atlas_session" |
  jq '{status, round, stop_code, turn: (.turns[-1] // null)}'
read -r -p 'Número de la pregunta publicada, de 1 a 3: ' atlas_round
[[ "$atlas_round" =~ ^[123]$ ]]
read -r -p 'Respuesta literal del testigo: ' atlas_answer
jq -cn --argjson round "$atlas_round" --arg answer "$atlas_answer" '{round:$round,answer:$answer}' |
  curl -fsS --noproxy '*' --max-time 10 --unix-socket "$atlas_hybrid_socket_dir/api.sock" \
    -H 'Content-Type: application/json' --data-binary @- \
    "http://localhost/api/v1/dialogue/sessions/$atlas_session/answers"
```

Cerrar las ocho sesiones antes del informe privado. `verify-proxy`
comprueba HTML, salud y replay SSE a través del Nginx candidato con
un puerto efímero. Mantiene el proxy disponible para el comando que
se indique después de `--` y expone allí su URL como `MVP_BASE_URL`.
Con la misma build y socket, verificar en Chromium el formulario, la
recuperación, el Top-10 y MapLibre en escritorio y móvil antes de
ejecutar el segundo bloque. El proxy temporal se retira al terminar.
[Criterio Chromium](MVP_PGX_DEPLOYMENT.md#candidata-del-6-de-diciembre).

La calificación protegida del VLM precede a la matriz. Dentro de las
ocho variantes debe quedar al menos un terminal VLM real y liberado
por Atlas. El cierre sin modelo de una variante con VLM habilitado
se admite cuando faltan afirmaciones o vistas elegibles, la API
acredita cero inferencias de esa etapa y el orden del módulo anterior
se conserva exactamente. Se mantiene la comprobación de los demás
recibos de liberación y del Top-10 final.

Usar la ruta de build y la versión de DialogueVPR fijadas en el
manifiesto de aceptación. Esta ruta contiene la candidata que
superó las pruebas de recuperación del borrador y SSE.

```bash
export ATLAS_HYBRID_FRONTEND_DIR="$PWD/.runtime/mvp-general-development/reanudacion-1208-2338/atlas/frontend-candidato-recuperacion"
mapfile -t atlas_variants < <(jq -er '.slots[].id' "$atlas_acceptance_manifest")
test "${#atlas_variants[@]}" -eq 8
./scripts/cutover_mvp_hybrid_8080.sh report-variants "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
./scripts/cutover_mvp_hybrid_8080.sh verify-protected-variants "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
./scripts/cutover_mvp_hybrid_8080.sh verify-proxy "$atlas_hybrid_socket_dir" "${atlas_variants[7]}" -- \
  bash -ec '
    atlas_chrome_profile=$(mktemp -d --tmpdir atlas-chromium.XXXXXXXX)
    cleanup() { rm -rf -- "$atlas_chrome_profile"; }
    trap cleanup EXIT
    "${CHROME_PATH:-chromium}" --user-data-dir="$atlas_chrome_profile" \
      "$MVP_BASE_URL/?session=$1#dialogue"
  ' atlas-chromium "${atlas_variants[7]}"
```

```bash
./scripts/cutover_mvp_hybrid_8080.sh publish "$atlas_hybrid_socket_dir" "${atlas_variants[@]}"
curl -fsS --noproxy '*' --max-time 10 http://127.0.0.1:8080/api/v1/health/ready
curl -fsS --noproxy '*' --max-time 10 http://127.0.0.1:8080/api/v1/dialogue/settings |
  jq -e '.profile.atlas_dispatch_stages == ["osm", "question", "retrieval", "text", "vlm"]'
```

El corte cambia el contenedor que escucha en loopback y conserva su
predecesor. El gestor lo restaura al fallar el arranque o el cotejo
del perfil. La reversión explícita verifica la identidad del
contenedor previo y su salud antes de retirar el proxy candidato.

```bash
./scripts/cutover_mvp_hybrid_8080.sh rollback
curl -fsS --noproxy '*' --max-time 10 http://127.0.0.1:8080/api/v1/health/ready
```

Para revertir también la activación del supervisor, el emisor
concilia las operaciones activas y revoca las pendientes de esta
intervención. El administrador restaura las rutas, huellas, dueños
y modos del inventario y el supervisor según el diario aprobado.
Después vuelve a cargar sus unidades y comprueba la custodia.

```bash
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl restart atlas-tfg-container-inventory.service atlas-tfg-supervisor.service
/usr/bin/systemctl is-active atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
/usr/bin/systemctl show atlas-tfg-supervisor.service -P ExecStart | /usr/bin/grep -Fq -- --custody-only
/usr/bin/systemctl show atlas-tfg-observer.service -P ExecStart | /usr/bin/grep -Fq -- --custody-only
curl -fsS --noproxy '*' --max-time 10 http://127.0.0.1:8080/api/v1/health/ready
```

El delta CT2L tiene su propia reversión, con comprobación previa de
las dos altas y reactivación del `ExecStart` de base.
[Bloque de reversión del lanzador](#comprobación-previa-y-aplicación-del-delta-ct2l-cpu).

## Cotejo de lectura del 6 de diciembre de 2026

El lanzador ejecuta el script base de `operational-v2`. Coincidieron la
huella del script instalado, las dos huellas del delta y la del fragmento.
Las cuatro unidades estaban activas, StageLease libre y 8080 `ready`.
Supervisor y observador conservan `--custody-only`. Las tres rutas de red
del observador siguen pendientes. El primer cambio administrativo es el
delta CT2L CPU de la sección siguiente. Cotejo (evidencia local).

## Intervención pendiente tras la lectura de la tarde del 6 de diciembre

La base operativa sigue instalada. El cotejo local verificó las 65 huellas
del candidato de 64 activos y las dos del delta CT2L CPU. El lanzador sigue
usando el script base. Supervisor y observador están activos en custodia.
La publicación es una operación puntual del publicador protegido, ligada
a una reserva. Los endpoints de 8080 conservan el perfil de custodia.
Lectura de unidades (evidencia local) ·
Sumas del candidato (evidencia local).

### Actuación para respuestas humanas

El `check` del corte acreditó la identidad del contenedor de custodia
de 8080, su imagen y las huellas de la build candidata. El backend
declaró `atlas_dispatch: null`. El publicador operativo y las rutas de
red del observador estaban ausentes o inaccesibles desde UID 1000.
Lectura del segundo turno (evidencia local).

1. Aplicar el delta CT2L CPU desde el staging de root aprobado. Comprobar
   el `ExecStart` efectivo, `--check-config`, las dos huellas y el estado
   activo. El procedimiento restaura el fragmento original y el lanzador
   de base si el cotejo falla.
   [Comandos del delta y reversión](#comprobación-previa-y-aplicación-del-delta-ct2l-cpu).
2. Con los fragmentos sellados y la reserva propia de desarrollo aprobados,
   validar y activar el supervisor operativo y el canal de publicación.
   Incorporar el delta de telemetría al staging antes del arranque
   operativo conjunto del supervisor y el broker de contenedores.
   Incorporar el delta de admisión y reintentos, y cotejar la política
   de diálogo v2 entre el controlador y el montaje nativo.
   Conservar el observador en custodia. El operador necesita un ticket
   distinto para cada perfil solicitado. El comando de publicación registra
   un montaje y una operación del manifiesto.
   [Delta de telemetría](#aplicación-de-la-telemetría-en-staging) ·
   [Delta de admisión y reintentos](#admisión-y-reintentos-en-staging) ·
   [Preparación de servicios y publicación](#entrega-para-la-intervención-del-4-de-diciembre) ·
   [Comandos del titular](#punto-de-intervención-administrativa).
3. Ejecutar el preflight instalado desde el runner autorizado. Cotejar
   `PREFLIGHT_OK` y la reserva aún `PENDING`. El ticket de la sonda CPU
   acredita una vista sin nodos CUDA. Para comprobar un terminal y la
   retirada de su cgroup se utiliza la reserva de `custody-probe`.
   [Comando de preflight](#sonda-del-despacho-instalado-con-reserva-intacta).
4. Calificar los perfiles `f53-extraction` y `vlm-batch` con sus
   tickets de desarrollo y sus recibos de liberación. Validar las ocho
   combinaciones privadas del frontend con workers del entorno instalado.
   En caso de veto, conservar el terminal, sus recibos y el servicio de
   custodia. La reversión restaura los fragmentos desde el diario de la
   intervención y revoca sus permisos pendientes por el publicador.
   [Perfiles y criterio de corte](#despacho-del-frontend-con-respuestas-humanas) ·
   [Reversión por objeto](#activación-pendiente-de-atlas-y-reversión).

#### Activación y comprobación del primer ticket humano

Ejecutar tras aplicar el delta CT2L CPU, cotejar ambos deltas de
código en staging e instalar los destinos y fragmentos del manifiesto
aprobado del supervisor y el inventario con su diario. Fijar
`atlas_acceptance_reservation_config` a la ruta absoluta de la
reserva raíz de aceptación. El servicio de observador sigue en
custodia durante este carril.

```bash
set -euo pipefail
: "${atlas_acceptance_reservation_config:?Manifiesto raíz de la reserva de aceptación}"
atlas_control=/opt/atlas-tfg/releases/operational-control
sudo /usr/bin/test -r "$atlas_control/scripts/pgx_publish_reserved_operation.py"
sudo /usr/bin/systemd-analyze verify /etc/systemd/system/atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl restart atlas-tfg-container-inventory.service atlas-tfg-supervisor.service
/usr/bin/systemctl is-active atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
atlas_supervisor_exec=$(/usr/bin/systemctl show atlas-tfg-supervisor.service -P ExecStart)
printf '%s\n' "$atlas_supervisor_exec"
[[ "$atlas_supervisor_exec" = *"$atlas_control/scripts/pgx_supervisor_service.py"* ]]
[[ "$atlas_supervisor_exec" != *--custody-only* ]]
/usr/bin/systemctl show atlas-tfg-observer.service -P ExecStart | /usr/bin/grep -Fq -- --custody-only
atlas_session=$(sudo /usr/bin/jq -er '.envelope.session_id' "$atlas_acceptance_reservation_config")
atlas_operation_sha=$(
  sudo /usr/bin/python3 -IB "$atlas_control/scripts/pgx_publish_reserved_operation.py" \
    "$atlas_acceptance_reservation_config" |
    /usr/bin/jq -er 'select(.published == true) | .operation_sha256 | select(test("^[0-9a-f]{64}$"))'
)
printf '%s %s\n' "$atlas_session" "$atlas_operation_sha"
```

Para cada operación posterior de las ocho consultas, usar el mismo
comando del publicador con el manifiesto raíz individual emitido
para su `approval_scope`. La intervención de arranque del supervisor
y del inventario se ejecuta una sola vez.

La lectura de `ExecStart` del supervisor debe corresponder al fragmento
operativo aprobado y el publicador debe devolver `published: true` y la
huella del ticket. Usar esa huella en `atlas_operation_sha` y la sesión
del permiso en `atlas_session`. Ejecutar la sonda `PREFLIGHT_OK` como
runner con `atlas_runtime_config` y cotejar que el estado sigue
`PENDING`. La sonda lee la reserva publicada a través del socket del
supervisor operativo. Por esa dependencia se activan el supervisor y el
publicador antes de esta lectura. El ticket `custody-probe` acredita el
cierre real sin generación. Para F5.3 y VLM se requieren otras dos reservas y sus
propias liberaciones. La recepción de 8080 usa los ocho UUID nuevos del
manifiesto humano y coteja sus recibos con `verify-protected-variants`
antes de `publish`.
[Preflight instalado](#sonda-del-despacho-instalado-con-reserva-intacta) ·
[Preparación de reservas de refinamiento](#reserva-protegida-candidata-para-los-refinamientos) ·
[Comandos de Chromium, publicación y rollback](MVP_PGX_DEPLOYMENT.md#ejecución-y-diagnóstico-de-las-ocho-variantes).

Ante un fallo después del corte, ejecutar `bash
scripts/cutover_mvp_hybrid_8080.sh rollback`. Antes de modificar
servicios, conciliar los tickets activos y revocar los pendientes
por el emisor. Restaurar los archivos de supervisor e inventario
desde el diario de la intervención y ejecutar el mismo
`daemon-reload` y `restart` de esas dos unidades. Verificar el
modo de custodia y la salud en 8080. Si se revierte también CT2L,
usar el bloque del delta con las huellas verificadas de ambos archivos.
[Reversión del delta](#comprobación-previa-y-aplicación-del-delta-ct2l-cpu) ·
[Reversión por objeto](#activación-pendiente-de-atlas-y-reversión).

### Actuación para el observador y el factorial

El administrador de red debe aportar el aprovisionador aprobado y sus
comandos de reversión. Los parámetros pendientes son el namespace
`/run/atlas-tfg/observer-netns`, el montaje del resolutor, la lista HTTPS
y los dos destinos controlados de prueba negativa. Ejecutar el cotejo
en el mismo UID, namespace y montaje del servicio. Tras acreditarlos, el
titular ejecuta el inicio de sesión personal y la sonda de cuota. Activar
el observador una vez que el recibo de autenticación y margen esté
vigente y tramitar una pregunta de desarrollo. Después se cualifica el
ejecutor factorial con una reserva de desarrollo.
[Comandos de conexión, denegación y reversión](#entrega-sellada-para-revisión-de-red) ·
[Autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

### Sonda de contenedores acotada al proyecto

La candidata de código usa un filtro del daemon con la etiqueta
`org.atlas-tfg.accelerator=unleased` para identificar contenedores de
desarrollo Atlas que se gestionen fuera de StageLease. El broker devuelve
un veredicto fijo y rechaza respuestas fuera del filtro. La sonda CUDA
pide a NVML el recuento agregado. Si el recuento es uno, el supervisor
solo admite la correspondencia cuando el PID nativo registrado sigue
vivo, pertenece a su cgroup y tiene los descriptores exigidos. El
descriptor de `procfs` queda ligado al proceso antes de leer archivos.
La telemetría de DQ56 conserva los predicados de PSI, reclaim, swap,
OOM, cgroups, tiempo y liberación. Los campos históricos `cuda` y
`ollama` contienen únicamente sentinelas del agregado CUDA y del veto
del contenedor propio. El supervisor candidato deja de consultar las
listas globales de contenedores, los nombres de modelos residentes y
las líneas de comando de otros procesos. Los lanzamientos actuales
del perfil común usan StageLease. Un trabajo Atlas autorizado que use
un contenedor propio fuera de StageLease se identifica mediante la
etiqueta registrada para este veto.

El mensaje `check-owned-container-veto` distingue la política de ambas
unidades. El servicio instalado conserva su versión de custodia. El
candidato se comprobó localmente con una política de recuento, exclusión
del cgroup no registrado, veto del contenedor marcado y restauración
de los proveedores de prueba. El preflight instalado con reserva propia
debe cotejar NVML, socket, lanzamiento, cgroup y liberación en el UID
efectivo antes de usarlo con modelos.
[Servicio de telemetría](../src/tfg_phase0/pgx_container_inventory.py) ·
[Adaptador](../src/tfg_phase0/pgx_supervisor_broker.py) ·
Regresión local (evidencia local).

La auditoría local de memoria de H26 también utiliza el recuento NVML,
el filtro Atlas y StageLease. El cotejo opcional de cgroups exige la
huella de una operación propia y valida sus recibos `claim` y
`execution` antes de leer `cgroup.events`. PSI, reclaim, swap, OOM y RAM
se leen como agregados. El informe indica un veto o una lectura
indisponible cuando falla la comprobación correspondiente. Los
recibos anteriores conservan su formato para el análisis histórico.
[Sonda local](../fases/05_experimentos/Rendimiento/scripts/audit_h26_stable_swap.py) ·
Pruebas de ámbito (evidencia local) ·
Ventana local de 31 muestras (evidencia local).

#### Aplicación de la telemetría en staging

En el staging administrativo aprobado, disponer el payload construido
con la base `operational-v2` y las superposiciones del paquete de 64
activos. El delta afecta cuatro rutas. Tres parten del paquete de las
13:30 y el broker de inventario parte de la base instalada. Estos
comandos actúan sobre la copia de staging. Los archivos en servicio
se incorporan posteriormente por el procedimiento del titular, con
el supervisor y el broker detenidos y con reversión por diario.
Manifiesto y procedencia del delta (evidencia local).

```bash
set -euo pipefail
: "${atlas_approved_payload:?Copia de payload en staging}"
: "${atlas_approved_telemetry_delta:?Ruta aprobada al delta en staging}"
cd "$atlas_approved_payload"
/usr/bin/sha256sum --strict -c "$atlas_approved_telemetry_delta/antes.sha256"
/usr/bin/patch --dry-run --batch -p1 -i "$atlas_approved_telemetry_delta/telemetria.patch"
/usr/bin/patch --batch -p1 -i "$atlas_approved_telemetry_delta/telemetria.patch"
/usr/bin/sha256sum --strict -c "$atlas_approved_telemetry_delta/despues.sha256"
```

Para recuperar el staging previo, aplicar la inversa después de cotejar
las huellas de salida. Si ya se instaló, restaurar mediante el diario
las cuatro rutas y los fragmentos previos, reiniciar las dos unidades de
Atlas en custodia y verificar su estado y el servicio en 8080.

```bash
set -euo pipefail
: "${atlas_approved_payload:?Copia de payload en staging}"
: "${atlas_approved_telemetry_delta:?Ruta aprobada al delta en staging}"
cd "$atlas_approved_payload"
/usr/bin/sha256sum --strict -c "$atlas_approved_telemetry_delta/despues.sha256"
/usr/bin/patch --dry-run --batch -R -p1 -i "$atlas_approved_telemetry_delta/telemetria.patch"
/usr/bin/patch --batch -R -p1 -i "$atlas_approved_telemetry_delta/telemetria.patch"
/usr/bin/sha256sum --strict -c "$atlas_approved_telemetry_delta/antes.sha256"
```

Ensayo de aplicación y reversión en una copia privada (evidencia local).

#### Admisión y reintentos en staging

Este delta mantiene la base candidata de 64 activos y actualiza cuatro
rutas ya presentes en ella. Se aplica sobre una copia administrativa
aprobada y mantiene independiente el delta de telemetría. El controlador
proyecta los recibos de los intentos archivados y conserva privado el
contenido de la revisión. El léxico de Qwen admite la equivalencia
contextual cotejada en H36. La configuración efectiva usa
`ATLAS_DQ_RECOVERY_POLICY=dq-physical-contrast-bounded-v2`. El arranque del
controlador compara `dq_iterative_context.py` y `dq_recovery_policy.py`
por bytes con el runtime nativo. El publicador liga los nuevos permisos
a las huellas efectivas de esas fuentes.
Manifiesto y gate de publicación (evidencia local).

```bash
set -euo pipefail
: "${atlas_approved_payload:?Copia de payload en staging}"
: "${atlas_approved_admission_delta:?Ruta aprobada al delta en staging}"
cd "$atlas_approved_payload"
/usr/bin/sha256sum --strict -c "$atlas_approved_admission_delta/antes.sha256"
/usr/bin/patch --dry-run --batch -p1 -i "$atlas_approved_admission_delta/admision-y-reintentos.patch"
/usr/bin/patch --batch -p1 -i "$atlas_approved_admission_delta/admision-y-reintentos.patch"
/usr/bin/sha256sum --strict -c "$atlas_approved_admission_delta/despues.sha256"
```

La reversión en staging verifica las huellas de salida, aplica la
inversa y comprueba las huellas iniciales. Si la intervención ya puso
estos archivos en servicio, el administrador restaura las cuatro rutas,
los bindings del runtime y el perfil previo según el diario de la
intervención. Ha de conciliar en su sesión las operaciones lanzadas y
revocar por el emisor solo los permisos propios que sigan pendientes.

```bash
set -euo pipefail
: "${atlas_approved_payload:?Copia de payload en staging}"
: "${atlas_approved_admission_delta:?Ruta aprobada al delta en staging}"
cd "$atlas_approved_payload"
/usr/bin/sha256sum --strict -c "$atlas_approved_admission_delta/despues.sha256"
/usr/bin/patch --dry-run --batch -R -p1 -i "$atlas_approved_admission_delta/admision-y-reintentos.patch"
/usr/bin/patch --batch -R -p1 -i "$atlas_approved_admission_delta/admision-y-reintentos.patch"
/usr/bin/sha256sum --strict -c "$atlas_approved_admission_delta/antes.sha256"
```

Aplicación y reversión en una copia privada (evidencia local).

## Estado instalado al 5 de diciembre de 2026

El titular completó la instalación y la verificación de la base
`operational-v2`. El cotejo posterior confirmó las 49 huellas, la propiedad
raíz de los activos, los dos sockets `0660`, las identidades de unidad y el
registro vacío e independiente de Centro. Se incorpora el resultado del
titular para las dos denegaciones desde UID compartido y cgroup ajeno.
Supervisor y observador siguen en custodia. La API de 8080 respondió con el
mismo backend que al cierre anterior.
Recibo de lectura (evidencia local).

La entrega del 4 de diciembre está recuperada y su ZIP coincide con
`21e88dc93de415fc46182e41ca89b2a4494854d432d00fc40eb4dad5d3e9ef6d`.
Es una entrega de revisión. Faltan el aprovisionador aprobado, los valores
efectivos de red y la reserva propia de aceptación. Tampoco existen
`/run/atlas-tfg/observer-netns`, `/opt/atlas-tfg/etc/observer-resolv.conf`
ni `/opt/atlas-tfg/etc/observer-egress.json`.
ZIP (evidencia local) ·
Manifiesto recuperado (evidencia local).

### Orden de la próxima intervención

La tabla documenta la intervención conjunta. Para adelantar el
frontend humano, seguir primero el carril de respuestas humanas.
Los pasos de red, autenticación y cuota pertenecen al carril del
observador y el factorial.
[Carril humano](#actuación-para-respuestas-humanas) ·
[Carril del observador](#actuación-para-el-observador-y-el-factorial).

| Orden y operación | Cambio y permiso | Aceptación y reversión |
|---|---|---|
| 1. Comprobaciones previas | Lectura, operador local. | Cuatro unidades activas, 8080 en custodia, StageLease libre y coincidencia de las huellas del lanzador y el delta. Sin objetos que revertir. |
| 2. Delta CT2L CPU | Root instala el script sucesor junto al de base y un fragmento exclusivo del lanzador. | Configuración validada y unidad activa con el script sucesor. Quitar el fragmento y volver al script de base según el bloque inferior. |
| 3. Namespace | Administración de red aplica su aprovisionador aprobado para `/run/atlas-tfg/observer-netns`. | Inode distinto del principal y prueba desde UID 995. Retirar los objetos de ese namespace según el diario del aprovisionador. |
| 4. Resolutor | Administración fija el resolutor autorizado en `/opt/atlas-tfg/etc/observer-resolv.conf` y su montaje en el observador. | Un único nameserver, el aprobado, dentro del montaje efectivo. Restaurar el montaje previo y el archivo según el diario. |
| 5. Egreso HTTPS | Administración de red aplica la lista y los controles negativos aprobados, fija las reglas efectivas y sella `/opt/atlas-tfg/etc/observer-egress.json`. | El manifiesto vincula la política efectiva, el texto cuya transferencia se autoriza y los destinos. Revertir únicamente las reglas y los archivos Atlas de esa intervención. |
| 6. Pruebas de conectividad | Root abre un proceso de prueba con el UID, el namespace y el resolutor efectivos. | DNS y TLS a los destinos aprobados, dos denegaciones desde ese mismo contexto y gestores locales inaccesibles. El proceso de prueba termina y conserva su recibo. |
| 7. Servicios protegidos | Root valida los fragmentos sellados y activa supervisor e intermediario. El observador permanece en custodia hasta acreditar autenticación y cuota. | Identidades, montajes, registros, sockets y denegaciones desde los contextos efectivos. Restaurar los fragmentos de custodia y recargar sus unidades. |
| 8. Reserva de aceptación | Root ejecuta el publicador con un permiso vigente, un montaje propio y el manifiesto sellado. | Ticket ligado a la reserva publicada. Revocar por el emisor y conservar los recibos de reserva y revocación. |
| 9. Despacho instalado | El runner con identidad aprobada despacha la operación de preflight. | Cero inferencias, sonda CT2L CPU con cero nodos CUDA y sonda GB10 con su inventario permitido. Verificar terminal, retirada del cgroup y StageLease. Si falla, conciliar el mismo ticket. |
| 10. Autenticación | El titular completa el código del dispositivo desde el contexto aprobado. | CLI sellado con estado autenticado y archivo 0600 del UID 995. Para revertir, cerrar la sesión del observador y revocar su autorización en la cuenta. |
| 11. Cuota | El titular obtiene el recibo de `account/rateLimits/read` y el operador acredita presupuesto y margen. | Ventanas vigentes, margen positivo y reserva local verificada. El operador invalida el recibo si caduca o revoca el presupuesto. |
| 12. Primera pregunta | Root activa el observador sucesor y el emisor concede una pregunta exacta, ligada al terminal DQ liberado. | Recibo de una respuesta basada en testimonios de campo autorizados, con incertidumbre donde proceda. Restaurar el servicio de custodia y revocar permisos pendientes si falla. |
| 13. Aceptación | El operador ejecuta la matriz de desarrollo desde los servicios instalados y concilia sus terminales. | Ocho variantes nuevas, recibos Atlas, tres trayectorias consecutivas del perfil común, observación y recuperación verificadas. Restaurar custodia si no pasa la aceptación y conservar la evidencia. |

[Sonda de red](#entrega-sellada-para-revisión-de-red) ·
[Unidades y publicador](#entrega-para-la-intervención-del-4-de-diciembre) ·
[Autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) ·
[Criterios de aceptación](#criterios-de-la-próxima-validación-efectiva).

### Comprobación previa y aplicación del delta CT2L CPU

Desde la raíz del proyecto, ejecutar como operador para cotejar los dos
archivos que intervienen. El probe se calificó por separado con el bootstrap
instalado.

```bash
set -euo pipefail
release=/opt/atlas-tfg/releases/operational-v2
delta=.runtime/mvp-general-development/cierre-1205-2330/atlas-delta-ct2l-cpu
printf '%s  %s\n' \
  91612d5b807488b73749a75a39ff1bce14b93251467c761d5fffdeb8bf8fda2d "$release/scripts/pgx_launcher_service.py" |
  /usr/bin/sha256sum --strict -c -
(cd "$delta" && /usr/bin/sha256sum --strict -c SHA256SUMS)
/usr/bin/systemctl is-active atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
stagelease=.runtime/stagelease
test -f "$stagelease/lease.lock"
/usr/bin/flock -sn "$stagelease/lease.lock" /usr/bin/test ! -e "$stagelease/owner.json"
/usr/bin/curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8080/api/v1/health/ready
```

El administrador incorpora el script cotejado y el siguiente fragmento a
la entrega aprobada. `atlas_approved_release` apunta al directorio de
staging de root consignado en el manifiesto. El paquete del delta contiene
el script y el fragmento exactos. El script sucesor vive junto al original
para resolver las mismas dependencias relativas. El diario debe registrar
ambos destinos como altas y el hash de cada uno.
Delta del lanzador y sumas (evidencia local).

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -IB /opt/atlas-tfg/releases/operational-v2/scripts/pgx_launcher_service_ct2l_cpu.py --config /opt/atlas-tfg/etc/launcher-operational.json
```

```bash
set -euo pipefail
: "${atlas_approved_release:?Falta el staging de root del manifiesto aprobado}"
release=/opt/atlas-tfg/releases/operational-v2
script="$release/scripts/pgx_launcher_service_ct2l_cpu.py"
dropin=/etc/systemd/system/atlas-tfg-launcher.service.d/ct2l-cpu.conf
if [[ -e "$script" || -L "$script" || -e "$dropin" || -L "$dropin" ]]; then
  exit 1
fi
printf '%s  %s\n' \
  976e5862fba8e36b0d33e992329ce50f089bf8c09b1b044d9311e983498a27fb \
  "$atlas_approved_release/pgx_launcher_service.py" \
  f4e42afefb53bfe9ab404686a194722e30618dd9789a62ca447db9464b8d71c0 \
  "$atlas_approved_release/ct2l-cpu.conf" |
  sudo /usr/bin/sha256sum --strict -c -
sudo /usr/bin/install -o root -g root -m 0644 -- "$atlas_approved_release/pgx_launcher_service.py" "$script"
sudo /usr/bin/python3 -IB "$script" --config /opt/atlas-tfg/etc/launcher-operational.json --check-config
sudo /usr/bin/install -D -o root -g root -m 0644 -- "$atlas_approved_release/ct2l-cpu.conf" "$dropin"
sudo /usr/bin/systemd-analyze verify /etc/systemd/system/atlas-tfg-launcher.service
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl restart atlas-tfg-launcher.service
/usr/bin/systemctl is-active atlas-tfg-launcher.service
printf '%s  %s\n' \
  976e5862fba8e36b0d33e992329ce50f089bf8c09b1b044d9311e983498a27fb "$script" \
  f4e42afefb53bfe9ab404686a194722e30618dd9789a62ca447db9464b8d71c0 "$dropin" |
  /usr/bin/sha256sum --strict -c -
/usr/bin/systemctl show atlas-tfg-launcher.service -P ExecStart | /usr/bin/grep -Fq -- "$script --config /opt/atlas-tfg/etc/launcher-operational.json"
/usr/bin/systemctl show atlas-tfg-launcher.service --property=ActiveState,DropInPaths,ExecStart
```

Si el delta falla, verificar antes que ambos archivos coinciden con las
altas del diario. Retirar el fragmento, restaurar la ejecución de base y
retirar el script sucesor después de comprobar el estado activo.

```bash
set -euo pipefail
release=/opt/atlas-tfg/releases/operational-v2
script="$release/scripts/pgx_launcher_service_ct2l_cpu.py"
dropin=/etc/systemd/system/atlas-tfg-launcher.service.d/ct2l-cpu.conf
printf '%s  %s\n' \
  91612d5b807488b73749a75a39ff1bce14b93251467c761d5fffdeb8bf8fda2d "$release/scripts/pgx_launcher_service.py" |
  /usr/bin/sha256sum --strict -c -
if [[ -e "$script" || -L "$script" ]]; then
  [[ -f "$script" && ! -L "$script" ]]
  printf '%s  %s\n' \
    976e5862fba8e36b0d33e992329ce50f089bf8c09b1b044d9311e983498a27fb "$script" |
    /usr/bin/sha256sum --strict -c -
fi
if [[ -e "$dropin" || -L "$dropin" ]]; then
  [[ -f "$dropin" && ! -L "$dropin" ]]
  printf '%s  %s\n' \
    f4e42afefb53bfe9ab404686a194722e30618dd9789a62ca447db9464b8d71c0 "$dropin" |
    /usr/bin/sha256sum --strict -c -
  sudo /usr/bin/rm -- "$dropin"
fi
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl restart atlas-tfg-launcher.service
/usr/bin/systemctl is-active atlas-tfg-launcher.service
/usr/bin/systemctl show atlas-tfg-launcher.service -P ExecStart | /usr/bin/grep -Fq -- '/opt/atlas-tfg/releases/operational-v2/scripts/pgx_launcher_service.py --config /opt/atlas-tfg/etc/launcher-operational.json'
/usr/bin/systemctl show atlas-tfg-launcher.service --property=ActiveState,DropInPaths,ExecStart
if [[ -e "$script" ]]; then
  sudo /usr/bin/rm -- "$script"
fi
```

El carril humano coteja las protecciones locales y emplea
una reserva de desarrollo con montaje aprobado por operación.
El aprovisionador, el resolutor, los destinos HTTPS y los dos
endpoints de denegación corresponden a la instalación del observador
desatendido. Centro E0 queda fuera de ambas recepciones.
[Intervención de red](#actuación-para-el-observador-y-el-factorial).

### Sonda del despacho instalado con reserva intacta

Ejecutar desde el contexto del runner autorizado, con un ticket propio
de preflight para cada perfil que se coteje. El manifiesto de
intervención fija `atlas_runtime_config` y la publicación devuelve
`atlas_operation_sha`. El ticket y la operación fijan `atlas_session`.
El supervisor sucesor incluye la sonda de montaje del lanzador en el
recibo de preflight explícito. El cliente comprueba que la reserva
permanece pendiente y el código normal de envío conserva un solo
preflight del lanzador bajo supervisión.

Usar aquí la reserva de la primera consulta con el backend privado
detenido, o una reserva de sonda separada. Tras cotejar `PENDING`,
arrancar el backend con el mismo checkpoint y observar la recuperación
del ticket por el camino normal.

```bash
set -euo pipefail
: "${atlas_runtime_config:?Ruta del manifiesto aprobado}"
: "${atlas_session:?UUID de la sesión de aceptación}"
: "${atlas_operation_sha:?Huella del ticket publicado}"
atlas_control=/opt/atlas-tfg/releases/operational-control
sudo -u atlas-runner -- /usr/bin/python3 -IB - \
  "$atlas_control" "$atlas_runtime_config" "$atlas_session" "$atlas_operation_sha" <<'PY'
import json
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode

settings = decode(bounded_file(Path(sys.argv[2]), 0))
client = SupervisorClient(settings["supervisor_socket"], settings["supervisor_outbox"],
                          supervisor_uid=settings["supervisor_uid"], timeout_seconds=settings["timeout_seconds"])
operation = {"session_id": sys.argv[3], "operation_sha256": sys.argv[4]}
before = client.call("status", **operation)
if before["status"] != "PENDING":
    raise SystemExit("La operación de aceptación ya tiene actividad")
probe = client.call("preflight", **operation)
after = client.call("status", **operation)
if probe["status"] != "PREFLIGHT_OK" or after != before:
    raise SystemExit("La sonda no acreditó un despacho sin consumo")
print(json.dumps({"preflight": probe, "status_before": before["status"], "status_after": after["status"]}))
PY
```

La sonda del lanzador valida el bootstrap y el inventario CUDA frente al
montaje sellado y cierra su proceso auxiliar. La prueba de publicación
de terminal y retirada de un cgroup corresponde a la operación
`custody-probe` de aceptación con su propio permiso.

El canal protegido disponible en código cubre Qwen textual, CrossText2Loc
y DQ-Pilot. La política determinista de OSM puede operar localmente. El
fallback de evidencia sigue siendo válido. Toda inferencia F5.3 o VLM
requiere su propio montaje y permiso protegido para poder aceptar la
publicación general. El backend declara las etapas atendidas por Atlas y
el relevo de 8080 exige las cinco etapas con recibos de liberación de la
sesión aceptada. El perfil privado de desarrollo permite seguir
comprobando las ocho combinaciones.
[Perfil y aceptación](MVP_PGX_DEPLOYMENT.md#integración-posterior-del-puerto-protegido).

### Consulta con respuestas humanas

El coordinador ordinario deriva `answer-q1` a `answer-q3` a partir de los
literales recibidos en la API. Su contrato fija tres respuestas humanas,
cero llamadas al observador y un recibo por respuesta. El egreso del
observador, su cuenta y cuota quedan fuera de ese recorrido. Para una
aceptación humana instalada siguen siendo necesarios el delta, las
identidades operativas del supervisor y del publicador, el registro y la
reserva de desarrollo, y los refinamientos protegidos aplicables. La
aceptación desatendida requiere además las pruebas de red y observación.
[Contrato](../src/tfg_phase0/pgx_trajectory_scope.py) ·
[Coordinación](../backend/atlas_api/dialogue_ordinary.py).

Para completar el despacho faltan los perfiles propios de F5.3 y del
lote VLM. Ambos planes nativos fijan 480 s y vinculan sus archivos al
plan. `qwen-text` exige la configuración textual y su presupuesto de
240 s. El lote VLM usa un identificador derivado de su plan visual y
el lanzador protegido valida un UUID para la unidad supervisada. La
integración debe conservar la huella del lote y ligarla a un UUID de
operación, con su registro, montaje, autorización y recibo de
liberación. El materializador de vistas y el publicador deben reconocer
esos perfiles antes de calificarlos con una reserva de desarrollo.
[Puerto Qwen actual](../scripts/pgx_native_qwen.py) ·
[Planes F5.3](../scripts/qwen_gb10_supervised_text.py) ·
[Planes VLM](../scripts/qwen_vl_gb10_supervised.py) ·
[Lanzamiento registrado](../src/tfg_phase0/pgx_host_launch_policy.py).

### Candidato de cierre supervisado de DQ-Pilot montado

Preparar un alcance de desarrollo nuevo para `dq-question`. El plan
fija `files.dq_supervised_close` a la huella del entrypoint montado
`pgx_native_dq_worker.py` y `files.cuda_context_close` a la huella de
`pgx_cuda_context_close.py`. El catálogo usa la primera huella en
`entry_sha256` y monta ambos archivos de solo lectura. El supervisor
verifica las dos huellas antes del arranque. La preparación conserva
el presupuesto existente y emite una única reserva para el intento.

Tras liberar su contexto CUDA, el worker publica `worker-exited.json`
en `execution` y espera hasta 10 s. El supervisor publica
`close-ack.json` en `dq56-control` cuando DQ56 confirma una muestra
completa del cgroup. El montaje de control es de solo lectura para el
worker. La confirmación liga la operación, la identidad y el instante
del cierre mediante las huellas del informe y la muestra. Un pulso
repetido, una señal local de presión o la ausencia de confirmación
impiden admitir el resultado. La prueba de una nueva reserva debe
cotejar las dos huellas, la confirmación y la liberación antes de
promover este perfil. Los planes previos conservan su propio cierre.
[Monitor](../scripts/pgx_native_dq.py) ·
[Worker](../scripts/pgx_native_dq_worker.py) ·
[Pruebas](../fases/04_integracion_ia/Infraestructura/tests/test_dq56_host_close.py).

### Despacho del frontend con respuestas humanas

El backend interactivo admite un manifiesto propiedad de root con
`contract` igual a `atlas-interactive-pgx-runtime/v1`. La configuración
`ATLAS_INTERACTIVE_PGX_RUNTIME_CONFIG` señala ese archivo. Sus rutas
`supervisor_socket`, `supervisor_outbox` y `dispatch_bindings` son las
del despacho registrado. También exige `supervisor_uid`,
`dispatch_publisher_uid`, `authority_sha256`, `timeout_seconds` y
`retrieval_profile` con CPU FP32 de cuatro hilos. Cada etapa nativa
conserva el ticket y la validación del recibo de liberación.

La respuesta se recibe por la API de diálogo. Esa ruta puede ensayarse
con el observador bajo custodia, cuando el supervisor y el publicador
estén operativos y exista una reserva propia. El factorial sigue
requiriendo `atlas-factorial-pgx-runtime/v1`, sus campos de observación
y la identidad del observador operativo. El criterio de publicación de
8080 sigue exigiendo las ocho variantes y la calificación instalada de
los refinamientos.
[Carga y validación del manifiesto](../backend/atlas_api/dialogue_pgx.py) ·
[Arranque del backend](../backend/atlas_api/main.py) ·
[Pruebas de transporte](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_operational_transport.py).

Si se aprueba primero el supervisor y el publicador, el operador puede
cotejar el delta CPU, publicar una reserva de preflight de desarrollo y
ensayar el frontend privado con respuestas humanas. El observador
continúa en custodia durante ese recorrido. Su activación y la del
factorial siguen la secuencia de namespace, DNS, control de egreso,
autenticación y cuota. La publicación normal de 8080 se rige por los
recibos de las ocho variantes y por la reversión del corte.
[Sonda instalada](#sonda-del-despacho-instalado-con-reserva-intacta) ·
[Verificación previa al corte](MVP_PGX_DEPLOYMENT.md#ejecución-y-diagnóstico-de-las-ocho-variantes).

### Cotejo de los montajes candidatos de F5.3 y VLM

La preparación distingue `f53-extraction`, con la caché estática y
el intérprete de F5.3, de `qwen-text`, cuyo presupuesto es de 240 s.
El candidato `vlm-batch` deriva un UUID de la huella completa del lote.
Esa huella incluye la operación principal, el perfil y las vistas en
orden. Los lotes previamente preparados conservan su identificador
original al reanudarse. El materializador comprueba para cada vista
las cinco entradas enumeradas y enlaza su permiso con el paquete.

El cotejo offline de F5.3 reprodujo las condiciones del perfil de
480 s sobre un plan liberado en GB10. El cotejo de VLM verificó 20
archivos de cuatro vistas del V04 liberado de H33. Los controles
rechazan una vista con bytes sustituidos, el orden alterado y el
uso del perfil textual para una operación F5.3. Ambos entrypoints
leen la autorización por operación y la copia de StageLease que
publica el supervisor en `dq56-control`. El materializador liga
la huella del entrypoint a la del mismo archivo en el plan nativo.
Los workers conservan las comprobaciones del PID, el cgroup, la
autorización, los activos y el intérprete.
Cotejo F5.3 (evidencia local) ·
Cotejo VLM (evidencia local) ·
Regresión (evidencia local).

El bootstrap local abrió en su namespace 3.156 enlaces de F5.3
con cinco shards y 3.297 enlaces de VLM con cuatro shards. Cada
sonda comprobó solo lectura, filtros DQ56, ausencia de capacidades,
dispositivos CUDA acotados, negativos y retirada del montaje. Las
sondas ejecutaron cero workers y consumieron cero reservas. La
calificación instalada requiere publicar ambos perfiles en el
registro y probar el ciclo del supervisor con reservas nuevas.
Sonda F5.3 (evidencia local) ·
Sonda VLM (evidencia local).

La calificación local del lote visual usó el bootstrap con huella
`1dd5e0d4d5d8fb293472405dc9f729b286df7dbbe5d8ea826a6225a7d31a307b`,
idéntica a la de la base instalada. Ese bootstrap ya fija la caché
privada de Dynamo y expone la topología requerida por el driver.
Se comprobó la carga de grounding, runner y gate en una vista sin
nodos CUDA. El worker supervisado llegó a inicializar GB10 y completó
las cuatro vistas. DQ56 registró PSI con reclaim directo global al
cierre, retiró el cgroup y liberó StageLease. El puerto conservó
cero proyecciones admitidas. La autorización se emitió para desarrollo
local y la aceptación instalada conserva 0/8.
Sonda de la huella operativa (evidencia local) ·
Importación del runner y del gate (evidencia local) ·
Terminal y liberación (evidencia local).

F5.3 requiere `LICENSE` y `README.md` del checkpoint además de
su índice. La verificación nativa incluye todos los archivos del
snapshot fuera de `.cache`. Las primeras tres comprobaciones locales
con el bootstrap genérico detuvieron el arranque por inventario
incompleto, importación de Dynamo y error CUDA 304, respectivamente.
Los tres permisos se consumieron en sus alcances y cada cgroup se
retiró. La prueba posterior fija la huella del bootstrap operativo
y el controlador privado usa el recuento agregado de ocupación.
Recibo del 304 (evidencia local) ·
Sonda de F5.3 con la huella operativa (evidencia local).

Con el bootstrap operativo y el puerto F5.3 de PGX, se verificaron
los cinco shards, se inicializó GB10 y se alcanzó el primer token
con la caché estática. Dos pulsos de PSI detuvieron la generación.
Se acreditó la retirada del cgroup y la liberación de StageLease.
El puerto dejó vacío el buzón de proyección. La calificación instalada
sigue condicionada al registro y a una salida conforme tras la liberación.
Recibo F5.3 (evidencia local).

#### Reserva protegida candidata para los refinamientos

El candidato conecta los dos puertos con el supervisor, el intermediario
y el cliente. Cada reserva cubre una etapa `f53-e0` a `f53-e3` o `vlm-e0`
a `vlm-e3`, un lanzamiento, 480 s y 32 GiB. La ventana total de 600 s
comienza al reservar. El intermediario exige tiempo para completar el
watchdog al comprobar el montaje y al lanzar. Un permiso liga la huella
del handoff, la entrada exacta de la etapa, el plan nativo y el recibo de
custodia. El publicador raíz registra también el montaje. Cada consulta
conserva su propia firma y su ticket con la huella del plan. Una pérdida
de conexión permite conciliar la misma reserva. El adaptador solo
proyecta resultados con un terminal verificado y liberación acreditada.

La entrega administrativa sucesora debe fijar estos valores después de
aprobar los nuevos activos.

| Configuración efectiva | Campos del candidato |
|---|---|
| Intermediario raíz | `refinement_profiles` con `f53-extraction` y `vlm-batch`. |
| Supervisor raíz | `refinement.profiles` con las mismas entradas. Con `vlm-batch`, `refinement.quality_gate` contiene la ruta absoluta del validador raíz y `refinement.quality_gate_sha256` su huella. Debe ser la huella del validador del plan montado. |
| Cliente interactivo o factorial | `refinement_profiles` con los perfiles habilitados y `refinement_packets` con la ruta absoluta de `packets` del supervisor cuando se habilite VLM. El cliente calcula las huellas en su directorio privado y fija los destinos del lote en ese árbol de paquetes. |
| Materializador | Dos perfiles con entorno, intérprete, entrada, huella y cierres de archivos sellados. El custodio traslada los cinco archivos enumerados por vista a `packets/<sha-nativo>/views/<vista>/`. El materializador coteja sus bytes con el plan del cliente. |

El backend de aceptación fija `ATLAS_INTERACTIVE_F53_PROFILE=gb10_ats_static`
y `ATLAS_INTERACTIVE_VLM_PROFILE=gb10_ats_joint`. Los sellos y rutas
aprobados se indican con `ATLAS_INTERACTIVE_F53_RUNTIME`,
`ATLAS_INTERACTIVE_VLM_RUNTIME` y sus variables `_SHA256`. La
configuración de calificación anterior incluía
`ATLAS_INTERACTIVE_F53_CONDITIONED=false` para la prueba aislada
de extracción. El expediente V08 con el perfil común conserva el gate
condicionado. Seleccionar para la calificación instalada un alcance
admitido que produzca la solicitud nativa. Las consultas reciben el
ranking sin cambios cuando el refinamiento liberado carece de
evidencia distintiva. La publicación conserva
el límite de cuatro vistas con `ATLAS_INTERACTIVE_VLM_MAX_VIEWS=4`.
`/api/v1/dialogue/settings` anuncia solo los puertos que corresponden
a la configuración efectiva. El corte vuelve a cotejar los cinco
puertos, el límite de vistas y los recibos de las ocho sesiones.
Regresión de configuración y reservas (evidencia local) ·
Controles del gate de publicación (evidencia local).

El candidato de revisión local reúne 64 activos. Incluye el cierre
de DQ-Pilot, el reintento ligado a su revisión, la admisión textual, la
proyección CT2L y las dependencias del supervisor, el frontend
interactivo y el observador. El manifiesto liga el índice de base y
las huellas del delta CT2L CPU. Se cotejaron 65 entradas de
`SHA256SUMS`, incluido el manifiesto. La revisión local de PR 1
incluye sus dependencias de prueba y pasó 259 pruebas al aplicar
el parche sobre una copia privada de la base. La entrega queda
preparada para la revisión administrativa del paso 7.
Manifiesto (evidencia local) ·
Cotejo (evidencia local) ·
Regresión sobre la base (evidencia local).

El operador prepara la propuesta local a partir del `approval_scope`
persistido en la fila de la sesión y del `pending.json` correspondiente.
En VLM, el identificador de `approval_scope.operation` es el del lote
nativo y su directorio contiene `views`. Usar la huella del recibo de
custodia efectivo de ese supervisor.

```bash
set -euo pipefail
set -o noclobber
umask 077
jq -e --arg op "$atlas_operation" \
  '.workers[] | select(.approval_scope.operation.operation_id == $op) | .approval_scope' \
  "$atlas_checkpoint" > "$atlas_request"
python3 -IB scripts/prepare_pgx_refinement_scope.py \
  --request "$atlas_request" --pending "$atlas_pending" \
  --custody-receipt-sha256 "$atlas_custody_sha256" --output "$atlas_proposal"
```

El comando entrega `SEALED_FOR_APPROVAL` y la huella del documento.
Tras la autorización expresa, el emisor coteja ese documento con la
operación y su permiso nativo, prepara el montaje, emite y reserva la
ranura con `DerivedLedger`. El titular publica el ticket mediante el
comando siguiente con el archivo raíz que liga propuesta, permiso,
estado, operación y montaje. Primero se comprueba el preflight
protegido sin inferencia con una reserva de sonda. Publicar después
el ticket de desarrollo que espera el backend para cada perfil.

```bash
set -euo pipefail
: "${atlas_refinement_reservation_config:?Manifiesto raíz del ticket del perfil}"
atlas_control=/opt/atlas-tfg/releases/operational-control
atlas_session=$(sudo /usr/bin/jq -er '.envelope.session_id' "$atlas_refinement_reservation_config")
atlas_operation_sha=$(
  sudo /usr/bin/python3 -IB "$atlas_control/scripts/pgx_publish_reserved_operation.py" \
    "$atlas_refinement_reservation_config" |
    /usr/bin/jq -er 'select(.published == true) | .operation_sha256 | select(test("^[0-9a-f]{64}$"))'
)
printf '%s %s\n' "$atlas_session" "$atlas_operation_sha"
```

Seleccionar `atlas_refinement_profile=f53-extraction` o
`atlas_refinement_profile=vlm-batch` según el manifiesto publicado.
El backend detecta el ticket y reanuda la sesión que lo solicitó.
La aceptación exige cotejar terminal, tiempo, liberación del cgroup y
proyección final. Si falla, restaurar la configuración previa de los
servicios mediante el diario, retirar únicamente las publicaciones recién
creadas y archivar los recibos. Los ensayos locales quedan como evidencia
de desarrollo y la aceptación instalada sigue pendiente.
[Preparador de propuesta](../scripts/prepare_pgx_refinement_scope.py) ·
[Registro y ticket](../src/tfg_phase0/pgx_operational_registry.py) ·
Cotejo de resultados liberados (evidencia local) ·
Regresión de transporte y registro (evidencia local).

Para cada uno de los dos perfiles, después del despacho normal del
backend, ejecutar la lectura siguiente con el UID del runner. Usar
`atlas_session` de la reserva de desarrollo y `atlas_operation_sha`
emitida por el publicador. El comando usa el socket del supervisor y
verifica las huellas de terminal, liberación y proyección. La salida
registra únicamente esas huellas y el perfil cotejado. El recibo
`PREFLIGHT_OK` se obtiene separadamente antes de autorizar el despacho
de la reserva de sonda. [Sonda PENDING](#sonda-del-despacho-instalado-con-reserva-intacta).

```bash
set -euo pipefail
: "${atlas_runtime_config:?Manifiesto raíz del runner de Atlas}"
: "${atlas_session:?UUID de la sesión de desarrollo del perfil}"
: "${atlas_operation_sha:?Huella del ticket publicado para este perfil}"
: "${atlas_refinement_profile:?f53-extraction o vlm-batch según la propuesta sellada}"
atlas_control=/opt/atlas-tfg/releases/operational-control
/usr/bin/python3 -IB - "$atlas_control" "$atlas_runtime_config" "$atlas_session" \
  "$atlas_operation_sha" "$atlas_refinement_profile" <<'PY'
import json
from pathlib import Path
import sys

control, config, session_id, operation_sha256, profile = sys.argv[1:]
sys.path.insert(0, control)
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode

settings = decode(bounded_file(Path(config), 0))
if profile not in {"f53-extraction", "vlm-batch"} or profile not in settings.get("refinement_profiles", ()):
    raise SystemExit("Perfil ausente del manifiesto del runner")
client = SupervisorClient(settings["supervisor_socket"], settings["supervisor_outbox"],
                          supervisor_uid=settings["supervisor_uid"], timeout_seconds=settings["timeout_seconds"])
key = {"session_id": session_id, "operation_sha256": operation_sha256}
receipt = client.call("status", **key)
if receipt["status"] != "SUCCEEDED":
    raise SystemExit(json.dumps(receipt))
projected = client.read_released(receipt, **key)
field = {"f53-extraction": "raw_output", "vlm-batch": "views"}[profile]
if field not in projected:
    raise SystemExit("Proyección del refinamiento incompatible con el perfil")
print(json.dumps({"profile": profile, **receipt}))
PY
```

La lectura requiere acceso al socket y al buzón bajo el UID del runner.
Su resultado esperado es `SUCCEEDED` con tres huellas verificadas de
terminal, liberación y proyección. La sesión debe mostrar los
refinamientos y los recibos de esa misma operación. La lectura conserva
el estado de la reserva. Para revertir el despliegue, conciliar los
tickets emitidos y [restaurar las unidades por el diario](#activación-pendiente-de-atlas-y-reversión).

El supervisor operativo añade `continuous_stability` y
`reuse_native_preflight` como opciones explícitas. La segunda requiere la
primera. Bajo StageLease, combina cuatro muestras maduras válidas con
una lectura nativa actual. Si la serie no cuadra, toma las cinco muestras
directas. El preflight de montaje, la identidad y el cierre siguen en el
recorrido. La comparación sin inferencia redujo el muestreo nativo de
8,010 a 0,003 s en una ventana que cubrió 8,144 s.
Recibo bajo StageLease (evidencia local).

La ventana continua adicional corresponde a los planes con GB10. El
puerto CT2L identifica el perfil CPU FP32 de cuatro hilos en el plan
validado y conserva sus cinco muestras directas, el margen de memoria,
el montaje sin dispositivos CUDA y el registro de su claim. La
cancelación y la caducidad se comprueban antes y después del preflight.
Una sonda con StageLease real y lanzador simulado verificó las cinco
muestras en 8,002 s y el preflight en 8,518 s, con cero claims. La
calificación en el intermediario instalado sigue pendiente.
Sonda CT2L (evidencia local).

Sobre el mismo prompt y pesos de H33 E0, la serie madura en un
despacho real redujo el preflight nativo de 11,165 a 3,311 s y el
despacho de 55,649 a 47,678 s. El literal nativo y el Top-10 E0
coincidieron. El supervisor puede habilitar los bloques MLP de
256 posiciones con `qwen_text_prefill_mlp_tokens` fijado a `256`
en su configuración raíz. El permiso distingue el plan candidato.
Comparación real (evidencia local).

El puerto de cliente conserva el ticket antes de enviar. Si se pierde
la respuesta del supervisor, consulta el mismo ticket. Con un terminal
ya publicado valida la salida liberada. Con una reserva activa concilia
bajo el mismo lock y sin volver a enviar `submit`. Si el estado sigue
pendiente, conserva la intención para la reanudación durable. La prueba
examina también un cierre de socket sin bytes y una trama incompleta.
Regresión de reconexión y factorial (evidencia local).

### Delta del lanzador para CrossText2Loc CPU

El lanzador de la base llama siempre a `--dq56-device-probe`. El
bootstrap acepta esa sonda cuando el inventario contiene los nodos CUDA.
La vista del perfil CT2L CPU contiene cero nodos y requiere
`--dq56-probe`. Se preparó el delta que elige esta sonda únicamente
para la operación CT2L con plan CPU calificado y verifica que el recibo
reproduce el inventario permitido. El cotejo local usó montajes reales
liberados de CT2L CPU y Qwen GB10 con un gestor de prueba. Después se
repitió la sonda de los montajes con el bootstrap de la base instalada,
sin inferencia ni cambios de unidad. Los dos recibos coincidieron con
sus inventarios y ambas inversiones de inventario se rechazaron.
Delta y huellas (evidencia local) ·
Prueba local (evidencia local) ·
Sonda con bootstrap instalado (evidencia local).

La entrega sucesora debe incluir ese único cambio del lanzador y ligar
su huella a la unidad efectiva. El binario y el SHA-256 del bootstrap
se conservan. Tras aprobar el cambio, comprobar un preflight CT2L CPU
con cero nodos y uno GB10 con su inventario permitido. El diario de
la intervención debe conservar la referencia al lanzador de base
`91612d5b807488b73749a75a39ff1bce14b93251467c761d5fffdeb8bf8fda2d`.
La restauración de la unidad a esa versión recupera el estado acreditado
de la base. El cotejo posterior confirmó que las 49 huellas originales
siguen siendo válidas.
Parche de revisión (evidencia local).

## Estado al 2 de diciembre de 2026

La instalación de custodia está acreditada. El supervisor y el observador
activos siguen en modo de custodia. La entrega de preparación reúne código,
inventarios y pruebas para la activación. Su manifiesto tiene estado
`BLOCKED_FOR_ACTIVATION` y autoriza cero acciones administrativas. La entrega
contiene pruebas locales y de montaje, con la aceptación efectiva pendiente.
[Instalación acreditada](PGX_CUSTODIA_INTERVENCION.md) ·
Cotejo (evidencia local).

## Cableado candidato del 3 de diciembre de 2026

El modo operativo del supervisor exige el índice derivado, su autoridad
sellada y las identidades de los dos puertos Unix en `broker`. Ejecuta
la sonda de denegación de los canales de control generales antes de
servir. Qwen, CT2L y DQ-Pilot validan el montaje y la reserva vinculados
al identificador nativo. Conservan el preflight del host, el inventario
limitado y la comprobación de liberación. La configuración de custodia
conserva su esquema.
[Supervisor candidato](../scripts/pgx_supervisor_service.py) ·
[Puertos nativos](../src/tfg_phase0/pgx_supervisor_broker.py).

El publicador administrativo verifica el manifiesto, el permiso, la
reserva activa y las huellas de autorización y montaje antes de entregar
la vinculación protegida. La sonda de egreso comprueba el UID y el
namespace del observador, el resolver previsto, TLS a cada host aprobado
y los controles negativos desde ese contexto. El instalador de base
sigue disponible con su reversión acotada. El paquete de activación
completo queda pendiente hasta fijar las configuraciones efectivas del
lanzador y del egreso y verificar las identidades y montajes instalados.
[Publicación](../scripts/pgx_publish_reserved_operation.py) ·
[Sonda de egreso](../scripts/pgx_verify_observer_egress.py) ·
[Instalador de base](../scripts/pgx_install_operational_base.py).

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
[Cuenta personal del observador](../fases/04_integracion_ia/Observador/README.md#cuenta-personal-de-chatgpt-para-el-observador-atlas) ·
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
Recibo local (evidencia local).

El manifiesto candidato enumera archivos con sus destinos, dueños,
modos, huellas y el procedimiento de reversión a los estados anteriores.
Para el sello administrativo definitivo quedan el cableado de los
tres puertos DQ56 al intermediario, la denegación de canales generales
desde los servicios, las proyecciones y montajes de las 18 ranuras, los
puertos efectivos del factorial y el egreso del observador. La
aceptación instalada requiere su propio alcance administrativo.
El estado sigue en `BLOCKED_FOR_FINAL_ADMINISTRATIVE_APPROVAL`.
Manifiesto y reversión (evidencia local).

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
Manifiesto y comprobaciones (evidencia local).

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
Manifiesto candidato (evidencia local) ·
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
Cotejo de servicios (evidencia local).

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
Manifiesto de la sexta preparación (evidencia local).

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
Cotejo de servicios, CLI y cuota sintética (evidencia local).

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
Recibo efectivo (evidencia local).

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

## Inventario reconciliado para la aceptación instalada

Se conciliaron las entregas de preparación v3 y v6. El inventario
verifica 17 archivos únicos, registra las tres versiones v6 que
sustituyen fuentes v3 y conserva ocho destinos candidatos. Quedan
nueve archivos v6 por ligar a un destino efectivo con identidad,
dueño y modo. Los fragmentos instalados del supervisor y del
observador conservan sus bytes y metadatos de reversión. Se anotó
el dispositivo e inodo del lock de StageLease.

El supervisor instalado mantiene el grupo Docker y el observador
sigue en custodia con red privada y AF_UNIX. El lanzador restringido
y el inventario siguen sin instalar. Quedan pendientes sus
resolutores protegidos de reserva y montaje y la aceptación desde
los PID efectivos. El contexto del observador carece todavía del
binario de la entrega y del namespace de egreso. Desde el contexto
final se cotejarán la autenticación personal y la cuota.

La fixture de despacho conservó una única entrega tras
reconciliar y la fixture factorial conservó el inicio y la
cobertura al reanudar. Sigue pendiente acreditar la emisión,
los montajes y la publicación desde el registro instalado.
El borrador de reversión restaura únicamente unidades y archivos
Atlas registrados y conserva custodia y recibos. La entrega requiere
sellar destinos, dueños, modos, canales, aceptación y reversión antes
de solicitar intervención administrativa.
Inventario y línea base de reversión (evidencia local).

## Destinos propuestos de la entrega sucesora

Se verificaron los bytes de los 17 archivos elegidos y la sintaxis de
sus módulos Python. Se asignaron rutas candidatas a los nueve
componentes pendientes bajo la raíz versionada de la entrega. El
readback encontró cero destinos candidatos instalados.

El manifiesto final debe resolver de forma conjunta la raíz 0700 de
StageLease, ligada al UID efectivo, y la identidad del intermediario,
que debe diferir de la del supervisor. Quedan por acreditar el acceso
acotado al gestor de usuario, la denegación de los canales generales
y los resolutores y montajes efectivos. El egreso y el binario del
observador siguen pendientes del aprovisionamiento. La autenticación,
cuota y aceptación factorial se verificarán desde ese contexto final.

La línea base de reversión se conserva. El inventario aún carece de
las vinculaciones efectivas y de sus pruebas de aceptación. Centro
conserva 18 operaciones, 11 lanzamientos GB10 y su E0 histórico sin
consumir. Cero cambios administrativos.
Inventario de destinos candidatos (evidencia local).

## Verificación de cierre antes de la intervención

La lectura del host cotejó los 17 SHA-256, los nueve destinos nuevos y
la línea base de reversión. Los 17 archivos son el delta de la entrega.
El supervisor v6 también importa la sonda de canales, que se debe
incluir en la clausura de dependencias del release. Se fijaron las
huellas de esa sonda, del binario local de Codex y de la sonda de cuota.
La suite pasó 54 pruebas, incluidas dos sondas locales con montajes de
fixture. Ninguna sonda cargó un modelo. Los dos servicios instalados
siguen ejecutando el perfil de custodia. Las unidades del lanzador y
del inventario figuran `not-found`. El HTTP local de 8080 conservó
la huella de la línea base. Centro conserva las 18 operaciones,
11 lanzamientos GB10 y su E0 histórico sin reclamación.
Recibo de solo lectura (evidencia local).

El StageLease común exige UID 1000 para su raíz privada. El cliente
del lanzador exige un UID distinto y el comando sellado usa el gestor
de usuario de UID 1000. El grupo `docker` también está en la membresía
NSS de `dataai`. Borrar la asignación explícita de la unidad no basta
para acreditar aislamiento. El intermediario requiere un punto de
entrada y resolutores protegidos de reserva, plan y montaje. Su único
acceso al gestor debe quedar ligado al UID del worker, los límites del
perfil y la identidad de la propia invocación. Esta vinculación debe
preservar el mismo dispositivo e inodo del lock de StageLease.

| Orden de aceptación | Evidencia exigida desde el servicio efectivo |
| --- | --- |
| 1. Identidades y canales | UID, GID, grupos, cgroup, capacidades y `NoNewPrivs` por rol. Supervisor, worker y observador deniegan Docker y los gestores generales incluso ante un par con UID compartido. Inventario solo devuelve su veredicto fijo y el lanzador solo recibe peticiones del supervisor instalado. |
| 2. Intermediario y montajes | Con datos sintéticos, un preflight no consume la reserva. Cada perfil reconstruye su vista y coteja inventario, huella y negativos. El ciclo de una invocación sin modelo acredita arranque, consulta, cancelación propia y liberación. Reconciliar conserva un único despacho tras una interrupción. |
| 3. Registro y factorial | La publicación por operación liga reserva, huellas, perfil, sesión y terminal validado. La prueba de reanudación conserva cobertura y recibos, con el despacho efectivo por el registro protegido. |
| 4. Observador y Codex | Binario ARM64 sellado, DNS y HTTPS limitados a la política aprobada. Pruebas de egreso positivo para autenticación y servicio y denegación para LAN y destinos ajenos. El titular completa el inicio personal bajo el UID y la frontera del observador. Se registra únicamente el recibo de autenticación y las ventanas de cuota. |
| 5. Reversión | El diario registra altas y sustituciones con bytes, modo, dueño, grupo, dispositivo e inodo. Solo retira endpoints e invocaciones de Atlas y restaura objetos registrados tras verificar el estado posterior esperado. Coteja la custodia, lock, 8080 y recibos archivados. Una divergencia detiene la reversión automática. |

El manifiesto administrativo de instalación sigue pendiente de cerrar
la vinculación del lanzador y del egreso, el conjunto íntegro de
dependencias y los dueños efectivos. La intervención y su aceptación
requieren autorización expresa sobre ese manifiesto. El login del
titular y la cuota real quedan para el contexto instalado.

## Resolución protegida del lanzamiento

El registro derivado puede publicar el montaje autorizado junto con la
emisión y su reserva. El montaje llega del materializador de confianza
y se coteja con la huella comprometida antes de publicar el despacho.
El intermediario lee el registro protegido y coteja sesión, vigencia,
plan, permiso nativo y vista del paquete. El preflight se limita a
comprobar la unidad ausente y ejecutar la sonda de aislamiento prevista.
El arranque exige además que `owner.json` comparta inodo con la
reclamación de la propia operación y que coincida con la copia del
paquete. Las rutas y los argumentos siguen fijados del lado del host.
[Registro](../src/tfg_phase0/pgx_operational_registry.py) ·
[Resolutor](../src/tfg_phase0/pgx_native_control_candidate.py) ·
[Intermediario](../src/tfg_phase0/pgx_restricted_launcher.py).

La conexión a las unidades de servicio todavía requiere fijar el
emisor de montajes por perfil, el punto de entrada, la sonda efectiva
y el acceso acotado al gestor. Las versiones históricas de los archivos
sellados siguen disponibles para sus recibos anteriores.

## Materialización de los montajes por operación

El materializador selecciona el perfil sellado y reconstruye su vista
a partir del paquete nativo y del permiso. Las vistas de Qwen y CT2L
solo añaden los documentos de la operación. DQ-Pilot añade sus
documentos y los nueve o diez JPEG enumerados en la petición, cada
uno con ruta y huella verificadas. Se conserva la separación entre las
entradas de solo lectura y la salida privada. La composición a partir
del inventario y los índices Python produjo 3.011, 47 y 2.995 entradas
estáticas para Qwen, CT2L y DQ-Pilot, respectivamente. [Materializador](../scripts/pgx_materialize_operation_mount.py) · [Unión de índices](../scripts/prepare_pgx_runtime_bindings.py).

Pasaron tres controles de fixture, uno por perfil. El de Qwen recorrió
la creación del montaje, la reserva, la publicación protegida y el
preflight del intermediario con los mismos bytes. Los otros controles
verificaron los alias de CT2L y la selección exacta de imágenes DQ.
Quedan por sellar el catálogo y su emisor bajo las identidades de
servicio, y acreditar la sonda de aislamiento por perfil desde la
unidad instalada. [Pruebas](../fases/04_integracion_ia/Infraestructura/tests/test_pgx_operation_mounts.py).

## Readback de servicios durante la preparación de DialogueVPR

El 2 de diciembre de 2026, `atlas-tfg-supervisor.service` y
`atlas-tfg-observer.service` figuraban `loaded/active` con
`--custody-only`. `atlas-tfg-launcher.service` y
`atlas-tfg-container-inventory.service` figuraban `not-found`.
La verificación local leyó estado y configuración de arranque. Los
tres montajes de fixture siguen acreditados en el alcance preparado.

El manifiesto administrativo definitivo depende de fijar el punto
de entrada, las identidades y el cgroup del intermediario, el
acceso acotado al gestor para su propia invocación, el registro
y emisor de montajes por perfil y los canales de inventario y
supervisor. La aceptación debe verificar la denegación de Docker
desde los servicios operativos, el egreso restringido del observador
y el Codex sellado. El titular completa la autenticación personal
en ese contexto y se coteja la cuota. La reversión se limita a las
altas y sustituciones registradas, con verificación de huella, inodo,
modo y propietario. Una divergencia detiene la reversión. La
instalación y su aceptación requieren autorización administrativa.
Centro E0 conserva su sello disponible.
Manifiesto preparatorio (evidencia local).

## Activación pendiente de Atlas y reversión

La trayectoria de desarrollo con respuestas humanas puede ejecutarse
bajo la custodia local sellada. Usa los puertos nativos y el
bootstrap de Atlas por operación. La sesión científica usa además
los servicios operativos, un lanzador con identidad de servicio, un
registro protegido entre roles y el observador Codex. Esos requisitos
de infraestructura científica rigen antes de ejecutar el factorial.

La lectura instalada confirmó las unidades de custodia y la
ausencia de lanzador e inventario. Se corrigió en fuente el arranque
del supervisor operativo que sobrescribía la configuración de modo.
El manifiesto definitivo depende todavía de empaquetar el
entrypoint de servicio del intermediario, sus resolutores protegidos
y las unidades que los conectan. Quedan el egreso del observador,
AArch64 Codex sellado, login personal, cuota y aceptación desde
los servicios. El alcance histórico de instalación de custodia
sirve como línea base de reversión.

### Acciones del paquete administrativo sucesor

| Orden | Cambio y verificación |
|---|---|
| 1 | Fijar release, destinos, dueños y huellas. El delta incluye el lanzador, el inventario protegido, el registro de reservas y el emisor de montajes. Registrar bytes, modo, UID, GID e inodo previo de cada sustitución. |
| 2 | Validar las cuatro unidades con `systemd-analyze verify` sobre sus archivos de release. Instalar el delta tras la autorización administrativa y ejecutar `systemctl daemon-reload`. |
| 3 | Ejecutar `systemctl start atlas-tfg-container-inventory.service atlas-tfg-launcher.service` y cotejar UID, cgroup, canales, reserva y montaje. Acreditar el acceso al gestor limitado a la propia invocación. Desde supervisor, worker y observador se comprueba la denegación de Docker. |
| 4 | Con config operativa sellada, ejecutar `systemctl restart atlas-tfg-supervisor.service atlas-tfg-observer.service`. Verificar arranque en modo operativo, egreso permitido y denegado, y preflight de los perfiles con cero inferencias. El titular completa el login individual de Codex y se coteja la cuota. |
| 5 | Verificar reconciliación, revocación y retirada de la invocación propia. Cotejar StageLease, 8080, recibos y sello Centro E0. |

Comandos de lectura para el control instalado, ejecutables antes y
después de la intervención.

```bash
systemctl show atlas-tfg-supervisor.service atlas-tfg-observer.service \
  atlas-tfg-launcher.service atlas-tfg-container-inventory.service \
  --property=Id,LoadState,ActiveState,ExecStart --no-pager
systemctl cat atlas-tfg-supervisor.service atlas-tfg-observer.service
```

La reversión queda condicionada al diario sellado del delta.
Se retiran solo las invocaciones registradas del delta y, tras
cotejar identidades, se ejecuta
`systemctl stop atlas-tfg-launcher.service atlas-tfg-container-inventory.service`.
Se restauran los bytes, modos y dueños de las dos unidades de
custodia y se retiran los endpoints añadidos según el diario.
El cierre usa `systemctl daemon-reload` y
`systemctl restart atlas-tfg-supervisor.service atlas-tfg-observer.service`,
seguido del cotejo de huellas, inodo de StageLease y recibos.
Si el estado presente diverge del diario, se detiene la reversión.
La preparación no ejecutó estos cambios. Todavía falta el paquete
con sus destinos, huellas y comandos de instalación verificables.

## Cotejo offline tras la parada de DialogueVPR

Pasaron 26 pruebas locales de registro, alcance de los puertos
factoriales, montajes, transporte y observador con el entorno
geoespacial local. Supervisor y observador siguen activos en modo
custodia. Las unidades del lanzador y el inventario protegido
siguen ausentes. También faltan el binario Codex de destino y su
namespace de egreso. El sello de Centro E0 coincide y su operación
sigue sin reclamación StageLease. Recibo (evidencia local).

La aceptación de los montajes debe incluir la importación de las
clases de cada modelo en el contexto aislado y sin cargar pesos.
La sonda de metadatos de E0 acreditó dispositivos y guardas, y el
lanzamiento real descubrió el fallo al inicializar la caché de
TorchDynamo. La ruta fija en el tmpfs privado pasó la sonda de
importación CPU. El parche queda disponible para cotejar la clausura
del release operativo. [Diagnóstico](VALIDACION_FUNCIONAL_ORDINARIA.md#diagnóstico-y-preparación-del-sucesor).

El paquete definitivo queda pendiente del punto de entrada y UID
del intermediario, sus resolutores protegidos de reserva y montaje,
el canal limitado al gestor y la denegación efectiva de Docker.
El circuito de egreso, el aprovisionamiento de Codex y la reversión
por objeto requieren sus vinculaciones y huellas definitivas.
Los comandos de lectura están en el apartado anterior. El titular
dispone del comando de autenticación y cuota para cuando estén
aprovisionados el binario y el namespace aprobados. [Comandos del titular](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

## Delta verificado para la intervención Atlas

El inventario protegido tiene una clausura local verificada desde su
punto de entrada y una unidad que pasa `systemd-analyze verify`. Se
fijaron sus destinos de instalación, las sondas de canales y cuota y
el binario Codex AArch64 por SHA-256. El índice contiene 29 objetos e
identifica dispositivo, inodo, modo, propietario y huella de las dos
unidades de custodia para la futura reversión. SHA-256 del índice
`890c08e1156d445830f4734f66d4c954b1b9e104075bfd6a74cd026a725be106`.
Se conservan las 26 pruebas previas. Centro E0 sigue sin reclamación.
Índice y destinos (evidencia local).

Este bloque comprueba desde el checkout el índice y sus objetos,
los destinos esperados y la línea base de las dos unidades. Es de
solo lectura y puede ejecutarse desde el usuario de trabajo.

```bash
cd $TFG_ROOT
index=.runtime/mvp-general-development/atlas-delta-operativo-assets-20261202/assets.json
printf '%s  %s\n' '890c08e1156d445830f4734f66d4c954b1b9e104075bfd6a74cd026a725be106' "$index" |
  /usr/bin/sha256sum --strict -c -
/usr/bin/python3 -IB - "$index" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

def verify(path, expected):
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, path

index = json.loads(Path(sys.argv[1]).read_text())
for row in index["objects"]:
    verify(Path(row["source"]), row["sha256"])
    assert not Path(row["destination"]).exists(), row["destination"]
for row in index["existing_custody_units"]:
    path = Path(row["path"])
    verify(path, row["sha256"])
    info = path.stat()
    assert (info.st_dev, info.st_ino) == (row["dev"], row["ino"]), path
print(f'{len(index["objects"])} objetos y unidades de custodia verificados.')
PY
systemctl show atlas-tfg-supervisor.service atlas-tfg-observer.service \
  atlas-tfg-launcher.service atlas-tfg-container-inventory.service \
  --property=Id,LoadState,ActiveState --no-pager
```

La intervención pendiente debe instalar, en la misma ventana
administrativa, el inventario y el intermediario con identidad de
servicio distinta del supervisor. El intermediario debe usar el
gestor del UID titular de StageLease mediante operaciones vinculadas
a su propia invocación. Antes de cambiar el supervisor a modo
operativo se deben acreditar los resolutores y montajes efectivos y
la denegación de Docker y gestores generales en los servicios.
El segundo cambio de servicio requiere el namespace de egreso del
observador y el binario Codex del índice. Con esos activos instalados,
el titular puede hacer login y consultar cuota desde el contexto
autorizado. [Comandos del titular](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

El índice cubre los activos verificados. El paquete definitivo
requiere aún el punto de entrada del intermediario, publicación
protegida para los montajes, reglas de egreso y diario de reversión
de la intervención. Las comprobaciones efectivas deben pasar desde
las unidades instaladas antes de usar el factorial. [Secuencia de
activación y reversión](#activación-pendiente-de-atlas-y-reversión).

## Conexión del intermediario y bloqueo compartido de montaje

El punto de entrada enlaza el lanzador restringido, el registro
protegido y StageLease con el gestor del UID del worker. La consulta
valida el nombre de la unidad y la cancelación coteja invocación,
PID y cgroup antes de señalar mediante `pidfd`. El preflight de
montaje usa una vista temporal y libera la fixture. La unidad
pasó `systemd-analyze verify`. Una consulta real de solo lectura,
una fixture de montaje y una prueba de cancelación simulada
pasaron. [Punto de entrada](../scripts/pgx_launcher_service.py) ·
[Unidad](../config/pgx_custody/atlas-tfg-launcher.service) ·
Recibo y destinos (evidencia local).

El paquete definitivo queda pendiente de la publicación protegida,
el egreso del observador, la corrección del arranque CUDA bajo
montaje y la aceptación instalada. La sonda del intermediario
confirma aislamiento y metadatos, mientras que E0 acreditó que la
inicialización todavía falla. Las unidades activas siguen en
custodia. [Fallo compartido](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-sucesor-en-gb10).

Tras aprovisionar las rutas y el registro en la intervención
autorizada, este comando valida la configuración raíz del
intermediario y prepara los resolutores sin abrir su socket.

```bash
/usr/bin/python3 -IB /opt/atlas-tfg/releases/operational-v2/scripts/pgx_launcher_service.py \
  --config /opt/atlas-tfg/etc/launcher-operational.json --check-config
```

## Resultado de CUDA en el montaje compartido

La sonda singular reprodujo el 304 con el bootstrap de montajes por
operación y los seis archivos de descubrimiento en solo lectura.
El intermediario y la fixture siguen acreditados para el montaje,
con inicialización CUDA pendiente. Se cotejaron las unidades
instaladas. Supervisor y observador siguen en custodia y lanzador e
inventario figuran `not-found`. [Resultado del driver](VALIDACION_FUNCIONAL_ORDINARIA.md#sonda-única-del-driver-bajo-montaje).

La aceptación instalada de los perfiles queda pendiente de resolver
la llamada de sistema del 304. La publicación protegida y el egreso
siguen siendo condiciones del paquete operativo. El titular dispone
del bloque de comprobación de activos y del comando de comprobación
del intermediario tras el aprovisionamiento autorizado.
[Comprobación de activos](#delta-verificado-para-la-intervención-atlas) ·
[Comando del intermediario](#conexión-del-intermediario-y-bloqueo-compartido-de-montaje).

### Captura CUDA para la aceptación de Atlas

El 304 queda en el expediente del montaje restringido. La aceptación de
Atlas exige acreditar el arranque en esa frontera. La recuperación
ordinaria puede seguir su propio alcance local de custodia. Atlas mantiene
el inventario por operación, la publicación protegida y la separación del
observador, GT y evidencias privadas. Se reutilizan el supervisor y los
recibos de DQ56.
[Viabilidad ordinaria](VALIDACION_FUNCIONAL_ORDINARIA.md#viabilidad-del-lanzador-histórico-dq56-para-dialoguevpr).

La captura de Atlas se prepara tras acreditar el veto de ocupación acotado
y disponer del trazador habilitado. El gate queda inmediatamente antes de
la inicialización CUDA, con PID, unidad, invocación y cgroup cotejados.
Para distinguir un error de apertura, un `ioctl` y el establecimiento del
socket abstracto UVM, la captura conserva tiempo, ruta o descriptor y
retorno. Al filtro documentado se añaden `bind` y `listen`, y `-yy` para
identificar el nodo de cada `ioctl`. El gate abre una vez después de
confirmar el adjunto. Captura privada, sin pesos, tokens ni reintentos, y
cierre con postflight y recibo de liberación. La elección de un cambio de
montaje queda ligada a la operación causante que acredite la traza.
[Evidencia comparada](VALIDACION_FUNCIONAL_ORDINARIA.md#atribución-del-304-y-condiciones-de-captura).

### Cierre offline de dependencias del lanzador y el inventario

Se consolidaron los 29 objetos previos y los dos del intermediario.
Se añadieron 18 dependencias Python que faltaban en los destinos de la
entrega. Los dos puntos de entrada se importaron desde una copia temporal
con esa clausura, sin abrir sockets ni acceder a la custodia de ejecución.
El índice de 49 destinos únicos tiene SHA-256
`9d8ffc5c41b43876a11a1ca18a054420e7e1e14339562b2866eaa081fd2d661a`
y es candidato offline. Conserva propietarios, modos y la línea base de
las unidades existentes. Índice consolidado (evidencia local).

Quedan la publicación protegida y su configuración, el egreso del
observador, la instalación autorizada y el diario de reversión. Login,
cuota y aceptación son comprobaciones del contexto instalado. El 304
del montaje conserva su diagnóstico independiente. Centro E0 permanece
sin consumir.

## Cotejo del montaje CUDA para los 49 destinos de Atlas

Se cotejaron los SHA-256 de los 49 orígenes y se conservó el conjunto
de destinos, propietarios y modos del índice anterior. El índice
sucesor liga el bootstrap CUDA que inicializó la GB10 y completó una
generación E0 local. Pasaron la compilación y el cotejo del contrato de
montaje y de los dispositivos. La medición local tuvo un veto de
MemoryGuard antes de publicar, que se conserva en su expediente.
El SHA-256 del candidato de publicación es
`e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e`.
Índice y delta (evidencia local).

La aceptación instalada requiere cotejar el PID y cgroup del worker
bajo el intermediario, registrar el bootstrap por huella y comprobar
la publicación protegida y el egreso del observador. El paquete mantiene
pendientes la configuración efectiva, su diario de reversión y la
autorización administrativa sobre el conjunto completo de destinos.

## Cotejo durante la validación híbrida

Se verificaron los 49 destinos y las 49 huellas de origen del candidato.
La lectura del binario Codex de 314 MB se hizo tras liberar el
worker CPU. Pasaron 20 pruebas
focalizadas del intermediario, registro, observador, proyección y
FreeText. La lectura efectiva confirmó Supervisor y Observer activos en
custodia. El lanzador restringido y el inventario de contenedores
figuran sin instalar. La aceptación instalada, el egreso del observador
y su autenticación y cuota quedan pendientes. Recibo de solo lectura (evidencia local) · Huella del binario (evidencia local).

## Verificación local del 3 de diciembre

El SHA-256 del índice operativo sigue siendo `e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e`. Las 49 rutas de destino son distintas y las 49 huellas de origen coinciden. El índice mantiene `install_authority: false`. Supervisor y Observer están activos en custodia. Lanzador e inventario figuran `not-found`. Índice operativo (evidencia local).

La fixture `test_api_mvp1.py` pasó 11/11. La reproducción inicial dio nueve fallos y dos aprobadas. El arranque histórico usaba un tipo de configuración distinto del de Application. A continuación, la ruta de recuperación necesitaba un gate con admisión atómica y un `ProgressHub` en su factory. Se restauró la compatibilidad con los nombres de sesión usados por FreeText. Las fixtures de FreeText que llaman a la factory de recuperación con parámetros de Application, o crean sesiones sin la autorización exigida por su contrato, conservan expectativas obsoletas. La batería focalizada del API histórico, autorización FreeText, límites Atlas, factorial, agrupamiento y refinamiento pasó 80 controles.

El paquete sucesor requiere las configuraciones raíz del publicador protegido, los resolutores y el namespace de egreso, con huellas y diario de reversión. Una vez materializados los archivos desde un paquete sellado y autorizado, estos comandos validan el intermediario y arrancan sus dos unidades.

```bash
release=/opt/atlas-tfg/releases/operational-v2
launcher_config=/opt/atlas-tfg/etc/launcher-operational.json
systemd-analyze verify /etc/systemd/system/atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
/usr/bin/python3 -IB "$release/scripts/pgx_launcher_service.py" --config "$launcher_config" --check-config
systemctl daemon-reload
systemctl start atlas-tfg-container-inventory.service atlas-tfg-launcher.service
systemctl show atlas-tfg-container-inventory.service atlas-tfg-launcher.service \
  --property=LoadState,ActiveState,User,Group,MainPID,ControlGroup --no-pager
```

La siguiente transición exige primero aceptación del inventario y de una operación propia del intermediario sin inferencia. Tras validar el egreso positivo y negativo en el namespace del observador, el titular completa el inicio de sesión y consulta la cuota. La aceptación posterior usa los PID efectivos para verificar identidades, denegación de Docker y gestores generales, reserva, conciliación y cgroup retirado. Estos pasos mantienen las condiciones descritas de reversión por objeto y la reserva de Centro E0. [Secuencia de instalación y reversión](#activación-pendiente-de-atlas-y-reversión) · [Inicio de sesión y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

## Instalación acotada de inventario e intermediario

El instalador consume el índice de 49 orígenes, vuelve a cotejar sus
huellas al instalar y crea los dos servicios, su configuración y el
registro protegido. La publicación inicial está vacía y separada de
Centro E0. Se registran modo, propietario, inodo y huella de cada alta.
Se verifican los dos fragmentos systemd y la configuración del
intermediario antes del arranque. La fase posterior coteja los PID,
cgroups, sockets y la denegación para un cliente con UID compartido en
un cgroup ajeno.
[Instalador](../scripts/pgx_install_operational_base.py) ·
Índice de 49 activos (evidencia local).

Estos comandos corresponden a la instalación de los dos servicios y a
la comprobación del registro inicial. El titular ejecuta el paso
administrativo en PGX.

```bash
cd $TFG_ROOT
atlas_installer="$PWD/scripts/pgx_install_operational_base.py"
atlas_index_sha=e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e
printf '%s  %s\n' '480c7b8e5fcea4df2a99fa85ad2d78926f26bd0e80044f530f837718bd3c8cf6' "$atlas_installer" |
  /usr/bin/sha256sum --strict -c -
/usr/bin/python3 -IB "$atlas_installer" check
sudo /usr/bin/python3 -IB "$atlas_installer" install --approved-sha256 "$atlas_index_sha"
/usr/bin/python3 -IB "$atlas_installer" verify
```

La reversión coteja el diario, el inodo del lock StageLease y las dos
unidades de custodia. Retira solo las altas registradas y conserva el
diario fechado. Si el registro o los directorios incorporaron objetos
posteriores, la comprobación detiene la retirada.

```bash
sudo /usr/bin/python3 -IB "$atlas_installer" rollback --approved-sha256 "$atlas_index_sha"
```

Pasaron los 49 cotejos locales y 87 pruebas focalizadas con el entorno
geométrico del proyecto, incluidas las fixtures FastAPI y FreeText. El
readback de PGX indica supervisor y observador activos en custodia.
Inventario e intermediario siguen pendientes de instalación efectiva.

La aceptación definitiva requiere conectar el supervisor a los sockets
restringidos y publicar una reserva y su montaje desde el emisor
protegido. El supervisor operativo actual aún instancia los adaptadores
directos. Falta acreditar el ciclo de una invocación instalada y la
denegación de los canales de control. El observador aún necesita su
namespace de egreso con veredictos positivo y negativo. El inicio de
sesión y la cuota están descritos para el contexto instalado y se
ejecutan después de esa comprobación. Centro E0 permanece sin consumir.
[Código del supervisor](../scripts/pgx_supervisor_service.py) ·
[Inicio de sesión y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

## Entrega administrativa de la base y criterios de aceptación operativa

El candidato `operational-v2` de 49 activos permite instalar y aceptar
separadamente el inventario y el intermediario. El instalador verifica
el índice, crea el registro inicial vacío de aceptación, comprueba los
dos fragmentos systemd y arranca sus servicios. `verify` comprueba UID,
PID y cgroups de las unidades, los dos sockets y el rechazo de un cliente
del mismo UID fuera del cgroup del supervisor. Pasaron 15 regresiones
focalizadas del registro derivado, el montaje y el transporte PGX.
Estos controles de código y fixtures preceden a la aceptación instalada.
Índice de entrega (evidencia local).

Ejecutar el siguiente bloque en PGX como `dataai` durante la intervención
administrativa autorizada. El instalador registra sus altas y conserva
el estado de las unidades de custodia. La lectura de 8080 permite comparar
el servicio antes y después.

```bash
set -euo pipefail
cd $TFG_ROOT
atlas_installer="$PWD/scripts/pgx_install_operational_base.py"
atlas_index_sha=e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e
printf '%s  %s\n' '480c7b8e5fcea4df2a99fa85ad2d78926f26bd0e80044f530f837718bd3c8cf6' "$atlas_installer" |
  /usr/bin/sha256sum --strict -c -
/usr/bin/python3 -IB "$atlas_installer" check
atlas_ready_before=$(/usr/bin/curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8080/api/v1/health/ready)
sudo /usr/bin/python3 -IB "$atlas_installer" install --approved-sha256 "$atlas_index_sha"
/usr/bin/python3 -IB "$atlas_installer" verify
/usr/bin/systemctl show atlas-tfg-{launcher,container-inventory,supervisor,observer}.service \
  --property=Id,LoadState,ActiveState,User,Group,MainPID,ControlGroup --no-pager
test "$atlas_ready_before" = "$(/usr/bin/curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8080/api/v1/health/ready)"
test ! -e .runtime/stagelease/owner.json
```

Para probar la reversión de la base, antes de publicar reservas en el
registro, usar el mismo directorio, instalador y SHA-256.

```bash
sudo /usr/bin/python3 -IB "$atlas_installer" rollback --approved-sha256 "$atlas_index_sha"
/usr/bin/systemctl is-active atlas-tfg-supervisor.service atlas-tfg-observer.service
/usr/bin/curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8080/api/v1/health/ready
test ! -e .runtime/stagelease/owner.json
```

El paso de base carece de autoridad para publicar operaciones de ciencia.
El cierre operativo requiere un manifiesto sucesor que conecte los
adaptadores del supervisor con los sockets acotados, autorice al emisor
protegido a publicar una reserva y su montaje de aceptación, y fije los
destinos autorizados del namespace de egreso. La secuencia de aceptación
comprueba una invocación instalada y sus denegaciones desde las unidades
efectivas. El titular acredita después autenticación y cuota desde ese
namespace. Estos pasos siguen pendientes y la custodia instalada permite
mantenerlos separados de la trayectoria humana de desarrollo.
[Criterios efectivos](#criterios-de-la-próxima-validación-efectiva) ·
[Comandos de autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).


## Cotejo durante la acreditación híbrida de desarrollo

El 3 de diciembre se cotejaron los 49 activos del paquete de base
con el SHA-256 `e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e`.
El supervisor y el observador instalados estaban activos en custodia.
El inventario y el intermediario aún figuran como unidades ausentes.
La consulta de salud en 8080 devolvió `ready` para el runtime
supervisado. La instalación, la comprobación bajo identidades
efectivas, el egreso del observador, su cuenta y cuota conservan
los pasos de aceptación de la entrega administrativa.
Recibo de lectura (evidencia local) ·
[Entrega y reversión](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa).

### Condición de activación tras la recuperación de E0

La acreditación de desarrollo registra tres rankings E0 admitidos,
cero cierres completos y cero preguntas aprobadas. La liberación
de los workers consta en sus recibos. La publicación del frontend
ordinario, las ocho combinaciones y la activación de Atlas siguen
sujetas al cierre integrado y a la calificación operativa. El
cotejo en lectura de los 49 activos se conserva como evidencia
del estado preparado del paquete.
[Estado de la acreditación](TFG_COMPLETION_ROADMAP.md#2026-12-03--recuperación-de-los-tres-e0-y-control-de-dialoguevpr).

### Entrega preparada para el frontend y la base operativa

La copia de preparación incluye el build Vite, SHA-256 de los
archivos, las ocho solicitudes con `modules` independientes y el
contrato de aceptación por recibo de backend. Pasaron 76 pruebas del
frontend y las ocho solicitudes en una instancia FastAPI con adaptador
de prueba. El recurso de salud del servicio 8080 respondió `ready`
para diálogo supervisado. Los servicios de observador y supervisor
seguían en custodia. El inventario y el intermediario aún figuraban
como ausentes.
Matriz y build (evidencia local) ·
Comprobación de la base (evidencia local).

La entrega vincula el instalador, el índice previamente auditado
de 49 activos y los criterios pendientes de aceptación instalada.
El egreso del observador, su cuenta y cuota, la activación del
supervisor operativo y las ejecuciones en 8080 dependen de aceptación
administrativa y de la acreditación integrada. El ensayo local de
A1 usó un enunciado de observación archivado. La revisión automática
vetó publicar la referencia privada en el servicio externo de Codex
sin permiso específico de destino. El perfil científico de observación
con egreso restringido sigue pendiente.

### Estado verificable de la entrega administrativa

| Etapa | Artefacto | Evidencia para aceptar |
|---|---|---|
| Instalación de la base | [Instalador e índice](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa) | 49 huellas verificadas. Comprobar inventario, intermediario, sockets y denegación desde otro cgroup después de instalar. |
| Aprovisionamiento operativo | [Registro, destinos y reversión](#alcance-administrativo-y-reversión-que-deben-sellarse) | Sellar los destinos efectivos del publicador, el registro y la frontera de egreso. Usar una reserva de aceptación propia. |
| Autenticación y cuota | [Procedimiento del titular](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) | Verificar la huella del CLI, la identidad `atlas-observer`, el inicio de sesión y las ventanas de uso desde el namespace previsto. |
| Aceptación y reversión | [Criterios efectivos](#criterios-de-la-próxima-validación-efectiva) · [Retirada por objeto](#activación-pendiente-de-atlas-y-reversión) | Ejecutar una sonda de aceptación sin inferencia, acreditar la retirada del cgroup y la liberación, y cotejar el diario de altas antes de revertir. |
| Frontend | [Preparación de 8080](MVP_PGX_DEPLOYMENT.md#publicación-acotada-del-perfil-híbrido-en-8080) | La validación privada exige ocho variantes con sus etapas supervisadas, sus liberaciones y el Top-10 final. |

El cotejo en lectura verificó los 49 activos, la salud de 8080 y el
estado de custodia de supervisor y observador. Inventario e intermediario
figuran sin instalar. Quedan pendientes la configuración efectiva de
egreso, la sesión y cuota del observador, y la aceptación desde las
unidades instaladas.
Recibo de lectura (evidencia local).

### Punto de intervención administrativa

La instalación y reversión de la base tienen un SHA-256 fijado como
identificador de artefacto y comandos reproducibles. Durante una
intervención autorizada, ejecutar el bloque de instalación y `verify` desde
la cuenta `dataai`. La reversión usa el mismo SHA-256 y su diario. Inventario
e intermediario figuraban ausentes en la lectura del 3 de diciembre.
[Instalación, aceptación de la base y reversión](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa).

El aprovisionamiento del supervisor y del observador requiere una entrega
sucesora con los fragmentos efectivos, la configuración del broker, una
reserva de aceptación sin inferencia, el namespace y resolver aprobados,
los destinos HTTPS, dos destinos de prueba de denegación y un diario de
reversión. El índice de la base carece de esas piezas. Los siguientes
comandos se ejecutan solamente con los archivos de esa entrega sellados.
Las variables apuntan a rutas absolutas de la entrega aprobada.

```bash
set -euo pipefail
sudo /usr/bin/systemd-analyze verify "$atlas_supervisor_unit" "$atlas_observer_unit"
sudo /usr/bin/python3 -IB "$atlas_release/scripts/pgx_verify_observer_egress.py" \
  "$atlas_egress_config" --check-config
sudo /usr/bin/python3 -IB "$atlas_release/scripts/pgx_publish_reserved_operation.py" \
  "$atlas_acceptance_reservation_config"
```

La comprobación de egreso completa se incluye como `ExecStartPre` del
observador sucesor con ese mismo `atlas_egress_config`. El comando dentro
del fragmento debe ejecutarse con UID 995 y la red y el resolver de
servicio. El inicio de sesión individual y la sonda de cuota usan el
binario de la base y el namespace admitido.
[Comandos de autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado).

Tras aplicar los archivos de la entrega sucesora, verificar sus PID,
cgroups, egreso, reserva, retirada y liberación antes de aceptar. La
prueba del supervisor y los workers debe ejecutar
`pgx_probe_operational_channels.py --uid 1000` desde sus contextos
efectivos. Una ejecución desde la terminal del operador brinda otro
contexto. El criterio de retorno exige restaurar primero las dos unidades
de custodia mediante el diario sucesor y cotejar su estado antes de
revertir la base. El bloqueo actual incluye la ausencia de esa entrega
sellada y de su autorización de instalación.
[Criterios efectivos](#criterios-de-la-próxima-validación-efectiva) ·
[Secuencia administrativa y reversión](#activación-pendiente-de-atlas-y-reversión).

### Entrega sellada para revisión de red

El titular solicitó preparar la revisión de red. El paquete contiene
las fuentes del broker y los adaptadores, la publicación protegida,
los dos fragmentos de la base, la sonda de egreso y la consulta de
cuota. El inventario de la base se referencia por su SHA-256 previo.
El manifiesto de revisión es
`7b5387e780ea67e6c0cb220384cc358d1399edd0991f47d15b758dfb6f608a2d`.
Paquete ZIP (evidencia local) ·
Manifiesto (evidencia local) ·
Campos para revisión (evidencia local).

La revisión debe aprobar el aprovisionador, el resolver y su montaje,
los nombres HTTPS, el aislamiento de la LAN y los dos destinos de
prueba negativa. También debe aportar el recibo de una reserva propia
para una operación de aceptación sin generación. La identidad del
namespace efectivo y la del host se cotejan antes de ejecutar el CLI.
Los nombres propuestos para revisión cubren el servicio y la identidad
de ChatGPT. La conectividad WebSocket y cualquier dependencia adicional
del binario se comprueban dentro de la política aprobada.
[Red de ChatGPT](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps).

Tras aprovisionar las rutas aprobadas, este comando verifica la red
desde UID 995 con el resolver y el namespace de servicio. Usa la copia
root de los archivos sellados en la entrega aprobada.

```bash
set -euo pipefail
atlas_control=/opt/atlas-tfg/releases/operational-control
atlas_egress=/opt/atlas-tfg/etc/observer-egress.json
sudo /usr/bin/python3 -IB "$atlas_control/scripts/pgx_verify_observer_egress.py" "$atlas_egress" --check-config
sudo /usr/bin/systemd-run --quiet --wait --collect --pipe --uid=atlas-observer \
  --property=NetworkNamespacePath=/run/atlas-tfg/observer-netns \
  --property=BindReadOnlyPaths=/opt/atlas-tfg/etc/observer-resolv.conf:/etc/resolv.conf \
  --property=NoNewPrivileges=yes --property=CapabilityBoundingSet= \
  --property='InaccessiblePaths=-/run/docker.sock -/run/systemd/private -/run/user/1000/bus -/run/user/1000/systemd/private' \
  /usr/bin/python3 -IB "$atlas_control/scripts/pgx_verify_observer_egress.py" "$atlas_egress"
```

Separar la aceptación de la base, la aceptación de la red y la
activación del observador. El bloque de autenticación de la guía de
Codex se ejecuta en el mismo contexto de montaje y red aprobado. El
CLI usa código de dispositivo para el login personal. La consulta de
cuota usa `account/rateLimits/read` y registra ventanas de uso sin
iniciar una generación.
[Aprovisionamiento del binario, autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) ·
[Autenticación oficial](https://learn.chatgpt.com/docs/auth#login-on-headless-devices) ·
[App Server](https://learn.chatgpt.com/docs/app-server#6-rate-limits-chatgpt).

La instalación y reversión de la base se ejecutan desde su apartado.
La activación del supervisor operativo espera los archivos definitivos
de servicio, sus montajes y el diario de la intervención revisada. La
reversión operativa restaura primero esos objetos y después permite la
reversión del inventario y el intermediario.
[Comandos de la base](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa).

### Vinculación del ejecutor factorial al supervisor y al observador de sesión

El ejecutor admite `--pgx-runtime-config` en `prepare` y `run`. El archivo
pertenece a root y vincula los puertos de texto, recuperación y pregunta al
supervisor. El manifiesto de campaña incorpora el SHA-256 de ese archivo y
de las fuentes de despacho. La pregunta liberada usa su permiso específico
y el cliente verifica la identidad del observador antes de entregar el
literal. Si el publicador aún no ha emitido el ticket protegido, la sesión
conserva su operación y queda pendiente de autorización.
[Ejecutor](../scripts/run_factorial_runtime.py) ·
[Puerto PGX](../backend/atlas_api/dialogue_pgx.py) ·
[Observador ligado a sesión](../scripts/run_factorial_observer.py).

La configuración del factorial fija `continuous_stability`,
`conditioned_f53` y `f53_profile`. El perfil `gb10_ats_static` admite
`f53_runtime` con ruta y SHA-256 y verifica el archivo al cargarlo. La
ruta condicionada genera sus decisiones deterministas o registra falta
de cobertura. Los menús que requieran selección siguen sujetos a la
calificación del selector en el recorrido ordinario. La orden de
ejecución toma su política de recuperación DQ-Pilot, el monitor y los
runtimes independientes del manifiesto.

El candidato de cotejo visual automático se sella mediante
`vlm_grounding_refiner`, con `path` y `sha256` del refinador. Requiere
`vlm_profile = gb10_ats_joint`, `vlm_worker = joint` y al menos dos
vistas en `vlm_max_views`. El manifiesto fija la ruta, su huella y el
extractor literal de todas las variantes. Antes de emitir una reserva,
el emisor debe cotejar esa configuración y los activos del lote con el
montaje protegido que ejecutará la operación.
[Control V04 y resultado](../fases/05_experimentos/Extractor_Evidencias/README.md#hist-cotejo-automatico-vlm-1212).

La relectura de la calificación del selector verificó dos inferencias
GB10 con entradas sintéticas autorizadas, los SHA-256 de los dos
terminales, sus liberaciones y el prompt exacto de
`f53-conditioned-es-v3-context-instructions`. El caso con un antecedente
produjo una decisión tras 5,89 s de generación. El caso ambiguo se
abstuvo tras 6,07 s. El adaptador rechazó ambas salidas al alterar la
huella de selección. Cinco recorridos ordinarios de desarrollo
registraron `coverage_blocked` y cero decisiones. La vía
`f53-extraction` ensayada en el montaje protegido usa otro contrato.

Para calificar el selector en el flujo ordinario, ligar la reserva de
F5.3 al handoff final, cotejar el esquema de selección y la huella de
su prompt bajo el montaje instalado, y entregar a la admisión común
el terminal nativo, el resultado y la liberación verificada de la
misma operación. El control de identidad requiere rechazar un terminal
de otro handoff o menú. El control funcional requiere una elección
respaldada, una abstención y el fallback exacto de OSM cuando la
cobertura siga incompleta. La ruta ordinaria devuelve
`F53_SELECTION_UNVERIFIED` si la selección material todavía no tiene
un puerto calificado.
Relectura de terminales y abstenciones (evidencia local).

| Campo de `atlas-factorial-pgx-runtime/v1` | Valor del despliegue aceptado |
|---|---|
| `supervisor_socket` y `supervisor_outbox` | Socket Unix de control y buzón de proyecciones liberadas del supervisor. |
| `supervisor_uid` y `timeout_seconds` | UID efectivo del supervisor y límite del cliente entre 1 y 540 s. |
| `dispatch_bindings` y `dispatch_publisher_uid` | Directorio de tickets por UUID de operación y UID de su publicador. |
| `question_envelopes` y `question_publisher_uid` | Directorio de concesiones por sesión y ronda, con el UID ligado al manifiesto del observador. |
| `authority_sha256` | Huella de la autorización compuesta que figura en los tickets protegidos. |

Tras aceptar la red y autenticar la cuenta, el operador congela el
manifiesto del observador bajo su UID, con el archivo privado y el binario
sellados. Las variables del bloque proceden del despliegue aceptado.

```bash
/usr/bin/python3 -IB "$atlas_release/scripts/run_factorial_observer.py" \
  --archive "$atlas_observer_archive" --codex "$atlas_observer_cli" \
  --session-grants "$atlas_session_grants" --grant-publisher-uid "$atlas_question_publisher_uid" \
  freeze --manifest "$atlas_observer_manifest"
```

El arranque del servicio usa el mismo conjunto de parámetros y el SHA-256
congelado en `serve --socket "$atlas_observer_socket" --sha256 "$atlas_observer_sha"`.
Después de la aceptación instalada se puede sellar la preparación factorial
con la configuración protegida y el manifiesto del observador.

```bash
/usr/bin/python3 -IB "$atlas_release/scripts/run_factorial_runtime.py" "$atlas_campaign_dir" \
  --profile "$atlas_profile" --profile-sha256 "$atlas_profile_sha" prepare \
  --cohort "$atlas_cohort" --runtime-config "$atlas_factorial_runtime" \
  --protocol "$atlas_campaign_protocol" --observer-manifest "$atlas_observer_manifest" \
  --pgx-runtime-config "$atlas_factorial_pgx_runtime"
```

La ejecución requiere la autorización específica del manifiesto sellado,
la cuota real del observador y un margen de cierre que cubra sus tiempos
límite y los del supervisor. El perfil de desarrollo valida el contrato y
la reanudación del factorial con datos sintéticos. La aceptación con
tickets y unidades reales queda pendiente del aprovisionamiento.

## Entrega para la intervención del 4 de diciembre

La intervención del titular del 5 de diciembre ya completó la primera
fila de la tabla. Para la próxima actuación rige el
[orden de reanudación](#orden-de-la-próxima-intervención).

El supervisor y el observador responden desde las unidades de custodia. El
lanzador y el inventario siguen pendientes de instalación. El administrador
puede aceptar la base operativa por separado con el índice de 49 activos y
el instalador sellados. La red, el publicador de la reserva de aceptación y
la activación de las unidades sucesoras se incorporan al manifiesto de esa
intervención con los valores aprobados. La entrega del 4 de diciembre
incluye el delta de cierre de cgroup, la observación continua y la
calificación CPU de desarrollo. ZIP de revisión (evidencia local) ·
SHA-256 del ZIP (evidencia local) ·
[Instalación de la base](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa).

| Responsable | Entrega que permite continuar | Prueba de aceptación |
|---|---|---|
| Administración PGX | Índice instalado, sockets del lanzador e inventario y diario de altas | `verify` del instalador, estado de unidades y salud de 8080 |
| Administración de red | Namespace `/run/atlas-tfg/observer-netns`, un resolutor autorizado, reglas efectivas y dos destinos de prueba bajo control | UID 995, inode de red distinto del host, DNS, TLS 443 y denegaciones LAN y fuera de lista |
| Administración de Atlas | Configuración raíz de `broker`, unidades, montajes, publicador protegido y reserva propia sin inferencia | Publicación vinculada al permiso y montaje, preflight desde unidad efectiva, recibo de retirada y StageLease libre |
| Titular | Autenticación personal del CLI sellado desde el namespace aceptado | Estado de login y ventanas de cuota de `account/rateLimits/read` |

El resolutor se monta en `/etc/resolv.conf` mediante
`/opt/atlas-tfg/etc/observer-resolv.conf`. La configuración de egreso debe
contener su IP, el inode del namespace principal, la lista HTTPS y una
dirección y puerto para cada prueba negativa. Se proponen
`auth.openai.com` para autenticación y renovación y `chatgpt.com` para el
servicio Codex, incluida la conexión WebSocket por 443 cuando la use el
CLI. Son destinos para la revisión de la versión sellada del cliente.
Las dos sondas negativas requieren endpoints controlados y activos para
que el resultado pueda atribuirse a la política. La autorización de
egreso cubre la conexión y el flujo de texto aprobado. El uso de fotos
privadas requiere autorización específica para el destino.
Configuración de revisión (evidencia local) ·
[Requisitos de red del proveedor](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps).

Ejecutar en este orden una vez aprobados y aprovisionados los archivos
del manifiesto administrativo.

1. Usar el recibo de la base aceptada el 5 de diciembre. El instalador
   y su verificación quedan como referencia de esa intervención.
   Recibo (evidencia local).
2. Ejecutar la sonda de egreso desde el UID, el namespace y el montaje de
   servicio. Guardar la salida JSON, con todos los nombres aprobados y dos
   denegaciones. [Comando de comprobación en el namespace](#entrega-sellada-para-revisión-de-red).
3. Validar los fragmentos efectivos, cargar las unidades y publicar la
   reserva aprobada de aceptación. `$atlas_acceptance_reservation_config`
   se obtiene del manifiesto administrativo y apunta a una operación propia
   de preflight sin generación.

   ```bash
   set -euo pipefail
   atlas_control=/opt/atlas-tfg/releases/operational-control
   sudo /usr/bin/systemd-analyze verify /etc/systemd/system/atlas-tfg-{launcher,container-inventory,supervisor,observer}.service
   sudo /usr/bin/systemctl daemon-reload
   sudo /usr/bin/systemctl start atlas-tfg-container-inventory.service atlas-tfg-launcher.service
   sudo /usr/bin/systemctl restart atlas-tfg-supervisor.service
   sudo /usr/bin/python3 -IB "$atlas_control/scripts/pgx_publish_reserved_operation.py" \
     "$atlas_acceptance_reservation_config"
   /usr/bin/systemctl show atlas-tfg-{launcher,container-inventory,supervisor,observer}.service \
     --property=Id,LoadState,ActiveState,User,Group,MainPID,ControlGroup --no-pager
   ```

4. Con el supervisor y los servicios auxiliares activos, completar la
   autenticación personal y la sonda de cuota desde el contexto aprobado
   del observador. El modo de generación del observador exige el recibo de
   presupuesto al iniciar. Con ese requisito acreditado, activar la unidad
   sucesora y recabar el recibo de una pregunta de sesión autorizada.
   [Comandos para autenticación y cuota](../fases/04_integracion_ia/Observador/README.md#comandos-para-el-titular-después-del-aprovisionamiento-autorizado) ·
   [Vinculación del observador al ejecutor](#vinculación-del-ejecutor-factorial-al-supervisor-y-al-observador-de-sesión).

   ```bash
   sudo /usr/bin/systemctl restart atlas-tfg-observer.service
   /usr/bin/systemctl show atlas-tfg-observer.service \
     --property=Id,ActiveState,User,Group,MainPID,ControlGroup --no-pager
   ```

5. Probar desde las unidades efectivas la publicación protegida, la denegación
   de los gestores generales, la conciliación y la retirada del cgroup. El
   criterio de aceptación exige StageLease libre, salud de 8080 y Centro E0
   preservado. Ante rechazo, restaurar las unidades, la red y los montajes
   registrados en el diario de esta intervención. La base instalada
   dispone de un diario propio para una intervención independiente.
   [Criterios efectivos](#criterios-de-la-próxima-validación-efectiva) ·
   [Reversión por objeto](#activación-pendiente-de-atlas-y-reversión).

La aceptación instalada y la cuota efectiva siguen abiertas. La decisión
de lanzar las 400 filas corresponde a una autorización posterior sobre el
manifiesto científico concreto.

### Cotejo de la entrega y perfil CT2L CPU

El índice de 49 activos y el ZIP del 4 de diciembre conservan sus sumas
verificadas. La instalación de la base sigue `check`, `install` y `verify`.
El ZIP es el material de revisión para la aprobación de namespace, DNS,
egreso y montajes. El publicador exige que la reserva del manifiesto
aprobado y el paquete de la operación coincidan.
[Base y reversión](#entrega-administrativa-de-la-base-y-criterios-de-aceptación-operativa) ·
[Comando de comprobación de egreso](#entrega-sellada-para-revisión-de-red).

El manifiesto sucesor del perfil común debe fijar la entrada CPU del
montaje `ct2l-text` y su huella, con `"cpu":true` y un enlace de solo
lectura al worker cualificado. La configuración de despacho raíz añade
`"retrieval_profile":{"device":"CPU","dtype":"float32","threads":4}`.
El frontend y el ejecutor factorial usan el mismo adaptador para comprobar
el perfil en la proyección liberada. El comando de ejecución de campaña
requiere ese perfil protegido en su configuración de Atlas. La prueba local cotejó el plan, el
montaje sin dispositivos CUDA y las 1.671 filas de una ejecución CPU real
ya liberada. La aceptación del flujo desde las unidades instaladas sigue
pendiente. Cotejo (evidencia local) ·
[Configuración del frontend](MVP_PGX_DEPLOYMENT.md#integración-posterior-del-puerto-protegido).

La entrega de instalación conserva el mismo índice. La calificación
posterior de VLM se hizo en el controlador privado de desarrollo con
el worker GB10 BF16, MLP de 256 y reutilización del procesador y de los
datos de tokenización. Los terminales de V03 y V04 acreditan la
liberación con ese perfil. El acceso interactivo protegido instalado
debe calificar su alcance para F5.3 y VLM además de Qwen, CT2L y
DQ-Pilot. La aceptación del puerto de desarrollo requiere un
despachador general y la publicación protegida de sus permisos.
V03 (evidencia local) ·
V04 (evidencia local) ·
[Publicación en 8080](MVP_PGX_DEPLOYMENT.md#resultado-de-la-recuperación-de-v03-y-v04).

La lectura al cierre confirmó supervisor y observador activos en custodia,
lanzador e inventario ausentes y el servicio previo de 8080 disponible.
La validación privada 8/8 y la candidata reversible comprobada se pueden
usar como referencia tras instalar los canales protegidos.
Estado de las unidades (evidencia local) ·
Salud de 8080 (evidencia local) ·
[Candidata reversible](MVP_PGX_DEPLOYMENT.md#candidata-reversible-verificada).
