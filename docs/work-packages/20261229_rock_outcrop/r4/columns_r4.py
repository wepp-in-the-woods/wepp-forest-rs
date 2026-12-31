"""Daily volumes, end stocks (m³), and masses (kg) in the hill-to-router audit."""

ARMS = ("A", "B", "M", "D0", "D1")
LOC = [
    "liquid",
    "net",
    "rock",
    "intake",
    "reinfil",
    "excess",
    "runon",
    "incoming",
    "cut",
    "pore",
    "et",
    "start",
    "end",
    "ice",
    "snow",
    "film",
    "transit",
    "thaw",
]
TOE = ["surface", "lateral", "recharge", "detachment", "deposition", "sediment"]
FIELDS = LOC + TOE + ["wire_surface", "wire_lateral", "wire_kg"]
