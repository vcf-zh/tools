import json
import dashscope
from dashscope import Generation

BATCH_SIZE = 40
MODEL = "qwen-max"


def _build_system_prompt(terms: dict) -> str:
    keep = [k for k, v in terms.items() if v.get('keep_original') and not k.startswith('_')]
    fixed = {k: v['zh'] for k, v in terms.items()
             if not v.get('keep_original') and not k.startswith('_')}

    return f"""你是 VMware 产品 UI 本地化专家，将英文界面字符串翻译为简体中文。

【不翻译，保持英文原文】
{', '.join(keep)}

【固定译法】
{json.dumps(fixed, ensure_ascii=False, indent=2)}

【规则】
1. UI 标签简洁，{{placeholder}} 变量不翻译
2. 只输出 JSON 对象，不要任何解释"""


def translate(delta: dict, terms: dict, api_key: str) -> dict:
    dashscope.api_key = api_key
    system = _build_system_prompt(terms)
    results = {}
    items = list(delta.items())

    for i in range(0, len(items), BATCH_SIZE):
        batch = dict(items[i:i + BATCH_SIZE])
        try:
            response = Generation.call(
                model=MODEL,
                messages=[
                    {'role': 'system', 'content': system},
                    {'role': 'user',
                     'content': f"翻译以下字符串：\n{json.dumps(batch, ensure_ascii=False)}"}
                ],
                result_format='message'
            )
            if response.status_code == 200:
                text = response.output.choices[0].message.content.strip()
                if text.startswith("```"):
                    text = text.split("```")[1]
                    if text.startswith("json"):
                        text = text[4:]
                translated = json.loads(text)
                results.update(translated)
        except (json.JSONDecodeError, Exception) as e:
            print(f"Tongyi batch {i//BATCH_SIZE + 1} failed: {e}")

    return results
