"""Dragon flag complet : couché au sol, mains sur une barre fixe derrière la tête, le corps droit monte d’un bloc sur le haut du dos, descend lentement presque à l’horizontale, remonte sans toucher."""
from poses import *

def piste(t, pts):
    """Courbe lisse sans dépassement par des points (temps, valeur) : arrêt aux extrêmes et aux paliers, passage fluide ailleurs."""
    x, y = [p[0] for p in pts], [p[1] for p in pts]; n = len(x)
    if t <= x[0]: return y[0]
    if t >= x[-1]: return y[-1]
    d = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(n - 1)]; m = [0] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [0]
    i = max(0, sum(t > v for v in x) - 1); h = x[i + 1] - x[i]; u = (t - x[i]) / h
    return y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)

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
    D, HAUT, BAS = 11.8, 48, 9; yb = -(crane(b) + .075); zb = .12
    main = Hand((.14 * b.u, yb, zb + .02), 'monde', dir=(0, -1, -.15), normal=(0, .15, -1), elbow=(.45, 1, -.2), curl=.72)
    corps = enroule(b, HAUT, lambda a: piste(a, [(0, 0), (BAS, 5), (HAUT, 8)]), main, 0); pied = np.isin(b.domb, [b.gi['foot_l']]); r = corps(0); jambe = lambda c: Leg(c, -3.2, 3, 2, 28)
    c0 = zero(lambda c: float(b.skin(*b.solve([(r.but(l=jambe(c), r=jambe(c)), 1)]), pied)[:, 2].min()) - .001, -10, 15)                 # talons posés au départ
    def f(b, w):
        a = piste(w * D, [(0, 0), (.4, 0), (2.4, HAUT), (2.9, HAUT), (5.9, BAS), (6.15, BAS), (8.0, HAUT), (8.5, HAUT), (11.4, 0), (D, 0)]); j = jambe(piste(a, [(0, c0), (BAS, 2)])); return corps(a).but(l=j, r=j)
    return Clip(fn=f, dur=D, view=78, elev=11, props=[Prop('tapis', at=(0, (b.leg + yb + .10) / 2, 0), size=(.75, 2.0 * b.u, .012)), Prop('barre', at=(0, yb, 0), size=(.80, .02, zb))])
