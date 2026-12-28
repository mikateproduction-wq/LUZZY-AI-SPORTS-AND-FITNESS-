from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d'une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]

def clip(b):
    u = b.u; mains = b.shw + .05; T = b.shh; Lj = b.leg * .9985; ec = .10; ball = V((0, -b.foot, b.h['ball_l'].z - b.h['foot_l'].z))
    def cheville(yt, heel): v = Rx(heel) @ ball; return yt + v.y, b.ballz - v.z
    def pose(ys, zs, s, yt=None, th=None):
        """s : 0 = bras tendus, 1 = tête près du sol. Jambes tendues, orteils fixes ; l'angle du buste se déduit de la longueur des jambes."""
        heel = lerp(48, 60, s)
        if th is not None: hy, hz = ys - T * math.cos(th), zs + T * math.sin(th); ya, za = cheville(0, heel); yt = hy - math.sqrt(Lj ** 2 - (hz - za) ** 2) - ya; pose.yt = yt; th = math.degrees(th)
        else:
            ya, za = cheville(yt, heel); dy, dz = ys - ya, zs - za; d = math.hypot(dy, dz); al = math.atan2(dz, dy) + math.acos((Lj ** 2 + d * d - T * T) / (2 * Lj * d))
            hy, hz = ya + Lj * math.cos(al), za + Lj * math.sin(al); th = math.degrees(math.atan2(hz - zs, ys - hy))
        m = Palm(mains, 0, dir=(-.12, 1, 0), elbow=(.60, .60, -.65)); t = Toes(ec, yt, heel=heel, knee=(0, 1, -.6))
        return Pose(hips=(0, hy, hz), pitch=90 + th, neck=(lerp(4, 0, s), 0, 0), shrug=lerp(5, 0, s), l=t, r=t, al=m, ar=m)
    def coude(P): p = b.solve([(P, 1)])[1]; return math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']))
    ye0, ye1, z1 = -.10 * u, .085 * u, .352 * u; lo, hi = .3, cheville(0, 48)[1] + Lj * .98 - T * math.sin(math.radians(42))          # départ : V inversé ; bas : sommet du crâne près du sol, devant les mains
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if coude(pose(ye0, m, 0, th=math.radians(42))) > 6 else (lo, m)
    z0 = (lo + hi) / 2; pose(ye0, z0, 0, th=math.radians(42)); yt = pose.yt
    def f(b, w): s = piste(w * 3.6, (.05, 0), (1.65, 1), (1.95, 1), (3.20, 0)); return pose(lerp(ye0, ye1, s), lerp(z0, z1, s), s, yt)
    return Clip(fn=f, dur=3.6, view=78)
