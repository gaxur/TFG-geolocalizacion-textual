# Frontend de consulta exterior

La [cartografía de patrimonio y vegetación](MVP_CARTOGRAFIA_PATRIMONIO.md) conserva las decisiones de presentación y las [capturas de referencia](capturas/). La aplicación se construye en [frontend](../../../frontend/) con su fichero de bloqueo, su configuración de Vite y su contexto de Docker.

## 1. Objetivo

Presentar consultas, turnos y ubicaciones en un mapa explorable desde el puerto 8080.

## 2. Funcionalidad

Elegir la variante, confirmar testimonio, contestar preguntas admitidas y recuperar la sesión tras recargar.

## 3. Modelo, versión y procedencia

`atlas-tfg-prototype` 0.1.0, Vite 7, MapLibre GL JS y PMTiles según el bloqueo de npm del proyecto.

## 4. Características técnicas

Cliente web, eventos SSE y capas locales con solicitudes parciales HTTP. El panel muestra diez posiciones.

## 5. Arquitectura

El navegador presenta revisiones del backend. Nginx sirve la aplicación y las capas montadas en lectura.

## 6. Fundamentos

La revisión persistida identifica el último efecto confirmado aunque el navegador pierda una notificación.

## 7. Algoritmos y fórmulas

El número de variante es `1 + 4D + O + 2V` con bits de diálogo, OSM y VLM. Mostrar V01–V08 con dos dígitos.

## 8. Implementación del TFG

Se separan el formulario, el progreso, el panel de diálogo y el mapa con contornos de búsqueda. [src](../../../frontend/src) · [nginx.app.conf](../../../frontend/nginx.app.conf) · [package-lock.json](../../../frontend/package-lock.json).

## 9. Entradas y salidas

Entran descripción, factores, respuestas y eventos de sesión. Salen estado, pregunta, orden y localización de candidatos.

## 10. Integración

La API conserva la identidad de la sesión. La elección de vista, la ortofoto y los edificios 3D afectan a la presentación.

## 11. Configuración

El [cliente](../../../frontend/src/api.js) utiliza `/api/v1` en el mismo origen. Si el despliegue necesita otra base, definir `VITE_ATLAS_API_BASE_URL` al compilar con Vite. El valor queda visible en el navegador. Mantener credenciales y datos de sesión fuera de esa variable.

Abrir `/#dialogue` en la instancia local. V01 sirve de control. Una sola sesión personal activa. Retiro centra el parque.

El envío necesita 60 segundos seguidos de estabilidad. La interfaz consulta cada dos segundos el progreso del mismo envío. El contador puede volver a cero si cambia la presión de memoria o la disponibilidad del equipo. La estimación desaparece cuando faltan muestras válidas. A los 100 segundos de espera de admisión, la pasarela devuelve el formulario con el texto conservado. El arranque del controlador y las etapas posteriores tienen sus propios tiempos.

## 12. Dependencias

Node 24 para validar y compilar, navegador con WebGL, PMTiles locales y ortofoto PNOA 2023.

## 13. Dispositivo y justificación

Navegador para la visualización y CPU para el build. Las cargas de modelos quedan en los trabajadores del servicio.

## 14. Optimizaciones

Las solicitudes de rangos leen las teselas necesarias. Recuperar la revisión evita reenviar la consulta.

## 15. Problemas encontrados

Una recarga durante Q3 podía dejar incertidumbre sobre qué pregunta estaba publicada. La extensión este podía confundirse con cobertura científica.

El 14 de diciembre una parada de memoria dejó pendiente la acreditación de salida del modelo visual. La reserva impedía acumular incluso la primera muestra. La [investigación del 8080](../../../docs/EXPERIMENTS.md#estabilidad-del-frontend-ordinario-del-8080) separa ese bloqueo de la espera normal.

## 16. Soluciones

Reabrir la sesión por identidad, comprobar el turno y mantener visibles los contornos de Centro y Retiro.

Si el supervisor aún conserva la reserva, comprobar la operación propietaria y su cierre. El supervisor puede volver a medir la liberación tras un veto de memoria. El resultado fallido se conserva. Nunca borrar `owner.json`, editar el terminal ni lanzar otra inferencia para liberar la reserva.

## 17. Experimentos

Ensayar estados vacíos, combinaciones y reconexión en Node. La validación interactiva de Chromium utiliza la instancia correspondiente a su corte.

## 18. Resultados positivos y negativos

Se observó reanudación en Q3 en el control ordinario. La ortofoto queda limitada a los recintos aunque la cartografía vectorial continúe hacia el este.

## 19. Limitaciones

Un build local carece de efecto sobre el servicio instalado. La paridad protegida exige el perfil y las identidades de despliegue.

## 20. Ejecución y reproducción

Usar Node 24 en una copia temporal con la caché npm del [perfil de desarrollo](../../../docs/PERFIL_EXTERIOR_1312.md). El directorio `dist` de esa copia es desechable. Para inspección local, abrir [la consulta](http://127.0.0.1:8080/#dialogue), seleccionar Retiro y alternar Satélite y 3D sin enviar un testimonio.

```bash
cd frontend && npm ci --offline --ignore-scripts --no-audit --no-fund && npm test && npm run build
```

## 21. Evidencias

[Diseño pareado y controles](../../05_experimentos/Evaluacion_factorial/README.md) · [Controles del navegador](../../../docs/VALIDACION_FUNCIONAL_ORDINARIA.md).

## Referencias históricas por línea

[Consultar la revisión archivada](../../06_analisis_documentacion/Reproducibilidad/README.md#consulta-de-las-series-históricas) de `fases/04_integracion_ia/Frontend/README.md`. La numeración corresponde al texto original.

- <a id="acceso-personal-supervisado-en-docker-puerto-8080"></a>Línea 9 · Acceso personal supervisado en Docker, puerto 8080
- <a id="consulta-personal-supervisada-del-parque"></a>Línea 39 · Consulta personal supervisada del parque
- <a id="hist-informe-punto-2-8080"></a>Línea 640 · hist-informe-punto-2-8080
- <a id="progreso-y-estados-con-expedientes-reales"></a>Línea 51 · Progreso y estados con expedientes reales
- <a id="validación-de-la-candidata-durante-la-pausa-de-gb10"></a>Línea 103 · Validación de la candidata durante la pausa de GB10

## Alcance del mapa y límites de la vista 3D

El mapa de contexto de D004 conservaba 2 km de margen para evitar huecos al desplazar la cámara. El centro navegable se limitaba a la franja interior y el zoom mínimo era 14,5. Esos límites visuales no definían la galería. La ampliación mantiene la separación entre contexto y recuperación. Retiro Este aporta contexto cartográfico.

La vista de edificios estima altura a partir de las plantas a razón de 3 m por planta y aplica la referencia visual de 9 m si falta el dato. La extrusión no acredita aspecto, textura o altura real. Las fuentes estudiadas no cubrían conjuntamente el ámbito, el recorte, los permisos y la distribución local de texturas de fachada. Las hipótesis de integración de PNOA y edificios texturizados quedaron sin activar. Cualquier cambio exige comprobar procedencia, cobertura, límites de uso y servicio local. La ortofoto consultada para calibración queda fuera del frontend y de la inferencia.

Véanse [la cartografía del MVP](MVP_CARTOGRAFIA_PATRIMONIO.md) y [las condiciones de uso](../../../docs/LICENSES_AND_PERMISSIONS.md).
