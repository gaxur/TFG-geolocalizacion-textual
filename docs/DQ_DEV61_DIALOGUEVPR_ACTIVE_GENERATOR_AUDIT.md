# DQ-DEV.6.1-AUDIT: generador activo de preguntas DialogueVPR

## 1. Decisión

```text
DIALOGUEVPR_DETERMINISTIC_ACTIVE_CONFIRMED
```

La decisión se aplica a las dos trayectorias DialogueVPR reales auditadas:

- H26 development ejecutó un selector determinista basado en ranking CT2L y
  evidencia positiva OSM/F3.
- D098 FreeText application tiene configurado y ejecutó otro selector
  determinista, más amplio, también basado en ranking CT2L y OSM/F3.

No son la misma política exacta. D098 está actualmente detenido junto con los
contenedores Atlas; “activa” significa política configurada y demostrada en su
sesión persistida, no un proceso actualmente en ejecución.

Qwen3-VL-8B no generó las preguntas de H26 ni de D098. La rama visual está
implementada como verificación posterior de una pregunta ya seleccionada, pero
no existe evidencia de una llamada visual geográficamente elegible dentro de una
sesión DialogueVPR real. DQ-Pilot no está implementado.

## 2. Generador realmente implementado

### 2.1 Núcleo determinista compartido

El selector base está en:

```text
src/tfg_phase0/interactive_dialogue.py
```

Componentes principales:

- `DialoguePolicyConfig`, líneas 74–88;
- `F3EvidenceIndex`, líneas 331–415;
- `cluster_ranked_candidates()`, líneas 457–505;
- `select_question_intent()`, líneas 508–546.

El flujo toma los primeros 20 resultados del ranking CT2L, transforma sus
coordenadas a EPSG:25830, agrupa candidatos a 75 m y agrega las features OSM/F3
positivas de cada hipótesis espacial.

Entradas del selector:

- orden y pertenencia del Top-20 CT2L;
- IDs y coordenadas de los candidatos;
- asociaciones positivas OSM/F3;
- texto humano y features ya mencionadas;
- familias ya preguntadas;
- umbrales de policy.

No usa directamente:

- el valor absoluto de `cosine_similarity` como probabilidad;
- ground truth;
- referencia geográfica;
- fotografías Mapillary;
- outputs Qwen3-VL.

La regresión `tests/test_dialogue_question_adaptivity_audit.py` demuestra que
cambiar la escala de scores sin cambiar el orden no cambia la pregunta, mientras
que cambiar los candidatos del Top-20 sí puede cambiar la familia seleccionada.

### 2.2 Evidencia OSM/F3

`F3EvidenceIndex` carga objetos y asociaciones verificando checksums. Solo se
aceptan geometrías válidas y relaciones espaciales positivas. La ausencia de una
asociación no se interpreta como contradicción ni como falta de visibilidad.

Familias base:

```text
monument church square intersection park commercial
```

OSM/F3 acredita existencia/asociación cartográfica, no que el usuario pueda ver
el elemento. Esta limitación es relevante porque las plantillas preguntan por
observabilidad.

## 3. Variante H26

### 3.1 Implementación

Orquestador:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/
src/tfg_phase0/dialogue_en_cartographic_integration.py
```

Clase:

```text
AdaptiveEnCartographicDialogueOrchestrator
```

Métodos relevantes:

- `start()`, líneas 51–52;
- `answer()`, líneas 53–66;
- `_select()`, líneas 68–71.

Selección:

```text
ranking CT2L actual
→ Top-20 y clustering 75 m
→ OSM/F3 positivo
→ select_question_intent()
→ plantilla determinista
```

La utilidad de `select_question_intent()` prioriza:

```text
(specificity, balance, rank_weight, -osm_ref_count)
```

La especificidad fija domina:

```text
monument 6 > church 5 > square 4 > intersection 3 > park 2 > commercial 1
```

Pregunta generada:

```text
Sin cambiar de posición, ¿puedes ver {label}?
Responde sí, no o no puedo comprobarlo.
```

El executor real fuerza `allow_qwen_question=False` en:

```text
backend/atlas_api/dialogue_executor.py
```

Por tanto, Qwen no selecciona ni redacta las preguntas H26 ejecutadas.

### 3.2 Flujo iterativo real

```text
descripción ES
→ Qwen3-8B textual en_cartographic
→ CT2L exhaustivo 253
→ selector determinista CT2L/F3
→ pregunta
→ respuesta humana
→ parser determinista y claim
→ nueva acumulación ES
→ nueva inferencia Qwen3-8B
→ nueva recuperación CT2L
→ siguiente pregunta
```

Una respuesta informativa crea un claim y provoca una nueva reformulación y una
nueva recuperación. Una respuesta no informativa no obliga a recuperar de nuevo.

Después de la tercera respuesta H26 materializa ES3 y termina sin EN3/E3.

### 3.3 Evidencia histórica

Artefacto canónico:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/
dialogue-development-h26-corrected-v1/H26-final-state.json
SHA-256 4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb
```

Secuencia demostrada:

| Turno | Familia | Ranking de entrada | Evidencia |
|---:|---|---|---|
| 1 | monument | A3/E0 `00b79c9e…f7fe` | refs OSM `node/...`, `way/...` |
| 2 | church | A3/E1 `cd5b20b0…6afb` | refs OSM específicas |
| 3 | park | A3/E2 `beb80fe9…5a08` | `way/1332177249` |

El estado contiene pregunta, hash del ranking de entrada, hipótesis soportadas y
desconocidas, refs OSM, respuesta literal y claim. Declara GT, referencias, VLM y
red no utilizados.

Clasificación H26:

```text
implementada: sí
integrada: sí
configurada activa: sí
ejecutada: sí
generador: determinista
Qwen3-VL calls: 0
```

## 4. Variante D098 FreeText

### 4.1 Configuración activa demostrada

Factory:

```text
backend/atlas_api/main.py:71–98
```

Executor:

```text
backend/atlas_api/dialogue_freetext_executor.py
```

Selector:

```text
src/tfg_phase0/dialogue_freetext_v1.py
select_freetext_question(), líneas 47–92
```

El executor configura explícitamente:

```text
allow_qwen_question = false
enable_controlled_rewrite = false
```

La policy está enlazada al perfil aprobado D098:

```text
runtime/freetext-application/freetext-application-pgx-20261116-v2.json
config/freetext_application_approval_d098.json
```

D098 prohíbe GT, referencias, VLM, red, retries y H38–H61.

### 4.2 Selector D098

Usa las mismas bases CT2L/F3, pero no es el selector H26.

Entradas:

- ranking CT2L actual;
- Top-20 y clustering 75 m;
- F3 positivo;
- descripción original;
- respuestas literales anteriores;
- familias usadas;
- policy.

Permite:

- preguntas cerradas sobre monumento, iglesia, plaza, parque y comercio;
- relaciones abiertas entre features ya mencionadas por el humano;
- rasgos o nombres distintivos;
- proximidad cualitativa;
- relaciones egocéntricas si el humano introdujo ese marco.

Utilidad cerrada:

```text
(question_type_priority, balance, rank_mass, specificity, -ref_count)
```

La prioridad de tipo y equilibrio precede a la especificidad. Las preguntas
abiertas de relación pueden tener prioridad superior a las cerradas.

La formulación final también es determinista. El frontend declara explícitamente
que el perfil activo no usa Mapillary ni Qwen3-VL para formular la pregunta:

```text
frontend/src/main.js:277–280
```

### 4.3 Flujo iterativo D098

```text
descripción + transcript literal
→ Qwen3-8B textual
→ descripción inglesa cartográfica
→ CT2L exhaustivo 253
→ selector determinista FreeText/F3
→ pregunta
→ respuesta humana literal
→ nuevo transcript
→ nueva inferencia Qwen3-8B
→ nueva recuperación CT2L
→ siguiente pregunta
```

A diferencia de H26:

- no usa parser semántico para convertir respuestas en claims;
- una respuesta incierta también entra en el nuevo transcript y desencadena
  Qwen + CT2L;
- después de la tercera respuesta reserva y ejecuta E3 antes de cerrar.

### 4.4 Ejecución real persistida

Sesión:

```text
freetext-application-db8358ac-559c-441d-a0a0-a3cba6362c41
```

Estado persistido:

```text
waiting_user
pregunta 3
session SHA 7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da
```

Evidencia:

- tres llamadas Qwen3-8B completadas E0–E2;
- tres rankings CT2L exhaustivos E0–E2;
- dos respuestas humanas;
- tres preguntas deterministas;
- 19 eventos ordenados;
- cero retries;
- ningún evento visual/VLM.

Preguntas observadas:

1. relación abierta monumento ↔ plaza;
2. comercio/equipamiento;
3. parque/jardín.

Los hashes del volumen `atlas-app-state` permanecen preservados. Los contenedores
Atlas están actualmente detenidos, por lo que D098 no es un proceso activo.

Clasificación D098:

```text
implementada: sí
integrada: sí
configurada activa: sí en el perfil persistido
ejecutada: sí, E0–E2
runtime actual: detenido
generador: determinista FreeText
Qwen3-VL calls: 0
```

## 5. Papel exacto de Qwen3-8B textual

Qwen3-8B no selecciona la intención de pregunta en H26 ni D098.

Funciones reales:

- H26: acumulación española → `en_cartographic` por ronda;
- D098: transcript literal español → texto cartográfico inglés por ronda;
- opcionalmente existe una interfaz genérica de redacción de pregunta, pero está
  desactivada en ambos runtimes auditados.

Después de cada respuesta que el runtime considera procesable, el nuevo texto
Qwen alimenta una recuperación CT2L completa de 253 candidatos. No se limita a
reordenar el ranking anterior.

Los cambios de texto, hashes de ranking, Top-10 y scores entre E0–E2 de D098
demuestran recuperaciones nuevas. No demuestran mejora geográfica porque GT no se
consultó.

## 6. Papel exacto de Qwen3-VL-8B

Modelo buscado:

```text
Qwen/Qwen3-VL-8B-Instruct
revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
```

### 6.1 Verificador visual de diálogo

Implementación:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/
src/tfg_phase0/dialogue_visual_evidence.py
src/tfg_phase0/interactive_dialogue_visual.py
scripts/run_dialogue_visual_worker.py
scripts/qwen3_vl_dialogue_worker.py
```

La secuencia opcional es posterior a la pregunta:

```text
pregunta ya seleccionada
→ buscar imagen autorizada para esa familia
→ construir claim visual
→ Qwen3-VL supported/contradicted/unverifiable
→ registrar evidencia paralela
```

No selecciona la intención ni redacta la pregunta. La policy prohíbe que actualice
consulta o ranking; conflictos con la respuesta humana se registran sin sustituirla.

La sesión visual histórica tenía una imagen Mapillary autorizada solo para
`square`, pero sus preguntas fueron `monument`, `church`, `park`. Por tanto, no
se alcanzó la fase visual:

```text
models.vlm.calls = 0
visual_evidence = []
visual_attempt = null
```

### 6.2 Inferencia real demostrada

Sí existe una inferencia real Qwen3-VL en:

```text
results/generated/qwen3-vl-dialogue-worker-real-smoke-v8/
```

Usó una imagen sintética `synthetic-transport-v1` y clasificó un claim de formas
geométricas. El informe declara:

```text
worker_only = true
dialogue_session_executed = false
image_role = synthetic_transport_only
```

Demuestra el worker/verificador, no una política de preguntas DialogueVPR.

### 6.3 Reranking visual H26–H37

Qwen3-VL-8B también fue ejecutado en campañas visuales separadas de H26–H37:

```text
results/generated/mapillary/h26-h37-calibration-v1/
results/generated/mapillary/h26-h37-exploratory-v2/
```

Esas campañas verifican claims y aplican reranking visual/OSM. No generaron las
preguntas H26 y no están integradas en D098. No deben usarse como evidencia de
generación visual de preguntas.

## 7. Flujo reconstruido

### H26 ejecutado

```mermaid
flowchart LR
    ES[Descripción/ES acumulado] --> Q[Qwen3-8B textual]
    Q --> CT[CT2L exhaustivo 253]
    CT --> D[Selector determinista Top-20 + OSM/F3]
    D --> P[Pregunta plantilla]
    P --> H[Respuesta humana]
    H --> C[Parser y claim]
    C --> ES
```

### D098 ejecutado

```mermaid
flowchart LR
    T[Descripción + transcript literal] --> Q[Qwen3-8B textual]
    Q --> CT[CT2L exhaustivo 253]
    CT --> D[Selector FreeText determinista + OSM/F3]
    D --> P[Pregunta plantilla]
    P --> H[Respuesta humana literal]
    H --> T
```

Qwen3-VL no interviene en ninguno de esos dos loops demostrados.

## 8. Tabla de variantes

| Variante | Implementada | Integrada en flujo principal | Configurada activa | Ejecutada realmente | Evidencia / dependencia |
|---|---|---|---|---|---|
| H26 determinista | Sí | Sí, development | Sí para H26 | Sí | H26 final, E0–E2, preguntas/refs OSM |
| D098 determinista FreeText | Sí | Sí, aplicación | Sí en perfil persistido; runtime detenido | Sí, E0–E2 | volumen D098, eventos y rankings |
| DialogueVPR visual Qwen3-VL | Sí como verificación posterior | Parcial/opcional | No en H26 ni D098 | No en sesión elegible | calls 0; requiere familia-imagen coincidente |
| Híbrido de preguntas reglas+VLM | No demostrado | No | No | No | no selector consume output VLM |
| Reranking visual Qwen3-VL | Sí, separado | No en diálogo principal | Policy visual development congelada | Sí, campañas H26–H37 | no genera preguntas |
| DQ-Pilot oficial | No | No | No | No | faltan código/pesos/licencia/runtime |

## 9. DQ-Pilot

DQ-Pilot se cita como referencia científica de DialogueVPR, pero no hay:

- código propio o checkout adoptado;
- checkpoint congelado;
- licencia auditada para integración;
- configuración activa;
- inferencia H26–H37;
- resultados atribuibles al TFG.

La documentación del proyecto declara expresamente que el MVP está inspirado en
DialogueVPR y no reproduce DQ-Pilot, CMPL, SFT/GRPO o sus resultados.

Estado:

```text
implemented_locally = false
checkpoint_present = false
inference_authorized = false
```

## 10. Relación con H26–H37

La cohorte DQ-DEV preparada pretende continuar la variante H26 determinista:

```text
Qwen3-8B en_cartographic
→ CT2L
→ selector deterministic-positive-F3
→ pregunta plantilla
→ respuesta humana
```

H27 A0 ya está congelado, pero aún no existe A3/E0 ni pregunta. Las respuestas
H26 corresponden a preguntas de la policy H26 y solo son reutilizables dentro de
H26 y de los brazos A2/A3 paired que comparten exactamente esas preguntas.

No es legítimo reutilizarlas para:

- D098, que formula preguntas distintas;
- una policy visual/híbrida que pudiera escoger otra pregunta;
- DQ-Pilot, cuya política no está materializada;
- otra query H27–H37.

Compartición legítima:

- catálogo, embeddings y universo CT2L;
- descripción ES congelada;
- preguntas/respuestas byte-exactas dentro del protocolo paired;
- rankings baseline como controles inmutables;
- A0=A2/R0 y A1=A3/E0 cuando inputs y artefactos son exactos.

## 11. Riesgos de comparar políticas

1. Congelar preguntas de H26 permite comparar construcción textual/retrieval, no
   el beneficio causal de que cada policy elija sus propias preguntas.
2. Si dos policies generan preguntas distintas, no se deben reutilizar respuestas
   automáticamente.
3. D098 y H26 difieren en selector, parser de respuestas y E3; mezclar métricas
   como una sola policy sería incorrecto.
4. Qwen3-VL de reranking no equivale a Qwen3-VL generador de preguntas.
5. H26–H37 es development intensivamente reutilizado; no constituye validación
   independiente.
6. F3 acredita asociación OSM, no visibilidad; la formulación debe conservar esa
   incertidumbre.

## 12. Recomendación H27–H37

Continuar con la variante H26 determinista ya ejecutada y trazable:

1. completar H27 A3/E0 Qwen textual;
2. congelar la consulta inglesa;
3. ejecutar CT2L A3/E0;
4. seleccionar la pregunta con la policy determinista H26;
5. obtener respuesta humana ligada a esa pregunta;
6. continuar paired A2/A3 secuencialmente;
7. no activar Qwen3-VL en este protocolo sin declarar una policy distinta y una
   comparación prospectiva separada;
8. no reutilizar respuestas H26/D098 para preguntas nuevas.

No se recomienda cambiar ahora a la policy D098 FreeText o a una rama visual:
rompería la comparabilidad H26–H37 y exigiría nuevas preguntas/respuestas.

## 13. Resumen verificable

```text
H26 generator executed: deterministic CT2L/F3
D098 generator executed: deterministic FreeText CT2L/F3
Qwen3-8B role: textual query construction, not question selection
Qwen3-VL role: optional visual verifier / separate reranker
Qwen3-VL dialogue calls demonstrated: 0
DQ-Pilot implemented: no
GT accessed: no
H38-H61 opened: no
```
