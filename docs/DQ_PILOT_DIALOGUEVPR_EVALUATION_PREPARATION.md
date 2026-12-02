# Preparación de evaluación DialogueVPR y DQ-Pilot

## 1. Resultado ejecutivo

La infraestructura Atlas de diálogo está implementada y probada, pero el piloto
pareado multi-consulta no está listo para ejecutarse. DQ-Pilot oficial no está
implementado ni disponible localmente.

```text
ATLAS_DIALOGUE_IMPLEMENTED
D098_FREETEXT_APPLICATION_ACTIVE
OFFICIAL_DQ_PILOT_NOT_IMPLEMENTED
PAIRED_PROTOCOL_FROZEN
READY_QUERIES = 0_OF_8
H38_H61_SEALED
GPU_NOT_AUTHORIZED
HUMAN_ANSWERS_PENDING
STOP_BEFORE_PILOT
```

El bloqueo principal es experimental: faltan respuestas humanas y rankings
comparables A0/A1/A2/A3. No debe ejecutarse una campaña parcial y atribuir sus
resultados al diálogo.

## 2. Qué está implementado realmente

### Política Atlas inspirada en DialogueVPR

Componentes principales:

- `src/tfg_phase0/interactive_dialogue.py`;
- `src/tfg_phase0/interactive_dialogue_multiturn.py`;
- `src/tfg_phase0/dialogue_freetext_v1.py`;
- `src/tfg_phase0/dialogue_phased_runtime.py`;
- `backend/atlas_api/dialogue_freetext_executor.py`;
- `backend/atlas_api/freetext_application.py`;
- runners y tests de diálogo, FreeText y ejecución por fases.

Capacidades existentes:

- hasta tres preguntas;
- selección determinista desde ranking CT2L y evidencia positiva OSM/F3;
- familias no repetidas;
- respuestas literales humanas;
- afirmación, negación, incertidumbre, no observabilidad, corrección y stop;
- recuperación CT2L exhaustiva de 253 candidatos tras respuesta informativa;
- checkpoints, hashes, autorizaciones, cuotas y cero retries;
- fallback y parada ante falta de pregunta fiable;
- GT, referencias y H38–H61 prohibidos durante inferencia.

Esta implementación no es DQ-Pilot: las preguntas se seleccionan mediante reglas
Atlas, no mediante el checkpoint aprendido del paper.

### D098

D098 autoriza la aplicación local FreeText-v1:

```text
decision_id D098
profile freetext-application-pgx-20261116-v2
status OPERATOR_APPROVED
```

Límites por sesión:

- Qwen: 4;
- CT2L: 4;
- preguntas: 3;
- retries: 0;
- ejecución GPU secuencial;
- sin GT, referencias, VLM o H38–H61.

D098 no autoriza DQ-Pilot ni una nueva campaña development. La sesión activa se
mantiene `waiting_user`, pregunta 3, con SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.

## 3. Estado de DQ-Pilot oficial

La documentación D108 identifica:

- source DlgPR commit `61f101cd7078d97e592dc3730310c4187929ba12`;
- checkpoint HF revision `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`;
- base Qwen2.5-VL-7B ajustada con SFT+GRPO;
- entrada Top-4 imágenes CMPL/LongCLIP e historial;
- cinco rondas fijas, sin STOP nativo;
- answerer Qwen2.5-3B con captions privilegiadas;
- métricas Recall acumulado y BRI.

No existen localmente:

- checkout DlgPR;
- checkpoint DQ-Pilot;
- CMPL/LongCLIP integrado;
- DQ-Cities/GSV-Cities;
- captions privilegiadas y answerer;
- adapter de inferencia;
- reproducción SFT/GRPO;
- resultados oficiales reproducidos;
- transferencia Madrid.

Por tanto, ejecutar DQ-Pilot requiere una fase separada de adquisición, licencia,
preflight y autorización. Adaptarlo a CT2L/Mapillary sería transferencia nueva, no
reproducción oficial.

## 4. Evidencia visual y fallback

D115.2 terminó `CLOSE_WITH_FALLBACK`:

- suitability tuvo un falso PASS;
- S2-A automática no está autorizada;
- sus predicciones no se alimentan a D112.

Política para el piloto:

- S2-H puede utilizarse solo como referencia asistida development;
- debe declararse que usa labels humanas y no es desplegable;
- sin evidencia fiable: `insufficient_visual_evidence`;
- fallback a pregunta textual/OSM o STOP;
- preparación visual no modifica candidatos, ranks o scores CT2L;
- la comparación principal A0–A3 no requiere VLM.

## 5. Cohorte development

Protocolo canónico:

```text
H26, H27, H28, H29, H31, H33, H36, H37
galería madrid-50m
253 candidatos
máximo 3 preguntas
partición development
```

La selección se declaró sin GT, rankings o VLM. Las referencias son cámaras
Mapillary con precisión desconocida, no GT humano F5.4.

### H26

Estado real:

- sesión completada;
- tres preguntas y tres respuestas negativas informativas;
- preguntas: monumento, iglesia y parque;
- tres rankings E0, E1 y E2;
- no existe ranking posterior a la tercera respuesta;
- brazo observado: A3 (`en_cartographic` + diálogo);
- A2 literal comparable no existe.

La tercera pregunta cuenta para calidad y coste, pero su efecto geográfico no
puede medirse.

### H27

- plan de inicio preparado;
- request Qwen `approved=false`;
- CT2L también requiere autorización propia;
- cero respuestas y cero trayectoria ejecutada.

### H28, H29, H31, H33, H36 y H37

Tienen descripción/referencia y baseline histórico, pero no preguntas, respuestas
ni trayectorias de diálogo completas.

## 6. Audit de readiness

Protocol:

`config/dq_pilot_dialogue_evaluation_protocol.json`

Audit:

```text
/tmp/opencode/dq-pilot-dialogue-readiness-v1/audit.json
audit_id dq-pilot-readiness-sha256-f7c70d77038495929b0741bfb13c1b77563b99e73fb82bc7874b32e5ee8a1eb8
SHA-256 aa4338764c17772ee92b35635ad6c23d06b32253195777f293d14349d991df47
```

| Estado | Conteo |
|---|---:|
| Consultas | 8 |
| Ready A0–A3 | 0 |
| Bloqueadas | 8 |

H26 está bloqueada por ausencia de A0/A1/A2 pareados y respuestas formalmente
compartidas entre A2/A3. Las otras siete añaden ausencia de respuestas humanas.

## 7. Diseño causal A0–A3

| Brazo | Configuración |
|---|---|
| A0 | CT2L con descripción española original; sin Qwen ni diálogo |
| A1 | CT2L con `en_cartographic` inicial; sin diálogo |
| A2-t | CT2L con transcript español literal tras t respuestas |
| A3-t | CT2L con `en_cartographic` regenerado tras las mismas t respuestas |

Comparaciones:

- A0 vs A2-final: efecto del diálogo literal;
- A1 vs A3-final: efecto del diálogo con reformulación constante;
- A0 vs A1: efecto inicial de reformulación;
- A2-final vs A3-final: efecto de construcción de consulta.

A0 vs A3 se puede informar como efecto combinado, nunca como efecto causal puro
del diálogo.

Constantes:

- misma consulta y respuestas;
- misma galería y 253 candidatos;
- mismo checkpoint y CLIP;
- recuperación exhaustiva;
- mismo desempate;
- máximo tres preguntas;
- cero retries;
- sin VLM;
- sin selección o apertura de GT.

Endpoint principal: último ranking realmente producido. No se elige la mejor ronda
con GT y no se imputa ranking inexistente.

## 8. Métricas

### Primaria

```text
GeoRecall@10(100 m)
```

La referencia se abre únicamente después de congelar todos los rankings. En
development Mapillary se etiqueta como proxy exploratorio, no precisión oficial.

### Secundarias

- Recall@1/5/10 exacto cuando exista asignación elegible;
- GeoRecall@1/5/10(100 m);
- error Top-1;
- distancia mínima Top-10;
- rank exacto y entrada/salida Top-10;
- Jaccard@10 entre rondas;
- cambios de ranking por turno.

Los rankings ausentes cuentan como fallo o no producido según la métrica, nunca se
eliminan silenciosamente.

### Comparación pareada

Para GeoRecall@10(100 m):

- fallo→acierto: mejora;
- acierto→fallo: degradación;
- acierto→acierto: empate-acierto;
- fallo→fallo: empate-fallo;
- mejora neta = mejoras − degradaciones.

Reportar también deltas por consulta de Top-1 y mínimo Top-10. No hacer inferencia
estadística fuerte con n=8 development.

## 9. Calidad de preguntas

Separada del resultado geográfico:

- validez contractual;
- grounding en evidencia permitida;
- discriminación entre hipótesis;
- respondibilidad in situ;
- ausencia de presuposición falsa;
- claridad y foco único;
- no redundancia;
- respuesta informativa/unknown/unobservable/ambiguous/stop;
- referencias internas/candidato/GT ausentes.

Revisión ciega a GT y rankings. No se califica una pregunta como buena solo porque
mejore el ranking.

H26 tiene 3/3 respuestas informativas y familias distintas, pero preguntas
genéricas y solo dos actualizaciones evaluables.

## 10. Coste y latencia

Persistir por consulta/ronda:

- cargas y llamadas Qwen/CT2L;
- tokens input/output;
- latencia de transformación, embedding, ranking y total;
- GPU-segundos y memoria;
- tiempo humano de respuesta;
- abstenciones/fallos;
- retries, siempre cero.

No existe una latencia end-to-end comparable congelada para el piloto histórico.
No se inventa coste monetario; informar hardware-seconds, calls, tokens y minutos
humanos.

## 11. Presupuesto

### Development restante, siete consultas

Para A3 E0–E3:

- hasta 21 preguntas/respuestas humanas;
- hasta 21 calls Qwen;
- hasta 21 retrievals CT2L;
- ejecución secuencial;
- cero retries.

Para materializar A2 literal comparable:

- hasta 21 retrievals CT2L adicionales.

H26 necesita A0/A1/A2 y, si se quiere medir respuesta 3, un ranking adicional
bajo contrato nuevo; no se modifica su trayectoria congelada.

### Evaluación independiente futura, 12 consultas

Máximo orientativo:

- A0: 12 retrievals;
- A1: 12 Qwen +12 retrievals;
- A2: hasta 48 retrievals;
- A3: hasta 48 Qwen +48 retrievals;
- total: 60 Qwen y 120 CT2L;
- hasta 36 respuestas humanas;
- cero VLM y retries.

Requiere GT/referencia elegible y protocolo one-shot. I01–I20 tiene actualmente
cero casos elegibles; H38–H61 permanece sellado.

## 12. Riesgos de leakage

- usar referencia/cámara para formular preguntas;
- seleccionar mejor ronda con GT;
- generar respuestas con LLM;
- abrir H38–H61 durante development;
- comparar A0 original con A3 y atribuir todo al diálogo;
- cambiar universo o presupuesto entre brazos;
- excluir fallos/rankings ausentes;
- usar S2-A D115.2 no autorizada;
- tratar cámara Mapillary como posición exacta del observador;
- tratar scores CT2L como probabilidades;
- realimentar rankings A2/A3 en preguntas diferentes.

Protecciones:

- referencias en sidecar separado;
- ranking freeze antes de GT;
- mismas preguntas/respuestas A2/A3;
- hashes de dataset, respuestas, prompt, modelos, galería y rankings;
- H38–H61 no parseado;
- autorización por etapa;
- denominador completo.

## 13. Criterios de aceptación

Para declarar que el piloto development es ejecutable:

1. 8/8 consultas con A0/A1/A2/A3 congelados.
2. Respuestas humanas compartidas A2/A3.
3. Universo 253 idéntico en todos los rankings.
4. 0 GT/query leakage y 0 retries.
5. Preguntas revisadas a ciegas al GT.
6. Primary GeoRecall@10(100 m) no degrada en agregado.
7. Todas las mejoras y degradaciones individuales reportadas.
8. Coste/latencia completos.
9. Development explícito, sin afirmar generalización.

Para avanzar a evaluación independiente:

- política congelada;
- al menos 12 referencias elegibles;
- no tuning posterior;
- apertura one-shot autorizada.

## 14. Comandos propuestos, no ejecutados

### Completar una consulta development

Preparar cada etapa:

```bash
python scripts/prepare_dialogue_development_execution.py --help
```

Ejecutar únicamente tras autorizaciones Qwen y CT2L específicas:

```bash
python scripts/run_dialogue_development.py --help
```

Renderizar turno para respuesta humana:

```bash
python scripts/render_dialogue_development_turn.py --help
```

No usar estos comandos contra H27 mientras sus requests sigan `approved=false`.

### Evaluación post-freeze

```bash
python scripts/evaluate_dialogue_development.py \
  --plan PLAN_CONGELADO \
  --authorization AUTORIZACION_POST_FREEZE \
  --trajectories TRAYECTORIAS_A0_A3_CONGELADAS \
  --references REFERENCES_DEVELOPMENT \
  --output-root NUEVO_OUTPUT
```

El evaluador ya reutiliza Haversine, Recall@K, GeoRecall y métricas por ronda.
Una extensión pareada A0–A3 debe consumir su salida, no reimplementar distancias.

### Tests CPU

```bash
PYTHONPATH=. pytest -q \
  tests/test_dialogue_paired_evaluation_preparation.py \
  tests/test_dialogue_freetext_v1.py \
  tests/test_interactive_dialogue_multiturn.py
```

## 15. Decisión

```text
PILOT_NOT_READY
BLOCKED_PENDING_HUMAN_ANSWERS_AND_PAIRED_RANKINGS
```

No se ejecuta el piloto porque:

- 0/8 consultas tiene A0/A1/A2/A3 completo;
- siete consultas carecen de respuestas;
- H26 carece de A2 literal y ranking post-respuesta 3;
- DQ-Pilot oficial no está implementado;
- no existe conjunto independiente elegible.

Siguiente paso requiere decisión humana: autorizar incrementalmente H27–H37 y
aportar respuestas, o reducir expresamente el objetivo a un replay exploratorio
n=1. No se toca la sesión D098 activa ni H38–H61.
