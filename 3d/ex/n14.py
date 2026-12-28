"""Grands cercles de hanches, mains sur les hanches : deux tours et demi dans un sens puis dans l autre ; tête et épaules restent au-dessus des pieds."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]
def rampe(x, a=.16):
    """0 à 1 à vitesse constante, départ et arrêt progressifs."""
    x = min(1, max(0, x)); v = 1 / (1 - a)
    return v * x * x / (2 * a) if x < a else 1 - v * (1 - x) ** 2 / (2 * a) if x > 1 - a else v * (x - a / 2)

def clip(b):
    k = b.u; H = 6.4; F = 2 * H; e = max(b.shw * .98, b.hipw + .07); rx, ry = .115 * k, .095 * k
    m = Hand((b.hipw + .055 * k, .035, .115 * k), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12)
    def demi(t):
        A = piste(t, (.15, 0), (1.15, 1), (H - 1.15, 1), (H - .15, 0)); a = 5 * math.pi * rampe((t - .15) / (H - .3)) ; x, y = A * rx * math.sin(a), A * ry * math.cos(a)
        ty, tx = math.degrees(math.asin(y / b.shh)), math.degrees(math.asin(x / b.shh)); P = Pose(pitch=-1.12 * ty, roll=-.95 * tx, spine=(.22 * ty, 0, 0), neck=(.85 * ty, .9 * tx, 0), al=m, ar=m)
        q = Rx(P.pitch) @ Ry(P.roll); Z = []
        for sg in (1, -1):                                    # hauteur du bassin : genou souple, jamais verrouillé
            j = V((x, -y, 0)) + q @ V((sg * b.hipw, 0, 0)); d = V((sg * e, 0, 0)) - j; Z.append(b.ankle + math.sqrt((.988 * b.leg) ** 2 - d.x ** 2 - d.y ** 2) - j.z)
        z = -.012 * math.log(sum(math.exp(-v / .012) for v in Z)) + .012 * math.log(2) - .004
        kn = (math.tan(rad(8)), 1, .1); return P.but(hips=(x, y, z), l=Plant(e, 0, yaw=8, knee=kn), r=Plant(e, 0, yaw=8, knee=kn))
    def f(b, u): t = (u % 1) * F; return demi(t) if t < H else demi(t - H).mirror()
    return Clip([K(t, f(b, t / F)) for t in (0, 1.3, 1.95, 2.55, 3.1, 3.7, H + 1.95, H + 3.1)] + [K(F, f(b, 0))], fn=f, dur=F, view=28, elev=14)
