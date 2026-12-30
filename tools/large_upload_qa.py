"""Opt-in Windows boundary test. Requires local media tools and 3 GiB free."""
import ctypes
from pathlib import Path
import statistics
import struct
import subprocess
import sys
import time
import unittest
from speech_fixture import make_speech

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_uploads as qa
import server
from uploads import CHUNK


class Boundary(unittest.TestCase):
    setUp=qa.Transfers.setUp
    start=qa.Transfers.start
    # Imported test helpers use disposable accounts and isolated data.
    def test_boundary(self):
        make_speech(self.root)
        ffmpeg=next(p for d in ('vendor','runtime/media-tools') for p in
                    (ROOT/d/'imageio_ffmpeg').rglob('ffmpeg*.exe'))
        subprocess.run([str(ffmpeg),'-loglevel','error','-f','lavfi','-i','color=s=160x120:r=1',
                        '-i','sample.wav','-shortest','-c:v','mpeg4','-c:a','aac','-movflags',
                        '+faststart','clip.mp4'],cwd=self.root,check=True,timeout=60)
        clip=(self.root/'clip.mp4').read_bytes()
        size=2**31
        first=(clip+struct.pack('>I4s',size-len(clip),b'free')).ljust(CHUNK,b'\0')
        blank=bytes(CHUNK)
        job=self.start(size,'clip.mp4')['job']
        ref=dict(id=self.pid,job=job)
        start=time.perf_counter()
        latency=[]
        for offset in range(0,size,CHUNK):
            if offset==size//2:
                server.init()
                self.assertEqual(self.c('resumeUpload',**ref)['ingestion']['offset'],offset)
            qa.push(self.c,self.pid,job,offset,blank if offset else first)
            if offset%(8*CHUNK)==0:
                tick=time.perf_counter()
                self.c('state',activeChat=0)
                latency.append(1000*(time.perf_counter()-tick))
        sent=time.perf_counter()
        self.c('finishUpload',**ref)
        qa.wait_for(self.c,self.pid,'indexed',180)
        profile=self.c('state')['profiles'][0]
        sid=profile['sources'][0]['id']
        body=self.c('readSource',id=self.pid,source=sid)['text'].lower()
        self.assertIn('tuesday',body)
        self.assertIn('apples',body)
        self.assertEqual(next(server.upload_folder(self.pid).iterdir()).stat().st_size,size)
        counters=(ctypes.c_size_t*12)()
        counters[0]=ctypes.sizeof(counters)
        assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),counters,ctypes.sizeof(counters))
        print('Upload %.2fs, processing %.2fs, state p50/p95 %.2f/%.2f ms, Python peak %.1f MiB' %
              (sent-start,time.perf_counter()-sent,statistics.median(latency),
               statistics.quantiles(latency,n=20)[18],counters[1]/2**20))


if __name__=='__main__':
    unittest.main(defaultTest='Boundary.test_boundary')
