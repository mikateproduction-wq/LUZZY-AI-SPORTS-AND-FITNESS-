"""Élévations latérales : les bras montent sur les côtés jusqu'à hauteur d'épaule, coudes légèrement pliés, pause, descente lente et contrôlée."""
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

def bras(u, v, coude, **k):
    """Arm à partir de directions dans le repère de la poitrine (dehors, avant, haut) : u = haut du bras, v = côté vers lequel le coude plie."""
    a = math.asin(max(-1, min(1, u[0]))); f = math.atan2(u[1], -u[2]); q = Rx(-math.degrees(f)) @ Ry(-math.degrees(a)); w = q.transposed() @ V((v[0], -v[1], v[2]))
    return Arm(math.degrees(f), math.degrees(a), math.degrees(math.atan2(w.x, -w.y)), coude, **k)

def clip(b):
    D, PLAN = 4.8, 14; c, s = (lambda x: math.cos(rad(x))), (lambda x: math.sin(rad(x)))      # plan des bras : 14° en avant du plan des épaules, naturel pour l'épaule
    pied = Plant(b.hipw * 1.1, 0, yaw=8, knee=(.14, 1, .05))
    def f(b, w):
        t = w * D; k = piste(t, (.3, 0), (1.6, 1), (2.35, 1), (4.5, 0)); a = lerp(8, 87, k); v = (-s(PLAN), c(PLAN), 0)
        m = bras((s(a) * c(PLAN), s(a) * s(PLAN), -c(a)), v, lerp(13, 17, k), curl=.9)
        return Pose(hips=(0, .012, b.hip_h(6) - .004), pitch=0, neck=(0, 0, 0), l=pied, r=pied, al=m, ar=m)
    return Clip(fn=f, dur=D, view=18, elev=6)
