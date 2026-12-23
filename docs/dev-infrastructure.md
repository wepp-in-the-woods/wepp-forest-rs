# Development infrastructure

**Keep untrusted code off local machines.** This repository is public.
Keep pull requests and release qualification on GitHub-hosted runners.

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
a small compile, link and execution test in the disposable environment.
On Windows, `link.exe` can be present while `kernel32.lib` is missing.
Install the x64 Windows SDK component and verify linking. The full hosted
workflow also uses Python 3.12 for packaging and release evidence.

## Protect the machines

A workflow can execute arbitrary code through shell steps, Cargo build
scripts, dependencies and tests. A persistent runner can retain changes
after checkout cleanup. Malicious code may reach signing keys, cached tokens,
other jobs or internal services even when the job has a read-only GitHub
token. See [GitHub’s security guidance](https://docs.github.com/en/actions/reference/security/secure-use#hardening-for-self-hosted-runners).

1. Keep runner software out of personal login sessions and persistent
   development environments. Use a clean, single-job VM with a dedicated
   unprivileged account. Destroy the VM after each job, including failures
   and cancellations. Deny access to host files, Docker sockets, SSH agents,
   deployment credentials, signing keys and private network services.
2. Before registering anything, an organization owner must restrict the
   `wepp-forest-native` runner group to this repository and to the exact
   workflow below. Enable access for this public repository only within
   those restrictions. Labels select hardware. They cannot prevent a
   different workflow from requesting the runner.
3. If the [runner group policy](https://docs.github.com/en/enterprise-cloud%40latest/actions/how-tos/manage-runners/self-hosted-runners/manage-access)
   cannot enforce both restrictions, leave the feature off and the machines
   unregistered. A repository-wide runner would be reachable from other
   workflows, including modified workflow files on branches.
4. Provision a disposable runner in that group with the exact Rust target
   label. After checking the group policy, isolation and branch protection,
   a repository admin can set the Actions variable `WEPP_SELF_HOSTED_ENABLED`
   to `true`. A missing variable denies self-hosted work.

The group’s only allowed workflow reference is

```text
wepp-in-the-woods/wepp-forest-rs/.github/workflows/trusted-native.yml@refs/heads/main
```

## Run a trusted check

Only a repository administrator may initiate self-hosted work. Review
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

If access looks wrong, disable the workflow, clear the enable variable,
cancel outstanding jobs and remove the group’s repository access. Isolate
the machine, preserve audit logs, rotate exposed credentials and rebuild
the environment before reconnecting it.

## Work-package site

The [Pages workflow](../.github/workflows/pages.yml) builds the
[work-package viewer](work-packages/20261223_pages_viewer/package.md)
on GitHub-hosted Linux. It reads the full history for document revisions.
Pull requests touching the site build and check a local copy. Only the
main branch can upload and deploy the site. Keep Pages set to GitHub
Actions. To republish, run the workflow on main. The generated HTML and
assets belong in the deployment artifact.
