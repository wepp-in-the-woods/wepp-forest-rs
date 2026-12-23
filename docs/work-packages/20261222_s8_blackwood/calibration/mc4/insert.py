"""Add a read-only capture in the scratch working directory."""

from pathlib import Path

p = Path("src/channel.rs")
s = p.read_text()
needle = "        let (out, volume, delta) =\n            state"
assert s.count(needle) == 1
s = s.replace(needle, Path(__file__).with_name("snapshot.rs").read_text() + needle)
needle = "        let peak = out.iter().copied().fold(0., f32::max);"
assert s.count(needle) == 1
p.write_text(
    s.replace(
        needle,
        """
        if !window.is_empty() {
            let mut bytes = Vec::new();
            for v in out { bytes.extend_from_slice(&v.to_le_bytes()); }
            bytes.extend_from_slice(&state.reach.storage.to_le_bytes());
            let mut file = fs::OpenOptions::new().append(true).open(format!("snap/{window}-{index}"))?;
            file.write_all(&bytes)?;
        }
"""
        + needle,
    )
)
