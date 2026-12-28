"""Rotation du buste assis en tailleur : doigts sur les épaules, coudes larges ; rotation, inspiration en se grandissant, un peu plus loin à l'expiration, retour au centre, autre côté."""
from poses import *

def clip(b):
    k = b.u; z = .072 * k
    base = assis(b, 'tailleur').but(l=Ankle((-.085 * k, .285 * k, z), pole=(1, .35, .12), foot=24), r=Ankle((-.02 * k, .385 * k, z), pole=(1, .35, .12), foot=24))
    main = Hand((b.shw - .015, .055 * k, .098 * k), 'poitrine', dir=(-.80, -.45, -.40), normal=(-.15, -.45, -.88), curl=.18, elbow=(1, .12, -.12))
    def pose(r, grand=0): return base.but(spine=(-1 - grand, 0, r), neck=(grand * .6, 0, r * .12), al=main, ar=main)
    c = pose(0); loin, plus = pose(34, 3), pose(43)
    cote = [K(.3, c), K(1.7, pose(33)), K(2.5, loin), K(3.4, plus), K(4.0, plus), K(5.5, c)]
    return Clip([K(0, c)] + cote + [K(q.t + 5.5, q.pose.mirror().but(l=base.l, r=base.r), q.ease) for q in cote], view=8, elev=14, props=[Prop('tapis', at=(0, .10 * k, 0))])
