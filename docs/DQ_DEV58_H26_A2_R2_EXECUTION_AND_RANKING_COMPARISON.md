# DQ-DEV.5.8: H26 A2/R2 y comparación descriptiva

## 1. Decisión

```text
H26_A2_R2_COMPLETED
```

Se ejecutó una única recuperación CT2L H26 A2/R2 con ES2 congelado y las dos
respuestas humanas en orden. El ranking exhaustivo de 253 candidatos pasó el
Supervisor V3, se publicó 0644 y es idempotente. No hubo retry, Qwen, R3/E3,
H27, GT o referencias.

## 2. Linaje ES2

Fuente preferente:

```text
/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/dialogue-development-h26-corrected-v1/replay-after-answer-2.json
SHA-256 875c00c90abe7135d6d525984831e2b77b0a5678ad9154112457539bf87634c8
```

ES2 exacto:

```text
Me encuentro en una intersección de calles estrechas, rodeada de edificios residenciales de varias plantas con fachadas de tonos rojizos, amarillos y claros. Delante de mí, ligeramente a la izquierda, destaca un edificio de esquina con fachada curva y numerosos balcones de barandillas negras. A mi derecha hay otro edificio de esquina con fachada anaranjada y un establecimiento en la planta baja que tiene un gran cierre metálico verde. Sobre el local se observa un cartel negro con el nombre «La Concha». Desde la intersección salen varias calles, con vehículos estacionados junto a las aceras y locales comerciales cerrados. No puedo ver un monumento o elemento histórico desde mi posición. No puedo ver una iglesia o lugar de culto desde mi posición.
```

```text
ES2 SHA-256 88fe76cee809b4506c2f39db02458ef00b6b2185cb1ebae19b101c0cfd2b3d4e
available_turns [1,2]
policy description-first-chronological-clarifications-v1
```

Respuestas humanas en orden:

1. `No, no veo ningún monumento o elemento histórico.`
   SHA `c8e9d83e...a4a6`.
2. `No, no veo ninguna iglesia ni lugar de culto.`
   SHA `2a65e624...ab2d`.

Segundo turno:

```text
response file SHA de25e1342bae0e9d3f36eab77ff74474fe6155550f6dfa49f12b875e4c1f52d0
turn package SHA  6a29a1c16bed51bc46530d169b2dc7b73f53d7e4c78a05746703851577bdd49e
```

Los replays declaran cero Qwen/CT2L, GT/referencias/VLM false y H38–H61 cerrado.

## 3. Estado previo

```text
A0/R0 ranking SHA  592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7
A2/R1 ranking SHA  f60428943983eab3eb07ec0e742b7b91e9e8bbca2d3c896105ad00fbc4aa64a0
```

Ambos rankings se preservaron y no se reejecutaron.

## 4. Identidades A2/R2

```text
plan SHA       764dbd71b7441754447877f578d9549fdbe6fc40006f1212653c1208bef0e7cc
request SHA    b5b6cd2281eb7ff34ff433263cf10bfa15ee7e75af6598d058d94d40cf5eacc5
manifest SHA   aeb78dd4b5024d16f4122d3b6c4371e77a6d70525015babc9fcf26d1d54df955
call ID        dialogue-call-sha256-36007ecbb303673b1b3ac21b9f45cff6297a935c9c2d8acd5772fa68b62c1322
worker SHA     ae13453a5519b95b755ebac029fe226a8e94d5b968559481f268103c4e9f887b
publicador SHA 6e5198caa7c13c396062630722de4407d17d6b5e63307637723d00d147f13eca
supervisor SHA 2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
```

## 5. Preflight y autorización

```text
resource preflight SHA 6b8dfceda0767ab30825df912dd11acb1eaf2d71128149cfcb164767d3ddb611
Git preflight SHA      e7b1603497ea1a3aefe3a526563bdc500488c2791b8f669c76ffc723cdb5ece4
authorization SHA      e015f4d35e5fd39079dfe9ab322232e2ccfc36119a2675e33b385f90f28f444c
```

Atlas seguía detenido, cero procesos compute, `stable-swap-v2` PASS, commit CVG
correcto, recursos/modelo/galería íntegros y output A2/R2 ausente.

## 6. Ejecución

```text
status              SUCCEEDED
return code         0
supervisor duration 7333,986 ms
wall clock          7,80 s
host max RSS        24.948 KiB
stdout              225 B
stderr              0 B
retries             0
```

Runtime F511 conservado: red none, root/recursos read-only, output aislado,
safe.directory específico, modelo/precisión originales, sin cuantización u
offloading.

## 7. Ranking A2/R2

```text
/tmp/opencode/dq-dev58-a2-r2-recovery-v1/run/ranking.json
SHA-256 4cae485092c76e83825929055eebd7feb9c81cb41da9d5652be6c3f2bb1dd23a
mode 0644
```

Validación:

```text
candidate_count       253
candidate set SHA     c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356
ranking order SHA     33d9f41927d4dea3be9c5106fdfb92914ea3aa4605b71d7de9651884f45ad79c
scores SHA            17a91be34b72c6fba04a1cfac4267a38df6d005d53a013ffedab10130af950a1
scores finite         true
scores non-increasing true
exact ties            0
ranks                 1..253
coordinates           valid
```

Protocolo: cero retries, GT/red/referencias/H38–H61 false.

## 8. Top-10 A2/R2

| Rank | Candidate ID | Score |
|---:|---|---:|
| 1 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0005` | 0.2746718824 |
| 2 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0005` | 0.2669578195 |
| 3 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0002` | 0.2591663003 |
| 4 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0001` | 0.2588658333 |
| 5 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0014_C0005` | 0.2578000724 |
| 6 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0004` | 0.2577096224 |
| 7 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0012` | 0.2555132806 |
| 8 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014` | 0.2522042394 |
| 9 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0001_C0011` | 0.2501962781 |
| 10 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0002` | 0.2487947047 |

## 9. Timings y recursos

```text
text encoding   291,892 ms
ranking         0,759 ms
total retrieval 293,359 ms
```

Monitor:

- 8 muestras / 8,22 s;
- RAM disponible mínima 84.632.051.712 B;
- swap libre mínima 163.840 B;
- PSI máximo 0;
- compute efímero desaparecido al finalizar.

## 10. Checkpoints e idempotencia

```text
attempt SHA     350ff254ef672ef31f0f79d13b6a276765e1454b3b7305f3186f8e45be043a76
request SHA     247eb276a8e3350a6643f5897f5cdf28cc1f3c021b8ae9d2a771fc3476dc6371
ranking SHA     4cae485092c76e83825929055eebd7feb9c81cb41da9d5652be6c3f2bb1dd23a
supervisor SHA  7c5332715d90696cae15eca2642acdd4ab21205e662b4d54374f1ad2457ab928
monitor SHA     8ad61a5e5a8a8ea2eeb7b900398fa4174cfa80ad24c07fec26a191af5f0c372c
```

`IDEMPOTENT_SUCCESS_PASS` sin ejecutar el executor.

## 11. Comparación descriptiva sin GT

Artefacto:

```text
/tmp/opencode/dq-dev58-a2-r2-authorization-v1/ranking-comparison.json
```

### A0/R0 → A2/R1

- Jaccard@10: `0,6667` (8 compartidos).
- Entran: `R0014_C0005` (rank 5), `R0014_C0003` (rank 9).
- Salen: `R0009_C0002` (rank 9), `R0001_C0011` (rank 10).
- Top-1: `R0013_C0002` → `R0013_C0005`.
- Delta descriptivo score Top-1: `+0,002319`.

### A2/R1 → A2/R2

- Jaccard@10: `0,8182` (9 compartidos).
- Entra: `R0001_C0011` (rank 9).
- Sale: `R0014_C0003` (rank 9).
- Top-1: `R0013_C0005` → `R0004_C0005`.
- Delta descriptivo score Top-1: `-0,001235`.
- Cambios compartidos destacados:
  - `R0004_C0005`: 2 → 1.
  - `R0013_C0005`: 1 → 2.
  - `R0013_C0004`: 3 → 6.

### A0/R0 → A2/R2

- Jaccard@10: `0,8182` (9 compartidos).
- Entra: `R0014_C0005` (rank 5).
- Sale: `R0009_C0002` (rank 9).
- Top-1: `R0013_C0002` → `R0004_C0005`.
- Delta descriptivo score Top-1: `+0,001084`.

Los scores pertenecen a consultas distintas y no son probabilidades calibradas.
Estos cambios no demuestran mejora o degradación geográfica. No se calcularon
Recall@K, GeoRecall@K o distancias porque GT permanece cerrado.

## 12. Integridad

- A0 y A2/R1 conservan hashes;
- contenedores Atlas siguen detenidos;
- volumen D098 conserva sesión/rankings/SQLite;
- H26 histórico e intentos previos intactos;
- no R3/E3, A3 nuevo, Qwen, H27, GT o H38–H61.

## 13. Siguiente fase

H26 A0/A2 hasta R2 está completo. La siguiente fase recomendada es congelar un
bundle pareado H26 A0/A1/A2/A3 y ejecutar únicamente comparaciones no-GT o,
cuando todos los brazos/cohorte estén congelados, abrir la evaluación post-freeze
según el protocolo. No se genera R3/E3.
