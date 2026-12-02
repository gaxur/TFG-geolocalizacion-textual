# Rediseño profesional MapLibre y DialogueVPR

## Skills y herramientas

Se consultó el directorio verificable `skills.sh`:

- `anthropics/skills/frontend-design`: 1,1 M instalaciones, repositorio Anthropic
  con 195 k estrellas y auditorías Trust Hub, Socket y Snyk aprobadas.
- `vercel-labs/agent-skills/web-design-guidelines`: 869 k instalaciones,
  repositorio Vercel con 34 k estrellas; Trust Hub/Snyk aprobados y advertencia
  Socket por descargar las guidelines actuales.
- `vercel-react-best-practices`: no aplicable porque el frontend es JavaScript
  vanilla/Vite, no React.

No se instalaron skills ni scripts remotos. Se aplicaron directamente sus pautas
revisadas: dirección visual deliberada, composición cartográfica, jerarquía,
accesibilidad, estados reales, reduced motion y responsive. Chromium/CDP y los
fixtures locales existentes sustituyen Playwright sin añadir dependencias.

## Sistema visual

- Mapa: 65–75 % de escritorio; medición Chromium final fake 70,9 %.
- Panel lateral: 350–410 px, scroll independiente y composer sticky.
- Paleta sobria verde/cartográfica, superficies blancas y sombras contenidas.
- Radios 7–20 px según jerarquía, tipografía Inter del proyecto y escalas
  compactas adecuadas para aplicación, no landing page.
- Marcadores numerados como representación principal; la lista compacta accesible
  queda oculta por defecto y la selección permanece sincronizada.
- Móvil: mapa a viewport completo y panel como bottom sheet sobrepuesto.

## Modal de progreso

Se usa `<dialog>` nativo:

- focus trap e inert proporcionados por el navegador;
- Escape cancelado y sin cierre por backdrop;
- sin botón cancelar porque backend no ofrece cancelación segura;
- indicador indeterminado, nunca porcentajes ficticios;
- etapas Qwen, CrossText2Loc y persistencia basadas en eventos reales;
- cierre únicamente en `waiting_user`, `completed`, `failed` o `unknown` global;
- reconexión GET/SSE mantiene el modal mientras el estado siga running/pending;
- foco restaurado al control previo al cerrar.

## DialogueVPR

- Chat con preguntas y respuestas diferenciadas.
- Indicador pregunta N del máximo publicado por el backend.
- Modal abierto únicamente mediante **Refinar ubicación**, después de mostrar E0.
- Textarea autoajustable.
- Enter envía; Shift+Enter inserta salto; composición IME respetada.
- Doble envío bloqueado por estado/modal e idempotencia.
- Borrador conservado ante reconciliación ambigua sin avance durable.
- Último ranking válido permanece ante fallos posteriores.

## Pruebas visuales

- [Estado inicial escritorio](screenshots/integrated-app-initial-desktop-v2.png).
- [Modal de progreso escritorio](screenshots/integrated-app-progress-modal-v2.png).
- [DialogueVPR móvil](screenshots/integrated-app-dialogue-mobile-v2.png).

Las capturas usan API fake identificada y no son resultados científicos. Chromium
validó modal/foco, proporción 70,9/29,1, mapa/panel móvil, composer y ausencia de
overflow. Este agente no puede revisar píxeles; queda recomendada revisión estética
humana desde Windows.

Estas imágenes constituyen el baseline previo inmediato. La captura posterior del
nuevo modal bajo demanda y de la lista oculta queda pendiente de ejecutar el smoke
fixture en una estación local con Chromium; no se recrearon contenedores ni se
ejecutó una prueba de navegador pesada en PGX durante esta tarea.

## Cartografía y vegetación

El mapa ajusta la cámara al Top-10, ofrece popups breves y conserva los overlays
por encima de edificios y vegetación. El estilo distingue parques, jardines,
césped, bosque y matorral cuando esas clases existen en PMTiles. El extractor
admite `natural=tree`, `natural=tree_row` y `barrier=hedge` en posiciones OSM
reales. No se generan especies, alturas ni puntos procedimentales ficticios.

Las alturas de edificios mantienen tres procedencias visuales diferenciadas:
`height` explícita, `building:levels × 3 m` y fallback de 9 m. Las dos últimas
son ilustrativas y no modifican los datos OSM ni el ranking científico.

## Ortofotografía

No se activa una capa satélite. D014 mantiene satélite fuera del MVP y D015 exige
validar proveedor y licencia. PNOA/IGN es la opción pública prioritaria, pero aún
faltan un artefacto local reproducible, fecha de vuelo, resolución, hash,
atribución y validación de redistribución/caché para D004. Consumir un WMTS remoto
sin resolver esas condiciones rompería la prioridad local del despliegue.

## Rendimiento y límites

MapLibre se carga de forma diferida y el mapa se actualiza sin reconstruirse en
cada evento. No se añaden Three.js ni deck.gl. El build actual advierte que el
chunk dinámico de MapLibre es de aproximadamente 1,13 MB sin comprimir; queda como
presupuesto a optimizar. Los tests de interfaz son fixtures: la integración real
con modelos, V9a/Worker V11 y el end-to-end GPU siguen pendientes y no se declaran
validados.

## Validación cartográfica real de 2026-11-19

Se reconstruyó en CPU un candidato PMTiles v3 desde el PBF Geofabrik fijado, sin
sobrescribir el archive operativo. Identidad:

- PBF SHA-256: `9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8`;
- PMTiles SHA-256: `dfff769c24ad32347cfa978d772244ec0ebbffe9226f93a7f035b30ba76928bd`;
- tamaño: 14.202.784 bytes;
- 13.182 nodos `natural=tree`, 685 líneas `tree_row`/`hedge` y 13.213
  representaciones `vegetation_3d` en el contexto de 2 km;
- 651 teselas MVT leídas y decodificadas completamente.

Chromium 156, API fixture y recursos cartográficos reales produjeron
`APP_FLOW_BROWSER_PASS`. En la cámara auditada del nodo OSM `4208110824`, MapLibre
renderizó 190 edificios 3D y 46 árboles 3D; la fuente contenía 277 árboles en las
teselas de la cámara. Nginx respondió con HTTP 206 y no hubo peticiones a
proveedores cartográficos externos.

Las posiciones de árbol son OSM observadas. La huella visual de 2,5 m y la altura
de 6 m cuando falta `height` son ilustrativas; se conservan como tales en el
artefacto. Candidatos y celdas permanecen por encima y seleccionables.

Capturas generadas con fixture, no inferencia:

- [Escritorio 3D con cartografía real](screenshots/frontend-after-desktop-3d.png),
  SHA-256 `902c7289bfe88251b365abb430f5c69203b1193c654a32bc6ed0756209922992`.
- [Móvil](screenshots/frontend-after-mobile-dialogue.png), SHA-256
  `a68e6126e79a149f7ea645970de2fe6b6e82c5f4ca64176fb4152c0a577fafde`.

El agente no dispone de visión para revisar estéticamente los píxeles; los hashes,
dimensiones de navegador y contadores de render sí quedaron comprobados.
