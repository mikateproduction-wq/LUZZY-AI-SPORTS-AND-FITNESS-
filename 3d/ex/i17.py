"""Posture de l'arbre : appui sur une jambe, l'autre pied posé sur le haut du mollet (jamais sur le genou), mains jointes à la poitrine puis au-dessus de la tête ; puis l'autre côté."""
from poses import *
from mathutils.bvhtree import BVHTree

T = 7.1                                                             # durée d'un côté
s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def palier(t, a, b_, c, d): return s5((t - a) / (b_ - a)) - s5((t - c) / (d - c))      # 0, monte de a à b, tient, redescend de c à d
def courbe(t, pts):
    """Courbe lisse sans dépassement par pts = [(t, n-uplet)] ; vitesse nulle aux deux bouts."""
    if t <= pts[0][0]: return pts[0][1]
    if t >= pts[-1][0]: return pts[-1][1]
    i = max(j for j, p in enumerate(pts) if p[0] <= t); X = [p[0] for p in pts]; out = []
    for q in range(len(pts[0][1])):
        Y = [p[1][q] for p in pts]; h = [b_ - a for a, b_ in zip(X, X[1:])]; d = [(b_ - a) / c for a, b_, c in zip(Y, Y[1:], h)]
        def pente(j):
            if j in (0, len(X) - 1) or d[j - 1] * d[j] <= 0: return 0
            a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
        u = (t - X[i]) / h[i]; out.append((1 + 2 * u) * (1 - u) ** 2 * Y[i] + u * (1 - u) ** 2 * h[i] * pente(i) + u * u * (3 - 2 * u) * Y[i + 1] + u * u * (u - 1) * h[i] * pente(i + 1))
    return tuple(out)

def cdm(b, P):
    """Centre de masse approché (gauche, avant)."""
    R, p = b.solve([(P, 1)]); m = lambda x, y, k: p[x].lerp(p[y], k); h = (p['thigh_l'] + p['thigh_r']) / 2; e = (p['upperarm_l'] + p['upperarm_r']) / 2; S = [(.081, p['head'] + R['head'] @ V((0, 0, .08))), (.497, h.lerp(e, .5))]
    for s in 'lr': S += [(.028, m(f'upperarm_{s}', f'lowerarm_{s}', .44)), (.022, m(f'lowerarm_{s}', f'hand_{s}', .68)), (.100, m(f'thigh_{s}', f'calf_{s}', .43)), (.0465, m(f'calf_{s}', f'foot_{s}', .43)), (.0145, m(f'foot_{s}', f'ball_{s}', .5))]
    M = sum(w for w, _ in S); c = sum((q * (w / M) for w, q in S), V((0, 0, 0))); return c.x, -c.y

def angles(b, P, s):
    """La jambe s de la pose P, décrite en angles libres (flex, abd, rot, genou, pied) : la même position exactement."""
    R, p = b.solve([(P, 1)]); sg = 1 if s == 'l' else -1; pel = R['pelvis'].transposed(); d1, d2 = pel @ (p[f'calf_{s}'] - p[f'thigh_{s}']).normalized(), pel @ (p[f'foot_{s}'] - p[f'calf_{s}']).normalized(); n = d1.cross(d2).normalized()
    if (R[f'thigh_{s}'] @ V((1, 0, 0))).dot(R['pelvis'] @ n) < 0: n = -n
    fl, ab = math.degrees(math.atan2(-d1.y, -d1.z)), math.degrees(math.asin(max(-1, min(1, sg * d1.x)))); lo = (Rx(-fl) @ Ry(-sg * ab)).transposed() @ n; ro = sg * math.degrees(math.atan2(lo.y, lo.x))
    kn = math.degrees(d1.angle(d2)); q2 = Rx(-fl) @ Ry(-sg * ab) @ Rz(sg * ro) @ Rx(kn); f = q2.transposed() @ pel @ R[f'foot_{s}'] @ Rz(sg * b.yaw0[s]); return fl, ab, ro, kn, math.degrees(math.atan2(f[2][1], f[1][1]))

def mains(b, k, h, zh):
    """k : 0 = bras le long du corps, 1 = mains jointes à la poitrine. h : 0 = poitrine, 1 = mains jointes au-dessus de la tête."""
    a = math.radians(lerp(4, 128, k)); x, y, z = lerp(b.shw + .055, .024, k ** 1.6), lerp(.035, .28 * b.u, math.sin(math.pi / 2 * k)), lerp(-(b.arm + b.palm) * .965, -.08 * b.u, k)
    d = V((-.12 * k, math.sin(a), -math.cos(a))).lerp(V((0, .02, 1)), s5(h * 1.3)); y = lerp(y, .045 * b.u, h) + .05 * b.u * math.sin(math.pi * h) * (h < 1); z = lerp(z, zh, h)
    e = V((lerp(.25, .75, k), -.6, -.6)).lerp(V((1, .15, -.1)), h); m = Hand((x, y, z), 'poitrine', dir=tuple(d), normal=(-1, -.12 * k * (1 - h), 0), elbow=tuple(e), curl=lerp(.12, 0, h)); return dict(al=m, ar=m)

def cles(cote, T, trous=(), vites=()):
    """Images clés serrées des deux côtés (30 par seconde, 200 dans les passages « vites »). Dans un « trou » le moteur relie lui-même le pied posé et la jambe libre : les orteils se déroulent."""
    n = round(T * 30); g = {round(T * i / n, 5) for i in range(n + 1)}
    for a, c in vites: m = round((c - a) * 200); g |= {round(a + (c - a) * i / m, 5) for i in range(m + 1)}
    for a, c in trous: g = {t for t in g if t <= a - .004 or t >= c + .004} | {round(a, 5), round(c, 5)}
    un = [(t, cote(t)) for t in sorted(g)]; return [K(t, p, 'lin') for t, p in un] + [K(T + t, p.mirror(), 'lin') for t, p in un[1:]]

def clip(b):
    ec, u = b.hipw * .80, b.u; G = Plant(ec, 0, yaw=4, knee=(.07, 1, 0)); L = b.leg * .9965; z0 = b.hip_h(4) - .012
    def haut(x): return b.ankle + math.sqrt(L * L - (x + b.hipw - ec) ** 2)                      # jambe d'appui tendue, sans verrouiller
    lo, hi = .3 * b.arm, 1.4 * b.arm                                 # mains au-dessus de la tête, coudes souples
    for _ in range(14):
        zh = (lo + hi) / 2; p = b.solve([(Pose(hips=(0, 0, 1), **mains(b, 1, 1, zh)), 1)])[1]; ok = b.err['bras_l'] < 1e-5 and (p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']) > rad(16); lo, hi = (zh, hi) if ok else (lo, zh)
    # pied droit contre l'intérieur du mollet gauche : semelle au contact, orteils vers le bas, talon sous le genou
    faces = np.array([q.vertices[:3] for q in b.ob.data.polygons]); mol = faces[np.isin(b.domb[faces[:, 0]], [b.gi['calf_l'], b.gi['thigh_l']])].tolist(); sem = np.isin(b.domb, [b.gi['foot_r'], b.gi['ball_r']])
    za = b.ankle + b.L2 - .135 * u; X, dx, dy, pt = .02, ec + .03, .0, 40
    def arbre(h=1): return Pose(hips=(dx, dy, haut(dx)), spine=(-2, 0, 0), neck=(2, 0, 0), l=G, r=Ankle((X, -.012 * u, za), pole=(1, .20, 0), foot=pt), **mains(b, 1, h, zh))
    for _ in range(4):
        R, p = b.solve([(arbre(), 1)]); d = p['foot_r'] - p['calf_r']; pt = math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y))); c = cdm(b, arbre()); dx += ec + .004 - c[0]; dy += .045 * u - c[1]
        tr = BVHTree.FromPolygons(b.skin(*b.solve([(arbre(), 1)])).tolist(), mol); a, c = -.12, .20
        for _ in range(9):
            X = (a + c) / 2; g = 1
            for q in b.skin(*b.solve([(arbre(), 1)]), sem)[::2]:
                r = tr.find_nearest(V(q)); g = min(g, r[3] * (1 if (V(q) - r[0]).dot(r[1]) > 0 else -1))
            a, c = (X, c) if g < -.004 else (a, X)
    A0, A1, B0, B1 = .82, 2.05, 5.45, 6.55                           # décollage, pied posé sur le mollet, départ, pied au sol
    fin = angles(b, arbre(), 'r')
    def corps(t):
        x = palier(t, .05, .85, 6.40, 7.05); X_ = dx * x; w = .9 * math.sin(2 * math.pi * (t - 2.1) / 2.9) * palier(t, 2.0, 2.6, 4.8, 5.4)
        return Pose(hips=(X_, lerp(.008, dy, x), lerp(z0, haut(dx), x) if x < 1 else haut(dx)), spine=(-2 * x - w, 0, 0), neck=(2 * x + w * .7, 0, 0), l=G, r=G, **mains(b, palier(t, .30, 1.70, 5.75, 6.95), palier(t, 2.55, 3.70, 4.85, 5.85), zh))
    pousse = lambda t: 30 * palier(t, .42, A0 + .04, B1 - .04, 6.98)
    sol = lambda t: corps(t).but(r=Plant(ec, 0, yaw=4, heel=pousse(t), knee=(.07, 1, 0)))
    v1, v2 = (30, 6, 12, 60, 0), (40, 18, 38, 92, 14); LEVE, POSE = [(A0, angles(b, sol(A0), 'r')), (A0 + .30, v1), (A0 + .62, v2), (A1, fin)], [(B0, fin), (B1 - .62, v2), (B1 - .30, v1), (B1, angles(b, sol(B1), 'r'))]
    def cote(t):                                                     # appui sur la jambe gauche
        if t <= A0 or t >= B1: return sol(t)
        return corps(t).but(r=Leg(*courbe(t, LEVE if t < (A1 + B0) / 2 else POSE)))
    return Clip(cles(cote, T, trous=[(A0, A0 + .20), (B1 - .20, B1)]), view=16, elev=6)
