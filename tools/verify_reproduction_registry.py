# -*- coding: utf-8 -*-
"""OVC-09: third-party independent reproduction registry check.

The registry stores what outside parties did when they reproduced a published
release. This check enforces the rules that make such a record worth reading:

  - a record is written by the party that ran the reproduction, so the
    publishing project can never submit a third party's conclusion;
  - the status is MATCH, MISMATCH, INDETERMINATE or BLOCKED, never PASS, and
    MATCH is never restated as a PASS;
  - the three verdict fields stay at their fixed values, so a record can
    never carry an engineering, safety or trustworthiness claim;
  - the environment summary carries no credential, no private host path and no
    private network detail;
  - every record is listed in the append-only index with its digest, so a
    record that is rewritten in place is reported.

Status: MATCH / MISMATCH / BLOCKED. Never PASS.
Exit 0 = MATCH, 2 = MISMATCH, 3 = BLOCKED.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REGISTRY_REL = "registry/reproductions"
INDEX_REL = "registry/reproductions/index.json"
ENTRIES_REL = "registry/reproductions/entries"
SCHEMA_REL = "registry/reproductions/schema.json"
EXAMPLE_REL = "registry/reproductions/example-synthetic.json"
TEMPLATE_REL = "registry/reproductions/TEMPLATE.json"

RECORD_SCHEMA = "OV-THIRD-PARTY-REPRODUCTION-1"
INDEX_SCHEMA = "OV-REPRODUCTION-REGISTRY-INDEX-1"

REQUIRED_FIELDS = (
    "registry_schema",
    "verifier_identity",
    "verifier_contact_reference",
    "source_commit",
    "baseline_commit",
    "anchor_reference",
    "reproduction_tool",
    "reproduction_tool_sha256",
    "environment_summary",
    "reproduction_status",
    "report_sha256",
    "checked_at",
    "engineering_validity",
    "review_status",
    "trust_verification_status",
    "submitted_by",
)

STATUSES = ("MATCH", "MISMATCH", "INDETERMINATE", "BLOCKED")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ISO8601 = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

# The publishing project and its own repositories may not appear as the
# verifier or as the submitter of a third-party record.
PROJECT_PARTIES = (
    "sinoshop-open",
    "sinoshop",
    "oceanverify",
    "sinoport",
    "sinosft",
    "sinotide",
)

SECRET_PATTERNS = (
    (re.compile(r"-----BEGIN"), "private key block"),
    (re.compile(r"(?i)\bpass(?:word|wd)?\b"), "credential word"),
    (re.compile(r"(?i)\bsecret\b"), "credential word"),
    (re.compile(r"(?i)\btoken\b"), "credential word"),
    (re.compile(r"(?i)\bapi[-_ ]?key\b"), "credential word"),
    (re.compile(r"(?i)\bid_rsa\b"), "private key file"),
    (re.compile(r"/home/"), "private home path"),
    (re.compile(r"/Users/"), "private home path"),
    (re.compile(r"[A-Za-z]:\\+Users\\+"), "private home path"),
)

# A dotted quad is recognised by shape; the reserved ranges are then decided
# on the octet values, so no network range is spelled out in this file.
IPV4_RE = re.compile(r"\b(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\b")


def private_network_address(text: str):
    """Return the first reserved network address found in the text."""
    for match in IPV4_RE.finditer(text):
        first = int(match.group(1))
        second = int(match.group(2))
        if first == 10:
            return match.group(0)
        if first == 172 and 16 <= second <= 31:
            return match.group(0)
        if first == 192 and second == 168:
            return match.group(0)
    return None


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_digest(obj, excluded=()) -> str:
    body = {k: v for k, v in obj.items() if k not in excluded}
    canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def is_project_party(value: str) -> bool:
    lowered = value.strip().lower()
    return any(part in lowered for part in PROJECT_PARTIES)


def check_record(record: dict, label: str, problems: list) -> None:
    """Enforce the record rules that the schema states."""
    if not isinstance(record, dict):
        problems.append(label + ": not an object")
        return
    if record.get("registry_schema") != RECORD_SCHEMA:
        problems.append(label + ": registry_schema mismatch")
    for field in REQUIRED_FIELDS:
        if field not in record:
            problems.append(label + ": missing field " + field)
    for field in ("verifier_identity", "verifier_contact_reference",
                  "anchor_reference", "environment_summary", "reproduction_tool",
                  "submitted_by"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            problems.append(label + ": empty field " + field)
    for field in ("source_commit", "baseline_commit"):
        if not HEX40.match(str(record.get(field, ""))):
            problems.append(label + ": invalid commit in " + field)
    for field in ("reproduction_tool_sha256", "report_sha256"):
        if not HEX64.match(str(record.get(field, ""))):
            problems.append(label + ": invalid digest in " + field)
    status = record.get("reproduction_status")
    if status not in STATUSES:
        problems.append(label + ": invalid reproduction_status")
    if record.get("engineering_validity") != "NOT_JUDGED":
        problems.append(label + ": engineering_validity must be NOT_JUDGED")
    if record.get("review_status") != "NOT_REVIEWED":
        problems.append(label + ": review_status must be NOT_REVIEWED")
    if record.get("trust_verification_status") != "NOT_JUDGED":
        problems.append(label + ": trust_verification_status must be NOT_JUDGED")
    stamp = str(record.get("checked_at", ""))
    if not ISO8601.match(stamp):
        problems.append(label + ": checked_at is not ISO-8601")
    else:
        try:
            datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            problems.append(label + ": checked_at is not a valid timestamp")
    for field in ("verifier_identity", "submitted_by"):
        value = record.get(field)
        if isinstance(value, str) and is_project_party(value):
            problems.append(label + ": " + field + " may not be the publishing project")
    summary = record.get("environment_summary")
    if isinstance(summary, str):
        for pattern, reason in SECRET_PATTERNS:
            if pattern.search(summary):
                problems.append(label + ": environment_summary carries a " + reason)
        if private_network_address(summary):
            problems.append(label + ": environment_summary carries a private network address")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_check(base: Path) -> tuple:
    """Check one registry tree; return (problems, record count, indexed count)."""
    problems = []
    index_path = base / INDEX_REL
    schema_path = base / SCHEMA_REL
    entries_dir = base / ENTRIES_REL

    if not schema_path.is_file():
        return ["schema missing: " + SCHEMA_REL], 0, 0
    if not index_path.is_file():
        return ["index missing: " + INDEX_REL], 0, 0
    if not entries_dir.is_dir():
        return ["entries directory missing: " + ENTRIES_REL], 0, 0

    try:
        index = load_json(index_path)
    except Exception as exc:  # noqa: BLE001
        return ["index unparseable: " + type(exc).__name__], 0, 0
    try:
        schema = load_json(schema_path)
    except Exception as exc:  # noqa: BLE001
        return ["schema unparseable: " + type(exc).__name__], 0, 0

    if index.get("index_schema") != INDEX_SCHEMA:
        problems.append("index_schema mismatch")
    if schema.get("registry_schema") != RECORD_SCHEMA:
        problems.append("schema does not declare " + RECORD_SCHEMA)
    if index.get("registry_policy") != "THIRD_PARTY_ENTRIES_ONLY":
        problems.append("registry_policy mismatch")

    # The worked example and the template must exist and stay usable.
    example_path = base / EXAMPLE_REL
    if not example_path.is_file():
        problems.append("worked example missing: " + EXAMPLE_REL)
    else:
        try:
            example = load_json(example_path)
        except Exception as exc:  # noqa: BLE001
            problems.append("worked example unparseable: " + type(exc).__name__)
        else:
            if example.get("record_nature") != "SYNTHETIC_EXAMPLE":
                problems.append("worked example must declare SYNTHETIC_EXAMPLE")
            check_record(example, EXAMPLE_REL, problems)
    if not (base / TEMPLATE_REL).is_file():
        problems.append("template missing: " + TEMPLATE_REL)

    # Records on disk.
    record_files = sorted(p for p in entries_dir.glob("*.json") if p.is_file())
    records = {}
    for path in record_files:
        rel = path.relative_to(base).as_posix()
        try:
            record = load_json(path)
        except Exception as exc:  # noqa: BLE001
            problems.append(rel + ": unparseable: " + type(exc).__name__)
            continue
        if record.get("record_nature") == "SYNTHETIC_EXAMPLE":
            problems.append(rel + ": a worked example may not sit in the entries directory")
            continue
        check_record(record, rel, problems)
        records[rel] = record

    # The index binds every record to its digest.
    indexed = index.get("records")
    if not isinstance(indexed, list):
        problems.append("index records is not a list")
        indexed = []
    seen = set()
    previous_key = None
    for item in indexed:
        if not isinstance(item, dict):
            problems.append("index entry is not an object")
            continue
        rel = str(item.get("path", ""))
        if rel in seen:
            problems.append("index lists the same record twice: " + rel)
        seen.add(rel)
        record = records.get(rel)
        if record is None:
            problems.append("index lists a record that is not present: " + rel)
            continue
        actual = sha256_file(base / rel)
        if item.get("sha256") != actual:
            problems.append("record digest mismatch: " + rel)
        if item.get("verifier_identity") != record.get("verifier_identity"):
            problems.append("index verifier_identity mismatch: " + rel)
        if item.get("checked_at") != record.get("checked_at"):
            problems.append("index checked_at mismatch: " + rel)
        if item.get("reproduction_status") != record.get("reproduction_status"):
            problems.append("index reproduction_status mismatch: " + rel)
        key = (str(record.get("checked_at", "")), str(record.get("verifier_identity", "")))
        if previous_key is not None and key < previous_key:
            problems.append("index is not in append order: " + rel)
        previous_key = key
    for rel in sorted(records):
        if rel not in seen:
            problems.append("record is not listed in the index: " + rel)
    if index.get("record_count") != len(indexed):
        problems.append("record_count does not match the index")
    if canonical_digest(index, ("canonical_sha256",)) != index.get("canonical_sha256"):
        problems.append("index self digest mismatch")
    return problems, len(records), len(indexed)


def _valid_record() -> dict:
    return {
        "registry_schema": RECORD_SCHEMA,
        "verifier_identity": "example-verifier",
        "verifier_contact_reference": "https://example.invalid/verifier",
        "source_commit": "0123456789abcdef0123456789abcdef01234567",
        "baseline_commit": "fedcba9876543210fedcba9876543210fedcba98",
        "anchor_reference": "https://example.invalid/anchor.json",
        "reproduction_tool": "verify/reproduce.py",
        "reproduction_tool_sha256": "0" * 64,
        "environment_summary": "Public summary of the environment.",
        "reproduction_status": "MATCH",
        "report_sha256": "1" * 64,
        "checked_at": "2026-12-21T09:00:00+00:00",
        "engineering_validity": "NOT_JUDGED",
        "review_status": "NOT_REVIEWED",
        "trust_verification_status": "NOT_JUDGED",
        "submitted_by": "example-submitter",
    }


def _write_registry(base: Path, records: list, indexed: list) -> None:
    for rel in (SCHEMA_REL, EXAMPLE_REL, TEMPLATE_REL):
        source = BASE / rel
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    entries = base / ENTRIES_REL
    entries.mkdir(parents=True, exist_ok=True)
    index = {
        "index_schema": INDEX_SCHEMA,
        "registry_policy": "THIRD_PARTY_ENTRIES_ONLY",
        "record_count": len(indexed),
        "records": indexed,
    }
    canon = json.dumps(index, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    index["canonical_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    index_path = base / INDEX_REL
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                          encoding="utf-8")
    for rel, record in records:
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                        encoding="utf-8")


def _index_entry(base: Path, rel: str, record: dict) -> dict:
    return {
        "path": rel,
        "sha256": sha256_file(base / rel),
        "verifier_identity": record["verifier_identity"],
        "checked_at": record["checked_at"],
        "reproduction_status": record["reproduction_status"],
    }


def self_test() -> int:
    """Prove that the rules are actually enforced, on synthetic records."""
    failures = []
    with tempfile.TemporaryDirectory(prefix="ovc09-selftest-") as tmp:
        base = Path(tmp)
        rel = ENTRIES_REL + "/example-verifier.json"
        record = _valid_record()
        _write_registry(base, [], [])
        problems, _, _ = run_check(base)
        if problems:
            failures.append("empty registry reported problems: " + "; ".join(problems))

        # A valid record passes.
        _write_registry(base, [(rel, record)], [])
        index_path = base / INDEX_REL
        index = json.loads(index_path.read_text(encoding="utf-8"))
        index["records"] = [_index_entry(base, rel, record)]
        index["record_count"] = 1
        body = {k: v for k, v in index.items() if k != "canonical_sha256"}
        canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        index["canonical_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        index_path.write_text(json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                              encoding="utf-8")
        problems, count, _ = run_check(base)
        if problems or count != 1:
            failures.append("a valid record was rejected: " + "; ".join(problems))

        cases = []

        def case(name, mutate):
            bad = _valid_record()
            mutate(bad)
            cases.append((name, bad))

        case("status PASS is refused", lambda r: r.__setitem__("reproduction_status", "PASS"))
        case("engineering validity claim is refused",
             lambda r: r.__setitem__("engineering_validity", "VALID"))
        case("review claim is refused", lambda r: r.__setitem__("review_status", "REVIEWED"))
        case("trust claim is refused",
             lambda r: r.__setitem__("trust_verification_status", "VERIFIED"))
        case("project as verifier is refused",
             lambda r: r.__setitem__("verifier_identity", "SINOSHOP-OPEN"))
        case("project as submitter is refused",
             lambda r: r.__setitem__("submitted_by", "SINOSHOP-OPEN/oceanverify"))
        case("credential in the environment summary is refused",
             lambda r: r.__setitem__("environment_summary", "ran with password=secret-value"))
        case("private host path in the environment summary is refused",
             lambda r: r.__setitem__("environment_summary", "ran on /home/builder/work"))
        case("private network address in the environment summary is refused",
             lambda r: r.__setitem__("environment_summary", "ran on 10.0.0.1"))
        case("short commit is refused",
             lambda r: r.__setitem__("source_commit", "abc1234"))
        case("missing field is refused", lambda r: r.pop("anchor_reference"))

        for name, bad in cases:
            _write_registry(base, [(rel, bad)], [])
            index = {
                "index_schema": INDEX_SCHEMA,
                "registry_policy": "THIRD_PARTY_ENTRIES_ONLY",
                "record_count": 1,
                "records": [_index_entry(base, rel, bad)],
            }
            body = {k: v for k, v in index.items() if k != "canonical_sha256"}
            canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            index["canonical_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
            (base / INDEX_REL).write_text(
                json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8")
            problems, _, _ = run_check(base)
            if not problems:
                failures.append("not refused: " + name)

        # A record that is not listed in the index is reported.
        _write_registry(base, [(rel, _valid_record())], [])
        problems, _, _ = run_check(base)
        if not problems:
            failures.append("not refused: a record that is not listed in the index")

        # A record that was rewritten after it was indexed is reported.
        _write_registry(base, [(rel, _valid_record())], [])
        index = json.loads((base / INDEX_REL).read_text(encoding="utf-8"))
        index["records"] = [_index_entry(base, rel, _valid_record())]
        index["record_count"] = 1
        body = {k: v for k, v in index.items() if k != "canonical_sha256"}
        canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        index["canonical_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        (base / INDEX_REL).write_text(json.dumps(index, ensure_ascii=False, sort_keys=True,
                                                 indent=2) + "\n", encoding="utf-8")
        tampered = _valid_record()
        tampered["environment_summary"] = "changed after the record was indexed"
        (base / rel).write_text(json.dumps(tampered, ensure_ascii=False, sort_keys=True,
                                           indent=2) + "\n", encoding="utf-8")
        problems, _, _ = run_check(base)
        if not problems:
            failures.append("not refused: a record that was rewritten after indexing")

        # A broken index self digest is reported.
        _write_registry(base, [], [])
        index = json.loads((base / INDEX_REL).read_text(encoding="utf-8"))
        index["canonical_sha256"] = "0" * 64
        (base / INDEX_REL).write_text(json.dumps(index, ensure_ascii=False, sort_keys=True,
                                                 indent=2) + "\n", encoding="utf-8")
        problems, _, _ = run_check(base)
        if not problems:
            failures.append("not refused: a broken index self digest")

    if failures:
        print("ISSUES=%d" % len(failures))
        for failure in failures:
            print("  FAIL:", failure)
        print("REGISTRY_SELFTEST=BLOCKED")
        return 3
    print("REGISTRY_SELFTEST=OK")
    return 0


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        return self_test()
    problems, records, indexed = run_check(BASE)
    print("REGISTRATION_RECORDS=%d" % records)
    print("INDEXED_RECORDS=%d" % indexed)
    if problems:
        print("ISSUES=%d" % len(problems))
        for problem in problems:
            print("  FAIL:", problem)
        print("REGISTRY=MISMATCH")
        return 2
    print("REGISTRY=MATCH")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
