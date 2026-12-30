Current roster and factual references are in [New sample sources](../research/NEW-SOURCES.md). Curie, Lincoln and Twain below are historical evaluation fixtures only.

# Knowledge and sample provenance

## Local setup

From the project root, with Python on PATH, run `python -m pip install --only-binary=:all: --target vendor pypdf==7.4.2`. [pypdf](https://pypi.org/project/pypdf/) is BSD-3-Clause. The remaining extractors use Python's standard library. Run `python -m unittest discover -s tests -p test_knowledge.py -v` to test a generated PDF, a DOCX body, TXT, Markdown, simulated network responses, rejection cases, retrieval and sample prompts. No model download is needed for these tests.

Starting the server seeds the four public samples from `personalities/<name>/` on a fresh database. Restarts synchronize changed samples and skip unchanged profiles. For an independent seed run, select a new empty CHHAL_DATA directory outside public/ before starting the server. No Internet connection is required to seed profiles or view portraits. Never put private documents into sample fixtures.

## Source handling

| Upload | Maximum per file |
| --- | --- |
| TXT or Markdown | 25 MiB |
| DOCX | 50 MiB |
| PDF | 100 MiB |
| MP3, WAV or M4A | 500 MiB |
| MP4, MOV, WebM or MKV | 2 GiB |

Keep the tab open while transferring. To resume an interrupted transfer, reselect the original file in Knowledge within seven days. The browser checks the bytes already received. After transfer you can close the tab. Keep the local server running for indexing. Reopen Knowledge to check progress or cancel. A restart reprocesses queued material. A failed or cancelled replacement leaves the previous source available. Only one source per profile can be pending. Other profiles can queue work.

There is no fixed library quota. Allow space for originals, extracted text, indexes, temporary audio and backups. The transfer check accounts for pending uploads and reserves 128 MiB on the data volume. It cannot guarantee sufficient space for all subsequent processing.

Document extraction allows up to 26,214,400 characters. Pasted text and speech transcripts are each limited to one million characters. TXT and Markdown use UTF-8. DOCX imports main-body paragraphs including table paragraphs from UTF-8 document XML up to 64 MiB. It does not follow external relationships or extract attachments. PDF supports at most 300 pages without encryption. Scans need an existing text layer. Captions, headers, reading order and tables can lose structure. The parser runs in-process. Avoid hostile files pending resource isolation and stricter decompression limits.

Use a direct public HTTPS link on port 443 for plain text or HTML up to 2,000,000 bytes. Internal, multicast and reserved IPv4 addresses are rejected, including after name resolution. The connection uses the validated IP while retaining TLS hostname checks. Redirects, compressed transfers, credentials, IPv6-only services and pages requiring browser scripts are unsupported. HTML parsing strips scripts, navigation and other common layout elements. Imported text is a snapshot. Fetching an address contacts its operator, so omit secret URL parameters.

Only ingest material you have permission to use. The application retains new document uploads under `data/uploads/<profile-id>/`. Back up the entire data folder with the server stopped. Extracted text, passage data, provenance and permission status live in SQLite. Source removal or replacement changes future retrieval. Historical chat responses may still contain previously available text. Sharing chat access can disclose source content through answers even when source browsing is restricted.

## Retrieval and readiness

1. Normalize Unicode and whitespace. Split at blank paragraphs and sentence or word boundaries, limiting each passage to 640 characters. Deduplicate identical passages within a document.
2. Persist passages with the corresponding source. Count distinct passages across that profile toward a readiness threshold of 30 words and 12 distinct normalized content terms. This rejects empty and very repetitive inputs. It cannot measure trustworthiness, personality coverage or factual completeness. A corrupt or irrelevant document can still meet the threshold.
3. Read matching terms from a persistent SQLite index scoped to the authorized profile. Weight matches by inverse document frequency and normalize by total query weight. A bounded term-frequency adjustment slightly favors concise, relevant passages. The score measures lexical coverage, not factual certainty. The engine separately evaluates candidate scores and evidence.
4. Source changes update the index before becoming visible to new requests. Common words can still match many passages. Lexical matching can miss paraphrases or retrieve a related passage that omits the actual answer. Evaluate local embeddings and topic-specific readiness before larger-scale use.

## Historical fixtures

The fixtures contain original first-person dramatizations based on public-domain historical material in the United States. They are simulations, never verbatim quotations. Source titles also serve as topical navigation labels. Editorial notes on linked sites and archive branding are excluded. Each JSON entry identifies the text source and license basis. The clickable links below lead to original works or photographic records. Check territorial rights before redistribution outside the US.

| Profile | Primary texts | Historical portrait on Wikimedia Commons |
|---|---|---|
| Marie Curie | [Pierre Curie, with autobiographical notes, English edition, 1923](https://www.gutenberg.org/files/69617/69617-h/69617-h.htm) | [Henri Manuel, circa 1920](https://commons.wikimedia.org/wiki/File:Marie_Curie_c._1920s.jpg) |
| Abraham Lincoln | [Gettysburg Address, 1863](https://www.nps.gov/liho/learn/historyculture/gettysburgaddress.htm), [Emancipation Proclamation, 1863](https://www.archives.gov/exhibits/featured-documents/emancipation-proclamation/transcript.html), [Second Inaugural Address, 1865](https://www.nps.gov/linc/learn/historyculture/lincoln-second-inaugural.htm) | [Alexander Gardner, 1863](https://commons.wikimedia.org/wiki/File:Abraham_Lincoln_O-77_matte_collodion_print.jpg) |
| Mark Twain | [Life on the Mississippi, 1883](https://www.gutenberg.org/files/245/245-h/245-h.htm) | [A. F. Bradley, 1907, cropped](https://commons.wikimedia.org/wiki/File:Mark_Twain_by_AF_Bradley_%28cropped_2%29.jpg) |

## Historical retrieval checks

Each question in the original three fixture files has a top-passage check in `tests/test_knowledge.py`. These tests check the retrieved evidence before generation. They do not measure AI response quality.

| Question | Expected evidence |
|---|---|
| How did you discover radium? | Fractionating pitchblende, measuring activity, Pierre's participation |
| Why did you name polonium after Poland? | Acknowledgment of Curie's homeland |
| Where were you born? | Warsaw |
| Why did you go to Gettysburg? | Cemetery dedication and soldiers' sacrifice |
| What did the Emancipation Proclamation do? | Freed enslaved people in designated areas in rebellion, with limits |
| How should we treat former enemies? | Charity, reconciliation and care for those harmed |
| Why did you become a steamboat pilot? | Childhood ambition in Hannibal, excitement on a boat's arrival |
| What did Mr. Bixby teach you? | Identifying landmarks at night and memorizing riverbanks |
| How did the river change in your eyes? | A ripple changed from a lovely sight to a possible navigation hazard |

## Original document retention

New file uploads preserve the original bytes in `<CHHAL_DATA>/uploads/<profile-id>/` using a source ID, random identifier, shortened safe name and original file type. SQLite records the supplied filename and storage name. Renaming a profile preserves its folder. Uploaded documents are outside the web root. Anyone with direct access to this directory can read them. Protect the data folder and backups accordingly.

Removing or replacing a source removes its old original after the change succeeds. A failed replacement keeps the old source. Soft-deleted profiles retain documents during the 30-day recovery window. The service retries cleanup at startup and every five minutes. Do not edit the managed folder manually. Pasted text, web snapshots and uploads made before this update have no original file copy. Re-upload old documents using Replace to retain them.

## Video and audio

Use **Knowledge → Add source** and select **Web page or YouTube video** for a public YouTube link, or **Upload document or recording** for MP4, MOV, WebM, MKV, MP3, WAV or M4A. Confirm you have permission. Reopen Knowledge to see the status of an upload once indexing has started. Missing or unusable speech raises an error before replacing the previous source. Local uploads retain their originals under the existing file policy. Link downloads use temporary storage.

The Windows setup installs yt-dlp with Node support, FFmpeg and checksum-verified English Whisper tools. YouTube links use English JSON captions first. When unavailable, the app tries accessible English audio up to 80 MiB. Local speech processing accepts up to four hours of decoded audio, one task at a time. Allow at least 470 MiB free in temporary storage. The worker decodes audio to disk and transcribes ten-minute segments, preserving elapsed timestamps. Access restrictions, rate limits and transcript errors can affect results. Other web links use the HTML importer. No visual scene analysis or speaker identification is performed.

Open **Read** to inspect timestamped passages. Mention the video in a question to focus retrieval on speech. Timed YouTube citations open the corresponding segment. Identical passage text counts once during retrieval. The style suggestion tool samples speech, but owners review and save any voice change. Interviewer speech can appear alongside answers, so verify quotations and names against the recording.

### Interpretation notes for bundled sources

An optional `principle` in a sample knowledge record is an editorial inference from its text. It is neither a quotation nor a new biographical fact. Keep it general and separate from aliases and personality traits. It must contain no benchmark questions, prepared chat replies or instructions. Review it when the source changes.

Only a bundled profile with an exact title and passage match can use that note for hypothetical advice. The local or explicitly selected cloud model adapts the principle to the question. The application labels accepted advice as an interpretation and cites the underlying passage. A rejected draft can fall back to that passage. A missing or unrelated answer can trigger an abstention. User-created profiles use their own retrieved passages even when the display name matches a sample.
