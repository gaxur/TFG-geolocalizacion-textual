# MemoryGuard en GB10

## 15 de diciembre de 2026 · Coexistencia del 8080 ordinario

El titular permite estudiar y ajustar la coexistencia en las consultas ordinarias del TFG. La preparación protegida conserva sus requisitos de reserva, identidad y exclusividad. Los resultados nuevos requieren su propio expediente, con la política de memoria y el adaptador de GPU identificados por huella. No se convierte ningún expediente anterior.

### De dónde procede la exclusividad

| Componente | Evidencia y alcance |
|---|---|
| GPU de esta PGX | Modo de cómputo `Default`. Es una constatación técnica. El modo del dispositivo no acredita permisos de uso. La lectura de memoria global de NVIDIA figura como no disponible en esta GB10. |
| StageLease | Arbitra las operaciones del TFG por identidad, exclusión, evidencia de ejecución y liberación. Puede estar libre mientras NVML cuenta un contexto de cómputo. |
| Controlador y ventana anterior | El inicio, CT2L, el refinador y cada muestra pasiva exigían cero contextos. La espera podía caducar aunque PSI, GPU y swap permanecieran estables. |
| Puerto ordinario y DQ56 | El [adaptador histórico](../scripts/run_dialoguevpr_cuda_recovered.py) imponía cero al arrancar. En vivo solo atribuía un cliente al trabajador verificado. La sonda y los comprobantes de cierre vetaban actividad fuera de ese perímetro. MemoryGuard utiliza además sus propios límites de memoria. |
| Atlas protegido | El [broker](../src/tfg_phase0/pgx_supervisor_broker.py), la sonda de contenedores, los límites del montaje y sus permisos siguen independientes. El [alcance anterior de exclusividad](VALIDACION_FUNCIONAL_ORDINARIA.md#reserva-operativa-de-gb10-para-dialoguevpr) sigue vigente para los perfiles que lo requieren. |

### Medidas y alcance de la adaptación

El monitor local (evidencia local) registró 289 muestras a intervalos de 2 s. Un contexto, 170 MiB declarados, utilización de GPU y memoria 0 % durante el muestreo. Según la [referencia de NVIDIA](https://docs.nvidia.com/deploy/nvidia-smi/index.html), la utilización se refiere al intervalo de medición. La ocupación declarada no representa toda la RAM del proceso ni descarta actividad entre lecturas. Solo se consultaron recuentos, utilización y cantidades de memoria sin identidades de otros clientes.

En 77 operaciones ordinarias monitorizadas durante la serie del 14, los máximos observados de `memory.peak` fueron 1.789.988.864 B en Qwen, 469.643.264 B en CT2L, 11.952.345.088 B en DQ y 1.927.241.728 B en VLM. Las observaciones de cgroup no garantizan la contabilización total de asignaciones unificadas. Para una admisión compartida se exige como mínimo el piso de 40 GiB más el mayor presupuesto de operación, 32 GiB. CT2L conserva su presupuesto de 24 GiB. La revisión CPU tiene 4 GiB. Los picos históricos no reemplazan a los presupuestos. No se suman los bytes que informa NVIDIA a MemAvailable.

- El [adaptador personal](../scripts/personal_shared_gpu.py) solo se instala en los controladores de desarrollo nuevos y vincula una línea de base al permiso. Se admite como máximo un contexto anterior, sin utilización observada y con memoria positiva conocida de hasta 1 GiB, límite elegido a partir del máximo de variación permitido. Se exige persistencia de esa cantidad y del número de contextos en la ventana. No se autorizan por ello clientes adicionales.
- En ejecución se cotejan el recuento agregado antes y después de la lectura, el consumo comunicado por el controlador y el estado del trabajador. Para atribuir una asignación adicional se exigen pertenencia al cgroup propio, descriptor de proceso vivo y descriptores de GPU. Los recibos mantienen el recuento total real, la línea de base permitida y la medición. Los campos históricos de veto indican actividad fuera del alcance permitido. Se conserva la comprobación de Ollama. Las condiciones originales permanecen en los perfiles que carecen de esta autorización.
- La telemetría no identifica al titular de un contexto. No distingue una sustitución por otro con igual consumo ni permite separar la actividad de dos clientes a partir de la utilización agregada mientras trabaja la GPU. El cotejo previo, el control en vivo y la retirada del trabajador deben evaluarse conjuntamente. Este criterio no proporciona exclusividad científica ni una garantía de ausencia de contención.
- El montaje personal se deriva de la versión con SHA-256 `1dd5e0d4d5d8fb293472405dc9f729b286df7dbbe5d8ea826a6225a7d31a307b`. La actualización de NVIDIA dejó una ruta fija de 580.173.02 inexistente. En la copia de desarrollo se verifica versión de módulo, propietario, modo y hash del perfil 580.196.07 y se cambia esa ruta antes de sellar el montaje. El montaje anterior se conserva.

### Lecturas de swap, caducidad y presión real

El primer envío compartido V04 6e36f8fb terminó antes de la sesión con HTTP 409 a las 09:56:23. Quedaban 46 s de estabilidad acreditada de los 60 requeridos al agotarse la espera de 260 s. El navegador observó 269,399 s desde el envío. El muestreo auxiliar (evidencia local) registró entradas aisladas de 1 a 5 páginas de 4 KiB, sin salidas, reclaim directo ni OOM adicional en ese tramo. No hubo claim ni cgroup de modelo.

`personal-psi-v4` diferencia el stock de swap de los cambios en sus contadores. Con al menos 72 GiB disponibles exige que solo cambie `pswpin`, que no crezca la swap usada, que las medias cortas sean cero y que no cambie PSI. Se acota la lectura a 64 KiB/s, 64 KiB en 10 s y 256 KiB en 60 s. Durante la admisión se reservan al menos 12 s limpios para las cuatro separaciones máximas del preflight. Durante el trabajo se exige también ausencia de presión, eventos e intercambio local, sin alerta pendiente, y se requiere confirmación limpia inmediata. La referencia histórica de CT2L y el postflight supervisado conservan sus propios controles.

Se emparejaron 288 lecturas NVML y de memoria con separación máxima de 0,246 s. Se mantuvieron constantes para este contraste los campos ajenos a la ocupación y la memoria. Antes, 0 de 288 instantes cumplían los predicados. Con la adaptación de GPU (evidencia local) fueron 225 y al distinguir la lectura de swap (evidencia local), 248. Son extremos de ventanas solapadas, sin permisos ni inferencias. El mínimo de MemAvailable fue 113,39 GiB. Se observaron dos páginas de entrada y ningún incremento de salidas, reclaim directo u OOM. El replay de 5.120 muestras (evidencia local) siguió conservando los cinco vetos anteriores del candidato.

### V04 y el supervisor adicional de CT2L

Los ensayos del 15 de diciembre conservaron cada envío fallido con su propio identificador. En V04 a1b5bc89, Qwen E0 superó tres invalidaciones anteriores al despacho con una única ejecución. Con el contexto anterior de 170 MiB hubo dos contextos durante el trabajo y se observó un 93 % de utilización. La retirada de Qwen devolvió la ocupación a la base prevista. CT2L no llegó a reclamar reserva. Su preflight de 8,517 s coincidió con un incremento de una página en el muestreo auxiliar. Sin la instantánea interna completa no se puede atribuir a esa página el fallo.

La v5 registra cada preflight repetido. Admite volver a medir antes de reclamar cuando la única anomalía es una lectura de swap acotada. También contabiliza las reducciones de swap usada sin incremento de páginas, observadas en pasos de 40 KiB. Se conserva el control del intervalo entre ventanas y el último preflight tiene que superar íntegramente los requisitos. En la salida las repeticiones se limitan a observar el host después de la retirada.

| Sesión · E0 | Etapa | pswpin anterior → observado | Δ B | Intervalo s | Disponible B | memory.current B | Decisión |
|---|---|---|---:|---:|---:|---:|---|
| 05a0e249 | Qwen | 1322833 → 1322836 | 12288 | 1,0493 | 119718461440 | 435458048 | Aviso, confirmación y liberación |
| 05a0e249 | CT2L | 1322844 → 1322848 | 16384 | 1,0762 | 119861510144 | 2668310528 | Veto histórico por Δ distinto de 0 |
| 4f555ad5 | Qwen | 1322852 → 1322853 | 4096 | 1,0493 | 120177737728 | 21008384 | Aviso, confirmación y liberación |

En el veto de CT2L el máximo medido fue 2700550144 B de 25769803776 B, con swap del grupo en cero. Los acumulados del host se mantuvieron en 84287859 y 82556461 µs para some y full. No hubo PSI local, salidas de swap, reclaim directo ni incremento de OOM. Las lecturas y decisiones de ambos monitores (evidencia local) permiten separar el veto previo de CT2L de la decisión que habría tomado el supervisor general.

La v6 solicita confirmación al supervisor general solo si el único motivo histórico es la lectura de swap, sin alerta anterior, y una copia de ese supervisor predice exactamente el aviso para la misma medida. El supervisor real debe procesar la lectura y confirmar antes de cerrar. En el contraste de CT2L (evidencia local) de 245 muestras y 25 operaciones se mantienen 23 cierres correctos y el veto sin confirmación de V08. El cambio en la V04 de cuatro páginas solo habría permitido seguir observando.

### Actualización de Python sin cambio de modelo

En 4f555ad5 CT2L terminó con FAILED al verificar el intérprete. La actualización a 3.12.3-1ubuntu0.18 de Ubuntu cambió la huella de Python de `1401f5c1…` a `fe64b1ed…`. El paquete superó `dpkg -V python3.12-minimal`. Se verificaron también la arquitectura AArch64, el entorno aislado, sus distribuciones, los ficheros de los paquetes y las bibliotecas de Torch y CLIP, con CUDA sin inicializar. El [verificador personal](../scripts/personal_8080_case.py) exige la huella anterior en el inventario histórico y la nueva en el ejecutable real. El montaje de cada consulta nueva vincula la copia derivada del verificador. Se conservan el inventario, el verificador original, CT2L CPU FP32 con cuatro hilos y las garantías del supervisor. Hay comprobación local (evidencia local) y copia previa (evidencia local). La adaptación requiere una calificación independiente para cualquier uso protegido.

### La comprobación de DQ antes de cargar pesos

En la V08 1fd717e2 se entregó E0 y se detuvo la preparación de Q1. El monitor de DQ observó el paso de 1322876 a 1322877 páginas de entrada en 1,051 s. No cambiaron las salidas (3359977), la swap usada (6140833792 B), los acumulados de PSI del host (84287861 y 82556463 µs) ni el contador de OOM. Hubo confirmación limpia 1,053 s después. La última muestra válida acreditó 120497999872 B disponibles y 310800384 B en el grupo. El supervisor registró luego falta de telemetría porque el grupo ya se había retirado. Se mantuvo la parada y se comprobó la liberación.

El recibo privado de error del propio trabajador DQ indicó `MEMORY_PRESSURE_BLOCKED`, `active_swap_reclaim_or_oom`, sin carga de modelo ni generación, con reintento prohibido. Su sonda hacía una segunda evaluación de cinco muestras con veto ante cualquier entrada de página. La página anterior fue la única anomalía concurrente registrada por el supervisor. El trabajador no persistió los extremos de su propia ventana, de modo que no se puede atribuir el fallo a una lectura interna concreta con certeza. El replay (evidencia local) separa esta operación incompleta de los contrastes con telemetría íntegra.

En el [perfil personal siguiente](../scripts/personal_8080_case.py) se vincula una copia de la sonda al decodificador, el protocolo y el plan de una operación nueva. Se permite una sola segunda medición completa antes de cargar, sin relanzar el trabajador. Se exige que la única causa de rechazo sea una entrada de 1–16 páginas de 4 KiB, con cinco lecturas en 8–12 s, al menos 72 GiB disponibles, sin crecimiento de swap, PSI, reclaim directo, clientes GPU no autorizados ni OOM. El intervalo entre las ventanas y la segunda medición exigen cero entradas adicionales. Se conserva la decisión del control original para la medición final y sigue activo el supervisor en vivo. Los 24 recibos previos (evidencia local) con 120 lecturas válidas no cambiaron. La prueba negativa usa datos sintéticos sin generar presión sobre el host. La copia anterior (evidencia local) incluye el controlador y los controles de montaje.

### Contenedor del revisor personal

En V08 6ef1a1e1 DQ ejecutó Q1. El máximo muestreado en su cgroup fue de 17,12 GiB, dentro del límite de 32 GiB. La revisión no arrancó porque faltaban tanto la imagen local `0e7d364e…` como su base `4ed13751…`. El demonio respondía. No hay prueba del motivo de la desaparición. Se comprobó la imagen del TFG `qwen3-vl-dialogue-worker:lmfe-0.11.3-v4`, identificada por `e19d2217…`, en un contenedor sin GPU (evidencia local) con Python 3.12.3, aarch64, glibc 2.39 y Pillow 12.1.1.

Para nuevas sesiones ordinarias con diálogo se comprueba la imagen por identificador y arquitectura durante la preparación, antes de Qwen. Se mantiene la comprobación en el lanzamiento. El único cambio del archivo del clasificador es la constante de imagen. El revisor sigue en CPU con los mismos pesos, proyector, ejecutables, prompts y criterio, sin red ni dispositivos, con raíz de solo lectura y 4 GiB sin swap. La selección queda ligada a la autorización de desarrollo, las huellas del controlador y el plan de cada operación. La equivalencia de un caso no acredita una sustitución experimental general.

El primer control independiente 330baf06 encontró otra lectura de 4 KiB al pasar de 1323207 a 1323208 páginas en 1,075 s. El grupo consumía 1460695040 B, sin PSI ni eventos locales. Hubo veto, cierre, conciliación y liberación. La v7 aplicó al puerto Docker la cota de lecturas aisladas y exige una muestra limpia mientras el contenedor sigue vivo. Queda vetada una nueva anomalía o la retirada sin confirmación. En el contraste de 186 muestras (evidencia local) de 17 operaciones solo cambió el veto anterior, pendiente de confirmación. El segundo control (evidencia local) cfe9f07e coincidió con el histórico en identificador de revisor, decisión B y justificación. Se usaron dos operaciones independientes del navegador y se comprobaron sus liberaciones. La copia anterior (evidencia local) conserva el perfil previo.

### Comprobación después del acuse en entorno compartido

En V08 139109bf Qwen E0 emitió acuse de terminación correcta con 8028160 B en el grupo. El siguiente intervalo de 1,053 s registró el paso de 1323241 a 1323242 en pswpin, después de la retirada. MemAvailable aumentó de 119827058688 a 119849308160 B. La swap usada permaneció en 6139977728 B y los acumulados de PSI en 84287861 y 82556463 µs. Se preservó el veto por entrada distinta de cero y el resultado no se publicó.

La v8 requiere el recibo auténtico de finalización con éxito, correspondencia de operación y proceso, última lectura viva y acuse unidos por hash, ausencia del cgroup, unidad propia terminada correctamente y ocupación GPU de vuelta a la línea de base en todas las comprobaciones. Se contrasta el gate de PID interior y exterior cuando el recibo de DQ está en la salida. Se distingue un micropulso de PSI de una lectura de swap aislada y no se permiten ambas juntas. Tras 1 s se exige otra lectura sin variación de PSI ni contadores de presión y el postflight continúa siendo obligatorio. Con swap se comprueba además el presupuesto completo de lecturas y un mínimo de 72 GiB. En el contraste real (evidencia local) once de doce acuses cumplían la prueba previa y se rechazaron las modificaciones de PID y de la muestra. El acuse del fallo de Python no fue aceptado. No se inventó una lectura posterior para 139109bf. Se conserva la versión anterior (evidencia local).

### Dos momentos distintos del cierre del revisor

En la V06 0fbbd935 el revisor de Q1 había terminado con código 0 y se había retirado su cgroup. El monitor final observó 1323253 → 1323256 páginas en 1,071 s, tres entradas frente a cero permitidas. La lectura anterior del grupo fue de 1550942208 B. La memoria disponible subió de 119179771904 a 120433668096 B y el PSI no creció. El veto STOPPED_MEMORY se mantuvo con liberación verificada.

La v9 añadió [confirmación de salida de Docker](../scripts/personal_memory_policy.py) mediante dos inspecciones separadas por un segundo, con la identidad armada, el arranque original, la reserva, el resultado y la retirada del grupo comprobados. Se exige proceso terminado con éxito sin OOM, recuperación de la línea base de GPU, memoria suficiente y medición nueva sin actividad de intercambio, PSI ni incrementos críticos. La comprobación de salida no sustituye al postflight. El contraste de 197 muestras de 18 revisiones (evidencia local) identifica la última para pedir confirmación, sin cambiar el terminal histórico. Se conserva la copia anterior (evidencia local).

En la V08 02245564 el clasificador de Q3 dio una decisión B. Ya en el postflight subió pswpin de 1340885 a 1340886 en 2,046 s. El veto exigía cero entradas. La memoria disponible pasó de 120094691328 a 120140619776 B, con 6137860096 B de swap ocupada y avg10 de memoria en cero. Las tres muestras siguientes no añadieron entradas. Se mantuvo FAILED y el supervisor acreditó la liberación tras la conciliación. Se conservaron E2 y las dos respuestas.

La v10 aplica también al revisor el límite de dos nuevas mediciones de cinco muestras tras una salida correcta. Antes exige la reserva de la operación real, PID cero, salida correcta, cgroup retirado y una única causa admisible de inestabilidad por dispersión o lectura acotada. Conserva cada medición sustituida y comprueba el intervalo entre ellas, sin aumento de swap ni nuevos contadores de veto. Un fallo sigue invalidando la publicación. El contraste de 22 revisiones (evidencia local) encontró una sola candidata, 02245564. El recibo posterior de liberación acredita la retirada y una ventana limpia. No se cuenta como entrega recuperada. La prueba previa dio 300 pruebas y 27 subpruebas (evidencia local). Se guardaron la configuración anterior (evidencia local) y las huellas del despliegue (evidencia local).

### Dos lecturas consecutivas en Qwen

La V08 cfbd42f4 completó E1 y recibió la respuesta de Q2. Durante Qwen E2, pswpin avanzó de 1341157 a 1341158 en 1,066 s y a 1341159 en otros 1,168 s. La v10 exigía una segunda muestra sin lecturas, por lo que la segunda página provocó STOPPED_MEMORY. La swap ocupada permaneció en 6137438208 B y pswpout en 3359977. La memoria disponible pasó de 120200335360 a 120181698560 y 120016506880 B. El cgroup llegó a 626868224 B, sin incremento de PSI local ni global, eventos de memoria, OOM ni reclaim directo. La interfaz mantuvo E1. Se acreditó la liberación y se retiró la unidad transitoria que había reaparecido vacía con RemainAfterExit. Se comprobaron nombre, huella, identificador de ejecución y cgroup sin procesos.

La v11 agrupa como máximo dos intervalos contiguos de lectura en vivo. El segundo mantiene el aviso y no reinicia el reloj. Debe haber confirmación limpia con el proceso vivo en un máximo de 3 s desde el primer aviso. Se conservan 64 KiB por segundo y acumulados en 10 s, 256 KiB en 60 s, el mínimo de 72 GiB y todos los vetos por actividad concurrente. La tercera lectura consecutiva, pérdida de telemetría o retirada sin confirmación impiden continuar. Se utiliza el mismo presupuesto en el monitor nativo, el contraste adicional de CT2L y el revisor Docker. La sonda de DQ antes de cargar sigue pidiendo cinco muestras nuevas sin actividad si falló la primera ventana.

El contraste previo (evidencia local) cubrió 6260 lecturas de 252 operaciones con telemetría completa y una operación incompleta. Frente a la regla base hubo diez vetos evitados en el instante observado y seis preservados. La segunda lectura de 0478ca70 queda en aviso sin muestra posterior. Esta comparación no predice la terminación. Se contrastaron además 288 lecturas de 26 revisiones (evidencia local), se superaron 325 pruebas con 32 subpruebas (evidencia local) y se guardaron las huellas de la publicación (evidencia local) y la versión anterior de la política (evidencia local).

### Lectura única durante una operación ya estable

En V07 6d000024 el primer veto de Qwen fue pswpin, de 1341170 a 1341194 páginas en 1,09998 s. Las 24 páginas suponen 96 KiB y exceden la cuota de 64 KiB de v11. La ocupación de swap (6137212928 B), pswpout (3359977), OOM (68), ambos contadores de reclaim directo y los de PSI permanecieron constantes. MemAvailable pasó de 117865017344 a 117854748672 B. El grupo consumía 1788739584 B, con pico de 1788993536 B y límite de 32 GiB. PSI, intercambio, eventos y reclaim directo del grupo a cero. Qwen terminó sin salida válida y con liberación comprobada. El micropulso de 1 µs full en admisión no fue la causa.

En 4625 muestras del host (evidencia local), 110 intervalos de unos dos segundos tuvieron entradas. De ellos, 104 no superaban 16 páginas. Dos tuvieron 17 y 24. Los cuatro mayores alcanzaron 152, 171, 262 y 17554 páginas. Las entradas miden lecturas, sin que demuestren por sí solas una expulsión de memoria contemporánea. Ninguna muestra mostró incremento de pswpout, OOM ni reclaim directo.

La v12 conserva el máximo de 256 KiB por minuto. Permite gastar una parte superior a 64 KiB en una sola observación del monitor nativo en vivo, limitada también a 256 KiB/s. Exige diez segundos previos de estabilidad, ninguna otra lectura contabilizada en el minuto, swap ocupada constante y cgroup identificado con pico inferior al límite de hasta 32 GiB. La siguiente lectura en el mismo tramo de diez segundos veta. Se conserva la confirmación limpia en tres segundos. La regla no amplía los presupuestos de admisión, preparación, cierre ni revisión Docker. En el contraste de 6659 lecturas (evidencia local) solo af6decef entró en la nueva condición. Quedaría pendiente de confirmación. Es una calibración de desarrollo sobre casos ya conocidos. Hay 347 pruebas y 32 subpruebas (evidencia local), copia anterior (evidencia local) y huellas del despliegue (evidencia local).

### Dos ventanas con lecturas tras la salida del trabajador

El siguiente ensayo V07, b8bb30c7, llegó a E1. DQ terminó Q2 con código 0, sin OOM y con el grupo retirado. En la primera comprobación posterior pswpin pasó de 1341197 a 1341250 en 2,048 s. Son 212 KiB, por encima de los 64 KiB permitidos para volver a medir. La swap ocupada descendió de 6137212928 a 6136995840 B. MemAvailable pasó de 120773013504 a 120759296000 B. PSI avg10 se mantuvo en cero. Se conservó FAILED, sin ofrecer la nueva pregunta. La primera ventana de conciliación registró otras once entradas y la siguiente ninguna. Se acreditó la liberación.

La v13 permite emplear, **solo con el trabajador ya retirado y correcto**, hasta 256 KiB en el conjunto de las dos observaciones sustituibles del postflight. Se comprueba que las diferencias de pswpin de las cinco muestras suman exactamente el valor declarado. Una ventana con lecturas nunca cierra la operación. Para publicar sigue haciendo falta una medición completa limpia, dentro del plazo y sin otro veto en los intervalos intermedios. El preflight mantiene su cota anterior. El contraste de los tres recibos (evidencia local) da 53, 11 y cero páginas, con intervalos intermedios sin actividad. La segunda y tercera mediciones históricas pertenecían a la conciliación. No se convirtieron en un resultado válido. Se conservan el contraste previo (evidencia local), los controles (evidencia local), la copia anterior (evidencia local) y el manifiesto (evidencia local).

### Salida de DQ durante el muestreo de la GPU

En V05 f400f2b7, el último trabajador de Q2 terminó su cálculo con código 0. Escribió el recibo de salida en 72328236861070 ns. La lectura del monitor terminó en 72328302290183 ns, 65,43 ms después. La muestra anterior tenía dos contextos, 170 y 299 MiB, descriptores propios y GPU al 95 %. En el intervalo siguiente el recuento pasó de dos a uno durante el muestreo. Habían desaparecido los descriptores del modelo y permanecían 170 MiB con GPU al 1 % y bus al 0 %. La vuelta a la línea base exige 0 % en ambos. El monitor de memoria dio `stable`. El veto fue `foreign_cuda_or_ollama` por la señal CUDA. No hubo acuse de cierre. El proceso de espera terminó en 125 y el supervisor acreditó FAILED con liberación, sin publicar la pregunta. La interfaz mantuvo E1 y una respuesta. No se asigna el 1 % a ningún usuario.

El contraste de 98 monitores y 2154 lecturas (evidencia local) identificó solo esa transición. La corrección v14 limita la nueva medición a un cambio dentro de la propia sonda, tras una lectura de trabajo con descriptores propios, una salida verificada con éxito y el mismo grupo aún vivo, reserva de la operación vigente, cero presión concurrente y el mínimo entero positivo de utilización de GPU. Los demás valores del dispositivo deben coincidir exactamente con el fondo. Tras medio segundo repite una vez la medición completa. Exige 0 %, el mismo contexto y memoria, continuidad de grupo y reserva, recibo idéntico y menos de 3 s entre extremos. Se conservan las dos lecturas. El supervisor sigue siendo el único emisor del acuse. Si no se acredita la recuperación, se conserva el rechazo. Los 24 controles específicos (evidencia local) cubren identidad, tiempo, presión y GPU. La traza histórica carece de una nueva lectura en vivo tras el veto. La nueva ejecución de DQ se documenta a continuación.

### Contraste prospectivo de V05 con personal-psi-v14

El 15 de diciembre, la V05 de desarrollo (evidencia local) llegó al mapa tras E3. La política desplegada conserva la huella SHA-256 `c2539ea4dc62550a3571745643fb5e5c87dca8bd69abf02bc9a674d0eabd810d`. Se cotejaron 19 operaciones reales sin solapamiento ni conciliación posterior. Hubo tres esperas bloqueadas en la admisión de GPU. Tras 63,018, 56,226 y 49,939 s de espera se observaron ventanas limpias con 33,596, 14,503 y 12,464 s adicionales. Estos intervalos están incluidos en el tiempo de consulta. No se volvió a ejecutar un modelo para superar el bloqueo.

En los ocho procesos de DQ hubo muestras con dos contextos, trabajador vivo y descriptores de GPU propios. Se vinculó cada acuse con su muestra y con la huella del recibo de salida correcta. En el acuse y al final faltaban los descriptores propios y quedaba un contexto de 170 MiB con GPU y bus al 0 %. Al final también se comprobó la desaparición de los procesos y cgroups propios y la liberación de StageLease.

| Q2 | Salida a acuse | Medición adicional por 1 % residual |
|---|---:|---:|
| Primer intento | 0,201 s | 0 |
| Segundo intento | 0,591 s | 0 |
| Selección | 0,692 s | 0 |

El cambio de dos a un contexto con un 1 % residual **no se reprodujo en vivo**. Las ocho salidas cumplieron directamente la condición ordinaria. Los [controles de la transición](../fases/04_integracion_ia/Infraestructura/tests/test_personal_memory_policy.py) incluyen cinco negativos adicionales por reaparición de descriptores, cambio de recibo, contexto adicional, presión concurrente y segundo muestreo inválido. El nuevo ensayo acredita el cierre real de Q2 y el funcionamiento ordinario en las condiciones observadas. La recuperación de ese residual preciso queda probada únicamente con entradas controladas. No se modificaron umbrales, política ni garantías de Atlas. No se atribuye causalidad al almacenamiento.

### Recuperación observada ante un incremento grande de pswpin

En V06 d76cbdd7, antes de Q3, el contador del host saltó de 1323285 a 1340839 páginas entre 65107192092056 y 65109080431691 ns del reloj monotónico. Fueron 17.554 páginas de 4 KiB en 1,888 s, unos 68,6 MiB, por encima de la cota de 64 KiB por segundo y de los dos acumulados. La swap ocupada descendió de 6139867136 a 6137921536 B. MemAvailable pasó de 120017231872 a 119979913216 B y el acumulado full permaneció en 82556464 µs. Todavía no había grupo propio de Q3. Los contadores independientes del host (evidencia local) registraron el mismo incremento a las 11:11:21 CET. No permiten atribuirlo a un proceso concreto.

El muestreo descartó el intervalo por actividad de vmstat y cambio de swap. La primera espera terminó sin ventana válida a los 63,059 s. El segundo recibo de la misma operación f12b220a verificó una ventana limpia tras otros 18,581 s de espera. Se verificó una sola reserva de esa operación. El protocolo evitó lanzar durante la anomalía y conservó E2. Esta medición es un control de rechazo y recuperación. Por sí sola no demuestra peligro inminente de OOM.

### Controladores que quedaron sin sesión

El envío 6e36f8fb agotó el plazo de admisión antes del alta. A las 11:45 aún estaban activas las dos unidades de desarrollo, con 164114432 y 97222656 B de memoria y sin swap en las muestras cercanas. Cada almacén de sesiones abre `.service.lock` durante el arranque. La [pasarela](../scripts/serve_personal_8080.py) interpretaba el directorio ocupado como evidencia ambigua hasta caducar el permiso.

Al evaluar el retiro antes de otro envío se reconoce únicamente ese archivo regular, vacío, privado 0600, del mismo usuario y con un único enlace, en los dos almacenes de sesiones de cada controlador. Se exigen directorios de operaciones, despachos y preguntas vacíos. Se mantienen los controles de identidad, titularidad del grupo, proceso único, actividad de sesión, reserva y liberación. El contraste de cinco expedientes (evidencia local) cambió solo el no admitido. Se probaron intenciones, operaciones, enlaces, permisos y contenido inesperado. Conservar la copia anterior (evidencia local).

A las 11:56:07, el envío d776ecb1 retiró automáticamente las dos unidades que nunca llegaron a admitir 6e36f8fb. La última lectura conjunta (evidencia local) registró 249,18 MiB. Se verificaron ambas unidades inactivas con PID cero y el expediente intacto.

### Evidencia al cerrar las inferencias

Entre las 09:50:53 y las 13:21:37, hora peninsular, se conservaron 6323 muestras independientes (evidencia local) con separación máxima de 2,002 s. MemAvailable mínimo de 104,10 GiB. Hubo 43485 páginas de entrada, cero de salida, cero incrementos de OOM, pgscan_direct y pgsteal_direct y 14 µs de incremento para cada acumulado de PSI del host. La suma de memoria actual de la pasarela y los controladores propios alcanzó 1,51 GiB. Solo una rama auxiliar mostró un incremento local de 1 µs some y full. No hubo eventos ni consumo de swap en los grupos auxiliares observados. No se puede atribuir a los auxiliares la actividad de intercambio del host. Las verificaciones de dependencias, archivo y regresión en limpio se reservaron para después de la serie.

Durante Qwen E2 de V07 1f9f52ff se contabilizaron 28 páginas, 112 KiB. La confirmación llegó en 1,103 s y la consulta alcanzó E3. V03 df03ae2b sustituyó dos postflights con dos y una entradas de página, terminó y entregó el mapa sin repetir la inferencia. Del conjunto de los dos días se verificaron nueve confirmaciones en vivo de diez avisos nativos de entrada de páginas. La respuesta fallida de la v10 en cfbd42f4 explica el restante.

El contraste final (evidencia local) usa un perímetro histórico más amplio que la serie de Chromium. Incluye 306 monitores nativos ordinarios de los días 14 y 15, 305 con datos completos, 7414 lecturas comparables y 306 liberaciones. La política base v4 habría vetado 20 trazas. La candidata mantiene seis de esos vetos y cambia 14 en el punto observado, sin nuevos vetos en el resto. Solo seis de las 14 contenían una parada real registrada. Dos se reclasifican como microactividad y cuatro requieren confirmación. El contraste no crea la muestra siguiente ni valida retrospectivamente una inferencia. Se conservan tres incrementos de PSI superiores al umbral, un veto de grupo, un pulso sin confirmación y un veto por actividad de intercambio. Se excluyó del contraste de presión una traza sin telemetría suficiente. De las ventanas guardadas, 213 tenían muestras reproducibles y otras 38 carecían de la serie completa. La referencia admite 131 de esas 213 frente a 213 en la candidata. Proceden de ventanas ya obtenidas, sin evidencia de la recuperación de las 38 restantes. No hay base para estimar la tasa de admisión insegura en cargas futuras.

### Almacenamiento y recuperación

El error de creación de temporales del día 14 se produjo alrededor de una crisis de memoria del host. Los registros consultados (evidencia local) de la pasarela y el kernel no precisan el error de escritura subyacente ni registran ENOSPC en ese corte. La lectura posterior dio 105.871.695.872 B disponibles, con inodos libres. No se ha podido establecer cuánto espacio quedaba durante el incidente ni atribuirlo a saturación del volumen. Se mantiene la comprobación de disco ya existente.

Las copias de antes de la coexistencia (evidencia local) y antes del ajuste de swap (evidencia local) tienen manifiestos independientes en el mismo directorio de trabajo. Se conserva la publicación reversible del 8080 sin modificar las unidades protegidas.

## 14 de diciembre de 2026 · Política del 8080 ordinario

El titular autorizó recalibrar los criterios internos. Se aplica a controladores personales nuevos del perfil `exterior-interactivo-nativo-v9`, con política [personal-psi-v3](../scripts/personal_memory_policy.py) copiada y sellada por sesión. La instalación se hace en el proceso privado del controlador antes de crear sus puertos. Se conserva la implementación DQ56 del supervisor, el control histórico adicional de CT2L y los perfiles protegidos. La propuesta offline de diciembre sigue inactiva.

### Reconstrucción anterior al cambio

El [replay](../fases/04_integracion_ia/Infraestructura/scripts/replay_personal_memory.py) del día 14 hasta la publicación incluyó 125 operaciones físicas en modo normal. Con 3.257 muestras reprodujo los estados y motivos de v4 sin diferencias. Los 125 despachos tienen liberación. De 114 recibos de admisión, los 87 completos pasan las dos políticas. Hay 19 esperas agotadas y ocho invalidaciones durante el preflight sin muestras crudas suficientes. Se conservan por separado en el registro privado (evidencia local), con expedientes, rutas relativas, huellas de monitor, métricas y decisiones. Se excluyen expedientes ajenos al 8080.

Los tiempos siguientes son intervalos entre lecturas monotónicas. La duración acumulada del atasco se expresa en µs. Los totales son del host, en orden `some / full`. La duración exacta de cada episodio individual y su origen no se deducen de estos contadores. El tiempo de `full` puede estar incluido en `some`. La [documentación PSI de Linux](https://docs.kernel.org/accounting/psi.html) distingue los acumulados de los promedios. Un `avg10` impreso como 0,00 % es compatible con los deltas de la tabla.

| Expediente y etapa | Anterior | Observado | Δ µs | Intervalo s | MemAvailable GiB | current GiB | Decisión v4 y contraste |
|---|---|---|---|---:|---:|---:|---|
| V04 48c155a3 · VLM E0 | 288419906 / 287902192 | 288423893 / 287906157 | 3987 / 3965 | 1,0066 | 85,08 | 1,85 | Exceso individual, se mantiene |
| V04 9c1e450a · Qwen E0 | 288447345 / 287929438 | 288450910 / 287932972 | 3565 / 3534 | 1,0076 | 84,59 | 1,52 | Exceso individual, se mantiene |
| V08 394b550f · VLM E2 | 289273137 / 288754008 | 289279119 / 288759921 | 5982 / 5913 | 1,0054 | 84,45 | 1,88 | Exceso individual, se mantiene |
| V06 a750698b · DQ para Q1 | 289290190 / 288770842 | 289323778 / 288804413 | 33588 / 33571 | 1,0052 | 86,36 | 3,66 | Presión local y reclaim del host, se mantiene |
| V04 a8c3e5f3 · Qwen E0 | 291090505 / 290392117 | 291090525 / 290392137 | 20 / 20 | 1,0081 | 84,39 | 2,01 | Primer aviso, pasa a diagnóstico |
| V04 a8c3e5f3 · Qwen E0 | 291090525 / 290392137 | 291092015 / 290393614 | 1490 / 1477 | 1,0063 | 84,20 | 2,13 | Segundo pulso, queda pendiente de confirmación |
| V08 63f5ef63 · Qwen E0 | 291105252 / 290406070 | 291105266 / 290406084 | 14 / 14 | 1,0084 | 86,24 | 0,02 | Primer aviso, pasa a diagnóstico |
| V08 63f5ef63 · Qwen E0 | 291105266 / 290406084 | 291105267 / 290406085 | 1 / 1 | 1,0066 | 85,98 | 0,37 | Segundo pulso tras 5,032 s, se permitiría continuar |

Los seis vetos se produjeron con despacho ya registrado. En la última V08 aún no había contexto de cómputo y la decisión precede al primer marcador de comprobación de pesos. Se conservan marcadores posteriores durante la parada. No se acredita una generación acabada. En las seis operaciones el presupuesto era de 32 GiB. Las cinco sin presión local mantuvieron los contadores PSI locales a cero. En V06 ambos crecieron de 0 a 15.989 µs y el host sumó 5.758 en cada uno de `pgscan_direct` y `pgsteal_direct`. El grupo no incrementó esos contadores. No se observó incremento de eventos de límite u OOM en esos cortes ni de intercambio de páginas del host. El contador histórico de OOM del host era 4. La swap estaba prácticamente llena, por lo que su capacidad libre no se suma al margen disponible. La RAM y los contextos CUDA de GB10 comparten memoria física. Los bytes del asignador CUDA, la memoria del grupo y MemAvailable no se suman como reservas independientes. El máximo muestreado de `memory.current` difiere del [pico del cgroup](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory). No se imputan los picos ni las medias largas ausentes en v4.

**V06 c24fdee8, Q3 tras E2.** Con dos respuestas y tres recuperaciones, el intento de pregunta quedó en `GB10_UNSAFE` antes de reclamar StageLease. El preflight se invalidó tras 49,864 s de espera y 3,569 s de comprobación nativa. Después se agotaron 63,022 y 63,004 s. Los contadores de cambios some/full fueron 1/1, 1/1 y 2/1. La ventana anterior se vaciaba ante cualquier desigualdad de total. No se conservaron los extremos, incrementos, duración de los pulsos, memoria disponible ni causas simultáneas completas. No llegó a existir un cgroup de Q3. Estos tres vetos no se cuentan como evitados.

**Posdespacho.** V04 48c155a3 y V06 a750698b conservaron al cierre un avg10 máximo de 0,18 y 0,80 %. V08 ca4ae0ce registró 529 de incremento en ambos contadores de reclaim directo al cerrar. En V03 5d210da2 el worker visual terminó con código 0, sin contexto CUDA. Las cinco muestras en 8,010 s variaron entre 92.556.283.904 y 94.216.167.424 bytes. La amplitud de 1.659.883.520 superó 1.073.741.824. El supervisor publicó FAILED sin salida y mantuvo la reserva. Se cotejaron 160 activos, identidad, permiso, proceso y cgroup. Conciliación (evidencia local) bajo exclusión, con cero contextos, PSI 0 y deltas bloqueantes vacíos. Se preservó el terminal. Los cuatro cierres tardíos tienen comprobante independiente.

### Criterio y límites de la comparación

- Se calcula `100000 × Δtotal_us / Δtiempo_ns` para cada indicador. La admisión conserva 60 s, al menos 31 muestras, cadencia de 2 s, hueco máximo de 3 s, identidad de arranque y custodia, cero contextos, grupos anteriores retirados, 40 GiB disponibles y amplitud máxima de 1 GiB. El último pulso requiere al menos 2 s de recuperación observada. Un retroceso invalida la continuidad. Se registran los pares de muestras con cambios para poder auditar ventanas descartadas.
- Se conserva el máximo unitario existente de 2.000 µs y 0,20 % del intervalo. Como límites candidatos, en 10 s se permiten como máximo dos veces ese tope en some, una vez en full y cuatro intervalos activos. En 60 s se permite tres veces ese presupuesto de 10 s. Tres intervalos activos consecutivos se vetan si en los últimos 10 s se han superado 100 µs. Desde v3, los límites de frecuencia solo se aplican si alguno de los dos acumulados supera 100 µs en 10 s o 600 µs en 60 s, según la ventana evaluada. Los límites de magnitud siguen siempre activos. Se carga entero el intervalo por su extremo final. Se acota así la repetición incluso cuando las medias impresas no varían.
- En ejecución se conserva el punto de control de v4 posterior a las comprobaciones obligatorias. Hasta 100 µs aislados del host sin corroboración local pasan a diagnóstico. Una señal mayor dentro del presupuesto requiere confirmación limpia en la siguiente muestra, antes de superar 3 s. Tras 10 s limpios se puede rearmar el aviso de PSI. No se rearma un aviso de reclaim por este mecanismo. PSI y reclaim simultáneos, presión del cgroup, cambios de identidad, OOM, swap activa, falta de margen o avg10 de al menos 0,10 % conservan el veto. Se recogen avg60 y avg300 para interpretar la tendencia y no para anular un veto. Se registran peak, current, max y swap del grupo vivo.
- Los límites son hipótesis operativas basadas en los topes de DQ56 y su perfil CPU, contrastadas con las trazas. Los dos vetos por repetición habrían cambiado de decisión en el instante registrado. La muestra siguiente de V04 falta. No se puede deducir la finalización, la latencia ahorrada ni una tasa de falsos positivos o admisiones inseguras sin verdad de referencia. Los cuatro vetos restantes se conservan por precaución, uno con presión local corroborada.
- Si solo falla la amplitud tras una salida limpia y retirada del grupo, se guardan las lecturas y se vuelven a tomar hasta dos series completas antes del terminal. Para un terminal fallido sin salida se concilia la liberación sin sustituir el resultado. La espera de admisión comprueba el mismo permiso antes del claim y respeta expiración y cancelación. No se reenvía un permiso gastado. La verificación de activos y los cierres siguen siendo obligatorios.

### Ajustes durante la validación real

Las cifras de PSI son acumulados del host en µs y se indican en orden some/full. En los dos vetos nuevos por PSI aislada, las medias 10/60/300 s y los deltas locales fueron cero. En los intervalos que decidieron esos vetos no hubo cambios de vmstat.

| Versión y etapa | Observación | Decisión y seguimiento |
|---|---|---|
| v1 · V06 9252c522 | Ventana inicial de 33 muestras en 60,858 s con pulsos 18/17 y 168/168. La de Q3 cubrió 60,13 s. | Admisión, tres preguntas generadas, cuatro rankings físicos y 14 liberaciones. |
| v1 · V08 b697de8c · CT2L E1 | Tras el acuse, 291117700/290418309 → 291117743/290418353, Δ 43/44 en 1,014720 s. MemAvailable 92.982.919.168 B. Último grupo vivo 8.704.000 B, pico 468.393.984 B sobre 24 GiB. Grupo retirado y cero contextos. | Veto por señal sin confirmación tras la salida. Se descartó la salida de E1 aunque hubo cálculo físico. Se conservaron E0 y una respuesta. |
| v2 · V08 172cd944 · Qwen E3 | En preflight 291119832/290420432 → 291119833/290420433, Δ 1/1 en 1,317907 s. MemAvailable 92.811.890.688 B, cero contextos, aún sin cgroup. | El pulso exigió una cola limpia. Tras 48,059 s y 3,668 s de preflight, el mismo 40087a82 pasó con 34 muestras tras 2,330 s y 4,362 s de comprobación. Un solo despacho. |
| v2 · V05 146d081f · Q3 | Dos lecturas inválidas y espera de 63,017 s. Nuevo preflight aprobado tras otros 48,864 s con 33 muestras. | Una sola operación 85a7dd91. Se conservó E2 y se llegó a E3. Sin evidencia para atribuir las dos lecturas a PSI. |
| v2 · V07 de2a95a1 · VLM | 291119977/290420574 → 291119981/290420578 → 291119983/290420580. Pulsos de 4 y 2 µs en 1,005393 y 1,023259 s. MemAvailable final 90.502.791.168 B. Pico 1.842.888.704 B sobre 32 GiB. La referencia detendría la operación. | El proceso completó la evaluación, se abstuvo de ajustar y liberó. |
| v2 · V04 7139a9dc · VLM | 291121226/290420983 → 291121266/290421023, tres intervalos consecutivos con 1, 25 y 14 µs en unos 3 s. Último intervalo 1,006909 s. MemAvailable 90.381.504.512 B. Grupo 1.824.210.944 B de uso y pico sobre 32 GiB. Un contexto propio. | Veto por frecuencia. El postflight registró además dos entradas de swap. Se preservó el fallo, se verificó la recuperación y se liberó automáticamente. |
| v3 · V04 0299d1e4 · arranque | HTTP 503. El controlador no pudo inicializar NVML. El kernel documentó biblioteca 580.196.07 y módulo 580.173.02 a las 17:00:15 CET. | Sin sesión, claim ni inferencia. Tras el reinicio del equipo, módulo y biblioteca 580.196.07, sonda NVML operativa. Registro local (evidencia local). |

**v3 · V04 e01d4260, antes de la sesión.** Tras el reinicio se agotó el plazo de 260 s de la pasarela (269,481 s desde el envío). HTTP 409, sin claim, cgroup de modelo ni inferencia. Entre las 17:15:50 y las 17:20:18, el muestreo auxiliar independiente (evidencia local) observó 60.613.472 a 114.118.308 KiB disponibles y `full avg10` de hasta 0,76 %. PSI 8/8 → 190738/177868, nueve salidas de swap, 83.819 páginas escaneadas y 83.584 recuperadas directamente, cero OOM. Entre las 17:19:08 y 17:19:10, PSI 61314/49625 → 144004/131330, Δ 82690/81705 µs en 1,999895 s, con 81.268.836 KiB disponibles al final. Se superaron los límites de amplitud, PSI individual y promedio y se observaron señales de reclaim y swap. La telemetría independiente no está sincronizada muestra a muestra con el controlador. Se conservó el veto y se esperó en pasivo antes del siguiente envío.

Desde v2, solo para un micropulso posterior a la retirada del cgroup se permite una lectura adicional con el proceso ya terminado. Deben coincidir el recibo de salida correcta, PID, operación, hashes del acuse y de la última muestra limpia con cgroup. Se exige ausencia de aviso anterior, contextos y actividad de swap, otra lectura limpia tras un segundo dentro del plazo y postflight completo. En la V08 detenida se verificó el acuse real (evidencia local) y se rechazaron mutaciones de PID y de la muestra. Las lecturas de postflight no incluyen los acumulados de PSI necesarios para reconstruir la confirmación. No se convierte retroactivamente la V08 fallida en éxito.

En v3 se corrigió el veto por frecuencia de V04. La tolerancia de 100 µs por 10 s procede del límite conservador de microseñal, aplicado al conjunto de los intervalos. También se conserva el diagnóstico de muestras inválidas durante la admisión, con recuentos agregados. Las ventanas previas sin información íntegra siguen sin ser clasificables.

### Coordinación y restauración

Se serializaron las consultas, se aplazaron el cotejo completo de recibos y los barridos de expedientes hasta quedar libre la reserva y se limitó la observación auxiliar a contadores cada 2 s con prioridad baja. Se conserva el control previo de caché de ficheros del proyecto con los modelos inactivos. No se vació la caché del sistema ni se detuvo actividad ajena. La telemetría de las unidades 8080 incluye la pasarela y los controladores. No mide individualmente el navegador, todas las tareas de desarrollo ni otros usuarios.

De 14:59:54 a 16:58:34 CET hubo 3.561 lecturas. El máximo combinado muestreado de las unidades fue 1.596.825.600 B, sin PSI local, eventos ni swap del grupo. En el host hubo 3 entradas y cero salidas de swap, Δ PSI 3.839/2.984 µs, sin reclaim directo ni OOM adicional. Entre las 16:58:34 y las 17:03:28, ya sin inferencias, hubo 92.300 entradas de swap y Δ PSI 6.874/6.335 µs. Estos datos no identifican el origen de la actividad. Se separan los arranques para evitar deltas espurios.

La copia anterior (evidencia local) y su manifiesto (evidencia local) preceden al cambio. Para revertir en reposo, comprobar primero el manifiesto desde la copia, revisar diferencias posteriores y restaurar solo los módulos del controlador, la pasarela y la ventana previa. Despublicar la referencia a la política nueva con esos módulos. Validar y volver a publicar por `scripts/personal_8080.sh publicar`. Conservar expedientes, pruebas, documentos y reservas. Los manifiestos de v1 (evidencia local), v2 (evidencia local) y v3 (evidencia local) vinculan código y contrastes previos a cada publicación.

## Auditoría offline del 2 de diciembre

**Auditoría cerrada el 2 de diciembre de 2026.** El titular aprobó mantener
DQ56 v4 y las guardas adicionales vigentes. La candidata queda desactivada.
Continúa la observación en sombra sobre las inferencias necesarias. El replay
identifica un defecto del aviso único de DQ56, pero la mejora observada se
limita a un caso histórico de CPU usado para el diseño. Carecemos de base
para relajar el 0,10 % operativo, elevar el presupuesto de reclaim o
activar una política distinta en GB10. Priorizar la espera antes de la
reserva, la telemetría por fase y las operaciones funcionales ya previstas.

## Implementación y políticas actuales

Se cotejó el SHA-256 del puerto instalado en lectura, el de la copia
archivada y el inventario de custodia. Los tres fijan
`4b463b8525e5cab17793e2dfdcb1c21f18ee3e2cf946cd0dee1dede413e11cda`.
Las reglas originales precedieron a DQ56. El monitor residente DQ19
controlaba RSS, RAM, swap, reclaim y OOM. Las primeras ejecuciones
ordinarias añadieron guardas globales y, posteriormente, cgroup y
contadores PSI. DQ56 v2 detuvo un pulso de 15 µs. V3 introdujo un único
aviso. V4 retuvo la excepción proporcional al intervalo, añadió motivos
y comprobaciones de continuidad conservadoras y mantuvo la combinación
PSI más direct reclaim como veto. La variante CPU permite micropulsos
globales bajo presupuesto. La corrección `close-v1` reconoce una carrera de
retirada del cgroup del worker propio con cierre limpio probado.
El cambio de H26 `stable-swap-v2` dejó `pgmajfault` como diagnóstico al
comprobar que los fallos mayores aislados también ocurrían en ventanas
sanas. [Historial de DQ56 y Q2](EXPERIMENTS.md) · [D097](DECISIONS.md#d097--stable-swap-v2-para-h26) ·
[Inventario](../config/pgx_custody/inventory.json) · [Adaptador de cierre](../scripts/dq56_host_close.py).

| Componente y ruta | RAM previa y en ejecución | Límite del grupo y watchdog | PSI, swap, RSS y CUDA |
| --- | --- | --- | --- |
| Qwen textual nativo, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 240 s en E0 ordinario | DQ56 común. El puerto admite `MemorySwapMax=0` si lo fija el plan. El E0 auditado no fija ese campo. |
| CrossText2Loc nativo, GB10 FP32 con TF32 permitido | Preflight ≥64 GiB por reserva de 24 GiB. Suelo común 40 GiB en vivo | 24 GiB, swap local 0, 240 s | DQ56 y guarda CT2L histórica. El contrato de TF32 y la calificación acreditada permanecen disponibles. |
| DQ-Pilot secuencial, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 300 s en el perfil secuencial | DQ56 común más watchdog. Las trazas del worker dan información de fases visual, prefill y decode cuando se persisten. |
| F5.3 selector híbrido, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 480 s en el alcance singular | DQ56 común. Caché estática ligada al plan. Rama determinista CPU bajo su propio control de duración. |
| Qwen3-VL-8B-Instruct conjunto, GB10 BF16 SDPA | Suelo común de 40 GiB | 32 GiB, 480 s | DQ56 común. Gate y claims comparten carga. El puerto CUDA histórico de VLM en contenedor utilizó la guarda CT2L. |
| DQ-Pilot CPU histórico | Suelo común de 40 GiB en DQ56, perfiles antiguos según archivo | Depende del plan, historial incluye 32 GiB | Variante CPU de micropulsos cuando la declara el monitor. DQ19 residente controla RSS >32 GiB, PSI y deltas host a 1 s y conserva snapshots CUDA diagnósticos si el backend los aporta. |
| Qwen y F5.3 CPU en Docker, políticas A/B | 40 GiB, oscilación de preflight ≤1 GiB. La puerta A toma tres muestras separadas por 1 s. | RSS ≤32 GiB. Presupuesto histórico E0 de 360 s y watchdog por plan. | CUDA vacía en el puerto CPU. PSI 0,10 % global/local, y en B también deltas normalizados de la ventana móvil de 10 s. B observa cada ~0,5 s, tolera un reclaim global sin señal local por ventana y veta repetición antes de 10 s, deltas de swap/OOM globales y reclaim/swap/OOM del grupo. Telemetría incompleta falla en cerrado. |
| Expansión y otros contenedores históricos | Reserva del límite del grupo sobre 40 GiB en expansión | Sellado por lote. En expansión, límite igual para `--memory` y `--memory-swap` | Guarda CT2L de contenedor. El caso de cartografía queda identificado aparte de las inferencias. |
| Supervisor PGX, frontend ordinario y factorial | Consumen el preflight y el terminal del puerto. La capa de publicación comprueba la liberación | Por perfil y alcance sellados. El factorial agrega su ventana global y margen de cierre | El motor de memoria está en el supervisor o puerto. Los demás consumidores aplican identidad, autorización, estado y publicación. Algunos montajes ordinarios históricos seleccionan puertos CPU o Docker distintos de los nativos. |

Los 32 GiB y 24 GiB anteriores son topes de cgroup. El puerto nativo llama
a `ProcSampleProvider(target_pid=None)`. Sus campos RSS y swap de proceso
en cero son valores sin PID objetivo. El monitor usa la consulta CUDA
para identificar PIDs ajenos y vigila la memoria del grupo, sin un tope
independiente de RSS ni de bytes del asignador CUDA. Los picos del
asignador proceden de workers y recibos que los instrumentan. CUDA
separada, `MemAvailable` y RSS responden a preguntas distintas.
[Qwen](../scripts/pgx_native_qwen.py) · [CT2L](../scripts/pgx_native_ct2l.py) ·
[DQ-Pilot](../scripts/pgx_native_dq.py) · [F5.3](../scripts/qualify_f53_selector_supervised.py) ·
[VLM](../scripts/qwen_vl_gb10_supervised.py) · [Expansión](../fases/03_catalogo/Candidatos/scripts/run_guarded_expansion.py) ·
[Puertos ordinarios](../backend/atlas_api/dialogue_native.py) ·
Guarda B archivada (evidencia local).

### Preflight, ejecución y cierre

- **Admisión.** Cinco muestras a intervalos de 2 s, unos 8 s más sondas.
  Se toman el mínimo de `MemAvailable` ≥40 GiB, oscilación ≤1 GiB,
  `avg10` global <0,10 %, deltas de swap, reclaim directo y OOM en cero
  y disco ≥128 MiB. Se verifican perfil y archivos, unidad/cgroup,
  compatibilidad y aislamiento requeridos por el plan, inventario
  incompatible, CUDA ajena, Ollama y StageLease. CT2L suma su margen de
  reserva. La ocupación de swap y los fallos mayores son diagnósticos.
  La estabilidad sirve para admitir un lanzamiento. Los efectos de una carga
  en ejecución se juzgan a partir de sus muestras posteriores.
- **En vivo.** Baseline al armar y pausa nominal de 1 s entre muestras,
  más el tiempo de consulta. Una sola muestra por debajo del suelo o con
  `avg10` global o local ≥0,10 % para inmediatamente. Tras baseline
  también paran un delta de swap I/O u `oom_kill` global, cualquier delta
  PSI local, reclaim directo local o evento `low/high/max/oom/oom_kill`
  del grupo, con `oom_group_kill` cuando está disponible. PSI global más
  reclaim directo global también para. El `avg10` se evalúa antes que
  los deltas PSI y puede ocultar otros disparadores en el motivo registrado.
- **Aviso v4.** Un pulso global sin señal local puede avisar, incluyendo
  reclaim directo global aislado. Para PSI rigen 100 µs históricos o la
  tolerancia proporcional de la muestra, 0,20 % con tope 2.000 µs para
  intervalos de hasta 3 s. Una siguiente muestra limpia en hasta 3 s
  confirma recuperación. El aviso queda gastado durante toda la
  operación. Cualquier nuevo pulso elegible vuelve a vetar aunque hayan
  transcurrido minutos. La variante CPU permite pulsos de hasta 100 µs
  con tasa ≤0,20 %, intervalo ≤3 s y presupuesto agregado de 100 µs en
  10 s. Su presupuesto se conserva.
- **Guarda histórica CT2L.** Evalúa identidad y completitud desde su puerto,
  PSI `avg10` global y local de 0,10 %, swap local 0, eventos de límite u
  OOM, y una excepción de reclaim por operación con ≥60 GiB de RAM,
  intervalo ≤2 s, hasta 8 MiB global, 2 MiB local y 50.000 µs de PSI local
  por intervalo. En el puerto nativo actúa antes de DQ56 en la espera.
  La coincidencia de umbrales duplica chequeos. DQ56 para algunos
  incrementos locales que la guarda CT2L toleraría por sí sola. Un veto de la
  guarda histórica se persiste en `ct2l-memory-stop.json` y puede aparecer
  como `memory_telemetry_unavailable` en la traza principal.
- **Pérdida de datos y cierre.** Las lecturas incompletas, cambio de
  dispositivo/inodo, regresión de contadores, reloj no creciente o pérdida
  de cgroup vivo fallan en cerrado. El adaptador de cierre exige un segundo
  readback de la misma invocación con salida 0 para aceptar la desaparición
  concurrente. El host y los PIDs externos siguen bajo vigilancia.
  DQ56 usa watchdog y señaliza solo la unidad propia, primero TERM y
  después KILL si procede. Postflight vuelve a medir cinco muestras,
  coteja invocación, salida, cgroup y CUDA, y retiene StageLease si la prueba
  de liberación falla. La reconciliación vuelve a acreditar recursos de la
  misma invocación y conserva decisión y autorización consumida.
- **Riesgos de instrumentación.** Las sondas y el sleep hacen variable la
  cadencia. El timestamp del puerto se toma tras lecturas sucesivas de
  host y cgroup. Sus ventanas tienen un desfase. El archivo host PSI se
  lee dos veces en la misma muestra al reutilizar la sonda de preflight.
  El monitor actual registra únicamente `avg10` y `total`, aunque
  algunas marcas de fase contienen el PSI completo. El primer sample
  arma baseline y no puede detectar actividad anterior por delta.
  CT2L impone el límite de hueco también en vivo. En DQ56 base, fuera de
  la confirmación, un hueco largo puede diluir un delta. El watchdog
  conserva su límite independiente. [StageLease y custodia](PGX_CUSTODIA_INTERVENCION.md) ·
  [Cierre ordinario](../scripts/dq56_host_close.py) · [Despacho PGX](../src/tfg_phase0/pgx_supervisor_dispatch.py).

## Interpretación de PSI y último veto de Qwen

PSI de memoria mide fracción de tiempo con tareas detenidas esperando
memoria. `some` indica que se afecta al menos una tarea y `full` que
todas las tareas no ociosas del ámbito están detenidas a la vez. Los
tiempos se solapan y se leen por separado. `avg10`, `avg60` y
`avg300` son promedios exponenciales en porcentaje, con memoria del
historial anterior a cada muestra. Para un intervalo observado, calcular
`100 × Δtotal_us / Δtiempo_us` usando reloj monotónico y la misma
identidad de cgroup. Registrar cada valor de `some` y `full` sin
sumarlos. Un 0,36 en PSI significa 0,36 %, equivalente a 0,0036 como
fracción. El redondeo de `avg10` puede ocultar micropulsos que sí
aparecen en el total. La medida global revela impacto en la PGX y
la local en las tareas del grupo. La procedencia de la presión y el
riesgo de OOM requieren telemetría adicional.
[PSI de Linux](https://docs.kernel.org/accounting/psi.html) ·
[Medias en el kernel](https://github.com/torvalds/linux/blob/master/kernel/sched/psi.c#L331-L343) ·
[cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).

Qwen E0 ordinario, operación nativa `36e8382ef7bd`, arrancó con
preflight conforme, ≥89,84 GiB disponibles y `avg10=0,00 %`. Las
13 primeras muestras DQ56 quedaron en 0,00 %, incluidos los deltas
PSI entre ellas. La muestra 14 vetó a **0,634 s** de la marca inicial de
prefill, **12,478 s** desde el baseline. El terminal inicial salió a
**30,359 s** de pared. Ningún token de salida ni propuesta se persistió.
[Informe y recibos E0](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026).

| Señal | Observación acreditada |
| --- | --- |
| PSI avg10 | 0,36 % `some` y `full`, tanto global como en cgroup. La sonda escribió `host_psi_high` por el orden de los predicados. |
| Totales en el intervalo de 1,029461 s | Host +58.510/+58.010 µs, equivalente a 5,68/5,64 % del intervalo. Cgroup +41.014/+41.014 µs, aproximadamente 3,98 %. Estas tasas usan los timestamps del puerto y sus lecturas sucesivas. |
| Cronología del pulso | El snapshot del worker junto a `prefill_start` ya tenía los 41.014 µs locales y los incrementos de reclaim global, con `avg10` aún 0,00. Por tanto, observar el veto dentro del prefill no sitúa el origen del pulso dentro de esa fase ni antes del lanzamiento. |
| Reclaim, faults, swap y OOM | +15.502 en cada contador global de páginas escaneadas y recuperadas, unos 60,55 MiB en cada contador de páginas de 4 KiB, sin sumarlos. Cero reclaim directo local, un major fault global y uno local en ese intervalo, cero variación de swap I/O y cero delta de OOM o eventos del grupo. Cerca de 16 GiB de swap ya ocupada globalmente y unos 11,5 MiB libres en la marca de fase. Swap local 0 en dicha marca. |
| RAM, RSS y CUDA | 87,63 GiB disponibles al veto, 1,36 GiB máximos muestreados en `memory.current`, RSS ≈0,98 GiB en la marca de prefill. Los 16,38 GB mapeados son tamaño de pesos, con residencia y pico CUDA en el veto indeterminados. La lectura de métricas del grupo no atribuye la totalidad del uso físico del iGPU. |
| Liberación | SIGTERM propio, sin OOM observado. El postflight inicial aún midió 0,36 % y retuvo la liberación. La reconciliación midió 0,00 % con deltas bloqueantes vacíos, cgroup retirado, cero PIDs CUDA y StageLease libre. |

El episodio quedó corroborado por presión local y reclaim global.
La evidencia es insuficiente para certificar presión sostenida, OOM
inminente o la autoría del reclaim global. Aun omitiendo los promedios,
v4 también habría detenido por PSI local o por la combinación de PSI
global con reclaim directo. La candidata conserva los tres.

## Incidencias históricas y comparación con controles

El inventario contiene 98 trazas únicas DQ56, 22 copias deduplicadas,
6.854 muestras y 42 terminales de worker `SUCCEEDED`. Encontró
34 terminales `STOPPED_MEMORY`, 31 con STOP explícito de MemoryGuard y
tres monitores iniciales con deltas de reclaim pero sin motivo estructurado.
Entre los 34 terminales se acreditaron cuatro condiciones críticas según
el criterio vigente de swap/OOM, una con pulsos por encima de 100 µs en
intervalos consecutivos, dos posiblemente conservadoras y 27 con evidencia
insuficiente para certificar criticidad, persistencia o conservadurismo.
La categoría crítica por swap acredita actividad vetada, cuya magnitud
puede ser de una sola página. La presión consecutiva no implica una
meseta continua o degradación grave. Inventario y replay (evidencia local).

Se inventariaron además 66 monitores de contenedor deduplicados, incluidos
lotes cartográficos, con 18 vetos por sus guardas. Catorce reproducen el
conjunto de métricas disparadoras con la revisión archivada de la guarda
CT2L. Cuatro divergen. El archivo mezcla revisiones y conserva una cola de
hasta 16 muestras por contenedor, que puede omitir el origen de un aviso.
Las cinco trazas del runner residente
quedan como evidencia documental. También se cotejaron 33 veredictos de
la política B CPU, 25 de éxito y ocho de memoria, con motivos de swap
global, reclaim, PSI reciente, timeout o telemetría esencial. Sus recibos
recogen decisiones y episodios, con cobertura parcial de las sondas para
replay. Los recuentos de formatos se conservan
por separado porque una misma operación puede haber escrito varias trazas.
La búsqueda por nombres privilegia los formatos normalizados. Un
subdirectorio de raster histórico era ilegible para esta cuenta y los
receipts del grupo de revisión científica quedaron fuera. La cobertura
mide el archivo accesible y no estima una tasa de fallos de la PGX.

| Expediente | Señal observada y fase | Valoración |
| --- | --- | --- |
| Q1 DQ, transferencia y varios prefills del 23–30 de noviembre | Swap de una o dos páginas, o PSI local y reclaim de hasta decenas de miles de páginas. En una Q1 el pulso global de 9.905 µs llegó antes del primer token con PSI local y otros deltas decisivos en cero. | Conservar el veto de swap/combos. Las trazas censuradas de PSI global aislado carecen de duración y atribución suficientes para reconfigurar el umbral. [Registro](EXPERIMENTS.md#2026-11-27--q1-histórica-interrumpida-por-memoryguard) · [Contraste prefill](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-21-transición-del-encoder-al-prefill-en-gb10). |
| Q2 CPU del 24 de noviembre | Dos pulsos de 1 µs a 60,718 s, con estabilidad intermedia y sin señal local ni otros bloqueos. Una ejecución posterior con la variante de micropulsos terminó de generar y se rechazó por formato. | Posible veto conservador. La reemisión y su salida son un expediente distinto. [Recepción y análisis](../fases/05_experimentos/Rendimiento/README.md#hist-dq-q2-psi-recovery). |
| CT2L E2 y H26 | Durante la carga CLIP hubo un caso con reclaim global 1.069 páginas y otro con 392 MiB global, 2,82 MiB local y PSI 0,18 % global, 0,36 % local. En H26, dos intervalos de reclaim (53 y 238 páginas) separados por una muestra limpia durante transferencia. | Episodios de distinto tamaño. En H26 existía margen y se verificó la liberación. La decisión sujeta a la guarda histórica se conserva. [CT2L E2](../fases/05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation) · [H26](EXPERIMENTS.md#2026-11-28--crosstext2loc-e0-de-h26-detenido-por-memoryguard). |
| CT2L independiente, 1 de diciembre | +1.036 y +4 µs en intervalos vecinos, sin presión local. En otro intento, cierre 0 y vector diagnóstico, pero +1.067 páginas globales y PSI dentro del intervalo de la retirada del cgroup con aviso pendiente. | Ambos conservan sus vetos. El segundo es una condición de confirmación de CT2L acreditada, aunque el motivo envolvente diga telemetría. [Calificación y contrastes](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-resultado-del-lanzamiento-trazado-en-gb10). |
| F5.3 CUDA, 30 de noviembre y E3 | +239 y +592 µs adyacentes en 1,044 s con local 0. Otros intentos generaron JSON con 26, 28, 33 y 115 muestras `OK` y sufrieron rechazos del contrato semántico o de expansión. | Mantener el veto por recurrencia inmediata y distinguir el rechazo del producto. [F5.3](../fases/05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure). |
| VLM BF16 en contenedor | Par en 0,54 % en carga a 13,56 s, cgroup máximo 901 MB y cierre acreditado. Los monitores OCR incluyen reclaim global de 68–157 MB, PSI local y errores de cierre. | Mantener el veto en los perfiles archivados. El grupo conjunto CUDA DQ56 sí dispone de control completo. Detalle de monitor (evidencia local). |

| Control GB10 con terminal nativo `SUCCEEDED` | Muestras | Pico cgroup muestreado | Evidencia adicional |
| --- | ---: | ---: | --- |
| Qwen E0 ATS `2b1c9ccb10` | 27 | 1,53 GiB | 126,44 MiB de pico asignado por el asignador CUDA. |
| CT2L FP32, TF32 permitido `522fed0bfc` | 13 | 0,93 GiB | 499,66 MiB asignados y 560 MiB reservados por CUDA. |
| DQ-Pilot Q1 secuencial `988899f567` | 63 | 1,85 GiB | Pasó generación y liberación. Delta de asignador por los pesos 0 en el informe ATS. |
| F5.3 caché estática `c04bd5767d` | 43 | 1,79 GiB | 451,96 MiB de pico asignado. Es un control del backend, no la calificación del selector. |
| VLM conjunto `e5a7712a87` | 31 | 2,02 GiB | 17,66 GiB de RSS de worker, picos CUDA asignado/reservado de 349,21/404 MiB. |

Los controles anteriores terminaron con postflight sin delta bloqueante,
PSI 0,00 % y salida 0. La dispersión de fases y métricas impide estimar
un único umbral a partir de sus picos. Las cuatro operaciones DQ de
comparación con paneles muestran que `MemAvailable` previo también
puede ser mayor en la ejecución vetada. El archivo JSON conserva
disponibilidad, PSI, `vmstat`, RSS/CUDA cuando el recibo los mide,
cgroup, fase conocida, duración observada, terminal y liberación. En
algunos casos hay solo una devolución del puerto o un campo ausente.
[Controles y cotejo de montajes](../fases/05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-continuidad-offline-de-qwen-dq-pilot-y-vlm) ·
[Comparación prefill DQ](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-21-transición-del-encoder-al-prefill-en-gb10).

## Implicaciones del GB10

La PGX es ARM64 y usa páginas de 4 KiB. La DRAM del GB10 se comparte
entre la CPU Arm y la GPU Blackwell. El tamaño de un mapeo `safetensors`
es espacio de direcciones. RSS incluye páginas compartidas y puede
contarlas varias veces entre procesos. PSS reparte páginas compartidas.
`memory.current` contabiliza los cargos del cgroup, incluidos tipos de
memoria de kernel, anónima y de archivo. El asignador CUDA contabiliza
tensores y bloques reservados. La reserva incluye la memoria que el
asignador ya considera asignada. Estas métricas y el cambio en
`MemAvailable` se solapan. Sumarlas como consumo total sería doble
contabilización. El código DQ56 leído no realiza esa suma. Su alcance
sí deja un punto ciego para páginas compartidas, mapeos GPU y cargos
efectuados fuera del worker. NVIDIA también documenta que
`cudaMemGetInfo` omite parte de la memoria reclamable, y que
`nvidia-smi` en el iGPU puede carecer de framebuffer reportable.
[Guía de NVIDIA sobre GB10](https://docs.nvidia.com/dgx/dgx-spark/known-issues.html) ·
[Asignador PyTorch](https://docs.pytorch.org/docs/stable/notes/cuda.html#memory-management) ·
[Contabilidad del kernel](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory).

El expediente de Qwen muestra verificación de pesos de 9,141 s, mapeo
de 0,355 s, crecimiento de memoria anónima y fallos menores. El
prefill puede materializar páginas de archivo, activaciones, caché KV y
workspaces. El postflight separa latencia de cierre de la latencia
de cómputo. Les faltan series del asignador, contadores de migración
UVM y trazas de los procesos ajenos. El archivo no establece
fragmentación, transferencias, solapamiento o liberación incompleta
como causas de E0. Posibles optimizaciones con equivalencia comprobable
son una verificación de checkpoint deduplicada dentro de la custodia,
acotar buffers de verificación, mapear pesos una vez por operación,
reutilizar encoder en el VLM conjunto y liberar referencias auditadas
antes de desmontar. Se medirían como comparaciones emparejadas en
operaciones necesarias. `empty_cache()` solo libera bloques
desocupados del asignador y puede añadir sincronización. Pasar una
carga a CPU sigue usando DRAM compartida. Conservar GB10 secuencial,
perfiles de precisión y modelos, con F5.3 determinista, OSM y
agrupamiento en CPU. [Verificación previa y mapeo Qwen](VALIDACION_FUNCIONAL_ORDINARIA.md) ·
[Optimización de NVIDIA](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/1.0.0/optimization.html).

## Contraste de los dos vetos y el sucesor ordinario

| Medida | Qwen E0 anterior | F5.3 condicionado v2 | Qwen E0 sucesor |
| --- | ---: | ---: | ---: |
| Tokens de entrada | 456 | 215 | 456 |
| Verificación del checkpoint | 9,141 s | 9,155 s | 9,020 s |
| CUDA lista a mapeo completo | 0,364 s | 0,286 s | 0,298 s |
| Mapeo completo a inicio de prefill | 0,023 s | 1,830 s | 0,022 s |
| Resultado del prefill | Veto a 0,634 s | Veto a 0,964 s | Primer token a 4,243 s según el recibo de generación |
| PSI `avg10` host / grupo en el veto | 0,36 / 0,36 % | 0,18 / 0,00 % | 0,00 % en las muestras del host y del grupo vivo |
| Delta PSI `some/full` host en el intervalo decisivo | 58.510 / 58.010 µs | 27.086 / 27.051 µs | 0 / 0 en toda la serie |
| Delta PSI `some/full` cgroup en el intervalo decisivo | 41.014 / 41.014 µs | 7.210 / 7.210 µs | 0 / 0 en toda la serie del grupo vivo |
| Reclaim directo host en el intervalo decisivo, escaneo / recuperación | 15.502 / 15.502 páginas | 136 / 136 páginas | 0 / 0 en toda la serie |
| Reclaim directo local | 0 | 0 | 0 |
| `MemAvailable` al veto o mínimo muestreado en el éxito | 87,63 GiB | 88,27 GiB | 87,64 GiB |
| Último RSS de fase antes del veto o máximo de fase en el éxito | 1.025.868 KiB | 1.148.812 KiB | 16.641.724 KiB |
| Pico de asignación CUDA | Indeterminado | Indeterminado | 118,80 MiB |
| Swap I/O y OOM del intervalo decisivo o de la serie en el éxito | 0 | 0 | 0 |
| Liberación | SIGTERM, postflight inicial aún con PSI, reconciliación verificada | SIGTERM, postflight inicial aún con PSI, reconciliación verificada | Salida 0 y liberación verificada en postflight |

Las tres operaciones completaron la verificación y el mapeo de los 399
tensores. El delta de asignador atribuido al mapeo de pesos fue cero.
En la ejecución completa el RSS subió desde 1.025.808 KiB en `prefill_start`
a 16.598.336 KiB en `first_token`. Cayó a 1.837.692 KiB en
`references_released`. El pico muestreado de `memory.current` fue 1,42 GiB.
Las lecturas de RSS, cargos de cgroup y asignador CUDA tienen alcances y
cadencias distintos. El salto medido durante la operación completa
confirma materialización de memoria en esa transición y deja indeterminada
la atribución del reclaim global de los dos vetos. El pulso local de Qwen
previo podía observarse ya en la marca de prefill. Los dos vetos coinciden
con la transición hacia el primer token y muestran distinta intensidad.
La disponibilidad alta, la swap ocupada estable y los controles completos
con RAM mínima comparable acotan la explicación. Quedan sin medir las
migraciones UVM, los picos CUDA de los vetos y la carga atribuible a otros
procesos del host.
[Qwen anterior](VALIDACION_FUNCIONAL_ORDINARIA.md#qwen-textual-e0-del-2-de-diciembre-de-2026) ·
Traza F5.3 (evidencia local) ·
Traza sucesor (evidencia local).

Los controles históricos completos aportan dos contrastes. Qwen textual
ATS con 472 tokens llegó al primer token en 5,087 s y a EOS tras 10,156 s,
con pico CUDA asignado de 126,44 MiB. F5.3 con caché estática y 1.371 tokens
llegó al primer token en 4,946 s y a EOS tras 25,074 s, con pico de
451,96 MiB. Ambos registraron liberación. Las diferencias de entrada,
decodificación y presión observada limitan la comparación a cada fase.
Control Qwen (evidencia local) ·
Control F5.3 (evidencia local).

### Estrategia ante vetos recurrentes

| Alternativa | Prueba y criterio de avance |
| --- | --- |
| Ventanas de menor presión | Priorizar GB10. Tomar una ventana pasiva de 60 s con tope de 63 s antes de reservar. Aplazar si PSI, reclaim, swap, memoria, StageLease o exclusividad impiden admitirla. Aplicar después el preflight sellado. El sucesor Qwen acredita una observación favorable y una ejecución completa. |
| Espera pasiva acotada | Evaluar offline ventanas candidatas sucesivas con plazo total explícito, sin lock ni carga de modelo. Registrar el motivo y el estado de reserva al aplazar. Un veto después del claim consume el intento. |
| Ciclo de vida y memoria auxiliar | Mantener un worker y una carga por operación. Medir RSS/PSS, cgroup y CUDA antes y después de soltar buffers de verificación, referencias de pesos, auxiliares del tokenizer o del procesador y cachés. Acreditar salida, desmontaje y postflight repetibles. |
| Prefill | Perfilar lectura y residencia de páginas, UVM si hay sonda compatible y el pico por fase. Evaluar buffers de verificación acotados, materialización gradual y configuraciones de caché equivalentes en un alcance futuro. Comparar IDs, máscara y posiciones, EOS, salida completa y fidelidad con los mismos pesos y BF16 SDPA. |
| Configuración equivalente | Validar primero diferencias observables de latencia, memoria y resultado offline. Cualquier cambio de perfil, checkpoint o precisión necesita justificación y su propio alcance. |
| CPU/GPU mixta | Reservar para etapas imprescindibles con evidencia de ventaja y permiso explícito. Medir presión y reclaim del host durante transferencia y cómputo, porque ambas rutas comparten DRAM. |

Ante un nuevo `STOPPED_MEMORY`, conservar terminal y monitor, reconciliar
solo la invocación registrada y revisar la traza antes de preparar otro
alcance. DQ56 v4, sus umbrales, el watchdog y la exclusividad siguen
vigentes. Las alternativas de ejecución quedan en estudio offline.

### Ventanas pasivas y coste en campaña

El sucesor Qwen registró 31 muestras durante 60,097 s, preflights
conformes, 22 decisiones DQ56 `OK` y cero incrementos observados de PSI,
reclaim directo o swap I/O. Produjo 33 tokens y terminó en `SUCCEEDED`,
con cgroup retirado, CUDA sin procesos y StageLease libre. El sucesor F5.3
pasó una ventana de 60,091 s y completó su operación con 22 decisiones
`OK` en operativo y en sombra. Su abstención corresponde a la evaluación
semántica. Las dos ejecuciones aportan ventanas favorables observadas.
La relación causal entre la ventana y el éxito computacional queda abierta.
[Qwen](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado) ·
[F5.3](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).

Una ventana de 60 s añade alrededor de un minuto por observación, aparte
del preflight propio. Una por fila en 400 filas añade 6 h 40 min. Once por
fila añadirían 73 h 20 min bajo ese supuesto. Los brazos y perfiles
reales pueden requerir cantidades distintas y algunas etapas tienen ya
observación previa. Para una propuesta factorial, medir el número efectivo
de ventanas, vetos evitados y tiempo de espera. Comparar una ventana al
principio de una sesión y ventanas dirigidas a transiciones con presión
reciente. Cada etapa conserva su preflight sellado y límites. Cualquier
aplazamiento anterior al claim requiere prueba de reserva ausente. El
plazo total de observación y el presupuesto de reanudación deben figurar
en el alcance de campaña. DQ56 v4 y su replay en sombra siguen vigentes.

## Alternativas, candidata y pruebas

| Alternativa | Decisión |
| --- | --- |
| Suprimir MemoryGuard o subir globalmente sus umbrales | Descartado. Hay actividad de swap, reclaim severo y señales locales simultáneas. Ninguna serie calibra dónde empieza la degradación perjudicial para terceros. |
| Política actual | Mantener en servicio. Sus estados y pruebas de liberación son reproducibles y compatibles con la autorización sellada. Paga vetos por picos aislados y el aviso vitalicio descrito. |
| Medir separado host/cgroup y combinar señales | Medir y publicar en el mismo reloj por fase. Mantener el veto significativo del host aunque el cgroup esté silencioso y conservar la guarda local. Etiquetar todos los disparadores de la muestra antes de plantear un cambio de precedencia. |
| Muestras consecutivas, ventana e histéresis | Candidata acotada para micropulsos globales separados por recuperación acreditada. Promedios heredados y señales críticas conservan una sola muestra como condición suficiente. |
| Perfiles por modelo o límites adaptativos | Mantener los límites de cgroup y watchdog por perfil. La calibración dinámica requeriría observaciones no censuradas de margen, latencias y degradación del host por fase. GB10 UMA dificulta sumar señales independientes como presupuestos. |
| Espera antes de autorizar y recuperación de sesión | Preferida para reducir fallos recuperables sin suavizar la protección durante un trabajo. Usar permisos, ventanas y checkpoints vigentes como frontera. |

La [candidata v1](../fases/04_integracion_ia/Infraestructura/memory_guard_candidate.py) reutiliza
la clase exacta v4. El [archivo de política](../config/memory_guard_candidate_v1.json)
fija `enabled: false`, la huella de referencia y recuperación de 10 s
configurable hacia arriba. Opera sobre muestras archivadas y conserva
el contrato `OK/WARNING/STOP` con un estado diagnóstico adicional.
La variante CPU ya acreditada conserva su presupuesto original. La
guarda CT2L, arm, preflight, watchdog, StageLease, rechazo de CUDA
ajena/Ollama, identidad y liberación son independientes de la capa candidata.

| Estado | Transición |
| --- | --- |
| **NORMAL** | Baseline válido o muestra limpia. Confirma la recuperación de un aviso en la siguiente muestra, dentro de 3 s. |
| **ADVERTENCIA** | Mismo criterio v4 del primer pulso separado. Solo si fue un micropulso de PSI global, ≤100 µs y ≤0,20 % del intervalo, puede rearmarse tras confirmación limpia y al menos 10 s adicionalmente observados limpios, con huecos ≤3 s. Exige grupo vivo y ausencia de CUDA/Ollama ajenos observados. El nuevo pulso tiene los mismos límites y requiere nueva confirmación. |
| **PRESIÓN SOSTENIDA** | Otro pulso antes de quedar recuperado, o repetición de reclaim o señales mixtas que v4 veta, detiene en la misma muestra. El estado operativo indica recurrencia, y la clasificación de duración en el informe requiere métricas suficientes. |
| **CRÍTICO** | Veto inmediato de v4 por disponibilidad, PSI alto global/local, PSI y reclaim corroborados, swap/OOM, eventos del grupo, pérdida de evidencia esencial y vencimiento de confirmación. Los vetos externos del puerto siguen efectuándose por su vía propia. |

Los 100 µs y la ventana de diez segundos reutilizan referencias
existentes, incluida la guarda CPU que se ejercitó después del caso
histórico. La tasa de 0,20 % y el máximo de 3 s se toman de v4. El
rearme es deliberadamente más exigente en reposo verificable que
aceptar intervalos con varios pulsos presupuestados. El dato de diseño
fueron los dos pulsos de 1 µs de Q2. Las pruebas sintéticas usaron
otros tamaños e intervalos, bordes y pérdidas de evidencia. Las
trazas GB10 restantes son contraste retrospectivo, con la limitación
de que el archivo ya era conocido. La validación prospectiva sigue
pendiente.

| Replay DQ56, 87 trazas y 6.315 muestras | Referencia | Candidata |
| --- | ---: | ---: |
| STOP de MemoryGuard | 25 | 24 |
| Avisos | 9 | 10 |
| STOP de las 86 trazas retrospectivas | 24 | 24 |
| Tiempo de respuesta en los STOP comunes | Primera muestra decisiva conservada | Mismo índice de muestra, delta 0 |
| Cambio observado | Q2 CPU de diseño, STOP en la muestra 191 a los 200,882 s de monitor | Aviso en esa muestra. La traza termina allí, sin confirmación posterior observable. |

El replay reproduce los 25 STOP con motivo y nueve avisos de la
referencia. Incluye dos fixtures de carga real para comprobar los
contratos del puerto y el monitor. Por grupo, los vetos reproducidos se reparten entre 15 de DQ,
dos CT2L, tres de Qwen textual/carga, dos F5.3 y tres G1 de carga
sin componente en el plan. Ninguna traza VLM DQ56 cambió. Los
contenedores VLM siguen sujetos a su guarda histórica y el replay
complementario conserva sus límites. Se preservaron todos los vetos de
swap, PSI local, combinación PSI/reclaim y telemetría registrada en el
conjunto comparable. No hay observación del futuro contrafactual del
worker ni del host tras el veto. Las 86 pruebas dirigidas, incluidos 29
casos sintéticos/validaciones de la candidata, cubrieron presión
aislada y repetida, host y grupo, OOM, swap, reclaim, poca RAM,
huecos, telemetría, identidad, cierre, actividad ajena, recuperación,
StageLease a través de los contratos y los puertos del factorial.
[Pruebas](../fases/04_integracion_ia/Infraestructura/tests/test_memory_guard_candidate.py) · Resultados (evidencia local).

Para reproducir desde la raíz del checkout, usar el intérprete local
y el árbol nativo archivado. El runner solo lee trazas y recibos,
fija la referencia por SHA-256 y requiere un destino nuevo.

```bash
native="$PWD/.runtime/mvp-general-development/native-ct2l-text-dq-q3-exact-repeat-20261201"
audit_dir=$(mktemp -d /tmp/tfg-memoryguard.XXXXXX)
archive=/tmp/opencode
PYTHONPATH="$native:$native/src" "$archive/venvs/dq-pilot-arm64-v1/bin/python" -B \
  -m fases.04_integracion_ia.Infraestructura.scripts.replay_memory_guard --archive .runtime \
  --archive "$archive/dq-gb10-integrated-6Dc7Go9W" \
  --archive "$archive/dq-pilot20-real-phase-b-run-v4" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v1" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v2" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v3" \
  --archive "$archive/dq-pilot19-resident-phase-b-cpu-v4" \
  --output "$audit_dir/replay.json"
```

El resultado archivado tiene SHA-256
`b31747f03cf988c5b2964c98d1a294f7599616eb8168bdad70c911b40f186c7a`.
[Implementación del replay](../fases/04_integracion_ia/Infraestructura/scripts/replay_memory_guard.py).

## Recuperación nocturna para 400 filas

La propuesta reutiliza `ExecutionWindow`, el ID de sesión derivado de
campaña y fila, `checkpoint_writer_lock`, resultados atómicos y los
estados `PENDING/RESERVED/terminal` del supervisor. Hoy el cliente
escribe intención antes de enviar y recupera una reserva sin reenviar.
Un fallo en el segundo preflight de `submit` puede quedar entre
intención y reserva. El cliente actual trata la ambigüedad como
detención. Para recuperar ese caso automáticamente se necesita del
supervisor un recibo tipado, persistido bajo su mismo lock, que pruebe
`DEFERRED_PRECLAIM` y ausencia de reserva, claim y lanzamiento. Un
`PENDING` aislado tras un error de transporte carece de esa prueba.

| Estado | Acción de la futura política |
| --- | --- |
| Aplazado preclaim | Elegible solo para presión transitoria, CUDA/Ollama incompatible, StageLease ocupado por trabajo legítimo o ventana aún no apta. Conservar ID, presupuesto e insumos. Establecer primero una ventana pasiva de 60 s con los predicados de admisión vigentes, como en la caracterización H26. Repetir el preflight inmediatamente antes de reservar. |
| Reservado o iniciado | Persistir intento y operación, adjuntar la invocación exacta y reconciliarla en reinicio. Si falta prueba de liberación, bloquear nuevas reservas GPU. Cancelar por plazo únicamente el worker propio. |
| Terminal | Escribir una fila idempotente por clave de campaña y variante. Mantener `STOPPED_MEMORY`, timeout, OOM, fallo técnico, salida inadmisible o éxito. Los terminales cuentan en el denominador predeclarado y los fallos de integridad, permisos, derivación o telemetría esencial requieren revisión. |
| Nuevo intento expresamente autorizado | El protocolo sucesor puede autorizar una sola operación adicional por causa predeclarada y con ID, presupuesto y hash propios, padre terminal y cierre verificado. La autorización actual habilita cero reintentos de terminales. |

Como parámetros de planificación, proponer hasta 15 min de espera por
operación y hasta 10 evaluaciones pasivas separadas por esperas
crecientes de 30, 60 y como máximo 120 s. Acotar además por la
caducidad del permiso y la ventana nocturna. Son presupuestos de
cola a sellar, sujetos a la duración disponible, y no nuevos umbrales
de presión. Al agotarlos, persistir `DEFERRED_WINDOW_EXHAUSTED` para
la ventana autorizada siguiente. Admitir una etapa solo con margen
para el timeout real de su perfil, cierre y reconciliación. El
lanzador actual valida el margen del observador, y la versión de
campaña debe calcular además el máximo para los workers que pueda
despachar. Conservar un único StageLease GPU y procesar filas
independientes según el orden experimental sellado. Antes de reanudar,
cotejar checksums de campaña, fila, sesión, etapado y último recibo.
Una interrupción durante publicación vuelve a leer el terminal y
deduplica por clave, incluida la fase de respuesta del observador.
Medir aplazamientos, tiempos de espera y éxitos por factor. Las
estimaciones provisionales de 64,29 h y 24,90 h no garantizan completar
400 filas en una noche. [Adaptador factorial](../backend/atlas_api/factorial_adapter.py) ·
[Puertos PGX](../backend/atlas_api/dialogue_pgx.py) ·
[Lanzador factorial](../scripts/run_factorial_runtime.py).

## Atlas y validación real mínima

Mantener la implementación de la decisión en un solo adaptador DQ56
y una única descripción de política por alcance. En una validación
futura, evaluar primero en sombra a partir del mismo stream, con
versiones y huellas del preflight, supervisor, configuración y
pipeline en el manifiesto protegido. El cliente web y el factorial
consumen el terminal común con evidencia de liberación. Para un
eventual cambio efectivo, vincular la política al compilador y
registro protegido por perfil. Evitar cualquier selector de política
en una petición de usuario. La custodia y la autorización del
sucesor exigen readback de identidad, supervisor, montajes, registro,
restricciones Docker y canales. Observer, Supervisor, intermediario,
operaciones derivadas y Observador Codex continúan en su línea de
preparación. La autenticación personal y el egreso restringido
siguen pendientes. Centro conserva 18 operaciones y 11 lanzamientos
GB10 y su permiso histórico de E0 sin consumir.
[Activación Atlas](PGX_ACTIVACION_OPERATIVA.md) ·
[Alcances ordinarios](VALIDACION_FUNCIONAL_ORDINARIA.md).

1. Calificar el selector F5.3 con su testimonio sintético, permiso singular
   correspondiente y evidencia de menú, concordancia y liberación. El
   alcance ya preparado conserva su política vigente.
2. Emitir el sucesor de Qwen E0 ordinario para su validación textual,
   pues su autorización singular anterior quedó consumida. Acreditar
   generación, admisión y tiempos desde verificación hasta publicación.
3. Ejecutar la nueva trayectoria ordinaria DialogueVPR dentro de sus
   permisos de desarrollo, sin repetir la calificación CT2L. Reusar su
   recuperación necesaria como control.
4. Si el primer handoff nuevo es elegible, sellar el alcance VLM y
   contrastar gate, claims, latencia y liberación del worker conjunto.

En esas operaciones, recopilar los tiempos monotónicos de las sondas
host y grupo, `avg10/60/300`, `total`, eventos cgroup, swap, faults,
RSS/PSS y asignador CUDA por fase, cgroup y postflight. Comparar ambos
motores sobre el mismo recibo sin modificar los resultados. El criterio
de admisión de una política sucesora necesita preservación de vetos
críticos a igual muestra observada, prueba de liberación y presupuesto
compartido, avisos con recuperación comprobada, paridad de salida y
evidencia de que el cambio abre casos recuperables en GB10. Si cambia
la política vinculada, emitir alcance sucesor con hash y autorización
expresa antes de que tenga efecto. La validación offline ha consumido
cero inferencias, descargas y autorizaciones de F5.3 o Centro.
