            if channel_id == channels.len() {
                let mut s = format!("ENDPOINT {} {} {}", d.year, j, element);
                for q in &out {
                    s.push(' ');
                    s.push_str(&q.to_string());
                }
                eprintln!("{s}");
            }
