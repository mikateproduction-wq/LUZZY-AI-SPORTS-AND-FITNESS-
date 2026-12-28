"""Fentes révérence alternées : un pied passe en diagonale derrière l'autre, cuisse avant parallèle au sol, buste droit."""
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
    a = math.radians(lerp(4, 128, k)); x, y, z = lerp(b.shw + .055, .024, k ** 1.6), lerp(.035, .28 * b.u, math.sin(math.pi / 2 * k)), lerp(-(b.arm + b.palm) * .965, -.08 * b.u, k)
    m = Hand((x, y, z), 'poitrine', dir=(-.12 * k, math.sin(a), -math.cos(a)), normal=(-1, -.12 * k, 0), elbow=(lerp(.25, .75, k), -.6, -.6), curl=.12); return dict(al=m, ar=m)

def clip(b):
    s, c = math.sin, math.cos; w = b.hipw * 1.02; z0 = b.hip_h(5) - .004; TIB, TAL, app = 13, 64, .03 * b.u
    def bassin(d, zb):                                               # tibia avant presque vertical pendant toute la descente
        z = lerp(z0, zb, d); a = math.radians(lerp(6, TIB, d) + 4 * s(math.pi * d)); return b.L2 * s(a) - math.sqrt(max(0, b.L1 ** 2 - (z - b.ankle - b.L2 * c(a)) ** 2)), z
    zb = b.ankle + b.L2 * c(math.radians(TIB)) - .012                # cuisse avant parallèle au sol
    yb = bassin(1, zb)[0]; y0 = bassin(0, zb)[0]
    # jambe arrière (droite), en (dehors, avant, haut) : genou bas et légèrement rentré, tibia en diagonale derrière le pied avant
    hx = b.hipw - app; g = math.radians(12); e = math.radians(13); K = V((hx - b.L1 * s(g), yb - b.L1 * c(g) * s(e), zb - b.L1 * c(g) * c(e)))
    h = math.radians(TAL); up = b.ankle - b.ballz; za = b.ballz + b.foot * s(h) + up * c(h); di = math.radians(38); lon = math.sqrt(b.L2 ** 2 - (za - K.z) ** 2)
    A = V((K.x - lon * s(di), K.y - lon * c(di), za)); yaw = math.degrees(di) - 4; r = b.foot * c(h) - up * s(h) - b.foot; xr, yr = A.x + r * s(math.radians(yaw)), A.y + r * c(math.radians(yaw))
    H = V((hx, yb, zb)); ax = (A - H).normalized(); po = K - H; po = (po - ax * po.dot(ax)).normalized()
    def reverence(t):                                                # jambe gauche devant, pied droit qui passe derrière
        d = piste(t, (.14, 0), (1.52, 1), (1.76, 1), (2.82, 0)); py = piste(t, (.08, 0), (.92, 1), (2.06, 1), (2.88, 0)); px = piste(t, (.16, 0), (1.0, 1), (1.98, 1), (2.80, 0))
        hl = piste(t, (.05, 0), (.45, 34), (1.0, 50), (1.52, TAL), (1.76, TAL), (2.10, 50), (2.50, 26), (2.90, 0)); m = piste(t, (.10, 0), (1.15, 1), (1.9, 1), (2.88, 0))
        air = .05 * b.u * (bosse(t, .08, .96) + bosse(t, 2.02, 2.88)); y, z = bassin(d, zb); n = lambda i, j: lerp(i, j, px)
        return Pose(hips=(app * piste(t, (0, 0), (.4, 1), (2.45, 1), (2.95, 0)), y - y0 * (1 - d) ** 4, z), pitch=6 * d, neck=(-4 * d, 0, 0),
                    l=Plant(w, 0, yaw=6, knee=(-.06, 1, 0)), r=Plant(n(w, xr), yr * py, air, yaw=n(6, yaw), heel=hl, knee=(n(.10, po.x), n(1, po.y), n(0, po.z))), **mains(b, m))
    def f(b, u):
        t = u * 2 * T; return reverence(t) if t < T else reverence(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=30, elev=4)
