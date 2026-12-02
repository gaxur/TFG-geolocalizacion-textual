# FLEX-CPU-CONCISE-01 listo para autorización

El [resultado real de E1 y la auditoría multivisual](DQ_FLEX_E1_MULTIVISUAL.md) actualizan este expediente de preparación.

Se prepararon tres operaciones CPU one-shot aisladas a partir de los paneles
de desarrollo Madrid E0–E2 del piloto cerrado `dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51`.
La selección se verificó por los UUID archivados y su linaje. Las tres
operaciones pertenecen a esa misma sesión de desarrollo y quedan fuera
de las particiones selladas. Se verificaron las huellas de las salidas
nativas y de los commits privados originales.

## Mensaje y controles

El sistema pide una frase breve sobre el contraste visual y una pregunta
centrada en un rasgo observable que distinga los lugares y que el testigo
aún pueda aclarar. Admite hasta dos aclaraciones del mismo rasgo para una
respuesta conjunta. SHA-256 del mensaje
`02fbfb1f65b67e63621eca49ea89996342190810cda8ae904b893c03f6061b3d`.

Se verificó igualdad de los mensajes de usuario, historial literal,
restricciones y cuatro JPEG en el mismo orden. Los paquetes excluyen del
prompt coordenadas, rangos, scores y GT. Checkpoint oficial
`cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40`, CPU BF16/SDPA, greedy,
penalización 1,05, semilla de instrucción 42, caché KV y límite de
1.024 tokens. Se conservan el lanzador CPU, las condiciones DQ56 y
StageLease, y el runtime de los archivos históricos, verificado hasta
binario y paquetes. Los hilos efectivos del baseline no constan en la
traza. La variante conserva la política de hilos por defecto del lanzador.

## Planes y preflights

| Etapa | UUID | SHA-256 del plan | SHA-256 de la operación |
|---|---|---|---|
| E0 | `320c8bc2-90ed-4294-b31d-ad53fb12a7b7` | `8edf5994dc3a09e4a1cc9c834b2305c4d88d59d309e2145e2d70467d62cce6f7` | `736c989ec90866d064113429adc152895bea0a6fc38abdab2cfc182a11577da5` |
| **E1** | `dd99aee9-428b-45a1-9334-7fe42c81e248` | `f6be5e348761324ed7550584676733c5ee77959a427952111a0013f372f1393f` | `dce6d9b3465d6484c024fd4ede2e2a7e8a8519c8fbc7b1444f02dbe94af21761` |
| E2 | `8d8e795d-8fc8-4937-a752-3c5762a4c02f` | `3a85e55e89e03ec4b8e19cf85d866352d47a5796caaa4fdf0231107f06e93a62` | `b70010ca4a127cc798f01ed962cf4f498eb73d33186608a51172f7272228255d` |

| Etapa | Control archivado | Entrada control → concisa | Preflight | RAM mínima disponible |
|---|---|---:|---|---:|
| E0 | Q1 `24102f5d` | 4.340 → 4.359 | PASS | 90,74 GiB |
| **E1** | Q2 `12c0bd04` | 4.025 → 4.044 | PASS | 90,81 GiB |
| E2 | Q3 `bdef5167` | 3.723 → 3.742 | PASS | 90,79 GiB |

Los tres planes y recibos están en la raíz privada
`.runtime/dq-flexible-concise-01/E{0,1,2}`. El procesador oficial verificó
rejillas, orden e identidad de entrada. El worker pasó `--validate-only`
dentro del sandbox real CPU, con sockets bloqueados y límite cgroup de
32 GiB. PSI de memoria avg10 0,00 % en las ventanas, sin deltas bloqueantes
de reclaim, swap u OOM. StageLease quedó libre, sin claims de estas
operaciones. Se verificaron manifiesto y auxiliares del checkpoint. La
verificación completa de shards forma parte del arranque autorizado, antes
de cargar pesos. Cero cargas de pesos y cero inferencias en la preparación.
87 pruebas dirigidas aprobadas y una omitida.

## Primera y única ejecución propuesta ahora

Autorizar **E1** por UUID y SHA-256 del plan. Permite contrastar el mayor
tiempo histórico de generación, **503,396 s**, y revisar la principal más
aclaración frente a Q2. Una reducción del 30 % en esta pareja equivale a
**352,38 s** o menos. La autorización se materializaría para una única
carga, una única generación y cero reintentos. Ligará operación, plan y
caducidad. El supervisor repetirá el preflight de recursos al reclamar
StageLease y exigirá cierre y liberación acreditados. Cada operación
conserva la política histórica de 60 GiB de margen y cgroup de 32 GiB.
Las salidas irán exclusivamente a la raíz experimental.

Tras E1, revisar el ahorro y la validez. Una mejora clara con calidad
comparable justifica pedir E0 y E2 por separado para comprobar la mediana
de tres pares. Una salida truncada, una degradación clara o una falta de
ahorro suficiente detienen la ampliación y dan prioridad a la calificación
controlada de GPU GB10. Un solo par es una señal de cribado. El alcance
máximo del ensayo es tres generaciones aisladas.

## Comparación

Por par registrar TTFT, generación, entrada, tokens generados, think y
question retokenizados con el tokenizer fijado, EOS, tokens/s globales y
tras el primer token. Descomponer el ahorro de generación en delta de TTFT
y delta de tiempo posterior. Contrastar luego número de tokens y tasa de
decodificación para explicar el segundo delta. Registrar máximos
muestreados de RSS agregado y `memory.current`, PSI, reclaim, swap y OOM.
Un pico muestreado es una cota observada. Incluir fallos con salida privada
conservada en el denominador sin rescate ni repetición.

Para revisión ciega, mostrar panel e historial comunes y solo el bloque de
pregunta de cada salida en orden aleatorio con IDs opacos. Mantener la
correspondencia privada hasta entregar las puntuaciones. Usar la misma
rúbrica para ambos lados y registrar omisiones o rechazos estructurales
por separado. Puntuar discriminación, novedad, redundancia,
complementariedad, interpretabilidad, respuesta humana y aclaraciones
ligadas al mismo referente. Cada salida archivada cuenta una sola vez
en su pareja. Con tres pares, se exige que la mediana de generación sea
como máximo el 70 % de la mediana histórica y que la revisión ciega
conserve validez y calidad discriminativa. Los resultados serán de
desarrollo, dado que los paneles comparten la trayectoria.

[Auditoría histórica y rúbrica](DQ_FLEXIBLE_OFFLINE.md)
