"""Fentes arrière alternées : grand pas en arrière, descente freinée, poussée dans le talon avant, puis l'autre jambe."""
from poses import *

T = 2.9                                                             # durée d'une fente (un côté)
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: u = max(0, (t - a) / (c - a)); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return pts[-1][1]
def bosse(t, a, c): return math.sin(math.pi * (t - a) / (c - a)) ** 1.3 if a < t < c else 0

def bas(b, tibia=11, recul=8, garde=.05, talon=66):
    """Point bas : genou avant au-dessus du milieu du pied, genou arrière à garde cm du sol. Renvoie hanches (y, z) et pied arrière y."""
    s, c = math.sin, math.cos; a, r, h = map(math.radians, (tibia, recul, talon))
    zk = b.kneez + garde; z = zk + b.L1 * c(r); zg = b.ankle + b.L2 * c(a); y = b.L2 * s(a) - math.sqrt(b.L1 ** 2 - (z - zg) ** 2)
    up = b.ankle - b.ballz; za = b.ballz + b.foot * s(h) + up * c(h); ya = y - b.L1 * s(r) - math.sqrt(b.L2 ** 2 - (za - zk) ** 2)
    return y, z, ya + b.foot * c(h) - up * s(h) - b.foot            # position « à plat » du pied dont l'avant est au bon endroit

def clip(b):
    yb, zb, yr = bas(b); z0 = b.hip_h(5) - .004; w = b.hipw * 1.02
    def bassin(d):                                                   # le tibia avant reste à 6-15° : genou au-dessus du milieu du pied pendant toute la descente
        z = lerp(z0, zb, d); a = math.radians(lerp(6, 11, d) + 5 * math.sin(math.pi * d)); return b.L2 * math.sin(a) - math.sqrt(max(0, b.L1 ** 2 - (z - b.ankle - b.L2 * math.cos(a)) ** 2)), z
    y0 = bassin(0)[0]
    def fente_arriere(t):                                            # jambe gauche devant, jambe droite qui recule
        d = piste(t, (.12, 0), (1.45, 1), (1.70, 1), (2.70, 0))     # descente du bassin
        p = piste(t, (.10, 0), (.92, 1), (1.98, 1), (2.76, 0))      # trajet du pied arrière
        h = piste(t, (.05, 0), (.45, 34), (.92, 48), (1.45, 66), (1.70, 66), (2.05, 50), (2.45, 24), (2.78, 0))
        air = .055 * b.u * (bosse(t, .10, .92) + bosse(t, 1.98, 2.76)); app = .022 * piste(t, (0, 0), (.35, 1), (1.0, .3), (1.7, .3), (2.3, 1), (2.85, 0))
        L = Plant(w, 0, yaw=5, knee=(.02, 1, 0)); R = Plant(w, yr * p, air, yaw=lerp(5, 1, p), heel=h)
        m = piste(t, (.05, 0), (1.35, 1), (1.75, 1), (2.75, 0))      # balancier des bras, opposé aux jambes
        return Pose(hips=(app, bassin(d)[0] - y0 * (1 - d) ** 4, bassin(d)[1]), pitch=6 * d, spine=(0, 0, 5 * m), neck=(-3 * d, 0, -5 * m), l=L, r=R,
                    al=Arm(4 - 24 * m, 8 + 8 * m, 8 * m, 14 + 44 * m, curl=.3), ar=Arm(4 + 40 * m, 7, 0, 14 + 74 * m, curl=.3))
    def f(b, u):
        t = u * 2 * T; return fente_arriere(t) if t < T else fente_arriere(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=68, elev=7)
