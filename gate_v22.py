# -*- coding: utf-8 -*-
"""oceanverify 公开层门禁（脚本判定，exit 0=PASS，2=BLOCKED）
不手写 PASS。任一红线命中即 BLOCKED。
扫描范围分三个集合：
  content_files()          公开内容文件（不含门禁源码、不含共享语料）
  all_public_text_files()  全部公开文本文件（含门禁源码与共享语料）
  scan_texts               全量集去掉共享语料，G4/G17 使用
G1/G4/G17 覆盖门禁自身源码，门禁不得把自身从保密检查中豁免；
共享语料是有意包含正样本的固定语料，只受 G1 禁字检查，并由摘要锚锁定。
检查：
  G1 禁字
  G2 公开禁用词（含流程/状态/门禁细节类）
  G3 内部开发状态词
  G4 通用风险形式（数值加单位、百分比、角度、长浮点、配比/控制律/标定值声明、具名参数赋值）
  G5 登记号/证书号（无白名单即 FAIL）
  G6 四大工程入口在 projects.json 中齐全且为实测可达 URL
  G7 状态定义含脚本判定与 PASS 范围标签
  G8 三大核心技术只以定性名称出现
  G21 跨仓规则契约（类别覆盖、边界覆盖、口径一致、摘要锚、语料锚）
说明：项目专有数值指纹与物理实现特征串属私有规则库，公开源码不登记，
也不以编码、拆分字符串等隐藏形式留存。
"""
import os
import re
import sys
import json
import hashlib

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)))
TEXT_EXT = (".html", ".md", ".json", ".txt")
BAN = chr(0x6B7B)

# 共享语料目录（跨仓一致）。语料内含正样本，故不参与内容扫描，只受禁字检查与摘要锚约束。
FIXTURE_DIR = "tests/contract-fixtures"
CORPUS_FILES = ("positive.json", "negative.json", "exclusions.json",
                "boundary.json", "coverage.json", "expected-results.json")

# 词表用拼接构造，避免门禁脚本自身把禁词字面带进公开仓库
WORKFLOW = [
    "统帅" + "部", "总指挥" + "部", "待回" + "填", "待下" + "发", "申请" + "中", "版式" + "稿",
    "内部封" + "存", "内部留" + "存", "撤回公" + "开", "一并挂" + "出", "上线流" + "程",
    "脱敏审" + "查", "审核证" + "明", "权利方审" + "核", "门禁通" + "过", "exit 0",
    "BLOCKED（退出" + "码", "内部审" + "批", "内部工作" + "流",
]
INTERNAL_STATUS = [
    "IN_PROGRESS", "PLANNED", "IN_REVIEW", "DRAFT", "待办", "开发中", "待审核",
]
# G4 只检测「风险形式」，不登记任何项目专有数值。
# 项目专有指纹属于私有规则库，永不进入公开源码（也不以编码、拆分字符串等隐藏形式留存）。
# 每条规则带契约类别号，供共享语料做行为覆盖核对。
_LONG_DECIMAL_PATTERN = r"\b[0-9]+\.[0-9]{3,}\b"
_RISK_RULES = [
    ("RC-01", r"\b[0-9]+(?:\.[0-9]+)?\s*(?:MPa|kPa|kN|MW|m/s|kg/m|kg/m3|N|J|W|h)\b"),
    ("RC-02", r"\b\d{1,3}(?:\.\d+)?\s*%"),
    ("RC-03", r"\b\d{1,3}(?:\.\d+)?\s*[°度]"),
    ("RC-04", _LONG_DECIMAL_PATTERN),
    ("RC-05", r"配比\s*[:：=]"),
    ("RC-06", r"控制律\s*[:：=]"),
    ("RC-07", r"标定值\s*[:：=]"),
    ("RC-08", r"\b(?:GM|K)\s*=\s*[-\d]"),
]
L3_PARAM = [pat for _, pat in _RISK_RULES]

# 样式与脚本上下文排除：命中落在 CSS 声明、渐变、循环变量内时不算技术参数
_STYLE_CTX = re.compile(
    r"(?:width|height|margin|padding|left|top|right|bottom|opacity|border-radius|"
    r"linear-gradient|radial-gradient|rgba?\s*\(|font-size|line-height|max-width|"
    r"min-width|flex|grid|transform|translate|calc)\s*[:(][^;{}]{0,80}$",
    re.I,
)
_SCRIPT_CTX = re.compile(
    r"(?:for\s*\(\s*(?:var|let|const)?\s*\w+\s*=\s*|"
    r"\b(?:var|let|const)\s+\w+\s*=\s*|"
    r"\w+\s*=\s*\w+\.\w+\s*[\+\-\*/]?)",
    re.I,
)
_NAMED_ASSIGN = re.compile(r"\b(?:GM|K)\s*=\s*[-\d]", re.I)
# 具名参数赋值规则须大小写敏感，否则 JS 的 k=0 会被误判为技术参数
_CASE_SENSITIVE = {r"\b(?:GM|K)\s*=\s*[-\d]"}
# 自检样本行标记：带此标记的行在自扫描时跳过（契约 self_check.scanner_not_exempt_scope）
_SELFTEST_MARK = "SELFTEST-SAMPLE"

# 跨仓规则契约实现声明（对应 standards/public-risk-rule-contract.json）。
# G21 校验：契约声明的类别与边界必须全部在此实现，且口径一致。
# 此处只登记「实现了哪些类别」，不登记任何专有数值。
_CONTRACT_RC = {
    "RC-01": "quantity-with-unit",
    "RC-02": "percentage",
    "RC-03": "angle",
    "RC-04": "long-decimal",
    "RC-05": "declared-ratio",
    "RC-06": "declared-control-law",
    "RC-07": "declared-calibration",
    "RC-08": "named-parameter-assignment",
}
_CONTRACT_EX = {
    "EX-01": "style-context",
    "EX-02": "script-context",
    "EX-03": "doi-identifier-context",
}
# EX-03：形如 10.<registrant>/<suffix> 的完整 DOI 标识符是公开标识符，
# 不是标定值。只有完整形式豁免，裸长小数仍被检出。规则以语义语境判定，
# 源码中不出现拆分、编码或转义的字面量构造。
_DOI_CTX = re.compile(r"10\.\d{4,9}/\S+")  # G18-RULE-DEF
# 长小数位数口径（契约 RC-04 的 min_fraction_digits）
_LONG_DECIMAL_DIGITS = 3
# G18 实现的隐藏构造形式（契约 self_check.hidden_construction_forms）
_HIDDEN_FORMS = {
    "char-code-construction",
    "string-split-construction",
    "escaped-literal-rule",
}
# 规范化口径（契约 canonicalization）；实现与声明必须逐项一致
_CANON_SPEC = {
    "canonicalization_id": "OV-CANONICAL-JSON-1",
    "input_encoding": "utf-8",
    "byte_order_mark": "rejected",
    "duplicate_keys": "rejected",
    "key_order": "object keys sorted by Unicode code point",
    "string_escaping": "json.dumps default escaping with ensure_ascii=false",
    "number_types": "integers, strings, booleans, arrays and objects only; no floating point value is allowed",
    "unicode_normalization": "none; the input must already be in NFC",
    "serialization": "json.dumps with sort_keys=true, separators=(',',':'), ensure_ascii=false",
    "excluded_keys": ["canonical_sha256"],
    "digest_algorithm": "sha256",
    "digest_encoding": "lowercase-hex",
}
# 摘要锚：契约与共享语料的期望摘要。改动契约或语料必须同步改此处，
# 因而任何改动都会以门禁源码 diff 的形式出现，无法静默完成。
_CONTRACT_DIGEST_PIN = "6b91a3badd78ff4a387b005f70b204f35b14eb38cae5a7132626497ddc907e11"
_CORPUS_DIGEST_PIN = "338afe7f6d0e2820b545ba9253f8fa7af87cf02f8f774716ca663e26ab6343ba"
# 第十八轮固定锚：校验工具清单、可信基线锁、测试集可信锁、差分载荷。
_TOOL_MANIFEST_DIGEST_PIN = "7bda48ff286c480904681acb31dc10ff4a2746c43b547525ce0e6eca81f852d5"
_BASELINE_LOCK_DIGEST_PIN = "a0f26c69dc723643665c366b40fc28cf7f7c5f999d18f2a4c63a3802fff60d19"
_FIXTURE_LOCK_DIGEST_PIN = "e2cc2f620dddd45cf487bec65a25d81bafb507cdd4c4b5465c5949086bd21126"
_PAYLOAD_DIGEST_PIN = "3dd83c692083f2c2db81c130573b94db25987ab3b76eaa38f29cd5ab1ffb8e71"


def _is_style_or_script(text, pos):
    """判断命中位置是否落在样式或脚本上下文中。"""
    start = max(0, pos - 120)
    window = text[start:pos]
    if _STYLE_CTX.search(window):
        return True
    near = text[max(0, pos - 120):pos + 40]
    named = bool(_NAMED_ASSIGN.search(near))
    if _SCRIPT_CTX.search(window) and not named:
        return True
    lower = text[:pos].lower()
    if lower.rfind("<style") > lower.rfind("</style>") or lower.rfind("<script") > lower.rfind("</script>"):
        return True
    return False


def _is_doi_context(text, pos):
    """判断命中位置是否落在完整 DOI 标识符语境内（契约 EX-03）。

    只有形如 10.<registrant>/<suffix> 的完整标识符才豁免；裸长小数、
    片段或仅为数字的串都不豁免。语境由完整语法判定，不依赖任何拆分、
    编码或转义的字面量形式。
    """
    for match in _DOI_CTX.finditer(text):
        if match.start() <= pos < match.end():
            return True
    return False


def _scan_view(text):
    """自扫描视图：去掉带自检样本标记的行。"""
    if _SELFTEST_MARK not in text:
        return text
    return "\n".join(line for line in text.splitlines() if _SELFTEST_MARK not in line)


def detect_risk_categories(text):
    """返回文本命中的契约类别号列表（共享语料行为覆盖使用）。"""
    view = _scan_view(text)
    hits = set()
    for rc, pat in _RISK_RULES:
        flags = 0 if pat in _CASE_SENSITIVE else re.I
        for m in re.finditer(pat, view, flags):
            if _is_style_or_script(view, m.start()):
                continue
            if rc == "RC-04" and _is_doi_context(view, m.start()):
                continue
            hits.add(rc)
            break
    return sorted(hits)


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key: " + str(k))
        out[k] = v
    return out


def load_json_strict(text):
    """严格 JSON 解析：拒绝 BOM 与重复键（契约 canonicalization）。"""
    if text.startswith("\ufeff"):
        raise ValueError("byte order mark is not allowed")
    return json.loads(text, object_pairs_hook=_no_dup_pairs)


def canonical_digest(obj, excluded_keys=("canonical_sha256",)):
    """契约规范化摘要：排序键、紧凑分隔符、非 ASCII 原样、UTF-8、sha256 小写十六进制。"""
    body = {k: v for k, v in obj.items() if k not in excluded_keys}
    canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def corpus_digest(base):
    """共享语料摘要：路径到文件 sha256 的映射再规范化摘要。"""
    mapping = {}
    for name in CORPUS_FILES:
        rel = FIXTURE_DIR + "/" + name
        path = os.path.join(base, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            return None, rel
        with open(path, "rb") as fh:
            mapping[rel] = hashlib.sha256(fh.read()).hexdigest()
    canon = json.dumps(mapping, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest(), ""


IDENTIFIERS = [
    (r"SZ\d{6,}\.\d+", "数据登记号"),
    (r"\b20\d{10,}\b", "平台证书编号"),
    (r"国作登字-?\d{4}", "作品登记号"),
    (r"LXM-[A-Z]+-\d{10,}", "区块链存证编号"),
]
EXPECTED_IDS = ["BEIDOU7", "SINOSFT", "SINOTIDE", "SINOPORT"]
EXPECTED_URLS = [
    "https://open.sinoshop.org/beidou7-opensource/",
    "https://github.com/SINOSHOP-OPEN/sinosft",
    "https://github.com/SINOSHOP-OPEN/SinoTide",
    "https://github.com/SINOSHOP-OPEN/SinoPORT",
]

results = []
def ck(name, ok, info=""):
    results.append((name, bool(ok), info))


def _walk(include_gate):
    out = []
    for root, dirs, fs in os.walk(BASE):
        dirs[:] = [d for d in dirs
                   if d not in (".git", "__pycache__") and not d.startswith("_backup_")]
        for fn in fs:
            if fn.startswith("交付回执_") or fn.startswith("_online_"):
                continue
            if not include_gate:
                # 内容集：仅公开内容扩展名，排除门禁源码
                if not fn.endswith(TEXT_EXT) or fn.startswith("gate_"):
                    continue
            else:
                # 全量集：公开内容 + 门禁/工具源码（.py）+ CI 配置（.yml/.yaml）
                if not (fn.endswith(TEXT_EXT) or fn.endswith(".py")
                        or fn.endswith(".yml") or fn.endswith(".yaml")):
                    continue
            out.append(os.path.join(root, fn))
    return out


def _is_fixture(rel):
    return rel.startswith(FIXTURE_DIR + "/")


def content_files():
    """公开内容文件（不含门禁源码与共享语料）。G2/G3/G5 等检测器使用。"""
    return [p for p in _walk(include_gate=False)
            if not _is_fixture(os.path.relpath(p, BASE).replace(os.sep, "/"))]


def all_public_text_files():
    """全部公开文本文件（含门禁自身源码与共享语料）。G1 必须覆盖，防止门禁自我豁免。"""
    return _walk(include_gate=True)


def files():
    """向后兼容别名。"""
    return content_files()


def main():
    f = content_files()
    print("SCANNED_FILES=", len(f))
    texts = {}
    for p in f:
        texts[os.path.relpath(p, BASE).replace(os.sep, "/")] = open(p, encoding="utf-8", errors="replace").read()

    # 含门禁自身源码与共享语料的集合
    all_texts = {}
    for p in all_public_text_files():
        all_texts[os.path.relpath(p, BASE).replace(os.sep, "/")] = open(
            p, encoding="utf-8", errors="replace").read()
    print("SCANNED_ALL_TEXT=", len(all_texts))

    # G4/G17 扫描集：全量集去掉共享语料（语料内含正样本）
    scan_texts = {rel: s for rel, s in all_texts.items() if not _is_fixture(rel)}

    # G1 禁字（覆盖门禁源码与共享语料）
    hits = [(rel, "ban") for rel, s in all_texts.items() if BAN in s]
    ck("G1 禁字零命中（含门禁源码与共享语料）", not hits, str(hits[:3]))

    # G2/G3/G4/G5 内容扫描
    for label, words, gate in [("G2 公开禁用词", WORKFLOW, "G2"),
                               ("G3 内部状态词", INTERNAL_STATUS, "G3")]:
        h = []
        for rel, s in texts.items():
            for w in words:
                if w in s:
                    h.append(rel + ":" + w)
        ck(label + " 零命中", not h, ";".join(h[:5]))

    h = []
    for rel, s in scan_texts.items():
        view = _scan_view(s)
        for pat in L3_PARAM:
            flags = 0 if pat in _CASE_SENSITIVE else re.I
            for m in re.finditer(pat, view, flags):
                if _is_style_or_script(view, m.start()):
                    continue
                # EX-03：完整 DOI 标识符是公开标识符，不是标定值。只有 RC-04
                # 长小数可能处于 DOI 语境，语境判定只作用于该规则。
                if pat == _LONG_DECIMAL_PATTERN and _is_doi_context(view, m.start()):
                    continue
                h.append(rel + ":" + m.group())
    ck("G4 通用风险形式零命中（含门禁源码）", not h, ";".join(h[:5]))

    h = []
    for rel, s in texts.items():
        for pat, label in IDENTIFIERS:
            m = re.search(pat, s)
            if m:
                h.append(rel + ":" + label + ":" + m.group())
    ck("G5 登记标识零命中（无白名单不写）", not h, ";".join(h[:5]))

    # G6 registry
    try:
        reg = json.loads(texts["registry/projects.json"])
        ids = [p["id"] for p in reg["projects"]]
        urls = [p["public_entry"] for p in reg["projects"]]
        ck("G6 四大工程登记齐全", all(i in ids for i in EXPECTED_IDS), str(ids))
        ck("G6 入口均为实测可达 URL", all(u in urls for u in EXPECTED_URLS), str(urls))
        ck("G6 状态口径为公开可核验", reg.get("status_policy") == "PUBLIC_VERIFIABLE_ONLY",
           reg.get("status_policy", ""))
        ck("G6 无内部状态字段", not any(k in p for p_ in reg["projects"] for k in ["status", "verification_status"]), "")
    except Exception as e:
        ck("G6 registry 解析", False, str(e))

    # G7 状态定义
    sd = texts.get("standards/status-definitions.md", "")
    ck("G7 状态定义含脚本判定", "脚本" in sd and "不" in sd)
    ck("G7 PASS 范围标签齐全",
       all(x in sd for x in ["CODE_TEST_PASS", "ENGINEERING_REVIEW_PASS"]))

    # G8 三大核心技术只定性提名称
    idx = texts.get("index.html", "")
    ck("G8 四大技术名称出现", all(x in idx for x in ["BEIDOU7", "SINOSFT", "SINOTIDE", "SINOPORT"]))
    ck("G8 无参数化技术描述", not re.search(r"(配比|控制律|标定值)\s*[:：=]", idx))

    # ===== V2.1 专项 =====
    # G9 E4 名实修正 + A/B 双轴
    ck("G9 E4 改为验证声明符合性",
       "<td>E4</td><td>验证声明符合性</td>" in idx)
    ck("G9 A 轴 E1-E5 齐全", all(x in idx for x in ["工程验证成熟度", "E1", "E5"]))
    ck("G9 B 轴 P1-P5 齐全", all(x in idx for x in ["证据可信度", "P1", "P5"]))

    # G10 新 standards 文件齐全且首页有真实链接
    new_docs = ["standards/verification-record-schema.md",
                "standards/hash-provenance.md", "standards/review-roles.md"]
    ck("G10 新标准文件齐全", all(d in texts for d in new_docs), str(new_docs))
    ck("G10 首页含新文件真实链接", all(d in idx for d in new_docs))

    # G11 361/512 口径：361 不得标为实测，512 必须标实测且带 exit 0 事实
    mp = reg.get("measurement_policy", {}) if 'reg' in dir() else {}
    try:
        mp = json.loads(texts["registry/projects.json"]).get("measurement_policy", {})
    except Exception:
        mp = {}
    cnt = mp.get("counts", {})
    ck("G11 512 标为实测", cnt.get("SINOSFT", {}).get("status") == "PUBLIC_MEASURED"
       and cnt.get("SINOSFT", {}).get("measured") == 512)
    ck("G11 361 标为未核实声明", cnt.get("SINOPORT", {}).get("status") == "MANIFEST_UNVERIFIED"
       and cnt.get("SINOPORT", {}).get("manifest_claim") == 361)
    ck("G11 首页 361 明确不计入实测", "361" in idx and "不计入实测" in idx)

    # G12 存证五要素与审查角色
    ck("G12 哈希五要素齐全", all(x in texts.get("standards/hash-provenance.md", "")
                              for x in ["SHA-256", "Git", "时间戳", "数字签名", "独立审查"]))
    ck("G12 审查角色分离", "Independent Reviewer" in texts.get("standards/review-roles.md", ""))
    ck("G12 失败与边界展示原则", "失败" in idx and "边界" in idx)

    # ===== V2.2 专项 =====
    # G13 新增方法层标准文件齐全且首页有真实链接
    v22_docs = [
        "standards/level-gates.md", "standards/status-model.md",
        "standards/traceability.md", "standards/review-standard.md",
        "standards/version-compatibility.md", "standards/automated-acceptance.md",
        "standards/open-architecture.md",
    ]
    ck("G13 V2.2 新标准文件齐全", all(d in texts for d in v22_docs),
       str([d for d in v22_docs if d not in texts]))
    ck("G13 首页含新标准真实链接", all(d in idx for d in v22_docs),
       str([d for d in v22_docs if d not in idx]))

    # G14 两个 JSON Schema 合法且字段正确
    schema_files = ["schemas/run-manifest.schema.json", "schemas/verification.schema.json"]
    schema_ok = True
    for sf in schema_files:
        try:
            obj = json.loads(texts[sf])
            schema_ok = schema_ok and obj.get("type") == "object" and "properties" in obj
        except Exception as e:
            schema_ok = False
    ck("G14 Schema 合法且为 object", schema_ok)
    ck("G14 首页含 Schema 链接", all(sf in idx for sf in schema_files))
    rm = json.loads(texts["schemas/run-manifest.schema.json"])
    ck("G14 run-manifest 统计字段由运行器填",
       all(x in rm["properties"]["test_summary"]["properties"]
           for x in ["scripts_total", "assertions_total", "passed", "failed", "blocked"]))
    ck("G14 verification 五状态字段齐全",
       all(x in json.loads(texts["schemas/verification.schema.json"])["properties"]["five_states"]["properties"]
           for x in ["model_status", "test_status", "evidence_status", "review_status", "deployment_status"]))

    # G15 J02 恒真口径改为未评估/占位，且不得出现裸 True 判定宣称
    ck("G15 J02 标为规则占位", "静水浮力平衡" in idx and "规则占位项（恒真）" in idx)
    ck("G15 J02 标为未评估", "未评估" in idx)
    ck("G15 无恒真验证宣称", "J02 静水浮力平衡验证通过" not in idx)

    # G16 SINOSFT 验证入口改指公开仓库（正文区），与交流栏目分离
    ck("G16 正文 SINOSFT 入口为公开仓库", "github.com/SINOSHOP-OPEN/sinosft" in idx)
    ck("G16 正文无 sinosft-opensource 入口", "sinosft-opensource" not in idx)

    # G17 附件中的实现层参数/内部安排零命中（保密硬红线）
    # 只登记通用风险形式，不登记项目专有的物理量名称、状态变量符号或内部条目编号。
    # 项目专有特征串属私有规则库，永不进入公开源码（也不以编码、拆分字符串等隐藏形式留存）。
    forbidden_patterns = [
        r"\bFE-\d{2}\b",                      # 内部条目编号形式
        r"\b[A-Z]\s*\(\s*t\s*\)",             # 状态变量符号形式
        r"(?:残差|质量|水深|容积|配重|压载)\s*[:：=]\s*[\d.]",  # 物理量赋值形式
        # 内部安排类字面词用拼接构造，避免规则定义自身命中（与 WORKFLOW 词表同理）。
        # 这不是隐藏专有规则：拼接对象是公开层禁用词，不是项目专有数值或实现特征。
        "下一项" + "验证",
    ]
    fh = []
    for rel, s in scan_texts.items():
        view = _scan_view(s)
        for pat in forbidden_patterns:
            for m in re.finditer(pat, view):
                if _is_style_or_script(view, m.start()):
                    continue
                fh.append(rel + ":" + m.group())
    ck("G17 实现层参数/内部安排零命中（含门禁源码）", not fh, ";".join(fh[:5]))
    ck("G17 首页标 V2.x", bool(re.search(r"工程可信验证中心 · V2\.\d+", idx)))

    # G18 门禁源码不得含隐藏构造（防止专有规则以编码/拆分形式留存）
    # 通用正则只能识别风险形式，无法识别转义与拼接后的专有规则；
    # 因此对门禁源码另做构造形式自检。检测对象是「构造手法」，不是任何专有数值。
    # 本检查自身的规则定义行以 _G18_MARK 标记，扫描时跳过，避免自命中。
    _G18_MARK = "G18-RULE-DEF"
    hiding = []
    for rel, s in all_texts.items():
        if not rel.endswith(".py"):
            continue
        # 逐行扫描，跳过本检查自身的规则定义行
        for line in s.splitlines():
            if _G18_MARK in line:
                continue
            if re.search(r"chr\s*\(\s*0x[0-9a-fA-F]+\s*\)", line):  # G18-RULE-DEF
                # 禁字的字符码定义属既有合法用法（避免脚本自身把禁词字面带进公开仓）
                if line.strip().startswith("BAN") and re.fullmatch(
                        r"BAN\s*=\s*chr\s*\(\s*0x6B7B\s*\)", line.strip()):
                    continue
                hiding.append(rel + ":char-code-construction")
                break
        for line in s.splitlines():
            if _G18_MARK in line:
                continue
            if re.search(r'["\']\s*\d+\s*["\']\s*\+\s*\w+\s*\+\s*["\']\s*\d+', line):  # G18-RULE-DEF
                hiding.append(rel + ":string-split-construction")
                break
        for line in s.splitlines():
            if _G18_MARK in line:
                continue
            if re.search(r'\d\\\.\d', line):  # G18-RULE-DEF
                hiding.append(rel + ":escaped-literal-rule")
                break
    ck("G18 门禁源码无隐藏构造", not hiding, ";".join(sorted(set(hiding))[:5]))

    # G19 门禁入口唯一性：当前分支只保留一个正式门禁脚本，防止外部工程师误认入口
    gate_scripts = sorted(rel for rel in all_texts if re.fullmatch(r"gate[_a-zA-Z0-9]*\.py", rel))
    ck("G19 门禁入口唯一", len(gate_scripts) == 1, str(gate_scripts))

    # G20 CI 调用路径与正式入口一致（防止脚本存在但未被 CI 执行）
    wf = all_texts.get(".github/workflows/validate.yml", "")
    called = re.findall(r"python\s+(gate[_a-zA-Z0-9]*\.py)", wf)
    ck("G20 CI 调用正式入口", called == ["gate_v22.py"], str(called))

    # G21 跨仓规则契约：类别覆盖、边界覆盖、口径一致、摘要锚
    # 契约只定义规则类别与排除边界，不含任何专有数值。
    contract_rel = "standards/public-risk-rule-contract.json"
    try:
        contract = load_json_strict(all_texts[contract_rel])
    except Exception as exc:
        contract = None
        ck("G21 规则契约可解析（拒绝重复键与 BOM）", False, str(exc))
    if contract is not None:
        digest = canonical_digest(contract)
        ck("G21 契约自校验摘要一致", digest == contract.get("canonical_sha256"),
           digest[:16] + " != " + str(contract.get("canonical_sha256"))[:16])

        # 门禁实现必须覆盖契约声明的全部规则类别与排除边界（类别覆盖）
        declared_rc = {c["id"] for c in contract.get("rule_categories", [])}
        declared_ex = {e["id"] for e in contract.get("exclusions", [])}
        missing_rc = declared_rc - set(_CONTRACT_RC)
        missing_ex = declared_ex - set(_CONTRACT_EX)
        extra_rc = set(_CONTRACT_RC) - declared_rc
        extra_ex = set(_CONTRACT_EX) - declared_ex
        ck("G21 规则类别全覆盖", not missing_rc and not extra_rc,
           str(sorted(missing_rc | extra_rc)))
        ck("G21 排除边界全覆盖", not missing_ex and not extra_ex,
           str(sorted(missing_ex | extra_ex)))

        # 契约声明的长小数位数要求必须与实现一致（防两仓口径漂移）
        want_digits = None
        for c in contract.get("rule_categories", []):
            if c["id"] == "RC-04":
                want_digits = c.get("min_fraction_digits")
        impl_digits = _LONG_DECIMAL_DIGITS
        ck("G21 长小数位数口径一致", want_digits == impl_digits,
           "contract=%s impl=%s" % (want_digits, impl_digits))

        # 契约声明的大小写敏感要求必须与实现一致
        want_cs = None
        for c in contract.get("rule_categories", []):
            if c["id"] == "RC-08":
                want_cs = c.get("case_sensitive")
        impl_cs = bool(_CASE_SENSITIVE)
        ck("G21 具名参数大小写口径一致", want_cs == impl_cs,
           "contract=%s impl=%s" % (want_cs, impl_cs))

        # 契约声明的隐藏构造形式必须与 G18 实现一致
        want_forms = set(contract.get("self_check", {}).get("hidden_construction_forms", []))
        impl_forms = set(_HIDDEN_FORMS)
        ck("G21 隐藏构造形式口径一致", want_forms == impl_forms,
           str(sorted(want_forms ^ impl_forms)))

        # G22 规范化口径：契约声明与实现逐项一致
        canon_decl = contract.get("canonicalization", {})
        ck("G22 契约规范化口径与实现一致", canon_decl == _CANON_SPEC,
           str([k for k in sorted(set(canon_decl) | set(_CANON_SPEC))
                if canon_decl.get(k) != _CANON_SPEC.get(k)]))

        # G23 契约摘要锚：门禁源码内固定值必须等于契约实际摘要
        ck("G23 契约摘要与门禁固定锚一致", digest == _CONTRACT_DIGEST_PIN,
           digest[:16] + " != " + _CONTRACT_DIGEST_PIN[:16])

        # 语料路径口径
        cov = contract.get("coverage_model", {})
        ck("G23 语料路径口径一致",
           cov.get("corpus_path") == FIXTURE_DIR
           and cov.get("expected_results_path") == FIXTURE_DIR + "/expected-results.json",
           str(cov.get("corpus_path")))

    # G24 共享语料存在且摘要与门禁固定锚一致
    cdigest, missing = corpus_digest(BASE)
    ck("G24 共享语料齐全", cdigest is not None, missing)
    if cdigest is not None:
        ck("G24 语料摘要与门禁固定锚一致", cdigest == _CORPUS_DIGEST_PIN,
           cdigest[:16] + " != " + _CORPUS_DIGEST_PIN[:16])
        ck("G24 契约记录的语料摘要与实算一致",
           contract is not None and contract.get("test_corpus_sha256") == cdigest,
           str(contract.get("test_corpus_sha256"))[:16] if contract else "contract unavailable")


    # 第十八轮：工具完整性、可信基线、测试集锁与差分载荷的固定锚
    for rel, label, pin, excl in (
        ("standards/verification-tool-manifest.json", "校验工具清单",
         _TOOL_MANIFEST_DIGEST_PIN, ("canonical_sha256", "release_commit")),
        ("standards/contract-baseline.lock.json", "可信基线锁",
         _BASELINE_LOCK_DIGEST_PIN, ("canonical_sha256", "release_commit")),
        ("tests/contract-fixtures/fixture_baseline.lock.json", "测试集可信锁",
         _FIXTURE_LOCK_DIGEST_PIN, ("canonical_sha256", "release_commit")),
        ("reports/release/conformance-payload.json", "差分载荷",
         _PAYLOAD_DIGEST_PIN, ("conformance_payload_sha256",)),
    ):
        target = os.path.join(BASE, rel.replace("/", os.sep))
        if not os.path.isfile(target):
            ck(label + "存在", False, rel)
            continue
        try:
            obj = load_json_strict(open(target, encoding="utf-8").read())
            if rel == "standards/verification-tool-manifest.json":
                obj = {k: v for k, v in obj.items()
                       if k not in ("canonical_sha256", "release_commit", "repositories")}
                actual = canonical_digest(obj, ())
            else:
                actual = canonical_digest(obj, excl)
        except Exception as exc:
            ck(label + "可解析", False, str(exc))
            continue
        ck(label + "可解析", True)
        ck(label + "摘要与门禁固定锚一致", actual == pin,
           actual[:16] + " != " + pin[:16])

    passed = sum(1 for _, ok, _ in results if ok)
    print("PASS=%d/%d" % (passed, len(results)))
    for name, ok, info in results:
        if not ok:
            print("  FAIL:", name, info)
    return 0 if passed == len(results) else 2


if __name__ == "__main__":
    sys.exit(main())
