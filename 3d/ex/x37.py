"""Figure 4 debout près d'un mur : cheville croisée au-dessus du genou d'appui, on s'assoit en arrière dos long, tenue, puis l'autre jambe."""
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
    u, H = b.u, 7.2; X = b.hipw * .80; W = b.shw + b.wristz + .58 * b.arm; ZM = b.stand + b.shh - .22 * u
    mur = Palm(W, .20 * u, ZM, dir=(0, .85, .5), normal=(1, 0, 0), elbow=(.35, -.5, -1)); pend = Arm(0, 8, 0, 14); taille = Hand((b.hipw + .055 * b.u, .035, .115 * b.u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    cuisse_r = np.isin(b.domb, [b.gi[n] for n in ('thigh_r', 'calf_r')]); HT = -b.L1 + .125 * u
    def dessus(P):
        """Point où la cheville gauche repose, juste au-dessus du genou droit : (dehors gauche, avant, haut) dans le monde."""
        R, p = b.solve([(P, 1)]); Q, o = b.F['cuisse_r']; Qn = np.array(Q); v = (b.skin(R, p, cuisse_r) - np.array(o)) @ Qn; m = (np.abs(v[:, 2] - HT) < .035) & (np.abs(v[:, 0]) < .03)
        r = -v[m][:, 1].min(); return Q, o, r
    R0 = dessus(Pose(hips=(0, 0, b.hip_h(4)), l=Plant(X, 0), r=Plant(X, 0)))[2]                              # épaisseur de la cuisse à cet endroit
    def jambes(t):
        """Appui à droite, cheville gauche sur la cuisse droite. Bras ajoutés ensuite."""
        a = piste(t, (.3, 3), (1.6, 13), (2.95, 45), (3.7, 48), (4.9, 48), (6.0, 12), (6.9, 3)); s = .42 * a; k = (a - 3) / 45; c = doux((t - .75) / 1.0) - doux((t - 5.75) / .95); v = math.sin(4 * math.pi * t / H)
        dx = piste(t, (.1, 0), (.8, -X * .78), (6.1, -X * .78), (6.95, 0)); y = b.L2 * math.sin(rad(s)) - b.L1 * math.sin(rad(a)); z = b.ankle + b.L2 * math.cos(rad(s)) + b.L1 * math.cos(rad(a)) - .006
        P = Pose(hips=(dx, y, z), pitch=1 + 34 * k, spine=(-4 * k - v, 0, 0), neck=(-15 * k + .7 * v, 0, 0), r=Plant(X, 0, yaw=4, knee=(.07, 1, .1)))
        Q, o, _ = dessus(P); q = o + Q @ V((-.035 * u, -(R0 + .034 * u), HT)); fin = (q.x, -q.y, q.z)      # la malléole dépasse à peine de la cuisse, le pied est dans le vide
        w = piste(t, (.62, 0), (1.75, 1), (5.65, 1), (6.75, 0)); d0 = (X, 0, b.ankle)
        ct = piste(w, (0, d0), (.13, (X, .02 * u, .185 * u)), (.32, (X + .01 * u, .12 * u, .32 * u)), (.68, (X * .55, .33 * u, .66 * u)), (1, (0, 0, 0))); m = piste(w, (.68, 0), (1, 1)); ct = tuple(i + j * m for i, j in zip(ct, fin)) if w > .68 else ct
        air = Ankle(ct, 'monde', pole=piste(w, (0, (.05, 1, .1)), (.45, (.35, 1, .25)), (1, (1, .22 - .1 * k, .02 + .12 * k))), foot=piste(w, (0, 0), (.3, 22), (.7, 14), (1, 4)))
        m = piste(w, (0, 0), (.16, 1)); sol = Plant(X, .02 * u * m, .11 * u * m, yaw=4, heel=20 * m, knee=(.07, 1, .1)); P.l = fondu(b, P, 'l', sol, air, piste(w, (.07, 0), (.28, 1))); return P
    def f(b, w):
        t = w * 2 * H; P = jambes(t) if t < H else jambes(t - H).mirror(); P.ar = mur; P.al = pend; P.al = melange(b, P, 'l', pend, taille, piste(t, (.35, 0), (1.25, 1), (2 * H - 1.25, 1), (2 * H - .3, 0))); return P
    return Clip(fn=f, dur=2 * H, view=28, props=[Prop('mur', at=(-W, 0, 0), size=(1.7, .07, 2.15), yaw=90)])
