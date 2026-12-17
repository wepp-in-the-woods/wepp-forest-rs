"""Authorize a manual build on a GitHub-hosted runner before assigning a private host."""

import os
import subprocess
from urllib.parse import quote

REPO = "wepp-in-the-woods/wepp-forest-rs"
TARGETS = ("aarch64-apple-darwin", "x86_64-pc-windows-msvc", "x86_64-unknown-linux-gnu")


def lookup(endpoint, field):
    return subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/{endpoint}", "--jq", field],
        text=True,
        timeout=30,
    ).strip()


def authorize(env):
    required = {
        "ENABLED": "true",
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_REF_PROTECTED": "true",
        "GITHUB_RUN_ATTEMPT": "1",
    }
    for key, expected in required.items():
        if env.get(key) != expected:
            raise PermissionError(f"Native check denied. Expected {key}={expected}.")
    target = env.get("REQUESTED_TARGET")
    actor = env.get("GITHUB_ACTOR")
    if (
        target not in TARGETS
        or not actor
        or actor != env.get("GITHUB_TRIGGERING_ACTOR")
    ):
        raise PermissionError(
            "Use a fresh dispatch by one administrator on a listed target."
        )
    permission = lookup(
        f"collaborators/{quote(actor, safe='')}/permission", ".permission"
    )
    if permission != "admin":
        raise PermissionError(
            "This check requires repository administrator permission."
        )
    sha = env.get("GITHUB_SHA")
    if not sha or lookup("git/ref/heads/main", ".object.sha") != sha:
        raise PermissionError("Dispatch again from the current protected main commit.")
    return target


if __name__ == "__main__":
    approved = authorize(os.environ)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"target={approved}", file=output)
