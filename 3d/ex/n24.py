"""L-sit entre deux chaises : assis sur un tabouret bas, mains sur le bord des deux chaises, poussée, genoux groupés, jambes tendues à l’horizontale, tenue, puis repos de même durée."""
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

def au_sol(b, y, z, pitch, ya):
    """Angles (cuisse, genou, pied) qui gardent le pied à plat au sol, cheville à ya, pour des hanches en (y, z)."""
    dy, dz = ya - y, z - b.ankle; k = math.acos(max(-1, min(1, (dy * dy + dz * dz - b.L1 ** 2 - b.L2 ** 2) / (2 * b.L1 * b.L2))))
    f = math.degrees(math.atan2(dy, dz) + math.atan2(b.L2 * math.sin(k), b.L1 + b.L2 * math.cos(k))); k = math.degrees(k); return f + pitch, k, f - k

def clip(b):
    u, hs = b.u, .45; h = .31 if b.name == 'homme' else .30; x = b.hipw + b.thighr + .062; bord = .045 * u; y = -.05 * u; D = 12.6      # poignets à y = 0
    main = Palm(x, 0, hs + .012, dir=(0, 1, -.5), normal=(0, -.5, -1), elbow=(.25, -1, -.1), curl=.45)
    def pose(z, buste, dos_, ep, j=None):
        j = j or Leg(90, 2, 4, 80, 5); return Pose(hips=(0, y, z), pitch=buste, spine=(dos_, 0, 0), neck=(-(buste + dos_) * .8, 0, 0), shrug=ep, l=j, r=j, al=main, ar=main)
    A, H = (4, 3, 0), (2, 7, -6); za = posees(b, pose(.4, *A), h); zh = hauteur(b, lambda z: pose(z, *H), 10)
    ya = y + math.sqrt(b.L1 ** 2 - (b.ankle + b.L2 - za) ** 2)
    def f(b, w):
        t = w * D; m = piste(t, [(0, 0), (.5, 0), (1.8, 1), (8.7, 1), (10.0, 0)]); l = piste(t, [(1.5, 0), (2.5, 1), (7.8, 1), (8.8, 0)]); e = piste(t, [(2.4, 0), (3.6, 1), (6.8, 1), (7.8, 0)])
        z = lerp(za, zh, m); buste, dos_, ep = (lerp(i, k, m) for i, k in zip(A, H)); dos_ -= .9 * math.sin(2 * math.pi * 4 * w)      # respiration régulière
        sol, air = au_sol(b, y, z, buste, ya), [lerp(i, k, e) + g for i, k, g in zip((112, 116, 15), (91, 3, 22), (buste, 0, 0))]
        c, g, p = (lerp(i, k, l) for i, k in zip(sol, air)); return pose(z, buste, dos_, ep, Leg(c, lerp(2, 0, e), 4, g, p))
    c = [Prop('chaise', at=(s * (x - .042 + .20), bord - .21, 0), size=(.40, .42, hs)) for s in (1, -1)]
    return Clip(fn=f, dur=D, view=42, elev=12, props=c + [Prop('chaise', at=(0, y - .03, 0), size=(round(2 * x - .12, 3), .34, h), sans_dossier=True)])
