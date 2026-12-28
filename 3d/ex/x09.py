"""Posture du chiot : à quatre pattes, les mains marchent vers l'avant pendant que la poitrine descend, hanches à l'aplomb des genoux.
Poitrine et front près du sol, bras allongés, deux respirations dans le haut du dos, puis les mains reviennent."""
from poses import *
import bisect

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur)] : aucun dépassement, paliers immobiles, vitesse continue aux points de passage."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    v = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * v) * (1 - v) ** 2 * X[i] + v * (1 - v) ** 2 * a + v * v * (3 - 2 * v) * X[i + 1] + v * v * (v - 1) * c

def newton(f, x, pas=1e-3, tours=12, borne=.08):
    """Trouve x tel que f(x) = 0 (autant d'équations que d'inconnues), à pas bornés."""
    x = np.array(x, float)
    for _ in range(tours):
        r = np.array(f(x)); J = np.array([(np.array(f(x + pas * e)) - r) / pas for e in np.eye(len(x))]).T
        x = x + np.clip(np.linalg.lstsq(J, -r, rcond=None)[0], -borne, borne)
        if np.abs(r).max() < 2e-4: break
    return x

def table(b, avance=0):
    """Quatre pattes, bras presque tendus, hanches à l'aplomb des genoux, dos droit ; mains posées avance mètres devant les épaules."""
    q = quatre_pattes(b, genoux=b.hipw).but(al=Palm(b.shw, avance), ar=Palm(b.shw, avance)); w = V((b.shw, -avance, b.wristz))
    for _ in range(12):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def coudes(b, P, m):
    """Pôle des coudes donné dans le monde (dehors, avant, haut), converti dans le repère de la poitrine."""
    ch = b.solve([(P, 1)])[0]['spine_03'].transposed()
    for s, a in (('l', P.al), ('r', P.ar)): g = 1 if s == 'l' else -1; v = ch @ V((g * m[0], -m[1], m[2])); a.elbow = (g * v.x, -v.y, v.z)
    return P

def clip(b):
    q = table(b); y0 = q.hips[1]; tete = b.domb == b.gi['head']; DOS = -29
    def pose(p, dos, nuque, yl, yr, zl=0, zr=0, k=0):
        P = q.but(pitch=p, spine=(dos, 0, 0), neck=(nuque, 0, 0), al=Palm(b.shw, yl, zl), ar=Palm(b.shw, yr, zr)); return coudes(b, P, tuple(lerp(x, y, k) for x, y in zip((.5, -.8, 0), (.9, -.1, .5))))
    N1 = -17
    def bas(x):                                                                 # front posé, bras allongés, poitrine à quelques centimètres du sol
        P = pose(x[0] * 100, DOS, N1, x[1], x[1], k=1); R, p = b.solve([(P, 1)]); e = p['upperarm_l'] - V((b.shw, -x[1], b.wristz))
        return b.skin(R, p, tete)[:, 2].min() - .004, e.length - .985 * b.arm
    P1, Y = newton(bas, (1.25, .75 * b.arm), tours=25); P1 *= 100
    A, F, M = .4, 3.6, 7.6; D = M + F - A + .4                                  # A : départ des mains, F : poitrine en bas, M : fin de la tenue
    pas = {'l': ((.40, 1.00, 0, .36), (1.52, 2.12, .36, 1)), 'r': ((.96, 1.56, 0, .70), (2.08, 2.68, .70, 1))}
    def main(t, s):                                                             # une main à la fois : position et hauteur
        y = 0; z = 0
        for a, c, y1, y2 in pas[s]:
            if t >= a: k = min(1, (t - a) / (c - a)); y = lerp(y1, y2, k * k * k * (k * (k * 6 - 15) + 10)); z = .040 * math.sin(math.pi * k) ** 2
        return y * Y, z
    def f(b, u):
        t = u * D; s = t if t <= F else F if t <= M else F - (t - M); r = math.sin(2 * math.pi * (t - F) / 2.0) * piste(t, [(F - .1, 0), (F + .5, 1), (M - .5, 1), (M + .1, 0)])
        k = piste(s, [(A + .1, 0), (1.5, .32), (2.1, .66), (2.7, .87), (F, 1)]); (yl, zl), (yr, zr) = main(s, 'l'), main(s, 'r')
        return pose(lerp(q.pitch, P1, k) - .9 * r, DOS * k + 2.2 * r, lerp(-6, N1, piste(s, [(A + .3, 0), (F, 1)])) - 1.2 * r, yl, yr, zl, zr, k)
    return Clip(fn=f, dur=D, view=80, elev=9, props=[Prop('tapis', at=(0, (y0 - b.L2 + Y) / 2, 0), size=(.75, 1.85 * b.u, .012))])
