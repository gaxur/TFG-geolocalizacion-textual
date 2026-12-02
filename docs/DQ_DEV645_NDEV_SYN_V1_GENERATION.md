# DQ-DEV.6.45: generación de NDEV-SYN-V1

## 1. Resultado

```text
NDEV_SYN_V1_PREFREEZE_LOCATIONS_READY_DESCRIPTIONS_BLOCKED
```

Se han seleccionado seis posiciones de cámara Mapillary reales y distintas dentro
de la galería `madrid-50m`. Cada posición conserva WGS84, EPSG:25830, celda que la
contiene, imagen, secuencia, licencia, atribución y SHA-256. No se ejecutaron CT2L,
Qwen3-VL, Qwen textual, CUDA, red ni descargas.

No se han congelado seis consultas. La pasarela de este agente no permite
inspeccionar los píxeles. La revisión humana D111 acredita que las seis vistas
seleccionadas son aceptables, representativas y centradas en entorno estable, pero
no identifica estructuras visuales concretas. Redactar descripciones como si se
hubiesen observado fachadas, cruces, plazas o escaleras inventaría evidencia. El
encargo exige generar solo casos suficientemente fundamentados, por lo que el
resultado válido actual es `0/6` consultas y `6/6` ubicaciones preseleccionadas.

## 2. Separación respecto de NDEV humana

`NDEV-SYN-V1` se clasifica como `synthetic_development`. No sustituye la cohorte
humana independiente de DQ-DEV.6.44, no reutiliza H11-H37 como consultas, no abre
H38-H61 y no usa I01-I20. Las imágenes proceden del pool development ya revisado,
pero los nuevos IDs y descripciones futuras pertenecen exclusivamente a este
experimento sintético.

## 3. Selección predefinida

Antes de CT2L se aplicaron estos criterios:

- cámara dentro de una celda `madrid-50m`;
- bytes cacheados y hash verificable;
- licencia y atribución Mapillary conservadas;
- decisión final D111 `accept`;
- relevancia D111 `relevant_stable_environment`;
- representatividad D111 `representative`;
- seis imágenes, secuencias y celdas distintas;
- distancia mínima entre posiciones de observador de 30 m;
- cero rankings, scores, métricas o outputs DialogueVPR durante selección.

La distancia mínima efectiva entre las seis posiciones es aproximadamente 41,9 m.
La diversidad visual concreta permanece pendiente de anotación semántica y no se
deduce de OSM ni de la mera separación geográfica.

## 4. Ground truth exploratorio

El GT usa la coordenada `computed_geometry` de cada cámara, no el centro de una
celda. Se interpreta como posición aproximada del observador sintético. Mapillary
no aporta precisión reportada para estos registros, por lo que la incertidumbre se
marca como desconocida y no se afirma precisión métrica.

| Consulta | Ubicación | Imagen | Cámara | WGS84 | EPSG:25830 |
|---|---|---|---|---|---|
| NDEV-SYN-001 | MAPILLARY-504507914030487 | 504507914030487 | perspective | 40.412429742292, -3.7027773385822 | 440373.362397, 4473771.595039 |
| NDEV-SYN-002 | MAPILLARY-818763389802643 | 818763389802643 | perspective | 40.413640009279, -3.7033024764259 | 440329.876185, 4473906.288530 |
| NDEV-SYN-003 | MAPILLARY-598232298234908 | 598232298234908 | perspective | 40.413774678560, -3.7037645255419 | 440290.793384, 4473921.548838 |
| NDEV-SYN-004 | MAPILLARY-284824823192165 | 284824823192165 | perspective | 40.415631491448, -3.7077101619924 | 439957.683173, 4474130.327604 |
| NDEV-SYN-005 | MAPILLARY-633353605560805 | 633353605560805 | perspective | 40.416216032081, -3.7031404456113 | 440345.898538, 4474192.116511 |
| NDEV-SYN-006 | MAPILLARY-312040927026540 | 312040927026540 | equirectangular | 40.419388294373, -3.6999535949262 | 440619.060770, 4474542.089891 |

Las coordenadas y las identidades correctas solo aparecen en
`config/ndev_syn_v1_evaluation.private.pending.json`.

## 5. Ausencia de fugas

`config/ndev_syn_v1_inference.pending.json` no contiene GT, coordenadas, IDs de
imagen, ubicación correcta, celda correcta, distancias ni métricas. Hasta que las
descripciones se anoten y congelen, sus valores son `null` y el ranking permanece
ausente.

El manifest privado de evaluación contiene GT, procedencia, incertidumbre,
evidencia y hashes. Debe permanecer inaccesible para CT2L, V9b, respuestas,
reinterpretación y reranking. La referencia solo se abre después de congelar las
salidas que vayan a evaluarse.

## 6. Gate de descripciones

Para cada imagen seleccionada falta una anotación humana que enumere únicamente
rasgos visibles y permanentes, con enlaces claim-imagen. Esa anotación debe:

1. excluir vehículos, peatones, sombras, meteorología e iluminación;
2. no copiar nombres internos, coordenadas, IDs, rankings o Mapillary;
3. separar lo visible de la asociación OSM;
4. evitar relaciones egocéntricas si la perspectiva no las sustenta;
5. redactar una descripción natural y no exhaustiva;
6. aprobarse antes de consultar CT2L o V9b.

OSM puede confirmar que una geometría existe, pero no prueba que sea visible. D111
puede confirmar representatividad, pero no aporta semántica suficiente para
inventar la descripción. Por eso el freeze falla de forma cerrada.

## 7. CT2L y V9b

Las solicitudes están preparadas, no autorizadas:

| Gate | Propuesta futura | Presupuesto efectivo |
|---|---|---|
| CT2L | 1 carga, 6 retrievals, 253 candidatos, `exhaustive_cosine`, `es_original`, cero retries/fallback/batching | 0 cargas, 0 calls |
| V9b | 1 carga Qwen3-VL-8B, hasta 6 inferencias, 512 tokens, cero retries/fallback/batching | 0 cargas, 0 inferencias |

Después del freeze textual se debe solicitar autorización CT2L explícita. Solo
después de seis rankings completos se auditarán Top-10, Top-20 y, cuando proceda,
Top-50, se congelarán imágenes por candidato y se materializarán packages Worker
V12. No se activa V9b por defecto.

## 8. Comparación futura

`config/ndev_syn_v1_comparison_and_evaluation_plan.json` fija entradas pareadas
para DialogueVPR y un futuro DQ-Pilot: misma descripción, E0, galería, GT sellado,
presupuesto, reinterpretación y métricas. Los roots de resultados son distintos y
ningún brazo puede leer las salidas del otro. DQ-Pilot no se implementa aquí.

Tras congelar inferencias podrán calcularse Recall@1/5/10, GeoRecall@K a 100 m,
distancia Top-1, cambios de ranking, mejoras y degradaciones, latencia, coste,
número de preguntas y calidad/utilidad. Ninguna métrica puede retroalimentar la
generación o selección. El resultado será exploratorio, no confirmatorio.

## 9. Artefactos

- `config/ndev_syn_v1_generation_protocol.json`;
- `config/ndev_syn_v1_inference.pending.json`;
- `config/ndev_syn_v1_evaluation.private.pending.json`;
- `config/ndev_syn_v1_ct2l_authorization.request.json`;
- `config/ndev_syn_v1_v9b_pilot.request.json`;
- `config/ndev_syn_v1_comparison_and_evaluation_plan.json`;
- `scripts/validate_dq_dev645_ndev_syn_v1.py`;
- `tests/test_dq_dev645_ndev_syn_v1.py`.

## 10. Siguiente paso

Completar una revisión semántica humana de las seis imágenes seleccionadas y
vincular cada frase propuesta con píxeles concretos. Después se podrán generar y
congelar las seis descripciones, recalcular hashes y solicitar CT2L. No ejecutar
automáticamente ese paso ni ninguna GPU.
