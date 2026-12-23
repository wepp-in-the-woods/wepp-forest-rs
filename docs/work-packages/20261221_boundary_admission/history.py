"""Compare all accepted section crossings with the cumulative analytical wave."""

import math
import struct

# Only the standalone plot uses condensed histories. All scores use all steps.
PLOT_SECTIONS = (1, 8, 9, 20)
EDGES = [i / 2 for i in range(241)] + list(range(125, 601, 5))
RECORD = struct.Struct("<21d")


def cumulative(t, arrival, duration, volume, coefficient):
    if t <= arrival:
        return 0.0
    # At plateau rate, cumulative outflow grows linearly from arrival.
    # Once in the fan, subtract its integrated upstream storage from V.
    if t <= duration + coefficient[0]:
        return volume * ((t - arrival) / duration)
    return volume - coefficient[1] / (t - duration) ** 2


def condensed(times, masses):
    """Rebin interval means for display, conserving the complete integral."""
    j = 0
    bins = [0.0] * (len(EDGES) - 1)
    for i, mass in enumerate(masses):
        a, b = times[i], times[i + 1]
        q = mass / (b - a)
        while EDGES[j + 1] < b:
            bins[j] += (EDGES[j + 1] - a) * q
            j += 1
            a = EDGES[j]
        bins[j] += (b - a) * q
    assert abs(sum(bins) - sum(masses)) <= 1e-7 * sum(masses)
    # Microlitres/s keep the local HTML compact. Preserve f64 in all audits.
    return [round(1e9 * v / (EDGES[i + 1] - EDGES[i])) for i, v in enumerate(bins)]


def inspect(job):
    key, path, a, duration = job
    label, mode, n, clock = key
    volume = a["volume_m3"]
    length = a["length_m"]
    width = a["area_m2"] / length
    alpha = a["alpha"]
    velocity = (alpha**2 * volume / (duration * width)) ** (1 / 3)
    if mode == "pulse":
        duration = 0.0
    data = list(zip(*RECORD.iter_unpack(path.read_bytes()), strict=True))
    times = (0.0, *data[0])
    assert times[-1] == 600.0 and len(data) == 21
    nominal = times[1]
    if clock == 64:
        assert nominal == 1 / 64
    else:
        courant = 1.5 * velocity * nominal / (length / n)
        assert abs(courant - clock / 1000) < 16 * math.ulp(1.0)
        assert duration in times
        expected = [
            k * nominal for k in range(1, math.ceil(600 / nominal)) if k * nominal < 600
        ]
        assert times == tuple(sorted({0.0, duration, 600.0, *expected}))
    intervals = [t - times[i] for i, t in enumerate(data[0])]
    assert min(intervals) > 0.0
    output = []
    plots = {}
    for j, masses in enumerate(data[1:], 1):
        x = length * j / 20
        k = 4 * width * x**3 / (27 * alpha**2)
        b = 2 * x / (3 * velocity)
        front = x / velocity if b <= 2 * duration else duration + math.sqrt(k / volume)
        assert front < 600.0
        theory = (b if duration else 0.0, k)
        previous = error = early = lag = peak = exact_peak = 0.0
        before = 0.0
        peak_at = exact_at = 0.0
        for i, m in enumerate(masses):
            end = times[i + 1]
            dt = intervals[i]
            assert math.isfinite(m) and m >= 0.0
            ref = cumulative(end, front, duration, volume, theory)
            delta = ref - previous
            assert delta >= 0.0
            previous = ref
            error += abs(m - delta)
            early += max(m - delta, 0.0)
            lag += max(delta - m, 0.0)
            # Count only complete intervals before the front.
            if end <= front:
                before += m
            if m / dt > peak:
                peak = m / dt
                peak_at = end
            if delta / dt > exact_peak:
                exact_peak = delta / dt
                exact_at = end
        integrated = math.fsum(masses)
        assert abs(integrated - ref - (early - lag)) <= 1e-7 * volume
        if (
            mode == "all"
            or (mode == "section" and j == 1)
            or (mode == "first" and j == 1 and n == 20)
        ):
            assert error <= 1e-7 * volume, (key, j, error)
        output.append(
            {
                "steps": len(masses),
                "nominal_s": nominal,
                "exact_front_s": front,
                "prefront_m3": before,
                "q_peak_m3_s": peak,
                "q_peak_end_s": peak_at,
                "exact_peak_m3_s": exact_peak,
                "exact_peak_end_s": exact_at,
                "history_m3": integrated,
                "exact_m3": ref,
                "L1_m3": error,
                "L1_over_V": error / volume,
            }
        )
        if clock != 64 and label != "clear" and mode != "point" and j in PLOT_SECTIONS:
            plots[j] = condensed(times, masses)
    return key, output, plots
