use std::fs;
use std::path::Path;
use std::sync::Mutex;

use rusqlite::{params, Connection};

/// 元数据存储：账号、设备绑定、在线状态。
/// 自建与官方共用同一 schema（见 shared/protocol 的 official_schema_sql）。
pub struct MetadataStore {
    conn: Mutex<Connection>,
}

impl MetadataStore {
    pub fn open(path: &Path) -> Self {
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        let conn = Connection::open(path).expect("open metadata database");
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS accounts (
                identifier TEXT PRIMARY KEY,
                token TEXT NOT NULL,
                verified INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS devices (
                device_code TEXT PRIMARY KEY,
                account TEXT,
                online INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS devices_online_idx ON devices (online);",
        )
        .expect("create metadata schema");
        Self { conn: Mutex::new(conn) }
    }

    pub fn register_account(&self, account: &str, token: &str) {
        self.conn
            .lock()
            .expect("store lock")
            .execute(
                "INSERT OR REPLACE INTO accounts (identifier, token, verified) VALUES (?1, ?2, 1)",
                params![account, token],
            )
            .expect("register account");
    }

    pub fn verify_account(&self, account: &str, token: &str) -> bool {
        self.conn
            .lock()
            .expect("store lock")
            .query_row(
                "SELECT token FROM accounts WHERE identifier = ?1",
                params![account],
                |row| row.get::<_, String>(0),
            )
            .map(|stored| stored == token)
            .unwrap_or(false)
    }

    pub fn set_online(&self, device_code: &str, online: bool) {
        self.conn
            .lock()
            .expect("store lock")
            .execute(
                "INSERT INTO devices (device_code, account, online) VALUES (?1, NULL, ?2)
                 ON CONFLICT(device_code) DO UPDATE SET online = ?2",
                params![device_code, online as i64],
            )
            .expect("set online");
    }

    pub fn is_online(&self, device_code: &str) -> bool {
        self.conn
            .lock()
            .expect("store lock")
            .query_row(
                "SELECT online FROM devices WHERE device_code = ?1",
                params![device_code],
                |row| row.get::<_, i64>(0),
            )
            .map(|online| online != 0)
            .unwrap_or(false)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn store_roundtrip_persists_across_reopen() {
        let path = std::env::temp_dir().join("yuanlink-store-test.db");
        let _ = fs::remove_file(&path);
        {
            let store = MetadataStore::open(&path);
            store.register_account("user@example.com", "token-1");
            store.set_online("ABCD EFGH JKLM", true);
        }
        let reopened = MetadataStore::open(&path);
        assert!(reopened.verify_account("user@example.com", "token-1"));
        assert!(reopened.is_online("ABCD EFGH JKLM"));
    }
}
