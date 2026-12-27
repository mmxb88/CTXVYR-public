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
CREATE TABLE IF NOT EXISTS memory_review (
 grant_digest TEXT NOT NULL REFERENCES memory_access(digest) ON DELETE CASCADE,
 operation_digest TEXT NOT NULL,
 challenge TEXT NOT NULL,
 started INTEGER NOT NULL,
 deadline INTEGER NOT NULL,
 decision INTEGER CHECK(decision IN (0,1)),
 decided_at INTEGER,
 PRIMARY KEY(grant_digest,operation_digest),
 CHECK(deadline>started AND deadline-started<=300000)
) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS memory_review_reset_insert AFTER INSERT ON memory_review
BEGIN
 DELETE FROM memory_confirmation WHERE grant_digest=NEW.grant_digest AND operation_digest=NEW.operation_digest;
END;
CREATE TRIGGER IF NOT EXISTS memory_review_reset_update AFTER UPDATE OF challenge ON memory_review
BEGIN
 DELETE FROM memory_confirmation WHERE grant_digest=NEW.grant_digest AND operation_digest=NEW.operation_digest;
END;
CREATE TRIGGER IF NOT EXISTS memory_review_decide AFTER UPDATE OF decision ON memory_review
WHEN OLD.decision IS NULL AND NEW.decision=1 AND NEW.decided_at>=NEW.started AND NEW.decided_at<NEW.deadline
BEGIN
 INSERT INTO memory_confirmation(grant_digest,operation_digest,approved_at,deadline)
 VALUES(NEW.grant_digest,NEW.operation_digest,NEW.decided_at,NEW.deadline);
END;

CREATE TABLE IF NOT EXISTS memory_oauth_read (
 issuer TEXT NOT NULL, audience TEXT NOT NULL, client_id TEXT NOT NULL,
 subject TEXT NOT NULL, session_id TEXT NOT NULL, window_id TEXT NOT NULL,
 tenant TEXT NOT NULL, principal TEXT NOT NULL, generation TEXT NOT NULL,
 consent_id TEXT NOT NULL UNIQUE, granted INTEGER NOT NULL, expires INTEGER NOT NULL,
 revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)),
 PRIMARY KEY(issuer,audience,client_id,subject,session_id,window_id),
 FOREIGN KEY(tenant,principal) REFERENCES memory_membership(tenant,principal) ON DELETE CASCADE,
 CHECK(expires>granted AND expires-granted<=3600000)
) WITHOUT ROWID;
