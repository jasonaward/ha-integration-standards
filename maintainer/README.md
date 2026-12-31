# Maintainer reports

**Off for now.** Two reports across all of a maintainer's projects, for when there are
enough projects to need them. Nothing in the standard requires them, and the workflow
runs only by hand until its schedule is uncommented.

They run in a private repository of the maintainer's, which holds no code of any
project. The jobs read the projects and write issues there, assigned to the maintainer,
so GitHub notifies them by email and in its app. They never change a project.

- **Weekly report**: the latest test run, keeping-up issues, Dependabot pull requests
  waiting, exceptions due, the minimum Home Assistant version's age, Scorecard, and
  workflow changes.
- **Security report**: Dependabot, code scanning and secret scanning alerts; private
  vulnerability reports and draft advisories; a failing dependency audit; settings that
  differ from the standard; unsigned commits on `main`; whether the latest release
  verifies against its attestation; PyPI versions with no tag. Private: nothing in it is
  copied anywhere public.

`scripts/developer_blog.py` lists recent posts on Home Assistant's developer blog that
name something an integration imports. Nothing runs it.

## Turning them on

1. Create a private repository named `maintainer` with these files, and in
   `projects.json` give your account, this repository and your own projects (`pypi` for a library, `expected`
   for anything the project is allowed beyond the defaults).
2. Create a fine-grained token, `READ_TOKEN`, limited to the project repositories,
   read-only, and expiring within a year: Administration, Contents, Issues, Pull
   requests, Actions, Dependabot alerts, Code scanning alerts, Secret scanning alerts,
   Repository security advisories, Attestations. Add it as a repository secret.
3. Run the **Reports** workflow once by hand to check it, then uncomment its schedule.
