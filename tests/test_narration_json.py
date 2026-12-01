from unittest.mock import Mock
import pytest
from scripts.narration_json import generate_documentary_json


def test_malformed_json_regenerates_complete_response():
    generator = Mock(side_effect=['{"narration":"bad "quote""}', '```json\n{"narration":"valid story", "title_hint":"verified title"}\n```'])
    result = generate_documentary_json(generator, 'prompt', {'narration': str, 'title_hint': str}, 0.85)
    assert result['narration'] == 'valid story'
    assert generator.call_count == 2


@pytest.mark.parametrize('bad', ['{}', '[]', '{"narration":42}', 'not json'])
def test_incomplete_response_never_proceeds_to_render(bad):
    generator = Mock(return_value=bad)
    with pytest.raises(RuntimeError, match='DOCUMENTARY_JSON_INVALID'):
        generate_documentary_json(generator, 'prompt', {'narration': str, 'title_hint': str}, 0.85)
    assert generator.call_count == 2


def test_metadata_tags_must_be_strings():
    generator = Mock(return_value='{"title":"Title", "description":"Description", "tags":[42]}')
    with pytest.raises(RuntimeError, match='DOCUMENTARY_JSON_INVALID'):
        generate_documentary_json(generator, 'prompt', {'title': str, 'description': str, 'tags': list}, 0.8)
