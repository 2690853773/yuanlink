use std::collections::HashMap;
use std::sync::Mutex;

use crate::protocol::{decode, encode, DeviceStatus, Message, MessageKind};

type Answerer = Box<dyn Fn(&str) -> String + Send>;

pub struct SignalingEngine {
    status: Mutex<HashMap<String, DeviceStatus>>,
    answerers: Mutex<HashMap<String, Answerer>>,
}

impl Default for SignalingEngine {
    fn default() -> Self {
        Self::new()
    }
}

impl SignalingEngine {
    pub fn new() -> Self {
        Self {
            status: Mutex::new(HashMap::new()),
            answerers: Mutex::new(HashMap::new()),
        }
    }

    pub fn register_answerer(&self, device_code: &str, answerer: Answerer) {
        self.answerers
            .lock()
            .expect("answerers lock")
            .insert(device_code.to_string(), answerer);
    }

    pub fn handle_raw(&self, raw: &str) -> String {
        match decode(raw) {
            Ok(message) => encode(&self.handle(&message)),
            Err(_) => encode(&Message::error("")),
        }
    }

    pub fn handle(&self, message: &Message) -> Message {
        match message.kind {
            MessageKind::RegisterDevice => {
                self.status
                    .lock()
                    .expect("status lock")
                    .insert(message.device_code.clone(), DeviceStatus::Online);
                Message::status(&message.device_code, DeviceStatus::Online)
            }
            MessageKind::QueryDevice => {
                let status = self
                    .status
                    .lock()
                    .expect("status lock")
                    .get(&message.device_code)
                    .copied()
                    .unwrap_or(DeviceStatus::Offline);
                Message::status(&message.device_code, status)
            }
            MessageKind::Offer => {
                let answerer = self
                    .answerers
                    .lock()
                    .expect("answerers lock")
                    .get(&message.device_code)
                    .map(|answerer| answerer(&message.sdp));
                match answerer {
                    Some(sdp) => Message::answer(&message.device_code, &sdp),
                    None => Message::error(&message.device_code),
                }
            }
            _ => Message::error(&message.device_code),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn registration_query_offer_and_error_contract() {
        let engine = SignalingEngine::new();
        let code = "ABCD EFGH JKLM";
        engine.register_answerer(code, Box::new(|offer| format!("answer:{offer}")));

        let registered = engine.handle(&Message::register(code));
        assert_eq!(registered.kind, MessageKind::DeviceStatus);
        assert_eq!(registered.status, Some(DeviceStatus::Online));

        let queried = engine.handle(&Message::query(code));
        assert_eq!(queried.status, Some(DeviceStatus::Online));
        let missing = engine.handle(&Message::query("ZZZZ ZZZZ ZZZZ"));
        assert_eq!(missing.status, Some(DeviceStatus::Offline));

        let answered = engine.handle_raw(
            &encode(&Message {
                kind: MessageKind::Offer,
                device_code: code.to_string(),
                status: None,
                sdp: "offer-1".to_string(),
            }),
        );
        let answered = decode(&answered).expect("valid answer");
        assert_eq!(answered.kind, MessageKind::Answer);
        assert_eq!(answered.sdp, "answer:offer-1");

        let rejected = engine.handle(&Message::error("ZZZZ ZZZZ ZZZZ"));
        assert_eq!(rejected.kind, MessageKind::Error);
    }
}
