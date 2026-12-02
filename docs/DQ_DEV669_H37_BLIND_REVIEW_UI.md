# DQ-DEV.6.69: interfaz local de revisión ciega H37

## Resultado

```text
H37_BLIND_HUMAN_REVIEW_UI_READY
```

Se creó una interfaz HTML autocontenida dentro del paquete ciego temporal. No
modifica el frontend principal y no ejecuta modelos.

## Ruta

```text
/tmp/opencode/dq-dev668-h37-review-v1/blind/review.html
```

SHA-256:

```text
b80f43599d6b57e500ef5b7c53737881aa9ee88cd6dd0b58af2fa45981f36685
```

## Abrir la interfaz

Desde una terminal:

```bash
python -m http.server 8769 \
  --bind 127.0.0.1 \
  --directory /tmp/opencode/dq-dev668-h37-review-v1/blind
```

Después abrir:

```text
http://127.0.0.1:8769/review.html
```

No se recomienda abrir el HTML con `file://`: el servidor local mantiene rutas de
imágenes y CSP de forma reproducible.

## Uso

1. Inspecciona VIEW-A y VIEW-B sin consultar contexto externo.
2. Pulsa una imagen para ampliarla; vuelve a pulsar para cerrar.
3. Registra la adecuación técnica de cada vista.
4. Añade cero o varias diferencias candidatas.
5. Para cada diferencia describe evidencia positiva bilateral, referente común,
   incompatibilidad, permanencia, observabilidad, perspectiva, coexistencia e
   incertidumbre.
6. Elige A, B o C:
   - A: diferencia permanente clara;
   - B: no existe evidencia suficiente;
   - C: no puede decidirse con seguridad.
7. Introduce pseudónimo/revisor y notas.
8. Pulsa `Exportar revisión JSON`.

No es obligatorio encontrar una diferencia.

## Exportación

Nombre descargado:

```text
dq-dev669-h37-human-review.json
```

Ruta habitual:

```text
~/Downloads/dq-dev669-h37-human-review.json
```

El navegador puede usar otra carpeta de descargas. La UI no escribe en el
repositorio ni en el paquete original.

El JSON conserva:

- versión del formulario;
- SHA-256 del paquete ciego;
- estado `draft` o `reviewed`;
- revisor y fecha;
- diferencias;
- decisión A/B/C;
- `automatic_approval=false`.

No contiene GT ni lineage privado.

## Validar el export

```bash
python scripts/validate_dq_dev669_h37_review.py \
  --blind-root /tmp/opencode/dq-dev668-h37-review-v1/blind \
  --review "$HOME/Downloads/dq-dev669-h37-human-review.json"
```

Resultados posibles:

```text
VALID_DRAFT
VALID_REVIEWED
```

La decisión A solo valida si existe al menos una diferencia con:

- evidencia positiva A y B;
- mismo referente e incompatibilidad explicados;
- permanencia y observabilidad `yes` en ambos lados;
- perspectiva `safe`;
- coexistencia `no`;
- potencial discriminativo `yes`.

B y C no obligan a inventar diferencias, pero exigen una nota general.

## Blinding

La fase HTML contiene solo:

- píxeles VIEW-A/VIEW-B;
- instrucciones;
- campos de revisión.

No contiene query ID, candidatos, ranks, scores, descripción, outputs Qwen, IDs
Mapillary o GT. El lineage privado continúa en un archivo físicamente separado.

## Pruebas

- export parcial/draft;
- decisión A completa e incompleta;
- decisiones B y C sin diferencias forzadas;
- package SHA incorrecto;
- aprobación automática prohibida;
- blinding;
- imágenes byte-exactas;
- JavaScript `node --check`;
- smoke HTTP de HTML, VIEW-A y VIEW-B.

Resultado relacionado: `12 passed`.

## Próximo paso

Completar y exportar la revisión. Tras validarla:

- A permite diseñar una hipótesis visual concreta para una futura pregunta;
- B descarta H37 como caso de depuración;
- C mantiene el bloqueo y recomienda otro caso o la comparación con DQ-Pilot.

La revisión no aprueba automáticamente ninguna pregunta ni ejecuta GPU/CT2L.
