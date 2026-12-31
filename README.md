# Home Assistant integration standards

**These projects aim for enterprise quality but remain hobby projects: offered as is, to
be used at your own risk.**

A public, opt-in standard for hobby Home Assistant integrations: how they're documented,
versioned, released and presented. It builds on Home Assistant's own rules, including
those of its Marketplace and of HACS, adding only what they don't cover.

It's written for [@jasonaward](https://github.com/jasonaward)'s integrations, and anyone
can use it for theirs: the rules, check and template take the owner's and author's names
from each project. These are personal projects by a long-time software developer turned
engineering leader, built to learn when and how AI-assisted and AI-written code can be
applied well, and whether it can meet or exceed the bar of large-scale systems. The
standard describes intended practices; it isn't a warranty, guarantee or commitment to
any user.

**Choices it makes for you**: the Apache License 2.0, notices that say a project is a
hobby project offered as is, a statement on AI-written code where there is any, and
commits without co-author lines. If those don't suit you, copy what does.

## Contents

- [`STANDARD.md`](STANDARD.md): the standard.
- [`RULES.md`](RULES.md): every rule, whether it's a must or a should, and how it's
  verified.
- [`check/check_standard.py`](check/check_standard.py): the shared check (section 8).
  Errors are must rules that certainly aren't met; warnings are _should_ rules, and
  anything it can't be sure about.
- [`template/`](template) and [`copier.yml`](copier.yml): a
  [Copier](https://copier.readthedocs.io/) template that creates a project meeting the
  standard, with a minimal working integration and its tests.
- [`skills/ha-integration-standards/`](skills/ha-integration-standards/SKILL.md): a
  Claude skill that applies the standard when working on a project that has adopted it.
- [`docs/adopting.md`](docs/adopting.md): how an existing project adopts it in stages.
- [`CHANGELOG.md`](CHANGELOG.md): changes to the standard.

Two optional tools, which the standard doesn't require:

- [`workbench/`](workbench/): the template for a private repository that every commit of
  every project is pushed to as it's made, so work isn't lost.
- [`maintainer/`](maintainer/): reports across several projects. Off for now.

## Using it

1. A project adopts the standard by adding a `.standard-version` file with the version
   it follows. That file is the only record; projects without it aren't bound by the
   standard.
2. When the standard changes, its version changes (section 8), and projects adopt the
   new version through a reviewed update.
3. A must rule a project can't meet, or can't meet yet, is recorded in
   `docs/exceptions.md` with its reason and the date it's expected (section 8.4). Some
   rules, such as privacy and security, can't be excepted. A _should_ needs no exception.
4. AI coding assistants use the skill, and leave the decisions in section 8.6 to the
   maintainer.

### Adopting it in an existing project

Section 8.5: decide whether the project restarts as a new repository (not yet published)
or adopts in place (published), then adopt in one step or
[in stages](docs/adopting.md), starting with privacy and security. Users' domains, unique
IDs and entity IDs don't change.

### Starting a new project

```bash
pip install copier
copier copy gh:jasonaward/ha-integration-standards ha-<domain>
```

Copier asks for the GitHub owner and maintainer, the author's name and a public email, and about the
product and how it connects, and creates the repository. Then add the brand images,
create the client library (`py<name>`, section 6.4), build the integration, and fill in
each README section marked TODO. To bring in later changes to the template, run
`copier update` in the project and review the result.

### Running the check

In a project's CI, the template adds `.github/workflows/standard.yml`, which calls this
repository's reusable workflow, pinned to a commit:

```yaml
jobs:
  standard:
    uses: jasonaward/ha-integration-standards/.github/workflows/check.yml@<commit SHA>
```

It runs the check from that same commit, using the job context GitHub added to reusable
workflows in September 2026, so it needs no tag. The commit pinned and the project's
`.standard-version` must name the same version of the standard, and change together. It
checks that the project's links name its own repository, checks the maintainer's commits
on the branch, and fails a pull request that lowers `.standard-version`. The release
workflow calls it with `release: true`, which also requires the release's audit report
and hands the release its notes. To run it locally, with Python 3.12 or later and
nothing else to install:

```bash
python path/to/ha-integration-standards/check/check_standard.py path/to/project
python path/to/ha-integration-standards/check/check_standard.py --release path/to/project
```

Passing the check doesn't mean that every rule is met: whether a quality-scale claim is
true, for example, is for the audit before each release (section 4.3.3).

## License

[Apache License 2.0](LICENSE). Provided "as is", without warranty and without liability.
