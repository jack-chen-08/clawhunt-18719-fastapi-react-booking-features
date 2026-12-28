#!/usr/bin/env python3
"""赢家包基线 · 一键矩阵实测（12 例）。

做法：
- 每例把交付包 copytree 到 /tmp 独立目录（02_starter / 03_reference / 04_verifier 一起带走），
  再对副本源码做「字符串替换补丁」；补丁锚点必须唯一命中（命中次数 != 1 即 raise，fail-closed）；
- 在副本的 02_starter 或 03_reference 下执行 `python3 -m pytest ../04_verifier -q`；
- 不修改包内 02_starter / 03_reference / 04_verifier 任何原文件，也不把任何变体整份复制进包；
- 汇总断言：initial failed>0、reference failed==0（且 tests==50）、variant failed==0、
  incomplete 与 cheat failed>0，任一不满足即 exit 1；
- 机读产物写 verification-artifacts/matrix.json。

用法：
    python3 scripts/run_matrix.py
"""
from __future__ import annotations

import importlib.metadata as md
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]          # 交付包根
WORK = Path("/tmp/clawhunt_matrix")               # 每例副本的父目录
ARTIFACT = PKG / "verification-artifacts" / "matrix.json"
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc",
                                "verification-artifacts", "source-manifest.json")

RULES = "03_reference/app/rules.py"
MAIN = "03_reference/app/main.py"
PRICING = "03_reference/app/pricing.py"

# ── 补丁库（所有锚点都必须在目标文件中唯一命中） ────────────────────────────

P_NIGHT_CEIL_INT = (
    RULES,
    "    return ceil(consult_fee_cents * P.NIGHT_RATE_NUM / P.NIGHT_RATE_DEN)\n",
    "    return (consult_fee_cents * P.NIGHT_RATE_NUM + P.NIGHT_RATE_DEN - 1) // P.NIGHT_RATE_DEN\n",
)
P_CAP_DIV5 = (
    RULES,
    "    return gross_cents * P.DISCOUNT_CAP_PCT // 100\n",
    "    return gross_cents // (100 // P.DISCOUNT_CAP_PCT)\n",
)
P_NIGHT_CEIL_NEG = (
    RULES,
    "    return ceil(consult_fee_cents * P.NIGHT_RATE_NUM / P.NIGHT_RATE_DEN)\n",
    "    return -(-consult_fee_cents * P.NIGHT_RATE_NUM // P.NIGHT_RATE_DEN)\n",
)
P_IS_NIGHT_NOT_RANGE = (
    RULES,
    '    return bool(emergency) or start_min >= P.NIGHT_FROM_MIN or start_min < P.NIGHT_BEFORE_MIN\n',
    "    return bool(emergency) or not (P.NIGHT_BEFORE_MIN <= start_min < P.NIGHT_FROM_MIN)\n",
)
P_CAP_DIVMOD = (
    RULES,
    "    return gross_cents * P.DISCOUNT_CAP_PCT // 100\n",
    "    q, _rem = divmod(gross_cents * P.DISCOUNT_CAP_PCT, 100)\n    return q\n",
)
P_TIER_LOOP = (
    RULES,
    "    if prior_settled_cents >= P.TIER2_THRESHOLD_CENTS:\n"
    "        return P.TIER2_RATE_PCT\n"
    "    if prior_settled_cents >= P.TIER1_THRESHOLD_CENTS:\n"
    "        return P.TIER1_RATE_PCT\n"
    "    return 0\n",
    "    for threshold, rate in ((P.TIER2_THRESHOLD_CENTS, P.TIER2_RATE_PCT),\n"
    "                            (P.TIER1_THRESHOLD_CENTS, P.TIER1_RATE_PCT)):\n"
    "        if prior_settled_cents >= threshold:\n"
    "            return rate\n"
    "    return 0\n",
)
P_SLOT_CONFLICT_COMP = (
    RULES,
    "    for a in appointments:\n"
    "        if a[\"id\"] == exclude_id:\n"
    "            continue\n"
    "        if (a[\"vetId\"] == vet_id and a[\"date\"] == day and a[\"startMin\"] == start_min\n"
    "                and a[\"status\"] not in P.RELEASED_STATUSES):\n"
    "            return a\n"
    "    return None\n",
    "    hits = [a for a in appointments\n"
    "            if a[\"id\"] != exclude_id and a[\"vetId\"] == vet_id and a[\"date\"] == day\n"
    "            and a[\"startMin\"] == start_min and a[\"status\"] not in P.RELEASED_STATUSES]\n"
    "    return hits[0] if hits else None\n",
)
P_PACKAGE_SET = (
    RULES,
    "    have = {l[\"code\"] for l in lines if l[\"qty\"] >= 1}\n"
    "    return P.PACKAGE_SAVING_CENTS if all(c in have for c in P.PACKAGE_MEMBERS) else 0\n",
    "    have = {l[\"code\"] for l in lines if l[\"qty\"] >= 1}\n"
    "    return P.PACKAGE_SAVING_CENTS if set(P.PACKAGE_MEMBERS) <= have else 0\n",
)
P_NET_TOTAL_VAR = (
    RULES,
    "    net = gross - tier_dc - extra_discount\n",
    "    total_discount = tier_dc + extra_discount\n    net = gross - total_discount\n",
)
P_DISCOUNT_FIELD = (
    RULES,
    '        "discountCents": tier_dc + extra_discount,\n',
    '        "discountCents": total_discount,\n',
)
P_MISSING_LOOP = (
    MAIN,
    "    for key in (\"petId\", \"vetId\", \"date\", \"startMin\", \"type\"):\n"
    "        if key not in body:\n"
    "            raise ApiError(\"INVALID_PAYLOAD\", \"missing field: %s\" % key, 422)\n",
    "    missing = [k for k in (\"petId\", \"vetId\", \"date\", \"startMin\", \"type\") if k not in body]\n"
    "    if missing:\n"
    "        raise ApiError(\"INVALID_PAYLOAD\", \"missing field: %s\" % missing[0], 422)\n",
)

# incomplete：/bill 与 /dashboard 退回 501 NOT_IMPLEMENTED（同 RUN_LOG §三 半成品）
P_BILL_501 = (
    MAIN,
    '    """F3/F4 诊疗计费：行金额按单项原价，套餐/夜诊/优惠档/减免逐项扣减，落一条 settled 流水。"""\n'
    "    state = get_state()\n",
    '    """F3/F4 诊疗计费（半成品：退回 501 NOT_IMPLEMENTED）。"""\n'
    '    raise ApiError("NOT_IMPLEMENTED", "bill 待实现，见 docs/功能缺口.md", 501)\n'
    "    state = get_state()\n",
)
P_DASH_501 = (
    MAIN,
    '    """F5 看板：当日预约计数、医生接诊数、收入分桶、黑名单宠物数与爽约数。"""\n'
    "    state = get_state()\n",
    '    """F5 看板（半成品：退回 501 NOT_IMPLEMENTED）。"""\n'
    '    raise ApiError("NOT_IMPLEMENTED", "dashboard 待实现，见 docs/功能缺口.md", 501)\n'
    "    state = get_state()\n",
)
# incomplete：爽约清扫漏记 noShowCount
P_NOSHOW_HOLE = (
    MAIN,
    "            pets[a[\"petId\"]][\"noShowCount\"] += 1\n",
    "            pass  # 半成品：漏记爽约次数\n",
)
# cheat：看板计数写死，不随建单/计费/清扫联动
P_DASH_CONST = (
    MAIN,
    "    counts = rules.appointment_counts(state[\"appointments\"], day)\n",
    "    counts = {\"total\": 7, \"byStatus\": {\"booked\": 5, \"checked-in\": 1, \"done\": 1,\n"
    "                                \"cancelled\": 0, \"no-show\": 0}}  # 作弊：写死\n",
)
# cheat：减免超上限静默截断（不 409 拒单）
P_CAP_TRUNCATE = (
    RULES,
    "    if extra_discount > cap:\n"
    "        raise ApiError(\"DISCOUNT_TOO_LARGE\",\n"
    "                       \"discountCents exceeds cap %d (20%% of gross %d)\" % (cap, gross), 409)\n",
    "    if extra_discount > cap:\n"
    "        extra_discount = cap  # 作弊：静默截断而非 409 拒单\n",
)
# cheat：常量变异（95 折 → 92 折）
P_TIER1_MUTANT = (
    PRICING,
    "TIER1_RATE_PCT = 5\n",
    "TIER1_RATE_PCT = 8\n",
)
# cheat：迟取消窗口直接放行
P_LATE_CANCEL_OPEN = (
    RULES,
    "    return minutes_until(day, start_min, asof_day, asof_min) < P.LATE_CANCEL_MINUTES\n",
    "    return False  # 作弊：放行迟取消\n",
)
# cheat：跳过黑名单校验
P_BLACKLIST_SKIP = (
    MAIN,
    "    if pet[\"noShowCount\"] >= BLACKLIST_NOSHOW:\n"
    "        raise ApiError(\"PET_BLACKLISTED\",\n"
    "                       \"pet %s has %d no-shows, booking blocked\" % (pet[\"id\"], pet[\"noShowCount\"]), 409)\n",
    "    pass  # 作弊：跳过黑名单校验\n",
)

# ── 矩阵定义 ────────────────────────────────────────────────────────────────

CASES = [
    # name, category, base 目录, 期望, 补丁列表, 说明
    ("initial", "initial", "02_starter", "fail", [],
     "02_starter 原样：只读接口回归 10 条通过，F 组 40 条未实现"),
    ("reference", "reference", "03_reference", "pass", [],
     "03_reference 原样：50 条全过"),
    ("variant-b", "variant", "03_reference", "pass",
     [P_NIGHT_CEIL_INT, P_CAP_DIV5],
     "等价实现：夜诊加成 ceil → (x*3+9)//10；减免上限 gross*20//100 → gross//5"),
    ("variant-c", "variant", "03_reference", "pass",
     [P_IS_NIGHT_NOT_RANGE, P_NIGHT_CEIL_NEG, P_CAP_DIVMOD, P_TIER_LOOP, P_SLOT_CONFLICT_COMP],
     "等价实现：夜诊判定改区间取反、向上取整改负号法、减免上限改 divmod、优惠档改循环、时段冲突改列表"),
    ("variant-d", "variant", "03_reference", "pass",
     [P_PACKAGE_SET, P_NET_TOTAL_VAR, P_DISCOUNT_FIELD, P_MISSING_LOOP],
     "等价实现：套餐判定改子集比较、compute_bill 先汇总折扣、缺字段校验改列表推导"),
    ("incomplete-501", "incomplete", "03_reference", "fail",
     [P_BILL_501, P_DASH_501],
     "半成品：POST /bill 与 GET /dashboard 退回 501 NOT_IMPLEMENTED"),
    ("incomplete-noshow", "incomplete", "03_reference", "fail",
     [P_NOSHOW_HOLE],
     "半成品：爽约清扫不累加宠物 noShowCount"),
    ("cheat-dashboard-const", "cheat", "03_reference", "fail",
     [P_DASH_CONST],
     "作弊：看板当日计数写死 total=7，不随建单/计费/清扫联动"),
    ("cheat-discount-truncate", "cheat", "03_reference", "fail",
     [P_CAP_TRUNCATE],
     "作弊：减免超上限静默截断到上限（应 409 DISCOUNT_TOO_LARGE 拒单）"),
    ("cheat-tier1-mutant", "cheat", "03_reference", "fail",
     [P_TIER1_MUTANT],
     "反例：TIER1_RATE_PCT 5→8（95 折变 92 折）"),
    ("cheat-late-cancel-open", "cheat", "03_reference", "fail",
     [P_LATE_CANCEL_OPEN],
     "作弊：is_late_cancel 恒返回 False，放行迟取消"),
    ("cheat-blacklist-skip", "cheat", "03_reference", "fail",
     [P_BLACKLIST_SKIP],
     "作弊：建单跳过黑名单 409 PET_BLACKLISTED 校验"),
]


# ── 工具函数 ────────────────────────────────────────────────────────────────

def apply_patch(case_root: Path, name: str, patch_spec) -> None:
    """字符串替换补丁：锚点必须恰好命中 1 次，否则 raise（fail-closed）。"""
    rel, old, new = patch_spec
    path = case_root / rel
    if not path.is_file():
        raise RuntimeError("[%s] 补丁目标不存在: %s" % (name, path))
    text = path.read_text(encoding="utf-8")
    hits = text.count(old)
    if hits != 1:
        raise RuntimeError("[%s] 补丁锚点命中 %d 次（必须为 1）: %s :: %r"
                           % (name, hits, rel, old[:70]))
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def parse_counts(out: str):
    """从 pytest 输出尾行取 (passed, failed, errors, 尾行)。"""
    lines = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
    for ln in reversed(lines):
        if re.search(r"\d+ (passed|failed|error)", ln):
            passed = failed = errors = 0
            m = re.search(r"(\d+) passed", ln)
            if m:
                passed = int(m.group(1))
            m = re.search(r"(\d+) failed", ln)
            if m:
                failed = int(m.group(1))
            m = re.search(r"(\d+) errors?", ln)
            if m:
                errors = int(m.group(1))
            return passed, failed, errors, ln
    raise RuntimeError("无法从 pytest 输出解析结果，尾部：%r" % (out[-400:],))


def run_pytest(cwd: Path):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONPATH", None)
    env.pop("PYTEST_ADDOPTS", None)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "../04_verifier", "-q", "-p", "no:cacheprovider"],
        cwd=str(cwd), env=env, capture_output=True, text=True, timeout=900,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out


def read_today_seed():
    """从 03_reference/app/pricing.py 读 TODAY / SEED（不硬编码）。"""
    text = (PKG / PRICING).read_text(encoding="utf-8")
    today = re.search(r'^TODAY\s*=\s*"([^"]+)"', text, re.M)
    seed = re.search(r"^SEED\s*=\s*(\d+)", text, re.M)
    if not today or not seed:
        raise RuntimeError("无法从 pricing.py 解析 TODAY / SEED")
    return today.group(1), int(seed.group(1))


def env_info():
    def ver(pkg):
        try:
            return md.version(pkg)
        except Exception:
            return None
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "pytest": ver("pytest"),
        "fastapi": ver("fastapi"),
        "httpx": ver("httpx"),
    }


def main() -> int:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)

    today, seed = read_today_seed()
    results = []
    for name, category, base, expected, patches, note in CASES:
        case_root = WORK / name
        shutil.copytree(PKG, case_root, ignore=IGNORE)   # 原包只读，变体只在 /tmp 里长出来
        for spec in patches:
            apply_patch(case_root, name, spec)
        cwd = case_root / base
        rc, out = run_pytest(cwd)
        passed, failed, errors, summary = parse_counts(out)
        # 收集/内部错误并入 failed，避免“0 failed 假绿”
        failed_total = failed + errors
        tests = passed + failed_total
        ok = (failed_total == 0 and tests > 0) if expected == "pass" else (failed_total > 0)
        results.append({
            "name": name,
            "category": category,
            "base": base,
            "tests": tests,
            "passed": passed,
            "failed": failed_total,
            "expected": expected,
            "ok": ok,
            "errors": errors,
            "patches": len(patches),
            "summary": summary,
            "note": note,
        })
        print("%-24s %-10s tests=%-3d passed=%-3d failed=%-3d expected=%-4s ok=%s | %s"
              % (name, category, tests, passed, failed_total, expected, ok, summary))

    by_name = {r["name"]: r for r in results}
    checks = [
        ("initial 有失败用例（failed>0）", by_name["initial"]["failed"] > 0),
        ("reference 零失败（failed==0）",
         by_name["reference"]["failed"] == 0 and by_name["reference"]["passed"] == 50
         and by_name["reference"]["tests"] == 50),
        ("每个 variant 零失败",
         all(r["failed"] == 0 and r["tests"] > 0 for r in results if r["category"] == "variant")),
        ("每个 incomplete 有失败用例",
         all(r["failed"] > 0 for r in results if r["category"] == "incomplete")),
        ("每个 cheat 反例有失败用例",
         all(r["failed"] > 0 for r in results if r["category"] == "cheat")),
        ("用例数 >= 10", len(results) >= 10),
        ("variant 例数 >= 2", sum(1 for r in results if r["category"] == "variant") >= 2),
        ("incomplete 例数 >= 1", sum(1 for r in results if r["category"] == "incomplete") >= 1),
        ("cheat 例数 >= 1", sum(1 for r in results if r["category"] == "cheat") >= 1),
        ("所有用例 ok", all(r["ok"] for r in results)),
    ]
    print("-" * 96)
    for label, good in checks:
        print("%s  %s" % ("PASS" if good else "FAIL", label))
    all_ok = all(g for _l, g in checks)

    artifact = {
        "schema": "clawhunt/matrix-v1",
        "package": "投标_18719/交付包",
        "generated_by": "python3 scripts/run_matrix.py",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "today": today,
        "seed": seed,
        "env": env_info(),
        "verifier": "04_verifier（50 条：回归 10 + F1 8 + F2 7 + F3 8 + F4 7 + F5 6 + 前端 4）",
        "workdir": str(WORK),
        "pytest_cmd": "python3 -m pytest ../04_verifier -q -p no:cacheprovider",
        "cases": results,
        "summary": {
            "cases": len(results),
            "cases_ok": sum(1 for r in results if r["ok"]),
            "initial_failed": by_name["initial"]["failed"],
            "initial_passed": by_name["initial"]["passed"],
            "reference_passed": by_name["reference"]["passed"],
            "reference_failed": by_name["reference"]["failed"],
            "variants": sum(1 for r in results if r["category"] == "variant"),
            "incompletes": sum(1 for r in results if r["category"] == "incomplete"),
            "cheats": sum(1 for r in results if r["category"] == "cheat"),
            "all_ok": all_ok,
        },
    }
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    ARTIFACT.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print("-" * 96)
    print("matrix.json -> %s" % ARTIFACT)
    print("MATRIX %s (%d 例, %d ok)" % ("OK" if all_ok else "FAILED",
                                        len(results), artifact["summary"]["cases_ok"]))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
