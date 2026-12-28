from poses import *

def prise(b, p):
    """Main droite posée sur le devant du bras gauche, juste au-dessus du coude, pour la pose p. Renvoie la cible, dans le repère de la poitrine."""
    q = b.solve([(p, 1)])[1]; Q, o = b.F['poitrine']; loc = lambda n: Q.transposed() @ (q[n] - o)
    E, S = loc('lowerarm_l'), loc('upperarm_l'); d = (E - S).normalized(); f = V((-d.y, d.x, 0)).normalized(); f = -f if f.y > 0 else f        # f : vers l'extérieur du bras, côté avant
    c = E - d * .038 * b.u + f * (.060 if b.thighr > .1 else .046) - V((0, 0, .012)); doigts = (-d * .72 + V((0, 0, .70))).normalized()
    m = lambda v: (-v.x, -v.y, v.z)
    return lambda recul=0: Hand(m(c + f * recul - V((0, 0, recul * .8))), 'poitrine', dir=m(doigts), normal=m(-f), elbow=(.55, .15, -1), curl=.30)

def clip(b):
    """Un bras tendu en travers de la poitrine, l'autre main le tire vers soi. Buste et regard restent de face."""
    dt = debout(b, ecart=.12, yaw=8).but(shrug=-3)
    trav = lambda a, c: Arm(89, a, -88, c, pron=35, curl=.12)
    devant = dt.but(al=Arm(78, -8, -50, 14, pron=20, curl=.12), ar=Arm(22, -4, -20, 55, curl=.15))
    croise = dt.but(al=trav(-44, 16)); tire = dt.but(al=trav(-57, 22))
    pc, pt = prise(b, croise), prise(b, tire)
    pret, pose_, etire = croise.but(ar=pc(.085)), croise.but(ar=pc()), tire.but(ar=pt())
    un = [K(.25, dt), K(1.05, devant), K(1.70, pret), K(2.05, pose_), K(2.95, etire), K(5.15, etire), K(5.65, pose_), K(5.95, pret), K(6.45, devant), K(7.20, dt)]
    return Clip([K(0, dt)] + un + [K(k.t + 7.2, k.pose.mirror(), k.ease) for k in un], view=14, breathe=1)
