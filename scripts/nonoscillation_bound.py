"""Exact non-oscillation boundary of the sampled delay-governor loop (manuscript R2, Table 3).

Loop (one axis, away from dead band and speed cap):
    x[m+1] = x[m] - (k T / n) * sum_{i=0}^{n-1} x[m-d-i],   d = delta / T
All solutions are non-oscillatory iff the characteristic equation
    F(lam) = lam - 1 + (k T / n) * sum_i lam^-(d+i) = 0
has a root in (0, 1) (Gyori & Ladas 1991).  k* is found by bisection and compared with
three candidate gains 1/(e*delta_eff).

    python scripts/nonoscillation_bound.py
"""
import numpy as np


def has_root(p, d, n):
    lam = np.linspace(1e-4, 1 - 1e-9, 200001)
    with np.errstate(over="ignore"):
        F = (lam - 1) + (p / n) * sum(lam ** (-(d + i)) for i in range(n))
    return bool((F <= 0).any())


def p_star(d, n):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if has_root(m, d, n) else (lo, m)
    return lo


def main():
    print("d=delta/T  n   k*T      used:(d+n/2)  (d+(n-1)/2)  (d+n-1+1/2)   [ratio to k*, <=1 non-oscillatory]")
    for d in (2, 3, 6, 12, 18):
        for n in sorted({1, 2, 3, max(1, d // 2), d}):
            ps = p_star(d, n)
            r = [1 / (np.e * x) / ps for x in (d + n / 2, d + (n - 1) / 2, d + (n - 1) + 0.5)]
            print(f"{d:6d} {n:4d}  {ps:.5f}   {r[0]:.4f}       {r[1]:.4f}       {r[2]:.4f}")
    worst = max(1 / (np.e * (d + 0.5)) / p_star(d, 1) for d in range(1, 101))
    print("n = 1, d = 1..100: max ratio of 1/(e(d+1/2)) to k*T =", round(worst, 6))


if __name__ == "__main__":
    main()
