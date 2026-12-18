//! Operational controls only. The run file owns all scientific choices.
use std::{
    error::Error,
    io::{self, Write},
    path::Path,
    sync::{Arc, atomic::AtomicBool},
};

pub fn run(output: &str, args: &[String]) -> Result<(), Box<dyn Error>> {
    let end = args
        .iter()
        .position(|s| s.starts_with('-'))
        .unwrap_or(args.len());
    let (files, mut flags) = args.split_at(end);
    let mut threads = None;
    let mut progress = false;
    while let Some((flag, rest)) = flags.split_first() {
        match flag.as_str() {
            "--threads" if threads.is_none() => {
                let Some((value, tail)) = rest.split_first() else {
                    return Err(super::USAGE.into());
                };
                if !value.bytes().all(|b| b.is_ascii_digit()) {
                    return Err(super::USAGE.into());
                }
                threads = Some(super::worker_count(&flags[..2])?);
                flags = tail;
            }
            "--progress-json" if !progress => {
                progress = true;
                flags = rest;
            }
            _ => return Err(super::USAGE.into()),
        }
    }
    if files.is_empty() || files.iter().any(|f| f.parse::<i32>().is_ok()) {
        return Err("hillslopes expects run-file paths only. Set hillslope_id, outputs.pass and outputs.pass_layout in TOML".into());
    }
    let cancel = cancellation()?;
    let mut stream = Progress(&cancel);
    wepp_forest_rs::continuous::run_hillslopes_with(
        Path::new(output),
        files,
        threads.unwrap_or(super::worker_count(&[])?),
        &cancel,
        progress.then_some(&mut stream),
    )
}

struct Progress<'a>(&'a AtomicBool);

impl Write for Progress<'_> {
    #[cfg(unix)]
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        use rustix::event::{PollFd, PollFlags, Timespec, poll};
        let stdout = io::stdout();
        let mut fds = [PollFd::new(&stdout, PollFlags::OUT)];
        // stdout is an exclusive pipe to the supervisor. Poll in cancellable
        // intervals and write at most the POSIX minimum PIPE_BUF each time.
        let interval = Timespec {
            tv_sec: 0,
            tv_nsec: 100_000_000,
        };
        while poll(&mut fds, Some(&interval))? == 0 {
            if self.0.load(std::sync::atomic::Ordering::Acquire) {
                return Err(io::Error::other("cancelled with blocked progress stream"));
            }
        }
        Ok(rustix::io::write(stdout, &bytes[..bytes.len().min(512)])?)
    }
    #[cfg(not(unix))]
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        io::stdout().write(bytes)
    }
    fn flush(&mut self) -> io::Result<()> {
        io::stdout().flush()
    }
}

fn cancellation() -> io::Result<Arc<AtomicBool>> {
    let cancel = Arc::new(AtomicBool::new(false));
    #[cfg(unix)]
    for signal in [signal_hook::consts::SIGINT, signal_hook::consts::SIGTERM] {
        signal_hook::flag::register(signal, cancel.clone())?;
    }
    Ok(cancel)
}

pub fn summarize(output: &str, args: &[String]) -> Result<(), Box<dyn Error>> {
    let progress = args.last().is_some_and(|s| s == "--progress-json");
    let subset = match &args[..args.len() - usize::from(progress)] {
        [] => None,
        [selection, dest] if !selection.starts_with('-') && !dest.starts_with('-') => {
            Some((Path::new(selection), Path::new(dest)))
        }
        _ => return Err(super::USAGE.into()),
    };
    let cancel = cancellation()?;
    let mut stream = Progress(&cancel);
    wepp_forest_rs::interchange::reporting::standalone(
        Path::new(output),
        subset,
        &mut |mut event| {
            if progress {
                event["v"] = 1.into();
                let mut line = serde_json::to_vec(&event)?;
                line.push(b'\n');
                stream.write_all(&line)?;
                stream.flush()?;
            }
            if cancel.load(std::sync::atomic::Ordering::Acquire) {
                return Err("aggregation cancelled".into());
            }
            Ok(())
        },
    )
}
