# Development infrastructure

**Keep untrusted code off local machines.** This repository is public.
Keep pull requests, Pages deployment and release qualification on GitHub-hosted
runners. After [provisioning](#provision-routine-main-builds), protected
`main` uses dedicated self-hosted Linux runners for routine tests and site
builds. The optional native check has a separate authorization policy.

[Routine CI](../.github/workflows/ci.yml) runs one Linux job on pull
requests and pushes to `main`. It checks Rust formatting, runs the locked
workspace tests and reuses the resulting executable for the Python tests.
Markdown, documentation images and PDFs, and dated release reports alone
skip the job. The release checklist and summary template still trigger CI,
as do test inputs under `docs/work-packages`.

[Native builds](../.github/workflows/build.yml) run only on pushes to
`build/**` or manual dispatch. Use the [release guide](../release/README.md#native-build-and-comparison)
to qualify a candidate across Linux, Windows and Apple Silicon. If a macOS
job times out in the queue, check its annotations and retry on GitHub.
Keep local hosts out of the pull request workflow.

For [source reconstruction](../release/source-distribution.md#run-the-native-matrix),
supply a full source tag and completed candidate run ID on manual dispatch.
This read-only mode stages a one-day source artifact for the three native
hosts. It skips candidate publication and does not create releases.

The optional [Admin native check](../.github/workflows/trusted-native.yml)
runs the locked workspace tests and a release build for one target. It is
disabled by default. It publishes no artifacts and cannot replace the
[release checks](release-checklist.md).

## Routine test scope

Use the [release test governance guide](release-test-governance.md)
to select blocking checks, investigate runtime growth and decide which
scientific studies to repeat. Routine CI and Linux release builds run
`python3 -m unittest discover -s tools` with `WEPP_FOREST_TEST_BIN` set to
the CLI they just built. Local developers can use the [Python 3.12 environment](python.md)
for the same checks and add optional groups for analysis.

## Machines and build requirements

See the [Linux development qualification](work-packages/20261224_linux_development/package.md)
for the local checks, Fortran runtime compatibility and comparison with Forest.

| Platform | Rust target and runner label | Required tools |
| --- | --- | --- |
| Apple Silicon | `aarch64-apple-darwin` | Apple Command Line Tools, Git, Bash, rustup and Rust 1.92.0 |
| Windows x64 | `x86_64-pc-windows-msvc` | Visual Studio C++ tools, a Windows SDK with x64 import libraries, Git for Windows with Bash, rustup and Rust 1.92.0 |
| Linux x64 | `x86_64-unknown-linux-gnu` | GNU C toolchain with glibc, Git, Bash, rustup and Rust 1.92.0 |

On a provisioned checkout, locate the operator’s private notes with
`git rev-parse --git-path info/wepp-native-hosts.md`. Worktrees share this
file. It is optional and stays outside the tracked tree. Confirm authorization before using a
host listed in the inventory. Keep addresses,
usernames, tokens, keys and host-specific connection commands out of this
public repository.

WEPPpy maintains two Linux x64 runners for its own work. Its repository
registrations do not grant this project access. Keep their workspaces,
services, credentials and caches separate. A second registration on the
same operating system does not isolate the jobs. See [GitHub runner
scope](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners).

Before assigning work, verify the target with `rustc +1.92.0 -vV` and run
a small compile, link and execution test under the runner account.
On Windows, `link.exe` can be present while `kernel32.lib` is missing.
Install the x64 Windows SDK component and verify linking. The full hosted
workflow also uses Python 3.12 for packaging and release evidence.

## Protect the machines

A workflow can execute arbitrary code through shell steps, Cargo build
scripts, dependencies and tests. A persistent runner can retain changes
after checkout cleanup. Malicious code may reach signing keys, cached tokens,
other jobs or internal services even when the job has a read-only GitHub
token. See [GitHub’s security guidance](https://docs.github.com/en/actions/reference/security/secure-use#hardening-for-self-hosted-runners).

1. Use a clean, single-job VM by default. Destroy it after success, failure
   or cancellation. The [persistent runner exception](#persistent-runner-exception)
   permits reuse only on approved hosts. In either case, run under a
   dedicated unprivileged service account outside personal login sessions.
   Deny access to private host files, Docker sockets, SSH agents, deployment
   credentials, signing keys and private network services.
2. Before registering a runner, have an organization owner restrict its
   group to this repository and the exact workflow references for that
   group below. Allow public repository access only within these restrictions.
   Labels select hardware. They cannot prevent a different workflow from
   requesting the runner.
3. If the [runner group policy](https://docs.github.com/en/enterprise-cloud%40latest/actions/how-tos/manage-runners/self-hosted-runners/manage-access)
   cannot enforce both restrictions, keep the machines unregistered and
   the readiness variables unset. A repository-wide runner would be
   reachable from modified workflow files on branches.

## Persistent runner exception

The operator accepts the risk that a build can leave changes in a runner
account that affect later jobs. On shared build machines approved by the host
owner, Forest may reuse a runner service and its dedicated OS account
across jobs without a disposable VM.
This exception covers only the following work on protected `main`.

| Restricted group | Permitted work |
| --- | --- |
| `wepp-forest-main` | Linux x64 CI on push and Pages builds on push or manual dispatch |
| `wepp-forest-native` | Linux x64, Windows x64 or Apple Silicon checks after a fresh repository-admin dispatch |

Pull requests, Pages deployment and release qualification stay on
GitHub-hosted runners. Each group keeps its own enable switch and the
repository, workflow and branch restrictions below. Sharing hardware
with WEPPpy or CLIGEN grants neither project access to Forest runners.

Before enabling a persistent runner, verify these controls under its
service account and record the result in the private host inventory.

- Give each runner its own unprivileged account, registration, workspace,
  temporary directory, Cargo home, caches and credentials. Check that it
  cannot read or modify another runner's private files or use administrator
  privileges. Keep shared toolchains read-only to the runner.
- Start each job in a fresh workspace. After success, failure or
  cancellation, stop leftover job processes and clear the job's workspace
  and temporary files before accepting another job. Verify cleanup with a
  test file and process across consecutive jobs. A clean checkout alone
  cannot establish that the account is clean.
- If separation or cleanup fails, take the runner offline. Rebuild the
  account or host as needed and verify the controls again before reuse.
  Follow the [incident steps](#respond-to-suspected-exposure) for suspected exposure.

## Provision routine main builds

Create a dedicated organization group named `wepp-forest-main` with
selected workflow access limited to these two references.

```text
wepp-in-the-woods/wepp-forest-rs/.github/workflows/ci.yml@refs/heads/main
wepp-in-the-woods/wepp-forest-rs/.github/workflows/pages.yml@refs/heads/main
```

Provide Linux x64 runners with the `x86_64-unknown-linux-gnu` label.
Preinstall the Linux tools above, rustfmt for Rust 1.92.0, Python 3.12
as `python3`, Pandoc 3 and the [release lint tools](release-checklist.md#release-note-lint).
Check the runner account can run the locked tests and the [site build](work-packages/20261223_pages_viewer/package.md#local-verification)
without sudo. Give each runner a fresh workspace and its own Cargo directories.
Plan for CI and Pages to start together.

After verifying group restrictions, the applicable host controls, capacity
and branch protection, a repository admin can set the repository variable
`WEPP_MAIN_RUNNERS_READY` to `true`. Leave it unset at organization level.
This selects the group for pushes to protected `main` and manual Pages
builds on that ref. Check the first run's group and confirm VM destruction
or persistent runner cleanup. The build can upload the site artifact.
Only the GitHub-hosted deployment job receives Pages write and OIDC permissions.

With the variable absent or disabled the workflows use GitHub-hosted
Linux. If the pool goes offline while enabled, queued jobs stay queued.
Set the variable to `false`, cancel affected jobs and start fresh runs.
Use a Pages dispatch on `main` to republish. Check both workflows before
re-enabling the pool.

## Provision the optional native check

Use a separate `wepp-forest-native` group with the exact Rust target label.
After checking the group policy, applicable host controls and branch
protection, a repository admin can set the Actions variable
`WEPP_SELF_HOSTED_ENABLED` to `true`. A missing variable denies native work.

The group’s only allowed workflow reference is

```text
wepp-in-the-woods/wepp-forest-rs/.github/workflows/trusted-native.yml@refs/heads/main
```

## Run a trusted check

Only a repository administrator may initiate the native check. Review
the current `main` commit and choose one target. For example, from this
repository an administrator can run

```sh
gh workflow run trusted-native.yml --ref main -f target=aarch64-apple-darwin
```

GitHub may let a writer request a manual workflow. The first job runs
on GitHub-hosted Linux. The [authorization check](../tools/authorize_native.py)
requires a fresh manual dispatch, the protected `main` ref, its current
commit, an allowed target, matching original and triggering actors, and
[effective repository permission](https://docs.github.com/en/rest/collaborators/collaborators#get-repository-permissions-for-a-user)
of `admin`. Missing values and failed API calls block the native job.
No pull request, arbitrary ref, custom command or artifact is accepted.

Start a fresh dispatch for a retry. A partial rerun can reuse a successful
authorization job, so the native job also checks the attempt and actor before
runner assignment. It checks out the exact authorized commit without
persisting credentials. Test changes to the gate with
`python3 -m unittest discover -s tools -p test_authorize_native.py`.

## Respond to suspected exposure

If access looks wrong, disable the affected workflow, clear its enable variable,
cancel outstanding jobs and remove the group’s repository access. Isolate
the machine, preserve audit logs, rotate exposed credentials and rebuild
the environment before reconnecting it.

## Work-package site

The [Pages workflow](../.github/workflows/pages.yml) builds the
[work-package viewer](work-packages/20261223_pages_viewer/package.md)
on Linux using the [routine runner policy](#provision-routine-main-builds).
It reads the full history for document revisions.
Pull requests touching the site build and check a local copy. Only the
main branch can upload and deploy the site. Keep Pages set to GitHub
Actions. To republish, run the workflow on main. The generated HTML and
assets belong in the deployment artifact.
