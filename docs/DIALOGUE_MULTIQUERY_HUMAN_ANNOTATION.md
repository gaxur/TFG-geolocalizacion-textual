# Protocolo humano para DialogueVPR multi-consulta

## Estado

Plantilla de recogida prospectiva. No contiene respuestas ni autoriza inferencia.

## Instrucciones

1. La persona recibe únicamente la descripción/escena autorizada y la pregunta
   del turno actual.
2. No ve rankings, candidatos, mapas, OSM, coordenadas, GT, predicciones ni
   preguntas futuras.
3. Responde literalmente con información observable. Puede responder que no
   puede comprobarlo; no debe inferir inexistencia por ausencia visual.
4. Cada respuesta conserva texto, hash, turno, intención y timestamp.
5. La interpretación automática y el claim derivado se almacenan por separado y
   nunca sustituyen el literal humano.
6. Una segunda revisión verifica correspondencia pregunta–respuesta y cegado.
7. Las respuestas se congelan antes de generar consultas, rankings o abrir la
   referencia geográfica.

## Elegibilidad

Una consulta solo es elegible cuando descripción, preguntas y respuestas están
completas, atestadas como humanas, revisadas y congeladas. La referencia
geográfica se conserva en un sidecar separado bajo custodia. Se requieren al
menos 12 consultas elegibles para ejecutar la comparación de políticas prevista.

## Exclusiones

Se excluyen respuestas simuladas, prefijadas para smoke tests, generadas por LLM,
producidas viendo rankings/GT o sin evidencia/contexto atribuible a la misma
observación. H38–H61 permanece sellado y no forma parte de esta recogida.
