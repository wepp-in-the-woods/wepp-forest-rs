// Mineral bookkeeping only. Use the same Source, Load and class withdrawals
// as the distributed chemistry exchange. Never feed this trace back to ROUTE.
fn transfer(dst: &mut Link, load: &Load, fraction: f64) {
    for &(key, x) in &load.0 {
        dst.origins.insert(key, x.map(|m| m * fraction));
    }
}
#[allow(clippy::too_many_arguments)]
fn account(
    source: Source,
    incoming: &Load,
    scale: f64,
    theta: f64,
    mut start: f64,
    end: f64,
    dry: bool,
    det: f64,
    frac: Classes,
    fidel: Classes,
    regions: &[[f64; 9]],
    bed: &mut Classes,
) -> Load {
    let mut stock = incoming.clone();
    let mut deposit = Load::default();
    let local = |rill: f64, splash: f64| -> Classes {
        std::array::from_fn(|k| rill * frac[k] + splash * fidel[k])
    };
    if dry {
        // PARAM suppresses theta here. Every grain stops on this OFE.
        assert_eq!((theta, end), (0., 0.));
        stock.insert(source, local(det, 0.));
        deposit = std::mem::take(&mut stock);
    } else {
        let mut top = 0.;
        for &[x, y, ldtop, ldbot, a, b, c, d, e] in regions {
            let rill = (ldtop - start - theta * (x - top)).max(0.);
            stock.insert(source, local(rill * scale, theta * (y - top) * scale));
            let supply = stock.classes();
            let bottom = [a, b, c, d, e].map(|v| v * ldbot * scale);
            // Withdraw the survivors directly. Subtracting a nearly
            // complete deposit from the supply loses the small transfer.
            // A class at its supply limit travels in full. Independently
            // check each signed excess against roundoff in the readback.
            let travel = std::array::from_fn(|k| {
                if bottom[k] < supply[k] {
                    bottom[k] / supply[k]
                } else {
                    1.
                }
            });
            let survivors = stock.withdraw(travel);
            deposit.mix(&stock);
            stock = survivors;
            top = y;
            start = ldbot;
        }
        let splash = theta * (1. - top);
        stock.insert(
            source,
            local((end - start - splash).max(0.) * scale, splash * scale),
        );
    }
    add(bed, deposit.classes());
    for (kind, load) in [("IN", incoming), ("BED", &deposit), ("OUT", &stock)] {
        for &((ofe, day), x) in &load.0 {
            eprintln!("TAG {kind} {ofe} {day} {:?}", x);
        }
    }
    eprintln!("STOCK {:?}", bed);
    stock
}
