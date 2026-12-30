# Local service and data guide

Run `python server.py` from the project after following the model setup steps in the README. The HTTP server binds only to 127.0.0.1. The default URL is http://127.0.0.1:8765/. A running instance owns its port. To test a clean setup, set both environment variables to new values before starting a second server in another PowerShell session.

```powershell
$env:CHHAL_DATA = Join-Path $env:LOCALAPPDATA 'ChhalAI-Review'
$env:CHHAL_PORT = '8876'
python server.py
```

Never place the data directory under public/. For a local backup, stop the server and copy the entire data directory to private storage. Protect the backup using the same access restrictions as the original. Restoring an old backup can restore deleted material and old sessions. Do not distribute the database or backups.

## Data lifecycle

The default database lives at `data/chhal.sqlite3`. Startup applies outstanding migrations through schema 4 in order. At each startup it synchronizes built-in profiles from `personalities/<name>/`. Each fixture name is reserved by a system-owned record. The service retires the original system-owned Curie, Lincoln and Twain profiles when the full replacement roster is present. Their chat transcripts remain readable. It retains user-owned profiles and updates modified built-ins in place, preserving chat IDs. Unchanged built-ins keep their source IDs and revisions.

- User addresses are case-folded. Email verification and password reset are deferred. Use test accounts with separate passwords. Session cookies are HTTP-only, SameSite Strict, scoped to /api/ and expire after seven days. Server records contain token digests, and passwords use salted scrypt with N=32768, r=8, p=3.
- A transaction serializes writes, validates ownership and checks access. Explicit grants survive visibility changes. Only private-visible profiles accept requests. Switching out of that mode clears pending requests. A hidden handle can make an availability check return unavailable without exposing the profile.
- Each chat belongs to its participant and one profile. A profile owner cannot inspect other people's transcripts. Changes to chat or profile versions invalidate in-flight replies. The server releases SQLite before running document extraction and model calls, then rechecks the session and access before saving.
- Schema 4 stores one active job per profile. The owner can inspect progress, resume or cancel. The browser calls `startUpload`, sends sequential binary blocks to `uploadChunk` and queues processing with `finishUpload`. The server verifies offsets, lengths and SHA-256 hashes. The browser verifies the saved prefix through `resumeUpload`. Partial files in `data/staging/` expire after seven days of inactivity. A local worker processes jobs one at a time. On restart it requeues interrupted work. Successful publication updates the source, original file reference, search index and profile revision in one transaction. Terminal states clear job inputs.
- A source stores its label, provenance, permission assertion, extracted text, chunks and timestamp. The service retains new document uploads under `data/uploads/<profile-id>/`. Back up the entire data folder with the server stopped. The full text sharing flag controls direct source reading for people with chat access. Responses and citations may still reveal excerpts and source labels. Make separate profiles for audiences requiring different information boundaries.
- Adding or replacing a source requires a permission assertion. The application cannot establish the truth of a user's licensing declaration. Updates replace the source and its chunks atomically. Readiness is recalculated on every source change. Deleted text is excluded from new retrieval. Previously delivered messages and citations remain in the participant's history.
- Chat deletion is immediate. Profile and account deletion each start an independent 30-day clock. Account deletion requires the password and no active profiles and invalidates every session. Restore the account first, then any eligible profiles. Profile grants remain attached during retention. Recovery cannot reset an earlier profile deadline.
- Cleanup runs at startup, during API transactions and roughly every five minutes while idle. Expired profiles lose their material, chunks, permissions and profile data. Participant chats remain readable with a snapshot of the display name and a null profile link. Expired accounts lose their own chats and permissions. Prior recipients' transcripts are retained. SQLite secure_delete is enabled, but filesystem backups and storage-device remnants are outside application control.

## Local security boundaries

The local service is for trusted internal testing. It assumes a private Windows account. SQLite and source text are unencrypted on disk, HTTP is loopback-only, and another process with filesystem access can read the data. Do not expose this server through a public tunnel or deploy it as a network service. Logging excludes request bodies, paths and headers. Review rate limits, audit logs, parser isolation, storage protection, identity verification, TLS and session handling before any hosted deployment.

The JSON request limit is 16 MiB, including encoded file data. The legacy synchronous JSON addSource endpoint retains a 10 MiB file cap. Browser uploads use 4 MiB binary chunks and [per-format limits](KNOWLEDGE.md). The source viewer requests up to 32,768 characters per page. Profile pictures can be up to 2 MiB. Profile pictures accept PNG, JPEG and WebP data URLs, with header checks only. Retrieval is synchronous. The browser requests chat summaries and loads recent turns for the selected thread. Use Show earlier messages to page back. Legacy API calls without an active chat selector still return full history.

## Verification

```powershell
python -m unittest discover -s tests -p test_server.py -v
```

These tests use real loopback HTTP, a temporary SQLite file and a dynamically selected port. A spy isolates inference in deterministic server tests so revocation, login expiry and generation failures can be triggered during a request. They do not measure model accuracy. The separate quality evaluation covers real inference.

## Account-specific Groq keys

The signed-in participant owns the credential used for inference. The API accepts a key for validation and storage through saveGroqKey. It returns only a readiness flag. The test and remove actions apply to the authenticated account. Removal or account deletion clears the saved credential. Recovery does not restore it. In-flight calls can complete. Groq rate limits never trigger provider or key substitution.

The Windows application uses [user-scoped DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) with the account email as additional entropy. SQLite stores the protected bytes. Application accounts are isolated by the server. People with access to the same Windows login and database may be able to decrypt those bytes outside the application. Use separate Windows logins for untrusted users and protect backups. Moving the database to another Windows account can require re-entering a key. The command-line comparison utilities authenticate against the local account before using its saved key.
