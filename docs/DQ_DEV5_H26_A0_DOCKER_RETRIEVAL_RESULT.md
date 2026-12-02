# DQ-DEV.5: resultado del preflight H26 A0/R0

## 1. Decisión

```text
BLOCKED_BY_INTEGRITY_FAILURE
```

La ejecución se detuvo antes de crear o consumir una autorización, antes del
gate `stable-swap-v2`, antes de iniciar Docker/GPU y antes de cualquier llamada
CT2L. No se generó ranking.

## 2. Identidad auditada

Los artefactos solicitados coinciden byte a byte:

| Artefacto | SHA-256 |
|---|---|
| Plan | `b35ae93a29025a6d9902d3291be0c79542d441b3202fedf9357494412c5280a7` |
| Request pending | `bee2ca5ed4b81d30e3c3f60433303529f68c09bca4e14e0c86d45fd8aa2c77b5` |
| Manifest | `1f5b3c11110442ba46329df4eacaf6f8a75af730dee7f2f750529823086135ac` |
| Supervisor | `453ea67ff4244f3f68b89422cf852117be5d06781cf5a9d9e48c7e8b4b0663c6` |
| Adapter | `8a25f0d9797b6cb01921b3f42cf557fd5a9da089d18654a49c3fa17df0f75bdb` |
| Worker | `d331fc3a8992e2948fff4cfcca68f7bd6ba6a540c2c62200d0d6ff549c0c03ce` |
| CT2L checkpoint | `d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d` |
| CLIP | `3035c92b350959924f9f00213499208652fc7ea050643e8b385c2dac08641f02` |

Call ID:

```text
dialogue-call-sha256-ab6765ed4459cf7b68c19181f4d05ac7ab6621ee3db28a82af8132ece85fa6bc
```

También se verificaron:

- imagen `crosstext2loc-gb10:f511` con image ID autorizado;
- Docker operativo;
- output `run/` ausente;
- ES0 SHA `92501094...be4b`;
- 253 IDs canónicos únicos;
- universo ordenado SHA `c7048b38...b356`;
- runtime/región/CVG y permisos de lectura;
- request todavía `PENDING_OPERATOR_AUTHORIZATION`, `approved=false`.

## 3. Fallo de integridad detectado

El supervisor congelado calcula sobre el resultado:

```python
observed = candidate_ids_hash(ids_en_orden_de_ranking)
if observed != expected_ids_hash:
    raise DialogueTransitionError("universo de ranking divergente")
```

Sin embargo, `expected_ids_hash` corresponde al orden de almacenamiento de la
galería/embedding manifest. Un ranking CT2L correcto ordena esos mismos IDs por
similitud, no por orden de almacenamiento.

Comprobación no inferencial con A3/E0 histórico:

```text
candidate count:                  253
mismo conjunto de candidate IDs: true
mismo orden:                      false
orden canónico SHA:               c7048b38...b356
orden de ranking SHA:             e788710d...0a50
resultado del supervisor:         universo de ranking divergente
```

A3/E0 solo se usó como ranking histórico ya congelado para comprobar la forma
del contrato. No se abrió GT ni se evaluó corrección geográfica.

Por tanto, un A0 válido con el universo completo probablemente sería rechazado
como output inválido después de consumir la única autorización. La validación
congelada no satisface el criterio de universo verificable.

## 4. Segundo defecto

`validate_ranking()` no comprueba que `cosine_similarity`:

- exista;
- sea numérica y finita;
- sea monótona no creciente;
- respete el desempate declarado cuando corresponda.

DQ-DEV.5 exige expresamente puntuaciones finitas y ranking consistente. Ejecutar
sin esa validación impediría aceptar científicamente el resultado.

## 5. Preflight de recursos

Se realizaron comprobaciones instantáneas de solo lectura:

- D098 único proceso GPU, PID 2577213, 17.817 MiB;
- GPU utilization 0 % en la observación;
- RAM disponible 66,20 GB;
- PSI some/full avg10 = 0;
- Ollama vacío;
- contenedores healthy;
- sesión D098 `waiting_user`, pregunta 3, SHA intacto.

No se ejecutó el muestreo `stable-swap-v2`, porque el fallo contractual anterior
ya obliga a detenerse antes de consumir autorización. Estas observaciones no se
presentan como un preflight aprobado ni reutilizable.

## 6. Ejecución y autorización

```text
autorización nueva creada: false
autorización consumida:    false
attempt.json creado:       false
supervisor.json creado:    false
Docker GPU iniciado:       false
CT2L calls:                0
Qwen calls:                0
retries:                   0
```

Artefacto de bloqueo:

```text
/tmp/opencode/dq-dev5-h26-a0-preflight-v1/integrity-block.json
```

El request DQ-DEV.4 permanece pending y el directorio real `run/` sigue ausente.

## 7. Integridad D098 e H26

Permanecen intactos:

- D098 main SHA `b4d78892...db7`;
- Compose SHA `6be3aff1...836`;
- perfil D098 SHA `f7cc6df8...5f1`;
- sesión SHA `7e0d6878...012da`;
- H26 histórico SHA `4ada2986...59fb`;
- preguntas/respuestas, ES0–ES3, EN0–EN2 y A3/E0–E2;
- R3/E3 ausentes;
- H38–H61 cerrado;
- H27–H37 no iniciadas.

## 8. Corrección mínima

Una fase posterior debe:

1. validar igualdad del **conjunto** de 253 IDs contra el universo canónico,
   independientemente del orden del ranking;
2. registrar por separado el hash del orden observado del ranking;
3. validar scores numéricos, finitos y no crecientes;
4. validar ranks 1–253, IDs únicos y tie-break contractual;
5. añadir regresión con un ranking que reordene correctamente el universo;
6. congelar nuevos hashes de supervisor y adapter;
7. regenerar plan/request/call ID A0;
8. ejecutar un nuevo `stable-swap-v2`;
9. solicitar una autorización nueva.

No debe modificarse silenciosamente el supervisor congelado ni reutilizarse el
request actual. A2/R1 y H27 no se inician automáticamente.
