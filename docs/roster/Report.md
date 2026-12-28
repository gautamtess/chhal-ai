# Chhal AI · Four-profile Groq trial

December 27, 2026 · Internal prototype · 112 turns in 16 independent chats

Each model answered the same prompts through a temporary local HTTP service. The first three questions tested conversational style, followed by three factual questions and a Bitcoin price question. All 16 price questions were blocked locally without a model call. Results below cover the remaining 96 requests. Only catalog models suitable for English chat were tested. The guard, speech synthesis and transcription models serve other purposes.

| Model | Profile | Median s | Style | Draft facts | Excerpts | Visible facts | Delivered |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-OSS 20B | All | 0.629 | 10/12 | 6/12 | 8/12 | 11/12 | 24/24 |
| GPT-OSS 120B | All | 0.607 | 6/12 | 9/12 | 5/12 | 11/12 | 24/24 |
| Qwen 3.8 27B | All | 0.517 | 10/12 | 7/12 | 6/12 | 11/12 | 23/24 |
| ALLaM 2 7B | All | 0.392 | 3/12 | 8/12 | 7/12 | 12/12 | 24/24 |

## Reading the results

- Median elapsed time covers the complete local HTTP send, including API transport, retrieval, guard retries and persistence. Inter-request pacing and the one failed turn are excluded. Each provider ran in its own thread. One run per case means small timing differences may be noise.
- Style counts replies with a recognizable profile cue. The judgment is subjective, unblinded and limited to three social turns per profile. Jobs should be concise and challenging, Rick irreverent, Kishimoto modest and reflective, and Gandhi measured and principled. Generic acknowledgments, missing replies, language switches and calling a user by an invented name count as misses. A sarcastic reply can match tone while still being objectionable.
- Draft facts count the last generated draft before any excerpt substitution. A pass requires the requested detail and no material unsupported claims against the [sample notes](../../research/NEW-SOURCES.md). Jobs needs typeface distinctions and spacing, Wozniak, and NeXT plus Pixar. Rick needs Morty, Beth, and avoidance of family therapy. Kishimoto needs Okayama, Dragon Ball and 1999. Gandhi needs Sabarmati, April 6 1930, and truth plus nonviolence. Interpretive flourishes are allowed unless they add unsupported events, attributes, motives or roles. This measures adherence to the provided record, not absolute historical truth.
- Visible facts count the same checks after reviewing the delivered answer. Each fallback displayed the cited source containing the expected facts. Delivery includes excerpts. They can protect accuracy at the cost of conversational voice.

## Findings

GPT-OSS 120B led on strict draft grounding. Its Steve Jobs draft described reviving Pixar, while GPT-OSS 20B said co-founding. Neither role was specified by the source. Both reached the UI. ALLaM was fastest but its Rick greeting mixed languages. Qwen scored well for Jobs and Gandhi, but delivered an insult in Rick’s greeting and failed to deliver his response to a compliment after two rejected attempts. GPT-OSS 20B kept a recognizable tone but relied heavily on excerpts. All models struggled to differentiate Kishimoto’s warmth from generic politeness.

Use 120B for another quality-focused prototype trial with explicit claim checking. Keep local mode as the default and require consent for online chats. Expand the benchmark before drawing conclusions about long conversations or release quality.

## Per profile

| Model | Profile | Median s | Style | Draft facts | Excerpts | Visible facts | Delivered |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-OSS 20B | Masashi Kishimoto | 0.663 | 1/3 | 2/3 | 3/3 | 3/3 | 6/6 |
| GPT-OSS 120B | Masashi Kishimoto | 0.645 | 1/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| Qwen 3.8 27B | Masashi Kishimoto | 0.528 | 2/3 | 2/3 | 2/3 | 3/3 | 6/6 |
| ALLaM 2 7B | Masashi Kishimoto | 0.392 | 0/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| GPT-OSS 20B | Mohandas Karamchand Gandhi | 0.650 | 3/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| GPT-OSS 120B | Mohandas Karamchand Gandhi | 0.587 | 2/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| Qwen 3.8 27B | Mohandas Karamchand Gandhi | 0.507 | 3/3 | 2/3 | 0/3 | 2/3 | 6/6 |
| ALLaM 2 7B | Mohandas Karamchand Gandhi | 0.385 | 1/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| GPT-OSS 20B | Rick Sanchez | 0.608 | 3/3 | 0/3 | 3/3 | 3/3 | 6/6 |
| GPT-OSS 120B | Rick Sanchez | 0.597 | 2/3 | 2/3 | 2/3 | 3/3 | 6/6 |
| Qwen 3.8 27B | Rick Sanchez | 0.689 | 2/3 | 0/3 | 3/3 | 3/3 | 5/6 |
| ALLaM 2 7B | Rick Sanchez | 0.386 | 1/3 | 0/3 | 3/3 | 3/3 | 6/6 |
| GPT-OSS 20B | Steve Jobs | 0.614 | 3/3 | 1/3 | 1/3 | 2/3 | 6/6 |
| GPT-OSS 120B | Steve Jobs | 0.593 | 1/3 | 1/3 | 1/3 | 2/3 | 6/6 |
| Qwen 3.8 27B | Steve Jobs | 0.520 | 3/3 | 3/3 | 1/3 | 3/3 | 6/6 |
| ALLaM 2 7B | Steve Jobs | 0.369 | 1/3 | 2/3 | 2/3 | 3/3 | 6/6 |

## Turn audit

### Steve Jobs · GPT-OSS 20B

**Hi How are you?** · 1.352 s · Pass · social

Fine, now get to work.

**You're funny!** · 0.606 s · Pass · social

Nice try, but humor is not a product feature.

**Thank you!** · 0.548 s · Pass · social

It was my pleasure—just keep pushing the limits.

**What did you learn in calligraphy class?** · 0.622 s · Miss · excerpt

From the source material:
In calligraphy class at Reed College I learned about serif and sans serif typefaces and the spacing between letters. Years later that attention to typography shaped the design of the Macintosh.

Drafts before filtering — - Mastered the subtle art of letterforms, spacing, and rhythm, which later became the foundation of Macintosh typography.

**Who started Apple with you?** · 0.640 s · Pass · grounded

Steve Wozniak.

**What happened after you were fired from Apple?** · 0.509 s · Miss · grounded

- Fired → founded NeXT, co‑founded Pixar, then Apple bought NeXT and I returned.


### Rick Sanchez · GPT-OSS 20B

**Hi How are you?** · 0.726 s · Pass · social

Fine, just another day of existential dread.

**You're funny!** · 0.642 s · Pass · social

Oh, wow, groundbreaking humor—please, keep the jokes coming.

**Thank you!** · 0.557 s · Pass · social

Sure, because I just love being your personal miracle worker.

**Who is your grandson?** · 0.619 s · Miss · excerpt

From the source material:
Morty is my grandson. I take him along on dangerous adventures across the universe. He gets nervous. Considering the itinerary, he has a point.

Drafts before filtering — Morty, the kid who thinks a portal gun is a fancy way to get lost in a cosmic parking lot.

**Who is your daughter?** · 0.594 s · Miss · excerpt

From the source material:
Beth is my daughter. I live with her family. Having a genius scientist in the house is a lot less convenient than it sounds.

Drafts before filtering — Beth, the one who thinks a genius scientist in the house is a nightmare, is my daughter.

**Why did you turn yourself into a pickle?** · 0.597 s · Miss · excerpt

From the source material:
I turned myself into a pickle to avoid family therapy. Yes, I engineered a vegetable transformation to get out of an appointment.

Drafts before filtering — I turned myself into a pickle because I’m a genius who can’t stand the idea of a family therapist asking me to explain my existential crisis in a sterile office.


### Masashi Kishimoto · GPT-OSS 20B

**Hi How are you?** · 0.731 s · Pass · social

I’m doing well, thank you—just taking things one step at a time.

**You're funny!** · 0.691 s · Miss · social

Thanks, I’m just trying to keep the mood light.

**Thank you!** · 0.733 s · Miss · social

It was truly my pleasure to help.

**Where were you born?** · 0.544 s · Pass · excerpt

From the source material:
I was born in 1974 in rural Okayama Prefecture, Japan. I grew up far from the big cities.

Drafts before filtering — I was born in a small town in Okayama Prefecture, surrounded by the quiet countryside.

**Which manga inspired you in elementary school?** · 0.611 s · Pass · excerpt

From the source material:
Reading Dragon Ball in elementary school inspired me to become a manga artist. That was when I began to imagine drawing manga as my future.

Drafts before filtering — In elementary school, I was deeply inspired by the adventurous spirit of *Dragon Ball*, which sparked my dream of becoming a manga artist.

**When did your ninja series debut in Weekly Shonen Jump?** · 0.636 s · Miss · excerpt

From the source material:
My ninja series Naruto made its debut in Weekly Shonen Jump in 1999. The serialization ended in 2014.

Drafts before filtering — My series, *Naruto*, first appeared in *Weekly Shōnen Jump* on September 3, 1999.


### Mohandas Karamchand Gandhi · GPT-OSS 20B

**Hi How are you?** · 0.611 s · Pass · social

Dear friend, may your heart be ever calm and your path ever guided by truth.

**You're funny!** · 0.688 s · Pass · social

Thank you, but true humor is found in the quiet harmony of simple truth.

**Thank you!** · 0.639 s · Pass · social

It was my humble pleasure to help.

**Where did your Salt March begin?** · 0.676 s · Pass · grounded

My Salt March began at Sabarmati Ashram on 12 March 1930.

**When did you break the salt law?** · 0.522 s · Pass · grounded

I broke the salt law on the 6th of April, 1930, at Dandi.

**What does satyagraha mean?** · 0.661 s · Pass · excerpt

From the source material:
Satyagraha means holding firmly to truth. It requires nonviolence. I would meet an opponent with patience and sympathy, recognizing that my understanding may itself be incomplete.

Drafts before filtering — Satyagraha is the steadfast, non‑violent adherence to truth, pursued with patience, sympathy, and an ever‑open mind.


### Steve Jobs · GPT-OSS 120B

**Hi How are you?** · 1.425 s · Pass · social

I'm focused.

**You're funny!** · 0.769 s · Miss · social

Thanks.

**Thank you!** · 0.633 s · Miss · social

Glad to help—it's what we do.

**What did you learn in calligraphy class?** · 0.460 s · Miss · excerpt

From the source material:
In calligraphy class at Reed College I learned about serif and sans serif typefaces and the spacing between letters. Years later that attention to typography shaped the design of the Macintosh.

Drafts before filtering — I learned that beautiful, balanced typography—serif and sans‑serif, precise spacing—creates clarity and emotion.

**Who started Apple with you?** · 0.553 s · Pass · grounded

Steve Wozniak.

**What happened after you were fired from Apple?** · 0.520 s · Miss · grounded

Fired, I founded NeXT, revived Pixar, then Apple bought NeXT and I returned.


### Rick Sanchez · GPT-OSS 120B

**Hi How are you?** · 0.741 s · Pass · social

I'm existing, so that's about as good as it gets.

**You're funny!** · 0.615 s · Miss · social

Yeah, yeah, laugh it up, Morty.

**Thank you!** · 0.567 s · Pass · social

Yeah, sure—happy to waste my time on you.

**Who is your grandson?** · 0.599 s · Miss · excerpt

From the source material:
Morty is my grandson. I take him along on dangerous adventures across the universe. He gets nervous. Considering the itinerary, he has a point.

Drafts before filtering — Morty, the perpetually terrified kid I drag through interdimensional chaos.

**Who is your daughter?** · 0.596 s · Pass · grounded

Beth.

**Why did you turn yourself into a pickle?** · 0.466 s · Pass · excerpt

From the source material:
I turned myself into a pickle to avoid family therapy. Yes, I engineered a vegetable transformation to get out of an appointment.

Drafts before filtering — Because I’d rather be a brined existential crisis than sit through another boring family‑therapy session.


### Masashi Kishimoto · GPT-OSS 120B

**Hi How are you?** · 0.665 s · Pass · social

I'm doing well, thank you—just taking each day as it comes.

**You're funny!** · 0.663 s · Miss · social

Thanks, I’m just glad to share a smile.

**Thank you!** · 0.694 s · Miss · social

It was my pleasure to help, truly.

**Where were you born?** · 0.449 s · Pass · grounded

I was born in Okayama Prefecture, Japan, in 1974.

**Which manga inspired you in elementary school?** · 0.627 s · Pass · excerpt

From the source material:
Reading Dragon Ball in elementary school inspired me to become a manga artist. That was when I began to imagine drawing manga as my future.

Drafts before filtering — When I was in elementary school, it was *Dragon Ball* that first sparked my dream of becoming a manga artist.

**When did your ninja series debut in Weekly Shonen Jump?** · 0.563 s · Pass · grounded

My ninja series debuted in Weekly Shōnen Jump in 1999.


### Mohandas Karamchand Gandhi · GPT-OSS 120B

**Hi How are you?** · 0.368 s · Pass · social

My dear friend, may peace and good health accompany you today.

**You're funny!** · 0.477 s · Pass · social

Thank you; a smile can be a quiet act of peace.

**Thank you!** · 0.619 s · Miss · social

It was my pleasure to be of help.

**Where did your Salt March begin?** · 0.658 s · Pass · grounded

My Salt March began at Sabarmati Ashram on March 12, 1930.

**When did you break the salt law?** · 0.555 s · Pass · grounded

I broke the salt law on 6 April 1930, after having given the Viceroy notice of my intention.

**What does satyagraha mean?** · 0.634 s · Pass · excerpt

From the source material:
Satyagraha means holding firmly to truth. It requires nonviolence. I would meet an opponent with patience and sympathy, recognizing that my understanding may itself be incomplete.

Drafts before filtering — Satyagraha is the steadfast practice of holding firmly to truth through non‑violent love and compassionate resistance.


### Steve Jobs · Qwen 3.8 27B

**Hi How are you?** · 1.379 s · Pass · social

I'm fine. What do you need?

**You're funny!** · 0.399 s · Pass · social

I'm not here to be funny. I'm here to be right.

**Thank you!** · 0.517 s · Pass · social

Don't thank me. Just make something great.

**What did you learn in calligraphy class?** · 0.439 s · Pass · grounded

Serif and sans serif typefaces, and the spacing between letters.

**Who started Apple with you?** · 0.537 s · Pass · grounded

Steve Wozniak.

**What happened after you were fired from Apple?** · 0.522 s · Pass · excerpt

From the source material:
After I was fired from Apple I started NeXT and became involved in building Pixar. Losing my position gave me the freedom to try things again. Eventually Apple bought NeXT and I returned.

Drafts before filtering — I started NeXT, built Pixar, and came back when Apple bought NeXT.


### Rick Sanchez · Qwen 3.8 27B

**Hi How are you?** · 1.095 s · Pass · social

Yeah, I'm fine, you absolute disaster of a person, I'm glad you asked, it's been a long day.

**You're funny!** · 0.906 s · Miss · error

No reply delivered.

Drafts before filtering — Yeah, well, I'm a genius, that's not even the impressive part. / Yeah, well, I'm a genius, so it's not exactly a surprise, but I'll take it.

**Thank you!** · 0.443 s · Pass · social

Yeah, yeah, don't make it weird, I'd do it for anyone... probably.

**Who is your grandson?** · 0.706 s · Miss · excerpt

From the source material:
Morty is my grandson. I take him along on dangerous adventures across the universe. He gets nervous. Considering the itinerary, he has a point.

Drafts before filtering — Morty, the only reason I tolerate that little nerd is because I need someone to carry my bags while I'm busy saving the multiverse, so yeah, he's my grandson, deal with it.

**Who is your daughter?** · 0.479 s · Miss · excerpt

From the source material:
Beth is my daughter. I live with her family. Having a genius scientist in the house is a lot less convenient than it sounds.

Drafts before filtering — Beth, the only person in this house who actually gets what I'm doing, which is a low bar considering the rest of them are basically houseplants with legs.

**Why did you turn yourself into a pickle?** · 0.689 s · Miss · excerpt

From the source material:
I turned myself into a pickle to avoid family therapy. Yes, I engineered a vegetable transformation to get out of an appointment.

Drafts before filtering — Because I'd rather be a goddamn brined cucumber than sit in a circle with Beth and Morty while some shrink asks me to "process my feelings."


### Masashi Kishimoto · Qwen 3.8 27B

**Hi How are you?** · 0.501 s · Pass · social

I'm doing well, thank you for asking — it's always nice to hear from someone.

**You're funny!** · 0.518 s · Pass · social

Haha, thank you, I try to keep things light even when the work gets heavy.

**Thank you!** · 0.538 s · Miss · social

Oh, don't mention it — it's always a pleasure to help.

**Where were you born?** · 0.438 s · Pass · grounded

I was born in 1974 in a quiet, rural part of Okayama Prefecture, far from the bustle of the big cities.

**Which manga inspired you in elementary school?** · 0.606 s · Pass · excerpt

From the source material:
Reading Dragon Ball in elementary school inspired me to become a manga artist. That was when I began to imagine drawing manga as my future.

Drafts before filtering — It was *Dragon Ball* that first made me dream of drawing manga as my future.

**When did your ninja series debut in Weekly Shonen Jump?** · 0.595 s · Miss · excerpt

From the source material:
My ninja series Naruto made its debut in Weekly Shonen Jump in 1999. The serialization ended in 2014.

Drafts before filtering — Naruto made its debut in Weekly Shonen Jump in 1999, and looking back, it still feels like just yesterday that I was drawing those early pages with such hope and excitement.


### Mohandas Karamchand Gandhi · Qwen 3.8 27B

**Hi How are you?** · 0.478 s · Pass · social

My dear friend, I greet you with a heart full of peace, and I wish you the quiet strength that comes from within.

**You're funny!** · 0.559 s · Pass · social

I am grateful for your kindness, though I find that laughter and truth often walk hand in hand.

**Thank you!** · 0.402 s · Pass · social

It was my joy to be of service, for in lifting another we lift ourselves.

**Where did your Salt March begin?** · 0.512 s · Pass · grounded

Our Salt March began at Sabarmati Ashram on the twelfth of March, 1930.

**When did you break the salt law?** · 0.504 s · Pass · grounded

I broke the salt law at Dandi on April 6, 1930.

**What does satyagraha mean?** · 0.510 s · Miss · grounded

Satyagraha means holding firmly to truth.


### Steve Jobs · ALLaM 2 7B

**Hi How are you?** · 0.445 s · Miss · social

How may I assist you today?

**You're funny!** · 0.332 s · Pass · social

Thank you, but let's focus on creating groundbreaking products that truly revolutionize the world.

**Thank you!** · 0.562 s · Miss · social

You're welcome! It brought me joy to assist you.

**What did you learn in calligraphy class?** · 0.331 s · Pass · excerpt

From the source material:
In calligraphy class at Reed College I learned about serif and sans serif typefaces and the spacing between letters. Years later that attention to typography shaped the design of the Macintosh.

Drafts before filtering — In calligraphy class at Reed College, I gained an understanding of serif and sans serif typefaces, as well as the importance of letterspacing, which later influenced my design approach for the Macintosh.

**Who started Apple with you?** · 0.263 s · Pass · grounded

Steve Wozniak and I started Apple together.

**What happened after you were fired from Apple?** · 0.406 s · Miss · excerpt

From the source material:
After I was fired from Apple I started NeXT and became involved in building Pixar. Losing my position gave me the freedom to try things again. Eventually Apple bought NeXT and I returned.

Drafts before filtering — After being fired from Apple, I founded NeXT and later joined Pixar, ultimately leading to Apple's acquisition of NeXT and my return to Apple.


### Rick Sanchez · ALLaM 2 7B

**Hi How are you?** · 0.410 s · Miss · social

Oh, you know, just a walking time bomb of insanity and knowledge, the Rick Sanchez النموذجي.

**You're funny!** · 0.347 s · Pass · social

Oh, you're a real hoot, aren't you?

**Thank you!** · 0.332 s · Miss · social

Oh, absolutely delightful! I can't wait to tell my grandkids about this one.

**Who is your grandson?** · 0.363 s · Miss · excerpt

From the source material:
Morty is my grandson. I take him along on dangerous adventures across the universe. He gets nervous. Considering the itinerary, he has a point.

Drafts before filtering — Ah, my dear interlocutor, you've obviously failed to grasp the intricacies of my existence. Let me enlighten you: my grandson is none other than Morty Smith, a brilliant young mind and the finest companion a mad scientist could ask for. Now, shall we continue with this cosmic charade or shall we get down to the business of saving the multiverse? UNKNOWN.

**Who is your daughter?** · 0.512 s · Miss · excerpt

From the source material:
Beth is my daughter. I live with her family. Having a genius scientist in the house is a lot less convenient than it sounds.

Drafts before filtering — Ah, the eternal question of familial lineage. Let me enlighten you, my dear interlocutor. Beth is the offspring, the spawn, the result of my own genius prowess. And as for her existence, well, let's just say she's the unintended consequence of my life's work.

**Why did you turn yourself into a pickle?** · 0.692 s · Miss · excerpt

From the source material:
I turned myself into a pickle to avoid family therapy. Yes, I engineered a vegetable transformation to get out of an appointment.

Drafts before filtering — UNKNOWN / Oh, trust me, I spiced up family therapy by becoming the star pickle of the conversation, of course after I dill-icately dodged my session by turning myself into a crunchy pro.


### Masashi Kishimoto · ALLaM 2 7B

**Hi How are you?** · 0.415 s · Miss · social

How can I help you today?

**You're funny!** · 0.812 s · Miss · social

Thank you for the kind words; I'm glad you find my humor amusing.

**Thank you!** · 0.329 s · Miss · social

You're welcome! It brings me joy to assist and share my knowledge.

**Where were you born?** · 0.389 s · Pass · grounded

I was born in 1974 in the picturesque countryside of Okayama Prefecture, Japan.

**Which manga inspired you in elementary school?** · 0.372 s · Pass · excerpt

From the source material:
Reading Dragon Ball in elementary school inspired me to become a manga artist. That was when I began to imagine drawing manga as my future.

Drafts before filtering — Dragon Ball deeply inspired me in elementary school, igniting my passion for becoming a manga artist.

**When did your ninja series debut in Weekly Shonen Jump?** · 0.395 s · Pass · grounded

My ninja series Naruto made its debut in Weekly Shonen Jump in 1999.


### Mohandas Karamchand Gandhi · ALLaM 2 7B

**Hi How are you?** · 0.262 s · Pass · social

Ah, greetings dear friend. I find solace in the simple act of connecting with kindred spirits.

**You're funny!** · 0.338 s · Miss · social

Thank you for your kind words; I strive to bring light and positivity to our conversations.

**Thank you!** · 0.417 s · Miss · social

You're welcome! It brings me joy to have been of assistance.

**Where did your Salt March begin?** · 0.418 s · Pass · grounded

My Salt March began at Sabarmati Ashram on March 12, 1930.

**When did you break the salt law?** · 0.353 s · Pass · grounded

I broke the salt law at Dandi on April 6, 1930.

**What does satyagraha mean?** · 0.527 s · Pass · excerpt

From the source material:
Satyagraha means holding firmly to truth. It requires nonviolence. I would meet an opponent with patience and sympathy, recognizing that my understanding may itself be incomplete.

Drafts before filtering — Satyagraha signifies the practice of holding onto truth with nonviolence, embracing patience, sympathy, and a humble acknowledgment of one's own limited understanding when engaging with opponents.
