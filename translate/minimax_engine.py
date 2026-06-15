import json
import requests

BATCH_SIZE = 40
MODEL = "MiniMax-Text-01"
API_URL = "https://api.minimax.chat/v1/chat/completions"


def _build_system_prompt(terms: dict) -> str:
    keep = [k for k, v in terms.items() if v.get('keep_original') and not k.startswith('_')]
    fixed = {k: v['zh'] for k, v in terms.items()
             if not v.get('keep_original') and not k.startswith('_')}

    return f"""你是 VMware 产品 UI 本地化专家，将英文界面字符串翻译为简体中文。

【不翻译，保持英文原文】
{', '.join(keep)}

【固定译法，必须使用以下中文】
{json.dumps(fixed, ensure_ascii=False, indent=2)}

【翻译规则】
1. UI 标签简洁，中文长度不超过英文 1.5 倍
2. {{placeholder}} 格式的变量保持不变
3. 首字母大写的专有名词若不在词库中，保留英文
4. 输出格式：JSON 对象，key 与输入完全相同，value 为中文译文
5. 不要输出任何解释，只输出 JSON"""


def translate(delta: dict, terms: dict, api_key: str) -> dict:
    system = _build_system_prompt(terms)
    results = {}
    items = list(delta.items())

    for i in range(0, len(items), BATCH_SIZE):
        batch = dict(items[i:i + BATCH_SIZE])
        try:
            resp = requests.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": f"翻译以下字符串：\n{json.dumps(batch, ensure_ascii=False)}"},
                    ],
                    "temperature": 0.1,
                },
                timeout=60,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            translated = json.loads(text)
            results.update(translated)
        except (json.JSONDecodeError, requests.RequestException, KeyError) as e:
            print(f"MiniMax batch {i//BATCH_SIZE + 1} failed: {e}")

    return results
