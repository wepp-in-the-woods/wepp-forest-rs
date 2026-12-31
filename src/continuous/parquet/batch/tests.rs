use super::*;

// Fail immediately if a later full buffer waits. This lets us hold ticket
// zero synchronously without a timeout, sleeps or scheduler assumptions.
struct RejectWait;
impl Write for RejectWait {
    fn write(&mut self, line: &[u8]) -> std::io::Result<usize> {
        assert_ne!(
            serde_json::from_slice::<Value>(line).unwrap()["event"],
            "waiting"
        );
        Ok(line.len())
    }

    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

fn water(id: i32, start: usize, count: usize) -> Vec<Observation> {
    (start..start + count)
        .map(|index| {
            Wat {
                wepp_id: id,
                sim_day_index: index as i32,
                p: -(index as f64),
                ..Wat::default()
            }
            .into()
        })
        .collect()
}

#[test]
fn later_windows_advance_before_first_ticket_retires() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let dataset = Dataset::new(dir.path())?;
    let mut progress = RejectWait;
    let cancel = AtomicBool::new(false);
    let monitor = Monitor {
        stream: Some(Mutex::new(&mut progress)),
        ..Monitor::quiet(&cancel)
    };
    let writer = Ordered {
        dataset: &dataset,
        state: Mutex::new((0, Tables::new(&dataset, &mut Plan::default(), false)?)),
        turn: Condvar::new(),
        monitor: &monitor,
    };
    let mut later = Pending::default();
    const WINDOWS: usize = 6;
    for i in 0..WINDOWS {
        writer.write(1, 2, &mut water(2, i * WINDOW, WINDOW), &mut later)?;
    }
    assert_eq!(later.spill.as_ref().unwrap().windows, WINDOWS);
    assert_eq!(later.total, 0);
    writer.write(0, 1, &mut water(1, 0, 3), &mut Pending::default())?;
    writer.retire(0)?;
    // The final empty flush matters for an exact multiple of WINDOW.
    writer.write(1, 2, &mut vec![], &mut later)?;
    assert_eq!(later.total, WINDOWS * WINDOW);
    assert!(later.spill.is_none());
    writer.retire(1)?;
    writer.state.into_inner().unwrap().1.finish(|_| Ok(()))?;
    let expected = tempfile::tempdir()?;
    let direct = Dataset::new(expected.path())?;
    let mut tables = Tables::new(&direct, &mut Plan::default(), false)?;
    for row in water(1, 0, 3) {
        tables.push(row)?;
    }
    for i in 0..WINDOWS {
        for row in water(2, i * WINDOW, WINDOW) {
            tables.push(row)?;
        }
    }
    tables.finish(|_| Ok(()))?;
    assert!(
        fs::read(dataset.staged().join(Wat::FILE))? == fs::read(direct.staged().join(Wat::FILE))?
    );
    Ok(())
}
