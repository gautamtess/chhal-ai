"""English speech ingestion for public YouTube links and local recordings."""
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import BoundedSemaphore
from time import monotonic
from urllib.parse import parse_qs, urlsplit
import wave

ROOT=Path(__file__).resolve().parent
MEDIA=ROOT/'runtime'/'media-tools'
FILE_LIMITS={**dict.fromkeys(('.mp4','.mov','.webm','.mkv'),2*1024**3),
             **dict.fromkeys(('.m4a','.wav','.mp3'),500*1024**2)}
FORMATS=set(FILE_LIMITS)
MAX_SECONDS=4*3600
SEGMENT_SECONDS=600
RATE=16_000
PCM_BYTES_PER_SECOND=RATE*2
MAX_TRANSCRIPT=1_000_000
TIMECODE=re.compile(r'^\[(\d{2}):(\d{2}):(\d{2})\] ')
SLOT=BoundedSemaphore(1)
HOSTS={'youtube.com','www.youtube.com','m.youtube.com','music.youtube.com','youtu.be','www.youtube-nocookie.com'}


def youtube_id(url):
    u=urlsplit(url)
    if u.hostname not in HOSTS:
        return None
    parts=u.path.strip('/').split('/')
    code=''
    if u.hostname=='youtu.be':
        code=parts[0]
    elif parts[0]=='watch':
        code=parse_qs(u.query).get('v',[''])[0]
    elif len(parts)==2 and parts[0] in ('embed','live','shorts'):
        code=parts[1]
    if u.scheme!='https' or not re.fullmatch('[a-zA-Z0-9_-]{11}',code):
        raise ValueError('Use a public HTTPS YouTube video link.')
    return code


def stamp(sec):
    sec=max(0,int(sec))
    return f'[{sec//3600:02}:{sec//60%60:02}:{sec%60:02}]'


def passages(events):
    result=[]
    group=[]
    start=0
    size=0
    for sec,line in events:
        line=' '.join(html.unescape(line).split())
        line=re.sub(r'(?i)\[(music|applause|laughter)\]','',line).strip()
        if not line or re.search(r'(?i)\b(\w+)(?:[ ,.]+\1\b){5}',line):
            continue
        size+=len(line)
        if size>MAX_TRANSCRIPT:
            raise ValueError('Speech transcript is too long. Split the recording and retry.')
        if group and (sec-start>=32 or len(' '.join(group))+len(line)>480):
            result.append(stamp(start)+' '+' '.join(group))
            group=[]
        if not group:
            start=sec
        group.append(line)
    if group:
        result.append(stamp(start)+' '+' '.join(group))
    body='\n\n'.join(result)
    if len(body)>MAX_TRANSCRIPT:
        raise ValueError('Speech transcript is too long. Split the recording and retry.')
    if len(set(re.findall('[a-z]+',body.lower())))<12:
        raise ValueError('No usable English speech found. Upload a transcript instead.')
    return body


def captions(path,offset=0):
    data=json.loads(path.read_text(encoding='utf8'))
    return passages(((e['tStartMs']/1000+offset,
                      ''.join(s.get('utf8','') for s in e.get('segs',[])))
                     for e in data['events'] if 'tStartMs' in e))


def _check(cancelled):
    if cancelled and cancelled():
        raise ValueError('Processing cancelled.')


def run(args,timeout,cancelled=None):
    env={k:v for k,v in os.environ.items() if k.upper()!='GROQ_API_KEY'}
    env['PYTHONPATH']=str(ROOT/'vendor')
    try:
        _check(cancelled)
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0)
        with subprocess.Popen(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,creationflags=flags) as proc:
            try:
                deadline=monotonic()+timeout
                while (remaining:=deadline-monotonic())>0:
                    try:
                        return proc.wait(timeout=min(2,remaining) if cancelled else remaining)==0
                    except subprocess.TimeoutExpired:
                        _check(cancelled)
                return False
            finally:
                if proc.poll() is None:
                    proc.kill()
    except OSError:
        return False


def _events(pcm,folder,whisper,model,progress,cancelled):
    """Materialize one fixed-size WAV at a time. Offsets use decoded samples."""
    total=pcm.stat().st_size
    if total>MAX_SECONDS*PCM_BYTES_PER_SECOND:
        raise ValueError('Local transcription supports recordings up to four hours.')
    if not total or total%2:
        raise ValueError('No readable audio. Provide a transcript instead.')
    duration=(total+PCM_BYTES_PER_SECOND-1)//PCM_BYTES_PER_SECOND
    wav=folder/'segment.wav'
    out=folder/'segment'
    srt=out.with_suffix('.srt')
    if progress:
        progress(0,duration)
    with pcm.open('rb') as stream:
        while stream.tell()<total:
            _check(cancelled)
            offset=stream.tell()//PCM_BYTES_PER_SECOND
            remaining=min(total-stream.tell(),SEGMENT_SECONDS*PCM_BYTES_PER_SECOND)
            with wave.open(str(wav),'wb') as part:
                part.setparams((1,2,RATE,0,'NONE','not compressed'))
                while remaining:
                    block=stream.read(min(remaining,64*1024))
                    if not block:
                        raise ValueError('Incomplete audio. Retry the recording.')
                    part.writeframesraw(block)
                    remaining-=len(block)
            srt.unlink(missing_ok=True)
            if not run([whisper,'-m',model,'-t','2','-bs','1','-bo','1','-mc','0','-osrt','-np',
                        '-f',wav,'-of',out],1800,cancelled) or not srt.is_file():
                raise ValueError('Local transcription failed. Upload a text transcript.')
            if srt.stat().st_size>4*1024**2:
                raise ValueError('Speech transcript is too long. Split the recording and retry.')
            for block in re.split(r'\n\s*\n',srt.read_text(encoding='utf8').strip()):
                lines=block.splitlines()
                if len(lines)>=3 and '-->' in lines[1]:
                    h,m,s=map(int,lines[1][:8].split(':'))
                    yield offset+3600*h+60*m+s,' '.join(lines[2:])
            if progress:
                progress((stream.tell()+PCM_BYTES_PER_SECOND-1)//PCM_BYTES_PER_SECOND,duration)


def transcribe(path,progress=None,cancelled=None):
    ff=next(MEDIA.rglob('ffmpeg*.exe'),None) or next((ROOT/'vendor'/'imageio_ffmpeg').rglob('ffmpeg*.exe'),None)
    whisper=MEDIA/'whisper'/'Release'/'whisper-cli.exe'
    model=MEDIA/'en.bin'
    if not ff or not whisper.exists() or not model.exists():
        raise ValueError('Local Whisper tools unavailable. Upload English captions instead.')
    # Decode once without copying the source or loading it into Python. Limit
    # decoded bytes as well as duration, independent of container metadata.
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        pcm=folder/'audio.pcm'
        ceiling=(MAX_SECONDS+1)*PCM_BYTES_PER_SECOND
        if shutil.disk_usage(folder).free<ceiling+SEGMENT_SECONDS*PCM_BYTES_PER_SECOND+8*1024**2:
            raise ValueError('Free at least 470 MiB in the temporary folder to transcribe recordings.')
        if not run([ff,'-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe',
                    '-format_whitelist','mov,matroska,webm,wav,mp3,aac','-threads','1','-i',path,
                    '-map','0:a:0','-t',str(MAX_SECONDS+1),'-fs',str(ceiling),'-ar',str(RATE),
                    '-ac','1','-f','s16le',pcm],1200,cancelled):
            raise ValueError('Cannot read recording. Provide an English transcript.')
        return passages(_events(pcm,folder,whisper,model,progress,cancelled))


def ingest(code=None,raw=None,suffix=None,*,path=None,progress=None,cancelled=None):
    if not SLOT.acquire(blocking=False):
        raise ValueError('Another video is processing. Try again after it finishes.')
    try:
        _check(cancelled)
        if path is not None:
            path=Path(path)
            kind=(suffix or path.suffix).casefold()
            if kind not in FORMATS or not 0<path.stat().st_size<=FILE_LIMITS[kind]:
                raise ValueError('Use a supported recording up to 500 MiB for audio or 2 GiB for video.')
            return transcribe(path,progress,cancelled),'Local Whisper'
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            if code:
                if not re.fullmatch('[a-zA-Z0-9_-]{11}',code):
                    raise ValueError('Invalid video ID.')
                options={'cancelled':cancelled} if cancelled else {}
                url='https://www.youtube.com/watch?v='+code
                cmd=[sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--js-runtimes','node',
                     '--socket-timeout','12','--retries','1','--extractor-retries','1','--no-progress']
                run(cmd+['--skip-download','--write-auto-subs','--write-subs','--sub-langs','en,en-US,en-GB',
                         '--sub-format','json3','-o',folder/'captions.%(ext)s',url],90,**options)
                for sub in sorted(folder.glob('*.json3')):
                    _check(cancelled)
                    if sub.stat().st_size>16*1024**2:
                        continue
                    try:
                        return captions(sub),'YouTube captions'
                    except (ValueError,KeyError,TypeError):
                        continue
                path=folder/'audio'
                if not run(cmd+['-f','bestaudio[protocol=https][language^=en]/bestaudio[protocol=https][language=?und]',
                                '--max-filesize','80M','-o',path,url],240,**options) or not path.exists():
                    raise ValueError('English captions and audio unavailable. Upload a transcript or try later.')
            else:
                path=folder/('upload'+suffix)
                path.write_bytes(raw)
            return transcribe(path,progress,cancelled),'Local Whisper'
    finally:
        SLOT.release()

