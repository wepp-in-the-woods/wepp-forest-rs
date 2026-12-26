// Synchronized one-to-one with hours.bin. Temperatures in °C.
thread_local! {
    static TEMPERATURE: std::cell::RefCell<BufWriter<std::fs::File>> =
        std::cell::RefCell::new(BufWriter::new(std::fs::File::create_new("temperature.bin").unwrap()));
}
fn heatlog(hour: usize, air: f32, start: f64, t: Thermal, close: f64) {
    TEMPERATURE.with_borrow_mut(|log| {
        for v in [f64::from(air), start, t.end_c, t.warm_h, close] {
            log.write_all(&v.to_le_bytes()).unwrap();
        }
        if hour == 24 {
            log.flush().unwrap();
        }
    });
}
