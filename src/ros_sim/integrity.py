"""Verify exported experiment files without importing ROS or executing their contents."""
import hashlib
import json
from pathlib import Path, PurePosixPath


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def bag_inventory(root):
    root = Path(root)
    bag = root / "bag"
    if bag.is_symlink() or not bag.is_dir():
        raise ValueError("Missing or unsafe bag directory")
    result = {}
    for path in sorted(bag.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlink in experiment")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("Unexpected bag entry")
        name = path.relative_to(root).as_posix()
        result[name] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    if "bag/metadata.yaml" not in result or not any(name.endswith(".db3") for name in result):
        raise ValueError("Missing bag metadata or database")
    return result


def verify_export(root):
    root = Path(root)
    manifest_path = root / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Missing manifest")
    if manifest_path.stat().st_size > 1_000_000:
        raise ValueError("Oversized manifest")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("Invalid manifest schema")
    expected = manifest.get("files")
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Missing file integrity inventory")
    for name in expected:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or path.parts[:1] != ("bag",):
            raise ValueError("Invalid inventory path")
    actual = bag_inventory(root)
    if actual != expected:
        raise ValueError("Export file inventory or SHA-256 mismatch")
    return manifest
