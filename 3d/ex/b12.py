"""Bird dog : bras et jambe opposés s'allongent à l'horizontale, 1 s de tenue, retour contrôlé, puis l'autre diagonale. Bassin immobile."""
from poses import *

def table(b):
    """Quatre pattes, bras presque tendus : épaules à l'aplomb des poignets, hanches à l'aplomb des genoux, dos droit."""
    q = quatre_pattes(b, genoux=b.hipw); w = V((b.shw, 0, b.wristz))
    for _ in range(10):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def clip(b):
    q = table(b); e = q.but(ar=Arm(q.pitch + 91, 6, 0, 4, curl=0), l=Leg(q.pitch - 88, 2, 0, 2, 20))
    return Clip([K(0, q), K(1.3, e), K(2.3, e), K(3.5, q), K(4.8, e.mirror()), K(5.8, e.mirror()), K(7, q)], view=70, props=[Prop('tapis', at=(0, -.45, 0))])
