// Private GW7a experiment. All quantities are volumes (m³) or inverse days.
#[derive(Clone, Copy)]
pub struct Law {
    pub cap: f64,
    pub decay: f64, // combined rate times interval length
    pub drained: f64,
    pub transferred: f64, // fraction of ordinary loss forwarded
    pub local: f64,       // fraction of the remainder released to the stream
    pub downstream: Option<usize>,
}
#[derive(Clone, Copy, Default)]
pub struct Day {
    pub water: f64,
    pub incoming: f64,
    pub outgoing: f64,
    pub spring: f64,
    pub deep: f64,
    pub overflow: f64,
    pub mouth: f64,
    supply: f64,
}
impl Law {
    pub fn new(
        cap: f64,
        turnover: f64,
        local: f64,
        rate: f64,
        downstream: Option<usize>,
        steps: usize,
    ) -> Self {
        let total = rate + turnover.recip();
        let decay = total / steps as f64;
        Self {
            cap,
            decay,
            drained: -(-decay).exp_m1(),
            transferred: rate / total,
            local,
            downstream,
        }
    }
    // Solve dS/dt = input - k S for uniform input. At capacity the
    // outflow is k C and all further excess returns to surface water.
    pub fn advance(self, s: f64, input: f64) -> (f64, f64, f64) {
        let change = (input / self.decay - s) * self.drained;
        if input <= self.decay * self.cap || change <= self.cap - s {
            let loss = s * self.drained + input * (1. - self.drained / self.decay);
            ((s + change).clamp(0., self.cap), loss, 0.)
        } else {
            let excess = input - self.decay * self.cap;
            let fill = ((self.cap - s) * self.decay / excess).ln_1p() / self.decay;
            let spill = excess * (1. - fill).clamp(0., 1.);
            (self.cap, (input - (self.cap - s) - spill).max(0.), spill)
        }
    }
}
pub fn sweep(laws: &[Law], days: &mut [Day], steps: usize) {
    for _ in 0..steps {
        for (i, &law) in laws.iter().enumerate() {
            let d = &mut days[i];
            let input = std::mem::take(&mut d.supply);
            let (water, loss, spill) = law.advance(d.water, input);
            d.incoming += input;
            d.water = water;
            d.overflow += spill;
            let sent = loss * law.transferred;
            let ordinary = loss - sent;
            d.spring += ordinary * law.local;
            d.deep += ordinary * (1. - law.local);
            if let Some(j) = law.downstream {
                d.outgoing += sent;
                days[j].supply += sent;
            } else {
                // Daylight before terminal MC4, never below the gauge.
                d.mouth += sent;
            }
        }
    }
}
