import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

package = Path(__file__).parents[1] / "custom_components/formula_series"
spec = importlib.util.spec_from_file_location("assets", package / "assets.py")
assets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assets)


class CardInstallationTests(unittest.TestCase):
    def test_first_install_and_idempotence(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp)
            target = config / "www/ha-formulaseries/formula-series-card.js"
            self.assertTrue(assets.install_card(config))
            self.assertEqual(target.read_bytes(), (package / "frontend/formula-series-card.js").read_bytes())
            logo = target.parent / assets.LOGO_FILENAME
            self.assertEqual(logo.read_bytes(), (package / "frontend" / assets.LOGO_FILENAME).read_bytes())
            self.assertEqual(logo.read_bytes()[:4], b"RIFF")
            logo_mtime = logo.stat().st_mtime_ns
            mtime = target.stat().st_mtime_ns
            self.assertFalse(assets.install_card(config))
            self.assertEqual(target.stat().st_mtime_ns, mtime)
            self.assertEqual(logo.stat().st_mtime_ns, logo_mtime)

    def test_replaces_old_version_without_touching_other_resources(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "www/ha-formulaseries/formula-series-card.js"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"old card")
            unrelated = target.parent / "other.js"
            unrelated.write_bytes(b"keep")
            self.assertTrue(assets.install_card(temp))
            version = json.loads((package / "manifest.json").read_text())["version"]
            self.assertIn(version.encode(), target.read_bytes())
            self.assertEqual(unrelated.read_bytes(), b"keep")
            self.assertFalse(list(target.parent.glob(".formula-card-*")))
