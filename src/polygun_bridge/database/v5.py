SQL = """
BEGIN IMMEDIATE;
CREATE TABLE screens(
 id INTEGER PRIMARY KEY,
 provider TEXT NOT NULL,account TEXT NOT NULL,mapping TEXT NOT NULL,
 message_id INTEGER NOT NULL,menu TEXT NOT NULL,shape TEXT NOT NULL,
 parent_message INTEGER,edited INTEGER,revision INTEGER NOT NULL,layout TEXT NOT NULL,
 observed TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(provider,account,message_id,revision),
 FOREIGN KEY(provider,account,mapping) REFERENCES mappings);
CREATE TABLE controls(
 screen INTEGER NOT NULL REFERENCES screens(id),
 keyboard INTEGER NOT NULL,row_no INTEGER NOT NULL,col_no INTEGER NOT NULL,
 uid TEXT NOT NULL,label TEXT,kind TEXT NOT NULL,fingerprint TEXT,
 classification TEXT NOT NULL,change_kind TEXT NOT NULL CHECK(change_kind IN ('added','modified','removed','unchanged')),response_screen INTEGER REFERENCES screens(id),
 PRIMARY KEY(screen,keyboard,row_no,col_no));
CREATE INDEX control_uid ON controls(uid);
INSERT INTO schema_migrations(version) VALUES(5);
COMMIT;
"""


def retire_unkeyed(db):
    """Keep the original v5 schema and links, discard pre-HMAC identifiers."""
    db.execute("PRAGMA secure_delete=ON")
    db.execute("""
        UPDATE controls SET uid='retired:'||hex(randomblob(16)), fingerprint=NULL, label=NULL
        WHERE uid NOT GLOB 'h1:*' AND uid NOT GLOB 'retired:*'
    """)
    db.execute("""
        UPDATE screens SET layout='retired'
        WHERE layout NOT GLOB 'h1:*' AND layout!='retired'
    """)
