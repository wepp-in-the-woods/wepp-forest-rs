"""Independent frozen-rate integration at the Cedar 741 deposition exit."""

from math import expm1

# OFE 4, segment 2. The WEPP equations use normalized distance and load.
start, stop = 0.13777807611234957, 0.209
inlet = 0.08028548761523929
k = 7.643149279945214e-5
a, b, c = -1829.2495758879202, 863.0041833380537, 966.2453926068296


def capacity(x):
    return k * (a * x * x + b * x + c)


def relaxation(x):
    shear = (a * x * x + 864.3959435144113 * x + 966.9805475445252) ** 0.666667
    dc = 240.8497069501661 * max(shear - 100.53555110730949, 0)
    return capacity(x) / dc


def advance(end, n):
    # Use an exponential update toward C(mid). Every step is a convex combination.
    g = inlet
    h = (end - start) / n
    for i in range(n):
        x = start + (i + 0.5) * h
        g += (capacity(x) - g) * -expm1(-h / relaxation(x))
        assert inlet <= g <= capacity(x)
    return g


assert __debug__ and capacity(start) == inlet and 2 * a * stop + b > 0
print("first station step / relaxation length", (0.14 - start) / relaxation(start))
for end in (0.1381020665566885, 0.14, stop):
    print(end, capacity(end), [advance(end, 2**k) for k in (12, 16, 20)])
