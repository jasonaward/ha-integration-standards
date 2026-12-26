# Rules

Every rule in [STANDARD.md](STANDARD.md), whether it's a must or a should, and how it's
verified. The standard's text is the rule; this list only finds it. A test keeps the two
the same.

- **check**: the shared check tests part or all of it. Where **audit** is listed too, a
  passing check doesn't settle it: it may see only that a file or job is there.
- **tests**: the project's own CI proves it.
- **audit**: a reviewer judges it. The audit gives a verdict on every rule (4.3.4); this
  marks the ones where nothing else, or not everything else, can tell.
- **maintainer**: it's a setting or a decision the maintainer confirms (7.4).
- **standard**: this repository's own tests cover it, in `maintainer/`, `workbench/` or
  the checks on the standard itself.
- **rules**: the rules listed under it.

A must can include a part marked _should_ in its text.

| Rule | Level | Verified by | About |
|---|---|---|---|
| 2.1 | must | check, audit | Quality scale |
| 2.2 | must | audit | Documentation follows Home Assistant's |
| 2.3 | must | check, tests | Manifest |
| 2.4 | must | check, tests, maintainer | Marketplace and HACS |
| 2.5 | must | check, audit | Brand images |
| 2.6 | must | check, tests, audit | Tests and checks in CI |
| 2.7 | must | check, tests, audit | Minimum Home Assistant version |
| 3.1 | must | audit | GitHub owner |
| 3.2 | must | audit | Author name |
| 3.3 | must | check, audit | Email and commit identity |
| 3.4 | must | audit | Repository name |
| 3.5 | must | check, audit | Integration name |
| 3.6 | must | audit | Other companies' names |
| 4.1 | must | check, audit | Versions |
| 4.2 | must | check, audit | Changelog |
| 4.3 | must | rules | Releases |
| 4.3.1 | must | check, tests, audit | Releases built by CI |
| 4.3.2 | must | audit | Betas are pre-releases |
| 4.3.3 | must | audit | A broken release |
| 4.3.4 | must | check, audit | An audit before every release |
| 5.1 | must | check | README sections and their order |
| 5.1.1 | must | check, audit | Title and introduction |
| 5.1.2 | must | audit | Notices, whose text is 5.2 |
| 5.1.3 | must | check, audit | Use cases |
| 5.1.4 | must | check, audit | Supported and unsupported devices |
| 5.1.5 | must | check, audit | Prerequisites |
| 5.1.6 | must | check, audit | Installation |
| 5.1.7 | must | check, audit | Configuration |
| 5.1.8 | must | check, audit | Configuration options |
| 5.1.9 | must | check, audit | Supported functionality |
| 5.1.10 | must | audit | Triggers, conditions and actions |
| 5.1.11 | must | check, audit | Examples |
| 5.1.12 | must | check, audit | Data updates |
| 5.1.13 | must | check, audit | Load on the service |
| 5.1.14 | must | check, audit | Security and privacy |
| 5.1.15 | must | audit | Safety |
| 5.1.16 | must | check, audit | Known limitations |
| 5.1.17 | must | check, audit | Troubleshooting |
| 5.1.18 | must | check, audit | Removing the integration |
| 5.1.19 | must | check, audit | Development |
| 5.1.20 | must | audit | Acknowledgments |
| 5.1.21 | must | check | License and disclaimer |
| 5.2 | must | check | Notices block |
| 5.3 | must | check, audit | Supported and unsupported devices |
| 5.4 | must | audit | Security and privacy bullets |
| 5.5 | must | audit | Load on the service |
| 5.6 | must | check | How it's made and maintained |
| 5.7 | must | check, audit | Install buttons |
| 5.8 | must | check | License and disclaimer text |
| 5.9 | must | check, audit | Writing style |
| 6.1 | must | rules | Privacy |
| 6.1.1 | must | tests, audit | What diagnostics include |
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
| 6.2.6 | must | check, audit | Benchmark |
| 6.2.7 | must | maintainer | Account security |
| 6.3 | must | rules | Users' setups |
| 6.3.1 | must | tests, audit | Entity IDs don't change |
| 6.3.2 | must | tests, audit | Removed entities |
| 6.3.3 | should | audit | Display precision |
| 6.3.4 | must | tests, audit | Migration |
| 6.3.5 | must | tests, audit | Vendor service changes |
| 6.3.6 | must | audit | Device page values |
| 6.4 | must | check, audit | Client libraries |
| 6.4.1 | must | audit | Library repository |
| 6.4.2 | must | audit | Library design |
| 6.4.3 | must | audit, maintainer | Library releases |
| 6.4.4 | must | audit | Library tests and checks |
| 6.4.5 | must | audit | Library pinned by the integration |
| 6.4.6 | must | audit | Library dependency ranges |
| 6.4.7 | must | audit | Library parser tests |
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
| 6.6.8 | should | audit | Live-test script |
| 6.6.9 | should | tests, audit | Release package tests |
| 6.6.10 | should | maintainer | Canary |
| 6.6.11 | must | audit | Live test in the audit report |
| 6.7 | must | maintainer | Review |
| 6.7.1 | should | maintainer | Automated review |
| 6.7.2 | must | check, audit | `REVIEW.md` |
| 6.7.3 | should | maintainer | Review findings recorded |
| 6.8 | must | rules | Untested variants |
| 6.8.1 | must | audit | Known variants |
| 6.8.2 | must | tests, audit | Known shapes |
| 6.8.3 | must | tests, audit | Variants recognized |
| 6.8.4 | must | check, audit | Verifying a variant |
| 6.8.5 | should | tests, audit | Changes on untested variants |
| 7.1 | must | check, audit | Files |
| 7.2 | must | rules | Lifecycle |
| 7.2.1 | must | maintainer | Created private |
| 7.2.2 | must | maintainer | Goes public |
| 7.2.3 | must | maintainer | Maintained |
| 7.2.4 | must | maintainer | No longer maintained |
| 7.2.5 | must | maintainer | Retired |
| 7.3 | must | rules | End of life |
| 7.3.1 | must | maintainer | A final release |
| 7.3.2 | must | maintainer | README notice |
| 7.3.3 | must | maintainer | Issues and pull requests closed |
| 7.3.4 | must | maintainer | Releases and tags stay |
| 7.3.5 | must | maintainer | Repository archived |
| 7.4 | must | rules | Maintainer setup |
| 7.4.1 | must | maintainer | Repository settings |
| 7.4.2 | must | maintainer | Protection |
| 7.4.3 | must | maintainer | Environments |
| 7.4.4 | must | maintainer | Archive before rewriting |
| 7.4.5 | must | maintainer | `maintainer` repository |
| 7.4.6 | must | maintainer | `workbench` repository |
| 7.5 | must | check | Keeping up with Home Assistant |
| 7.5.1 | must | check, tests, audit | Daily tests |
| 7.5.2 | must | standard, audit | Deprecations collected |
| 7.5.3 | must | standard, audit | Developer blog |
| 7.5.4 | must | standard, audit | Findings as issues |
| 7.5.5 | must | audit | Jobs that write |
| 7.6 | must | rules | Reports |
| 7.6.1 | must | standard | Weekly report |
| 7.6.2 | must | standard | Security report |
| 7.6.3 | must | standard | Expiring tokens |
| 7.7 | must | rules | Maintainer check-in |
| 7.7.1 | must | standard | What counts as a check-in |
| 7.7.2 | must | standard | Reminders |
| 7.7.3 | must | standard | Notice at 90 days |
| 7.7.4 | must | standard | Notice at 180 days |
| 7.7.5 | must | standard | A check-in clears notices |
| 7.7.6 | must | standard | Never automatic |
| 7.8 | must | rules | Workbench |
| 7.8.1 | must | standard | Every commit pushed |
| 7.8.2 | must | standard | Nothing private committed |
| 7.8.3 | must | maintainer | Private, and runs nothing |
| 7.8.4 | must | standard | Files and restoring |
| 7.8.5 | must | audit | AI assistants use it |
| 8.1 | must | standard | The shared check |
| 8.2 | must | standard | This standard's version |
| 8.3 | must | check, standard | Changes and adoption |
| 8.4 | must | check, audit | Exceptions |
| 8.5 | must | audit | Adopting in an existing project |
| 8.6 | must | audit | AI coding assistants |
