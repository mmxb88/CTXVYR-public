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

CREATE TABLE IF NOT EXISTS memory_identity (
 issuer TEXT NOT NULL, subject TEXT NOT NULL, tenant TEXT NOT NULL, principal TEXT NOT NULL, generation TEXT NOT NULL,
 PRIMARY KEY(issuer,subject), UNIQUE(issuer,tenant,principal),
 FOREIGN KEY(tenant,principal) REFERENCES memory_membership(tenant,principal) ON DELETE CASCADE
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS memory_read_request (
 issuer TEXT NOT NULL, subject TEXT NOT NULL, client_id TEXT NOT NULL, session_id TEXT NOT NULL, window_id TEXT NOT NULL,
 tenant TEXT NOT NULL, principal TEXT NOT NULL, generation TEXT NOT NULL, challenge TEXT NOT NULL,
 opened INTEGER NOT NULL, deadline INTEGER NOT NULL, expires INTEGER NOT NULL,
 decision INTEGER CHECK(decision IN (0,1)), decided INTEGER,
 PRIMARY KEY(issuer,subject,client_id,session_id,window_id),
 FOREIGN KEY(issuer,subject) REFERENCES memory_identity(issuer,subject) ON DELETE CASCADE,
 CHECK(deadline>opened AND deadline<=opened+300000 AND expires>=deadline AND expires<=opened+3600000)
) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS memory_read_choice AFTER UPDATE OF decision ON memory_read_request
WHEN OLD.decision IS NULL AND NEW.decision IS NOT NULL AND NEW.decided>=NEW.opened AND NEW.decided<NEW.deadline
BEGIN
 UPDATE memory_oauth_read SET revoked=1 WHERE issuer=NEW.issuer AND subject=NEW.subject AND client_id=NEW.client_id
 AND session_id=NEW.session_id AND window_id=NEW.window_id;
 INSERT INTO memory_oauth_read(issuer,audience,client_id,subject,session_id,window_id,tenant,principal,generation,consent_id,granted,expires,revoked)
 SELECT NEW.issuer,NEW.issuer||'/mcp/',NEW.client_id,NEW.subject,NEW.session_id,NEW.window_id,NEW.tenant,NEW.principal,NEW.generation,NEW.challenge,NEW.decided,NEW.expires,0
 WHERE NEW.decision=1
 ON CONFLICT(issuer,audience,client_id,subject,session_id,window_id) DO UPDATE SET
 tenant=excluded.tenant,principal=excluded.principal,generation=excluded.generation,consent_id=excluded.consent_id,
 granted=excluded.granted,expires=excluded.expires,revoked=0;
END;
CREATE TRIGGER IF NOT EXISTS memory_identity_immutable BEFORE UPDATE ON memory_identity
BEGIN SELECT RAISE(ABORT,'Replace the mapping after revocation'); END;
CREATE TRIGGER IF NOT EXISTS memory_identity_revoke AFTER DELETE ON memory_identity
BEGIN UPDATE memory_oauth_read SET revoked=1 WHERE issuer=OLD.issuer AND subject=OLD.subject; END;

CREATE TABLE IF NOT EXISTS memory_logout (
 issuer TEXT NOT NULL, subject TEXT NOT NULL, session_id TEXT NOT NULL, ended INTEGER NOT NULL,
 PRIMARY KEY(issuer,subject,session_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS memory_enrollment (
 issuer TEXT NOT NULL, subject TEXT NOT NULL, client_id TEXT NOT NULL, session_id TEXT NOT NULL, window_id TEXT NOT NULL,
 challenge TEXT NOT NULL, workspace TEXT NOT NULL, opened INTEGER NOT NULL, deadline INTEGER NOT NULL,
 expires INTEGER NOT NULL, entitled_until INTEGER NOT NULL, decision INTEGER CHECK(decision IN (0,1)), decided INTEGER,
 PRIMARY KEY(issuer,subject,client_id,session_id,window_id),
 CHECK(opened<deadline AND deadline<=opened+300000 AND deadline<=expires AND expires<=opened+3600000 AND expires<=entitled_until)
) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS memory_logout_close AFTER INSERT ON memory_logout
BEGIN
 UPDATE memory_oauth_read SET revoked=1 WHERE issuer=NEW.issuer AND subject=NEW.subject AND session_id=NEW.session_id;
 DELETE FROM memory_read_request WHERE issuer=NEW.issuer AND subject=NEW.subject AND session_id=NEW.session_id;
 DELETE FROM memory_enrollment WHERE issuer=NEW.issuer AND subject=NEW.subject AND session_id=NEW.session_id;
END;
CREATE TRIGGER IF NOT EXISTS memory_enrollment_activate AFTER UPDATE OF decision ON memory_enrollment
WHEN OLD.decision IS NULL AND NEW.decision=1 AND NEW.decided>=NEW.opened AND NEW.decided<NEW.deadline
BEGIN
 INSERT INTO memory_membership VALUES(NEW.workspace,NEW.workspace,NEW.challenge,1,NEW.entitled_until);
 INSERT INTO memory_identity VALUES(NEW.issuer,NEW.subject,NEW.workspace,NEW.workspace,NEW.challenge);
 INSERT INTO memory_oauth_read VALUES(NEW.issuer,NEW.issuer||'/mcp/',NEW.client_id,NEW.subject,NEW.session_id,NEW.window_id,
 NEW.workspace,NEW.workspace,NEW.challenge,NEW.challenge,NEW.decided,NEW.expires,0);
 DELETE FROM memory_enrollment WHERE issuer=NEW.issuer AND subject=NEW.subject AND challenge<>NEW.challenge;
END;