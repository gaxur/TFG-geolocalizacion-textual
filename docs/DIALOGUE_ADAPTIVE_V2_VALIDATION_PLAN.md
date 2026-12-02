# Validación mínima de DialogueVPR adaptativo v2

## Piloto preparado

- ID: `X-DIALOGUE-ADAPTIVE-H28-V2`.
- Plan: `config/dialogue_adaptive_h28_pilot_v2_plan.json`.
- Autorización: `config/dialogue_adaptive_h28_v2_authorization.request.json`.
- Estado: `COMPLETED_AND_FUNCTIONALLY_FROZEN`.
- Presupuesto: 3 preguntas, 4 Qwen, 4 CT2L, cero retries y `stable-swap-v2`.

La entrada reutiliza H28 development únicamente para verificar las correcciones
P0/P1. No es una evaluación independiente ni autoriza ajustar otra vez la política
mirando su referencia.

## Auditoría posterior breve

Antes de abrir la referencia development:

1. validar `session_sha256`, autorización, plan e identidades de código;
2. congelar Q1–Q3, A1–A3, observaciones, relaciones y decisiones de merge;
3. congelar ES/EN y rankings E0–E3 realmente existentes;
4. comprobar requests, 253 candidatos, hashes, gates, supervisores y cero retries;
5. confirmar que A3 informativa genera E3 y que no existe Q4;
6. registrar pérdidas, duplicados, scope espacial y semántica de EN;
7. crear manifest pre-GT con ranking final real.

Después del freeze se permite abrir solo la referencia development H28 y comparar
v1/v2/oficial. No se seleccionará retrospectivamente una ronda intermedia usando
GT.

## Orden mínimo para cerrar DialogueVPR

1. Ejecutar una única sesión v2 y auditarla.
2. Si no hay P0 de integridad, congelar parser, selector, presupuesto y política
   final; aceptar limitaciones P1/P2 en vez de seguir ampliando funcionalidad.
3. Ejecutar las 48 condiciones ya preparadas: 8 HXX × corta/media/larga ×
   `literal_concatenation`/`en_cartographic`, sin seleccionar con GT.
4. Revisar semántica y tokens; congelar rankings.
5. Evaluar development únicamente después del freeze y elegir una configuración
   final con criterio predeclarado mult métrica, coste y regresiones.
6. Congelar el subconjunto de ablaciones A0–A3 que llegará a validación.
7. Ejecutar evaluación independiente elegible según P7; H38–H61 continúa sellado
   salvo decisión posterior expresa.

Qwen3-VL queda fuera de esta secuencia hasta cerrar DialogueVPR textual.

## Cierre ejecutado

La validación se cerró en
`results/generated/dialogue-adaptive-h28-v2-evaluation-v1/`. No se encontraron
errores P0. A1 incierta no generó E1; A2 generó E2 y A3 informativa generó E3,
almacenada como ronda física 2 por numeración compacta. Parser, selector,
ejecutor, política y presupuesto quedan congelados como candidata funcional. El
resultado development final presenta regresión Top-10 y no constituye validación
independiente ni justifica otra iteración.

El siguiente hito autorizado solo para preparación es la matriz de 48
condiciones. Su ejecución continúa bloqueada hasta disponer de runner batch,
gates de revisión, protocolo de outputs y autorización inmutable para 24 llamadas
Qwen y 48 CT2L. No se ha ejecutado ninguna condición.
