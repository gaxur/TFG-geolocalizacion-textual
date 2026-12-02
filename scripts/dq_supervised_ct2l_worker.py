"""Entrada one-shot del recuperador existente; solo se ejecuta tras el gate."""
from dataclasses import replace
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_supervised_ct2l import CONFIG, REGION, check_expected, digest, native_bytes, publish, read, require
from research.dq_pilot_real_adapters_v1 import ResidentCT2LPort


def run(directory, utils_hash, operation_hash, loader="legacy"):
    require(loader in {'legacy', 'direct_mmap'}, 'cargador CT2L no admitido')
    expected = read(directory/'expected.json')
    check_expected(expected)
    require(digest(expected) == operation_hash and read(directory/'armed')['operation_sha256'] == operation_hash
            and not (directory/'result.json').exists(), 'worker CT2L no armado para esta operación')

    def phase(name):
        # Un archivo por transición, con publicación atómica y sin esperar al supervisor.
        try:
            temp = directory/'.phase.tmp'
            marker = dict(phase=name, monotonic_ns=time.monotonic_ns(),
                          worker_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
            torch = sys.modules.get('torch')
            if torch is not None and torch.cuda.is_initialized():
                marker['cuda_allocator'] = dict(allocated_bytes=torch.cuda.memory_allocated(),
                                                reserved_bytes=torch.cuda.memory_reserved())
            payload = native_bytes(marker)
            temp.write_bytes(payload)
            temp.replace(directory/'phase.json')
            with (directory/'phases.jsonl').open('ab') as trace:
                trace.write(payload)
        except (OSError, RuntimeError, AttributeError):
            pass

    phase('import_runtime')
    from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever, load_runtime_config

    phase('load_runtime_config')
    model, galleries = load_runtime_config(CONFIG, project_root=Path('/workspace/resources'),
        cvg_utils_sha256=utils_hash, clip_weights_path=Path('/models/ViT-L-14-336px.pt'))
    if loader != "legacy":
        model = replace(model, loader=loader)
    runtime = CrossText2LocRetriever.load(model_config=model,
        gallery_configs=[g for g in galleries if g.gallery_id == 'madrid-50m'], region_config=REGION, phase=phase)
    try:
        phase('text_inference_and_ranking')
        inp = expected['input']
        ranking = ResidentCT2LPort(runtime).retrieve(stage=expected['stage'], query_id=inp['query_id'], text=inp['text'])
    finally:
        phase('close_runtime')
        runtime.close()
    phase('publish_ranking')
    publish(directory/'result.json', native_bytes(dict(operation_sha256=operation_hash, ranking=ranking)))


if __name__ == '__main__':
    run(Path('/run-output'), *sys.argv[1:])
