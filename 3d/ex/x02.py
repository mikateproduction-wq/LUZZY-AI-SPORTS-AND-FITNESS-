"""Fire hydrants : à quatre pattes, le genou plié à 90° s'ouvre sur le côté jusqu'à la hauteur de la hanche. 2 répétitions par côté, bassin parallèle au sol."""
from poses import *

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def table(b):
    """Quatre pattes, bras presque tendus : épaules à l'aplomb des poignets, hanches à l'aplomb des genoux, dos droit."""
    q = quatre_pattes(b, genoux=b.hipw); w = V((b.shw, 0, b.wristz))
    for _ in range(10):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def clip(b):
    q = table(b); s = math.degrees(math.asin((b.kneez - .05) / b.L2)); H = 7.4
    c = q.but(hips=(-.022 * b.u, q.hips[1], q.hips[2]))                                               # le poids passe un peu sur le genou d'appui
    def pose(k):                                                                                      # k : 0 = genou au sol, 1 = cuisse à l'horizontale ; le pied se relâche une fois décollé
        return c.but(l=Leg(q.pitch, 84 * k, 0, 90 - s * (1 - k), lerp(78 + s, 24, k * k)))
    def rep(t): return doux(t / 1.15) + .025 * (doux((t - 1.15) / .5) - doux((t - 1.65) / .5)) - doux((t - 2.15) / 1.2)      # montée, 1 s de tenue avec contraction, descente freinée
    n = 100; serie = [(.35 + 3.35 * i / n, pose(rep(3.35 * i / n))) for i in range(1, n + 1)]
    un = [K(.35, pose(0))] + [K(t, p, 'lin') for t, p in serie] + [K(t + 3.35, p, 'lin') for t, p in serie] + [K(H, q)]
    return Clip([K(0, q)] + un + [K(k.t + H, k.pose.mirror(), k.ease) for k in un], view=158, elev=15, props=[Prop('tapis', at=(0, -.45 * b.u, 0))])
