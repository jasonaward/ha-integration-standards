# Audit reports

Every release, betas included, follows an audit by a reviewer independent of the author:
a person, or an AI agent working without the author's context. The audit checks the
project against the must rules of the
[integration standard](https://github.com/jasonaward/ha-integration-standards) (4.3.3)
and Home Assistant's integration quality scale, each against its current text. A beta's
audit may cover only what changed since the last one.

The report for a version is `<version>.md` in this folder, for example `0.1.0b1.md`. The
release workflow refuses to release a version without one.

## Header

Each report starts with these lines (4.3.3). The `Live test:` line takes one of three
forms:

```markdown
Version: 0.2.0b1
Standard: 0.2.0
Date: 2027-01-15
Reviewer: an AI agent working without the author's context
Live test: done on 2027-01-14 with model X200, firmware 3.1 (a tested variant): commit 1a2b3c4, acme_heater.zip as CI built it, SHA-256 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08; every step in docs/testing.md passed.
```

- `Live test: done on <date> with <variant>: commit <sha>, <file> (the release's zip as CI built it, or a test build and how it differs), SHA-256 <hash>; <result>.`
- `Live test: not needed: <why, for example "only documentation and tests changed">.`
- `Live test: not possible: <why>; the change ships as a beta, and the variant is listed as not tested.`

## What it says

After the header, briefly:

- what the audit found, and what was done about it;
- every must rule or quality-scale rule that isn't met, with its reason;
- whether each exception in `docs/exceptions.md` is still needed.

Rules that are met need no line. Never include a serial number, device ID or account
detail.
