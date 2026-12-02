# DQ-PILOT.1: investigación y diseño de transferencia de DQ-Pilot

## Resultado ejecutivo

```text
OFFICIAL_DQ_PILOT_IMPLEMENTATION_VERIFIED
OFFICIAL_REPRODUCTION_NOT_PREPARED
MADRID_ZERO_SHOT_TRANSFER_DESIGNED_NOT_IMPLEMENTED
GPU_NETWORK_DOWNLOADS_AND_INFERENCE_NOT_USED
```

DQ-Pilot es un questioner multimodal aprendido para mejorar recuperación visual
mediante diálogo. No es un nuevo prompt para un VLM generalista ni un selector de
preguntas basado en plantillas. Su especialización procede de SFT y GRPO sobre un
benchmark construido para diálogo geográfico y de una recompensa que mide la
mejora de retrieval inducida por cada pregunta.

La implementación oficial, checkpoint y artefactos de entrenamiento existen y
son verificables públicamente. No están presentes localmente y no se descargaron
en esta fase. La reproducción oficial y la transferencia a CT2L/Mapillary se
mantienen como experimentos distintos.

## Fuentes primarias verificadas

| Recurso | Identidad fijada | Evidencia |
|---|---|---|
| Paper CVPR 2026 | *DialogueVPR: Towards Conversational Visual Place Recognition*, pp. 41100–41110 | [CVF Open Access](https://openaccess.thecvf.com/content/CVPR2026/html/Song_DialogueVPR_Towards_Conversational_Visual_Place_Recognition_CVPR_2026_paper.html) |
| Preprint | arXiv `2607.14115v1` | [arXiv](https://arxiv.org/abs/2607.14115) |
| Código oficial | `Graysonggg/DlgPR`, commit `61f101cd7078d97e592dc3730310c4187929ba12` | [GitHub](https://github.com/Graysonggg/DlgPR/tree/61f101cd7078d97e592dc3730310c4187929ba12) |
| Checkpoint final | `graysonggg/dlgpr`, revisión `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40` | [Hugging Face](https://huggingface.co/graysonggg/dlgpr) |
| Artefactos DQ-Cities | `graysonggg/dlgpr`, revisión `752bc68077db919ee8092b9f1ec5835cfa36da4e` | [Hugging Face Dataset](https://huggingface.co/datasets/graysonggg/dlgpr) |

El commit oficial, fechado el 23 de agosto de 2026, declara explícitamente el
release de implementación y metadata. El árbol contiene CMPL/LongCLIP, loaders,
evaluación de diálogo, SFT, GRPO y recompensas. Por tanto, ya no es correcto decir
que DQ-Pilot carece de implementación pública; sí es correcto decir que no existe
checkout, checkpoint o reproducción local en este proyecto.

## Qué es realmente DQ-Pilot

Arquitectura del sistema publicado:

```mermaid
flowchart LR
    D[Descripción inicial + respuestas] --> C[CMPL retriever]
    C --> P[Top-4 imágenes candidatas]
    P --> Q[DQ-Pilot Qwen2.5-VL-7B SFT+GRPO]
    D --> Q
    Q --> X[think + question]
    X --> W[Usuario o witness sintético]
    W --> D
```

Componentes:

| Componente | Función oficial |
|---|---|
| CMPL | Retriever texto–imagen basado en LongCLIP-B, alignment global/local y hard negatives. |
| DQ-Pilot | Qwen2.5-VL-7B ajustado que observa cuatro imágenes candidatas e historial y genera razonamiento más una pregunta. |
| Witness/answerer | Qwen2.5-3B que contesta desde la descripción fina del lugar objetivo durante evaluación sintética. |
| DQ-Cities | GSV-Cities enriquecido con caption inicial, descripción fina, regiones y diálogos de cinco rondas. |

El checkpoint final:

```text
arquitectura: Qwen2_5_VLForConditionalGeneration
base: Qwen/Qwen2.5-VL-7B-Instruct
parámetros BF16: 8.292.166.656
almacenamiento Hub: 16.595.836.440 B
entrenamiento: SFT + GRPO
```

## Cómo aprende a preguntar

### Construcción de datos

El paper construye diálogos de cinco rondas mediante GPT-4o. Cada turno incluye:

- imagen objetivo;
- una imagen positiva del mismo lugar;
- dos negativos difíciles recuperados por CMPL;
- descripciones textuales finas;
- regiones/bounding boxes ligadas a frases;
- historial acumulado.

El teacher sigue cuatro pasos: analizar historial, validar candidatos, encontrar
diferenciadores visuales y formular una estrategia de máxima ganancia informativa.
La salida usa:

```text
<think>...</think><question>...</question>
```

### SFT

DQ-Pilot aprende por next-token prediction sobre 20.000 turnos, priorizando
aproximadamente 70 % de casos de baja dificultad DDI. La configuración publicada
usa LoRA rank 16, dos épocas, BF16, vision tower y proyector multimodal congelados.

### GRPO

Después se refina sobre 10.000 casos difíciles, aproximadamente 70 % high-DDI.
El release usa LoRA rank 32, ocho generaciones por muestra y tres recompensas:

- formato `<think>/<question>`;
- estructura de razonamiento tipo detective;
- mejora online de retrieval tras contestar la pregunta.

La recompensa online extrae la pregunta, pide respuesta a un answerer Qwen2.5-3B
usando la descripción fina del target, concatena esa respuesta a la consulta y
vuelve a ejecutar CMPL. Solo recompensa mejoras positivas de NDCG, con penalización
a preguntas vagas como “describe” o “tell me about”.

### DDI y PRG

DDI combina:

- **SA**, ambigüedad semántica entre target, positivos y negativos;
- **RID**, dificultad empírica derivada de `1 - PRG`.

PRG normaliza la mejora del gain de ranking respecto al máximo posible. Se usa
para filtrar diálogos poco útiles y para la recompensa de retrieval. Esta es la
diferencia esencial frente a Direct V3: DQ-Pilot fue optimizado para producir
preguntas que cambian el retrieval, no solo para verbalizar un contraste visible.

## Información privilegiada y límites

Durante inferencia, el questioner oficial recibe cuatro imágenes e historial, no
GT, coordenadas o scores. Sin embargo, entrenamiento y evaluación sintética sí
usan información no disponible al usuario real:

- identidad del lugar correcto para calcular reward/ranks;
- descripción fina del target para el witness;
- target y positivos del mismo lugar al construir diálogos;
- regiones y textos generados para el teacher.

Esto no es leakage de su benchmark: forma parte del protocolo de entrenamiento.
Pero impide trasladar el answerer/reward a nuestra generación Madrid. En Atlas:
GT nunca entra en pregunta, selección, respuesta o actualización del ranking.

El protocolo oficial:

- ejecuta exactamente cinco preguntas;
- no dispone de STOP o ABSTAIN nativos;
- no genera alternativas A/B;
- acumula `descripción inicial + respuestas`, no preguntas, para retrieval;
- informa Recall acumulado best-so-far y BRI sobre ranks exactos.

## Diferencias frente a Direct V3

| Aspecto | Direct V3 | DQ-Pilot oficial |
|---|---|---|
| Modelo | Qwen3-VL-8B generalista | Qwen2.5-VL-7B ajustado para diálogo VPR |
| Aprendizaje específico | Ninguno | SFT + GRPO con retrieval reward |
| Entrada usada aquí | Dos atlas, dos ubicaciones | Cuatro imágenes individuales Top-4 |
| Historial visual | Excluido | Incluido explícitamente |
| Salida | JSON ASK/STOP/ABSTAIN, evidencias y alternativas | `<think>` + una pregunta libre |
| STOP nativo | Sí | No |
| Alternativas | A/B/neutral | No existen |
| Objetivo | Contraste visual fiable | Ganancia de recuperación tras respuesta |
| Evaluación original | Pilotos propios | Cinco rondas, Recall acumulado y BRI |

Reutilizar el envelope Direct V3 rompería fidelidad. El adaptador futuro debe
conservar la pregunta nativa y añadir decisiones host sin atribuirlas al modelo.

## Licencias y dependencias

| Recurso | Estado observado | Consecuencia |
|---|---|---|
| Código DlgPR | MIT | Checkout externo fijado técnicamente viable tras autorización. |
| Checkpoint DQ-Pilot | Apache-2.0 | Inferencia con pesos congelados viable en principio; descarga aún no autorizada. |
| DQ-Cities training artifacts | CC BY-NC 4.0 | Solo investigación no comercial, con atribución; revisar antes de descargar/publicar. |
| LongCLIP code | Apache-2.0 | Compatible para reproducción, condicionado a checkpoint. |
| GSV-Cities | Dataset en Kaggle; no se encontró LICENSE en la ruta raíz consultada | Condiciones del dataset/Google deben revisarse por separado; reproducción oficial bloqueada. |
| CMPL checkpoint | Enlace Google Drive desde README, sin licencia separada verificada | No asumir que MIT del código cubre automáticamente los pesos/datos. |

Stack fijado por el release:

```text
Python 3.11
PyTorch 2.8 / CUDA 12.8
Transformers 4.55.2
SGLang 0.5.1
vLLM 0.10.2
FlashAttention 2.8.3.post1, wheel Linux x86_64
ms-swift commit c3ee827...
LLaMA-Factory commit 95ac3f2...
LongCLIP-B, CMPL, Qwen2.5-3B answerer
```

La wheel FlashAttention publicada es `x86_64`; el entorno objetivo GB10 es ARM64.
La reproducción oficial no puede asumirse compatible sin imagen/entorno adaptado.

## Arquitectura Atlas propuesta

```mermaid
flowchart TD
    T[Descripción e historial literal] --> R[CT2L ranking congelado]
    R --> S[Selector Top-4 sin GT]
    S --> E[Cuatro imágenes Mapillary individuales]
    E --> G{Gate host pre-inferencia}
    T --> G
    G -->|suficiente| D[DQ-Pilot oficial congelado]
    G -->|insuficiente| ST[STOP Atlas]
    D --> P[Parse think/question]
    P --> V{Validación host}
    V -->|formato y seguridad| A[ASK pendiente de review]
    V -->|no determinable| AB[ABSTAIN Atlas]
    A --> H[Respuesta humana futura]
    H --> U[FreeText-v1 actualiza texto]
    U --> C[CT2L E1 futuro]
```

DQ-Pilot implementará en el futuro `VisualQuestionerPort`; no sustituye CT2L,
FreeText-v1, persistencia, answers o evaluación.

### Semántica terminal

- `ASK`: procede de una `<question>` nativa parseable; nunca se aprueba sola.
- `STOP`: procede únicamente del host **antes** de inferencia por panel incompleto,
  asimétrico, budget o policy. `native_stop_supported=false`.
- `ABSTAIN`: procede del host **después** de inferencia por formato inválido,
  pregunta insegura, grounding no verificable o redundancia.

No se reescribe semánticamente la pregunta, no se añade una plantilla y no se
afirma que STOP/ABSTAIN hayan sido generados por DQ-Pilot.

Contrato propuesto:

`schemas/dq_pilot_host_outcome_v1.schema.json`.

## Componentes reutilizables

Reutilizables sin cambiar su significado:

- rankings CT2L exhaustivos y reserva de candidatos;
- selector/panel D112 cuando tenga cuatro slots aceptados;
- bytes Mapillary autorizados y su trazabilidad;
- aliases ciegos candidato–imagen;
- `VisualQuestionerPort` y bucle FreeText-v1;
- respuestas literales humanas y persistencia por ronda;
- validadores de referencias internas, temporalidad, presuposición y redundancia;
- revisión semántica/perceptual independiente;
- métricas Recall/GeoRecall después de congelar rankings.

No reutilizar directamente:

- envelope JSON/evidencias/alternativas de Direct V3;
- atlas de dos candidatos como sustituto de cuatro imágenes nativas;
- XGrammar como si fuese parte del método oficial;
- answerer sintético con descripción target;
- PRG online con GT durante una inferencia real;
- cinco rondas forzadas si el usuario/host detiene el diálogo.

## Dos carriles experimentales

### R: reproducción oficial

Objetivo: verificar el release sobre DQ-Cities/GSV-Cities con CMPL, DQ-Pilot,
answerer y cinco rondas. Métricas oficiales: Recall acumulado y BRI.

No informa transferencia a Madrid ni comparación con CT2L. Está bloqueada por
licencias/condiciones de GSV-Cities, CMPL, descargas, entorno ARM64 y GPU.

### M: transferencia zero-shot Madrid

Objetivo: medir el questioner congelado con rankings CT2L e imágenes Mapillary.
Es una adaptación propia porque cambia retriever, dominio, fuente visual, número
máximo de rondas, usuario y terminales host.

No entrenar ni hacer fine-tuning. No usar answerer sintético. No usar GT, target,
coordenadas, scores o métricas durante selección/generación.

## Evaluación comparativa futura

La comparación Direct Qwen vs DQ-Pilot requiere mismos casos, candidatos, bytes,
orden, historial y respuestas humanas. H37 Direct V3 frente a H27 DQ-Pilot no
sería una comparación válida.

### Calidad de preguntas

- tasa de output nativo válido;
- tasa de ASK publicable;
- grounding visual bilateral o contraste positivo verificable;
- permanencia;
- discriminación;
- respondibilidad in situ;
- presuposición;
- no redundancia;
- referencias internas;
- STOP pre-inferencia y ABSTAIN post-inferencia, separados;
- desacuerdo/adjudicación entre revisores.

Una pregunta no es válida solo porque cumple formato o produce respuesta.

### Efecto geográfico posterior

Solo después de revisión y respuesta humana:

- Recall@1/5/10;
- GeoRecall@10 a 100 m;
- error Top-1;
- mínimo error Top-10;
- mejora/degradación por consulta;
- último ranking realmente producido, nunca mejor ronda seleccionada con GT.

### Coste

- cargas y llamadas;
- tokens de entrada/salida;
- latencia de carga/generación;
- pico CUDA asignado;
- tiempo humano;
- abstenciones y fallos;
- cero retries.

## Viabilidad y presupuesto

### Reproducción oficial

El paper declara dos A100. El launcher separa:

- GPU del answerer Qwen2.5-3B y del evaluador CMPL;
- GPU del questioner DQ-Pilot;
- servicios SGLang concurrentes;
- batches de evaluación de 48 y cinco rondas.

No existe base para convertir esto en una cifra mínima de VRAM exacta. La
reproducción completa no es el primer experimento recomendado.

### Smoke Madrid mínimo

Presupuesto propuesto, aún no autorizado:

```text
Descarga: checkout DlgPR pequeño + checkpoint DQ-Pilot 16.595.836.440 B
Modelos GPU: solo DQ-Pilot
Cargas: 1
Inferencias: 1
Imágenes: 4 individuales
Rondas: 1
Sampling: temperatura 0, sin batching
Retries/fallback: 0
Answerer/CMPL/LongCLIP: no cargados
Respuesta humana/CT2L E1: no
```

Los pesos BF16 implican un límite inferior aproximado de 15,45 GiB solo para
parámetros, pero no predicen el pico operativo. Processor, activaciones, KV cache,
runtime y memoria unificada añaden coste. Qwen3-VL-8B/atlas alcanzó 26,48 GiB en
otra arquitectura/entrada y no debe usarse como estimación de DQ-Pilot. La GB10
requiere preflight local y medición; compatibilidad todavía no demostrada.

## Primer piloto mínimo recomendado

Caso: **H27 development**, porque D112 es el único panel histórico con 4/4 slots
visuales aceptados. Esto es reutilización development, no validación independiente.

Secuencia:

1. Autorizar únicamente checkout del código fijado y metadata/tamaño del checkpoint.
2. Revisar licencia/condiciones exactas y autorizar descarga de `graysonggg/dlgpr`.
3. Preparar entorno ARM64 aislado y smoke `local_files_only`, sin inferencia.
4. Reconstruir H27 Top-4 desde ranking/panel congelados, verificar cuatro imágenes
   individuales y aliases; no usar atlas ni píxeles para reseleccionar.
5. Serializar historial inicial en inglés y prompt/formato oficiales.
6. Ejecutar, bajo autorización nueva, una carga y una inferencia, temperatura 0.
7. Preservar raw `<think>/<question>`; no publicar `<think>` al usuario.
8. Aplicar formato, seguridad, novedad, grounding y revisión perceptual.
9. Detenerse. No responder ni ejecutar CT2L E1 en el mismo permiso.

Si el panel falla el gate, el host emite STOP sin cargar DQ-Pilot. Si la salida no
puede aprobarse, el host emite ABSTAIN y conserva raw. No hay segundo intento.

## Riesgos principales

- domain shift GSV-Cities → Mapillary;
- retriever shift CMPL → CrossText2Loc/OSM;
- captions ingleses sintéticos → descripción española/historial traducido;
- cuatro imágenes pueden representar cámaras, no ubicaciones comparables;
- DQ-Pilot puede preguntar por presencia unilateral o rasgos temporales;
- no tiene abstención nativa y puede forzar una pregunta;
- CoT publicado puede contener claims no grounded y no debe mostrarse al usuario;
- el training reward usa target/witness privilegiados no disponibles en producción;
- H27 ha sido reutilizado para desarrollo y solo sirve como smoke;
- dependencia SGLang/FlashAttention x86_64 frente a GB10 ARM64;
- licencias de GSV-Cities y CMPL no cerradas para reproducción;
- mejora de question quality no implica mejora geográfica.

## Estado y siguiente gate

Código implementado en esta fase: solo protocolo, schema host y tests CPU. No se
implementó adapter, runtime, descarga, inferencia, entrenamiento o integración.

Artefactos:

- `config/dq_pilot1_research_transfer_protocol.json`;
- `schemas/dq_pilot_host_outcome_v1.schema.json`;
- `tests/test_dq_pilot1_research_protocol.py`.

Siguiente paso mínimo: decidir si se autoriza una fase separada de adquisición y
preflight local del checkout/checkpoint oficial. No descargar ni ejecutar por el
hecho de que el diseño sea viable.

## Corrección prospectiva DQ-PILOT.12

El diseño operativo vigente no mantiene un panel/ranking inicial durante tres
preguntas. Después de cada respuesta humana se reconstruyen descripción acumulada,
interpretación LLM, ranking CT2L, reserva Top-N y panel Mapillary antes de llamar
de nuevo a DQ-Pilot. Tras la tercera respuesta se ejecuta una recuperación final y
no se genera pregunta 4. Véase
[DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md](DQ_PILOT12_ITERATIVE_LOOP_CORRECTION.md).
