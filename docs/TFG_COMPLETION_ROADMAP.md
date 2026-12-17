# Hoja de ruta del TFG de geolocalización textual

**17 de diciembre de 2026 · Pendiente de preparación para campaña.** Objetivo del 21 de diciembre, con margen hasta antes del 23. La intervención del día 17 termina a las 12:45 CET. A partir de las 12:15 solo procede el cierre o una pausa segura.

## Cierre simplificado y orden vigente

| Resultado | Estado | Evidencia y condición para cerrar |
|---|---|---|
| Aplicación interactiva | Completado | [Estabilidad ordinaria en desarrollo](#estabilidad-interactiva-en-desarrollo) con las ocho combinaciones. Conservarla durante los cambios. |
| Qwen y CrossText2Loc en PGX | Completado en desarrollo | [Cuatro parejas E0–E3 y Top-10 de V05](EXPERIMENTS.md#primera-v05-protegida-completa-con-terra-low) con CT2L en CPU y cierre verificado de Qwen y DQ. |
| Ejecutor y observador Terra Low | Funcional pendiente de acreditación | **7/8 protegidas** con [Top-10 y 73 liberaciones](EXPERIMENTS.md#liberaciones-del-conjunto-de-siete-variantes). V01–V06 y V08. [Tres abstenciones físicas y ocho recuperaciones](FACTORIAL_SIMULATED_OBSERVER.md#contraste-de-las-once-entregas-protegidas-del-17-de-diciembre). Faltan V07, la prueba de las ocho bajo una sola orden y el dictamen independiente de B-11. |
| DialogueVPR científico | Pendiente imprescindible | Piloto **1/3**. Conservar Centro-placa y ratificar dos perspectivas independientes. Después completar el [protocolo de doce escenas](#criterios-de-dialoguevpr-para-las-dos-sesiones). |
| Referencias de calibración | Pendiente imprescindible | **0/6** con posición de cámara, incertidumbre e independencia acreditadas. [Evidencia necesaria](#intervenciones-pendientes-para-congelar). |
| Repositorio y reproducibilidad | Funcional pendiente de acreditación | [Seis fases](../fases/README.md), 29 guías de 21 apartados y [1.047 traslados](EXPERIMENTS.md#programas-de-diálogo-cartografía-y-estabilidad). Quedan 706 rutas generales, un 60,1 % menos que al inicio. Preservar las dependencias de servicio y validar el candidato integrado. |
| Congelación y PR 1 | Pendiente imprescindible | [Revisión de la solicitud cerrada y las 272 entradas de integración](../fases/06_analisis_documentacion/Reproducibilidad/README.md#revisión-del-respaldo-frente-a-la-solicitud-histórica) y [regresión de 3.754 pruebas](EXPERIMENTS.md#regresión-y-restauración-del-servicio-tras-siete-variantes). Verificar el commit de entrega y fijar código, datos, modelos, perfiles, exclusiones y política de fallos antes de formar la cohorte. |
| Cohorte y orden de lanzamiento | Pendiente imprescindible | **0/50** expedientes oficiales sellados y **0/400** configuraciones oficiales generadas. Existe una [matriz sintética](../fases/05_experimentos/Evaluacion_factorial/prepare_factorial_matrix.py) para comprobar el diseño. |
| Reutilización y rendimiento | Mejora opcional | Conservar el recorrido independiente si falta equivalencia. [Los 600 s](LATENCIA_Y_RESIDENCIA_1312.md#decisión-del-titular-al-cierre-del-13-de-diciembre) son una limitación aceptada. |
| Residencia conjunta y nuevas estrategias | Aplazado para trabajo futuro | Preservar el control R3 y su parada. No condicionan la entrega. |

## Próxima tarea recomendada

1. **Reanudar por V07 en una nueva ventana de desarrollo.** Seguir el [punto de reanudación](PGX_ACTIVACION_OPERATIVA.md#punto-de-reanudación-tras-siete-cierres-protegidos). Verificar perfil y registros, nueva vigencia y acceso a las tres respuestas exactas. El presupuesto acumulado está consumido. V07 no llegó a abrirse. Conservar los siete cierres y los cuatro retiros de operaciones previas al arranque.
2. **Obtener el dictamen de B-11.** Revisar la [conciliación de once concesiones](FACTORIAL_SIMULATED_OBSERVER.md#contraste-de-las-once-entregas-protegidas-del-17-de-diciembre), el momento de uso, la separación de identidades y el alcance de las respuestas recuperadas. [V08](EXPERIMENTS.md#v08-con-retorno-al-orden-de-osm) conserva el orden OSM al faltar una afirmación visual admitida. [V04](EXPERIMENTS.md#v04-con-lote-visual-y-cierre-del-bloque-de-desarrollo) y V03 acreditan inferencia visual efectiva.
3. **Completar un bloque de desarrollo.** Comprobar V01–V08, incluidos OSM y el [lote VLM con su propio permiso](EXPERIMENTS.md#permiso-del-lote-visual-tras-la-entrega-textual) cuando procedan, bajo una orden y sin autenticaciones por variante. Acreditar la [parada tras un veto o una pérdida del controlador](EXPERIMENTS.md#interrupción-entre-el-cierre-y-la-pausa), la reanudación sin duplicados y la [exportación por etapa](EXPERIMENTS.md#primeros-diez-candidatos-por-ronda-y-refinamiento) con datos de desarrollo. Conservar los fallos. Una apertura local o una simulación acredita únicamente su recorrido de software.
4. **Presupuestar con ejecución independiente.** Con siete variantes cerradas, la [estimación provisional](LATENCIA_Y_RESIDENCIA_1312.md#mediciones-de-desarrollo-en-pgx) es de 133,68 h y hasta 600 generaciones, o 41,96 h y hasta 150 con prefijos equivalentes, sin esperas por cuota. La [comparación de las salidas](EXPERIMENTS.md#comparación-de-los-cálculos-independientes) conserva diferencias de identidad en las entradas. Exigir permiso de origen, misma política, entradas y estados equivalentes y ranking verificado antes de compartir. Mantener OSM y VLM independientes.

<a id="prioridad-obligatoria-del-14-de-diciembre--estabilidad-interactiva"></a>

### Estabilidad interactiva en desarrollo

[En Chromium con v14](EXPERIMENTS.md#validación-de-personal-psi-v14-en-chromium) se completaron V05 hasta E3 con cuatro pares nativos, V01 y V02 sucesivas, recuperación, archivo y mapa. Las ocho variantes acumulan al menos dos entregas cada una entre las revisiones ordinarias. El usuario responde personalmente en 8080. Conservar la implementación común de interpretación, recuperación, diálogo y refinamiento. Reabrir solo por regresión o impedimento comprobado.

### Intervenciones pendientes para congelar

- **Autenticación personal.** El titular activó el relevo de estabilidad y la [ventana agrupada](PGX_ACTIVACION_OPERATIVA.md). Intervenir de nuevo solo si es imprescindible para conciliar o renovar un permiso. La autorización del sistema no acredita B-11. Sin API de pago, recargas ni créditos adicionales.
- **Perspectiva y cámara.** [Contraste de dos expedientes](INTERVENCIONES_ACREDITACION.md) con ratificación independiente y cruce reservado. Conservar las nueve valoraciones humanas y sus limitaciones. No repetirlas ni transferirlas a otros casos.
- **Calibración exterior.** Una corta, media y larga por región. Cámara trazable con incertidumbre ≤25 m, separación acreditada ≥100 m, fotos excluidas de la recuperación, procedencia verificable y GT en custodia. Las [alternativas digitales contrastadas](EXPERIMENTS.md#comparación-de-entradas-iniciales-y-cobertura-digital) no bastan. Se admiten originales digitales verificables o [una toma delegada de seis referencias](../fases/05_experimentos/Calibraciones/README.md#referencias-exteriores-sin-viaje-del-titular). No deducir la cámara de la posición del objeto.

### Criterios de DialogueVPR para las dos sesiones

Ratificar `centro-fachada-cupula` y `retiro-paso-arbolado` y revisar exclusiones antes de ejecutar sus V05 independientes en 8080. Mantener `dq-preselected-target-v2` en GB10, validación de novedad, referente y observabilidad, tres intercambios por escena, recuperación de la sesión y seis nuevos pares posteriores a respuesta. Separar preguntas generadas, selección controlada, respaldo, rechazo y abstención.

Tras 3/3 escenas y 9/9 intercambios, completar las nueve escenas adicionales del [protocolo](../fases/05_experimentos/DialogueVPR/PILOTO_HIBRIDO_GB10_PUNTO_4.md) hasta seis por región. Objetivo de 18 preguntas propias legítimas sobre 36 previstas, incluidos los bloqueos en el denominador. Centro-placa aporta dos. [El análisis retrospectivo](EXPERIMENTS.md#consumo-de-madrid-y-contabilidad-de-preguntas) se mantiene separado.

## Condiciones permanentes para PR 1 y congelación

### Organización física obligatoria por fase y componente

Mantener [un README de 21 apartados por componente](../fases/README.md) y el [registro de traslados](../fases/06_analisis_documentacion/Reproducibilidad/rutas.csv). Implementación en la fase 4 y evaluación en la 5. Documentar las rutas compartidas por su consumidor real. Conservar montajes activos y custodia hasta acreditar equivalencia y restauración. Entregar árbol, recuentos, espacio, consolidaciones, evidencias y dependencias pendientes [en la fase 6](../fases/06_analisis_documentacion/Reproducibilidad/README.md).

### Invariantes y límites de actuación

Solo exteriores. Mantener Qwen textual y CrossText2Loc congelados, galería de 1.671 ubicaciones, Top-50, Top-10 y los tres factores independientes. Preservar fidelidad literal, CLIP sin truncamiento silencioso, β = 0,1, λ = 0 y retorno conservador del VLM. Ante fallo de Qwen o CT2L guardar la última etapa válida y parar. Proteger MemoryGuard, PSI, StageLease, DQ56, AppArmor, supervisión y coexistencia. No usar GT para filtrar candidatos. [Condiciones completas de integración y regresión](https://github.com/gaxur/TFG-geolocalizacion-textual/blob/8d003930992a45e786189ef77864670faeb3ad70/docs/TFG_COMPLETION_ROADMAP.md#condiciones-permanentes-para-pr-1-y-congelación).

### Cohorte y lanzamiento posterior

Después de congelar e integrar, formar 50 expedientes exteriores independientes con la [distribución acordada](../fases/05_experimentos/Evaluacion_factorial/README.md#preparación-de-la-campaña-exterior) y semilla 20261129. Centro y Retiro aportan 25 cada uno, con 8 cortas, 9 medias y 8 largas por región. Fijar la dificultad antes de observar resultados. Sellar descripción, región, estrato, procedencia, identidad, fotos, cámara e incertidumbre. Separar GT y material del observador.

Validar ocho combinaciones únicas por cada literal, 400 filas y 200 con diálogo. Documentar una orden de lanzamiento y reanudación. **La campaña requiere autorización posterior.** Evaluar geográficamente solo tras sellar las salidas.

### Evaluación humana posterior a la campaña automática

Reservar un estudio independiente de **30 descripciones**, 15 de Madrid Centro y 15 de Madrid No Centro. Estudiar si la familiaridad con una zona reconocible influye en la capacidad de geolocalización humana. Definir después la delimitación de ambas zonas, la selección y participación, cómo medir la familiaridad, los tiempos, las métricas y el tratamiento de las respuestas. No identificar automáticamente Madrid No Centro con Retiro. Después del estudio, analizar los resultados y completar la memoria.

### Cierre del 17 de diciembre a las 01:25 CET

StageLease libre, tres actores terminados, cero procesos visibles del expediente, cero reservas y cero concesiones pendientes visibles. Las diez salidas quedan en custodia. Los cinco servicios de Atlas estaban activos sin ajustes de sesión. El frontend en 8080, su comprobación de salud y las dos de la API respondieron con HTTP 200. Sigue pendiente la validación privada del [relevo de V05](PGX_ACTIVACION_OPERATIVA.md#relevo-administrativo-del-17-a-las-06-horas). La comprobación sin despacho no abre la ventana.

El [primer intercambio](EXPERIMENTS.md#abstención-de-q1-y-comparación-de-e0-con-e1) dio una abstención, una generación y dos entregas de Q1. Saldo primario del 70 % a las 00:56:49 CET. [Veto en Q2](EXPERIMENTS.md#conciliación-de-las-dos-entregas-de-q1-y-del-veto-de-q2) y [duraciones](EXPERIMENTS.md#duración-del-prefijo-de-v05-y-rotación-de-presupuesto). La campaña oficial permanece sin iniciar.

### Respaldo del 17 a las 01:55 CET

[Commit verificado](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/7fba09f04028b84c3db77eda3746294dc5072078) con 2.312 rutas públicas. Los dos últimos lotes, [24 programas](EXPERIMENTS.md#programas-con-pruebas-como-únicos-consumidores) y [otros 14](EXPERIMENTS.md#pruebas-de-diálogo-sin-el-expediente-visual-privado), elevan el total a **853 traslados** y dejan 900 entradas generales. [Historial de respaldos](../fases/06_analisis_documentacion/Reproducibilidad/README.md#copias-públicas-previas-a-la-campaña) y [verificación de la copia pública](EXPERIMENTS.md#restauración-y-respaldo-de-la-pausa-del-controlador). El recuento de `.runtime` del 16 de diciembre dio [364.378 entradas visibles](EXPERIMENTS.md#archivo-de-programas-históricos-de-dialoguevpr).

Desde la última publicación se trasladaron [18 módulos del paquete común](EXPERIMENTS.md#módulos-de-fase-con-consumidores-localizados). [Otros diez](EXPERIMENTS.md#recuperación-del-segundo-turno-sin-sesión-privada) dejan 872 entradas en las seis carpetas generales.

### Intervención del 17 por la mañana

A las 09:18 se retiró una sesión sin emisión por un inventario de Qwen desactualizado. A las 09:23 se activó un [perfil con monitor compartido](PGX_ACTIVACION_OPERATIVA.md#vigencia-de-las-autorizaciones-del-día-17). El lote privado de dos perspectivas y seis calibraciones conserva 18 huellas correctas y no hay devolución nueva en el directorio de custodia. El [respaldo anterior](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/7fba09f04028b84c3db77eda3746294dc5072078) conserva el commit de las 01:25 como antecesor.

A las 11:09, [V06](EXPERIMENTS.md#v06-con-osm-y-tres-entregas-recuperadas) cerró con 21 liberaciones y el bloque quedó sin reserva antes del relevo. Se verificó el [respaldo de 1.024 traslados](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/b85279d6d3465c1f7d049861d09eb46f98f30bad). La [regresión ampliada](EXPERIMENTS.md#regresión-ampliada-tras-el-cierre-de-v06) incorpora ocho módulos tras los dieciséis traslados siguientes.

### Cierre del 17 por la mañana

A las 12:11 CET finalizó la orden que encadenó V08 y V04. Se comprobaron los [cierres y la restauración de los servicios](EXPERIMENTS.md#regresión-y-restauración-del-servicio-tras-siete-variantes). StageLease libre, cinco servicios activos, las cuatro comprobaciones de 8080 correctas y saldo primario del 63 %. La [corrección del plazo visual](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/82010fb08785dfb89b3b44488ffda4fa9221e37d) figura en el respaldo. Se verificaron los ocho avances desde el corte de las 01:55. El último commit de cierre se identifica mediante la rama de respaldo.

V07 fue aplazada por falta de margen. Conservar el último estado válido y pedir autorización para la siguiente ventana. No repetir órdenes de la mañana. El piloto continúa en 1/3 y la calibración en 0/6. Sigue pendiente la [devolución de custodia](INTERVENCIONES_ACREDITACION.md). El material oficial permanece sin formar y la evaluación humana posterior aún no se ha iniciado.

## Cómo consultar los hitos históricos

[Registro de experimentos](EXPERIMENTS.md) · [Decisiones](DECISIONS.md) · [Hoja de ruta íntegra hasta las 20:42](https://github.com/gaxur/TFG-geolocalizacion-textual/blob/8d003930992a45e786189ef77864670faeb3ad70/docs/TFG_COMPLETION_ROADMAP.md) · [Respaldo verificado del 17 de diciembre](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/a00c096f8a56896c55152f046d90c54788f8e367).

<a id="2026-12-13--disponibilidad-física-de-dq-y-paso-a-acreditación"></a>
[Control físico de DQ y traspaso a acreditación](https://github.com/gaxur/TFG-geolocalizacion-textual/blob/8d003930992a45e786189ef77864670faeb3ad70/docs/TFG_COMPLETION_ROADMAP.md#2026-12-13--disponibilidad-física-de-dq-y-paso-a-acreditación). El índice histórico mantiene los enlaces usados por los componentes.

<details>
<summary>Índice de evidencias anteriores al 13 de diciembre</summary>

El corte íntegro anterior (evidencia local) conserva las instrucciones, experimentos negativos, decisiones y referencias literales. Verificar el índice de huellas (evidencia local). Desde la raíz, elegir el intervalo de líneas de la tabla. Para la ejecución actual prevalece el orden vigente al inicio de esta hoja.

```bash
tar -xOzf .runtime/contraste-1312/delta.tgz docs/TFG_COMPLETION_ROADMAP.md | sed -n '14425,14464p'
```

| Hito en la versión íntegra | Líneas |
|---|---:|
| <a id="punto-4--estabilización-de-dialoguevpr-en-8080"></a>Punto 4 · Estabilización de DialogueVPR en 8080 | 445–839 |
| <a id="auditoría-de-pr-1-y-cotejo-de-atlas-del-9-de-diciembre"></a>Auditoría de PR 1 y cotejo de Atlas del 9 de diciembre | 1469–2039 |
| <a id="continuación-del-6-de-diciembre-de-2026-hasta-las-2100-cet"></a>Continuación del 6 de diciembre de 2026 hasta las 21:00 CET | 2781–2899 |
| <a id="reanudación-tras-el-segundo-turno-del-6-de-diciembre"></a>Reanudación tras el segundo turno del 6 de diciembre | 2883–2899 |
| <a id="continuación-del-6-de-diciembre-de-2026-hasta-las-1800-cet"></a>Continuación del 6 de diciembre de 2026 hasta las 18:00 CET | 2900–3110 |
| <a id="cierre-autónomo-hasta-las-2100-cet-del-4-de-diciembre-de-2026"></a>Cierre autónomo hasta las 21:00 CET del 4 de diciembre de 2026 | 3840–4151 |
| <a id="bloque-anterior-del-4-de-diciembre"></a>Bloque anterior del 4 de diciembre | 4112–4151 |
| <a id="plan-vigente-de-cierre--30-de-noviembre-de-2026"></a>Plan vigente de cierre — 30 de noviembre de 2026 | 4349–4966 |
| <a id="configuración-definitiva-de-la-reserva-y-orden-de-cierre"></a>Configuración definitiva de la reserva y orden de cierre | 5069–5098 |
| <a id="secuencia-acordada-para-la-integración-y-evaluación-final"></a>Secuencia acordada para la integración y evaluación final | 5148–5283 |
| <a id="fase-a--estabilización-operativa-en-gb10"></a>Fase A — Estabilización operativa en GB10 | 5201–5223 |
| <a id="interfaces-para-el-factorial-definitivo"></a>Interfaces para el factorial definitivo | 5426–5460 |
| <a id="2026-11-26--cierre-funcional-real-de-dialoguevpr-e0e3"></a>2026-11-26 — Cierre funcional real de DialogueVPR E0–E3 | 7373–7387 |
| <a id="materialización-y-cobertura-de-centro-y-retiro"></a>Materialización y cobertura de Centro y Retiro | 8237–8257 |
| <a id="fase-oficial-2--retirada-de-temporales-carto"></a>Fase oficial 2 · Retirada de temporales Carto | 8673–8699 |
| <a id="fase-oficial-4--línea-base-observada-y-presupuesto-visual-provisional"></a>Fase oficial 4 · Línea base observada y presupuesto visual provisional | 8747–8797 |
| <a id="fase-oficial-4--vocabulario-f53-y-fuentes-independientes"></a>Fase oficial 4 · Vocabulario F5.3 y fuentes independientes | 8879–8912 |
| <a id="2026-11-29--consolidación-de-osm-vlm-y-traza-de-dialoguevpr"></a>2026-11-29 — Consolidación de OSM, VLM y traza de DialogueVPR | 8963–9053 |
| <a id="2026-11-29--piloto-visual-por-tramos-de-fase-5"></a>2026-11-29 — Piloto visual por tramos de Fase 5 | 9119–9247 |
| <a id="estado-de-calibración-y-condiciones-de-congelación"></a>Estado de calibración y condiciones de congelación | 9225–9247 |
| <a id="2026-11-29--worker-visual-conjunto-y-preparación-de-fase-5"></a>2026-11-29 — Worker visual conjunto y preparación de Fase 5 | 9326–9362 |
| <a id="b-11--ficha-del-entorno-cuda-alternativo"></a>B-11 — Ficha del entorno CUDA alternativo | 9388–9412 |
| <a id="2026-11-29--optimización-y-presupuesto-de-rendimiento-en-gb10"></a>2026-11-29 — Optimización y presupuesto de rendimiento en GB10 | 9441–9468 |
| <a id="2026-11-29--ats-en-gb10-y-decisión-de-b-11"></a>2026-11-29 — ATS en GB10 y decisión de B-11 | 9532–9584 |
| <a id="2026-11-30--validación-de-la-pregunta-de-señalización"></a>2026-11-30 — Validación de la pregunta de señalización | 9978–10004 |
| <a id="auditoría-documental-obligatoria-antes-de-la-campaña"></a>Auditoría documental obligatoria antes de la campaña | 10005–10026 |
| <a id="2026-12-03--primera-acreditación-híbrida-de-tres-escenas"></a>2026-12-03 — Primera acreditación híbrida de tres escenas | 12883–12951 |
| <a id="2026-12-03--recuperación-de-los-tres-e0-y-control-de-dialoguevpr"></a>2026-12-03 — Recuperación de los tres E0 y control de DialogueVPR | 12952–13003 |
| <a id="2026-12-03--q1-admitida-adquisición-mapillary-y-top-10-alternativo"></a>2026-12-03 — Q1 admitida, adquisición Mapillary y Top-10 alternativo | 13004–13063 |
| <a id="2026-12-03--recuperación-de-la-instancia-privada-y-validación-autónoma"></a>2026-12-03 — Recuperación de la instancia privada y validación autónoma | 13225–13697 |
| <a id="2026-12-04--acreditación-desde-checkpoints-y-perfil-cpu"></a>2026-12-04 — Acreditación desde checkpoints y perfil CPU | 13698–13859 |
| <a id="acreditación-exterior-tras-el-segundo-corte"></a>Acreditación exterior tras el segundo corte | 14549–14584 |
| <a id="continuidad-de-e1-y-del-observador"></a>Continuidad de E1 y del observador | 14585–14597 |
| <a id="camino-mínimo-a-la-evaluación"></a>Camino mínimo a la evaluación | 14598–14641 |
| <a id="medición-de-ct2l-y-decisión-de-latencia"></a>Medición de CT2L y decisión de latencia | 14636–14641 |

</details>
