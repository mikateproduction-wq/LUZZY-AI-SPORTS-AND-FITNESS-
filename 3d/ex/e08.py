"""Squat bulgare : pied arrière posé sur un banc, 2 montées-descentes verticales, puis changement de jambe."""
from poses import *
import numpy as np

REP, PASSE = 2.45, 2.4                                              # une répétition ; le changement de jambe
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: u = max(0, (t - a) / (c - a)); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return pts[-1][1]
def courbe(t, *pts):
    """Comme piste, mais sans s'arrêter aux points intermédiaires (trajet du pied dans l'air)."""
    n = len(pts); pente = lambda i: 0 if i in (0, n - 1) else (pts[i + 1][1] - pts[i - 1][1]) / (pts[i + 1][0] - pts[i - 1][0])
    if t <= pts[0][0]: return pts[0][1]
    for i in range(n - 1):
        (a, x), (c, y) = pts[i], pts[i + 1]
        if t <= c: h = c - a; u = (t - a) / h; return x * (1 + 2 * u) * (1 - u) ** 2 + pente(i) * h * u * (1 - u) ** 2 + y * u * u * (3 - 2 * u) + pente(i + 1) * h * u * u * (u - 1)
    return pts[-1][1]

def clip(b):
    s, c = math.sin, math.cos; w = b.hipw * 1.05; hb = .36 * b.u; zs = b.hip_h(5) - .004; HAUT, BAS = 134, 150      # orientation du pied arrière : talon levé en haut, dessus du pied à plat sur le banc en bas
    a, r = map(math.radians, (13, 22)); zb = b.ankle + b.L2 * c(a) - .005                                      # point bas : cuisse avant parallèle au sol
    yf = math.sqrt(b.L1 ** 2 - (zb - b.ankle - b.L2 * c(a)) ** 2) - b.L2 * s(a)                              # pied avant : genou au-dessus des orteils, jamais au-delà
    zh = b.ankle + math.sqrt((b.leg * .988) ** 2 - yf ** 2)
    pts = {g: b.v[b.domb == b.gi[g]] for g in ('foot_l', 'ball_l')}; o, o2 = np.array(b.h['foot_l']), np.array(b.h['ball_l'])
    def appui(monde, fl):
        """Pied retourné, orteils posés sur le banc : cheville (avant, haut) par rapport au bout des orteils."""
        A, B = np.array(Rx(monde)), np.array(Rx(monde + fl * .25)); u = (pts['foot_l'] - o) @ A.T; q = (pts['ball_l'] - o2) @ B.T + (o2 - o) @ A.T
        return q[:, 1].max(), -min(u[:, 2].min(), q[:, 2].min())
    cy, cz = appui(BAS, 20); zk = zb - b.L1 * c(r); yc = -b.L1 * s(r) - math.sqrt(b.L2 ** 2 - (hb + cz - zk) ** 2); yt = yc - cy      # bout des orteils : point fixe
    m = Hand((.024, .28 * b.u, -.07 * b.u), 'poitrine', dir=(-.12, .79, .62), normal=(-1, -.12, 0), elbow=(.75, -.6, -.6), curl=.12)
    def libre(y, z, monde, hy, hz):
        """Jambe dont la cheville est en (y, z) et le pied orienté de `monde` degrés (0 = à plat au sol, 90 = pointe en bas, 168 = dessus du pied sur le banc)."""
        d = V((0, y - hy, z - hz)); L = min(d.length, b.leg - 1e-4); d.normalize(); q = V((0, 1, 0)); q = (q - d * q.dot(d)).normalized(); k = (b.L1 ** 2 - b.L2 ** 2 + L * L) / (2 * L)
        g = d * k + q * math.sqrt(max(0, b.L1 ** 2 - k * k)) - d * L; return Ankle((w, y, z), pole=(0, 1, 0), foot=(monde - math.degrees(math.atan2(g.y, g.z)) + 180) % 360 - 180)
    def arriere(d):
        """Pied arrière sur le banc : orteils immobiles, la cheville pivote un peu avec la descente (d = 0 en haut, 1 en bas)."""
        m_ = lerp(HAUT, BAS, d); y, z = appui(m_, lerp(48, 20, d)); return yt + y, hb + z + .002, m_
    def cote(t):                                                     # jambe gauche devant
        if t < 2 * REP:
            d = piste(t % REP, (.05, 0), (1.20, 1), (1.42, 1), (2.35, 0)); hz = lerp(zh, zb, d)
            return Pose(hips=(0, 0, hz), pitch=lerp(6, 13, d), neck=(lerp(-3, -7, d), 0, 0), l=Plant(w, yf, yaw=0, knee=(0, 1, 0)), r=libre(*arriere(d), 0, hz), al=m, ar=m)
        t -= 2 * REP; av = piste(t, (.10, 0), (1.0, 1), (1.25, 1), (2.25, 0)); hy, hz = (yf - .01) * av, lerp(zh, zs, av); sol = b.ankle; y1, z1, m1 = arriere(0)
        tr = lambda t: libre(courbe(t, (0, y1), (.30, y1 + .07), (.62, yf * .15), (1.05, yf)), courbe(t, (0, z1), (.28, z1 + .075), (.62, z1 - .03), (1.05, sol)), courbe(t, (0, m1), (.28, 126), (.62, 68), (1.05, 0)), hy, hz)
        R = tr(t - .05) if t < 1.12 else Plant(w, yf, yaw=0, knee=(0, 1, 0)); G = Plant(w, yf, yaw=0, knee=(0, 1, 0)) if t < 1.20 else tr(2.30 - t)
        x = .022 * (piste(t, (.05, 0), (.4, 1), (1.12, 0)) - piste(t, (1.12, 0), (1.6, 1), (2.3, 0)))
        return Pose(hips=(x, hy, hz), pitch=lerp(6, 3, av), neck=(-3 * (1 - av), 0, 0), l=G, r=R, al=m, ar=m)
    D = 2 * REP + PASSE
    def f(b, u):
        t = u * 2 * D; return cote(t) if t < D else cote(t - D).mirror()
    return Clip(fn=f, dur=2 * D, view=75, elev=7, props=[Prop('banc', at=(0, yc - .012 - .18, 0), size=(1.10, .36, round(hb, 3)))])
