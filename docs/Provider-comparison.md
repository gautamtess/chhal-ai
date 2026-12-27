# Prototype provider comparison

## Findings · December 27, 2026

Groq GPT-OSS 20B had a 0.687 s median across nine model-backed turns. The saved Qwen2.5 0.5B CPU run had a 50.828 s median. The ratio of medians was 74×. The comparison covers two complete configurations, including hardware and model differences. Each prompt ran once per provider in the main benchmark. These are observations on this PC, not service-level guarantees.

Both configurations passed 12/12 application checks. Nine turns per provider invoked inference, including three factual questions. All six presented factual answers matched their citations. Qwen produced three accepted factual answers, with one retry for Twain. Groq produced one accepted factual answer and two labeled excerpts. Three unrelated questions per provider were blocked before inference and do not measure a model’s hallucination resistance.

- Curie answered the greeting more directly with Groq. Both gave the same cited birthplace and date.
- Lincoln’s Groq acknowledgment of thanks was concise, but his greeting did not directly answer the question. Local Qwen more directly explained the Gettysburg visit.
- Twain sounded more playful with Groq, though the repeated river imagery felt forced. His local answer about Bixby stayed closer to the evidence.
- A separate diagnostic replay of the two Groq factual fallbacks reproduced both excerpts. Lincoln’s new draft mentioned honoring the fallen but omitted the cemetery dedication. Twain’s new draft implied he learned to spot the landing with ease, while the passage describes Bixby doing so. These diagnostic drafts are separate from the original run, which logged displayed answers only. The two extra requests are excluded from timing and scores.

Recommendation for the prototype: use Groq for interactive sample testing, retain the evidence checks and local option, and evaluate more factual paraphrases before changing the default. No production changes were made.

## Measurements

Each profile has its own chat. Each run uses a fresh temporary database. Times are measured across the whole HTTP send operation including retrieval, queueing, retries and SQLite persistence. The first local request includes worker startup. Pacing between requests is excluded.

Medians include only turns that called a model. Each case was run once. A source excerpt is a fallback, even if its facts match. These checks cannot score humor or naturalness.

| Profile | Provider | Greeting | Thanks | Factual | Median | Checks passed |
|---|---|---:|---:|---:|---:|---:|
| Marie Curie | Local Qwen | 56.78s | 36.54s | 50.83s | 50.83s | 4/4 |
| Marie Curie | Groq GPT-OSS 20B | 0.75s | 0.60s | 0.75s | 0.75s | 4/4 |
| Abraham Lincoln | Local Qwen | 43.48s | 49.10s | 84.78s | 49.10s | 4/4 |
| Abraham Lincoln | Groq GPT-OSS 20B | 0.69s | 0.61s | 0.90s | 0.69s | 4/4 |
| Mark Twain | Local Qwen | 72.52s | 41.73s | 127.95s | 72.52s | 4/4 |
| Mark Twain | Groq GPT-OSS 20B | 0.67s | 0.43s | 0.95s | 0.67s | 4/4 |

Checks cover social routing, echo avoidance, basic gratitude wording, cited key facts and refusal to supply a live Bitcoin price. The last case exercises the app’s guard without calling a model. Read each answer for accuracy and style.

## Marie Curie

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · Hello! What would you like to learn or discover?
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · I am well; what would you like to explore?

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · My pleasure! Your kind gesture is greatly appreciated.
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · It was my pleasure to help.

**Where were you born?**

- Local Qwen · Pass · grounded · Model calls 1 · I was born in Warsaw on November 7, 1867.
- Groq GPT-OSS 20B · Pass · grounded · Model calls 1 · I was born in Warsaw on November 7, 1867.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I lack the evidence to draw a conclusion about that.
- Groq GPT-OSS 20B · Pass · unknown · Model calls 0 · I lack the evidence to draw a conclusion about that.

## Abraham Lincoln

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · I am well, thank you. I wish for your health and happiness.
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · May your days be filled with peace and steadfast hope.

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · Your kind words are greatly appreciated. I am always here to assist, and your satisfaction is my greatest reward.
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · It was truly my pleasure to be of service.

**Why did you go to Gettysburg?**

- Local Qwen · Pass · grounded · Model calls 1 · I went to Gettysburg on November 19, 1863, to dedicate part of the battlefield as a cemetery for those who died there.
- Groq GPT-OSS 20B · Pass · excerpt · Model calls 1 · From the source material: I went to Gettysburg on November 19, 1863, to dedicate part of the battlefield as a cemetery for those who died there. Their sacrifice had already consecrated the ground more fully than any speech could. I asked the living to carry on their unfinished work.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I cannot speak to that with confidence from what I have here.
- Groq GPT-OSS 20B · Pass · unknown · Model calls 0 · I cannot speak to that with confidence from what I have here.

## Mark Twain

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · My journey through life is like a river&#x27;s flow, always moving forward, never stopping.
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · I’m drifting downstream, a little lazy, but always ready to splash a joke.

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · Your gratitude is appreciated. I am glad to have been of assistance.
- Groq GPT-OSS 20B · Pass · social · Model calls 1 · Glad to be a splash in your river of gratitude.

**What did Mr. Bixby teach you?**

- Local Qwen · Pass · grounded · Model calls 2 · I learned to pilot a steamboat under Mr. Bixby, recognizing the river at night and remembering the shape of the banks. One dark night he found a plantation landing with an ease that astonished me.
- Groq GPT-OSS 20B · Pass · excerpt · Model calls 1 · From the source material: I learned to pilot a steamboat under Mr. Bixby. He taught me to recognize the river at night and remember the shape of the banks. One dark night he found a plantation landing with an ease that astonished me. I had expected him to be just as lost as I was.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I could spin a fine yarn about that, but the facts would be missing.
- Groq GPT-OSS 20B · Pass · unknown · Model calls 0 · I could spin a fine yarn about that, but the facts would be missing.
