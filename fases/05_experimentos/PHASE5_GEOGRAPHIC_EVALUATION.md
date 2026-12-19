# F5.4: Ground Truth de Madrid y evaluación geográfica

## Protocolo factorial definitivo

**Actualización del 19 de diciembre de 2026.** El titular elige las ubicaciones y revisa personalmente las 50 descripciones sobre fotos exteriores reales. Se distingue la redacción sin asistencia de la asistida por ChatGPT. Las respuestas automáticas del observador se identifican como simuladas. El permiso de noviembre para generar textos permanece como antecedente y no cambia la separación de las seis calibraciones. La [elección personal](../../docs/DECISIONS.md#2026-12-19--elección-personal-y-preguntas-propias-en-campaña) prevalece sobre las instrucciones históricas de selección y autoría para la cohorte oficial.

El diseño aprobado utiliza **50 descripciones de 50 ubicaciones independientes**,
una por ubicación. Cada texto se reutiliza en las ocho variantes de un diseño
factorial completo 2³, para 50 pruebas por variante y **400 ejecuciones**.
Qwen textual y CrossText2Loc son obligatorios. Los factores ON/OFF son
DialogueVPR iterativo Flexible, verificador OSM y VLM. El orden de los módulos
activos es DialogueVPR → OSM → VLM después de Qwen y CT2L E0. La recuperación
CT2L es exhaustiva sobre la galería ampliada de 50 m y conserva los cosenos.
La reserva es N = 50 y ambos cortes son K_dialogue = 10 y K_output = 10.

| Región | Cortas | Medias | Largas | Total |
|---|---:|---:|---:|---:|
| Centro de Madrid | 8 | 9 | 8 | 25 |
| Parque del Retiro | 8 | 9 | 8 | 25 |
| Total | 16 | 18 | 16 | 50 |

El reparto está confirmado. Los criterios de longitud se cierran antes de
redactar las descripciones definitivas. Las 400 filas sintéticas verifican el producto
cartesiano y el emparejamiento. La independencia geográfica y de procedencia se
comprobará en la cohorte definitiva. Los límites de inclusión, el tratamiento
de fallos y la política de reutilización se fijarán antes de ejecutar.

La evaluación usa un **observador simulado informado por evidencias de
referencia**. De los 400 recorridos, 200 activan DialogueVPR y pueden consumir hasta
600 respuestas de Codex. El custodio vincula el expediente de observación a la
referencia real antes de la campaña. El recuperador y los módulos de ranking
carecen de acceso a dicha referencia. El evaluador accede al sidecar después
del sellado. [Protocolo del observador](../../docs/FACTORIAL_SIMULATED_OBSERVER.md).

Se informarán Recall@K, GeoRecall@K, errores geográficos y cobertura de reserva,
junto con fallos, disponibilidad fotográfica y latencia por módulo. Los
contrastes usan 50 bloques pareados por ubicación y registran efectos de los
tres factores e interacciones. Las 400 filas no son observaciones independientes
entre sí. La campaña definitiva y cualquier apertura de referencias selladas
requieren autorización expresa. La auditoría de la documentación técnica
de las seis fases es una condición previa a solicitar esa autorización.
[Contratos del factorial](../../docs/TFG_COMPLETION_ROADMAP.md#interfaces-para-el-factorial-definitivo) ·
[Auditoría documental](../../docs/TFG_COMPLETION_ROADMAP.md#auditoría-documental-obligatoria-antes-de-la-campaña).

### Efectos factoriales por ubicación

El evaluador comprueba las ocho combinaciones ON/OFF de cada una de las
50 ubicaciones antes de abrir las referencias. Calcula los tres efectos
principales, las tres interacciones dobles y la interacción triple para
Recall@1/5/10 y GeoRecall@1/5/10 en cada umbral. El informe sellado
`evaluation.json` conserva esos valores en `factorial_effects`.
[Evaluador](../../src/tfg_phase0/factorial_execution.py) ·
[Comprobación sintética](Evaluacion_factorial/tests/test_factorial_execution.py).

En cada ubicación se codifica OFF como −1 y ON como +1. El contraste
es la media de los cuatro resultados con signo positivo menos la media
de los cuatro con signo negativo. Para una interacción, el signo de
cada variante es el producto de los signos de los factores incluidos.
El resultado es la media de los contrastes por ubicación, expresada
como diferencia de proporciones. Multiplicar por 100 da puntos
porcentuales. El informe incluye el denominador de cada contraste.
[Convención de signos y estimación del efecto](https://itl.nist.gov/div898/handbook/pri/section5/pri597.htm).

Los cierres técnicos o por cobertura cuentan como cero en la métrica
para la variante correspondiente. Las referencias de borde o con
precisión insuficiente quedan fuera de Recall exacto junto con su
bloque completo y se conservan en GeoRecall. Una métrica sin bloques
elegibles devuelve `effect: null` y `n: 0`. Estos valores estiman efectos
descriptivos en la cohorte. Para calcularlos a partir de una campaña
ya evaluada, conservar su cierre sellado y generar la versión ampliada
en otro directorio de informe.

<a id="admisión-de-referencias-y-textos-sintéticos"></a>

### Admisión de referencias y descripciones del titular

1. Conservar el marco y sus reservas con semilla 20261129 como propuestas. El titular puede elegir otro lugar dentro del ámbito y de la banda fijada. Registrar el origen y los descartes antes de ver resultados. La selección personal por cuotas puede favorecer lugares fotografiados y con metadatos aprovechables. No atribuirle representatividad aleatoria. Exigir exterior peatonal, procedencia autorizada, perspectiva independiente y 100 m tras restar ambos radios entre cámaras y respecto al desarrollo y la calibración. Mantener el GT fuera de la inferencia.
2. Se conservan URL o identificador original, autor, licencia, fecha,
   posición de cámara, orientación si consta, metadatos originales, hash
   SHA-256 por activo y procedencia. La posición objetivo es la de la
   cámara. La incertidumbre debe acreditarse hasta 25 m. El EXIF aporta
   una estimación del dispositivo. Si no basta, reconstruir y justificar
   la incertidumbre con referencias fijas, ortofotografía y comprobaciones
   cartográficas. Se retiene como pendiente o no elegible toda referencia
   insuficiente. Las fotos complementarias deben sostener afirmaciones
   observables desde el mismo punto y en la fecha aplicable.
3. El titular revisa el literal español a partir de la vista autorizada, sin resultados, coordenadas ni pistas del mapa. Los nombres propios solo entran por rótulos legibles en la escena. Registrar por versión la asistencia de redacción, revisión personal, autoría de foto, pruebas, huellas, fecha, palabras, tokens y soporte de cada afirmación. Declarar el posible efecto del estilo asistido. Separar las autorizaciones para originales, revisión, proveedor y publicación.
   El relato puede describir una parte de la escena. Antes de recibir preguntas, preparar por separado hechos adicionales verificables en la misma vista y enlazarlos a la evidencia autorizada. Las notas del titular no prueban la presencia de un elemento. Conservar la incertidumbre sobre funciones o identidades sin señal concluyente. Si cambia la foto, revisar de nuevo el texto y reconstruir los hechos. DQ-Pilot formula las preguntas solo en ejecución.
4. Las bandas son 25–45, 55–85 y 100–140 palabras, contadas por separación
   mediante espacios. Comprobar con el tokenizer real de CrossText2Loc el
   límite de 300 tokens incluidos inicio y fin, antes de sellar. Conservar
   el texto original de la consulta. Aplicar el control de CT2L al texto
   exacto que entreguen Qwen E0 y los turnos E1–E3 antes de recuperaciones
   comparables, registrando recuento y truncamiento según la política
   congelada. Tras observar rankings el texto queda fijo.
5. Se cotejan metadatos, cartografía, procedencia y licencia, soporte visual,
   duplicados e incertidumbre. El titular actúa como custodio y cumple la
   revisión personal final de referencia y texto antes de sellar. La falta
   de una segunda revisión humana se declara como limitación. Las
   comprobaciones automáticas se registran con su método y alcance.

### Piloto propuesto de campo y gabinete por región

El titular autorizó el piloto de dos pares el 9 de diciembre de 2026. Se prevé una parada de
campo en Centro y una en Retiro. Un testigo local designado puede hacer
ambas y evitar el desplazamiento del titular. Cada parada aporta una referencia de
comprobación para un expediente remoto de la misma escena, de modo que
se pueda medir el desacuerdo sin repetir el desplazamiento. Los dos
pares quedarían en una partición de piloto independiente. Su selección
debe excluir ubicaciones de desarrollo, calibración y evaluación, con
la separación vigente de 100 m. La propuesta permite reutilizar las
hojas de marcado de calibración como formato para la toma de datos.

1. **Preselección.** Tras la aprobación, el custodio fija por región el
   punto, el activo remoto y las reservas en un orden reproducible antes
   de ver resultados del sistema. Comprueba procedencia, licencia de
   procesamiento, fecha y correspondencia preliminar. El activo remoto
   debe proceder de una captura independiente de la visita y quedar
   vinculado a la pose de cámara. Registra el motivo si un par se declara
   inelegible y usa la siguiente reserva del piloto. El marco sellado
   de las 50 plazas conserva su propio orden.
2. **Campo.** En cada parada, el testigo registra una lectura GNSS
   original con fecha, WGS84 y estimación horizontal, identifica el punto
   de toma con un elemento fijo, captura una vista original amplia desde
   allí y anota acimut y referencia al norte si se usa la orientación.
   Redacta el literal y anota las observaciones verificables desde ese
   punto antes de consultar el expediente de gabinete. Conserva los
   originales en custodia, con su huella y con el método usado para
   contrastar la precisión instrumental.
3. **Gabinete.** Un operador reconstruye la posición de cámara y, cuando
   resulte necesaria, la orientación y el encuadre. Usa los metadatos del
   original con una fuente geométrica independiente y reserva un control
   fijo visible que no haya intervenido en el ajuste. Documenta fecha,
   correspondencias, incertidumbre horizontal, sensibilidad a la pose y
   posible cambio de escena. La redacción usa la vista saneada de esa
   pose, con fecha aplicable y enunciados vinculados a evidencia visible.
   El operador desconoce la lectura, el literal y los resultados de campo
   hasta congelar su expediente de gabinete. Guarda los hashes y la
   licencia por activo y derivado.
4. **Revisión ciega.** Un revisor humano independiente recibe los dos
   expedientes con orden e identificadores opacos para cotejar soporte,
   perspectiva, incertidumbre y controles de pose. La revisión textual
   usa vistas sin geolocalización y la revisión geométrica accede solo a
   las referencias necesarias. Ambas quedan fuera del ámbito de rankings.
   Tras emitir las dos revisiones, el custodio abre el emparejamiento y
   registra diferencias de posición, encuadre, hechos observables y
   abstenciones. Las propiedades temporales o dependientes de un rumbo
   quedan pendientes si las fuentes no permiten compararlas.
5. **Aceptación propuesta.** Exigir en los dos pares una incertidumbre
   horizontal defendible de hasta 25 m por referencia y una distancia horizontal
   campo–gabinete de hasta 25 m en **cada** par. El custodio calcula la
   distancia entre posiciones de cámara en EPSG:25830 y conserva las dos
   coordenadas originales, su CRS, sus incertidumbres y la compatibilidad
   de los encuadres. Se exige además control
   geométrico reservado dentro de su tolerancia fijada antes del ajuste,
   revisión humana favorable de todas las afirmaciones usadas, y ausencia
   de contradicciones sobre elementos estables. El texto usa una banda del
   protocolo y cumple el límite CT2L de 300 tokens. Se completa la
   comprobación de exclusión fotográfica por origen, ID/secuencia, huellas
   y revisión de derivados para todas las vistas de redacción y respuesta.
   La comparación conserva ambos pares y las discordancias en el acta.

El método recomendado es gabinete primero con visita de excepción.
Dos pares favorables sirven para autorizar una ampliación acotada de
recepción y revisar rendimientos por región. El titular decide por
separado si aprueba esa ampliación. Cada plaza se admite con los mismos
controles de pose, soporte, incertidumbre, licencia y exclusión. Las
visitas se agrupan por región para las referencias que no se resuelvan
con gabinete. Aplicar las reservas del marco en su orden y documentar
exclusiones antes de conocer rankings. La disponibilidad fotográfica
por sí sola no cambia la asignación ni justifica un desplazamiento al
punto de cámara. Si falla un par, revisar el defecto y mantener el
procedimiento presencial para su clase de casos hasta acreditarlo.

La ampliación tiene que conservar 8 cortas, 9 medias y 8 largas en cada
región y 50 expedientes en total. Las seis calibraciones mantienen su
propia recepción, con una corta, una media y una larga por región. La
aceptación de un par carece de efecto sobre el estado de calibración y
de los 50 expedientes. Quedan por confirmar las personas y los puntos bajo custodia. Tras recibir
el acta cotejada, decide si autoriza la ampliación y revisa bajo custodia
cada expediente que vaya a admitirse.
[Selección y recepción](#procedimiento-de-selección-y-recepción-de-la-cohorte-definitiva) ·
[Exclusión fotográfica](#exclusión-de-fotografías-de-referencia).

#### Encargo y responsabilidades provisionales

| Rol | Entrega y acceso |
| --- | --- |
| TESTIGO-01, pendiente de confirmación | Agrupa las dos paradas en una salida. En cada una registra fecha y hora, GNSS WGS84 con precisión reportada, método y lecturas para contrastarla, una vista original amplia con permiso y un hito fijo que identifique la posición de la cámara. Si se usa dirección, anota rumbo y convención de norte. Escribe su literal y sus dudas desde ese punto antes de conocer las fuentes de gabinete. |
| GABINETE-01, instancia independiente de Codex propuesta | Puede preparar procedencia, licencia de cada activo, fecha, huellas, ajuste de pose, control reservado y cota de incertidumbre. Recibe solo los activos de gabinete del piloto en una sesión nueva con acceso restringido efectivo. Conserva el método y entrega el expediente antes de abrir el emparejamiento. El protocolo vigente permite a Codex redactar el literal sintético a partir de la vista saneada y la banda de longitud. Esa redacción usa un contexto separado del expediente geométrico, sin metadatos de posición, mapas ni nombres de archivo reveladores. |
| REVISOR-01, autor del TFG propuesto | Es elegible si una persona o un mecanismo de custodia independiente oculta el emparejamiento y si el autor desconoce los textos y mediciones evaluados, las ubicaciones identificables que comprometan la ceguera y los rankings. Registra su dictamen por expediente con códigos opacos antes de abrir el emparejamiento. Si redactó uno de los textos, preparó su pose o reconoció su procedencia, declara el conflicto y encarga esa revisión a otra persona. |

**Primera entrega del custodio.** Dentro de la cuenta de custodia, asignar dos IDs opacos y una lista de reservas por región en orden fijo, comprobar la separación de 100 m de las particiones previas, la licencia de la vista independiente, la fecha y el acceso al punto. Registrar las huellas antes de la visita. Emitir dos instrucciones privadas, una con los puntos de visita para TESTIGO-01 y otra con los activos independientes para GABINETE-01. Reservar la clave de correspondencia hasta cerrar las revisiones. El permiso del piloto cubre la preparación de estos dos pares. El testigo, los aislamientos de acceso y la revisión requieren confirmación efectiva.

**Opción remota para las 50 plazas.** El titular puede describir una foto propia, cedida o con licencia compatible. Cada toma requiere procedencia, identidad de cámara y fecha contrastadas, incertidumbre justificada de hasta 25 m y separación de la galería. Una foto con medición de campo acreditada puede recibirse a distancia. Reconstruir la posición solo en gabinete es un procedimiento diferente. Sigue pendiente aprobar su ampliación tras el piloto. Las 33 oportunidades archivadas de Centro y las 21 de Retiro con cámara a 25 m o menos solo acreditan proximidad nominal. Hace falta localizar otras fuentes o visitas de excepción en Retiro para cubrir 25. La posición de una fachada conocida o la resolución nominal de una ortofoto resultan insuficientes para certificar la pose del fotógrafo.

Las dos visitas de esta primera comparación aportan la referencia de campo independiente con la que se contrastará la reconstrucción remota. Una toma previa independiente que conserve **la misma información de campo**, incluida la incertidumbre, podría proponerse como sustitución ante custodia. La ampliación exige decisión separada tras los dos pares, con criterios de abstención para oclusión, cambios de escena y geometría insuficiente. Se conserva el reparto 8/9/8 en cada región y se declaran rendimiento y exclusiones completos. El PNOA anual permite contrastar geometría en una fecha compatible. Los levantamientos municipales aportan control planimétrico en EPSG:25830 en las zonas cubiertas. [Ortofotos anuales del IGN](https://pnoa.ign.es/pnoa-imagen/ortofotos-pnoa-anuales) · [Levantamientos del Ayuntamiento de Madrid](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL).

### Exclusión de fotografías de referencia

Antes de las inferencias, el custodio coteja todas las vistas privadas de
redacción y observación de ambas particiones con el inventario candidato.
Registra ID del proveedor, SHA-256, fuente original y secuencia, y revisa
reescalados, recortes y coincidencias perceptuales. Las coincidencias
dudosas se resuelven antes del sello. Las tomas independientes del mismo
entorno son utilizables conforme al protocolo.

Se congela una exclusión global de identificadores de activos y secuencias
propias de las coincidencias, con versión y huella. Al recuperar para
DialogueVPR y VLM, la política filtra antes de formar paneles o gates y
registra la pérdida de cobertura, también para adquisiciones por demanda.
El ejecutor recibe sólo la versión global, sin coordenadas ni vínculo
foto–consulta. El recibo completo queda privado. La comprobación de que
ambos consumidores aplican el mismo filtro es requisito de congelación.
Separar calibración, cohorte definitiva y activos históricos, con
H38–H61 sellado. La cobertura, el posible estilo asistido y el observador
simulado limitan la generalización a peatones reales.

El contrato `atlas-global-photo-exclusion/v1` admite listas planas de pares
proveedor–ID y proveedor–secuencia, URLs de origen, SHA-256 y huellas
perceptuales. El runtime carga la versión con su huella canónica y usa el mismo
filtro para la adquisición ampliada, el panel nativo y las vistas del VLM.
La adquisición comprueba el contenido antes de seleccionarlo. El VLM
revalida selecciones persistidas frente a la exclusión activa. La huella de
luminancia usa 128 bits y distancia Hamming máxima de seis, con seis recortes
fijos que incluyen la imagen completa. El custodio registra además las huellas
exactas de derivados y recortes revisados. La cobertura de la detección
perceptual queda acotada a estas transformaciones y a las huellas predeclaradas.
Las pruebas offline verifican ambas rutas y una selección VLM persistida.
El inventario privado definitivo sigue pendiente de cotejo y sello por el custodio.
[Código del filtro](../../src/tfg_phase0/private_photo_exclusion.py) ·
[Pruebas offline](../../fases/04_integracion_ia/Modulos_comunes/tests/test_private_photo_exclusion.py).

El contraste de ocho apoyos de Commons detectó por contenido los ocho
recortes centrales del 12,5 % por borde, uno de los encuadres del
filtro. Detectó cero recortes centrales del 10 % y cero recortes
desplazados del 10 % horizontal y 5 % vertical al evaluar solo los
bytes, sin identificador del proveedor. El custodio debe cotejar los
derivados conocidos por procedencia y huella exacta y resolver los
recortes de origen incierto antes del sello. El contraste conserva
las huellas de prueba en custodia y la política operativa instalada.
Cotejo de transformaciones (evidencia local).

El contraste auxiliar compara características SIFT recíprocas, ajusta
una transformación de escala uniforme y verifica la correlación en
zonas distribuidas de la imagen. Señaló los 48 derivados conocidos de
los ocho apoyos públicos, incluidos los 16 que el filtro perceptual
había dejado pasar. En 480 pares con otras fuentes, incluidas 18 fotos
públicas de los paneles de desarrollo, no señaló coincidencias. El
ensayo usa derivados sintetizados en memoria y ocho referencias de
origen. Sus señales requieren revisión de procedencia por el custodio.
La exclusión activa mantiene su contrato y parámetros.
Cotejo auxiliar (evidencia local) ·
[SIFT](https://docs.opencv.org/4.13.0/d7/d60/classcv_1_1SIFT.html) ·
[Ajuste de escala uniforme](https://docs.opencv.org/4.13.0/d9/d0c/group__calib3d.html).

#### Generación y sellado en custodia

El esquema operativo está en `PhotoExclusion.load`. El objeto
`atlas-global-photo-exclusion/v1` tiene exactamente seis campos:
`contract`, `asset_ids`, `sequence_ids`, `source_urls`, `sha256` y
`fingerprints`. Los pares usan el proveedor en minúsculas seguido del
ID o la secuencia. Las URLs son de origen HTTPS autorizado. Los SHA-256
usan 64 caracteres hexadecimales en minúsculas y las huellas perceptuales
usan 32. La proyección lleva listas planas sin vínculos entre campos.
[Validador del contrato](../../src/tfg_phase0/private_photo_exclusion.py).

El expediente de Q1 reutiliza E0 y un testigo de desarrollo. El
recibo histórico identifica una fuente textual para las respuestas de
desarrollo. El custodio debe acreditar qué originales y derivados
privados sustentaron el texto o las respuestas y cuáles del fondo
histórico siguen reservados frente a los selectores del piloto. Las
fotos candidatas del panel sirven para el cotejo. Calibración y
evaluación definitiva conservan sus inventarios separados. Para
cruzar ID y secuencia de Mapillary, el piloto cargó
`centro-metadata.json` y `retiro-metadata.json` desde
`.runtime/madrid-expansion-preparation.EaJ8Sk8i/photos`.
[Alcance de la operación](DialogueVPR/README.md#hist-dq-iterative-context-validation).

Para Q1 ya se puede preparar el borrador a partir de los registros
archivados. El preparador toma la foto reservada del testigo histórico,
verifica que coincidan el archivo congelado y el registro del testigo
por SHA-256, incorpora coincidencias exactas acreditadas y coteja las
secuencias con el inventario candidato. El cotejo perceptual histórico
se presenta para revisión. La anotación queda en custodia.
[Preparador de inventario](Calibraciones/scripts/prepare_q1_custody_inventory.py).

Desde la identidad de custodia separada, usar una copia autorizada de
los registros de desarrollo que preserve sus rutas relativas. El
preparador veta UID 1000, que es el ejecutor de la PGX, y exige un
directorio de salida propio y privado. El archivo de entrada conserva
la selección del testigo, la cohorte development, el recibo de cotejo,
los registros congelados de H26–H37, el JPEG de H33 y los metadatos
candidatos de Centro y Retiro en las rutas del preparador. El acceso
se limita a ese archivo y a los registros indicados. La cuenta de
custodia sigue pendiente de acreditación en la PGX.

```bash
/usr/bin/python3 -B -m fases.05_experimentos.Calibraciones.scripts.prepare_q1_custody_inventory \
  --archive-root "$ARCHIVO_DESARROLLO" --custody-dir "$CUSTODIA"
```

La salida queda en `$CUSTODIA/inventario-q1`. Incluye el original
verificado, `inventario-revisado.borrador.json` con las cuatro listas
y `revision-inventario-q1.json` con procedencia, recuentos y
pendientes. Antes de usar el generador, confirmar qué fuentes
visuales adicionales se usaron para la descripción o las respuestas
y qué otras reservas históricas aplica el ámbito. Cuando el borrador
esté completo, conservarlo como `inventario-revisado.json` en su
mismo directorio y usar el procedimiento de generación siguiente.

1. Desde la cuenta de custodia, revisar todas las vistas privadas del
   alcance autorizado y sus coincidencias con el inventario candidato.
   Para este piloto, acreditar que la revisión cubre sus evidencias de
   desarrollo y el fondo de exclusión aplicable a sus selectores. Usar
   el subconjunto autorizado sin abrir H38–H61. Registrar en custodia el
   alcance, la fuente de cada coincidencia, sus derivados y la resolución
   de los casos dudosos. Si falta evidencia de cobertura, el borrador
   queda pendiente de revisión.
2. Preparar `inventario-revisado.json` dentro del directorio privado
   de custodia. Usar exactamente cuatro listas. `photos` contiene las
   rutas relativas de originales y derivados revisados. `asset_ids` y
   `sequence_ids` contienen los pares acreditados con sus equivalentes
   confirmados. `source_urls` contiene las URLs exactas autorizadas para
   el filtro, libres de credenciales y datos de referencia. Usar listas
   vacías para un mecanismo sólo si la revisión acredita que no aporta
   entradas. Conservar la correspondencia y el GT en los recibos privados
   de custodia.
3. Ejecutar el generador desde la cuenta de custodia con acceso al
   repositorio y a Python 3.12 con Pillow 12.2.0, la versión
   comprobada del entorno del piloto. El programa prepara un archivo
   nuevo de modo `0600`, calcula
   huellas con el filtro vigente, valida la proyección y devuelve
   recuentos y dos hashes. El código de salida distingue un borrador
   válido de un veto. [Generador del borrador](../../scripts/build_private_photo_exclusion.py).

   ```bash
   cd $TFG_ROOT
   PYTHON=/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python
   "$PYTHON" -B -c 'import PIL; assert PIL.__version__ == "12.2.0"'
   "$PYTHON" -B scripts/build_private_photo_exclusion.py \
     "$CUSTODIA/inventario-revisado.json" "$CUSTODIA/exclusion-global.borrador.json"
   ```

4. El custodio revisa la cobertura y los recuentos, resuelve cualquier
   imagen sin huella perceptual y registra su aprobación con alcance,
   fecha, SHA-256 canónico y SHA-256 del archivo. El canónico es
   `digest(json.loads(bytes))`: JSON en UTF-8, claves ordenadas,
   separadores compactos, sin escape de Unicode y sin salto final.
   El de archivo toma los bytes exactos. El borrador del generador
   añade un salto final y produce ambos hashes por separado. El
   sello vincula esos mismos bytes a la aprobación registrada fuera
   del JSON. Conservar los bytes aprobados al entregar la proyección.
   [Serialización canónica](../../src/tfg_phase0/append_jsonl_checkpoint.py).
5. Entregar al ejecutor únicamente la proyección aprobada, su SHA-256
   canónico, el SHA-256 del archivo y una constancia de que cubre el
   piloto. El ejecutor verifica el panel antes de preparar la
   autorización. En la sesión autorizada, cargar esa misma proyección
   mediante `ATLAS_PRIVATE_PHOTO_EXCLUSION` y
   `ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256`. Registrar la huella usada por
   DialogueVPR y VLM. Mantener inventarios, vistas privadas y vínculos
   fuera del ejecutor, selectores, informes y Git. El observador recibe
   sólo su expediente permitido y el evaluador consulta GT después de
   congelar los resultados.
   [Configuración del filtro](../../.env.mvp.example) ·
   [Separación de funciones](../../docs/FACTORIAL_SIMULATED_OBSERVER.md).


## Estado y resultado de la auditoría

F5.4 prepara una evaluación geográfica reproducible de las cinco variantes
textuales sobre las galerías completas de 25 m y 50 m. No implementa prefiltrado,
reranking OSM, GOTPR, Street View ni VLM.

La auditoría local no encontró observaciones madrileñas aptas para calcular
precisión:

| Recurso | Observaciones | GT validado | Uso permitido |
|---|---:|---:|---|
| Borrador F4.3 | 3 sondas inglesas | 0 | Pruebas técnicas |
| Fixtures F5.2/F5.3b | Sondas sintéticas/development | 0 | Pruebas de software y estabilidad |
| Observaciones `human_in_situ` | 0 | 0 | Ninguna disponible |

Por tanto no se publican Recall@K, GeoRecall ni errores geográficos de Madrid. La
plantilla materializada informa `geographic_evaluation_ready: false`. No se
inventaron textos, coordenadas ni evidencias para alcanzar 20-30 observaciones.

## Contrato de recopilación

F4.3 continúa siendo la fuente de texto, procedencia, partición y referencia. El
sidecar `f5-ground-truth-dataset-v1` añade evidencia revisada, orientación y
asignación independiente a ambos catálogos. La plantilla está en
[`config/madrid_f54_ground_truth_template.json`](../../config/madrid_f54_ground_truth_template.json)
y el schema en
[`schemas/f5_ground_truth_dataset.schema.json`](../../schemas/f5_ground_truth_dataset.schema.json).

Una observación validada debe cumplir:

- procedencia `human_in_situ` o `existing_dataset` y observación independiente;
- descripción original española sin coordenadas;
- posición WGS84 del observador, no de un objeto mencionado;
- método de captura, precisión reportada y validación independiente;
- al menos una evidencia con referencia lógica, SHA-256 y revisión humana;
- `location_id` y `derivation_group_id` estables;
- asignaciones recalculadas para 25 m y 50 m;
- orientación respaldada por evidencia cuando se declara;
- descripción y ambigüedad revisadas.

Los ficheros de evidencia pueden permanecer fuera de Git. `logical_reference` y
SHA-256 permiten verificar los bytes usados sin publicar fotografías, registros
GNSS ni datos sensibles.

### Formulario de observación

El siguiente bloque contiene marcadores y **no es una observación real**:

```json
{
  "source_query_id": "<query-id-f43>",
  "location_id": "<location-id>",
  "derivation_group_id": "<grupo-común-a-derivados>",
  "partition": "development",
  "description_profile": "complete_observation",
  "comparison_parent_query_id": null,
  "observer_reference": {
    "status": "pending",
    "latitude": null,
    "longitude": null,
    "crs": null,
    "capture_method": null,
    "reported_accuracy_m": null,
    "validation_method": null,
    "evidence": [],
    "review_notes": null
  },
  "orientation": {
    "status": "absent",
    "cardinal": null,
    "bearing_degrees": null,
    "uncertainty_degrees": null,
    "verification_method": null,
    "evidence_ids": [],
    "egocentric_relations_present": false,
    "notes": null
  },
  "catalog_assignments": {"madrid-25m": null, "madrid-50m": null},
  "description_review_status": "pending",
  "limitations": []
}
```

Las referencias pendientes no pueden contener coordenadas parciales, evidencia o
asignaciones. Tras verificar F4.3, las asignaciones se calculan con
`assign_reference()`; no se escriben a mano.

## Posición, celda y candidato

F5.4 distingue cuatro conceptos:

1. **Posición GT:** latitud/longitud real del observador.
2. **Celda GT:** celda F1 cuyo interior contiene el punto con precisión suficiente.
3. **Centro de celda:** coordenada representativa del candidato; puede diferir del observador.
4. **Candidato recuperado:** celda ordenada por CrossText2Loc.

La asignación transforma WGS84 a EPSG:25830. Un punto interior produce
`assigned`; bordes, precisión que alcanza un borde, huecos y puntos exteriores
producen estados distintos. No se sustituye un hueco por la celda más próxima.
25 m y 50 m se calculan por separado y normalmente tienen IDs distintos.

Cobertura del piloto auditada:

| Galería | Candidatos | Celda | Manifest SHA-256 |
|---|---:|---:|---|
| `madrid-25m` | 1.115 | 25 m | `a23d3f3b54958661db76914dff9ff40a3f01a133ee86499fb9e4ddf706a49f11` |
| `madrid-50m` | 253 | 50 m | `ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa` |

Ambas cubren la bbox D004 `40.412..40.420`, `-3.709..-3.699` mediante celdas
completas. Las franjas residuales de la bbox pueden quedar fuera de cobertura.

## Orientación y descripciones

Izquierda, derecha, delante y detrás permanecen egocéntricas. Solo se almacena
cardinal o rumbo cuando está reportado/verificado y enlazado a evidencia. Una
orientación `verified` exige método y precisión angular.

El protocolo solicita descripciones completas con varios objetos y relaciones
cuando sean observables. Los atributos visuales solo se anotan si existe
evidencia. Una simplificación controlada se registra como otra consulta F4.3 con
`description_profile: controlled_simplification`, el mismo grupo/partición y
`comparison_parent_query_id`; nunca se genera automáticamente ni se eliminan
pistas sin revisión.

## Cinco variantes y prevención de fuga

La evaluación requiere sidecar v2 y exactamente:

```text
es_original, es_cartographic, en_conventional,
en_toponym_preserved, en_cartographic
```

Todas deben estar `reviewed`. El runner verifica que GT y variantes referencien el
mismo dataset F4.3 y que el ranking corresponda por ID y SHA-256 al sidecar
revisado. CrossText2Loc recibe solo texto, idioma, galería y K. La posición,
asignación y evidencia no entran en prompts, retrieval o selección de candidatos.

Para evaluación final, la partición y las variantes se congelan antes de abrir el
GT reservado. El reporte exige ranking exhaustivo Top-10, sin scores o coordenadas
fusionados.

## Métricas

Por variante y galería:

- Recall@1, Recall@5 y Recall@10 de la celda GT;
- error Haversine Top-1 respecto al observador;
- error mínimo Top-1/5/10 respecto al observador;
- GeoRecall@K con umbrales positivos configurables;
- media y mediana;
- p90 y p95 únicamente con al menos 20 valores;
- latencia de retrieval;
- observaciones válidas/excluidas y motivos.

Un ranking ausente es fallo en Recall y GeoRecall, pero no inventa una distancia:
los resúmenes de error indican cuántos rankings fueron observados. Los bordes o
precisión insuficiente conservan métricas geográficas, pero no Recall exacto.
Los huecos del catálogo son fallos exactos.

`variant_comparisons` compara cada variante con `es_original` por consulta y
registra mejora, empeoramiento o empate en error Top-1. No confunde estas
comparaciones con Jaccard o acuerdo de rankings. Cada fila conserva además
`description_profile` y `comparison_parent_query_id` para analizar completas
frente a simplificaciones únicamente cuando haya pares revisados suficientes.

## Comandos

Materializar la plantilla actual:

```bash
.venv-geo/bin/python -m fases.05_experimentos.CT2L.scripts.prepare_f54_ground_truth_template \
  --output results/generated/f5/f54/ground-truth-template.json
```

Validar tras incorporar observaciones reales en F4.3 y F5.4:

```bash
.venv-geo/bin/python -m fases.05_experimentos.CT2L.scripts.validate_f54_ground_truth \
  --dataset <ground-truth-f54.json> \
  --source-query-dataset <query-dataset-f43.json>
```

Evaluar después de generar y revisar variantes y rankings:

```bash
.venv-geo/bin/python fases/05_experimentos/CT2L/Analisis/evaluate_f54_variants.py \
  --ground-truth <ground-truth-f54.json> \
  --source-query-dataset <query-dataset-f43.json> \
  --variants <sidecar-v2-revisado.json> \
  --ranking-report <report-f52-top10.json> \
  --distance-threshold-m 25 \
  --distance-threshold-m 50 \
  --distance-threshold-m 100 \
  --distance-threshold-m 500 \
  --output-root results/generated/f5/f54
```

No se ejecutó este último comando con datos reales porque el denominador actual
es cero.

## Preparación de comparaciones OSM futuras

El reporte conserva el baseline A y campos nulos para B/C:

| Configuración | Estado |
|---|---|
| A. CrossText2Loc exhaustivo | Implementado por F5.4 |
| B. Qwen → prefiltrado OSM → CrossText2Loc | No implementado; stand-by |
| C. CrossText2Loc → Top-50 → reranking OSM | Prototipo offline en el worktree PGX. Validación operativa pendiente |

Una fase posterior medirá cobertura GT tras prefiltrado, tasa de eliminación de
la celda correcta, Recall/error tras reranking, latencia Qwen/OSM y comparación
pareada con A. La ausencia de una etiqueta OSM no se tratará automáticamente como
contradicción.

## Limitaciones y siguiente paso

La evaluación empírica F5.4 sigue pendiente. La distribución de las
50 ubicaciones de Centro y Retiro está confirmada. La recogida requiere
cerrar el procedimiento metodológico documentado abajo.
Se recogerán las coordenadas del observador antes de consultar rankings,
con consentimiento, política de datos y revisión de la evidencia. La
precisión de Madrid se informará tras ejecutar y auditar el protocolo.

## Evaluación del sistema integrado con reserva Top-50

| Variante | Texto de CT2L | Ajuste posterior |
|---|---|---|
| `D0-O0-V0` | Interpretación cartográfica E0 | Orden CT2L |
| `D0-O0-V1` | Interpretación cartográfica E0 | VLM |
| `D0-O1-V0` | Interpretación cartográfica E0 | OSM |
| `D0-O1-V1` | Interpretación cartográfica E0 | OSM → VLM |
| `D1-O0-V0` | Última interpretación admitida del diálogo | Último orden CT2L |
| `D1-O0-V1` | Última interpretación admitida del diálogo | VLM |
| `D1-O1-V0` | Última interpretación admitida del diálogo | OSM |
| `D1-O1-V1` | Última interpretación admitida del diálogo | OSM → VLM |

Comparar sobre las mismas consultas, catálogo y protocolo. Mantener
idénticas las entradas de E0 y reutilizar rankings, interacciones
humanas y evidencias compatibles entre variantes. Congelar tanto la
política de texto como los parámetros de evidencia y scoring tras
optimización en desarrollo. Mantener ranking exhaustivo, reserva
N = 50 y salida K = 10, también en el ámbito ampliado. El GT se usa
solo en evaluación posterior. La apertura del conjunto sellado queda
fuera de esta preparación.

Registrar Recall y GeoRecall a 1, 5 y 10, distancia media y mediana,
Recall@50, GeoRecall@50 y techo oracle de la reserva. Medir Jaccard@10,
promociones, degradaciones y entradas desde fuera de Top-10, distinguiendo
cambios de orden de aciertos geográficos. Informar cobertura OSM y visual,
fallback, preguntas, cierres voluntarios y técnicos, fotografías, llamadas visuales,
latencia por etapa, RSS/cgroup y coste por consulta. Recall@50 y
GeoRecall@50 miden cobertura, con N ya fijado.

## Calibración del presupuesto visual

El perfil provisional usó una foto y dos claims reales en 651,51 s
con foto persistida, preflight y postflight. Se comprobó la cobertura
potencial sobre las 50 posiciones de dos E0 de desarrollo. De 7.206
registros de metadatos locales filtrados por resolución declarada,
32/50 y 20/50 celdas tuvieron al menos una opción geométrica compatible.
Fuera de los primeros diez puestos hubo 24 y 19 celdas con opción.
La cobertura efectiva requiere resolución y contraste verificados,
deduplicación por píxeles, pose y un gate admitido. Cobertura por tramo y región (evidencia local).

| Perfil de desarrollo | Candidatos máximos | Fotos por candidato | Claims por foto | Cobertura máxima de Top-50 | Tiempo de referencia con dos claims por foto |
|---|---:|---:|---:|---:|---:|
| Funcional vigente | 1 | 1 | 1–4 | 2 % | 10,9 min |
| Un candidato por decil de rango | 5 | 1 | 1–2 | 10 % | 54 min |
| Dos candidatos por decil de rango | 10 | 1 | 1–2 | 20 % | 109 min |
| Todos los candidatos con evidencia elegible | hasta 50 | 1 | 1–2 | hasta 100 % | hasta 543 min |
| Diversidad visual dentro de la celda | 5 | hasta 2 | 1–2 | 10 % | hasta 109 min |

Los tiempos multiplican el coste de un candidato medido en CPU BF16.
Se recalcularán con cargas amortizadas, éxitos del gate y proporción
de claims compatibles. Los picos observados de RSS fueron de 17,70 GB
en el gate y 17,71 GB en veredictos. La concurrencia multiplica la
demanda de memoria, por lo que la calibración inicial mantiene ejecución
secuencial bajo StageLease. Con 20 o 32 opciones como techo preliminar
para los dos E0, el perfil exhaustivo puede cubrir parte de la reserva y
seguir siendo demasiado costoso con el rendimiento observado.

Para los perfiles de cinco o diez candidatos, conservar la reserva
completa y repartir la oportunidad entre los tramos 1–10, 11–20,
21–30, 31–40 y 41–50. Dentro de cada tramo, priorizar compatibilidad
de pose, distancia al polígono, diversidad de secuencia y distribución
regional cuando exista opción, con desempate estable. Una segunda foto
solo aporta diversidad si tiene pose o secuencia distintas. Registrar
el conjunto elegible antes del muestreo, los huecos por tramo y región
y el número de candidatos desplazados o promovidos. Medir de forma pareada
con los mismos claims y hacer la revisión de los veredictos a ciegas.
Ausencia de foto, rechazo del gate y evidencia `unverifiable` conservan
el ajuste neutro.

El primer ensayo pareado de reutilización del encoder reprodujo los dos
veredictos nativos de la misma foto sellada y redujo el tiempo agregado
de inferencia el 17,85 %. La configuración operativa candidata del backend
`ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES=true` se liga al código en
el plan supervisado. Durante la calibración, medir coincidencia de
veredictos, TTFT, latencia del encoder, prefill, RSS/PSS y retorno de
cgroup por fotografía. Reutilizar un veredicto
entre variantes requiere identidad completa de imagen, claim, prompt,
modelo, generación y política, con recibo conforme. Agrupar claims,
procesar un lote y mantener un modelo residente requieren evidencia
adicional de equivalencia y un perfil de guarda aprobado. Los 48
veredictos CUDA permanecen separados del perfil CPU. Los presupuestos y
paneles se calibran antes de congelar el factorial de ocho variantes.
Ensayo pareado (evidencia local).


### Comparación acotada por tramos

Preparar la selección offline sobre una de las reservas de desarrollo
ya archivadas. Usar el orden CT2L congelado y una foto local elegible por
tramo 1–10, 11–20, 21–30, 31–40 y 41–50. Dentro de cada tramo, usar los
criterios de pose, distancia, secuencia y desempate estable indicados
arriba. Registrar huecos y abstenciones del gate. Congelar dos claims
literales compatibles antes de examinar veredictos. Fijar por hash la
reserva, las fotografías y los claims de ambos brazos.

| Brazo | Presupuesto | Comparación |
|---|---|---|
| Referencia funcional | 1 vista | Candidato que habría seleccionado la ruta ordinaria con los mismos insumos y dos claims predeclarados |
| Diagnóstico estratificado | Hasta 5 vistas | Hasta una por tramo con los mismos claims, más el desglose de cobertura y latencia |

El piloto de una reserva tendrá un tope de **65 min de calendario**, un
único lote secuencial con cero reintentos y hasta diez veredictos de
claims en el brazo estratificado. Si la referencia funcional queda fuera
de la selección por tramo, el tope total será de seis fotografías y doce
veredictos dentro de los mismos 65 min. Las evaluaciones físicas idénticas se ejecutarán una vez y se
proyectarán a ambos brazos. El coste inicial de cinco vistas es
unos 49,4 min con activos locales, si el ahorro de 58,23 s se conserva
por vista y el gate admite cada foto. Es una extrapolación.

Comparar cobertura potencial y efectiva, cantidad de candidatos, fotos
y claims, evidencia admitida, entradas y salidas del Top-10, cambio de
orden, huecos por tramo y región, latencia y memoria. Revisar a ciegas
claim, OCR y gate. Medir RSS, PSS, cgroup, PSI local y global, reclaim y
liberación por worker. Una vista ausente, rechazada o no verificable
sigue neutra. La reserva siempre tiene 50 IDs. Usar la verdad terreno
solo en una evaluación posterior sobre rankings congelados. La
comparación se detiene ante presión del cgroup, falta de conformidad del
postflight o agotamiento del tiempo. El resultado censurado se conserva
con su motivo.

El perfil funcional conserva una vista y hasta cuatro claims por
consulta. Una prueba continua, si se justifica por la comparación, debe
medir desde la entrada HTTP hasta la persistencia y el SSE final con un
E0 nuevo de desarrollo y fotografías locales. La cohorte formal y la
búsqueda de configuraciones quedan fuera del piloto.

## Presupuesto temporal por variante

Se conservan 50 ubicaciones independientes, 50 pruebas por variante y
400 ejecuciones. Qwen textual y CT2L exhaustivo se aplican a las ocho
variantes. Cada factor opcional está activo en 200 ejecuciones. Los
límites son N = 50, K_dialogue = 10 y K_output = 10. Las métricas de
evaluación son Recall@K y GeoRecall@K.

| Componente | Tiempo de referencia | Procedencia |
|---|---:|---|
| Qwen textual E0 | 118,17 s | Reloj de etapa observado, incluida supervisión |
| CT2L E0 exhaustivo | 35,03 s | Reloj de etapa observado sobre 1.671 candidatos |
| Preguntas DialogueVPR | Pendiente por ronda | B-11 detuvo Q1 antes del primer token. La parada a 67,71 s queda como observación censurada |
| Respuesta humana | Pendiente por ronda | Tiempo de persona a registrar aparte del cómputo y de las respuestas simuladas |
| Qwen E1–E3 y CT2L por ronda | 153,20 s como referencia inicial por ronda | Extrapolación desde E0. El texto acumulado y el coste de preparación pueden cambiar |
| F5.3 | 277,39 s en la etapa histórica con OSM, 204,02 s de generación restringida aislada | Mediciones de ámbitos distintos. El TTFT restringido fue 154,94 s |
| Verificación geométrica y scoring | 0,001 s con fallback y 5,11–5,13 s con el claim admitido sobre la misma reserva | Medición local offline del verificador regional. Coste condicionado por el número de claims y geometrías |
| Adquisición fotográfica original | 10,04 s | Una consulta medida. La latencia varía por cobertura y caché |
| Gate VLM | 258,47 s | Ventana observada del worker. Incluye verificación de pesos y carga |
| Claims VLM | 342,68 s de worker y 326,21 s de generación conjunta | Dos claims sobre una vista. Con encoder reutilizado se midieron 267,98 s de inferencia en el ensayo pareado |
| Carga visual del modelo | 0,42 s gate y 0,49 s claims | Submediciones internas ya incluidas. La verificación SHA de pesos es un coste separado del loader |
| Carga F5.3 | 0,34 s | Incluida en su worker. Preflight, materialización efectiva y generación se miden por separado |
| Reranking, persistencia y SSE | Sin latencia aislada | Integrados en los relojes de etapa. Medir timestamps dedicados en una prueba continua |

El escenario base suma 153,20 s de E0 y 277,39 s con OSM histórico activo.
El componente visual añade 661,55 s cuando está activo, al sumar
10,04 s de adquisición y 651,51 s de sucesor visual. El escenario
provisional con reutilización resta 58,23 s de VLM, sujeto a medición
continua. Las cifras siguientes aplican los subtotales de una consulta
a 50 ejecuciones y excluyen los costes pendientes de DialogueVPR.

| Variante | Minutos por ejecución observada o extrapolada | Horas por 50 | Trabajo adicional |
|---|---:|---:|---|
| D0-O0-V0 | 2,55 | 2,13 | — |
| D0-O0-V1 | 13,58 | 11,32 | — |
| D0-O1-V0 | 7,18 | 5,98 | — |
| D0-O1-V1 | 18,20 | 15,17 | — |
| D1-O0-V0 | 2,55 + D | 2,13 + 50 D / 60 | 1–3 rondas |
| D1-O0-V1 | 13,58 + D | 11,32 + 50 D / 60 | 1–3 rondas |
| D1-O1-V0 | 7,18 + D | 5,98 + 50 D / 60 | 1–3 rondas |
| D1-O1-V1 | 18,20 + D | 15,17 + 50 D / 60 | 1–3 rondas |

D representa los minutos adicionales de cada recorrido con diálogo.
Suma generación de preguntas y supervisión, espera de la persona, Qwen
E1–E3, CT2L exhaustivo tras cada respuesta admitida y persistencia
por ronda. El coste OSM y VLM posterior también puede variar por el
texto, el ranking final y la cobertura. La envolvente aritmética de
400 ejecuciones independientes suma cerca de 69,2 h sin D. Si las ocho
variantes de cada ubicación pueden reutilizar un E0 con identidad
acreditada, la envolvente baja a 54,3 h sin D. Estas proyecciones emplean
el presupuesto funcional de una vista y dos claims y mantienen
separado el tiempo de respuesta humana. Recorrido acumulado medido (evidencia local) ·
F5.3 restringido (evidencia local).

### Escenarios GB10 con presupuesto visual por tramos

El cálculo conserva las mismas 50 descripciones independientes en
cada uno de los ocho brazos oficiales. Cada descripción tiene ocho
filas y cada factor opcional está activo en 200 de las 400 ejecuciones.
Qwen3-8B y CrossText2Loc son obligatorios. Se mantienen Centro y
Retiro como catálogo lógico único de 1.671 candidatos, malla de
50 m, EPSG:25830, reserva N = 50, K_dialogue = K_output = 10 y las
métricas Recall@K y GeoRecall@K. H38–H61 quedan sellados.

El presupuesto VLM de los tres escenarios cubre cinco tramos del
Top-50, con hasta una vista elegible por tramo y dos claims por vista
como carga de referencia. El filtro geométrico se aplica antes del
gate. Candidatos sin foto admitida permanecen neutros. La muestra
histórica obtuvo cuatro asociaciones efectivas en cinco tramos y
su Top-10 se mantuvo. La cobertura efectiva y la aparición de OCR
varían por consulta. El perfil de una vista conserva su valor de
control funcional histórico. [Piloto de cinco tramos](../../docs/TFG_COMPLETION_ROADMAP.md#2026-11-29--piloto-visual-por-tramos-de-fase-5).

| Escenario | E0 | OSM activo | VLM activo | Rondas si D1 |
|---|---:|---:|---:|---:|
| Conservador | 153,20 s | 282,52 s | 2.972,04 s | 3 |
| Esperado de planificación | 153,20 s | 267,89 s | 2.439,29 s | 2 |
| Favorable | 153,20 s | 267,89 s | 2.258,56 s | 1 |

- **E0 y rondas.** Se toman 118,17 s de Qwen y 35,03 s de CT2L
  para E0. Se provisionan los mismos 153,20 s por actualización
  y recuperación. El supuesto de 1, 2 o 3 rondas representa
  escenarios del protocolo y carece de distribución observada.
- **OSM.** El conservador suma al tramo histórico de 277,39 s
  los 5,13 s de una comprobación con claim, redondeando la
  diferencia de 0,001 s del fallback. En los otros dos se
  proyectan 204,02 s de generación restringida, 58,74 s de
  sobrecoste de etapa histórico y 5,13 s de geometría. Cada
  sumando procede de una observación con alcance propio.
- **VLM.** El conservador reserva cinco vistas equivalentes
  admitidas, con 2.962 s de CPU local derivados del piloto,
  más 10,04 s de adquisición histórica. El esperado descuenta
  los 532,75 s de la vista que habría excluido el filtro previo.
  El favorable aplica la razón archivada 644,95/696,79 del
  worker conjunto a la parte local de ese perfil de cuatro
  vistas. Es una extrapolación de una foto. La penalización
  de tiempo por nuevas descargas, diversidad de fotos, más
  claims u OCR específico queda por medir. Filtro previo (evidencia local) ·
  [Par CPU del worker conjunto](../../docs/EXPERIMENTS.md#comparación-temporal-con-los-dos-workers-archivados).

Cada celda de escenario muestra **minutos por consulta / horas por
50 / horas acumuladas**. Son proyecciones de pared de los módulos
medidos, con las ventanas de supervisión incluidas cuando constan
en el recibo. Se excluyen las preguntas y los costes adicionales
definidos abajo. V1–V8 son los alias de la solicitud. Los
identificadores de la primera columna son los que usa el ejecutor.

| Variante oficial | Alias | Rondas conservador / esperado / favorable | Trabajo por 50 consultas | Conservador | Esperado | Favorable |
|---|---|---:|---|---:|---:|---:|
| D0-O0-V0 | V1 | 0 / 0 / 0 | 50 E0 | 2,55 / 2,13 / 2,13 | 2,55 / 2,13 / 2,13 | 2,55 / 2,13 / 2,13 |
| D0-O0-V1 | V4 | 0 / 0 / 0 | 50 E0, 50 VLM | 52,09 / 43,41 / 45,53 | 43,21 / 36,01 / 38,13 | 40,20 / 33,50 / 35,62 |
| D0-O1-V0 | V3 | 0 / 0 / 0 | 50 E0, 50 F5.3/OSM | 7,26 / 6,05 / 51,59 | 7,02 / 5,85 / 43,98 | 7,02 / 5,85 / 41,47 |
| D0-O1-V1 | V7 | 0 / 0 / 0 | 50 E0, 50 F5.3/OSM, 50 VLM | 56,80 / 47,33 / 98,92 | 47,67 / 39,73 / 83,71 | 44,66 / 37,22 / 78,69 |
| D1-O0-V0 | V2 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L | 10,21 / 8,51 / 107,43 | 7,66 / 6,38 / 90,09 | 5,11 / 4,26 / 82,95 |
| D1-O0-V1 | V6 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 VLM | 59,75 / 49,79 / 157,22 | 48,31 / 40,26 / 130,36 | 42,75 / 35,62 / 118,57 |
| D1-O1-V0 | V5 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 F5.3/OSM | 14,92 / 12,43 / 169,65 | 12,12 / 10,10 / 140,46 | 9,57 / 7,98 / 126,55 |
| D1-O1-V1 | V8 | 3 / 2 / 1 | 50 E0, 50–150 ciclos DQ/Qwen/CT2L, 50 F5.3/OSM, 50 VLM | 64,46 / 53,71 / 223,36 | 52,78 / 43,98 / 184,44 | 47,21 / 39,35 / 165,89 |

Cada activación de VLM planifica hasta cinco gates y diez
veredictos de referencia. Cada ciclo DQ planifica una pregunta,
panel de al menos nueve fotos, una actualización Qwen y una
recuperación exhaustiva CT2L. Se mantienen los presupuestos
y los contratos aunque falte cobertura fotográfica.

Sea `q` el tiempo medio en segundos por ronda de adquisición del
panel, pregunta, supervisión correspondiente y persistencia de
esa ronda. Sea `w` el tiempo medio de respuesta, medido por
separado para respuestas humanas y simuladas. A cada consulta
D1 se agregan `r × (q + w)` segundos, con `r` rondas del escenario.
Por variante ese término suma `50 × r × (q + w) / 3600` horas.
El total de las 400 es **223,36 h + 600 × (q + w)/3600** en el
conservador, **184,44 h + 400 × (q + w)/3600** en el esperado y
**165,89 h + 200 × (q + w)/3600** en el favorable. Las medias
parciales de los ocho brazos son **33,50, 27,67 y 24,88 min**.
El coste de persistencia final sin aislamiento fino queda dentro
de las etapas históricas cuando consta. El tiempo de planificación
aún tiene incertidumbre por presión compartida, variación de
prompts, rondas, adquisición, admisión y extrapolación multivista.
Por separado, reutilizar un E0 de identidad acreditada entre los
ocho brazos reduciría 350 cargas de trabajo E0, equivalentes a
14,89 h a esta tasa. Este ahorro queda fuera de la tabla y
requiere preservar auditoría, condiciones de medición y las
400 filas.

Para planificar ventanas de ocho horas netas de admisión, la parte
modelada requiere al menos **21 / 24 / 28 noches** en los escenarios
favorable, esperado y conservador. Con una ventana efectiva de `h`
horas por noche, usar
`ceil((B + M × (q + w) / 3600) / h)`, con `B` el total de la tabla
y `M` igual a 200, 400 o 600. Restar antes de `h` el margen de
cierre, preflight y tiempos de puesta en marcha. La expresión es una
proyección y la variación entre noches depende de presión en GB10,
cobertura, caché y disponibilidad de cuota. Por consulta D1, la tabla
agrega `r × (q + w) / 60` minutos a la variante correspondiente.

El nuevo par CPU/CUDA observado de Qwen E0 reduce 52,99 s de generación
en una descripción y el gate VLM emparejado reduce 180,21 s en una foto.
El impacto por variante depende de cuántos E0 y gates CUDA equivalentes
se califiquen en ese recorrido. Son diferencias de generación, con
verificación, adquisición, claims, supervisión y transferencia fuera
de esas diferencias. Se conservan los presupuestos base hasta repetir
el mismo trabajo en pares representativos de desarrollo.
[Mediciones ATS](../../docs/EXPERIMENTS.md#2026-11-29--carga-ats-y-calificación-supervisada-en-gb10).

Los presupuestos se basan en perfiles CPU/CT2L actuales. Los
resultados CUDA históricos con otras entradas no se trasladan
como multiplicadores. El coste de `q` con el panel operativo
está censurado por B-11 y sigue pendiente. La campaña definitiva
queda sin iniciar. [Mediciones CPU/CUDA y alcance de la línea base](../../docs/EXPERIMENTS.md#fase-5--comparación-cpucuda-y-reloj-del-recorrido).


## Calibración offline y ejecutor factorial

### Sensibilidad OSM

Se reponderaron los mismos Top-50 y los mismos dictámenes geométricos
para β = 0,025, 0,05, 0,10 y 0,20, con CT2L como referencia.
El brazo positivo y el firmado comparten una cobertura mínima de 0,5.
El firmado solo admite penalización explícita por claim y geometría
determinada. Se contabilizan promociones, degradaciones y entradas o
salidas del Top-10. Los casos indeterminados aportan ajuste cero.

| Entrada | Soportes / indeterminaciones | Posiciones movidas por β ascendente | Entradas Top-10 por β ascendente |
|---|---:|---|---|
| H33 literal de desarrollo | 12 / 38 | 26 / 38 / 45 / 48 | 1 / 1 / 1 / 2 |
| E0 compartido, texto sintético de desarrollo | 5 / 45 | 4 / 8 / 13 / 21 | 0 / 0 / 0 / 0 |
| H33, control sin evidencia puntuable | 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

Los brazos firmados coincidieron con los positivos en los archivos
disponibles. La fixture nueva comprobó el signo negativo admisible,
la deduplicación de evidencias equivalentes y la neutralidad por
ausencia. El recibo OSM–VLM del E0 compartido acreditó una supresión
por literal duplicado y fallback visual exacto. El control neutral H33
comparte ubicación con el positivo. Cero inferencias nuevas.
Órdenes y manifiesto (evidencia local) ·
[Ejecutor offline](Verificador_OSM/calibrate_osm_archive.py).

La evaluación geográfica consume un sidecar autorizado de desarrollo
vinculado al sello de los órdenes, al expediente por consulta y al catálogo.
Calcula Recall@1/5/10 y GeoRecall@1/5/10 con umbrales de 25, 50, 100 y
500 m. Se ejercitó con una fixture. Para los expedientes reales de este
barrido falta una referencia concordante y autorizada para el análisis.
Los movimientos de puestos quedan como sensibilidad. H38–H61 permanece
sellado y la ponderación operativa sigue provisional.

### Agrupamiento del Top-10

Se contrastaron tres rankings ampliados de desarrollo y la salida final
archivada de uno de ellos. El agregado usa una salida por consulta.
El barrido mide distancia mínima entre polígonos en EPSG:25830,
adyacencia por contacto o intersección, componentes conexas, separación
máxima, Top-1 en un grupo, aislados y falta de consenso. Los candidatos
en componentes que quedan por debajo del tamaño mínimo se contabilizan
aparte de los aislados. Se preserva el orden.

| Radio | Mínimo | Consultas con varios grupos / uno / ninguno | Top-1 en un grupo | Aislados de 30 |
|---|---:|---|---:|---:|
| 0, 10 o 25 m | 2 | 2 / 1 / 0 | 2 | 18 |
| 50 m | 2 | 3 / 0 / 0 | 2 | 16 |
| 0, 10 o 25 m | 3 o 4 | 0 / 1 / 2 | 1 | 18 |
| 50 m | 3 o 4 | 0 / 1 / 2 | 1 | 16 |

La capa describe áreas prioritarias. El barrido conserva el agrupamiento
fuera del factorial y mantiene 0 m como referencia operativa. Hacen falta
más rankings de desarrollo para fijar el radio y el tamaño mínimo.
Informe con distancias y perfiles (evidencia local) ·
[Ejecutor](Calibraciones/calibrate_spatial_top10.py).

### Ejecución y evaluación con fixtures

El ejecutor liga al manifiesto las 50 descripciones por hash, los
interruptores de los ocho brazos, el runtime y el catálogo. Registra
un inicio y un terminal por fila, el ranking CT2L exhaustivo, sus
cosenos, la reserva, el orden final, la duración total y las
duraciones por módulo. Reanuda filas pendientes, registra como fallo un
inicio sin terminal y verifica los recibos al reabrir el expediente.
El evaluador abre su referencia después de comprobar el cierre y los
400 sellos. Exporta métricas por variante en CSV y resultados
por consulta y brazo en JSON. Un fallo conserva el denominador y
carece de distancia observada.

La CLI disponible carga solo fixtures. El contrato de ejecución recibe
un adaptador inyectable. La prueba completó 17 filas y reanudó 383,
exportó 400 resultados y cubrió fallos, interrupción, alteración de
recibos y bloqueo de acceso temprano a referencias. La campaña
real requiere confirmar protocolo y reparto, preparar la cohorte
independiente, conectar el recorrido real con sus guardas y autorizar
el lanzamiento. No se han preparado las 50 descripciones definitivas.
[Ejecutor](Evaluacion_factorial/run_factorial_fixture.py) ·
[Matriz sintética](Evaluacion_factorial/prepare_factorial_matrix.py) ·
Resultados sintéticos (evidencia local) ·
Tabla (evidencia local).


### Referencias compatibles para calibración

| Expediente existente | Uso propuesto y condición |
|---|---|
| H27, H28, H29, H31, H33, H36 y H37 | Cotejo autorizado y completado. Se acreditaron identidad, descripción e imagen congeladas. Las coordenadas de cámara Mapillary tienen precisión desconocida. Los siete puntos nominales caen en Centro. Los rankings correspondientes son D004. H33-A00 conserva su alcance de evidencia OSM archivada. |
| Tres rankings exhaustivos Centro–Retiro | Consultas de desarrollo 19f9596f, 91bffb17 y recuperación urbana derivada del E0 sintético compartido. Son compatibles con los 1.671 candidatos para medir reserva, cobertura, movimientos y agrupamiento. Carecen de una referencia espacial validada y ligada a la misma observación. |
| I01–I20 y H38–H61 | I01–I20 conserva su alcance independiente histórico. H38–H61 sigue sellado. Ambos quedan fuera de esta propuesta. H26 se conserva como testigo técnico de B-11. |

El cotejo del 29 de noviembre verificó los SHA-256 de los siete JPEG
archivados, el ID de la observación y la descripción exacta entre
anotación, cohorte development y recuperación histórica. Los siete
registros están revisados y congelados como anotaciones de imagen.
La fuente geográfica de cada uno es la geometría calculada de la cámara
Mapillary y los siete tienen `reported_accuracy_m = null`. La revisión de
descripción acredita correspondencia con la imagen, mientras la posición
del observador queda sin verificación independiente.

| Observación | Asignación nominal al catálogo ampliado | Distancia al borde de la celda nominal | Ranking vinculado | Elegible para Recall / GeoRecall |
|---|---|---:|---|---|
| H27 | Una celda en Centro | 14,76 m | D004, 253 candidatos | 0 / 0 |
| H28 | Una celda en Centro | 15,58 m | D004, 253 candidatos | 0 / 0 |
| H29 | Una celda en Centro | 18,51 m | D004, 253 candidatos | 0 / 0 |
| H31 | Una celda en Centro | 12,71 m | D004, 253 candidatos | 0 / 0 |
| H33 | Una celda en Centro | 7,26 m | D004, 253 candidatos | 0 / 0 |
| H36 | Una celda en Centro | 2,84 m | D004, 253 candidatos | 0 / 0 |
| H37 | Una celda en Centro | 15,52 m | D004, 253 candidatos | 0 / 0 |

Las distancias se calcularon en EPSG:25830 sobre la capa de 1.671 celdas
verificada por hash. Son distancias geométricas del punto nominal y
carecen de significado como estimación de precisión. Ninguno de los
tres rankings ampliados ya archivados tiene vínculo exacto con una
de estas siete observaciones. La elegibilidad geográfica queda en
**0/7** y las métricas quedan sin estimación. El recibo privado conserva
IDs de celda, hashes y motivos de inelegibilidad, sin publicar coordenadas
ni usar referencias en etapas de inferencia. [Auditoría](Calibraciones/audit_expanded_development_references.py) ·
Recibo local (evidencia local).

- **OSM.** Reutilizar dictámenes exactos para el mismo texto, polígono,
  snapshot, predicado y política. Cuando cambie la geometría, reproducir
  el verificador CPU con claims archivados compatibles. Comparar CT2L
  con los cuatro β predeclarados y mantener contradicciones explícitas,
  deduplicación y fallback. Medir cambios de puesto y, tras apertura
  autorizada, Recall@1/5/10 y GeoRecall@1/5/10 pareados.
- **VLM y reranking.** Reutilizar solo tareas con la misma foto, prompt,
  modelo y política de admisión. Comparar el presupuesto provisional
  de una vista y el archivo por tramos, sobre la misma reserva Top-50.
  Registrar fotos admitidas, claims puntuables, coste, memoria y
  promociones/degradaciones. Conservar la política de reranking
  provisional hasta observar su efecto geográfico en pares elegibles.
- **Agrupamiento.** Comparar los radios y tamaños ya barridos manteniendo
  el Top-10 y EPSG:25830. Con un sidecar válido, medir si la posición
  verificada cae en las áreas mostradas y cuánta superficie se prioriza.
  Contabilizar grupos múltiples, aislados y ausencia de consenso. Esta
  capa no interviene en el orden ni en el diseño factorial.

El cotejo confirma cobertura nominal de Centro y deja Retiro fuera
del alcance de estas referencias. La calibración de OSM puede
reutilizar el contraste de H33 entre evidencia positiva, fallback y
desplazamientos sin atribuirles aciertos. El VLM conserva los
resultados por tramos, las admisiones y la neutralidad archivadas.
El agrupamiento conserva su barrido descriptivo. La selección de
β, el beneficio geográfico de VLM y el radio de agrupamiento
requieren pares de desarrollo con referencia válida para el
catálogo ampliado. Las siete observaciones cotejadas siguen siendo
development.

### Procedimiento de selección y recepción de la cohorte definitiva

**Alcance histórico del orden OSM.** El orden de abajo reproduce las propuestas. Para las 50 definitivas rige la [admisión actualizada](#admisión-de-referencias-y-textos-sintéticos). Las elecciones personales se conservan identificadas por separado y mantienen el resto de las condiciones.

El reparto confirmado por el usuario es **25 ubicaciones de Centro
y 25 de Retiro**, con **8 descripciones cortas, 9 medias y 8 largas**
en cada zona. Son 16 cortas, 18 medias y 16 largas en total,
50 ubicaciones independientes y las mismas 50 descripciones en
los ocho brazos. Las descripciones definitivas quedan por recoger.

Se fija aquí el procedimiento antes de recibir ubicaciones. La
materialización requiere capturas autorizadas y referencias verificadas por
el custodio y el revisor. La cohorte definitiva queda excluida de la calibración.

El marco preliminar de los snapshots activos contiene 6.604 nodos
peatonales candidatos en Centro y 3.376 en Retiro. El orden por hash
con semilla 20261129 y la criba a 100 m dejan 166 y 93 puntos de visita.
Las 50 plazas permanecen sin asignación definitiva a un punto.
La comprobación de accesibilidad en campo y las exclusiones de
desarrollo preceden a la asignación y recogida. Se registra el sitio
real del observador y su precisión en cada expediente.
[Marco y preparador](../../docs/EXPERIMENTS.md#marco-osm-y-plazas-de-adquisición).

- **Selección.** El marco se deriva de puntos transitables del snapshot
  activo de Centro y Retiro. Se congela su lista ordenada por ID en
  EPSG:25830 antes de visitar o revisar imágenes. El sorteo usa la semilla
  `20261129` y conserva el orden de reservas. La distancia mínima es
  100 m entre observaciones y respecto a ubicaciones de desarrollo
  verificadas. Las bandas fijadas son 25–45, 55–85 y 100–140 palabras
  contando unidades separadas por espacio en el texto original. Se
  registra la exclusión de vistas derivadas y de observaciones duplicadas.
- **Respuestas.** Preparar expedientes de observación con pruebas fechadas
  y enunciados verificables. Congelar el observador Codex, su prompt y los
  criterios de soporte antes de la campaña.
- **Referencia geográfica.** Designar custodio y verificador
  independiente, documentar el método y la precisión material de
  hasta 25 m y sellar el vínculo de texto y posición. Los bordes o
  círculos de precisión que cruzan celdas conservan GeoRecall. Los huecos
  del catálogo cuentan como fallo exacto con el denominador predeclarado.

1. Congelar el marco de puntos públicos y transitables de Centro y Retiro,
   la versión cartográfica y una semilla registrada. Ordenar aleatoriamente
   los puntos por región, con reservas en ese mismo orden. Aplicar una
   separación de 100 m entre observaciones y respecto a casos
   de desarrollo con ubicación verificable. Evitar repetir una fachada,
   el mismo punto de vista o una captura derivada. Usar el catálogo solo
   para la comprobación cartográfica del custodio. Excluir únicamente por
   inaccesibilidad, falta de consentimiento, duplicidad o referencia
   insuficiente, con motivo y sustitución documentados antes de inferir.
2. Asignar longitudes antes de observar la ubicación. Mantener por región
   8 cortas, 9 medias y 8 largas según las bandas fijadas. Recoger una descripción natural
   en español por ubicación, con topónimos visibles y orientación
   egocéntrica si aparecen espontáneamente. Anonimizar por ID y congelar
   texto y estrato. El observador carece de acceso al ranking, a las
   fotografías de candidatos y a los resultados de otros brazos.
3. Ejecutar el observador Codex con la pregunta completa y su historial
   en modo testigo. Validar las respuestas contra el expediente y conservar
   las partes que no se pueden confirmar. Reutilizar solo por identidad de
   ubicación, pregunta completa, historial, evidencias y configuración. Los
   brazos D1 realizan hasta tres rondas. Tras cada respuesta se aplica Qwen
   textual y recuperación CT2L exhaustiva. La abstención automática del
   generador permanece excluida.
4. Encargar a un custodio independiente la referencia WGS84 de la
   posición del observador. Verificar con una segunda persona, método
   registrado, precisión reportada de hasta 25 m y evidencia sellada.
   Vincular descripción y referencia por ID y hash. Guardar el sidecar
   en un almacén restringido. Tras el cierre de las 400 filas, asignar
   la celda en EPSG:25830. Los bordes o la precisión que alcanza un borde
   dejan la consulta fuera de Recall exacto y dentro de GeoRecall.
   Los huecos de catálogo cuentan como fallo exacto. Separar la
   observación, las referencias geográficas y los rankings de inferencia.
   Registrar bajo control del custodio las 50 plazas, las reservas y
   los motivos de sustitución. Validar región, estrato, desigualdad de
   ubicaciones y fuentes antes de autorizar la cohorte. Los expedientes
   independientes de desarrollo se rigen por el mismo contrato de evidencia
   con identificadores disjuntos y se excluyen de las 50 plazas.
5. Mantener las 50 ubicaciones en los ocho brazos, incluso en fallos.
   Con menos de nueve vistas válidas y un déficit acreditado, el brazo D1
   cierra como `coverage_missing`. Conserva el último Top-10 CT2L como
   diagnóstico y cuenta como fallo en las métricas primarias de ese
   brazo. Las incidencias de adquisición o ejecución se registran como
   `failed`. Los fallos de oportunidades VLM o la neutralidad de OSM
   pueden conservar un ranking válido con el fallback ordinario. Informar
   de cobertura por brazo y de resultados condicionados a cobertura como
   análisis secundario, con su propio denominador.

### Adaptador del runtime ordinario

El [lanzador de campaña](../../scripts/run_factorial_runtime.py) reutiliza
el montaje de FastAPI y las sesiones ordinarias ampliadas. Los tres
interruptores usan el contrato `InteractiveStart`. El observador simulado
responde mediante `Answer` en modo testigo. El ID de sesión deriva del sello del manifiesto,
de la consulta y de la variante. La reanudación enlaza la misma sesión y
las etapas ya registradas. Una interrupción antes de persistir la sesión
cierra como fallo técnico. Los directorios del expediente se crean por
separado de 8080 y de los históricos.

`prepare` fija los hashes del texto, del catálogo, de los activos de
runtime trazados y del protocolo sin iniciar FastAPI ni modelos.
`run` exige autorización vigente ligada al manifiesto, el perfil
DialogueVPR calificado y el worker visual aprobado. Conserva los
preflight, postflight, cgroups y StageLease ordinarios y la ausencia
de reintentos automáticos. El runtime necesita un inventario
fotográfico y acceso autorizado a una caché local o al proveedor.

Cada pregunta activa el servicio del observador en su propia cuenta Linux.
El lanzador vincula su identidad y la cohorte con `--observer-manifest` y
usa `--observer-socket` durante el recorrido. El resultado del observador
se persiste por ronda antes de entregarlo a la transición ordinaria. El
[protocolo operativo](../../docs/FACTORIAL_SIMULATED_OBSERVER.md) describe aislamiento,
presupuesto, reanudación y procedencia.

El ledger distingue `succeeded`, `valid_without_refinement`,
`coverage_missing` y `failed`. La falta de cobertura de un
refinamiento opcional queda indicada en su etapa aunque exista un
ranking válido. Se registra el tiempo del servicio por etapa y el
tiempo total de la sesión, que incluye preparación y generación de la respuesta simulada.
`evaluate` verifica los 400 terminales y su cierre antes de abrir
el sidecar autorizado. Exporta resultados por consulta y brazo en
JSON y métricas agregadas en CSV.

La comprobación focalizada cubrió los ocho interruptores con un
doble, la sesión ordinaria aislada E0–E3 con tres pausas, el handoff
OSM–VLM, una falta de panel diferenciada de un fallo de adquisición,
y la reanudación del ledger sin relanzamiento. La campaña sigue
pendiente de la calificación de B-11, del cierre metodológico
de la cohorte, de la congelación de los perfiles y de la
autorización del manifiesto definitivo.


## Proyección factorial con los pares CUDA de desarrollo

Los tiempos siguientes son **proyecciones parciales** de 400 ejecuciones
y 50 por variante. El flujo entero sigue sin una Q1 válida ni una cohorte
definitiva. La referencia anterior de **165,89–223,36 h** (aproximadamente
166–223 h), más el diálogo no medido, conserva su valor histórico.
El VLM se proyecta con tiempos del worker completo. Los perfiles CUDA siguen siendo
de desarrollo y la campaña conserva la selección explícita de CPU mientras
se califica la configuración definitiva.

Cada operación se descompone en inferencia o cálculo, verificación de
activos y carga, y el resto de pared. El resto incluye preflight, cierre,
postflight, liberación y la preparación o persistencia que conste en cada
reloj. La liberación externa se verificó en los recibos y queda dentro de
supervisión. Su duración aislada no está disponible de forma homogénea.
La adquisición fotográfica, OSM y Codex se contabilizan aparte.

| Etapa y supuesto | Inferencia o cálculo (s) | Verificación y carga (s) | Supervisión, preparación y liberación (s) | Subtotal (s) |
|---|---:|---:|---:|---:|
| Qwen E0 CUDA, ventana viva | 10,16 | 9,45 | 22,80 | 42,40 |
| Qwen E0 CUDA, estimación de ruta ordinaria | 10,16 | 9,45 | 31,22 | 50,82 |
| Qwen E0 CPU, referencia anterior | 63,15 | 0,34 | 54,68 | 118,17 |
| Qwen CUDA E1, operación ordinaria | 12,06 | 9,47 | 31,35 | 52,88 |
| Qwen CUDA E2, operación ordinaria y revisión pendiente | 13,70 | 9,47 | 30,84 | 54,01 |
| Qwen CUDA E3, operación ordinaria | 10,44 | 9,47 | 30,88 | 50,78 |
| Qwen CPU E1–E3, suma estimada de tres actualizaciones | 186,90 | 1,04 | 95,25 | 283,19 |
| CrossText2Loc FP32 por recuperación exhaustiva de 1.671 candidatos | 0,30 | 4,98 | 29,75 | 35,03 |
| F5.3 CPU restringido, par conforme | 204,02 | 8,40 | 17,87 | 230,28 |
| F5.3 CPU, proxy conservador de la etapa histórica | 218,65 | 0,32 | 58,42 | 277,39 |
| VLM CUDA, cuatro vistas admisibles en un worker residente | 25,84 | 8,37 | 44,59 | 78,79 |
| VLM CUDA, cinco vistas con residencia estimada | 31,09 | 8,37 | 50,47 | 89,93 |
| VLM CUDA, cinco workers de una vista estimados | 51,32 | 42,01 | 139,10 | 232,43 |

- **OSM.** Se estiman 5,13 s por cálculo geométrico activo. F5.3 conserva
  CPU restringido. La generación CUDA de 22,92 s quedó en un terminal
  detenido por telemetría y se excluye de las proyecciones.
- **Adquisición fotográfica VLM.** Se añaden 10,04 s por consulta con VLM,
  tomados de un recorrido de diez descargas. Se conserva la cobertura de
  los cinco tramos. El favorable usa las cuatro vistas que pasaron la
  geometría en el archivo. El esperado permite cinco admisiones y añade
  la mediana del coste de una vista caliente. El conservador reserva
  cinco vistas con ciclos de supervisión propios. La adquisición de un
  panel de nueve fotos de DialogueVPR queda por medir.
- **Codex.** Se usan 3,60 s por respuesta como referencia de una sonda
  previa. Las pruebas reales y la espera por cuota pueden cambiar este
  tiempo. La proyección de **395–397 créditos para hasta 600 respuestas**
  sigue pendiente de la cuenta definitiva.
- **DialogueVPR.** \(D\) representa segundos pendientes por ronda. Incluye
  adquisición del panel, inferencia DQ-Pilot, carga y liberación de ese
  modelo, supervisión y la diferencia entre la latencia real y los
  3,60 s de Codex. Se modela una, dos o tres rondas en los escenarios
  favorable, esperado y conservador. Las actualizaciones Qwen y las
  recuperaciones CT2L correspondientes ya están contabilizadas. Los
  tiempos de Qwen E0 incorporan 8,42 s estimados de preflight adicional
  en el escenario esperado. En el conservador se selecciona CPU de
  antemano para Qwen textual.

Cada cifra con \(D\) expresa una función en segundos. Las noches de ocho
horas se calculan con el techo del acumulado. Se muestran antes de
añadir las etapas pendientes en los brazos con DialogueVPR.

### V1 · D0-O0-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 1,29 | 1,08 | 1,08 | 1 |
| Esperado | 1,43 | 1,19 | 1,19 | 1 |
| Conservador | 2,55 | 2,13 | 2,13 | 1 |

### V2 · D1-O0-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 2,82 + 1D/60 | 2,35 + 50D/3600 | 3,42 + 50D/3600 | 1 |
| Esperado | 4,50 + 2D/60 | 3,75 + 100D/3600 | 4,94 + 100D/3600 | 1 |
| Conservador | 9,20 + 3D/60 | 7,67 + 150D/3600 | 9,80 + 150D/3600 | 2 |

### V3 · D0-O1-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 5,21 | 4,35 | 7,77 + 50D/3600 | 1 |
| Esperado | 5,35 | 4,46 | 9,40 + 100D/3600 | 2 |
| Conservador | 7,26 | 6,05 | 15,85 + 150D/3600 | 2 |

### V4 · D0-O0-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 2,77 | 2,31 | 10,08 + 50D/3600 | 2 |
| Esperado | 3,10 | 2,58 | 11,99 + 100D/3600 | 2 |
| Conservador | 6,59 | 5,50 | 21,35 + 150D/3600 | 3 |

### V5 · D1-O1-V0

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 6,74 + 1D/60 | 5,62 + 50D/3600 | 15,69 + 100D/3600 | 2 |
| Esperado | 8,42 + 2D/60 | 7,02 + 100D/3600 | 19,00 + 200D/3600 | 3 |
| Conservador | 13,91 + 3D/60 | 11,59 + 150D/3600 | 32,94 + 300D/3600 | 5 |

### V6 · D1-O0-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 4,30 + 1D/60 | 3,58 + 50D/3600 | 19,27 + 150D/3600 | 3 |
| Esperado | 6,17 + 2D/60 | 5,14 + 100D/3600 | 24,14 + 300D/3600 | 4 |
| Conservador | 13,25 + 3D/60 | 11,04 + 150D/3600 | 43,98 + 450D/3600 | 6 |

### V7 · D0-O1-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 6,69 | 5,58 | 24,85 + 150D/3600 | 4 |
| Esperado | 7,02 | 5,85 | 29,99 + 300D/3600 | 4 |
| Conservador | 11,30 | 9,42 | 53,40 + 450D/3600 | 7 |

### V8 · D1-O1-V1

| Escenario | Min por consulta | Horas por 50 | Horas acumuladas | Noches acumuladas de 8 h, parte modelada |
|---|---:|---:|---:|---:|
| Favorable | 8,22 + 1D/60 | 6,85 + 50D/3600 | 31,70 + 200D/3600 | 4 |
| Esperado | 10,09 + 2D/60 | 8,41 + 100D/3600 | 38,40 + 400D/3600 | 5 |
| Conservador | 17,95 + 3D/60 | 14,96 + 150D/3600 | 68,36 + 600D/3600 | 9 |

### Acumulado de las 400 ejecuciones

| Escenario | Horas modeladas | Rondas sin latencia completa | Noches de 8 h, parte modelada |
|---|---:|---:|---:|
| Favorable | 31,70 | 200 | 4 |
| Esperado | 38,40 | 400 | 5 |
| Conservador | 68,36 | 600 | 9 |

Cada acumulado añade el número de rondas de la tabla multiplicado por
\(D/3600\). La validación de tiempos completos exige la pregunta DQ-Pilot,
el VLM CUDA en la ruta ordinaria, la cohorte y los preflight/postflight
del flujo sin interrupciones. El presupuesto tampoco incluye las tareas
humanas de recogida y revisión de expedientes. [Mediciones y recibos](../../docs/EXPERIMENTS.md#2026-11-29--pares-f53-y-visuales-en-gb10).

## Recepción de evidencias y estado de calibración tras la consulta CUDA

La ficha conserva las 50 plazas del marco sellado. Por región hay
8 cortas, 9 medias y 8 largas. El archivo local incorpora procedencia,
fecha, coordenada y orientación de cámara para 3.686 registros de
Centro y 3.520 de Retiro. Hay 519 cámaras equirectangulares en Centro
y 177 equirectangulares y 5 esféricas en Retiro. Las 18 fotografías
del muestreo de desarrollo incluyen observaciones revisadas, nueve
por región. Quedan **0/50** expedientes admitidos. Faltan la posición
verificada del observador, su precisión, el vínculo con una vista del
lugar, conservación de autoría y licencia por activo y confirmación
de uso con Codex. Las plazas carecen de un vínculo acreditado con
las fotografías del inventario regional.
Ficha de las 50 plazas (evidencia local) ·
Inventario local (evidencia local).

El custodio necesita un registro por plaza con un texto español original,
coordenadas WGS84, método de medida, precisión de hasta 25 m, fecha,
fotografías de la posición y panorámicas si existen. Registrará el acimut
cuando esté acreditado, los enunciados visibles y su verificación
independiente. Cada vista conserva fecha, origen, autoría, licencia y
autorización de procesamiento en Codex. Los expedientes de calibración
siguen una recogida equivalente con identificadores y ubicaciones
independientes de las 50 definitivas. H38–H61 sigue sellado.

El barrido offline de OSM conserva cuatro valores de β y dos políticas
frente a CT2L. Para β positivo 0,1 hubo 13 movimientos en E0 compartido,
45 en H33 positivo y cero en el control neutral. Se conservaron doce
combinaciones de radio y tamaño mínimo sobre tres rankings ampliados.
Por ejemplo, con mínimo dos, el radio de 0 m dejó 18 candidatos aislados
y el de 50 m dejó 16. Los siete cotejos siguen sin una pareja admisible
texto–referencia–ranking ampliado. Los datos describen sensibilidad y
cobertura. La elección de ponderaciones OSM, presupuesto VLM, reranking
y agrupamiento sigue pendiente de una cohorte de calibración elegible.
Sensibilidad de los archivos de desarrollo (evidencia local).

### Componentes del presupuesto de 400 ejecuciones

La consulta de 8080 quedó detenida durante Qwen antes de presentar un
ranking. Se mantienen como proyecciones parciales **31,70 / 38,40 / 68,36 h**,
en escenarios favorable, esperado y conservador. La serie histórica
es **165,89 / 184,44 / 223,36 h**. El volumen definitivo mantiene las mismas
50 descripciones, ocho variantes, 200 brazos con diálogo, hasta 600
respuestas, `N=50`, `K_dialogue=10` y `K_output=10`. Cada brazo conserva
Recall@K y GeoRecall@K.

| Componente adicional o supuesto de coste | Estado |
|---|---|
| Inferencia y supervisión de DialogueVPR | Pendientes de una Q1 válida y un recorrido completo. |
| Adquisición del panel DialogueVPR | Pendiente de medir con el mínimo operativo de nueve fotos. |
| Actualizaciones textuales | Incluidas con los tiempos de desarrollo para Qwen E1–E3. El coste efectivo depende de las rondas completadas. |
| Recuperaciones posteriores | Incluidas como tramos CT2L FP32 de 35,03 s por recuperación, antes de medir su recorrido continuo. |
| Respuestas de Codex | Se modelaron 3,60 s por respuesta como referencia de desarrollo y 395–397 créditos provisionales. Quedan por acreditar la cuota, el coste efectivo y las esperas. |
| Transferencias entre equipos | Pendientes de ubicación, acceso, peso de los activos y autorización. |

El saldo debe verificarse en la cuenta Codex definitiva, con el número
de llamadas, créditos disponibles y fecha de vigencia. Para la prueba de
aislamiento hacen falta los dos UID, el grupo del socket y la ruta y
permisos del GT bajo custodia. Antes de congelar la campaña se comprobará
que el ejecutor no puede leer el GT y que la proyección al modelo
se limita a las evidencias del expediente observacional.

## Preparación de expedientes con fuentes visuales autorizadas

La criba offline cruzó, en EPSG:25830, los 259 puntos de visita del
marco sellado con los metadatos regionales Mapillary ya archivados.
Solo se contabilizó la existencia de una cámara en dos radios de
búsqueda. Las 25 plazas de cada zona conservan orden y estratos, con
asignación de punto pendiente.

| Región | Puntos del marco | Cámara a ≤25 m | Cámara a ≤100 m | Panorámica a ≤25 m | Panorámica a ≤100 m |
|---|---:|---:|---:|---:|---:|
| Centro | 166 | 33 | 90 | 9 | 29 |
| Retiro | 93 | 21 | 73 | 2 | 20 |

Las columnas son acumuladas por radio. Los radios sirven para buscar
vistas. La precisión del observador debe acreditarse con su propio
método y evidencia. El cruce deja 0/50 expedientes admitidos y 0/50
asignaciones definitivas. El orden del marco se conserva aunque una
reserva posterior tenga mejores imágenes. Cobertura y huella del marco (evidencia local).

### Flujo por plaza

1. El custodio recupera la plaza y el punto que le corresponda en el
   orden vigente. Registra accesibilidad e independencia frente a
   calibración, desarrollo y otras plazas. Usa la reserva preordenada
   si procede una exclusión conforme al protocolo y registra el motivo
   antes de cualquier inferencia.
2. Busca primero observaciones de campo disponibles y fotos originales
   con procedencia verificable. Si hace falta complementar la escena,
   consulta panorámicas o secuencias autorizadas desde la posición
   aproximada. Mapillary permite preseleccionar por fecha, tipo de
   cámara, orientación, posición y secuencia. Conserva la fuente de
   posición y acimut como metadatos, el autor, fecha e identificación
   del activo, licencia, URL de origen, hash y permiso de procesamiento.
   [Licencia y atribución Mapillary](https://help.mapillary.com/hc/en-us/articles/115001770409-CC-BY-SA-license-for-open-data) ·
   [Posiciones calculadas por Mapillary](https://help.mapillary.com/hc/en-us/articles/115001778685-Mapillary-Time-Travel-feature-view-changing-scenes-over-time).
3. Acredita el punto del observador con una medición de campo y su
   incertidumbre, o con una reconstrucción revisada a partir de
   referencias cartográficas independientes y varios elementos visibles.
   Documenta método, precisión de hasta 25 m, fecha y revisión. La
   ortofoto PNOA o cartografía de precisión conocida sirve de apoyo
   para contrastar la posición. Una foto de Wikimedia Commons
   puede complementar elementos visibles si la ficha permite verificar
   perspectiva, captura y condiciones de uso del archivo concreto.
   [Ortofotos PNOA](https://pnoa.ign.es/pnoa-imagen/visualizadores-y-servicios-web) ·
   [Licencia IGN/CNIG](https://www.ign.es/web/politica-datos) ·
   [Reutilización en Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons%3AReuse).
4. El revisor coteja el literal con la perspectiva del observador, la
   escena fechada y la observabilidad de cada evidencia. Contrasta el
   acimut y el campo de visión para sostener izquierda, derecha y demás
   relaciones egocéntricas. Registra discrepancias por cambios de fecha,
   oclusión, panorámica desplazada o secuencias de la misma vista. Para
   una descripción humana se conserva el texto original. La
   ficha enlaza cada enunciado admitido a uno o más activos.
5. El custodio sella el expediente tras verificar los hashes, el texto
   exacto, precisión y método, la revisión independiente y autorización
   de cada vista. La referencia, las coordenadas y los identificadores
   de las fuentes permanecen en custodia privada. El ejecutor recibe el
   ID opaco de consulta y la descripción bajo el contrato vigente.

Son automatizables el inventario, la búsqueda preliminar y la deduplicación
por secuencia o hash, el control formal de metadatos y la preparación
del dossier. Con fotografías de campo completas o panorámicas contrastables
se puede preparar un borrador con ese flujo. Requieren intervención humana
la verificación de posición y precisión, orientación ambigua, autoría o
permisos inciertos, correspondencia de fecha o perspectiva y descripciones
de campo. Cuando falten vistas contrastables o se desconozca la posición,
la recogida en campo es la vía de preparación. Las 50 plazas siguen
pendientes de comprobación humana para admisión.

### Calibración independiente con descripciones sintéticas

**Actualización aprobada el 13 de diciembre.** Se admiten como fuentes las referencias exteriores digitales verificables y, si falta evidencia, las medidas directas autorizadas. El [procedimiento de seis referencias](Calibraciones/README.md#cobertura-digital-de-los-seis-sectores) mantiene el orden y las reservas de custodia. Las reconstrucciones y los 21 requisitos específicos de las fuentes anteriores quedan como antecedentes. Solo se conserva una toma si la posición de cámara, fecha, incertidumbre, contraste independiente y exclusiones quedan acreditados. El cambio no alcanza a las 50 descripciones.

La autorización vigente cubre la redacción de textos sintéticos a
partir de fotos reales verificadas en ambas particiones. La
recepción inicial prevé seis ubicaciones, tres por región, con una
descripción corta, una media y una larga en cada región. Las bandas son
25–45, 55–85 y 100–140 palabras. La recogida debe acreditar una precisión
de hasta 25 m y 100 m de separación entre ubicaciones y respecto al
desarrollo histórico y al conjunto definitivo. El custodio registra
las exclusiones en la asignación definitiva según el orden predeclarado.
Fichas de recepción de calibración (evidencia local).

Hay seis fichas preparadas y cero referencias elegibles. Los 18 JPEG del
inventario regional son vistas de desarrollo y carecen de vínculo con una
posición independiente acreditada. La ficha histórica de Plaza Mayor
pertenece al trabajo previo de observación. Las siete referencias históricas
siguen en 0/7 para métricas sobre el catálogo ampliado. La recogida arranca
con fotos propias fechadas y una medición de campo. Una fuente alternativa
requiere verificación del punto de toma, la fecha y el permiso aplicable.

El custodio prepara vistas saneadas y enunciados observables, con la
orientación cuando esté acreditada. Codex recibe ese material para redactar
el literal en español. Un revisor vincula cada frase a una o más vistas y
registra lo que queda fuera de campo, resulta ilegible o depende de una
orientación desconocida. Si faltan observaciones para alcanzar la banda,
se recogen vistas adicionales compatibles. El expediente privado conserva
posición, precisión, fotos, hashes, fecha, procedencia, versión de Codex,
instrucciones y revisión. La inferencia recibe el ID opaco y el literal.

La calibración puede arrancar con E0 al disponer de expedientes admitidos
y autorización de ejecución. Se propone un contraste pareado por ajuste
sobre los mismos textos y reservas, con los siguientes límites.

| Componente | Contraste inicial propuesto |
|---|---|
| Ponderación OSM | CT2L frente a ajuste positivo β = 0,10 con la cobertura mínima vigente. Reutilizar los dictámenes geométricos. |
| Presupuesto VLM | Una vista frente a un máximo de cuatro. Congelar el orden de oportunidades por tramo y reutilizar los veredictos de entradas idénticas. |
| Reranking | Orden de entrada frente a `original_beta_0.1` con los mismos claims. Registrar promociones, pérdidas y fallback por ausencia, rechazo o neutralidad. |
| Agrupamiento | 0 m frente a 25 m con mínimo de dos. Medir estabilidad y aislamiento sobre el mismo Top-10. |
| Cobertura | Registrar vistas geométricamente compatibles, admitidas y distintas por región y tramo. Mantener como dato el déficit para el panel de nueve. |
| Observador | Cotejar el soporte de las respuestas Q1–Q3 y su coste con las evidencias privadas, incluidas las respuestas que expresan que algo no se distingue. Requiere DialogueVPR calificado y el observador acreditado. |

El evaluador accede a las referencias elegibles después de sellar los
rankings. Publica sus denominadores con Recall@1/5/10 y GeoRecall@1/5/10.
La revisión de texto cuantifica soporte por frase y cumplimiento de banda
y contrasta el estilo con descripciones humanas de campo de calibración
cuando estén disponibles. El ajuste de configuraciones se limita a
calibración según el protocolo vigente. H38–H61 permanece sellado.

### Seis fuentes visuales examinadas para calibración

La primera revisión examinó seis fotografías de autores identificados
mediante las miniaturas de Wikimedia Commons, tres por zona. Se
registraron la fecha, la posición nominal de cámara y el rumbo cuando
figuraba en la fuente. Las miniaturas y sus hashes quedan en el
expediente privado junto con las observaciones visibles. La menor
separación nominal de la primera criba es 266 m. El custodio comprobará
la independencia respecto al desarrollo anterior y las posiciones que
se asignen a la cohorte sellada.
Registro de fuentes y pendientes por ubicación (evidencia local).

| Zona | Banda propuesta | Toma | Evidencia y verificación pendiente |
|---|---|---|---|
| Centro | Corta | [Puerta Cerrada](https://commons.wikimedia.org/wiki/File:Cruz_-_Plaza_de_Puerta_Cerrada_-_Madrid_01.jpg) | Reconstruir el punto de cámara con el pedestal y el borde de calzada. Acreditar su incertidumbre. |
| Centro | Media | [Plaza de España](#plaza-de-españa--expediente-preparado-para-revisión-independiente) | Verificar los anclajes, los parámetros ópticos y el control independiente del borrador. |
| Centro | Larga | [Plaza de la Paja](https://commons.wikimedia.org/wiki/File:Visual_Plaza_de_la_Paja.jpg) | Identificar un elemento fijo previo a la reforma y resolver ambos ejes de la posición. Error y rumbo EXIF figuran a cero. |
| Retiro | Corta | [Estatua de Don Enrique II](https://commons.wikimedia.org/wiki/File:Don_Enrique_II-Madrid-Retiro_Park_02.jpg) | Identificar los elementos de la vista de contexto y verificar la posición y el acimut de la toma. |
| Retiro | Media | [Estanque del Palacio de Cristal](https://commons.wikimedia.org/wiki/File:Vista_-_Estanque_del_Palacio_de_Cristal_-_Madrid_01.jpg) | Identificar el surtidor y el adorno fijo junto a la orilla antes de ajustar la posición. |
| Retiro | Larga | [Estanque Grande](https://commons.wikimedia.org/wiki/File:Estanque_Grande_del_Buen_Retiro._Madrid.jpg) | Resolver el control angular independiente y el margen del punto de visita con las alternativas de 2015 y 2026. |

Los recuentos quedan en **0/6 admitidos** y **1 borrador** privado.
Wikimedia devolvió HTTP 429 en cuatro lecturas parciales de EXIF
original. Las tomas complementarias deben tener fecha y perspectiva
compatibles con la fotografía de origen.

### Plaza de España — Expediente preparado para revisión independiente

Se leyó el EXIF del JPEG original y se cotejó su SHA-1 con el publicado
por Wikimedia Commons. La posición y la fecha de toma coinciden con
la ficha del archivo, donde WMrapids declara autoría propia y CC0 1.0.
El tag GPS 31, `GPSHPositioningError`, contiene 48430/11407 m, que se
redondean a **4,25 m reportados**. Los tags 16 y 17 indican **54,89°**
respecto al norte verdadero. La precisión sigue pendiente de acreditación.
[Ficha de Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Plaza_de_Espa%C3%B1a,_Madrid_-_Night.jpg) ·
[Especificación EXIF](https://www.cipa.jp/std/documents/e/DC-008-2012_E.pdf) ·
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

Desde la posición EXIF, el snapshot OSM sitúa el Edificio España a
36,64° y la Real Compañía Asturiana de Minas a 55,84°, usando la media
de los vértices de cada huella como anclaje. El rótulo RIU se ve a la
izquierda del edificio con cúpula, en el mismo orden angular.
El acimut EXIF queda a la derecha del anclaje del edificio que aparece
aproximadamente centrado. Se acredita la compatibilidad del orden de
las fachadas. El punto exacto, su incertidumbre y el rumbo efectivo
requieren comprobación independiente.
[Edificio España](https://www.esmadrid.com/informacion-turistica/edificio-espana) ·
[Real Compañía Asturiana de Minas](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos-y-Edificios-Singulares/Edificios-singulares/Real-Compania-Asturiana-de-Minas/?vgnextchannel=83bc3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=6e08f7d9560a4510f7d9560a45102e085a0aRCRD).

El expediente existente conserva la miniatura, el enlace al original,
sus huellas, la lectura EXIF, el cotejo angular y el borrador sintético
de **65 palabras**.
El revisor debe acreditar la posición con incertidumbre de hasta 25 m,
contrastar la orientación cuando se use para sostener un enunciado
y ligar el texto a la vista fechada. El custodio verifica la separación
de al menos 100 m respecto a las demás ubicaciones de calibración,
el desarrollo histórico y la cohorte definitiva, verifica el permiso de
procesamiento y sella el literal tras la revisión. La admisión sigue
pendiente. Expediente privado y criterios de revisión (evidencia local).

El cotejo por enunciado vinculó los cinco fragmentos del borrador a la
miniatura de 960 × 720 por hash. Clasificó arquitectura y formas fijas,
y dejó registrada la iluminación como condición de la toma. La imagen
sostiene relaciones dentro del encuadre y rasgos visibles. La ficha de
Turismo Madrid y el documento municipal corroboran el entorno urbano.
La revisión del titular y la incertidumbre métrica del punto siguen
pendientes. Cotejo privado (evidencia local) ·
[Torre de Madrid](https://www.esmadrid.com/informacion-turistica/torre-madrid) ·
[Documento municipal](https://www.madrid.es/UnidadesDescentralizadas/UrbanismoyVivienda/Urbanismo/PlazaEspa%C3%B1a/InformacionRelacionada/Ficheros/documentoinformativoplazaespa%C3%B1a.pdf).


### Metadatos de cámara revisados el 5 de diciembre

Las seis fichas públicas siguen atribuyendo una posición y un rumbo a la
cámara y publican la licencia del archivo. Plaza de España indica CC0
1.0. Las otras cinco fichas indican CC BY-SA 4.0.
[Puerta Cerrada](https://commons.wikimedia.org/wiki/File:Cruz_-_Plaza_de_Puerta_Cerrada_-_Madrid_01.jpg) ·
[Plaza de España](https://commons.wikimedia.org/wiki/File:Plaza_de_Espa%C3%B1a,_Madrid_-_Night.jpg) ·
[Plaza de la Paja](https://commons.wikimedia.org/wiki/File:Visual_Plaza_de_la_Paja.jpg) ·
[Don Enrique II](https://commons.wikimedia.org/wiki/File:Don_Enrique_II-Madrid-Retiro_Park_02.jpg) ·
[Palacio de Cristal](https://commons.wikimedia.org/wiki/File:Vista_-_Estanque_del_Palacio_de_Cristal_-_Madrid_01.jpg) ·
[Estanque Grande](https://commons.wikimedia.org/wiki/File:Estanque_Grande_del_Buen_Retiro._Madrid.jpg).

El reintento acotado de las cuatro lecturas pendientes recuperó la
cabecera EXIF de Puerta Cerrada y de Don Enrique II. Ambos originales
contienen coordenadas WGS84 y rumbo verdadero, 240,18° y 242,15°,
respectivamente. Sus cabeceras carecen del tag de error horizontal. Las
solicitudes de Palacio de Cristal y Estanque Grande devolvieron HTTP 429.
Cada original recibió una solicitud limitada a 512 KiB. Los prefijos
recuperados y los recibos de los cuatro intentos quedan fuera de Git.
Recibos de las cabeceras (evidencia local).

La consulta de metadatos de Wikimedia Commons devolvió coordenadas, fecha
de la toma y rumbo para las dos fichas cuyo JPEG respondió HTTP 429. En
los campos publicados de ambas fichas falta el error horizontal GPS. En
estos dos casos siguen pendientes la lectura directa del original y la
delimitación independiente de la posición de cámara.
Recibo de la consulta de metadatos (evidencia local).

La admisión permanece en 0/6. Para Puerta Cerrada, el cotejo independiente
debe delimitar la posición de cámara mediante la cruz y los bordes de
calzada visibles. Para Don Enrique II, debe comprobar el encuadre junto a
la estatua e identificar la posición sobre una vista de contexto. El IGN
publica el RMSE planimétrico del producto PNOA. La incertidumbre del punto
de cámara debe incorporar además la identificación y delimitación de ese
punto en la vista, documentadas por el revisor.
[Especificaciones técnicas del PNOA](https://pnoa.ign.es/pnoa-imagen/especificaciones-tecnicas).

#### Contraste cartográfico independiente para Plaza de España

Se localizó una cartografía municipal obtenida del vuelo del 7 de
abril de 2022, posterior a la remodelación y anterior a la captura
de agosto. La farola de la vista, el borde del pavimento y las fachadas
son referencias que podrían delimitar el punto de toma. La consulta en
un entorno de la posición publicada recuperó 153 registros de farolas,
14 de bordillos y uno de edificios. Las respuestas descargadas omitieron
las geometrías y el control GeoJSON devolvió geometría nula. Quedan
registrados el alcance y las huellas de las consultas. Sigue pendiente
identificar la farola y dos referencias fijas en cartografía con
geometría verificable y cuantificar la incertidumbre de la cámara.
[Cartografía municipal](https://sigma.madrid.es/hosted/rest/services/CARTOGRAFIA/CARTO_AMBITO_PLAZA_ESPANA/MapServer) ·
[Ficha del original](https://commons.wikimedia.org/wiki/File:Plaza_de_Espa%C3%B1a,_Madrid_-_Night.jpg) ·
Recibo de capas (evidencia local).

La descarga municipal de la cartografía en SHP aporta la geometría
que faltaba en las respuestas del servicio. La capa EPSG:25830 contiene
240 puntos de farola, con 24 en el recorte de 120 × 120 m alrededor
del geotag. Se representaron sobre la ortofoto del mismo vuelo de
abril de 2022. Un inventario de alumbrado de viales consultado aparte
aportó diez puntos en su rectángulo de búsqueda. El punto de la
cartografía más próximo al geotag queda a 2,18 m, con un acimut de
cuadrícula de 131,98°. Su correspondencia con la farola de la vista
no está acreditada. El recorte deja identificables los bordes de
pavimento y las alternativas para revisar la posición, que sigue
pendiente de incertidumbre independiente.
[Cartografía municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
[Ortofoto del vuelo](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2022_1.5_VP_ORTO_2022_PLAZA_ESPANA_2022_1.5_10) ·
Lámina (evidencia local) ·
Procedencia y huellas (evidencia local).

El JPEG original de Plaza de España coincide con el SHA-1 publicado. Su
EXIF declara rumbo verdadero de 54,89°, focal equivalente de 26 mm y
un valor de 4,25 m para `GPSHPositioningError`. Se cotejaron seis marcas
de cubiertas con la ortofoto verdadera y con cotas numéricas del MDS
municipal de 2023. El ajuste exploratorio dio un RMS de 23,16 px,
alcanzó el límite superior de altura de cámara y situó detrás de la
cámara ajustada la cúpula visible de la Asturiana de Minas, reservada
para comprobación. Al variar la focal un 8 %, la posición ajustada se
desplazó hasta 16,70 m. Se descartó la posición ajustada. El dato de
4,25 m queda registrado como metadato del dispositivo y la incertidumbre
independiente de cámara sigue pendiente.
[Original de WMrapids, CC0](https://commons.wikimedia.org/w/index.php?title=File:Plaza_de_Espa%C3%B1a,_Madrid_-_Night.jpg&oldid=1101958043) ·
[Ortofoto del Ayuntamiento, CC BY 4.0](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2023_10_VC) ·
[MDS municipal 2023](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=MDS2023) ·
Lámina del contraste (evidencia local) ·
Medidas, marcas y huellas (evidencia local).

### Mosaicos para la revisión de las seis posiciones

Cada ficha reúne su fotografía pública cotejada por huella y un
mosaico original de 3 × 3 teselas PNOA 2023 a zoom 18, con norte,
escala local y georreferenciación EPSG:3857. Se verificaron los dos
PMTiles de origen, los 54 registros de tesela y las seis miniaturas.
La marca identifica el geotag nominal publicado. Cada expediente
indica qué referencias físicas debe cotejar un revisor antes de
admitir la posición con incertidumbre de hasta 25 m. La resolución
del producto y la escala de la lámina documentan el soporte
cartográfico. La incertidumbre de la toma sigue pendiente en las
seis referencias y la admisión queda en 0/6.
Lámina local (evidencia local) ·
Procedencia y georreferenciación (evidencia local) ·
[PNOA 2023](https://pnoa.ign.es/pnoa-imagen/ortofotos-pnoa-anuales).

Las seis coordenadas nominales caen dentro de las celdas de su región.
El par nominal más próximo, Don Enrique II y Estanque Grande, está a
265,76 m. El cotejo cubre las 15 parejas de las fuentes públicas. La
separación respecto a desarrollo y evaluación corresponde al custodio
tras validar las posiciones de cámara.
Distancias nominales (evidencia local).

#### Comprobación del 6 de diciembre

La reproyección de los seis geotags a EPSG:3857 reprodujo sus posiciones
nominales en los mosaicos con diferencias inferiores a 0,0001 píxeles.
Se cotejaron las seis miniaturas por SHA-256. Esta precisión corresponde
al cálculo de reproyección. Las incertidumbres de cámara siguen pendientes
y el recuento de admisión es 0/6.
Recibo y coordenadas de píxel (evidencia local).

En Plaza de la Paja, el original de 4.032 × 3.024 px coincide con el
SHA-1 publicado. Su EXIF declara rumbo verdadero 0°, focal equivalente
de 24 mm y error GPS de 0 m. La toma muestra a la derecha los números
3 y 4. La inscripción de Vanila se cotejó con el registro municipal de
marzo de 2020 y la fachada del número 4 con el catálogo de arquitectura.
Desde el geotag, los portales están a 23,65 m con rumbo 154,01° y a
42,03 m con rumbo 169,56°. Ambos quedan fuera del encuadre que
predice el rumbo declarado. La rejilla y el árbol del primer plano
siguen siendo candidatos a un cotejo en campo. La incertidumbre y la
posición de cámara quedan pendientes.
[Original de Jorgecft](https://commons.wikimedia.org/w/index.php?oldid=953655652) ·
[Registro municipal de Vanila](https://sede.madrid.es/portal/site/tramites/menuitem.b4c91589e7f6a5d829da39e5a8a409a0/?vgnextchannel=257865dd72ede410VgnVCM1000001d4a900aRCRD&vgnextoid=da3d3d42311e0710VgnVCM2000001f4a900aRCRD) ·
[Ficha del número 4](https://fcoam.eu/guia/F1/F1.310.htm) ·
Lámina PNOA (evidencia local) ·
Cálculo reproducible (evidencia local).

El WMS histórico del IGN aporta dos ortofotos de la plaza anteriores
a la reforma documentada por el Ayuntamiento en 2021. Las respuestas
`GetFeatureInfo` acreditan fecha y resolución de 0,25 m para 2017
y 2020. En ellas se distinguen elementos de la explanada anterior
que cambiaron antes del mosaico de 2023. El contraste con tres
cornisas de la fachada y los dos portales dio un intervalo de
sensibilidad de 62–121 m de separación respecto al geotag. Al
proyectar la nube sobre la ortofoto, gran parte queda fuera de la
explanada. Se descarta usar ese ajuste como posición de cámara.
Queda por medir un punto fijo a pie de foto, como la rejilla, y
confirmar sobre qué elemento cae el punto métrico de cada ancla.
[WMS y ortofotos PNOA](https://pnoa.ign.es/pnoa-imagen/visualizadores-y-servicios-web) ·
[Reforma municipal](https://www.madrid.es/portales/munimadrid/es/Inicio/Actualidad/Noticias/Mas-espacio-para-el-peaton-y-recuperacion-de-zonas-verdes-en-la-plaza-de-la-Paja/?vgnextchannel=a12149fa40ec9410VgnVCM100000171f5a0aRCRD&vgnextfmt=default&vgnextoid=4b27252dbbb6d710VgnVCM2000001f4a900aRCRD) ·
Huellas y metadatos de los dos vuelos (evidencia local) ·
Cálculo de sensibilidad (evidencia local).

En el estanque del Palacio de Cristal, el jarrón de piedra del primer
plano es compatible con los adornos de la balaustrada del frente del
Palacio descritos por el Ayuntamiento. El original de 7.360 × 4.912 px
coincide con el SHA-1 publicado. Su EXIF declara acimut verdadero de
142,3°, focal equivalente de 28 mm y carece de campo de error horizontal.
El geotag cae en el entorno de ese frente en la ortofoto. Quedan por
identificar el jarrón individual y el punto desde el que se hizo la toma.
[Original de Javier Perez Montes, CC BY-SA 4.0](https://commons.wikimedia.org/w/index.php?title=File:Vista_-_Estanque_del_Palacio_de_Cristal_-_Madrid_01.jpg&oldid=1038582296) ·
[Ficha municipal del estanque](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos/Monumentos-urbanos/Estanque-del-Palacio-de-Cristal/?vgnextchannel=8fac3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextoid=0a58091d1b9c4510091d1b9c45102e085a0aRCRD) ·
Cotejo del original (evidencia local).

#### Puerta Cerrada, discrepancia entre el geotag y el encuadre

El elemento 40421 del PGOUM 97 y el nodo 3649181141 del snapshot OSM
identifican la cruz y se separan 5,34 m. Desde el geotag de la cámara
los dos anclajes quedan a 22,88 m y 22,09 m. Sus acimutes difieren
72,59° y 59,10° del rumbo EXIF. La cruz ocupa gran parte del encuadre.
Con los 5,30 m que suman pedestal y cruz según la ficha municipal, la
focal EXIF equivalente y una cámara central ideal, el ángulo medido
implica una distancia a la vertical del monumento de hasta 6,94 m bajo
las hipótesis del cotejo. El cálculo usa regiones de píxeles de la
miniatura, sin calibración del objetivo. El desacuerdo deja el geotag
pendiente y orienta la reconstrucción presencial hacia los bordes de
calzada y el pedestal. La incertidumbre de la toma sigue sin acreditar.
[Ficha municipal](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos-y-Edificios-Singulares/Monumentos/Cruz-Puerta-Cerrada/?vgnextchannel=8fac3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=c0b8091d1b9c4510091d1b9c45102e085a0aRCRD) ·
[Capa del PGOUM 97](https://sigma.madrid.es/hosted/rest/services/PGOUM97/PG_ELEMENTOS_SINGULARES/MapServer/1) ·
Cotejo reproducible (evidencia local).

El original orientado de 4.912 × 7.360 px permite contrastar dos
segmentos. La ficha municipal separa los 2,40 m de la cruz y los 2,90 m
del pedestal. Con los 21 mm EXIF y el sensor de 35,9 × 24,0 mm, la
apertura entre los rayos centrales de la cruz es 24,76° y la del conjunto
45,65°. Para un segmento de longitud `L` y una apertura aguda `α`,
la distancia máxima entre la cámara central y el punto medio es
`L / (2 tan(α / 2))`. El escenario nominal ideal limita la distancia al
eje del monumento a 5,47 m con la cruz y 6,30 m con el conjunto.
El muestreo de regiones de píxeles, focal y punto principal, con holguras
adicionales en altura, desplazamiento lateral y ángulo, lleva las cotas
a 9,83 y 9,97 m. Queda una separación superior a 11,24 m respecto al
geotag aun desplazando el anclaje de la ortofoto 0,70 m hacia él.
Estos valores describen un contraste bajo hipótesis. Quedan pendientes
la calibración óptica y la posición horizontal con incertidumbre
independiente.
[Especificaciones del fabricante](https://www.ricoh-imaging.co.jp/english/products/k-1-2/spec/) ·
Regiones de lectura (evidencia local) ·
Sensibilidad reproducible (evidencia local).

#### Don Enrique II, identificación de la estatua y rumbo pendiente

La inscripción visible coincide con la ficha municipal, que documenta
la estatua de 2,75 m y su pedestal de 1,45 m. El nodo OSM 4621795351 del
snapshot del Retiro queda a 4,65 m del geotag. El acimut de ese punto
hacia el nodo es 326,70°, frente a los 242,15° declarados en la cabecera
EXIF. La figura se ve centrada en la miniatura. El cotejo identifica la
escena y deja pendiente la orientación y la reconstrucción de cámara.
[Ficha municipal](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos-y-Edificios-Singulares/Ano-Galdos/Enrique-II/?vgnextchannel=05d3f7c815430710VgnVCM2000001f4a900aRCRD&vgnextfmt=default&vgnextoid=a908091d1b9c4510091d1b9c45102e085a0aRCRD) ·
Cotejo del anclaje (evidencia local).

Se recuperaron también los dos JPEG completos de Puerta Cerrada y de
Enrique II. Los tamaños y los SHA-1 coinciden con la publicación de
Commons. Ambos originales tienen 7.360 × 4.912 píxeles y orientación
EXIF 8, que muestra el encuadre vertical. La focal equivalente es
21 mm para la cruz y 77 mm para la estatua. El campo de error horizontal
GPS no figura en ninguno. Los encuadres completos muestran los bordes de
la isla de pavimento y la rejilla ante la cruz, y el pedestal, el banco
y el seto en la vista de Enrique II. La posición métrica sigue pendiente
de correspondencias verificadas entre la escena y la cartografía.
[Original de Puerta Cerrada](https://commons.wikimedia.org/w/index.php?title=File:Cruz_-_Plaza_de_Puerta_Cerrada_-_Madrid_01.jpg&oldid=1122200784) ·
[Original de Enrique II](https://commons.wikimedia.org/w/index.php?title=File:Don_Enrique_II-Madrid-Retiro_Park_02.jpg&oldid=1208969930) ·
Huellas y EXIF (evidencia local).

El inventario municipal repite ocho centros, sus identificadores y la
misma fecha declarada de instalación en las ediciones 2024, 2025 y
2026. Cuatro registros carecen de código de modelo y quedan primero
en la visita por el aspecto pétreo y la ausencia de respaldo que se
ven en la toma de contexto. El centro más próximo queda a 6,35 m del
anclaje de la estatua. Falta identificar el extremo y el tronco que
aparecen en el encuadre y medirlos desde el suelo. La alineación de los
centros orienta la visita y la orientación de cada banco sigue abierta.
Cotejo y orden de visita (evidencia local) ·
[Inventario municipal de bancos](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL).

#### Contraste con el inventario municipal de monumentos

El inventario municipal aporta la posición de la estatua de Enrique II
(registro 408269). Dista 4,95 m del punto OSM y 7,83 m del geotag. El
rumbo desde el geotag hacia la estatua difiere 121,16° del EXIF. La
altura publicada de estatua y pedestal es 4,20 m. En la miniatura, los
rayos que pasan por la cabeza y la base forman entre 17,86° y 19,80°
con la focal EXIF de 77 mm y una variación del 3 %. Con cámara central
y altura de toma supuesta entre 1,0 m y 2,2 m, la separación estimada a
la vertical de la figura queda entre 11,94 m y 13,37 m. Este intervalo
es un análisis de sensibilidad a las bandas dibujadas, la focal y la
altura supuesta. La posición requiere una vista con referencias
georreferenciadas o una medición de campo.
[Inventario del Ayuntamiento](https://datos.madrid.es/dataset/300356-0-monumentos-ciudad-madrid) ·
Lámina de medida (evidencia local) ·
Cálculo y datos (evidencia local).

El registro 408223 añade un tercer anclaje para la cruz de Puerta Cerrada.
Dista 22,23 m del geotag y su acimut difiere 56,58° del rumbo EXIF.
En el Palacio de Cristal, el registro 408314 ubica el conjunto del
estanque. Dos vistas públicas de 2026 muestran la balaustrada y sus
jarrones junto al surtidor. Sus geotags distan 14,85 m y 19,89 m del
original de 2025 y permiten preparar el cotejo de las esquinas de la
balaustrada. La posición de cada jarrón y la de la cámara siguen
pendientes. La admisión de la calibración permanece en 0/6.
[Vista de los jarrones](https://commons.wikimedia.org/wiki/File:Jarrones_-_Estanque_del_Palacio_de_Cristal_-_Parque_del_Retiro_-_Madrid_01.jpg) ·
[Vista de detalle](https://commons.wikimedia.org/wiki/File:Jarron_-_Estanque_del_Palacio_de_Cristal_-_Parque_del_Retiro_-_Madrid_01.jpg) ·
Cotejo reproducible (evidencia local).

#### Cuatro recortes de la ortofoto municipal de 2024

El Geoportal entregó cuatro recortes JPEG georreferenciados en
EPSG:25830 a 7,5 cm por píxel de salida. El producto de origen declara
2,5 cm de resolución y un error medio cuadrático de hasta 11 cm. La
petición a escala nativa devolvió una excepción de renderizado. El
centro del elemento claro de la cruz de Puerta Cerrada dista 0,43 m del
inventario municipal y 21,92 m del geotag de cámara. El rumbo de ese
geotag hacia la cruz, 183,35°, amplía el contraste independiente con los
240,18° del EXIF. La cubierta arbórea impide fijar la estatua de Enrique
II en el recorte. Para Plaza de la Paja, la reforma del drenaje separa
la ortofoto de 2024 del suelo fotografiado en 2020.
[Ortofoto del Ayuntamiento de Madrid](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2024_3_20_VC) ·
Consultas, huellas y coordenadas (evidencia local).

Para Enrique II, una vista más amplia de 2023 confirma la disposición
del banco, el seto y el tronco junto al pedestal que aparecen en la
toma de 2026. La consulta acotada al inventario municipal encontró ocho
centros de banco distintos. El más próximo al anclaje de la estatua
queda a 6,35 m. Si la cámara nominal apunta al centro de la estatua,
ese banco queda a 45,21° del eje horizontal, frente a los 8,86° de
semicampo nominal del sensor con 77 mm. El banco fotografiado está
recortado y su centro físico sigue sin identificar. El arbolado impide
cotejarlo en 2024 y el servicio de la ortofoto de 2025 devolvió dos
excepciones de renderizado. El banco queda como referencia de escena
para una reconstrucción de campo con otros elementos medidos.
[Vista de 2023](https://commons.wikimedia.org/w/index.php?oldid=1131432347&title=File:Don_Enrique_II-Madrid-Retiro_Park_01.jpg) ·
[Inventario de bancos](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
Cotejo y lámina (evidencia local).

En el Palacio de Cristal, un punto blanco en el agua del mosaico PNOA
coincide en franja norte con la sombra alargada de la cartografía de
2024. Si corresponden al surtidor, el acimut desde el geotag queda
entre 87,98° y 91,36°. La posición de la columna de agua en la foto y
el rumbo EXIF implican 116,12°–125,36° bajo una cámara central con los
rangos declarados de focal, cabeceo y balanceo. Las bandas se separan
al menos 24,76°. La asociación del surtidor y el jarrón requiere
verificación independiente, igual que la orientación y la posición de
cámara. El conjunto conserva 0/6 referencias admitidas.
Parámetros y huellas (evidencia local).

Un segundo contraste utilizó las dos fotografías de jarrones de 2026
con los rumbos verdaderos publicados de 129,08° y 167,45° y focales de
21 y 77 mm. La columna de agua aparece cerca del centro en la primera
y a la izquierda en la segunda. Con el sensor del fabricante y las
holguras documentadas de focal, cabeceo, balanceo y punto principal,
los rayos de las dos vistas conservan una separación de al menos
31,68° en los escenarios simulados. Si el punto claro de PNOA fuera
el surtidor, el paralaje desde los geotags sería de hasta 10,62°.
El encuadre de 2025 y los dos de 2026 requieren intervalos distintos
de corrección del rumbo. El Ayuntamiento describe un surtidor central
y otros secundarios. Los 17 m publicados corresponden a su alcance
y la altura durante las tomas sigue sin medir. La correspondencia con
el surtidor, la posición de cámara y su incertidumbre quedan pendientes.
[Ficha del estanque](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos/Monumentos-urbanos/Estanque-del-Palacio-de-Cristal/?vgnextchannel=8fac3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=0a58091d1b9c4510091d1b9c45102e085a0aRCRD) ·
[Altura publicada](https://www.madrid.es/portales/munimadrid/es/Inicio/Vivienda-urbanismo-y-obras/Vivienda/Normativa/Estanque-del-Palacio-de-Cristal/?vgnextchannel=e9e431d3b28fe410VgnVCM1000000b205a0aRCRD&vgnextfmt=default&vgnextoid=c56d06909aa2f210VgnVCM2000001f4a900aRCRD) ·
Tres encuadres y parámetros (evidencia local) ·
Gráfico de rumbos (evidencia local).

#### Franjas de pavimento de Plaza de la Paja anteriores a la reforma

La ortofoto municipal de 2019, a 10 cm de resolución, permite señalar
cuatro franjas transversales. Sus posiciones medias quedan entre
16,80 m y 47,65 m al sur del geotag. Se tomaron dos cotas por franja
del MDT municipal de 2025. El gradiente norte de esas cotas es
aproximadamente −7,31 %. La reforma de 2021 separa la fecha del MDT
de la del encuadre y limita su uso a un contraste condicionado.
[Ortofoto de 2019](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2019_10_VC) ·
[MDT municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_MDT_MOSAICO_2025) ·
Muestras de altura (evidencia local).

Se probaron las cuatro correspondencias ordenadas entre tres franjas
marcadas en la foto y esas cuatro candidatas. Con tres focales y altura
de toma entre 0,80 y 2,40 m, el menor residuo central fue 11,79 píxeles
en una lámina de 960 × 720, frente al umbral de 8 píxeles. Nueve de
128 escenarios de sensibilidad cruzaron el umbral al perturbar marcas,
cotas y focal. El ajuste solo estima el eje norte-sur. Queda por
identificar un drenaje individual y verificar un segundo eje con una
referencia terrestre independiente. La posición sigue pendiente.
Cálculo y configuraciones (evidencia local).

### Cotejo acotado de fuentes alternativas para Estanque Grande

El contorno `natural=water` del snapshot local OSM del Retiro se proyectó
junto a los geotags públicos en EPSG:25830. El original de septiembre de 2021
queda dentro del agua, a **35,23 m** del contorno. Su punto de captura y la
posible posición de toma sobre el agua siguen sin acreditar. La ficha del
embarcadero de 2024 también sitúa su punto nominal dentro del polígono.
Ambas quedan fuera de la admisión a falta de evidencia independiente.
[Ficha original](https://commons.wikimedia.org/wiki/File:Estanque_Grande_del_Buen_Retiro._Madrid.jpg) ·
[Embarcadero de 2024](https://commons.wikimedia.org/wiki/File:067_Estanque_Grande_del_Retiro_(Madrid),_angle_nord-est,_embarcador.jpg).

| Fuente | Distancia al contorno desde fuera del agua | Punto más cercano del marco sellado |
|---|---:|---:|
| [Orilla de 2021, Benjamín Núñez González](https://commons.wikimedia.org/wiki/File:Estanque_del_Retiro,_Madrid,_España,_2021_03.jpg) | 4,56 m | 28,53 m |
| [Monumento en 2015, Liberaler Humanist](https://commons.wikimedia.org/wiki/File:Monument_to_Alfonso_XII_of_Spain,_Estanque_del_Retiro,_Madrid,_2015.jpg) | 2,54 m | 17,71 m |
| [Panorama en 2026](https://commons.wikimedia.org/wiki/File:360_panorama_Monument_to_Alfonso_XII_Madrid_2026-08-15_04-29-59_1.jpg) | 13,68 m | 24,84 m |

Cada una de las dos últimas fichas deja un punto del marco a **distancia
nominal** de hasta 25 m. Quedan pendientes el cotejo de los originales y
la incertidumbre de posición, la perspectiva compatible y el dictamen del
custodio. El marco de muestreo y la admisión siguen pendientes de esas
comprobaciones. En Plaza de España, el dato EXIF de 4,25 m sigue siendo el
reportado por la cámara. La ortofoto oficial permite comprobar la posición
frente a referencias fijas con precisión publicada del producto cartográfico.
La incertidumbre del punto de toma requiere su propio cotejo.
Recibo privado del cotejo (evidencia local) ·
[Ortofotos PNOA del IGN](https://pnoa.ign.es/web/portal/pnoa-imagen/ortofotos-pnoa-maxima-actualidad).

#### Comprobación local de los originales y copias

Se inspeccionaron en solo lectura los JPEG de los expedientes
existentes. La copia de Plaza de España de 960 × 720 carece de EXIF
GPS. Los 4,25 m y 54,89° proceden de la lectura archivada del
original y requieren acreditar incertidumbre y orientación del
punto. Se conserva el borrador para revisión del titular. La
fotografía de la orilla de 2021 de 4.032 × 3.024 conserva
coordenadas en EXIF, pero carece de los tags de rumbo e
incertidumbre horizontal. Su punto nominal más próximo queda a
28,53 m del marco. Los originales de las alternativas de 2015 y
2026 no figuran en el directorio local de revisión. Las distancias
de 17,71 m y 24,84 m siguen siendo nominales.
Expedientes de revisión (evidencia local) ·
Cotejo del estanque (evidencia local).

#### Contraste de las dos alternativas originales del Estanque Grande

Los dos originales se recuperaron de Commons, se decodificaron y quedaron
ligados a sus revisiones y huellas SHA-256. Los dos contienen un geotag
EXIF. La fotografía de 2015 muestra el frente del monumento desde la
orilla opuesta. El archivo panorámico de 2026 contiene un primer
fotograma equirectangular de 5.760 × 2.880 y un segundo fotograma en el
contenedor MPO de GoPro. Ningún original declara incertidumbre
horizontal en EXIF.
[Fotografía de 2015](https://commons.wikimedia.org/w/index.php?oldid=1166192440) ·
[Panorámica de 2026](https://commons.wikimedia.org/w/index.php?oldid=1302897354).

En la panorámica se cotejaron tres leones del arco y los dos extremos
de la columnata sur con el mosaico PNOA 2023. El ajuste angular estimó
posición y rumbo sin usar el geotag como entrada. El punto ajustado
queda a 1,22 m del nominal. El error angular absoluto del ajuste es
como máximo 0,37° y llega a 1,40° al excluir y predecir cada ancla.
En 512 perturbaciones de las marcas, el percentil 95 del desplazamiento
fue 2,31 m. La sensibilidad cuantifica el efecto de las marcas manuales.
La revisión de las correspondencias, del posible error sistemático de
la ortofoto y de la costura, y el dictamen de custodia siguen pendientes.
La referencia se conserva como alternativa y la admisión permanece en 0/6.
Lámina de cotejo (evidencia local) ·
Cálculo y recibo (evidencia local) ·
Medidas y huellas (evidencia local).

Se comprobó el margen respecto a los mismos 93 puntos provisionales de
Retiro en EPSG:25830. La lectura EXIF del panorama queda a 24,87 m del
punto más cercano y el ajuste angular a 23,71 m. El margen radial del
ajuste es 1,29 m hasta rebasar los 25 m. La sensibilidad de 2,31 m en
el percentil 95 de marcado supera ese margen. Al considerarla como
desplazamiento radial de prueba, la distancia puede alcanzar 26,02 m.
El original de 2015 queda a 17,70 m con margen geométrico de 7,30 m y
sigue requiriendo una estimación independiente de cámara. El IGN
especifica un RMSE planimétrico máximo de 0,70 m para el producto anual
PNOA de 25 cm de 2017 a 2024. Ese dato se registra como especificación
del soporte cartográfico. La admisión y la asignación del marco siguen
pendientes de medir la incertidumbre de la observación.
Cotejo de margen y huellas (evidencia local) ·
[Especificaciones del IGN](https://pnoa.ign.es/pnoa-imagen/especificaciones-tecnicas-pnoa-anual-y-otros-productos).

Un segundo ajuste usó el panorama original de 5.760 × 2.880 px y la
ortofoto verdadera municipal de 10 cm. Se marcaron los cuatro
pedestales del frente del estanque y un pilar de la columnata sur.
El pilar de la columnata norte quedó reservado para el control.
El ajuste se separa 1,73 m del geotag. El RMS de las cinco marcas
es 0,18°, pero el error del pilar reservado llega a 2,41° y supera
el objetivo de 1,50°. El punto del marco más próximo queda a
25,07 m con el segundo ajuste, frente a 23,71 m con el primero.
El percentil 95 de marcado baja a 1,32 m. Estas dos lecturas
sitúan el punto en distintos lados del umbral de 25 m. La
posición y la asignación quedan pendientes del cotejo independiente.
[Ortofoto del Ayuntamiento, CC BY 4.0](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2023_10_VC) ·
Lámina de las seis marcas (evidencia local) ·
Medidas y sensibilidad (evidencia local).

Se estimó la vertical de la panorámica a partir de tres cantos de
piedra de sectores distintos. Tres planos de rayos, cada uno ajustado
con cinco marcas de un canto, dieron 0,26° de inclinación respecto a
la vertical registrada. Aplicar esa corrección desplazó 0,01 m el
ajuste municipal y dejó el residuo del pilar reservado en 2,42°.
Las 512 perturbaciones de las marcas verticales dejaron ese residuo
entre 2,39° y 2,44° en valor absoluto. La sensibilidad apunta a
revisar las correspondencias cartográficas y las costuras del
panorama. Permanecen pendientes la revisión y la admisión.
Cantos de piedra (evidencia local) ·
Ajuste y sensibilidad (evidencia local).

En el original de 2015 se contrastaron cuatro correspondencias
hipotéticas de las escalinatas con el mosaico PNOA. La focal EXIF
es de 46 mm. Con el ancho de sensor de la ficha de Canon y con
el inferido de la densidad EXIF, los ajustes quedaron a 101,20 m
y 98,27 m del geotag, respectivamente. Ambos situaron la toma en
la vegetación del lado occidental. Al retirar una marca, la
distancia ajustada al geotag osciló entre 60,22 y 113,68 m según
la combinación de marca y ancho. La identidad de las
correspondencias, en especial la del saliente más al norte,
sigue sin verificarse. Se descartó el conjunto de marcas y el
ajuste de 2015 queda pendiente de anclas independientes.
Lámina y cálculo (evidencia local) ·
Medidas y huellas (evidencia local) ·
[Canon EOS 550D](https://tw.canon/en/support/6200065700) ·
[Plano y alzado municipales](https://bibliotecas.madrid.es/UnidadesDescentralizadas/Bibliotecas/BibliotecasPublicas/TeRecomendamos/AvueltasconMadrid/ficheros/Monumento6AlfonsoXII_600.jpg).

Siguen pendientes la validación independiente de posición de
cámara, la incertidumbre, el cotejo del custodio y la revisión
personal. El estado de admisión queda en 0/6 para calibración
y 0/50 para evaluación. Los puntos del marco conservan su orden.

El tokenizador de CT2L cargó el borrador sintético de Plaza de
España en español sin truncar. Son 65 palabras y **114 posiciones**,
112 de contenido más inicio y fin. El SHA-256 del literal es
`42476af024b1d42a22299a371e478bb0c95380ae7ed667670455e494ade476fa`.
Se verificó la huella de la vista asociada. Queda por medir la
consulta cartográfica admitida y sus acumulaciones E1–E3 contra
las 300 posiciones. La galería privada existente queda disponible
para la revisión personal.
Galería privada (evidencia local).

Se midió también una composición cartográfica manual en inglés
del borrador y tres adiciones de ejemplo visibles en el encuadre.
CT2L registró **79 / 101 / 120 / 143 posiciones** incluyendo inicio
y fin, con truncamiento desactivado. Los textos y huellas por
estado se conservan para revisión. La medición usa el tokenizador
sin inferencia Qwen o CT2L y la referencia sigue pendiente de
admisión.
Cotejo privado de composición y tokens (evidencia local).

Se leyeron 512 KiB de cabecera de cada original de las
alternativas de 2015 y 2026 para comprobar su GPS EXIF.
Ambas cabeceras contienen latitud y longitud y carecen de
`GPSHPositioningError` y `GPSImgDirection`. El panorama
es equirectangular y las coordenadas describen un punto
nominal. La posición de cámara y su incertidumbre requieren
acreditación independiente. El recibo identifica las fuentes,
los rangos HTTP 206 y las huellas de los prefijos.
Metadatos extraídos (evidencia local) ·
[Ficha de 2015](https://commons.wikimedia.org/wiki/File:Monument_to_Alfonso_XII_of_Spain,_Estanque_del_Retiro,_Madrid,_2015.jpg) ·
[Ficha de 2026](https://commons.wikimedia.org/wiki/File:360_panorama_Monument_to_Alfonso_XII_Madrid_2026-08-15_04-29-59_1.jpg).

### Contrastes de cámara y controles reservados del 6 de diciembre

En el Estanque Grande, los ajustes de PNOA y ortofoto municipal se
separan 1,88 m entre sí. Para el pilar de la columnata norte, situado a
37,52 m en el segundo ajuste, la diferencia de 2,41° equivale a 1,58 m
de desplazamiento perpendicular respecto al rayo central del panorama.
Al proyectar las esquinas de la caja ortofotográfica y el intervalo de
marca en la foto, los abanicos se solapan de −1,56° a 0,18° respecto a
la marca panorámica. El residuo del centro sigue por encima del criterio
predeclarado de 1,50°. El solapamiento orienta una segunda lectura de
la misma arista física y carece de valor como incertidumbre métrica de
cámara. El umbral de 25 m respecto al marco sigue separando los dos ajustes.
Cálculo y controles (evidencia local).

En Plaza de España se ensayó la posición horizontal usando las
verticales de la vista, el ángulo derivado de la focal y las marcas
cartográficas anteriores. El ajuste prescindió de las cotas del MDS y
reservó la cúpula de la Asturiana de Minas. Las 25 combinaciones
de focal y subconjunto de verticales proyectaron la cúpula detrás de
la cámara y la solución central tocó el borde del rectángulo de
búsqueda. Este método conserva el rechazo de las correspondencias
exploratorias. El siguiente contraste debe identificar una unión
estructural inequívoca en ambas vistas o medir en campo la farola y
el pavimento de la posición de toma.
Marcas verticales (evidencia local) ·
Ajustes (evidencia local).

En Puerta Cerrada se ensayó la posición y el rumbo con tres esquinas
visibles del zócalo, la huella candidata en la ortofoto municipal de
2024 y dos alturas publicadas. El bordillo circular y el sector del
árbol se reservaron para el contraste. Las 324 combinaciones de
orientación, focal, punto principal, ancho y ángulo de huella dieron
alturas de cámara de 3,72–4,35 m, fuera del rango exploratorio de
0,70–2,50 m. El menor RMSE de ajuste fue 15,74 píxeles frente al
criterio de 12. La solución central obtuvo 42,62 píxeles en el
bordillo reservado, frente al criterio de 14. Queda descartada la
correspondencia directa entre el rectángulo claro de la ortofoto y
el zócalo. El cálculo angular anterior sigue acotando la distancia
al eje, y la posición horizontal exige identificar en campo una
esquina del zócalo y un segundo referente terrestre con medida propia.
Lámina planimétrica (evidencia local) ·
Marcado, cálculo y controles (evidencia local).

### Verificaciones pendientes para la recepción de las seis calibraciones

| Referencia | Medición independiente que falta |
|---|---|
| Plaza de España | Identificar una unión estructural en la foto y el ortoproducto, o medir la farola y el punto de pavimento desde el que se reproduzca el encuadre. Reservar la cúpula para el contraste. |
| Puerta Cerrada | Medir una esquina del zócalo al nivel del suelo, la arista del bordillo y otro punto terrestre fuera del pedestal. Comprobar la pose con un punto que quede fuera del ajuste. |
| Plaza de la Paja | Identificar de forma inequívoca un drenaje anterior a la reforma de 2021 y un segundo referente terrestre con medida transversal. Conservar como antecedente el desacuerdo del rumbo EXIF. |
| Palacio de Cristal | Individualizar el jarrón y el surtidor visibles, medir su relación con la balaustrada y verificar la dirección desde el originario punto de cámara. |
| Don Enrique II | Identificar el banco recortado y el tronco desde el suelo, junto al punto de cámara. Comprobar de forma independiente la orientación y la distancia al pedestal. |
| Estanque Grande | Corresponder la misma arista de la columna norte en el panorama y ambas ortofotos. Cotejar el centro con la tolerancia de 1,50° y resolver si la posición y su incertidumbre cruzan el límite del marco de 25 m. |

El revisor registra cada correspondencia, su método, precisión y
fuente. El custodio comprueba distancias, exclusión y separación
antes de admitir los expedientes. Los ajustes exploratorios y las
holguras de sensibilidad quedan disponibles como antecedentes de
la medición. La recepción sigue en 0/6.
[Láminas y referencias de calibración](#mosaicos-para-la-revisión-de-las-seis-posiciones) ·
[Reglas de admisión](#admisión-de-referencias-y-textos-sintéticos).

La lectura del 7 de diciembre distingue en el panorama la arista
vertical exterior del pilar norte. En las ortofotos se reconoce la
columnata por su planta y su cubierta. La sombra y el vuelo del
remate impiden ligar el píxel de la cubierta a esa arista al nivel
del suelo. A los 37,52 m del ajuste municipal, el criterio angular
de 1,50° equivale a 0,98 m transversales. El residuo de 2,41° equivale
a 1,58 m y requiere explicar 0,60 m para superar ese control.
El levantamiento debe registrar la base de esa arista en EPSG:25830,
su incertidumbre y otra arista inequívoca para comprobar el encuadre.
Después se verifica el rayo central de la primera arista fuera del
ajuste y se contrasta la distancia al marco de 25 m con la
incertidumbre resultante.
Lámina panorámica (evidencia local) ·
Detalle ortofotográfico (evidencia local) ·
Control angular reservado (evidencia local).

#### Guía de campo para una recogida en dos recorridos

Agrupar las tres referencias de Centro y las tres de Retiro. Llevar las
láminas ya cotejadas y abrir, en cada lugar, la fila de la tabla anterior.
Identificar primero qué borde o base corresponde al mismo elemento de la
imagen original. Registrar el motivo cuando ha cambiado de aspecto, está
oculto o no se puede reproducir el encuadre. En Plaza de la Paja documentar
si el drenaje preexistente sigue siendo identificable tras la reforma.

1. Fotografiar una vista general que muestre el punto de toma y los
   referentes, y una de detalle por arista o punto inequívoco. Numerar
   los puntos en una copia de la lámina. Conservar los originales y sus
   metadatos de fecha, dispositivo, focal y orientación disponible.
2. Medir por separado la posición de cámara y los puntos fijos del
   ajuste. Para cada uno registrar método, sistema de coordenadas,
   incertidumbre horizontal en metros y soporte original de la medida.
   Si se observa un punto de toma aproximado, registrar el área de
   incertidumbre y el método usado para acotarla.
3. Medir un referente independiente para comprobar la pose. Si se aporta
   un rumbo, anotar su incertidumbre y si se refiere al norte verdadero.
   En Estanque Grande medir la base de la arista exterior del pilar
   norte y otra arista inequívoca. Reservar la primera para el cotejo
   del rayo central de 1,50° y comprobar por separado el límite de 25 m.
   En Plaza de España registrar la base, la unión del farol central
   con el fuste y el extremo superior de la corona. Fotografiar la
   disposición de los brazos y la placa de inventario, si existe.
   Medir el inicio del bordillo de la
   jardinera y otro punto terrestre transversal. Reservar la cúpula
   para comprobar la pose.
4. Antes de abandonar el lugar, comprobar que cada punto tiene una
   correspondencia inequívoca, unidad de medida, incertidumbre y
   fotografía de respaldo. Entregar al custodio originales, lecturas,
   lámina numerada y hoja de medidas. El custodio valida los resultados
   y mantiene la referencia fuera del pipeline de desarrollo.

Usar una fila por lectura de campo. Vincular cada lectura con el
original y con la arista numerada de la lámina. Adjuntar la altura
de cámara si interviene en la comprobación de pose.

| Referencia y punto | Qué se mide | Coordenadas y sistema | Incertidumbre horizontal | Método y fecha | Original y marca en lámina |
|---|---|---|---|---|---|
| | Posición de cámara | | | | |
| | Punto del ajuste | | | | |
| | Punto independiente | | | | |

Para el rumbo, registrar grados, norte de referencia, incertidumbre
angular y método. Entregar la lectura original aunque difiera de la
medición exploratoria. Anotar por separado la causa y la comprobación
que permanece abierta.

El ortoproducto puede acreditar una correspondencia remota si la misma
arista terrestre se distingue en ambas fuentes y queda una comprobación
independiente de la orientación. Las seis referencias tienen alguna de
esas comprobaciones aún abierta. Los mosaicos y candidatos documentados
sirven para preparar la visita y localizar qué medir.

La hoja de campo contiene 21 medidas con su función en el ajuste o el
control y espacio para registrar sistema, lectura, incertidumbre y
original. Llevarla junto con las seis láminas numeradas. La hoja de
las 50 plazas añade a su orden sellado el cotejo municipal, los cruces
de separación prioritarios y los campos de recepción. Completarla
en custodia con las lecturas originales y la revisión del titular.
Hoja de las seis calibraciones (evidencia local) ·
Láminas de marcado (evidencia local) ·
Hoja de las 50 plazas (evidencia local) ·
Recibo y huellas (evidencia local) ·
Verificación del marco, las 50 fichas y su orden (evidencia local).

Para seis visitas del Retiro, llevar también el cotejo de Viales del
Callejero municipal. Cinco puntos nominales caen dentro de un paseo o
plaza identificado y el sexto queda a 3,84 m de un paseo. En cada sitio
queda por verificar el recorrido accesible, el piso y la cota. Las
referencias de cámara se admiten con su comprobación independiente.
Cotejo privado y procedencia (evidencia local).

#### Cobertura de los levantamientos municipales del 8 de diciembre

Se cruzaron los seis geotags públicos de preparación con el índice y
los perímetros de levantamientos topográficos en EPSG:25830. Cada
capa devolvió 815 registros, 814 con geometría utilizable. Se examinó
un radio exploratorio de 100 m alrededor de cada punto nominal para
buscar referencias fijas. Esa distancia pertenece al cotejo de fuentes.
[Fuente municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
Recibo y huellas (evidencia local).

| Referencia | Resultado del cruce y consecuencia |
|---|---|
| Plaza de España | LT261 de junio de 2024 contiene el punto nominal. La documentación y los planos 2D y 3D del levantamiento ofrecen un contraste de campo para los anclajes de la foto de agosto de 2022. La ortofoto municipal de abril de 2022 aporta un cotejo próximo a la fecha de toma. |
| Plaza de la Paja | El perímetro de diciembre de 2026 contiene el punto nominal. La reforma posterior a la foto de 2020 incluyó pavimento y escorrentías. Una rejilla actual requiere correspondencia con documentación anterior a la reforma. |
| Puerta Cerrada | El perímetro más próximo queda a 105,94 m. La medida del zócalo y el control del bordillo siguen pendientes. |
| Don Enrique II | El perímetro más próximo queda a 110,51 m. Sigue pendiente individualizar el banco y el tronco desde el suelo. |
| Palacio de Cristal | El perímetro más próximo queda a 360,28 m. Sigue pendiente el vínculo entre el jarrón, el surtidor y la balaustrada. |
| Estanque Grande | El perímetro más próximo queda a 375,64 m del punto nominal de la fuente de 2021. Sigue pendiente la coordenada terrestre de la arista del pilar norte usada para contrastar la alternativa de 2026. |

[Documentación del levantamiento LT261](https://www.idee.es/resources/presentaciones/JIIDE25/Resumenes/33.pdf#page=5) ·
[Ortofoto de abril de 2022](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2022_1.5_VP_ORTO_2022_PLAZA_ESPANA_2022_1.5_10) ·
[Actuaciones en Plaza de la Paja](https://www.madrid.es/UnidadesDescentralizadas/JuntaDeGobierno/ProyectosNormativos/Modificaciones%20presupuestarias/ficheros/Expediente%20SC%2012%2C7%20%282295%29.pdf#page=4).

Para Plaza de España, la recepción puede usar una farola o arista
identificada en LT261 y la vista de 2022, con cotejo de persistencia
del elemento y la cúpula reservada. Los planos 2D y 3D de LT261
coinciden en las coordenadas horizontales de 404 puntos de
alumbrado. El modelo de datos distingue farola, farola múltiple y
foco. El registro a 2,21 m del geotag corresponde a un foco. En
un entorno de 65 m hay cuatro farolas múltiples, a 26,29, 28,89,
40,50 y 58,92 m del geotag. La lámina sitúa tres de ellas sobre la
ortofoto de 2022. El listado de coordenadas y los planos pertenecen
al mismo levantamiento. El control de posición exige todavía
individualizar la farola de la foto, cotejar un punto fijo adicional
y verificar el encuadre con la cúpula fuera del ajuste. La
incertidumbre de cámara sigue pendiente. Calibración 0/6 y
evaluación 0/50 asignados y admitidos.
[LT261, Ayuntamiento de Madrid](https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/LEVANTAMIENTOS_TOPOGRAFICOS/DOCUMENTACION/LT261.zip) ·
[Modelo de datos municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CM1000_CARTO_ACTUALIZADA) ·
Cotejo y huellas (evidencia local) ·
Lámina de preparación (evidencia local).

#### Comprobaciones remotas y mediciones pendientes

El JPEG de Plaza de España conserva un recorte de Lightroom en XMP
con giro de −4,21°. El rectángulo enderezado reproduce la relación
de aspecto del JPEG. Aplicado a los 26 mm equivalentes del EXIF,
da una focal nominal de 3.028 px y un centro principal aproximado
en (1.367,50, 797,29) px. Se añadieron dos esquinas del volumen alto
del hotel VP, identificadas por la fachada y la ortofoto. Diez
consultas al MDS dieron cotas medianas de 692,219 y 692,452 m. Las
amplitudes de las muestras interiores fueron 0,063 y 0,055 m. La
cúpula quedó fuera del ajuste.
[Metadatos XMP de Camera Raw](https://developer.adobe.com/xmp/docs/xmp-namespaces/crs/) ·
[Hotel VP, b720](https://b720.com/b720-projects/hotel-vp-plaza-espana/) ·
Marcas del hotel y cotas (evidencia local).

M2 fue el único apoyo entre los cuatro que cumplió los límites de
reproyección nominales. Tuvo 19,31 px de RMS y 10,79 px de residuo
en la cúpula reservada. El acimut de cuadrícula de la cámara fue
37,67° y la posición nominal quedó a 2,29 m del geotag. Al variar
la focal ±8 %, la posición de M2 cambió hasta 15,03 m, por encima
de los 12 m del contraste previo. El bordillo de la jardinera está
localizado en LT261 y coincide en planta con la ortofoto de 2022.
Su terminación proyectada quedó fuera de la banda marcada en la
foto nocturna. M2 queda priorizada para verificar altura, apoyo y
encuadre. La distancia al geotag y la sensibilidad son resultados
distintos de una incertidumbre certificada del punto de cámara.
Ajuste y control con cúpula (evidencia local) ·
Bordillo y banda de contraste (evidencia local).

El recorte de la nube municipal de 2023 usó 35 teselas de geometría
I3S. En torno a los cuatro apoyos hay retorno en el pavimento. El
perfil de M2 alcanza 0,35 m sobre la cota nominal en un radio de
1,7 m. El remate queda fuera de lo que permite medir esta fuente.
En la ortofoto del 7 de abril de 2022, las sombras de las luminarias
centrales de M1 y M2 miden 5,68 y 5,64 m. Sus acimutes solares
difieren 0,77°. El cálculo por dirección y fecha, con la pendiente
local de la nube, estima 7,98 m para M1 y 7,89 m para M2. La
sensibilidad de marcado y terreno deja M2 entre 7,31 y 8,46 m.
La hora de vuelo se estimó con la sombra y la fecha publicada.
[Nube del Ayuntamiento de Madrid](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
[Ortofoto del vuelo de abril de 2022](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2022_1.5_VP_ORTO_2022_PLAZA_ESPANA_2022_1.5_10) ·
Marcado de las sombras (evidencia local) ·
Alturas por sombra y terreno (evidencia local).

Al incorporar el remate de M2, el ajuste nominal quedó en
18,44 px de RMS y 8,78 px en la cúpula reservada. Su acimut de
cuadrícula fue 37,64°. La sensibilidad máxima de posición bajó
de 15,03 a 7,47 m en los escenarios de focal y altura considerados.
Dos de nueve ajustes de M2 cumplen a la vez los umbrales de 20 y
60 px. Ninguno de esos dos proyecta el inicio del bordillo dentro
de la banda marcada. M1 falla el control de cúpula en sus nueve
ajustes. La posición e incertidumbre siguen pendientes. La
comprobación de campo puede concentrarse en el inicio del bordillo
y la altura del remate central de M2.
Cotejo de pose con la sombra (evidencia local).

Se comprobó la intersección exacta de los doce tramos del bordillo
de LT261 proyectados con la banda marcada en la fotografía. En
los dos ajustes de M2 que pasan los controles de ajuste y cúpula,
la polilínea queda a 2,04 y 5,32 px de la banda. La comprobación
cubre el espacio entre vértices y confirma que la discrepancia
corresponde a una franja estrecha. Para la recepción siguen
pendientes la correspondencia física en el encuadre, la posición
de cámara y su incertidumbre.
Cálculo y resultados (evidencia local).

El contraste entre vuelos y levantamientos localizó ese tramo en el
borde de la zona ajardinada restituido en abril de 2022. La capa de
bordillos viarios tiene su trazo más próximo a 14,20 m. En la capa de
jardinería, el punto más próximo queda a 0,14 m y el recorrido de
2,02 m tiene una distancia mediana de 0,14 m y percentil 95 de 0,24 m
respecto a LT261. Las capas lineal y poligonal reproducen el mismo
borde del vuelo. La farola M2 queda a 0,18 m en planta y 0,04 m en
cota entre ambos levantamientos.

La proyección del borde 3D de 2022 intersectó la banda marcada en las
dos poses ya estimadas. Con las mismas poses, el trazado de 2024 queda
fuera por 2,04 y 5,32 px. La altura del borde de 2022 supera la de 2024
entre 0,03 y 0,09 m en los puntos cotejados. La cúpula conserva sus
residuos de 25,76 y 8,78 px porque el ajuste no se volvió a ejecutar.
Esta comparación acredita la coincidencia del elemento a escala
decimétrica y su sensibilidad al levantamiento. La recepción requiere
la revisión independiente de la correspondencia en la foto y la
incertidumbre de cámara.
[Cartografía municipal de 2022](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
Cotejo por capas (evidencia local) ·
Bases de las farolas (evidencia local) ·
Proyección 3D en las poses fijas (evidencia local).

Se sustituyó la base de M2 de LT261 por el punto municipal 55.0
de 2022 en las nueve combinaciones archivadas de focal y altura.
Se conservaron el ajuste, los marcados y los umbrales de 20 y
60 px. La cúpula y el bordillo quedaron fuera del ajuste. El cambio
movió la posición horizontal hasta 0,16 m. En la solución nominal,
el desplazamiento fue de 0,14 m y el residuo de la cúpula pasó de
8,78 a 9,25 px. Pasaron el criterio conjunto 3/9 combinaciones con la
base de 2022 y 2/9 con LT261. El cálculo mide la sensibilidad a la
fuente de la base. La identidad de la marca en la foto y el intervalo
de posición de cámara siguen pendientes de comprobación independiente.
Cálculo de sensibilidad y huellas (evidencia local).

Al cruzar esas 18 poses con el bordillo reservado, el trazado de
2022 pasó conjuntamente el ajuste, la cúpula y la banda del bordillo
en cinco combinaciones. El de 2024 pasó en una combinación que usa
la base de M2 de 2022. Las cinco posiciones compatibles con el
bordillo de 2022 abarcan 3,36 m en planta. Ese diámetro describe
solo las combinaciones ensayadas. La admisión sigue pendiente de
confirmar el punto de cámara, la correspondencia física en la
fotografía y su incertidumbre.
Cotejo cruzado de las dos bases y los dos bordillos (evidencia local).

Los 54,89° de rumbo verdadero del EXIF equivalen a 55,35° de
cuadrícula en EPSG:25830. Se fijó ese valor en las 18 combinaciones
de focal, altura y levantamiento. El menor residuo de ajuste fue
594,82 px, frente a los 20 px del criterio existente. Las cinco
poses libres que pasan el ajuste y la cúpula tienen rumbos entre
37,57° y 37,74°. Se conserva el EXIF como metadato de origen y
se mantiene pendiente la acreditación independiente de la
orientación y la incertidumbre de cámara.
Cotejo del rumbo EXIF por escenario (evidencia local).

Las fichas municipales AE.28, AE.29 y AE.38 permiten ensayar dos
alturas de referencia para M2. La suma de soporte y farol FF-1,
suponiendo que no se solapan al montar, da 7,00 m para el candelabro
Bailén y 7,95 m para el Monumental. Al variar cada altura un 1 %,
el Monumental pasó ajuste, cúpula y bordillo de 2022 en 5/18 casos.
Bailén pasó los tres controles en 1/18 con el bordillo de 2024.
La fotografía y los levantamientos permiten contrastar las dos
hipótesis. Sigue pendiente identificar el montaje y medir la
altura del remate de M2.
[Pliego municipal, cuadros 43.43.4 y 43.43.5](https://www.madrid.es/UnidadesDescentralizadas/ObrasYEquipamientos/ObrasUrbanizacion/Publicaciones/RedaccionProyectos/PCTG_2024_Parte4_web.pdf#page=467) ·
[Fichas AE.28 a AE.38](https://www.madrid.es/UnidadesDescentralizadas/ObrasyEspacios/Alumbrado%20exterior%202010/nec%202010.pdf#page=54) ·
Cotejo de alturas y controles (evidencia local).

Una segunda publicación municipal reproduce las láminas del soporte
Bailén de 5,95 m y el farol FF-1 de 1,05 m. El ensayo acotó su suma
nominal a 6,93–7,07 m. El extremo superior queda 0,24 m por debajo
del límite inferior de la estimación solar de M2 (7,31–8,46 m).
Dos de nueve ajustes pasaron la cúpula reservada. Ninguno pasó también
el borde de 2022. La visita debe medir pavimento, unión y coronación
del farol central y conservar la cúpula como control independiente.
[Láminas municipales](https://www.madrid.es/UnidadesDescentralizadas/UrbanismoyVivienda/Urbanismo/AlumbradoExterior/Capitulo4/CAP4ALUMBRADO.pdf#page=31) ·
Cotejo de M2 (evidencia local).

La vista cenital de 2022 y su sombra permiten distinguir un farol
central y dos laterales en M2. La distribución visible es compatible
con la ficha del candelabro Bailén para dos o tres faroles. El pliego
asigna cuatro o cinco al Monumental. La memoria de 2018 documenta
candelabros Bailén en el entorno y en el recorrido de protocolo.
La altura de la pieza instalada sigue pendiente de medición.
Vista cenital de M2 (evidencia local) ·
[Pliego de candelabros, cuadros 43.43.4 y 43.43.5](https://www.madrid.es/UnidadesDescentralizadas/ObrasYEquipamientos/ObrasUrbanizacion/Publicaciones/RedaccionProyectos/PCTG_2024_Parte4_web.pdf#page=467) ·
[Memoria del proyecto, camino de protocolo](https://contrataciondelestado.es/wps/wcm/connect/ID_LOCAL/DOC201808071424233%2BMEMORIA.pdf?MOD=AJPERES#page=25).

Se cotejaron las bases LT261 en EPSG:25830 con el inventario viario
de 2022, la capa de 2026 y los dos ficheros de parques con coordenadas.
El registro de 2022 más próximo a M2 está a 2,84 m y su código es
`FFLED005`. En el levantamiento de 2022, la base restituida de M2
queda a 0,18 m de LT261. Las capas de 2026 y de parques carecen de
puntos a 30 m de M1 o M2. La capa de 2026 publica tipo de iluminación
y número. El código próximo queda como pista de búsqueda. La guía
de campo incluye una foto de la placa si existe.
Cálculo y archivos de origen (evidencia local) ·
[Inventario viario de 2022](https://datos.madrid.es/dataset/300573-0-unidades-luminosas-farolas) ·
[Capa de 2026](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL).

En un contraste de sensibilidad, se retiró por turno un grupo físico de
marcas de las dos poses LT261 que superaban los umbrales registrados.
Quitar la Torre de Madrid, el Edificio España o el Hotel VP desplazó la
cámara entre 0,10 y 0,41 m en planta. Quitar las dos marcas de la farola
M2 la desplazó 5,44 y 6,39 m. En esos dos ajustes, el residuo de la cúpula
reservada subió a 124,22 px, frente al límite de 60 px. El bordillo
siguió fuera del ajuste. El contraste identifica la dependencia del
anclaje cercano y prioriza confirmar su correspondencia y medir otra
referencia terrestre transversal. Queda pendiente la incertidumbre de
cámara con un modelo de medición validado.
Sensibilidad al retirar cada grupo físico (evidencia local).

En un segundo contraste se desplazaron las dos cámaras ya
estimadas, con focal y giro fijos. Se ensayaron 5.043 traslaciones
por pose en una malla horizontal de 0,10 m y tres cotas separadas
0,25 m. A la cota fijada, el bordillo de 2022 y la cúpula siguieron
pasando el control hasta el límite horizontal ensayado, a 2,83 m
de cada posición original. Al exigir también los 20 px de RMS
de las marcas del ajuste quedaron 22 y 24 posiciones, con
desplazamientos máximos de 0,67 y 0,81 m. Las cotas adyacentes
ensayadas carecieron de posiciones que cumplieran todos los
controles. El contraste mide sensibilidad local con parámetros
fijos. La incertidumbre de cámara sigue pendiente de una
medición independiente.
Malla, controles y fuentes (evidencia local).

En Puerta Cerrada, el anillo visible y la escala de la ortofoto
sitúan la cámara a 6,23–8,34 m del monumento bajo el modelo de suelo
horizontal. Las soluciones dejan entre 220 y 990 px de residuo en
el remate reservado. La hora GPS permite estimar el Sol a 270,13° y
11,87° de elevación. Dos líneas de sombra atribuidas al pedestal
implican rumbos que discrepan más de 10°. El contraste estrecha el
área de visita y deja pendiente la pose. El pedido a resolución
nativa del WMS devolvió una excepción de renderizado. Se usó el
recorte disponible de 7,5 cm por píxel.
Registros de campo visual, reloj y sensibilidad (evidencia local) ·
[Ecuaciones solares de NOAA](https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF).

El Archivo de Villa sitúa en 1982 un expediente de 11 planos de
acondicionamiento peatonal de Puerta Cerrada, con signatura
`SEC - 65 - 187 - 14`. Un plano de infraestructura de 1995,
a escala 1:500, incluye la conexión con la plaza. La monografía
municipal registra otra actuación en 1999. Esta secuencia permite
datar los antecedentes y exige cotejar cualquier rejilla o bordillo
con la toma actual antes de usarlo como punto de control.
[Expediente del Archivo de Villa](https://catalogoarchivodevilla.madrid.es/ms-opac/doc?fo=and&fq=norm&fv=%2A&q=1017&rows=1&sort=score+desc&start=2774) ·
[Plano de 1995](https://www.coam.org/media/Default%20Files/fundacion/biblioteca/revista-urbanismo/docs-2/revista-urbanismo-n27-pag76-83.pdf#page=6) ·
[Cronología municipal de intervenciones](https://www.madrid.es/UnidadWeb/Contenidos/Ficheros/libroc.pdf#page=18).

La cartografía municipal de noviembre de 2026 contiene un contorno
de 1,90 × 2,00 m del monumento de Puerta Cerrada y el bordillo
circular con 39 vértices y 0,16 m de desnivel. En un radio de 25 m
alrededor del monumento, las capas de ventilación y desagüe carecen
de un elemento que se pueda corresponder con la rejilla transversal
visible en el encuadre. El numeral 13 del callejero aporta el
control de dirección de la fachada de La Fontanilla, identificada
por los azulejos y los rótulos de Guinness y Kilkenny.
[Cartografía municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CM1000_CARTO_ACTUALIZADA) ·
[Callejero vigente](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
[Fachada identificada, figura 5](https://www.icono14.es/images/documents/editorial/colecciones/actas/ccc2-v3-2011.pdf#page=362) ·
Extracción y huellas (evidencia local).

El ajuste exploratorio con tres esquinas ensayó la correspondencia
del contorno con el zócalo de granito y con la cornisa. Reservó el
bordillo, la parte superior de la cruz y la fachada. Seis de las 72
poses físicas cumplieron los límites exploratorios del bordillo y
la fachada, todas con la hipótesis del zócalo. Quedaron a 8,21–8,85 m
del monumento y con acimut de cuadrícula de 314,78°–315,02°.
El residuo del remate de la cruz superó 1.026 px en todas las poses
frente a 200 px de tolerancia. El resultado orienta la visita al
sector sureste y exige medir la correspondencia entre las esquinas,
la cota del zócalo y la altura del monumento. La incertidumbre de
cámara y la admisión quedan pendientes.
[Dimensiones del inventario municipal](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos-y-Edificios-Singulares/Monumentos/Cruz-Puerta-Cerrada/?vgnextchannel=8fac3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=c0b8091d1b9c4510091d1b9c45102e085a0aRCRD) ·
Cálculo y controles (evidencia local).

Un recorte de 12 × 12 m del visor 3D municipal situó la meseta del
pedestal a 2,92 m sobre el suelo local. Los puntos de hoja ocupan
una cuadrícula de 0,10 m. Esa separación describe el muestreo de la
superficie. El perfil carece de puntos del remate por encima del
pedestal y no aporta un anclaje nuevo para la pose de cámara. El
catálogo del vuelo de mayo de 2023 enlaza al visor, cuya capa no
registra la fecha de captura de cada punto. El cotejo usa EPSG:25830
en planta y alturas relativas al suelo de la misma nube.
Perfil y planta (evidencia local) ·
Recibo y controles (evidencia local) ·
[Catálogo municipal del vuelo](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL).

En el Estanque Grande se cotejó la planta histórica de Grases Riera
con la ortofoto municipal. Una transformación de similitud con
los cuatro pedestales de leones tuvo 0,87 m de residuo RMS. La
esquina del pilar interior norte junto al paso y hacia la plaza
dio −0,11° de residuo al proyectarla con la pose archivada. Las otras
tres esquinas quedaron fuera de 1,50°. La lectura del plano acota
qué arista medir. Sigue pendiente acreditar su correspondencia en
la obra construida y resolver si la incertidumbre de cámara cruza
los 25 m respecto al punto del marco.
[Planta publicada por el Ayuntamiento](https://www.madrid.es/portales/munimadrid/es/Inicio/El-Ayuntamiento/Moratalaz/Monumento-a-Alfonso-XII-parque-de-El-Retiro/?vgnextchannel=7cb0ca5d5fb96010VgnVCM100000dc0ca8c0RCRD&vgnextfmt=default&vgnextoid=081ebaff4e0d8710VgnVCM1000001d4a900aRCRD) ·
Cotejo de la planta y la arista (evidencia local).

Una segunda comprobación aisló 187 puntos del cuerpo del pilar
en la nube del Ayuntamiento de 2023. Se marcó en el panorama la
silueta derecha visible del fuste. El percentil 98 de las
proyecciones de la nube difiere 0,37° con la pose municipal y
7,14° con la pose PNOA, frente a la tolerancia de 1,50°. Es un
control adicional de silueta. La planta del proyecto mantiene
su papel de guía para identificar la base.

Se reaplicó ese control a las 512 perturbaciones de marcado del
ajuste municipal y a las 512 que incluyen una inclinación
hipotética. Pasaron 356 y 376, respectivamente. En el primer grupo,
133 posiciones quedan dentro de 25 m del marco y 223 fuera. Con
inclinación, quedan 151 dentro y 225 fuera. El resultado orienta
la comprobación hacia la pose municipal y mantiene la necesidad
de medir la posición de cámara y su incertidumbre en campo.
Lámina de la nube municipal (evidencia local) ·
Silueta marcada en la panorámica de G. Edward Johnson, CC BY 4.0 (evidencia local) ·
Control y sensibilidad del marco (evidencia local).

Un cotejo separado estimó la intersección de dos paramentos de la nube
en las bandas de altura 671–673 y 673–675 m. Las dos intersecciones
condicionadas por la orientación del plano quedaron a 2,23° y 2,12°
de la silueta marcada, fuera de 1,50°. La silueta de la nube sigue
siendo un control de la pose municipal. El cruce de los paramentos
del cuerpo tampoco acredita el punto del fuste bajo el encuadre.
Cotejo por bandas de altura (evidencia local).

En un contraste conjunto se reaplicaron a las 512 perturbaciones de
marcado la silueta de la nube y la esquina del pilar que señala la
planta histórica. Con inclinación y alabeo fijados a cero, 318
soluciones pasaron los dos controles de 1,50°. De ellas, 127 quedaron
dentro de 25 m del marco y 191 fuera. Los percentiles 5 y 95 de
distancia fueron 24,22 y 26,04 m. Ambos controles se refieren al mismo
pilar. La esquina requiere correspondencia en obra y el punto de
cámara sigue pendiente de una medición independiente.
Cotejo conjunto y huellas (evidencia local).

| Recorrido | Referencia | Medición que permite decidir la admisión |
|---|---|---|
| Centro | Plaza de España | Base y altura del fuste M2, inicio del bordillo de la franja, posición de cámara al reproducir el encuadre y cúpula reservada. |
| Centro | Puerta Cerrada | Esquina baja del lado de la placa, borde del anillo fuera de sombra, rejilla transversal ligada a la foto y emplazamiento de cámara con su incertidumbre. |
| Centro | Plaza de la Paja | Verificar si el drenaje de 2020 sigue identificable y medirlo con un punto fijo transversal. Si cambió, registrar la pérdida de correspondencia antes de escoger una vista alternativa. |
| Retiro | Estanque Grande | Reproducir la pose municipal, medir el punto de cámara y su distancia al marco de 25 m y registrar la base y otra arista del pilar junto al paso. |
| Retiro | Don Enrique II | Extremo y orientación del banco, tronco contiguo, distancia de cámara a la estatua y comprobación de la separación respecto a la plaza 24. |
| Retiro | Palacio de Cristal | Jarrón con el canto deteriorado, unión de la balaustrada y surtidor referidos a la escalinata, más una vista desde el punto de cámara. |

El formulario de la guía de campo recoge método, fecha, precisión,
sistema y foto de respaldo por punto. El titular o el revisor
independiente puede devolver las mismas correspondencias mediante
fuentes remotas cuando la identidad y la incertidumbre se puedan
verificar. Se mantienen 0/6 calibraciones admitidas, 0/50 expedientes
asignados y admitidos y el orden sellado de las 50 plazas.
Hoja de devolución (evidencia local).

### Cotejo de las 50 plazas

La tabla conserva los 50 identificadores en su orden y las bandas 8/9/8
por región. Se verificaron las huellas del marco, la recepción, la ficha de
plazas y los metadatos regionales vinculados a los 259 puntos. Hay 54 puntos
con una cámara a 25 m o menos, 33 en Centro y 21 en Retiro. Las 50 plazas
siguen sin asignación y requieren medir la posición y recoger el literal
y la evidencia. Las 50 tienen precisión desconocida y compatibilidad de
vistas pendiente. Las fotos propias son la vía de recogida de campo. PNOA
sirve para cotejo posicional y Commons puede aportar vistas complementarias
con perspectiva y permiso verificados por archivo.
Tabla por plaza (evidencia local) ·
Recibo del cotejo (evidencia local).

Se prepararon 50 fichas privadas con su identificador, orden,
intervalo de longitud y ocho controles de recepción pendientes.
El manifiesto coteja por huella cada ficha, el índice, el
protocolo capturado y el esquema aplicable a la recepción.
Conserva las 25 plazas de cada región y las bandas 8/9/8. Las
fichas quedan pendientes de asignación, observación y admisión.
Índice de recepción (evidencia local) ·
Manifiesto y huellas (evidencia local).

La lectura de los primeros 25 puntos por región en el orden sellado
cuenta siete cámaras a 25 m o menos en cada zona. A 100 m hay 16
en Centro y 20 en Retiro. A 25 m solo aparece una panorámica en
Centro. Los radios corresponden al inventario disponible y permiten
dimensionar la recogida de originales. Se conserva la secuencia
predeclarada, con 141 reservas de Centro y 68 de Retiro después de
ese prefijo. El cotejo publica agregados y deja 0/50 asignaciones.
Recibo del prefijo en orden sellado (evidencia local).

El cruce con el indicador municipal de aceras y las capas de
cartografía 1:1.000 cotejó los 259 puntos nominales en EPSG:25830.
Para el primer tramo de 25 por región, 14 de Centro y 2 de Retiro
caen sobre una acera cartografiada. Otros 9 y 1, respectivamente,
quedan a 5 m o menos de geometría peatonal sin correspondencia
directa. Los otros 24 requieren comprobar la superficie en campo.
El contraste mantiene el orden y las reservas. La correspondencia
con una geometría municipal aporta evidencia cartográfica, y la
recepción sigue pendiente de acceso actual, cota, posición real de
cámara, incertidumbre, separación y revisión del titular. El cotejo
se hizo localmente sobre un rectángulo público, con cero
consultas externas de coordenadas del marco. Siguen 0/50 asignados y
admitidos.
[Indicador de aceras](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=50eb8888-9edf-11ea-94f1-12345678) ·
[Cartografía municipal vigente](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CM1000_CARTO_ACTUALIZADA) ·
Cotejo y huellas (evidencia local).

### Recogida de las 50 observaciones en una visita por punto

Procedimiento histórico de recogida presencial. La admisión vigente
permite preparar expedientes con fuentes remotas verificadas y texto
sintético. [Criterios actuales](#admisión-de-referencias-y-textos-sintéticos).

1. El custodio carga el marco y la tabla existentes, aplica las exclusiones
   predeclaradas y vincula cada plaza al siguiente punto elegible de su
   región. Resuelve la accesibilidad pendiente al llegar. Documenta
   cualquier exclusión y usa la siguiente reserva del orden sellado. La
   cobertura fotográfica se consulta después de asignar el punto. Una vez
   asignados, se pueden agrupar los puntos en recorridos de campo por región.
2. En cada parada, el observador exporta una lectura GNSS estabilizada con
   latitud y longitud WGS84, error horizontal informado por el dispositivo
   y fecha y hora. Conserva la lectura original o una captura de la pantalla
   que muestre esos campos. Identifica la acera, esquina o elemento fijo desde
   el que hizo la toma. Si el dispositivo supera 25 m o carece de una medida
   de precisión, el custodio documenta el cotejo del punto de toma con
   referencias cartográficas independientes antes de admitirlo.
3. Sin cambiar de posición, el observador toma una fotografía amplia
   hacia la escena descrita y, cuando sea posible, una panorámica o dos
   tomas laterales desde el mismo punto. Usa el número de plaza y el orden
   de captura para asociar los originales al registro GNSS. Para anotar
   izquierda, derecha o rumbos, registra el acimut al comenzar, su método
   y si se refiere al norte verdadero. Las vistas sin acimut documentado
   conservan las evidencias visibles que no dependen de esa orientación.
   [Ortofotos para cotejar el punto de toma](https://pnoa.ign.es/pnoa-imagen/especificaciones-tecnicas).
4. Desde la misma parada, la persona escribe o dicta el texto inicial en
   español según la banda asignada. Puede comprobar el recuento en el
   dispositivo y confirmar la transcripción antes de salir del punto.
   Entrega una sola carpeta con el ID, texto, prueba GNSS y fotografías
   originales. Registra autoría, permiso de procesamiento en Codex y
   procedencia cuando use una imagen de terceros.
5. De vuelta, el custodio puede cotejar por lote el recuento, las fechas,
   los hashes, los duplicados y la independencia. El revisor
   acredita el vínculo texto–posición–vista y marca los enunciados
   respaldados y los detalles fuera de campo, ilegibles u ocultos. Las
   vistas adicionales de fuentes autorizadas se incorporan solo cuando
   la fecha y la perspectiva son compatibles. Se sella el GT y se aplica
   la proyección privada del observador, que conserva solo el material
   necesario para Q1–Q3. El ejecutor recibe el ID opaco y el texto.
   [Formato del expediente del observador](../../docs/FACTORIAL_SIMULATED_OBSERVER.md#formato-y-congelación).

En la vía presencial, la tarea por observación es medir, fotografiar
y confirmar el texto durante una parada. El cotejo por lote se concentra
en la revisión de excepciones y el sellado. Ambas vías de recepción
conservan las 50 plazas y reservan el texto admitido para la campaña.
[Admisión vigente](#admisión-de-referencias-y-textos-sintéticos).

### Segunda lectura del Estanque Grande, Enrique II y Palacio de Cristal

Para la foto occidental del Estanque Grande de 2015 se usaron los
ejes de los dos pilares junto a la abertura entre alas y del
pedestal principal. Se compararon dos ortofotos y dos valores de
ancho del sensor. La posición se ajustó sobre una franja peatonal
aproximada y se mantuvo el geotag fuera de la función de coste.
Se reservó la base del segundo león desde el norte. Los cuatro
ajustes separaron 48,92–59,73 m la posición estimada del geotag.
El residuo del punto reservado quedó entre 3,51° y 4,72°, por
encima de 1,50°. Dos soluciones centrales alcanzaron un límite
de la franja. El percentil 95 de marcado osciló entre 24,32 y
28,48 m bajo las perturbaciones declaradas. Esta alternativa
queda como contraste negativo. La panorámica de 2026 sigue
pendiente de comprobar la misma arista de la columna norte en
ambas ortofotos y de resolver el límite del marco de 25 m.
Lámina de correspondencias (evidencia local) ·
Mediciones y sensibilidad (evidencia local).

En Enrique II se midió solo la figura de 2,75 m, con cabeza y pies
visibles en el original de 2026. La focal EXIF de 77 mm, el sensor
según la orientación de la cámara y las bandas de marcado
produjeron un intervalo exploratorio de 12,83–14,43 m hasta su eje.
El extremo visible del banco queda entre 1,96° y 2,73° a la
izquierda de la figura. Sobre los anclajes municipal y OSM, los
ocho centros inventariados admiten alguna solución angular si se
dejan libres los rumbos y las orientaciones del banco. Ninguno
la admite dentro de ±1° del rumbo EXIF convertido a acimut de
cuadrícula. El cálculo deja abiertos el banco, el tronco y la
posición. Se recuperaron dos vistas públicas de 2014 con licencia
y SHA-1 cotejados. Sirven para revisar la disposición de setos y
pedestales. Los archivos carecen de error horizontal EXIF y de una
proyección documentada para usar sus panoramas como instrumento
métrico.
Escala y compatibilidad del banco (evidencia local) ·
Lámina de posiciones compatibles (evidencia local) ·
Recepción de originales (evidencia local) ·
[Panorámica lateral, CC BY-SA 4.0](https://commons.wikimedia.org/w/index.php?oldid=1198842225) ·
[Panoramio, CC BY 3.0](https://commons.wikimedia.org/w/index.php?oldid=934013767).

En el Palacio de Cristal las dos vistas verticales del 25 de enero de
2026 muestran el mismo jarrón, con el mismo canto deteriorado y la
misma unión de la balaustrada. SIFT y el ajuste de homografía
confirmaron 51 de 54 correspondencias recíprocas en la piedra, con
residuo mediano de 0,41 px en láminas de 960 px de ancho. El cotejo
de los dos jarrones comparados del encuadre general produjo cero
correspondencias geométricamente consistentes. La vista de septiembre
de 2025 confirma el surtidor y el borde opuesto desde otro encuadre.
El jarrón queda fuera de esa vista.
[Vistas de enero 01](https://commons.wikimedia.org/w/index.php?oldid=1154216404) ·
[Enero 02](https://commons.wikimedia.org/w/index.php?oldid=1154216443) ·
[Encuadre general](https://commons.wikimedia.org/w/index.php?oldid=1154216468) ·
[Vista de septiembre](https://commons.wikimedia.org/w/index.php?oldid=1119215691) ·
Lámina de correspondencias (evidencia local).

Los geotags de las vistas cercanas distan 11,20 m. Con la focal de
77 mm, los rumbos EXIF y el centro de la base marcado en las dos
fotos, la intersección queda 1,98 m detrás de la primera cámara.
Ninguna de las 729 combinaciones de marcado, inclinación y alabeo
ensayadas produce dos rayos hacia delante al fijar los rumbos EXIF.
El resultado identifica el jarrón en el par cercano y descarta
triangular con esos metadatos tal como están publicados. Falta
situar el pedestal con respecto a la escalinata y medir la cámara
con una referencia independiente. La posición de la toma de 2025
permanece pendiente.
Marcados, fuentes y sensibilidad (evidencia local).

El índice de planos del Museo Reina Sofía identifica 46 láminas del
proyecto de restauración de 1994 del Palacio de Cristal, con signatura
`PR-55` y referencia del Archivo General de la Administración
`Ca-04089`. La ficha patrimonial municipal sitúa los jarrones en la
balaustrada del frente del palacio y la escalinata en su eje. La
individualización del jarrón requiere consultar una planta del frente
del estanque o medir el vínculo entre el pedestal y la escalinata.
[Índice de planos del Museo Reina Sofía](https://recursos.museoreinasofia.es/Biblioteca/indice_planos_archivo_central_def_010322.pdf#page=8) ·
[Inventario municipal del estanque](https://patrimonioypaisaje.madrid.es/portales/monumenta/es/Monumentos/Monumentos-urbanos/Estanque-del-Palacio-de-Cristal/?vgnextchannel=8fac3cb702aa4510VgnVCM1000008a4a900aRCRD&vgnextfmt=default&vgnextoid=0a58091d1b9c4510091d1b9c45102e085a0aRCRD).

### Acceso meridional de Plaza de la Paja antes de la reforma

Se recuperaron tres originales públicos de 2009, 2010 y 2016.
La fotografía de 2010 muestra una rejilla transversal junto al
acceso de la Costanilla de San Andrés. La de 2020 muestra una
rejilla transversal junto al pavimento y un árbol grande.
Las vistas de 2009 y 2016 añaden fachadas, pavimento y arbolado
desde lados distintos. En la de 2009, la ficha y el EXIF difieren
dos días en la fecha de toma.
[Original de Pablomfa](https://commons.wikimedia.org/w/index.php?oldid=1287143530) ·
[Original de Zarateman](https://commons.wikimedia.org/w/index.php?oldid=1219072594) ·
[Original de Bernard Gagnon](https://commons.wikimedia.org/w/index.php?oldid=580040382).

La ortofoto municipal de 2019 se amplió 38 m al sur a 0,10 m por
píxel. En la zona común de 600 × 620 px, la diferencia media fue
0,022 unidades por canal RGB. La sombra de la arquitectura cubre
parte del acceso. El cotejo reduce el área de revisión para la
rejilla y deja abierta su correspondencia exacta. La posición
requiere identificarla y medir un segundo referente terrestre
transversal.
[Ortofoto de 2019](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2019_10_VC) ·
Cotejo de fuentes y encuadres (evidencia local).

El acuerdo municipal de 6 de julio de 2023 fecha la obra ejecutada
entre el 29 de septiembre y el 22 de diciembre de 2021. El proyecto
publicado preveía sustituir las rejillas por drenajes lineales.
El anexo municipal de ordenación de 2022 incluye planos y vistas
rotuladas antes y después de la reforma en las páginas 6–10.
Sirve para identificar un nuevo referente estable junto al acceso
sur. Los documentos consultados dejan abierta la correspondencia
métrica de la rejilla concreta que aparece en 2020.
[Acuerdo municipal, punto 9](https://www.madrid.es/UnidadesDescentralizadas/JuntaDeGobierno/1.%20Acuerdos%20Transparencia/2023/1.%20Ficheros/6%20de%20julio%20de%202023.pdf#page=15) ·
[Proyecto municipal de la reforma](https://www.madrid.es/portales/munimadrid/es/Inicio/Actualidad/Noticias/Mas-espacio-para-el-peaton-y-recuperacion-de-zonas-verdes-en-la-plaza-de-la-Paja/?vgnextchannel=a12149fa40ec9410VgnVCM100000171f5a0aRCRD&vgnextfmt=default&vgnextoid=4b27252dbbb6d710VgnVCM2000001f4a900aRCRD) ·
[Anexo municipal de ordenación, página 9](https://sede.madrid.es/UnidadesDescentralizadas/UDCBOAM/2019Junio/Areas/Vicealcaldia/2022/21-07-15%20ANEXO-%20Estudio%20de%20ordenaci%C3%B3n%20conjunta%20Plaza%20de%20la%20Paja%20.pdf#page=9).

#### Juntas persistentes y pendiente de la explanada

Al poner en la misma cuadrícula los vuelos de 2016, 2017, 2019 y
2020, tres juntas transversales se detectaron en al menos dos fechas.
La municipal de 2016 confirmó la junta norte y las otras dos se
localizaron en tres vuelos. El cotejo usa un transecto despejado y
conserva los resultados insuficientes del mosaico de 2017. Se
reservó la rejilla visible en 2020 para proyectarla fuera del ajuste.
[Ortofoto de 2016](https://servpub.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2016_10_VC) ·
[Capas PNOA](https://pnoa.ign.es/pnoa-imagen/visualizadores-y-servicios-web) ·
Recorte multitemporal (evidencia local).

Quince cotas del MDT municipal anterior a la reforma estiman una
pendiente del 7,13 % descendente hacia el norte. El cotejo de
verticales de fachada reservó un tercer edificio. Al incorporar
la pendiente al horizonte del terreno, 1.647 de 2.187 combinaciones
de la asignación propuesta quedaron dentro del intervalo de la
proyección. La franja Norte mide 6,07 m con la pendiente medida y
7,25 m al variar ese valor. Las cotas del MDT tienen un error RMS
vertical declarado de 0,40 m. La franja orienta la identificación
de la rejilla bajo esa asignación. Queda por comprobar su identidad,
su coordenada Este y un segundo referente terrestre con medida propia.
[MDT municipal de 2019](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
Juntas y control de pendiente (evidencia local).

El WMS de la cartografía de 2016 dibujó bordillos en un recorte de
100 × 100 m alrededor de la plaza de la Paja. La petición aislada
de la capa de rejillas de ventilación devolvió un raster transparente.
El índice del archivo histórico identifica la cartografía de 2019
como posible fuente anterior a la reforma. El recorte de 2016 no
resuelve la correspondencia de la rejilla visible en 2020.
[Cartografía de 2016](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=ID_LOCAL) ·
[Histórico de líneas](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CONTINUO_LINEAS) ·
Recibo WMS (evidencia local).

La malla municipal sitúa el recorte en la hoja `VK3794S`. El continuo
histórico de edición 2019 usa EPSG:25830 y declara 94 capas de origen.
Entre ellas figuran bordillos, fachadas, cunetas y respiraderos. El
inventario carece de una capa explícita para la rejilla. Los dos
levantamientos locales accesibles son posteriores a la obra. Para
completar el cotejo hace falta identificar la pieza visible en 2020,
medir sus extremos o su eje y longitud y medir por separado un punto
fijo transversal que se pueda reconocer en la misma toma.
Metadatos y expedientes públicos cotejados (evidencia local) ·
[Histórico municipal](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=CONTINUO_LINEAS).

### Entrega de marcado independiente y recepción de la muestra

Cada una de las seis láminas muestra la fotografía y dos soportes
cartográficos con ejes en píxeles. La hoja de devolución pide
referentes de ajuste, un control reservado, la precisión del marcado,
el método y la identidad del revisor. Las láminas prescinden de los
geotags y de las marcas o posiciones calculadas. El centro de un
recorte heredado carece de valor como referencia de cámara. Custodia
conserva aparte las huellas, la transformación del mosaico y los
controles anteriores. La devolución permite cotejar luego la pose,
la incertidumbre, los testimonios y la exclusión fotográfica antes
de la admisión.
Seis láminas de marcado (evidencia local) ·
Hoja de devolución (evidencia local) ·
Recibo y huellas (evidencia local).

El mismo recibo verificó las huellas de las 50 fichas existentes y
su reparto de 25 por región y 8/9/8 por longitud. Las fichas están
listas para recibir la asignación del custodio. Permanecen 0/50
asignadas y 0/50 admitidas. La calibración queda en 0/6 y B-11
abierto hasta acreditar las mediciones y recibir la revisión
independiente.

La auditoría de las series interactivas y del factorial privado del
8 de diciembre cotejó 293 usos de panel de 117 JPEG públicos distintos
y ocho vistas visuales seleccionadas del Top-50. Cotejó la exclusión
operativa y el suplemento candidato por sus huellas y registró cero
coincidencias. La recepción conserva las 50 fichas provisionales
bajo custodia.
Auditoría de paneles y selección visual (evidencia local) ·
Control de recepción (evidencia local).

La hoja privada de visita anota los 259 puntos del marco, en el orden
sellado. En los primeros 25 de Centro aparecen seis pasos de peatones
y cuatro puntos asociados a una vía con escalones. Entre los primeros
25 de Retiro aparece un nodo con barrera etiquetada. Se separó la
información del nodo de la de los viales asociados. La visita debe
comprobar si cada etiqueta afecta al acceso real, y registrar cualquier
exclusión conforme al procedimiento vigente. Todas las asignaciones,
la verificación de acceso y la admisión quedan pendientes.
Hoja de visita en custodia (evidencia local) ·
Cotejo de huellas y recuentos (evidencia local).

### Contraste de sombras y exclusión fotográfica

La ortofoto municipal del 7 de abril de 2022 permitió marcar los
ejes de tres sombras de farola y un cuarto tramo parcial reservado.
Los cuatro rumbos de cuadrícula quedaron entre 341,52° y 342,01°.
La fecha y la orientación de las sombras situaron la elevación solar
cerca de 54,8°. Se propagaron las holguras de marcado, pendiente,
focal y punto principal en 32.805 combinaciones de escala y rayos
antes del filtro de alzado. La menor discrepancia angular de la
pareja de edificios fue de 3,58°, por encima de los 3° fijados, y
esa alternativa dejó 2,53° en la cúpula reservada frente a 1,50°.
La asociación de la punta de sombra con la luminaria central sigue
siendo una hipótesis. La revisión de campo debe identificar el
fuste de la foto, medir su altura y ligar el pavimento a un segundo
referente terrestre. La posición y su incertidumbre quedan pendientes.
[Ortofoto del Ayuntamiento](https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_SERVICIO_ORTOFOTO_2022_1.5_VP_ORTO_2022_PLAZA_ESPANA_2022_1.5_10) ·
[Cálculo solar NOAA](https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF) ·
Marcas del ensayo (evidencia local) ·
Geometría y sensibilidad (evidencia local).

Las ocho imágenes públicas incorporadas como apoyos tienen cinco
originales verificados contra el SHA-1 de Commons y tres miniaturas
con SHA-256 local. La propuesta de exclusión detectó las ocho al
recodificar a 560 y 960 píxeles. En los paneles de desarrollo
cotejados hubo 32 JPEG distintos y cero coincidencias de contenido
con esas firmas. El suplemento queda pendiente de verificación y
sellado en custodia. La política operativa conserva su sello previo.
Procedencia y cotejo de exclusión (evidencia local).

El marco preliminar contiene 15.438 comparaciones entre regiones.
La menor separación es 729,98 m. En los dos grupos de 25 posiciones
iniciales, las mínimas dentro de su región son 133,28 m en Centro y
103,56 m en Retiro. Dos pares de Centro y ocho de Retiro quedan a
100–150 m. Esa franja prioriza el cotejo al recibir posiciones
e incertidumbres de campo. Se mantiene el umbral vigente de 100 m
y el orden sellado de las plazas.
Separación del marco preliminar (evidencia local).

El cruce de los 259 nodos del marco con los seis geotags públicos
produjo 1.554 distancias. Hay diez pares nominales por debajo de
100 m. En las primeras 25 plazas de cada región aparece uno, entre
Enrique II y la posición 24 de Retiro, a 64,52 m. Bajo el intervalo
fotográfico de Enrique II, la cota superior desde ese nodo sigue
por debajo de 87 m con los dos anclajes probados. Custodia debe
comprobar ambas posiciones de cámara antes de asignar y aplicar
el orden vigente si corresponde sustituir la plaza.
Distancias nominales (evidencia local) ·
Cotas condicionadas para Enrique II (evidencia local).

### Vinculación preliminar y control cartográfico del Estanque Grande

Se vincularon las 50 fichas existentes con la posición provisional
que les corresponde en el orden sellado. El archivo de custodia
conserva 25 vínculos por región, ocho plazas cortas, nueve medias y
ocho largas en cada una. Señala diez pares que requieren cotejo
de campo y la proximidad de la calibración de Enrique II a la plaza
24 de Retiro. Cada fila conserva la huella de su ficha y el orden
original. Las asignaciones definitivas y admisiones siguen pendientes
de posición, accesibilidad, separación, evidencia y revisión personal.
Vínculos de custodia (evidencia local) ·
Cálculo reproducible (evidencia local).

En el Estanque Grande se proyectó el mosaico PNOA sobre la
cuadrícula de la ortofoto municipal. Se compararon seis zonas
mediante correlación de gradientes con paso de 0,40 m, umbral
0,64 y margen de 0,08 frente al segundo pico separado. Dos ventanas
de escalinata cumplieron los criterios y midieron un desplazamiento
de hasta 0,40 m entre soportes. Las dos terminaciones de columnata
reservadas quedaron en 0,455 y 0,456 de correlación. El control
panorámico norte sigue en 2,41° frente a 1,50°. Alcanzar el límite
mediante un desplazamiento local del referente exigiría al menos
0,60 m transversal al rayo. Las escalinatas aportan un cotejo
planimétrico local. La arista norte y la incertidumbre de la
cámara requieren una lectura independiente de la misma arista
terrestre en ambas ortofotos y en el panorama.
Medición y huellas (evidencia local) ·
Cálculo reproducible (evidencia local).

Una lámina común confrontó el remate norte en el panorama de 2026,
la ortofoto municipal y las teselas PNOA. Se fijó la pose archivada
y se delimitaron las aristas plausibles alrededor del pilar. Los
intervalos de residuo por marcado fueron de −8,28° a 3,48° en el
soporte municipal y de −8,95° a 4,56° en PNOA. Ambos cruzan la
tolerancia de 1,50°. La elección de arista domina el contraste y la
base queda oculta parcialmente en el panorama. La siguiente medida
de campo debe identificar una arista de base común y el punto de
cámara. La incertidumbre métrica y la admisión siguen pendientes.
Lámina de las tres fuentes (evidencia local) ·
Cotejo angular y huellas (evidencia local).

En Plaza de la Paja, el contraste de la rejilla se intentó con las
fotografías públicas de 2020 y 2010. Se reservó el suelo del primer
plano y se buscaron correspondencias RootSIFT recíprocas en las
partes altas del encuadre. Con ancho de 1.200 px y razón máxima
de 0,73 quedaron cero correspondencias recíprocas. El par no permitió
estimar una geometría epipolar con ese método. La identidad de la
rejilla sigue pendiente de medidas terrestres o de un tercer
encuadre con referentes homologables a ambos lados de la reforma.
Cotejo y huellas (evidencia local).

Las tomas de 2009 y 2016 se probaron como vistas intermedias entre
la de 2020 y la de 2010. Los cuatro pares dieron 1, 2, 5 y 2
correspondencias RootSIFT recíprocas, con el mismo criterio de marcado
y el suelo excluido del ajuste. Ninguna vista permite estimar las dos
geometrías hasta la rejilla. El expediente conserva pendiente la
identidad del drenaje y la medición terrestre independiente.
Cotejo de las vistas intermedias (evidencia local).

### Sensibilidad de separación para la recepción de campo

Se cruzaron las 50 posiciones provisionales entre sí y con los seis
geotags nominales de calibración en EPSG:25830. Para una distancia
nominal `d` y radios hipotéticos `r₁`, `r₂`, los extremos son
`max(0, d − r₁ − r₂)` y `d + r₁ + r₂`. Un límite inferior de al
menos 100 m acredita separación dentro de ese supuesto. Un límite
superior inferior a 100 m señala un conflicto dentro del mismo
supuesto. El resto requiere medir las dos posiciones.

| Radio supuesto por punto | Pares por medir dentro de la cohorte (de 1.225) | Pares calibración–cohorte por medir (de 300) | Conflictos calibración–cohorte bajo el supuesto |
|---|---:|---:|---:|
| 0 m | 0 | 0 | 1 |
| 5 m | 3 | 0 | 1 |
| 10 m | 6 | 0 | 1 |
| 25 m | 10 | 3 | 0 |

La hoja privada marca 13 pares para la recepción de campo. La primera
comprobación sigue siendo la plaza 24 del Retiro frente a Enrique II.
Los otros dos cruces de interés son otra plaza de Retiro frente a
Enrique II y una de Centro frente a Plaza de la Paja. El cotejo
vincula las fichas y conserva el orden. Las incertidumbres reales,
las asignaciones y las admisiones quedan pendientes.
Cálculo (evidencia local) ·
Recibo y pares de campo (evidencia local).

La criba respecto a desarrollo comparó las siete celdas nominales
del cotejo autorizado con los 50 nodos provisionales y las seis tomas
nominales de calibración. En 392 pares, cuatro próximos de la cohorte
y dos de calibración merecen prioridad de campo si la posición de
desarrollo cae en su celda nominal y se admite un desplazamiento de
hasta 25 m del otro punto. Los dos cruces de calibración corresponden
a Puerta Cerrada. Su geotag cae dentro de una de esas celdas. La
precisión de desarrollo sigue desconocida. Las distancias a polígonos
orientan el orden de verificación y conservan intactas la asignación
y la admisión. Criba en custodia, con 350 y 42 comparaciones (evidencia local).

### Cotejo de exclusión durante la serie de desarrollo

El panel E0 de la sesión privada H27 del 7 de diciembre tenía diez
JPEG públicos con huellas verificadas. Se aplicaron los controles
de procedencia, identidad, secuencia y contenido de la exclusión
operativa y del suplemento público propuesto en custodia. Ninguna
vista coincidió con las dos listas. El cotejo cubre el panel usado
para Q1 y acompaña su ranking de desarrollo. Las seis posiciones
de calibración siguen pendientes de las mediciones de campo o
los marcados independientes enumerados en esta guía.
Cotejo de H27 (evidencia local) ·
[Verificaciones por referencia](#verificaciones-pendientes-para-la-recepción-de-las-seis-calibraciones).

H36 utilizó 30 vistas públicas en tres paneles y 14 huellas JPEG
distintas. E1 reutilizó nueve vistas por caché y E2 reutilizó siete.
El cotejo de las 30 vistas con ambas políticas dio cero
coincidencias. El suplemento sigue en revisión de custodia.
Auditoría de exclusión y caché de H36 (evidencia local).

## Coste por variante tras el preflight de H33

El intento del 30 de noviembre terminó antes de inferencia. Se conservan
las proyecciones parciales vigentes y el histórico de 165,89 / 184,44 /
223,36 h. Las cifras por variante provienen de las estimaciones actuales
de sus componentes y son por 50 ejecuciones. Incluyen 3,60 s por ronda
de Codex en los cuatro brazos con diálogo, a modo de referencia provisional.

| Variante | Favorable (h) | Esperado (h) | Conservador (h) | Rondas pendientes de coste completo |
|---|---:|---:|---:|---:|
| V1 · D0-O0-V0 | 1,08 | 1,19 | 2,13 | 0 |
| V2 · D1-O0-V0 | 2,35 | 3,75 | 7,67 | 50 / 100 / 150 |
| V3 · D0-O1-V0 | 4,35 | 4,46 | 6,05 | 0 |
| V4 · D0-O0-V1 | 2,31 | 2,58 | 5,50 | 0 |
| V5 · D1-O1-V0 | 5,62 | 7,02 | 11,59 | 50 / 100 / 150 |
| V6 · D1-O0-V1 | 3,58 | 5,14 | 11,04 | 50 / 100 / 150 |
| V7 · D0-O1-V1 | 5,58 | 5,85 | 9,42 | 0 |
| V8 · D1-O1-V1 | 6,85 | 8,41 | 14,96 | 50 / 100 / 150 |
| **400 ejecuciones** | **31,70** | **38,40** | **68,36** | **200 / 400 / 600** |

Los totales usan los valores antes de redondear por fila. Las referencias
Codex ya incluidas suman 0,20 / 0,40 / 0,60 h. Para valorar el coste
completo de cada brazo con diálogo, se añade por ronda el tiempo real
de adquisición, DQ-Pilot, supervisión y liberación y, por separado, el
ajuste de Codex respecto a 3,60 s, con las esperas de cuota. El coste
monetario o en créditos del observador se mantiene fuera de la tabla,
con 395–397 créditos provisionales para hasta 600 respuestas.
La distribución de tiempos y los objetivos de rendimiento siguen
pendientes de evidencia de un recorrido completo y de calibración.

## Proyección por variante tras el H33 integral autorizado

La consulta H33 de desarrollo recorrió Qwen3-8B CUDA, CT2L CUDA
FP32, F5.3 CPU restringido, OSM CPU y VLM CUDA conjunto. El navegador
detectó el terminal de API a los 587,908 s. El orden de las diez filas
se confirmó en el navegador antes de 588,48 s. El escenario esperado
usa los tiempos de pared de cada etapa, con sus guardas y su liberación.
La etapa VLM incluye la adquisición y cuatro vistas en un único worker.
Recibo de tiempos (evidencia local).

| Etapa | Segundos observados |
|---|---:|
| Qwen E0 y admisión del texto | 60,900 |
| Recuperación CT2L E0 | 35,183 |
| F5.3 restringido y OSM | 375,844 |
| Adquisición y reranking VLM conjunto | 115,783 |

El favorable conserva los costes de desarrollo originales. El
conservador conserva Qwen CPU y la hipótesis de cinco ciclos visuales.
Su estimación de OSM y CT2L E0 incorpora el coste observado cuando
supera el supuesto previo. La tabla muestra horas por 50 ejecuciones.

| Variante | Favorable (h) | Esperado (h) | Conservador (h) |
|---|---:|---:|---:|
| V1 · D0-O0-V0 | 1,08 | 1,33 | 2,13 |
| V2 · D1-O0-V0 | 2,35 | 3,89 | 7,67 |
| V3 · D0-O1-V0 | 4,35 | 6,55 | 7,35 |
| V4 · D0-O0-V1 | 2,31 | 2,94 | 5,50 |
| V5 · D1-O1-V0 | 5,62 | 9,11 | 12,89 |
| V6 · D1-O0-V1 | 3,58 | 5,50 | 11,04 |
| V7 · D0-O1-V1 | 5,58 | 8,16 | 10,72 |
| V8 · D1-O1-V1 | 6,85 | 10,72 | 16,26 |
| **400 ejecuciones** | **31,70** | **48,22** | **73,56** |

Los totales se calculan antes del redondeo por fila. La subida se
explica principalmente por el coste de F5.3 CPU en este recorrido.
Los tres escenarios son proyecciones parciales a partir de un caso
D0-O1-V1 y las referencias previas. Se mantienen las estimaciones de
E1–E3. Las 200, 400 o 600 rondas siguen pendientes de sumar el coste de
DialogueVPR y el ajuste del coste efectivo de Codex respecto al proxy
de 3,60 s por respuesta. También queda por verificar su cuota.
Los 395–397 créditos siguen siendo una estimación provisional de la cuenta
de Codex. El consumo de API Data&AI se registra aparte.
Cálculo por variante y supuestos (evidencia local).

## Presupuesto de cierre y escenarios de reutilización

### Proyección con las mediciones de E3

Escenario de desarrollo de tres rondas por brazo con diálogo. Utiliza
90,068 s de E0 (Qwen y CT2L) y 482,903 s adicionales de diálogo (201,719 s
de DQ-Pilot, 236,073 s de las seis operaciones de actualización E1–E3,
34,311 s de paneles y 10,800 s del proxy provisional del observador).
En los brazos sin diálogo se usan los 375,844 s de F5.3 y OSM medidos
en H33. Tras diálogo se usan 374,993 s de la operación F5.3 CPU detenida
más 6,137 s de geometría activa de H33 como proxy. El componente visual
con adquisición usa 115,783 s de H33. El fallback sin claims de E3
acredita cero inferencias en ese diagnóstico y su frecuencia experimental
sigue por medir. El agrupamiento local se observó en escala de milisegundos.
Los tiempos excluyen las esperas entre etapas supervisadas, la variabilidad
del observador, las pausas de campaña y los costes de auditoría. Son
estimaciones de cómputo y operación por etapa, con perfiles de desarrollo.
[Mediciones E3 y alcance](Extractor_Evidencias/README.md#04-integracion-ia-f53_e3_refinement_closure-latencias-observadas-y-disponibilidad-de-perfiles).

| Variante | D–O–V | min por consulta | 50 sin reutilizar (h) | Aporte con reutilización ideal (h) |
|---|---|---:|---:|---:|
| V01 | 0–0–0 | 1,50 | 1,25 | 1,25 |
| V02 | 0–1–0 | 7,77 | 6,47 | 5,22 |
| V03 | 0–0–1 | 3,43 | 2,86 | 1,61 |
| V04 | 0–1–1 | 9,69 | 8,08 | 1,61 |
| V05 | 1–0–0 | 9,55 | 7,96 | 6,71 |
| V06 | 1–1–0 | 15,90 | 13,25 | 5,29 |
| V07 | 1–0–1 | 11,48 | 9,57 | 1,61 |
| V08 | 1–1–1 | 17,83 | 14,86 | 1,61 |
| **400 filas** | | | **64,29** | **24,90** |

El ahorro ideal modelado es 39,39 h (61,3 %). Se asignan costes una vez
por descripción para E0 y diálogo, una vez por cada una de las dos entradas
a F5.3–OSM (E0 y E3) y por separado para cada brazo visual. Eso implica
400→50 E0, 200→50 recorridos de diálogo, 200→100 F5.3–OSM y hasta 200
operaciones visuales, con 400 resultados independientes. La reutilización
exige equivalencia acreditada y las cifras se suman antes de redondear.
Si se transfiriera solo el delta de generación del control CPU/CUDA
(204,015 − 25,080 s), la sensibilidad sería 54,35 h y 19,93 h. Esa cifra
es condicional y E3 CUDA carece de calificación propia.

### Sensibilidad del presupuesto al E0 del perfil común

Se conserva el presupuesto histórico de 15,46 h con reutilización
ideal y 60,28 h con despachos separados. Como sensibilidad, se
sustituyó el coste de Qwen y CT2L únicamente en E0 por las medianas
de pared de tres E0 liberados de desarrollo. Qwen empleó 66,654 s y
CT2L CPU FP32 de cuatro hilos empleó 25,391 s. H33 V04 terminó la
consulta. H29 y H31 aportaron sus E0 y conservaron su cierre técnico
posterior. El cálculo aplica cada mediana a 50 o 400 E0 según el
escenario y mantiene las etapas de diálogo y refinamiento del
presupuesto de despacho previo.

| Escenario | Referencia histórica | Sensibilidad al E0 medido |
|---|---:|---:|
| Reutilización ideal por identidad | 15,46 h | 15,00 h |
| Despachos separados | 60,28 h | 56,59 h |

Cada segundo adicional de observación media por pregunta sumaría
0,042 h o 0,167 h respectivamente si se producen 150 o 600 preguntas.
Las cifras mantienen fuera las recuperaciones, adquisiciones,
revisiones y F5.3 híbrido elegible. Falta medir esas contribuciones
en trayectorias protegidas completas y verificar con qué frecuencia
el ejecutor puede reutilizar cada operación.
Cálculo y fuentes (evidencia local).

#### Sensibilidad con los prefijos del ejecutor

Con la opción sellada `reuse_admitted_prefixes`, el ejecutor mantiene un
E0 para los brazos sin diálogo y otro para los brazos con diálogo. Los
brazos derivados usan el handoff íntegro de su rama y los recibos de
las tres observaciones cuando proceden. OSM se comparte si el handoff y
la entrada coinciden. Los cuatro brazos visuales conservan su lote
cuando cambia la entrada OSM o la evidencia. La regresión de ocho filas
contabilizó dos E0, tres preguntas, tres observaciones, dos OSM y cuatro
VLM con resultados registrados por separado.

El contraste de dos E0 liberados de H33, en V04 y V08, reprodujo la
misma salida nativa de Qwen, los tokens efectivos de CT2L y los 1.671
candidatos con orden y puntuaciones idénticos. Sus identificadores de
consulta, estados, entradas nativas y recibos siguieron ligados a
operaciones distintas. La coincidencia física acredita la paridad del
cálculo. La reproducción exacta conserva los dos prefijos bajo el
contrato vigente.
Cotejo E0 entre ramas (evidencia local).

| Escenario | E0 por modelo | Actualizaciones por modelo | Preguntas DQ | OSM | VLM | Despachos estimados |
|---|---:|---:|---:|---:|---:|---:|
| Reutilización ideal anterior | 50 | 150 | 150 | 100 | 100 | 15,00 h |
| Prefijos del ejecutor | 100 | 150 | 150 | 100 | 200 | 20,55 h |
| Despachos separados | 400 | 600 | 600 | 200 | 200 | 56,59 h |

Las tres cifras aplican las mismas medianas E0 y los costes de despacho
históricos. El escenario del ejecutor conserva el supuesto de que los
50 diálogos concluyen y OSM admite la reutilización por identidad.
Quedan fuera adquisición, observador, revisión, recuperación y F5.3
híbrido elegible. El contador oficial se mantiene en cero.
Cálculo y fuentes (evidencia local) ·
Regresión (evidencia local).

El ejecutor coteja también los textos acumulados, rankings, paneles,
turnos y recibos de admisión guardados en la rama derivada antes de
reanudarla. Una prueba alteró una respuesta solo en la rama con VLM
pendiente. El ejecutor la rechazó antes de despachar y pudo
reanudar el resultado cuando se restauró la respuesta original. Cada
VLM mantiene su lote y sus veredictos ligados a las propias huellas.
Se conservan las tres proyecciones y las 400 filas planificadas.
Regresión de integridad del prefijo (evidencia local).

#### Cinco mediciones de E0 del perfil común

Los E0 liberados de H28 y H26 se suman a H33, H29 y H31. Las medianas
de pared pasan a 65,517 s para Qwen y 25,367 s para CT2L CPU FP32 de
cuatro hilos. Se conserva el recuento de operaciones de cada escenario
y se sustituye únicamente el tiempo de E0.

| Escenario | Proyección de despacho | Horas adicionales si la media del observador aumenta un segundo por pregunta |
|---|---:|---:|
| Despachos separados | 56,46 h | 0,167 h |
| Prefijos implementados | 20,51 h | 0,042 h |
| Reutilización ideal | 14,99 h | 0,042 h |

H28 conserva un E0 técnico y H26 un E1 con una ronda admitida. Sigue
pendiente la pared completa de V08 y la frecuencia efectiva de
reutilización en Atlas. Adquisición, observación, revisión,
recuperaciones y F5.3 híbrido elegible se presupuestan por separado.
Muestras, cómputo y condiciones (evidencia local).

### Escenarios previos del modelo de campaña

V01–V08 son las etiquetas vigentes. El código de factores preserva la
identidad de las 400 filas. H33 es una medida de **V04**, con 587,908 s
hasta el terminal detectado y 588,48 s como cota hasta el Top-10 visible.
Las otras cifras de la tabla son estimaciones.
Medición H33 (evidencia local).

| Variante | Factores D–O–V | Latencia por consulta F / E / C (min) | 50 consultas F / E / C (h) | Aporte a 400 filas con reutilización F / E / C (h) | Componentes añadidos sobre E0 |
|---|---|---:|---:|---:|---|
| V01 | D0-O0-V0 | 1,29 / 1,60 / 2,56 | 1,08 / 1,33 / 2,13 | 1,08 / 1,33 / 2,13 | E0 Qwen + CT2L |
| V02 | D0-O1-V0 | 5,21 / 7,87 / 8,82 | 4,35 / 6,55 / 7,35 | 3,27 / 5,22 / 5,22 | F5.3 + OSM |
| V03 | D0-O0-V1 | 2,77 / 3,53 / 6,60 | 2,31 / 2,94 / 5,50 | 1,23 / 1,61 / 3,37 | Adquisición y VLM |
| V04 | D0-O1-V1 | 6,69 / 9,80 / 12,86 | 5,58 / 8,16 / 10,72 | 1,23 / 1,61 / 3,37 | F5.3 + OSM, adquisición y VLM |
| V05 | D1-O0-V0 | 3,51 / 7,51 / 15,21 | 2,92 / 6,25 / 12,67 | 1,85 / 4,92 / 10,54 | Diálogo, observador y E1–E3 |
| V06 | D1-O1-V0 | 7,43 / 13,77 / 21,47 | 6,19 / 11,47 / 17,89 | 3,27 / 5,22 / 5,22 | Diálogo, F5.3 + OSM |
| V07 | D1-O0-V1 | 4,99 / 9,44 / 19,25 | 4,16 / 7,86 / 16,04 | 1,23 / 1,61 / 3,37 | Diálogo, adquisición y VLM |
| V08 | D1-O1-V1 | 8,91 / 15,70 / 25,51 | 7,43 / 13,08 / 21,26 | 1,23 / 1,61 / 3,37 | Diálogo, F5.3 + OSM, adquisición y VLM |
| **Total** | **400 filas** | | **34,01 / 57,67 / 93,56** | **14,40 / 23,13 / 36,58** | |

Favorable, esperado y conservador modelan respectivamente 1, 2 y 3
rondas. E0, F5.3–OSM y VLM toman los componentes del recibo de H33 y
sus escenarios previos. Las actualizaciones Qwen, CT2L y el proxy de
3,60 s por respuesta ya estaban incluidos en el subtotal de diálogo.
Se añade un coste por panel y DQ-Pilot de 41,54 s en el favorable
(adquisición, carga y generación observadas), 85,05 s en el esperado
(pared de panel y pregunta, con supervisión), y 120 s como supuesto
conservador. La prueba de Q1 detenida aporta mediciones de sus etapas
completadas y se excluye su tiempo total como estimador de una sesión.
El piloto posterior midió 86,78 s para panel y Q1 y 76,43 s para panel
y Q2. La mediana con la observación anterior es 85,05 s. Q2 terminó
rechazada por redundancia.
Los relojes de VLM parten de cuatro vistas en H33 y antecedentes por
tramos. El lanzador factorial fija actualmente una vista por sesión.
La cobertura, presupuesto definitivo, colas, coste de transferencias,
fallos, cuota y latencia del observador aislado requieren mediciones de
calibración. Los minutos y horas se redondean al presentar.
Recibo por componentes (evidencia local) ·
Mediciones de la Q1 detenida (evidencia local) ·
Piloto hasta E1 (evidencia local).

El aporte con reutilización distribuye entre variantes los componentes
que se ejecutarían una vez por entrada equivalente. Asigna E0 a V01,
el diálogo a V05 y F5.3–OSM a V02 y V06. Mantiene los cuatro recorridos
VLM por ubicación. El límite supone caché inmediata y coste de
validación despreciable. La latencia independiente de cada consulta
figura en la tercera columna. Los totales se calculan antes del redondeo.

| Etapa | Ejecuciones sin reutilización → límite teórico | Identidad que debe verificarse |
|---|---:|---|
| Qwen E0 | 400 → 50 | Literal, política de admisión, prompt, checkpoint, backend, opciones generativas y salida admitida. |
| CT2L E0 | 400 → 50 | Texto cartográfico exacto, tokenizer, galería y catálogo, checkpoint, precisión, cosenos y ranking completo. |
| DialogueVPR | 200 → 50 | E0, estado por turno, panel con orden y hash de imágenes, políticas y preguntas, historial literal y respuestas. La trayectoria termina antes de OSM o VLM. |
| Respuestas principales | Hasta 600 → hasta 150 | Expediente del observador, pregunta, aclaraciones e historial previos exactos bajo el mismo manifiesto. |
| F5.3 | 200 → 100 | Descripción acumulada, literales admisibles, esquema, configuración, versión y recibo de extracción. |
| Geometría OSM | 200 → 100 | Claims F5.3 admitidos, geometrías, política, contexto y Top-50 con orden y puntuaciones. |
| Adquisición, embeddings y VLM | Dependiente de cobertura | Usar bytes y procedencia idénticos para la adquisición. Para embeddings comprobar modelo, procesador, resolución, orden, dtype y huellas. Para VLM exigir además idénticos scores de entrada, selección, gate, claims, OCR, reglas de admisión y fusión. |

Cada ronda admite una principal y hasta dos aclaraciones. Con tres
rondas por trayectoria, el techo es de hasta 1.800 interrogativas
totales en 200 trayectorias, o 450 en las 50 ideales. Las aclaraciones
van en el mismo paquete de respuesta de la ronda. El techo de
interrogativas sirve para dimensionar el contenido y no añade por
sí mismo llamadas al observador. Se medirán los paquetes completos,
el volumen de aclaraciones y la cuota.
[Contrato de contexto](../../src/tfg_phase0/dq_iterative_context.py).

El ejecutor ya conserva una sesión por fila y el observador deduplica
peticiones idénticas entre variantes. Los recibos distinguen si se recuperó
una respuesta, si hubo una llamada nueva a Codex, cuánto tardó el origen
y cuánto duró el intercambio medido. La caché de adquisición y la
reutilización del encoder VLM dentro de un worker tienen su propia
procedencia. Los demás límites son estimaciones. Una caché entre variantes
deberá ligar cada resultado reutilizado al recibo de origen y a la
entrada verificable de la fila consumidora, con una marca de reutilización
y un reloj de lectura. Los fallos y la cobertura insuficiente conservan
su estado. Cuando OSM cambie puntuaciones, selección o evidencias
admitidas, se vuelve a ejecutar la parte del VLM que tenga entradas
distintas. El informe de campaña contará inferencias reales, aciertos de
caché, tiempos de campaña y latencia individual por separado.
[Adaptador factorial](../../backend/atlas_api/factorial_adapter.py) ·
[Archivo del observador](../../src/tfg_phase0/factorial_observer.py).

### Sensibilidad de la campaña a F5.3 CUDA

El modelo esperado usa 96,083613 s para E0 y CT2L, 354,25 s para el
diálogo con dos rondas y observación, 375,844454 s para F5.3 CPU más
geometría OSM y 115,782519 s para adquisición y VLM. Los relojes de la
tabla por variante incluyen sus etapas supervisadas. Los cuadros de
campaña suman únicamente el trabajo nuevo bajo cada escenario.

| Escenario esperado | E0 y CT2L | DialogueVPR | F5.3 y OSM | VLM | Horas |
|---|---:|---:|---:|---:|---:|
| CPU sin reutilización | 400 | 200 | 200 | 200 | 57,67 |
| CPU con reutilización ideal | 50 | 50 | 100 | 200 | 23,13 |
| CUDA sin reutilización, provisional | 400 | 200 | 200 | 200 | 47,73 |
| CUDA con reutilización ideal, provisional | 50 | 50 | 100 | 200 | 18,16 |

El análisis sustituye **204,02 s** de generación CPU por **25,07 s**
de generación CUDA dentro del subtotal F5.3–OSM, suponiendo que
los demás costes del subtotal se mantienen. El delta es **178,95 s**
por inferencia nueva. La reducción es **9,94 h** para 200 inferencias
y **4,97 h** para 100. El reloj de ventana del monitor de la sonda
CUDA fue **42,65 s** y se conserva separado de la generación. Se
aplica el delta a los conteos de cada fila y una sola vez. V02, V04,
V06 y V08 aportan 50 ejecuciones nuevas cada una en el escenario
individual. En la campaña ideal sólo V02 y V06 aportan 50 F5.3 nuevas
cada una. Los resultados recogidos siguen siendo 400.

Los tiempos CUDA son una sensibilidad al delta de generación de un
caso archivado. El subtotal CPU de referencia procede de H33. La
proyección presupone transferibilidad del delta, coste equivalente de
supervisión y geometría, y reutilización instantánea cuando se
acredite la equivalencia. Se medirá la latencia individual y la de
campaña con el perfil ordinario calificado, registrando por separado
espera, preflight, generación, liberación, aciertos de reutilización
y aclaraciones. En E0 y CT2L se conservan 350 resultados reutilizados
en el escenario ideal, en DialogueVPR 150 y en F5.3 y OSM 100.
Modelo temporal H33 (evidencia local) ·
[Generación F5.3 CUDA](../../docs/EXPERIMENTS.md#2026-11-30--f53-cuda-con-caché-kv-estática-acotada).

### Equivalencias acreditadas hasta el cotejo offline

El ahorro esperado modelado es de **34,54 h (59,9 %)**, desde
57,67 h hasta 23,13 h. El cotejo local contó 400 identidades únicas
en el manifiesto de fixture, con ocho variantes por ubicación y 50
filas por variante. Las pruebas verifican la conservación de la
traza individual y el uso de una respuesta del observador al repetir
la petición íntegra bajo el mismo manifiesto. Las preguntas siguen
siendo salidas de DQ-Pilot. En el piloto real, siete de las diez
fotos de Q2 se recuperaron de la caché. Se conserva también la
medida histórica de reutilización del encoder VLM para claims de
una misma vista, 58,23 s ahorrados en la comparación emparejada.
Los ahorros de ese ensayo y de la proyección de campaña tienen
ámbitos distintos. Cotejo del manifiesto (evidencia local) ·
[Pruebas del observador](../../tests/test_factorial_runtime_adapter.py) ·
Recibo de reutilización del encoder (evidencia local).

Queda pendiente acreditar en la campaña la reutilización entre
variantes de E0, CT2L inicial, la trayectoria DialogueVPR, F5.3,
OSM y los veredictos visuales. El presupuesto atribuye únicamente
los ahorros del escenario con equivalencias verificadas. Los
presupuestos individuales se mantienen por variante. Los tiempos
efectivos y aciertos se medirán con los recibos de calibración.

Se volvieron a comprobar las huellas de seis fotos de calibración y
las 50 plazas pendientes de asignación. La admisión mantiene 25 m de
precisión máxima y 100 m de separación, revisión personal y
exclusión global frente a los manifiestos de inferencia. Los
expedientes pendientes conservan su estado de origen.
Cotejo de calibración y plazas (evidencia local).

Se compararon tres expedientes de desarrollo con texto,
tokens efectivos y 1.671 filas de E0 idénticos. Los dos
expedientes posteriores cambiaron la entrada fotográfica
de la posición ocho respecto al piloto hasta E1. Coincidían
nueve de los diez aportes por orden, ID, secuencia, dimensiones
y hashes. La clave de reutilización de DialogueVPR debe
incorporar el panel completo y su procedencia junto con
el ranking y la trayectoria vigente.
Comparación offline de paneles (evidencia local).

### Sensibilidad de ocho escenas al coste de E0

Las referencias de planificación son 56,15 h con despachos
separados, 20,44 h con reutilización implementada y 14,95 h en
el escenario ideal. Al incorporar solo E0 de H27 y H36,
las medianas privadas de ocho escenas quedan en 59,90 s
para Qwen y 25,35 s para CT2L. Con el resto de parámetros
fijos, la sensibilidad de los tres escenarios es de 55,84 h,
20,36 h y 14,91 h, respectivamente. La recepción instalada
debe medir adquisición, observación, recuperaciones, pérdidas
de cobertura, segundos intentos y F5.3 híbrido cuando proceda.
Cálculo con ocho E0 (evidencia local).

### Reutilización y pared en la calificación independiente de F5.3

El cotejo independiente comparó una única inferencia CUDA de 25,08 s
con el resultado ordinario archivado. Admisión, geometría, puntuaciones
y orden se cotejaron offline desde el terminal sellado. La prueba
conserva evidencia de equivalencia de un expediente, con tiempo
integrado pendiente. Las proyecciones esperadas siguen en 57,67 h,
23,13 h, 47,73 h y 18,16 h bajo los cuatro escenarios vigentes.
Se actualizarán cuando haya paredes integradas suficientes de
calibración. Para cada resultado reutilizado, registrar la huella
consumidora, la referencia al recibo original y la duración de
lectura. Contabilizar esa duración una vez. Mantener la latencia
del origen y cualquier tiempo reconstruido como campos separados.
Cuando cambie una foto, su orden, una respuesta, el prompt o la
configuración, revisar todas las etapas que consumen ese cambio.
Conservar el conteo de llamadas Codex nuevas y de paquetes recuperados
de caché, incluidas las aclaraciones del mismo paquete.
[Recibo y equivalencias](../../docs/TFG_TRABAJO_INDEPENDIENTE.md#calificación-supervisada-de-f53-con-python-independiente).

## Comprobaciones previas del 12 de diciembre de 2026

### Continuidad de desarrollo de B-11

Se cotejó la V08 de Centro-mercado, ya cerrada en Chromium. La comprobación
usa las solicitudes y los recibos de desarrollo archivados. No vuelve a
inferir, toma fotografías ni consulta referencias geográficas de custodia.

* E0–E3 conservan cuatro pares Qwen y CT2L físicos. Qwen recibe la
  respuesta del turno y el estado acumulado. CT2L recibe el texto de
  esa revisión y la huella de su terminal. Se verificaron 1.671
  puntuaciones por etapa y la identidad de la reserva Top-50.
* Las siete solicitudes de DQ-Pilot enlazan su entrada con el ranking,
  el historial literal revisado y el panel adaptativo. Los subconjuntos
  visuales de Q1–Q3 conservan los puestos originales de 8, 8 y 10 fotos.
  La vista auxiliar de 20 filas de cada solicitud no modifica la
  reserva de 50 ni el Top-10 final. Se comprobaron los textos declarados
  y el contenido que recibió el generador. Hubo cinco despachos DQ con
  éxito y dos terminales fallidos por pregunta inválida. Tres preguntas
  B llegaron al observador de desarrollo.
* F5.3 utilizó la ruta determinista. OSM y VLM mantuvieron el orden por
  fallback. Se conservaron cuatro cotejos de vínculo y 16 liberaciones
  nativas, incluidas las de los fallos. El comprobador detectó las 66
  alteraciones de control. Comprobación reproducible (evidencia local) ·
  Resultado (evidencia local) ·
  Controles negativos (evidencia local).

El expediente corresponde a un caso exterior sintético de desarrollo.
Para el cierre científico siguen pendientes el recorrido continuo con
observador aislado, la procedencia de las respuestas y la custodia del
GT, los permisos y liberaciones bajo Atlas y la calificación integral
del perfil que se vaya a congelar. Los ensayos locales de reanudación
con puertos simulados no sustituyen esa ejecución.

### Recepción de campo y presupuesto

Las [seis fichas](Calibraciones/README.md) exponen las 21 lecturas
pendientes y separan la medición del cotejo y de la admisión en custodia.
La comprobación de los límites numéricos conserva los radios de
incertidumbre en las filas 13 y 16. La plantilla vacía tiene cero casos
aptos para revisión. No existe habilitación automática de la campaña.
Hoja local (evidencia local) ·
Impresión A4 (evidencia local) ·
Recepción vacía (evidencia local).

La proyección desde admisión con una observación de desarrollo por brazo
arroja 96,24 h para cincuenta bloques separados y 28,59 h con dos
prefijos equivalentes por bloque y transferencias a coste nulo. Las
mitades sin diálogo y con diálogo corresponden a dos relatos distintos.
El cálculo cubre los 200 pasos OSM y 200 VLM en ambos escenarios.
Requiere calificar la transferencia y presupuestar colas, cuota,
observación aislada, reservas, fallos y reanudación reales. Se excluye la
repetición exacta de Retiro-sendero de la proyección.
Supuestos y sensibilidad (evidencia local) ·
[Cálculo reproducible](Evaluacion_factorial/estimate_development_budget.py).

### Enlace de recibos en el control de B-11 del 13 de diciembre de 2026

El [procedimiento de conciliación](../../docs/FACTORIAL_SIMULATED_OBSERVER.md#comprobación-de-b-11-antes-de-una-trayectoria-real)
distingue la continuidad pública de cada rama, la revisión privada de
tres intercambios y la autorización en vivo. Se reproducen las ocho ramas,
incluida una abstención, y se comprueba la concordancia tras reabrir el
estado. Se conservan 52 negativos de B-11 y se añaden nueve comprobaciones
del enlace con el archivo sintético. No se ha abierto ningún conjunto
sellado. Siguen pendientes la trayectoria protegida y el dictamen de
custodia. Las [seis calibraciones](Calibraciones/README.md) admiten
cotejo separado del acta anclada y continúan sin mediciones admitidas.
