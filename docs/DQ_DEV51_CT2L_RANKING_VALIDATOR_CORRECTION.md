# DQ-DEV.5.1: corrección del validador CT2L

## 1. Decisión

```text
READY_FOR_A0_AUTHORIZATION
```

Se corrige el contrato de ranking en una versión nueva del supervisor y del
adapter. No se modifican los artefactos congelados DQ-DEV.4/DQ-DEV.5, no se
aprueba el nuevo request y no se ejecuta CT2L, Qwen, Docker GPU o CUDA.

## 2. Defecto corregido

El supervisor v2 comparaba el hash de la secuencia de IDs en orden de ranking
con el hash de la secuencia en orden de almacenamiento del embedding manifest.
Un ranking válido contiene el mismo conjunto, pero lo ordena por similitud.

La comprobación contractual con A3/E0 confirmó:

- 253 candidatos;
- mismo conjunto que el universo canónico;
- orden diferente;
- scores finitos y no crecientes;
- bytes históricos intactos.

El supervisor v2 y el adapter DQ-DEV.4 permanecen sin cambios:

```text
ct2l_supervisor_v2.py 453ea67ff4244f3f68b89422cf852117be5d06781cf5a9d9e48c7e8b4b0663c6
DQ-DEV.4 adapter      8a25f0d9797b6cb01921b3f42cf557fd5a9da089d18654a49c3fa17df0f75bdb
```

## 3. Contrato real auditado

### Ranking

`exhaustive_rank()` calcula scores float32 mediante producto escalar de vectores
L2 normalizados y ordena con la clave:

```python
(-float(score), candidate_id)
```

Contrato efectivo:

- método `exhaustive_cosine`;
- ranks enteros 1-based y consecutivos;
- score público `cosine_similarity`;
- score JSON number, `bool` excluido;
- score finito y dentro de `[-1, 1]`;
- monotonía no creciente;
- empates únicamente por igualdad numérica exacta;
- en empate exacto, `candidate_id` ascendente según comparación `str` Python;
- no se redondea ni se usa epsilon;
- cada empate conserva ranks distintos consecutivos.

### Universo

Se separan tres identidades:

1. fichero de candidate IDs del embedding manifest;
2. conjunto canónico de candidate IDs, independiente de permutación;
3. secuencia observada del ranking, sensible al orden.

La igualdad de universo se valida por conjunto. El orden de ranking se registra,
pero nunca se compara con el orden físico de las filas de embeddings.

## 4. Supervisor v3

```text
research/ct2l_supervisor_v3.py
SHA-256 2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
```

La validación retorna:

- `candidate_count`;
- `candidate_id_set_sha256`;
- `ranking_order_sha256`;
- `scores_sha256`;
- `scores_finite`;
- `scores_non_increasing`;
- `exact_tie_count`;
- `tie_break`;
- posiciones completas `{rank, candidate_id, cosine_similarity}`.

También exige:

- `gallery_id=madrid-50m`;
- `ranking_method=exhaustive_cosine`;
- 253 filas;
- IDs string no vacíos y únicos;
- ranks exactos 1–253;
- mismo conjunto que el universo canónico;
- latitud/longitud numéricas, finitas y en rango.

Mantiene la semántica observable anterior:

- `attempt.json` antes del subprocess;
- `supervisor.json` atómico en todo resultado observable;
- stdout/stderr/return code/timeout/tiempos;
- redacción de secretos;
- intento consumido no relanzable;
- éxito terminal recuperable idempotentemente;
- cero retries.

## 5. Adapter v5.1

```text
scripts/run_dq_dev51_ct2l_adapter.py
SHA-256 1db9ef6a75c2861b313008d1f113ad53961ee126c743938164447cf9dd936f88
```

Worker conservado:

```text
scripts/run_dq_dev2_exhaustive_ct2l_worker.py
SHA-256 d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce
```

Runtime sin cambios:

```text
backend docker-f511-observable-v1
image crosstext2loc-gb10:f511
image ID sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
```

Conserva red desactivada, root/código/recursos read-only, solo output writable,
CLIP `ViT-L-14-336px.pt`, cero retries y preflight `stable-swap-v2` hash-bound.

## 6. Regresiones CPU

Se cubrieron los escenarios solicitados:

1. ranking completo reordenado correctamente;
2. universo correcto con orden distinto;
3. candidato faltante;
4. candidato duplicado;
5. candidato desconocido;
6. 252 candidatos;
7. score ausente;
8. score no numérico;
9. score booleano;
10. NaN;
11. infinito positivo/negativo;
12. score creciente;
13. rank duplicado;
14. ranks no consecutivos;
15. empate exacto válido;
16. empate con candidate ID descendente;
17. set hash invariante ante permutaciones;
18. order hash sensible a permutaciones;
19. A3/E0 histórico válido sin escritura;
20. fallo observable/fail-closed e idempotencia.

También permanecen las regresiones v2 de proceso no iniciado, timeout, señal,
output incompleto, redacción y autorización consumida.

Resultados:

```text
15 tests específicos v3: PASS
30 tests supervisor v2/v3 + recovery: PASS
```

## 7. A3/E0 histórico

La prueba lee y vuelve a leer el artefacto:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/dialogue-development-h26-corrected-v1/H26-final-state.json
SHA-256 4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb
```

A3/E0 pasa el contrato v3 en memoria. El fichero conserva exactamente los mismos
bytes. No se abrió GT ni se calculó corrección geográfica.

## 8. Nuevo A0/R0

Raíz:

```text
/tmp/opencode/dq-dev51-a0-recovery-v1/
```

Identidades finales:

```text
supervisor SHA  2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
adapter SHA     1db9ef6a75c2861b313008d1f113ad53961ee126c743938164447cf9dd936f88
worker SHA      d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce
plan SHA        9a1682619d0f36651eaf99b37dca8b217bbb7189a8725c709f4682d6792f160b
request SHA     d3ec533f7ce9e724fae8df5dacfa80f50aa52fc11f89e2a69dab19b5a8987b07
manifest SHA    b31ca60200286abfdf15eed3e089ef8579e793c38176c9d19e7a404be77bb76b
call ID         dialogue-call-sha256-eaf5f294d0f9ffdf4ac86f712b1a3d5e6e4ae8950efbd82e9700c6c1201b2fc2
```

Estado:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
```

Conserva ES0 `92501094...be4b`, checkpoint, CLIP, runtime config, región,
galería y embedding dataset. No reutiliza autorizaciones A0/A2 anteriores.

Universo:

```text
count                         253
candidate IDs file SHA        fe6a35b9...401c
candidate ID set SHA          c7048b38...b356
canonical storage order SHA   c7048b38...b356
```

Aunque ambos hashes tienen el mismo valor para este manifest actualmente
ordenado, sus campos y semánticas son distintas. El ranking futuro publicará su
propio `ranking_order_sha256`.

## 9. Dry-run

```text
/tmp/opencode/dq-dev51-a0-dry-run-v1/dry-run.json
SHA-256 5b6a3fb909cce7d02b724ad5b333f0799ed76d8c9b0bb1317d8b6f8897a42919
```

Verificó:

- comando/mounts/rutas e image ID;
- request pending exacto;
- adapter/supervisor/worker y hashes;
- universo canónico;
- autorización no consumida;
- `run/` real ausente;
- subprocess no iniciado;
- Docker GPU no ejecutado;
- modelos no cargados;
- Torch no importado;
- CUDA no inicializada;
- cero recuperaciones.

Las simulaciones CPU cubren éxito, fallo observable e idempotencia.

## 10. Integridad

Permanecen intactos:

- D098 y su sesión;
- H26 histórico, respuestas, ES0–ES3, EN0–EN2 y A3/E0–E2;
- intentos DQ-DEV.3;
- bloqueo DQ-DEV.5;
- supervisor v2 y adapter DQ-DEV.4;
- H38–H61 y R3/E3;
- H27 no iniciado;
- GT no consultado.

## 11. Comando futuro

No se ejecutó. Requiere un preflight DQ-DEV.5.1 `stable-swap-v2` PASS y una
autorización aprobada nueva con `dq_dev51_preflight_sha256` exacto:

```bash
python scripts/run_dq_dev51_ct2l_adapter.py --plan /tmp/opencode/dq-dev51-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev51-a0-recovery-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev51-a0-recovery-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev51-a0-recovery-v1/run
```

## 12. Dependencias restantes

1. Ejecutar un preflight actual `stable-swap-v2`.
2. Generar una autorización A0 nueva ligada al preflight y request v5.1.
3. Ejecutar como máximo una llamada CT2L en una fase expresamente autorizada.
4. No iniciar A2/R1 o H27 automáticamente.
