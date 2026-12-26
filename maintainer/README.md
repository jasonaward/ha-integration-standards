# Maintainer

The maintainer's private repository (standard 7.6 and 7.7). It holds no code of any
project: a weekly workflow reads the projects and writes issues here, assigned to the
maintainer, so GitHub notifies them by email and in its app.

- **Weekly report**: tests, keeping-up issues, Dependabot pull requests waiting,
  exceptions due, the minimum Home Assistant version's age, Scorecard, workflow changes
  and the check-in status. Closing it is a check-in.
- **Security report**: Dependabot, code scanning and secret scanning alerts; private
  vulnerability reports and draft advisories; a failing dependency audit; settings that
  differ from the standard; unsigned commits on `main`; whether the latest release
  verifies against its attestation; PyPI versions with no tag. Private: nothing in it is
  copied anywhere public.
- **Check-in**: closing a weekly report, or any public activity in a project, is a
  check-in. Without one, reminders come at 30, 45 and 60 days; at 90 days each project
  gets a public notice that it may not be maintained (with no security details); at 180
  days the notice adds the public advisory IDs of unfixed dependency vulnerabilities.
  Any check-in clears them all. Nothing is ever archived, released, merged or published
  automatically.

## Setting it up

1. Create the private repository `jasonaward/maintainer` with these files, and replace
   the example projects in `projects.json` with your own (`pypi` for a library,
   `expected` for anything the project is allowed beyond the defaults).
2. Create two fine-grained tokens, each limited to the project repositories and expiring
   within a year:
   - `READ_TOKEN`, read-only: Administration, Contents, Issues, Pull requests, Actions,
     Dependabot alerts, Code scanning alerts, Secret scanning alerts, Repository security
     advisories, Attestations.
   - `NOTICE_TOKEN`: Issues, read and write, nothing else. Used only for the notices.
3. Add both as repository secrets, and their expiry dates as the variables
   `READ_TOKEN_EXPIRES` and `NOTICE_TOKEN_EXPIRES` (`YYYY-MM-DD`); the reports warn 30
   days before either expires.
4. Run the **Reports** workflow once by hand to check it.
