# Coste del diálogo exterior en GB10 y condiciones de residencia

## Mediciones de desarrollo en PGX

**Cierre del 17 de diciembre a las 12:11 CET.** El [estimador](../fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py) se ejecuta con `--planning`. La sección `protected_development` separa los siete tiempos medidos de los costes de planificación. Cada tiempo corresponde a un único cierre en la misma consulta de desarrollo. Los vetos previos, la renovación de permisos y los intervalos entre sesiones quedan fuera. Las ocho ramas por descripción se ejecutan en serie.

| Variante | Segundos hasta el cierre | Observación |
|---|---:|---|
| V01 | 154,376477 | E0 |
| V02 | 157,649241 | E0 y OSM |
| V03 | 307,696003 | Lote físico de cuatro vistas |
| [V04](EXPERIMENTS.md#v04-con-lote-visual-y-cierre-del-bloque-de-desarrollo) | 338,335001 | OSM y lote físico de cuatro vistas |
| V05 | 1.791,395077 | Una respuesta recuperada, dos nuevas |
| V06 | 1.721,276282 | Tres respuestas recuperadas y OSM |
| V07 | Sin cierre | Extrapolación de V05 y un lote visual |
| [V08](EXPERIMENTS.md#v08-con-retorno-al-orden-de-osm) | 1.708,172880 | Tres respuestas recuperadas, OSM y retorno conservador sin inferencia visual |

El coste de las entregas de caché se sustituye por el de los intercambios originales. El lote visual medio de V03 y V04 ocupa **154,840375 s** desde el traspaso hasta el sello. Para presupuestar 200 lotes se añade ese tiempo una vez a V08, que cerró sin lote. Se usa también como suplemento para V07. En la política compartida se mantienen dos prefijos, seis transferencias de 5 s por descripción y todos los pasos OSM y visuales. Los dos escenarios mantienen el 15 % de margen sobre las 50 descripciones.

| Política | Servicio con 200 lotes | Con margen | Si las 50 V08 vuelven a omitir el lote, con margen | Máximo de generaciones del observador |
|---|---:|---:|---:|---:|
| Independiente | 116,25 h | **133,68 h** | 131,21 h | 600 |
| Dos prefijos con equivalencia y permiso acreditados | 36,49 h | **41,96 h** | 39,48 h | 150 |

Los 128,25 y 39,70 h del día 15 quedan como referencia histórica. La repetición del mismo retorno de V08 ilustra sensibilidad, sin estimar la frecuencia que tendrá en la campaña. [La comparación de las siete sesiones](EXPERIMENTS.md#comparación-de-los-cálculos-independientes) conserva diferencias en las entradas. Planificar con ejecución independiente. La espera por cuota es desconocida. Los porcentajes de la cuenta incluyen el trabajo de desarrollo y no permiten inferir el coste de una respuesta.

**Actualización con cinco cierres a las 11:37 CET.** [V06](EXPERIMENTS.md#v06-con-osm-y-tres-entregas-recuperadas) duró 1.721,276282 s. La recuperación de las tres respuestas ocupó 0,031871 s en total. [V03](EXPERIMENTS.md#primer-lote-vlm-protegido-con-v03) duró 307,696003 s. Se emplean sus 153,251487 s desde el traspaso hasta el sello como coste provisional de los otros lotes visuales. Se excluye la primera V04, que no llegó a lanzar su lote. Con el ajuste por los intercambios frescos y las hipótesis del corte anterior, el caso independiente ocupa 116,76 h y **134,28 h** con margen. Con equivalencia acreditada serían 36,40 h y **41,86 h** respectivamente. V04, V07 y V08 siguen extrapoladas.

**Corte del 17 de diciembre a las 11:00 CET.** El [estimador](../fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py) con `--planning` devuelve `protected_development`. Conserva también los escenarios del día 15 en `scenarios`. La nueva cuenta emplea un cierre protegido por variante observada. La medición de V05 incluye el tiempo desde la autorización hasta el sello.

| Variante | Duración medida en segundos | Observación |
|---|---:|---|
| [V01](EXPERIMENTS.md#retirada-de-v01-sin-arranque-y-cierre-del-control-de-texto) | 154,376477 | Texto y recuperación |
| [V02](EXPERIMENTS.md#cierre-de-v02-y-entorno-del-planificador-visual) | 157,649241 | Incluye OSM |
| [V05](EXPERIMENTS.md#primera-v05-protegida-completa-con-terra-low) | 1.791,395077 | Q1 recuperada, Q2 y Q3 nuevas |

Se reemplaza el coste de cada respuesta recuperada por el de su intercambio original, incluida la comprobación de cuenta. Para Q1 se midieron 0,011550 s y 11,249031 s respectivamente. Los otros dos intercambios de Terra Low duraron 11,623048 y 10,847918 s. La latencia de generación se [contabiliza aparte](EXPERIMENTS.md#contraste-privado-de-las-tres-respuestas-de-terra-low).

Con tres ramas cerradas, se estiman las otras cinco añadiendo al prefijo 5,140709 s por OSM y 144,160931 s por lote visual cuando corresponde. El caso de reutilización presupone 5 s por transferencia y mantiene 200 verificaciones OSM y 200 lotes visuales. Se suman los ocho costes por descripción, se multiplican por 50 y se añade un 15 % de margen.

| Política | Servicio | Con margen | Respuestas nuevas como máximo |
|---|---:|---:|---:|
| Independiente | 116,99 h | **134,54 h** | 600 |
| Dos prefijos equivalentes, si se acreditan | 35,89 h | **41,28 h** | 150 |

La proyección no incluye esperas de cuota, intervenciones administrativas ni interrupciones largas. Las ocho ramas del bloque de desarrollo comparten una entrada. Una sola escena no permite estimar la variabilidad entre descripciones. La reutilización depende de una equivalencia aún pendiente.

## Repetibilidad de los rankings ordinarios de desarrollo

El 16 de diciembre se realizó un cotejo retrospectivo (evidencia local) de 33 sesiones de desarrollo del 8080, incluidas las interrupciones. El lector sin despacho (evidencia local) verifica dos índices, las 33 huellas de sesión y, para cada par comparable, la cadena de estados, propuestas y revisiones. No se repitieron inferencias ni se abrió la cohorte oficial.

| Corte común | Pares con ambas salidas | Coincidencia exacta observada |
|---|---:|---|
| E0 | 27 | Texto efectivo, tokens, catálogo, perfil, reserva de 50 y 1.671 registros completos en 27/27 |
| E1 | 6 | Pregunta, respuesta, turno y los mismos controles del ranking en 6/6 |
| E2 | 1 | Los mismos controles en 1/1 |
| E3 | 0 | Sin contraste posible |

Se encontraron 43 pares por igualdad del literal inicial. Los 27 con E0 proceden de **siete literales** y comparten sesiones entre comparaciones. Las frecuencias describen estas repeticiones correlacionadas. Al comparar la parte de los estados que queda tras verificar y separar el identificador de consulta y las huellas derivadas de contexto y propuesta, coincidieron los contenidos. Las huellas íntegras de estado fueron diferentes. Los registros de panel comparables diferían en su directorio. Se conservaron todos los campos originales y las comprobaciones del ejecutor.

Solo siete pares tenían dos entregas completas. Cuatro repetían el mismo brazo y tres cruzaban V01 con V05, con distinta política de continuación del diálogo. Ninguna pareja completa compara brazos diferentes dentro del mismo nivel de diálogo. Ninguna aporta los tres intercambios protegidos. **No se habilita reutilización.** Se mantiene la previsión de 128,25 h, 600 respuestas principales y 30 GiB provisionales. Las 39,70 h y 150 respuestas requieren cotejar los dos grupos de prefijos y los refinadores en el bloque protegido. La duración de las admisiones fallidas no mide una operación del modelo.

### Comparación de contenido y solicitudes de E0

El [contraste de E0](../fases/06_analisis_documentacion/latencia_factorial.py) comprueba ambos historiales y su procedencia antes de separar los campos derivados de la identidad. Requiere que la revisión, el contexto, el texto, el catálogo, el ranking y el resultado del trabajador concuerden dentro de cada expediente. En los 27 pares comparables coincidieron los resultados textuales, el contenido de los historiales hasta E0, la consulta, los tokens nativos, las puntuaciones completas y la reserva. En los 27 eran diferentes tanto la huella de entrada textual como la de recuperación. En 21 pares coincidían las políticas observadas y en seis cambiaba la continuidad del diálogo, incluidos los tres contrastes completos entre V01 y V05. Son los mismos expedientes ordinarios de la tabla anterior.

El [contraste sintético](EXPERIMENTS.md#contraste-factorial-con-y-sin-reutilización) reproduce la diferencia en V01 y V05 y deja explícito que no acredita tokens nativos. Se rechazó alterar el estado de consulta, el sello de revisión, la liberación y la marca de uso de GT. Un resultado repetido no permite presentar el recibo de una operación para otra identidad. Se conservan dos pares iniciales distintos y tres posteriores en el escenario de cinco pares por caso.

## Desglose protegido de E0 del 16 de diciembre

Se enlazaron la operación, el plan, el registro de estabilidad, el monitor, el veredicto nativo, la liberación y el terminal. El intervalo exterior aproxima la ocupación desde el registro del lanzador hasta la escritura del terminal según las marcas de modificación locales. Los temporizadores internos de estabilidad y de modelo usan el reloj del proceso. Están incluidos en ese intervalo.

| Operación física | Intervalo exterior (s) | Espera de estabilidad (s) | Comprobación nativa del registro de estabilidad (s) | Trabajo del modelo (s) | Resultado |
| --- | ---: | ---: | ---: | ---: | --- |
| Qwen inicial | 84,026 | 31,668 | 10,727 | 10,185 de generación | Veto al liberar |
| Qwen posterior | 87,224 | 34,043 | 10,834 | 9,954 de generación | E0 admitido |
| CT2L posterior | 24,446 | Sin registro equivalente | Sin registro equivalente | 5,737 del proceso | Veto al cerrar la telemetría |

Qwen produjo 52 tokens a partir de 493 en cada ocasión. Cada registro de estabilidad tiene 33 muestras y pasó sin reutilización. En el segundo, la comprobación y la espera ocuparon conjuntamente 44,877 s. Transcurrieron 7,700 s entre operaciones y 119,370 s hasta el segundo terminal de esa sesión. CT2L dedicó 5,483 s a la preparación. Para evaluar una optimización interesa separar la preparación local de la espera de seguridad. Mantener el requisito de estabilidad, el control de presión y el cierre firmado.

| Segundo intento | Muestras de memoria válidas / total | Máximo observado del grupo (bytes) | Archivos de paquete y estado nativo | Tamaño lógico (bytes) |
| --- | ---: | ---: | ---: | ---: |
| Qwen | 26 / 27 | 1.776.545.792 | 34 | 1.540.033 |
| CT2L | 7 / 8 | 354.119.680 | 17 | 445.638 |

Los máximos muestreados no permiten inferir el pico real. El espacio asignado en esos 51 archivos suma 2.109.440 bytes. Faltan, entre otros, el estado central, el material de entrada y todos los pasos posteriores del diálogo. Las dos sesiones llegaron al cierre sin llamadas al observador. Ninguna completó un E0 admisible de extremo a extremo. Se conservan las hipótesis de 128,25 h y 39,70 h para los extremos de reutilización. Faltan recorridos completos comparables para revisar esas cifras.

Primera sesión (evidencia local) · Segunda sesión (evidencia local) · Controles de estabilidad (evidencia local)

En la [tercera sesión](EXPERIMENTS.md#primer-ranking-protegido-de-v05), ambos terminales fueron admisibles. Qwen tardó 85,998 s desde el registro, incluidos 10,191 s para generar 52 tokens. Tras 6,916 s de transición, CT2L tardó 25,354 s, de los que 5,790 s corresponden al proceso. El intervalo total hasta E0 fue de **118,269 s**. Quedan fuera el panel de Q1, la pregunta y la revisión.

Se observaron 27 de 28 y 8 de 9 muestras de memoria válidas, con máximos de 1.775.677.440 y 435.613.696 bytes respectivamente. El mínimo disponible del host fue de 105,225 GiB. Las muestras válidas registraron cero bytes de intercambio del proceso. Los 51 archivos del mismo perímetro ocuparon 2.113.536 bytes asignados. Una trayectoria interrumpida en Q1 todavía no permite ajustar las previsiones de los bloques completos.

La [cuarta sesión](EXPERIMENTS.md#generación-protegida-y-veto-previo-a-la-revisión) alcanzó el primer terminal nativo de DQ. Las tres liberaciones concuerdan con los terminales y con los registros de memoria. El intervalo desde la primera inscripción hasta el cierre nativo de la pregunta suma **239,425 s**. La validación posterior rechazó la pregunta.

| Operación | Transición previa (s) | Intervalo exterior (s) | Tiempo interno (s) | Muestras válidas / total |
|---|---:|---:|---:|---:|
| Qwen E0 | — | 88,174 | 10,182 de generación | 27 / 28 |
| CT2L E0 | 6,745 | 25,665 | 5,811 del proceso | 8 / 9 |
| DQ Q1, intento 1 | 24,157 | 94,684 | 20,992 del proceso | 26 / 27 |

E0 ocupó 120,584 s. DQ registró una carga y una generación, sin reintentos internos ni sustituciones. El intervalo previo a DQ incluye la preparación del panel. Los 95 archivos del perímetro ocuparon 4.124.672 bytes asignados. Faltan la revisión independiente, el observador y las tres recuperaciones posteriores para estimar la duración real de V05.

## Primer intercambio protegido

En la [V05 de las 00:11 del 17 de diciembre](EXPERIMENTS.md#primer-intercambio-completo-y-control-de-redundancia-de-q2), el primer registro de lanzamiento y los terminales dan estos intervalos consecutivos. Se incluyen las esperas entre procesos. Las duraciones internas ya están incluidas en cada fila.

| Tramo | Intervalo (s) | Detalle interno (s) |
|---|---:|---|
| Inicio de Qwen a CT2L E0 liberado | 119,628 | Generación 10,264 y recuperación 5,744 |
| Fin de E0 a liberación del tercer DQ de Q1 | 394,573 | Generaciones 21,264, 20,237 y 20,099. Primera revisión 23,981 |
| Desde ese DQ hasta el registro de Qwen E1 | 61,093 | Segunda revisión 28,238. Incluye observación y coordinación |
| Qwen y CT2L E1 | 106,226 | Generación 3,818 y recuperación 5,790 |
| Fin de E1 a liberación del primer DQ de Q2 | 125,720 | Generación 20,963 |

El acumulado a E1 fue **681,520 s** y al último terminal **807,239 s**, con ocho inferencias de Qwen textual, CT2L o DQ en conjunto, dos revisiones separadas y una respuesta nueva. El registro acotado (evidencia local) mide 12.255.232 bytes asignados solo en los paquetes y directorios de estado nativos. Los 61,093 s incluyen varias tareas y no estiman por sí solos la latencia de Terra. La sesión terminó en Q2. El presupuesto siguiente continúa siendo provisional.

### Recuperación de Q1 y coste de la detención en Q2

En la [continuación de las 00:41](EXPERIMENTS.md#coincidencia-del-cierre-cuda-con-una-lectura-de-ocupación) los nueve terminales nativos (evidencia local) suman 892,428 s desde el registro inicial, incluidos los intervalos entre operaciones. E0 necesitó 120,742 s. El tercer DQ de Q1 terminó a los 488,209 s. E1 quedó liberado a los 654,524 s. El primer intento de Q2 terminó a los 773,317 s y el segundo, vetado, añadió 119,112 s. Las dos revisiones de Q1 duraron 25,016 y 28,212 s, ya incluidas en el total.

Se repitieron físicamente el texto, la recuperación, los paneles y la generación de preguntas. Solo se heredó la respuesta de Q1. El intercambio recuperado empleó 0,008571 s y ninguna inferencia de Terra. Contar los 6,053887 s de generación exclusivamente en la sesión inicial. Los 14.258.176 bytes asignados corresponden a los paquetes y estados nativos medidos. Conservar la estimación previa hasta disponer de una trayectoria completa representativa.

## Presupuesto reproducible por variante

Desde la raíz se puede reconstruir el presupuesto con los agregados de desarrollo disponibles el 15 de diciembre. La opción `--planning` del [estimador](../fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py) funciona sin expedientes, imágenes, credenciales ni modelos.

```bash
python3 -B fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py --planning
```

El coste incremental previsto en segundos excluye el margen. La columna con reutilización supone que V01 aporta el prefijo E0 de los controles y V05 aporta la trayectoria E0–E3 de los diálogos. Las ramas herederas incluyen 5 s de traspaso. Para reconstruir el tiempo desde la descripción en una rama heredera hay que sumar la duración del prefijo de origen.

| Variante | Independiente (s) | Si se comparten los dos prefijos (s) |
|---|---:|---:|
| V01 | 148,96 | 148,96 |
| V02 | 154,10 | 10,14 |
| V03 | 293,12 | 149,16 |
| V04 | 298,26 | 154,30 |
| V05 | 1.709,13 | 1.709,13 |
| V06 | 1.714,27 | 10,14 |
| V07 | 1.853,29 | 149,16 |
| V08 | 1.858,43 | 154,30 |

En 50 bloques independientes se presupuestan 1.000 operaciones de Qwen y otras tantas de CT2L, 1.600 intentos DQ, 600 revisiones, 600 paneles y hasta 600 respuestas nuevas. Con los dos prefijos equivalentes serían 250, 250, 400, 150, 150 y 150, más 300 traspasos. Ambas hipótesis mantienen 200 verificaciones OSM literales en CPU y 200 posibles lotes de VLM si hay vistas. Un lote puede reunir varias tareas.

Con ocho intentos y tres revisiones por diálogo y 30 s por respuesta, la reserva de recuperación del 15 % representa 16,73 h sobre 111,52 h o 5,18 h sobre 34,52 h. Se planifica con **128,25 h** hasta demostrar la equivalencia necesaria para **39,70 h**. Los tiempos de espera por cuota siguen sin medirse. Véanse los [supuestos por etapa y el espacio de trabajo](#qué-prefijo-explica-la-diferencia-de-tiempo) y el cálculo local (evidencia local).

## Sensibilidad a la latencia de Terra

El 16 de diciembre se cronometró [una generación visual sintética](EXPERIMENTS.md#activación-de-terra-en-pgx) bajo UID 995. Fueron 9,392 s de llamada y 12,030 s entre las lecturas de cuota que la rodearon. La pregunta incluía un antecedente fijo. Faltan latencias de diálogo con fotografía real, revisión, coordinación entre servicios y recuperación.

| Reutilización condicional | Respuestas principales | Plan anterior con 30 s por respuesta | Sensibilidad con 9,392 s |
|---|---:|---:|---:|
| Ninguna | 600 | 128,25 h | 124,30 h |
| Solo E0 sin diálogo | 600 | 121,35 h | 117,40 h |
| Solo diálogo común | 150 | 46,59 h | 45,61 h |
| Ambos prefijos | 150 | 39,70 h | 38,71 h |

Cálculo reproducible (evidencia local) y resultados (evidencia local). Se sustituye únicamente la duración supuesta por respuesta y se conserva el 15 % de margen. Cada segundo adicional cuesta 11,5 minutos para 600 respuestas y 2,875 minutos para 150. Hasta medir un bloque protegido conviene reservar el escenario sin reutilización del plan anterior y prever las esperas por disponibilidad de cuota.

Con el volumen de la única consulta, 150 llamadas equivaldrían a 1.742.550 tokens de entrada y 3.300 de salida. Para 600 serían 6.970.200 y 13.200. El tamaño del contexto real, la caché y el coste por llamada pueden cambiar. Dos lecturas iguales del 89 % no identifican un coste por pregunta, la capacidad semanal restante ni el número de ventanas necesarias. La estimación excluye cualquier compra de créditos.

**Alcance del 16 de diciembre tras activar v11.** La [prueba del adaptador](../tests/test_factorial_runtime_adapter.py) conserva ocho identidades distintas, dos entradas E0, tres preguntas del diálogo común y cuatro ejecuciones del módulo visual en un escenario artificial. Verifica los recibos heredados y el rechazo al sustituir el expediente de origen. La [apertura de Centro](EXPERIMENTS.md#controlador-exterior-y-suministro-nativo-en-pgx) quedó en espera de autorización. Sin tiempos por variante o bloque, consumo de cuota, latencia, memoria, GPU, almacenamiento incremental o coste de reanudación del recorrido protegido. Los bytes de la caché temporal y el tiempo del conjunto de pruebas se excluyen del cálculo de campaña.

**Validez del diseño.** Es defendible compartir un diálogo para comparar las ramas posteriores condicionadas al mismo historial y estado liberado. Las respuestas compartidas no son observaciones independientes de variabilidad del modelo. Mantener el emparejamiento por ubicación, las ocho salidas y la procedencia común. La reutilización exige verificar cada literal, historial, decisión, perfil, reserva, terminal y recibo. Una divergencia impide el aprovechamiento. Si faltan concesiones para un diálogo nuevo, se pausa la fila. El objetivo de 600 s sigue siendo orientativo.

## Decisión del titular al cierre del 13 de diciembre

**Punto 8 cerrado con limitación documentada.** La consulta nueva con DQ-Pilot efectivo tardó **1.045,20 s**, la nueva con fallback **850,32 s** y la reutilización completa **474,19 s**, desde registro a Top-10 visible. La meta de 600 s sigue incumplida en consulta nueva y queda como objetivo de optimización. Se mantienen etapas separadas, supervisión, MemoryGuard, StageLease, DQ56, PSI, cgroups, watchdog, preflight, postflight y Atlas. Ni PR 1 ni la evaluación dependen de alcanzar ese tiempo.

Se aplazan C3 E1 y la residencia conjunta. Conservar parche corregido (evidencia local), planes (evidencia local), resultados y propuestas para una autorización posterior. La [evaluación de latencia por variante](../fases/05_experimentos/Evaluacion_factorial/README.md#latencia-de-las-ocho-variantes) medirá tiempos reales de servicio y distinguirá los casos que comparten prefijo. Las marcas de punto abierto que siguen reflejan el estado al medir.

## Cotejo adicional sin despacho · 13 de diciembre

El [contraste reproducible](../fases/05_experimentos/Rendimiento/README.md) verifica la propuesta inerte `de606e05…`, los tres hijos y los identificadores de monitor y liberación. El control **ordinario** de C3 E1 ocupa 169,148 s, con intervalos de 10,761 y 66,282 s. Falta el pico registrado de CT2L. Una muestra de cgroup no sustituye al pico. Entre 580 muestras de planificación, 230 de 550 ventanas móviles superaron el margen complementario. Hubo 318 alertas de memoria libre y 30 de cada contador PSI, con solapamiento. Las ventanas comparten muestras y no son permisos ni estimadores independientes.

La simulación devuelve, tras cero, uno, dos o tres hijos liberados, el siguiente paso de revisión del prefijo (Qwen, CT2L, DQ o revisión externa). Rechaza solapes, pérdida de vigilancia, corte tardío, recibo repetido, hijo en vuelo, publicación prematura y drenaje incompleto. La reversión exige revocar, descargar, conciliar, conservar el prefijo y regresar a reservas separadas con permisos nuevos. Falta observar un aborto físico bajo supervisión, incluida pérdida del monitor en ejecución.

Para el ciclo propuesto, mantener 32/24/32 GiB y 240/240/300 s, una llamada por etapa, 1.080 s totales con 60 s de drenaje, 40 GiB disponibles y revisión separada. Solicitar al emisor una identidad de ciclo y sucesoras vinculadas al resultado anterior. Calificar el muestreo continuo, aislamiento, pico, preflight, watchdog, postflight, retirada y equivalencia antes de compartir una ventana. No se ha habilitado residencia simultánea. El segundo intento DQ de Q1 tuvo 52,09 s de espera y 8,07 s hasta mapeo. Estudiar únicamente permanencia acotada al mismo turno con revisión independiente, topes separados y revocación por evento o plazo bajo un contrato nuevo. No se han medido ahorros.

La consulta completa excede la meta en 445,20 s. Incluso restar aritméticamente los 439,52 s de ventanas posteriores a la cola dejaría 605,68 s. Es un límite ilustrativo que ignora dependencias y no autoriza retirar protecciones. La reutilización total de 474,19 s y el respaldo de 850,32 s quedan separados.

13 de diciembre de 2026. **Punto 8 abierto.** Se mantiene la meta de 600 s entre el registro de la consulta y el Top-10 visible en Chromium. Una respuesta con reutilización íntegra de 474,19 s y la mejor consulta histórica de 971,79 s se conservan por separado.

El [diagnóstico de los seis vetos](#diagnóstico-físico-posterior-a-las-14-h), el [ensayo físico con generación](#control-de-disponibilidad-en-c3) y la [solicitud concreta](#ensayo-propuesto-para-c3-e1) actualizan las referencias históricas que siguen.

## Dos recorridos completos sobre casos conocidos

Se fijaron los dos controles V05 antes de observar sus resultados. El operador hizo el cotejo exterior que faltaba en R2. Se usaron las fichas de respuesta existentes. El tiempo incluye interacción, comprobaciones y esperas. Las preguntas y los trabajos físicos cambiaron. Las diferencias entre recorridos son observaciones emparejadas y carecen de atribución causal.

| Segundos de pared | R2 | C3 |
|---|---:|---:|
| Registro a Top-10 anterior | 1.198,02 | 1.295,82 |
| Registro a Top-10 nuevo | **1.178,94** | **1.276,88** |
| Cambio | −19,08 | −18,94 |
| Exceso sobre 600 | 578,94 | 676,88 |
| Registro hasta entrar en cola | 69,48 | 69,63 |
| Etapas de texto | 361,77 | 356,39 |
| Recuperación | 104,04 | 79,39 |
| Panel | 62,94 | 3,63 |
| Preguntas, incluidos intentos adicionales | 477,50 | 666,73 |
| Espera del revisor | 97,13 | 94,95 |

Las filas de etapas omiten cola, interacción y cierre. R2 necesitó cinco despachos DQ y C3 seis. Los dos y tres adicionales ocuparon respectivamente 191,33 y 291,80 s dentro del despacho nativo. En Q3 de C3 se registró un intento de obtener ventana sin evidencia fresca tras 63,028 s. Siguió una ventana válida, con otros 7,105 s de espera. No se asigna una causa a ese intervalo sin diagnóstico correlacionado.

Los siete cálculos físicos de CT2L usaron CPU FP32 con cuatro hilos y las representaciones previas de 1.671 candidatos. En C3 E1 la abstención dejó idéntica la entrada admitida. Se proyectó la reserva completa de E0, con 0,0187 s de proyección dentro de 0,1110 s de etapa frente a 26,9348 s de repetición anterior. Es una diferencia de etapa de 26,82 s. Los demás estados tardaron entre 25,36 y 27,16 s. No se computa un octavo cálculo. La optimización conserva el origen, los activos y el orden exactos.

El cotejo de fotografías usa los originales y actas vinculadas a sus huellas, sin descargar nuevas imágenes. La caché del asignador CUDA dentro de un proceso no acredita persistencia del modelo. Las once generaciones DQ incluyeron cálculo visual. Las representaciones de la galería CT2L ya existían, sin reutilización del vector textual entre solicitudes distintas. No hubo pesos residentes entre despachos, reutilización integral de consulta ni ahorro factorial en estas dos mediciones. La sonda textual posterior queda fuera de ambas.

## De los monitores al tiempo crítico

Se cotejan reclamación, ejecución, terminal, liberación y monitor por operación. Se calculan las duraciones de cada tramo en su propio reloj. Los tiempos de ficheros delimitan la custodia, las fases internas usan reloj monótono y el acuse se enlaza con la muestra por huella. La diferencia máxima absoluta entre el tiempo de custodia y la suma de ocho tramos fue de 0,019 s redondeada al alza. Se excluyeron los fallos de las medianas de generación. Permanecen en el inventario de recursos.

| Medianas en s | Qwen anterior, 24 | Qwen nuevo, 8 | DQ anterior, 29 | DQ nuevo, 11 |
|---|---:|---:|---:|---:|
| Reclamación hasta armado | 3,53 | 3,45 | 3,72 | 3,65 |
| Primera muestra hasta primera marca interna | 7,59 | 7,71 | 11,66 | 11,64 |
| Primera marca hasta mapeo | 3,85 | 3,87 | 8,43 | 8,25 |
| Mapeo hasta generación | 1,95 | 1,93 | 1,45 | 1,44 |
| Generación | 7,03 | 6,19 | 6,21 | 6,25 |
| Fin de generación hasta soltar referencias | 0,57 | 0,55 | 0,51 | 0,50 |
| Liberación interna hasta acuse | 2,14 | 2,40 | 0,81 | 0,73 |
| Acuse hasta liberación de StageLease | 9,05 | 9,06 | 9,05 | 9,05 |
| Custodia total | 35,76 | 35,42 | 41,84 | 41,75 |

La primera marca interna es específica de cada modelo. El tramo anterior incluye arranque del proceso e importaciones. El tiempo hasta mapeo incluye verificaciones. La codificación visual mediana de 1,04 s en la serie DQ nueva ya está incluida en generación. En CT2L la mediana de carga del modelo fue 0,038 s, la preparación 5,89 s y la codificación con liberación 0,17 s. Mantener el modelo CT2L por sí solo tiene poco impacto. El revisor aislado requiere su propio proceso y liberación.

La ventana [pasiva](../backend/atlas_api/dialogue_passive_window.py) exige al menos 60 s con custodia libre, la misma revisión de directorio y bloqueo, el mismo arranque y controles acumulativos. Cada reclamación cambia la revisión. Para aislar la parte estrictamente serial se concede a E0 una ventana ya madura y se conservan seis ventanas posteriores distintas. Se suman solo intervalos de custodia física disjuntos. Ninguna espera de despacho se vuelve a sumar. No se supone que una ventana de Qwen pueda madurar mientras CT2L o el revisor tienen StageLease.

| Sensibilidad a los componentes, en s | R2 | C3 |
|---|---:|---:|
| Cuatro custodias Qwen y tres primeros DQ | 271,23 | 267,18 |
| Más seis ventanas mínimas | 631,23 | 627,18 |
| Más custodias observadas de CT2L y revisión | 765,31 | 742,44 |
| Si además costasen cero los tres tramos entre primera muestra y generación en los siete procesos | 647,47 | 624,64 |
| Presupuesto disponible para las siete custodias tras descontar ventanas, CT2L y revisión | 105,91 | 124,73 |

Estas son **condiciones con costes observados**. Conservan los primeros intentos incluso si fueron vetados y omiten reintentos, interfaz, espera inicial y coordinación exterior. Un primer veto puede impedir el recorrido. La tabla no predice un diálogo exitoso ni establece una imposibilidad universal. En los cinco históricos completos, las siete custodias con seis ventanas fueron 628,15–633,57 s, incluidos un primer intento inválido y una parada. Con los costes nuevos sin cambiar solo cabrían tres ventanas enteras, aun regalando el resto de trabajo externo. El contrato vigente exige seis en ese escenario. Ningún cambio de reloj o umbral se ha aplicado.

## Memoria y alcance calificado

El conjunto previo reúne 95 operaciones, incluida una con muestra ausente y parada. Se añaden las 32 operaciones de las dos consultas para comparación. La sonda E0 adicional se concilia aparte. Se muestran máximos de muestras de los dos grupos. En GB10 las cuentas del cgroup, la memoria mapeada y la memoria del asignador CUDA pueden solaparse. No se pueden sumar como memoria física independiente ni tomar la diferencia como margen libre.

| Componente | Operaciones previas + actuales | Techo GiB | Máximo cgroup GiB | Máximo RSS histórico GiB | Alcance |
|---|---:|---:|---:|---:|---|
| Qwen textual | 25 + 8 | 32 | 1,71 | 16,04 | Una traducción por despacho |
| DQ-Pilot GB10 | 33 + 11 | 32 | 1,86 | 17,62 | Una generación por despacho |
| CT2L CPU | 22 + 7 | 24 | 1,82 | sin medida comparable | Un cálculo o proyección exacta compatible |
| Revisor CPU | 15 + 6 | 4 | 1,52 | sin medida comparable | Una decisión aislada |

Con 82,39 GiB disponibles al arranque más restrictivo y piso de 40 GiB, el margen tras reservar los techos completos es −21,61 GiB para Qwen y DQ y −13,61 GiB para CT2L con cualquiera de ellos. El revisor y un modelo cabrían aritméticamente con 6,39 o 14,39 GiB restantes, pero deben mantener aislamiento. Todas las ternas y el conjunto completo exceden el presupuesto. Ninguna combinación acredita residencia simultánea. Tampoco se autoriza conservar un proceso dentro de la sesión a través de cambios de custodia.

El [análisis pasivo](../src/tfg_phase0/development_residency.py) comprueba la integridad de las operaciones y las ventanas, enumera las once combinaciones de dos o más componentes y solo devuelve resultados de simulación. Se mantienen los nueve intervalos con variación de PSI de los 161 observados previamente. En la nueva R2 el tercer intento de Q1 registró WARNING y un incremento de 1 µs en full. Se conserva el dictamen efectivo. En R3 la parada de CT2L por incremento sin confirmar tiene su propio contrato. No se transfieren tolerancias entre componentes. El [postflight DQ56](../research/dq_pilot56_host.py) toma cinco muestras separadas por cuatro intervalos de dos segundos. El acuse final no sustituye esas muestras. No se ha demostrado una alternativa equivalente que permita solapar ese periodo con otra custodia.

## Propuesta de ensayo condicionada a autorización específica

1. **Unidad mínima.** Dos ranuras DQ consecutivas de la misma ronda, solo tras rechazo estructural local del primer literal. Se excluyen revisión externa, catálogo, cambios de contexto y recuperación técnica. El primer intento y su descarte se conservan. Se comparan sesión, estado, panel, orden y huellas de imágenes, ranking, reserva, terminal CT2L, descripción acumulada, revisión y decodificación.
2. **Presupuesto.** El emisor tendría que vincular las dos operaciones hijas a un único ciclo de vida con límite total explícito, una invocación por ranura, 1.024 tokens y 300 s como máximos individuales, sin muestreo ni reintentos automáticos. La segunda solo puede consumirse tras validar el primer rechazo y una petición sucesora sellada. La ranura no usada se extingue. Una operación interrumpida requiere conciliación y autoridad nueva.
3. **Custodia.** Se mantienen piso, techo de 32 GiB, preflight, ventana completa, cgroup, watchdog, exclusión, monitor continuo, contadores acumulados y postflight. Un contrato nuevo tendría que especificar y demostrar la equivalencia del control entre las dos llamadas antes de compartir el proceso. Se vacía el estado conversacional y se acredita el aislamiento del segundo prefijo. Ante presión, pérdida de muestras, cambio de huellas, alerta o vencimiento se aborta la composición y se exige liberación comprobada. El revisor sigue fuera.
4. **Prueba requerida.** Comparar solicitudes idénticas con las dos ejecuciones separadas, incluidos tokens, panel, texto, rechazos, picos, deriva de memoria, interrupción entre hijos, doble entrega y liberación. Registrar muestras y acuses por hijo y terminal del grupo. No se promoverá si se pierde evidencia individual, cambia la respuesta o aumenta la presión. Solo se puede medir ganancia con un control autorizado.
5. **Resultado retrospectivo.** Se ajustan 6 de 10 pares históricos y 3 de 3 de la primera pareja nueva. En los cuatro anteriores excluidos hubo tres preguntas inválidas y una alerta. La espera registrada en las segundas ranuras elegibles suma 51,25 s en R2 y 102,46 s en C3. El tramo hasta mapeo suma 8,52 y 16,58 s. Son costes expuestos, sin ahorro acreditado. Los monitores provienen de procesos separados y no prueban continuidad dentro de uno.
6. **Control posterior.** Ninguno de los tres pares de la regresión C3 cumple las condiciones. Dos intercalan al revisor y el tercero procede de una etapa con preflight repetido. Se evita presentar los tres ajustes de la primera pareja como una tasa general de éxito. Control de C3 (evidencia local).

Esta propuesta solo afecta reintentos. Para abordar los 600 s haría falta además calificar un ciclo por ronda con descarga secuencial de pesos y separación efectiva de revisión, o demostrar reducciones suficientes del tiempo de custodia individual. La propuesta de transición por ronda detalla cómo conservar el ranking y el panel. Falta demostrar la estabilidad bajo carga cambiante. Una nueva ronda depende de la respuesta observada. Ese contrato no está emitido. Se descarta empezar por residencia de CT2L o por microoptimizaciones del comparador.

Desglose reproducible (evidencia local) · Inventario histórico (evidencia local) · Inventario nuevo (evidencia local) · [Contraste de seguridad](../fases/05_experimentos/Rendimiento/tests/test_development_residency.py).

## Sensibilidad de una operación secuencial por ronda

La comprobación por ronda (evidencia local) enlaza las 32 operaciones por identidad, orden de custodia, ronda, etapas, publicación, revisión aislada y liberación. La prueba rechaza 192 alteraciones de límite, muestras, liberación, estado, caso o intervalo. Los resultados (evidencia local) conservan los intentos fallidos. Solo dos de seis rondas, Q2 y Q3 de R2, muestran la secuencia completa de tres cálculos físicos, primera redacción propia publicada y ausencia de alertas o ventanas fallidas. En C3 Q2 la reutilización exacta requiere validar una transferencia con la ronda anterior.

| Condición puramente aritmética, en s | R2 | C3 |
|---|---:|---:|
| Seis ventanas tras E0 y custodias retenidas | 765,31 | 742,44 |
| Si solo las dos secuencias anteriores pudieran compartir el ciclo | 645,31 | 742,44 |
| Si las tres rondas completas de cada caso pudieran compartirlo | 585,31 | 562,44 |
| Margen para toda la coordinación en el supuesto anterior | 14,69 | 37,56 |
| Si se mantiene solo el coste adicional de registro a cola observado | 654,80 | 632,07 |

El tercer supuesto contabiliza una ventana por transición tras cada respuesta y conserva las duraciones individuales de custodia. La revisión se mantiene aislada. El supuesto exige otra política de transición entre etapas y prescinde de reintentos, deliberación, comprobaciones exteriores y demás demoras. En el recorrido observado la primera ventana ya estaba madura al llegar a Qwen E0. Se ha medido el registro a cola aparte, sin sumar otros 60 s de E0. Aun en el escenario favorable, el registro excede todo el margen. Una futura prueba debe medirlo desde la acción del usuario. Desplazar el origen del cronómetro falsearía el resultado.

### Condiciones de un futuro ensayo de Qwen → CT2L → DQ

La primera unidad a calificar sería una ronda sin proyección ni reintento. Debe entrar con prefijo sellado y presupuesto de una operación por componente. Qwen y CT2L conservan 240 s individuales y DQ 300 s. Esos máximos suman 780 s de ejecución permitida por hijo en conjunto. No constituyen un límite global emitido ni una predicción de coste. Se requeriría fijar además caducidad total y tiempo de drenaje. Se denegaría cualquier carga simultánea. El techo aritmético máximo sería 32 GiB solo si se demostrase la desaparición efectiva de todo consumo anterior antes de cargar el sucesor.

El supervisor tendría que publicar un recibo por hijo, validar descarga, CUDA, memoria de host, contadores PSI, árbol de procesos y ausencia de cgroups pendientes antes de vincular el siguiente. La ventana actual se invalida con cambios de custodia. Antes de compartir un ciclo se necesita evidencia independiente de protección equivalente durante las transiciones. Hay que sellar primero la traducción, luego el ranking y después el panel. Las entradas de los hijos posteriores no se conocen al emitir el primero. Un permiso abierto de la ronda no demuestra la identidad de esas entradas. El observador y la revisión permanecen en operaciones propias. Se conserva el último estado válido en caso de parada. Estas condiciones están propuestas para revisión del emisor. El software de medición carece de puerto de despacho.

## Control único de la regresión del modificador en C3

La comprobación adicional V05 se fijó después de los dos controles anteriores. La pregunta cambió al variar el prefijo, razón por la que se conservan las tres mediciones. El último C3 llegó al Top-10 en **1.478,88 s**, 202,00 s más que el primer C3 de esta ventana. Qwen acumuló 353,37 s de etapa y las siete ranuras de DQ, 844,98 s. El tiempo de espera del revisor fue 173,56 s, con seis revisiones físicas, tres de ellas por literales descartados. En las respuestas hubo tres abstenciones. E0 necesitó CT2L físico y las etapas E1, E2 y E3 duraron 0,157, 0,201 y 0,474 s al proyectar una entrada idéntica. La reducción del trabajo de recuperación no compensó las revisiones y los intentos adicionales.

Antes del primer intento de Q3 se descartó una ventana durante el preflight nativo, tras 46,152 s de espera y 3,938 s de comprobación. Después transcurrieron 63,098 s sin ventana fresca y 24,956 s de espera antes del intento válido. Los intervalos pasivos pueden incluir parte de una ventana que termina madurando. No se suman de nuevo a los tiempos de pared. No consta qué señal invalidó la primera ventana. Durante la tercera ranura de Q1 hubo un aviso con incremento de 1 µs en el acumulado some, sin incremento en full. Son momentos diferentes. No hay base para atribuir un episodio al otro.

## Desglose sin solapamiento

El recuento de intervalos (evidencia local) usa los extremos de adquisición y liberación de StageLease y la duración observada de cada ventana aceptada. Comprueba el orden temporal, que la ventana quepa en el hueco correspondiente, la revisión de custodia y la separación de las muestras. El resto incluye preparación, tiempos sin ventana válida, preflight, coordinación, panel, interacción y cierre fuera de la reserva. La tabla incluye todos los intentos y redondea una vez por columna.

| Control | Reservas físicas | Bajo reserva, s | Ventanas válidas | Ventanas, s | Resto, s | Total, s |
|---|---:|---:|---:|---:|---:|---:|
| R2 inicial | 16 | 488,96 | 9 | 548,40 | 141,58 | 1.178,94 |
| C3 inicial | 16 | 507,18 | 10 | 607,08 | 162,62 | 1.276,88 |
| C3 regresión | 18 | 561,28 | 11 | 665,46 | 252,14 | 1.478,88 |

La ventana de E0 maduró antes de despachar. Del registro a la cola transcurrieron 69,48, 69,63 y 70,26 s respectivamente. El controlador de desarrollo exige evidencia continua antes de encolar y el gateway espera mientras esa ventana madura. Contar una ventana completa además de esa espera duplicaría su coste. Las sensibilidades anteriores descuentan deliberadamente la ventana de inicio. En el último C3, solo las cuatro reservas de Qwen y las tres primeras de DQ con las seis ventanas mínimas siguientes ya suman 627,21 s. Una ventana fría adicional llevaría esa misma suma a 687,21 s. Se mantienen aparte los tiempos reales de la tabla.

El [monitor de desarrollo](../backend/atlas_api/dialogue_passive_window.py) incorpora después de esta medición contadores de discontinuidad. Solo añade `observed_breaks` a un recibo de bloqueo cuando observó cambios durante ese intento. Distingue PSI some y full, swap, contadores del sistema, reloj, cadencia, identidad de custodia, adquisición de muestras y muestras inválidas. Varias señales pueden coincidir. No se registran procesos, rutas, identidades ni valores privados en este campo. Se mantienen el dictamen, los umbrales, el recuento acumulativo de presión, la exigencia de 60 s y el preflight nativo. No se atribuye al cambio un ahorro de tiempo ni un diagnóstico retroactivo. Se comprobó con [pruebas locales](../fases/04_integracion_ia/Backend/tests/test_dialogue_passive_window.py).

## Calificación de la transición por ronda

**Propuesta de desarrollo, sin autoridad de ejecución.** Se examinaron E0, E1 y E2 de las tres consultas V05. E3 no solicita otra pregunta. Son nueve rondas de dos fichas, con una repetición de C3. Las dos rondas que pasan el filtro de recursos corresponden a R2 E1 y E2. Las dos conservan el aviso de traducción de E0. Se distingue este hecho de la aceptación efectiva de la consulta bajo la política de desarrollo.

| Propiedad observada | Rondas que la cumplen acumulativamente |
|---|---:|
| Vinculación de texto, ranking, panel, DQ y revisión | 9/9 |
| CT2L físico | 6/9 |
| CT2L físico y un solo intento DQ | 3/9 |
| Además, preflight limpio al primer intento, sin señal de presión ni reintento | 2/9 |
| Además, traducción sin aviso acumulado en la ejecución real | 0/9 |

En R2 E1 los huecos entre liberación de Qwen y adquisición de CT2L y entre liberación de CT2L y adquisición de DQ fueron 10,60 y 65,15 s. En E2 fueron 10,78 y 67,46 s. Incluyen supervisión obligatoria. En C3 E2 inicial fueron 10,95 y 88,78 s, con repetición de preflight. Una reproducción que levanta el aviso de R2 no sustituye la decisión registrada. El resto de rondas tienen proyección, múltiples intentos o ambas circunstancias.

El extractor local (evidencia local) contrasta las fuentes de desarrollo en el equipo original. Verifica los 1.671 puestos, sus identidades, el orden de los primeros 50, los diez candidatos del panel y el vínculo por posición, referencia y huella de cada imagen. Se cotejan historial, texto acumulado, IDs de CLIP, política de generación, solicitud por intento, recibo de revisión, liberación y monitor. Una proyección remite a la operación física anterior. La proyección reducida (evidencia local) conserva las huellas sin exportar coordenadas, fotografías, permisos ni identidades del sistema.

El [verificador pasivo](../src/tfg_phase0/development_round_handoff.py) coteja esas huellas con las trayectorias y los recursos. Se rechazaron 34 modificaciones independientes por ronda, 306 en total. El resultado (evidencia local) conserva los motivos, el tiempo conjunto sin medir y el despacho deshabilitado. La simulación no demuestra continuidad de una reserva conjunta.

### Condiciones de un ensayo futuro

1. **Antes de reservar.** Identificar un único expediente y prefijo, ronda, descripción, perfil, reloj, equipo y activos. Exigir cobertura expresa del emisor para el ciclo y para cada operación hija. Mantener el rechazo por caducidad, consumo, identidad, presión, cgroup previo o pérdida de supervisión. No mezclar solicitudes de consultas distintas.
2. **Presupuestos.** Como máximos individuales actuales, 240 s y 32 GiB para Qwen, 240 s y 24 GiB para CT2L y 300 s y 32 GiB para el primer intento DQ. La suma de plazos es 780 s. No constituye un objetivo ni un permiso para consumir ese tiempo. El emisor deberá fijar además el límite total, incluidos los cambios de etapa. No transferir al siguiente hijo el remanente de tiempo o invocaciones. Preservar el mínimo disponible de 40 GiB.
3. **Salida de Qwen.** Cerrar la generación, validar texto y procedencia, fijar los IDs efectivos de CLIP y comprobar el máximo de 300. Ante un veto conservar el prefijo y detener la transición. Para el primer ensayo se propone elegir una entrada sin aviso acumulado. Esa elección es conservadora y no invalida una admisión histórica con aviso.
4. **Salida de CT2L.** Exigir el mismo texto y tokens, activos y perfil. Fijar la identidad del catálogo, el ranking exhaustivo, la reserva y el panel realmente entregado. Una entrada idéntica sigue la vía independiente de proyección con su origen y su recibo. No se cuenta como operación física.
5. **Paso entre hijos.** Comprobar salida del proceso anterior, descarga de pesos, ausencia de contexto residual y retirada del grupo correspondiente. Preservar la evidencia de memoria y presión de extremo a extremo. Una ventana que cruce un cambio de custodia no es reutilizable en el contrato actual. Hasta contar con equivalencia comprobada y autorizada se aplican los controles completos de cada etapa.
6. **DQ y cierre.** Reservar una sola invocación con el objetivo preseleccionado y máximo de 1.024 tokens. Conservar su resultado incluso ante rechazo. Cerrar y conciliar antes del revisor aislado. No incorporar una segunda ranura al ciclo ni anticipar otra ronda. La revisión, la respuesta y cualquier reanudación mantienen sus autorizaciones propias. Un fallo detiene la secuencia y conserva el último prefijo válido.

## Coste de los descartes y de la revisión

Cada una de las 50 operaciones físicas de las tres consultas se vincula a una sola reserva. Se separa la sonda textual de R2. Se cotejan los nueve finales de ronda con la pregunta publicada, el identificador de cada intento y, cuando existe, el del recibo de revisión. Los tres usos del catálogo cuentan en el tiempo del último intento y se excluyen al calcular autoría propia. La partición asigna a cada operación solo el tiempo de custodia y la duración de la ventana aceptada si le corresponde. El resto conserva los preflights descartados, huecos, interacción y cierre. No se asigna a un intento toda la espera anterior por el mero hecho de sucederla.

| Componente observado, en segundos | R2 | C3 inicial | C3 de regresión |
|---|---:|---:|---:|
| Registro hasta pulsar el botón en Chromium | 4,84 | 4,55 | 5,22 |
| Pulsación hasta entrada en cola | 64,65 | 65,08 | 65,03 |
| Entrada en cola hasta primera adquisición | 14,19 | 13,83 | 13,93 |
| Custodia de intentos DQ descartados | 84,76 | 123,51 | 166,15 |
| Ventanas válidas de esos intentos | 120,55 | 182,69 | 240,71 |
| Custodia de revisiones de descartes | 0,00 | 0,00 | 44,29 |
| **Total asociado a descartes, últimas tres filas** | **205,31** | **306,20** | **451,15** |

Las tres primeras filas describen la entrada. Ya contienen la maduración previa a E0 y no se suman a la tabla de ventanas. Las tres siguientes localizan un coste observado sin presuponer que se pudiera omitir. Hay dos, tres y cuatro intentos DQ descartados, respectivamente. El último C3 añade tres revisiones físicas de descartes.

El aumento de 202,00 s entre los dos C3 se descompone en 144,95 s adicionales asociados a descartes, 32,47 s menos en las demás reservas y ventanas y 89,53 s más fuera de ambas categorías. La retirada de dos operaciones de CT2L por proyección supone 35,00 s menos de custodia CT2L en conjunto. El residuo anterior a la primera adquisición DQ de Q3 pasó de 28,54 a 98,62 s una vez descontada la ventana válida. La diferencia se calcula antes de redondear. Contiene esperas y comprobaciones. No se puede atribuir íntegramente a PSI.

### Sensibilidad al intento que condujo a la publicación

Para contrastar el supuesto de conservar siempre el primer intento, aquí se mantienen las duraciones de las tres operaciones DQ asociadas a publicación, las tres revisiones finales, las cuatro operaciones Qwen y las de CT2L que realmente calcularon un ranking. Se excluyen todos los descartes. Obtener el mismo literal o la misma selección sin su prefijo de rechazos requeriría una comprobación nueva.

| Supuesto, en segundos | R2 | C3 inicial | C3 de regresión |
|---|---:|---:|---:|
| Solo las custodias indicadas | 404,21 | 383,67 | 350,84 |
| Con seis ventanas mínimas después de E0 | 764,21 | 743,67 | 710,84 |
| Con tres ventanas posteriores en una composición hipotética | 584,21 | 563,67 | 530,84 |
| Con esas tres ventanas y el tiempo real de registro a cola | **653,69** | **633,30** | **601,10** |

Aun en el control con tres abstenciones y tres proyecciones exactas, estas duraciones agotan el presupuesto de 600 s antes de computar los demás tiempos de coordinación. La composición carece de autorización. Para que el ensayo de una futura transición secuencial sea informativo tendrá que medir desde el registro, observar la ventana inicial bajo el mismo controlador y contabilizar también las esperas fuera de reserva. Las cantidades de esta tabla son sensibilidades con costes fijados, sin ahorro acreditado ni pronóstico.

Reconstrucción por operación (evidencia local) · Partición y diferencias (evidencia local).

## Presión de memoria de 03:05 a 05:35

El protocolo previo (evidencia local) fijó 150 minutos de observación agregada con el lector del host, sin cargas propias de modelos ni presión inducida. Se conservaron las 4.501 lecturas de la traza (evidencia local). La separación máxima fue de 2,001402 s y la lectura mediana de 0,294 ms. La memoria disponible osciló entre 82,108 y 87,535 GiB. El swap utilizado y los cinco contadores supervisados permanecieron constantes. Es otra serie distinta de los nueve minutos con variación entre los 161 del corte anterior.

| Sección de la traza | Resultado |
|---|---:|
| Tramos de un minuto con variación acumulada de PSI | 7/150 |
| Con variación de some, de full y de ambos | 5, 4 y 2 |
| Incremento total de some y de full | 6 y 5 µs |
| Máxima media de diez segundos en ambas categorías | 0,00 |
| Extremos que satisfacen las señales de memoria con comprobación completa | 4.218/4.501 |
| Extremos que pasarían sin comprobar totales, solo como control negativo | 4.432/4.501 |
| Diferencias del monitor anterior, el actual y la reconstrucción independiente | 0/4.501 |

Los minutos no comparten incrementos. Las ventanas deslizantes sí se solapan. Las 214 aceptaciones adicionales al omitir los totales no son 214 incidentes independientes. Las decisiones se comparan reproduciendo cada extremo sobre la misma secuencia y contrastando todas las marcas de la ventana, no solo el veredicto. Los campos de arranque, revisión del bloqueo, propietario, procesos, CUDA, cgroups y servicios que no se midieron se sustituyen por constantes ficticias iguales en los dos motores. El tercer cálculo reconstruye cada intervalo desde sus marcas sin leer el estado del monitor. Se comprueba la equivalencia del diagnóstico para estas señales, sin calificar el preflight nativo ni admitir una operación.

### Espera de inicio y sensibilidad al instante de llegada

Se estudian 74 instantes situados cada dos minutos nominales, dejando dos minutos de margen en los extremos. Se mide el tiempo hasta la primera ventana de memoria válida con y sin historia continua antes de cada instante. El segundo cálculo solo admite ventanas que empiezan en ese instante o después. En los dos se conservan todos los controles de memoria y se observa un máximo de 60 lecturas posteriores.

| Historia de memoria disponible | Inmediata | Dentro de 63 s | Mediana | Percentil 95 | Máximo |
|---|---:|---:|---:|---:|---:|
| Anterior al instante de llegada | 70/74 | 74/74 | 0 s | 8 s | 10 s |
| Solo desde la llegada | 0/74 | 70/74 | 62 s | 68 s | 98 s |

Como control descriptivo posterior se desplaza el inicio de dos en dos segundos por los 4.381 puntos interiores posibles, que se solapan. En 4.373 se encontró una ventana en 63 s con historia previa, frente a 4.132 desde cero. En esta última condición, 17 no llegaron a completarla antes del fin de la observación local de 120 s nominales. Se registran como censura, sin interpolar.

Esta diferencia orienta el siguiente ensayo de preparación bajo un mismo controlador. El servicio personal arranca el controlador de la consulta tras identificarla. La recogida agregada no acredita que una observación anterior pueda transferirse entre controladores, arranques, revisiones de StageLease o reservas. El supervisor debe comprobar la continuidad de todos los campos y repetir el preflight nativo cuando corresponda. Se mantiene la invalidación ante cada cambio. La medición no demuestra un ahorro sobre ninguna consulta ni explica retroactivamente la parada de R3.

Análisis reproducible (evidencia local) · Resultados e incrementos (evidencia local).

## Controles de la mañana con interrupciones de DQ

Los dos recorridos se inscribieron antes de empezar (evidencia local).
R2 llegó al Top-10 en **850,32 s** y C3 en **973,90 s** desde el registro.
Son consultas nuevas con respaldo determinista en las tres rondas de cada una.
No prueban que la generación de DQ y su revisión aislada hayan mejorado.
Se conservan las referencias de 971,79, 1.178,94, 1.276,88 y 1.478,88 s y la
reutilización integral de 474,19 s. Los perfiles y la cadena de trabajo
difieren. La diferencia de R2 respecto a su control de 1.178,94 s es de
−328,62 s y la de C3 respecto al de 1.478,88 s de −504,98 s.

### Partición desde el registro hasta Chromium

| Tramos disjuntos en segundos | C3 | R2 |
|---|---:|---:|
| Registro a cola, incluye el principio de la ventana E0 | 118,18 | 71,00 |
| Resto de la ventana válida de E0 tras encolar | 12,62 | 13,89 |
| Seis ventanas válidas posteriores | 366,66 | 362,14 |
| Cuatro custodias de Qwen | 141,12 | 143,53 |
| Custodias físicas de CT2L | 37,00 | 54,68 |
| Tres custodias DQ interrumpidas | 139,31 | 134,86 |
| Cotejos exteriores fuera de ventanas | 113,18 | 1,88 |
| Resto, incluido preflight fuera de ventana, coordinación, interacción y cierre | 45,83 | 68,33 |
| **Tiempo total medido antes de redondear** | **973,90** | **850,32** |
| **Exceso sobre el objetivo** | **373,90** | **250,32** |

Se comparan los extremos de las ventanas monotónicas con los intervalos
de custodia, registro y cotejo. El desplazamiento entre relojes se aproxima
por la mediana de la traza concurrente. Su recorrido observado dentro de
cada consulta fue inferior a 1 µs. Las catorce ventanas válidas caben entre
custodias y tienen revisiones distintas en cada serie. El cotejo E1 de C3
tardó 155,88 s. La única foto distinta se verificó visualmente y los otros
dos dictámenes se vincularon por huella. De la espera, 44,35 s coincidieron
con la ventana previa a DQ. La suma de los tres cotejos de C3 fue 157,53 s.
Los cinco paneles restantes reutilizaron actas completas por identidad de
bytes. La primera petición de C3 recibió un 409 durante la maduración del
control. El mismo identificador se aceptó después. Tras la segunda
respuesta se interrumpió el proceso de Chromium con estado 143. Se reabrió
la sesión persistida sin repetir respuestas ni etapas. Se conserva todo el
tiempo de las incidencias.

Marcas del navegador y etapas (evidencia local)
· Solapamientos (evidencia local)
· Cálculo reproducible (evidencia local)

### Qué consume el tiempo de publicación

| Solicitud de pregunta hasta que se ve, en segundos | Q1 | Q2 | Q3 |
|---|---:|---:|---:|
| C3 | 109,86 | 62,21 | 113,17 |
| R2 | 109,70 | 109,63 | 110,81 |

Tras quedar preparada la respuesta del servidor, el navegador tardó entre
0,47 y 0,79 s en mostrar la pregunta. Q2 de C3 encontró madura la ventana
del propio controlador. El preflight nativo se mantuvo. La espera anterior
de la foto impide atribuir el menor tiempo de publicación a una mejora del
recorrido completo. La mediana entre marcas internas de inicio y fin de
generación DQ fue de 6,22 s. Todas estas operaciones acabaron vetadas.

Cuatro vetos se debieron a presión de cgroup. Los otros dos correspondieron
al límite del host y a una señal repetida. La última marca anterior al veto
fue el inicio del codificador visual en tres casos, el inicio del prefill en
dos y el final de generación en uno. El recibo de salida del trabajador
siguió a la señal de parada en 0,76–6,74 s. Hay marcas internas de fin de
generación posteriores al veto en cinco operaciones. El recibo de
liberación final y la retirada del cgroup se cotejan por separado. La
memoria que aún declaró el asignador antes de salir del proceso no es
prueba de residencia posterior. Ningún texto vetado se publicó. Los seis
respaldos de nivel B llegaron después de la liberación, con cero llamadas
adicionales y sin activar el revisor generativo aislado.

Señales y cronología de las seis paradas (evidencia local)
· Operaciones conciliadas (evidencia local)

### Residencia y operación secuencial

Cada despacho físico partió de un proceso nuevo. El estado de la caché
de páginas del sistema no se controló. Hubo ocho inferencias textuales,
cinco cálculos CPU FP32 con cuatro hilos y las representaciones previas
de 1.671 candidatos, tres proyecciones exactas y seis intentos en GB10.
Las etapas físicas de CT2L duraron 26,62–28,12 s. Las proyecciones E2 y
E3 de C3 duraron 0,28 y 0,49 s y la de R2 E2, 0,18 s. En los tres casos se
comprobó el prefijo, la identidad de tokens, los activos y la procedencia
de la reserva. E3 de R2 sí requirió otro cálculo. No hubo reutilización
entre consultas, de vectores visuales DQ ni de resultados factoriales.

| Componente | Techo GiB | Máximo cgroup muestreado GiB | Máximo RSS registrado GiB |
|---|---:|---:|---:|
| Qwen | 32 | 1,69 | 16,04 |
| CT2L | 24 | 1,54 | Sin medida comparable |
| DQ | 32 | 1,81 | 17,60 |
| Revisor | 4 | Sin ejecución | Sin ejecución |

El mínimo al iniciar una reserva fue 82,91 GiB. Con el suelo de 40 GiB,
reservar ambos techos de 32 GiB dejaría un déficit de 21,09 GiB. Combinar
24 y 32 GiB dejaría un déficit de 13,09 GiB. Las cuentas se basan en techos,
sin sumar RSS, memoria compartida y asignaciones CUDA como consumos
independientes. El revisor mantiene su aislamiento incluso si hubiera
margen aritmético. El cotejo de las once combinaciones conserva el
revisor como ausente y usa las 32 operaciones históricas solo para
comprobar el contrato completo. No se imputan muestras de otra sesión.

Las siete custodias Qwen y DQ con seis ventanas mínimas posteriores
alcanzan 640,43 s en C3 y 638,39 s en R2. Al incluir las custodias CT2L
alcanzan 677,43 y 693,07 s. Las cifras retienen los vetos y sus cierres.
No constituyen un límite universal para una trayectoria sin incidencias.
Los controles previos con publicación generativa también excedían la meta.

El [cotejo de rondas](../fases/05_experimentos/Rendimiento/Analisis/development_round_observation.py)
reconstruye tres cadenas directas entre nueve históricas. Cada propuesta
enlaza las operaciones, el prefijo, los tokens, el ranking y el panel con
los recibos separados de monitor y liberación. La traza de esta mañana
no cubre aquellas tres cadenas. Los seis ciclos nuevos terminan en
contingencia. En los diez intervalos libres medidos entre operaciones
de esas rondas no hubo variaciones de las señales vigiladas. En las
seis rondas completas hasta la parada sí hubo cambios de PSI y amplitud
de disponibilidad superior a 1 GiB. El límite de amplitud se aplica a
la ventana libre. Su superación durante una carga no se usa para inferir
la causa del veto. Ningún intervalo libre sustituye la evidencia nativa.

No hay un segundo intento tras un veto estructural local que permita
calificar residencia entre intentos en esta pareja. Se descartan la
residencia entre consultas y la conservación de DQ mientras se espera
al testigo. El ciclo secuencial requeriría las autorizaciones y pruebas
descritas arriba, incluida la descarga entre hijos, total de tiempo,
drenaje y vigilancia continua equivalentes. Los contratos ordinarios
identifican un componente, un presupuesto y una sola ejecución. El
permiso de V04 para E0 tampoco cubriría esta composición. No se ha
emitido ni ejecutado ningún ciclo. El punto 8 sigue abierto.

Resumen de memoria y tramos (evidencia local)
· Rondas con monitor concurrente (evidencia local)
· Rondas anteriores sin cobertura concurrente (evidencia local)

### Preparación dentro de un único controlador

Se usó el recolector real sobre GB10 durante 140 notificaciones, sin
pedir preflight ni cargar modelos. Registró 80 instantes con evidencia
completa. En los tres instantes prefijados ya había 31, 31 y 32 muestras
válidas. La reproducción en CPU que empieza en cada instante tardó
62,00 s, más de 63 s sin completar en el horizonte, y 60,00 s,
respectivamente. Hubo una invalidación por cambios en ambos contadores
de PSI. Se reprodujeron 139 decisiones de 140. En la lectura de índice
30 el controlador ya tenía 32 muestras y el lector solo había recogido
31. Esa observación se excluye por falta del extremo inicial. Los tres
instantes fijados quedaron cubiertos.

El resultado acota la oportunidad de observar durante la preparación
cuando ya existe un controlador. El servicio personal crea el suyo después
del registro. Para medir un beneficio de extremo a extremo haría falta
un controlador de la misma identidad que ya pudiera observar antes de
ese registro. No se trasladó evidencia a otro titular ni se restó tiempo
a ninguna consulta. Se conserva la invalidación en cada cambio de custodia.

Protocolo (evidencia local)
· Reproducción de las ventanas (evidencia local)

## Observación concurrente de 09:02 a 13:32

El plan de muestreo (evidencia local)
se completó con **8.101 muestras** cada dos segundos. El intervalo máximo
observado fue 2,002 s redondeado al alza. Se cubrieron los dos diálogos y las
unidades de texto posteriores a la primera parada. Las señales son del host
compartido. No se asigna a un proceso concreto una variación global.

| Medida | Resultado |
|---|---:|
| Minutos completos sin repetir incrementos | 270 |
| Minutos con incremento de algún total PSI | 25 |
| De ellos, minutos con ambas medias de 10 s a cero | 24 |
| Mayor media de 10 s | 0,18 % |
| Incrementos acumulados some / full, sin sumarlos | 94.261 / 93.933 µs |
| Memoria disponible, mínimo / mediana / máximo | 80,75 / 84,33 / 86,53 GiB |
| Variación de swap y eventos OOM | 0 |
| Instantes que cumplen las señales de estabilidad observadas | 6.787 |
| Instantes que las cumplirían omitiendo los dos totales | 7.249 |
| Diferencias frente a la reconstrucción de referencia | 0/8.101 |

Los otros 462 extremos de ventana se solapan. No son incidentes separados
ni un margen de ejecución seguro. El único minuto con media por encima del
umbral fue de 09:50 a 09:51. Se preservan también los 1.909 incrementos de
cada contador de exploración y recuperación directa de páginas. No se
modificó la política. Se conserva por separado la medición anterior de
siete minutos y 214 extremos adicionales, de duración y carga distintas.

En 134 instantes fijados cada dos minutos, las señales agregadas ya tenían
historia suficiente en 119. La reconstrucción con historia reunió la ventana
en 63 s o menos en 131 instantes. Empezando en cada instante la reunió en
108 y en dos no llegó a completarse dentro de los 120 s observados. No se
imputa un tiempo a esos dos casos. Esta comparación mantiene constantes
las señales no medidas, como la ocupación, la titularidad y el estado de
los cgroups. No sustituye a la prueba del controlador ni a un preflight.

Análisis (evidencia local)
· Resultados completos (evidencia local)

## Diagnóstico físico posterior a las 14 h

El replay de DQ56 v4 (evidencia local)
reproduce los motivos y los incrementos de **718 muestras** de 24 despachos.
Las 18 referencias de C3 y R2 de madrugada terminaron correctamente,
incluidas dos operaciones con aviso aislado confirmado. Las seis posteriores
pasaron la ventana de estabilidad y el preflight. Cada una adquirió StageLease,
inició CUDA, mapeó DQ, entró en generación y empezó la visión. **Ninguna se
bloqueó antes de cargar.** La última fase observada al decidir STOP no siempre
coincide con la fase que empezó a acumular presión.

| Intento | Motivo registrado | Δ host al veto, some/full µs | Δ local, some/full µs | Última marca | Fin de generación respecto al veto, s | Salida del worker después, s |
|---|---|---:|---:|---|---:|---:|
| C3 Q1 | `host_psi_stall_above_isolated_limit` | 8076/8049 | 0/0 | Visión | +6,01 | 6,74 |
| C3 Q2 | `cgroup_memory_pressure` | 9072/9037 | 1666/1666 | Prefill | +4,88 | 5,57 |
| C3 Q3 | `host_psi_stall_repeated` | 1/0 | 0/0 | Generación terminada | −0,023 | 0,76 |
| R2 Q1 | `cgroup_memory_pressure` | 11063/11052 | 101/101 | Visión | +5,33 | 5,94 |
| R2 Q2 | `cgroup_memory_pressure` | 17787/17742 | 4634/4634 | Visión | +5,45 | 6,23 |
| R2 Q3 | `cgroup_memory_pressure` | 2232/2232 | 4252/4252 | Prefill | +4,21 | 4,93 |

En las seis decisiones, ambas medias PSI a 10 s eran 0,00 % en host y grupo.
C3 Q1 superó incluso el máximo de 2.000 µs para un aviso aislado. C3 Q3
registró antes 0/1 µs, una confirmación limpia y luego el segundo pulso.
El aviso disponible es único durante la operación. El acumulado de C3 Q3
hasta STOP fue 1/1. En las otras cinco coincide con la columna de host.
Los cuatro vetos locales proceden de variación del PSI del propio grupo,
sin cambios de sus eventos de memoria ni de su contador de recuperación
directa. La prioridad de ese predicado explica el motivo registrado aun
cuando el host también presenta presión. No se suman some y full.

| Intento | Disponible al veto, GiB | Grupo anon / file / shmem, MiB | Host libre / anónima / caché, GiB¹ | Hora¹ | Páginas exploradas kswapd / direct² | PSI host some/full µs² |
|---|---:|---:|---:|---|---:|---:|
| C3 Q1 | 82,45 | 1229 / 76 / 71 | 3,39 / 33,67 / 73,64 | 09:20:15 | 414480 / 211 | 16291/16248 |
| C3 Q2 | 81,21 | 1483 / 111 / 111 | 3,39 / 33,67 / 73,64 | 09:20:15 | 240704 / 260 | 9072/9037 |
| C3 Q3 | 80,96 | 1663 / 111 / 111 | 3,04 / 33,82 / 73,84 | 09:30:18 | 0 / 0 | 1/1 |
| R2 Q1 | 82,40 | 1293 / 88 / 88 | 3,03 / 33,63 / 74,04 | 09:40:00 | 186957 / 64 | 11063/11052 |
| R2 Q2 | 82,35 | 1372 / 99 / 99 | 1,08 / 35,32 / 74,07 | 09:50:09 | 250467 / 192 | 18528/18483 |
| R2 Q3 | 81,13 | 1591 / 111 / 111 | 1,08 / 35,32 / 74,07 | 09:50:09 | 125059 / 85 | 27456/27308 |

¹ Sysstat más próximo al centro de cada custodia, con desfases absolutos
de 4,2 a 276,4 s. El monitor nativo mide disponible y las cuentas del
cgroup en el instante del veto. `file` incluye `shmem`. Las muestras de host
son contexto aproximado. CPU ociosa de 93,32 a 96,32 % en esos intervalos.
Ni otra sesión CUDA ni Ollama aparecen en las muestras. El registro no
individualiza los procesos CPU responsables ni acredita concurrencia con
una tarea de empaquetado. No cabe atribuir un pulso global a otro usuario.

² Entre las marcas internas inicial y final del worker, incluido el drenaje.
En C3 Q1 ya había presión al comenzar la visión y la recuperación directa
aparece tras la decisión. En R2 Q1 el incremento ya aparece al comenzar
visión. En C3 Q2 y R2 Q2 hay actividad entre las marcas del codificador.
En R2 Q3 aparece durante el prefill. No se atribuye toda la presión al
codificador. En cinco casos coinciden exploración de páginas y esperas de
asignación en el host. Ninguna de las 18 referencias registró exploración
directa o de kswapd entre sus marcas. El pico mediano de grupo apenas varió
de 1,803 a 1,806 GiB. La disponibilidad inicial mediana pasó de 85,035 a
83,406 GiB. El techo de 32 GiB y el suelo de 40 GiB no dispararon los vetos.

Los seis monitores mantuvieron 17.178.873.856 bytes de swap usados, sin
entrada, salida ni OOM. Las seis llamadas terminaron internamente. Solo
C3 Q3 había emitido el primer token al decidir STOP. Las referencias
liberadas antes del cierre dejaron 22 MiB reservados por el asignador en
cada proceso. Los seis resets y salidas devolvieron cero, con terminal
vinculado al recibo de StageLease y cgroup retirado. No se encontró un
modelo propio retenido entre operaciones. Las 151 muestras de los intentos vetados y
las 567 muestras de referencia se conservan en la
traza reducida (evidencia local).

## Control de disponibilidad en C3

El protocolo previo (evidencia local)
eligió el panel inicial de dos vistas del caso conocido. El objetivo primario
fue publicar Q1 propia tras liberar DQ y pasar la revisión independiente. Se
habilitó la continuación de **la misma sesión** solo después de comprobarlo.
Se obtuvo un permiso ordinario V05 nuevo en 8080 y una operación por despacho.
No hubo carga simultánea de modelos ni tareas propias de compresión, PDF o
baterías durante la consulta.

El [muestreador adicional](../scripts/development_dq_headroom.py) permite
aplazar la preparación antes de entrar en cola y al entregar un cotejo
exterior. Cada 2 s observa los totales PSI, exploración y recuperación de
páginas, esperas de asignación, swap, OOM y memoria libre. Exige historia
de 60 s sin variaciones adversas ni huecos superiores a 3 s. El margen
orientativo para programar este control fue 4 GiB de MemFree. El descenso
máximo de MemAvailable en los 24 despachos de referencia fue 2,5324 GiB.
Se redondeó hacia arriba y se sumó 1 GiB de variación. Son magnitudes
distintas. Es una heurística para preparar la consulta y no una garantía de
capacidad durante la carga. No concede permisos ni cambia el suelo de
MemAvailable, la ventana nativa, los acumulados de PSI o MemoryGuard.

El margen inicial mínimo fue de 6,32 GiB. Las entregas de actas de E0 y
E1 esperaron 24,02 y 23,03 s dentro del cotejo, con tope de 90 s.
Se verificaron los originales por huella y se usó la galería existente.
En E2 faltaba un acta para la foto I2. El agente inspeccionó la vista exterior
del candidato, cotejó sus bytes y comprobó el margen. Se documentó la
excepción (evidencia local).
La revisión del candidato es distinta de la valoración personal de los
nueve posibles vetos. Se conservaron la visión secuencial BF16 y los
buffers hasta la liberación de cada proceso. Se repitió la visión en la
segunda ranura de Q1. Ni estados visuales ni contexto CUDA cruzaron reservas.

Las 580 muestras adicionales registraron **+2/+1 µs** en el host entre
14:10:06 y 14:10:09, dentro de la custodia Qwen E0, sin variaciones en los
contadores de recuperación ni de swap. La serie suplementaria tiene extremos
distintos del muestreo nativo. En los cuatro despachos DQ, las 125 muestras
nativas no mostraron avisos ni variaciones de PSI local o de host. Ningún
worker registró recuperación. La disponibilidad inicial mediana fue
85,78 GiB y el máximo de cgroup 1,811 GiB. Hubo cuatro cargas, cuatro
generaciones terminadas y cuatro liberaciones. Esta observación respalda
la viabilidad del control en GB10. No identifica qué parte de la mejora
se debe al horario, al menor trabajo concurrente o al estado del host.
El aplazamiento es local al ensayo y no se ha desplegado en el servicio.

Durante Q3 el proceso que manejaba Chromium finalizó con código 143.
El controlador conservó la misma sesión, tres rankings y dos respuestas.
Se reabrió a las 14:23:14 sin relanzar ninguna inferencia. El registro
original de las 14:08:10, la inspección y la interrupción permanecen en
el reloj. Chromium mostró E0–E3 y diez resultados a las 14:25:35.

| Segundos por pregunta | Q1 | Q2 | Q3 |
|---|---:|---:|---:|
| Despachos reales | 2 | 1 | 1 |
| Arranque interno hasta mapeo DQ | 16,21 | 8,42 | 8,30 |
| Generación DQ con visión | 12,57 | 6,03 | 5,70 |
| Espera activa de estabilidad DQ | 77,82 | 25,37 | <0,001 |
| Preflight nativo DQ | 8,28 | 4,21 | 4,17 |
| Custodia DQ completa | 82,65 | 40,98 | 41,13 |
| Revisión aislada, pared | 31,06 | 28,21 | 32,77 |
| Petición de pregunta hasta visible | 225,25 | 113,22 | 93,12 |
| Desde inicio en navegador o respuesta previa | 398,15 | 263,35 | 272,00 |
| Desde registro hasta visible | 404,43 | 668,35 | 941,46 |

**Pared total de la consulta nueva con DQ efectivo, 1.045,20 s.**
El exceso sobre la meta es de 445,20 s. La descomposición sin solapes (evidencia local)
da 71,24 s de registro a cola, 439,52 s de ocho ventanas tras entrar en
cola, 22,77 s de cotejos fuera de ventana, 144,57 s de custodia Qwen,
52,40 s de CT2L, 164,76 s de DQ, 64,75 s de custodia del revisor y
85,18 s de coordinación y otros intervalos, incluida interacción. El
último término es un residuo medido por diferencia. No se atribuye
exclusivamente a la interfaz.

Las ventanas y custodias ya suman 866,01 s en esta traza. La meta no se
alcanza conservando esos costes. La evidencia no establece imposibilidad
para todo recorrido permitido. La espera activa para completar ventanas
fue de 143,74 s en Qwen y 103,19 s en DQ. La revisión de extremo a extremo
sumó 92,04 s. DQ dedicó 32,94 s hasta mapeo y 24,31 s a generar, incluidos
4,01 s de visión. Qwen verificó checkpoints en 11,10 s y generó en
27,87 s. CT2L registró 19,31 s de preparación y 0,114 s de carga.
Todos estos tiempos internos están comprendidos en la pared anterior.

Se hicieron cuatro Qwen, tres CT2L físicos y la proyección exacta de E2 en
E3 por abstención, con 0,068 s de proyección dentro de 0,520 s de etapa.
La traza de la consulta (evidencia local)
distingue reutilización de activos, texto, panel y cálculo. Se preservan
en sus series las referencias de 971,79, 1.178,94, 1.276,88 y 1.478,88 s,
los 973,90 y 850,32 s con respaldo y los 474,19 s con reutilización
integral. No se midió residencia entre reservas ni una operación compuesta.

Las dos ranuras de Q1 cumplen el [contraste de residencia entre intentos](../src/tfg_phase0/development_residency.py)
sobre sus recibos separados. Coinciden sesión, prefijo, ranking, fotos,
modelo y decodificación. El primer rechazo fue local. La segunda ranura
esperó 52,09 s de estabilidad y tardó 8,07 s hasta el mapeo. No se ha
medido qué parte se podría ahorrar. El contrato de C3 E1 que sigue
excluye este segundo intento y mantiene la descarga entre hijos.

## Ensayo propuesto para C3 E1

El cotejo ordinario (evidencia local)
enlaza las tres rondas con terminales, monitores y liberaciones. E0 necesitó
dos intentos. E1 y E2 cumplen todos los criterios de la transición, incluidos
texto admitido sin aviso y CT2L físico. Este 2/3 se conserva separado del
0/9 anterior. Para el ensayo mínimo se eligió **solo E1**, con una vista ya
cotejada. Entre la adquisición de Qwen y la liberación de DQ transcurrieron
169,15 s con reservas independientes. Los huecos entre hijos fueron
10,76 y 66,28 s. La traza adicional abarca las dos transiciones con
86 muestras, intervalo máximo de 2,001 s y PSI sin cambios. No prueba
continuidad de custodia. El mínimo libre durante el tramo fue de 2,69 GiB,
otra razón para limitar el criterio de 4 GiB a la preparación.

La solicitud de ronda (evidencia local)
fija las huellas del control (evidencia local).
El emisor debe aprobar el ciclo y los tres permisos sucesores con identidad
nueva y dependencia del resultado anterior. Cada hijo tendrá una invocación.
El orden es Qwen3-8B BF16 en GB10 (32 GiB, 240 s), CT2L FP32 en CPU con
cuatro hilos (24 GiB, 240 s) y DQ-Pilot BF16 en GB10 (32 GiB, 300 s,
1.024 tokens, sin segunda ranura). Un solo hijo activo, techo individual
máximo 32 GiB y suelo de 40 GiB disponibles. Se proponen 1.080 s de límite
total, incluidos 780 s de hijos, tres ventanas de 60 s, 60 s de coordinación
y 60 s reservados para drenar. Revisión externa CPU de 4 GiB tras la
conciliación, con permiso propio.

Antes de lanzar, el responsable de custodia debe calificar en el supervisor
el aislamiento, la interrupción entre hijos, la protección frente a doble
consumo y el cierre. Exigir StageLease exclusivo, cgroups retirados,
watchdog, vigilancia continua también entre hijos, preflight y postflight.
No transferir ventanas ni mantener pesos residentes sin aprobación y prueba
expresas. Ante aviso, pérdida de evidencia, divergencia, vencimiento o
presión, detener, drenar, conciliar y conservar el último prefijo admitido.
Volver a operaciones separadas con permisos nuevos.

El [comparador](../src/tfg_phase0/development_round_trial.py) consume
registros reducidos y sellos de procedencia independiente. Compara prefijo,
texto, 35 posiciones CLIP, activos, ranking de 1.671, reserva de 50, panel de
10, fotos ordenadas, prompt, decodificación, literal, admisión y liberaciones.
Exige igualdad de resultados con operaciones distintas. El supervisor y
el custodio deben autenticar el registro original. La
[prueba del lector](../fases/05_experimentos/Rendimiento/tests/test_development_round_trial.py) es local y
no sustituye la emisión, el ensayo de aborto ni una medida compuesta.

## Estimación del 15 de diciembre con las operaciones de PGX

**Planificación secuencial de 50 bloques de ocho variantes.** El escenario con la carga de diálogo de V05 v14 da **128,25 h, unos 5,34 días continuos**. Es una cuenta de sensibilidad con piezas de desarrollo de escenas diferentes. No hay observaciones de bloques protegidos completos. El objetivo del 23 de diciembre se refiere a la preparación. El inicio de campaña requiere autorización aparte.

Estimador reproducible (evidencia local) y componentes y procedencia (evidencia local). De los registros de apertura y cierre de esta ventana se obtienen 124,14 s por Qwen, 24,82 s por CT2L, 116,17 s por intento DQ, 27,48 s por revisión CPU, 5,14 s por OSM con extracción literal y 144,16 s por un lote visual de cuatro vistas. Estos relojes de supervisión ya incluyen las esperas observadas. Se toma de la V05 v14 el coste conjunto de paneles de 11,48 s por diálogo. Aplicar el coste de E0 a cada turno y el de Q1 a cada generación es una hipótesis, especialmente con paneles e historiales más largos.

En el caso secuencial hay 20 pares Qwen y CT2L, cuatro diálogos con tres respuestas cada uno y cuatro usos de cada refinador por bloque. El caso condicional solo computa cinco pares, un diálogo, seis traspasos y los mismos refinamientos. Exige demostrar identidad y autorización de cada prefijo. No se descuentan las 16 coincidencias de DQ del archivo ordinario.

| Hipótesis por diálogo | Respuesta y traspaso | Margen | Segundos por bloque secuencial antes del margen | Horas secuenciales con margen | Horas con dos prefijos acreditados |
|---|---|---:|---:|---:|---:|
| Tres intentos y tres revisiones | 15 s y 2 s | 5 % | 5.526,13 | 80,59 | 26,85 |
| Ocho intentos y tres revisiones | 30 s y 5 s | 15 % | 8.029,55 | 128,25 | 39,70 |
| Nueve intentos y nueve revisiones | 120 s y 15 s | 30 % | 10.233,68 | 184,77 | 55,91 |

Se mantuvieron los tiempos supuestos de respuesta y traspaso y los márgenes del cálculo anterior. No son mediciones de Codex. Las filas son escenarios de trabajo, sin garantía de que una rama agote intentos y llegue a completarse. Cada lote visual adicional en los cuatro brazos de cada bloque sumaría 9,21 h con el margen central. Faltan medir el número de lotes, la cuota, la disponibilidad de PGX, el canal privado y las interrupciones reales. El [archivo de 120 entregas](EXPERIMENTS.md#reutilización-y-tiempos-observados-en-el-archivo-de-desarrollo) da 75,51 h si se suman las medias por brazo sin espera local y se añaden 600 respuestas de 30 s. Contiene prefijos reutilizados y solo éxitos. No emplearlo para programar reservas.

**Almacenamiento.** Se midieron bloques de disco asignados sin duplicar inodos dentro de cada directorio de consulta. Al repetir 50 veces la suma de las medias por variante se obtienen 15,92 GiB y con los máximos observados por variante, 20,95 GiB. La V05 v14 ocupó 90.648.576 bytes incluyendo sus liberaciones. Las V01 y V02 de la misma serie ocuparon 14.004.224 y 14.110.720 bytes. Los expedientes de las cinco operaciones físicas actuales, extrapolados por separado bajo el escenario central, representan 5,16 GiB de bytes aparentes. Pueden solaparse con los directorios ya medidos. Reservar provisionalmente 30 GiB adicionales para la ejecución si se mantiene el patrón de desarrollo, sujeto a contraste tras el primer bloque. No se incluyen los activos comunes, las copias de recuperación, la evidencia fotográfica privada ni las repeticiones por incidencias. Ninguna de estas cifras impone otro servicio o umbral automático.

### Qué prefijo explica la diferencia de tiempo

El cálculo del 16 de diciembre (evidencia local) separa las dos decisiones de reutilización. Mantiene el margen del 15 %, ocho intentos DQ y tres revisiones por diálogo, 30 s por respuesta y 5 s por traspaso. No se abre ninguna sesión ni se mezclan las historias de los dos grupos. Cada bloque conserva las ocho salidas y cuatro ejecuciones de cada refinador. Se supone autorización y equivalencia completa dentro del grupo indicado.

| Reutilización hipotética autorizada en todos los bloques | Pares Qwen y CT2L por bloque | Diálogos por bloque | Respuestas nuevas en 50 bloques | Horas con margen |
|---|---:|---:|---:|---:|
| Ninguna | 20 | 4 | 600 | 128,25 |
| Solo E0 de V01 a V04 | 17 | 4 | 600 | 121,35 |
| Solo trayectoria común de V05 a V08 | 8 | 1 | 150 | 46,59 |
| Ambos grupos por separado | 5 | 1 | 150 | 39,70 |

El mayor ahorro depende del diálogo. Si solo 25 de los 50 bloques pudieran compartir ambos prefijos y los demás se ejecutaran por separado, la estimación sería 83,97 h. Cada 10 s adicionales por respuesta elevaría el total en 1,92 h en secuencial o 0,48 h con un diálogo por bloque. Resultados y supuestos (evidencia local). El número de respuestas no mide tokens ni porcentaje de cuota. Falta cronometrar el bloque protegido y comprobar el comportamiento tras un fallo. Se mantiene la previsión secuencial para planificar.

## Presupuesto provisional de los 50 bloques

El [estimador](../fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py) coteja ocho sesiones ordinarias de desarrollo con los registros de liberación. Son dos escenas y una muestra por brazo en una versión anterior. V01–V04 comparten escena y V05–V08 comparten otra. Esta serie permite presupuestar recursos. No permite estimar efectos científicos, percentiles de la configuración final ni equivalencia entre historiales.

```bash
python3 -B fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py \
  --development .runtime/mvp-general-development
```

Segundos observados desde la cola al cierre, sumados por estado. La columna DQ corresponde a la generación y sus intentos. El panel y la cola se incluyen en el total. La respuesta procede del mecanismo local de desarrollo. F5.3 carece de reloj independiente en estas trazas. Los tiempos incluyen la espera y la gestión dentro de cada estado, sin desglose fiable del coste puro del modelo, preflight, ventana, descarga y postflight.

| Brazo | Qwen | CT2L | DQ | Revisión | Respuesta | OSM | VLM | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V01 | 64,00 | 25,39 | — | — | — | — | — | 89,41 |
| V02 | 66,02 | 25,38 | — | — | — | 6,06 | — | 97,48 |
| V03 | 63,60 | 26,34 | — | — | — | — | 117,44 | 207,40 |
| V04 | 63,86 | 26,38 | — | — | — | 5,80 | 113,37 | 209,43 |
| V05 | 405,22 | 106,79 | 800,00 | 164,30 | 7,50 | — | — | 1.488,83 |
| V06 | 406,80 | 106,48 | 801,43 | 164,48 | 8,65 | 0,45 | — | 1.492,76 |
| V07 | 406,66 | 104,85 | 944,78 | 133,27 | 6,22 | — | 119,43 | 1.719,32 |
| V08 | 428,38 | 105,76 | 795,57 | 164,82 | 10,25 | 0,33 | 114,26 | 1.624,46 |

En los cuatro brazos visuales se conservó el orden por falta de ajuste discriminante. OSM no produjo señal efectiva en V06 y V08. Hay 72 recibos de liberación distintos. Al repetir ese patrón 50 veces se proyectan 1.000 despachos Qwen, 1.000 CT2L, 1.400 DQ y 200 lotes VLM. Con dos prefijos equivalentes por bloque serían 250, 250, 350 y 200. Ambas hipótesis conservan 200 pasos OSM. Las respuestas pasan de 600 a 150 solo si se admite compartir el historial completo. Un despacho puede incluir varias pasadas. Falta medir las inferencias individuales y el servicio real de observación.

Se reemplaza la espera local por tres respuestas de observador por diálogo calculado. El caso secuencial suma las ocho sesiones ajustadas por bloque. El condicional carga V01 y V05 completos y, para las otras seis, solo cola, transferencia y refinamientos correspondientes. Se añaden los segundos de preparación extra por prefijo y se multiplica el total por uno más el margen de interrupciones. Los parámetros son supuestos de planificación. No se repiten ventanas ya contabilizadas ni se extrapolan los 474,19 s de reutilización completa.

| Escenario | s/respuesta | s/transferencia | s extra/prefijo | Margen | Secuencial | Dos prefijos si se acreditan |
|---|---:|---:|---:|---:|---:|---:|
| Favorable | 15 | 2 | 0 | 5 % | 103,20 h · 4,30 d | 30,74 h · 1,28 d |
| Central | 30 | 5 | 65 | 15 % | 124,21 h · 5,18 d | 36,75 h · 1,53 d |
| Conservador | 120 | 15 | 90 | 30 % | 163,52 h · 6,81 d | 48,41 h · 2,02 d |

Planificar con la columna secuencial hasta acreditar la transferencia exacta. Cada prefijo exige las mismas entradas, historial, configuración, reservas y autoridad aplicable. La ventana inicial de otros ensayos llevó cerca de 70 s. El supuesto central de 65 s adicionales no la garantiza. La tabla presupone disponibilidad continua y excluye esperas indefinidas de administración. Antes de decidir el arranque hay que recalcular con ocho cierres protegidos nuevos del candidato definitivo, observador aislado, preparación, liberación, vetos y recuperaciones reales.
