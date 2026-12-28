"""Dips sur chaise : assis au bord, les hanches glissent devant le siège, deux répétitions coudes serrés vers l’arrière, puis retour assis."""
from poses import *

def piste(t, pts):
    """Courbe lisse sans dépassement par des points (temps, valeur) : arrêt aux extrêmes et aux paliers, passage fluide ailleurs."""
    x, y = [p[0] for p in pts], [p[1] for p in pts]; n = len(x)
    if t <= x[0]: return y[0]
    if t >= x[-1]: return y[-1]
    d = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(n - 1)]; m = [0] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [0]
    i = max(0, sum(t > v for v in x) - 1); h = x[i + 1] - x[i]; u = (t - x[i]) / h
    return y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)

def coude(b, p):
    """Flexion du coude gauche ; négative si la main est hors de portée."""
    q = b.solve([(p, 1)])[1]; m = b.err['bras_l']; return -100 * m if m > 1e-5 else math.degrees((q['lowerarm_l'] - q['upperarm_l']).angle(q['hand_l'] - q['lowerarm_l']))
def hauteur(b, f, angle, lo=.25, hi=.75):
    """Hauteur des hanches qui donne la flexion de coude voulue. f(z) = pose."""
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if coude(b, f(m)) > angle else (lo, m)
    return lo
def posees(b, p, base): return b.solve([(p.but(rest=('fesses',), base=base), 1)])[1]['thigh_l'].z

def clip(b):
    u, hs = b.u, .45; x = b.hipw + b.thighr + .024; bord = .045 * u; ya = [0]                      # poignets à y = 0, juste derrière le bord avant du siège
    main = Palm(x, 0, hs + .012, dir=(0, 1, -.5), normal=(0, -.5, -1), elbow=(.12, -1, -.1), curl=.45)
    def pose(y, z, buste, dos_, ep):
        pied = Plant(b.hipw + .02, ya[0], yaw=5, knee=(.087, 1, .1))
        return Pose(hips=(0, y, z), pitch=buste, spine=(dos_, 0, 0), neck=(-(buste + dos_) * .8, 0, 0), shrug=ep, l=pied, r=pied, al=main, ar=main)
    yh = bord + (.115 if b.name == 'homme' else .125)
    zb = hauteur(b, lambda z: pose(yh, z, -5, 4, -3), 86); ya[0] = yh + math.sqrt(b.L1 ** 2 - (b.ankle + b.L2 - zb) ** 2)      # tibias verticaux en bas
    zt = hauteur(b, lambda z: pose(yh, z, -9, 3, -5), 11)
    if b.name == 'femme': ya[0] -= .05
    def atteint(y, z, buste, dos_, ep, db):                      # bras plus courts : le dos s'arrondit juste assez pour que les mains gardent le siège
        for _ in range(12):
            if coude(b, pose(y, z, buste, dos_, ep)) >= 12: break
            buste, dos_ = buste + db, dos_ + 2
        return y, z, buste, dos_, ep
    ys = bord - (.10 if b.name == 'homme' else .07); zs = min(posees(b, pose(ys, .5, 9, 12, -6), hs), hs + .092 * u)
    S = atteint(ys, zs, 9, 12, -6, 1); M = atteint(bord + .015, zs + .008, -4, 9, -7, -1.5); H, B = (yh, zt, -9, 3, -5), (yh, zb, -5, 4, -3)
    cles = [(0, S), (.3, S), (.85, M), (1.4, H), (2.9, B), (3.1, B), (4.3, H), (4.6, H), (6.1, B), (6.3, B), (7.5, H), (7.75, H), (8.3, M), (8.9, S), (9.2, S)]
    return Clip(fn=lambda b, w: pose(*(piste(w * 9.2, [(t, c[i]) for t, c in cles]) for i in range(5))), dur=9.2, view=62, props=[Prop('chaise', at=(0, bord - .21, 0), size=(round(2 * x + .10, 3), .42, hs))])
