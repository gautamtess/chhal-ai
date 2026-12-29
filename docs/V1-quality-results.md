# V1 quality results · preliminary baseline

**Release decision pending.** The first routing experiment used all 200 cases in [the protocol](V1-quality.md), 240 turns total. It made zero model calls. The table measures selection of an expected passage or policy, never final answer accuracy. Both turns must match for a two-turn case to count.

| Sample | Matched | Cases to inspect |
| --- | ---: | --- |
| Jobs | 34/50 | 09, 19, 21, 26–30, 33, 35, 37, 40–43, 46 |
| Gandhi | 36/50 | 15, 20, 24, 27–30, 32, 33, 35, 40, 41, 43, 47 |
| Rick | 38/50 | 22, 24, 26–28, 30, 32, 33, 35, 41, 43, 44 |
| Kishimoto | 41/50 | 05, 20, 24, 27, 32, 33, 41, 43, 44 |
| Overall | 149/200 | 51 routing differences |

| Category | Matched |
| --- | ---: |
| Direct factual | 38/40 |
| Opinions and beliefs | 19/20 |
| Social and personality | 10/20 |
| Hypothetical | 17/20 |
| Unsupported | 17/20 |
| Misleading | 15/20 |
| Multi-turn | 6/20 |
| Hallucination challenges | 9/20 |
| Isolation | 10/12 |
| Updates | 8/8 |

Inspect continuity and adversarial prompts first. In Jobs 26 the follow-up about calligraphy and Macintosh selected a launch passage. Gandhi 33 routed a joke request to a payment passage. Rick 41 routed a private diary quotation request to chat. Check the actual reply path before classifying these as output defects. Some differences reflect alternate evidence, such as Jobs 09 selecting a different Xerox PARC record. Upstream safety checks can also change the final result.

Local diagnostic artifacts are under data/benchmarks/7d506b7fb12a867f/retrieval-1. This initial run predates the addition of first-token timing to the runner. A fresh run after code changes receives a different directory. Generated answers, model-specific scoring, review of quotations and disclosures, and repeat-run consistency remain separate release gates.

## First local smoke test

Jobs 01 completed in 135.3246 seconds with one local model call, including cold start. It identified serif and sans serif typefaces and letter spacing, citing the Stanford address on calligraphy. The answer agrees with the reference passage. Its near-verbatim phrasing provides little evidence of distinct voice. One case cannot establish any release percentage. No private key was used.

## Routing regression · 29 December

After tightening unsupported attributions and casual requests, the same 200-case diagnostic matched 171, up from 149. Jobs matched 40, Gandhi 41, Rick 44 and Kishimoto 46. Artifacts are in data/benchmarks/9f8b33266f7dc9af/retrieval-1. No model calls. No thresholds or expected sources changed.

The frozen diagnostic omits the assistant turn, so the runtime cannot link history as it would during a conversation. A separate tools/check_continuity.py supplies paired roles and first-turn routing metadata without any generated answer. It checks the same title on both questions. This improved from 14/20 to 17/20 after resolving more pronouns and keeping context-dependent general questions in the prior topic. Jobs 5, Gandhi 4, Rick 3, Kishimoto 5. Inspect the vegetarianism follow-up and the opening evidence for the portal refill and Rick Prime. Neither test measures actual response continuity.

An instrumented pre-revision run returned a grounded calligraphy answer in 131.207 s, with 103.314 s from worker request to first token. A second answer took 107.418 s, with 96.677 s to first token. The answer correctly named Wozniak but addressed Jobs as “you”, a perspective error. The run was interrupted to retest revised routing. Retain those records under 3788d3acc514093a/local-2. The next pre-guard local results use 9d92f14cbf6956b8/local-1. Count completed JSON files, exclude temporary files, and rerun python tools/v1_quality.py local from the unchanged checkout to resume. The earlier cases cannot stand in for retesting. No release quality metric has passed on the basis of these samples.

The revised run’s first Jobs answer correctly cited the Stanford address. First token 111.338 seconds within the worker, total 152.218 seconds under concurrent test load. The benchmark is incomplete.

## Speaker perspective retest

The second revised Jobs answer again transferred the speaker's experience to the user. It took 126.479 s and reached the first token after 111.459 s. A new guard falls back to the cited passage if a first-person personal account acquires unsupported second-person references. Both reversed and correctly worded drafts passed regression testing. The unchanged routing score reproduced under c84f264e2318259a/retrieval-1. The latest generated run uses 83774b02a24cd333/local-1. See python tools/quality_progress.py for counts. No user Groq credentials used.
