"""Stop a scratch copy on the first hour of 485. Reset before each comparison."""


def instrument(driver, change):
    change(
        driver,
        "let route = move |state: &mut PlaneState,",
        """let source = &profile;
        let route = move |state: &mut PlaneState,""",
    )
    old = "deep += column.percolate(supply as Depth + lateral_in[h] / area as Depth)?;"
    change(
        driver,
        old,
        """if distributed && index==0 && h==0 {
                    assert_eq!((d.year,julian),(2000,1));
                    assert!(phase.pipe.is_none());
                    // Exact recorded H02 supply. Give both kernels the same
                    // donor vector and hydraulic parameters for each update.
                    let amount=0.00266914046369493_f32;
                    let mut legacy=crate::continuous::soil::Column::new(source,index,true).unwrap();
                    legacy.layers=column.layers.iter().map(|l|l.report()).collect();
                    for (l,r) in column.layers.iter_mut().zip(&legacy.layers) {
                        assert_eq!(f64::from(l.st),f64::from(r.st));
                        assert_eq!(f64::from(l.ice),f64::from(r.ice));
                    }
                    let stock=crate::continuous::soil::stock;
                    let before=stock(&legacy);
                    assert_eq!(before,soil::stock(column));
                    let left=legacy.percolate(amount)?;
                    let right=column.percolate(amount as Depth)?;
                    eprintln!("PAIR485 percolate {} {} {} {} {} {}",before,f64::from(amount),f64::from(left),stock(&legacy),f64::from(right),soil::stock(column));
                    for (l,r) in column.layers.iter_mut().zip(&legacy.layers) { l.st=r.st as Depth; }
                    let before=stock(&legacy);
                    assert_eq!(before,soil::stock(column));
                    let a=legacy.drain_hourly(amount,gradient,length,None);
                    let b=column.drain_hourly(amount as Depth,gradient,length,None);
                    assert!(a.1==0. && a.2==0. && b.1==0. && b.2==0.);
                    eprintln!("PAIR485 lateral {} 0 {} {} {} {}",before,f64::from(a.0),stock(&legacy),f64::from(b.0),soil::stock(column));
                    std::process::exit(0);
                }
                """
        + old,
    )


if __name__ == "__main__":
    import sys
    from math import fsum

    lines = [line.split() for line in sys.stdin if line.startswith("PAIR485 ")]
    assert len(lines) == 2
    print(
        "process,opening_m,supply_m,parent_flux_m,parent_closing_m,candidate_flux_m,candidate_closing_m,parent_error_m,candidate_error_m"
    )
    for _, key, *data in lines:
        a, x, l, b, r, c = map(float, data)
        left = fsum([a, x, -l, -b])
        right = fsum([a, x, -r, -c])
        assert abs(right) <= len(data) * 2**-52 * a < abs(left)
        print(key, *data, left, right, sep=",")
