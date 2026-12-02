FROM qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1

LABEL org.opencontainers.image.title="D114.1 Qwen3-VL worker with XGrammar" \
      org.opencontainers.image.base.name="qwen3-vl-dialogue-worker:lmfe-0.11.3-tf5.9-v1" \
      es.tfg.d1141.base-image-id="sha256:4ed13751602503ee412fc854e4c33bee0ae172df67690d5420e32650bae2edd2" \
      es.tfg.d1141.dependencies="xgrammar==0.2.1,apache-tvm-ffi==0.1.9" \
      es.tfg.d1141.provenance="offline wheels repacked from local installed CPython 3.12 aarch64 distributions" \
      es.tfg.d1141.xgrammar-bindings-sha256="d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231" \
      es.tfg.d1141.xgrammar-hf-adapter-sha256="f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17"

COPY wheels/ /tmp/d1141-wheels/

RUN cd /tmp/d1141-wheels && \
    sha256sum -c SHA256SUMS && \
    python -m pip install --no-index --no-deps \
      apache_tvm_ffi-0.1.9-cp312-abi3-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl \
      xgrammar-0.2.1-cp312-cp312-manylinux_2_26_aarch64.manylinux_2_28_aarch64.whl && \
    python -m pip check && \
    python -c "import hashlib,importlib.metadata,json,pathlib,xgrammar; root=pathlib.Path(xgrammar.__file__).parent; actual={'xgrammar':importlib.metadata.version('xgrammar'),'apache_tvm_ffi':importlib.metadata.version('apache-tvm-ffi'),'bindings_sha256':hashlib.sha256((root/'libxgrammar_bindings.so').read_bytes()).hexdigest(),'hf_adapter_sha256':hashlib.sha256((root/'contrib/hf.py').read_bytes()).hexdigest()}; expected={'xgrammar':'0.2.1','apache_tvm_ffi':'0.1.9','bindings_sha256':'d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231','hf_adapter_sha256':'f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17'}; assert actual==expected,(actual,expected); print(json.dumps(actual,sort_keys=True))" && \
    rm -rf /tmp/d1141-wheels
