"""Demi-cercles de la tête, assis en tailleur : menton vers la poitrine, oreille gauche, retour par l avant jusqu à l oreille droite ; jamais en arrière."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]

def clip(b):
    k = b.u; z = .072 * k; F = 11.0
    m = Hand((0, b.thighr + .02, -(.75 if b.name == 'homme' else .62) * b.L1), 'cuisse', dir=(.2, .1, -1), normal=(0, -1, 0), elbow=(.35, -.6, -.8))
    base = assis(b, 'tailleur').but(l=Ankle((-.085 * k, .285 * k, z), pole=(1, .35, .12), foot=24), r=Ankle((-.02 * k, .385 * k, z), pole=(1, .35, .12), foot=24), al=m, ar=m)
    def f(b, u):
        t = u * F; c = piste(t, (.3, 0), (1.6, 1), (9.4, 1), (10.7, 0)); a = rad(piste(t, (1.9, 0), (3.6, 90), (4.0, 90), (7.1, -90), (7.5, -90), (9.2, 0)))
        av = 42 * math.cos(a) + 3 * abs(math.sin(a)); r = .5 * math.sin(2 * math.pi * t / F * 3)
        return base.but(spine=(2 * c * math.cos(a) - r, 0, 0), neck=(c * av + r, c * 36 * math.sin(a), 0))
    return Clip([K(t, f(b, t / F)) for t in (0, 1.75, 2.75, 3.8, 5.55, 7.3, 8.3)] + [K(F, f(b, 0))], fn=f, dur=F, view=24, props=[Prop('tapis', at=(0, .10 * k, 0))])
