import re
from dataclasses import dataclass


@dataclass
class CheckResult:
    key: str
    check_type: str
    detail: str


def check_completeness(zh_cn: dict, en_us: dict) -> list[CheckResult]:
    issues = []
    for key in en_us:
        if key.startswith('_'):
            continue
        if key not in zh_cn or not zh_cn[key]:
            issues.append(CheckResult(key=key, check_type="missing", detail=f"未翻译：{en_us[key][:60]}"))
    return issues


def check_placeholders(zh_cn: dict, en_us: dict) -> list[CheckResult]:
    placeholder_re = re.compile(r'\{[^}]+\}')
    issues = []
    for key, en_val in en_us.items():
        if key.startswith('_'):
            continue
        en_placeholders = set(placeholder_re.findall(en_val))
        if not en_placeholders or key not in zh_cn:
            continue
        zh_placeholders = set(placeholder_re.findall(zh_cn.get(key, '')))
        missing = en_placeholders - zh_placeholders
        if missing:
            issues.append(CheckResult(
                key=key,
                check_type="placeholder",
                detail=f"占位符丢失 {missing}：EN={en_val[:60]}, ZH={zh_cn[key][:60]}"
            ))
    return issues


def check_terminology(zh_cn: dict, en_us: dict, terms: dict) -> list[CheckResult]:
    keep_terms = {k for k, v in terms.items() if v.get('keep_original') and not k.startswith('_')}
    issues = []
    for key, en_val in en_us.items():
        if key.startswith('_') or key not in zh_cn:
            continue
        zh_val = zh_cn[key]
        for term in keep_terms:
            if term in en_val and term not in zh_val:
                issues.append(CheckResult(
                    key=key,
                    check_type="terminology",
                    detail=f"品牌名 '{term}' 可能被误翻：ZH={zh_val[:80]}"
                ))
    return issues


def run_all_checks(zh_cn: dict, en_us: dict, terms: dict) -> list[CheckResult]:
    return (
        check_completeness(zh_cn, en_us) +
        check_placeholders(zh_cn, en_us) +
        check_terminology(zh_cn, en_us, terms)
    )


def format_report(issues: list[CheckResult]) -> str:
    if not issues:
        return "✓ 所有检查通过"
    lines = [f"发现 {len(issues)} 个问题：\n"]
    for i in issues:
        lines.append(f"[{i.check_type.upper()}] {i.key}: {i.detail}")
    return "\n".join(lines)
