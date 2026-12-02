# DQ-PILOT.6: auditoría de snapshots BuildKit browser-check

## Resultado

```text
BUILDKIT_BROWSER_CHAINS_RECONSTRUCTED
189_PRIVATE_RECORDS_IDENTIFIED
ZERO_PROTECTED_OVERLAP
SELECTIVE_PRUNE_PREFLIGHT_189_OF_189_PASS
PHYSICAL_RECOVERY_PLAUSIBLE_NOT_GUARANTEED
NO_PRUNE_OR_DOCKER_MODIFICATION_EXECUTED
```

Los 21 registros de imagen eliminados en DQ-PILOT.5 corresponden exactamente a
21 cadenas BuildKit. Al desaparecer las referencias del image store, 16,42 GB
pasaron de `Shared` a `Private`, mientras el total de cache permaneció 46,84 GB.
Esta reclasificación explica por qué `docker image rm` solo liberó metadata.

Se reconstruyeron 189 records propios, privados, reclaimable y sin solapamiento
con imágenes protegidas. No se ejecutó ningún prune o modificación Docker.

## Builder

```text
Builder: default
Driver: docker
BuildKit: v0.27.1
Plataforma: linux/arm64
Docker root: /var/lib/docker
Backing filesystem: ext4
```

Política GC observada:

- cache source/exec/git: keep 48 h, máximo 11,84 GiB;
- reglas generales: reserva 85,68 GiB;
- objetivo de free space 171,4 GiB, imposible con el root actual;
- no se confió en GC automático para esta tarea.

## Cambio de contabilidad por DQ-PILOT.5

| Momento | Shared | Private | Total |
|---|---:|---:|---:|
| Antes de eliminar imágenes | 37,48 GB | 9,361 GB | 46,84 GB |
| Después | 21,06 GB | 25,78 GB | 46,84 GB |
| Delta | −16,42 GB | +16,419 GB | ≈0 |

La magnitud coincide con las capas lógicamente únicas de las 21 imágenes. El
contenido no desapareció: se convirtió en cache privada de BuildKit.

## Reconstrucción de cadenas

Para cada imagen eliminada se encontró una terminal `npm run build` con timestamp
nanosegundo idéntico al timestamp de creación de la imagen, tras convertir CET a
UTC. Desde esa terminal existe una cadena unívoca:

```text
npm run build
  -> COPY tests
  -> COPY scripts
  -> COPY src
  -> COPY index.html/vite config
  -> npm ci
  -> COPY package/lock
  -> WORKDIR metadata
  -> install chromium/ca-certificates
  -> common Node base
```

Resultados:

```text
Builds: 21
Records por build incluyendo base común: 10
Records candidatos propios por build: 9
Records candidatos deduplicados: 189
Base común protegida: 7dgdil6trhgxzmcifiho7cl0t, 0 B
Mapeos ambiguos: 0
```

Artefacto machine-readable:

`/tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json`.

SHA-256:

`c6e768b87f66c0854d9b4a8824035b2a1f7f69ff42cfeb68f0141ec275ed22a7`.

## Procedencia browser-check

La procedencia no se basa solo en `npm` o Chromium. Se exige conjuntamente:

- terminal ligada al timestamp exacto de una de las 21 imágenes DQ-PILOT.5;
- cadena completa con las diez etapas de `frontend/Dockerfile.browser`;
- mismo ancestro Node ARM64;
- ausencia posterior de la imagen eliminada;
- records `Shared=false` después de DQ-PILOT.5;
- ningún solapamiento con cadenas protegidas.

Las cinco imágenes de reserva y siete imágenes browser etiquetadas se mapearon a
12 terminales protegidas. Todos sus ancestros quedan excluidos.

## Dependencias

Auditoría automática por record candidato:

```text
reclaimable=true: 189/189
shared=false: 189/189
protected_overlap=false: 189/189
external_children=[]: 189/189
```

`external_children=[]` significa que ningún hijo fuera del conjunto candidato
retiene el record. El ancestro común Node no se incluye.

BuildKit usa referencias padre→hijo. Seleccionar solo un padre con hijos retenidos
no lo elimina. Por ello el procedimiento futuro usa orden leaf-to-root de cada
cadena. El filtro `id=<full-ID>` selecciona un único record y no recorre el grafo.

No se necesita `--all`: todos los candidatos son privados. Si un record se vuelve
`Shared=true` antes de ejecución, el preflight o el gate por record lo bloquea.

## Tamaño

```text
Suma lógica de 189 records:       16.417.488.869 B
Estimación conservadora:          16.414.469.869 B
Diferencia:                            3.019.000 B
```

La estimación conservadora excluye el record
`chdmzwj6iv8wbty0w92l23oni`, cuyo `usage_count=2`. Los otros records tienen
`usage_count=1`.

Desglose dominante:

```text
21 snapshots Chromium: ~14,614 GB
21 snapshots npm ci:    ~1,732 GB
copias/build restantes: ~0,071 GB
```

Las 21 capas Chromium explican aproximadamente 89 % del cambio de contabilidad.

## Viabilidad frente al gate

En el preflight final:

```text
Disponible:                   6.493.216.768 B
Gate:                        21.953.123.664 B
Déficit:                     15.459.906.896 B
Estimación conservadora:     16.414.469.869 B
Disponible proyectado:       22.907.686.637 B
Margen nominal:                 954.562.973 B
```

Probabilidad razonada: **moderada**.

- Es razonable esperar liberación material porque los 189 records ahora son
  privados y no tienen hijos externos.
- El margen es inferior a 1 GB.
- BuildKit informa tamaños lógicos/snapshot, no bloques garantizados de ext4.
- El rango físico conservador externo estimado es 13–14,5 GB, que no alcanzaría el
  déficit; alcanzar 15,46 GB requiere materializar también descendientes más allá
  de las capas Chromium.

Por tanto, la selección es segura y potencialmente útil, pero no garantiza
desbloquear DQ-Pilot.

## Registros protegidos

Se conservan:

- base Node común;
- cadenas de cinco imágenes de reserva;
- cadenas de siete imágenes browser etiquetadas;
- toda imagen/cadena CT2L, Qwen, DialogueVPR y F4;
- otros proyectos;
- contenedores y volúmenes.

Terminales protegidas principales:

```text
v8ahfcnfsxanedx0t93qf084z
u5dv9332b76d1ujbrbdv7n3ua
5feonm4la9ya25un1sv9fz2e1
t3n8ebiy6qcf1y5fg52ix52xx
s91vdizualsbczvn0dqsixn94
ulad2myrkc0856nioyrdij6n7
e9wfpjzgykkcmtzewkc2aa9ki
zna7myc77sar08r25go07pu36
qvyuiyg82thtm7p3xfk3j5qmx
6e5pwh1glk008p6f6h8ff80qm
87pwikq710y8vlbyduafj2kz5
g5behpdt7hpvx55761xmod8zu
```

## Lista cerrada

La lista exacta de 189 IDs está en `audit.json`, campo
`candidate_records[].record_id`, y sus órdenes leaf-to-root por build en
`chains[].candidate_record_ids_leaf_to_root`.

No se duplica manualmente una lista de 189 IDs en documentación para evitar
errores de transcripción. La identidad queda ligada por:

```text
roots config SHA-256:
f989a55cedeffea3c7d721ec102c2b9f41e5ac5e96a77eb84857e5c5dc4dc32e

audit SHA-256:
c6e768b87f66c0854d9b4a8824035b2a1f7f69ff42cfeb68f0141ec275ed22a7
```

## Procedimiento futuro

Auditoría:

`scripts/audit_dq_pilot6_buildkit.py`.

Ejecutor preparado, no ejecutado:

`scripts/prune_dq_pilot6_buildkit_records.py`.

Plantilla pendiente:

`config/dq_pilot6_buildkit_prune_authorization.template.json`.

### Preflight

```bash
python scripts/prune_dq_pilot6_buildkit_records.py \
  --audit /tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json \
  --roots config/dq_pilot6_browser_buildkit_roots.json \
  --authorization config/dq_pilot6_buildkit_prune_authorization.json \
  --preflight-only
```

Resultado actual:

```text
PREFLIGHT_PASS
candidate_count=189
present_eligible=189
missing=[]
blocked=[]
resources_modified=false
```

### Operación futura exacta

Tras autorización de los hashes y count:

```bash
python scripts/prune_dq_pilot6_buildkit_records.py \
  --audit /tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json \
  --roots config/dq_pilot6_browser_buildkit_roots.json \
  --authorization config/dq_pilot6_buildkit_prune_authorization.json \
  --execute
```

Internamente, por record y en orden leaf-to-root:

```bash
docker buildx prune \
  --builder default \
  --filter 'id=<FULL_RECORD_ID>' \
  --force
```

`--force` evita confirmación interactiva del prune; no es `docker image rm
--force`. No se usa `--all` ni prune sin filtro.

Antes de cada record:

- reconsulta `buildx du --filter id=...`;
- exige `reclaimable=true`;
- exige `shared=false`;
- detiene ante cambio o ausencia inesperada.

Después de cada record:

- mide espacio libre;
- registra stdout/stderr/delta físico;
- se detiene al alcanzar `21.953.123.664 B`;
- no amplía la lista.

## Riesgos

- recuperación física menor que 15,46 GB;
- margen nominal <1 GB;
- cache eliminada ralentiza reconstrucción browser-check;
- apt mutable impide reconstrucción byte-exacta histórica;
- actividad Docker concurrente puede cambiar records/espacio;
- algunos records pueden desaparecer por GC antes de ejecución;
- el record usage-count 2 puede no liberar sus 3,019 MB;
- no debe combinarse prune y descarga de pesos en una autorización.

## Recomendación

La lista de 189 records está suficientemente atribuida y aislada para una futura
autorización cerrada. La posibilidad de alcanzar el gate es moderada, no segura.

Si se prioriza certeza operativa, sigue siendo preferible almacenamiento externo.
Si se autoriza el prune selectivo, ejecutar solo el procedimiento, medir y
detenerse. No descargar pesos automáticamente aunque se alcance el gate.
