"""Independent check on H180's final falling capacity segment, first held minute."""

from decimal import Decimal as D
from decimal import getcontext

getcontext().prec = 60
k = D("0.6775177978124883")
tc = D("0.0059678084541898")
ratio = D("0.9551070672770641") / (
    D("0.1367807931552736") - D("1.996188255195397") + D("2.011896851338894")
)
r = 1 / (ratio * tc / D("0.04152738411408427") * k / D("1.3145404543887127") - 1)
a = D("4.243294363785667")
load = D("0.41297819165205224")
q = D("-8163971.868085609")
scale = 60 * tc * D("0.26435816287994385")


def capacity(x):
    return k * a * (1 - x) * (x + r) / (1 + r)


def rate(x, L):
    return -100000 * (capacity(x) - L) / (x + q)


lo, hi = D("0.6337"), D(1)
for _ in range(192):
    mid = (lo + hi) / 2
    if capacity(mid) > load:
        lo = mid
    else:
        hi = mid
print("last segment crossing", hi)
for n in [16, 64, 256, 1024]:
    y = load
    dx = (1 - hi) / n
    for j in range(n):
        x = hi + j * dx
        k1 = dx * rate(x, y)
        k2 = dx * rate(x + dx / 2, y + k1 / 2)
        k3 = dx * rate(x + dx / 2, y + k2 / 2)
        k4 = dx * rate(x + dx, y + k3)
        y += (k1 + 2 * k2 + 2 * k3 + k4) / 6
    print(
        f"{n} steps deposition {(load - y) * scale:.18e} export {y * scale:.18e} kg/m"
    )
