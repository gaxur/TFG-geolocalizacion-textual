# Resultado del smoke GPU D106.1

## Conclusión

Primera decisión ASK técnicamente válida generada por Qwen3-VL y materializada por
host. Existen response, telemetry completed, diagnostic y commit con hashes
coherentes. Cero retries.

Core: «¿Dónde está el paso de cebra en la imagen?».

Final: «¿Dónde está el paso de cebra en la imagen? Si no lo sabes o no puedes
comprobarlo, indícalo.».

La calidad no queda plenamente validada: «en la imagen» presupone una imagen no
mostrada al usuario. El grounding referencial es válido; el grounding visual del
paso de cebra queda pendiente de revisión humana porque este asistente no puede
inspeccionar los píxeles adjuntos.

## Identidad y artefactos

- Perfil pendiente: `dc3938ed3797db05ac0fc320e012a8cce50a0d5f8ee0d6fa19523f12e4796d35`.
- Perfil aprobado: `1dfb249b2c889d092ed5f264eedc6261b45a6cd42ed81979bf95be00413ae78d`.
- Response: `c4fe06bbe84f936559eb7fa5ffca689798998171da90bd5019f0a628c62d1da2`.
- Telemetría: `08b032b263bae29ee16985d60b0207213a2bec167727ff8f15ae479eaee7004f`.
- Diagnóstico: `51849429ba521208eb745894061d0230d179f78a82df9330dd1d2d47e88257c9`.
- Commit: `d5f3cf302972099d8adcacfdf15022f5239c0fc928abbc327b14d28a16453327`.

Raw:

```json
{"a":"A","c":["C1","C2"],"i":["I1","I2"],"q":"¿Dónde está el paso de cebra en la imagen?"}
```

Refs: C1/C2 → candidate-01/02; I1/I2 → Mapillary
168740668486634/6447583358671352.

## Métricas

| Métrica | Resultado |
|---|---:|
| Cargas / generate | 1 / 1 |
| Carga | 90.794,14 ms |
| Decode imágenes | 26,71 ms |
| Multimodal | 89,60 ms |
| XGrammar setup | 814,70 ms |
| Primer callback/token | 2.691,54 / 2.699,21 ms |
| Generación | 6.365,67 ms |
| Tokens entrada/visuales/salida | 3.041 / 2.816 / 39 |
| Velocidad | 10,37 tokens/s |
| XGrammar acumulado | 2.441,06 ms |
| Total | 98.124,70 ms |

Pico CUDA: 18.528.800.768 B asignada y 18.677.235.712 B reservada.

## Validación

JSON, XGrammar, Draft, semántica, materialización y commit: PASS. EOS antes de
96 tokens. Cláusula host única. Sin IDs/coordenadas/ranks visibles.

Naturalidad gramatical aceptable; unknown/free-text garantizados. Capacidad
discriminativa plausible pero no demostrada sin revisión visual. «En la imagen»
no es apto para UX final.

## Integridad

D098, D103/FreeText-v1, backend, SSE y frontend intactos. Sesión activa mantiene
`waiting_user`, E2/pregunta 3 y SHA `7e0d6878...12da`. H38-H61 cerrado. Sin
DQ-Pilot, reranking, OSM, despliegue o Git remoto.

## Recomendación

Antes de integrar, añadir validación CPU de deícticos prohibidos como «en la
imagen/foto» y obtener revisión humana de I1/I2. No ejecutar otro modelo para
validar grounding sin autorización.
