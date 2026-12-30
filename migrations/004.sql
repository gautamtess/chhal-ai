ALTER TABLE ingestion RENAME TO previous_ingestion;
CREATE TABLE ingestion (
    profile INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
    job TEXT NOT NULL UNIQUE,
    started INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('uploading','queued','processing','indexed','failed','interrupted')),
    touched INTEGER NOT NULL DEFAULT 0,
    offset INTEGER NOT NULL DEFAULT 0,
    size INTEGER NOT NULL DEFAULT 0,
    fileName TEXT NOT NULL DEFAULT '',
    lastModified INTEGER NOT NULL DEFAULT 0,
    done INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    hashes TEXT NOT NULL DEFAULT '[]',
    metadata TEXT
);
INSERT INTO ingestion(profile,job,started,status) SELECT profile,job,started,status FROM previous_ingestion;
DROP TABLE previous_ingestion;
CREATE INDEX ingestion_pending ON ingestion(status,touched);
PRAGMA user_version=4;
