from poses import *

def suivre(t0, t1, pose, w0, w1, n=16):
    """Trajet en arc : la pose est recalculée n fois entre w0 et w1, départ et arrivée freinés."""
    s = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    return [K(t0 + (t1 - t0) * i / n, pose(lerp(w0, w1, s(i / n))), 'lin') for i in range(1, n + 1)]

def clip(b):
    U = b.u; ec = b.hipw * .92; dx = .080 * U; kn = (math.tan(math.radians(4)), 1, .1)
    recul = (.150 if b.name == 'homme' else .118) * U                  # recul du bassin qui garde le poids au-dessus du pied d'appui
    pied = Plant(ec, 0, yaw=4, knee=kn)
    centre = debout(b, ecart=ec, yaw=4, genou=8).but(l=pied, r=pied)
    def appui(w):
        """Appui sur la jambe gauche. w : 0 = debout, 1 = buste et jambe libre à l'horizontale."""
        q = max(0, min(1, (w - .24) / .58)); q = q * q * (3 - 2 * q); g = 15 + 9 * w; y = .004 - recul * math.sin(w * math.pi / 2); d = b.hip_h(g) - b.ankle; p = 2 + 77 * w
        return Pose(hips=(dx, y, b.ankle + math.sqrt(d * d - y * y) - .004), pitch=p, spine=(-3 * w, 0, 0), neck=(-14 * w, 0, 0), l=pied,
                    r=Leg(flex=lerp(38, -3, w), abd=lerp(2, 0, w), rot=2, knee=lerp(62, 4, q), foot=lerp(-6, 6, q)),
                    al=Arm(7 + 146 * w, 8 - 3 * w, 0, 14 - 6 * w, curl=.12), ar=Arm(7 + 146 * w, 8 - 3 * w, 0, 14 - 6 * w, curl=.12))
    transfert = centre.but(hips=(dx, .004, b.hip_h(12) - .006), r=Plant(ec, 0, yaw=4, heel=16, knee=kn))
    cote = [K(.50, transfert), K(.90, appui(0)), K(1.05, appui(0))] + suivre(1.05, 2.75, appui, 0, 1) + [K(3.10, appui(1))] + suivre(3.10, 4.55, appui, 1, 0) \
         + [K(4.75, appui(0)), K(5.15, transfert.but(r=Plant(ec, 0, yaw=4, heel=6, knee=kn))), K(5.60, centre)]
    return Clip([K(0, centre)] + cote + [K(k.t + 5.6, k.pose.mirror(), k.ease) for k in cote], view=80)
