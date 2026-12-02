# DQ-DEV.6.0: resultado H27 A0/R0

## 1. Decisión

```text
H27_A0_R0_COMPLETED
```

Se ejecutó una única recuperación CT2L H27 A0/R0 sobre la descripción española
original. El ranking exhaustivo de 253 candidatos pasó el Supervisor V3, fue
publicado 0644 y es idempotente. No se ejecutó Qwen, ninguna otra consulta, GT o
H38–H61.

## 2. Identidades

Fuente preparada en DQ-DEV.5.9:

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A0-R0/
```

```text
plan SHA       d8f3126642624ea4823aab23ff7bb296ccb2fe0ca846af6852d7b89309f23b3e
request SHA    c245f5b8b55c037ed035e6f4decd19c166e17a405686d0070b7d0a7eb22a3e1a
call ID        dialogue-call-sha256-4c6391d8b9c78d483e82209c03ed01d39d6045b220da14c2825eb9d46cc53dff
worker SHA     ae13453a5519b95b755ebac029fe226a8e94d5b968559481f268103c4e9f887b
publicador SHA 6e5198caa7c13c396062630722de4407d17d6b5e63307637723d00d147f13eca
supervisor SHA 2ce49779490dd9b4f51d013ccf70afb920a3ad94e92862432d85e0b86deede9c
adapter SHA    f50d39d481cb78466305cbe654f527ae9b4af08cd8d846d811b5f40378b8afff
```

## 3. Input H27 A0

Se usó ES0 original, sin respuesta ni reformulación:

```text
Me encuentro en una acera de una calle urbana con varios carriles de circulación. A mi derecha tengo la fachada de un edificio de piedra gris, con un cartel azul que anuncia «Bazar 4 Sinos Sport Bar» y otro rojo de «Sportium». Delante de mí, la acera continúa junto a la calzada, separada por pequeños bolardos metálicos. A mi izquierda circulan varios vehículos y, al fondo, se observan edificios de ladrillo rojizo con balcones, árboles y un edificio monumental de piedra clara. Cerca de mí hay una señal de paso de peatones y una papelera.
```

```text
SHA-256 8e1a474dee0a6cb48af934f6eea5554d0e5abfffe5ef0b4764fcbc2f0c1e37ba
```

Coincide byte a byte con la cohorte oficial. A2/R0 puede reutilizar este ranking
porque consume el mismo ES0 exacto.

## 4. Preflight y autorización

```text
resource preflight SHA fdfb4f16c7395fb9f575a3be3cec793f66d8859b360fd2065aa8c329f2acd8bb
Git preflight SHA      23d86da76ca226c1089ccac2e901c4501852c38c326ebc9e3e620c63a547a9d9
authorization SHA      b5003e2056861275181c485d16d488f4b18dbc199fb541069c8872c4273294f3
```

Pasaron:

- tres contenedores Atlas detenidos;
- cero procesos compute;
- `stable-swap-v2`;
- commit CVG congelado;
- checkpoint, CLIP, galería y universo 253;
- ausencia de ranking H27 A0 previo;
- otros seis requests sin aprobar ni ejecutar.

## 5. Runtime y ejecución

Runtime `docker-f511-observable-v1`, imagen `crosstext2loc-gb10:f511`, red none,
root/recursos read-only, output aislado, safe.directory específico, modelo y
precisión originales, cero retries.

```text
status              SUCCEEDED
return code         0
supervisor duration 7434,868 ms
wall clock          7,91 s
host max RSS        24.792 KiB
stdout              225 B
stderr              0 B
timeout             false
```

## 6. Ranking

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A0-R0/run/ranking.json
SHA-256 ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f
mode 0644
```

Validación:

```text
gallery                 madrid-50m
method                  exhaustive_cosine
candidate_count         253
candidate set SHA       c7048b38bf6400e6123a73906967080000162f8dc032cc7094528872cc3eb356
ranking order SHA       3a6b35d0c0f57ad53b8aabe4ee623e31466f6b0c554fbad0caa580b0e4dfbf52
scores SHA              17280f68c6432c4ec50945bad30deb93d6af82170e811a70f876151236cd1fd7
scores finite           true
scores non-increasing   true
exact ties              0
ranks                   1..253
coordinates             valid
```

Protocolo: cero retries; GT, red, referencias y H38–H61 false.

## 7. Top-10

| Rank | Candidate ID | Score |
|---:|---|---:|
| 1 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0011_C0011` | 0.3428902924 |
| 2 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0010` | 0.3368514478 |
| 3 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0010` | 0.3313453496 |
| 4 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0006` | 0.3162251115 |
| 5 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0011_C0012` | 0.3130245209 |
| 6 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0005` | 0.3100048304 |
| 7 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0009` | 0.3076616526 |
| 8 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0011` | 0.3064718246 |
| 9 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0008_C0010` | 0.3045228124 |
| 10 | `MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0009_C0008` | 0.3012233973 |

No se calculó Recall, GeoRecall o corrección geográfica.

## 8. Timings y recursos

```text
text encoding   293,583 ms
ranking         0,734 ms
total retrieval 295,040 ms
```

Monitor:

- 8 muestras / 8,21 s;
- RAM disponible mínima según monitor: ver artefacto;
- PSI máximo 0;
- proceso compute efímero desaparecido al finalizar;
- Atlas permaneció detenido.

## 9. Checkpoints e idempotencia

```text
attempt SHA     9cfd33206e72ef4983cfef0b3f5ae7b551ffa3fdc443b97474c9b1aad7229eb3
request SHA     95d1759e626d31b0045edf1c4a84e38045ba5922277ba7a7057659324eea19eb
ranking SHA     ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f
supervisor SHA  ce6ae903ff0eb9a6fa0a27592cb55cbed7367f76547a04fe91a62a42fe22bbcc
monitor SHA     75f2cb85fe5fc3cd0846e713017169a274f27708398b42075b859224f082046e
```

`IDEMPOTENT_SUCCESS_PASS` sin invocar executor.

## 10. Qwen H27 A3/E0

Request preparado, no ejecutado:

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A3-E0/qwen-request.json
SHA-256 803e2dbca110e3def4f5be82c3f2a8f9befe8512398e738f7ec3a041423c65f9
```

Modelo local disponible:

```text
Qwen/Qwen3-8B
revision b968826d9c46dd6066d109eabc6255188de91218
manifest d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570
snapshot 16.397.461.442 B, 30 files, 5 safetensor shards
```

No está listo para autorizar todavía: el adapter integrado exige un plan paired
`compile_en` y Spanish source, mientras el worker histórico Qwen vive en el
workspace principal y no está congelado en el integrado. Debe prepararse/probarse
esa frontera CPU antes de una autorización. No se ejecutó Qwen ni se generó
pregunta.

Estado post-ejecución canónico:

```text
/tmp/opencode/dq-dev60-h27-a0-result-v2.json
```

El fichero v1 se conserva como intento CPU de resumen no canónico; no afectó al
ranking.

## 11. Integridad

- Bundle DQ-DEV.5.9 conserva SHA `f482dfd2...407c`;
- H26 y todos sus rankings intactos;
- H28/H29/H31/H33/H36/H37 sin iniciar;
- volumen D098 conserva sus hashes;
- Atlas sigue detenido y cero compute al finalizar;
- no Qwen, preguntas, respuestas, GT, H38–H61 o R3/E3.

## 12. Siguiente paso

Preparar y probar CPU-only el plan/adapter Qwen H27 A3/E0. Después solicitar una
autorización Qwen independiente, ejecutar/freeze y detenerse. No materializar
CT2L A3/E0 hasta disponer de consulta inglesa válida; no iniciar H28.
