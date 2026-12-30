# Chhal AI V1.0 for Windows

This edition is for local internal testing on a trusted Windows account. Keep the prototype installation and make a private backup before testing an upgrade. Use a different folder and a separate data directory for a trial. Do not point an older binary at a migrated database.

## Clean setup

Extract the ZIP to a writable private folder. Install x64 Python 3.11 or later with pip and Node.js 22.9 or later with npm. On Windows with curl and an internet connection, double-click Setup.cmd. Wait for model verification and the ready message. Double-click Start-Chhal.cmd. Open http://127.0.0.1:8765/ and register a test account. No preset password or hosted service is required. Keep the console open. Stop with Ctrl+C after requests finish. Restart with the same launcher to reopen history.

First start applies migrations and loads four sample profiles. Local photos, original recordings and personal data are excluded. Bundled SVGs provide fallback artwork. See [configuration and recovery](backend.md). CHHAL_DATA sets private storage, CHHAL_PORT the loopback port and CHHAL_MODEL an alternate local model path. The benchmark applies only to the tested model. Groq use requires the current user’s own key, consent and profile authorization.

## Upgrade

Stop Chhal. Back up the entire data folder, including uploads, to private storage. Launch the new code with the existing data folder only after trial verification. Schema 2 indexes expiry and permissions and fingerprints new files per profile. Schema 3 adds owner-only upload status. Schema 4 adds a durable queue and builds the search index once for existing sources. Allow extra time and disk space on first launch. An incomplete legacy upload must be resubmitted. Startup rechecks custom readiness and enforces overdue retention. Old originals are retained without fingerprint backfill. To roll back, stop the application and restore both previous code and matching backup. Protect old backups and delete them when no longer required.

## Release notes and open work

V1 adds recovery from maintenance failures, source duplicate checks, readiness and grounding checks, chat pagination and ingestion progress. Once indexing starts, reopen Knowledge to check progress. Reselect the same file to resume a partial transfer within seven days. Completed transfers awaiting processing survive a restart. Interrupted processing restarts from the beginning. The browser loads earlier messages on demand. No GPU is used for local text generation. See the [verification report and limitations](Verification.md) and [walkthrough](Walkthrough.md). Engineering tools, automated tests and benchmark fixtures run from the full source checkout. This package contains the application and operator guides only.
