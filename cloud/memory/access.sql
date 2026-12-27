CREATE TABLE IF NOT EXISTS memory_membership (
 tenant TEXT NOT NULL, principal TEXT NOT NULL, generation TEXT NOT NULL,
 enabled INTEGER NOT NULL CHECK(enabled IN (0,1)), valid_until INTEGER NOT NULL,
 PRIMARY KEY (tenant,principal)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS memory_access (
 digest TEXT PRIMARY KEY, tenant TEXT NOT NULL, principal TEXT NOT NULL,
 generation TEXT NOT NULL, client_id TEXT NOT NULL, audience TEXT NOT NULL,
 can_read INTEGER NOT NULL CHECK(can_read IN (0,1)),
 can_write INTEGER NOT NULL CHECK(can_write IN (0,1)),
 can_delete INTEGER NOT NULL CHECK(can_delete IN (0,1)),
 issued INTEGER NOT NULL, expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0,
 CHECK(expires>issued AND expires-issued<=3600000),
 FOREIGN KEY (tenant,principal) REFERENCES memory_membership(tenant,principal) ON DELETE CASCADE
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS memory_confirmation (
 grant_digest TEXT NOT NULL REFERENCES memory_access(digest) ON DELETE CASCADE,
 operation_digest TEXT NOT NULL,
 approved_at INTEGER NOT NULL,
 deadline INTEGER NOT NULL,
 PRIMARY KEY(grant_digest,operation_digest),
 CHECK(deadline > approved_at AND deadline-approved_at <= 300000)
) WITHOUT ROWID;