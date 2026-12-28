"""Cercles de jambe sur le dos : jambe tendue vers le plafond, un grand cercle lent dans chaque sens, bassin immobile et bas du dos plaqué, puis l'autre jambe."""
from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
def rampe(u, r=.28):
    """Avance de 0 à 1 à vitesse constante, avec un départ et un arrêt freinés sur la part r."""
    g = lambda x: x * x * x - x ** 4 / 2                      # intégrale d'un seuil lisse
    s = lambda x: r * g(min(1, x / r)) + max(0, x - r)
    return s(u) / (2 * (r / 2 + .5 - r)) if u <= .5 else 1 - s(1 - u) / (2 * (r / 2 + .5 - r))

def clip(b):
    a = 11; R1, R2, A0 = 23, 25, 3                              # bascule qui plaque les lombaires ; rayons du cercle (bas, côtés) ; axe
    paume = Palm(b.shw + .13, -b.shh + b.arm * .93, dir=(.12, 1, 0), elbow=(1, -.1, .1)); jambe = lambda f, ab=A0, pt=22, g=3: Leg(f - a, ab, 3, g, pt)
    p = Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + 2, 0, 0), rest=('dos', 'fesses'), lift=-.006, al=paume, ar=paume, l=jambe(0), r=jambe(0))
    f0 = zero(lambda f: zmin(b, p.but(r=jambe(f)), ('foot_r',)) - .001, -8, 14); bas = jambe(f0); p = p.but(l=bas, r=bas)
    p = p.but(neck=(zero(lambda n: zmin(b, p.but(neck=(n, 0, 0)), ('head',)) - .001, -40, 30), 0, 0))
    q = b.solve([(p, 1)])[1]; z = q['pelvis'].z - (b.solve([(p.but(rest=None, hips=(0, 0, 0)), 1)])[1]['pelvis'].z); p = p.but(rest=None, hips=(0, 0, z))        # bassin verrouillé
    leve = lambda f=90, ab=A0: p.but(l=jambe(f, ab, 18))
    def cercle(t, T, sens, n=36):
        """Départ et arrivée à la verticale. sens 1 : la jambe croise d'abord le corps, descend, s'ouvre, remonte ; -1 : l'inverse."""
        w = [2 * math.pi * rampe(i / n) for i in range(1, n + 1)]
        return [K(t + T * (i + 1) / n, leve(90 - R1 * (1 - math.cos(x)), A0 - sens * R2 * math.sin(x)), 'lin') for i, x in enumerate(w)]
    T = 2.45; t = 1.5; serie = [K(t, leve())] + cercle(t, T, 1) + [K(t + T + .15, leve())] + cercle(t + T + .15, T, -1); fin = serie[-1].t; D = fin + 1.4 - t             # les jambes se croisent en ciseau pour changer
    keys = [K(0, p), K(.15, p)] + serie + [K(k.t + D, k.pose.mirror(), k.ease) for k in serie] + [K(fin + D + 1.35, p)]
    return Clip(keys, view=48, elev=24, props=[Prop('tapis', at=(0, (b.leg - b.shh - .23) / 2, 0), size=(.80, 1.98 * b.u, .012))])
