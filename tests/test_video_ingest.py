"""Offline tests for video sources, retrieval and BYOK benchmark login."""
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from contextlib import closing
import json
import configure_groq
import engine
import server
import video_ingest as video

TEXT='July 1980 brought success. The team spoke at the press conference and the whole nation celebrated.'


class VideoTests(unittest.TestCase):
    def test_hosts(self):
        for path in ('youtu.be/laGZaS4sdeU?t=5','www.youtube.com/watch?v=laGZaS4sdeU&list=abcd',
                     'youtube.com/shorts/laGZaS4sdeU'):
            self.assertEqual(video.youtube_id('https://'+path),'laGZaS4sdeU')
        self.assertIsNone(video.youtube_id('https://youtube.com.example.org/watch?v=laGZaS4sdeU'))
        with self.assertRaises(ValueError):
            video.youtube_id('https://www.youtube.com/watch?v=bad')

    def test_timed_transcript_and_duplicates(self):
        rows=[]
        for code in ('laGZaS4sdeU','3OFRJ9DD5Kg'):
            url='https://www.youtube.com/watch?v='+code
            def fake_download(args,timeout):
                dest=Path(args[args.index('-o')+1]).parent/'captions.en.json3'
                dest.write_text(json.dumps({'events':[dict(tStartMs=731000,segs=[dict(utf8=TEXT)])]}))
                return True
            with patch.object(video,'run',side_effect=fake_download):
                (name,credit,body,chunks),original=server.extract(dict(url=url,name='video',permission=True))
            self.assertIsNone(original)
            self.assertIn('[00:12:11]',body)
            rows.append(dict(name=name,provenance=credit,chunks=chunks,id=len(rows)))
        hits=engine.select('Test',rows,[],'What happened at the press conference in the video?')
        self.assertEqual(len(hits),1)
        self.assertEqual(len(engine.references(hits)),2)
        self.assertIn('t=731s',engine.references(hits)[0])
        self.assertNotIn('[00:',hits[0]['text'])

    def test_no_footer_or_empty_speech(self):
        with patch.object(video,'run',return_value=False),patch('knowledge.extract_url') as page:
            with self.assertRaises(server.Problem):
                server.extract(dict(name='video',url='https://youtu.be/laGZaS4sdeU',permission=True))
            page.assert_not_called()
        with self.assertRaises(ValueError):
            video.passages([(0,'[Music]'),(1,'no, '*40)])

    def test_audio_fallback(self):
        def download(args,timeout):
            if '-f' in args:
                Path(args[args.index('-o')+1]).write_bytes(b'audio')
            return True
        with patch.object(video,'run',side_effect=download),patch.object(video,'transcribe',return_value=TEXT):
            self.assertEqual(video.ingest('laGZaS4sdeU'),(TEXT,'Local Whisper'))

    def test_benchmark_authentication(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(server,'DATA',Path(tmp)), \
                patch.object(server,'SAMPLES',Path(tmp)/'empty'),patch('builtins.input',return_value='me@example.org'):
            server.init()
            with closing(server.connect()) as db,db:
                db.execute('insert into users(email,digest) values(?,?)',('me@example.org',server.digest('abc12345')))
                db.execute('insert into groq_keys values(?,?)',('me@example.org',server.key_store.protect('me@example.org','test-only')))
            with patch('configure_groq.getpass',return_value='wrong'),self.assertRaises(SystemExit):
                configure_groq.benchmark_key()
            with patch('configure_groq.getpass',return_value='abc12345'):
                self.assertEqual(configure_groq.benchmark_key(),'test-only')

