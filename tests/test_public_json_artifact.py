import hashlib,json,os,stat,subprocess
from pathlib import Path
import pytest
from src.tfg_phase0.append_jsonl_checkpoint import CheckpointError,canonical_bytes
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def test_atomic_public_mode_bytes_and_idempotency(tmp_path):
 path=tmp_path/'result.json';old=os.umask(0o077)
 try:finalize_public_json_atomic(output_path=path,document={'á':1})
 finally:os.umask(old)
 expected=canonical_bytes({'á':1})+b'\n';before=(path.read_bytes(),path.stat().st_ino,path.stat().st_mtime_ns);assert before[0]==expected and stat.S_IMODE(path.stat().st_mode)==0o644
 finalize_public_json_atomic(output_path=path,document={'á':1});assert (path.read_bytes(),path.stat().st_ino,path.stat().st_mtime_ns)==before
def test_cross_uid_readability(tmp_path):
 path=tmp_path/'result.json';finalize_public_json_atomic(output_path=path,document={'ok':True});result=subprocess.run(['docker','run','--rm','--network','none','--read-only','--user','65534:65534','-v',f'{path}:/artifact.json:ro','--entrypoint','sh','nginx@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10','-c','cat /artifact.json >/dev/null'],capture_output=True,text=True);assert result.returncode==0
def test_existing_different_or_wrong_mode_fails_closed(tmp_path):
 path=tmp_path/'result.json';finalize_public_json_atomic(output_path=path,document={'a':1});before=path.read_bytes()
 with pytest.raises(CheckpointError):finalize_public_json_atomic(output_path=path,document={'a':2})
 assert path.read_bytes()==before
 os.chmod(path,0o600)
 with pytest.raises(CheckpointError,match='modo'):finalize_public_json_atomic(output_path=path,document={'a':1})
def test_symlink_rejected(tmp_path):
 target=tmp_path/'target';target.write_text('x');link=tmp_path/'result.json';link.symlink_to(target)
 with pytest.raises(CheckpointError):finalize_public_json_atomic(output_path=link,document={'a':1})
