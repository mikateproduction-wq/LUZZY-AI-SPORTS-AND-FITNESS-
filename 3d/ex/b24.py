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
    U = b.u; h = .20 * U; prof = .40 * U; avant = b.foot + b.toe + .012
    bord = avant + .10 * U; Y = bord + .095 * U                      # bord de la marche, puis cheville une fois le pied entier posé dessus
    ec = b.hipw * .98; dx = .078 * U; z0 = b.hip_h(7) - .004; kn = lambda w: (math.tan(math.radians(4)) - .20 * max(0, min(1, w)), 1, .15); T = 3.9
    # pied gauche : monte en premier, redescend en dernier. pied droit : rejoint en haut, redescend en premier
    ly = piste((0, 0), (.30, 0), (.52, .05 * U), (.87, Y), (3.00, Y), (3.36, .09 * U), (3.62, 0), (T, 0))
    lz = piste((0, 0), (.24, 0), (.58, h + .085 * U), (.92, h), (2.98, h), (3.16, h + .055 * U), (3.34, h + .03 * U), (3.62, 0), (T, 0))
    lh = piste((0, 0), (.20, 0), (.42, 22), (.66, 6), (.92, 0), (2.90, 0), (3.10, 14), (3.62, 14), (3.76, 0), (T, 0))
    ry = piste((0, 0), (1.30, 0), (1.50, .04 * U), (1.85, Y), (2.22, Y), (2.61, .09 * U), (2.88, 0), (T, 0))
    rz = piste((0, 0), (1.28, 0), (1.58, h + .06 * U), (1.91, h), (2.20, h), (2.38, h + .055 * U), (2.58, h + .03 * U), (2.88, 0), (T, 0))
    rh = piste((0, 0), (1.02, 0), (1.30, 26), (1.60, 19), (1.91, 0), (2.18, 0), (2.36, 12), (2.88, 22), (3.08, 0), (T, 0))
    hx = piste((0, 0), (.30, -dx), (.78, -dx), (1.16, dx), (1.62, dx), (1.95, 0), (2.05, 0), (2.28, dx), (2.80, dx), (3.08, -dx), (3.50, -dx), (3.80, 0), (T, 0))
    hy = piste((0, 0), (.30, .0), (.90, .15 * U), (1.24, Y - .10 * U), (1.90, Y), (2.20, Y), (2.86, Y - .19 * U), (3.16, .06 * U), (3.60, .0), (T, 0))
    hz = piste((0, z0), (.30, z0 - .008), (.90, z0 - .035), (1.20, z0 - .045), (1.92, z0 + h), (2.18, z0 + h), (2.86, z0 - .010), (3.10, z0 - .035), (3.66, z0), (T, z0))
    pi = piste((0, 1), (.90, 9), (1.24, 17), (1.92, 1), (2.18, 1), (2.76, 17), (3.20, 5), (3.70, 1), (T, 1))
    ba = piste((0, 0), (.62, 1), (.95, .8), (1.70, -1), (2.02, 0), (2.18, 0), (2.70, .8), (3.30, -.6), (3.75, 0), (T, 0))       # balancier des bras, opposé aux jambes
    co = piste((0, 16), (.60, 42), (1.70, 42), (2.05, 18), (2.20, 18), (2.70, 40), (3.30, 32), (3.75, 16), (T, 16))
    def pose(t):
        p = pi(t); a = ba(t); r = p * .55
        return Pose(hips=(hx(t), hy(t) + .004, hz(t)), pitch=p, spine=(r * .25, 0, a * 5), neck=(-r * .9 + 3, 0, -a * 4),
                    l=Plant(ec, ly(t), lz(t), yaw=4, heel=lh(t), knee=kn(hx(t) / dx)), r=Plant(ec, ry(t), rz(t), yaw=4, heel=rh(t), knee=kn(-hx(t) / dx)),
                    al=Arm(7 - 26 * a, 8, 0, co(t), curl=.3), ar=Arm(7 + 26 * a, 8, 0, co(t), curl=.3))
    def f(b, u):
        t = u * 2 * T; return pose(t) if t < T else pose(t - T).mirror()
    rep = (.58, 1.24, 2.04, 2.86)                              # instants clés de chaque répétition (servent à l'aperçu)
    return Clip([K(t + d, f(b, (t + d) / (2 * T))) for d in (0, T) for t in rep] + [K(2 * T, f(b, 0))], fn=f, dur=2 * T, view=65,
                props=[Prop('marche', at=(0, bord + prof / 2, 0), size=(.80, prof, h))])
