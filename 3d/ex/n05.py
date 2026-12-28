"""Assis au bord d'une chaise, buste droit : une jambe se tend jusqu'à la hauteur des hanches, tenue 2 s, descente lente, puis l'autre jambe."""
from poses import *
def clip(b):
    a = assis_chaise(b); q = b.solve([(a, 1)])[1]; z = q['thigh_l'].z; a = a.but(rest=None, hips=(0, 0, z))                      # bassin immobile sur le siège
    f = 90 + math.degrees(math.asin((b.ankle + b.L2 - z) / b.L1)); y = b.L1 * math.sin(rad(f)); pied = Plant(b.hipw + .012, y, yaw=5, knee=(.087, 1, .1)); a = a.but(l=pied, r=pied)
    pose = lambda c, g, p: a.but(l=Leg(c + a.pitch, 1.5, 4, g, p)); h = max(f, 91); s = lambda u: u * u * u * (u * (u * 6 - 15) + 10); N = 10
    trajet = lambda t0, t1, w0, w1: [K(t0 + (t1 - t0) * i / N, pose(lerp(f, h, w), lerp(f, 3, w), lerp(0, -3, w)), 'lin') for i in range(1, N + 1) for w in (lerp(w0, w1, s(i / N)),)]      # le tibia pivote autour du genou, cuisse stable
    un = [K(.25, a)] + trajet(.3, 1.5, 0, 1) + [K(3.5, pose(h, 3, -3))] + trajet(3.5, 5.1, 1, 0) + [K(5.3, a)]
    return Clip([K(0, a)] + un + [K(k.t + 5.3, k.pose.mirror(), k.ease) for k in un], view=60, breathe=.8, props=[Prop('chaise', at=(0, -.08, 0))])
