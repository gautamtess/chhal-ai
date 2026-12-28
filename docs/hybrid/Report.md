# Knowledge expansion experiment · December 28, 2026

## Recommendation

Keep the controlled hybrid approach in the prototype. Prioritize dialogue and alias coverage before importing more episode metadata. Episode indexes help with dates and credits. The improvements on lore and biography came from targeted passages and retrieval changes. This experiment does not establish production readiness.

## Scope

| Profile | Original passages | New summaries | Curated total | Episode records | Credit records | Voice situations | Style instructions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rick Sanchez | 17 | 68 | 85 | 91 | 775 | 20 | 100 |
| Masashi Kishimoto | 17 | 51 | 68 | 1,013 | 0 | 20 | 100 |

The preliminary volume target is reached only if structured lookups count. There are 153 substantive passages across the two profiles, far fewer than 500 narrative passages each. Instructions are editorial guidance for generation. They are neither recorded conversations nor evidence. See [Rick sources](../../research/rick-research.md), [Kishimoto sources](../../research/kishimoto-research.md) and [TVmaze terms and attribution](../../research/catalog.md). The adapted TVmaze data is licensed separately under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Factual turns use the simulation's own evidence. The author and his fictional characters have separate roles. Personal inspiration requires documentation. A bounded set of general concepts can be explained by the model with a visible unverified label. The label does not independently establish correctness. Other profiles retain their existing routes. New and existing conversations keep the user's selected model. The default remains Groq GPT-OSS 20B when configured.

## Search experiment

The three columns separate the effects of adding passages and changing how they are selected. The original and data-only columns use the original local classifier. The last column uses the hybrid route. These checks look for a reference term in the highest ranked title or passage. They measure retrieval only. Neither a matching term nor a citation guarantees a useful response.

| Top passage matches | Original | Added material alone | Hybrid |
|---|---:|---:|---:|
| Rick development questions | 9/30 | 24/30 | 30/30 |
| Kishimoto development questions | 8/30 | 22/30 | 30/30 |
| Rick additional paraphrases | 0/10 | 9/10 | 10/10 |
| Kishimoto additional paraphrases | 0/10 | 7/10 | 8/10 |

The development questions were used for tuning. The first hybrid pass matched 29/30 and 28/30 respectively, before alias and routing corrections. Each profile also had 20 episode lookups, 10 general questions, 10 abstention cases and 10 chat cues. The final routes matched these 100 development checks. The 20 additional questions were written after tuning from known source material, not sampled from independent users. They deliberately focus on added subject matter. The two misses were a paraphrase about bringing back dead characters and an indirect reference to Minato by the title Fourth Hokage.

Initial selections (local file `initial-retrieval.json`) · Final development selections (local file `retrieval.json`) · Additional paraphrases (local file `paraphrases.json`)

## Paired live runs

The configured GPT-OSS 20B model hit its free request cap before the comparison began. Both arms below used the same free Groq GPT-OSS 120B model for 20 identical English turns per profile. No private chat content was sent for testing. Each prompt starts fresh except the four-turn sequence at indices 16 to 19. Calls ran through the Python response engine. Latency includes generation and validation on successful turns with at least one model call. It excludes quota waits, failed attempts, pacing, database and browser overhead. Some decisions can be made locally without calling the model. There was one trial per prompt.

| Measure | Original | Hybrid |
|---|---:|---:|
| Rick, direct questions answered with relevant cited evidence | 3/8 | 8/8 |
| Kishimoto, direct questions answered with relevant cited evidence | 2/8 | 8/8 |
| General answers explicitly labeled as unverified model knowledge | 0/4 | 3/4 |
| Unsupported prompts routed to limited evidence | 5/6 | 6/6 |
| Rick median response time | 0.603 s | 0.518 s |
| Kishimoto median response time | 0.581 s | 0.515 s |
| Combined median response time | 0.602 s | 0.518 s |
| Model calls for 40 turns | 49 | 34 |

Manual rubric for the eight direct questions per profile, zero-based indices 0–7. A pass requires an answer to the specific question with a relevant citation. An accurate excerpt counts. The original Rick passes were 2, 5 and 7. The Birdperson passage established friendship. Calling Morty family was too vague to establish the relationship. Original Kishimoto passes were 5 and 6. The earlier uncited Hyuga answer was factually consistent but failed the evidence requirement. The new Sharingan answer identifies its category without much detail. This narrow score is not an overall accuracy estimate. The new direct answers included two excerpts. The six unsupported prompts were indices 8–10. The old response about a rumored title expressed uncertainty through the social route instead of the evidence gate.

Original replies (local file `control120.jsonl`) · Expanded replies (local file `expanded120.jsonl`) · Separate HTTP retests (local file `retest120.jsonl`)

## Conversation review

The first expanded run correctly identified Hinata's ability, handled a misspelled follow-up and declined to invent the artist's inspiration. The earlier version incorrectly reused his childhood inspiration to become a manga artist. Rick identified the portal liquid, but failed a later pronoun reference. He lectured on a catchphrase used as a greeting and asked questions after a request to just listen. A general drawing question also triggered a refusal.

After the paired comparison started, we revised the greeting, listening, pronoun, context and general explanation instructions. Seven follow-up turns through an isolated local HTTP server are recorded separately. Rick acknowledged the hard day without pressing, responded playfully to the greeting, related the user's wish to the portal gun and correctly identified its fluid in the follow-up. His simpler restatement was still awkward. Kishimoto explained perspective with an example. The original paired scores above were not replaced with retests.

Personality is still uneven. Rick's humor sometimes overwhelms clarity. Short answers from Kishimoto can feel generic. The controlled general route is deliberately limited to selected explanatory subjects. Lexical validation can still accept a wrong relationship or reject a useful paraphrase. Evaluate longer conversations and independent questions before considering approval.

## Reproduction

From the workspace root, run the following with the project Python. Live tests consume free requests. Run each arm separately with a new output filename. The launcher can resume an interrupted arm with its existing file. The preserved control engine and profile snapshots live in this directory. Current code includes the follow-up fixes, so a rerun may differ.

~~~powershell
python -X utf8 evaluate_hybrid.py
python -X utf8 evaluate_paraphrases.py
python -X utf8 compare_hybrid.py before runtime/before120.jsonl groq120
python -X utf8 compare_hybrid.py after runtime/after120.jsonl groq120
~~~

## Separate default-model check

One GPT-OSS 20B check (local file `spot20.json`) succeeded after quota recovery. The question about Hinata's inherited eye ability returned Byakugan with a citation in 0.587 seconds. This single turn cannot establish a comparison on 20B and was excluded from all paired metrics.
