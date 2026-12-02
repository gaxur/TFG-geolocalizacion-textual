# DQ-DEV.6.13: integración V6 y plan de evaluación visual

## 1. Decisión

```text
VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION
```

V6 queda integrado como worker y materializador versionados, sin sustituir V5 ni
activar Atlas. Se congela un protocolo provisional H27 de una llamada para una
futura autorización específica de Qwen3-VL-8B.

No se ejecutaron GPU, cargas de modelo, inferencias, CT2L, Qwen textual,
respuestas humanas, E1, DQ-Pilot o conjuntos H38-H61.

## 2. Arquitectura integrada

```mermaid
flowchart LR
    R[Ranking H27 A0/R0 congelado] --> S[Selector metadata/geometry/cache]
    S --> C[Contexto V6 y aliases]
    C --> V[Qwen3-VL-8B, futura llamada autorizada]
    V --> X{ASK / STOP / ABSTAIN}
    X -->|ASK| G[Grounding + seguridad + utilidad temporal]
    G --> D[Decisión V6 + sidecar de auditoría]
    X -->|STOP/ABSTAIN| D
```

Componentes nuevos:

- `research/dialoguevpr_visual_contract_v6.py`;
- `research/dialoguevpr_visual_worker_v7.py`;
- `research/dialoguevpr_visual_iterative_v6.py`;
- `scripts/qwen3_vl_visual_question_worker_v7.py`;
- launchers validate-only DQ-DEV.6.13;
- preparador de protocolo/cohorte.

La integración no está registrada en `backend/atlas_api/main.py`; D098 mantiene
VLM deshabilitado.

## 3. Diferencias frente a V5

| Dimensión | V5 | V6 |
|---|---|---|
| ASK generado | pregunta, type, scope, relation, justificación, evidencia | pregunta y evidencia |
| STOP | razón + justificación | razón enumerada |
| ABSTAIN | implícito/normalizado | rama explícita |
| Grounding | anidado | anidado |
| Explicación | libre del VLM | sidecar host sin explicación generada |
| Clasificación semántica | modelo + reglas | no autoritativa; no necesaria para diálogo |
| Proyección plana | lossless | lossless |
| Reparación | prohibida | prohibida |

V5 permanece congelado y reproducible en sus módulos/worker con hashes históricos.
V6 no modifica outputs ni perfiles H26.

## 4. Contrato V6

Ramas discriminadas:

- ASK: `action`, `question`, `selected_evidence`;
- STOP: `action`, `reason`;
- ABSTAIN: `action`, `reason`.

ASK conserva exactamente dos candidatos distintos, una imagen asociada por
candidato y OSM únicamente del candidato correspondiente. La materialización
publica árbol anidado y refs planas lossless.

```text
research/dialoguevpr_visual_contract_v6.py
SHA-256 c8bf0e49912819dff3e54feb04e836054378c95f7443400677c862e53395caec
```

V6 es autocontenido para schema, grounding y seguridad textual; no depende de
clasificadores V2/V3 de policies históricas.

## 5. Política de utilidad geográfica

El prompt prioriza:

- geometría de calles e intersecciones;
- edificios, fachadas y formas arquitectónicas;
- balcones y elementos constructivos;
- monumentos y estructuras permanentes;
- señalización fija verificable.

Trata con cautela comercios, rótulos, toldos, cierres y mobiliario urbano.

El gate host identifica si el único fundamento textual es temporal: autobuses,
coches, motos, peatones, vehículos estacionados, sombras o meteorología. No son
palabras prohibidas. «Parada señalizada de autobús» se clasifica como
infraestructura estable; «autobús azul» como único rasgo se rechaza.

El sidecar informa:

```text
classification
temporary_features
stable_features
stable_infrastructure_context
negative_answer_informativeness = unverified
```

No inventa puntuaciones ni usa ausencia móvil para descartar ubicación.

## 6. Sidecar y trazabilidad

El VLM no genera justificación. El sidecar host conserva:

- decision ID y SHA de pregunta;
- árbol y número de evidencias;
- grounding y seguridad;
- señal de temporalidad;
- `proxy_visibility_not_claimed=true`;
- utilidad y contestabilidad `unverified`;
- `host_explanation_generated=false`.

Esto evita que una explicación decorativa invalide una pregunta, sin perder raw,
lineage o evidencias.

## 7. DialogueVPR iterativo

`research/dialoguevpr_visual_iterative_v6.py` adapta decisiones V6 al estado:

- conserva pregunta literal, SHA, origen, decision ID y evidencia;
- fija `type=null` en vez de inventar una categoría;
- STOP/ABSTAIN terminan con razones diferenciadas;
- no solicita respuesta en esta fase;
- no activa runtime.

El contrato público sigue siendo comparable con una futura policy DQ-Pilot:
ASK/abstained/failed + pregunta + refs.

## 8. Cohorte development predeclarada

Raíz final:

```text
/tmp/opencode/dq-dev613-v6-evaluation-v4/
```

Criterios fijados antes de inferencia V6:

1. consulta development H27-H37;
2. ranking congelado de 253 candidatos ya existente;
3. mínimo dos imágenes cacheadas;
4. mínimo dos asociaciones `spatially_unique`;
5. geometría elegible;
6. bytes y secuencias distintos;
7. cero GT, referencias, píxeles u outputs VLM en selección.

Resultado:

```text
cohorte provisional: H27
ranking SHA: ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f
candidatos/imágenes elegibles: 3/3
asociación ambigua excluida: 1
```

H28, H29, H31, H33, H36 y H37 se excluyen porque su ranking congelado no está
materializado. H30/H32/H34/H35 no pertenecen a la cohorte DQ-DEV.5.9 disponible.
No se excluye ningún caso por facilidad o contenido de una futura pregunta.

Con `n=1`, esto es un piloto de contrato, no evaluación generalizable.

## 9. Evidencia H27 congelada

Tres imágenes cacheadas, con SHA y secuencias distintas:

```text
ba225718ca8800844510c4b12434640279eab94fc1a6532cca52ecb6fe9a9eaf
04acb1ddbe5f61678ba353dac1a72e23790e3e1824e28c297da427c689b01760
f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862
```

La selección usa inventario Mapillary SHA
`366e5d93...f626` y catálogo SHA `ad35d5cb...f2aa`. No inspeccionó píxeles para
elegir el caso.

## 10. Rúbrica independiente

La revisión futura será ciega a GT, coordenadas, ranking scores, candidato
correcto y otras revisiones. Evalúa:

1. comprensibilidad;
2. grounding;
3. estabilidad temporal;
4. capacidad discriminativa;
5. observabilidad;
6. seguridad de presuposición;
7. seguridad semántica.

Estados por criterio incluyen `uncertain`; resultado global: accept, reject o
abstain_review. No se solicita todavía respuesta humana para E1.

```text
review-rubric SHA 86a90200442e97a66a019fa066e3d71d52b2c811d9be2a0d637cb67ff9294740
```

## 11. Métricas predeclaradas

Denominador: todos los IDs ordenados de la cohorte, sin excluir fallos.

Se informarán counts y tasas de:

- ASK, STOP y ABSTAIN;
- fallo técnico;
- ASK estructuralmente válido;
- ASK semánticamente válido;
- pregunta geográficamente útil;
- pregunta basada en rasgo temporal;
- pregunta potencialmente contestable;
- grounding correcto;
- latencia de carga, generación y total.

Se separan validez técnica, semántica y utilidad. No se afirma Recall@K ni mejora
geográfica del retrieval.

```text
metrics-plan SHA 271069cc5aadcc3fd7842d0db88a81ce3639e9903252c3348a20bd74cadc4702
```

## 12. Presupuesto GPU futuro

```text
queries/calls          1/1
maximum model loads   1
automatic retries     0
fallback              false
upper bound           240 s
```

Orden: H27. No batching cross-query, CT2L nuevo, Qwen textual, E1 o DQ-Pilot.

La autorización Mapillary histórica SHA `05a91ce9...8c7` permite 2B pero declara
`allow_fixed_qwen3_vl_8b_inference=false`. Por ello es insuficiente y no se
reutiliza. Se requiere una autorización nueva 8B, además de stable-swap-v2, Atlas
detenido, cero compute, hashes exactos y output ausente.

```text
authorization request SHA 662ae306083e63e0e5af1c14b4ab2b119a6cdc5587d039080f212207125e9943
approved=false
gpu_authorized=false
```

## 13. Identidades finales

| Artefacto | SHA-256 |
|---|---|
| V6 contract | `c8bf0e49912819dff3e54feb04e836054378c95f7443400677c862e53395caec` |
| Cohorte | `5af39fbd7d0afa5710859c053842313a93f3cdd02c5dbcba8fcc4960e7d82d45` |
| Contexto | `636f22a9650d840362189880369b2dc36889879bc4b86c746d5b4431dd9e6ad9` |
| Aliases | `afc5093e4b8fd6c07224fbfc4433f46d2e4143345cccb4c43987c00820fbaae8` |
| Schema | `4f1df569ac9f0db80c12acee29a2f39ecb38365e62df1f5ba9da99610309e233` |
| Request | `f3956c09e5435d24d1477ab562b14dd0aa06e5347b69b62f6631e2785253b6d4` |
| Profile | `9084ead4dd168d7b6b2b5fa45e8c29f621a9eca065f7d3222657201ece8d5b77` |
| Protocol | `5df805eae9ddb131ac5ecc52b6c73b703b235c69d8e4b789296f5574f4c0bebd` |
| Manifest | `c7a1bd7e7035f32a1602153471108225af62ef9e9b30e7e516240bc526efb440` |

Las raíces v1-v3 preparadas durante checks CPU quedan superseded; v4 es la
identidad final.

## 14. Tests y validate-only

Tests focales cubren:

- contrato ASK/STOP/ABSTAIN;
- grounding y proyección lossless;
- rasgos temporales frente a infraestructura estable;
- raw/sidecar sin claims inventados;
- adaptador iterativo;
- hashes V5 históricos;
- selección objetiva y denominador;
- autorización 8B insuficiente/pending;
- rúbrica ciega y métricas separadas.

Validate-only Docker final:

```text
supervisor SHA 90541b6804e512155c650cb757316f55c6568e13c5092655022d08a670fc333a
model loads 0
physical inferences 0
CUDA initialized false
```

Verificación final:

```text
74 tests CPU PASS
py_compile PASS
git diff --check PASS
execute mode rejected before attempt
GPU/model loads/inferences 0
```

V5 histórico conserva:

```text
semantic V2 SHA 53f583e3ca551f93bdf617fa119c7b760d77994312d7bf9fdbcd9039efae5769
comparative V5 SHA 965ffed39f055b4f82707801f5297ba08ee219a096b69f0af31520eef29b8701
worker V6 SHA     992775fc979565b099e1de6a17a834c2519e712a5628fcb2e3bc77ae390a2541
```

## 15. Riesgos

- Cohorte provisional n=1: no generaliza.
- H27 ya tiene historia de aplicación distinta; solo se usa ranking congelado y
  no respuestas/preguntas previas.
- La utilidad discriminativa sigue requiriendo revisión independiente.
- Las reglas temporales son conservadoras e incompletas.
- La disponibilidad cacheada no prueba visibilidad desde el usuario.
- V6 no está activado en Atlas/D098.

## 16. Próximo paso

Solicitar decisión humana sobre el protocolo y una autorización nueva, específica
para una única inferencia Qwen3-VL-8B H27/E0. Antes de ejecutarla: stable-swap-v2,
Atlas detenido, cero compute, hashes v4 y output nuevo.

No ejecutar automáticamente. No solicitar respuesta humana, no E1, no H26, no
H38-H61.

## 17. Decisión final

```text
VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION
```

Readiness significa integración y protocolo verificados, no autorización GPU ni
evidencia de mejora científica.
