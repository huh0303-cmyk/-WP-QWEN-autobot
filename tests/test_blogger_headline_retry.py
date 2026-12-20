import ast
import re as _re
from pathlib import Path

def exercise(source):
    tree = ast.parse(source)
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.For) and isinstance(n.target, ast.Name)
                and n.target.id == "attempt" and any(isinstance(z, ast.Name) and z.id == "gate_exc" for z in ast.walk(n)))
    retry = compile(ast.Module(body=[node], type_ignores=[]), "<blogger-retry-loop>", "exec")

    def run(outputs):
        class RejectedBloggerDraft(RuntimeError):
            def repair_context(self):
                return " exact repair context"
        hints = []
        def generate(site, hint, recent_titles):
            hints.append(hint)
            value = outputs[len(hints) - 1]
            if isinstance(value, Exception):
                raise value
            return (value, "body", [], "", "", 80, [])
        ns = dict(site={"key":"koreamedicaltour1"}, hint="", recent_titles=["duplicate"],
                  existing_items=[], recent_title_keys={"duplicate"}, generate=generate,
                  normalize_title=str.lower, repetition_issues=lambda *args: [], same_topic_issues=lambda *args: [],
                  validate_article_length=lambda _body: None, RejectedBloggerDraft=RejectedBloggerDraft, _re=_re)
        try:
            exec(retry, ns)
        except RuntimeError as error:
            return hints, str(error)
        return hints, ns["title"]

    invalid = RuntimeError("title quality gate: generic headline")
    hints, outcome = run([invalid, "duplicate", invalid, "Concrete result"])
    assert outcome == "Concrete result"
    assert not hints[0]
    assert all("Headline retry " + str(i) in hints[i] for i in range(1,4))
    assert "named document" in hints[1] and "practical consequence" in hints[2] and "reader situation" in hints[3]
    hints, outcome = run(["duplicate"] * 6)
    assert len(hints) == 6 and outcome.startswith("duplicate title gate:")
    hints, outcome = run([RuntimeError("provider quota"), "unused"])
    assert len(hints) == 1 and outcome == "provider quota"
    hints, outcome = run([RuntimeError("ARTICLE_LENGTH_BLOCKED 2300 visible characters"), "Pass"])
    assert "LONGER article" in hints[1] and "Headline retry" not in hints[1]
    print("4 Blogger workflow retry-loop scenarios passed")

def test_blogger_headline_retry():
    exercise((Path(__file__).resolve().parents[1] / "scripts/publish_blogger_33_now.py").read_text(encoding="utf-8"))

if __name__ == "__main__":
    test_blogger_headline_retry()
