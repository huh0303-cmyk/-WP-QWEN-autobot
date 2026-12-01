import re
from unittest.mock import patch, MagicMock
from scripts.wp_health_audit import inspect, plain


def test_template_leak_regex_compilation_and_matches():
    # Regex from scripts/wp_health_audit.py line 56
    pattern = r"\[Image Prompt:|<3-6 word|as an ai language model"
    rx = re.compile(pattern, re.IGNORECASE)

    # Valid matches
    assert rx.search("Here is the article [Image Prompt: A beautiful scenery in Seoul] followed by text")
    assert rx.search("Include a <3-6 word title> here")
    assert rx.search("As an AI language model, I recommend consulting a doctor.")

    # Clean text should not match
    assert not rx.search("This is a clean blog post about traveling in Korea.")


def test_inspect_with_mocked_posts_returns_valid_status():
    mock_home = MagicMock(status_code=200)
    mock_posts = MagicMock()
    mock_posts.json.return_value = [
        {
            "id": 1,
            "date": "2026-11-30T10:00:00",
            "link": "https://example.com/post-1",
            "title": {"rendered": "First Great Post"},
            "content": {"rendered": "<p>A detailed article about Korea that has more than four hundred and fifty characters in length to ensure it does not get flagged as a short article. " * 5 + "</p>"},
            "featured_media": 101,
        }
    ]

    with patch("scripts.wp_health_audit.fetch") as mock_fetch:
        mock_fetch.side_effect = [mock_home, mock_posts]
        result = inspect({"site": "example.com", "url": "https://example.com"})

        assert result["status"] == "green"
        assert result["posts_checked"] == 1
        assert "error" not in result
        assert result["content_flags"] == 0


def test_inspect_detects_template_leak_as_red_status():
    mock_home = MagicMock(status_code=200)
    mock_posts = MagicMock()
    mock_posts.json.return_value = [
        {
            "id": 2,
            "date": "2026-11-30T10:00:00",
            "link": "https://example.com/post-2",
            "title": {"rendered": "Post With Leak"},
            "content": {"rendered": "<p>[Image Prompt: modern cafe in Seoul] " + "Some article content that is reasonably long. " * 15 + "</p>"},
            "featured_media": 102,
        }
    ]

    with patch("scripts.wp_health_audit.fetch") as mock_fetch:
        mock_fetch.side_effect = [mock_home, mock_posts]
        result = inspect({"site": "example.com", "url": "https://example.com"})

        assert result["status"] == "red"
        assert result["content_flags"] == 1
        assert "error" not in result
