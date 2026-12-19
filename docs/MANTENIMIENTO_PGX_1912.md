# GB10 y conciliación de Atlas en PGX

**Procedimiento preparado, sin autorización de intervención.** Este resumen público omite la identidad operativa del host, los paquetes de administración y los originales de custodia. El procedimiento completo se conserva en PGX.

## Resultado del segundo lector administrativo

**19 de diciembre de 2026. Se cierra el diagnóstico no disruptivo con GB10 bloqueada.** No se ha identificado un trabajo, un contexto CUDA ni un residuo liberable del TFG que explique por sí solo el 96 %. La reserva de E0 es un registro de la operación interrumpida. Borrarla perdería la trazabilidad y no acreditaría reposo.

El titular ejecutó el lector de huella `7beafb2782d01d1d9c52bf27804d370feef0a7f60df15646668e83e4e86e6ca9`. Comunicó dos índices íntegros del mismo arranque, iniciados a las 11:57:32 y 11:58:13 CET. En las seis muestras los conjuntos de PID reconocidos por `lsof` y `fuser` coincidieron con persistencia y el supervisor. A las 12:58, systemd situó el inicio de ambos procesos antes de las capturas, el 14 y el 18 respectivamente, con cero reinicios contabilizados. [NVIDIA documenta el uso de descriptores por persistencia](https://docs.nvidia.com/deploy/driver-persistence/latest/persistence-daemon.html). Un descriptor abierto no demuestra que se estén ejecutando kernels.

| Dato del titular o del archivo previo | Interpretación y límite |
|---|---|
| Un aviso FUSE y otro de información incompleta por muestra | Limitación de visibilidad de `lsof`. El resumen clasifica líneas por palabras y no identifica el montaje ni garantiza exhaustividad. |
| Una línea sin clasificar de `fuser` por muestra | Con `psmisc 23.7-1build1`, cuatro ficheros ordinarios propios con rutas de 15, 18, 19 y 28 caracteres reprodujeron cuatro filas del único PID y una línea adicional con solo la ruta de 28 y dos puntos. La ruta absoluta del nodo de capacidades cap2 abierto por el supervisor tiene 28 caracteres. Es una explicación probable de formato. Falta ver la línea privada para confirmarla. |
| Una fila DRM por captura | El lector cuenta líneas. No distingue una cabecera de un cliente. |
| 23 y 30 filas de actividad 96/0, sin PID en pmon, sin Xid comunicado | En el contraste archivado de las 11:59 hubo 108 consultas sin clientes de cómputo, MPS o gráficos. Los 7.668 valores de ventanas solapadas no son observaciones independientes. Se detectaron saltos de tiempo en 3 de 17 intervalos con conexión fija y 17 de 17 renovándola. |

La [utilización de GPU](https://docs.nvidia.com/deploy/nvidia-smi/index.html) mide tiempo de ejecución en el periodo de muestreo. El reloj anómalo limita su interpretación. Siguen abiertas la telemetría errónea y una posible actividad interna sin progreso. El salto registrado precedió en 292 ms a la salida del trabajador por SIGTERM y persistió durante la parada previa de otro consumidor. La [corrección de NVIDIA 580.196.07](https://docs.nvidia.com/datacenter/tesla/tesla-release-notes-580-196-07/index.html) describe el 100 % tras SIGINT. No hay identificación causal de ese defecto en este equipo.

Mantener el controlador, los servicios, las protecciones y la reserva. No repetir el muestreo. Para el eventual mantenimiento, administración podrá comprobar localmente solo la línea sin PID, el texto FUSE y la fila DRM de los dos originales. Si aparece un cliente adicional, identificar a su responsable antes de intervenir. No pedir otra ejecución del lector al titular.

## Continuidad de Atlas

1. **Mismo arranque.** Conservar la identidad del trabajador, su salida, la reserva original y los permisos consumidos. Si vuelve espontáneamente el fondo autorizado, comprobar la identidad y el reposo. Aplicar solo el [cierre ordinario del cuarto intento](PGX_ACTIVACION_OPERATIVA.md#próxima-orden-de-desarrollo-en-pgx) bajo su propia autorización. No recrear el contexto previo para simular el fondo.
2. **Si se plantea perder el arranque.** Se necesita autorización posterior de administración y de los responsables de las cargas, acceso de recuperación, copia verificada y conformidad de custodia. Antes de perder la unidad transitoria, preservar su identidad, terminación, despacho y diario, permisos, canales, datos de las cuentas, ajustes temporales y proyectos. El ensayo aislado de 1.188 archivos del titular cubre solo parte de ese corte.
3. **Tras un cambio autorizado.** Comprobar el arranque, versiones, reposo y continuidad de servicios. El administrador y custodia deben validar separadamente las pruebas de origen y del nuevo arranque. Usar el procedimiento local entre arranques. Si falla el reloj, reaparece el 96 % o faltan evidencias, conservar la reserva y escalar a soporte.
4. **Conciliación y prueba.** Exigir el recibo de una sola liberación del E0 interrumpido, sin salida generada, y relectura idéntica. Sería la sexta liberación de V07, todavía sin cierre de la variante. Verificar los canales y 8080. No volver a presentar permisos consumidos. La [franja de desarrollo](PGX_ACTIVACION_OPERATIVA.md#intervención-única-para-la-franja-estable) y la calificación de campaña tienen autorizaciones separadas.
