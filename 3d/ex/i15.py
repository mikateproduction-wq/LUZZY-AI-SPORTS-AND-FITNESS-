from poses import *

def suivre(t0, t1, pose, w0, w1, n=12):
    """Trajet exact : la pose est recalculée n fois entre w0 et w1, départ et arrivée freinés."""
    s = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    return [K(t0 + (t1 - t0) * i / n, pose(lerp(w0, w1, s(i / n))), 'lin') for i in range(1, n + 1)]

def cale(b, p, E, a):
    """Avant-bras gauche plaqué, coude E (gauche, avant, haut) fixe : place le bassin pour que l'épaule soit à une longueur de bras du coude.
    a = angle du bras avec le plan du mur, vu de dessus (négatif : épaule derrière le coude, positif : épaule passée devant)."""
    W = (E[0], E[1] + .012, E[2] + math.sqrt(b.A2 ** 2 - .012 ** 2)); p = p.but(al=Palm(W[0], W[1] + b.wristz, W[2], dir=(0, 0, 1), normal=(0, 1, 0), elbow=(1, 0, 0)))
    for _ in range(7):
        q = b.solve([(p, 1)])[1]; Q = b.F['poitrine'][0]; S = q['upperarm_l']; r = math.sqrt(max(.01, b.A1 ** 2 - (E[2] - S.z) ** 2)); T = V((E[0] - r * math.cos(rad(a)), -(E[1] + r * math.sin(rad(a))), S.z))
        p.hips = (p.hips[0] + T.x - S.x, p.hips[1] - (T.y - S.y), p.hips[2]); k = Q.transposed() @ (_v(E) - (T + _v(W)) / 2); p.al.elbow = (k.x, -k.y, k.z)
    return p
def _v(t): return V((t[0], -t[1], t[2]))

def clip(b):
    """Dans une porte : avant-bras sur le montant, coude à hauteur d'épaule, un pas en avant pour ouvrir la poitrine."""
    u = b.u; ex = b.shw + .85 * b.A1 + .02; face = .0; ec = .11                                     # ex = axe du montant ; face = face du cadre côté personnage
    zb = b.hip_h(6) - .012; ze = zb + b.shh + .012 * u; E = (ex, face - .046, ze)
    base = lambda yg, yd, z=zb, hd=0, **k: Pose(hips=(0, 0, z), l=Plant(ec, yg, yaw=5), r=Plant(ec, yd, yaw=5, heel=hd), al=Arm(0, 7, 0, 12), ar=Arm(0, 7, 0, 12)).but(**k)
    y0 = cale(b, base(-.2, -.2), E, -36).hips[1]; pas = .43 * b.leg                                  # pieds à l'aplomb du bassin
    dt = base(y0, y0, hips=(0, y0, zb))
    pose_ = cale(b, base(y0, y0), E, -36)
    avance = cale(b, base(y0 + pas, y0, zb - .036 * u, 6), E, -9)
    def pas_(w):
        """Le pied gauche avance près du sol, semelle presque à plat, pendant que l'épaule arrive dans l'axe de la porte."""
        p = cale(b, base(y0, y0, zb - .036 * u * w, 6 * w), E, lerp(-36, -9, w))
        if not 0 < w < 1: return avance if w >= 1 else pose_
        p.l = Ankle((ec, y0 + pas * w, b.ankle + .050 * math.sin(math.pi * w) ** 1.2), pole=(.09, 1, .1), foot=0); q = b.solve([(p, 1)])[1]; t = q['calf_l'] - q['foot_l']
        p.l.foot = -math.degrees(math.atan2(-t.y, t.z)) + 14 * math.sin(math.pi * w) * (1 - w); return p
    def passe(w): return cale(b, base(y0 + pas, y0, zb - .036 * u, lerp(6, 24, w), pitch=lerp(0, 2, w), spine=(2 * w, 0, -5 * w), neck=(-3 * w, 0, 5 * w)), E, lerp(-9, 27, w))
    leve = dt.but(hips=(pose_.hips[0] * .6, y0, zb), al=Arm(6, 74, 74, 96, curl=.1))
    T = 7.45
    cote = [K(.2, dt), K(.90, leve), K(1.35, pose_)] + suivre(1.35, 2.05, pas_, 0, 1, 11) + suivre(2.05, 3.20, passe, 0, 1) + [K(5.20, passe(1))] + suivre(5.20, 5.95, passe, 1, 0, 9) + suivre(5.95, 6.55, pas_, 1, 0, 10) + [K(6.90, leve), K(T, dt)]
    return Clip([K(0, dt)] + cote + [K(k.t + T, k.pose.mirror(), k.ease) for k in cote], view=160, breathe=1,
                props=[Prop('cadre', at=(0, face + .06, 0), size=(2 * ex - .09, .12, 2.10))])
