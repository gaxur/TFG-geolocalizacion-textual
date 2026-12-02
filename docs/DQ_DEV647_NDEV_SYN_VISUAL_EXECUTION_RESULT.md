# DQ-DEV.6.47: resultado de ejecución visual NDEV-SYN-V1

## 1. Resultado

```text
NDEV_SYN_V1_VISUAL_GENERATION_BLOCKED_FOREIGN_GPU_PROCESS
```

La campaña autorizada no se ejecutó porque el preflight fail-closed detectó un
proceso GPU ajeno antes de materializar una autorización consumible:

```text
PID: 4039965
proceso: /usr/lib/ollama/llama-server
memoria GPU reportada: 35.557 MiB
```

No se detuvo ni modificó el proceso ajeno. No se compitió por GPU, no se cargó
Qwen3-VL y no se realizaron inferencias.

## 2. Comprobaciones completadas

Antes del bloqueo se verificaron:

- seis imágenes existentes por SHA-256 y tamaño;
- licencia y atribución conservadas en el manifest de assets;
- manifest de campaña final rematerializado;
- ausencia de GT, coordenadas, candidato, OSM y rankings en inputs;
- ausencia de una ejecución DQ-DEV.6.47 equivalente completada;
- ausencia del output root one-shot;
- snapshot Qwen3-VL completo, SHA-256
  `c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe`;
- imagen XGrammar exacta
  `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df`;
- Torch `2.11.0a0+eb65b36914.nv26.02`, Transformers `5.9.0`, XGrammar
  `0.2.1` y Apache TVM FFI `0.1.9` sin inicializar CUDA en el smoke CPU.

Identidad final de campaña:

```text
campaign manifest: 3a5cbb8ad44c16810aa5edb395ff9eb5647e0c3106ff30c4de57e16a309bba54
assets manifest:   711d03ecbf7a44c1d5cdbac936fc5a55e473a22173a0a6d7f5280b7a01b29030
pending request:   bc893ae60734d57f2bff563b8e8399a22a28442d68ed76f443237118301bcc5f
worker:            94298cba438c31b8be8bd5a383b4865b24592e156386dabc9a1902833d92e317
policy:            a0a0050a04ba7445e246835aa5680bd883cf87406031beb5c906655ce723ddf2
```

## 3. Recursos observados

En la primera inspección no se informó ningún proceso compute. Había
aproximadamente 95,05 GB de RAM disponible, PSI de memoria `avg10=0` y GPU con 0 %
de utilización. La swap estaba casi llena, pero sin presión observable.

Al cerrar el preflight apareció el proceso Ollama anterior. Este cambio entre
comprobaciones invalida la exclusividad requerida. El gate se evaluó de nuevo
inmediatamente antes de autorizar, por lo que la campaña se detuvo correctamente.

## 4. Presupuesto observado

| Recurso | Autorizado por la instrucción | Consumido |
|---|---:|---:|
| Cargas Qwen3-VL | 1 | 0 |
| Inferencias | 6 | 0 |
| Retries | 0 | 0 |
| CT2L | 0 | 0 |
| DialogueVPR V9b | 0 | 0 |

No se creó autorización aprobada, `attempt.json`, raw output, claim, descripción,
telemetría de inferencia ni package de revisión. La autorización expresada por el
usuario no se considera consumida porque no comenzó ningún intento físico.

## 5. Cambios de preparación

Se añadieron dos herramientas auditables para la futura repetición exacta:

- `scripts/authorize_dq_dev647_ndev_syn_visual.py`: crea una autorización one-shot
  ligada a campaña, assets, preflight, worker, policy, imagen Docker y output;
- `scripts/run_dq_dev647_ndev_syn_visual.py`: vuelve a comprobar procesos GPU,
  persiste el intento antes del subproceso, monitoriza recursos y no reintenta.

El worker conserva una carga y seis inferencias secuenciales. Un rechazo
contractual de una salida se conserva sin retry y permite procesar los demás casos
independientes; un fallo técnico detiene la campaña.

## 6. Estado de los seis casos

| Métrica | Resultado |
|---|---:|
| Inferencias ejecutadas / previstas | 0 / 6 |
| Descripciones propuestas | 0 |
| Abstenciones | 0 |
| Claims OBSERVED | 0 |
| Claims AMBIGUOUS | 0 |
| Claims NOT_VERIFIABLE | 0 |
| Errores de modelo | 0 |
| Casos listos para revisión perceptual | 0 / 6 |

No aplica el estado esperado
`NDEV_SYN_V1_VISUAL_DESCRIPTIONS_GENERATED_PENDING_HUMAN_REVIEW` porque no hubo
inferencias ni descripciones.

## 7. Evidencia

- preflight persistido:
  `config/ndev_syn_v1_visual_generation_dq_dev647.preflight.json`;
- campaña preparada:
  `/tmp/opencode/dq-dev647-ndev-syn-visual-preparation-v1/`;
- output reservado y no creado:
  `/tmp/opencode/dq-dev647-ndev-syn-visual-run-v1/`.

No se abrieron H38-H61 ni I01-I20. No se ejecutaron red, descargas, CT2L, V9b,
DQ-Pilot, Verificador OSM o VLM final.

## 8. Próximo paso

Repetir **solo el preflight de recursos** cuando el proceso GPU ajeno haya
terminado. Si todos los hashes y recursos continúan válidos, materializar entonces
una autorización one-shot nueva y ejecutar la campaña una vez. No detener Ollama y
no iniciar la repetición automáticamente.

## 9. Continuación autorizada y resultado físico

La GPU quedó posteriormente libre en dos comprobaciones separadas por cinco
segundos. Se rematerializó la campaña tras corregir el layout one-shot, se creó una
autorización nueva y se consumió una sola vez.

```text
authorization SHA-256:
3ef4218b66ece06484f271422f32bd7a16554f47177792bd3abc6a3d6775cde9

campaign SHA-256:
6c5a99e5b00da67cd0b9fa44cc98adbb41cc019be93133974a7ed05c2826e513
```

Resultado:

```text
model loads: 1
physical inferences: 6/6
raw outputs: 6/6
valid proposals: 0/6
validation rejected: 6/6
retries: 0
fallback: 0
```

Las seis salidas alcanzaron exactamente 512 tokens y quedaron truncadas como JSON
incompleto. Los raw se preservaron, pero no se promovió ningún fragmento a claim o
descripción. El resultado científico/contractual es:

```text
NDEV_SYN_V1_VISUAL_GENERATION_COMPLETED_ALL_OUTPUTS_TRUNCATED
```

No corresponde declarar
`NDEV_SYN_V1_VISUAL_DESCRIPTIONS_GENERATED_PENDING_HUMAN_REVIEW`.

Telemetría:

| Medida | Resultado |
|---|---:|
| Carga del modelo | 152.823,148 ms |
| Generación acumulada | 361.538,112 ms |
| Supervisor total | 546.099,245 ms |
| Tokens de entrada | 6.872 |
| Tokens de salida | 3.072 |
| Pico GPU reportado | 35.557 MiB |

El monitor observó que un proceso etiquetado como Ollama reapareció durante la
carga y aumentó hasta 35.557 MiB. No se le envió señal ni se modificó. La campaña
ya iniciada completó, pero esta concurrencia limita la interpretación de latencia y
recursos. El supervisor actual bloquea procesos presentes antes del intento, no
aborta un intento por una aparición posterior.

Se creó un package diagnóstico, no aprobable:

`/tmp/opencode/dq-dev647-ndev-syn-visual-run-v1/review-package.diagnostic.json`

Contiene seis raw, seis failures, cero propuestas y cero revisiones. SHA-256:
`1ed025da0c1025a81652069d6777b34fa7f17ce5fa1630d54f7059e5599dcbf7`.

La causa se corrigió solo en CPU para una futura autorización: máximo tres
observaciones, texto compacto y cierre JSON explícito. No se repitió ninguna
inferencia y esa corrección no tiene todavía evidencia GPU.
