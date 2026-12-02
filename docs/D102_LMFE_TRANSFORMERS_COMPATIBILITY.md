# Compatibilidad D102 entre LMFE y Transformers

## Estado

`IMPLEMENTADO`, `PROBADO EN CPU`, `PERFIL DE SMOKE PREPARADO`,
`PENDIENTE DE AUTORIZACIÓN GPU` y `NO INTEGRADO EN D098`.

No se cargó Qwen3-VL, no se ejecutó inferencia GPU y no se modificaron paquetes,
pesos, backend, SSE, contenedores o sesión activa durante este incremento.

## Causa raíz

El entorno efectivo contiene Python 3.12.3, Torch 2.11.0, Transformers 5.9.0,
Tokenizers 0.22.2 y LM Format Enforcer 0.11.3. Transformers exporta
`PreTrainedTokenizerBase` desde el nivel superior y lo define en
`transformers.tokenization_utils_base`; el módulo lazy
`transformers.tokenization_utils` no publica ese atributo. LMFE 0.11.3 intenta
importarlo desde este último módulo y falla aunque Transformers esté instalado.

El replay con el schema D102 real detectó una segunda incompatibilidad: LMFE
0.11.3 falla con `const: []` porque trata la lista como cadena. La restricción
equivalente se expresa ahora como `type: array, maxItems: 0`. La validación final
continúa exigiendo una lista vacía para `STOP`.

## Solución

`research/lmfe_transformers_compat_v1.py` instala únicamente dentro del proceso
worker el alias retirado. Antes comprueba que la clase superior y la clase del
módulo canónico son el mismo objeto, que no existe un alias diferente y que el
tokenizer Qwen real deriva de esa clase. No escribe `site-packages` y no afecta a
otros procesos.

La policy pasa de 0.1.0 a 0.2.0. El perfil liga adicionalmente el hash del módulo
de compatibilidad, versiones efectivas de dependencias y hashes de checkpoint
development, contexto y request.

## Evidencia CPU

Las pruebas cubren identidad e idempotencia del alias, rechazo de alias
incompatible, tokenizer Qwen real, schema completo `ASK | STOP`, replay token a
token de un `STOP` completo, EOS solo al cerrar JSON y una llamada real del
callback desde `GPT2LMHeadModel.generate()` de Transformers 5.9.0 con modelo
diminuto aleatorio CPU.

```text
18 tests D102 visual+compatibilidad: PASS
10 tests fail-closed LMFE aplicables: PASS
2 tests históricos LMFE: no ejecutables por ausencia de su raw I01 local
```

Esto prueba la integración del decoder con `generate()`, no una generación real
ni la calidad de Qwen3-VL.

## Perfil propuesto

Directorio fuera de Git:
`/tmp/opencode/d102-visual-smoke-compat-20261116-v2/`.

| Identidad | Valor |
|---|---|
| Perfil | `d102-qwen3-vl-8b-isolated-smoke-compat-20261116-v2` |
| Perfil pendiente SHA-256 | `92b0910def9412ef77ac3ab4040246a042f1e78fba5873af318305e317e46a1e` |
| Policy SHA-256 | `4dd7bb6669e89a1a523d3ea7a04e523994c1d66fe026293551961d27d8bc118d` |
| Worker SHA-256 | `a8e520f1f8b4fedf4d89830cd14471414177d570f30273e245b5dc0d0ea6c20b` |
| Compatibilidad SHA-256 | `e86437fa810c7343e10983314c95eeaafce77e17460eeb619a18e305b12cff48` |
| Schema decisión SHA-256 | `a9398dbd1a2838d742e0d45dc17d8a724896c5735ca38d1a377084437b8299b0` |
| Snapshot | `c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe` |
| Contexto | `c42c7b73634fc45649549daac6f4ce98629acf2e401b867cbf04a82ab41ba003` |
| Request | `ec398ec04e10a7575ea746b496e1f1ec67eab118d77892f5e56b284583bd4103` |

El perfil está `PENDING_OPERATOR_AUTHORIZATION`, con `approved=false` y
`gpu_inference_permitted=false`. `--validate-only` devuelve
`STOP/POLICY_BLOCKED` antes de cargar modelos.

## Recursos y comando

Estimación basada en ejecuciones anteriores: carga 87-98 s y aproximadamente
17,6-17,8 GB CUDA para Qwen3-VL-8B. La latencia del panel de ocho imágenes no
está medida; el timeout sigue fijado en 90 s. La swap casi llena exige repetir el
gate inmediatamente antes de cargar.

Tras aprobación, el perfil se materializa con el mismo preparador y la bandera
`--operator-approved`. El comando de inferencia exacto es:

```bash
python scripts/qwen3_vl_visual_question_worker.py \
  --profile /tmp/opencode/d102-visual-smoke-compat-20261116-v2/profile.json \
  --policy config/dialogue_visual_generative_offline_v1.json \
  --inventory /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/mapillary/d004-buffer100m/inventory.json \
  --cache-manifest /tmp/opencode/d102-visual-smoke-compat-20261116-v2/cache-manifest.json \
  --context /tmp/opencode/d102-visual-smoke-compat-20261116-v2/context.json \
  --request /tmp/opencode/d102-visual-smoke-compat-20261116-v2/request.json \
  --authorized-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary \
  --model-root /home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8 \
  --output-root /tmp/opencode/d102-visual-smoke-compat-20261116-v2/run
```

Riesgos restantes: una salida real puede alcanzar timeout, máximo de tokens o un
estado sin tokens válidos; el schema puede favorecer `STOP`; ocho imágenes pueden
aumentar memoria y latencia; y compatibilidad geométrica Mapillary no equivale a
perspectiva del usuario.

D098, la sesión activa, H38-H61, reranking final y OSM permanecen fuera de este
incremento.
