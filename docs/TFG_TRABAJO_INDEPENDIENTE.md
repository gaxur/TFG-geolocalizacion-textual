# Trabajo del TFG durante el bloqueo de custodia

## Piloto funcional público

**Preparación autorizada. Lanzamiento pendiente.** Se abrió un expediente de desarrollo nuevo, separado del piloto Q1 archivado, de los seis casos de calibración y de la cohorte definitiva. El testigo observa únicamente una fotografía de Commons publicada en dominio público por Gryffindor. El original verificado es JPEG de 1.536 × 1.024. La fecha del historial se registró como fecha de publicación. Las coordenadas del objeto de la ficha quedan fuera de la solicitud y de cualquier cálculo de precisión. [Ficha y licencia del original](https://commons.wikimedia.org/wiki/File:Plaza_de_la_Villa,_Madrid.jpg) · [Expediente local](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/expediente-publico.json).

> Estoy en un espacio abierto pavimentado. Delante hay una fachada larga de ladrillo rojizo, con franjas de piedra clara, ventanas alineadas y dos entradas grandes. El tejado es oscuro y tiene varias ventanas salientes.

El testigo recibe la pregunta y sus aclaraciones y usa sólo rasgos visibles en la imagen publicada. El expediente registra, aparte del literal inicial, el balcón corrido, la torre que aparece a la izquierda del encuadre y los escudos tallados. La toma carece de certificación de orientación del observador y de evidencia sobre el estado actual de la escena. El texto pasó `InteractiveStart` en modo `witness` con DialogueVPR, OSM y VLM. La prueba del contrato no creó una sesión. [Ruta de inicio](../backend/atlas_api/dialogue_interactive_routes.py).

La exclusión del testigo es un borrador real de `atlas-global-photo-exclusion/v1`. Contiene un ID, dos URLs, un SHA-256 de fotografía, seis huellas perceptuales y cero secuencias porque la fuente es una imagen individual de Commons. Se verificó el rechazo por contenido bajo otro proveedor, ID de Commons y URL. El canónico es `7a022614945b6eb354d06ea364c25f1f6d9541a49757e74f24d94563d8064efb` y el de archivo `7b375c3b4834ad67f52c018f795b786cf49df12fe380f5f221121e9bb1615750`. Su alcance es la vista pública que fundamenta este caso. [Inventario público](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/inventario-publico.json) · [Huellas](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/exclusion-testigo-huellas.json).

La ruta ordinaria admite una adquisición local sin credencial Mapillary. Para hacerla válida, el inventario regional, el índice y los blobs de esa sesión deben proceder del mismo corpus cerrado y lícito. El puerto actual consume metadatos y JPEG candidatos de Mapillary. La foto de Commons es sólo evidencia del testigo y objeto de exclusión. Cargar un corpus de candidatos Commons como si fueran activos Mapillary rompería su procedencia. El lote candidato tiene procedencia Commons. Falta acreditar que el ejecutor y los workers sólo pueden acceder a los activos habilitados para la sesión y que su cobertura alcanza el mínimo del selector. Una vez disponible, sellar el inventario cerrado, verificar ambas huellas, ausencia de acceso a otras galerías, la única ruta de fotos para panel y VLM y el veto ordinario de cobertura inferior a nueve. Conserva el catálogo cartográfico de 1.671 candidatos y Top-50 de reserva. La estabilidad de 60 s y todas las guardas siguen aplicándose. El titular aprueba el sello y autoriza una sesión específica antes de cualquier POST que pueda inferir. [Adquisición ordinaria](../backend/atlas_api/dialogue_expansion_native.py) · [Exclusión](PHASE5_GEOGRAPHIC_EVALUATION.md#generación-y-sellado-en-custodia).

### Corpus candidato de Commons

La adquisición siguió una cuadrícula sobre la extensión regional
del catálogo cartográfico, con radio de 650 m, hasta doce resultados
por consulta y hasta cuatro fotografías por punto. La selección se
basó en coordenadas de cámara verificadas en el campo `Location`,
atribución, licencia declarada y proximidad al punto de consulta.
El manifiesto resultante conserva **55 JPEG** (11,69 MB), sus IDs y
revisiones, URLs, autoría, licencias CC BY o CC BY-SA, SHA-256 y
huellas perceptuales. Doce fotografías tienen orientación declarada.
Commons no aporta una secuencia de captura en estos registros. La
falta de orientación se conserva como dato ausente. Un punto de la
cuadrícula quedó sin respuesta por saturación del proveedor. Se
rechazaron 25 descargas por tamaño, dimensiones o formato.
[Manifiesto candidato](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/commons-corpus-candidato/manifest-v2.json) ·
[Geocodificación de Commons](https://commons.wikimedia.org/wiki/Commons:Geocoding) ·
[Condiciones de reutilización](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia).

Los 55 JPEG pasaron los controles ordinarios de calidad y el filtro
del testigo sobre ID, URL, SHA-256 y huellas de recortes compatibles.
Se comprobó la ausencia de duplicados entre los JPEG admitidos.
La criba geométrica ordinaria sobre celdas individuales dio
**55 de 1.671** con alguna vista elegible. Queda por acreditar
cobertura conjunta suficiente para nueve vistas en el Top-10. La
fuente pública y el directorio propio acreditan procedencia del
lote. El aislamiento operativo exige una comprobación desde
`atlas-runner` y los workers. El custodio puede producir un recibo
de no solapamiento por ID, secuencia, URL y huellas sin exponer las
referencias protegidas. La comprobación queda ligada al sello
canónico y de archivo del corpus
`227444f83992f9a83d9360357421e923af2cb564cf43bdbb2b7f80456646c008`.

Commons reúne imágenes individuales con densidad y metadatos
irregulares. Mapillary adquiere imágenes de calle por API, con
secuencias y otras señales de cámara cuando están disponibles. Un
corpus Commons necesita su propia procedencia en el puerto local
y en las evidencias de panel y VLM. Se conserva el selector
geométrico y el mínimo de vistas. La prueba funcional del piloto
cubrirá turnos, actualizaciones, retrieval y presentación. La
prueba de adquisición medirá cobertura, vetos y errores de fuente.
La evaluación científica y el cierre de B-11 conservan sus
particiones y observador aislado.
[API Mapillary](https://help.mapillary.com/hc/en-us/articles/360010234680-Accessing-imagery-and-data-through-the-Mapillary-API).

Tras acreditar cobertura, exclusión y aislamiento, la solicitud
ligará un único UUID, la foto del testigo, el corpus, el perfil,
los checkpoints y el presupuesto. El recorrido previsto parte
de E0 y CT2L, selecciona el panel ordinario, itera Q1–Q3 cuando
corresponda con respuestas fundamentadas y actualizaciones E1–E3
y CT2L. Termina con recuperación, F5.3, OSM, VLM, Top-10, API,
lista, MapLibre y recibos de liberación. F5.3 CPU sigue disponible
para el piloto. Se mantienen 60 s de observación antes de DQ,
preflight, tolerancia a un solo pulso de hasta 100 µs dentro del límite
proporcional de DQ56, con confirmación limpia en tres segundos y cero reintentos. El lanzamiento público
queda pendiente de esos criterios y de autorización específica.

La aceptación funcional requiere Q1 y las rondas que correspondan, las actualizaciones y recuperaciones CT2L, F5.3, verificación OSM, VLM, Top-10, API, lista, MapLibre y liberación acreditada. El registro conserva tiempos, tokens, fotos seleccionadas y terminales por etapa. Quedan fuera de ese alcance Recall, GeoRecall, comparación entre variantes, calificación del observador y cierre B-11.

## F5.3 en GB10

La prueba anterior del 29 de noviembre completó la generación en 22,92 s y se detuvo por una lectura del cgroup al salir. La corrección de cierre ya verificada acotó esa carrera. La prueba posterior sufrió dos muestras globales de PSI durante decode, con PSI local y reclaim directo sin incremento. Esa segunda evidencia identifica la fase de detención y deja indeterminada la causa global. [Evidencias previas](EXPERIMENTS.md#f53-cuda-con-el-paquete-archivado).

Se cambió una sola condición generativa en la sonda autorizada. Para el paquete de desarrollo archivado, el worker crea una `StaticCache` local con 2.139 posiciones, obtenidas de 1.371 de entrada y un máximo de 768 nuevas. Desactiva compilación, confirma los tokens antes de llamar al modelo y liga capacidad, implementación y recibo al plan. Conserva checkpoint original, ATS, BF16, SDPA, generación restringida, JSON Schema, perfil CPU ordinario, DQ56 y supervisión. Los buffers K/V BF16 requieren teóricamente `2 × 36 capas × 8 cabezas KV × 128 × 2.139 × 2 bytes`, aproximadamente 150 MiB. La asignación total incluye activaciones y espacio de trabajo de SDPA, y el peso mapeado por ATS tiene otra contabilidad. La prueba de preparación ejerció opciones y escritura de tensores KV en CPU con el runtime fijado y CUDA sin inicializar. [Worker](../scripts/qwen_gb10_ats_text.py) · [Sonda supervisada](../scripts/run_gb10_ats_probe.py).

| Medición de desarrollo | CPU archivado | CUDA dinámico histórico | CUDA estático autorizado |
|---|---:|---:|---:|
| Generación | 204,02 s | 22,92 s | 25,07 s |
| Primer token CUDA | — | — | 4,95 s |
| Tokens de entrada / salida | 1.371 / 161 | 1.371 / 161 | 1.371 / 161 |
| Terminal y liberación | Conforme | Detenido, liberación acreditada | `SUCCEEDED`, liberación acreditada |

El JSON crudo y el expandido del nuevo par son idénticos al CPU y terminan con EOS. La admisión ordinaria reproducida offline sobre el handoff autorizado dio las mismas cinco decisiones, incluido el mismo claim elegible y el mismo fallback. La geometría y el ranking posterior de este nuevo lanzamiento quedan pendientes en la ruta ordinaria. El supervisor registró una ejecución, cero reintentos, salida 0, cero OOM y procesos CUDA, cgroup retirado y StageLease liberado. El muestreo del monitor abarcó 42,65 s. Pico del asignador CUDA 451,96 MiB y pico de memoria del cgroup 1,79 GiB. En la NVIDIA GB10, con Qwen3-8B original y BF16, la generación fue 8,14× más rápida, aproximadamente un 87,71 % menos de tiempo para este caso. La diferencia frente a 22,92 s no permite atribuir el cierre conforme a la caché en un host compartido. La operación ordinaria autorizada se registra en el apartado siguiente. Las entradas adicionales se evaluarán conforme al protocolo en la calibración. [Plan, fases y terminal](../.runtime/mvp-general-development/fase-04-f53-cache-estatica-20261130).

### Perfil ordinario seleccionable y cotejo offline

`ATLAS_INTERACTIVE_F53_PROFILE=gb10_ats_static` selecciona el puerto
ATS de Qwen para F5.3. El valor predeterminado `cpu` conserva la
alternativa operativa. Una operación persistida retoma su plan sellado.
El perfil CUDA reutiliza el supervisor DQ56, StageLease, cgroups,
observación de recursos y postflight; el plan admite un lanzamiento y
cero reintentos. Su reloj máximo de operación es de 480 s. El
decodificador histórico sellado se usa en este primer perfil. El venv
independiente tiene su propia calificación.

El arranque del perfil mide con el tokenizer del worker, en CPU y con
CUDA oculta, los IDs efectivos tras la plantilla de chat. El límite
de desarrollo es `entrada efectiva + max_new_tokens ≤ 2.139`, con
presupuesto de salida de hasta 768 y el contexto del checkpoint como
límite adicional. La API admite hasta 2.400 caracteres por descripción o respuesta. Ese límite no equivale a un presupuesto de tokens, y el prompt puede acumular varias respuestas y el esquema. El caso archivado consume `1.371 + 768`. Para cada
operación se fija la capacidad exacta y la huella de IDs. El worker
verifica huella, longitud y máscara sin relleno antes de construir la
caché estática con compilación deshabilitada. Se conserva el cálculo
causal de Transformers para posiciones y máscaras. El preflight
rechaza el exceso de capacidad y el supervisor rechaza las salidas
sin EOS o con JSON divergente. Las entradas que superen el límite se
pueden asignar a CPU mediante una operación nueva. La calibración
medirá la distribución de longitudes antes de elevar el techo CUDA.

La reproducción offline inyectó ambos resultados archivados en los
puertos ordinarios CPU y CUDA. Coincidieron el JSON crudo y expandido,
las cinco decisiones de admisión, las 50 puntuaciones OSM y los
órdenes Top-50 y Top-10. La reproducción persistió y releyó los
resultados. Comprobó el veto a 2.140 posiciones, a falta de EOS,
a la huella de entrada divergente, a una salida de 769 tokens, a JSON
fuera de esquema y a un postflight sin liberación. La admisión
determinista siguió dando soporte cuando se simuló un fallo del
extractor. Una fixture sin evidencia verificó el fallback exacto al Top-50 y al Top-10 base. El recibo archivado conserva la retirada del cgroup y
StageLease y cero reintentos. Los terminales recreados offline
validan la proyección, con las comprobaciones de host reservadas
para la operación supervisada.
[Puerto ordinario](../backend/atlas_api/dialogue_refinement_native.py) ·
[Plan y worker](../scripts/qwen_gb10_supervised_text.py) ·
[Recibo offline](../.runtime/mvp-general-development/f53-ordinario-offline-20261130/replay.json) ·
[Fallback exacto](../.runtime/mvp-general-development/f53-ordinario-offline-20261130/exact-fallback.json).

### Operación ordinaria autorizada

La operación `e7df611b-15cc-4945-8e6a-a8fbf82eafe7` ejecutó una
extracción F5.3 con el puerto ordinario y el entorno operativo.
El plan selló 1.371 tokens de entrada y 2.139 posiciones. La
generación terminó en EOS a los **25,30 s**. La extracción
supervisada con la preparación y OSM tardó **76,16 s** de pared.
El resultado completo OSM, las 50 puntuaciones y ambos rankings
coincidieron con la reproducción CPU del expediente. El postflight
fue conforme y la sesión acreditó el cgroup retirado, StageLease
liberado y cero procesos CUDA, tras un lanzamiento y cero reintentos.

El resultado califica la ruta ordinaria en este expediente y dentro
del presupuesto medido. CPU sigue siendo el valor predeterminado.
Para el piloto queda disponible CPU hasta que el entorno que vaya
a utilizar se califique para su recorrido. Los 76,16 s corresponden
a esta etapa y a este host, con su estado de memoria y su paquete.
Las proyecciones de campaña conservan por separado el delta
original de generación.
[Resultado autorizado y recibo](../.runtime/mvp-general-development/f53-ordinario-offline-20261130/qualification/qualification.json).

## Reutilización y equivalencia entre variantes

V02 y V04 comparten el checkpoint de Qwen para E0 y F5.3. La primera operación entrega texto cartográfico a CT2L. La segunda consume el literal de observación que valida el handoff tras CT2L y crea su propio prompt, gramática y KV. V06 y V08 añaden DQ-Pilot y respuestas entre actualizaciones. La primera oportunidad de reutilizar pesos en esos brazos comienza tras la última actualización admitida, con CT2L todavía entre esa actualización y F5.3. Con el supervisor vigente, el modelo debe liberarse antes de transferir el lease y una sesión residente cruza esa frontera. La misma revisión y el mapeo ATS de pesos permiten estudiar una futura transacción sin compartir caché KV ni reordenar etapas. Separar una verificación y un mapeo evitados del coste de memoria y tiempo retenidos. En la nueva F5.3, la verificación tardó 9,17 s y el mapeo 0,30 s. [Cargador ATS](../scripts/run_gb10_ats_probe.py) · [Handoff](../backend/atlas_api/dialogue_handoff.py).

Antes de cambiar residencia, comparar con la ejecución de cargas separadas. Fijar checkpoint, tokenizer, prompt y esquema, y contrastar literal de E0 o actualizaciones, IDs efectivos, EOS, JSON expandido, decisiones de admisión, claims elegibles, puntuaciones OSM y orden final. Registrar por separado carga, TTFT, generación, latencia de pared, memoria global y del cgroup y recibos de liberación. CUDA y CPU se prueban con las mismas entradas, galería y política. La reutilización de pesos se descarta para esta entrega con las fronteras vigentes. En V02/V04 CT2L queda entre E0 y F5.3. En V06/V08 ocurre lo mismo tras la última actualización admitida. Mantener Qwen cargado cruzaría StageLease y anticipar F5.3 cambiaría el orden del handoff. El ahorro potencial está principalmente en la verificación de los shards. Las huellas de reutilización factorial se conservan para resultados completos.

Los recibos factoriales ahora incluyen la huella de entrada de cada operación y la huella de su resultado cuando el terminal confirma éxito y liberación. El recibo íntegro mantiene su hash propio y cada variante mantiene sesión distinta. Una prueba offline de V01–V04 conservó el mismo CT2L y cuatro UUID. Cambiar OSM cambió la huella de la entrada de VLM. Las pruebas nuevas ejercieron el adaptador de sesiones y el resultado guardado sin usar datos privados ni ejecutar modelos. Estas huellas sirven para cotejar entradas y salidas. La equivalencia entre sesiones requiere también la identidad de las configuraciones, fuentes y planes sellados. Una diferencia dependiente del UUID puede exigir una proyección explícita de los campos sustantivos antes de comparar. [Adaptador](../backend/atlas_api/factorial_adapter.py) · [Prueba focalizada](../tests/test_factorial_runtime_adapter.py).

| Etapa | Datos cuya igualdad debe acreditarse |
|---|---|
| Qwen E0 y actualizaciones | Checkpoint, revisión, tokenizer, backend, prompt, tokens, política de admisión, literal y descripción acumulada |
| CT2L | Texto y tokens exactos, catálogo y orden de galería, embeddings y precisión, 1.671 puntuaciones ordenadas y Top-50 |
| Panel y DialogueVPR | Configuración del selector, exclusión, orden de candidatos e imágenes, IDs, secuencias, huellas, dimensiones, prompt, interrogativas, historial y respuestas literales |
| F5.3 y OSM | Esquema, prompt, decoder, entrada acumulada y evidencias admitidas. Snapshot, geometrías, política, orden y puntuaciones de entrada |
| VLM | Foto y preprocesamiento, resolución y orden, modelo y dtype, gate, embeddings visuales, claims/OCR, veredictos y fusión |

La comparación histórica de desarrollo ya mostró E0 y CT2L iguales con cambio del octavo JPEG. En ese caso quedan fuera de reutilización el panel y el diálogo. La prueba factorial focalizada reproducible mantiene E0 y el ranking de CT2L y verifica que sustituir la octava foto en una misma entrada cambia su huella consumida por la pregunta. El encoder visual reutilizado dentro de una vista y las respuestas que ya acredita el observador conservan sus propios recibos. Un resultado compartido entre variantes necesita huella consumidora, recibo de origen y reloj de lectura. Los informes deben distinguir trabajo nuevo, reuso acreditado y tiempo reconstruido. Para 400 filas se conservan las proyecciones de **57,67 h** y **23,13 h**, con **34,54 h** y **59,9 %** potenciales. [Comparación de paneles y presupuesto](PHASE5_GEOGRAPHIC_EVALUATION.md#equivalencias-acreditadas-hasta-el-cotejo-offline).

La caché fotográfica evita ahora la publicación atómica y el fsync del índice cuando el JSON queda idéntico. Conserva el lock, la verificación SHA-256 del blob, el registro de referencias activas y la escritura durable cuando cambia un alias, la última actividad o una referencia. La prueba nueva comprobó cero publicaciones en lecturas sin cambios y una en una adquisición que muta el índice. OSM y VLM conservan sus reglas y parámetros. [Caché](../src/tfg_phase0/interactive_photo_cache.py) · [Prueba](../tests/test_interactive_photo_cache.py).

## Entorno independiente

El lock de CPython 3.12 en Linux AArch64 fija 68 ruedas. Incluye las 62 distribuciones DQ56 ya resueltas, el decodificador y su cierre adicional mediante Pydantic. Se cotejaron 96 aristas activas con las versiones elegidas y la compatibilidad de tags. Las URLs fijan los artefactos de PyPI. Cada instalación nueva valida bytes contra la huella publicada antes de aceptar la rueda. El historial instalado de vllm-docker carece de una prueba equivalente de procedencia. El nuevo lock da identidad reproducible a la instalación propia, con ámbito DQ56/F5.3. [Lock de artefactos](../config/python-dq56-aarch64-candidate.lock.txt) · [Grafo archivado](../.runtime/mvp-general-development/dq-stable-60s-20261130/python-migration-readonly.json).

Se descargaron y verificaron los **2.879.492.803 bytes** de las 68 ruedas, incluida Torch. La instalación
desde el wheelhouse pasó `pip check` sin red. Los 13 imports comprobados y 16 mapeos de bibliotecas NVIDIA
salieron del venv propio con CUDA oculta. PyTorch declara compilación CUDA 13.0. La prueba no inicializó
la GPU ni cargó modelos. La comprobación posterior con CUDA activa cubrió inicialización y operaciones tensoriales. Quedan pendientes los perfiles de aplicación y las dependencias del backend y de los demás workers. El entorno operativo se conserva durante esa calificación.
[Prueba de imports del venv](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/cpu-imports.json).

El decodificador archivado incluía un cambio de import de `PreTrainedTokenizerBase` y metadatos locales.
La rueda oficial se dejó intacta. El adaptador de compatibilidad de Transformers 5.9 permitió comparar
las listas de tokens permitidos en 161 prefijos, incluido EOS. Las huellas coincidieron y todos los
tokens de la salida retokenizada fueron admisibles. El manifest de archivos del decoder sigue siendo
distinto por el cambio de import y por el empaquetado. Se sellaron los archivos instalados de seis ruedas del decodificador y su cierre, su código, versiones, configuración, esquema y prompt. El cotejo independiente dio los mismos 161 conjuntos de tokens admisibles, incluido EOS, con ambos decodificadores. La prueba de tensores CPU comprobó la máscara causal de capacidad 2.139, las posiciones de prefill y la posición 1.371 de decode. El sello de archivo es `fdb483c2d6a0fb58c78ef74428ca27160b9c9b57cf157fac82a1d0f289a6288c`. [Compatibilidad del worker](../scripts/qwen_gb10_ats_text.py).

Para reinstalar a partir del wheelhouse verificado, usar el fichero local de requisitos con la ruta
de cada rueda y su hash. Desde el repositorio, elegir un destino nuevo. El procedimiento no instala
paquetes globales ni necesita acceso de red.

```bash
set -euo pipefail
base="$PWD/.runtime/mvp-general-development/python-dq56-f53-independiente-20261130"
test -d "$base/wheelhouse"
test ! -e "$base/venv-reproducido"
/usr/bin/python3 -m venv "$base/venv-reproducido"
"$base/venv-reproducido/bin/python" -Im pip --isolated --disable-pip-version-check install \
  --no-index --no-deps --no-cache-dir --no-compile --require-hashes -r "$base/wheels-local.lock"
"$base/venv-reproducido/bin/python" -Im pip --isolated --disable-pip-version-check check
```

En una ubicación nueva, reconstruir las rutas de `wheels-local.lock` a partir de los nombres fijados
por el lock versionado y conservar los mismos hashes. La calificación en vivo requiere autorización
específica y las mismas entradas de prueba, checkpoints y contratos.

### Fronteras de compatibilidad de los cuatro modelos

| Modelo | Entorno candidato y comprobación pendiente |
|---|---|
| Qwen3-8B textual y F5.3 | El venv DQ56 tiene Torch 2.11.0, Transformers 5.9.0 y el cierre LMFE. Qwen textual usa el mismo cargador ATS. Falta calificar la ruta operativa textual y F5.3 con ese intérprete. |
| DQ-Pilot | Reutiliza el venv DQ56 como candidato. Debe acreditar BF16, SDPA, encoder secuencial y los recibos de Q1–Q3 bajo el supervisor con el checkpoint original. |
| CrossText2Loc | Tiene un lock propio con Torch y TorchVision `+cu130`, NumPy 1.26.4, CLIP en revisión fija, ftfy y regex. El lock DQ56 fija NumPy 2.3.5. Mantener los entornos separados mientras se califica la equivalencia binaria y de las 1.671 puntuaciones. |
| Qwen3-VL-8B | El puerto conjunto espera Torch 2.11.0, Transformers 5.9.0, Pillow, el procesador visual y el decoder. Es candidato a compartir el venv DQ56. La calificación debe incluir carga ATS, gate, claims, fusión, fallback y liberación. La ruta de contenedor tiene dependencias explícitas y su propio parche de compatibilidad LMFE. |

La comprobación ARM64 previa verificó las cabeceras ELF de las tres
bibliotecas principales de Torch y su origen en el venv propio. La
prueba autorizada inicializó GB10 y ejecutó un producto matricial y
SDPA BF16 con tensores mínimos. La primera sonda salió con error al
exigir que el asignador volviera a su nivel inicial después de liberar
los tensores. El diagnóstico acotado registró **8.519.680 bytes**
en el workspace de cuBLAS y **0 bytes** tras liberarlo. Ambos procesos
terminaron y la sonda exterior obtuvo cero procesos CUDA. El venv tiene
comprobación CUDA activa sin modelos. Sigue pendiente calificar la
inferencia supervisada con ese intérprete.
El cambio de workers y servicios requiere autorización y el arranque
anterior sigue siendo la vía de reversión.
[Comprobación ABI y CUDA](../scripts/qualify_f53_independent_cuda.py) ·
[Primera sonda](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/cuda-tensor-qualification.json) ·
[Diagnóstico cuBLAS](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/cuda-workspace-diagnostic.json) ·
[Lock CT2L](../config/ct2l_isolated_runtime_requirements.lock.txt) ·
[Sello del decodificador](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/decoder-seal.json).

## Mapa de reorganización física

El inventario Git incluyó archivos rastreados y archivos de trabajo no ignorados. La raíz tiene 372 archivos en `scripts/`, 136 en `tests/`, 121 en `docs/`, 103 en `src/`, 80 esquemas, 57 configuraciones, 32 archivos frontend, 31 backend y 8 de Docker. Los directorios de resultados, datos y checkpoints versionan documentación y marcadores. Hay siete worktrees registrados. Entre los scripts, 65 referencian rutas de runtime, resultados o checkpoints y 250 derivan rutas de padres en Python. Los conteos sirven para planificar la migración y excluyen secretos y artefactos ignorados.

| Fase oficial | Destino propuesto | Orígenes concretos |
|---|---|---|
| 1. Estado del arte | `fases/01_estado_del_arte/` | `BASELINE.md` como evidencia archivada, `STATE_OF_THE_ART.md`, fichas de papers, requisitos de datasets y matriz de licencias |
| 2. Cartografía OSM de Madrid | `fases/02_cartografia_osm/` | scripts de Overpass, snapshots OSM, metadatos y traducción de configuraciones regionales |
| 3. Catálogo y representaciones | `fases/03_catalogo/` | F1 y F3, CRS, normalización, relaciones, STRtree, generación cartográfica y manifiestos F4 de imágenes y embeddings |
| 4. Integración de IA y refinamiento | `fases/04_integracion_ia/` | Qwen textual, CT2L, DQ-Pilot, F5.3–OSM, Mapillary, VLM, backend, frontend MapLibre y puertos supervisados |
| 5. Diseño y ejecución experimental | `fases/05_experimentos/` | ejecutor y observador factoriales, protocolos, selección, métricas, scripts de pruebas de desarrollo y evaluación |
| 6. Análisis y documentación | `fases/06_analisis_documentacion/` | análisis, tablas y gráficas futuras, documentación técnica y enlaces históricos. La memoria LaTeX pertenece al titular y queda fuera de esta intervención |

Compartir en una ubicación común explícita los contratos JSON, el empaquetado Python, la canonicalización, las utilidades de publicación atómica, la procedencia y el soporte de despliegue. Mantener el mismo código fuente para servicios y pruebas. Migrar primero con inventario de símbolos e importadores. Diez archivos Python de la ruta principal referencian el checkout hermano `-maplibre-pgx`. Los puntos de corte incluyen `backend/atlas_api/main.py`, `run_factorial_runtime.py`, `qwen_gb10_ats_text.py` y `qwen_vl_gb10_ats_gate.py`. Fijar propiedad de esos módulos antes de resolver los imports cruzados. Los clones externos mantienen su licencia y sus revisiones, y las referencias históricas de las operaciones siguen resolviendo por ruta y hash.

Los manifiestos de `ExpansionProfile` resuelven archivos relativos a la raíz y ligan catálogo, mapas, F1, snapshot F2, F3, selecciones visuales y embeddings. Los montajes CT2L y API usan `/workspace/project`. El despliegue Compose, los servicios supervisados, las URLs de estilos y tiles, Nginx y la inicialización frontend dependen de esas ubicaciones. Crear un mapa viejo→nuevo antes del primer movimiento. Distinguir el bundle histórico inmutable y una proyección de migración que preserve la identidad de los activos. Confrontar las 1.671 imágenes, sus hashes por ID, la alineación de filas de embeddings, los manifiestos, el orden de candidatos y los endpoints tras cada lote. Versionar referencias portables y mantener imágenes, embeddings, checkpoints y GT fuera de Git. [Contrato de perfil](../src/tfg_phase0/expansion_profile.py) · [Compose](../compose.mvp.yaml).

Marcar para revisión los parches de perfiles sustituidos, los lanzadores de ramas ya cerradas y las compilaciones frontend históricas. Sólo pueden archivarse como obsoletos tras localizar sus llamadas y recibos y garantizar una ruta histórica resoluble. Preservar los materiales activos y sellados. No se realizaron movimientos, borrados ni cambios sobre la memoria. Antes de PR 1, revisar el árbol reubicado, ejecutar la regresión y comprobar una reconstrucción con los mismos manifiestos y binarios.

## Componentes consolidados y fronteras

| Componente | Implementación, algoritmo y límite |
|---|---|
| Cartografía y catálogo | F2 vincula el snapshot y su procedencia. F3 proyecta a EPSG:25830 y usa STRtree para cribar y después intersección exacta para asociar objetos a celdas, con contexto de relaciones acotado. El bundle canónico congela CRS, inputs, identidad y checksums. [Cierre F3](PHASE3_CLOSURE.md). |
| Recuperación | CT2L compara representaciones de texto e imagen por coseno y conserva el ranking exhaustivo, las puntuaciones y la reserva. La identidad de la galería y sus arrays forma parte del perfil. E0 y el ranking archivado se conservan como evidencia y queda pendiente la repetición integral autorizada que proceda. [Contrato de recuperación](DQ_ITERATIVE_CONTEXT_VALIDATION.md). |
| DialogueVPR | B_adaptive verifica correspondencia Top-10 y orden del panel, con mínimo de nueve fotos. DQ-Pilot codifica vista por vista y genera sobre el panel conjunto. Las actualizaciones preservan interrogativas, aclaraciones y respuestas literales y controlan redundancia, temporalidad y soporte. [Informe técnico](DIALOGUEVPR_TECHNICAL_REPORT.md). |
| F5.3 y geometría OSM | F5.3 valida JSON estricto y admite evidencias de extracción y fuentes independientes bajo la política vigente. OSM verifica relaciones geométricas sobre la reserva regional, con evidencia positiva provisional, peso unitario para `inside`, β=0,1 y cobertura mínima 0,5 en el puerto ordinario. El ranking de origen se conserva como fallback. [Implementación de refinamiento](../backend/atlas_api/dialogue_refinement.py). |
| VLM | La calidad, pose y exclusión anteceden al gate y los claims. Se conserva caché de preprocesado y encoder dentro de una vista, decisión de evidencia supervisada y neutralidad de la falta de imagen. La fusión normaliza la base sobre Top-50 y mantiene la política visual vigente; la falta de soporte produce fallback verificable. [Plan visual](PHASE_VLM_VISUAL_RERANKING_PLAN.md). |
| Operación y persistencia | StageLease, terminales ligados a UUID y SHA, cgroups, memoria, cancelación, postflight y liberación delimitan cada operación. API y MapLibre muestran el Top-10 persistido y SSE permite recuperar el estado. [Catálogo de evidencias](DIALOGUEVPR_EVIDENCE_CATALOG.md). |

La preparación científica conserva **0/6** y **0/50** admitidos. El expediente público queda fuera de ambas particiones. Los requisitos de custodia, calibración, congelación, auditoría documental posterior, PR 1, autorización de las 400 filas y PR 2 siguen vigentes. [ROADMAP](TFG_COMPLETION_ROADMAP.md).

## Calificación supervisada de F5.3 con Python independiente

El titular autorizó un lanzamiento de la operación
`7cbbeafb-0b7f-44a6-bd64-dd970f73f9b0`, con plan
`62c4bfd1d1d1b82fc60627e48659fc57d98edc6854c4462208cb0985b75d1447`
y alcance `f455bf8c1e3bd5cf2d0e8f7e279ba84fc882ad84ce35a786a2fac367182f7940`.
El plan fijó el checkpoint original, GB10, BF16, SDPA y
`gb10_ats_static`, con 1.371 tokens de entrada, 768 de presupuesto
y 2.139 posiciones. La generación terminó en EOS, con 161 tokens
y JSON Schema conforme. El worker emitió un terminal `SUCCEEDED`.
Las rutas de los nueve paquetes anotados y los 119 mapeos de
biblioteca acreditaron el intérprete propio y el driver del host.
El cotejo de módulos, rutas Python y mapeos excluyó `vllm-docker`.
El cgroup quedó retirado y el recibo de StageLease acreditó la
liberación, con cero procesos CUDA y cero reintentos.
[Alcance](../.runtime/mvp-general-development/f53-qualification-independent-final-20261130/authorization.request.json) ·
[Recibo de calificación](../.runtime/mvp-general-development/f53-qualification-independent-final-20261130/qualification-recovered.json).

| Medición del expediente | Runtime ordinario archivado | Worker independiente |
|---|---:|---:|
| Carga instrumentada | 0,30 s | 0,32 s |
| Prefill a primer token | 5,03 s | 4,92 s |
| TTFT | 5,01 s | 4,90 s |
| Generación | 25,30 s | 25,08 s |
| Pico CUDA asignado | 451,96 MiB | 451,96 MiB |
| Pico muestreado del cgroup | 1,87 GiB | 1,68 GiB |
| PSI some/full global y local | 0 µs / 0 µs | 0 µs / 0 µs |
| Reclaim directo local | 0 | 0 |
| Pared de F5.3 y OSM | 76,16 s | Pendiente de medición integrada |

El proceso padre había importado NumPy 2.3.5 del venv de inferencia.
La etapa de geometría exige NumPy 2.5.4 y se detuvo tras la
liberación del worker. El cierre se completó offline sobre el
terminal sellado con el puerto ordinario OSM, NumPy 2.5.4,
Shapely 2.1.2 y GEOS 3.13.1. Coincidieron el JSON crudo y expandido,
las cinco decisiones, las 50 puntuaciones, Top-50, Top-10 y la
huella del resultado OSM completo. La reproducción admitió el
mismo handoff y generó cero inferencias. Duró 5,00 s. La pared
reconstruida de solicitud a terminal del worker fue 68,56 s,
obtenida de marcas de archivo. El tiempo de pared integrado
queda pendiente y las proyecciones de campaña conservan su base
vigente.
[Recuperación sin supervisor de lanzamiento](../scripts/recover_f53_independent_qualification.py).

El intérprete y el worker de inferencia quedan calificados para
el expediente, la revisión y el presupuesto acreditados. El
lanzador ahora comprueba la versión geoespacial del supervisor
al preparar el plan. El supervisor se prepara con `.venv-geo`
y el worker usa el venv independiente sellado. Los paquetes de
apoyo, cuando hagan falta, se añaden después del entorno
geoespacial. La configuración candidata del servicio usa
`ATLAS_DIALOGUE_HOST_PYTHON` y `ATLAS_DIALOGUE_HOST_SUPPORT_SITE`. Esta comprobación separa los dos requisitos de
NumPy antes de solicitar autorización. El archivo `runtime.json`
contiene el intérprete, el lock y el sello del decodificador.
`ATLAS_INTERACTIVE_F53_RUNTIME` permite referenciarlo para el perfil
CUDA dentro del alcance sellado. La calibración deberá acreditar
la política para prompts adicionales y la frecuencia de excesos
de capacidad. CPU conserva el perfil ordinario.
[Lanzador](../scripts/prepare_f53_independent_qualification.py) ·
[Configuración de ejemplo](../.env.mvp.example).

## Dependencias activas por modelo

La auditoría leyó metadatos de distribución y evaluó los marcadores
activos, incluidas las dependencias con extras de CUDA. Registró
versiones, huellas de METADATA y RECORD y la referencia a la rueda
cuando existe en el lock compartido. Las cifras de esta tabla son
del grafo transitivo por perfil y no suman instalaciones separadas.
[Auditoría de metadatos](../scripts/audit_model_python_dependencies.py) ·
[Recibo](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/model-dependency-audit.json).

| Perfil | Distribuciones | Requisitos activos | Próxima comprobación |
|---|---:|---:|---|
| Qwen textual BF16 | 55 | 75 | E0 y actualizaciones autorizadas. El puerto sella el entorno con `ATLAS_QWEN_TEXT_RUNTIME`. |
| F5.3 BF16 estático | 65 | 86 | Calibración del alcance operativo y medición integrada con supervisor geoespacial. |
| DQ-Pilot BF16 SDPA secuencial | 62 | 86 | Calificar Q1–Q3 bajo supervisor. Preparar copia del código DQ56 con `--independent-python` y seleccionar `ATLAS_DQ_INDEPENDENT_RUNTIME`. |
| Qwen3-VL BF16 SDPA conjunto | 68 | 96 | Calificar procesador, gate y claims con el LMFE instalado. El perfil sella el entorno con `ATLAS_INTERACTIVE_VLM_RUNTIME`. |
| CrossText2Loc FP32 | 51 | 74 | Acreditar el entorno separado y el puerto conjunto con las 1.671 puntuaciones. |

Los cuatro recorridos supervisados disponen de sus configuraciones
de origen o alternativas CPU. Qwen textual y VLM CUDA comparten
las ruedas del entorno independiente y registran el origen dentro
del worker. El parche DQ56 para una copia separada valida el
intérprete, los paquetes y sus rutas antes de construir el manifiesto.
La sonda de metadatos comprobó Torch 2.11.0+cu130, TorchVision
0.26.0+cu130, CUDA 13.0 y Transformers 5.9.0. El procesador
de DQ-Pilot se ejecutaría con CUDA oculta desde ese intérprete. La calificación operativa de Qwen textual, DQ-Pilot y
VLM conserva sus aprobaciones propias. Para revertir una futura
activación autorizada, volver a la configuración y raíz de runtime
anteriores y retirar las variables del intérprete independiente.
Conservar los paquetes y recibos de operaciones ya selladas.
[Configuración DQ56 preparada](../scripts/prepare_dq_gb10_sequential_runtime.sh) ·
[Recibo estático DQ56](../.runtime/mvp-general-development/python-dq56-f53-independiente-20261130/dq56-processor-runtime-static.json) ·
[Configuración de los workers](../.env.mvp.example).

CrossText2Loc conserva NumPy 1.26.4 y las ruedas Torch 2.11.0
`+cu130` y TorchVision 0.26.0 `+cu130` en su entorno propio. La
ruta ordinaria usa la imagen fijada del proyecto. El lock de
reconstrucción reúne 50 ruedas con SHA-256 publicados por PyPI o
el índice oficial cu130. Para CLIP se construyó una rueda local con
setuptools 78.1.0 a partir del commit fijado del proveedor. Los
cinco archivos instalables coinciden con la instalación de
referencia. La rueda local tiene SHA-256
`0bff1fbe8a932e6d6eba3a310b882c7c3a2be8a28c78b41dd7f8134ab9e1a82c`.
Los demás hashes publicados se verificarán sobre los bytes al
materializar un entorno nuevo. Reutilizar las ruedas existentes
si coinciden sus huellas. Conservar los checkpoints y embeddings
en sus ubicaciones actuales.
[Lock CT2L de artefactos](../config/ct2l-aarch64-wheel-candidate.lock.txt) ·
[Lock de identidad](../config/ct2l_isolated_runtime_requirements.lock.txt) ·
[Rueda local](../.runtime/mvp-general-development/ct2l-reproducible-20261130/clip-wheel/clip-1.0-py3-none-any.whl) ·
[Versiones PyTorch](https://pytorch.org/get-started/previous-versions/) ·
[Metadatos PyPI](https://docs.pypi.org/api/json/).

Para reconstruir CT2L, copiar el lock de artefactos a un archivo
local y añadir la ruta absoluta de la rueda CLIP con `--hash=sha256`
y su huella. Descargar con `pip download --require-hashes --no-deps`
en un wheelhouse propio, o reconstruir el lock con referencias a
los blobs locales ya cotejados. Crear un venv CPython 3.12 nuevo,
instalar desde ese wheelhouse con `--no-index --no-deps --require-hashes`
y ejecutar `pip check`. Para la rueda local, añadir `wheel_path` relativo al proyecto y
`wheel_sha256` en la sección `openai_clip` de un manifiesto CT2L
nuevo. El validador compara los bytes de la rueda, el SHA-256 de
`direct_url.json` y los módulos instalados. La instalación VCS
preexistente conserva su validación por commit. Ligar el recibo al
plan del puerto conjunto antes de solicitar su calificación. La prueba
CUDA FP32 deberá conservar escala, precisión, orden, catálogo,
embeddings y puntuaciones. La imagen fijada sigue disponible para
reversión. Ningún servicio activo se cambió.

## Commons cerrado y cobertura de DialogueVPR

El manifiesto v3 conserva las 55 fotografías v2 y añade 30 JPEG.
La ampliación usó hasta dos nuevos intentos por cada uno de los
21 puntos de la cuadrícula existente. Reutilizó las respuestas
archivadas y completó la consulta que faltaba. Hubo 42 intentos de
JPEG adicionales y 12 rechazos por tamaño, resolución o formato.
La selección se ordenó por disponibilidad de orientación, distancia
al punto de cuadrícula e ID. El conjunto permaneció ciego a GT,
descripción y rankings. Conserva 85 imágenes, 21 orientaciones
declaradas y cero secuencias declaradas. Su SHA-256 canónico y de
archivo es `ca8bce2e805e2e23d1de616d643aa7c96e1ccc13ba009ae1c2700f270713f44b`.
El control de exclusión del testigo pasó sobre el conjunto
completo.
[Manifiesto público v3](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/commons-corpus-candidato/manifest-v3.json) ·
[Procedimiento](../scripts/extend_public_commons_corpus.py) ·
[Política de acceso a la API de Wikimedia](https://www.mediawiki.org/wiki/Wikimedia_APIs/Access_policy).

La criba individual da **78/1.671 (4,67 %)**, con 43/1.120 en Centro
y 35/551 en Retiro. Sólo 31 celdas tuvieron una foto con cámara
dentro de la celda. La orientación declarada permite probar
compatibilidad exterior bajo las mismas reglas geométricas de
Mapillary. Coordenadas de cámara, metadatos de orientación y
licencia conservan sus fuentes originales. Orientaciones ausentes,
diferencias de época, perspectivas repetidas y celdas sin vistas
limitan la cobertura. La agrupación puede descartar una vista por
ambigüedad aunque la criba individual la acepte.

| Control offline | Grupos | Grupos con ≥9 vistas | Máximo |
|---|---:|---:|---:|
| Diez celdas cercanas a anclas del catálogo | 72 | 0 | 2 |
| Diez celdas dispersas | 72 | 0 | 2 |
| Panel de control sobre celdas con cámara interior | 1 | 1 | 10 |

Los grupos de cobertura tienen semilla archivada y evalúan dos
geometrías ilustrativas de un Top-10 sin usar rankings reales.
Hubo una transición con dos fotos compartidas entre grupos cercanos
y ninguna en los dispersos. La disponibilidad de Q1–Q3 se comprueba
sobre la salida CT2L de cada ronda. Si una ronda queda bajo nueve,
se aplica el comportamiento B_adaptive vigente. El control
positivo acredita el puerto, los hashes y el orden del panel
persistido. El control sin cobertura activó el umbral ordinario.
[Cotejo del puerto y distribuciones](../.runtime/mvp-general-development/piloto-publico-plaza-20261130/commons-port-audit-v3.json).

El adaptador enlaza el corpus cerrado con el puerto ordinario de
adquisición y su selector. Verifica los dos sellos, la procedencia,
licencia y autoría, revisión de Commons, posición, orientación
cuando consta, SHA-256, dimensiones, contraste y unicidad de
píxeles. La exclusión se aplica a IDs, nombres, URLs y bytes. El
panel vuelve a comprobar exclusión, deriva su miniatura, conserva
el SHA de fuente y registra el corpus. La API verifica los bytes
del derivado para una sesión normal y MapLibre puede mostrar la
atribución y la licencia. Mapillary conserva su adquisición por
API y su caché. El lote de Commons usa blobs locales de sólo
lectura, ninguna consulta durante la selección y ninguna secuencia
inventada. Los campos ciegos de DQ conservan la misma preparación.
[Puerto](../src/tfg_phase0/closed_commons.py) ·
[Selector](../backend/atlas_api/dialogue_panel.py) ·
[Créditos en la interfaz](../frontend/src/dialogue-session.js).

Para cobertura ordinaria conviene evaluar primero un lote cerrado
y acotado de Mapillary, con una credencial propia y una tarea de
adquisición separada del ejecutor cuando se acredite su aislamiento.
Aplicar la misma cuadrícula predeclarada, registrar cobertura por
región, secuencias, diversidad de cámara y calidad, y medir los
mismos grupos cercanos y dispersos. Incrementar por lotes fijados
antes de observar los rankings del piloto y detener la ampliación
si las vistas únicas y la cobertura marginal quedan estancadas.
El catálogo, el ranking y el umbral de nueve conservan sus reglas.
Usar un corpus cerrado Commons para las pruebas de puerto y
acreditar separadamente cada proveedor antes de operar. El lote
actual es insuficiente para afirmar funcionamiento ordinario.
[API Mapillary](https://help.mapillary.com/hc/en-us/articles/360010234680-Accessing-imagery-and-data-through-the-Mapillary-API) ·
[Licencia y atribución](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data).

El lanzamiento público sigue bloqueado por cobertura y custodia.
Falta el cotejo reservado de no solapamiento, ligado a ambos
sellos del corpus y de la proyección de exclusión
`atlas-global-photo-exclusion/v1`. Falta comprobar desde las
identidades efectivas del proceso API, ejecutor y workers la única
ruta de fotografías, la ausencia de accesos a archivo histórico,
galerías privadas, GT, H38–H61, seis expedientes de calibración
y 50 definitivos. El custodio puede publicar un recibo de exclusión
sin publicar el inventario reservado. La prueba aislada de
permisos del observador sigue su propio procedimiento. El piloto
conserva B_adaptive, el máximo de tres rondas y los validadores ya fijados, el
recorrido final por F5.3, OSM, VLM, Top-10, API, lista y MapLibre,
y requiere autorización propia cuando se acrediten sus requisitos.
[Intervención administrativa](PGX_CUSTODIA_OBSERVADOR.md).
