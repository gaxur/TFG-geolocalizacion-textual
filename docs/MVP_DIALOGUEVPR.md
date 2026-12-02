# DialogueVPR Flexible en el MVP

El perfil offline abre la geolocalización guiada desde el navegador. El
recorrido E0–E3 emplea un guion sintético, rankings de prueba y terminales
simulados. La interfaz identifica ese origen durante toda la sesión. La
recuperación clásica sigue disponible con el perfil `retrieval`.

```bash
docker compose -f compose.mvp.yaml up
```

Se accede por el puerto 8080 con la configuración estándar. El volumen
`dialogue-sessions` conserva los snapshots. La cartografía utiliza los
PMTiles y GeoJSON locales de `data/processed/map-assets`, configurable con
`MVP_MAP_ASSETS_DIR`. Para arrancar la búsqueda clásica se usa
`ATLAS_MVP_MODE=retrieval docker compose -f compose.mvp.yaml up` con los
recursos descritos en [MVP](MVP.md). El perfil offline omite el lifespan
residente y utiliza el tokenizador CLIP del contenedor sin cargar el encoder.

## Flujo y persistencia

```mermaid
sequenceDiagram
    actor U as Navegador
    participant A as FastAPI y sesión
    participant W as Puertos de ejecución
    participant P as Snapshot durable
    U->>A: Descripción inicial y modo
    A->>P: Literal y operación en cola
    loop E0 a E3
        A->>W: Interpretar solo la base o el bloque nuevo
        W-->>A: Propuesta, revisión y terminal
        A->>A: Validar, componer los bloques activos y auditar CLIP
        A->>W: Recuperación exhaustiva de la consulta completa
        W-->>A: Ranking y recibo de liberación
        A->>P: Ranking exhaustivo, reserva y descripción efectiva
        opt E0, E1 o E2
            A->>W: Panel B del ranking actual y pregunta Flexible
            W-->>A: Principal y hasta dos aclaraciones
            A->>P: Panel, pregunta y transición
            A-->>U: SSE de avance y estado consultable
            U->>A: Respuesta literal conjunta
            A->>P: Respuesta y operación siguiente
        end
    end
    A-->>U: Estado final e historial permitido por el modo
```

`DialogueSessions` adapta la persistencia atómica y el historial de
transiciones del FreeText experimental. Usa un ejecutor secuencial y un
bloqueo de directorio para impedir dos propietarios de las mismas sesiones.
Cada etapa liga un identificador y el hash de su entrada a un terminal
persistido. Al arrancar, una operación activa abandonada pasa a
`WORKER_INTERRUPTED` y conserva los datos disponibles. Una sesión que espera
respuesta sigue disponible al recargar el navegador o reiniciar el servicio.

`dialogue_text_blocks.py` reconstruye el historial desde el original y los
recibos vinculados. Qwen recibe la orden de emitir la base en E0 o solo el
bloque nuevo en E1–E3. Las correcciones conservan las unidades anteriores en
el historial y cambian solo el conjunto activo. Cada consulta CT2L se compone
de nuevo y pasa la auditoría de 300 posiciones, incluidos los dos tokens
especiales. Una revisión rechazada o `BLOCKED_TEXT_BUDGET` detiene la sesión
antes de CT2L.

Cada E contiene todo el ranking recibido, las puntuaciones originales y
una copia ordenada de los primeros 50 candidatos. El panel y la respuesta
HTTP se limitan a diez.
Los paneles de E0, E1 y E2 se vinculan al hash del ranking de su etapa. El
selector B reutiliza la geometría de cámara-celda y la exclusión de
ambigüedad del prototipo, con un JPEG Mapillary individual de hasta 560 px
por candidato. El fixture entrega metadatos de panel sintéticos y las pruebas
del selector usan JPEG sintéticos independientes. Se mantienen el estado de
los workers, los terminales, la telemetría, las propuestas, las correcciones,
las consultas efectivas, los literales, las transiciones y el motivo de cierre.

## API y navegador

Todas las rutas de esta tabla cuelgan de `/api/v1/dialogue`.

| Método y ruta | Contrato |
| --- | --- |
| `GET /settings` | Disponibilidad, origen y perfil objetivo |
| `POST /sessions` | `id` generado por el cliente, `description` literal y `mode` normal o witness. Devuelve 202. Repetir el mismo cuerpo recupera la sesión |
| `GET /sessions/{id}` | Snapshot público con revisión, ronda, estado e historial autorizado |
| `POST /sessions/{id}/answers` | `round` y `answer` literal. Reenvío idéntico idempotente. Un literal distinto para una ronda respondida devuelve 409 |
| `POST /sessions/{id}/finish` | Cierra desde una pregunta pendiente y conserva el último ranking aceptado |
| `POST /sessions/{id}/cancel` | Solicita cancelación. El supervisor conserva la responsabilidad del cierre de la operación activa |
| `GET /sessions/{id}/evidence/{round_index}/{rank}` | JPEG de panel Mapillary verificado, solo en sesiones reales normales |
| `GET /sessions/{id}/events` | SSE con `event: transition`, `id` monotónico y JSON con fecha, estado, ronda y código. Reanuda con `Last-Event-ID` o `after` |

Los estados de proceso son `queued`, `text`, `retrieval`, `panel`,
`question` y `cancelling`. `awaiting_answer` admite una respuesta conjunta.
`completed`, `cancelled` y `stopped` son terminales. El stream envía
comentarios de keepalive durante la espera y termina al emitir el último
estado terminal. Al recibir una transición, la interfaz consulta el snapshot
y descarta revisiones antiguas. El navegador conserva la identidad de la
sesión y vuelve a conectarse mediante EventSource.

La vista normal muestra el mapa desde el inicio. El Top-10, el texto
acumulado y los estados E0–E3 se incorporan al publicarse cada ranking. En modo testigo, la API omite rankings, coordenadas, paneles y
descripciones compiladas tanto durante la sesión como al cerrarla. La vista
presenta la descripción literal, las preguntas y las respuestas propias.

## Supervisión y alcance de esta fase

El adaptador `SupervisedWorkers` admite puertos preparados para
`QwenCPUSupervisor`, `CT2LSupervisor` y `VisualSupervisor`. Delega
el preflight, la autorización, StageLease, cgroups, guardas y postflight
al supervisor existente. Antes de aceptar el resultado exige identidad de
operación, cierre y liberación verificados. Ingiere los archivos `phases`
del Qwen trazado, vinculados por hash y reloj monotónico, también cuando
hay un terminal de memoria. El orquestador consume un solo terminal por
operación. Batch sigue como alternativa experimental en sus launchers.

El modo real utiliza `NativeWorkers` desde el operador del host. Cada
etapa nativa toma los datos vivos de la sesión, asigna un UUID, sella el plan
y la operación, ejecuta preflight y deja una solicitud de aprobación pendiente.
FastAPI comprueba el documento del operador y el supervisor comprueba de nuevo
la autorización y reclama el StageLease de un solo uso antes de lanzar.
`awaiting_authorization` y `awaiting_text_review` son estados persistidos.
Una revisión del texto por el operador vincula la propuesta mediante su hash
antes de componer los bloques y auditar CLIP. La respuesta del testigo se
introduce directamente en el navegador.

El modo real conserva las guardas originales. Arrancar el operador en el host
y Nginx en Compose sin API de recuperación residente evita que la guarda de
exclusividad identifique la imagen de recuperación como un proceso competidor.
El archivo de autorización se publica atómicamente en el directorio de la
operación y tiene el nombre `authorization.operator.json`. Su contenido contiene
`authorization` (contrato `atlas-dq53-operator-approval-v1`) y
`approved_sha256` (hash de los bytes canónicos de esa autorización). Los
campos exigidos por el contrato son el hash de la operación, el hash del
plan, la caducidad con zona horaria, `mode: real`, `maximum_launches: 1`
y `approved: true`. El JSON de solicitud y preflight son los recibos de
preparación. La API pública no firma ni publica aprobaciones. Los fallos del
preflight y las detenciones de memoria conservan la sesión y el último
ranking válido. La sesión se detiene sin relanzamientos automáticos.

## Cobertura visual incompleta

El perfil B estricto sigue siendo el valor por defecto y exige diez fotos
aptas para las diez primeras celdas. El intento real de E0 encontró nueve
fotos compatibles y conservó el ranking al detenerse en `INCOMPLETE_PANEL`.

`ATLAS_DIALOGUE_VISUAL_PROFILE=B_adaptive` activa el perfil experimental
en nuevas sesiones supervisadas. Admite diez imágenes o nueve con una sola
ausencia explícita. `ATLAS_DIALOGUE_VISUAL_MINIMUM=10` exige las diez también
en la variante adaptativa. La política queda fijada en cada sesión. El
manifiesto conserva las posiciones, la asociación espacial y la procedencia
bajo el selector vigente. El prompt identifica cada lugar por su posición y
distingue una foto ausente de un rasgo físico ausente. Las búsquedas y las
reservas conservan todos los candidatos y sus puntuaciones. Un panel con
ocho fotos o menos deja el último ranking válido y detiene la etapa visual.

Para una recuperación E0 supervisada, el operador admite un recibo local
vinculado por hash al estado detenido, al ranking y al intento de panel
estricto. La transición guarda el intento anterior y prepara un nuevo panel
con el mismo ranking. Q1 sigue pendiente de autorización tras el preflight.

La ruta nativa ampliada incorpora el perfil `gb10_ats_sequential` y ha
hecho inferencia con nueve y diez fotos en consultas de desarrollo
distintas. El segundo caso y el falso positivo de señalización se
documentan junto con la corrección offline. Las dos mediciones quedan
ligadas a sus paneles y recibos. Sigue pendiente la calificación del
recorrido E0–E3, incluido el ranking final.
[Perfil y resultados vigentes](DIALOGUEVPR_TECHNICAL_REPORT.md#19-perfil-secuencial-en-el-runtime-ordinario).

## Abstención automática experimental

`ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION=false` es el valor inicial. Para usar
esta variante con un doble o un puerto experimental autorizado, configurar
`ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION=true` o
`Settings(dialogue_automatic_abstention=True, …)` al construir la aplicación.
El valor queda fijado al crear cada sesión. Las sesiones anteriores sin el
campo conservan el contrato Flexible original.

Con E0, E1 o E2 guardado, se prepara el panel B y se solicita una decisión en
la misma generación de DQ-Pilot. Si hay una pregunta, se utiliza la validación
Flexible habitual y la sesión espera la respuesta. Si el modelo emite una
abstención explícita y válida, la sesión pasa a `completed / NO_USEFUL_QUESTION`
sin crear un turno ni volver a ejecutar panel, Qwen o CT2L. E3 conserva el cierre
`MAX_ROUNDS` y el botón «Finalizar aquí» sigue disponible al esperar respuesta.
EOS sin un resultado válido, salidas vacías, una pregunta inválida, un panel
incompleto, errores de ejecución y `STOPPED_MEMORY` siguen siendo detenciones.

El contrato experimental `dq-flexible-abstention-v1` mantiene `<think>` privado,
seguido de exactamente un bloque `<question>` o `<no_useful_question>`. El
segundo contiene un código de motivo de un catálogo cerrado. El prompt pide
evaluar el panel actual, el original, la consulta acumulada y el historial.
El criterio corta ante el cierre íntegro de un resultado admisible y registra
qué etiqueta lo activó. La validación posterior exige coincidencia con la causa
de parada y conserva el validador Flexible previo para preguntas. La validación
estructural de la abstención queda registrada con semántica pendiente.
[Prompt, parada y contrato](../src/tfg_phase0/dq_flexible_abstention.py).

La salida nativa, el código interno de motivo, la validación y la telemetría
quedan en el snapshot privado y los recibos del worker. El navegador recibe
`NO_USEFUL_QUESTION` y un mensaje genérico. En uso normal muestra el ranking
más reciente, la consulta acumulada y el número de rondas completadas. En
modo testigo mantiene ocultos ranking, panel, consulta compilada y motivo
nativo. SSE transmite el mismo evento terminal y permite reproducirlo tras
reconexión. Para etapas futuras, `refinement_result` entrega el último registro
interno de ranking y su reserva, las puntuaciones originales, la consulta
correspondiente, las respuestas incorporadas y el motivo terminal. Admite
E0–E3 y conserva el estado de fallo cuando corresponda. [Servicio de sesión](../backend/atlas_api/dialogue_sessions.py).

### Conexión del puerto experimental

[`run_mvp_dialogue_host.sh`](../scripts/run_mvp_dialogue_host.sh) prepara
una copia local del runtime trazado. Verifica la aplicación del parche de
telemetría de Qwen, incorpora el validador espacial y copia el módulo de
abstención antes de aplicar su parche versionado. Al arrancar verifica los
tres parches y la identidad del módulo. El plan visual liga estos activos
al código del runtime que consume el worker.

La factoría nativa materializa diez JPEG independientes, mide el diseño
del procesador y sella la solicitud Flexible con el prompt español y la
parada estructural. Con abstención activa añade la descripción acumulada
y vuelve a sellar el mensaje y la expectativa del procesador. Los
supervisores existentes proyectan los terminales. El adaptador de sesión
verifica la evidencia privada por hash antes de registrar la abstención.
Los tests cubren ambos contratos con generación simulada. La calidad de
las decisiones del checkpoint sigue pendiente de validación real.

### Protocolo mínimo de validación real

Preparar cinco consultas de desarrollo nuevas o expresamente habilitadas,
con panel completo y una ficha de revisión por caso. Cubrir contraste
observable claro, vistas sin contraste adicional aparente, información ya
en la descripción, redundancia tras una respuesta humana y evidencia visual
ambigua. Incorporar como control técnico un panel incompleto offline.
Cuando se pueda, comparar ambos prompts sobre el mismo checkpoint, panel,
original, historial humano, resolución y configuración computacional. Para
comparar rondas divergentes, registrar también cada estado evaluado y sus
entradas. Mantener el perfil de referencia desactivado hasta evaluar las
decisiones con datos reales.

Pedir revisión humana independiente sobre contraste, observabilidad,
redundancia y utilidad de cada pregunta o abstención con el contexto
disponible. Registrar preguntas válidas, innecesarias y redundantes,
abstenciones correctas, falsas abstenciones y casos indeterminados.
Registrar también rondas completadas, TTFT, tokens generados, latencia,
memoria, liberación y cambios de ranking. Calcular Recall@K, GeoRecall@K
y distancia Top-1 solo en la evaluación posterior con referencias
autorizadas. La revisión de utilidad y las métricas de recuperación responden
a preguntas distintas. La decisión y la inferencia se realizan sin GT.

## Verificación

La variante de abstención pasó 48 pruebas Python de contrato, parada con
tokenizador sintético, runtime con backend simulado, API, panel y bloques
textuales. También pasaron las diez pruebas de frontend y la compilación
de Vite. La comprobación de runtime aplica el parche a una copia temporal
del código archivado. Estas pruebas no miden calidad ni rendimiento del
checkpoint. [Pruebas de abstención](../tests/test_dialogue_abstention.py).

- 37 pruebas Python de API, acumulación, interrupción, límites, selector B,
  persistencia, proyecciones y compatibilidad con el MVP previo. Se
  reproyectó un terminal `STOPPED_MEMORY` archivado de H33 mediante un doble,
  con marcas de fase sintéticas. El expediente permaneció en reposo.
- 10 pruebas de frontend y build Vite correctos. Vite avisó por el tamaño
  del chunk MapLibre.
- `docker compose -f compose.mvp.yaml config --quiet` correcto. La prueba
  de arranque usó un proyecto aislado, Nginx con el build local montado
  y la API sin dispositivo GPU. Ambos servicios alcanzaron healthcheck
  correcto. PMTiles devolvió HTTP 206 y el tokenizador real registró las
  cuatro auditorías CLIP con entradas simuladas.
- Chromium completó E0–E3, recargó en una pregunta, perdió y recuperó la
  conexión, seleccionó un ranking histórico y verificó la cartografía
  renderizada. Confirmó la ausencia de rankings antes y después de cancelar
  en modo testigo. Las capturas están en
  [frontend/test-results/dialogue-verified](../frontend/test-results/dialogue-verified/).

## Interfaz y cartografía local

El mapa está disponible desde la pantalla inicial y conserva la instancia
durante SSE, cambios de ranking y ajustes del panel. La primera interfaz
creaba el mapa al mostrar un ranking terminal y destruía la instancia
en cada render. Chromium reprodujo la ausencia de mapa al inicio y durante
las preguntas. El servidor original sí devolvía HTTP 206 y renderizaba el
PMTiles local al cerrar. `ResizeObserver` actualiza las dimensiones reales del
canvas mientras el mapa permanece montado.

El panel permite plegar el diálogo, consultar preguntas anteriores y revisar
E0–E3 según estén disponibles. Los marcadores se sincronizan con la lista,
conservan la selección al cambiar de ranking si la celda continúa y usan
la geometría canónica del catálogo. Las puntuaciones son similitud coseno.
La interfaz guarda el borrador de respuesta en el dispositivo y reanuda
SSE con la revisión persistida. El modo testigo conserva solo el diálogo
público y retira el mapa del flujo. La ruta de evidencia valida modo,
sesión, ronda, rango y SHA-256 antes de servir un JPEG Mapillary local.

MapLibre obtiene teselas mediante el protocolo PMTiles, rutas locales y
peticiones Range. El estilo reutiliza edificios, carreteras, topónimos,
vegetación y agua. Los glifos se rasterizan en el navegador con la fuente
local del sistema. La vista 2D es cenital. La vista 3D inclina y rota la
misma cámara y conserva el centro, zoom, ranking y candidato. Los controles
incluyen escala, brújula, zoom, pantalla completa, capas, inclinación y
encuadre. Sin WebGL2 se puede consultar la geometría de celdas local en
Leaflet, con aviso de que falta el mapa base vectorial.

La capa de extrusión exige una altura explícita OSM positiva y una base
válida. El perfil local conserva edificios en planta y partes diferenciadas.
La auditoría registra 6 de 3.517 edificios base y 105 de 2.510 partes con
altura explícita en el área con margen. El recuento visible de teselas
puede incluir fragmentos por tesela y nivel de zoom. La cobertura permite
una vista inclinada con extrusiones parciales. Las geometrías en planta
permanecen visibles debajo de las partes y el archivo carece de una
relación padre-parte que permita resolver todos los solapes volumétricos.
[Procedencia y auditoría local](../data/processed/map-assets/madrid.pmtiles.provenance.json).

## Parámetros efectivos

| Parámetro | Archivo | Valor por defecto y efectivo de la primera sesión | Cambio |
| --- | --- | --- | --- |
| `architecture` | `backend/atlas_api/dialogue_workers.py` | Flexible | Perfil fijado por el código del operador. Reiniciar el host en caso de cambios de código |
| `max_rounds` | `backend/atlas_api/dialogue_workers.py` | 3 | Límite del contrato. Cambios requieren revisar backend, esquema HTTP y pruebas |
| `top_k` | `backend/atlas_api/dialogue_workers.py` | 10 visibles y en el panel. CT2L recupera exhaustivamente | Tamaño fijado por el perfil B |
| `images_per_candidate` | `backend/atlas_api/dialogue_panel.py` | 1 | Fijado por el selector y el contrato Flexible B |
| `max_image_side` | `backend/atlas_api/dialogue_panel.py` | 560 px | Fijado por el perfil. El servicio y el validador también lo comprueban |
| `automatic_abstention` | `backend/atlas_api/settings.py`, `.env.mvp.example` | `false` | Cambiar `ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION`, reiniciar el operador real o recrear la API offline. Solo afecta a nuevas sesiones |
| Reserva | `backend/atlas_api/settings.py`, `compose.mvp.yaml` | 50 | D099 fija Top-50. El operador acepta `ATLAS_DIALOGUE_RESERVE_SIZE=50` si se declara |

El código Python se monta desde el repositorio en la API offline. Los
cambios de frontend requieren reconstruir la imagen o servir un build
local actualizado. La recuperación mantiene el perfil `retrieval`.

## Primera operación real

Consulta de desarrollo de la sesión, pendiente de cotejo presencial por el testigo:

> Estoy en una plaza peatonal amplia. Veo fachadas de ladrillo con soportales y varias calles estrechas que salen de la plaza

Arrancar en dos terminales del mismo host. El operador conserva el socket
Unix; Compose solo necesita el frontend durante el modo real.

```bash
ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION=false scripts/run_mvp_dialogue_host.sh
```

```bash
export ATLAS_MVP_MODE=real MVP_API_REPLICAS=0 MVP_BIND_HOST=127.0.0.1
docker compose -f compose.mvp.yaml up
```

Abrir el puerto 8080 del host o reenviarlo si el navegador se ejecuta en
otro equipo. Si ya existe una imagen de frontend anterior, ejecutar
`docker compose -f compose.mvp.yaml build frontend` antes de arrancar.
Se puede abrir una sesión persistida con
`/?session=<UUID>#dialogue`. La primera operación es Qwen3-8B CPU BF16
con `en_cartographic` y `enable_thinking=False`. Después de la aprobación
de Qwen y la revisión del texto, cada etapa prepara su propia solicitud
para CT2L CUDA FP32/direct_mmap o DQ-Pilot CPU BF16/SDPA. El primer
objetivo real desde el navegador es llegar hasta E1. El preflight de
cada etapa y los terminales supervisados delimitan qué se ha verificado.

### Registro del 25 de noviembre de 2026

| Identidad | Valor |
| --- | --- |
| Sesión real persistida | `479edd40-60a8-4105-a8a8-1f5e49bf2e58` |
| Operación Qwen E0 | `660f4d62-222f-44ac-8310-ef4e9593ef20` |
| SHA-256 canónico del plan | `ea8131f7f930f260655c6718a7a3635b242995c9a801904b3d494fe17d74bb13` |
| SHA-256 canónico de la operación | `69a822ed1979b03858466efe8781eeb04853b5ec58bb9042ad6bad7b60cbd1bc` |
| Checkpoint | `Qwen/Qwen3-8B@b968826d9c46dd6066d109eabc6255188de91218` |
| Configuración | `qwen_cpu`, CPU BF16, `en_cartographic`, variante `common`, `enable_thinking=False`, hasta 256 tokens nuevos en E0 |
| Preflight | `PREFLIGHT_FAILED` · `CUDA ajena o sin liberar`. La sonda confirmó un proceso CUDA ajeno |
| Lanzamiento | Cero. Sin aprobación emitida |

El expediente local está en
`.runtime/mvp-real/operations/660f4d62-222f-44ac-8310-ef4e9593ef20/`.
Contiene `pending.json` con el plan sellado y `preparation-error.json`
con el bloqueo. No se publica `authorization.request.json` hasta que el
preflight sea conforme. El acceso a la sesión detenida es
`http://localhost:8080/?session=479edd40-60a8-4105-a8a8-1f5e49bf2e58#dialogue`.
Tras cesar el bloqueo, preparar una nueva sesión con el mismo literal
y la abstención desactivada. La autorización se limitará a un lanzamiento
de Qwen E0, con cero reintentos. E1 y la abstención experimental requieren
validación real posterior.

### Validación de esta integración

- 51 pruebas localizadas de Python y 10 pruebas de JavaScript correctas.
  Cubren el estado de espera, la persistencia,
  la protección de evidencia testigo, las transiciones SSE, los cierres E0–E3,
  los contratos del worker parcheado y la liberación exigida por el adaptador.
- Build Vite y configuración Compose verificados. Nginx sirvió PMTiles con
  HTTP 206. Se comprobaron sesiones a través del Compose offline y la API
  real por socket y puerto 8080.
- Chromium con WebGL2 SwiftShader dibujó cartografía real, incluidas
  108 entidades renderizadas de la capa de extrusión en la vista inicial,
  y probó el flujo E0–E3, selección mapa/lista, reconexión,
  recarga y el modo testigo. [Capturas de Chromium](../frontend/test-results/dialogue-mvp/).
  Las capturas 01–11 usan ejecución offline y consultas, rankings o decisiones
  simuladas cuando aparecen. Se verificó también la reapertura de la sesión real
  detenida, que no contiene resultados de inferencia (`12-preflight-bloqueado-real.png`).

Para repetir los tres casos de abstención en Chromium, servir la siguiente
API de prueba, apuntar Vite a su puerto con `VITE_PROXY_TARGET` y ejecutar
`MVP_ABSTENTION_CHECK=true npm --prefix frontend run test:browser:dialogue`
con `MVP_BASE_URL` de Vite y `CHROME_PATH` del Chromium disponible.

```bash
ATLAS_MVP_MODE=offline PYTHONPATH=.:src:tests python -m uvicorn   browser_dialogue_abstention_app:application --factory --host 127.0.0.1 --port 18083
```

[Informe técnico](DIALOGUEVPR_TECHNICAL_REPORT.md) ·
[Inventario experimental y contratos](DQ_DEVELOPMENT_FLEXIBLE_BATCH.md)

## Refinamiento visual y relanzamiento del 26 de noviembre de 2026

La vista de diálogo usa una cabecera única, panel plegable y mapa a toda
altura. En la vista de 1.440 px, el mapa ocupa el 74 % del ancho. El panel
alterna conversación y candidatos. Los pasos SSE se muestran durante el
procesamiento y las preguntas ocupan el primer plano cuando es el turno
del usuario. La configuración agrupa los detalles técnicos.

El estilo local diferencia las vías mediante el atributo OSM `highway` y
resalta plazas y zonas verdes. El mapa conserva la misma instancia durante
el diálogo. La perspectiva 3D usa la auditoría existente de alturas y las
geometrías de siempre. Los controles flotantes siguen accesibles a
pantalla completa. La atribución OSM se mantiene con un enlace compacto.
Si el servicio de diálogo no responde, el visor puede abrir el mapa desde
el manifiesto cartográfico local.

La comparación de Chromium se guardó en
[antes](../frontend/test-results/dialogue-refinement/before/) y
[después](../frontend/test-results/dialogue-refinement/after/). Las escenas
de conversación, ranking y abstención usan dobles offline. Las teselas y
extrusiones son reales. WebGL2 se comprobó con SwiftShader. La cobertura
de alturas explícitas sigue siendo parcial.

Se reconstruyó solo el frontend y se recreó su contenedor en el proyecto
existente. El modo real usa el socket del operador y conserva el puerto
8080, los volúmenes y el expediente Qwen detenido. El visor offline de
pruebas se cerró antes de restaurar el operador. La validación de la
instalación real se hizo mediante peticiones de lectura. Las capturas del
contenedor se guardaron en
[despliegue](../frontend/test-results/dialogue-refinement/deployed/).
El operador quedó activo en la unidad de usuario transitoria
`atlas-mvp-dialogue-operator.service`.

```bash
export ATLAS_MVP_MODE=real MVP_API_REPLICAS=0 MVP_BIND_HOST=127.0.0.1 MVP_HTTP_PORT=8080
export MVP_FRONTEND_IMAGE=atlas-dialogue-frontend:refined MVP_FRONTEND_CONTAINER_NAME=atlas-dialogue-real-web
docker compose -p atlas-dialogue-real -f compose.mvp.yaml config --quiet
docker compose -p atlas-dialogue-real -f compose.mvp.yaml build frontend
docker compose -p atlas-dialogue-real -f compose.mvp.yaml up -d --no-deps --force-recreate frontend
```

El HTML se sirve con `Cache-Control: no-cache` y conserva el caché de
recursos versionados por hash. El comando habitual sigue siendo
`docker compose -f compose.mvp.yaml up` con el entorno del perfil deseado.

### Edificios estimados y cobertura 3D ampliada

El visor utiliza `madrid-context.pmtiles` si está disponible. Se generó con
un margen de 2.000 m alrededor de D004 a partir del PBF OSM local y con
los mismos catálogos F1. El PMTiles original de 250 m sigue disponible
como respaldo. Nginx sirve el archivo ampliado por rangos. En 3D se limita
la cámara para conservar margen cartográfico con la perspectiva inclinada.

La leyenda distingue las alturas explícitas de OSM y los volúmenes
estimados. Las estimaciones usan 3 m por planta cuando la etiqueta
es utilizable y una altura orientativa de 9 m, o 3 m para cobertizos,
garajes y cubiertas. El ajuste de renderizado de hasta 0,4 m ayuda a
distinguir superficies estimadas coplanares. El menú Capas permite
ocultar las estimaciones. El sombreado 3D muestra el relieve de los
edificios sobre un suelo plano. El archivo cartográfico no incluye un
modelo de elevación del terreno ni texturas de fachadas.

La generación reutilizó el script `scripts/build_madrid_pmtiles.py`
del repositorio local `TFG-geolocalizacion-textual-maplibre-pgx` con
`--margin-m 2000 --output <ruta del MVP>/data/processed/map-assets/madrid-context.pmtiles`.
El directorio de recursos contiene el PMTiles y su JSON de procedencia.

La paleta patrimonial y el recorte PNOA local se detallan en [Patrimonio, alturas y ortofotografía](MVP_CARTOGRAFIA_PATRIMONIO.md).

## Interpretación Flexible v4 y correcciones

El generador ordinario devuelve únicamente `[{"text":"English observation."}]`.
El operador presenta la respuesta literal, la propuesta y las unidades
activas al revisor. Para una adición, el revisor registra
`update_kind: append` y confirma que el texto conserva referentes y
calificadores y que no hay conflicto. Si hay duda, mantiene la propuesta
pendiente de revisión o la rechaza. La clasificación examina el
significado de la respuesta y su relación con las unidades activas.

Para una corrección explícita, el revisor registra
`update_kind: explicit_correction` y documenta los objetivos en
`replacements`, con identificador de la unidad nueva, hashes de las
unidades afectadas, fragmento literal, justificación y confirmación de
los hechos no contradichos. Si la unidad nueva pierde alguno de esos hechos,
el revisor conserva el estado previo. El generador ordinario carece de
campos de sustitución. Se conserva el control de duplicados y la revisión
usa los datos existentes, sin otra inferencia.

Los recibos asistidos nuevos se archivan por sesión y operación. Los
formatos v2 y v3 y el recibo anterior de E1 siguen siendo legibles.

### Alcance de la revisión de adiciones

El MVP comprueba automáticamente el JSON, los campos, los hashes, la
ronda y los duplicados. En uso ordinario y ejecución automatizada, la
admisión textual es local. Cuando acepta una adición, conserva las
unidades anteriores y audita la consulta con CLIP. Un conflicto, una
referencia sin resolver o una propuesta fuera de la admisión local
conserva el último resultado válido y su motivo. La política real
predeterminada es `general`, compartida con el factorial. Las
sesiones persistidas conservan la política con que fueron creadas.

La calificación dirigida puede emitir `text-review.request.json`
y esperar el recibo `text-review.json`. Una corrección revisada
requiere evidencia específica y preserva los hechos vigentes.
[Modos del frontend y del ejecutor experimental](DIALOGUEVPR_TECHNICAL_REPORT.md#22-modos-de-ejecución-y-validación).

### Cierre funcional E0–E3 del 26 de noviembre de 2026

La sesión sintética terminó con `completed / MAX_ROUNDS`, tres preguntas
reales de DQ-Pilot, tres respuestas literales y cuatro rankings exhaustivos.
Cada ronda conserva su reserva dinámica Top-50. El panel B_adaptive
mantuvo los diez candidatos con nueve o diez vistas disponibles. La
sesión reutilizó tras revisión los textos nativos asistidos en E1 y E2.
Flexible v4 produjo la unidad final de texto compatible en E3, incorporada
con aprobación semántica explícita. CLIP confirmó 200 de 300 posiciones.

El cierre real quedó verificado mediante SSE y Chromium. La duración
observada fue de 2 h 13 min 10 s entre el primer evento y el cierre, con
20 min 21 s sumados de las operaciones supervisadas que hicieron inferencia.
La sesión carece de GT y queda fuera de la evaluación de precisión. La
validación completamente autónoma sigue pendiente.

El resultado interno conserva la consulta, ranking, reserva y respuestas
de la ronda final. El ID de consulta enlaza con la sesión y su historial.
Una comprobación offline proyectó los datos al contrato OSM
`refinement_result/v1` con los 253 candidatos y 50 IDs de reserva. La
compatibilidad directa requiere adaptar el estado y usar las similitudes
del ranking nativo. Queda pendiente formalizar la entrega de datos y
verificar la procedencia geométrica antes de integrar OSM.

### Admisión operativa acotada y piloto de abstención

La política `dialogue-plaza-observations-v1` compara cláusulas completas
del literal español y de las unidades inglesas. Admite observaciones en
la plaza sobre árboles, bancos, fuentes y farolas, con cantidad, tamaño,
visibilidad o incertidumbre en las formas admitidas. Comprueba referentes
y valores contra el historial literal y las unidades activas. Cada
decisión automática se guarda en `text-admission.json` con los hashes y los
atributos comprobados, y se recalcula al reproducir el historial. El
recibo declara que no hubo revisión semántica humana.

Las formas complejas, los referentes dudosos, los conflictos detectados
y los cambios de polaridad o valor siguen en revisión. La protección
de correcciones explícitas y parciales continúa exigiendo evidencia.
El esquema inválido se rechaza. La política conserva los bloques
anteriores y no certifica equivalencia semántica general. Las variantes
indirectas del contexto y la cobertura del vocabulario siguen siendo
limitaciones. Se mantiene la finalización voluntaria existente. Una
aclaración interactiva tras una salida dudosa queda fuera de este cambio.

El [piloto de abstención](../config/dialogue_abstention_pilot.json) se
predeclara en H36 antes de observar su panel. Usa el literal fijado,
E0 exhaustivo y el perfil B_adaptive. Prima el resultado nativo de
una sola generación con el prompt de abstención existente.
La cobertura 9/10 o 10/10 habilita el paso visual y la ausencia de
fotos nunca cuenta como abstención. Se distinguen pregunta, abstención,
panel insuficiente, salida inválida, fallo, cierre voluntario y
máximo alcanzado. Una abstención exige cierre `NO_USEFUL_QUESTION`
y Top-50 E0 íntegro. Una pregunta válida deja pendiente la validación
real de abstención. No hay operación sellada ni autorización emitida.

### Admisión operativa general

`general` intenta primero la comprobación acotada. Puede incorporar el
bloque inicial común y adiciones nativas de Flexible v4 sobre cualquier
referente visual. El recibo general liga los hashes de la propuesta y
del literal al historial. Documenta la validación estructural, el
control de duplicados exactos y las señales léxicas de corrección,
conflicto, ambigüedad, negación e incertidumbre. También deja constancia
de la fidelidad, cobertura, deduplicación semántica y ausencia de
contradicciones que quedan sin certificar. CLIP audita el presupuesto de
la consulta antes de CT2L.

Los conflictos detectados y las referencias ambiguas conservan el
último resultado válido y generan mensajes distintos en el frontend.
Las correcciones explícitas y otras propuestas dudosas pueden pasar a
revisión. Una sustitución requiere referencias y evidencia humana
según el contrato existente. El resultado inválido se rechaza.

La nueva sesión de desarrollo usa `general`, B_adaptive, abstención
automática y un máximo de tres preguntas. Una abstención en E0 valida
solo el cierre temprano. Si se publica una pregunta, se espera una
respuesta libre en el frontend. H36 sigue siendo la comprobación
independiente de abstención. Cada lanzamiento conserva su autorización
y telemetría.

## Integración futura con OSM y VLM

N = 50, K_dialogue = 10 y K_output = 10. Cada respuesta admitida da
lugar a una recuperación CT2L sobre todo el catálogo. El contrato de
cierre conserva el último Top-50, que OSM y el VLM reordenarán conservando
el conjunto.
[Flujo definitivo](TFG_COMPLETION_ROADMAP.md#configuración-definitiva-de-la-reserva-y-orden-de-cierre).

El perfil experimental usa autorización por operación y conserva sus
sellos. El interactivo ordinario emitirá una autorización interna de un
uso ligada a la sesión, entrada admitida, plan aprobado y caducidad. Ambos
perfiles mantienen preflight, guardas de memoria, CUDA y disco, StageLease,
supervisión, cgroups, postflight y recuperación de fallos. Las pruebas
con dobles comprobarán caducidad, no reutilización, idempotencia, exclusión
y aislamiento de ambos perfiles. Activación interactiva real pendiente.

## Agrupamiento espacial del ranking final

La primera implementación construía un grafo de las diez celdas y
aceptaba componentes conexas de dos o más candidatos. Usaba la
distancia mínima entre polígonos, con radio 0 m y tolerancia de
10⁻⁶ m. Así conectaba celdas por borde o vértice, agrupaba también
los checkpoints y medía la separación mayor de cada componente
sin usarla como límite. Un extremo de una cadena podía quedar lejos
del otro aunque cada pareja consecutiva estuviera en contacto.
H33 produjo grupos de 4, 3 y 2 celdas y E3 un grupo de 3 con ese
criterio. El visor dibujaba contornos con un estilo común.
[Auditoría histórica](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/geometry.json) ·
[Chromium histórico](../.runtime/mvp-general-development/spatial-top10-audit-20261201.PeD957bM/browser.json).

### Regla geométrica y configuración

El cálculo opera sobre las geometrías canónicas de 50 × 50 m en
EPSG:25830. La API ampliada usa `ATLAS_SPATIAL_MIN_CANDIDATES=5`
y `ATLAS_SPATIAL_MAX_GAP_M=100` de forma predeterminada. Se
admiten mínimos enteros entre 2 y 10 y límites métricos finitos
desde 0 m. K_output conserva sus diez posiciones y la distancia
de enlace sigue en 0 m.

Dos celdas enlazan cuando su distancia mínima está dentro de la
tolerancia de 10⁻⁶ m y comparten borde o superficie efectiva. El
cálculo alinea vértices dentro de esa tolerancia para comprobar
el borde, exige una longitud común superior a la tolerancia y
descarta solapes del orden de una franja numérica. El contacto
aislado por vértice queda fuera. El barrido compara esa regla con
la conexión por borde o vértice. Centro y Retiro se conectan
únicamente por su geometría, a través de la misma regla métrica.

La dispersión de un grupo es **el máximo, entre todos los pares,
de la distancia mínima entre sus polígonos**. Se exige que ese
valor sea como máximo el límite configurado con la misma
tolerancia. La distancia entre centroides, el diámetro de la
unión, su anchura, su altura y su superficie son magnitudes
distintas. La superficie publicada es el área de la unión en
EPSG:25830 y se redondea a dos decimales en m². El GeoJSON
representa la unión de las celdas reales en WGS84 y conserva
huecos y recortes.

El algoritmo recorre las componentes conexas originales. Cuando
una excede el límite, examina sus subconjuntos de tamaño válido
y exige conectividad interna y dispersión admisible. Con diez
celdas hay como máximo 1.024 subconjuntos contando el vacío.
Se consideran primero los grupos de mayor cardinalidad, luego
los de mayor suma de rangos recíprocos y finalmente la secuencia
ascendente de posiciones en orden lexicográfico. Cada propuesta
aceptada reserva sus miembros, de modo que un candidato figura
en un máximo de un grupo. Esa prioridad favorece los grupos
grandes y puede dejar celdas sin asignar. El resumen distingue
celdas sin enlaces y celdas fuera de los grupos admitidos.
[Implementación](../src/tfg_phase0/spatial_top10.py).

### API, persistencia y MapLibre

Los checkpoints E0–E3 publican lista y celdas individuales. La
API agrega `spatial_consensus` a `final_ranking` al completar
los refinamientos seleccionados. Si ambos están desactivados,
el cierre toma el último ranking CT2L. La finalización voluntaria
sigue el mismo cierre con los módulos seleccionados. SSE anuncia
el cambio de estado y el navegador vuelve a consultar el ranking
persistido. Si se reabre una sesión completada con el resumen
histórico, el GET proyecta la regla actual sobre sus resultados
y conserva intacto el snapshot. La selección de un checkpoint
archivado muestra sus celdas y su lista.

MapLibre conserva selección individual y sincronización de lista
y mapa en 2D y 3D. La capa opcional aplica relleno semitransparente
bajo las celdas y un contorno de color propio para cada área.
La lista final muestra identificador, recuento, posiciones,
pertenencia del Top-1, área y dispersión. Si no hay grupos
admitidos, la vista muestra las celdas individuales. El agrupamiento
describe el consenso espacial entre candidatos. Las puntuaciones,
posiciones, coordenadas, Top-1, reserva y entradas de Recall@K y
GeoRecall@K se conservan. Las ocho variantes experimentales
siguen usando sus contratos de ranking.
[Cierre backend](../backend/atlas_api/dialogue_catalogs.py) ·
[Persistencia y lectura](../backend/atlas_api/dialogue_interactive_routes.py) ·
[Mapa](../frontend/src/dialogue-map.js) ·
[Lista](../frontend/src/dialogue-session.js).

### Comparación offline y verificación

Los valores de la tabla indican tamaños de grupos con borde y
mínimo de cinco. Un guion acreditó la conservación exacta de
las filas de entrada y utilizó solo H33, E3 y controles sintéticos
con geometría de 50 m, sin inferencias ni GT.

| Top-10 o control | 50 m | 100 m | 150 m |
|---|---:|---:|---:|
| H33 final y checkpoint CT2L de E3, por separado | 0 | 0 | 0 |
| Disperso, dos juntos y cuatro juntos | 0 | 0 | 0 |
| Cinco compactos | 5 | 5 | 5 |
| Seis compactos, con Top-1 dentro o fuera | 6 | 6 | 6 |
| Diez compactos | 7 | 10 | 10 |
| Seis celdas en línea, 200 m entre extremos | 0 | 0 | 5 |
| Núcleo compacto conectado a celdas periféricas | 6 | 7 | 8 |
| Dos grupos canónicos de cinco, Centro y Retiro | 5 + 5 | 5 + 5 | 5 + 5 |

Con el mínimo de dos, un par por borde se conecta y un par
por vértice solo entra en la comparación que permite diagonales.
En un control con una prolongación conectada por vértice, a
100 m entraron seis por borde y siete al permitir diagonales.
Así se eligió el borde para evitar que el contacto puntual ampliara
el área. El límite de 100 m es provisional. La tabla describe
casos geométricos y queda pendiente su calibración para las
distribuciones de candidatos del protocolo.

Chromium comprobó el control Centro–Retiro y reabrió H33 y E3
en la compilación Vite aislada. En escritorio de 1.440 px y
móvil de 390 px, en 2D y 3D, verificó diez celdas, dos áreas de
12.500 m², colores diferenciados y la secuencia 2→0→2 del
interruptor. Conservó el orden de lista, las puntuaciones, la
posición de los marcadores y la selección. Los píxeles cambiaron
al apagar la capa y su restauración recuperó cada vista a cámara
fija. Al elegir E0 en el control final, desaparecieron la capa y
sus fichas, pese al resumen intermedio guardado en la copia.
H33 y E3 conservaron únicamente las celdas individuales.
[Barrido](../.runtime/mvp-general-development/spatial-top10-final-20261201/geometry-comparison.json) ·
[Chromium](../.runtime/mvp-general-development/spatial-top10-final-20261201/chromium.json) ·
[Comparación de capturas](../.runtime/mvp-general-development/spatial-top10-final-20261201/pixel-comparison.json) ·
[Pruebas geométricas](../tests/test_spatial_top10.py) ·
[Cierre voluntario](../tests/test_expanded_refinement.py).
