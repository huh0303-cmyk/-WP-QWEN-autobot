from scripts.pinokio_course_tts import speech_matches


def test_script_variants_and_punctuation_preserve_spoken_phrase():
    assert speech_matches('很高兴认识你。', '很高興認識你')
    assert speech_matches('はじめまして', '始めまして。')
    assert speech_matches('よろしくお願いします', '宜しくお願いします。')
    assert speech_matches('I am Chris.', 'I am Chris')


def test_changed_words_never_pass_by_fuzzy_similarity():
    assert not speech_matches('很高兴认识你。', '很高興認識她')
    assert not speech_matches('Nice to meet you.', 'Nice to meet her.')
    assert not speech_matches('안녕하세요.', '안녕히 가세요.')
