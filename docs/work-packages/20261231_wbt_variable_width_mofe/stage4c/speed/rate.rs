    // On a wet front the initial and final rates can already agree.
    if front > 0. {
        let upper = g * (1. + suction / front);
        let lower = g * (1. + suction / (front + upper));
        if lower >= limit {
            return limit;
        }
        if upper - lower <= REL * lower {
            return (0.5 * (upper + lower)).min(limit);
        }
    }
