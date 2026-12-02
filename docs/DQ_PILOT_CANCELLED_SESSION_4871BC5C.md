# Cancelación de sesión DQ-Pilot `4871bc5c`

La sesión `dq-iterative-4871bc5c-09ca-49b8-9bd9-cb5f082c8a29` fue cancelada a
petición del usuario porque su descripción era incompleta.

Preflight confirmado:

- estado previo `waiting_authorization`;
- descripción SHA-256
  `5d74a8f66259c561b0ad7153c1babc7fd9a2aa72cb26cbf37b8acef1ea2a4dd5`;
- `gpu_used=false`;
- `search_executed=false`;
- `rankings_available=false`;
- sin `run/`, autorizaciones, operaciones de inferencia ni spool.

Se ejecutó `POST .../cancel` con operación idempotente. Estado final:

```text
status=cancelled
preparation_status=CANCELLED
stop_reason=user_cancelled_incomplete_description
invalidated_pending_authorizations=[]
```

Se conservaron `session.json`, `events.json`, `cancellation.json` y el registro de
la operación. No se borraron archivos ni se modificaron otras sesiones.

Chromium verificó `CANCELLED_SESSION_RECOVERY_PASS`: al encontrar un puntero local
a esta sesión, el frontend lo elimina, deja descripción vacía/habilitada, ofrece
`Preparar sesión para autorización` y mantiene mapa/celdas/edificios.
