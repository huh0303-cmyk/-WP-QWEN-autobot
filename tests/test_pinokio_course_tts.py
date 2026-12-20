from scripts.pinokio_course_tts import speech_matches
from scripts.pinokio_course_tts import write_receipt
from pathlib import Path
import pytest


def test_secondary_timer_stops_a_cooperative_worker():
    import subprocess,sys
    root=Path(__file__).resolve().parents[1]
    code='from scripts.pinokio_course_tts import start_runtime_deadline; import time; start_runtime_deadline(0.1); time.sleep(20)'
    result=subprocess.run([sys.executable,'-c',code],cwd=root,capture_output=True,text=True,timeout=5)
    assert result.returncode==124
    assert 'runtime budget exhausted' in result.stderr


def test_external_deadline_stops_native_gil_hang_and_descendants(tmp_path):
    import os, subprocess, sys, time
    from scripts.pinokio_course_tts import run_bounded
    pidfile = tmp_path/'pids.txt'
    checkpoint = tmp_path/'checkpoint.json'
    child_code = '''
import ctypes, os, pathlib, subprocess, sys
p=pathlib.Path(sys.argv[1]); checkpoint=pathlib.Path(sys.argv[2])
grandchild=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'])
p.write_text(str(os.getpid())+','+str(grandchild.pid))
checkpoint.write_text('{"saved":true}')
if os.name=='nt': ctypes.PyDLL('kernel32').Sleep(30000)
else: ctypes.PyDLL(None).sleep(30)
'''
    started=time.time()
    result=run_bounded([sys.executable,'-c',child_code,str(pidfile),str(checkpoint)],2)
    assert result==124 and time.time()-started<10
    assert checkpoint.read_text()=='{"saved":true}'
    for pid in map(int,pidfile.read_text().split(',')):
        if os.name=='nt':
            import ctypes
            kernel=ctypes.windll.kernel32
            kernel.OpenProcess.restype=ctypes.c_void_p
            kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
            kernel.CloseHandle.argtypes=[ctypes.c_void_p]
            handle=kernel.OpenProcess(0x00100000,False,pid)
            if handle:
                assert kernel.WaitForSingleObject(handle,0)==0
                kernel.CloseHandle(handle)
        else:
            state=Path('/proc')/str(pid)/'stat'
            if state.exists(): assert state.read_text().split()[2]=='Z'


def test_external_supervisor_preserves_normal_exit_status():
    import sys
    from scripts.pinokio_course_tts import run_bounded
    assert run_bounded([sys.executable,'-c','raise SystemExit(7)'],5)==7


def test_script_variants_and_punctuation_preserve_spoken_phrase():
    assert speech_matches('很高兴认识你。', '很高興認識你')
    assert speech_matches('はじめまして', '始めまして。')
    assert speech_matches('よろしくお願いします', '宜しくお願いします。')
    assert speech_matches('I am Chris.', 'I am Chris')
    assert speech_matches('谢谢你的帮助。', '謝謝你的幫助。')
    assert not speech_matches('谢谢你的帮助。', '謝謝她的幫助。')


def test_changed_words_never_pass_by_fuzzy_similarity():
    assert not speech_matches('很高兴认识你。', '很高興認識她')
    assert not speech_matches('Nice to meet you.', 'Nice to meet her.')
    assert not speech_matches('안녕하세요.', '안녕히 가세요.')


def test_storage_failure_preserves_last_valid_checkpoint(tmp_path, monkeypatch):
    receipt = tmp_path/'receipt.json'
    receipt.write_text('{"prior":true}', encoding='utf-8')
    original = Path.write_text
    def storage_full(path, *args, **kwargs):
        if path.name == 'receipt.json.tmp':
            path.touch()
            raise OSError(28, 'No space left on device')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'write_text', storage_full)
    with pytest.raises(OSError):
        write_receipt(receipt, {'next':True})
    assert receipt.read_text(encoding='utf-8') == '{"prior":true}'
    assert not (tmp_path/'receipt.json.tmp').exists()
