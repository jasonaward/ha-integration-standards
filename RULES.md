# Rules

Every rule in [STANDARD.md](STANDARD.md), whether it's a must or a should, and how it's
verified. The standard's text is the rule; this list only finds it. A test keeps the two
the same.

- **check**: the shared check tests part or all of it. Where **audit** is listed too, a
  passing check doesn't settle it: it may see only that a file or job is there.
- **tests**: the project's own CI proves it.
- **audit**: a reviewer judges it. This marks the rules where nothing else, or not
  everything else, can tell.
- **maintainer**: it's a setting or a decision the maintainer confirms (6.2.3).
- **standard**: this repository's own tests cover it, in the template's scripts or the
  checks on the standard itself.
- **rules**: the rules listed under it.

A must can include a part marked _should_ in its text. 8.1 and 8.2 aren't listed: they
describe this repository, not a project.

| Rule | Level | Verified by | About |
|---|---|---|---|
| 2.1 | must | check, audit | Quality scale |
| 2.2 | should | audit | Documentation follows Home Assistant's |
| 2.3 | must | check, tests | Manifest |
| 2.4 | must | check, tests, maintainer | Marketplace and HACS |
| 2.5 | must | check, audit | Brand images |
| 2.6 | must | check, tests, audit | Tests and checks in CI |
| 2.7 | must | check, tests, audit | Minimum Home Assistant version |
| 3.1 | should | audit | Owner and maintainer |
| 3.2 | should | audit | Author |
| 3.3 | must | check, audit | Email and commit identity |
| 3.4 | should | check, audit | Repository name |
| 3.5 | must | check, audit | Integration name |
| 3.6 | must | audit | Other companies' names |
| 4.1 | must | check, audit | Versions |
| 4.2 | must | check, audit | Changelog |
| 4.3 | must | rules | Releases |
| 4.3.1 | must | check, tests, audit | Releases built by CI |
| 4.3.2 | should | audit | A broken release |
| 4.3.3 | must | check, audit | An audit before every release |
| 5.1 | must | check, audit | What the README covers |
| 5.2 | must | check, audit | Notices block |
| 5.3 | must | audit | Supported and unsupported devices |
| 5.4 | must | audit | Security and privacy bullets |
| 5.5 | should | check, audit | Load on the service |
| 5.6 | must | check | How it's made and maintained |
| 5.7 | should | check, audit | Install buttons |
| 5.8 | must | check | License and disclaimer text |
| 5.9 | should | check, audit | Writing style |
| 6.1 | must | rules | Privacy |
| 6.1.1 | should | tests, audit | What diagnostics include |
| 6.1.2 | must | tests, audit | What diagnostics leave out |
| 6.1.3 | must | tests, audit | Logs |
| 6.1.4 | must | check, maintainer | Repository and history |
| 6.1.5 | must | check | `.gitignore` |
| 6.2 | must | rules | Security |
| 6.2.1 | must | check, audit, maintainer | Reporting a vulnerability |
| 6.2.2 | must | check, audit | Pinned actions and permissions |
| 6.2.3 | must | check, maintainer | Repository settings |
| 6.2.4 | must | check, tests, audit | Dependencies |
| 6.2.5 | must | audit | Vendors |
| 6.2.6 | should | check, audit | Benchmark |
| 6.2.7 | must | maintainer | Account security |
| 6.3 | must | rules | Users' setups |
| 6.3.1 | must | tests, audit | Entity IDs don't change |
| 6.3.2 | should | tests, audit | Removed entities |
| 6.3.3 | must | tests, audit | Migration |
| 6.3.4 | should | tests, audit | Vendor service changes |
| 6.4 | must | check, audit | Client libraries |
| 6.4.1 | should | audit | Library design |
| 6.4.2 | must | audit, maintainer | Library releases |
| 6.4.3 | must | audit | Library dependency ranges |
| 6.5 | must | rules | Resilience |
| 6.5.1 | must | tests, audit | Time limits |
| 6.5.2 | must | tests, audit | Failures back off |
| 6.5.3 | must | tests, audit | Requests don't overlap |
| 6.5.4 | must | tests, audit | Writes are confirmed |
| 6.5.5 | must | tests, audit | Unloading ends everything |
| 6.6 | must | rules | Testing |
| 6.6.1 | must | check, audit | Test plan |
| 6.6.2 | must | tests, audit | Failure paths |
| 6.6.3 | must | tests, audit | Generated input for parsers |
| 6.6.4 | should | tests, audit | Recorded responses |
| 6.6.5 | must | audit, maintainer | Live test |
| 6.6.6 | should | tests, audit | System health |
| 6.6.7 | should | tests, audit | Write test |
| 6.6.8 | should | tests, audit | Release package tests |
| 6.6.9 | should | maintainer | Canary |
| 6.7 | must | maintainer | Review |
| 6.7.1 | should | maintainer | Automated review |
| 6.7.2 | should | check, audit | `REVIEW.md` |
| 6.8 | should | rules | Untested variants |
| 6.8.1 | should | audit | Known variants |
| 6.8.2 | should | tests, audit | Known shapes |
| 6.8.3 | should | tests, audit | Variants recognized |
| 6.8.4 | should | check, audit | Verifying a variant |
| 6.8.5 | should | tests, audit | Changes on untested variants |
| 7.1 | must | check, audit | Files |
| 7.2 | should | maintainer | End of life |
| 7.3 | must | rules | Keeping up with Home Assistant |
| 7.3.1 | must | check, tests, audit | Regular tests |
| 7.3.2 | should | check, standard, audit | Deprecations collected |
| 7.3.3 | should | standard, audit | Findings as issues |
| 8.3 | must | check, standard | Changes and adoption |
| 8.4 | must | check, audit | Exceptions |
| 8.5 | must | audit | Adopting in an existing project |
| 8.6 | must | audit | AI coding assistants |
