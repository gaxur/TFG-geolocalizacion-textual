# DQ-PILOT.3: auditoría de almacenamiento y plan de descarga

## Resultado

```text
NO_SUITABLE_PERSISTENT_DESTINATION_AVAILABLE
NO_OFFICIAL_WEIGHT_SHARDS_REUSABLE
SEQUENTIAL_FAIL_CLOSED_DOWNLOAD_PLAN_PREPARED
WEIGHTS_GPU_AND_INFERENCE_NOT_USED
```

La máquina solo dispone de un filesystem persistente de datos: la partición ext4
raíz. `/home`, `/tmp`, las dos cachés Hugging Face y Docker consumen el mismo
espacio. No existe un segundo disco, NFS/NAS, volumen compartido o montaje en
`/mnt`/`/media`. El único filesystem con capacidad suficiente es `/dev/shm`, que
es tmpfs en RAM y no es persistente.

No se borraron o movieron archivos, no se limpiaron cachés, no se ejecutó
`docker prune`, no se descargaron pesos y no se usó GPU.

## Volúmenes disponibles

| Destino | Fuente/tipo | Disponible | Persistente | Escribible por operador | Apto |
|---|---|---:|---|---|---|
| `/` | `/dev/nvme0n1p2`, ext4 | 6.541.586.432 B | Sí | Sí en rutas propias | No |
| `/home/dataai/models/hf` | mismo ext4 raíz | 6.541.586.432 B | Sí | Sí | No |
| `/home/dataai/.cache/huggingface/hub` | mismo ext4 raíz | 6.541.586.432 B | Sí | Sí | No |
| `/tmp/opencode` | mismo ext4 raíz | 6.541.586.432 B | Sí en este host, pero temporal por convención | Sí | No |
| `/var/lib/docker` | mismo ext4 raíz, overlay2 | mismo espacio raíz | Sí | No para usuario | No |
| `/dev/shm` | tmpfs | 65.297.477.632 B | No | Sí | No |
| `/run` | tmpfs | 13.048.115.200 B | No | No | No |
| `/boot/efi` | vfat | 528.072.704 B | Sí | No apropiado | No |

`lsblk` muestra un único disco físico, `nvme0n1`, con EFI y raíz. `fstab` solo
declara raíz, EFI y swap. `/mnt` y `/media` están vacíos. No hay dispositivos de
datos sin montar. `findmnt` no muestra NFS, CIFS u otro filesystem compartido.

### Cuotas e inodos

- `quota -s` no informó una cuota de usuario;
- el mount raíz no expone opciones `usrquota`/`prjquota`;
- quedan 56.246.098 inodos, por lo que los inodos no son el bloqueo;
- el límite efectivo es espacio de bloques disponible para el usuario.

## Docker

Docker usa `/var/lib/docker` con `overlay2`, dentro del mismo filesystem raíz.
`docker system df` informa datos potencialmente reclamables, pero no son espacio
libre actual ni un volumen alternativo:

```text
Images: 143,3 GB, reclaimable reportado 92,89 GB
Build cache: 46,84 GB, reclaimable reportado 9,361 GB
Local volumes: 190,6 GB, prácticamente nada reclaimable
```

No se inspeccionaron capas en profundidad y no se realizó limpieza. Liberar Docker
podría resolver el bloqueo, pero requiere una autorización destructiva separada y
revisión de impacto sobre otros proyectos/contenedores.

## Reutilización de pesos

Se comprobaron por ruta exacta los cuatro SHA-256 oficiales en:

- `/home/dataai/.cache/huggingface/hub/blobs`;
- `/home/dataai/models/hf/hub`.

Resultado:

```text
exact official blobs found: 0
complete shards found: 0
verified partial shards: 0
hardlink reuse available: false
```

La ruta `/home/dataai/models/hf/xet` contiene almacenamiento CAS opaco. No se
consideró ningún chunk como shard reutilizable porque no existe correspondencia
verificada de tamaño y SHA del objeto completo. No se reutilizan pesos de otros
Qwen: compartir arquitectura o nombres tensoriales no implica bytes idénticos.

## Espacio requerido

El índice Safetensors declara 16.584.333.312 B de payload tensorial. Los objetos
reales publicados en Hub ocupan:

| Shard | Bytes de objeto |
|---|---:|
| 1 | 4.968.243.304 |
| 2 | 4.991.495.816 |
| 3 | 4.932.751.040 |
| 4 | 1.691.924.384 |
| **Total** | **16.584.414.544** |

La diferencia de 81.232 B frente al índice corresponde a cabeceras/metadata de
los contenedores Safetensors. Para almacenamiento se usa el tamaño real de los
objetos.

Política fail-closed:

```text
Pesos reales:                  16.584.414.544 B
Reserva final mínima:           5.368.709.120 B (5 GiB)
Disponible mínimo al iniciar:  21.953.123.664 B (20,45 GiB)
Recomendación operativa:       22 GiB o más
Disponible actual:              6.541.586.432 B
Déficit actual al mínimo:      15.411.537.232 B
```

## Ruta recomendada

No existe actualmente. La plantilla recomendada para un nuevo mount es:

`/mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce`.

Requisitos:

- filesystem persistente ext4, XFS, Btrfs o red autorizada;
- disponible entre sesiones/reinicios;
- propiedad o permisos explícitos para el operador;
- al menos 22 GiB libres antes de comenzar;
- sin política de limpieza automática;
- no usar una caché HF compartida no gestionada;
- destino dedicado al snapshot fijado.

Usar `local_dir` directamente evita una segunda copia del checkpoint. No se crean
symlinks/hardlinks para ocultar consumo. Si en el futuro aparece un blob oficial
idéntico, solo se reutilizará tras verificar tamaño, SHA-256 y mismo filesystem.

## Plan de descarga

Script preparado, no ejecutado:

`scripts/download_dq_pilot_shards.py`.

Comportamiento:

1. exige que el destino ya exista, sea directorio real y escribible;
2. verifica shards existentes por tamaño y SHA-256;
3. rechaza cualquier archivo existente divergente;
4. calcula bytes faltantes más reserva final de 5 GiB;
5. se detiene antes de red si falta espacio;
6. exige autorización exacta para `--execute`;
7. descarga secuencialmente un shard mediante revisión congelada;
8. verifica tamaño y SHA inmediatamente;
9. recalcula margen antes del siguiente shard;
10. valida los cuatro shards al finalizar.

No hay retries automáticos ni descargas simultáneas. La descarga secuencial no
elimina la necesidad de espacio para todos los pesos, pero limita concurrencia y
permite detenerse con integridad conocida.

### Preflight futuro

```bash
python scripts/download_dq_pilot_shards.py \
  --destination /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce \
  --preflight-only
```

Debe devolver `PREFLIGHT_PASS`. En el destino actual devuelve, sin abrir red:

```text
BLOCKED_INSUFFICIENT_SPACE
missing_weight_bytes=16584414544
required_free_bytes=21953123664
network_opened=false
```

### Autorización

Copiar y completar fuera de esta fase:

`config/dq_pilot3_shard_download_authorization.template.json`.

Debe fijar la ruta real y pasar a `approved=true` mediante autorización expresa.

### Descarga futura exacta

```bash
python scripts/download_dq_pilot_shards.py \
  --destination /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce \
  --authorization config/dq_pilot3_shard_download_authorization.json \
  --execute
```

El script solicita únicamente:

```text
graysonggg/dlgpr
revision cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40
model-00001-of-00004.safetensors
model-00002-of-00004.safetensors
model-00003-of-00004.safetensors
model-00004-of-00004.safetensors
```

### Verificación independiente posterior

```bash
sha256sum \
  /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce/model-00001-of-00004.safetensors \
  /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce/model-00002-of-00004.safetensors \
  /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce/model-00003-of-00004.safetensors \
  /mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce/model-00004-of-00004.safetensors
```

Esperado:

```text
0b1ad543...777b32  model-00001-of-00004.safetensors
006fcfec...859137  model-00002-of-00004.safetensors
4085adf2...44945a  model-00003-of-00004.safetensors
ca253131...a7e65e  model-00004-of-00004.safetensors
```

Para validar cabeceras sin cargar tensores en GPU:

```bash
python - <<'PY'
from pathlib import Path
from safetensors import safe_open
root = Path('/mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce')
for path in sorted(root.glob('model-*.safetensors')):
    with safe_open(path, framework='pt', device='cpu') as stream:
        print(path.name, len(stream.keys()))
PY
```

Finalmente debe copiarse o materializarse en ese destino la metadata ligera ya
verificada, sin duplicar los shards, y comprobar que el índice referencia solo los
cuatro nombres presentes. Esa materialización requiere una fase posterior.

## Alternativas concretas

Si no se proporciona un nuevo mount:

1. **Liberación explícita del root:** revisar `docker system df`, identificar
   imágenes/build cache no usados y solicitar autorización específica para eliminar
   al menos 22 GiB. No ejecutar `docker prune` indiscriminado.
2. **Disco externo persistente:** montar SSD/NVMe en `/mnt/tfg-models`, verificar
   filesystem/permisos y autorizar la ruta.
3. **NAS/NFS autorizado:** montar un share persistente con rendimiento suficiente;
   registrar endpoint, opciones y política de retención.
4. **Otra máquina/DGX:** descargar allí y ejecutar el piloto allí, registrando
   hardware y rutas. No copiar mediante `/dev/shm`.

No son alternativas válidas: `/dev/shm`, `/run`, `/tmp` como destino definitivo,
un contenedor writable layer o una descarga parcial sin espacio para completarla.

## Riesgos

- filesystem raíz ya está al 94 % de uso de bloques y 100 % redondeado por `df`;
- Docker comparte raíz; crecer el checkpoint podría afectar todos los servicios;
- el tamaño de payload del índice subestima ligeramente el tamaño real en disco;
- Hugging Face/Xet puede usar temporales; la reserva de 5 GiB es mínima;
- NFS/NAS puede tener cuotas, latencia o semántica de locks distinta;
- copiar metadata y shards a dos rutas duplicaría consumo;
- `local_dir` puede crear metadata `.cache`, aunque pequeña;
- un destino escribible no implica autorización para usar un volumen compartido.

## Artefactos

- `config/dq_pilot3_storage_audit.json`;
- `scripts/download_dq_pilot_shards.py`;
- `config/dq_pilot3_shard_download_authorization.template.json`;
- `tests/test_dq_pilot3_storage_plan.py`.

## Autorización necesaria

Para continuar se necesita una autorización que indique una de estas opciones:

1. ruta persistente nueva ya montada, por ejemplo
   `/mnt/tfg-models/DQ-Pilot-cf5c7b8a79ce`, con al menos 22 GiB libres y permiso
   para crear/usar ese directorio; o
2. una lista concreta de objetos propios que pueden eliminarse para liberar al
   menos 22 GiB, tras revisar impacto. Esta opción no se ejecutará como prune global.

La autorización debe cubrir exclusivamente cuatro shards, revisión `cf5c7b8...`,
cero retries, sin datasets/modelos adicionales, GPU o inferencia.
