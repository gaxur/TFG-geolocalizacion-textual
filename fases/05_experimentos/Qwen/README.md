# Experimentos de Qwen textual

## 1. Objetivo

Evaluar si la interpretación de una descripción española preserva los objetos, relaciones y atributos relevantes para la recuperación.

## 2. Funcionalidad

Comparar el texto producido, la versión admitida y la secuencia exacta que recibe el codificador.

## 3. Modelo, versión y procedencia

Los controles de Qwen se vinculan al [perfil textual](../../04_integracion_ia/Qwen/README.md). Cada serie documenta su revisión y sus condiciones de inferencia.

## 4. Características técnicas

La unidad de análisis puede ser un tramo de evidencia, una oración o el estado acumulado. Declarar la unidad antes de agregar resultados.

## 5. Arquitectura

La normalización precede a la validación. Solo un estado admitido puede alimentar el siguiente pase de CrossText2Loc.

## 6. Fundamentos

Un texto más fluido puede perder una condición de visibilidad. El control de identidad textual se complementa con la comprobación de significado.

## 7. Algoritmos y fórmulas

Comparar las unidades en su orden, asociar cada una a su fragmento de origen y cotejar después todos los identificadores de CLIP.

## 8. Implementación del TFG

### 9 de diciembre de 2026 · Qwen segmentado en GB10

El contraste de H37 conservó E0 y la respuesta literal E1 de desarrollo. Selló una operación nueva con el prompt Flexible v5, el worker vigente y el perfil GB10 BF16 con SDPA. Dos preparaciones fueron rechazadas antes de inicializar CUDA, primero por un origen de montaje sin resolver y después por un módulo ausente. La vista corregida verificó las importaciones dentro del aislamiento con cero cargas de pesos. Comprobación de importaciones (evidencia local) · Alcance de inferencia (evidencia local).

La inferencia real generó 26 tokens con EOS en 7,97 s. La revisión CPU del recibo encontró «históricos» y tres proposiciones fieles sobre los edificios, los balcones y los locales. DQ56 selló `STOPPED_MEMORY` durante el cierre por PSI global repetido. El recibo acredita la retirada del cgroup y la liberación de CUDA. El despacho duró 52,52 s. El resultado tiene valor diagnóstico y el expediente conserva cero readmisiones, cero ejecuciones CT2L nuevas y cero filas oficiales. Revisión semántica y liberación (evidencia local) · Despacho (evidencia local) · Regresión CPU (evidencia local).

## 9. Entradas y salidas

Se parte del literal español y de las respuestas disponibles al cerrar ese turno. Registrar la generación nativa, el texto finalmente admitido y los motivos de cualquier descarte.

## 10. Integración

<a id="docs-phase5_textual_variants"></a>

<a id="docs-phase5_textual_variants-f51-observaciones-madrileñas-y-variantes-textuales"></a>

### F5.1: observaciones madrileñas y variantes textuales

<a id="docs-phase5_textual_variants-alcance-y-estado"></a>

#### Alcance y estado

F5.1 prepara contratos, validación y protocolo para recoger observaciones con
ground truth y comparar cuatro representaciones textuales:

- `es_original`;
- `es_cartographic`;
- `en_conventional`;
- `en_toponym_preserved`.

No genera traducciones, no ejecuta inferencia y no modifica el MVP. Tampoco
implementa LLM, extracción automática, preselección OSM, filtrado, reranking,
fusión de scores, fusión de coordenadas ni fine-tuning.

La preselección OSM permanece expresamente en
`standby_pending_tutor_decision` hasta hablarlo con el tutor.

<a id="docs-phase5_textual_variants-arquitectura-compatible-con-f43"></a>

#### Arquitectura compatible con F4.3

F4.3 continúa siendo la única fuente de observaciones, particiones, procedencia y
ground truth. Su contrato `f4-query-dataset-v1` es content-addressed y no se
modifica. F5.1 añade un sidecar que lo referencia por `dataset_id`, SHA-256 y
`query_id`:

```text
F4.3 query dataset
  ├── descripción original
  ├── procedencia
  ├── location_id y derivation_group_id
  ├── partición
  └── ground truth y asignación F1
          │
          └── ID + SHA-256 + query_id
                    ↓
F5.1 textual variants sidecar
  ├── topónimos y spans
  ├── orientación opcional
  └── cuatro variantes relacionadas
```

Archivos:

| Recurso | Ruta |
|---|---|
| Schema | `schemas/f5_textual_variant_dataset.schema.json` |
| Identidad y validación | `src/tfg_phase0/f5_textual_variants.py` |
| Plantilla vacía | `fases/05_experimentos/Qwen/config/madrid_f51_textual_variants_template.json` |
| CLI | `fases/05_experimentos/Qwen/Analisis/validate_f5_textual_variants.py` |
| Tests | `fases/05_experimentos/Qwen/tests/test_phase5_textual_variants.py` |

La plantilla tiene cero observaciones porque el borrador F4.3 actual solo
contiene sondas técnicas inglesas. No se fabrican observaciones españolas,
traducciones ni coordenadas para aparentar un dataset completo.

<a id="docs-phase5_textual_variants-recogida-de-una-observación"></a>

#### Recogida de una observación

<a id="docs-phase5_textual_variants-preparación"></a>

##### Preparación

1. Fijar instrucciones y versión antes de recoger evaluación.
2. Elegir una posición dentro de la bbox sin seleccionar el punto a partir del
   ranking del modelo.
3. Asignar un `location_id` independiente de los candidate IDs.
4. No mostrar OSM, imágenes de la galería, candidatos ni resultados al
   participante de una observación `human_in_situ`.
5. Obtener consentimiento y aplicar la política de datos aprobada.

<a id="docs-phase5_textual_variants-descripción-original"></a>

##### Descripción original

Registrar en F4.3:

- `query_id` estable;
- `location_id`;
- `derivation_group_id` compartido por todos los derivados;
- texto español íntegro, sin sustituirlo por una versión limpiada;
- `language: es`;
- `source_type` y si es observación independiente;
- instrucciones y fecha de recogida;
- ambigüedad y notas.

Procedencias permitidas por F4.3:

| Procedencia | Uso |
|---|---|
| `human_in_situ` | Requerida para una evaluación humana independiente |
| `osm_map_observed` | Desarrollo al observar cartografía; no mezclar con in situ |
| `synthetic` | Fixture o dato artificial identificado |
| `model_assisted` | Texto asistido, con modelo/instrucciones documentados |
| `technical_probe` | Comprobación técnica sin pretensión empírica |
| `existing_dataset` | Importación con procedencia y permisos |

<a id="docs-phase5_textual_variants-ground-truth"></a>

#### Ground truth

El ground truth es la posición del observador o el punto definido previamente
por el protocolo, nunca el centro de un objeto mencionado. Debe capturarse antes
de inspeccionar el ranking y registrar:

- latitud y longitud WGS84;
- `crs: EPSG:4326`;
- método de captura;
- precisión estimada en metros;
- método de validación;
- estado `pending`, `validated` o `rejected`;
- asignación recalculada al catálogo mediante F4.3.

No se completa parcialmente una referencia pendiente. Una referencia validada
debe incluir precisión, método y asignación. Los estados posibles de cobertura
son `assigned`, `boundary_ambiguous`, `accuracy_insufficient`,
`outside_catalog_coverage` y `outside_region`.

La asignación se calcula por separado para 25 m y 50 m. Una celda de 25 m no
garantiza error inferior a 25 m.

<a id="docs-phase5_textual_variants-topónimos"></a>

#### Topónimos

F5.1 anota manualmente una mención sin buscarla todavía en OSM:

```json
{
  "mention": "Plaza Mayor",
  "span": {"start": 15, "end": 27},
  "entity_type": "square",
  "name_kind": "proper_name",
  "aliases": ["Plaza Mayor de Madrid"],
  "annotation_provenance": "manual",
  "review_status": "reviewed"
}
```

`span.start` es inclusivo y `span.end` exclusivo sobre el texto original. El
validador comprueba que `text[start:end]` sea exactamente `mention` y rechaza
spans duplicados o solapados.

`proper_name` identifica nombres como `Plaza Mayor`, `Gran Vía` o `Puerta del
Sol`. `generic_expression` identifica frases como `una plaza grande` o `una
avenida`. No se detectan topónimos solo por mayúsculas. Los alias pueden conservar
formas conocidas; una futura resolución deberá considerar `name`, `name:es`,
`name:en`, `alt_name` y otras variantes, pero F5.1 no consulta OSM.

<a id="docs-phase5_textual_variants-orientación-opcional"></a>

#### Orientación opcional

La orientación puede estar `absent`, `reported` o `verified`. Puede declarar:

- un cardinal: norte, noreste, este, sureste, sur, suroeste, oeste o noroeste;
- o un rumbo entre 0 y menos de 360 grados, medido en sentido horario desde el
  norte verdadero;
- método y procedencia;
- incertidumbre en grados;
- estado de verificación;
- presencia de relaciones relativas en el texto.

No se permiten a la vez cardinal y rumbo. Una orientación ausente no puede
contener valores. `derecha`, `izquierda`, `delante` o `detrás` se conservan como
relaciones egocéntricas y no se convierten a cardinales sin orientación adicional
justificada.

Ejemplo verificado:

```json
{
  "status": "verified",
  "cardinal": "north",
  "bearing_degrees": null,
  "bearing_convention": null,
  "method": "compass",
  "uncertainty_degrees": 5.0,
  "provenance": "observer_measurement",
  "verification_status": "verified",
  "relative_relations_present": true,
  "notes": "La relación derecha se conserva; no se reescribe automáticamente."
}
```

<a id="docs-phase5_textual_variants-variantes-textuales"></a>

#### Variantes textuales

Cada observación contiene exactamente cuatro slots en este orden. Excepto
`es_original`, pueden permanecer `pending`:

| Variante | Idioma | Regla |
|---|---|---|
| `es_original` | es | Copia exacta del texto F4.3; nunca se sobrescribe |
| `es_cartographic` | es | Reescritura manual centrada en elementos potencialmente cartográficos |
| `en_conventional` | en | Traducción convencional, registrando método/herramienta |
| `en_toponym_preserved` | en | Traducción que mantiene literalmente topónimos propios revisados |

Cada variante registra ID, estado, texto, método, herramienta/modelo, versión,
configuración o prompt, revisión, tiempo de transformación y elementos
conservados, eliminados, modificados o protegidos.

En F5.1 no se ejecuta ningún traductor. Los métodos automáticos existen en el
contrato para trazabilidad futura, no como funcionalidad implementada. Una
variante `pending` debe tener texto, ID, herramienta, tiempo y anotaciones nulos o
vacíos; el validador rechaza contenido fabricado.

La variante cartográfica puede conservar calles, intersecciones, plazas,
parques, edificios, formas y relaciones espaciales. Toda eliminación se registra.
No se asume que retirar colores, carteles o fachadas mejore el ranking.

<a id="docs-phase5_textual_variants-plantilla-de-una-observación"></a>

##### Plantilla de una observación

El siguiente fragmento es estructural y utiliza placeholders; no debe copiarse
como dato real. Primero se añade y valida la observación española en F4.3. Luego
se calcula `source_input_sha256` con la implementación F5.1 y se incorpora al
sidecar:

```json
{
  "source_query_id": "<query_id-f43>",
  "source_input_sha256": "<sha256-del-input-f43>",
  "partition": "development",
  "location_id": "<location_id-f43>",
  "derivation_group_id": "<derivation_group_id-f43>",
  "toponyms": [],
  "orientation": {
    "status": "absent",
    "cardinal": null,
    "bearing_degrees": null,
    "bearing_convention": null,
    "method": null,
    "uncertainty_degrees": null,
    "provenance": null,
    "verification_status": "not_applicable",
    "relative_relations_present": false,
    "notes": null
  },
  "variants": [
    {
      "variant_id": "<query_id-f43>-es-original-v1",
      "kind": "es_original",
      "status": "reviewed",
      "text": "<copia exacta del texto español F4.3>",
      "language": "es",
      "generation": {
        "method": "original",
        "tool_or_model": "manual",
        "version": "v1",
        "configuration_or_prompt": "copy-from-f43",
        "transformation_time_ms": null
      },
      "review_status": "reviewed",
      "transformations": ["preserve_original"],
      "preserved_elements": [],
      "removed_elements": [],
      "modified_elements": [],
      "protected_toponyms": []
    },
    {
      "variant_id": null,
      "kind": "es_cartographic",
      "status": "pending",
      "text": null,
      "language": "es",
      "generation": {
        "method": "pending",
        "tool_or_model": null,
        "version": null,
        "configuration_or_prompt": null,
        "transformation_time_ms": null
      },
      "review_status": "pending",
      "transformations": [],
      "preserved_elements": [],
      "removed_elements": [],
      "modified_elements": [],
      "protected_toponyms": []
    },
    {
      "variant_id": null,
      "kind": "en_conventional",
      "status": "pending",
      "text": null,
      "language": "en",
      "generation": {
        "method": "pending",
        "tool_or_model": null,
        "version": null,
        "configuration_or_prompt": null,
        "transformation_time_ms": null
      },
      "review_status": "pending",
      "transformations": [],
      "preserved_elements": [],
      "removed_elements": [],
      "modified_elements": [],
      "protected_toponyms": []
    },
    {
      "variant_id": null,
      "kind": "en_toponym_preserved",
      "status": "pending",
      "text": null,
      "language": "en",
      "generation": {
        "method": "pending",
        "tool_or_model": null,
        "version": null,
        "configuration_or_prompt": null,
        "transformation_time_ms": null
      },
      "review_status": "pending",
      "transformations": [],
      "preserved_elements": [],
      "removed_elements": [],
      "modified_elements": [],
      "protected_toponyms": []
    }
  ],
  "notes": null
}
```

Después de sustituir los placeholders angulares hay que recalcular `dataset_id`.
No se editan a mano ni el hash del input ni el ID content-addressed.

<a id="docs-phase5_textual_variants-particiones-y-fugas"></a>

#### Particiones y fugas

- F5.1 no asigna particiones nuevas: debe coincidir con F4.3.
- Todas las variantes heredan `location_id`, `derivation_group_id` y partición.
- Una ubicación o grupo derivado no puede cruzar desarrollo/evaluación.
- Duplicados textuales entre observaciones de particiones distintas se rechazan.
- Traductores, prompts y reglas se seleccionan solo con desarrollo.
- La partición final se congela antes de generar rankings de evaluación.
- El ground truth no se utiliza para generar, seleccionar o reordenar rankings.

<a id="docs-phase5_textual_variants-comparación-emparejada-posterior"></a>

#### Comparación emparejada posterior

`paired_variant_plan()` devuelve los pares de variantes revisadas de cada
observación. Solo prepara IDs; no ejecuta inferencia ni fusiona resultados.

Al ejecutar F5.2 deben permanecer constantes checkpoint, encoder, galería,
embeddings, ranking exhaustivo, desempate, K, observaciones y ground truth. Cada
variante genera un ranking independiente. Se compararán 25 m y 50 m por separado.

Métricas de precisión cuando exista ground truth:

- Recall@1/5/10;
- error Haversine Top-1;
- distancia mínima Top-K;
- GeoRecall@K a umbrales fijados;
- media, mediana y percentiles con muestra suficiente;
- mejoras, empeoramientos, empates y latencia adicional por observación.

Métricas de estabilidad:

- coincidencia Top-1;
- solapamiento y Jaccard Top-K;
- distancia entre Top-1 de variantes;
- cambio de rango de candidatos compartidos;
- margen `score_top1 - score_top2`.

La dispersión espacial queda definida como la **media de distancias Haversine de
los candidatos Top-K al medoide Top-K**, donde el medoide es el candidato que
minimiza la suma de distancias al resto. Se expresa en metros, depende de K y no
es error geográfico ni confianza.

Entre galerías no se comparan candidate IDs. El acuerdo 25 m/50 m se estudia
mediante distancias WGS84 o una correspondencia geométrica definida. No se
fusionan scores ni coordenadas. Reciprocal Rank Fusion y consenso quedan como
experimentos futuros sin autorización para modificar la predicción.

<a id="docs-phase5_textual_variants-validación"></a>

#### Validación

Plantilla actual:

```bash
.venv-geo/bin/python -m fases.05_experimentos.Qwen.Analisis.validate_f5_textual_variants \
  --dataset fases/05_experimentos/Qwen/config/madrid_f51_textual_variants_template.json \
  --source-query-dataset config/madrid_f43_query_dataset_draft.json
```

Para imprimir comparaciones disponibles:

```bash
.venv-geo/bin/python -m fases.05_experimentos.Qwen.Analisis.validate_f5_textual_variants \
  --dataset <sidecar-f51.json> \
  --source-query-dataset <dataset-f43.json> \
  --manifest <manifest-f1.json> \
  --print-paired-plan
```

El resumen informa observaciones, particiones, estados de referencia, cobertura,
topónimos propios, variantes pendientes/revisadas, completitud y disponibilidad
de métricas. La plantilla actual devuelve cero observaciones y
`precision_metrics_available: false`; no es un resultado empírico.

<a id="docs-phase5_textual_variants-continuación-en-f52-y-f53"></a>

#### Continuación en F5.2 y F5.3

F5.2 implementa la infraestructura de transformación y rankings independientes,
documentada en [PHASE5_TEXT_TRANSFORMATION.md](../../04_integracion_ia/Qwen/README.md#04-integracion-ia-phase5_text_transformation).
La inferencia real Qwen y los rankings derivados siguen pendientes de disponer
de pesos autorizados y observaciones revisadas. No debe elegirse traductor o
prompt con la evaluación final.

F5.3 implementa la infraestructura de extracción automática de topónimos,
categorías, objetos, relaciones, atributos, negaciones y orientación explícita,
documentada en
[PHASE5_GEOGRAPHIC_EXTRACTION.md](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md#04-integracion-ia-phase5_geographic_extraction). La inferencia
real se ejecutó, pero su cumplimiento contractual fue insuficiente para integrar
el componente automáticamente.

La preselección, filtrado o reranking OSM sigue en stand-by hasta decisión del
tutor. F3 puede utilizarse posteriormente para análisis de objetos alrededor de
candidatos, pero F5.1 no lo ejecuta ni modifica el ranking CrossText2Loc.

## 11. Configuración

Fijar la política de segmentación, las instrucciones, el contexto y los límites de generación. Anotar si se usa una rama convencional o cartográfica.

## 12. Dependencias

Los contrastes de recuperación requieren la misma revisión de tokenizador y galería. Los ensayos de fidelidad solo necesitan la entrada, la salida y el soporte textual pertinente.

## 13. Dispositivo y justificación

Distinguir la inferencia GB10 de la reconstrucción en CPU sobre resultados conservados. Comparar las liberaciones antes de sumar tiempos.

## 14. Optimizaciones

La segmentación puede reducir ambigüedades locales. El coste debe contabilizar todos los segmentos de cada descripción.

## 15. Problemas encontrados

La restricción de vocabulario por sí sola puede dejar pasar una perspectiva añadida o una omisión de visibilidad.

## 16. Soluciones

### Fidelidad de las unidades de desarrollo

El comparador candidato de visibilidad recuperó un E0 completo en CPU. En H31 Qwen perdió la visibilidad y en H26 añadió claridad y perspectiva pese a la restricción superficial del decodificador. Ambos casos prospectivos conservaron su fallo antes de CT2L. La restricción del decodificador V02 se descarta. Cotejo íntegro del caso recuperable (evidencia local) · Control de H31 (evidencia local) · Control de H26 (evidencia local).

V6 exige correspondencia entre cada unidad y su fragmento de origen y conserva la asociación de atributos. Admitió el E0 archivado de H29 en replay y el E0 breve de control de H34 en ejecución real. En los cuatro textos prospectivos H30, R-D4B2, H32 y H35 se obtuvo salida nativa sin veto, seguida de abstención del cotejo. [Registros y tiempos](../../../docs/EXPERIMENTS.md#2026-12-09--contraste-por-cláusulas-y-referente-explícito).

El clasificador Qwen en sombra admitió 1/6 traducciones fieles y 0/6 alteradas. En CPU, el análisis nominal recíproco Apertium produjo las mismas 24 decisiones que v6 en dos contrastes. Se mantiene una inferencia Qwen por estado y se conserva la abstención ante significado o atribución sin verificar. Clasificador (evidencia local) · Control CPU (evidencia local).

## 17. Experimentos

<a id="05-experimentos-description_length_experiments"></a>

<a id="05-experimentos-description_length_experiments-experimentos-de-longitud-de-descripción"></a>

### Experimentos de longitud de descripción

<a id="05-experimentos-description_length_experiments-alcance-congelado"></a>

#### Alcance congelado

El manifest canónico está en
`results/generated/description-length-experiments/manifest.json` y tiene SHA-256
`cfd54ee90ec80baac1dc076fbf5b3d2428a02932a5e26262b120055707fe4bbf`.
Contiene 24 variantes pareadas y 48 condiciones preparadas, no autorizadas ni
ejecutadas.

| Longitud | Intervalo | Variantes | Palabras observadas | Tokens CLIP observados |
|---|---:|---:|---:|---:|
| Corta | 15–30 | 8 | 21–24 | 38–49 |
| Media | 45–70 | 8 | 49–53 | 91–107 |
| Larga | 85–120 | 8 | 89–105 | 168–207 |

Los tokens se contaron con `clip.tokenize`, contexto 300, incluyendo SOT/EOT,
sin cargar pesos ni ejecutar Qwen o CT2L.

<a id="05-experimentos-description_length_experiments-procedencia"></a>

#### Procedencia

- H26, H27, H28, H29, H31, H33, H36 y H37 son development.
- La variante larga es exactamente la descripción oficial congelada.
- Corta y media seleccionan únicamente hechos de esa descripción oficial.
- No se consultaron imagen, ranking, GT, H38–H61 ni resultados VLM para redactar.
- Los textos oficiales y sus hashes no se modificaron.
- Las sesiones usan IDs `X-HXX-short`, `X-HXX-medium` y `X-HXX-long`.

<a id="05-experimentos-description_length_experiments-estrategias"></a>

#### Estrategias

El nombre `literal_conversion` no existe en el código. La implementación real y
congelada es `literal_concatenation`, mediante `build_canonical_query` y política
`literal-clarifications-newest-first-300-v1`. La otra estrategia es
`translate_en_cartographic`, prompt `f53b-text-transform-v2` y revisión humana
obligatoria.

Cada una de las 24 variantes tiene dos condiciones sobre `madrid-50m`, 253
candidatos, coseno exhaustivo y desempate por ID. Ninguna condición se ha
ejecutado. La autorización lote permanece pendiente en
`config/dialogue_length_experiments_authorization.request.json`.

<a id="05-experimentos-description_length_experiments-tabla-de-variantes"></a>

#### Tabla de variantes

La tabla exacta de identificador, texto, palabras, tokens, hashes, imagen y
procedencia se encuentra en el array `variants` del manifest. Se genera de forma
determinista con:

```bash
python fases/05_experimentos/Qwen/scripts/prepare_description_length_experiments.py \
  --cohort /ruta/al/checkout-experimental/results/generated/dialogue-development-h26-h37-v3/cohort.json \
  --output results/generated/description-length-experiments
```

El frontend obtiene ese mismo manifest desde `GET /api/v1/dialogue/variants` y
no mantiene una copia divergente.

## 18. Resultados positivos y negativos

### Criterio de interpretación · desarrollo exterior

Se cotejan por turno el original español, el inglés nativo, el texto admitido, sus tramos de evidencia y cada ID de CLIP. La pareja de control de ocho estados preservó texto e IDs al corregir el aviso de anchura aproximada. El control ordinario posterior de C3 incorporó dos respuestas informativas y una abstención. Los síntomas históricos de omisión, contradicción y perspectiva se mantienen como regresiones. Una abstención puede mantener la entrada. La coincidencia del número de tokens por sí sola no prueba equivalencia. El ensayo histórico de E0 secuencial requiere su imagen y tokenizer específicos.

[Implementación y reproducción](../../04_integracion_ia/Qwen/README.md) · [Perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md) · [Registro con procedencia](../../../docs/EXPERIMENTS.md). Los antecedentes se interpretan con las versiones y particiones de cada ensayo.

## 19. Limitaciones

Una pareja que conserva los tokens verifica ese recorrido concreto. Para comparar precisión hay que conservar los fallos anteriores a la recuperación.

## 20. Ejecución y reproducción

Reabrir la serie por su identificador, comprobar la entrada y el resultado nativo, alinear los fragmentos y contrastar el texto que efectivamente entró en CT2L.

Los [programas históricos de este componente](scripts) se invocan desde la raíz. Para consultar los parámetros de [`create_f52_technical_fixture.py`](scripts/create_f52_technical_fixture.py) ejecutar `python -B -m fases.05_experimentos.Qwen.scripts.create_f52_technical_fixture --help`. El [índice de movimientos](../../06_analisis_documentacion/Reproducibilidad/rutas.csv) conserva las rutas de las revisiones anteriores.

## 21. Evidencias

### Procedencia de los ensayos históricos

Los siguientes títulos identifican informes anteriores. Las decisiones vigentes figuran al principio de esta página. El [inventario de restauración](../../06_analisis_documentacion/Reproducibilidad/README.md) permite recuperar tablas, comandos, errores y permisos caducados por su ruta original en `previo.tgz`. Un permiso archivado carece de vigencia operativa.

<details>
<summary>Índice de 4 fuentes y su huella SHA-256 abreviada</summary>

- <a id="hist-freetext-e1-qwen-failure-audit"></a>Auditoría del fallo E1 Qwen residente · `FREETEXT_E1_QWEN_FAILURE_AUDIT.md` · `bf5f9519b10f`
- <a id="hist-freetext-failure-modes-audit"></a>Auditoría integral de fallos FreeText application · `FREETEXT_FAILURE_MODES_AUDIT.md` · `48b556fbef21`
- <a id="hist-phase4-linguistic-robustness"></a>F4.5: robustez lingüística técnica de CrossText2Loc · `PHASE4_LINGUISTIC_ROBUSTNESS.md` · `24781a1d386c`
- <a id="hist-checkpoint-1210-punto-3"></a>Checkpoint del 10 de diciembre de 2026 · Qwen · `CHECKPOINT_1210_PUNTO_3.md` · `88a96027cc32`

</details>
