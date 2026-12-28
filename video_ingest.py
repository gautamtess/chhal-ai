"""English speech ingestion for public YouTube links and small local recordings."""
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

ROOT=Path(__file__).resolve().parent
MEDIA=ROOT/'runtime'/'media-tools'
FORMATS={'.mp4','.mov','.webm','.mkv','.m4a','.wav','.mp3'}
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
    for sec,line in events:
        line=' '.join(html.unescape(line).split())
        line=re.sub(r'(?i)\[(music|applause|laughter)\]','',line).strip()
        if not line or re.search(r'(?i)\b(\w+)(?:[ ,.]+\1\b){5}',line):
            continue
        if group and (sec-start>=32 or len(' '.join(group))+len(line)>480):
            result.append(stamp(start)+' '+' '.join(group))
            group=[]
        if not group:
            start=sec
        group.append(line)
    if group:
        result.append(stamp(start)+' '+' '.join(group))
    body='\n\n'.join(result)
    if len(set(re.findall('[a-z]+',body.lower())))<12 or len(body)>1000000:
        raise ValueError('No usable English speech found. Upload a transcript instead.')
    return body


def captions(path,offset=0):
    data=json.loads(path.read_text(encoding='utf8'))
    return passages(((e['tStartMs']/1000+offset,
                      ''.join(s.get('utf8','') for s in e.get('segs',[])))
                     for e in data['events'] if 'tStartMs' in e))


def run(args,timeout):
    env={k:v for k,v in os.environ.items() if k.upper()!='GROQ_API_KEY'}
    env['PYTHONPATH']=str(ROOT/'vendor')
    try:
        return subprocess.run(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False


def transcribe(path):
    ff=next(MEDIA.rglob('ffmpeg*.exe'),None) or next((ROOT/'vendor'/'imageio_ffmpeg').rglob('ffmpeg*.exe'),None)
    whisper=MEDIA/'whisper'/'Release'/'whisper-cli.exe'
    model=MEDIA/'en.bin'
    if not ff or not whisper.exists() or not model.exists():
        raise ValueError('Local Whisper tools unavailable. Upload English captions instead.')
    wav=path.parent/'speech.wav'
    if not run([ff,'-nostdin','-v','error','-protocol_whitelist','file,pipe',
                '-format_whitelist','mov,matroska,webm,wav,mp3,aac','-i',path,
                '-vn','-t','3601','-ar','16000','-ac','1','-c:a','pcm_s16le',wav],180):
        raise ValueError('Cannot read recording. Provide an English transcript.')
    if wav.stat().st_size>3600*32000+1024:
        raise ValueError('Local transcription supports recordings up to one hour.')
    out=path.parent/'speech'
    if not run([whisper,'-m',model,'-t','3','-bs','1','-bo','1','-mc','0','-osrt','-np',
                '-f',wav,'-of',out],3600) or not out.with_suffix('.srt').exists():
        raise ValueError('Local transcription failed. Upload a text transcript.')
    text=out.with_suffix('.srt').read_text(encoding='utf8')
    events=[]
    for block in re.split(r'\n\s*\n',text.strip()):
        lines=block.splitlines()
        if len(lines)>=3 and '-->' in lines[1]:
            h,m,s=map(int,lines[1][:8].split(':'))
            events.append((3600*h+60*m+s,' '.join(lines[2:])))
    return passages(events)


def ingest(code=None,raw=None,suffix=None):
    if not SLOT.acquire(blocking=False):
        raise ValueError('Another video is processing. Try again after it finishes.')
    try:
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            if code:
                if not re.fullmatch('[a-zA-Z0-9_-]{11}',code):
                    raise ValueError('Invalid video ID.')
                url='https://www.youtube.com/watch?v='+code
                cmd=[sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--js-runtimes','node',
                     '--socket-timeout','12','--retries','1','--extractor-retries','1','--no-progress']
                run(cmd+['--skip-download','--write-auto-subs','--write-subs','--sub-langs','en,en-US,en-GB',
                         '--sub-format','json3','-o',folder/'captions.%(ext)s',url],90)
                for sub in sorted(folder.glob('*.json3')):
                    try:
                        return captions(sub),'YouTube captions'
                    except (ValueError,KeyError,TypeError):
                        continue
                path=folder/'audio'
                if not run(cmd+['-f','bestaudio[protocol=https][language^=en]/bestaudio[protocol=https][language=?und]',
                                '--max-filesize','80M','-o',path,url],240) or not path.exists():
                    raise ValueError('English captions and audio unavailable. Upload a transcript or try later.')
            else:
                path=folder/('upload'+suffix)
                path.write_bytes(raw)
            return transcribe(path),'Local Whisper'
    finally:
        SLOT.release()

