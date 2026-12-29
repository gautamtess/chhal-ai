CREATE TABLE IF NOT EXISTS ingestion (
    profile INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
    job TEXT NOT NULL,
    started INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('processing','indexed','failed','interrupted'))
);
PRAGMA user_version=3;
