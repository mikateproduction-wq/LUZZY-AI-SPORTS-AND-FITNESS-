"""Étirement du quadriceps debout, main au mur : la main prend la cheville, le talon vient vers la fesse, genoux serrés, bassin rentré ; puis l'autre jambe."""
from poses import *
import bisect

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def piste(t, *pts):
    """Courbe lisse passant par pts = (t, valeur ou triplet) : aucun dépassement, paliers immobiles."""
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

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * lerp(d0.length, d1.length, k); h = h0.to_quaternion().slerp(h1.to_quaternion(), k); fd, nm = h @ f0, h @ b.m0[s]
    return Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=tri(R['spine_03'].transposed() @ p0.lerp(p1, k)), curl=lerp(G0.curl, G1.curl, k))

def fondu(b, P, s, A, B, k):
    """Jambe s de la pose P entre deux intentions A et B (k de 0 à 1) : cheville, direction du genou et pointe du pied se mélangent."""
    if k <= 0 or k >= 1: return B if k >= 1 else A
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []
    for g in (A, B):
        R, p = b.solve([(P.but(**{s: g}), 1)]); h, c, a = p[f'thigh_{s}'], p[f'calf_{s}'], p[f'foot_{s}']; x = (a - h).normalized(); m = c - h; m -= x * m.dot(x)
        q.append((a, m.normalized(), math.degrees((R[f'foot_{s}'] @ b.foot0[s]).angle(c - a)) - 90))
    return Ankle(tri(q[0][0].lerp(q[1][0], k)), 'monde', pole=tri(q[0][1].lerp(q[1][1], k)), foot=lerp(q[0][2], q[1][2], k))

def clip(b):
    u, H = b.u, 6.9; X = b.hipw * .85; z0 = b.hip_h(4) - .008; W = b.shy + .92 * b.arm + b.wristz; ZM = z0 + b.shh - .10 * u
    mur = lambda: Palm(b.shw * .95, W, ZM, dir=(0, 0, 1), normal=(0, 1, 0), elbow=(.45, -.25, -1))
    PLI = 149 if b.name == 'homme' else 152
    PG = PLI - (5 if b.name == 'homme' else 3)
    prise = Hand((.044 * u, .018 * u, -b.L2 + (.026 if b.name == 'homme' else -.012) * u), 'tibia', dir=(-.10, .78, .62), normal=(-1, -.30, 0), elbow=(.45, -1, .1), curl=.55)
    def cote(t):
        """Appui sur la jambe droite, main droite au mur ; la main gauche prend la cheville gauche."""
        dx = piste(t, (.1, 0), (.8, -X * .72), (5.75, -X * .72), (6.65, 0)); r = piste(t, (1.6, 0), (2.6, 1), (4.9, 1), (5.6, 0)); v = math.sin(4 * math.pi * t / H); pr = piste(t, (.8, 0), (1.5, 8), (1.7, 8), (2.6, 3), (4.7, 3), (5.35, 8), (6.2, 0))
        P = Pose(hips=(dx, 0, z0 - .004 * u), pitch=1 - 6 * r, spine=(5.5 * r - 1 - v, pr, 0), neck=(.7 * v, -.6 * pr, 0), shrug=-.7 * pr, r=Plant(X, .0, yaw=3), ar=mur())
        m = piste(t, (.45, 0), (.95, 1), (5.95, 1), (6.45, 0)); sol = Plant(X, -.03 * u * m, .13 * u * m, yaw=3, heel=26 * m)
        air = Leg(*piste(t, (.7, (15, 1, 2, 44, 0)), (1.0, (21, 1, 2, 95, 12)), (1.5, (7, 0, 1, PG, 28)), (1.7, (6, 0, 1, PG, 28)), (2.6, (-4, -1, 0, PLI - 2, 32)), (3.3, (-6, -1, 0, PLI, 32)), (4.7, (-6, -1, 0, PLI, 32)), (5.35, (7, 0, 1, PG, 28)), (5.85, (21, 1, 2, 95, 12)), (6.2, (15, 1, 2, 44, 0))))
        P.l = fondu(b, P, 'l', sol, air, piste(t, (.72, 0), (1.15, 1), (5.75, 1), (6.18, 0)))
        bas = Arm(2, 15, 0, 34, pron=20, curl=.15); P.al = bas
        e = piste(t, (.2, 0), (.55, 1), (6.25, 1), (6.7, 0)); m = mur(); m.y -= .11 * u * e; m.dir = (0, -.35 * e, 1); m.normal = (0, 1, .35 * e); g = melange(b, P, 'l', m, bas, piste(t, (.35, 0), (1.15, 1), (5.65, 1), (6.45, 0))); P.al = melange(b, P, 'l', g, prise, piste(t, (.85, 0), (1.5, 1), (5.3, 1), (5.85, 0)))
        return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=106, props=[Prop('mur', at=(0, W, 0), size=(1.5, .07, 2.15))])
