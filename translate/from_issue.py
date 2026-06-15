"""处理来自 GitHub Issue 的字符串，翻译后直接更新 lookup.json。"""
import json
import os
import re
from pathlib import Path
from translate.minimax_engine import translate as minimax_translate
from diff.version_diff import load_json_file

VERSION = '9.1'
LOOKUP_PATH = Path('strings/versions') / VERSION / 'lookup.json'
TERMS_PATH = Path('strings/terminology/vmware_terms.json')


def parse_issue_body(body: str) -> dict:
    """从 Issue body 中提取 JSON 字符串块。"""
    # 尝试直接解析整个 body
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        pass
    # 提取 markdown 代码块中的 JSON
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', body, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    return {}


def main():
    body = os.environ.get('ISSUE_BODY', '')
    minimax_key = os.environ.get('MINIMAX_API_KEY', '')

    raw = parse_issue_body(body)
    if not raw:
        print('Issue body 中未找到有效 JSON，跳过')
        return

    # 只保留纯英文字符串，过滤掉已有翻译的
    existing_lookup = load_json_file(str(LOOKUP_PATH)) if LOOKUP_PATH.exists() else {}
    terms = load_json_file(str(TERMS_PATH))
    keep_original = {k for k, v in terms.items() if v.get('keep_original') and not k.startswith('_')}

    to_translate = {
        k: v for k, v in raw.items()
        if isinstance(v, str)
        and v not in existing_lookup
        and v not in keep_original
        and len(v) >= 2
        and len(v) <= 80
        and not re.search(r'[一-鿿]', v)
    }

    if not to_translate:
        print('无需翻译的新字符串')
        return

    print(f'待翻译：{len(to_translate)} 条')
    result = minimax_translate(to_translate, terms, minimax_key)

    # 强制修正 keep_original 词
    for key, en_val in to_translate.items():
        if en_val in keep_original and key in result:
            result[key] = en_val

    # 更新 lookup.json（以英文原文为 key）
    new_entries = {}
    for en_text, zh_text in result.items():
        if zh_text and zh_text != en_text:
            new_entries[en_text] = zh_text

    existing_lookup.update(new_entries)
    LOOKUP_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOOKUP_PATH.write_text(
        json.dumps(dict(sorted(existing_lookup.items())), ensure_ascii=False, indent=2)
    )
    print(f'✓ lookup.json 已更新，新增 {len(new_entries)} 条，共 {len(existing_lookup)} 条')


if __name__ == '__main__':
    main()
