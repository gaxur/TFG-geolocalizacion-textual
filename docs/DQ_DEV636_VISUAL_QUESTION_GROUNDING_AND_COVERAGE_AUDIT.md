# DQ-DEV.6.36: auditoría de grounding, cobertura y mejora prospectiva

## 1. Decisión

```text
VISUAL_V9_DESIGN_READY_FOR_REVIEW
```

La auditoría identifica una causa combinada: cobertura runtime escasa, selección
sin contraste perceptual, duplicación/saliencia de la descripción en el prompt,
schema estructural sin grounding visual y desobediencia del modelo. El gate evitó
publicar la pregunta insegura.

No se ejecutaron modelos, descargas, GT o H38-H61.

## 2. Cadena causal H28/E0

```text
Qwen E0 congelado
→ CT2L real 253
→ catálogo runtime de 12 candidatos
→ panel ranks 12/14/17/76
→ prompt V8 con descripción original duplicada
→ raw ASK de 206 tokens
→ rechazo V6 por relación espacial
→ raw preservado, publicación NONE
```

Ranking: `7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6`.
Raw: `cfeaa97377d044cafe1c998d80a414f54a9f4425d55ab24b1685887bee60a7ed`.

Pregunta raw no publicada:

> ¿Hay un paso de peatones con franjas blancas delante de mí y, a mi izquierda, una farmacia con dos letreros que dicen 'Farmacia'?

El raw seleccionó C1/I1 y C2/I2. V6 rechazó
`question:spatial_relation_requires_separate_evidence_contract`. El análisis V8
adicional detecta relación de cámara, texto exacto y comercio mutable.

## 3. Inspección perceptual

La pasarela actual no admite entrada de imagen y devolvió `Cannot read image` para
las cuatro vistas. No se realizó una inspección nueva y no se presentan metadatos
como grounding visual.

Existe evidencia perceptual versionada anterior:

- I1 `168740668486634`: CASE-01 no observó letrero de farmacia; grounding,
  presuposición y discriminación FAIL. D112 la considera evidencia insuficiente.
- I2 `325716336550397`: D111 la acepta con geometría limitada; CASE-03 describe
  calle/fachadas, no la configuración farmacia/paso.
- I3 `284824823192165`: D111 la acepta con geometría supported; CASE-03 describe
  plaza, fachadas rojizas y arcadas.
- I4 `882691960559237`: D111 la acepta como entorno estable/representativo y
  geometría supported; no existe aquí descripción perceptual independiente nueva.

Se preparó un paquete diagnóstico ciego de las cuatro imágenes en
`/tmp/opencode/dq-dev637-v9a-readiness-v2/blind-diagnostic-review/`. Conserva la
pregunta raw como no publicada y deja la rúbrica vacía.

## 4. Cobertura runtime

| Top-K | Cubiertos | Tasa |
|---:|---:|---:|
| 5 | 0 | 0 % |
| 10 | 0 | 0 % |
| 20 | 3 | 15 % |
| 50 | 3 | 6 % |
| 100 | 5 | 5 % |
| 253 | 12 | 4,74 % |

Posiciones cubiertas: 12, 14, 17, 76, 84, 103, 109, 117, 121, 168, 208 y 223.
No hay SHA duplicados; hay tres secuencias repetidas. Ocho proxies son interiores
y cuatro exteriores compatibles.

`no_visual_catalogue_entry` significa ausencia del catálogo congelado, no ausencia
real en Mapillary.

## 5. Inventario y review existente

D110 cubre 18 candidatos históricos, no los 253. D112 aceptó:

| Top-K | Candidatos D110 | D112 aceptados |
|---:|---:|---:|
| 10 | 0 | 0 |
| 20 | 3 | 2 |
| 50 | 7 | 5 |
| 100 | 10 | 8 |
| 253 | 18 | 13 |

Para los cuatro candidatos del panel existían respectivamente 56/77/224/310
imágenes inventariadas y 26/41/61/55 cacheadas. D112 acepta I2, I3 e I4; rechaza
I1 por decisión humana final no aceptada.

Estados distinguibles:

- inventory-only;
- cache verificada;
- review humana accept/reject/review;
- selección D112 o evidencia insuficiente;
- entrada en catálogo runtime.

No puede demostrarse “no existe en Mapillary” a partir de ausencia local.

## 6. Ampliación progresiva

Cache actual: 683 JPEG, 87,64 MB, media 128 KB.

- Top-10: 0 aceptados; requiere auditoría metadata de los diez candidatos.
- Top-20: 2 aceptados; no alcanza objetivo preferido 4.
- Top-50: 5 aceptados; permite panel de cuatro sin candidatos profundos.
- Adaptativa recomendada: Top-10 → Top-20 → Top-50 y STOP/ABSTAIN si no alcanza
  mínimo 2 o no existe contraste fiable.

Estimación mínima de almacenamiento a una vista/candidato: Top-10 1,28 MB,
Top-20 hasta 2,31 MB adicionales y Top-50 hasta 5,77 MB. No incluye API, review,
metadata o retención. No se autorizan descargas en esta fase.

## 7. Prompt/schema/modelo

El prompt V8 tiene 3.463 caracteres y 459 palabras. En E0 la descripción aparece
dos veces, en `Descripción` y `Transcript`. “Farmacia” aparece cuatro veces,
“izquierda” y “delante” tres veces. Las prohibiciones compiten con observaciones
humanas muy salientes.

El schema V6 limita estructura/aliases, pero no demuestra visibilidad, contraste,
no redundancia o utilidad. El modelo copió hechos declarados por el usuario y
fusionó perspectiva/texto/comercio. El gate actuó correctamente.

La causa es combinada; no hay evidencia para atribuirla a un único componente.

## 8. Contrato de decisiones

Actualmente el raw ASK rechazado se proyecta legacy como ERROR. Científicamente se
deben separar:

```text
execution.status=SUCCEEDED
generation.action=ASK
validation.status=REJECTED
publication.action=NONE
final_outcome=VALIDATION_REJECTED
```

Se recomienda outcome v2 ortogonal y proyección legacy temporal, sin reescribir
artefactos históricos.

## 9. Diseño V9a

Cambios fundamentados:

1. panel adaptativo D112 accepted Top-10/20/50;
2. no usar evidencia insuficiente/rechazada;
3. mínimo dos candidatos, objetivo cuatro;
4. descripción original una sola vez y marcada como contexto, no píxeles;
5. prohibir confirmar hechos ya afirmados;
6. pedir un único contraste nuevo, permanente y visible;
7. STOP/ABSTAIN ante evidencia insuficiente;
8. gate de `a mi izquierda/derecha`, `delante/detrás de mí`;
9. gate de redundancia sensible a negación;
10. outcome v2 para rechazo frente a fallo técnico.

Hipótesis no verificadas: prompt corto mejora obediencia, Top-50 accepted mejora
grounding, más vistas ayudan discriminación. Deben evaluarse.

No recomendados: templates, fallback host, reescritura, ASK obligatorio, GT,
reranking o complejidad schema adicional antes de probar V9a mínima.

## 10. Evaluación prospectiva

Primero calidad de pregunta V8/V9a con mismo checkpoint/presupuesto/panel congelado
y revisión ciega. Después, solo preguntas aprobadas entran en FreeText-v1 y se
mide el último ranking producido. Métricas: ASK/STOP/ABSTAIN, rechazo, fallo
técnico, grounding, presuposición, contestabilidad, discriminación, temporalidad,
latencia, tokens, memoria, cobertura y, post-freeze, Recall/GeoRecall.

H28 no es confirmación independiente. H26-H37 informó el diseño y H38-H61 sigue
sellado. Se necesita cohorte development nueva antes de afirmar mejora.

## 11. Plan priorizado

1. review humano del paquete diagnóstico;
2. outcome v2 y clasificador único;
3. auditoría metadata Top-10/20/50;
4. catálogo D112 accepted congelado;
5. prompt/gate V9a mínimos;
6. CPU/validate-only;
7. freeze V9a;
8. evaluación en nueva cohorte development;
9. diálogo/geografía después.

## 12. Limitaciones

Sin inspección pixel actual, sin GT, D110 parcial 18/253, D112 parcial, costes de
descarga no medidos y n=1 H28. El análisis no demuestra mejora V9a.
