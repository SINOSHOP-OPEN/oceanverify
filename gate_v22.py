# -*- coding: utf-8 -*-
"""oceanverify 公开层门禁（脚本判定，exit 0=PASS，2=BLOCKED）
不手写 PASS。任一红线命中即 BLOCKED。
扫描范围分两个集合：
  content_files()          公开内容文件（不含门禁源码）
  all_public_text_files()  全部公开文本文件（含门禁自身源码）
G1/G4/G17 覆盖第二个集合，门禁不得把自身从保密检查中豁免。
检查：
  G1 禁字
  G2 公开禁用词（含流程/状态/门禁细节类）
  G3 内部开发状态词
  G4 通用风险形式（数值加单位、百分比、角度、长浮点、配比/控制律/标定值声明、具名参数赋值）
  G5 登记号/证书号（无白名单即 FAIL）
  G6 四大工程入口在 projects.json 中齐全且为实测可达 URL
  G7 状态定义含脚本判定与 PASS 范围标签
  G8 三大核心技术只以定性名称出现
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
# 百分比/角度规则带上下文排除：CSS 样式值与 JS 循环变量不是技术参数。
L3_PARAM = [
    r"\b[0-9]+(?:\.[0-9]+)?\s*(?:MPa|kPa|kN|MW|m/s|kg/m|kg/m3|N|J|W|h)\b",
    r"\b\d{1,3}(?:\.\d+)?\s*%",
    r"\b\d{1,3}(?:\.\d+)?\s*[°度]\b",
    r"\b[0-9]+\.[0-9]{3,}\b",               # long float (calibration-like, 3+ decimals)
    r"配比\s*[:：=]", r"控制律\s*[:：=]", r"标定值\s*[:：=]",
    r"\b(?:GM|K)\s*=\s*[-\d]",              # named-parameter assignment form (case-sensitive)
]

# 样式与脚本上下文排除：命中落在 CSS 声明、渐变、循环变量内时不算技术参数
_STYLE_CTX = re.compile(
    r"(?:width|height|margin|padding|left|top|right|bottom|opacity|border-radius|"
    r"linear-gradient|radial-gradient|rgba?\s*\(|font-size|line-height|max-width|"
    r"min-width|flex|grid|transform|translate|calc)\s*[:(][^;{}]{0,80}$",
    re.I,
)
_SCRIPT_CTX = re.compile(
    r"(?:for\s*\(\s*(?:var|let|const)?\s*\w+\s*=|"
    r"\b(?:var|let|const)\s+\w+\s*=\s*[\d\"'\[]|"
    r"\w+\s*=\s*\w+\.\w+\s*[\+\-\*/]?)",
    re.I,
)
# 具名参数赋值规则须大小写敏感，否则 JS 的 k=0 会被误判为技术参数
_CASE_SENSITIVE = {r"\b(?:GM|K)\s*=\s*[-\d]"}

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
}
# 长小数位数口径（契约 RC-04 的 min_fraction_digits）
_LONG_DECIMAL_DIGITS = 3
# G18 实现的隐藏构造形式（契约 self_check.hidden_construction_forms）
_HIDDEN_FORMS = {
    "char-code-construction",
    "string-split-construction",
    "escaped-literal-rule",
}


def _is_style_or_script(text, pos):
    """判断命中位置是否落在样式或脚本上下文中。"""
    start = max(0, pos - 120)
    window = text[start:pos]
    if _STYLE_CTX.search(window):
        return True
    if _SCRIPT_CTX.search(window):
        return True
    lower = text[:pos].lower()
    if lower.rfind("<style") > lower.rfind("</style>") or lower.rfind("<script") > lower.rfind("</script>"):
        return True
    return False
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
            is_gate_src = fn.startswith("gate_") or fn.startswith("tools/")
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


def content_files():
    """公开内容文件（不含门禁源码）。G2/G3 等易自命中的检测器使用。"""
    return _walk(include_gate=False)


def all_public_text_files():
    """全部公开文本文件（含门禁自身源码）。G1/G4/G17 必须覆盖，防止门禁自我豁免。"""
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

    # 含门禁自身源码的集合：G1/G4/G17 必须覆盖，门禁不得自我豁免
    all_texts = {}
    for p in all_public_text_files():
        all_texts[os.path.relpath(p, BASE).replace(os.sep, "/")] = open(
            p, encoding="utf-8", errors="replace").read()
    print("SCANNED_ALL_TEXT=", len(all_texts))

    # G1 禁字（覆盖门禁源码）
    hits = [(rel, "ban") for rel, s in all_texts.items() if BAN in s]
    ck("G1 禁字零命中（含门禁源码）", not hits, str(hits[:3]))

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
    for rel, s in all_texts.items():
        for pat in L3_PARAM:
            flags = 0 if pat in _CASE_SENSITIVE else re.I
            for m in re.finditer(pat, s, flags):
                if _is_style_or_script(s, m.start()):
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
    for rel, s in all_texts.items():
        for pat in forbidden_patterns:
            for m in re.finditer(pat, s):
                if _is_style_or_script(s, m.start()):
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

    # G21 跨仓规则契约：类别与边界一致，且契约副本未被篡改
    # 契约只定义规则类别与排除边界，不含任何专有数值。
    contract_rel = "standards/public-risk-rule-contract.json"
    try:
        contract = json.loads(all_texts[contract_rel])
    except Exception as exc:
        contract = None
        ck("G21 规则契约可解析", False, str(exc))
    if contract is not None:
        body = {k: v for k, v in contract.items() if k != "canonical_sha256"}
        canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        ck("G21 契约自校验摘要一致", digest == contract.get("canonical_sha256"),
           digest[:16] + " != " + str(contract.get("canonical_sha256"))[:16])

        # 门禁实现必须覆盖契约声明的全部规则类别与排除边界
        declared_rc = {c["id"] for c in contract.get("rule_categories", [])}
        declared_ex = {e["id"] for e in contract.get("exclusions", [])}
        missing_rc = declared_rc - set(_CONTRACT_RC)
        missing_ex = declared_ex - set(_CONTRACT_EX)
        ck("G21 规则类别全覆盖", not missing_rc, str(sorted(missing_rc)))
        ck("G21 排除边界全覆盖", not missing_ex, str(sorted(missing_ex)))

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

    passed = sum(1 for _, ok, _ in results if ok)
    print("PASS=%d/%d" % (passed, len(results)))
    for name, ok, info in results:
        if not ok:
            print("  FAIL:", name, info)
    return 0 if passed == len(results) else 2


if __name__ == "__main__":
    sys.exit(main())
