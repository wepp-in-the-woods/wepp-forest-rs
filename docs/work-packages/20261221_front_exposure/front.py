"""Exact dry shock and fan. Integrate above-critical width and excess shear."""

import itertools
import math


class Rill:
    # Same physical inputs as erosion_operands.rs. Invert the hydraulic
    # radius directly, independent of Forest's depth fixed point.
    def __init__(self, law, slope):
        self.width = law["width_m"]
        friction = 1.11 + 4.5 * law["cover"] ** 1.5544
        if law["height_max_m"] > 0:
            friction += law["height_m"] / law["height_max_m"] * law["live"]
        self.shear_scale = 9807 * math.sin(math.atan(slope)) * 1.11 / friction
        self.flow_scale = (
            math.sqrt(8 * 9.807 * slope / friction)
            * law["plane_width_m"]
            / law["spacing_m"]
        )

    def flow(self, tau):
        radius = tau / self.shear_scale
        assert 0 <= radius < self.width / 2
        return self.flow_scale * self.width**2 * radius**1.5 / (self.width - 2 * radius)

    def stress(self, flow):
        low, high = 0.0, self.shear_scale * self.width / 2
        while math.nextafter(low, high) < high:
            mid = (low + high) / 2
            if self.flow(mid) > flow:
                high = mid
            else:
                low = mid
        return low


def integrate(f, left, right, panels):
    # Composite Simpson on one smooth piece. Compare successive refinements.
    assert panels % 2 == 0
    width = (right - left) / panels
    return (
        width
        / 3
        * (
            f(left)
            + f(right)
            + math.fsum(
                (4 if i % 2 else 2) * f(left + i * width) for i in range(1, panels)
            )
        )
    )


def section(a, law, root, left, right, duration, panels):
    length = a["length_m"]
    volume = a["volume_m3"]
    width = a["area_m2"] / length
    alpha = a["alpha"]
    tc = a["critical_Pa"]
    q = volume / duration
    velocity = (alpha**2 * q / width) ** (1 / 3)
    # At x_star the trailing fan catches the initially constant shock.
    star = 3 * velocity * duration

    def arrival(x):
        if x <= star:
            return x / velocity
        return duration + 2 * duration * (x / star) ** 1.5

    assert math.isclose(arrival(star), 3 * duration)
    assert arrival(length) < 600
    law_at_slope = Rill(law, root["slope"])
    threshold = law_at_slope.flow(tc)
    weight = width * law["width_m"] / law["spacing_m"]

    def exposure(qc):
        if qc >= q:
            return 0.0
        limit = (q / qc) ** (1 / 3)
        assert duration + 2 * limit * length / (3 * velocity) < 600

        # Last above-critical point lies at x_star times limit squared.
        def primitive(x):
            z = min(x / star, limit**2)
            if z <= 1:
                return z + (limit - 1.5) * z * z
            return limit * z * z - 0.8 * z**2.5 + 0.3

        return weight * duration * star * (primitive(right) - primitive(left))

    reference = exposure(threshold)
    # Also check with the actual last subcritical discharge from SHEARS.
    iterative = exposure(root["below_m3_s"])

    # Independently change variables to fan age u=3v(t-T)/(2x).
    # At fixed u the wave occupies x <= x_star u². Integrate x first.
    def integral():
        stop = (q / threshold) ** (1 / 3)
        if stop <= 1:
            return 0.0, 0.0
        b = min(star, right)
        plateau = (
            duration * (b - left) * (1 - (b + left) / (2 * star)) if b > left else 0.0
        )
        stress = law_at_slope.stress
        area = plateau
        potential = plateau * (stress(q) - tc)

        def span(u):
            return max(0.0, min(star * u * u, right) ** 2 - left**2) / (3 * velocity)

        cuts = sorted(
            {1.0, stop}
            | {math.sqrt(x / star) for x in (left, right) if star < x < star * stop**2}
        )
        for lo, hi in itertools.pairwise(cuts):
            if span(hi) == 0:
                continue
            area += integrate(span, lo, hi, panels)
            potential += integrate(
                lambda u: span(u) * max(0.0, stress(q / u**3) - tc), lo, hi, panels
            )
        return area * weight, potential * weight * law["kr"]

    area, free = integral()
    return {
        "arrival_s": arrival(right),
        "catch_m": star,
        "critical_m3_s": threshold,
        "reference_m2_s": reference,
        "iterative_m2_s": iterative,
        "quadrature_m2_s": area,
        "reference_potential_kg": free,
    }


def sample(a, law, slope, duration, n, hz, index):
    """Mean exact discharge on each numerical face interval in one section."""
    length = a["length_m"]
    volume = a["volume_m3"]
    width = a["area_m2"] / length
    velocity = (a["alpha"] ** 2 * volume / (duration * width)) ** (1 / 3)
    rill = Rill(law, slope)
    critical = a["critical_Pa"]
    threshold = rill.flow(critical)
    q0 = volume / duration
    if threshold >= q0:
        return 0.0, 0.0
    ratio = (q0 / threshold) ** (1 / 3)
    width_area = a["area_m2"] / n * law["width_m"] / law["spacing_m"]
    breaks = [a["slot_s"] * m for m in (1 / 16, 1 / 8, 1 / 4, 1 / 2, 1, 2)]
    exposure = 0.0
    potential = 0.0
    for j in range((index - 1) * (n // 20) + 1, index * (n // 20) + 1):
        x = j * length / n
        # The plateau ends at T+b. Once the fan reaches the front,
        # find arrival from the volume of the remaining fan.
        b = 2 * x / (3 * velocity)
        arrival = (
            x / velocity
            if b <= 2 * duration
            else duration + math.sqrt(b**3 / (2 * duration))
        )
        finish = duration + b * ratio
        if finish <= arrival:
            continue
        start = math.floor(arrival * hz)
        stop = math.ceil(finish * hz)
        edges = [k / hz for k in range(start, stop + 1)]
        edges.extend(t for t in breaks if start / hz < t < stop / hz)
        edges.sort()
        for left, right in itertools.pairwise(edges):
            dt = right - left
            if dt == 0 or right <= arrival or left >= finish:
                continue
            wet = max(left, arrival)
            seconds = max(0.0, min(right, duration + b) - wet)
            # Normalize the fan integral by q0, factoring the difference
            # of inverse squares to avoid cancellation on fine clocks.
            u = max(wet - duration, b)
            v = right - duration
            if v > u:
                seconds += b**3 * (v - u) * (v + u) / (2 * (u * v) ** 2)
            flow = q0 * seconds / dt
            if flow > threshold:
                exposure += width_area * dt
                potential += (
                    width_area * dt * law["kr"] * (rill.stress(flow) - critical)
                )
    return exposure, potential
