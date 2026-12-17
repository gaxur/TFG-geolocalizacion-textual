import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_builds_separate_offline_review_forms(tmp_path, archivo_dq):
 RUN=archivo_dq("dq-pilot25-qwen-translation-validation-v1")
 out=tmp_path/'ui';subprocess.run([sys.executable,str(ROOT/'fases/05_experimentos/DialogueVPR/scripts/build_dq_pilot27_translation_review_ui.py'),'--run-root',str(RUN),'--output-root',str(out)],cwd=ROOT,check=True);user=(out/'user-review.html').read_text();ind=(out/'independent-review.html').read_text();assert 'connect-src &#x27;none&#x27;' not in user;assert "connect-src 'none'" in user;assert 'T01' in user and 'R01' not in user;assert 'R01' in ind and 'user_and_tfg_author' not in ind;assert 'automatic_approval' in ind and 'translation_promoted' in ind
