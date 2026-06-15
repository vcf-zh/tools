from translate.merge_results import merge, enforce_terminology

TERMS = {
    "vMotion": {"zh": "vMotion", "keep_original": True},
    "Snapshot": {"zh": "快照", "keep_original": False},
}

def test_claude_preferred_over_tongyi():
    claude = {"key1": "Claude译文", "key2": "共同"}
    tongyi = {"key1": "通义译文", "key2": "共同"}
    result = merge(claude, tongyi, TERMS)
    assert result["key1"] == "Claude译文"

def test_tongyi_fills_missing_claude():
    claude = {"key1": "Claude译文"}
    tongyi = {"key1": "通义", "key2": "通义补充"}
    result = merge(claude, tongyi, TERMS)
    assert result["key2"] == "通义补充"

def test_enforce_terminology_keeps_original():
    text = "迁移虚拟机使用 vMotion 功能"
    result = enforce_terminology(text, TERMS)
    assert "vMotion" in result

def test_merge_excludes_none_values():
    claude = {"key1": None}
    tongyi = {"key1": "通义值"}
    result = merge(claude, tongyi, TERMS)
    assert result["key1"] == "通义值"
