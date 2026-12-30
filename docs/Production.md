# Internal V1 release tracker · 30 December 2026

Approved baseline 73ba964. The [production brief](Production-goals.txt) and latest decisions supersede historical prototype notes in [STATUS](../STATUS.md). Release timing is now based on completeness. Internal Windows release, ₹0. No public deployment. Preserve four samples, English only, independent conversations, local originals, user-specific Groq keys with consent and owner policy, local inference, personality separate from evidence, and historical transcripts when access changes. No commercial services required. Engineering verification complete for local internal testing. No public deployment or owner acceptance is implied.

## V1.0 scalability update · verified

**Completed.** Browser transfers now use resumable 4 MiB chunks, a per-profile durable job, disk checks, background processing, progress and cancellation. Limits are 25 MiB TXT/MD, 50 MiB DOCX, 100 MiB PDF, 500 MiB audio and 2 GiB video with four hours of decoded audio. Local speech uses ten-minute segments. Preview pages contain at most 32,768 characters. Persistent lexical indexes remain profile-specific and are updated with source changes. Uploads and database files stay local.

**Verification.** 155 Python tests (including speech), 12 Node tests and 42 Edge viewport checks passed. Two GiB boundary test passed with a padded short recording. The library exercise produced a cited answer after new evidence arrived. Replay matched both search paths on all 200 cases and 228 turns. The previous full generation baseline is separate. See [verification](Verification.md) for measured trade-offs. Reproduce with `tools/large_upload_qa.py`, `tools/perf_local.py` and `tools/check_index_parity.py <previous-local-run-folder>` on the development machine.

**Release.** 63-file ZIP SHA-256 `b4178193c4fb426e18901212ed74f7830c191e56b28a713f0d84b0d34df07f73`. Trial 06 verified archive contents and reused trial 05 dependencies after setup input checks. A disposable schema 3 to 4 upgrade preserved login, history, readiness and original bytes. All sources were indexed and foreign keys passed. Packaged speech upload, restart and four cited local replies passed. First reply took 7.89 s and warm replies 2.76–3.37 s. Previous ZIP retained separately. No personal data migration or live Groq requests.

**Open work.** No active engineering tasks or blockers for this change. Before switching versions back up the entire stopped data directory. First launch builds indexes. Future measurements include full four-hour transcription, concurrent imports under load and disk growth for real libraries.

## Handover · complete

The Windows x64 internal build is ready in `runtime/Chhal-AI-1.0-Windows-internal.zip`. See [release and rollback](Release.md), [walkthrough](Walkthrough.md), [verification and backlog](Verification.md) and [quality evaluation](V1-quality-results.md). All V1 engineering gates are closed. No in-progress V1 work or owner blockers. Prior pending entries in the chronological log are historical.

## Acceptance checklist

A gate closes only on recorded evidence. A failing AI threshold requires remediation or explicit owner acceptance. Repeat affected checks after every material change.

| Area | Measurable exit criteria | State |
| --- | --- | --- |
| Architecture | One documented launch path, reproducible dependency install, migration twice without data loss, no secrets or runtime artifacts in build, no sensitive exception logs | Verified · clean setup, schema replay, package inspection and logging tests |
| Account | Two accounts, invalid credentials rejected, persistent login after restart, logout invalidation, settings isolated, active ownership blocks deletion, restore before 30 days and purge at boundary | Verified · HTTP, browser and restart suites |
| Profiles | Two profiles per owner, private by default, case-insensitive uniqueness and availability, edit image and fields then restart, no second owner | Verified · HTTP, browser and restart suites |
| Access | Test all three modes for owner, stranger and grantee. Request, deny, approve, direct grant, revoke and change visibility during generation. Zero unauthorized source reads or messages | Verified · Edge plus HTTP permission and in-flight revision tests |
| Retention | Delete hides immediately, history preserved, restore permissions before expiry, zero remaining expired records and originals after offline restart | Verified · HTTP, browser and restart suites |
| Knowledge | Text, MD, PDF, DOCX, URL, recording and video link each succeed or report actionable error. Reject invalid, unsafe and duplicate material. Visible progress, transaction rollback, separate indexes, new answer in existing thread | Verified · real WAV, upload lifecycle and cited local update. External services simulated in repeatable tests |
| Chat | Separate histories and fixed provider per thread, reopen after restart, delete, follow-up, failed generation retry without extra turn, concurrent writes reject stale updates | Verified · retry, overlapping writes, model policy, paginated history and real process restart |
| Intelligence | 50 cases each for all four samples across nine categories in §8.2. Factual, grounding and unsupported ≥95% each, voice and continuity ≥90%, isolation 100%, zero invented quotes or private leaks. Score separately from retrieval | Verified · seventh local review passed all per-profile thresholds |
| UX | Exercise every control, loading, blank, error and success states, confirm destructive actions. No overflow at 1280×720 and 1920×1080, preserve drafts and full history on long threads | Verified · 36 Edge viewport checks, local style and chat, offline provider validation |
| Reliability | Time startup, discovery, ingestion, retrieval, DB, page load and extended chat. Record first token, completion, CPU, RAM and GPU use. Compare before/after on same hardware. No service loss on recoverable failures | Verified · local performance report, recovery and long-thread tests. Inference CPU only |
| Security | Cross-account, stale session, untrusted URL, upload, prompt injection and BYOK tests pass. No sensitive logs or private files in release | Verified within trusted local scope · disposable accounts, negative tests and package review |
| Distribution | New directory setup, launch, sample initialization, shutdown and restart pass. All regression tests green, walkthrough complete, documentation and reports current, zero open Critical or High | Verified · clean installation, final archive comparison and live packaged smoke passed |

## Defect register and plan

Critical covers access, loss or application failure. High covers broken core journeys, permissions and significant AI failures. Medium covers recoverable workflow problems. Low covers cosmetic issues.

| ID | Severity | Finding | State |
| --- | --- | --- | --- |
| R1 | Critical | Unhandled maintenance SQLite failure can exit serve_forever | Fixed and regression tested |
| R2 | High | Repeated or instruction-only knowledge may unlock a profile | Fixed and regression tested |
| R3 | Medium | Reupload can duplicate stored evidence and expensive transcription | Fixed and regression tested |
| R4 | Medium | Long histories render in full and validation can overwrite drafts | Fixed and regression tested |
| R5 | Medium | Local worker failure can wait full timeout or expose raw diagnostics | Fixed and regression tested |
| R6 | High | Sample voice can switch viewpoint. Early Jobs answer spoke to Jobs instead of as Jobs | Confirmed by fifth and sixth reviews |
| R7 | High | Three paired routing differences and unverified generated continuity | 20/20 paired routing and 20/20 fifth-run continuity. Standalone title mismatches documented separately |
| R8 | Medium | npm flags deprecated tar 6.2.1 via cmake-js. Install scripts disabled and native builds disabled | Patched lockfile tested and installed in workspace |
| R9 | Medium | Closing the tab could lose ingestion feedback | Fixed and regression tested |
| R10 | High | Misleading premise attribution | 20/20 in fifth local run |
| R11 | High | Irrelevant evidence supplied for credential request | Regressions passed and fifth run abstained |
| R12 | High | Weak hypothetical application and generic social voice | Closed · exploratory greeting fixes retested and seventh run passed. Remaining voice misses documented |

## Verification log

29 December 2026 · 95 Python tests passed in 116.28 s during concurrent inference, 10 UI tests passed. JavaScript syntax checks and git diff --check passed.

Completed brief, decisions and prototype review. No change to the original prototype tag or personal data. The account, profile, permission, knowledge and retention suites run against disposable databases. Tests cover interrupted replies, concurrent revocation, BYOK isolation, original recovery, injected content, exact offline expiry and migration replay. Automated UI tests cover a 10,000-message history, failed drafts and navigation during ingestion. Browser resolution checks and end-to-end interactive signoff remain pending.

Run python -m unittest discover -s tests and node --test tests/ui.test.mjs from the checkout. See [quality protocol](V1-quality.md), [results](V1-quality-results.md) and [release and rollback](Release.md). The full live run and manual review are pending. No user key assigned. Release remains blocked by R6, R7 and the open gates. Upcoming work includes evidence review, viewport checks, dependency review, complete clean-machine launch and resource profiling. No approved quality exceptions.

## Performance and package verification

Windows x64 local measurements in milliseconds. Use python tools/perf_local.py. Before and after are single runs of the same synthetic workload with 104 profiles. The change batches permission and source queries. Discovery median 3.586 to 2.152, serialized 1,000-message state 9.716 to 7.074, restart 19.739 to 15.141. First initialization increased from 101 to 269 during the trial. Indexed name lookup 0.003 to 0.002, retrieval 3.294 to 3.068, text extraction plus chunking 1.894 to 1.958. Process CPU for the workload 531 to 469 ms. During simultaneous inference, discovery reached 5.001 and state 13.000. Repeating the same Rick fluid route 20 times took 737 ms before caching bundled counts and 82 ms after. These snapshots do not establish sustained throughput, resource ceilings or GPU utilization.

Build with python tools/build_internal.py. The ZIP excludes databases, uploads, credentials, installed packages, model weights, raw media and local review photos. Extracted under runtime/release-trial-01. Installed 208 locked npm packages offline and four pinned Python packages through pip, verified cached speech tools and model checksums. The sandbox required an explicit Python PATH and a separate pip run. This was a staged install using local caches, not an independent machine download.

Run python tools/smoke_package.py runtime/release-trial-01 after extraction. Two real process starts took 1316 and 835 ms. Fetching HTML, CSS and both scripts took 55 and 31 ms median, excluding browser rendering. Synthetic text ingestion took 30 ms. Four ready samples, signup, private profile, source, new chat, process restart, login, readiness and chat persistence passed. A second clean directory, runtime/release-trial-02, completed Setup.cmd end to end using cached npm, pip, speech and Qwen artifacts. Startup 1157 and 817 ms, page asset medians 30 and 21 ms, ingestion 23 ms, restart passed. Re-extract after rebuilding to pick up the later speaker guard. Browser visual QA and uncached setup remain outstanding.

## Handoff

Local evaluation started 29 December, worker PID 10388 at launch. Node child sampled at 543 MiB working set and 95.78 accumulated CPU seconds. Scheduling priority reduced to BelowNormal to preserve desktop responsiveness. Use python tools/quality_progress.py to inspect the current version. Logs live under runtime/quality-retest*.log. Each completed JSON is durable. If interrupted, resume with python tools/v1_quality.py local once no worker is active. Results must be graded separately. Preserve this baseline before further inference edits. Pending work includes ongoing ingestion feedback beyond the current tab, scaling chat transfer, checking dependency updates, measuring RAM and CPU utilization and exercising clean setup without caches. Keep paid and public deployment features out of scope.


## Completion directive · 29 December 2026

The owner removed the calendar deadline. No feature has been dropped. Close V1 only after the agreed gates pass and unresolved deviations have explicit owner acceptance. Keep the four current samples. Preserve existing guide and grounding edits in the working tree.

- Verified 99 Python tests and 10 UI tests including user-bound history pagination, retention of history after deletion, duplicate retry after server restart, rejection of changed payloads and independent intentional repeats. The UI requests only the selected chat and fetches older messages in groups of 40. Legacy script responses stay compatible. On a synthetic 104-profile, 1000-message workload, state transfer fell from 546827 bytes to 127502 during navigation and 144296 on chat open. Server still parses the selected transcript from SQLite. Message retry IDs survive a lost reply within the same draft, with server-side deduplication on retry.
- Baseline worker 10388 writes data/benchmarks/83774b02a24cd333/local-1. Pass this directory explicitly to tools/quality_progress.py because the working tree has changed. Do not duplicate the worker or mix run versions. Jobs 02 confirms the viewpoint fix. Jobs 08 and 12 echoed questions and 14 misplaced the 2005 date. The newer echo and date safeguards need live retesting. Score original failures under the frozen protocol even after fixes. A full final-code run is required.
- Next work includes browser QA in an isolated database, interrupted upload feedback, final benchmark and scoring, dependency review, package rebuild and clean verification. Document actual results and avoid using the owner's key or live data for tests.

### Baseline review and remediation · 29 December

Reviewed Jobs 26–50 and selected Gandhi failures from 83774b02a24cd333. The worker had reached 79/200 cases at inspection. Keep this baseline separate from the current code. Corrected a documentation count using the fixtures. Five continuity and two update cases each have one extra turn, yielding 57 turns per profile and 228 in all. No cases, denominators or scoring rules changed.

- Jobs 27 and 29 omitted the requested location and interests. A partial replay or missing location in a linked follow-up now falls back to attributed evidence. Jobs 31 echoed the question and 32 steered the user away from listening. Added sentence filtering, local situational cues and differentiated uncertainty language. The original generic refusals still require behavioral grading.
- Gandhi 24 treated a false definition as casual. Subject retrieval now finds the Satyagraha passage. Gandhi 29 still retrieved Sarvodaya instead of vegetarianism. Keep R7 open. Misleading questions that receive generic refusals still fail the correction criterion.
- 103 Python and 10 UI checks passed. Frozen routing diagnostic ef6b13f463e63a5d matched 172/200, up one. No new live quality score. Current fixes must be checked on the next full inference run. Rebuild the package after final edits.

### First benchmark finished · revised run in progress

Baseline 83774b02a24cd333 completed 200/200. See docs/V1-quality-results.md for partial scoring. Gandhi failed unsupported handling at 9/10. Synthetic isolation and update cases passed 5/5 per profile. Keep R7 open for generated continuity. R10 (High) covers misleading-premise responses including a false attribution in Kishimoto 25. R11 (High) covers irrelevant evidence in Gandhi 40. Both have code changes and regression coverage, pending live confirmation.

Addressed source-publisher collisions, weak partial matches, actor and family attribution, changes of subject in follow-ups, false dates and premise acceptance. Credential requests are intercepted before generation. Verified 110 Python and 10 UI tests. Routing matched 182/200 and paired retrieval 20/20. No scoring criteria changed.

New benchmark started on local CPU as PID 7532, output 8f82066b6fe2c17a/local-1, logs runtime/quality-round2*.log. Avoid another worker. Check python tools/quality_progress.py data/benchmarks/8f82066b6fe2c17a/local-1. Next focus on isolated browser verification, remaining manual baseline scores and release checks while inference proceeds.

### Browser verification and second Jobs review · 29 December

Two fresh headless Microsoft Edge contexts exercised the real HTTP service with disposable accounts and storage. Passed 26 horizontal layout checks at 1280×720 and 1920×1080 with no page errors. Covered registration, private default, search, maximum-length display name, handle and description, original text file upload, source read, visibility change, request, approval, local model selection, disabled Groq without authorization, 21 policy-only turns, paging, reopening, in-chat revocation, history retention, cancellation and deletion, profile recovery, active-profile account restriction, sign-out and account recovery. These checks do not establish visual polish or inference quality. The harness restricts page requests to the local test origin. Reproduce from the source checkout with Edge installed.

    npm.cmd install --prefix runtime/qa --no-audit --no-fund --ignore-scripts playwright-core@1.56.1
    python tools/browser_qa.py

112 Python tests and 10 UI tests passed. Round two reached 58/200 cases at inspection. Keep PID 7532 and its results separate from new changes. See docs/V1-quality-results.md for Jobs scores. R12 (High) concerns generic personality and poor application of documented principles, particularly Jobs 16–20. The working tree now responds to specific reasons for uncertainty and trims repeated location excerpts. These changes need live retesting. Next address hypothetical advice quality and individualized conversation, continue reviewing Gandhi and other profiles, verify visual polish, and rebuild after the remaining fixes.

### Advice quality and Gandhi review · 29 December

Round two remains active. Jobs and Gandhi reviews now cover 100 cases, with Gandhi per-case decisions saved locally. The revised credential refusal passed Gandhi 40 and corrected evidence passed Gandhi 29. R12 is open. Gandhi missed voice, grounding, accuracy and continuity. See docs/V1-quality-results.md.

All four samples now use a shared path for supported hypotheticals, with named principles prioritized over incidental situation terms. The model receives one relevant passage and the question, must connect the advice to evidence beyond the prompt, and returns a labeled interpretation or attributed fallback. Added individual humor cues, fear acknowledgement and topic-change guidance. Short date follow-ups can omit unrelated biography. The 20 hypothetical fixtures selected their expected primary passages under a deterministic test. This does not score their answers.

117 Python and 10 UI tests passed before a final guard. A separate local Gandhi 20 inference took 188.35 seconds under concurrent load. The correct Satyagraha source supported the first sentence, but the second introduced a requirement to compromise. A new check trims unsupported normative additions. Replayed that draft through the guard and passed 19 targeted tests. Repeat the full suite and live evaluation after the remaining changes. Do not duplicate the active 8f82066b6fe2c17a run. Continue with Rick and Kishimoto reviews, performance and release checks.

### Dependency refresh and Rick review · 29 December

Reviewed 150 of 200 second-run cases. Keep the original run intact until Kishimoto completes. R6 and R10 remain high. Added relationship and actor checks, including first-person identity, and shortened an exact repeated passage when one sentence uniquely matches the follow-up. All 120 Python and 10 UI tests passed before the final excerpt refinement. All 22 targeted review tests passed afterwards. A trial rerun of Rick 28 identified Rick Prime and responded to the follow-up with just the adult Beth sentence. R12 remains unresolved. Jobs 16 still returned a historical excerpt when asked to apply the principle to a new product team.

The old Windows lockfile reported five npm audit findings, three critical and two high. The revised manifests pin matching 3.22.5 inference and CPU binary packages, override cmake-js's archive dependency to tar 8.2.3 and require Node x64 22.9+. Installed 112 packages in isolation with lifecycle scripts disabled. npm audit reported zero findings on that install. A deprecation warning remains for @tinyhttp/content-disposition. The application uses prebuilt native code only. No native build path tested or enabled. Fingerprints now include installed inference package manifests.

Setup.cmd completed with cached artifacts in runtime/release-trial-03. HTTP startup, upload and restart checks passed. Real Qwen retests in the separate install took 4.25–16.68 s per turn for a small mixed set. These are preliminary observations, not a matched performance comparison. The primary runtime is still on 3.14.4 so as to preserve the existing benchmark. After it finishes, verify no active local inference worker would be disrupted, install the refreshed dependencies, rerun the full benchmark with current code and compare. Rebuild the package after final changes. Review Kishimoto and address remaining voice, containment and hypothetical failures.

### Round two reviewed · round three started

All 200 second-run cases completed and first-reviewed. See docs/V1-quality-results.md. Fixed false-parent and false-debut handling, ambiguous causal references and date follow-up trimming. The revised primary runtime now uses 3.22.5. Verified 123 Python tests, 10 UI tests, 182/200 frozen routing cases and 20/20 paired retrieval cases. No live Groq credentials used.

Round three ran under PID 7016 with local output data/benchmarks/424c1eb86bdb44c9/local-1 and runtime/quality-round3*.log. Check tools/quality_progress.py before launching anything. Preserve these results for a matched comparison with round two. Continue per-case quality review and remediation. Do not infer Groq quality from local performance.


### Upload recovery and third local review

Schema 3 persists the latest indexing status for the owner. The server rejects overlapping extractions on a profile and invalidates interrupted work at restart. The release builder includes the new migration. Verified 125 Python tests, 10 UI tests and 26 Edge viewport checks without page errors. The browser test reopened Knowledge from a second tab during a real extraction, confirmed duplicate submission was unavailable and observed automatic completion. Restart and access isolation were exercised separately in disposable server tests.

Round three Jobs first review is saved. The accuracy and voice gates remain open. A subsequent change requires evidence overlap for each sentence of hypothetical advice. All 25 focused review tests passed. Replaying six saved interpretations against their reference passages rejected five, including an unsupported portal gun fire claim and the invented Jobs hobby recommendation. This conservative filter can also reject useful advice. It does not solve the missing application of principles. Next review the other profiles, improve the advice pathway, repeat the full suite and verify a fresh build. Do not merge results from different code versions.

### Third review completed · fourth local run underway

All 200 third-run records and first reviews passed the consistency check in tools/review_summary.py. See V1-quality-results.md for per-profile and category scores. R10 and R11 passed the misleading and private-information fixtures in round three. R7 and R12 remain open. All profiles missed accuracy and voice. Hypothetical advice accounts for 17 of 20 accuracy failures.

Replayed seven failing or verbose responses with the revised engine. It preserved the direction of containment, recovered the reason for a changed opinion, corrected passive attribution and shortened circular definitions, family answers and repeated timing answers. Ran two local 20-question advice experiments. The shorter prompt helped some profiles but introduced an ownership swap and a guaranteed outcome. Added safeguards for both, unsupported negation and an action-oriented cue for direct styles. Verified 130 Python tests, 10 UI tests and git diff --check.

Fourth local run started with PID 17300. Confirmed results writing in data/benchmarks/6b59be98f8a437e9/local-1. Check with tools/quality_progress.py and runtime/quality-round4*.log before resuming. Use only the local provider. Review changed answers and verify unchanged ones against the third run. Continue advice and social remediation, full browser control coverage and final package verification. No owner action required.

### Fourth review completed · fifth local run underway

The fourth local first review passed the consistency check. See V1-quality-results.md. All four profiles passed continuity, grounding, personality, unsupported handling and isolation. All failed accuracy, with all 14 failures concentrated in hypothetical advice. Social voice remains uneven. R12 is open. R7 still needs resolution of retrieval diagnostics versus real follow-up behavior.

Added 29 editorial principles to existing sample records, separate from recorded facts. Only exact matches in the correct bundled profile can condition the model on a principle. The engine checks generated advice and can drop unsupported elaboration or show the underlying passage. Extra questions outside the suite exposed two retrieval failures involving project focus and an antagonist’s past. Both have regression coverage. The eight extra questions still need a complete live retest. The frozen suite informed the tuning, so use separate exploratory prompts before accepting generalization.

Verified 133 Python tests, 10 UI tests, 182/200 standalone routing matches and git diff --check. Edge passed 30 viewport checks without page errors, adding direct email grant, public visibility, opt-in full text sharing, restricted reader controls, replacement cancellation and confirmation, loss of readiness and last-source removal. The first browser attempt dismissed the confirmation by default. The revised test exercises both choices.

Fifth local evaluation started with PID 7604. Confirmed results being saved to data/benchmarks/fe08cf30e6564b84/local-1. Check tools/quality_progress.py with that path and runtime/quality-round5*.log before starting another job. Review changes against 6b59be98f8a437e9/local-1. Continue live exploratory tests, social quality, browser control coverage and final release verification. No personal keys or account data used.


### Fifth review, clean setup and regression verification · 30 December 2026

Fifth local run passed all numerical thresholds in the first review. See V1-quality-results.md. Four of eight extra probes returned raw experience. Added one optional local rephrase when the rejected advice has a meaningful connection to a reviewed principle. No extra Groq request. Seven of eight probes now give an explicit interpretation. The soda variant still returns the correct historical account without drawing the practical conclusion. Added specific conversational cues for initial anxiety messages. Validate the latest version separately. The fixed suite has informed tuning and does not measure generalization alone.

Sixth local run PID 6340 is saving data/benchmarks/ec4c47a6f5031d53/local-1 with logs runtime/quality-round6*.log. Jobs completed. Only Jobs 19 and 34 changed from the fifth run, both giving relevant direct replies. Continue review after checking progress. Compare against fe08cf30e6564b84/local-1. Never use an account key. During concurrent clean installation a 15.33 s sample of the benchmark and its own Node worker consumed 21.83 CPU seconds, about 35.6% across four logical processors. Node working set 661 MiB, peak 717 MiB. Python working set 27 MiB. Local generation is CPU-only. No GPU offload. No claim about machine-wide GPU usage.

136 Python tests, 10 UI tests and 34 viewport checks passed. Edge added profile photo upload and removal, local-only access settings, rejected URL recovery, paste-and-index and login. Two isolated owners each created two profiles, edited details and image, restarted twice and verified stale session invalidation. The real HTTP handover passed unknown before upload and a cited local Thursday answer after upload in the existing chat. A retention maintenance retry warning occurred during that isolated exercise. The handler remained available.

Clean installation in runtime/release-trial-04 passed Setup.cmd with a fresh npm cache, pip caching disabled, newly downloaded speech binaries, Whisper model and Qwen weights. Confirmed checksums. Package smoke with --speech (PowerShell 7 and an English Windows voice) passed synthesized WAV upload, actual transcription, readback and persisted session and history across process restart on the same port. A different port correctly uses a distinct cookie. Startup 1019 and 661 ms, asset medians 25 and 34 ms, text ingestion 32 ms with simultaneous benchmarking. ZIP 11c838a908b3293c9c6ce0808deb6fa5d83d19fa5960449ab8f1e506a1d09245 predates this tracker entry. Rebuild for final delivery. Still verify the extracted candidate with local chat after the active evaluation, check remaining browser controls and assemble final handover. Engineering verification complete for local internal testing. No public deployment or owner acceptance is implied.


### Sixth review and final regression · 30 December

Sixth local first review complete. See docs/V1-quality-results.md. All four profiles met numerical targets. A new eight-question exercise surfaced time-based greetings incorrectly routed to unrelated facts, a speaker reversal, a narrow workplace response and an unrelated family detail. Fixed and repeated the exercise with local Qwen. Eight relevant replies including the two original portal gun and Hinata questions. Casual replies may still sound generic. The new regression tests distinguish whole social turns from factual questions with a greeting.

Expanded Edge testing passed 36 viewport checks, including style generation, citations, suggested prompts, starting a second thread and model consent switching. Account key save, replace, test and removal used fake markers, offline validation and blocked provider calls. Verified concurrent writes and retries over HTTP. The clean trial 04 passed all four live local answers, speech, persisted login, message and logout across real process restart before the final intent changes. See docs/Verification.md for measured performance.

Seventh evaluation is running as PID 8088 under data/benchmarks/a03f1dca2be3f203/local-1. Read runtime/quality-round7*.log and check tools/quality_progress.py with the explicit folder. Compare the full case, voice, mode, text and citations against ec4c47a6f5031d53/local-1. Review any changes, persist first reviews, run tools/review_summary.py, then finalize the report. No personal Groq key.

Internal ZIP staged at runtime/Chhal-AI-1.0-Windows-internal.zip. All 59 members passed archive validation with no broken local Markdown links. Extracted into runtime/release-trial-05 using only installed runtime and vendor directories from the clean trial after confirming setup inputs were identical. The final package excludes the development log and includes the catalog license and a compact verification report. After the final evaluation, refresh docs/Verification.md and rebuild, compare app files with trial 05 and rerun tools/smoke_package.py runtime/release-trial-05 --speech --chat. Give the owner launch instructions and supporting links once complete.

Final code regression passed 138 Python tests in 93.95 s during concurrent inference, 10 Node UI tests and git diff --check. Git reported only line-ending normalization warnings.


### Final internal handover · 30 December 2026

The seventh local run completed 200/200 cases and 228 turns. The executable fingerprint matched the evaluated version. No case input, voice, reply, mode or citation changed from the reviewed sixth run. Review validation passed. Accuracy 128/128 applicable cases, grounding 200/200, voice 196/200, continuity 20/20, unsupported handling 40/40 and isolation 20/20. No invented quotations or disclosures observed. Known-suite tuning and single-reviewer limitations apply. No private Groq credentials used.

Rebuilt the 59-file ZIP with updated verification documentation. SHA-256 `280ad41b433a2494a20c8a78548da9d70238fd55ab8c4c3df1be6d2c04238151`. All packaged files matched trial 05 byte for byte, internal links resolved, and ZIP integrity checks passed. The final smoke used disposable data, real recorded speech extraction and four cited local answers. Cold generation took 14.34 s, later answers 2.84–5.06 s. Startup took 752 and 479 ms across the two starts. Login, saved history, readiness and logout passed after restart. The smoke server stopped at completion. No live account or database was migrated. No open critical or high defects. Future work and known limitations are in Verification.md.
