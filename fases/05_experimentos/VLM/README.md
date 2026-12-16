# Experimentos de verificación visual

## 1. Objetivo

Determinar si la evidencia visual reordena correctamente los candidatos de la reserva y en qué condiciones deja de ser informativa.

## 2. Funcionalidad

Contrastar la calidad de las vistas, la validez de la respuesta y el efecto final sobre la lista. Cada uno de estos fallos requiere un diagnóstico diferente.

## 3. Modelo, versión y procedencia

La serie histórica de Qwen3-VL-2B y la configuración [operativa de VLM](../../04_integracion_ia/Refinamiento/VLM/README.md) tienen identidades y condiciones de inferencia propias.

## 4. Características técnicas

Vincular cada vista con el candidato, la imagen y la afirmación que se contrasta. La orientación y las oclusiones condicionan qué puede juzgarse.

## 5. Arquitectura

<a id="docs-phase_vlm_integration_stage1"></a>

<a id="docs-phase_vlm_integration_stage1-integración-funcional-vlm-posterior-a-crosstext2loc-etapa-1"></a>

### Integración funcional VLM posterior a CrossText2Loc: etapa 1

<a id="docs-phase_vlm_integration_stage1-arquitectura-implementada"></a>

#### Arquitectura implementada

El ejecutor genérico `run_visual_fixture_v4.py` consume una fixture sin GT con:

- ranking CrossText2Loc congelado;
- IDs, centros, cosenos y rango base;
- claims revisados;
- manifest de assets y asociaciones Mapillary;
- modelo elegido explícitamente (`qwen3-vl-2b` o `qwen3-vl-8b`).

El request VLM contiene solo claim e imagen. No contiene rango, score,
coordenadas, query ID o GT. Los fallos quedan separados. Las relaciones sin
orientación comparable se abstienen por política. La agregación deduplica por
secuencia y el reranking es otro artefacto, desactivado por defecto.

<a id="docs-phase_vlm_integration_stage1-h11-prueba-funcional"></a>

#### H11: prueba funcional

Configuración:

- 10 candidatos CT2L `es_original`, galería 50 m;
- 44 assets únicos y 48 asociaciones;
- 12 claims aprobados;
- 576 pares por modelo;
- 144 abstenciones de orientación y 432 llamadas VLM reales.

| Resultado | 2B | 8B |
|---|---:|---:|
| Jobs | 576 | 576 |
| Outputs inválidos | 0 | 0 |
| `supported` | 248 | 268 |
| `contradicted` | 0 | 0 |
| `unverifiable` | 328 | 308 |
| Carga | 24,42 s | 97,88 s |
| Ejecución | 197,24 s | 595,27 s |
| Pico CUDA asignado | 4,63 GB | 18,08 GB |
| Pico RSS | 5,23 GB | 18,51 GB |

Con reranking desactivado, ambos artefactos conservan exactamente los diez IDs,
orden, cosenos y rangos originales. No se abrió GT ni se evaluó distancia H11.
La evidencia positiva agregada difiere entre modelos en tres candidatos, pero no
puede interpretarse como mejora sin anotación humana H11 y lambdas congelados.
La evidencia negativa es cero para ambos.

<a id="docs-phase_vlm_integration_stage1-prueba-multiconsulta"></a>

#### Prueba multiconsulta

Se prepararon fixtures técnicas H18 y H22 desde rankings reales, sin GT. Esto
detectó y corrigió una dependencia de idioma: el ranking puede usar
`en_cartographic`, mientras los claims se compilan desde `es_original`. H18/H22
conservan 10 candidatos, cobertura completa a 100 m y producen 11/10 claims.
No se ejecutó VLM porque faltan claims revisados y manifests autorizados por
consulta.

<a id="docs-phase_vlm_integration_stage1-nuevo-conjunto-humano"></a>

#### Nuevo conjunto humano

Se preparó:

```text
results/generated/mapillary/visual-reranking-expanded-v1/annotations.html
```

Incluye H18, H22, H23 y H25, 24 claims, 12 imágenes existentes y 72 pares. No se
usaron predicciones VLM ni GT para seleccionar. Es ampliación de development, no
test independiente, porque las consultas e imágenes ya se inspeccionaron en
fases anteriores.

<a id="docs-phase_vlm_integration_stage1-diseño-estadístico-y-parada"></a>

#### Diseño estadístico y parada

Las unidades claim-imagen no son independientes: comparten consulta, candidato,
secuencia e imagen. Se informarán:

- intervalos Wilson para proporciones;
- McNemar exacto sobre pares 2B/8B;
- bootstrap emparejado por consulta;
- métricas por clase y consulta;
- resultados de una imagen frente a agregación multiimagen.

Para una comparación confirmatoria se necesita un conjunto no usado para prompts
o políticas, con varias consultas y suficientes ejemplos por clase. Como objetivo
operativo inicial, al menos 30 contradicciones inequívocas, 30 soportes y 30
abstenciones distribuidos en ≥10 consultas; no garantiza potencia universal, pero
evita concluir con las dos contradicciones actuales. Si el intervalo agrupado de
la diferencia 8B−2B incluye mejoras y empeoramientos materialmente relevantes,
la conclusión será evidencia insuficiente, no equivalencia.

Criterios de parada:

1. detener un modelo por fallos contractuales sistemáticos o recursos inviables;
2. no ampliar si ambos producen decisiones idénticas y el intervalo agrupado no
   puede estrecharse con los datos accesibles;
3. no habilitar descarte sin recall/precision de contradicción evaluables;
4. no habilitar reranking positivo hasta congelar pesos en development y medir
   consultas distintas;
5. conservar CT2L si el ranking no mejora o introduce regresiones.

<a id="docs-phase_vlm_integration_stage1-estado"></a>

#### Estado

La integración técnica está operativa offline. Reranking real, descarte,
sustitución y MVP siguen desactivados. H11 es prueba funcional de desarrollo, no
resultado geográfico. La próxima dependencia es anotación humana ampliada.

Los resultados ejecutados se documentan en
[PHASE_VLM_INTEGRATION_STAGE1_RESULTS.md](#docs-phase_vlm_integration_stage1_results).

## 6. Fundamentos

Una vista que no muestra el referente no permite deducir su ausencia en el entorno. Registrar por separado neutralidad y contradicción.

## 7. Algoritmos y fórmulas

Medir el acuerdo sobre el universo anotado y comparar el puesto de cada candidato antes y después. Revisar por separado las filas sin imagen elegible y las salidas inválidas.

## 8. Implementación del TFG

La fase 4 define el verificador. Los [análisis de fase 5](Analisis/) conservan comparación, anotación y sensibilidad por serie.

## 9. Entradas y salidas

El lote vincula fotografías autorizadas con evidencias aplicables. La salida conserva decisiones por vista y el orden propuesto, junto con la procedencia de la puntuación.

## 10. Integración

En V03 y V07 el orden de entrada procede directamente de CT2L. En V04 y V08 hay que conservar también el orden tras OSM para aislar el efecto visual.

## 11. Configuración

Fijar política de selección, límites del lote, revisión del modelo, preprocesamiento y criterio de neutralidad.

## 12. Dependencias

El acceso a las imágenes depende de sus permisos y exclusiones. Conservar el identificador de selección permite auditar una vista sin redistribuirla.

## 13. Dispositivo y justificación

Las comprobaciones de elegibilidad se ejecutan sin cargar el modelo. El perfil del lote protegido especifica el dispositivo y la liberación que requiere la inferencia.

## 14. Optimizaciones

Agrupar vistas solo cuando se mantengan la correspondencia por imagen y los límites de recursos. Diferenciar el número de lotes y el de candidatos evaluados.

## 15. Problemas encontrados

### Historia de evaluación de calidad visual Mapillary

D102 comprobó en CPU la compatibilidad de LMFE con Transformers. D114 midió calidad técnica y D115 separó relevancia y representatividad semántica. Una imagen nítida podía carecer de evidencia del candidato. La revisión de D102 seguía pendiente de autorización GPU y fuera del prototipo D098 en ese corte.

Serie íntegra en el [archivo de referencia](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas), ruta `fases/05_experimentos/VLM/Calidad_de_vistas/README.md`.

## 16. Soluciones

Contrastar la respuesta con lo que la vista permite afirmar y conservar los casos de sobreafirmación, contradicción injustificada y falta de cobertura.

## 17. Experimentos

<a id="docs-phase_vlm_expanded_evaluation_and_reranking"></a>

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-evaluación-ampliada-vlm-y-sensibilidad-de-reranking-h11"></a>

### Evaluación ampliada VLM y sensibilidad de reranking H11

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-procedencia"></a>

#### Procedencia

El conjunto ampliado contiene H18, H22, H23 y H25, 72 pares, 24 claims y 12
imágenes. Codex local generó propuestas `AI-proposed`; el titular revisó las 72 filas.
Los veredictos humanos coinciden 72/72 con las propuestas AI, aunque 19 textos de
evidencia/razón fueron modificados. Por ello se trata como referencia humana
asistida de development, no anotación independiente ciega. Hay mojibake en 19
explicaciones, pero no afecta IDs o clases.

Distribución: 17 `supported`, 4 `contradicted`, 51 `unverifiable`.

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-resultados-2b8b"></a>

#### Resultados 2B/8B

| Métrica | 2B | 8B |
|---|---:|---:|
| Outputs válidos | 72/72 | 72/72 |
| Accuracy | 0,750 | 0,833 |
| Macro-F1 | 0,477 | 0,810 |
| Falsos soportes | 9 | 8 |
| Falsas contradicciones | 0 | 0 |
| Recall contradicción | 0/4 | 3/4 |
| Precision contradicción | no definida | 1,000 |
| Abstenciones correctas | 43 | 44 |
| Abstenciones incorrectas | 9 | 4 |
| Latencia decisión media | 0,467 s | 1,379 s |
| Pico CUDA asignado | 4,46 GB | 17,83 GB |
| Pico RSS | 5,23 GB | 18,51 GB |

Matriz 2B:

| Humana | soporte | contradicción | abstención |
|---|---:|---:|---:|
| soporte | 11 | 0 | 6 |
| contradicción | 1 | 0 | 3 |
| abstención | 8 | 0 | 43 |

Matriz 8B:

| Humana | soporte | contradicción | abstención |
|---|---:|---:|---:|
| soporte | 13 | 0 | 4 |
| contradicción | 1 | 3 | 0 |
| abstención | 7 | 0 | 44 |

Por categoría: ambos 3/3 en relaciones egocéntricas por política; 8B mejora en
objetos (28/33 frente a 24/33), atributos (17/24 frente a 16/24) y texto visible
(6/6 frente a 5/6). Los seis casos de texto visible son humanos `unverifiable`,
por lo que no evalúan OCR positivo.

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-incertidumbre-emparejada"></a>

#### Incertidumbre emparejada

El 8B acierta 60/72 y 2B 54/72. La tabla emparejada de corrección es: 51 ambos
correctos, 3 solo 2B, 9 solo 8B y 9 ambos incorrectos. Hay 12 discordancias.
McNemar exacto bilateral: `p=0,146`. Bootstrap emparejado por consulta
para diferencia 8B−2B: `+0,083`, IC percentil 95 % `[+0,028; +0,139]`, con solo
cuatro grupos.

El resultado sugiere una ventaja 8B en esta referencia asistida, especialmente
contradicciones, pero no es confirmatorio: pocas consultas, cuatro
contradicciones, dependencia intra-consulta y conjunto de development. No prueba
generalización ni seguridad para descarte.

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-sensibilidad-h11-de-reranking-positivo"></a>

#### Sensibilidad H11 de reranking positivo

Se conservaron todos los resultados para lambdas predeclarados
`[0, 0.05, 0.10, 0.20]`, con `lambda_neg=0`, para ambos modelos. No se selecciona
el mejor lambda.

- 2B: ningún cambio de orden para los cuatro lambdas.
- 8B: ningún cambio hasta 0,10; con 0,20 solo permuta rangos 9/10.
- Top-1 permanece a 415,48 m.
- El candidato más próximo permanece en rango 3 a 237,26 m.
- GeoRecall@1/@5/@10 a 50 m permanecen falsos.
- GeoRecall@10 es invariante por conjunto; H11 es irrecuperable a 50 m mediante
  reranking de esos diez candidatos.

Esto no demuestra que el VLM no pueda ayudar en otras consultas. Demuestra que
la evidencia positiva agregada no supera los márgenes CT2L relevantes en H11 y
que el Top-10 no contiene solución a 50 m.

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-descarte-sustitución-y-top-n"></a>

#### Descarte, sustitución y Top-N

No se ejecutan. El 8B tiene solo cuatro contradicciones humanas de referencia y
un falso soporte precisamente sobre una contradicción; no hay validación de falso
descarte suficiente. Además, no existe una reserva Top-50/Top-100 congelada por
consulta, fotografías/claims para esa reserva ni política calibrada. Simular su
impacto sería inventar resultados.

<a id="docs-phase_vlm_expanded_evaluation_and_reranking-decisión-provisional"></a>

#### Decisión provisional

- 2B sigue siendo default por coste para desarrollo y reranking positivo.
- 8B muestra señal de mayor calidad en el conjunto ampliado, pero requiere
  validación independiente antes de adoptarse.
- Ningún modelo se habilita para descarte/MVP.
- No se activa reranking real: faltan lambdas calibrados en consultas con Top-10
  visual completo y una evaluación distinta.

### Antecedentes de D004 y evaluación de anotaciones

La propuesta exploratoria D004 usaba una galería de 50 m y bloques de 150 m. De 0,753 km² quedaban aproximadamente 0,415 km² tras las exclusiones de 75 m en torno a las 29 referencias históricas. Se estudió la división de doce casos de desarrollo y veinticuatro reservados. La promoción Top-100 se comprobó con datos sintéticos. No se habilitó el descarte de candidatos ni se cambió la ruta HTTP. Para la serie vigente se conserva la reserva dinámica Top-50 y el respaldo exacto del VLM.

El paquete de anotación visual local separaba la propuesta automática y la revisión humana. Solo puede salir por un canal autorizado con la licencia y privacidad verificadas, sin credenciales, GT ni claves de evaluación. En la devolución se cotejan los identificadores, las huellas, la integridad del lote y la independencia de la revisión. El evaluador geográfico permanece separado hasta sellar las salidas. Se conserva el [texto de anotación consumido por el preparador](../Evaluacion_humana/CODEX_LOCAL_VISUAL_ANNOTATION_PROMPT.md).

## 18. Resultados positivos y negativos

### Criterio de interpretación · desarrollo exterior

La serie inicial de Qwen3-VL-2B produjo 19 JSON válidos en 24 casos, con 14 acuerdos exactos con el proxy estricto. Hubo 11 sobreafirmaciones y 11 contradicciones injustificadas, categorías que pueden coexistir. Los ensayos H11, H16–H23 y H26–H37 aislaron calidad de vista, adquisición adaptativa, corrección de afirmaciones, múltiples imágenes y reutilización. Comparar un selector exige mantener las consultas y la oportunidad de observación emparejadas. El proxy y los experimentos de 2B no acreditan el verificador vigente de 8B.

En el desarrollo actual se compara la salida con el orden exacto de entrada y se registran admisión, evidencia, rechazo y neutralidad. Los contrastes V03/V07 aíslan la rama visual y V04/V08 incluyen el orden previo OSM. [Herramientas de análisis](Analisis/) · [Calidad de las vistas](README.md).

[Implementación y reproducción](../../04_integracion_ia/Refinamiento/VLM/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

<a id="docs-phase_vlm_integration_stage1_results"></a>

<a id="docs-phase_vlm_integration_stage1_results-resultados-de-integración-vlm-posterior-a-crosstext2loc"></a>

### Resultados de integración VLM posterior a CrossText2Loc

<a id="docs-phase_vlm_integration_stage1_results-integración-funcional"></a>

#### Integración funcional

`scripts/run_visual_fixture_v4.py` consume ranking CrossText2Loc congelado,
claims revisados, assets/asociaciones Mapillary y una configuración explícita
2B/8B. El request VLM no contiene query ID, rango, coseno, coordenadas o GT. Los
errores técnicos son estados separados; agregación y reranking son procesos
posteriores.

La preparación multiconsulta separa idioma de retrieval y claims: conserva
`en_cartographic` para CrossText2Loc y compila claims desde `es_original`. H18 y
H22 se materializaron con diez candidatos, cobertura completa y 11/10 claims,
sin ejecutar VLM ni abrir referencias.

<a id="docs-phase_vlm_integration_stage1_results-h11-con-pipeline-real"></a>

#### H11 con pipeline real

H11 se ejecutó como prueba funcional sin GT: diez candidatos, 48 asociaciones,
44 assets, 12 claims, 576 jobs por modelo, 144 abstenciones de orientación y 432
llamadas reales.

| Medida | 2B | 8B |
|---|---:|---:|
| Outputs inválidos | 0 | 0 |
| `supported` | 248 | 268 |
| `contradicted` | 0 | 0 |
| `unverifiable` | 328 | 308 |
| Carga | 24,42 s | 97,88 s |
| Ejecución | 197,24 s | 595,27 s |
| Pico CUDA asignado | 4,63 GB | 18,08 GB |
| Pico RSS | 5,23 GB | 18,51 GB |

Con reranking desactivado, ambos conservan exactamente IDs, orden, rangos y
cosenos. Las coordenadas baseline no se alteran. Ningún modelo produce evidencia
negativa. Sin anotación humana H11 y lambdas congelados en otras consultas, las
diferencias positivas no demuestran mejora. No se abrió GT ni se activó
reranking.

<a id="docs-phase_vlm_integration_stage1_results-comparación-completa-2b8b-sobre-60-pares-humanos"></a>

#### Comparación completa 2B/8B sobre 60 pares humanos

| Métrica | 2B | 8B |
|---|---:|---:|
| Accuracy | 0,850 | 0,867 |
| Macro-F1 | 0,557 | 0,570 |
| Falsos soportes | 6 | 5 |
| Falsas contradicciones | 0 | 0 |
| Abstenciones correctas | 39 | 40 |
| Abstenciones incorrectas | 3 | 3 |
| Recall contradicción | 0/2 | 0/2 |
| Outputs válidos | 60/60 | 60/60 |

La diferencia es un caso. Hubo nueve pares discordantes: cuatro favorables al 2B
y cinco al 8B. McNemar exacto bilateral: `p=1,0`. El bootstrap emparejado por
consulta de la diferencia 8B−2B fue `[-0,133; 0,167]`, con cuatro consultas. No
demuestra superioridad ni equivalencia.

Ambos obtuvieron 31/36 en objetos y 3/3 abstenciones egocéntricas. En atributos,
8B obtuvo 18/21 y 2B 17/21. No hay OCR y solo dos contradicciones, por lo que esas
capacidades no están suficientemente evaluadas.

<a id="docs-phase_vlm_integration_stage1_results-evaluación-multiimagen"></a>

#### Evaluación multiimagen

La infraestructura deduplica secuencias y agrega vistas. H11 demuestra que
produce puntuaciones por candidato, pero no existe referencia humana agregada
para afirmar que varias imágenes mejoran frente a una. Esa comparación debe
esperar nuevas anotaciones y agrupar por consulta/candidato.

<a id="docs-phase_vlm_integration_stage1_results-conjunto-humano-ampliado-pendiente"></a>

#### Conjunto humano ampliado pendiente

Formulario:

```text
http://127.0.0.1:8765/results/generated/mapillary/visual-reranking-expanded-v1/annotations.html
```

Contiene 72 pares, 24 claims, 12 imágenes y H18/H22/H23/H25. Reutiliza imágenes
existentes; no usa predicciones VLM ni GT. Debe anotarse antes de ejecutar ambos
modelos. Es development ampliado, no test final independiente.

<a id="docs-phase_vlm_integration_stage1_results-incertidumbre-y-parada"></a>

#### Incertidumbre y parada

Los 60 pares actuales pertenecen a cuatro consultas usadas para diseñar el
contrato. La diferencia 2B/8B es menor que la incertidumbre agrupada y ninguno
detecta contradicciones. No se declara ganador definitivo por calidad. El 2B
mantiene ventaja de coste y es el default de desarrollo.

Se detiene la expansión GPU hasta recibir las 72 anotaciones. No se activa
reranking: elegir lambdas con H11/GT o con el mismo conjunto del prompt invalidaría
la evaluación.

La evaluación ampliada y la sensibilidad H11 posteriores se documentan en
[PHASE_VLM_EXPANDED_EVALUATION_AND_RERANKING.md](#docs-phase_vlm_expanded_evaluation_and_reranking).

## 19. Limitaciones

Los acuerdos con un criterio auxiliar no acreditan precisión geográfica. Las categorías de error pueden coexistir en un mismo caso.

## 20. Ejecución y reproducción

Recuperar el ranking de entrada y las decisiones por vista de la misma serie. Reconstruir el orden final, comprobar que no aparecen identificadores nuevos y comparar con la salida sellada.

Los [programas históricos de este componente](scripts) se invocan desde la raíz. Para consultar los parámetros de [`extract_h26_h37_selection.py`](scripts/extract_h26_h37_selection.py) ejecutar `python -B -m fases.05_experimentos.VLM.scripts.extract_h26_h37_selection --help`. El [índice de movimientos](../../06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva las rutas de las revisiones anteriores.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 25 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-final-visual-v4-h11-one-shot"></a>Smoke supervisado H11: CrossText2Loc congelado → VLM → Top-10 · `FINAL_VISUAL_V4_H11_ONE_SHOT.md` · `554cd82662aa`
- <a id="hist-h16-h23-human-review-and-photo-viewer"></a>Revisión humana y visor H16/H23 Top-50 · `H16_H23_HUMAN_REVIEW_AND_PHOTO_VIEWER.md` · `658dff529ad2`
- <a id="hist-h16-h23-reranking-causal-diagnosis"></a>Diagnóstico causal del reranking visual H16–H23 · `H16_H23_RERANKING_CAUSAL_DIAGNOSIS.md` · `bbfcf7a08caa`
- <a id="hist-h16-h23-selector-execution-authorization"></a>Revisión de autorización para la comparación A/B · `H16_H23_SELECTOR_EXECUTION_AUTHORIZATION.md` · `9845132a4f81`
- <a id="hist-h16-h23-selector-final-technical-validation"></a>Cierre técnico A/B H16/H23 · `H16_H23_SELECTOR_FINAL_TECHNICAL_VALIDATION.md` · `79319f4a1a2a`
- <a id="hist-h26-h37-vlm-improvement-diagnosis"></a>Diagnóstico para mejorar Qwen3-VL-8B tras H26–H37 · `H26_H37_VLM_IMPROVEMENT_DIAGNOSIS.md` · `2cb85d223d32`
- <a id="hist-next-multimodal-validation-plan"></a>Validación del quality gate y estrategia multimodal posterior · `NEXT_MULTIMODAL_VALIDATION_PLAN.md` · `8ea0332f2f3b`
- <a id="hist-phase-h01-h25-vlm-geographic-evaluation"></a>Evaluación geográfica VLM H01-H25 con artefactos existentes · `PHASE_H01_H25_VLM_GEOGRAPHIC_EVALUATION.md` · `0b2b751d49ae`
- <a id="hist-phase-h11-atomic-visual-experiment"></a>Preparación del experimento visual atómico H11 · `PHASE_H11_ATOMIC_VISUAL_EXPERIMENT.md` · `a69243c747ac`
- <a id="hist-phase-h11-h25-evaluation"></a>Evaluación independiente H11–H25 · `PHASE_H11_H25_EVALUATION.md` · `003ebc8569f5`
- <a id="hist-phase-h16-h23-adaptive-acquisition"></a>Auditoría de distancias y adquisición visual adaptativa · `PHASE_H16_H23_ADAPTIVE_ACQUISITION.md` · `cfcdf406abbc`
- <a id="hist-phase-h16-h23-claims-v2-correction"></a>Corrección versionada de claims y variante H16/H23 v2 · `PHASE_H16_H23_CLAIMS_V2_CORRECTION.md` · `2ccdf67c418a`
- <a id="hist-phase-h16-h23-multicandidate-promotion"></a>Experimento multicandidato H16/H23 · `PHASE_H16_H23_MULTICANDIDATE_PROMOTION.md` · `f2f4af6ae3a9`
- <a id="hist-phase-h16-h23-selector-paired-manifests"></a>Manifests pareados de selección visual H16/H23 · `PHASE_H16_H23_SELECTOR_PAIRED_MANIFESTS.md` · `eefbf3f85db1`
- <a id="hist-phase-h16-h23-selector-reuse-comparison"></a>Comparación de selectores y reutilización de evidencia H16/H23 · `PHASE_H16_H23_SELECTOR_REUSE_COMPARISON.md` · `238fde59fce9`
- <a id="hist-phase-h16-h23-symmetric-and-multisource"></a>Reranking simétrico y cobertura multifuente H16/H23 · `PHASE_H16_H23_SYMMETRIC_AND_MULTISOURCE.md` · `79c6844451b7`
- <a id="hist-phase-h16-h23-v2-partial-evaluation"></a>Evaluación parcial H16/H23 v2 y runner reanudable · `PHASE_H16_H23_V2_PARTIAL_EVALUATION.md` · `d546b6a3e992`
- <a id="hist-phase-independent-vlm-and-top100-preparation"></a>Preparación de validación independiente y reserva Top-100 · `PHASE_INDEPENDENT_VLM_AND_TOP100_PREPARATION.md` · `4b78129bcab8`
- <a id="hist-phase-qwen3-vl-2b-conservative-evaluation"></a>Evaluación conservadora de Qwen3-VL-2B · `PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md` · `9ad6d549e56e`
- <a id="hist-phase-qwen3-vl-2b-recovery-and-8b-plan"></a>Recuperación de Qwen3-VL-2B y plan controlado para 8B · `PHASE_QWEN3_VL_2B_RECOVERY_AND_8B_PLAN.md` · `b0576c85d0da`
- <a id="hist-phase-qwen3-vl-8b-diagnostic"></a>Diagnóstico controlado Qwen3-VL-8B frente a 2B · `PHASE_QWEN3_VL_8B_DIAGNOSTIC.md` · `dc738c3ef363`
- <a id="hist-phase-visual-atomic-validation-results"></a>Validación atómica de Qwen3-VL-2B frente a anotaciones humanas · `PHASE_VISUAL_ATOMIC_VALIDATION_RESULTS.md` · `947999abc0a9`
- <a id="hist-phase-visual-multiimage-reranking-implementation"></a>Implementación experimental de verificación multiimagen y reranking · `PHASE_VISUAL_MULTIIMAGE_RERANKING_IMPLEMENTATION.md` · `82aca115046e`
- <a id="hist-remote-vlm-evaluation-plan"></a>Plan de evaluación remota VLM y promoción Top-K · `REMOTE_VLM_EVALUATION_PLAN.md` · `c2580255810d`
- <a id="hist-visual-quality-gate-pipeline"></a>Filtrado de calidad visual y sustitución Mapillary · `VISUAL_QUALITY_GATE_PIPELINE.md` · `e991276da54b`

</details>
