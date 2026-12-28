"""Chien tête en bas : à quatre pattes, orteils crochetés, les hanches montent et reculent genoux fléchis, puis les jambes s'allongent.
Les genoux plient l'un après l'autre, deux respirations en haut, retour freiné sur les genoux. Mains et orteils ne glissent jamais."""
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

def clip(b):
    AV = .11 * b.u; q = table(b, AV); W = V((b.shw, -AV, b.wristz)); D = lambda k: math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(k)))
    g = b._leg_goal(Kneel(b.hipw, q.l.y, toes='crochet'), 'l', None, None, None, None); yo = -(g['a'] + g['foot'] @ (b.h['ball_l'] - b.h['foot_l'])).y      # avant du pied une fois les orteils crochetés
    pied = lambda h: Toes(b.hipw, yo, heel=h, knee=(0, 1, -.7)); main = Palm(b.shw, AV, elbow=(.8, -.5, -.3))
    def corps(x, v): return Pose(hips=(0, x[0], x[1]), pitch=x[2] * 100, spine=(v['dos'], 0, 0), neck=(v['nuque'], 0, 0), l=pied(v['tg']), r=pied(v['td']), al=main, ar=main)
    def mesure(P):
        p = b.solve([(P, 1)])[1]; S, H = p['upperarm_l'], V((0, -P.hips[1], P.hips[2])); a = S - W; c = H - S
        ouv = math.degrees(math.atan2(c.z, -c.y) - math.atan2(a.z, -a.y)); ouv = (ouv + 180) % 360 - 180
        j = max((b._leg_goal(getattr(P, s), s, None, None, None, None)['a'] - p[f'thigh_{s}']).length for s in 'lr'); return a.length, j, ouv
    def ecart(x, v): a, j, o = mesure(corps(x, v)); return a - v['bras'] * b.arm, j - D(v['genou']), (o - v['ouv']) * .008
    x0 = np.array([q.hips[1], q.hips[2], q.pitch / 100]); v0 = dict(dos=0, nuque=-6, tg=66, td=66); a, j, o = mesure(corps(x0, v0))
    v0 |= dict(bras=a / b.arm, ouv=o, genou=math.degrees(math.acos((j * j - b.L1 ** 2 - b.L2 ** 2) / (2 * b.L1 * b.L2))))
    plie = dict(genou=44, ouv=10, tg=44, td=44, bras=.988, dos=-3, nuque=2); haut = dict(genou=4, ouv=3, tg=5, td=5, bras=.993, dos=-5, nuque=8)      # plie = genoux fléchis, dos long ; haut = jambes allongées, talons vers le sol
    T1, T2 = .95, 10.1
    cles = [(T1, v0), (2.75, plie), (3.75, haut), (4.0, haut), (4.55, dict(tg=36)), (5.15, dict(tg=5, td=5)), (5.7, dict(td=36)), (6.3, haut), (8.2, haut), (8.95, plie), (T2, v0)]
    can = {c: [(t, d[c]) for t, d in cles if c in d] for c in v0}
    n = round((T2 - T1) * 30); ks, x = [], x0
    for i in range(1, n):
        t = T1 + (T2 - T1) * i / n; v = {c: piste(t, can[c]) for c in can}; r = math.sin(math.pi * (t - 6.0) / 1.25) * piste(t, [(6.0, 0), (6.6, 1), (7.9, 1), (8.5, 0)])
        v['dos'] -= 1.6 * r; v['ouv'] -= 1.2 * r; x = newton(lambda y: ecart(y, v), x, tours=5); ks.append(K(t, corps(x, v), 'lin'))
    sol = corps(x0, v0); leve = sol.but(l=Toes(b.hipw, yo - .02, .035, heel=96, knee=(0, 1, -.7)), r=Toes(b.hipw, yo - .02, .035, heel=96, knee=(0, 1, -.7)))      # le pied se décolle un peu pour crocheter les orteils
    return Clip([K(0, q), K(.35, q), K(.70, leve, 'in'), K(T1, sol, 'out')] + ks + [K(T2, sol, 'lin'), K(T2 + .27, leve, 'in'), K(T2 + .62, q, 'out'), K(T2 + .9, q)], view=78, elev=9, props=[Prop('tapis', at=(0, (yo + AV) / 2, 0), size=(.75, 1.75 * b.u, .012))])
