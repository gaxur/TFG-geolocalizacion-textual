# Plan ejecutable C2 · E1 Top-10 × dos fotografías

C2 terminó en `STOPPED_MEMORY` y se seleccionó B.
[Resultado y cierre definitivo](DQ_MULTIVISUAL_CIERRE.md).

Último ensayo multivisual. C2 conserva E1, los diez candidatos
CT2L de B y sus diez fotografías fuente. Cada candidato recibe
una segunda vista de una secuencia distinta. Los 20 JPEG únicos
están agrupados de dos en dos por candidato y todos se prepararon
con lado máximo de 448 px, incluidas las diez fotos de B. La
comparación con B cambia tanto las perspectivas como la resolución.
El criterio fotográfico y la selección quedan ligados al plan.
[Inventario sellado](../.runtime/dq-flex-es-stop-multivisual-c2/selection.json).

Las segundas vistas se eligieron de la hoja de contacto E1 y
del inventario verificado por encuadre, calidad, compatibilidad
geométrica y complementariedad. La distancia mínima dHash entre
fuentes seleccionadas fue 16. Las fotos de C10 complementan
encuadre alto de fachada y acceso comercial, con rumbos casi
iguales y cobertura exterior parcial. El rumbo calculado se
conserva como procedencia de cámara. La asociación geométrica
y la revisión del encuadre aportan evidencia de preparación.
Queda por evaluar cuánto aprovecha cada perspectiva el modelo.
La selección se hizo sin GT.

| Entrada medida con el procesador oficial | Valor |
|---|---:|
| Candidatos | 10 |
| JPEG únicos | 20 |
| Tokens visuales | 3.552 |
| Tokens totales de entrada | 3.949 |
| Presupuesto con hasta 1.024 tokens de salida | 4.973 |

La operación mantiene el checkpoint oficial DQ-Pilot en CPU
BF16/SDPA, el prompt español, el historial E1, Flexible, la parada
`question_block_closed`, DQ56 y StageLease. El validador del worker
es el mismo que el de B, verificado byte a byte. Tras el terminal
se comparará la salida nativa con el validador espacial corregido
en una comprobación independiente. Esa comprobación conserva
el resultado oficial del ensayo. La prueba offline atravesó
procesador, backend y parada con 20 fotos y un decodificador
simulado. La compatibilidad real sigue pendiente de C2.
[Prueba offline](../.runtime/dq-flex-es-stop-multivisual-c2/C2/offline.receipt.json)
· [Comprobación espacial posterior](../.runtime/dq-flex-es-stop-multivisual-c2/check-spatial-output.py).

## Identidad y preflight

| Campo | Valor |
|---|---|
| UUID | `663c60b4-6a4b-4505-bb55-daac49912fb1` |
| SHA-256 canónico del plan | `4c64761798e954bf675356424a81b25ec1b7b2de0458243b99f462582a45cdfc` |
| SHA-256 canónico de la operación | `65066a59d7a41fa2620afc621ecc01d346b83cf162db4c5f42278e5c5db4aa93` |
| SHA-256 del archivo preflight | `db52d1616e8e275d9cdc68aac789a80d674fd3a4ed74edf2bfe3ad7098353aec` |

`PASS_NO_INFERENCE` con StageLease libre, 91,06 GiB de RAM
disponible mínima, PSI avg10 de 0,00 %, cgroup de 32 GiB y cero
deltas bloqueantes. El worker pasó `--validate-only`.
El supervisor repetirá el preflight obligatorio bajo StageLease.
Cero cargas de pesos y cero inferencias en la preparación.
[Plan](../.runtime/dq-flex-es-stop-multivisual-c2/C2/packet/plan.pending.json)
· [Preflight](../.runtime/dq-flex-es-stop-multivisual-c2/C2/preflight.cpu.json).

## Ejecución autorizada

Se requiere permiso expreso por UUID, SHA-256 del plan y
caducidad UTC. Ámbito de una carga y una generación CPU, cero
reintentos y cero fallback. Con el permiso se materializa el
archivo de aprobación del supervisor para esta operación.

```bash
# Desde la raíz del repositorio, tras la autorización de C2.
campaign="$PWD/.runtime/dq-flex-es-stop-multivisual-c2"
cd "$campaign/source"
PYTHONPATH=src:. /tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python -Bs \
  -m scripts.run_dq_e1_multivisual run-authorized --profile C2 \
  --authorization "$campaign/C2/approval.operator.json" \
  --approved-sha256 "${C2_APPROVAL_SHA256:?falta el SHA de la aprobación}"
```

Si termina conforme, comparar A, B y C2 en latencia, memoria,
estabilidad, validez, novedad, discriminación y orientación.
Si falla, B queda como base operativa. H33 Flexible–Batch
permanece pendiente de la selección, con sus planes originales
conservados.
