# Ventana controlada de ejecución H26 en PGX

## Estado operativo

La comprobación read-only del 9 de noviembre de 2026 a las 09:32:36Z observó:

- cero procesos GPU compute;
- `ollama ps` sin modelos residentes;
- 108.497.776.640 B de RAM disponible;
- PSI de memoria `some/full avg10 = 0,00`;
- 17.179.680.768/17.179.865.088 B de swap usados.

Este estado instantáneo no acredita una ventana estable. El contenedor `ollama`
permanece activo, con reinicio `unless-stopped` y el puerto 11434 publicado. Un
cliente externo puede volver a cargar un modelo durante la auditoría, como ocurrió
en la ventana extendida anterior. El proyecto no debe detener el contenedor ni
modificar el host.

## Recursos de H26

El `start` usa procesos secuenciales, nunca modelos simultáneos:

1. Qwen3-8B BF16: una carga y una generación `en_cartographic`. Las campañas
   históricas observaron 82–89 s de carga y aproximadamente 16,4–16,5 GB de pico
   CUDA asignado.
2. CrossText2Loc: una carga, una recuperación exhaustiva sobre 253 candidatos y
   descarga. El runtime histórico observó aproximadamente 1,7 GB CUDA después de
   carga y consultas de menos de 0,2 s, sin que esas cifras constituyan un SLA.

Ambos workers usan la imagen inmutable `crosstext2loc-gb10:f511`, red desactivada,
montajes read-only y un directorio de salida dedicado. El flujo se detiene al
producir la pregunta 1.

## Reserva propuesta

Solicitar al responsable de PGX una ventana exclusiva de **20 minutos**. Esta
reserva cubre auditoría de 60 s, preparación administrativa, gate inmediato,
carga Qwen, generación, liberación, carga CT2L, retrieval, selección de pregunta
y margen operativo.

Durante toda la reserva, desde antes de la auditoría hasta comprobar la terminación
del worker CT2L:

- ninguna persona o servicio debe solicitar modelos a Ollama;
- no debe iniciarse ninguna carga CUDA ajena;
- no deben lanzarse builds, inferencias o procesos intensivos de memoria;
- el responsable debe avisar de cualquier trabajo programado o cliente remoto;
- el proyecto no detiene procesos, vacía swap ni cambia configuración.

No es necesario detener el contenedor Ollama si permanece vacío y se garantiza que
ningún cliente lo invocará. Si el responsable considera necesaria una exclusión
más fuerte, cualquier acción sobre servicios corresponde al responsable y queda
fuera de este procedimiento.

## Procedimiento mínimo

1. El responsable confirma por escrito el inicio de una reserva exclusiva de 20
   minutos y que no habrá peticiones Ollama ni trabajos GPU ajenos.
2. Se comprueba en solo lectura `nvidia-smi`, `ollama ps`, RAM, swap y PSI. Si hay
   un modelo residente o proceso compute, se cancela la ventana sin intervenir.
3. Se ejecuta una única auditoría extendida de 31 muestras/60 s. Debe cumplir
   simultáneamente:
   - deltas cero en `pswpin`, `pswpout`, `pgmajfault`, `pgscan_direct`,
     `pgsteal_direct` y `oom_kill`;
   - deltas cero en `pgscan_kswapd` y `pgsteal_kswapd`;
   - PSI some/full avg10 siempre inferior a 0,10;
   - RAM disponible mínima de 40 GiB y oscilación máxima de 1 GiB;
   - cero procesos GPU compute en todas las muestras;
   - Ollama sin modelo residente en todas las muestras.
4. Si falla una condición, se registra `MEMORY_WINDOW_UNSTABLE`, no se prepara
   attempt-002 y termina la actuación.
5. Si pasa, se registra `MEMORY_WINDOW_STABLE`. Esto habilita únicamente preparar
   attempt-002; no autoriza inferencia.
6. Se regeneran runner/plan/hashes y dos solicitudes nuevas, porque las
   autorizaciones attempt-001 están consumidas y los hashes cambiaron al mejorar
   la trazabilidad.
7. El operador revisa y aprueba explícitamente Qwen y CT2L por separado.
8. Inmediatamente antes de inferencia se repite `stable-swap-v1`. Cualquier fallo
   cancela el intento sin retry.
9. Si pasa, se ejecuta exclusivamente `H26 --mode start`: Qwen → EN0 → cierre de
   Qwen → CT2L → E0 → pregunta 1 → cierre de CT2L.
10. Se valida la sesión `awaiting_answer`, se genera la interfaz cegada y se
    detiene la ejecución. No se inicia H27 ni otra ronda.

## Observación adicional antes de Qwen E0 en 18088

El 27 de noviembre de 2026, 31 muestras en 60 s registraron RAM disponible
de 95.544.229.888 a 95.695.302.656 B, PSI some/full avg10 de 0,00 % y
deltas cero de swap, reclaim directo y kswapd, y OOM. StageLease estaba
libre y los cgroups de inferencia observados estaban vacíos. El único
criterio de recursos incumplido fue `pgmajfault` de 2.578.738 a 2.578.931
(+193), vetado por la regla histórica de delta cero de la observación.

La observación adicional de 60 s ahora conserva el contador `pgmajfault`
por muestra y su delta como diagnóstico, según el precedente de
[`stable-swap-v2`](DECISIONS.md#d097--stable-swap-v2-para-h26), disponible
en el precursor Qwen3-VL-8B. Un fallo mayor puede requerir volver a leer
una página de un archivo. Los contadores `pswpin` y `pswpout` miden
las páginas leídas y escritas en swap. Un incremento aislado de
`pgmajfault` no acredita actividad de swap ni presión de memoria. La
observación adicional mantiene los vetos de RAM, PSI, swap, reclaim
directo y kswapd, OOM, cargas GPU/Ollama, StageLease y workers residuales.

La corrección se limita al muestreador adicional para la sesión H26 de
18088. Los gates obligatorios de preparación y ejecución de Qwen,
MemoryGuard, StageLease, los cgroups, el preflight vivo y el postflight
conservan su implementación y sus límites. La autorización específica
sigue siendo necesaria después de un preflight conforme.

La única repetición autorizada (18:46:51–18:47:51 CET) fue
`MEMORY_WINDOW_STABLE`: 31 muestras, `pgmajfault +1` diagnóstico,
PSI some/full avg10 de 0,00 %, RAM disponible entre 95.554.879.488 y
95.672.520.704 B, y deltas cero de swap, reclaim y OOM. Se verificaron
StageLease libre y ausencia de workers de inferencia, procesos de
cómputo GPU y modelos Ollama residentes. El servicio activo conserva H26
en `STOPPED_MEMORY` y carece de una ruta de reanudación para este estado.
No se emitió un nuevo recibo de Qwen E0 y hubo cero inferencias.

## Alternativa conceptual

Si PGX no puede ofrecer una reserva estable, puede evaluarse otra PGX/DGX ARM64
con GPU y memoria suficientes, Docker/NVIDIA Container Toolkit compatible y
capacidad para ejecutar por digest la imagen F5.11. Habría que disponer allí,
mediante el procedimiento autorizado, del snapshot Qwen, checkpoint, CLIP,
CVG-Text fijado, F3, galería y embeddings, verificando todos los hashes.

Esta alternativa implica una campaña de portabilidad y reproducción; no debe
improvisarse copiando pesos ni cambiando CUDA, imagen o dependencias. No se ha
migrado ni ejecutado nada en otra máquina.
