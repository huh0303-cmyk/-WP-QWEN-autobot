from automation_hub.blogspot_format import choose_related


def _posts(n):
    return [{"title": ("Seoul subway pass guide %d" % i) if i % 9 == 0 else ("Bank fee note %d" % i), "url": "u%d" % i} for i in range(n)]


def test_topic_links_first_and_one_older_post():
    picks = choose_related(_posts(40), "Seoul subway night guide", seed="s")
    assert len(picks) == 3
    assert "subway" in picks[0]["title"].lower()
    newest5 = {p["url"] for p in _posts(40)[:5]}
    assert picks[-1]["url"] not in newest5


def test_small_blog_and_no_self_link():
    picks = choose_related([{"title": "A", "url": "a"}, {"title": "B", "url": "b"}], "A")
    assert [p["url"] for p in picks] == ["b"]
    assert choose_related([], "x") == []
