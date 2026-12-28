// Private binary interchange between two scratch builds of the same D6 sources.
#[derive(serde::Deserialize, serde::Serialize, Clone)]
enum Weather {
    Rain(f32, Vec<(f32, f32)>),
    Melt(Bins),
}

impl Weather {
    fn borrow(&self) -> Forcing<'_> {
        match self {
            Self::Rain(start, rows) => Forcing::Rain(*start, rows),
            Self::Melt(rates) => Forcing::MeltRates(rates),
        }
    }
}

#[derive(serde::Deserialize, serde::Serialize, Clone)]
struct Exchange {
    entry: f64,
    reply: f64,
    closing: Wave,
    remaining: Vec<f64>,
    steps: usize,
    sent: usize,
    accepted_m3: f64,
}

#[derive(serde::Deserialize, serde::Serialize, Clone)]
struct Tape {
    id: (i32, i32, usize),
    opening: Wave,
    plane: Plane,
    area: f64,
    storage: f64,
    forcing: Weather,
    net: f64,
    carry: Arrival,
    inboxes: Vec<Vec<Arrival>>,
    hours: Vec<Exchange>,
}

fn selected(year: i32, day: i32) -> bool {
    matches!(
        (year, day),
        (1980, 1)
            | (1994, 298..=301)
            | (1996, 366)
            | (1997, 1..=3 | 60..=62)
            | (1999, 54..=56 | 328..=330)
            | (2002, 24..=26)
    )
}
