from poses import *

def suivre(t0, t1, pose, w0, w1, n=16):
    """Trajet en arc : la pose est recalculée n fois entre w0 et w1, départ et arrivée freinés."""
    s = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    return [K(t0 + (t1 - t0) * i / n, pose(lerp(w0, w1, s(i / n))), 'lin') for i in range(1, n + 1)]

def clip(b):
    U = b.u; S = lambda a: math.sin(math.radians(a)); C = lambda a: math.cos(math.radians(a))
    ec = b.hipw * .80; dx = .062 * U; kn = (-.12, 1, .1)     # genou ramené dans l'axe du pied, hanche en dehors de l'appui
    # cadre de porte : une main sur chaque montant, à hauteur de taille, qui glisse un peu vers le bas pendant la descente
    xm = b.shw + .27 * b.arm; ym = .635 * b.arm; zm = b.stand + b.shh - .70 * b.arm; ep = .06
    prise = lambda w: Hand((xm + .004, ym - .014, zm - .19 * U * w), 'monde', dir=(0, 1, .10), normal=(-1, 0, 0), curl=.52, elbow=(.45, -.35, -.85))
    main = prise(0)
    pied = Plant(ec, 0, yaw=8, knee=kn)
    centre = debout(b, ecart=ec, yaw=8, genou=8).but(l=pied, r=pied, al=main, ar=main)
    def appui(w):
        """Appui sur la jambe gauche, jambe droite tendue devant. w : 0 = debout, 1 = squat complet sur une jambe."""
        k = 8 + 130 * w; s = 4 + 32 * S(90 * w); y = b.L2 * S(s) - b.L1 * S(k - s); z = b.ankle + b.L2 * C(s) + b.L1 * C(k - s)
        p = 2 + 14 * S(90 * w)
        return Pose(hips=(dx, y, z - .004), pitch=p, spine=(9 * w, 0, 0), neck=(-(p + 9 * w) * .7, 0, 0), l=pied,
                    r=Leg(flex=lerp(36, 83, S(90 * w)) + p, abd=1, rot=2, knee=6, foot=4), al=prise(w), ar=prise(w))
    transfert = centre.but(hips=(dx, .002, b.hip_h(9) - .006), r=Plant(ec, 0, yaw=8, heel=12, knee=kn))
    cote = [K(.45, transfert), K(1.15, appui(0)), K(1.30, appui(0))] + suivre(1.30, 3.20, appui, 0, 1) + [K(3.50, appui(1))] + suivre(3.50, 5.00, appui, 1, 0) \
         + [K(5.15, appui(0)), K(5.75, transfert.but(r=pied)), K(6.05, centre)]
    return Clip([K(0, centre)] + cote + [K(k.t + 6.05, k.pose.mirror(), k.ease) for k in cote], view=100,
                props=[Prop('cadre', at=(0, ym, 0), size=(2 * xm - .18, ep, 2.10))])
