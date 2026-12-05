from pathlib import Path
import sys
from types import SimpleNamespace
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import meta_12_publisher as publisher


def test_two_concurrent_push_races_do_not_lose_receipt(monkeypatch):
    pushes=[];calls=[]
    def run(args,**kwargs):
        calls.append(args)
        if args[:3]==['git','diff','--cached']:return SimpleNamespace(returncode=1)
        if args[:2]==['git','push']:
            pushes.append(args);return SimpleNamespace(returncode=0 if len(pushes)==3 else 1,stderr='rejected non-fast-forward')
        return SimpleNamespace(returncode=0,stderr='')
    monkeypatch.setattr(publisher.subprocess,'run',run)
    monkeypatch.setattr(publisher.time,'sleep',lambda _:None)
    publisher.commit(['data/fixture.json'],'fixture')
    assert len(pushes)==3
    assert calls.count(['git','rebase','origin/main'])==2
    assert not any('--force' in c for c in calls)


def test_real_receipt_conflict_stops_without_force_push(monkeypatch):
    calls=[]
    def run(args,**kwargs):
        calls.append(args)
        if args[:3]==['git','diff','--cached']:return SimpleNamespace(returncode=1)
        code=1 if args[:2]==['git','push'] or args==['git','rebase','origin/main'] else 0
        return SimpleNamespace(returncode=code,stderr='conflict')
    monkeypatch.setattr(publisher.subprocess,'run',run)
    monkeypatch.setattr(publisher.time,'sleep',lambda _:None)
    with pytest.raises(RuntimeError,match='rebase conflict'):
        publisher.commit(['data/fixture.json'],'fixture')
    assert ['git','rebase','--abort'] in calls
    assert sum(c[:2]==['git','push'] for c in calls)==1
