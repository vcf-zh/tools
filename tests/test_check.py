from validate.check import check_completeness, check_placeholders, check_terminology, CheckResult

TERMS = {
    "vMotion": {"zh": "vMotion", "keep_original": True},
}

def test_completeness_finds_missing():
    en = {"key1": "Hello", "key2": "World"}
    zh = {"key1": "你好"}
    issues = check_completeness(zh, en)
    assert any(i.key == "key2" for i in issues)

def test_completeness_passes_when_complete():
    en = {"key1": "Hello"}
    zh = {"key1": "你好"}
    issues = check_completeness(zh, en)
    assert issues == []

def test_placeholder_check_finds_missing():
    en = {"key1": "Hello {name}, you have {count} items"}
    zh = {"key1": "你好，你有 {count} 项"}
    issues = check_placeholders(zh, en)
    assert any("{name}" in i.detail for i in issues)

def test_placeholder_check_passes():
    en = {"key1": "Hello {name}"}
    zh = {"key1": "你好 {name}"}
    issues = check_placeholders(zh, en)
    assert issues == []

def test_terminology_check_flags_missing_brand():
    en = {"key1": "Use vMotion to migrate VMs"}
    zh = {"key1": "使用虚拟迁移功能迁移虚拟机"}
    issues = check_terminology(zh, en, TERMS)
    assert any("vMotion" in i.detail for i in issues)
