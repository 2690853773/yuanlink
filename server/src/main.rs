mod protocol;
mod signaling;
mod store;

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

fn handle_client(stream: TcpStream, engine: Arc<SignalingEngine>, store: Arc<store::MetadataStore>) {
    let _ = stream.set_read_timeout(Some(Duration::from_millis(100)));
    let mut reader = BufReader::new(stream.try_clone().expect("clone stream"));
    let mut writer = stream.try_clone().expect("clone stream");
    let mut relay: Option<HostRelay> = None;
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
                    if message.kind == MessageKind::RegisterDevice {
                        store.set_online(&message.device_code, true);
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
                    }
                    let reply = engine.handle_raw(&trimmed);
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
}

fn main() {
    let engine = Arc::new(SignalingEngine::new());
    let store = Arc::new(store::MetadataStore::open(Path::new("yuancheng-server.json")));
    let port: u16 = std::env::var("SIGNALING_PORT")
        .ok()
        .and_then(|value| value.parse().ok())
        .unwrap_or(21116);
    let listener = TcpListener::bind(("127.0.0.1", port)).expect("bind signaling port");
    println!("YuanLink signaling server listening on 127.0.0.1:{port}");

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
