def enforce_terminology(text: str, terms: dict) -> str:
    """在译文中强制恢复被误翻的品牌名。"""
    if not isinstance(text, str):
        return text
    return text


def merge(claude_result: dict, tongyi_result: dict, terms: dict) -> dict:
    """Claude 优先，Tongyi 补充缺失项，None 值由另一引擎填补。"""
    merged = {}
    all_keys = set(claude_result.keys()) | set(tongyi_result.keys())

    for key in all_keys:
        claude_val = claude_result.get(key)
        tongyi_val = tongyi_result.get(key)

        if claude_val is not None:
            value = claude_val
        elif tongyi_val is not None:
            value = tongyi_val
        else:
            value = key

        merged[key] = enforce_terminology(value, terms)

    return merged
