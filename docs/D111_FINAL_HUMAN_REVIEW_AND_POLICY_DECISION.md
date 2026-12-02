# D111: resultado humano final y recomendación de política Mapillary

## 1. Resultado ejecutivo

La revisión humana D111 queda validada tras una rectificación autorizada de un
error de cumplimentación. La corrección no constituye una nueva revisión visual:
solo cambia `coverage_status` de `KF67767F51E` a
`insufficient_visual_evidence`, coherente con sus decisiones `review/reject/reject`.

La comparación development favorece una **política híbrida basada en S2**:

1. priorizar una vista interior estricta que supere calidad, relevancia,
   representatividad y compatibilidad;
2. permitir una exterior solo si es única, cercana, orientada hacia la celda y
   respaldada visualmente;
3. declarar `insufficient_visual_evidence` si ninguna vista es fiable;
4. añadir una segunda vista únicamente de forma adaptativa cuando se haya
   comprobado que complementa la primaria seleccionada.

No se recomienda S1 pura porque reduce cobertura aceptada de 13 a 12 candidatos.
No se recomienda S3 global: conserva 13/18 y, bajo una comparación conservadora
alineada con la primaria S2, solo 1 candidato obtiene una segunda vista realmente
complementaria, a cambio de duplicar el techo de tokens visuales.

S2 no demuestra todavía que Qwen3-VL genere mejores preguntas. Mejora el perfil
humano de las vistas seleccionadas en esta muestra development; su efecto sobre
ASK/STOP, discriminación y respondibilidad requiere D112.

## 2. Rectificación autorizada

### 2.1. Artefactos originales preservados

| Artefacto | SHA-256 |
|---|---|
| Fase 1 bloqueada | `f8f76c68090b5dcc295b803817bafb05b0b4e760b444b98a5432cdd86827eb84` |
| Fase 2 original | `eaede4f2cee9cc4644b6e0e46310790cb16317b76ea0f9d27dcf4d6593d5545b` |

Ambos permanecen 0444 e intactos.

### 2.2. Cambio único

```text
/records/9/coverage_status
accepted_multiview -> insufficient_visual_evidence
```

No se modificaron decisiones individuales, geometría, justificaciones,
referencias, timestamps ni compromiso de fase 1.

Artefactos derivados:

| Artefacto | SHA-256 |
|---|---|
| Fase 2 v2 | `6430e0433a6eb69708b595774ad885d77b8c48d3a0866566b99e49729db9e86f` |
| Reporte de rectificación | `2c439f9842a3ca4c2a5cdd354bf6d1dc2b2772b3d166873ecf7a7a6d50521abd` |

Report ID:
`d111-rectification-sha256-4519ace001851962a823ec95125117c23a5464d3c6abcabc996ecd1249ce58fd`.

## 3. Validación definitiva

La fase 2 v2 pasa:

- JSON Schema D111;
- fixture exacto de 18 candidatos y 50 vistas;
- vínculo al compromiso inmutable de fase 1;
- conjunto exacto fase 1/fase 2/package;
- justificación de todos los cambios reales;
- correspondencia de `changed_after_geometry`;
- coherencia `coverage_status` con el número de vistas `accept`;
- ausencia de duplicados o pérdidas.

Resultado del validador:

```text
phase1 = valid_locked
phase2 = valid_reviewed
privacy_leaks = 0
```

Compromiso fase 1, preservado:
`sha256:6b02ebf2d972c5c48c28ea10789b1e246d838a2e41ff02099cf2859e438be1cb`.

## 4. Resumen de la revisión humana

### 4.1. Fase 1 ciega

| Dimensión | Resultado |
|---|---:|
| Vistas `accept` | 41 |
| Vistas `review` | 4 |
| Vistas `reject` | 5 |
| Calidad `acceptable` | 44 |
| Calidad `limited` | 5 |
| Calidad `reject` | 1 |
| Relevancia estable | 42 |
| Genérica utilizable | 6 |
| Irrelevante | 1 |
| No verificable | 1 |
| Representativa | 38 |
| Parcial | 10 |
| No representativa | 2 |
| Complemento `adds_information` | 26/32 |
| Redundante | 3/32 |
| No verificable | 2/32 |
| Conflicto | 1/32 |

Estos son juicios humanos sobre píxeles sin geometría.

### 4.2. Fase 2 geométrica

| Resultado | Conteo |
|---|---:|
| Decisión final `accept` | 29 |
| Decisión final `reject` | 20 |
| Decisión final `review` | 1 |
| Geometría `supported` | 15 |
| Geometría `limited` | 31 |
| Geometría `unverifiable` | 4 |
| Candidatos `accepted_multiview` | 11 |
| Candidatos `accepted_single_view` | 2 |
| Candidatos insuficientes | 5 |
| Cambios fase 1 -> fase 2 | 16 |

Los 15 casos `supported` terminaron `accept`. Los cuatro `unverifiable`
terminaron `reject`. Entre los 31 `limited`: 14 accept, 16 reject y 1 review.

Los cambios se debieron principalmente a distancia/ausencia de una vista útil de
la celda. Hubo un cambio positivo: una interior visualmente algo borrosa pasó de
review a accept por su buena proximidad, conservando la limitación.

## 5. Geometría automática frente a decisión humana

Esta sección no convierte geometría automática en verdad visual.

### 5.1. Interior y exterior

| Tipo automático | Vistas | Accept | Reject | Review | Tasa accept |
|---|---:|---:|---:|---:|---:|
| Interior estricta | 27 | 25 | 2 | 0 | 92,6 % |
| Exterior proxy | 23 | 4 | 18 | 1 | 17,4 % |

Las cuatro exteriores aceptadas estaban a 2,65-14,97 m de la superficie, todas
con orientación hacia el centro <=90 grados y juicio humano representativo. Las
exteriores rechazadas estaban a 18,07-97,25 m; mediana 56,02 m. El único review
exterior estaba a 48,96 m.

La separación observada sugiere estudiar un guard de 15 m en D112. No es un
umbral general validado: procede de 23 vistas exteriores development y debe
predeclararse como hipótesis.

### 5.2. Orientación

| Banda | Accept / total | Interpretación |
|---|---:|---|
| `away_gt90` | 12/13 | Principalmente cámaras interiores; mirar fuera del centro no invalida una interior. |
| Panorámica | 7/10 | Útil, pero no garantiza representatividad. |
| Hacia centro <=45 | 2/6 | Orientación sola insuficiente. |
| Hacia centro <=90 | 8/21 | Orientación sola insuficiente. |

No se debe imponer heading hacia centro a interiores. Para exteriores, orientación
es necesaria pero no suficiente.

### 5.3. Ambigüedad

De las 29 vistas aceptadas, 17 aparecen `spatially_ambiguous` en el ámbito fijo de
18 celdas y 12 `spatially_unique`. La mayoría de ambiguas aceptadas son interiores
en celdas próximas. Esto confirma que la ambigüedad de cono/celda no debe actuar
como rechazo automático de una cámara interior, pero debe registrarse porque
limita su capacidad discriminativa entre celdas vecinas.

## 6. Simulación S0-S3

### 6.1. Dos resultados distintos

El simulador contractual base produjo:

| Política | Cobertura | Vistas |
|---|---:|---:|
| S0 presencia histórica | 18/18 | 18 |
| S1 humana | 12/18 | 12 |
| S2 humana | 13/18 | 13 |
| S3 hasta dos accept | 13/18 | 24 |

S0=18 solo expresa que D109 tenía una imagen por candidato. No es cobertura
humana aceptada y no se usa para recomendar.

El análisis de decisión recalcula S0 con `final_decision=accept` y endurece S3:
la segunda vista debe estar aceptada y marcada `adds_information` respecto de la
misma primaria elegida.

### 6.2. Comparación humana alineada

| Política | Candidatos cubiertos | Insuficientes | Vistas | Interior / exterior | Perfil seleccionado | Tokens/panel |
|---|---:|---:|---:|---:|---|---:|
| S0 histórica aceptada | 13 | 5 | 13 | 12 / 1 | 12 acceptable, 1 limited; 12 representative, 1 partial | 2.816 |
| S1 interior estricta | 12 | 6 | 12 | 12 / 0 | 11 acceptable, 1 limited; 12 representative | 2.816 |
| S2 híbrida | 13 | 5 | 13 | 11 / 2 | 13 acceptable; 13 representative; 10 supported, 3 limited | 2.816 |
| S3 adaptativa estricta | 13 | 5 | 14 | 12 / 2 | 14 acceptable y representative | hasta 5.632 |

Los seis candidatos del estrato sin interior:

- S0/S2/S3 cubren 1 y dejan 5 insuficientes;
- S1 cubre 0.

### 6.3. Diferencias

S2 frente a S0:

- misma cobertura 13/18;
- sustituye dos originales por alternativas mejor priorizadas;
- elimina la vista limitada/parcial del conjunto seleccionado;
- aumenta geometría `supported` de 9 a 10;
- selecciona dos exteriores, ambas aceptadas y representativas.

S2 frente a S1:

- recupera un candidato mediante exterior válida;
- conserva calidad/representatividad perfectas en las 13 seleccionadas;
- evita declarar cubiertas cinco celdas sin evidencia exterior suficiente.

S3 frente a S2:

- no aumenta cobertura;
- solo un candidato tiene una segunda vista `accept + adds_information` relativa
  a la primaria S2 elegida;
- añade una vista interior supported;
- el techo de tokens se duplica si se reserva multivista globalmente.

Aunque fase 1 marcó 26 alternativas `adds_information`, esa etiqueta era relativa
a la primera vista presentada, no necesariamente a la primaria que S2 elegiría.
No se infiere complementariedad transitiva.

## 7. Casos insuficientes

Quedan cinco candidatos sin ninguna vista final aceptada:

```text
KED7F86F030
K2FDDBEBA4A
KF67767F51E
KF1F7A5FFA6
KB792238AEB
```

No deben eliminarse de CT2L. El selector debe emitir
`insufficient_visual_evidence`; si el panel no ofrece un contraste seguro, el
questioner debe poder usar STOP.

## 8. Política recomendada

### S2 jerárquica con multivista adaptativa excepcional

No se recomienda S1 pura, S3 global ni la policy histórica greedy. Se recomienda:

1. **Interior estricta primero**, pero solo si supera quality/relevance/
   representativeness; interior no es aceptación automática.
2. Entre accept, ordenar por calidad, representatividad, relevancia y
   compatibilidad humana/automatizable antes de distancia/score proveedor.
3. **Exterior solo como fallback**:
   - única frente al ámbito congelado;
   - heading disponible o panorámica;
   - orientada hacia la celda <=90 grados;
   - distancia superficial pequeña;
   - sin warning técnico;
   - representatividad demostrada por el quality/representativeness gate.
4. Proponer 15 m como guard development inicial para exteriores, con estado
   `PROPUESTA_DERIVADA_D111`; validar antes de promoverlo.
5. Si ninguna vista pasa: `insufficient_visual_evidence`, candidato CT2L intacto.
6. **Segunda vista no por defecto**. Solo cuando:
   - primaria aceptada;
   - segunda aceptada;
   - secuencia/perspectiva distinta;
   - no duplicada perceptualmente;
   - complementariedad evaluada respecto de esa primaria;
   - aporta información necesaria para una pregunta concreta.
7. Mantener máximo dos vistas; tres no justificadas.

## 9. Impacto esperado

Resultados observados:

- mejor perfil humano de las vistas S2 frente al histórico con la misma cobertura;
- exclusión explícita de cinco candidatos sin evidencia fiable;
- bajo rendimiento de exteriores alejadas;
- escaso beneficio de multivista global.

Hipótesis pendientes:

- S2 podría reducir preguntas basadas en proxies débiles;
- podría aumentar STOP apropiados;
- podría mejorar grounding/discriminación del questioner;
- una segunda vista adaptativa podría ayudar en casos concretos.

Nada de ello se ha probado con Qwen3-VL en D111. No hay métricas de preguntas ni
geolocalización en esta fase.

## 10. Propuesta D112

D112 debería implementar **solo offline** `MapillaryEvidenceSelectorV2`:

- policy/schema con jerarquía interior/exterior/insuficiencia;
- guard exterior 15 m como parámetro development, no decisión aceptada;
- calidad/representatividad por annotations congeladas para fixture y puerto
  desacoplado para futuro gate;
- matching global de IDs;
- una vista por defecto;
- segunda vista adaptativa opcional y deshabilitada;
- salida `selected | insufficient_visual_evidence` sin tocar ranking;
- simulación pareada sobre D111;
- tests CPU y cero integración FreeText-v1.

Después, si se aprueba, un piloto de questioner compararía con el mismo prompt V1:

```text
selector D109 + V1
frente a
selector D112/S2 + V1
```

Así se separa selección de imágenes de prompt. Cualquier inferencia Qwen3-VL
requerirá autorización independiente posterior.

## 11. Limitaciones

- un solo revisor humano;
- 18 candidatos development muy reutilizados;
- 50 vistas cacheadas, no universo completo;
- umbral 15 m derivado retrospectivamente;
- labels de complementariedad relativas al orden mostrado;
- ambigüedad sobre 18 celdas, no catálogo completo;
- sin inferencia del questioner;
- sin respuestas de usuarios ni mejora de ranking;
- sin evaluación independiente.

## 12. Verificación final

- Rectificación estructural única: PASS.
- Schema/validador fase 1 y fase 2 v2: PASS.
- Simulación reproducida byte-exacta: PASS.
- Análisis reproducido byte-exacto: PASS.
- 140 tests y 4 subtests D106-D111/Mapillary: PASS.
- `py_compile`: PASS.
- `git diff --check`: PASS.
- Contenedores `atlas-app`: healthy; health live/ready: PASS.
- Sesión activa: `waiting_user`, E2, pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.

No se ejecutó GPU, VLM, descarga, GT, H38-H61, reranking, DQ-Pilot, despliegue o
integración. El selector real sigue sin modificar.
