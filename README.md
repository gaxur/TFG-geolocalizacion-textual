# TFG · Geolocalización exterior mediante lenguaje natural

La aplicación interpreta una descripción con Qwen y busca entre 1.671 ubicaciones de Centro y Retiro con CrossText2Loc. El usuario puede añadir diálogo, contraste geométrico y verificación visual. Se conservan 50 candidatos y se muestran diez en el mapa.

## Respaldo de desarrollo del 16 de diciembre

Copia intermedia de fuentes sobre `76a29c0`. La [hoja de ruta](docs/TFG_COMPLETION_ROADMAP.md) conserva el estado científico. Se excluyeron los cambios de la memoria, la configuración de una sesión personal, las concesiones operativas, la custodia, las credenciales, los modelos, imágenes de evaluación y datos locales. Los destinos privados de las actas se consultan en PGX. La red del observador requiere definir los dos resolutores aprobados en la instalación. La [regresión dirigida](fases/06_analisis_documentacion/Reproducibilidad/README.md#instalación-y-regresión-dirigida) distingue fuentes y activos.

## Consultar el proyecto

- [Las seis fases](fases/README.md) sitúan la revisión bibliográfica, la cartografía, el catálogo, la integración, los experimentos y el análisis.
- [Guías de implementación](fases/04_integracion_ia/README.md) y [protocolo factorial](fases/05_experimentos/Evaluacion_factorial/README.md) enlazan código, pruebas y evidencias.
- [Perfil exterior](docs/PERFIL_EXTERIOR_1312.md) fija las versiones. [Inventario y recuperación](fases/06_analisis_documentacion/Reproducibilidad/README.md) distingue datos locales, código y configuración protegida.

## Comprobar una instalación local

La [regresión dirigida de CPU](fases/06_analisis_documentacion/Reproducibilidad/README.md#instalación-y-regresión-dirigida) incluye las pruebas trasladadas a cada componente. El [índice de movimientos](fases/06_analisis_documentacion/Reproducibilidad/rutas.csv) permite localizar un archivo por su nombre anterior.

En la raíz del proyecto con Python 3.12 y los activos locales de [Madrid](fases/03_catalogo/README.md), comprobar los índices y la integridad de la galería.

```bash
python3 -B fases/03_catalogo/verificar_activos_madrid.py --local
```

La [guía del frontend](fases/04_integracion_ia/Frontend/README.md) explica cómo probar la aplicación en una copia desechable y consultar el mapa de [8080](http://127.0.0.1:8080/#dialogue). Para reproducir las pruebas de CPU se necesitan las dependencias y los datos descritos en el procedimiento local (evidencia local). Los datos privados, pesos, permisos y entornos viven fuera de Git.

## Situación del 18 de diciembre de 2026

La [estabilidad ordinaria de desarrollo](docs/EXPERIMENTS.md#validación-de-personal-psi-v14-en-chromium) está cerrada para las condiciones observadas. Con v14 se completaron V05, V01 y V02 en Chromium, con avisos de cobertura, Top-10 y liberación verificada. Las ocho variantes tienen entregas reales en el historial ordinario.

**Automatización experimental en desarrollo.** El [observador de Atlas](docs/PGX_ACTIVACION_OPERATIVA.md#alcance-del-bloque-del-17-de-diciembre) funciona en PGX con ChatGPT Pro y Terra Low. Se comprobaron los controles [V01 con texto](docs/EXPERIMENTS.md#retirada-de-v01-sin-arranque-y-cierre-del-control-de-texto) y [V02 con verificación literal OSM](docs/EXPERIMENTS.md#cierre-de-v02-y-entorno-del-planificador-visual) sobre la [galería de Madrid](fases/03_catalogo/README.md#galería-activa-de-centro-y-retiro).

La [V05 protegida](docs/EXPERIMENTS.md#primera-v05-protegida-completa-con-terra-low) completó tres turnos y cuatro rankings en desarrollo. Se conservan siete variantes protegidas con 73 liberaciones. La [cuarta apertura de V07](docs/EXPERIMENTS.md#contraste-de-la-telemetría-y-de-la-orden-de-desarrollo) está detenida en E0 con reserva pendiente de liberación. El [candidato de integración](docs/EXPERIMENTS.md#preparación-del-candidato-de-integración-del-18-de-diciembre) conserva las seis fases. Quedan el bloque autónomo, el dictamen independiente B-11, dos diálogos del piloto, la ampliación y seis calibraciones. No se ha sellado la cohorte ni se han iniciado las 400 ejecuciones oficiales. [Estado y siguientes pasos](docs/TFG_COMPLETION_ROADMAP.md).

[Alcance](docs/PROJECT.md) · [Planteamiento original](BASELINE.md) · [Decisiones](docs/DECISIONS.md) · [Experimentos](docs/EXPERIMENTS.md) · [Licencias y permisos](docs/LICENSES_AND_PERMISSIONS.md).
