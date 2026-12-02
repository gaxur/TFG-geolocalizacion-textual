# D114.6: diagnóstico y rediseño controlado del quality gate Mapillary

## 1. Resultado ejecutivo

D114.6 audita en CPU los 74 casos congelados de D114.5, reconstruye los errores
por SHA y compara alternativas de rediseño sin modificar predicciones, etiquetas,
contrato D114 o runtime.

```text
FROZEN_RESULTS_AUDITED_74_OF_74
FALSE_FAILS_ANALYZED_13
ABSTENTIONS_ANALYZED_6
HUMAN_NEGATIVES_ANALYZED_7
SEVERE_ARTIFACTS_ANALYZED_7
OVEREXPOSED_ANALYZED_10
RETROSPECTIVE_SIMULATION_ONLY
GPU_NOT_EXECUTED
NEEDS_MORE_DIAGNOSTIC_EVIDENCE
```

La evidencia demuestra un problema de calibración y mapping, especialmente en
panorámicas, pero no permite distinguir causalmente deformación normal, stitching
real, compresión o pérdida de interpretabilidad. Esa distinción requiere una
revisión humana causal adicional de los píxeles originales.

## 2. Identidades y reproducibilidad

| Artefacto | SHA-256 |
|---|---|
| Evaluación D114.5 | `4805a9c34313046c46b29ff4d7a11234f1b0518398898fbbb0937547312966b1` |
| Run D114.5 | `c37f8ce9b3fff685609070c03cf0337ed93c0aa821a614dc8276a6ff145dd206` |
| Commit D114.5 | `d1ceac3cb3542ee2c90d0835c760ce85b14c7f54a697e9a4148c5b9909a3281a` |
| Sample manifest | `3209300bf67facb570e08c8dbcea6a2667d040b612a7171b7cbc3d65cfa2c3af` |
| Ledger D114.3 | `ff7da454912dae9a391083cca3356c66d6cf376a6f276b0b2a332e52a4d86ac7` |
| Commit humano | `c80bc5fe5a2b1a05a61be510dc12d19b92e66c1e4f4ada322636fabe8b89862b` |
| D111 fase 1 | `f8f76c68090b5dcc295b803817bafb05b0b4e760b444b98a5432cdd86827eb84` |

Artefactos D114.6:

| Artefacto | Ruta / SHA-256 |
|---|---|
| Tabla individual | `/tmp/opencode/d1146-individual-error-table-v1/errors.json`, `c5194f0edd4c858692d0b41cb24398ba154918bc6e9fe011aca0b28cd496ca78` |
| Simulaciones | `/tmp/opencode/d1146-retrospective-mapping-v1/simulation.json`, `bd8d1f9c8b907747c4a4f69b5751068514f84a6d5665d35c87936fb21454f812` |
| Manifest de hojas | `/tmp/opencode/d1146-visual-audit-sheets-v1/manifest.json`, `ef714a2d71e4a8bdcb76af700d279bdcf51e8beb50bb4d48b9394adf3d24d6f2` |

Las hojas preservan aspect ratio y muestran únicamente SHA corto, referencia y
observación congeladas. Son instrumentos de revisión, no nuevas etiquetas.

## 3. Estado de los 74 casos

| Dimensión | Conteo |
|---|---|
| Humana `acceptable` | 67 |
| Humana `limited` | 6 |
| Humana `reject` | 1 |
| PASS | 48 |
| FAIL | 20 |
| ABSTAIN | 6 |
| ERROR | 0 |
| Panorámicas 2:1 | 14 |
| Convencionales | 60 |

Matriz sobre PASS/FAIL:

| | Humana acceptable | Humana limited/reject |
|---|---:|---:|
| PASS | TP=48 | FP=0 |
| FAIL | FN=13 | TN=7 |

El problema dominante es el falso rechazo, no el falso pase. Cero falsos pases
en siete negativas es favorable, pero su Wilson superior es 35,4 % y no prueba
seguridad general.

## 4. Tabla individual de falsos rechazos

| SHA-256 | Formato | Defectos Qwen | Obs. | Fuente | Referencia humana |
|---|---|---|---|---|---|
| `df3872011b0aeb013289850453344019d9c1557fe61146b5ff78dec25fc7a7fe` | panorama | OVEREXPOSED, SEVERE_ARTIFACTS | FULL | D114.2 | acceptable |
| `a8ec50c7c328bcda2ac2f2d08fda2fe74108ddb045aad4546cf33e6a09f9d01c` | panorama | SEVERE_ARTIFACTS | FULL | D114.2 | acceptable |
| `f4cfb6739546804ef6fdc2f2e598195e4bb60241b32aba730ddf496e16736761` | panorama | OVEREXPOSED, SEVERE_ARTIFACTS | FULL | D114.2 | acceptable |
| `abbfc10e50acacae7ce56603ae472b93404578d112cde430728e973d2c94aea4` | convencional | BLUR | FULL | D114.5 | acceptable |
| `c4a9373837eb8b8cf288191b30e382fd9eca434d338513ef254a98c9a1191264` | convencional | BLUR, UNDEREXPOSED | PARTIAL | D114.5 | acceptable |
| `37912e205986bbbcd59c60f983d217aaa1bf312737b39b4aa3bc0f186e193212` | convencional | OVEREXPOSED | PARTIAL | D114.5 | acceptable |
| `04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760` | convencional | OVEREXPOSED | FULL | D114.5 | acceptable |
| `44e58696746b153b096ead294e198b84af61670692d555ca074e71fc0f9c0e5c` | convencional | BLUR | PARTIAL | D114.5 | acceptable |
| `c89106214035aa0366107f6a1c17f8ad080c2abad599979595120cd99c15ce73` | panorama | SEVERE_ARTIFACTS | FULL | D114.5 | acceptable |
| `8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7` | panorama | OVEREXPOSED, SEVERE_ARTIFACTS | FULL | D114.5 | acceptable |
| `a1bfbe0d9b93998d72b373e51d7732500d2d88fb6ab746af6801ace51240643e` | panorama | SEVERE_ARTIFACTS | FULL | D114.5 | acceptable |
| `7c3eeef3ed5bc2c9f68bab2b92f8b01ccdf21be32fb5e757fd0b57c645eb9afd` | convencional | LOW_CONTRAST, OVEREXPOSED | FULL | D114.5 | acceptable |
| `455b9701cdc85930260f83ab59b1aa75540130581f293b9e811ae6889754b9eb` | panorama | SEVERE_ARTIFACTS | FULL | D114.5 | acceptable |

Conteo no excluyente en los 13:

| Defecto | Conteo |
|---|---:|
| SEVERE_ARTIFACTS | 7 |
| OVEREXPOSED | 6 |
| BLUR | 3 |
| LOW_CONTRAST | 1 |
| UNDEREXPOSED | 1 |

Algunas vistas D111 fueron rechazadas posteriormente por geometría o poca
representatividad. Eso no contradice su calidad técnica `acceptable`: las
dimensiones deben permanecer separadas.

## 5. Abstenciones

Las seis son humanas `acceptable` y usan severidad LIMITED:

| SHA-256 | Formato | Defecto | Observabilidad |
|---|---|---|---|
| `ab262c05198df3c18b044857843c2011a30b969ba3bf17d2cc64591e253d3bff` | panorama | OBSTRUCTED_LENS | PARTIAL |
| `29be4919f3ca249e4b15f1adcefb99cf8e4f9517f8a4d971ba5f306316097769` | convencional | LOW_CONTRAST | FULL |
| `28d1f59bd267f1270814552e43c41397ff63957a323bc89b15e4e4c60e139480` | convencional | OVEREXPOSED | FULL |
| `9909c1b9cc060ca02b11c3286e35b1bf7bda51f13cab3961e77636f350d4b83a` | convencional | OBSTRUCTED_LENS | PARTIAL |
| `321ab5abf31bb522c81982edeac17be6ae099dd97e39cbe525af6ddb8c9871cc` | panorama | OBSTRUCTED_LENS | PARTIAL |
| `55daad8e80f96b93dd033c04ccb3a489c2750da21f0445e65153a6d2e7887eac` | panorama | OVEREXPOSED | FULL |

La abstención evitó rechazar seis vistas aceptables, pero no hay negativas entre
ellas. No demuestra por sí sola calibración correcta.

## 6. Negativas humanas

| SHA-256 | Humana | Qwen | Defectos | Evidencia humana resumida |
|---|---|---|---|---|
| `ba225718ca8800844510c4b12434640279eab94fc1a6532cca52ecb6fe9a9eaf` | limited | FAIL | BLUR | blur leve/movimiento |
| `ce656335c728fea86af9d558ef7882b851b3ebea0bbe9d409d352df721ca9bae` | limited | FAIL | BLUR, OVEREXPOSED | elementos poco apreciables |
| `318349461afc382b823e8b5c36ecb5ce785f0a6ad88b3c9daa5fa6d25384383e` | limited | FAIL | BLUR | borrosa |
| `b46e20fb9387c29a645db617c13bbfffcceffb3ceeba5ab27dfcb9cb6e2a6d31` | limited | FAIL | OBSTRUCTED_LENS | solo suelo, mala vista |
| `fa83a241abd4019038735a4b700d5b34993e1c856e0a3fbd24291c2a71715fa7` | limited | FAIL | BLUR | blur leve/movimiento |
| `d3e09fe1bbc2a222e65cb4b4c05ddb37f4e6e67677a7658871fba9c6311eb51b` | reject | FAIL | OBSTRUCTED_LENS, OVEREXPOSED | tras cristal, blur, escena no interpretable |
| `b98f93829b46b0daaacab773b9ab5d5611a8356d50d8797de857ac660cd65ea2` | limited | FAIL | BLUR, UNDEREXPOSED | muy oscura, sin elementos apreciables |

Los siete son TN bajo la reducción binaria. Sin embargo, dos `limited` se
consideraron después utilizables para cobertura geográfica: `limited` no equivale
necesariamente a imagen inútil para todos los componentes.

## 7. Diagnóstico específico de panorámicas

| Grupo | Total | PASS | FAIL | ABSTAIN | False-fail |
|---|---:|---:|---:|---:|---:|
| Panorámicas | 14 | 4 | 7 | 3 | 7/11 = 63,6 % |
| Convencionales | 60 | 44 | 13 | 3 | 6/50 = 12,0 % |

Diferencia: 51,6 puntos porcentuales.

Los siete `SEVERE_ARTIFACTS` son:

- panorámicos;
- humanos `acceptable`;
- severidad SEVERE;
- observabilidad FULL;
- outcome FAIL.

No existe ninguna panorámica humana negativa en D114.5. Por ello se puede afirmar
que la categoría está mal calibrada en esta muestra, pero no cuánto riesgo tendría
abstener ante un artefacto real severo en una panorámica.

### Distinciones visuales pendientes

El diagnóstico causal debe separar:

| Fenómeno | ¿Defecto por sí mismo? | Criterio propuesto |
|---|---|---|
| Curvatura/deformación equirectangular normal | No | Esperable por proyección; escena continua e interpretable |
| Discontinuidad de stitching | Sí | Objetos cortados/duplicados o líneas incompatibles en una costura |
| Compresión | Solo si material | Bloques/ringing que eliminan detalle necesario |
| Blur | Según extensión | SEVERE solo si impide reconocer estructura dominante |
| Sobreexposición local | No necesariamente | Zona acotada; resto de escena interpretable |
| Sobreexposición global | Sí si hay pérdida | Pérdida extendida de información relevante |
| Oclusión | Según extensión | SEVERE si impide interpretar la escena, no por presencia parcial |

Este entorno no permitió interpretar píxeles adjuntos. No se inventa una
clasificación visual. Se preparó el schema
`schemas/d1146_visual_diagnostic_review.schema.json` para revisar los 26 casos
núcleo: 13 falsos FAIL, 6 ABSTAIN y 7 negativas, sin duplicados entre grupos.

## 8. Análisis de sobreexposición

`OVEREXPOSED` aparece en diez vistas:

- ocho humanas `acceptable`;
- una `limited`;
- una `reject`;
- ocho FAIL y dos ABSTAIN;
- cuatro panorámicas;
- seis falsos FAIL.

No debe convertirse todo OVEREXPOSED en PASS o ABSTAIN: los dos negativos también
contienen esa etiqueta y están corroborados por BLUR u OBSTRUCTED_LENS.

En las 24 cache-only con métricas CPU:

- una vista ABSTAIN/OE tiene `bright_fraction=0,000159`;
- otra panorama ABSTAIN/OE tiene `bright_fraction=0,003923`;
- dos vistas PASS tienen `bright_fraction≈0,0528`;
- la mayor fracción, `0,109121`, se clasificó LOW_CONTRAST, no OE;
- una vista acceptable FAIL/OE tiene `bright_fraction=0,101635`.

La decisión OE no es monotónica con clipping global. La explicación plausible es
que el modelo responde a regiones locales, contraste o contenido brillante, pero
eso no está localizado en el output y no puede demostrarse causalmente.

## 9. Capas del problema

### 9.1. Interpretación visual del VLM

Evidencia: siete SA exclusivamente panorámicos y varios OE no alineados con
clipping global. Sugiere sensibilidad a proyección/contenido, no demuestra el
mecanismo interno.

### 9.2. Definiciones ambiguas

`SEVERE_ARTIFACTS` agrupa stitching, compresión, corrupción y posiblemente
deformación normal. `OVEREXPOSED` no diferencia local/global ni pérdida material.
El contrato no exige localización o extensión.

### 9.3. Calibración de severidad

El modelo asigna SEVERE a 20 vistas. Trece son humanas acceptable. LIMITED se usa
en seis vistas, todas acceptable, lo que muestra que el estado intermedio existe
pero está infrautilizado ante SA/OE/blur ambiguos.

### 9.4. Mapping host

D114 aplica `severity=SEVERE → FAIL` sin considerar tipo de defecto, formato o
corroboración. Es determinista y correcto respecto al contrato congelado, pero
amplifica toda sobreestimación de severidad.

### 9.5. Diagnóstico

La explicación mejor sustentada es una combinación de interpretación, categorías
demasiado amplias, calibración y mapping uniforme. No hay evidencia para culpar a
una sola capa.

## 10. Alternativas de rediseño

### A. Instrucciones visuales específicas

Propuesta:

- declarar que una panorámica equirectangular presenta deformación esperable;
- prohibir SA por curvatura, estiramiento periférico o seam visual benigno;
- reservar SA para discontinuidad/duplicación/corrupción que impida interpretar;
- exigir pérdida material para severidad SEVERE.

Ventajas: mínimo coste y misma llamada. Riesgos: prompt-only puede no corregir la
percepción; definición todavía sin localización. Cambio: nueva identidad de prompt
y protocolo, nunca reescritura D114.

### B. Separar defecto, extensión y severidad

D114 ya separa lista y severidad sintácticamente, pero no aporta extensión o
impacto. Una nueva observación podría añadir:

```text
extent = LOCAL | MULTIREGION | GLOBAL | UNKNOWN
scene_impact = NONE | LIMITED | BLOCKING | UNKNOWN
```

Ventajas: host decide por impacto observable, no por mera etiqueta. Riesgos:
contrato más complejo, potencial incoherencia y mayor presupuesto de tokens.
Requiere schema, XGrammar, replay y validación nuevos.

### C. Tratamiento explícito del formato

Propuesta: calcular `image_format=EQUIRECTANGULAR_2_TO_1 | CONVENTIONAL` desde
dimensiones/camera_type, sin GT o contexto geográfico, e incluirlo en la
instrucción. El host puede condicionar SA panorámico.

Ventajas: reproducible, gratuito y directamente relacionado con el sesgo.
Riesgos: aspect ratio no identifica siempre proyección; puede ocultar stitching
real. No debe convertir automáticamente en PASS.

### D. Política conservadora de abstención

Propuesta development-only:

- SA en panorama → ABSTAIN, salvo futura evidencia específica de impacto
  bloqueante;
- OE severo aislado → ABSTAIN;
- mantener FAIL cuando OE está corroborado por BLUR, UNDEREXPOSED u
  OBSTRUCTED_LENS severos;
- nunca cambiar estos casos directamente a PASS.

Ventajas: reduce daño de falsos rechazos y preserva seguridad. Riesgos: abstiene
10/14 panoramas en esta muestra y aún no hay negativos panorámicos.

### E. Sobreexposición material

Propuesta: definir por pérdida, extensión e interpretabilidad, no por presencia de
cielo, reflejo o región brillante. Opcionalmente usar señales CPU como contexto
descriptivo, nunca como etiqueta o decisión autónoma.

Ventajas: evita OE por brillo normal. Riesgos: CPU global no detecta exposición
local; umbrales derivados de D114.5 serían overfitting.

## 11. Simulaciones CPU retrospectivas

Artefacto marcado expresamente como post hoc:

```text
/tmp/opencode/d1146-retrospective-mapping-v1/simulation.json
SHA-256 bd8d1f9c8b907747c4a4f69b5751068514f84a6d5665d35c87936fb21454f812
```

| Mapping | PASS | FAIL | ABSTAIN | TP/FP/TN/FN | Coverage | False-fail |
|---|---:|---:|---:|---|---:|---:|
| D114 original | 48 | 20 | 6 | 48/0/7/13 | 91,9 % | 21,3 % |
| SA panorámico → ABSTAIN | 48 | 13 | 13 | 48/0/7/6 | 82,4 % | 11,1 % |
| Todo OE FAIL → ABSTAIN | 48 | 12 | 14 | 48/0/5/7 | 81,1 % | 12,7 % |
| Todo BLUR FAIL → ABSTAIN | 48 | 12 | 14 | 48/0/2/10 | 81,1 % | 17,2 % |
| Candidata conservadora C+D+E | 48 | 10 | 16 | 48/0/7/3 | 78,4 % | 5,9 % |

La candidata conservadora abstiene ante SA panorámico y OE severo no corroborado.
No cambia ningún caso a PASS. Su aparente mejora fue diseñada mirando estas
etiquetas y **no es validación**. Abstiene 10/14 panoramas y deja solo cuatro
panoramas decididos, todos positivos.

Las variantes OE/BLUR indiscriminadas pierden negativos verdaderos y no se
recomiendan.

## 12. Rediseño recomendado

La combinación más prometedora es **A + C + D + E**, con B como extensión
condicionada:

1. Prompt que define proyección normal, stitching real y pérdida material.
2. Entrada `image_format` calculada sin información geográfica.
3. SA panorámico ambiguo y OE no corroborado → ABSTAIN, nunca PASS.
4. FAIL preservado ante defectos severos corroborados y pérdida bloqueante.
5. Añadir `extent/scene_impact` solo si la revisión causal demuestra que el prompt
   y mapping no bastan.

Comparación:

| Criterio | Recomendación |
|---|---|
| Riesgo de aceptar defectuosas | Bajo: no relaja FAIL a PASS |
| Riesgo de rechazar útiles | Menor mediante abstención |
| Sensibilidad panorámica | Tratada explícitamente |
| Complejidad | Moderada; una llamada y metadata barata |
| Reproducibilidad | Alta; formato y mapping deterministas |
| Coste de inferencia | Igual a D114 por imagen |
| D113.1 | Compatible: conserva PASS/FAIL/ABSTAIN/ERROR |
| D112 | Compatible fail-closed; ABSTAIN sigue no elegible |

No se recomienda modificar D114: queda baseline congelado. El rediseño necesita
identidad nueva, tests, schema/prompts según alcance y comparación pareada.

## 13. Evidencia diagnóstica pendiente

Antes de congelar el rediseño se debe revisar humanamente los 26 casos núcleo:

- 13 falsos FAIL;
- 6 ABSTAIN;
- 7 negativas.

Campos obligatorios:

- deformación panorámica normal;
- stitching real;
- compresión;
- blur;
- exposición local;
- exposición global;
- oclusión;
- interpretabilidad;
- conclusión y evidencia textual.

El reviewer no debe cambiar la etiqueta D111/D114.3 original. Esta revisión
diagnostica causa visual, no reemplaza la referencia de calidad.

## 14. Validación independiente posterior

### Disponibilidad local

La caché contiene 683 imágenes. 649 enlazan con el inventario D004+100 m:

| Tipo | Imágenes | Secuencias |
|---|---:|---:|
| perspective | 544 | 96 |
| equirectangular | 104 | 9 |
| cylindrical | 1 | 1 |

Tras excluir las 74 vistas development quedan 588 enlazadas. Tras excluir además
**todas sus secuencias**, quedan:

- 289 imágenes;
- 261 perspective de 66 secuencias;
- 27 equirectangular de solo 4 secuencias independientes;
- 1 cylindrical.

El volumen convencional es suficiente. El estrato panorámico independiente es
insuficiente para el objetivo recomendado de ocho secuencias. No debe inflarse el
denominador usando muchas vistas correlacionadas de esas cuatro secuencias.

### Protocolo por fases

1. **Ledger metadata-only:** excluir hashes y secuencias development sin abrir
   predicciones o GT.
2. **Selección:** máximo una escena primaria por secuencia; panorama/convencional
   y señales CPU como estratos, no labels.
3. **Anotación ciega:** dos revisores y adjudicación; calidad, defecto, extensión,
   impacto y observabilidad.
4. **Freeze:** imágenes, hashes, anotaciones, prompt, contrato, mapping y gates.
5. **Inferencia one-shot:** una carga, una llamada por imagen, cero retries.
6. **Evaluación:** abrir labels tras commit; métricas por secuencia y formato.

### Tamaños

| Opción | Escenas | Panorama independiente | Convencional | Uso |
|---|---:|---:|---:|---|
| Local mínima | 24 | 4 secuencias | 20 secuencias | Piloto técnico, no promoción |
| Recomendada | 40 | ≥8 secuencias | ≥32 secuencias | Gate controlado |

La opción recomendada requiere nuevas panorámicas autorizadas o demostrar que
otras fuentes cacheadas no usadas aportan secuencias independientes. No se
descargan en D114.6.

### Negativas

Predeclarar al menos:

- 12 negativas técnicas reales;
- 4 panorámicas con defectos reales, procedentes de ≥4 secuencias;
- blur/movimiento, oscuridad, sobreexposición global, lente obstruida, oclusión,
  stitching y compresión;
- referencias `limited` y `reject` separadas.

La selección no usa outputs del modelo. Si la anotación preliminar no alcanza
negativas, el experimento queda inconcluso; no se reetiquetan positivos.

### Gates predeclarados

- 100 % contractualmente válidos, 0 retries;
- false-pass count 0 sobre `reject`;
- unsafe-pass ≤10 %, informando Wilson;
- false-fail ≤15 %;
- brecha panorámica/convencional ≤15 puntos;
- al menos 12 negativas y cuatro panorámicas negativas;
- ninguna política seleccionada con el conjunto de evaluación;
- ninguna dimensión faltante alimenta D112.

### Parada

- contaminación de labels/GT/rankings;
- secuencias insuficientes;
- menos de 12 negativas;
- mismatch de identidad;
- primer retry o error sistémico;
- presión de recursos o runtime alterado.

## 15. Presupuesto GPU posterior

Medición D114.5: carga 91,8 s, latencia media 2,96 s, p95 3,82 s, CUDA
18,10/18,19 GB y RSS 18,58 GB.

| Campaña | Calls | Estimación central | Conservadora p95 | Techo propuesto |
|---|---:|---:|---:|---:|
| Local mínima | 24 | ~163 s | ~183 s | 300 s |
| Recomendada | 40 | ~210 s | ~245 s | 420 s |

Una sola carga, 96 tokens, XGrammar, cero retries y caché Triton D114.4. Si se
comparan dos políticas generativas serían 48/80 calls, pero no debe hacerse sobre
el test independiente. Primero se selecciona una candidata con development.

## 16. Riesgos

- Abstener en SA panorámico puede ocultar stitching severo real.
- Metadata de aspect ratio puede clasificar mal crops o formatos no estándar.
- Añadir campos aumenta fallos contractuales.
- CPU exposure no detecta regiones locales ni significado visual.
- La simulación post hoc sobreestima beneficio.
- Solo cuatro secuencias panorámicas independientes están disponibles localmente.
- Un único revisor originó D111/D114.3.
- Calidad técnica no equivale a utilidad geográfica.

## 17. Decisión

```text
NEEDS_MORE_DIAGNOSTIC_EVIDENCE
```

Razones:

1. El sesgo panorámico y la mala calibración SA/OE están demostrados.
2. No se ha distinguido humanamente proyección normal de stitching/compresión en
   los 26 casos núcleo.
3. No existe ninguna panorámica negativa en D114.5.
4. La simulación candidata fue diseñada post hoc.
5. Solo quedan cuatro secuencias panorámicas locales independientes.

Siguiente paso permitido: completar la revisión causal de 26 casos y congelar una
única candidata A+C+D+E para un piloto controlado. No se ejecuta automáticamente,
no se inicia D115 y no se modifica D112.
