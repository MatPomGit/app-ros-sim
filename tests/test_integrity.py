"""No ROS, no container; verifies corruption, missing files and unsafe paths."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ros_sim.integrity import bag_inventory, verify_export


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        bag = self.root / "bag"
        bag.mkdir()
        (bag / "metadata.yaml").write_text("metadata")
        self.db = bag / "bag_0.db3"
        self.db.write_bytes(b"synthetic test fixture")
        self.manifest = {"schema_version": 1, "status": "complete", "files": bag_inventory(self.root)}
        self.write_manifest()

    def write_manifest(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest))

    def test_exact_copy(self):
        self.assertEqual(verify_export(self.root), self.manifest)

    def test_corruption(self):
        self.db.write_bytes(b"corrupted")
        with self.assertRaises(ValueError):
            verify_export(self.root)

    def test_extra_file(self):
        (self.root / "bag" / "extra").write_text("unexpected")
        with self.assertRaises(ValueError):
            verify_export(self.root)

    def test_missing_database(self):
        self.db.unlink()
        with self.assertRaises(ValueError):
            verify_export(self.root)

    def test_path_escape(self):
        self.manifest["files"]["bag/../outside"] = {"bytes": 0, "sha256": "0"*64}
        self.write_manifest()
        with self.assertRaises(ValueError):
            verify_export(self.root)

    def test_symlink(self):
        (self.root / "bag" / "link").symlink_to(self.db)
        with self.assertRaises(ValueError):
            verify_export(self.root)
