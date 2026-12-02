# D114: resultado del piloto GPU de calidad técnica

## Resultado ejecutivo

El piloto D114 autorizado no alcanzó ninguna inferencia. Qwen3-VL-8B cargó una
vez, pero el worker falló en `guidance_setup` porque la imagen de ejecución no
contenía XGrammar, decoder obligatorio del protocolo congelado.

```text
MODEL_LOADED
GUIDANCE_SETUP_FAILED
PHYSICAL_INFERENCES = 0
RETRIES = 0
SCIENTIFIC_EVALUATION_NOT_POSSIBLE
REDESIGN_REQUIRED
```

No se sustituye XGrammar por LMFE, no se repite la ejecución y no se modifica el
contrato D114.

## Preflight que pasó

- request SHA exacto `65279f7c...cacbe`;
- policy/schema/core/worker CPU D114 verificados;
- checkpoint Qwen3-VL-8B revisión `0c351dd...` y cuatro shards íntegros;
- 12 vistas seleccionadas mecánicamente e íntegras;
- selection ID `d114-sample-sha256-759321dd...e0fbf`;
- 77,0 GB RAM disponible;
- memory PSI 0;
- único proceso GPU D098;
- Ollama vacío;
- contenedores/session intactos;
- red/downloads/GT/contexto prohibidos.

## Fallo

Etapa:

```text
guidance_setup
```

Error:

```text
ModuleNotFoundError: No module named 'xgrammar'
```

Imagen:

```text
qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1
sha256:4ed13751602503ee412fc854e4c33bee0ae172df67690d5420e32650bae2edd2
```

Sus labels declaran:

```text
lm-format-enforcer==0.11.3
interegular==0.3.3
```

Comprobación dentro de esa imagen:

```json
{"xgrammar": false, "lmformatenforcer": true, "interegular": true}
```

El preflight CPU había probado XGrammar en el entorno host, no dentro de la imagen
concreta. Por tanto, el defecto es de empaquetado y preflight de entorno.

## Presupuesto consumido

| Recurso | Resultado |
|---|---:|
| Cargas de modelo | 1 |
| Inferencias físicas | 0/12 |
| Retries | 0 |
| Raw outputs | 0 |
| Diagnósticos por vista | 0 |
| Predicciones | 0 |

La carga autorizada queda consumida. No hay métricas TP/FP/TN/FN, PASS precision,
false-pass o false-fail porque no existen predicciones.

## Integridad

Artefacto de fallo:

`/tmp/opencode/d114-quality-gpu-execution-v1/failure.json`

Identidades:

- fixture SHA `47d2a12f9afe5a468a14c9be457470c256396a7e263ef3f789d9dc2b3ad3cd9d`;
- autorización SHA `5a4154b01034e57bf0095cf6d570b85086b7a475c94b4ed9fe502a74e44d12a3`;
- worker SHA `b1ef3f91a3bf04da693ce0037cc4dcdaf9fb442ba15d15fc50da34b29a5afe9b`.

Tras finalizar:

- GPU volvió al único PID D098;
- contenedores healthy y sin reinicio;
- sesión activa intacta;
- Ollama vacío;
- D111-D113.2 y D112 intactos;
- H38-H61 cerrado.

## Decisión

```text
REDESIGN_REQUIRED
```

No por el contrato D114, que pasó CPU, sino por el entorno de ejecución.

Para otro piloto se requiere una nueva fase/autorización que:

1. construya o seleccione una imagen con XGrammar instalado;
2. fije image ID Docker;
3. verifique dentro del contenedor:
   - versión XGrammar;
   - SHA de bindings;
   - SHA adapter HF;
   - tokenizer/vocab/EOS;
   - replay del schema D114;
4. cree autorización solo después de ese preflight;
5. use nuevo worker/hash/output root;
6. no reutilice esta autorización.

No se inicia automáticamente.
