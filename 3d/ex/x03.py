"""Extension de hanche debout, mains légères au mur : la jambe tendue part derrière, tenue 1 s, descente lente sans poser le pied, deuxième répétition, puis l'autre jambe."""
from poses import *
import bisect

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

def fondu(b, P, s, A, B, k):
    """Jambe s de la pose P entre deux intentions A et B (k de 0 à 1) : cheville, direction du genou et pointe du pied se mélangent."""
    if k <= 0 or k >= 1: return B if k >= 1 else A
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []
    for g in (A, B):
        R, p = b.solve([(P.but(**{s: g}), 1)]); h, c, a = p[f'thigh_{s}'], p[f'calf_{s}'], p[f'foot_{s}']; x = (a - h).normalized(); m = c - h; m -= x * m.dot(x)
        q.append((a, m.normalized(), math.degrees((R[f'foot_{s}'] @ b.foot0[s]).angle(c - a)) - 90))
    return Ankle(tri(q[0][0].lerp(q[1][0], k)), 'monde', pole=tri(q[0][1].lerp(q[1][1], k)), foot=lerp(q[0][2], q[1][2], k))

def clip(b):
    u, H = b.u, 7.4; X = b.hipw * .80; k = rad(11); J = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(k))      # genou d'appui souple
    y0, zs = .028 * u, b.ankle + J + b.shh; W = y0 + b.shy + .92 * b.arm + b.wristz; ZM = zs - .09 * u
    mur = Palm(b.shw * .98, W, ZM, dir=(0, 0, 1), normal=(0, 1, 0), elbow=(.45, -.25, -1)); PENCHE, ARR = 8, 28                # bassin à peine penché, buste droit, jambe à 28° derrière la verticale
    def cote(t):
        """Appui sur la jambe droite, la gauche travaille. e = extension (0 : pied sous le bassin sans toucher le sol, 1 : jambe tendue derrière)."""
        dx = piste(t, (.05, 0), (.7, -X * .74), (6.55, -X * .74), (7.3, 0)); e = piste(t, (.55, 0), (1.55, 1), (2.6, 1), (3.95, 0), (4.0, 0), (4.95, 1), (6.0, 1), (7.0, 0)); p = PENCHE * e
        y = y0 + .012 * u * e; z = b.ankle + math.sqrt(J * J - y * y - (b.hipw - X - dx) ** 2)
        P = Pose(hips=(dx, y, z), pitch=p, spine=(-4 * e, 0, 0), neck=(-.4 * p, 0, 0), r=Plant(X, 0, yaw=4, knee=(.07, 1, .05)), al=mur, ar=mur)
        air = Leg(lerp(10, -ARR, e) + p, lerp(1, 2, e), 3, lerp(30, 3, e) + 10 * math.sin(math.pi * e), lerp(-18, -4, e * e))      # cheville fléchie : la pointe ne frotte pas
        m = piste(t, (.30, 0), (.75, 1), (6.75, 1), (7.2, 0)); sol = Plant(X, .0, .03 * u * m, yaw=4, heel=14 * m, knee=(.07, 1, .05))
        P.l = fondu(b, P, 'l', sol, air, piste(t, (.42, 0), (.90, 1), (6.62, 1), (7.08, 0))); return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=106, props=[Prop('mur', at=(0, W, 0), size=(1.5, .07, 2.15))])
