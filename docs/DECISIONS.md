# Decisiones del proyecto

Este documento es el registro permanente de decisiones técnicas y metodológicas
del TFG. No sustituye a la descripción del proyecto ni a la documentación de los
modelos. Conserva el estado y la trazabilidad de cada decisión, incluidas las
alternativas descartadas o sustituidas.

Los estados permitidos son: `ACEPTADA`, `PROPUESTA`,
`PENDIENTE DE VALIDACIÓN`, `PENDIENTE DE AUTORES`,
`PENDIENTE DE PROVEEDOR`, `PENDIENTE DE LICENCIA`,
`PENDIENTE DE EXPERIMENTO`, `BLOQUEADA`, `DESCARTADA` y `SUSTITUIDA`.
Una recomendación no pasa a `ACEPTADA` hasta que el responsable del TFG la
apruebe expresamente o sea consecuencia inequívoca de una decisión ya aceptada.

## Resumen

La instrucción del 22/11/2026 fija DQ-Pilot oficial como único generador de
preguntas del recorrido objetivo, y Qwen3-VL-8B solo como reranker final.
Top-50 es el valor por defecto posterior al diálogo; 10 y 100 son variantes
técnicas. Se reutiliza el peso positivo de D093 sin reclamar validación
geográfica de esta cascada. [Contrato y alcance](DIALOGUE_FINAL_VISUAL.md).

| ID | Decisión | Estado | Componente |
|---|---|---|---|
| D001 | Identificar cada candidato como una celda y usar su centro como posición | ACEPTADA | Catálogo |
| D002 | Construir una cuadrícula métrica en EPSG:25830 y publicar coordenadas WGS84 | ACEPTADA | Catálogo |
| D003 | Utilizar inicialmente celdas y separación de 25 m | PENDIENTE DE EXPERIMENTO | Catálogo |
| D004 | Usar la bbox acordada de aproximadamente 0,75 km² exclusivamente para el piloto | ACEPTADA | Catálogo piloto |
| D005 | Permitir el solapamiento visual entre candidatos sin deduplicarlos por similitud | ACEPTADA | Catálogo |
| D006 | Precalcular offline las imágenes y embeddings de CrossText2Loc por candidato | ACEPTADA | CrossText2Loc |
| D007 | Fijar el perfil exacto de imagen OSM de CrossText2Loc | PENDIENTE DE AUTORES | CrossText2Loc |
| D008 | Mantener OSM y satélite como modalidades independientes inicialmente | ACEPTADA | Satélite |
| D009 | Determinar experimentalmente una posible fusión de OSM y satélite | PENDIENTE DE EXPERIMENTO | Satélite |
| D010 | Mantener separados `candidate_id` y `scene_id` | ACEPTADA | GOTPR |
| D011 | Definir la relación espacial entre candidatos y scenes de GOTPR | PENDIENTE DE AUTORES | GOTPR |
| D012 | Usar un manifest versionado como relación canónica entre candidatos y artefactos | ACEPTADA | Dataset |
| D013 | Probar el checkpoint OSM de Nueva York como opción del MVP | PENDIENTE DE AUTORES | CrossText2Loc |
| D014 | Posponer satélite y excluirlo del MVP inicial | ACEPTADA | Satélite |
| D015 | Elegir un proveedor y una licencia satelital compatibles | PENDIENTE DE VALIDACIÓN | Satélite |
| D016 | Confirmar la licencia de los pesos y datos publicados por CVG-Text | PENDIENTE DE AUTORES | Licencias |
| D017 | Limitar el LLM a producir una intención geográfica estructurada | ACEPTADA | LLM / preselección |
| D018 | Compilar conceptos a OSM mediante reglas y vocabularios versionados | ACEPTADA | LLM / preselección |
| D019 | Preseleccionar contra el snapshot OSM local del catálogo | ACEPTADA | LLM / preselección |
| D020 | Aplicar filtrado progresivo con fallback dentro de la zona declarada | ACEPTADA | LLM / preselección |
| D021 | Fijar tamaños, radios, umbrales y pesos de preselección | PENDIENTE DE EXPERIMENTO | LLM / preselección |
| D022 | Asociar evidencias OSM y candidatos mediante geometría métrica | ACEPTADA | LLM / preselección |
| D023 | Versionar y registrar toda ejecución de preselección | ACEPTADA | LLM / preselección |
| D024 | Fijar la estrategia multilingüe y de traducción | PENDIENTE DE EXPERIMENTO | LLM / preselección |
| D025 | Evaluar la preselección por retención, reducción, fallback y latencia | ACEPTADA | Evaluación |
| D026 | Mantener el contrato del LLM independiente del proveedor y modelo | ACEPTADA | LLM |
| D027 | Separar catálogo de referencia y dataset de evaluación | ACEPTADA | Dataset / evaluación |
| D028 | Usar descripciones humanas para el test y datos controlados para desarrollo | ACEPTADA | Dataset de evaluación |
| D029 | Fijar tamaño y partición por localizaciones del conjunto de evaluación | PENDIENTE DE EXPERIMENTO | Dataset de evaluación |
| D030 | Conservar la coordenada observada y derivar de ella el candidato correcto | ACEPTADA | Ground truth |
| D031 | Evaluar tanto recuperación exacta como error geográfico | ACEPTADA | Evaluación |
| D032 | Comparar catálogo completo frente a preselección bajo condiciones pareadas | ACEPTADA | Evaluación |
| D033 | Congelar el test y prevenir leakage durante recogida y ajuste | ACEPTADA | Dataset de evaluación |
| D034 | Usar un schema de evaluación versionado y trazable | ACEPTADA | Dataset de evaluación |
| D035 | Evaluar las extensiones mediante ablaciones separadas | ACEPTADA | Evaluación |
| D036 | Mantener GeoBridge exclusivamente como extensión opcional posterior al MVP | ACEPTADA | Alcance / GeoBridge |
| D037 | Estudiar GeoBridge primero como retriever alternativo o reranker tras la preselección | PROPUESTA | GeoBridge |
| D038 | Aclarar las licencias del código, checkpoint y release de GeoLoc | PENDIENTE DE LICENCIA | GeoBridge / licencias |
| D039 | Validar la transferencia zero-shot y el perfil de galería de Madrid | PENDIENTE DE EXPERIMENTO | GeoBridge |
| D040 | Conservar un único monorepo del TFG sin reorganizar material existente | ACEPTADA | Repositorio |
| D041 | Obtener CVG-Text por script en revisión fija y excluir los clones externos de Git | ACEPTADA | Dependencias externas |
| D042 | Preparar la reproducción NewYork-mixed OSM solo para inferencia, con pesos congelados | ACEPTADA | CrossText2Loc |
| D043 | Usar Overpass como fuente primaria controlada del snapshot OSM piloto | ACEPTADA | OSM / adquisición |
| D044 | Conservar cada snapshot como OSM XML raw, inmutable y no sobrescribible | ACEPTADA | OSM / datos raw |
| D045 | Registrar integridad y provenance reproducible de cada snapshot OSM | ACEPTADA | OSM / provenance |
| D046 | Separar raw, derivados, imágenes, embeddings e índices; excluir raw voluminoso de Git | ACEPTADA | OSM / almacenamiento |
| D047 | Vincular catálogo y preselección al snapshot; excluir GT, imágenes e índices de Fase 2 | ACEPTADA | OSM / alcance Fase 2 |
| D048 | Fijar endpoint, consulta, bordes, identidad, reintentos y validación del snapshot | ACEPTADA | OSM / operación |
| D049 | Aplicar una política versionada para interpretar la geometría de OSM ways | ACEPTADA | OSM / catálogo geométrico F3 |
| D050 | Fijar el contrato del dataset de asociaciones geométricas F3 | ACEPTADA | OSM / catálogo geométrico F3 |
| D051 | Limitar la provenance de cada artefacto a sus inputs efectivos | ACEPTADA | Provenance / catálogo F1 |
| D052 | Fijar la serialización, identidad y publicación canónica de F3 | ACEPTADA | OSM / publicación F3 |
| D053 | Usar FastAPI como capa HTTP fina con un único worker y runtime F4.6 residente | ACEPTADA | MVP / backend |
| D054 | Integrar el frontend real con contratos F4.6 y Leaflet, conservando demo explícita | SUSTITUIDA | MVP / frontend |
| D055 | Retirar definitivamente la interfaz sintética del frontend | ACEPTADA | MVP / frontend |
| D056 | Desplegar el MVP integrado con Nginx, proxy interno y una única API GPU | ACEPTADA | MVP / despliegue |
| D057 | Publicar por defecto el frontend MVP en la LAN de confianza | ACEPTADA | MVP / despliegue |
| D058 | Extender F4.3 mediante un sidecar F5.1 para variantes textuales | ACEPTADA | F5 / dataset textual |
| D059 | Mantener la preselección y el reranking OSM en stand-by | ACEPTADA | F5 / alcance |
| D060 | Implementar F5.2 mediante un adaptador textual local-only y desacoplado | ACEPTADA | F5 / transformación textual |
| D061 | Exigir revisión humana antes de comparar variantes generadas por modelo real | ACEPTADA | F5 / validación |
| D062 | Validar Qwen3-8B local exacto antes de rankings F5.2 | ACEPTADA | F5 / ejecución local |
| D063 | Exigir evidencia textual exacta en extracciones F5.3 | ACEPTADA | F5 / extracción estructurada |
| D064 | No integrar F5.3 mientras su calidad contractual sea insuficiente | ACEPTADA | F5 / alcance |
| D065 | Mantener bloqueada la integración automática tras comparar estrategias F5.3b | ACEPTADA | F5 / generación estructurada |
| D066 | Versionar el contrato textual para añadir `en_cartographic` sin reinterpretar v1 | ACEPTADA | F5 / variantes textuales |
| D067 | Reutilizar F4.3 y añadir un sidecar F5.4 de evidencia/asignación multigalería | ACEPTADA | F5 / evaluación geográfica |
| D068 | No publicar precisión de Madrid hasta disponer de GT real verificado | ACEPTADA | F5 / integridad experimental |
| D069 | Adoptar Panoramax solo como inventario y cola de revisión F5.5 | SUSTITUIDA POR D073 | F5 / evidencia fotográfica |
| D070 | Priorizar recogida propia para GT exacto y bloquear aprobación automática | ACEPTADA | F5 / recopilación |
| D071 | Separar aptitud visual Panoramax de aprobación de Ground Truth | SUSTITUIDA POR D073 | F5 / revisión humana |
| D072 | Mantener `synthetic_osm` separado del Ground Truth real F5.4 | ACEPTADA | F5 / benchmark sintético |
| D073 | Sustituir Panoramax por Street View documental local con incertidumbre desconocida | ACEPTADA | F5 / evidencia documental |
| D074 | Permitir rankings F5.7 provisionales tras controles automáticos, separados de F5.4 | ACEPTADA | F5 / evaluación experimental |
| D075 | Priorizar una ubicación geográficamente próxima dentro del Top-10 | ACEPTADA | F5 / objetivo funcional |
| D076 | Seleccionar variante textual e integración de Qwen para el objetivo Top-10 | PENDIENTE DE EXPERIMENTO | F5 / estrategia textual |
| D077 | Retirar las capturas locales SV y mantener F5.6/F5.7 como trazabilidad histórica | ACEPTADA | F5 / minimización de datos |
| D078 | Ofrecer dos galerías y dos modos exclusivos en el MVP experimental | ACEPTADA | MVP / experimentación interactiva |
| D079 | Separar D004 de la bbox fotográfica y adquirir Mapillary con buffer 100 m particionado 2×2 | PROPUESTA | VLM / cobertura visual |
| D080 | Autorizar Qwen3-VL-2B solo para un smoke aislado, sin reranking ni cambios del baseline | ACEPTADA | VLM / smoke local |
| D081 | Mantener bloqueados reranking y descarte tras la validación atómica 2B | ACEPTADA | VLM / integridad experimental |
| D082 | Mantener 2B como modelo visual de desarrollo tras diagnóstico 8B sin mejora | ACEPTADA | VLM / selección de modelo |
| D083 | Mantener D004 para la campaña H26+ inicial y reservar bbox B como fallback | ACEPTADA | Madrid / evaluación independiente |
| D084 | Sustituir la recogida presencial H26-H61 por evaluación remota Mapillary reproducible | ACEPTADA | Evaluación remota / Mapillary |
| D085 | Mantener sin activar VLM/promoción tras la evaluación geográfica histórica H01-H25 | ACEPTADA | VLM / evaluación geográfica |
| D086 | Exigir bloques simétricos H16/H23 y claims de la variante exacta antes de promoción | ACEPTADA | VLM / promoción multicandidato |
| D087 | Versionar la corrección H16 y claims con entidades sin reinterpretar el ranking v1 | ACEPTADA | VLM / claims y ranking corregidos |
| D088 | Evaluar reranking visual simétrico y cobertura multifuente como variantes separadas | PROPUESTA | VLM / reranking y fuentes visuales |
| D089 | Estudiar adquisición adaptativa por oportunidad con límites duros y sin chase-supported | PROPUESTA | VLM / adquisición adaptativa |
| D090 | Priorizar asociaciones cámara-celda explicables en una variante geométrica separada | PROPUESTA | VLM / asociación espacial |
| D091 | Integrar Qwen3-VL como postprocesador real del MVP con fallback CrossText2Loc explícito | ACEPTADA | MVP / VLM |
| D092 | Evaluar reranking discriminativo con descuento de soporte compartido y compatibilidad espacial | PROPUESTA | VLM / reranking |
| D093 | Seleccionar Qwen3-VL-8B con Top-50 y β=0,1 como política previa al test | ACEPTADA | VLM / calibración H26-H37 |
| D094 | Mantener Atlas v3 tras ablaciones v2 y proponer nueva fuente/selección visual | PROPUESTA | VLM / mejora posterior |
| D095 | Diálogo adaptativo de hasta tres preguntas en contrato v2 | ACEPTADA | DialogueVPR / orquestación |
| D096 | Evidencia visual opcional y no vinculante en DialogueVPR | ACEPTADA | DialogueVPR / VLM / provenance |
| D097 | Perfil Python local para preparar PMTiles de D004 desde PBF F4 | PROPUESTA | Cartografía / frontend |
| D098 | Separar admisión reutilizable de aplicación de la autorización científica FreeText | ACEPTADA | MVP / FreeText |
| D099 | Completar edificios mediante alturas estimadas solo en MapLibre | ACEPTADA | Aplicación / cartografía visual |
| D100 | Validador FreeText específico y sidecars de outputs rechazados | PROPUESTA | Aplicación / robustez |
| D101 | Separar intención grounded y formulación lingüística controlada | PROPUESTA | DialogueVPR / preguntas |
| D102 | Sustituir el selector principal por DialogueVPR visual generativo Qwen3-VL | ACEPTADA solo para smoke aislado consumido | DialogueVPR / VLM |
| D103 | Evolucionar exclusivamente FreeText-v1 como base del DialogueVPR visual | ACEPTADA | DialogueVPR / arquitectura |
| D104 | Instrumentar y reducir el coste inicial del questioner visual | PROPUESTA | DialogueVPR / latencia VLM |
| D105 | Adoptar payload visual compacto con aliases y XGrammar | PROPUESTA | DialogueVPR / contrato questioner |
| D106 | Materializar en host la cláusula de incertidumbre | PROPUESTA | DialogueVPR / preguntas visuales |
| D107 | Validar referencias al medio y exigir revisión humana de grounding | PROPUESTA | DialogueVPR / calidad de preguntas |
| D107.1 | Separar ausencia verificable, no verificable y discriminación | PROPUESTA | DialogueVPR / revisión visual |
| D108 | Auditar evidencia y comparar estrategias libres antes de otro piloto visual | PROPUESTA | DialogueVPR / evidencia y evaluación |
| D109 | Congelar piloto pareado V0/V1 y reservar DQ-Pilot para estudio separado | PROPUESTA | DialogueVPR / protocolo comparativo |
| D110 | Diseñar selector jerárquico Mapillary por calidad y representatividad de celda | PROPUESTA | DialogueVPR / selección visual |
| D111 | Preparar revisión bifásica y simulación S0-S3 del selector Mapillary | PROPUESTA | DialogueVPR / revisión de evidencias |
| D113 | Evaluadores visuales por dimensión y composición fail-closed para D112 | PROPUESTA | DialogueVPR / señales visuales automáticas |
| D113.2 | Piloto Qwen3-VL-8B de calidad técnica sobre D111 | DESCARTADA | VLM / quality gate |
| D114 | Quality gate por observaciones y decisión host determinista | PROPUESTA | VLM / calidad técnica |
| D114.1 | Imagen Docker XGrammar y preflight interno obligatorio | PROPUESTA | Infraestructura VLM / Docker |
| D114.2 | Piloto GPU v2 de calidad técnica sobre 12 vistas | PENDIENTE DE EXPERIMENTO | VLM / quality gate |

## D053 — API HTTP interna del MVP

**Estado:** ACEPTADA
**Componente:** MVP / backend
**Fecha:** 2026-10-16
**Origen:** Implementación solicitada expresamente para MVP.1.

### Decisión

FastAPI actúa únicamente como transporte HTTP sobre `CrossText2LocRetriever`.
El servicio se ejecuta con un solo worker Uvicorn, carga una instancia del modelo
durante lifespan y falla al arrancar si los recursos obligatorios no son válidos.

### Contexto

F4.6 ya proporciona un runtime residente y validado, pero no existe transporte
HTTP ni conexión con el frontend. Ejecutar el runner JSONL como subproceso por
petición recargaría recursos y duplicaría responsabilidades.

### Justificación

FastAPI permite exponer los contratos F4.6 sin modificar el núcleo científico.
Un solo worker evita duplicar el modelo GPU; el fallo rápido de startup permite
que un supervisor reinicie recursos inválidos, y `RUNTIME_BUSY` acota la carga
sin introducir una cola externa.

### Alternativas consideradas

- Flask: viable, pero FastAPI aporta validación y OpenAPI con menos adaptación.
- Subproceso JSONL por petición: descartado porque perdería residencia.
- Varios workers, Redis o Celery: descartados para este MVP por duplicación de
  GPU y complejidad innecesaria.

### Consecuencias

No se duplican tokenización, ranking ni coordenadas. La inferencia síncrona se
ejecuta en un thread y se limita a una petición activa; no se incorporan colas
externas, base de datos, HTTP público ni funcionalidades F5.

### Evidencia

- `backend/atlas_api/`
- `scripts/run_mvp1_api.sh`
- `tests/test_api_mvp1.py`
- `docs/MVP.md`

### Dependencias

F4.6 y sus contratos request/response.

### Pendiente

MVP.2 conectará el frontend; MVP.3 definirá el despliegue conjunto. No se aprueba
exposición pública en Internet mediante esta decisión.

## D054 — Integración web real del MVP

**Estado:** SUSTITUIDA por D055
**Componente:** MVP / frontend
**Fecha:** 2026-10-16
**Origen:** Implementación solicitada expresamente para MVP.2.

### Decisión

El frontend existente conserva JavaScript/Vite y adopta la API MVP.1 como modo
predeterminado. Leaflet representa coordenadas WGS84; la simulación queda
aislada en `?mode=demo` y nunca actúa como fallback de errores.

### Justificación

Evita una migración de framework y reutiliza el diseño responsive existente,
manteniendo separados resultados contractuales y escenarios ficticios.

### Alternativas consideradas

- Migración a React/Vue: descartada por no aportar valor al incremento.
- Mantener el SVG como mapa real: descartado porque no es una proyección
  geográfica.
- Mezclar demo y resultados reales: descartado por riesgo metodológico.

### Dependencias

MVP.1 y contratos F4.6.

### Pendiente

MVP.3 validará despliegue conjunto y navegador en un entorno con Chromium. La
fuente de teselas definitiva y sus condiciones siguen siendo configurables.

## D055 — Frontend exclusivamente conectado al recuperador real

**Estado:** ACEPTADA
**Componente:** MVP / frontend
**Fecha:** 2026-10-16
**Origen:** Petición expresa del responsable del TFG.

### Decisión

Se retira definitivamente del frontend la interfaz sintética, incluidos su
parámetro de activación, fixtures, comparación, diálogo, exportación y tests
específicos. La aplicación presenta únicamente respuestas contractuales de la
API MVP.1. D055 sustituye la parte de D054 que conservaba una interfaz sintética.

### Justificación

Una única experiencia evita confundir escenarios ilustrativos con inferencias
reales y reduce código y navegación que ya no forman parte del MVP operativo.

### Consecuencias

Los fallos del backend se muestran como errores y nunca generan candidatos
alternativos. Los parámetros antiguos de URL no modifican el comportamiento.
Las futuras funciones se incorporarán únicamente cuando exista su integración
real y sus resultados estén correctamente identificados.

## D056 — Despliegue integrado local del MVP

**Estado:** ACEPTADA
**Componente:** MVP / despliegue
**Fecha:** 2026-10-19
**Origen:** Implementación solicitada expresamente para MVP.3.

### Decisión

El despliegue final del MVP utiliza Docker Compose con dos servicios operativos:
Nginx sirve el frontend estático y actúa como proxy del mismo origen, mientras
FastAPI permanece sin puerto publicado y ejecuta un único worker con una sola
instancia residente de CrossText2Loc. El acceso host queda limitado por defecto
a `127.0.0.1:8080`.

Chromium se ejecuta en un contenedor ARM64 aislado detrás de un perfil de prueba;
no se instala en el sistema operativo de la PGX. Checkpoint, CLIP, galerías y
embeddings se montan en solo lectura y no se regeneran durante el arranque.

### Justificación

Esta composición mantiene un único origen HTTP, evita CORS abierto, no expone la
API ni los artefactos y reutiliza la imagen GPU ya validada por MVP.1. Dos
servicios y una red Compose son suficientes; no se incorporan colas, bases de
datos ni orquestadores adicionales.

### Consecuencias

El stack es reproducible en la PGX y dispone de healthchecks, smoke HTTP y prueba
visual real. Continúa siendo un servicio local experimental sin autenticación,
TLS, rate limiting ni endurecimiento para Internet. El cierre técnico no implica
validación de precisión geográfica en Madrid.

## D057 — Acceso LAN predeterminado al frontend

**Estado:** ACEPTADA
**Componente:** MVP / despliegue
**Fecha:** 2026-10-19
**Origen:** Petición expresa para acceder desde un dispositivo móvil.

### Decisión

`compose.mvp.yaml` y `scripts/run_mvp3_stack.sh` publican Nginx en `0.0.0.0:8080`
por defecto. FastAPI sigue sin publicar ningún puerto y solo es accesible por el
proxy `/api` dentro de Compose. `MVP_BIND_HOST=127.0.0.1` permite recuperar el
modo exclusivo de la PGX.

### Consecuencias

Los dispositivos de la misma LAN pueden abrir `http://IP_LOCAL:8080/`. El
operador debe usar una red de confianza y revisar firewall y aislamiento de
clientes. No se habilitan reglas de firewall, TLS ni exposición a Internet.
D057 sustituye únicamente el binding predeterminado de D056; conserva el resto
de su arquitectura y restricciones.

## D058 — Sidecar F5.1 compatible con F4.3

**Estado:** ACEPTADA
**Componente:** F5 / dataset textual
**Fecha:** 2026-10-19
**Origen:** Alcance F5.1 solicitado expresamente por el responsable del TFG.

### Decisión

Topónimos, orientación y variantes textuales se almacenan en un artefacto
content-addressed `f5-textual-variant-dataset-v1` que referencia un dataset F4.3
por `dataset_id`, SHA-256 y `query_id`. F4.3 conserva en exclusiva descripción
original, procedencia, partición y ground truth.

Cada observación F5.1 declara cuatro slots: `es_original`, `es_cartographic`,
`en_conventional` y `en_toponym_preserved`. Los derivados pueden permanecer
pendientes y no se tratan como observaciones independientes.

### Justificación

`f4-query-dataset-v1` tiene campos cerrados e identidad content-addressed.
Añadirle campos rompería los artefactos F4.3 existentes. El sidecar permite
validación cruzada y evolución versionada sin duplicar la infraestructura de
evaluación ni el ground truth.

### Consecuencias

Todas las variantes heredan ubicación, grupo y partición. La orientación es
opcional y solo puede convertirse a cardinal cuando se registra explícitamente.
F5.1 valida y resume completitud, pero no genera textos ni ejecuta inferencia.

## D059 — Preselección OSM en stand-by

**Estado:** ACEPTADA
**Componente:** F5 / alcance
**Fecha:** 2026-10-19
**Origen:** Decisión expresa del responsable pendiente de conversación con el tutor.

### Decisión

F5.1 no implementa filtros, reducción de galerías, etiquetas OSM para priorizar,
reranking, combinación de scores, fusión de coordenadas ni selección automática
entre 25 m y 50 m. El ranking exhaustivo CrossText2Loc permanece intacto.

### Consecuencias

El contrato fija `osm_preselection_status: standby_pending_tutor_decision` y
`fusion_enabled: false`. F3 podrá servir en el futuro para análisis alrededor de
candidatos únicamente tras una nueva decisión metodológica.

## D060 — Adaptador textual local-only desacoplado

**Estado:** ACEPTADA
**Componente:** F5 / transformación textual
**Fecha:** 2026-10-19
**Origen:** Alcance F5.2 solicitado expresamente por el responsable del TFG.

### Decisión

F5.2 utiliza la interfaz `TextTransformer` independiente del modelo concreto.
El adaptador inicial para `Qwen/Qwen3-8B` exige un snapshot local, revisión
explícita, `local_files_only=True`, modo no-thinking y generación sin muestreo.
No se publica un servidor LLM ni se modifica el backend del MVP.

El LLM y CrossText2Loc se ejecutan en procesos separados para no mezclar
dependencias ni cargar ambos modelos de forma permanente en la GPU. Un
`FakeTransformer` determinista queda limitado a tests y smoke técnico.

### Consecuencias

La infraestructura puede cambiar de traductor sin alterar F5.1. La ausencia del
snapshot exacto Qwen3-8B bloquea la validación real, pero no justifica descargar
pesos ni sustituirlos por otro modelo local sin decisión expresa.

## D061 — Revisión humana obligatoria de variantes automáticas

**Estado:** ACEPTADA
**Componente:** F5 / validación
**Fecha:** 2026-10-19
**Origen:** Requisitos de validación semántica F5.2.

### Decisión

Las heurísticas automáticas detectan errores estructurales, pero no garantizan
equivalencia semántica. Toda salida automática queda pendiente de revisión. Los
rankings reales solo consumen variantes `reviewed`; la excepción para variantes
`generated` se restringe a un manifiesto fake técnico.

### Consecuencias

No se incorporan silenciosamente salidas con topónimos, negaciones, números u
orientaciones alterados. Los rankings permanecen independientes y no se fusionan
scores ni coordenadas.

## D062 — Validación real Qwen3-8B en GB10

**Estado:** ACEPTADA
**Componente:** F5 / ejecución local
**Fecha:** 2026-10-19
**Origen:** Autorización expresa F5.2b para descargar y ejecutar el modelo exacto.

### Decisión

F5.2 utiliza `Qwen/Qwen3-8B` exclusivamente en la revisión
`b968826d9c46dd6066d109eabc6255188de91218`, almacenada fuera de Git. La
ejecución usa el adaptador local-only, modo non-thinking, sin muestreo y sin
fine-tuning. Otros modelos Qwen locales no se consideran sustitutos.

Qwen se cierra antes de cargar CrossText2Loc. Las variantes automáticas se
revisan mediante decisiones humanas explícitas antes de rankings reales.

### Evidencia y consecuencias

La carga real en GB10, dos lotes reproducibles de 18 variantes y 48 rankings
CrossText2Loc Top-10 completaron correctamente. Los resultados son sondas
técnicas sin ground truth; no demuestran mejora de precisión. Pesos y resultados
permanecen fuera de Git.

## D063 — Evidencia textual exacta en F5.3

**Estado:** ACEPTADA
**Componente:** F5 / extracción estructurada
**Fecha:** 2026-10-20
**Origen:** Requisitos F5.3 solicitados por el responsable.

### Decisión

Toda entidad, atributo, relación y negación F5.3 debe enlazar un substring exacto
del texto de la variante mediante span Unicode verificable. El extractor no
puede emitir coordenadas, distancias inventadas o referencias inexistentes.
Izquierda/derecha permanecen egocéntricas y una orientación no puede declararse
verificada a partir del texto.

### Consecuencias

Los outputs no se reparan silenciosamente. Un error de span, negación, referencia
o frame rechaza el record y conserva la salida raw para auditoría.

## D064 — F5.3 no apta todavía para integración automática

**Estado:** ACEPTADA
**Componente:** F5 / alcance
**Fecha:** 2026-10-20
**Origen:** Resultado del smoke real Qwen3-8B.

### Decisión

Aunque la infraestructura y la inferencia real F5.3 funcionan, Qwen3-8B no
cumplió de forma fiable el contrato estricto: la mejor campaña obtuvo 1/10
extracciones válidas. Por ello no se conecta a preselección OSM, diálogo, VLM,
API ni ranking.

### Consecuencias

El resultado se documenta como limitación experimental, no se oculta ni se
compensa relajando validadores. Una fase posterior deberá estudiar otra estrategia
de evidencia/offsets y un dataset anotado antes de integrar el componente.

## D065 — F5.3b mantiene bloqueada la integración automática

**Estado:** ACEPTADA
**Componente:** F5 / generación estructurada
**Fecha:** 2026-10-20
**Origen:** Resultado experimental F5.3b solicitado por el responsable.

### Decisión

F5.3b compara baseline, evidencia literal con offsets deterministas y JSON Schema
guiado. Los offsets solo se resuelven cuando la evidencia tiene una aparición
literal única; cero o varias coincidencias se rechazan. El validador final no se
relaja.

LM Format Enforcer 0.11.3 queda aceptado como dependencia opcional y aislada para
el experimento guiado. No se incorpora al MVP ni al entorno CrossText2Loc. La
mejor estrategia produjo 5/10 records contractualmente válidos sobre sondas
development, por lo que F5.3/F5.3b sigue sin conectarse a componentes posteriores.

### Consecuencias

La mejora estructural no se presenta como exactitud semántica. Se mantienen la
revisión humana y D064. Una evaluación futura necesita anotaciones humanas
congeladas y particiones separadas.

## D066 — Contrato textual v2 para `en_cartographic`

**Estado:** ACEPTADA
**Componente:** F5 / variantes textuales
**Fecha:** 2026-10-20
**Origen:** Alcance F5.3b solicitado expresamente.

### Decisión

`f5-textual-variant-dataset-v2` exige cinco variantes y añade
`en_cartographic`. El contrato v1 conserva exactamente cuatro; no se migran ni
reinterpretan artefactos históricos. La nueva tarea usa
`f53b-text-transform-v2`, protección de topónimos y revisión humana obligatoria.

### Consecuencias

Los rankings continúan siendo exhaustivos e independientes, sin fusión. Los
resultados observados son estabilidad sin ground truth y no demuestran que la
variante mejore precisión geográfica o extracción.

## D067 — Sidecar F5.4 de evidencia y asignación multigalería

**Estado:** ACEPTADA
**Componente:** F5 / evaluación geográfica
**Fecha:** 2026-10-20
**Origen:** Implementación F5.4 solicitada por el responsable.

### Decisión

F4.3 continúa siendo la fuente de descripción, procedencia, partición y referencia
WGS84. F5.4 añade un sidecar content-addressed para evidencia de verificación,
orientación y asignaciones independientes a los catálogos 25 m y 50 m. No se
duplica ni sustituye el evaluador geométrico F4.3.

La posición GT representa al observador. Las asignaciones se recalculan con
`assign_reference()` y distinguen punto, celda, centro y candidato recuperado.
Las variantes y rankings se enlazan por IDs y SHA-256; el GT no entra en prompts
ni retrieval.

### Consecuencias

El reporte F5.4 sirve como baseline A y reserva campos nulos para futuras
comparaciones B/C con OSM. Prefiltrado y reranking permanecen en stand-by.

## D068 — Precisión de Madrid condicionada a GT real verificado

**Estado:** ACEPTADA
**Componente:** F5 / integridad experimental
**Fecha:** 2026-10-20
**Origen:** Auditoría inicial F5.4.

### Decisión

No se calculan ni publican métricas geográficas de Madrid con sondas técnicas,
fixtures sintéticos, centros de candidato usados como supuesto observador o
referencias pendientes. Una observación evaluable debe ser humana in situ o de un
dataset existente autorizado, independiente, española, con coordenada del
observador, precisión, método y evidencia revisada.

### Consecuencias

La auditoría actual registra cero observaciones evaluables. F5.4 queda preparada
pero no produce resultados empíricos hasta recopilar y congelar GT válido.

## D069 — Panoramax como inventario y cola de revisión

**Estado:** ACEPTADA
**Componente:** F5 / evidencia fotográfica
**Fecha:** 2026-10-20
**Origen:** Auditoría y adquisición real F5.5.

### Decisión

Panoramax se utiliza mediante su catálogo STAC público para congelar metadatos y
evidencias ligeras dentro de D004. Cada item conserva coordenada de cámara,
precisión declarada o ausencia, azimut, productor, licencia, assets y hashes. La
selección espacial no usa OSM, CrossText2Loc ni contenido visual.

Todos los items comienzan `pending`. La metadata Panoramax no aprueba por sí sola
posición, orientación, descripción o licencia para F5.4. No se infiere precisión
desde decimales ni se sustituye una asignación ambigua por el candidato próximo.

### Consecuencias

Se descargan thumbnails para hasta cinco candidatos; SD requiere una decisión
concreta y HD no se usa por defecto. Commons queda como fuente suplementaria,
Mapillary bloqueada por token y KartaView sin cobertura local observada.

## D070 — Recogida propia y barrera de aprobación humana

**Estado:** ACEPTADA
**Componente:** F5 / recopilación
**Fecha:** 2026-10-20
**Origen:** Requisitos de GT verificable F5.5.

### Decisión

La vía prioritaria para Recall exacto es `human_in_situ` con múltiples lecturas
GNSS, posición del observador, precisión, fotografías, orientación evidenciada,
descripción in situ y revisión independiente. El importador F5.5 consume solo
registros `approved` cuyos ficheros existen y conservan SHA-256.

Los registros Panoramax se importan como `existing_dataset`, nunca como
`human_in_situ`. `pending` y `rejected` permanecen fuera de F4.3/F5.4.

### Consecuencias

No se ejecutan variantes o rankings hasta disponer de GT aprobado. La orientación
de cámara no se convierte automáticamente en orientación de una persona.

## D071 — Aptitud visual separada de aprobación GT

**Estado:** ACEPTADA
**Componente:** F5 / revisión humana
**Fecha:** 2026-10-20
**Origen:** Revisión visual F5.5b comunicada por el responsable.

### Decisión

La cola Panoramax v2 registra `suitable`, `limited` o `unsuitable`, observaciones
visibles y una descripción propuesta opcional sin modificar `review.status`. Una
imagen visualmente apta sigue `pending` hasta revisar licencia, posición,
precisión, correspondencia textual y criterios F5.4.

La asignación `assigned` de una celda no convierte una fotografía con escaso
contexto en muestra útil. A la inversa, una imagen rica con
`accuracy_insufficient` puede apoyar análisis visual o Haversine, pero no Recall
exacto.

### Consecuencias

Se crea una segunda cola complementaria para los cinco items restantes sin
reseleccionar por resultados del modelo. CrossText2Loc y Qwen permanecen sin
ejecutarse hasta disponer de GT aprobado.

## D072 — Benchmark `synthetic_osm` separado de GT real

**Estado:** ACEPTADA
**Componente:** F5 / benchmark sintético
**Fecha:** 2026-10-21
**Origen:** Implementación F5.5c solicitada por el responsable.

### Decisión

F5.5c puede usar centros de celdas F1 como puntos sintéticos conocidos y objetos
F3 como evidencia, siempre que declare `synthetic_osm`, no GNSS ni observación
humana. Se exige asignación inequívoca en 25 m y 50 m, evidencia revalidada contra
F3, textos sin visibilidad/orientación y revisión humana pendiente.

El benchmark usa definiciones métricas F5.4 mediante un adaptador separado y
declara `real_ground_truth=false`. Sus métricas nunca se agregan con F5.4 real.

### Consecuencias

El solapamiento OSM entre consultas y candidatos se registra como contaminación.
El conjunto no decide por sí solo prefiltrado/reranking ni sustituye observaciones
`human_in_situ`. Qwen y CrossText2Loc se ejecutarán solo en una fase posterior,
después de congelar revisión.

## D073 — Street View documental sustituye Panoramax

**Estado:** ACEPTADA
**Componente:** F5 / evidencia documental
**Fecha:** 2026-10-21
**Origen:** Decisión expresa del responsable para F5.6.

### Decisión

Panoramax se retira del flujo activo. Cinco capturas manuales Street View se
mantienen fuera de Git y se registran con SHA-256, panorama, URL, heading, pitch y
coordenada del enlace. La fuente no se considera abierta ni redistribuible.

La coordenada del enlace tiene incertidumbre desconocida y no se declara posición
de cámara verificada. Las asignaciones puntuales 25/50 m son exploratorias; no
habilitan Recall exacto. La antigua SV-02 se excluye como `SV-EXCLUDED-01` y su
PNG se elimina por quedar fuera de D004 y de ambas coberturas reales; las demás
se renumeran SV-01…SV-04 con ID histórico explícito.

### Consecuencias

F5.2/CrossText2Loc no se ejecutan hasta revisar formalmente descripciones. Si se
ejecutan después, los errores a coordenada de enlace se etiquetarán aproximados y
separados de F5.4 real y `synthetic_osm`. El código Panoramax exclusivo se elimina,
pero el historial y los artefactos locales no se borran.

## D074 — Excepción provisional F5.7 separada de F5.4

**Estado:** ACEPTADA
**Componente:** F5 / evaluación experimental
**Fecha:** 2026-10-21
**Origen:** Petición expresa de completar F5.7 antes de la revisión humana.

### Decisión

F5.7 puede ejecutar variantes Qwen pendientes de revisión y rankings
CrossText2Loc solo cuando cada salida supera controles automáticos de estructura,
fugas, hashes, negaciones y relaciones. Esta excepción no cambia el estado de la
revisión en F5.6 ni la regla general D061.

Las coordenadas de enlace se reservan para evaluación posterior al retrieval.
Los resultados se etiquetan como referencias aproximadas de incertidumbre
desconocida, con `official_f54_evaluation=false`; no se agregan a F5.4, no se
presentan como GT real y no autorizan conclusiones de superioridad.

### Consecuencias

Una variante que falle se excluye sin eliminar las demás ni convertir su ausencia
en fallo de precisión. Los rankings deben ser Top-10 exhaustivos, independientes
y completos. La revisión humana continúa pendiente para cualquier conclusión
semántica u oficial.

## D075 — Objetivo funcional de proximidad dentro del Top-10

**Estado:** ACEPTADA
**Componente:** F5 / objetivo funcional
**Fecha:** 2026-10-21
**Origen:** Decisión expresa del responsable del TFG para F5.8.

### Decisión

La aplicación priorizará que al menos una de las diez primeras ubicaciones
recuperadas esté geográficamente próxima a la posición descrita, por encima de
optimizar principalmente la primera ubicación Top-1.

El orden de métricas para analizar variantes será:

1. GeoRecall@10 a 50 m.
2. GeoRecall@10 a 100 m.
3. Recall@10 exacto.
4. Error Haversine mínimo dentro del Top-10, informando media, mediana y
   distribución.

Recall@1/5, error Top-1, latencia, coste y complejidad permanecen como métricas
secundarias. No se define una suma ponderada ni un score compuesto. Si 50 m y
100 m favorecen alternativas distintas, el compromiso se elevará al responsable
en lugar de inventar pesos.

### Justificación metodológica del uso de Top-10

El objetivo del TFG es recuperar una lista útil de ubicaciones candidatas, no
estimar una coordenada continua con precisión centimétrica. La prioridad de
GeoRecall@10 y Recall@10 se justifica por las condiciones reales del protocolo:

- CrossText2Loc se usa en transferencia zero-shot a Madrid con un checkpoint
  preentrenado en Nueva York y sin entrenamiento o fine-tuning sobre las
  descripciones humanas H01–H25;
- la salida es una celda del catálogo y su centro, no una regresión de la posición
  exacta del observador;
- las galerías de 25 m y 50 m contienen candidatos próximos y representaciones
  OSM solapadas, por lo que varias celdas vecinas pueden ser geográficamente
  plausibles aunque solo una ocupe el primer puesto;
- las referencias Street View utilizadas en las campañas exploratorias tienen
  incertidumbre desconocida y no equivalen a Ground Truth métrico validado;
- las descripciones contienen detalles visuales, orientación egocéntrica y
  nombres que no siempre aparecen en el raster OSM.

En este contexto, Recall@1 y GeoRecall@1 son especialmente sensibles a pequeños
cambios del orden, a la discretización y a candidatos visualmente similares. Una
transformación textual puede desplazar una candidata cercana entre las primeras
posiciones sin cambiar que el Top-10 contenga una solución útil. Por ello las
métricas @1 no se eliminan: se conservan para analizar la calidad de la primera
propuesta y futuras etapas de reranking, pero no actúan como criterio principal
para seleccionar variante textual o galería en el baseline actual.

Esta decisión no presupone que las diferencias @1 entre variantes sean siempre
mínimas. Establece que, mientras no exista entrenamiento específico y una
referencia más precisa, las métricas @10 proporcionan una medida más robusta y
alineada con la salida Top-K del sistema. Una futura etapa VLM de reranking sí
deberá volver a priorizar GeoRecall@1 y error Top-1, porque un reranker que
conserva los mismos diez candidatos pretende mejorar su orden, no su cobertura.

### Interpretación y consecuencias

GeoRecall@10 a 100 m es la proporción de consultas para las que al menos una de
las diez candidatas queda dentro de ese radio respecto de la referencia usada.
No significa que las diez candidatas estén dentro de 100 m, no es una
probabilidad calibrada y no garantiza rendimiento en nuevas consultas.

D075 cambia el criterio funcional con el que debe revisarse la preferencia
provisional basada en Top-1 documentada en F5.7. No selecciona idioma, no aprueba
Qwen y no autoriza cambiar frontend o backend. F5.7 aproximado, F5.5c sintético
y una futura evaluación humana seguirán separados.

## D076 — Variante textual y uso de Qwen para Top-10

**Estado:** PENDIENTE DE EXPERIMENTO
**Componente:** F5 / estrategia textual
**Fecha:** 2026-10-21
**Origen:** Auditoría F5.8 de F5.7 y F5.5c.

### Decisión pendiente

Elegir entre `es_original`, `es_cartographic`, `en_toponym_preserved` u otra
variante, y decidir si la aplicación debe cargar Qwen durante la consulta.

### Evidencia y límite

F5.7 contiene solo cuatro referencias Street View de incertidumbre desconocida;
F5.5c contiene 35 referencias geométricas precisas, pero textos derivados de OSM
y no observaciones humanas. Los resultados cambian con radio y galería. En
development sintético, `es_original` lidera GeoRecall@10 a 50 m y empata con
`es_cartographic` a 100 m al resumir descriptivamente ambas galerías. En F5.7,
`es_cartographic` ofrece el mejor compromiso a 100 m y en error mínimo Top-10,
pero cada acierto cambia la tasa en 0,25.

### Pendiente

Congelar un protocolo humano con referencias verificables dentro de D004,
separar selección y validación, revisar semánticamente las variantes y solicitar
aprobación expresa del responsable. Hasta entonces no se cambia ninguna variante
predeterminada. Véase
[PHASE58_GEORECALL_DECISION.md](PHASE58_GEORECALL_DECISION.md).

### Actualización F5.10

La consolidación humana H01–H10 mantiene D076 pendiente. `es_original` lidera o
empata GeoRecall@10 a 50 m en ambas galerías. `en_cartographic` es la candidata
Qwen propuesta para una validación independiente porque empata a 50 m en la
galería de 50 m y mejora métricas a 100 m, pero pierde aciertos en 25 m. No se
aprueba ni se integra. Criterios y protocolo:
[PHASE510_METRIC_CONSOLIDATION.md](PHASE510_METRIC_CONSOLIDATION.md).

### Evidencia H11–H25

La muestra independiente H11–H25 mejora GeoRecall@10 a 50 m con
`en_cartographic`, especialmente en la galería de 50 m, pero contiene regresiones
claras y un caso interior desfavorable. Las coordenadas de enlace y la orientación
siguen sin validación visual independiente. D076 permanece pendiente hasta revisión
metodológica expresa. Véase
[PHASE_H11_H25_EVALUATION.md](PHASE_H11_H25_EVALUATION.md).

## D077 — Retirada de capturas locales SV

**Estado:** ACEPTADA
**Componente:** F5 / minimización de datos
**Fecha:** 2026-10-21
**Origen:** Petición expresa del responsable tras completar F5.9 H01–H10.

### Decisión

Se eliminan `data/streetview/SV-01.png` a `SV-04.png` y el HTML local F5.6 que
las enlazaba. H01–H10 no usa esas imágenes y F5.7 ya consumió el dataset F5.6
materializado, no los bytes durante Qwen, retrieval o evaluación.

### Conservación histórica

Se mantienen el contrato, configuración, builder, dataset JSON, hashes, URLs,
panorama IDs y resultados F5.7 para explicar el experimento realizado. F5.6/F5.7
no se presentan como flujo visual activo ni como GT oficial. Reconstruir F5.6
requiere aportar de nuevo imágenes autorizadas mediante `--image-root`.

### Consecuencias

Los tests F5.6 usan PNG temporales sintéticos y validan software, no contenido
visual. F5.9 H01–H10 es el conjunto humano exploratorio vigente. La eliminación
reduce datos locales restringidos sin borrar la procedencia científica de los
resultados históricos.

## D078 — Dos galerías y dos modos en el MVP experimental

**Estado:** ACEPTADA
**Componente:** MVP / experimentación interactiva
**Fecha:** 2026-10-22
**Origen:** Petición expresa F5.11 del responsable.

### Decisión

El MVP ofrece una selección independiente y exclusiva de galería 25/50 m y modo
Sin LLM/Con LLM. Cada petición ejecuta exactamente una combinación y devuelve un
único Top-10, sin fusión, fallback, segunda galería o variante adicional.

- Sin LLM usa `es_original` directamente con CrossText2Loc.
- Con LLM usa provisionalmente Qwen3-8B `en_cartographic` y después una sola
  recuperación CrossText2Loc.

La transformación se valida automáticamente; un fallo produce error y nunca
activa Sin LLM de forma silenciosa. Texto original y efectivo se devuelven como
metadatos separados.

### Relación con D076

D078 habilita una herramienta experimental, no aprueba superioridad científica
ni resuelve D076. `en_cartographic` continúa siendo candidata provisional para
estudio. La selección definitiva del producto requiere validación independiente
y aprobación posterior.

### Condición operativa

Qwen y CrossText2Loc deben cargarse una vez en el lifespan de un solo worker y
ejecutarse secuencialmente bajo el mismo lock. El modo Con LLM solo se anuncia
disponible si Qwen cargó. La coexistencia GPU en la imagen unificada debe superar
`scripts/smoke_f511_joint_runtime.py`; no se recargan modelos por petición.

La condición se verificó en la GB10 con la imagen `crosstext2loc-gb10:f511`: el
smoke conjunto completó transformación y Top-10 con ambos modelos residentes, y
el smoke integrado completó las cuatro combinaciones mediante Chromium. Esta
validación cierra la viabilidad técnica F5.11, no D076.

## D079 — Bbox fotográfica Mapillary con buffer y partición

**Estado:** ACEPTADA solo para smoke aislado consumido
**Componente:** VLM / cobertura visual
**Fecha:** 2026-10-22
**Origen:** Auditoría del piloto visual Mapillary.

### Propuesta

Mantener D004 como región de estudio y ampliar únicamente la bbox de adquisición
fotográfica mediante un buffer de 100 m calculado en EPSG:25830. Consultar la
bbox resultante en una cuadrícula 2×2 y unir metadatos por `image_id`.

### Justificación

Diecinueve de los 88 candidatos Top-10 están a menos de 100 m del límite de
D004. Una consulta limitada a D004 puede omitir cámaras válidas situadas fuera.
Además, la consulta monolítica ampliada no devolvió un inventario estable: solo
347 IDs coincidían con el inventario original. Cuatro particiones bajo el límite
de 2.000 resultados congelaron 5.337 IDs sin alcanzar el máximo por celda.

El margen coincide con el mayor radio medido y su suficiencia se comprueba sobre
bordes y esquinas. No modifica candidatos, embeddings, rankings, consultas o GT.
Las cifras resultantes miden proximidad espacial, no utilidad visual. La
evidencia completa y la comparación se documentan en
[MAPILLARY_COVERAGE.md](MAPILLARY_COVERAGE.md).

### Condición de aceptación

La decisión no pasa a `ACEPTADA` sin aprobación expresa. Una futura adquisición
de imágenes requiere además revisar los términos aplicables a la aplicación y
mantener Mapillary como fuente condicionada.

## D080 — Smoke aislado de Qwen3-VL-2B

**Estado:** ACEPTADA
**Componente:** VLM / smoke local
**Fecha:** 2026-10-23
**Origen:** Autorización expresa del responsable del TFG.

### Decisión

Descargar exclusivamente `Qwen/Qwen3-VL-2B-Instruct` en la revisión
`89644892e4d85e24eaac8bacfd4f463576704203` y ejecutar un smoke aislado sobre
tres fotografías Mapillary ya anotadas. No descargar el 4B, no implementar
reranking y no modificar el baseline CrossText2Loc.

### Resultado y límite

El modelo produjo 3/3 salidas JSON contractuales en la NVIDIA GB10, con un pico
CUDA asignado de 4.479.027.712 B. Solo 1/3 grados coincidió con la equivalencia
ordinal predefinida de utilidad humana. Además, sobreafirmó como visibles
elementos que la revisión humana consideró no verificables. Se valida la
viabilidad técnica del smoke, no la calidad para integrar el verificador.

Qwen3-VL-2B permanece fuera del MVP y no se autoriza reranking. Un avance a la
Fase 3 requiere revisar prompt y evidencia sobre una fixture de desarrollo sin
usar este piloto como test ciego.

### Evaluación conservadora ampliada

La variante de prompt v2 ejecutada sobre las 24 fotografías obtuvo 19/24 JSON
válidos. La comparación descriptiva encontró 11/24 imágenes con coincidencias
sobreafirmadas y 11/24 con contradicciones injustificadas. Se adopta la categoría
B: apoyo exploratorio con revisión humana obligatoria. Esta evidencia refuerza,
no levanta, el bloqueo de integración y reranking. Véase
[PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md](PHASE_QWEN3_VL_2B_CONSERVATIVE_EVALUATION.md).

## D081 — Bloqueo de reranking y descarte tras validación atómica 2B

**Estado:** ACEPTADA
**Componente:** VLM / integridad experimental
**Fecha:** 2026-10-26
**Origen:** Criterios de aceptación ya fijados y evaluación humana de 60 pares.

### Decisión

No ejecutar H11, reranking, descarte o sustitución de candidatos con las salidas
actuales de Qwen3-VL-2B. Mantener el modelo únicamente como apoyo exploratorio
con revisión humana.

### Evidencia

La variante compacta guiada produjo 24/60 resultados utilizables, incluidos tres
abstenciones determinadas por política. Los 21 resultados del modelo aceptados
fueron `unverifiable`; no hubo ningún `supported` o `contradicted` contractual.
Treinta y seis outputs se rechazaron. Macro-F1: 0,213. Esta conducta no permite
medir ni controlar falsos descartes y queda muy lejos del requisito previo de
100 % de outputs atómicos válidos.

Detalles:
[PHASE_VISUAL_ATOMIC_VALIDATION_RESULTS.md](PHASE_VISUAL_ATOMIC_VALIDATION_RESULTS.md).

### Actualización V4

El contrato que separa decisión y explicación recuperó 60/60 veredictos válidos,
pero no detectó ninguna de las dos contradicciones humanas y produjo seis falsos
soportes. Se permite continuar investigación de soporte/abstención, pero no se
levanta el bloqueo de descarte, penalización negativa, H11 o MVP.

## D082 — Selección visual tras diagnóstico 8B

**Estado:** ACEPTADA
**Componente:** VLM / selección de modelo
**Fecha:** 2026-10-26
**Origen:** Comparación autorizada 2B/8B con contrato V4.

### Decisión

Mantener Qwen3-VL-2B como baseline operativo y Qwen3-VL-8B como candidato de
calidad para validación independiente. Ninguno se integra todavía en el MVP.

### Evidencia

El smoke 8B BF16 fue compatible con GB10. En los diez pares diagnósticos produjo
exactamente las mismas decisiones que el 2B: 4 soportes, 6 abstenciones y cero
contradicciones. El coste fue 3,98× en pico CUDA, 3,94× en carga y 2,34× en
ejecución. Véase [PHASE_QWEN3_VL_8B_DIAGNOSTIC.md](PHASE_QWEN3_VL_8B_DIAGNOSTIC.md).

### Actualización ampliada

El 8B se ejecutó posteriormente sobre 60 y 72 pares. En los 72 obtuvo 60 aciertos
frente a 54 del 2B y detectó 3/4 contradicciones, pero con cuatro consultas de
development y referencia humana asistida por Codex. Se prioriza 8B para el futuro
test independiente por calidad potencial, sin declararlo ganador definitivo.

## D083 — D004 para la campaña H26+ inicial

**Estado:** ACEPTADA
**Componente:** Madrid / evaluación independiente
**Fecha:** 2026-10-26
**Origen:** Plan H26+ y necesidad de diversidad fuera de D004.

### Decisión

Mantener D004, la galería principal de 50 m, sus `candidate_id` y los artefactos
F1–F4 actuales para la primera campaña H26–H61. Usar bloques de 150 m en
EPSG:25830, separación/exclusión objetivo de 75 m, máximo dos observaciones por
bloque y una fila o columna de guardia entre development y test.

La bbox B (`south=40.4020, west=-3.7200, north=40.4320, east=-3.6880`) permanece
documentada como fallback si el trabajo de campo demuestra diversidad ambiental
insuficiente, no como ampliación autorizada.

### Condiciones previas

- split espacial H26+ congelado antes de recoger;
- nueva revisión del alcance Mapillary.

La decisión no autoriza regenerar D004 ni ampliar Madrid. Véase
[PHASE_MADRID_EXPANSION_PROPOSAL.md](PHASE_MADRID_EXPANSION_PROPOSAL.md).

## D084 — Campaña remota Mapillary H26-H61

**Estado:** ACEPTADA
**Componente:** Evaluación remota / Mapillary
**Fecha:** 2026-10-27
**Origen:** Corrección expresa del responsable del TFG: no habrá desplazamiento,
GNSS ni fotografías propias.

### Decisión

H26-H61 conserva sus identificadores, D004, galería principal de 50 m y split
12 development/24 test, pero sustituye el supuesto presencial por referencias
remotas Mapillary. La coordenada reportada de cámara es una referencia aproximada
con precisión desconocida, no GT centimétrico. D084 sustituye para esta campaña
la prioridad presencial de D070 y la condición de observación in situ de D068;
no reinterpreta ni invalida artefactos históricos.

La selección espacial no usa rankings, salidas VLM, errores, distancia a centros
de galería ni calidad visual del candidato correcto. Referencias y verificaciones
son roles disjuntos. Otra secuencia es un requisito mínimo, seguido por SHA-256,
similitud perceptual y revisión humana cuando existan píxeles autorizados.

### Consecuencias

Las consultas sin verificación independiente cuentan como falta de cobertura y
no reutilizan su referencia. Development selecciona K y parámetros; el test se
abre una sola vez. La evaluación informa sensibilidad por umbral y sesgos de
cobertura. No se autoriza ninguna descarga nueva, DialogueBotVPR, ampliación de
Madrid ni activación del VLM en el MVP.

### Evidencia

- `docs/INDEPENDENT_H26_COLLECTION_PROTOCOL.md`
- `schemas/remote_mapillary_observation.schema.json`
- `src/tfg_phase0/remote_mapillary_campaign.py`
- `scripts/build_remote_annotation_package.py`

## D085 — Resultado geográfico VLM sobre H01-H25

**Estado:** ACEPTADA
**Componente:** VLM / evaluación geográfica
**Fecha:** 2026-10-27
**Origen:** Evaluación solicitada sobre artefactos históricos y fotografías ya
autorizadas.

### Decisión

Mantener Qwen3-VL-2B/8B, reranking y promoción fuera del MVP. H11, único caso con
Top-10 multicandidato fotografiado, no mejora distancia Top-1 ni GeoRecall@1/5/10
a 50 m con 1, 3 o 5 vistas por candidato y evidencia positiva. En tres consultas
parcialmente enlazables, ninguno de los modelos modifica esas métricas.

El 8B mejora métricas de clasificación visual en una fixture de 72 pares, pero
esa mejora no puede presentarse como mejora geográfica. No hay cobertura para
evaluar promoción desde Top-100 ni ocho imágenes. Descarte permanece no disponible.

### Consecuencias

Antes de ampliar la adquisición se propone completar únicamente H11 a ocho
vistas mediante un lote incremental de 23 imágenes, sujeto a autorización. H01-H25
continúa siendo development histórico; H26-H61 permanece cerrado.

### Evidencia

- `docs/PHASE_H01_H25_VLM_GEOGRAPHIC_EVALUATION.md`
- `scripts/evaluate_h11_multiview_counts.py`
- `scripts/evaluate_partial_visual_candidates.py`
- `results/generated/mapillary/h01-h25-vlm-geographic-v1/` (local, fuera de Git)

## D086 — Promoción multicandidato H16/H23

**Estado:** ACEPTADA
**Componente:** VLM / promoción multicandidato
**Fecha:** 2026-10-27
**Origen:** Preparación solicitada de promoción real desde Top-K sobre H16/H23.

### Decisión

Usar exclusivamente `en_cartographic + madrid-50m` del Top-100 congelado. Los
candidatos visuales se abren mediante bloques completos iguales para ambas
consultas: primero Top-20 y, si queda fijado antes de observar resultados, Top-50.
No se eligen individualmente los candidatos que el techo posterior identifica
como próximos.

Los veredictos históricos `es_original` no se reutilizan porque sus claim IDs y
hashes textuales no corresponden a la variante objetivo. Antes de inferencia se
requiere revisión humana de los claims ingleses, autorización del lote exacto y
los mismos assets para 2B/8B. Ausencia, fallo, conflicto y `unverifiable` son
neutrales; descarte y evidencia negativa siguen desactivados.

### Evidencia y bloqueo

Top-20 contiene 40 slots, 312 asociaciones, 230 IDs únicos y requiere 206 nuevas
imágenes. Top-50 acumulado requiere 379. Sin autorización y revisión de claims no
se ejecuta promoción ni se publican métricas CT2L+VLM. H16 se informa como control
interior/exterior separado.

### Actualización Top-50 predefinida

Por instrucción expresa posterior, Top-50 queda fijado como profundidad primaria
antes de observar outputs VLM; Top-20 es solo análisis secundario. Se congelan el
fixture, plan Mapillary, versiones 2B/8B, prompt V4, generación determinista,
agregación positiva, `positive_weight=0,2`, ausencia de evidencia negativa,
métricas y criterios de mejora/regresión en
`config/h16_h23_top50_experiment.json`. Los gates de revisión humana y
autorización continúan pendientes.

## D087 — Variante H16 y extractor de claims v2

**Estado:** ACEPTADA
**Componente:** VLM / claims y ranking corregidos
**Fecha:** 2026-10-27
**Origen:** Autorización expresa para corregir errores técnicos de extracción y
la traducción `retablo oscuro` → `dark choir`.

### Decisión

Conservar `en_cartographic` y todos sus artefactos v1. Crear en paralelo la
variante H16 `en_cartographic_corrected_v2`, que usa `dark altarpiece`, y ejecutar
un Top-100 nuevo con el mismo checkpoint y embeddings congelados, sin GT. H23
mantiene su texto y actúa como control de reproducibilidad.

Introducir `visual-atomic-claims-v2` con entidades por mención y asociación local
bidireccional de atributos y relaciones. V1 permanece disponible para reproducir
experimentos históricos. Claims o decisiones v1 no se atribuyen automáticamente
a v2.

### Evidencia

H16 cambia Top-10, conjunto Top-50 y orden Top-100; H23 reproduce los tres
exactamente. Por ello se generan fixture, plan Mapillary, protocolo, formulario,
revisión y visor v2 nuevos. La revisión v1 estaba completamente pendiente y se
transfieren cero decisiones.

- `docs/PHASE_H16_H23_CLAIMS_V2_CORRECTION.md`
- `schemas/visual_atomic_claims_v2.schema.json`
- `results/generated/f5/h16-h23-corrected-v2/` (local)
- `results/generated/mapillary/h16-h23-multicandidate-top50-v2/` (local)

## D088 — Reranking simétrico y fuentes visuales múltiples

**Estado:** PROPUESTA
**Componente:** VLM / reranking y fuentes visuales
**Fecha:** 2026-10-27

### Propuesta

Conservar la promoción asimétrica v1 para reproducción e introducir un reranking
Top-50 global que aplique `minmax(CT2L)+0,2×evidencia_positiva` a todos los
candidatos. Tratar Mapillary, Panoramax, KartaView y Commons mediante inventarios
separados y un contrato provider-neutral; no mezclar fuentes en el protocolo
Mapillary v2.

### Evidencia exploratoria

Con la cobertura parcial, el reranking simétrico elimina la sustitución H23 pero
eleva H16 rank 3 a Top-1 y empeora la distancia media Top-1, sin ganar GeoRecall.
Panoramax cubre cinco candidatos únicos a 100 m, todos ya cubiertos por Mapillary.
KartaView y Commons carecen de snapshots congelados y no se consideran cobertura
cero.

### Condición de aceptación

Requiere evaluación sobre cobertura completa y equilibrada, protocolo prospectivo,
licencias/inventarios por proveedor y separación estricta de variantes geométrica
y semántica. No modifica D086 ni activa el MVP.

## D089 — Adquisición adaptativa por oportunidad

**Estado:** PROPUESTA
**Componente:** VLM / adquisición adaptativa
**Fecha:** 2026-10-27

### Propuesta

Comparar adquisición fija con una variante provider-neutral que distribuya el
presupuesto por déficit de oportunidades independientes en rondas prospectivas
25/50/100 m, sin consultar píxeles, veredictos VLM, ranking modificado o GT.
Fijar límites de rondas, radio, ocho imágenes/grupos por candidato, assets, jobs
y almacenamiento. Finalizar adquisición antes de iniciar Qwen3-VL.

La adaptación por cantidad de `supported` se conserva solo como control sesgado
`chase-supported`, no elegible como estrategia principal. Candidatos bajo la
cobertura mínima hipotética conservan CT2L y no se penalizan.

### Condición de aceptación

Requiere nueva autorización, protocolo congelado, comparación pareada fija frente
a adaptativa y evaluación independiente. No modifica el plan Mapillary v2 ni sus
resultados.

## D090 — Asociación espacial cámara-celda

**Estado:** PROPUESTA
**Componente:** VLM / asociación espacial
**Fecha:** 2026-10-27

### Propuesta

Calcular en EPSG:25830 distancia cámara-centro/superficie, interior/borde,
bearing, diferencia angular y cono-celda. Mantener FOV perspectiva como hipótesis
explícita con sensibilidad 60/90/120° y conservar asociaciones ambiguas frente a
toda la galería. Usar geometría solo para priorizar dentro del reparto adaptativo
max-min, no como prueba de visibilidad.

### Evidencia exploratoria

En 99 asociaciones parciales, 21 cámaras están dentro de celda, 38 tienen cono
hipotéticamente incompatible y 40 son compatibles pero ambiguas. La selección
geométrica metadata-only mantiene 98/100 slots con 315 assets, pero 305/568
asociaciones son ambiguas y no hay inferencia nueva que demuestre mejora.

### Condición de aceptación

Requiere inventario compatible con la geometría elegida, FOV conocido o política
prospectiva, autorización y evaluación separada. No reemplaza el selector histórico
ni modifica D086/D089.

### Evidencia

- `docs/PHASE_H16_H23_MULTICANDIDATE_PROMOTION.md`
- `scripts/prepare_h16_h23_multicandidate.py`
- `results/generated/mapillary/h16-h23-multicandidate-top20-v1/` (local)

## D091 — Qwen3-VL integrado con fallback explícito

**Estado:** ACEPTADA
**Componente:** MVP / VLM
**Fecha:** 2026-10-30
**Origen:** Decisión expresa del responsable del TFG tras el cierre H16–H23.

### Decisión

Qwen3-VL permanece como componente obligatorio de la arquitectura. El MVP
incorpora un postprocesador posterior a CrossText2Loc que consume resultados VLM
precalculados con identidad de consulta, galería y ranking. La respuesta Atlas v3
separa el baseline CT2L del ranking final, el modelo, la política, la evidencia y
el motivo de fallback.

La ausencia de un artefacto compatible no fuerza cambios: produce
`fallback_baseline` y conserva el orden CT2L. La inferencia online queda detrás de
la misma interfaz y no se activa todavía por coste, residencia GPU y latencia. El
modo precalculado es funcional y evita presentar como aplicada una etapa visual
que no dispone de evidencia.

### Consecuencias

- Qwen3-VL participa realmente cuando existe un artefacto compatible.
- CT2L sigue siendo recuperador y fallback auditable.
- El contrato HTTP no presenta el score coseno como score visual ni probabilidad.
- Activar bundles en producción requiere montaje de solo lectura y validación de
  identidad; H16/H23 no se reutiliza para consultas arbitrarias.

## D092 — Reranking visual discriminativo

**Estado:** PROPUESTA
**Componente:** VLM / reranking
**Fecha:** 2026-10-30

### Propuesta

Mantener `minmax(CT2L)` y el peso positivo 0,2 como control, pero sustituir el
conteo binario bruto por evidencia trazable que descuente soporte compartido,
pondere compatibilidad espacial, anule orientación incompatible, reduzca
ambigüedad según candidatos competidores y combine secuencias independientes
mediante *noisy-or* acotado. `Unverifiable`, conflicto y falta de cobertura siguen
siendo neutrales.

La contradicción existe en el contrato, pero su peso por defecto permanece cero
hasta disponer de validación humana independiente. Las pruebas sintéticas
demuestran promoción exclusiva, neutralidad y fallback; H16/H23 solo aportan un
diagnóstico development. La aceptación científica requiere calibración en
H26–H37 y apertura única posterior de H38–H61.

## D095 — Diálogo adaptativo de hasta tres preguntas

**Estado:** ACEPTADA
**Componente:** DialogueVPR / orquestación
**Fecha:** 2026-11-04
**Origen:** BUILD autorizado para ampliar el MVP de un turno.

### Decisión

El contrato v2 admite `max_questions` entre uno y tres. Después de cada
aclaración informativa se ejecuta una recuperación CT2L exhaustiva y la siguiente
intención se selecciona desde ese ranking. El Top-20 solo forma hipótesis F3.
`literal_concatenation` es el estado canónico; la reescritura Qwen es experimental
y no interviene en turnos posteriores.

Las familias semánticas deterministas evitan preguntas equivalentes. Una
respuesta desconocida bloquea su familia, pero permite otra pregunta. Las
correcciones explícitas conservan procedencia y sustituyen claims; los conflictos
no resolubles provocan abstención. La consulta CT2L usa una política explícita de
300 tokens y registra omisiones.

### Compatibilidad y alcance

El contrato v1, su configuración `interactive_dialogue_mvp.json` y sus artefactos
no se modifican. La configuración v2 vive en
`interactive_dialogue_multiturn.json`. `max_questions=1` conserva el
límite funcional anterior. Qwen3-8B se reutiliza mediante el adaptador existente;
DialogueVPR no carga otro modelo. El punto VLM es solo una interfaz inerte y no
autoriza inferencia, fotografías ni fusión de scores. La validación de este BUILD
es CPU con dobles y no demuestra mejora geográfica.

## D096 — Evidencia visual opcional y no vinculante en DialogueVPR

**Estado:** ACEPTADA
**Componente:** DialogueVPR / VLM / procedencia
**Fecha:** 2026-11-04
**Origen:** BUILD autorizado para integración funcional CPU-first.

### Decisión

Introducir una sesión v3 aditiva y el contrato
`dialogue-visual-evidence-v1`. La selección de intención sigue dependiendo solo
del ranking CT2L y del soporte positivo F3. El proveedor visual se consulta como
máximo una vez para una intención ya seleccionada y solo ante una imagen local
autorizada, íntegra, con procedencia y relación con el observador declaradas.

Los estados `supported`, `contradicted` y `unverifiable` describen exclusivamente
lo observable en esa imagen. No son probabilidades, GT ni scores de recuperación.
Los claims visuales no se incorporan a la consulta canónica, no modifican scores,
no reordenan ni eliminan candidatos y no sustituyen respuestas humanas. Los
conflictos conservan ambas fuentes y mantienen inmutables consulta y ranking.

### Compatibilidad

La configuración v2 continúa con `vlm_enabled=false`; v1 y v2 permanecen sin
cambios. El adaptador Qwen3-VL preparado no carga modelos: requiere en el futuro
un ejecutor autorizado ya existente y se abstiene si no está inicializado. La
validación actual utiliza únicamente un proveedor fake CPU y no demuestra mejora
geográfica o calidad visual.

## D001 — Identidad del candidato
## D094 — Resultado del linaje exploratorio posterior

**Estado:** PROPUESTA
**Componente:** VLM / mejora posterior
**Fecha:** 2026-11-02

### Evidencia

Sobre H26–H37 se probaron, sin modificar Atlas v3: reponderación semántica/IDF,
contradicciones, comparación pairwise 8B, prior OSM/F3, fusión visual-OSM,
promociones OSM categóricas y multivista con claims estructurados/OCR. Ninguna
política mejora conjuntamente GeoRecall y distancia frente a Atlas v3.

El prior OSM aislado demuestra señal geográfica, pero pierde un hit GeoRecall@10
a 50 m. El pairwise tuvo 80,3 % de outputs inválidos y no mejoró. El multivista
ejecutó 7.064 jobs durante 26.127 s y tampoco añadió ganancias.

### Propuesta

Conservar Atlas v3 como política congelada. La siguiente hipótesis debe aportar
información nueva: inventario metadata-only de Commons con separación estricta
entre coordenada de cámara y objeto, o una selección Mapillary multivista de
mayor calidad/encuadre. Ambas requieren protocolo y autorización nuevos. No abrir
H38–H61 hasta una decisión expresa.

## D001 — Identidad del candidato
## D093 — Política VLM congelada tras H26–H37

**Estado:** ACEPTADA
**Componente:** VLM / calibración H26–H37
**Fecha:** 2026-10-30

### Decisión

Reservar `Qwen/Qwen3-VL-8B-Instruct` para el reranking visual final tras
DialogueVPR. No genera preguntas en el flujo objetivo: esa función corresponde
al DQ-Pilot oficial (`graysonggg/dlgpr`). Los questioners Qwen3-VL anteriores
son experimentos de desarrollo, no un reemplazo ni un fallback de DQ-Pilot.
La política previa a evaluación independiente
es reserva CT2L Top-50, agregación positiva original, β=0,1, sin penalización por
contradicción y fallback exacto al Top-10 CT2L. El gate de solapamiento es la
variante automática conservadora y se documenta como no equivalente a revisión
humana.

### Fundamento

En H26–H37 reduce la distancia Top-1 media de 382,76 m a 382,39 m, mejora una
consulta y no degrada ninguna, pero no gana GeoRecall. Top-100 ofrece mayor techo
oracle, pero tras 8.600 inferencias nuevas reproduce las mismas métricas y no
introduce ningún candidato de ranks 51–100 en Top-10. Se descarta por coste sin
beneficio observado.

### Condición de interpretación

La mejora es pequeña y pertenece a development. No se afirma mejora general
hasta evaluar una sola vez H38–H61. El test permanece sellado y requiere
autorización expresa de apertura.

## D001 — Identidad del candidato

**Estado:** ACEPTADA  
**Componente:** Catálogo  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1 y aceptación expresa del responsable del TFG.

### Contexto

El catálogo necesita una unidad estable que no dependa del nombre de una imagen,
de una tesela descargada, de un embedding concreto ni de una representación de
un modelo.

### Decisión / propuesta

Cada `candidate_id` representaría una celda de una cuadrícula geográfica. La
posición asociada sería el centro de la celda. El identificador sería
independiente de la imagen OSM, el embedding, las teselas utilizadas para el
renderizado y los Scene Graphs de GOTPR. Todos esos artefactos se relacionarían
mediante `candidate_id`.

Ejemplo de serialización compatible, todavía no fijado:

```text
MADP_G25_R003_C012
```

### Justificación

Separa la identidad geográfica de los artefactos regenerables y permite cambiar
el renderizador o el modelo sin renumerar el catálogo. CrossText2Loc asocia sus
imágenes a coordenadas, pero no define un identificador persistente para una
ciudad nueva.

### Alternativas consideradas

- Usar latitud y longitud como identificador.
- Usar el nombre de la imagen OSM.
- Usar el identificador de una tesela.
- Reutilizar `scene_id` de GOTPR.

### Consecuencias

La coordenada, los artefactos y sus hashes deberán resolverse mediante un
manifest. Cambiar la cuadrícula exigirá una nueva versión del catálogo.

### Evidencia

- [Requisitos de los modelos](DATASET_MODEL_REQUIREMENTS.md#asociación-con-coordenadas):
  CVG-Text obtiene las coordenadas del nombre del archivo y no proporciona
  `candidate_id`.
- [`evaluate.py`](../external/CVG-Text/evaluate.py#L20-L24) extrae latitud y
  longitud del nombre de la imagen.

### Dependencias

D002, D003, D004, D005, D006, D010, D011 y D012.

### Pendiente

Ninguno sobre la semántica. El número de dígitos reservado para fila y columna
se fijará al concretar el esquema físico sin cambiar esta decisión.

## D002 — Unidad métrica y sistemas de coordenadas

**Estado:** ACEPTADA  
**Componente:** Catálogo  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1 y aceptación expresa del responsable del TFG.

### Contexto

Una separación expresada directamente en grados no mantiene una distancia
uniforme. El catálogo también debe interoperar con entradas y salidas en
latitud/longitud.

### Decisión / propuesta

Construir la cuadrícula en EPSG:25830, adecuado para expresar distancias métricas
en Madrid, y transformar los centros a WGS84 (EPSG:4326). La celda sería la unidad
de cobertura del catálogo y su centro la coordenada representativa devuelta por
el recuperador.

### Justificación

Permite fijar en metros el tamaño y la separación, evitando utilizar diferencias
angulares como si fueran distancias constantes.

### Alternativas consideradas

- Generar la cuadrícula directamente en EPSG:4326.
- Tratar cada candidato solamente como un punto sin región de cobertura.
- Adoptar las teselas Web Mercator como unidad del catálogo.

### Consecuencias

El manifest deberá conservar la geometría o índices de la celda, sus coordenadas
proyectadas y el centro transformado a WGS84. El renderizado OSM podrá usar otro
CRS sin cambiar la identidad del candidato.

### Evidencia

Es una decisión de diseño del TFG; no está impuesta por CrossText2Loc ni GOTPR.
CVG-Text transforma sus puntos WGS84 a EPSG:3857 únicamente para descargar la
imagen OSM en [`download_osm_street.py`](../external/CVG-Text/download_osm_street.py#L31-L47).

### Dependencias

D001, D003, D004 y D012.

### Pendiente

Ninguno sobre EPSG:25830, la transformación a WGS84 y el centro de celda como
coordenada representativa.

## D003 — Granularidad inicial de 25 metros

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** Catálogo  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1, «Definición del catálogo de Madrid».

### Contexto

La granularidad controla el número de candidatos, el error de discretización y
el coste de generar imágenes y embeddings. CrossText2Loc no impone en el código
auditado una cuadrícula para ciudades nuevas.

### Decisión / propuesta

Probar como configuración inicial:

```text
cell_size_m = 25
spacing_m = 25
```

Debe compararse al menos con una separación de 50 m antes de adoptarse como
configuración definitiva. Se autoriza su uso provisional en el piloto, pero esa
autorización no constituye validación de que 25 m sea la mejor granularidad.

### Justificación

Una celda cuadrada de 25 m tiene una distancia máxima aproximada de 17,7 m desde
cualquier punto al centro. Ofrece una discretización fina, aunque aumenta el
número de representaciones y el solapamiento.

### Alternativas consideradas

- Cuadrícula de 50 m, de menor coste y mayor error de discretización.
- Puntos muestreados sobre la red peatonal o viaria.
- Densidad adaptativa según la estructura urbana.

### Consecuencias

Combinada con D004 produciría aproximadamente 1.224 candidatos. Esta cifra es
una estimación, no una constante: el total real dependerá de la proyección, la
regla de inclusión de bordes y la cuadrícula finalmente generada.

### Evidencia

Es una propuesta del TFG. La documentación auditada mantiene pendiente definir
qué cuenta como candidato correcto y distingue recuperación por regiones de
precisión métrica en [PROJECT.md](PROJECT.md#evaluación).

### Dependencias

D001, D002, D004, D005 y D012.

### Pendiente

Diseñar y ejecutar un experimento controlado de 25 m frente a 50 m, midiendo
recall, error geográfico, coste y sensibilidad al solapamiento. Este experimento
no debe comenzar hasta validar D007.

## D004 — Bounding box del piloto de Madrid

**Estado:** ACEPTADA  
**Componente:** Catálogo piloto  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1 y aceptación expresa para el piloto.

### Contexto

El piloto debe ser pequeño para validar el proceso sin generar Madrid completo.

### Decisión / propuesta

Utilizar exclusivamente para el piloto:

```yaml
north: 40.4200
south: 40.4120
east: -3.6990
west: -3.7090
```

La extensión aproximada es 0,75 km². No se considera la región definitiva del
TFG.

### Justificación

Permite probar el catálogo en una zona urbana céntrica y mantener limitado el
número de artefactos.

### Alternativas consideradas

- Otra bbox pequeña propuesta por el responsable del TFG.
- Madrid completo, descartado para el piloto inicial por coste y riesgo.

### Consecuencias

Con la granularidad propuesta en D003 se estiman unos 1.224 candidatos. El total
deberá calcularse y registrarse al construir la cuadrícula.

### Evidencia

Es una propuesta de diseño, no un requisito de los modelos. El proyecto ya exige
un catálogo offline limitado a una zona piloto en [PROJECT.md](PROJECT.md#obtención-automática-de-datos-y-papel-del-llm).

### Dependencias

D002, D003 y D012.

### Pendiente

La extensión final de Madrid será otra decisión. La aceptación de esta bbox no
se extiende fuera del piloto.

## D005 — Solapamiento y deduplicación de candidatos

**Estado:** ACEPTADA  
**Componente:** Catálogo  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1, «Definición del catálogo de Madrid».

### Contexto

El tamaño de una celda y el área visible en una imagen OSM son conceptos
distintos. Dos imágenes centradas en celdas vecinas pueden compartir una parte
importante del mapa.

### Decisión / propuesta

Permitir el solapamiento de footprints visuales. No eliminar candidatos por
tener imágenes visualmente similares. Eliminar únicamente duplicados de
identidad o coordenada producidos por errores de generación y registrar el
footprint real de cada imagen.

### Justificación

La similitud visual no implica que dos posiciones sean la misma ubicación. Una
deduplicación por imagen degradaría la cobertura espacial y haría depender la
geometría del catálogo del renderizador.

### Alternativas consideradas

- Eliminar imágenes casi idénticas mediante un umbral visual.
- Igualar el tamaño de celda al footprint de CrossText2Loc.
- Prohibir cualquier solapamiento.

### Consecuencias

Existirán embeddings similares para ubicaciones próximas. La evaluación deberá
usar coordenadas y tolerancias, además del identificador exacto cuando proceda.

### Evidencia

CVG-Text genera cada imagen alrededor de un punto y una ventana espacial en
[`download_osm_street.py`](../external/CVG-Text/download_osm_street.py#L55-L65);
no define una regla de deduplicación geográfica para Madrid.

### Dependencias

D003, D006 y D007.

### Pendiente

Validar el efecto del solapamiento y de la granularidad dentro del experimento
de D003. La regla de no deduplicar por similitud ya está aceptada.

## D006 — Catálogo offline para CrossText2Loc

**Estado:** ACEPTADA  
**Componente:** CrossText2Loc  
**Fecha:** 2026-10-01  
**Origen:** Arquitectura del proyecto solicitada y documentada antes de la
pregunta 1.

### Contexto

Las imágenes y sus embeddings no deben descargarse o recalcularse para cada
consulta.

### Decisión / propuesta

La relación conceptual será:

```text
candidate_id → coordenada central → imagen OSM → embedding CrossText2Loc
```

Las representaciones visuales y sus embeddings se prepararán offline. Durante la
consulta solo se codificará el texto y se comparará con los embeddings de los
candidatos preseleccionados.

### Justificación

Reduce coste y latencia, hace reproducible la galería y coincide con la
arquitectura offline solicitada para el proyecto.

### Alternativas consideradas

- Descargar OSM y recalcular embeddings para cada consulta.
- Generar únicamente representaciones de los candidatos después del filtro.

### Consecuencias

Será necesario versionar imágenes, modelo, checkpoint, preprocesamiento y
embeddings. Esta decisión no confirma todavía ningún perfil concreto de imagen.

### Evidencia

- [PROJECT.md](PROJECT.md#obtención-automática-de-datos-y-papel-del-llm) fija la
  reutilización del catálogo offline.
- [`evaluate.py`](../external/CVG-Text/evaluate.py#L36-L58) muestra
  `encode_image`, `encode_text`, normalización y producto matricial.
- [DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#embeddings-y-retrieval)
  documenta la adaptación de indexación sin modificar los pesos.

### Dependencias

D001, D007 y D012.

### Pendiente

Resolver D007 antes de generar imágenes o embeddings del piloto.

## D007 — Perfil de imagen OSM compatible con CrossText2Loc

**Estado:** PENDIENTE DE AUTORES  
**Componente:** CrossText2Loc  
**Fecha:** 2026-10-01  
**Origen:** Auditoría local de CVG-Text y pregunta 1.

### Contexto

El checkpoint solo debe evaluarse con imágenes cuyo estilo, escala, resolución y
preprocesamiento sean compatibles. El script publicado presenta una
inconsistencia entre el recorte calculado y el archivo guardado.

### Decisión / propuesta

No fijar ni generar masivamente imágenes hasta determinar:

- footprint geográfico efectivo;
- procedimiento de renderizado que produjo los raster de entrenamiento;
- zoom y escala geográfica efectivos;
- comportamiento correcto de `download_osm_street.py`.

El valor aproximado de 51,2 m inferido durante el análisis no es una decisión ni
un hecho confirmado; es una interpretación pendiente de verificar.

### Justificación

El script define `pixel_size = 0.2627`, recorte de 256 píxeles, salida prevista
de 512 píxeles y zoom 18, pero guarda `img` en vez de `img_crop`. El historial
oficial solo contiene un commit para este archivo (`bf348509...`, «Add files via
upload»), por lo que no aporta una versión anterior o una corrección. No se puede
deducir de forma inequívoca la imagen usada para entrenar el checkpoint.

Clasificación de los parámetros reconstruidos:

| Parámetro | Estado | Evidencia y límite |
|---|---|---|
| Tamaño del raster OSM del dataset: 512 × 512 | CONFIRMADO | El artículo lo declara expresamente. El script también calcula esa salida, aunque no guarda la variable redimensionada. |
| Entrada del encoder: 336 × 336 | CONFIRMADO | El artículo fija 336 × 336 y `model_loader.py` carga `ViT-L/14@336px`. |
| Conversión a RGB | CONFIRMADO | `dataset.py` abre cada imagen y aplica `convert("RGB")`. |
| Preprocesamiento del encoder propuesto | CONFIRMADO | Se usa el `preprocess` de OpenAI CLIP: resize bicúbico, center crop a 336, RGB, tensor y normalización CLIP. `requirements.txt` fija el commit de CLIP. |
| Contexto textual de 300 tokens con EPE | CONFIRMADO | Artículo y `model_loader.py:21,112-135`. |
| Zoom 18 | CONFIRMADO solo para el script publicado | `download_osm_street.py:57-65`; no demuestra por sí solo que los raster de entrenamiento se generaran exactamente con esa versión. |
| `pixel_size = 0.2627`, crop 256 y resize 512 | CONFIRMADO solo como operaciones calculadas | `download_osm_street.py:20-23,67-73`. |
| El script publicado guarda `img`, no `img_crop` | CONFIRMADO | `download_osm_street.py:74`. La dimensión efectiva depende del mosaico devuelto por `contextily`. |
| Que los autores pretendían guardar `img_crop` | INFERIBLE | Calcular y redimensionar `img_crop` para no usarlo sugiere un error, pero no prueba la intención. |
| Extensión OSM cercana a la imagen satelital | INFERIBLE | El artículo afirma que ambas extensiones son cercanas; para satélite indica 512 × 512, zoom 20 y alrededor de 0,12 m/píxel. |
| Footprint OSM exacto | NO DETERMINABLE | El artículo no da una medida y el script contradice su recorte con la variable guardada. |
| Escala OSM exacta de entrenamiento | NO DETERMINABLE | `pixel_size`, zoom, bbox, crop y salida guardada no forman un procedimiento inequívoco. |
| Valor de aproximadamente 51,2 m | NO CONFIRMADO | Es una derivación de una interpretación de `dis` en Madrid, no una propiedad publicada del dataset. |

Perfil provisional incompleto: raster OSM centrado en la coordenada, almacenado
en 512 × 512 y transformado después con el preprocesamiento oficial de
CLIP-L/14@336. No se fija todavía el footprint ni se autoriza la generación
masiva. El zoom 18 del script solo puede ensayarse en una fixture y compararse
con una muestra oficial.

### Alternativas consideradas

- Corregir directamente la línea de guardado y asumir que expresa la intención.
- Reproducir la salida literal del script publicado.
- Elegir una escala propia para Madrid.

Ninguna se adopta sin evidencia adicional.

### Consecuencias

D003 y la generación del catálogo visual permanecen condicionadas. Las imágenes
de prueba deberán etiquetarse como no confirmadas hasta resolver esta decisión.

### Evidencia

- [`download_osm_street.py`](../external/CVG-Text/download_osm_street.py#L20-L23)
  declara los tamaños.
- [`download_osm_street.py`](../external/CVG-Text/download_osm_street.py#L57-L74)
  descarga, recorta y redimensiona, pero guarda la variable original.
- [DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#imágenes-osm)
  documenta la discrepancia.
- El [artículo oficial](https://arxiv.org/html/2412.17007v2) declara raster OSM
  de 512 × 512, entrada de modelo de 336 × 336 y contexto de 300 tokens.
- [`requirements.txt`](../external/CVG-Text/requirements.txt) fija OpenAI CLIP
  en el commit `dcba3cb2e2827b402d2701e7e1c7d9fed8a20ef1`, cuyo preprocesamiento está
  por tanto determinado.
- Repositorio auditado en el commit
  `6910d2747a94fbe985309bde60cd4732bcbbf50f`.

### Dependencias

D003, D005, D006, D012 y D013.

### Pendiente

Comparar con una muestra oficial y preguntar a los autores si los raster de
entrenamiento se generaron guardando `img` o `img_crop`, además de su footprint,
zoom y escala efectivos. No interpretar una respuesta parcial como confirmación
de todos los parámetros.

## D008 — Separación inicial de OSM y satélite

**Estado:** ACEPTADA  
**Componente:** Satélite  
**Fecha:** 2026-10-01  
**Origen:** Arquitectura solicitada y regla expresa al crear este registro.

### Contexto

CVG-Text admite seleccionar distintas fuentes de imagen, pero el código auditado
no demuestra una fusión automática de sus embeddings para la adaptación de
Madrid.

### Decisión / propuesta

OSM y satélite serán modalidades independientes inicialmente:

```text
candidate_id
├── osm_embedding
└── satellite_embedding
```

No se asumirá que se pueden mezclar imágenes o embeddings sin una estrategia
explícita.

CrossText2Loc con OSM será la modalidad inicial del MVP. Satélite queda pospuesto
como extensión experimental y no bloquea el MVP.

### Justificación

Permite evaluar cada modalidad con su configuración y evita atribuir al modelo
una fusión que no aparece en el pipeline auditado.

### Alternativas consideradas

- Concatenar embeddings.
- Promediar embeddings.
- Combinar imágenes antes del encoder.
- Fusionar rankings o puntuaciones.

Estas alternativas pasan a D009.

### Consecuencias

Cada artefacto deberá indicar modalidad, modelo, checkpoint y preprocesamiento.
El MVP puede construirse solo con OSM.

### Evidencia

[`zeroshot.py`](../external/CVG-Text/zeroshot.py#L40-L45) selecciona un directorio
distinto según `img_type` (`sat`, `osm` o `stv`).

### Dependencias

D009, D012 y D014.

### Pendiente

Ninguno para la separación inicial. El proveedor y uso de satélite siguen
pendientes por separado.

## D009 — Estrategia de combinación OSM–satélite

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** Satélite  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1, «Definición del catálogo de Madrid».

### Contexto

Una modalidad adicional solo se justifica si aporta información y puede usarse
con permisos adecuados.

### Decisión / propuesta

No elegir todavía una técnica de fusión. Si se incorpora satélite, comparar sus
resultados independientes con alternativas explícitas de combinación de scores
o rankings.

### Justificación

La fusión no está especificada por el código auditado y puede alterar la escala
de las puntuaciones.

### Alternativas consideradas

- Fusión temprana de imágenes o características.
- Fusión tardía de scores.
- Fusión de rankings.
- Mantener modalidades como baselines independientes.

### Consecuencias

Los índices y resultados de cada modalidad deben poder evaluarse por separado.

### Evidencia

D008 y la selección exclusiva de modalidad en
[`zeroshot.py`](../external/CVG-Text/zeroshot.py#L40-L45).

### Dependencias

D008, D012 y las decisiones de proveedor y permisos.

### Pendiente

Elegir proveedor y perfil permitido; después diseñar el experimento de fusión.

## D010 — Independencia entre candidatos y scenes de GOTPR

**Estado:** ACEPTADA  
**Componente:** GOTPR  
**Fecha:** 2026-10-01  
**Origen:** Evidencia de la auditoría local y regla expresa al crear este
registro.

### Contexto

GOTPR identifica grafos mediante `scene_id`, pero no publica el constructor
geográfico necesario para demostrar que una scene equivale a una celda del
catálogo de Madrid.

### Decisión / propuesta

`candidate_id` y `scene_id` serán identificadores distintos. No se asumirá que
una celda de 25 m equivale a una scene de GOTPR.

### Justificación

Evita fijar una equivalencia espacial no respaldada por código o documentación y
permite mantener estable el catálogo si las scenes tienen otra extensión.

### Alternativas consideradas

- Usar `scene_id` como `candidate_id`.
- Crear exactamente una scene por celda.

Ambas quedan descartadas mientras falte el proceso oficial de generación.

### Consecuencias

La integración, si resulta reproducible, necesitará una relación explícita entre
candidatos y scenes.

### Evidencia

- [`scene_graph.py`](../external/GOTPR/scene_graph.py#L46-L65) conserva
  `scene_id` en cada grafo.
- [DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#datos-publicados-y-límites-de-reproducibilidad)
  documenta que no se encontró el generador OSM→Scene Graph.
- Repositorio auditado en el commit
  `4d6d12582ec51228d0a78438deaa4b1e2b349e52`.

### Dependencias

D001, D011 y D012.

### Pendiente

Ninguno sobre la separación de identificadores. La integración concreta depende
de D011.

## D011 — Asociación entre candidatos y scenes de GOTPR

**Estado:** PENDIENTE DE AUTORES  
**Componente:** GOTPR  
**Fecha:** 2026-10-01  
**Origen:** Auditoría local de GOTPR y pregunta 1.

### Contexto

No se conoce la geometría exacta de las scenes ni su asociación oficial con
coordenadas. Por ello no puede fijarse una correspondencia uno-a-uno.

### Decisión / propuesta

Reservar conceptualmente una relación:

```text
candidate_id ↔ 0..N scene_id
```

La cardinalidad y la regla espacial no quedan decididas. No se generarán Scene
Graphs de Madrid hasta conocer el proceso oficial o adoptar explícitamente una
alternativa experimental incompatible con el checkpoint publicado.

### Justificación

Una scene podría cubrir varias celdas y una celda podría intersectar varias
scenes. Forzar una correspondencia introduciría una geometría inventada.

### Alternativas consideradas

- Contención del centro del candidato.
- Intersección de geometrías.
- Proximidad entre centroides.
- Correspondencia uno-a-uno.

### Consecuencias

Los campos GOTPR permanecerán vacíos o con estado `pending` en el manifest. La
ausencia de GOTPR no bloquea el MVP basado en CrossText2Loc.

### Evidencia

- [`scene_graph.py`](../external/GOTPR/scene_graph.py#L46-L120) consume grafos ya
  estructurados.
- [`scene_graph_candidates_extraction.py`](../external/GOTPR/scene_graph_candidates_extraction.py#L8-L75)
  indexa grafos existentes y devuelve sus identificadores, pero no los construye
  desde OSM.
- [DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#datos-publicados-y-límites-de-reproducibilidad)
  recoge los límites de reproducción.

### Dependencias

D010 y D012.

### Pendiente

Solicitar a los autores la generación de Scene Graphs, geometría de scenes,
asociación `scene_id`–coordenadas y compatibilidad del checkpoint con Madrid.

## D012 — Manifest versionado del catálogo

**Estado:** ACEPTADA  
**Componente:** Dataset  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 1 y aceptación expresa del responsable del TFG.

### Contexto

El catálogo necesita una relación reproducible entre su geometría y artefactos
regenerables o todavía no disponibles.

### Decisión / propuesta

Mantener un manifest versionado con la relación:

```text
candidate_id
→ grid
→ coordenadas
→ imagen OSM
→ embedding OSM
→ imagen/embedding satelital opcional
→ scene/representación GOTPR opcional
```

El manifest registraría como mínimo versión del catálogo, bbox, CRS, versión o
fecha de OSM, modelo, checkpoint, preprocesamiento y hashes cuando corresponda.
Los valores desconocidos usarían `null` y un estado explícito como `pending`, no
valores inferidos.

### Justificación

Separa metadatos e identidad de los ficheros físicos y permite reproducir qué
datos y transformaciones produjeron cada representación.

### Alternativas consideradas

- Codificar todos los metadatos en nombres de archivo.
- Mantener manifests independientes sin una clave común.
- Depender exclusivamente de una base de datos de embeddings.

### Consecuencias

Los índices deberán conservar su correspondencia de filas con `candidate_id`.
Los esquemas concretos y formatos físicos todavía deben decidirse antes de
implementar.

### Evidencia

- [DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#asociación-con-coordenadas)
  ya exige relacionar identificador, coordenadas, imagen y generación.
- [PROJECT.md](PROJECT.md#obtención-automática-de-datos-y-papel-del-llm) exige
  registrar cobertura, fuentes y transformaciones.

### Dependencias

D001–D011.

### Pendiente

Definir el formato físico y cerrar los campos dependientes de los perfiles de
los modelos. El uso del manifest y su contenido mínimo ya están aceptados.

## D013 — Checkpoint CrossText2Loc provisional para el MVP

**Estado:** PENDIENTE DE AUTORES  
**Componente:** CrossText2Loc  
**Fecha:** 2026-10-01  
**Origen:** Revisión del código, artículo y repositorio oficial de checkpoints.

### Contexto

Los autores publican tres checkpoints OSM específicos por ciudad. No publican un
checkpoint conjunto de las tres ciudades ni uno entrenado para Madrid.

### Decisión / propuesta

Usar como primera opción provisional del MVP:

```text
long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth
```

El encoder asociado es OpenAI CLIP `ViT-L/14@336px`, cargado en el repositorio
como `CLIP-L/14@336`, con Expanded Positional Embedding y contexto de 300 tokens
al ejecutar con `--expand`.

### Justificación

Es un checkpoint de la modalidad OSM, está publicado y es directamente cargable
por el pipeline oficial. Entre los tres pesos OSM publicados obtiene el mayor
R@1 en su propia ciudad: Nueva York 59,08, frente a Brisbane 46,08 y Tokio 34,33.
Nueva York es además el dominio publicado más próximo a Madrid por carácter
urbano y uso principal de alfabeto latino. Esta última comparación es una
inferencia de transferencia, no un resultado experimental.

### Alternativas consideradas

- Brisbane OSM: publicado y reproducible, pero entrenado en un entorno descrito
  por el artículo como más suburbano y con menor R@1 OSM.
- Tokio OSM: publicado, pero el artículo identifica el idioma japonés como una
  dificultad para CLIP y presenta el menor R@1 OSM.
- CLIP base sin fine-tuning de CrossText2Loc: más genérico, pero no reproduce el
  método ni sus resultados OSM publicados.

### Consecuencias

Se podrá preparar una validación mínima con el mismo encoder y preprocesamiento,
pero no descargar el peso ni construir el catálogo completo hasta cerrar D007.
El nombre del archivo no demuestra rendimiento fuera de Nueva York.

### Evidencia

- [`scripts/evaluate.sh`](../external/CVG-Text/scripts/evaluate.sh) identifica el
  checkpoint OSM de Nueva York y `CLIP-L/14@336 --expand`.
- [`model_loader.py`](../external/CVG-Text/model_loader.py#L21-L43) carga
  `ViT-L/14@336px` y amplía posteriormente el contexto a 300 tokens.
- El [repositorio oficial de pesos](https://huggingface.co/CVG-Text/CrossText2Loc/tree/main)
  publica los tres checkpoints OSM; el de Nueva York ocupa aproximadamente
  1,71 GB.
- La [Tabla 2 del artículo](https://arxiv.org/html/2412.17007v2) informa R@1 OSM
  59,08 para Nueva York, 46,08 para Brisbane y 34,33 para Tokio sin ERM.

### Dependencias

D006 y D007.

### Pendiente

Esperar la recomendación de los autores sobre el checkpoint más razonable para
transferencia *zero-shot* a Madrid. Después habrá que validar que el peso carga
sin claves incompatibles, reproducir una evaluación oficial pequeña y medir la
transferencia a una muestra de Madrid. Si falla por dominio, se compararán los
tres checkpoints OSM bajo el mismo protocolo. Este pendiente no bloquea el
diseño del catálogo ni de la preselección, pero sí la evaluación definitiva de
CrossText2Loc en el MVP.

## D014 — Satélite pospuesto fuera del MVP

**Estado:** ACEPTADA  
**Componente:** Satélite  
**Fecha:** 2026-10-01  
**Origen:** Decisión expresa de posponer la modalidad satelital.

### Contexto

El proveedor debe permitir uso académico, almacenamiento local, procesamiento
con modelos externos, embeddings derivados, publicación de resultados y
reproducción. No se ha confirmado que Google Satellite permita todo ese flujo.

### Decisión / propuesta

Posponer satélite y no descargar imágenes. Priorizar posteriormente fuentes
abiertas o con condiciones claras para investigación reproducible. Google
Satellite solo podrá considerarse si sus términos autorizan expresamente el flujo
completo.

### Justificación

Satélite no es necesario para el MVP CrossText2Loc+OSM y una elección prematura
podría impedir almacenar o publicar los artefactos experimentales.

### Alternativas consideradas

- Google Satellite.
- Proveedores comerciales con licencia académica.
- Fuentes abiertas de observación terrestre.

No se selecciona todavía ninguna.

### Consecuencias

Los campos satelitales del manifest permanecerán `null` o `pending`. D009 no se
ejecutará hasta resolver proveedor, licencia y perfil de imagen.

### Evidencia

[LICENSES_AND_PERMISSIONS.md](LICENSES_AND_PERMISSIONS.md) ya impide asumir que
Google autoriza caché, embeddings derivados o redistribución para este TFG.

### Dependencias

D008, D009 y D012.

### Pendiente

Ninguno respecto a su exclusión del MVP. La incorporación futura depende de
D015 y D009.

## D015 — Proveedor y licencia para imágenes satelitales

**Estado:** PENDIENTE DE VALIDACIÓN  
**Componente:** Satélite  
**Fecha:** 2026-10-01  
**Origen:** Condición expresa para reconsiderar la modalidad satelital.

### Contexto

La decisión D014 pospone la modalidad, pero una extensión futura necesita
identificar una fuente legal y técnicamente reproducible.

### Decisión / propuesta

No seleccionar proveedor todavía. La futura comparación priorizará fuentes
abiertas y exigirá permisos claros para uso académico, almacenamiento local,
procesamiento mediante modelos externos, embeddings derivados, publicación de
resultados y reproducción. Google Satellite solo podrá utilizarse si sus términos
autorizan expresamente todo ese flujo.

### Justificación

La disponibilidad de una API o de imágenes visibles no implica permiso para
cachearlas, procesarlas y conservar derivados.

### Alternativas consideradas

- Google Satellite.
- Proveedores comerciales con licencia académica.
- Fuentes abiertas de observación terrestre.

### Consecuencias

No se descargarán imágenes satelitales ni se ejecutará D009 hasta resolver esta
decisión. No bloquea el MVP.

### Evidencia

[LICENSES_AND_PERMISSIONS.md](LICENSES_AND_PERMISSIONS.md) documenta que no se
pueden asumir permisos de almacenamiento, procesamiento o redistribución para
Google Satellite.

### Dependencias

D008, D009, D012 y D014.

### Pendiente

Investigar proveedores y verificar sus términos o conseguir autorización
escrita.

## D016 — Licencia de los artefactos publicados por CVG-Text

**Estado:** PENDIENTE DE AUTORES  
**Componente:** Licencias  
**Fecha:** 2026-10-01  
**Origen:** Cierre provisional de la pregunta 2.

### Contexto

La información publicada no permite atribuir inequívocamente una licencia a
todos los checkpoints y datos de CVG-Text que podría utilizar el TFG.

### Decisión / propuesta

Solicitar a los autores las condiciones aplicables a los pesos y datos. Mientras
llega la respuesta, se permite continuar el diseño, pero no se presupone permiso
para redistribuir checkpoints, imágenes o derivados.

### Consecuencias

No bloquea el diseño ni una auditoría local. Debe resolverse antes de publicar o
redistribuir artefactos y antes de afirmar que el experimento es reproducible por
terceros bajo unas condiciones concretas.

### Dependencias

D006, D007 y D013.

### Pendiente

Respuesta de los autores de CVG-Text.

## D017 — Contrato del LLM como parser geográfico

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Contexto

La salida libre de un LLM no es una interfaz segura ni reproducible para
consultar OSM. Tampoco corresponde al LLM conocer el inventario de
`candidate_id` ni producir consultas ejecutables.

### Decisión / propuesta

El LLM solo transformará la descripción y la zona proporcionada en un JSON
validado contra un esquema cerrado y versionado. Extraerá objetos, atributos,
relaciones, distancias, orientación, negación, evidencia textual e
incertidumbre. No emitirá Overpass QL, etiquetas OSM arbitrarias, coordenadas
inventadas ni identificadores de candidatos.

Todos los proveedores y modelos se integrarán detrás de la misma interfaz y
deberán producir este mismo JSON Schema. La zona deberá proceder del usuario o
de la configuración del catálogo. Si no
existe, se usará explícitamente la región configurada; nunca se inferirá una bbox
como hecho sin registrar esa inferencia.

### Justificación

Separa una etapa probabilística de las operaciones geográficas deterministas,
permite validar y repetir cada ejecución y evita ejecutar texto generado como
consulta.

### Evidencia

- SPOT demuestra la utilidad de convertir lenguaje natural en una
  representación geográfica estructurada antes de consultar OSM, pero su YAML,
  su modelo ajustado y su backend PostGIS no son requisitos de CVG-Text ni de
  GOTPR.
- CrossText2Loc recibe directamente la descripción en su encoder de texto; la
  representación estructurada es un componente de integración propio y no
  sustituye ese texto.

### Consecuencias

La descripción original continuará llegando intacta al recuperador. El JSON se
usará exclusivamente para preselección, explicabilidad y fases posteriores.

### Pendiente

La elección posterior de proveedor/modelo LLM se realizará sin cambiar este
contrato y se registra por separado en D026.

## D018 — Compilación controlada de conceptos a OSM

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Decisión / propuesta

Un enriquecedor determinista convertirá los tipos y atributos canónicos del JSON
en alternativas de etiquetas OSM procedentes de un vocabulario permitido,
versionado y revisable. Un compilador posterior generará filtros para el índice
local o una consulta Overpass equivalente. Las alternativas de etiquetado de un
mismo concepto se combinarán como unión; no se confiará en que el LLM conozca el
esquema de etiquetado real de OSM.

Cada pista quedará clasificada como:

- `hard`: explícita, cartografiable, estable y con una relación espacial segura;
- `soft`: útil para puntuar, pero no segura para excluir;
- `visual_only`: color, material visible, estado transitorio u otra información
  que OSM no representa de forma fiable.

La confianza numérica del LLM solo ordenará relajaciones y contribuciones al
score; no bastará por sí sola para convertir una pista en filtro duro. En el MVP,
las negaciones y las relaciones egocéntricas sin orientación conocida nunca
serán filtros duros.

### Justificación

OSM admite múltiples esquemas para conceptos similares y tiene cobertura
incompleta. Esta separación reduce alucinaciones de etiquetas y falsos negativos.

### Evidencia

SPOT utiliza agrupaciones semánticas de etiquetas OSM y documenta la
inconsistencia del etiquetado como dificultad. Overpass combina filtros de
etiqueta y operaciones espaciales, pero no resuelve por sí mismo la equivalencia
semántica entre expresiones y etiquetas.

### Dependencias

D017.

### Pendiente

Construir y revisar el vocabulario inicial del piloto sin pretender cubrir todo
OSM.

## D019 — Fuente reproducible de OSM para la preselección

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3, arquitectura offline y aceptación expresa del
responsable del TFG.

### Decisión / propuesta

La preselección ordinaria consultará el mismo snapshot OSM local y versionado
con el que se creó el catálogo. Overpass se utilizará para adquisición,
prototipado o recuperación controlada y cacheada cuando falte información, no
como dependencia obligatoria en cada consulta de usuario.

El compilador tendrá una representación intermedia común y adaptadores para el
índice geoespacial local y para Overpass QL. Una respuesta de Overpass será
evidencia OSM; los `candidate_id` se obtendrán después al intersectarla con el
manifest del catálogo.

### Justificación

Evita que cambios de OSM, límites de servicio o fallos de red alteren el
experimento. Overpass devuelve elementos y geometrías OSM, no identificadores de
nuestro catálogo.

### Dependencias

D001, D004 y D012.

### Pendiente

Elegir durante la implementación el índice local mínimo compatible con los
volúmenes del piloto.

## D020 — Preselección progresiva y fallback

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Decisión / propuesta

La preselección seguirá niveles reproducibles de estricto a relajado. Empezará
con la zona y las anclas OSM más fiables; incorporará tipos y proximidades como
score; si devuelve menos del mínimo, ensanchará radios y retirará, de menor a
mayor confianza, las condiciones no esenciales. Si todavía no hay resultados,
devolverá todos los candidatos de la zona declarada.

Si hay demasiados resultados, conservará los de mayor score con desempate
estable por `candidate_id`. Nunca ampliará silenciosamente la zona indicada. Una
zona inválida o ajena al catálogo producirá un error explícito, no un fallback
global.

### Justificación

El objetivo prioritario es no eliminar la ubicación correcta por información
OSM ausente, interpretación imperfecta o tolerancias demasiado estrictas.

### Consecuencias

La preselección es un acelerador y una fuente de evidencia, no el localizador
final. CrossText2Loc seguirá puntuando la descripción original frente a los
embeddings de los candidatos retenidos.

### Dependencias

D017–D019.

### Pendiente

Validación experimental de los parámetros de D021.

## D021 — Parámetros cuantitativos de preselección

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3.

### Propuesta inicial

Para el piloto se ensayarán como punto de partida:

- mínimo 100, objetivo 250 y máximo 500 candidatos, acotados siempre por el
  número disponible en la zona;
- radios semánticos iniciales de 25 m para `adjacent`, 100 m para `near` y
  250 m para `nearby`;
- relajación de radios por factores 1, 2 y 4, sin salir de la zona;
- tolerancia inicial de ±50 % para distancias expresadas como aproximadas;
- límites de complejidad del JSON y de la consulta todavía por fijar.

### Justificación

Son valores nuestros, no parámetros oficiales de CrossText2Loc, GOTPR ni OSM.
Sirven para iniciar un barrido que mida conjuntamente retención y reducción.

### Alternativas consideradas

- No preseleccionar en el piloto y recuperar sobre todo el catálogo.
- Aplicar una intersección estricta de todas las pistas.
- Elegir un único radio universal.

La primera será el baseline; las dos últimas elevan el riesgo de falsos
negativos.

### Dependencias

D003, D004 y D020.

### Pendiente

Validar tamaños, radios, tolerancias, pesos, umbrales de confianza, estrategia de
desempate y niveles de relajación con ejemplos que tengan ground truth.

## D022 — Correspondencia geométrica entre OSM y candidatos

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Decisión / propuesta

Los objetos recuperados de OSM se vincularán a candidatos mediante predicados
geométricos sobre el centro y la celda de D001. Las distancias se calcularán en
EPSG:25830 contra la geometría más próxima del objeto, no contra el centro
devuelto por `out center`. Para áreas se admitirán contención e intersección;
para proximidad, distancia mínima. El resultado siempre se intersectará con los
`candidate_id` existentes en el manifest.

### Justificación

El centro de una geometría OSM puede no representar su borde cercano e incluso
quedar fuera de un polígono cóncavo. La métrica proyectada mantiene coherencia
con la cuadrícula aceptada.

### Dependencias

D001, D002, D012 y D019.

### Pendiente

Comparar durante el experimento distancia desde el centro frente a
intersección/buffer de la celda.

## D023 — Trazabilidad de la preselección

**Estado:** ACEPTADA  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Decisión / propuesta

Cada ejecución registrará como mínimo: versión del esquema y prompt; modelo y
configuración del LLM; texto e idioma o su hash cuando proceda; salida original
y validada; versión del vocabulario OSM; snapshot y bbox; consultas o hash de
consulta; caché; niveles y parámetros de relajación; errores; número de
candidatos por nivel; score, razones y lista final de `candidate_id`.

### Consecuencias

Será posible explicar por qué se retuvo o descartó un candidato y repetir la
preselección con el mismo estado de datos.

### Dependencias

D012 y D017–D022.

## D024 — Idioma y traducción

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** LLM / preselección  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3.

### Decisión / propuesta

Conservar siempre la descripción original y su idioma. El LLM producirá
conceptos canónicos independientes del idioma. Cualquier traducción se guardará
como artefacto derivado con modelo y versión, nunca sobrescribirá el original y
se comparará experimentalmente con el uso directo del texto.

La elección del texto que recibe CrossText2Loc es un experimento distinto de la
normalización usada para consultar OSM.

### Pendiente

Comparar español original, traducción al inglés y, si el modelo elegido lo
permite, extracción multilingüe directa.

## D025 — Métricas de la preselección

**Estado:** ACEPTADA  
**Componente:** Evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 3 y aceptación expresa del responsable del TFG.

### Decisión / propuesta

Medir por muestra y de forma agregada:

- retención del candidato ground truth y retención dentro de los umbrales de
  distancia acordados;
- error oráculo antes y después de filtrar;
- tamaño del conjunto y razón de reducción;
- tasa de resultado vacío antes del fallback y tasa/tipo de fallback;
- cobertura de pistas mapeables a OSM;
- latencia, errores y aciertos de caché.

Estas son métricas adicionales del TFG para evaluar la preselección; no se
atribuyen a CrossText2Loc ni a GOTPR.

### Dependencias

D020–D024 y el futuro dataset de evaluación.

### Pendiente

Fijar los umbrales de distancia y el protocolo de agregación junto con el módulo
de evaluación.

## D026 — Independencia del proveedor y modelo LLM

**Estado:** ACEPTADA  
**Componente:** LLM  
**Fecha:** 2026-10-01  
**Origen:** Aceptación expresa al cerrar la pregunta 3.

### Decisión / propuesta

El sistema expondrá una interfaz de LLM independiente del proveedor. Toda
implementación deberá aceptar la misma entrada y producir el JSON Schema de
D017, validado antes de continuar. Ningún identificador, formato o SDK de un
proveedor formará parte del contrato de dominio.

La selección posterior se basará en compatibilidad con salida estructurada o
JSON Schema, calidad de extracción, reproducibilidad, latencia y coste. Cambiar
de modelo no deberá modificar las reglas concepto→OSM de D018.

### Consecuencias

Se podrán comparar proveedores con las mismas muestras y sustituir uno sin
reescribir el compilador geográfico. El nombre, versión, configuración y salida
original del modelo utilizado se registrarán conforme a D023.

### Dependencias

D017, D018 y D023.

### Pendiente

Elegir modelo y proveedor antes de ejecutar el componente, sin acoplar a ellos
el diseño.

## D027 — Separación entre catálogo y dataset de evaluación

**Estado:** ACEPTADA  
**Componente:** Dataset / evaluación  
**Fecha:** 2026-10-01  
**Origen:** Requisito expreso de la pregunta 4 y arquitectura ya documentada.

### Decisión / propuesta

El catálogo de referencia contendrá los candidatos sobre los que se busca y sus
artefactos. El dataset de evaluación contendrá consultas independientes,
coordenadas reales y procedencia. Una ubicación evaluada puede estar cubierta
por el catálogo, pero su descripción y su ground truth no se usarán para crear,
entrenar o ajustar los recuperadores ni para centrar la búsqueda.

### Consecuencias

El dataset de evaluación referenciará versiones del catálogo, pero no duplicará
sus imágenes, embeddings o grafos. Los fallos de cobertura o preselección
contarán en la evaluación y no se corregirán retrospectivamente.

### Dependencias

D001, D004, D006 y D012.

## D028 — Origen de las descripciones del MVP

**Estado:** ACEPTADA  
**Componente:** Dataset de evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

Usar una combinación con funciones separadas:

- descripciones manuales controladas y ejemplos sintéticos, claramente
  etiquetados, solo para smoke tests y desarrollo;
- descripciones humanas recogidas *in situ* como fuente principal del test
  final;
- datasets existentes únicamente para verificar adaptadores o reproducir sus
  protocolos, no como sustituto del test de Madrid;
- descripciones VLM solo como ablación futura, si la fuente de imágenes y sus
  permisos están resueltos.

Las personas describirán lo que observan sin ver OSM, imágenes del catálogo,
`candidate_id`, rankings ni respuestas del sistema. Las instrucciones y el
consentimiento/licencia del texto se versionarán.

### Justificación

La recogida humana es más costosa, pero mide el escenario objetivo y evita que
el generador copie directamente etiquetas OSM. Los ejemplos controlados son
útiles para depurar, pero no estiman por sí solos el rendimiento con usuarios.

### Pendiente

Preparar instrucciones y revisar requisitos éticos, de consentimiento y de
protección de datos antes de recoger observaciones. El origen metodológico está
aceptado; el tamaño y la partición siguen en D029.

## D029 — Tamaño y partición inicial del conjunto

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** Dataset de evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Propuesta inicial

Usar aproximadamente 50 localizaciones y dos descripciones independientes por
localización, es decir, unas 100 consultas:

- desarrollo: 15 localizaciones y unas 30 descripciones;
- test final: 35 localizaciones y unas 70 descripciones.

La partición será por `location_id`, nunca por descripción, para impedir que la
misma localización aparezca en desarrollo y test. La selección será previa a los
resultados y estratificada por subzona, densidad y tipos de entorno.

### Justificación

Es una escala viable para un TFG y permite más de una formulación por ubicación,
pero no garantiza por sí sola potencia estadística suficiente para diferencias
pequeñas.

### Pendiente

Validar esfuerzo de recogida, diversidad, número de participantes y precisión
de los intervalos. Informar intervalos de confianza y evitar conclusiones fuertes
si la muestra resulta pequeña.

## D030 — Ground truth geográfico y asignación a candidato

**Estado:** ACEPTADA  
**Componente:** Ground truth  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

El ground truth primario será la coordenada WGS84 de la posición desde la que se
escribió la descripción. Se conservarán método, instante, precisión reportada y
control de calidad. La coordenada no se ajustará a un objeto OSM.

Después de fijarla se derivará `ground_truth_candidate_id` mediante la versión
de la cuadrícula y el manifest: preferentemente la celda que contiene el punto,
con una regla determinista para bordes. También se almacenarán distancia al
centro, distancia al borde y cualquier ambigüedad. Un caso fuera del catálogo se
rechazará por una regla previa y documentada, nunca según el resultado del
modelo.

### Consecuencias

La coincidencia exacta de celda y el error métrico podrán evaluarse por separado.
Los casos próximos a fronteras no se ocultarán ni se convertirán manualmente en
aciertos.

### Dependencias

D001–D004, D012 y D022.

### Pendiente

Fijar método de captura, umbral de precisión admitido, número de lecturas y regla
exacta de borde antes de recoger datos.

## D031 — Métricas comunes de recuperación y localización

**Estado:** ACEPTADA  
**Componente:** Evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4 y auditoría de los evaluadores oficiales.

### Decisión / propuesta

Informar dos familias sin confundirlas:

- recuperación discreta: Recall@1, Recall@5 y Recall@10 por coincidencia del
  `ground_truth_candidate_id`;
- localización: Haversine del Top-1, media, mediana y percentiles, además del
  porcentaje y GeoRecall@K dentro de umbrales métricos.

Se reproducirán por separado, cuando sean aplicables, las métricas oficiales
observadas: CrossText2Loc usa R@1/5/10 y 50/100/150 m en el evaluador auditado;
GOTPR usa R@1/3/5 por `scene_id`. Los umbrales 25/50/100/500 m serán métricas
adicionales del TFG y su selección final permanecerá experimental.

Las muestras sin candidatos, con fallo del parser o cuyo ground truth fue
filtrado permanecerán en el denominador del resultado extremo a extremo.

### Dependencias

D025 y D030.

### Pendiente

Fijar métricas principales, umbrales finales e intervalos de confianza antes de
abrir el test.

## D032 — Comparación pareada entre baseline y propuesta

**Estado:** ACEPTADA  
**Componente:** Evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

El baseline ejecutará CrossText2Loc sobre todo el catálogo de la región. La
propuesta ejecutará el parser LLM, la preselección OSM y CrossText2Loc sobre el
subconjunto resultante. Ambos usarán exactamente las mismas consultas, catálogo,
imágenes, embeddings, checkpoint, preprocesamiento, Top-K y entorno de medida.

En el experimento principal todas las consultas recibirán la región piloto
completa. No se construirá una zona por consulta a partir del ground truth. Se
informarán métricas de preselección y de extremo a extremo, con resultados
pareados por `sample_id`.

### Consecuencias

La reducción del catálogo no se presentará aisladamente como mejora: deberá
mantener una retención suficiente y mejorar o conservar el resultado final.

### Dependencias

D004, D017–D025 y D027.

## D033 — Prevención de leakage y congelación del test

**Estado:** ACEPTADA  
**Componente:** Dataset de evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

El conjunto de desarrollo podrá usarse para prompts, vocabulario, radios,
thresholds y reglas. Antes de ejecutar el test se congelarán código,
configuración, esquema, vocabulario, catálogo, snapshot OSM y checkpoints. El
texto y los resultados del test no se usarán para ajustes posteriores sin crear
una nueva versión de evaluación.

Se dividirá por localización y se registrará si una descripción es humana,
manual, sintética, VLM o adaptada. Ninguna descripción de evaluación se usará
para entrenamiento o fine-tuning.

### Dependencias

D027–D032.

## D034 — Schema versionado del ejemplo de evaluación

**Estado:** ACEPTADA  
**Componente:** Dataset de evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

Cada ejemplo tendrá identidad y split; texto, idioma, fuente e instrucciones;
zona declarada; ground truth geográfico y asignación al catálogo; procedencia,
licencia/consentimiento y flags de leakage; y versiones del protocolo, catálogo
y snapshot OSM. Los artefactos derivados del LLM o de los recuperadores se
guardarán como resultados de ejecución, no como parte inmutable del ground
truth.

### Dependencias

D012, D023, D027, D030 y D033.

## D035 — Plan de ablaciones

**Estado:** ACEPTADA  
**Componente:** Evaluación  
**Fecha:** 2026-10-01  
**Origen:** Pregunta 4.

### Decisión / propuesta

El experimento mínimo comparará CrossText2Loc con y sin preselección. Las
extensiones se incorporarán como ablaciones independientes: OSM frente a
satélite, CrossText2Loc frente a GOTPR, con/sin VLM y con/sin diálogo. Cada una
mantendrá constantes las consultas, la cobertura candidata y los componentes no
ablacionados, y documentará cuándo esa igualdad no sea posible.

### Dependencias

D008–D011, D014–D015 y D032.

### Pendiente

GOTPR depende de D011; satélite de D009 y D015; VLM de permisos y cobertura de
imágenes; diálogo de una política y presupuesto de turnos todavía no fijados.

## D036 — GeoBridge como extensión opcional

**Estado:** ACEPTADA  
**Componente:** Alcance / GeoBridge  
**Fecha:** 2026-10-02  
**Origen:** instrucción expresa de incorporar GeoBridge al análisis al mismo
nivel conceptual que GOTPR, VLM, DialogueVPR y TOLoc, sin añadirlo al MVP.

### Decisión / propuesta

GeoBridge se documenta y puede evaluarse en una fase posterior, pero no es una
dependencia, entregable ni criterio de finalización del MVP. Su auditoría no
altera el orden vigente de Fases 0–7 ni desbloquea la adquisición de imágenes.

### Consecuencias

No se integra en `src/`, no se modifica el manifest actual y no se descargan
pesos o datos hasta una aprobación específica. Si se utiliza, se evaluará como
ablación independiente de acuerdo con D035.

### Evidencia

[DATASET_MODEL_REQUIREMENTS.md](DATASET_MODEL_REQUIREMENTS.md#7-geobridge-como-extensión-opcional) documenta el repositorio oficial en el
commit `636c413c58615669bb8b95c3eecedf161d3e523f`.

## D037 — Posición inicial de GeoBridge en la arquitectura

**Estado:** PROPUESTA  
**Componente:** GeoBridge  
**Fecha:** 2026-10-02  
**Origen:** auditoría técnica de GeoBridge.

### Decisión / propuesta

Si D038 se resuelve, estudiar primero GeoBridge después de la preselección como:

1. retriever visual alternativo sobre imágenes asociadas a los candidatos; o
2. reranker de un Top-N producido por otro recuperador.

La fusión de scores o embeddings con CrossText2Loc, GOTPR o un VLM sería una
metodología propia posterior y no forma parte de esta propuesta inicial.

### Justificación

El modelo publicado soporta texto→imagen mediante un espacio común. Restringir
la galería a `candidate_id` preseleccionados conserva esa operación. En cambio,
la fusión de recuperadores no está definida por GeoBridge y exige calibración y
ablaciones propias.

### Pendiente

Aprobación del responsable del TFG, D038 y D039. Elegir calle, satélite, *drone*
o más de una modalidad no queda decidido.

## D038 — Licencias y permisos de GeoBridge

**Estado:** PENDIENTE DE LICENCIA  
**Componente:** GeoBridge / licencias  
**Fecha:** 2026-10-02  
**Origen:** auditoría del repositorio, Hugging Face y términos de proveedores.

### Contexto

El repositorio no incluye licencia. Los metadatos del modelo y dataset en
Hugging Face tampoco declaran licencia. El artículo anuncia CC BY-NC-SA 4.0 para
GeoLoc, pero el release no contiene una card que delimite los archivos cubiertos
y las imágenes de Google conservan condiciones independientes.

### Decisión / propuesta

No integrar, modificar o redistribuir el código ni descargar/usar el checkpoint
como componente del TFG hasta recibir una licencia o autorización aplicable. No
generar galerías ni embeddings desde Google Street View/Maps mientras el
proveedor no confirme que el flujo concreto está permitido; para una cuenta EEE
los términos vigentes prohíben asumir caché, creación de contenido derivado o
uso para probar/validar modelos.

### Dependencias

D015 y cualquier decisión futura sobre Street View/VLM. No bloquea el MVP.

### Pendiente

Respuesta de los autores sobre código, pesos y archivos GeoLoc; respuesta del
proveedor o elección de una fuente visual alternativa con licencia compatible.

## D039 — Transferencia zero-shot y galería de Madrid para GeoBridge

**Estado:** PENDIENTE DE EXPERIMENTO  
**Componente:** GeoBridge  
**Fecha:** 2026-10-02  
**Origen:** auditoría técnica de GeoBridge.

### Contexto

El código puede codificar nuevas imágenes y textos, pero las fuentes públicas no
demuestran rendimiento en Madrid ni fijan un único footprint para una galería
nueva. GeoLoc contiene footprints de 80–180 m y descripciones controladas, no el
protocolo humano del TFG.

### Decisión / propuesta

Antes de considerar viable la extensión, ejecutar una fixture legalmente
obtenida y luego una ablación pequeña que compare modalidades, footprint,
orientación, idioma y política de imágenes por candidato. No realizar
fine-tuning dentro del alcance actual.

### Pendiente

Resolver D038, reproducir de forma controlada la carga del checkpoint y fijar
las variables experimentales sin convertir los valores de GeoLoc en requisitos
del catálogo principal.

## D040 — Monorepo propio del TFG

**Estado:** ACEPTADA  
**Componente:** Repositorio  
**Fecha:** 2026-10-02  
**Origen:** Petición expresa de preparar un único repositorio GitHub principal.

Se mantiene la estructura útil existente: `BASELINE.md` en raíz, `docs/`,
`config/`, `schemas/`, `src/tfg_phase0/`, `tests/`, `frontend/` y
`latex-memory/`. No se mueven documentos ni se crean directorios vacíos de
aplicación o ML. `data/`, `checkpoints/` y `results/` tienen documentación
rastreable, mientras sus artefactos voluminosos quedan fuera de Git. Los
manifests y resultados pequeños se podrán versionar tras inspeccionar su
contenido y permisos.

Esta decisión organiza el trabajo; no afirma que se hayan ejecutado modelos
ni que exista ya un backend.

## D041 — Procedencia y obtención de CVG-Text

**Estado:** ACEPTADA  
**Componente:** Dependencias externas  
**Fecha:** 2026-10-02  
**Origen:** Petición expresa de reutilizar el repositorio oficial sin copiar
código de terceros cuando su redistribución no esté aclarada.

`external/` se ignora íntegramente. El script propio
[`scripts/setup_external.sh`](../scripts/setup_external.sh) clona
<https://github.com/yejy53/CVG-Text.git> y fija
`6910d2747a94fbe985309bde60cd4732bcbbf50f`; si ya existe un clon,
verifica origen, limpieza y commit sin modificarlo. No se usa submódulo ni se
redistribuye una copia del código oficial dentro de este monorepo. El código
pertenece a los autores de CVG-Text.

La ausencia de una licencia inequívoca para el código y los pesos sigue
pendiente en D016. Este método de obtención no concede permisos de ejecución,
adaptación ni redistribución que no se hayan confirmado.

## D042 — Alcance del próximo experimento CrossText2Loc

**Estado:** ACEPTADA  
**Componente:** CrossText2Loc  
**Fecha:** 2026-10-02  
**Origen:** Petición expresa de preparar reproducción de Nueva York con pesos
preentrenados congelados antes de estudiar Madrid.

El primer experimento planificado es texto NewYork-mixed contra candidatos OSM
de Nueva York, utilizando el checkpoint OSM publicado por los autores y solo
inferencia. No se entrena, ajusta ni cambia la arquitectura. La selección
definitiva del peso para transferencia a Madrid sigue pendiente de D013 y el
perfil OSM de una galería nueva sigue pendiente de D007. La evaluación oficial
utiliza 100 vecinos centrados con el ground truth; en Madrid no se usará la
coordenada real para construir la galería de búsqueda.

## D043 — Fuente primaria y uso offline del snapshot OSM piloto

**Estado:** ACEPTADA
**Componente:** OSM / adquisición
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para la Fase 2.

### Contexto

La bbox D004 es pequeña y necesita una adquisición vectorial controlada. D019
ya exige que el catálogo y la preselección ordinaria trabajen contra un snapshot
OSM local y versionado, evitando depender del estado cambiante de un servicio
remoto durante cada consulta.

### Decisión / propuesta

Usar Overpass como fuente primaria para una adquisición controlada del piloto
D004. Overpass se utilizará para obtener el snapshot, no como dependencia
obligatoria en tiempo de consulta. Después de adquirirlo, las etapas ordinarias
del pipeline trabajarán sobre la copia local identificada.

La adquisición no utilizará ground truth, descripciones de evaluación ni
resultados de modelos. Su ámbito será exclusivamente la bbox configurada del
piloto.

### Justificación

La extensión reducida del piloto permite una consulta acotada y facilita
conservar exactamente la respuesta usada. Separar adquisición y consulta evita
que cambios de OSM, límites de servicio o fallos de red alteren un experimento.

### Consecuencias

La implementación deberá permitir cache hit sin red y registrar el endpoint y
la consulta exacta. Geofabrik permanece como alternativa futura si se necesita
un extracto regional fechado o una reconstrucción histórica más fuerte.

### Dependencias

D004, D012 y D019.

### Pendiente

Ninguno sobre la fuente primaria y el uso offline. Los parámetros operativos se
fijan en D048.

## D044 — Formato y ciclo de vida del snapshot OSM raw

**Estado:** ACEPTADA
**Componente:** OSM / datos raw
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para la Fase 2.

### Contexto

El raw debe conservar la semántica propia de OSM antes de aplicar decisiones de
normalización, extracción de geometrías o vocabulario semántico.

### Decisión / propuesta

Conservar la respuesta primaria en OSM XML (`.osm`). La adquisición inicial
preservará los objetos, miembros y tags necesarios para reconstruir nodes, ways
y relations sin introducir filtrado semántico prematuro. Los filtros de
conceptos y atributos pertenecen al procesamiento posterior, no al raw.

Cada snapshot será inmutable. Nunca se sobrescribirá uno existente: una nueva
adquisición o estado de OSM producirá otro snapshot identificable. El fichero
raw no se normalizará ni modificará in place.

### Justificación

OSM XML conserva IDs, versiones, timestamps, tags, members y estructura de los
objetos. La inmutabilidad permite verificar resultados y regenerar derivados
sin depender de una nueva descarga.

### Consecuencias

Las respuestas procesadas, recortes normalizados o índices no se tratarán como
raw. El tratamiento exacto de elementos que atraviesan la bbox deberá quedar
expresado por la consulta D048 y validarse con fixtures.

### Alternativas consideradas

- JSON de Overpass como raw canónico.
- GeoJSON como único artefacto de entrada.
- Sobrescribir un fichero fijo en cada actualización.

JSON puede reconsiderarse si aporta una ventaja comprobable; GeoJSON se
descarta como único raw porque ya implica transformación y puede perder
semántica OSM. La sobrescritura se descarta por falta de trazabilidad.

### Dependencias

D004 y D043.

## D045 — Integridad y provenance del snapshot OSM

**Estado:** ACEPTADA
**Componente:** OSM / provenance
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para la Fase 2.

### Contexto

Una fecha o un nombre de archivo no bastan para demostrar qué respuesta se usó
ni para detectar descargas truncadas o cambios de contenido.

### Decisión / propuesta

Registrar para cada snapshot, como mínimo:

- fuente y endpoint;
- fecha y hora UTC de adquisición;
- bbox y consulta exactas;
- formato raw;
- tamaño en bytes y SHA-256;
- versión del mecanismo o código de adquisición;
- conteos de nodes, ways y relations;
- licencia y atribución ODbL;
- resultado de la adquisición y metadatos necesarios para repetirla.

El identificador y los metadatos no incluirán secretos. El hash se calculará
sobre el raw exacto persistido después de una escritura atómica y validación
estructural.

### Justificación

El hash identifica el contenido realmente utilizado; la consulta y el endpoint
explican cómo se obtuvo; los conteos ayudan a detectar respuestas vacías o
incompletas.

### Consecuencias

La provenance pequeña podrá revisarse para versionado, pero su presencia no
autoriza por sí sola la redistribución del raw. El formato del
`osm_snapshot_id` se fija en D048.

### Dependencias

D012, D019, D043 y D044.

## D046 — Separación de artefactos OSM y política de Git

**Estado:** ACEPTADA
**Componente:** OSM / almacenamiento
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para la Fase 2.

### Decisión / propuesta

Mantener físicamente separados:

```text
raw OSM
→ derivados OSM
→ imágenes OSM
→ embeddings
→ índices
```

El raw será inmutable y los derivados regenerables conservarán la referencia y
hash de su snapshot de origen. Los datos raw voluminosos no se versionarán en
Git. La metadata o provenance pequeña solo se versionará después de revisar su
contenido, licencia y ausencia de datos privados o secretos.

### Justificación

La separación evita confundir datos adquiridos con transformaciones propias,
permite invalidar derivados cuando cambia el snapshot y reduce el riesgo de
incorporar datos externos o resultados voluminosos al repositorio.

### Consecuencias

Fase 2 solo podrá crear raw y metadata de adquisición. Las imágenes,
representaciones e índices pertenecen a fases posteriores.

### Dependencias

D006, D012, D019, D040, D043, D044 y D045.

## D047 — Relación del snapshot con el catálogo y límites de Fase 2

**Estado:** ACEPTADA
**Componente:** OSM / alcance Fase 2
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para la Fase 2.

### Decisión / propuesta

El catálogo, sus derivados y la futura preselección deberán poder referenciar
inequívocamente el `osm_snapshot_id` utilizado. La adquisición y construcción
del snapshot no usarán ground truth.

Fase 2 no generará imágenes OSM, tiles, embeddings, índices, vocabularios de
preselección ni consultas de usuario. El índice geoespacial y la preselección se
posponen. D007 permanece pendiente y no se considera resuelta por adquirir datos
vectoriales OSM.

### Justificación

Un snapshot vectorial no determina el footprint, estilo, zoom o
preprocesamiento visual requerido por CrossText2Loc. Separar estas etapas evita
atribuir a Fase 2 decisiones metodológicas todavía abiertas.

### Consecuencias

`osm_snapshot_id` permanecerá `null` en manifests que no se hayan vinculado a
una adquisición concreta. Una vinculación futura deberá comprobar el ID y hash,
no inferirlos por ruta o fecha.

### Dependencias

D007, D012, D019, D027, D032 y D046.

## D048 — Parámetros operativos de adquisición OSM

**Estado:** ACEPTADA
**Componente:** OSM / operación
**Fecha:** 2026-10-06
**Origen:** aprobación expresa del responsable del TFG para cerrar el diseño de
Fase 2 antes de implementar o adquirir datos.

### Contexto

Las decisiones de fuente, formato, inmutabilidad y provenance están aceptadas.
Falta fijar de forma canónica la operación exacta para que endpoint, consulta,
bordes, identidad, reintentos y validación no queden implícitos en código.

### Decisión / propuesta

Usar por defecto el endpoint configurable:

```text
https://overpass-api.de/api/interpreter
```

El endpoint real se configurará y registrará en provenance, pero no formará
parte de la identidad del snapshot: dos endpoints que devuelvan exactamente los
mismos bytes producirán el mismo identificador.

La primera consulta aprobada fue:

```overpass
[out:xml][timeout:60];
(
  node(40.4120,-3.7090,40.4200,-3.6990);
  way(40.4120,-3.7090,40.4200,-3.6990);
  relation(40.4120,-3.7090,40.4200,-3.6990);
)->.seed;
(
  .seed;
  .seed >>;
);
out meta qt;
```

Su SHA-256 era
`bb2c5f7beb208f9a898bede9f4eb890df12a4c490ffd000ccd527eb42f4d25e2`.

Era semánticamente válida: `>>` calcula la clausura descendente transitiva y
reflexiva, incluyendo subrelations y todos sus miembros. Sin embargo, una
relation seleccionada por tocar D004 podía extender el resultado muy lejos del
piloto. El primer intento real terminó en HTTP 429 y el segundo en HTTP 504,
aunque el preflight del segundo anunciaba slots disponibles. Esto no demuestra
que `>>` causara el 504, pero la expansión de relations grandes es un factor
técnicamente plausible documentado por Overpass. Ningún intento produjo un
snapshot válido. Por ello esta consulta queda **SUSTITUIDA antes del primer
snapshot real**.

La consulta canónica corregida es:

```overpass
[out:xml][timeout:60];
(
  node(40.4120,-3.7090,40.4200,-3.6990);
  way(40.4120,-3.7090,40.4200,-3.6990);
)->.local;
(
  .local;
  node(w.local);
  rel(bn.local);
  rel(bw.local);
);
out meta qt;
```

El SHA-256 de los bytes UTF-8 exactos de la consulta corregida, incluido el
salto de línea final, es
`11b8fe8f8b781c2fbceb1e24def956321ff141ffe1e5b09ffa14d0ff4df36145`.

`.local` contiene nodes seleccionados por bbox y ways cuya geometría intersecta
D004 según Overpass. `node(w.local)` completa todos los `nd ref` de esos ways,
incluidos nodes exteriores. `rel(bn.local)` y `rel(bw.local)` añaden relations
que referencian directamente nodes o ways locales, pero no expanden sus members
ni siguen subrelations. `out meta qt` conserva tags, referencias, roles y
metadata OSM.

La provenance declarará:

```text
selection.nodes = bbox
selection.ways = bbox_intersection
selection.relations = direct_parent_of_local_node_or_way
closure.ways = all_referenced_nodes
closure.relations = not_expanded
```

Todos los `nd ref` de ways deberán resolverse. Los members de relations deberán
tener tipo, ref y role sintácticamente válidos; si el objeto referenciado no
está presente, no invalidará el snapshot y se contabilizará por tipo en
`unresolved_relation_members`. Una relation devuelta es contexto OSM relacionado
con D004, no una promesa de clausura completa.

Los conteos derivados distinguirán `selected_objects.node_bbox`,
`selected_objects.way_bbox_intersection` y
`selected_objects.relation_context`, además de `added_way_nodes`. No se
atribuirá a una relation contextual la condición de objeto local.

Fijar `[timeout:60]` como timeout del servidor Overpass. El cliente tendrá
timeout de conexión de 10 segundos y timeout HTTP total de 120 segundos. Se
permitirán como máximo dos reintentos después del intento inicial, es decir,
tres intentos totales. Solo se reintentará ante timeout, fallo de conexión, HTTP
429, 502, 503 o 504. El backoff será 5 segundos antes del segundo intento y 15
segundos antes del tercero; si existe `Retry-After` válido, se respetará con un
máximo de 60 segundos. No se reintentará un error sintáctico o HTTP 4xx distinto
de 429.

El identificador será content-addressed:

```text
osm-madrid-pilot-osmxml-sha256-<SHA256_RAW_COMPLETO>
```

Participan en la identidad el nombre estable de la región, el formato raw y el
SHA-256 completo de `source.osm`. Fecha UTC, endpoint, consulta, hash de la
consulta, versión del adquirente, respuesta HTTP y número de intento son metadata
de adquisición, no identidad. Dos adquisiciones byte a byte idénticas tendrán el
mismo ID aunque cambien la hora o el endpoint; cualquier diferencia de bytes
producirá otro ID.

La publicación seguirá este procedimiento en el mismo filesystem:

1. crear un directorio temporal único y abrir `source.osm.part` sin sobrescribir;
2. descargar en streaming, limitar tamaño y sincronizar el fichero;
3. validar XML y estructura; rechazar respuestas de error o incompletas;
4. calcular tamaño y SHA-256 sobre el raw exacto;
5. construir y validar `provenance.json` en el directorio temporal;
6. sincronizar ficheros y directorio;
7. publicar el directorio temporal mediante una operación atómica
   **no-replace** al directorio final cuyo nombre es `osm_snapshot_id`.

Un fallo de red, interrupción o validación dejará como máximo un temporal que no
se tratará como snapshot y podrá limpiarse de forma explícita en otra ejecución.
La implementación deberá usar una primitiva no-replace o un lock exclusivo con
recomprobación para impedir sustituciones y carreras entre procesos. Si el
destino final ya existe y su raw tiene el SHA-256 esperado, se considera cache
hit y no se sobrescribe. Si el directorio existe pero falta un artefacto, no
valida o su hash difiere del ID, se clasifica como conflicto/corrupción y se
detiene sin reparar ni sobrescribir automáticamente.

Antes de aceptar `source.osm` se comprobará:

- tamaño mayor que cero y dentro del límite configurado;
- XML bien formado, sin entidades externas, con raíz `osm` y versión compatible;
- ausencia de elementos `remark` o respuestas HTML/error de Overpass;
- IDs enteros positivos y no duplicados por tipo;
- latitud/longitud válidas en nodes;
- conteos no vacíos de node, way y relation registrados en provenance;
- cada `nd ref` de way resuelto por un node presente;
- cada member de relation con tipo, referencia positiva y role válidos;
- todos los `nd ref` de ways resueltos; los members ausentes de relations
  contextuales se contabilizan sin exigir clausura de relations.

Estas comprobaciones distinguen validación sintáctica, estructura interna y
completitud respecto a la consulta. No garantizan que una ejecución futura de la
misma consulta devuelva el mismo estado OSM, ni aplican semántica CrossText2Loc.

### Reproducibilidad

El artefacto congelado es reproducible byte a byte mediante su raw y SHA-256, y
los experimentos posteriores pueden referenciar exactamente su
`osm_snapshot_id`. La adquisición online solo es repetible como procedimiento:
la misma consulta en otra fecha puede devolver contenido distinto y, por tanto,
otro ID. Conservar raw, consulta, endpoint, UTC, versión del adquirente y
provenance permite auditar ambas dimensiones sin confundirlas.

### Justificación

Estos parámetros limitan la carga sobre el servicio, evitan snapshots ambiguos
y permiten detectar truncamiento, referencias ausentes y conflictos de caché.
Separar identidad de contenido y metadata temporal evita duplicar identidades
por descargas idénticas.

### Pendiente

Ninguno sobre estos parámetros. La primera adquisición real autorizada validó
D048 el `2026-10-06T08:52:43.930134Z`, en un intento HTTP 200, y produjo
`osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141`.
Este hecho operacional no crea una nueva decisión. Cualquier adquisición futura
requiere otra autorización y deberá respetar la política vigente del endpoint.

## D049 — Política versionada de interpretación geométrica de OSM ways

**Estado:** ACEPTADA

**Componente:** OSM / catálogo geométrico F3

**Fecha:** 2026-10-06

**Origen:** Auditoría de `osm-polygon-features` y aprobación expresa del
responsable del TFG.

### Contexto

D022 exige asociar los objetos OSM mediante su geometría real, pero un way cuyo
primer y último node coinciden no representa necesariamente un área. Puede ser
un Polygon, una línea cerrada o un caso ambiguo. F2 conserva todos los `nd ref`
de los ways, mientras que sus relations son contexto no expandido.

### Decisión

F3 aplicará la política determinista `way_is_area-v1`. La fuente de reglas será
una copia exacta e inmutable de:

```text
repository: https://github.com/tyrasd/osm-polygon-features
release: v0.9.2
commit: 069a46416629ddbe84390c7a3ccc600fe73ee706
file: polygon-features.json
size: 2753 bytes
sha256: cf81018ba820557c59c2c27de7ea6b314009abed040cd11249e94ed1a3a10583
license: CC0-1.0
```

La copia se conservará sin modificar junto con su licencia. F3 verificará su
SHA-256 y la consumirá offline, sin descargar reglas ni consultar servicios
externos durante la ejecución.

La clasificación seguirá estas reglas:

1. Validar las referencias y la estructura del way.
2. `area=no` produce `line`.
3. `area=yes` declara intención areal; en un way abierto produce
   `invalid_area` y en un closed way exige construir y validar un Polygon.
4. Un way abierto sin `area=yes` produce `line`.
5. Un closed way sin `area=*` se evalúa contra la tabla fijada.
6. `polygon=all` produce voto `area` para un valor distinto de `no`.
7. `polygon=whitelist` produce voto `area` para un valor incluido y voto
   `line` para un valor no incluido y distinto de `no`.
8. `polygon=blacklist` produce voto `line` para un valor excluido y voto
   `area` para el resto de valores distintos de `no`.
9. Una clave no incluida en la tabla no produce voto.
10. Solo votos `area` producen intención areal; solo votos `line` producen
    `line`; la ausencia de votos produce `unknown_closed_way`.
11. La coexistencia de votos `area` y `line` produce `unknown_closed_way` con
    conflicto explícito. El orden de los tags nunca resuelve conflictos.

Toda intención areal requiere un Polygon cerrado, válido, no vacío y con área
positiva. Si falla alguna condición, el resultado será `invalid_area`. F3 v1 no
aplicará `buffer(0)`, `make_valid`, simplificación ni fallback automático.
`unknown_closed_way` e `invalid_area` no producirán asociaciones geométricas
base.

F3 no construirá geometrías de las relations parciales de F2 ni heredará sus
tags o semántica a los member ways. Un member sin tags continuará siendo
`unknown_closed_way`, aunque su role sea `outer` o `inner`.

### Limitación metodológica

`osm-polygon-features` v0.9.2 es una heurística comunitaria histórica congelada,
no una norma oficial de OpenStreetMap, una definición universal de áreas ni una
representación necesariamente actual de toda su semántica. La release es de
2016, su mantenimiento actual es limitado, la tabla es incompleta y algunas
reglas, como `barrier=wall`, fueron cuestionadas posteriormente en upstream.

La resolución conservadora de conflictos es una adaptación propia del TFG. No
se corregirá silenciosamente la tabla upstream. Una versión futura de la tabla
o de la política podrá producir clasificaciones y asociaciones distintas y
exigirá otra versión del derivado.

### Justificación

La política evita equiparar cierre topológico con semántica areal, conserva la
trazabilidad hasta una fuente pública fijada y permite regenerar el derivado sin
red. Tratar la ausencia y los conflictos como desconocidos evita convertir una
tabla incompleta en una clasificación exhaustiva.

### Consecuencias

La implementación deberá conservar el resultado y la razón de clasificación,
validar la geometría con la dependencia geométrica que se adopte y registrar en
provenance la versión `way_is_area-v1`, el commit y el hash de la tabla. Cambiar
la fuente o cualquiera de estas reglas invalida el derivado previo.

### Dependencias

D002, D018, D019, D022 y D043-D048.

### Pendiente

Ninguno sobre la política `way_is_area-v1`. El contrato global de F3 se
estudiará por separado antes de implementarlo, sin asignarle todavía una nueva
decisión.

## D050 — Contrato del dataset de asociaciones geométricas F3

**Estado:** ACEPTADA

**Componente:** OSM / catálogo geométrico F3

**Fecha:** 2026-10-07

**Origen:** Diseño del contrato global de Fase 3 y aprobación expresa del
responsable del TFG.

### Contexto

F1 produce un manifest geométrico materializado de `candidate_id` y F2 un
snapshot OSM local, inmutable y validado. D022 fija la correspondencia
geométrica métrica y D049 la interpretación de los OSM ways. Falta definir el
dataset derivado que vinculará ambos inputs sin modificarlos ni incorporar
preselección semántica.

### Decisión

F3 será un dataset derivado, reproducible e inmutable. Consumirá un manifest F1
ya materializado y exclusivamente un snapshot F2 local validado. Comprobará sus
schemas, identidades, hashes, regiones, bbox, CRS, conteos y políticas de
clausura. No regenerará ni modificará F1, no adquirirá ni modificará F2 y no
utilizará red.

La identidad OSM será `(osm_type, osm_id)` y `osm_ref` se derivará como
`<osm_type>/<osm_id>`. Los nodes `node_bbox` serán Point asociables. Los
`added_way_node` se conservarán para reconstrucción y trazabilidad, pero no
producirán asociaciones Point directas.

Los ways usarán su geometría completa y D049/`way_is_area-v1`: `line` se
representará como LineString y `area` como Polygon. `unknown_closed_way`,
`invalid_area` e `invalid_way_geometry` no producirán asociaciones. No se usarán
centroides ni reparaciones automáticas.

Las celdas se reconstruirán en EPSG:25830 desde `center_easting_m`,
`center_northing_m` y `cell_size_m` de F1. Las coordenadas OSM se proyectarán
mediante la misma transformación usada por F1. Predicados y distancias se
calcularán en EPSG:25830.

La asociación base será muchos-a-muchos y existirá si
`osm_geometry.intersects(candidate_cell)` es verdadero. No habrá nearest-only,
ganador, desempate, buffer, radio, scoring ni semántica de consulta. La dirección
formal de los predicados será `osm_geometry <predicate> candidate_cell`. Cada
asociación registrará `intersects`, `contains`, `within`, `crosses`, `touches`,
`overlaps`, `boundary_contact_only` y `center_distance_m`. En F3 v1,
`boundary_contact_only == touches`; la distancia se medirá desde el centro F1
hasta la geometría OSM completa.

Las relations no recibirán geometría, no se reconstruirán como multipolygons,
no se completarán con red y no transmitirán tags o semántica a sus members. El
contexto se propagará un solo nivel desde members presentes directamente
asociados. `relation_context.jsonl` solo contendrá relations con al menos uno de
esos members; las restantes se contabilizarán en provenance.

El dataset canónico será:

```text
data/processed/osm/<osm_snapshot_id>/<f3_dataset_id>/
  osm_objects.jsonl
  candidate_osm_associations.jsonl
  relation_context.jsonl
  provenance.json
  sha256.txt
```

No se enriquecerá el manifest F1. SQLite y los índices persistentes solo podrán
ser derivados regenerables, no fuentes canónicas.

Shapely 2.x y GEOS serán la única capa geométrica nueva y STRtree el índice
espacial temporal. El índice solo acelerará la búsqueda: sus resultados se
deduplicarán y ordenarán por identidad OSM antes de evaluar predicados y nunca
determinarán el orden del output. Antes de implementar geometría se realizará un
preflight para Python 3.12/Linux `aarch64` y se fijarán versiones exactas de
Shapely y GEOS.

Los JSONL usarán UTF-8 sin BOM, claves ordenadas, formato compacto,
`allow_nan=false`, orden de filas explícito y newline final. Las magnitudes
métricas se redondearán a seis decimales y `-0.0` se normalizará a `0.0`. El
bundle canónico no incluirá un timestamp de ejecución variable.

`f3_dataset_id` será content-addressed a partir del manifest F1 exacto, su
`manifest_id`, el snapshot ID y hash F2, la configuración canónica, D049 y el
hash de sus reglas, el CRS y la transformación, las políticas geométricas, el
código generador relevante, las versiones exactas de Python, Shapely y GEOS y
la versión de serialización. No participarán rutas absolutas, hostname, usuario,
timestamp, duración, orden de STRtree, número de cores, `platform_system` ni
`platform_machine`. Los dos últimos se registrarán únicamente en
`provenance.software`.

El contrato exige determinismo para una identidad algorítmica fijada, pero no
promete igualdad byte a byte universal entre plataformas. Cualquier divergencia
con los mismos inputs, reglas y software deberá ser visible en los hashes de
outputs y la provenance e investigarse como cuestión de reproducibilidad.

La generación usará un directorio temporal, validará outputs y hashes y
publicará de forma atómica sin sobrescribir. Un ID existente y válido será cache
hit; un ID existente incompleto o inconsistente producirá un error.

### Fuera de alcance

F3 no generará candidatos, consultará Overpass, interpretará lenguaje natural,
aplicará vocabularios de consulta, radios, buffers, fallback, scoring o
restricciones hard/soft. Tampoco usará ground truth, generará imágenes,
embeddings o scene graphs ni ejecutará CrossText2Loc o GOTPR.

### Justificación

El contrato separa los datos fuente de un derivado regenerable, materializa
D022 y D049 sin introducir semántica de consulta y permite auditar exactamente
qué inputs, reglas y software produjeron cada asociación. Excluir la plataforma
física de la identidad evita fragmentarla sin ocultar posibles diferencias,
porque sistema y arquitectura permanecen registrados en provenance.

### Consecuencias

Cada combinación de manifest, snapshot, reglas y software algorítmico producirá
un dataset identificable. Los manifests de 25 m y 50 m podrán generar datasets
F3 separados sin resolver D003. Los parámetros de D021 permanecerán fuera de
F3. La publicación de los derivados deberá revisarse conforme a ODbL.

### Dependencias

D001-D005, D012, D019, D022 y D043-D049.

### Pendiente

Fijar mediante preflight la versión exacta de Shapely y GEOS compatible con
Python 3.12/Linux `aarch64` antes de implementar la geometría. D003 y D021
continúan pendientes de experimento.

## D051 — Limitar la provenance de cada artefacto a sus inputs efectivos

**Estado:** ACEPTADA

**Componente:** Provenance / catálogo F1

**Fecha:** 2026-10-07

**Origen:** Auditoría histórica de los manifests F1 y aprobación expresa del
responsable del TFG.

### Contexto

F1 registraba `sha256_json(config)` sobre todo `config/madrid.yaml` como
`provenance.input_hashes.region_config`. Cuando F2 añadió posteriormente el
bloque `osm_acquisition` al mismo fichero, cambió el hash completo de los
manifests F1 sin cambiar la cuadrícula, sus candidatos, IDs, coordenadas ni
geometrías.

La reproducción del commit histórico
`a526a585ae35736248bb90ac8eaa6e671e61589c` confirmó que los hashes publicados
de 25 m y 50 m son correctos para la política de provenance v1. La comparación
estructural encontró una única diferencia con los manifests actuales:
`provenance.input_hashes.region_config`. No existió una regresión geométrica.

### Decisión

Cada artefacto identificará criptográficamente todos los inputs que puedan
modificar su contenido o interpretación y excluirá configuración perteneciente
a fases independientes que no influya en ese artefacto.

Como primera aplicación, F1 sustituye `provenance.input_hashes.region_config`
por `provenance.input_hashes.f1_config`. Este valor es el SHA-256 del JSON
canónico compuesto exactamente por:

```text
schema_version
region.name
region.bbox.north
region.bbox.south
region.bbox.east
region.bbox.west
region.crs
catalog.projected_crs
catalog.catalog_version
catalog.candidate_id_prefix
catalog.candidate_generation
catalog.border_policy
```

No participan `osm_acquisition`, `artifacts`,
`catalog.candidate_spacing_m` ni `catalog.cell_size_m`. Los valores efectivos de
spacing y tamaño siguen registrados en `generation` y cubiertos por
`provenance.parameters_hash`.

La versión de construcción y provenance del manifest pasa a
`provenance.code_version = phase1-manifest-v2`. La versión del algoritmo
geométrico permanece `generation.generator_version = phase1-grid-v1`.

Los nuevos manifests destinados a F3 deberán declarar exclusivamente
`input_hashes.f1_config` y `phase1-manifest-v2`; no habrá fallback silencioso a
la política v1.

### Alternativas consideradas

- Mantener el hash de la configuración completa, descartado por acoplar F1 a
  cambios de F2, F3 o modelos.
- Registrar hashes separados de región, catálogo y argumentos, descartado por
  duplicar información ya cubierta por `parameters_hash` y complicar el
  contrato sin cambiar su capacidad de detección.

### Consecuencias

No cambian `schema_version`, `catalog_version`, `manifest_id`, `grid_hash`,
`candidate_id`, `parameters_hash`, geometría, orden ni serialización general.
Los hashes completos de los nuevos manifests sí cambian porque cambia su
provenance. Los manifests históricos y sus hashes siguen siendo resultados
válidos y reproducibles de F1 v1, pero no serán inputs del primer F3 real.

Los futuros campos de configuración que afecten a F1 deberán incorporarse de
forma explícita al subconjunto canónico. Los campos de otras fases no lo
invalidarán.

### Evidencia

- Commit histórico: `a526a585ae35736248bb90ac8eaa6e671e61589c`.
- El commit F2 `6a17a81b754b5aaf0e134699ab55a964537a08d0`
  añadió `osm_acquisition` sin modificar los parámetros geométricos F1.
- La reproducción histórica produjo los hashes documentados y la comparación
  mostró candidatos y geometrías idénticos.

### Dependencias

D001-D004, D012 y D050.

### Pendiente

Ninguno sobre la política. D003 continúa pendiente de experimento y se aplicará
mediante manifests separados de 25 m y 50 m.

## D052 — Serialización, identidad y publicación canónica de F3

**Estado:** ACEPTADA

**Componente:** OSM / serialización y publicación F3

**Fecha:** 2026-10-14

**Origen:** Revisión de diseño previa a F3.6 y aprobación expresa del
responsable del TFG.

### Contexto

D050 fija el contenido lógico, los outputs y el carácter reproducible e
inmutable de F3. D051 exige que cada artefacto identifique todos y solo sus
inputs efectivos. Faltaba cerrar el preimage exacto de `f3_dataset_id`, los
hashes de código y configuración, la representación numérica, el JSONL vacío y
la publicación sin reemplazo.

### Decisión

El digest de `f3_dataset_id` será SHA-256 de los bytes UTF-8, sin newline, del
JSON canónico (`ensure_ascii=false`, claves ordenadas, separadores `,` y `:`,
`allow_nan=false`) del siguiente objeto anidado exacto:

```json
{
  "contract_version": "f3-associations-v1",
  "generator_version": "phase3-geometric-associations-v1",
  "catalog": {"manifest_sha256": "<sha256>", "manifest_id": "<id>"},
  "osm": {"osm_snapshot_id": "<id>", "raw_sha256": "<sha256>"},
  "rules": {"policy": "way_is_area-v1", "sha256": "<sha256>"},
  "config": {"policy": "f3-config-v1", "canonical_sha256": "<sha256>"},
  "geometry": {
    "projected_crs": "EPSG:25830",
    "transform_version": "phase1-crs-v1",
    "transform_source_sha256": "<sha256>",
    "association_predicate": "intersects",
    "predicate_direction": "osm_geometry_to_candidate_cell",
    "boundary_contact_policy": "touches",
    "relation_policy": "present_associated_members_one_hop",
    "invalid_geometry_policy": "reject_without_repair",
    "direct_node_policy": "node_bbox_only"
  },
  "software": {
    "generator_source_sha256": "<sha256>",
    "python_version": "<versión>",
    "numpy_version": "<versión>",
    "shapely_version": "<versión>",
    "geos_version": "<versión>"
  },
  "serialization_version": "f3-jsonl-v1"
}
```

El ID completo será
`f3-madrid-pilot-associations-sha256-<digest>`. No participarán hashes de
outputs, paths, hostname, usuario, PID, timestamps, duración, cores, orden de
STRtree, implementación de Python, sistema o arquitectura.

`generator_source_sha256` será el SHA-256 del JSON canónico, sin newline, de un
objeto `{"version":"f3-generator-source-v1","files":[...]}`. Cada entrada
contendrá `path` lógico y SHA-256 de bytes exactos, ordenada por path. La lista
cerrada será:

```text
schemas/f3_association.schema.json
schemas/f3_osm_object.schema.json
schemas/f3_provenance.schema.json
schemas/f3_relation_context.schema.json
src/tfg_phase0/catalog.py
src/tfg_phase0/config.py
src/tfg_phase0/crs.py
src/tfg_phase0/f3_associations.py
src/tfg_phase0/f3_contracts.py
src/tfg_phase0/f3_geometry.py
src/tfg_phase0/f3_identity.py
src/tfg_phase0/f3_inputs.py
src/tfg_phase0/f3_relations.py
src/tfg_phase0/f3_serialization.py
src/tfg_phase0/f3_validation.py
src/tfg_phase0/osm_snapshot.py
src/tfg_phase0/provenance.py
src/tfg_phase0/validation.py
```

Esta lista cubre la transformación desde los inputs verificados hasta los bytes
canónicos, incluida la carga y validación que construye la frontera F3.2. El
código puramente operativo de publicación no determina los bytes y no participa.
Cambiar estas fronteras exige una nueva versión del manifiesto de código o del
generador.

`transform_source_sha256` será SHA-256 de los bytes exactos de
`src/tfg_phase0/crs.py`.

La proyección `f3-config-v1` contendrá exactamente `schema_version`,
`region.name`, los cuatro valores de `region.bbox`, `region.crs`,
`catalog.projected_crs`, `catalog.catalog_version`,
`catalog.candidate_id_prefix`, `catalog.candidate_generation` y
`catalog.border_policy`. Excluirá `osm_acquisition`, `artifacts` y los valores
configurables de spacing y tamaño. El hash del fichero completo será solo
informativo; la identidad utilizará la política y el hash de esta proyección.

La identidad y la provenance registrarán las versiones exactas de Python,
NumPy, Shapely y GEOS. `python_implementation`, `platform_system` y
`platform_machine` serán solo informativos.

Las magnitudes métricas persistidas (`center_distance_m` y los cuatro campos de
`metric_bbox`) se convertirán mediante `Decimal(str(value))`, cuantización a
seis decimales y `ROUND_HALF_EVEN`, y después a número JSON. Se rechazará todo
valor no finito y todo cero se normalizará a `0.0`. Esta canonicalización se
aplica únicamente al construir los documentos persistidos: no modifica
geometrías ni predicados. F3.4 ya entrega `center_distance_m` redondeado a seis
decimales conforme a D050; F3.6 no recalcula la distancia y la cuantización
decimal de ese valor debe ser idempotente.

Los JSONL vacíos tendrán cero bytes. Con una o más filas, cada JSON compacto
terminará en un único `\n`. `provenance.json` será JSON canónico con newline
final. `sha256.txt` tendrá exactamente estas cuatro líneas, en este orden y con
dos espacios entre hash y nombre:

```text
<SHA256>  osm_objects.jsonl
<SHA256>  candidate_osm_associations.jsonl
<SHA256>  relation_context.jsonl
<SHA256>  provenance.json
```

Terminará en newline y no incluirá su propio hash.

La publicación será exclusiva para Linux y usará un temporal privado en el
mismo filesystem, `fsync` de archivos y directorios, lock exclusivo por ID y
`renameat2(RENAME_NOREPLACE)`. No habrá fallback a `rename`; la falta de soporte
producirá error explícito. Los locks abandonados no se romperán automáticamente
y solo se limpiarán recursos propios.

Un bundle existente será cache hit únicamente si supera la validación integral,
reproduce su ID y coincide en inputs efectivos. Un bundle válido de otra
plataforma será cache hit y conservará su provenance. Un destino incompleto o
incoherente será conflicto y nunca se reparará o sobrescribirá.

### Justificación

La decisión convierte D050 en una representación ejecutable y aplica D051 sin
acoplar la identidad a cambios ajenos. Separa identidad algorítmica, provenance
informativa e integridad de los bytes, evitando dependencias circulares.

### Consecuencias

El schema de provenance exigirá `inputs.config.canonical_policy` y
`software.numpy_version`; `F3_IDENTITY_SOFTWARE_FIELDS` incluirá también
`numpy_version`. F3.6 implementará identidad, serialización, provenance,
checksums, validación integral y publicación. F3.7 realizará la campaña
exhaustiva de concurrencia, fallos y corrupción; F3.8 generará los bundles
reales y F3.9 realizará su auditoría final.

La publicación requiere Linux y un filesystem compatible con
`renameat2(RENAME_NOREPLACE)`. El bundle no contendrá tiempos ni metadata
operativa del lock.

### Alternativas descartadas

- Hash del commit Git completo, por incluir cambios ajenos.
- Hash del bundle como ID, por introducir ciclos con provenance.
- Configuración completa, por vulnerar D051.
- `Path.rename()` como fallback, por no garantizar no-replace.
- Plataforma en identidad, por fragmentar resultados equivalentes.
- Rotura automática de locks por antigüedad, por riesgo de carrera.

### Pendiente

Ninguno sobre el diseño F3.6. La publicación de derivados continúa sujeta a la
revisión ODbL prevista en D045-D046 y F3.9.

# Decisiones pendientes

Esta sección es una vista operativa. Cuando un pendiente se resuelva, se
actualizará su DXXX y se retirará de esta vista sin borrar el historial de la
decisión.

## MVP

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Cerrar el perfil compatible de CrossText2Loc | Sin él no se deben generar imágenes ni embeddings definitivos | Autores y verificación local | No bloquea el diseño; sí la generación definitiva | D007 |
| Confirmar el checkpoint OSM propuesto | Determina si el peso oficial es la opción razonable para Madrid | Autores y experimento | No bloquea el diseño; sí la evaluación definitiva | D013 |
| Concretar únicamente los parámetros experimentales del dataset y evaluación | Fija tamaño, captura y análisis sin convertir hipótesis en hechos | Nosotros y experimento | Sí antes de generar el test final | D029–D031 |

## OSM / Fase 2

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea Fase 2? | Decisión |
|---|---|---|---|---|
| Revisar la política vigente y disponibilidad del endpoint antes de una adquisición real | Los límites del servicio pueden cambiar aunque el diseño esté fijado | Responsable del TFG y ejecución | No para implementar; sí antes de llamar a red | D043, D048 |
| Revisar qué metadata pequeña puede publicarse bajo ODbL | Evita redistribuir datos o derivados sin revisar obligaciones | Responsable del TFG | No para una adquisición local; sí para publicar | D045-D046 |

## CrossText2Loc

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Validar o sustituir el checkpoint provisional de Nueva York | Fija arquitectura, dimensión y pesos del MVP | Verificación local y experimento | Sí antes de evaluar el MVP | D013 |
| Perfil exacto de imagen OSM: footprint, zoom, escala y resolución | Determina compatibilidad con el entrenamiento | Autores y verificación local | Sí | D007 |
| Resolver la inconsistencia de `download_osm_street.py` | El script calcula un recorte pero guarda otra variable | Autores y verificación local | Sí | D007 |

## LLM / preselección

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Revisar el vocabulario concepto–OSM | Determina qué pistas son realmente consultables | Nosotros | Sí para las pistas soportadas; puede empezarse con vocabulario mínimo | D018 |
| Elegir el índice geoespacial local | Permite consultar el mismo snapshot que generó el catálogo | Nosotros | Sí antes de implementar la consulta local | D019 |
| Validar tamaños, radios, tolerancias, pesos y umbrales | Controla el compromiso retención–reducción | Experimento | No para una primera prueba; sí para fijar configuración final | D021 |
| Validar centro frente a celda/buffer | Afecta la asociación de evidencias OSM con candidatos | Experimento | No para una primera prueba | D022 |
| Fijar proveedor/modelo LLM y límites operativos | Afecta coste, latencia y calidad del parsing sin cambiar el contrato | Nosotros y experimento | Sí antes de ejecutar el componente; no para su diseño | D021, D026 |
| Comparar extracción y recuperación multilingüe | Puede cambiar el parsing y el embedding textual | Experimento | No para una primera prueba en un idioma | D024 |

## Dataset / evaluación

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Validar 25 m frente a 50 m u otras granularidades | Cambia coste y error de discretización | Experimento | Sí para fijar la configuración final; no para una prueba mínima | D003 |
| Definir posteriormente la extensión final de Madrid | Determina cobertura y coste final | Nosotros | No para el piloto | D004 |
| Elegir formato físico y completar el esquema del manifest | Afecta loaders e índices; el manifest como fuente canónica ya está aceptado | Nosotros | Sí antes de implementar | D012 |
| Determinar tamaño, participantes y partición | Determina precisión estadística y esfuerzo | Experimento y nosotros | Sí antes de cerrar la recogida | D029 |
| Determinar captura, precisión y regla de bordes | Determina la validez de las métricas | Experimento y nosotros | Sí antes de recoger datos | D030 |
| Determinar métricas principales, thresholds e intervalos | Evita seleccionar métricas después de ver resultados | Experimento de desarrollo | Sí antes de abrir el test | D031 |

## GOTPR

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Obtener el procedimiento de generación de Scene Graphs | Sin él no puede reproducirse Madrid de forma compatible | Autores | No para MVP CrossText2Loc; sí para GOTPR | D011 |
| Determinar la geometría de las scenes | Fija la correspondencia espacial | Autores | No para MVP CrossText2Loc; sí para GOTPR | D011 |
| Definir la relación `candidate_id`–`scene_id` | Conecta GOTPR con el catálogo común | Autores y nosotros | No para MVP CrossText2Loc; sí para GOTPR | D011 |
| Verificar compatibilidad del checkpoint con Madrid | Evita presentar una adaptación incompatible como reproducción | Autores y experimento | No para MVP CrossText2Loc; sí para GOTPR | D011 |

## Satélite

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Elegir proveedor y comprobar permisos | Condiciona descarga, caché y derivados | Proveedor y nosotros | No | D015 |
| Fijar perfil de imagen | Determina comparabilidad con el checkpoint | Código oficial, autores y nosotros | No | D015 |
| Elegir estrategia de utilización o fusión | Puede cambiar el ranking y debe evaluarse | Experimento | No | D009 |

## Street View / VLM

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| No se registran nuevas decisiones de este componente en la pregunta 1 | Se abordará en una decisión específica | Nosotros y proveedor | No | — |

## DialogueVPR

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| No se registran nuevas decisiones de este componente en la pregunta 1 | Se abordará en una decisión específica | Nosotros | No | — |

## TOLoc

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| No se registran nuevas decisiones de este componente en la pregunta 1 | Se abordará en una decisión específica | Nosotros y experimento | No | — |

## GeoBridge

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Aprobar o rechazar su posición como retriever/reranker experimental | Determina la primera ablación y evita una fusión no justificada | Responsable del TFG | No | D037 |
| Obtener licencias de código, checkpoint y release GeoLoc | La disponibilidad pública no concede derechos de uso o redistribución | Autores | No; sí bloquea GeoBridge | D038 |
| Elegir una fuente de imágenes y confirmar almacenamiento/embeddings | La galería visual es imprescindible para el retrieval | Proveedor y nosotros | No; sí bloquea GeoBridge | D038 |
| Validar carga, zero-shot, modalidad y footprint en Madrid | El paper no demuestra nuestro dominio ni nuestras descripciones | Autores y experimento | No; sí para concluir sobre GeoBridge | D039 |

## Licencias/permisos

| Qué hay que decidir | Por qué importa | Quién lo resuelve | ¿Bloquea el MVP? | Decisión |
|---|---|---|---|---|
| Confirmar condiciones del checkpoint y de las imágenes CrossText2Loc | Condiciona uso y publicación de artefactos | Autores y proveedor | No bloquea el diseño; sí antes de distribuir | D007, D013, D016 |
| Confirmar permisos del proveedor satelital | Condiciona almacenamiento y embeddings derivados | Proveedor | No | D015 |
| Confirmar licencias y permisos de GeoBridge/GeoLoc y de la galería visual | Condiciona ejecución, almacenamiento de embeddings y publicación | Autores y proveedor | No para el MVP; sí para la extensión | D038 |

## D097 — Perfil Python local para teselas vectoriales PMTiles

**Estado:** PROPUESTA
**Componente:** Cartografía / frontend MapLibre
**Fecha:** 2026-11-06
**Origen:** Implementación local de P12 con las fuentes OSM F2/F4 restauradas.

### Propuesta

Usar un flujo offline y opcional, aislado del runtime del MVP, para convertir el
PBF F4 regional verificado en un PMTiles local limitado a D004 y un margen de
250 m calculado en EPSG:25830. El prototipo usa PyOsmium para lectura, Shapely
para validar/recortar, `mapbox-vector-tile` para MVT y el writer Python de
PMTiles. El archivo conserva OSM bajo ODbL 1.0 y attribution visible.

La extrusión solo consume valores OSM numéricos explícitos de `height` o
`building:height`; `min_height` se usa como base únicamente si es menor que una
altura explícita válida. `building:levels` no se convierte a metros. La
generación de mapa no interviene en inferencia, selección, ranking, ground truth
ni embeddings.

### Contexto y alternativas

El repositorio tenía un render F4 raster con Mapnik, no un generador vectorial
PMTiles. En este host Windows no había `osmium-tool`, Java, Planetiler, Tippecanoe
ni Docker. Planetiler con un profile propio sería otra alternativa, condicionada
a fijar JVM/profile y comprobar que no descargue datos auxiliares ni infiera
alturas. Reutilizar el render Mapnik existente conservaría el raster y no
habilitaría capas vectoriales/3D. Un proveedor remoto no cumple el requisito
offline/coste cero.

El margen de 250 m es una extensión cartográfica alrededor de la bbox piloto,
equivalente a cinco lados de celda de 50 m; no cambia D004, candidatos ni el
ámbito de evaluación. Sigue siendo una elección de presentación revisable.

### Evidencia y límites

El profile local produjo un PMTiles MVT/GZIP v3 con siete capas, zoom 11–17,
77 teselas y provenance content-addressed. El PBF F4 se usó exclusivamente como
fuente cartográfica; los manifests geométricos son F1, con
`osm_snapshot_id: null`, validados separadamente contra las selecciones F4. El
browser-check ejecutó MapLibre con el PMTiles y GeoJSON F1 locales y una API
fake; no valida FastAPI ni Compose/Nginx real.

### Pendiente

Esta propuesta no se promueve a `ACEPTADA` sin aprobación expresa. Antes de
distribuir el archive debe revisarse el paquete derivado conforme a ODbL. La
validación en PGX/ARM64, Docker Compose/Nginx y hardware objetivo sigue pendiente.

## D098 — Modo aplicación FreeText reutilizable y separado

**Estado:** ACEPTADA
**Componente:** Aplicación integrada / FreeText-v1
**Fecha:** 2026-11-16

### Propuesta

Mantener intacta la autorización científica one-shot y añadir una policy distinta,
`dialogue-vpr-freetext-v1-application`, para uso local reutilizable. Un perfil
aprobado fija identidad, expiry y máximo de sesiones abiertas. El uso acumulativo
no tiene límite de sesiones o descripciones. Cada sesión reserva como máximo 4
Qwen, 4 CT2L y 3 preguntas, con cero retries; cuotas inciertas no se devuelven.

El despliegue queda ligado a `127.0.0.1`, con una sola operación de modelo,
FastAPI/Nginx app-only, SQLite durable, modelos/datos read-only y sin GT, VLM,
referencias ni H38-H61. Cambiar perfil, cuotas, expiry o identidad exige otra
aprobación.

### Aprobación registrada

- Perfil v1: `freetext-application-pgx-20261116-v1`, runtime efímero, supersedido
  tras archivar íntegramente la sesión abierta.
- Perfil v2 aprobado: `freetext-application-pgx-20261116-v2`, versión `2.0.0`,
  runtime `resident-sequential-lazy-v1`.
- Vigencia v2: `2026-11-16T18:34:52Z` a `2027-02-14T18:34:52Z`.
- Sesiones/descripciones acumuladas: ilimitadas (`null`).
- Sesiones abiertas: 1.
- Retención: hasta revisión del TFG.
- Acceso: loopback y túnel SSH, sin exposición pública.
- GPU: secuencial y solo tras acción del usuario; Compose no infiere al arrancar.
- Prueba autorizada: una sesión real, sin VLM ni campañas adicionales.

La aprobación fue emitida expresamente por el operador el 2026-11-16. El perfil
real permanece fuera de Git en `runtime/` y está ligado a policies y executor.

## D099 — Alturas estimadas exclusivamente para visualización MapLibre

**Estado:** ACEPTADA
**Componente:** Aplicación / frontend cartográfico
**Fecha:** 2026-11-16

La aplicación usa `height` OSM explícita cuando existe. Si falta, puede derivar
una altura visual como `building:levels × 3 m`; sin ambos datos usa 9 m. Los tres
casos se distinguen por color y la interfaz declara que niveles/fallback son
estimaciones, no mediciones.

La regla vive únicamente en expresiones `fill-extrusion` del navegador. No
modifica PMTiles, geometrías OSM, catálogo F1, asociaciones F3, embeddings,
CrossText2Loc ni evaluación. `min_height` se respeta cuando existe y se usa una
sola capa de extrusión para no duplicar capas base/partes.

## D100 — Validador específico y evidencia de rechazos FreeText

**Estado:** PROPUESTA
**Componente:** Aplicación / Qwen textual
**Fecha:** 2026-11-16

Separar la validación DialogueVPR del contrato histórico F5 para distinguir
incapacidad, negación factual, entidades, direcciones y números/unidades. Ante
rechazo se conservaría un sidecar diagnóstico excluido de retrieval. La propuesta
mantiene cero retries y requiere nueva identidad/perfil D098 antes de activarse.

## D101 — Selección grounded y formulación controlada separadas

**Estado:** PROPUESTA
**Componente:** DialogueVPR / preguntas
**Fecha:** 2026-11-16

Mantener el selector determinista actual como nivel semántico y estudiar variantes
lingüísticas controladas, reproducibles y auditables como nivel de presentación.
El contrato transporta intención, evidencia, hipótesis, utilidad y pregunta
canónica sin mutarlas; la equivalencia del texto visible queda pendiente de
revisión humana. El estudio vive fuera del runtime; cualquier activación exige
policy versionada y regeneración D098.

## D102 — DialogueVPR visual generativo con Qwen3-VL-8B

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Qwen3-VL / Mapillary
**Fecha:** 2026-11-16

Preparar una policy nueva en la que Qwen3-VL-8B sea el único componente que
decide `ASK` o `STOP` y redacta una pregunta libre a partir de imágenes Mapillary
de candidatos CT2L e historial. La selección determinista se limita al panel de
evidencia: reserva Top-20, Top-3 protegido, tres candidatos espacialmente diversos,
seis candidatos y máximo ocho imágenes cacheadas. No selecciona intención ni usa
GT, métricas, referencias, H38-H61, outputs VLM o píxeles para construir el panel.

El prototipo offline vive fuera de `src/tfg_phase0/` y `backend/atlas_api/` para
no cambiar la identidad D098. Los contratos exigen evidencia identificable,
respuestas libres, abstención y cero retries. D100 y D101 no se activan. La policy
no pasa a `ACEPTADA`, no entra en el runtime y no sustituye al selector actual
hasta completar una inferencia real autorizada, revisión de preguntas, perfil
nuevo y aprobación expresa.

### Autorización y resultado del smoke

El operador autorizó el 2026-11-16 exactamente una carga y una inferencia máxima
Qwen3-VL-8B sobre una fixture development no sellada, sin red, descargas, GT,
H38-H61 o retries. El intento cargó los pesos una vez, pero terminó antes de
`model.generate()` por incompatibilidad entre LM Format Enforcer 0.11.3 y
Transformers 5.9.0: el adaptador importa `PreTrainedTokenizerBase` desde
`transformers.tokenization_utils`, donde esa versión no lo expone.

El worker persistió `STOP/OUTPUT_INVALID` como fallback fail-closed. No es una
decisión generada por Qwen3-VL, no valida la calidad del chatbot y no autoriza un
segundo intento. D102 queda aceptada exclusivamente para el smoke consumido; la
integración E0-E3, el cambio de D098 y cualquier nueva inferencia siguen pendientes
de propuesta y autorización nuevas.

### Corrección preparada posterior

La incompatibilidad se corrige mediante un alias process-local que verifica la
identidad de `PreTrainedTokenizerBase` y el tipo del tokenizer antes de importar
LMFE. No se parchea `site-packages`. La policy 0.2.0 sustituye además `const: []`
por la restricción schema equivalente `type=array,maxItems=0`, compatible con
LMFE 0.11.3. Tests CPU confirman replay completo y uso desde `generate()` de
Transformers 5.9.0. El nuevo perfil permanece pendiente y no amplía la autorización
consumida.

### Resultado del segundo smoke

El perfil `d102-qwen3-vl-8b-isolated-smoke-compat-20261116-v2` fue aprobado
expresamente para una carga y una inferencia. El gate pasó y el modelo cargó sus
750 tensores en aproximadamente 91 s. `model.generate()` comenzó una vez, pero no
terminó dentro del timeout de 90 s. El worker persistió
`STOP/WORKER_TIMEOUT` como fallback determinista, no como decisión del VLM. No
hubo retry, pregunta ni salida Qwen3-VL validable. La autorización queda consumida.

## D103 — FreeText-v1 como base única del DialogueVPR visual

**Estado:** ACEPTADA
**Componente:** DialogueVPR / arquitectura FreeText
**Fecha:** 2026-11-16

FreeText-v1 es la base funcional definitiva del nuevo DialogueVPR visual. No se
creará un sistema conversacional paralelo. Se preservan descripción original,
respuestas literales, historial, Qwen3-8B, CT2L exhaustivo, ciclo E0-E3, rankings,
máximo de tres preguntas, parada, persistencia, SSE, frontend y último ranking
válido.

El cambio futuro sustituirá únicamente el puerto de selección/formulación de
preguntas por un questioner visual desacoplado con contrato `ASK|STOP`. Qwen3-VL
es la implementación inicial; la interfaz permitirá comparar posteriormente
DQ-Pilot preentrenado sin entrenamiento. Esta decisión no autoriza modificar D098,
integrar backend/SSE, desplegar frontend ni iniciar reranking u OSM.

## D104 — Instrumentación y optimización inicial del questioner visual

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Qwen3-VL / rendimiento
**Fecha:** 2026-11-16

Preparar un smoke diagnóstico con telemetría atómica incremental y un panel
reducido de cuatro candidatos/cuatro imágenes, sin sustituir la referencia de
seis/ocho. La variante usa prompt compacto, `max_new_tokens=256`, mismos pesos,
BF16, SDPA y constrained decoding ASK/STOP.

El profiling CPU mide 5.632 tokens visuales/6.139 totales para ocho imágenes y
2.816/3.054 para cuatro. JPEG y preprocessing CPU permanecen por debajo de 100 ms;
no explican el timeout. LMFE completa STOP en ~233 ms de callbacks, pero el replay
ASK canónico revela una tokenización contextual no aceptada en un token que cruza
el cierre de string/campo. D104 sigue propuesta hasta evaluar esta limitación y
obtener autorización expresa de una inferencia instrumentada.

### Resultado del smoke autorizado

El gate pasó y Qwen3-VL cargó una vez. La telemetría persistió 96,28 s de carga,
4 imágenes decodificadas y 17,534/17,536 GB CUDA asignada/reservada. El intento
falló en `multimodal_processing` al serializar `SizeDict`, antes de guidance o
`model.generate()`. No hubo retry ni salida del modelo. La autorización queda
consumida y D104 permanece `PROPUESTA`.

### Worker endurecido posterior

La telemetría adopta normalización tipada fail-closed, publicación atómica
verificada, sidecar de emergencia, reconciliación de `running` y commit conjunto
respuesta/telemetría. Un perfil nuevo queda pendiente; no amplía la autorización
consumida ni modifica D103/D098.

### Resultado del smoke endurecido D104-v2

Qwen3-VL cargó y generó 256 tokens en una única llamada. El primer callback llegó
a 2,25 s; generación duró 46,43 s y LMFE acumuló 30,17 s. La salida alcanzó
`max_new_tokens` y quedó como JSON truncado; el worker publicó fallback
`STOP/OUTPUT_INVALID`. Sin `commit.json`, no hay éxito ni decisión VLM validada.
D104 permanece `PROPUESTA` y la autorización queda consumida.

## D105 — Contrato compacto grounded y XGrammar

**Estado:** PROPUESTA
**Componente:** DialogueVPR / contrato ASK-STOP
**Fecha:** 2026-11-16

Sustituir para futuros smokes el payload D104 generado por un contrato compacto:
ASK `a/q/c/i` y STOP `a/r`. Versiones, tipo de respuesta y referencias resueltas
se materializan en host. Los aliases C1-C4/I1-I4 se derivan del contexto congelado
y el modelo no puede emitir refs fuera de enums autorizados.

La validación combina JSON Schema Draft y reglas semánticas slot-imagen,
incertidumbre, no repetición y no exposición de IDs/coordenadas. XGrammar 0.2.1
queda propuesto como decoder: acepta ASK mínimo/típico/máximo y STOP con tokenizer
Qwen real; LMFE 0.11.3 rechaza las tres tokenizaciones ASK medidas. D105 no está
autorizada para GPU ni integrada en D103/FreeText-v1.

### Resultado del smoke D105

Qwen3-VL generó un JSON ASK compacto completo en 49 tokens con XGrammar. Draft
pasó, pero la validación semántica rechazó la pregunta por no incluir
unknown/unobservable. El worker publicó fallback `STOP/OUTPUT_INVALID`; no hubo
commit ni ASK válido. D105 reduce generación a 7,26 s y decoder a 2,93 s, pero
permanece `PROPUESTA` y la autorización queda consumida.

## D106 — Cláusula de incertidumbre materializada por host

**Estado:** PROPUESTA
**Componente:** DialogueVPR / materialización de preguntas
**Fecha:** 2026-11-17

El modelo genera únicamente el núcleo libre de la pregunta visual. El host añade
de forma versionada e idempotente «Si no lo sabes o no puedes comprobarlo,
indícalo.». La política no selecciona intención, rasgo, candidatos o imágenes y
no añade contenido visual.

El core se valida por longitud, forma interrogativa, IDs/coordenadas, repetición y
grounding slot-imagen antes de materializar. La pregunta final conserva core y
hash, refs resueltas, policy/version y cláusula host. STOP no se modifica. D106
permanece propuesta y sin autorización GPU/integración FreeText-v1.

### Preparación D106.1

La ruta GPU queda implementada con XGrammar, telemetría endurecida, materializador
D106, sidecar raw local, fallback y commit final. El perfil D106 CPU anterior no
se reutiliza; una identidad nueva permanece pendiente. Esta preparación no cambia
el estado `PROPUESTA` ni autoriza inferencia.

### Resultado del smoke D106.1

Qwen3-VL generó ASK válido y se publicó commit coherente. Core: «¿Dónde está el
paso de cebra en la imagen?». La cláusula host se añadió correctamente. Es éxito
técnico, pero la calidad queda pendiente: «en la imagen» no es apropiado para el
usuario y el grounding visual no pudo revisarse en esta interfaz. D106 permanece
`PROPUESTA`; autorización consumida.

## D107 — Calidad lingüística y revisión humana de grounding

**Estado:** PROPUESTA
**Componente:** DialogueVPR / calidad de preguntas
**Fecha:** 2026-11-17

Clasificar preguntas como ACCEPT, TRANSFORM o REJECT respecto a referencias al
medio interno. TRANSFORM se limita a eliminar un único adjunto locativo exacto
como «en la imagen/foto/fotografía» cuando la pregunta restante sigue superando
D106. No se sustituyen palabras, perspectiva, objetos o relaciones.

Toda salida permanece no publicable hasta revisión humana de visibilidad,
discriminación, respondibilidad y presuposición. Las refs estructurales no prueban
grounding visual. D107 no modifica D106.1 histórico ni activa runtime.

## D107.1 — Evidencia visual y discriminación corregidas

**Estado:** PROPUESTA
**Componente:** DialogueVPR / revisión visual humana
**Fecha:** 2026-11-17

Separar por imagen `visible`, `verified_absent`, `unverifiable`, `occluded` y
`contradictory`, con fiabilidad independiente. Ausencia no verificable nunca se
convierte en contradicción o ausencia. La presencia compartida del mismo objeto no
demuestra discriminación.

La aceptación puede basarse en presencia frente a ausencia verificable, relación
espacial distinta, atributo distinto o contradicción fiable; no exige presencia
bilateral. Preguntas espaciales requieren evidencia que permita responder una
relación desde el lugar. D107 histórico permanece byte-exacto.

### Resultado de la revisión humana

El usuario confirmó la revisión como `autor-tfg`. I1 quedó `unverifiable`, sin
reclamar ausencia; I2 `visible`. La discriminación espacial y respondibilidad in
situ no quedaron demostradas y la presuposición falló. Decisión: `reject` para
publicación automática. Validación D107.1 PASS.

## D108 — Auditoría de evidencia y estrategia de preguntas visuales

**Estado:** PROPUESTA
**Componente:** DialogueVPR / evidencia / Qwen3-VL / DQ-Pilot
**Fecha:** 2026-11-17

La auditoría determina que el éxito técnico D106.1 no prueba suficiencia visual.
El panel cubría cuatro candidatos con una asociación geométrica por candidato,
pero tres cámaras estaban fuera de sus celdas y usaban FOV hipotético. La
selección protegía Top-3, añadía un candidato por diversidad geográfica y escogía
una sola imagen por candidato mediante prioridad geométrica. No optimizaba
contraste visual, respondibilidad ni ganancia de información.

El prompt pedía una diferencia visible y una pregunta grounded/respondible, pero
no definía ausencia verificable, presuposición, relación in situ ni el carácter
proxy de las fotografías. El schema acreditaba aliases y asociaciones, no una
base discriminativa bilateral. D107.1 confirma presencia del paso en I2 y deja I1
como no verificable; no se atribuye al modelo una diferencia correcta.

Se proponen, sin aprobación de ejecución, variantes controladas de prompt,
contraste estructurado, asociación geométrica, diversidad y multivista. Todas
conservan generación y respuestas libres; no introducen un catálogo determinista.
La ampliación de cuatro a ocho imágenes queda condicionada a una auditoría CPU de
utilidad: duplicaría de 2.816 a 5.632 los tokens visuales medidos.

DQ-Pilot se identifica como Qwen2.5-VL-7B ajustado por SFT+GRPO sobre el pipeline
DlgPR. Recibe cuatro imágenes Top-4 de CMPL e historial, genera
`<think>/<question>`, carece de STOP adaptativo y usa cinco rondas con un testigo
sintético sobre captions privilegiados. Su comparación con Qwen3-VL exige separar
calidad de pregunta y geolocalización, así como reproducción DQ-Cities y
transferencia CT2L/Mapillary.

D108 no autoriza inferencias, descarga de DQ-Pilot, integración en FreeText-v1,
reranking, OSM, despliegue o apertura de H38-H61. El informe completo y los gates
del siguiente piloto están en
[D108_VISUAL_EVIDENCE_AND_QUESTION_STRATEGY_AUDIT.md](D108_VISUAL_EVIDENCE_AND_QUESTION_STRATEGY_AUDIT.md).

## D109 — Piloto comparativo de questioners

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Qwen3-VL / evaluación ciega / DQ-Pilot
**Fecha:** 2026-11-17

Se congela como diseño un piloto development pareado con D106.1 como baseline V0
y V1 como única variante primaria. V1 conserva pregunta/respuesta libres y la
cláusula host, pero dirige la pregunta al entorno del usuario, declara Mapillary
como proxy, exige contraste comprobable, evita presuposiciones/referencias internas
y favorece STOP ante evidencia insuficiente. V2-V5 quedan reservadas.

La cohorte contiene H26, H27, H28, H29, H31, H33, H36 y H37. Los paneles se
derivan mecánicamente del baseline CT2L Top-100, catálogo 50 m, inventario y caché
Mapillary mediante la política D106.1, sin GT, referencias, métricas, píxeles u
outputs VLM. Los ocho paneles tienen 4/4 candidatos/imágenes y cero outputs.

La comparación prevista son 16 inferencias Qwen3-VL bajo una carga, cero retries,
seguidas por doble revisión ciega y adjudicación. ASK, STOP del modelo y fallback
técnico permanecen separados. Calidad de pregunta y geolocalización no se mezclan.

DQ-Pilot es viable solo como estudio posterior: checkpoint Apache-2.0, código MIT,
dataset CC BY-NC 4.0, stack y benchmark propios, cinco rondas y ausencia de STOP.
Su adaptación Mapillary/CT2L no constituye reproducción oficial.

D109 no autoriza GPU, inferencias, descarga de DQ-Pilot, integración, despliegue,
reranking, OSM o apertura de H38-H61. Véase
[D109_QUESTIONER_COMPARATIVE_PILOT_PROTOCOL.md](D109_QUESTIONER_COMPARATIVE_PILOT_PROTOCOL.md).

## D110 — Cobertura y calidad Mapillary por celda

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Mapillary / selección visual
**Fecha:** 2026-11-17

La auditoría determina que el selector D102/D106/D109 es metadata-only y
cache-first. Prioriza clase geométrica, ambigüedad y distancias; `quality_score`
solo desempata después. No comprueba blur, exposición, oclusión, relevancia,
representatividad o duplicados perceptuales. El radio de 100 m se mide desde la
superficie de la celda, no desde su centro, y el FOV perspective es hipotético.

Sobre los 32 slots D109 se registran 7.070 asociaciones inventariadas y 1.619
cacheadas. Diecinueve slots tienen interior cacheada y trece no. Treinta tienen al
menos una alternativa nominal bajo geometría estricta y screening CPU; 27/23
tienen capacidad metadata para dos/tres secuencias. Dos slots solo disponen de
asociaciones cacheadas ambiguas/incompatibles en su contexto. Son estimaciones, no
aceptaciones visuales.

Se propone para un experimento posterior un selector jerárquico: interior estricto
con calidad/representatividad revisadas; exterior solo con geometría y revisión de
encuadre; en otro caso evidencia insuficiente sin completar panel ni alterar CT2L.
Calidad técnica, relevancia, orientación, representatividad, diversidad y
suficiencia permanecen dimensiones separadas. Multivista se limita inicialmente a
una comparación 1 frente a hasta 2 vistas; 3 vistas queda reservada.

D110 no implementa el selector, no cambia D109 y no autoriza GPU, VLM, descargas,
integración, reranking, DQ-Pilot o H38-H61. Informe:
[D110_MAPILLARY_CELL_COVERAGE_AND_QUALITY_AUDIT.md](D110_MAPILLARY_CELL_COVERAGE_AND_QUALITY_AUDIT.md).

## D111 — Revisión bifásica y simulación del selector

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Mapillary / revisión humana / simulación CPU
**Fecha:** 2026-11-17

Se prepara un paquete cache-only para los 18 candidatos únicos D109 con 18
originales y 32 alternativas mecánicas, 50 imágenes únicas. La ambigüedad se
recalcula sobre un ámbito fijo de 18 celdas. Las alternativas son interiores
estrictas o exteriores compatibles únicas, sin GT, VLM, red o descargas. Dos
candidatos quedan sin alternativas y no se completan artificialmente.

La revisión se divide físicamente: fase 1 contiene solo píxeles y refs opacas;
fase 2 revela geometría únicamente tras importar una fase 1 completa y ligada por
SHA-256. Ambas interfaces exportan JSON, pero la autoridad es el validador Python.
No se generan aprobaciones humanas automáticas.

La simulación provisional mecánica obtiene cobertura S0/S1/S2/S3 de 18/11/16/16
candidatos y 18/11/16/32 vistas. Estos números no son aceptación visual; blur,
iluminación, oclusión, relevancia, representatividad y complementariedad permanecen
pendientes de revisión humana.

D111 no implementa el selector real, no cambia D109/FreeText-v1 y no autoriza
GPU, inferencias, descargas, DQ-Pilot, reranking o H38-H61. Informe:
[D111_MAPILLARY_EVIDENCE_REVIEW_AND_SELECTOR_SIMULATION.md](D111_MAPILLARY_EVIDENCE_REVIEW_AND_SELECTOR_SIMULATION.md).

### Resultado humano final

Una rectificación humana autorizada corrigió exclusivamente el estado de
cobertura de `KF67767F51E`; la fase 2 v2 validó 18 candidatos y 50 vistas. La
revisión final contiene 29 accept, 20 reject y 1 review; cinco candidatos quedan
sin evidencia suficiente.

La simulación alineada obtiene cobertura aceptada S0/S1/S2/S3 de 13/12/13/13 y
13/12/13/14 vistas. S2 mantiene cobertura histórica pero selecciona 13/13 vistas
de calidad acceptable y representativas. S3 solo añade una segunda vista cuya
complementariedad esté demostrada respecto de la primaria S2, sin ganar cobertura.

Se recomienda proponer para D112 S2 jerárquica con una vista por defecto,
exteriores cercanas bajo gates estrictos e insuficiencia explícita; multivista
solo adaptativa. No se implementa ni acepta todavía. Informe:
[D111_FINAL_HUMAN_REVIEW_AND_POLICY_DECISION.md](D111_FINAL_HUMAN_REVIEW_AND_POLICY_DECISION.md).

## D112 — Selector Mapillary jerárquico offline

**Estado:** PROPUESTA
**Componente:** DialogueVPR / Mapillary / selector de evidencias
**Fecha:** 2026-11-17

Implementar, solo tras aprobación, una variante offline desacoplada basada en S2:
interior estricta de calidad/representatividad suficiente; exterior única,
orientada y próxima solo como fallback; en otro caso
`insufficient_visual_evidence` sin alterar CT2L. Una segunda vista queda opcional
y deshabilitada por defecto.

El guard exterior de 15 m es una hipótesis development derivada de D111, no un
umbral aceptado ni generalizable. D112 no autoriza GPU, inferencia, integración en
FreeText-v1, reranking, descargas o test sellado.

### Implementación offline autorizada

El selector puro, policy, schema, CLI y tests quedan implementados fuera de
`src/tfg_phase0` y runtime. Sobre annotations D111 validadas selecciona 13/18
candidatos, con 11 interiores, 2 exteriores y 5 insuficientes; las 13 vistas son
acceptable, representative y accept. Sin señales externas se abstiene 18/18,
por lo que no se presenta como quality gate automático.

El matching global maximiza cobertura antes de coste agregado y no recibe rank,
score, texto o GT. Segunda vista permanece deshabilitada. D112 continúa
`PROPUESTA` para integración/piloto GPU; la implementación offline autorizada no
acepta el guard como universal ni modifica FreeText-v1. Informe:
[D112_MAPILLARY_EVIDENCE_SELECTOR_V2.md](D112_MAPILLARY_EVIDENCE_SELECTOR_V2.md).

## D113 — Señales visuales automáticas por dimensión

**Estado:** PROPUESTA
**Componente:** DialogueVPR / quality gate / relevancia / representatividad
**Fecha:** 2026-11-17

No existe un evaluador automático validado que complete todas las señales D112.
Se propone una arquitectura desacoplada por dimensión: screening CPU, geometría,
quality evaluator, relevance evaluator y representativeness evaluator producen
predicciones con provenance; un composer genera el bundle y D112 se abstiene si
falta cualquier señal requerida.

El baseline CPU D110 sobre 50 vistas D111 cubre 100 % pero deja pasar las seis
vistas de calidad humana no aceptable: 6 falsos pases, 12 % de la población.
`quality_score` separa descriptivamente la muestra, pero no se fija cutoff por
riesgo de ajuste retrospectivo. Qwen quality existe como código, pero tiene cero
runs reales bajo ese contrato y requiere autorización independiente.

D113 solo congela diseño, schema de prediction y baseline CPU. No implementa ni
ejecuta un evaluador VLM, no modifica D112 y no autoriza GPU, DQ-Pilot, runtime o
H38-H61. Informe:
[D113_AUTOMATIC_VISUAL_SIGNAL_EVALUATION_PLAN.md](D113_AUTOMATIC_VISUAL_SIGNAL_EVALUATION_PLAN.md).

### D113.1 implementada en CPU

Se implementan puerto físico sin contexto de candidato, predicciones tipadas,
caché content-addressed, compositor dimensional, adapter D112 fail-closed y
métricas agrupadas. El screening CPU solo produce FAIL/ABSTAIN/ERROR, nunca PASS.
Relevance y representativeness permanecen NOT_IMPLEMENTED, por lo que la fixture
produce cero annotations D112.

La implementación vive fuera del runtime y no modifica D112. D113.2 queda
preparada como request no aprobada: 50 vistas, una carga Qwen3-VL-8B, máximo 50
llamadas, cero retries y quality-only. Informe:
[D1131_VISUAL_SIGNAL_INFRASTRUCTURE_CPU.md](D1131_VISUAL_SIGNAL_INFRASTRUCTURE_CPU.md).

### Resultado D113.2

El piloto autorizado completó una carga y 50 llamadas quality-only con cero
retries. Solo 2 outputs fueron válidos, ambos REVIEW/ABSTAIN; 48 incumplieron la
coherencia decisión-reason codes y quedaron ERROR. Cobertura de decisión 0 % y
error 96 %. La variante exacta se descarta y no alimenta D112. No se relaja ni
repara el contrato. Informe:
[D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md](D1132_QWEN3_VL_QUALITY_PILOT_RESULTS.md).

## D114 — Contrato de calidad por observaciones

**Estado:** PROPUESTA
**Componente:** VLM / quality gate / D113.1
**Fecha:** 2026-11-17

Sustituir el contrato D113.2 de decisión+reason codes por tres campos del modelo:
`defects`, `severity`, `observability`. PASS/FAIL/ABSTAIN se derivan exclusivamente
en host; combinaciones inválidas son ERROR y nunca se reparan.

La validación CPU exhaustiva cubre 1.584 combinaciones: 985 válidas, 599 inválidas,
985/985 aceptadas por XGrammar con tokenizer real, máximo 41 tokens bajo budget
96. Existe una sola ruta PASS. El piloto GPU de 12 vistas permanece no autorizado.
Informe: [D114_AUTOMATIC_MAPILLARY_QUALITY_GATE_REDESIGN.md](D114_AUTOMATIC_MAPILLARY_QUALITY_GATE_REDESIGN.md).

### Intento GPU autorizado

El modelo cargó una vez pero no se ejecutaron inferencias: la imagen concreta
contenía LMFE/interegular y no XGrammar. Se consume la autorización con 1 carga,
0 calls y 0 retries. Decisión `REDESIGN_REQUIRED`; D114 permanece propuesta y no
se sustituye decoder ni se integra. Informe:
[D114_GPU_QUALITY_PILOT_RESULTS.md](D114_GPU_QUALITY_PILOT_RESULTS.md).

## D114.1 — Entorno Docker XGrammar

**Estado:** PROPUESTA
**Componente:** Infraestructura VLM / XGrammar / Docker
**Fecha:** 2026-11-17

Se crea sin red una imagen derivada nueva con XGrammar 0.2.1 y apache-tvm-ffi
0.1.9, usando wheels reconstruidos desde distribuciones locales ARM64/Python 3.12
y hashados. La imagen original LMFE queda intacta.

El preflight dentro de la imagen verifica versiones/hashes, tokenizer/vocab/EOS,
schema, 985 replays válidos, 599 inválidos, adversariales, budget 96 y worker sin
fallback LMFE; no carga pesos ni inicializa CUDA. Resultado `GO_FOR_AUTHORIZATION`.
El request GPU v2 permanece no aprobada. Informe:
[D1141_XGRAMMAR_DOCKER_COMPATIBILITY_AND_PREFLIGHT.md](D1141_XGRAMMAR_DOCKER_COMPATIBILITY_AND_PREFLIGHT.md).

### Resultado D114.2

El piloto v2 supera el contrato: 12/12 válidos, 0 invalid, 0 retries, con 8 PASS y
4 FAIL. Frente a D111: TP=8, FP=0, TN=1, FN=3; false-fail 27,3 %. Se decide
`CONTINUE_VALIDATION`, no promoción: una negativa y 12 vistas no bastan, y el
modelo sobredetectó defectos severos en tres vistas humanas acceptable. No se
alimenta D112 ni se inicia D115. Informe:
[D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md](D1142_QWEN_QUALITY_GPU_PILOT_RESULTS.md).

## D114.3 — Protocolo ampliado de quality gate Mapillary

**Estado:** PROPUESTA, BLOQUEADA POR ANOTACIÓN Y AUTORIZACIÓN
**Componente:** VLM / calidad técnica Mapillary
**Fecha:** 2026-11-17

Se congela una muestra de 74 fotografías reales: 50 D111 y 24 vistas cache-only
seleccionadas sin outputs del modelo, labels humanas o GT. Las 12 predicciones
D114.2 se reutilizan y el máximo futuro queda en 62 inferencias físicas, una
carga y cero retries. Las 24 nuevas permanecen pendientes de anotación humana
ciega; señales CPU solo priorizan revisión y no constituyen labels.

El request GPU queda `approved=false` y `gpu_authorized=false`. No se modifica el
contrato D114, no se alimenta D112 y no se inicia D115. Informe:
[D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md](D1143_MAPILLARY_QUALITY_VALIDATION_PROTOCOL.md).

### Resultado de ejecución D114.3

Las 24 anotaciones humanas pasan schema e invariantes y quedan congeladas sin
contaminación. La campaña autorizada carga Qwen una vez, pero las tres primeras
llamadas terminan ERROR porque el root read-only impide crear `/root/.triton`;
se aplica la parada predeclarada, con 0 outputs válidos, 0 retries y 59 no
ejecutadas. La cobertura global queda 12/74 al reutilizar D114.2. Se decide
`REDESIGN_QUALITY_GATE`, sin promoción, D112 o D115. Informe:
[D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md](D1143_MAPILLARY_QUALITY_VALIDATION_RESULTS.md).

## D114.4 — Caché Triton y preflight de escritura

**Estado:** PROPUESTA, GPU NO AUTORIZADA
**Componente:** Infraestructura VLM / XGrammar / Triton
**Fecha:** 2026-11-17

Se confirma que XGrammar selecciona Triton para logits CUDA y que Triton intenta
crear `/root/.triton/cache` al no existir override. D114.3 usó HOME `/root` y
rootfs read-only. Se propone `TRITON_CACHE_DIR=/run/d1144-triton/cache` sobre
tmpfs dedicado, más cachés auxiliares efímeras bajo `/tmp`.

El preflight write/fsync/read/delete y seis negativos pasan sin GPU, CUDA o pesos.
El wrapper repite los probes antes de delegar. Decisión
`GO_FOR_NEW_GPU_AUTHORIZATION`; request futuro no aprobado. Informe:
[D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md](D1144_TRITON_CACHE_PREFLIGHT_AND_RECOVERY.md).

## D114.5 — Recuperación GPU de quality Mapillary

**Estado:** EXPERIMENTO COMPLETADO, REDISEÑO REQUERIDO
**Componente:** VLM / quality gate Mapillary
**Fecha:** 2026-11-17

La recuperación D114.5 completa una carga y 62/62 inferencias con caché Triton
aislada: 40 PASS, 16 FAIL, 6 ABSTAIN, 0 ERROR y 0 retries. Combinada con D114.2,
la muestra de 74 produce TP=48, FP=0, TN=7, FN=13; false-fail 21,3 %.

Las panorámicas alcanzan 63,6 % false-fail frente a 12 % convencional;
`SEVERE_ARTIFACTS` aparece en siete panorámicas, todas humanas acceptable y FAIL.
Decisión `REDESIGN_QUALITY_GATE`: no promoción, D112 o D115. Informe:
[D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md](D1145_MAPILLARY_QUALITY_GPU_RECOVERY_RESULTS.md).

## D114.6 — Diagnóstico y rediseño controlado de quality

**Estado:** PROPUESTA, EVIDENCIA DIAGNÓSTICA INSUFICIENTE
**Componente:** VLM / quality gate Mapillary
**Fecha:** 2026-11-17

La auditoría confirma 13 falsos rechazos y sesgo panorámico: los siete
`SEVERE_ARTIFACTS` son panoramas humanos acceptable. Las simulaciones post hoc
sugieren un mapping conservador A+C+D+E basado en instrucciones, formato y
abstención, pero no constituyen validación.

Falta revisión humana causal de 26 casos y no hay panorámicas negativas en D114.5.
Tras excluir secuencias development solo quedan cuatro secuencias panorámicas
independientes locales. Decisión `NEEDS_MORE_DIAGNOSTIC_EVIDENCE`; no promoción,
D112 o D115. Informe:
[D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md](D1146_MAPILLARY_QUALITY_GATE_REDESIGN.md).

## D114.8 — Cierre pragmático del quality gate

**Estado:** CERRADA CON POLÍTICA CONSERVADORA OFFLINE
**Componente:** VLM / quality gate Mapillary
**Fecha:** 2026-11-17

La revisión causal D114.7 valida 26/26, pero contó con asistencia de IA y no es
anotación humana independiente. Solo dos casos se diagnostican severos; la
proyección normal, defectos limitados y sobreexposición local explican gran parte
de los FAIL excesivos.

Se congela D114.8 offline: SA panorámico y OE no corroborado pasan de FAIL a
ABSTAIN; nunca a PASS. Los defectos corroborados permanecen FAIL. Simulación
development: 48 PASS/10 FAIL/16 ABSTAIN, 0 false pass, false-fail 5,9 %, coverage
78,4 %. Decisión `CLOSE_WITH_CONSERVATIVE_POLICY`; no integración automática.
Informe:
[D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md](D1148_MAPILLARY_QUALITY_FINAL_DIAGNOSIS_AND_CLOSURE.md).

## D115 — Relevancia y representatividad para S2-A

**Estado:** MECÁNICA IMPLEMENTADA, SEÑALES SEMÁNTICAS BLOQUEADAS
**Componente:** Mapillary / selector automático
**Fecha:** 2026-11-17

Se implementa una capa offline aditiva sin modificar D112: quality D114.8,
relevance image-only, representativeness association-aware, diversidad y reservas
por secuencia. Metadata-only devuelve NOT_IMPLEMENTED para las dos dimensiones
semánticas: 0/18 selected y 18 insuficientes.

El techo humano D111 reproduce 13/18 mediante el core D112 intacto. Decisión
`S2A_MECHANICS_IMPLEMENTED / NEEDS_VALIDATED_SEMANTIC_EVALUATORS`; request VLM
preparado y no autorizado. Informe:
[D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md](D115_MAPILLARY_VISUAL_RELEVANCE_AND_REPRESENTATIVENESS.md).

## D115.1 — Preflight de evaluadores semánticos

**Estado:** PROPUESTA, GPU NO AUTORIZADA
**Componente:** Mapillary / Qwen relevance y suitability
**Fecha:** 2026-11-17

Se implementan dos contratos separados: relevance image-intrinsic y suitability
visual condicionada, sin inferir geografía. Representativeness PASS solo es
posible en interiores con geometry gate passing; 23 exteriores abstienen por host.

Preflight XGrammar: 192/192 relevance, 64/64 suitability y 768 mappings; máximo
35 tokens, reserva 61. Fixture: 50 imágenes, 27 interiores; campaña 77 calls, una
carga, cero retries. Decisión `GO_FOR_GPU_AUTHORIZATION`; request pendiente/no
autorizado. Informe:
[D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md](D1151_MAPILLARY_SEMANTIC_EVALUATORS_PREFLIGHT.md).

## D115.2 — Campaña semántica GPU

**Estado:** CERRADA CON FALLBACK
**Componente:** Mapillary / relevance y suitability
**Fecha:** 2026-11-17

La campaña completa 77/77 calls, una carga, 0 retries y 0 ERROR. Relevance produce
43 PASS/7 ABSTAIN y 0 FP, pero solo existe una negativa y queda abstained.
Suitability produce 23 PASS/27 ABSTAIN y un falso PASS sobre referencia
`partially_representative`.

La simulación S2-A selecciona 10/18 e incluye ese falso PASS. Decisión
`CLOSE_WITH_FALLBACK`: no alimentar D112, no integrar ni recalibrar de nuevo.
Informe:
[D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md](D1152_MAPILLARY_SEMANTIC_GPU_EVALUATION_RESULTS.md).

## DQ-Pilot — Preparación de evaluación DialogueVPR

**Estado:** BLOQUEADA POR RESPUESTAS Y RANKINGS PAREADOS
**Componente:** DialogueVPR / evaluación CT2L
**Fecha:** 2026-11-17

Se distingue la política Atlas implementada del DQ-Pilot oficial, que no dispone
de source/checkpoint/datasets/answerer local ni reproducción. Se congela protocolo
A0/A1/A2/A3 con GeoRecall@10(100 m) primaria y referencias post-freeze.

Readiness development: 0/8. H26 solo tiene A3 E0-E2 y tres respuestas; H27 sigue
pendiente; H28/H29/H31/H33/H36/H37 no iniciadas. Decisión
`PILOT_NOT_READY / BLOCKED_PENDING_HUMAN_ANSWERS_AND_PAIRED_RANKINGS`; no GPU ni
apertura H38-H61. Informe:
[DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md](DQ_PILOT_DIALOGUEVPR_EVALUATION_PREPARATION.md).

## DQ-DEV.1 — Readiness de trayectorias pareadas

**Estado:** BLOQUEADA POR RUNNER GENÉRICO, AUTORIZACIONES Y RESPUESTAS
**Componente:** DialogueVPR development / frontend aislado
**Fecha:** 2026-11-17

Se implementa estación CPU development aislada de D098, con persistencia,
reanudación, respondent ciego, operador de rankings e import de checkpoints/A0-A3.
H26 conserva respuestas y E0-E2; planifica A0/R1/R2 nuevos sin re-preguntar.

H27-H37 quedan preparados secuencialmente: 21 Qwen, 42 CT2L y 21 respuestas
máximas, 0 retries. Falta generalizar el runner H26-only y autorizar por etapa.
Decisión `BLOCKED_WITH_SPECIFIC_DEPENDENCIES`; 0 GPU/GT/H38. Informe:
[DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md](DQ_DEV1_DIALOGUEVPR_PAIRED_EVALUATION_READINESS.md).

## DQ-DEV.2 — Runner genérico y requests H26

**Estado:** READY PARA SOLICITAR AUTORIZACIÓN H26
**Componente:** DialogueVPR / runtime transaccional development
**Fecha:** 2026-11-18

Se implementan modos answer/retrieval/paired con puertos CPU, call IDs,
autorización exacta, checkpoints atómicos e idempotencia. Worker CT2L exhaustivo
valida request antes de cargar y adapter externo conserva autorización.

Se preparan tres requests H26 independientes A0/R0, A2/R1 y A2/R2, todos pending;
templates H27-H37 sin auto-next. Decisión
`READY_FOR_H26_RETRIEVAL_AUTHORIZATION`; 0 GPU/CT2L real. Informe:
[DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md](DQ_DEV2_GENERIC_DIALOGUE_RUNNER_READINESS.md).

## DQ-DEV.3 — Ejecución H26 detenida tras fallo pre-ranking

**Estado:** PARTIAL_EXECUTION_WITH_CHECKPOINTS
**Fecha:** 2026-11-18

La auditoría y `stable-swap-v2` pasaron con D098 como único PID permitido. A0/R0
consumió su autorización pero el worker devolvió 1 antes de publicar ranking; el
adapter no persistió stderr. Cero retries: A0 no se repite y A2/R1–R2 no se
inician. Cero rankings/inferencias completadas, GT o H38–H61. D098 intacto.

El adapter queda endurecido para persistir supervisor en una futura fase, lo que
exige nuevos plan/request/hash/autorización. Informe:
[DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md](DQ_DEV3_H26_EXHAUSTIVE_RETRIEVAL_RESULTS.md).

## DQ-DEV.4 — Diagnóstico y recuperación observable A0

**Estado:** READY_FOR_NEW_A0_AUTHORIZATION
**Fecha:** 2026-11-18

El comando DQ-DEV.3 heredaba un Python host sin dependencias CT2L; el adapter
además descartaba stderr. Se fija backend Docker F511 por image ID y supervisor
atómico con attempt/stdio/returncode/tiempos/validación del universo. 14 tests de
fallos CPU pasan; dry-run no consume autorización ni inicia subprocess.

Nuevo A0 pending, sin reutilizar la autorización consumida ni las A2 previas.
Informe:
[DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md](DQ_DEV4_CT2L_FAILURE_DIAGNOSIS_AND_RECOVERY_READINESS.md).

## DQ-DEV.5 — A0 bloqueado antes de autorización por validador de universo

**Estado:** BLOCKED_BY_INTEGRITY_FAILURE
**Fecha:** 2026-11-18

La auditoría byte-exacta pasa, pero el supervisor congelado compara el orden del
ranking con el orden canónico de almacenamiento. A3/E0 demuestra sin GT que el
mismo conjunto de 253 IDs aparece en orden distinto y sería rechazado. Tampoco
se validan scores finitos. Se detiene antes de autorización, gate y GPU: 0 calls.

Informe:
[DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md](DQ_DEV5_H26_A0_DOCKER_RETRIEVAL_RESULT.md).

## DQ-DEV.5.1 — Validador CT2L v3

**Estado:** READY_FOR_A0_AUTHORIZATION
**Fecha:** 2026-11-18

Supervisor/adapter nuevos separan set hash y ranking order hash, validan scores
finitos en `[-1,1]`, monotonía y tie-break exacto. A3/E0 pasa read-only. Nuevo A0
pending; dry-run sin subprocess/GPU. V2/DQ-DEV.4 permanecen congelados.

Informe:
[DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md](DQ_DEV51_CT2L_RANKING_VALIDATOR_CORRECTION.md).

## DQ-DEV.5.2 — A0 falla observable en verificación Git pre-model

**Estado:** FAILED_WITH_OBSERVABLE_DIAGNOSTICS
**Fecha:** 2026-11-18

Preflight PASS y una autorización A0 consumida. El worker falla antes de modelo:
`git rev-parse HEAD` devuelve 128 dentro del mount CVG; adapter omitió
`safe.directory`. Supervisor preserva stderr/returncode/tiempos. 0 ranking, retry,
A2 o segundo PID GPU. D098 intacto.

Informe: [DQ_DEV52_H26_A0_EXECUTION_RESULT.md](DQ_DEV52_H26_A0_EXECUTION_RESULT.md).

## DQ-DEV.5.3 — `safe.directory` específico para CVG

**Estado:** READY_FOR_NEW_A0_AUTHORIZATION
**Fecha:** 2026-11-18

Adapter nuevo inyecta tres variables Git solo al proceso Docker. `rev-parse`
real en F511 sin GPU pasa rc 0, stderr vacío y commit `6910d274...1218`.
Supervisor V3/worker intactos. Nuevo A0 pending y dry-run sin consumo/modelos.

Informe: [DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md](DQ_DEV53_CVG_GIT_RUNTIME_FIX_AND_A0_READINESS.md).

## DQ-DEV.5.4 — A0 bloqueado por OOM CUDA concurrente

**Estado:** FAILED_WITH_OBSERVABLE_DIAGNOSTICS
**Fecha:** 2026-11-18

Git/preflight pasan y una llamada A0 consume autorización. CT2L verifica/carga
en CPU, pero `model.eval().to(cuda)` falla con `cudaErrorMemoryAllocation` junto
a D098. 0 ranking/retry/A2; supervisor y stderr completos. No se detiene D098.

Informe: [DQ_DEV54_H26_A0_RECOVERY_RESULT.md](DQ_DEV54_H26_A0_RECOVERY_RESULT.md).

## DQ-DEV.5.5 — Liberación controlada de Atlas/D098

**Estado:** READY_FOR_NEW_A0_AUTHORIZATION
**Fecha:** 2026-11-18

Se demuestra sesión waiting sin transición y persistencia en volumen
`atlas-app-state`. Se detienen solo frontend/API/resource-monitor; D098 deja de
estar activo, checkpoints intactos. Contenedores conservados detenidos. Gate
posterior PASS con 0 compute y ~85,5 GB disponibles. Nuevo A0 pending, 0 CT2L.

Informe: [DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md](DQ_DEV55_DOCKER_RESOURCE_RELEASE_AND_CT2L_READINESS.md).

## DQ-DEV.5.6 — H26 A0/R0 completado

**Estado:** H26_A0_R0_COMPLETED
**Fecha:** 2026-11-18

Con Atlas detenido, CT2L termina exit 0 y publica ranking A0 completo/validado de
253 candidatos. Supervisor host falla post-output por ranking root 0600; bytes se
preservan, chmod 0644 no cambia SHA y checkpoint terminal se recupera con evento
Docker exit 0. Cero retry/Qwen/A2/GT. Siguiente: preparar A2/R1, no iniciarlo.

Informe: [DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md](DQ_DEV56_H26_A0_POST_RESOURCE_RELEASE_RESULT.md).

## DQ-DEV.5.7 — Publicación 0644 y H26 A2/R1

**Estado:** H26_A2_R1_COMPLETED
**Fecha:** 2026-11-18

Nuevo publicador fchmod 0644 pre-publicación + no-clobber resuelve lectura
cross-UID. A2/R1 usa ES1/respuesta humana congelados y completa 253 candidatos
en una llamada, supervisor directo, stderr vacío e idempotencia PASS. A0 intacto.

Informe: [DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md](DQ_DEV57_H26_A2_R1_EXECUTION_RESULT.md).

## DQ-DEV.5.8 — H26 A2/R2 completado

**Estado:** H26_A2_R2_COMPLETED
**Fecha:** 2026-11-18

ES2 y dos respuestas humanas congeladas alimentan una única recuperación A2/R2.
Ranking 253 válido/publicado 0644, supervisor exit 0 e idempotencia PASS. Se
comparan A0/R0-A2/R1-A2/R2 sin GT; no se infiere mejora geográfica. Sin R3/E3.

Informe: [DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md](DQ_DEV58_H26_A2_R2_EXECUTION_AND_RANKING_COMPARISON.md).

## DQ-DEV.5.9 — Bundle H26 y cohorte preparada

**Estado:** H26_BUNDLE_AND_COHORT_READY
**Fecha:** 2026-11-18

H26 se consolida A0/A1/A2/A3 hasta R2, con aliases A2/R0=A0 y A1=A3/E0 y
ausencias R3/E3 explícitas. H27–H37 tienen solo ES0 real: 7 requests A0 y 7 Qwen
E0 pending, ninguno aprobado. Restan 42 CT2L, 21 Qwen y 21 respuestas humanas.

Informe: [DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md](DQ_DEV59_H26_BUNDLE_AND_COHORT_READINESS.md).

## DQ-DEV.6.0 — H27 A0/R0 completado

**Estado:** H27_A0_R0_COMPLETED
**Fecha:** 2026-11-18

Una llamada CT2L sobre ES0 original produce ranking 253 válido/0644/idempotente.
A2/R0 reutilizará A0. Qwen E0 no se ejecuta: request/model existen, pero falta
congelar/testear plan paired + worker en la frontera integrada. Otras consultas
intactas.

Informe: [DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md](DQ_DEV60_H27_A0_R0_EXECUTION_RESULT.md).

## DQ-DEV.6.1 — Qwen H27 E0 paired listo

**Estado:** H27_QWEN_READY_FOR_AUTHORIZATION
**Fecha:** 2026-11-18

Se reutiliza el worker histórico Qwen, congelando seis dependencias científicas.
Adapter nuevo traduce paired/compile_en, valida artefacto histórico y publica
proyección plana CompilerPort. Snapshot metadata-assisted PASS; plan/request
pending y dry-run sin modelo/GPU/CT2L.

Informe: [DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md](DQ_DEV61_H27_QWEN_PAIRED_ADAPTER_READINESS.md).

## DQ-DEV.6.2 — Policy visual Qwen3-VL questioner

**Estado:** VISUAL_DIALOGUEVPR_IMPLEMENTED_READY_FOR_PILOT
**Fecha:** 2026-11-18

Policy nueva separada del selector determinista: Qwen3-VL decide ASK/STOP,
candidatos, imágenes, OSM y pregunta; host solo valida/materializa incertidumbre.
Orquestador literal iterativo, puerto común futuro DQ-Pilot, worker GPU V1 y
piloto H26 A3/E0 pending. 0 inferencias y no integración D098.

Informe: [DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md](DQ_DEV62_DIALOGUEVPR_QWEN3VL_QUESTION_GENERATOR_IMPLEMENTATION.md).

## DQ-DEV.6.3 — Piloto visual bloqueado por revisión de panel

**Estado:** H26_VISUAL_E0_BLOCKED_BY_PANEL
**Fecha:** 2026-11-18

Identidades y auditoría CPU pasan: 4 imágenes, 0 duplicados/near-duplicates dHash,
4 quality screens. No existe revisión humana exacta ni capacidad visual en esta
interfaz para confirmar utilidad/representatividad/answerability. Se detiene antes
de stable-swap, autorización o GPU. Paquete ciego I1-I4 pending.

Informe: [DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md](DQ_DEV63_H26_VISUAL_QUESTION_GPU_PILOT_RESULT.md).

## DQ-DEV.6.4 — Revisión panel PASS, launcher visual falla pre-model

**Estado:** H26_VISUAL_E0_FAILED
**Fecha:** 2026-11-18

Se registran quality/representativeness I1-I4 declaradas por usuario y se aprueba
panel; criterios semánticos se difieren post-pregunta. Preflight PASS y auth única
consumida. El comando usa Python host sin Torch en vez de F511: 0 model loads,
0 inferencias, sin ASK/STOP/fallback. Requiere launcher Docker nuevo.

Informe: [DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md](DQ_DEV64_H26_VISUAL_PANEL_REVIEW_AND_GPU_PILOT_RESULT.md).

## DQ-PILOT.33 — Instrumentación de swap antes de reconsiderar tolerancias

**Estado:** PROPUESTA, pendiente de aprobación expresa; no implementada.
**Fecha:** 2026-11-20.

El rechazo previo fue una página de `pswpin` global sin delta de swap-out,
reclaim directo u OOM. La observación pasiva de 60 s fue estable, pero dejó
constancia de swap casi lleno y ausencia de atribución al worker. Se recomienda
conservar el gate actual, sin reintentar, y mejorar primero timestamps, deltas,
lecturas del cgroup disponible y persistencia parcial del postflight. No se acepta
ninguna tolerancia numérica de swap ni se prepara autorización nueva.

La reserva/caducidad impiden reutilizar la aprobación original aunque su archivo
inmutable conserve `authorization_consumed=false`. Una futura recuperación debe
preservar el intento cerrado. Riesgos y pruebas CPU propuestas:
[DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md](DQ_PILOT33_SWAP_GATE_DIAGNOSIS.md).

## DQ-PILOT.34 — Instrumentación aprobada, protecciones conservadas

**Estado:** IMPLEMENTADA bajo petición expresa DQ-PILOT.34, solo instrumentación.
**Fecha:** 2026-11-20.

Se implementan timestamps, deltas, cgroups y persistencia del postflight aun con
fallo. Las condiciones previas del gate, los límites y el contrato de inferencia
permanecen iguales; 40 tests CPU pasan. La ausencia de métricas opcionales del
cgroup se declara sin añadir gates, y una ocupación cgroup no se presenta como I/O.

La lectura pasiva localiza swap ocupado en sesiones/servicios persistentes sin
demostrar causantes históricos. Con aproximadamente 92,3 GiB disponibles y sin
presión activa observada, se recomienda plantear recuperación para otro intento
con los límites actuales, sin exigir vaciar/ampliar swap. Esto no acepta una
relajación, no modifica la reserva fallida ni concede autorización GPU nueva.
La preparación de recuperación/paquete/autorización sigue pendiente.

Riesgos y evidencias:
[DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md](DQ_PILOT34_MEMORY_INSTRUMENTATION_AND_SWAP.md).

## DQ-PILOT.35 — Segundo intento manual sin reutilizar reservas

**Estado:** IMPLEMENTADA la preparación bajo petición expresa; GPU no autorizada.
**Fecha:** 2026-11-20.

El segundo intento usa identidad/registro/contrato nuevos y reserva de ejecución
por intento; conserva el primer `FAILED`, su aprobación y telemetría sin cambios.
La identidad y hashes forman parte de la autorización y del binding del resultado.
No permite preparar otro «segundo intento» competidor ni repetir el mismo una vez
reservado. Comparte la exclusión GPU previa, con gates/generación intactos.

El paquete pasó 61 tests CPU, worker real sin modelo/GPU y preflight focalizado.
Esto autoriza declarar preparación compatible, no éxito de inferencia ni una
aprobación GPU. Siguiente gate: consentimiento explícito para la identidad y los
hashes registrados, seguido de preflight vivo. No CT2L/DQ-Pilot automático.

Evidencia: [DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md](DQ_PILOT35_QWEN_E0_RECOVERY_AUTHORIZATION.md).

## DQ-PILOT.35 — Operación aprobada y cerrada sin relajar el gate

**Estado:** EJECUCIÓN AUTORIZADA CERRADA `FAILED`; política sin cambios.
**Fecha:** 2026-11-20.

La aprobación expresa vinculó una carga/inferencia Qwen E0 al intento 2 y los
tres hashes del paquete. Preflight vivo pasó; el gate detuvo la carga real por
incremento global de reclaim directo (+67 scan y +67 steal), sin swap I/O u OOM
observados. Cgroup sin esos incrementos: no se adjudica causalidad al worker.

Se mantienen código/umbrales y reserva única. Postflight registra por separado
terminación verificada y CUDA compute vacío, sin convertir la divergencia global
en un release integral válido. La sesión durable queda intacta; sus flags
históricos no se presentan como telemetría del intento ejecutado. No hay salida
E0 válida ni base para ejecutar CT2L. La autorización no puede reutilizarse.

Siguiente decisión pendiente: si realizar diagnóstico pasivo focalizado del
reclaim antes de plantear recuperación nueva. No se acepta automáticamente una
tolerancia ni se prepara tercer intento/autorización. El consentimiento para
esta operación no concede permiso para otras etapas o cambios de política.

Evidencia: [DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md](DQ_PILOT35_QWEN_E0_ATTEMPT2_RESULT.md).

## DQ-PILOT.36 — Propuesta B de vigilancia de reclaim, pendiente de aprobación

**Estado:** PROPUESTA; solo simulación CPU implementada, gate vivo sin cambios.
**Fecha:** 2026-11-20.

Se recomienda conservar preflight estricto, swap sin tolerancia, memoria/PSI/OOM,
restricciones y timeout; durante ejecución permitir vigilancia del primer
reclaim global sin corroboración y detener repetición dentro de 10 s, presión
reciente elevada o señales del cgroup. No se inventa tasa segura de páginas a
partir de un evento ni se interpreta cgroup cero como memoria CUDA exhaustiva.

Motivo: evento único observado con recuperación de caché/MemFree, PSI breve y
swap/OOM cero; la carga detenida impide comprobar aislamiento futuro. B permite
examinar continuación, no garantiza seguridad ni éxito. La ventana usa la escala
PSI existente; detector por totales/recurrencia son reglas nuevas propuestas.
Riesgo residual: presión brusca o asignaciones restringidas entre muestras, swap
sin margen y reclaim benigno recurrente que todavía podría causar STOP.

73 tests CPU pasan; no aprobación humana de política ni autorización GPU nueva.
Siguiente decisión: aprobación explícita de B para implementación mínima,
incluyendo postflight que conserve warnings sin repetir igualdad acumulada.
Preparar tercer intento y autorizar GPU serán pasos separados, no iniciados.

Evidencia: [DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md](DQ_PILOT36_RECLAIM_DIAGNOSIS_AND_POLICY_PROPOSAL.md).

## DQ-PILOT.37 — B implementada bajo petición expresa, no activa por defecto

**Estado:** IMPLEMENTADA y VALIDADA CPU bajo petición DQ-PILOT.37; sin GPU.
**Fecha:** 2026-11-20.

Se incorpora B versionada exclusivamente al lanzador Qwen E0, con binding exacto
de política/version/hash en plan autorizado y sin modificar A original/default.
La vigilancia usa incrementos nuevos; registra episodios, cierra tras 10 s y
detiene recurrencia. PSI por totales explicita µs/ns/porcentajes; no se cambian
umbrales ni se añaden cupos de páginas/swap.

Postflight conserva warnings sin igualdad acumulada falsa, pero no acredita
liberación sin registro Torch/CUDA/terminación suficiente ni borra un fallo.
Timeout, single-use, preflight y control de exclusión se conservan. 95 tests CPU
verifican contrato y ciclo con mocks; no validan seguridad GPU ni el flujo final.

Ambos FAILED y sesión intactos; no nueva identidad/autorización. La aprobación
para implementar B no autoriza GPU ni su activación en otros componentes. Revisión
del usuario pendiente antes de preparar el tercero; el contrato actual no se
amplió a esa identidad ni se activó un pipeline posterior.

Evidencia: [DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md](DQ_PILOT37_POLICY_B_CPU_IMPLEMENTATION.md).

## DQ-PILOT.38 — Vinculación exclusiva de B al tercer intento manual

**Estado:** ACEPTADA la preparación por petición expresa DQ-PILOT.38;
ejecución GPU PENDIENTE DE EXPERIMENTO y autorización específica.
**Fecha:** 2026-11-20.

Se añade un contrato/worker/lanzador exclusivos del intento 3 en la misma sesión,
sin alterar consumidores previos, inferencia DQ32, A default ni B/ciclo DQ37.
Request, plan y pending vinculan B/código/historial/modelo/parámetros/paths;
el worker comprueba código/identidad/manifiesto antes de cargar. Lock común,
reserva por intento y rechazo de aprobación antigua/consumida/caducada conservados.
No continuación CT2L/DQ-Pilot ni selección automática B por otras sesiones.

122 tests CPU y validación del worker real ARM64 CPU/offline pasan; preflights
pasivos PASS, sin nuevo resultado Qwen. Ambos FAILED y sesión original intactos.
No se creó aprobación ni se consumió autorización; el registro nuevo es preparación,
no ejecución. La selección B autorizada para preparar no demuestra seguridad GPU
ni aprueba un cuarto intento. Swap/cgroup/CUDA unificada siguen con riesgos conocidos.

Evidencia: [DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md](DQ_PILOT38_QWEN_E0_ATTEMPT3_AUTHORIZATION.md).

## DQ-PILOT.38 — Ejecución B expresamente aprobada, cerrada por STOP

**Estado:** ACEPTADA exclusivamente la ejecución del intento 3 por el usuario;
operación cerrada FAILED, no aprobación para modificar protecciones o reintentar.
**Fecha:** 2026-11-20.

Se ejecutó una invocación con preflight vivo PASS y paquete/B/hashes exactos.
PSI reciente global some/full superó 0,10 % durante la carga; se detuvo y verificó
el contenedor propio/CUDA. Sin salida E0, tiempos finales de carga/inferencia ni
evidencia Torch de liberación: esos campos no se inventan. El postflight conserva
STOP y distingue terminación/CUDA observada de liberación interna no acreditada.

No cambio automático de B, umbral PSI o swap ante el fallo. Host PSI/reclaim no
prueba atribución al worker y cgroup cero no demuestra aislamiento CUDA completo.
Sesión y dos intentos previos intactos, autorización usada no reutilizable, sin
cuarto intento, CT2L o DQ-Pilot. Siguiente decisión corresponde al usuario.

Evidencia: [DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md](DQ_PILOT38_QWEN_E0_ATTEMPT3_RESULT.md).

## DQ-PILOT.49 — Observar el reclaim global antes de otra carga E0

**Estado:** PROPUESTA. **Fecha:** 2026-11-22.

El control pasivo no reprodujo los pulsos de DQ38/DQ48, pero tampoco alcanzó
su nivel de `MemFree`. No se puede atribuir los STOP a un proceso ni justificar
una variante del cargador por ese resultado. La siguiente observación pasiva
propuesta separa reclaim de archivo y de anónimas, compacción y memoria libre
por zona, en relación con los cgroups. No se inicia esa observación ni se
prepara otra carga; worker y política B quedan intactos.

Evidencia: [comparación pasiva DQ-PILOT.49](DQ_PILOT49_PASSIVE_MEMORY_COMPARISON.md).

## DQ-PILOT.50 — No repetir Qwen E0 sin un factor corregible demostrado

**Estado:** PROPUESTA. **Fecha:** 2026-11-22.

Mantener worker y B intactos. El reclaim de archivo y PSI global son observables;
no se conoce el disparador ni la evolución del host sin STOP. Reconsiderar solo
si una evidencia nueva justifica un cambio acotado y medible, con autorización
separada para preparar paquete y para ejecutar. Esto no autoriza cargar modelos.

Evidencia: [diagnóstico DQ-PILOT.50](DQ_PILOT50_E0_MEMORY_DECISION.md).

## DQ-PILOT.51 — Separar reproducción histórica de inferencia nueva

**Estado:** PROPUESTA. **Fecha:** 2026-11-22.

Usar un modo local opt-in y de procedencia fijada para verificar interfaz,
persistencia y revisión sin desbloquear el Gate B. En la reproducción H27 se
conservan intactos ranking, panel y pregunta EN; cualquier traducción manual
exige aceptación explícita por pregunta y no se atribuye a Qwen. Responder
no crea E1 ni habilita un worker. No habilitar el modo en un despliegue público.

Evidencia: [reproducción H27](DQ_PILOT51_HISTORICAL_REPLAY.md).

## DQ-PILOT.52 — Operaciones visuales ligadas al ranking y GPU por etapas

**Estado:** PROPUESTA. **Fecha:** 2026-11-22.

Reutilizar el contrato y buzón supervisados para panel, pregunta y traducción,
sin lanzar desde FastAPI. Mantener el worker oficial intacto y proponer un
lease exclusivo compartido por supervisores por host, con liberación verificada
antes de otra carga. El éxito CPU no autoriza una ejecución ni modifica DQ50.

Evidencia: [puente visual supervisado](DQ_PILOT52_SUPERVISED_DIALOGUE.md).

## DQ-PILOT.53 — Distinguir cierre interno y salida supervisada

**Estado:** PROPUESTA. **Fecha:** 2026-11-22.

Conservar las mediciones nativas del worker DQ17 aunque queden asignaciones
antes de salir, y exigir una prueba independiente del contenedor, cgroup y host
para publicar la pregunta o conceder otro lease. Mantener one-shot y no tratar
una sonda inaccesible como ausencia de procesos o de modelos. El perfil Compose
de CPU no constituye autorización ni despliegue GPU.

Evidencia: [DQ53](DQ_PILOT53_SUPERVISED_WORKER_CPU.md) y [postflight histórico DQ18](DQ_PILOT18_GPU_PHASE_A_RESULT.md).

## DQ-PILOT.56 — Worker visual directo en GB10, sin imagen nueva

**Estado:** PROPUESTA. Reutilizar el `venv` de DQ18 con unidad systemd propia,
gate previo a carga, sondeo de Ollama en loopback y comprobación de cgroup tras
salir. Conservar worker y políticas intactos; no confundir preparación CPU con
aprobación GPU. [Evidencia](EXPERIMENTS.md#dq-pilot56--supervisión-dq17-en-el-host-cpu).

## Q1 GB10 — Aislamiento compatible con CUDA

**Estado: `ACEPTADA` para la integración y pruebas sin pesos.** El lanzamiento existente usa un bootstrap
que verifique namespaces privados de red e IPC, ausencia de capacidades y
descriptores de socket heredados, filtro seccomp acotado y Landlock contra
sockets por ruta antes de ejecutar el worker. No basta con permitir `AF_UNIX`
ni con solicitar `PrivateNetwork=yes` sin verificar el namespace efectivo.
Si falla cualquier control, no arrancar el worker ni degradar el aislamiento.

El postflight y la política de liberación de StageLease se mantuvieron sin
cambios. El [diagnóstico integrado](EXPERIMENTS.md#sesión-integral--aislamiento-cuda-integrado-en-dq56)
no valida la pila del modelo ni protege por sí solo accesos generales a
archivos. Una futura Q1 requerirá operación nueva, plan sellado y autorización
separada.

## DQ-PILOT.58 — Evidencia histórica fuera de producción

**Estado:** PROPUESTA. Conservar la solicitud de DQ17 sin cambios y separar
la identidad de validación, el formato y el destino de evidencia. Reutilizar
el lease del host y el postflight sin introducir endpoints ni relajar los
409. [Identidad del paquete](EXPERIMENTS.md#dq-pilot58--validación-histórica-aislada-h27).

## TFG-INTEGRACIÓN-FINAL — Separar buzón y recibo de exclusión

**Estado:** PROPUESTA; implementación parcial comprobada en CPU. El supervisor
del host usa una única raíz persistente y el éxito de cada etapa debe coincidir
con su recibo de liberación, leído por FastAPI desde un montaje de solo lectura
distinto del buzón. Los perfiles históricos no autorizan ni alimentan este
pipeline. No se autoriza GPU ni se modifica la política B.
