# D112: MapillaryEvidenceSelectorV2 offline

## 1. Alcance y estado

D112 implementa y valida en CPU una variante offline del selector de evidencias
Mapillary basada en S2. No modifica CT2L, DialogueVPR, FreeText-v1, backend,
runtime o rankings. No ejecuta VLM/GPU, no descarga imágenes y no usa GT ni
H38-H61.

Estado:

```text
IMPLEMENTED_OFFLINE
TESTED_CPU
EVALUATED_ON_D111_DEVELOPMENT_ANNOTATIONS
NOT_RUNTIME_INTEGRATED
NOT_AUTOMATIC_VISUAL_QUALITY_CAPABLE
```

Componentes:

- `research/mapillary_evidence_selector_v2.py`;
- `config/mapillary_evidence_selector_v2_d112.json`;
- `schemas/mapillary_evidence_selector_v2.schema.json`;
- `scripts/run_d112_mapillary_evidence_selector.py`;
- `tests/test_mapillary_evidence_selector_v2.py`.

## 2. Auditoría inicial

El selector D109 (`research/dialogue_visual_generative_v1.py:283-341`) construía
asociaciones geométricas, las ordenaba por candidato y asignaba greedy la primera
imagen no usada. La prioridad era clase, ambigüedad, distancia, score proveedor,
resolución e ID. En D109 4/4/1, la segunda pasada de diversidad no podía actuar.

D112 reutiliza los conceptos y contratos existentes, pero no duplica:

- geometría EPSG:25830 y semántica de interior/superficie/FOV de
  `src/tfg_phase0/camera_candidate_spatial.py`;
- integridad de bytes/materialización ya congelada en D111;
- validadores de revisión humana D111;
- campos técnicos CPU materializados en el paquete D111.

El core D112 no abre píxeles ni ejecuta geometría cruda. Consume oportunidades
materializadas y hash-bound. En futuros adapters, la geometría debe seguir
produciéndose mediante `classify_camera_candidate()` y `annotate_ambiguity()`.

## 3. Frontera de automatización

### Automatizado por D112

- validación de policy/inputs/hashes;
- prohibición de rank, score, texto y GT;
- interior estricto frente a frontera/exterior;
- guard exterior 15 m;
- unicidad, orientación y warnings técnicos materializados;
- aplicación de señales externas verificadas;
- matching global de capacidad uno por SHA de imagen;
- abstención y reason codes;
- determinismo e identidad canónica;
- una vista primaria; segunda deshabilitada.

### No automatizado

- calidad visual final;
- blur/oclusión reales;
- relevancia estable;
- representatividad de la celda;
- visibilidad real desde una exterior;
- complementariedad semántica;
- necesidad de segunda vista;
- suficiencia para ASK/STOP.

Estas señales deben proceder de una fuente externa versionada, por ejemplo
revisión humana o un futuro gate validado. Si faltan, el selector falla cerrado.
Sobre D111 sin annotations selecciona 0/18 y marca 18 insuficientes.

## 4. Contrato de policy

Policy ID:

```text
mapillary-evidence-selector-v2-development-d112
```

Parámetros principales:

| Parámetro | Valor |
|---|---|
| Celda | 50 m |
| Radio de inventario | 100 m desde superficie |
| Interior | Estricto; frontera excluida |
| Exterior | Fallback habilitado |
| Guard exterior | 15 m |
| Estado guard | `development_guard_derived_from_d111_not_universal` |
| Exterior ambigua | Rechazada |
| Heading/FOV | Heading o panorámica, máximo 90 grados |
| Warnings exterior | Cero |
| Calidad requerida | `acceptable` |
| Representatividad | `representative` |
| Decisión final | `accept` |
| Matching | Capacidad 1 por SHA físico |
| Vista primaria | Máximo 1 |
| Segunda vista | Deshabilitada; máximo futuro 2 |
| Ranking | Entrada/score/modificación prohibidos |

`quality_score` no es gate; solo desempata después de señales, geometría,
distancias y resolución.

## 5. Elegibilidad

### Interior

Una vista interior requiere:

- `inside_interior=true` y no frontera;
- decisión final accept;
- calidad acceptable;
- relevancia estable o genérica utilizable;
- representatividad representative;
- compatibilidad humana/materializada supported o limited;
- provenance de la señal.

No se exige heading al centro o unicidad: D111 demostró que una interior puede
mirar fuera del centro y ser útil. Ambigüedad se registra, no rechaza por sí sola.

### Exterior

Además de los gates anteriores:

- clase `camera_outside_view_compatible`;
- `spatially_unique`;
- distancia a superficie <=15 m;
- panorámica o heading disponible;
- diferencia angular <=90 grados;
- cero warnings CPU.

Se etiqueta `proxy_external`, nunca vista del usuario.

### Insuficiencia

Sin oportunidad elegible:

```text
status = insufficient_visual_evidence
ranking_effect = none
```

Se conservan todos los candidatos y reason codes. No se rellena con una vista
débil.

## 6. Matching global

El core construye un grafo bipartito candidato–SHA físico:

- capacidad candidato: 1;
- capacidad imagen: 1;
- flujo máximo primero;
- coste agregado mínimo sobre prioridad determinista después.

Esto evita el greedy D109. Un test demuestra el caso:

```text
A puede usar X o Y
B solo puede usar X
```

El matching asigna A→Y y B→X, maximizando cobertura 2/2. El flujo residual final,
no las rutas de augmentación intermedias, determina la asignación.

La identidad es invariante a permutar candidatos, oportunidades o annotations.

## 7. Salida y trazabilidad

Cada candidato conserva:

- estado selected/insufficient;
- primaria y SHA, o `null`;
- rol strict interior/proxy external;
- todas las oportunidades consideradas;
- geometría y screening;
- señales verificadas y provenance;
- elegibilidad y razones;
- `ranking_effect=none`.

El output no contiene ranking reordenado, score visual o promoción.

Resultado final local:

```text
/tmp/opencode/d112-mapillary-selector-v2-release-v2/result.json
```

Identidad científica:

```text
mapillary-selector-v2-sha256-0005d457e940af4b1af55adc2069c95b5925615bc5c93f382c199c4273583575
```

SHA-256 del `result.json` final:

```text
3148820a9d3d4d3a959d27332c58dcf7b7851c7a12f32acce963941b83631517
```

## 8. Comparación D109 frente a D112

Comparación:

```text
/tmp/opencode/d112-mapillary-selector-v2-release-v2/comparison.json
```

Comparison ID:

```text
d112-comparison-sha256-f71cb08c7dbd758ad33baf36458d6319d150f3e521bbd9f262bf905211f4d177
```

SHA-256 del `comparison.json` final:

```text
bbf8849d7ce62a00d399cef6c9f31f211077d12f298d9b31c4ca4079386fec56
```

### Cobertura y perfil

| Métrica | D109 | D112 |
|---|---:|---:|
| Presencia raw | 18/18 | 13/18 |
| Originales D109 aceptadas humanamente | 13/18 | — |
| Cobertura humana alineada | 13/18 | 13/18 |
| Insuficientes explícitos | 0 raw / 5 tras review | 5 |
| Vistas seleccionadas | 18 raw | 13 |
| Interiores estrictas | 12 aceptadas históricas | 11 |
| Exteriores | 1 aceptada histórica | 2 |
| Secundarias | 0 | 0 |
| Calidad acceptable seleccionada | 12/13 aceptadas | 13/13 |
| Representativas | 12/13 aceptadas | 13/13 |
| Geometría supported/limited | 9/4 | 10/3 |

D112 cubre 20/32 slots históricos. Por panel:

| Panel | Slots cubiertos |
|---|---:|
| H26 | 2/4 |
| H27 | 4/4 |
| H28 | 2/4 |
| H29 | 3/4 |
| H31 | 3/4 |
| H33 | 1/4 |
| H36 | 3/4 |
| H37 | 2/4 |

La incompletitud es abstención deliberada. Solo H27 conserva un panel completo.

### Cambios pareados

- 12 originales aceptadas se conservan;
- una original aceptada se reemplaza por una alternativa de mejor perfil;
- cinco originales no aceptadas se convierten en insuficiencia;
- delta de cobertura humana alineada: 0.

D111 había registrado dos reemplazos. La divergencia restante es
`KA413BE5993`: original y alternativa empatan en calidad, relevancia,
representatividad y geometría. D112 elige la original por menor distancia al
centro; D111 había tomado la alternativa por orden de lista. No se copia ese
orden accidental.

## 9. Capacidad automática real

Sin las annotations D111:

```text
selected = 0
insufficient = 18
```

Por tanto, D112 implementa la orquestación fiable de señales, geometría y
matching, pero no un clasificador automático de calidad o representatividad. La
comparación D111 mide comportamiento con annotations development congeladas.

## 10. Coste CPU y determinismo

Sobre 18 candidatos, 50 oportunidades y 50 annotations:

- core dentro del proceso: aproximadamente 1,6 ms;
- CLI completo, 20 runs:
  - mínimo 54,3 ms;
  - mediana 56,6 ms;
  - media 59,7 ms;
  - máximo 80,6 ms;
- 20/20 runs: un único `selector_run_id`.

No se usaron GPU, modelos, red o píxeles durante selección.

La release se materializó dos veces en directorios separados. `result.json` y
`comparison.json` coincidieron byte a byte. La latencia queda fuera de los
artefactos científicos para no alterar su identidad.

## 11. Tests

Las pruebas específicas cubren:

- policy offline y segunda vista deshabilitada;
- señales obligatorias y missing→ineligible;
- interior ambigua/away válida;
- guard 15 m exacto y epsilon;
- exterior única, orientación, warning y accept;
- matching global y capacidad física por SHA;
- invariancia a orden;
- rechazo de rank, score, GT y texto;
- candidatos insuficientes preservados;
- score proveedor solo desempate tardío;
- cero secundarias;
- reproducción D111 13/5, 11/2;
- ausencia de imports de modelos/píxeles/red/runtime;
- proyección que preserva candidate/rank/score D109.

Resultado amplio:

```text
155 passed, 4 subtests passed
```

## 12. Casos de éxito, fallo y abstención

Éxitos:

- 13 vistas accept, acceptable y representative;
- dos exteriores próximas aceptadas;
- matching global determinista;
- reason codes y provenance completos.

Abstenciones:

```text
R0004_C0005
R0004_C0006
R0010_C0002
R0013_C0001
R0013_C0005
```

Fallos/limitaciones:

- depende de annotations humanas D111;
- sin señales externas, cobertura automática cero;
- guard 15 m retrospectivo;
- un único revisor;
- ámbito de ambigüedad 18 celdas;
- no prueba grounding de preguntas;
- no mide mejora geográfica.

## 13. Riesgo de sobreajuste

D112 reproduce reglas derivadas de la misma muestra D111 usada para evaluar:

- 15 m se eligió tras observar separaciones accept/reject;
- señales humanas son las mismas del reporte;
- candidatos e imágenes están intensamente reutilizados.

Por eso los resultados son comprobación de implementación y ajuste development,
no validación independiente. El guard debe permanecer marcado development y no
abrirse H38-H61 para ajustarlo.

## 14. Siguiente experimento controlado

Preparar, sin ejecutar todavía:

```text
D109 selector + prompt V1
frente a
D112/S2 selector + prompt V1
```

Constantes:

- mismos ocho paneles;
- mismo Qwen3-VL-8B/revisión;
- mismo prompt V1, schema, decoder y parámetros;
- una inferencia por brazo/panel;
- cero retries;
- revisión ciega de ASK/STOP/grounding/discriminación/respondibilidad;
- reportar paneles incompletos y tokens reales.

Antes de GPU se necesita resolver cómo obtener señales de calidad y
representatividad fuera del fixture D111: review humana congelada, quality gate
validado o abstención. D112 no puede aplicarse automáticamente a nuevas imágenes
sin esa dependencia.

## 15. Integridad

D109-D111 no se modificaron. D112 no importa backend ni runtime y permanece fuera
de `src/tfg_phase0`. No se ejecutó despliegue, GPU, modelos, descargas, GT,
H38-H61, reranking o DQ-Pilot.

Hashes de implementación final:

| Artefacto | SHA-256 |
|---|---|
| Policy | `ac6a1782c3cd6133efac388590892878bd71ac2f038a11ba6dd8831104af4087` |
| Core selector | `5654315063720daf3ea14aa4cea59ed8b3bb32738ff7f92a0cba387f86144be6` |
| Schema | `bd1bcce8ee52b983095cb6aa04ed1cf83a92d5c153fde6837a83f0bc47956709` |
| CLI | `605e73b7f50be34c8d2e00fc8282e3314fb49c786bea4b06486277fbfb7eb6a9` |

Runtime verificado al cierre: tres contenedores healthy, health live/ready PASS y
sesión activa `waiting_user`, E2, pregunta 3, SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
