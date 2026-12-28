from poses import *

def clip(b):
    """Squat complet, coudes contre les genoux ; une main au sol, l'autre bras s'ouvre vers le plafond, le regard suit la main."""
    e, y, u = b.hipw + .10, 32, b.u; s5 = lambda v: v * v * v * (v * (v * 6 - 15) + 10)
    def genou(hips, pel, s, dehors):                       # pôle du genou : au-dessus de la ligne du pied
        sg = 1 if s == 'l' else -1; H = V((hips[0], -hips[1], hips[2])) + pel @ (b.h[f'thigh_{s}'] - b.hip0); H.x *= sg; A = V((e, -.02, b.ankle)); c, n = math.cos(rad(y)), math.sin(rad(y)); best = None
        for i in range(-20, 86):
            pole = V((math.sin(rad(i)), -math.cos(rad(i)), .15)); k = b._ik(H, A, b.L1, b.L2, pole.copy())[0] - A; d = abs(k.x * c + k.y * n - dehors)
            if best is None or d < best[0]: best = (d, (pole.x, -pole.y, .15))
        return Plant(e, .02, yaw=y, knee=best[1])
    def jambes(p, dehors): q = Rx(p.pitch) @ Ry(p.roll); return p.but(l=genou(p.hips, q, 'l', dehors), r=genou(p.hips, q, 'r', dehors))
    def mains(p, large): return Hand((.013, (.20 + .012 * p) * u, (-.05 + .13 * p) * u), 'poitrine', dir=(-.02, .30 - .25 * p, .95), normal=(-1, 0, 0), elbow=(lerp(.35, large, p), .1, -1), curl=0)
    def desc(p, large):                                    # p : 0 = debout, 1 = squat complet
        prof = 1.24 * p; q = squat(b, prof, ecart=e, yaw=y, buste=40 * min(1, prof) - 13 * max(0, p - .6) / .4)
        h = (0, q.hips[1] + .045 * u * math.sin(math.pi * min(1, p * 1.05)), min(q.hips[2], b.hip_h(4) - .012))
        return jambes(q.but(hips=h, spine=(-6 * p, 0, 0), neck=(-q.pitch * .5 + 3 * p, 0, 0), al=mains(p, large), ar=mains(p, large)), .02 * p)
    def contact(large):                                    # distance coude - axe de la cuisse
        _, q = b.solve([(desc(1, large), 1)]); a, c, k = q['thigh_l'], q['lowerarm_l'], q['calf_l']; d = k - a; v = max(0, min(1, (c - a).dot(d) / d.dot(d))); return (c - a - d * v).length
    large = min((i * .1 for i in range(0, 22)), key=lambda v: abs(contact(v) - (b.thighr * .78 + .042)))
    C = desc(1, large); N = 12

    sol = lambda: Palm(b.shw * .62, .355 * u, dir=(.25, 1, 0), elbow=(1, -.25, -.1))
    def penche(spine, neck, al, tendu):                    # le buste s'incline juste assez pour que la main droite touche le sol
        lo, hi = 20, 75
        for _ in range(14):
            m = (lo + hi) / 2; P = jambes(C.but(pitch=m, spine=spine, neck=neck, al=al, ar=sol()), .02); _, q = b.solve([(P, 1)])
            w = V((-b.shw * .62, -.355 * u, b.wristz)); lo, hi = (m, hi) if (q['upperarm_r'] - w).length > b.arm * tendu else (lo, m)
        return P
    def angles(P, d):                                      # flex, abd du bras gauche pour pointer dans la direction d (monde)
        R, _ = b.solve([(P, 1)]); v = (R['spine_03'].transposed() @ V((d[0], -d[1], d[2]))).normalized(); return math.degrees(math.atan2(-v.y, -v.z)), math.degrees(math.asin(v.x))
    F = penche((8, -8, 6), (-20, 0, -4), Arm(74, 2, 0, 16, curl=0), .98); f, a = angles(F, (.05, .85, -.42)); F = F.but(al=Arm(f, a, 0, 18, curl=0))
    def ouvert(rot, ext, nk):
        P = penche((ext, -12, rot), nk, Arm(80, 80), .985); f, a = angles(P, (.16, .04, 1)); return P.but(al=Arm(f - 180 if f > 0 else f + 180, 180 - a, 0, 5, curl=0))
    R1, R2 = ouvert(40, -2, (-14, 4, 58)), ouvert(46, -5, (-16, 4, 62)); inspire = R1.but(shrug=2.5, spine=(-5, -12, 40))
    P = [desc(s5(i / N), large) for i in range(N + 1)]
    ks = [K(0, P[0]), K(.2, P[0])] + [K(.2 + 1.7 * i / N, P[i], 'lin') for i in range(1, N + 1)] + [K(2.2, C)]
    ks += [K(3.0, F), K(4.2, R1), K(5.2, inspire), K(6.6, R2), K(7.7, F), K(8.1, F.mirror()), K(9.3, R1.mirror()), K(10.3, inspire.mirror()), K(11.7, R2.mirror()), K(12.7, F.mirror()), K(13.3, C)]
    return Clip(ks + [K(13.3 + 1.6 * i / N, P[N - i], 'lin') for i in range(1, N + 1)] + [K(15.0, P[0])], view=20)
