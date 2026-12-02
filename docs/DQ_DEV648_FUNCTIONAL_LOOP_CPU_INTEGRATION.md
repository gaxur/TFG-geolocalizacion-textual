# DQ-DEV.6.48: integración funcional CPU del bucle

## Resultado

El seam funcional queda conectado en modo opcional, deshabilitado por defecto:

```text
descripción -> E0 CT2L -> policy visual -> respuesta humana
-> reformulación -> E1 CT2L -> siguiente pregunta/STOP
-> postprocesador visual Top-N -> ranking final separado
```

No constituye validación real de DialogueVPR. Las preguntas y scores usados para
probar el seam son fixtures explícitas; DQ-DEV.6.47 no produjo descripciones
válidas y en esta fase no se autorizó una campaña V9b o reranker adicional.

## Cambios funcionales

- `FreeTextDialogueExecutor` acepta un postprocesador final opcional.
- El stage terminal conserva las 253 filas CT2L intactas y añade un sobre visual
  separado con baseline, final, evidencia, modelo, policy y fallback.
- `DialogueVisualPostprocessor` adapta el `VisualPostprocessor` existente y abre
  solo su reserva Top-N, conservando la reserva CT2L completa.
- `create_app` permite inyectar factories de V9b y postprocesado final, ambas
  `None` por defecto.
- La API pública incluye `visual_postprocessing` solo si existe.
- El frontend MapLibre reutiliza el ranking final cuando `status=applied`; ante
  fallback conserva exactamente CT2L.
- `Quiero terminar el diálogo.` finaliza sin ejecutar otra reformulación o CT2L.

No se modificaron perfiles D098 ni se habilitó VLM donde
`vlm_permitted=false`. No se creó integración frontend definitiva ni se cambió el
selector por defecto.

## Evidencia CPU

`tests/test_dq_dev648_functional_loop.py` comprueba:

1. E0 y pregunta fixture V9b con dos alternativas y respuesta neutral;
2. respuesta humana literal preservada;
3. reformulación y ranking E1 de 253 candidatos;
4. STOP posterior a E1;
5. postprocesado visual sobre E1;
6. CT2L original intacto y ranking final separado;
7. fallback visual byte-equivalente al Top-10 CT2L;
8. parada humana sin llamadas Qwen/CT2L adicionales;
9. slice Top-50 hacia el postprocesador conservando reserva completa.

El frontend valida con fixtures que el mismo mapa muestra el ranking final y
conserva `baselineResults`.

## Estado real por componente

| Componente | Estado |
|---|---|
| Bucle FreeText E0-E3 | conectado y probado CPU; ejecución real histórica existente |
| V9b en producción | seam inyectable; no activado, sin nueva inferencia real |
| Respuestas humanas | API/frontend disponibles; no se inventaron respuestas nuevas |
| Actualización CT2L | seam real existente; fixture E1 verificada en esta fase |
| Reranker VLM Top-N | adaptador conectado; inferencia real no autorizada |
| Frontend | conexión mínima opcional validada; no integración definitiva |
| GT/métricas | no usado; no hay métricas nuevas |

## Bloqueos

- Las seis salidas NDEV-SYN reales se truncaron y no generaron descripciones.
- No existen rankings CT2L NDEV-SYN congelados.
- No hay autorización para una campaña V9b real ni para reranking VLM real.
- No se puede solicitar respuesta humana hasta obtener y revisar una pregunta real.
- DQ-Pilot sigue sin implementarse y el frontend definitivo permanece pospuesto.

## Siguiente intervención necesaria

Se requiere autorización explícita nueva para repetir la generación visual con el
contrato compacto. Solo si produce descripciones revisables se podrá solicitar
CT2L; después hará falta otra autorización independiente para el piloto V9b real.
