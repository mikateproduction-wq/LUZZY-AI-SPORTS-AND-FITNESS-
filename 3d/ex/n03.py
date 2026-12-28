"""Cercles de cheville, assis sur une chaise : le pied levé dessine de grands cercles avec les orteils, deux tours dans chaque sens, puis l autre pied."""
from poses import *
from anim import _slerp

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

def pied_libre(b):
    """Pour ce personnage, accepte foot=(part, pointe, dehors, yaw) dans Ankle : cheville orientée dans les trois axes. Les autres valeurs passent par le calcul habituel."""
    base = type(b)._foot_from
    def f(k, a, n, foot, s):
        if not isinstance(foot, tuple): return base(b, k, a, n, foot, s)
        part, pointe, dehors, yaw = foot; sg = 1 if s == 'l' else -1; up = (k - a).normalized(); x = (n - up * n.dot(up)).normalized(); Q = Matrix((x, up.cross(x), up)).transposed()
        ft = _slerp(Rz(sg * yaw), Q @ Rz(sg * dehors) @ Rx(pointe) @ Ry(-sg * dehors * .7), part) @ Rz(-sg * b.yaw0[s]); return ft, ft @ Rx(pointe * .15 * part)
    b._foot_from = f

def clip(b):
    pied_libre(b); base = assis_chaise(b); _, p = b.solve([(base, 1)]); g, a0 = p['calf_l'].copy(), p['foot_l'].copy(); i = rad(40)
    a1 = g + V((0, -math.sin(i), -math.cos(i))) * b.L2 + V((0, 0, .018)); H = 7.5; F = 2 * H
    def cote(t):
        s = piste(t, (.15, 0), (1.05, 1), (6.55, 1), (7.4, 0)); a = 4 * math.pi * (rampe((t - 1.0) / 2.75) - rampe((t - 3.85) / 2.75)); c = a0.lerp(a1, s)
        return base.but(pitch=2 - 3 * s, neck=(12 * s, 0, 0), l=Ankle((c.x, -c.y, c.z), pole=(math.tan(rad(5)), 1, 0), foot=(s, 12 - 26 * math.cos(a), 21 * math.sin(a), 5)))
    def f(b, u): t = (u % 1) * F; return cote(t) if t < H else cote(t - H).mirror()
    return Clip([K(t, f(b, t / F)) for t in (0, 1.05, 1.75, 2.1, 2.7, 5.2, H + 1.05, H + 2.1)] + [K(F, f(b, 0))], fn=f, dur=F, view=32, props=[Prop('chaise', at=(0, -.08, 0))])
