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
    ec = .09; x = 2.0 * b.palm + .009; phi = math.radians(35)                      # pouces et index se touchent : losange
    ym = -.075 * b.u; bas = .222 * b.u                                             # poignets un peu en arrière : le losange est sous la poitrine
    main = Palm(x, ym, dir=(-math.sin(phi), math.cos(phi), 0), elbow=(.38, -.55, -.9))
    def pose(zs, yt, s=0): t = Toes(ec, yt, heel=72); return Pose(**corps(b, zs, yt, ec)[0], neck=(lerp(-8, -12, s), 0, 0), l=t, r=t, al=main, ar=main)
    haut, yt = cale(b, pose, ec, -1.4 * b.u)
    def f(b, u): s = piste(u * 3.4, (0.05, 0), (1.55, 1), (1.85, 1), (2.95, 0)); return pose(lerp(haut, bas, s), yt, s)
    return Clip(fn=f, dur=3.4, view=38, elev=20)
