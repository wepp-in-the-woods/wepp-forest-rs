"""Fail closed before a self-hosted job can be scheduled."""

import subprocess
import unittest
from unittest.mock import patch

from authorize_native import REPO, TARGETS, authorize


class NativeDispatch(unittest.TestCase):
    def setUp(self):
        self.env = {
            "ENABLED": "true",
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_REF_PROTECTED": "true",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_ACTOR": "maintainer",
            "GITHUB_TRIGGERING_ACTOR": "maintainer",
            "GITHUB_SHA": "a" * 40,
            "REQUESTED_TARGET": TARGETS[0],
        }

    @patch("authorize_native.lookup")
    def test_fresh_admin_dispatch(self, lookup):
        for target in TARGETS:
            with self.subTest(target=target):
                lookup.side_effect = ["admin", self.env["GITHUB_SHA"]]
                self.assertEqual(
                    authorize(dict(self.env, REQUESTED_TARGET=target)), target
                )
                self.assertEqual(
                    lookup.call_args_list[-2].args,
                    ("collaborators/maintainer/permission", ".permission"),
                )
                lookup.assert_called_with("git/ref/heads/main", ".object.sha")

    @patch("authorize_native.lookup")
    def test_untrusted_event_denied_before_api_call(self, lookup):
        for key, values in {
            "GITHUB_REPOSITORY": ["fork/wepp-forest-rs"],
            "GITHUB_EVENT_NAME": [
                "pull_request",
                "pull_request_target",
                "push",
                "workflow_run",
            ],
            "GITHUB_REF": ["refs/heads/other", "refs/tags/main"],
            "GITHUB_REF_PROTECTED": ["false"],
            "GITHUB_RUN_ATTEMPT": ["2"],
            "GITHUB_TRIGGERING_ACTOR": ["another-user"],
            "REQUESTED_TARGET": ["self-hosted", TARGETS[0] + "\ntarget=other"],
            "ENABLED": ["false"],
        }.items():
            for value in values:
                with (
                    self.subTest(key=key, value=value),
                    self.assertRaises(PermissionError),
                ):
                    authorize({**self.env, key: value})
        lookup.assert_not_called()

    @patch("authorize_native.lookup")
    def test_missing_context(self, lookup):
        lookup.return_value = "admin"
        for key in self.env:
            with self.subTest(key=key), self.assertRaises(PermissionError):
                authorize({k: v for k, v in self.env.items() if k != key})

    @patch("authorize_native.lookup")
    def test_only_admin(self, lookup):
        for role in ("maintain", "write", "triage", "read", "none", "", "null"):
            with self.subTest(role=role), self.assertRaises(PermissionError):
                lookup.return_value = role
                authorize(self.env)

    @patch("authorize_native.lookup")
    def test_stale_commit(self, lookup):
        lookup.side_effect = ["admin", "b" * 40]
        with self.assertRaises(PermissionError):
            authorize(self.env)

    @patch("authorize_native.lookup")
    def test_lookup_failure_aborts(self, lookup):
        lookup.side_effect = subprocess.CalledProcessError(1, "gh")
        with self.assertRaises(subprocess.CalledProcessError):
            authorize(self.env)
