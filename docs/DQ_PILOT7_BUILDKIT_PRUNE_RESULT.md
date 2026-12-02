# DQ-PILOT.7: resultado de limpieza BuildKit selectiva

## Estado final

```text
TARGET_REACHED
171_OF_189_AUTHORIZED_RECORDS_PRUNED
18_AUTHORIZED_RECORDS_CONSERVED_AFTER_GATE
PROTECTED_RESOURCES_UNCHANGED
DQ_PILOT_STORAGE_GATE_REACHED
```

El procedimiento autorizado eliminó 171 records exactos del audit DQ-PILOT.6 y
se detuvo automáticamente al superar el gate de almacenamiento. Los 18 records
restantes no se tocaron. No se podó ningún ID fuera del audit.

No se usó `--all`, prune global o filtros ampliados. No se modificaron imágenes,
contenedores, volúmenes, pesos, frontend o resultados. No se ejecutó GPU o
inferencia.

## Preflight

Identidades autorizadas:

```text
Audit SHA-256:
c6e768b87f66c0854d9b4a8824035b2a1f7f69ff42cfeb68f0141ec275ed22a7

Roots SHA-256:
f989a55cedeffea3c7d721ec102c2b9f41e5ac5e96a77eb84857e5c5dc4dc32e
```

Comprobaciones:

```text
builder default / BuildKit v0.27.1: PASS
candidate records: 189 únicos
present: 189
reclaimable=true: 189
shared=false: 189
protected_overlap=false: 189
external_children=[]: 189
filtro id exclusivo: PASS
protected terminals present: 12/12
contenedores: 26
volúmenes: 13
builds concurrentes detectados: 0
PREFLIGHT_PASS
```

Snapshot protegido:

`cd6ab1df8fd7569b4c65755e86e9c79cd3fb62c83ab91f7da36025cc3b8359d3`.

## Ejecución

Comando:

```bash
python scripts/prune_dq_pilot6_buildkit_records.py \
  --audit /tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json \
  --roots config/dq_pilot6_browser_buildkit_roots.json \
  --authorization config/dq_pilot7_buildkit_prune_authorization.json \
  --execute
```

Para cada record, en orden leaf-to-root:

1. se verificaron ID, padres, descripción, tamaño y tipo contra el audit;
2. se exigió `reclaimable=true` y `shared=false`;
3. se comprobó que `parents=<ID>` no devolvía hijos externos;
4. se confirmó que `id=<ID>` devolvía solo el ID previsto;
5. se ejecutó un prune exacto con ese filtro;
6. se verificó que el record desapareció;
7. se midió espacio físico.

Operación interna:

```bash
docker buildx prune \
  --builder default \
  --filter 'id=<FULL_RECORD_ID>' \
  --force
```

`--force` solo evitó la confirmación interactiva. No se usó `--all`.

## Registros

```text
Autorizados: 189
Eliminados: 171
Conservados al alcanzar gate: 18
Eliminados fuera del audit: 0
Fallos de comando: 0
stderr no vacío: 0
Records eliminados aún presentes: 0
```

Los 171 IDs y su telemetría individual se conservan en:

`/tmp/opencode/dq-pilot7-buildkit-prune-result.json`.

Los 18 records conservados siguen presentes:

```text
72ervwxc1xv9yz9k3xxm7hf5h
7cy36pzonrnf1c4n8bg71jcw9
arpfnqvpvylw55s8mpp7wfbcy
cc6unh5berjfmuejacyl5ullr
cvdawh7vb8m6d7a2iek51i4jw
dchr7l0ndh9c9kdqab91bq65r
fl9bwpfe4u9p5kj5n2eaqenwp
fzgo4aw92edvi8nt8ch39agvw
gv3ckqbojp46rk5i9z5no9vyu
hwbzzto7nhlvqvg8n2k6kfent
i3ndv1kyiwxou0ynbvege6gbc
ineva6ctf4a8q0zaqrrrdhl8x
j8j1yfs341lixqk1fhdpjbigp
m5aie7dll9fh76tepy9iz6yyx
qw7iqymak0k9q1c2ontc0jcuw
rseuaazc1o2jm69hmn6u7jc9b
zevxunlhxhji8zgzt3i9mfgcz
zv3i8ybr2796sd2rsyg7h9735
```

No existe autorización para eliminarlos después del gate.

## Espacio recuperado

Medición autoritativa global:

```text
Disponible inicial:       6.488.915.968 B
Disponible final:        22.135.431.168 B
Recuperación física:     15.646.515.200 B
Gate:                    21.953.123.664 B
Margen sobre gate:          182.307.504 B
```

La suma de deltas por operación fue 15.646.662.656 B, 147.456 B superior al delta
global por actividad de metadata entre medidas. Para el gate se usa siempre la
diferencia global before/after.

La medición posterior independiente mantiene aproximadamente 22,13 GB libres y,
por tanto, sigue por encima del umbral.

## BuildKit posterior

```text
Total:       31,98 GB
Shared:      21,06 GB
Private:     10,92 GB
```

Antes de DQ-PILOT.7:

```text
Total:       46,84 GB
Shared:      21,06 GB
Private:     25,78 GB
```

La caída física concuerda con eliminar snapshots privados de las cadenas
browser-check auditadas.

## Recursos protegidos

Después de la ejecución:

```text
Terminales BuildKit protegidas: 12/12 presentes
Imágenes protegidas: 9/9 presentes
Contenedores: 26
Volúmenes: 13
Snapshot protegido:
cd6ab1df8fd7569b4c65755e86e9c79cd3fb62c83ab91f7da36025cc3b8359d3
```

No se modificaron imágenes Docker, contenedores o volúmenes. Tampoco se tocaron
CrossText2Loc, Qwen3-VL, DialogueVPR, F4 u otros proyectos.

## Checkpoint DQ-Pilot

```text
Weight shards present: 0
Weights downloaded: false
Storage gate reached: true
Download authorized: false
GPU used: false
Inferences: 0
```

Alcanzar el gate no autoriza automáticamente la descarga.

## Artefactos

| Artefacto | SHA-256 |
|---|---|
| Autorización preejecución | `0347c5e9970fb984ea0ce400be7f751c9d5296a2e49b4fba735c19c676594ca3` |
| Ejecutor | `120d78816499f644854d72d4a1cd81f61862bcbb45780adc5861a15775b96ecd` |
| Resultado raw | `c1bb88ba3896b2567c72e205f259898b668a21d153dd67c0bb723012a5bfa77a` |
| Consumo de autorización | `549c5e931bd6889c1b2ddee41b7e2914b4f84c394e2edaf9af3ac807224d9295` |
| Manifest final | `744f9036a93dfcaee58eccd3edb10dbfd6f1cfaddedb86b2e7b50c7ad562b800` |

## Incidencias

No hubo incidentes técnicos o de protección.

La única cautela operativa es el margen estrecho, aproximadamente 182 MB en la
medición del run. La futura descarga debe repetir el preflight de espacio y usar
el descargador secuencial DQ-PILOT.3, que mantiene una reserva final de 5 GiB.

## Próximo paso

Solicitar una autorización nueva y separada para descargar exclusivamente los
cuatro shards oficiales mediante `scripts/download_dq_pilot_shards.py`.

Antes de descargar:

1. repetir `--preflight-only` sobre la ruta persistente actual;
2. confirmar al menos `21.953.123.664 B` disponibles;
3. fijar la revisión `cf5c7b8...` y cuatro hashes;
4. no autorizar GPU o inferencia en esa misma fase.

No eliminar los 18 records restantes ni iniciar descarga automáticamente.
