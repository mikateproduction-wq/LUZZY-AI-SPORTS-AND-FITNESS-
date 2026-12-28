"""Pseudo-planche penchée : mains tournées vers les pieds, bras tendus ; tout le corps avance d'un bloc jusqu'à ce que les épaules dépassent les poignets.
Le corps garde sa forme et pivote sur les orteils : l'angle du talon est calculé pour que les épaules soient exactement à l'aplomb demandé."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d'une suite (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]

def clip(b):
    ec, xm, T = b.hipw * .8, b.shw * 1.02, 7.0; L = math.sqrt((b.leg * .9985) ** 2 - (b.hipw - ec) ** 2); H0 = 40
    main = Palm(xm, 0, dir=(.22, -1, 0), elbow=(.25, -.25, -1))                                 # doigts vers les pieds, pli du coude vers l'avant
    def cheville(h): q = Rx(h) @ V((0, -b.foot, b.ballz - b.ankle)); return q.y, b.ballz - q.z  # par rapport aux orteils
    def pose(th, h, yt, creux, dos, nuque):
        """creux = bassin rentré (degrés), dos = haut du dos arrondi : omoplates écartées."""
        y, z = cheville(h); a = rad(th); o = Toes(ec, yt, heel=h, knee=(0, math.sin(a), -math.cos(a)))
        return Pose(hips=(0, yt + y + L * math.cos(a), z + L * math.sin(a)), pitch=90 - th - creux, spine=(dos, 0, 0), neck=(nuque, 0, 0), l=o, r=o, al=main, ar=main, shrug=-3 * dos / 20)
    def epaule(P):
        """Avancée de l'épaule sur le poignet, et flexion du coude (négative = hors de portée)."""
        p = b.solve([(P, 1)])[1]; m = b.err['bras_l']; return -p['upperarm_l'].y, -100 * m if m > 1e-5 else math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']))
    def cale(h, yt, k):                                                                          # hauteur du corps qui laisse les bras tendus
        lo, hi = 0, 45
        for _ in range(20): m = (lo + hi) / 2; lo, hi = (m, hi) if epaule(pose(m, h, yt, *k))[1] > 3 else (lo, m)
        return pose(lo, h, yt, *k)
    forme = lambda f, r=0: (lerp(1, 9, f) + r * .3, lerp(3, 24, f) + r, lerp(-9, -15, f) - r * .5)
    lo, hi = -2.2, -.9
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if epaule(cale(H0, m, forme(0)))[0] < 0 else (lo, m)
    yt = lo                                                                                      # orteils : épaules à l'aplomb des poignets au départ
    def f(b, w):
        t = w * T; av = piste(t, (.35, 0), (1.95, 1), (5.15, 1), (6.65, 0)); f_ = piste(t, (.5, 0), (2.15, 1), (5.1, 1), (6.5, 0))
        r = 1.3 * math.sin(2 * math.pi * (t - 2.15) / 1.475) * piste(t, (2.15, 0), (2.5, 1), (4.75, 1), (5.1, 0)); return cale(lerp(H0, 108, av), yt, forme(f_, r))
    return Clip(fn=f, dur=T, view=78, elev=8, props=[Prop('tapis', at=(0, yt * .5 + .10 * b.u, 0), size=(.75, 1.95 * b.u, .012))])
