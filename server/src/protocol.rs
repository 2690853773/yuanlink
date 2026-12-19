use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MessageKind {
    RegisterDevice,
    QueryDevice,
    DeviceStatus,
    Offer,
    Answer,
    Error,
    DesktopRequest,
    DesktopFrame,
    DesktopInput,
    FileBegin,
    FileChunk,
    FileEnd,
    FileAck,
    DirBegin,
    DirAck,
    ClipboardBegin,
    ClipboardAck,
    ConnectProbe,
    ConnectProbeResult,
    AccountRegister,
    AccountVerify,
    AccountResult,
}

impl MessageKind {
    fn as_str(self) -> &'static str {
        match self {
            MessageKind::RegisterDevice => "register_device",
            MessageKind::QueryDevice => "query_device",
            MessageKind::DeviceStatus => "device_status",
            MessageKind::Offer => "offer",
            MessageKind::Answer => "answer",
            MessageKind::Error => "error",
            MessageKind::DesktopRequest => "desktop_request",
            MessageKind::DesktopFrame => "desktop_frame",
            MessageKind::DesktopInput => "desktop_input",
            MessageKind::FileBegin => "file_begin",
            MessageKind::FileChunk => "file_chunk",
            MessageKind::FileEnd => "file_end",
            MessageKind::FileAck => "file_ack",
            MessageKind::DirBegin => "dir_begin",
            MessageKind::DirAck => "dir_ack",
            MessageKind::ClipboardBegin => "clipboard_begin",
            MessageKind::ClipboardAck => "clipboard_ack",
            MessageKind::ConnectProbe => "connect_probe",
            MessageKind::ConnectProbeResult => "connect_probe_result",
            MessageKind::AccountRegister => "account_register",
            MessageKind::AccountVerify => "account_verify",
            MessageKind::AccountResult => "account_result",
        }
    }

    fn from_str(value: &str) -> Self {
        match value {
            "register_device" => MessageKind::RegisterDevice,
            "query_device" => MessageKind::QueryDevice,
            "device_status" => MessageKind::DeviceStatus,
            "offer" => MessageKind::Offer,
            "answer" => MessageKind::Answer,
            "desktop_request" => MessageKind::DesktopRequest,
            "desktop_frame" => MessageKind::DesktopFrame,
            "desktop_input" => MessageKind::DesktopInput,
            "file_begin" => MessageKind::FileBegin,
            "file_chunk" => MessageKind::FileChunk,
            "file_end" => MessageKind::FileEnd,
            "file_ack" => MessageKind::FileAck,
            "dir_begin" => MessageKind::DirBegin,
            "dir_ack" => MessageKind::DirAck,
            "clipboard_begin" => MessageKind::ClipboardBegin,
            "clipboard_ack" => MessageKind::ClipboardAck,
            "connect_probe" => MessageKind::ConnectProbe,
            "connect_probe_result" => MessageKind::ConnectProbeResult,
            "account_register" => MessageKind::AccountRegister,
            "account_verify" => MessageKind::AccountVerify,
            "account_result" => MessageKind::AccountResult,
            _ => MessageKind::Error,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeviceStatus {
    Online,
    Offline,
}

impl DeviceStatus {
    fn as_str(self) -> &'static str {
        match self {
            DeviceStatus::Online => "online",
            DeviceStatus::Offline => "offline",
        }
    }

    fn from_str(value: &str) -> Self {
        if value == "online" {
            DeviceStatus::Online
        } else {
            DeviceStatus::Offline
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Message {
    pub kind: MessageKind,
    pub device_code: String,
    pub status: Option<DeviceStatus>,
    pub sdp: String,
}

impl Message {
    #[allow(dead_code)]
    pub fn register(device_code: &str) -> Self {
        Self::new(MessageKind::RegisterDevice, device_code, None, "")
    }

    #[allow(dead_code)]
    pub fn query(device_code: &str) -> Self {
        Self::new(MessageKind::QueryDevice, device_code, None, "")
    }

    pub fn status(device_code: &str, status: DeviceStatus) -> Self {
        Self::new(MessageKind::DeviceStatus, device_code, Some(status), "")
    }

    pub fn answer(device_code: &str, sdp: &str) -> Self {
        Self::new(MessageKind::Answer, device_code, None, sdp)
    }

    pub fn account_result(result: &str) -> Self {
        Self::new(MessageKind::AccountResult, "", None, result)
    }

    pub fn error(device_code: &str) -> Self {
        Self::new(MessageKind::Error, device_code, None, "")
    }

    fn new(kind: MessageKind, device_code: &str, status: Option<DeviceStatus>, sdp: &str) -> Self {
        Self {
            kind,
            device_code: device_code.to_string(),
            status,
            sdp: sdp.to_string(),
        }
    }
}

fn escape(value: &str) -> String {
    let mut escaped = String::new();
    for character in value.chars() {
        match character {
            '"' => escaped.push_str("\\\""),
            '\\' => escaped.push_str("\\\\"),
            '\n' => escaped.push_str("\\n"),
            '\r' => escaped.push_str("\\r"),
            '\t' => escaped.push_str("\\t"),
            other => escaped.push(other),
        }
    }
    escaped
}

pub fn encode(message: &Message) -> String {
    let status = message
        .status
        .map(|status| format!("\"{}\"", status.as_str()))
        .unwrap_or_else(|| "null".to_string());
    format!(
        "{{\"kind\":\"{}\",\"device_code\":\"{}\",\"status\":{},\"sdp\":\"{}\"}}",
        message.kind.as_str(),
        escape(&message.device_code),
        status,
        escape(&message.sdp)
    )
}

fn parse_string(input: &[u8], position: &mut usize) -> Result<String, ()> {
    if input.get(*position) != Some(&b'"') {
        return Err(());
    }
    *position += 1;
    let mut value = String::new();
    while *position < input.len() {
        match input[*position] {
            b'"' => {
                *position += 1;
                return Ok(value);
            }
            b'\\' => {
                *position += 1;
                let escaped = *input.get(*position).ok_or(())?;
                match escaped {
                    b'n' => value.push('\n'),
                    b'r' => value.push('\r'),
                    b't' => value.push('\t'),
                    other => value.push(other as char),
                }
                *position += 1;
            }
            other => {
                value.push(other as char);
                *position += 1;
            }
        }
    }
    Err(())
}

pub fn decode(raw: &str) -> Result<Message, ()> {
    let input = raw.as_bytes();
    let mut position = 0;
    let mut fields: HashMap<String, Option<String>> = HashMap::new();
    while position < input.len() {
        if input[position] == b'"' {
            let key = parse_string(input, &mut position)?;
            while position < input.len() && input[position] != b':' {
                position += 1;
            }
            if position >= input.len() {
                return Err(());
            }
            position += 1;
            while position < input.len() && input[position].is_ascii_whitespace() {
                position += 1;
            }
            let value = if input.get(position) == Some(&b'"') {
                Some(parse_string(input, &mut position)?)
            } else {
                while position < input.len() && input[position] != b',' && input[position] != b'}' {
                    position += 1;
                }
                None
            };
            fields.insert(key, value);
        }
        position += 1;
    }

    let kind = fields
        .get("kind")
        .and_then(|value| value.as_deref())
        .ok_or(())?;
    let device_code = fields
        .get("device_code")
        .and_then(|value| value.as_deref())
        .unwrap_or("")
        .to_string();
    let sdp = fields
        .get("sdp")
        .and_then(|value| value.as_deref())
        .unwrap_or("")
        .to_string();
    let status = fields
        .get("status")
        .and_then(|value| value.as_deref())
        .map(DeviceStatus::from_str);

    Ok(Message {
        kind: MessageKind::from_str(kind),
        device_code,
        status,
        sdp,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn encode_decode_roundtrip() {
        let message = Message::answer("ABCD EFGH JKLM", "answer:offer\"1");
        let decoded = decode(&encode(&message)).expect("valid message");
        assert_eq!(decoded, message);
    }
}
