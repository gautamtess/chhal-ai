# Chhal AI (छल)

Chhal AI is a local-first app for creating AI personalities from your own material and chatting with them. Capture the way someone speaks, the stories they tell, and the ideas they care about through writing, interviews, and recordings.

You could preserve family stories with a relative’s permission, explore a fictional character you’re writing, or turn your own notes into a conversational profile. The included profiles are examples. You can create and manage your own entirely through the app.

> The personality determines how the chatbot responds. The knowledge base determines what it knows.

[Quick start](#quick-start) · [Create a personality](#create-a-personality) · [Privacy](#privacy-and-sharing) · [Roadmap](#roadmap)

## Features

- **Personality profiles** — Describe a conversational style, or ask Chhal AI to suggest one from your sources. Review and edit the suggestion before saving.
- **A knowledge base for each profile** — Paste text, upload documents or recordings, or import public web pages and YouTube links. Add or replace sources as your collection grows.
- **Source-based conversations** — Chat casually, ask follow-up questions, and inspect citations for factual answers. New knowledge becomes available in existing chats once indexing finishes.
- **Independent chat histories** — Start separate conversations with the same personality and return to each one later.
- **Controlled sharing** — Keep a profile hidden, make it discoverable by request, or open it to all accounts on the same installation.
- **Local or optional cloud inference** — Run Qwen on your CPU without an API key. If the profile owner allows it, you can also use your own Groq key.

## Quick start

V1.0 runs on **Windows x64** in a desktop browser. You’ll need Python 3.11+ with pip, Node.js 22.9+ x64 with npm, Windows curl, and several GB of free disk space. Make sure the commands are on your PATH. The initial setup requires internet access.

### 1. Get the app

Download and extract the repository ZIP, or clone it with Git.

```powershell
git clone https://github.com/gautamtess/chhal-ai.git
cd chhal-ai
```

### 2. Install and launch

From the project folder, double-click `Setup.cmd` and wait for the ready message. Then double-click `Start-Chhal.cmd`. You can also run both from PowerShell.

```powershell
.\Setup.cmd
.\Start-Chhal.cmd
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) and choose **Create account**. Your account belongs to this installation.

Keep the terminal open while using the app. Press **Ctrl+C** to stop it. On subsequent launches, run only `Start-Chhal.cmd`.

## Create a personality

1. Select **Create profile**. Give the personality a display name, a unique handle, and a description. New profiles are private and hidden by default.
2. Describe how the personality should sound. For example, “Warm and practical. Use short sentences and explain ideas through everyday examples.”
3. Choose **Create and add knowledge** → **Add source**. Add material you have permission to use, identify its origin, and select **Add and index**.
4. Once the profile is ready, choose **New chat**. Try a greeting, then ask a question that only the source material can answer. Open **Sources** to check the evidence.

For a hands-on example, try [the library exercise](http://127.0.0.1:8765/guide/index.html) while the app is running. Ask about a delivery schedule, add the missing information, then ask again in the same chat.

### Supported sources

| Source | What Chhal AI uses |
| --- | --- |
| Pasted text, TXT, Markdown | Written content |
| PDF and DOCX | Extractable text. Scanned PDFs need a text layer. |
| Public HTTPS pages | A snapshot of the page’s readable text |
| Audio, video and YouTube | English captions or speech transcribed locally |

Upload up to **2 GiB per video**, 500 MiB per audio file, 100 MiB per PDF, 50 MiB per DOCX, or 25 MiB per TXT or Markdown file. Local transcription supports up to four hours of audio.

Keep the tab open during transfer. If interrupted, return to **Knowledge** and select the same file within seven days to resume. Once the transfer finishes, indexing continues in the background while the server runs. You can check progress, cancel the job, or keep chatting with previously indexed material. See the [knowledge guide](docs/KNOWLEDGE.md) for supported formats and processing limits.

## What to expect

Chhal AI creates a **text-based simulation**. A profile can reflect someone’s documented experiences and communication style, but it cannot authenticate their identity, recover unrecorded memories, or speak on their behalf. Audio and video contribute spoken content. The app does not clone voices or interpret visual scenes.

When the sources don’t support a factual answer, the assistant is designed to acknowledge the gap. It can still misinterpret a question, miss a relevant passage, or make a mistake. Check citations before relying on an answer. **Ready** means the profile has enough usable text to start chatting. How well it reflects a personality depends on the range and quality of the sources.

## Privacy and sharing

- Local chat works offline after setup. Importing links and using Groq require internet access.
- Accounts, chats, and uploaded originals are stored locally under `data/` by default. Anyone with filesystem access can read the database and files. Use a trusted Windows account and protect backups.
- People with chat access may learn details from a source even when full-text browsing is disabled. Keep sensitive material in a separate private profile.
- To use Groq, add your own key in **Account settings**. With your consent, Groq receives the prompt, selected conversation history, profile details, and relevant source excerpts. Each account uses its own key and quota.

V1.0 is intended for local use on a trusted machine. Keep the server on the local computer and avoid exposing it to the public internet.

## Roadmap

These are potential improvements for future releases.

- Better retrieval when a question uses different wording from the original source.
- Clearer separation of speakers in interviews and recordings.
- Batch imports and better search for frequently occurring terms in large collections.
- Stronger local data protection and isolation for document processing.

## Documentation

[Walkthrough](docs/Walkthrough.md) · [Setup and upgrades](docs/Release.md) · [Data and backups](docs/backend.md) · [Testing and limitations](docs/Verification.md)

## License

The application code is available under the [MIT License](LICENSE). Third-party models, dependencies, and source material retain their respective licenses.
