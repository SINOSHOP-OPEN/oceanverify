# Third-party reproduction records

This directory holds the records that outside parties produced when they
reproduced a published release with `verify/reproduce.py`.

A record states what an external verifier did and what the reproduction
concluded. It does not state engineering validity, it does not state a safety
conclusion, and it never carries a PASS.

## How a record is added

1. Take `registry/reproductions/TEMPLATE.json` as the starting point and fill
   in every field.
2. Save the record as `registry/reproductions/entries/<file>.json`. The file
   name is chosen by the submitter and is never reused for a different record.
3. Add one entry to `registry/reproductions/index.json` with the record path,
   its SHA-256, the verifier identity, the timestamp and the status.
4. Run `python tools/verify_reproduction_registry.py` and publish the result
   together with the record.

## Rules the check enforces

- Every record is written by the party that ran the reproduction. The
  publishing project may not submit a third party's conclusion on their behalf.
- The status is one of MATCH, MISMATCH, INDETERMINATE or BLOCKED. A record
  never carries a PASS, and MATCH is never restated as a PASS.
- `engineering_validity` is always `NOT_JUDGED`, `review_status` is always
  `NOT_REVIEWED` and `trust_verification_status` is always `NOT_JUDGED`.
- The environment summary is a public summary. It carries no credential, no
  private host path and no private network detail.
- The index lists every record with its digest. A record that is not in the
  index, or whose file no longer hashes to the listed value, is reported.
  Records are appended; a published record is never rewritten in place.

`registry/reproductions/example-synthetic.json` is a worked example with
placeholder values only. It is not a reproduction result and is not counted
as a record.
