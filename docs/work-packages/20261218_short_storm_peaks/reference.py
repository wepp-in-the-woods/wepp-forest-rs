"""Cold, linearized reach with a unit boundary pulse between 600 and 720 s."""
from math import asinh, erfc, exp, sqrt, ulp


def reference():
    length, slope, roughness, focus = 894., .03, .04, .7 * 19.99 / 8
    q = .5  # Half the imposed 1 m³/s crest at the reach head.

    def rating(y):
        a = 8/3 * sqrt(focus) * y**1.5
        p = 2 * (sqrt(y*(y+focus)) + focus*asinh(sqrt(y/focus)))
        return a, a * (a/p)**(2/3) * sqrt(slope) / roughness

    lo, hi = 0., 1.
    assert rating(hi)[1] > q
    while hi - lo > ulp(hi):
        y = (lo + hi) / 2
        if rating(y)[1] < q:
            lo = y
        else:
            hi = y

    # Centered differences for dQ/dA and dA/dy. Balance second-order
    # truncation with floating-point cancellation in each difference.
    h = hi * ulp(1.)**(1/3)
    a0, q0 = rating(hi-h)
    a1, q1 = rating(hi+h)
    c = (q1-q0)/(a1-a0)
    width = (a1-a0)/(2*h)
    diffusion = q/(2*width*slope)

    def front(t):
        if t <= 0:
            return 0.
        scale = sqrt(4*diffusion*t)
        return (erfc((length-c*t)/scale)
                + exp(c*length/diffusion)*erfc((length+c*t)/scale)) / 2

    # Search to the nearest second. The impulse response is unimodal,
    # decreasing beyond L/c, so both edges have passed the mode by then.
    peak, time = max((front(t-600)-front(t-720), t)
                     for t in range(600, 722 + int(length/c)))
    return dict(peak_m3_s=peak, peak_s=time, centroid_s=660+length/c, volume_m3=120,
                speed_m_s=c, diffusivity_m2_s=diffusion)


if __name__ == "__main__":
    print(reference())
