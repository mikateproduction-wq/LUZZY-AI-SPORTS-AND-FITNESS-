"""Inchworm : flexion avant jambes tendues, marche des mains, planche, marche des pieds, redressement."""
from poses import *
import bisect
G = 9.81                                                     # vol : chute libre réelle du bassin

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur[, pente ou (pente d'arrivée, pente de départ)])]. Sans pente donnée : aucun dépassement, paliers immobiles."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j, depart):
        if len(pts[j]) > 2 and pts[j][2] is not None: return pts[j][2][depart] if isinstance(pts[j][2], tuple) else pts[j][2]
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i, 1) * h[i], pente(i + 1, 0) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def pied(b, x, ay, az, heel, yaw, hanche):
    """Pied dont la cheville est en (ay, az), genou plié dans le plan de la jambe et dans l'axe du pied. hanche = (avant, haut)."""
    y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[0], az - hanche[1]
    return Plant(x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw)) * math.hypot(dy, dz), -dz, dy))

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

def clip(b):
    """Inchworm : flexion avant jambes tendues, les mains marchent jusqu'à la planche, tenue, les pieds rejoignent les mains à petits pas, on se redresse ; quatre pas arrière ramènent au départ."""
    u = b.u; mx = b.shw * 1.0; xf = b.hipw * .95; mid = lambda P: (b.solve([(P, 1)]), b.F['poitrine'][1])[1]; s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
    LA, LB = -9, 70.5; PO = (.55, -.1, -.85)                   # inclinaison des jambes : pliée en avant, planche
    talon = lambda l: piste(l, [(-12, 0), (14, 0), (32, 22), (50, 46), (LB, 72)])
    dos = lambda l: piste(l, [(LA, 40), (12, 36), (45, 12), (LB, 8)]); nuque = lambda l: piste(l, [(LA, 14), (30, 4), (LB, -8)])
    bras = lambda l: piste(l, [(LA, 3), (22, 17), (48, 15), (LB, 1)])                                     # bras inclinés vers l'avant
    paume = lambda l: piste(l, [(LA, 74), (30, 0), (LB, 0)])                                             # en flexion avant on touche du bout des doigts, puis la paume se pose
    R, p = b.solve([(Pose(hips=(0, 0, .5), pitch=90, al=Palm(mx, .3)), 1)]); n = 'middle_03_l'; q = p[n] + R[n] @ (b.t[n] - b.h[n]); LG, ZT = -q.y - .3, q.z; EP = b.wristz - ZT      # bout des doigts
    def main(yt, l, z=0, plus=0):
        """Main dont le bout des doigts est en yt, paume relevée selon l ; z = levée. Renvoie (Hand, poignet)."""
        a = rad(max(0, paume(l) + plus)); c, s = math.cos(a), math.sin(a); wy, wz = yt - LG * c, ZT + LG * s + EP * c + z
        return Hand((mx, wy + b.palm * c - .022 * s, wz - b.palm * s - .022 * c), 'monde', dir=(0, c, -s), normal=(0, -s, -c), elbow=PO, curl=0), (wy, wz)
    def corps(l, ball=b.foot, rho=.985, moins=0):
        """Jambes tendues inclinées de l, buste réglé pour que les bras (à rho de leur longueur) touchent le sol. Renvoie la pose et l'avancée du bout des doigts."""
        jambe = .992 + .005 * piste(l, [(10, 0), (LB, 1)]) - moins; ay, az = cheville(b, ball - b.foot, talon(l)); h = (0, ay + jambe * b.leg * math.sin(rad(l)), az + jambe * b.leg * math.cos(rad(l))); _, (wy, wz) = main(0, l); ze = wz + rho * b.arm * math.cos(rad(bras(l)))
        lo, hi = 40, 150
        for _ in range(16):
            m = (lo + hi) / 2; P = Pose(hips=h, pitch=m, spine=(dos(l), 0, 0), neck=(nuque(l), 0, 0)); e = mid(P); lo, hi = (m, hi) if e.z > ze else (lo, m)
        return P, -e.y + rho * b.arm * math.sin(rad(bras(l))) - wy
    N = 40; TAB = [(lerp(LA, LB, i / N), corps(lerp(LA, LB, i / N))) for i in range(N + 1)]; ecart = [m - b.foot for _, (_, m) in TAB]; LL = [l for l, _ in TAB]
    E0, E1 = ecart[0], ecart[-1]; D = E1 - E0                # D = avancée d'un cycle
    T1, T2, T3, T4, T5, T6, T7, FIN = 1.7, 4.4, 5.2, 8.3, 9.7, 9.9, 11.8, 12.0       # mains au sol, planche, fin de tenue, pieds arrivés, debout, pas arrière
    NM, NP, NA = 10, 14, 4; LV = .022 * u
    def pas(t, a, c, n, premier, d0):
        """Position (avancée, levée) d'un membre qui alterne : n appuis au total, demi-pas au début et à la fin."""
        q = max(0, min(n, (t - a) / (c - a) * n)); s = D / ((n - 1) / 2); y, z = 0, 0
        for i in range(n):
            if (i % 2 == 0) != premier: continue
            v = min(1, max(0, q - i)); y += (s / 2 if i in (0, n - 1) else s) * s5(v); z += math.sin(math.pi * v) ** 2 if 0 < v < 1 else 0
        return d0 + y, z
    lisse = lambda t, a, c: (lambda x: x - .32 * math.sin(2 * math.pi * x) / (2 * math.pi))(min(1, max(0, (t - a) / (c - a))))      # vitesse presque constante, bouts adoucis
    hd = b.hip_h(4) - .012; P0, m0 = TAB[0][1]; H0 = main(m0, LA)[0]
    def avance(P, dy):
        P.hips = (P.hips[0], P.hips[1] + dy, P.hips[2]); vus = set()
        for m in (P.l, P.r, P.al, P.ar):
            if id(m) in vus: continue
            vus.add(id(m))
            if isinstance(m, Plant): m.y += dy
            elif isinstance(m, Hand): m.pos = (m.pos[0], m.pos[1] + dy, m.pos[2])
        return P
    def plie(k):
        """Flexion avant depuis les hanches : 0 = debout, 1 = bout des doigts au sol. Jambes tendues, bassin qui recule pour rester en équilibre."""
        rk = piste(k, [(0, .008), (.5, -.105 * u), (1, P0.hips[1])]); pi = P0.pitch * k; do = dos(LA) * piste(k, [(0, 0), (.45, .28), (1, 1)]); ay, az = cheville(b, 0, 0); hz = min(lerp(hd, P0.hips[2], k ** 2), az + math.sqrt((lerp(.9975, .992, k) * b.leg) ** 2 - (rk - ay) ** 2))
        h = (rk, hz); j = pied(b, xf, ay, az, 0, 5 * (1 - k), h); P = Pose(hips=(0, *h), pitch=pi, spine=(do, 0, 0), neck=(nuque(LA) * k, 0, 0), l=j, r=j)
        a = Arm(pi + .85 * do + 4 * math.sin(math.pi * k), 7, 0, lerp(12, 8, k), curl=.12); w = piste(k, [(.3, 0), (1, 1)])
        for s in 'lr': setattr(P, 'a' + s, melange(b, P, s, a, copy.deepcopy(H0), w))
        return P
    def recule(t):
        """Quatre petits pas arrière jusqu'au point de départ."""
        (gl, zl), (gr, zr) = pas(t, T6, T7, NA, False, 0), pas(t, T6, T7, NA, True, 0); yl, yr = D - gl, D - gr; hy = D * (1 - lisse(t, T6, T7)) + .008; sens = zr - zl; x = .028 * u * sens
        tl, tr = 24 * zl, 24 * zr; al, ar = cheville(b, yl, tl, .045 * u * zl), cheville(b, yr, tr, .045 * u * zr); port = [a[1] + math.sqrt((.993 * b.leg) ** 2 - (a[0] - hy) ** 2) for a in (al, ar)]
        hz = min(hd, -math.log(sum(math.exp(-60 * q) for q in port + [hd + .004])) / 60 + .002); bal = 12 * sens
        return Pose(hips=(x, hy, hz), pitch=1.5 * math.sin(math.pi * min(1, max(0, (t - T6) / (T7 - T6)))), yaw=-3 * sens, spine=(0, 0, 5 * sens), neck=(0, 0, -2 * sens), l=pied(b, xf, *al, tl, 5, (hy, hz)), r=pied(b, xf, *ar, tr, 5, (hy, hz)),
                    al=Arm(-bal, 7, 0, 12, curl=.12), ar=Arm(bal, 7, 0, 12, curl=.12))
    brute = lambda t: float(np.interp(E0 + D * (lisse(t, T1, T2) - lisse(t, T3, T4)), ecart, LL)); GT = np.arange(T1, T4 + .001, 1 / 60); gb = np.exp(-(np.arange(-24, 25) / 60 / .13) ** 2 / 2); BR = np.array([brute(t) for t in GT]); LI = np.convolve(np.pad(BR, 24, 'edge'), gb / gb.sum(), 'same')[24:-24]
    def incline(t):                                          # le bassin quitte et rejoint la planche en douceur, un peu avant les mains et les pieds
        w = s5((t - T1) / .4) * s5((T4 - t) / .4); return lerp(brute(t), float(np.interp(t, GT, LI)), w)
    def pose(b, x, brut=False):
        t = (x % 1) * FIN
        if t <= T1: return plie(s5(t / T1))
        if t > T5: return recule(t)
        if t >= T4: return avance(plie(1 - s5((t - T4) / (T5 - T4))), D)
        # mains puis pieds : le corps suit une seule famille de poses, réglée par la distance pieds-mains
        ml, zl = pas(t, T1, T2, NM, True, m0); mr, zr = pas(t, T1, T2, NM, False, m0); pl, el = pas(t, T3, T4, NP, True, 0); pr, er = pas(t, T3, T4, NP, False, 0)
        av, ar_ = lisse(t, T1, T2), lisse(t, T3, T4); l = incline(t); m = max(0, math.sin(math.pi * (av if t < T3 else ar_))); m = m * (2 - m)
        rec = piste(t, [(T3, 0), (T3 + .35, 1), (T3 + .9, 0)])      # premier pas des pieds : le bassin recule d'un centimètre pour garder les deux appuis
        P, _ = corps(l, b.foot + D * ar_, rho=.985 - .015 * m, moins=.004 * (m if t > T3 else 0) + .012 * rec); h = P.hips
        def besoin(y, z):                                    # jambes tendues : le talon du pied arrière se lève autant qu'il faut, celui du pied avant s'abaisse
            t0 = talon(l); lg = (.994 + .0045 * piste(l, [(40, 0), (LB, 1)])) * b.leg; f = lambda q: math.dist(cheville(b, y, q, LV * z), h[1:]) - lg; g = lambda q: f(q) + .010 * b.leg
            def zero(k, lo, hi):
                for _ in range(16): q = (lo + hi) / 2; lo, hi = (q, hi) if k(q) > 0 else (lo, q)
                return hi
            if f(t0) > 0: return zero(f, t0, 100)
            m = max(0, l - 30, t0 - 32); return t0 if g(t0) > 0 or m >= t0 else m if g(m) <= 0 else zero(g, m, t0)
        if brut: return besoin(pl, el), besoin(pr, er)
        def jambe(y, z, i): q = float(np.interp(t, GR, TAL[i])) if t > T3 else besoin(y, z); return pied(b, xf, *cheville(b, y, q, LV * z), q, 5 * (1 - min(1, max(0, (l - LA) / 15))), h[1:])
        tw = (mr - ml) / D * 14 if t < T3 else 0
        P = P.but(l=jambe(pl, el, 0), r=jambe(pr, er, 1), spine=(P.spine[0], 0, -tw), roll=(el - er) * 1.5, neck=(P.neck[0], 0, tw * .5)); rr = lambda d: 34 * m * max(0, min(1, d / (.35 * u))) if t < T3 else 0; P.al, P.ar = main(ml, l, .05 * u * zl, rr(mr - ml))[0], main(mr, l, .05 * u * zr, rr(ml - mr))[0]     # la main restée derrière roule sur les doigts
        return P
    GR = np.arange(T3, T4, 1 / 60); br = np.array([pose(b, t / FIN, True) for t in GR]).T; g = np.exp(-(np.arange(-9, 10) / 60 / .055) ** 2 / 2); g /= g.sum(); TAL = []
    for q in br: e = np.pad(q, 15, 'edge'); TAL.append(np.convolve(e, g, 'same')[15:-15])                      # déroulé du pied sans à-coup
    return Clip(fn=pose, dur=FIN, view=78)
