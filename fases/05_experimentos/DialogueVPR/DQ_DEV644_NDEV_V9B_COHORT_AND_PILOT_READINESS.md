# DQ-DEV.6.44: preparación de cohorte NDEV y piloto V9b

**Recuperación de plantillas del 16 de diciembre.** Se cotejaron tres árboles de fuentes de desarrollo. [Requisitos de cohorte](Archivo/ndev_v9b_cohort_requirements.json), [solicitud sin aprobar](Archivo/ndev_v9b_ct2l_ranking_authorization.request.json) y [protocolo perceptual](Archivo/ndev_v9b_perceptual_review_protocol.json) quedan juntos en el archivo. Las [pruebas](Archivo/tests/test_dq_dev644_ndev_readiness.py) exigen cero casos, ninguna aprobación, ninguna consulta y presupuesto efectivo cero. Los documentos no permiten ejecutar modelos.

## 1. Decisión

```text
NDEV_V9B_PILOT_BLOCKED_NO_ELIGIBLE_INDEPENDENT_COHORT
```

La implementación V9b está preparada para materializar packages, pero no existe
actualmente una cohorte legítima de seis casos NDEV. No se fabricaron descripciones,
no se renombraron consultas históricas y no se ejecutaron Qwen3-VL, Qwen textual,
CT2L, CUDA o GPU.

## 2. Auditoría de material existente

### H30, H32, H34 y H35

Son descripciones humanas congeladas, pero no son material nuevo:

- participaron en H26-H37 calibration y análisis visual/OSM;
- sus outputs y pistas se usaron en desarrollo;
- solo conservan Top-50/Top-K, no ranking CT2L completo de 253;
- la revisión humana de solapamiento/candidatos permanece pendiente.

Asignarles IDs NDEV ocultaría contaminación development y no crea independencia.

### H11-H25

Tienen procedencia humana, pero ya fueron evaluadas y solo conservan Top-10 en los
artefactos disponibles. No tienen reserva exhaustiva de 253 ni evidencia visual
independiente preparada para V9b.

### H26-H37

Existen rankings completos para varios casos, pero todos son development histórico
y ya informaron políticas visuales. Se excluyen del piloto NDEV.

### I01-I20

Es material reservado para evaluación independiente. Actualmente tiene 20
referencias técnicas, cero observaciones elegibles, anotación/revisión incompleta y
ningún ranking. Reutilizarlo para calibrar V9b contaminaría la evaluación prevista.

### H38-H61

Permanece `sealed_unopened`; no se inspeccionó contenido.

## 3. Cohorte NDEV requerida

`fases/05_experimentos/DialogueVPR/Archivo/ndev_v9b_cohort_requirements.json` exige seis casos `NDEV-001` a
`NDEV-006`, cada uno con:

- descripción humana literal creada antes de ver outputs;
- procedencia y revisión humana;
- ranking `madrid-50m` exhaustivo de 253 con `es_original`;
- scores completos y SHA-256;
- cero GT/referencia durante ranking;
- mínimo dos y preferiblemente cuatro candidatos con evidencia Mapillary aceptada;
- una imagen inicial por candidato, secuencias distintas, licencia y atribución;
- asociaciones F3, sin presentarlas como visibilidad.

La diversidad deseada cubre geometría recta/curva, tipos de intersección, plazas,
fachadas, desniveles/escaleras y estructuras permanentes. Son objetivos de muestreo,
no diferencias que deban fabricarse.

## 4. Rankings CT2L

No existe ranking elegible NDEV. Nuevos rankings requieren autorización separada.
La solicitud pendiente:

```text
fases/05_experimentos/DialogueVPR/Archivo/ndev_v9b_ct2l_ranking_authorization.request.json
approved false
gpu_authorized false
effective model loads 0
effective CT2L calls 0
```

Presupuesto futuro solicitado, no autorizado:

```text
1 carga CT2L
6 calls, una por NDEV
madrid-50m
es_original
253 candidatos
0 retries/fallback/batching
0 Qwen textual/VLM
```

## 5. Fotografías y cobertura

La caché existente contiene bytes Mapillary con hashes y atribución, y F3 cubre el
catálogo, pero no pueden asociarse a casos NDEV inexistentes sin un ranking previo.

Para cada ranking futuro se aplicará antes de generar preguntas:

1. inventario sobre Top-10/20/50;
2. selección adaptativa determinista;
3. una vista por candidato;
4. integridad SHA y secuencia distinta;
5. revisión humana pre-pregunta de calidad/representatividad;
6. registro de cobertura y faltantes;
7. conservación de todos los candidatos sin imagen en la reserva CT2L.

No se autorizaron descargas nuevas. Si la caché actual no cubre dos candidatos,
debe proponerse una adquisición separada antes de descargar.

## 6. Packages V9b

No se materializaron packages reales porque faltan descripciones/rankings elegibles.
El comando preparado por caso es:

```bash
python -m fases.05_experimentos.DialogueVPR.scripts.prepare_dq_dev643_v9b_pilot \
  --query-id NDEV-001 \
  --description "<DESCRIPCIÓN HUMANA LITERAL APROBADA>" \
  --ranking <cohort>/NDEV-001/ranking.json \
  --accepted-evidence <cohort>/NDEV-001/accepted-evidence.json \
  --f3-features <cohort>/NDEV-001/f3-features.json \
  --cache-root <MAPILLARY_CACHE_ROOT> \
  --output-root <pilot>/NDEV-001
```

El script rechaza H-series, valida 253 candidatos y crea profile/request/schema,
selection audit y autorización pending de presupuesto efectivo cero. No carga el
modelo ni crea output de worker.

## 7. Piloto Qwen3-VL futuro

Tras congelar los seis packages, el presupuesto propuesto sigue siendo:

```text
Qwen3-VL-8B BF16/SDPA
1 carga total si el runtime residente se aprueba
6 inferencias físicas máximas
1 call por consulta
512 tokens por call
0 retries
0 fallback
0 batching
0 respuestas automáticas
0 E1
```

No existe todavía supervisor de campaña V9b ni autorización. Solo deben añadirse
después de disponer de cohorte y packages congelados, no antes.

## 8. Revisión perceptual

`fases/05_experimentos/DialogueVPR/Archivo/ndev_v9b_perceptual_review_protocol.json` define dos revisores ciegos y
adjudicación ante desacuerdo. Por pregunta se revisará:

1. respuesta directa por la persona;
2. grounding en los píxeles;
3. permanencia del rasgo;
4. novedad;
5. discriminación entre candidatos;
6. seguridad de perspectiva;
7. respuesta neutral;
8. naturalidad.

Se separan ASK generado, contractual, perceptualmente aprobado y potencialmente
discriminativo. La mejora geográfica solo podrá estudiarse después con respuesta
humana real y E1, nunca a partir de este piloto de preguntas.

## 9. Siguiente experimento iterativo

Para preguntas aprobadas:

```text
ranking E0 congelado
→ pregunta V9b literal
→ respuesta humana literal
→ Qwen textual autorizado
→ CT2L E1 autorizado
→ rankings/scores E0 y E1 congelados
→ siguiente pregunta o parada
→ apertura posterior de referencia solo para evaluación
```

Esa fase requiere autorizaciones distintas para Qwen textual y CT2L. No se
ejecutará automáticamente.

## 10. Bloqueos y autorización solicitada

Para avanzar se necesita primero aportar o autorizar seis observaciones humanas
nuevas con procedencia. Después se solicita autorización concreta para una carga
CT2L y seis rankings exhaustivos. Solo después se puede evaluar cobertura visual,
congelar packages y solicitar el piloto VLM.

Estado actual:

```text
NDEV elegibles 0/6
rankings elegibles 0/6
packages V9b 0/6
GPU calls 0
model loads 0
H38-H61 sealed
```
