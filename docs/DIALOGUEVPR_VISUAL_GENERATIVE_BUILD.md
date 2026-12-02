# BUILD de DialogueVPR visual generativo

## Estado

`IMPLEMENTADO OFFLINE`, `PROBADO CON FIXTURES`, `PENDIENTE DE AUTORIZACIÓN GPU`,
`NO INTEGRADO EN RUNTIME` y `NO PROBADO CON MODELO REAL`.

Este incremento prepara la Fase 1 sin modificar el executor, policies o perfil
D098. No activa D100/D101, no abre H38-H61, no descarga imágenes/modelos y no
ejecuta inferencia. El reranking final y el verificador OSM permanecen sin iniciar.

## Arquitectura preparada

```mermaid
flowchart LR
    R[Ranking CT2L] --> P[Reserva Top-20]
    P --> C[Top-3 y tres candidatos diversos]
    M[Inventario y caché Mapillary] --> I[Asociación geométrica y calidad disponible]
    C --> I
    I --> V[Panel: 6 candidatos y hasta 8 imágenes]
    H[Historial e interpretaciones] --> Q[Qwen3-VL-8B]
    V --> Q
    Q --> A{ASK o STOP}
    A -->|ASK| U[Pregunta libre grounded]
    A -->|STOP| S[Parada conservadora]
```

La selección de panel es determinista por seguridad y reproducibilidad. No
selecciona una familia o intención de pregunta. La decisión y formulación futura
son responsabilidad exclusiva de Qwen3-VL-8B.

## Contratos

- `dialogue-visual-generative-context-v1`: descripción original/efectiva,
  historial, reserva, panel, asociaciones, cobertura y prohibiciones.
- `dialogue-visual-generative-worker-request-v1`: una llamada, 2-8 imágenes,
  modelo/revisión congelados, sin red ni retries.
- `dialogue-visual-generative-decision-v1`: unión estricta `ASK | STOP`.
- `dialogue-visual-generative-profile-v1`: perfil de autorización separado.

`ASK` exige pregunta en español, opción de desconocimiento/no observabilidad,
contraste entre al menos dos slots y evidencias pertenecientes al panel. No puede
mostrar candidate IDs, image IDs, slots, coordenadas, ranks o scores. `STOP` usa
códigos cerrados. Salidas inválidas, truncadas o no grounded fallan cerradas.

## Panel visual

Parámetros iniciales configurables:

| Parámetro | Valor inicial |
|---|---:|
| Reserva CT2L | 20 |
| Candidatos protegidos | 3 |
| Candidatos diversos adicionales | 3 |
| Panel total | 6 |
| Imágenes por candidato | 1, hasta 2 |
| Imágenes totales | 8 |
| Radio máximo de asociación | 100 m |

El builder usa exclusivamente inventario metadata-only y assets ya presentes en
caché con SHA-256 válido. Clasifica cobertura insuficiente sin retirar candidatos.
La compatibilidad cámara-celda no se presenta como visibilidad del observador.

## Respuestas

El intérprete CPU conserva el literal y distingue `informative`, `unknown`,
`unobservable`, `ambiguous`, `correction` y `stop`. Desconocimiento e incapacidad
no se convierten en evidencia negativa y bloquean preguntas equivalentes futuras.
Este intérprete todavía no está conectado al runtime D098.

## Frontend

El código fuente presenta de forma explícita:

- estado visual preparado pero pendiente de autorización;
- historial de rankings y cautela metodológica;
- motivo comprensible de parada terminal;
- accesos rápidos que rellenan literales para «No lo sé», «No puedo verlo» y
  solicitud de terminar.

Los accesos rápidos no añaden un `answer_kind` inexistente ni prometen parada
semántica bajo D098. El frontend no se desplegó y no hace peticiones Mapillary.

## Pruebas

Resultados del BUILD, todos CPU:

```text
11 tests nuevos DialogueVPR visual: PASS
62 tests Python seleccionados + 6 subtests: PASS
53 tests frontend: PASS; 1 skip
Vite build: PASS
py_compile de core, preparador y worker: PASS
perfil template --validate-only: STOP/POLICY_BLOCKED
browser app-flow local: NO EJECUTADO; `/usr/bin/chromium` no existe en el host
```

No se midieron memoria o latencia nuevas. Las estimaciones previas para
Qwen3-VL-8B son aproximadamente 17,6-17,8 GB CUDA y 94-98 s de carga; una imagen
384×384 y 64 tokens tardó aproximadamente 6,65 s. Un panel de hasta ocho imágenes
necesita medición real y no hereda automáticamente esa latencia.

## Frontera de autorización

Antes del primer smoke se requiere:

1. aprobar D102 y un perfil exacto ligado a policy, executor, snapshot, inventario
   y caché;
2. definir directorios/mounts read-only para modelo e imágenes;
3. reservar una ventana PGX y aplicar el gate de memoria;
4. autorizar una carga Qwen3-VL, una inferencia, cero retries y ninguna red;
5. seleccionar una fixture development no sellada y revisar humanamente la
   pregunta/evidencias;
6. solo tras ese resultado diseñar la integración backend y regenerar el perfil
   de aplicación.

La Fase 1 no está completada hasta probar el modelo real y el flujo E0-E3. La
Fase 2 no debe comenzar todavía.
