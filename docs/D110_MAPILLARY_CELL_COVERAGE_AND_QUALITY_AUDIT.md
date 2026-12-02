# D110: auditoría de cobertura y calidad Mapillary por celda

## 1. Alcance y conclusión

D110 audita el selector de fotografías usado por DialogueVPR y la disponibilidad
real alrededor de los 32 slots congelados en D109. Es una auditoría CPU y de solo
lectura sobre datos existentes: no ejecuta VLM, no descarga imágenes, no usa GT,
no abre H38-H61 y no modifica D109, D098, FreeText-v1 o la sesión activa.

El selector vigente no elige la «mejor fotografía visual». Elige, con precisión:

> el activo cacheado con mejor clase geométrica aproximada y, después, menor
> ambigüedad/distancia, usando `quality_score`, resolución e ID como desempates.

No comprueba desenfoque, oscuridad, oclusión, relevancia, representatividad o
diversidad semántica. Una cobertura 4/4 acredita asociaciones geométricas y bytes
cacheados, no suficiencia para preguntar.

La auditoría D110 encuentra abundancia nominal alrededor de las celdas, pero
calidad desigual de asociación:

- 7.070 asociaciones inventariadas dentro de 100 m de la superficie;
- 1.619 asociaciones con bytes ya cacheados;
- 19/32 slots tienen alguna cámara estrictamente interior cacheada;
- 13/32 no tienen cámara interior cacheada;
- 2/32 solo tienen, en su contexto de panel, alternativas cacheadas ambiguas o
  incompatibles bajo el FOV hipotético;
- 30/32 tienen al menos una alternativa cacheada técnicamente decodificable y en
  una clase geométrica no ambigua según el criterio descriptivo D110;
- 27/32 tienen al menos dos secuencias nominalmente complementarias;
- 23/32 tienen al menos tres;
- estas capacidades son estimaciones por metadata/CPU, no aceptaciones humanas.

Se recomienda diseñar una variante posterior, independiente de D109, con selector
jerárquico y abstención por candidato. No se recomienda implementar aún el
selector: primero deben revisarse visualmente las alternativas de una muestra y
congelarse los contratos de calidad, representatividad y complementariedad.

## 2. Fuentes y artefacto de auditoría

Código auditado:

- `research/dialogue_visual_generative_v1.py`;
- `src/tfg_phase0/camera_candidate_spatial.py`;
- `src/tfg_phase0/mapillary_coverage.py`;
- `src/tfg_phase0/visual_quality_gate.py`;
- `src/tfg_phase0/visual_reranking.py`;
- `scripts/prepare_d109_questioner_pilot.py`.

Auditoría descriptiva nueva:

- script: `scripts/audit_d110_mapillary_cell_coverage.py`;
- salida local: `/tmp/opencode/d110-mapillary-cell-coverage-audit-v1/audit.json`;
- audit ID:
  `d110-audit-sha256-c8a1e192e0bbc3b2ab7201da69e51afcc8894137bf591649d29321631afcd3a3`;
- SHA-256 del archivo:
  `b29032bab18c01e8238fcfa49f1b8523001b7939dd94f90592749768ca9b795a`.

El JSON contiene por slot todas las alternativas inventariadas dentro del radio,
estado de caché, geometría, orientación, secuencia, score, dimensiones y métricas
CPU para bytes cacheados. No selecciona ni reemplaza.

## 3. Auditoría del selector vigente

### 3.1. Obtención de fotografías candidatas

El inventario se adquiere mediante Mapillary Graph API solicitando `id`,
geometrías, captura, orientación, secuencia, tipo de cámara, dimensiones y
`quality_score` (`src/tfg_phase0/mapillary_coverage.py:22-38`). La normalización:

- prefiere `computed_geometry` a `geometry`;
- prefiere `computed_compass_angle` a `compass_angle`;
- conserva secuencia, tipo, dimensiones y score;
- no descarga píxeles (`mapillary_coverage.py:430-482`).

El selector carga únicamente IDs que además tengan metadata y bytes íntegros en
la caché. `load_cache_manifest()` comprueba ruta relativa, ausencia de symlink,
SHA-256 y tamaño (`dialogue_visual_generative_v1.py:203-227`). Por tanto, el
universo efectivo es:

```text
inventario Mapillary ∩ caché local verificada
```

Una imagen inventariada pero no cacheada nunca puede ser elegida por D109.

### 3.2. Selección de candidatos CT2L

Antes de buscar fotos se protege el Top-3 y se completa el panel por farthest-first
geográfico dentro del Top-20 (`dialogue_visual_generative_v1.py:149-192`). Esta
diversidad usa centros de candidatos, no contenido fotográfico.

### 3.3. Distancias y radio

`square_metrics()` calcula en EPSG:25830:

- `center_distance_m`: cámara al centro;
- `surface_distance_m`: cámara al punto más próximo del cuadrado 50 x 50 m;
- interior estricto, frontera o exterior
  (`camera_candidate_spatial.py:28-40`).

El radio se aplica a:

```python
surface_distance_m <= round_radius_m
```

(`camera_candidate_spatial.py:112`). D109 usa 100 m. No son 100 m desde el
centro. Una cámara puede superar 100 m al centro, como ocurrió en D106.1.

La frontera se clasifica como `camera_inside_candidate` porque el código usa
`inside_closed` (`camera_candidate_spatial.py:113-114`), aunque también registra
`position_relation=boundary`. Una futura policy debe separar interior estricto y
frontera.

### 3.4. Orientación

Para cámaras perspective se intersecta la celda con un cono infinito de 90 grados
hipotético; también se calcula sensibilidad 60/90/120, pero no interviene en la
prioridad (`camera_candidate_spatial.py:96-125`). Mapillary no aporta un FOV real
en el inventario usado.

Tipos equirectangular, spherical y cylindrical se tratan como omnidireccionales.
La orientación es evidencia geométrica, no garantía de visibilidad. El propio
contrato registra `geometric_compatibility_not_visibility` y, para perspective,
`hypothetical_fov_not_camera_metadata`.

### 3.5. Prioridad exacta

La clave lexicográfica es (`dialogue_visual_generative_v1.py:230-247`):

1. clase: interior, exterior compatible, ambigua, orientación insuficiente,
   incompatible;
2. número de candidatos competidores;
3. distancia a superficie;
4. distancia al centro;
5. mayor `quality_score`;
6. mayor número de píxeles fuente;
7. ID lexicográfico.

Consecuencias:

- una imagen más próxima siempre vence al score si los campos anteriores difieren;
- no existe score mínimo;
- una imagen incompatible puede seleccionarse si no hay otra dentro del radio;
- no existe optimización global candidato-imagen.

### 3.6. Ausencia de fotografías interiores

No hay abstención específica. Se escoge la mejor exterior dentro del radio. Si no
hay exterior compatible, las clases ambiguas o incompatibles siguen siendo
elegibles. Solo si no existe ningún activo cacheado dentro del radio el candidato
queda `insufficient_evidence` (`dialogue_visual_generative_v1.py:359-372`).

El candidato no se elimina del ranking CT2L, lo cual es correcto. Sin embargo,
`evidence_sufficient_for_vlm` solo exige dos candidatos y dos imágenes, no calidad
o representatividad (`dialogue_visual_generative_v1.py:425-430`).

### 3.7. Secuencias y multivista

La primera pasada toma la primera fila de cada candidato. La segunda intenta una
imagen de secuencia distinta (`dialogue_visual_generative_v1.py:316-341`). Con
D109 `maximum_images=4` y una imagen por candidato, esa segunda pasada nunca
puede actuar.

En D102, seis primeras vistas dejaban solo dos plazas globales para segundas
vistas. No había equilibrio garantizado entre candidatos.

### 3.8. Duplicados e imágenes compartidas

El selector evita repetir el mismo `image_id` dentro de un panel mediante
`chosen_ids`. Si una imagen es la primera opción de dos candidatos, el primero en
orden la conserva y el segundo intenta la siguiente. Es greedy y dependiente del
orden (`dialogue_visual_generative_v1.py:316-333`).

No comprueba:

- IDs distintos con bytes iguales;
- dHash/pHash;
- frames casi idénticos;
- solapamiento de escena;
- reutilización entre consultas.

D109 contiene 18 imágenes únicas en 32 slots. Seis imágenes se reutilizan:

| Imagen | Slots |
|---|---:|
| `1092699311720728` | 6 |
| `164032475645528` | 4 |
| `1105519481238163` | 3 |
| `168740668486634` | 3 |
| `1103156960095151` | 2 |
| `325716336550397` | 2 |

### 3.9. Calidad y relevancia no implementadas

El selector declara `pixels_used_for_selection=false` y
`vlm_outputs_used_for_selection=false`. No abre JPEG para evaluar:

- blur;
- exposición u oscuridad;
- contraste;
- oclusión o lente obstruida;
- artefactos;
- encuadre;
- relevancia respecto de la descripción;
- representatividad de la celda;
- diferencias entre candidatos.

No seleccionar por píxeles evita leakage VLM, pero no acredita calidad.

## 4. Qué significa `quality_score`

El proyecto solicita `quality_score` a Mapillary y lo convierte a `float` finito
o `null` (`mapillary_coverage.py:442-481`). No existe en el repositorio:

- definición del algoritmo del proveedor;
- escala contractual;
- calibración;
- umbral recomendado;
- garantía de nitidez, iluminación, relevancia o representatividad.

Los intentos D110 de consultar las rutas públicas de documentación devolvieron
errores HTTP y no aportaron una definición verificable. Por tanto, D110 lo trata
como **score opaco del proveedor**, útil solo como metadato descriptivo o
desempate secundario.

La evidencia empírica local impide usarlo como gate:

- la imagen `1105519481238163`, score 0,195, aparece en tres slots pero no activa
  warnings técnicos CPU y tiene cinco alternativas interiores cacheadas;
- la única imagen cacheada con warning CPU tiene score 0,745 y no fue seleccionada;
- ninguna de las 18 imágenes D109 seleccionadas activa los umbrales CPU.

No se concluye que la de score 0,195 sea visualmente buena ni que la de 0,745 sea
mala. Solo se demuestra que score y warnings CPU no son equivalentes.

## 5. Auditoría CPU de calidad técnica

D110 reutiliza de forma descriptiva las métricas de
`scripts/audit_i20_reference_technical_quality.py`:

- decodificación y dimensiones;
- media y desviación grayscale;
- fracción extrema oscura 0-15;
- fracción extrema clara 240-255;
- varianza de bordes como señal de screening;
- warnings conservadores.

También calcula dHash 9x8 grayscale de 64 bits, reutilizando
`scripts/hash_h26_h37_assets.py:24-31`.

Limitaciones obligatorias:

- edge variance baja puede ser blur **o una escena uniforme**;
- ausencia de warning no acredita nitidez o utilidad;
- dHash no mide relevancia semántica ni mismo lugar;
- toda decisión de descarte requiere revisión humana o un protocolo posterior.

Resultados sobre las 683 imágenes únicas cacheadas accesibles:

| Métrica | Resultado |
|---|---:|
| Imágenes decodificadas/auditadas | 683 |
| Imágenes con algún warning | 1 |
| Imágenes D109 seleccionadas con warning | 0/18 |
| Pares near-duplicate entre las 18 seleccionadas, dHash <= 6 | 0 |

El único warning corresponde a `1992522250885484`, no seleccionada, por
dimensión descargada inferior a 480 px. No se elimina de ninguna reserva en D110.

## 6. Disponibilidad real por candidato

Los 32 slots corresponden a 18 candidatos únicos. La disponibilidad puede variar
por contexto de panel porque la ambigüedad se calcula solo entre las cuatro celdas
del panel.

### 6.1. Agregados

| Dimensión | Resultado |
|---|---:|
| Asociaciones inventariadas | 7.070 |
| Asociaciones cacheadas | 1.619 |
| Inventario no cacheado, contado por slot | 5.451 |
| Alternativas cacheadas por slot, mínimo/mediana/máximo | 26 / 49 / 77 |
| Alternativas inventariadas por slot, mínimo/mediana/máximo | 56 / 218 / 516 |
| Slots con interior cacheada | 19/32 |
| Slots sin interior cacheada | 13/32 |
| Candidatos únicos con interior cacheada | 12/18 |
| Candidatos únicos sin interior cacheada | 6/18 |

Los 5.451 registros no cacheados no son 5.451 imágenes únicas: una fotografía
puede asociarse a varios slots. Utilizarlos requeriría autorización separada de
descarga y una nueva freeze; D110 no descargó nada.

### 6.2. Candidatos sin interior cacheada

| Candidato abreviado | Slots | Interior inventario/cache | Alternativas exteriores compatibles cacheadas |
|---|---|---:|---:|
| `R0004_C0005` | H33:S3 | 0 / 0 | 18 |
| `R0004_C0006` | H37:S3 | 0 / 0 | 22 |
| `R0010_C0002` | H26:S3 | 0 / 0 | 11 |
| `R0010_C0010` | H27:S3 | 0 / 0 | 3 |
| `R0013_C0001` | 6 slots | 0 / 0 | 0-6 según panel |
| `R0013_C0005` | 3 slots | 0 / 0 | 14-15 |

`R0013_C0001` es el caso crítico. En H26:S2 y H31:S1 existen 38 imágenes
cacheadas dentro de 100 m de superficie, pero ninguna queda en clase interior o
exterior compatible no ambigua dentro de esos paneles. La seleccionada
`1092699311720728` es `spatially_ambiguous`. No debe describirse como candidato
sin fotografías; es candidato sin evidencia atribuible suficiente bajo el
criterio geométrico estricto propuesto.

### 6.3. Alternativas potencialmente revisables

La auditoría identifica alternativas, no descartes definitivos:

- `1105519481238163` tiene score proveedor 0,195 y cinco interiores cacheadas
  alternativas para `R0011_C0011`; requiere revisión comparativa, no descarte por
  score;
- `168740668486634` está a 67,162 m de la superficie y se reutiliza en tres
  slots; D107.1 solo la consideró limitada/no verificable para el rasgo concreto
  «paso de cebra», no para toda pregunta posible;
- `1092699311720728` se reutiliza seis veces y puede ser ambigua según el panel;
  es prioridad de revisión de representatividad;
- `633353605560805` es la única alternativa cacheada en clase elegible para su
  slot, por lo que no existe multivista cacheada complementaria bajo el screening
  actual.

## 7. Evidencia histórica reutilizable

### 7.1. Reutilizable como código o provenance

- `visual_quality_gate.py`: contrato ACCEPT/REVIEW/REJECT para blur, exposición,
  contraste, oclusión, lente, artefactos y escena observable. Es VLM, propuesto y
  no autorizado; además mide calidad técnica, no relevancia.
- `freeze_quality_reserves()`: reservas por orientación, distancia y secuencia,
  pero usa Haversine al centro, no superficie de celda.
- `visual_reranking.plan_multiview_associations()`: bandas 45/90 grados,
  panorámicas y secuencia; no está integrado y tampoco acredita visibilidad.
- dHash/Hamming y cola <=6: screening de duplicados, siempre con revisión humana.
- campañas H26-H37: planes multivista y asociaciones como pools potenciales, no
  reemplazos directos para D109.

### 7.2. Evidencia humana aplicable

La revisión D107.1 cubre bytes exactos de dos imágenes:

- `168740668486634`: no verificable/fiabilidad limitada para ausencia de paso de
  cebra fuera del FOV;
- `6447583358671352`: paso visible, pero relación relativa al encuadre y sin
  respondibilidad in situ demostrada.

Es evidencia específica del rasgo/pregunta, no quality gate general.

### 7.3. No reutilizable como verdad humana

Los artefactos CLIP/color/Qwen de overlap y VLM históricos son diagnósticos
automáticos. Sus nombres `completed` no significan revisión humana completada.
No se reutilizan como etiquetas de relevancia, visibilidad o mismo/diferente lugar.

## 8. Política jerárquica propuesta

La nueva policy sería una variante experimental independiente, provisionalmente
`cell_representative_visual_selection_v1`. No se implementa en D110.

### 8.1. Etapa A: universo y provenance

1. Fijar catálogo, inventario y snapshot de caché por hash.
2. Enumerar todas las cámaras dentro de 100 m de la superficie.
3. Separar `cached_verified` de `inventory_only`.
4. Conservar interior estricto, frontera y exterior como categorías distintas.
5. Calcular ambigüedad contra un ámbito fijo predeclarado, preferiblemente las
   celdas relevantes Top-20 o catálogo completo, no solo el panel final.

### 8.2. Etapa B: screening técnico

Sobre bytes cacheados:

- decodificación, dimensiones, luminancia, contraste y edge variance;
- exact SHA y dHash;
- resultado `pass`, `review` o `reject`, nunca relevancia;
- warnings automáticos producen revisión, no descarte científico automático;
- oclusión/lente/artefactos requieren revisión humana o quality gate posterior
  expresamente autorizado.

`quality_score` no es gate. Puede conservarse como desempate final entre imágenes
con la misma geometría, revisión y complementariedad.

### 8.3. Prioridad 1: interior estricto

1. Considerar primero cámaras `inside_interior=true`.
2. Excluir temporalmente de selección automática las pendientes/rechazadas por
   calidad técnica; conservarlas en audit trail.
3. Revisar representatividad sin mostrar rank, query ID, GT o scores:
   - entorno observable;
   - elementos estables;
   - encuadre no dominado por pared/suelo/vehículo;
   - perspectiva útil para una persona en la celda.
4. Elegir mediante matching global, evitando adjudicar greedily la misma imagen a
   varias celdas cuando existan alternativas equivalentes.

Una cámara interior no es automáticamente representativa: puede mirar hacia una
pared, estar ocluida o mostrar solo un borde de la celda.

### 8.4. Prioridad 2: exterior

Solo si no existe interior aceptada:

1. exigir `camera_outside_view_compatible` y no ambigua bajo el ámbito fijo;
2. exigir heading disponible o cámara panorámica;
3. conservar sensibilidad 60/90/120 y diferencia angular;
4. aplicar una banda de distancia más estricta que 100 m como variante a estudiar,
   no como umbral inventado en D110;
5. exigir revisión humana de que el encuadre muestra razonablemente el entorno de
   la celda;
6. declarar siempre `proxy_external`, nunca posición/perspectiva del usuario.

Proximidad y orientación no bastan para visibilidad.

### 8.5. Prioridad 3: insuficiencia

Si ninguna vista supera calidad y representatividad:

- `coverage_status=insufficient_visual_evidence`;
- motivos tipados: `no_cached_asset`, `technical_quality_failed`,
  `only_ambiguous_associations`, `orientation_not_supportive`,
  `representativeness_failed`, `no_complementary_view`;
- no completar el panel con una imagen débil;
- mantener candidato y score CT2L intactos;
- no realimentar el ranking;
- permitir STOP del questioner cuando la evidencia conjunta no baste.

## 9. Contrato propuesto

Cada asociación debe separar:

```text
geometric_coverage:
  strict_interior | boundary | exterior_compatible | ambiguous | incompatible

technical_quality:
  pass | review | reject | not_evaluated

visual_relevance:
  relevant_stable_environment | generic_but_usable | irrelevant | unverifiable

orientation_support:
  panoramic | toward_cell_le45 | toward_cell_le90 | weak_gt90 | unknown

cell_representativeness:
  supported | limited | unsupported | unreviewed

perspective_diversity:
  complementary | redundant | uncertain | not_applicable

question_evidence_sufficiency:
  sufficient | insufficient | unresolved
```

Ninguna dimensión se deriva automáticamente de otra. En particular:

- interior no implica representativa;
- quality score no implica calidad;
- quality pass no implica relevancia;
- orientación compatible no implica visibilidad;
- secuencia distinta no implica complementariedad;
- varias vistas no implican suficiencia discriminativa.

El record debe conservar imagen, hash, secuencia, cámara, captura, coordenadas
internas no expuestas al revisor, métricas geométricas, screening CPU, revisión,
motivo de selección/rechazo y policy/hash.

## 10. Multivista 1/2/3

### 10.1. Una vista

Ventajas:

- menor coste;
- comparación más simple;
- 4 imágenes por panel.

Riesgos:

- no verifica ausencia;
- un encuadre domina la representación;
- alta sensibilidad a orientación/oclusión.

Capacidad estimada D110: 30/32 slots bajo geometría no ambigua y screening CPU,
pero pendiente de revisión humana.

### 10.2. Hasta dos vistas

La segunda vista solo se admite si:

- secuencia distinta o, si no existe, separación temporal/espacial justificada;
- banda de orientación distinta;
- dHash fuera de la cola near-duplicate o review humana favorable;
- aporta fachada/salida/dirección no cubierta;
- ambas vistas mantienen calidad/representatividad.

Capacidad nominal: 27/32 slots. No implica que los cinco restantes deban recibir
una segunda imagen débil.

### 10.3. Hasta tres vistas

La tercera vista requiere una tercera contribución observable, no solo otra
secuencia. Capacidad nominal: 23/32 slots. El beneficio esperado debe demostrarse
frente a dos vistas; tres no son default.

### 10.4. Coste multimodal

D106.1 midió 2.816 tokens visuales para cuatro imágenes: tres 1024x768 y una
1024x512. D104 midió 5.632 para ocho imágenes equivalentes.

Estimación orientativa, dependiente de resolución/aspect ratio:

| Máximo | Imágenes por panel | Tokens visuales aproximados | Relación |
|---|---:|---:|---:|
| 1 vista/candidato | 4 | 2.816-3.072 | 1x |
| 2 vistas/candidato | 8 | 5.632-6.144 | 2x |
| 3 vistas/candidato | 12 | 8.448-9.216 | 3x |

El worker histórico limita ocho imágenes; doce exigirían otro contrato y profiling.
No se extrapolan linealmente latencia o VRAM sin medir.

## 11. Métricas propuestas

### 11.1. Cobertura

- tasa de candidatos con >=1 interior inventariada/cacheada;
- tasa con >=1 interior aceptada;
- tasa con exterior compatible aceptada;
- tasa `insufficient_visual_evidence`;
- distribución de distancia a superficie/centro;
- proporción frontera/interior/exterior/ambigua/incompatible;
- caché frente a inventario-only.

### 11.2. Calidad

- decode pass;
- warnings CPU por tipo;
- ACCEPT/REVIEW/REJECT humano por calidad técnica;
- score proveedor reportado por estratos, sin usarlo como verdad;
- tasa de replacement y reservas agotadas.

### 11.3. Representatividad y relevancia

- `cell_representativeness` supported/limited/unsupported;
- relevancia estable/genérica/irrelevante;
- acuerdo interrevisor;
- tasa de exteriores aceptadas tras revisión de encuadre;
- falsos proxies: geométricamente compatibles pero no representativos.

### 11.4. Diversidad

- imágenes/secuencias/bandas únicas por candidato;
- exact duplicate rate;
- cola dHash <=6 y resolución humana;
- tasa de segunda/tercera vista realmente complementaria;
- reutilización de imagen entre candidatos/paneles.

### 11.5. Suficiencia para preguntar

- paneles con >=2 candidatos representados por evidencia aceptada;
- paneles con contraste visual verificable;
- tasa de STOP apropiado por insuficiencia;
- ACCEPT/REJECT D107.1 de preguntas en un experimento posterior;
- preguntas aceptables por 1.000 tokens visuales.

## 12. Criterios de aceptación para implementar

Antes de implementar el selector se requiere:

1. contrato versionado de las seis dimensiones separadas;
2. ámbito fijo para ambigüedad geométrica;
3. revisión humana ciega de una muestra de interiores y exteriores, incluidos
   casos `R0013_C0001`, score 0,195 y distancia 67,162 m;
4. umbrales CPU declarados solo como screening;
5. política global de asignación compartida;
6. regla de insuficiencia sin completar panel;
7. multivista limitado inicialmente a dos vistas;
8. presupuesto de cache-only y un brazo separado para nuevas descargas;
9. evaluación pareada: selector antiguo frente a nuevo con el mismo prompt;
10. ningún cambio retrospectivo sobre D109 V0/V1.

Un futuro selector pasa development si aumenta cobertura **aceptada y
representativa**, no solo asociaciones, sin aumentar proxies ambiguos ni coste de
forma desproporcionada. Los umbrales numéricos de promoción deben fijarse después
de una anotación development, antes de un test independiente.

## 13. Impacto esperado en DialogueVPR

Hipótesis:

- menor probabilidad de que Qwen pregunte por objetos salientes de una vista poco
  representativa;
- más STOP apropiados cuando una celda carece de evidencia;
- más contrastes respaldados y respondibles;
- menor dependencia de la primera imagen greedy;
- mayor coste de preparación/revisión y, si hay multivista, tokens/latencia.

No está demostrado que mejore la calidad de preguntas o geolocalización. Para
atribuir causalidad se necesitan brazos separados:

1. D109 V0 vs V1: efecto del prompt con fotos congeladas;
2. futuro V1 + selector antiguo vs V1 + selector nuevo: efecto de selección;
3. solo después, una ablación 1 vista vs 2 vistas.

## 14. Plan de implementación y validación

### Fase A — Contratos CPU

- schema de asociación y seis dimensiones;
- auditor genérico de calidad técnica/dHash;
- manifest de reserves cache-only;
- validador de insuficiencia y matching global;
- tests de interior/frontera/exterior, ambigüedad y shared image.

### Fase B — Revisión humana de desarrollo

- paquetes ciegos por candidato;
- dos revisores para calidad, representatividad y complementariedad;
- adjudicación;
- sin ranks, GT, descripción objetivo o outputs VLM en quality review;
- relevancia se revisa en una tarea separada y explícita.

### Fase C — Simulación de selector

- aplicar decisiones congeladas en CPU;
- reportar candidatos cubiertos/insuficientes;
- comparar 1/2 vistas sin inferencia;
- congelar policy y paneles de un piloto posterior.

### Fase D — Piloto de questioner separado

- mismo prompt V1 en ambos brazos;
- selector antiguo frente a jerárquico;
- inferencia y revisión solo tras autorización independiente;
- sin reranking ni integración FreeText-v1.

## 15. Riesgos y presupuesto

Riesgos:

- sesgo de cobertura Mapillary hacia calles/usuarios/secuencias frecuentes;
- score proveedor opaco;
- cámaras dentro de celda mirando fuera;
- exterior compatible que muestra otra calle;
- dHash incapaz de medir semántica;
- review humana subjetiva;
- reutilización de imágenes y candidatos entre paneles;
- nueva selección sobre development puede sobreajustar;
- multivista puede añadir ruido y coste sin información nueva;
- adquisición adicional cambia el universo y exige licencia/autorización.

Coste ya observado:

- auditoría CPU de 683 imágenes cacheadas, sin modelos;
- 1.619 asociaciones cacheadas y 7.070 inventariadas procesadas;
- artefacto local de auditoría de varios MB;
- cero bytes descargados.

Coste futuro estimado:

- revisión de 18 seleccionadas + alternativas dirigidas: empezar con 2-3
  alternativas para los 6 candidatos sin interior y los casos críticos, no las
  683 imágenes completas;
- dos revisores, aproximadamente 2-4 horas totales para una muestra acotada;
- multivista 2x en tokens si se acepta una segunda vista para todos los candidatos
  elegibles;
- cualquier descarga se presupuestará por activos únicos, no asociaciones.

## 16. Recomendación

No implementar todavía el selector completo ni activar multivista.

Siguiente experimento recomendado, solo CPU/humano y con autorización específica:

1. congelar una muestra de 18 candidatos únicos;
2. incluir la vista D109 y hasta dos alternativas cacheadas por candidato, con
   sobremuestreo explícito de los 6 sin interior;
3. revisar calidad técnica, representatividad y complementariedad de forma ciega;
4. simular selector jerárquico con una y hasta dos vistas;
5. medir cobertura aceptada, insuficiencia y coste;
6. decidir entonces si merece implementación y posterior inferencia.

No se recomiendan nuevas descargas en el siguiente paso: la caché ya ofrece entre
26 y 77 activos por slot y debe explotarse/auditarse antes de ampliar datos.

## 17. Verificación D110

- Regeneración byte-exacta del artefacto: PASS.
- 130 tests y 4 subtests de geometría, Mapillary, quality gate y D102-D109: PASS.
- `py_compile`: PASS.
- `git diff --check`: PASS.
- Hash D109: `31c0b027a9cb0d9eb230daaf74a41890d2c200e930b8d7eb59044de86f3de54f`.
- Hashes D106.1, D107 y D107.1: coinciden con el historial.
- Contenedores `atlas-app`: healthy; health live/ready: PASS.
- Sesión activa: `waiting_user`, E2, pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.

D110 termina sin implementar el selector ni ejecutar el siguiente experimento.
