//! A fake upstream server for tests: answers each connection with the next
//! canned response and records the raw requests it received.

use std::{
    io::{BufRead, BufReader, Read, Write},
    net::{Shutdown, TcpListener, TcpStream},
    path::Path,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    thread,
    time::{Duration, Instant},
};

use axum::http::StatusCode;

use crate::{
    web::{
        address::Url,
        http::{Fetched, Web},
    },
    error::{AgentError, Outcome},
    server::response::{Client, Presence},
    system::Sources,
};

/// The line `nvidia-smi` prints on the Thor, whose GPU shares system RAM.
pub const THOR_GPU_LINE: &str = "NVIDIA Thor, 0, [N/A], [N/A], 4.37, 41";

/// Sources for a sample of a Thor-like machine: `nvidia-smi` is an `echo` of
/// [`THOR_GPU_LINE`], and `/proc/meminfo`, `/proc/stat` and the hostname are
/// files written in `folder`. Both readings of `/proc/stat` see the same
/// file, so no CPU time passes between them.
pub fn fake_sources(folder: &Path) -> Outcome<Sources> {
    let meminfo = folder.join("meminfo");
    let stat = folder.join("stat");
    let hostname = folder.join("hostname");
    let ina3221_dir = folder.join("ina3221");
    let hwmon = ina3221_dir.join("2-0040/hwmon/hwmon6");

    std::fs::write(&meminfo, "MemTotal: 1000 kB\nMemAvailable: 250 kB\n")?;
    std::fs::write(&stat, "cpu  1 2 3 4 5 6 7 8 0 0\ncpu0 1 2 3 4 5 6 7\n")?;
    std::fs::write(&hostname, "thor\n")?;
    std::fs::create_dir_all(&hwmon)?;
    std::fs::write(hwmon.join("in1_label"), "VDD_GPU\n")?;
    std::fs::write(hwmon.join("in1_input"), "19872\n")?;
    std::fs::write(hwmon.join("curr1_input"), "920\n")?;
    std::fs::write(hwmon.join("in2_label"), "VDD_CPU_SOC_MSS\n")?;
    std::fs::write(hwmon.join("in2_input"), "19872\n")?;
    std::fs::write(hwmon.join("curr2_input"), "760\n")?;
    std::fs::write(hwmon.join("in3_label"), "VIN_SYS_5V0\n")?;
    std::fs::write(hwmon.join("in3_input"), "5056\n")?;
    std::fs::write(hwmon.join("curr3_input"), "2780\n")?;

    Ok(Sources {
        gpu_command: vec!["echo".to_string(), THOR_GPU_LINE.to_string()],
        gpu_timeout: Duration::from_secs(5),
        meminfo,
        stat,
        cpu_interval: Duration::ZERO,
        hostname,
        ina3221_dir,
        power_mode_command: vec!["echo".to_string(), "NV Power Mode: MAXN".to_string()],
    })
}

/// A server on `127.0.0.1` at a free port, serving canned responses in order.
pub struct FakeServer {
    address: String,
    serving: thread::JoinHandle<Vec<Outcome<String>>>,
}

impl FakeServer {
    /// Starts a server that accepts one connection per response in `responses`.
    pub fn start(responses: Vec<String>) -> Outcome<Self> {
        let listener = TcpListener::bind("127.0.0.1:0")?;
        let address = listener.local_addr()?.to_string();
        let serving = thread::spawn(move || {
            responses
                .iter()
                .map(|response| serve_one(&listener, response))
                .collect()
        });

        Ok(FakeServer { address, serving })
    }

    /// The `host:port` to call.
    pub fn address(&self) -> String {
        self.address.clone()
    }

    /// Waits until every response is sent, and returns the requests received.
    pub fn requests(self) -> Outcome<Vec<String>> {
        self.serving
            .join()
            .map_err(|_| AgentError::Upstream("the fake server panicked".to_string()))?
            .into_iter()
            .collect()
    }
}

/// Accepts one connection, reads its request and answers with `response`.
fn serve_one(listener: &TcpListener, response: &str) -> Outcome<String> {
    let (mut stream, _) = listener.accept()?;
    let request = read_raw_request(&stream)?;

    stream.write_all(response.as_bytes())?;

    Ok(request)
}

/// Reads one request as text: headers, then as many body bytes as
/// `Content-Length` says.
fn read_raw_request(stream: &TcpStream) -> Outcome<String> {
    let mut reader = BufReader::new(stream);
    let mut raw = String::new();
    let mut length = 0;

    loop {
        let mut line = String::new();
        reader.read_line(&mut line)?;
        raw.push_str(&line);

        if line.trim().is_empty() {
            break;
        }

        if let Some(value) = line.to_ascii_lowercase().strip_prefix("content-length:") {
            length = value.trim().parse().unwrap_or(0);
        }
    }

    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    raw.push_str(&String::from_utf8_lossy(&body));

    Ok(raw)
}

/// An `HTTP/1.1 200` response with a JSON body.
pub fn json_response(body: &str) -> String {
    format!(
        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{body}",
        body.len()
    )
}

/// An `HTTP/1.1 200` event stream carrying `events`, then `[DONE]`.
pub fn event_stream(events: &[&str]) -> String {
    let mut response = String::from("HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n\r\n");

    for event in events {
        response.push_str("data: ");
        response.push_str(event);
        response.push_str("\n\n");
    }

    response.push_str("data: [DONE]\n\n");

    response
}

/// A writer whose every write fails, as if the client had gone.
pub struct Gone;

impl Write for Gone {
    fn write(&mut self, _: &[u8]) -> std::io::Result<usize> {
        Err(std::io::Error::from(std::io::ErrorKind::BrokenPipe))
    }

    fn flush(&mut self) -> std::io::Result<()> {
        Err(std::io::Error::from(std::io::ErrorKind::BrokenPipe))
    }
}

impl Client for Gone {
    fn begin(&mut self, _: StatusCode, _: &str) -> Outcome {
        Err(std::io::Error::from(std::io::ErrorKind::BrokenPipe).into())
    }
}

/// A client kept in memory: the answer's head as text, then its body.
impl Client for Vec<u8> {
    fn begin(&mut self, status: StatusCode, content_type: &str) -> Outcome {
        let head = format!("HTTP/1.1 {status}\r\nContent-Type: {content_type}\r\n\r\n");

        self.extend_from_slice(head.as_bytes());

        Ok(())
    }
}

/// A client kept in memory that can leave, as a chat page does when its tab
/// closes. Writes keep working, so a test sees what the handler does without
/// a failed write to tell it.
#[derive(Debug, Default)]
pub struct Leaving {
    /// The answer's head as text, then its body.
    pub written: Vec<u8>,
    gone: Arc<AtomicBool>,
}

impl Leaving {
    /// A handle that makes the client leave from another thread.
    #[must_use]
    pub fn door(&self) -> Arc<AtomicBool> {
        Arc::clone(&self.gone)
    }
}

impl Write for Leaving {
    fn write(&mut self, buffer: &[u8]) -> std::io::Result<usize> {
        self.written.write(buffer)
    }

    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

impl Client for Leaving {
    fn begin(&mut self, status: StatusCode, content_type: &str) -> Outcome {
        self.written.begin(status, content_type)
    }

    fn presence(&self) -> Presence {
        Presence::new(Arc::clone(&self.gone))
    }
}

/// Makes `client` leave after `delay`, from another thread.
pub fn leave_after(door: Arc<AtomicBool>, delay: Duration) {
    thread::spawn(move || {
        thread::sleep(delay);
        door.store(true, Ordering::Release);
    });
}

/// A model server that answers one request slowly: it sends `head`, then each
/// piece after its delay, and reports the moment the caller closes the
/// connection.
pub struct SlowServer {
    address: String,
    closed: mpsc::Receiver<Instant>,
}

impl SlowServer {
    /// Starts the server on a free port.
    pub fn start(head: String, pieces: Vec<(Duration, String)>) -> Outcome<Self> {
        let listener = TcpListener::bind("127.0.0.1:0")?;
        let address = listener.local_addr()?.to_string();
        let (closed_sender, closed) = mpsc::channel();

        thread::spawn(move || serve_slowly(&listener, &head, &pieces, closed_sender));

        Ok(SlowServer { address, closed })
    }

    /// The `host:port` to call.
    pub fn address(&self) -> String {
        self.address.clone()
    }

    /// When the caller closed the connection, if it did within `limit`.
    pub fn closed_within(&self, limit: Duration) -> Option<Instant> {
        self.closed.recv_timeout(limit).ok()
    }
}

/// Accepts one connection, sends `head` and the timed pieces, and reports
/// the caller's close from a second thread that reads until the end. After
/// the last piece, the server closes the connection itself, so a caller that
/// keeps reading sees the end of the reply.
fn serve_slowly(
    listener: &TcpListener,
    head: &str,
    pieces: &[(Duration, String)],
    closed: mpsc::Sender<Instant>,
) -> Outcome {
    let (mut stream, _) = listener.accept()?;
    read_raw_request(&stream)?;
    stream.write_all(head.as_bytes())?;

    let mut watcher = stream.try_clone()?;
    thread::spawn(move || {
        let mut rest = Vec::new();
        let ended = watcher.read_to_end(&mut rest);
        let reported = closed.send(Instant::now());

        (ended.is_ok(), reported.is_ok())
    });

    for (delay, piece) in pieces {
        thread::sleep(*delay);

        if stream.write_all(piece.as_bytes()).is_err() {
            break;
        }
    }

    Ok(stream.shutdown(Shutdown::Both)?)
}

/// A stand-in for the real web: canned pages, keyed by address.
#[derive(Debug, Default)]
pub struct FakeWeb {
    pages: std::collections::HashMap<String, Fetched>,
}

impl FakeWeb {
    /// A fake holding `pages`, each keyed by its address text.
    #[must_use]
    pub fn new(pages: Vec<(&str, Fetched)>) -> Self {
        let mut fake = FakeWeb::default();

        for (url, page) in pages {
            fake.pages.insert((*url).to_string(), page);
        }

        fake
    }
}

impl Web for FakeWeb {
    fn get(&self, url: &Url) -> Outcome<Fetched> {
        self.pages
            .get(&url.as_string())
            .cloned()
            .ok_or_else(|| AgentError::Fetch(format!("{}: not in the fake", url.as_string())))
    }
}
