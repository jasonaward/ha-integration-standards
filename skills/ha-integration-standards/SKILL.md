---
name: ha-integration-standards
description: Use when working on a Home Assistant custom integration that has adopted the shared integration standard (a .standard-version file in the repository) or is being brought under it, so its README, changelog, versions, manifest, diagnostics, brand and repository files follow it.
---

# Home Assistant integration standard

A public, opt-in standard for hobby Home Assistant integrations that aim for enterprise
quality, offered as is and used at your own risk. The full text is `STANDARD.md` in
`jasonaward/ha-integration-standards`. Read it when it's available, and follow it over
this summary, which is for version **0.2.0**. `RULES.md` there lists every rule, its
level, and how it's verified.

A **must** protects users, their data and setups, private information, or installs and
releases. A _should_ is good practice that a project may skip. _Applies when_ binds only
projects in that situation. `<owner>`, `<maintainer>`, `<author>`, `<repository>` and
`<public email>` are the project's own.

## Working on a project

1. Look for `.standard-version`. Present: apply that version, and say so if the standard
   is newer. Absent: the project hasn't adopted it, so don't apply it or point out
   differences unless asked; you may offer once.
2. Run the shared check (`check/check_standard.py`) before and after a change. Errors
   are musts that certainly aren't met; warnings are shoulds and things to look at.
   Passing it doesn't mean every rule is met. Start new projects from the Copier
   template.
3. Read Home Assistant's rules in their current text (contributors.home-assistant.io)
   before claiming one is met. Never mark a rule met without evidence: code, a test, a
   source or the maintainer's confirmation.
4. Never put real personal data in code, tests, docs, examples or commits. No traffic
   recordings, and no instructions for intercepting a vendor's app.
5. The maintainer's commits use GitHub's noreply address, with no co-author lines,
   session links or other email addresses. Contributors and bots keep theirs.
6. Public text describes aims and process, not guarantees.
7. If the maintainer has a workbench (`workbench/README.md` in the standard's
   repository), install its hooks before the first commit, and run its
   `scripts/status.sh` before reporting work as done.
8. What's specific to a project goes in that project's own files, never in the standard.
9. End a task with the check's result, the rules touched, what's left as `todo` or an
   exception, and what's waiting on the maintainer.

**Decisions for the maintainer** (8.6). Propose these, never make them alone: publishing
anything (a public push, a public repository, a tag, a release, PyPI); raising the
minimum Home Assistant version; adding a dependency; an exception or a quality-scale
`exempt`; changing users' entity IDs, unique IDs or config entries beyond automatic
migrations; repository and PyPI settings; deleting or rewriting history, branches or
tags; contacting a vendor; anything done to a real device, account or service. Where a
rule is unclear, ask, and propose clearer wording.

## Musts

**Home Assistant, the Marketplace and HACS (2)**

- `quality_scale.yaml` lists every rule as `done`, `todo` or `exempt`, with a comment
  for the last two, and `exempt` only under the rule's own exception. Gold for a
  release; betas may have `todo`.
- Manifest: `codeowners` `["@<maintainer>"]`; documentation and issue links to
  `github.com/<owner>/<repository>`; requirements pinned with `==`; `loggers` naming
  their loggers.
- `hacs.json`: `name`, `homeassistant` (the minimum), `zip_release`, `<domain>.zip` and
  `hide_default_branch: true`. The domain is never a built-in integration's.
- `brand/icon.png` (256×256) and `icon@2x.png` (512×512); never another company's or
  Home Assistant's images.
- A complete `translations/en.json`; no `strings.json`. No polling-interval option.
- CI: tests on the minimum and latest versions, above 95% line coverage per module, a
  fixture that fails on deprecated uses, ruff, `mypy --strict`, hassfest, HACS
  validation, CodeQL and the standard's check; tools and test requirements pinned.
- The minimum Home Assistant version is 2026.3.1 or later, tested at exactly that
  version, and raised only in a planned MINOR.

**Identity (3)**: the noreply address for commits; one public email; a name ending
`(unofficial)` for another company's product, and "<name> for Home Assistant" as the
README's title.

**Versions and releases (4)**

- `0.4.2`, beta `0.4.2b1`, tag `v0.4.2b1`; stay at `0.x`. MINOR for features, a raised
  minimum, or anything users must act on; PATCH for fixes and wording. A published
  version is never reused, changed or lowered.
- The changelog entry being released is exact, since it's published word for word as
  the release notes: the first version in the file, headed
  `## 0.1.0b1 (2026-11-19, beta)` or `## 0.2.0 (2027-01-10)`, then only bullets, up to
  the next line starting `## `. **Action needed:** bullets come first. Older entries
  aren't checked.
- Releases are built by CI, started by the maintainer on the default branch, and never
  uploaded by hand.
- An audit by a reviewer independent of the author comes before every release. The
  report, `docs/audits/<version>.md`, starts with `Version:`, `Standard:`, `Date:`,
  `Reviewer:` and `Live test:` lines, and lists only what was found, what isn't met, and
  whether each exception is still needed. No `TODO` in the README or the entry.

**README (5)**: what Home Assistant's `docs-*` rules ask for; a hobby notice, offered as
is; the unofficial and no-warranty notices, how it's made, and the license and
disclaimer, word for word from STANDARD.md 5.2, 5.6 and 5.8; honest lists of tested,
likely and unsupported devices; what's stored, sent, changed and logged; and a safety
section for equipment that can cause harm.

**Privacy and security (6.1, 6.2)**

- Diagnostics and logs never have credentials, tokens, full IDs, serial numbers, MAC
  addresses, names or locations. A test checks the logs.
- No real personal data in the repository or its history. Every commit passes the
  privacy check before a repository goes public.
- `SECURITY.md` and private reporting; actions pinned to SHAs; read-only workflow
  permissions, and jobs that write never run pull request code; CodeQL, Dependabot and
  secret scanning; `main` and `v*` tags protected; requirements audited in CI;
  Dependabot updates merged by hand.
- Two-factor sign-in, and no token that lasts longer than a year.
- Vendors: only what the vendor's own app uses publicly; stop publishing if asked.

**Users' setups (6.3)**: entity IDs never change on their own; config entries migrate
automatically.

**Client libraries (6.4)**: code that talks to a device or service lives in its own
public `py<name>` repository, published to PyPI by CI with trusted publishing. Its
dependencies are ranges, never exact pins.

**Resilience (6.5)**, for a device or service: time limits, back-off, no overlapping
requests, confirmed writes, clean unload.

**Testing (6.6)**: failure paths; generated input for parsers; a test plan,
`docs/testing.md`, when the integration changes anything; and a live test before any
version whose changes could affect the device or service, never leaving anything unsafe
or unrecoverable.

**Review (6.7)**: every change by pull request, reviewed before it's merged.

**Files (7.1)**: `README.md`, `CHANGELOG.md`, `LICENSE` (Apache 2.0), `NOTICE`,
`SECURITY.md`, `hacs.json`, `.gitignore`, `.standard-version`, `.github/CODEOWNERS`
(the maintainer alone), `.github/dependabot.yml`, the `tests`, `validate`, `codeql`,
`standard` and `release` workflows, `requirements_test.txt`, `requirements_ci.txt` and
`scripts/check_requirements.py`.

**Exceptions (8.4)**: a must that can't be met is a row in `docs/exceptions.md`:
`| Rule | Kind | Why it isn't met | Expected by | Approved |`. The kind is `Permanent` or
`Temporary`, never "not done yet", and the maintainer approves it. Section 2, identity,
versions, the entry being released, releases and audits, privacy, security, the license,
`.standard-version` and `CODEOWNERS` can't be excepted.

**Existing projects (8.5)**: restart as a new repository if not yet published, otherwise
adopt in place. Work on a branch, privacy and security first, and merge when the check
passes: a project has adopted the standard once it meets it, not before. Never change the
domain, unique IDs or entity IDs while adopting.

## Shoulds worth doing

- Home Assistant's documentation style, and the template's README headings and order;
  American English, sentence case, and no "e.g.", "i.e." or "etc.".
- Repository `ha-<domain>`; dark brand images and logos; Scorecard; install buttons.
- `REVIEW.md` as every reviewer's checklist, and an AI reviewer from another model
  family.
- Recorded, redacted responses; system health; an on-demand write test that restores
  what it changes; tests of the release package; a canary for undocumented interfaces.
- Untested variants (6.8): recognize them, compare responses with known shapes, guide
  owners through verifying them, and keep changes off until the user turns them on.
- Daily tests, and deprecations and failures filed as `keeping-up` issues (7.3).
- When a project is retired, say so in a final release and the README, then archive it,
  keeping its releases (7.2).
