use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

/// 元数据存储：账号、设备绑定、在线状态。
/// 当前为 std-only 手写 JSON 文件实现（rusqlite/crates.io 不可用期间的替身）；
/// 网络恢复后应替换为 SQLite（rusqlite），对外接口保持不变。
#[derive(Clone)]
struct DeviceRecord {
    device_code: String,
    account: Option<String>,
    online: bool,
}

pub struct MetadataStore {
    path: PathBuf,
    accounts: Mutex<HashMap<String, String>>,
    devices: Mutex<Vec<DeviceRecord>>,
}

fn escape(value: &str) -> String {
    value.replace('\\', "\\\\").replace('"', "\\\"")
}

impl MetadataStore {
    pub fn open(path: &Path) -> Self {
        let (accounts, devices) = if path.exists() {
            let raw = fs::read_to_string(path).unwrap_or_else(|_| String::new());
            parse_store(&raw)
        } else {
            (HashMap::new(), Vec::new())
        };
        Self {
            path: path.to_path_buf(),
            accounts: Mutex::new(accounts),
            devices: Mutex::new(devices),
        }
    }

    pub fn register_account(&self, account: &str, token: &str) {
        {
            self.accounts.lock().expect("accounts lock").insert(account.to_string(), token.to_string());
        }
        self.flush();
    }

    pub fn verify_account(&self, account: &str, token: &str) -> bool {
        self.accounts.lock().expect("accounts lock").get(account).map(|value| value == token).unwrap_or(false)
    }

    pub fn set_online(&self, device_code: &str, online: bool) {
        {
            let mut devices = self.devices.lock().expect("devices lock");
            if let Some(record) = devices.iter_mut().find(|record| record.device_code == device_code) {
                record.online = online;
            } else {
                devices.push(DeviceRecord { device_code: device_code.to_string(), account: None, online });
            }
        }
        self.flush();
    }

    pub fn is_online(&self, device_code: &str) -> bool {
        self.devices.lock().expect("devices lock").iter().any(|record| record.device_code == device_code && record.online)
    }

    fn flush(&self) {
        let accounts = self.accounts.lock().expect("accounts lock");
        let devices = self.devices.lock().expect("devices lock");
        let mut raw = String::from("{\"accounts\":{");
        for (index, (account, token)) in accounts.iter().enumerate() {
            if index > 0 { raw.push(','); }
            raw.push_str(&format!("\"{}\":\"{}\"", escape(account), escape(token)));
        }
        raw.push_str("},\"devices\":[");
        for (index, record) in devices.iter().enumerate() {
            if index > 0 { raw.push(','); }
            raw.push_str(&format!(
                "{{\"device_code\":\"{}\",\"account\":{},\"online\":{}}}",
                escape(&record.device_code),
                record.account.as_ref().map(|value| format!("\"{}\"", escape(value))).unwrap_or_else(|| "null".to_string()),
                record.online
            ));
        }
        raw.push_str("]}");
        let _ = fs::write(&self.path, raw);
    }
}

fn parse_store(raw: &str) -> (HashMap<String, String>, Vec<DeviceRecord>) {
    let mut accounts = HashMap::new();
    let mut devices = Vec::new();
    let trimmed = raw.trim();
    let inner = trimmed.strip_prefix('{').and_then(|value| value.strip_suffix('}')).unwrap_or(trimmed);
    for section in split_top_level(inner, ',') {
        let trimmed = section.trim();
        if let Some(inner) = trimmed.strip_prefix("\"accounts\":") {
            if let Some(object) = inner.trim().strip_prefix('{').and_then(|value| value.strip_suffix('}')) {
                for pair in split_top_level(object, ',') {
                    if let Some((key, value)) = pair.split_once(':') {
                        accounts.insert(unquote(key.trim()), unquote(value.trim()));
                    }
                }
            }
        }
        if let Some(inner) = trimmed.strip_prefix("\"devices\":") {
            if let Some(array) = inner.trim().strip_prefix('[').and_then(|value| value.strip_suffix(']')) {
                for entry in split_top_level(array, ',') {
                    let entry = entry.trim();
                    if !entry.starts_with('{') {
                        continue;
                    }
                    let body = &entry[1..entry.len() - 1];
                    let mut code = String::new();
                    let mut online = false;
                    for pair in split_top_level(body, ',') {
                        if let Some((key, value)) = pair.split_once(':') {
                            let key = unquote(key.trim());
                            if key == "device_code" {
                                code = unquote(value.trim());
                            } else if key == "online" {
                                online = value.trim() == "true";
                            }
                        }
                    }
                    devices.push(DeviceRecord { device_code: code, account: None, online });
                }
            }
        }
    }
    (accounts, devices)
}

fn split_top_level(input: &str, separator: char) -> Vec<&str> {
    let mut parts = Vec::new();
    let mut depth = 0;
    let mut start = 0;
    for (index, character) in input.char_indices() {
        match character {
            '{' | '[' => depth += 1,
            '}' | ']' => depth -= 1,
            c if c == separator && depth == 0 => {
                parts.push(&input[start..index]);
                start = index + 1;
            }
            _ => {}
        }
    }
    parts.push(&input[start..]);
    parts
}

fn unquote(value: &str) -> String {
    value.trim().trim_matches('"').replace("\\\"", "\"").replace("\\\\", "\\")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn store_roundtrip_persists_across_reopen() {
        let path = std::env::temp_dir().join("yuanlink-store-test.json");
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
