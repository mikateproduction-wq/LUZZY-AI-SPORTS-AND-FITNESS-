from poses import *

def clip(b):
    """Squat cosaque : pieds fixes et très écartés ; une jambe plie à fond talon au sol, l'autre reste tendue et pivote sur le talon, orteils vers le haut."""
    u, yaw = b.u, 28; zb = b.ankle + b.L2 * .61; s5 = lambda v: v * v * v * (v * (v * 6 - 15) + 10); fwd = V((math.sin(rad(yaw)), math.cos(rad(yaw)), 0))
    semelle = np.isin(b.domb, [b.gi['foot_r'], b.gi['ball_r']]); talon0 = -b.foot0['r'] * .05 * u - V((0, 0, b.ankle))
    def appui(e, hips, pel):                               # genou plié au-dessus de la ligne du pied
        H = V((hips[0], -hips[1], hips[2])) + pel @ (b.h['thigh_l'] - b.hip0); A = V((e, -.02, b.ankle)); s, c = math.sin(rad(yaw)), math.cos(rad(yaw)); best = None
        for i in range(-10, 86):
            pole = V((math.sin(rad(i)), -math.cos(rad(i)), .1)); k = b._ik(H, A, b.L1, b.L2, pole.copy())[0] - A; d = abs(k.x * c + k.y * s - .015)
            if best is None or d < best[0]: best = (d, (pole.x, -pole.y, .1))
        return Plant(e, .02, yaw=yaw, knee=best[1])
    def pose(e, p, a):                                     # p : 0 = debout au centre, 1 = en bas à gauche ; a = cheville de la jambe tendue (dehors, avant, haut)
        q = s5(min(1, max(0, p - .06) / .76)); pitch, roll = lerp(6, 33, p), 5 * p; pel = Rx(pitch) @ Ry(roll); plat = p < .10
        hx, hy = p * (e + .005 * u - b.hipw), lerp(0, -.13 * u, s5(min(1, p * 1.1))); off = pel @ (b.h['thigh_r'] - b.hip0)
        r = b.leg * lerp(.990, .996, p)                    # la hanche tourne autour du pied tendu : la jambe reste droite
        h = (hx, hy, a[2] + math.sqrt(max(0, r * r - (hx + off.x + a[0]) ** 2 - (hy - off.y - a[1]) ** 2)) - off.z)
        m = lambda: Hand((.014, lerp(.24, .29, p) * u, lerp(-.06, .08, p) * u), 'poitrine', dir=(-.05, .35, .9), normal=(-1, 0, 0), elbow=(lerp(.55, .75, p), .1, -1), curl=0)
        kn = (math.tan(rad(yaw)), 1, .1); pied = Plant(e, .02, yaw=yaw, knee=kn) if plat else Ankle(tuple(a), pole=(lerp(kn[0], 0, q), lerp(1, .16, q), lerp(.1, 1, q)), foot=lerp(6, -6, q))
        return Pose(hips=h, pitch=pitch, roll=roll, spine=(-7 * p, 3 * p, 0), neck=(-.5 * pitch, -5 * p, 0), l=Plant(e, .02, yaw=yaw, knee=kn) if plat else appui(e, h, pel), r=pied, al=m(), ar=m())
    def posee(e, p, sol=True):                             # le talon de la jambe tendue reste au même point du sol pendant que le pied pivote
        a, T, dz = V((e, .02, b.ankle)), V((e, .02, 0)) - fwd * .05 * u, 0
        for _ in range(5 if p >= .10 else 0):
            R, q = b.solve([(pose(e, p, a), 1)]); w = R['foot_r'] @ talon0
            if sol: dz = a.z - float(b.skin(R, q, semelle)[:, 2].min())
            a = V((T.x + w.x, T.y + w.y, dz if sol else -w.z))
        return pose(e, p, a)
    lo, hi = b.leg * .40, b.leg * .75                      # écart des pieds : celui qui amène les hanches à la profondeur zb
    for _ in range(16):
        e = (lo + hi) / 2; lo, hi = (e, hi) if posee(e, 1, False).hips[2] > zb else (lo, e)
    N = 12; P = [posee(e, s5(i / N)) for i in range(N + 1)]; ks = [K(0, P[0]), K(.2, P[0])]
    def cote(t, f):
        for i in range(1, N + 1): ks.append(K(t + 2.0 * i / N, f(P[i]), 'lin'))
        ks.append(K(t + 2.7, f(P[N])))
        for i in range(1, N + 1): ks.append(K(t + 2.7 + 1.8 * i / N, f(P[N - i]), 'lin'))
    cote(.2, lambda p: p); ks.append(K(5.0, P[0])); cote(5.0, lambda p: p.mirror())
    return Clip(ks + [K(9.8, P[0])], view=12)
