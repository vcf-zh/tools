def merge(gemini_result: dict, minimax_result: dict, terms: dict) -> dict:
    """Gemini 优先，MiniMax 补充缺失项。"""
    merged = {}
    all_keys = set(gemini_result.keys()) | set(minimax_result.keys())

    for key in all_keys:
        gemini_val = gemini_result.get(key)
        minimax_val = minimax_result.get(key)

        if gemini_val is not None:
            merged[key] = gemini_val
        elif minimax_val is not None:
            merged[key] = minimax_val
        else:
            merged[key] = key

    return merged
