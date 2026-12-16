# Módulos comunes de integración

El paquete `tfg_phase0` contiene contratos transversales que usan
la aplicación, los workers y las herramientas de evaluación.
FastAPI y los procesos nativos importan el mismo paquete. Los
manifiestos de montaje y los permisos enlazan los archivos por
ruta y SHA-256. La ubicación operativa permanece en `src/`
mientras las unidades instaladas dependan de sus rutas.
[Paquete](../../../src/tfg_phase0) · [Esquemas](../../../schemas).

| Componente | Entradas y salidas | Integración y comprobación |
|---|---|---|
| Admisión y procedencia | Literal, contexto, identificadores, huellas y presupuesto. Devuelve un resultado admitido o un estado de rechazo o espera. | Los adaptadores verifican los mismos contratos al recuperar terminales. [Pruebas](../../../tests/test_pgx_supervisor_dispatch.py). |
| Perfiles y catálogos | Configuración, regiones, catálogo y manifiestos de recursos. Devuelve la vista validada de los candidatos y sus identidades. | CPU. CT2L, adquisición fotográfica, refinamiento y factorial usan la misma identidad. [Implementación](../../../src/tfg_phase0/expansion_profile.py). |
| Persistencia | Registros JSON canónicos con SHA-256, un escritor por checkpoint y publicación atómica. | La reanudación reutiliza identidades y datos persistidos. [Implementación](../../../src/tfg_phase0/append_jsonl_checkpoint.py) · [Pruebas](../../../tests/test_append_jsonl_checkpoint.py). |
| Aislamiento y transporte | Registros y montajes por operación, UID del interlocutor, autoridad y recibos de liberación. | UNIX IPC, StageLease, MemoryGuard y DQ56. [Infraestructura](../Infraestructura/README.md) · [Activación](../../../docs/PGX_ACTIVACION_OPERATIVA.md). |
| Ranking y evaluación | Identidades, puntuaciones, distancias, asignación de referencia y orden sellado de variantes. | Los modelos y sus versiones se documentan en sus componentes. Las métricas se ejecutan en CPU después de liberar y verificar los terminales. [Métricas](../../06_analisis_documentacion/Metricas/README.md). |

Para comprobar un cambio en este paquete, usar el intérprete CPU y los
tests del consumidor afectado. El checkout limpio mantiene el mismo
nombre de paquete para los consumidores históricos. Los límites
dependientes de los modelos se califican en sus propios perfiles.
[Perfil común](../Infraestructura/README.md) · [Regresión reproducible](../../06_analisis_documentacion/README.md).

## Contratos de la Fase 0

Este documento describe la infraestructura contractual inicial. No genera
datos, no descarga OSM, no carga modelos y no fija parámetros experimentales.

### Estructura

```text
config/madrid.yaml
schemas/
  region_config.schema.json
  manifest.schema.json
  llm_geo_query.schema.json
  evaluation_example.schema.json
  experiment_parameters.schema.json
src/tfg_phase0/
  config.py
  validation.py
  provenance.py
tests/test_phase0.py
```

`config/madrid.yaml` utiliza el subconjunto JSON de YAML 1.2. Se ha elegido así
para que la Fase 0 no introduzca todavía un parser o dependencia de proveedor.

### Contratos

- **Región:** conserva la bbox D004, EPSG:4326 y el CRS proyectado EPSG:25830.
- **Manifest:** relaciona `candidate_id`, coordenadas y referencias opcionales a
  imágenes, embeddings y scenes. No inventa el formato interno de CrossText2Loc
  ni GOTPR.
- **LLM:** solo admite intención geográfica estructurada. No incluye campos para
  Overpass QL, coordenadas inventadas o `candidate_id`.
- **Evaluación:** separa texto, split, procedencia, coordenada observada,
  asignación derivada al catálogo y reproducibilidad.
- **Parámetros experimentales:** permite valores `null`; no convierte los
  valores provisionales de D003, D021, D024, D029, D030 o D031 en defaults.

### Validación

La biblioteca estándar de Python proporciona el validador básico utilizado por
los tests. Los ficheros `.schema.json` son la especificación portable para
incorporar más adelante un validador JSON Schema completo si el proyecto lo
necesita.

### Reproducibilidad

`provenance.py` produce JSON canónico y hashes SHA-256 de parámetros. Las fases
posteriores deberán añadir snapshot OSM, versión de catálogo, versión de código,
checkpoint y hashes de artefactos cuando esos recursos existan.

La evolución de estos contratos para construir la cuadrícula y el manifest
físico se documenta en [PHASE1_GEOGRAPHIC_CATALOG.md](../../03_catalogo/Candidatos/README.md).
