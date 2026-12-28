"""Nordic curl assisté : talons bloqués, bras croisés, descente lente freinée par les ischio-jambiers, retour avec les mains."""
from poses import *
import bisect
G = 9.81                                                     # vol : chute libre réelle du bassin

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur[, pente ou (pente d'arrivée, pente de départ)])]. Sans pente donnée : aucun dépassement, paliers immobiles."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j, depart):
        if len(pts[j]) > 2 and pts[j][2] is not None: return pts[j][2][depart] if isinstance(pts[j][2], tuple) else pts[j][2]
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i, 1) * h[i], pente(i + 1, 0) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def pied(b, x, ay, az, heel, yaw, hanche):
    """Pied dont la cheville est en (ay, az), genou plié dans le plan de la jambe et dans l'axe du pied. hanche = (avant, haut)."""
    y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[0], az - hanche[1]
    return Plant(x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw)) * math.hypot(dy, dz), -dz, dy))

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; lim = .011; long = .985 * b.arm; bout = lambda R, p: min((p[n] + R[n] @ (b.t[n] - b.h[n])).z for n in (f'{f}_03_{s}' for f in FINGERS + ('thumb',))); f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); lim = min(lim, bout(R, p)) if isinstance(g, Palm) else lim; e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'lowerarm_{s}'].transposed() @ R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * min(long, lerp(d0.length, d1.length, k)); po = tri(R['spine_03'].transposed() @ p0.lerp(p1, k))
    R, p = b.solve([(P.but(**{'a' + s: Hand(tri(w), 'monde', elbow=po)}), 1)]); h = R[f'lowerarm_{s}'] @ h0.to_quaternion().slerp(h1.to_quaternion(), k).to_matrix(); fd, nm = h @ f0, h @ b.m0[s]      # le poignet passe d'un pli à l'autre, sans se casser
    H = Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=po, curl=max(0, lerp(G0.curl, G1.curl, k / .55) if isinstance(G1, Palm) else lerp(G0.curl, G1.curl, (k - .45) / .55) if isinstance(G0, Palm) else lerp(G0.curl, G1.curl, k)))      # doigts ouverts près du sol
    if w.z < .35:                                            # la main se présente au-dessus du sol : aucun doigt ne le traverse
        H.pos = (H.pos[0], H.pos[1], H.pos[2] + max(0, lim - bout(*b.solve([(P.but(**{'a' + s: H}), 1)]))))
    return H

def clip(b):
    """Nordic curl assisté : talons bloqués sous une barre, bras croisés, le corps droit descend lentement ; les mains prennent le relais près du sol et repoussent."""
    u = b.u; x = b.hipw * .95; K0 = 0; S = b.L1 + b.shh; mx = b.shw * 1.12; mid = lambda P: (b.solve([(P, 1)]), b.F['poitrine'][1])[1]
    jam = Kneel(x, K0, toes='plat'); tronc = np.isin(b.domb, [b.gi[g] for g in ('spine_01', 'spine_02', 'spine_03')])
    def corps(a):                                            # a = angle du corps (genoux, hanches, épaules alignés) avec la verticale
        return Pose(hips=(0, K0 + b.L1 * math.sin(rad(a)), b.kneez + b.L1 * math.cos(rad(a))), pitch=a - 5, spine=(6, 0, 0), neck=(-4 - 14 * a / 80, 0, 0), l=jam, r=jam)
    creux = lambda a: b.skin(*b.solve([(corps(a), 1)]), tronc)[:, 2].min()
    lo, hi = 60, 95
    for _ in range(14): a = (lo + hi) / 2; lo, hi = (a, hi) if creux(a) > (.075 if b.name == 'homme' else .06) else (lo, a)
    BAS = lo; ym = -mid(corps(BAS)).y - .02 * u; po = (.72, -.45, -.72); sol = lambda: Palm(mx, ym, elbow=po)
    def loin(a): p = b.solve([(corps(a), 1)])[1]['upperarm_l']; return math.dist(p, (mx, -ym, b.wristz)) > .975 * b.arm
    lo, hi = 30, BAS
    for _ in range(16): a = (lo + hi) / 2; lo, hi = (a, hi) if loin(a) else (lo, a)
    TO = hi                                                  # angle où les mains touchent le sol, bras presque tendus
    T0, T1, T2, T3, T4, T5, T6, T7, FIN = .35, 3.35, 3.85, 4.75, 5.0, 5.75, 6.15, 7.15, 7.5
    LI = TO - 9; w = (BAS - TO) / (T3 - T2) * 1.15
    AN = [(0, 3), (T0, 3), (T1, LI, 13), (T2, TO, w), (T3, BAS), (T4, BAS), (T5, TO, -62), (T7, 3), (FIN, 3)]
    def croise(s):                                           # mains sur les épaules opposées, avant-bras croisés devant la poitrine
        d = 0 if s == 'l' else 1; return Hand((-.105 * u, (.122 + .042 * d) * u, (-.085 - .045 * d) * u), 'poitrine', dir=(-.86, -.10, .50), normal=(-.12, -1, 0), elbow=(.55, .35, -1), curl=.12)
    def pose(b, v):
        t = (v % 1) * FIN; P = corps(piste(t, AN)); k = piste(t, [(T1 - .18, 0), (T2, 1), (T5, 1), (T5 + .85, 0)])
        devant = Arm(58, 6, 0, 66, curl=.1)                  # passage : avant-bras décroisés devant la poitrine
        for s in 'lr':
            c = croise(s); g = c if k <= 0 else sol() if k >= 1 else melange(b, P, s, c, devant, piste(k, [(0, 0), (.5, 1)])) if k < .5 else melange(b, P, s, devant, sol(), piste(k, [(.5, 0), (1, 1)]))
            setattr(P, 'a' + s, g)
        return P
    b.solve([(corps(3), 1)]); R, p = b.solve([(corps(3), 1)]); yc = -p['foot_l'].y
    return Clip(fn=pose, dur=FIN, view=68, props=[Prop('tapis', at=(0, .22 * u, 0), size=(.75, 1.95, .012)), Prop('barre', at=(0, yc + .045 * u, 0), size=(.95, .02, round(.118 * u, 3)))])
