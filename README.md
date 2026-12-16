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

## Situación del 16 de diciembre de 2026

La [estabilidad ordinaria de desarrollo](docs/EXPERIMENTS.md#validación-de-personal-psi-v14-en-chromium) está cerrada para las condiciones observadas. Con v14 se completaron V05, V01 y V02 en Chromium, con avisos de cobertura, Top-10 y liberación verificada. Las ocho variantes tienen entregas reales en el historial ordinario.

**Automatización experimental en desarrollo.** El [observador de Atlas](docs/PGX_ACTIVACION_OPERATIVA.md#activación-del-observador-en-pgx) funciona en PGX con ChatGPT Pro y Terra Low. [Una prueba visual](docs/EXPERIMENTS.md#activación-de-terra-en-pgx) confirmó la respuesta esperada y una abstención parcial. El [perfil de Madrid](fases/03_catalogo/README.md#galería-activa-de-centro-y-retiro) conserva los 1.671 candidatos. El [supervisor de desarrollo](docs/PGX_ACTIVACION_OPERATIVA.md#sesión-protegida-de-centro) recibió tres reservas reales de Qwen E0 con permiso y ventana de GPU. Las tres se detuvieron antes del arranque del modelo. El último expediente conserva el estado de admisión y requiere conciliación administrativa y una prueba de aislamiento del lanzador.

Hay 0/3 intercambios reales de B-11, 0/8 variantes protegidas completas, 1/3 del piloto y 0/6 calibraciones admitidas. La cohorte oficial sigue sin sellar y las 400 filas siguen sin iniciar. [Estado y siguiente paso](docs/TFG_COMPLETION_ROADMAP.md#próxima-tarea-recomendada).

[Alcance](docs/PROJECT.md) · [Planteamiento original](BASELINE.md) · [Decisiones](docs/DECISIONS.md) · [Experimentos](docs/EXPERIMENTS.md) · [Licencias y permisos](docs/LICENSES_AND_PERMISSIONS.md).
