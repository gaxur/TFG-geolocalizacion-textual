# F5.4: Ground Truth de Madrid y evaluación geográfica

## Protocolo factorial definitivo

**Evaluación de geolocalización textual mediante descripciones sintéticas
fundamentadas en evidencias visuales reales y un observador simulado.**
La autorización del titular del 30 de noviembre de 2026 abarca tanto
las seis ubicaciones independientes de calibración como las 50 definitivas.
La descripción y las respuestas de Codex se registran como sintéticas.
Los procedimientos anteriores de recogida humana y doble revisión se
conservan como antecedentes. La admisión vigente se rige por este apartado.

El diseño aprobado utiliza **50 descripciones de 50 ubicaciones independientes**,
una por ubicación. Cada texto se reutiliza en las ocho variantes de un diseño
factorial completo 2³, para 50 pruebas por variante y **400 ejecuciones**.
Qwen textual y CrossText2Loc son obligatorios. Los factores ON/OFF son
DialogueVPR iterativo Flexible, verificador OSM y VLM. El orden de los módulos
activos es DialogueVPR → OSM → VLM después de Qwen y CT2L E0. La recuperación
CT2L es exhaustiva sobre la galería ampliada de 50 m y conserva los cosenos.
La reserva es N = 50 y ambos cortes son K_dialogue = 10 y K_output = 10.

| Región | Cortas | Medias | Largas | Total |
|---|---:|---:|---:|---:|
| Centro de Madrid | 8 | 9 | 8 | 25 |
| Parque del Retiro | 8 | 9 | 8 | 25 |
| Total | 16 | 18 | 16 | 50 |

El reparto está confirmado. Los criterios de longitud se cierran antes de
redactar las descripciones definitivas. Las 400 filas sintéticas verifican el producto
cartesiano y el emparejamiento. La independencia geográfica y de procedencia se
comprobará en la cohorte definitiva. Los límites de inclusión, el tratamiento
de fallos y la política de reutilización se fijarán antes de ejecutar.

La evaluación usa un **observador simulado informado por evidencias de
referencia**. De los 400 recorridos, 200 activan DialogueVPR y pueden consumir hasta
600 respuestas de Codex. El custodio vincula el expediente de observación a la
referencia real antes de la campaña. El recuperador y los módulos de ranking
carecen de acceso a dicha referencia. El evaluador accede al sidecar después
del sellado. [Protocolo del observador](FACTORIAL_SIMULATED_OBSERVER.md).

Se informarán Recall@K, GeoRecall@K, errores geográficos y cobertura de reserva,
junto con fallos, disponibilidad fotográfica y latencia por módulo. Los
contrastes usan 50 bloques pareados por ubicación y registran efectos de los
tres factores e interacciones. Las 400 filas no son observaciones independientes
entre sí. La campaña definitiva y cualquier apertura de referencias selladas
requieren autorización expresa. La auditoría de la documentación técnica
de las seis fases es una condición previa a solicitar esa autorización.
[Contratos del factorial](TFG_COMPLETION_ROADMAP.md#interfaces-para-el-factorial-definitivo) ·
[Auditoría documental](TFG_COMPLETION_ROADMAP.md#auditoría-documental-obligatoria-antes-de-la-campaña).

### Admisión de referencias y textos sintéticos

1. El custodio usa el marco sellado, semilla 20261129 y reservas en el
   orden existente. Una fuente remota aporta evidencia cuando corresponde
   al punto observado y a la región. Se guardan causas de exclusión y
   sustitución sin consultar rankings. La separación se comprueba sobre
   posiciones de cámara acreditadas, con el mínimo de 100 m entre
   observaciones y respecto al desarrollo y a la otra partición. Una
   selección basada en disponibilidad fotográfica o el desplazamiento
   sistemático a cámaras cercanas exigirían una enmienda predeclarada y
   autorizada. Introducirían sesgo hacia lugares fotografiados y con
   metadatos aprovechables.
2. Se conservan URL o identificador original, autor, licencia, fecha,
   posición de cámara, orientación si consta, metadatos originales, hash
   SHA-256 por activo y procedencia. La posición objetivo es la de la
   cámara. La incertidumbre debe acreditarse hasta 25 m. El EXIF aporta
   una estimación del dispositivo. Si no basta, reconstruir y justificar
   la incertidumbre con referencias fijas, ortofotografía y comprobaciones
   cartográficas. Se retiene como pendiente o no elegible toda referencia
   insuficiente. Las fotos complementarias deben sostener afirmaciones
   observables desde el mismo punto y en la fecha aplicable.
3. Las vistas saneadas para Codex conservan los píxeles y la orientación de
   presentación. El generador recibe la banda y las instrucciones, con
   nombres de archivos opacos. El contexto excluye nombres, coordenadas,
   metadatos de geolocalización, mapas con el GT y resultados de inferencia.
   El texto es natural, en español y limitado a lo visible. Los nombres
   propios solo entran por rótulos legibles. Conservar instrucciones, modelo
   y versión, evidencias de entrada con sus huellas, texto exacto, fecha,
   palabras, tokens y vínculo de cada afirmación con una evidencia.
4. Las bandas son 25–45, 55–85 y 100–140 palabras, contadas por separación
   mediante espacios. Comprobar con el tokenizer real de CrossText2Loc el
   límite de 300 tokens incluidos inicio y fin, antes de sellar. Conservar
   el texto original de la consulta. Aplicar el control de CT2L al texto
   exacto que entreguen Qwen E0 y los turnos E1–E3 antes de recuperaciones
   comparables, registrando recuento y truncamiento según la política
   congelada. Tras observar rankings el texto queda fijo.
5. Se cotejan metadatos, cartografía, procedencia y licencia, soporte visual,
   duplicados e incertidumbre. El titular actúa como custodio y cumple la
   revisión personal final de referencia y texto antes de sellar. La falta
   de una segunda revisión humana se declara como limitación. Las
   comprobaciones automáticas se registran con su método y alcance.

### Exclusión de fotografías de referencia

Antes de las inferencias, el custodio coteja todas las vistas privadas de
redacción y observación de ambas particiones con el inventario candidato.
Registra ID del proveedor, SHA-256, fuente original y secuencia, y revisa
reescalados, recortes y coincidencias perceptuales. Las coincidencias
dudosas se resuelven antes del sello. Las tomas independientes del mismo
entorno son utilizables conforme al protocolo.

Se congela una exclusión global de identificadores de activos y secuencias
propias de las coincidencias, con versión y huella. Al recuperar para
DialogueVPR y VLM, la política filtra antes de formar paneles o gates y
registra la pérdida de cobertura, también para adquisiciones por demanda.
El ejecutor recibe sólo la versión global, sin coordenadas ni vínculo
foto–consulta. El recibo completo queda privado. La comprobación de que
ambos consumidores aplican el mismo filtro es requisito de congelación.
Separar calibración, cohorte definitiva y activos históricos, con
H38–H61 sellado. La cobertura, el estilo sintético y el observador
simulado limitan la generalización a peatones reales.

El contrato `atlas-global-photo-exclusion/v1` admite listas planas de pares
proveedor–ID y proveedor–secuencia, URLs de origen, SHA-256 y huellas
perceptuales. El runtime carga la versión con su huella canónica y usa el mismo
filtro para la adquisición ampliada, el panel nativo y las vistas del VLM.
La adquisición comprueba el contenido antes de seleccionarlo. El VLM
revalida selecciones persistidas frente a la exclusión activa. La huella de
luminancia usa 128 bits y distancia Hamming máxima de seis, con seis recortes
fijos que incluyen la imagen completa. El custodio registra además las huellas
exactas de derivados y recortes revisados. La cobertura de la detección
perceptual queda acotada a estas transformaciones y a las huellas predeclaradas.
Las pruebas offline verifican ambas rutas y una selección VLM persistida.
El inventario privado definitivo sigue pendiente de cotejo y sello por el custodio.
[Código del filtro](../src/tfg_phase0/private_photo_exclusion.py) ·
[Pruebas offline](../tests/test_private_photo_exclusion.py).

#### Generación y sellado en custodia

El esquema operativo está en `PhotoExclusion.load`. El objeto
`atlas-global-photo-exclusion/v1` tiene exactamente seis campos:
`contract`, `asset_ids`, `sequence_ids`, `source_urls`, `sha256` y
`fingerprints`. Los pares usan el proveedor en minúsculas seguido del
ID o la secuencia. Las URLs son de origen HTTPS autorizado. Los SHA-256
usan 64 caracteres hexadecimales en minúsculas y las huellas perceptuales
usan 32. La proyección lleva listas planas sin vínculos entre campos.
[Validador del contrato](../src/tfg_phase0/private_photo_exclusion.py).

El expediente de Q1 reutiliza E0 y un testigo de desarrollo. El
recibo histórico identifica una fuente textual para las respuestas de
desarrollo. El custodio debe acreditar qué originales y derivados
privados sustentaron el texto o las respuestas y cuáles del fondo
histórico siguen reservados frente a los selectores del piloto. Las
fotos candidatas del panel sirven para el cotejo. Calibración y
evaluación definitiva conservan sus inventarios separados. Para
cruzar ID y secuencia de Mapillary, el piloto cargó
`centro-metadata.json` y `retiro-metadata.json` desde
`.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos`.
[Alcance de la operación](DQ_ITERATIVE_CONTEXT_VALIDATION.md#alcance-de-la-operación-funcional-anterior).

Para Q1 ya se puede preparar el borrador a partir de los registros
archivados. El preparador toma la foto reservada del testigo histórico,
verifica que coincidan el archivo congelado y el registro del testigo
por SHA-256, incorpora coincidencias exactas acreditadas y coteja las
secuencias con el inventario candidato. El cotejo perceptual histórico
se presenta para revisión. La anotación queda en custodia.
[Preparador de inventario](../scripts/prepare_q1_custody_inventory.py).

Desde la identidad de custodia separada, usar una copia autorizada de
los registros de desarrollo que preserve sus rutas relativas. El
preparador veta UID 1000, que es el ejecutor de la PGX, y exige un
directorio de salida propio y privado. El archivo de entrada conserva
la selección del testigo, la cohorte development, el recibo de cotejo,
los registros congelados de H26–H37, el JPEG de H33 y los metadatos
candidatos de Centro y Retiro en las rutas del preparador. El acceso
se limita a ese archivo y a los registros indicados. La cuenta de
custodia sigue pendiente de acreditación en la PGX.

```bash
/usr/bin/python3 -B scripts/prepare_q1_custody_inventory.py \
  --archive-root "$ARCHIVO_DESARROLLO" --custody-dir "$CUSTODIA"
```

La salida queda en `$CUSTODIA/inventario-q1`. Incluye el original
verificado, `inventario-revisado.borrador.json` con las cuatro listas
y `revision-inventario-q1.json` con procedencia, recuentos y
pendientes. Antes de usar el generador, confirmar qué fuentes
visuales adicionales se usaron para la descripción o las respuestas
y qué otras reservas históricas aplica el ámbito. Cuando el borrador
esté completo, conservarlo como `inventario-revisado.json` en su
mismo directorio y usar el procedimiento de generación siguiente.

1. Desde la cuenta de custodia, revisar todas las vistas privadas del
   alcance autorizado y sus coincidencias con el inventario candidato.
   Para este piloto, acreditar que la revisión cubre sus evidencias de
   desarrollo y el fondo de exclusión aplicable a sus selectores. Usar
   el subconjunto autorizado sin abrir H38–H61. Registrar en custodia el
   alcance, la fuente de cada coincidencia, sus derivados y la resolución
   de los casos dudosos. Si falta evidencia de cobertura, el borrador
   queda pendiente de revisión.
2. Preparar `inventario-revisado.json` dentro del directorio privado
   de custodia. Usar exactamente cuatro listas. `photos` contiene las
   rutas relativas de originales y derivados revisados. `asset_ids` y
   `sequence_ids` contienen los pares acreditados con sus equivalentes
   confirmados. `source_urls` contiene las URLs exactas autorizadas para
   el filtro, libres de credenciales y datos de referencia. Usar listas
   vacías para un mecanismo sólo si la revisión acredita que no aporta
   entradas. Conservar la correspondencia y el GT en los recibos privados
   de custodia.
3. Ejecutar el generador desde la cuenta de custodia con acceso al
   repositorio y a Python 3.12 con Pillow 12.2.0, la versión
   comprobada del entorno del piloto. El programa prepara un archivo
   nuevo de modo `0600`, calcula
   huellas con el filtro vigente, valida la proyección y devuelve
   recuentos y dos hashes. El código de salida distingue un borrador
   válido de un veto. [Generador del borrador](../scripts/build_private_photo_exclusion.py).

   ```bash
   cd /home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual
   PYTHON=/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python
   "$PYTHON" -B -c 'import PIL; assert PIL.__version__ == "12.2.0"'
   "$PYTHON" -B scripts/build_private_photo_exclusion.py \
     "$CUSTODIA/inventario-revisado.json" "$CUSTODIA/exclusion-global.borrador.json"
   ```

4. El custodio revisa la cobertura y los recuentos, resuelve cualquier
   imagen sin huella perceptual y registra su aprobación con alcance,
   fecha, SHA-256 canónico y SHA-256 del archivo. El canónico es
   `digest(json.loads(bytes))`: JSON en UTF-8, claves ordenadas,
   separadores compactos, sin escape de Unicode y sin salto final.
   El de archivo toma los bytes exactos. El borrador del generador
   añade un salto final y produce ambos hashes por separado. El
   sello vincula esos mismos bytes a la aprobación registrada fuera
   del JSON. Conservar los bytes aprobados al entregar la proyección.
   [Serialización canónica](../src/tfg_phase0/append_jsonl_checkpoint.py).
5. Entregar al ejecutor únicamente la proyección aprobada, su SHA-256
   canónico, el SHA-256 del archivo y una constancia de que cubre el
   piloto. El ejecutor verifica el panel antes de preparar la
   autorización. En la sesión autorizada, cargar esa misma proyección
   mediante `ATLAS_PRIVATE_PHOTO_EXCLUSION` y
   `ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256`. Registrar la huella usada por
   DialogueVPR y VLM. Mantener inventarios, vistas privadas y vínculos
   fuera del ejecutor, selectores, informes y Git. El observador recibe
   sólo su expediente permitido y el evaluador consulta GT después de
   congelar los resultados.
   [Configuración del filtro](../.env.mvp.example) ·
   [Separación de funciones](FACTORIAL_SIMULATED_OBSERVER.md).


## Estado y resultado de la auditoría

F5.4 prepara una evaluación geográfica reproducible de las cinco variantes
textuales sobre las galerías completas de 25 m y 50 m. No implementa prefiltrado,
reranking OSM, GOTPR, Street View ni VLM.

La auditoría local no encontró observaciones madrileñas aptas para calcular
precisión:

| Recurso | Observaciones | GT validado | Uso permitido |
|---|---:|---:|---|
| Borrador F4.3 | 3 sondas inglesas | 0 | Pruebas técnicas |
| Fixtures F5.2/F5.3b | Sondas sintéticas/development | 0 | Pruebas de software y estabilidad |
| Observaciones `human_in_situ` | 0 | 0 | Ninguna disponible |

Por tanto no se publican Recall@K, GeoRecall ni errores geográficos de Madrid. La
plantilla materializada informa `geographic_evaluation_ready: false`. No se
inventaron textos, coordenadas ni evidencias para alcanzar 20-30 observaciones.

## Contrato de recopilación

F4.3 continúa siendo la fuente de texto, procedencia, partición y referencia. El
sidecar `f5-ground-truth-dataset-v1` añade evidencia revisada, orientación y
asignación independiente a ambos catálogos. La plantilla está en
[`config/madrid_f54_ground_truth_template.json`](../config/madrid_f54_ground_truth_template.json)
y el schema en
[`schemas/f5_ground_truth_dataset.schema.json`](../schemas/f5_ground_truth_dataset.schema.json).

Una observación validada debe cumplir:

- procedencia `human_in_situ` o `existing_dataset` y observación independiente;
- descripción original española sin coordenadas;
- posición WGS84 del observador, no de un objeto mencionado;
- método de captura, precisión reportada y validación independiente;
- al menos una evidencia con referencia lógica, SHA-256 y revisión humana;
- `location_id` y `derivation_group_id` estables;
- asignaciones recalculadas para 25 m y 50 m;
- orientación respaldada por evidencia cuando se declara;
- descripción y ambigüedad revisadas.

Los ficheros de evidencia pueden permanecer fuera de Git. `logical_reference` y
SHA-256 permiten verificar los bytes usados sin publicar fotografías, registros
GNSS ni datos sensibles.

### Formulario de observación

El siguiente bloque contiene marcadores y **no es una observación real**:

```json
{
  "source_query_id": "<query-id-f43>",
  "location_id": "<location-id>",
  "derivation_group_id": "<grupo-común-a-derivados>",
  "partition": "development",
  "description_profile": "complete_observation",
  "comparison_parent_query_id": null,
  "observer_reference": {
    "status": "pending",
    "latitude": null,
    "longitude": null,
    "crs": null,
    "capture_method": null,
    "reported_accuracy_m": null,
    "validation_method": null,
    "evidence": [],
    "review_notes": null
  },
  "orientation": {
    "status": "absent",
    "cardinal": null,
    "bearing_degrees": null,
    "uncertainty_degrees": null,
    "verification_method": null,
    "evidence_ids": [],
    "egocentric_relations_present": false,
    "notes": null
  },
  "catalog_assignments": {"madrid-25m": null, "madrid-50m": null},
  "description_review_status": "pending",
  "limitations": []
}
```

Las referencias pendientes no pueden contener coordenadas parciales, evidencia o
asignaciones. Tras verificar F4.3, las asignaciones se calculan con
`assign_reference()`; no se escriben a mano.

## Posición, celda y candidato

F5.4 distingue cuatro conceptos:

1. **Posición GT:** latitud/longitud real del observador.
2. **Celda GT:** celda F1 cuyo interior contiene el punto con precisión suficiente.
3. **Centro de celda:** coordenada representativa del candidato; puede diferir del observador.
4. **Candidato recuperado:** celda ordenada por CrossText2Loc.

La asignación transforma WGS84 a EPSG:25830. Un punto interior produce
`assigned`; bordes, precisión que alcanza un borde, huecos y puntos exteriores
producen estados distintos. No se sustituye un hueco por la celda más próxima.
25 m y 50 m se calculan por separado y normalmente tienen IDs distintos.

Cobertura del piloto auditada:

| Galería | Candidatos | Celda | Manifest SHA-256 |
|---|---:|---:|---|
| `madrid-25m` | 1.115 | 25 m | `a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11` |
| `madrid-50m` | 253 | 50 m | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` |

Ambas cubren la bbox D004 `40.412..40.420`, `-3.709..-3.699` mediante celdas
completas. Las franjas residuales de la bbox pueden quedar fuera de cobertura.

## Orientación y descripciones

Izquierda, derecha, delante y detrás permanecen egocéntricas. Solo se almacena
cardinal o rumbo cuando está reportado/verificado y enlazado a evidencia. Una
orientación `verified` exige método y precisión angular.

El protocolo solicita descripciones completas con varios objetos y relaciones
cuando sean observables. Los atributos visuales solo se anotan si existe
evidencia. Una simplificación controlada se registra como otra consulta F4.3 con
`description_profile: controlled_simplification`, el mismo grupo/partición y
`comparison_parent_query_id`; nunca se genera automáticamente ni se eliminan
pistas sin revisión.

## Cinco variantes y prevención de fuga

La evaluación requiere sidecar v2 y exactamente:

```text
es_original, es_cartographic, en_conventional,
en_toponym_preserved, en_cartographic
```

Todas deben estar `reviewed`. El runner verifica que GT y variantes referencien el
mismo dataset F4.3 y que el ranking corresponda por ID y SHA-256 al sidecar
revisado. CrossText2Loc recibe solo texto, idioma, galería y K. La posición,
asignación y evidencia no entran en prompts, retrieval o selección de candidatos.

Para evaluación final, la partición y las variantes se congelan antes de abrir el
GT reservado. El reporte exige ranking exhaustivo Top-10, sin scores o coordenadas
fusionados.

## Métricas

Por variante y galería:

- Recall@1, Recall@5 y Recall@10 de la celda GT;
- error Haversine Top-1 respecto al observador;
- error mínimo Top-1/5/10 respecto al observador;
- GeoRecall@K con umbrales positivos configurables;
- media y mediana;
- p90 y p95 únicamente con al menos 20 valores;
- latencia de retrieval;
- observaciones válidas/excluidas y motivos.

Un ranking ausente es fallo en Recall y GeoRecall, pero no inventa una distancia:
los resúmenes de error indican cuántos rankings fueron observados. Los bordes o
precisión insuficiente conservan métricas geográficas, pero no Recall exacto.
Los huecos del catálogo son fallos exactos.

`variant_comparisons` compara cada variante con `es_original` por consulta y
registra mejora, empeoramiento o empate en error Top-1. No confunde estas
comparaciones con Jaccard o acuerdo de rankings. Cada fila conserva además
`description_profile` y `comparison_parent_query_id` para analizar completas
frente a simplificaciones únicamente cuando haya pares revisados suficientes.

## Comandos

Materializar la plantilla actual:

```bash
.venv-geo/bin/python scripts/prepare_f54_ground_truth_template.py \
  --output results/generated/f5/f54/ground-truth-template.json
```

Validar tras incorporar observaciones reales en F4.3 y F5.4:

```bash
.venv-geo/bin/python scripts/validate_f54_ground_truth.py \
  --dataset <ground-truth-f54.json> \
  --source-query-dataset <query-dataset-f43.json>
```

Evaluar después de generar y revisar variantes y rankings:

```bash
.venv-geo/bin/python scripts/evaluate_f54_variants.py \
  --ground-truth <ground-truth-f54.json> \
  --source-query-dataset <query-dataset-f43.json> \
  --variants <sidecar-v2-revisado.json> \
  --ranking-report <report-f52-top10.json> \
  --distance-threshold-m 25 \
  --distance-threshold-m 50 \
  --distance-threshold-m 100 \
  --distance-threshold-m 500 \
  --output-root results/generated/f5/f54
```

No se ejecutó este último comando con datos reales porque el denominador actual
es cero.

## Preparación de comparaciones OSM futuras

El reporte conserva el baseline A y campos nulos para B/C:

| Configuración | Estado |
|---|---|
| A. CrossText2Loc exhaustivo | Implementado por F5.4 |
| B. Qwen → prefiltrado OSM → CrossText2Loc | No implementado; stand-by |
| C. CrossText2Loc → Top-50 → reranking OSM | Prototipo offline en el worktree PGX. Validación operativa pendiente |

Una fase posterior medirá cobertura GT tras prefiltrado, tasa de eliminación de
la celda correcta, Recall/error tras reranking, latencia Qwen/OSM y comparación
pareada con A. La ausencia de una etiqueta OSM no se tratará automáticamente como
contradicción.

## Limitaciones y siguiente paso

La evaluación empírica F5.4 sigue pendiente. La distribución de las
50 ubicaciones de Centro y Retiro está confirmada. La recogida requiere
cerrar el procedimiento metodológico documentado abajo.
Se recogerán las coordenadas del observador antes de consultar rankings,
con consentimiento, política de datos y revisión de la evidencia. La
precisión de Madrid se informará tras ejecutar y auditar el protocolo.

## Evaluación del sistema integrado con reserva Top-50

| Variante | Texto de CT2L | Ajuste posterior |
|---|---|---|
| `D0-O0-V0` | Interpretación cartográfica E0 | Orden CT2L |
| `D0-O0-V1` | Interpretación cartográfica E0 | VLM |
| `D0-O1-V0` | Interpretación cartográfica E0 | OSM |
| `D0-O1-V1` | Interpretación cartográfica E0 | OSM → VLM |
| `D1-O0-V0` | Última interpretación admitida del diálogo | Último orden CT2L |
| `D1-O0-V1` | Última interpretación admitida del diálogo | VLM |
| `D1-O1-V0` | Última interpretación admitida del diálogo | OSM |
| `D1-O1-V1` | Última interpretación admitida del diálogo | OSM → VLM |

Comparar sobre las mismas consultas, catálogo y protocolo. Mantener
idénticas las entradas de E0 y reutilizar rankings, interacciones
humanas y evidencias compatibles entre variantes. Congelar tanto la
política de texto como los parámetros de evidencia y scoring tras
optimización en desarrollo. Mantener ranking exhaustivo, reserva
N = 50 y salida K = 10, también en el ámbito ampliado. El GT se usa
solo en evaluación posterior. La apertura del conjunto sellado queda
fuera de esta preparación.

Registrar Recall y GeoRecall a 1, 5 y 10, distancia media y mediana,
Recall@50, GeoRecall@50 y techo oracle de la reserva. Medir Jaccard@10,
promociones, degradaciones y entradas desde fuera de Top-10, distinguiendo
cambios de orden de aciertos geográficos. Informar cobertura OSM y visual,
fallback, preguntas, cierres voluntarios y técnicos, fotografías, llamadas visuales,
latencia por etapa, RSS/cgroup y coste por consulta. Recall@50 y
GeoRecall@50 miden cobertura, con N ya fijado.

## Calibración del presupuesto visual

El perfil provisional usó una foto y dos claims reales en 651,51 s
con foto persistida, preflight y postflight. Se comprobó la cobertura
potencial sobre las 50 posiciones de dos E0 de desarrollo. De 7.206
registros de metadatos locales filtrados por resolución declarada,
32/50 y 20/50 celdas tuvieron al menos una opción geométrica compatible.
Fuera de los primeros diez puestos hubo 24 y 19 celdas con opción.
La cobertura efectiva requiere resolución y contraste verificados,
deduplicación por píxeles, pose y un gate admitido. [Cobertura por tramo y región](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/coverage.json).

| Perfil de desarrollo | Candidatos máximos | Fotos por candidato | Claims por foto | Cobertura máxima de Top-50 | Tiempo de referencia con dos claims por foto |
|---|---:|---:|---:|---:|---:|
| Funcional vigente | 1 | 1 | 1–4 | 2 % | 10,9 min |
| Un candidato por decil de rango | 5 | 1 | 1–2 | 10 % | 54 min |
| Dos candidatos por decil de rango | 10 | 1 | 1–2 | 20 % | 109 min |
| Todos los candidatos con evidencia elegible | hasta 50 | 1 | 1–2 | hasta 100 % | hasta 543 min |
| Diversidad visual dentro de la celda | 5 | hasta 2 | 1–2 | 10 % | hasta 109 min |

Los tiempos multiplican el coste de un candidato medido en CPU BF16.
Se recalcularán con cargas amortizadas, éxitos del gate y proporción
de claims compatibles. Los picos observados de RSS fueron de 17,70 GB
en el gate y 17,71 GB en veredictos. La concurrencia multiplica la
demanda de memoria, por lo que la calibración inicial mantiene ejecución
secuencial bajo StageLease. Con 20 o 32 opciones como techo preliminar
para los dos E0, el perfil exhaustivo puede cubrir parte de la reserva y
seguir siendo demasiado costoso con el rendimiento observado.

Para los perfiles de cinco o diez candidatos, conservar la reserva
completa y repartir la oportunidad entre los tramos 1–10, 11–20,
21–30, 31–40 y 41–50. Dentro de cada tramo, priorizar compatibilidad
de pose, distancia al polígono, diversidad de secuencia y distribución
regional cuando exista opción, con desempate estable. Una segunda foto
solo aporta diversidad si tiene pose o secuencia distintas. Registrar
el conjunto elegible antes del muestreo, los huecos por tramo y región
y el número de candidatos desplazados o promovidos. Medir de forma pareada
con los mismos claims y hacer la revisión de los veredictos a ciegas.
Ausencia de foto, rechazo del gate y evidencia `unverifiable` conservan
el ajuste neutro.

El primer ensayo pareado de reutilización del encoder reprodujo los dos
veredictos nativos de la misma foto sellada y redujo el tiempo agregado
de inferencia el 17,85 %. La configuración operativa candidata del backend
`ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES=true` se liga al código en
el plan supervisado. Durante la calibración, medir coincidencia de
veredictos, TTFT, latencia del encoder, prefill, RSS/PSS y retorno de
cgroup por fotografía. Reutilizar un veredicto
entre variantes requiere identidad completa de imagen, claim, prompt,
modelo, generación y política, con recibo conforme. Agrupar claims,
procesar un lote y mantener un modelo residente requieren evidencia
adicional de equivalencia y un perfil de guarda aprobado. Los 48
veredictos CUDA permanecen separados del perfil CPU. Los presupuestos y
paneles se calibran antes de congelar el factorial de ocho variantes.
[Ensayo pareado](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse-verified-mount/comparison.json).


### Comparación acotada por tramos

Preparar la selección offline sobre una de las reservas de desarrollo
ya archivadas. Usar el orden CT2L congelado y una foto local elegible por
tramo 1–10, 11–20, 21–30, 31–40 y 41–50. Dentro de cada tramo, usar los
criterios de pose, distancia, secuencia y desempate estable indicados
arriba. Registrar huecos y abstenciones del gate. Congelar dos claims
literales compatibles antes de examinar veredictos. Fijar por hash la
reserva, las fotografías y los claims de ambos brazos.

| Brazo | Presupuesto | Comparación |
|---|---|---|
| Referencia funcional | 1 vista | Candidato que habría seleccionado la ruta ordinaria con los mismos insumos y dos claims predeclarados |
| Diagnóstico estratificado | Hasta 5 vistas | Hasta una por tramo con los mismos claims, más el desglose de cobertura y latencia |

El piloto de una reserva tendrá un tope de **65 min de calendario**, un
único lote secuencial con cero reintentos y hasta diez veredictos de
claims en el brazo estratificado. Si la referencia funcional queda fuera
de la selección por tramo, el tope total será de seis fotografías y doce
veredictos dentro de los mismos 65 min. Las evaluaciones físicas idénticas se ejecutarán una vez y se
proyectarán a ambos brazos. El coste inicial de cinco vistas es
unos 49,4 min con activos locales, si el ahorro de 58,23 s se conserva
por vista y el gate admite cada foto. Es una extrapolación.

Comparar cobertura potencial y efectiva, cantidad de candidatos, fotos
y claims, evidencia admitida, entradas y salidas del Top-10, cambio de
orden, huecos por tramo y región, latencia y memoria. Revisar a ciegas
claim, OCR y gate. Medir RSS, PSS, cgroup, PSI local y global, reclaim y
liberación por worker. Una vista ausente, rechazada o no verificable
sigue neutra. La reserva siempre tiene 50 IDs. Usar la verdad terreno
solo en una evaluación posterior sobre rankings congelados. La
comparación se detiene ante presión del cgroup, falta de conformidad del
postflight o agotamiento del tiempo. El resultado censurado se conserva
con su motivo.

El perfil funcional conserva una vista y hasta cuatro claims por
consulta. Una prueba continua, si se justifica por la comparación, debe
medir desde la entrada HTTP hasta la persistencia y el SSE final con un
E0 nuevo de desarrollo y fotografías locales. La cohorte formal y la
búsqueda de configuraciones quedan fuera del piloto.

## Presupuesto temporal por variante

Se conservan 50 ubicaciones independientes, 50 pruebas por variante y
400 ejecuciones. Qwen textual y CT2L exhaustivo se aplican a las ocho
variantes. Cada factor opcional está activo en 200 ejecuciones. Los
límites son N = 50, K_dialogue = 10 y K_output = 10. Las métricas de
evaluación son Recall@K y GeoRecall@K.

| Componente | Tiempo de referencia | Procedencia |
|---|---:|---|
| Qwen textual E0 | 118,17 s | Reloj de etapa observado, incluida supervisión |
| CT2L E0 exhaustivo | 35,03 s | Reloj de etapa observado sobre 1.671 candidatos |
| Preguntas DialogueVPR | Pendiente por ronda | B-11 detuvo Q1 antes del primer token. La parada a 67,71 s queda como observación censurada |
| Respuesta humana | Pendiente por ronda | Tiempo de persona a registrar aparte del cómputo y de las respuestas simuladas |
| Qwen E1–E3 y CT2L por ronda | 153,20 s como referencia inicial por ronda | Extrapolación desde E0. El texto acumulado y el coste de preparación pueden cambiar |
| F5.3 | 277,39 s en la etapa histórica con OSM, 204,02 s de generación restringida aislada | Mediciones de ámbitos distintos. El TTFT restringido fue 154,94 s |
| Verificación geométrica y scoring | 0,001 s con fallback y 5,11–5,13 s con el claim admitido sobre la misma reserva | Medición local offline del verificador regional. Coste condicionado por el número de claims y geometrías |
| Adquisición fotográfica original | 10,04 s | Una consulta medida. La latencia varía por cobertura y caché |
| Gate VLM | 258,47 s | Ventana observada del worker. Incluye verificación de pesos y carga |
| Claims VLM | 342,68 s de worker y 326,21 s de generación conjunta | Dos claims sobre una vista. Con encoder reutilizado se midieron 267,98 s de inferencia en el ensayo pareado |
| Carga visual del modelo | 0,42 s gate y 0,49 s claims | Submediciones internas ya incluidas. La verificación SHA de pesos es un coste separado del loader |
| Carga F5.3 | 0,34 s | Incluida en su worker. Preflight, materialización efectiva y generación se miden por separado |
| Reranking, persistencia y SSE | Sin latencia aislada | Integrados en los relojes de etapa. Medir timestamps dedicados en una prueba continua |

El escenario base suma 153,20 s de E0 y 277,39 s con OSM histórico activo.
El componente visual añade 661,55 s cuando está activo, al sumar
10,04 s de adquisición y 651,51 s de sucesor visual. El escenario
provisional con reutilización resta 58,23 s de VLM, sujeto a medición
continua. Las cifras siguientes aplican los subtotales de una consulta
a 50 ejecuciones y excluyen los costes pendientes de DialogueVPR.

| Variante | Minutos por ejecución observada o extrapolada | Horas por 50 | Trabajo adicional |
|---|---:|---:|---|
| D0-O0-V0 | 2,55 | 2,13 | — |
| D0-O0-V1 | 13,58 | 11,32 | — |
| D0-O1-V0 | 7,18 | 5,98 | — |
| D0-O1-V1 | 18,20 | 15,17 | — |
| D1-O0-V0 | 2,55 + D | 2,13 + 50 D / 60 | 1–3 rondas |
| D1-O0-V1 | 13,58 + D | 11,32 + 50 D / 60 | 1–3 rondas |
| D1-O1-V0 | 7,18 + D | 5,98 + 50 D / 60 | 1–3 rondas |
| D1-O1-V1 | 18,20 + D | 15,17 + 50 D / 60 | 1–3 rondas |

D representa los minutos adicionales de cada recorrido con diálogo.
Suma generación de preguntas y supervisión, espera de la persona, Qwen
E1–E3, CT2L exhaustivo tras cada respuesta admitida y persistencia
por ronda. El coste OSM y VLM posterior también puede variar por el
texto, el ranking final y la cobertura. La envolvente aritmética de
400 ejecuciones independientes suma cerca de 69,2 h sin D. Si las ocho
variantes de cada ubicación pueden reutilizar un E0 con identidad
acreditada, la envolvente baja a 54,3 h sin D. Estas proyecciones emplean
el presupuesto funcional de una vista y dos claims y mantienen
separado el tiempo de respuesta humana. [Recorrido acumulado medido](../.runtime/mvp-general-development/expanded-interactive/fase-04-reanudacion-visual-20261129/baseline-completed.json) ·
[F5.3 restringido](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/validated-result.json).

### Escenarios GB10 con presupuesto visual por tramos

El cálculo conserva las mismas 50 descripciones independientes en
cada uno de los ocho brazos oficiales. Cada descripción tiene ocho
filas y cada factor opcional está activo en 200 de las 400 ejecuciones.
Qwen3-8B y CrossText2Loc son obligatorios. Se mantienen Centro y
Retiro como catálogo lógico único de 1.671 candidatos, malla de
50 m, EPSG:25830, reserva N = 50, K_dialogue = K_output = 10 y las
métricas Recall@K y GeoRecall@K. H38–H61 quedan sellados.

El presupuesto VLM de los tres escenarios cubre cinco tramos del
Top-50, con hasta una vista elegible por tramo y dos claims por vista
como carga de referencia. El filtro geométrico se aplica antes del
gate. Candidatos sin foto admitida permanecen neutros. La muestra
histórica obtuvo cuatro asociaciones efectivas en cinco tramos y
su Top-10 se mantuvo. La cobertura efectiva y la aparición de OCR
varían por consulta. El perfil de una vista conserva su valor de
control funcional histórico. [Piloto de cinco tramos](TFG_COMPLETION_ROADMAP.md#2026-11-29--piloto-visual-por-tramos-de-fase-5).

| Escenario | E0 | OSM activo | VLM activo | Rondas si D1 |
|---|---:|---:|---:|---:|
| Conservador | 153,20 s | 282,52 s | 2.972,04 s | 3 |
| Esperado de planificación | 153,20 s | 267,89 s | 2.439,29 s | 2 |
| Favorable | 153,20 s | 267,89 s | 2.258,56 s | 1 |

- **E0 y rondas.** Se toman 118,17 s de Qwen y 35,03 s de CT2L
  para E0. Se provisionan los mismos 153,20 s por actualización
  y recuperación. El supuesto de 1, 2 o 3 rondas representa
  escenarios del protocolo y carece de distribución observada.
- **OSM.** El conservador suma al tramo histórico de 277,39 s
  los 5,13 s de una comprobación con claim, redondeando la
  diferencia de 0,001 s del fallback. En los otros dos se
  proyectan 204,02 s de generación restringida, 58,74 s de
  sobrecoste de etapa histórico y 5,13 s de geometría. Cada
  sumando procede de una observación con alcance propio.
- **VLM.** El conservador reserva cinco vistas equivalentes
  admitidas, con 2.962 s de CPU local derivados del piloto,
  más 10,04 s de adquisición histórica. El esperado descuenta
  los 532,75 s de la vista que habría excluido el filtro previo.
  El favorable aplica la razón archivada 644,95/696,79 del
  worker conjunto a la parte local de ese perfil de cuatro
  vistas. Es una extrapolación de una foto. La penalización
  de tiempo por nuevas descargas, diversidad de fotos, más
  claims u OCR específico queda por medir. [Filtro previo](../.runtime/mvp-general-development/fase-04-retiro-3d-20261129/geometry-replay.json) ·
  [Par CPU del worker conjunto](EXPERIMENTS.md#comparación-temporal-con-los-dos-workers-archivados).

Cada celda de escenario muestra **minutos por consulta / horas por
50 / horas acumuladas**. Son proyecciones de pared de los módulos
medidos, con las ventanas de supervisión incluidas cuando constan
en el recibo. Se excluyen las preguntas y los costes adicionales
definidos abajo. V1–V8 son los alias de la solicitud. Los
identificadores de la primera columna son los que usa el ejecutor.

| Variante oficial | Alias | Rondas conservador / esperado / favorable | Trabajo por 50 consultas | Conservador | Esperado | Favorable |
|---|---|---:|---|---:|---:|---:|
| D0-O0-V0 | V1 | 0 / 0 / 0 | 50 E0 | 2,55 / 2,13 / 2,13 | 2,55 / 2,13 / 2,13 | 2,55 / 2,13 / 2,13 |
| D0-O0-V1 | V4 | 0 / 0 / 0 | 50 E0, 50 VLM | 52,09 / 43,41 / 45,53 | 43,21 / 36,01 / 38,13 | 40,20 / 33,50 / 35,62 |
| D0-O1-V0 | V3 | 0 / 0 / 0 | 50 E0, 50 F5.3/OSM | 7,26 / 6,05 / 51,59 | 7,02 / 5,85 / 43,98 | 7,02 / 5,85 / 41,47 |
| D0-O1-V1 | V7 | 0 / 0 / 0 | 50 E0, 50 F5.3/OSM, 50 VLM | 56,80 / 47,33 / 98,92 | 47,67 / 39,73 / 83,71 | 44,66 / 37,22 / 78,69 |
| D1-O0-V0 | V2 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L | 10,21 / 8,51 / 107,43 | 7,66 / 6,38 / 90,09 | 5,11 / 4,26 / 82,95 |
| D1-O0-V1 | V6 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 VLM | 59,75 / 49,79 / 157,22 | 48,31 / 40,26 / 130,36 | 42,75 / 35,62 / 118,57 |
| D1-O1-V0 | V5 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 F5.3/OSM | 14,92 / 12,43 / 169,65 | 12,12 / 10,10 / 140,46 | 9,57 / 7,98 / 126,55 |
| D1-O1-V1 | V8 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 F5.3/OSM, 50 VLM | 64,46 / 53,71 / 223,36 | 52,78 / 43,98 / 184,44 | 47,21 / 39,35 / 165,89 |

Cada activación de VLM planifica hasta cinco gates y diez
veredictos de referencia. Cada ciclo DQ planifica una pregunta,
panel de al menos nueve fotos, una actualización Qwen y una
recuperación exhaustiva CT2L. Se mantienen los presupuestos
y los contratos aunque falte cobertura fotográfica.

Sea `q` el tiempo medio en segundos por ronda de adquisición del
panel, pregunta, supervisión correspondiente y persistencia de
esa ronda. Sea `w` el tiempo medio de respuesta, medido por
separado para respuestas humanas y simuladas. A cada consulta
D1 se agregan `r × (q + w)` segundos, con `r` rondas del escenario.
Por variante ese término suma `50 × r × (q + w) / 3600` horas.
El total de las 400 es **223,36 h + 600 × (q + w)/3600** en el
conservador, **184,44 h + 400 × (q + w)/3600** en el esperado y
**165,89 h + 200 × (q + w)/3600** en el favorable. Las medias
parciales de los ocho brazos son **33,50, 27,67 y 24,88 min**.
El coste de persistencia final sin aislamiento fino queda dentro
de las etapas históricas cuando consta. El tiempo de planificación
aún tiene incertidumbre por presión compartida, variación de
prompts, rondas, adquisición, admisión y extrapolación multivista.
Por separado, reutilizar un E0 de identidad acreditada entre los
ocho brazos reduciría 350 cargas de trabajo E0, equivalentes a
14,89 h a esta tasa. Este ahorro queda fuera de la tabla y
requiere preservar auditoría, condiciones de medición y las
400 filas.

Para planificar ventanas de ocho horas netas de admisión, la parte
modelada requiere al menos **21 / 24 / 28 noches** en los escenarios
favorable, esperado y conservador. Con una ventana efectiva de `h`
horas por noche, usar
`ceil((B + M × (q + w) / 3600) / h)`, con `B` el total de la tabla
y `M` igual a 200, 400 o 600. Restar antes de `h` el margen de
cierre, preflight y tiempos de puesta en marcha. La expresión es una
proyección y la variación entre noches depende de presión en GB10,
cobertura, caché y disponibilidad de cuota. Por consulta D1, la tabla
agrega `r × (q + w) / 60` minutos a la variante correspondiente.

El nuevo par CPU/CUDA observado de Qwen E0 reduce 52,99 s de generación
en una descripción y el gate VLM emparejado reduce 180,21 s en una foto.
El impacto por variante depende de cuántos E0 y gates CUDA equivalentes
se califiquen en ese recorrido. Son diferencias de generación, con
verificación, adquisición, claims, supervisión y transferencia fuera
de esas diferencias. Se conservan los presupuestos base hasta repetir
el mismo trabajo en pares representativos de desarrollo.
[Mediciones ATS](EXPERIMENTS.md#2026-11-29--carga-ats-y-calificación-supervisada-en-gb10).

Los presupuestos se basan en perfiles CPU/CT2L actuales. Los
resultados CUDA históricos con otras entradas no se trasladan
como multiplicadores. El coste de `q` con el panel operativo
está censurado por B-11 y sigue pendiente. La campaña definitiva
queda sin iniciar. [Mediciones CPU/CUDA y alcance de la línea base](EXPERIMENTS.md#fase-5--comparación-cpucuda-y-reloj-del-recorrido).


## Calibración offline y ejecutor factorial

### Sensibilidad OSM

Se reponderaron los mismos Top-50 y los mismos dictámenes geométricos
para β = 0,025, 0,05, 0,10 y 0,20, con CT2L como referencia.
El brazo positivo y el firmado comparten una cobertura mínima de 0,5.
El firmado solo admite penalización explícita por claim y geometría
determinada. Se contabilizan promociones, degradaciones y entradas o
salidas del Top-10. Los casos indeterminados aportan ajuste cero.

| Entrada | Soportes / indeterminaciones | Posiciones movidas por β ascendente | Entradas Top-10 por β ascendente |
|---|---:|---|---|
| H33 literal de desarrollo | 12 / 38 | 26 / 38 / 45 / 48 | 1 / 1 / 1 / 2 |
| E0 compartido, texto sintético de desarrollo | 5 / 45 | 4 / 8 / 13 / 21 | 0 / 0 / 0 / 0 |
| H33, control sin evidencia puntuable | 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

Los brazos firmados coincidieron con los positivos en los archivos
disponibles. La fixture nueva comprobó el signo negativo admisible,
la deduplicación de evidencias equivalentes y la neutralidad por
ausencia. El recibo OSM–VLM del E0 compartido acreditó una supresión
por literal duplicado y fallback visual exacto. El control neutral H33
comparte ubicación con el positivo. Cero inferencias nuevas.
[Órdenes y manifiesto](../.runtime/mvp-general-development/fase-05-calibracion-offline-20261129/osm-orders-v2.json) ·
[Ejecutor offline](../../TFG-geolocalizacion-textual-maplibre-pgx/scripts/calibrate_osm_archive.py).

La evaluación geográfica consume un sidecar autorizado de desarrollo
vinculado al sello de los órdenes, al expediente por consulta y al catálogo.
Calcula Recall@1/5/10 y GeoRecall@1/5/10 con umbrales de 25, 50, 100 y
500 m. Se ejercitó con una fixture. Para los expedientes reales de este
barrido falta una referencia concordante y autorizada para el análisis.
Los movimientos de puestos quedan como sensibilidad. H38–H61 permanece
sellado y la ponderación operativa sigue provisional.

### Agrupamiento del Top-10

Se contrastaron tres rankings ampliados de desarrollo y la salida final
archivada de uno de ellos. El agregado usa una salida por consulta.
El barrido mide distancia mínima entre polígonos en EPSG:25830,
adyacencia por contacto o intersección, componentes conexas, separación
máxima, Top-1 en un grupo, aislados y falta de consenso. Los candidatos
en componentes que quedan por debajo del tamaño mínimo se contabilizan
aparte de los aislados. Se preserva el orden.

| Radio | Mínimo | Consultas con varios grupos / uno / ninguno | Top-1 en un grupo | Aislados de 30 |
|---|---:|---|---:|---:|
| 0, 10 o 25 m | 2 | 2 / 1 / 0 | 2 | 18 |
| 50 m | 2 | 3 / 0 / 0 | 2 | 16 |
| 0, 10 o 25 m | 3 o 4 | 0 / 1 / 2 | 1 | 18 |
| 50 m | 3 o 4 | 0 / 1 / 2 | 1 | 16 |

La capa describe áreas prioritarias. El barrido conserva el agrupamiento
fuera del factorial y mantiene 0 m como referencia operativa. Hacen falta
más rankings de desarrollo para fijar el radio y el tamaño mínimo.
[Informe con distancias y perfiles](../.runtime/mvp-general-development/fase-05-calibracion-offline-20261129/spatial-report-v2.json) ·
[Ejecutor](../scripts/calibrate_spatial_top10.py).

### Ejecución y evaluación con fixtures

El ejecutor liga al manifiesto las 50 descripciones por hash, los
interruptores de los ocho brazos, el runtime y el catálogo. Registra
un inicio y un terminal por fila, el ranking CT2L exhaustivo, sus
cosenos, la reserva, el orden final, la duración total y las
duraciones por módulo. Reanuda filas pendientes, registra como fallo un
inicio sin terminal y verifica los recibos al reabrir el expediente.
El evaluador abre su referencia después de comprobar el cierre y los
400 sellos. Exporta métricas por variante en CSV y resultados
por consulta y brazo en JSON. Un fallo conserva el denominador y
carece de distancia observada.

La CLI disponible carga solo fixtures. El contrato de ejecución recibe
un adaptador inyectable. La prueba completó 17 filas y reanudó 383,
exportó 400 resultados y cubrió fallos, interrupción, alteración de
recibos y bloqueo de acceso temprano a referencias. La campaña
real requiere confirmar protocolo y reparto, preparar la cohorte
independiente, conectar el recorrido real con sus guardas y autorizar
el lanzamiento. No se han preparado las 50 descripciones definitivas.
[Ejecutor](../../TFG-geolocalizacion-textual-maplibre-pgx/scripts/run_factorial_fixture.py) ·
[Resultados sintéticos](../.runtime/mvp-general-development/fase-05-calibracion-offline-20261129/factorial-report/evaluation.json) ·
[Tabla](../.runtime/mvp-general-development/fase-05-calibracion-offline-20261129/factorial-report/metrics.csv).


### Referencias compatibles para calibración

| Expediente existente | Uso propuesto y condición |
|---|---|
| H27, H28, H29, H31, H33, H36 y H37 | Cotejo autorizado y completado. Se acreditaron identidad, descripción e imagen congeladas. Las coordenadas de cámara Mapillary tienen precisión desconocida. Los siete puntos nominales caen en Centro. Los rankings correspondientes son D004. H33-A00 conserva su alcance de evidencia OSM archivada. |
| Tres rankings exhaustivos Centro–Retiro | Consultas de desarrollo 19f9596f, 91bffb17 y recuperación urbana derivada del E0 sintético compartido. Son compatibles con los 1.671 candidatos para medir reserva, cobertura, movimientos y agrupamiento. Carecen de una referencia espacial validada y ligada a la misma observación. |
| I01–I20 y H38–H61 | I01–I20 conserva su alcance independiente histórico. H38–H61 sigue sellado. Ambos quedan fuera de esta propuesta. H26 se conserva como testigo técnico de B-11. |

El cotejo del 29 de noviembre verificó los SHA-256 de los siete JPEG
archivados, el ID de la observación y la descripción exacta entre
anotación, cohorte development y recuperación histórica. Los siete
registros están revisados y congelados como anotaciones de imagen.
La fuente geográfica de cada uno es la geometría calculada de la cámara
Mapillary y los siete tienen `reported_accuracy_m = null`. La revisión de
descripción acredita correspondencia con la imagen, mientras la posición
del observador queda sin verificación independiente.

| Observación | Asignación nominal al catálogo ampliado | Distancia al borde de la celda nominal | Ranking vinculado | Elegible para Recall / GeoRecall |
|---|---|---:|---|---|
| H27 | Una celda en Centro | 14,76 m | D004, 253 candidatos | 0 / 0 |
| H28 | Una celda en Centro | 15,58 m | D004, 253 candidatos | 0 / 0 |
| H29 | Una celda en Centro | 18,51 m | D004, 253 candidatos | 0 / 0 |
| H31 | Una celda en Centro | 12,71 m | D004, 253 candidatos | 0 / 0 |
| H33 | Una celda en Centro | 7,26 m | D004, 253 candidatos | 0 / 0 |
| H36 | Una celda en Centro | 2,84 m | D004, 253 candidatos | 0 / 0 |
| H37 | Una celda en Centro | 15,52 m | D004, 253 candidatos | 0 / 0 |

Las distancias se calcularon en EPSG:25830 sobre la capa de 1.671 celdas
verificada por hash. Son distancias geométricas del punto nominal y
carecen de significado como estimación de precisión. Ninguno de los
tres rankings ampliados ya archivados tiene vínculo exacto con una
de estas siete observaciones. La elegibilidad geográfica queda en
**0/7** y las métricas quedan sin estimación. El recibo privado conserva
IDs de celda, hashes y motivos de inelegibilidad, sin publicar coordenadas
ni usar referencias en etapas de inferencia. [Auditoría](../scripts/audit_expanded_development_references.py) ·
[Recibo local](../.runtime/mvp-general-development/fase-05-cotejo-referencias-20261129/audit.json).

- **OSM.** Reutilizar dictámenes exactos para el mismo texto, polígono,
  snapshot, predicado y política. Cuando cambie la geometría, reproducir
  el verificador CPU con claims archivados compatibles. Comparar CT2L
  con los cuatro β predeclarados y mantener contradicciones explícitas,
  deduplicación y fallback. Medir cambios de puesto y, tras apertura
  autorizada, Recall@1/5/10 y GeoRecall@1/5/10 pareados.
- **VLM y reranking.** Reutilizar solo tareas con la misma foto, prompt,
  modelo y política de admisión. Comparar el presupuesto provisional
  de una vista y el archivo por tramos, sobre la misma reserva Top-50.
  Registrar fotos admitidas, claims puntuables, coste, memoria y
  promociones/degradaciones. Conservar la política de reranking
  provisional hasta observar su efecto geográfico en pares elegibles.
- **Agrupamiento.** Comparar los radios y tamaños ya barridos manteniendo
  el Top-10 y EPSG:25830. Con un sidecar válido, medir si la posición
  verificada cae en las áreas mostradas y cuánta superficie se prioriza.
  Contabilizar grupos múltiples, aislados y ausencia de consenso. Esta
  capa no interviene en el orden ni en el diseño factorial.

El cotejo confirma cobertura nominal de Centro y deja Retiro fuera
del alcance de estas referencias. La calibración de OSM puede
reutilizar el contraste de H33 entre evidencia positiva, fallback y
desplazamientos sin atribuirles aciertos. El VLM conserva los
resultados por tramos, las admisiones y la neutralidad archivadas.
El agrupamiento conserva su barrido descriptivo. La selección de
β, el beneficio geográfico de VLM y el radio de agrupamiento
requieren pares de desarrollo con referencia válida para el
catálogo ampliado. Las siete observaciones cotejadas siguen siendo
development.

### Procedimiento de selección y recepción de la cohorte definitiva

El reparto confirmado por el usuario es **25 ubicaciones de Centro
y 25 de Retiro**, con **8 descripciones cortas, 9 medias y 8 largas**
en cada zona. Son 16 cortas, 18 medias y 16 largas en total,
50 ubicaciones independientes y las mismas 50 descripciones en
los ocho brazos. Las descripciones definitivas quedan por recoger.

Se fija aquí el procedimiento antes de recibir ubicaciones. La
materialización requiere capturas autorizadas y referencias verificadas por
el custodio y el revisor. La cohorte definitiva queda excluida de la calibración.

El marco preliminar de los snapshots activos contiene 6.604 nodos
peatonales candidatos en Centro y 3.376 en Retiro. El orden por hash
con semilla 20261129 y la criba a 100 m dejan 166 y 93 puntos de visita.
Las 50 plazas permanecen sin asignación definitiva a un punto.
La comprobación de accesibilidad en campo y las exclusiones de
desarrollo preceden a la asignación y recogida. Se registra el sitio
real del observador y su precisión en cada expediente.
[Marco y preparador](EXPERIMENTS.md#marco-osm-y-plazas-de-adquisición).

- **Selección.** El marco se deriva de puntos transitables del snapshot
  activo de Centro y Retiro. Se congela su lista ordenada por ID en
  EPSG:25830 antes de visitar o revisar imágenes. El sorteo usa la semilla
  `20261129` y conserva el orden de reservas. La distancia mínima es
  100 m entre observaciones y respecto a ubicaciones de desarrollo
  verificadas. Las bandas fijadas son 25–45, 55–85 y 100–140 palabras
  contando unidades separadas por espacio en el texto original. Se
  registra la exclusión de vistas derivadas y de observaciones duplicadas.
- **Respuestas.** Preparar expedientes de observación con pruebas fechadas
  y enunciados verificables. Congelar el observador Codex, su prompt y los
  criterios de soporte antes de la campaña.
- **Referencia geográfica.** Designar custodio y verificador
  independiente, documentar el método y la precisión material de
  hasta 25 m y sellar el vínculo de texto y posición. Los bordes o
  círculos de precisión que cruzan celdas conservan GeoRecall. Los huecos
  del catálogo cuentan como fallo exacto con el denominador predeclarado.

1. Congelar el marco de puntos públicos y transitables de Centro y Retiro,
   la versión cartográfica y una semilla registrada. Ordenar aleatoriamente
   los puntos por región, con reservas en ese mismo orden. Aplicar una
   separación de 100 m entre observaciones y respecto a casos
   de desarrollo con ubicación verificable. Evitar repetir una fachada,
   el mismo punto de vista o una captura derivada. Usar el catálogo solo
   para la comprobación cartográfica del custodio. Excluir únicamente por
   inaccesibilidad, falta de consentimiento, duplicidad o referencia
   insuficiente, con motivo y sustitución documentados antes de inferir.
2. Asignar longitudes antes de observar la ubicación. Mantener por región
   8 cortas, 9 medias y 8 largas según las bandas fijadas. Recoger una descripción natural
   en español por ubicación, con topónimos visibles y orientación
   egocéntrica si aparecen espontáneamente. Anonimizar por ID y congelar
   texto y estrato. El observador carece de acceso al ranking, a las
   fotografías de candidatos y a los resultados de otros brazos.
3. Ejecutar el observador Codex con la pregunta completa y su historial
   en modo testigo. Validar las respuestas contra el expediente y conservar
   las partes que no se pueden confirmar. Reutilizar solo por identidad de
   ubicación, pregunta completa, historial, evidencias y configuración. Los
   brazos D1 realizan hasta tres rondas. Tras cada respuesta se aplica Qwen
   textual y recuperación CT2L exhaustiva. La abstención automática del
   generador permanece excluida.
4. Encargar a un custodio independiente la referencia WGS84 de la
   posición del observador. Verificar con una segunda persona, método
   registrado, precisión reportada de hasta 25 m y evidencia sellada.
   Vincular descripción y referencia por ID y hash. Guardar el sidecar
   en un almacén restringido. Tras el cierre de las 400 filas, asignar
   la celda en EPSG:25830. Los bordes o la precisión que alcanza un borde
   dejan la consulta fuera de Recall exacto y dentro de GeoRecall.
   Los huecos de catálogo cuentan como fallo exacto. Separar la
   observación, las referencias geográficas y los rankings de inferencia.
   Registrar bajo control del custodio las 50 plazas, las reservas y
   los motivos de sustitución. Validar región, estrato, desigualdad de
   ubicaciones y fuentes antes de autorizar la cohorte. Los expedientes
   independientes de desarrollo se rigen por el mismo contrato de evidencia
   con identificadores disjuntos y se excluyen de las 50 plazas.
5. Mantener las 50 ubicaciones en los ocho brazos, incluso en fallos.
   Con menos de nueve vistas válidas y un déficit acreditado, el brazo D1
   cierra como `coverage_missing`. Conserva el último Top-10 CT2L como
   diagnóstico y cuenta como fallo en las métricas primarias de ese
   brazo. Las incidencias de adquisición o ejecución se registran como
   `failed`. Los fallos de oportunidades VLM o la neutralidad de OSM
   pueden conservar un ranking válido con el fallback ordinario. Informar
   de cobertura por brazo y de resultados condicionados a cobertura como
   análisis secundario, con su propio denominador.

### Adaptador del runtime ordinario

El [lanzador de campaña](../scripts/run_factorial_runtime.py) reutiliza
el montaje de FastAPI y las sesiones ordinarias ampliadas. Los tres
interruptores usan el contrato `InteractiveStart`. El observador simulado
responde mediante `Answer` en modo testigo. El ID de sesión deriva del sello del manifiesto,
de la consulta y de la variante. La reanudación enlaza la misma sesión y
las etapas ya registradas. Una interrupción antes de persistir la sesión
cierra como fallo técnico. Los directorios del expediente se crean por
separado de 8080 y de los históricos.

`prepare` fija los hashes del texto, del catálogo, de los activos de
runtime trazados y del protocolo sin iniciar FastAPI ni modelos.
`run` exige autorización vigente ligada al manifiesto, el perfil
DialogueVPR calificado y el worker visual aprobado. Conserva los
preflight, postflight, cgroups y StageLease ordinarios y la ausencia
de reintentos automáticos. El runtime necesita un inventario
fotográfico y acceso autorizado a una caché local o al proveedor.

Cada pregunta activa el servicio del observador en su propia cuenta Linux.
El lanzador vincula su identidad y la cohorte con `--observer-manifest` y
usa `--observer-socket` durante el recorrido. El resultado del observador
se persiste por ronda antes de entregarlo a la transición ordinaria. El
[protocolo operativo](FACTORIAL_SIMULATED_OBSERVER.md) describe aislamiento,
presupuesto, reanudación y procedencia.

El ledger distingue `succeeded`, `valid_without_refinement`,
`coverage_missing` y `failed`. La falta de cobertura de un
refinamiento opcional queda indicada en su etapa aunque exista un
ranking válido. Se registra el tiempo del servicio por etapa y el
tiempo total de la sesión, que incluye preparación y generación de la respuesta simulada.
`evaluate` verifica los 400 terminales y su cierre antes de abrir
el sidecar autorizado. Exporta resultados por consulta y brazo en
JSON y métricas agregadas en CSV.

La comprobación focalizada cubrió los ocho interruptores con un
doble, la sesión ordinaria aislada E0–E3 con tres pausas, el handoff
OSM–VLM, una falta de panel diferenciada de un fallo de adquisición,
y la reanudación del ledger sin relanzamiento. La campaña sigue
pendiente de la calificación de B-11, del cierre metodológico
de la cohorte, de la congelación de los perfiles y de la
autorización del manifiesto definitivo.


## Proyección factorial con los pares CUDA de desarrollo

Los tiempos siguientes son **proyecciones parciales** de 400 ejecuciones
y 50 por variante. El flujo entero sigue sin una Q1 válida ni una cohorte
definitiva. La referencia anterior de **165,89–223,36 h** (aproximadamente
166–223 h), más el diálogo no medido, conserva su valor histórico.
El VLM se proyecta con tiempos del worker completo. Los perfiles CUDA siguen siendo
de desarrollo y la campaña conserva la selección explícita de CPU mientras
se califica la configuración definitiva.

Cada operación se descompone en inferencia o cálculo, verificación de
activos y carga, y el resto de pared. El resto incluye preflight, cierre,
postflight, liberación y la preparación o persistencia que conste en cada
reloj. La liberación externa se verificó en los recibos y queda dentro de
supervisión. Su duración aislada no está disponible de forma homogénea.
La adquisición fotográfica, OSM y Codex se contabilizan aparte.

| Etapa y supuesto | Inferencia o cálculo (s) | Verificación y carga (s) | Supervisión, preparación y liberación (s) | Subtotal (s) |
|---|---:|---:|---:|---:|
| Qwen E0 CUDA, ventana viva | 10,16 | 9,45 | 22,80 | 42,40 |
| Qwen E0 CUDA, estimación de ruta ordinaria | 10,16 | 9,45 | 31,22 | 50,82 |
| Qwen E0 CPU, referencia anterior | 63,15 | 0,34 | 54,68 | 118,17 |
| Qwen CUDA E1, operación ordinaria | 12,06 | 9,47 | 31,35 | 52,88 |
| Qwen CUDA E2, operación ordinaria y revisión pendiente | 13,70 | 9,47 | 30,84 | 54,01 |
| Qwen CUDA E3, operación ordinaria | 10,44 | 9,47 | 30,88 | 50,78 |
| Qwen CPU E1–E3, suma estimada de tres actualizaciones | 186,90 | 1,04 | 95,25 | 283,19 |
| CrossText2Loc FP32 por recuperación exhaustiva de 1.671 candidatos | 0,30 | 4,98 | 29,75 | 35,03 |
| F5.3 CPU restringido, par conforme | 204,02 | 8,40 | 17,87 | 230,28 |
| F5.3 CPU, proxy conservador de la etapa histórica | 218,65 | 0,32 | 58,42 | 277,39 |
| VLM CUDA, cuatro vistas admisibles en un worker residente | 25,84 | 8,37 | 44,59 | 78,79 |
| VLM CUDA, cinco vistas con residencia estimada | 31,09 | 8,37 | 50,47 | 89,93 |
| VLM CUDA, cinco workers de una vista estimados | 51,32 | 42,01 | 139,10 | 232,43 |

- **OSM.** Se estiman 5,13 s por cálculo geométrico activo. F5.3 conserva
  CPU restringido. La generación CUDA de 22,92 s quedó en un terminal
  detenido por telemetría y se excluye de las proyecciones.
- **Adquisición fotográfica VLM.** Se añaden 10,04 s por consulta con VLM,
  tomados de un recorrido de diez descargas. Se conserva la cobertura de
  los cinco tramos. El favorable usa las cuatro vistas que pasaron la
  geometría en el archivo. El esperado permite cinco admisiones y añade
  la mediana del coste de una vista caliente. El conservador reserva
  cinco vistas con ciclos de supervisión propios. La adquisición de un
  panel de nueve fotos de DialogueVPR queda por medir.
- **Codex.** Se usan 3,60 s por respuesta como referencia de una sonda
  previa. Las pruebas reales y la espera por cuota pueden cambiar este
  tiempo. La proyección de **395–397 créditos para hasta 600 respuestas**
  sigue pendiente de la cuenta definitiva.
- **DialogueVPR.** \(D\) representa segundos pendientes por ronda. Incluye
  adquisición del panel, inferencia DQ-Pilot, carga y liberación de ese
  modelo, supervisión y la diferencia entre la latencia real y los
  3,60 s de Codex. Se modela una, dos o tres rondas en los escenarios
  favorable, esperado y conservador. Las actualizaciones Qwen y las
  recuperaciones CT2L correspondientes ya están contabilizadas. Los
  tiempos de Qwen E0 incorporan 8,42 s estimados de preflight adicional
  en el escenario esperado. En el conservador se selecciona CPU de
  antemano para Qwen textual.

Cada cifra con \(D\) expresa una función en segundos. Las noches de ocho
horas se calculan con el techo del acumulado. Se muestran antes de
añadir las etapas pendientes en los brazos con DialogueVPR.

### V1 · D0-O0-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 1,29 | 1,08 | 1,08 | 1 |
| Esperado | 1,43 | 1,19 | 1,19 | 1 |
| Conservador | 2,55 | 2,13 | 2,13 | 1 |

### V2 · D1-O0-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 2,82 + 1D/60 | 2,35 + 50D/3600 | 3,42 + 50D/3600 | 1 |
| Esperado | 4,50 + 2D/60 | 3,75 + 100D/3600 | 4,94 + 100D/3600 | 1 |
| Conservador | 9,20 + 3D/60 | 7,67 + 150D/3600 | 9,80 + 150D/3600 | 2 |

### V3 · D0-O1-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 5,21 | 4,35 | 7,77 + 50D/3600 | 1 |
| Esperado | 5,35 | 4,46 | 9,40 + 100D/3600 | 2 |
| Conservador | 7,26 | 6,05 | 15,85 + 150D/3600 | 2 |

### V4 · D0-O0-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 2,77 | 2,31 | 10,08 + 50D/3600 | 2 |
| Esperado | 3,10 | 2,58 | 11,99 + 100D/3600 | 2 |
| Conservador | 6,59 | 5,50 | 21,35 + 150D/3600 | 3 |

### V5 · D1-O1-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 6,74 + 1D/60 | 5,62 + 50D/3600 | 15,69 + 100D/3600 | 2 |
| Esperado | 8,42 + 2D/60 | 7,02 + 100D/3600 | 19,00 + 200D/3600 | 3 |
| Conservador | 13,91 + 3D/60 | 11,59 + 150D/3600 | 32,94 + 300D/3600 | 5 |

### V6 · D1-O0-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 4,30 + 1D/60 | 3,58 + 50D/3600 | 19,27 + 150D/3600 | 3 |
| Esperado | 6,17 + 2D/60 | 5,14 + 100D/3600 | 24,14 + 300D/3600 | 4 |
| Conservador | 13,25 + 3D/60 | 11,04 + 150D/3600 | 43,98 + 450D/3600 | 6 |

### V7 · D0-O1-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 6,69 | 5,58 | 24,85 + 150D/3600 | 4 |
| Esperado | 7,02 | 5,85 | 29,99 + 300D/3600 | 4 |
| Conservador | 11,30 | 9,42 | 53,40 + 450D/3600 | 7 |

### V8 · D1-O1-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 8,22 + 1D/60 | 6,85 + 50D/3600 | 31,70 + 200D/3600 | 4 |
| Esperado | 10,09 + 2D/60 | 8,41 + 100D/3600 | 38,40 + 400D/3600 | 5 |
| Conservador | 17,95 + 3D/60 | 14,96 + 150D/3600 | 68,36 + 600D/3600 | 9 |

### Acumulado de las 400 ejecuciones

| Escenario | Horas modeladas | Rondas sin latencia completa | Noches de 8 h, parte modelada |
|---|---:|---:|---:|
| Favorable | 31,70 | 200 | 4 |
| Esperado | 38,40 | 400 | 5 |
| Conservador | 68,36 | 600 | 9 |

Cada acumulado añade el número de rondas de la tabla multiplicado por
\(D/3600\). La validación de tiempos completos exige la pregunta DQ-Pilot,
el VLM CUDA en la ruta ordinaria, la cohorte y los preflight/postflight
del flujo sin interrupciones. El presupuesto tampoco incluye las tareas
humanas de recogida y revisión de expedientes. [Mediciones y recibos](EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

## Recepción de evidencias y estado de calibración tras la consulta CUDA

La ficha conserva las 50 plazas del marco sellado. Por región hay
8 cortas, 9 medias y 8 largas. El archivo local incorpora procedencia,
fecha, coordenada y orientación de cámara para 3.686 registros de
Centro y 3.520 de Retiro. Hay 519 cámaras equirectangulares en Centro
y 177 equirectangulares y 5 esféricas en Retiro. Las 18 fotografías
del muestreo de desarrollo incluyen observaciones revisadas, nueve
por región. Quedan **0/50** expedientes admitidos. Faltan la posición
verificada del observador, su precisión, el vínculo con una vista del
lugar, conservación de autoría y licencia por activo y confirmación
de uso con Codex. Las plazas carecen de un vínculo acreditado con
las fotografías del inventario regional.
[Ficha de las 50 plazas](../.runtime/mvp-general-development/fase-05-marco-factorial-20261129/inventario-evidencias/plazas.csv) ·
[Inventario local](../.runtime/mvp-general-development/fase-05-marco-factorial-20261129/inventario-evidencias/fuentes-locales.json).

El custodio necesita un registro por plaza con un texto español original,
coordenadas WGS84, método de medida, precisión de hasta 25 m, fecha,
fotografías de la posición y panorámicas si existen. Registrará el acimut
cuando esté acreditado, los enunciados visibles y su verificación
independiente. Cada vista conserva fecha, origen, autoría, licencia y
autorización de procesamiento en Codex. Los expedientes de calibración
siguen una recogida equivalente con identificadores y ubicaciones
independientes de las 50 definitivas. H38–H61 sigue sellado.

El barrido offline de OSM conserva cuatro valores de β y dos políticas
frente a CT2L. Para β positivo 0,1 hubo 13 movimientos en E0 compartido,
45 en H33 positivo y cero en el control neutral. Se conservaron doce
combinaciones de radio y tamaño mínimo sobre tres rankings ampliados.
Por ejemplo, con mínimo dos, el radio de 0 m dejó 18 candidatos aislados
y el de 50 m dejó 16. Los siete cotejos siguen sin una pareja admisible
texto–referencia–ranking ampliado. Los datos describen sensibilidad y
cobertura. La elección de ponderaciones OSM, presupuesto VLM, reranking
y agrupamiento sigue pendiente de una cohorte de calibración elegible.
[Sensibilidad de los archivos de desarrollo](../.runtime/mvp-general-development/fase-05-calibracion-offline-20261129/sensitivity-summary.json).

### Componentes del presupuesto de 400 ejecuciones

La consulta de 8080 quedó detenida durante Qwen antes de presentar un
ranking. Se mantienen como proyecciones parciales **31,70 / 38,40 / 68,36 h**,
en escenarios favorable, esperado y conservador. La serie histórica
es **165,89 / 184,44 / 223,36 h**. El volumen definitivo mantiene las mismas
50 descripciones, ocho variantes, 200 brazos con diálogo, hasta 600
respuestas, `N=50`, `K_dialogue=10` y `K_output=10`. Cada brazo conserva
Recall@K y GeoRecall@K.

| Componente adicional o supuesto de coste | Estado |
|---|---|
| Inferencia y supervisión de DialogueVPR | Pendientes de una Q1 válida y un recorrido completo. |
| Adquisición del panel DialogueVPR | Pendiente de medir con el mínimo operativo de nueve fotos. |
| Actualizaciones textuales | Incluidas con los tiempos de desarrollo para Qwen E1–E3. El coste efectivo depende de las rondas completadas. |
| Recuperaciones posteriores | Incluidas como tramos CT2L FP32 de 35,03 s por recuperación, antes de medir su recorrido continuo. |
| Respuestas de Codex | Se modelaron 3,60 s por respuesta como referencia de desarrollo y 395–397 créditos provisionales. Quedan por acreditar la cuota, el coste efectivo y las esperas. |
| Transferencias entre equipos | Pendientes de ubicación, acceso, peso de los activos y autorización. |

El saldo debe verificarse en la cuenta Codex definitiva, con el número
de llamadas, créditos disponibles y fecha de vigencia. Para la prueba de
aislamiento hacen falta los dos UID, el grupo del socket y la ruta y
permisos del GT bajo custodia. Antes de congelar la campaña se comprobará
que el ejecutor no puede leer el GT y que la proyección al modelo
se limita a las evidencias del expediente observacional.

## Preparación de expedientes con fuentes visuales autorizadas

La criba offline cruzó, en EPSG:25830, los 259 puntos de visita del
marco sellado con los metadatos regionales Mapillary ya archivados.
Solo se contabilizó la existencia de una cámara en dos radios de
búsqueda. Las 25 plazas de cada zona conservan orden y estratos, con
asignación de punto pendiente.

| Región | Puntos del marco | Cámara a ≤25 m | Cámara a ≤100 m | Panorámica a ≤25 m | Panorámica a ≤100 m |
|---|---:|---:|---:|---:|---:|
| Centro | 166 | 33 | 90 | 9 | 29 |
| Retiro | 93 | 21 | 73 | 2 | 20 |

Las columnas son acumuladas por radio. Los radios sirven para buscar
vistas. La precisión del observador debe acreditarse con su propio
método y evidencia. El cruce deja 0/50 expedientes admitidos y 0/50
asignaciones definitivas. El orden del marco se conserva aunque una
reserva posterior tenga mejores imágenes. [Cobertura y huella del marco](../.runtime/mvp-general-development/fase-04-calificacion-cuda-20261130/photo-coverage.json).

### Flujo por plaza

1. El custodio recupera la plaza y el punto que le corresponda en el
   orden vigente. Registra accesibilidad e independencia frente a
   calibración, desarrollo y otras plazas. Usa la reserva preordenada
   si procede una exclusión conforme al protocolo y registra el motivo
   antes de cualquier inferencia.
2. Busca primero observaciones de campo disponibles y fotos originales
   con procedencia verificable. Si hace falta complementar la escena,
   consulta panorámicas o secuencias autorizadas desde la posición
   aproximada. Mapillary permite preseleccionar por fecha, tipo de
   cámara, orientación, posición y secuencia. Conserva la fuente de
   posición y acimut como metadatos, el autor, fecha e identificación
   del activo, licencia, URL de origen, hash y permiso de procesamiento.
   [Licencia y atribución Mapillary](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data) ·
   [Posiciones calculadas por Mapillary](https://help.mapillary.com/hc/en-us/articles/115001778685-Mapillary-Time-Travel-feature-view-changing-scenes-over-time).
3. Acredita el punto del observador con una medición de campo y su
   incertidumbre, o con una reconstrucción revisada a partir de
   referencias cartográficas independientes y varios elementos visibles.
   Documenta método, precisión de hasta 25 m, fecha y revisión. La
   ortofoto PNOA o cartografía de precisión conocida sirve de apoyo
   para contrastar la posición. Una foto de Wikimedia Commons
   puede complementar elementos visibles si la ficha permite verificar
   perspectiva, captura y condiciones de uso del archivo concreto.
   [Ortofotos PNOA](https://pnoa.ign.es/pnoa-imagen/visualizadores-y-servicios-web) ·
   [Licencia IGN/CNIG](https://www.ign.es/web/politica-datos) ·
   [Reutilización en Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons%3AReuse).
4. El revisor coteja el literal con la perspectiva del observador, la
   escena fechada y la observabilidad de cada evidencia. Contrasta el
   acimut y el campo de visión para sostener izquierda, derecha y demás
   relaciones egocéntricas. Registra discrepancias por cambios de fecha,
   oclusión, panorámica desplazada o secuencias de la misma vista. Para
   una descripción humana se conserva el texto original. La
   ficha enlaza cada enunciado admitido a uno o más activos.
5. El custodio sella el expediente tras verificar los hashes, el texto
   exacto, precisión y método, la revisión independiente y autorización
   de cada vista. La referencia, las coordenadas y los identificadores
   de las fuentes permanecen en custodia privada. El ejecutor recibe el
   ID opaco de consulta y la descripción bajo el contrato vigente.

Son automatizables el inventario, la búsqueda preliminar y la deduplicación
por secuencia o hash, el control formal de metadatos y la preparación
del dossier. Con fotografías de campo completas o panorámicas contrastables
se puede preparar un borrador con ese flujo. Requieren intervención humana
la verificación de posición y precisión, orientación ambigua, autoría o
permisos inciertos, correspondencia de fecha o perspectiva y descripciones
de campo. Cuando falten vistas contrastables o se desconozca la posición,
la recogida en campo es la vía de preparación. Las 50 plazas siguen
pendientes de comprobación humana para admisión.

### Calibración independiente con descripciones sintéticas

La autorización vigente cubre la redacción de textos sintéticos a
partir de fotos reales verificadas en ambas particiones. La
recepción inicial prevé seis ubicaciones, tres por región, con una
descripción corta, una media y una larga en cada región. Las bandas son
25–45, 55–85 y 100–140 palabras. La recogida debe acreditar una precisión
de hasta 25 m y 100 m de separación entre ubicaciones y respecto al
desarrollo histórico y al conjunto definitivo. El custodio registra
las exclusiones en la asignación definitiva según el orden predeclarado.
[Fichas de recepción de calibración](../.runtime/mvp-general-development/cierre-tfg-20261130/recepcion-calibracion.json).

Hay seis fichas preparadas y cero referencias elegibles. Los 18 JPEG del
inventario regional son vistas de desarrollo y carecen de vínculo con una
posición independiente acreditada. La ficha histórica de Plaza Mayor
pertenece al trabajo previo de observación. Las siete referencias históricas
siguen en 0/7 para métricas sobre el catálogo ampliado. La recogida arranca
con fotos propias fechadas y una medición de campo. Una fuente alternativa
requiere verificación del punto de toma, la fecha y el permiso aplicable.

El custodio prepara vistas saneadas y enunciados observables, con la
orientación cuando esté acreditada. Codex recibe ese material para redactar
el literal en español. Un revisor vincula cada frase a una o más vistas y
registra lo que queda fuera de campo, resulta ilegible o depende de una
orientación desconocida. Si faltan observaciones para alcanzar la banda,
se recogen vistas adicionales compatibles. El expediente privado conserva
posición, precisión, fotos, hashes, fecha, procedencia, versión de Codex,
instrucciones y revisión. La inferencia recibe el ID opaco y el literal.

La calibración puede arrancar con E0 al disponer de expedientes admitidos
y autorización de ejecución. Se propone un contraste pareado por ajuste
sobre los mismos textos y reservas, con los siguientes límites.

| Componente | Contraste inicial propuesto |
|---|---|
| Ponderación OSM | CT2L frente a ajuste positivo β = 0,10 con la cobertura mínima vigente. Reutilizar los dictámenes geométricos. |
| Presupuesto VLM | Una vista frente a un máximo de cuatro. Congelar el orden de oportunidades por tramo y reutilizar los veredictos de entradas idénticas. |
| Reranking | Orden de entrada frente a `original_beta_0.1` con los mismos claims. Registrar promociones, pérdidas y fallback por ausencia, rechazo o neutralidad. |
| Agrupamiento | 0 m frente a 25 m con mínimo de dos. Medir estabilidad y aislamiento sobre el mismo Top-10. |
| Cobertura | Registrar vistas geométricamente compatibles, admitidas y distintas por región y tramo. Mantener como dato el déficit para el panel de nueve. |
| Observador | Cotejar el soporte de las respuestas Q1–Q3 y su coste con las evidencias privadas, incluidas las respuestas que expresan que algo no se distingue. Requiere DialogueVPR calificado y el observador acreditado. |

El evaluador accede a las referencias elegibles después de sellar los
rankings. Publica sus denominadores con Recall@1/5/10 y GeoRecall@1/5/10.
La revisión de texto cuantifica soporte por frase y cumplimiento de banda
y contrasta el estilo con descripciones humanas de campo de calibración
cuando estén disponibles. El ajuste de configuraciones se limita a
calibración según el protocolo vigente. H38–H61 permanece sellado.

### Seis fuentes visuales examinadas para calibración

Se revisaron seis fotografías originales de autores identificados
mediante sus miniaturas de Wikimedia Commons, tres por distrito. Las
seis fichas de origen publican fecha de toma, posición de cámara y rumbo.
Las miniaturas y sus hashes quedan en el expediente privado junto con
las observaciones visibles. La menor separación nominal entre tomas es
266 m. El custodio debe comprobar la independencia respecto al
desarrollo anterior y las posiciones que se asignen a la cohorte sellada.
[Registro de fuentes y pendientes por ubicación](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-de-fuentes.json).

| Zona | Banda propuesta | Toma | Evidencia y verificación pendiente |
|---|---|---|---|
| Centro | Corta | [Puerta Cerrada](https://commons.wikimedia.org/wiki/File:Cruz_-_Plaza_de_Puerta_Cerrada_-_Madrid_01.jpg) | Punto de cámara e incertidumbre acreditados a partir del pedestal y el borde de calzada. |
| Centro | Media | [Plaza de España](#plaza-de-españa--expediente-preparado-para-revisión-independiente) | Revisión independiente del expediente preparado. |
| Centro | Larga | [Plaza de la Paja](https://commons.wikimedia.org/wiki/File:Visual_Plaza_de_la_Paja.jpg) | Punto de cámara e incertidumbre medidos junto a un elemento fijo y acimut del encuadre verificado. Los campos EXIF de error y rumbo figuran a cero. |
| Retiro | Corta | [Estatua de Don Enrique II](https://commons.wikimedia.org/wiki/File:Don_Enrique_II-Madrid-Retiro_Park_02.jpg) | Punto de cámara e incertidumbre frente a la estatua y una vista más amplia desde el mismo punto. |
| Retiro | Media | [Estanque del Palacio de Cristal](https://commons.wikimedia.org/wiki/File:Vista_-_Estanque_del_Palacio_de_Cristal_-_Madrid_01.jpg) | Punto de cámara e incertidumbre cotejados con el adorno fijo y la orilla y una vista de contexto desde ese punto. |
| Retiro | Larga | [Estanque Grande](https://commons.wikimedia.org/wiki/File:Estanque_Grande_del_Buen_Retiro._Madrid.jpg) | Punto de cámara e incertidumbre cotejados con referencias fijas de la orilla y el monumento. |

Los recuentos quedan en **0/6 admitidos** y **1 borrador** privado.
Wikimedia devolvió HTTP 429 en cuatro lecturas parciales de EXIF
original. Las tomas complementarias deben tener fecha y perspectiva
compatibles con la fotografía de origen.

### Plaza de España — Expediente preparado para revisión independiente

Se leyó el EXIF del JPEG original y se cotejó su SHA-1 con el publicado
por Wikimedia Commons. La posición y la fecha de toma coinciden con
la ficha del archivo, donde WMrapids declara autoría propia y CC0 1.0.
El tag GPS 31, `GPSHPositioningError`, contiene 48430/11407 m, que se
redondean a **4,25 m reportados**. Los tags 16 y 17 indican **54,89°**
respecto al norte verdadero. La precisión sigue pendiente de acreditación.
[Ficha de Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Plaza_de_Espa%C3%B1a,_Madrid_-_Night.jpg) ·
[Especificación EXIF](https://www.cipa.jp/std/documents/e/DC-008-2012_E.pdf) ·
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

Desde la posición EXIF, el snapshot OSM sitúa el Edificio España a
36,64° y la Real Compañía Asturiana de Minas a 55,84°, usando la media
de los vértices de cada huella como anclaje. El rótulo RIU se ve a la
izquierda del edificio con cúpula, en el mismo orden angular.
El acimut EXIF queda a la derecha del anclaje del edificio que aparece
aproximadamente centrado. Se acredita la compatibilidad del orden de
las fachadas. El punto exacto, su incertidumbre y el rumbo efectivo
requieren comprobación independiente.
[Edificio España](https://www.esmadrid.com/informacion-turistica/edificio-espana) ·
[Real Compañía Asturiana de Minas](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos-y-Edificios-Singulares/Edificios-singulares/Real-Compania-Asturiana-de-Minas/?vgnextchannel=83bc3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=6e08f7d9560a4510f7d9560a45102e085a0aRCRD).

El expediente existente conserva la miniatura, el enlace al original,
sus huellas, la lectura EXIF, el cotejo angular y el borrador sintético
de **65 palabras**.
El revisor debe acreditar la posición con incertidumbre de hasta 25 m,
contrastar la orientación cuando se use para sostener un enunciado
y ligar el texto a la vista fechada. El custodio verifica la separación
de al menos 100 m respecto a las demás ubicaciones de calibración,
el desarrollo histórico y la cohorte definitiva, verifica el permiso de
procesamiento y sella el literal tras la revisión. La admisión sigue
pendiente. [Expediente privado y criterios de revisión](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-de-fuentes.json).

El cotejo por enunciado vinculó los cinco fragmentos del borrador a la
miniatura de 960 × 720 por hash. Clasificó arquitectura y formas fijas,
y dejó registrada la iluminación como condición de la toma. La imagen
sostiene relaciones dentro del encuadre y rasgos visibles. La ficha de
Turismo Madrid y el documento municipal corroboran el entorno urbano.
La revisión del titular y la incertidumbre métrica del punto siguen
pendientes. [Cotejo privado](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-enunciados-plaza-espana-20261130.json) ·
[Torre de Madrid](https://www.esmadrid.com/informacion-turistica/torre-madrid) ·
[Documento municipal](https://www.madrid.es/UnidadesDescentralizadas/UrbanismoyVivienda/Urbanismo/PlazaEspa%C3%B1a/InformacionRelacionada/Ficheros/documentoinformativoplazaespa%C3%B1a.pdf).


### Cotejo acotado de fuentes alternativas para Estanque Grande

El contorno `natural=water` del snapshot local OSM del Retiro se proyectó
junto a los geotags públicos en EPSG:25830. El original de septiembre de 2021
queda dentro del agua, a **35,23 m** del contorno. Su punto de captura y la
posible posición de toma sobre el agua siguen sin acreditar. La ficha del
embarcadero de 2024 también sitúa su punto nominal dentro del polígono.
Ambas quedan fuera de la admisión a falta de evidencia independiente.
[Ficha original](https://commons.wikimedia.org/wiki/File:Estanque_Grande_del_Buen_Retiro._Madrid.jpg) ·
[Embarcadero de 2024](https://commons.wikimedia.org/wiki/File:067_Estanque_Grande_del_Retiro_(Madrid),_angle_nord-est,_embarcador.jpg).

| Fuente | Distancia al contorno desde fuera del agua | Punto más cercano del marco sellado |
|---|---:|---:|
| [Orilla de 2021, Benjamín Núñez González](https://commons.wikimedia.org/wiki/File:Estanque_del_Retiro,_Madrid,_España,_2021_03.jpg) | 4,56 m | 28,53 m |
| [Monumento en 2015, Liberaler Humanist](https://commons.wikimedia.org/wiki/File:Monument_to_Alfonso_XII_of_Spain,_Estanque_del_Retiro,_Madrid,_2015.jpg) | 2,54 m | 17,71 m |
| [Panorama en 2026](https://commons.wikimedia.org/wiki/File:360_panorama_Monument_to_Alfonso_XII_Madrid_2026-08-15_04-29-59_1.jpg) | 13,68 m | 24,84 m |

Cada una de las dos últimas fichas deja un punto del marco a **distancia
nominal** de hasta 25 m. Quedan pendientes el cotejo de los originales y
la incertidumbre de posición, la perspectiva compatible y el dictamen del
custodio. El marco de muestreo y la admisión siguen pendientes de esas
comprobaciones. En Plaza de España, el dato EXIF de 4,25 m sigue siendo el
reportado por la cámara. La ortofoto oficial permite comprobar la posición
frente a referencias fijas con precisión publicada del producto cartográfico.
La incertidumbre del punto de toma requiere su propio cotejo.
[Recibo privado del cotejo](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/cotejo-estanque-grande-20261130.json) ·
[Ortofotos PNOA del IGN](https://pnoa.ign.es/web/portal/pnoa-imagen/ortofotos-pnoa-maxima-actualidad).

#### Comprobación local de los originales y copias

Se inspeccionaron en solo lectura los JPEG de los expedientes
existentes. La copia de Plaza de España de 960 × 720 carece de EXIF
GPS. Los 4,25 m y 54,89° proceden de la lectura archivada del
original y requieren acreditar incertidumbre y orientación del
punto. Se conserva el borrador para revisión del titular. La
fotografía de la orilla de 2021 de 4.032 × 3.024 conserva
coordenadas en EXIF, pero carece de los tags de rumbo e
incertidumbre horizontal. Su punto nominal más próximo queda a
28,53 m del marco. Los originales de las alternativas de 2015 y
2026 no figuran en el directorio local de revisión. Las distancias
de 17,71 m y 24,84 m siguen siendo nominales.
[Expedientes de revisión](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-de-fuentes.json) ·
[Cotejo del estanque](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/cotejo-estanque-grande-20261130.json).

Siguen pendientes la validación independiente de posición de
cámara, la incertidumbre, el cotejo del custodio y la revisión
personal. El estado de admisión queda en 0/6 para calibración
y 0/50 para evaluación. Los puntos del marco conservan su orden.

El tokenizador de CT2L cargó el borrador sintético de Plaza de
España en español sin truncar. Son 65 palabras y **114 posiciones**,
112 de contenido más inicio y fin. El SHA-256 del literal es
`42476af024b1d42a22299a371e478bb0c95380ae7ed667670455e494ade476fa`.
Se verificó la huella de la vista asociada. Queda por medir la
consulta cartográfica admitida y sus acumulaciones E1–E3 contra
las 300 posiciones. La galería privada existente queda disponible
para la revisión personal.
[Galería privada](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/revision-calibracion.html).

Se midió también una composición cartográfica manual en inglés
del borrador y tres adiciones de ejemplo visibles en el encuadre.
CT2L registró **79 / 101 / 120 / 143 posiciones** incluyendo inicio
y fin, con truncamiento desactivado. Los textos y huellas por
estado se conservan para revisión. La medición usa el tokenizador
sin inferencia Qwen o CT2L y la referencia sigue pendiente de
admisión.
[Cotejo privado de composición y tokens](../.runtime/mvp-general-development/cierre-tfg-20261130/fuentes-calibracion/cotejo-ct2l-composicion-plaza-espana-20261130.json).

Se leyeron 512 KiB de cabecera de cada original de las
alternativas de 2015 y 2026 para comprobar su GPS EXIF.
Ambas cabeceras contienen latitud y longitud y carecen de
`GPSHPositioningError` y `GPSImgDirection`. El panorama
es equirectangular y las coordenadas describen un punto
nominal. La posición de cámara y su incertidumbre requieren
acreditación independiente. El recibo identifica las fuentes,
los rangos HTTP 206 y las huellas de los prefijos.
[Metadatos extraídos](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/retiro-public-exif-prefix.json) ·
[Ficha de 2015](https://commons.wikimedia.org/wiki/File:Monument_to_Alfonso_XII_of_Spain,_Estanque_del_Retiro,_Madrid,_2015.jpg) ·
[Ficha de 2026](https://commons.wikimedia.org/wiki/File:360_panorama_Monument_to_Alfonso_XII_Madrid_2026-08-15_04-29-59_1.jpg).

### Cotejo de las 50 plazas

La tabla conserva los 50 identificadores en su orden y las bandas 8/9/8
por región. Se verificaron las huellas del marco, la recepción, la ficha de
plazas y los metadatos regionales vinculados a los 259 puntos. Hay 54 puntos
con una cámara a 25 m o menos, 33 en Centro y 21 en Retiro. Las 50 plazas
siguen sin asignación y requieren medir la posición y recoger el literal
y la evidencia. Las 50 tienen precisión desconocida y compatibilidad de
vistas pendiente. Las fotos propias son la vía de recogida de campo. PNOA
sirve para cotejo posicional y Commons puede aportar vistas complementarias
con perspectiva y permiso verificados por archivo.
[Tabla por plaza](../.runtime/mvp-general-development/cierre-tfg-20261130/tabla-50-plazas.csv) ·
[Recibo del cotejo](../.runtime/mvp-general-development/cierre-tfg-20261130/cotejo-expedientes.json).

### Recogida de las 50 observaciones en una visita por punto

Procedimiento histórico de recogida presencial. La admisión vigente
permite preparar expedientes con fuentes remotas verificadas y texto
sintético. [Criterios actuales](#admisión-de-referencias-y-textos-sintéticos).

1. El custodio carga el marco y la tabla existentes, aplica las exclusiones
   predeclaradas y vincula cada plaza al siguiente punto elegible de su
   región. Resuelve la accesibilidad pendiente al llegar. Documenta
   cualquier exclusión y usa la siguiente reserva del orden sellado. La
   cobertura fotográfica se consulta después de asignar el punto. Una vez
   asignados, se pueden agrupar los puntos en recorridos de campo por región.
2. En cada parada, el observador exporta una lectura GNSS estabilizada con
   latitud y longitud WGS84, error horizontal informado por el dispositivo
   y fecha y hora. Conserva la lectura original o una captura de la pantalla
   que muestre esos campos. Identifica la acera, esquina o elemento fijo desde
   el que hizo la toma. Si el dispositivo supera 25 m o carece de una medida
   de precisión, el custodio documenta el cotejo del punto de toma con
   referencias cartográficas independientes antes de admitirlo.
3. Sin cambiar de posición, el observador toma una fotografía amplia
   hacia la escena descrita y, cuando sea posible, una panorámica o dos
   tomas laterales desde el mismo punto. Usa el número de plaza y el orden
   de captura para asociar los originales al registro GNSS. Para anotar
   izquierda, derecha o rumbos, registra el acimut al comenzar, su método
   y si se refiere al norte verdadero. Las vistas sin acimut documentado
   conservan las evidencias visibles que no dependen de esa orientación.
   [Ortofotos para cotejar el punto de toma](https://pnoa.ign.es/pnoa-imagen/especificaciones-tecnicas).
4. Desde la misma parada, la persona escribe o dicta el texto inicial en
   español según la banda asignada. Puede comprobar el recuento en el
   dispositivo y confirmar la transcripción antes de salir del punto.
   Entrega una sola carpeta con el ID, texto, prueba GNSS y fotografías
   originales. Registra autoría, permiso de procesamiento en Codex y
   procedencia cuando use una imagen de terceros.
5. De vuelta, el custodio puede cotejar por lote el recuento, las fechas,
   los hashes, los duplicados y la independencia. El revisor
   acredita el vínculo texto–posición–vista y marca los enunciados
   respaldados y los detalles fuera de campo, ilegibles u ocultos. Las
   vistas adicionales de fuentes autorizadas se incorporan solo cuando
   la fecha y la perspectiva son compatibles. Se sella el GT y se aplica
   la proyección privada del observador, que conserva solo el material
   necesario para Q1–Q3. El ejecutor recibe el ID opaco y el texto.
   [Formato del expediente del observador](FACTORIAL_SIMULATED_OBSERVER.md#formato-y-congelación).

La tarea humana por observación es medir, fotografiar y confirmar el texto
durante una parada. El cotejo por lote se concentra en la revisión de
excepciones y el sellado. Los textos de las 50 plazas siguen siendo
humanos según el protocolo vigente.

## Coste por variante tras el preflight de H33

El intento del 30 de noviembre terminó antes de inferencia. Se conservan
las proyecciones parciales vigentes y el histórico de 165,89 / 184,44 /
223,36 h. Las cifras por variante provienen de las estimaciones actuales
de sus componentes y son por 50 ejecuciones. Incluyen 3,60 s por ronda
de Codex en los cuatro brazos con diálogo, a modo de referencia provisional.

| Variante | Favorable (h) | Esperado (h) | Conservador (h) | Rondas pendientes de coste completo |
|---|---:|---:|---:|---:|
| V1 · D0-O0-V0 | 1,08 | 1,19 | 2,13 | 0 |
| V2 · D1-O0-V0 | 2,35 | 3,75 | 7,67 | 50 / 100 / 150 |
| V3 · D0-O1-V0 | 4,35 | 4,46 | 6,05 | 0 |
| V4 · D0-O0-V1 | 2,31 | 2,58 | 5,50 | 0 |
| V5 · D1-O1-V0 | 5,62 | 7,02 | 11,59 | 50 / 100 / 150 |
| V6 · D1-O0-V1 | 3,58 | 5,14 | 11,04 | 50 / 100 / 150 |
| V7 · D0-O1-V1 | 5,58 | 5,85 | 9,42 | 0 |
| V8 · D1-O1-V1 | 6,85 | 8,41 | 14,96 | 50 / 100 / 150 |
| **400 ejecuciones** | **31,70** | **38,40** | **68,36** | **200 / 400 / 600** |

Los totales usan los valores antes de redondear por fila. Las referencias
Codex ya incluidas suman 0,20 / 0,40 / 0,60 h. Para valorar el coste
completo de cada brazo con diálogo, se añade por ronda el tiempo real
de adquisición, DQ-Pilot, supervisión y liberación y, por separado, el
ajuste de Codex respecto a 3,60 s, con las esperas de cuota. El coste
monetario o en créditos del observador se mantiene fuera de la tabla,
con 395–397 créditos provisionales para hasta 600 respuestas.
La distribución de tiempos y los objetivos de rendimiento siguen
pendientes de evidencia de un recorrido completo y de calibración.

## Proyección por variante tras el H33 integral autorizado

La consulta H33 de desarrollo recorrió Qwen3-8B CUDA, CT2L CUDA
FP32, F5.3 CPU restringido, OSM CPU y VLM CUDA conjunto. El navegador
detectó el terminal de API a los 587,908 s. El orden de las diez filas
se confirmó en el navegador antes de 588,48 s. El escenario esperado
usa los tiempos de pared de cada etapa, con sus guardas y su liberación.
La etapa VLM incluye la adquisición y cuatro vistas en un único worker.
[Recibo de tiempos](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/tiempos-h33.json).

| Etapa | Segundos observados |
|---|---:|
| Qwen E0 y admisión del texto | 60,900 |
| Recuperación CT2L E0 | 35,183 |
| F5.3 restringido y OSM | 375,844 |
| Adquisición y reranking VLM conjunto | 115,783 |

El favorable conserva los costes de desarrollo originales. El
conservador conserva Qwen CPU y la hipótesis de cinco ciclos visuales.
Su estimación de OSM y CT2L E0 incorpora el coste observado cuando
supera el supuesto previo. La tabla muestra horas por 50 ejecuciones.

| Variante | Favorable (h) | Esperado (h) | Conservador (h) |
|---|---:|---:|---:|
| V1 · D0-O0-V0 | 1,08 | 1,33 | 2,13 |
| V2 · D1-O0-V0 | 2,35 | 3,89 | 7,67 |
| V3 · D0-O1-V0 | 4,35 | 6,55 | 7,35 |
| V4 · D0-O0-V1 | 2,31 | 2,94 | 5,50 |
| V5 · D1-O1-V0 | 5,62 | 9,11 | 12,89 |
| V6 · D1-O0-V1 | 3,58 | 5,50 | 11,04 |
| V7 · D0-O1-V1 | 5,58 | 8,16 | 10,72 |
| V8 · D1-O1-V1 | 6,85 | 10,72 | 16,26 |
| **400 ejecuciones** | **31,70** | **48,22** | **73,56** |

Los totales se calculan antes del redondeo por fila. La subida se
explica principalmente por el coste de F5.3 CPU en este recorrido.
Los tres escenarios son proyecciones parciales a partir de un caso
D0-O1-V1 y las referencias previas. Se mantienen las estimaciones de
E1–E3. Las 200, 400 o 600 rondas siguen pendientes de sumar el coste de
DialogueVPR y el ajuste del coste efectivo de Codex respecto al proxy
de 3,60 s por respuesta. También queda por verificar su cuota.
Los 395–397 créditos siguen siendo una estimación provisional de la cuenta
de Codex. El consumo de API Data&AI se registra aparte.
[Cálculo por variante y supuestos](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/proyeccion-ocho-variantes.json).

## Presupuesto de cierre y escenarios de reutilización

### Proyección con las mediciones de E3

Escenario de desarrollo de tres rondas por brazo con diálogo. Utiliza
90,068 s de E0 (Qwen y CT2L) y 482,903 s adicionales de diálogo (201,719 s
de DQ-Pilot, 236,073 s de las seis operaciones de actualización E1–E3,
34,311 s de paneles y 10,800 s del proxy provisional del observador).
En los brazos sin diálogo se usan los 375,844 s de F5.3 y OSM medidos
en H33. Tras diálogo se usan 374,993 s de la operación F5.3 CPU detenida
más 6,137 s de geometría activa de H33 como proxy. El componente visual
con adquisición usa 115,783 s de H33. El fallback sin claims de E3
acredita cero inferencias en ese diagnóstico y su frecuencia experimental
sigue por medir. El agrupamiento local se observó en escala de milisegundos.
Los tiempos excluyen las esperas entre etapas supervisadas, la variabilidad
del observador, las pausas de campaña y los costes de auditoría. Son
estimaciones de cómputo y operación por etapa, con perfiles de desarrollo.
[Mediciones E3 y alcance](F53_E3_REFINEMENT_CLOSURE.md#latencias-observadas-y-disponibilidad-de-perfiles).

| Variante | D–O–V | min por consulta | 50 sin reutilizar (h) | Aporte con reutilización ideal (h) |
|---|---|---:|---:|---:|
| V01 | 0–0–0 | 1,50 | 1,25 | 1,25 |
| V02 | 0–1–0 | 7,77 | 6,47 | 5,22 |
| V03 | 0–0–1 | 3,43 | 2,86 | 1,61 |
| V04 | 0–1–1 | 9,69 | 8,08 | 1,61 |
| V05 | 1–0–0 | 9,55 | 7,96 | 6,71 |
| V06 | 1–1–0 | 15,90 | 13,25 | 5,29 |
| V07 | 1–0–1 | 11,48 | 9,57 | 1,61 |
| V08 | 1–1–1 | 17,83 | 14,86 | 1,61 |
| **400 filas** | | | **64,29** | **24,90** |

El ahorro ideal modelado es 39,39 h (61,3 %). Se asignan costes una vez
por descripción para E0 y diálogo, una vez por cada una de las dos entradas
a F5.3–OSM (E0 y E3) y por separado para cada brazo visual. Eso implica
400→50 E0, 200→50 recorridos de diálogo, 200→100 F5.3–OSM y hasta 200
operaciones visuales, con 400 resultados independientes. La reutilización
exige equivalencia acreditada y las cifras se suman antes de redondear.
Si se transfiriera solo el delta de generación del control CPU/CUDA
(204,015 − 25,080 s), la sensibilidad sería 54,35 h y 19,93 h. Esa cifra
es condicional y E3 CUDA carece de calificación propia.

### Escenarios previos del modelo de campaña

V01–V08 son las etiquetas vigentes. El código de factores preserva la
identidad de las 400 filas. H33 es una medida de **V04**, con 587,908 s
hasta el terminal detectado y 588,48 s como cota hasta el Top-10 visible.
Las otras cifras de la tabla son estimaciones.
[Medición H33](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/tiempos-h33.json).

| Variante | Factores D–O–V | Latencia por consulta F / E / C (min) | 50 consultas F / E / C (h) | Aporte a 400 filas con reutilización F / E / C (h) | Componentes añadidos sobre E0 |
|---|---|---:|---:|---:|---|
| V01 | D0-O0-V0 | 1,29 / 1,60 / 2,56 | 1,08 / 1,33 / 2,13 | 1,08 / 1,33 / 2,13 | E0 Qwen + CT2L |
| V02 | D0-O1-V0 | 5,21 / 7,87 / 8,82 | 4,35 / 6,55 / 7,35 | 3,27 / 5,22 / 5,22 | F5.3 + OSM |
| V03 | D0-O0-V1 | 2,77 / 3,53 / 6,60 | 2,31 / 2,94 / 5,50 | 1,23 / 1,61 / 3,37 | Adquisición y VLM |
| V04 | D0-O1-V1 | 6,69 / 9,80 / 12,86 | 5,58 / 8,16 / 10,72 | 1,23 / 1,61 / 3,37 | F5.3 + OSM, adquisición y VLM |
| V05 | D1-O0-V0 | 3,51 / 7,51 / 15,21 | 2,92 / 6,25 / 12,67 | 1,85 / 4,92 / 10,54 | Diálogo, observador y E1–E3 |
| V06 | D1-O1-V0 | 7,43 / 13,77 / 21,47 | 6,19 / 11,47 / 17,89 | 3,27 / 5,22 / 5,22 | Diálogo, F5.3 + OSM |
| V07 | D1-O0-V1 | 4,99 / 9,44 / 19,25 | 4,16 / 7,86 / 16,04 | 1,23 / 1,61 / 3,37 | Diálogo, adquisición y VLM |
| V08 | D1-O1-V1 | 8,91 / 15,70 / 25,51 | 7,43 / 13,08 / 21,26 | 1,23 / 1,61 / 3,37 | Diálogo, F5.3 + OSM, adquisición y VLM |
| **Total** | **400 filas** | | **34,01 / 57,67 / 93,56** | **14,40 / 23,13 / 36,58** | |

Favorable, esperado y conservador modelan respectivamente 1, 2 y 3
rondas. E0, F5.3–OSM y VLM toman los componentes del recibo de H33 y
sus escenarios previos. Las actualizaciones Qwen, CT2L y el proxy de
3,60 s por respuesta ya estaban incluidos en el subtotal de diálogo.
Se añade un coste por panel y DQ-Pilot de 41,54 s en el favorable
(adquisición, carga y generación observadas), 85,05 s en el esperado
(pared de panel y pregunta, con supervisión), y 120 s como supuesto
conservador. La prueba de Q1 detenida aporta mediciones de sus etapas
completadas y se excluye su tiempo total como estimador de una sesión.
El piloto posterior midió 86,78 s para panel y Q1 y 76,43 s para panel
y Q2. La mediana con la observación anterior es 85,05 s. Q2 terminó
rechazada por redundancia.
Los relojes de VLM parten de cuatro vistas en H33 y antecedentes por
tramos. El lanzador factorial fija actualmente una vista por sesión.
La cobertura, presupuesto definitivo, colas, coste de transferencias,
fallos, cuota y latencia del observador aislado requieren mediciones de
calibración. Los minutos y horas se redondean al presentar.
[Recibo por componentes](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/proyeccion-ocho-variantes.json) ·
[Mediciones de la Q1 detenida](../.runtime/mvp-general-development/fase-04-dialoguevpr-ordinario-20261130/qualification-summary.json) ·
[Piloto hasta E1](../.runtime/mvp-general-development/dq-int-20261130/qualification-summary.json).

El aporte con reutilización distribuye entre variantes los componentes
que se ejecutarían una vez por entrada equivalente. Asigna E0 a V01,
el diálogo a V05 y F5.3–OSM a V02 y V06. Mantiene los cuatro recorridos
VLM por ubicación. El límite supone caché inmediata y coste de
validación despreciable. La latencia independiente de cada consulta
figura en la tercera columna. Los totales se calculan antes del redondeo.

| Etapa | Ejecuciones sin reutilización → límite teórico | Identidad que debe verificarse |
|---|---:|---|
| Qwen E0 | 400 → 50 | Literal, política de admisión, prompt, checkpoint, backend, opciones generativas y salida admitida. |
| CT2L E0 | 400 → 50 | Texto cartográfico exacto, tokenizer, galería y catálogo, checkpoint, precisión, cosenos y ranking completo. |
| DialogueVPR | 200 → 50 | E0, estado por turno, panel con orden y hash de imágenes, políticas y preguntas, historial literal y respuestas. La trayectoria termina antes de OSM o VLM. |
| Respuestas principales | Hasta 600 → hasta 150 | Expediente del observador, pregunta, aclaraciones e historial previos exactos bajo el mismo manifiesto. |
| F5.3 | 200 → 100 | Descripción acumulada, literales admisibles, esquema, configuración, versión y recibo de extracción. |
| Geometría OSM | 200 → 100 | Claims F5.3 admitidos, geometrías, política, contexto y Top-50 con orden y puntuaciones. |
| Adquisición, embeddings y VLM | Dependiente de cobertura | Usar bytes y procedencia idénticos para la adquisición. Para embeddings comprobar modelo, procesador, resolución, orden, dtype y huellas. Para VLM exigir además idénticos scores de entrada, selección, gate, claims, OCR, reglas de admisión y fusión. |

Cada ronda admite una principal y hasta dos aclaraciones. Con tres
rondas por trayectoria, el techo es de hasta 1.800 interrogativas
totales en 200 trayectorias, o 450 en las 50 ideales. Las aclaraciones
van en el mismo paquete de respuesta de la ronda. El techo de
interrogativas sirve para dimensionar el contenido y no añade por
sí mismo llamadas al observador. Se medirán los paquetes completos,
el volumen de aclaraciones y la cuota.
[Contrato de contexto](../src/tfg_phase0/dq_iterative_context.py).

El ejecutor ya conserva una sesión por fila y el observador deduplica
peticiones idénticas entre variantes. Los recibos distinguen si se recuperó
una respuesta, si hubo una llamada nueva a Codex, cuánto tardó el origen
y cuánto duró el intercambio medido. La caché de adquisición y la
reutilización del encoder VLM dentro de un worker tienen su propia
procedencia. Los demás límites son estimaciones. Una caché entre variantes
deberá ligar cada resultado reutilizado al recibo de origen y a la
entrada verificable de la fila consumidora, con una marca de reutilización
y un reloj de lectura. Los fallos y la cobertura insuficiente conservan
su estado. Cuando OSM cambie puntuaciones, selección o evidencias
admitidas, se vuelve a ejecutar la parte del VLM que tenga entradas
distintas. El informe de campaña contará inferencias reales, aciertos de
caché, tiempos de campaña y latencia individual por separado.
[Adaptador factorial](../backend/atlas_api/factorial_adapter.py) ·
[Archivo del observador](../src/tfg_phase0/factorial_observer.py).

### Sensibilidad de la campaña a F5.3 CUDA

El modelo esperado usa 96,083613 s para E0 y CT2L, 354,25 s para el
diálogo con dos rondas y observación, 375,844454 s para F5.3 CPU más
geometría OSM y 115,782519 s para adquisición y VLM. Los relojes de la
tabla por variante incluyen sus etapas supervisadas. Los cuadros de
campaña suman únicamente el trabajo nuevo bajo cada escenario.

| Escenario esperado | E0 y CT2L | DialogueVPR | F5.3 y OSM | VLM | Horas |
|---|---:|---:|---:|---:|---:|
| CPU sin reutilización | 400 | 200 | 200 | 200 | 57,67 |
| CPU con reutilización ideal | 50 | 50 | 100 | 200 | 23,13 |
| CUDA sin reutilización, provisional | 400 | 200 | 200 | 200 | 47,73 |
| CUDA con reutilización ideal, provisional | 50 | 50 | 100 | 200 | 18,16 |

El análisis sustituye **204,02 s** de generación CPU por **25,07 s**
de generación CUDA dentro del subtotal F5.3–OSM, suponiendo que
los demás costes del subtotal se mantienen. El delta es **178,95 s**
por inferencia nueva. La reducción es **9,94 h** para 200 inferencias
y **4,97 h** para 100. El reloj de ventana del monitor de la sonda
CUDA fue **42,65 s** y se conserva separado de la generación. Se
aplica el delta a los conteos de cada fila y una sola vez. V02, V04,
V06 y V08 aportan 50 ejecuciones nuevas cada una en el escenario
individual. En la campaña ideal sólo V02 y V06 aportan 50 F5.3 nuevas
cada una. Los resultados recogidos siguen siendo 400.

Los tiempos CUDA son una sensibilidad al delta de generación de un
caso archivado. El subtotal CPU de referencia procede de H33. La
proyección presupone transferibilidad del delta, coste equivalente de
supervisión y geometría, y reutilización instantánea cuando se
acredite la equivalencia. Se medirá la latencia individual y la de
campaña con el perfil ordinario calificado, registrando por separado
espera, preflight, generación, liberación, aciertos de reutilización
y aclaraciones. En E0 y CT2L se conservan 350 resultados reutilizados
en el escenario ideal, en DialogueVPR 150 y en F5.3 y OSM 100.
[Modelo temporal H33](../.runtime/mvp-general-development/cierre-tfg-20261130/h33-autorizado/proyeccion-ocho-variantes.json) ·
[Generación F5.3 CUDA](EXPERIMENTS.md#2026-11-30--f53-cuda-con-caché-kv-estática-acotada).

### Equivalencias acreditadas hasta el cotejo offline

El ahorro esperado modelado es de **34,54 h (59,9 %)**, desde
57,67 h hasta 23,13 h. El cotejo local contó 400 identidades únicas
en el manifiesto de fixture, con ocho variantes por ubicación y 50
filas por variante. Las pruebas verifican la conservación de la
traza individual y el uso de una respuesta del observador al repetir
la petición íntegra bajo el mismo manifiesto. Las preguntas siguen
siendo salidas de DQ-Pilot. En el piloto real, siete de las diez
fotos de Q2 se recuperaron de la caché. Se conserva también la
medida histórica de reutilización del encoder VLM para claims de
una misma vista, 58,23 s ahorrados en la comparación emparejada.
Los ahorros de ese ensayo y de la proyección de campaña tienen
ámbitos distintos. [Cotejo del manifiesto](../.runtime/mvp-general-development/dq-history-offline-20261130/preparacion-experimental.json) ·
[Pruebas del observador](../tests/test_factorial_runtime_adapter.py) ·
[Recibo de reutilización del encoder](../.runtime/mvp-general-development/fase-05-presupuesto-vlm-20261129/real-feature-reuse-verified-mount/comparison.json).

Queda pendiente acreditar en la campaña la reutilización entre
variantes de E0, CT2L inicial, la trayectoria DialogueVPR, F5.3,
OSM y los veredictos visuales. El presupuesto atribuye únicamente
los ahorros del escenario con equivalencias verificadas. Los
presupuestos individuales se mantienen por variante. Los tiempos
efectivos y aciertos se medirán con los recibos de calibración.

Se volvieron a comprobar las huellas de seis fotos de calibración y
las 50 plazas pendientes de asignación. La admisión mantiene 25 m de
precisión máxima y 100 m de separación, revisión personal y
exclusión global frente a los manifiestos de inferencia. Los
expedientes pendientes conservan su estado de origen.
[Cotejo de calibración y plazas](../.runtime/mvp-general-development/dq-history-offline-20261130/preparacion-experimental.json).

Se compararon tres expedientes de desarrollo con texto,
tokens efectivos y 1.671 filas de E0 idénticos. Los dos
expedientes posteriores cambiaron la entrada fotográfica
de la posición ocho respecto al piloto hasta E1. Coincidían
nueve de los diez aportes por orden, ID, secuencia, dimensiones
y hashes. La clave de reutilización de DialogueVPR debe
incorporar el panel completo y su procedencia junto con
el ranking y la trayectoria vigente.
[Comparación offline de paneles](../.runtime/mvp-general-development/dq-reuse-preparation-20261130/factorial-panel-equivalence.json).

### Reutilización y pared en la calificación independiente de F5.3

El cotejo independiente comparó una única inferencia CUDA de 25,08 s
con el resultado ordinario archivado. Admisión, geometría, puntuaciones
y orden se cotejaron offline desde el terminal sellado. La prueba
conserva evidencia de equivalencia de un expediente, con tiempo
integrado pendiente. Las proyecciones esperadas siguen en 57,67 h,
23,13 h, 47,73 h y 18,16 h bajo los cuatro escenarios vigentes.
Se actualizarán cuando haya paredes integradas suficientes de
calibración. Para cada resultado reutilizado, registrar la huella
consumidora, la referencia al recibo original y la duración de
lectura. Contabilizar esa duración una vez. Mantener la latencia
del origen y cualquier tiempo reconstruido como campos separados.
Cuando cambie una foto, su orden, una respuesta, el prompt o la
configuración, revisar todas las etapas que consumen ese cambio.
Conservar el conteo de llamadas Codex nuevas y de paquetes recuperados
de caché, incluidas las aclaraciones del mismo paquete.
[Recibo y equivalencias](TFG_TRABAJO_INDEPENDIENTE.md#calificación-supervisada-de-f53-con-python-independiente).
