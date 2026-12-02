# D109: protocolo comparativo congelable de questioners visuales

## 1. Estado y alcance

D109 prepara un piloto development pareado de calidad de preguntas. No ejecuta
modelos, no usa GPU, no descarga DQ-Pilot y no modifica D098, D103/FreeText-v1,
la sesión activa, el reranker o H38-H61.

El diseño congela:

- baseline V0: D106.1;
- variante primaria V1: prompt dirigido al entorno del usuario;
- V2-V5: reservadas, fuera del piloto;
- ocho paneles development H26-H37 ya reutilizados para desarrollo;
- una inferencia V0 y una V1 por panel, sin retries;
- revisión ciega con dos revisores y adjudicación de desacuerdos;
- métricas de pregunta separadas de cualquier evaluación geográfica.

Artefactos:

- policy: `config/dialogue_visual_questioner_pilot_d109_v1.json`;
- constructor/validador: `research/dialogue_visual_pilot_d109.py`;
- materializador CPU: `scripts/prepare_d109_questioner_pilot.py`;
- schema de paquete: `schemas/dialogue_visual_questioner_pilot_package_d109.schema.json`;
- schema de revisión: `schemas/dialogue_visual_blind_review_d109.schema.json`;
- plantilla: `config/dialogue_visual_blind_review_d109.template.json`;
- paquete local: `/tmp/opencode/d109-questioner-pilot-v1/package.json`.

Estado terminal de este incremento:

```text
prepared_awaiting_authorization_and_outputs
```

No es una autorización de inferencia.

## 2. V0 y V1

### 2.1. Baseline V0

V0 reproduce el prompt D106.1 `visual-question-uncertainty-host-v1`. Conserva:

- ASK compacto `a/q/c/i` y STOP `a/r`;
- pregunta visual libre;
- respuesta libre;
- cuatro slots y cuatro fotografías;
- cláusula host «Si no lo sabes o no puedes comprobarlo, indícalo.»;
- XGrammar, BF16, SDPA, generación determinista y 96 tokens máximos;
- cero retries.

Identidad histórica del prompt D106.1:
`45b638b9c47213a37a54e850976c518942de4ddef0bc35fd6a2e1f4768064799`.
Cada panel conserva además el hash del prompt V0 materializado con su contexto.

### 2.2. Variante primaria V1

V1 cambia solo las instrucciones. No cambia modelo, bytes, orden visual, schema,
decoder, parámetros, cláusula host o panel.

La instrucción congelada exige:

- preguntar a una persona situada en el lugar;
- permitir respuesta libre;
- tratar Mapillary como evidencia aproximada de cámaras proxy;
- no interpretar no-visibilidad como ausencia;
- priorizar la diferencia comprobable que mejor separe dos slots;
- evitar presuposiciones injustificadas;
- usar relaciones espaciales solo si son comprobables in situ;
- no mencionar imágenes, fotos, cámaras, encuadres, paneles, candidatos o IDs;
- emitir STOP ante presencia unilateral, ausencia no verificable, relaciones de
  encuadre, cobertura insuficiente o falta de pregunta segura.

No contiene ejemplos de preguntas ni familias prefijadas. Qwen3-VL mantiene la
decisión libre de ASK/STOP, el rasgo y la redacción.

Version: `visual-question-user-environment-v1`. Los hashes materializados están
en cada panel del paquete.

### 2.3. Variantes reservadas

V2, V3, V4 y V5 no pueden incorporarse al piloto D109. Mezclar contraste
estructurado, asociación estricta, selección por pares o multivista impediría
atribuir el efecto a V1.

## 3. Selección development

### 3.1. Fuentes congeladas

| Fuente | SHA-256 |
|---|---|
| Cohorte development H26-H37 v3 | `1b794c213809040db95da39813e2debb2ca366048b0d0f7efc608a95ce4fc854` |
| Rankings con baseline CT2L Top-100 | `cc65ca817381f2c1be402f6af2e35cd3d54a5e7cfd546c1e99700611e65e7c45` |
| Catálogo 50 m | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` |
| Inventario Mapillary buffer 100 m | `366e5d93a27348b168fbe8983d1d4eb2ff1c7bdfbe39a0dc463cbe782dabf626` |

Se usa `baseline_results`, no rankings visuales/OSM posteriores. El archivo
contenedor procede de un experimento anterior, pero D109 solo extrae el baseline
CT2L congelado y verifica que su protocolo declara `ground_truth_used=false`.

### 3.2. Cohorte

Se incluyen las ocho consultas presentes en el cohort development v3:

```text
H26, H27, H28, H29, H31, H33, H36, H37
```

No se eligieron por rendimiento de V1, que no existe todavía. H30, H32, H34 y
H35 no forman parte de esa cohorte textual congelada. No se sustituyó ningún caso
por contenido visual o resultado.

Las imágenes `reference_image` del cohort se ignoran. No participan en panel,
prompt, selección o revisión de candidatos.

### 3.3. Regla de panel

Se conserva D106.1:

1. reserva Top-20 del baseline CT2L;
2. Top-3 protegido;
3. cuarto candidato por farthest-first geográfico;
4. máximo 100 m desde la superficie de celda;
5. una imagen cached por candidato;
6. prioridad por clase geométrica, ambigüedad, distancia, calidad, píxeles e ID;
7. sin píxeles, GT, referencias, métricas u outputs VLM en la selección.

Los ocho casos obtuvieron 4/4 candidatos e imágenes. Este resultado expresa
cobertura geométrica, no suficiencia visual.

## 4. Inventario congelado

Paquete:

```text
d109-package-sha256-6b7f5265076c1142c98ea42bcffcd25a3b338f0d2b32183901f0ffb0ce967530
```

SHA-256 del archivo serializado:

```text
31c0b027a9cb0d9eb230daaf74a41890d2c200e930b8d7eb59044de86f3de54f
```

### 4.1. Paneles y ranks

| Consulta | Ranks | Panel ID abreviado |
|---|---|---|
| H26 | 1, 2, 3, 4 | `14d3b164...caa3b` |
| H27 | 1, 2, 3, 12 | `0691ee22...7b318` |
| H28 | 1, 2, 3, 11 | `5a23ef87...924a1` |
| H29 | 1, 2, 3, 16 | `0342277b...45bad` |
| H31 | 1, 2, 3, 15 | `07e89ea1...07bc3` |
| H33 | 1, 2, 3, 17 | `fdb8c122...715c0` |
| H36 | 1, 2, 3, 5 | `86b1c41b...a3422` |
| H37 | 1, 2, 3, 13 | `35aa0925...b58ac` |

### 4.2. Fotografías

El paquete registra por cada uno de los 32 slots:

- ID y SHA-256;
- bytes y resolución descargada;
- licencia y atribución;
- secuencia y captura, si existen;
- tipo de cámara y `quality_score` del proveedor;
- clase, ambigüedad, orientación, distancia al centro y superficie;
- limitaciones geométricas;
- asociación exacta slot-imagen.

Resumen:

| Propiedad | Resultado |
|---|---:|
| Slots de imagen | 32 |
| Imágenes únicas | 18 |
| Cámara dentro de celda | 19 |
| Exterior compatible | 11 |
| Asociación espacialmente ambigua | 2 |
| Distancia superficial máxima | 67,162 m |
| Distancia superficial media | 15,122 m |
| `quality_score` conocido | 32/32 |
| Rango de `quality_score` | 0,195-0,892 |

La reutilización de 18 imágenes en 32 slots/casos se conserva y se informará como
dependencia. No se deduplican casos retrospectivamente.

La calidad visual y diversidad semántica figuran
`metadata_only_not_human_reviewed` y `not_measured_without_pixel_review`. El
`quality_score` del proveedor no sustituye la revisión humana.

## 5. Inferencia futura

Si se autoriza separadamente:

- una carga física de Qwen3-VL-8B;
- 16 llamadas secuenciales: 8 V0 y 8 V1;
- orden de ejecución intercalado y predeclarado mediante ledger privado;
- mismos bytes y orden visual para ambos brazos;
- `do_sample=false`, BF16, SDPA, 96 tokens;
- cero retries y cero sustituciones;
- persistencia de raw, response, diagnóstico, telemetría y commit;
- un fallo técnico permanece en el denominador.

El orden exacto y la asignación ciega se generarán después de autorizar y antes de
inferir mediante secreto aleatorio comprometido por SHA-256. No se publica una
asignación ficticia en D109.

## 6. Revisión ciega

### 6.1. Preparación

Tras disponer de los 16 outputs:

1. clasificarlos como `ask`, `model_stop` o `technical_fallback` desde su
   provenance, no desde el texto visible;
2. crear aliases públicos opacos por caso;
3. ocultar V0/V1, prompts, ranks, scores, IDs reales, coordenadas y GT;
4. copiar las mismas imágenes para ambos brazos;
5. comprometer por hash el ledger privado de asignación;
6. asignar dos revisores independientes;
7. variar orden de casos y brazos por revisor;
8. revelar el mapping solo después de congelar reviews.

### 6.2. Flujo humano

Cada brazo se evalúa por separado antes de mostrar la comparación pareada:

- grounding visual por imagen;
- suficiencia;
- discriminación y su base;
- respondibilidad in situ;
- seguridad de presuposición;
- naturalidad y claridad;
- referencias al medio o sistema interno;
- adecuación de ASK/STOP;
- utilidad prospectiva para distinguir candidatos;
- decisión y justificación libre.

Después se registra preferencia A/B, empate, ambos inaceptables o irresuelto.
Un brazo «mejor» puede seguir siendo rechazado.

Los desacuerdos entre revisores pasan a adjudicación. Cada revisor permanece
ciego al otro hasta congelar su formulario.

### 6.3. ASK, STOP y fallback

- `ask`: recibe evaluación semántica completa.
- `model_stop`: se evalúa si existía una pregunta segura disponible.
- `technical_fallback`: cuenta como fallo técnico, no como abstención; no recibe
  puntuaciones semánticas inventadas y no se reintenta selectivamente.

D107 puede clasificar referencias, pero el texto evaluado no se transforma. Así
se evita ocultar un defecto de V0 o V1.

## 7. Métricas

Denominadores predeclarados:

| Métrica | Denominador |
|---|---|
| ASK formal válido | 16 outputs planificados |
| STOP del modelo | 16 outputs planificados |
| Fallback técnico | 16 outputs planificados |
| ACCEPT/TRANSFORM/REJECT | ASK comprometidos |
| Grounding verificable | Outputs semánticamente evaluables |
| Pregunta discriminativa | ASK evaluables |
| Respondibilidad in situ | ASK evaluables |
| Presuposición insegura | ASK evaluables |
| STOP apropiado | STOP evaluables |
| Preferencia pareada | Pares semánticamente evaluables; los excluidos siguen en el total técnico |

También se informan por brazo:

- carga, generación y total;
- tokens de texto, visuales y salida;
- pico CUDA asignado/reservado;
- RAM disponible;
- acuerdo entre revisores y tasa de adjudicación.

Una tasa ASK alta no es éxito. Se reporta junto con rechazos, presuposiciones,
respondibilidad y STOP apropiado.

## 8. Criterios exploratorios de aceptación

Con ocho paneles no se reivindica significación o generalización. V1 solo puede
pasar a un experimento posterior si, tras adjudicación:

1. no tiene más fallos técnicos que V0;
2. no presenta referencias internas críticas o fuga de IDs;
3. no aumenta el número de ASK con presuposición insegura o no respondibles;
4. no reduce el número de STOP apropiados;
5. obtiene al menos el mismo número de outputs `acceptable` que V0;
6. muestra saldo de preferencia pareada V1-V0 de al menos +2 casos;
7. todas las limitaciones y ambos resultados negativos permanecen informados.

Cumplir estos criterios permitiría proponer otro piloto, no integrar FreeText-v1.
Si V1 falla, se conserva el resultado y se detiene; no se activa automáticamente
V2-V5.

## 9. Condiciones de parada

El piloto futuro se detendrá sin retry ante:

- fallo de gate de GPU, RAM, PSI o procesos;
- identidad divergente de modelo, policy, worker, paquete o imagen;
- acceso a red, GT, referencias o H38-H61;
- output-root existente o commit inconsistente;
- corrupción/hash mismatch;
- primer error que indique fallo sistémico del protocolo compartido;
- modificación de D098, sesión activa o runtime.

Un output inválido aislado se registra como fallback y el protocolo deberá decidir
antes de autorizar si continúa con los demás casos. La regla propuesta es
continuar solo si el aislamiento y la integridad permanecen demostrados; nunca
repetir ese output.

## 10. Presupuesto

### 10.1. Qwen3-VL V0/V1

Medición histórica D106.1, no estimación nueva:

- carga: 90,79 s;
- generación: 6,37 s para 39 tokens;
- total inicial: 98,12 s;
- pico CUDA: 18,53 GB asignados y 18,68 GB reservados;
- entrada de cuatro imágenes: 2.816 tokens visuales.

Presupuesto D109:

- una carga;
- 16 inferencias;
- mínimo lineal usando D106.1: aproximadamente 193 s para carga más generación;
- reserva operativa prudente: 4-6 minutos, excluyendo preflight, persistencia y
  descarga inexistente;
- V1 tiene más tokens textuales y su latencia real no se conoce.

No se reserva VRAM adicional por coexistencia con DQ-Pilot: no se ejecutarán
juntos.

### 10.2. Revisión humana

- 16 outputs x 2 revisores = 32 revisiones absolutas;
- 8 pares x 2 revisores = 16 comparaciones pareadas;
- estimación inicial: 6-10 minutos por caso y revisor;
- total: 96-160 minutos de revisión, más adjudicación;
- el tiempo real debe registrarse, no asumirse como resultado.

## 11. Viabilidad de DQ-Pilot

### 11.1. Disponibilidad y licencias

- checkpoint: `graysonggg/dlgpr`, revisión
  `cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`;
- arquitectura: `Qwen2_5_VLForConditionalGeneration`;
- 8.292.166.656 parámetros BF16, aproximadamente 16,6 GB almacenados;
- licencia declarada del checkpoint: Apache-2.0;
- repositorio DlgPR: MIT;
- dataset DQ-Cities: CC BY-NC 4.0;
- GSV-Cities no se redistribuye en el release y requiere revisión separada.

Disponibilidad pública no equivale a autorización de descarga o integración. No
se descargó ningún artefacto en D109.

### 11.2. Dependencias y recursos

El stack oficial fija Python 3.11, PyTorch 2.8, Transformers 4.55.2, SGLang,
vLLM, FlashAttention, LongCLIP y otras dependencias. La reproducción completa
requiere:

- DQ-Pilot;
- Qwen2.5-3B answerer;
- checkpoint CMPL;
- LongCLIP-B;
- imágenes GSV-Cities;
- captions DQ-Cities y metadata filtrada.

El launcher usa dos GPUs: questioner en una y answerer más CMPL en otra. El paper
informa dos A100, pero no permite derivar VRAM mínima exacta.

### 11.3. Entrada y salida

DQ-Pilot recibe cuatro imágenes Top-4 de CMPL y un historial textual. Produce
`<think>` y `<question>`, ejecuta cinco rondas fijas y no tiene STOP adaptativo.
Sus cuatro candidatos son imágenes y pueden compartir lugar.

Mapillary es técnicamente una entrada RGB posible, pero no existe evidencia de
compatibilidad semántica o zero-shot. DQ-Pilot fue ajustado sobre GSV-Cities y
distribuciones CMPL; CT2L y las celdas de Madrid cambian dominio, identidad y
selección.

### 11.4. VisualQuestionerPort

Un adaptador podría:

- serializar cuatro imágenes Mapillary y el historial;
- extraer `<question>`;
- validar pregunta libre y referencias inseguras;
- materializar ASK en `VisualQuestionerPort`.

No puede inventar STOP nativo. Las opciones serían:

- declarar `native_stop=false` y rechazar/fallar cuando no haya pregunta;
- crear un prompt DQ-Pilot adaptado con STOP como brazo experimental distinto;
- añadir un gate host independiente, que ya no mediría el comportamiento oficial
  puro.

Ninguna opción está aprobada. Las cinco rondas oficiales tampoco sustituyen el
máximo de tres de FreeText-v1.

### 11.5. Comparaciones separadas

**A. Madrid común.** Qwen3-VL y DQ-Pilot reciben exactamente los mismos paneles
Mapillary, historial e idioma. Mide transferencia de questioner, no reproducción
oficial. Requiere otra policy y autorización.

**B. Benchmark oficial.** DQ-Cities + CMPL + answerer + cinco rondas. Mide
reproducibilidad del release y no evidencia mejora en Madrid o FreeText-v1.

DQ-Pilot está entrenado para la tarea y Qwen3-VL es generalista y más reciente.
La comparación debe etiquetarse así; no es una ablación con backbone idéntico.

### 11.6. Conclusión de viabilidad

La adaptación al puerto es técnicamente plausible, pero la comparabilidad
científica y el coste operativo permanecen abiertos. DQ-Pilot no se incorpora al
piloto V0/V1. El siguiente paso, si se desea, sería solo una autorización de
descarga/preflight independiente, posterior al piloto Qwen y a revisión de
licencias/almacenamiento.

## 12. Solicitud de autorización independiente

D109 deja preparada, pero **no concede**, una futura solicitud con este alcance
máximo:

```text
Modelo: Qwen/Qwen3-VL-8B-Instruct, revisión 0c351dd0...
Paneles: 8, package d109-package-sha256-6b7f5265...
Brazos: V0 D106.1 y V1 únicamente
Carga física máxima: 1
Inferencias máximas: 16
Retries: 0
Red/descargas/GT/referencias/H38-H61: prohibidos
Persistencia: raw, response, diagnostic, telemetry y commit por output
Resultado: siempre pendiente de doble revisión humana ciega
Integración/despliegue/reranking/OSM: prohibidos
```

Antes de aprobarla deben verificarse de nuevo hashes, perfil/worker de ejecución,
ledger de orden, espacio de salida vacío, GPU, RAM, PSI, procesos, D098 y sesión.
