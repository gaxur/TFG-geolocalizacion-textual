# Q2 asistida y E2: interpretación completada, CT2L detenido

Estado real: **E2 incompleto; Q3 no preparada ni generada**. No existe ranking E2, ni UUID/SHA de Q3.

## Aprobación, procedencia y formulario

Sesión `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`. Aprobación explícita del propietario registrada mediante
`POST /internal/dq-supervised/sessions/{id}/owner-question-review`, sin repetir Q2.
La revisión anterior contenía «Declaración de prueba desde diagnóstico local.»;
se conserva y se añade `owner_confirmation` de alcance funcional, sin ratificar
su rúbrica perceptual. Solicitud y recibo en `e2-functional-validation/owner-approval-*.json`.

Respuesta exacta: **No puedo identificar con seguridad el material del pavimento de la plaza**.
Persistida por `POST /api/v1/dialogue-freetext/sessions/{id}/answers`, con
`human_attested=false`, `kind=ai_assisted`, autor Codex, fuente
`original_query_image_unavailable`, `functional_validation_only=true` y autorización
expresa del propietario. No hay imagen original vinculada a esta sesión textual;
no se consultaron imágenes candidatas para responder ni GT/referencias.

Corrección localizada: al recuperar por localStorage sin fragmento, el modal no
se abría y la vista retiraba el formulario. `adoptFreeTextSession` abre el modal
al recuperar la sesión o cambiar a una nueva pregunta/revisión; no lo reabre
por cada render. Firefox verificó formulario visible al volver sin fragmento.
El historial muestra la etiqueta «asistida por IA (validación funcional)».
El contrato rechaza atestación humana junto a procedencia IA, uso de candidatos
y referencias a imagen sin hash. La preparación CPU Q3 admite esta procedencia
explícita sin falsear el historial; no modifica DQ56.

Validación: 24 pruebas Python y 6 frontend aprobadas; después, 3 pruebas dirigidas
de procedencia/aprobación/persistencia aprobadas. No hay commit/push/PR.

## Descripción acumulada e interpretación

```text
Veo una calle estrecha que desemboca en una plaza. A la derecha hay una fachada de piedra con soportales; a la izquierda, una esquina de ladrillo con balcones de hierro.
Respuesta 1: No puedo identificar el estilo arquitectónico. A la derecha veo una fachada de piedra con soportales.
Respuesta 2: No puedo identificar con seguridad el material del pavimento de la plaza
```

Salida literal Qwen3-8B E2:

```text
A narrow street opens into a plaza. On the right side, there is a stone facade with porticos; on the left, a brick corner with iron balconies. The architectural style on the right side cannot be identified. The material of the plaza's pavement cannot be determined with certainty.
```

Operación Qwen: `e94e554a-1719-4025-9284-a0056aac0fcf`.
Plan SHA-256: `c0d4d604318296934b2f4934c0db6057c791485cc8f454dad3ab68d0c0e01e7a`.
Una carga CPU BF16 y una inferencia, sin reintentos. Carga **0,360 s**;
generación **52,412 s**. No se instrumentó duración total de pared del comando.
SHA-256 del texto: `840bfbf02c0a998ba45974a06b67fecc5f8ea47c0d885e55854e1740ccd36ef0`.
Terminal SUCCEEDED consumido por FastAPI, con cierre y StageLease verificados.

## CT2L E2: bloqueo y cierre

Operación `930581d5-26a4-4398-849a-8a5d47a90fa9`.
Plan SHA-256: `a0b9af197cc3a01f03a41deb23b9bf6a782866627379fe84a578790f7dcadac0`.
Mismos activos, checkpoint y galería madrid-50m (253 candidatos) que E1;
reserva prevista Top-20. Preflight vivo y autorización one-shot consumida.

Resultado **STOPPED_MEMORY / host_resource_guard**, **23,542 s** de pared del
supervisor. No hay `result.json` ni ranking ni tiempo de inferencia acreditado.
Postflight: PSI global avg10 hasta **0,54 %**, mínimo MemAvailable 95.119.400.960 B,
sin CUDA residual ni OOM; exit 143 y PID 0. El monitor CT2L no persiste la muestra
exacta que disparó el STOP; no se atribuye causalidad a un proceso concreto.
La guarda DQ56 CPU revisada permanece intacta y no es la guarda de esta ruta CT2L.

La reconciliación oficial acreditó cierre/liberación y liberó StageLease;
conserva el terminal fallido original. FastAPI y el proxy MapLibre reflejan
`failed / CT2L_E2`. La interpretación Qwen E2 y ambos rankings previos permanecen.
No se reintenta con la autorización consumida. Hace falta una nueva operación
CT2L autorizada y preflight conforme; no repetir Qwen, E0/E1 o Q1/Q2.
Sin ranking E2 no se puede construir su panel ni sellar una operación Q3 válida.

El disco estaba lleno al comenzar las pruebas. Con aprobación técnica explícita
se vació solo la caché pip (6.762,9 MB), sin desinstalar paquetes o borrar pesos,
rankings o evidencias. Después había unos 6,4 GiB disponibles.

## Comparación disponible E0/E1

Rankings y reservas conservados; snapshots públicos iguales antes/después.
E2 **no disponible**. No se presentan valores inventados ni se recalculan E0/E1.
IDs abreviados por sufijo del catálogo común:

| Puesto | E0 | Coseno E0 | E1 | Coseno E1 |
|---|---|---:|---|---:|
| 1 | R0006_C0014 | 0.280372 | R0013_C0013 | 0.275692 |
| 2 | R0002_C0003 | 0.278987 | R0013_C0014 | 0.269248 |
| 3 | R0006_C0004 | 0.275144 | R0001_C0013 | 0.265566 |
| 4 | R0008_C0014 | 0.269174 | R0006_C0004 | 0.260641 |
| 5 | R0001_C0013 | 0.269057 | R0014_C0014 | 0.260101 |
| 6 | R0016_C0006 | 0.266970 | R0004_C0010 | 0.256637 |
| 7 | R0001_C0012 | 0.265136 | R0016_C0006 | 0.255746 |
| 8 | R0004_C0010 | 0.264347 | R0011_C0009 | 0.253489 |
| 9 | R0011_C0008 | 0.264141 | R0001_C0011 | 0.253060 |
| 10 | R0003_C0003 | 0.261967 | R0006_C0014 | 0.252375 |

Solapamiento Top-10: **5/10**. Jaccard@10: **0.333333**.
Distancia Haversine entre centros Top-1: **354.13 m**.
La comparación histórica completa de posiciones y cosenos de los 253 candidatos
se conserva en `ct2l-e1-f730b0ec-packet/comparison-e0-e1.json` (128 suben,
116 bajan, 9 permanecen). Los centros de candidatos son datos de la galería,
no coordenadas de referencia. Estos cambios no acreditan mejora de precisión.

Artefactos privados bajo `.runtime/dq-integrated-e0/` del repositorio principal:
`e2-functional-validation/`, `qwen-e2-packet/`, `qwen-e2-worker/`,
`ct2l-e2-packet/`, `ct2l-e2-worker/` y diario oficial `state/`.
Sin GT, H38–H61, VLM final, optimización DQ-Pilot o variantes Flexible/Batch.
