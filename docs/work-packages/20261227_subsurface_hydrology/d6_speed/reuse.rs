                // Plane, dt, rain and dry status are fixed for this step.
                // Ponded is overwritten from closing stocks, never read by
                // Ponding::step. Compare all other inputs bit for bit.
                let key = [
                    cell.front_m.to_bits(),
                    cell.retained_m.to_bits(),
                    cell.mobile_m.to_bits(),
                    space.to_bits(),
                    incoming.to_bits(),
                ];
                if let Some((prior, close, remaining, face, f)) = &cache
                    && key == *prior
                {
                    *cell = *close;
                    *space = *remaining;
                    *strip = *face;
                    sum.entry += f[0];
                    sum.excess += f[1];
                    sum.reinfiltration += f[2];
                    sum.capture += f[3];
                    incoming = face.out;
                    continue;
                }
