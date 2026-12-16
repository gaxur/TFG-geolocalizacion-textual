"""Límites de la caché CPU de respuestas liberadas. No se toca la GPU."""
from hashlib import sha256
from pathlib import Path
import json
from types import SimpleNamespace
from threading import Event
from unittest.mock import patch

import pytest

from scripts import development_dq_projection as cache
from scripts.development_dq_shadow import Mismatch


def put(file,record):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(record))
    return sha256(file.read_bytes()).hexdigest()


def model(tmp_path):
    fragment=tmp_path/'source'
    root=tmp_path/'model'
    packet=fragment/'packet'
    root.mkdir()
    aux=put(root/'config.json',{})
    shards=[]
    for n in range(1,5):
        file=root/f'model-{n:05}-of-00004.safetensors'
        file.write_bytes(b'fixture')
        shards.append(dict(filename=file.name,sha256=sha256(b'fixture').hexdigest(),size_bytes=7))
    seal=put(root/'atlas-checkpoint-manifest.json',dict(revision='pinned',shards=shards))
    settings=dict(checkpoint_root=str(root),revision='pinned',checkpoint_manifest_sha256=seal)
    put(packet/'host-target.json',dict(checkpoint=str(root)))
    runtime=put(packet/'runtime.json',dict(model=settings))
    processor=put(packet/'processor.json',dict(revision='pinned',auxiliary_sha256={'config.json':aux},
                                                 checkpoint_manifest_sha256=seal))
    put(fragment/'pending.json',dict(plan=dict(files=dict(processor=processor,runtime=runtime))))
    p=tmp_path/'ledger/source.claim.json'
    put(p,{})
    # El instante de la prueba es posterior al montaje aunque el FS tenga granularidad de ms.
    import os
    cutoff=max(f.stat().st_ctime_ns for f in root.iterdir())+1
    os.utime(p,ns=(cutoff,cutoff))
    return SimpleNamespace(directory=fragment,lease_root=p.parent,
                           expected=dict(model_revision='pinned',configuration_sha256=runtime)),root


@pytest.mark.parametrize('which',['weight','same_size','aux','revision','runtime','processor','manifest','alias','earlier'])
def test_snapshot_identity(tmp_path,which):
    source,root=model(tmp_path)
    assert len(cache.model_identity(source))==64
    weight=root/'model-00003-of-00004.safetensors'
    if which=='weight':weight.write_bytes(b'cambio')
    if which=='same_size':
        weight.write_bytes(b'changed')
        import os
        cutoff=weight.stat().st_ctime_ns-1
        os.utime(source.lease_root/'source.claim.json',ns=(cutoff,cutoff))
    if which=='aux':put(root/'config.json',dict(changed=True))
    if which=='revision':source.expected['model_revision']='not-pinned'
    if which in ('runtime','processor'):put(source.directory/'packet'/(which+'.json'),{})
    if which=='manifest':put(root/'atlas-checkpoint-manifest.json',{})
    if which=='alias':
        weight.unlink()
        weight.symlink_to(root/'model-00001-of-00004.safetensors')
    if which=='earlier':
        import os
        os.utime(source.lease_root/'source.claim.json',ns=(1,1))
    with pytest.raises(Mismatch):cache.model_identity(source)


@pytest.mark.parametrize('existing',['authorization.operator.json','dispatch-intent.json','mount.json',
                                    'execution/private/native-output.json','native.json','claim','execution','release'])
def test_no_projection_after_grant_or_launch(existing,tmp_path):
    packet=tmp_path/'packets'/'abcd'
    packet.mkdir(parents=True)
    lease=SimpleNamespace(root=tmp_path/'ledger',owner=tmp_path/'owner')
    if existing in ('claim','execution','release'):
        put(lease.root/f'abcd.{existing}.json',{})
    elif existing=='native.json':
        put(tmp_path/existing,{})
    else:
        put(packet/existing,{})
    with patch.object(cache,'current_source',return_value=('origin','item','fingerprint')):
        with pytest.raises(Mismatch,match="despachado"):cache.calculate(tmp_path,lease)


def test_cancellation_precedes_cache_read(tmp_path):
    event=Event()
    event.set()
    with patch.object(cache,'calculate') as lookup:
        with pytest.raises(Mismatch):cache.before_grant(tmp_path,None,event)
        lookup.assert_not_called()


def test_cancellation_during_read(tmp_path):
    event=Event()
    def cancel(*args):
        event.set()
        return {'match':True}
    with patch.object(cache,'calculate',side_effect=cancel):
        with pytest.raises(Mismatch):cache.before_grant(tmp_path,None,event)


def test_missing_identity_does_not_authorize_or_issue(tmp_path):
    with patch.object(cache,'calculate',return_value=None):
        assert cache.before_grant(tmp_path,None,Event()) is None
        assert list(tmp_path.iterdir())==[]


def test_match_stops_before_authorization(tmp_path):
    with patch.object(cache,'calculate',return_value={'match':True}):
        with pytest.raises(cache.Projected):cache.before_grant(tmp_path,None,Event())
        assert list(tmp_path.iterdir())==[]


def test_owner_refuses_even_lookups(tmp_path):
    owner=tmp_path/'owner'
    owner.touch()
    with patch.object(cache,'current_source') as read:
        with pytest.raises(Mismatch):cache.calculate(tmp_path,SimpleNamespace(owner=owner))
        read.assert_not_called()
