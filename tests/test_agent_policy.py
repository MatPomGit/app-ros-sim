"""Structural regression checks for the scoped agent governance contract."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("android", "desktop", "sensor", "unity", "web")


class AgentPolicyTests(unittest.TestCase):
    def test_parent_and_profile_instructions_present(self):
        self.assertTrue((ROOT / "AGENTS.md").is_file())
        self.assertTrue((ROOT / ".github/AGENT_WORKFLOW.md").is_file())
        for profile in PROFILES:
            with self.subTest(profile=profile):
                path = ROOT / "profiles" / profile / "AGENTS.md"
                self.assertTrue(path.is_file())
                content = path.read_text(encoding="utf-8")
                self.assertIn("../../AGENTS.md", content)
                self.assertIn("../../.github/AGENT_WORKFLOW.md", content)
                self.assertIn("README.md", content)

    def test_root_requires_evidence_and_release_boundary(self):
        policy = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for required in ("R0", "R1", "R2", "R3", "PASS", "NOT_RUN",
                         "DoR", "DoD", "Research Autopilot",
                         "dokładnym HEAD SHA", "nie jest GitHub"):
            with self.subTest(required=required):
                self.assertIn(required, policy)

    def test_workflow_makes_delivery_states_explicit(self):
        workflow = (ROOT / ".github/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
        for required in ("Definition of Ready", "Definition of Done",
                         "ISSUE", "DoR", "DoD", "review", "merge",
                         "runtime", "NOT_APPLICABLE"):
            with self.subTest(required=required):
                self.assertIn(required.lower(), workflow.lower())


class StoragePolicyTests(unittest.TestCase):
    def test_storage_policy_cases(self):
        import ast
        import re
        import tempfile

        # Execute only the pure linter from the existing validator; this
        # keeps this test independent of other template dependencies.
        source = (ROOT / "scripts/validate_repository.py").read_text(encoding="utf-8")
        node = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == "storage_policy_errors")
        scope = {"Path": Path, "re": re}
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<storage-linter>", "exec"), scope)
        lint = scope["storage_policy_errors"]
        cases = {
            "- uses: gradle/actions/setup-gradle@v6\n  env:\n    cache-disabled: true": True,
            "- uses: actions/setup-node@v6\n  env:\n    package-manager-cache: false": True,
            "- uses: actions/setup-go@v6\n  with:\n    other:\n      cache: false": True,
            "- uses: gradle/actions/setup-gradle@v6\n  with:\n    cache-disabled: true\n  env:\n    OTHER: value": False,
            "- uses: actions/setup-go@v6\n  with:\n    cache: false\n    cache: true": True,
            "uses: actions/checkout@v4": False,
            "# uses: actions/upload-artifact@v4": False,
            "cache: false": False,
            "cache-disabled: true": False,
            "- uses: gradle/actions/setup-gradle@v6\n  with:\n    cache-disabled: true": False,
            "- uses: actions/setup-node@v6\n  with:\n    package-manager-cache: false": False,
            "uses: actions/upload-artifact@v4": True,
            "uses: actions/upload-pages-artifact@v4": True,
            "{'uses': 'actions/cache/save@v4'}": True,
            '{"cache": "pip"}': True,
            "cache: ${{ inputs.cache }}": True,
            "package-manager-cache: true": True,
            "uses: gradle/actions/setup-gradle@v6": True,
            "uses: actions/setup-node@v6": True,
            "uses: actions/setup-go@v6": True,
            "- uses: gradle/actions/setup-gradle@v6\n- name: Other\n  with:\n    cache-disabled: true": True,
            "{uses: gradle/actions/setup-gradle@v6, with: {cache-disabled: true}}": True,
            "run: gh release upload v1 file.zip": True,
            "run: gh api -X POST repos/o/r/actions/artifacts": True,
            "run: npm install @actions/artifact": True,
            "cache-to: type=gha": True,
            "name: site-visual-checks": True,
            "uses: softprops/action-gh-release@v3": True,
            "run: echo $ACTIONS_RESULTS_URL": True,
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workflow = root / ".github/workflows/ci.yml"
            workflow.parent.mkdir(parents=True)
            for snippet, blocked in cases.items():
                with self.subTest(snippet=snippet):
                    workflow.write_text(snippet, encoding="utf-8")
                    self.assertEqual(bool(lint(root)), blocked)


if __name__ == "__main__":
    unittest.main()
