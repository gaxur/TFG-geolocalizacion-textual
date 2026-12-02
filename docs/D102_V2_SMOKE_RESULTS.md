# Resultado del segundo smoke visual D102-v2

## Conclusión

Qwen3-VL-8B cargó correctamente y se invocó `model.generate()` exactamente una
vez. La generación no terminó antes del timeout de 90 segundos. El resultado
persistido fue `STOP/WORKER_TIMEOUT`, creado por el fallback determinista del
worker. No es una decisión `STOP` generada ni justificada por Qwen3-VL.

No hubo retry. No existe pregunta ni evidencia generada que pueda someterse a
valoración cualitativa.

## Gate de recursos

Cinco muestras tomadas antes de la carga mostraron:

- único proceso GPU conocido: API D098, PID 2577213, 17.817 MiB;
- GPU previamente inactiva y Ollama sin modelos;
- RAM disponible entre 76,62 y 76,64 GB;
- PSI some/full avg10 igual a 0;
- swap casi llena, sin presión activa observada.

El gate se consideró satisfactorio. Tras el intento volvió a quedar únicamente el
proceso API D098 con 17.817 MiB; RAM disponible aproximada 75,89 GB, PSI avg10 0
y Ollama vacío.

## Identidad ejecutada

| Campo | Valor |
|---|---|
| Perfil | `d102-qwen3-vl-8b-isolated-smoke-compat-20261116-v2` |
| Perfil aprobado SHA-256 | `d84f0c187a11b7b9a44d725ca478b70341e73fa691a5084d02df2aec8668d358` |
| Policy 0.2.0 | `4dd7bb6669e89a1a523d3ea7a04e523994c1d66fe026293551961d27d8bc118d` |
| Worker | `a8e520f1f8b4fedf4d89830cd14471414177d570f30273e245b5dc0d0ea6c20b` |
| Compatibilidad | `e86437fa810c7343e10983314c95eeaafce77e17460eeb619a18e305b12cff48` |
| Schema decisión | `a9398dbd1a2838d742e0d45dc17d8a724896c5735ca38d1a377084437b8299b0` |
| Snapshot Qwen3-VL | `c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe` |
| Contexto | `c42c7b73634fc45649549daac6f4ce98629acf2e401b867cbf04a82ab41ba003` |
| Request | `ec398ec04e10a7575ea746b496e1f1ec67eab118d77892f5e56b284583bd4103` |
| Resultado | `a9c5a76362168c7e80aa3c2542ce4eb93001ff8f949ad2dba1a75e4ae0d0ca4c` |

El perfil ligó Python 3.12.3, Torch 2.11.0, Transformers 5.9.0, Tokenizers
0.22.2 y LMFE 0.11.3. Se usaron los mismos seis candidatos y ocho activos
Mapillary cacheados del primer smoke, sin GT, red, descargas o H38-H61.

## Ejecución y métricas

| Métrica | Resultado |
|---|---:|
| Cargas del checkpoint | 1 |
| Invocaciones a `model.generate()` | 1 iniciada, 0 completadas |
| Retries | 0 |
| Tiempo de carga observado | aproximadamente 91 s |
| Timeout de inferencia | 90 s |
| Tiempo total aproximado | 211 s |
| Tokens de entrada | no persistidos |
| Tokens de salida | ninguno disponible |
| Pico CUDA del worker | no persistido por la rama de timeout |
| Acción generada por modelo | ninguna |
| Fallback | `STOP/WORKER_TIMEOUT` |

La llamada a generación se considera iniciada porque la carga terminó antes de
su timeout de 150 s y la duración total es consistente con la ventana posterior
de inferencia de 90 s. El worker no persistió telemetría intermedia en la rama
`WorkerTimeout`; no se reconstruyen tokens o memoria como si fueran mediciones.

## Validación ASK/STOP

- El fallback cumple formalmente el schema `STOP`.
- `automatic_retry=false` está persistido.
- No es una salida del modelo.
- No puede evaluarse grounding, discriminación, alucinación, exposición de IDs,
  naturalidad, claridad o respondibilidad.
- No existe abstención visual justificada por contenido.

## Runtime y datos protegidos

- D098 no se modificó.
- No se reiniciaron ni recrearon contenedores.
- Los tres servicios `atlas-app-*` permanecieron healthy.
- La sesión `freetext-application-db8358ac-559c-441d-a0a0-a3cba6362c41`
  continúa `waiting_user`, E2/pregunta 3, con SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
- H38-H61 no se abrió.
- No se inició reranking final u OSM.

## Propuesta de siguiente incremento FreeText-v1

La arquitectura debe evolucionar FreeText-v1, no crear otro diálogo:

```mermaid
flowchart LR
    U[Descripción o respuesta literal] --> T[Qwen3-8B]
    T --> C[CT2L exhaustivo]
    C --> P[Panel Mapillary Top-20 a 6 candidatos]
    P --> Q[Questioner visual ASK o STOP]
    Q -->|ASK| U
    Q -->|STOP| F[Ranking final del diálogo]
```

Incremento propuesto, todavía no autorizado:

1. Definir `VisualQuestionerPort` desacoplado con adaptadores Qwen3-VL y futuro
   DQ-Pilot.
2. Insertarlo después de persistir cada ranking E0-E2. E3 nunca genera pregunta.
3. Mantener Qwen3-8B, validación textual y CT2L sin cambios.
4. Persistir reserva Top-N completa, panel, hashes, decisión y evidencia junto a
   cada etapa.
5. Tratar `visual_panel` y `visual_question` como eventos SSE de componente; solo
   `waiting_user`, `completed`, `failed` y `unknown` son límites globales.
6. Conservar el último ranking CT2L si panel, VLM o validación fallan.
7. Aplicar interpretación determinista a respuestas sin modificar el literal;
   `unknown/unobservable` no son evidencia negativa y evitan repetición.
8. Mantener máximo tres preguntas y parada anticipada por `STOP` real.
9. Exponer Top-10 inicial tras E0, conversación, progreso visual e historial de
   rankings en el frontend existente.
10. Crear policy, schema público, ledger y perfil nuevos; D098 actual no se
    reutiliza.

Antes de esa integración sigue faltando una inferencia visual completada. El
timeout indica que el presupuesto de ocho imágenes y constrained decoding debe
medirse/optimizarse en un futuro smoke autorizado, sin relajar el schema ni
atribuir éxito al modelo actual.
