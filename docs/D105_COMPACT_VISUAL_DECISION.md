# D105: contrato visual compacto ASK/STOP

## Auditoría D104

El contrato D104 exigía ocho campos tanto para ASK como para STOP. ASK añadía una
lista de hasta seis objetos, cada uno con arrays de candidatos/imágenes, claim
libre y estado. Los campos constantes o materializables por host eran:

- `schema_version` y `contract_version`;
- `expected_answer_type`;
- campos `null`/array vacío de la rama opuesta;
- `intent_summary`, sin consumidor ni equivalencia validada;
- `evidence_status`, sin efecto downstream;
- `visual_claim`, libre y solo validado como no vacío.

La estructura incentivaba longitud: pregunta hasta 280, summary/claim hasta 300,
seis contrastes y tres imágenes por contraste. Además, el worker D104 reconstruía
un prompt completo en lugar de usar el prompt compacto hash-bound del request.

La validación D104 comprobaba pertenencia independiente de slots e imágenes, pero
no que cada imagen estuviese asociada a uno de los slots citados.

## Contrato D105

ASK generado:

```json
{"a":"A","q":"¿Ves arcos? Si no lo sabes, indícalo.","c":["C1","C2"],"i":["I1","I2"]}
```

STOP generado:

```json
{"a":"S","r":"D"}
```

Campos:

- `a`: acción ASK/STOP.
- `q`: una pregunta de 20-180 caracteres.
- `c`: exactamente dos slots distintos allowlisted.
- `i`: 2-4 imágenes allowlisted.
- `r`: motivo visual compacto `D/C/Q/A`.

El host añade contrato/versiones, `free_text`, IDs resueltos y motivo largo.
Motivos técnicos como timeout/output inválido siguen siendo exclusivos del host.

## Grounding

El mapa persistido resuelve C1-C4 e I1-I4 contra el contexto exacto. La validación
exige:

- refs dentro de enums congelados;
- al menos dos slots;
- cada imagen asociada a un slot citado;
- cada slot con alguna imagen citada;
- pregunta sin aliases, IDs reales, coordenadas o ranks;
- opción unknown/unobservable;
- no repetición respecto al historial.

No se confía en refs libres del modelo.

## Presupuesto de tokens

Con tokenizer Qwen3-VL real:

| Documento | D104 | D105 |
|---|---:|---:|
| STOP | 60 | 9 |
| ASK mínimo | N/D | 40 |
| ASK típico | 157 | 54 |
| ASK máximo sintético | N/D | 69 |

Se fija `max_new_tokens=128`: 59 tokens de margen sobre el máximo sintético y más
del 85 %, sin volver al presupuesto 256 que truncó D104.

El input multimodal D105 conserva 4 imágenes, 2.816 tokens visuales y 3.037 tokens
totales; prompt 670 caracteres y 221 tokens texto/control.

## Comparación de decoders CPU

Tokenizer Qwen real, XGrammar 0.2.1 y LMFE 0.11.3:

| Caso | LMFE | XGrammar callback total |
|---|---|---:|
| D105 STOP, 9 tokens | PASS, ~18 ms replay | PASS, ~5 ms |
| ASK mínimo, 40 | FAIL token contextual | PASS, ~27 ms |
| ASK típico, 54 | FAIL token contextual | PASS, ~25-38 ms |
| ASK máximo, 69 | FAIL token contextual | PASS, ~46 ms |

LMFE presenta allowlists medias de 105k-129k tokens en ASK y rechaza el token
contextual `.","` que cruza cierre de string/campo. XGrammar acepta esa misma
tokenización, bloquea EOS prematuro, propiedades extra e inválidos, y cierra el
JSON correctamente. La gramática D105 ocupa ~11,6 MB frente a ~66,2 MB D104.

No se usa JSON libre: XGrammar aplica gramática estricta y después se ejecutan
`json.loads`, Draft 2020-12 y validación semántica propia.

## Tests

Casos cubiertos:

- ASK mínimo/típico/máximo y STOP;
- JSON incompleto/cadena sin cerrar;
- refs inexistentes o cruzadas;
- contraste vacío;
- pregunta corta/larga;
- aliases, IDs y coordenadas en pregunta;
- unknown/unobservable y repetición;
- EOS prematuro, propiedad extra y tokenización entre campos;
- mapa allowlisted y prompt hash-bound.

Estas pruebas son replay/CPU. No demuestran que Qwen3-VL genere una pregunta
correcta.

## Perfil pendiente

`d105-qwen3-vl-8b-compact-smoke-20261116-v1`, fuera de Git bajo
`/tmp/opencode/d105-compact-questioner-final-v1/`.

Mantiene 4 candidatos/imágenes, Top-3 y uno diverso, BF16, SDPA, una llamada,
timeout 90 s y cero retries. No modifica D103/FreeText-v1.
