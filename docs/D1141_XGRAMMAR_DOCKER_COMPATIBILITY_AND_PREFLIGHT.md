# D114.1: imagen Docker XGrammar y preflight CPU

## 1. Resultado ejecutivo

D114.1 corrige exclusivamente el entorno que bloqueó el piloto D114. Se construyó
una imagen Docker derivada con XGrammar y se ejecutó dentro de ella un preflight
CPU exhaustivo, sin GPU, pesos o inferencias.

Resultado:

```text
IMAGE_BUILT_OFFLINE
XGRAMMAR_IMPORT_PASS
TOKENIZER_COMPATIBILITY_PASS
SCHEMA_COMPILE_PASS
VALID_REPLAY_985_OF_985
ADVERSARIAL_REJECTION_PASS
FAIL_FAST_WRAPPER_READY
GPU_NOT_EXECUTED
GO_FOR_AUTHORIZATION
```

`GO_FOR_AUTHORIZATION` significa que el entorno es apto para solicitar otro
piloto. El request permanece no aprobado y no autoriza inferencia.

## 2. Causa raíz

El piloto D114 usó:

```text
qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1
```

Esa imagen contiene:

```text
lm-format-enforcer==0.11.3
interegular==0.3.3
```

pero no `xgrammar`. D114 requería XGrammar y falló en `guidance_setup` después de
cargar el modelo, antes de la primera inferencia.

El preflight anterior validó XGrammar en el host, no dentro de la imagen final.
D114.1 mueve la verificación al contenedor exacto y la hace requisito previo a
cualquier carga.

## 3. Auditoría de entorno

### Imagen original

- tag: `qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1`;
- ID: `sha256:4ed13751602503ee412fc854e4c33bee0ae172df67690d5420e32650bae2edd2`;
- arquitectura: ARM64;
- Python 3.12.3;
- PyTorch `2.11.0a0+eb65b36914.nv26.02`;
- CUDA 13.1;
- Transformers 5.9.0;
- Tokenizers 0.22.2.

### Host XGrammar

- `xgrammar==0.2.1`;
- `apache-tvm-ffi==0.1.9`;
- Python 3.12/aarch64;
- bindings SHA
  `d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231`;
- adaptador HF SHA
  `f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17`.

Ninguna imagen Docker local auditada contenía XGrammar.

## 4. Dependencias y procedencia

No se realizaron descargas.

No había wheels en caché pip. Se reconstruyeron wheels locales desde las
distribuciones ya instaladas en:

```text
/home/dataai/Projects/vllm-docker/.venv/lib/python3.12/site-packages
```

| Wheel | Bytes | SHA-256 | Licencia |
|---|---:|---|---|
| `apache_tvm_ffi-0.1.9-...aarch64.whl` | 2.234.763 | `b063ecd54fec035c34f2d9c531d6deba9593c950700f144d28b8b773f04b62a9` | Apache-2.0 |
| `xgrammar-0.2.1-...aarch64.whl` | 44.307.660 | `d6dde8d3f52bb8ac3a4a22c5d60341254e83b6c707cd97ba71240d91c2dc71a1` | Apache-2.0 |

Procedencia declarada:

```text
repacked_offline_from_local_installed_distribution
```

No son wheels descargados oficialmente durante D114.1. Los blobs permanecen
fuera de Git bajo `/tmp/opencode/d1141-wheelhouse/`.

Se verificaron:

- ZIP íntegro;
- METADATA/version/licencia/dependencias;
- instalación efímera `--no-index --no-deps`;
- `pip check`;
- hashes de bindings/adaptador tras instalar.

## 5. Nueva imagen

Dockerfile:

`docker/d1141-xgrammar/Dockerfile`

Tag:

```text
qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1
```

Image ID:

```text
sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df
```

Tamaño:

```text
21.383.646.320 B
```

La imagen original no fue modificada ni sobrescrita.

Build:

- base local, `--pull=false`;
- `--network none`;
- wheels locales;
- `sha256sum -c`;
- pip `--no-index --no-deps`;
- versión/hashes comprobados en build;
- `pip check`.

Hashes:

| Artefacto | SHA-256 |
|---|---|
| Dockerfile | `e5231f20b404e55cecf0d9f59314fd8fe860880957b1d07cdd669f02faa4ea09` |
| SHA256SUMS | `cb3ea14daef8f6ee1722333c313c844c3d4238ad36d6f97638446e51d35964a2` |
| Manifest imagen | `54911117a0fec58231cb9b1d53f2f149cd04b5beaefe23cf31b4356ca830b649` |

## 6. Preflight dentro del contenedor

Script:

`scripts/preflight_d1141_xgrammar_container.py`

Artefacto:

`/tmp/opencode/d1141-xgrammar-preflight-v2/preflight.json`

Preflight ID:

```text
d1141-preflight-sha256-9d3fa6bc6a89cdf13e936d8d7c6df0a04dbe0bf7b041619453ca760aafafa3f1
```

SHA-256:

```text
abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39
```

Comprobaciones:

1. import `xgrammar`;
2. versión 0.2.1;
3. `apache-tvm-ffi` 0.1.9;
4. binding nativo SHA;
5. adaptador HF SHA;
6. Python/Torch/Transformers/Tokenizers;
7. tokenizer Qwen local;
8. vocabulario 151936;
9. EOS 151643/151645;
10. request engine XGrammar, 96 tokens, cero retries;
11. schema D114 compilado;
12. 1.584 combinaciones formales;
13. 985 válidas reproducidas con XGrammar;
14. 599 inválidas;
15. seis adversariales ERROR;
16. una ruta PASS, 392 FAIL, 592 ABSTAIN;
17. máximo 41 tokens, reserva 55;
18. worker importa adaptador XGrammar;
19. worker no contiene fallback LMFE;
20. worker fija `max_new_tokens=96`;
21. CUDA no inicializada;
22. pesos no cargados;
23. red no usada.

El preflight se ejecutó dos veces y el JSON científico coincidió byte a byte.
Setup XGrammar variable se informa por consola y no entra en identidad.

## 7. Fail-fast obligatorio

Wrapper:

`scripts/run_d1141_quality_gpu_worker.py`

Antes de delegar al worker D114 comprueba dentro del contenedor:

- versiones XGrammar/tvm-ffi;
- SHA bindings/adaptador;
- SHA y ID del preflight;
- estado PASS;
- 985 replays;
- CUDA no inicializada en preflight;
- `lmfe_fallback=false`.

Con un SHA de preflight incorrecto, se detiene antes de delegar. No importa
Qwen/model weights.

Hash wrapper:

```text
de36603d909c9d6781221b2dcc174803da81da00209bbd701fa6a87d34b7272a
```

## 8. Tests CPU

```text
38 passed, 5 subtests passed
```

Incluyen:

- Dockerfile derivado/offline/pinned;
- preflight sin pesos/CUDA;
- replay exhaustivo;
- worker XGrammar sin fallback LMFE;
- release PASS;
- wrapper fail-fast;
- request v2 ligada a image/preflight/workers;
- contrato D114 y token budget.

`py_compile` y `git diff --check`: PASS.

## 9. Request de siguiente piloto

`config/d1141_quality_gpu_pilot_v2.request.json`

SHA-256:

```text
7cfc2e2a1a5e40ec5ecfe751c8786f79d69a6fd199de3e12135fbe7275aecbfc
```

Estado:

```text
pending_explicit_authorization
approved = false
```

Mantiene:

- mismas 12 vistas y selection ID D114;
- mismo Qwen3-VL-8B/revisión;
- mismo contrato/schema/policy;
- nueva imagen XGrammar fijada por ID;
- preflight interno fijado por ID/SHA;
- base worker y wrapper hashes;
- una carga;
- máximo 12 inferencias;
- una llamada por imagen;
- cero retries;
- raw/diagnostics;
- output root nuevo;
- cero alimentación a D112;
- cero promoción automática.

## 10. Reproducibilidad

Manifest:

`config/d1141_xgrammar_image_manifest.json`

Registra:

- base/nueva image ID;
- arquitectura/tamaño;
- versiones completas;
- wheels, tamaños, hashes, licencia y procedencia;
- Dockerfile/SHA256SUMS;
- binding/adaptador;
- preflight/script/worker;
- resultados de replay;
- ausencia de red/GPU/pesos.

Los wheels y contexto temporal no se versionan por tamaño/procedencia local. El
Dockerfile, checksums y manifest permiten verificar/reconstruir con los mismos
blobs.

## 11. Recomendación

```text
GO_FOR_AUTHORIZATION
```

La imagen y el preflight son compatibles con D114. Esta recomendación no autoriza
GPU. El request v2 requiere aprobación independiente.

No se ejecutaron inferencias, no se cargó Qwen3-VL-8B y no se modificaron
contenedores existentes, runtime, sesión o artefactos D114.
