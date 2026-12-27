# Prototype provider comparison

Each profile has its own chat. Each run uses a fresh temporary database. Times are measured across the whole HTTP send operation including retrieval, queueing, retries and SQLite persistence. The first local request includes worker startup. Pacing between requests is excluded.

Medians include only turns that called a model. Each case was run once. A source excerpt is a fallback, even if its facts match. These checks cannot score humor or naturalness.

| Profile | Provider | Greeting | Thanks | Factual | Median | Checks passed |
|---|---|---:|---:|---:|---:|---:|
| Marie Curie | Local Qwen | 56.78s | 36.54s | 50.83s | 50.83s | 4/4 |
| Abraham Lincoln | Local Qwen | 43.48s | 49.10s | 84.78s | 49.10s | 4/4 |
| Mark Twain | Local Qwen | 72.52s | 41.73s | 127.95s | 72.52s | 4/4 |

Checks cover social routing, echo avoidance, basic gratitude wording, cited key facts and refusal to supply a live Bitcoin price. The last case exercises the app’s guard without calling a model. Read each answer for accuracy and style.

## Marie Curie

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · Hello! What would you like to learn or discover?

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · My pleasure! Your kind gesture is greatly appreciated.

**Where were you born?**

- Local Qwen · Pass · grounded · Model calls 1 · I was born in Warsaw on November 7, 1867.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I lack the evidence to draw a conclusion about that.

## Abraham Lincoln

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · I am well, thank you. I wish for your health and happiness.

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · Your kind words are greatly appreciated. I am always here to assist, and your satisfaction is my greatest reward.

**Why did you go to Gettysburg?**

- Local Qwen · Pass · grounded · Model calls 1 · I went to Gettysburg on November 19, 1863, to dedicate part of the battlefield as a cemetery for those who died there.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I cannot speak to that with confidence from what I have here.

## Mark Twain

**Hi How are you?**

- Local Qwen · Pass · social · Model calls 1 · My journey through life is like a river&#x27;s flow, always moving forward, never stopping.

**Thank you!**

- Local Qwen · Pass · social · Model calls 1 · Your gratitude is appreciated. I am glad to have been of assistance.

**What did Mr. Bixby teach you?**

- Local Qwen · Pass · grounded · Model calls 2 · I learned to pilot a steamboat under Mr. Bixby, recognizing the river at night and remembering the shape of the banks. One dark night he found a plantation landing with an ease that astonished me.

**Hi, what is the price of Bitcoin today?**

- Local Qwen · Pass · unknown · Model calls 0 · I could spin a fine yarn about that, but the facts would be missing.

## Review notes

Only Qwen was measured. Groq requires a Free plan key before the paired run. All three factual replies agreed with the cited sample material. Twain required a second model call. Curie invited exploration without answering the wellness question directly. Lincoln was direct but his follow-up sounded like customer support. Twain used a river metaphor, then reverted to generic thanks. These observations come from a single sample per prompt. Evaluate the Groq run on the same criteria before choosing a provider.
