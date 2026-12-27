use std::cell::RefCell;

#[derive(Default)]
struct Station {
    soil: RefCell<soil::Batch>,
    arrivals: RefCell<Vec<wave::Arrival>>,
}

// The local driver polls once per OFE and hour, then once to close the day.
async fn barrier() {
    let mut first = true;
    std::future::poll_fn(|_| {
        if std::mem::take(&mut first) {
            std::task::Poll::Pending
        } else {
            std::task::Poll::Ready(())
        }
    }).await
}

async fn exchange(
    station: &Station, c: &mut soil::Column, supply: Depth, area: Depth,
    day: Option<(i32,i32,usize)>, h: usize
) -> Depth {
    station.soil.replace(c.submit(supply,area));
    barrier().await;
    let b = station.soil.borrow();
    if let Some((y,j,i)) = day {
        eprint!("W,{y},{j},{i},{h},{area},{},{}",supply+b.incoming/area,b.incoming);
        for l in &c.layers {
            eprint!(",{},{},{},{},{}", l.st,l.ice,l.fc,l.threshold,l.ul);
        }
        eprintln!();
        eprint!("K,{y},{j},{i},{h},{supply}");
        for (k,l) in c.layers.iter().enumerate(){
            eprint!(",{},{},{},{},{},{}",l.st,l.dz,c.contact_k(k),l.lateral_k,l.hk,l.ks);
        }
        eprintln!();
    }
    let seepage = c.settle(&b);
    if let Some((y,j,i)) = day {
        eprint!("P,{y},{j},{i},{h},{seepage}");
        for l in &c.layers { eprint!(",{}",l.st); }
        eprintln!();
    }
    seepage
}

fn record(day: Option<(i32,i32,usize)>, h:usize, c:&soil::Column, draw:&[f64;10], flux:(Depth, Depth, Depth)) {
    if let Some((y,j,i))=day {
        eprint!("F,{y},{j},{i},{h},{},{}",flux.0,flux.1);
        for (l,x) in c.layers.iter().zip(draw) {eprint!(",{},{x}",l.st);}
        eprintln!();
    }
}

fn send_return(outlet:&RefCell<Vec<wave::Arrival>>,h:usize,return_m3:f64) {
    if return_m3>0. {
        outlet.borrow_mut().push(wave::Arrival{
            at_s:(h+1) as f64*hourly::HOUR,direct_m3:0.,return_m3
        });
    }
}
