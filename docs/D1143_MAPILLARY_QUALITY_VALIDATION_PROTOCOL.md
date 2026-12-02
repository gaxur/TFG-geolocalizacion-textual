# D114.3: protocolo ampliado de validación de calidad Mapillary

## 1. Estado y alcance

D114.3 prepara, exclusivamente en CPU y sin inferencia, la validación ampliada
del quality gate técnico D114. No cambia el contrato, el prompt, el mapping host,
las predicciones D114.2 ni las anotaciones D111.

```text
SAMPLE_IMAGES_FROZEN
BLIND_ANNOTATION_PACKAGE_READY
HUMAN_ANNOTATION_PENDING
GPU_NOT_AUTHORIZED
D112_NOT_MODIFIED
```

La muestra congelada contiene 74 fotografías Mapillary reales: las 50 vistas
D111 y 24 vistas adicionales ya presentes en caché. Las 12 predicciones D114.2
se reutilizarán; quedan como máximo 62 inferencias físicas nuevas. No se incluyen
imágenes sintéticas.

Artefacto principal local:

```text
/tmp/opencode/d1143-mapillary-quality-validation-v1/sample-manifest.json
SHA-256 3209300bf67facb570e08c8dbcea6a2667d040b612a7171b7cbc3d65cfa2c3af
sample_id d1143-sample-sha256-fb12667af9082fac0f3f7c8223617cf6e72221e22df22c3b3e5594fca9245728
```

Esta preparación no autoriza GPU. El request futuro permanece bloqueado en
`config/d1143_quality_validation_gpu.request.json`.

## 2. Auditoría de D114.2

### 2.1. Hechos congelados

D114.2 produjo 12/12 outputs contractualmente válidos: 8 PASS y 4 FAIL, sin
ABSTAIN, ERROR o retry. Frente a D111 había 11 vistas `acceptable` y una
`limited`: TP=8, FP=0, TN=1 y FN=3 bajo la reducción binaria usada entonces.

Los tres falsos rechazos fueron:

| Imagen | Humano | Observación Qwen | Formato | Bright global | Edge variance |
|---|---|---|---|---:|---:|
| `466055857982026` | acceptable | OVEREXPOSED, SEVERE_ARTIFACTS; SEVERE/FULL | 1024×512 panorámica | 0,16 % | 1.944,31 |
| `472175683900469` | acceptable | SEVERE_ARTIFACTS; SEVERE/FULL | 1024×512 panorámica | 0,38 % | 2.271,36 |
| `1821224658046069` | acceptable | OVEREXPOSED, SEVERE_ARTIFACTS; SEVERE/FULL | 1024×512 panorámica | 0,18 % | 1.684,66 |

Las tres vistas 1024×512/omnidireccionales seleccionadas en D114.2 fueron
precisamente los tres falsos rechazos. Las nueve vistas 1024×768 coincidieron en
dirección binaria con la referencia humana. Es una asociación diagnóstica en una
muestra pequeña, no una relación causal demostrada.

### 2.2. Interpretación de los desacuerdos

**Sobrestimación de severidad.** Es la explicación mejor respaldada. Los cuatro
FAIL usaron `SEVERE`; incluso el caso humano `limited`, descrito como «un poco
blur», fue elevado a BLUR severo. D114.2 no usó `LIMITED` ni produjo ABSTAIN,
aunque el contrato permite ese estado intermedio.

**Ambigüedad de los defectos.** `SEVERE_ARTIFACTS` no identifica tipo ni región.
Puede confundir stitching, distorsión de proyección, compresión o corrupción. El
output estructurado no permite decidir cuál observó el modelo. No se amplía ahora
el contrato porque eso invalidaría la comparación prospectiva.

**Sobreexposición.** Las fracciones globales brillantes de 0,16 % y 0,18 % no
respaldan sobreexposición generalizada; además, Qwen pasó vistas con 11,69 % y
11,83 %. Las métricas globales no excluyen un área local quemada, por lo que el
hallazgo contradice severidad global, pero no prueba ausencia total del defecto.

**Limitación visual o de preprocesamiento.** La coincidencia con 2:1 panorámico
sugiere sensibilidad a la proyección, al stitching, al aspect ratio o al resize
del processor. Es una hipótesis predeclarada. D114.3 medirá por separado las
siete panorámicas D111 aún no inferidas y cuatro panorámicas cache-only nuevas.

No se modifica ninguna predicción ni se recalibra el mapping con estos casos.

## 3. Inventario disponible

### 3.1. D111

Las 50 fotografías D111 tienen etiquetas humanas congeladas:

| Calidad humana | Total D111 | Ya inferidas D114.2 | Pendientes |
|---|---:|---:|---:|
| acceptable | 44 | 11 | 33 |
| limited | 5 | 1 | 4 |
| reject | 1 | 0 | 1 |
| **Total** | **50** | **12** | **38** |

El único `reject` técnico D111, `V11C2B5BC2D`, no participó en D114.2. La vista
fue descrita como borrosa, tomada tras un cristal de coche y sin elementos
completos. Entre las cuatro `limited` restantes hay ejemplos humanos de blur o
movimiento y mala observabilidad. Las 38 se incluyen sin seleccionar por label.

### 3.2. Las 38 vistas D111 nuevas

| View ref | Image ID | SHA-256 | Calidad | Formato |
|---|---|---|---|---|
| `VD977B0ADEC` | `504507914030487` | `2d629c22993e7f1c0e3f47ebae49dc5ee50b9da744a62c2044aaf7eae0d75099` | acceptable | 1024×768 |
| `V8BE2697597` | `7632616136755242` | `4491ae028c8dad93b1c8725108d9eb7cacbb23e24b4e33ed98542ab23d042835` | acceptable | 1024×768 |
| `V61B0B86DD1` | `378139828304502` | `03df69bb0347433851cdf1152cd6d5ce1f8ae9833b63d3ca7bcf36ac90cd9ccc` | acceptable | 1024×768 |
| `VE4EDB628EC` | `605804671734039` | `ee1bad3d67a753dd84b185f7b7f8f574d4cc45dc0901e80c62320b854fd82a2a` | acceptable | 1024×768 |
| `V15A0D77F61` | `818763389802643` | `4cdd67b226e8e965b0ccbae393461db055d3faed297898efa242ef679cd75356` | acceptable | 1024×768 |
| `V14E0A3D6A9` | `1393027037910272` | `3955473664f1e364a859c25bece62df9d4e5317dcedc61bfc274db3ea00094fa` | acceptable | 1024×768 |
| `V6C9F6E4BEF` | `480408409739268` | `abbfc10e50acacae7ce56603ae472b93404578d112cde430728e973d2c94aea4` | acceptable | 1024×768 |
| `V8F5CFE9830` | `130316556797950` | `b6344ad4a19a384cd0379ac89bfc1e1fb9c43332b3e6ec92d8daf2acb543a80e` | acceptable | 1024×768 |
| `VE673CB6E5F` | `6447583358671352` | `d83aa2f0ee79879986d0698c14ce06628895f71b60298c27d3c9607839afb53f` | acceptable | 1024×768 |
| `VAE214AAA91` | `738586775440650` | `0143fdb38b701d5d053f1d81b6f32041915622e5b572e3ef90b12b81bc0ed411` | acceptable | 1024×768 |
| `V1E67D3A9FC` | `669594855217878` | `affcf1b0c9cb88488408c3debcbe5e8ccc6338a26a8de82bb296836f00381191` | acceptable | 1024×768 |
| `VB8F81E3621` | `154106957669149` | `ce656335c728fea86af9d558ef7882b851b3ebea0bbe9d409d352df721ca9bae` | limited | 1024×768 |
| `V738F71DE93` | `598232298234908` | `c4a9373837eb8b8cf288191b30e382fd9eca434d338513ef254a98c9a1191264` | acceptable | 1024×768 |
| `VBE3D943B59` | `713799668151438` | `37d9f417e45a4334707b63f950588f7d934d0b1fc13d1074f6857f7569cc2bb0` | acceptable | 1024×768 |
| `VD964ACED51` | `554299482234945` | `318349461afc382b823e8b5c36ecb5ce785f0a6ad88b3c9daa5fa6d25384383e` | limited | 1024×768 |
| `VABC77BA37C` | `508108458281967` | `17d00249c9ed80a0b27e41701939d981f47b3c3b3d29bde99d7d7f8a5bbe0bc5` | acceptable | 1024×768 |
| `V37CF305E3D` | `299546128431481` | `b46e20fb9387c29a645db617c13bbfffcceffb3ceeba5ab27dfcb9cb6e2a6d31` | limited | 1024×768 |
| `V2318C71553` | `284824823192165` | `97a4c4ba5cc2c347c5b4749f3e638fe1c2403c64e1dd9f61e4027356bb021c85` | acceptable | 1024×768 |
| `VA7E6940DE0` | `2845426939032692` | `ab262c05198df3c18b044857843c2011a30b969ba3bf17d2cc64591e253d3bff` | acceptable | 1024×512 |
| `V28CBECBD24` | `633353605560805` | `a86da6dbda80cfaa0e3e83f50763fa4d089d0d59c271ef884b68ad63acd32390` | acceptable | 1024×768 |
| `VC412A93620` | `259316105880564` | `691626494738d1051707c8b9380ffed02ea5d520f064e3818541606ff2c4002c` | acceptable | 1024×1536 |
| `VC657D5B1FB` | `1221049861677711` | `37912e205986bbbcd59c60f983d217aaa1bf312737b39b4aa3bc0f186e193212` | acceptable | 1024×576 |
| `V0F31D515C9` | `6597678823600541` | `53ebad09c3fb8d30c8a763accbeb4a4a875081f4c9aca7d796bd716167da7f19` | acceptable | 1024×768 |
| `V6238261E94` | `137697212715965` | `7ab04ee9efc3d2eba0dcd70e5e62e3fff363216e6ca3289db861525e3311062f` | acceptable | 1024×768 |
| `V6219B5AC7E` | `1089974613075194` | `0bfb530b581074007c6a16431b7b00f2dd4c24a344e0fca4b129d76512f08dd0` | acceptable | 1024×768 |
| `V76FB0257F5` | `1073198773173279` | `04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760` | acceptable | 1024×768 |
| `V3F7E23BBFD` | `1149364640401860` | `fa83a241abd4019038735a4b700d5b34993e1c856e0a3fbd24291c2a71715fa7` | limited | 1024×768 |
| `VC31597D55E` | `1077819482712344` | `73e92f80a032afcfc382976c876bd699504c407c2cb03bd6009fb763a0fef7f5` | acceptable | 1024×768 |
| `V54DA68CC4D` | `1092699311720728` | `6098ed74b60f1687054dc611b53c12daceb2feed5b5a3b45645e4cfd54d0f40c` | acceptable | 1024×768 |
| `V2CFBA96B2D` | `1996489080702068` | `44e58696746b153b096ead294e198b84af61670692d555ca074e71fc0f9c0e5c` | acceptable | 1024×768 |
| `V65D6552AD5` | `465043311441702` | `c89106214035aa0366107f6a1c17f8ad080c2abad599979595120cd99c15ce73` | acceptable | 1024×512 |
| `VF66EC211E6` | `168740668486634` | `ae30b0a320d462466f4526e1f37f1738a641565062f047d1003118096a58e476` | acceptable | 1024×768 |
| `V19FA6CDE5B` | `1103156960095151` | `8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7` | acceptable | 1024×512 |
| `V946EEF799A` | `286729773061680` | `a1bfbe0d9b93998d72b373e51d7732500d2d88fb6ab746af6801ace51240643e` | acceptable | 1024×512 |
| `V6903F5217A` | `164032475645528` | `f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862` | acceptable | 1024×512 |
| `V11C2B5BC2D` | `539003980424013` | `d3e09fe1bbc2a222e65cb4b4c05ddb37f4e6e67677a7658871fba9c6311eb51b` | reject | 1024×768 |
| `VE8DE840200` | `312040927026540` | `6773b810e5410879cea24280e614048db12a4a1293fa609ccd97d8e8322e05f8` | acceptable | 1024×512 |
| `V5F8144EEC6` | `941994679936479` | `ad3ff3547e76078b1fe51eb9b61b1c186437f867ac06ec26ee4d086d8e0fbf1c` | acceptable | 1024×512 |

Las etiquetas anteriores son referencias D111 existentes, no nuevas etiquetas
D114.3. No se alteran ni se presentan al worker.

### 3.3. Caché local adicional

La auditoría exacta encontró:

| Concepto | Conteo |
|---|---:|
| Metadata e imágenes íntegras | 683 |
| SHA-256 únicos | 682 |
| Imágenes fijadas por campañas existentes | 630 |
| Pool cache-only no fijado | 53 |
| Seleccionadas para anotación | 24 |
| Reservas no seleccionadas | 29 |
| Descargas o red | 0 |

Ninguna de las 53 activa los warnings extremos históricos (`dark>=0,8`,
`bright>=0,8`, desviación `<12`, edge variance `<20` o dimensión `<480`). Eso
no demuestra calidad aceptable. La selección prioriza colas continuas solo para
obtener diversidad técnica y enviar casos a revisión humana.

Se congelan seis estratos disjuntos de cuatro vistas:

1. menor edge variance;
2. mayor fracción oscura;
3. mayor fracción brillante;
4. menor contraste global;
5. formato panorámico con aspect ratio al menos 1,9;
6. control por clave hash.

Después de cada estrato se excluyen hashes ya elegidos. Los desempates usan
`SHA256("D114.3|cache-only-v1|image_id|sha256")`. La señal CPU no se usa como
label ni como expectativa del modelo. Por ejemplo, la cola incluye una imagen
con 52,09 % oscuro, media 16,98 y edge variance 76,97, pero sigue pendiente de
decisión humana.

Las 29 reservas no pueden sustituir casos después de observar anotaciones o
outputs. Solo podrían utilizarse en un protocolo nuevo y autorizado si se
detectara corrupción antes del freeze; el presente manifest ya verificó los 24
bytes y no requiere sustitución.

## 4. Anotación humana ciega

El paquete está en:

```text
/tmp/opencode/d1143-mapillary-quality-validation-v1/blind-annotation/
fixture_id d1143-annotation-fixture-sha256-bfe4269e69091962e4a5a074b545df3242078cdd0b4a06da06e7a05a5182af38
```

Contiene 24 alias opacos, fotografías copiadas byte a byte, instrucciones y
`annotate.html`. No muestra provider ID, origen, estrato, métricas CPU,
predicciones, labels D111, candidato, geometría, ranking o GT.

Por vista registra:

- calidad técnica: `acceptable`, `limited`, `reject` o `uncertain`;
- defectos visibles: blur, movimiento, oscuridad, sobreexposición, bajo
  contraste, oclusión, lente obstruida, artefactos severos u otro;
- severidad: `NONE`, `LIMITED`, `SEVERE` o `UNKNOWN`;
- observabilidad: `FULL`, `PARTIAL`, `NONE` o `UNKNOWN`;
- motivo técnico observable y estado de revisión.

No se preguntan relevancia, representatividad, posición, correspondencia con un
candidato ni utilidad geográfica. El formulario exige motivo ante todo caso que
no sea limpio y el schema prohíbe campos adicionales. La salida debe validarse
con `scripts/validate_d1143_human_annotation.py`, que comprueba cobertura exacta
y genera un commitment antes de abrir o ejecutar predicciones.

Las anotaciones D111 siguen siendo inmutables. Los 24 casos nuevos se mantienen
como `PENDING` hasta completar este procedimiento. Si se usan varios revisores,
cada uno debe anotar de forma independiente; desacuerdos se adjudican aún ciegos
al modelo. Con un único revisor, esa limitación debe mantenerse explícita.

## 5. Protocolo experimental congelable

### 5.1. Orden obligatorio

1. Completar y validar las 24 anotaciones ciegas.
2. Congelar annotation JSON, commitment y SHA-256.
3. Verificar de nuevo los 74 hashes y que las 12 predicciones reutilizadas
   corresponden al mismo SHA, prompt, policy, schema, modelo y generación.
4. Materializar una fixture worker sin labels ni metadatos prohibidos para las 62
   vistas nuevas.
5. Repetir el preflight D114.1 y el gate inmediato RAM/PSI/GPU/procesos.
6. Solicitar autorización explícita nueva ligada a request, fixture, anotación,
   output root y worker exactos.
7. Solo tras autorización: una carga, hasta 62 llamadas, una por imagen, cero
   retries y persistencia terminal por vista.
8. Congelar commit de predicciones antes de unir referencias humanas.
9. Evaluar el denominador completo de 74, separando reutilizadas y nuevas.

### 5.2. Identidad fija

| Componente | Identidad |
|---|---|
| Modelo | `Qwen/Qwen3-VL-8B-Instruct` |
| Revisión | `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` |
| Pesos | cuatro shards locales históricos verificados |
| dtype / atención | BF16 / SDPA |
| Imagen | `qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1` |
| Image ID | `sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df` |
| Preflight SHA | `abd4ee5ea654665dc3fea8c45822587beb61b5d0020b4aae642ec5c456b44f39` |
| Policy SHA | `c1d6696fcde7203c95e7a18288de5e14535049d7ed1141567655b7e113665167` |
| Schema SHA | `1ab859d04fd229073384e93d4516741fa17b5cdafb407e96554d0f8b8cb508a4` |
| Contrato SHA | `d9a96355a31dcade924f96ca7e603f36b29e9e8a05adf2263b1ec4d0aa3b022d` |
| Prompt SHA | `a3b8665778e64efafc5f72dc010083ce6349aa646a9d6f46007f0f407bfc1491` |
| Worker SHA | `b1ef3f91a3bf04da693ce0037cc4dcdaf9fb442ba15d15fc50da34b29a5afe9b` |
| Wrapper SHA | `de36603d909c9d6781221b2dcc174803da81da00209bbd701fa6a87d34b7272a` |
| Decoder | XGrammar 0.2.1, 985/985 replay |
| Generación | greedy, 96 tokens, 1 imagen/call, 0 retries |

No se cambia D114 con las etiquetas futuras. Un cambio de prompt, schema,
processor, mapping, modelo o generación requeriría otro protocolo y no podría
recalcularse como si fuera D114.3.

### 5.3. Estratos de evaluación

Se informarán, sin ocultar celdas pequeñas:

- D111 inferida en D114.2 frente a D111 nueva frente a cache-only;
- referencia humana `acceptable`, `limited`, `reject`, `uncertain`;
- panorama 2:1 frente a otros formatos;
- cada defecto humano observable;
- cada severidad y observabilidad humana;
- cada estrato CPU cache-only, recordando que no son clases de calidad.

## 6. Métricas y denominadores

La evaluación primaria usa las 74 vistas. Para matriz binaria:

- positiva humana: `acceptable`;
- negativa humana: `limited` o `reject`, manteniendo también ambas por separado;
- `uncertain`: unresolved, no se fuerza a positivo o negativo;
- PASS es predicción positiva;
- FAIL es predicción negativa;
- ABSTAIN y ERROR quedan fuera de la matriz selectiva, pero dentro de cobertura y
  denominador total.

Se calcularán:

- validez contractual y outputs inválidos;
- PASS, FAIL, ABSTAIN y ERROR;
- decision coverage y cobertura sobre total;
- TP, FP, TN y FN sobre decisiones;
- false-pass count y unsafe-pass rate sobre referencias negativas;
- PASS precision;
- false-fail rate sobre referencias aceptables;
- selective accuracy y exactitud total conservadora;
- resultados por defecto humano/modelo, severidad, observabilidad, formato y
  procedencia;
- Wilson 95 % descriptivo para proporciones, siempre con numerador/denominador;
- latencia de carga y por vista, tokens, CUDA asignada/reservada, RSS, pared y red.

No se usa accuracy como único objetivo. Seguridad ante falsos pases, cobertura,
abstención apropiada y conservación de evidencia alternativa se interpretan en
conjunto. Las métricas D111 se reportan como development reutilizado; el bloque
cache-only aporta diversidad, no una muestra poblacional independiente.

### Disponibilidad de alternativas

Para cada uno de los 18 candidatos D111 se calculará, solo después de congelar
predicciones:

- número de vistas humanas aceptables antes del gate;
- aceptables que quedan PASS;
- aceptables perdidas por FAIL/ABSTAIN/ERROR;
- candidatos con al menos una alternativa aceptable PASS;
- candidatos que pasarían de evidencia disponible a cero evidencia.

Es un análisis contrafactual de disponibilidad, no una ejecución de D112. No se
seleccionan vistas, no se altera CT2L y no se usan relevancia o representatividad.

## 7. Criterios de aceptación y parada

### Gates previos

- 24/24 anotaciones completas, schema válido y commitment congelado;
- 74/74 hashes verificados y cero duplicados no declarados;
- reutilización D114.2 solo con identidad completa idéntica;
- request/fixture/output root nuevos, hashados y no usados;
- preflight XGrammar repetido con 985/985;
- autorización explícita independiente;
- recursos y runtime intactos.

### Aceptación predeclarada

El resultado solo permite considerar una validación posterior, no promoción
automática, si cumple todo lo siguiente:

- 74/74 resultados evaluables mediante 12 reusos íntegros y 62 terminales nuevos;
- cero output contractual inválido y cero retry;
- `false-pass count = 0` entre referencias `reject`;
- `unsafe-pass rate <= 10 %` entre `limited + reject`, con intervalo informado;
- `false-fail rate <= 15 %` entre `acceptable`;
- ninguna señal de exceso de falso rechazo panorámico: diferencia descriptiva
  panorama frente a no panorama menor o igual a 15 puntos, con intervalos;
- se informa cualquier pérdida total de alternativas por candidato;
- decisión humana expresa posterior entre `CONTINUE_VALIDATION`, `REDESIGN` o
  `PROMOTE_FOR_D112_VALIDATION`; nunca integración automática.

Los umbrales son conservadores y se fijan antes de las nuevas inferencias. La
muestra puede tener pocas negativas incluso tras anotación; si hay menos de 10
referencias `limited + reject`, seguridad queda **inconclusa** aunque no haya
false passes. No se relajan umbrales retrospectivamente.

### Parada

- mismatch de identidad, hash, prompt, schema, policy, worker o imagen;
- anotación incompleta o contaminada por outputs del modelo;
- primer indicio de GT/contexto/ranking/geometría en inputs;
- output root usado o fallo de persistencia;
- primer retry;
- primer fallo contractual sistémico o más de dos ERROR en las primeras cinco
  inferencias nuevas;
- proceso GPU ajeno, presión RAM/PSI/swap o límites de recursos no satisfechos;
- alteración de D098, contenedores o sesión activa;
- acceso de red o descarga.

## 8. Presupuesto

| Concepto | Presupuesto |
|---|---:|
| Vistas totales evaluadas | 74 |
| Predicciones D114.2 reutilizadas | 12 |
| Vistas D111 nuevas | 38 |
| Vistas cache-only nuevas | 24 |
| Inferencias físicas máximas | 62 |
| Cargas de modelo | 1 |
| Retries | 0 |

Usando la carga D114.2 (92,60 s), latencia media (3,206 s) y p95 (5,541 s):

- estimación central: `92,60 + 62 × 3,206 = 291,37 s` (~4,86 min);
- estimación conservadora p95: `92,60 + 62 × 5,541 = 436,14 s` (~7,27 min);
- techo operativo propuesto: 600 s, sin convertirlo en permiso de retry.

Memoria presupuestada según D114.2:

- CUDA asignada observada: 17,85 GB;
- CUDA reservada observada: 17,89 GB;
- RSS observada: 18,58 GB;
- gate propuesto: máximo 19 GiB CUDA, con preflight inmediato de host;
- red: 0 B.

Coste humano mínimo: 24 anotaciones primarias nuevas. Estimando 2–3 minutos por
vista son 48–72 minutos, más validación. Se recomienda una segunda revisión ciega
de las 24 (otros 48–72 minutos) si hay disponibilidad; no se inventa acuerdo
interanotador si solo participa una persona.

## 9. Riesgos y limitaciones

- D111 es development reutilizado y tiene un único revisor.
- El bloque cache-only procede de disponibilidad histórica, no de muestreo
  poblacional de Mapillary.
- La selección por colas aumenta diversidad técnica, pero no garantiza defectos
  reales; solo la anotación humana puede establecerlos.
- Los 24 nuevos podrían seguir aportando pocas negativas, dejando safety
  inconclusa.
- `SEVERE_ARTIFACTS` continúa siendo amplio y sin localización por diseño
  congelado.
- Fracciones globales y edge variance no detectan necesariamente defectos
  localizados, stitching, oclusión u obstrucción de lente.
- Panorama, cámara omnidireccional, proyección y aspect ratio están confundidos;
  el protocolo puede detectar asociación, no aislar causalidad.
- La reutilización de 12 predicciones ahorra inferencias, pero conserva sus
  condiciones development y no aporta una repetición independiente.
- Calidad técnica no implica relevancia ni representatividad geográfica.
- Este protocolo no valida D112, DialogueVPR, FreeText-v1, DQ-Pilot,
  geolocalización ni mejora de ranking.
- Las fotografías permanecen fuera de Git y sujetas a su retención/licencia; el
  paquete local congela bytes y atribución en el ledger privado, no autoriza
  redistribución.

## 10. Artefactos y siguiente gate

| Artefacto | SHA-256 / estado |
|---|---|
| Sample manifest | `3209300bf67facb570e08c8dbcea6a2667d040b612a7171b7cbc3d65cfa2c3af` |
| Private ledger | `ff7da454912dae9a391083cca3356c66d6cf376a6f276b0b2a332e52a4d86ac7` |
| CPU audit 53 cache-only | `24804fbe1298b95e836bffb64a0c053febf0527c65a26d62f98fb362aec96c27` |
| Checksums package | `5308b6b304c064d09ee92532afb6d097a09c6abbb2ad62dc99e5ca5827c36444` |
| Human annotation | pendiente |
| GPU request | bloqueado, `approved=false`, `gpu_authorized=false` |

El siguiente paso autorizado por D114.3 es únicamente completar y congelar la
anotación humana ciega de las 24 vistas. Después se requiere una autorización
separada antes de materializar autorización ejecutable o realizar cualquier
inferencia GPU. D115 no comienza automáticamente.
