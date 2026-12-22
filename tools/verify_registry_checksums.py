# -*- coding: utf-8 -*-
"""OVC-12: keep the checksum list and the layered registry honest.

Round 32 found that the checksum list of the registry carried a digest that
did not agree with the file it named, and that no continuous check existed
that could have told. The list was there, and nothing read it. That is the
root cause, and a list without a reader is not an integrity mechanism.

This tool reads the list and checks every entry against the file on disk.
It also checks the layered index of the observation registry: that every
record the index names exists, that its digest agrees, and that every record
on disk is named by the index. A record that is filed but not indexed is
still readable; a record that is indexed but not on disk is a broken index.

Modes:
  python tools/verify_registry_checksums.py
  python tools/verify_registry_checksums.py --self-test

Status: MATCH / MISMATCH / INDETERMINATE / BLOCKED. Never PASS.
Software and evidence layer only.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SUMS_REL = "registry/SHA256SUMS"
AE_REL = "registry/agent-executions"
INDEX_REL = "registry/agent-executions/index.json"
RELEASES_REL = "registry/agent-executions/releases"

VERDICTS = ("MATCH", "MISMATCH", "INDETERMINATE", "BLOCKED")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except FileNotFoundError:
        return None, "FILE_MISSING"
    except ValueError as exc:
        return None, "JSON_UNREADABLE:%s" % type(exc).__name__


def check_sums() -> dict:
    """Every entry of the checksum list agrees with the file it names."""
    result = {"status": "MATCH", "checked": 0, "findings": [], "entries": 0}
    path = BASE / SUMS_REL
    if not path.is_file():
        result["status"] = "BLOCKED"
        result["findings"].append("CHECKSUM_LIST_MISSING")
        return result
    raw = path.read_bytes().decode("utf-8")
    for number, line in enumerate(raw.splitlines(), 1):
        line = line.rstrip("\r")
        if not line.strip():
            continue
        digest, separator, rel = line.partition("  ")
        rel = rel.strip()
        if not separator or not rel:
            result["findings"].append("MALFORMED_ENTRY:%d" % number)
            result["status"] = "MISMATCH"
            continue
        if len(digest) != 64:
            result["findings"].append("MALFORMED_DIGEST:%d" % number)
            result["status"] = "MISMATCH"
            continue
        target = BASE / rel
        if not target.is_file():
            result["findings"].append("FILE_MISSING:%s" % rel)
            result["status"] = "MISMATCH"
            continue
        result["checked"] += 1
        got = _sha(target)
        if got != digest:
            result["findings"].append("DIGEST_MISMATCH:%s" % rel)
            result["status"] = "MISMATCH"
    result["entries"] = result["checked"]
    return result


def check_layered_index() -> dict:
    """The layered index agrees with the records that are on disk."""
    result = {"status": "MATCH", "checked": 0, "findings": []}
    index_path = BASE / INDEX_REL
    index, reason = _load(index_path)
    if index is None:
        result["status"] = "BLOCKED"
        result["findings"].append("INDEX_MISSING:%s" % reason)
        return result
    indexed = {}
    for entry in index.get("records") or []:
        rel = entry.get("path")
        if not rel:
            result["findings"].append("INDEX_ENTRY_WITHOUT_PATH")
            result["status"] = "MISMATCH"
            continue
        indexed[rel] = entry
    # every release index must agree with the records it names
    releases = BASE / RELEASES_REL
    if releases.is_dir():
        for release_index in sorted(releases.glob("*/index.json")):
            obj, reason = _load(release_index)
            if obj is None:
                result["findings"].append("RELEASE_INDEX_UNREADABLE:%s" %
                                          release_index.name)
                result["status"] = "MISMATCH"
                continue
            for grade in (obj.get("grades") or {}).values():
                for entry in grade.get("records") or []:
                    rel = entry.get("path")
                    if not rel:
                        continue
                    target = BASE / rel
                    if not target.is_file():
                        result["findings"].append("RECORD_MISSING:%s" % rel)
                        result["status"] = "MISMATCH"
                        continue
                    result["checked"] += 1
                    got = _sha(target)
                    if entry.get("sha256") and got != entry["sha256"]:
                        result["findings"].append("RECORD_DIGEST_MISMATCH:%s" % rel)
                        result["status"] = "MISMATCH"
                    if rel not in indexed:
                        result["findings"].append("RECORD_NOT_IN_TOP_INDEX:%s" % rel)
                        result["status"] = "MISMATCH"
    # every record on disk must be named by the top index
    records_dir = BASE / AE_REL / "records"
    if records_dir.is_dir():
        for record in sorted(records_dir.glob("*.json")):
            rel = "registry/agent-executions/records/%s" % record.name
            if rel not in indexed:
                result["findings"].append("RECORD_NOT_INDEXED:%s" % rel)
                result["status"] = "MISMATCH"
    return result


def self_test() -> int:
    """The tool must fail on a broken list and pass on a sound one.

    A checker that cannot fail is not a checker. This runs against a
    temporary tree with one entry whose digest was altered on purpose.
    """
    import shutil
    import tempfile
    global BASE
    original = BASE
    problems = []
    workdir = Path(tempfile.mkdtemp(prefix="registry-checksums-selftest-"))
    try:
        (workdir / "registry/agent-executions/records").mkdir(parents=True)
        (workdir / "registry/agent-executions/releases").mkdir(parents=True)
        target = workdir / "registry/agent-executions/records/a.json"
        target.write_bytes(b"{}\n")
        good = _sha(target)
        (workdir / SUMS_REL).write_bytes(
            ("%s  registry/agent-executions/records/a.json\r\n" % good).encode("utf-8"))
        BASE = workdir
        result = check_sums()
        if result["status"] != "MATCH":
            problems.append("sound list was reported as %s" % result["status"])
        target.write_bytes(b'{"changed":true}\n')
        result = check_sums()
        if result["status"] != "MISMATCH":
            problems.append("altered file was reported as %s" % result["status"])
        # a list entry that names a file that is not there
        target.unlink()
        result = check_sums()
        if result["status"] != "MISMATCH":
            problems.append("missing file was reported as %s" % result["status"])
    finally:
        BASE = original
        shutil.rmtree(workdir, ignore_errors=True)
    if problems:
        print("SELFTEST=FAILED")
        for item in problems:
            print("FAILURE=%s" % item)
        return 1
    print("SELFTEST=OK")
    return 0


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        return self_test()
    sums = check_sums()
    layered = check_layered_index()
    status = "MATCH"
    for part in (sums, layered):
        if part["status"] == "BLOCKED":
            status = "BLOCKED"
            break
        if part["status"] != "MATCH":
            status = "MISMATCH"
    print("REGISTRY_CHECKSUMS=%s" % status)
    print("CHECKSUM_ENTRIES=%d" % sums["entries"])
    print("LAYERED_RECORDS=%d" % layered["checked"])
    for finding in sums["findings"] + layered["findings"]:
        print("FINDING=%s" % finding)
    return {"MATCH": 0, "MISMATCH": 2, "INDETERMINATE": 3, "BLOCKED": 3}.get(status, 3)


if __name__ == "__main__":
    raise SystemExit(main())
