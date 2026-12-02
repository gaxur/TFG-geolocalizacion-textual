# DQ-PILOT.4: auditoría Docker para recuperar almacenamiento

## Resultado

```text
DOCKER_AUDIT_COMPLETE_NO_DELETION_AUTHORIZED
TFG_BROWSER_DANGLING_IMAGES_IDENTIFIED
PHASE_1_CLOSED_LIST_PREFLIGHT_PASS
PHYSICAL_SPACE_RECOVERY_NOT_GUARANTEED_UNTIL_EXECUTION
```

Se identificaron 26 imágenes Docker intermedias del browser-check del TFG,
untagged y sin contenedores. Una lista cerrada de 21 imágenes antiguas representa
aproximadamente 16,42 GB de capas lógicamente únicas y es la combinación mínima
con un margen nominal razonable para alcanzar el gate de almacenamiento.

No se eliminó ninguna imagen, caché, contenedor, volumen, red o archivo. No se
ejecutó prune, descarga, GPU o inferencia.

## Inventario relevante

Docker ocupa el mismo filesystem raíz que el proyecto. Resumen global observado:

```text
Images:       300 total, 25 activas, 143,3 GB, reclaimable global 92,89 GB
Containers:    26 total, 14 activos, 5,045 GB
Volumes:       13 total, 10 activos, 190,6 GB, casi nada reclaimable
Build cache: 1404 records, 46,84 GB lógicos, 9,361 GB privados/reclaimable
```

Los valores globales no son una autorización ni pueden sumarse directamente:
imágenes y BuildKit comparten contenido/snapshots.

## Clasificación A: protegidos

### Contenedores y volúmenes

Se protegen todos los contenedores, incluidos los detenidos, y todos los volúmenes.
Ninguno forma parte de la propuesta de eliminación.

El TFG conserva contenedores históricos que referencian:

| Imagen | Contenedor detenido | Motivo de protección |
|---|---|---|
| `crosstext2loc-gb10:f511` | `atlas-mvp-api` | Runtime CrossText2Loc/F5.11 histórico. |
| `atlas-app-api:local` | `atlas-app-api-1` | Aplicación integrada y recursos científicos. |
| `atlas-app-frontend:local` | `atlas-app-frontend-1` | Frontend integrado. |
| `atlas-historical-view-api` | `atlas-historical-view-api-1` | Vista histórica. |
| `atlas-historical-view-frontend` | `atlas-historical-view-frontend-1` | Vista histórica. |
| Imagen frontend untagged `16194a0d...` | `atlas-mvp-frontend` | Referencia histórica exacta. |
| `nginx:1.27-alpine` | `atlas-app-resource-monitor-1` | Servicio del Compose Atlas. |

### Imágenes científicas TFG

Protegidas aunque tengan cero contenedores:

- `crosstext2loc-gb10:ngc26.02`;
- todos los tags `qwen3-vl-dialogue-worker:*`;
- `tfg-f4-osm-carto-arm64:ubuntu24.04`;
- imágenes Atlas/TFG etiquetadas de API, frontend y browser-check;
- imágenes necesarias para reconstrucción o evidencia histórica.

Las seis imágenes Qwen comparten las primeras 84 capas con
`crosstext2loc-gb10:f511`. Aunque cada tag muestra unos 21,2 GB virtuales, sus
bytes únicos son pequeños:

| Imagen | Unique reportado |
|---|---:|
| XGrammar D114.1 | 171,8 MB |
| LMFE v1–v4/tf5.9 | 0–0,49 MB por tag |
| CT2L `ngc26.02` | 175,7 MB |

Eliminar estos tags no resolvería el déficit y dañaría trazabilidad científica.

### Recursos de otros proyectos

No se proponen aunque tengan cero contenedores:

- `vllm/vllm-openai:v0.24.0`, unique reportado 20,92 GB;
- `bsh-pot-size-estimator`, 5,778 GB;
- Chroma y cualquier imagen TimeSeries, Ollama, n8n, AnythingLLM o LiteLLM;
- build cache cuya procedencia no sea demostrablemente TFG.

Que una imagen carezca de contenedor actual no demuestra que otro proyecto no la
necesite.

## Clasificación B: potencialmente recuperables, revisión separada

Cuatro records privados de BuildKit tienen provenance TFG demostrable:

| Cache ID | Tamaño lógico | Procedencia |
|---|---:|---|
| `qby2hwatbeemflt2h5rxz0opi` | 1,455 GB | Variante histórica F4 Carto. |
| `snjrcv1msr6htvqw8wef6bhmf` | 1,455 GB | Variante histórica F4 Carto. |
| `vt7df4ed6k58l1td3xx193dlo` | 980,7 MB | Variante histórica F4 Carto. |
| `1k0k1bry5dqey172obbqf0xc6` | 173,5 MB | Dependencias CrossText2Loc. |

Total lógico conservador: aproximadamente 4,064 GB.

No se incluyen en la fase primaria porque:

- BuildKit puede compartir snapshots con imágenes;
- borrarlos hace más lentas reconstrucciones;
- el estado exacto histórico de repositorios apt no es bit-reproducible;
- `docker buildx prune` sigue siendo un prune, aunque admita filtro exacto por ID.

Solo podrían considerarse bajo una segunda autorización, después de medir el
resultado real de la primera fase.

## Clasificación C: recursos propios reconstruibles

Se identificaron 26 imágenes con estas propiedades idénticas:

```text
RepoTags: []
RepoDigests: []
Container references: 0
Platform: linux/arm64
Compose project: atlas-app-test
Compose service: browser-check
Compose version: 5.0.2
RootFS layers: 14
Command: npm run test:browser
CHROME_PATH: /usr/bin/chromium
```

Su historial coincide instrucción por instrucción con
`frontend/Dockerfile.browser`:

- base Node 22 Bookworm ARM64;
- instalación Chromium/CA;
- `npm ci`;
- copia de frontend/scripts/tests;
- `npm run build`;
- browser-check.

Son snapshots intermedios de iteraciones del browser-check. Se conserva el
Dockerfile, los Compose y las imágenes browser-check etiquetadas actuales. Por
tanto, la función puede reconstruirse.

No se garantiza reconstrucción byte-exacta porque apt no usa snapshots y las
imágenes no registran el commit del contexto histórico. Esto no afecta a resultados
científicos, que no dependen de estos IDs intermedios.

## Propuesta mínima

Cada imagen reporta aproximadamente:

```text
Virtual: 1,03 GB
Shared base: 246,7 MB
Unique lógico: 781,8 MB
```

Veinte imágenes tendrían un margen nominal demasiado estrecho. Se proponen 21,
ordenadas de más antigua a más reciente:

```text
sha256:863306e12879e2317f9e337ac640daa9779e1538b1108487fd29163bf9e1bad5
sha256:99171124986eb754c5ee7d75e44688f56d686c49ccd623cf60f15289c5f81aa2
sha256:50afb89f2df27e29a3d1339b7b46a2cfc401d7f24a9e785d7e6a6ca81a9c185b
sha256:aeedd1924fe044bd8047d0958ad8089e44cf723403b1563a0b8e87e22f239565
sha256:256c45cfbbe30f8f3e4027405c605604a1ccfa4c45c32402d74224988184980f
sha256:cdb3b8d0d60cdee7c38c82d9cac23a40fff6a731442204c66e916d38e48bf17c
sha256:729c5bb338d920fe2a8883c3ba97a7bdee220ec06ff91df7f6666ced93ad3b08
sha256:098441b67a5ccd0ba2f8cd3f8d1e51a7df25b415bdee2bdafc7848c0d749965a
sha256:7314ca56ada694054955b5fe2dd9ec963da22eaca47299eb9da62f8d34682a87
sha256:82c21ac646d5b27e90a6da090db8123082dfa608b01a3869ac93f07cb33e4c19
sha256:09654b480e86710c1a8a779ea0ed13cb814d097bc3de59aa32f40c30fb6faa3b
sha256:6a4df6571bf3192f57cc96a8fbe846c0894e4fda05cc02a7008f71426cb04003
sha256:44dc8734e7a3a298e86d7fcbb370138753ae806442716406d2435453973d8405
sha256:d3cf3aa685b18f3d504c7bbfd59429c95d0fc8826a17e465d7d22011b0d8cfeb
sha256:fc55d6529e024ffea6b062d09e642407fd9dfa72d64428d2ee83debf3faa857a
sha256:28ce9909ec9f2fa1ddf54ed2f1daf059fe7f9607c59764fbef653febf76c684e
sha256:ef50727afbb5cdcbae1c4055bc6a54a1382a87a525f10a2d50506fb150927850
sha256:6143b5dee7b110fa192bdc6154b80a6a1b6c8ddd0f5913cb2d7ccf8368d77ec5
sha256:f90564f73e684b1436e7b07ac94350f6fefbcc256783df4fb50727b7b34aa4a8
sha256:f4c73b622a4817a31afc62bbf612b78f0ba0a0131c423eac72c67a7645e33c8a
sha256:db3858247f53d0a1ccf197d637beb0090f5c439980b75e11bb06c3c617136a8a
```

Estimación nominal:

```text
21 × 781,8 MB:                         16.417.800.000 B
Disponible observado:                  6.538.362.880 B
Disponible esperado si se materializa: 22.956.162.880 B
Gate DQ-Pilot:                         21.953.123.664 B
Margen esperado:                        1.003.039.216 B
```

La recuperación física **no está garantizada**: BuildKit puede conservar snapshots
equivalentes. Por eso el procedimiento mide espacio después de cada ID y no inicia
la descarga de pesos en la misma autorización.

Se reservan las cinco imágenes más recientes por si una autorización posterior
necesita margen adicional:

```text
10f908d56862...
dd17f5e5f1b9...
792e68901a82...
50ce3c463129...
3d133b0ba7b8...
```

No forman parte de la primera lista.

## Preflight futuro

Plantilla cerrada:

`config/dq_pilot4_docker_image_removal_authorization.template.json`.

Ejecutor:

`scripts/remove_dq_pilot4_docker_images.py`.

Preflight no destructivo:

```bash
python scripts/remove_dq_pilot4_docker_images.py \
  --authorization config/dq_pilot4_docker_image_removal_authorization.json \
  --preflight-only
```

Comprueba para cada ID:

- identidad completa exacta;
- cero tags/digests;
- labels exactos `atlas-app-test/browser-check`;
- cero contenedores;
- plataforma ARM64/Linux.

El preflight actual pasó 21/21 con `resources_modified=false`.

## Ejecución futura propuesta

Solo tras autorización expresa de esos 21 IDs:

```bash
python scripts/remove_dq_pilot4_docker_images.py \
  --authorization config/dq_pilot4_docker_image_removal_authorization.json \
  --execute
```

Internamente ejecuta de forma individual:

```bash
docker image rm sha256:<ID-exacto>
```

No usa `--force`. Antes de cada eliminación repite todos los gates. Después mide:

```python
shutil.disk_usage('/').free
```

Se detiene tan pronto como el disponible alcanza `21.953.123.664 B`. No toca
los IDs restantes.

Condiciones de salida:

- `TARGET_REACHED`: detener y volver a auditar almacenamiento;
- `AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED`: no tocar reservas/cache; pedir
  nueva autorización;
- cambio de labels/tags/referencias: detener antes del ID afectado.

## Recuperación

Estas imágenes no contienen resultados persistentes. Para recuperar la función:

```bash
docker compose -f compose.app-test.yaml build browser-check
```

o el Compose concreto del browser-check requerido. Esto reconstruye funcionalidad,
no necesariamente el mismo hash histórico.

No hay rollback byte-exacto salvo export previo, que duplicaría espacio y
contradiría el objetivo. Por ello solo se proponen imágenes efímeras no referenciadas.

## Segunda fase opcional

Si la lista no libera suficiente, no se tocarán automáticamente las cinco reservas
ni las imágenes científicas. Podría solicitarse una nueva autorización para los
cuatro cache IDs TFG de la clasificación B, individualmente:

```bash
docker buildx prune --filter 'id=qby2hwatbeemflt2h5rxz0opi'
docker buildx prune --filter 'id=snjrcv1msr6htvqw8wef6bhmf'
docker buildx prune --filter 'id=vt7df4ed6k58l1td3xx193dlo'
docker buildx prune --filter 'id=1k0k1bry5dqey172obbqf0xc6'
```

No se autoriza en DQ-PILOT.4. También debe medirse `df` después de cada comando.

## Riesgos

- `UNIQUE SIZE` es contabilidad lógica, no promesa de bloques liberados;
- BuildKit puede retener snapshots después de `docker image rm`;
- apt mutable impide reconstrucción byte-exacta de browser images;
- si aparece un contenedor/tag entre auditoría y ejecución, el preflight bloquea;
- el root está casi lleno y cualquier build concurrente puede cambiar el margen;
- eliminar build cache en una segunda fase ralentizaría reconstrucciones;
- no debe combinarse limpieza y descarga de pesos en una sola autorización.

## Recomendación

La lista de 21 imágenes propias es suficientemente justificada para solicitar una
autorización cerrada y es más segura que tocar imágenes científicas o ajenas. Sin
embargo, almacenamiento externo sigue siendo la opción de menor riesgo y la única
que evita depender de contabilidad Docker incierta.

Si se autoriza la lista, ejecutar únicamente la fase de eliminación y detenerse.
Después repetir DQ-PILOT.3; no descargar pesos automáticamente.
