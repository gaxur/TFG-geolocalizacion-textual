# DQ-PILOT.25: ejecución real y orquestación secuencial en GB10

## Alcance

Los tres modelos deben inferir localmente en la NVIDIA GB10. Nginx y FastAPI
permanecen en Compose sin GPU; un supervisor CPU del host adquiere un lock global
y lanza un solo proceso/contenedor GPU por etapa. No se presume residencia
simultánea.

No se ejecutó ninguna inferencia durante esta preparación.

## Evidencia previa por componente

| Componente | Checkpoint/revisión | Runtime y responsable | Evidencia GB10 medida | Release |
|---|---|---|---|---|
| Qwen3-8B | `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`; manifest `d95b2ee5...` | Transformers 5.9.0, Torch 2.11.0+cu130; proceso Qwen local | Carga 82.035,84–89.282,41 ms; pico allocated 16.425.854.976 B; 18 generaciones en 22.782,86–22.863,73 ms | 8.519.680 B allocated y 20.971.520 B reserved tras `close`; se exige exit antes de otro modelo |
| CrossText2Loc | `long_model_NewYork-mixed...epoch30_59.08.pth`, SHA `d0c2f684...`; CLIP y commit CVG fijados | Imagen ARM64 `crosstext2loc-gb10:f511`; worker efímero | H27: 253 candidatos, wall 7,91 s; encoding 293,583 ms, ranking 0,734 ms | proceso compute desaparecido al finalizar |
| DQ-Pilot | `graysonggg/dlgpr@cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`; manifest `a966a6ac...` | Transformers 5.9.0, Torch 2.11.0+cu130, BF16/SDPA; supervisor/worker dedicado | Carga 94.209,745 ms; generación 42.202,883 ms; pico 17.489.911.296/18.211.667.968 B allocated/reserved | residual 9.568.256/39.845.888 B; `exit_required=true`; cero procesos CUDA tras exit |

Estas cifras proceden de ejecuciones históricas registradas, no de una medición
nueva. En memoria unificada no se suman RSS y CUDA como memorias físicas
independientes.

## Artefactos locales auditados

- Qwen3-8B existe en `/home/dataai/models/hf/Qwen3-8B-b968826d9c46`.
- DQ-Pilot existe en `/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce`.
- Los bundles Madrid 50 m configurados para CT2L no se localizaron en este
  worktree ni en el árbol principal consultado. Antes de autorizar E0 deben
  materializarse o montarse el manifest, visual bundle, embedding bundle,
  checkpoint y CLIP exactos.

## Orquestador

```text
FastAPI/Compose (CPU, SSE, sesión durable)
    -> spool/plan + autorización
Supervisor host (CPU, flock global GB10)
    -> Qwen E0: load, infer, commit, release, exit
    -> CT2L E0: load, exhaustive 253, commit, release, exit
    -> DQ one-shot: load, 4 imágenes, raw privado, validate, release, exit
    -> traductor promovido: load, infer, review, release, exit
    -> espera humana: ningún modelo cargado
    -> Qwen E1: load, infer, commit, release, exit
    -> CT2L E1: load, exhaustive 253, commit, release, exit
```

Cada transición exige:

1. autorización single-use ligada a hashes;
2. lock global y resource gate;
3. red deshabilitada y mounts read-only;
4. una carga y una llamada;
5. output privado antes de validación cuando corresponda;
6. commit terminal atómico;
7. release, exit y postflight sin proceso CUDA propio;
8. cero retry y cero fallback.

FastAPI nunca recibe raw/think. Observa commits y eventos del volumen
`atlas-mvp-dq-state`; Nginx transmite SSE. El spool DQ está implementado en
`research/dq_pilot_external_spool_v1.py`.

## Estados de la primera interacción

El plan `config/dq_pilot25_first_real_interaction.pending.json` congela:

```text
WAIT_QWEN_E0_AUTH -> QWEN_E0
WAIT_CT2L_E0_AUTH -> CT2L_E0_253
WAIT_PANEL_REVIEW
WAIT_DQ_AUTH -> DQ_PILOT_ROUND0
WAIT_QUESTION_REVIEW
WAIT_TRANSLATION_AUTH -> TRANSLATION
WAIT_TRANSLATION_REVIEW
WAIT_HUMAN_ANSWER
WAIT_QWEN_E1_AUTH -> QWEN_E1
WAIT_CT2L_E1_AUTH -> CT2L_E1_253
COMPLETED
```

Una autorización global para toda la secuencia no es válida: cada hash posterior
depende de la salida aceptada anterior. Un fallo conserva el último ranking válido
y termina sin retry.

## Primera autorización propuesta

Solo se propone validar traducción Qwen EN-ES:

| Campo | Límite |
|---|---|
| Modelo | Qwen3-8B local, revisión exacta |
| Cargas | 1 |
| Inferencias | máximo 12 |
| Salidas | una por caso |
| Tiempo total | máximo 600 s |
| Tokens nuevos | máximo 128 por caso |
| Pico histórico orientativo | 16.425.854.976 B allocated |
| Retry/fallback/red | 0 / 0 / prohibida |

Runner:
`scripts/run_dq_pilot25_qwen_translation_validation.py`.

Solicitud hash-bound:
`config/dq_pilot25_qwen_translation_validation.authorization.pending.json`.

Outputs previstos:

- 12 JSON inmutables;
- reporte de carga, memoria, latencia y release;
- hashes de resultados;
- paquete pendiente de revisión bilingüe.

Condiciones de parada: proceso CUDA u Ollama ajeno, resource gate, swap/reclaim,
OOM, identidad/hash divergente, primer fallo, red inesperada o release fallido.

Esta autorización no cubre Qwen E0, CT2L E0, DQ-Pilot, traducción live, respuesta
humana, Qwen E1 ni CT2L E1.

## Estado

```text
GB10_EVIDENCE_AUDITED
SEQUENTIAL_ORCHESTRATOR_DESIGNED
FASTAPI_FILESYSTEM_SEAM_PREPARED
QWEN_TRANSLATION_VALIDATE_ONLY_PASS
TRANSLATION_GPU_RUN_COMPLETED_PENDING_BILINGUAL_REVIEW
FIRST_REAL_INTERACTION_BLOCKED
REAL_DIALOGUEVPR_WORKING_NOT_CLAIMED
```

## Resultado de la campaña autorizada

La autorización single-use se consumió. Qwen3-8B cargó una vez y generó 12/12
traducciones reales en GB10 en 118,736 s. La carga duró 87,055 s y el pico CUDA
allocated fue 16.412.408.832 B. Tras `close` quedaron 8.519.680 B allocated y
20.971.520 B reserved; tras exit no había procesos CUDA.

El postflight mantuvo PSI avg10 0, cero nueva E/S de swap y cero OOM, pero registró
reclaim directo durante la ventana. Las salidas permanecen pendientes de dos
revisiones bilingües. T07, T10 y T12 requieren especial atención; no se declara
Qwen traductor aprobado.
