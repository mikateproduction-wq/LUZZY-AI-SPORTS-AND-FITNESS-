"""Montée sur la pointe des pieds face au mur : les deux talons montent, pause en haut, descente lente jusqu'au talon posé. Le corps reste droit et avance juste au-dessus des orteils."""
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

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def clip(b):
    u, D = b.u, 4.8; X = b.hipw * .92; HAUT = 46; k = rad(5); J = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(k)) - .001      # jambe presque tendue, longueur constante
    y0 = .040 * u; y1 = cheville(b, 0, HAUT)[0] + .022 * u                                                                                     # hanches : milieu du pied, puis au-dessus des orteils
    ZM = b.ankle + J + b.shh - .05 * u; W = y0 + b.shy + .02 * u + .94 * b.arm + b.wristz
    mur = Palm(b.shw * .98, W, ZM, dir=(0, 0, 1), normal=(0, 1, 0), elbow=(.40, -.25, -1))
    def f(b, w):
        t = w * D; h = piste(t, (.3, 0), (1.45, HAUT), (2.3, HAUT), (4.5, 0)); m = piste(t, (.2, 0), (1.35, 1), (2.35, 1), (4.5, 0))
        ay, az = cheville(b, 0, h); y = lerp(y0, y1, m); z = az + math.sqrt(J * J - (y - ay) ** 2); p = math.degrees(math.atan2(y - ay, J))     # cheville, hanches et épaules alignées
        j = Plant(X, 0, yaw=5, heel=h, knee=(.09, 1, .05)); return Pose(hips=(0, y, z), pitch=p, neck=(-p, 0, 0), l=j, r=j, al=mur, ar=mur)
    return Clip(fn=f, dur=D, view=108, props=[Prop('mur', at=(0, W, 0), size=(1.5, .07, 2.15))])
