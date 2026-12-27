CREATE TABLE IF NOT EXISTS project_memory (
 tenant TEXT NOT NULL,
 principal TEXT NOT NULL,
 slot TEXT NOT NULL,
 revision TEXT NOT NULL,
 modified INTEGER NOT NULL,
 payload TEXT NOT NULL CHECK(length(CAST(payload AS BLOB)) <= 16384 AND json_valid(payload)),
 PRIMARY KEY(tenant,principal,slot)
) WITHOUT ROWID;