"""Disk-backed ingestion tests. No user files, network, or accounts."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave
import zipfile

import knowledge
import video_ingest as video


class LargeSourceTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)

    def test_file_limits_are_checked_before_parsing(self):
        expected={'.txt':25,'.md':25,'.pdf':100,'.docx':50,'.m4a':500,'.mp3':500,
                  '.wav':500,'.mov':2048,'.mp4':2048,'.mkv':2048,'.webm':2048}
        for suffix,mib in expected.items():
            with self.subTest(suffix=suffix):
                path=self.root/('material'+suffix)
                path.touch()
                size=mib*1024**2
                self.assertEqual(knowledge.FILE_LIMITS[suffix],size)
                with patch.object(Path,'stat',return_value=os.stat_result([0]*6+[size+1,0,0,0])), \
                     patch.object(Path,'open',side_effect=AssertionError('oversized file opened')):
                    with self.assertRaises(ValueError):
                        if suffix in video.FORMATS:
                            video.ingest(path=path)
                        else:
                            knowledge.extract_path(path)

    def test_path_text_beyond_legacy_request_size(self):
        path=self.root/'staged.part'
        block=b'One practical question deserves a thoughtful answer.\n'*1024
        with path.open('wb') as stream:
            for _ in range(210):
                stream.write(block)
            stream.write(b'\nEnd marker.')
        self.assertGreater(path.stat().st_size,10*1024**2)
        with patch.object(Path,'read_bytes',side_effect=AssertionError('whole file read')):
            text=knowledge.extract_path(path,'.MD')
        self.assertTrue(text.endswith('End marker.'))
        chunks=knowledge.chunks(text)
        self.assertTrue(any('End marker.' in part for part in chunks))
        self.assertTrue(all(0<len(part)<=640 for part in chunks))
        with self.assertRaisesRegex(ValueError,'cancelled'):
            knowledge.extract_path(path,'.md',cancelled=lambda:True)

    def test_path_docx_streaming_and_safe_markup(self):
        path=self.root/'input.docx'
        opening='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        def write(xml):
            with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr('word/document.xml',xml)
                archive.writestr('word/drawing.xml','not part of the body')
        write(opening+' '*(9*1024**2)+'<w:p><w:t>First</w:t></w:p><w:p><w:t>Last</w:t></w:p></w:document>')
        self.assertEqual(knowledge.extract_path(path),'First\nLast')
        write('<!DOCTYPE d [<!ENTITY a "secret">]>'+opening+'<w:p><w:t>&a;</w:t></w:p></w:document>')
        with self.assertRaises(ValueError):
            knowledge.extract_path(path)

    def test_path_pdf_uses_seekable_file(self):
        from test_knowledge import sample_pdf
        path=self.root/'input.pdf'
        path.write_bytes(sample_pdf())
        with patch.object(Path,'read_bytes',side_effect=AssertionError('whole file read')):
            self.assertIn('Hello from a text layer',knowledge.extract_path(path))

    def test_segments_are_bounded_and_timestamps_are_absolute(self):
        pcm=self.root/'audio.pcm'
        with pcm.open('wb') as stream:
            stream.truncate((2*video.SEGMENT_SECONDS+3)*video.PCM_BYTES_PER_SECOND)
        progress=[]
        durations=[]
        def recognize(args,timeout,cancelled):
            with wave.open(str(args[args.index('-f')+1]),'rb') as recording:
                durations.append(recording.getnframes()/recording.getframerate())
            out=Path(args[args.index('-of')+1])
            out.with_suffix('.srt').write_text('1\n00:00:01,000 --> 00:00:02,000\nTest message\n')
            return True
        with patch.object(video,'run',side_effect=recognize):
            events=list(video._events(pcm,self.root,'whisper','model',lambda a,b:progress.append((a,b)),None))
        self.assertEqual([t for t,_ in events],[1,601,1201])
        self.assertEqual(durations,[600,600,3])
        self.assertEqual(progress,[(0,1203),(600,1203),(1200,1203),(1203,1203)])

    def test_recording_duration_limit_and_cancel(self):
        pcm=self.root/'audio.pcm'
        self.assertEqual(video.MAX_SECONDS,14400)
        with patch.object(Path,'stat',return_value=os.stat_result([0]*6+[14400*32000+2,0,0,0])), \
                patch.object(video,'run',side_effect=AssertionError('oversize transcription')):
            with self.assertRaisesRegex(ValueError,'four hours'):
                list(video._events(pcm,self.root,'whisper','model',None,None))
        path=self.root/'staged.bin'
        path.write_bytes(b'placeholder')
        with self.assertRaisesRegex(ValueError,'cancelled'):
            video.ingest(path=path,suffix='.mp4',cancelled=lambda:True)
        with patch.object(video,'transcribe',return_value='speech') as transcribe:
            self.assertEqual(video.ingest(path=path,suffix='.mp4'),('speech','Local Whisper'))
            self.assertEqual(transcribe.call_args.args[0],path)
        self.assertEqual(path.read_bytes(),b'placeholder')

    @unittest.skipUnless(os.environ.get('CHHAL_TEST_SPEECH')=='1','Optional real Windows speech test')
    def test_real_segmented_video(self):
        path=self.root/'recording.wav'
        subprocess.run(['pwsh.exe','-NoProfile','-NonInteractive','-Command',"""
            $ErrorActionPreference='Stop'
            Add-Type -AssemblyName System.Speech
            $speaker=[System.Speech.Synthesis.SpeechSynthesizer]::new()
            try {
                $speaker.SetOutputToWaveFile((Join-Path (Get-Location) 'recording.wav'))
                $speaker.Speak('The orchard opens every Tuesday morning. Our volunteers collect fresh apples and pears in wooden baskets. Families can visit the farm and meet our friendly gardeners. The bakery stays open until Friday evening and serves hot bread.')
            } finally { $speaker.Dispose() }
        """],cwd=self.root,check=True,timeout=45)
        # A blank, uncompressed video track pushes the test past the legacy
        # upload size without downloading any third-party audio or imagery.
        ff=next(video.MEDIA.rglob('ffmpeg*.exe'),None) or next((video.ROOT/'vendor'/'imageio_ffmpeg').rglob('ffmpeg*.exe'))
        movie=self.root/'recording.mov'
        subprocess.run([ff,'-v','error','-f','lavfi','-i','color=c=black:s=240x180:r=12',
                        '-i',path,'-shortest','-c:a','pcm_s16le','-c:v','rawvideo',
                        '-pix_fmt','rgb24','-threads','1',movie],check=True,timeout=60)
        self.assertGreater(movie.stat().st_size,10*1024**2)
        progress=[]
        with patch.object(video,'SEGMENT_SECONDS',8):
            body,method=video.ingest(path=movie,progress=lambda a,b:progress.append((a,b)))
        self.assertEqual(method,'Local Whisper')
        self.assertGreaterEqual(len(progress),3)
        self.assertEqual(*progress[-1])
        self.assertIn('tuesday',body.casefold())
        self.assertIn('bread',body.casefold())
        self.assertEqual(set(self.root.iterdir()),{path,movie})
