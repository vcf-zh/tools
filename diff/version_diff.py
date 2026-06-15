import json
import sys
from pathlib import Path


def load_json_file(path: str) -> dict:
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def compute_delta(old_en: dict, new_en: dict) -> dict:
    """Return strings that are new or changed in new_en compared to old_en."""
    delta = {}
    for key, value in new_en.items():
        if key.startswith('_'):
            continue
        if key not in old_en or old_en[key] != value:
            delta[key] = value
    return delta


def main():
    if len(sys.argv) != 4:
        print("Usage: version_diff.py <old_en_US.json> <new_en_US.json> <output_delta.json>")
        sys.exit(1)
    old = load_json_file(sys.argv[1])
    new = load_json_file(sys.argv[2])
    delta = compute_delta(old, new)
    with open(sys.argv[3], 'w', encoding='utf-8') as f:
        json.dump(delta, f, ensure_ascii=False, indent=2)
    print(f"Delta: {len(delta)} strings (new/changed)")


if __name__ == '__main__':
    main()
