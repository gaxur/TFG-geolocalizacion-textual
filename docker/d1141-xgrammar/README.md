# Imagen D114.1 XGrammar

Esta imagen deriva de `qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1` sin
sobrescribirla. Instala offline:

- `xgrammar==0.2.1`;
- `apache-tvm-ffi==0.1.9`.

Los wheels ARM64/CPython 3.12 no se versionan. Se reconstruyeron desde las
distribuciones locales instaladas en `/home/dataai/Projects/vllm-docker/.venv` y
se verificaron antes del build. El contexto temporal de build debe contener:

```text
wheels/SHA256SUMS
wheels/xgrammar-0.2.1-...aarch64.whl
wheels/apache_tvm_ffi-0.1.9-...aarch64.whl
```

El build debe ejecutarse con `--network none`. La imagen no autoriza inferencia;
el preflight D114.1 es obligatorio antes de crear cualquier autorización GPU.
