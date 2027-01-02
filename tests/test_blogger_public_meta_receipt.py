from pathlib import Path
import ast
import pytest
from automation_hub.blogger_search_description import public_search_description_receipt as receipt

EXPECTED = "A useful reader summary & its exact title."
EDITOR = "https://www.blogger.com/blog/post/edit/123/456"

@pytest.mark.parametrize("markup,status",[
    ('<head><meta name="description" content="A useful reader summary &amp; its exact title."></head>',"verified_public_head"),
    ('<head><meta property="og:description" content="Fallback only"></head>',"missing_public_description"),
    ('<head><meta name="description" content=""></head>',"empty_public_description"),
    ('<head><meta name="description" content="Another article"></head>',"public_description_mismatch"),
    ('<head><meta name="description" content="one"><meta name="description" content="two"></head>',"duplicate_public_description"),
    ('<head></head><body><meta name="description" content="A useful reader summary &amp; its exact title."></body>',"missing_public_description"),
    ('<body><meta name="description" content="irrelevant"></body>',"public_head_unverified"),
])
def test_public_head_metadata_receipt(markup,status):
    result=receipt(html_source=markup,http_status=200,page_identity_verified=True,expected=EXPECTED,editor_url=EDITOR)
    assert result["search_description_status"]==status
    assert result["search_description_public_verified"] is (status=="verified_public_head")
    assert result["search_description_ui_required"] is (status!="verified_public_head")
    assert result["search_description"]==EXPECTED and result["search_description_editor_url"]==EDITOR

@pytest.mark.parametrize("http,identity",[(429,True),(404,True),(200,False)])
def test_public_fallback_never_claims_metadata(http,identity):
    result=receipt(html_source='<head><meta name="description" content="x"></head>',http_status=http,page_identity_verified=identity,expected="x")
    assert result["search_description_status"]=="public_head_unverified"
    assert result["search_description_ui_required"]

def test_recovered_post_without_expected_not_marked_exact():
    result=receipt(html_source='<head><meta name="description" content="Old description"></head>',http_status=200,page_identity_verified=True)
    assert result["search_description_status"]=="present_expected_unavailable"
    assert result["search_description_public_verified"] is False

def test_publisher_retains_public_status_and_does_not_send_unsupported_field():
    source=(Path(__file__).resolve().parents[1]/"scripts/publish_blogger_33_now.py").read_text(encoding="utf8")
    tree=ast.parse(source)
    # Ensure public, scheduled and exact-marker recovery paths include receipt.
    assert source.count("public_search_description_receipt(")>=4
    assert '"status": "published" if ok else "verification_failed"' in source
    assert '"seo_readiness_scope": "generated_draft_not_public_metadata"' in source
    payloads=[node for node in ast.walk(tree) if isinstance(node,ast.Dict)
              and any(isinstance(v,ast.Constant) and v.value=="blogger#post" for v in node.values)]
    assert len(payloads)==1
    assert {k.value for k in payloads[0].keys}=={"kind","title","content","labels"}
