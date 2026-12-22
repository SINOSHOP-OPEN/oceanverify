# Reviewer notes and corrections

This directory holds what a reviewer writes about a record. It is kept apart
from the records themselves, and that separation is the point.

## What belongs here

- A reviewer's note about one record: what was checked, what was found, and
  the date.
- A correction that the original submitter filed: a new record with its own
  identifier that refers to the earlier one.

## What never belongs here

- An edit of somebody else's record. A record is never overwritten in place.
- A judgement that is presented as a fact of the record. A reviewer's opinion
  is the reviewer's opinion, and it is kept under the reviewer's name.

## The rules this directory implements

1. A record submitted by somebody else is never overwritten in place.
2. A correction is a new record that refers to the earlier one.
3. A reviewer's note is stored separately from the record of the submitter.
4. The index may change at any time. A record is never silently removed from
   it, and a removal carries a reason and a date while the record itself
   stays in the repository.

## The states a reviewer states

```
SCHEMA_VALIDATION=MATCH
RECORD_INTEGRITY=MATCH
INDEX_UPDATED=MATCH
```

These are states of the record and of the process. A reviewer does not state
`INDEPENDENT_ADOPTION=MATCH`, because the reviewer is not the adopter.

## The boundary

A note in this directory is a reviewer's statement about the structure and
the digests of a record. It is not an audit opinion, not an engineering
validity statement, not a safety claim, and not a statement about the
trustworthiness of the publisher.
