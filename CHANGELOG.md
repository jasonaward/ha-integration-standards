# Changelog

## 0.2.0 (2026-12-31)

- **Action needed:** (template: 2.6, 2.7, 4.3.1, 6.2.2, 6.2.4, 7.1, 8.3) run
  `copier update`, and answer its new questions: the GitHub owner and maintainer, the
  author and the public email. It brings in the workflows, `CODEOWNERS`, test tools, scripts,
  `hacs.json` keys, Dependabot settings and the pin to this version. Set the minimum
  Home Assistant version to 2026.3.1 or later. (0.1.0 was never tagged, so no project
  runs its check.)
- **Action needed:** (template: 5.1, 5.2, 5.6, 5.8, 6.6.1) bring in the README text and
  the test plan, and fill in each `TODO`.
- **Action needed:** (code: 2.1, 4.2, 7.1) list the two new quality-scale rules, write
  the next changelog entry in the exact format, and drop `strings.json`.
- **Action needed:** (code: 6.4) move the code that talks to a device or service into a
  library on PyPI.
- **Action needed:** (code: 6.2.5, 6.5, 6.6.2, 6.6.3) drop any polling-interval option,
  and build and test the behavior these rules describe. The check finds a polling
  option, but can't tell whether the rest is done.
- **Action needed:** (settings: 6.2.3, 6.2.7) set up the repository's protection, with a
  code owner's approval required on `main`, and two-factor sign-in.
- **Fewer musts**: a must is for what could harm users, their data or setups, expose
  private information, or break installs and releases. Everything else is a should, which
  a project may skip without an exception. The check blocks only what it's certain of.
- **For any owner**: no rule names a particular owner or author, and an organization can own
  a project. The template asks for the names, and the check compares the project's links
  with the repository it runs in.
- **Home Assistant's rules first, read as written**: quality-scale claims hold against
  the rule's current text, and `exempt` only under the rule's own exception. The few
  rules written for integrations in Home Assistant itself are mapped to their
  custom-integration equivalents.
- **Quality scale**: 54 rules, adding `docs-triggers` and `docs-conditions`.
- **Client libraries**: code that talks to a device or service lives in its own public
  `py<name>` repository, released to PyPI by CI, as Home Assistant requires
  (`dependency-transparency`), with its dependencies as ranges. This replaces 0.1.0's
  bundled libraries, which contradicted Home Assistant.
- **Marketplace**: Home Assistant 2026.11 builds HACS in as the Marketplace. Projects
  follow its publishing guides as well as HACS's.
- **Tests**: Home Assistant's own `pytest-homeassistant` replaces the retired package;
  tests run at least weekly on the newest release and beta, and fail on a deprecated use
  by the project's code.
- **Minimum Home Assistant version**: 2026.3.1 or later, tested exactly, and raised only
  by a planned MINOR release.
- **Releases**: started from the Actions tab, on the default branch only, with a version
  newer than every earlier tag, after every test and validation, in a protected
  environment. _Should_: an attested software bill of materials.
- **Changelog**: the entry being released has one exact format, since it's published
  word for word as the release notes. The check and the release take it with the same
  code. Older entries aren't checked.
- **Audits**: before every release, by a reviewer independent of the author, with a
  short report of what was found and what isn't met.
- **README**: the required content is what Home Assistant's rules ask for, plus the
  notices, privacy, how it's made, and the disclaimer. Headings and order are a should.
- **Privacy**: a defined check of the whole history before a repository goes public;
  no real personal data in the repository, diagnostics or logs.
- **Security**: protected branches and tags, two-factor sign-in, short-lived tokens, and
  the manifest's requirements audited in CI, since Dependabot doesn't read them.
- **Resilience and testing**: time limits, back-off, confirmed writes and a clean
  unload; failure paths, generated input for parsers, and a live test before any version
  whose changes could affect the device or service.
- **Untested variants** (_should_): recognized, compared with known shapes, and verified
  with their owners' help; changes stay off until the user turns them on.
- **Review**: every change by pull request, approved by the maintainer through
  `CODEOWNERS`. _Should_: an AI reviewer, and `REVIEW.md` as the checklist.
- **Exceptions**: a must a project can't meet is a row in `docs/exceptions.md`, with why,
  the date it's expected and the maintainer's approval. Privacy, security, identity,
  release safeguards and Home Assistant's own rules can't be excepted.
- **Adopting in an existing project**: in one step or in stages, safety first, with a
  guide in `docs/adopting.md`.
- **Shared check, template and `RULES.md`**: a check that names the rule behind each
  finding, a Copier template that passes it, and a list of every rule.
- **AI coding assistants**: how to read the standard, the decisions left to the
  maintainer, and how to report.
- **Optional tools**: a private workbench that keeps a copy of every commit, and reports
  across projects, which are off for now. The standard requires neither.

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
