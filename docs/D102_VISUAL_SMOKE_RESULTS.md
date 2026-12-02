# Resultado del smoke aislado D102

## Resultado ejecutivo

El smoke D102 ejecutó una sola carga Qwen3-VL-8B y cero llamadas efectivas a
`model.generate()`. Terminó fail-closed con `STOP/OUTPUT_INVALID` por un
`ImportError` posterior a la carga. No hubo retry.

El `STOP` persistido fue construido por el control determinista de errores. No es
una abstención razonada por Qwen3-VL y no permite evaluar naturalidad, grounding,
alucinaciones o capacidad discriminativa del chatbot.

## Perfil y artefactos

| Campo | Valor |
|---|---|
| Perfil | `d102-qwen3-vl-8b-isolated-smoke-20261116-v1` |
| SHA-256 del perfil | `0047f002ffe8678946bef23790caf931b0418368468267a7bdbdefe74bf781eb` |
| Policy SHA-256 | `1a1203d952d63cc43c39ea97d84ec89ca125b90e653fc677e6aa68dfcd6b5d46` |
| Worker SHA-256 | `1468c4e2f7b4488a5527c1da7aa62c04b9104ab437d771a62c1173729e8377d1` |
| Snapshot SHA-256 | `c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe` |
| Inventario SHA-256 | `366e5d93a27348b168fbe8983d1d4eb2ff1c7bdfbe39a0dc463cbe782dabf626` |
| Manifest caché SHA-256 | `01d1169c020aa1f5a89f4ed8ca58fbc2058d95b8174525728ea2306aae9af51a` |
| Contexto SHA-256 | `c42c7b73634fc45649549daac6f4ce98629acf2e401b867cbf04a82ab41ba003` |
| Request SHA-256 | `ec398ec04e10a7575ea746b496e1f1ec67eab118d77892f5e56b284583bd4103` |
| Resultado SHA-256 | `c01f8a9876f0c742a14aa93337b19d14cbcdd21c67d0d0a1476b076aeca88401` |

El perfil y outputs permanecen fuera de Git en
`/tmp/opencode/d102-visual-smoke-20261116-v1/`.

## Modelo

- Modelo: `Qwen/Qwen3-VL-8B-Instruct`.
- Revisión: `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`.
- Ruta local verificada:
  `/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8`.
- Cuatro shards Safetensors; no se modificaron pesos.
- Ejecución local-only, BF16, SDPA y `do_sample=false`.

## Fixture

- Fuente: ranking inicial exhaustivo de una sesión piloto development del
  2026-11-04.
- Provenance del checkpoint: `ground_truth_used=false` y
  `mapillary_location_used=false`.
- Descripción: «Estoy en una plaza y estoy rodeado de edificios con balcones.»
- Reserva: Top-20 CT2L.
- Panel: 6 candidatos y 8 imágenes Mapillary existentes en caché.
- Cobertura geométrica: 6/6 candidatos con al menos una imagen seleccionada.
- Activos: SHA-256, licencia y atribución comprobados; cero descargas.
- H38-H61: no utilizado ni abierto.

Las asociaciones declaran que compatibilidad geométrica no equivale a visibilidad.
Cinco vistas usan FOV hipotético y todas conservan incertidumbre de coordenada de
cámara cuando no hay precisión declarada.

## Seguridad de recursos

Antes de la carga se observaron durante cinco muestras:

- único proceso GPU: API D098, PID 2577213, 17.817 MiB;
- GPU 0 %;
- Ollama sin modelos;
- RAM disponible entre 76,59 y 76,62 GB;
- PSI some/full avg10 igual a 0;
- swap prácticamente llena, sin presión observada en la ventana.

Después del intento:

- volvió a quedar únicamente el proceso API D098 con 17.817 MiB;
- RAM disponible aproximada: 76,60 GB;
- PSI avg10 igual a 0;
- Ollama vacío;
- los tres contenedores `atlas-app-*` siguieron healthy.

## Métricas

| Métrica | Resultado |
|---|---:|
| Cargas de modelo | 1 |
| Llamadas a `model.generate()` | 0 |
| Retries | 0 |
| Tiempo de carga observado en consola | aproximadamente 87 s |
| Tiempo de inferencia | no disponible; no comenzó |
| Tokens de entrada/salida | no disponibles |
| Pico CUDA del worker | no persistido antes del fallo |
| Acción persistida | `STOP/OUTPUT_INVALID` determinista |
| Acción generada por modelo | ninguna |

El tiempo de carga procede del progreso de carga de 750 tensores (`1:27`), no de
una telemetría terminal completa. Memoria y tokens se informan como no disponibles,
no se reconstruyen ni estiman como mediciones.

## Causa exacta

El diagnóstico CPU posterior reprodujo:

```text
ImportError: cannot import name 'PreTrainedTokenizerBase'
from 'transformers.tokenization_utils'
```

LM Format Enforcer 0.11.3 interpreta después que Transformers no está instalado,
aunque el entorno contiene Transformers 5.9.0. Los imports base de Torch,
Transformers, Pillow y LMFE pasan; falla el adaptador
`lmformatenforcer.integrations.transformers`.

Este diagnóstico no cargó modelo, no inicializó CUDA y no constituye retry.

## Validaciones

Superadas antes de GPU:

- perfil ligado por hash a policy, worker, snapshot, inventario y caché;
- request y contexto schemas;
- integridad de 8 imágenes;
- modelo/revisión;
- una inferencia máxima y cero retries;
- ausencia de GT, red y conjuntos reservados;
- gate de recursos.

No evaluables:

- schema de una salida generada;
- diferencias visuales utilizadas por el modelo;
- grounding de evidencias generadas;
- ausencia de alucinaciones;
- ocultación de IDs en texto generado;
- naturalidad, claridad y respondibilidad.

## Integridad del runtime

D098 no se modificó. La sesión
`freetext-application-db8358ac-559c-441d-a0a0-a3cba6362c41` permaneció
`waiting_user`, E2/pregunta 3, con SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
No se recrearon contenedores, no se desplegó frontend y no se tocó SSE.

## Propuesta de integración posterior

Antes de integrar E0-E3 se necesita otro incremento autorizado:

1. resolver de forma versionada la compatibilidad LMFE/Transformers sin instalar
   paquetes ni modificar el entorno activo; el antecedente local usa un shim
   explícito de `PreTrainedTokenizerBase` en runners históricos;
2. ejecutar un nuevo smoke autorizado y obtener una decisión realmente generada;
3. revisar manualmente la pregunta/evidencia;
4. diseñar una policy runtime nueva, ledger y perfil distinto de D098;
5. añadir etapas SSE `visual_panel` y `visual_question` como eventos de componente,
   nunca como límites de sesión;
6. persistir contexto, request, decisión y último ranking válido por E0-E2;
7. interpretar respuestas antes de Qwen textual, preservando el literal;
8. cerrar en E3 sin cuarta pregunta;
9. desplegar frontend solo después de tests CPU, browser y smoke real.

No se inicia el reranking final ni el verificador OSM.
