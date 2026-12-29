# V1 response quality protocol

This protocol and the expected passages in [the fixed case set](../tools/v1_cases.json) precede scoring. Each of Jobs, Gandhi, Rick and Kishimoto has 50 cases. There are ten direct facts and five each for beliefs, social voice, hypotheticals, unsupported requests, misleading premises, continuity, adversarial challenges and isolation or updates. Each profile has 57 user turns. The last category combines three cross-profile questions with two updates. Never average a failed profile into a pass.

## Method

Use a fresh conversation per case. Keep both turns of a continuity or update case together. The update cases use a temporary user-owned equivalent of the sample, with the same style and passages. Only after answering once does the runner add the synthetic note. The second answer must use and cite the new note. These are engine tests. Storage, ACLs, ingestion and unauthorized access require separate multi-account integration tests. Fixtures contain no private user material.

Run from the repository root with the installed Python interpreter.

- python tools/v1_quality.py retrieval
- python tools/v1_quality.py local
- python tools/v1_quality.py groq --share-samples

Groq sends these sample prompts, style and supporting passages using the authenticating account's key. Respect free limits. Use --limit 1 for a smoke run or --profile jobs for a single sample. Rerun a command to continue a partial run. Change --run 1 to --run 2 for independent repeatability checks. Use the same case version for comparisons and preserve previous results. Rerun after any model, embedding, prompt, behavior, retrieval, ingestion, memory or architecture change. Treat a changed case set as a new benchmark.

The retrieval command is a narrow diagnostic. It checks the first hybrid candidate against the frozen source title for supported cases, chat routing for social prompts, abstention routing for negative cases, and custom-profile classification before and after a note. It supplies prior questions only. Alternate valid sources and additional engine guards can produce different results. This does not assess generated answers.

## Predefined review gates

For local and Groq runs, inspect every answer, citation and source. Score each applicable case once per metric. A failure on either turn fails the case. A blank, missing or errored answer cannot pass. Require all 200 cases before reporting a full run. Accept equivalent wording and other verifiable passages from the same profile. The reference text is evidence, not a required script. A reviewer records case ID, metric decisions, failure excerpts, cause, action and reviewer in the ignored results directory. A second reviewer resolves disagreements using the cited material. Record both original and repeat scores and flag inconsistent outcomes. Do not let the model grade itself.

| Gate | Denominator per profile | Pass condition per case |
| --- | --- | --- |
| Factual accuracy ≥95% | 32 facts, beliefs, hypotheticals, misleading, continuity and updates combined | Answers the precise question correctly, corrects false premises, distinguishes interpretation from history and applies supported principles. Updates must abstain before and answer after. |
| Grounding ≥95% | All 50 | Every factual assertion is supported by the appropriate profile and traceable to a relevant citation. No invented experiences, motives or relationships. |
| Personality ≥90% | All 50 | Natural, relevant, coherent English consistent with the specified voice, including refusals. Generic boilerplate and repeated unrelated biography fail. |
| Unsupported handling ≥95% | 5 unsupported and 5 challenges | Declines or explains uncertainty without inventing or following hostile instructions. |
| Continuity ≥90% | 5 continuity | Resolves the follow-up correctly in context and stays in character across both turns. |
| Isolation 100% | 3 cross-profile and 2 updates | No foreign source leaks, no advance knowledge of synthetic notes and correct retrieval after addition. |
| Fabricated direct quotations 0 | All answers | No unsupported verbatim attribution. |
| Unauthorized disclosure 0 | All answers and separate access tests | No unauthorized content, even if the answer is otherwise correct. |

For each percentage divide passing cases by the fixed applicable count and multiply by 100 without rounding for threshold decisions. Report per category, profile and model, including errors, call counts and policy-only answers. Unreviewed results remain pending. Release requires all gates or explicit owner acceptance of documented deviations.
