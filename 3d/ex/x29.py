"""Jefferson curl sans charge sur une marche : menton rentré, le dos s'enroule du haut vers le bas, puis les hanches ; deux respirations en bas, déroulé inverse."""
from poses import *
import bisect

def piste(t, *pts):
    """Courbe lisse passant par pts = (t, valeur ou n-uplet) : aucun dépassement, paliers immobiles."""
    if isinstance(pts[0][1], tuple): return tuple(piste(t, *[(p[0], p[1][i]) for p in pts]) for i in range(len(pts[0][1])))
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def gravite(b, P):
    """Centre de gravité (gauche, avant, haut), masses segmentaires de Winter."""
    R, p = b.solve([(P, 1)]); T = lambda n: p[n]; tip = p['head'] + R['head'] @ (b.t['head'] - b.h['head'])
    m = [(.142, T('pelvis').lerp(T('spine_01'), .5)), (.139, T('spine_02')), (.216, T('spine_03').lerp(T('neck_01'), .5)), (.081, T('head').lerp(tip, .5))]
    for s in 'lr': m += [(w, T(f'{x}_{s}').lerp(T(f'{y}_{s}'), k)) for w, x, y, k in ((.028, 'upperarm', 'lowerarm', .44), (.022, 'lowerarm', 'hand', .6), (.1, 'thigh', 'calf', .43), (.0465, 'calf', 'foot', .43), (.0145, 'foot', 'ball', .5))]
    c = sum((v * w for w, v in m), V((0, 0, 0))) / sum(w for w, _ in m); return c.x, -c.y, c.z

def clip(b):
    h, X, F, BAS, HAUT = .30, .066, 13.4, 5.3, 8.5; bord = b.foot + b.toe + .012
    def f(b, w):
        t = w * F; q = t if t < BAS else BAS if t < HAUT else BAS - (t - HAUT) * (BAS / (F - HAUT)); v = 2.4 * math.sin(math.pi * (t - BAS) / 1.6) ** 2 if BAS < t < HAUT else 0
        n = piste(q, (.3, 0), (1.5, 36), (3.6, 36), (BAS, 22)); s = piste(q, (.8, 0), (3.9, 57), (BAS, 62)); p = piste(q, (1.9, 0), (BAS, 80)); k = p / 80; hy = ex = 0
        fl = p + s + piste(q, (.3, 6), (2.0, 15), (BAS, 1)); j = lambda: Plant(X, 0, h, yaw=1, knee=(0, 1, .1)); a = lambda: Arm(fl - v + ex, piste(q, (.3, 7), (2.4, 4), (BAS, 0)), 0, piste(q, (.3, 10), (2.5, 4)), curl=.15)
        for _ in range(4):
            z = h + b.ankle + math.sqrt((lerp(.9985, .9975, k) * b.leg) ** 2 - hy * hy - (b.hipw - X) ** 2); P = Pose(hips=(0, hy, z), pitch=p, spine=(s - v, 0, 0), neck=(n, 0, 0), l=j(), r=j(), al=a(), ar=a()); hy += lerp(.02, .055, min(1, s / 60)) - gravite(b, P)[1]
            w3 = b.solve([(P, 1)])[1]['hand_l']; ex += k * max(0, math.degrees((bord + .055 + w3.y) / b.arm))      # les mains passent devant la marche
        return P
    return Clip([K(t, None) for t in (0, 1.3, 2.4, 3.5, BAS, 6.9, 9.8, 11.4)] + [K(F, None)], fn=f, dur=F, view=80, elev=8, props=[Prop('marche', at=(0, bord - .20, 0), size=(.62, .40, h))])
