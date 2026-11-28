"""Guard the source version of the candidate across metadata and package."""
import json
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ros_sim import __version__


class CandidateVersionTests(unittest.TestCase):
    def test_metadata_agrees(self):
        manifest = json.loads((ROOT / "config/component.json").read_text())
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        self.assertEqual(__version__, manifest["version"])
        self.assertEqual(__version__, project["project"]["version"])
        self.assertIn(f'version: "{__version__}"', (ROOT / "CITATION.cff").read_text())
        self.assertIn(f"source_version: {__version__}", (ROOT / "PROJECT_STATE.yaml").read_text())
