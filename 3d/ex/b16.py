"""Étirement des fléchisseurs de hanche, un genou au sol : bassin rentré, hanches vers l'avant, bras du côté du genou posé en l'air, tenue, puis l'autre côté."""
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

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def pied(b, x, ay, az, heel, yaw, hanche, ouvre=0):
    """Pied dont la cheville est en (ay, az), genou plié dans l'axe du pied. hanche = (avant, haut) ; ouvre = genou vers l'extérieur."""
    y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[0], az - hanche[1]; n = math.hypot(dy, dz)
    return Plant(x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=((math.sin(rad(yaw)) + ouvre) * n, -dz, dy))

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * lerp(d0.length, d1.length, k); h = h0.to_quaternion().slerp(h1.to_quaternion(), k); fd, nm = h @ f0, h @ b.m0[s]
    return Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=tri(R['spine_03'].transposed() @ p0.lerp(p1, k)), curl=lerp(G0.curl, G1.curl, k))

def clip(b):
    u, H, x = b.u, 7.2, b.hipw; AV = b.L1 * math.sin(rad(25)); D = .03 * u
    ag, zg = cheville(b, 0, 66)[1], b.kneez; G = (-math.sqrt(b.L2 ** 2 - (zg - ag) ** 2), ag, 66)          # pied du genou posé, orteils accrochés : (avant, haut, talon)
    E = (AV + b.L1 * .985 - b.L2 * math.sin(rad(12)), b.ankle, 0)                                          # pied avant : tibia presque vertical pendant l'étirement
    def recule(w):                                                                                         # w : 0 = pied devant à plat, 1 = genou posé
        return piste(w, (0, E), (.22, (E[0] * .86, b.ankle + .05 * u, 14)), (.58, (E[0] * .10, .212 * u, 52)), (.82, (G[0] * .72, .175 * u, 62)), (1, G)), x + .02 * u + .045 * u * math.sin(math.pi * w) ** 2 - .02 * u * doux(w)
    taille = Hand((b.hipw + .055 * b.u, .035, .115 * b.u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    cuisse = lambda k: Hand((0, b.thighr + .022 + .155 * u * k, -b.L1 + (.15 - .035 * k) * u), 'cuisse', dir=(-.12, .1, -1), normal=(0, -1, 0), elbow=(.7, -.6, -.4))
    def cote(t):
        """Genou droit au sol, pied gauche devant. À la fin : genou gauche au sol, pied droit devant."""
        y = piste(t, (0, 0), (.85, 0), (2.1, AV), (4.45, AV), (5.45, 0)); h = (y, b.kneez + math.sqrt(b.L1 ** 2 - y * y))
        dx = piste(t, (0, -D), (.8, 0), (4.7, 0), (5.35, -D), (6.1, -D), (6.55, D)); r = piste(t, (.15, 0), (.85, 1), (4.7, 1), (5.4, 0)); v = math.sin(4 * math.pi * t / H)
        c = piste(t, (1.9, 0), (2.95, 1), (4.3, 1), (5.2, 0))
        P = Pose(hips=(dx, *h), pitch=4 - 11 * r, spine=(-4 + 10 * r - 3 * c - v, 9 * c, 0), neck=(.7 * v + 2 * c, -4 * c, 0))
        a, xl = recule((t - 5.2) / 1.0); P.l = pied(b, xl, *a, 2, h); a, xr = recule(1 - (t - 6.15) / 1.0); P.r = pied(b, xr, *a, 2, h)
        haut = Arm(*piste(t, (1.75, (14, 16, 0, 40, 0)), (2.35, (88, 8, 0, 22, 0)), (2.95, (176, -2, 0, 5, 0)), (4.25, (176, -2, 0, 5, 0)), (4.85, (88, 8, 0, 22, 0)), (5.4, (14, 16, 0, 40, 0))), curl=.08)
        k = doux((t - 4.75) / .75); P.al = melange(b, P, 'l', cuisse(k), taille, k)
        P.ar = melange(b, P, 'r', taille, haut, piste(t, (1.65, 0), (2.2, 1), (5.0, 1), (5.5, 0))) if t < 6 else (lambda k: melange(b, P, 'r', taille, cuisse(1 - k), k))(doux((t - 6.42) / .78))
        return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=68, props=[Prop('tapis', at=(0, .10 * u, 0), size=(.80, 1.75 * u, .012))])
