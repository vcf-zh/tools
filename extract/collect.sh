#!/bin/bash
# collect.sh - 从 vCenter Server Appliance 提取 UI 字符串
# 用法：./extract/collect.sh <vcenter_host> <ssh_user> <product> <vcf_version>
# 示例：./extract/collect.sh vcenter.lab.local root vsphere 9.0

set -euo pipefail

VCENTER_HOST="${1:?需要 vCenter 主机名或 IP}"
SSH_USER="${2:?需要 SSH 用户名（通常为 root）}"
PRODUCT="${3:?需要产品名（vsphere/vsan/nsx/operations）}"
VCF_VERSION="${4:?需要 VCF 版本（如 9.0）}"

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
OUTPUT_FILE="${PRODUCT}_${VCF_VERSION}_$(date +%Y%m%d).json"

echo "[collect] 连接 ${VCENTER_HOST}，提取 ${PRODUCT} ${VCF_VERSION} 字符串..."

# 在 vCenter 上执行：查找资源目录（仅探测，不影响主提取）
ssh "${SSH_USER}@${VCENTER_HOST}" bash << 'REMOTE_PROBE'
echo "[remote] 探测 vSphere UI 资源目录..."
for dir in \
  "/usr/lib/vmware-vsphere-ui/server/resources" \
  "/usr/lib/vmware/vsphere-ui/server/resources" \
  "/usr/lib/vmware-sso/resources"; do
  if [ -d "$dir" ]; then
    echo "[remote] 找到：$dir"
  fi
done
REMOTE_PROBE

# 在 vCenter 上提取所有英文字符串并输出到 stdout
ssh "${SSH_USER}@${VCENTER_HOST}" python3 << REMOTE_PYTHON
import json, glob, os, sys

# 搜索路径（覆盖 vSphere/vSAN/NSX/Operations）
SEARCH_PATTERNS = [
    "/usr/lib/vmware-vsphere-ui/**/*.json",
    "/usr/lib/vmware-vsan-ui/**/*.json",
    "/usr/lib/vmware-nsxmgr/**/*.json",
    "/usr/lib/vmware-vsphere-client/**/*.json",
]

combined = {}
for pattern in SEARCH_PATTERNS:
    for filepath in glob.glob(pattern, recursive=True):
        basename = os.path.basename(filepath).lower()
        # 只处理看起来像 i18n 文件的 JSON
        if any(x in basename for x in ['en', 'i18n', 'message', 'string', 'l10n']):
            try:
                with open(filepath, encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    # 过滤：只保留 string 类型的值
                    str_entries = {k: v for k, v in data.items() if isinstance(v, str)}
                    combined.update(str_entries)
            except Exception:
                pass

# 输出到 stdout（由 ssh 重定向到本地文件）
print(json.dumps(combined, ensure_ascii=False))
REMOTE_PYTHON
> /tmp/vcf_raw_strings_$$.json

# 验证提取结果
STRING_COUNT=$(python3 -c "import json; d=json.load(open('/tmp/vcf_raw_strings_$$.json')); print(len(d))" 2>/dev/null || echo "0")

if [ "$STRING_COUNT" -lt 10 ]; then
  echo "[collect] ⚠ 提取到的字符串数量过少（${STRING_COUNT}），可能路径不匹配，请检查 vCenter 版本"
  echo "[collect] 尝试列出 vCenter 上的可用路径..."
  ssh "${SSH_USER}@${VCENTER_HOST}" "find /usr/lib/vmware* -name '*.json' 2>/dev/null | head -20" || true
  rm -f /tmp/vcf_raw_strings_$$.json
  exit 1
fi

# 添加 _meta 字段，写入最终输出文件
python3 - << PYMERGE
import json

with open('/tmp/vcf_raw_strings_$$.json', encoding='utf-8') as f:
    strings = json.load(f)

output = {
    "_meta": {
        "vcf_version": "${VCF_VERSION}",
        "product": "${PRODUCT}",
        "extracted_at": "${TIMESTAMP}",
        "source_host": "${VCENTER_HOST}",
        "string_count": len(strings)
    }
}
output.update(strings)

with open('${OUTPUT_FILE}', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"[collect] ✓ 提取完成：{len(strings)} 条字符串 → ${OUTPUT_FILE}")
PYMERGE

rm -f /tmp/vcf_raw_strings_$$.json

echo ""
echo "[collect] 下一步：将 ${OUTPUT_FILE} 提交 PR 到 vcf-zh/strings 的 submissions/ 目录"
echo "[collect] 参考：https://github.com/vcf-zh/strings/blob/main/SUBMISSION_GUIDE.md"
