# DQ-DEV.5.9: bundle H26 y readiness de cohorte

## 1. Decisión

```text
H26_BUNDLE_AND_COHORT_READY
```

H26 queda consolidado para el endpoint primario R2 en A0/A1/A2/A3. La cohorte
H27–H37 queda inventariada y planificada, con requests pending únicamente para
inputs realmente congelados. No se ejecutó CT2L, Qwen, GT o referencias.

## 2. Bundle H26

Raíz:

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/bundle/
```

Manifest principal:

```text
bundle/bundle.json
SHA-256 f0a24c0313e37c933b445bca1d46fbd43416054e125e7235073006376381d7fc
```

Estado:

```text
H26_PRIMARY_ENDPOINT_COMPLETE
rankings_frozen_before_reference_access = true
references_accessed = false
same_human_answers_for_A2_A3 = true
```

### A0

| Ronda | Estado | Artefacto | SHA fichero |
|---|---|---|---|
| R0 | `AVAILABLE_VALIDATED` | `rankings/A0-R0.json` | `592a9d4b...f6a7` |

253 candidatos, universo `c7048b38...b356`, ES0
`92501094...be4b`.

### A1

A1/E0 es exactamente A3/E0:

```text
alias_of = A3/E0
exact_reuse = true
```

No hay una segunda inferencia ni un ranking duplicado etiquetado históricamente
como A1. La equivalencia se basa en definición protocolaria y en identidad exacta
de fuente española, consulta inglesa y ranking.

### A2

| Ronda | Estado | Artefacto | SHA fichero |
|---|---|---|---|
| R0 | reutiliza A0/R0 | alias | `592a9d4b...f6a7` |
| R1 | `AVAILABLE_VALIDATED` | `rankings/A2-R1.json` | `f6042894...64a0` |
| R2 | `AVAILABLE_VALIDATED` | `rankings/A2-R2.json` | `4cae4850...d23a` |

### A3

Los tres rankings históricos completos se extraen del estado acumulativo sin
modificar la fuente:

| Ronda | Consulta inglesa SHA | Ranking canónico SHA | Estado |
|---|---|---|---|
| E0 | `ae631a5c...fd80` | `00b79c9e...f7fe` | `AVAILABLE_VALIDATED` |
| E1 | `5e54a018...73bb` | `cd5b20b0...6afb` | `AVAILABLE_VALIDATED` |
| E2 | `e5e1a79c...961f` | `beb80fe9...5a08` | `AVAILABLE_VALIDATED` |

Fuente compacta histórica:

```text
H26-state-round-2.json
SHA-256 aad78b6cd036ff2aeeee8d73262a853db60528e319273dd23787508c6b9a3f60
```

### Respuestas

Se incluyen los tres literales y hashes de pregunta/respuesta:

1. monumento: `c8e9d83e...a4a6`;
2. iglesia: `2a65e624...ab2d`;
3. parque: `3bea9957...96f2`.

No existe R3/E3:

```text
R3 NOT_IN_PRIMARY_ENDPOINT
E3 NOT_GENERATED_BY_HISTORICAL_POLICY
```

## 3. Procedencia e inmutabilidad

El bundle combina:

- copias byte-exactas de A0/A2 propios;
- rankings históricos A3 extraídos como documentos ranking-only;
- referencias verificables a estados, protocolo y cohorte originales;
- hashes de fichero y hashes canónicos de ranking;
- inventario exhaustivo de 30 artefactos con SHA-256 y tamaño.

```text
artifact-inventory.json SHA-256 0a69b57016def505325e7f97f4d174e7575e1f8b44cf2966f116e4b0cb85c0dd
```

No se modificó H26 histórico ni se rellenaron estados ausentes.

## 4. Completitud H26

| Brazo | Estado | Rondas disponibles |
|---|---|---|
| A0 | `AVAILABLE_VALIDATED` | R0 |
| A1 | `AVAILABLE_VALIDATED` | E0, alias exacto A3/E0 |
| A2 | `AVAILABLE_VALIDATED` | R0 alias A0, R1, R2 |
| A3 | `AVAILABLE_VALIDATED` | E0, E1, E2 |

H26 cumple el endpoint primario R2. Esto no es todavía evaluación de cohorte ni
reproducción oficial DQ-Pilot.

## 5. Auditoría H27–H37

Consultas:

```text
H27 H28 H29 H31 H33 H36 H37
```

Estado real en las siete:

| Elemento | Disponibilidad |
|---|---:|
| Descripción ES0 congelada | 7/7 |
| Reformulación Qwen E0 real | 0/7 |
| Pregunta real congelada | 0 |
| Respuesta humana real | 0 |
| Turnos completados | 0 |
| Ranking exhaustivo A0/A1/A2/A3 | 0 |
| Slots de pregunta en templates | 21 |

Los nombres `answer-1..3` de los templates no son preguntas congeladas. No hay
texto/hash de pregunta hasta ejecutar A3/E0 y la política de selección.

H27 tiene un plan legacy de start y dos requests pending en el workspace
principal, pero no tiene `run/`, compiled query, ranking o pregunta. No se trata
como resultado disponible ni se reutiliza como request DQ-DEV.5.9.

Los rankings Top-50 históricos no cumplen el universo protocolario de 253 y no
se clasifican como A0/A1/A2/A3 válidos.

## 6. Matriz de completitud

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/cohort-completeness.json
SHA-256 50d59c56fb279536df66067fb9c2981116c942297bd526c5ccbd6fd66e8d8fcf
```

Para cada H27–H37:

- A0/R0: `PENDING_CT2L_REQUEST_READY`;
- A1/E0: bloqueado pendiente de A3/E0 Qwen+CT2L; reutilización exacta futura;
- A2/R0: reutilizará A0 cuando exista;
- A2/R1: bloqueado por answer 1 ausente;
- A2/R2: bloqueado por answer 2 ausente;
- A3/E0: request Qwen pending listo; CT2L no materializable todavía;
- A3/E1: bloqueado por answer 1;
- A3/E2: bloqueado por answer 2.

## 7. Requests materializados

Raíz:

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/
```

Se materializan por consulta:

1. plan + request de autorización CT2L A0/R0;
2. request Qwen A3/E0, compartido posteriormente como A1;
3. ningún request CT2L A3/E0, porque la consulta inglesa aún no existe.

Totales:

```text
7 requests CT2L A0 pending
7 requests Qwen E0 pending
0 aprobados
0 inferencias ejecutadas
```

Cada request tiene query/call/input/output propios. Los siete call IDs y los siete
hashes ES0 son distintos; no hay contaminación entre consultas.

## 8. Presupuesto restante

Por consulta hasta el endpoint R2:

| Trabajo físico | Calls |
|---|---:|
| A0 CT2L, compartido con A2/R0 | 1 |
| A2/R1–R2 CT2L | 2 |
| A3/E0–E2 Qwen | 3 |
| A3/E0–E2 CT2L | 3 |
| **CT2L total** | **6** |
| **Qwen total** | **3** |
| Respuestas humanas | 3 |

Para siete consultas:

```text
CT2L restantes: 42
Qwen restantes: 21
respuestas humanas: 21
total model calls: 63
```

Deduplicación exacta ya aplicada:

- 7 llamadas evitadas: A2/R0 reutiliza A0/R0;
- A1 reutiliza A3/E0 sin ejecución separada.

No se incluyen R3/E3.

## 9. Secuencia futura

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/execution-plan.json
SHA-256 81f639c52629d9f125f2438f63756ee3d88f15f09e91639e7d51e6915902d886
```

Primera transición recomendada:

```text
H27/A0-R0
```

Orden por consulta:

1. A0/R0 CT2L;
2. A3/E0 Qwen;
3. A3/E0 CT2L, alias futuro A1;
4. pregunta 1 + respuesta humana;
5. A2/R1 CT2L;
6. A3/E1 Qwen + CT2L;
7. pregunta 2 + respuesta humana;
8. A2/R2 CT2L;
9. A3/E2 Qwen + CT2L;
10. pregunta 3 + respuesta humana y stop;
11. no iniciar la consulta siguiente automáticamente.

### Eficiencia permitida

Se pueden reutilizar:

- imagen Docker F511;
- caches/pesos locales read-only;
- universo/embeddings congelados;
- resultados idempotentes completos;
- aliases A0=A2/R0 y A1=A3/E0.

No se puede agrupar hoy múltiples queries en un modelo residente sin cambiar el
contrato físico de aislamiento, carga y autorización. Una optimización futura
requeriría diseño/tests/autorización nuevos. La secuencia preparada conserva un
proceso por call hash-bound, checkpoints por transición y cero retries.

## 10. Seguridad e integridad

- Atlas frontend/API/resource-monitor siguen detenidos;
- D098 no está activo; su volumen permanece persistido;
- cero procesos compute GPU;
- supervisor V3, worker V5.7 y publicador 0644 conservados;
- red none, recursos read-only, output aislado;
- `stable-swap-v2` requerido por ejecución futura;
- A0/A2/A3 H26 e históricos intactos;
- GT/referencias/H38–H61 no abiertos;
- no H27 inferido, no Qwen y no CT2L en DQ-DEV.5.9.

## 11. Artefactos

```text
/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/manifest.json
```

Estado:

```text
H26_BUNDLE_AND_COHORT_READY
approved_count = 0
inferences_executed = 0
pending_request_count = 14
```

## 12. Siguiente paso

Solicitar autorización únicamente para `H27/A0-R0`, ejecutar/freeze y detenerse.
No autorizar automáticamente A3/E0 ni H28. Después, solicitar Qwen H27/E0 en una
fase independiente y materializar CT2L solo cuando la consulta inglesa válida
exista.
