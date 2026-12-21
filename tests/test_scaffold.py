from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from common.config import configured_path, load_config
from common.paths import CONFIG_PATH, ROOT
from common.results import build_run_manifest, sha256_file


class ScaffoldTests(unittest.TestCase):
    def test_root_and_config_exist(self) -> None:
        self.assertTrue(ROOT.is_dir())
        self.assertTrue(CONFIG_PATH.is_file())

    def test_all_configured_paths_stay_in_repository(self) -> None:
        config = load_config()
        for key in config["paths"]:
            path = configured_path(config, key)
            self.assertTrue(path == ROOT or ROOT in path.parents)

    def test_manifest_contains_reproducibility_fields(self) -> None:
        manifest = build_run_manifest()
        self.assertEqual(manifest["project"]["year"], 2026)
        self.assertIn("config_sha256", manifest)
        self.assertIn("random_seed", manifest)
        self.assertIn("python", manifest)

    def test_sha256_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "value.txt"
            path.write_bytes(b"abc")
            self.assertEqual(
                sha256_file(path),
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            )


if __name__ == "__main__":
    unittest.main()
