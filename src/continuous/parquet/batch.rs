//! A fixed number of scoped workers own isolated simulations. The next
//! numeric ID owns the shared writer until it retires, even on hill error.
//! No worker waits for work queued behind it on the same executor.
use super::*;
use crate::continuous::{pass_mode, simulate, wq::report::Plan};
use serde_json::{Value, json};
use std::{
    fs,
    io::Write,
    path::PathBuf,
    sync::{
        Condvar, Mutex,
        atomic::{AtomicBool, Ordering},
    },
    thread,
    time::Duration,
};
mod paths;
mod spill;
#[cfg(test)]
mod tests;
use spill::Spill;

pub fn run_parquet(output: &Path, decks: Vec<(i32, &Path)>, write_pass: bool) -> Result<()> {
    run_parquet_with_sources(output, decks, write_pass, false)
}

pub fn run_parquet_with_sources(
    output: &Path,
    decks: Vec<(i32, &Path)>,
    write_pass: bool,
    forest_sources: bool,
) -> Result<()> {
    let jobs = decks
        .into_iter()
        .enumerate()
        .map(|(index, (id, path))| Job::new(index, path, Some(id), write_pass))
        .collect();
    batch(
        output,
        jobs,
        Some(forest_sources),
        1,
        &Monitor::quiet(&AtomicBool::new(false)),
    )
}

pub fn run_hillslopes(output: &Path, files: &[String]) -> Result<()> {
    run_hillslopes_with(output, files, 1, &AtomicBool::new(false), None)
}

/// The caller owns cancellation and the optional flushed JSON Lines stream.
/// A failed progress sink invalidates the batch.
pub fn run_hillslopes_with<'a>(
    output: &Path,
    files: &[String],
    threads: usize,
    cancel: &'a AtomicBool,
    progress: Option<&'a mut (dyn Write + Send)>,
) -> Result<()> {
    let jobs = files
        .iter()
        .enumerate()
        .map(|(i, name)| Job::new(i, Path::new(name), None, false))
        .collect();
    let monitor = Monitor {
        stream: progress.map(Mutex::new),
        ..Monitor::quiet(cancel)
    };
    batch(output, jobs, None, threads, &monitor)
}

struct Monitor<'a> {
    stream: Option<Mutex<&'a mut (dyn Write + Send)>>,
    cancel: &'a AtomicBool,
    fatal: Mutex<Option<String>>,
    broken: AtomicBool,
}

impl<'a> Monitor<'a> {
    fn quiet(cancel: &'a AtomicBool) -> Self {
        Self {
            stream: None,
            cancel,
            fatal: Mutex::new(None),
            broken: AtomicBool::new(false),
        }
    }

    fn abort(&self, cause: impl ToString) {
        self.fatal
            .lock()
            .unwrap()
            .get_or_insert_with(|| cause.to_string());
        self.cancel.store(true, Ordering::Release);
    }

    fn check(&self) -> Result<()> {
        if self.cancel.load(Ordering::Acquire) {
            return Err(self
                .fatal
                .lock()
                .unwrap()
                .clone()
                .unwrap_or_else(|| "cancelled".into())
                .into());
        }
        Ok(())
    }

    fn emit(&self, mut event: Value) {
        let Some(stream) = &self.stream else { return };
        let mut writer = stream.lock().unwrap();
        if self.broken.load(Ordering::Relaxed) {
            return;
        }
        event["v"] = json!(1);
        let mut line = serde_json::to_vec(&event).unwrap();
        line.push(b'\n');
        if let Err(e) = writer.write_all(&line).and_then(|_| writer.flush()) {
            self.broken.store(true, Ordering::Relaxed);
            self.abort(format!("progress stream: {e}"));
        }
    }
}

struct Job<'a> {
    index: usize,
    path: &'a Path,
    id: Option<i32>,
    run: Option<Hillslope>,
    source: Option<reporting::HillSource>,
    pass: bool,
    failure: Option<(&'static str, String)>,
    succeeded: bool,
    reported: bool,
}

impl<'a> Job<'a> {
    fn new(index: usize, path: &'a Path, id: Option<i32>, pass: bool) -> Self {
        Self {
            index,
            path,
            id,
            run: None,
            source: None,
            pass,
            failure: None,
            succeeded: false,
            reported: false,
        }
    }

    fn fail(&mut self, stage: &'static str, cause: impl ToString) {
        // TOML errors can quote arbitrarily long lines.
        let mut cause = cause.to_string();
        if cause.len() > 4096 {
            cause.truncate(cause.floor_char_boundary(4096));
            cause.push('…');
        }
        self.failure.get_or_insert((stage, cause));
    }

    fn terminal(&mut self, monitor: &Monitor) {
        self.reported = true;
        let (status, stage, cause) = match &self.failure {
            Some((stage, cause)) => ("failed", *stage, Some(cause.as_str())),
            None if self.succeeded => ("succeeded", "simulation", None),
            None => (
                "unattempted",
                "batch",
                Some("batch stopped before dispatch"),
            ),
        };
        monitor.emit(json!({"event":"terminal","index": self.index,"id":self.id,
            "control": self.path.to_string_lossy(),"status":status,"stage":stage,"cause":cause}));
    }
}

fn batch(
    output: &Path,
    mut jobs: Vec<Job>,
    layout: Option<bool>,
    threads: usize,
    monitor: &Monitor,
) -> Result<()> {
    if jobs.is_empty() || !(1..=16).contains(&threads) {
        return Err("expected at least one hillslope and 1 to 16 workers".into());
    }
    monitor.emit(json!({"event":"batch","selected":jobs.len(),"threads":threads}));
    let mut plan = Plan::default();
    for job in &mut jobs {
        if monitor.check().is_err() {
            break;
        }
        match Hillslope::read(job.path) {
            Ok(run) => {
                if job.id.is_none() {
                    job.id = Some(run.hillslope_id);
                    job.pass = run.outputs.pass.is_some();
                }
                if job.id.unwrap() <= 0 {
                    job.fail("validate", "expected positive hillslope ID");
                }
                job.run = Some(run);
            }
            Err(e) => {
                // Recover an unambiguous ID from syntactically valid TOML
                // rejected by the typed reader. Never execute this fallback.
                job.id = job.id.or_else(|| {
                    let source = fs::read_to_string(job.path).ok()?;
                    let table = toml::from_str::<toml::Table>(&source).ok()?;
                    table.get("hillslope_id")?.as_integer()?.try_into().ok()
                });
                job.fail("control", e);
            }
        }
        if job.index == 0 || (job.index + 1) % 64 == 0 {
            monitor.emit(json!({"event":"validation","read":job.index+1}));
        }
    }
    jobs.sort_by_key(|job| (job.id.is_none(), job.id, job.index));
    let result = (|| -> Result<()> {
        monitor.check()?;
        let recharge = jobs
            .iter()
            .any(|j| j.run.as_ref().is_some_and(Hillslope::recharge));
        if recharge
            && (layout.is_some()
                || jobs
                    .iter()
                    .any(|j| !j.run.as_ref().is_some_and(Hillslope::recharge)))
        {
            return Err("recharge requires a homogeneous run-file batch".into());
        }
        paths::prepare(output, &mut jobs, &mut plan, monitor)?;
        monitor.emit(json!({"event":"validation","validated":jobs.len()}));
        monitor.check()?;
        for job in &mut jobs {
            if job.failure.is_some() {
                job.terminal(monitor);
            }
        }
        let dataset = Dataset::new(output)?;
        let mut panels = jobs
            .iter()
            .filter_map(|job| job.run.as_ref().map(|r| &r.panel));
        let mut tables = Tables::new(&dataset, &mut plan, recharge)?;
        if let Some(first) = panels.next() {
            if panels.any(|p| !same_panel(first, p)) {
                return Err("hillslopes have different pollutant IDs or names".into());
            }
            if !first.is_empty() {
                tables.pollutants = Some(Table::new(&dataset)?);
            }
        }
        let writer = Ordered {
            dataset: &dataset,
            state: Mutex::new((0, tables)),
            turn: Condvar::new(),
            monitor,
        };
        let workers = threads.min(jobs.iter().filter(|j| j.failure.is_none()).count());
        let eligible = jobs
            .iter_mut()
            .filter(|job| job.failure.is_none())
            .enumerate();
        let queue = Mutex::new(eligible);
        thread::scope(|scope| {
            for _ in 0..workers {
                let work = || {
                    while monitor.check().is_ok() {
                        let Some((ticket, job)) = queue.lock().unwrap().next() else {
                            break;
                        };
                        if std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                            simulate_job(job, ticket, &plan, &writer, layout)
                        }))
                        .is_err()
                        {
                            job.fail("worker", "worker panicked");
                            monitor.abort("worker panicked");
                            break;
                        }
                        if writer.retire(ticket).is_err() {
                            break;
                        }
                    }
                };
                // Explicit stack size also isolates us from RUST_MIN_STACK.
                if let Err(e) = thread::Builder::new()
                    .stack_size(16 << 20)
                    .spawn_scoped(scope, work)
                {
                    monitor.abort(format!("worker creation: {e}"));
                    break;
                }
            }
        });
        monitor.check()?;
        if jobs.iter().any(|j| !j.succeeded) {
            return Err("hill failures".into());
        }
        let (_, tables) = writer.state.into_inner().unwrap();
        let mut files = Vec::new();
        tables.finish(|table| {
            files.push(table.to_owned());
            monitor.emit(json!({"event":"finalize","table":table}));
            monitor.check()
        })?;
        let inline = jobs[0].run.as_ref().unwrap().outputs.totalwatsed3;
        if jobs
            .iter()
            .any(|j| j.run.as_ref().unwrap().outputs.totalwatsed3 != inline)
        {
            return Err("outputs.totalwatsed3 must agree across the batch".into());
        }
        if recharge {
            files.extend(jobs.iter().map(|job| projection::name(job.id.unwrap())));
        } else {
            let sources = jobs
                .iter_mut()
                .map(|j| j.source.take().ok_or("missing reporting source"))
                .collect::<std::result::Result<Vec<_>, _>>()?;
            reporting::bind(&dataset, sources, inline, &mut |event| {
                monitor.emit(event);
                monitor.check()
            })?;
            files.push(reporting::RECEIPT.into());
            if inline {
                files.push(reporting::TOTAL.into());
            }
        }
        paths::fresh(dataset.output())?;
        // A stale pass projection or receipt could re-enable the old
        // groundwater recurrence on a new-generation batch.
        let prior = output.join("interchange");
        if prior.is_dir() {
            for entry in fs::read_dir(prior)? {
                let name = entry?.file_name();
                let name = name.to_string_lossy();
                if name.ends_with(".recharge.parquet")
                    || (recharge && (name == Pass::FILE || name == reporting::RECEIPT))
                {
                    return Err(format!("incompatible existing hill report {name}").into());
                }
            }
        }
        let mut published = 0;
        dataset.publish_with(|path| {
            monitor.check()?;
            if let Some(path) = path {
                published += 1;
                if published == 1
                    || published % 32 == 0
                    || path.starts_with(output.join("interchange"))
                {
                    monitor.emit(json!({"event":"publish","entries":published}));
                }
            } else {
                paths::verify(output, &jobs, &files)?;
                monitor.check()?;
                summary(&jobs, monitor, None);
                // The final accepted record is the commit point. A later
                // cancellation cannot retract a successful summary.
                if !monitor.broken.load(Ordering::Relaxed) {
                    return Ok(());
                }
            }
            monitor.check()
        })
    })();
    if let Err(e) = result {
        let cause = e.to_string();
        for job in &mut jobs {
            if !job.reported {
                job.terminal(monitor);
            }
        }
        summary(&jobs, monitor, Some(&cause));
        return Err(cause.into());
    }
    Ok(())
}

fn summary(jobs: &[Job], monitor: &Monitor, error: Option<&str>) {
    let mut failed = 0;
    for job in jobs {
        if let Some((stage, cause)) = &job.failure {
            failed += 1;
            let id = job
                .id
                .map_or_else(|| "unknown".to_owned(), |id| id.to_string());
            eprintln!("hillslope {id} ({}) [{stage}]: {cause}", job.path.display());
            monitor.emit(json!({"event":"failure","index":job.index,"id":job.id,
                "control":job.path.to_string_lossy(),"stage":stage,"cause":cause}));
        }
    }
    let selected = jobs.len();
    let succeeded = jobs.iter().filter(|j| j.succeeded).count();
    let attempted = succeeded + failed;
    let unattempted = selected - attempted;
    if error.is_some() {
        eprintln!(
            "selected={selected} attempted={attempted} succeeded={succeeded} failed={failed} unattempted={unattempted} published=false"
        );
    }
    monitor.emit(
        json!({"event":"summary","selected":selected,"attempted":attempted,
        "succeeded":succeeded,"failed":failed,"unattempted":unattempted,
        "published":error.is_none(),"error":error}),
    );
}

// Tickets are dispatched in order, so the current owner is always runnable.
// Only the owner writes the shared tables. Later workers can run ahead by
// spooling full windows, then wait at completion or the scratch limit.
#[derive(Default)]
struct Pending {
    spill: Option<Spill>,
    total: usize,
}

impl Pending {
    fn append(&mut self, dataset: &Dataset, rows: &mut Vec<Observation>) -> Result<()> {
        let spill = match &mut self.spill {
            Some(spill) => spill,
            slot => slot.insert(Spill::new(dataset)?),
        };
        spill.append(rows)
    }

    fn drain(
        &mut self,
        tables: &mut Tables,
        rows: &mut Vec<Observation>,
        id: i32,
        monitor: &Monitor,
    ) -> Result<()> {
        let mut advanced = |count| {
            self.total += count;
            monitor.emit(json!({"event":"consolidate","id":id,"rows":self.total}));
            monitor.check()
        };
        if let Some(spill) = self.spill.take() {
            spill.replay(tables, || advanced(WINDOW))?;
        }
        if !rows.is_empty() {
            let count = rows.len();
            for row in rows.drain(..) {
                tables.push(row)?;
            }
            advanced(count)?;
        }
        Ok(())
    }
}

struct Ordered<'a, 'b> {
    dataset: &'a Dataset<'a>,
    state: Mutex<(usize, Tables)>,
    turn: Condvar,
    monitor: &'a Monitor<'b>,
}

impl Ordered<'_, '_> {
    fn acquire(
        &self,
        ticket: usize,
        waiting: Option<i32>,
    ) -> Result<std::sync::MutexGuard<'_, (usize, Tables)>> {
        let mut state = self.state.lock().map_err(|_| "writer panicked")?;
        if state.0 != ticket
            && let Some(id) = waiting
        {
            self.monitor.emit(json!({"event":"waiting","id":id}));
        }
        while state.0 != ticket {
            self.monitor.check()?;
            state = self
                .turn
                .wait_timeout(state, Duration::from_millis(100))
                .map_err(|_| "writer panicked")?
                .0;
        }
        self.monitor.check()?;
        Ok(state)
    }

    fn write(
        &self,
        ticket: usize,
        id: i32,
        rows: &mut Vec<Observation>,
        pending: &mut Pending,
    ) -> Result<()> {
        self.monitor.check()?;
        // A short (possibly empty) final window must drain the prefix
        // before terminal success. Drop any non-owner guard before I/O.
        let mut owner = if rows.len() == WINDOW
            && pending
                .spill
                .as_ref()
                .is_none_or(|s| s.windows < spill::MAX_WINDOWS)
        {
            self.state.try_lock().ok().filter(|state| state.0 == ticket)
        } else {
            Some(self.acquire(ticket, Some(id))?)
        };
        match &mut owner {
            Some(state) => pending.drain(&mut state.1, rows, id, self.monitor),
            None => pending.append(self.dataset, rows),
        }
        .inspect_err(|e| {
            if !self.monitor.cancel.load(Ordering::Acquire) {
                self.monitor
                    .abort(format!("consolidation at hillslope {id}: {e}"));
            }
        })
    }

    fn retire(&self, ticket: usize) -> Result<()> {
        self.acquire(ticket, None)?.0 += 1;
        self.turn.notify_all();
        Ok(())
    }
}

fn simulate_job(job: &mut Job, ticket: usize, plan: &Plan, writer: &Ordered, layout: Option<bool>) {
    let monitor = writer.monitor;
    let run = job.run.as_ref().unwrap();
    let id = job.id.unwrap();
    let stage = std::cell::Cell::new("inputs");
    let mut pending = Pending::default();
    monitor.emit(json!({"event":"start","id":id,"index":job.index}));
    let result = (|| -> Result<()> {
        monitor.check()?;
        let mode = match (job.pass, layout) {
            (false, _) => Output::Boundary,
            (true, None) => pass_mode(run),
            (true, Some(true)) => Output::ForestPass(id.try_into()?),
            (true, Some(false)) => Output::Pass(id.try_into()?),
        };
        let mut sink = std::io::sink();
        let mut file;
        let mut out: &mut dyn Write = if job.pass {
            stage.set("pass");
            file = PassOutput {
                file: writer.dataset.pass_file(id)?,
                monitor,
                stage: &stage,
                id,
                bytes: 0,
            };
            &mut file
        } else {
            &mut sink
        };
        stage.set("inputs");
        let mut progress = |days: usize, last: bool| {
            stage.set("simulation");
            if days == 1 || days.is_multiple_of(128) || last {
                monitor.emit(json!({"event":"simulation","id":id,"days":days}));
            }
            monitor.check()
        };
        let mut write = |rows: &mut Vec<Observation>| {
            let previous = stage.replace("consolidate");
            writer.write(ticket, id, rows, &mut pending)?;
            stage.set(previous);
            Ok(())
        };
        let mut hill = Hill {
            panel: &run.panel,
            totals: Supply::default(),
            id,
            quality: plan.report(id),
            annual: None,
            source: None,
            projection: if run.recharge() {
                Some(projection::Projection::new(writer.dataset, id)?)
            } else {
                None
            },
            exported: [0.; 5],
            rows: Buffer {
                rows: Vec::new(),
                write: &mut write,
            },
            progress: &mut progress,
        };
        simulate(job.path, run, None, mode, &mut out, Some(&mut hill))?;
        if let Some(report) = hill.quality.take() {
            report.finish()?;
        }
        if let Some(projection) = hill.projection.take() {
            projection.finish()?;
        }
        job.source = hill.source.take();
        hill.rows.flush()
    })();
    match result {
        Ok(()) => job.succeeded = true,
        Err(e) => job.fail(stage.get(), e),
    }
    job.terminal(monitor);
}

// The encoder produces one complete buffer. Bound individual writes so a
// large pass remains observable and cancellable without changing its bytes.
struct PassOutput<'a, 'b> {
    file: fs::File,
    monitor: &'a Monitor<'b>,
    stage: &'a std::cell::Cell<&'static str>,
    id: i32,
    bytes: usize,
}

impl Write for PassOutput<'_, '_> {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        self.stage.set("pass");
        if self.monitor.cancel.load(Ordering::Acquire) {
            return Err(std::io::Error::other("batch stopped during pass write"));
        }
        let written = self.file.write(&bytes[..bytes.len().min(1 << 20)])?;
        self.bytes += written;
        self.monitor
            .emit(json!({"event":"pass","id":self.id,"bytes":self.bytes}));
        Ok(written)
    }

    fn flush(&mut self) -> std::io::Result<()> {
        self.file.flush()
    }
}
