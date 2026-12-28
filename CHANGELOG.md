# Changelog

## 0.2.0 (2026-11-27)

- **Action needed:** (template: 2.6, 2.7, 4.3.1, 6.2.2, 6.2.4, 6.2.6, 7.1, 7.5, 8.3) run
  `copier update` for the workflows, `CODEOWNERS`, test tools, scripts, `hacs.json` keys, Dependabot
  settings and the pin to this version, and set the minimum Home Assistant version to
  2026.3.1 or later. (0.1.0 was never tagged, so no project runs its check.)
- **Action needed:** (template: 5.1, 5.2, 5.6, 5.7, 5.8, 6.6.1, 6.7.2, 6.8.4) bring in the
  README text and sections, the test plan, `REVIEW.md` and, where there can be untested
  variants, the "Variant report" form, and fill in each `TODO`.
- **Action needed:** (code: 2.1, 4.2, 7.1) list the two new quality-scale rules, put the
  changelog in the new format, and drop `strings.json`.
- **Action needed:** (code: 6.4) move the code that talks to a device or service into a
  library on PyPI.
- **Action needed:** (code: 5.5, 6.2.5, 6.5, 6.6.2, 6.6.3, 6.8.1, 6.8.2, 6.8.3) drop any
  polling-interval option, and build and test the behavior these rules describe: resilience
  and, where they apply, untested variants. The check finds a polling option, but can't
  tell whether the rest is done.
- **Action needed:** (settings: 6.2.3, 6.2.7, 7.4) do the maintainer's setup, with a
  code owner's approval required on `main`.
- **Home Assistant's rules first, read as written**: quality-scale claims hold against the
  rule's current text, not by a technicality, and `exempt` only under the rule's own
  exception; a rule a third-party library blocks stays `todo`. The few rules written for
  integrations in Home Assistant itself (`brands`, `strict-typing`, the documentation
  pages, coverage) are mapped to their custom-integration equivalents. Links point to
  Home Assistant's new contributor documentation.
- **Quality scale**: 54 rules, adding `docs-triggers` and `docs-conditions`.
- **Client libraries**: code that talks to a device or service lives in its own public
  `py<name>` repository, released to PyPI by CI with trusted publishing, as Home
  Assistant requires (`dependency-transparency`). This replaces 0.1.0's bundled libraries,
  which contradicted Home Assistant.
- **Manifest**: `loggers` names the requirements' loggers, as Home Assistant defines it.
- **Translations**: a complete `translations/en.json`; no `strings.json`, which Home
  Assistant doesn't use for custom integrations.
- **Polling**: no polling-interval option; _should_: a minimum time between requests to a
  vendor's cloud, whatever users or automations ask, stated in the README.
- **Marketplace**: Home Assistant 2026.11 builds HACS in as the Marketplace. Projects
  follow its publishing guides as well as HACS's; `render_readme` is dropped;
  `hide_default_branch` keeps unreleased code from being offered; _should_: manifest
  `categories`. The README's `### Marketplace or HACS` covers both, including betas and
  going back a version, with the Marketplace's labels taken from Home Assistant's
  frontend; the installation section is marked for the Marketplace to leave out.
- **Domain**: never one of Home Assistant's own integrations, checked by a test.
- **Tests**: Home Assistant's own `pytest-homeassistant` replaces the retired
  `pytest-homeassistant-custom-component` (kept only for minimum versions before 2026.11),
  installed with its `bluetooth` extra; the latest stable release is really tested;
  tests fail when Home Assistant reports a deprecated use by the project's code, through
  its frame helper or a deprecated constant's logger; CI tools and test requirements
  pinned, never alongside a package Home Assistant pins; above 95% line coverage per
  module on the minimum and the latest version, with only marked version code excluded.
- **Minimum Home Assistant version**: 2026.3.1 or later (2026.3 shows the `brand/` images,
  and the retired test package has no build for 2026.3.0), tested exactly, with a warning
  once it's more than 12 months old, and raised only by a planned MINOR release;
  chosen for reach and upkeep, no older than about 12 months and not under 3 months old
  unless a needed feature requires it, checking Home Assistant's analytics; code for older
  versions kept small, labeled and tested.
- **Releases**: started from the Actions tab, on the default branch only, one at a time,
  with a version newer than every earlier tag; every test, lint, type check, hassfest
  and HACS validation runs first; the release job runs in a protected `release`
  environment, and CI creates the tag and the release. Every release, betas included,
  follows an independent audit, kept in `docs/audits/<version>.md` with a fixed header
  and a verdict for every rule, and required by the release check, along with no `TODO`.
- **Repository settings**: protected `v*` tags, immutable releases and the `release`
  environment; hassfest and the HACS action, which have no current tags, pinned to dated
  commits and refreshed before each release.
- **Changelog**: bullets only; **Action needed:** is the first bullet, since it's shown as
  the update's release notes. The check takes those notes as the release workflow does,
  and fails if they'd be empty, cut short or include another version's entry.
- **README**: the introduction links the manufacturer's or service's website; the notices
  describe aims rather than claims, and the unofficial notice fits a service used like
  the app, a public interface, or a local device; the load section only for integrations
  that use a service; the minimum version in Prerequisites; triggers, conditions and
  actions in Home Assistant's order; troubleshooting as symptom, cause and fix; the
  statement on how it's made covers the maintainer's code, so contributors' code can be
  merged; deliberate differences from Home Assistant's page structure and style guide
  stated; no "e.g.", "i.e." or "etc.".
- **Commits**: the maintainer's noreply address only, with no co-author lines;
  contributors' and bots' commits keep their own.
- **Published means tagged**: a version, of a project or of this standard, is published
  when its tag exists, and can't change after that.
- **Device pages** show only identifiers known to be right.
- **Third audit**: a one-word trademark passes ("is a trademark"), with or without a
  connection sentence; the deprecation fixture listens from setup to teardown; the
  pull-request version check works in private repositories; hassfest is pinned to its
  release tag; the minimum-version job tests the exact minimum; build provenance uses
  `actions/attest`; the check requires read-only workflow permissions, the Marketplace
  markers, the same standard commit in both workflows, and an audit verdict for every
  rule by whole name and every section; UI wording sourced for both pre-release
  switches and the 48-hour updates of repositories added from a link.
- **Shared check** (`check/check_standard.py`) and a reusable workflow that runs it in
  each project's CI, from the same commit as the workflow, covering the maintainer's
  commits on the branch and, when releasing, the audit report. A pull request can't
  lower `.standard-version`.
- **Copier template** that creates a project meeting the standard, with a minimal working
  integration and tests; `copier update` brings in later template changes. This
  repository's CI checks that every test job of a generated project can install, and
  that a generated project's tests pass and catch a deprecated constant.
- **Scope**: the standard covers testing, maintenance and retirement, and the outcomes
  code must reach; where the right values depend on the device or service, the project
  states its own.
- **Exceptions**: _Applies when_ marks rules for some projects only; a must a project
  can't meet is recorded in `docs/exceptions.md`, as Permanent, Temporary or Adopting,
  with why it isn't met and the date the maintainer expects it, approved by the
  maintainer; the check turns excepted errors into notices, and each audit gives a
  verdict on every exception (`Keep`, `Change` or `Remove`, with evidence); privacy,
  security, identity, release safeguards, license, the adoption file, `CODEOWNERS` and
  Home Assistant's own rules can't be excepted.
- **Maintainer's approval**: `.github/CODEOWNERS` names the maintainer as the only owner
  of every file, and `main` requires a code owner's approval, so no one else's review,
  a reviewer app's included, can approve a change or an exception.
- **Resilience**: time limits on every request, back-off, no overlapping requests where
  the device can't take them, confirmed writes, and a clean unload, with values the
  project states.
- **Rules listed**: `RULES.md` lists every rule, whether it's a must or a should, and how
  it's verified, since passing the check doesn't mean every rule is met. Tests keep the
  list, references, examples and check in step with the standard's text.
- **Findings name their rule**: every message from the check ends with one rule, so an
  exception for any rule the check tests now works; before, most messages named none.
- **General by design**: nothing in the standard, template, check or skill is specific to
  one integration; what is goes in the project's own files.
- **Testing**: tests follow what each capability can change (reads only, changes it can
  undo, changes it can't undo). A test plan; failure paths tested; a live test before
  any version whose change could affect the device or service, recorded in the audit's
  `Live test:` line with the build's hash. _Should_: recorded responses, system health,
  an on-demand write test that restores what it changes, a live-test script,
  release-package tests, and a canary.
- **Untested variants**: the test plan names what identifies a variant; every response
  is compared with the expected shapes, with differences logged and raised as repair
  issues; owners verify with a "Variant report" form, which makes a variant "Likely to
  work", while only a live test makes it "Tested". _Should_: changes stay off on an
  untested variant until the user turns on a warned option.
- **Workbench**: every commit, amend, rebase and merge is pushed to a private
  workbench, with secrets and private identifiers refused, and unconfirmed or
  uncommitted work shown by `status.sh`.
- **Repositories**: a lifecycle from private to retired, an end-of-life process, and
  the maintainer's setup in GitHub and PyPI, which assistants never do.
- **Privacy check** defined: gitleaks, the email rule, and the maintainer's private list
  of their own identifiers, over every commit to be published.
- **Client libraries** declare their dependencies as ranges, never exact pins.
- **Keeping up with Home Assistant**: daily tests on the newest release and beta, the
  next Python weekly, deprecations and developer blog posts as issues; nothing merged or
  changed automatically.
- **Reports**: a weekly report and a private security report, in a private repository,
  assigned to the maintainer.
- **Maintainer check-in**: reminders after 30, 45 and 60 days without activity; a
  public notice at 90 days, with no security details.
- **Account security**: passkeys or hardware keys, signed commits, short-lived
  fine-grained tokens and a quarterly access review; it can't be excepted.
- **Review**: every change by pull request; an AI reviewer from another model family
  (_should_); `REVIEW.md`, the checklist every reviewer works from; the release
  environment needs the maintainer's approval.
- **Software bill of materials** (_should_): each release attaches an attested
  `sbom.cdx.json`.
- **Dependabot** waits 7 days before proposing a new version, and its pull requests are
  merged by hand, never automatically.
- **Maintainer repository**: `maintainer/` is the template for the private repository
  that runs the reports and the check-in.
- **Benchmark**: OpenSSF Scorecard runs on push and weekly, with a README badge; checks
  below 10 are fixed or explained in the audit.
- **Parsing tests**: code that decodes device or service data has property-based tests
  with Hypothesis.
- **Adopting in an existing project**: in one step or in stages, safety first, with
  `Adopting` exceptions in betas only.
- **AI coding assistants**: how to read the standard, the decisions left to the
  maintainer, and how to report.
- **Dependency vulnerabilities**: Dependabot doesn't read `manifest.json`, so a CI job
  audits the manifest's requirements with pip-audit on every push and weekly, failing on
  a known vulnerability and warning when a pinned requirement has a newer release; client
  libraries audit their own dependencies. The README says how dependencies are kept
  current, and that packages Home Assistant provides are updated with Home Assistant.

## 0.1.0 (2026-11-19)

- **First version** of the standard, in nine sections: why; Home Assistant and HACS
  first; identity and naming; versions, changelog and releases; README; beyond Home
  Assistant's rules (privacy, security, users' setups); repository files; checks and
  changes; sources.
- **Enterprise-quality aim, hobby terms**: stated first in the standard and in every
  README's notices: offered as is, used at your own risk.
- **Unofficial notice** says projects use a vendor's service the way its app does, may
  stop working, and may not be permitted by the vendor's terms; vendor objections are
  answered promptly.
- **Reporting guide** in `CONTRIBUTING.md` for bugs, new or untested models, and
  security.
- **Musts by default**: every rule is a must unless marked _should_.
- **Security**: Dependabot updates and alerts, secret scanning with push protection,
  required checks, security advisories for fixed vulnerabilities, weekly run against
  Home Assistant's beta.
- **Community**: Contributor Covenant 3.0, a pull request template, and a policy on
  AI-assisted contributions.
- **Opt-in and public**: applies only to projects with a `.standard-version` file.
- **Not a warranty**: the standard describes intended practices; public statements about
  quality, security and maintenance describe aims and process, not guarantees.
- **Home Assistant and HACS first**: their rules by reference, not restated. Quality
  scale aim Platinum, floor Gold for releases; coverage above 95% per module.
- **Versions**: Semantic Versioning in PEP 440 form; first release `0.1.0b1`; projects
  stay at `0.x` as work in progress.
- **README**: Home Assistant's integration page structure, standard text for notices,
  how it's made and maintained, install buttons, and license and disclaimer.
- **Broken releases and vendor service changes**: how each is handled.
- **Skill** `ha-integration-standards` summarizing the standard.
