from poses import *
def clip(b):
    """Squat sumo : pieds larges ouverts à 45°, mains jointes à la poitrine, bassin qui descend droit entre les jambes."""
    main = Hand((.012, .20, -.13), 'poitrine', dir=(0, .55, 1), normal=(-1, 0, 0), elbow=(.8, -.1, -.8), curl=.1)
    a, c = math.radians(20), math.radians(86); av = b.L2 * math.sin(a) * .707; yh = -.065 * b.u              # tibia penché de 20° vers les orteils
    kz = b.ankle + b.L2 * math.cos(a); dx = math.sqrt((b.L1 * math.sin(c)) ** 2 - (av - yh) ** 2); e = b.hipw + dx - av
    gx, gy = e + av, av                                                                                      # genou en bas : pile dans l'axe du pied
    pole = lambda h: (gx - (b.hipw + e) / 2, gy - h[1] / 2, kz - (h[2] + b.ankle) / 2)
    hh = (0, 0, b.ankle + math.sqrt((b.leg * .993) ** 2 - (e - b.hipw) ** 2)); hb = (0, yh, kz + b.L1 * math.cos(c))
    pied = Plant(e, 0, yaw=45, knee=pole(hb))
    haut = Pose(hips=hh, l=pied, r=pied, al=main, ar=main)
    bas = haut.but(hips=hb, pitch=17, spine=(-4, 0, 0), neck=(-8, 0, 0))
    return Clip([K(0, haut), K(1.7, bas), K(2.2, bas), K(3.6, haut), K(4.0, haut)], view=25)
