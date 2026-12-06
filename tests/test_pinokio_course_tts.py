from scripts.pinokio_course_tts import speech_matches
from scripts.pinokio_course_tts import write_receipt
from pathlib import Path
import pytest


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
