from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d'une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]

def corps(b, zs, yt, ec, xs=0):
    """Corps gainé, jambes tendues, orteils fixes en yt, milieu des épaules à (xs, zs). Renvoie les champs du bassin et l'avancée des épaules."""
    v = Rx(72) @ V((0, -b.foot, b.h['ball_l'].z - b.h['foot_l'].z)); ya, za = yt + v.y, b.ballz - v.z; Lj = b.leg * .9993; D = Lj + b.shh; k = Lj / D
    Lj = math.sqrt(Lj ** 2 - (b.hipw - ec) ** 2 - 2 * abs(xs * k * (b.hipw - ec))); D = Lj + b.shh; k = Lj / D; dz = zs - za; dy = math.sqrt(D * D - dz * dz - xs * xs)
    return dict(hips=(xs * k, ya + dy * k, za + dz * k), pitch=90 - math.degrees(math.asin(dz / D))), ya + dy

def coude(b, P, s='l'):
    """Flexion réelle du coude dans la pose P."""
    p = b.solve([(P, 1)])[1]; return math.degrees((p[f'lowerarm_{s}'] - p[f'upperarm_{s}']).angle(p[f'hand_{s}'] - p[f'lowerarm_{s}']))
def cherche(f, lo, hi):
    """Valeur entre lo et hi où f (décroissante) s'annule."""
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) > 0 else (lo, m)
    return (lo + hi) / 2
def cale(b, pose, ec, yt):
    """Hauteur des épaules bras tendus (coudes à 6 degrés) et position des orteils qui met les épaules à l'aplomb des poignets."""
    for _ in range(2): haut = cherche(lambda z: coude(b, pose(z, yt)) - 6, .2, b.arm + .15); yt -= corps(b, haut, yt, ec)[1] + .028
    return cherche(lambda z: coude(b, pose(z, yt)) - 6, .2, b.arm + .15), yt

def clip(b):
    ec, g, u_ = .13, 9.8, b.u; x = b.shw + .06
    def pose(zs, yt, zm=0, plie=0, s=0):
        """zm = hauteur des mains ; plie = doigts qui retombent pendant l'envol."""
        t = Toes(ec, yt, heel=72); m = Palm(x, 0, zm, dir=(-.10, 1, -plie), normal=(0, -plie, -1), elbow=(.62, -.6, -.7))
        return Pose(**corps(b, zs, yt, ec)[0], neck=(lerp(-8, -12, s), 0, 0), l=t, r=t, al=m, ar=m)
    H, yt = cale(b, pose, ec, -1.4 * u_); L = .198 * u_                            # bras tendus / poitrine près du sol
    h, fl, D = .11 * u_, .050 * u_, .15 * u_                                       # envol, coudes déjà fléchis à la réception, amorti
    v0 = math.sqrt(2 * g * h); t1 = 1.20; t2 = t1 + 2 * (H - L) / v0; tv = v0 / g + math.sqrt(2 * (h + fl) / g); t3 = t2 + tv; v1 = g * tv - v0; t4 = t3 + 2.2 * D / v1; t5 = t4 + .85; dur = max(t5 + .35, 2 * (t2 + v0 / g))
    def f(b, u):
        t = u * dur; low = H - fl - D
        if t < t1: s = piste(t, (.05, 0), (t1, 1)); return pose(lerp(H, L, s), yt, s=s)
        if t < t2: q = (t - t1) / (t2 - t1); return pose(lerp(L, H, q * q), yt, s=1 - doux(q))                # poussée explosive
        if t < t3:                                                                                           # vol : les mains quittent le sol
            q = (t - t2) / tv; e = v0 * (t - t2) - g * (t - t2) ** 2 / 2; return pose(H + e, yt, max(0, e + fl * doux(q)), .30 * math.sin(math.pi * q) ** 2)
        if t < t4: T = t4 - t3; q = (t - t3) / T; return pose(low + D * (1 + 2 * q) * (1 - q) ** 2 - v1 * T * q * (1 - q) ** 2, yt)   # réception amortie
        return pose(piste(t, (t4, low), (t5, H)), yt)
    return Clip(fn=f, dur=dur, view=66)
