-- V1 local prototype. Apply before accepting the first request.
CREATE TABLE IF NOT EXISTS users (
    email TEXT PRIMARY KEY,
    digest TEXT NOT NULL,
    deleted INTEGER
);
CREATE TABLE IF NOT EXISTS sessions (
    token BLOB PRIMARY KEY,
    email TEXT NOT NULL REFERENCES users ON DELETE CASCADE,
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner TEXT REFERENCES users ON DELETE CASCADE,
    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
    display TEXT NOT NULL,
    description TEXT NOT NULL,
    style TEXT NOT NULL,
    picture TEXT NOT NULL,
    visibility TEXT NOT NULL CHECK(visibility IN ('public','visible','hidden')),
    share INTEGER NOT NULL DEFAULT 0,
    questions TEXT NOT NULL DEFAULT '[]',
    created INTEGER NOT NULL,
    updated INTEGER NOT NULL,
    deleted INTEGER,
    revision INTEGER NOT NULL DEFAULT 0,
    ready INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile INTEGER NOT NULL REFERENCES profiles ON DELETE CASCADE,
    name TEXT NOT NULL,
    provenance TEXT NOT NULL,
    permission INTEGER NOT NULL CHECK(permission=1),
    body TEXT NOT NULL,
    chunks TEXT NOT NULL,
    added INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS by_profile ON sources(profile);
CREATE TABLE IF NOT EXISTS permissions (
    profile INTEGER NOT NULL REFERENCES profiles ON DELETE CASCADE,
    email TEXT NOT NULL REFERENCES users ON DELETE CASCADE,
    approved INTEGER NOT NULL CHECK(approved IN (0,1)),
    PRIMARY KEY(profile,email)
);
-- Retain each participant's transcript independently of the profile lifecycle.
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant TEXT NOT NULL REFERENCES users ON DELETE CASCADE,
    profile INTEGER REFERENCES profiles ON DELETE SET NULL,
    name TEXT NOT NULL,
    messages TEXT NOT NULL DEFAULT '[]',
    revision INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS by_participant ON chats(participant);
PRAGMA user_version=1;
