SQL = """
BEGIN IMMEDIATE;
CREATE TABLE provider_accounts(
 provider TEXT NOT NULL, account TEXT NOT NULL, paused INTEGER NOT NULL DEFAULT 0 CHECK(paused IN (0,1)),
 PRIMARY KEY(provider,account));
CREATE TABLE mappings(
 provider TEXT NOT NULL,account TEXT NOT NULL,version TEXT NOT NULL,
 manifest TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(provider,account,version),FOREIGN KEY(provider,account) REFERENCES provider_accounts);
CREATE TABLE snapshots(
 uid TEXT NOT NULL,provider TEXT NOT NULL,account TEXT NOT NULL,kind TEXT NOT NULL,original_id TEXT NOT NULL,
 revision TEXT NOT NULL,mapping TEXT NOT NULL,original TEXT NOT NULL,normalized TEXT NOT NULL,
 PRIMARY KEY(uid,revision,mapping),FOREIGN KEY(provider,account,mapping) REFERENCES mappings);
CREATE TABLE consultations(
 id INTEGER PRIMARY KEY,provider TEXT NOT NULL,account TEXT NOT NULL,action TEXT NOT NULL,
 request_id INTEGER REFERENCES requests(id),state TEXT NOT NULL CHECK(state IN ('pending','unknown','received','suspended')),
 updated_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(provider,account,request_id),
 FOREIGN KEY(provider,account) REFERENCES provider_accounts);
CREATE TRIGGER pause_audit AFTER UPDATE OF paused ON provider_accounts WHEN old.paused<>new.paused
BEGIN
 INSERT INTO settings_history(key,old_value,new_value) VALUES('pause/'||new.provider||'/'||new.account,old.paused,new.paused);
END;
INSERT INTO schema_migrations(version) VALUES(3);
COMMIT;
"""
