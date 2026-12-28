from poses import *

def suivre(t0, t1, pose, w0, w1, n=16):
    """Trajet en arc : la pose est recalculée n fois entre w0 et w1, départ et arrivée freinés."""
    s = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    return [K(t0 + (t1 - t0) * i / n, pose(lerp(w0, w1, s(i / n))), 'lin') for i in range(1, n + 1)]

def clip(b):
    U = b.u; S = lambda a: math.sin(math.radians(a)); C = lambda a: math.cos(math.radians(a))
    ec = b.hipw * .80; dx = .066 * U; kn = (-.12, 1, .1)     # genou ramené dans l'axe du pied, hanche en dehors de l'appui
    pied = Plant(ec, 0, yaw=8, knee=kn)
    centre = debout(b, ecart=ec, yaw=8, genou=8).but(l=pied, r=pied)
    prise = Hand((0, .070 * U, -.020 * U), 'pied_r', dir=(-.8, -.6, 0), normal=(0, 0, -1), curl=.45, elbow=(.5, -1, .1))      # main droite sur le dessus du pied droit
    pb = 30 if b.name == 'homme' else 23; kb, sb = 127, 40                                                   # genou et tibia d'appui en bas
    def bassin(w):
        k = 8 + (kb - 8) * w; s = 4 + (sb - 4) * S(90 * w); return b.L2 * S(s) - b.L1 * S(k - s), b.ankle + b.L2 * C(s) + b.L1 * C(k - s) - .004
    fond = math.degrees(math.acos(min(1, (bassin(1)[1] - b.kneez - .004) / b.L1)))      # cuisse arrière : le genou effleure le sol en bas
    def appui(w):
        """Appui sur la jambe gauche, pied droit tenu derrière. w : 0 = debout, 1 = genou arrière au sol."""
        y, z = bassin(w); p = 3 + pb * S(90 * w); th = lerp(8, fond, w)
        return Pose(hips=(dx, y, z), pitch=p, spine=(-4 - 5 * w, -4 * w, -16 - 6 * w), neck=(-p * .45, 3 * w, 14 + 6 * w), l=pied,
                    r=Leg(flex=p - th, abd=1, rot=-14, knee=152, foot=62), al=Arm(62 + 48 * w, 4, 0, 10, curl=.1), ar=prise)
    transfert = centre.but(hips=(dx, .002, b.hip_h(9) - .006), r=Plant(ec, 0, yaw=8, heel=18, knee=kn))
    libre = appui(0).but(ar=Arm(-34, 12, 0, 14, curl=.1)); passe = transfert.but(hips=(dx, 0, bassin(0)[1]), pitch=3, spine=(-3, 0, -8), neck=(-1, 0, 6), r=Leg(flex=4, abd=2, rot=1, knee=80, foot=24),
                                                                              al=Arm(38, 5, 0, 11, curl=.1), ar=Arm(-14, 12, 0, 14, curl=.1))
    cote = [K(.40, transfert), K(.72, passe, 'in'), K(1.08, libre, 'out'), K(1.36, appui(0)), K(1.46, appui(0))] + suivre(1.46, 3.16, appui, 0, 1) + [K(3.38, appui(1))] + suivre(3.38, 4.84, appui, 1, 0) \
         + [K(4.94, appui(0)), K(5.18, libre), K(5.50, passe, 'in'), K(5.80, transfert, 'out'), K(6.15, centre)]
    return Clip([K(0, centre)] + cote + [K(k.t + 6.15, k.pose.mirror(), k.ease) for k in cote], view=80)
