"""Dragon flag groupé : couché sur un banc, mains accrochées au bout du banc derrière la tête, genoux à la poitrine, montée sur le haut du dos, descente lente groupée, deux fois."""
from poses import *

def piste(t, pts):
    """Courbe lisse sans dépassement par des points (temps, valeur) : arrêt aux extrêmes et aux paliers, passage fluide ailleurs."""
    x, y = [p[0] for p in pts], [p[1] for p in pts]; n = len(x)
    if t <= x[0]: return y[0]
    if t >= x[-1]: return y[-1]
    d = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(n - 1)]; m = [0] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [0]
    i = max(0, sum(t > v for v in x) - 1); h = x[i + 1] - x[i]; u = (t - x[i]) / h
    return y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)

def au_sol(b, y, z, pitch, ya):
    """Angles (cuisse, genou, pied) qui gardent le pied à plat au sol, cheville à ya, pour des hanches en (y, z)."""
    dy, dz = ya - y, z - b.ankle; k = math.acos(max(-1, min(1, (dy * dy + dz * dz - b.L1 ** 2 - b.L2 ** 2) / (2 * b.L1 * b.L2))))
    f = math.degrees(math.atan2(dy, dz) + math.atan2(b.L2 * math.sin(k), b.L1 + b.L2 * math.cos(k))); k = math.degrees(k); return f + pitch, k, f - k

def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
def enroule(b, haut, dos_, bras, h, n=30):
    """Le corps pivote sur le haut du dos, posé à la hauteur h, sans glisser ; le crâne reste posé. dos_(a) = enroulement du dos pour un bassin levé de a degrés.
    Renvoie f(a) = pose sans les jambes. Table calculée une fois, puis lue en continu."""
    ix = np.where(np.isin(b.domb, [b.gi[g] for g in PARTS['dos'] + PARTS['fesses']]))[0]; tete = np.isin(b.domb, [b.gi['head']]); j = Leg(60, 2, 4, 60, 10)
    def brut(a, y=0, z=.5, nk=0): return Pose(hips=(0, y, z), pitch=-90 - a, spine=(dos_(a), 0, 0), neck=(nk, 0, 0), l=j, r=j, al=bras, ar=bras)
    peau = lambda p, i: b.skin(*b.solve([(p, 1)]), i)
    pivot = int(peau(brut(haut), ix)[:, 2].argmin()); y0 = peau(brut(0), ix)[pivot, 1]; T = []
    for i in range(n + 1):
        a = haut * i / n; v = peau(brut(a), ix); y, z = v[pivot, 1] - y0, .5 + h - .003 - v[:, 2].min()
        T.append((y, z, zero(lambda k: peau(brut(a, y, z, k), tete)[:, 2].min() - h - .001, -35, 95)))
    T = np.array(T)
    def f(a):
        q = max(0, min(n - 1e-6, a / haut * n)); i = int(q); r = q - i; p0, p1, p2, p3 = T[max(0, i - 1)], T[i], T[i + 1], T[min(n, i + 2)]
        y, z, k = .5 * (2 * p1 + (p2 - p0) * r + (2 * p0 - 5 * p1 + 4 * p2 - p3) * r * r + (3 * p1 - p0 - 3 * p2 + p3) * r ** 3); return brut(a, float(y), float(z), float(k))
    return f
def crane(b):
    """Distance entre les hanches et le sommet du crâne, couché sur le dos."""
    p = Pose(hips=(0, 0, .5), pitch=-90); return float(b.skin(*b.solve([(p, 1)]), np.isin(b.domb, [b.gi['head']]))[:, 1].max())

def clip(b):
    h, D = .42, 11.6; bout = -(crane(b) + .06); fin = .15 * b.u
    main = Palm(.14 * b.u, bout + 1.18 * b.palm, h + .004, dir=(0, -1, -.12), normal=(0, .12, -1), elbow=(.45, 1, -.2), curl=.6)
    corps = enroule(b, 78, lambda a: piste(a, [(0, 0), (22, 22), (78, 30)]), main, h); z0 = corps(0).hips[2]; ya = math.sqrt(b.L1 ** 2 - (b.ankle + b.L2 - z0) ** 2)
    def f(b, w):
        t = w * D; a = piste(t, [(0, 0), (.4, 0), (1.7, 22), (3.0, 78), (3.5, 78), (5.9, 20), (6.1, 20), (7.4, 78), (7.9, 78), (10.2, 20), (11.3, 0), (11.6, 0)]); l = piste(t, [(.4, 0), (1.7, 1), (10.1, 1), (11.3, 0)])
        p = corps(a); sol = au_sol(b, p.hips[1], p.hips[2], p.pitch, ya); c, g, q = (lerp(i, k, l) for i, k in zip(sol, (118, 136, 25))); j = Leg(c, 2, 3, g, q); return p.but(l=j, r=j)
    return Clip(fn=f, dur=D, view=68, elev=12, props=[Prop('banc', at=(0, (bout + fin) / 2, 0), size=(round(fin - bout, 3), .36, h), yaw=90)])
