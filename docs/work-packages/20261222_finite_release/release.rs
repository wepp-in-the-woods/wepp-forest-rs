// One opportunity per accepted flowing contact. The rate is the
// untouched site's test scale even when its parent is made inert.
struct ReleaseContact<'a> {
    rule: Rule,
    kr: f64,
    stock: &'a mut Load,
    recovered: &'a mut Load,
    released: &'a mut f64,
}

// Integrate until a donor empties or its class fills, then remove
// that share from the active set. Each pass retires at least one
// class or finishes the contact. Inert beds consume potential (kg).
// With an erodible parent the full W06 increment is already known.
fn resolved(
    stock: Classes,
    opening: Classes,
    cap: f64,
    s: Classes,
    potential: f64,
    parent: f64,
    parent_mix: Classes,
) -> Classes {
    let mut room: Classes = std::array::from_fn(|k| (cap * s[k] - opening[k]).max(0.));
    let mut active: [bool; 5] = std::array::from_fn(|k| s[k] > 0. && stock[k] > 0. && room[k] > 0.);
    let mut recovered = [0.; 5];
    let mut spare = cap - total(opening);
    let mut left = if parent > 0. { parent } else { potential };
    while spare > 0. && left > 0. {
        let a = total(std::array::from_fn(|k| if active[k] { s[k] } else { 0. }));
        if a == 0. {
            break;
        }
        let fresh = if parent > 0. { (1. - a).max(0.) } else { 0. };
        let possible = if parent > 0. {
            left
        } else {
            spare * -(-a * left / cap).exp_m1() / a
        };
        let limits: Classes = std::array::from_fn(|k| {
            if active[k] {
                ((stock[k] - recovered[k]) / s[k]).min(room[k] / (s[k] + fresh * parent_mix[k]))
            } else {
                f64::INFINITY
            }
        });
        let step = limits.into_iter().fold(possible, f64::min);
        for k in 0..5 {
            if active[k] {
                recovered[k] = (recovered[k] + s[k] * step).min(stock[k]);
                room[k] = (room[k] - (s[k] + fresh * parent_mix[k]) * step).max(0.);
                if limits[k] <= step {
                    active[k] = false;
                }
            }
        }
        if step == possible {
            break;
        }
        if parent > 0. {
            left -= step;
            spare -= step;
        } else {
            let fraction = (a * step / spare).min(1.);
            left += cap * (-fraction).ln_1p() / a;
            spare -= a * step;
        }
    }
    std::array::from_fn(|k| share(recovered[k], stock[k]))
}

fn request(
    rule: Rule,
    stock: Classes,
    opening: Classes,
    capacity: f64,
    shares: Classes,
    potential: f64,
) -> Classes {
    let spare = capacity - total(opening);
    let supply = total(stock);
    if spare <= 0. || supply == 0. || potential <= 0. || rule == Rule::Retain {
        return [0.; 5];
    }
    let finite = spare * -(-potential / capacity).exp_m1();
    match rule {
        Rule::Instant => [(spare / supply).min(1.); 5],
        Rule::Finite => [(finite / supply).min(1.); 5],
        Rule::Clipped => std::array::from_fn(|k| {
            let room = (capacity * shares[k] - opening[k]).max(0.);
            share(stock[k].min(room).min(shares[k] * finite), stock[k])
        }),
        _ => unreachable!(),
    }
}

impl ReleaseContact<'_> {
    fn exchange(
        self,
        suspension: &mut Load,
        capacity: f64,
        shares: Classes,
        potential: f64,
        parent: f64,
        parent_mix: Classes,
    ) -> f64 {
        if self.stock.0.is_empty() || potential <= 0. {
            return parent;
        }
        let opening = suspension.classes();
        let spare = capacity - total(opening);
        if spare <= 0. {
            return parent;
        }
        let fractions = if self.rule == Rule::Class {
            resolved(
                self.stock.classes(),
                opening,
                capacity,
                shares,
                potential,
                parent,
                parent_mix,
            )
        } else {
            request(
                self.rule,
                self.stock.classes(),
                opening,
                capacity,
                shares,
                potential,
            )
        };
        let supply = mass(self.stock);
        let take = self.stock.withdraw(fractions);
        let amount = mass(&take);
        // Finite variants pay for recovery from the one W06 request.
        // Instant is a diagnostic that fills first. Parent then relaxes
        // against the remaining space for the same contact duration.
        let fresh = if self.rule == Rule::Instant {
            parent * (1. - supply / spare).max(0.)
        } else if self.rule == Rule::Finite {
            (parent - supply).max(0.)
        } else {
            (parent - amount).max(0.)
        };
        assert!(amount + fresh <= spare * (1. + 32. * f64::EPSILON));
        if self.rule != Rule::Instant {
            assert!(amount + fresh <= potential * (1. + 32. * f64::EPSILON));
        }
        *self.released += amount;
        self.recovered.mix(&take);
        suspension.mix(&take);
        fresh
    }
}
