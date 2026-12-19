mod protocol;
mod signaling;
mod store;

use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;

use protocol::{decode, encode, Message, MessageKind};
use signaling::SignalingEngine;

struct HostRelay {
    offer_rx: std::sync::mpsc::Receiver<String>,
    answer_tx: std::sync::mpsc::Sender<String>,
}

fn account_reply(ok: bool) -> String {
    encode(&Message::account_result(if ok { "ok" } else { "fail" }))
}

fn handle_client(stream: TcpStream, engine: Arc<SignalingEngine>, store: Arc<store::MetadataStore>) {
    let _ = stream.set_read_timeout(Some(Duration::from_millis(100)));
    let mut reader = BufReader::new(stream.try_clone().expect("clone stream"));
    let mut writer = stream.try_clone().expect("clone stream");
    let mut relay: Option<HostRelay> = None;
    let mut current_device: Option<String> = None;
    let mut line = String::new();

    loop {
        if let Some(active) = relay.as_mut() {
            if let Ok(offer) = active.offer_rx.try_recv() {
                if writeln!(writer, "{offer}").is_err() || writer.flush().is_err() {
                    break;
                }
            }
        }

        match reader.read_line(&mut line) {
            Ok(0) => break,
            Ok(_) => {
                let trimmed = line.trim().to_string();
                if trimmed.is_empty() {
                    line.clear();
                    continue;
                }
                if let Ok(message) = decode(&trimmed) {
                    line.clear();
                    let reply = match message.kind {
                        MessageKind::RegisterDevice => {
                            store.set_online(&message.device_code, true);
                            current_device = Some(message.device_code.clone());
                            let (offer_tx, offer_rx) = std::sync::mpsc::channel::<String>();
                            let (answer_tx, answer_rx) = std::sync::mpsc::channel::<String>();
                            engine.register_answerer(
                                &message.device_code,
                                Box::new(move |offer| {
                                    let _ = offer_tx.send(offer.to_string());
                                    answer_rx
                                        .recv()
                                        .expect("host answer")
                                        .trim()
                                        .to_string()
                                }),
                            );
                            relay = Some(HostRelay { offer_rx, answer_tx });
                            encode(&Message::status(
                                &message.device_code,
                                protocol::DeviceStatus::Online,
                            ))
                        }
                        MessageKind::QueryDevice => {
                            let online = store.is_online(&message.device_code);
                            let status = if online {
                                protocol::DeviceStatus::Online
                            } else {
                                protocol::DeviceStatus::Offline
                            };
                            encode(&Message::status(&message.device_code, status))
                        }
                        MessageKind::AccountRegister => match serde_payload(message.sdp.as_str()) {
                            Some((identifier, token)) => {
                                store.register_account(&identifier, &token);
                                account_reply(true)
                            }
                            None => account_reply(false),
                        },
                        MessageKind::AccountVerify => match serde_payload(message.sdp.as_str()) {
                            Some((identifier, token)) => {
                                account_reply(store.verify_account(&identifier, &token))
                            }
                            None => account_reply(false),
                        },
                        _ => engine.handle_raw(&trimmed),
                    };
                    if writeln!(writer, "{reply}").is_err() || writer.flush().is_err() {
                        break;
                    }
                } else if let Some(active) = relay.as_mut() {
                    line.clear();
                    if active.answer_tx.send(trimmed.to_string()).is_err() {
                        break;
                    }
                } else {
                    line.clear();
                }
            }
            Err(error)
                if error.kind() == std::io::ErrorKind::WouldBlock
                    || error.kind() == std::io::ErrorKind::TimedOut =>
            {
                continue;
            }
            Err(_) => break,
        }
    }

    if let Some(code) = current_device {
        store.set_online(&code, false);
    }
}

fn serde_payload(payload: &str) -> Option<(String, String)> {
    let value = parse_flat_json(payload)?;
    let identifier = value.get("identifier")?.to_string();
    let token = value.get("token")?.to_string();
    Some((identifier, token))
}

fn parse_flat_json(raw: &str) -> Option<HashMap<String, String>> {
    let trimmed = raw.trim();
    let inner = match trimmed.strip_prefix('{') {
        Some(rest) => rest.strip_suffix('}').unwrap_or(rest),
        None => trimmed,
    };
    let mut map = HashMap::new();
    for pair in inner.split(',') {
        if let Some((key, value)) = pair.split_once(':') {
            map.insert(key.trim().trim_matches('"').to_string(), value.trim().trim_matches('"').to_string());
        }
    }
    Some(map)
}

fn main() {
    let engine = Arc::new(SignalingEngine::new());
    let store = Arc::new(store::MetadataStore::open(Path::new("yuancheng-server.db")));
    let port: u16 = std::env::var("SIGNALING_PORT")
        .ok()
        .and_then(|value| value.parse().ok())
        .unwrap_or(21116);
    let host = std::env::var("SIGNALING_HOST").unwrap_or_else(|_| "127.0.0.1".to_string());
    let listener = TcpListener::bind((host.as_str(), port)).expect("bind signaling port");
    println!("YuanLink signaling server listening on {host}:{port}");

    for stream in listener.incoming() {
        match stream {
            Ok(stream) => {
                let engine = Arc::clone(&engine);
                let store = Arc::clone(&store);
                std::thread::spawn(move || handle_client(stream, engine, store));
            }
            Err(_) => {}
        }
    }
}
