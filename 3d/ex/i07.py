"""Fente statique : départ en position fendue (pieds largeur de hanches), 2 montées-descentes verticales, puis changement de jambe."""
from poses import *

def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: u = max(0, (t - a) / (c - a)); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return pts[-1][1]
def bosse(t, a, c): return math.sin(math.pi * (t - a) / (c - a)) ** 1.3 if a < t < c else 0

REP, PASSE = 2.4, 1.9                                               # une répétition ; le changement de jambe
def clip(b):
    s, c = math.sin, math.cos; a, r, h = map(math.radians, (4, 6, 64)); w = b.hipw * 1.08
    zk = b.kneez + .05; zb = zk + b.L1 * c(r); zg = b.ankle + b.L2 * c(a)      # point bas : genou arrière à 5 cm du sol
    yf = math.sqrt(b.L1 ** 2 - (zb - zg) ** 2) - b.L2 * s(a)                   # pied avant : tibia vertical en bas
    up = b.ankle - b.ballz; za = b.ballz + b.foot * s(h) + up * c(h); yr = -b.L1 * s(r) - math.sqrt(b.L2 ** 2 - (za - zk) ** 2) + b.foot * c(h) - up * s(h) - b.foot
    h1 = math.radians(44); y1 = yr + b.foot - b.foot * c(h1) + up * s(h1); z1 = b.ballz + b.foot * s(h1) + up * c(h1)
    zh = min(z1 + math.sqrt((b.leg * .988) ** 2 - y1 ** 2), b.ankle + math.sqrt((b.leg * .988) ** 2 - yf ** 2)); zs = b.hip_h(5) - .004
    main = Hand((b.hipw + .055 * b.u, .035, .115 * b.u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    def rep(t): return piste(t, (.05, 0), (1.15, 1), (1.40, 1), (2.30, 0))
    def cote(t):                                                     # jambe gauche devant
        if t < 2 * REP:
            d = rep(t % REP); return Pose(hips=(0, 0, lerp(zh, zb, d)), pitch=3, neck=(-2, 0, 0), l=Plant(w, yf, yaw=4, knee=(0, 1, 0)), r=Plant(w, yr, yaw=0, heel=lerp(44, 64, d), knee=(0, 1, 0)), al=main, ar=main)
        t -= 2 * REP                                                 # le pied arrière rejoint le pied avant, puis l'autre recule
        p = piste(t, (.10, 0), (.85, 1)); q = piste(t, (1.05, 0), (1.80, 1)); m = piste(t, (.05, 0), (.90, 1), (1.0, 1), (1.85, 0))
        hr = piste(t, (0, 44), (.20, 58), (.85, 0)); hl = piste(t, (1.0, 0), (1.35, 34), (1.85, 44)); x = .02 * (piste(t, (.05, 0), (.4, 1), (.95, 0)) - piste(t, (.95, 0), (1.4, 1), (1.85, 0)))
        return Pose(hips=(x, lerp(0, yf - .01, m), lerp(zh, zs, m)), pitch=3, neck=(-2, 0, 0), al=main, ar=main,
                    r=Plant(w, lerp(yr, yf, p), .06 * b.u * bosse(t, .10, .85), yaw=4 * p, heel=hr, knee=(0, 1, 0)), l=Plant(w, lerp(yf, yr, q), .06 * b.u * bosse(t, 1.05, 1.80), yaw=4 * (1 - q), heel=hl, knee=(0, 1, 0)))
    D = 2 * REP + PASSE
    def f(b, u):
        t = u * 2 * D; return cote(t) if t < D else cote(t - D).mirror()
    return Clip(fn=f, dur=2 * D, view=70, elev=6)
