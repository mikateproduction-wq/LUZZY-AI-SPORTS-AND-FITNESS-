"""L-sit au sol : assis, mains à plat près des hanches ; on pousse bras tendus (talons encore au sol), puis les jambes montent à l'horizontale, tenue, retour."""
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
    X, F = .062, 9.2; mx = b.hipw + b.thighr + .05; TAL = .058
    def corps(hz, lean, za, k, wy, souffle=0, pointe=28, epaule=-9):
        y = math.sqrt((k * b.leg) ** 2 - (za - hz) ** 2 - (b.hipw - X) ** 2); j = Ankle((X, y, za), pole=(.04, .1, 1), foot=pointe); m = lambda: Palm(mx, wy, dir=(.12, 1, 0), elbow=(.45, -1, .1))
        return Pose(hips=(0, 0, hz), pitch=.45 * lean, spine=(.55 * lean - souffle, 0, 0), neck=(-.62 * lean + .7 * souffle, 0, 0), l=j, r=copy.deepcopy(j), al=m(), ar=m(), shrug=epaule)
    P = corps(.10, 8, TAL, .99, .05).but(rest=('fesses',)); R, p = b.solve([(P, 1)]); hs = (p['pelvis'] - R['pelvis'] @ (b.h['pelvis'] - b.hip0)).z; ht = hs + .082 * b.u
    def penche(hz, za, k, wy, tendu, ep):                    # buste incliné juste assez pour que le bras ait la longueur voulue
        lo, hi = 0, 75
        for _ in range(14):
            m = (lo + hi) / 2; _, p = b.solve([(corps(hz, m, za, k, wy, epaule=ep), 1)]); lo, hi = (m, hi) if (p['upperarm_l'] - V((mx, -wy, b.wristz))).length > tendu * b.arm else (lo, m)
        return hi
    wy = .08
    for _ in range(5): L1 = penche(ht, ht + .01, .996, wy, .994, -9); wy = gravite(b, corps(ht, L1, ht + .01, .996, wy))[1] - .2 * b.palm    # centre de gravité au-dessus des paumes
    talon = np.isin(b.domb, [b.gi['foot_l'], b.gi['ball_l']]); L0 = penche(hs, TAL, .99, wy, .985, -2)
    def f(b, w):
        t = w * F; m = piste(t, (.5, 0), (1.5, 1), (7.2, 1), (8.5, 0)); j = piste(t, (1.35, 0), (2.5, 1), (6.3, 1), (7.4, 0)); k = piste(t, (.5, .99), (1.4, .985), (1.95, .95), (2.8, .996), (6.2, .996), (6.9, .965), (7.5, .985), (8.5, .99))
        v = 1.3 * math.sin(math.pi * (t - 2.8) / 1.7) ** 2 if 2.8 < t < 6.2 else 0; hz = lerp(hs, ht, m); zt = TAL; g = lambda z: corps(hz, lerp(L0, L1, m), z, k, wy, v, lerp(14, 34, j), lerp(-2, -9, m))
        if j < 1:
            for _ in range(3): zt += .002 - float(b.skin(*b.solve([(g(zt), 1)]), talon)[:, 2].min())       # talons juste au contact du sol
        return g(lerp(zt, ht + .01, j))
    return Clip([K(t, None) for t in (0, 1.0, 1.5, 2.0, 2.8, 4.5, 6.9, 7.8)] + [K(F, None)], fn=f, dur=F, view=76, elev=3, props=[Prop('tapis', at=(0, .34 * b.u, 0), size=(.95, 1.75, .012))])
