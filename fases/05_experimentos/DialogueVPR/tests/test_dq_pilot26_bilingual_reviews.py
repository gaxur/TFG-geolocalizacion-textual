import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_incomplete_review_templates_cannot_promote_translator(archivo_dq):
 RUN=archivo_dq("dq-pilot25-qwen-translation-validation-v1")
 command=[sys.executable,str(ROOT/'fases/05_experimentos/DialogueVPR/scripts/validate_dq_pilot26_bilingual_reviews.py'),'--run-root',str(RUN),'--user-supplement',str(RUN/'user-dimensional-review-supplement.template.json'),'--independent-review',str(RUN/'second-independent-review.template.json')]
 result=subprocess.run(command,cwd=ROOT,text=True,capture_output=True);assert result.returncode!=0;assert 'rúbrica incompleta' in result.stderr
