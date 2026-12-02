# DQ-DEV.5.5: liberación Docker y readiness CT2L

## 1. Decisión

```text
READY_FOR_NEW_A0_AUTHORIZATION
```

Se auditaron y detuvieron exclusivamente los tres contenedores autorizados. D098
estaba alojado en `atlas-app-api-1` y dejó de estar activo. Su sesión, rankings y
SQLite permanecen en el volumen nombrado `atlas-app-state` con hashes intactos.

Los contenedores se conservan detenidos, no eliminados. El nuevo gate
`stable-swap-v2` pasa con cero procesos compute y se prepara un A0/R0 nuevo
pending. No se ejecutó CT2L, Qwen, CUDA ni autorización.

## 2. Estado inicial

| ID corto | Nombre | Imagen | Estado | Restart |
|---|---|---|---|---|
| `f8d9f5e13bd5` | `atlas-app-frontend-1` | `atlas-app-frontend:local` | healthy | unless-stopped |
| `01465c8a4c70` | `atlas-app-api-1` | `atlas-app-api:local` | healthy | unless-stopped |
| `c924cd13ecd6` | `atlas-app-resource-monitor-1` | `nginx:1.27-alpine@sha256:65645c...a10` | healthy | unless-stopped |

Los IDs completos coincidieron con los suministrados. Los tres pertenecen al
proyecto Compose `atlas-app`, config
`/tmp/opencode/tfg-integrated-app/compose.app.yaml`.

Consumo inicial:

| Contenedor | RAM | CPU observada | PIDs |
|---|---:|---:|---:|
| frontend | 17,7 MiB | 0,73 % | 22 |
| API | 3,832 GiB | 6,84 % | 84 |
| resource monitor | 16,9 MiB | 0 % | 21 |

Host inicial:

```text
RAM disponible ~57 GiB
swap usada ~15 GiB, libre ~156 KiB
PSI some/full avg10 0
PID compute 2577213 /usr/bin/python 17817 MiB
```

## 3. D098 y sesión activa

D098 era exactamente el proceso Uvicorn dentro de `atlas-app-api-1`:

```text
host PID 2577213
container parent PID 2577136
/usr/bin/python /usr/local/bin/uvicorn backend.atlas_api.main:create_app ...
```

La sesión estaba `waiting_user`, pregunta 3, sin transición activa. El historial
mostraba E0–E2 y sus subfases Qwen/CT2L completadas; solo faltaba la respuesta
humana de la pregunta 3.

El lock `.transition.lock` pudo adquirirse en modo no bloqueante antes de parar:

```text
TRANSITION_LOCK_FREE
```

No había inferencia activa ni trabajo no persistido observable.

## 4. Persistencia

La API usa root filesystem read-only y persiste en:

```text
volume atlas-app-state -> /application-state (rw)
```

Los modelos, checkpoint, datos, embeddings, CVG, perfil y configuración están en
bind mounts read-only. Frontend y resource-monitor usan binds read-only y tmpfs.

Antes y después de parar:

| Artefacto persistido | SHA-256 |
|---|---|
| sesión D098 | `45b0d7eb71db7f6fdd1e714e8dea71825020ea773926f61ac316710fb2e645c1` |
| ranking E0 | `3fd812c5350a9423a16d80389e55ccde47551256bf31dcb97b4b26486e5d4fe3` |
| ranking E1 | `4866b28815146f5903333d4f85a7ac26b898465906cafa700e74e9566d48a491` |
| ranking E2 | `e801caf84e3474bc253e6e7058b6117ff46bb102f0a47f35c7f30f41961f0384` |
| SQLite | `79d11fdc849395afb1c0cd839169a5082b91ee794887f71a2a655c0ec095eccf` |

El WAL tenía 0 bytes. La verificación posterior montó el volumen read-only y
confirmó los mismos hashes.

La capa writable solo contenía inyecciones del runtime NVIDIA, directorios de
mount, cache/locks temporales y metadata de contenedor; no se identificaron
resultados científicos exclusivos de esa capa.

## 5. Detención

Comando ejecutado:

```bash
docker stop --time 30 f8d9f5e13bd5 01465c8a4c70 c924cd13ecd6
```

Docker avisó que `--time` está deprecado en favor de `--timeout`, pero aplicó la
parada. No se utilizó `docker kill`.

Resultado:

| Contenedor | Estado | Exit | OOMKilled |
|---|---|---:|---|
| frontend | exited | 0 | false |
| API | exited | 143 | false |
| resource monitor | exited | 0 | false |

El 143 de Uvicorn corresponde a terminación SIGTERM durante `docker stop`; no
hubo OOM ni error Docker.

No se detuvo ningún otro contenedor.

## 6. Eliminación

Los tres contenedores **no se eliminaron**.

Razones:

- detenerlos ya libera los recursos de procesos, incluida GPU;
- eliminarlos no libera memoria GPU adicional significativa;
- conservarlos preserva logs, metadata y capa para auditoría/rearranque;
- las imágenes siguen disponibles y Compose permite reconstruirlos;
- no hay coste operativo relevante por mantenerlos detenidos.

No se ejecutó `docker rm`, `-v`, prune, eliminación de imagen, volumen o red.

## 7. Recursos posteriores

Después de la parada:

```text
PID compute GPU: ninguno
D098 PID 2577213: detenido
RAM disponible: ~79 GiB
swap: sin reducción material, ~15 GiB usada
PSI some/full avg10: 0
```

La RAM disponible aumentó aproximadamente 22 GiB. En GB10 la memoria GPU
total/libre continúa sin ser verificable mediante la ruta NVML disponible; no se
afirma capacidad CUDA por una mera reducción de RAM.

Durante la verificación del volumen, `docker run nginx:1.27-alpine` no encontró
el tag local aunque la imagen por digest ya existía y descargó/etiquetó la misma
imagen pública. No fue un modelo, no modificó datos/volúmenes y no se repitió.

## 8. Estado de D098

D098 ya no está activo. Su estado correcto es:

```text
runtime: stopped
session checkpoint: preserved
session public status at shutdown: waiting_user
question: 3
session SHA: 7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da
```

No se afirma que la API siga healthy tras detenerla. Los datos necesarios para
reconstruirla permanecen en `atlas-app-state`, y las imágenes/Compose siguen
disponibles.

## 9. Nuevo `stable-swap-v2`

Artefacto:

```text
/tmp/opencode/dq-dev55-resource-preflight-v1.json
SHA-256 a1a01706076f3593cf51fc6ff68b384d7760f02de1c9ae26602c44baf52fd66f
```

Resultado:

```text
PASS
compute processes: 0
Ollama resident models: 0
RAM disponible min/max: 85.476.638.720 / 85.561.192.448 B
span RAM: 84.553.728 B
PSI some/full: seguro
swap-in/out delta: 0
direct reclaim delta: 0
OOM delta: 0
major fault delta: 0
```

No se cargaron modelos ni CUDA y no se ejecutó CT2L.

## 10. Viabilidad CT2L

El entorno queda en la ventana más favorable observada:

- cero procesos compute;
- ~85,5 GB RAM disponible;
- gate estable;
- Git CVG, checkpoint, CLIP, galería y adapter ya validados;
- el proceso concurrente D098 de 17.817 MiB ya no existe.

La capacidad CUDA libre/total no puede medirse directamente en GB10; por tanto,
la conclusión es readiness para solicitar una nueva autorización, no garantía de
éxito ni permiso de inferencia.

## 11. Nuevo A0/R0

Raíz:

```text
/tmp/opencode/dq-dev55-a0-recovery-v1/
```

Identidades:

```text
adapter SHA      f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff
supervisor SHA   2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
worker SHA       d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce
plan SHA         4b04f05213cf6b83a261511cc01e11e5a1b207af1959d90e5f76af4954bb58c6
request SHA      197d17cd1498e17b6a6f0e98a25a7dd717c98b75992d2c65117a16c56af96a3d
manifest SHA     57956d0a6d729eece6b2748c1b11efcddf71ad83cfdcd3c1440bc10a13f4f5c7
call ID          dialogue-call-sha256-41d157a38256f17c08925fbc6042479d364fcdbb69c5e861b7eb6b8b6e2842b7
resource gate    a1a01706076f3593cf51fc6ff68b384d7760f02de1c9ae26602c44baf52fd66f
```

Estado:

```text
PENDING_OPERATOR_AUTHORIZATION
approved = false
```

No reutiliza las autorizaciones consumidas de DQ-DEV.3/5.2/5.4. Conserva ES0,
universo 253, modelo, CLIP, galería, Git fix y supervisor V3.

## 12. Dry-run

```text
/tmp/opencode/dq-dev55-a0-dry-run-v1/dry-run.json
SHA-256 40244d247825db83e3eb8294624f7df9ddf7819a60962759409f544f949ee528
```

Pasó sin consumir autorización, sin crear `run/`, sin subprocess, GPU, Torch,
CUDA, modelos o CT2L.

## 13. Siguiente comando

No ejecutado. Requiere una autorización nueva con `dq_dev53_preflight_sha256`
ligada a un gate vigente y confirmación de que los tres contenedores permanecen
detenidos:

```bash
python scripts/run_dq_dev53_ct2l_adapter.py --plan /tmp/opencode/dq-dev55-a0-recovery-v1/plan.json --authorization /tmp/opencode/dq-dev55-a0-recovery-v1/authorization-ct2l.approved.json --resource-preflight /tmp/opencode/dq-dev55-a0-recovery-v1/resource-preflight.json --resource-root /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual --clip-weights /home/dataai/.cache/clip/ViT-L-14-336px.pt --output-root /tmp/opencode/dq-dev55-a0-recovery-v1/run
```

No se autoriza ni ejecuta A0, A2 o H27 en DQ-DEV.5.5.
