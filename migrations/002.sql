ALTER TABLE sources ADD COLUMN fingerprint BLOB;
CREATE UNIQUE INDEX source_fingerprint ON sources(profile, fingerprint) WHERE fingerprint IS NOT NULL;
CREATE INDEX session_expiry ON sessions(expires);
CREATE INDEX profile_expiry ON profiles(deleted) WHERE deleted IS NOT NULL;
CREATE INDEX account_expiry ON users(deleted) WHERE deleted IS NOT NULL;
CREATE INDEX permission_user ON permissions(email);
CREATE INDEX chat_profile ON chats(profile);
CREATE INDEX profile_owner ON profiles(owner);
PRAGMA user_version=2;
