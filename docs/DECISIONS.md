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

## DQ56 — Tratamiento del reclaim global durante la carga de Q1

**Aceptada para la validación técnica autorizada del 23 de noviembre.** En una
operación real, registrar un único `WARNING` provisional si solo cambia el
reclaim global directo y la telemetría requerida está completa. La siguiente
muestra debe confirmar estabilidad dentro de 3 s; un segundo pulso, incluso no
consecutivo, detiene la operación. Se mantienen las guardas pre/postflight,
40 GiB, PSI `avg10` de 0,10 %, el STOP inmediato por presión registrada, swap u
OOM, el límite de ejecución y StageLease. El host registra PSI acumulado; el
cgroup aporta PSI, `memory.stat` y `memory.events`. La memoria unificada y el
driver pueden sufrir presión fuera del cgroup; no se interpreta un cgroup
estable como prueba de que todo el host está estable.

**Ajuste v3 autorizado.** `total` de PSI acumula microsegundos de espera; no es
`avg10`, que expresa un porcentaje suavizado en 10 s. El máximo del delta
global de `some` y `full` (no se suman) puede optar al aviso si no supera
100 µs, no coincide con reclaim ni con presión local y la sonda es completa.
100 µs equivalen al 0,01 % del intervalo nominal de 1 s; no se cambia el
umbral `avg10` de 0,10 %. Reclaim y PSI comparten un solo aviso por operación,
incluso tras confirmar estabilidad; una combinación de ambos, un incremento
mayor o un segundo pulso detienen la carga. El cgroup no captura necesariamente
presión de memoria unificada causada fuera de él, por ejemplo en el driver.

**Ajuste v4 autorizado para Q1.** Por encima de los 100 µs previos, el único
aviso provisional de una operación real puede admitir un pulso de hasta
2.000 µs y como máximo el 0,20 % del intervalo medido, si este no supera 3 s. Solo se amplía la
clasificación del PSI global aislado y no corroborado. Se exige una siguiente
muestra limpia en ≤3 s y un segundo pulso sigue deteniendo la operación. No se
relajan `avg10`, RAM, reclaim, swap, OOM, presión local, comprobaciones de
telemetría ni StageLease. Los pulsos `some`/`full` no se suman.
[Pruebas y resultado](EXPERIMENTS.md#2026-11-23--dq56-v4-stop-por-swap-durante-la-transferencia).

**Loader secuencial: probado en GB10, sin completar la carga.** El propietario
autorizó un único intento eliminando solo la concurrencia de materialización en
DQ17. Se mantuvieron DQ56 v3, el *warmup* de CUDA, BF16, dispositivo y modelo.
El STOP en 148/729 no valida la carga completa ni autoriza reintentos.
[Resultado de la ejecución](EXPERIMENTS.md#2026-11-23--q1-secuencial-en-gb10-stop-durante-la-carga).

## Q1 — Carga directa de H27 con supervisión actual

**`BLOQUEADA` en la sesión actual:** se probó la colocación directa de
pesos desde los shards sin cambiar la política DQ56 ni las guardas
diagnósticas. H27 acredita una generación histórica, no que supere las
guardas de hoy. La única ejecución autorizada se detuvo en 206/729 sin
Q1. No se relanza. [Evidencia y cierre](DQ_Q1_DIAGNOSTIC.md#resultado-de-la-única-q1-con-carga-directa-h27).

La [revisión retrospectiva de las tres rutas](DQ_Q1_GB10_TECHNICAL_CLOSURE.md)
no aporta una corrección verificable de bajo riesgo. Se conserva el estado
`BLOQUEADA`; la sesión queda fuera de las métricas de mejora por diálogo.

## Q1 — Prioridad a la variante íntegramente CPU

**Aceptada por el propietario para preparación y validación sin inferencia
real.** La latencia de carga y generación no justifica descartar la ruta CPU.
Usar solo DQ-Pilot para formular las preguntas oficiales; Qwen3-VL-8B queda
reservado para reranking posterior. Se preservan E0, CT2L y panel Mapillary.
No cambiar DQ56, StageLease ni el host. La reemisión `cpu_resident` **no está
autorizada para inferencia**; la primera validación real exige una aprobación
explícita de un solo intento. [Evidencia y plan CPU](DQ_CPU_RESIDENT.md).

**Actualización:** el propietario aprobó después un único intento real solo
para `24102f5d-20d6-4ed7-b5d7-a7a821d0c847`. La autorización se consumió con
[la primera Q1 real en CPU](DQ_CPU_RESIDENT.md#resultado-del-único-intento-autorizado).
No extiende el alcance a traducción, otras inferencias ni cambios de guardas.

**Aceptación funcional de Q1:** el propietario acepta la pregunta nativa para
el piloto interactivo sin certificar discriminación. Se prioriza la secuencia
Q1–Q3 con respuestas humanas y actualización LLM/CT2L tras cada respuesta,
incluida Q3; el reranking final y las optimizaciones quedan para después.
Se autoriza implementar identidad ES con confirmación humana y sin invocar
un traductor si la salida ya es española. No se autorizan inferencias
posteriores por esta decisión. [Registro operativo](DQ_CPU_RESIDENT.md#aceptación-funcional-registrada-e-identidad-es-activa).

**Aprobación del panel E1:** el propietario aprobó expresamente solo las cuatro
fotos Mapillary del panel para preparar Q2. La declaración recibida en
conversación se persistió vía FastAPI. No equivale a una aprobación de
generación; la operación queda pendiente de autorización por separado.
[Recibo y alcance](DQ_CPU_RESIDENT.md#panel-e1-aceptado-y-plan-q2-sellado-sin-inferencia).

## DQ56 — Micro-PSI global no corroborado en CPU

**Aceptada para CPU.** Presupuesto de 100 µs por ventana móvil de 10 s,
tope por intervalo `min(100 µs, 0,20 %)`, sin sumar `some` y `full`, solo
sin corroboración local o global de presión y con telemetría verificable.
Es una excepción conservadora, no un umbral de peligro calibrado.
Se conservan las demás guardas, la ruta CUDA, StageLease y el postflight.
La autorización administrativa de reemisión E1 no autoriza inferencias.
[Implementación y pruebas](DQ_Q2_PSI_RECOVERY.md#implementación-y-paquete-reemitido).

## Q2 — Recuperación administrativa de un fragmento rechazado

**Aceptada solo para la operación `12c0bd04-9eb7-41b8-8b87-73b0b674d955`.** Se
autoriza el fragmento literal especificado, con offsets y hashes verificados y
confirmación humana de español. El terminal original sigue rechazado. La
revisión perceptual es obligatoria antes de admitir la respuesta; la excepción
no autoriza inferencia ni cambia el límite operativo de preguntas.
[Registro](DQ_Q2_PSI_RECOVERY.md#recuperación-literal-aplicada-y-publicada).

**Propuesta para la fase posterior:** estudiar [Single, Flexible y Batch](DIALOGUEVPR_OPTIMIZATION_PLAN.md),
con preferencia de estudio por Flexible, sin seleccionar todavía la configuración
definitiva ni implementar las variantes.

## Resumen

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
| D095 | Aplicar diálogo adaptativo de hasta tres preguntas | ACEPTADA | DialogueVPR / orquestación |
| D096 | Mantener la evidencia visual opcional y no vinculante en DialogueVPR | ACEPTADA | DialogueVPR / VLM |
| D097 | Usar `stable-swap-v2` para H26 con major faults como diagnóstico | ACEPTADA | Operación / DialogueVPR |
| D098 | Reconocer negaciones observacionales españolas con coma sin convertir incertidumbre en negación | ACEPTADA | DialogueVPR / interpretación |
| D099 | Fijar la reserva dinámica Top-50 para OSM y VLM y los dos cortes Top-10 | ACEPTADA | Sistema integrado |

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

**Estado:** PROPUESTA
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

## D097 — `stable-swap-v2` para H26

**Estado:** ACEPTADA
**Componente:** Operación / DialogueVPR
**Fecha:** 2026-11-09
**Origen:** aprobación expresa del responsable tras la ventana reservada H26.

### Decisión

Para H26, `stable-swap-v2` conserva como bloqueos duros swap-in/out, reclaim
directo, OOM, PSI de memoria, RAM mínima/estable, procesos GPU ajenos y modelos
Ollama residentes. `pgmajfault` se conserva y publica como métrica diagnóstica,
pero no bloquea por sí sola cuando todas las señales anteriores están limpias.

`stable-swap-v1` no se modifica y continúa disponible para los protocolos que ya
lo referencian. La política v2 solo puede utilizarse cuando el plan y las
autorizaciones la declaran explícitamente y sus hashes corresponden al runner.

### Justificación

`pgmajfault` es un contador global del host: incluye lecturas de páginas de archivo
de procesos no relacionados y no identifica por sí solo presión peligrosa. En la
ventana reservada H26 se observaron 14 major faults durante 66,54 s, pero cero
swap I/O, reclaim directo/kswapd, OOM, PSI, procesos compute u Ollama residente;
la RAM permaneció en 108,61–108,78 GB con 0,167 GB de oscilación. Tratar esos 14
eventos aislados como veto impedía progresar sin añadir evidencia de riesgo.

No se relajan los umbrales de las señales de presión real ni se autorizan retries.
La aprobación de esta decisión no autoriza inferencia: Qwen y CT2L requieren
autorizaciones nuevas y separadas para attempt-002.

## D098 — Negaciones observacionales españolas

**Estado:** ACEPTADA
**Componente:** DialogueVPR / interpretación
**Fecha:** 2026-11-09
**Origen:** defecto reproducido con la primera respuesta humana H26 y corrección
solicitada expresamente por el responsable.

### Decisión

`interpret_answer` reconoce `no` seguido de espacio o coma como inicio de una
negación observacional. Las reglas de incertidumbre se evalúan antes y conservan
como no informativas expresiones como «No sé», «No puedo comprobarlo» y «No se
distingue». No cambian selección de preguntas, acumulación, retrieval o modelos.

### Trazabilidad

El estado H26 original que clasificó la respuesta como `ambiguous` permanece
inmutable. Una reproducción corregida desde E0, pregunta y respuesta congelados
produjo polaridad negativa y ES1. La generación EN1 autorizada fue rechazada por
el validador estructural y no se reintentó; este fallo no invalida la corrección
del parser ni autoriza reparar una salida no persistida.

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

Usar Qwen3-VL-8B como único VLM. La política previa a evaluación independiente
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

## DialogueVPR Flexible — Validación offline y ensayo CPU propuesto

**Implementación offline autorizada.** Una pregunta principal y hasta dos
aclaraciones del mismo referente, con respuesta conjunta, revisión dirigida
y raw privado trazable. El controlador se comprobó con dobles para E0–E3.

**PENDIENTE DE EXPERIMENTO.** Comparación de un solo mensaje de sistema
conciso con tres paneles pareados. Requiere preflight y autorización
expresa. Flexible es la opción preferida para evaluar. Batch queda
condicionado al presupuesto interactivo y a la calidad.
[Contrato, evidencia y criterios](DQ_FLEXIBLE_OFFLINE.md).

**Preparación autorizada y completada.** Los tres planes de
`FLEX-CPU-CONCISE-01` superaron preflight. Una generación E1 es la primera
propuesta de cribado. La inferencia queda pendiente de aprobación específica.
[Expediente operativo](DQ_FLEX_CPU_CONCISE_01.md).

**E1 ejecutado.** Se conserva la concisión como candidata pendiente de
revisión ciega. El ahorro procede de la salida y persiste el coste del
primer token. El panel ampliado queda en preparación offline.
[Comparación y condiciones para continuar](DQ_FLEX_E1_MULTIVISUAL.md).

**PROPUESTA.** Calificar GB10 por etapas antes de ampliar el panel. Revisión
ciega E1 pendiente. `FLEX-ES-CONCISE-01` queda como variante separada.
[Preflight, perfiles y condiciones](DQ_GB10_QUALIFICATION_E1.md).

**G0 preparado.** Se usa el supervisor existente con un recibo técnico
propio para BF16/SDPA. G1–G4 podrán compartir una carga si el alcance
completo se autoriza y se acreditan las transiciones con DQ56 y StageLease.
[Condiciones y orden](DQ_GB10_QUALIFICATION_E1.md).

**G0 conforme.** Se propone calificar G1 de forma aislada mediante
safetensors mapeado y transferencia directa por bloques a parámetros
construidos en meta. La primera carga queda condicionada a autorización.
[Configuración y evidencia](DQ_GB10_QUALIFICATION_E1.md#g0-ejecutada-y-g1-preparada).

**G1 detenida.** La carga progresiva sigue sin acreditarse en GB10.
G2–G4 dependen de una carga estable. Cualquier intento posterior requiere
autorización nueva. [Evidencia](DQ_GB10_QUALIFICATION_E1.md#g1-detenida-por-dq56).

**PROPUESTA G1 pinned.** Mantener DQ56 GPU y CPU. Probar una única ruta
pinned de 8 MiB instrumentada con autorización independiente.
[Justificación y condiciones](DQ_G1_PINNED_DIAGNOSIS.md).

**G1 pinned v2 detenida.** Se conserva la ruta CPU comprobada para
continuar DialogueVPR. El siguiente diagnóstico GPU necesita hipótesis
diferenciada y autorización. [Condición observada y evidencias](DQ_G1_PINNED_DIAGNOSIS.md#resultado-del-intento-autorizado-g1-pinned-v2).

**PROPUESTA G1 pinned v3.** Separar el SHA completo de la fase CUDA
con los mismos descriptores y guardas. Un solo intento pendiente de
autorización. Si falla, continuar por CPU, salvo evidencia nueva que
justifique otra ruta GPU. [Criterios](DQ_G1_PINNED_DIAGNOSIS.md#g1-pinned-v3-con-verificación-previa).

**G1 pinned v3 detenida.** Se cierra provisionalmente esta familia de
loaders GPU. Prioridad para validar FLEX-ES-CONCISE-01 en CPU.
[Resultado y condiciones de reapertura](DQ_G1_PINNED_DIAGNOSIS.md#resultado-g1-pinned-v3-y-cierre-provisional).

**Cierre provisional GPU y prioridad CPU.** Las pruebas G1 dejan
la carga sin completar bajo las condiciones observadas. Se conserva
la evidencia de G0 y de todos los loaders G1. La reapertura queda
condicionada a evidencia para una vía diferenciada. Flexible sigue
como preferencia y Batch queda como alternativa para contraste real.
[Plan E1 y criterio de comparación](DQ_FLEX_ES_CONCISE_01.md).

**FLEX-ES E1 conserva el rechazo estructural.** Revisar a ciegas
el contenido de las tres preguntas. Antes de ampliar el panel,
validar offline la parada al cierre del bloque de pregunta.
El resultado del brazo cuenta como fallo. Batch dispone de propuesta
offline con E0 archivado y rankings reales bajo demanda.
[Resultado y siguiente prueba](DQ_FLEX_ES_E1_RESULTADO.md).

**FLEX-ES-CONCISE-STOP-01 listo para autorización.** Aislar el cierre
por token con prompt, panel e historial iguales al control. La
orientación contextual sigue permitida. La adaptación multivisual
se conserva offline y se mantiene B como primer brazo ampliado.
[Decisión, controles y alcance](DQ_FLEX_ES_CONCISE_STOP_01.md).

**Parada de pregunta verificada y B pendiente de permiso.** El control
conserva su terminal FAILED por cierre inicial. El ahorro de
decodificación fue de 24,12 s. La corrección espacial se preparó
independientemente. B se sella como primer brazo multivisual y se
mantiene C real como hito condicionado antes de elegir arquitectura.
[Resultado y decisión](DQ_FLEX_ES_STOP_E1_RESULTADO.md).

**C como siguiente brazo real.** B acreditó compatibilidad funcional
con diez fotos y liberación de recursos. La pregunta idéntica a A
deja por evaluar si las perspectivas adicionales de C mejoran la
discriminación. C queda sellado, pendiente de permiso propio.
[Resultado y evidencias](DQ_MULTIVISUAL_B_RESULTADO_C_PLAN.md).

**B recomendado para el próximo piloto development.** B completó
E1 con diez imágenes, pregunta idéntica a A y menor TTFT. C
se conserva como intento interrumpido. El validador de
orientación se integró en una copia independiente. Flexible
sigue como preferencia hasta la comparación humana con Batch.
[Resultado C y decisión provisional](DQ_MULTIVISUAL_C_RESULTADO.md).

**B operativo provisional y H33 para el primer par.** H33 reúne
diez vistas del Top-10 local con el selector congelado. Flexible
y Batch comparten el E0 archivado. Congelar y evaluar resultados
con respuestas humanas antes de elegir la arquitectura definitiva.
[Protocolo pareado](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md).

**C2 precede a H33.** Completar un único intento C2 en E1 antes de
seleccionar el perfil visual y recuperar Flexible–Batch. Conservar
los planes H33. Si C2 falla, adoptar B como base operativa.
[Plan sellado C2](DQ_MULTIVISUAL_C2_PLAN.md).

**Perfil visual definitivo B y cierre multivisual.** Se aplica la
regla acordada tras el STOP de C2. B cubre el Top-10 con un JPEG
por celda a 560 px. H33 reutiliza sus dos planes verificados sin
inferencia. Flexible sigue preferente y Batch queda como alternativa.
[Decisión y evidencia](DQ_MULTIVISUAL_CIERRE.md).


## 2026-11-25 — Acumulación textual en Flexible y Batch

**Aceptada.** Toda actualización toma la descripción original
inmutable y las respuestas humanas literales en orden. El texto
generado queda como artefacto derivado. El paso a CT2L requiere
cobertura semántica, preservación de incertidumbres y cabida en
el contexto efectivo de CLIP. Una omisión detiene la secuencia.
La traducción revisada de bloques literales queda propuesta como
vía de recuperación.
[Aplicación y evidencia en H33](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#resultado-de-qwen-e1-fidelidad-v2).

## 2026-11-25 — Bloques revisados para la actualización textual

**Aceptada e implementada como componente reutilizable.** Flexible
acepta bloques incrementales y Batch interpreta los turnos en un
solo lote. La traducción inicial es común. Solo las unidades
activas, con correcciones explícitas, se concatenan para CT2L.
La revisión vinculada por hash y el presupuesto de 300 posiciones
son condiciones del sellado. La activación global del MVP queda
pendiente de conectar persistencia, revisión y generación.
[Contrato y aplicación](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#actualización-acumulativa-por-bloques).


## 2026-11-25 — Variante en_cartographic común para los bloques

**Aceptada.** La instrucción cartográfica existente se conserva
desde E0 hasta E3 para Flexible y Batch. Las unidades nuevas
requieren procedencia nativa y revisión de la variante. Los
rasgos visuales complementarios relevantes y sus calificadores
se conservan. La base se valida una vez y se comparte. H33
mantiene su E0 histórico en español como referencia funcional.
[Contrato de bloques](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md#contrato-cartográfico-compartido-para-los-bloques).

## 2026-11-26 — Evidencia de sustitución por unidad en DialogueVPR

Las ampliaciones y precisiones compatibles se añaden con `replaces: []`.
El revisor vincula cada sustitución explícita a un fragmento literal de la
respuesta, los IDs y hashes de las unidades activas, una justificación y
la preservación de los hechos no contradichos. Ante ambigüedad se conserva
el último estado válido y se exige revisión. Las propuestas rechazadas
mantienen su estado y sus artefactos. El prompt Flexible v3 mantiene el
formato de unidades y la compatibilidad con las solicitudes v2 selladas.
La retirada autorizada de una sustitución en E1 tiene procedencia asistida.
[Registro experimental](EXPERIMENTS.md#2026-11-26--recuperación-asistida-del-texto-e1-del-mvp).

## 2026-11-26 — Flexible v4 separa interpretación y corrección

Flexible v4 devuelve un array de objetos cuyo único campo es `text`. El
backend asigna la ronda y las unidades y conserva la procedencia y el
literal. Las adiciones pasan por la revisión semántica existente. Una
posible contradicción o un referente ambiguo queda pendiente de revisión.
Una corrección explícita requiere una decisión separada con cita literal,
IDs activos, hashes, justificación y preservación de los hechos no
contradichos. Los expedientes v2 y v3 se siguen reproduciendo.
[Contrato operativo](MVP_DIALOGUEVPR.md#interpretación-flexible-v4-y-correcciones).

## 2026-11-26 — Admisión conservadora de adiciones Flexible v4

Se conserva la revisión semántica para las adiciones libres del MVP.
El esquema, los hashes y la protección contra sustituciones verifican
estructura e integridad. La equivalencia con la respuesta literal y la
ausencia de contradicciones requieren evidencia adicional. Los
validadores disponibles cubren reglas, casos o extracciones acotadas.

Una futura vía automática solo se habilitaría para observaciones con
evidencia verificable de referente, valor, alcance y polaridad, y con
compatibilidad demostrable frente a las unidades activas. Se registraría
como admisión operativa de alcance acotado, con revisión posterior
independiente para evaluar fidelidad. Los casos ambiguos o de corrección
usarían la revisión existente y las salidas inválidas seguirían rechazadas.
Esta vía automática queda pendiente de implementación y validación.

## 2026-11-26 — Admisión operativa con evidencia bilingüe acotada

La política se limita a cláusulas completas con referente y alcance
explícitos y atributos verificables. El recibo operativo se computa
determinísticamente y se valida al reproducir el historial. Para
el texto libre se mantiene la revisión conservadora. No se cambia
el prompt v4 ni se añade inferencia. El origen nativo de la unidad
y la decisión de admisión se registran por separado.

### 2026-11-26 — Admisión operativa general de Flexible v4

Implementación de desarrollo. La política se fija al crear cada sesión
con `ATLAS_DIALOGUE_ADMISSION_POLICY`. El modo `general` conserva la
comprobación acotada cuando esta produce evidencia y permite adiciones
de texto libre con garantías estructurales. Los recibos declaran las
comprobaciones y los límites semánticos. El modo `strict` mantiene la
revisión humana y `bounded` sigue siendo el valor predeterminado.

Las posibles correcciones mantienen la revisión explícita y los
conflictos detectados o referentes ambiguos detienen la actualización.
El presupuesto CLIP, las guardas y la autorización individual de los
modelos siguen siendo requisitos de ejecución. La validación de
desarrollo queda pendiente de los lanzamientos autorizados.

## D099 — Reserva interna definitiva de 50 candidatos

El 27 de noviembre de 2026 se fijó N = 50 para el TFG. M es el tamaño
del catálogo, 253 en D004 y variable al ampliar el ámbito a unos 4,5 km².
K_dialogue = 10 y K_output = 10. En cada ronda CT2L evalúa M celdas y
conserva el ranking exhaustivo y los cosenos originales. Tras una respuesta
humana, Qwen actualiza la descripción acumulada y CT2L reconstruye Top-50.
OSM y Qwen3-VL-8B reordenan los mismos 50 IDs y conservan los candidatos
sin fotografías o datos cartográficos. El frontend muestra las primeras
diez filas del ranking final.

La decisión extiende la profundidad adoptada en Atlas v3. En H26–H37
development, Top-100 elevó el techo oracle y reprodujo las métricas
finales de Top-50 con 8.600 inferencias visuales nuevas. Top-50 es el
compromiso de cobertura y coste seleccionado para este TFG. La evidencia
no establece un óptimo universal. Recall@50 y GeoRecall@50 describirán la
cobertura y N = 50 será común a las ablaciones y la optimización.
[Resultados históricos](EXPERIMENTS.md#fase-d-h26h37-qwen3-vl-8b-y-calibración-final).

### 2026-11-27 — Lectura de checkpoint con retención reducida de caché

Para la validación autónoma de Q1 se utiliza `RWF_DONTCACHE` con
lectura secuencial en bloques reutilizables de 1 MiB. Esta estrategia
pide al kernel que descarte las páginas incorporadas por la lectura
y conserve las ya residentes. Cuando el flag falta, el worker mantiene
la verificación completa con lectura acotada y aplica
`POSIX_FADV_RANDOM` y `POSIX_FADV_NOREUSE` si están disponibles. La
validación real acotada exige acreditar `RWF_DONTCACHE` en su preflight.
El efecto sobre los shards se verificará con residencia previa por
archivo, sin intervenir en la caché compartida. La política de memoria
y las autorizaciones por operación se conservan.
[Resultados offline](EXPERIMENTS.md#2026-11-27--verificación-sha-256-de-q1-con-retención-reducida-de-caché).

## 2026-11-27 — Exclusión definitiva de la abstención automática de DialogueVPR

Decisión aceptada. El alcance final del TFG usa DialogueVPR Flexible
con `ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION=false` y el prompt histórico
de preguntas. Conserva el máximo de tres rondas, el cierre voluntario
y el cierre técnico por pregunta inválida, con su motivo real y el
último ranking válido. Se cancela el piloto de abstención de H36 y se
retiran las tareas de validación y experimentación asociadas. El código,
los protocolos originales y las evidencias se archivan hasta la
limpieza final.

La motivación original era evitar rondas y recuperaciones cuando el panel
y el historial carecieran de un contraste útil. Se exploraron un bloque
XML v1 y una línea compacta v2 con vocabulario cerrado, además de una
instrucción de pregunta dirigida al testigo. Los dobles acreditaron los
contratos. La ejecución v1 devolvió una etiqueta de apertura incompleta
y las dos ejecuciones v2 devolvieron preguntas rechazadas por referencias
internas. La calidad y el ahorro de rondas quedaron sin estimar. El
`STOPPED_MEMORY` de la recuperación histórica ocurrió con la abstención
desactivada. Se observó presión transitoria y el origen exacto queda
indeterminado. La evidencia no establece que la abstención causara las
paradas o los problemas de pregunta.
[Registro experimental](EXPERIMENTS.md#2026-11-27--cierre-del-experimento-de-abstención-automática).


## 2026-11-28 — Validación técnica independiente de OSM y VLM

El usuario autorizó adelantar las validaciones técnicas con DialogueVPR
desactivado. El flujo definitivo conserva Qwen y CT2L obligatorios y tres
módulos opcionales en las ocho variantes. La composición OSM → VLM se
valida después de ambos recorridos funcionales. B-11 condiciona la integración
definitiva de DialogueVPR. D099 sigue fijando la reserva de 50 y los cortes
de 10. La exclusión de la abstención automática permanece definitiva. La
apertura del test y el inicio de las 160 ejecuciones requieren autorización
expresa. La comprobación de F5.3 para OSM queda acotada al expediente técnico
independiente con políticas provisionales.
[Secuencia operativa](TFG_COMPLETION_ROADMAP.md#secuencia-acordada-para-la-integración-y-evaluación-final).

## 2026-11-28 — Adelanto de la estabilización operativa en GB10

Se adelanta la estabilización operativa de F5.3, VLM y DialogueVPR, por
ese orden, con operaciones secuenciales de un único lanzamiento en la PGX
compartida. La optimización definitiva de rendimiento conserva su posición
posterior a la integración y la ampliación de 4,5 km². Se mantienen las
decisiones científicas, las ocho variantes, D099 y la exclusión de la
abstención automática. Las guardas, los umbrales y StageLease conservan
sus políticas. La congelación experimental exige comprobar ejecuciones
consecutivas y consultas independientes.
[Roadmap de estabilización](TFG_COMPLETION_ROADMAP.md#fase-a--estabilización-operativa-en-gb10).

## 2026-11-28 — Representación compacta de F5.3

El usuario autorizó cambiar el formato nativo de extracción conservando
768 tokens, el plazo de 480 s y el contrato F5.3 consumido por OSM.
El backend reconstruye los identificadores y metadatos deterministas.
Se mantienen el checkpoint, la descripción, la procedencia literal,
los validadores, las guardas y la reserva definida en D099.
[Modelo de salida y resultado](EXPERIMENTS.md#2026-11-28--f53-compacto-y-carga-visual-sin-reserva-anticipada).

## 2026-11-28 — Límite de estabilización y continuidad del TFG

El encargo limita cada intervención a validación offline y una
comprobación real justificada. B-11 queda abierto hasta medir
una reducción de memoria aplicable al prefill de H26. El prompt
espacial F5.3 se conserva como versión de desarrollo. El gate
admite el mismo JSON y conserva su política, con generación
guiada de un motivo compatible y EOS. El par CPU/CUDA requiere
admisión de la imagen declarada. Las delimitaciones para auditar
Centro y Retiro son provisionales y la planificación del
factorial permanece offline. [Evidencia y costes](EXPERIMENTS.md#2026-11-28--prefill-incremental-f53-semántico-y-calidad-visual-coherente).

## 2026-11-28 — Extracción híbrida de desarrollo y continuidad del roadmap

El extractor híbrido es optativo dentro de OSM. Reutiliza la
admisión literal y la puntuación vigente. El resultado de H33
informa la evaluación de desarrollo. La calibración y la
congelación metodológica siguen pendientes. La prueba visual
quedó en STOP durante carga CUDA. CPU mantiene su condición
provisional y los dos planes conservan sus criterios. Centro y
Retiro se preparan para un único espacio lógico con D004
preservada. [Comparaciones y auditorías](EXPERIMENTS.md#2026-11-28--extracción-híbrida-par-visual-y-auditoría-de-ampliación).

## 2026-11-28 — Perfil CPU funcional y activación geográfica en staging

La campaña V4 CPU se admite como validación funcional parcial.
Se conserva como perfil provisional independiente con
`original_beta_0.1`. La equivalencia CPU/CUDA y la composición
real siguen pendientes. El híbrido OSM conserva su candidatura
como parte de OSM. La propuesta de Centro y Retiro usa un único
catálogo lógico de 50 m en staging, con las dependencias de
publicación documentadas en el roadmap.
[Resultados](EXPERIMENTS.md#2026-11-28--consolidación-osm-reranking-cpu-y-staging-geográfico).

## 2026-11-28 — Conservación de F5.3 compacto y perfil VLM provisional

El usuario acepta el resultado funcional de F5.3 compacto y el
fallback exacto OSM. Se conserva provisionalmente ese perfil de
extracción con su adaptador determinista. La prueba positiva manual
de H33 complementa la verificación geométrica. La calibración de
OSM depende aún de evidencia automática admisible y evaluación
de desarrollo revisada.

La ruta CPU BF16/SDPA de Qwen3-VL-8B queda como intervención
provisional tras una carga e inferencia OCR reales conformes.
Los veredictos CUDA archivados se preservan. Su uso conjunto con
la ruta CPU requiere validación emparejada. El gate de calidad
retuvo la foto OCR tras una salida inconsistente y el fallback
conservó `original_beta_0.1`, β = 0,1, λ = 0 y min-max sobre
Top-50. La política combinada queda abierta. B-11 conserva el
requisito de evidencia nueva antes de otra Q1.
[Resultados y límites](EXPERIMENTS.md#2026-11-28--carga-cpu-bf16-y-ocr-real-de-qwen3-vl-8b).

## 2026-11-28 — Factorial definitivo de 400 ejecuciones

Decisión aceptada. Las 50 ubicaciones independientes aportarán una descripción
cada una a las ocho variantes del factorial. Qwen textual y CT2L son obligatorios.
DialogueVPR Flexible, OSM y VLM definen los tres factores. Se conservan N = 50,
K_dialogue = 10 y K_output = 10. El reparto 8/9/8 por región es provisional y
requiere confirmación antes de redactar la cohorte. La primera materialización
consta de 400 filas sintéticas. La campaña definitiva y la apertura de
referencias siguen sujetas a autorización expresa.
[Protocolo](PHASE5_GEOGRAPHIC_EVALUATION.md#protocolo-factorial-definitivo).

## 2026-11-28 — Continuación de Centro y Retiro y resultado conjunto OSM–VLM

El usuario acepta el resultado técnico de la composición OSM y VLM sobre
el E0 compartido. La política conjunta sigue provisional hasta la calibración.
Los cambios de ranking se registran como resultados funcionales. La eficacia
geográfica queda pendiente de las 400 ejecuciones del diseño factorial.
Se conserva el E0 de referencia y su expediente original.
[Composición](EXPERIMENTS.md#e0-real-compartido-por-osm-y-vlm).

El usuario autoriza los auxiliares Carto de 1.448.238.986 B descomprimidos y la
base PostGIS temporal para finalizar el staging de Centro y Retiro. Cada
operación requiere comprobación de capacidad, autorización delegada acotada,
StageLease, MemoryGuard, cgroups, preflight vivo y postflight. D004 sigue en
8080 y la activación del catálogo ampliado requiere autorización expresa.
B-11 permanece abierto y la cohorte H38–H61 sigue sellada.
[Hoja de ruta](TFG_COMPLETION_ROADMAP.md#materialización-y-cobertura-de-centro-y-retiro).

## 2026-11-29 — Admisión independiente de las fuentes F5.3

**PROPUESTA.** Ante un rechazo del documento Qwen, conservar su salida
literal y el diagnóstico. La fuente determinista puede aportar una
contención solo cuando su propia observación, procedencia, admisión y
verificación geométrica sean conformes. Se conserva el fallback exacto
cuando ninguna fuente aporta evidencia puntuable.

La reproducción de la salida con `around` validó un claim determinista
con la misma cita del diagnóstico geométrico de 4/50. Los controles de
corrección posterior bloquearon esa admisión. El decodificador restringido
superó el contrato automático en una inferencia real. Una propuesta vaga
recodificada como `next_to` quedó sin peso por revisión semántica. Dos
selectores de contención describieron el mismo literal con distinto alcance
nominal. Antes de congelar la política, comprobar los casos de nombre
genérico, topónimo propio y selectores equivalentes bajo la misma geometría.
La opción de fuentes independientes permanece desactivada en 8080.
[Resultado](../.runtime/mvp-general-development/expanded-interactive/fase-04-f53-restringido-20261129/validated-result.json).

## 2026-11-29 — Política operativa candidata para OSM y VLM

**ACEPTADA.** El usuario autoriza admisión independiente de Qwen y
reglas deterministas, deduplicación de selectores del mismo literal y
conservación de las dos procedencias. Se usan los validadores existentes,
geometría EPSG:25830/STRtree y fallback exacto. Se consolida F5.3 de
generación restringida con Qwen3-8B original, CPU BF16 y perfil 8/1.
La validez sintáctica mantiene su registro separado de la revisión de
apoyo semántico. Se conserva la calibración de pesos OSM pendiente.

**ACEPTADA como candidata operativa.** Reutilización del encoder de
Qwen3-VL-8B-Instruct dentro de un worker y por fotografía. La identidad
de la entrada y los embeddings se sella y cada prompt mantiene su
prefill. El ahorro observado corresponde a dos claims. Quedan por
calibrar los presupuestos visuales por tramos y por comprobar el coste
de un lote multivista. B-11 sigue abierto con el mínimo de nueve fotos.
[Implementación y evidencias](TFG_COMPLETION_ROADMAP.md#2026-11-29--consolidación-de-osm-vlm-y-traza-de-dialoguevpr).


## 2026-11-29 — Worker conjunto y calibración de desarrollo

**PROPUESTA.** Gate y claims comparten una carga supervisada, con
identidad de foto y tensores y claims condicionados a `ACCEPT`.
Se conserva el presupuesto de vistas como provisional. El ensayo
CPU obtuvo equivalencia nativa para dos claims. Los costes y picos
de varias fotos residentes y la efectividad del filtro sobre más
entradas siguen en desarrollo.

**PROPUESTA.** Sensibilidad OSM sobre órdenes archivados,
agrupamiento descriptivo EPSG:25830 y evaluación geográfica en
un paso posterior a los sellos. Los barridos son de desarrollo.
Los parámetros operativos y los tres factores del diseño
2³ siguen vigentes.
[Worker y calibración](TFG_COMPLETION_ROADMAP.md#2026-11-29--worker-visual-conjunto-y-preparación-de-fase-5).


## 2026-11-29 — Selección provisional del worker visual

**PROPUESTA.** El conjunto es el candidato preferente para la carga
validada de un gate y dos claims de una foto. Su ventana supervisada
histórica fue 51,84 s menor y su pico de RSS fue 0,24 GB mayor.
Para el servicio ordinario se mantiene como referencia provisional
el perfil de workers separados. La congelación del perfil de campaña
depende del recorrido continuo y del presupuesto visual.
[Comparación de recibos](EXPERIMENTS.md#comparación-temporal-con-los-dos-workers-archivados).

## 2026-11-29 — Prioridad de optimización en la PGX

**ACEPTADA por el usuario.** Evaluar primero la GB10 compartida,
con Qwen3-8B textual como primera calificación CUDA, seguida de
Qwen3-VL-8B y DialogueVPR. Se conservan los checkpoints, BF16,
CT2L CUDA FP32, contratos, presupuesto visual representativo y
guardas vigentes. Las pruebas nuevas autorizadas son condicionales
a una intervención respaldada y a las guardas de cada operación.
Para DialogueVPR se contempla una sola Q1 con las nueve fotos
del panel original. El perfil CUDA operativo y la campaña de
400 siguen pendientes de calificación y cierre.
[Seguimiento en las fases 4 y 5](TFG_COMPLETION_ROADMAP.md#2026-11-29--optimización-y-presupuesto-de-rendimiento-en-gb10).

## 2026-11-29 — Distribución definitiva y autorización de cotejo development

**ACEPTADA por el usuario.** Usar 25 ubicaciones independientes de
Centro y 25 de Retiro, con 8 descripciones cortas, 9 medias y 8
largas por zona. Reutilizar las mismas 50 descripciones en las ocho
variantes, con 400 filas y reserva Top-50. La distribución se
confirma antes de materializar las descripciones. El marco de
selección, el procedimiento de respuesta y la verificación de GT
quedan por confirmar. La campaña conserva su autorización separada.

**ACEPTADA por el usuario.** Cotejar H27, H28, H29, H31, H33, H36
y H37 en desarrollo. La referencia se usa en verificación y
calibración de desarrollo posteriores a inferencia. H38–H61
permanece sellado. El resultado nominal de siete cámaras en
Centro carece de precisión verificada y de rankings ampliados
correspondientes, por lo que la elegibilidad geográfica es 0/7.
[Cotejo y cohorte](PHASE5_GEOGRAPHIC_EVALUATION.md#referencias-compatibles-para-calibración).

## 2026-11-29 — Observador simulado para las respuestas del factorial

**ACEPTADA por el usuario.** Sustituir la recogida manual de respuestas de la
campaña definitiva por Codex como observador simulado informado por
evidencias de referencia. Los expedientes privados vinculan la referencia
real al lugar y contienen evidencias verificables y fechadas. La inferencia
recibe el literal observable mediante el contrato ordinario. El evaluador
abre la referencia tras el cierre de rankings. La falta de confirmación es
una respuesta válida del observador. Se mantiene excluida la abstención del
generador de preguntas y H38–H61 permanece sellado. Se mantienen las 50
ubicaciones de Centro y Retiro, las 400 filas y los tres factores.
[Protocolo y requisitos de ejecución](FACTORIAL_SIMULATED_OBSERVER.md).

## 2026-11-29 — Criterios de la cohorte y siguiente entorno de Q1

La selección de las 50 plazas queda fijada antes de inferencia con el
snapshot activo, semilla `20261129`, 100 m de separación y bandas de
25–45, 55–85 y 100–140 palabras. La calibración utiliza expedientes
independientes de desarrollo. La recepción de datos reales permanece
pendiente. [Procedimiento de cohorte](PHASE5_GEOGRAPHIC_EVALUATION.md#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva).

GB10 sigue como primera opción para las etapas calificadas. La única
Q1 ATS local completó los hitos del encoder y del prefill bajo DQ56
antes de la parada por PSI global. Queda como siguiente opción de
calificación de DQ-Pilot un equipo ya disponible con GPU CUDA de 48 GiB,
32 GiB libres como mínimo en preflight y 96 GiB de RAM recomendados.
Usará pesos originales, BF16/SDPA, la misma entrada de nueve vistas
y las guardas equivalentes. La disponibilidad, permisos y calificación
del equipo siguen pendientes. [Resultado y decisión](TFG_COMPLETION_ROADMAP.md#2026-11-29--ats-en-gb10-y-decisión-de-b-11).

## Perfil Qwen ATS en la ruta ordinaria y alcance de las pruebas

**Estado.** Integrado como perfil de desarrollo explícito.

La opción ATLAS_QWEN_TEXT_PROFILE=gb10_ats selecciona Qwen3-8B BF16/SDPA
en E0–E3. El plan persiste su perfil, huellas, autorización y salida.
StageLease y DQ56 verifican cgroup, guardas, preflight vivo, postflight
y liberación. CPU es el perfil predeterminado y la alternativa se
selecciona antes de ejecutar. La campaña definitiva registra el fallo
técnico del worker de refinamiento con su terminal. F5.3 se mantiene
en CPU restringido hasta contar con un cierre CUDA conforme y revisar
la diferencia de referente observada. Los pares visuales CUDA
acreditan la carga y la semántica para su alcance de desarrollo.
La congelación definitiva depende de la calificación de extremo a extremo.
[Protocolo y resultados](EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

## Perfil VLM ATS conjunto en la ruta ordinaria

**Estado.** Selección de desarrollo integrada, pendiente de calificación real.

`ATLAS_INTERACTIVE_VLM_PROFILE=gb10_ats_joint` agrupa en una ejecución
supervisada las vistas que superan el filtro geométrico.
`ATLAS_INTERACTIVE_VLM_PROFILE=cpu` conserva el perfil alternativo explícito.
`ATLAS_INTERACTIVE_VLM_MAX_VIEWS` es provisional y vale 1 por omisión.
Se fija el dispositivo por operación y se conserva la identidad del plan
a través de la persistencia y reconciliación. Si falta evidencia admisible,
se conserva el ranking anterior según la política `original_beta_0.1`.
La campaña conserva CPU mientras se califica el perfil.
[Consulta y contratos](EXPERIMENTS.md#2026-11-29--consulta-ordinaria-con-los-perfiles-cuda).

## 2026-11-30 — Estado de los perfiles CUDA y método de adquisición

Se conserva F5.3 CPU restringido tras el `STOPPED_MEMORY` del nuevo
par CUDA. Qwen3-8B ATS y Qwen3-VL-8B conjunto siguen seleccionables
para desarrollo. Su adopción ordinaria queda pendiente de calificación
en vivo. CrossText2Loc mantiene CUDA FP32, el verificador OSM continúa
en CPU y B-11 permanece abierto para DialogueVPR. Se preservaron
los terminales anteriores y se restauró la selección previa de 8080.
[Resultados](EXPERIMENTS.md#2026-11-30--corrección-de-cierre-dq56-y-calificación-cuda-ordinaria).

El uso de descripciones sintéticas basadas en evidencias en la cohorte
definitiva es una **propuesta pendiente de aprobación**. La propuesta
exige etiquetado, trazabilidad por frase, revisión humana y calibración
independiente. El inventario fotográfico permite preparar visitas en el
marco ya sellado, con admisión cuando se acredite la referencia privada.
[Procedimiento y propuesta](PHASE5_GEOGRAPHIC_EVALUATION.md#preparación-de-expedientes-con-fuentes-visuales-autorizadas).

## 2026-11-30 — Validación funcional de H33 y perfiles para el cierre

El usuario acepta el recorrido integral H33 con DialogueVPR deshabilitado.
Qwen3-8B CUDA y Qwen3-VL-8B CUDA conjunto quedan seleccionables con
checkpoint original, BF16 y SDPA. Ambos mantienen CPU como alternativa
explícita. CrossText2Loc conserva CUDA FP32, F5.3 CPU restringido y el
verificador geométrico OSM CPU. Se aplazan nuevas pruebas CUDA de F5.3.
La elección definitiva de perfiles queda para después de la calibración
y la validación de DialogueVPR. [Recorrido validado](EXPERIMENTS.md#2026-11-30--h33-integral-autorizado-en-8080).

B-11 queda pendiente de confirmar un equipo autorizado con GPU CUDA
dedicada de 48 GiB, al menos 32 GiB libres y 96 GiB de RAM recomendados.
La calificación conserva DQ-Pilot, checkpoint original, BF16, SDPA,
el panel H26 de nueve fotos y las guardas vigentes. La GB10 queda en pausa
para Q1 hasta disponer de una intervención nueva respaldada por evidencia.
[Ficha del entorno](TFG_COMPLETION_ROADMAP.md#b-11--ficha-del-entorno-cuda-alternativo).

La autorización de textos sintéticos se circunscribe a la calibración.
La cohorte definitiva mantiene 50 descripciones humanas independientes,
con una visita por punto y admisión bajo el protocolo vigente.
[Procedimiento de campo](PHASE5_GEOGRAPHIC_EVALUATION.md#recogida-de-las-50-observaciones-en-una-visita-por-punto).

## 2026-11-30 — GB10 y referencias para la evaluación sintética

El titular confirma la GB10 como único equipo disponible. La GPU externa
queda como alternativa histórica de B-11. Se conserva la configuración
científica original hasta aprobar expresamente un cambio. La Q1 de
desarrollo se calificó con visión secuencial y generación conjunta.
[Resultado](EXPERIMENTS.md#2026-11-30--q1-gb10-con-codificación-visual-secuencial).

El titular autoriza descripciones iniciales sintéticas de Codex a partir
de fotos reales verificadas para calibración y evaluación definitiva,
y asume custodia y revisión personal. Se registra la limitación de
revisión externa y se mantienen la incertidumbre acreditada, la
independencia y la separación respecto a las vistas candidatas.
El marco sellado conserva su validez mientras una enmienda autorizada
no lo sustituya. [Protocolo](PHASE5_GEOGRAPHIC_EVALUATION.md#admisión-de-referencias-y-textos-sintéticos).

### DQ-Pilot secuencial en GB10 para el perfil ordinario · 2026-11-30

**Aceptada.** Conservar el checkpoint original BF16/SDPA, la plantilla de
preguntas, el mínimo de nueve fotos de `B_adaptive`, Top-10 y la generación
conjunta. Ejecutar el encoder de una vista por llamada en el perfil nativo
`gb10_ats_sequential`, con DQ56, StageLease y MemoryGuard. Una ejecución de
pregunta exige un preflight conforme y un recibo de autorización efímero
de un lanzamiento ligado al plan y a la operación. La GPU externa queda
como antecedente. La calificación de B-11 exige preguntas válidas según el
protocolo, observador Codex aislado, actualización Qwen/CT2L, handoff OSM/VLM,
Top-10 y liberación. El rechazo del único ensayo ordinario conserva el bloqueo.
[Resultado](EXPERIMENTS.md#2026-11-30--dq-pilot-secuencial-en-la-ruta-ordinaria).


### Distinguir señalización fija de presencia de peatones · 2026-11-30

**Implementada y comprobada offline en desarrollo.** En Flexible, el
veto léxico de temporalidad interpreta «peatones» dentro de una mención
explícita de señal o paso como parte del nombre de infraestructura fija.
La aclaración elíptica exige que la principal se refiera a una señal de
tráfico. Se mantiene el veto para cualquier mención temporal ajena a esa
expresión. La modificación cambia la admisión de preguntas de esa clase
que antes se rechazaban. La versión del validador se liga a cada plan y
se congelará antes de las comparaciones factoriales. Resultados de
validadores distintos conservan su procedencia. Se mantienen el prompt
histórico, DQ-Pilot como generador, la política Flexible y el panel.
[Auditoría](EXPERIMENTS.md#2026-11-30--falso-positivo-en-la-pregunta-de-señalización).

### Conservar el cierre de Q1 archivada y el veto de redundancia · 2026-11-30

**Corrección contextual aceptada por el titular.** Se confirma el
literal histórico de señalización con las guardas actuales. El recibo
supervisado de la ejecución conserva `HOST_REJECTED`, código 2 y
`policy_compliant=false`. La lectura posterior registra el literal
admitido offline y su procedencia. El piloto funcional autorizado
ejecutó una sola sesión nueva y acreditó una Q1 conforme y E1. El caso
de Q2 reprodujo literalmente una aclaración ya formulada. Se mantiene
el veto de redundancia y queda pendiente estudiar cómo evitar que el
generador vuelva a proponer la misma aclaración. Cualquier cambio
futuro requiere evidencias de que conserva la calidad y evita
referencias internas y preguntas temporales.
[Expediente funcional](EXPERIMENTS.md#2026-11-30--piloto-funcional-del-perfil-secuencial-hasta-e1).

### Historial explícito para Q2 y Q3 secuenciales · 2026-11-30

**Implementada y comprobada offline.** El contexto de iteración
expone la pregunta principal, cada aclaración y la respuesta literal
por turno. La instrucción aplica novedad a todas las interrogativas
y conserva incertidumbres manifestadas por el testigo. Se mantiene
el validador léxico y la revisión semántica dirigida. El plan
liga la fuente y huella del contexto. Q1 y los paquetes archivados
conservan su plantilla y procedencia. La nueva prueba supervisada
queda pendiente de autorización. [Diagnóstico y verificación](DQ_ITERATIVE_CONTEXT_VALIDATION.md).

### Observación pasiva de GB10 antes del siguiente piloto · 2026-11-30

**Autorizada para una sesión.** Mantener configuración
científica, MemoryGuard, StageLease, DQ56, cgroups y preflights.
Observar una ventana acotada inmediatamente antes de liberar
cada ronda visual. La detección de PSI global durante prefill
y la similitud con las trazas exitosas justifican la observación,
con efecto sobre estabilidad aún por medir. El almacén actual
carece de una recuperación compatible para el terminal archivado
de Q1. Se solicita una sesión ordinaria nueva que conserve como
control la recuperación E0/CT2L archivada y su linaje.
[Plan y criterios](DQ_ITERATIVE_CONTEXT_VALIDATION.md#plan-supervisado-aplicado).

La sesión consumió la autorización y quedó cerrada después de
que la ventana de Q1 observara un incremento de PSI `some`
de 1 µs. El criterio pasivo vetó el permiso y DQ-Pilot quedó
sin lanzamiento. Qwen E0 y CT2L acreditaron equivalencia y
cierre. Una prueba futura requiere alcance y autorización
propios. [Resultado](DQ_ITERATIVE_CONTEXT_VALIDATION.md#resultado-de-la-sesión-con-ventana-pasiva-de-60-segundos).

### Ventana con confirmación y Q1 desde checkpoint · 2026-11-30

**Propuesta pendiente de autorización.** Conservar la ventana
de 60 s y aceptar un solo pulso de `some` dentro del límite
conservador de DQ56 con confirmación limpia. Proponer una
sesión nueva de desarrollo desde los artefactos de E0 y CT2L
verificados. La proyección de Q1 fue comprobada offline. La
importación ejecutable, el cambio de condición previa y el
piloto supervisado quedan sujetos al alcance autorizado.
[Propuesta y criterio](DQ_ITERATIVE_CONTEXT_VALIDATION.md#propuesta-de-admisión-previa-y-sesión-desde-e0-persistido).


## 2026-11-30 — Alcance autorizado de F5.3 CUDA y del entorno independiente

El titular acepta conservar el ensayo estático de 25,07 s y autoriza la
comprobación de CUDA activa sin modelos en el venv propio y una sola
operación supervisada del puerto ordinario de F5.3 con el expediente
archivado. Se mantiene CPU como alternativa operativa y se conserva
el verificador OSM. La operación ordinaria acreditó un lanzamiento
con cero reintentos. Para extender el perfil se comprobarán los
presupuestos de entrada admitidos, el entorno y la equivalencia
dentro de los casos autorizados. La migración de servicios, el
lanzamiento público, la evaluación y la publicación conservan sus
autorizaciones independientes.
[Resultados de la validación](TFG_TRABAJO_INDEPENDIENTE.md#operación-ordinaria-autorizada).

### 2026-11-30 — Cierre de la optimización principal de F5.3 y residencia de Qwen

Estado `ACEPTADA`. Conservar `gb10_ats_static` como objetivo CUDA del
sistema y CPU como alternativa. La calificación del worker
independiente cubre el expediente archivado y 2.139 posiciones.
La selección operativa y la distribución de presupuestos de
entrada se acreditarán en calibración. La residencia compartida
de Qwen queda descartada en esta entrega porque CT2L y el handoff
quedan entre etapas y el lease exige liberar el worker antes del
siguiente. Continuar el cotejo de reutilización factorial con
las huellas de resultados completos.
[Alcances y alternativa descartada](TFG_TRABAJO_INDEPENDIENTE.md#reutilización-y-equivalencia-entre-variantes).

## 2026-11-30 — Cierre de DialogueVPR iterativo flexible

Decisión aceptada por el titular. La operación ordinaria emplea
DialogueVPR iterativo flexible y Mapillary con el perfil
`B_adaptive` de nueve o diez fotografías. DQ-Pilot genera todas
las interrogativas y el runtime local decide su publicación en el
frontend. Se mantienen tres rondas, hasta dos aclaraciones
relacionadas por ronda y una actualización Qwen y CT2L tras cada
respuesta. El checkpoint original, las guardas y los perfiles CUDA
calificados forman parte del alcance de cierre.

El usuario aporta personalmente descripción y respuestas en el
frontend. Codex responde como observador simulado en las pruebas
automatizadas y la campaña factorial, con aislamiento y custodia
del GT. Ambos modos comparten los contratos de pregunta, respuesta y
actualización. La auditoría semántica de Codex queda en la calificación
de desarrollo. La ejecución automatizada prescinde de revisión humana
de preguntas.

El agrupado, el iterativo original, Commons como proveedor ordinario,
los corpus cerrados y el piloto de Plaza de la Villa quedan en el
expediente histórico. La exclusión de la abstención semántica se aplica
a la configuración, las ramas ordinarias y el frontend. Las fuentes
públicas autorizadas conservan su posible uso como evidencia
independiente del observador científico.

El titular autorizó una regeneración de Q2 y otra de Q3 tras sus
rechazos semánticos v3, con liberación conforme. Ambas conservaron
su contexto y panel. Cada una tuvo autorización, preflight, postflight
y cero reintentos por infraestructura. La segunda Q3 repitió Q1 y
cerró su alcance autorizado.
[Comparación e inventario](DQ_CIERRE_FLEXIBLE.md).

El 1 de diciembre se autorizó un ensayo aislado de veto literal
sobre Q3 y E2 ya archivada. El plan preservó v4, DQ-Pilot original,
el panel, la decodificación greedy, el validador local y las guardas.
Evitó la copia exacta y el control semántico rechazó la variante
que pedía la misma propiedad. El resultado acredita el mecanismo
literal en desarrollo y queda pendiente decidir su inclusión
equivalente en frontend y factorial.
[Ensayo y resultado](DQ_CIERRE_FLEXIBLE.md#ensayo-de-exclusión-literal-de-q3).

## 2026-12-01 — Presupuesto de F5.3 y continuación de E3

El catálogo ampliado de 1.671 celdas y el camino DialogueVPR E0–E3
quedan aceptados para la validación funcional. La campaña conserva
su protocolo científico, los expedientes sellados y la custodia.
Para F5.3 CPU, el plazo autorizado del plan se aplica en el watchdog,
el bucle supervisor y la comprobación temporal de la política B.
Los controles de memoria, identidad de cgroup y StageLease conservan
sus criterios. La política histórica de E0 conserva 360 s en su
propio perfil.

El perfil CUDA de F5.3 mantiene el alcance de sus expedientes ya
calificados. Para E3 se preparó la continuación CPU restringida
con un lanzamiento autorizado por plan y cero reintentos. La
política de contención y la deduplicación visual conservan su
configuración. La activación ordinaria de Q3 v5 y del perfil CUDA
multivista sigue su revisión de despliegue. Cuatro vistas reflejan
el alcance funcional de H33 y la calibración fijará el presupuesto
científico.
[Cierre, plan y alcance](F53_E3_REFINEMENT_CLOSURE.md).

## 2026-12-01 — Regla provisional para las áreas prioritarias del Top-10

El titular aprobó aplicar el agrupamiento sobre el resultado final.
El catálogo ampliado conserva las celdas de 50 m y adopta un mínimo
configurable de cinco, enlace por borde a 0 m y dispersión máxima
provisional de 100 m. La comparación de 50, 100 y 150 m y el control
de contacto por vértice quedan archivados. Las áreas derivan de la
unión de las celdas del ranking y se muestran como apoyo visual.
La evaluación conserva su ranking y sus ocho variantes.
[Criterio y validación](MVP_DIALOGUEVPR.md#agrupamiento-espacial-del-ranking-final).

## 2026-12-01 — Criterios de reconciliación de F5.3

La pérdida de `VmRSS` durante el cierre admite una comprobación
específica del worker CPU sobre DQ56. Exige identidad de contenedor,
terminación acreditada, prueba de EOS, salida íntegra, evaluación de
las métricas disponibles por la política B y postflight completo. El
terminal histórico queda ligado a su propia guarda y recibos.

Un ancla literal verificable permite recuperar la cita de una entidad
en una copia de la extracción. Se conserva la validación completa,
incluida la polaridad, y la selección de claims geométricos vigente.
Una incertidumbre o una negación sin representación suficiente
conserva el rechazo. La auditoría de E3 mantiene el estado detenido y
restringe el ranking calculado al diagnóstico privado.
[Evidencias y alcance](F53_E3_REFINEMENT_CLOSURE.md#auditoría-posterior-del-cierre-cpu-y-de-la-salida-archivada).

## 2026-12-01 — Obligaciones estructurales del candidato F5.3 v5

El plan candidato exige las listas de negación y ambigüedad y calcula
sus mínimos a partir de tramos explícitos del testimonio. La selección
de referencias y el alcance permanecen sujetos a admisión semántica.
Se mantiene la política de rechazo global y la ponderación OSM/VLM.
La promoción del expediente E3 a perfil ordinario requiere una
calificación CUDA en vivo autorizada y una salida admitida. El CPU
histórico permanece como referencia de desarrollo.
[Diagnóstico, regresión y alcance](F53_E3_REFINEMENT_CLOSURE.md#contrato-de-polaridad-v5-y-candidato-gb10-sobre-e3).

## 2026-12-01 — Autorización singular de F5.3 v6 para E3

El titular aceptó el contrato compacto v6 y autorizó un único
lanzamiento sobre el alcance `0ccf314a7ef1`. Conservó la admisión
global, el rechazo de desbordamiento y las políticas de OSM y
VLM. El lanzamiento consumió íntegramente esa autorización.
El fallo de integridad de referencias mantiene abierto el
cierre de E3 y cualquier operación adicional requiere permiso.
[Autorización aplicada y resultado](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v6).

## 2026-12-01 — Autorización singular de F5.3 v7 para E3

El titular aceptó los controles offline de v7 y autorizó un lanzamiento
sobre `7ec0645766c7`, sujeto a preflight vivo y sin reintentos.
La autorización se consumió. La negación sin diana conserva el
rechazo global y E3 sigue abierto. La propuesta posterior de
simplificación queda pendiente de revisión.
[Autorización aplicada y resultado](F53_E3_REFINEMENT_CLOSURE.md#resultado-de-la-calificación-cuda-v7).

## 2026-12-01 — Autorización offline de filas autocontenidas para F5.3

El titular aceptó el resultado histórico de v7 y autorizó estudiar,
implementar y comprobar offline las filas autocontenidas. El candidato
conserva los validadores, el rechazo global de negaciones sin resolver
y la política ordinaria de OSM. Las relaciones, atributos y marcos
permanecen disponibles para futuros estudios autorizados de calibración.
El uso operativo exige una autorización singular sobre el SHA-256
sellado y preflight vivo.
[Contrato y alcance](F53_E3_REFINEMENT_CLOSURE.md#filas-autocontenidas-f53-verificadas-offline).

## 2026-12-01 — Autorización singular de filas autocontenidas en GB10

El titular aceptó los controles offline y autorizó un lanzamiento
para `68ffadd9ca9c1a5318b8b9c470e8fc2a55a33cdaf29cbb84a1237f36e00e1ed0`.
La autorización se consumió. La expansión rechazó una mención con
tipos contradictorios y el cierre de E3 sigue pendiente. La revisión
arquitectónica queda como propuesta para evaluación offline. Se
mantiene la política de admisión y cualquier operación adicional
requiere otra autorización.
[Resultado y revisión](F53_E3_REFINEMENT_CLOSURE.md#resultado-en-gb10-con-filas-autocontenidas).

## 2026-12-01 — Propuesta de selección condicional para F5.3

El titular autorizó comparar offline las arquitecturas determinista
y mixta con los expedientes aprobados. Se propone resolver en código
las evidencias de cobertura acreditada y reservar el modelo para
grupos de interpretación sustentados. La propuesta conserva el
rechazo global y la política OSM. Saltar la inferencia requiere
aprobación metodológica y validación de cobertura antes de su
activación. E3 requiere completar las evidencias pendientes.
[Revisión y alcance](F53_E3_REFINEMENT_CLOSURE.md#revisión-arquitectónica-offline-de-f53).

## 2026-12-01 — Aprobación metodológica del F5.3 híbrido condicionado

El titular aprobó omitir la inferencia adicional de Qwen cuando el
testimonio acredita cobertura completa y la extracción supera la
validación común. La intervención del modelo queda acotada a
alternativas sustentadas y permite abstención con rechazo global.
Ambas rutas conservan el contrato, el adaptador y la política OSM.
La aprobación habilita desarrollo y comprobaciones offline. La
activación requiere calificación de la cobertura y un eventual
lanzamiento Qwen requiere autorización singular sobre un alcance
sellado en el perfil original GB10 con sus guardas.
[Criterio y estado](F53_E3_REFINEMENT_CLOSURE.md#f53-híbrido-condicionado-aprobado-para-validación-offline).

## 2026-12-01 — Autorización singular de la continuación determinista de E3

El titular autorizó una continuación privada en CPU para el
alcance `5effaf7ee129eb65c5f0fe90226e856204340ea4645a48806154fc973c5ed007`.
El alcance incluyó F5.3 determinista, geometría OSM, aplicación
de la política visual y validación del cierre, con cero
inferencias Qwen y VLM. La autorización se consumió en la
continuación acreditada. La selección híbrida en GB10 y la
activación ordinaria conservan su calificación pendiente.
[Informe operacional y recibos](F53_E3_OPERATIONAL_CLOSURE.md).

## 2026-12-01 — Criterios previos del cotejo independiente CT2L

El candidato nativo separa el cierre de paquetes CT2L del intérprete DQ56.
Conserva el checkpoint original, el texto E3 ya procesado, los tokens
efectivos, el contexto de 300, `direct_mmap_text`, FP32 y el ranking
exhaustivo común a Centro y Retiro. Se fijan antes del lanzamiento los
umbrales de las 1.671 puntuaciones, el orden completo y los tres cortes.
La referencia vectorial reconstruida aporta un control de consistencia
con la proyección histórica. La calificación efectiva en GB10 conserva
autorización singular, cero reintentos y las guardas del alcance.
[Protocolo y criterios](CT2L_INDEPENDENT_QUALIFICATION.md#criterios-fijados-antes-de-la-ejecución).

## 2026-12-01 — Autorización singular de CT2L independiente consumida

El titular autorizó el alcance
`bc16c06a5e279efbbc30620ecb39fbf1348cbc2ddb0d31cfc595d9e42dde71a0`
para un lanzamiento CT2L aislado en GB10 FP32. Se verificó el sello y se
realizó el único intento. El terminal `STOPPED_MEMORY` deja pendiente la
calificación. La telemetría identifica un veto DQ56 por recurrencia de
PSI global y el postflight acredita la liberación. Las tolerancias, el
alcance y el cierre histórico se conservan. Un sucesor requiere
autorización propia. [Resultado y recibos](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-autorizado).

## 2026-12-01 — Preparación autorizada del sucesor trazado CT2L

El titular autorizó preparar el sucesor sin inferencias. El nuevo
alcance reutiliza el entorno y los controles anteriores. La traza por
fase queda vinculada al terminal y sus resultados requieren postflight
y huellas conformes. La observación pasiva sirve para elegir una
ventana candidata y el preflight vivo conserva la admisión. La
autorización de lanzamiento se solicitará sobre el nuevo SHA-256.
[Protocolo sucesor y sello](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-sucesor-con-trazas-por-fase).

## 2026-12-01 — Autorización trazada CT2L consumida y avance Qwen offline

La autorización singular de CT2L sobre
`6ac059c7114358e062eda13f3d4be8d2e319966c223351496726900d8fc41f51`
se consumió en una ejecución GB10 FP32. Se conserva la salida de
diagnóstico `DIVERGENT` y el terminal `STOPPED_MEMORY`. El proceso
cerró con código 0 y la guarda registró falta de confirmación en vivo
al observar reclaim global con el cgroup retirado. La liberación
quedó acreditada. Ante este segundo veto se avanzó offline con el
puerto ATS textual de Qwen usando sus recibos E0–E3 y el venv
existente. [Resultado y continuidad](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-lanzamiento-trazado-en-gb10).

## 2026-12-01 — Continuidad de modelos y propuesta de contraste CT2L

El cierre E3 por checkpoints y F5.3 condicionado v2 conservan su
admisión. El expediente CT2L divergente conserva sus tolerancias y las
dos decisiones históricas. La primera opción de campaña sigue siendo
GB10 secuencial con StageLease. Una selección mixta se considerará
si la estabilidad lo requiere y se sustentará en latencia acumulada,
memoria, estabilidad y equivalencia de operaciones admitidas.

Qwen textual pasa el cotejo offline de ambos montajes con los cuatro
recibos disponibles y la configuración independiente sellada.
La generalización de la admisión desatendida sigue abierta. El
trabajo continúa con DQ-Pilot, VLM conjunto y selector F5.3,
con diagnóstico CT2L en paralelo. Se propone un contraste singular
de permiso TF32 de cuBLAS que requiere un alcance ejecutable y
autorización propios. Una comparación CPU requiere autorización
separada. [Evidencia y propuesta sin ejecutar](CT2L_INDEPENDENT_QUALIFICATION.md#siguiente-autorización-de-diagnóstico-ct2l).

## 2026-12-01 — Preparación autorizada del contraste TF32

Se autorizó preparar el sucesor aislado de CT2L. El alcance
ejecutable conserva activos, tolerancias y guardas. El permiso
TF32 de cuBLAS cambia mediante la política PyTorch y la retirada
del veto de entorno. El permiso de ejecución sigue pendiente
del SHA-256 ejecutable. El expediente anterior conserva su veto,
resultados y custodia.

La admisión textual por proposición queda como propuesta para
calificación offline con la política compartida vigente. El
terminal factorial actual mantiene su tratamiento de fallos.
Los perfiles de dispositivo y el cierre funcional E3 conservan
su alcance. [Evidencias](CT2L_INDEPENDENT_QUALIFICATION.md#alcance-ejecutable-tf32-y-continuidad-offline-de-dq56).

## 2026-12-01 — Perfil CT2L calificado para el alcance E3

El titular autorizó un lanzamiento sobre el alcance
`25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e`
y el registro del perfil si superaba equivalencia y admisión.
Se cumplieron ambos criterios. Se consolida GB10 FP32 con el
entorno independiente y permiso TF32 de cuBLAS, con FP32 para
los tensores y TF32 de cuDNN desactivado. La autorización singular
está consumida. GB10 secuencial conserva la prioridad y la
asignación definitiva de dispositivos queda abierta. Cualquier
comparación CPU futura requiere un alcance autorizado propio.
[Resultado y condiciones](CT2L_INDEPENDENT_QUALIFICATION.md#resultado-del-contraste-tf32-autorizado).

## 2026-12-01 — Perfil objetivo CT2L y candidato común DQ-Pilot aceptados

El titular aceptó la equivalencia numérica y operativa de CT2L
en GB10 FP32 con permiso TF32 de cuBLAS para el alcance E3.
El perfil objetivo conserva checkpoint, tokenizer, posiciones
expandidas, normalización, galería, búsqueda exhaustiva y
desempates. CPU queda en reserva. Las optimizaciones de
latencia se estudian offline con las guardas vigentes.

El titular aceptó Q1 v2, Q2 v4 y Q3 v5 como candidato de
consolidación. Sus peticiones coinciden con los recibos
históricos. La calibración evaluará robustez con nuevas
descripciones y respuestas. La política final de admisión por
proposiciones queda pendiente de validación independiente y
decisión propia. GB10 secuencial conserva la prioridad y se
mantienen las etapas deterministas CPU.
[Inventario y condiciones](TFG_GIT_INTEGRATION_INVENTORY.md#inventario-operativo-de-los-cinco-modelos).

## MemoryGuard en GB10 y recuperación factorial

**Decisión aceptada el 2 de diciembre de 2026.** El titular cierra la
auditoría y mantiene DQ56 v4, sus umbrales, el preflight y el cierre.
La candidata queda desactivada. La observación en sombra puede usar el
monitor ya archivado por cada operación necesaria y autorizada. El
alcance de F5.3 se conservó íntegro y el replay se hizo después de su
terminal. [Auditoría y evidencia](MEMORYGUARD_GB10_AUDIT.md).

**Propuesta de campaña.** Para la futura automatización, aplazar antes
de la reserva, conservar los terminales y reanudar mediante recibos
idempotentes. Se mantiene la propuesta de política de intentos
acotados para un alcance sucesor. Cualquier cambio de la decisión
operativa o de los intentos requiere autorización expresa.
[Recuperación factorial](MEMORYGUARD_GB10_AUDIT.md#recuperación-nocturna-para-400-filas).

## 2026-12-02 — Autorización singular de Qwen E0 sucesor consumida

El titular autorizó un lanzamiento bajo
`a2400b998fe06df77c23f4af82e40503e0db95dab66199a2e8ec561c2e79782c`.
El lanzamiento se realizó tras una ventana pasiva limpia y los
preflights del alcance. DQ56 v4, StageLease, watchdog y postflight
conservaron sus condiciones. La salida completa queda vinculada al
terminal y al cotejo por proposición. La admisión v1 y la fidelidad
independiente tuvieron veredictos distintos. La candidata general
queda en evaluación offline. El nuevo alcance F5.3 conserva sus
criterios y queda pendiente de autorización singular.
[Resultados y alcance sucesor](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-del-lanzamiento-autorizado).

## 2026-12-02 — Autorización singular de F5.3 sucesor consumida

El titular aceptó el resultado computacional y el cotejo pendiente de
fidelidad del Qwen anterior. Autorizó el único F5.3 sucesor sobre
`6413d6fdc12ac0920440a0c84032fa399813536b34751e3e9263d317ae3aaace`.
Se preservan el menú, el juicio de referencia, los criterios de
aceptación y los recibos. El caso real devolvió abstención y el criterio
sintético quedó incumplido. La observación de estabilidad mantiene DQ56
v4, las guardas y la candidata de memoria en sombra.
[Resultado y guardas](VALIDACION_FUNCIONAL_ORDINARIA.md#resultado-real-del-sucesor-f53).

El prompt de fidelidad, la admisión v3 y el tratamiento desatendido
quedan como propuestas offline. La futura validación independiente
conserva cero reintentos y exige autorización sobre el alcance exacto.
La política futura de corrección seguiría siendo un permiso separado.
[Alcance y política propuesta](VALIDACION_FUNCIONAL_ORDINARIA.md#fidelidad-semántica-general-de-qwen).
