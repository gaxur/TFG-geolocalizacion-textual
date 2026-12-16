# Verificador geométrico OSM en la memoria del TFG

Propuesta de redacción y material de incorporación. El [informe técnico](../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier)
conserva el método completo y el [catálogo de evidencias](../05_experimentos/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier_evidence_catalog)
permite contrastar cifras y afirmaciones. Se sigue la distribución editorial
de la [síntesis de DialogueVPR del repositorio hermano](DIALOGUEVPR_THESIS_SYNTHESIS.md).

## A. Texto recomendado para el cuerpo principal

CrossText2Loc (CT2L) ordena celdas candidatas mediante la similitud entre
la descripción y una imagen cartográfica. La selección de capas, el
estilo y el remuestreo del raster pueden ocultar detalles relevantes. Como
aportación propia, se implementó un verificador geométrico de las
observaciones explícitas de la descripción y de las respuestas humanas de
DialogueVPR sobre los objetos del mapa. El verificador examina toda la
reserva de candidatos y conserva los rankings de entrada.

El método reutiliza la cuadrícula F1, el snapshot Overpass F2 del 6 de octubre
de 2026 y la normalización geométrica F3. Proyecta las geometrías en
EPSG:25830 e indexa los objetos asociables con STRtree. Las imágenes
empleadas por CT2L y las teselas del frontend derivan del extracto Geofabrik
F4 del 14 de octubre. La identidad se conserva para cada fuente. El
análisis métrico usa el polígono de la celda y las geometrías de los objetos,
por lo que distingue la distancia del centro y la distancia mínima a la celda.

Cada restricción recibe un resultado de soporte, contradicción o
indeterminación. La prueba individual determina si la celda admite una
posición compatible, mientras que la prueba conjunta busca un testigo
que satisfaga las restricciones posicionales consideradas y preserve el
mismo objeto para cada referencia compartida. La falta de cartografía
suficiente da lugar a indeterminación. La cobertura desigual de etiquetas
y la diferencia temporal entre fuentes limitan la interpretación.

La admisión reutiliza F5.3 revisado cuando coincide con los literales del
diálogo y ofrece una regla acotada en E0. Las observaciones descartadas o
sustituidas se conservan en el historial. Los claims repetidos se agrupan
y cada candidato recibe una puntuación OSM independiente del coseno
original. Una política experimental puede ajustar el orden de la reserva
con ambos scores, con un requisito de cobertura y conservación del orden
de entrada ante una señal nula o uniforme. La integración offline vincula
los resultados y manifiestos de DialogueVPR con un contrato para una
futura verificación visual con Qwen3-VL-8B.

La comprobación en CPU abarcó geometrías sintéticas, manifiestos locales
y estados terminales E0–E3. Los ensayos sintéticos comprueban la lógica
de los cambios de orden. La fidelidad de las evidencias en diálogos
nuevos y el efecto geográfico exigen un piloto y una evaluación independiente.

## B. Desarrollo técnico ampliado para anexos

### B.1. Distancias y predicados

```latex
\begin{align}
d(G,H) &= \min_{x\in G,\,y\in H}\|x-y\|_2,\\
d_{\min}(c,G)&=d(C_c,G),&
d_{\mathrm{centro}}(c,G)&=d(\{p_c\},G).
\end{align}
```

`G` y `H` son geometrías no vacías en EPSG:25830. `C_c` es el polígono
de la celda `c` y `p_c` su centro representativo. El mínimo puede
alcanzarse en el borde. Las tres distancias se expresan en metros.
STRtree y los selectores limitan los objetos sometidos a la comprobación.

```latex
\begin{align}
I_{\mathrm{dentro}}(c,G)
 &= \mathbf{1}\{\operatorname{int}(C_c)\cap\operatorname{int}(G)\ne\varnothing\},\\
I_{\mathrm{fuera}}(c,G)
 &= \mathbf{1}\{C_c\setminus G\ne\varnothing\},\\
I_{\mathrm{interseccion}}(c,G)
 &= \mathbf{1}\{C_c\cap G\ne\varnothing\}.
\end{align}
```

`I` indica el cumplimiento geométrico. Para dentro y fuera se requiere
un área válida `G`. Fuera exige un referente identificado. La primera
expresión corresponde al patrón DE-9IM `T********` y la tercera incluye
contacto de borde. Con un objeto sujeto `H` se usan, respectivamente,
cobertura de `H` por `G`, disjunción e intersección. Un predicado falso
produce contradicción solo bajo las condiciones de identidad y geometría
de su comprobación.

```latex
\begin{align}
I_{\mathrm{cerca}}(c,G;h)&=\mathbf{1}\{d_{\min}(c,G)\le h\},\\
M_{c,G}&=\max_{p\in\{p_c\}\cup\mathcal V(C_c)}d(\{p\},G),\\
U_{c,G}&=\max_{v\in\mathcal V(C_c)}\|v-y_*\|_2,
& y_*&\in\arg\min_{y\in G}\|p_c-y\|_2.
\end{align}
```

`h` es un umbral explícito de proximidad no negativo. `M` es la mayor
distancia muestreada en el centro y los vértices exteriores `V`. `U` es
una cota superior para cualquier punto de la celda y usa el punto fijo
`y_*`, situado en `G` y más próximo al centro. Para una banda `[l,h]`,
con `0 ≤ l ≤ h`, la continuidad de la distancia en la celda conectada
certifica los valores entre `d_min` y `M`. La banda queda excluida
si `d_min > h` o `U < l`. Si no hay testigo ni exclusión demostrable,
se conserva la indeterminación. Entre dos objetos se comprueba solo
su distancia mínima frente a la banda. Para los demás predicados usar
la [tabla técnica](../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier-predicados-y-abstención).

### B.2. Compatibilidad conjunta y superficie de búsqueda

```latex
\begin{align}
R_{jb}^{\rm metr}&=\{p:\ell_j\le d(\{p\},G_{jb})\le h_j\},\\
S_b&=C_c\cap\bigcap_{j=1}^{m}R_{jb},
& S&=\bigcup_{b\in\mathcal B} S_b,\\
\widehat S_b&=C_c\cap\bigcap_{j=1}^{m}\widehat R_{jb},
& S^+_b&=C_c\cap\bigcap_{j=1}^{m}R^+_{jb}.
\end{align}
```

`j` recorre las `m` restricciones posicionales y `b` una asignación
de referentes coherente en `B`. Una entidad compartida conserva el
mismo ID OSM. `G_jb` es la geometría, `[ℓ_j,h_j]` la banda y `R_jb`
la región del predicado exacto. `S_b` y `S` definen la factibilidad.
La implementación busca testigos en aproximaciones `R̂_jb` y usa las
envolventes `R⁺_jb` para exclusión. En las bandas se buscan testigos
mediante diferencias de buffers y la envolvente usa la bbox ampliada.
Cuando `h_j=0` se usa la geometría directamente. Dentro y fuera
comprueban al testigo con el predicado estricto, incluso si una región
calculada incluye el borde. Se exigen dos restricciones evaluables y
se limita el producto de opciones, con 256 como límite computacional
por defecto.

```latex
\begin{equation}
f_{\mathrm{busq}}(c)=\min\!\left(1,
\frac{\operatorname{area}\!\left(
 \bigcup_{b\in\mathcal B:\,S_b^+\ne\varnothing}\widehat S_b\right)}
{\operatorname{area}(C_c)}\right).
\end{equation}
```

`f_busq` es la fracción de superficie de búsqueda. Es cero si la
búsqueda se recorrió sin envolventes no vacías y queda indefinida en
salidas tempranas como el límite de combinaciones. Una línea o un punto
pueden aportar un testigo con área cero. Hay soporte si se verifica un
punto con todos los predicados originales y quedan cero restricciones
pendientes. La contradicción exige que hubiera una asignación coherente,
que todos los referentes estén anclados, que sus envolventes resulten
vacías y que no queden restricciones pendientes. Esta superficie es
un diagnóstico geométrico.

### B.3. Agregación, cobertura y orden

```latex
\begin{align}
a_j &= w_j\,r_j\,s_j\,f^{\mathrm{ext}}_j\,f^{\mathrm{osm}}_j\,z_j,\\
u_j(c) &= a_j
\begin{cases}
k_j(c), & \text{soporte},\\
-\lambda_j, & \text{contradicción con política firmada},\\
0, & \text{en otro caso}.
\end{cases}
\end{align}
```

`a_j` es la masa de la evidencia `j`. Sus factores, entre cero y uno,
son peso base `w_j`, relevancia `r_j`, especificidad `s_j`, fiabilidad
de extracción `f_ext`, fiabilidad cartográfica `f_osm` y poder
discriminativo `z_j`. `u_j(c)` es la contribución bruta, `k_j` la
intensidad del soporte y `λ_j` la penalización configurable entre cero
y uno, con valor por defecto cero. La señal conjunta puede tener masa
propia y usa intensidad unitaria cuando está respaldada.

```latex
\begin{align}
J_j(c)&=[d_{\min},M]\cap[\ell_j,h_j],\\
k_j(c)&=
\begin{cases}
1, & \text{sin distancia preferida o sin distancia mínima},\\
0, & J_j(c)=\varnothing,\\
\max\bigl(0,1-d(\{d_j^*\},J_j(c))/\sigma_j\bigr),
   & \text{en otro caso}.
\end{cases}
\end{align}
```

`J_j` aplica el recorte si se declara banda. Para objetos se usa
`M=d_min`. `d_j^*` es la distancia preferida y `σ_j>0` la escala
del decaimiento, ambos en metros. La distancia a un intervalo mide
hasta su punto más próximo. Se aplica a evidencias respaldadas con
regla continua. En los demás casos de soporte se usa intensidad unitaria.

```latex
\begin{align}
D&=\sum_g\max_{j\in g}a_j,\\
V_g(c)&=\{j\in g:a_j>0,\ e_j(c)\in\{\mathrm{S},\mathrm{C}\}\},\\
\mathcal H(c)&=\{g:V_g(c)\ne\varnothing,\
                  |\{e_j(c):j\in V_g(c)\}|=1\},\\
j_g(c)&=\operatorname*{arg\,max}_{j\in V_g(c)}
                         (|u_j(c)|,a_j,-i_j),\qquad g\in\mathcal H(c),\\
S_{\mathrm{OSM}}(c)&=\frac{\sum_{g\in\mathcal H(c)}u_{j_g(c)}(c)}{D},\\
q(c)&=\min\!\left(1,
             \frac{\sum_{g\in\mathcal H(c)}\max_{j\in V_g(c)}a_j}{D}\right).
\end{align}
```

`g` es un grupo por firma o etiqueta explícita, `i_j` el orden de entrada
y `e_j` el resultado de la verificación. `V_g` selecciona evidencias con
masa positiva y resultado determinado. `H` excluye grupos vacíos
y grupos con soporte y contradicción, incluso si la penalización es
cero. En el grupo homogéneo gana la mayor magnitud, después la mayor
masa y después la primera evidencia en entrada. `D` se comparte en
la consulta. La cobertura `q` usa la mayor masa determinada del grupo,
que puede pertenecer a una evidencia distinta de la ganadora. Con
`D=0`, `q` y `S_OSM` están indefinidos. Se conservan las contribuciones
positivas y negativas seleccionadas por separado.

```latex
\begin{align}
s_{\mathrm{CT2L}}(c)&=
\begin{cases}
\displaystyle\frac{\rho_c-\rho_{\min}}{\rho_{\max}-\rho_{\min}},
               &\rho_{\max}\ne\rho_{\min},\\
0.5, &\rho_{\max}=\rho_{\min},
\end{cases}\\
A(c)&=
\begin{cases}
\beta_{\rm OSM}S_{\rm OSM}(c),& q(c)\text{ definido y }q(c)\ge q_{\min},\\
0,&\text{en otro caso},
\end{cases}\\
S_{\rm combinado}(c)&=s_{\mathrm{CT2L}}(c)+A(c).
\end{align}
```

`ρ_c` es el coseno inalterado del ranking inmediatamente anterior, y
sus extremos corresponden a los miembros de la reserva presentes en
ese ranking. Se preserva por separado el ranking CT2L original cuando
se suministra. `β_OSM≥0` controla la influencia, `q_min` fija la
cobertura mínima y `A` es el ajuste efectivo. Pesos, penalizaciones,
cobertura, preferencias métricas y `β_OSM` requieren calibración.

```latex
\begin{equation}
\operatorname{orden}(L,\mathcal R)=
\begin{cases}
L, & \mathcal R\not\subseteq\operatorname{ids}(L),\\
L, & A\equiv 0,\\
L, & |\{A(c):c\in\mathcal U\}|=1,\\
\operatorname{reinsertar}(L,\operatorname{ord}_{-S_{\rm combinado}}
                      (L|_{\mathcal R})), & \text{en otro caso}.
\end{cases}
\end{equation}
```

`L` es el orden previo, `R` la reserva persistente y `U` los miembros
de ambos. `A≡0` incluye el conjunto vacío. Las condiciones de fallback
se comprueban en el orden mostrado. `L|_R` es la subsecuencia que
pertenece a la reserva y la función de reinserción escribe su nueva
permutación en los mismos puestos. El signo menos representa orden
descendente. La operación es estable en empates y mantiene fijas las
posiciones ajenas a la reserva. El último ranking y sus cosenos se
preservan íntegros. La política anterior `AggregationPolicy` suma pesos
firmados explícitos por claim y solo permuta puestos con score OSM.

## C. Evaluación y protocolo experimental

Preparar dos sesiones autorizadas de desarrollo por estado E0–E3 con
descripciones nuevas ausentes de F5.3. Revisar spans, referentes,
incertidumbre, correcciones y testigos. Congelar ranking, reserva,
evidencias y cartografía antes de comparar `β_OSM=0` con un valor
positivo predeclarado. Medir cobertura, contradicciones, promociones,
degradaciones, entradas y salidas del Top‑10, fallback y latencia.
Si falta cobertura, ensayar aparte una extracción estructurada al
cierre. La evaluación de Recall@K, GeoRecall@K y error Top-1 con GT
requiere un protocolo independiente.

## D. Resultados disponibles

El perfil operativo conserva la reserva Top-50, el panel Top-10
y la salida Top-10. El gate ordinario mantiene `beta=0.1` y
`lambda=0`. La compatibilidad comprobada y su procedencia se
conservan junto al ranking. La falta de datos puede producir
fallback exacto. Los elementos con evidencia OSM ya contabilizada
se excluyen de la suma visual duplicada. El Top-10 de desarrollo
se puede describir sin referencia geográfica y la evaluación de
exactitud continúa ligada a la calibración y a los expedientes.
[Perfil vigente y fallback](../04_integracion_ia/Infraestructura/README.md#04-integracion-ia-perfil_comun_y_reproduccion) ·
[Protocolo de evaluación](../05_experimentos/PHASE5_GEOGRAPHIC_EVALUATION.md).

| Evidencia | Resultado documentado |
|---|---|
| Suite de geometría y contratos | 113 pruebas y 35 subpruebas aprobadas en CPU. Dos omisiones por artefactos históricos v4 ausentes. |
| Suite selectiva de admisión | 28 aprobadas en otra ejecución. 35 fuera del filtro. XML pequeño sintético, manifiestos locales y fixtures E0–E3. |
| F5.3b histórico | 30 dictámenes y 30 hashes de prompt reproducidos. 15 aceptados y 15 rechazados. Cinco aceptados vacíos. |
| Ejemplo de doce candidatos | c02 de 2.º a 1.º, c01 de 1.º a 2.º y c12 de 12.º a 10.º con `β=0,35`. |

Las ejecuciones de pruebas se solapan y se citan por separado. La
[tabla completa](../04_integracion_ia/Refinamiento/Verificador_OSM/README.md#04-integracion-ia-osm_geometry_verifier-ejemplo-sintético-reproducible)
contiene los scores y contribuciones sintéticas.

## E. Limitaciones y trabajo futuro

La regla determinista tiene alcance reducido y la otra vía necesita una
extracción compatible y revisada. Los aliases, las diferencias temporales
de fuentes, las etiquetas ausentes y las relaciones incompletas reducen
la cobertura. La celda representa un conjunto de posiciones y la
superficie de búsqueda es aproximada. Quedan pendientes la fidelidad en
diálogos nuevos, la calibración, la activación en el MVP, la combinación
visual y la estimación de precisión geográfica.

## F. Figuras, tablas y fórmulas recomendadas

| Ubicación | Figura o tabla | Material |
|---|---|---|
| Cuerpo | Fuentes, arquitectura y entrega visual | `\OSMFuenteArquitectura`. |
| Cuerpo | Distancias y prueba conjunta | `\OSMGeometriaObservador`. Dos paneles sintéticos. |
| Anexo | Clasificación y valoración de evidencias | `\OSMFlujoEvidencia`. |
| Anexo | Reranking y fallback | `\OSMEjemploReranking`. |
| Anexo | Predicados, etiquetas y auditoría F5.3 | Tablas completas del informe con denominadores. |

El [código TikZ](../../docs/OSM_GEOMETRY_VERIFIER_TIKZ.tex) usa la paleta y las
bibliotecas ya declaradas en [config.tex](../../latex-memory/config.tex).
En el cuerpo caben la distancia de celda, una expresión de factibilidad
y la combinación de scores. Deduplicación, cobertura, parámetros y
fallback formal quedan para anexos.

## G. Instrucciones para incorporar a LaTeX

Presupuesto editorial propuesto para OSM de 600–800 palabras en el
cuerpo, sujeto a la tipología aprobada y al espacio del resto del
trabajo. Para tipo B, EINA indica una extensión orientativa de 20 páginas
o un máximo de 10.000 palabras, excluyendo índices, resumen y bibliografía.
Los anexos admiten el desarrollo técnico. Conservar la declaración de uso
de IA y citar las figuras, tablas y ecuaciones que se incorporen. [Anexo IV de EINA](https://eina.unizar.es/sites/eina/files/archivos/General/normativa/AnexosTFE/anexo_iv_instrucciones_tfg_tfm_eina.pdf) · [Fuentes de la memoria](../../latex-memory/recursos/FUENTES.md).

El [prompt de incorporación](../../docs/OSM_GEOMETRY_VERIFIER_LATEX_PROMPT.md)
ubica el texto A, las fórmulas B y los fragmentos de figura por capítulo.
En este cierre todo el material permanece fuera del árbol de la memoria.
