# Chhal AI · V1.0 prototype

**Internal review edition** · Windows desktop · English · [Open the local app](http://127.0.0.1:8765/)

Chhal AI lets you create a personality, give it source material and hold independent conversations with it. The personality guides how it speaks. Retrieved passages support what it says about itself. The four built-in personalities are simulations. Generated answers are never authenticated quotations.

## A five-minute tour

1. Run `Start-Chhal.cmd` if the app is stopped. On a new PC follow the [setup instructions](../README.md#clean-windows-x64-installation) first. Create a local test account. There is no shared login.
2. Open **Discover** and choose a sample. Try a greeting, then a question from the table. Open **Sources** under the answer. Ask for a private detail that the sources do not cover and check whether it declines.
3. Start a second chat with **+**. Return to **Chats** to reopen the first thread. Each conversation keeps its own history and provider.
4. Create a hidden profile. Add a source, then follow the upload experiment below. For a second-account permissions test, use the [walkthrough](Walkthrough.md).

| Sample | Passages | Try asking |
| --- | ---: | --- |
| Steve Jobs | 127 | What did you learn from the rock tumbler? |
| Mohandas Karamchand Gandhi | 84 | What is tinkathia? |
| Rick Sanchez | 149 | What happened to the selfie with the President? |
| Masashi Kishimoto | 124 | Why did you use a cosplayer to draw Jiraiya? |

Each sample has 100 voice cues across 20 situations. Dated events for Jobs and Gandhi and episode metadata for Rick and Kishimoto are separate lookup tables. A voice cue can suggest humour or restraint. It cannot establish a personal memory.

## Verify an upload in the same chat

Choose **Knowledge → Add source**. Paste this fictional example, label it *Farm notes*, record its origin and confirm you have permission to use it.

> I was raised on a farm in the western mountains. My job was to teach children to grow apples, improve soil quality and raise chickens. Every autumn we walked through the orchard, collecting our finest harvest in large baskets.

Choose **Add and index**. Once ready, start a chat and ask where the person grew up. Then add a TXT file called *Festival calendar* containing the following sentence.

> The orchard festival takes place in September. We celebrate the harvest with our neighbours.

Return to the **same chat** and ask “When does the orchard festival take place?” Check for September and a citation to *Festival calendar*. Replacing or removing a source changes future retrieval. Earlier replies remain visible.

### What happens when you save

The server extracts readable text, splits it into passages and stores them with the source details in the local database. A profile needs at least 30 usable words and 12 distinct content terms across its unique passages. **Indexed** means a source is saved. **Ready** means the profile has enough material to start chatting. Neither status guarantees an answer to every question.

The next factual turn searches the current profile using word overlap and limited query expansion. Greetings bypass retrieval. No model training or restart is needed for user uploads. A source does not automatically change the saved voice. Use **Edit profile → Suggest style from knowledge** and review the suggestion before saving.

| Input | Prototype handling |
| --- | --- |
| TXT, Markdown, DOCX, text PDF | Up to 10 MiB and one million extracted characters per file. PDFs need a text layer and at most 300 pages. |
| Pasted text or public HTTPS page | Saved snapshot. A changed webpage must be imported again. |
| Public YouTube link | English captions first. Local Whisper can transcribe accessible English speech when captions fail. |
| Video and audio files | Up to 10 MiB and one hour. Speech only. Scans and silent footage need a text description. |

## Privacy and storage

**User profiles** support local Qwen and optional Groq. Owners choose **Only me**, **Everyone with chat access** or **Local only** in **Edit profile → Groq access**. The default is **Only me**. Accounts, extracted source text, chat history and permissions live in `data/chhal.sqlite3` by default. The local update after the prototype tag retains new document uploads under `data/uploads/<profile-id>/`. Back up the entire data folder with the server stopped. Use test material only. Hidden profiles are discoverable by their owners and approved viewers. Visible private profiles accept access requests. Public profiles are open to signed-in users. Answers may disclose information even with full source sharing disabled.

**Personal keys** · Open **Account settings → AI providers · Groq** to validate and save a key. Each chat participant supplies their own key for every profile, including built-in samples. Removing a key pauses cloud chats but retains their history. Local Qwen needs no key. For any eligible profile, Groq can receive the prompt, profile name and style, conversation context and selected passages after the participant consents. A chat keeps its provider. General explanations carry a separate label. They do not establish personal or fictional facts.

**Source distribution** includes code, SVG portraits and about 1.20 MB of JSON sample data. The app works without the original recordings. Keep the roughly 2.95 GB of MP4s under the ignored profile video folders. Use a Git archive of the locked version for distribution. Never share a copy of the entire working folder. Git ignore rules do not erase files from older commits.

**Cloud storage** is unconfigured. A private archive of original media would be independent of chat retrieval. Moving files alone would not index them or synchronize user accounts. Keep the active SQLite database outside shared sync folders.

## Review boundaries

The prototype demonstrates a complete local workflow. It has no hosted multi-device service. Local model responses can take over a minute. Search can miss paraphrases, and a citation does not guarantee the answer is correct. The [video evidence index](../research/videos.md) lists selected summaries from full audio processing of the four Rick and Kishimoto recordings. The [Jobs interview index](../research/jobs-research.md) covers the separate 1995 interview. Visual-only details can be missed. Existing benchmark questions are known to the development team. See the [verification record](../STATUS.md) for test scope and results.

The prototype baseline is frozen for review. Production goals and deployment decisions await separate instructions.
