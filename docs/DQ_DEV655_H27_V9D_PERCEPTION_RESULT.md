# DQ-DEV.6.55: percepción V9d H27 con contrato compacto

## Resultado

```text
H27_V9D_PERCEPTIONS_VALID_STOP_NO_RELIABLE_NOVEL_VISUAL_CONTRAST
```

El contrato perceptual V9d v2 resolvió el truncamiento: ambas inferencias
produjeron JSON completo y pasaron schema/validación. Sin embargo, solo una de las
dos fotografías produjo observaciones positivas elegibles. El host mantuvo la
cobertura de I1 como desconocida, devolvió STOP y no ejecutó la inferencia
generativa.

## Contrato corregido

La revisión específica V9d, sin modificar V9c, limita cada percepción a:

- máximo dos observaciones;
- `family` y `value` enumerados;
- `status`, `permanent`, `perspective_dependency`, `confidence`;
- `visual_basis_es` de máximo 60 caracteres;
- máximo una limitación de 60 caracteres;
- cierre JSON explícito.

Los criterios de elegibilidad no cambiaron: solo `OBSERVED`, permanente,
perspectiva `NONE` y confianza HIGH/MEDIUM.

## Percepción I1

Mapillary `1073198773173279`.

```text
input: 1057 tokens
output: 35/384 tokens
latencia: 5.921,389 ms
JSON/schema: PASS
```

Resultado:

```json
{"observations":[],"limitations_es":["No se observan elementos de infraestructura vial ni de inter"]}
```

La limitación textual termina de forma abrupta, pero satisface el schema. No se
interpreta como ausencia geográfica ni evidencia negativa.

## Percepción I2

Mapillary `164032475645528`.

```text
input: 801 tokens
output: 190/384 tokens
latencia: 18.068,007 ms
JSON/schema: PASS
```

Observaciones elegibles:

| Familia | Valor | Estado | Permanente | Perspectiva | Confianza |
|---|---|---|---|---|---|
| road_grade | level | OBSERVED | sí | NONE | HIGH |
| building_configuration | corner_building | OBSERVED | sí | NONE | HIGH |

Grounding declarado:

- «La calle se mantiene horizontal en toda su extensión visible»;
- «Edificio que ocupa esquina con fachada en dos direcciones».

## Comparación

El catálogo contiene dos observaciones fiables, ambas asociadas a C2, candidato
CT2L rank 12. C1, rank 3, no tiene observaciones positivas.

```text
eligible observations: 2
candidates with eligible evidence: 1
contrast exists: false
```

No se usa la falta de observaciones de C1 como contradicción. Resultado host:

```text
STOP: NO_RELIABLE_NOVEL_VISUAL_CONTRAST
```

## Generación de pregunta

No se ejecutó la tercera inferencia porque el gate exigía evidencia positiva de
dos candidatos. Por tanto:

- pregunta: ninguna;
- alternativas: ninguna;
- tokens generativos: 0/384;
- revisión perceptual: no aplicable;
- respuesta humana: no permitida.

No se usaron plantillas deterministas ni se forzó ASK.

## Recursos

- cargas: 1;
- inferencias: 2/3;
- tokens nuevos: 225/1.152;
- carga: 96.576,288 ms;
- percepciones: 5.921,389 + 18.068,007 ms;
- total supervisor: 140.511,270 ms;
- pico GPU: 17.420 MiB;
- retries/fallback/batching: 0/0/no.

## Estado

| Criterio | Resultado |
|---|---|
| Percepción I1 completa | sí |
| Percepción I2 completa | sí |
| Observaciones I1 elegibles | 0 |
| Observaciones I2 elegibles | 2 |
| Contraste entre candidatos | no |
| Generación Qwen ejecutada | no |
| ASK | no |
| STOP válido | sí |
| Revisión humana | no aplicable |
| Efectividad geográfica | no evaluada |

## Próximo paso mínimo

No repetir H27 automáticamente. Para llegar a generación real hace falta un caso
permitido con evidencia positiva en al menos dos candidatos, o una fotografía
aceptada adicional para C1 bajo autorización nueva. No debe interpretarse la
fotografía parcial de C1 como evidencia de ausencia.

No se ejecutaron CT2L E1, reranker, DQ-Pilot, H38-H61 o I01-I20.
