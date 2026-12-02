# D104: endurecimiento final del worker visual

## Estado

`IMPLEMENTADO`, `PROBADO EN CPU`, `PERFIL NUEVO PENDIENTE`, `CERO GPU` y
`NO INTEGRADO EN FREETEXT-V1`.

## Normalización tipada

La telemetría admite explícitamente:

- tipos JSON nativos con floats finitos;
- mappings con claves string;
- listas y tuplas como arrays;
- escalares y arrays NumPy;
- `torch.Size`, `torch.dtype`, `torch.device` y tensors escalares;
- `transformers.SizeDict` convertido a sus campos conocidos no nulos.

Rechaza NaN/infinito, ciclos, claves no string, tensors no escalares y cualquier
tipo desconocido. No existe fallback genérico a `str()`. El processor Qwen3-VL
real produce `size.longest_edge=16777216`, `shortest_edge=65536`, patch 16 y
merge 2, serializados y validados como JSON.

## Persistencia

Cada escritura:

1. normaliza antes de tocar destino;
2. serializa completamente con `allow_nan=false`;
3. usa temporal único y permisos 0600;
4. ejecuta `fsync` del archivo;
5. publica con `os.replace`;
6. ejecuta `fsync` del directorio;
7. relee y verifica SHA-256;
8. clasifica errores como no committed, committed o unknown.

Las mutaciones del recorder se publican antes de convertirse en estado en memoria.
Un terminal no puede cambiar a otro terminal.

## Fallos y éxito

Un error primario se conserva en `emergency-error.json`; fallos secundarios de
telemetría/respuesta se registran aparte y nunca reemplazan la causa original.
La escritura de emergencia no depende del recorder.

Éxito requiere simultáneamente:

- `response.json` íntegro;
- `telemetry.json` terminal `completed`;
- `commit.json` con los SHA-256 de ambos.

Sin commit no se considera éxito, aunque exista respuesta o telemetría parcial.
Los fallos no autorizan retry.

## Interrupciones

La telemetría registra `run_id`, UTC, PID, host, boot ID y start ticks. Un estado
`running` solo pasa a `interrupted` si el owner no está vivo o existe
reconciliación autorizada. La edad por sí sola no basta. La reconciliación es
idempotente y conserva métricas/etapas.

Una terminación abrupta puede impedir código terminal; en ese caso el último JSON
publicado sigue parseable y `running` nunca equivale a éxito. SIGALRM no sustituye
un supervisor para bloqueos nativos/CUDA.

## Tests

Se simularon fallos en carga, decode, multimodal, guidance, inicio/generación,
decode final y validación, además de escritura de respuesta y telemetría.

```text
70 tests worker/visual/FreeText/D098: PASS
10 tests LMFE fail-closed aplicables: PASS
2 históricos LMFE no ejecutables por raw I01 ausente
```

También se prueban metadata real, NumPy/Torch, ciclos, NaN, atomicidad, owner vivo,
reconciliación, sidecar de emergencia y commit de éxito.

## Perfil nuevo

`d104-qwen3-vl-8b-hardened-smoke-20261116-v2`

Ruta fuera de Git:
`/tmp/opencode/d104-visual-question-hardened-v2/profile.json`.

Estado: `PENDING_OPERATOR_AUTHORIZATION`, `approved=false`, GPU deshabilitada.

| Artefacto | SHA-256 |
|---|---|
| Perfil pendiente | `afb2e1e2f1424843720a8ad674d216f7149ff8b49ae61ea0b79bbbe5c79bf93a` |
| Contexto | `9da2522a17de91d71870d2ca03346a34a1a8990bf44fa1c5e71e273d38b4cf10` |
| Request | `4fa75759a3457f76f626fa91103c5a5f7dcc0fc200fe5311e1f55fe9a16f2b75` |
| Caché | `b1573c4cfb3153308a8a89bcb6a2810cb99bc8ed2705a4b708f4badd6bc9b06a` |
| Plan endurecido | `5a4993dcc68bc6c3d9ff42cd896df11b31e56a508d9a0859e43e12bd1fe38e8d` |
| Policy visual | `4dd7bb6669e89a1a523d3ea7a04e523994c1d66fe026293551961d27d8bc118d` |
| Worker | `689891751262a41d3e7b8bf24ad120dd23ab0e47381d3ba5114ddee16bafb311` |
| Telemetría | `89850f421774b26e26ba2ba6d0603af61cef52d953bbae7aad52d5cc7275af63` |
| Compatibilidad | `e86437fa810c7343e10983314c95eeaafce77e17460eeb619a18e305b12cff48` |
| Schema decisión | `a9398dbd1a2838d742e0d45dc17d8a724896c5735ca38d1a377084437b8299b0` |
| Schema request | `7e1dfc0b8ce39bb853b561b8ab747cdedc1373b20b04572ef22ac5759ed01a56` |

Conserva cuatro candidatos/imágenes, 256 tokens, BF16, SDPA, LMFE, timeout 90 s,
una carga/llamada y cero retries.

## Recursos estimados

Basado en medidas reales previas: carga 96,28 s, 17,534 GB CUDA asignada y 17,536
GB reservada. La inferencia no se ha medido hasta completar. El gate debe repetirse
por swap casi llena y coexistencia con D098.

D103 permanece aceptada: FreeText-v1 es la única base; no se integra todavía
`VisualQuestionerPort` ni se inician DQ-Pilot, reranking u OSM.
