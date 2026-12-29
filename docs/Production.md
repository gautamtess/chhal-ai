# Internal V1 release tracker · 29 December 2026

Approved baseline 73ba964. The [production brief](Production-goals.txt) and latest decisions supersede historical prototype notes in [STATUS](../STATUS.md). Target 31 December, internal Windows release 1 January, ₹0. No public deployment. Preserve four samples, English only, independent conversations, local originals, user-specific Groq keys with consent and owner policy, local inference, personality separate from evidence, and historical transcripts when access changes. No commercial services required. No production signoff yet.

## Acceptance checklist

A gate closes only on recorded evidence. A failing AI threshold requires remediation or explicit owner acceptance. Repeat affected checks after every material change.

| Area | Measurable exit criteria | State |
| --- | --- | --- |
| Architecture | One documented launch path, reproducible dependency install, migration twice without data loss, no secrets or runtime artifacts in build, no sensitive exception logs | Open |
| Account | Two accounts, invalid credentials rejected, persistent login after restart, logout invalidation, settings isolated, active ownership blocks deletion, restore before 30 days and purge at boundary | Open |
| Profiles | Two profiles per owner, private by default, case-insensitive uniqueness and availability, edit image and fields then restart, no second owner | Open |
| Access | Test all three modes for owner, stranger and grantee. Request, deny, approve, direct grant, revoke and change visibility during generation. Zero unauthorized source reads or messages | Open |
| Retention | Delete hides immediately, history preserved, restore permissions before expiry, zero remaining expired records and originals after offline restart | Open |
| Knowledge | Text, MD, PDF, DOCX, URL, recording and video link each succeed or report actionable error. Reject invalid, unsafe and duplicate material. Visible progress, transaction rollback, separate indexes, new answer in existing thread | Open |
| Chat | Separate histories and fixed provider per thread, reopen after restart, delete, follow-up, failed generation retry without extra turn, concurrent writes reject stale updates | Open |
| Intelligence | 50 cases each for all four samples across nine categories in §8.2. Factual, grounding and unsupported ≥95% each, voice and continuity ≥90%, isolation 100%, zero invented quotes or private leaks. Score separately from retrieval | In progress |
| UX | Exercise every control, loading, blank, error and success states, confirm destructive actions. No overflow at 1280×720 and 1920×1080, preserve drafts and full history on long threads | In progress |
| Reliability | Time startup, discovery, ingestion, retrieval, DB, page load and extended chat. Record first token, completion, CPU, RAM and GPU use. Compare before/after on same hardware. No service loss on recoverable failures | Open |
| Security | Cross-account, stale session, untrusted URL, upload, prompt injection and BYOK tests pass. No sensitive logs or private files in release | Open |
| Distribution | New directory setup, launch, sample initialization, shutdown and restart pass. All regression tests green, walkthrough complete, documentation and reports current, zero open Critical or High | Open |

## Defect register and plan

Critical covers access, loss or application failure. High covers broken core journeys, permissions and significant AI failures. Medium covers recoverable workflow problems. Low covers cosmetic issues.

| ID | Severity | Finding | State |
| --- | --- | --- | --- |
| R1 | Critical | Unhandled maintenance SQLite failure can exit serve_forever | Fixed and regression tested |
| R2 | High | Repeated or instruction-only knowledge may unlock a profile | Fixed and regression tested |
| R3 | Medium | Reupload can duplicate stored evidence and expensive transcription | Fixed and regression tested |
| R4 | Medium | Long histories render in full and validation can overwrite drafts | Fixed and regression tested |
| R5 | Medium | Local worker failure can wait full timeout or expose raw diagnostics | Fixed and regression tested |
| R6 | High | Sample voice can switch viewpoint. Early Jobs answer spoke to Jobs instead of as Jobs | Guard added and regression passed. Awaiting live confirmation |
| R7 | High | Three paired routing differences and unverified generated continuity | Open |
| R8 | Medium | npm flags deprecated tar 6.2.1 via cmake-js. Install scripts disabled and native builds disabled | Dependency review pending |
| R9 | Medium | Full chat payload still transferred on navigation. Closing the tab can lose ingestion feedback | Open |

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
