# D113: señales visuales automáticas para MapillaryEvidenceSelectorV2

## 1. Objetivo, alcance y conclusión

D113 audita y diseña una solución conservadora para producir las señales que
consume D112. No ejecuta modelos, GPU o descargas y no modifica D112, FreeText-v1
o runtime.

Conclusión principal:

> No existe hoy un evaluador automático validado que produzca simultáneamente
> calidad técnica, relevancia urbana y representatividad de celda.

La solución recomendada es modular y por dimensiones:

1. screening CPU para fallos extremos y duplicados;
2. geometría para limitar asociaciones, nunca para afirmar visibilidad;
3. evaluador visual técnico desacoplado, inicialmente Qwen3-VL solo si se autoriza
   y valida;
4. evaluadores separados de relevancia y representatividad, aún no implementados;
5. composición de señales con provenance;
6. D112 fail-closed cuando falta cualquier dimensión requerida.

No se recomienda un score visual único ni usar `quality_score`, CLIP, orientación
o Qwen quality como sustitutos de representatividad.

## 2. Capacidades existentes

### 2.1. Calidad técnica CPU

Implementaciones:

- `scripts/audit_d110_mapillary_cell_coverage.py`;
- `scripts/audit_i20_reference_technical_quality.py`.

Miden en CPU:

- dimensiones y decode;
- media/desviación grayscale;
- extremos oscuros y claros;
- varianza de bordes;
- warnings de oscuridad, sobreexposición, bajo contraste, posible blur/uniformidad
  y tamaño pequeño.

Fortalezas:

- rápidas, deterministas, sin modelos;
- útiles para detectar corrupción o defectos extremos;
- hashes y bytes trazables.

Límites:

- edge variance baja no distingue blur de escena uniforme;
- ausencia de warning no acredita calidad;
- no detectan bien oclusión semántica, relevancia o representatividad;
- umbrales no están calibrados como ACCEPT/REJECT.

### 2.2. Geometría y metadata

`src/tfg_phase0/camera_candidate_spatial.py` aporta:

- interior/frontera/exterior;
- distancia a superficie/centro;
- bearing y diferencia angular;
- FOV hipotético 60/90/120;
- panorámicas;
- ambigüedad entre celdas.

Mapillary aporta posición, orientación, secuencia, cámara, dimensiones,
captura y `quality_score`.

Uso válido:

- descartar incompatibilidades claras;
- priorizar interiores;
- acotar exteriores;
- registrar incertidumbre.

Uso inválido:

- afirmar que una fachada pertenece a una celda solo por sus píxeles;
- interpretar orientación como visibilidad;
- interpretar `quality_score` como calidad/relevancia calibrada;
- usar proximidad como representatividad.

### 2.3. Duplicados y diversidad

Disponibles:

- SHA-256 exacto;
- dHash 9x8/Hamming;
- sequence IDs;
- bandas de orientación;
- histograma RGB histórico;
- matching global por SHA en D112.

dHash <=6 se ha usado como cola conservadora de near-duplicates. CLIP/color/dHash
se utilizaron históricamente para solapamiento, siempre con indicación de que la
decisión automática requiere confirmación humana.

Secuencia distinta o dHash alto no demuestran complementariedad semántica.

### 2.4. CLIP

`scripts/audit_h26_h37_overlap_ai.py` usa CLIP-L/14@336 CUDA para similitud entre
imágenes, junto con histograma y dHash. Sus reglas históricas extremas producen:

- posible misma escena;
- posible escena diferente;
- ambiguous.

No produce calidad, relevancia o representatividad. Tampoco prueba pertenencia a
celda. Requiere GPU en su implementación actual y su autorización histórica se
limitaba a H26-H37 development.

### 2.5. Qwen3-VL quality gate

Componentes ya implementados:

- `src/tfg_phase0/visual_quality_gate.py`;
- `src/tfg_phase0/qwen_visual_quality_verifier.py`;
- `config/visual_quality_gate_v1.json`;
- schemas y runner offline.

Salida:

```text
ACCEPT | REVIEW | REJECT
```

Razones:

```text
BLUR, UNDEREXPOSED, OVEREXPOSED, LOW_CONTRAST, OCCLUDED,
OBSTRUCTED_LENS, SEVERE_ARTIFACTS, SCENE_NOT_OBSERVABLE,
PARTIAL_SCENE, AMBIGUOUS_QUALITY, USABLE_SCENE
```

El prompt excluye texto de consulta, candidato, ranking, coordenadas y GT. Es un
evaluador técnico, no de relevancia.

Estado real:

- código implementado;
- fixture sintética probada;
- 0 imágenes reales procesadas por el quality gate general;
- policy `proposed_not_authorized_for_real_execution` y disabled;
- sin precisión empírica frente a D111.

Recursos históricos Qwen3-VL-8B:

- carga ~98 s;
- ~17,8 GB CUDA;
- ~18,5 GB RSS;
- decisión mínima 2,8 s en smoke histórico;
- el quality plan estima 15 llamadas pequeñas tras carga para un primer smoke.

### 2.6. Qwen3-VL histórico para claims/overlap

Existe evidencia de ejecución, pero no valida quality/relevance general:

- 8B no mejoró al 2B en el diagnóstico de diez pares y ambos fallaron 2/2
  contradicciones;
- H26-H37 produjo 66,7 % `unverifiable` en tareas de claims;
- Top-100 añadió 8.600 inferencias sin beneficio;
- el piloto pairwise truncó 236/294 llamadas físicas;
- la mejora geográfica observada fue mínima y development.

Estas campañas aconsejan abstención y contratos pequeños, no activar el 8B como
árbitro universal.

## 3. Baseline CPU D113 frente a D111

Plan:

`config/visual_signal_evaluation_d113_v1.json`

Reporte:

`/tmp/opencode/d113-visual-signal-design/cpu-baselines.json`

Identidad:

```text
d113-cpu-report-sha256-0afd552781ed74ecb216351e88835fbd545f4a50e9bf1144336c3e9ba711085e
```

SHA-256 del archivo:

```text
c1fd740176a24f1a99054d75f0698687e26087323b670866b10cb53318c8782f
```

### 3.1. Referencia humana de calidad

| Clase | Vistas |
|---|---:|
| Positive: `acceptable` | 44 |
| Negative: `limited` o `reject` | 6 |
| Unresolved | 0 |

### 3.2. Screening CPU D110

El screening no emitió warnings en las 50 vistas:

| Métrica | Resultado |
|---|---:|
| Cobertura de decisión | 50/50 |
| TP | 44 |
| FP | 6 |
| TN | 0 |
| FN | 0 |
| Precisión de PASS | 88 % |
| Falsos pases/población | 6/50 = 12 % |
| Wilson 95 % descriptivo | 5,6-23,8 % |

Es equivalente a `pass-all` sobre esta muestra. No es un gate de aceptación
seguro para D112.

`abstain-all` tiene cero falsos pases y cero cobertura; sigue siendo el baseline
de seguridad obligatorio.

### 3.3. `quality_score`

Distribución descriptiva:

| Etiqueta humana | N | Mediana | Media | Rango |
|---|---:|---:|---:|---:|
| Acceptable | 44 | 0,684 | 0,691 | 0,251-0,912 |
| Limited | 5 | 0,195 | 0,231 | 0,145-0,351 |
| Reject | 1 | 0,283 | 0,283 | 0,283 |

Existe separación descriptiva, pero elegir ahora un cutoff sería ajuste
retrospectivo sobre 50 vistas development. D113 no selecciona umbral.

### 3.4. Dimensiones no implementadas

- relevancia urbana estable: sin evaluador automático validado;
- representatividad de celda: sin evaluador automático validado;
- oclusión: contrato Qwen disponible, cero runs reales del quality gate;
- complementariedad: annotations humanas relativas a una vista concreta; no
  automatizada.

## 4. Comparación de alternativas

| Alternativa | Señal | Coste | Reproducibilidad | Riesgo principal | Uso recomendado |
|---|---|---:|---|---|---|
| CPU luminancia/edges | Calidad extrema | Muy bajo | Alta | 6 falsos pases D111 | Screening/review, no ACCEPT |
| Metadata `quality_score` | Score proveedor | Nulo | Alta | Semántica/calibración desconocidas | Descriptivo/tie-break |
| Geometría | Compatibilidad proxy | Bajo | Alta | No prueba visibilidad | Gate y provenance |
| SHA/dHash | Duplicado | Bajo | Alta | dHash no semántico | Exact gate + cola near-duplicate |
| CLIP/color | Solapamiento visual | GPU/medio | Alta si congelado | Similaridad no pertenencia ni calidad | Diagnóstico conservador |
| Qwen3-VL quality | Calidad/observabilidad | ~18 GB GPU | Alta si hash-bound | Sin validación real, alucinación | Piloto técnico separado |
| Qwen relevance | Relevancia urbana | Alto | Posible | Definición/prompt y leakage | No implementar aún |
| Qwen representativeness | Representación de celda | Alto | Posible | Foto sola no prueba pertenencia | No aceptar sin geometría/contexto y evaluación |
| Híbrido fail-closed | Dimensiones separadas | Variable | Alta | Cobertura baja | Recomendado |

## 5. Protocolo de evaluación

### 5.1. Pregunta científica

Sobre D111 development:

> ¿Qué cobertura, abstención y falsos pases obtiene un evaluador congelado por
> dimensión frente a las etiquetas de un único revisor, y qué ocurre al alimentar
> esas señales a D112?

No mide rendimiento Madrid-wide ni mejora geográfica.

### 5.2. Referencias por dimensión

| Dimensión | Positive | Negative | Unresolved |
|---|---|---|---|
| Calidad | acceptable | limited/reject | uncertain |
| Relevancia | stable/generic usable | irrelevant | unverifiable |
| Representatividad | representative | partial/not representative | unverifiable |
| Geometría estricta | supported | unsupported/unverifiable | limited |
| Geometría operativa D112 | supported/limited | unsupported/unverifiable | — |
| Usabilidad final | accept | reject | review |

`review` nunca cuenta como accept.

### 5.3. Estados automáticos

```text
PASS | FAIL | ABSTAIN | ERROR | NOT_IMPLEMENTED
```

Para Qwen quality:

- ACCEPT → PASS;
- REJECT → FAIL;
- REVIEW → ABSTAIN;
- output inválido/timeout → ERROR, fail-closed.

### 5.4. Métricas por vista

- cobertura de decisión;
- abstención;
- error técnico;
- TP/FP/TN/FN;
- precisión de PASS;
- false-pass count, endpoint primario;
- unsafe-pass rate sobre 50;
- FPR condicional;
- false-fail rate;
- selective accuracy;
- exposición de referencias unresolved;
- latencia p50/p90/p95/max, carga, VRAM/RAM y cache hits.

Cada rate informa numerador/denominador. Wilson es descriptivo porque hay
clustering por candidato/secuencia.

### 5.5. Métricas de selector

Al pasar señales automáticas a D112:

- selected/18 e insufficient/18;
- vistas selected accept/reject/review humanas;
- false selections: seleccionadas cuyo final humano no es accept;
- selector precision;
- recall sobre los 13 candidatos human-covered;
- unsafe candidate coverage;
- missed covered candidates;
- interiores/exteriores por separado;
- reason codes y conflictos globales.

Prioridad: cero falsos selects, después cobertura. No se promociona por cobertura
sola.

### 5.6. Agrupación y sobreajuste

Las vistas no son independientes. Construir componentes por:

- candidate ID;
- image SHA;
- sequence ID cuando represente frames correlacionados.

No usar split aleatorio por vista. Si se ajusta algo, aplicar validación agrupada
anidada; con 18 grupos y pocos negativos, seguiría siendo exploratoria.

Para evaluadores congelados sin fitting, ejecutar una vez los 50 casos y reportar
sensibilidad leave-one-candidate-out como descomposición, no validación externa.

No ajustar retrospectivamente:

- cutoff `quality_score`;
- edge variance/luminancia;
- confianza Qwen;
- guard 15 m;
- reglas de abstención.

## 6. Arquitectura recomendada

```mermaid
flowchart LR
    A[Manifest de imágenes + SHA] --> B[VisualEvidenceSignalEvaluatorPort]
    B --> C[Predicciones por dimensión]
    C --> D[Validador + caché content-addressed]
    G[Geometría cámara-celda] --> E[SignalBundleComposer]
    D --> E
    E --> F[Adapter D112]
    F --> H[MapillaryEvidenceSelectorV2 sin cambios]
    H --> I[selected / insufficient]

    C --> J[Evaluador offline]
    K[Referencia humana D111] --> J
```

### 6.1. Puerto

```text
VisualEvidenceSignalEvaluatorPort.evaluate(image_path, image_sha256, dimensions)
```

El evaluador vive fuera de D112. D112 sigue sin modelos, píxeles o GPU.

### 6.2. Predicción por dimensión

Schema preparado:

`schemas/visual_signal_prediction_d113.schema.json`

Campos:

- IDs y SHA de bytes;
- dimensión;
- PASS/FAIL/ABSTAIN/ERROR/NOT_IMPLEMENTED;
- label opcional;
- razón de abstención/error;
- identidad completa del evaluator;
- source executed/cache/cpu/not implemented.

Un evaluator técnico solo puede emitir `technical_quality`; no puede rellenar
relevance o representativeness.

### 6.3. Bundle de señales

Cada dimensión conserva:

```text
status: observed | abstained | error | missing
label
model/revision/weights
prompt/schema/preprocessing/generation hashes
image SHA
confidence: opcional, no calibrada salvo evidencia
```

El composer añade geometría por separado. Nunca colapsa todo a score.

### 6.4. Caché

Reutilizar `quality_task_id()`:

```text
image SHA + model + revision + weights + prompt + schema + generation + preprocessing
```

Persistencia atómica, 0600 para outputs sensibles, manifest y hash. Cache miss no
abre red. Output inválido queda ERROR/ABSTAIN, sin retry selectivo.

### 6.5. Integración con D112

D112 exige actualmente:

- calidad acceptable;
- relevancia stable/generic usable;
- representatividad representative;
- final accept y provenance.

Fase automática incremental:

1. quality automática puede sustituir solo technical_quality después de validar;
2. relevancia/representatividad missing mantienen la vista ineligible;
3. no sintetizar `final_decision` desde quality;
4. geometría sigue siendo compatibilidad, no señal visual;
5. candidato siempre preservado; salida insufficient si falta evidencia.

## 7. Plan incremental

### D113.1 — Contratos y evaluación CPU

- implementar puerto, prediction schema estricto y signal bundle;
- generalizar screening CPU sin convertir warnings en ACCEPT;
- evaluador offline y métricas agrupadas;
- fixtures fake, caché y fail-closed;
- cero GPU.

### D113.2 — Smoke Qwen quality, autorización separada

Solo si se aprueba:

- exactamente 50 vistas D111 o una submuestra predeclarada;
- Qwen3-VL-8B revisión/hashes históricos;
- una carga, una llamada por vista, cero retries;
- sin texto, claims, candidatos, geometría o GT;
- revisar false-pass count y abstención;
- no alimentar todavía D112 como señal real.

Gate mínimo propuesto para continuar:

- cero outputs inválidos;
- cero falsos pases severos o criterio predeclarado muy estricto;
- abstención reportada, no reparada;
- precisión PASS alta con IC descriptivo;
- coste medido y trazable.

No se fija un porcentaje usando los resultados aún no ejecutados.

### D113.3 — Relevancia/representatividad

Diseñar dos tareas distintas:

- relevancia: elementos urbanos estables visibles;
- representatividad: si la vista aporta contexto útil como proxy, combinando
  geometría y píxeles sin afirmar pertenencia por foto sola.

Requieren prompt/schema/revisión independientes. No usar la descripción de la
consulta para quality; si se usa contexto de celda, declararlo y evitar GT/ranks.

### D113.4 — Selector automático development

Solo cuando las tres dimensiones tengan evidencia:

- congelar predictions antes de abrir labels para evaluación;
- componer signals;
- ejecutar D112;
- medir false selections y cobertura;
- no integrar runtime.

## 8. Experimentos posteriores especificados

### A. D109+Qwen3-VL/V1 frente a D112+Qwen3-VL/V1

Dos brazos de questioner, mismas ocho consultas/modelo/prompt/decoder/parámetros.

Separar:

- **A-human:** D112 usa signals humanas D111, techo development;
- **A-auto:** D112 usa predictions automáticas congeladas reales.

No comparar A-auto hasta que el signal bundle sea completo; si falta dimensión,
el panel tendrá insuficiencia y debe reportarse.

### B. Reproducción independiente DQ-Pilot

En DQ-Cities/CMPL/GSV-Cities con contratos oficiales:

- checkpoint/licencias/datos revisados;
- cinco rondas y answerer oficial;
- métricas oficiales y estrictas por ronda;
- resultado no atribuible a Madrid/CT2L.

Requiere autorización de descarga/entorno/GPU separada.

### C. Qwen3-VL frente a DQ-Pilot en Madrid

Mismos paneles Mapillary, historial, idioma y bytes. Comparar:

- grounding;
- discriminación;
- respondibilidad;
- presuposiciones;
- referencias internas;
- abstención;
- latencia/recursos.

DQ-Pilot no tiene STOP nativo; cualquier adaptación STOP es otro brazo. No mezclar
esta transferencia con la reproducción B.

### D. Calidad de preguntas con signals humanas frente a automáticas

Factorial development:

```text
selector D109 + V1
D112 + signals humanas + V1
D112 + signals automáticas + V1
```

Permite separar techo humano y rendimiento automático. Las métricas de preguntas
siguen separadas de geolocalización.

## 9. Alternativa recomendada

Adoptar arquitectura híbrida fail-closed:

```text
CPU extreme-screen + geometry + exact/dHash
        -> evaluadores por dimensión
        -> abstención si falta una dimensión
        -> D112
```

Prioridad de implementación:

1. contratos/predictions/cache/evaluator CPU;
2. validación Qwen quality técnica bajo autorización;
3. relevance y representativeness separadas;
4. composición completa;
5. piloto questioner.

No usar CLIP o Qwen como prueba de pertenencia de fachada a celda. No activar
quality gate general hasta medir false passes. No convertir `quality_score` en
cutoff con D111.

## 10. Riesgos y límites

- un solo revisor y solo seis negativos técnicos;
- conjunto D111 reutilizado intensivamente;
- class imbalance, pass-all ya logra 88 % accuracy;
- 15 m retrospectivo;
- metadata/FOV imprecisos;
- Qwen puede alucinar calidad u oclusión;
- CLIP confunde estilo/escena y lugar;
- relevance/representativeness no observables solo con geometry;
- coverage baja si se exige bundle completo;
- costes 8B altos;
- ninguna mejora de pregunta o geografía demostrada.

## 11. Afirmaciones permitidas

D113 permite afirmar:

- qué componentes existen;
- que CPU warning screen tuvo 6 falsos pases en D111;
- que faltan evaluadores automáticos de relevance/representativeness;
- que la arquitectura propuesta falla cerrado;
- que no se ejecutaron modelos.

No permite afirmar:

- precisión general del futuro evaluator;
- representatividad automática;
- mejora de D112 en datos nuevos;
- mejora de preguntas o geolocalización;
- superioridad de Qwen3-VL o DQ-Pilot.

## 12. Verificación

- baseline CPU regenerado byte a byte: PASS;
- 54 tests y 4 subtests D111-D113/calidad/geometría: PASS;
- `py_compile`: PASS;
- `git diff --check`: PASS;
- hashes D109-D112: intactos;
- tres contenedores `atlas-app`: healthy;
- health live/ready: PASS;
- sesión activa: `waiting_user`, E2, pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.

Hashes D113:

| Artefacto | SHA-256 |
|---|---|
| Plan | `1cb770ae4282d58c9f212cd2cf009e60936d1e646f2c570f2d8aefbf4f43aa4c` |
| Prediction schema | `e03870c57399370d011e4e887a694e37e40a1e54efe17e4c5c3225346bb33ea8` |
| Runner CPU | `c803d5f4aada916e66674e0ffec7dc6515da8ed013f69a120f17f9bd9d14b36b` |

No se ejecutó ningún evaluador visual costoso.
