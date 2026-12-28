"""Étirement du mollet au mur : un pied en arrière, talon au sol, genou tendu (jumeaux), puis genou arrière plié (soléaire) ; puis l'autre jambe."""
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

def clip(b):
    u, H = b.u, 6.8; X = b.hipw * .92; z0 = b.hip_h(5) - .006; sn, cs = (lambda a: math.sin(rad(a))), (lambda a: math.cos(rad(a)))
    L = b.leg * .9985; yg = -.13 * u; S = -yg + L * sn(29); g1 = (yg, b.ankle + L * cs(29)); g2 = (-S + b.L2 * sn(41) + b.L1 * sn(11), b.ankle + b.L2 * cs(41) + b.L1 * cs(11))     # hanches : genou arrière tendu, puis plié
    ep = lambda y, p: y + b.shh * sn(p) + b.shy; W = ep(g2[0], 13) + .955 * b.arm + b.wristz; ZM = g1[1] + b.shh * .94 + .0 * u
    mur = Palm(b.shw * .98, W, ZM, dir=(0, 0, 1), normal=(0, 1, 0), elbow=(.5, -.2, -1))
    def cote(t):
        """Pied gauche en arrière."""
        h = piste(t, (.2, (0, z0)), (1.55, g1), (3.0, g1), (3.8, g2), (5.15, g2), (6.45, (0, z0))); p = piste(t, (.2, 1), (1.55, 21), (3.0, 21), (3.8, 13), (5.15, 13), (6.45, 1)); v = math.sin(4 * math.pi * t / H)
        dx = piste(t, (0, 0), (.5, -X * .55), (1.0, -X * .5), (1.6, -X * .1), (5.0, -X * .1), (5.6, -X * .5), (6.1, -X * .55), (6.7, 0))
        P = Pose(hips=(dx, *h), pitch=p, spine=(-v, 0, 0), neck=(-.42 * p + .7 * v, 0, 0), al=mur, ar=mur, r=Plant(X, 0, yaw=2, knee=(.035, 1, .1)))
        w = piste(t, (.35, 0), (1.1, 1), (5.55, 1), (6.35, 0)); tal = piste(t, (.25, 0), (.5, 20), (1.05, 34), (1.6, 0), (5.1, 0), (5.6, 36), (6.0, 16), (6.4, 0))
        ay, az = cheville(b, -S * w, tal, .055 * u * max(0, math.sin(math.pi * w)) ** 1.3); P.l = pied(b, X, ay, az, tal, 1, h); return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=102, props=[Prop('mur', at=(0, W, 0), size=(1.5, .07, 2.15))])
