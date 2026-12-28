"""Run with python -m unittest discover -s tests -p test_knowledge.py."""
import io
import unittest
import bundles
import hybrid
import zipfile
from email.message import Message
from pathlib import Path
from unittest.mock import patch, MagicMock

import knowledge as k

ROOT = Path(__file__).resolve().parents[1]


def document(xml):
    data = io.BytesIO()
    with zipfile.ZipFile(data,'w') as archive:
        archive.writestr('word/document.xml',xml)
    return data.getvalue()


def sample_pdf():
    # Build a tiny, valid, single-page text layer without another dependency.
    stream = b'BT /F1 15 Tf 12 55 Td (Hello from a text layer) Tj ET'
    objects = [b'<</Type /Catalog /Pages 2 0 R>>',
               b'<</Type /Pages /Kids [3 0 R] /Count 1>>',
               b'<</Type /Page /Parent 2 0 R /MediaBox [0 0 300 100] /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>>>>',
               b'<</Length %d>>\nstream\n'%len(stream)+stream+b'\nendstream',
               b'<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>']
    pdf = bytearray(b'%PDF-1.4\n')
    xref = bytearray(b'xref\n0 6\n0000000000 65535 f \n')
    for i,data in enumerate(objects,1):
        xref.extend(b'%010d 00000 n \n'%len(pdf))
        pdf.extend(b'%d 0 obj\n'%i+data+b'\nendobj\n')
    return bytes(pdf+xref+b'trailer\n<</Size 6 /Root 1 0 R>>\nstartxref\n%d\n%%%%EOF'%len(pdf))


class TestKnowledge(unittest.TestCase):
    def test_formats(self):
        for ext in ('txt','md'):
            self.assertEqual(k.extract_file('X.'+ext,b'\xef\xbb\xbfHello'),'Hello')
        xml = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Blue</w:t></w:r><w:r><w:t> sky</w:t></w:r></w:p></w:document>'
        self.assertEqual(k.extract_file('X.DOCX',document(xml)),'Blue sky')
        self.assertIn('Hello from a text layer',k.extract_file('X.pdf',sample_pdf()))

    def test_reject_bad_inputs(self):
        for path,data in [('a.docx',b'junk'),('bad.docx',document('<!DOCTYPE x><x/>')),
                          ('x.txt',b'\0abc'),('x.pdf',b'plain text'),('x.cmd',b'hello'),
                          ('x.md',b''),('x.md',b'x'*1_000_001)]:
            self.assertRaises(ValueError,k.extract_file,path,data)

    def test_ssrf(self):
        with patch('knowledge.http.client.HTTPSConnection') as conn:
            for url in ('http://any.org','file:///etc/hosts','https://user:pw@host',
                        'https://127.0.0.1','https://[::1]','https://internal.local','https://test.org:444/',
                        'https://169.254.169.254/latest/', 'https://192.168.0.1'):
                self.assertRaises(ValueError,k.extract_url,url)
            with patch('knowledge.socket.gethostbyname',return_value='10.0.0.1'):
                self.assertRaises(ValueError,k.extract_url,'https://fake.org')
            conn.assert_not_called()

    def test_url(self):
        conn = MagicMock()
        res = conn.getresponse.return_value
        res.headers = Message()
        res.headers['Content-Type']='text/html'
        res.status=200
        res.getheader.return_value=None
        res.read1.side_effect=[b'<p>Keep</p><script>alert(1)</script><nav>Menu</nav>',b'']
        with patch('knowledge.http.client.HTTPSConnection',return_value=conn), \
             patch('knowledge.socket.gethostbyname',return_value='1.1.1.1') as resolve, \
             patch('knowledge.socket.create_connection') as connect:
            self.assertEqual(k.extract_url('https://example.org/path'),'Keep')
            conn._create_connection(('example.org',443))
            connect.assert_called_once_with(('1.1.1.1',443),timeout=8)
            resolve.assert_called_once()
            res.status=302
            self.assertRaises(ValueError,k.extract_url,'https://example.org/path')

    def test_retrieval(self):
        docs = [dict(text='This passage is about frogs.'),dict(text='This is about frogs and toads.')]
        self.assertFalse(k.ready(docs))
        self.assertFalse(k.ready([docs[0]]*50))
        self.assertEqual(k.retrieve('toads',docs)[0]['text'],docs[1]['text'])
        self.assertFalse(k.retrieve('toads',docs[:1]))
        self.assertFalse(k.retrieve('planes',docs))
        self.assertTrue(all(0<len(c)<=640 for c in k.chunks('x'*5000)))

    def test_sample_prompts(self):
        expected={'jobs':['typefaces','Wozniak','NeXT'],
                  'rick':['Morty','Beth','therapy'],
                  'kishimoto':['Okayama','Dragon Ball','1999'],
                  'gandhi':['Sabarmati','April 6','truth']}
        for name,needles in expected.items():
            p=bundles.load(bundles.ROOT/name)
            photo=ROOT/'public'/p['picture'].lstrip('/')
            self.assertIn('<svg',photo.with_suffix('.svg').read_text(encoding='utf8'))
            if photo.exists():
                self.assertTrue(photo.read_bytes().startswith((b'\xff\xd8\xff',b'\x89PNG')))
            self.assertTrue(k.ready(p['sources']))
            # The original lexical benchmark covered the licensed seed passages.
            seed=[s for s in p['sources'] if 'license' in s]
            self.assertTrue(k.ready(seed))
            for q,needle in zip(p['questions'],needles,strict=True):
                result=k.retrieve(q,seed)[0]
                self.assertIn(needle,result['text'])
                self.assertGreater(result['score'],0.3)
                if name in hybrid.PEOPLE.values():
                    policy,hits=hybrid.route(name,q,[])
                    self.assertEqual(policy,'evidence')
                    self.assertIn(needle,hits[0]['text'])
