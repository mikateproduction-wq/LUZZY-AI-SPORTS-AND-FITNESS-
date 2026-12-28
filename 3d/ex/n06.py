from poses import *

def _v(t): return V((t[0], -t[1], t[2]))
def suivre(t0, t1, pose, w0, w1, n=12):
    """Trajet exact : la pose est recalculée n fois entre w0 et w1, départ et arrivée freinés."""
    s = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    return [K(t0 + (t1 - t0) * i / n, pose(lerp(w0, w1, s(i / n))), 'lin') for i in range(1, n + 1)]

def cale(b, p, E, a):
    """Avant-bras gauche plaqué au mur, coude E (gauche, avant, haut) fixe : place le bassin pour que l'épaule soit à une longueur de bras du coude.
    a = angle vu de dessus entre le bras et la perpendiculaire au mur (positif : coude un peu en avant de l'épaule)."""
    W = (E[0], E[1] + .012, E[2] + math.sqrt(b.A2 ** 2 - .012 ** 2)); p = p.but(al=Palm(W[0], W[1] + b.wristz, W[2], dir=(0, 0, 1), normal=(0, 1, 0), elbow=(1, 0, 0)))
    for _ in range(7):
        q = b.solve([(p, 1)])[1]; Q = b.F['poitrine'][0]; S = q['upperarm_l']; r = math.sqrt(max(.01, b.A1 ** 2 - (E[2] - S.z) ** 2)); T = V((E[0] + r * math.sin(rad(a)), -(E[1] - r * math.cos(rad(a))), S.z))
        p.hips = (p.hips[0] + T.x - S.x, p.hips[1] - (T.y - S.y), p.hips[2]); k = Q.transposed() @ (_v(E) - (T + _v(W)) / 2); p.al.elbow = (k.x, -k.y, k.z)
    return p

def pieds(cx, cy, th, e, tg, td):
    """Deux pieds de part et d'autre de (cx, cy) pour un corps orienté à th degrés (+ = vers la gauche) ; tg, td = orientation de chaque pied."""
    c, s = math.cos(rad(th)), math.sin(rad(th)); return Plant(cx + e * c, cy - e * s, yaw=tg), Plant(-(cx - e * c), cy + e * s, yaw=-td)

def clip(b):
    """Face au mur à longueur de bras, quart de tour, avant-bras à plat sur le mur, puis le buste se détourne du mur."""
    u = b.u; e = .115; zb = b.hip_h(5) - .012; zs = zb + b.shh
    D = b.shy + b.arm * .975 + b.wristz                                                       # le mur est à une longueur de bras
    pendu = Arm(2, 9, 0, 14); mur = Palm(b.shw, D, zs - .03 * u, dir=(0, 0, 1), normal=(0, 1, 0), elbow=(.35, -.3, -1))
    l0, r0 = Plant(e, 0, yaw=6), Plant(e, 0, yaw=6)
    face = Pose(hips=(0, 0, zb), l=l0, r=r0, al=mur, ar=mur)
    E = (-.30 * b.A1, D - .046, zs + .036 * u)
    def tourne(w, l=l0, r=r0): return cale(b, Pose(hips=(0, 0, zb), yaw=lerp(-86, -104, w), spine=(1.5 * w, 0, lerp(0, -15, w)), neck=(-1.5 * w, 0, 0), l=l, r=r, al=pendu, ar=pendu), E, lerp(20, -5, w))
    h0, h1 = tourne(0).hips, tourne(1).hips; cx, cy = (h0[0] + h1[0]) / 2 + .01, (h0[1] + h1[1]) / 2
    l1, r1 = pieds(cx, cy, -92, e, -84, -106); cote_ = lambda w: tourne(w, l1, r1)
    demi = face.but(hips=(cx * .5, cy * .45, zb - .008), yaw=-44, r=r1, ar=Arm(24, 14, 0, 40), neck=(0, 0, -10))
    T = 7.4; quitte = face.but(yaw=-7, ar=Palm(b.shw, D - .10, zs - .09 * u, dir=(0, -.22, 1), normal=(0, 1, .22), elbow=(.35, -.3, -1)))
    un = [K(.35, face), K(.62, quitte), K(1.20, demi), K(1.82, cote_(0))] + suivre(1.90, 3.10, cote_, 0, 1) + [K(5.25, cote_(1))] + suivre(5.25, 6.00, cote_, 1, 0, 9) + [K(6.55, demi), K(7.10, quitte), K(T, face)]
    un.insert(3, K(1.90, cote_(0)))
    un = [K(k.t, k.pose.mirror(), k.ease) for k in un]                                        # côté droit d'abord : la poitrine s'ouvre vers la caméra
    return Clip([K(0, face)] + un + [K(k.t + T, k.pose.mirror(), k.ease) for k in un], view=138, breathe=1, props=[Prop('mur', at=(0, D, 0))])
