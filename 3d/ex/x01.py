"""Donkey kicks : à quatre pattes, genou plié à 90°, le talon pousse vers le plafond. 2 répétitions par côté, bassin et dos immobiles."""
from poses import *

def table(b):
    """Quatre pattes, bras presque tendus : épaules à l'aplomb des poignets, hanches à l'aplomb des genoux, dos droit."""
    q = quatre_pattes(b, genoux=b.hipw); w = V((b.shw, 0, b.wristz))
    for _ in range(10):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def appui_genou(b, q):
    """Angles de la jambe libre qui redonnent exactement le genou posé (départ du mouvement, sans à-coup)."""
    s = math.degrees(math.asin((b.kneez - .05) / b.L2)); return Leg(q.pitch, 0, 0, 90 - s, 78 + s)

def clip(b):
    q = table(b); t0 = appui_genou(b, q); x = -.016 * b.u                      # le poids passe un peu sur le genou d'appui
    bas = q.but(hips=(x, q.hips[1], q.hips[2]), l=t0)
    haut = bas.but(l=Leg(q.pitch - 89, 0, 0, 89, 0))                                                 # cuisse à l'horizontale, tibia vertical, plante de pied vers le plafond
    serre = bas.but(l=Leg(q.pitch - 92, 0, 0, 91, 0))                                                 # contraction du fessier pendant la seconde de tenue
    cote = [(.35, bas), (1.5, haut), (2.5, serre), (3.7, bas), (4.85, haut), (5.85, serre), (7.05, bas), (7.4, q)]
    return Clip([K(0, q)] + [K(t, p) for t, p in cote] + [K(t + 7.4, p.mirror()) for t, p in cote], view=74, props=[Prop('tapis', at=(0, -.45 * b.u, 0))])
