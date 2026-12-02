# D114.5: recuperación GPU de calidad Mapillary

## 1. Resultado ejecutivo

D114.5 recuperó completamente las 62 inferencias pendientes de D114.3 mediante
la configuración de caché Triton D114.4. La ejecución produjo 62/62 outputs
contractualmente válidos, una carga, cero retries y cero ERROR.

```text
PREFLIGHT_PASS
MODEL_LOADS = 1
NEW_PHYSICAL_INFERENCES = 62
NEW_VALID_OUTPUTS = 62
NEW_PASS = 40
NEW_FAIL = 16
NEW_ABSTAIN = 6
NEW_ERROR = 0
RETRIES = 0
REDESIGN_QUALITY_GATE
NOT_PROMOTED
NOT_FED_TO_D112
```

La calidad contractual y la recuperación de infraestructura pasan. La calidad
visual no supera los criterios predeclarados: 13 falsos rechazos entre 61
referencias aceptables decididas (21,3 %) y una brecha panorámica de 51,6 puntos.

## 2. Autorización independiente

El request D114.4 permaneció inmutable:

```text
config/d1144_quality_gpu_recovery.request.json
SHA-256 75881da62dd85035bf44dea5f3c6eeca79ddecf53ef9c1e7d6a27f7ff6f4f9c0
status pending_explicit_authorization
approved false
gpu_authorized false
```

La aprobación del usuario se registró en una autorización independiente:

```text
/tmp/opencode/d1145-quality-gpu-authorization-v2/authorization.json
authorization_id d1145-authorization-sha256-83fa1421f6e5c61e273a6a8a820092a455bccde71317d0dc53617f8dc96c9606
SHA-256 b8564651d1e1aee2be769bb1ced8f0ff4e01b3575a992c7df55287712fd9b9ae
```

La autorización fija request, fixture, sample, commitment humano, D114.2,
preflight/policy D114.4, wrapper, supervisor, worker, contrato, schema, modelo,
límites y mounts. No reutiliza la autorización D114.3.

## 3. Preflight

### Identidades

| Componente | Identidad |
|---|---|
| Imagen | `qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1` |
| Image ID | `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df` |
| Modelo | `Qwen/Qwen3-VL-8B-Instruct` |
| Revisión | `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` |
| Fixture 62 | `28bf763ef2c91dc5f174459fdebe42d2a87796b9e8b00cb09eb1dd7ef83f3f7f` |
| Policy caché | `39e90fac57500becdaab451f918dbf25c7eb81ab1d02983de4086df4758bdcf0` |
| Preflight D114.4 | `65058012b0b2ed50986a2351268e18d0fd1b34e8899f9a2faa6c46ef0551afb8` |
| Wrapper D114.4 | `7580bb3519dfb9887fdb63aea4904f837e5a56639de498d4d04ecbe51a70b3e8` |
| Supervisor D114.5 | `da465bb421796b0b2ef4c8f75569c1942720a937a40fa67332bac3106dec1794` |
| Worker base | `1463bdf002145d8e621e1db8f03c03930a7856abe8f33edfa0847869bba81eab` |
| Contrato D114 | `d9a96355a31dcade924f96ca7e603f36b29e9e8a05adf2263b1ec4d0aa3b022d` |
| Schema D114 | `1ab859d04fd229073384e93d4516741fa17b5cdafb407e96554d0f8b8cb508a4` |

### Gates superados

- request exacto y no modificado;
- Image ID Docker exacto;
- XGrammar 0.2.1, bindings y adaptador HF;
- preflight D114.1 con 985/985 replays, vocabulario y EOS;
- policy y preflight D114.4;
- tmpfs Triton RW dedicado;
- `TRITON_CACHE_DIR=/run/d1144-triton/cache`;
- HOME, HF_HOME y TorchInductor bajo `/tmp`;
- write, flush, fsync, readback y delete en caches;
- rootfs read-only, `--network none`, `--cap-drop ALL`;
- 62/62 imágenes y cuatro shards del modelo por SHA;
- ~76,78 GB RAM disponible y memory PSI cero;
- único proceso GPU D098;
- contenedores Atlas healthy;
- sesión activa con SHA intacto.

### Gate adicional de output

La primera invocación D114.5 terminó antes de cargar pesos porque UID 0 sin
capabilities no podía crear un subdirectorio en el bind `/outputs` propiedad UID
1000. Resultado: 0 cargas, 0 inferencias y ningún output root.

Se añadió un supervisor separado que prueba write/fsync/read/delete sobre un
parent de output dedicado antes de importar XGrammar/Torch. La autorización v2
enlaza ese supervisor. El `check-only` completo pasó y dejó el parent vacío. No se
modificó el wrapper D114.4 congelado.

## 4. Ejecución de 62 inferencias

Run:

```text
/tmp/opencode/d1145-output-v2/run/run.json
run_id d1143-run-sha256-fd7f27664df8fe477bbea0e41ae6e32f782be01a1f3401c5c110da7aa52f3107
SHA-256 c37f8ce9b3fff685609070c03cf0337ed93c0aa821a614dc8276a6ff145dd206
```

Commit congelado antes de etiquetas:

```text
/tmp/opencode/d1145-output-v2/run/commit.json
SHA-256 d1ceac3cb3542ee2c90d0835c760ce85b14c7f54a697e9a4148c5b9909a3281a
status committed_before_human_label_join
```

Resultados:

| Outcome | Conteo |
|---|---:|
| PASS | 40 |
| FAIL | 16 |
| ABSTAIN | 6 |
| ERROR | 0 |
| Total | 62 |

Integridad:

- una carga;
- 62 llamadas físicas;
- 62 EOS;
- 25–41 tokens;
- 62 raw/diagnostic/observation/prediction/commit;
- todos los hashes internos coherentes;
- cero retries;
- `stop_reason=completed`;
- cero red, descargas, GT, labels, query, candidato, geometría, rank o score;
- las tres llamadas ERROR D114.3 no se reutilizaron.

Distribución de observaciones nuevas:

| Severidad | Conteo |
|---|---:|
| NONE | 40 |
| LIMITED | 6 |
| SEVERE | 16 |

| Observabilidad | Conteo |
|---|---:|
| FULL | 52 |
| PARTIAL | 10 |

| Defecto | Conteo |
|---|---:|
| BLUR | 7 |
| LOW_CONTRAST | 2 |
| OBSTRUCTED_LENS | 5 |
| OVEREXPOSED | 8 |
| SEVERE_ARTIFACTS | 4 |
| UNDEREXPOSED | 2 |

## 5. Persistencia

Por fotografía se conservaron:

- raw exacto y SHA;
- tokens y terminación;
- métricas del decoder XGrammar;
- validación JSON/schema/invariantes/mapping;
- observación normalizada;
- defects, severity y observability;
- prediction PASS/FAIL/ABSTAIN/ERROR;
- latencia y commit por vista.

El run y commit se escribieron antes de abrir las referencias humanas. Los
permisos se ampliaron posteriormente solo a lectura para auditoría; los bytes y
hashes no cambiaron.

## 6. Evaluación global de 74

Artefacto:

```text
/tmp/opencode/d1145-quality-evaluation-v1/evaluation.json
evaluation_id d1145-evaluation-sha256-749d8d9791bd92b0a248271ccdd91ed46f28b963a642c8801948dfd9212636c8
SHA-256 4805a9c34313046c46b29ff4d7a11234f1b0518398898fbbb0937547312966b1
```

Referencias:

| Humana | Conteo |
|---|---:|
| acceptable | 67 |
| limited | 6 |
| reject | 1 |

Predicciones combinadas con las 12 D114.2 verificadas:

| Outcome | Conteo |
|---|---:|
| PASS | 48 |
| FAIL | 20 |
| ABSTAIN | 6 |
| ERROR | 0 |

Cobertura de decisión:

```text
68/74 = 91,9 %
Wilson 95 %: 83,4–96,2 %
```

Matriz sobre decisiones PASS/FAIL:

| | Humana acceptable | Humana limited/reject |
|---|---:|---:|
| PASS | TP=48 | FP=0 |
| FAIL | FN=13 | TN=7 |

Métricas:

| Métrica | Resultado | Wilson 95 % |
|---|---:|---|
| False-pass count | 0 | — |
| PASS precision | 48/48 = 100 % | 92,6–100 % |
| Unsafe-pass rate | 0/7 = 0 % | 0–35,4 % |
| False-fail rate | 13/61 = 21,3 % | 12,9–33,1 % |
| Selective accuracy | 55/68 = 80,9 % | 70,0–88,5 % |
| Abstention rate | 6/74 = 8,1 % | 3,8–16,6 % |
| Error rate | 0/74 = 0 % | 0–4,9 % |

Los siete negativos humanos decididos fueron rechazados: no hubo falsos pases.
Sin embargo, siete negativas siguen por debajo del mínimo predeclarado de diez;
la seguridad es prometedora pero no concluyente.

## 7. Defectos y desacuerdos

### Falsos pases

```text
0
```

No se interpreta como validación definitiva por el bajo número de negativas.

### Falsos rechazos

Hubo 13. Defectos presentes en ellos, no mutuamente excluyentes:

| Defecto | Falsos rechazos que lo contienen |
|---|---:|
| SEVERE_ARTIFACTS | 7 |
| OVEREXPOSED | 6 |
| BLUR | 3 |
| LOW_CONTRAST | 1 |
| UNDEREXPOSED | 1 |

Los hashes individuales y observaciones completas están en
`evaluation.json.false_fails`. No se corrigieron outputs ni se reinterpretó
severidad.

### Abstenciones

Las seis abstenciones corresponden a referencias humanas `acceptable`. Usaron
severidad LIMITED:

- OBSTRUCTED_LENS: 3;
- OVEREXPOSED: 2;
- LOW_CONTRAST: 1.

Esto demuestra uso real del estado intermedio ausente en D114.2, pero reduce la
cobertura y no resuelve el exceso de FAIL severos.

## 8. Panorámicas 2:1

| Grupo | Total | PASS | FAIL | ABSTAIN | False-fail |
|---|---:|---:|---:|---:|---:|
| Panorámicas | 14 | 4 | 7 | 3 | 7/11 = 63,6 % |
| Convencionales | 60 | 44 | 13 | 3 | 6/50 = 12,0 % |

Intervalos Wilson false-fail:

- panorámicas: 35,4–84,8 %;
- convencionales: 5,6–23,8 %.

Diferencia descriptiva:

```text
63,6 % - 12,0 % = 51,6 puntos porcentuales
```

Supera ampliamente el máximo predeclarado de 15 puntos.

`SEVERE_ARTIFACTS`:

- 7 apariciones globales;
- 7/7 en panorámicas;
- 7/7 humanas `acceptable`;
- 7/7 outcome FAIL.

`OVEREXPOSED`:

- 10 apariciones globales;
- 8/10 humanas `acceptable`;
- 4/10 en panorámicas;
- participa en seis falsos rechazos.

La ampliación confirma la asociación entre panoramas y `SEVERE_ARTIFACTS`. No
demuestra si la causa es proyección, stitching, resize o limitación visual del
modelo, pero sí invalida el gate actual para esa clase de fotografía.

## 9. Recursos

| Recurso | Resultado |
|---|---:|
| Carga | 91,79 s |
| Ejecución total | 275,98 s |
| Inferencia después de carga, aproximada | 184,20 s |
| Latencia media por vista | 2.961 ms |
| Mediana | 2.636 ms |
| p90 | 3.710 ms |
| p95 | 3.819 ms |
| Máximo | 5.478 ms |
| CUDA asignada máxima | 18.099.327.488 B |
| CUDA reservada máxima | 18.188.599.296 B |
| RSS máxima | 18.575.245.312 B |
| Red | 0 B |

## 10. Criterios predeclarados

| Criterio | Resultado |
|---|---|
| 74 resultados, cero ERROR | PASS |
| Cero false pass sobre reject | PASS |
| Unsafe-pass <=10 % | PASS descriptivo, 0/7 |
| False-fail <=15 % | **FAIL**, 21,3 % |
| Brecha panorámica <=15 puntos | **FAIL**, 51,6 puntos |
| Al menos 10 negativas humanas | **FAIL**, 7 |

No se ajustaron thresholds ni mapping después de observar resultados.

## 11. Limitaciones

- solo siete negativas humanas;
- un único revisor;
- 50 vistas D111 son development reutilizado;
- selección cache-only dirigida por colas CPU, no muestreo poblacional;
- panorama, cámara, proyección, stitching y aspect ratio están confundidos;
- `SEVERE_ARTIFACTS` no localiza ni explica el artefacto;
- quality no mide relevancia o representatividad;
- no se ejecutó selector, DialogueVPR ni evaluación geográfica;
- el arreglo Triton valida esta ejecución, no portabilidad automática a otra
  imagen o máquina.

## 12. Decisión científica

```text
REDESIGN_QUALITY_GATE
```

Justificación:

1. La ejecución técnica es válida y completa.
2. No hubo falsos pases en siete negativas, resultado favorable pero todavía no
   concluyente.
3. El false-fail 21,3 % supera el máximo predeclarado de 15 %.
4. Las panorámicas tienen 63,6 % false-fail frente a 12 % convencional.
5. `SEVERE_ARTIFACTS` identifica erróneamente siete panorámicas aceptables.
6. `OVEREXPOSED` continúa sobredetectándose en referencias aceptables.

El rediseño futuro debe tratar explícitamente panoramas/proyección y la semántica
de severidad/artefactos, con una identidad y validación nuevas. No se modifica
retrospectivamente D114, no se promociona el evaluador y no se inicia D115.

## 13. Integridad final

- D111–D114.4 y anotaciones humanas intactas;
- request D114.4 permanece pendiente e inmutable;
- 12 D114.2 reutilizadas únicamente por hashes verificados;
- tres ERROR D114.3 no reutilizados;
- D098 volvió a ser el único proceso GPU;
- contenedores Atlas healthy;
- sesión activa intacta;
- D112, FreeText-v1, CrossText2Loc y DialogueVPR no modificados;
- H38-H61 cerrado y DQ-Pilot no ejecutado;
- sin commit, push, PR, merge o despliegue.
