from poses import *

def genou(b, hips, ecart, yaw, dehors=.0):
    """Pôle du genou pour qu'il reste au-dessus de la ligne du pied (dehors = écart voulu vers l'extérieur)."""
    H, A = V((b.hipw, -hips[1], hips[2])), V((ecart, -.02, b.ankle)); s, c = math.sin(rad(yaw)), math.cos(rad(yaw)); best = None
    for i in range(-20, 86):
        pole = V((math.sin(rad(i)), -math.cos(rad(i)), .15)); k = b._ik(H, A, b.L1, b.L2, pole.copy())[0] - A; d = abs(k.x * c + k.y * s - dehors)
        if best is None or d < best[0]: best = (d, (pole.x, -pole.y, .15))
    return best[1]

def clip(b):
    """Squat complet tenu : pieds un peu plus larges que les hanches, talons au sol, coudes à l'intérieur des genoux."""
    e, y, u = b.hipw + .085, 30, b.u
    def mains(p): return Hand((.013, (.20 + .03 * p) * u, (-.05 + .14 * p) * u), 'poitrine', dir=(-.02, .30 - .25 * p, .95), normal=(-1, 0, 0), elbow=(.35 - .15 * p, .1, -1), curl=0)
    def pose(p, **k):                                      # p : 0 = debout, 1 = squat complet
        prof = 1.24 * p; q = squat(b, prof, ecart=e, yaw=y, buste=40 * min(1, prof) - 14 * max(0, p - .6) / .4)
        h = (0, q.hips[1] + .045 * u * math.sin(math.pi * min(1, p * 1.05)), min(q.hips[2], b.hip_h(4) - .012)); g = genou(b, h, e, y, .015 * p)
        return q.but(hips=h, spine=(-7 * p, 0, 0), neck=(-q.pitch * .5 + 3 * p, 0, 0), l=Plant(e, .02, yaw=y, knee=g), r=Plant(e, .02, yaw=y, knee=g), al=mains(p), ar=mains(p)).but(**k)
    haut = pose(0); debt = haut.but(al=Arm(0, 7, 0, 12), ar=Arm(0, 7, 0, 12)); bas = pose(1)
    inspire = bas.but(spine=(-11, 0, 0), pitch=bas.pitch - 1.5, shrug=2.5, hips=(0, bas.hips[1], bas.hips[2] + .006))      # la poitrine monte
    expire = bas.but(spine=(-6, 0, 0), hips=(0, bas.hips[1], bas.hips[2] - .010))                                         # les hanches se relâchent
    N = 12; s = lambda v: v * v * v * (v * (v * 6 - 15) + 10)
    ks = [K(0, debt), K(.9, haut)] + [K(.9 + 2.2 * i / N, pose(s(i / N)), 'lin') for i in range(1, N + 1)]
    ks += [K(4.3, inspire), K(5.9, expire), K(7.2, inspire), K(8.8, bas)] + [K(8.8 + 2.4 * i / N, pose(s(1 - i / N)), 'lin') for i in range(1, N + 1)]
    return Clip(ks + [K(12.0, debt), K(12.4, debt)], view=50)
