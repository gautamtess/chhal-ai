# Chhal AI 1.0 · Internal verification

This edition runs on a trusted Windows x64 machine. It uses a local database, local document storage and a CPU model. No subscription is required. The package omits accounts, keys, original research media, review photos, model weights and installed dependencies. Setup downloads the required free dependencies.

## Application checks

| Area | Evidence |
| --- | --- |
| Accounts and access | Two owners with multiple profiles, invalid credentials, login persistence, stale sessions, account restrictions, requests, grants, revocation and visibility changes during inference |
| Data | Migration replay, failed replacement rollback, duplicate detection, private file access, independent deletion clocks, recovery and expiry after offline restart |
| Knowledge | Text, Markdown, PDF, DOCX, URL filtering, caption and recording tests, real synthesized speech import and indexed transcript readback |
| Chat | Independent histories, interrupted generation, retry, overlapping writes, pagination, read-only history and provider restrictions |
| Browser | Headless Edge with disposable accounts at 1280×720 and 1920×1080. Tested style suggestions, image changes, live local replies, citations, upload status in another tab and recovery from a rejected URL |
| Optional Groq | Account isolation, encrypted storage, policy, consent and removal exercised with synthetic credentials and offline provider boundaries. Live Groq inference and quota behavior were not tested in release QA |

The checkout passed 155 Python tests and 12 Node UI tests. The two-account Edge journey passed 42 viewport checks with no page errors. A fresh installation on Windows downloaded packages without reusing existing caches and verified the Qwen and speech files. The final package trial reused those installed dependencies after checking the installer and dependency inputs for changes.

## Large-library regression

- Edge exercised a transfer interruption, reload, changed-file rejection, resume at the saved offset, cancellation and paged source reading. HTTP checks covered access denial, restart recovery, damaged bytes, expiry, queued processing, chat during a blocked import and preservation of an existing source on failure.
- A 2 GiB MP4 containing a short synthetic speech clip and an MP4 free-space box was sent in 512 HTTP requests. Reinitializing the database at 1 GiB retained the offset. Transfer took 24.64 s, processing 25.47 s, and the retained original and transcript passed checks. The Python test process peaked at 68.7 MiB, excluding external tools and the browser. Median state request time between chunks was 4.93 ms. This tests transfer size independently of recording length.
- Real local speech crossed shortened segment boundaries. A separate 4 h 2 s decoded track was rejected. Full four-hour recognition throughput remains unmeasured.
- On 10,000 additional synthetic passages, median rare-term search fell from 1,432 to 1.66 ms, and common-term search from 1,638 to 64.3 ms. Results matched. These are local retrieval measurements without inference. Initial sample setup increased from 283 to 474 ms. Warm restart was 21 ms versus 22 ms. Navigation and chat response sizes were unchanged.
- A replay of the 200 cases below compared indexed retrieval with the full scan using recorded histories and answers as stand-ins for model calls. All 228 turns matched on evidence, prompts and processing results. The full generation scores below predate this change. Fresh live checks cover the guide and packaged profiles separately.

## AI quality · previous local generation baseline

The seventh local Qwen run passed the frozen 200-case evaluation with 128/128 applicable accuracy, 200/200 grounding, 196/200 voice, 20/20 continuity, 40/40 unsupported handling and 20/20 isolation. No fabricated direct quotations or private disclosures were observed. One reviewer assessed the public sample cases. They were used to guide tuning. Results on new questions, uploaded material and other models can differ. Separate exploratory questions led to additional conversational fixes. All eight exploratory questions returned relevant replies when repeated after the changes.

| Profile | Accuracy | Voice | Grounding | Median case | Median first token in worker |
| --- | --- | --- | --- | --- | --- |
| Steve Jobs | 32/32 | 49/50 | 50/50 | 3.59 s | 3.34 s |
| Gandhi | 32/32 | 49/50 | 50/50 | 3.41 s | 3.40 s |
| Rick Sanchez | 32/32 | 48/50 | 50/50 | 3.00 s | 2.71 s |
| Masashi Kishimoto | 32/32 | 50/50 | 50/50 | 2.57 s | 2.27 s |

Each profile passed 5/5 continuity, 10/10 unsupported and 5/5 isolation cases. Of 228 turns, 168 called the model and 60 used policy responses without inference. Median case times include policy responses. Identical answers, modes, evidence references and case inputs across the sixth and seventh runs allowed reuse of the existing reviewer scores. This is a repeatability check, not an independent review. The four voice misses involved editorial phrasing, awkward self-reference, a formal reminder and an unclear joke. No end-to-end accuracy claim is made for untested questions or providers.

## Performance on the test computer

The sixth run's median case times ranged from 2.39 to 5.40 seconds across profiles. Some tests overlapped software installation. Cases include policy replies, and cold starts can take longer. In the extracted trial a first local reply took 14.18 seconds and three warm replies took 2.76 to 3.02 seconds. The inference worker peaked at 717 MiB working set during one measurement. The benchmark and worker used 35.6% of four logical CPUs over 15.33 seconds. GPU acceleration is disabled.

For 1,000 synthetic messages and 104 profiles, navigation transferred 129,478 bytes and opening the latest chat page transferred 146,272 bytes. The full response was 548,803 bytes. Corresponding median serialization times were 9.1, 11.8 and 15.4 ms. Median discovery was 6.7 ms, retrieval 7.7 ms, database lookup 0.003 ms and plain text extraction plus indexing 6.8 ms. These are single-machine measurements.

## Limitations and future work

- **Medium · Answer quality.** Relevant excerpts sometimes replace direct advice. A soda substitution question produced the historical account without an explicit conclusion. Topic matching can miss paraphrases. Verify important information against the original. Expand blind scenario testing and improve reasoning on unfamiliar material.
- **Medium · Media.** Link access and caption quality vary. Link tests include simulated network responses. Speech transcription can confuse names or speakers. Upload a corrected transcript when needed. Improve speaker separation and cancellation for long imports.
- **Medium · Local trust.** Email ownership is unverified. Local database text and uploads are readable by anyone with filesystem access. Protect the Windows account and backups. Avoid hostile files. Keep the server on loopback. Improve parser isolation and storage protection before wider use.
- **Low · Scale.** Local requests share a CPU worker. Large collections and concurrent sessions increase latency. Measure sustained simultaneous uploads and large concurrent searches. Recheck dependencies periodically, including the deprecated transitive content-disposition package.

See [setup and recovery](Release.md), [the walkthrough](Walkthrough.md), [data boundaries](backend.md) and [knowledge handling](KNOWLEDGE.md).
