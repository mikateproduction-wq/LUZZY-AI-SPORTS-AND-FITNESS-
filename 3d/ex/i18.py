"""Fente basse : un pied recule, le genou arrière se pose, la poitrine se lève et les bras montent, le bassin se balance doucement vers l'avant et l'arrière ; puis l'autre côté."""
from poses import *

T = 7.5                                                             # durée d'un côté
s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, s5((t - a) / (c - a)))
    return pts[-1][1]

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c
def pied(b, x, y, z, heel, hanche, yaw=3):
    """Pied posé en y, genou plié dans le plan de la jambe. hanche = (avant, haut)."""
    ay, az = cheville(b, y, heel, z); dy, dz = ay - hanche[0], az - hanche[1]; return Plant(x, y, z, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw)) * math.hypot(dy, dz), -dz, dy))

def clip(b):
    u, w = b.u, b.hipw * 1.0; AR, AV, TIB, TAL = 16, 31, -6, 68      # cuisse arrière (bassin reculé, bassin avancé), tibia avant bassin reculé, talon arrière genou au sol
    zk = b.kneez + .001; z0 = b.hip_h(5) - .004
    def hanche(tib, z): return b.L2 * math.sin(rad(tib)) - math.sqrt(max(0, b.L1 ** 2 - (z - b.ankle - b.L2 * math.cos(rad(tib))) ** 2))      # le tibia avant commande : genou au-dessus de la cheville
    zb = zk + b.L1 * math.cos(rad(AR)); yb = hanche(TIB, zb); yk = yb - b.L1 * math.sin(rad(AR)); cy, cz = cheville(b, 0, TAL); yr = yk - math.sqrt(b.L2 ** 2 - (cz - zk) ** 2) - cy      # genou arrière fixe au sol, pied arrière
    y0 = hanche(6, z0)
    def entree(v):
        """v : 0 = debout, 1 = genou arrière au sol, bassin reculé. Le pied droit recule (0 à .52), puis le genou descend."""
        d = piste(v, (0, 0), (.90, 1)); z = lerp(z0, zb, d); y = hanche(lerp(6, TIB, d) + 9 * math.sin(math.pi * d), z) - y0 * (1 - d) ** 4 + .008 * (1 - d) ** 4
        p = piste(v, (.05, 0), (.60, 1)); h = piste(v, (0, 0), (.20, 34), (.60, 56), (1, TAL)); air = .05 * u * math.sin(math.pi * min(1, max(0, (v - .05) / .55))) ** 1.3
        x = .30 * w * piste(v, (0, 0), (.14, 1), (.50, .6), (.95, 0)); return x, y, z, pied(b, w, yr * p, air, h, (y, z))
    def cote(t):                                                     # jambe gauche devant
        v = min(1, max(0, (t - .08) / 1.95)) if t < 4 else min(1, max(0, 1 - (t - 5.85) / 1.58)); x, y, z, R = entree(v)
        q = piste(t, (2.45, 0), (3.35, 1), (4.20, 0), (5.05, 1), (5.80, 0))      # balancier du bassin autour du genou arrière
        if v >= 1: a = rad(lerp(AR, AV, q)); y, z = yk + b.L1 * math.sin(a), zk + b.L1 * math.cos(a); R = pied(b, w, yr, 0, TAL, (y, z))
        m = piste(t, (1.75, 0), (2.85, 1), (5.15, 1), (6.25, 0)); c = 18 * piste(v, (0, 0), (.52, 1), (1, .15)); g = piste(v, (.05, 0), (.5, 1))
        ba = Arm(lerp(4 + 26 * g, 174, m), 7, 0, lerp(12 + 12 * g, 6, m), curl=lerp(.15, 0, m))
        return Pose(hips=(x, y, z), pitch=c + 5 * q, spine=(-9 * m - 7 * q, 0, 0), neck=(-.45 * c - 5 * m, 0, 0), l=Plant(w, 0, yaw=3, knee=(.05, 1, 0)), r=R, al=ba, ar=ba)
    def f(b, k):
        t = (k % 1) * 2 * T; return cote(t) if t < T else cote(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=72, elev=7, props=[Prop('tapis', at=(0, (yr + .25) / 2, 0), size=(.72, -yr + .62, .012))])
