# DQ-DEV.5.7: publicación CT2L y resultado H26 A2/R1

## 1. Decisión

```text
H26_A2_R1_COMPLETED
```

Se corrigió la publicación de resultados CT2L en una versión nueva del helper y
worker. H26 A2/R1 se ejecutó una sola vez y produjo un ranking exhaustivo válido
de 253 candidatos. El supervisor host leyó directamente `ranking.json`; no hubo
chmod auxiliar, retry, Qwen, A2/R2, H27, GT o H38–H61.

## 2. Preservación de A0/R0

```text
/tmp/opencode/dq-dev55-a0-recovery-v1/run/ranking.json
SHA-256 592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7
```

El ranking conserva 253 candidatos, scores y bytes. No se reejecutó ni se usó
como sustituto de A2/R1. A2/R0 reutiliza A0 por identidad exacta del texto ES0.

## 3. Causa y corrección de permisos

### Causa

`finalize_json_atomic()` histórico usa `tempfile.mkstemp()`. Python crea ese
temporal `0600`; `os.replace()` conserva inode, propietario y modo. Como el
worker corre root dentro del contenedor, el resultado era `0600 root:root`.

No era un problema de umask. Cambiar umask no amplía un `0600` explícito.

### Nuevo publicador

```text
src/tfg_phase0/public_json_artifact.py
SHA-256 6e5198caa7c13c396062630722de4407d17d6b5e63307637723d00d147f13eca
```

Contrato:

- `mkstemp` en el mismo filesystem;
- `fchmod(fd, 0644)` antes de escribir/publicar;
- verificación del modo mediante `fstat`;
- bytes canónicos + un newline;
- flush + fsync del archivo;
- publicación atómica no-clobber mediante hard link;
- fsync del directorio;
- idempotencia exige bytes **y modo** idénticos;
- rechazo de destino diferente, modo incorrecto, symlink o no regular;
- sin umask global, cambio de propietario o `chmod -R`.

### Nuevo worker

```text
scripts/run_dq_dev57_exhaustive_ct2l_worker.py
SHA-256 ae13453a5519b95b755ebac029fe226a8e94d5b968559481f268103c4e9f887b
```

El worker anterior permanece congelado. El nuevo publica con contrato:

```text
atomic = true
no_clobber = true
mode = 0644
```

## 4. Tests de publicación

Se verificó:

- modo 0644 bajo umask 0077;
- bytes y SHA preservados;
- inode/mtime estables en idempotencia;
- lectura desde UID 65534 en contenedor CPU;
- rechazo de bytes distintos;
- rechazo de modo incorrecto;
- rechazo de symlink;
- integración dentro de F511: proceso root publica 0644 y host lee directamente;
- fallo cerrado sin éxito del worker si publicación falla.

Smoke F511 CPU:

```text
/tmp/opencode/dq-dev57-publication-smoke-v1/result.json
mode 0644
owner root:root
SHA-256 8393ee608460ccf62f9d72b86818c0dd36228957404f260a05bbbaad24a4f1a7
```

## 5. Entrada A2/R1

Respuesta humana literal, sin modificar:

```text
No, no veo ningún monumento o elemento histórico.
SHA-256 c8e9d83e8cc0c3bcaa9a0f6613d6f443876f5b7ae09a71bf4f5e6ea25ceea4a6
```

ES1 determinista:

```text
Me encuentro en una intersección de calles estrechas, rodeada de edificios residenciales de varias plantas con fachadas de tonos rojizos, amarillos y claros. Delante de mí, ligeramente a la izquierda, destaca un edificio de esquina con fachada curva y numerosos balcones de barandillas negras. A mi derecha hay otro edificio de esquina con fachada anaranjada y un establecimiento en la planta baja que tiene un gran cierre metálico verde. Sobre el local se observa un cartel negro con el nombre «La Concha». Desde la intersección salen varias calles, con vehículos estacionados junto a las aceras y locales comerciales cerrados. No puedo ver un monumento o elemento histórico desde mi posición.
```

```text
ES1 SHA-256        301031230e3aa42e65fd77a2c6943322fcc0f4085f05b2f7e2c859eb91e62fa4
response artifact  c69592cb11339e6c7bd24d07eb00fa3524520aa63d32aa6fee26006f795222f7
turn package       09806d651e9d48021b859f7f1f29bdb3fbeda75c83b73cd66541ba441d14f92b
corrected replay   a030ae1db5ec325c643b8738c12bd3ec7a5841b1035140c8f9cc0c36786142bf
```

No se inventó respuesta ni se utilizó GT.

## 6. Identidades A2/R1

Raíz:

```text
/tmp/opencode/dq-dev57-a2-r1-recovery-v1/
```

```text
plan SHA       946b920a5d88bebbd0563948267f4f4c0c3b1d355fd20d09420b4173b8a11d2e
request SHA    5cafb1385a5593be04dd921b1eede20328f803c70813261af046a0e2a7226c84
manifest SHA   b0951347a6ca00fe2659d0394c6d2262382ee4fbc679b0353667b057a127f2af
call ID        dialogue-call-sha256-b7bb0baabb39886e11b822329c4c764b8f32824f752a672e7b4743eb774dcd0d
worker SHA     ae13453a5519b95b755ebac029fe226a8e94d5b968559481f268103c4e9f887b
supervisor SHA 2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
adapter SHA    f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff
```

## 7. Preflight y autorización

```text
resource preflight SHA 30c3d99eec6de2560693cbebcd7a033cf417a0f3c4e570202cc886d0efd0d618
Git preflight SHA      e896bb872301ec86eed3f1f5eef5b6d3375ab097bd687601fc6efd7e2ef52499
authorization SHA      b2b6521a62fb54d5e548aba8e9803aeeffad5ab9cbce90a915724302c15ccd33
```

Los tres contenedores Atlas seguían detenidos, no había procesos compute,
`stable-swap-v2` y Git pasaron, A0 conservaba su SHA y no existía A2/R1 previo.

## 8. Runtime y ejecución

Runtime conservado:

- `docker-f511-observable-v1`;
- `crosstext2loc-gb10:f511` / image ID `sha256:0775ff...aff72`;
- red none;
- root/código/recursos read-only;
- solo output writable;
- CLIP basename contractual;
- safe.directory CVG específico;
- modelo/precisión originales;
- sin cuantización/offloading;
- cero retries.

Resultado:

```text
status             SUCCEEDED
return code        0
supervisor duration 7588,673 ms
wall clock         8,06 s
host max RSS       24.720 KiB
stdout             225 B, preservado
stderr             0 B
timeout            false
```

## 9. Ranking A2/R1

```text
/tmp/opencode/dq-dev57-a2-r1-recovery-v1/run/ranking.json
SHA-256 f60428943983eab3eb07ec0e742b7b91e9e8bbca2d3c896105ad00fbc4aa64a0
mode 0644 root:root
```

Supervisor V3:

```text
candidate_count          253
candidate set SHA        c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356
ranking order SHA        80edc5ed790938ed1725077dcb4f2bd4bac7455f511b2ec4c8e1ca821a1f1d87
scores SHA               f74ffd52077c0c16210be0415e7c8af19866988f6d28eae4e1377077da79b878
scores finite            true
scores non-increasing    true
exact ties               0
tie break                candidate_id_ascending
ranks                     1..253
coordinates               valid
```

Protocolo:

```text
automatic_retries 0
ground_truth_used false
network_used false
references_used false
h38_h61_used false
```

## 10. Top-10

| Rank | Candidate ID | Score |
|---:|---|---:|
| 1 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0005` | 0.2759070992 |
| 2 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0005` | 0.2748514116 |
| 3 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0004` | 0.2691100538 |
| 4 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0002` | 0.2676022351 |
| 5 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0014_C0005` | 0.2642970979 |
| 6 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0001` | 0.2637016773 |
| 7 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014` | 0.2636982501 |
| 8 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0012` | 0.2629868090 |
| 9 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0014_C0003` | 0.2603015304 |
| 10 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0002` | 0.2593781650 |

No se afirma corrección geográfica.

## 11. Timings

```text
text encoding   300,494 ms
ranking         0,779 ms
total retrieval 302,015 ms
```

## 12. Checkpoints e idempotencia

```text
attempt SHA     5eadad53c35911afba96886cd024209ef89d380025dc3d49e9169bfbcb9a59f5
request SHA     285c0e01bff3631341d2b3cc26ed2956f6b78b7ba5d569333ee01d3b2240fa72
ranking SHA     f60428943983eab3eb07ec0e742b7b91e9e8bbca2d3c896105ad00fbc4aa64a0
supervisor SHA  9de26c8148eeb085e179417d2748ce3cd6ab59a5ae473a7119006e8cdeab491d
monitor SHA     d2016a997d365a59fe063002eaa2f79f9660d6ad83788f801783b0fba8349d2a
```

La recuperación idempotente devolvió el supervisor existente con executor
prohibido:

```text
IDEMPOTENT_SUCCESS_PASS
```

No se necesitó chmod posterior.

## 13. Recursos e integridad

- monitor: 8 muestras / 8,21 s;
- RAM disponible mínima 84.783.644.672 B;
- swap libre mínima 163.840 B;
- PSI máximo 0;
- PID compute efímero observado, desaparecido al terminar;
- contenedores Atlas siguen detenidos;
- volumen D098 conserva hashes de sesión/rankings/SQLite;
- A0 conserva SHA `592a9d4b...f6a7`;
- H26 histórico e intentos previos intactos;
- no A2/R2, Qwen, H27, GT, H38–H61 o R3/E3.

## 14. Siguiente transición

La siguiente transición es preparar H26 A2/R2 con ES2 y la segunda respuesta
humana congelada, usando el mismo worker de publicación V5.7 y una autorización
nueva. No se inicia automáticamente.
