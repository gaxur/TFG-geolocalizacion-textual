# DQ-DEV.6.12: rediseño del contrato de preguntas visuales

## 1. Decisión

```text
VISUAL_CONTRACT_REDESIGN_RECOMMENDED
```

Se cierra la calibración local H26/E0. No se ejecutaron modelos, GPU, CT2L, E1,
respuestas humanas ni conjuntos sellados.

Se recomienda sustituir el contrato V5 por un contrato V6 mínimo, discriminado
por acción, con grounding anidado y pregunta libre. Qwen3-VL conserva las
responsabilidades semánticas principales; se eliminan de su salida mínima
`question_type`, `question_scope`, `relation_candidate` y `justification`.

V6 queda como prototipo CPU no conectado al runtime. No se afirma que aumente la
tasa de ASK válidos: eso requiere inferencias futuras sobre otra cohorte
development predeclarada.

## 2. Resumen de evidencia DQ-DEV.6.2-6.11

| Fase | Resultado principal | Categoría |
|---|---|---|
| 6.2 | Policy/selector/worker preparados; sin inferencia | Implementación |
| 6.3 | Panel automático insuficiente sin revisión humana | Evidencia/gate |
| 6.4 | Python host sin Torch en lugar de F511 | Infraestructura |
| 6.5 | F511 operativo; `/tmp noexec` bloquea SO Triton | Infraestructura |
| 6.6 | Triton resuelto; JSON incompleto a 160 tokens | Contrato/presupuesto |
| 6.7 | ASK completo; presuposición, tipo y aliases en justificación | Generación/semántica |
| 6.8 | Pregunta mejor; OSM de tercer candidato y alias textual | Contrato/grounding |
| 6.9 | Grounding V3 correcto; límites 140/240 y adaptador V1 | Contrato/compatibilidad |
| 6.10 | V3 directo y texto completo; relación cross-candidate | Semántica/proxy |
| 6.11 | Scope explícito; scope/tipo/texto incoherentes y aliases | Redundancia contractual/generación |

No todos los rechazos indican incapacidad del modelo. DQ-DEV.6.4-6.6 fueron
principalmente infraestructura y presupuesto. DQ-DEV.6.8-6.10 demostraron que el
contrato y adaptadores introducían fallos independientes del contenido visual.
DQ-DEV.6.7, 6.10 y 6.11 sí muestran riesgos semánticos reales de generación.

## 3. Limitaciones de evidencia proxy

Mapillary aporta vistas aproximadas asociadas a candidatos. No acredita:

- la vista exacta del usuario;
- visibilidad simultánea de objetos;
- ausencia de elementos fuera de campo;
- relaciones espaciales entre candidatos alternativos;
- utilidad discriminativa real para una persona in situ.

El panel H26 fue aceptado en calidad/representatividad por el usuario, pero sus
rasgos observables no se anotaron. La validación automática no puede convertir
esa ausencia en claims visuales.

## 4. Responsabilidades actuales del VLM

V5 pide al modelo:

- ASK/STOP;
- candidatos, imágenes y OSM;
- pregunta;
- tipo;
- scope;
- candidato de relación;
- justificación.

Las últimas cuatro salidas libres o semánticamente redundantes produjeron
contradicciones. `question_type` y `question_scope` intentan describir el
significado ya contenido en la pregunta. `relation_candidate` solo es relevante
en una subfamilia que el contexto H26 no acredita. `justification` no es necesaria
para formular la pregunta y ha filtrado aliases o añadido claims no verificables.

## 5. Responsabilidades recomendadas

Qwen3-VL debe seguir decidiendo:

- ASK, STOP o ABSTAIN;
- par de candidatos y evidencia relevante;
- atributo o incertidumbre discriminativa;
- pregunta exacta en español.

El host debe:

- validar JSON y grounding;
- impedir leaks, presuposiciones y relaciones proxy inseguras;
- comprobar completitud y repetición;
- añadir solo la cláusula de incertidumbre existente;
- publicar trazabilidad estructurada;
- abstenerse de clasificar o reescribir silenciosamente.

## 6. Alternativas evaluadas

| Criterio | A. V5 actual | B. V6 mínimo | C. Etapas lógicas en una salida |
|---|---|---|---|
| Campos VLM ASK | 7 bloques semánticos | pregunta + evidencia | intención + evidencia + pregunta |
| Incoherencia redundante | Alta | Baja | Media |
| Grounding | V3 | V3 | V3 |
| Validación | Compleja y heurística | Directa; seguridad conservadora | Compleja pero separable |
| Coste GPU | Una inferencia | Una inferencia | Una inferencia |
| Trazabilidad | Alta, ruidosa | Suficiente + sidecar host | Alta |
| Compatibilidad iterativa | Sí | Sí | Sí |
| Comparabilidad DQ-Pilot | Tipos propios dificultan | Contrato público simple | Requiere mapear etapas |
| Riesgo de sobreajuste H26 | Ya materializado | Menor si se evalúa fuera | Medio |

### A. V5 actual

No recomendado para nuevas inferencias. La redundancia entre pregunta, tipo,
scope y relación ha generado rechazos aunque otras partes eran válidas.

### B. V6 mínimo

Recomendado. Reduce responsabilidades no esenciales sin convertir el host en un
generador. La pregunta continúa siendo libre y Qwen3-VL selecciona evidencia.

### C. Etapas lógicas

Puede ser útil como organización interna futura:

```text
acción → evidencia → pregunta
```

Debe permanecer dentro de una única salida/inferencia. No se recomienda todavía
porque añade estructura antes de demostrar que B es insuficiente.

## 7. Contrato V6 propuesto

### ASK

```json
{
  "action": "ASK",
  "question": "¿...?",
  "selected_evidence": [
    {
      "candidate": "C1",
      "image": "I1",
      "osm_evidence": ["O1"]
    },
    {
      "candidate": "C4",
      "image": "I4",
      "osm_evidence": ["O9"]
    }
  ]
}
```

### STOP

```json
{
  "action": "STOP",
  "reason": "NO_SAFE_DISCRIMINATIVE_FEATURE"
}
```

### ABSTAIN

```json
{
  "action": "ABSTAIN",
  "reason": "PROXY_EVIDENCE_AMBIGUOUS"
}
```

STOP representa terminación de política. ABSTAIN expresa incapacidad de emitir
una pregunta segura en el turno. Ambos se materializan públicamente como
`status=abstained`, conservando `abstention_kind` y razón.

## 8. Campos eliminados del mínimo

| Campo | Tratamiento V6 | Motivo |
|---|---|---|
| `question_type` | No generado | Redundante y propenso a contradicción; no necesario para preguntar |
| `question_scope` | No generado | Clasificación compleja no requerida por diálogo |
| `relation_candidate` | No generado | Contexto proxy no acredita relaciones; relaciones se rechazan conservadoramente |
| `justification` | No generado | Decorativa para inferencia; ha filtrado aliases y claims |

No se derivan tipos autoritativos. El host puede calcular señales diagnósticas
no públicas, pero no reclasificar una pregunta para aceptarla.

## 9. Trazabilidad separada

El sidecar host V6 conserva:

- decision ID y SHA de pregunta;
- número y árbol de evidencias;
- resultado de grounding y seguridad;
- identidad de modelo/request/profile;
- `proxy_visibility_not_claimed=true`;
- utilidad y contestabilidad como `unverified`.

No genera explicación humana ni justificación decorativa. Las evidencias
estructuradas y el raw original proporcionan reproducibilidad.

## 10. Garantías

El prototipo V6 garantiza por schema y host:

- ramas discriminadas ASK/STOP/ABSTAIN;
- solo campos aplicables por acción;
- dos candidatos distintos en ASK;
- imagen y OSM asociados por candidato;
- refs existentes y no repetidas;
- JSON completo;
- pregunta simple, completa y sin referencias internas;
- ausencia textual de GT, coordenadas, ranking o scores;
- comparativas con salida neutral;
- rechazo conservador de relaciones espaciales, porque el contrato proxy actual
  no incluye evidencia relacional intraescena fiable;
- cero reparación o truncamiento;
- proyección plana lossless.

## 11. Limitaciones

V6 no garantiza:

- que la pregunta sea verdaderamente discriminativa;
- que el rasgo sea visible desde el observador;
- que una regla detecte toda presuposición o mezcla lingüística;
- mejora de tasa ASK;
- comportamiento zero-shot fuera de H26;
- equivalencia con DQ-Pilot.

La utilidad y contestabilidad requieren evaluación humana o evidencia anotada
independiente; permanecen `unverified`, no se inventan.

## 12. Prototipo CPU

```text
research/dialoguevpr_visual_contract_v6.py
SHA-256 177b1d62cf8edd95e0281a22dafec5eb57a88bd9d47dd0584fdfcea04f73f74b
```

Incluye:

- schema V6;
- validación estructural/grounding/seguridad;
- materialización ASK/STOP/ABSTAIN;
- proyección plana lossless;
- sidecar de auditoría sin justificación inventada.

No está importado por workers, backend o frontend. No modifica D098 ni autoriza
inferencia.

## 13. Pruebas CPU

```text
tests/test_dq_dev612_contract_v6.py
SHA-256 fde0c7a8c2a66235a0a4e37a034aed77b9a9a537805662956d4b0cf6722d9f59
```

Cubren:

- schema mínimo discriminado;
- ASK/STOP/ABSTAIN;
- grounding incorrecto, duplicados y refs inexistentes;
- leaks y coordenadas;
- relaciones espaciales proxy rechazadas;
- comparativas sin/con neutral;
- sidecar sin claims de utilidad;
- clasificación de raws DQ-DEV.6.7-6.11.

Los cinco raws históricos evaluables se rechazaron bajo V6. Esto demuestra que
las regresiones de seguridad se conservan; no demuestra mejora generativa.

## 14. Compatibilidad DialogueVPR

La salida pública mantiene:

```text
status, question, question_origin,
candidate_refs, image_refs, osm_refs,
selected_evidence, abstention_kind/reason
```

El orquestador iterativo puede almacenar pregunta/evidencia y recibir respuesta
literal sin necesitar type/scope/justification. Para comparar con DQ-Pilot, ambas
políticas pueden proyectarse al mismo contrato público ASK/abstained/failed sin
forzar taxonomías internas iguales.

## 15. Plan de evaluación futura

1. Congelar V6 antes de seleccionar consultas.
2. Elegir una cohorte development distinta de H26 y predeclarada, por ejemplo un
   subconjunto de H27-H37 con disponibilidad visual, sin abrir H38-H61.
3. No reutilizar outputs históricos para elegir casos favorables.
4. Ejecutar una llamada por consulta, cero retries y denominador completo.
5. Medir ASK válido, STOP, ABSTAIN, fallo, grounding, leaks, presuposición,
   contestabilidad humana y coste.
6. Auditar preguntas ciegas a GT/ranking real.
7. Comparar con policy determinista y, cuando exista, DQ-Pilot bajo el mismo
   contrato público y presupuesto.
8. No activar diálogo iterativo hasta aceptar una policy en más de un caso.

Este plan requiere decisión y autorización humanas nuevas. No se inicia en
DQ-DEV.6.12.

## 16. Riesgo de sobreajuste

H26 ha guiado sucesivas correcciones de infraestructura, contrato y semántica.
Debe quedar congelado como caso development diagnóstico. V6 no se ajustará para
hacer pasar retrospectivamente una pregunta H26 y no se ejecutará de nuevo allí.

H38-H61 permanece sellado. GT no entra en selección, prompt, inferencia o
validación de preguntas.

## 17. Verificación

```text
71 tests CPU PASS
py_compile PASS
git diff --check PASS
GPU/model loads/inferences 0
```

Atlas permanece detenido y no hay procesos compute.

## 18. Recomendación final

```text
VISUAL_CONTRACT_REDESIGN_RECOMMENDED
```

- Congelar V5 y todas las inferencias H26 como desarrollo histórico.
- Adoptar V6 mínimo como propuesta, no como policy aprobada.
- Evaluarlo solo en una cohorte development distinta y predeclarada.
- No activar Atlas/D098, E1, DQ-Pilot o H38-H61.
- No afirmar mejora hasta obtener inferencias y revisión independientes.
