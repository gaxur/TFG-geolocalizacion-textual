# DialogueVPR en la memoria del TFG

Guion breve de redacción y selección de resultados. Incluye una propuesta para el cuerpo principal, tablas y figuras para anexos y límites de interpretación. El [informe técnico](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report) y el [catálogo de evidencias](../05_experimentos/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_evidence_catalog) conservan el detalle y la trazabilidad.

## Método y alcance vigentes a 6 de diciembre

El perfil común ejecuta DQ-Pilot BF16 en GB10 y CrossText2Loc FP32
en CPU con cuatro hilos. Cada ronda admite hasta dos inferencias
y cada inferencia formula una pregunta. El reintento recibe el motivo
verificado del rechazo y, cuando hay una sola interrogativa, el
literal rechazado. Una aclaración fallida permite conservar la
principal si supera sus propios controles. Las diferencias del panel
fundamentan la elección del rasgo. La pregunta debe permitir que
el testigo responda desde su posición sin acceso al panel.
[Perfil y reproducción](../04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion) ·
[Cotejos operativos](../../docs/EXPERIMENTS.md#2026-12-06--reintento-ligado-y-continuación-del-perfil-común).

La acreditación funcional histórica es 3/3. La serie nueva con perfil
común sigue en 0/3. H36 llegó desde frío a E1 con una respuesta
aislada que conservó su incertidumbre. H29 y H36 cerraron en E1
tras agotar Q2. El análisis compara los cambios de preguntas y
rankings, los fallos de formato y fundamentación y la custodia de
cada cierre. La exactitud geográfica requiere las referencias
independientes y la cohorte sellada.
[Cierre y alcance](../../docs/TFG_COMPLETION_ROADMAP.md#continuación-del-6-de-diciembre-de-2026-hasta-las-1800-cet).

## Contenido histórico para el cuerpo principal

1. **Problema y aportación.** Una descripción puede dejar varios lugares compatibles. Se reutiliza el questioner DQ-Pilot de Song et al., basado en Qwen2.5-VL-7B, y se integra con CrossText2Loc congelado y evidencia Mapillary para formular consultas observables en Madrid. Los pesos oficiales se mantienen sin ajustes. El componente habilita refinamiento conversacional sobre una recuperación exhaustiva; la evaluación original de DlgQuest-Cities y sus métricas pertenecen a otro protocolo. [DialogueVPR, CVPR 2026](https://openaccess.thecvf.com/content/CVPR2026/html/Song_DialogueVPR_Towards_Conversational_Visual_Place_Recognition_CVPR_2026_paper.html) · [CrossText2Loc, ICCV 2025](https://openaccess.thecvf.com/content/ICCV2025/html/Ye_Where_am_I_Cross-View_Geo-localization_with_Natural_Language_Descriptions_ICCV_2025_paper.html) · [Adaptación y procedencia](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-1-origen-y-alcance).
2. **Método preferente.** Flexible hasta tres rondas, pregunta principal y hasta dos aclaraciones. DQ-Pilot CPU BF16/SDPA genera sobre perfil B, Top-10 con un JPEG Mapillary por celda y máximo 560 px. La selección combina asociación espacial, unicidad y ordenación. Qwen3-8B textual por bloques preserva originales y respuestas literales. CT2L directo en CUDA FP32 recibe la consulta completa, con control CLIP de 300 posiciones. Batch agrupa preguntas y recupera al final y queda como control pendiente. [Arquitecturas](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-10-flexible-batch-y-validadores) · [Matriz](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-16-matriz-de-estado-e-integración).
3. **Ingeniería y datos.** Describir en un párrafo workers separados, StageLease y pre/postflight. Explicar por qué se pasó a CPU para DQ-Pilot y por qué CT2L conservó CUDA con carga directa. En GB10 CPU y GPU comparten memoria física, con contabilidades y rutas de colocación distintas. [Infraestructura](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-4-infraestructura-gb10-y-carga) · [Cierre de GPU](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-5-dq-pilot-en-gpu).
4. **Evaluación y limitaciones.** Mantener separados el piloto que cerró E3 con intervenciones y H33, que solo llegó a Q1 más respuesta humana. Los cambios de ranking describen comportamiento del sistema. La precisión requiere referencia y un protocolo independiente. [Piloto integrado](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-14-piloto-integrado-e0e3) · [H33](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-15-validación-h33).

**Abstención automática excluida.** Se exploró para ahorrar rondas cuando
faltaba contraste útil. El bloque XML produjo una salida incompleta y la
variante compacta dio preguntas inválidas en los casos estudiados.
Los dobles acreditaron las transiciones. La utilidad, las falsas
abstenciones y el ahorro de rondas quedaron sin estimar. La parada de
memoria de la recuperación histórica ocurrió con abstención desactivada
y su origen exacto queda indeterminado. La versión final usa el prompt
histórico, cierre voluntario, máximo de tres rondas y cierre técnico.
El piloto de abstención H36 está cancelado y sus antecedentes se
conservan para el anexo. [Decisión](../../docs/DECISIONS.md#2026-11-27--exclusión-definitiva-de-la-abstención-automática-de-dialoguevpr).


## Cifras que merece la pena conservar

| Resultado | Cifra de referencia | Interpretación para la memoria |
|---|---|---|
| Concisión de DQ-Pilot | 455 → 55 tokens reales, 503,396 → 172,206 s, TTFT 128,214 → 129,471 s | Reducción de la fase de generación del 65,79 % en esa comparación. La pregunta concisa salió en inglés. [Fuente](../05_experimentos/DialogueVPR/README.md#hist-dq-flex-e1-multivisual) |
| Perfil A frente a B | 4 → 10 vistas, 3.774 → 2.720 tokens visuales, TTFT 130,16 → 76,60 s | El perfil completo B amplía cobertura y reduce coste en E1. A y B dieron la misma pregunta. A tiene postflight reconciliado. [Fuente](../05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-cierre) |
| C2 y C | 20 y 39 vistas. Ambos alcanzaron inicio de generación y pararon | Incluir como intentos censurados. Su calidad y latencia total quedan indeterminadas. [C2](../05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-cierre) · [C](../05_experimentos/DialogueVPR/README.md#hist-dq-multivisual-c-resultado) |
| CT2L directo | Ranking E1 idéntico en 253 cosenos y posiciones. RSS observado 4,63 → 2,31 GiB. Pared 26,460 → 32,666 s | Optimización del cargador y memoria observada en la comparación. Sin igualdad universal de embeddings ni mejora de pared en ese caso. [Fuente](../05_experimentos/DialogueVPR/README.md#hist-dq-e2-functional-validation) |
| Piloto E0–E3 | E0–E3 Jaccard@10 = 0,3333, distancia entre centros Top-1 = 354,13 m | Resultado descriptivo. Una Q1 humana, dos respuestas asistidas e intervenciones con Q2 y Q3. [Fuente](../05_experimentos/DialogueVPR/README.md#hist-dq-e3-functional-closure) |
| H33 | B con 2.800 tokens visuales; Q1 válida y una respuesta humana. E1–E3 y Batch pendientes | Validación funcional parcial. Dos fallos de fidelidad y dos paradas de la ruta nativa. E0 español introduce un cambio lingüístico en cualquier futura comparación con E1 cartográfico. [Fuente](../05_experimentos/DialogueVPR/README.md#hist-dq-development-flexible-batch) |
| H26, campaña funcional autónoma | Qwen E0 admitido, CLIP 125/300. CT2L E0 recuperado tras limitar la transferencia CUDA a la torre textual. 253 candidatos y Top-50 persistidos | DQ-Pilot 8/1 completó visión y se detuvo durante prefill, antes de emitir Q1. Chromium recuperó el estado terminal por SSE y mostró el Top-10. [Fuente](../../docs/EXPERIMENTS.md#dq-pilot-q1-de-h26-con-paralelismo-81) |

**Tablas para el cuerpo principal.** Una tabla breve de perfiles A/B/C2/C, con estado y tipo de medida. Una tabla de alcance de validación con columnas piloto integrado, H33 y objetivo futuro. La tabla de latencias puede limitarse a TTFT, cola de decodificación, generación y volumen de tokens para Q2/conciso y A/B. Usar ND para el dato ausente y una marca explícita para un tiempo parcial. [Tablas completas](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-6-dq-pilot-en-cpu-y-control-de-salida).

## Fórmulas para métodos y anexos

- **Descripción acumulada.** $D_i = D_0 \oplus B_1 \oplus \cdots \oplus B_i$, con $D_0$ como base revisada y $B_j$ como bloque del turno. $\oplus$ concatena unidades activas y aplica sustituciones explícitas, conservando historial y fuente. El encoder vuelve a codificar $D_i$ completo. [Contrato por bloques](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-11-qwen-textual-y-acumulación).
- **Recuperación exhaustiva.** Con embeddings normalizados, $s(c; D_i)=\widehat{f_t(D_i)}^\top\widehat{f_v(c)}$. Orden descendente de coseno, con desempate estable del runtime. El coseno es una puntuación de similitud. [Runtime y equivalencia](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-12-optimización-de-crosstext2loc).
- **Solape de resultados.** $J_k(R_i,R_j)=|T_k(R_i)\cap T_k(R_j)|/|T_k(R_i)\cup T_k(R_j)|$. En el piloto, la distancia Top-1 compara los centros de las dos celdas en sus respectivos rankings. Ambas métricas se pueden usar sin GT. [Piloto](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-14-piloto-integrado-e0e3).
- **Geometría y coste visual.** Para un cuadrado de lado 50 m, usar $d_\mathrm{pol}=\sqrt{\max(|x-x_c|-25,0)^2+\max(|y-y_c|-25,0)^2}$. El criterio exterior incluye área positiva de intersección celda–cono. El conteo visual del grid fusionado es $\sum t h w/s^2$ para fusión espacial $s$, verificado con el processor. [Selector y entrada](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-8-selección-espacial-y-calidad).
- **Latencia y supervisión, en anexo.** Registrar $T_\mathrm{cola}=T_\mathrm{gen}-TTFT$, tasa $(n-1)/T_\mathrm{cola}$ para $n$ tokens y, con unidades homogéneas, $\Delta PSI/\Delta t$. Para reclaim, páginas por tamaño de página, registrando escaneadas y recuperadas por separado. [Guardas y telemetría](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-13-guardas-y-telemetría).

## Figuras TikZ recomendadas

| Ubicación | Figura | Composición y mensaje |
|---|---|---|
| Principal | Arquitectura general y flujo Flexible | Un solo diagrama con descripción y pregunta a la izquierda, sesión y supervisor al centro y Qwen, CT2L y DQ-Pilot secuenciales. Flecha de retorno del ranking a la siguiente ronda. OSM y reranker futuros con trazo discontinuo. |
| Principal | Flexible frente a Batch | Dos carriles con E0 común, tres turnos y puntos de recuperación. Marcar Batch como pendiente de evaluación real, sin asignarle una latencia estimada. |
| Principal | Selección espacial cámara–celda | Tres paneles con el mismo cuadrado. Cámara interior, cámara exterior hacia la celda con solape sombreado y cámara exterior en sentido contrario. Etiquetar los 90° como apertura hipotética y dejar visibilidad real como comprobación aparte. |
| Principal | Coste de perfiles y latencias | Barras para A/B de visuales y TTFT/cola, con escalas separadas. C2/C como tiempos hasta STOP o en un recuadro específico. Incluir el estado de A. |
| Anexo | Ciclo de workers y secuencia | Carriles FastAPI, supervisor, StageLease y worker. Sellar, autorizar, reclamar, armar, ejecutar, registrar y liberar. Rama de reconciliación y diferencia entre salida nativa y terminal. |
| Anexo | Despliegue | Nginx, FastAPI y MapLibre/SSE, snapshot y almacenamiento privado, worker CPU o CUDA, cgroups y zona de artefactos. Distinguir MVP actual de integración pendiente. |
| Anexo | Construcción Top-10 y entrada multimodal | Ranking, selector y diez pares candidato/medio, manifiesto, processor y tensores. Vista de contacto solo en el carril de revisión. Usar diagramas abstractos y no mostrar las fotos de H33. |
| Anexo | Acumulación textual y presupuesto | Base, bloques por turno, revisión por hash, sustitución de una unidad y re-encode completo. Caja CLIP de 300 posiciones. |
| Anexo | Telemetría y evolución experimental | Línea de fases Qwen y escala separada para PSI, reclaim y cgroup. Línea temporal de G0/G1, CPU y perfiles con estados real, offline y STOP. Eliminar escalas comunes si mezclan métricas incompatibles. |

## Afirmaciones y límites

**Sostenibles.** Se implementó una transferencia zero-shot del generador oficial a paneles de Madrid. Se completó el piloto funcional E0–E3 con procedencia auditada. Se implementó el diseño de bloques y se validó offline. El perfil B produjo preguntas en CPU y amplió cobertura respecto de A. La carga directa reprodujo un ranking E1 concreto. Las guardas permitieron conservar artefactos y recuperar la custodia tras interrupciones.

**Pendientes.** Mejora de exactitud geográfica, superioridad de Flexible frente a Batch, calidad discriminativa en cohorte, validación completa de H33 y ejecución estable de Qwen por bloques de extremo a extremo. También quedan pendientes la equivalencia general de cargadores, la validación de memoria con residencia y la integración definitiva en el MVP. El VLM final y el verificador OSM geométrico son trabajos posteriores.

**Amenazas a la validez.** Un recorrido integrado con intervenciones y dos respuestas asistidas. H33 con testigo único, posible efecto de orden si se completa Batch y cambio de variante lingüística entre rondas. Diferencias simultáneas de resolución y cobertura en las comparaciones visuales. Métricas de memoria con ámbitos distintos, señales globales sin atribución causal y tiempos parciales en STOP. La orientación de una cámara describe su captura y la geometría aproxima compatibilidad, con incertidumbre por perspectiva y oclusiones. En un futuro estudio, congelar protocolos y rankings antes de GT y reportar tanto fallos técnicos como cobertura de consultas. [Límites y evaluación](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-17-evaluación-y-trabajo-futuro).

## Material de anexo y continuación

Reservar para anexos el catálogo de intentos G0/G1 y variantes pinned, detalle de bytes y páginas, umbrales de guardas, tablas completas de E0–E3, reglas de calidad I20/dHash, prompts y validadores, procedencia documental, hashes y configuración de despliegue. Mantener en almacenamiento privado los JPEG, candidatos, literales y terminales completos. El siguiente desarrollo puede seguir el plan FastAPI–supervisor–SSE con fixtures y terminales archivados, seguido de validación funcional autorizada y verificación OSM/reranker. [Catálogo](../05_experimentos/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_evidence_catalog) · [Plan mínimo de integración](../04_integracion_ia/DialogueVPR/README.md#04-integracion-ia-dialoguevpr_technical_report-16-matriz-de-estado-e-integración).

## Reserva y alcance de la validación

En cada ronda se ordenan los M candidatos por similitud coseno y se
conservan los 50 primeros. El panel de preguntas y la vista final tienen
diez candidatos cada uno. OSM y Qwen3-VL-8B recibirán los mismos 50 IDs.
Atlas v3 justifica la elección para el TFG. El comportamiento geográfico
de la integración queda pendiente de evaluación.
[Configuración y evidencia](../../docs/TFG_COMPLETION_ROADMAP.md#configuración-definitiva-de-la-reserva-y-orden-de-cierre).

Reservar una fila para el piloto autónomo con salida efectiva, revisión
semántica, latencia, postflight y respuestas humanas incorporadas.
