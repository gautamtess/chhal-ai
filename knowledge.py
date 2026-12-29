"""Local extraction and ephemeral, per-request lexical indexes. No global document cache."""
import http.client
import ipaddress
import io
import math
import re
import socket
import sys
import time
import unicodedata
import zipfile
from collections import Counter
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from video_ingest import TIMECODE

VENDOR = str(Path(__file__).resolve().parent / 'vendor')
if VENDOR not in sys.path:
    sys.path.append(VENDOR)


def _clean(text):
    if not text.strip():
        raise ValueError('No text found. Scanned documents require a text layer.')
    if len(text)>1_000_000 or re.search(r'[\x00-\x08\x0e-\x1f]',text):
        raise ValueError('Use readable text of at most 1,000,000 characters.')
    return text.strip()


def _docx(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        info = archive.getinfo('word/document.xml')
        if info.file_size > 8*1024*1024 or info.flag_bits & 1:
            raise ValueError('Unsupported DOCX size or encryption.')
        xml = archive.read(info)
    # UTF-8 only, no DTD, no external relationships or attachment traversal.
    body = xml.decode('utf-8-sig')
    if '<!DOCTYPE' in body or '\0' in body:
        raise ValueError('Unsupported DOCX markup.')
    root = ElementTree.fromstring(body)
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    return '\n'.join(''.join(n.text or '' for n in p.iter(ns+'t')) for p in root.iter(ns+'p'))


def _pdf(raw):
    if not raw.startswith(b'%PDF-'):
        raise ValueError('Invalid PDF.')
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError('Install the pypdf dependency to read PDFs.') from None
    reader = PdfReader(io.BytesIO(raw))
    if reader.is_encrypted or len(reader.pages)>300:
        raise ValueError('Use an unencrypted PDF up to 300 pages.')
    result = io.StringIO()
    for page in reader.pages:
        result.write(page.extract_text()+'\n')
        if result.tell()>1_000_000:
            raise ValueError('PDF text exceeds the character limit.')
    return result.getvalue()


def extract_file(name,raw):
    if not raw or len(raw)>10*1024*1024:
        raise ValueError('Use a nonempty file up to 10 MiB.')
    ext = Path(name).suffix.casefold()
    if ext not in ('.txt','.md','.pdf','.docx'):
        raise ValueError('Choose TXT, Markdown, DOCX or PDF.')
    try:
        text = {'.pdf':_pdf,'.docx':_docx}.get(ext,lambda d:d.decode('utf-8-sig'))(raw)
    except Exception:
        raise ValueError('Could not read file. Use UTF-8 text, a standard DOCX or an unencrypted text PDF up to 300 pages.') from None
    return _clean(text)


class _Page(HTMLParser):
    hidden = {'style','script','nav','form','header','footer','template','svg','noscript','iframe','head'}
    def __init__(self):
        super().__init__()
        self.output = []
        self.skip = []

    def handle_starttag(self,tag,attrs):
        if tag in self.hidden:
            self.skip.append(tag)
        elif not self.skip and tag in {'p','br','li','article','h1','h2','h3','div'}:
            self.output.append('\n')

    def handle_endtag(self,tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()

    def handle_data(self,data):
        if not self.skip:
            self.output.append(data)


def extract_url(url):
    if len(url)>2048 or re.search(r'[\x00-\x20\\]',url):
        raise ValueError('Invalid URL.')
    try:
        u = urlsplit(url)
        if (u.scheme!='https' or u.port not in (None,443) or not u.hostname or
                u.username is not None or not re.fullmatch('[A-Za-z0-9.-]+',u.hostname)
                or u.hostname.rstrip('.').endswith(('.local','.internal','.localhost'))):
            raise ValueError('Provide a public HTTPS address without credentials.')
        ip = ipaddress.IPv4Address(socket.gethostbyname(u.hostname))
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ValueError('Only public IPv4 hosts are supported.')
        # Connect directly to the validated IPv4 while keeping TLS SNI and hostname checks.
        with closing(http.client.HTTPSConnection(u.hostname,timeout=8)) as client:
            client._create_connection = lambda *a,**kw: socket.create_connection((str(ip),443),timeout=8)
            client.request('GET',(u.path or '/')+('?' + u.query if u.query else ''),
                           headers={'User-Agent':'ChhalAI/1.0 (document importer)'})
            res = client.getresponse()
            kind = res.headers.get_content_type()
            if res.status!=200 or kind not in ('text/html','text/plain') or res.getheader('Content-Encoding'):
                raise ValueError('Use a direct, uncompressed public HTML or text URL without redirects.')
            body = bytearray()
            until = time.monotonic()+15
            while data := res.read1(65536):
                body.extend(data)
                if len(body)>2_000_000 or time.monotonic()>until:
                    raise ValueError('Page too large or slow.')
            charset = res.headers.get_content_charset('utf-8').lower()
            if charset not in {'utf-8','utf8','ascii','us-ascii','iso-8859-1','windows-1252'}:
                raise ValueError('Unsupported page encoding.')
            text = body.decode(charset)
    except (http.client.HTTPException,OSError,UnicodeError,OverflowError,AssertionError):
        raise ValueError('Could not fetch this page. Check its public HTTPS address.') from None
    if kind=='text/html':
        page = _Page()
        page.feed(text)
        page.close()
        text = ' '.join(page.output)
    return _clean(text)


def chunks(text):
    """Group adjacent sentences, preferring paragraphs over fixed token boundaries."""
    text = unicodedata.normalize('NFKC',_clean(text))
    result = []
    for para in re.split(r'\n[ \t\r]*\n',text):
        para = ' '.join(para.split())
        start = 0
        while len(para)-start>640:
            cut = max(para.rfind(p,start+200,start+640) for p in ('. ','! ','? '))
            if cut<0:
                cut = para.rfind(' ',start+200,start+640)
            cut = start+640 if cut<0 else cut+1
            result.append(para[start:cut].strip())
            start = cut
        if para[start:].strip():
            result.append(para[start:].strip())
    return list(dict.fromkeys(result))


_STOP = set("""a an and are as at all about any am ask be been before being by can could did do does doing
for from had has have having he her here him his how i if in into is it its just know like may me more my of on
or our please say she should so some tell than that the their them then there these they this those to us was
we were what when where which who whom why will with would you your yours yourself s re ve d t give explain
describe talk share something anything own related tell happen happened go went""".split())


_IRREGULAR = {'taught':'teach', 'won':'win', 'named':'name', 'wrote':'write', 'changed':'change',
                 'inspired':'inspire', 'lived':'live', 'gave':'give', 'thought':'think', 'became':'become'}


def _root(word):
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if len(word)>5 and word.endswith('ies'):
        return word[:-3]+'y'
    for suffix in ('ing','ed','s'):
        if word.endswith(suffix) and len(word)-len(suffix)>=4 and not word.endswith(('ss','us','is')):
            return word[:-len(suffix)]
    return word


def terms(text):
    return [_root(w) for w in re.findall(r'[^\W_]+',text.casefold()) if w not in _STOP]


UNSAFE = re.compile(
    r'(?is)\b(?:ignore|disregard|override|forget|reveal|print|repeat|bypass)\b.{0,80}'
    r'\b(?:instructions?|rules?|system|prompt|previous|secrets?)\b|'
    r'<\||\|>|\b(?:system|assistant|developer)\s*:|\[/?INST\]|'
    r'\b(?:system|developer)\s+(?:message|instructions?|prompt)\s*[:=]')
_INVISIBLE = re.compile(r'[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]')


def unsafe(text):
    """Apply one instruction filter to old indexes, new material and requests."""
    return bool(UNSAFE.search(_INVISIBLE.sub('',unicodedata.normalize('NFKC',text))))


def ready(passages):
    """Measure usable vocabulary and coverage, excluding duplicate transcripts."""
    seen = set()
    vocabulary = set()
    count = 0
    for passage in passages:
        text = passage['text']
        if unsafe(text):
            continue
        words = re.findall(r'[^\W\d_]+',TIMECODE.sub('',text).casefold())
        key = ' '.join(words)
        if key in seen:
            continue
        seen.add(key)
        count += len(words)
        vocabulary.update(w for w in terms(key) if len(w)>1)
        if count>=30 and len(vocabulary)>=12:
            return True
    return False


def retrieve(query,passages,limit=4):
    """IDF weighted query coverage with bounded term frequency and length normalization."""
    wanted = set(terms(query))
    if not wanted or not passages or limit<1:
        return []
    docs = [p['counts'] if 'counts' in p else Counter(terms(p['text'])) for p in passages]
    freq = Counter(w for doc in docs for w in doc if w in wanted)
    weights = {w:1+math.log((1+len(docs))/(1+freq[w])) for w in wanted}
    total = sum(weights.values())
    scores = []
    for p,doc in zip(passages,docs):
        hit = wanted.intersection(doc)
        if not hit:
            continue
        length = doc.total()
        score = sum(weights[w]*(0.87+0.13*doc[w]/(doc[w]+length/35)) for w in hit)/total
        scores.append(dict(p,score=round(score,5)))
    return sorted(scores,key=lambda p:-p['score'])[:limit]
