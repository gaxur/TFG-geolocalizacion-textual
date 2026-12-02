# DQ-DEV.6.6: caché Triton y tercera ejecución visual H26/E0

## 1. Decisión

```text
H26_VISUAL_E0_FAILED
```

La caché ejecutable y aislada de Triton quedó corregida y validada. Qwen3-VL-8B
cargó, generó 160 tokens reales y ejecutó XGrammar durante toda la generación.
La salida alcanzó exactamente `max_new_tokens=160` antes de cerrar el JSON y
falló al parsearse. No existe una decisión ASK/STOP/ABSTAIN estructuralmente
válida ni una pregunta publicable.

La llamada fue única, la autorización quedó consumida y no hubo retry, reparación
de JSON, fallback o cambio de parámetros.

## 2. Causa raíz heredada

DQ-DEV.6.5 usaba:

```text
/tmp: rw,noexec,nosuid
```

Triton compiló `cuda_utils.cpython-312-aarch64-linux-gnu.so` bajo `/tmp`, pero el
kernel impidió mapear la biblioteca por `noexec`. El modelo había cargado, pero la
generación terminó antes del primer token.

## 3. Corrección exacta

Se añadieron componentes DQ-DEV.6.6 nuevos; DQ-DEV.6.5 no se sobrescribió:

- `config/dq_dev66_triton_cache_policy.json`;
- `scripts/run_dq_dev66_visual_docker.py`;
- `scripts/run_dq_dev66_visual_container.py`;
- `scripts/prepare_dq_dev66_visual_retry.py`;
- `scripts/authorize_dq_dev66_visual_retry.py`;
- `tests/test_dq_dev66_triton_cache_launcher.py`.

Configuración de caché:

```text
TRITON_CACHE_DIR=/run/dq66-triton/cache
--tmpfs /run/dq66-triton:rw,exec,nosuid,nodev,size=256m
--tmpfs /tmp:rw,noexec,nosuid,nodev,size=4g
```

La ejecución permanece habilitada solo en el tmpfs privado de Triton. `/tmp`
conserva `noexec`; el rootfs sigue read-only y no se monta ninguna caché Triton
del host. El tmpfs nace vacío y desaparece con el contenedor.

También se fijaron:

```text
HOME=/tmp/dq66-home
HF_HOME=/tmp/dq66-huggingface
TORCHINDUCTOR_CACHE_DIR=/tmp/dq66-torchinductor
```

No se usaron `--privileged`, cambios de AppArmor/seccomp, instalaciones,
descargas o una imagen distinta. Se aplicó `--cap-drop ALL`.

El primer validate DQ-DEV.6.6 detectó que el output bind-mounted no era escribible
sin `DAC_OVERRIDE`. Se corrigió preparando únicamente el directorio nuevo de
salida con modo `0777`; no se ampliaron capacidades ni permisos de entradas. Ese
validate fallido no consumió autorización ni ejecutó GPU/modelo.

## 4. Docker efectivo

```text
image       crosstext2loc-gb10:f511
image ID    sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72
network     none
rootfs      read-only
cap-drop    ALL
/tmp        tmpfs rw,noexec,nosuid,nodev
Triton      tmpfs rw,exec,nosuid,nodev, privado
```

Código, piloto, autorización, modelo, fotografías y dependencias XGrammar se
montaron read-only. Solo el output host fue writable.

Identidades:

| Componente | SHA-256 |
|---|---|
| Policy de caché | `c04bdfa9877f05cb529b34fd3579af9efbb360454322cbac28c415ea767a88c0` |
| Launcher Docker | `523dd8c51f0b750efdc099aa539915b0f92c506a008bea6d6b270aafc8bae049` |
| Supervisor interno | `eace5930c2f18581731064f7b236674269f58e65f19ffb88dca94d634d9296ca` |
| Profile | `e4e9a4cc73f2053ef125c654d510c7005d4ff513c72776e355bbfd8371cd02a4` |
| Plan | `caa3681e1936cee9c560305eb4abff5351c1665f924c49f9e159b9b98ca910ef` |

## 5. Verificación de la caché

El validate final se ejecutó dentro de F511, con los mismos mounts y comando base
que la inferencia, pero sin `--gpus`.

Comprobó:

- Python `/usr/bin/python`;
- Torch 2.11 y Transformers 5.9;
- XGrammar 0.2.1 y tvm-ffi 0.1.9;
- mounts efectivos desde `/proc/self/mountinfo`;
- `/tmp` realmente `noexec`;
- cache Triton dedicada sin `noexec`;
- write, fsync, readback y delete;
- espacio libre superior a 128 MiB;
- variables de entorno exactas;
- output writable;
- request, contexto, fotos, modelo y módulos locales legibles;
- `--validate-only` del worker.

La comprobación específica de ejecución copió `libdl.so.2` a la caché privada y
la cargó mediante `ctypes.CDLL`. El archivo se eliminó después. No se compiló un
kernel GPU, no se inicializó CUDA y no se cargaron pesos.

```text
validate v1 supervisor 3688fd29f62b321a9e8cf25a674a4292cd5b65fecd3dd623015d18403b5fc5a6
validate v2 supervisor 3a49d1e3c0769fdf58747af2a717cb509f436d1e0b31e193fae9919bcfd6420e
```

## 6. Regresión

Las pruebas DQ-DEV.6.6 cubren:

- cache Triton dedicada `exec`;
- `/tmp` general `noexec`;
- red desactivada y rootfs read-only;
- `cap-drop ALL` y ausencia de `--privileged`;
- un único bind mount host writable;
- inputs read-only;
- cache efímera sin cache host;
- `TRITON_CACHE_DIR` exacto;
- carga de SO antes de delegar al worker;
- validate sin GPU;
- Python del contenedor;
- rechazo de la autorización consumida DQ-DEV.6.5;
- hashes científicos congelados.

Los resultados finales de tests se registran en la sección 13.

## 7. Componentes e inputs preservados

| Componente | SHA-256 |
|---|---|
| Policy visual | `34127846d8e08dc2bbd66c15af0ff8c79fa27065c272fb280baa5bf6589f02bd` |
| Selector | `789d54c2fe36e308e158d5de45a0991ec85cba65eba798a7ee2cfc32955e03a1` |
| Orquestador | `9cf41cd287a579375e56731a1c30484790dded2d7533c9c0537c6881eccaf986` |
| Worker | `77cb7538f55192326554fdf1c189a3e97d512dfc7149b07731f6f5abce4332a2` |
| Ranking A3/E0 | `00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe` |
| Request/prompt | `ef17f8f890361cf9951bfe6594470b866ba5fc56ea9b98259bdaaabadcd55807` |
| Contexto | `a6a90385d6e772735f087f215b793aeeaa0ee5528577862719e9f4450b880da9` |

Request, contexto, panel, aliases y cache manifest son byte-exactos respecto a
DQ-DEV.6.2. Se conservaron modelo/revisión, snapshot, BF16, SDPA y
`max_new_tokens=160`.

Revisión humana reutilizada sin repetirla:

```text
human review 874b7f45057badc967499a055b5b2b83fd7be020ee46a4ac6f0eb7660b7c7c38
panel gate   9ef935c95076929684423bdfbb9be740481707a023ebc842a8b0df724c2df513
```

## 8. Preflight y autorización

`stable-swap-v2` pasó con Atlas detenido, cero procesos compute, aproximadamente
90,8 GB de RAM disponible y cero deltas de swap-in/out, reclaim directo, major
faults u OOM. La memoria dedicada GB10 continúa como `N/A` por ser unificada.

```text
resource preflight c66f49c1e1b6e42c2ca85e5a212f8d92388d2c8932ce2341725f992be3f4ee3c
```

Autorización nueva:

```text
/tmp/opencode/dq-dev66-h26-visual-authorization-v1/authorization.approved.json
SHA-256 5a1ab236e6948912cb309dcf8322f3718c73c8319e1b21086ba48ecdfac3bd1e
```

Autoriza una llamada, cero retries, sin red, GT, H38-H61, fallback, CT2L o Qwen
textual. Declara consumidas y no reutiliza las autorizaciones DQ-DEV.6.4/6.5.

## 9. Inferencia real

Se ejecutó una única carga y una única generación física:

```text
model loads                         1
physical generation calls           1
automatic retries                   0
model load                           95,598 s
generation                           19,803 s
first token                          4,183 s desde inicio de generación
generated tokens observed           160
maximum new tokens                   160
generation stream ended              true
XGrammar calls                       160
XGrammar total                       9,762 s
XGrammar mean                        61,012 ms/call
tokens/s after first                 10,182
worker elapsed                       116,584 s
supervisor elapsed                   137,284 s
maximum observed GPU memory          18.130 MiB
```

La caché Triton funcionó: no reapareció `failed to map segment`, hubo primer token
y la generación llegó a su límite.

## 10. Resultado y validación

Fallo terminal:

```text
JSONDecodeError: Expecting value: line 18 column 14 (char 443)
```

Etapa:

```text
post_generation_json_parse_after_max_new_tokens
```

La salida alcanzó exactamente los 160 tokens permitidos y no formó un JSON
completo. El worker no publica `raw_output` cuando falla el parse, por lo que no
existe texto parcial autorizado que conservar como pregunta.

Validación estructural:

```text
FAIL
```

Validación semántica:

```text
NOT_APPLICABLE_NO_VALID_DECISION
```

No se reconstruyó, reparó o completó el JSON. No se infirió ASK, STOP o ABSTAIN a
partir de fragmentos. No existe pregunta exacta, aliases seleccionados, evidencias
elegidas por el modelo o justificación validable.

## 11. Artefactos congelados

```text
attempt.json    85bf30144ae8662f8083d9bba34c46fe0f3c62c533dea6a053d7336b66463eea
supervisor.json 6e434adcfe5c0415de6406cc3ff062c27907442ed3567ed4d19cdd96e5091ffd
failure.json    d81fbb8be50dfc5d01ffa627436a7e936d4b0b18cc72150a3dd813336bc94816
telemetry.json  384b30f4c02bd8f4d472b272eb132a91202c80cc2471a0d11baaf1c411307ca2
```

No existen `response.json` ni `commit.json`. Los JSON del worker fueron publicados
`0644` por el supervisor interno, sin corrección externa posterior.

## 12. Integridad

- H26 histórico y ranking A3/E0 intactos;
- H27 A0/R0 y Qwen pendiente intactos;
- D098 preservado y Atlas detenido;
- cero procesos compute al cierre;
- H28-H37 no iniciados;
- H38-H61 y GT cerrados;
- no E1, DQ-Pilot, CT2L, Qwen textual o respuesta humana;
- no pregunta determinista, reparación o fallback;
- no commit, push, PR o merge.

## 13. Verificación final

```text
82 tests PASS
2 warnings deprecación SWIG, no bloqueantes
py_compile PASS
git diff --check PASS
```

Las suites cubrieron launcher/caché DQ-DEV.6.6, regresión DQ-DEV.6.5, policy
visual, piloto/panel/revisión, worker, telemetría y el antecedente Triton D114.4.
Al cierre, la imagen F511 conserva su ID, Atlas sigue detenido y no existen
procesos compute GPU.

## 14. Próximo paso

La infraestructura Triton está resuelta. El bloqueo restante es contractual: 160
tokens no bastaron para cerrar el JSON generado en esta llamada.

Un experimento futuro tendría que decidir y congelar, antes de otra autorización,
una de estas alternativas: aumentar el presupuesto de salida o compactar el
schema/prompt sin cambiar su semántica. Eso constituye una nueva identidad y no
se ejecuta automáticamente. DQ-DEV.6.6 termina sin reintento y sin avanzar a E1.
