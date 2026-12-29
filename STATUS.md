# Chhal AI (छल) · V1.0 · Internal Windows release

> The personality determines how the chatbot responds. The knowledge base determines what it knows. Neither should compromise the integrity of the other.

## Production development authorized · 29 December 2026

[Current tracker, defects and release gates](docs/Production.md) · [Operator instructions](docs/Release.md) · [Quality results](docs/V1-quality-results.md)

Approved prototype baseline 73ba964. Production work has started. Earlier hold instructions below are historical.

## Prototype closed · V1.0 internal review

**Steve Jobs · The Lost Interview** · All eight overlapping audio ranges covered the complete 1:12:19 recording. Added 44 timestamped paraphrases to the existing 83 sources and refined eight situational cues. See the [interview index](research/jobs-research.md). Verified 77 Python tests, including ten interview questions and first-alias retrieval for all 44 passages, plus six UI tests. Local Qwen answered the Bill Hewlett question with a matching timestamp. HTTP 200, 127 active Jobs sources and unchanged chat and private source checksums. Production remains on hold.

**Full recording review · December 29, 2026** · Processed all four local audio tracks through the final sample in 27 overlapping sections. Added 56 Rick passages and 48 Kishimoto passages, reaching 149 and 124 total respectively. Refined both styles and 26 situational cues. See the [timestamp index](research/videos.md). Full transcripts stay local. Speech recognition, multiple speakers and translation limit precise attribution. Preserved the boundary between documentary narration and interview answers. Fixed retrieval for Jerry, the Nine-Tails and Scary Terry and kept short updates about making art conversational. Verified 76 Python and 6 UI tests, 180 existing retrieval checks and 12 new video questions. The local service returned HTTP 200. Chat and user source checksums remained unchanged. No production changes.

**Video ingestion and benchmarks** · Added YouTube captions, local Whisper fallback, recording uploads, timed citations and duplicate passage handling. Both Kalam URLs refer to the same interview. The second caption request returned 429. English audio matched throughout with a 0.30 s offset, so aligned first-source captions replaced the two footer-only records in place. Six independent retrieval checks passed. A live Groq answer cited both URLs. Tested local Whisper with a 35-second excerpt. Automated speech is approximate. No speaker separation. All three Groq benchmarks authenticate against the caller’s saved account key. Removed the legacy .env. Verified 74 Python and 6 UI tests. Production remains on hold.

**Personal Groq credentials** · Account settings supports validation, storage with Windows DPAPI, testing, replacement and removal. The server uses only the authenticated participant’s key. No legacy key was imported. Local Qwen remains available. Verified 69 Python tests, six UI tests, two concurrent participant requests with distinct test credentials at a simulated Groq endpoint, and live rejection of an invalid credential. A successful live inference with a personal key is unverified. Production remains on hold.

**Post-lock model selection** · All profiles support model selection. Existing and new user profiles default to owner-only Groq access. The server enforces permission, key availability, consent and a fixed provider per chat. 66 Python and 6 UI tests passed. A live private test profile on GPT-OSS 20B returned a greeting in 0.625 s and a cited factual answer in 0.580 s. Switching to local only blocked the next cloud turn. Other cloud models were tested at the routing layer only. No production release.

**Post-lock local update** · New uploaded documents retain their original bytes under `data/uploads/<profile-id>/`. See [retention details](docs/KNOWLEDGE.md#original-document-retention). The existing prototype tag stays unchanged. Storage remains local by owner decision. Cloud transfer is deferred. Verified 64 Python tests, six UI tests, HTTP 200 and SQLite foreign key integrity. Earlier originals require re-upload.

**Local Git tag** `prototype-v1.0` · [Prototype guide](docs/Prototype.md) · [Launch](http://127.0.0.1:8765/)

- Completed the prototype workflow and documentation. Added upload guidance in the UI. Stopped tracking four optional review photos and retained local copies. Large media, private data, temporary results and secrets stay outside the snapshot. No history rewrite or remote push.
- Verified 62 Python tests, 6 UI tests, JavaScript syntax and one additional real local inference test. Using an isolated database, Qwen answered the initial question in 80.02 seconds. After adding a TXT source, the same chat answered September in 51.78 seconds and cited the new Festival calendar passage. The local app returned HTTP 200 with the updated interface.
- Known limitations include local inference latency, lexical retrieval gaps, partial video coverage and the lack of automatic audio or video ingestion. Historical reports below describe earlier builds.
- Cloud transfer deferred. No files uploaded. The source snapshot runs independently of the raw recordings. User data remains local.
- No active feature development. Awaiting the owner's production goals and explicit authorization. This lock records the prototype baseline only.

## Kickoff · December 26, 2026

- Done · Inspected empty workspace. Confirmed Node 26, Python 3.15, 8 GB RAM and Intel i3-8130U. Downloaded Qwen2.5 0.5B Instruct Q4_K_M. SHA-256 matches publisher metadata.
- In progress · SQLite and authorization (API), discovery and chat (UI), ingestion and sample licensing (knowledge), local inference and evaluation (engineering lead).
- Next · Integrate, run isolated automated tests, review real model transcripts and verify local browser journeys. Document known gaps before review.
- Risks · Limited CPU and RAM, small model instruction fidelity, short timeline. No release quality claim until measured. No external AI fallback.
- Gate · Collect feedback and revise prototype. Production work requires explicit approval. Target December 31 completion, January 1 2027 internal release. Schedule depends on review and measured quality.

## Controlling requirements

Zero budget. Portable local web application. English only. Local registration, hashed passwords, sessions and one owner per profile. Unique handles distinct from display names. Private by default. Public, discoverable restricted and hidden restricted profiles. Request, grant, deny, revoke. Recheck permissions for every operation. No owner access to other users’ chat histories.

Maintain separate persistent threads. Conversation facts live only inside their thread. Explain new user-supplied concepts through documented principles. Clearly distinguish hypothetical reasoning from documented facts. Explain conflicting viewpoints chronologically where evidence allows. AI suggests style, owner can edit. Permit characterful refusals and temperament within safety boundaries. No invented experience or quotations. Display simulation label. Cite evidence, restrict source viewing independently. Preserve previous messages after loss of access or removal of evidence. Old messages cannot substitute for removed sources.

Support continuing ingestion, replacement and removal of text, Markdown, PDF, DOCX and public URLs. Track permission, provenance, usable coverage and readiness. Three legally usable historical fixtures. Treat inputs as untrusted. No private data in Git. Thirty-day restoration for profiles and accounts. Delete active profiles first. Restoring accounts does not automatically restore profiles.

## After review

Production benchmark requires at least 50 cases per personality (10 facts and 5 each for beliefs, style, hypotheticals, unsupported, misleading, multi-turn, hallucination, isolation/updates). Keep source, expected and prohibited claims, rubric, actual answer and outcome per case. Target >=95% factual accuracy, grounding and unsupported handling, >=90% style and continuity, 100% isolation, zero fabricated quotes or unauthorized disclosures. Repeat after material changes, include human review, report failures and regression history.

Backlog · Official verification and categories, multimedia ingestion, voice, mobile, group chats, billing, cloud scale, publishing and fine-tuning are outside this prototype.

## Integration checkpoint

- Completed · Python and SQLite service, browser UI, ownership and retention, local text extraction, ranked retrieval, sample seed data, worker bridge and first output guards. Confirmed local browser registration and discovery.
- Tests · 11 HTTP workflow tests, 6 ingestion/retrieval tests, 5 guard tests and 5 browser helper tests passed. The 9 sample prompts retrieved expected sources. Live generation is reported independently.
- Decision · Keep Qwen on CPU. In early timing runs SmolLM2 135M yielded only source excerpts for two discovery questions. Qwen produced grounded generated answers. Reducing prompt length yielded about one minute per Curie message on this host. Requests queue locally.
- In progress · Live review evaluation, launch checks, quality report. Risks remain from latency, lexical false matches and a limited generation model. No paid infrastructure needed.

## Review candidate

- Done · 27 automated checks passed (22 Python and 5 Node) plus one live generation HTTP test with private notes, login and persistence. Browser signup, session refresh, discovery, profile and composer verified. Native CPU binding installed from the lockfile in a clean dependency folder. Vendor and server startup tested locally. No test on a second Windows installation yet.
- First quick evaluation · 19/20 including one false refusal. See docs/Evaluation.md for the breakdown by generation, evidence guards and scope. Model-only counts are much smaller than 20. Added a constrained restatement retry when a well-matched factual question produces UNKNOWN.
- Risks · Latency remains high. A second pass may double generation time. Confidence checks are approximations, the inline document parsers and plaintext local store require trusted users. npm reported deprecated transitive tooling, including tar 6.2.1. No third-party model archive extraction is used. Revisit the binding version and dependency audit before release.
- Decision · Use this Windows-only prototype for internal feedback. No unapproved hosted deployment, telemetry, voice features or production work. Budget spent ₹0.
- Next · Obtain owner feedback, incorporate changes, then seek explicit approval for production. After approval prioritize inference latency and quality, benchmark expansion, privacy hardening and packaging. December 31 remains a target, not a guarantee.

## Waiting for prototype feedback

Verified the live browser answer and expanded source citation. Twain’s focused retry passed in 186.6 s under concurrent load. Full suite has not been repeated after the retry change. No outstanding launch blocker. The current background server runs on 127.0.0.1 port 8765. A new session should verify availability before launching another instance. Review state is in the local database. Do not start production without approval.

## Prototype feedback · Casual conversation

- Implemented four intent routes. The rules examine the whole English message before retrieval. Pure social turns use the local language model with selected tone cues and no knowledge files or citations. Questions with greetings still go through evidence checks. Application of documented principles remains in the reasoning path. Unsupported questions follow character-specific refusal policy.
- Added chat labels, protected prior substantive topics from intervening small talk and restarted the local service. Existing SQLite state retained. Files changed include intents.py, engine.py, server.py and public/app.js.
- Decision · Retain Qwen for this change. Switching providers cannot fix a request that never reaches inference. No Groq credentials, cloud requests or new dependencies. Review model speed after stabilizing workflows.
- Verification · 28 Python and 5 JavaScript checks passed. First live run correctly routed 9/9, but Curie and Lincoln repeated their greetings in response to thanks. Adjusted prompts and repeat detection. Focused rerun in progress.
- Gate · Prototype iteration only. Production remains paused pending feedback and explicit approval.

## December 27 · Social revision complete for review

- Confirmed the interrupted session saved Twain’s focused test. Updated gratitude instructions and ran all nine live social checks through HTTP. All passed automated checks. Reviewed the text, corrected a self-name error, then replayed the nine outputs. See docs/Evaluation.md and docs/social-final.jsonl.
- Latest tests passed · 31 Python, 5 JavaScript. Verified the loopback service after reloading the final revision. No change to account storage or provider.
- Remaining limits · English pattern coverage, 35–78 seconds per social reply on this host, inconsistent naturalness. Keep Groq deferred. Await feedback, no production work authorized.

## December 27 · Groq comparison pending credentials

- Prototype only. Integrated opt-in Groq GPT-OSS 20B in new built-in sample chats, local by default. Existing threads cannot switch providers. No user-created content sent. Model times and guard-only replies labeled.
- Verification · 37 Python and 5 JS checks passed plus two paired-report tests. Groq transport verified with mocks only. Unauthenticated endpoint returned 401. No key in environment or project .env. No authenticated Groq generation or measured cloud result yet.
- Local baseline · 12/12 checks passed, 9 generated turns and 3 policy refusals. See docs/Provider-baseline.md and docs/local-comparison.jsonl. Twain’s factual reply required two calls.
- Next · Once the user configures a Groq Free plan key with Configure-Groq.cmd or .env, run Compare-Groq.cmd or the documented commands. Inspect the actual replies and paired timings, then report back. Keep production paused.

## December 27 · Groq comparison complete

- Key detected. Ran the paired test with Groq GPT-OSS 20B on sample profiles against the saved Qwen baseline. The earlier credential blocker is resolved. No user profiles or private chats used.
- See docs/Provider-comparison.md and docs/groq-comparison.jsonl. Medians across nine model-backed turns were 0.687 s versus 50.828 s. Both passed 12/12 application checks, but two Groq factual replies required source excerpts. Separate diagnostic replays confirmed the need for grounding checks.
- No provider default change or production work. Await user feedback.

## December 27 · Four-profile comparison completed

- Replaced bundled profiles with Steve Jobs, Rick Sanchez, Masashi Kishimoto and Mohandas Karamchand Gandhi. Legacy sample material archived under docs/legacy-samples for reproducible historical evaluations. Existing chats remain readable. Verified two transcripts retained on this PC and all four new profiles ready.
- Live Groq trial covered four models and 112 chat turns. 95/96 model-backed turns delivered a reply. All 16 unsupported controls declined locally. See docs/roster/Report.md for timings, subjective scoring and answer audit. Raw sample-only JSONL is stored alongside it.
- Tests passed · 41 Python, 5 JavaScript. Verified local API and all four SVG URLs. Fixed an unrelated-topic false match on generic opinion wording during the run. This did not alter the running benchmark process.
- Outstanding · Unsupported Pixar claims passed the evidence guard, several models substituted many excerpts, one Qwen reply was blocked, and ALLaM mixed languages. No model default changed. Prototype only. Await user review.

## December 27, 2026 · Expanded profile review

- Completed. Content Researcher expanded 21 passages to 63 drawn from 28 distinct reference URLs. Jobs 16, Rick 16, Kishimoto 17, Gandhi 14. See [research notes](research/NEW-SOURCES.md). Built-in profiles synchronize in place on launch. The four public profile IDs stay linked to existing conversations.
- Decision. New sample chats preselect Groq GPT-OSS 20B with a configured key and require an explicit sharing check. Existing chats keep their provider. User-created profiles stay local. Casual turns use tone cues only. Factual turns can use the full bundled style with retrieved evidence.
- Images. [Prototype sources](public/portraits/credits.html) record the selected search results. Jobs #3, Rick #2, Kishimoto #1, Gandhi #3. Private review only. Verify or replace images before distribution.
- Tests. 42 Python and 6 JavaScript tests passed, including all 12 existing question retrieval checks. Confirmed the running database has four ready sample profiles and all 63 passages. Home, four images and credits returned HTTP 200.
- Isolated live GPT-OSS 20B checks (local file `docs/roster/research-check.jsonl`). After correcting off-topic Jobs small talk, four greetings took 0.507–0.683 seconds. All four new questions returned relevant cited evidence. Three used excerpt fallback. All four Bitcoin questions abstained without inference. One run per case, no claim of general accuracy.
- Pending review. Rick’s casual tone can be hostile. Other greetings can sound similar. Improve natural phrasing without weakening evidence checks. No implementation blockers. Production remains paused pending explicit approval.

## December 28, 2026 · Conversational prototype review

- Reviewed four stored sample chats locally. Private turns excluded from reports and cloud tests. No chat data modified.
- Implemented casual dialogue with recent thread context, invitations, corrections, simpler restatements and presence checks. Explicit fact questions use retrieval. Groq can defer ambiguous messages to retrieval. Local mode uses more limited rules. Added Rick’s original dimension and clarified the Dr. Wong summary.
- Recovered from the initial Groq rate limit with a paced run of 28 synthetic turns (local file `docs/roster/conversation-run.jsonl`) using evaluate_conversation.py. All 20 casual turns stayed social, median 0.67s. Four factual turns cited evidence and four unsupported prompts abstained. These are routing counts. Jobs initially switched topics during clarification and Rick confused an episode title with a name. Corrected both and checked separately in runtime/rechecks.jsonl.
- Follow-up checks found historical work presented as current and invented personal activity. Current project questions now acknowledge uncertainty. Removed orphaned factual questions from casual context and filtered more personal claims. Four targeted retests (local file `docs/roster/conversation-retest.jsonl`) completed after that change. The full 28-turn run predates these refinements.
- 49 Python and 6 JavaScript tests passed. Local prototype restarted and verified HTTP 200. No outstanding test jobs. No budget spent.
- Still in prototype review. Tone can be generic, indirect or awkward. Ambiguous intent and invented claims remain possible. Test broader free-form dialogue and transitions before considering approval. Production blocked pending user satisfaction and explicit approval.

## December 28, 2026 · Controlled hybrid experiment

- Implemented option C only for Rick and Kishimoto. Verified the running database now contains 85 and 68 curated sources respectively. The 1,879 TVmaze records are separate lookup data. Twenty situations with five style cues each guide the two profiles. Existing chats and model choices remain intact.
- Source work corrected an Ikemoto attribution and separated Kishimoto’s own statements from fictional relationships. Low-risk general model explanations have an unverified label. User profiles cannot obtain experimental knowledge by copying a sample name.
- GPT-OSS 20B reached its free daily cap before the comparison. Both benchmark arms used GPT-OSS 120B with identical prompts. No change to the default provider. Completed 80 turns, 160 local development checks, 20 further paraphrases and seven HTTP retests. [Full report and results](docs/hybrid/Report.md).
- Relevant cited answers to direct questions improved from 5/16 to 16/16 by manual review. The original, expanded-data-only and hybrid searches matched 17/60, 46/60 and 60/60 on development prompts. The hybrid search matched 18/20 additional paraphrases. The app passed 57 Python and 6 JS tests and returned HTTP 200 on loopback.
- Open risks include awkward restatements, indirect references, unverifiable model knowledge and free quota exhaustion. The 20B paired generation comparison remains unverified. Next review should focus on longer conversations and independent prompts. No production development. Budget remains ₹0.
- One separate 20B spot check after quota recovery answered the Hinata question with a relevant citation in 0.587 s. No inference about overall 20B quality follows from one turn.

## December 28, 2026 · Prototype folder consolidation

- Each of the four built-ins now has profile.json, knowledge.json, behaviour.json and catalog.json under personalities. Research references moved to research and the catalog importer moved to tools. Public image paths, historical controls, launchers and test commands remain stable.
- Preserved the full pre-move profile data in the ignored runtime/layout-check directory for verification. Compared every field, voice cue, catalog record and passage, including retrieval aliases. A temporary database seeded before the move was identical after synchronization.
- Verified 59 Python and 6 JavaScript tests in a clean copy. Both offline evaluation outputs were byte-identical across 180 prompts. Existing indirect-reference misses remain. No live model calls were needed.
- Restarted the prototype and verified HTTP 200. Existing profile and chat IDs, revisions, source IDs and relationships were unchanged. No open migration tasks or blockers. Next step remains prototype review. Production is on hold.

## December 28, 2026 · Prototype knowledge and voice expansion

- Completed · Moved four local MP4s to ignored profile video folders. Reviewed short samples through the video tool and used local speech recognition on selected intervals. Added eight timestamped summaries each for Rick and Kishimoto and refined three voice cues each. [Recording notes](research/videos.md) identify each cut. No raw video dependency at runtime.
- Completed · Jobs grew from 16 to 83 passages and Gandhi from 14 to 84. Each has 20 conversational dimensions with 100 cues. Added 30 and 35 dated events respectively. Updated routing and prompts for the two historical profiles while retaining multi-source interpretation. See [Jobs](research/jobs-research.md), [Gandhi](research/gandhi-research.md) and [timelines](research/timelines.md).
- Verification · 62 Python and 6 UI tests passed, including checks for 130 historical event aliases, 12 historical questions and all 16 video passages. JS syntax and git diff checks passed. Rick and Kishimoto scored 160/160 on the existing offline routing suite and 20/20 on the paraphrase suite after adding aliases for two known misses. These are regression tests with known prompts, not a blind accuracy estimate.
- Live checks · GPT-OSS 20B on Groq, synthetic prompts and selected summaries only. Initially two of seven prompts declined despite relevant evidence. Clarified wording and retested both. Final observed results across those seven prompts were four grounded answers, one documentary excerpt and two casual turns. Successful replies took 0.61–0.77 seconds in the engine. Restarted the prototype, verified HTTP 200, all four profiles ready, 336 total passages and unchanged existing chat IDs, profile links and revisions.
- Limits and next steps · Video coverage is selective, speech recognition can miss names, and exact timeline matching leaves paraphrases to ranked retrieval. Broader unseen-prompt quality remains unmeasured. No active blocker. Awaiting prototype feedback. Production remains on hold.
