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
    ec, u_ = b.hipw, b.u; x = b.shw + .06; T = 3.7; bas = .218 * u_; main = Palm(x, 0, dir=(-.06, 1, 0), elbow=(.65, -.9, -.6))
    v = Rx(72) @ V((0, -b.foot, b.h['ball_l'].z - b.h['foot_l'].z))
    def pose(zs, yt, s=0, j=0, leve=0, w=0):
        """s = descente, j = avancée du genou gauche vers le coude gauche, leve = pied décollé, w = ouverture de la hanche."""
        c = corps(b, zs, yt, ec, -.030 * j)[0]; t = Toes(ec, yt, heel=72)
        P = Pose(**c, spine=(0, 9 * j, 0), neck=(lerp(-8, -12, s), 0, 0), l=t, r=t, al=main, ar=main)
        if j <= 0: return P
        hj = V((c['hips'][0] + b.hipw, c['hips'][1], c['hips'][2])); gz = b.kneez + .075; d = V((.86, .51, 0)).normalized() * math.sqrt(b.L1 ** 2 - (hj.z - gz) ** 2)
        genou = V((hj.x + d.x, hj.y + d.y, gz)); e = genou + V((.10, -1, .06)).normalized() * b.L2          # genou à l'extérieur du coude, tibia vers l'arrière
        a = V((ec, yt + v.y, b.ballz - v.z)).lerp(e, j); a.x += .10 * math.sin(math.pi * j); a.z += .10 * leve
        pole = V((0, 0, -1)).lerp((genou - (hj + e) / 2).normalized(), w); pole.z += .22 * math.sin(math.pi * w)
        return P.but(l=Ankle(tuple(a), pole=tuple(pole), foot=lerp(72 - c['pitch'], 18, w)))
    haut, yt = cale(b, pose, ec, -1.4 * u_)
    def f(t):
        s = piste(t, (.10, 0), (1.60, 1), (2.15, 1), (3.40, 0)); return pose(lerp(haut, bas, s), yt, s, s, piste(t, (-.1, 0), (.60, 1), (1.60, 0), (2.15, 0), (3.05, 1), (3.60, 0)), piste(t, (0, 0), (1.15, 1), (2.50, 1), (3.55, 0)))
    ts = [.4 + .1 * i for i in range(13)] + [2.15 + .1 * i for i in range(11)]; bout = [(0, 'lin'), (.10, 'lin')] + [(t, 'in' if t == .4 else 'lin') for t in ts] + [(3.40, 'out'), (T, 'lin')]
    un = [(t, f(t) if .1 < t < 3.4 else pose(haut, yt), e) for t, e in bout]        # le pied quitte le sol et y revient : appui sur les orteils aux deux bouts
    return Clip([K(t, P, e) for t, P, e in un] + [K(T + t, P.mirror(), e) for t, P, e in un[1:]], view=22, elev=22)
