            // Surface routing reads yesterday's soil and a same-day upstream return prediction.
            let arriving = transfer.hourly_return_volume;
            transfer.length = effective;
            transfer.surface_volume = storm_volume + guess.iter().sum::<f32>() * length;
            transfer.storm_volume = storm_volume;
            transfer.direct_m2 = partition
                .as_ref()
                .unwrap()
                .direct
                .map(|x| x * f64::from(length));
            transfer.hourly_return_volume = guess.map(|x| x * area);
            early.replace(std::mem::take(transfer));
            let substeps = 24;
            for hour in 0..substeps {
                let hour_input = if fin < 0. {
                    ((f64::from(fin) + funded) / 24.
                        + (1. - return_fraction) * f64::from(arriving[hour]) / f64::from(area))
                        as Depth
                } else {
                    partition.as_ref().unwrap().soil[hour] as Depth + arriving[hour] / area
                };
                let opening_soil = column.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
                column.prepare_hour(gradient, length);
                station.replace(column.submit(hour_input, f64::from(area)));
                barrier().await;
                let batch = station.borrow();
                let (incoming, outgoing, basal) =
                    (batch.incoming, batch.total.iter().sum::<f64>(), batch.deep);
                deep += column.settle(&batch);
                let pre_et = column.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
