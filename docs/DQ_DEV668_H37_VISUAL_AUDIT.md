# DQ-DEV.6.68: auditoría visual H37

## Decisión

```text
C_INSUFFICIENT_TO_DECIDE_WITHOUT_HUMAN_PIXEL_REVIEW
```

La pasarela actual no permite inspeccionar directamente los píxeles. Los artefactos
existentes contienen revisión humana de calidad/representatividad, pero no una
anotación humana semántica de diferencias permanentes entre las dos imágenes.
Existen claims del propio Qwen, pero no sustituyen esa revisión y algunos están
truncados o integrados en outputs rechazados.

No es científicamente válido elegir A o B sin revisión humana de las fotografías.

## Fotografías verificadas

### VIEW-A

- Mapillary `164032475645528`;
- SHA `f4b126b1...1862`;
- H37 candidato rank 1;
- D112 strict interior, geometry supported;
- D111/D112: quality acceptable, stable relevance, representative, final accept.

### VIEW-B

- Mapillary `1103156960095151`;
- SHA `8f68c788...eae7`;
- H37 candidato rank 2;
- D112 strict interior, geometry limited;
- D111/D112: quality acceptable, stable relevance, representative, final accept.

D111 revisó píxeles, pero sus formularios no contienen descripciones de calles,
edificios, intersecciones o diferencias; solo calidad/relevancia/representatividad.

## Evidencias semánticas existentes

### VIEW-A

Outputs Qwen válidos:

- `road_grade=level`;
- `building_configuration=corner_building`;
- `linear_street_corridor`.

Todos fueron marcados OBSERVED/permanentes/HIGH/NONE por el modelo. El grounding de
`linear_street_corridor` acaba en «sin intersecc» y no debe completarse ni usarse
como ausencia.

### VIEW-B

Outputs Qwen válidos:

- `open_air_pedestrian_corridor`;
- `linear_street_corridor`.

Los grounding terminan en fragmentos. Son claims de modelo, no anotación humana.

### Direct V2

Contiene substrings potencialmente estables:

- acera/calle/edificios a ambos lados;
- calle empedrada/edificios a ambos lados.

Pero están embebidos en claims rechazados sobre una persona caminando. No se
promueven como observaciones independientes.

## Diferencias observadas frente a inferidas

Con la evidencia disponible solo se pueden registrar **diferencias declaradas por
el modelo**, no diferencias humanas confirmadas:

| Diferencia propuesta | Estado |
|---|---|
| corner building vs continuous frontage | modelo; pueden coexistir |
| linear corridor vs open-air corridor | modelo; pueden coexistir |
| sidewalk vs center-of-street person position | temporal; rechazada |
| cobbled pavement vs unspecified pavement | substring de output rechazado; sin grounding independiente |

No existe evidencia suficiente para afirmar que alguna sea inequívoca, del mismo
referente y observable por el usuario.

## Diagnóstico Direct V2

### Percepción

No fue un fallo perceptual total: el modelo identificó persona, acera, centro de
calle, adoquines y edificios. Sin revisión humana no se acredita exactitud.

### Selección

Fallo principal. Pese a la prohibición explícita de temporales, seleccionó la
posición de una persona. Además devolvió
`reason=AMBIGUOUS_OR_COEXISTENT_FEATURES` junto a ASK, en vez de abstenerse.

### Generación lingüística

Fallo separado:

- alternativas terminadas en «una»/«la»;
- `visual_difference` truncada;
- dos referencias a «cada imagen» en pregunta pública;
- alternativas no literales.

El schema limita A/B a 40 caracteres y diferencia a 100. XGrammar produjo JSON
completo, pero esos máximos facilitaron truncamiento semántico. No fue un problema
de `max_new_tokens`: solo consumió 260/512.

### Contrato

El envelope incluía demasiadas autoafirmaciones (`practical_exclusivity`,
permanence, perspective) que el modelo rellenó de forma internamente contradictoria.
El host no debe tratarlas como prueba.

## Simplificación propuesta, no implementada

Mantener:

```text
action, reason
evidence_A, evidence_B
visual_difference
alternative_A, alternative_B
public_question
```

Las asociaciones C1/I1-C2/I2 permanecen fijas en host y no necesitan ser
regeneradas. La permanencia, exclusividad, referente y perspectiva deben decidirse
en revisión independiente, no mediante autoetiquetas del mismo modelo.

Esta propuesta no se implementa en DQ-DEV.6.68.

## Paquete humano ciego

```text
/tmp/opencode/dq-dev668-h37-review-v1/blind/
```

La fase ciega contiene solo:

- VIEW-A.jpg;
- VIEW-B.jpg;
- instrucciones y formulario.

No contiene query ID, candidatos, ranks, scores, descripción, outputs Qwen o GT.
El lineage privado está separado.

Identidades finales:

```text
blind package: f9cef9134a1646537f9a33a038e1dcdb0362ff7047dc48cc0d6e12f00274d67b
review template: 306525a4a1773e1abf374ab84d833d02f2198c3484047d83c899a74784e30d88
private lineage: ab4d1295466fc1008e6be4ede078a4ca5db64e1a526a1577973f7bad86f22b2a
manifest: 4f9aea1c65508c5ddb31501a42a071a31271c634043bd6dc93ae7435610f084f
```

El revisor debe registrar por diferencia:

- evidencia positiva A/B;
- mismo referente;
- permanencia;
- observabilidad;
- dependencia de perspectiva;
- coexistencia;
- incertidumbre;
- utilidad discriminativa potencial.

## Próximo paso

Completar la revisión humana ciega. Solo entonces:

- A: si aparece una diferencia permanente clara, preparar una última revisión
  Direct V2 con hipótesis concreta y una sola inferencia futura;
- B: si no hay diferencia suficiente, abandonar H37 como caso de depuración;
- C: si persiste incertidumbre, no ejecutar más GPU y seleccionar otro caso o
  avanzar a comparación metodológica con DQ-Pilot.

No se ejecutó GPU en esta fase.
