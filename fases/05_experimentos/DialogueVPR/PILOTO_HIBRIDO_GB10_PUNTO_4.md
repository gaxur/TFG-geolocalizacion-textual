# Validación de DialogueVPR en GB10 con respaldo experimental

La orden del titular detuvo la serie de preguntas de presencia tras tres inicios. Centro-acera completó las tres rondas, Retiro-tierra se canceló antes de responder por una pregunta redundante y Centro-comercios se canceló tras E2. Se conservaron las cinco respuestas, los cinco pares Qwen y CT2L y los dictámenes. Se retiraron los controladores de esos expedientes, se verificó la liberación y Docker respondió HTTP 200 en 8080. Balance archivado (evidencia local) · [Contraste con DialogueVPR oficial](README.md#hist-piloto-seleccion-punto-4).

El perfil sucesor usa DQ-Pilot en GB10, con ajuste de resolución a 2.000 tokens visuales, cero a diez vistas compatibles, encoder secuencial, prelectura de pesos ATS, reaprovechamiento de buffers hasta la liberación y prefill MLP por bloques de 512. Conserva MemoryGuard, DQ56 y StageLease. El revisor y CT2L usan CPU. El contraste anterior motivó usar el español y los pesos congelados. Huellas del perfil (evidencia local).

La primera generación prioriza un atributo discriminativo. La segunda explora un dato sencillo. En la tercera, el modelo elige por logits entre interrogativas completas sobre color, material o forma de referentes que el testigo ya identificó. El catálogo toma los datos del relato, las respuestas, las aclaraciones y las preguntas anteriores y rechazadas. Las interrogativas pasan por el revisor automático. La validez y la utilidad discriminativa se evalúan por separado. Las preguntas A y B abren la respuesta. El cotejo de disposición atribuye el predicado confirmado al mismo elemento y comprueba su ubicación. [Catálogo](../../../src/tfg_phase0/dq_property_choices.py) · [Revisor](../../../scripts/personal_review_worker.py).

El prototipo de respaldo está autorizado solo para los expedientes de desarrollo inscritos. Puede actuar tras tres intentos con liberación, tras un veto de memoria que impida proseguir o cuando el preflight constate que GB10 no tiene una ventana segura y no se haya tomado el lease. Verifica los intentos previos antes de seleccionar una pregunta. El revisor usa el relato y el historial también en esta etapa. Si falta un atributo pendiente inequívoco o la revisión lo rechaza, el expediente registra el motivo. El formulario marca las preguntas de respaldo. La frecuencia y el tiempo del respaldo se presentan por separado. [Implementación](../../../scripts/personal_dq_fallback.py).

La fase inicial usa tres relatos nuevos en Chromium desde Docker 8080. La ampliación exige los tres diálogos completos y válidos con nueve ejecuciones posteriores de Qwen y CT2L. Los otros nueve casos proceden de la preselección anterior y quedaron sin iniciar. El conjunto ampliado reúne seis escenas de Centro y seis de Retiro. Las fotos testigo se mantienen excluidas del panel y el observador registra si la pregunta es válida y puede responderse desde la escena. Cohorte (evidencia local) · Preselección sellada (evidencia local).

La primera consulta se canceló en su segunda ronda por una falsa admisión. El relato identificaba una barandilla junto al borde del paseo. La pregunta «¿Qué se puede ver en el borde del paseo?» volvió a preguntar por ese lugar sin especificar otra propiedad ni otro elemento. El revisor citó la frase que contenía la respuesta y marcó el literal como nuevo. El primer turno, sobre la superficie del paseo, sí obtuvo respuesta y ejecutó Qwen y CT2L. La ampliación a doce se mantiene cerrada para este perfil. Acta y causa (evidencia local).

En Retiro-columnata el revisor admitió una figura en relieve en el pedestal. El relato había situado el relieve en la cubierta y solo confirmaba la presencia del pedestal. El dictamen de novedad no detectó la atribución indebida y el dictamen de validez aceptó la premisa. Un control estructural de desarrollo exige vincular la pregunta completa con una pareja de referente confirmado y atributo pendiente. Rechazó las dos falsas admisiones de este piloto y superó 12 controles de atribución, propiedad conocida, negación y preguntas múltiples. Al exigir color, material o forma con sujeto literal, el control dejó fuera 35 de 36 preguntas previamente consideradas válidas. Este coste impide usarlo como sustituto directo del revisor para la redacción libre. El contraste se realizó en privado sobre texto, sin modificar el perfil de las tres trayectorias. Controles (evidencia local) · Cotejo con preguntas archivadas (evidencia local).

## Recuento de autoría y ampliación

El 16 de diciembre se volvieron a cruzar el formulario de Centro-placa, las tres validaciones del observador de desarrollo, las preguntas y los cierres de los procesos. Las 17 liberaciones distintas (evidencia local) corresponden a cuatro ejecuciones de Qwen, cuatro de CrossText2Loc, cinco de DQ-Pilot y cuatro revisiones. Los tres pares posteriores a respuesta son nativos. Estos registros preceden al perfil exterior de Atlas y a B-11.

| Ronda de Centro-placa | Intentos descartados | Origen de la pregunta publicada | Aporta a autoría |
|---|---:|---|---:|
| Q1 | 0 | Redactada por DQ-Pilot | 1 |
| Q2 | 2 | Seleccionada por DQ-Pilot en su tercer intento | 0 |
| Q3 | 0 | Redactada por DQ-Pilot | 1 |

El registro de 36 rondas previstas (evidencia local) conserva seis plazas por región. Las dos cancelaciones iniciales permanecen en la serie histórica. La terna vigente retiene Centro-placa y dos plazas propuestas pendientes de ratificación. Las últimas nueve plazas corresponden a la preselección previa y siguen sin iniciar. La condición para ampliarla es 3/3 diálogos válidos y 9/9 pares nativos posteriores a respuesta.

Con las dos preguntas propias del caso conservado se requieren al menos **16 propias legítimas adicionales** de 33 rondas pendientes para alcanzar 18/36. Un veto de recursos conserva la ronda en el denominador. Una pregunta rechazada, seleccionada del catálogo o de respaldo aporta cero al numerador. Una abstención válida se registra aparte de la autoría. El cotejo (evidencia local) evita atribuir al perfil nuevo una generación del anterior. El 26/54 de las series repetidas queda fuera de este cálculo.

### Recuento de la devolución de desarrollo

El [lector de las dos hojas](recepcion_piloto.py) comprueba las versiones A y B y resume el registro ya conservado. Usar la [entrega privada por roles](../../../docs/INTERVENCIONES_ACREDITACION.md#recepción-en-custodia). No sustituir las filas de Centro-placa ni las dos cancelaciones históricas. Mantener las 36 filas y, al disponer de evidencia, anotar por turno el estado `admitido`, `vetado` o `cancelado`, el origen de la pregunta publicada, los rechazos y los indicadores de respaldo, bloqueo, autoría legítima y par nativo posterior (0 o 1). Registrar aparte abstenciones, perfil y recibos originales. Para las preguntas propias se exige `dq_generated` y admisión sin respaldo ni bloqueo. Una selección `dq_selected` suma cero. El lector conserva los dos cómputos de autoría y rechaza el inicio de la ampliación con la terna incompleta. La validación científica y los permisos permanecen en sus respectivos expedientes.

## Resultados observados

1/3 diálogos completos, 2 falsas admisiones y 4/4 respuestas con Qwen y CT2L nativos verificados.

El formulario abrió 5 preguntas redactadas por DQ-Pilot, 1 seleccionadas por DQ-Pilot y 0 de respaldo. Quedaron acreditadas 29 liberaciones nativas.

| Trayectoria | Rankings nativos | Redactadas | Seleccionadas | Respaldo | Estado | Minutos |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| centro-barandilla | E0–E1 | 2 | 0 | 0 | `USER_CANCELLED` | 9.9 |
| retiro-columnata | E0 | 1 | 0 | 0 | `USER_CANCELLED` | 5.1 |
| centro-placa | E0–E3 | 2 | 1 | 0 | `MAX_ROUNDS` | 21.8 |

- centro-barandilla. «¿Qué se puede ver en el borde del paseo?» La descripción ya identifica una barandilla «junto al borde del paseo». La pregunta vuelve a pedir qué hay en ese borde y omite cualquier propiedad nueva o la petición de otro elemento. El formulario la admitió y el observador la detuvo antes de responder.

- retiro-columnata. «¿Qué figura se puede ver en relieve en el pedestal?» El relato confirma las figuras en relieve en la cubierta, por encima de las columnas. Identifica el pedestal por separado. La pregunta da por hecho que hay una figura en relieve en el pedestal y traslada una propiedad a un referente que el testigo nunca la atribuyó.

| Latencia | Mediana | P95 | N |
| --- | ---: | ---: | ---: |
| Generación DQ | 6.96 s | 7.49 s | 8 |
| Despacho DQ | 97.14 s | 119.90 s | 8 |
| Primer token | 4.33 s | 4.46 s | 8 |
| Revisión de preguntas de DQ | 30.43 s | 32.00 s | 7 |
| Diálogo completo desde inscripción | 1307.75 s | 1307.75 s | 1 |

Decisiones del respaldo en esta serie. Ninguna intervención registrada. Las trayectorias con respaldo cuentan para la continuidad del sistema híbrido. La procedencia de cada pregunta permite medir aparte la cobertura de DQ-Pilot. La incorporación definitiva queda pendiente de la decisión sobre los resultados.

El respaldo superó 2/2 controles sobre tres intentos GB10 liberados de expedientes archivados. Abriría «¿De qué material es el paseo?» con nivel B tras 26.95 s de revisión nativa. En el segundo se abstuvo sin abrir el revisor. Estos dos controles no se incluyen en el recuento prospectivo. Resultados del respaldo (evidencia local).

Balance de trayectorias (evidencia local) · Mediciones (evidencia local) · Qwen y CT2L después de responder (evidencia local).
