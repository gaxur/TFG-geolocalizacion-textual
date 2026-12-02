# Resultado del smoke GPU compacto D105

## Conclusión

Qwen3-VL-8B cargó y ejecutó una llamada `model.generate()` con XGrammar. Generó
un JSON compacto completo en 49 tokens, por debajo del límite 128. El documento
pasó la gramática y el JSON Schema Draft 2020-12, pero la validación semántica lo
rechazó porque la pregunta no incluía una opción explícita de desconocimiento o
imposibilidad de observación.

El worker publicó `STOP/OUTPUT_INVALID` como fallback determinista. No existe una
decisión ASK válida ni `commit.json`; el smoke no es éxito técnico o visual.

## Gate

- único proceso GPU previo: API D098, PID 2577213, 17.817 MiB;
- Ollama vacío;
- PSI some/full avg10 igual a 0;
- RAM disponible 77,51-77,55 GB;
- swap casi llena sin presión activa observada.

Gate: `PASS`.

## Identidad

- Perfil pendiente: `5357b9eaf9cd0caeaa76312d250ca30d2db76eb3384054d25b64ed6b93e906b1`.
- Perfil aprobado: `2ee723036ff43c7d2ac1030d8ecaa232a6b85fe8a19281d0e0a1ac7f6f6a37d7`.
- Contexto: `9da2522a17de91d71870d2ca03346a34a1a8990bf44fa1c5e71e273d38b4cf10`.
- Request: `01d0ecc2bdbc068a70756a964613a1cae7a22474ee1c61a3037e417c584ea735`.
- Alias map: `9f8d9abd5029634f5b6ec5a84f893dbecfdbd309395b6efc7f5d42f37ea23bb4`.
- Schema dinámico: `fd6cac68c105f03d678a2c098dd58fe1cb127ff76c595e8a852434487b4d9de8`.
- Response: `a17b12ec63f6800d2e626f0fa6c0f59ec7086063ceac69d7ca690007b76a3488`.
- Telemetría: `6b153073168d5921643faa69f2e011f158d59346e4e29fe303b14bb9e26815fd`.
- Emergency sidecar: `9d510750fe50712a23815e21f9b0fb2b5dbc9e62948ce564835a6d83aec44bfa`.

La copia del perfil pendiente se conserva byte-exacta junto al aprobado.

## Métricas reales

| Métrica | Resultado |
|---|---:|
| Cargas | 1 |
| Llamadas `model.generate()` | 1 |
| Carga | 92.750,52 ms |
| Decode imágenes | 29,14 ms |
| Procesamiento multimodal | 94,56 ms |
| Construcción XGrammar | 1.034,25 ms |
| Primer callback | 2.655,87 ms |
| Primer token | 2.661,93 ms |
| Generación | 7.261,59 ms |
| Tokens entrada/visuales | 3.037 / 2.816 |
| Tokens salida | 49 |
| Velocidad | 10,44 tokens/s |
| XGrammar acumulado | 2.925,44 ms |
| XGrammar medio/máximo | 59,70 / 502,25 ms |
| Total hasta fallo | 101.198,26 ms |

Memoria CUDA:

| Punto | Asignada | Reservada |
|---|---:|---:|
| Tras carga | 17.534.319.104 B | 17.536.385.024 B |
| Tras multimodal | 17.603.599.360 B | 17.605.591.040 B |
| Tras generación | 17.613.193.216 B | 18.677.235.712 B |
| Pico | 18.527.831.552 B | 18.677.235.712 B |

Última etapa completada: `decode`. Etapa activa al fallo:
`decision_validation`. No hubo timeout ni retry.

## Clasificación y validación

- JSON completo: PASS.
- XGrammar strict: PASS.
- Draft 2020-12: PASS.
- Rama generada: ASK candidata.
- Longitud estructural: PASS, 49/128 tokens.
- Unknown/unobservable explícito: FAIL.
- Validación semántica completa: FAIL.
- Grounding slot-imagen: no evaluado; la validación terminó antes.
- ASK válido: no.
- STOP generado por modelo: no.
- Fallback: `STOP/OUTPUT_INVALID`.
- Commit de éxito: ausente correctamente.

El sistema no persiste texto generado inválido. Por ello no puede revisarse la
pregunta, su naturalidad, rasgo visual, aliases visibles o alucinaciones. Tampoco
procede abrir imágenes para atribuir grounding a un ASK que no superó validación.

## Diagnóstico de rendimiento

Frente a D104:

- salida 256 → 49 tokens;
- generación 46,43 → 7,26 s;
- decoder 30,17 → 2,93 s;
- primer token similar, ~2,66 s;
- XGrammar consume aproximadamente 40 % de la generación, aún material pero muy
  inferior al 65 %/30 s de LMFE.

D105 resuelve truncamiento y coste principal, pero el prompt/schema no garantizan
por sí solos que el texto incluya la cláusula de incertidumbre. La validación
fail-closed funcionó como estaba diseñado.

## Integridad

D098, D103/FreeText-v1, backend, SSE y frontend permanecen sin cambios. La sesión
activa conserva `waiting_user`, E2/pregunta 3 y SHA
`7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
Los contenedores siguen healthy, Ollama vacío y H38-H61 cerrado.

## Recomendación

El siguiente incremento debe permanecer CPU-first:

1. hacer estructural la capacidad de unknown/unobservable, por ejemplo un campo
   compacto host-materializable o una pregunta visible compuesta por el host sin
   convertir su intención en plantilla;
2. conservar generación libre de la pregunta principal;
3. probar que todas las salidas ASK materializadas incluyen una vía de abstención;
4. no cambiar imágenes, modelo o XGrammar simultáneamente;
5. solicitar otro smoke solo tras congelar un contrato nuevo.

No se integra `VisualQuestionerPort` hasta obtener ASK/STOP completo, grounded y
validado.
