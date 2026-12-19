"""Routine checks that stop before the subhourly diagnostic build."""
import unittest
from unittest.mock import patch

import subhourly
from subhourly_replays import SubhourlyCase


class SubhourlyChecks(SubhourlyCase):
    def test_modified_cache_is_rejected(self):
        with patch.object(subhourly, "BUILD", self.work):
            def stage(name):
                tree = self.work / name
                tree.mkdir()
                (tree / "model.rs").write_text("original")
                return subhourly.cache_source(tree)

            cached = stage("first")
            self.assertEqual(stage("repeat"), cached)
            (cached / "model.rs").write_text("modified")
            with self.assertRaisesRegex(ValueError, "cache changed"):
                stage("altered")
            (cached / "model.rs").write_text("original")
            (cached / "build.rs").write_text("extra")
            with self.assertRaisesRegex(ValueError, "cache changed"):
                stage("extra")

    def test_bad_step_and_existing_destination(self):
        output, _ = self.probe(7, "out", success=False)
        self.assertFalse(output.exists())
        output.mkdir()
        sentinel = output / "keep"
        sentinel.write_text("existing")
        self.probe(5, "out", success=False)
        self.assertEqual(sentinel.read_text(), "existing")


if __name__ == "__main__":
    # Preserve the documented full harness command. Discovery only sees the checks above.
    from subhourly_replays import Subhourly

    unittest.main()
