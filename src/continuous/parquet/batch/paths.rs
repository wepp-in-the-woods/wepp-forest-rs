//! Reserve destinations before any worker opens a diagnostic. Inputs may
//! legitimately be shared. A missing input must never be created by a peer.
use super::*;
use std::collections::{BTreeMap, BTreeSet};

fn key(path: &Path) -> Result<PathBuf> {
    let parent = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    Ok(parent
        .canonicalize()?
        .join(path.file_name().ok_or("expected filename")?))
}

fn protect(inputs: &mut BTreeSet<PathBuf>, path: &Path) {
    // Also reserve the referent of a dangling input symlink.
    let mut path = path.to_owned();
    while let Ok(name) = key(&path) {
        if !inputs.insert(name.clone()) {
            break;
        }
        let Ok(target) = name.read_link() else {
            break;
        };
        path = name.parent().unwrap().join(target);
    }
}

fn pass_name(path: &Path) -> bool {
    path.file_name()
        .and_then(|n| n.to_str())
        .and_then(|n| n.strip_prefix('H'))
        .and_then(|n| n.strip_suffix(".hbp"))
        .is_some_and(|n| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()))
}

pub(super) fn prepare(
    output: &Path,
    jobs: &mut [Job],
    plan: &mut Plan,
    monitor: &Monitor,
) -> Result<()> {
    fs::create_dir_all(output)?;
    let output = output.canonicalize()?;
    let interchange = output.join("interchange");
    if interchange.is_symlink() {
        return Err("refusing symlinked interchange".into());
    }
    for entry in fs::read_dir(&output)? {
        let entry = entry?;
        if entry
            .file_name()
            .to_string_lossy()
            .starts_with(".interchange-")
        {
            return Err(
                format!("active or interrupted staging: {}", entry.path().display()).into(),
            );
        }
    }
    for group in jobs.chunk_by_mut(|a, b| a.id == b.id) {
        if group.len() > 1 && group[0].id.is_some() {
            for job in group {
                job.fail("validate", "duplicate hillslope ID");
            }
        }
    }
    let mut inputs = BTreeSet::new();
    let mut destinations = BTreeMap::<PathBuf, Vec<usize>>::new();
    for (index, job) in jobs.iter_mut().enumerate() {
        monitor.check()?;
        protect(&mut inputs, job.path);
        let Some(run) = &job.run else { continue };
        let dir = job.path.parent().unwrap_or(Path::new("."));
        let i = &run.inputs;
        for file in [&i.management, &i.slope, &i.climate, &i.soil]
            .into_iter()
            .chain(i.pmetpara.iter())
            .chain(&i.gwcoeff)
            .chain(&i.pollutants)
            .chain(&i.frost)
            .chain(
                i.rap
                    .iter()
                    .flat_map(|r| std::iter::once(&r.cover).chain(&r.firedate)),
            )
            .chain(
                i.irrigation
                    .iter()
                    .flat_map(|r| r.fixed.iter().chain(&r.depletion)),
            )
        {
            protect(&mut inputs, &dir.join(file));
        }
        if let Some(wq) = &run.water_quality {
            let path = dir.join(&wq.config);
            protect(&mut inputs, &path);
            let selection = plan.select(job.id.unwrap(), &path, |p| protect(&mut inputs, p));
            let budget = wq
                .budget
                .as_ref()
                .map(|p| dir.join(p))
                .unwrap_or_else(|| path.with_extension("wq.csv"));
            let mut error = None;
            for file in std::iter::once(budget).chain(
                [&wq.layers, &wq.carbon, &wq.surface]
                    .into_iter()
                    .flatten()
                    .map(|p| dir.join(p)),
            ) {
                match key(&file) {
                    Ok(name) => destinations.entry(name).or_default().push(index),
                    Err(e) => error = Some(format!("WQ diagnostic {}: {e}", file.display())),
                }
            }
            if let Err(e) = selection {
                job.fail("wq", format!("{}: {e}", path.display()));
            }
            if let Some(e) = error {
                job.fail("paths", e);
            }
        }
        if (index + 1) % 64 == 0 {
            monitor.emit(json!({"event":"validation","checked":index+1}));
        }
    }
    for (path, owners) in destinations {
        if owners.len() > 1
            || inputs.contains(&path)
            || path.starts_with(&interchange)
            || (path.parent() == Some(&output) && pass_name(&path))
            || path.is_symlink()
            || path.try_exists().unwrap_or(true)
        {
            for index in owners {
                jobs[index].fail(
                    "paths",
                    format!(
                        "duplicate, reserved or existing WQ diagnostic {}",
                        path.display()
                    ),
                );
            }
        }
    }
    Ok(())
}

pub(super) fn fresh(output: &Path) -> Result<()> {
    // Omitted products are just as important as requested ones. A successful
    // all-off or no-pass batch must not appear to own a stale optional file.
    for name in [Wq::FILE, reporting::TOTAL, HillPollutant::FILE] {
        let table = output.join("interchange").join(name);
        if table.try_exists()? || table.is_symlink() {
            return Err(format!("cannot publish over existing {}", table.display()).into());
        }
    }
    for entry in fs::read_dir(output)? {
        let path = entry?.path();
        if pass_name(&path) {
            return Err(format!("existing pass {}", path.display()).into());
        }
    }
    Ok(())
}

pub(super) fn verify(output: &Path, jobs: &[Job], files: &[String]) -> Result<()> {
    let mut requested: BTreeSet<_> = jobs
        .iter()
        .filter(|j| j.pass)
        .map(|j| output.join(format!("H{}.hbp", j.id.unwrap())))
        .collect();
    for entry in fs::read_dir(output)? {
        let entry = entry?;
        let path = entry.path();
        if pass_name(&path)
            && (!requested.remove(&path)
                || !entry.file_type()?.is_file()
                || entry.metadata()?.len() == 0)
        {
            return Err(format!("unexpected or empty pass {}", path.display()).into());
        }
    }
    if let Some(path) = requested.first() {
        return Err(format!("missing requested pass {}", path.display()).into());
    }
    for name in files {
        let path = output.join("interchange").join(name);
        let metadata = path.symlink_metadata()?;
        if !metadata.is_file() || metadata.len() == 0 {
            return Err(format!("invalid table {}", path.display()).into());
        }
    }
    Ok(())
}
