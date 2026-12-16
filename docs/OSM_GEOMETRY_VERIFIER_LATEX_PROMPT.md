# Prompt para la futura incorporación del verificador OSM a LaTeX

Copia el contenido a partir de «Encargo» cuando se autorice la actualización
de la memoria. Este documento registra el encargo para esa fase.

## Encargo

Incorpora el verificador geométrico OSM del TFG al árbol `latex-memory/`.
Redacta en español académico, con el estilo de la memoria y referencias
cruzadas numeradas. Prioriza el trabajo propio, la separación entre
verificación funcional y evaluación y la trazabilidad de afirmaciones.

### Material de partida

- Consulta el [informe OSM](../fases/04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier), la
  [síntesis](../fases/06_analisis_documentacion/OSM_GEOMETRY_VERIFIER_THESIS_SYNTHESIS.md), el
  [catálogo](../fases/05_experimentos/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier_evidence_catalog) y el
  [código TikZ](OSM_GEOMETRY_VERIFIER_TIKZ.tex).
- Para mantener continuidad, consulta el [informe DialogueVPR](../fases/04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report),
  su [síntesis](../fases/06_analisis_documentacion/DIALOGUEVPR_THESIS_SYNTHESIS.md)
  y su [catálogo](../fases/05_experimentos/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_evidence_catalog).
  Están en la copia hermana del repositorio. Las evaluaciones allí
  descritas pertenecen a DialogueVPR.
- Sigue la [configuración LaTeX](../latex-memory/config.tex), las
  [fuentes normativas](../latex-memory/recursos/FUENTES.md) y la tipología
  aprobada. Para tipo B conserva el enfoque conciso del [Anexo IV EINA](https://eina.unizar.es/sites/eina/files/archivos/General/normativa/AnexosTFE/anexo_iv_instrucciones_tfg_tfm_eina.pdf).
  Usa un presupuesto editorial aproximado de 600–800 palabras para OSM
  en el cuerpo. Ajusta ese presupuesto a la extensión total.

### Cambios por capítulo

1. **Diseño.** En `capitulos/04_diseno.tex`, actualiza la arquitectura
   cerca de `sec:arquitectura` y `sec:consulta`. Incorpora del apartado A
   de la síntesis el papel de CT2L, DialogueVPR, OSM y VLM. Distingue el
   verificador que conserva toda la reserva de una futura preselección
   que pudiera recortarla. Explica las dos fuentes F2 y F4. La figura
   `\OSMFuenteArquitectura` resume su relación y la frontera offline.
2. **Implementación.** En `capitulos/05_implementacion.tex`, actualiza
   `sec:implementacion-f3`. Su título actual indica que falta el
   derivado geométrico. Registra primero el alcance de F3.2 y, a
   continuación, la normalización, las asociaciones F3 y el índice
   reutilizado. Añade una sección breve sobre admisión de claims,
   EPSG:25830, distancia mínima, compatibilidad conjunta, cobertura,
   ordenación y fallback. Señala la diferencia entre preparación
   con XML y consulta en memoria. Usa `\OSMGeometriaObservador`.
3. **Evaluación.** En `capitulos/06_evaluacion.tex`, añade una tabla
   compacta de resultados con el alcance de cada fila. Las pruebas
   CPU son funcionales, el ejemplo de ranking es sintético y F5.3b es
   una revisión histórica de 30 variantes. Registra los 15 aceptados,
   15 rechazados y cinco aceptados vacíos. Cita por separado las
   ejecuciones de 113 y 28 pruebas. Expón el piloto futuro E0–E3 para
   descripciones nuevas y la comparación predeclarada de `β_OSM=0`
   contra un valor positivo en la misma reserva. Deja la evaluación
   geográfica con GT para un protocolo separado.
4. **Conclusiones.** En `capitulos/07_conclusiones.tex`, distingue el
   desarrollo offline completado de las pendientes de fidelidad,
   calibración, activación en el MVP y evaluación visual. Señala la
   opción de una única extracción estructurada al cierre si el piloto
   evidencia cobertura insuficiente. Atribuye las afirmaciones antiguas
   que describían OSM como futuro a la integración operativa, pues ya
   existe un prototipo verificado offline.
5. **Anexos.** Usa `anexos/anexo_a.tex` para la cadena F1–F4, hashes,
   contratos, alcance de predicados, banda de distancia, compatibilidad
   conjunta, tabla de doce candidatos y trazabilidad. Traslada allí el
   detalle de deduplicación, cobertura y fallback, y las dos figuras
   auxiliares. Actualiza acrónimos y el registro de IA en
   `anexo_b.tex` y `anexo_c.tex` cuando corresponda, conservando la
   declaración separada del Anexo VII.

### Fórmulas, ilustraciones y fuentes

Reutiliza las fórmulas LaTeX del apartado B de la síntesis. En el cuerpo
elige distancia mínima, una expresión de intersección conjunta y la
combinación de scores. En anexo incluye el máximo muestreado y su cota,
la distinción entre regiones exactas, de búsqueda y exteriores, los seis
factores de masa, la selección por grupo, el denominador común, el
cálculo de cobertura y las condiciones de orden. La cobertura excluye
grupos con estados en conflicto y usa máximos por grupo. Una figura de
área admisible describe factibilidad geométrica. El score combinado
describe una política experimental, con parámetros pendientes.

Carga los fragmentos TikZ mediante `\input` después de `config.tex`,
con ruta relativa a la raíz de compilación. Selecciona las dos macros
principales y las dos de anexo según la síntesis. Cada macro produce
un `tikzpicture`. Colócala en un entorno `figure` con pie, etiqueta y
cita cruzada. En el ejemplo geométrico identifica las zonas azul y gris
como restricciones de parque y plaza y el punto blanco como testigo
ilustrativo. En el ejemplo de ranking indica que se muestran solo los
puestos modificados de la fixture completa. Mantén la paleta actual.

Reutiliza de `bibliografia.bib` las claves `ye2025crosstext`,
`song2026dialogue`, `osm:copyright` y `osm:polygon` al atribuir los
trabajos y datos. Si insertas referencias técnicas, usa la
[documentación oficial de STRtree en Shapely 2.1.2](https://shapely.readthedocs.io/en/2.1.2/strtree.html)
y el [repositorio oficial Qwen3-VL](https://github.com/QwenLM/Qwen3-VL)
para identificar el modelo previsto. Explica el uso futuro de Qwen3-VL-8B
sin atribuirle los resultados de Qwen3-8B textual. Conserva la atribución
ODbL de OpenStreetMap y separa citas bibliográficas de referencias
reproducibles a código y manifiestos propios.

### Criterios de revisión

La relación de escritorio entre código y fórmulas está en el catálogo.
Comprueba que cada prueba, hash y cifra se cita con su alcance. La
presencia de etiquetas es global y no estima cobertura por clase. La
regla E0 es acotada, F5.3 requiere revisión y las sesiones no revisadas
pueden quedar sin señal OSM. El exterior, el contacto, el marco de
cuadrícula y los nodos compartidos tienen los significados del código.
El centro representa la celda y no la ubicación del observador.

Verifica citas, referencias, espacio de figuras y compilación en el
entorno documental autorizado. Entrega cambios y secciones, capturas
solo si son necesarias para verificar el diseño, y una lista de las
validaciones experimentales todavía pendientes. Esta incorporación es
editorial. Las ejecuciones de modelos, los expedientes sellados y la
activación en el MVP quedan fuera del encargo.
