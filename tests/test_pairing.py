import json
import tempfile
import unittest
from pathlib import Path
from provider_report import report, CASES, NAMES

class PairingTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.paths={}
        for provider in ('local','groq'):
            path=Path(tmp.name)/provider
            self.paths[provider]=path
            lines=[]
            for p in NAMES:
                for i,c in enumerate(CASES):
                    lines.append(json.dumps(dict(profile=p,case=c,question=c,elapsed=[1,2,3,0][i],passed=True,
                        answer=dict(calls=int(i<3),mode='social',content='Demo',provider=provider))))
            path.write_text('\n'.join(lines),encoding='utf-8')

    def test_medians_exclude_guard(self):
        result=report(**self.paths)
        self.assertEqual(result.count('2.00s | 4/4'),6)

    def test_missing_or_unmatched(self):
        path=self.paths['groq']
        path.write_text(path.read_text().replace('"question": "fact"','"question": "different"'))
        with self.assertRaises(ValueError):
            report(**self.paths)
        path.write_text('')
        with self.assertRaises(ValueError):
            report(**self.paths)
