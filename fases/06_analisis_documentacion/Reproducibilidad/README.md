# Inventario para la integración definitiva

## 1. Objetivo

Reconstruir el estado de desarrollo y justificar la ubicación de cada fuente, activo y evidencia antes de una eventual integración.

## 2. Funcionalidad

Localizar un archivo por origen o destino, reconocer el componente responsable y distinguir el material publicable del que necesita custodia.

## 3. Modelo, versión y procedencia

La rama de respaldo y los incrementos privados se identifican por commit, árbol e índice de huellas. Los modelos y datos tienen revisiones propias.

### Inventario operativo de los cinco modelos

Montajes del perfil común de desarrollo del 8 de diciembre.

| Componente | Dispositivo de desarrollo vigente | Entrada ligada al perfil |
|---|---|---|
| Qwen textual | Qwen3-8B BF16 en GB10 | Intérprete, worker ATS contextual, pesos y gramática. |
| CrossText2Loc | CPU FP32 con cuatro hilos | Worker y límite de hilos, tokenización, catálogo de 1.671 candidatos y sus embeddings. |
| DialogueVPR | DQ-Pilot BF16 secuencial en GB10 | Worker, política de admisión, historial literal y fotos asociadas por ronda. |
| F5.3 | Reglas en CPU y selector en GB10 si aparece un menú elegible | Gramática y cobertura, literales ligados a sus turnos, menú y recibo de admisión. |
| Verificador visual | Qwen3-VL-8B-Instruct BF16 en GB10 | Worker conjunto, lote de hasta cuatro fotos, claims, caché del encoder y guardas. |
| OSM y etapas deterministas | CPU | Snapshot EPSG:25830 del área activa, procedencia de las geometrías y parámetros del gate. |

El perfil, las fuentes y los recibos de las cuatro V08 acreditan
esta configuración de desarrollo. Los manifiestos de aceptación
instalada tienen su propia verificación de montajes.
Perfil ejecutado en V08 (evidencia local) ·
[Dependencias y comandos de revisión](../../04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion-dependencias-y-montajes-de-la-revisión-local) ·
[Intervención de Atlas](../../../docs/PGX_ACTIVACION_OPERATIVA.md#reanudación-del-carril-humano).

## 4. Características técnicas

El inventario cuenta archivos y enlaces una sola vez por nombre. Los bloques ocupados se comparan por objeto físico para evitar duplicar enlaces duros.

## 5. Arquitectura

### Componentes y precedencia propuesta

| Componente | Base propuesta | Cotejo y dependencias |
|---|---|---|
| Sesiones y API del perfil ampliado | Checkout activo y lectura de los contratos de `f0666a0` | Colisión por altas del mismo path en `dialogue_sessions.py`, rutas, ejecutores, salud y settings. Preservar recuperación E0–E3, API, SSE, separación normal/experimental y fallos de worker. Revisar qué consumidores conservan las rutas FreeText previas. |
| Frontend | Checkout activo para selector regional, diez celdas, consenso y sesiones actuales. PGX y `f0666a0` para progreso y cobertura de contratos antiguos | Colisión en `api.js`, `main.js`, `map-data.js`, `visuals.js`, Nginx y Compose. Comparar contratos y estado del navegador. Recuperar casos de regresión y mantener una implementación por flujo activo. |
| Extracción y verificación OSM | Política activa en backend y módulos geométricos y semánticos de PGX usados por el puerto | Dependencias `compact_osm_extraction`, `osm_geometry_verifier`, `hybrid_osm_extraction`, `osm_candidate_scoring`, F3 e índices regionales. Integrar con la corrección de timeout, el adaptador de 50 candidatos y la verificación literal. |
| VLM | Puerto nativo del activo más worker, caché y adaptadores PGX | Conciliar `visual_quality_gate.py`, el runner v4, política de scoring, OCR, deduplicación, gates y normalización de Top-50. Probar fallback por etapa y comprobación exacta de orden. |
| DQ-Pilot, Qwen y CT2L | Checkout activo y fuentes nativas más recientes con procedencia comprobada | El código de arranque todavía depende de módulos `research/` y scripts en la copia nativa. Revisar contra la base de `f0666a0`, reconciliar parches y registrar qué archivos del runtime son propios y reproducibles. Conservar DQ56, StageLease, MemoryGuard, hashes y checkpoints congelados. |
| Factorial y observador | Adaptador de sesión y observador del activo, junto con `factorial_execution.py` y dependencias confirmadas en PGX | Mantener el contrato frontend sin Codex y la separación del canal del observador. Conservar matriz, reanudación, sellos, procedencia de respuestas y exclusión de GT. |
| Docs, schemas y pruebas | Consolidación manual de ambas bases siguiendo ROADMAP y los contratos activos | Solapamientos en DECISIONS, EXPERIMENTS, fases, `README.md`, schemas F3/F4/F5 y suites. La fecha de archivo por sí sola no determina la versión correcta. No abordar la memoria LaTeX en esta integración funcional. |

## 6. Fundamentos

El despliegue depende de importaciones, rutas literales, configuraciones y vistas de solo lectura. Cambiar una ruta exige comprobar todos sus consumidores.

## 7. Algoritmos y fórmulas

Calcular la reducción relativa como la diferencia entre el recuento inicial y el final dividida por el inicial. Separar esa medida del espacio recuperado y del crecimiento operativo.

## 8. Implementación del TFG

### Reorganización física del 16 de diciembre

El inventario se actualizó el 18 de diciembre. Las rutas que requieren el despliegue o las revisiones históricas se conservan con su componente responsable. Quedan pendientes la acreditación física y la integración definitiva. Partimos de `76a29c0f44285443eac47ca37a58c8c9b7d54c79` más las modificaciones locales del corte de las 14:00. El commit aislado no reconstruye ese estado.

#### Cómo localizar un archivo

El [índice de movimientos y responsables](rutas.csv) admite búsquedas por ruta anterior, destino, fase, componente y acción. Abarca las 1.768 entradas anteriores de los seis directorios generales, 26 movimientos o retiradas dentro de las fases y siete incorporaciones asociadas. Los [inventarios previos](AUDITORIA_PR1_272.csv) y la [auditoría de investigación](AUDITORIA_INVESTIGACION_PR1.csv) conservan la procedencia histórica.

```text
fases/
  01_estado_del_arte/
    Tecnicas/
  02_cartografia_osm/
    Preparacion/
  03_catalogo/
    Candidatos/   Asociaciones/   Renderizado/   Mapillary/
  04_integracion_ia/
    Qwen/   CT2L/   DialogueVPR/
    Refinamiento/
      Extractor_Evidencias/   Verificador_OSM/   VLM/
    Frontend/   Backend/   Infraestructura/   Observador/   Modulos_comunes/
  05_experimentos/
    Qwen/   CT2L/   DialogueVPR/   Extractor_Evidencias/   Verificador_OSM/   VLM/
    Calibraciones/   Evaluacion_factorial/   Evaluacion_humana/   Rendimiento/
  06_analisis_documentacion/
    Metricas/   Reproducibilidad/
```

Los [índices por fase](../../README.md) enlazan las guías. El componente conserva solo las subcarpetas que utiliza. Los datos locales siguen bajo `data/` y los esquemas compartidos bajo `schemas/`. Los contratos geográficos y los procesos de despliegue aún ligados a una ruta de fase conservan ese punto de entrada. Las referencias de publicaciones y contratos anteriores se interpretan con la revisión de origen.

#### Rutas propias antes y después

Se cuentan archivos y enlaces del inventario de fuentes, sin directorios, entornos, datos generados, secretos ni dependencias instaladas. Cada enlace cuenta una vez.

| Área | Antes | Después | Cambio y motivo |
|---|---:|---:|---|
| `src` | 233 | 194 | Salen 39 módulos de análisis, catálogo, integración y experimentos. Se conservan las API importadas por clientes, trabajadores o validadores. |
| `tests` | 482 | 18 | Se trasladan 464 archivos, se integra una prueba y se añade un lector compartido de historiales. |
| `scripts` | 799 | 320 | El índice registra 445 traslados y 34 enlaces retirados. Se conservan 89 rutas de despliegue, 230 con consumidores identificados y el lanzador G1 que busca sus auxiliares en el mismo directorio. |
| `research` | 82 | 68 | Catorce módulos pasan a sus componentes. Quedan 25 rutas del despliegue y 43 con dependencias de investigación. |
| `docs` | 40 | 27 | Ocho documentos de componente y cinco capturas se reubican. Permanecen la gobernanza, contratos y referencias de intervención. |
| `config` | 132 | 63 | 69 archivos de configuración y diseño se ubican en sus componentes. Dos rutas de despliegue, una de compatibilidad y 60 perfiles con referencia, uno exclusivamente local. |
| **Seis carpetas** | **1.768** | **690** | **1.078 entradas menos, un 61,0 %**. |
| `fases` | 238 | 1.275 | Incluye pruebas, herramientas, guías, análisis y evidencias reproducibles. |
| **Todas las fuentes** | **2.326** | **2.286** | 1.063 traslados, una integración, 55 enlaces retirados y dieciséis incorporaciones. |

Las rutas del paquete común se importan desde la aplicación, la proyección de ejecución o las herramientas de investigación. En la entrega exterior del inventario inicial, de 307 rutas, 305 coinciden por nombre con fuentes locales y dos se generan para el perfil. El corte original de reorganización preservó las 305 sin cambiar bytes ni modo. Las revisiones operativas posteriores se cotejan por separado en el [registro de activación](../../../docs/PGX_ACTIVACION_OPERATIVA.md). Las 257 rutas de los seis directorios que pertenecen a la entrega se identifican en el CSV. Las referencias de consumo incluyen las herramientas locales de PGX y las revisiones históricas reproducibles en su árbol de origen. El respaldo público conserva 689 de las 690 rutas generales. La diferencia es la configuración de una sesión personal.

#### Comprobación de las rutas compartidas el 18 de diciembre

Se resolvieron las 28 clasificaciones abiertas. El [preparador de DQ56](../../04_integracion_ia/DialogueVPR/scripts/prepare_dq_gb10_sequential_runtime.sh) usa los parches de DialogueVPR y del observador desde sus componentes. El [perfil exterior](../../04_integracion_ia/Infraestructura/perfil_exterior_pgx.py) sigue leyendo el parche secuencial de `scripts/`. La sonda ATS busca el suyo junto al programa. El [diagnóstico DGX](../../04_integracion_ia/Infraestructura/scripts/check_dgx.sh) y la [relectura sin inferencia](../../05_experimentos/Qwen/scripts/replay_qwen_cartographic_normalization.py) se localizan en sus fases.

El perfil AppArmor, el ajuste de systemd y el perfil interactivo mantienen sus rutas de instalación o consumo. Los scripts de preparación de Atlas y los de uso personal conservan sus llamadas desde PGX. Los lanzadores históricos que buscan un archivo vecino, verifican el propio código o figuran en los procedimientos de recuperación siguen en `scripts/`. Se preservan las entradas de instalación de terceros y de Fase 0 que identifica [AGENTS.md](../../../AGENTS.md). La [verificación de compatibilidad](../../../docs/EXPERIMENTS.md#reproducción-de-los-parches-de-dq56) cubre cuatro preparaciones de fuentes. No habilita los permisos de las sesiones históricas.

Los [nueve módulos de investigación y cuatro plantillas históricas](../../../docs/EXPERIMENTS.md#módulos-de-investigación-y-plantillas-recuperadas) se contrastaron con sus huellas anteriores (evidencia local) y el registro de las cuatro recuperaciones (evidencia local). Se conservaron los hashes de las funciones experimentales. El plan antiguo de traducción identifica el corpus de `config` por su ruta y la solicitud identifica el programa de `scripts` por su contenido.

Se trasladaron [18 módulos del paquete común](../../../docs/EXPERIMENTS.md#módulos-de-fase-con-consumidores-localizados) después de localizar los puntos de uso. Se mantienen los imports relativos entre archivos del mismo componente. Las carpetas numeradas se importan con `importlib.import_module` desde la raíz. Rutas antiguas, huellas y consumidores (evidencia local).

La [recuperación del segundo turno](../../../docs/EXPERIMENTS.md#recuperación-del-segundo-turno-sin-sesión-privada) se prueba sin el expediente de origen. Se conserva el historial de Git para los ensayos de preguntas V9c y V9d. El registro (evidencia local) reúne los siguientes diez traslados.

El [lote siguiente](../../../docs/EXPERIMENTS.md#aislamiento-de-las-pruebas-de-desarrollo-visual) reúne doce módulos de selección de imágenes, experimentos y métricas. Se cotejaron los consumidores y se conservó el acceso a la revisión histórica de texto mediante Git. La carga de los tres archivos de la prueba visual v9a queda limitada a los casos que los necesitan.

#### Configuraciones y herramientas de los pilotos

El [conjunto de 53 traslados](../../../docs/EXPERIMENTS.md#configuración-y-pruebas-de-los-pilotos-de-desarrollo) mantiene las veinte configuraciones con los bytes de la [revisión de origen](https://github.com/gaxur/TFG-geolocalizacion-textual/tree/324976324ed69ea8151e665484e432231bba56d7/config). Se conserva la fecha y el alcance de las autorizaciones de pilotos anteriores. No sirven para iniciar trabajos nuevos. La [matriz sintética](../../05_experimentos/Evaluacion_factorial/config/factorial_matrix.synthetic.csv) pertenece a la verificación de diseño.

Para recuperar un lanzador histórico junto con su huella, consultar la revisión completa que se usó en el ensayo. En los 18 programas Python y seis guiones de shell trasladados se verificó la referencia a la raíz del proyecto. Las órdenes vigentes se localizan en el [índice de rutas](rutas.csv). Los ajustes activos del puerto 8080, el perfil de AppArmor y las entradas de sistema permanecen en sus ubicaciones de servicio.

En la [siguiente revisión](../../../docs/EXPERIMENTS.md#dependencias-históricas-de-los-trabajadores-y-plantillas) se trasladaron 22 herramientas y trece configuraciones con pruebas propias. Se preservaron las copias anteriores con sus entradas locales. Las solicitudes que fijan el código original deben cotejarse en su revisión histórica. Las pruebas de revisión textual usan el intérprete de la instalación elegida.

#### Pruebas trasladadas por componente

El 17 de diciembre se movieron trece pruebas a los componentes de la fase 4. Los originales con sus rutas anteriores están en el [corte a00c096](https://github.com/gaxur/TFG-geolocalizacion-textual/tree/a00c096f8a56896c55152f046d90c54788f8e367/tests). Los programas históricos que reconstruyen ese corte conservan los nombres de entonces. Para la copia vigente, usar [la selección CPU](regresion_cpu.txt) y [las rutas actuales](rutas.csv).

El lote de las 21:03 añade 112 movimientos. Dos pruebas pasan a la fase 2, cinco a la 3, 23 a la 4 y 82 a la 5. El [inventario de rutas](rutas.csv) traduce las invocaciones anteriores a `python -m pytest`. Se actualizaron el [conjunto de CPU](regresion_cpu.txt), las referencias al directorio del proyecto y las importaciones de casos auxiliares. La [comparación de recogida](../../../docs/EXPERIMENTS.md#traslado-de-pruebas-y-procedencia-de-respuestas) conserva las limitaciones de los expedientes históricos.

Los [cinco módulos de ejecución y custodia](../../../docs/EXPERIMENTS.md#pruebas-de-custodia-y-ejecución-en-sus-componentes) mantienen sus nombres al exportar el perfil de simulación. Para las órdenes históricas que usan rutas antiguas, consultar el [corte previo](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/1b7024793550d08ed3f514d7450055d5c70e8d58).

Quedan 18 entradas en `tests/`. Se conservan diez módulos de prueba, tres utilidades compartidas y cinco archivos de entrada de la copia factorial, la revisión de fidelidad de Qwen y el protocolo de texto libre. Los módulos de prueba incluyen el punto de entrada de Fase 0, los controles de 8080 y los que usa la preparación de una copia de desarrollo. Los [dieciséis archivos para las pruebas de las fases 2 a 5](../../../docs/EXPERIMENTS.md#entradas-de-prueba-cartográficas-y-de-los-trabajadores) mantienen los bytes de la revisión `b85279d`. El grupo F3 completo se conserva en Asociaciones. La versión histórica del ejecutor de texto libre se recupera mediante su objeto Git.

Los [43 traslados anteriores](../../../docs/EXPERIMENTS.md#regresión-de-las-pruebas-históricas-en-las-fases-3-a-5) se pueden revertir usando el árbol `09685e2`. Se retiraron cinco búsquedas en un repositorio hermano. Los contratos ya están en este árbol.

Para reproducir el grupo de memoria DQ37–38 con los originales, configurar `DQ_PILOT36_TELEMETRY` y `DQ_PILOT37_OLD_PACKAGE` en la copia de desarrollo autorizada. Si falta la variable, se indica la omisión. Si apunta a un archivo ausente o incompatible, se conserva el error. El ensayo H27 de selección del dispositivo necesita PyTorch y Transformers instalados. Las pruebas sin pesos usan dobles de carga y del dispositivo.

#### Programas por fase y componente

Los [siete programas de la fase 5](../../../docs/EXPERIMENTS.md#programas-de-diálogo-cartografía-y-estabilidad) conservan sus consumidores de prueba. Las herramientas de revisión del intercambio de memoria y los controles históricos de la campaña visual usan las mismas entradas y criterios. Para verificar un experimento que identifica un programa por su huella, consultar su revisión de origen y conservar las autorizaciones anteriores como evidencia.

Los [14 programas de preparación, diálogo y evaluación](../../../docs/EXPERIMENTS.md#pruebas-de-diálogo-sin-el-expediente-visual-privado) se trasladaron con sus pruebas. Los [saldos históricos de espacio](../../05_experimentos/DialogueVPR/tests/test_dq_pilot3_storage_plan.py) se reproducen en una carpeta temporal vacía. Rutas y huellas (evidencia local).

Los [24 programas de catálogo, integración y ensayos](../../../docs/EXPERIMENTS.md#programas-con-pruebas-como-únicos-consumidores) conservan sus huellas y dependencias de prueba (evidencia local). Las copias históricas de estos programas que documentan ejecuciones anteriores permanecen con su revisión de origen.

Las [18 herramientas de catálogo, integración y experimentos](../../../docs/EXPERIMENTS.md#programas-de-catálogo-integración-y-experimentos) se invocan como módulos desde la raíz. El [inventario](rutas.csv) identifica el destino de cada programa. Para obtener el nombre del módulo se quita la extensión `.py` y se cambia cada barra por un punto. Las ayudas que enumeran escenas de un archivo histórico siguen necesitando ese archivo.

Los [parches históricos y las pruebas de navegador](../../../docs/EXPERIMENTS.md#parches-históricos-y-pruebas-de-navegador-por-componente) conservan sus bytes y el modo de archivo. El registro (evidencia local) detalla cada ruta y verificación.

[Dos utilidades de MemoryGuard y ocho de experimentos](../../../docs/EXPERIMENTS.md#traslado-de-dos-herramientas-de-infraestructura-y-ocho-de-experimentos) conservan la interfaz de línea de órdenes. El registro del traslado (evidencia local) identifica la huella de cada ayuda y las dos versiones de su fuente.

La [preparación de capas del frontal](../../02_cartografia_osm/Preparacion/README.md#recursos-del-mapa-interactivo) reúne las seis entradas de cuadrícula, teselas, patrimonio, vegetación y ortofotos. Las ayudas funcionan sin descargar imágenes. Las huellas de origen y destino se conservan en el registro local del traslado (evidencia local).

El [último traslado a Métricas](../../../docs/EXPERIMENTS.md#entradas-de-evaluación-y-métricas-sin-enlaces) deja dos evaluadores bajo `Metricas/scripts`. El programa de expedientes con referencias importa el evaluador geográfico de su propio componente. Las [invocaciones desde la raíz](../../README.md) no requieren alias en `scripts`. El constructor de la simulación mantiene el ejemplo de fase 5 byte a byte y omite cuatro pruebas históricas y un evaluador sin dependencias en esa copia. Todos se conservan en el repositorio de trabajo.

La [traslación de la fase 2](../../../docs/EXPERIMENTS.md#preparación-cartográfica-en-su-componente) conserva la relación de seis fuentes (evidencia local) y el registro de diez enlaces retirados (evidencia local). Los otros cuatro programas ya estaban en su componente. Los siete alias de programas que permanecen corresponden a scripts de evaluación con referencias de pruebas, análisis o preparación de una revisión anterior.

La [reubicación de herramientas de Madrid](../../../docs/EXPERIMENTS.md#cuadrículas-de-madrid-y-herramientas-de-catálogo) conserva en el CSV el origen bajo `scripts/`. De los diez programas, cuatro estaban ubicados allí y seis residían en la raíz de la fase 3 con enlace de compatibilidad. El registro de orígenes físicos (evidencia local) se complementa con la tabla de enlaces retirados (evidencia local).

A las 22:35 se trasladaron [43 programas de experimentos históricos](../../../docs/EXPERIMENTS.md#herramientas-de-experimentos-históricos). Los índices `AUDITORIA_INVESTIGACION_PR1.csv` y `AUDITORIA_PR1_272.csv` conservan la ruta original que identificaba la revisión que se auditó. Consultar la columna `destino` de [rutas.csv](rutas.csv) para ejecutar las herramientas actuales por módulo.

A las 22:13 se trasladaron [35 programas y 21 configuraciones](../../../docs/EXPERIMENTS.md#programas-y-configuraciones-con-pruebas-asociadas). El paquete de fotografías de la revisión DQ-DEV 6.69 se conserva fuera del código. Para probar su interfaz con los originales, `TFG_DQ_DEV668_BLIND` puede indicar el directorio de las dos vistas en el entorno de custodia. Las pruebas de formato son independientes de las fotografías.

El [lote de las 21:48](../../../docs/EXPERIMENTS.md#programas-trasladados-por-componente) distribuye otros 110 programas. De ellos, 97 corresponden a experimentos y 13 a cartografía, catálogo o integración. El CSV conserva el origen. Para una ruta trasladada acabada en `.py`, quitar esa extensión y separar las carpetas con puntos al invocarla como módulo desde la raíz. Por ejemplo, `python3 -B -m fases.03_catalogo.Renderizado.scripts.preflight_f4_visual --help`.

#### Programas de experimentos de la fase 5

El lote inicial de esta sección traslada 29 programas con el mismo nombre de archivo. El [índice](rutas.csv) relaciona cada ruta histórica con su componente. Los programas que importan el paquete común se ejecutan como módulos desde la raíz. Para consultar las opciones de la revisión de metadatos sin recoger datos ni abrir imágenes, usar `python -B -m fases.05_experimentos.VLM.scripts.review_h26_h37_commons_metadata --help`.

| Componente | Traslados | Alcance |
|---|---:|---|
| [VLM](../../05_experimentos/VLM/scripts) | 16 | Anotaciones técnicas, comparativas de clasificación y metadatos históricos |
| [Evaluación humana](../../05_experimentos/Evaluacion_humana/scripts) | 7 | Importación, revisión y validación de valoraciones anteriores |
| [DialogueVPR](../../05_experimentos/DialogueVPR/scripts) | 2 | Cohorte de desarrollo e importación de revisión perceptual |
| [CT2L](../../05_experimentos/CT2L/scripts) | 2 | Conservación de clasificaciones históricas de F4 |
| [Qwen](../../05_experimentos/Qwen/scripts) | 1 | Preparación técnica de F5.2 |
| [Extractor de evidencias](../../05_experimentos/Extractor_Evidencias/scripts) | 1 | Preparación técnica de F5.3 |

La ejecución por módulo conserva argumentos y evita añadir la raíz manualmente a `sys.path`. Para comparar con rutas antiguas se conserva la verificación de las interfaces (evidencia local) en local. Las menciones de rutas de la auditoría histórica identifican la revisión original. Utilizar el índice de movimientos para ejecutarlas en el árbol actual.

#### Consolidaciones y archivo

- Las guías de técnicas, preparación OSM, candidatos, asociaciones, renderizado, Mapillary y reproducción pasan al `README.md` de su componente. Los seis registros de modelos de fase 5 usan la misma convención. La [evaluación humana](../../05_experimentos/Evaluacion_humana/README.md) enlaza recogida y anotación. [Métricas](../Metricas/README.md) reúne el análisis posterior. Los protocolos con contenido propio mantienen su texto y sus referencias.
- Se retiraron siete enlaces intermedios de fase 5 y los 48 de `scripts`. En el CSV, 14 de estos últimos se registran como traslados al cambiar también la ruta canónica. Los 34 restantes figuran como enlaces retirados. Cada destino conserva una única fuente. Para reproducir las entradas trasladadas se usa `python3 -m` desde la raíz con el nombre de módulo derivado del destino. Por ejemplo, `python3 -m fases.05_experimentos.DialogueVPR.Analisis.validate_d1071_grounding_review --help`. Los consumidores del perfil instalado mantienen su interfaz.
- [Activación de texto libre](../../04_integracion_ia/Backend/tests/test_freetext_application.py) agrupa las validaciones del directorio de autorización y del identificador de ejecución en la configuración efectiva. [Lectura de historiales](../../../tests/respuestas_historicas.py) difiere el acceso a H27 y H28 hasta el caso que los necesita. La ausencia se comunica como omisión. Un JSON inválido sigue produciendo un error.
- Tres comprobaciones de una interfaz retirada de `DialogueSessionService` se conservan en Git en `fe1946508cdaff3ef56a3461b5255226d98dc46d`, `tests/test_dialogue_adaptive_executor.py`, SHA-256 `11347a3be2529666187bc8de85de06be5de6eb144488e20839d62b043f3d15ba`. Se reprodujeron las tres en su revisión. El [ejecutor actual](../../04_integracion_ia/Backend/tests/test_dialogue_adaptive_executor.py) conserva los casos compatibles.
- [NDEV](../../05_experimentos/DialogueVPR/DQ_DEV644_NDEV_V9B_COHORT_AND_PILOT_READINESS.md) recupera dos plantillas históricas bloqueadas, cotejadas con tres copias de desarrollo. Presupuesto efectivo y casos elegibles iguales a cero. El perfil de revisión se trasladó junto a ellas. Los archivos originales de las copias de ejecución se conservaron.

#### Inventario local y espacio

`.runtime` pasó de 380.930 a 377.522 entradas visibles antes de añadir la nueva recuperación. El tamaño lógico pasó de 44.532.957.947 a 44.509.498.961 bytes. La asignación de bloques de los archivos, contando una vez cada inodo y excluyendo directorios, pasó de 44.009.500.672 a 43.979.005.952 bytes. Estas mediciones aíslan el lote de archivo. El balance con el checkpoint se recoge en el informe de cierre.

El recorrido de metadatos reutiliza el inventario de duplicados. No sigue enlaces, no inspecciona el contenido de conjuntos sellados y deja fuera un directorio sin permiso de lectura. Las cantidades siguientes son grupos de revisión por ruta, tipo y tamaño. Las cifras de copias no implican que su contenido siga siendo intercambiable.

| Clase de revisión | Entradas visibles tras el archivo | Tratamiento |
|---|---:|---|
| Ejecución o custodia | 243.331 | Incluye especiales, registros de procesos y material de acceso restringido. Conservar. |
| Cartografía identificable fuera de custodia | 122 | Contrastar con los índices de Madrid y las rutas activas. |
| Herramientas por revisar | 12.956 | Comprobar versión e invocación por manifiesto antes de extraer una fuente. |
| Evidencias posibles y registros por revisar | 5.349 y 47.338 | Mantener la separación entre desarrollo, calibración y evaluación sellada. |
| Recuperación | 230 | Conservar las cadenas y las huellas de restauración. |
| Históricos | 8.017 | Mantener resultados positivos, negativos e incidencias. |
| Temporales candidatos | 6.345 | Revisar actividad y reproducibilidad antes de retirarlos. |
| Posibles copias | 51.617 | Contrastar huella actual, permisos, enlaces duros y consumidores. |
| Obsoletos confirmados | 0 | No inferir obsolescencia de la edad o la extensión. |
| Sin clasificar | 2.217 | Revisión pendiente. |

El archivo local `.runtime/mvp-general-development/ventana-0600-1312/fuentes-simulaciones-1612.tar.xz` contiene 3.409 fuentes de las simulaciones históricas `historia-v3` e `historia-protocolo`. Ambas tenían el despacho deshabilitado y cero autorizaciones emitidas. Tras restaurar y comparar bytes y permisos se retiraron las copias extraídas. Se conservaron los perfiles, las entradas auxiliares, los informes y la simulación de referencia. Se pasó de 28.710.098 a 5.251.112 bytes lógicos, con **23.458.986 bytes de ahorro** y 30.494.720 bytes menos en bloques de archivo.

```bash
archivo=.runtime/mvp-general-development/ventana-0600-1312/fuentes-simulaciones-1612.tar.xz
printf '%s  %s\n' af2b12e47e6eef2692a9b39f92a43882516d32fa1c47bc925290b186fb38fc42 "$archivo" | sha256sum --strict -c - &&
tar -xJpf "$archivo" -C "$(mktemp -d)"
```

#### Entorno histórico de la revisión del 6 de diciembre

A las 18:51 CET del día 16 se archivó el entorno aislado de `cierre-1206-2100/regresion-cpu-limpia` tras comprobar los consumidores, montajes, procesos y unidades de Atlas. El programa histórico `probar-revision-limpia.py` requiere restaurarlo en su ubicación original para reproducir aquella revisión. Permanecen el fichero de versiones, los ensayos, los dos fallos y los informes posteriores. Ningún servicio activo dependía de él. El entorno de diciembre con archivos compartidos por enlaces físicos se conserva.

Se cotejaron 30 distribuciones, 29 entradas de versiones sin contar pip, 2.843 huellas de instalación y la totalidad de archivos por contenido y modo. Dos extracciones aisladas conservaron 4.926 archivos, cuatro enlaces y el árbol de directorios. Ambas pasaron `pip check` y la importación de pytest, Shapely, NumPy y FastAPI. El archivo local y su índice consumen 45.137.920 B de bloques de archivo, frente a los 161.533.952 B anteriores. Ahorro de 116.396.032 B y reducción de 4.928 entradas de archivo o enlace. La verificación de una restauración aislada se puede repetir con los comandos siguientes. Para usar los ejecutables históricos con rutas incrustadas, restaurar en el directorio de origen únicamente si `venv` está ausente.

```bash
base=.runtime/mvp-general-development/cierre-1206-2100/regresion-cpu-limpia
fichero="$base/venv-20261206.tar.gz"
destino=$(mktemp -d)
printf '%s  %s\n' 1eed32b8a30c5f341117ec776c4092388ab9a740c63f171390944bb5310682b4 "$fichero" | sha256sum --strict -c - &&
tar --extract --gzip --same-permissions --no-same-owner --file "$fichero" --directory "$destino" &&
"$destino/venv/bin/python" -IB -m pip check
```

#### Recuperación de las simulaciones del 12 de diciembre

El índice local de 2.940 entradas (evidencia local) identifica exclusivamente módulos Python de pruebas y scripts repetidos en cuatro ampliaciones históricas. Tres de las copias ya estaban en los archivos de recuperación. Se mantuvieron el cuarto árbol completo, las fuentes declaradas por los perfiles, las dependencias dinámicas y los ensayos de paridad. El paquete `cierre` guarda la selección de `recuperacion`. Los tres archivos de origen y el índice son necesarios para reconstruir las copias. Cada bloque conserva 980 entradas. Antes de ejecutar un ensayo histórico que use el árbol completo, recomponerlo en una ubicación privada, separada del servicio.

```bash
set -eu
umask 077
tmp=$(mktemp -d)
idx=.runtime/integracion-1612/simulaciones-1212.sha256.gz
printf '%s  %s\n' 5e6ed64758b55ab12cdd7dcc8e852256ed16c713c0048bf196af85dbf2d7dcd5 "$idx" | sha256sum --strict -c -
gzip -dc "$idx" > "$tmp/lista"
for k in objetivos consolidacion cierre
do
  grupo=$k
  if [ "$k" = cierre ]; then grupo=recuperacion; fi
  b=".runtime/mvp-general-development/$k-1212"
  sha256sum --strict -c "$b/checkpoint-$k-1212.sha256"
  awk -v pref=".runtime/mvp-general-development/$grupo-1212/atlas-exterior/" \
    'index($2,pref)==1 {print $2}' "$tmp/lista" > "$tmp/$k"
  test "$(wc -l < "$tmp/$k")" -eq 980
  tar -xzf "$b/checkpoint-$k-1212.tgz" --no-recursion --keep-old-files \
    --no-same-owner --verbatim-files-from -C "$tmp" -T "$tmp/$k"
done
(cd "$tmp" && sha256sum --strict --quiet -c lista && cut -c67- lista | xargs -r chmod 0664 --)
printf 'Recuperación verificada en %s\n' "$tmp"
```

El procedimiento se probó en un directorio vacío. Comprueba contenido y recupera el modo 0664. Se omiten propietario anterior y tiempos de acceso. El ahorro de este lote, descontado el índice, fue de 24.662.016 bytes asignados en archivos. El recuento posterior de toda la zona privada incluyó la actividad nueva y alcanzó 369.699 entradas visibles a las 19:41 CET. Persisten un directorio sin permiso de lectura y 2.218 entradas sin clasificación. No deducir de la categoría de un archivo que se puede borrar.

#### Copias factoriales del 12 y 13 de diciembre

Las tres copias de simulación tenían 692 programas idénticos por ruta y contenido, también presentes en el archivo y la copia completa de `cierre-1212`. Se mantuvieron los módulos del perfil, las configuraciones, los módulos cargados durante las pruebas, las entradas de reproducción y sus dependencias. Se preservó la copia completa de referencia.

La lista privada (evidencia local) y el paquete anterior permiten reconstruir las 2.076 rutas en un directorio nuevo. Las rutas se recomponen con sus permisos 0600. Antes de ejecutar un ensayo que necesite el árbol completo, combinar allí los originales conservados y estas copias verificadas.

```bash
set -eu
umask 077
tmp=$(mktemp -d)
idx=.runtime/integracion-1612/factorial-1312.sha256.gz
tarball=.runtime/mvp-general-development/cierre-1212/checkpoint-cierre-1212.tgz
printf '%s  %s\n' 0b9688ac66d6ee2d1465156d2c89329b382100885bdae20481f3ed394e415ce8 "$idx" abe11d45f73aa3a1cb3917e6e56e79775727145871711d20adc99107d0f88e9b "$tarball" | sha256sum --strict -c -
gzip -dc "$idx" > "$tmp/lista"
test "$(wc -l < "$tmp/lista")" -eq 692
cut -c67- "$tmp/lista" | sed 's@^@.runtime/mvp-general-development/cierre-1212/atlas-exterior/@' > "$tmp/nombres"
for k in 0600-1312 1400-1312 0030-1213
do
  d="$tmp/.runtime/mvp-general-development/ventana-$k/factorial"
  mkdir -p "$d"
  tar -xzf "$tarball" --strip-components=4 --no-recursion --keep-old-files \
    --no-same-owner --verbatim-files-from -C "$d" -T "$tmp/nombres"
  (cd "$d" && sha256sum --strict --quiet -c "$tmp/lista" && cut -c67- "$tmp/lista" | xargs -r chmod 0600 --)
done
printf 'Restauración verificada en %s\n' "$tmp"
```

El recuento de las 20:18 CET (evidencia local) pasó de 380.930 entradas visibles al inicio a 367.646, contando también las altas posteriores. Los cuatro lotes de archivo han reducido por sí solos 13.350 entradas y 190.132.224 bytes asignados en archivos, descontados los índices de recuperación de cada lote. El resto del desarrollo, los expedientes y el checkpoint incremental tienen un coste adicional. El inventario sigue registrando un directorio inaccesible y 2.218 entradas sin resolver.

#### Cachés históricas recuperables del 16 de diciembre

A las 21:12 CET se retiraron únicamente 2.412 archivos `.cpython-312.pyc` de los cinco árboles de fuentes de `dq-flex-es-` con sufijos `concise-01`, `concise-stop-01`, `spatial-validator-01`, `stop-multivisual` y `stop-multivisual-c2`. Se comprobó la inactividad y se regeneraron dos veces en destinos nuevos comparando bytes y permisos. Se conservaron las fuentes, los recibos y 368 cachés sin equivalencia demostrada. De estas, 307 difirieron al recompilar, cinco carecían de fuente y 56 diferían en los metadatos.

El balance del lote (evidencia local) descuenta el índice de regeneración. La reducción neta del lote es de 2.411 entradas y 30.236.672 bytes asignados. Los cinco lotes suman **15.761 entradas y 220.368.896 bytes** descontando sus índices. El recuento del árbol vivo incorpora además los informes, las ejecuciones y los nuevos puntos de recuperación.

Para reproducir el bytecode con CPython 3.12.3, ejecutar desde la raíz con las fuentes históricas aún en su sitio. La herramienta compila sin importar los módulos, comprueba los hashes y exige un destino nuevo.

```bash
sha256sum --strict -c .runtime/integracion-1612/SHA256SUMS
python3 -IB .runtime/integracion-1612/restaurar.py --cache-historica "$(mktemp -d)/cache"
```

#### Copias de herramientas del 24 de noviembre

Los cinco directorios históricos indicados arriba y `dq-flex-batch-development/source-ct2l-blocks` compartían 150 programas auxiliares de `scripts/`. Se mantenían otros tres ejemplares idénticos de cada uno. Se preservaron el árbol de trabajo Git registrado, el original, la base del parche, el árbol `traced` que utiliza el lanzador, el contenido de los perfiles, las dependencias de las cachés, las herramientas utilizadas por los ensayos y los registros. Para reproducir íntegramente esas seis copias antiguas, extraer antes los programas en un destino privado nuevo. El listado de miembros contiene las rutas relativas al proyecto.

```bash
set -eu
d=.runtime/integracion-1612
sha256sum --strict -c "$d/SHA256SUMS"
tar -xzpf "$d/programas-dq-2411.tar.gz" -C "$(mktemp -d)" --no-same-owner
```

El archivo local (evidencia local) de 900 programas se verificó en dos destinos antes de retirar los archivos extraídos. Ahorro de 899 entradas y 5.664.768 bytes asignados, descontando el paquete. Los seis lotes en conjunto redujeron **16.660 entradas y 226.033.664 bytes** sin contar los informes añadidos. El recuento visible de las 22:22 CET (evidencia local) registra 364.378 entradas frente a 380.930 al inicio, incluidos los cambios de actividad. Persiste una ruta inaccesible. La etiqueta de copia por cotejar en las 46.298 restantes exige comprobar su uso individual.

#### Archivo de herramientas del 18 de diciembre

El índice local de 222 copias (evidencia local) identifica la ruta, huella, modo, fecha en nanosegundos, tamaño y asignación original. El acta de restauración (evidencia local) registra dos verificaciones y un ahorro de 1.417.216 bytes asignados tras descontar el paquete, sin contar informes. El archivo conserva seis copias de 37 herramientas de noviembre. Se preservaron tres árboles de referencia, las dependencias identificadas y los expedientes de sesiones. Con las 900 y las 132 copias de los dos archivos anteriores hay 1.254 programas archivados en los tres lotes. Comprobar siempre en una carpeta vacía.

```bash
set -eu
archivo=.runtime/cierre-1812/herramientas-2411.tar.gz
printf '%s  %s\n' 5dc807ba9391a544ecc8eac210f12b8aa7a88b372de9c9041e6e535091a897eb "$archivo" | sha256sum --strict -c -
tar -xzpf "$archivo" -C "$(mktemp -d)" --no-same-owner
```

#### Comprobación del candidato de desarrollo del 18 de diciembre

El [primer respaldo del día](../../../docs/EXPERIMENTS.md#pruebas-complementarias-del-candidato-del-18-de-diciembre) reproduce 2.286 entradas locales a partir de la base del 15 y del ajuste del 18. El restaurador (evidencia local) comprueba las huellas y retira del destino temporal los directorios vacíos que dejó el cambio de ubicación. No modifica la base. El código publicado y la copia de trabajo tienen distinto alcance por la configuración local excluida y los ajustes de privacidad. Conservar las evidencias de las sesiones y las actas de custodia por separado.

```bash
set -eu
d=.runtime/cierre-1812
sha256sum --strict -c "$d/SHA256SUMS"
python3 -IB "$d/restaurar.py" "$(mktemp -d)/fuentes"
```

#### Recuperación de los cambios posteriores a la reorganización

La capa incremental (evidencia local) requiere la cadena local anterior. Verifica los miembros de la base, los cambios y las 530 rutas de origen retiradas desde el corte anterior. Restaura las fuentes propias en un directorio nuevo. Los activos del despliegue y los expedientes sujetos a custodia tienen su propia procedencia.

```bash
set -eu
d=.runtime/integracion-1612
sha256sum --strict -c "$d/SHA256SUMS"
python3 -IB "$d/restaurar.py" "$(mktemp -d)/fuentes"
```

#### Repetir el conteo local

Desde la raíz, ejecutar `python3 -IB fases/06_analisis_documentacion/Reproducibilidad/inventariar_runtime.py`. El [inventario](inventariar_runtime.py) cuenta entradas, tamaño aparente y bloques por inodo. En PGX, añadir `--cotejar-duplicados` para consultar el índice de software del día 15 después de verificar su SHA-256. En una instalación sin ese índice, el conteo ordinario sigue disponible y la clasificación de posibles copias cambia. El programa solo devuelve agregados, códigos de error y una huella de metadatos. Un cambio de tamaño o una coincidencia por nombre carecen de valor probatorio sobre el contenido.

[Pruebas del inventario](tests/test_inventariar_runtime.py) para enlaces, tuberías, duplicados por inodo, integridad del índice y parada durante StageLease. El conteo histórico de la tabla precede a la incorporación de los siete archivos del punto de recuperación. Para el balance neto consultar el informe local (evidencia local).

#### Instalación y regresión dirigida

Desde la raíz de una copia con Git, Python 3.12 y las ruedas ya disponibles localmente, usar el [bloqueo de 44 paquetes](cpu.lock.txt) y la [selección de casos](regresion_cpu.txt). El comando desactiva CUDA y la descarga de modelos. Los programas históricos que dependen de operaciones de PGX o temporales de otra instalación quedan fuera de esta selección.

```bash
set -eu
umask 077
d=fases/06_analisis_documentacion/Reproducibilidad
t=$(mktemp -d /tmp/tfg.XXXXXXXX)
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
uv venv --offline --no-project --python /usr/bin/python3 "$t/env"
uv pip install --offline --only-binary=:all: --python "$t/env/bin/python" -r "$d/cpu.lock.txt"
uv pip check --python "$t/env/bin/python"
export PATH="$t/env/bin:$PATH"
python -IB "$d/verificar_estructura.py"
python -B -m pytest -q -p no:cacheprovider --tb=short -rs --basetemp="$t/pt" @"$d/regresion_cpu.txt"
```

Reservar una ruta corta, vacía y exclusiva para `--basetemp`. Pytest vacía el destino al iniciar la sesión. En la restauración del día 16 una ruta larga hizo fallar la conexión de cinco pruebas por el límite de direcciones AF_UNIX en Linux. Repetir los casos con la ruta corta conservó la misma fuente y los mismos contratos de transporte.

[Resultados y alcance](../../../docs/EXPERIMENTS.md#redistribución-física-y-reanudación-de-e0) · [Condiciones de cierre](../../../docs/TFG_COMPLETION_ROADMAP.md#organización-física-obligatoria-por-fase-y-componente). Las pruebas de software y el ensayo de las ocho configuraciones con respuestas locales son independientes de las acreditaciones físicas.

#### Comprobación independiente de las pruebas trasladadas

La lista de CPU incluye el [paquete de asociaciones](../../03_catalogo/Asociaciones/tests/test_materialize_f3_bundle.py), el [diálogo por fases](../../04_integracion_ia/DialogueVPR/tests/test_dialogue_phased_runtime.py), la reserva de espacio y la validación del plan de traducción. La primera prueba consulta el commit de Git. La [comprobación de la selección de dispositivo en H27](../../05_experimentos/DialogueVPR/tests/test_dq_q1_h27_direct.py) requiere además PyTorch y Transformers. Sustituye la carga de pesos y el acceso a CUDA por dobles de prueba.

Los casos de CT2L usan las 253 identidades del [catálogo sintético](../../../tests/catalogo_sintetico.py) al validar contratos de orden, empates y reanudación. La prueba de H26 sigue necesitando los identificadores originales y la huella de su estado. Las pruebas de comparación de tres variantes comparten un [lector del calendario congelado](../../conftest.py). El calendario y el esquema ausentes dejan sus casos marcados como omitidos. Los insumos presentes con huella incompatible producen un fallo.

Para repetir los casos de FreeText V9 hace falta el objeto Git `f0666a0aa645c42d744a74d245a60402c4c5ea16:src/tfg_phase0/dialogue_freetext_v1.py`. El [lector histórico](../../../tests/freetext_historico.py) valida su SHA-256 antes de importarlo. En un checkout con ese historial, usar el entorno de CPU anterior y ejecutar el grupo desde la raíz. En la exportación temporal se facilitó el mismo objeto al lector en `tests/fixtures/freetext-v9b.py`, fuera de las fuentes del proyecto.

```bash
dq=fases/05_experimentos/DialogueVPR
ev=fases/05_experimentos/Evaluacion_factorial/tests
python -B -m pytest -q -p no:cacheprovider --tb=short -rs \
  "$dq"/tests/test_dq_dev{629_visual_runtime,643_v9b,652_v9c,653_v9d}.py \
  "$dq/Archivo/tests/test_dq_dev648_functional_loop.py" \
  "$ev/test_h26_h37_reference_access.py" \
  "$ev/test_three_variants_geographic_evaluation.py" \
  fases/06_analisis_documentacion/Metricas/tests/test_three_variants_sidecar_evaluator.py \
  fases/04_integracion_ia/CT2L/tests/test_ct2l_supervisor_v3.py
```

Los resultados de este grupo se solapan con la selección de CPU. La colección global incluye pruebas históricas ligadas a una infraestructura ausente. El diagnóstico de colección (evidencia local) identifica los 25 módulos que requieren revisión sin simular resultados ajenos ni desactivar su descubrimiento.

#### Reconstrucción privada del corte

Los dos procedimientos locales siguientes reconstruyen las fuentes en directorios nuevos. Ejecutarlos solo con las cadenas originales de PGX y sus índices de integridad. No restauran sesiones ni sobrescriben el repositorio. La copia de fuentes excluye secretos, pesos, conjuntos reservados, la memoria y datos de ejecución.

```bash
set -eu
d=.runtime/reorganizacion-1612
t=$(mktemp -d)
sha256sum --strict --quiet -c .runtime/atlas-1153-1612/FUENTES.sha256
sha256sum --strict --quiet -c "$d/SHA256SUMS"
python3 -IB .runtime/atlas-1153-1612/restaurar.py "$t/antes"
python3 -IB - "$d" "$t/despues" <<'PY'
from pathlib import Path
import runpy
import sys
restore = runpy.run_path(".runtime/atlas-1153-1612/restaurar.py")["restore"]
restore(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).absolute())
PY
git -C "$t/despues" init -q
python3 -IB "$t/despues/fases/06_analisis_documentacion/Reproducibilidad/verificar_estructura.py"
```

Para cotejar un único archivo, usar su fila del CSV y comparar el contenido y modo de las dos restauraciones. El identificador de un enlace incluye el prefijo binario `link\0` y el destino relativo. La reversión de la sesión protegida tiene su [propio procedimiento](../../../docs/PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro).

## 9. Entradas y salidas

El [inventario de propiedad](rutas.csv) relaciona cada origen con su acción y su destino. El [verificador](verificar_estructura.py) comprueba archivos, enlaces directos y entradas de regresión.

## 10. Integración

### Copias públicas previas a la campaña

Cada fila añade un cambio al [respaldo de desarrollo](https://github.com/gaxur/TFG-geolocalizacion-textual/tree/backup/2026-12-16-pre-campana). Para reconstruir un estado anterior se puede usar directamente el commit correspondiente. Esta serie conserva las modificaciones publicables mientras sigue abierta la acreditación de la campaña. Se verificaron los árboles de Git recibidos y se mantuvo la rama principal sin cambios.

| Orden | Commit verificado | Cambio principal |
|---:|---|---|
| 1 | [`f8d474e2c`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/f8d474e2c68b69b3fc7231255b9dc6b9f340768e) | Conservar fases, automatización y pruebas del TFG antes de campaña |
| 2 | [`d509fdb2d`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d509fdb2d63b329ae274a7c8dd81b0a2632ee192) | Conciliar E0 en Atlas y contrastar la reutilización factorial |
| 3 | [`f621c7692`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/f621c76922b707d4d47e3f502907df5d7d39efe9) | Documentar el cierre de E0 y validar el traspaso de las ocho variantes |
| 4 | [`42a4a91c0`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/42a4a91c0e6deda957cf0b1f2d7d36f4a16baca5) | Verificar el refinamiento de OSM y preparar el lote visual protegido |
| 5 | [`3168569e3`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/3168569e31de902d57a4db08fb9737659f68616c) | Ubicar otras 29 herramientas de evaluación en los componentes de la fase 5 |
| 6 | [`ff5bd33f9`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/ff5bd33f993cfd5930b4d3bd904c68bed6b6f2c0) | Validar el cierre sin afirmaciones visuales y aislar la cartografía literal |
| 7 | [`8d0039309`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/8d003930992a45e786189ef77864670faeb3ad70) | Integrar el catálogo visual y reanudar las solicitudes pendientes sin repetir el diálogo |
| 8 | [`271ec3592`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/271ec3592dc2da23df439a9825e69d5d2eb9207d) | Unificar arranque protegido, trasladar 112 pruebas y simplificar la hoja de ruta |
| 9 | [`19cda89d0`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/19cda89d04d7abce2d919565e38c2edea6c86a09) | Comprobar la falta de cobertura visual y reproducir los costes por variante |
| 10 | [`b389c86ad`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/b389c86add365f523d4d5d637bcbfda2b0c9fa27) | Recuperar el lote visual de desarrollo y trasladar 110 programas a sus componentes |
| 11 | [`ed13d73d7`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/ed13d73d7b90dcebb17c8fa16bae7f7a0f93ddd2) | Integrar el cierre visual E3, abrir el bloque literal y mover programas y configuraciones |
| 12 | [`beafccdd7`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/beafccdd79d22fbbcbc5be5743b0a2ec76d6cac2) | Vincular cada sesión factorial a su permiso y documentar la limpieza de DialogueVPR |
| 13 | [`063fd236f`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/063fd236ffddc7566db25a1b9638b41d4e20deed) | Reorganizar herramientas de Madrid y experimentos históricos, retirar enlaces redundantes |
| 14 | [`294257403`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/29425740335e2c2c3993d3c32bb7d30ca95c594f) | Conciliar recibos de las cuatro variantes de diálogo, reabrir recuentos y recuperar plantillas |
| 15 | [`d9054a9b2`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d9054a9b2a6bd7332d88bdd9165ba8488a26012d) | Acreditar E0 y DQ17, conciliar los rechazos estructurales y recuperar el bloque factorial |
| 16 | [`ae697ef9a`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/ae697ef9a9259c80aa9ea97877abee31189b2760) | Primer intercambio hasta E1, revisión del veto de Q2, cartografía y métricas en sus fases |
| 17 | [`a00c096f8`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/a00c096f8a56896c55152f046d90c54788f8e367) | Recuperación de Q1, veto en Q2, relevo del VLM y 24 traslados |
| 18 | [`8cbc2a28a`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/8cbc2a28a29b5cb3932201cffc0fbaa4f76df979) | Conciliación de las dos entregas de Q1, veto de telemetría de Q2 y trece pruebas por componente |
| 19 | [`d1ed0613e`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/d1ed0613e7407f767a216b79d5503a8451db3d17) | Parada entre variantes, órdenes por ronda y traslado de dieciocho programas |
| 20 | [`7fba09f04`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/7fba09f04028b84c3db77eda3746294dc5072078) | Permiso del prefijo, pausa del controlador y 38 traslados por componente |
| 21 | [`28b0023d2`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/28b0023d25255404ec5c5ad9facf8cfa0069c79d) | Inventario de Qwen, sincronización del cierre CUDA y traslado de 28 módulos |
| 22 | [`09685e26e`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/09685e26ec6097d755b2ef3da1823f132cd45075) | V05 protegida hasta E3 y Top-10 y doce módulos de pruebas |
| 23 | [`df538a562`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/df538a562c877a55479cb51cb367145fba52721b) | Contraste de Terra Low, V01 y V02, decodificador visual y 43 pruebas |
| 24 | [`324976324`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/324976324ed69ea8151e665484e432231bba56d7) | Espera del operador visual y diez metadatos de lectura en el supervisor |
| 25 | [`5177ee647`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/5177ee647b5fc644789910c3928df33acd92a1af) | Traslado de 53 configuraciones, programas y pruebas a las fases 2 a 5 |
| 26 | [`b85279d6d`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/b85279d6d3465c1f7d049861d09eb46f98f30bad) | 35 dependencias históricas y costes de V01, V02 y V05 en PGX |
| 27 | [`8527a5887`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/8527a58870e9b0efc5ecf9f1582e3330b3570cd6) | V06 con OSM y dieciséis entradas de prueba en sus componentes |
| 28 | [`82010fb08`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/82010fb08785dfb89b3b44488ffda4fa9221e37d) | Plazo del lote antes de StageLease y V03 con cuatro vistas |

Los paquetes locales de intervención, credenciales, sesiones, fotografías, datos bajo custodia, pesos, entornos, cachés y resultados voluminosos quedan fuera de estas copias. La restauración del [incremento local](#recuperación-de-los-cambios-posteriores-a-la-reorganización) conserva el estado de trabajo por separado. La revisión que se use para la evaluación se fijará tras acreditar el recorrido y cerrar las referencias científicas.

### Revisión del respaldo frente a la solicitud histórica

El 17 de diciembre se comparó el [respaldo 09685e2](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/09685e26ec6097d755b2ef3da1823f132cd45075) con `main` en `76a29c0`. La [solicitud histórica número 1](https://github.com/gaxur/TFG-geolocalizacion-textual/pull/1) se cerró sin fusión. Su revisión `fa87300` sobre `aad227e` no es ancestro directo del respaldo. Una integración de entrega tendrá un conjunto de cambios diferente.

| Objeto de revisión | Resultado |
|---|---|
| 52 rutas de la solicitud cartográfica | 22 coincidían por contenido y modo con `main`. En el respaldo se localizaron 48, de ellas 11 trasladadas. Doce conservan los mismos bytes y modo, y 36 evolucionaron. |
| Cuatro nombres ausentes | Consultar la [guía del backend](../../04_integracion_ia/Backend/README.md), la [guía del frontend](../../04_integracion_ia/Frontend/README.md) con el valor por defecto de la API y la [cartografía de MapLibre](../../04_integracion_ia/Frontend/MVP_CARTOGRAFIA_PATRIMONIO.md). El antiguo `frontend/.env.example` solo indicaba ese valor. |
| [Inventario posterior de 272 entradas](AUDITORIA_PR1_272.csv) | 167 se localizan en la misma ruta, 46 mediante el registro de movimientos y cuatro mediante su ruta anterior. Otras 52 corresponden a documentos históricos sin archivo autónomo en esa ruta. Las tres bajas de herramientas de Commons siguen ausentes. Estos recuentos describen rutas, sin suponer equivalencia de contenido. |
| Árbol de entrega posible | 2.312 entradas en el respaldo y 2.394 en `main`. Las cinco capturas son traslados exactos. El único cambio bajo `data` afecta a su guía. Sin diferencias en la memoria, `BASELINE.md`, `external` o las dependencias de terceros. |

La [instalación aislada](../../../docs/EXPERIMENTS.md#regresión-del-respaldo-y-contraste-de-la-solicitud-cartográfica) ejercitó el cliente y el mapa. El contraste global de espacios con `git diff --check 76a29c0 09685e2` señala siete líneas vacías finales y 32 líneas de contexto de parches. Mantener el espacio de formato de los parches. Conservar las huellas de los programas desplegados hasta recalificar sus consumidores. Antes de integrar, volver a comprobar la selección final, licencias, referencias históricas, exclusiones y la ejecución desde el commit propuesto. Este cotejo no abre ni fusiona solicitudes.

**Cambios entre `09685e2` y `82010fb`.** Las dos revisiones conservan 2.312 rutas. Se cotejaron las 427 rutas con cambios de nombre, modo o contenido. Dentro de las 52 de la solicitud cartográfica solo se actualizaron las guías general y de MVP y el registro de decisiones. Las tres ya diferían de la solicitud histórica. Las cifras de correspondencia se mantienen. Del inventario de 272 entradas, diez pasaron de su ruta directa a un componente. Quedan 157 directas, 56 por traslado, cuatro por relación anterior, 52 documentos históricos y tres bajas. Se conservaron el frontend, los datos, las dependencias externas, la memoria y `BASELINE.md` entre estos dos cortes.

**Tras las cinco pruebas del 17 de diciembre.** Se cotejaron las 272 entradas con el índice de rutas actualizado. Ahora 156 se encuentran en su ruta directa, 57 mediante traslado y cuatro por relación anterior. Se conservan 52 referencias documentales históricas y tres bajas. Los cinco módulos trasladados coinciden por contenido y modo con los de `1b70247`. En el conjunto de pruebas de la solicitud, `test_factorial_execution.py` pasa a Evaluación factorial. El cotejo de rutas no sustituye la regresión del candidato definitivo.

### Cierre de la reorganización y candidato de integración

**18 de diciembre.** Se cierra la reorganización con seis fases, 29 guías de 21 apartados, 1.063 traslados y 690 rutas generales locales. En la copia pública hay 689 por exclusión de una configuración de sesión. Se conserva la separación entre la implementación de la fase 4 y los experimentos de la fase 5. No se autorizó una migración del despliegue. Los 29 archivos de la proyección de CT2L coinciden por SHA-256 con el inventario y los 29 enlaces de lectura del supervisor coinciden por origen y destino. El contenedor de 8080 conserva sus cinco montajes de solo lectura.

El directorio inaccesible se localizó bajo la salida de rasterización de Carto del 28 de noviembre. Pertenece a `root`, modo 0700, con el prefijo del [directorio temporal del generador](../../../scripts/render_f4_osm_images.py). El resultado de Centro identifica otro directorio y 1.120 imágenes. El archivo de resultado de Retiro está vacío y el monitor registró recuperación de memoria sin presupuesto. Estos hechos no identifican el contenido del temporal. No figura por nombre en los dos índices, el perfil o las seis unidades consultadas. Conservarlo junto con las copias de procedencia incierta. No se justifica otra retirada. Mantener los [archivos recuperables](#archivo-de-herramientas-del-18-de-diciembre) y sus índices.

En [`f4772d5`](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/f4772d5dc111fd8191f4aceaae1a082d7ac64c5a), el inventario de 272 entradas queda en 155 rutas directas, 58 traslados, cuatro relaciones anteriores, 52 referencias documentales históricas y tres bajas. Para las 52 de PR 1 permanecen 12 coincidencias exactas, 36 evolucionadas y cuatro nombres ausentes explicados arriba. Las dos muestras OSM de pruebas y las cinco capturas son traslados idénticos. Se mantienen los 32 espacios de contexto de parches y siete avisos de línea final ya registrados. La [comprobación en copia](../../../docs/EXPERIMENTS.md#preparación-del-candidato-de-integración-del-18-de-diciembre) deja preparado un candidato de desarrollo. La solicitud histórica sigue cerrada y sin fusionar.

### Artefactos y secuencia de PR 1

- Conservar localmente los tres `source.osm`, índices regionales,
  manifests de identidad, geometrías, rasters, embeddings, JPEG
  Mapillary, rankings y hashes de E0–E3, intentos fallidos,
  snapshots de API, SSE y Chromium, y recibos de recursos.
- Mantener fuera de GitHub pesos y binarios de modelos, datasets,
  corpus y metadatos de custodia, H38–H61, GT, fotos y coordenadas
  de testigos, secretos y `.env`, logs y recibos privados, sockets,
  venvs, ruedas, cachés, galerías, PMTiles grandes y árboles
  `.runtime/` y `runtime/` de ejecución. Publicar manifests,
  huellas y fixtures sanitizados que sean necesarios y tengan
  licencia y procedencia revisadas.
- Tras el cierre funcional y la reorganización autorizada, proteger
  cada delta con inventario y copia local privada. Revisar y
  actualizar la referencia remota con autorización. Partir de la
  cabeza de `origin/main` verificada en ese momento, en una rama de
  integración y un árbol aislado. Incorporar por componentes
  los dos deltas locales y el código propio imprescindible del
  runtime nativo. Resolver solapamientos con las pruebas que fijan
  el comportamiento de cada consumidor.
- Preparar PR 1 con el sistema reproducible, documentación de
  seis fases, regresión offline, alcance de perfiles CUDA, auditoría
  de archivos staged, custodia y calibración requeridas. La apertura
  de PR 1 requiere autorización del titular. Congelar el commit y
  los artefactos para las 400 ejecuciones solo después de ese paso.
  PR 2 recogerá el análisis, las tablas y gráficas tras la campaña.

Esta inspección usó referencias y estados de solo lectura. Los cambios
locales se conservan, incluido el checkout PGX y la memoria LaTeX.

## 11. Configuración

Usar los perfiles de la revisión elegida. Los permisos, el estado de sesión y los límites de una ventana operativa caducan por separado.

## 12. Dependencias

Para la regresión local usar el [bloqueo de versiones](cpu.lock.txt) y la [selección de pruebas](regresion_cpu.txt). Los modelos, recursos privados y utilidades de terceros siguen fuera de la copia pública.

## 13. Dispositivo y justificación

Comprobar el inventario y los enlaces en CPU. Programar las pruebas de mayor consumo fuera de sesiones con reserva activa y revisar PSI antes de comenzar.

## 14. Optimizaciones

Recuperar a partir de una base verificada y aplicar solo los incrementos posteriores. Comprimir un lote retirado exige confirmar la restauración y sus permisos antes de liberar las copias sueltas.

## 15. Problemas encontrados

La consulta de resultados históricos conserva referencias a montajes o entornos de otras fechas. Restaurar los archivos de código no recrea todos los servicios correspondientes.

## 16. Soluciones

### Transición cartográfica y reversión

1. Cotejar ambos [índices](../../03_catalogo/README.md) y el mapa de correspondencias (evidencia local). Hay 11 archivos materializados en fase 2 y 1.697 en fase 3. Se reutilizan las capas idénticas montadas en `data/processed/map-assets`. El PBF sigue en `data/raw/osm/f4_sources/madrid-geofabrik-20261014/source.osm.pbf`. Los testigos de preparación Mapillary y revisiones anteriores mantienen su procedencia y sus restricciones.
2. La comparación offline (evidencia local) reconstruye las referencias en una copia temporal del perfil. Comprueba los dos cargadores, la matriz y el linaje sin activar la copia. El informe de multipolígonos se reconstruyó desde las geometrías de ambas regiones. El 13 de diciembre se obtuvo un cotejo independiente actual del informe y las capas. Desde los dos XML sellados se reprodujeron los 11.275 registros byte a byte con Osmium en aislamiento. Un verificador independiente confirmó correspondencia de bytes, estructura, identidades y recuentos en destino y rechazó un recuento alterado. La huella reproducida del informe es `883cf9f7112def6be02c41375e2ee4a06f40ad2c0ecc025066177e0944385404`. Esta evidencia fecha el cotejo actual. No reconstruye la fecha o firma histórica. El control geométrico estricto detectó 12 coincidencias de superficie entre identidades distintas. La comparación literal con los nodos XML no coincidió en 496 registros. Ambas observaciones se conservan al reproducir las fuentes. No deduplicar ni alterar la geometría.
3. Mantener el perfil y las sumas de preparación, los PNG relativos a cada manifiesto y las rutas usadas por Atlas. El alias de Centro bajo `carto-retiro-resume` se resuelve al árbol físico para la comparación. Los 44 vínculos a los parques impiden retirar esas geometrías. Mantener también las capas web de Retiro Este, fuera del universo de recuperación.
4. Para promover, el emisor y el custodio deben revisar un perfil sucesor y recalificar orígenes, montajes de solo lectura, inventario de contenedores, Compose, política de rutas, supervisión y permisos. Se contrastaron 21 rutas, ambos cargadores, las 1.671 geometrías, orden, matriz y linaje y se sirvieron diez recursos en Nginx aislado con la imagen del servicio. Se cotejaron 12 intervalos válidos y cuatro fuera de rango. El ensayo con backend y proxy (evidencia local) reprodujo el cambio y el retorno en tres arranques independientes. Faltan la aplicación al ejecutor protegido y el cambio de selección bajo control del despliegue. V04 y R3 conservan sus vínculos actuales.
5. Hoy la reversión de los destinos locales consiste en verificar los orígenes, retirar de uso la selección offline y aislar únicamente las dos nuevas carpetas. Ante una futura promoción fallida, detener nuevos despachos, conciliar los ya iniciados, restablecer perfil y montajes originales bajo procedimiento autorizado y verificar de nuevo catálogo, lectura de capas y salud de 8080.

## 17. Experimentos

### Consolidación del 16 de diciembre

**Retirada efectiva durante la sesión de Centro.** La relación de procedencia (evidencia local) fija las huellas previas y el commit `76a29c0`. La restauración del árbol incorpora los destinos. Para recuperar un original versionado por separado, extraer la ruta histórica con `git show 76a29c0:ruta` en un directorio nuevo y cotejar su huella.

| Cambio | Salvaguarda y comprobación |
|---|---|
| Cuatro utilidades de DQ4, DQ6 y DQ36 y cuatro configuraciones pasaron de `scripts/` y `config/` al [archivo de DialogueVPR](../../05_experimentos/DialogueVPR/Archivo/). | Se conservaron los ocho contenidos. Los permisos históricos de borrado son antecedentes. No ejecutar Docker ni BuildKit para reproducir una auditoría. |
| Se retiraron los cuatro tests históricos de DQ4–7. | [Pruebas agrupadas](../../05_experimentos/DialogueVPR/tests/test_dq_pilot_archived_storage.py) de rechazo de autorizaciones y actas verificables. Las comprobaciones DQ5 y DQ7 dependían de resultados de otra instalación y de permisos temporales ausentes. Las pruebas condicionales de DQ6 y [DQ36](../../05_experimentos/DialogueVPR/tests/test_dq_pilot36_reclaim_proposal.py) requieren sus fuentes originales. Se indican como omitidas si faltan. |
| Los dos `smoke_mvp*_http.py` de MVP1 y MVP3 se consolidaron en [verificar_http.py](../../04_integracion_ia/Backend/verificar_http.py). | Se actualizaron ambas entradas de pila. [Contratos del cliente de pruebas](../../04_integracion_ia/Backend/tests/test_api_mvp1.py) para la API y el frontal, incluido el caso de una sola fila. |
| Se retiraron los dos enlaces de compatibilidad de research (evidencia local) a `dialogue_question_formulation_v1.py` y `dialoguevpr_visual_iterative_v6.py`. | Se conservaron las fuentes de fase 5. Las pruebas importan los módulos de destino y usan casos propios sin depender de un temporal histórico. |
| Archivo de preparación (evidencia local) de 12 archivos de cuatro perfiles cartográficos intermedios y siete artefactos de comprobación del frontend. Retiradas 1.221 fuentes extraídas y cuatro paquetes duplicados, incluidas las 307 copias idénticas a la revisión instalada (evidencia local). | Recuperación ensayada (evidencia local). 26.399.900 bytes de partida, 459.948 de archivo y 180.589 de índices. Ahorro lógico de 25.759.363 bytes en ese conjunto. Quedan intactos los montajes, los activos de la ampliación, los manifiestos y los paquetes sellados para la recuperación. |

El archivo local `archivo-preparacion-1612.tar.xz` permanece en el directorio de ampliación. Para comprobar la reversibilidad sin reinstalar, usar `python3 -B .runtime/atlas-1246-1612/compactar.py --ensayar` desde la raíz con CUDA invisible y StageLease libre. La opción `--recuperar DESTINO_NUEVO` reconstruye en otro directorio. La [verificación del catálogo](../../03_catalogo/README.md#galería-activa-de-centro-y-retiro) cubre el supervisor. Siguen pendientes los consumidores restantes y la selección de archivos para PR 1.

**Después de activar v11.** Se agruparon once archivos auxiliares de la actualización (evidencia local) y se comprobó su contenido tras archivarlos. La copia intermedia de fuentes se pudo regenerar byte por byte desde el paquete conservado. El lote pasó de 376.119 a 5.616 bytes, una reducción neta de 370.503 bytes sobre esos archivos. Se conservaron el procedimiento de retirada y las evidencias del perfil activo. Se unificó la preparación duplicada de dos pruebas de permisos. La restauración (evidencia local) comprende 2.328 rutas, tres más por los módulos de composición, actualización y cotejo exterior en la fase 4. Permanecen las seis fases y las once guías. El control documental (evidencia local) cubre los 82 Markdown regulares y nueve bloques Mermaid. La limpieza restante requiere preservar consumidores de código y evidencias de las entregas operativas.

**Después de promover Atlas.** Se retiraron 12 archivos temporales propios (evidencia local) que ocupaban 30.479.647 bytes. Incluían el paquete intermedio sin instalar, dos manifiestos duplicados, borradores y una traza de diagnóstico. Se preservaron el archivo promovido, su manifiesto, el procedimiento de restauración y las fuentes de datos todavía vinculadas al inventario. La validación posterior de la galería instalada (evidencia local) no autoriza a eliminar los orígenes usados por las versiones anteriores.

Se partió de la clasificación anterior (evidencia local) y de su restauración comprobada. El cambio de rutas (evidencia local) deja **2.325 rutas propias frente a 2.331** en el mismo perímetro. Se mantienen las seis fases y las once guías de 21 apartados. Hay 58 enlaces simbólicos frente a 60 y 82 Markdown frente a 84. Los documentos históricos de decisiones, resultados y actas conservan las denominaciones originales.

| Zona | Antes | Después | Cambio comprobable |
|---|---:|---:|---|
| `scripts` | 809 | 803 | Cuatro programas de DQ19 y DQ23 al archivo. Retirada de dos simuladores y traslado del análisis de complementariedad. El productor de revisiones queda separado de la pasarela activa. |
| `config` | 140 | 136 | Cuatro configuraciones históricas de DQ2, DQ13, DQ26 y DQ28 al [archivo de DialogueVPR](../../05_experimentos/DialogueVPR/Archivo/). |
| `src` | 234 | 233 | Integración del módulo posterior a V5 con su [programa de análisis](../../05_experimentos/Verificador_OSM/Analisis/build_post_v5_complementarity_audit.py). Se reprodujeron los cuatro resultados previos byte a byte. |
| `tests` | 485 | 484 | Pruebas de transacción e integración de DQ22 reunidas. Las pruebas DQ19 se preparan en directorios temporales propios. |
| `research` | 86 | 84 | Retirados dos enlaces de compatibilidad. Las pruebas importan directamente los módulos de fase 5. |
| `docs` | 42 | 40 | Integración de los [contratos iniciales](../../04_integracion_ia/Modulos_comunes/README.md#contratos-de-la-fase-0) y del [diseño histórico](../../04_integracion_ia/PHASE4_CLOSURE.md#diseño-histórico-del-diálogo-y-la-reserva) en sus guías de destino. |
| `fases` | 215 | 225 | Ocho traslados al archivo, un análisis consolidado y una comprobación acotada del observador. |

Se retiraron `simulate_dq_pilot12_iterative_cpu.py` y `simulate_dq_pilot22_rejected_resident_cpu.py`. Los controles de terminación, aceptación y rechazo permanecen en pruebas. La dependencia rota de DQ19 respecto de un directorio temporal de otro proceso causaba cinco fallos (evidencia local). Se recuperó la prueba de preparación, validación, simulación y rechazo por alteración (resultado (evidencia local)).

Se sustituyeron 140 enlaces a un directorio temporal desaparecido por nombres de archivo y la [revisión exacta del historial](../../05_experimentos/DialogueVPR/README.md#registro-de-documentos-del-worktree-operativo). Las once referencias al árbol de MapLibre identifican la revisión original y el enlace local correspondiente. Se verificaron los nueve contenidos históricos antes de cambiar las rutas.

La transición de [Madrid](../../03_catalogo/README.md#galería-activa-de-centro-y-retiro) ya se ha comprobado en la entrega extraída. Eliminar los orígenes aún montados impediría la reversión. Quedan la recalificación del sistema y la revisión de inclusión, dependencias, licencias y exclusiones antes de PR 1. Los paquetes y copias de recuperación permanecen fuera de Git.

### Calificación CT2L y candidatos offline

| Activo | Custodia o estado para integración |
|---|---|
| Perfil CT2L independiente GB10 FP32, cuBLAS TF32 permitido | Calificado para E3. Conserva checkpoint original, alcance SHA-256, recibos, código sellado y guardas. Integración y dispositivos definitivos quedan para el cierre del bloque B. Perfil e inventario de huellas (evidencia local). |
| Evidencia CT2L | Conservar el cotejo de 1.671 IDs, vectores observados de 768 componentes, rankings completos, distribuciones, monitor, traza, preflight, postflight y StageLease. El original del embedding histórico sigue ausente. Comparación íntegra (evidencia local). |
| Admisión Qwen por proposiciones | Implementación y pruebas de la cobertura actual. Mantener el recibo E0–E3 en custodia local y calificar cobertura del contexto activo antes de activar la puerta compartida. [Comparador](../../../src/tfg_phase0/dialogue_propositions.py) · Recibo offline (evidencia local). |
| DQ-Pilot v2/v4/v5 | Candidato offline común para los dos montajes. Conservar configuración, auditador y diffs privados. La robustez queda para calibración. [Configuración](../../../config/dq_prompt_configuration_candidate.json) · Cotejo (evidencia local). |
| VLM conjunto y F5.3 condicionado v2 | Preservar el cotejo offline del VLM, los 16 veredictos y el análisis de H33. Conservar F5.3 determinista y su selector híbrido. La calificación real del VLM sucede después de DialogueVPR. [Evidencia](../../05_experimentos/CT2L/README.md#docs-ct2l_independent_qualification-vlm-independiente-y-refinamiento). |

## 18. Resultados positivos y negativos

El balance actual figura en el apartado 8. Para interpretar los recuentos anteriores usar la fecha, la revisión y las exclusiones de cada corte.

### Revisión del 15 de diciembre

**Ventana hasta las 23:30 CET.** El inventario de fuentes cubre 2.331 rutas, 60 enlaces y seis fases. Quedan fuera LaTeX, terceros, activos privados y datos de ejecución. La clasificación (evidencia local) separa evidencias históricas, referencias explícitas, carga dinámica y cambios. Se revisó el alcance de las fases y se comprobaron once guías de componente con sus 21 apartados. La comprobación documental (evidencia local) no detectó Markdown idénticos entre los 84 documentos regulares ni cambios en los nueve bloques Mermaid. Se comprobaron destinos internos y las anclas de los enlaces incorporados. No se verificó la disponibilidad de todos los enlaces externos.

| Zona | Rutas | Tratamiento |
|---|---:|---|
| `src` | 234 | Mantener los módulos de los perfiles, incluidos carga diferida y orden de imports. |
| `tests` | 485 | Sin grupos de pruebas con cuerpo idéntico en el análisis. Sustituidas dos comprobaciones antiguas del PBF por tres con el lector real. |
| `scripts` | 809 | Incluye 48 enlaces. Conservar los comandos que forman parte de recetas, manifiestos y montajes. |
| `research` | 86 | Reproducciones históricas y supervisores que siguen interviniendo en el cierre. |
| `docs` | 42 | Conservar decisiones, contratos, series y licencias con su cronología. |
| `config` | 140 | Separar perfiles en servicio, candidatos, simulación y autorizaciones de un solo uso. |
| `fases` | 215 | Ubicaciones canónicas, índices y procedimientos de las seis fases. |
| Backend y frontend | 74 y 76 | Validación de importaciones, pruebas y compilación en copia efímera. |
| Otras rutas | 170 | Contratos compartidos, configuración de herramientas, contenedores y ficheros auxiliares. |

**Traslados físicos.** La prueba de ida y vuelta (evidencia local) reconstruyó las fuentes, cotejó los tres archivos con Git y el archivo de diciembre y comparó dos XML, áreas y cuadrantes. Se comprobó la ayuda de los cinco comandos implicados antes, después y tras revertir. Aplicación en el proyecto (evidencia local) con las entradas antiguas enlazadas al mismo archivo. La fase 2 recibe la [auditoría de edificios](../../02_cartografia_osm/Preparacion/scripts/audit_madrid_osm_buildings.py). La fase 3 recibe [ampliación de Madrid](../../03_catalogo/Candidatos/scripts/audit_madrid_expansion_offline.py) y [metadatos de Mapillary](../../03_catalogo/Mapillary/scripts/audit_madrid_mapillary_metadata.py). La comprobación no produjo solicitudes de red.

**Consolidación.** El publicador atómico de los trabajadores nativos es compartido. Se preservan las implementaciones históricas que necesitan sus propios manifiestos. Los 47 grupos de funciones coincidentes incluyen adaptadores de versiones distintas, serialización, diagnósticos y comandos que se instalan de forma independiente. La posible reutilización depende de las dependencias y de los montajes de cada uno. La falta de un import estático no demuestra que haya terminado el uso de una CLI.

**Almacenamiento.** La pasada de metadatos (evidencia local) registró 382.018 archivos y 11.925 entradas adicionales de enlaces duros en los directorios examinados. Hubo una entrada inaccesible en la expansión histórica. No se cambiaron sus permisos. Para software y cartografía elegibles se leyeron 96.705 archivos y 11.009.387.322 bytes con prioridad baja. Los 14.004 grupos de huellas repetidas (evidencia local) incluyen fuentes y montajes. El límite superior de bytes repetidos no equivale al ahorro realizable.

El contraste de los dos entornos de inferencia (evidencia local) verificó las 17.697 entradas con huella de CT2L y las 21.606 de DQ y F5.3 frente a sus propios inventarios RECORD. No hubo discrepancias. Existen 16.611 rutas idénticas con inodos diferentes y 4.498.791.995 bytes comunes. Se observaron también 631 rutas con contenido distinto, 455 exclusivas de CT2L y 4.364 exclusivas del segundo entorno. Los montajes y los manifiestos son independientes. No se vincularon los inodos de las dos instalaciones. Se mantienen los originales cartográficos para reversión y los activos de los servicios en ejecución.

Se retiraron la caché local de pytest sin fallos pendientes y el entorno de comprobación que solo contenía pip. Se conservó su fichero de dependencias y se ensayó la recuperación de 509 entradas (evidencia local) con la rueda instalada y las diferencias de versión. Se descartaron cuatro archivos intermedios del supervisor (evidencia local) por 118.792.293 bytes aparentes al verificar el paquete de cierre. Quedan sus manifiestos. La [regresión dirigida](../../../docs/EXPERIMENTS.md#verificación-de-desarrollo-y-recepción-digital) y la restauración de fuentes no acreditan el cambio de servicio.


**Recuperación verificada.** El ensayo independiente de restauración (evidencia local) utilizó solo nueve archivos, reconstruyó 2.331 rutas y sus modos, y rechazó un directorio ya existente, un incremento alterado y un manifiesto con un byte añadido. Los 172 archivos de los ensayos intermedios (evidencia local) pasaron de 14.856.847 a 4.332.228 bytes en un solo archivo local. Se releyó cada entrada antes de retirar los archivos sueltos. Los ensayos de traslado y de la entrega final conservan sus propios incrementos.

**Corte desde las 16:47 CET.** Diez cambios de implementación en el inventario de Git (evidencia local) respecto del corte anterior. 793 rutas modificadas respecto al índice, 499 sin seguimiento y cero preparadas. La revisión de metadatos (evidencia local) cubrió las otras 44 entradas de primer nivel de `.runtime`, 380.098 archivos regulares visibles, 126 enlaces y un acceso denegado. No se siguieron enlaces ni se abrieron contenidos en ese recorrido. Tras contrastar uso y montajes se retiraron dos directorios de caché vacíos (evidencia local).

Se verificaron 2.328 rutas en limpio (evidencia local) y se realizó la [promoción en el montaje CT2L](../../../docs/EXPERIMENTS.md#coexistencia-física-en-desarrollo-y-promoción-de-madrid). Los consumidores históricos, las dependencias de servicio y la reversión siguen necesitando los originales. No se han retirado los activos cartográficos de `.runtime`. Falta cerrar la revisión de selección y dependencias de PR 1.

**Continuación desde las 16:06.** La comparación de fuentes (evidencia local) detectó 19 cambios de implementación respecto del corte de automatización. Se consolidó la verificación de uso incluido del observador, se preservaron los contratos anteriores y se añadieron pruebas de recuperación. Reconstrucción incremental (evidencia local) y análisis de dependencias (evidencia local) para `src`, `tests`, `scripts`, `research`, `config` y los componentes de las seis fases. El índice de esta entrega comprende 2.270 archivos regulares y 57 enlaces, 84 Markdown, 11 guías de 21 apartados y 424 archivos con posibles referencias dinámicas. Se detectaron 47 grupos de funciones coincidentes, ninguno de pruebas duplicadas. Entre las fuentes tocadas coinciden dos validadores breves y una función de hash. Se mantienen independientes para evitar nuevas importaciones del proyecto desde el aprovisionamiento privilegiado o las sondas aisladas. Los enlaces a evidencias en `.runtime` solo se resuelven en el entorno local y quedan fuera de la publicación.

La revisión de metadatos (evidencia local) cubrió las otras 43 entradas de primer nivel de `.runtime`, con 379.977 archivos regulares visibles y un acceso denegado. El recuento excluye el lote en construcción. Los bytes aparentes no descuentan enlaces duros ni archivos dispersos. No se abrieron expedientes reservados. Conservar históricos, perfiles con consumidores dinámicos, licencias y referencias de reversión. No eliminar por antigüedad o por ausencia de una importación estática. Los temporales de reconstrucción se retiraron al salir.

La base `main` registró 793 rutas modificadas respecto al índice y 498 archivos sin seguimiento. Cero entradas preparadas. Esta amplitud incluye trabajo anterior y obliga a separar la selección de PR 1 del resto. Las rutas de datos que Git enumera son el README y dos marcadores vacíos. Antes de publicar verificar el diff elegido, exclusiones, enlaces privados, licencias y recuperación del candidato integrado. Siguen pendientes la regresión del despliegue protegido y la congelación. [Balance de la regresión local](../../../docs/EXPERIMENTS.md#control-de-fuentes-y-preparación-del-bloque).

**Corte posterior a las 15:25.** La revisión archivo a archivo (evidencia local) y el incremento reconstruible (evidencia local) conservan la relación con el corte recuperable. Se integraron las pruebas de identidad nativa en `test_pgx_operation_mounts.py`, las del cliente en `test_pgx_launcher_service.py` y las del emisor en `test_pgx_trajectory_scope.py`. Se cotejaron los cuerpos de las pruebas antes de retirar los tres ficheros separados. El inventario histórico sigue describiendo su propio corte. Entran el perfil sucesor de Madrid y el comando agrupado de cuenta. Se conservan las seis fases y las once guías de 21 apartados. La limpieza final depende del perfil protegido que se califique.

Tras el corte de las 14:00, el inventario de fuentes (evidencia local) reúne 2.265 archivos regulares y 57 enlaces, incluidos 84 Markdown regulares. El índice de dependencias (evidencia local) cubre los archivos propios de las seis fases y las rutas compartidas de `src`, `tests`, `scripts`, `research`, `docs`, `config`, backend y frontend. La clasificación (evidencia local) distingue huellas coincidentes y cambios, referencias, indicios de carga dinámica e historial de uso. Hay once guías de componente con sus 21 apartados. Las coincidencias sintácticas son pistas de revisión.

| Cambio | Comprobación y recuperación |
|---|---|
| Instrucciones de Codex en la [guía del observador](../../04_integracion_ia/Observador/README.md#cuenta-personal-de-chatgpt-para-el-observador-atlas) | Enlaces de activación redirigidos. Se conserva la separación entre acceso, custodia y generación. |
| Preparación de calificaciones en [validación ordinaria](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md#preparación-de-las-calificaciones-reales-pendientes) | Mismo contenido con jerarquía adaptada y cuatro enlaces internos actualizados. Se mantienen los nombres históricos de los inventarios. |
| Dos lanzadores sintéticos F5.2 y F5.3 integrados en [transformación](../../04_integracion_ia/Qwen/tests/test_phase5_text_transform.py) y [extracción](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/tests/test_phase5_geographic_extraction.py) | 31 pruebas correctas. Cuatro variantes y dos galerías con ocho rankings y seis comparaciones. Diez extracciones y estados cotejados con el lanzador original. Recuperables en `76a29c0f44285443eac47ca37a58c8c9b7d54c79`. |
| Retirada de 70 cachés de Python (evidencia local) | 1.491.756 bytes en `src`, `scripts` y `research`. Se cotejaron origen, tipo, propietario, enlace único, ausencia del índice de Git, exclusión, montajes y descriptores visibles. No se retiraron activos de ejecución. |

Se revisaron referencias del código, perfiles, unidades, montajes y Docker antes de retirar las rutas. El recorrido de metadatos (evidencia local) no sigue enlaces ni abre los expedientes. En `.runtime` contó 375.789 ficheros regulares y 493 enlaces en el momento del corte, incluidos comprobantes y dependencias locales. Se respetaron 1.878 límites de custodia en el recorrido general y un directorio de rásteres sin permiso de lectura. El volumen de ejecución cambia con las consultas. Quedan fuera del inventario de fuentes los secretos, la memoria, clones externos y datos ignorados.

El cotejo de rutas (evidencia local) confirmó 21 cambios de 25 referencias del perfil y cuatro destinos sin cambios. Se reutilizó el contraste de contenido del mismo día (evidencia local) de 1.757 orígenes, 1.729 correspondencias y 1.723 destinos únicos, incluidos 1.671 rásteres. La propuesta conserva `staging_only`. Se mantienen los montajes activos hasta demostrar la recalificación del perfil y la reversión. No se duplicaron los datos.

El incremento local (evidencia local) parte del corte anterior (evidencia local). Se verificó la restauración en una carpeta nueva, con huellas, modos y destinos de enlaces. La [instalación limpia y el ensayo de las ocho ramas](../../../docs/EXPERIMENTS.md#instalación-y-equivalencia-de-desarrollo) cubren la selección de desarrollo. Persisten la revisión final de los consumidores dinámicos y del conjunto que se vaya a publicar, la promoción protegida, la regresión del release y la revisión de privacidad y licencias antes de PR 1.

### Depuración posterior a la revisión del titular

El corte de desarrollo contiene 90 Markdown propios. Se integraron 15 documentos en las guías, series y registro. Se retiraron 26 cierres de ejecución puntual y cuatro configuraciones descartadas. Cinco ficheros de pruebas se consolidaron en [un contrato parametrizado](../../05_experimentos/DialogueVPR/Archivo/tests/test_dq_visual_launchers.py). Se [trasladaron 35 programas](../../README.md) sin añadir alias. Los inventarios anteriores conservan los nombres y las huellas históricos. El control de exclusiones, los índices de recuperación de copias desechables y los registros de custodia permanecen en local.

La selección de integración deberá construirse y revisarse contra el nuevo árbol. Aún faltan cotejo del código y de los perfiles ejecutables, regresión protegida y activación autorizada de los 21 destinos verificados. La comprobación de los dos catálogos en lectura ha mantenido la matriz, el linaje y el orden. No se ha sustituido ningún montaje.

### Segundo corte local del 13 de diciembre

Informe comparativo y árbol (evidencia local) · Procedimiento de reproducción (evidencia local) · Cambios de rutas y huellas (evidencia local) · Clasificación propia (evidencia local).

Este corte sucede al inventario anterior de 111 Markdown. Las guías operativas y la guía de evaluación tienen 21 apartados. La fase 5 contiene las series por componente y sus lanzadores. `src` conserva bibliotecas importadas, `scripts` los puntos de entrada compartidos y supervisados, `research` reproducciones aisladas y `tests` la verificación transversal. Los enlaces anteriores que siguen formando parte de un contrato conservan su destino. Los cambios de documentación impiden heredar sin cotejo la validez de una revisión que los selle.

## 19. Limitaciones

La restauración de fuentes no confiere acceso a secretos, GT, imágenes o recursos sellados. La limpieza queda abierta mientras existan referencias activas y elementos sin clasificar.

## 20. Ejecución y reproducción

Desde la raíz, ejecutar `python3 -IB fases/06_analisis_documentacion/Reproducibilidad/verificar_estructura.py`. Comprobar la cadena local antes de extraerla en una ruta nueva.

### Consulta de las series históricas

El checkpoint aceptado (evidencia local) conserva las versiones extensas de las guías y bitácoras con las huellas de su índice (evidencia local). Las referencias históricas por línea permiten consultar el pasaje original sin desplegar la revisión. Desde la raíz, sustituir la ruta y el intervalo por los de la referencia.

```bash
sha256sum .runtime/orden-1312/final.tgz
tar -xOf .runtime/orden-1312/final.tgz fases/04_integracion_ia/DialogueVPR/README.md | sed -n '1,30p'
```

El SHA-256 esperado es `12693452de7fa3f01e44ae09c3184f019383f681749e8f87c74be21272a37aaa`. La revisión de los directorios de validación conserva objetos de recuperación con índice por ruta y comprobación de extracción. Los recuentos que siguen pertenecen al corte anterior.

## 21. Evidencias

Los registros siguientes conservan la fecha de cada revisión, incluidas las pruebas que dejaron bloqueos.

### Reorganización del 13 de diciembre de 2026

**Estado parcial.** Hay una redistribución física y una restauración verificada. La configuración desplegada, las áreas de custodia y la aprobación experimental siguen separadas. [Índice de fases](../../README.md) · [Puertas del ROADMAP](../../../docs/TFG_COMPLETION_ROADMAP.md#condiciones-permanentes-para-pr-1-y-congelación) · Acta con coste neto (evidencia local) · Restauración (evidencia local).

#### Dos cortes comparables

Árbol anterior (evidencia local) y árbol resultante (evidencia local) con cada ruta accesible. Inventario anterior (evidencia local) y posterior (evidencia local) con tamaños, función, dependencias, referencias, fase, usos, utilidad y acción. Se incluyen archivos ignorados, entornos, configuraciones, copias, cachés, logs, históricos y metadatos de Git. Se excluye la propia carpeta de auditoría de ambos cortes para evitar autorreferencia. Su coste se añade al calcular el ahorro neto. Cada total se refiere a archivos regulares visibles. Los enlaces se cuentan aparte.

| Concepto | Antes | Después |
|---|---:|---:|
| Regulares accesibles | 477.274 | 442.043 |
| Enlaces simbólicos | 2.732 | 2.437 |
| Markdown accesibles | 8.645 | 5.586 |
| Regulares en runtime | 428.461 | 394.616 |
| Markdown en runtime | 8.290 | 5.350 |
| Espacio asignado en runtime, bytes | 41.684.377.600 | 41.276.145.664 |
| Espacio asignado total, bytes | 51.695.398.912 | 51.261.267.968 |
| Espacio bruto recuperado, bytes | — | 434.130.944 |
| Fuentes y archivos propios regulares de la copia limpia | 2.481 | 2.367 |
| Markdown propios | 230 | 111 |
| Líneas físicas de Markdown propio | 137.381 | 118.390 |
| Líneas físicas de código propio | 226.545 | 226.845 |

| Directorio | Regulares antes | Regulares después | Propios antes | Propios después |
|---|---:|---:|---:|---:|
| `tests` | 1.007 | 483 | 480 | 482 |
| `src` | 454 | 236 | 237 | 235 |
| `scripts` | 1.385 | 921 | 950 | 919 |
| `research` | 112 | 83 | 87 | 83 |
| `docs` | 165 | 61 | 165 | 61 |
| `fases` | 96 | 119 | 93 | 119 |
| `config` | 145 | 145 | 145 | 145 |

Las columnas físicas incluyen los cachés remanentes. La copia de fuentes usa archivos presentes, rastreados y altas locales no ignoradas, salvo LaTeX, terceros externos, secretos y runtime. Incluye pruebas. Se cuentan líneas con blancos y comentarios de Python, JavaScript, TypeScript, JSX, TSX, shell, MJS, Vue, CSS, HTML y SQL, sin sumar alias. El aumento de código incluye comprobadores, control de interrupción y cobertura. Los bloques asignados se suman por inodo, incluyendo directorios, sin deducir compresión física del sistema. Métricas previas (evidencia local) · Métricas finales (evidencia local).

Se detuvo el recorrido en 1.685 límites de custodia y en `.runtime/madrid-expansion-final.QfBK57hW/carto-render/out/raster/f4-visual-ht5fatpe` por falta de lectura. Exclusiones (evidencia local). Estos recuentos no certifican el interior restringido. Ni un nombre ni un import ausente determinan la baja de un archivo. En el CSV, `?` significa pendiente de comprobación. Las atribuciones por ruta, extensión y familia son hipótesis cuando falta enlace documental, de configuración o de ejecución.

#### Cambios físicos y recuperación

- 76 traslados (evidencia local) con SHA anterior y posterior. Incluyen 31 herramientas, cuatro módulos de investigación, dos adaptadores históricos renombrados y 39 archivos de prueba. Se mantienen 35 enlaces relativos de compatibilidad para CLI e imports. Los scripts de preparación se distribuyen en las fases 2 y 3. Los contrastes van a la fase 5. `adaptador_preguntas_direct_v1.py` y `adaptador_preguntas_v9d_r2.py` salen de `src/tfg_phase0`. El código de servicio permanece en backend, frontend y src. Las configuraciones compartidas conservan sus rutas.
- Archivo de validaciones (evidencia local) de 15 copias. Se retiraron 33.845 archivos y 330 enlaces tras reconstruirlos y contrastar bytes, modos y fechas a partir de 2.434 objetos. Se conservaron las partes no seleccionadas, ocho copias con posibles vínculos y los experimentos originales. Caché retirada (evidencia local) de 1.272 bytecodes recuperables de CPython 3.12 con fuente identificada. La copia previa conserva el parche rechazado `-.rej`, trasladado aparte a cuarentena con nombre descriptivo. Ningún parche se aplicó.
- 120 documentos consolidados (evidencia local), de los que 107 son antecedentes de ocho componentes y 13 redirecciones a destinos ya canónicos. Los informes originales se restauran íntegros por su ruta en `previo.tgz`. Los enlaces de lectura apuntan a las guías e índices. Las referencias literales en actas y CSV históricos conservan su significado en la copia previa. Los protocolos, contratos citados por código, decisiones, custodia, procedimientos, licencias y registros de alcance global conservan ubicación propia. Markdown de runtime (evidencia local) con 5.799 comparaciones por huella y 384 contenidos distintos. Se archivaron 2.940 Markdown. Otros 2.491 se registraron solo por metadatos.
- El grafo posterior (evidencia local) conserva las importaciones, rutas literales y consumidores. La auditoría de código (evidencia local) distingue funciones y clases sin referencia externa visible, fixtures, cuerpos de prueba coincidentes, entradas, diagnósticos y módulos cargados durante la regresión. Quedan 140 símbolos públicos de src sin consumidor externo identificado por nombre y 243 scripts sin arista entrante en el corte documental. Comprobar registro dinámico, llamadas externas, manifiestos y workers antes de retirar nada. Se preservan implementaciones ligadas al perfil y los permisos aunque compartan fragmentos.
- Se unificaron la inspección de contenedores y GPU en cuatro pruebas, la construcción de argumentos de cuatro lanzadores y el catálogo sintético de dos módulos. Se retiró de los lanzadores de prueba la ruta absoluta de un entorno externo. Las 175 funciones trasladadas conservan nombre y se mantienen las comprobaciones por versión. Treinta módulos históricos aún presuponen `/tmp/opencode`. Exigen sus expedientes y dependencias originales. No se ejecutaron contra servicios antiguos. No se desinstalaron paquetes ni se redujeron cuotas.

#### Guías canónicas

| Componente | Diseño e implementación | Método y evidencia |
|---|---|---|
| Qwen textual | [Intérprete](../../04_integracion_ia/Qwen/README.md) | [Fidelidad](../../05_experimentos/Qwen/README.md) |
| CrossText2Loc | [Recuperador](../../04_integracion_ia/CT2L/README.md) | [Equivalencia](../../05_experimentos/CT2L/README.md) |
| DialogueVPR | [Diálogo](../../04_integracion_ia/DialogueVPR/README.md) | [Piloto](../../05_experimentos/DialogueVPR/README.md) |
| F5.3 | [Extractor](../../04_integracion_ia/Refinamiento/Extractor_Evidencias/README.md) | [Cobertura](../../05_experimentos/Extractor_Evidencias/README.md) |
| OSM | [Geometría](../../04_integracion_ia/Refinamiento/Verificador_OSM/README.md) | [Contrastes](../../05_experimentos/Verificador_OSM/README.md) |
| VLM | [Verificación](../../04_integracion_ia/Refinamiento/VLM/README.md) | [Estudios](../../05_experimentos/VLM/README.md) |
| Aplicación | [Frontend](../../04_integracion_ia/Frontend/README.md) y [backend](../../04_integracion_ia/Backend/README.md) | [Validación funcional](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md) |
| Recursos | [Infraestructura](../../04_integracion_ia/Infraestructura/README.md) | [Rendimiento](../../05_experimentos/Rendimiento/README.md) |
| Observador y factorial | [Intercambio aislado](../../04_integracion_ia/Observador/README.md) | [Factorial](../../05_experimentos/Evaluacion_factorial/README.md) y [calibraciones](../../05_experimentos/Calibraciones/README.md) |

#### Activos de Madrid y cambios de ruta pendientes

Registro de 1.754 archivos (evidencia local) con 1.745 cotejos contra huella y nueve mediciones de referencia. De 140 archivos .osm o .pbf visibles al inicio, 132 pertenecían a copias en desarrollo, dos a fixtures, dos a datos brutos y cuatro a la ampliación. El PBF de Geofabrik del 14 de octubre, los dos recortes y los XML de Centro (`30e03db9…`) y Retiro (`3694cdd8…`) alimentan la galería. D004 se retiene como antecedente. [Índice F2](../../02_cartografia_osm/madrid-20261014.json) y [catálogo F3](../../03_catalogo/madrid-20261014.json) se han materializado en sus fases. Ensayo de traslado (evidencia local) de 11 rutas de cartografía y 1.700 de catálogo, 496.216.393 bytes copiados y verificados en una carpeta vacía que se retiró al acabar. Se mantiene la procedencia original.

| Origen que permanece vinculado | Condición para trasladarlo |
|---|---|
| `.runtime/madrid-expansion-staging.thUqch5y/{osm,f1,activation-assets.json}` y `.runtime/madrid-expansion-final.QfBK57hW/{f2-geometry,multipolygons,f3,carto-render,embed-visual-only,activation-profile}` | El manifiesto de catálogo `09d43833…`, perfiles y orden de las 1.671 filas deben resolver un sucesor con las mismas huellas. Verificar relaciones incompletas y mapas, aceptar identidad y montajes nuevos. |
| `.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos`, `data/raw/osm` y `data/processed/map-assets` | Preservar procedencia, licencia, originales y montaje de MapLibre. Contrastar las diez capas declaradas y los auxiliares de Retiro Este antes de conmutar. |
| `.runtime/stagelease`, `.runtime/diario-primera-v04.vR1FuLOr` y `.runtime/mvp-general-development/cierre-1212/atlas/solicitud-emisor.json` | Recibos, perfil del cliente, identidad de operación, propuesta de V04 y entrega externa. Sin reemisión ni cambios de ruta locales. |
| `.runtime/mvp-general-development/{personal-8080,ventana-1400-1312,disponibilidad-1312}` y `docker/nginx-dialogue-hybrid.conf` | Build y socket activos, perfil de exclusión, manifiestos, controles, PDF, solicitudes R3 y C3 E1, sesiones y checkpoints. Conservar hasta aprobar sucesores. |

Antes de cambiar un origen, detener solo el trabajo propio, verificar inactividad y permisos, clonar en el destino propuesto, cotejar cada archivo, preparar manifiestos sucesores y montajes aislados, probar ranking, panel, reanudación, paridad y mapa en un entorno limpio. Recalificar y obtener la aceptación que corresponda. Si falla, conservar los enlaces vigentes, descartar la activación sucesora y conciliar permisos y recibos. La copia física ensayada no cambió las autorizaciones.

#### Regresión y límites

La selección de CPU (evidencia local) incluye texto y CLIP, CT2L, revisión y respaldo, F5.3, OSM, VLM, API, persistencia, observador, permisos y recuperación. Quedan cuatro pruebas omitidas por paquetes cartográficos opcionales, imagen de carga histórica y tokenizer de E0. Dos pruebas históricas de evaluación dependen de `TASK_SCHEDULE.json` y `three-variants-three-lengths-execution-v2/manifest.json` ausentes. Se preservan sin dar por superada su ejecución. El primer intento dejó constancia de rutas de socket demasiado largas, de una interfaz histórica ausente y de la divergencia entre base y perfil de simulación. Se utilizó un destino corto y se separaron los entornos.

El contraste histórico (evidencia local) reproduce tres casos con el módulo FreeText de `f0666a0`. Dos de ellos fallan con el constructor ordinario actual. El factorial (evidencia local) utiliza el perfil diferenciado (evidencia local) de simulación, con 29 diferencias respecto a las fuentes ordinarias. Se comparan ocho cierres, reinicios y llamadas con el control. Las 36 fuentes de los dos controladores personales se cotejan por separado. Frontend (evidencia local) con las 76 pruebas y build (evidencia local) aislado, incluido el acceso HTTP parcial al PMTiles de Madrid. La advertencia de tamaño de los paquetes se conserva. Ninguna de estas comprobaciones consume permisos ni acredita ejecución protegida, residencia, precisión geográfica o latencia.

El acta (evidencia local) reúne el balance exacto, recursos, hashes y restricciones. La restauración exige los datos externos declarados. La copia anterior de 2.503 entradas tiene SHA-256 `6c249989d95673ebf4d640d79f5a4dd11ae795073d38344a20c475e2b708a44b`. El índice exterior fija la huella del paquete resultante sin autorreferencia.

### Antecedentes de integración

### Auditoría de las 272 rutas antes de PR 1

El inventario usa la base `76a29c0` y el parche
`c0cdb8e12cc37bc63425c90ef9e77f22c5eae614031876e34550170c9ec66558`.
La fase corresponde a la [estructura oficial de seis fases](../../README.md).
Cada fila registra el cambio Git, la finalidad, el uso en la entrega,
las dependencias detectadas y las líneas. Las referencias estáticas se
contrastaron con los puntos de entrada, el alcance sellado y las
fuentes archivadas. Los perfiles cargados por configuración y los
montajes sellados requieren cotejo en su contexto efectivo.
[Inventario por ruta](AUDITORIA_PR1_272.csv) ·
[Dependencias de investigación](AUDITORIA_INVESTIGACION_PR1.csv).

La columna de código cuenta líneas físicas no vacías ni comentadas de
fuentes, pruebas y configuración, incluido el lockfile. Las líneas
Markdown y los enlaces simbólicos quedan fuera de ese cómputo. Las
altas y bajas del diff se cuentan por separado, con documentación
incluida. La clasificación de los CSV corresponde al parche
auditado. [Recuento, regresión y prioridades](../../../docs/TFG_COMPLETION_ROADMAP.md#auditoría-de-pr-1-y-cotejo-de-atlas-del-9-de-diciembre).

### Regresión limpia de la revisión del 9 de diciembre

El candidato de 272 rutas conserva la base `76a29c0`, las seis fases,
doce enlaces de compatibilidad y las tres fuentes históricas archivadas.
La revisión incorpora la aportación voluntaria del frontend, la
readmisión Qwen desde la ruta interactiva, los recibos de recuperación
factorial, la calificación aislada de F5.3 y el perfil de corte v3.
El comparador textual incorpora las readmisiones verificadas de H28
y H31 y la abstención de H28 E3 ligada a la pregunta literal.
Los contrastes nativos de decodificación, selección y proyección CT2L
permanecen en sus expedientes de desarrollo.

Pasaron 850 pruebas Python, 13 subpruebas y 76 Node, sin fallos ni
omisiones. Compose y cuatro pares de rutas de comandos pasaron la
regresión. El build ordinario con las dependencias fijadas reprodujo
el mismo manifiesto que el ensayado en Chromium a 1440 y 390 píxeles.
El aviso de espacios corresponde al auxiliar CUDA sellado. La revisión
prepara la congelación y mantiene 0/400 ejecuciones oficiales.
Candidato local (evidencia local) ·
Regresión limpia (evidencia local) ·
Chromium (evidencia local).

### Regresión limpia de la revisión de fidelidad

La revisión integra la comprobación de referentes sustentados,
el cotejo de una repetición semántica y dos correcciones de
fidelidad reproducidas sobre los terminales originales de H29
y H33. Incluye la cobertura de F5.3 que permitió verificar
intersecciones OSM y aplicar el VLM en una misma V08. El parche
conserva las 257 rutas previas y añade seis dependencias de
extracción. Mantiene seis fases físicas, doce enlaces de
compatibilidad y las tres fuentes retiradas archivadas.

La copia limpia ejecutó 788 pruebas Python, 13 subpruebas y
76 pruebas Node con cero fallos y omisiones. Se reconstruyó el
frontend ordinario y se cotejaron Compose, los activos
cartográficos y cuatro pares de comandos canónicos e históricos.
El único aviso de espacios corresponde al auxiliar CUDA sellado.
Reproducción de la revisión (evidencia local) ·
Cotejo de fidelidad (evidencia local) ·
Readmisión de H26 (evidencia local) ·
Manifiesto para PR 1 (evidencia local) ·
Preparación de congelación (evidencia local) ·
Cotejo final (evidencia local).

### Regresión limpia de la admisión flexible del 8 de diciembre

El candidato sobre `76a29c0f44285443eac47ca37a58c8c9b7d54c79`
mantiene 257 rutas, seis fases físicas, doce enlaces de
compatibilidad y las tres fuentes retiradas con su archivo.
Integra la admisión A/B/C, la conservación de rankings
técnicos, el cotejo de recibos en el factorial, la revisión
histórica y las equivalencias de fidelidad de los terminales
liberados. Los diagnósticos de decodificación se conservan
como evidencias en el entorno privado.

El archivo de Git más el parche reprodujo 726 pruebas Python,
13 subpruebas y 76 Node, con cero fallos y omisiones. El cotejo
por nombre y clase confirmó las 117 pruebas focalizadas del cierre
anterior dentro de las 726 actuales. Se
verificaron los activos cartográficos por huella, la
configuración Compose, cuatro equivalencias entre comandos
canónicos y enlaces históricos y el build ordinario en
Vite 7.3.7. Chromium reprodujo tanto el Top-10 técnico como
los resultados finales en escritorio y móvil. En H33 cotejó
los seis puestos que cambiaron entre E3 y el Top-10 visual.
El único aviso de espacios corresponde al auxiliar CUDA sellado.
La publicación, fusión y congelación efectiva siguen
pendientes de autorización.
Regresión limpia (evidencia local) ·
Verificación visual en Chromium (evidencia local) ·
Parche local de PR 1 (evidencia local) ·
Manifiesto de revisión (evidencia local) ·
Cotejo final del parche (evidencia local) ·
Preparación de congelación (evidencia local).

### Candidato local del 8 de diciembre de 2026

Se conservan las 257 rutas del candidato anterior. El código añadido
corrige el seguimiento tras liberar una operación DQ-Pilot, automatiza
la readmisión de terminales Qwen para desarrollo supervisado y
reanuda el factorial desde un recibo del observador ya persistido.
Los expedientes privados de prueba quedan en sus rutas de evidencia.
El manifiesto coteja seis fases físicas, doce enlaces de compatibilidad
y los tres archivos obsoletos retirados de las rutas activas.
Parche y manifiesto de revisión (evidencia local) ·
Preparación de congelación (evidencia local).

La copia limpia acreditó 117 pruebas focalizadas sin fallos ni
omisiones. Sigue disponible la cobertura histórica de 88 pruebas
focalizadas y de 670 pruebas
Python, 13 subpruebas y 76 Node, incluidos los activos cartográficos.
Se conserva el aviso histórico de espacio en blanco al final del
auxiliar CUDA sellado. La publicación, fusión y congelación efectiva
siguen pendientes de autorización.
Regresión limpia de los cambios (evidencia local) ·
Pruebas focalizadas anteriores (evidencia local).

### Revisión local tras la estabilización del 7 de diciembre

El candidato de 257 rutas incorpora la cobertura literal de F5.3,
la selección de fotografías visuales sobre la reserva de 50, la
renovación previa al claim y las huellas en el manifiesto factorial.
Conserva las seis fases
físicas, los doce enlaces de compatibilidad y las tres fuentes
obsoletas archivadas por su huella. Los contrastes privados de
DialogueVPR quedan en sus expedientes de desarrollo. Las fuentes
nativas selladas, datos, pesos e imágenes mantienen su custodia.

Sobre la base limpia se ejecutaron 667 pruebas Python, 13 subpruebas
y 75 pruebas Node. Con los activos cartográficos se completaron los
tres casos Python y la prueba Node de rangos del PMTiles real que se
omitían en la copia base. El total es de 670 pruebas Python, 13
subpruebas y 76 Node. Los perfiles Vite, Compose y cuatro comandos de
compatibilidad completaron la regresión. El aviso de espacios del
auxiliar CUDA sellado se conserva. La revisión local y el manifiesto
de congelación quedan para aprobación del titular.
Copia limpia (evidencia local) ·
Activos cartográficos (evidencia local) ·
Candidato cotejado (evidencia local).

### Candidato local del 7 de diciembre de 2026

El candidato reúne 254 rutas distintas sobre la misma base, con las
seis fases físicas, doce enlaces de compatibilidad a destinos
canónicos y tres fuentes antiguas del corpus cerrado retiradas y
archivadas. Incorpora las revisiones textuales, el vínculo regional de
OSM, los controles de F5.3 y la cualificación de veredictos visuales
compuestos. Los ensayos de separación de vistas y de decodificación
quedan en los recibos de desarrollo. El código de esas variantes
queda fuera del parche publicable.

La copia limpia acreditó 595 pruebas Python, nueve subpruebas y
75 Node. Las tres pruebas Python con activos cartográficos y la
de PMTiles real completan 598 pruebas Python y 76 Node. Compose,
Vite y los comandos canónicos e históricos del inventario resolvieron
sus rutas. El parche conserva el único aviso de espacios del auxiliar
CUDA sellado. Los dos HEAD, ambos índices y la huella de las
modificaciones preexistentes de la memoria coinciden con la partida.
Regresión limpia (evidencia local) ·
Activos cartográficos (evidencia local) ·
Revisión local (evidencia local) ·
Preparación de congelación (evidencia local).

### Candidato local al cierre del 6 de diciembre

El parche conserva 243 rutas distintas sobre
`76a29c0f44285443eac47ca37a58c8c9b7d54c79`. La revisión aplica el
parche a una copia privada y coteja las huellas y los modos de las
253 rutas comparadas. Los datos, los pesos, los recibos de trabajo y
la memoria quedan fuera del parche. Se comprobaron seis fases
físicas y diez accesos de compatibilidad a los archivos canónicos.

La integración sobre la copia limpia cerró con 259 pruebas Python y
75 Node superadas. La regresión de admisión con el mismo código
superó 186 casos, incluidos el alcance lateral de las fachadas y la
incertidumbre literal. Las pruebas verificaron la configuración
Compose, los puntos de entrada del observador y CT2L y los dos
comandos reubicados. Las pruebas de montajes instalados y de activos
reales se conservan en los recibos previos del inventario.
Candidato y huella del parche (evidencia local) ·
Paridad entre el código del parche final y el código probado (evidencia local) ·
Congelación preparada (evidencia local).

### Revisión local sucesora del 6 de diciembre

Los comandos de calibración OSM y techo geográfico pasan a las fases
5 y 6. Las rutas de `scripts/` son enlaces a los mismos archivos
canónicos. El lanzador instalado, los montajes de Atlas y los
trabajadores supervisados conservan sus rutas originales. La revisión
incorpora también el punto de entrada factorial del observador, su
opción de permisos por sesión y el calificador independiente de CT2L
CPU. El evaluador geográfico conserva los estratos vacíos con un
denominador cero y valor nulo. El parche se verifica sobre la misma base que el candidato de
240 rutas. El manifiesto de congelación sigue pendiente.
[Índice de fases](../../README.md) ·
Candidato de PR 1 (evidencia local) ·
Preparación de congelación (evidencia local).

### Candidato local del segundo turno del 6 de diciembre

El parche parte de `76a29c0f44285443eac47ca37a58c8c9b7d54c79` y
retoma el borrador local anterior. El cotejo preserva los dos HEAD,
sus índices y la huella de las modificaciones preexistentes de la
memoria. Las rutas publicables del parche excluyen los expedientes,
datos, pesos y artefactos de `.runtime`. Los contextos de Docker en
la raíz también excluyen `.runtime`. Los recibos y huellas quedan
en el manifiesto local separado.

La copia de verificación parte del archivo Git y aplica el parche.
El entorno CPU incorpora las dependencias geográficas fijadas.
Las pruebas de integración que necesitan la referencia nativa usan
el worker histórico cotejado por SHA-256 y una copia de módulos del
árbol MapLibre PGX. Los 203 casos Python y los 75 casos Node del árbol
sin datos se complementan con tres pruebas OSM y una de PMTiles real,
cotejadas con copias de los activos geográficos, sin inferencia.
Los perfiles de Vite 7.3.7 compilan las entradas ordinaria, múltiple y
de aplicación. El Nginx aislado sirvió rangos y procedencia por ambas
rutas del PMTiles de contexto. Chromium probó el formulario, el Top-10
en escritorio y móvil, la cancelación, el error transitorio y la
reproducción aislada del SSE y el zoom táctil.
Regresión Python (evidencia local) ·
Regresión Node (evidencia local) ·
Activos del cotejo cartográfico (evidencia local).

Se construyeron las tres recetas Docker de frontend de la misma copia
en ARM64. Las imágenes ordinaria y de aplicación sirvieron su página
principal y `/healthz` en contenedores sin red. La tercera contenía
Chromium y `dist/index.html`. Se retiraron los contenedores y las
etiquetas de prueba al cerrar. La regresión complementaria cubrió
151 pruebas Python y 18 subpruebas en 16 archivos fuera del primer
conjunto. El candidato queda con 357 pruebas Python y 76 Node.
La receta del backend también se construyó en ARM64. Su punto de
entrada normal respondió `ready` en modo offline, con contenedor
sin red y sin CUDA. El perfil de la sonda es de simulación.
Imágenes verificadas (evidencia local) ·
Arranque del backend (evidencia local) ·
Regresión complementaria (evidencia local).

El índice de seis fases identifica los comandos canónicos y sus
accesos de compatibilidad. El auditor de referencias ahora se ejecuta
desde la fase 5. El lanzador factorial mantiene su ruta instalada:
el inventario de custodia verifica esa ruta y la huella de su fichero.
La limpieza retira el tramo obsoleto del test Chromium ordinario, que
apuntaba al formulario y al SSE del prototipo anterior. Las pruebas
de la interfaz de diálogo se reproducen por separado.
[Índice de fases](../../README.md) ·
Verificación de destinos (evidencia local).

La congelación queda pendiente de la aceptación instalada de Atlas,
las tres trayectorias comunes y la custodia científica. El manifiesto
conserva los estados de esos requisitos y la campaña permanece a cero.
[Punto de reanudación del ROADMAP](../../../docs/TFG_COMPLETION_ROADMAP.md#reanudación-tras-el-segundo-turno-del-6-de-diciembre).

### Referencias comprobadas el 1 de diciembre de 2026

| Checkout | Rama y HEAD | Diferencia respecto a la referencia local `origin/main` |
|---|---|---|
| `TFG-geolocalizacion-textual` | `main`, `aad227e` | 0 por delante, 1 por detrás, con modificaciones locales y archivos sin seguimiento |
| `TFG-geolocalizacion-textual-maplibre-pgx` | `feature/mvp-maplibre-progress-pgx`, `70d740b` | 2 por delante, 1 por detrás, con modificaciones locales y archivos sin seguimiento |

El ancestro común de ambos HEAD y la base del delta PGX es
`aad227e`. La referencia local `origin/main` apunta a
`f0666a0aa645c42d744a74d245a60402c4c5ea16` en los dos checkouts.
La consulta de solo lectura a GitHub confirmó ese mismo SHA en
la rama remota `main` durante esta revisión. La coincidencia
queda fechada y se revisará antes de integrar.
[Commit consultado](https://github.com/gaxur/TFG-geolocalizacion-textual/commit/f0666a0aa645c42d744a74d245a60402c4c5ea16).

El inventario local desglosa modificaciones, altas sin seguimiento,
paths exclusivos, coincidencias de bytes comprobadas, rutas con
versiones divergentes, cambios propios de cada HEAD y candidatos
a colisión con el commit remoto. La comparación de datos y rutas
privadas queda en la clasificación por nombre. Los blobs de
expedientes sellados se conservan en su custodia.
El corte inventarió 64 cambios con seguimiento y 246 altas
locales en el activo, y 36 cambios con seguimiento y 168 altas
locales en PGX. La comparación contó 87 versiones divergentes
y una coincidencia de bytes entre paths presentes en ambos.
Inventario detallado (evidencia local).

### Inventario histórico de los cinco modelos del 1 de diciembre

Se distingue instalación y verificación offline, inferencia real
calificada, integración, validación funcional y validación
científica. Las latencias corresponden a los expedientes indicados.
La validación científica B-11, la calibración y la integración
definitiva de los perfiles nuevos siguen abiertas.

| Componente y dispositivo objetivo | Instalación, entorno y dependencias residuales | Inferencia real o validación funcional acreditada | Latencia archivada | Paridad, admisión y robustez pendientes |
|---|---|---|---|---|
| **Qwen3-8B textual · GB10** | Venv DQ56 instalado y verificado, BF16/SDPA ATS. La referencia ordinaria conserva el perfil CPU previo. Las rutas de dependencias del worker CUDA archivado pertenecen al venv. | E0–E3 de desarrollo con recibos reales e intérprete independiente. | Pared API E0–E3 55,097 / 51,453 / 48,947 / 39,969 s. | Historial completo en ambos montajes con el candidato v2 offline. Faltan validación ciega, decisión de admisión desatendida e integración común. |
| **CrossText2Loc · GB10** | Venv CT2L propio con CLIP y Torch CUDA. El worker calificado resuelve paquetes y bibliotecas en el venv. El ordinario sigue usando la imagen histórica de CT2L. | GB10 FP32 con permiso TF32 de cuBLAS calificado para E3. Igualdad de 1.671 similitudes y orden. El flujo histórico recupera los candidatos E0–E3. | 28,258 s autorización–cierre y 283,444 ms de codificación CUDA. | Migración e integración ordinaria/factorial del puerto calificado. Medir estabilidad y latencia representativa en calibración. CPU en reserva. |
| **DQ-Pilot · GB10** | Venv DQ56 y procesador local Qwen2.5-VL. Los tres recibos vinculan intérprete y dependencias independientes. La referencia ordinaria conserva CPU BF16/SDPA. | Q1–Q3 de desarrollo con DQ56, BF16/SDPA, encoder secuencial y cierre admitido. | Pared de worker 74,975 / 33,359 / 36,330 s. Generación 52,317 / 13,516 / 16,407 s. | Paridad offline del candidato v2/v4/v5, panel, historial y validadores. Faltan robustez semántica, observador aislado en trayectoria completa e integración. |
| **F5.3 condicionado v2 · CPU y GB10** | Ruta determinista CPU y entorno DQ56 con LMFE instalados. Las alternativas históricas de extracción conservan su propia procedencia. Falta un puerto supervisado para el selector de catálogos v2. | Cierre funcional CPU de E3 con cobertura y validación comunes. Control GB10 BF16/SDPA del extractor estático. | CPU E3 9,83 ms en los dos tramos de preparación/admisión. El control CUDA estático registró 25,30 s de generación. | Catálogos y abstención verificados offline. Faltan inferencia real del selector, rechazo global en su integración y paridad de la ruta híbrida. |
| **Qwen3-VL-8B-Instruct · GB10** | Puerto independiente DQ56 BF16/SDPA conjunto, verificado offline. La referencia ordinaria conserva CPU de una vista. H33 conserva la procedencia de su worker histórico. | H33 real con cuatro vistas y 16 veredictos. E3 acredita el fallback neutro. | H33 100,500 s de worker y 115,783 s de etapa en el perfil histórico. | Paridad de planes y activos offline. Falta prueba real del entorno independiente después de DialogueVPR con claims admisibles, robustez e integración. |

La independencia definitiva incluye retirar el uso operativo de
rutas o imágenes heredadas al desplegar los perfiles calificados.
Los cinco perfiles son verificables por ámbito. La instalación
de un entorno y la paridad de un plan en seco aportan evidencia
distinta de su uso efectivo en producción.
Recibos y perfil CT2L (evidencia local) ·
[Auditoría de dependencias](../../../docs/TFG_TRABAJO_INDEPENDIENTE.md#dependencias-activas-por-modelo) ·
[Latencias y perfiles de referencia](../../05_experimentos/Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-perfiles-de-operación-y-alcance).

La distribución objetivo mantiene en GB10 Qwen textual,
CrossText2Loc, DQ-Pilot, el selector F5.3 cuando proceda y
Qwen3-VL-8B. F5.3 determinista, OSM, agrupamiento y administración
se ejecutan en CPU. StageLease mantiene GB10 secuencial. Si
reaparecen problemas de memoria, decidir según equivalencia,
estabilidad, consumo medido, latencia y frecuencia. La memoria
unificada se mide en cualquier combinación.

### Integración local del 7 de diciembre

Se incorporaron al candidato las versiones vigentes de admisión
contextual y estabilidad, junto con la recuperación acotada de
terminales ya liberados. El evaluador de trayectorias DialogueVPR
quedó en la fase 5. El evaluador geográfico posterior al sellado
quedó en la fase 6. Ambos comandos conservan su ruta histórica
y la misma ayuda. Se verificaron doce enlaces de compatibilidad
entre las seis fases.
Rutas y huellas (evidencia local).

Se archivaron el puerto de Commons cerrado y los dos comandos
exclusivos del piloto descartado. Su copia conserva las tres
huellas de la base Git y las referencias históricas. Las fuentes
activas conservan los adaptadores de procedencia necesarios para
la evaluación de campo. Se eliminaron espacios de contexto en
el parche embebido de DialogueVPR después de comprobar que su
aplicación produce los mismos bytes. El salto final del auxiliar
CUDA queda ligado a la huella de los planes ya sellados.
Fuentes del piloto (evidencia local) ·
[Inventario de retirada](../../05_experimentos/DialogueVPR/README.md#docs-dq_cierre_flexible-inventario-previo-a-la-limpieza-principal).

La revisión del candidato de 251 rutas verificó la base Git,
Compose, la compilación, cuatro pares de entradas desde una
copia limpia y la huella de las tres retiradas. Pasaron 485 pruebas
Python, nueve subpruebas y 75 Node. En una segunda copia se aportaron
seis activos locales para las cuatro pruebas omitidas. Pasaron las
tres pruebas Python de procedencia F1/F4, geometría y enlace visual,
y la prueba Node del archivo PMTiles real y sus rangos HTTP. El cotejo
de congelación verificó 262 rutas de código y configuración del
repositorio principal y siete del repositorio auxiliar. La congelación
sigue pendiente de recepción técnica, científica y autorización.
Regresión limpia (evidencia local) ·
Regresión con activos cartográficos (evidencia local) ·
Candidato PR 1 (evidencia local) ·
Preparación de congelación (evidencia local) ·
Cotejo de huellas (evidencia local).
