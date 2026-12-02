# D107.1: criterios corregidos de grounding visual

## Cambios respecto a D107

D107 exigía paso de cebra visible en I1 e I2 para aceptar. Ese criterio confundía
grounding bilateral con discriminación. D107.1 separa:

- estado del objeto por imagen;
- fiabilidad;
- oclusión/no verificabilidad;
- contradicción;
- base de discriminación;
- respondibilidad in situ;
- presuposición lingüística.

No modifica D107 ni D106.1.

## Estados visuales

- `visible`: evidencia positiva observable.
- `verified_absent`: la vista/calidad permiten afirmar ausencia.
- `unverifiable`: no puede decidirse; nunca equivale a ausencia.
- `occluded`: objeto potencialmente fuera de vista/oculto; no ausencia.
- `contradictory`: evidencia incompatible explícita, solo usable con fiabilidad
  suficiente y justificación.

## Bases de discriminación

- presencia frente a ausencia verificable;
- relación espacial diferente;
- atributo visual diferente;
- contradicción fiable;
- evidencia compartida no discriminativa;
- ninguna/no verificable.

Dos imágenes con el paso visible y la misma firma no discriminan por sí solas. Sí
pueden discriminar si muestran relaciones espaciales o atributos distintos.

## Pregunta real

«¿Dónde está el paso de cebra?» solicita una localización/relación espacial, no una
respuesta binaria de presencia. No debe transformarse en «¿hay un paso?» sin
registrar cambio semántico.

Para aceptarla, al menos una vista debe aportar una relación espacial observable y
la diferencia debe ser respondible desde la posición del usuario. Una relación
solo válida dentro del encuadre fotográfico no basta.

## Aceptación

Se exige:

- evidencia suficiente para el tipo de pregunta;
- discriminación humana `supported`;
- respondibilidad in situ `yes`;
- presuposición `pass`;
- base discriminativa distinta de none/unverifiable/shared-only;
- justificación humana.

Para presencia/ausencia: una visible y otra `verified_absent` fiable puede bastar.
Unverifiable/occluded nunca pueden ocupar el lado de ausencia.

## Paquete

Ruta: `/tmp/opencode/d1071-grounding-review-d1061-v1/`.

- ID: `d1071-review-package-sha256-d9d286c23b029964cd80123889a42974d0f3df047fe0637f1b9359f1ddae99ad`.
- Padre D107: `d107-review-package-sha256-bf75a57fc9e627094104d9f54cbd820928b4e30fc9cfab1fbefdf760c3df3c60`.
- I1/I2: copias byte-exactas.
- Estado: `pending_human_review`.

## Resultado humano confirmado

- Revisor: `autor-tfg`.
- UTC: `2026-11-17T09:41:51Z`.
- I1: `unverifiable`, fiabilidad limitada, sin ausencia reclamada.
- I2: `visible`, fiabilidad suficiente; paso en primer plano fotográfico, pero
  relación no demostrada para responder in situ.
- Discriminación: `unsupported`.
- Base: `unverifiable`.
- Evidencia: `insufficient` para la pregunta espacial.
- Respondibilidad in situ: `uncertain`.
- Presuposición: `fail`.
- Decisión: `reject`.

Justificación: la diferencia visual entre I1 e I2 no demuestra una diferencia de
relaciones espaciales; I1 no permite afirmar ausencia fuera del campo de visión y
la pregunta presupone existencia. Review SHA-256:
`42aa40ad02a642bdaaa1447920cb5096d836cc93a6b22f4f7120a02c761bc107`.

## Instrucciones

1. Abrir I1 e I2 del subdirectorio `media/` sin consultar GT, rankings o IDs
   reales.
2. Clasificar cada imagen con `evidence_state`, `reliability`, oclusión y relación
   observable.
3. Elegir `question_type=spatial_location` para la pregunta actual.
4. Indicar la base de discriminación real o `unverifiable`.
5. Valorar respondibilidad in situ y presuposición.
6. Añadir justificación y pseudónimo/UTC.
7. Cambiar `status=reviewed` y decisión.
8. Validar con `scripts/validate_d1071_grounding_review.py`.

No convertir ausencia de detección en `verified_absent`. Si hace falta reescribir
la pregunta, registrar otra decisión humana; no reinterpretarla como transformación
automática D107.

## Limitaciones

La revisión sigue basada en cámaras proxy, no perspectiva del observador. Dos
revisores independientes serían preferibles antes de una decisión científica.
