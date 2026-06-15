import json
import sys
from pathlib import Path

MIN_STRINGS = 50
VALID_PRODUCTS = {"vsphere", "vsan", "nsx", "operations"}


class ValidationError(Exception):
    pass


def validate_submission(bundle: dict, expected_version: str, expected_product: str) -> list:
    if not isinstance(bundle, dict):
        raise ValidationError("提交内容必须是 JSON 对象")

    if "_meta" not in bundle:
        raise ValidationError("缺少 _meta 字段，请参阅 SUBMISSION_GUIDE.md")

    meta = bundle["_meta"]
    if meta.get("vcf_version") != expected_version:
        raise ValidationError(f"version 不匹配：期望 {expected_version}，收到 {meta.get('vcf_version')}")

    if meta.get("product") != expected_product:
        raise ValidationError(f"product 不匹配：期望 {expected_product}，收到 {meta.get('product')}")

    if meta.get("product") not in VALID_PRODUCTS:
        raise ValidationError(f"product 无效：{meta.get('product')}，合法值：{VALID_PRODUCTS}")

    strings = {k: v for k, v in bundle.items() if not k.startswith('_')}
    if len(strings) < MIN_STRINGS:
        raise ValidationError(f"字符串数量少于 {MIN_STRINGS}（收到 {len(strings)}），可能是提取不完整")

    return []


def process_submission(submission_path: str, strings_repo_root: str) -> None:
    with open(submission_path, encoding='utf-8') as f:
        bundle = json.load(f)

    meta = bundle.get("_meta", {})
    version = meta.get("vcf_version", "")
    product = meta.get("product", "")

    validate_submission(bundle, expected_version=version, expected_product=product)

    dest = Path(strings_repo_root) / "versions" / version / product / "en_US.json"
    dest.parent.mkdir(parents=True, exist_ok=True)

    strings_only = {k: v for k, v in bundle.items() if not k.startswith('_')}
    with open(dest, 'w', encoding='utf-8') as f:
        json.dump(strings_only, f, ensure_ascii=False, indent=2)

    print(f"✓ 已入库 {len(strings_only)} 条字符串 → {dest}")


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: submit.py <submission.json> <strings_repo_root>")
        sys.exit(1)
    process_submission(sys.argv[1], sys.argv[2])
