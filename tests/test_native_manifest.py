import json
import pathlib
import unittest

class NativeManifestTests(unittest.TestCase):
    def test_no_extra_packages(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        manifest=json.loads((root/'custom_components/findmy_live/manifest.json').read_text())
        self.assertEqual(manifest['requirements'], [])
        source=(root/'custom_components/findmy_live/providers.py').read_text()
        self.assertNotIn('from pyicloud',source)
        self.assertNotIn('from findmy import',source)
