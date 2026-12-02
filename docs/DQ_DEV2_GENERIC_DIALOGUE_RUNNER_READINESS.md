# DQ-DEV.2: runner genérico DialogueVPR y readiness H26

## 1. Resultado ejecutivo

DQ-DEV.2 implementa una máquina genérica CPU-inyectable para transiciones
DialogueVPR, autorizaciones por llamada, checkpoints inmutables, reanudación
idempotente y modos `answer`, `retrieval` y `paired`. También prepara tres
requests H26 específicos y templates H27–H37.

```text
GENERIC_TRANSITION_ENGINE_READY
ANSWER_MODE_READY
PAIRED_MODE_READY
EXHAUSTIVE_RETRIEVAL_MODE_READY
PER_CALL_AUTHORIZATION_READY
ATOMIC_IDEMPOTENT_CHECKPOINTS_READY
H26_REQUESTS_READY_3_OF_3
GPU_NOT_EXECUTED
CT2L_NOT_EXECUTED
READY_FOR_H26_RETRIEVAL_AUTHORIZATION
```

No se modificó H26 histórico, D098 o la sesión activa. Ningún request está
aprobado.

## 2. Componentes reutilizados

Sin duplicar lógica científica:

- acumulación española determinista;
- `AdaptiveEnCartographicDialogueOrchestrator`;
- `run_paired_frozen_trajectory()`;
- preguntas/intenciones/interpretación existentes;
- workers Qwen y CT2L efímeros;
- CrossText2Loc runtime y galería 253;
- checkpoint/atomic helpers;
- estación DQ-DEV.1 y evaluador A0–A3.

La nueva capa envuelve esas piezas con identidad/autorización/transacción. No
reescribe selección de preguntas, Qwen o CT2L.

## 3. Motor genérico

Core:

`research/dialogue_transition_runner_dqdev2.py`

CLI:

`scripts/run_dialogue_transition_dqdev2.py`

### Identidad de transición

Cada plan enlaza:

- mode `answer|retrieval|paired`;
- query ID;
- source/target round;
- evaluation arm;
- hashes de parent/response/source;
- calls exactas;
- restricciones;
- engine/worker hashes.

`transition_id` es SHA canónico de todo el plan salvo sí mismo.

### Identidad de llamada

Cada `call_id` enlaza:

- transition ID;
- stage y arm;
- query/round;
- input SHA;
- worker SHA;
- model revision.

Una autorización compile no autoriza retrieval, una ronda no autoriza otra y un
brazo literal no autoriza EN.

## 4. Modo `answer`

Valida:

- parent state;
- turn package;
- response/package/query/turn;
- literal y SHA exactos;
- Spanish source;
- hashes declarados en plan.

Publica `answer-decision.json` sin modificar el literal.

Dos salidas:

- terminal/non-inference → estado preparado sin llamadas;
- informativa no terminal → `prepared_for_authorized_inference`.

La tercera respuesta H26 puede cerrar con ES3 y cero Qwen/CT2L.

## 5. Modo `paired`

Por ronda ejecuta mediante puertos:

1. `retrieve_literal` A2;
2. `compile_en` A3;
3. `retrieve_en` A3.

Exige autorización distinta para cada call ID. Usa exactamente la misma Spanish
source en ambos brazos, prohíbe English chaining y no selecciona preguntas desde
los rankings pareados.

Los puertos son Protocols inyectables. Tests usan dobles CPU; una ejecución real
usa adapters subprocess externos.

## 6. Modo `retrieval`

Permite una recuperación exhaustiva individual A0/A2:

- texto e idioma exactos;
- input SHA ligado al call ID;
- autorización de una llamada/carga y cero retries;
- ranking validado con 253 candidatos únicos y scores descendentes.

Es el modo usado por los tres requests H26.

## 7. Checkpoints e idempotencia

Layout:

```text
station-root/
  artifacts/<call_id>.json
  checkpoints/0000-<step>.json
  transition-result.json
```

Propiedades:

- publicación atómica + fsync de archivo/directorio;
- mismo contenido ya existente → reuse;
- contenido distinto → error;
- checkpoint completado impide repetir el port;
- resultado final existente se devuelve byte a byte;
- parent histórico solo read-only;
- ningún output puede sobrescribir input histórico;
- call result debe devolver el mismo call ID.

## 8. Worker CT2L exhaustivo

Worker:

`scripts/run_dq_dev2_exhaustive_ct2l_worker.py`

Adapter autorizado:

`scripts/run_dq_dev2_ct2l_adapter.py`

Adapter Qwen por call ID:

`scripts/run_dq_dev2_qwen_adapter.py`

El worker:

- acepta texto `es|en`;
- valida request/call ID antes de cargar CT2L;
- usa `madrid-50m` y `k=253`;
- publica ranking exhaustivo con call ID;
- cero retries, red, GT, referencias o H38.

El adapter:

- valida plan y autorización exacta;
- verifica worker/output/input;
- materializa request cerrado;
- delega solo después de todos los gates;
- no importa Torch/CT2L;
- valida output 253 y call ID.

El adapter Qwen aplica el mismo límite a `compile_en`: autorización/worker/model
manifest/Spanish source/output se validan antes de subprocess y el artefacto se
publica como `<call_id>.json`. Esto permite materializar H27 E0–E2 sin cambiar la
estructura del runner.

Solo se ejecutó `--check-startup` CPU y construcción de comandos; no CT2L real.

## 9. Requests H26

Raíz:

```text
/tmp/opencode/dq-dev2-transition-requests-v1/H26/
```

### A0/R0

```text
plan_id dialogue-transition-sha256-24917e7a7a73e74a907e6e0e7b2c30c8ee457232d6a065a6ccee0b3d5c6ad8c6
input SHA 92501094d28d2c905f71fd27d36d6abd56f733c9f8a6e569ccb1887dc658be4b
status PENDING_OPERATOR_AUTHORIZATION
```

### A2/R1

```text
input SHA 301031230e3aa42e65fd77a2c6943322fcc0f4085f05b2f7e2c859eb91e62fa4
status PENDING_OPERATOR_AUTHORIZATION
```

### A2/R2

```text
input SHA 88fe76cee809b4506c2f39db02458ef00b6b2185cb1ebae19b101c0cfd2b3d4e
status PENDING_OPERATOR_AUTHORIZATION
```

Manifest:

```text
/tmp/opencode/dq-dev2-transition-requests-v1/manifest.json
approved_count = 0
```

Los tres requests enlazan:

- worker exhaustivo DQ-DEV.2;
- engine/adapter;
- checkpoint CT2L;
- galería/embedding universe;
- `candidate_universe_hash` canónico;
- configuración runtime/región, CLIP y `utils.py` por SHA-256;
- una carga/una llamada;
- output root nuevo;
- restricciones todas false.

## 10. Comandos futuros H26

Cada request debe aprobarse por separado. Después, dentro del entorno CT2L
autorizado:

```bash
python scripts/run_dq_dev2_ct2l_adapter.py --plan /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/plan.json --authorization /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/authorization-ct2l.approved.json --worker scripts/run_dq_dev2_exhaustive_ct2l_worker.py --project-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --runtime-config config/madrid_f46_retriever.json --region-config config/madrid.yaml --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597 --output-root /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A0-R0/run
```

```bash
python scripts/run_dq_dev2_ct2l_adapter.py --plan /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R1/plan.json --authorization /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R1/authorization-ct2l.approved.json --worker scripts/run_dq_dev2_exhaustive_ct2l_worker.py --project-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --runtime-config config/madrid_f46_retriever.json --region-config config/madrid.yaml --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597 --output-root /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R1/run
```

```bash
python scripts/run_dq_dev2_ct2l_adapter.py --plan /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R2/plan.json --authorization /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R2/authorization-ct2l.approved.json --worker scripts/run_dq_dev2_exhaustive_ct2l_worker.py --project-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --runtime-config config/madrid_f46_retriever.json --region-config config/madrid.yaml --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --cvg-utils-sha256 18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597 --output-root /tmp/opencode/dq-dev2-transition-requests-v1/H26/H26-A2-R2/run
```

No ejecutar en paralelo. Tras cada ranking:

```bash
python scripts/run_dialogue_transition_dqdev2.py retrieval \
  --plan <plan.json> \
  --station-root <station-root nuevo> \
  --ports external-artifact \
  --artifact-root <run con artifact call_id> \
  --authorization <authorization approved>
```

El adapter publica también `<call_id>.json` dentro del output root. Ese artefacto
es el que consume `--ports external-artifact` sin repetir CT2L.

Los nombres definitivos de autorización aprobada deben conservar el request
pendiente original y usar un artefacto independiente.

## 11. H27–H37

Templates:

```text
/tmp/opencode/dq-dev2-transition-requests-v1/pending-transition-templates.json
```

Cubren siete consultas y no contienen autorizaciones consumibles. Cada respuesta
humana determina el Spanish source y, por tanto, los call IDs siguientes.

Secuencia:

- A0/R0 retrieval;
- A3/E0 compile+retrieval;
- respuesta humana;
- A2/R1 + A3/E1;
- respuesta humana;
- A2/R2 + A3/E2;
- respuesta humana y cierre sin inferencia.

`automatic_next_query=false` y retries cero.

## 12. Estación y frontend

Se conserva la estación DQ-DEV.1:

- backend CPU import-only;
- session SHA y recovery;
- import de checkpoints y bundles;
- respuesta idempotente pendiente de transición;
- páginas respondent/operator separadas;
- no rutas/mounts en D098;
- no inferencia HTTP.

No se desplegó.

## 13. Evaluación pareada

El evaluador CPU A0/A1/A2/A3 exige:

- ocho consultas;
- universo 253 idéntico;
- respuestas A2/A3 compartidas;
- ranking hashes;
- freeze antes de referencias;
- sidecar de referencias abierto después.

Calcula GeoRecall@10(100 m), Recall@K, Top-1, mínimo Top-10, rank, Jaccard y
transiciones pareadas. Sigue sin ejecutarse por falta de brazos.

## 14. Pruebas CPU

Motor genérico:

- autorización antes de port call;
- call ID por round/arm/input;
- answer literal y terminal sin calls;
- paired con misma Spanish source;
- ranking 253;
- checkpoint y resume sin repetir;
- conflicto de bytes fail-closed;
- output de call ID incorrecto rechazado.

Runner/requests:

- CLI fake solo con profile test;
- adapter sin imports de modelo;
- worker valida antes de carga;
- tres requests H26 distintos y pending;
- siete templates sin auto-next.

Resultados:

```text
14 tests motor/adapters/requests: PASS
33 tests DQ-DEV acumulados: PASS
```

No se ejecutaron modelos o retrievals reales.

## 15. Riesgos y limitaciones

- H26 A0/A2 son nuevas ejecuciones, no historia.
- H26 endpoint principal ronda 2; R3/E3 sigue opcional.
- Runner externo real debe usar imagen/recursos CT2L autorizados.
- H27–H37 aún necesitan respuestas humanas.
- H27 aún necesita autorización específica y respuestas humanas secuenciales.
- D098 y estación development siguen procesos separados.
- H38–H61 y referencias permanecen cerrados.

## 16. Decisión

```text
READY_FOR_H26_RETRIEVAL_AUTHORIZATION
```

La infraestructura CPU, requests y comandos están listos para aprobar las tres
recuperaciones CT2L H26 de forma independiente. La decisión no autoriza su
ejecución. Tras completar/importar H26, se debe solicitar H27 por etapas y esperar
cada respuesta humana antes de continuar.
