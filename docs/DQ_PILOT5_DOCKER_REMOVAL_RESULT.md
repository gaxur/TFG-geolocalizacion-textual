# DQ-PILOT.5: resultado de eliminación Docker selectiva

## Estado final

```text
AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED
21_OF_21_AUTHORIZED_IMAGES_REMOVED
PROTECTED_RESOURCES_UNCHANGED
DQ_PILOT_STORAGE_GATE_STILL_BLOCKED
```

Las 21 imágenes intermedias autorizadas se eliminaron correctamente, una por una,
sin `--force`. El espacio físico recuperado fue solo 425.984 B porque BuildKit
mantiene referencias a prácticamente todo el contenido subyacente.

La lista se agotó y la ejecución se detuvo. No se tocaron las cinco reservas,
build cache, contenedores, volúmenes, imágenes científicas o recursos ajenos. No
se descargaron pesos ni se ejecutó GPU/inferencia.

## Autorización y preflight

Plantilla DQ-PILOT.4:

```text
SHA-256 14965330ac25872586192e3ce2839b9776243f0b4d304eb86e27934070334160
```

La autorización DQ-PILOT.5 conserva exactamente los 21 IDs y ese hash:

`config/dq_pilot5_docker_image_removal_authorization.json`.

SHA-256 antes de ejecución:

`0b8fd35c439e26c77f9e8670dfdf7397e20156c23b5bbe25e23dea6bddc7378a`.

Preflight final:

```text
21/21 IDs presentes
0 tags
0 digests
0 contenedores
labels atlas-app-test/browser-check exactos
linux/arm64
resources_modified=false
PREFLIGHT_PASS
```

Snapshot protegido antes de ejecución:

```text
9 imágenes protegidas
26 contenedores
13 volúmenes
SHA-256 ed5d07ef37bd1b5b2b7c67a987b758830789cd148a76e663b0fc4efb1c3ec352
```

## Ejecución

Comando autorizado:

```bash
python scripts/remove_dq_pilot4_docker_images.py \
  --authorization config/dq_pilot5_docker_image_removal_authorization.json \
  --execute
```

El ejecutor repitió inmediatamente antes de cada ID:

- identidad completa;
- ausencia de tags/digests;
- labels exactos;
- ausencia de contenedores;
- plataforma ARM64/Linux.

Después ejecutó exclusivamente:

```text
docker image rm sha256:<ID>
```

No utilizó force o prune.

## IDs eliminados

Los 21 comandos devolvieron código 0 y `Deleted: sha256:<ID>`:

```text
863306e12879e2317f9e337ac640daa9779e1538b1108487fd29163bf9e1bad5
99171124986eb754c5ee7d75e44688f56d686c49ccd623cf60f15289c5f81aa2
50afb89f2df27e29a3d1339b7b46a2cfc401d7f24a9e785d7e6a6ca81a9c185b
aeedd1924fe044bd8047d0958ad8089e44cf723403b1563a0b8e87e22f239565
256c45cfbbe30f8f3e4027405c605604a1ccfa4c45c32402d74224988184980f
cdb3b8d0d60cdee7c38c82d9cac23a40fff6a731442204c66e916d38e48bf17c
729c5bb338d920fe2a8883c3ba97a7bdee220ec06ff91df7f6666ced93ad3b08
098441b67a5ccd0ba2f8cd3f8d1e51a7df25b415bdee2bdafc7848c0d749965a
7314ca56ada694054955b5fe2dd9ec963da22eaca47299eb9da62f8d34682a87
82c21ac646d5b27e90a6da090db8123082dfa608b01a3869ac93f07cb33e4c19
09654b480e86710c1a8a779ea0ed13cb814d097bc3de59aa32f40c30fb6faa3b
6a4df6571bf3192f57cc96a8fbe846c0894e4fda05cc02a7008f71426cb04003
44dc8734e7a3a298e86d7fcbb370138753ae806442716406d2435453973d8405
d3cf3aa685b18f3d504c7bbfd59429c95d0fc8826a17e465d7d22011b0d8cfeb
fc55d6529e024ffea6b062d09e642407fd9dfa72d64428d2ee83debf3faa857a
28ce9909ec9f2fa1ddf54ed2f1daf059fe7f9607c59764fbef653febf76c684e
ef50727afbb5cdcbae1c4055bc6a54a1382a87a525f10a2d50506fb150927850
6143b5dee7b110fa192bdc6154b80a6a1b6c8ddd0f5913cb2d7ccf8368d77ec5
f90564f73e684b1436e7b07ac94350f6fefbcc256783df4fb50727b7b34aa4a8
f4c73b622a4817a31afc62bbf612b78f0ba0a0131c423eac72c67a7645e33c8a
db3858247f53d0a1ccf197d637beb0090f5c439980b75e11bb06c3c617136a8a
```

La verificación posterior confirma 21/21 ausentes y cero IDs inesperadamente
conservados.

## Espacio recuperado

```text
Disponible inicial:       6.518.169.600 B
Disponible final:         6.518.595.584 B
Recuperación física:            425.984 B
Objetivo:                21.953.123.664 B
Déficit restante:        15.434.528.080 B
```

Los deltas medidos después de cada eliminación suman 425.984 B y coinciden con el
delta global. Casi todos los IDs liberaron 20.480 B de metadata; uno liberó 16.384
B. Las capas grandes permanecen referenciadas por BuildKit.

Esto refuta la estimación basada en `UNIQUE SIZE` como predicción de espacio físico
en este daemon. Era contabilidad lógica de imagen, no bloques liberables mientras
BuildKit mantenga snapshots.

## Recursos conservados

### Cinco reservas

Siguen presentes:

```text
10f908d56862db025795e2f69fc9b500f772e7f1096ebcd0e9dd0a5f7b59b160
dd17f5e5f1b9941d6892fa143715d6ef49a53bf9c433976aac230a2d92cf5bd8
792e68901a82e2e8a0a3dd2a5548c15fe256738daa3e8f3183ebc508966e5de1
50ce3c463129cf06221b421e556a2c28a30e12a4e46625f0de0451cdd129f407
3d133b0ba7b88444a60cdc8990fea3dc2d307b35c3f2bb6c7191ac57dd4076c6
```

### Protegidos

Verificación posterior:

```text
Imágenes protegidas presentes: 9/9
Imágenes protegidas ausentes: 0
Contenedores: 26
Volúmenes: 13
Snapshot SHA-256:
ed5d07ef37bd1b5b2b7c67a987b758830789cd148a76e663b0fc4efb1c3ec352
```

El snapshot coincide exactamente con el preejecución. No se modificó ningún
contenedor o volumen.

## Build cache

No se ejecutó `docker buildx prune`. Tras eliminar registros de imagen, BuildKit
sigue informando 46,84 GB lógicos; parte del contenido que antes aparecía shared
ahora aparece private. Esto explica la recuperación física casi nula.

Los cuatro cache IDs TFG auditados siguen presentes y fuera de autorización. Su
total lógico (~4,064 GB) tampoco cubre por sí solo el déficit de 15,43 GB.

Eliminar las cinco imágenes de reserva probablemente solo liberaría metadata
mientras esos snapshots sigan en BuildKit. No se recomienda una nueva eliminación
de imágenes sin resolver primero las referencias de cache.

## Incidencias

No hubo fallos de comandos, divergencias de seguridad o cambios inesperados.

La incidencia es metodológica/operativa:

```text
space_recovery_shortfall = true
logical_unique_bytes_were_not_physical_free_bytes = true
cause = BuildKit retained content snapshots
```

La ejecución es correcta pero no cumple el criterio de éxito de espacio.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Autorización preejecución | `0b8fd35c439e26c77f9e8670dfdf7397e20156c23b5bbe25e23dea6bddc7378a` |
| Ejecutor | `01213a61b9650e2fd6f9afe554d7583efb111cca3c098940012a743585b73387` |
| Resultado raw | `0b2448db6c8ac2eba0a42a34065825250881d5cf4d36d57bc26e2d79d0afa0a5` |
| Consumo de autorización | `b2a3178aa4d7375c19cf95002ad312d6b327d2c0dde17c012078cce9ed00812b` |
| Manifest final | `311aa614e851521a0296be58fa5cec3a637aeeccafb86d61c733f50b6395715d` |

Rutas:

- `/tmp/opencode/dq-pilot5-docker-removal-result.json`;
- `/tmp/opencode/dq-pilot5-docker-removal-final-manifest.json`;
- `config/dq_pilot5_docker_image_removal_authorization.consumed.json`.

## Recomendación

El gate sigue bloqueado. No descargar el checkpoint.

Opciones para una nueva decisión:

1. **Preferida:** proporcionar almacenamiento externo persistente con 22 GiB.
2. Auditar y autorizar una lista más amplia de cache records browser-check TFG,
   identificando exactamente cuáles retienen las capas de 696/82 MB. No usar
   prune global.
3. Autorizar los cuatro cache IDs científicos/históricos ya auditados solo como
   complemento, sabiendo que ~4,064 GB no bastan.

No continuar automáticamente con reservas, BuildKit o pesos.
