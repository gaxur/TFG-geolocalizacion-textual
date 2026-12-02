# DQ-DEV.6.41: primera inferencia real V9a sobre H28/E0

## 1. Decisión

```text
VISUAL_V9A_H28_E0_VALIDATION_REJECTED
```

Se ejecutó exactamente una inferencia física Qwen3-VL-8B con V9a y Worker V11.
El modelo generó un `ASK`, el raw se persistió antes de validar y el gate V9a lo
rechazó. No se publicó pregunta, no hubo retry, fallback, segunda generación,
respuesta humana ni E1.

## 2. Continuación del preflight bloqueado

El intento inicial de DQ-DEV.6.41 había quedado bloqueado por el PID MaJor
`3696239`. Antes de esta continuación se verificó que los PIDs `3696239` y
`3774952` ya no existían y que `nvidia-smi` no enumeraba procesos compute.
No se detuvo ni modificó ningún proceso ajeno.

Nuevo `stable-swap-v2`:

```text
/tmp/opencode/dq-dev641-resource-preflight-v2.json
SHA-256 aa62d9e6683818908e6c67dfae2f4d170944d507aef2c0f4593a4ddbcbc9bbc1
status PASS
```

Las cinco muestras no observaron procesos GPU, `pswpin/pswpout`, reclaim directo,
OOM ni presión PSI activa. La swap permanecía prácticamente llena, pero había
aproximadamente 88 GiB de RAM disponible, estable y sin intercambio activo.

## 3. Modelo y margen de memoria

Identidad congelada:

```text
Qwen/Qwen3-VL-8B-Instruct
revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
snapshot SHA-256 c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe
dtype bfloat16
attention sdpa
quantized false
device_map cuda
model directory 17 GiB
```

Se estimaron conservadoramente 24 GiB razonables y hasta 30 GiB prudentes para
pesos BF16, runtime, activaciones, KV, cuatro imágenes y XGrammar. Docker reportó
130.595.160.064 bytes y no aplicó límite de memoria al contenedor. El máximo
observado por `nvidia-smi` durante el run fue 18.274 MiB.

## 4. Identidades verificadas

```text
Manifest DQ-DEV.6.40
4c01c7d306aab8bad30e3cfb49b1e71fdd8f336b65e6b7e4fa916372d0068ff9

Supervisor DQ-DEV.6.41
635aad18dcd93b3158294c6d2cc20b203a17b5a00d3e16df8098e3764cd5d273

Profile
5eaf12a68be38ae122fdcd9233ac6e6a12c332d2857f05ddb6d4535a0191a26e

Request
2d60ff1f3e50812aeb62d4c15a4b2925d1e2e9a013f3e59a3a8310ee6160273a

Worker V11
57d9cbc1a15a00a30d9ce2ba7cd5896ae6338364df5892b66d390cbbd52e0a8f

Support V11
6bced8dbbc60427eb0551e5527d3f30795d03e31e6fe086a1b8dfa4e06c7986c

V9a
4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352

Outcome v2
2f72daa481e70b211883505554298c47cb7c44ee4ac28216802571d20a95d803

Ranking H28/E0
7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6
```

Las cuatro imágenes congeladas coincidieron en SHA-256 y tamaño con el request.
No se leyó GT ni se abrió H38-H61.

## 5. Autorización one-shot

Preflight compartido/seam:

```text
/tmp/opencode/dq-dev641-v9a-operational-preflight-v2.json
SHA-256 9b0a32ad999e613b63273ffe0ec6af5fb5ccea6186e1451f9d1bb31d3c19f244
status PASS
```

Autorización nueva:

```text
/tmp/opencode/dq-dev641-v9a-authorization-v2.json
contract visual-v9a-one-shot-authorization-v1
authorization_id visual-v9a-authorization-sha256-f880b15353c4762ed244549457b2b36478d58f68300683f6eac1fd0c62d8ace7
SHA-256 9e0a4daaecf4797a264171a3d6029c76850d59999c51b9ca698714f380e1a7a0
```

No se reutilizaron las autorizaciones DQ-DEV.6.39 o fixture DQ-DEV.6.40. El
documento aprobado conserva `authorization_consumed=false` como bytes inmutables;
el receipt efectivo es `attempt.json`, que registra `authorization_consumed=true`.

## 6. Consumo físico

| Recurso | Autorizado | Observado |
|---|---:|---:|
| Qwen3-VL calls | 1 | 1 |
| Model loads | 1 | 1 |
| Inferencias físicas | 1 | 1 |
| Tokens nuevos máximos | 512 | 169 |
| Qwen textual | 0 | 0 |
| CT2L | 0 | 0 |
| Retries | 0 | 0 |
| Fallback | 0 | 0 |

Tiempos:

```text
supervisor total 133306,773 ms
worker total     112031,257 ms
model load        90459,770 ms
generation        20500,604 ms
first token        3943,552 ms desde inicio de generación
```

XGrammar realizó 169 callbacks, con 9.754,092 ms acumulados. La generación
terminó por `stop_token`, no por agotar 512 tokens.

## 7. Raw preservado

Pregunta literal generada, no publicada:

> ¿La calle asfaltada con pendiente ascendente y curva visible en la primera
> imagen corresponde a una vía con geometría vial que se extiende en línea recta
> y termina en un cruce o plaza, como se observa en la segunda imagen?

Evidencias seleccionadas por el modelo:

```text
C1 / I1 / O1
C2 / I2 / O7
```

El JSON raw fue sintácticamente completo y produjo `action=ASK`. V9a lo rechazó
después de la persistencia raw-first por:

```text
question:comparison_missing_neutral_answer
question:not_directly_observational
```

No existe `commit.json`. `publication.action=NONE` y la proyección legacy es
`ERROR / validation_rejection`.

## 8. Análisis geográfico y temporal

1. **Novedad:** limitada. La pendiente ascendente y la curva ya estaban en la
   descripción original. El final recto en cruce/plaza añade contraste, pero se
   formula como comparación entre proxies.
2. **Permanencia:** positiva en intención. Calle, pendiente, curva, geometría,
   cruce y plaza son elementos relativamente estables; no usa coches, peatones,
   sombras, meteorología, iluminación u obras.
3. **Grounding:** insuficiente para publicación. `O7` respalda cartográficamente
   una intersección en C2, pero `O1` es evidencia comercial de C1 y no respalda la
   geometría vial comparada. El grounding perceptual independiente sigue pendiente.
4. **Discriminación potencial:** C1 frente a C2 podría distinguirse por geometría
   vial, pero el usuario no ve “la primera” y “la segunda imagen”.
5. **Observabilidad:** falla. Pide confirmar correspondencia entre imágenes proxy,
   no responder sobre el entorno observado por la persona.
6. **Perspectiva:** no convierte explícitamente orientación Mapillary en orientación
   del usuario, pero la referencia a vistas numeradas depende de las cámaras proxy
   y no ofrece una pregunta egocéntrica contestable.
7. **Neutralidad:** no incluye una salida neutral/no observable en la propia
   formulación comparativa; coincide con el rechazo automático.
8. **Ubicación correcta:** no usa GT ni presupone explícitamente cuál candidato es
   correcto.

Frente a V8, V9a produjo un contraste más orientado a geometría permanente, pero
la pregunta siguió sin ser directamente contestable. Es una comparación de caso,
no evidencia de mejora estadística y no autoriza reajustar V9a con H28.

## 9. Artefactos y hashes

```text
/tmp/opencode/dq-dev640-v9a-h28-e0-recovery-run-v4/attempt.json
d2c65b2e4b2fe590f8fc2bc775a72e264ac3303decb400a44071e206a6f78507

supervisor.json
b349afa090c4c147f3a278116c7ba5245c6696d6a9b9ad592fd429161c836f16

worker/raw-output.json
32232d5b964444582da55f86805783f567e551ef1446e2b73cb5dda261f88dff

worker/telemetry.json
0b7b3908e2251bc684f4f04f4da9df25f0338080a75b93408bc0a7012f3f1915

worker/failure.json
973dcc967a963a07b6f5cd73777d00446df6f34d3a87e13d3f6c0c3c5108bbfa

worker/outcome.json
b62af7139a6fa48314c1bd9e84ead29f43754b2d58e66be61bb5404e495d2b53

question-policy-decision.json
b6c9927c64d7aadb3a98edd7e80fd5856383d22117aa812d16bddc3fd726be18
```

## 10. Cierre y preservación

- autorización consumida una vez;
- cero retries y fallback;
- pregunta original preservada y no publicada;
- cero E1 y respuestas humanas;
- cero Qwen textual y CT2L;
- GT prohibido y H38-H61 sellado;
- V9a no activada por defecto;
- V8/Worker V10 intactos;
- sin DQ-Pilot, reranker Top-N o Verificador OSM;
- sin commit, push, PR o merge.

No se realizará otra inferencia ni se ajustará V9a en esta tarea.
