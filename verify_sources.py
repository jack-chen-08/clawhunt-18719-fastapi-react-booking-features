#!/usr/bin/env python3
"""源清单逐字节校验（赢家包基线）。

- 读交付包根下的 source-manifest.json，逐文件核 relpath / bytes / sha256；
- 任何缺失、多出、大小或哈希不符 → 打印差异并 exit 1；全对 → 汇总后 exit 0；
- `python3 verify_sources.py --write` 重新生成 source-manifest.json（含自身与 scripts/）。

清单口径：排除 source-manifest.json 自身、verification-artifacts/ 目录、
__pycache__ / .pytest_cache / *.pyc（构建产物）。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent            # 交付包根
MANIFEST = PKG / "source-manifest.json"
EXCLUDE_DIRS = {"verification-artifacts", "__pycache__", ".pytest_cache"}
EXCLUDE_FILES = {"source-manifest.json"}
EXCLUDE_SUFFIX = {".pyc", ".pyo"}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    """遍历交付包，返回按 relpath 排序的 (relpath, path) 列表。"""
    rows = []
    for dirpath, dirnames, filenames in os.walk(PKG):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for fn in sorted(filenames):
            if fn in EXCLUDE_FILES or Path(fn).suffix in EXCLUDE_SUFFIX:
                continue
            p = Path(dirpath) / fn
            rows.append((p.relative_to(PKG).as_posix(), p))
    rows.sort(key=lambda r: r[0])
    return rows


def build_manifest():
    rows = collect()
    files = [{"relpath": rel, "bytes": p.stat().st_size, "sha256": sha256_of(p)}
             for rel, p in rows]
    return {
        "schema": "clawhunt/source-manifest-v1",
        "package": "投标_18719/交付包",
        "generated_by": "python3 verify_sources.py --write",
        "excludes": ["source-manifest.json", "verification-artifacts/",
                     "__pycache__/", ".pytest_cache/", "*.pyc"],
        "fileCount": len(files),
        "totalBytes": sum(f["bytes"] for f in files),
        "files": files,
    }


def write_manifest() -> int:
    data = build_manifest()
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote %s" % MANIFEST)
    print("files=%d totalBytes=%d" % (data["fileCount"], data["totalBytes"]))
    return 0


def verify() -> int:
    if not MANIFEST.is_file():
        print("FAIL 缺少 source-manifest.json")
        return 1
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    listed = {f["relpath"]: f for f in data.get("files", [])}
    actual = dict(collect())

    missing, extra, bad = [], [], []
    for rel, meta in sorted(listed.items()):
        p = PKG / rel
        if not p.is_file():
            missing.append(rel)
            continue
        size = p.stat().st_size
        digest = sha256_of(p)
        if size != meta.get("bytes") or digest != meta.get("sha256"):
            bad.append("%s (bytes %s!=%s or sha256 %s!=%s)"
                       % (rel, size, meta.get("bytes"), digest[:12], str(meta.get("sha256"))[:12]))
    for rel in sorted(actual):
        if rel not in listed:
            extra.append(rel)

    print("manifest files=%d  package files=%d" % (len(listed), len(actual)))
    for rel in missing:
        print("MISSING  %s" % rel)
    for rel in extra:
        print("EXTRA    %s" % rel)
    for rel in bad:
        print("MISMATCH %s" % rel)

    if missing or extra or bad:
        print("VERIFY FAILED: missing=%d extra=%d mismatch=%d"
              % (len(missing), len(extra), len(bad)))
        return 1
    print("VERIFY OK: %d files byte-identical (totalBytes=%d)"
          % (len(listed), data.get("totalBytes", sum(m["bytes"] for m in listed.values()))))
    return 0


def main(argv) -> int:
    if len(argv) > 1 and argv[1] in ("--write", "-w"):
        return write_manifest()
    return verify()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
