import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=Path('/tmp/opencode/dq-pilot25-qwen-translation-validation-v1')
def test_incomplete_review_templates_cannot_promote_translator():
 command=[sys.executable,str(ROOT/'scripts/validate_dq_pilot26_bilingual_reviews.py'),'--run-root',str(RUN),'--user-supplement',str(RUN/'user-dimensional-review-supplement.template.json'),'--independent-review',str(RUN/'second-independent-review.template.json')]
 result=subprocess.run(command,cwd=ROOT,text=True,capture_output=True);assert result.returncode!=0;assert 'rúbrica incompleta' in result.stderr
