"""One original read, then an explicit chain of retries for the same signal."""

SQL = """
BEGIN IMMEDIATE;
ALTER TABLE consultations RENAME TO consultations_v3;
CREATE TABLE consultations(
 id INTEGER PRIMARY KEY,provider TEXT NOT NULL,account TEXT NOT NULL,action TEXT NOT NULL,
 request_id INTEGER REFERENCES requests(id),state TEXT NOT NULL CHECK(state IN ('pending','unknown','received','suspended','correlated')),
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
 retry_of INTEGER UNIQUE REFERENCES consultations(id),
 CHECK(retry_of IS NULL OR (request_id IS NOT NULL AND action='/markets')),
 FOREIGN KEY(provider,account) REFERENCES provider_accounts);
INSERT INTO consultations(id,provider,account,action,request_id,state,updated_at)
 SELECT * FROM consultations_v3;
DROP TABLE consultations_v3;
CREATE UNIQUE INDEX initial_read ON consultations(provider,account,request_id)
 WHERE retry_of IS NULL;
CREATE UNIQUE INDEX pending_read ON consultations(provider,account,request_id)
 WHERE state='pending';
CREATE TRIGGER validate_retry BEFORE INSERT ON consultations WHEN NEW.retry_of IS NOT NULL
BEGIN
 SELECT RAISE(ABORT,'invalid retry') WHERE NOT EXISTS (
   SELECT 1 FROM consultations WHERE id=NEW.retry_of AND provider=NEW.provider
   AND account=NEW.account AND request_id=NEW.request_id AND action=NEW.action
   AND state IN ('suspended','unknown'));
END;
INSERT INTO schema_migrations(version) VALUES(4);
COMMIT;
"""
