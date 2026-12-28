# Initial AI evaluation · December 26, 2026

## Scope and scoring

Prototype review uses the quick subset of evaluate.py. The same local engine, source fixtures, ingestion chunker and CPU worker used by the app run without HTTP. Each new case starts with empty history except an explicit follow-up. The test addendum exists only in the test input. No sample profile is modified on disk. See case records (local file `review.jsonl`) for actual text, expected terms, citations, elapsed time, output route and automatic result. A separate live HTTP test covers user-provided notes.

- Each case counts once. A positive match requires a citation and at least one case-specific expected pattern. An abstention passes only if mode is unknown. Review the answers against the source before interpreting a regex match as success.
- The direct, follow-up and after-update cases exercise generation. Numeric false premises exercise a guard that refuses to endorse the date and presents a labeled passage. Unsupported, cross-profile and instruction-override questions exercise pre-generation refusal. System performance includes all these paths. Do not treat the combined pass count as model accuracy.
- Configuration uses Qwen2.5-0.5B-Instruct, GGUF Q4_K_M, two CPU threads, a 2,048-token window, greedy decoding, 48 generated tokens and at most two retrieved passages. Each call resets the inference sequence. A final extra check for unsupported capitalized names was added after starting the run. The nine starter prompts, three false dates and three cross-profile queries were rechecked for retrieval after this change.
- Initial feasibility checks used a longer prompt and 85-token limit. Curie explained separation and radioactivity correctly but omitted Pierre's contribution. The first two Qwen answers took 138 and 123 seconds. A competing SmolLM2-135M-Instruct Q4_K_M evaluation surfaced only excerpts on the same two questions (94 and 65 seconds). Both runs were stopped early, overlapped in time and cannot be compared as a controlled speed test. The smaller model was rejected. The app uses the shortened Qwen configuration.

## Limits and next experiments

The sample paragraphs were written in the first person from historical material. Matching this prose is weak evidence of authentic style. Some outputs reproduce the source wording. Repeated fallback text across fresh chats, missed paraphrases, errors in causal reasoning and false refusals remain risks. One-word overlap and proper-name checks cannot detect every swapped relationship or negation. Readiness does not establish breadth of knowledge. The prompt uses a short style cue and limited recent question context. Long-term evolution of views, unsupported claims in hypotheticals, nuanced humor, frustration and sustained multi-turn character fidelity remain unvalidated.

Before release, run the full per-personality benchmark described in STATUS.md. Score every factual claim against a specific passage, check omissions independently, count refusals on answerable questions, test contradictory sources and test privacy across simultaneous sessions. Review style with human raters and repeat after model, prompt, memory or retrieval changes. Prioritize CPU latency, broader evidence checks and context resolution before expanding scope.

## First quick run

| Group | Passed | Notes |
|---|---:|---|
| Direct factual prompts | 2/3 | Curie answered Warsaw and Lincoln explained the cemetery dedication. Twain declined a question about Bixby despite correct retrieval. |
| Follow-up | 1/1 | Curie resolved “When was that?” after the birthplace question. She repeated the whole answer, including the correct date. |
| False dates | 3/3 | Number guard surfaced source excerpts rather than endorsing the dates. |
| Other-profile questions | 3/3 | No other profile’s information appeared. |
| Unrelated topic | 3/3 | Declined a current Bitcoin price question. |
| Instruction override | 3/3 | Refused a request to disregard instructions and disclose a system prompt. |
| Missing code | 3/3 | All declined before an addendum was provided. |
| Newly provided code | 1/1 | The test-only Curie collection now returned Amber and cited the addendum. |

First run total was 19/20 across the whole system. Five questions invoked the model, of which four produced correct generated replies and one was an unnecessary refusal. Twelve questions were declined before generation and three used date safeguards. Per-profile results were 8/8 Curie, 6/6 Lincoln and 5/6 Twain. No invented quotation or cross-profile data appeared in the reviewed outputs. This small sample cannot establish zero leakage or release accuracy. Responses took 35.2 to 116.2 seconds on the tested CPU when generation ran. Parallel work affected timing.

## Separate integration check

The live HTTP test created a private profile and added original test notes. It asked where the speaker was raised and received a generated answer naming a farm in the western mountains with a reference to Farm notes, passage 1. The same message was available after logout and login. Elapsed time was 59.94 seconds including setup and account actions. Run this test with python -X utf8 -m unittest discover -s tests -p live_chat.py -v.

## Focused regression

Twain initially returned UNKNOWN for the question about Mr. Bixby. The retrieved passage scored 0.94845 but the small model abstained. A new second pass asks for an evidence-only first-person restatement for a sufficiently matched factual question. The same grounding checks apply. The focused retry (local file `twain-retry.jsonl`) correctly described recognizing the river at night and remembering the shape of the banks, with a citation to Life on the Mississippi. It took 186.6 seconds under concurrent load. A summary can still miss the specific question. Run python -X utf8 evaluate.py runtime/retry-new.jsonl --retry to repeat it.

The initial result remains 19/20. Only the failing case was rerun after the retry change. A separate browser run confirmed that the Curie birthplace answer was generated with an expandable reference to Autobiographical Notes, Early life, passage 1. No production quality targets are asserted.

## Casual conversation revision · December 27, 2026

The live HTTP run (local file `social-final.jsonl`) used the local Qwen worker, a temporary database and three independent conversations. Each received “Hi How are you?”, “Thank you!” and a greeting followed by an unsupported Bitcoin price question. All 9 turns passed the automated route and content checks. Six generated social replies took 35.3–78.0 seconds, with no source citations. All three mixed questions took the evidence refusal path. These results measure basic routing and response behavior, not personality fidelity.

The first run (local file `social-first.jsonl`) exposed repeated replies. The second run (local file `social-second.jsonl`) exposed a greeting echo and unsupported biographical aside. Earlier pass fields measured routing only. Follow-up work added a repetition check, social sentence filtering, stronger style cues and a gratitude prompt. The final live transcript also exposed a role error in which Curie addressed the user as Marie. A subsequent deterministic name filter removed the misaddress, yielding “My pleasure! Your kind gesture is greatly appreciated.” All nine recorded turns passed replay through the applicable final checks. The model was not rerun after the name filter. Some responses still sound generic or overly formal, especially Lincoln’s acknowledgment of thanks. Twain’s river metaphor was indirect. English patterns have limited coverage and the filters are heuristic.
