# Resultado del smoke de latencia D104

## Conclusión

El perfil D104 autorizado cargó Qwen3-VL-8B una vez, pero terminó durante la
persistencia de telemetría de `multimodal_processing`, antes de construir guidance
o invocar `model.generate()`. La causa fue intentar serializar directamente el
objeto Transformers `SizeDict`.

No hubo retry. No existe salida ASK/STOP del modelo, fallback persistido o
`response.json`. La autorización queda consumida.

## Gate

Cinco muestras previas:

- único proceso GPU: API D098, PID 2577213, 17.817 MiB;
- Ollama vacío;
- PSI some/full avg10 igual a 0;
- RAM disponible entre 76,63 y 76,68 GB;
- swap casi llena sin presión activa observada.

Gate: `PASS`.

## Perfil ejecutado

- ID: `d104-qwen3-vl-8b-latency-smoke-20261116-v1`.
- Perfil pendiente original: `cf716d6fc870d605998ae3c7f28d23b809fa5f33eaaeb9bda112b0716889e31a`.
- Perfil aprobado: `21facbccbcbb7373be9d6bac581c7c3f7b4ee290c3716bcef70949082e7260a7`.
- Contexto: `9da2522a17de91d71870d2ca03346a34a1a8990bf44fa1c5e71e273d38b4cf10`.
- Request: `4fa75759a3457f76f626fa91103c5a5f7dcc0fc200fe5311e1f55fe9a16f2b75`.
- Plan: `d65b8839da0709933dbaff56cf30246d5cbdf8cd37e92df7abf020175d85b759`.
- Worker ejecutado: `81c370fb1f00a7383bdebce1a83448c1894122e9c6d9ac832ea771b5cf7993f2`.
- Telemetría ejecutada: `1690d21b9afa80e1b374b24a943742364c87f753045d441dc089cd477862d1e6`.

## Métricas reales persistidas

| Métrica | Resultado |
|---|---:|
| Cargas del checkpoint | 1 |
| Tiempo de carga | 96.277,86 ms |
| Imágenes decodificadas | 4 |
| Tiempo de decode | 25,19 ms |
| Llamadas `model.generate()` | 0 |
| Tokens generados | 0 |
| Primer callback LMFE | no alcanzado |
| Primer token | no alcanzado |
| CUDA asignada tras carga | 17.534.319.104 B |
| CUDA reservada tras carga | 17.536.385.024 B |
| Pico asignado tras carga | 17.534.319.104 B |
| Pico reservado tras carga | 17.536.385.024 B |
| RAM disponible tras carga | 58.037.059.584 B |
| Última etapa completada | `image_decode` |
| Etapa activa al fallo | `multimodal_processing` |

El sidecar parcial está en
`/tmp/opencode/d104-visual-question-latency-v1/run/telemetry.json`. Conserva
estado `running` porque el mismo valor no serializable impidió persistir la rama
terminal. El `.tmp` incompleto se conserva como evidencia del fallo.

## Clasificación

- ASK generado: no.
- STOP generado por Qwen3-VL: no.
- STOP de fallback persistido: no.
- Timeout: no.
- Fallo técnico: sí, `TypeError` de serialización `SizeDict`.

La carga y las métricas previas son válidas. No se atribuye ninguna decisión al
modelo.

## Corrección posterior sin GPU

La serialización ahora normaliza objetos no JSON a estructuras simples o strings,
con test CPU específico. Esta corrección cambia hashes de telemetría y worker;
por tanto el perfil D104 ejecutado no puede reutilizarse. No se preparó ni aprobó
automáticamente otro perfil.

## Runtime

- D098 intacto.
- Contenedores `atlas-app-*` healthy y sin reinicio.
- Solo el proceso API D098 permanece en GPU.
- Sesión activa `waiting_user`, E2/pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
- H38-H61 cerrado.
- DQ-Pilot, VLM final y OSM no iniciados.

## Recomendación

Antes de otra GPU se debe regenerar un perfil con hashes nuevos, ejecutar tests
CPU de serialización sobre metadata real del processor y solicitar autorización
nueva. La configuración 4 imágenes/256 tokens sigue siendo la sonda adecuada,
pero este intento no midió prefill o generación.
