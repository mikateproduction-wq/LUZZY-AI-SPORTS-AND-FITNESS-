from poses import *
from bisect import bisect_right

def piste(*P):
    """Courbe lisse, sans dépassement, qui passe par les points (instant, valeur[, vitesse]). Arrêtée aux extrémités et aux paliers."""
    T, Y, n = [p[0] for p in P], [p[1] for p in P], len(P)
    D = [(Y[i + 1] - Y[i]) / (T[i + 1] - T[i]) for i in range(n - 1)]
    M = [p[2] if len(p) > 2 else 0 if i in (0, n - 1) or D[i - 1] * D[i] <= 0 else 2 * D[i - 1] * D[i] / (D[i - 1] + D[i]) for i, p in enumerate(P)]
    def f(t):
        i = max(0, min(n - 2, bisect_right(T, t) - 1)); h = T[i + 1] - T[i]; u = max(0, min(1, (t - T[i]) / h))
        return Y[i] * (1 + 2 * u) * (1 - u) ** 2 + M[i] * h * u * (1 - u) ** 2 + Y[i + 1] * u * u * (3 - 2 * u) + M[i + 1] * h * u * u * (u - 1)
    return f

def clip(b):
    U = b.u; h = .27 * U; prof = .50 * U; avant = b.foot + b.toe + .012
    bord = avant + .13 * U; Y = bord + .12 * U                        # bord de la boîte, puis chevilles à la réception (pied entier posé)
    ec = b.hipw * 1.22; dx = .085 * U; z0 = b.hip_h(7) - .004; kn = lambda w: (math.tan(math.radians(8)) - .20 * max(0, min(1, w)), 1, .15); g = 9.81
    a, d = 1.36, 1.36 + .42                                           # envol, réception
    zc, ze, zr = z0 * .70, b.hip_h(15, 42) - .028 * U, h + b.hip_h(62)             # hanches : charge, envol, contact sur la boîte
    ve = (zr - ze) / (d - a) + g * (d - a) / 2; vr = ve - g * (d - a)   # vol balistique
    zs = h + b.hip_h(98); ta = d - 2.1 * (zr - zs) / vr                # amorti souple jusqu'au squat
    ye, yr = .10 * U, Y - .13 * U; vy = (yr - ye) / (d - a); F = 6.6
    hz = piste((0, z0), (.22, z0), (.90, zc), (.98, zc), (a, ze, ve), (d, zr, vr), (ta, zs), (ta + .22, zs), (3.10, z0 + h), (3.66, z0 + h), (4.44, z0 + .005 * U), (4.74, z0 - .035), (5.52, z0 - .03), (6.10, z0), (F, z0))
    hy = piste((0, 0), (.22, 0), (.90, -.175 * U), (.98, -.17 * U), (a, ye, vy), (d, yr, vy), (ta, Y - .165 * U), (ta + .22, Y - .165 * U), (3.10, Y), (3.62, Y), (4.44, Y - .19 * U), (4.86, .055 * U), (5.52, 0), (F, 0))
    hx = piste((0, 0), (3.30, 0), (3.66, dx), (4.40, dx), (4.80, -dx), (5.36, -dx), (5.90, 0), (F, 0))
    pi = piste((0, 1), (.22, 1), (.90, 47), (.98, 47), (a, 10), (d, 30), (ta, 41), (ta + .22, 41), (3.10, 1), (3.66, 2), (4.40, 21), (4.95, 7), (5.80, 1), (F, 1))
    # pieds : les deux ensemble pour le saut, puis descente en arrière, le droit d'abord
    env = [(a, 0), (a + .14, .05 * U), (d, Y)]; haut = [(a, 0), (a + .05, ve * .058, ve * 1.15), (a + .20, h + .13 * U), (d, h)]
    ly = piste((0, 0), *env, (4.66, Y), (5.06, .10 * U), (5.40, 0), (F, 0))
    ry = piste((0, 0), *env, (3.68, Y), (4.10, .10 * U), (4.46, 0), (F, 0))
    lz = piste((0, 0), *haut, (4.64, h), (4.86, h + .06 * U), (5.06, h + .03 * U), (5.40, 0), (F, 0))
    rz = piste((0, 0), *haut, (3.66, h), (3.88, h + .06 * U), (4.09, h + .03 * U), (4.46, 0), (F, 0))
    saut = [(0, 0), (1.12, 0), (a, 44), (a + .07, 40), (a + .24, 14), (d - .02, 9), (d + .09, 0)]
    lh = piste(*saut, (4.56, 0), (4.76, 14), (5.40, 16), (5.56, 0), (F, 0))
    rh = piste(*saut, (3.60, 0), (3.80, 14), (4.46, 26), (4.72, 0), (F, 0))
    # bras : en arrière pendant la charge, lancés vers l'avant à l'envol, devant à la réception, le long du corps debout
    bf = piste((0, 7), (.22, 7), (.90, -48), (.98, -48), (a, 96), (a + .16, 118), (d, 108), (ta, 116), (ta + .22, 116), (3.10, 7), (3.62, 7), (4.30, 24), (4.80, 18), (5.70, 7), (F, 7))
    bc = piste((0, 14), (.90, 12), (.98, 14), (1.18, 46), (a + .10, 26), (d, 18), (ta + .22, 16), (3.10, 14), (3.62, 14), (4.30, 40), (4.80, 36), (5.70, 14), (F, 14))
    def f(b, u):
        t = u * F; p = pi(t); w = p * .05
        return Pose(hips=(hx(t), hy(t) + .004, hz(t)), pitch=p, spine=(-w, 0, 0), neck=(-p * .55 + 4, 0, 0),
                    l=Plant(ec, ly(t), lz(t), yaw=8, heel=lh(t), knee=kn(hx(t) / dx)), r=Plant(ec, ry(t), rz(t), yaw=8, heel=rh(t), knee=kn(-hx(t) / dx)),
                    al=Arm(bf(t), 7, 0, bc(t), curl=.25), ar=Arm(bf(t), 7, 0, bc(t), curl=.25))
    cles = (0, .94, a, a + .20, ta + .1, 3.36, 4.46, 5.06)   # instants clés (servent à l'aperçu)
    return Clip([K(t, f(b, t / F)) for t in cles] + [K(F, f(b, 0))], fn=f, dur=F, view=65,
                props=[Prop('marche', at=(0, bord + prof / 2, 0), size=(.80, prof, h))])
