"""Horloge sur une jambe : genou souple, mains aux hanches, le pied libre touche 12 h, 3 h, 6 h et 9 h (croisé derrière), puis l'autre jambe."""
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
    u, H = b.u, 6.9; X = .080; C, R = .55 * b.foot, .325 * u; T12, T3, T6, T9 = 1.55, 2.65, 3.75, 4.95
    main = lambda: Hand((b.hipw + .055 * u, .035, .115 * u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    def cote(t):
        """Appui à gauche, pied droit libre. Points du pied libre : (vers la droite, avant, haut) de l'avant du pied."""
        tap = lambda T, p: ((T - .07, p), (T + .07, p)); z = .055 * u; f = b.foot
        x, y, h = piste(t, (.45, (X, f, 0)), (.95, (.6 * X, f + .10 * u, z)), *tap(T12, (0, C + R, 0)), (2.1, (.74 * R, C + .74 * R, z)), *tap(T3, (R, C, 0)), (3.2, (.76 * R, C - .74 * R, z)), *tap(T6, (.01, C - R, 0)), (4.35, (-.42 * R, C - 1.0 * R, z)), *tap(T9, (-.84 * R, C - .07 * u, 0)), (5.45, (-.42 * R, C - 1.0 * R, z)), (5.95, (.10 * u, C - .55 * R, z)), (6.5, (X, f, 0)))
        he = piste(t, (.4, 0), (.85, 24), *tap(T12, 10), *tap(T3, 24), *tap(T6, 50), *tap(T9, 44), (5.9, 32), (6.5, 0)); w = piste(t, (.05, 0), (.62, 1), (6.25, 1), (6.85, 0))
        g = piste(t, (0, 6), (.9, 15), *tap(T12, 30), (2.1, 23), *tap(T3, 34), (3.2, 24), *tap(T6, 32), (4.35, 34), *tap(T9, 43), (5.9, 18), (6.8, 6))
        pi, ro, la = piste(t, (.5, (1, 0, 0)), *tap(T12, (0, 0, 0)), *tap(T3, (4, 4, 0)), *tap(T6, (13, 1, -8)), *tap(T9, (12, -2, -26)), (6.5, (1, 0, 0)))
        d = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(g))); hx, hy = X * w, 0
        for _ in range(4):
            hz = b.ankle + math.sqrt(d * d - hy * hy - (hx + b.hipw - X) ** 2); az = b.ballz + h + b.foot * math.sin(rad(he)); dy, dz = y - b.foot - hy, az - hz
            P = Pose(hips=(hx, hy, hz), pitch=pi, roll=ro, yaw=la, spine=(0, -.6 * ro, -.7 * la), neck=(-.4 * pi + 5 * w, -.3 * ro, -.3 * la), l=Plant(X, 0, yaw=4, knee=(.07, 1, .1)), r=Plant(x, y - b.foot, h, yaw=3, heel=he, knee=(.06, -dz, dy)), al=main(), ar=main())
            cx, cy, _ = gravite(b, P); hx += lerp(0, X + .004, w) - cx; hy += lerp(.03, .05, w) - cy
        return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    marques = [Prop('tapis', at=(i * R, C + j * R, .002), size=(.13, .13, .012)) for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0))]
    return Clip([K(t, None) for t in (0, T12, T3, T6, T9, H + T12, H + T3, H + T9)] + [K(2 * H, None)], fn=f, dur=2 * H, view=24, elev=16, props=marques)
