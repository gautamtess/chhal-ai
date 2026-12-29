# Chhal AI (छल) · V1.0 for Windows

The personality determines how the chatbot responds. The knowledge base determines what it knows. Neither should compromise the integrity of the other.

**Internal testing edition**
[Read the prototype guide](docs/Prototype.md) for a product overview, verification results and storage boundaries. See [release gates](docs/Production.md), [installation and rollback](docs/Release.md) and [benchmark results](docs/V1-quality-results.md).

## Start here

On the prepared Windows PC, open http://127.0.0.1:8765/. If the service is stopped, double-click Start-Chhal.cmd in this directory, keep the console open and use the address printed. Press Ctrl+C in that console to stop. Use only test data. Create a local account, then open Discover. No credentials are built into the application.

- [Guided product tour](docs/Walkthrough.md)
- [Requirements, decisions and project status](STATUS.md)
- [Account security, configuration and data lifecycle](docs/backend.md)
- [Knowledge guide, example questions and credits](docs/KNOWLEDGE.md)
- [Prototype quality results](docs/Evaluation.md)
- [Rick and Kishimoto hybrid experiment and comparison](docs/hybrid/Report.md)

## Personality files

Each folder under [personalities](personalities/) contains a complete data bundle for one sample. Keep the folder name and profile name identical. Restart the local server after edits.

| File | Contents |
| --- | --- |
| profile.json | Name, description, image reference and suggested questions |
| knowledge.json | Sourced passages and applicable search aliases |
| behaviour.json | Style and situation-specific voice cues |
| catalog.json | Episode and credit records or dated historical events |

Research and licensing notes live in [research](research/). The [catalog importer](tools/import_catalog.py) refreshes Rick and Kishimoto metadata. Historical test inputs stay separate under docs. The existing setup, launch and evaluation commands still work from the project root.

### Sample knowledge and retrieval

In Rick Sanchez and Masashi Kishimoto chats, try “What is the liquid in your portal gun?” or “What is Hinata’s kekkei genkai?” Then ask about the creator’s personal inspiration. A source about a story cannot establish the author's intent. Try “What is a storyboard?” to see a general explanation labeled as unverified. For a metadata lookup try “When did Naruto episode 1 air?” See [catalog licensing](research/catalog.md).

Keep the personalities directory with the app. The server loads those bundled files locally. Curated source summaries appear under Knowledge. Episode titles, dates and selected credits use a separate lookup index. Groq quotas are per model. A rate-limited thread keeps its provider. Pick another available model in a new thread if needed.

## Clean Windows x64 installation

Test host used Python 3.15.2, Node.js 26.14 and Windows curl. Install Python 3.11+ and Node.js 22.9+ x64 on PATH. Allow several GB free. Run from the project directory in PowerShell. Setup requires internet for packages and the public model download. No service account, API key or subscription is needed.

~~~powershell
.\Setup.cmd
.\Start-Chhal.cmd
~~~

Setup uses npm ci with the committed lockfile, a CPU-only native package and disabled install scripts, then pip into vendor and a checksum-verified model into runtime. To check the model again run python fetch_model.py. Copy only project source, dependency manifests, personalities, docs, research, tools, tests, migrations and public assets to another machine. Use a Git archive for the source snapshot. Exclude .env, runtime, vendor, data, local recordings, review photos and any custom private directories. Source distribution does not include the model weights. Keep third-party notices when redistributing dependencies.

On launch server.py initializes SQLite and synchronizes the four built-in profiles in place, preserving their chat histories. To independently initialize a new dataset, set CHHAL_DATA to a fresh directory outside public before launch, as in [the data guide](docs/backend.md). CHHAL_PORT changes the loopback port. CHHAL_MODEL can point to a local instruction-tuned GGUF supported by the runtime. Use an absolute path and repeat evaluation when changing models. The runtime requires a supported chat template. Offline operation after setup excludes URL import.

## Architecture and choices

1. Browser modules, plain CSS and same-origin JSON requests keep the desktop UI portable. No bundler or remote fonts. Python serves static files and application endpoints through a loopback-only threaded HTTP service. This is an internal test server.
2. SQLite persists permissions, accounts, sessions, extracted source text, paragraph chunks and messages. Each request uses the authenticated participant. Generation and downloads happen outside the write lock. The server checks session, profile revision and access again before committing. Jobs run synchronously in request threads. No separate queue or database service is required.
3. knowledge.py validates formats and creates chunks. Retrieval ranks only the current profile’s chunks by weighted lexical overlap with limited morphology and query expansion. The lexical index is computed per request. Dense embeddings and a vector database were deferred to avoid loading another model on an 8 GB PC. This misses paraphrases and does not scale to large libraries. Readiness checks usable volume and diversity, not whether someone’s personality has been captured accurately.
4. engine.py selects evidence, constrains unsupported questions and checks generated text. Recent questions help resolve follow-ups within a single chat. Earlier generated text does not become evidence. Exact-number, quotation, entity and lexical checks can reject a draft and surface a labeled source excerpt. Missing evidence triggers rotating tone-based refusals. These safeguards cannot prove entailment or fully block prompt injection. Knowledge accessible through chat may be reproduced in replies even when full-document browsing is disabled.
5. model.py serializes calls to a persistent Node child through private standard streams, with a 300-second inference timeout after queueing. inference.mjs uses node-llama-cpp 3.22.5 (MIT) on two CPU threads with a 2048-token window, temperature zero and cleared sequence between prompts. [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) is a 491 MB Apache-2.0 general-purpose model. With Local Qwen, retrieval, generation and checks stay on this machine. Model failure returns an error. No cloud fallback.

## Test commands

~~~powershell
python -m unittest discover -s tests -v
node --test tests/ui.test.mjs
python -X utf8 evaluate.py runtime/review-new.jsonl --quick
python -X utf8 evaluate.py runtime/extended-new.jsonl
~~~

Use a fresh results filename each time. The last two commands run live model evaluation, so run them separately from interactive use. The extended prototype set has 30 cases. The V1 evaluation uses 200 cases. Run `python tools/v1_quality.py local` with the public fixtures. The HTTP integration suite starts its own temporary database and port. It isolates generation from deterministic workflow checks. Sample-only reports can be shared, but private transcripts must never enter the repository.

## Conversation routing

Try “Hi How are you?”, “Thank you!” and then “Hi, where were you born?” with Masashi Kishimoto. The first two turns use the selected model without source retrieval. A greeting attached to a question leaves the evidence requirement in place. A social interlude does not become the topic of a later factual follow-up.

Common conversational turns skip retrieval. With Groq enabled, the model handles open-ended turns in context and can request the evidence path for factual questions. Explicit factual patterns also route directly to retrieval. Casual turns can use up to six recent messages in the same conversation, with each message limited to 320 characters. Previous factual replies can be referenced for clarification but cannot authorize a new factual claim. The offline model uses simpler English rules for casual messages. Ambiguous intent, slang and conversational tone still require review.

Run `python -X utf8 evaluate_conversation.py runtime/conversation-new.jsonl` for the seven-turn Groq conversation suite per personality. It uses fixed synthetic prompts and a temporary database. Review each response for relevance, especially after corrections and topic changes. A social label alone does not establish quality.

To repeat the live HTTP checks using an isolated database, run python -X utf8 evaluate_social.py runtime/social-new.jsonl. Use a new filename. Inspect the actual content for naturalness as well as the automated routing checks.

## Personal Groq keys

With a personal key, eligible new chats preselect GPT-OSS 20B. Choose Local Qwen or explicitly consent to Groq before sending. User-created profiles default to **Only me** for Groq, including profiles created before this update. Under **Edit profile → Groq access**, choose **Everyone with chat access** to allow other participants or **Local only** to disable Groq. Style suggestions stay local. Each conversation keeps the model chosen on its first successful turn. If permission is withdrawn, the old cloud chat stays readable. Start a new local chat to continue.

Groq receives prompts, profile name and style, selected chat context and relevant excerpts over HTTPS. The original documents stay local. Permission to read full sources is a separate setting. Avoid personal information. Each request uses only the signed-in participant’s credential, regardless of who owns the profile. Without a personal key, use Local Qwen.

1. Use only an organization on the [Groq Free plan](https://console.groq.com/docs/rate-limits). The app cannot verify billing status from a key. No automatic model substitution, paid upgrade or fallback.
2. Create a [Groq API key](https://console.groq.com/keys). In **Account settings → AI providers · Groq**, enter the key and choose **Validate and save**. Validation checks the Groq model list. This does not guarantee access to every model. Use **Test saved key**, **Validate and replace** or **Remove key** to manage it. To revoke a credential, use the Groq console.
3. Open an eligible profile, choose New chat, then select Groq in the Model list. Replies show the route and server time. Guarded responses with no inference are labeled separately. Rate limits, invalid credentials and connection errors surface in the UI.

### Developer comparisons

Groq benchmarks prompt for your Chhal account email and password and use only your saved personal key. Local runs need no credential. No shared key file is used.

Run python -X utf8 benchmark_roster.py runtime/new-roster-run for the four-model sample benchmark. Use a new directory each time. Compare-Groq.cmd and compare_providers.py replay the archived three-profile comparison only. Raw results and Markdown output go to runtime. The runner spaces Groq calls and uses an isolated temporary SQLite database. It never reads personal chats or uploaded documents.

~~~powershell
python -X utf8 compare_providers.py local runtime/local-run.jsonl
python -X utf8 compare_providers.py groq runtime/groq-run.jsonl
python -X utf8 provider_report.py runtime/local-run.jsonl runtime/paired.md --groq runtime/groq-run.jsonl
~~~

Use new result names for each run. The [Groq chat endpoint](https://console.groq.com/docs/reasoning) supports GPT-OSS 20B, GPT-OSS 120B, Qwen 3.8 27B and ALLaM 2 7B here. All use temperature zero. The first three use low reasoning effort with reasoning output disabled. Completion allowance includes extra capacity for internal reasoning. Same application prompts and retrieval checks apply to both providers. This compares two end-to-end configurations, so model capability, hardware and network all affect results.

### Current four-profile benchmark

See [comparison and transcripts](docs/roster/Report.md) and [sample provenance](research/NEW-SOURCES.md). Run python -X utf8 benchmark_roster.py runtime/another-run from a configured installation for a new set of sample-only records. The script uses transient test accounts, with one independent thread per provider and four separate chats per thread. The reviewed scores in the report apply only to the recorded run. Archived evaluations using the earlier three profiles remain available for historical reference.

## Local-only files

Keep credentials, application data, installed packages, models and generated test runs on the local machine. The reviewed fixture `docs/local-comparison.jsonl` is required by Compare-Groq.cmd. Include all four folders in `personalities/` and the snapshots in `docs/hybrid/control/` when sharing the source. Fresh checkouts use bundled SVG artwork for the four sample profiles. Optional local review photos take precedence when present.

Keep original recordings in the ignored `personalities/<name>/videos/` directories. The application reads timestamped summaries from knowledge.json and editorial cues from behaviour.json. Dropping a file in that directory does not index it. For user profiles, import a recording or YouTube link from **Knowledge → Add source**. See the [speech import guide](docs/KNOWLEDGE.md#video-and-audio). See [recording notes](research/videos.md), [Jobs](research/jobs-research.md), [Gandhi](research/gandhi-research.md) and [historical timelines](research/timelines.md). Restart the application after editing bundled files. Exact historical event queries such as “When was the first iPhone announcement?” use the dated catalog. Other factual questions use ranked passages.
