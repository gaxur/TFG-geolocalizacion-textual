# Evaluación factorial

## 1. Objetivo

Medir qué aportan diálogo, geometría y verificación visual con los mismos casos de partida.

## 2. Funcionalidad

Preparar la matriz, cerrar cada fila, conciliar interrupciones y comparar efectos principales e interacciones.

## 3. Modelo, versión y procedencia

Diseño 2³ del TFG. El perfil anterior de simulación `0cc5fdcf…` queda como control histórico. El sucesor con revisión corregida tiene SHA-256 `529959786c57a7de3436f337028fcb08bcb8422641e34a349942023fce8e22c7`. El último ensayo de oclusión y referente usa `1ad53cbd5e62f7022d9cd4ba44b3dd5ca5da0759879b5414091c2f8200d8738a`. Las tres simulaciones rechazan el despacho protegido.

## 4. Características técnicas

Ocho variantes por descripción con Qwen y CT2L comunes. La clave D–O–V identifica cada combinación incluso en presupuestos con otra numeración.

## 5. Arquitectura

Marco de muestreo → matriz → ejecutor → terminales → evaluación separada. El GT permanece en custodia durante la ejecución.

## 6. Fundamentos

El bloqueo por descripción permite siete contrastes pareados por caso. Las ocho filas de una descripción comparten condiciones iniciales.

## 7. Algoritmos y fórmulas

Para signos de factor ±1, el efecto por caso es `Σ(signo × resultado)/4`. En una interacción se multiplican los signos. Una fila elegible sin ranking cuenta como desacierto.

## 8. Implementación del TFG

La matriz fija la identidad de fila. El adaptador compara el perfil y el estado. Un terminal confirmado cierra una sola fila. [factorial_execution.py](../../../src/tfg_phase0/factorial_execution.py) · [factorial_adapter.py](../../../backend/atlas_api/factorial_adapter.py) · [run_factorial_runtime.py](../../../scripts/run_factorial_runtime.py).

## 9. Entradas y salidas

Con las filas cerradas se calculan Recall@1/5/10 y GeoRecall a 25/50/100/500 m conforme al protocolo de elegibilidad y bordes.

## 10. Integración

La interfaz y el ejecutor deben coincidir en factores y orden. El observador aislado solo interviene en las ramas con diálogo.

## 11. Configuración

La copia de simulación fija 96 archivos y tres ajustes. El número de diferencias depende de la revisión. Para la vía real, cotejar el manifiesto completo con el lanzamiento registrado, incluidos el observador, su prompt, el montaje y las versiones de código desplegadas.

| 8080 | Clave factorial | Base de refinamiento |
|---|---|---|
| V01 | D0-O0-V0 | CT2L E0 |
| V02 | D0-O1-V0 | OSM desde E0 |
| V03 | D0-O0-V1 | Evidencias visuales deterministas y VLM desde E0 |
| V04 | D0-O1-V1 | OSM y VLM desde E0 |
| V05 | D1-O0-V0 | CT2L del cierre del diálogo |
| V06 | D1-O1-V0 | OSM desde el cierre del diálogo |
| V07 | D1-O0-V1 | Evidencias visuales deterministas y VLM desde el cierre del diálogo |
| V08 | D1-O1-V1 | OSM y VLM desde el cierre del diálogo |

## 12. Dependencias

Marco y matriz, custodia, identidad de prefijo, permisos de operación, persistencia y validador B-11.

## 13. Dispositivo y justificación

CPU para el ensayo aislado. Cada modelo conserva su dispositivo propio cuando exista una operación física autorizada.

## 14. Optimizaciones

Compartir únicamente prefijos con equivalencia comprobada de caso, activos, texto, política y resultado. Conservar el vínculo al origen.

Para reabrir un prefijo se recalculan los identificadores del control o diálogo base y, en su caso, del origen OSM para esa ubicación. Comprobar el literal, la configuración, los terminales y la procedencia de la respuesta en cada [reanudación](../../../docs/EXPERIMENTS.md#cierre-del-emisor-y-recuperación-del-bloque). Una pausa conserva el expediente y sale con código 3. Un cierre completo permite recuperar el informe sin volver a iniciar el observador.

La [comparación de las ocho variantes](tests/factorial_exterior_simulation.py) contrasta dos recorridos con la misma entrada simulada. [El generador de la copia](../../../scripts/prepare_factorial_development_candidate.py) incorpora esta prueba, el [ensayo de recuperación](tests/factorial_long_recovery.py) y el [cotejo de custodia sintético](tests/factorial_custody_integration.py). En esa copia, ejecutar `python -m pytest tests/test_perfil_integrado.py tests/factorial_custody_integration.py`. Los [recuentos](../../../docs/EXPERIMENTS.md#contraste-factorial-con-y-sin-reutilización) separan intentos, respuestas y proyecciones. V01 y V05 todavía calculan E0 por separado.

## 15. Problemas encontrados

Un terminal de respaldo o una proyección sin recibo aceptado impide cerrar una ruta protegida. Cambiar de perfil invalida la continuidad supuesta.

## 16. Soluciones

Separar equivalencia lógica y admisión de custodia. Comprobar la liberación real antes de reutilizar un efecto.

## 17. Experimentos

Ejecutar las ocho ramas sintéticas, reabrir cierres y recuperar interrupciones antes y después de escribir la revisión.

## 18. Resultados positivos y negativos

Ocho cierres recuperables, tres reaperturas pendientes y tres tras escritura. Se conservan 104 negativos B-11. Cero recorridos protegidos en el ensayo.

El [contraste de interrupción](../../../docs/EXPERIMENTS.md#apertura-y-traspaso-de-las-ocho-variantes) del 16 de diciembre reabrió los ocho traspasos dos veces con salidas de modelo simuladas. El control de desarrollo distingue una entrega final de una reserva pendiente de refinamiento. Ninguna variante queda acreditada físicamente por este ensayo.

## 19. Limitaciones

Los [escenarios reproducibles](estimate_development_budget.py) se basan en dos casos previos y 72 recibos físicos de desarrollo. Comparan el cálculo separado con dos prefijos idénticos solo si las comprobaciones y permisos admiten reutilizarlos. En cada grupo se conserva el coste de OSM y VLM. Las llamadas internas de un lote, los trabajos de F5.3 y el coste real del observador requieren telemetría diferenciada. [Hipótesis y límites](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-provisional-de-los-50-bloques).


La campaña de 50 descripciones y 400 filas sigue sin iniciar. Faltan, entre otras condiciones, seis calibraciones y el bloque protegido. La primera reserva V04 caducó y su sucesora se consumió con fallo de CUDA. Ambas quedan cerradas.

## 20. Ejecución y reproducción

El [procedimiento](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada) distingue el archivo original de custodia, la entrega de texto al observador y el directorio persistente del ejecutor. Dentro de la ventana, la reconexión conserva el número de altas nuevas, pregunta y recibos. `--supervise` exige delegación de reinicios del controlador. La [regresión de desarrollo](../../../docs/EXPERIMENTS.md#automatización-protegida-del-15-de-diciembre) cubre el corte del hijo y el veto por falta de memoria. El servicio de despliegue y el reinicio del host quedan pendientes. No se ha medido aún un bloque protegido para proyectar las 400 filas.

### Preparación de la campaña exterior

El esqueleto verificado (evidencia local) procede de [prepare_factorial_matrix.py](prepare_factorial_matrix.py). Contiene solo identificadores sintéticos. Los 50 bloques tienen los ocho cruces distintos, Qwen y CT2L fijos, y 200 filas activas por factor. Resolver las etiquetas V01–V08 por la tabla del [ejecutor](../../../scripts/run_factorial_runtime.py), nunca por la posición del CSV. V02 activa OSM y V03 activa VLM. Las seis celdas región × longitud contienen 8/9/8 por región. La semilla 20261129 se reserva para el procedimiento posterior. Asignar dificultad, custodiar GT y exclusiones y sellar el mismo literal para cada bloque después de la congelación y la integración verificadas. No convertir la matriz sintética en un manifiesto de ejecución.

El [contrato v3 de desarrollo](../../../docs/PGX_ACTIVACION_OPERATIVA.md#emisión-condicional-con-revisión-independiente) cubre la secuencia de diálogo nativo. [Siete variantes protegidas tienen cierre](../../../docs/EXPERIMENTS.md#liberaciones-del-conjunto-de-siete-variantes). Faltan V07, la serie autónoma completa y la calificación en PGX de la [entrega independiente de campaña](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#alcance-del-revisor-y-de-la-campaña). Hasta medir el primer bloque protegido, mantener por separado los escenarios de [tiempo](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-provisional-de-los-50-bloques) y la [estimación parcial de almacenamiento](../../../docs/EXPERIMENTS.md#estimación-de-recursos-tras-la-serie-v14).

Conservar el [marco y las reservas](../PHASE5_GEOGRAPHIC_EVALUATION.md#admisión-de-referencias-y-textos-sintéticos) con la semilla 20261129. El [plan de comprobación](prepare_factorial_matrix.py) genera solo etiquetas sintéticas. El expediente definitivo se prepara en custodia después de la congelación y la integración verificadas.

| Región | 25–45 palabras | 55–85 palabras | 100–140 palabras | Descripciones | Filas |
|---|---:|---:|---:|---:|---:|
| Centro | 8 | 9 | 8 | 25 | 200 |
| Retiro | 8 | 9 | 8 | 25 | 200 |
| Total | 16 | 18 | 16 | 50 | 400 |

#### Recogida personal antes de la congelación

Las filas de la [guía del titular](RECOGIDA_TITULAR.md) fijan región y banda. El titular elige las 50 ubicaciones y fotografías antes de ver predicciones. En la carpeta privada `candidatas-50` aporta foto, texto, cámara, procedencia y apoyos por tandas. Se puede cribar una posición escrita en I incluso sin foto. La elección manual se declara como muestreo por cuotas, con los sesgos posibles de autor, acceso y disponibilidad. Custodia conserva el registro de descartes y la composición por origen.

El [lector](recogida_titular.py) usa Python 3.12, Pillow y openpyxl. La creación manual genera solo el libro y las carpetas vacías. La recepción consulta las huellas descartadas del directorio privado hermano `candidatas-50-respaldo/descartes.sha256` y los descartes locales posteriores. Los insumos de planificación privados son el marco, el cotejo de acceso y la vinculación provisional. Se comprueban por huella junto con la cartografía y las dos retículas. El directorio de planificación se puede configurar con `TFG_MARCO_PRIVADO`. El lector omite el original si falta H, el permiso está pendiente, falta la fuente de una foto ajena o hay indicios de Street View. La posición escrita puede comprobarse por separado.

Para reproducir las [pruebas locales de recogida](tests/test_recogida_titular.py), usar `python3 -B -m pytest -p no:cacheprovider fases/05_experimentos/Evaluacion_factorial/tests/test_recogida_titular.py` con las dependencias del lector. En custodia se puede ejecutar la revisión completa con los ficheros autorizados.

```bash
python3 -IB fases/05_experimentos/Evaluacion_factorial/recogida_titular.py revisar "$CARPETA_PRIVADA" \
  --python-clip "$PYTHON_CT2L" --galeria "$INDICE" --objetos "$BLOBS" --sello-galeria "$SHA_INDICE" \
  --exclusiones-previas "$PREVIAS" --sello-previas "$SELLO_PREVIAS" --referencias "$PROYECCION_RESERVADA"
```

Para una revisión parcial omitir los grupos no disponibles y conservar los pendientes. `PREVIAS` incluye solo las exclusiones autorizadas de las demás particiones. La revisión no abre repositorios reservados por descubrimiento. El informe local señala códigos, carencias, conflictos y alcance. No crea expedientes, asigna GT ni determina permisos. La lectura EXIF y la cota anotada son indicios. Sin cota utilizable se criba provisionalmente con 25 m y se mantiene la incidencia.

La [criba visual](independencia_visual.py) contrasta el índice por SHA-256 de archivo y verifica cada objeto independientemente. Usa ID, secuencia, bytes, píxeles orientados y huellas de luminancia de imagen y recortes, con distancia de Hamming ≤6. Una cámara candidata a ≤25 m más la incertidumbre de la referencia activa revisión de encuadre, incluso sin rumbo. Es una alerta de proximidad. Para descartar perspectivas casi idénticas comparar también campo visual, primer plano, alineaciones, paralaje, secuencias y posibles reencuadres. La posición publicada de un candidato puede contener error. Ante duda mantener pendiente. No seleccionar, excluir ni reordenar ubicaciones de la galería a partir del GT.

**Preparación por tandas.** Conservar en custodia la entrega local y, si difiere, el original del mismo identificador en sus apoyos. El control de cada caso vincula por SHA-256 el literal, las versiones de la foto, la procedencia y el banco de enunciados. Las notas del titular y las incidencias no pertenecen al banco. La consulta parcial solo contiene `location_id`, `region`, `description_length` y `description`. El ID opaco es provisional. No pasar el libro ni el control de custodia al ejecutor. El [registro de Centro](../../../docs/EXPERIMENTS.md#preparación-privada-de-centro-y-plazas-vacías-del-retiro) distingue comprobaciones textuales y admisión de las referencias.

El [observador](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md) solo puede seleccionar hechos acreditados derivados de la vista. Los rótulos físicos legibles se conservan. Se excluyen superposiciones y metadatos como pistas. DQ-Pilot formula las preguntas durante el diálogo. El recorrido completo es E0 → Q1 → A1 → E1 → Q2 → A2 → E2 → Q3 → A3 → E3. Tras cada respuesta válida se actualiza el relato acumulado y se repiten Qwen textual y CT2L. Se mantienen las reglas de abstención y cierre del protocolo. Resultados, verificaciones OSM, fotos candidatas del VLM y evaluación geográfica permanecen separados.

#### Hoja de custodia de las 50 plazas

[Preparar expedientes](preparar_expedientes.py) trabaja en custodia. La plantilla nueva se crea vacía. La recepción parcial puede vincular elecciones personales mediante ID opaco sin rellenar actas ni emitir permisos. El marco conservado tiene huella canónica `b2c9487e4ae840d33b4dd7130a44ee461606560f6026af52f052910cd0a3b838`, semilla 20261129, 166 propuestas espaciadas en Centro y 93 en Retiro. Son posiciones de planificación. La plantilla contiene plazas y bandas, sin coordenadas, textos, identificadores oficiales ni asignaciones de cámara.

```bash
control="fases/05_experimentos/Evaluacion_factorial/preparar_expedientes.py"
python3 -IB "$control" --marco "$MARCO" --plantilla "$PLANTILLA_NUEVA"
```

**Después de la congelación y la integración verificadas**, mantener el orden y documentar en cada plaza el ID opaco, dificultad previa, ordinal del marco regional desde uno o la palabra `personal` para otra ubicación, referencias de procedencia, exterior y cámara, independencia y revisión del titular. Custodia anota en `motivo_sustitucion` la elección personal previa o la causa de la reserva. Conservar las actas, los descartes y la correspondencia con los originales. El [archivo de observación](../../../src/tfg_phase0/factorial_observer.py) aporta el texto, posición, incertidumbre, fecha, fuente, orientación, evidencias originales y soporte de enunciados. Emplear la cuenta privada de originales y su directorio protegido, separado de las cuentas de inferencia. El lector del archivo inicializa su directorio local de caché. Usar la [proyección geométrica reservada](../Calibraciones/README.md#recepción-de-dos-registros-conjuntos) de las demás particiones y la política global autenticada.

```bash
"$PYTHON_CT2L" -IB "$control" --marco "$MARCO" --hoja "$HOJA_PRIVADA" \
  --originales "$ORIGINALES" --referencias "$PROYECCION_RESERVADA" \
  --exclusiones "$EXCLUSIONES" --sello-exclusiones "$SELLO_EXCLUSIONES" \
  --galeria "$INDICE_CAMPANA" --objetos "$BLOBS" --sello-galeria "$SHA_INDICE"
```

El resumen conserva 1.225 comparaciones internas y 50 por referencia externa. La separación exige 100 m descontando ambos radios. Se comprueban cobertura regional, SHA y huellas perceptuales de fotos frente a la exclusión, literal, palabras y CLIP. Un fallo geométrico impide producir la proyección. Investigar además alertas perceptuales, imágenes sin huella, bordes, permisos, recortes y series en custodia. Una coincidencia perceptual requiere revisión. La ausencia de alertas no demuestra independencia. La integridad de las particiones, los dictámenes y el orden de sustitución los verifica custodia.

Para exportar es imprescindible el índice cerrado de campaña, ligado a la misma política de exclusión. En `evidence[].source` de Mapillary registrar la URL con `pKey` y `secuencia=…`. Ambos deben figurar en las exclusiones. Se bloquean identidad o serie compartida, duplicado, semejanza perceptual no resuelta, falta de huella o incompatibilidad geométrica. No sustituir por conveniencia una cámara fuera de retícula. Resolver la regla de los huecos antes del sello.

Las alertas de proximidad o borde generan en custodia un vínculo con el expediente, el índice y las incidencias. Solo tras una revisión favorable documentada, terminar la referencia de `acta_independencia` con `#` y el valor de `vinculo`. El valor técnico cambia con los insumos. No firma ni sustituye el acta. Si se confirma la misma perspectiva o persiste la duda, la referencia sigue fuera de la entrega.

Tras resolver esos controles y admitir las 50 plazas, añadir `--cohorte "$COHORT"` con un fichero nuevo. Exporta únicamente ID, región, banda y literal. Conservar el original y su índice. Seguir el [cotejo de manifiestos](#comprobación-de-las-descripciones-y-la-matriz-independiente) y la [proyección textual del observador](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada). La hoja privada y los originales quedan fuera de ambos destinos. La herramienta carece de órdenes de ejecución, evaluación o firma.

#### Comprobación de las descripciones y la matriz independiente

Después de congelar e integrar, ejecutar el [mismo preparador](prepare_factorial_matrix.py) con el intérprete aislado de CT2L. Recibe solo la proyección de inferencia, un JSON de 50 filas con `location_id`, `region`, `description_length` y `description`. Usa `centro` y `retiro`, con ocho `short`, nueve `medium` y ocho `long` por región. Comprueba el literal sin reescribirlo, las palabras separadas por espacios y las 300 posiciones de CLIP con inicio y fin, sin truncar ni cargar pesos. Los textos cartográficos de cada etapa se comprueban de nuevo cuando existan.

```bash
control="fases/05_experimentos/Evaluacion_factorial/prepare_factorial_matrix.py"
"$PYTHON_CT2L" -IB "$control" --cohorte "$COHORT"
```

Tras `propose-sessions`, el enlace de los permisos y `prepare`, ejecutar el cotejo de ambos manifiestos desde la identidad de inferencia. El orden de V02 y V03 en el producto cartesiano difiere de su número en pantalla. El control coteja cada clave, sus factores, su posición y la huella literal. Rechaza la reutilización de prefijos en esta vía y exige un máximo local de 600 intercambios para cubrir las 200 trayectorias con tres rondas. El saldo efectivo se comprueba por separado.

```bash
"$PYTHON_CT2L" -IB "$control" --cohorte "$COHORT" \
  --observador "$MANIFEST" --manifiesto "$CAMPAIGN/manifest.json"
```

Estos dos usos son de lectura. El CSV sintético de `--output` sigue separado. El [ejecutor](../../../scripts/run_factorial_runtime.py) mantiene la responsabilidad sobre catálogo, identidad de sesiones, canales y permisos. La [orden de lanzamiento y continuación](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada) queda condicionada al [alcance del revisor](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#alcance-del-revisor-y-de-la-campaña).

**Dificultad prevista, propuesta para fijar antes de seleccionar.** En las imágenes saneadas, con el relato y sin consultar el sistema, contar los rasgos distintivos con soporte visual. Contar una sola vez cada rótulo específico legible, elemento singular identificable o relación espacial explícita entre al menos dos elementos fijos. Un mismo indicio formulado de dos maneras cuenta una sola vez. Registrar el motivo y la vista de soporte en custodia. Etiquetar dificultad alta si no hay ninguno, media si hay uno y baja si hay dos o más. Es una descripción de las pistas disponibles, independiente de la longitud y del resultado posterior. Comprobar la representación de los niveles por región antes del sellado. Si falta variedad, registrar la limitación y revisar el diseño antes de congelarlo. No sustituir casos para favorecer un resultado.

1. Verificar exterior, posición efectiva de cámara y radio acreditado de hasta 25 m, independencia, separación mínima de 100 m, series y duplicados, derechos, fechas, fotos y enunciados. Mantener el GT y los activos de observación fuera del montaje de recuperación. Reservar aparte la evaluación humana posterior de 15 casos de Centro y 15 de Madrid fuera de Centro.
2. Vincular el mismo literal a ocho claves únicas por caso. Cotejar límites de tokens, sellos del catálogo y modelos, perfiles, exclusiones, preguntas y permisos. Reservar hasta 600 intercambios sin reutilización. Verificar capacidad, cuota y expiración en una ventana representativa. Acreditar por separado cualquier prefijo compartido.
3. Seguir el [procedimiento único de ejecución prolongada](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#ejecución-prolongada) con el ejecutor registrado, directorio persistente y autorización final explícita. Ante una interrupción, conciliar el último consumo, recuperar lo confirmado y continuar el mismo manifiesto. La supervisión automática durante varias jornadas sigue pendiente de prueba con el emisor real.
4. Conservar en cada fila el estado terminal, los avisos, la procedencia de operaciones y los tiempos. Cerrar y sellar antes de abrir el GT. El [análisis pareado](../PHASE5_GEOGRAPHIC_EVALUATION.md#efectos-factoriales-por-ubicación) contabiliza como cero los cierres técnicos o de cobertura y excluye del Recall exacto el bloque con referencia de borde o insuficiente. Conservar GeoRecall y denominadores, tiempos ausentes y estados parciales. No interpretar la disponibilidad del mapa como precisión geográfica.

Para estimar horas, número de operaciones y margen sin acceder a expedientes, ejecutar [el cálculo por variante](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#presupuesto-reproducible-por-variante) con `--planning`. El resultado diferencia traspasos e inferencias, mantiene el porcentaje de cuota indeterminado y deja la ejecución desautorizada.

**Planificación con las consultas de desarrollo del 8080.** El [cotejo de las 33 sesiones previas](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#repetibilidad-de-los-rankings-ordinarios-de-desarrollo) confirma la igualdad de los valores de E0 en 27 pares comparables. Faltan pares completos de brazos distintos en el mismo grupo de diálogo. Conservar los permisos por rama y la planificación sin reutilización. La opción `--interactive-audit RUTA` de [estimate_development_budget.py](estimate_development_budget.py) consume el JSON privado previamente auditado de los [ensayos en Chromium](../../../docs/EXPERIMENTS.md#pgx-compartida-el-15-de-diciembre). Excluye cancelaciones y envíos sin sesión. Valida identificadores únicos, tiempos, liberaciones y rondas físicas. Agrega cada variante con el mismo peso. Exige una entrega por variante antes de proyectar 50 bloques secuenciales sin reutilización. Cuenta las entregas parciales, informa de las preguntas seleccionadas y separa el coste observado de fallos por entrega. La sensibilidad a 30 s por respuesta reemplaza la espera local de las 600 respuestas previstas. Los extremos combinan mínimos y máximos observados por variante y carecen de interpretación probabilística. Faltan tiempos del observador, transporte y ejecución protegidos para extrapolar a la campaña.

**Seguimiento de solo lectura y reanudación.** En el directorio de una ejecución autorizada, el [monitor](../../06_analisis_documentacion/latencia_factorial.py) verifica el manifiesto, el prefijo contiguo, inicios, terminales y, si existe, el cierre. La salida solo contiene huellas y contadores agregados. El tiempo de servicio restante usa la media de cada variante en bloques con ocho duraciones presentes del mismo manifiesto. Antes del primer bloque completo devuelve un valor ausente. No incluye esperas futuras de permisos ni paradas del equipo. Si hay una fila abierta cuenta su coste completo.

```bash
python3 -B fases/06_analisis_documentacion/latencia_factorial.py "$DIRECTORIO" --progress
```

Para una pausa programada usar el límite de filas nuevas o el cierre de ventana y su drenaje. Tras una interrupción verificar que la operación ya iniciada esté conciliada en el supervisor. Reanudar con el mismo directorio, manifiesto, identidades y permisos vigentes. Conservar los errores terminales. Nunca borrar una reserva para poder repetir una llamada.

**Ensayo reproducible.** Solo datos generados por el adaptador sintético, sin modelo, sin GT real ni permiso de campaña.

```bash
set -eu
umask 077
b=$(mktemp -d)
f=fases/05_experimentos/Evaluacion_factorial
a=fases/06_analisis_documentacion
python3 -B "$f/prepare_factorial_matrix.py" --output "$b/plan.csv"
python3 -B "$f/run_factorial_fixture.py" run "$b/ejemplo" --maximum-new 17
python3 -B "$a/latencia_factorial.py" "$b/ejemplo" --progress
python3 -B "$f/run_factorial_fixture.py" run "$b/ejemplo"
python3 -B "$f/run_factorial_fixture.py" run "$b/ejemplo"
python3 -B "$f/run_factorial_fixture.py" evaluate "$b/ejemplo" --output "$b/medidas"
python3 -B "$a/latencia_factorial.py" "$b/ejemplo" "$b/tiempo.json"
python3 -B "$a/resumen_factorial.py" "$b/ejemplo" "$b/medidas/evaluation.json" "$b/analisis"
```

La última orden crea JSON, tres CSV y una figura SVG en un destino nuevo. El [resumen](../../06_analisis_documentacion/resumen_factorial.py) cruza el informe geográfico con los terminales sellados, presenta resultados globales, por región y por longitud y calcula 28 diferencias pareadas y siete efectos. Informa los denominadores y separa filas sin distancia, fallos, recuperación y fallback de refinamiento. La opción `--resources` acepta un JSON sellado `factorial-resources/v1` con `completion_sha256` y `rows`. Cada muestra única vincula `terminal_sha256`, `peak_bytes` y `cpu_seconds`. Sin muestras, el consumo queda ausente. El máximo de los picos no mide la suma de memoria simultánea. Falta validar que la adquisición real cubra cada terminal.


Desde la raíz de una copia limpia, con el entorno CPU del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md), ejecutar el control de contrato. El comando usa datos de prueba y carece de autoridad de despacho. Para reproducir los ocho brazos con las revisiones fijadas, seguir la secuencia aislada (evidencia local).

```bash
PYTHONPATH=.:src:backend:scripts:tests python -B -m pytest -q -p no:cacheprovider fases/05_experimentos/Evaluacion_factorial/tests/test_factorial_execution.py fases/05_experimentos/Evaluacion_factorial/tests/test_factorial_evaluation_custody.py tests/test_factorial_runtime_adapter.py
```

## 21. Evidencias

[Protocolo de custodia](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md) · [Protocolo y población](../PHASE5_GEOGRAPHIC_EVALUATION.md) · [Métricas](../../06_analisis_documentacion/Metricas/README.md) · Cierres de simulación (evidencia local).

## Continuidad y resultados terminales

Cada fila tiene una identidad fija y un único terminal. Para completar una
fila, Qwen y CT2L deben producir un ranking válido, deben terminar los
módulos seleccionados y debe quedar publicado el Top-10. El diálogo completo
en V05–V08 requiere tres preguntas A o B, tres respuestas verificadas y la
admisión de E3. La reserva final contiene el Top-50 del último CT2L admitido.

La política `last-admitted-ranking-on-dq-exhaustion/v1`, aprobada el
9 de diciembre, se fija al abrir las sesiones interactivas y factoriales con
admisión flexible. Cuando hay dos intentos agotados de la misma pregunta
con liberación verificada, el sistema conserva la descripción, los turnos
respondidos y el último checkpoint admitido, E0, E1 o E2. El recibo
liga la ronda agotada, sus motivos, los terminales y la huella del checkpoint.
El extractor y los módulos seleccionados usan el handoff ordinario, con sus
controles de validez y disponibilidad. Un fallo de integridad, una liberación
sin verificar, una cancelación o la falta de panel se registran como cierres
de la etapa correspondiente. Los expedientes anteriores conservan sus estados.
Un refinamiento que cierre y acredite su liberación puede conservar el
Top-10 anterior ante un fallo técnico interno si declara su fallback y
preserva el orden exacto de entrada. El informe conserva el fallo de etapa
y su motivo. Este criterio aplica a los brazos del manifiesto con la
política de continuidad activa.
[Controlador compartido](../../../backend/atlas_api/dialogue_sessions.py) · [Handoff](../../../backend/atlas_api/dialogue_handoff.py).

| Clase del informe | Evidencia necesaria | Cuenta como completa |
|---|---|---|
| Completa satisfactoria | Recibos de las etapas previstas y Top-10 válido, con tres rondas admitidas cuando el diálogo está habilitado. | Sí |
| Completa con fallback legítimo de OSM o VLM | Los mismos recibos, con abstención de OSM o VLM justificada por sus evidencias y conservación exacta del orden de entrada de la etapa. | Sí |
| Completa recuperada tras un fallo técnico transitorio | Recibo de interrupción o rechazo técnico y recuperación acreditada de la misma fila, con todos los requisitos de una ejecución completa. | Sí |
| Diálogo parcial con Top-10 final | Dos intentos agotados y liberados, entre cero y dos rondas completas, y Top-10 publicado tras cerrar los módulos seleccionados. | No |
| Fallida sin resultado válido | Cierre técnico o insuficiencia de cobertura sin Top-10 válido de la variante. Se conserva la causa y cualquier checkpoint acreditado. | No |

Si una ejecución completa acredita recuperación y fallback, se contabiliza
una vez como recuperada y se registra además el fallback de la etapa. La
pausa programada y el reintento A/B/C tras una pregunta inválida forman
parte del recorrido ordinario. La recuperación técnica debe constar en
el expediente de sesión ligado al terminal. En la exportación, `partial_dialogue`
es un terminal con resultado y conserva la causa, las rondas completadas y el
historial de intentos. `valid_without_refinement` señala igualdad del ranking
final y la reserva. La clase terminal usa los recibos de recuperación y de
abstención, incluso cuando la igualdad del orden se deba a que no hubo una
promoción posible. Los brazos con prefijo admitido reutilizan por identidad las
respuestas verificadas y el cierre parcial sellado. [Proyección de estados](../../../backend/atlas_api/factorial_adapter.py) · [Integridad y exportación](../../../src/tfg_phase0/factorial_execution.py).

El informe de continuidad debe dar las fracciones completas sobre 400
filas en total, sobre las 200 con diálogo, sobre las 200 sin diálogo y
sobre las 50 de cada variante. Da también A, B y C por intento y ronda,
vetos técnicos, rondas alcanzadas y proporción de las filas con diálogo
que admiten Q1, Q2, Q3 y E3. El recuento por ronda mantiene su denominador
de filas previstas incluso cuando una trayectoria cierre antes. El informe
conserva también los intentos heredados por reutilización y el recuento de
ejecuciones nuevas. Para puntuar, el evaluador verifica los 400 terminales antes
de abrir las referencias y aplica esta regla fijada antes de la campaña.

- Recall@K y GeoRecall@K usan el Top-K final de la variante, también en las filas
  con diálogo parcial. Para los fallos sin ranking se registra un desacierto en
  cada K y cada radio elegible y el mínimo de error queda sin valor.
- Recall exacto mantiene la elegibilidad de la asignación del catálogo. Una
  referencia fuera de cobertura es un desacierto y una asignación de borde
  ambigua o de precisión insuficiente se conserva en las tablas operativas y
  queda sin puntuación exacta en los ocho brazos de su bloque.
- GeoRecall aplica el criterio de distancia a centros sobre las 50 referencias
  por variante. Las comparaciones conservan los ocho brazos emparejados.

La calificación desatendida requiere que el emisor autorizado aporte
los tickets y las concesiones a medida que se liberan las operaciones.
El factorial conserva su sesión y pausa ante permisos pendientes.
En el ejecutor protegido, el proceso espera tickets, revisiones y concesiones
durante la ventana de admisión y retoma la misma operación al recibirlos.
El código de emisión de concesiones por pregunta pasó sus comprobaciones
unitarias. Queda por conectar y acreditar el emisor efectivo en un
bloque de desarrollo con los ocho brazos, con conciliación de permisos
tras una pausa y sin duplicar operaciones. La admisión flexible protegida
espera también el recibo independiente de revisión de la pregunta.
[Configuración del ejecutor](../../../docs/PGX_ACTIVACION_OPERATIVA.md#vinculación-del-ejecutor-factorial-al-supervisor-y-al-observador-de-sesión) · [Emisión de concesiones](../../../src/tfg_phase0/pgx_observer_dispatch.py).

## Bloque protegido de desarrollo

`prepare --development-block` sella ocho brazos para un JSON con una
descripción de desarrollo admitida de H26–H37, su `location_id`, región y
estrato. `run --development-block` usa el mismo almacén de sesiones y los
mismos puertos protegidos de producción. Requiere el observador de sesión
operativo con un expediente que coincida por huella y un permiso del tipo
`atlas-factorial-development-authorization/v1`, de alcance
`development_factorial_block`, ligado al manifiesto y a ocho filas. Para
reutilizar diálogos en los cuatro brazos y reducir su consumo de observador,
fijar `reuse_admitted_prefixes` en la configuración antes de `prepare`.
El manifiesto del observador de desarrollo incluye hasta 46 s de sonda de
cuota por operación. El cliente suma ese plazo al límite de generación y
el ejecutor exige un drenaje de al menos esa suma más 30 s, o el límite del
supervisor si es mayor. La ventana total sigue sujeta al vencimiento de
la autorización. La recuperación de una respuesta ya publicada reutiliza
su recibo y conserva el gasto anterior.
Las fases y sus terminales quedan auditables en `runs/` y `completion.json`.

En los [nuevos resultados](../../../docs/EXPERIMENTS.md#primeros-diez-candidatos-por-ronda-y-refinamiento) con ranking, `runtime.stage_top10` guarda en privado los identificadores ordenados de E0, de las rondas admitidas E1 a E3 y de los refinadores aplicados (`osm` y `vlm`). La exportación operativa conserva estos puestos sin consultar el GT. Solo después del cierre íntegro, `evaluate` añade a cada fila de `evaluation.json` las medidas por etapa en `stage_scores`. Las rondas sin recuperación y los informes históricos sin esos puestos se dejan sin puntuación intermedia. Las métricas principales se calculan sobre la salida final.

Tras el cierre, el ejecutor exporta `operations.json` con la huella de cada
terminal, el estado, los tiempos, los fallbacks, las rondas admitidas y los
denominadores. Los desplazamientos de OSM y VLM se miden frente a la
entrada de cada etapa, incluidas las variaciones de orden y composición
del Top-10. El fichero también se produce al cerrar las 400 filas. Si el
proceso se interrumpe una vez persistido el último terminal, recuperar
el cierre y la exportación con el perfil usado en la ejecución.

```bash
python scripts/run_factorial_runtime.py "$FACTORIAL_DIR" --profile "$PROFILE" \
  --profile-sha256 "$PROFILE_SHA256" export-operations
```

El subcomando verifica el catálogo, la matriz y todos los inicios y
terminales. Conserva las exportaciones selladas existentes y escribe las
que falten cuando los registros coinciden. Opera sobre el directorio del
bloque mediante su bloqueo de escritor, sin iniciar modelos, acceder al
observador o abrir referencias geográficas.
El evaluador científico acepta el manifiesto definitivo de 400 filas.
[Ejecutor](../../../scripts/run_factorial_runtime.py) · [Observador de sesión](../../../scripts/run_pgx_session_observer.py).

### Tiempo de servicio del bloque de ocho

Después de la exportación protegida, usar el `continuidad-1712.json` de la serie en su carpeta original, bajo una identidad que pueda leer los cierres de desarrollo. Mantener las rutas de cada sesión y el resumen conjunto de V08. El [estimador](estimate_development_budget.py) comprueba las huellas, la orden única, las ocho identidades, el perfil común, las 28 etapas, los recuentos de liberación y las doce recuperaciones distintas. La prueba de autoridad y la doble relectura de las salidas privadas corresponden al supervisor.

```bash
python3 -IB fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py \
  --protected-block "$CONTINUIDAD"
```

La suma de los ocho `elapsed_s` mide servicio dentro de cada variante. Cronometrar también la orden completa para distinguir preparación, rotaciones y pausas. Para la proyección independiente se restan los doce `exchange_s` de caché y se suman cuatro veces los tres intercambios físicos históricos. Se muestran las horas de 50 bloques con la mezcla observada y un escenario con todos los lotes visuales, sustituyendo cada lote omitido por la media histórica de V03 y V04 e incluyendo 15 % de margen. No se deduce el consumo de cuota de esos segundos. Una orden incompleta o dividida no genera la nueva previsión.

## Acreditación protegida y alternativas

**Reanudación preparada el 17 de diciembre.** La [orden de desarrollo](../../../docs/PGX_ACTIVACION_OPERATIVA.md#próxima-orden-de-desarrollo-en-pgx) empieza por V07. El [ensayo local](../../../docs/EXPERIMENTS.md#ensayo-local-de-la-orden-de-ocho-variantes) cubre el control de flujo. Para acreditarlo en PGX exigir un identificador de ejecución, ocho sesiones y ocho cierres de variante distintos con el mismo perfil. Conciliar las doce entregas por recuperación, cero generaciones nuevas y el cierre de todos los actores y permisos. Los permisos adicionales de lote se contabilizan aparte.

En cada expediente cotejar `progress.json` (etapas, tiempos de intercambio, rondas y recibos), `state/top10.json` (reserva de 50, selección de diez, OSM y retorno visual) y `closure.json` (duración, liberaciones y huellas). Exigir el vínculo de cada entrada con la etapa y su terminal. Contrastar la exportación de las etapas y las métricas operativas con el cierre del [ejecutor factorial](#bloque-protegido-de-desarrollo). Los registros individuales aún no demuestran una exportación conjunta ni la reanudación ante una caída en PGX. La evaluación geográfica queda separada hasta el sellado.

**17 de diciembre, 12:11 CET.** Siete variantes de desarrollo protegidas con Top-10 y [73 liberaciones](../../../docs/EXPERIMENTS.md#liberaciones-del-conjunto-de-siete-variantes). V03 y V04 ejecutaron un lote de cuatro vistas cada una. [V08](../../../docs/EXPERIMENTS.md#v08-con-retorno-al-orden-de-osm) cerró con el orden de OSM por ausencia de una afirmación visual admitida. [V07](../../../docs/PGX_ACTIVACION_OPERATIVA.md#punto-de-reanudación-tras-siete-cierres-protegidos) quedó aplazada por tiempo, sin intento. V08 y V04 se encadenaron con una sola orden. Para acreditar el bloque completo se necesitan las ocho bajo una única orden y perfil, con la recuperación y la exportación verificadas.

La [proyección actualizada](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#mediciones-de-desarrollo-en-pgx) sustituye los intercambios recuperados por el coste de los originales y reserva tiempo para las 200 inferencias visuales por lote posibles. Mantener el escenario independiente mientras falte acreditar equivalencia de prefijos. La [conciliación de las once entregas](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#contraste-de-las-once-entregas-protegidas-del-17-de-diciembre) conserva por separado las tres abstenciones físicas y sus ocho recuperaciones.

**17 de diciembre, 11:37 CET.** Se añadió [V03 con cuatro vistas](../../../docs/EXPERIMENTS.md#primer-lote-vlm-protegido-con-v03). El primer lote de V04 quedó [cancelado antes del arranque](../../../docs/EXPERIMENTS.md#reserva-visual-de-v04-fuera-de-plazo-antes-del-arranque). Preservar la distinción entre cierre protegido por variante, ejecución de las ocho bajo una sola orden y calificación científica de B-11.

**17 de diciembre, 11:10 CET.** Se cerraron cuatro variantes de desarrollo protegidas. El [cotejo de V06](../../../docs/EXPERIMENTS.md#v06-con-osm-y-tres-entregas-recuperadas) completa los controles V01 y V02 y el [diálogo V05](../../../docs/EXPERIMENTS.md#primera-v05-protegida-completa-con-terra-low). Se recuperaron los recibos de Terra Low con concesiones nuevas. Se conserva la independencia de los cálculos nativos. Los sucesivos perfiles, permisos y reinicios impiden presentar los cuatro cierres como una matriz completa bajo una orden única.

**17 de diciembre, cierre de madrugada.** [E0 y E1, Q1 recuperada y parada en Q2](../../../docs/EXPERIMENTS.md#conciliación-de-las-dos-entregas-de-q1-y-del-veto-de-q2). Las ocho variantes ordinarias y el bloque de prueba no acreditan el recorrido protegido. Continúan pendientes las ocho variantes protegidas y B-11. El permiso de desarrollo de Centro limita a tres las generaciones acumuladas. Cada operación conserva su permiso y su terminal. Una entrega recuperada de Codex solo es válida si coincide la solicitud completa. La [contabilidad](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#contabilidad-de-q1-después-del-veto-de-q2) separa las recuperaciones de los intentos físicos. Ante un veto del emisor el ejecutor verifica la identidad de la sesión y abandona la espera sin tomar un permiso de otra variante.

**Actualización del 16 de diciembre.** El [observador instalado](../../../docs/PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx) está operativo en desarrollo. Su presupuesto es de tres respuestas sujetas a permiso. B-11 sigue en 0/3 y la acreditación de variantes en 0/8. Las fuentes posteriores admiten exactamente el identificador y texto de la proyección autorizada de Centro bajo el perfil correspondiente. El ejecutor comprueba por separado la identidad de la sesión de origen y los recibos de cada respuesta antes de reutilizarlos. [Efecto condicional en el tiempo del bloque](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md#sensibilidad-a-la-latencia-de-terra).

**Estado del 15 de diciembre.** Hay ocho combinaciones funcionales en desarrollo y **0/8 protegidas**. Se recuperaron los cuatro servicios. El observador sigue en modo de custodia. El [expediente de la primera reserva](../../../docs/ATLAS_PRIMERA_RESERVA_DESARROLLO_1212.md) conserva el fallo de inicialización de CUDA y la liberación de Qwen E0. Se mantiene la separación entre la custodia científica y la emisión de Atlas.

| Orden | Actuación mínima y posible aprovechamiento | Límite |
|---|---|---|
| 1. Primera reserva | La primera caducó sin despacho y la sucesora se consumió con fallo. Conservar ambos expedientes. En una vista de desarrollo nueva, comprobar el aislamiento y el nombre de hilo propio. Recalificar el montaje y la inicialización de CUDA sin pesos antes de solicitar otra operación. | No repetir la emisión ni los comandos de continuación de V04. Sin salida válida de Qwen no hay paso a CT2L. Una V04 externa al manifiesto no sustituye la fila del bloque. |
| 2. Integración autorizada | Revisar las 30 diferencias con la referencia de simulación (evidencia local) y la [correspondencia con las sesiones nuevas](../../../docs/EXPERIMENTS.md#correspondencia-entre-la-interfaz-y-el-ejecutor). Ligar perfil exterior v11, normalización, panel, revisor separado, publicador, recibos, recuperación y ambos refinamientos al release autorizado. Comprobar identidad y paridad con la vía ordinaria. Resolver las 18 posiciones históricas frente a hasta 33 efectos lógicos antes de refinamiento. Autorizar explícitamente el respaldo sin terminal generativo y la proyección CT2L exacta con origen liberado cuando se utilicen. | Los efectos lógicos no son permisos. Registrar límites, vigencias y trazabilidad por operación. La copia local (evidencia local) solo planifica en simulación. No instalarla como ejecutor. Mantener el rechazo de operaciones sin contrato. |
| 3. Observador y bloque | Administración y custodio acreditan [separación efectiva](../../../docs/PGX_CUSTODIA_OBSERVADOR.md), denegaciones, identidad, socket, red, montajes, login y cuota. Admitir un expediente de `development_fixture` compatible con la lista del ejecutor. Preparar una sola matriz con el catálogo de 1.671 entradas, contrato `factorial-development-block/v1` y permiso `development_factorial_block` ligado a ocho filas. Empezar por una fila. Continuar el mismo directorio y verificar los ocho terminales, orden, reserva Top-50, Top-10, tiempos, pausa, reapertura y liberación. | [Contrato del ejecutor](../../../scripts/run_factorial_runtime.py). Las dos V05 personales quedan fuera del bloque. Ventana limitada, permisos por operación, cero reintentos automáticos. Ante fallo o caducidad conservar el último estado válido y conciliar lo gastado antes de reanudar. |
| 4. B-11 | Si la autorización cubre el recorrido completo, aprovechar el diálogo real, su reapertura y la rama V08 para verificar E0–E3, tres preguntas, tres concesiones y respuestas persistidas, traspaso, OSM, gate y fallback exacto de VLM, Top-10 y liberaciones. Custodia coteja tres sobres, concesiones y recibos contra el sello independiente del origen. Dictamen del responsable conforme al [orden de B-11](../../../docs/FACTORIAL_SIMULATED_OBSERVER.md#orden-del-control-protegido-pendiente). | Conservar los 104 negativos. No contar simulaciones ni relecturas como intercambios efectivos. Si el alcance exige una V08 con tres llamadas propias, calificar esa trayectoria con permiso específico. |
| 5. Operación desatendida | En desarrollo probar que el emisor y publicador entregan tickets, revisiones y concesiones según las liberaciones durante una ventana. Verificar pausa por cuota, permiso o cierre y continuidad sin duplicar operaciones. Drenaje suficiente para supervisor y observador, vigilancia, exclusión, persistencia y cierre. | Solo después de regresión, PR 1, congelación y admisión separada de la cohorte, preparar el manifiesto definitivo y cuota. Autorización expresa posterior de campaña, permiso `definitive_factorial` y permisos vigentes por operación. Sellar todas las salidas antes de que el evaluador autorizado abra GT. |

**Presupuesto de B-11.** El [validador de desarrollo](../../../scripts/run_factorial_runtime.py) admite un solo expediente y de una a seis llamadas. Cuatro diálogos nuevos de tres rondas exigirían doce. Si se autoriza el prefijo equivalente antes del manifiesto, el [adaptador](../../../backend/atlas_api/factorial_adapter.py) busca la sesión base sin refinamientos para la rama de diálogo. Esa sesión es V05. Vincular sus intercambios reales y su variante de origen con V06–V08, incluida la prueba de identidad y la conciliación privada. La V08 derivada solo acredita los efectos que ejecuta. Solicitar aceptación expresa del alcance compartido para B-11 o reservar la trayectoria independiente autorizada. Si la identidad no se conserva, parar al límite y mantener el fallo. No aumentar cuota por cuenta propia.

**Vía ordinaria disponible.** La consulta personal de 8080 permite continuar las dos V05 de desarrollo admitidas con sus permisos y corroborar equivalencia. El [comando de ejecución](../../../scripts/run_factorial_runtime.py) exige la configuración PGX con recuperación protegida incluso para el bloque. Actualmente no hay una vía ordinaria habilitada que acredite las ocho variantes y la campaña desatendida sin el emisor.

**Primera alternativa administrativa.** Pedir a administración de PGX que identifique o designe formalmente al emisor suplente con la misma autoridad verificable, catálogo y procedimientos. Conservar el expediente. Si cambia un vínculo, solicitar sucesor y recalificación del alcance afectado. Una entrega manual legítima por operación puede desbloquear la primera reserva. Por sí sola no acredita la entrega continuada durante una campaña.

**Propuesta de contingencia sin aprobar ni activar.** Si la instalación no puede prestar el servicio, someter al titular y a la administración de PGX y autoridad de Atlas competentes un despliegue alternativo autorizado del mismo ejecutor ordinario, con emisor operativo y observador separados. Antes de usarlo, documentar cambios, equivalencia de modelos, activos, políticas, montajes y tiempos, revocación y reversión. Mantener MemoryGuard, StageLease, DQ56, PSI, cgroups, watchdog, preflight y postflight, concesiones por operación, independencia y custodia. Repetir en el entorno propuesto la calificación afectada, bloque protegido y B-11. Si cambia el protocolo, obtener la aprobación científica previa que corresponda. Sin autoridad equivalente demostrada solo se puede avanzar en desarrollo.

## Latencia de las ocho variantes

La meta de 600 s queda como optimización. Las [tres medidas de Chromium](../../../docs/LATENCIA_Y_RESIDENCIA_1312.md) incluyen la presentación en pantalla. El [adaptador factorial](../../../backend/atlas_api/factorial_adapter.py) mide intervalos de servicio hasta el estado terminal y añade el coste de proyectar un prefijo cuando se usa. La campaña desatendida no mide el pintado en Chromium. Conservar `elapsed_seconds`, tiempos por módulo, transiciones, permisos, esperas, observador, procedencia de preguntas, recuperaciones, fallos y reutilizaciones. Las etapas no suman necesariamente el tiempo de pared. No volver a sumar esperas ni cargar otra vez los cómputos del origen.

Tras verificar el cierre con el procedimiento de exportación, usar una copia privada de `manifest.json`, `completion.json`, `operations.json` y `runs/`. Ejecutar desde la raíz con un archivo de salida nuevo fuera del cierre.

```bash
python3 -B fases/06_analisis_documentacion/latencia_factorial.py "$COPIA_CIERRE" "$INFORME_NUEVO"
```

El [análisis de fase 6](../../06_analisis_documentacion/latencia_factorial.py) coteja sellos, manifiesto, inicios, terminales y filas. No accede al GT, al observador ni a los modelos. El informe agregado vincula las huellas de cierre y operaciones. Mantener sus originales para auditar el origen y separar los respaldos de DQ de los fallbacks de refinamiento.

- Informar por V01–V08 de filas, clases terminales, tiempos ausentes, media, mediana y P95 por rango más próximo, en segundos. Distinguir duración hasta cierre, duración con Top-10 disponible, recorridos completos, etapa y espera de ventana. Un fallo sin duración queda ausente. Mantener las filas parciales y todos los fallos en sus denominadores.
- Para cada uno de los 28 pares, calcular la diferencia en la misma ubicación. El nombre `V03-V02` indica V03 menos V02. Usar ambos recorridos completos con tiempo medido e informar del número de pares. Para los siete [contrastes factoriales](../PHASE5_GEOGRAPHIC_EVALUATION.md#efectos-factoriales-por-ubicación), usar solo bloques con las ocho duraciones completas. Con cero pares o bloques, indicador nulo. Conservar aparte las tasas de fallo para interpretar la selección de completados.
- Separar costes operativos observados y análisis sin prefijos compartidos. Una fila proyectada mide coste incremental. Si se reutiliza sistemáticamente, puede no haber bloques completos sin reutilización. No inferir el coste de ocho consultas nuevas ni atribuir causalidad a los factores a partir de esos tiempos. Etiquetar cualquier estimación reconstruida aparte. Si se quiere estimar latencia autónoma en los ocho brazos, proponer al titular la campaña sin prefijos compartidos, una vez comprobados presupuesto y cuota. Fijar la política antes del cierre del manifiesto. [Pruebas sintéticas](../../06_analisis_documentacion/Metricas/tests/test_latencia_factorial.py).

Consultar la [contabilidad de operaciones](../../06_analisis_documentacion/Metricas/README.md#contabilidad-de-operaciones-al-reabrir-el-cierre) del mismo informe antes de estimar el ahorro. El número de respuestas nuevas que declara el adaptador se concilia con el observador.

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/05_experimentos/Evaluacion_factorial/README.md`. La numeración corresponde al texto original.

- <a id="comprobaciones-incorporadas-el-13-de-diciembre-de-2026"></a>Línea 173 · Comprobaciones incorporadas el 13 de diciembre de 2026
