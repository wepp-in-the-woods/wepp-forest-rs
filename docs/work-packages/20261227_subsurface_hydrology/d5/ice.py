"""Bound new liquid against available pore space even on dry hours."""


def guard(soil, replace):
    text = soil.read_text()
    text = replace(
        text,
        "    early: [Depth;10],",
        "    early: [Depth;10],\n    opening: [Depth;10],",
    )
    text = replace(
        text,
        "            early: [0.;10],",
        "            early: [0.;10],\n            opening:[0.;10],",
    )
    text = replace(
        text,
        "state[i] = f64::from(l.st);",
        "state[i] = f64::from(l.st);\n            self.opening[i]=l.st;",
    )
    text = replace(
        text,
        """let limit = if input > 1e-6 {
                (layer.ul as Depth - layer.ice).max(0.)
            } else {
                layer.ul as Depth
            };""",
        """let pore=(layer.ul as Depth-layer.ice).max(0.);
            let limit=if input>1e-6 { pore } else {
                // Preserve any inherited dry-hour excess up to the original
                // liquid limit. Do not let a new credit enlarge it.
                pore.max(self.opening[i]).min(layer.ul as Depth)
            };""",
    )
    soil.write_text(text)
