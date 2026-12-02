# D114.3: resultados de validación de calidad Mapillary

## 1. Resultado ejecutivo

D114.3 validó y congeló correctamente las 24 nuevas anotaciones humanas, verificó
la muestra de 74 fotografías y autorizó una campaña máxima de 62 inferencias
nuevas. La ejecución GPU se detuvo por el criterio predeclarado después de tres
ERROR de infraestructura en las primeras tres llamadas.

```text
HUMAN_ANNOTATION_VALID_24_OF_24
HUMAN_ANNOTATION_FROZEN
SAMPLE_VALID_74_OF_74
MODEL_LOADS = 1
NEW_PHYSICAL_INFERENCES = 3_OF_62
NEW_VALID_OUTPUTS = 0
NEW_ERROR = 3
NEW_NOT_EXECUTED = 59
RETRIES = 0
REDESIGN_QUALITY_GATE
NOT_PROMOTED
NOT_FED_TO_D112
```

Los tres ERROR no son decisiones visuales: el contenedor read-only impidió crear
`/root/.triton` antes de generar tokens. Se preservaron diagnósticos terminales y
se aplicó la parada `more_than_2_errors_in_first_5_calls`. No se repitieron las
llamadas ni se ejecutaron las 59 restantes.

## 2. Validación humana

Archivo original, conservado sin modificación:

```text
/tmp/opencode/d1143-human-annotation-delivery-v2/d1143-human-annotation-submitted.json
SHA-256 d9b4cb2bcaaa4920a263b704c8d44f6a2fae7ddf061c87f8e53b75845748727d
```

Resultado:

- 24/24 registros presentes y únicos;
- fixture ID exacto;
- cero campos desconocidos;
- schema válido;
- calidad, defectos, severidad y observabilidad coherentes;
- motivos presentes cuando eran obligatorios;
- 24 imágenes declaradas renderizadas y revisadas;
- cuatro atestaciones de ceguera en `false`;
- `contaminated=false`;
- ninguna etiqueta generada, completada o modificada automáticamente.

Distribución de las 24 nuevas referencias:

| Calidad humana | Conteo |
|---|---:|
| acceptable | 23 |
| limited | 1 |
| reject | 0 |

El caso `limited` registra `UNDEREXPOSED`, severidad `LIMITED`, observabilidad
`PARTIAL` y motivo humano. No se reinterpretó ni se convirtió en otra clase.

## 3. Congelación científica

Commit humano:

```text
/tmp/opencode/d1143-human-annotation-commit-v1/human-annotation-commit.json
```

| Identidad | SHA-256 / valor |
|---|---|
| JSON humano original | `d9b4cb2bcaaa4920a263b704c8d44f6a2fae7ddf061c87f8e53b75845748727d` |
| Commitment canónico | `sha256:cff34406c49505ab264308c521f5dfa06e8fe8776dfb9323aefaa9ce083b7aba` |
| Artefacto commit humano | `c80bc5fe5a2b1a05a61be510dc12d19b92e66c1e4f4ada322636fabe8b89862b` |
| Checksums commit | `9876549661f12736f0553fb3184a7d031740bb12cd0f24c92707318b99214852` |

La congelación enlaza sample, fixture, instrucciones, schema, validator y conjunto
de imágenes. Se produjo antes de la carga GPU y no se montó dentro del contenedor
de inferencia.

## 4. Muestra de 74 fotografías

La muestra permaneció íntegra:

| Grupo | Conteo |
|---|---:|
| D111 con predicción D114.2 reutilizable | 12 |
| D111 pendiente | 38 |
| Cache-only anotada | 24 |
| Total | 74 |

Referencias humanas globales:

| Calidad | Conteo |
|---|---:|
| acceptable | 67 |
| limited | 6 |
| reject | 1 |

Solo hay siete negativas (`limited + reject`), menos que el mínimo predeclarado
de diez para interpretar seguridad como concluyente.

Identidades:

| Artefacto | SHA-256 |
|---|---|
| Sample manifest | `3209300bf67facb570e08c8dbcea6a2667d040b612a7171b7cbc3d65cfa2c3af` |
| Fixture GPU 62 | `28bf763ef2c91dc5f174459fdebe42d2a87796b9e8b00cb09eb1dd7ef83f3f7f` |
| Authorization GPU v2 | `4a86bb77aa47133c720a95afdbf8d4e28514bcf772d0c636d965044a3c7a1e9f` |
| D114.2 run congelado | `cc7ab14fe3c81dd6708a8f8dfbc1196652d77e1e7794c78f452db2f8b140ade4` |
| D114.2 commit congelado | `5e14602646487e5a2e400a88ea2264b4aa9fc35a72b7fc1f8adbe4d6192840ae` |

Las 62 imágenes pendientes estaban disponibles, eran únicas y coincidían con sus
SHA. Las 12 D114.2 se reutilizaron sin inferirlas de nuevo.

## 5. Identidades de ejecución

| Componente | Identidad |
|---|---|
| Modelo | `Qwen/Qwen3-VL-8B-Instruct` |
| Revisión | `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` |
| dtype / atención | BF16 / SDPA |
| Imagen Docker | `qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1` |
| Image ID | `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df` |
| XGrammar | 0.2.1 |
| apache-tvm-ffi | 0.1.9 |
| Preflight SHA | `abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39` |
| Worker SHA | `1463bdf002145d8e621e1db8f03c03930a7856abe8f33edfa0847869bba81eab` |
| Wrapper SHA | `f64bdc672d3be6745b9c2de095c0c7305cb4bae7a8830f2955b9dda5fffb6250` |
| Contrato D114 SHA | `d9a96355a31dcade924f96ca7e603f36b29e9e8a05adf2263b1ec4d0aa3b022d` |
| Schema D114 SHA | `1ab859d04fd229073384e93d4516741fa17b5cdafb407e96554d0f8b8cb508a4` |
| Policy D114 SHA | `c1d6696fcde7203c95e7a18288de5e14535049d7ed1141567655b7e113665167` |

El preflight verificó bindings, adaptador HF, tokenizer, vocabulario, EOS y
985/985 replays. Se usó `--network none`; no hubo descargas, GT, labels humanas,
query, candidato, geometría, ranking, score, relevancia o representatividad.

## 6. Ejecución GPU

### 6.1. Intento previo sin carga

La primera invocación se detuvo antes de importar Torch porque dos artefactos de
lineage no estaban montados dentro del contenedor. Se corrigió el gate sin montar
labels: los hashes permanecieron en la autorización y el worker verificó dentro
del contenedor solo artefactos de inferencia. Resultado: 0 cargas y 0 llamadas.

### 6.2. Campaña consumida

Run:

```text
/tmp/opencode/d1143-quality-gpu-execution-v2/run.json
run_id d1143-run-sha256-b8199c774a0faa56438a8ebbc4828058b368446bc4eaf55617d4e55ec7c0d9b3
SHA-256 7ea9f48c3d78b334c6d3df302fa609c29761ecf7816351a5876ba475ee38dac3
```

Commit:

```text
SHA-256 cc23a6cf744e01091c5fb042e921bf048751c70f1aea64411cd191b6862e6580
```

Resultados físicos:

| Resultado | Conteo |
|---|---:|
| Cargas | 1 |
| Inferencias iniciadas | 3 |
| Outputs válidos | 0 |
| PASS | 0 |
| FAIL | 0 |
| ABSTAIN | 0 |
| ERROR | 3 |
| No ejecutadas | 59 |
| Retries | 0 |

Las tres llamadas fallaron con:

```text
OSError: [Errno 30] Read-only file system: '/root/.triton'
```

Cada vista conserva diagnostic, prediction y commit. No existe observation
normalizada porque no se produjo raw. Los tres casos tienen:

- `output_tokens=0`;
- `raw_output=""`;
- `termination_reason=generation_exception`;
- `error_code=generation_termination_error`;
- decisión host `ERROR`.

La parada tras el tercer ERROR cumplió el criterio `>2 ERROR` en las primeras
cinco. No se hizo retry, reparación, sustitución ni continuación.

## 7. Recursos

| Recurso | Resultado |
|---|---:|
| Carga | 94,53 s |
| Ejecución total | 97,70 s |
| CUDA asignada máxima | 17.846.237.696 B |
| CUDA reservada máxima | 17.894.998.016 B |
| RSS máxima | 18.577.362.944 B |
| Red | 0 B |

Antes de carga había ~76,64 GB RAM disponible, PSI memory cero y un único proceso
GPU D098 con 17.817 MiB. La swap estaba casi llena pero sin presión activa. Tras
la parada, GPU, contenedores y sesión volvieron al mismo estado.

## 8. Evaluación global de 74

Artefacto:

```text
/tmp/opencode/d1143-quality-evaluation-v1/evaluation.json
evaluation_id d1143-evaluation-sha256-88951e202bce18d75994a111270914c27ee6d5984cc1c164472462f1730f74e2
SHA-256 76841a40e851718d721e0cfe78fed2d6b1aeb0a61d4aad6fb43af4bd77619da7
```

Resultados en el denominador completo:

| Outcome | Conteo |
|---|---:|
| PASS reutilizado | 8 |
| FAIL reutilizado | 4 |
| ERROR nuevo | 3 |
| NOT_EXECUTED | 59 |

Cobertura de decisión:

```text
12/74 = 16,2 %
Wilson 95 %: 9,5-26,2 %
```

No se transforman ERROR o NOT_EXECUTED en abstenciones ni decisiones.

### Métricas sobre las 12 decisiones disponibles

| Métrica | Resultado |
|---|---:|
| TP | 8 |
| FP | 0 |
| TN | 1 |
| FN | 3 |
| False-pass count | 0 |
| PASS precision | 8/8 = 100 % |
| False-fail rate | 3/11 = 27,3 % |
| Selective accuracy | 9/12 = 75 % |
| Unsafe-pass rate | 0/1 = 0 %, no concluyente |

Intervalos Wilson descriptivos:

- PASS precision: 67,6-100 %;
- false-fail: 9,7-56,6 %;
- selective accuracy: 46,8-91,1 %;
- unsafe pass: 0-79,3 %.

Estas métricas son exactamente la evidencia D114.2 reutilizada. Los tres ERROR
nuevos no aportan clasificación visual y no alteran la matriz.

## 9. Defectos y desacuerdos

Entre los 12 outputs válidos reutilizados:

| Defecto | Conteo |
|---|---:|
| BLUR | 1 |
| OVEREXPOSED | 2 |
| SEVERE_ARTIFACTS | 3 |

Persisten los tres falsos rechazos D114.2:

1. `df387201...a7fe`: OVEREXPOSED + SEVERE_ARTIFACTS, SEVERE/FULL.
2. `a8ec50c7...d01c`: SEVERE_ARTIFACTS, SEVERE/FULL.
3. `f4cfb673...6761`: OVEREXPOSED + SEVERE_ARTIFACTS, SEVERE/FULL.

D114.3 no produjo nuevas observaciones para comprobar si este patrón se repite.
No se recalibró severidad, no se modificó el mapping y no se ajustaron umbrales.

## 10. Panorámicas 2:1

La muestra contiene 14 vistas con aspect ratio al menos 1,9 y 60 convencionales.

| Grupo | Total | Decisiones | Falsos rechazos en acceptable |
|---|---:|---:|---:|
| Panorámicas 2:1 | 14 | 3 | 3/3 = 100 % |
| Convencionales | 60 | 9 | 0/8 = 0 % |

Wilson descriptivo false-fail:

- panorámicas: 43,9-100 %;
- convencionales: 0-32,4 %.

Las 11 panorámicas adicionales no se ejecutaron. Por ello el resultado no amplía
la evidencia D114.2 ni permite confirmar causalidad por aspect ratio, proyección o
stitching.

## 11. Interpretación

### Calidad contractual

El contrato D114 sigue validado por D114.2, pero la campaña D114.3 produjo 0/3
outputs contractualmente válidos debido a un fallo anterior a la generación. No
es un fallo de JSON, XGrammar, mapping o coherencia de observaciones.

### Discriminación visual

D114.3 no aporta evidencia visual nueva. La única evidencia sigue mostrando:

- detección útil de un caso blur humano `limited`;
- cero falsos pases sobre una sola negativa decidida;
- tres falsos rechazos en once aceptables;
- concentración de falsos rechazos en panorámicas y `SEVERE_ARTIFACTS`.

### Representatividad

La muestra ampliada tiene 74 vistas, pero solo siete negativas humanas y solo 12
decisiones de modelo. No es una validación representativa del quality gate. El
umbral predeclarado de diez negativas no se cumple.

## 12. Limitaciones

- 59/62 nuevas vistas no ejecutadas tras la parada obligatoria;
- 3 ERROR nuevos son infraestructura, no predicciones visuales;
- solo 12 decisiones reutilizadas sostienen las métricas;
- 7 negativas humanas, por debajo del mínimo de 10;
- D111 es development reutilizado;
- un único revisor humano;
- panorámicas adicionales sin inferencia;
- `SEVERE_ARTIFACTS` sigue sin localización o explicación;
- no se evaluaron relevancia, representatividad, selector, pregunta o geografía;
- no se puede estimar efecto sobre disponibilidad de alternativas con 59 outputs
  ausentes.

## 13. Decisión

```text
REDESIGN_QUALITY_GATE
```

Justificación:

1. La campaña ampliada no alcanzó cobertura suficiente: 12/74 decisiones.
2. No hay evidencia nueva sobre falsos pases o rechazos.
3. El false-fail observado sigue en 27,3 % y supera el máximo predeclarado de 15 %.
4. El patrón panorámico 3/3 permanece sin resolver.
5. Solo existen siete negativas humanas, insuficientes para concluir seguridad.
6. La configuración operativa debe permitir los directorios efímeros requeridos
   por Triton sin hacer writable el resto del contenedor, y volver a validarse con
   identidad/autorización nuevas.

`REDESIGN_QUALITY_GATE` no implica modificar retrospectivamente D114. La próxima
propuesta deberá separar el arreglo de infraestructura de cualquier cambio de
prompt/contrato y requerirá una autorización nueva. No se promociona el evaluador,
no se alimenta D112 y no se inicia D115 o D116.

## 14. Integridad final

- D111-D114.2 conservan sus SHA originales;
- anotación humana original intacta;
- D114 y sus predicciones no se modificaron;
- D098 continúa como único proceso GPU;
- contenedores Atlas healthy;
- sesión activa conserva estado `waiting_user` y SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`;
- H38-H61 cerrado;
- DQ-Pilot no ejecutado;
- D112, DialogueVPR y FreeText-v1 no modificados;
- no hubo commit, push, PR, merge o despliegue.
