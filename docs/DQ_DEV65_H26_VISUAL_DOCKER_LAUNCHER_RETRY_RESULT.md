# DQ-DEV.6.5: launcher Docker F511 y reintento visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

El launcher host incorrecto de DQ-DEV.6.4 fue sustituido por una frontera Docker
F511 verificable. Las pruebas CPU, el `validate-only` dentro del contenedor y
`stable-swap-v2` pasaron. Se creó una autorización nueva y se ejecutó una única
llamada física a Qwen3-VL-8B.

El modelo completó su carga, pero la generación falló antes del primer token:
Triton compiló una extensión en `/tmp` y no pudo mapearla porque el tmpfs del
launcher tenía `noexec`. No existe una decisión ASK/STOP/ABSTAIN válida ni una
pregunta. No hubo retry ni fallback.

## 2. Causa raíz y corrección

DQ-DEV.6.4 declaraba F511 en el perfil, pero no existía un launcher que impusiera
esa frontera. El comando invocó directamente el worker con el Python host.

DQ-DEV.6.5 añade:

- `scripts/run_dq_dev65_visual_docker.py`, launcher host hash-bound;
- `scripts/run_dq_dev65_visual_container.py`, preflight/delegador interno;
- `scripts/prepare_dq_dev65_visual_retry.py`, materializador inmutable;
- `scripts/authorize_dq_dev65_visual_retry.py`, autorización one-shot;
- `tests/test_dq_dev65_visual_docker_launcher.py`, regresión estática.

El worker y los algoritmos de policy, selector y orquestador no se modificaron.

## 3. Identidad Docker y montajes

```text
image    crosstext2loc-gb10:f511
image ID sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
network  none
rootfs   read-only
```

Montajes read-only:

- repositorio integrado;
- piloto H26/E0;
- autorización exacta;
- snapshot Qwen3-VL;
- caché de fotografías autorizadas;
- distribuciones XGrammar 0.2.1 y tvm-ffi 0.1.9 auditadas en D114.1.

Solo el directorio de ejecución se montó writable. El launcher verifica mediante
`docker image inspect` el ID real del tag y rechaza roots ausentes, symlinks,
hashes divergentes, output existente y autorizaciones incompatibles.

Hashes del runtime:

| Componente | SHA-256 |
|---|---|
| Launcher Docker | `b55806a5383afc9a29e5e98584d751ff82ae5ee7b9a9168c69a7dd6744259b23` |
| Supervisor interno | `daf3cec9a9050c25e3aa019ed31b680f71b7b81acdaa2df21976b13f405fbd3e` |
| Worker congelado | `77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2` |

## 4. Identidades científicas conservadas

| Componente | SHA-256 |
|---|---|
| Policy | `34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd` |
| Selector | `789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1` |
| Orquestador | `9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986` |
| Ranking H26 A3/E0 | `00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe` |
| Request/prompt | `ef17f8f890361cf9951bfe6594470b866ba5fc56ea9b98259bdaaabadcd55807` |
| Context | `a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9` |

Request, contexto, panel, aliases, schema y cache manifest son byte-exactos
respecto a DQ-DEV.6.2. Se mantienen BF16, SDPA, `max_new_tokens=160`, modelo
`Qwen/Qwen3-VL-8B-Instruct`, revisión `0c351dd...` y snapshot
`c6546ea3...7abe`.

La revisión humana existente se reutilizó porque contexto e imágenes coinciden:

```text
human review 874b7f45057badc967499a055b5b2b83fd7be020ee46a4ac6f0eb7660b7c7c38
panel gate   9ef935c95076929684423bdfbb9be740481707a023ebc842a8b0df724c2df513
```

No se modificaron fotografías ni se inventaron rasgos observables.

## 5. Pruebas sin inferencia

Regresión focal:

```text
13 passed
py_compile PASS
git diff --check PASS
```

La suite comprueba Docker F511, ausencia de Python host, red desactivada,
read-only/writable mounts, diferencia GPU entre validate/execute, hashes
congelados y rechazo contractual de la autorización DQ-DEV.6.4.

El primer validate Docker detectó correctamente que F511 no incluía XGrammar:

```text
ModuleNotFoundError: No module named 'xgrammar'
model loads 0
physical inferences 0
authorization consumed false
```

Se montaron read-only únicamente XGrammar/tvm-ffi ya auditados, sin instalar,
descargar o modificar la imagen. El segundo validate pasó:

```text
python executable /usr/bin/python
torch             2.11.0a0+eb65b36914.nv26.2
transformers      5.9.0
xgrammar          0.2.1
tvm-ffi           0.1.9
CUDA initialized  false
models loaded     false
physical calls    0
```

Artefactos:

```text
validate v1 supervisor 8120d4b956a203ae4c362555b013d42817e85defb22020da7da6d29e785d3543
validate v2 supervisor af6955a6c450ee03e550d878d4076f091d7f61c88c649ebd65027ef33ee470cd
profile v2             0c1ee4ff50ffe311a9cb6621e2142036270bb2eb9b4b986eeb23a7c043853bb5
plan v2                2797a920e537ca104d9fd1f2c0951045d49dd99a1cc662bf2d3be71755bd1eca
```

## 6. Preflight y autorización

`stable-swap-v2` pasó con Atlas detenido, cero procesos compute, Ollama sin
modelos, aproximadamente 91,8 GB de RAM disponible y cero deltas de swap-in/out,
reclaim directo, major faults u OOM. En GB10 unificada `nvidia-smi` informa la
memoria dedicada como `N/A`; no se infiere una capacidad.

```text
preflight SHA 781ba9175252ba75377f973a4b44ee7c3812fb5fefdc98b75ee57f386a998222
```

Autorización nueva:

```text
/tmp/opencode/dq-dev65-h26-visual-authorization-v1/authorization.approved.json
SHA-256 1e0d865beff959d593656303c79b6cce91376215fe3013d3dd1433bda9b6832e
```

Autoriza una llamada, cero retries, sin red, GT, H38-H61, fallback, CT2L o Qwen
textual. La autorización DQ-DEV.6.4 `1d45f079...d359c` no se reutilizó.

## 7. Ejecución real y fallo

Se inició exactamente una ejecución Docker con GPU. La telemetría demuestra:

```text
model loads                   1
physical generation calls     1
automatic retries             0
model load                    92.691 s
generation stage start        93.997 s
elapsed worker                97.167 s
supervisor wall time          117.597 s
generated tokens observed     0
first token                   null
ASK/STOP/ABSTAIN              null
fallback                      false
```

Fallo exacto:

```text
ImportError: /tmp/.triton/cache/.../cuda_utils.cpython-312-aarch64-linux-gnu.so:
failed to map segment from shared object
```

Etapa:

```text
generation_after_model_load_before_first_token
```

La causa es el flag `noexec` del tmpfs `/tmp`: Triton pudo compilar su extensión,
pero el sistema impidió mapear el objeto compartido. No es un fallo pre-modelo y
no constituye una salida semántica del VLM.

Los JSON internos se publicaron inicialmente `0600` por el contenedor. Se cambió
solo el modo a `0644` para lectura y congelación; sus bytes no se modificaron.

## 8. Artefactos finales

```text
attempt.json    2719e563f15b8583c40bc0c76f22e5297cabc27a5fe09a6a374f6e0541238dc4
supervisor.json f27283f6b9b5b23692703c523e1a12ef485a4edf9ddb4555dd9ddcfb19f65923
failure.json    939360e889edb4757e5fd0f8d0fb5faf2d6692c17d68a5d72b95bf0a45f01027
telemetry.json  52df0bb5f982c0a4286d2045719827796cf3b5a26a4688c10d9a20e3f534b2d3
```

No existen `response.json` ni `commit.json`. No hay pregunta, evidencias elegidas
por el modelo o justificación semántica que validar. La validación estructural y
la evaluación de utilidad semántica no proceden.

## 9. Integridad

- H26 histórico y ranking A3/E0 intactos;
- H27 A0/R0 y Qwen pendiente intactos;
- D098 preservado y Atlas detenido;
- cero procesos compute al cierre;
- H28-H37 no iniciados;
- H38-H61 y GT cerrados;
- no E1, DQ-Pilot, CT2L, Qwen textual o respuesta humana;
- no commit, push, PR o merge.

## 10. Próximo paso

La corrección mínima futura es proporcionar una caché Triton writable y
ejecutable aislada, por ejemplo mediante un tmpfs dedicado sin `noexec`, manteniendo
el resto del rootfs read-only. Debe probarse con un preflight Triton CPU/config
que no cargue el modelo y requiere profile, plan, validate, stable-swap y
autorización nuevos.

No se realiza ese tercer intento en DQ-DEV.6.5: la autorización está consumida y
la política exige cero retries.
