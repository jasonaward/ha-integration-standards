---
name: ha-integration-standards
description: Use when working on a jasonaward Home Assistant integration that has adopted the shared standard (a .standard-version file in the repository) or is being brought under it, so its README, changelog, versions, manifest, diagnostics, brand and repository files follow it.
---

# Home Assistant integration standard

**These projects aim for enterprise quality but remain hobby projects: offered as is, to
be used at your own risk.**

A public, opt-in standard for jasonaward's hobby Home Assistant integrations: projects
by a long-time software developer turned engineering leader, built to learn when and how
AI-assisted and AI-written code can be applied well, held to the bar of large-scale and
critical systems, and shared as custom repositories (Home Assistant's Marketplace from
2026.11, HACS before) with no warranty. It covers how projects are documented, tested,
released, maintained and retired, and the outcomes their code must reach; where the
right values depend on the device or service, the project states its own. It describes
the maintainer's intended practices; it isn't a warranty or commitment to users.

The full text is `STANDARD.md` in `jasonaward/ha-integration-standards`. When it's
available, read it and follow it over this summary, which is for version **0.2.0**.

## When working on a project

Every rule is a must unless marked _should_. A rule marked _Applies when_ binds only
projects in that situation. A must a project can't meet is a row in
`docs/exceptions.md` (8.4): `| Rule | Kind | Why it isn't met | Expected by | Approved |`,
Kind `Permanent` (date `Permanent`), `Temporary` or `Adopting` (a date the maintainer
chooses and may move with a new reason), approved by the maintainer; the check turns
excepted errors into notices and fails a past date; each audit has an `## Exceptions`
section with a verdict per row (`- <rule>: Keep`, `Change` or `Remove`, then the
evidence); privacy, security, account security, identity, release
safeguards, license, `.standard-version`, `CODEOWNERS` and Home Assistant's own rules
can't be excepted. Dated facts
("in November 2026") are checked before they're relied on.

1. Look for `.standard-version` in the repository.
   - Present: apply that version. If the standard is newer, say so and offer to update.
   - Absent: the project hasn't adopted it. Don't apply it or point out differences
     unless asked; you may offer once to adopt it or use a part of it.
2. Before finishing a change, check it against the rules below for what it touches, and
   fix or mention anything that doesn't meet them. Run the shared check
   (`check/check_standard.py` in the standard's repository); passing it doesn't mean
   every rule is met: `RULES.md` there says how each is verified. Start new projects from its
   Copier template.
3. Read Home Assistant's rules in their current text before claiming one is met
   (contributors.home-assistant.io; the old developers site is frozen). Never mark a
   quality-scale rule `done` on a technicality, and back every statement of fact with
   code, a test or a source.
4. Work out version numbers from section 4; never invent one.
5. Never put real personal data in code, tests, docs, examples or commits. No traffic
   recordings or instructions for intercepting a vendor's app.
6. Commits: the maintainer's noreply address only; no co-author lines, session links or
   other email addresses in commit messages. Contributors' and bots' commits keep
   theirs.
7. Public text describes aims and process, not guarantees ("designed to", "aims for"),
   unless a test checks the statement.
8. **Decisions for the maintainer** (8.6): propose, never make alone: publishing
   anything (public push, making a repository public, tags, releases, PyPI); raising the
   minimum Home Assistant version; adding a dependency; an exception or a quality-scale
   `exempt`; changing users' entity IDs, unique IDs or config entries beyond automatic
   migrations; repository and PyPI settings; deleting or rewriting history, branches or
   tags; contacting a vendor; anything done to a real device, account or service. Where a
   rule is unclear, ask and propose clearer wording.
9. Name the rules a change carries out (by section number) in its pull request. End a
    task with the check's result, the rules touched, what's left as `todo` or an
    exception, and what's waiting on the maintainer.
10. **Workbench** (7.8): before the first commit in a working copy, install the
    workbench hooks (`workbench/scripts/setup.sh` from the standard's repository, run
    against the private workbench clone), which push every commit, amend, rebase and
    merge to `<project>/<branch>` there. Run `scripts/status.sh` before reporting work
    as done: work isn't done while any of it is unconfirmed or uncommitted. Where you can't push at
    all, save a git bundle somewhere that outlasts your workspace and say the work is
    unconfirmed until it's pushed. Never put a project-specific rule in the standard: it
    goes in the project's own README, `docs/testing.md`, `REVIEW.md` or
    `docs/exceptions.md`.
11. **Existing projects** (8.5): restart as a new repository if not yet published,
     otherwise adopt in place, in one step or in stages (safety, which can't be excepted,
     first; then tests and CI; structure; what users see; release), with `Adopting`
     exceptions, betas only, until each stage is done. Never change the domain, unique
     IDs or entity IDs while adopting.

## Home Assistant, the Marketplace and HACS first (section 2)

- `quality_scale.yaml`: all 54 rules (November 2026, including `docs-triggers` and
  `docs-conditions`), each `done`, `todo` or `exempt`, with a comment for `todo` and
  `exempt`; `exempt` only under the rule's own exception; a rule a third-party library
  blocks stays `todo` (a blocked Gold rule blocks releases, not betas). Floor Gold for
  releases (betas may have `todo`); _should_ Platinum. Custom-integration equivalents:
  `brands` = the `brand/` folder; `strict-typing` = `mypy --strict` in CI; documentation
  pages = README sections; `test-coverage` = the CI coverage gate.
- README follows Home Assistant's integration page structure and style guide, adapted
  for GitHub (section 5).
- Manifest: `codeowners` `@jasonaward`; documentation and issue links to
  `github.com/jasonaward/ha-<domain>`; `requirements` pinned with `==`; `loggers` naming
  the requirements' loggers (Home Assistant's definition).
- Marketplace and HACS (same catalog, `hacs.json` and layout): public repository with a
  description, issues on, topics (`home-assistant`, `hacs`,
  `home-assistant-integration`, the product); GitHub releases; `hacs.json` with `name`,
  `homeassistant` (the minimum), `zip_release`, `<domain>.zip` and
  `hide_default_branch: true` (no `render_readme`); _should_ manifest `categories`. The
  domain is never a built-in integration's (a test checks it).
- Brand images in `custom_components/<domain>/brand/` (shown from Home Assistant
  2026.3): `icon.png` 256×256, `icon@2x.png` 512×512, and the standard's `dark_`
  versions; never Home Assistant's or another company's marks; SVG sources in
  `docs/brand/`. _Should_: logos, one flat style, logo text in Inter.
- Translations: a complete `translations/en.json`; no `strings.json` (Home Assistant
  doesn't use it for custom integrations).
- No polling-interval option (`appropriate-polling`): the project fixes the interval;
  users who want fewer reads turn off polling and use an automation with **Update
  entity**, and requested reads still respect the minimum time between reads.
- CI: tests with Home Assistant's own `pytest-homeassistant[bluetooth]` (the extra pins
  libraries its fixtures patch) on the latest stable release and the newest beta, daily
  (7.5); on the minimum version, with the retired `pytest-homeassistant-custom-component` build if the minimum is before
  2026.11, helpers imported through `tests/ha_test.py`; above 95% line coverage in every
  module, on the minimum and the latest version, excluding only version code marked
  `# pragma: no cover` (so never measured; the tests on each version run it); an autouse
  fixture failing tests when Home Assistant reports a deprecated use by the project's
  code (frame helper or a deprecated constant's logger), from setup to teardown, and
  `DeprecationWarning`s from its code as errors; ruff (with security rules),
  `mypy --strict`, hassfest, HACS validation, CodeQL, the standard's check. CI tools
  pinned in `requirements_ci.txt` and test needs in `requirements_test.txt`, never a
  package Home Assistant or its test package pins. The README claims only the versions CI
  tested.
- Minimum Home Assistant version (`hacs.json` and Prerequisites): 2026.3.1 or later,
  tested at exactly that version; chosen for reach and upkeep, _should_ be no older than
  about 12 months and not under 3 months old unless a needed feature requires it (check
  Home Assistant's analytics); code for older versions kept small, labeled with the
  versions it's for, and tested; raising it is never automatic: a planned MINOR with
  **Action needed:**. The check warns once the minimum is over 12 months old.

## Identity (section 3)

Owner `jasonaward`; author Jason Ward (`Copyright <year> Jason Ward and contributors`);
commits use GitHub's noreply address, with no co-author lines; the only public email is
`opensource@` on the owner's domain. Repository `ha-<domain>` with hyphens; name ends
`(unofficial)` for another company's product; README title "<name> for Home Assistant".

## Versions, changelog, releases (section 4)

- SemVer in PEP 440 form: `0.4.2`, beta `0.4.2b1`, tag `v0.4.2b1` (the Marketplace and
  HACS ignore the `v`). No hyphens, alphas, release candidates, dev or local versions.
  Work in progress: stay at `0.x`, no `1.0.0`.
- MINOR: feature, entity, option, device, raised minimum Home Assistant, or anything
  users must act on (**Action needed:**). PATCH: fixes, wording, docs.
- First release `0.1.0b1`; betas raise `bN`; a good beta is released without the suffix.
  Manifest version and changelog heading match; tag adds `v`. A version is published
  when its tag exists, and is never reused, changed or lowered.
- Changelog: newest first, `## 0.1.0b1 (2026-11-19, beta)`, bullets only, each starting
  with the bold name of the thing it affects; an **Action needed:** bullet comes first
  (it's shown as the update's release notes). Those notes run from `## <version> (` to
  the next other line starting `## `, even in a comment or code block, so below that heading
  only older versions' headings start that way.
- Releases: started by the maintainer from the Actions tab, on the default branch, one
  at a time, with a version newer than every earlier tag; CI runs every test job, lint,
  types, coverage, hassfest, HACS validation and the standard's release check, then, in
  the protected `release` environment, builds and attests the zip and creates the tag
  and the release, with that version's changelog section as notes; betas marked
  pre-release. Before every release, betas included, an audit by a reviewer independent
  of the author checks every quality-scale rule and every rule of the standard against
  their current text, with evidence; the report is `docs/audits/<version>.md`, starting
  with `Version:`, `Standard:`, `Date:`, `Reviewer:`, `Context:` and `Live test:`
  (done, with the commit, the zip tested and its SHA-256; not needed; or not possible;
  with the reason) lines and giving a verdict for every rule by name and for every
  section of the standard, and checking the dated facts the release relies on. A release's
  README has no `TODO`.
- Betas reach Marketplace users who pick one under **Install another version**, or turn
  on pre-releases for the repository (**Include pre-releases** in the menu on the
  repository's own page, or the **Pre-release** switch of its device), and then only
  while newer than the latest regular release; HACS users through the repository's
  pre-release switch. Both switches are disabled entities until enabled. Users who added
  a repository from a link get updates up to 48 hours late. A broken release: fix
  forward fast; the changelog says how to go back (Marketplace: restore a backup, "the
  safer way" in its dialog, or **Install another version**; HACS: **Redownload**).

## README (section 5)

Order: title and introduction (with a link to the manufacturer's or service's website);
notices (hobby project aiming for enterprise quality, use at your own risk, work in
progress; unofficial, with how it connects: the vendor's service the way its app does,
or its public interface, or nothing for a local device, and "is a trademark" for a
single trademark; no warranty or liability); Use cases; Supported devices (Tested,
Likely to work, not tested) and Unsupported devices; Prerequisites; Installation
(between `<!-- ha-marketplace:exclude-start -->` and
`<!-- ha-marketplace:exclude-end -->`: Marketplace or HACS, with the two My Home
Assistant buttons and steps for both,
then Manual); Configuration; Configuration options; Supported functionality; Triggers,
Conditions, Actions if any (a `###` per item); Examples; Data updates; Load on
<service>, for `cloud_*` integrations (fixed read interval, minimum time between reads,
how to read less often); Security and privacy; Safety if any; Known limitations;
Troubleshooting (`### Symptom: ...` with cause and fix, then diagnostics and logs,
ending Reporting a problem); Removing the integration; Development (starting with the
how-it's-made statement); Acknowledgments if any; License and disclaimer.
Troubleshooting and Likely to work link CONTRIBUTING's Reporting guide. Standard text
for the notices, the how-it's-made statement, the install buttons and the license
section is in STANDARD.md 5.2, 5.6, 5.7 and 5.8. Style: Home Assistant's guide (American
English, serial comma, sentence case, bold UI with `>` between steps, "select", `-`
lists, no "e.g.", "i.e." or "etc."); for GitHub, no Liquid tags, and bold leads in the
notices, security bullets, license and changelog. The how-it's-made statement says "All
of the maintainer's code" and "an independent audit".

## Beyond Home Assistant's rules (section 6)

- Diagnostics: an `about` line, version, health summary, options in use and changed,
  entities with state, raw values (when it decodes device data); leave out credentials,
  tokens, full IDs (keep last four), serials, MACs, Wi-Fi names, owner names, locations;
  allowlist where possible.
- Logs: never secrets at any level (tested); IDs shortened; no emails.
- Repository and history: no real personal data; earlier private history never pushed;
  before going public, every commit passes the privacy check (gitleaks, the email rule,
  and the maintainer's private list of their own identifiers, each match reviewed);
  `.gitignore` excludes diagnostics downloads, traffic recordings, logs and secrets
  files.
- Security: `SECURITY.md` and private reporting on; fixed vulnerabilities published as
  GitHub security advisories; actions pinned to SHAs and kept current by Dependabot;
  the manifest's requirements, which Dependabot can't read, audited by the `dependencies`
  job in `tests.yml` (`scripts/check_requirements.py` and pip-audit) on every push and
  weekly, with a README line on how dependencies are kept current; a vulnerability fixed
  in a PATCH release, library first;
  read-only workflow permissions; CodeQL, Dependabot alerts, secret scanning with push
  protection; `main` protected with required checks, a code owner's approval
  (`.github/CODEOWNERS`: `* @jasonaward`), signed commits and conversation
  resolution; `v*` tags protected, releases immutable, a `release` environment needing
  the maintainer's approval; Dependabot updates proposed after a 7-day cooldown and
  merged by hand, never automatically; workflows read-only by default; hassfest pinned
  to its release tag and the HACS action (no current tag) to a dated commit, refreshed
  before each release; `standard.yml` and `release.yml` pin the same commit of the
  standard; the integration's requirements pinned exactly, a library's as ranges.
- Account security (6.2.7): passkeys or hardware keys (a spare), never SMS, for GitHub,
  PyPI and the email behind them; recovery codes offline; the email domain auto-renewed
  and registrar-locked; fine-grained tokens expiring within a year, none for PyPI;
  commits signed on hardware with vigilant mode; access reviewed quarterly.
- Review (6.7): every change by pull request; _should_ an AI reviewer from another model
  family, as comments, findings answered before merging; `REVIEW.md` is the checklist
  every reviewer works from (security, Home Assistant, resilience, tests, privacy).
- SBOM (4.3.1, _should_): the release attaches `sbom.cdx.json` from pip-audit, attested.
- Client libraries (6.4): code that talks to a device or service lives in `py<name>`,
  its own public repository, Apache 2.0, no Home Assistant imports, async with the
  caller's `aiohttp` session, fully typed (`py.typed`), its own changelog and tests,
  released to PyPI by CI with trusted publishing (a `pypi` environment) and
  attestations, as an sdist and a wheel with the license in its metadata; the
  integration pins it with `==` and lists its logger; a library change is released
  before the integration that needs it; the library's own dependencies are ranges
  (`aiohttp>=3.11`), never exact pins, with the lowest version tested.
- Benchmark (6.2.6): `scorecard.yml` runs OpenSSF Scorecard on push and weekly,
  publishing results and a README badge; each check below 10 is fixed or explained in
  the audit report.
- Resilience (6.5, when it talks to a device or service; the values are the project's,
  stated in the README and tested): every request has a time limit; failures back off to
  a stated limit, and failed sign-in starts re-authentication instead of retrying;
  requests don't overlap where the device can't take it; writes show once confirmed;
  unloading ends timers, tasks and connections, protecting anything that must finish.
- Testing (6.6): what each capability can change decides the tests: reads only, changes
  it can undo, or changes it can't undo. `docs/testing.md` lists each capability with
  that, its automated tests, its live-test steps, and what isn't tested and why; failure
  paths tested; parsers tested with Hypothesis (malformed input gives a valid result or
  the library's own error, never anything else); _should_ also test with recorded, redacted
  real responses. A live test, against the real device or service, before any version
  (betas included) whose change could affect it (what's sent, how and how often it talks
  to it, or a value used to decide what to send), on the maintainer's own device,
  account or subscription, never leaving equipment, an account or data unsafe or
  unrecoverable, and restoring what it changes. Not needed when nothing that runs
  changed, or for display-only values (estimates, predictions, statistics): those get
  automated tests with known inputs and expected results. Changes it can't undo are
  tested live only with a vendor's test account or sandbox, otherwise listed as not
  tested. Not possible or not wise (variant not owned, risk of damage, cost, a limited
  allowance, vendor terms): say so in the plan, list the variant as not tested, ship as
  a beta. _Should_: reachability and sign-in reported through Home Assistant's system
  health; a write test, run on demand only, behind a confirmed warning, that saves the
  state, makes each change, checks each is confirmed, and restores the state, even
  after a restart;
  a live-test script on the maintainer's computer (credentials from the environment or
  keyring, never the repository or CI); CI tests of the release package, upgrade and
  downgrade; and, for an interface the vendor doesn't support, a canary: the maintainer
  runs the current release in their own Home Assistant and is notified of its repair
  issues.
- Untested variants (6.8, when the test plan has an `## Untested variants` section):
  the test plan names the fields that identify a variant; the code reads them and lists
  tested variants, matching the README's `### Tested`; the
  library describes the expected fields, types and ranges, and every response from every
  variant is compared, logging each difference once per field per start, without private
  values, listing it in diagnostics, and raising a repair issue for a new one; untested
  variants are recognized and the user told how to help verify (differences in
  diagnostics, comparisons, "Variant report" form). The maintainer decides each move:
  one report matching the vendor's app with no unexplained difference makes it "Likely
  to work", naming the issue and date; only the maintainer's live test makes it
  "Tested"; conflicting reports leave it untested until the maintainer decides; a new
  firmware or version that's an identifying field is a new variant. Changes on an untested variant
  should stay off until the user turns on a warned option.
- Vendors: use only what the vendor's app already uses publicly; never vendor secret
  keys or bypassed protections; respond promptly to objections and stop publishing if
  asked; _should_ enforce a minimum time between requests whatever users or automations
  ask, stated in the README. "Where data goes" notes the vendor's own privacy policy
  governs its data use.
- Users' setups: entity IDs change only by opt-in; removed entities go after a stated
  grace period; whole numbers for settings set in whole units, one decimal for measured
  temperatures, whole watts; automatic migrations; vendor service changes raise one
  repair issue or warning; device pages show only identifiers known to be right.

## Repositories (section 7)

Lifecycle (7.2): created private; public once the privacy check and first audit pass
(the library first); maintained (weekly CI, Dependabot reviewed, new standard versions
adopted); no longer maintained (README says so, security reports still read); retired.
End of life (7.3): a final PATCH release whose changelog starts with **Action needed:**
(why, what to use instead, how to remove; `### Switching to <integration>` if Home
Assistant replaces it), a README notice at the top, issues and pull requests closed,
releases and tags kept, the repository archived (and its library once unused); no final
release when the code itself is the problem. Maintainer setup (7.4) is done in GitHub's
and PyPI's settings by the maintainer, never by an assistant.

Keeping up (7.5): tests daily on the newest release and beta, weekly on the next Python;
deprecations collected; the developer blog matched against imports; each finding an
issue labeled `keeping-up`; no automatic merges or changes; writing jobs isolated with
`issues: write` only. Reports (7.6): a weekly report and a private security report, as
issues in the private `maintainer` repository, assigned to the maintainer; read-only.
Check-in (7.7): closing the weekly report or any activity; reminders at 30, 45 and 60
days; at 90 a public "may not be maintained" notice without security details; at 180
the public advisory IDs of unfixed dependency vulnerabilities; any check-in clears them.
The standard's `maintainer/` folder is the template for that private repository.

Files:

`custom_components/<domain>/` (with `brand/`, `quality_scale.yaml`,
`translations/en.json`), `README.md`, `CHANGELOG.md`, `LICENSE` (Apache 2.0), `NOTICE`,
`SECURITY.md`, `CODE_OF_CONDUCT.md` (Contributor Covenant 3.0, contact `opensource@`),
`CONTRIBUTING.md` (Reporting section: bugs, untested variants and how to verify them,
security privately; AI-assisted contributions welcome if disclosed, same review),
`.github/pull_request_template.md`, `.github/dependabot.yml`, `hacs.json`,
`.github/ISSUE_TEMPLATE/` (bug form; a "Variant report" form when there can be
untested variants; blank issues off), `.github/workflows/` (`tests.yml`, `validate.yml`, `codeql.yml`,
`standard.yml`, `release.yml`, `scorecard.yml`, `keeping-up.yml`), `REVIEW.md`,
`requirements_test.txt` and `requirements_ci.txt` (pinned), `scripts/check_requirements.py`,
`scripts/ha_python.py`, `scripts/keeping_up.py`, `docs/audits/`, `docs/testing.md`,
`docs/exceptions.md` (if any), `docs/brand/`, `.gitignore`, `.standard-version` (the same
version as the commit `standard.yml` pins; the two change together).
