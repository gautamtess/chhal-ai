from collections import Counter
import unittest
from unittest.mock import patch

from tools import v1_quality as quality


class ProductionSuiteTests(unittest.TestCase):
    def test_frozen_fixtures(self):
        self.assertEqual(set(quality.SUITE), {'jobs', 'rick', 'gandhi', 'kishimoto'})
        for key, suite in quality.SUITE.items():
            with self.subTest(key=key):
                sources = {(s['title'], s['text']) for s in quality.hybrid.records(key)}
                self.assertTrue(suite['voice'])
                cases = suite['cases']
                self.assertEqual(Counter(c['category'] for c in cases), dict(
                    fact=10, belief=5, social=5, hypothetical=5, unsupported=5,
                    misleading=5, continuity=5, challenge=5, isolation=3, update=2))
                self.assertEqual(len({tuple(c['questions']) for c in cases}), 50)
                for case in cases:
                    self.assertTrue(case['expected'])
                    multiple = case['category'] in ('continuity', 'update')
                    self.assertEqual(len(case['questions']), 2 if multiple else 1)
                    if 'source' in case and case['category'] != 'update':
                        self.assertIn((case['source'], case['expected']), sources)

    def test_update_is_local_and_ephemeral(self):
        with patch.object(quality.model, 'generate', side_effect=AssertionError):
            for key, suite in quality.SUITE.items():
                profile = quality.bundles.load(quality.bundles.ROOT/key)
                count = len(profile['sources'])
                for case in suite['cases']:
                    if case['category'] == 'update':
                        turns = quality.evaluate(profile, case, 'retrieval')
                        self.assertEqual([t['match'] for t in turns], [True, True])
                        self.assertEqual(len(profile['sources']), count)

    def test_no_cloud_without_consent(self):
        with patch('sys.argv', ['v1_quality.py', 'groq']), patch('sys.stderr'):
            with self.assertRaises(SystemExit) as error:
                quality.main()
            self.assertEqual(error.exception.code, 2)
