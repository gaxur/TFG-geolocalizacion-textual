# D114.8: diagnóstico final y cierre del quality gate Mapillary

## 1. Resultado ejecutivo

D114.8 valida la revisión causal de 26 imágenes, la cruza con D114.5 y congela
una política conservadora exclusivamente offline. No modifica D114 ni sus
predicciones y no integra nada en D112 o runtime.

```text
DIAGNOSTIC_REVIEW_VALID_26_OF_26
AI_ASSISTED_REVIEW_NOT_FULLY_INDEPENDENT
BASELINE_D114_PRESERVED
CONSERVATIVE_POLICY_FROZEN_OFFLINE
FAIL_TO_PASS = 0
GPU_NOT_EXECUTED
CLOSE_WITH_CONSERVATIVE_POLICY
```

La política solo convierte FAIL ambiguos en ABSTAIN. Nunca genera PASS nuevo y
mantiene FAIL ante defectos graves corroborados o información incompleta.

## 2. Validación y congelación D114.7

JSON original:

```text
/tmp/opencode/d1147-human-review-delivery-v1/d1147-visual-diagnostic-submitted.json
SHA-256 a8bfaed29a96298497e95cbede2578a07a09bac370640ba1df7626aad5e17d11
```

Salida custodial:

```text
/tmp/opencode/d1147-human-review-validated-v1/review.json
SHA-256 8e0cc832815e317f478db6d02c20b1db78e398feaae359f63fe5404acd178777
```

Comprobaciones:

- 26/26 registros;
- aliases exactos y sin duplicados;
- 26 JPEG verificados por SHA y tamaño;
- schema submission válido;
- materialización alias→SHA exacta;
- schema causal D114.6 válido;
- campos y evidencia completos;
- cuatro atestaciones por alias en `false`;
- cero modificación o completado automático.

### Procedencia de la revisión

La revisión fue realizada por una persona, pero contó con asistencia de IA para
interpretar las imágenes y redactar/estructurar criterios. Por tanto:

```text
human_reviewer = true
ai_assistance_in_image_interpretation = true
fully_independent_human_annotation = false
```

Se utiliza como diagnóstico de desarrollo, no como referencia humana
independiente ni como test definitivo. Las etiquetas técnicas D111/D114.3
originales permanecen intactas.

## 3. Diagnóstico causal agregado

| Dimensión | Distribución |
|---|---|
| Conclusión | 6 proyección normal, 12 defecto no severo, 2 severo, 5 mixto, 1 incierto |
| Deformación panorámica normal | 10 presente, 16 no aplicable |
| Stitching | 3 limitado, 23 ninguno |
| Compresión | 2 limitada, 24 ninguna |
| Blur | 1 severo, 13 limitado, 12 ninguno |
| Sobreexposición local | 2 severa, 16 limitada, 8 ninguna |
| Sobreexposición global | 2 limitada, 24 ninguna, 0 severa |
| Oclusión | 1 severa, 24 limitada, 1 ninguna |
| Interpretabilidad | 19 completa, 7 parcial, 0 nula |

Por outcome D114 congelado:

| Outcome | Proyección normal | No severo | Severo | Mixto | Incierto |
|---|---:|---:|---:|---:|---:|
| FAIL | 4 | 10 | 2 | 4 | 0 |
| ABSTAIN | 2 | 2 | 0 | 1 | 1 |

Solo 2/20 FAIL revisados corresponden a conclusión `real_defect_severe`. La
severidad Qwen y el mapping `SEVERE→FAIL` sobrestiman de forma importante el
impacto técnico en este conjunto diagnóstico asistido.

## 4. Panorámicas y stitching

Las diez imágenes identificadas con deformación panorámica normal conservan
interpretabilidad completa. Seis se concluyen como `normal_projection_not_defect`,
tres presentan mezcla con stitching limitado y una se considera defecto real no
severo.

No se diagnosticó stitching severo. Esto explica retrospectivamente por qué
`SEVERE_ARTIFACTS` fue desproporcionado:

- el modelo confundió o sobredimensionó deformaciones/costuras;
- la categoría SA no distingue proyección normal, stitching limitado y corrupción
  bloqueante;
- la severidad SEVERE convirtió la ambigüedad en FAIL;
- el host amplificó esa severidad sin condicionar por formato.

No se afirma que toda panorámica esté libre de stitching severo. D114.5 no
contiene panorámicas humanas negativas y la revisión es asistida.

## 5. Sobreexposición

La revisión distingue:

- 16 sobreexposiciones locales limitadas;
- 2 locales severas;
- 2 globales limitadas;
- 0 globales severas.

La mayoría de los cielos brillantes, flares o reflejos no impiden interpretar la
escena. `OVEREXPOSED` por sí solo no justifica FAIL. Los dos negativos humanos que
incluían OE conservan además evidencia corroborante:

- blur y pérdida parcial;
- obstrucción/reflejos tras cristal.

Por tanto, no se elimina OE ni se convierte en PASS. Solo se considera ambiguo
cuando no está corroborado por BLUR, UNDEREXPOSED u OBSTRUCTED_LENS.

## 6. Otros defectos

### Blur

Se diagnosticó un único blur severo y trece limitados. El blur severo permanece
FAIL bajo la política final. Convertir todo BLUR a ABSTAIN perdería cinco de las
siete negativas D114.5 y se rechaza.

### Oclusión

Solo una oclusión es severa: cámara orientada al suelo y una obstrucción extensa.
Permanece FAIL. La mayoría son peatones, vehículos o equipo de captura que no
impiden interpretar la escena.

### Compresión

Solo dos casos limitados, ninguno severo. No explica los siete SA panorámicos.

## 7. Capas responsables

La evidencia respalda una combinación:

1. **Interpretación visual:** sensibilidad a proyección y regiones brillantes.
2. **Categorías:** SA y OE carecen de extensión/localización.
3. **Severidad:** SEVERE se usa para defectos humanos no severos.
4. **Mapping host:** `SEVERE→FAIL` convierte sobreestimación en rechazo.

No se atribuye causalidad exclusiva a una sola capa.

## 8. Política conservadora congelada

Config:

```text
config/d1148_conservative_quality_policy.json
SHA-256 230a4249f3ff249ee5821a2074c1ead8feb6cd7beccdcbde93de2006da682acd
```

Implementación offline:

```text
research/conservative_quality_policy_d1148.py
SHA-256 3556ee7742cd5051e5989e5483c5c3dfa58f9f2df1465b489de83e0d462e6746
```

Reglas:

1. PASS, ABSTAIN y ERROR se conservan.
2. FAIL + panorama 2:1 + SEVERE_ARTIFACTS → ABSTAIN.
3. FAIL + OVEREXPOSED sin BLUR/UNDEREXPOSED/OBSTRUCTED_LENS → ABSTAIN.
4. Todo otro FAIL permanece FAIL.
5. Formato ausente o inválido conserva FAIL.
6. Nunca FAIL→PASS, ABSTAIN→PASS o ERROR→no-ERROR.

El formato se calcula por dimensiones (`width/height >= 1,9`) sin GT, posición,
candidato o ranking. El aspect ratio es un proxy documentado; no prueba
camera_type.

Estado:

```text
frozen_offline_not_integrated
```

D114 original permanece baseline inmutable.

## 9. Pruebas CPU

Tests deterministas cubren:

- preservación PASS/ABSTAIN/ERROR;
- SA panorámico → ABSTAIN;
- OE no corroborado → ABSTAIN;
- OE corroborado por BLUR/UNDEREXPOSED/OBSTRUCTED_LENS → FAIL;
- formato ausente → FAIL;
- imposibilidad de producir PASS nuevo;
- policy offline y sin promoción/runtime.

No se ejecutó GPU ni modelo.

## 10. Simulación retrospectiva

Artefacto:

```text
/tmp/opencode/d1148-final-diagnosis-v1/analysis.json
SHA-256 d0a158be308afdb4226f573cca02fd874fae859cc4aec11fe7e198c9c149a299
```

| Métrica | D114 | D114.8 retrospectiva |
|---|---:|---:|
| PASS | 48 | 48 |
| FAIL | 20 | 10 |
| ABSTAIN | 6 | 16 |
| TP/FP/TN/FN | 48/0/7/13 | 48/0/7/3 |
| Cobertura | 91,9 % | 78,4 % |
| False-fail decidido | 21,3 % | 5,9 % |
| Unsafe-pass | 0/7 | 0/7 |
| FAIL→PASS | 0 | 0 |

Los diez cambios son FAIL→ABSTAIN:

- siete SA panorámicos;
- tres OE no corroborados adicionales.

Los dos diagnósticos `real_defect_severe` permanecen FAIL. Las siete referencias
humanas negativas permanecen FAIL.

Esta mejora es retrospectiva, basada en development y en revisión asistida. No se
presenta como validación independiente ni como rendimiento esperado.

## 11. Decisión de cierre

```text
CLOSE_WITH_CONSERVATIVE_POLICY
```

Justificación:

- existe una regla pequeña, reproducible y fail-closed;
- no acepta automáticamente ningún caso adicional;
- reduce rechazos ambiguos mediante abstención;
- conserva defectos graves y negativos conocidos como FAIL;
- mantiene D114 baseline;
- es compatible con estados D113.1 y abstención D112;
- evita otro ciclo de anotación/GPU antes de avanzar el TFG.

Alcance limitado:

- offline/development;
- no validada independientemente;
- no integrada en D112 ni runtime;
- no apta para afirmar seguridad o paridad panorámica;
- revisión causal asistida por IA;
- solo siete negativas y ninguna panorámica negativa.

Si la política vuelve a fallar en fases posteriores, se usa fallback; no se reabre
esta línea automáticamente.

## 12. Camino corto hacia selección automática

### Paso 1 — Completar señales restantes

Continuar con relevancia estable y representatividad como dimensiones separadas,
sin score único y con fail-closed:

- quality D114 baseline + overlay D114.8 offline;
- relevance automática validada o NOT_ELIGIBLE;
- representativeness automática validada o NOT_ELIGIBLE;
- geometry guard ya disponible;
- ausencia/error/abstención en una dimensión impide selección automática.

No se inicia aquí D115; requiere instrucciones/autorización separadas.

### Paso 2 — Selector automático con alternativas

Construir S2-A sobre la infraestructura D113.1/D112 sin modificar D112 congelado:

1. intentar primera vista interior con todas las señales elegibles;
2. probar otras interiores de distinta secuencia;
3. probar exterior compatible solo bajo guard geométrico;
4. máximo una vista por candidato por defecto;
5. si ninguna pasa, `insufficient_visual_evidence`;
6. no rellenar slots con imágenes ABSTAIN/ERROR;
7. CT2L/rank/score permanecen intactos.

La menor cobertura D114.8 se compensa buscando alternativas, no promoviendo
imágenes ambiguas.

### Paso 3 — DialogueVPR fail-closed

Antes de runtime, comparar en development:

- S0 histórico;
- S2-H humano;
- S2-A automático conservador;
- misma pregunta/modelo/prompt y mismo panel.

Si falta evidencia visual fiable, usar pregunta textual/OSM o STOP. Nunca alterar
el ranking CT2L por ausencia visual.

### Paso 4 — DQ-Pilot

DQ-Pilot puede continuar cuando S2-A entregue paneles con:

- imágenes seleccionadas o insuficiencia explícita;
- calidad/relevancia/representatividad separadas;
- procedencia y hashes;
- cero slots rellenados con evidencia no elegible.

Primero evaluar grounding, discriminación, respondibilidad y presuposición de
preguntas; después, bajo protocolo separado, estudiar rankings. No entrenar ni
realimentar preguntas con GT.

### Paso 5 — Integración posterior

Solo una política promovida puede entrar opcionalmente y disabled-by-default:

- fallback completo;
- circuit breaker;
- cache read-only;
- no inferencia al startup;
- rankings CT2L invariantes;
- capability/status explícitos.

## 13. Criterios de parada

Esta línea de quality queda cerrada:

- no más revisión humana para D114;
- no más GPU para quality aislada;
- no tuning con D114.5/D114.7;
- no promoción automática;
- cualquier evidencia insuficiente produce fallback;
- reabrir solo ante fallo material del selector o decisión expresa.

## 14. Integridad

- D111–D114.7 y anotaciones originales intactas;
- cero GPU, cargas o inferencias;
- D112, DialogueVPR y FreeText-v1 no modificados;
- H38-H61 cerrado;
- DQ-Pilot no ejecutado;
- D098 y sesión activa intactos;
- sin commit, push, PR, merge o despliegue.
