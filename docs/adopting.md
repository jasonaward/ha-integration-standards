# Adopting the standard in stages

A guide for an existing project that adopts the
[standard](../STANDARD.md) step by step (8.5). It isn't part of the rules.

The first stage adds `.standard-version`, the standard's workflow and `docs/exceptions.md`, with an
`Adopting` row for each must rule that the check or a first audit finds unmet. Each row
says why the rule isn't met yet and when the maintainer expects it. Each stage removes
its rows.

The rules that can't be excepted (8.4) fail the check until they're met, and some belong
to later stages: tests and CI, the manifest, the quality scale and the release workflow.
So keep the stages on one branch, and merge it once the check passes.

1. **Safety**, which can't be excepted, so it comes first: the privacy check of the
   history to be published (6.1.4), private data out of logs and diagnostics (6.1.2,
   6.1.3), `.gitignore`, `SECURITY.md`, pinned actions and read-only permissions, the
   repository settings (6.2.3), the dependency audit (6.2.4), `LICENSE` and `NOTICE`, and
   commit identity (3.3).
2. **Tests and CI**: test jobs on the minimum and latest versions, coverage, the
   deprecation fixture, lint and types, hassfest and HACS, and the test plan (2.6, 6.6).
3. **Structure**: the client library (6.4), the manifest and `hacs.json` (2.3, 2.4), brand
   images (2.5), translations and resilience (6.5).
4. **What users see**: the README and `quality_scale.yaml` (5, 2.1).
5. **Release**: the release workflow and the audit (4.3). The last `Adopting` rows are
   gone, and the version is released.

Older changelog entries stay as they are: only the entry being released has a required
format (4.2). Skipping a _should_ needs no row.
