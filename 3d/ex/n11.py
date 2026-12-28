"""Fentes latérales alternées : pieds joints, grand pas de côté, hanches en arrière, l'autre jambe reste tendue."""
from poses import *

T = 3.0                                                             # durée d'un côté
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: u = max(0, (t - a) / (c - a)); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return pts[-1][1]
def bosse(t, a, c): return math.sin(math.pi * (t - a) / (c - a)) ** 1.3 if a < t < c else 0
def mains(b, k):
    """k = 0 : bras le long du corps ; k = 1 : mains jointes devant la poitrine."""
    a = math.radians(lerp(4, 138, k)); x, y, z = lerp(b.shw + .055, .024, k ** 1.6), lerp(.035, .33 * b.u, math.sin(math.pi / 2 * k)), lerp(-(b.arm + b.palm) * .965, -.03 * b.u, k)
    m = Hand((x, y, z), 'poitrine', dir=(-.12 * k, math.sin(a), -math.cos(a)), normal=(-1, -.12 * k, 0), elbow=(lerp(.25, .75, k), -.6, -.6), curl=.12); return dict(al=m, ar=m)

def clip(b):
    s, c = math.sin, math.cos; pied = b.hipw * .57; yaw = 12; a, th, ya = map(math.radians, (21, 71, yaw)); tendu = .9965 * b.leg
    recul = b.L2 * s(a) - b.L1 * s(th); yb = recul * c(ya); zb = b.ankle + b.L2 * c(a) + b.L1 * c(th)      # point bas : cuisse presque parallèle au sol
    dx = math.sqrt(tendu ** 2 - (zb - b.ankle) ** 2 - yb ** 2); xb = dx + b.hipw - pied                      # la jambe d'appui restée en place est tendue
    X = xb + b.hipw - s(ya) * recul
    def cote(t):                                                     # pas vers la gauche
        d = piste(t, (.10, 0), (1.45, 1), (1.70, 1), (2.80, 0)); p = piste(t, (.08, 0), (.92, 1), (2.02, 1), (2.82, 0))
        r = piste(t, (.35, 0), (1.50, 1), (1.68, 1), (2.65, 0)); m = piste(t, (.10, 0), (1.10, 1), (1.85, 1), (2.85, 0))
        x, y = xb * d, yb * r; z = b.ankle + math.sqrt((tendu) ** 2 - (x - b.hipw + pied) ** 2 - y ** 2)      # hauteur du bassin : la jambe droite reste tendue
        lv = bosse(t, .08, .92) + bosse(t, 2.02, 2.82); q = piste(t, (.05, 0), (.35, 1), (.92, 0), (1.95, 0), (2.25, 1), (2.82, 0))
        return Pose(hips=(x, y, z), pitch=36 * r, spine=(-5 * r, 0, 0), neck=(-20 * r, 0, 0), l=Plant(lerp(pied, X, p), 0, .045 * b.u * lv, yaw=lerp(6, yaw, p), heel=16 * q), r=Plant(pied, 0, yaw=6), **mains(b, m))
    def f(b, u):
        t = u * 2 * T; return cote(t) if t < T else cote(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=14)
