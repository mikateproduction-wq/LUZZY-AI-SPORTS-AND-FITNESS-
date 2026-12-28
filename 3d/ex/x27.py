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
    ec, u_ = b.hipw, b.u; x = b.shw + b.arm * .56; T = 3.4; o = math.radians(32); bas = .218 * u_; N = 24
    al, ar = Palm(x, 0, dir=(math.sin(o), math.cos(o), 0), elbow=(-.05, -1, -.75)), Palm(x, 0, dir=(math.sin(o), math.cos(o), 0), elbow=(.2, -.8, -.6))   # mains très écartées
    def pose(zs, yt, xs=0, s=0):
        t = Toes(ec, yt, heel=72); return Pose(**corps(b, zs, yt, ec, xs)[0], spine=(0, 70 * xs / (b.leg + b.shh) * 1.3, 0), neck=(lerp(-8, -12, s), 0, 0), l=t, r=t, al=al, ar=ar)
    haut, yt = cale(b, pose, ec, -1.4 * u_)
    arc = [0] + [cherche(lambda q: coude(b, pose(lerp(haut, bas, i / N), yt, q), 'r') - 5, 0, .40) for i in range(1, N + 1)]    # l'autre bras reste tendu : les épaules suivent un arc
    def f(b, u):
        s = piste((u * 2 % 1) * T, (.10, 0), (1.55, 1), (1.85, 1), (3.10, 0)); i = min(N - 1, int(s * N)); xs = lerp(arc[i], arc[i + 1], s * N - i)
        P = pose(lerp(haut, bas, s), yt, xs, s); return P if u < .5 else P.mirror()
    return Clip(fn=f, dur=2 * T, view=16, elev=20)
