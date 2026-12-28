"""Vinyasa dynamique, deux tours : planche, chaturanga, chien tête en haut, chien tête en bas, puis un pied avance entre les mains et le buste se relève :
guerrier I au premier tour (pied gauche), guerrier II au second (pied droit). Retour des mains au sol, planche."""
from poses import *
import bisect
s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur)] : aucun dépassement, paliers immobiles, vitesse continue aux points de passage."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    v = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * v) * (1 - v) ** 2 * X[i] + v * (1 - v) ** 2 * a + v * v * (3 - 2 * v) * X[i + 1] + v * v * (v - 1) * c

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; lim = .011; long = .985 * b.arm; bout = lambda R, p: min((p[n] + R[n] @ (b.t[n] - b.h[n])).z for n in (f'{f}_03_{s}' for f in FINGERS + ('thumb',))); f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); lim = min(lim, bout(R, p)) if isinstance(g, Palm) else lim; e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'lowerarm_{s}'].transposed() @ R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * min(long, lerp(d0.length, d1.length, k)); po = tri(R['spine_03'].transposed() @ p0.lerp(p1, k))
    R, p = b.solve([(P.but(**{'a' + s: Hand(tri(w), 'monde', elbow=po)}), 1)]); h = R[f'lowerarm_{s}'] @ h0.to_quaternion().slerp(h1.to_quaternion(), k).to_matrix(); fd, nm = h @ f0, h @ b.m0[s]      # le poignet passe d'un pli à l'autre, sans se casser
    H = Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=po, curl=max(0, lerp(G0.curl, G1.curl, k / .55) if isinstance(G1, Palm) else lerp(G0.curl, G1.curl, (k - .45) / .55) if isinstance(G0, Palm) else lerp(G0.curl, G1.curl, k)))      # doigts ouverts près du sol
    if w.z < .35:                                            # la main se présente au-dessus du sol : aucun doigt ne le traverse
        H.pos = (H.pos[0], H.pos[1], H.pos[2] + max(0, lim - bout(*b.solve([(P.but(**{'a' + s: H}), 1)]))))
    return H

def coude(b, P):
    p = b.solve([(P, 1)])[1]; m = b.err['bras_l']; return -100 * m if m > 1e-5 else math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']))

def clip(b):
    u, D, xm, xp, L1, L2 = b.u, 8.6, b.shw * 1.04, b.hipw, b.L1, b.L2; s, c = lambda a: math.sin(rad(a)), lambda a: math.cos(rad(a))
    main = lambda o: Palm(xm, 0, dir=(.05, 1, 0), elbow=(o, -.35, -.75))
    def corps(th, v, yt):
        """Jambes tendues sur les orteils, inclinées de th degrés ; rel = inclinaison du buste + th (90 = corps droit)."""
        q = Rx(v['talon']) @ V((0, -b.foot, b.ballz - b.ankle)); L = b.leg * .998; o = lambda: Plant(xp, yt - b.foot, yaw=0, heel=v['talon'], knee=(0, s(th), -c(th)))
        return Pose(hips=(0, yt + q.y + L * c(th), b.ballz - q.z + L * s(th)), pitch=v['rel'] - th, spine=(v['dos'], 0, 0), neck=(v['nuque'], 0, 0), l=o(), r=o(), al=main(v['ouvre']), ar=main(v['ouvre']))
    def angle(v, yt):                                                     # hanches plus hautes = bras plus tendus
        lo, hi = -6, 85
        for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if coude(b, corps(m, v, yt)) > v['coude'] else (lo, m)
        return lo
    planche_ = dict(rel=84, dos=8, nuque=-8, coude=5, talon=72, ouvre=.5); yt = -1.3 * u
    for _ in range(6): yt += b.solve([(corps(angle(planche_, yt), planche_, yt), 1)])[1]['upperarm_l'].y      # épaules au-dessus des poignets
    chat = dict(rel=87, dos=4, nuque=-14, coude=98, talon=90, ouvre=.28); haut = dict(rel=74, dos=-44, nuque=-20, coude=6, talon=84, ouvre=.5); chien = dict(rel=150, dos=-5, nuque=8, coude=5, talon=26, ouvre=.7)
    def ouverture(v):
        P = corps(angle(v, yt), v, yt); p = b.solve([(P, 1)])[1]; S, W = p['upperarm_l'], p['hand_l']; H = V((0, -P.hips[1], P.hips[2])); return (math.degrees(math.atan2(H.z - S.z, -(H.y - S.y)) - math.atan2(S.z - W.z, -(S.y - W.y))) + 180) % 360 - 180
    lo, hi = 110, 215
    for _ in range(11): m = (lo + hi) / 2; lo, hi = (m, hi) if ouverture(chien | dict(rel=m)) > 7 else (lo, m)
    chien['rel'] = lo; pas = dict(rel=96, dos=48, nuque=-22, coude=6, talon=66, ouvre=.6)
    cles = [(0, planche_), (.15, planche_), (1.25, chat), (1.4, chat), (2.3, haut), (2.5, haut), (3.45, chien), (3.9, chien), (4.35, dict(dos=36, rel=120)), (4.75, pas), (7.9, pas | dict(talon=72)), (8.45, planche_), (D, planche_)]
    v = lambda t: {k: piste(t, [(a, d[k]) for a, d in cles if k in d]) for k in planche_}
    G = np.linspace(0, D, 259); TH = [angle(v(t), yt) for t in G]; corps_ = lambda t: corps(float(np.interp(t, G, TH)), v(t), yt)
    # guerriers, pied gauche devant : genou au-dessus de la cheville, jambe arrière tendue, talon arrière posé
    yf, xf = -.10 * u, .135 * u; yj, zj = yf + L2 * s(4) - L1 * c(12), b.ankle + L2 * c(4) + L1 * s(12)
    def guerrier(deux):
        psi, yaw, xr = (65, 80, 0) if deux else (10, 60, .11 * u); hy = yj - b.hipw * s(psi); cx = xf - b.hipw * c(psi); h = (cx, hy, zj); hl = (0, (yj + hy) / 2, zj - .15 * u)
        port = lambda x, y, z: y - math.sqrt((b.leg * .996) ** 2 - (z - b.ankle) ** 2 - (x + xr) ** 2)
        yr = max(port(cx - b.hipw * c(psi), hy - b.hipw * s(psi), zj), port(-b.hipw, hl[1], hl[2])); lo, hi = 25, 125
        bas = lambda p: Pose(hips=hl, pitch=p, spine=(44, 0, 0), neck=(-22, 0, 0), al=main(.6), ar=main(.6))
        for _ in range(16): m = (lo + hi) / 2; p = b.solve([(bas(m), 1)])[1]; lo, hi = (m, hi) if (p['upperarm_l'] - V((xm, 0, b.wristz))).length > .992 * b.arm else (lo, m)
        PL = hi; pd = (s(.7 * yaw), c(.7 * yaw), -.3)
        def pose(t):
            C = corps_(t); w = s5((t - 4.5) / .75) - s5((t - 7.5) / .75); e = piste(t, [(5.0, 0), (5.95, 1), (6.75, 1), (7.6, 0)]); r = piste(t, [(5.15, 0), (6.0, 1), (6.7, 1), (7.45, 0)]); mx = lambda x, y: tuple(lerp(i, j, w) for i, j in zip(x, y))
            H = tuple(lerp(i, j, e) for i, j in zip(hl, h)); Q = Pose(hips=mx(C.hips, H), pitch=lerp(C.pitch, lerp(PL, 1 if deux else 6, e), w), yaw=-psi * r, spine=mx(C.spine, (lerp(44, -4 if deux else -14, e), 0, 0 if deux else 7 * r)),
                neck=mx(C.neck, (lerp(-22, 0 if deux else -9, e), 0, 62 * r if deux else 3 * r)), al=C.al, ar=C.ar)
            # pied gauche : passe sous le bassin, se pose entre les mains, puis repart
            a, z = piste(t, [(3.92, 0), (4.72, 1), (7.95, 1), (8.48, 0)]), piste(t, [(3.92, 0), (4.30, .13 * u), (4.72, 0), (7.95, 0), (8.22, .12 * u), (8.48, 0)]); k0 = C.l
            hp = piste(t, [(3.92, 0), (4.25, 1), (4.72, 0), (7.95, 0), (8.2, 1), (8.48, 0)]); g = s5(a * 2.2)
            Q.l = Plant(lerp(xp, xf, a), lerp(yt - b.foot, yf, a), z, yaw=lerp(16, 4, r) * a, heel=lerp(k0.heel, 0, a) + 28 * hp, knee=tuple(lerp(i, j, g) for i, j in zip(k0.knee, (lerp(.46, .06, r), 1, .25))))
            # pied droit : petit pas vers l'avant, talon posé vers l'intérieur ; retour sur les orteils avant que le gauche ne parte
            a, z = piste(t, [(4.72, 0), (5.2, 1), (7.5, 1), (7.95, 0)]), piste(t, [(4.72, 0), (4.96, .045 * u), (5.2, 0), (7.5, 0), (7.72, .045 * u), (7.95, 0)])
            Q.r = Plant(lerp(xp, xr, a), lerp(yt - b.foot, yr, a), z, yaw=yaw * a, heel=lerp(k0.heel, 0, a), knee=tuple(lerp(i, j, a) for i, j in zip(C.r.knee, pd)))
            if 5.03 < t < 7.6:                                            # les bras quittent le sol vers l'avant, montent (I) ou s'ouvrent (II)
                q = piste(t, [(5.05, 0), (6.0, 1), (6.7, 1), (7.55, 0)]); A = Arm(lerp(92, 90 if deux else 173, q), lerp(0, 88 if deux else 5, q), 0, lerp(10, 4, q), pron=lerp(85, 85 if deux else 4, q), wrist=-60 * (1 - q) ** 2, curl=0)
                k = s5((t - 5.03) / .45) * (1 - s5((t - 7.15) / .45))
                for m in 'lr': setattr(Q, 'a' + m, melange(b, Q, m, main(.6), A, k))
            return Q
        pose.info = dict(PL=PL, hl=hl, h=h, yr=yr); return pose
    I, II = guerrier(False), guerrier(True)
    def f(b, w): t = w * 2 * D; return I(t) if t < D else II(t - D).mirror()
    k = Clip(fn=f, dur=2 * D, view=72, elev=9, props=[Prop('tapis', at=(0, yt / 2 + .06, 0), size=(.80, 2.0 * u, .012))]); k.info = dict(I=I.info, II=II.info, yt=yt, chien=chien['rel'], th=[round(TH[int(t * 30)]) for t in (0, 1.3, 2.4, 3.6, 4.75)]); return k
