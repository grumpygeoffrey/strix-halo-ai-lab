import sys
import unittest
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import themes
import check_gallery as gallery


class Gallery(unittest.TestCase):
    def test_shipped(self):
        names = gallery.check(gallery.ROOT)
        for name, p in themes.PRESETS.items():
            self.assertIn(name.lower(), names)
            self.assertEqual(
                themes.decode((gallery.ROOT / (name.lower() + ".json")).read_bytes()), p
            )

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "gallery"
            shutil.copytree(gallery.ROOT, root)
            (root / "default.json").write_text('"invalid"')
            with self.assertRaises(ValueError):
                gallery.check(root)

    def test_missing_image(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "gallery"
            shutil.copytree(gallery.ROOT, root)
            (root / "orchid.png").unlink()
            with self.assertRaises(ValueError):
                gallery.check(root)

    def test_stray_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "gallery"
            shutil.copytree(gallery.ROOT, root)
            (root / "usage.json").write_text("{}")
            with self.assertRaises(ValueError):
                gallery.check(root)
