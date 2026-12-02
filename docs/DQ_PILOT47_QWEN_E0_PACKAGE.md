# DQ-PILOT.47 — Paquete E0 preparado; ejecución pendiente de autorización

**Estado: `CPU_VERIFIED_ONLY`.** Se creó una sola sesión nueva en un
almacenamiento aislado. La ruta usa el mismo núcleo de tokenización y generación
del intento 3, sin cambiar su cargador ni A/B. No hay aprobación GPU, reserva de
ejecución, resultado real, ranking ni autorización para CT2L o DialogueVPR.

## Identidad y verificación

- Paquete: `dq-pilot47-e0-20261122T180926Z`. Custodia local: directorio privado
  `/tmp/opencode/dq-pilot47-e0-20261122T180926Z`; los pesos no se copian ni
  versionan. `package/` contiene las entradas; `sessions/` contiene el estado
  durable. La prueba CPU no publicó documentos en `inbox/`.
- Sesión: `dq-iterative-11547e4a-8f2e-47d1-8122-9b9f02b1e172`.
  Operación E0: `5891c2d5-929b-47d0-94da-fcbfff27c6f0`.
- Literal original: **Estoy en una plaza amplia rodeado de edificios**.
  FastAPI devolvió `waiting_authorization / QWEN_E0`, modo `prepare_only`,
  `gpu_used=false`, sin operación supervisada abierta, sin pregunta ni ranking.
  La comprobación HTTP usó una instancia de prueba sobre este directorio; no
  se reconfiguró la API del MVP ni se registró una operación real en ella.

| Identidad SHA-256 | Valor íntegro |
| --- | --- |
| Paquete (mapa canónico de archivos) | `16a124ad0673ee992ba6c0269ffa4845a1aa8f11ef8caf93fc34bb04fb2ff7b2` |
| Literal UTF‑8 | `09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b` |
| Entrada canónica de la operación | `b8fcffa4e1e9e88cb00e965d56a01e136531d66b43e96147093eea8413b92d6c` |
| Operación canónica | `7ceb4ebc534f3492e044ca087a6d78a11b1b2f64be93dc0ebec9b9a0166d2793` |
| Snapshot canónico FastAPI (sin campo de hash) | `54f9d4b587f44184e9a53c3cffedfdccfab2f3fb33f33f5439ac31b2f76bffa8` |
| `session.json` (bytes) | `a2c222c7b4100fb9dde0a633a51a3c2d91836b053626168bb45d67662e7d990f` |
| `request.json` (bytes) | `f6be1935ca3ce525856e422322c077cd48cfa8b9a0021094f95194b96f10fcd6` |
| `plan.json` (bytes; configuración FastAPI) | `c4ef5fbccb02bb3f966c98813001a4debbdffa8a59752ba309796ed4f4a78fd6` |
| `operation.json` (bytes) | `032b70dd363d66304d27f44d22b0d59ec1d25f5fa0ea5d5159dc60b59f35f1a1` |
| `registration.json` (bytes) | `6176246755ae64b1635134da2ae768413d3ded8b61c451cb8cdb74565359db92` |
| `gallery-binding.json` (bytes) | `52931963274ea0ca9ffa2a145e27a0b987f0f9b5cab4eb5bc9831df974e2c4e5` |
| `authorization.pending.json` (bytes; no concede permiso) | `33ccfd206cdbb793f12b364cb804f6e14a84c80bf9d5c9daf9e89a6a5bdab3d5` |
| `cpu-verification.json` (bytes) | `7b1044bb73e85f521f6d5f93ff3c8a48344eebf949bf9c9ea6b23e66bdac3013` |
| Prompt histórico | `b69b0bf40244c69a968df5078b0ce1497ad192cb5f920bea9dc27fc19d0a4583` |
| Transcript histórico | `92c1b38c346824d70f14a4b2ea032980d684be5a6d3e93830833a9ea9513c9b2` |

`plan.json` incluye el inventario de fuentes por archivo. No editar el paquete
ni sustituir fuentes manteniendo el mismo ID o aprobación. La preparación es
reproducible con `prepare` y `verify-cpu` del [lanzador](../scripts/run_dq_pilot47_qwen_e0.py),
pero otra preparación tendría IDs y hashes propios y no hereda esta custodia.

## Worker y protecciones congeladas

- `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218`, manifiesto
  `d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570`, imagen local
  ARM64 `sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72`.
- El [envoltorio DQ47](../scripts/run_dq_pilot47_qwen_e0_worker.py) liga la nueva
  sesión y el resultado. `tokenize` y `generate` son las mismas funciones
  DQ32 que importó el [worker DQ38](../scripts/run_dq_pilot38_qwen_e0_worker.py):
  SHA `f095e317e418b88475168ac5752a5957be5a20819c475f5d8ef7bd14fc385b06`.
  `torch_dtype='auto'`, `device_map='cuda'`, `local_files_only=True`,
  `trust_remote_code=False`, sin `HF_DEACTIVATE_ASYNC_LOAD`.
- Greedy, semilla 0, 256 tokens nuevos, sin thinking ni truncamiento,
  contexto 40960, EOS `[151645,151643]`, PAD 151643, `temperature/top_k/top_p=None`.
- B `dq-pilot37-qwen-e0-memory-policy-b-v1` SHA
  `df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145`;
  ciclo DQ37 SHA `28b32e2b98af0d8abf1a283521d1fa7342fedba4f216463491484603906e3fe5`.
  A sigue siendo el default y se rechaza para este paquete. Una carga e
  inferencia, 360 s de fase controlada, sin retry/fallback/descarga/red, sin
  otros modelos. El contenedor monta entradas y fuentes de solo lectura y
  tiene una salida separada del commit del supervisor.

## Qué pasó en CPU y qué falta comprobar

| Verificación | Resultado |
| --- | --- |
| Snapshot completo, código, imagen y tokenizer | PASS. Solo se leyeron archivos para hashes; no se materializaron tensores del modelo. Imagen exacta con `runc`, sin `DeviceRequests`, sin red. Transformers 5.9.0, 203 tokens y plantilla sin thinking. Docker `ExitCode=0`, no OOM, PID 0. |
| FastAPI y terminal | 23 tests CPU focalizados; suite ampliada: 126 tests y 70 subtests aprobados, incluido replay de B. Correspondencia con sesión, hashes/worker, aprobación pendiente rechazada, STOP con salida parcial descartada, otra operación rechazada e idempotencia tras reenvío. Los terminales de prueba nunca entraron en el buzón real. |
| Dos ventanas pasivas, antes y después | Últimas muestras 18:09:36 y 18:09:48 UTC: 94.738.900 y 94.749.608 KiB de `MemAvailable`; PSI `avg10` some/full 0 y deltas PSI 0 dentro de ambas ventanas. Deltas de swap-in/out, reclaim directo y `oom_kill` iguales a 0 dentro de esas ventanas. Se inventariaron procesos por RSS y nombres de contenedores sin modificarlos. |
| Swap y Ollama | 2.820 KiB libres de 16.777.212 KiB de swap: margen casi nulo, sin intercambio observado en las ventanas. Una consulta local pasiva de Ollama aparte devolvió cero modelos; no acredita el estado futuro. |
| Preflight de ejecución | **Pendiente**, no `PASS`: no se consultó CUDA para la preparación ni había cgroup de un worker real. Repetir estado host, Ollama, CUDA compute, dispersión de memoria y contadores justo antes de ejecutar. Registrar PSI, reclaim/swap/OOM del cgroup cuando exista, sin sustituir métricas ausentes por cero. |

Los gates históricos permanecen: `MemAvailable` ≥40 GiB, dispersión preflight
≤1 GiB, RSS y pico Torch ≤32 GiB; PSI some/full ≥0,10 % (avg10 o reciente,
según la fase), actividad de swap, OOM, reclaim del cgroup, segundo reclaim
global dentro de 10 s bajo las condiciones de B, CUDA ajena, Ollama residente,
evidencia ausente o timeout impiden el éxito. El pico CUDA no se deduce del RSS.
Postflight separa la terminación del contenedor, ausencia de CUDA, cumplimiento
B y liberación Torch; solo publica una salida si todas las evidencias son
válidas. El STOP DQ38 por PSI durante la carga puede repetirse; el preflight y
los tests CPU no acreditan que la GB10 soporte esta carga ahora.

FastAPI usa el [contrato DQ46](DQ_PILOT46_SUPERVISED_RESULTS.md). En ejecución,
el lanzador validará la autorización, reservará de forma exclusiva, comprobará
el estado vivo y, después del postflight, sellará y entregará el terminal al
mismo servicio durable. Los fallos no habilitan CT2L. Incluso tras éxito,
CT2L requiere nueva autorización y pruebas de liberación: el vínculo de
catálogo solo registra metadatos de los 253 candidatos, no autoriza un worker.
Si se perdió la respuesta después de sellar, el subcomando `deliver` vuelve a
entregar el mismo terminal sin GPU ni nuevo intento.

## Comando propuesto — no ejecutado

Desde la raíz del repositorio, **solo después de la segunda aprobación**:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m scripts.run_dq_pilot47_qwen_e0 execute \
  --package /tmp/opencode/dq-pilot47-e0-20261122T180926Z/package \
  --approval /tmp/opencode/dq-pilot47-e0-20261122T180926Z/authorization.approved.json \
  --memory-policy B
```

La aprobación no existe todavía. Después de recibirla, el operador deberá
materializarla fuera de `package/` a partir del pendiente exacto: `approved`
y `gpu_authorized` verdaderos, `expires_at_utc` en UTC con sufijo `Z`,
`pending_sha256` y `cpu_verification_sha256` con los hashes íntegros de la
tabla. `ct2l_authorized` y `dialoguevpr_authorized` siguen en falso. Una reserva
o un preflight fallido consumen esta oportunidad; no se reintenta.

**Texto de autorización solicitado:**

> Autorizo una única ejecución GPU de Qwen E0, bajo política B intacta y con
> timeout de 360 s, solo si pasa el preflight vivo, para el paquete
> `dq-pilot47-e0-20261122T180926Z`, sesión `dq-iterative-11547e4a-8f2e-47d1-8122-9b9f02b1e172`,
> operación `5891c2d5-929b-47d0-94da-fcbfff27c6f0`, SHA-256 de paquete
> `16a124ad0673ee992ba6c0269ffa4845a1aa8f11ef8caf93fc34bb04fb2ff7b2`,
> pendiente `33ccfd206cdbb793f12b364cb804f6e14a84c80bf9d5c9daf9e89a6a5bdab3d5`
> y verificación CPU `7b1044bb73e85f521f6d5f93ff3c8a48344eebf949bf9c9ea6b23e66bdac3013`.
> Caduca el `<AAAA-MM-DDTHH:MM:SSZ>`. No autorizo CT2L, DialogueVPR ni reintentos.
