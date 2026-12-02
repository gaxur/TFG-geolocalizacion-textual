# D111: revisión de evidencias Mapillary y simulación del selector

## 1. Estado y resultado

D111 prepara un paquete humano bifásico y ejecuta únicamente una simulación CPU
provisional. No existen decisiones humanas todavía.

Estado:

```text
PACKAGE_PREPARED
PENDING_HUMAN_REVIEW
SIMULATION_PROVISIONAL_MECHANICAL
SELECTOR_NOT_IMPLEMENTED
```

No se usaron GPU, VLM, red, descargas, GT o H38-H61. D109 y sus 32 slots
permanecen byte-exactos.

Artefactos locales:

- paquete: `/tmp/opencode/d111-mapillary-review-v1/package.json`;
- fase 1: `/tmp/opencode/d111-mapillary-review-v1/phase-1-blind/review.html`;
- fase 2: `/tmp/opencode/d111-mapillary-review-v1/phase-2-geometry/review.html`;
- simulación: `/tmp/opencode/d111-mapillary-review-v1/simulation-provisional.json`;
- checksums: `/tmp/opencode/d111-mapillary-review-v1/CHECKSUMS.sha256`.

Identidades:

```text
package_id:
d111-package-sha256-38d13ebd624ac54b32548d9edcb30c6edeaf02d2a9800efb65dfbc6c86a52b28

package.json SHA-256:
a9bb32f41844205f4434e9ed0dd820abe0927148d2f398fdf44d9bdf2694a78c

simulation SHA-256:
8a4a9637e5af07797414dcbeb64ddec8c41596d6a6e0663740972ae94a5adf19
```

## 2. Selección mecánica de vistas

### 2.1. Unidad

D109 contiene 32 slots pero 18 candidatos únicos. D111 crea un bundle por
candidato y conserva sus referencias a todos los slots originales.

Cada bundle contiene:

- la imagen D109 obligatoria como `d109_original`;
- cero, una o dos alternativas cacheadas;
- paths opacos y copias byte-exactas;
- provenance privada en `package.json`;
- solo refs opacas en fase 1.

La original se conserva aunque falle la policy estricta, porque es ancla de
auditoría y no selección retrospectiva. S1-S3 no la consideran automáticamente
aceptada.

### 2.2. Ámbito geométrico fijo

La ambigüedad se recalcula sobre los 18 candidatos únicos ordenados, no sobre cada
panel de cuatro. Se congelan:

- celdas de 50 m;
- radio de 100 m desde superficie;
- FOV perspective hipotético de 90 grados;
- catálogo, inventario, caché, D109 y D110 por hash.

Una alternativa es mecánicamente elegible si es:

- interior estricta; o
- exterior compatible, con orientación disponible/panorámica y espacialmente
  única en el ámbito de 18 celdas.

Frontera, exterior ambiguo, orientación insuficiente/incompatible y fuera de radio
no son alternativas elegibles. La imagen original histórica sí permanece visible
con su estado real.

### 2.3. Calidad y diversidad

Solo se usan bytes cacheados e íntegros. Se calculan:

- decode/dimensiones;
- luminancia, contraste y edge variance de screening;
- dHash 9x8;
- secuencia y banda de orientación.

Reglas:

- originales D109 nunca se reutilizan como alternativas;
- alternativas tienen IDs únicos globalmente;
- SHA exacto y dHash <=6 se evitan dentro del bundle;
- la segunda alternativa prioriza secuencia distinta;
- warnings CPU se priorizan detrás, no se convierten en rechazo humano;
- `quality_score` es desempate tardío.

Los seis candidatos sin interior se procesan primero. Esto no les concede una
vista débil: uno permanece sin alternativas.

## 3. Paquete resultante

| Propiedad | Resultado |
|---|---:|
| Candidatos | 18 |
| Originales D109 | 18 |
| Alternativas | 32 |
| Vistas totales y únicas | 50 |
| Candidatos con dos alternativas | 16 |
| Candidatos sin alternativas | 2 |
| Estrato sin interior | 6 |
| Alternativas interiores estrictas | 15 |
| Alternativas exteriores únicas | 17 |
| Alternativas con warning CPU | 0 |
| Bytes de imágenes por fase | 6.342.781 |
| Tamaño total del paquete | 12.931.475 bytes |
| Revisiones humanas | 0 |

Los dos candidatos sin alternativas son:

- `KCE91031BDB`: solo conserva la original interior histórica;
- `KF1F7A5FFA6`: solo conserva la original exterior ambigua.

No se completan artificialmente.

## 4. Interfaz humana

### 4.1. Fase 1 ciega

La fase 1 es un paquete físico separado. No contiene:

- IDs reales de candidato o imagen;
- consultas o ranks;
- coordenadas, distancias o geometría;
- secuencias o `quality_score`;
- roles original/alternativa;
- enlaces externos.

La búsqueda automática de términos sensibles devuelve cero fugas.

La interfaz permite:

- ampliar la imagen con foco/clic;
- comparar entre una y tres vistas;
- calidad técnica;
- relevancia;
- representatividad visual;
- decisión accept/reject/review;
- motivos y notas;
- complementariedad respecto de la primera vista;
- export JSON bloqueado por compromiso SHA-256.

No asigna aprobaciones automáticamente.

### 4.2. Fase 2 geométrica

La fase 2 requiere importar el JSON bloqueado de fase 1 y verificar:

- contrato y fixture;
- 18 candidatos y todas las vistas;
- compromiso SHA-256;
- decisiones completas.

Solo entonces revela:

- rol histórico original/alternativa;
- clase y ambigüedad en 18 celdas;
- interior estricto;
- distancia a superficie/centro;
- orientación y base FOV;
- warnings CPU.

Las decisiones visuales de fase 1 se muestran en solo lectura. La persona registra
compatibilidad geométrica, decisión final, cambios justificados y cobertura final.

El bloqueo real lo hace el validador Python, no el JavaScript.

## 5. Schema y validación

Schema:

`schemas/mapillary_evidence_review_d111.schema.json`

Módulo:

`research/mapillary_evidence_review_d111.py`

CLIs:

- `scripts/validate_d111_mapillary_review.py`;
- `scripts/simulate_d111_selector.py`.

El validador comprueba:

- checksums de paquete/fases;
- 18 candidatos y 50 vistas;
- unicidad global de imágenes;
- ausencia de campos sensibles en fase 1;
- cobertura exacta de vistas;
- revisión manual completa;
- motivos para reject/review;
- compromiso inmutable de fase 1;
- enlace fase 1-fase 2;
- justificación de cambios post-geometría.

## 6. Simulación S0-S3

### 6.1. Estado

La simulación ejecutada es:

```text
provisional_mechanical_no_human_acceptance
```

No es un resultado de calidad. Usa elegibilidad geométrica/CPU para estimar techo
operativo antes de revisión.

### 6.2. Resultados provisionales

| Estrategia | Candidatos con evidencia | Insuficientes | Vistas | Tokens/panel estimados |
|---|---:|---:|---:|---:|
| S0 D109 original | 18 | 0 | 18 | 2.816 |
| S1 interior estricta | 11 | 7 | 11 | 2.816 |
| S2 interior o exterior única | 16 | 2 | 16 | 2.816 |
| S3 hasta dos vistas | 16 | 2 | 32 | 5.632 |

S0 cuenta presencia histórica, no aceptación. S1-S3 tampoco acreditan calidad,
relevancia o representatividad hasta la revisión humana.

### 6.3. Métricas humanas pendientes

Son `N/A pending_human_review`, no cero:

- aceptadas/rechazadas;
- rechazo por blur;
- iluminación;
- oclusión;
- irrelevancia;
- representatividad;
- complementariedad humana;
- interiores/exteriores aceptadas.

Tras completar ambas fases, el mismo simulador puede producir resultados
`human_reviewed` usando solo `final_decision=accept`.

## 7. Coste multivista

Estimación basada en D104/D106.1:

- S0-S2: hasta una vista por candidato, aproximadamente 2.816 tokens visuales por
  panel completo de cuatro;
- S3: hasta dos, aproximadamente 5.632;
- candidatos insuficientes no deben rellenarse, por lo que el coste real puede
  ser menor y variable.

No se midió GPU, latencia o VRAM en D111.

## 8. Criterios propuestos para implementar

No se decide implementación antes de la revisión humana. Después, proponer el
selector solo si:

1. fase 1 y fase 2 validan sin cambios de fixture;
2. S2 aumenta evidencia final aceptada respecto de originales aceptadas;
3. no convierte asociaciones geométricas débiles en accept;
4. todos los exteriores aceptados tienen representatividad supported o limited
   justificada;
5. candidatos sin evidencia quedan insuficientes;
6. S3 aporta complementariedad `adds_information` en al menos la mayoría de las
   segundas vistas aceptadas;
7. el beneficio S3 justifica aproximadamente 2x tokens;
8. se informan reutilización, desacuerdos y limitaciones;
9. la comparación del selector use el mismo prompt V1 en ambos brazos;
10. D109 V0/V1 permanezca como baseline histórico separado.

Si S2 no mejora cobertura aceptada o S3 es mayoritariamente redundante, descartar
la ampliación y conservar una vista con abstención.

## 9. Recomendación actual

El paquete está listo para revisión manual, pero no hay base para implementar o
descartar todavía el selector mejorado.

Siguiente paso recomendado:

1. abrir exclusivamente `phase-1-blind/review.html` mediante servidor local;
2. completar y exportar `d111-phase1-locked.json`;
3. validarlo por CLI;
4. abrir fase 2 e importar el JSON validado;
5. completar geometría y exportar fase 2;
6. validar y ejecutar simulación humana;
7. decidir implementación.

D111 se detiene antes de esa revisión, tal como exige el alcance.

### Actualización: fase 1 humana

La revisión humana ciega se recibió posteriormente y quedó validada como
`valid_locked`:

- revisor: `marcos`;
- JSON SHA-256: `f8f76c68090b5dcc295b803817bafb05b0b4e760b444b98a5432cdd86827eb84`;
- compromiso interno: `sha256:6b02ebf2d972c5c48c28ea10789b1e246d838a2e41ff02099cf2859e438be1cb`;
- 18 candidatos, 50 vistas y 32 comparaciones completas;
- cero decisiones pendientes.

La UI había definido el campo de motivos como texto humano libre separado por
comas, mientras el schema inicial restringía esos valores a códigos enumerados.
Se corrigió únicamente el schema para reflejar el contrato visible de la UI. El
JSON humano y su compromiso no se modificaron. La fase 2 y la simulación humana
siguen pendientes.

## 10. Verificación

- Reconstrucción en directorio independiente y comparación byte-exacta: PASS.
- Validador de paquete: 18 candidatos, 50 vistas, cero outputs humanos y cero
  fugas en fase 1: PASS.
- 138 tests y 4 subtests Mapillary/D106-D111: PASS.
- Parseo `node --check` de JavaScript embebido: PASS.
- Carga HTTP local de ambas interfaces, fixtures y una imagen: PASS.
- `py_compile`: PASS.
- `git diff --check`: PASS.
- D109 SHA-256: `31c0b027a9cb0d9eb230daaf74a41890d2c200e930b8d7eb59044de86f3de54f`.
- D110 SHA-256: `b29032bab18c01e8238fcfa49f1b8523001b7939dd94f90592749768ca9b795a`.
- D106.1-D107.1: hashes históricos intactos.
- Contenedores: healthy; health live/ready: PASS.
- Sesión activa: `waiting_user`, E2, pregunta 3, SHA
  `7e0d6878637308a10d3602c62f5d5e0cb4d1937a646a29dfb75af42f605012da`.
