"""Check every bundled profile and the offline catalog tool without network calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import bundles
import hybrid
from tools import import_catalog


class BundleTests(TestCase):
    def test_roster_and_components(self):
        profiles={p['name']:p for p in bundles.profiles()}
        self.assertEqual(set(profiles),{'jobs','rick','gandhi','kishimoto'})
        for key,p in profiles.items():
            with self.subTest(key=key):
                folder=bundles.ROOT/key
                self.assertEqual({f.name for f in folder.glob('*.json')},
                                 {'profile.json','knowledge.json','behaviour.json','catalog.json'})
                self.assertTrue(p['style'].strip())
                self.assertTrue(p['sources'])
                self.assertEqual(p['sources'],hybrid.records(key))
                self.assertEqual(bool(hybrid.cues(key)),key in hybrid.PEOPLE.values())
                self.assertEqual(bool(hybrid.catalog_rows(key)),key in hybrid.PEOPLE.values())

    def test_catalog_output_path(self):
        self.assertEqual(import_catalog.PERSONALITIES,bundles.ROOT)
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for key in hybrid.PEOPLE.values():
                (root/key).mkdir()
            with patch.object(import_catalog,'PERSONALITIES',root), \
                 patch.object(import_catalog,'entries',side_effect=lambda n:[{'text':str(n)}]):
                import_catalog.build()
            self.assertEqual(len(bundles.component(root/'rick','catalog')),1)
            self.assertEqual(len(bundles.component(root/'kishimoto','catalog')),3)
