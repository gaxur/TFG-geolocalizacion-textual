# Resultado del smoke GPU endurecido D104-v2

## Conclusión

Qwen3-VL-8B cargó y `model.generate()` se ejecutó exactamente una vez. La
generación alcanzó el límite de 256 tokens y produjo JSON truncado dentro de una
cadena. La validación falló con `JSONDecodeError` y el worker publicó
`STOP/OUTPUT_INVALID` como fallback determinista.

No existe decisión ASK/STOP generada y validada por el modelo. No hay
`commit.json`; por contrato, la ejecución no es éxito técnico.

## Gate

Cinco muestras previas:

- único proceso GPU: API D098, PID 2577213, 17.817 MiB;
- Ollama vacío;
- PSI some/full avg10 igual a 0;
- RAM disponible entre 76,59 y 76,64 GB;
- swap casi llena sin presión activa observada.

Gate: `PASS`.

## Identidad

- Perfil pendiente: `afb2e1e2f1424843720a8ad674d216f7149ff8b49ae61ea0b79bbbe5c79bf93a`.
- Perfil aprobado: `0dd3c4a9053302e9cfe959be63c993c7e6455ea6edfc05af9bd90aa750281de0`.
- Contexto: `9da2522a17de91d71870d2ca03346a34a1a8990bf44fa1c5e71e273d38b4cf10`.
- Request: `4fa75759a3457f76f626fa91103c5a5f7dcc0fc200fe5311e1f55fe9a16f2b75`.
- Plan: `5a4993dcc68bc6c3d9ff42cd896df11b31e56a508d9a0859e43e12bd1fe38e8d`.
- Worker: `689891751262a41d3e7b8bf24ad120dd23ab0e47381d3ba5114ddee16bafb311`.
- Telemetría: `89850f421774b26e26ba2ba6d0603af61cef52d953bbae7aad52d5cc7275af63`.
- Resultado telemetry: `45705f78a8a15bdd56f9804a00e650d862d2175339705dc4e228a443e3d341d1`.
- Response: `bc0db257765fd1c547cd73aa325223fcf26550a4d2bdc5790af30074ec467f1e`.
- Emergency sidecar: `6b1a1de332fab04d7636b954faa4dc5cbba6c664ab6bb1bd0e30973d95833681`.

La copia byte-exacta del perfil pendiente se conserva junto al perfil aprobado.

## Telemetría

| Métrica | Resultado |
|---|---:|
| Cargas del checkpoint | 1 |
| Llamadas a `model.generate()` | 1 |
| Carga | 92.987,80 ms |
| Decode de 4 imágenes | 25,73 ms |
| Procesamiento multimodal | 85,78 ms |
| Construcción LMFE | 2.092,15 ms |
| Generación | 46.433,63 ms |
| Decode de salida | 1,19 ms |
| Tiempo hasta primer callback LMFE | 2.250,96 ms |
| Tiempo hasta primer token | 2.261,22 ms |
| Tokens de entrada | 3.224 |
| Tokens visuales | 2.816 |
| Tokens generados | 256 |
| Velocidad tras primer token | 5,77 tokens/s |
| Tiempo LMFE acumulado | 30.166,39 ms |
| Calls LMFE | 256 |
| LMFE medio/máximo | 117,84 / 202,74 ms |
| Candidatos LMFE examinados | 21.825.195 |
| Tiempo total hasta fallo | 141.678,12 ms |

Memoria:

| Punto | Asignada | Reservada |
|---|---:|---:|
| Tras carga | 17.534.319.104 B | 17.536.385.024 B |
| Tras multimodal | 17.603.603.968 B | 17.605.591.040 B |
| Tras generación | 17.613.200.896 B | 18.922.602.496 B |
| Pico generación | 18.577.554.944 B | 18.922.602.496 B |

Etapas:

- última completada: `decode`;
- activa al fallo: `decision_validation`;
- timeout: ninguno;
- error: `Unterminated string starting at line 26 column 21`.

## Diagnóstico de latencia

El primer callback a 2,25 s demuestra que el prefill visual no consumió el timeout.
La generación completa duró 46,43 s. LMFE acumuló 30,17 s, aproximadamente el
65 % de esa ventana; constituye un cuello de botella demostrado en esta
configuración. El modelo generó hasta el máximo permitido y el documento no cerró,
por lo que también existe un problema de longitud/convergencia del schema.

No puede concluirse que LMFE sea la única causa: los tiempos se solapan con decode
autoregresivo y el callback se ejecuta en cada paso. Sí puede afirmarse que su
coste es material y que el prefill de cuatro imágenes no fue dominante.

## Clasificación y validación

- ASK válido: no.
- STOP generado por modelo: no.
- Fallback: `STOP/OUTPUT_INVALID`.
- Response y telemetría terminal: presentes.
- Emergency sidecar: presente, causa primaria preservada.
- Commit: ausente, por lo que no hay éxito.
- Retries: cero.

No se persiste texto parcial por diseño. Por tanto no puede revisarse grounding,
contraste, alucinación, IDs expuestos, naturalidad o respondibilidad.

## Integridad

D098, D103/FreeText-v1, backend, SSE y frontend no se modificaron ni desplegaron.
La sesión activa conserva `waiting_user`, E2/pregunta 3 y SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
Los contenedores permanecen healthy, Ollama vacío y H38-H61 cerrado.

## Recomendación

El siguiente incremento debe ser CPU-first y centrado en el contrato de salida:

1. reducir verbosidad obligatoria del schema ASK sin perder grounding;
2. limitar número/longitud de contrastes y claims;
3. evaluar una representación estructurada más compacta cuya pregunta siga libre;
4. comparar LMFE con otra estrategia estricta solo tras pruebas CPU equivalentes;
5. no aumentar timeout ni `max_new_tokens` sin resolver el coste por token;
6. mantener cuatro imágenes como sonda y el panel 6/8 como referencia.

No se integra `VisualQuestionerPort` hasta obtener ASK/STOP real y validado.
