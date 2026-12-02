# Smoke supervisado H11: CrossText2Loc congelado → VLM → Top-10

## Solicitud al responsable de GB10

> ¿Puedes reservar 30 min antes del viernes 27/11/2026, indicando hora UTC y
> contacto de guardia, sin cargas concurrentes relevantes de CPU, GPU o E/S?
> Revisemos el 22/11, 21:02:21–31 y 21:25:20–36 UTC: DQ56 paró dos cargas por
> reclaim directo global (+114 y +69 páginas), sin atribución a un proceso.
> ¿Qué procesos, cgroups, servicios o tareas programadas coincidieron? ¿Podemos
> contrastar `MemAvailable`, swap libre y actividad, PSI y zona Normal
> (páginas libres, watermarks y reservas) con la telemetría existente? Confirma
> si hay una condición de infraestructura que impida una carga segura y quién
> puede coordinar la exclusión. Haríamos dos ejecuciones separadas, nunca a la
> vez, solo con autorización y con DQ56 y StageLease intactos.

## Identidad y alcance

- H11 development, `es_original`, galería 50 m y Top-10 CT2L congelado. Se fija
  la primera celda (`R0006_C0007`) y, sin mirar predicciones previas, su foto
  de perspectiva más cercana: Mapillary `117100671476567`, 8,38 m del centro.
  JPEG 1024 × 768, `miguel_andrade`, CC BY-SA 4.0,
  SHA-256 `8d16903906db39c1d8e2b05ca3b6021954109876fa5a4905d2f0d2cdab45d978`.
- Un claim literal histórico revisado, «intersección», se trasladó al contrato
  actual con equivalencia comprobada de proposición, span y descripción.
  No se verifica orientación, presencia de un teatro ni la posición real del
  observador. La foto se vincula al candidato por geometría, no por GT. No se
  presume una evaluación independiente ni un cambio del orden del Top-10.
- El manifiesto histórico registra revisión de términos y adquisición. La
  autorización nueva debe confirmar reutilización local para inferencia fija,
  sin redistribución ni ampliación del corpus, y la selección de un solo claim.
- `Qwen/Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`:
  cuatro shards (17.534.339.512 B); tamaños y revisión del caché comprobados,
  sin leer pesos. El runner comprobará los cuatro SHA-256 antes de la carga.
- Referencia [H11 V4 histórico](PHASE_VLM_INTEGRATION_STAGE1_RESULTS.md):
  carga 97,88 s; picos 18,08 GB CUDA asignada, 18,27 GB reservada y 18,51 GB
  RSS. No sumar esos picos como estimación del consumo unificado. Una llamada
  reduce la generación, no el tamaño de carga. Presupuesto: 240 s más
  preflight/postflight, un lanzamiento/carga/generación, 24 tokens, cero retries.

## Lanzamiento pendiente

En el worktree operativo `feature/integrated-app` (código V4 idéntico a PR #4;
adaptador de supervisión y dependencias operativas locales). Usar únicamente
el SHA de la aprobación canónica emitida por el operador, no uno calculado
para autoaprobar el paquete. La aprobación debe ser nueva, ligada al plan y
con caducidad UTC dentro de la ventana. No ejecutar `run_visual_fixture_v4.py`
directamente.

```bash
cd /tmp/opencode/tfg-integrated-app
P=/tmp/opencode/dq-v4-h11-one-shot-20261123
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 /home/dataai/Projects/vllm-docker/.venv/bin/python \
  -m scripts.run_final_visual_v4_supervised run-authorized --packet "$P" \
  --authorization "$P/approval.operator.json" --approved-sha256 "$APPROVED_SHA256"
```

El sello pendiente está en `$P/approval.request.json` (no es un permiso).
Supervisor one-shot DQ53, monitor y postflight de CT2L supervisado. Docker sin
red, sin capacidades ni privilegios nuevos, IPC privado, raíz e inputs RO y
salida dedicada. El gate no carga hasta tener lease e identidad durable.
El resultado queda en `$P/private-inbox/terminals/`, no va a producción.

No iniciar con lease ocupado, CUDA ajena, Ollama residente, menos de 40 GiB
disponibles, PSI avg10 ≥ 0,10 %, dispersión > 1 GiB en preflight o deltas de
swap/reclaim/OOM; aplicar las mismas guardas durante el lanzamiento según el
monitor existente. Ante STOP, timeout, evidencia inválida o postflight no
conforme, no publicar Top-10 de éxito ni reintentar; con cierre no acreditado,
retener StageLease y reconciliar con el subcomando `reconcile --packet "$P"`.
Una abstención visual válida conserva exactamente el Top-10 base.
