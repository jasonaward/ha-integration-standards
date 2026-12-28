# Home Assistant integration standard

**Version 0.2.0** · Owner: [@jasonaward](https://github.com/jasonaward)

How a hobby Home Assistant integration that adopts this standard is documented, tested,
versioned, released, maintained and retired, and the outcomes its code must reach. How
the code reaches them is the project's choice: where the right values depend on the
device or service (timeouts, intervals, what to test against the real thing), the
standard sets the outcome and the project states its own values.

The standard is general: its rules, template, check and skill fit any integration that
adopts it, local or cloud, for a device or a service, whether it only reads and
calculates or also changes things. Nothing in them is specific to one integration or
product. What is specific to one (its device's or service's limits, what must never be
done to it, what a reviewer should watch for) goes in that project's own files: the
README, `docs/testing.md`, `REVIEW.md` and `docs/exceptions.md`.

This standard, throughout, describes how the maintainer intends to build and document
these projects. It isn't a warranty, guarantee or commitment to any user. The software is
provided under the Apache License 2.0, without warranty and without liability.

- Every rule is a **must**, enforced by the standard's checks where they can, unless it's
  marked _should_.
- A _should_ rule is expected; a project skips it only with the reason written in the
  repository (usually `quality_scale.yaml` or the README).
- Text marked _Standard text_ is used word for word, with only the `<placeholders>`
  filled in.
- A rule marked _Applies when_ binds only projects in that situation; a project it
  doesn't apply to needs no exception.
- A **must** rule that a project can't meet, or can't meet yet, is recorded as an
  exception (8.4). Some rules can't be excepted.
- A date in a rule ("in November 2026", "as of 2026.11") marks a fact that was true then
  and may have changed: check it before relying on it.

## 1. Why

**These projects aim for enterprise quality but remain hobby projects: offered as is, to
be used at your own risk.**

They're personal projects by a long-time software developer turned engineering leader,
built to learn when and how AI-assisted and AI-written code can be applied well, and to
keep evaluating it as the technology improves.

They aim for the bar of large-scale and critical systems: standards set and followed,
thorough testing, and security and privacy by design. Part of the purpose is to see
whether AI-written code can meet or exceed that bar, and what it takes to get there.

They're shared as custom repositories, installed through Home Assistant's Marketplace
(built in from Home Assistant 2026.11) or, on older versions, HACS. There's no plan to
submit them to Home Assistant or to the Marketplace's catalog; if that changes, a project
would go through their review process at the time.

**Opt-in.** The standard applies only to a project with a `.standard-version` file in its
repository, giving the version it follows. That file is the only record of adoption.
Other projects aren't bound by it and may borrow any part of it. A project stops
following it by removing the file and saying so in its README.

**Public**, so contributors can read the rules their changes are checked against, and so
public integration repositories can run its shared check.

## 2. Home Assistant, the Marketplace and HACS first

Home Assistant's own rules come first, including those of its Marketplace and of HACS,
which the Marketplace grew out of and shares its catalog, `hacs.json` and layout with.
This standard doesn't restate them and never contradicts them. Section 6 adds only what
they don't cover.

1. **Quality scale.** `custom_components/<domain>/quality_scale.yaml` lists every rule of
   Home Assistant's
   [integration quality scale](https://contributors.home-assistant.io/core/quality-scale/) (54 rules in November 2026)
   as `done`, `todo` or `exempt`, with a comment for each `todo` and `exempt`. A rule is
   `done` only when it's met as its current text reads, not by a technicality; an
   `exempt` rule meets the rule's own exception, which the comment names. A rule that a
   third-party library the project doesn't control prevents stays `todo`, and the
   comment names the library.
   - Floor: **Gold** for a release (a version without `b`); betas may have rules marked
     `todo`. _Should_: **Platinum**. A Gold rule that a third-party library prevents
     blocks releases until the library is fixed or replaced; betas can still ship.
   - Home Assistant gives custom integrations no tier and calls the rules
     [a good guide](https://contributors.home-assistant.io/core/quality-scale/tiers/#custom) for them. A few rules name a
     mechanism that only an integration in Home Assistant itself has; for those, the
     custom-integration equivalent below meets the rule:
     - `brands`: the `brand/` folder of
       [brand images for custom integrations](https://contributors.home-assistant.io/core/integrations/brands/#brand-images-for-custom-integrations)
       (2.5), in place of the brands repository.
     - `strict-typing`: `mypy --strict` passing in CI (2.6), in place of the
       `.strict-typing` file.
     - `docs-*` rules that ask for a page on home-assistant.io: the README sections in
       5.1, with each trigger, condition and action a `###` subsection.
     - `test-coverage`: the coverage gate in CI (2.6), in place of the review's coverage
       report.
2. **Documentation.** READMEs follow Home Assistant's
   [integration page structure](https://contributors.home-assistant.io/writing/reference/integration-page/) and
   [style guide](https://contributors.home-assistant.io/writing/reference/style/), adapted for GitHub as set out in
   section 5.
3. **Manifest.** `manifest.json` follows Home Assistant's
   [manifest rules](https://contributors.home-assistant.io/core/integrations/manifest/), with: `codeowners`
   `["@jasonaward"]`; `documentation` `https://github.com/jasonaward/ha-<domain>`;
   `issue_tracker` the same with `/issues`; `requirements` pinned exactly (`==`); and
   `loggers` naming the loggers of those requirements, as Home Assistant defines it.
4. **Marketplace and HACS.** The repository follows the Marketplace's
   [publishing guides](https://contributors.home-assistant.io/marketplace/) and HACS's
   [publishing requirements](https://hacs.xyz/docs/publish/start), including a
   repository description and issues turned on. The domain is never one of Home
   Assistant's own integrations, which a custom integration with that domain
   [replaces](https://contributors.home-assistant.io/marketplace/guides/integrations/#pick-a-domain-that-is-yours);
   a test checks it. In addition: topics include `home-assistant`, `hacs`,
   `home-assistant-integration` and the product; releases are zipped (`hacs.json`:
   `name`, `zip_release: true`, `filename: "<domain>.zip"`, `hide_default_branch: true`
   so only released, audited versions are offered, and `homeassistant` set to the
   minimum version, 7). _Should_: the manifest's `categories` names one to three
   [integration categories](https://contributors.home-assistant.io/core/integrations/categories/), which the HACS action
   checks.
5. **Brand images** follow Home Assistant's
   [brand image rules](https://contributors.home-assistant.io/core/integrations/brands/#brand-images-for-custom-integrations),
   in `custom_components/<domain>/brand/`, which Home Assistant shows from 2026.3:
   `icon.png` (256×256) and `icon@2x.png` (512×512). In addition: their `dark_`
   versions; never Home Assistant's own branded images or
   another company's logo, wordmark, product photo or colors; no text in the icon; SVG
   sources in `docs/brand/`. _Should_: a logo (`logo.png`, `logo@2x.png` and `dark_`
   versions), one flat style across all projects, and the logo's text in Inter.
6. **Tests and checks.** Home Assistant's `test-coverage` rule (above 95% line coverage
   in every module; branch coverage is reported, not gated), hassfest and HACS validation
   run in CI. In addition:
   - tests on the minimum Home Assistant version and on the latest stable release, with
     Home Assistant's own test package,
     [`pytest-homeassistant`](https://github.com/home-assistant/core/tree/dev/packages/pytest-homeassistant),
     at the matching version, installed with its `bluetooth` extra, which pins the
     libraries its fixtures patch. It exists from 2026.11; for a minimum before that, the
     retired `pytest-homeassistant-custom-component` build for that version is used, and
     the tests import helpers through one small shim that works with either. CI shows
     which versions it tested; the README claims no more than that;
   - tests fail when Home Assistant reports a deprecated use by the project's own code,
     whether through its frame helper or the logger of a deprecated constant, function
     or alias, and on a `DeprecationWarning` raised in the project's code;
   - the coverage gate runs on the minimum version and on the latest release;
   - `ruff check` with its security rules, `ruff format --check`, `mypy --strict`,
     CodeQL, and this standard's check (section 8);
   - CI tools (`ruff`, `mypy`, `pytest-cov`) pinned exactly in `requirements_ci.txt`, and
     what the tests need besides Home Assistant's test package in
     `requirements_test.txt`; neither has a package that Home Assistant or its test
     package pins itself, so each job can install.
7. **Minimum Home Assistant version.** Declared in `hacs.json` as `homeassistant`, where
   the Marketplace uses it to offer each user the newest release that supports their
   version, and in the README's Prerequisites. It's 2026.3.1 or later: 2026.3 is the first
   version that shows the `brand/` images (2.5), and the retired test package has no build
   for 2026.3.0, so CI couldn't test it. CI tests exactly the minimum. It's chosen for
   reach and upkeep:
   - _Should_: no older than about 12 months, and never a release less than 3 months old
     unless a needed feature requires it. The share of installations on each version, in
     [Home Assistant's analytics](https://analytics.home-assistant.io/), is checked when
     choosing.
   - Code that exists only for versions older than the latest is kept small, says in a
     comment which versions it's for, and runs in the tests on the minimum version. Code
     that runs on only some versions is marked `# pragma: no cover` with those versions,
     and nothing else is excluded from coverage except `if TYPE_CHECKING:` blocks, which
     never run. So coverage never measures that code: the tests on each version run it,
     and the audit checks it.
   - Raising it is a deliberate decision, never automatic: a MINOR version with an
     **Action needed:** note, since users below it stop being offered updates without
     being told. The shared check warns once the minimum is more than 12 months old, as
     a reminder to review it.

## 3. Identity and naming

1. GitHub owner **`jasonaward`**; every link and install address uses it.
2. Author **Jason Ward**: in copyright lines (`Copyright <year> Jason Ward and
   contributors`), the commit author name and package metadata.
3. Email: the maintainer's commits are authored and committed with GitHub's private
   noreply address, and carry no co-author lines or other email addresses; that the code
   is AI-written is stated in the README (5.6). The only public address is `opensource@`
   on the owner's domain (written `opensource@<owner domain>` here), used for package
   metadata, `SECURITY.md` and the code of conduct. No other address of the maintainer
   appears in any file or commit, and no other address appears in any file except where
   `NOTICE` credits adapted code. Commits by contributors and bots (Dependabot signs off
   its commits) keep their own addresses and lines.
4. Repository **`ha-<domain>`**, with hyphens in place of underscores: the domain
   `acme_heater` is in `ha-acme-heater`.
5. Integration name: the product's name as users know it, ending in **`(unofficial)`**
   when it's another company's product, for example "Acme Heater (unofficial)". The
   README title is that name followed by "for Home Assistant".
6. Other companies' names are used only to say what the integration works with.

## 4. Versions, changelog and releases

### 4.1 Versions

[Semantic Versioning 2.0.0](https://semver.org/), written in
[PEP 440](https://peps.python.org/pep-0440/) form, which Home Assistant, HACS and PyPI
all accept.

- Release `0.4.2`; beta `0.4.2b1`; git tag `v0.4.2b1`. Never `0.1.0-beta.1`; no alpha,
  release candidate, development or local versions.
- **Work in progress.** Projects stay at `0.x`, where Semantic Versioning allows anything
  to change; there's no `1.0.0`.
- **MINOR** (and PATCH back to 0): a new feature, entity, action, option or supported
  device; a raised minimum Home Assistant version; or anything users must act on, which
  the changelog marks **Action needed:**. **PATCH**: fixes, wording, translations,
  documentation.
- **Stages.** The first release is `0.1.0b1`. Each test build raises the beta number. A
  beta that worked is released unchanged without the suffix (`0.1.0b3` becomes `0.1.0`);
  the next beta starts from the next version (`0.2.0b1` or `0.1.1b1`).
- **One number.** `manifest.json` `version` and the changelog heading match; the tag
  adds `v`, which the Marketplace and HACS ignore when they compare versions (both use
  [AwesomeVersion](https://github.com/ludeeus/awesomeversion)). Each project versions
  independently, and so does each client library (6.4).
- A version is published when its tag exists. A published version is never reused,
  changed or lowered: the release workflow refuses a version that isn't newer than
  every earlier tag.
- **Adopting the standard in an existing project** (8.5). One not yet published for
  others restarts as a new repository at `0.1.0b1`, from one commit that meets the
  standard; its old repository becomes a private archive (`ha-<domain>-archive`). The
  maintainer's own installs are moved to the new repository by hand. A project already
  published adopts the standard in place, with its next version, in one step or in
  stages.

### 4.2 Changelog

`CHANGELOG.md`, newest first, headed `## 0.1.0b1 (2026-11-19, beta)` or
`## 0.2.0 (2027-01-10)`, with an optional `## Unreleased` at the top. Written for users,
as bullets only: one per change, starting with the bold name of the thing it affects (a
GitHub adaptation, 5.9). Anything users
must act on is a bullet starting with **Action needed:**, says what to do, and comes
first in its version's section: the Marketplace and HACS show the section as the
update's release notes. The release workflow takes those notes from the line starting
`## <version> (` up to the next other line starting `## `, even one in a comment or a
code block, so below that heading only older versions' headings start that way.

### 4.3 Releases

1. Every release is a published GitHub release, built by CI, never uploaded by hand. The
   release workflow is started by the maintainer from the Actions tab, on the default
   branch only, with the version, one run at a time. It checks that the version,
   manifest and changelog agree and that the version is newer than every earlier tag;
   runs every test job, lint, type check and coverage gate, hassfest, HACS validation and
   the standard's release check; then, in the `release` environment (6.2.3), builds
   `<domain>.zip`, attests its build provenance, creates the tag and the release, and
   attaches the zip. The release notes are that version's changelog section.
   _Should_ (_Applies when_ the manifest has requirements; with none, there's nothing to
   list): the release also attaches a software bill of materials, `sbom.cdx.json`
   (CycloneDX, written by pip-audit from the requirements resolved for the release),
   covered by the same attestation; it records what was resolved and tested, since
   Home Assistant chooses the versions of shared packages when it installs.
2. Betas are marked **pre-release**. The Marketplace offers them only to users who
   choose one under **Install another version** or turn on pre-releases for the
   repository, with **Include pre-releases** in the menu on the repository's own page or
   the **Pre-release** switch of its device, an entity that's disabled by default
   ([`marketplace/switch.py`](https://github.com/home-assistant/core/blob/2026.11.3/homeassistant/components/marketplace/switch.py)
   in Home Assistant 2026.11.3); it then offers a pre-release only while
   it's newer than the latest regular release
   ([releases guide](https://contributors.home-assistant.io/marketplace/guides/releases/),
   [Home Assistant frontend 20261028.8](https://github.com/home-assistant/frontend/blob/20261028.8/src/panels/marketplace/components/ha-marketplace-repository-overflow-menu.ts),
   which Home Assistant 2026.11.3 uses). HACS offers them only to users who turn on the
   repository's pre-release switch, also disabled by default
   ([HACS switch entities](https://hacs.xyz/docs/use/entities/switch)).
3. **A broken release** is fixed by a newer one as soon as possible. Users who added the
   repository from a link may see the fix only up to 48 hours later, when the
   Marketplace next checks GitHub
   ([releases guide](https://contributors.home-assistant.io/marketplace/guides/releases/)).
   Until then, the changelog marks the broken version and says how to go back: in the
   Marketplace, restore a backup taken before the update, which its install dialog
   recommends as "the safer way", or choose the previous version under **Install another
   version** (both from the same frontend); in HACS, **Redownload** and pick the previous
   version ([HACS updates](https://hacs.xyz/docs/use/update)).
4. **An audit before every release**, betas included. A reviewer independent of the
   author (a person, or an AI agent working without the author's context) checks the
   project against every quality-scale rule and every rule of this standard, each
   against its current text, with evidence for every verdict. Each finding is fixed or
   recorded as `todo` with its reason. The report is kept in `docs/audits/<version>.md`.
   It starts with the lines `Version:`, `Standard:`, `Date:`, `Reviewer:` (who or what
   reviewed it), `Context:` (what the reviewer was given) and `Live test:` (6.6.5: done,
   with the variant (6.8), the commit, the file tested and its SHA-256 hash (the
   release's `<domain>.zip` as CI built it, or the test build's zip, saying how it
   differs), date and result; not needed; or not possible; each with the reason, and
   never a serial number, device ID or account detail), then gives a verdict for every
   quality-scale rule by name, for every section of this standard and, in an
   `## Exceptions` section, for every exception (8.4). It checks each dated fact in the
   standard that the release relies on against its current source. A release's README
   has no `TODO` left. The standard's release check fails without these. _Should_: the
   audit runs in CI, started by the maintainer, never automatically on an outside pull
   request.

## 5. README

### 5.1 Sections

Headings in this order. Those marked _if applicable_ may be left out; the rest must be
present. Where a heading carries out a quality-scale rule, the rule is in brackets.
_Should_: no other `##` sections.

The order is Home Assistant's integration page structure, adapted for a GitHub README:
the notices, installation, load, security and privacy, safety, development,
acknowledgments and license sections are additions; the use cases are a section of
their own rather than part of the introduction; Home Assistant's optional "Community
notes" is left out; and each trigger, condition or action is a `###` subsection rather
than a separate page.

1. `# <Integration name> for Home Assistant`, then an introduction: what the product is,
   with a link to the manufacturer's or service's website, what the integration does, and
   how it connects (`docs-high-level-description`).
2. Notices block (5.2).
3. `## Use cases`: concrete examples (`docs-use-cases`).
4. `## Supported devices`, with `### Tested` and `### Likely to work, not tested`, then
   `## Unsupported devices` (5.3; `docs-supported-devices`).
5. `## Prerequisites`: an account, the device set up in the vendor's app, the minimum
   Home Assistant version (`docs-installation-instructions`).
6. `## Installation`: `### Marketplace or HACS`, starting with the install buttons
   (5.7), then the steps for the Marketplace (Home Assistant 2026.11 and later) and for
   HACS (earlier versions), including how to get betas; then `### Manual`; _if
   applicable_ `### Switching from <other integration>`.
7. `## Configuration`: setup steps and the values asked for
   (`docs-installation-parameters`).
8. `## Configuration options`: each option, its default and effect, plus
   re-authentication and, if the integration has it, reconfiguration
   (`docs-configuration-parameters`).
9. `## Supported functionality`: entities by platform, attributes, the device page
   (`docs-supported-functions`).
10. `## Triggers`, `## Conditions` and `## Actions`, _if applicable_, in that order, each
    item a `###` subsection with its fields and an example (`docs-triggers`,
    `docs-conditions`, `docs-actions`).
11. `## Examples`: automations in YAML (`docs-examples`).
12. `## Data updates`: how often, what triggers a read, what users see when the service is
    down (`docs-data-update`).
13. `## Load on <service>` (5.5), for integrations that use a service (`iot_class`
    starting with `cloud_`).
14. `## Security and privacy` (5.4).
15. `## Safety` _if applicable_, named after the equipment, for example "Heater safety",
    for equipment that can cause damage or injury when misused.
16. `## Known limitations` (`docs-known-limitations`).
17. `## Troubleshooting`: common problems as `### Symptom: <what the user sees>`, each
    saying what causes it and how to fix it; debug logging and diagnostics; and last,
    `### Reporting a problem`: ask for diagnostics and the device model, link the issue
    tracker and the reporting guide in `CONTRIBUTING.md`, and remind people to look over
    diagnostics before posting (`docs-troubleshooting`).
18. `## Removing the integration`: the steps, and what's left behind
    (`docs-removal-instructions`).
19. `## Development`: starting with how it's made and maintained (5.6), then how to run
    tests, lint and type checks.
20. `## Acknowledgments` _if applicable_.
21. `## License and disclaimer` (5.8).

### 5.2 Notices block

Under the introduction, as a quote block. The unofficial notice is left out for the
maintainer's own products. In it, `<How it connects>` is one of the two sentences
below for an integration that uses the company's service (`iot_class` starting with
`cloud_`), and is left out for a device reached only on the local network. For a single
trademark, "are trademarks" becomes "is a trademark".

> _Standard text_
>
> ```markdown
> > **Hobby project, aiming for enterprise quality (<version>).** It aims to be built and
> > tested to a professional standard, but it's a personal project, offered as is: use it
> > at your own risk.
> > It's a work in progress, and an update may change entities or settings; check the
> > changelog before updating. <What it's used with, for example "It's used with the
> > maintainer's own heater.">
> >
> > **Unofficial.** Not affiliated with, endorsed by, or supported by <Company>.
> > <How it connects> <Trademarks> are trademarks of <Company>, used here only to say
> > which <device> this works with.
> >
> > **No warranty, no liability.** Provided "as is" under the Apache License 2.0. You use
> > it at your own risk; the authors aren't liable for any damage to equipment, property,
> > or anything else. See [License and disclaimer](#license-and-disclaimer).
> ```

For a service used the way the company's app uses it:

> _Standard text_
>
> ```markdown
> It uses <Company>'s service the way <Company>'s app does, not through an official or
> public interface, so it can stop working whenever <Company> changes that service.
> Using it may not be permitted by <Company>'s terms of service; you're responsible for
> your use of your own account.
> ```

For a service's public interface:

> _Standard text_
>
> ```markdown
> It uses <Company>'s public interface, so it can stop working whenever <Company>
> changes it. You're responsible for your use of your own account under <Company>'s
> terms of service.
> ```

### 5.3 Supported and unsupported devices

- `### Tested`: the exact models (and sizes or firmware where it matters) the maintainer
  uses.
- `### Likely to work, not tested`: each with the reason, for example "the same device
  type in the vendor's app", and an invitation to report results, linking the reporting
  guide in `CONTRIBUTING.md`.
- `## Unsupported devices`: what people might expect to work and doesn't, and what to
  use instead.

### 5.4 Security and privacy

Bullets with these bold leads (a GitHub adaptation, 5.9), describing what the
integration does. Where a statement
is checked by tests (for example, that passwords aren't logged), it's stated as fact;
otherwise it's stated as what the integration is designed to do.

- **What's stored**: credentials and where; what's kept only in memory; a reminder to
  protect backups.
- **Where data goes**: every service contacted, and that nothing is sent elsewhere (no
  analytics, no telemetry), if that's so. For a vendor's service, add: "What <Company>
  does with data it receives is governed by its own privacy policy, as when using its
  app; this integration doesn't control or know it."
- **What it can change**: every kind of change it can make, and what it doesn't change.
- **Effect on the vendor's app**, _if applicable_.
- **Logs** and **Diagnostics**: what's left out, and to look diagnostics over before
  posting them.
- **Code**: dependencies, how releases are built, and a link to `SECURITY.md`.

### 5.5 Load on the service

The project's own policy, chosen for its service: the read interval, which the project
sets and users can't (Home Assistant's `appropriate-polling`); the minimum time between
reads however many are requested (6.2.5); how users can read less often (turn off the
integration's polling and use an automation); what happens on errors; and limits on any
heavier requests.

### 5.6 How it's made and maintained

The Development section starts with this statement. For a project where the maintainer
also writes code, or where contributors' code is merged, its first sentence is "This
integration is developed with AI assistance, as part of learning when and how
AI-assisted code can be applied well, and of evaluating it as the technology improves."

> _Standard text_
>
> ```markdown
> All of the maintainer's code in this integration is written by AI, as part of learning
> when and how AI-written code can be applied well, and of evaluating it as the
> technology improves.
> The maintainer directs the work and makes the design decisions. Changes go through a
> lengthy, iterative process of testing, verification, and validation, with real devices
> where applicable and with accounts and services the maintainer uses. Before each
> release, an independent audit checks it against Home Assistant's
> integration quality scale and the maintainer's
> [integration standard](https://github.com/jasonaward/ha-integration-standards),
> alongside automated security scanning.
>
> It's maintained as well as possible while the maintainer uses these devices and
> services, and updated as needed to keep it working; if that changes, this README will
> say so. Contributions are welcome: bug reports, ideas, and pull requests in the
> [issue tracker](https://github.com/jasonaward/ha-<domain>/issues), and security
> concerns through [private reporting](SECURITY.md). All of the code is open for anyone
> to evaluate.
>
> This describes the maintainer's aims and process, not a guarantee; see
> [License and disclaimer](#license-and-disclaimer).
> ```

If the maintainer stops maintaining a project, the second paragraph is replaced with
"This integration is no longer actively maintained." and, if so, "Pull requests are still
reviewed." A project retired completely follows 7.3.

### 5.7 Install buttons

The Marketplace or HACS steps start with two [My Home Assistant](https://my.home-assistant.io/)
buttons, followed by numbered steps for users without them. The first button opens the
repository in the Marketplace or HACS, whichever the user has.
_Should_: no other badges. The `## Installation` section is between
`<!-- ha-marketplace:exclude-start -->` and `<!-- ha-marketplace:exclude-end -->`, which
the Marketplace [leaves out](https://contributors.home-assistant.io/marketplace/reference/repository-structure/) from Home
Assistant 2026.12, since it shows its own install button.

> _Standard text_
>
> ```markdown
> [![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jasonaward&repository=ha-<domain>&category=integration)
>
> [![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=<domain>)
> ```

### 5.8 License and disclaimer

> _Standard text_
>
> ```markdown
> ## License and disclaimer
>
> Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for
> attributions.
>
> **No warranty.** This software is provided "AS IS", without warranties or conditions of
> any kind, express or implied, including fitness for a particular purpose.
>
> **No liability.** In no event shall the authors or contributors be liable for any
> damages (including damage to <equipment>, property, or any other loss) arising from
> using or being unable to use this software, even if advised of the possibility of such
> damage. See sections 7 and 8 of the license.
>
> <Trademarks> are trademarks of <Company>. This project is not affiliated with,
> endorsed by, or supported by <Company>. Don't contact <Company> support about it.
> ```

The last paragraph is left out for the maintainer's own products.

### 5.9 Writing style

Home Assistant's style guide applies to the README, changelog, `docs/` and all
user-facing text. In particular: American English; serial comma; sentence-style
capitalization; UI elements in **bold** with `>` between menu steps; "select", not
"click"; `backticks` for file names, entity IDs and values; `-` for lists; lists over
tables; no "e.g.", "i.e.", "etc." or "etcetera". Adapted for GitHub: no Liquid tags or
other site-only syntax, which GitHub doesn't render; and the bold leads of the notices,
the security bullets, the license and the changelog, which stand in for the headings
and callouts of Home Assistant's site, though its style guide keeps bold for UI
elements. Statements about quality, security or maintenance describe aims
and process, not guarantees, and every statement of fact is backed by code, a test or a
source. Examples use made-up values only.

## 6. Beyond Home Assistant's rules

### 6.1 Privacy

1. **Diagnostics** start with an `about` line saying what's left out and to look it over
   before posting, then include: the integration version; a health summary (status, last
   success, last error, failures in a row, update interval, timings); the options in use
   and which were changed; each device's entities with their state; and, _applies when_
   the integration decodes data from a device or service, raw values with unknown fields
   listed.
2. Diagnostics leave out email, usernames, passwords, tokens, keys, full device IDs (the
   last four characters are kept), serial numbers, MAC addresses, Wi-Fi names, account or
   owner names, addresses and coordinates, using an allowlist where possible.
3. **Logs** never contain passwords, tokens, keys or credentials at any level, checked by
   a test that runs sign-in and requests with debug logging on. Device IDs are shortened;
   emails aren't logged. _Should_: debug lines say what was requested, the result and how
   long it took.
4. **Repository and history** contain no real personal data: emails, device IDs, serial
   numbers, MAC addresses, Wi-Fi names, names, addresses or coordinates. Tests and
   examples use made-up values. No recordings of network traffic, and no instructions for
   intercepting a vendor's app. Before a repository goes public, its whole history passes
   the privacy check; earlier private history is never pushed to it.
   - **The privacy check** has three parts, all over every commit to be published:
     [gitleaks](https://github.com/gitleaks/gitleaks) for secrets; the shared check's
     email rule (3.3); and a search for the maintainer's own real identifiers (device IDs,
     serial numbers, MAC addresses, account and Wi-Fi names), kept in a private list
     outside every repository, since only the maintainer knows them. Every match is
     looked at by the maintainer, and the history is rewritten or restarted (4.1) before
     it goes public.
5. `.gitignore` excludes `answers.json`, `config_entry-*.json`, `*.har`, `*.flow`,
   `*.pcap`, `*.log`, `secrets.yaml` and `.env`.

### 6.2 Security

1. `SECURITY.md` says how to report a vulnerability privately (GitHub's **Report a
   vulnerability**), when to expect a reply, what's in and out of scope, and what never
   to post. Private vulnerability reporting is turned on. After a vulnerability is fixed,
   it's published as a GitHub security advisory and noted in the changelog.
2. Workflow actions are pinned to full commit SHAs, kept current by Dependabot version
   updates for actions and Python dependencies. An action with no current release tag
   (the HACS action, whose last tag is from 2022) is pinned to a branch commit with its
   date in a comment, and refreshed by hand before each release. Workflows have
   read-only permissions by default, with each job asking only for what it needs.
3. Repository settings: CodeQL scanning, Dependabot alerts, and secret scanning with push
   protection are on. `main` is protected: no force pushes or deletion, and pull requests
   must pass the required checks and have the maintainer's approval, as code owner,
   before merging. Tags `v*` are protected from deletion
   and updates, releases are immutable, and a `release` environment, limited to the
   default branch and requiring the maintainer's approval, runs the release job.
   Commits to `main` must be signed.
4. **Dependencies:** as few as possible. The integration pins its `requirements` exactly;
   a client library declares ranges (6.4.6). Code that talks to a device
   or service is a client library (6.4), never part of the integration. Test-only
   dependencies and CI tools go in `requirements_test.txt` and `requirements_ci.txt`
   (2.6). Each kind is kept current and checked for known vulnerabilities as follows,
   and the README's Security and privacy section says so in a line:
   - **Actions and the requirements files:** Dependabot version updates (pull requests,
     tested by CI, proposed 7 days after a version is released so a malicious release is
     usually caught first, and merged by the maintainer, never automatically) and
     Dependabot alerts, whose security updates aren't delayed.
   - **The manifest's `requirements`:** Dependabot doesn't read `manifest.json`
     ([supported files](https://docs.github.com/en/code-security/reference/supply-chain-security/dependency-graph-supported-package-ecosystems)),
     so a CI job on every push and weekly writes them out and runs
     [pip-audit](https://pypi.org/project/pip-audit/) on them and everything they
     install, against the Python Packaging Advisory Database. A known vulnerability
     fails the job, and so a release; a newer release of a pinned requirement is a
     warning, since updating it is a release.
   - **A client library (6.4)** runs the same audit on its own dependencies.
   - **Packages Home Assistant provides** (aiohttp and the like) run at Home Assistant's
     versions, not the project's: their fixes reach users through Home Assistant
     updates.
   - **A vulnerability in the project or its library** is fixed in a PATCH release as
     soon as possible, the library first, and published as an advisory (6.2.1).
5. **Vendors.** A project uses only what a vendor's own app already uses publicly
   (addresses, identifiers); it never includes a vendor's secret keys or bypasses
   protections. If a vendor objects to a project, the maintainer responds promptly and,
   if asked, stops publishing it. _Should_: an integration that uses a vendor's cloud
   enforces a minimum time between requests, whatever users or automations ask for, and
   the README's load section (5.5) states it.

6. **Benchmark.** A `scorecard.yml` workflow runs [OpenSSF
   Scorecard](https://github.com/ossf/scorecard-action) on every push to the default
   branch and weekly, publishes its results, and the README shows its badge on the line
   after its title. Scorecard grades practices, not code, and some of its checks can't
   reach 10 for a one-person project (Code-Review, Contributors): each check below 10 is
   either fixed or explained in the audit report (4.3.4). The job uses only the actions
   Scorecard allows when publishing.

7. **Account security.** The accounts that can change a project are protected:
   - GitHub, PyPI and the email account behind them use passkeys or hardware security
     keys (a spare kept apart), never SMS; recovery codes are kept offline.
   - The domain of the public email address renews automatically and is locked at its
     registrar, since whoever controls it can reset the accounts.
   - No long-lived tokens: fine-grained tokens only, each expiring within a year; PyPI
     publishes only through trusted publishing, so it has no API tokens.
   - Commits are signed with a key on hardware, and GitHub's vigilant mode is on, so
     anything not signed by the maintainer shows as unverified.
   - Sessions, SSH and signing keys, tokens, authorized apps, collaborators, deploy keys
     and webhooks are reviewed every quarter; the weekly security report (7.6) flags
     changes to the repository-level ones.
   - The maintainer's computer has disk encryption, current updates and a password
     manager.

### 6.3 Users' setups

1. Entity IDs never change on their own; a rename that changes one is opt-in, and says
   which automations and scripts use the old ID.
2. Entities removed on the device are removed after a grace period the README states.
3. _Should_: display precision of whole numbers for values set in whole units (a
   setting of 45 °F shows 45), one decimal for measured temperatures, and whole watts for
   power.
4. Config entry and option changes are migrated automatically, never by asking users to
   set up again. A removed option is still read, and dropped on migration.
5. **Vendor service changes.** For a cloud service, an unexpected response raises a repair
   issue or a single warning, not repeated errors, and the README's known limitations say
   the service may change without notice.
6. Device pages show only identifiers known to be right: a value the vendor reports but
   that doesn't match the device (for example a MAC address that isn't the network
   interface's) is left out.

### 6.4 Client libraries

_Applies when_ the integration talks to a device or service. That code lives in a
client library, as Home Assistant
[requires](https://contributors.home-assistant.io/core/integrations/api-library/) and its `dependency-transparency` rule
checks:

1. Its own public repository, `py<name>` (for example `pyacme`), owned by
   `jasonaward`, under the Apache License 2.0, with issues turned on.
2. No Home Assistant imports; asynchronous, accepting the caller's `aiohttp` session
   (`async-dependency`, `inject-websession`); fully typed, with a `py.typed` marker
   (`strict-typing`).
3. Versioned as in 4.1, with its own changelog; each version is a tagged release,
   published to PyPI by CI with trusted publishing (in a `pypi` environment) and build
   attestations, as a source distribution and a wheel, with its license in the package
   metadata; never uploaded by hand.
4. Its own tests, coverage, `ruff`, `mypy --strict`, CodeQL and Dependabot, as in
   section 2 and 6.2, and the privacy rules of 6.1.
5. The integration pins it exactly in `requirements` and names its logger in `loggers`.
   A library change the integration needs is released first.
6. **Its dependencies are ranges, never exact pins** (for example `aiohttp>=3.11`), since
   Home Assistant installs its own versions of shared packages and an exact pin can
   stop the integration installing. The lowest version of each range is the lowest the
   library's tests have run on, and the integration's tests on its minimum Home
   Assistant version run the library with Home Assistant's versions.
7. **Its parsers have property-based tests** (6.6.3), in its own CI.

The shared check covers integrations, not libraries; a library's audit checks these
rules.

### 6.5 Resilience

_Applies when_ the integration talks to a device or service. These are outcomes; the
values are the project's, chosen for its device or service, stated in the README's
`## Data updates` and `## Load on <service>` sections, and checked by tests.

1. **Every request has a time limit.** Nothing waits on a device or service forever,
   including sign-in and connections kept open.
2. **Failures back off.** Repeated failures wait longer between attempts, up to a stated
   limit; there are no tight retry loops. Failed sign-in doesn't retry: it starts
   re-authentication (Home Assistant's `reauthentication-flow`).
3. **Requests don't overlap** where the device or service can't take that: a read asked
   for while one is running waits for it or joins it, and a write never runs alongside
   a read that could overwrite it.
4. **Writes are confirmed.** A change shows in Home Assistant once the device or service
   confirms it, by its reply or by reading it back; a change that fails says so (Home
   Assistant's `action-exceptions`) and leaves the old state showing.
5. **Unloading ends everything.** Timers, background tasks and connections stop when the
   entry is unloaded or Home Assistant stops, within a bounded time; anything that must
   finish (such as ending a running program) is protected from cancellation.

### 6.6 Testing

Home Assistant's rules and 2.6 set the automated tests. In addition, what an integration
can change decides which of the tests below apply. The test plan says, for each
capability, which of these it is:

- **Reads only**: it reads, calculates or shows, and sends nothing that changes anything
  (sensors from a service, estimates, statistics, predictions).
- **Changes it can undo**: it sends commands or settings that can be put back as they
  were (switching something, a setpoint, a schedule).
- **Changes it can't undo**: it sends a message, places an order, spends money, uses up a
  limited allowance or deletes data.

1. **A test plan**, `docs/testing.md`, lists each capability (setup, re-authentication,
   each platform and entity, each action, options, data updates, errors, removal) with
   what it can change, the automated tests that cover it, the steps for testing it
   against the real device or service, and anything that isn't tested and why. It
   changes with the code.
2. **Failure paths are tested**, not only success: the device or service unreachable,
   timing out, rejecting credentials and returning something unexpected, and each
   outcome of 6.5.
3. **Parsing is tested with generated input.** Code that decodes data from a device or
   service (the client library's parsers, and any decoding in the integration) has
   property-based tests ([Hypothesis](https://hypothesis.readthedocs.io/)) that feed it
   malformed, truncated, oversized and unexpected values, and check that it either
   returns a valid result or raises the library's own documented error, never anything
   else; where data is also encoded, that decoding what was encoded gives it back.
4. **Recorded responses.** _Should_ (_Applies when_ the integration talks to a device or
   service): tests also use real responses from each tested variant (6.8), recorded once
   and redacted (6.1), so a change in what the device or service sends, or in how it's
   read, shows as a failing test.
5. **Live test.** A version whose changes, since the last version tested live, could
   affect the device or service is tested against the real device or service before
   release, betas included. That's a change to what's sent (commands, settings,
   messages), to how the integration or its library talks to it (sign-in, connections,
   how often and when it asks), or to a value the integration uses to decide what to
   send. The test follows the plan, uses a device, account or subscription the
   maintainer owns, and runs the build being released or a test build that differs only
   in bundling the library (never published); the audit names which, by its hash
   (4.3.4). It never leaves equipment, an account or data in an unsafe or unrecoverable
   state, and restores anything it changes; if a restore fails, it stops and says what
   is left to put back by hand.
   - **Not needed** when nothing that runs has changed (documentation, CI, tests), or
     when the change only affects what's shown: an estimate, prediction, statistic or
     other value worked out from what's read, which nothing sends back. Those are tested
     by automated tests with known inputs and expected results, edge cases included.
     _Should_: a change to how values are read or decoded is compared with the vendor's
     own app or website.
   - **Changes it can't undo** are tested live only with a test account or sandbox the
     vendor provides for that purpose; otherwise the plan lists them under "Not tested,
     and why".
   - **Not possible or not wise** when the maintainer doesn't have the variant, or the
     test could damage equipment, cost money, use up a limited allowance, or break a
     vendor's terms or limits. The plan says so; the variant is listed under
     `### Likely to work, not tested` (5.3); and the change ships first as a beta.
6. **System health.** _Should_ (_Applies when_ the integration talks to a device or
   service): the integration reports, through Home Assistant's system health, whether
   the device or service can be reached and whether sign-in works, so the answer is on
   Home Assistant's System information page, where users and maintainers look first.
7. **Write test.** _Should_ (_Applies when_ the integration has changes it can undo): an
   action, run only on demand and never on a schedule, after the user confirms a warning
   saying what it will change. It saves the current state, makes each kind of change the
   integration supports, checks that the device or service confirms each one, and
   restores the saved state. The saved state is stored, so a restart or failure partway
   through restores it at the next start, and the user is told if it can't be restored.
   It never makes a change it can't undo.
8. **Live-test script.** _Should_ (_Applies when_ 6.6.5 does): the live test's steps that
   can be automated run from a script in `scripts/` on the maintainer's own computer,
   with the maintainer's credentials from the environment or the system keyring, never
   from a file in the repository and never in CI. It checks that setup and reads work
   and that no differences from the known shapes (6.8.2) were found, runs the write
   test only when asked, prompts for the steps that need a person (such as comparing
   with the vendor's app), and writes a report of each step's result without private
   data, which the audit cites.
9. **The release package is tested.** _Should_: CI installs the built release package
   into a clean Home Assistant, on the minimum and latest versions, and sets the
   integration up against a simulated device or service. It also upgrades from the
   previous release, with that release's config entries, options and entity registry,
   and checks that nothing is lost (6.3); and downgrades, where 6.3 says that's
   supported.
10. **Canary.** _Should_ (_Applies when_ the integration relies on an interface the
    vendor doesn't document or support): the maintainer runs the current release in
    their own Home Assistant and is notified of its repair issues, so a change by the
    vendor (a failure, or a difference from the known shapes, 6.8.2) is found before
    users report it. Anything the integration rarely uses on its own, and that's safe
    to read on a schedule, is listed in the test plan with how it's checked.
11. The audit report records the live test (4.3.4).

### 6.7 Review

Every change reaches `main` through a pull request, and every pull request is reviewed
before it's merged; the release audit (4.3.4) reviews the whole project before each
release.

1. **Automated review.** _Should_: an AI reviewer from a different model family than the
   one that wrote the code reviews each pull request, as comments. Its findings, like any
   reviewer's, are answered before merging ("Require conversation resolution before
   merging" is on). It has read access to code and write access only to pull request
   comments, never to contents, and doesn't run with secrets on pull requests from forks.
2. **`REVIEW.md`** in the repository is the checklist every reviewer, person or AI,
   works from, so one file guides any tool: security (secrets in logs, TLS verification,
   unsafe parsing, injection); Home Assistant (no blocking calls in the event loop,
   stable unique IDs, translations, Home Assistant's own review guide); resilience
   (6.5); tests for every change of behavior (6.6); privacy (6.1). It asks for problems
   with their severity, not approval.
3. _Should_: the maintainer records, in each pull request, which review findings were
   real, so the reviewers' value is measured over time.

### 6.8 Untested variants

_Applies when_ users may have a variant the maintainer hasn't tested: another model,
hardware revision or firmware of a device; another version, region, plan or account
type of a service. The test plan's `## Untested variants` section says that it applies,
and the check goes by it.

1. **Known variants.** The test plan names the fields that identify a variant (for
   example model, hardware revision, firmware, API version or plan), as the device or
   service reports them. The code reads those fields and lists the variants that have
   been tested, and the README's `### Tested` (5.3) lists the same ones.
2. **Known shapes.** The client library describes what it expects from the device or
   service: the fields, their types and their ranges. Every response, from every
   variant, tested or not, is compared with that description, all the time. A missing
   field, a new one, a different type or a value out of range is logged once per field
   per start, at warning level, without the value where the value could be private
   (6.1), and listed in diagnostics. A difference not seen before also raises a repair
   issue, once, so whoever runs the integration is told. The integration keeps working
   with what it understands (6.5).
3. **Recognized.** An untested variant is recognized at setup and whenever it changes
   (a firmware or version update), and the user is told, for example with a repair
   issue, what hasn't been tested and how to help verify it.
4. **Verification.** The owner of an untested variant is guided through verifying it:
   the differences listed in diagnostics, the comparisons with the vendor's app or
   website listed in `CONTRIBUTING.md`, and a "Variant report" issue template that asks
   for the variant's identifying fields, the results and diagnostics (already redacted,
   6.1). The maintainer decides each move, and records it in the changelog:
   - **Likely to work, not tested** (5.3): one report whose values match the vendor's
     app or website, with no difference from the known shapes (6.8.2) left unexplained.
     The README entry names the report's issue number and date.
   - **Tested**: only after the maintainer's own live test (6.6.5).
   - **Conflicting reports**: the variant stays untested, with a note in the README,
     until the maintainer has decided between them and said why in the issue.
   - **A new firmware or version**: where firmware or version is one of the identifying
     fields (6.8.1), it's a new variant; earlier evidence doesn't carry over unless the
     maintainer says why it still holds.
5. **Changes on untested variants.** _Should_ (_Applies when_ the integration changes
   anything): on an untested variant, changes are off until the user turns on an
   option whose description warns that the variant hasn't been tested and what could go
   wrong. Reading isn't affected, and tested variants have no such option.

## 7. Repositories

### 7.1 Files

| Path | Contents |
|---|---|
| `custom_components/<domain>/` | The integration (section 2), with `brand/`, `quality_scale.yaml` and a complete `translations/en.json`. No `strings.json`: Home Assistant doesn't use it for custom integrations. |
| `README.md`, `CHANGELOG.md` | Sections 4.2 and 5. |
| `LICENSE` | The Apache License 2.0, unmodified. |
| `NOTICE` | The project name; `Copyright <year> Jason Ward and contributors`; the "AS IS" and no-liability lines; credit for adapted code (project, link, license, file); the trademark paragraph where it applies; and that the brand images are original. |
| `SECURITY.md` | Section 6.2. |
| `CONTRIBUTING.md` | A **Reporting** section (below); how to set up, test and lint; the rules that matter most (no secrets in logs, no new dependencies without discussion, be gentle with the service, user-facing text in `translations/en.json`, a changelog line); that contributions are licensed under the Apache License 2.0. |
| `hacs.json` | Section 2. |
| `CODE_OF_CONDUCT.md` | The [Contributor Covenant 3.0](https://www.contributor-covenant.org/), with `opensource@<owner domain>` as the reporting contact and its enforcement section written for a single maintainer, who is the community moderator. |
| `.github/CODEOWNERS` | The maintainer as the only owner of every file, so that a change needs the maintainer's review (7.4). |
| `.github/pull_request_template.md` | A short checklist: tests added or updated, a changelog line, no secrets or personal data, AI assistance disclosed, the standard followed. |
| `.github/dependabot.yml` | Version updates for GitHub Actions and Python dependencies (section 6.2). |
| `.github/ISSUE_TEMPLATE/` | A bug report form (Home Assistant version, integration version, device model and firmware, what happened, diagnostics, a privacy reminder); when there can be untested variants (6.8), a "Variant report" form; and `config.yml` turning off blank issues and linking to private security reporting. |
| `.github/workflows/` | `tests.yml`, `validate.yml` (hassfest and HACS), `codeql.yml`, `standard.yml` (the standard's check), `release.yml`, `scorecard.yml` and `keeping-up.yml` (sections 2, 4.3, 6.2.6, 7.5 and 8). |
| `REVIEW.md` | The review checklist (6.7). |
| `requirements_test.txt`, `requirements_ci.txt` | What the tests need, and CI tools, pinned exactly (2.6, 6.2.4). |
| `scripts/check_requirements.py` | Writes out the manifest's requirements for the audit, and warns when one has a newer release (6.2.4). |
| `scripts/ha_python.py`, `scripts/keeping_up.py` | The Python version Home Assistant requires, and the keeping-up findings and issues (7.5). |
| `docs/audits/` | The audit report for each release, `<version>.md` (4.3.4). |
| `docs/testing.md` | The test plan (6.6). |
| `docs/exceptions.md` | _Applies when_ the project has exceptions (8.4). |
| `docs/brand/` | SVG sources for the brand images. |
| `.gitignore` | Section 6.1. |
| `.standard-version` | The version of this standard the project follows. |

The **Reporting** section of `CONTRIBUTING.md` covers:

- **Bugs**: the bug report form, with diagnostics and, if asked, debug logs (how to turn
  them on and what to remove before posting).
- **An untested variant** (6.8): the steps to verify it (the differences listed in
  diagnostics, the values to compare with the vendor's app or website), and
  the "Variant report" form.
- **Security**: private reporting only (`SECURITY.md`), never a public issue.

It also states the policy on AI-assisted contributions: they're welcome; say so in the
pull request; the contributor is responsible for what they submit and must understand
it; and it gets the same review and tests as any other change.

Code adapted from other projects must have a compatible license and be credited in
`NOTICE`, the README's Acknowledgments and a comment at the top of the file.

### 7.2 Lifecycle

1. **Created private**, from the template (new projects) or by adoption (8.5), with the
   setup in 7.4 done before it goes public.
2. **Goes public** once its history passes the privacy check (6.1.4) and its first audit
   is done. A client library goes public first, since the integration needs it on PyPI.
3. **Maintained**: CI runs daily (7.5); Dependabot pull requests are reviewed and merged
   by the maintainer when their checks pass, never automatically; new versions of this
   standard are adopted (8.3); the minimum Home Assistant version is reviewed when the
   check warns (2.7).
4. **No longer maintained**: the README says so (5.6). Security reports are still read;
   whether a fix follows is up to the maintainer, and `SECURITY.md` says so.
5. **Retired** (7.3).

### 7.3 End of life

A project is retired when its maintainer stops using the device or service, the vendor
shuts down or changes the service so the integration can't work, the vendor asks
(6.2.5), a Home Assistant integration replaces it, or a security problem can't be fixed.

1. **A final release**, a PATCH, whose changelog starts with an **Action needed:** bullet
   saying the integration is retired, why, what to use instead if anything, and how to
   remove it (5.1, `## Removing the integration`). When a Home Assistant integration
   replaces it, a `### Switching to <integration>` subsection says how to move, keeping
   automations working where possible. _Applies when_ the code itself is the problem (a
   security issue that can't be fixed, or the vendor asks): no final release; the
   changelog and README say so instead.
2. **The README** starts with a notice saying the same, above the notices block; 5.6's
   second paragraph becomes "This integration is no longer maintained."
3. **Open issues and pull requests** are closed with a comment linking the notice;
   `SECURITY.md` says no more fixes are made.
4. **Releases and tags stay**, so users can reinstall or go back, unless the vendor asks
   for removal or a release is unsafe; a client library's PyPI releases stay, and one is
   yanked only for a security problem.
5. **The repository is archived** (read-only) on GitHub; so is its client library, once
   nothing else uses it.

### 7.4 Maintainer setup

Some rules are met in GitHub's and PyPI's settings, outside the repository's files,
where neither the check nor an AI coding assistant can see or change them. The
maintainer does these, and the audit asks the maintainer to confirm each:

1. Repository: description and topics (2.4), issues on, private vulnerability reporting
   on, Dependabot alerts and version updates on, CodeQL on, secret scanning and push
   protection on (6.2.1, 6.2.3).
2. Protection: `main` protected with the required checks, a code owner's approval that a
   new commit cancels, signed commits and conversation resolution; `v*` tags protected;
   releases immutable; the `release` environment requiring the maintainer's approval
   (6.2.3, 6.7). GitHub lets nobody approve their own pull request, so the maintainer's
   own changes come from another account, which can write but not administer.
   Account security (6.2.7) and the AI reviewer apps (6.7) are set up by the maintainer
   too.
3. Environments: `release` limited to the default branch; for a library, `pypi`, and a
   PyPI trusted publisher (a pending publisher before the first release) naming the
   repository, workflow and environment (6.4.3).
4. When adopting in place: the archive repository created before history is rewritten
   (4.1, 8.5).
5. The private `maintainer` repository for reports (7.6), with two fine-grained tokens
   limited to the project repositories, each expiring within a year: one read-only
   (Dependabot, code scanning and secret scanning alerts, repository advisories,
   administration), and one that can only write issues, used only for the notice in
   7.7.
6. The private `workbench` repository (7.8), from this repository's `workbench/` folder,
   with GitHub Actions turned off.

### 7.5 Keeping up with Home Assistant

Nothing here changes a project on its own: it tests, and it tells the maintainer.

1. **Tests run daily** against the newest Home Assistant release and the newest beta
   (the "latest" job pins no version), with the Python version Home Assistant requires,
   read from PyPI. Weekly, the latest job also runs on the next Python version, allowing
   a pre-release. A failure on the beta or the next Python is a warning, not a broken
   build. The weekly keeping-up job also runs the beta, to collect its deprecations and
   file findings (2 to 4).
2. **Deprecations** that Home Assistant reports while the tests run are collected, with
   the version that removes each one.
3. **Home Assistant's developer blog** feed is read weekly; a post that names a module
   or name the integration imports is a finding.
4. **Each finding is an issue** in the project's repository, labeled `keeping-up`, with
   the Home Assistant version and a link; it's updated rather than duplicated, and closed
   automatically once the problem is gone. Security findings are never public issues
   (7.6).
5. **Jobs that write** do it in their own workflow, with only `issues: write`; use no
   third-party actions; never check out or run pull request code; and pass text from
   outside (feed entries, titles, package names) as data, never into a command.

### 7.6 Reports

Two reports a week, each an issue in the private `maintainer` repository, assigned to
the maintainer so GitHub notifies them by email and in its app. The jobs only read the
projects and report; they never change them. This standard's `maintainer/` folder is
that repository's template, with its setup.

1. **The weekly report**: Home Assistant versions tested and the results; open
   `keeping-up` issues; deprecations, with time until removal; blog posts that match;
   Dependabot pull requests waiting; exceptions expected within 14 days (8.4); the
   minimum Home Assistant version's age (2.7); Scorecard changes (6.2.6); changes to
   `.github/workflows`; and the check-in status (7.7).
2. **The security report**, kept private: Dependabot, code scanning and secret scanning
   alerts; private vulnerability reports and draft advisories; dependency audit failures
   (6.2.4); repository settings that differ from 7.4, including new collaborators,
   deploy keys, webhooks and Actions settings; unsigned commits on `main`; and whether
   the latest release's attestation, and for a library its PyPI files, match what CI
   built, with any PyPI version that has no matching tag. Nothing in it is
   copied anywhere public. CI logs in public repositories are public, so a failing
   dependency audit is visible there; it names only public advisories.
3. A token that expires within 30 days is reported in both (its expiry date is kept as
   a repository variable).

### 7.7 Maintainer check-in

1. **A check-in** is closing the latest weekly report, or any commit, review, comment,
   merge or release by the maintainer in a project repository. GitHub doesn't tell
   workflows when someone signs in, so signing in alone doesn't count.
2. **Reminders**: with no check-in for 30 days, the report repository opens a reminder
   assigned to the maintainer; again at 45 days; and a final one at 60 days saying what
   happens at 90.
3. **At 90 days**, each project gets an issue saying it may not be maintained,
   that fixes, security fixes included, may not come, and when the maintainer was last
   active. It gives no detail of any unfixed security finding.
4. **At 180 days**, the notice adds the public advisories (by ID) for any dependency
   with a known, unfixed vulnerability, and suggests users consider removing the
   integration.
5. **Any check-in** closes the reminders and removes the notices.
6. **Never automatic**: archiving, releasing, merging, or publishing details of a
   security finding.

### 7.8 Workbench

Work in progress never exists in only one place: a lost computer or AI assistant
workspace loses nothing that was committed. What isn't committed isn't protected, so
work is committed as it goes.

1. **Every commit is pushed** to the private `workbench` repository, on a branch named
   `<project>/<branch>`, by the hooks its `scripts/setup.sh` installs in each working
   copy: after each commit, amend, rebase and merge. A hook can't undo a commit, so a
   push that fails, or a commit made with no branch checked out, is reported as a
   warning, and that work is **unconfirmed** until `scripts/status.sh` shows the
   workbench has it. Unconfirmed work is a gap to close, not a state to leave.
2. **Nothing private is committed to it.** The hooks refuse files named like secrets,
   content in common secret formats, and the values in the private identifier list
   (6.1.4: a file outside every repository, one exact value per line), reporting where,
   never the value; setup and restore warn when the list isn't configured. They're a
   safety net: the privacy check before publishing still applies.
3. **The workbench is private and runs nothing.** GitHub Actions is off in it, so the
   projects' own workflows never run there. Nothing is published from it: a project is
   published only from its own repository (7.2), after the privacy check of what's
   published (6.1.4).
4. **Files outside any project** (drafts, uploads, generated reports) are saved to its
   `files/` with `scripts/save.sh`, and a lost working copy is restored, with every
   branch and its hooks, with `scripts/restore.sh`.
5. **AI coding assistants** install the hooks in a working copy before their first
   commit in it, and run `scripts/status.sh` before reporting work as done: work isn't
   done while any of it is unconfirmed or uncommitted. Where they can't push at all,
   they save a git bundle of the repository somewhere that outlasts their workspace, and
   say the work is unconfirmed until it's pushed: a bundle is a stopgap, not a
   substitute.

## 8. Checks and changes

1. **The shared check**, run in each project's CI from the commit of the standard its
   workflow pins, fails when a **must** rule it can test isn't met: required files and
   workflows, matching versions, README sections, standard text and the minimum version
   in Prerequisites, manifest and `hacs.json` fields, license and `NOTICE`, email
   addresses in files and in the maintainer's commits, `.gitignore`, pinned actions,
   requirements and their audit job, Dependabot configuration, the changelog's format
   and order, `quality_scale.yaml`, brand images, the deprecation fixture, the release
   workflow's safeguards, and, when releasing, the audit report and no `TODO`. Warnings
   flag a few **should** rules, and `TODO`s, which a release can't have. Rules that need
   judgment, such as whether a quality-scale claim is true, are for the audit (4.3.4),
   not the check. [`RULES.md`](RULES.md) lists every rule and how it's verified; passing
   the check never means that every rule is met.
2. **This standard's version** follows section 4.1, without betas, and stays at `0.x`:
   MINOR for a new or stricter rule or new standard text, PATCH for wording. A version is
   published when its tag (`v0.2.0`) exists; until then it may still be corrected.
3. The standard, its template, its check and its skill change together, with a changelog
   entry. None of them is specific to one integration or product: examples use the
   made-up Acme Heater, and what's specific to a project is a `TODO` in the template,
   for the project to fill in. Projects adopt a new version through a reviewed update
   that changes `.standard-version` and the commit their workflows pin together; the
   check fails if they differ, and a pull request can't lower `.standard-version`. Each
   version's **Action needed:** bullets list what projects change, as steps, each naming
   its rules and its kind: `template` (brought in by `copier update`), `code` (the
   project's own files, changed by hand) or `settings` (done by the maintainer, 7.4).
4. **Exceptions.** A must rule that a project can't meet, or can't meet yet, is a row in
   `docs/exceptions.md`:

   ```markdown
   | Rule | Kind | Why it isn't met | Expected by | Approved |
   |---|---|---|---|---|
   | 6.4 | Adopting | The client code is still in the integration; it moves to a library in stage 3. | 2027-03-01 | Jason Ward |
   | 7.5.1 | Temporary | The newest beta needs a Python version CI doesn't offer yet. | 2027-02-01 | Jason Ward |
   ```

   - **Rule** is the number of one must rule in the standard, as specific as the standard
     allows (`6.6.5`, or `5.5`, a subsection without numbered rules), or a subsection
     (`6.4`) when all of it is unmet; never a whole section. Home Assistant's quality-scale rules are never listed here. Where each
     case is recorded:
     - A quality-scale rule that doesn't apply: `exempt` in `quality_scale.yaml`, only
       under the rule's own exception, with its reason.
     - A quality-scale rule not met yet, including one a third-party library blocks:
       `todo` in `quality_scale.yaml`, with its reason (2.1).
     - A must rule of this standard that can't be met: a `Permanent` or `Temporary` row
       here.
     - A must rule of this standard not met yet while adopting it in stages: an
       `Adopting` row here (8.5).
   - **Kind** is `Permanent` (a fact about the device or service that won't change unless
     the product does), `Temporary` (waiting on something, such as a library release),
     or `Adopting` (8.5).
   - **Why it isn't met** says what's missing and what would end it.
   - **Expected by** is the date the maintainer expects it met, which the maintainer
     chooses and may move with a new reason (the history stays in git); `Permanent` for
     that kind.
   - **Approved** is the maintainer, never an AI coding assistant or a contributor
     alone. The check only reads the name; the approval itself is the maintainer's review
     of the pull request, which `CODEOWNERS` and the protection of `main` require (7.4).
   - **Never excepted:** Home Assistant's own rules (section 2), which this standard
     can't waive (a quality-scale rule is `exempt` only under its own exception);
     identity and email (3.3); versions never reused (4.1); releases built by CI and
     audited (4.3.1, 4.3.4); privacy (6.1); security (6.2.1 to 6.2.4, 6.2.7); `LICENSE`
     and `NOTICE` (7.1); `.standard-version` (7.1), the only record of adoption; and
     `.github/CODEOWNERS` (7.1), which makes the maintainer's approval real.
   - A release (a version without `b`) has no `Adopting` exceptions; betas may.
   - The README's `## Known limitations` mentions any exception users would notice.
   - **The check** reports a failing rule that has an exception as a notice, not an
     error. It fails on an exception past its expected date, one for a rule that can't
     be excepted, a malformed row, and an `Adopting` exception in a release; and it
     warns on an exception for a rule that now passes. The weekly report (7.6) lists
     exceptions due within 14 days.
   - **Every audit** (4.3.4) has an `## Exceptions` section with a verdict on each row:
     a bullet with the rule, then `Keep` (still needed), `Change` (its reason, kind or
     date is no longer right) or `Remove` (no longer needed), then the evidence, for
     example `- 6.7.2: Keep. No second reviewer yet.` The release check fails if a row
     has no such verdict.
5. **Adopting in an existing project.** First decide, by 4.1, whether the project
   restarts as a new repository (not yet published for others) or adopts in place
   (published). Users' setups are protected throughout (6.3): the domain, unique IDs and
   entity IDs don't change, and config entries are migrated. Then either:
   - **One step:** one branch that meets every rule, audited and released as the next
     version; or
   - **In stages**, each a pull request whose checks pass, with betas between stages if
     useful. The first adds `.standard-version`, the standard's workflow and
     `docs/exceptions.md` with an `Adopting` row for each rule the check or a first
     audit finds unmet, each saying why it isn't ready and when the maintainer expects
     it; each stage removes its rows:
     1. **Safety**, which can't be excepted, so this stage comes first: the privacy check
        of the history to be published (6.1.4) and private data out of logs and
        diagnostics (6.1), `.gitignore`, `SECURITY.md`, pinned actions and read-only
        permissions, Dependabot and the dependency audit (6.2), the maintainer setup
        (7.4), `LICENSE` and `NOTICE`, and commit identity (3.3).
     2. **Tests and CI**: test jobs on the minimum and latest versions, coverage,
        deprecation fixture, lint and types, hassfest and HACS, the test plan with its
        live-test steps (2.6, 6.6).
     3. **Structure**: the client library (6.4), manifest and `hacs.json`, brand images,
        translations, resilience (6.5), diagnostics (6.1.1).
     4. **What users see**: README, changelog and `quality_scale.yaml` (4.2, 5, 2.1).
     5. **Release**: the release workflow and the audit (4.3); the last `Adopting` rows
        are gone, and the version is released.
6. **AI coding assistants** apply this standard to projects that adopt it, through its
   skill. In addition to the rules:
   - **How to read it.** Musts, _shoulds_ and _Applies when_ as in the introduction; Home
     Assistant's current text first (section 2); this file over the skill's summary; a
     dated fact checked before it's relied on. Where a rule is unclear, ask the
     maintainer rather than guess, and propose wording that would have made it clear.
   - **Decisions for the maintainer.** An assistant may propose these but never makes
     them alone: publishing anything (a push to a public repository, making one public, a
     tag, a release, a PyPI upload); raising the minimum Home Assistant version; adding a
     dependency; an exception (8.4) or a quality-scale `exempt`; a change to users'
     entity IDs, unique IDs or config entries beyond 6.3's migrations; repository and
     PyPI settings (7.4); deleting or rewriting history, branches or tags; contacting a
     vendor; and anything done to a real device, account or service (6.6.5).
   - **Working.** Set up the workbench (7.8) before the first commit, and keep every
     commit and file there. Run the shared check before and after a change. Name the rules a
     change carries out (by section number) in its pull request. Never mark a rule met
     without evidence: code, a test, a source or the maintainer's confirmation; for
     example, `discovery` is `exempt` only when the README says why the device can't be
     discovered and Home Assistant's rule allows that reason, not because discovery
     wasn't written.
   - **Reporting.** End a task with the check's result, the rules touched, anything left
     as `todo` or an exception, and what's waiting on the maintainer.

## 9. Sources

- Home Assistant (its developer documentation moved to https://contributors.home-assistant.io in 2026):
  [integration quality scale](https://contributors.home-assistant.io/core/quality-scale/),
  [integration page structure](https://contributors.home-assistant.io/writing/reference/integration-page/),
  [style guide](https://contributors.home-assistant.io/writing/reference/style/),
  [manifest](https://contributors.home-assistant.io/core/integrations/manifest/),
  [brand images](https://contributors.home-assistant.io/core/integrations/brands/),
  [translations](https://contributors.home-assistant.io/core/integrations/translations/),
  [API libraries](https://contributors.home-assistant.io/core/integrations/api-library/).
- Marketplace: [publishing guides](https://contributors.home-assistant.io/marketplace/),
  [releases](https://contributors.home-assistant.io/marketplace/guides/releases/),
  [`hacs.json`](https://contributors.home-assistant.io/marketplace/reference/hacs-json/),
  [repository structure](https://contributors.home-assistant.io/marketplace/reference/repository-structure/),
  [validation](https://contributors.home-assistant.io/marketplace/reference/validation/);
  its UI labels from the [Home Assistant frontend](https://github.com/home-assistant/frontend)
  (`src/translations/en.json` and `src/panels/marketplace/`, release 20261028.8).
- GitHub: [the `job` context of reusable workflows](https://github.blog/changelog/2026-09-03-github-actions-early-september-2026-updates),
  [files Dependabot reads](https://docs.github.com/en/code-security/reference/supply-chain-security/dependency-graph-supported-package-ecosystems).
- [pip-audit](https://pypi.org/project/pip-audit/): audits Python packages against the
  Python Packaging Advisory Database.
- HACS: [publishing requirements](https://hacs.xyz/docs/publish/start),
  [My Home Assistant links](https://hacs.xyz/docs/use/my/),
  [switch entities](https://hacs.xyz/docs/use/entities/switch),
  [updates](https://hacs.xyz/docs/use/update).
- PyPI: [trusted publishing](https://docs.pypi.org/trusted-publishers/).
- Home Assistant [analytics](https://analytics.home-assistant.io/), for the share of
  installations on each version.
- Versions: [Semantic Versioning 2.0.0](https://semver.org/),
  [PEP 440](https://peps.python.org/pep-0440/).
- Sections 1, 3, 4.1 (work in progress), 4.3.4, 5.2 to 5.8, 6 (except 6.4) and 7 go
  beyond Home Assistant's, the Marketplace's and HACS's rules.
