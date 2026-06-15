import json
import os
import sys
from pathlib import Path
from github import Github, Auth
from github.GithubException import GithubException
from diff.version_diff import load_json_file, compute_delta
from translate.gemini_engine import translate as gemini_translate
from translate.minimax_engine import translate as minimax_translate
from translate.merge_results import merge
from validate.check import run_all_checks, format_report


STRINGS_REPO = "vcf-zh/strings"
PRODUCTS = ["vsphere", "vsan", "nsx", "operations"]


def find_prev_version(version: str) -> str:
    parts = version.split('.')
    if len(parts) == 2:
        major, minor = int(parts[0]), int(parts[1])
        if minor > 0:
            return f"{major}.{minor - 1}"
    return ""


def get_current_zh(strings_root: Path, version: str, product: str) -> dict:
    zh_path = strings_root / "versions" / version / product / "zh_CN.json"
    return load_json_file(str(zh_path))


def run(
    version: str,
    product: str,
    strings_root: str,
    gemini_api_key: str,
    minimax_api_key: str,
    github_token: str,
    dry_run: bool = False,
) -> None:
    root = Path(strings_root)
    terms_path = root / "terminology" / "vmware_terms.json"
    terms = load_json_file(str(terms_path))

    new_en_path = root / "versions" / version / product / "en_US.json"
    new_en = load_json_file(str(new_en_path))
    if not new_en:
        print(f"⚠ {product} en_US.json 为空，跳过")
        return

    prev_ver = find_prev_version(version)
    if prev_ver:
        old_en_path = root / "versions" / prev_ver / product / "en_US.json"
        old_en = load_json_file(str(old_en_path))
    else:
        old_en = {}

    delta = compute_delta(old_en, new_en)
    print(f"[{product}] 增量字符串：{len(delta)} 条（共 {len(new_en)} 条）")

    if not delta:
        print(f"[{product}] 无变化，跳过翻译")
        return

    print(f"[{product}] 调用 Gemini 翻译...")
    gemini_result = gemini_translate(delta, terms, gemini_api_key)
    print(f"[{product}] 调用 MiniMax 翻译...")
    minimax_result = minimax_translate(delta, terms, minimax_api_key)

    merged_delta = merge(gemini_result, minimax_result, terms)

    # 强制修正：delta 中英文值本身就是品牌词时，译文必须等于英文原文
    keep_terms = {k for k, v in terms.items() if v.get('keep_original') and not k.startswith('_')}
    for key, en_val in delta.items():
        if en_val in keep_terms and key in merged_delta:
            merged_delta[key] = en_val

    old_zh = get_current_zh(root, version, product)
    final_zh = {**old_zh, **merged_delta}

    issues = run_all_checks(final_zh, new_en, terms)
    report = format_report(issues)
    print(report)

    if dry_run:
        print("[dry-run] 跳过 PR 创建")
        output = root / "versions" / version / product / "zh_CN.json"
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(final_zh, f, ensure_ascii=False, indent=2)
        print(f"[dry-run] 结果写入 {output}")
        return

    branch_name = f"translate/{version}/{product}/{len(merged_delta)}-strings"
    zh_path = f"versions/{version}/{product}/zh_CN.json"
    content = json.dumps(final_zh, ensure_ascii=False, indent=2)

    g = Github(auth=Auth.Token(github_token))
    repo = g.get_repo(STRINGS_REPO)
    main_sha = repo.get_branch("main").commit.sha

    try:
        repo.create_git_ref(f"refs/heads/{branch_name}", main_sha)
    except GithubException as e:
        if e.status == 422:  # Reference already exists
            ref = repo.get_git_ref(f"heads/{branch_name}")
            ref.delete()
            repo.create_git_ref(f"refs/heads/{branch_name}", main_sha)
        else:
            raise

    try:
        existing = repo.get_contents(zh_path, ref="main")
        repo.update_file(zh_path, f"translate: {product} {version} ({len(merged_delta)} strings)",
                         content, existing.sha, branch=branch_name)
    except Exception:
        repo.create_file(zh_path, f"translate: {product} {version} ({len(merged_delta)} strings)",
                         content, branch=branch_name)

    pr_body = f"""## AI 翻译：{product} {version}

- 新增/修改字符串：**{len(merged_delta)}** 条
- 翻译引擎：Gemini 2.0 Flash (主) + MiniMax (补充)

### 质量检查报告
```
{report}
```

### 审校要点
- 检查品牌名是否保持英文（vMotion、NSX 等）
- 检查占位符 `{{variable}}` 是否完整保留
- 检查专业术语是否使用词库标准译法

请 Review 后合并。"""

    pr = repo.create_pull(
        title=f"[翻译] {product} {version}：{len(merged_delta)} 条字符串",
        body=pr_body,
        head=branch_name,
        base="main"
    )
    print(f"✓ PR 已创建：{pr.html_url}")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', required=True)
    parser.add_argument('--product', required=True, choices=PRODUCTS)
    parser.add_argument('--strings-root', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    run(
        version=args.version,
        product=args.product,
        strings_root=args.strings_root,
        gemini_api_key=os.environ.get('GEMINI_API_KEY', ''),
        minimax_api_key=os.environ.get('MINIMAX_API_KEY', ''),
        github_token=os.environ.get('GITHUB_TOKEN', ''),
        dry_run=args.dry_run,
    )
