"""Salutation au soleil lente : mains au cœur, bras levés, flexion avant, pas arrière vers la planche, genoux posés, cobra doux, chien tête en bas, pas avant, retour debout."""
from poses import *
import bisect

s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur (nombre ou n-uplet) à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: k = s5((t - a) / (c - a)); return tuple(lerp(i, j, k) for i, j in zip(x, y)) if isinstance(x, tuple) else lerp(x, y, k)
    return pts[-1][1]
def courbe(t, *pts):
    """Courbe lisse sans dépassement ni arrêt aux points intermédiaires ; vitesse nulle aux deux bouts. pts = (temps, n-uplet)."""
    X = [p[0] for p in pts]
    if t <= X[0]: return pts[0][1]
    if t >= X[-1]: return pts[-1][1]
    i = bisect.bisect_right(X, t) - 1; h = [q - p for p, q in zip(X, X[1:])]; out = []
    for Y in zip(*[p[1] for p in pts]):
        d = [(q - p) / k for p, q, k in zip(Y, Y[1:], h)]
        def pente(j):
            if j in (0, len(X) - 1) or d[j - 1] * d[j] <= 0: return 0
            a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
        u = (t - X[i]) / h[i]; out.append((1 + 2 * u) * (1 - u) ** 2 * Y[i] + u * (1 - u) ** 2 * h[i] * pente(i) + u * u * (3 - 2 * u) * Y[i + 1] + u * u * (u - 1) * h[i] * pente(i + 1))
    return tuple(out)

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c
def pied(b, x, y, z, heel, yaw, hanche):
    """Pied posé en y, genou plié dans le plan de la jambe. hanche = (avant, haut)."""
    ay, az = cheville(b, y, heel, z); dy, dz = ay - hanche[0], az - hanche[1]; return Plant(x, y, z, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw)) * math.hypot(dy, dz), -dz, dy))

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * lerp(d0.length, d1.length, k); h = h0.to_quaternion().slerp(h1.to_quaternion(), k); fd, nm = h @ f0, h @ b.m0[s]
    H = Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=tri(R['spine_03'].transposed() @ p0.lerp(p1, k)), curl=lerp(G0.curl, G1.curl, k))
    if w.z < .35:                                                   # la main se présente au-dessus du sol : aucun doigt ne le traverse
        R, p = b.solve([(P.but(**{'a' + s: H}), 1)]); bas = min((p[n] + R[n] @ (b.t[n] - b.h[n])).z for n in (f'{f}_03_{s}' for f in FINGERS + ('thumb',))); H.pos = (H.pos[0], H.pos[1], H.pos[2] + max(0, .011 - bas))
    return H

def clip(b):
    u, xf, xm, A, T, zk = b.u, b.hipw * .95, b.shw, b.arm, b.shh, b.kneez + .001; TAL = 72
    # ------------------------------------------------ corps, mains fixes au sol (poignets à y = 0)
    COUDE = lambda k: (lerp(.55, .14, k), lerp(-.10, -.90, k), lerp(-.85, -.45, k))      # k : 0 = bras tendus, 1 = coudes serrés, vers les pieds
    def P_(h, pitch, dos, nuque, k=0, l=None, r=None, x=0): m = Palm(xm, 0, elbow=COUDE(k)); return Pose(hips=(x, h[0], h[1]), pitch=pitch, spine=(dos, 0, 0), neck=(nuque, 0, 0), l=l, r=r, al=m, ar=m)
    def epaule(P): p = b.solve([(P, 1)])[1]; e = (p['upperarm_l'] + p['upperarm_r']) / 2; return e, abs(p['upperarm_l'].x)
    W = V((0, 0, b.wristz))
    def allonge(P, w=None): e, sx = epaule(P); return math.sqrt((e - (V((0, -w[0], w[1])) if w else W)).length ** 2 + (sx - xm) ** 2) / A
    def tenu(h, dos, nuque, rho, k=0, t=90, w=(0, b.wristz), **q):
        """Le buste s'incline pour que la distance épaule-poignet vaille rho longueurs de bras."""
        H = V((0, -h[0], h[1]))
        for _ in range(7):
            e, sx = epaule(P_(h, t, dos, nuque, k)); d, g = e - H, V((0, -w[0], w[1])) - H; R2 = (rho * A) ** 2 - (sx - xm) ** 2; L, D = d.length, g.length
            c = max(-1, min(1, (L * L + D * D - R2) / (2 * L * D))); t += math.degrees(math.atan2(d.z, -d.y)) - math.degrees(math.atan2(g.z, -g.y) + math.acos(c))
        return P_(h, t, dos, nuque, k, **q)
    # ------------------------------------------------ famille « jambes tendues inclinées de l » : flexion avant (LA) ... planche (LB), bout des doigts fixe en LG
    LA, LB = -9, 70.5; Q = b.solve([(Pose(hips=(0, 0, .5), pitch=90, al=Palm(xm, .3)), 1)]); n = 'middle_03_l'; q = Q[1][n] + Q[0][n] @ (b.t[n] - b.h[n]); LG, ZT = -q.y - .3, q.z; EP = b.wristz - ZT
    par = lambda l, *pts: courbe(l, *[(x, (y,)) for x, y in pts])[0]
    talon = lambda l: par(l, (-12, 0), (14, 0), (32, 22), (50, 46), (LB, 72)); dosl = lambda l: par(l, (LA, 40), (20, 24), (45, 10), (LB, 8)); nuql = lambda l: par(l, (LA, 14), (30, 4), (LB, -8))
    bras = lambda l: par(l, (LA, 3), (22, 17), (48, 15), (LB, 1)); paume = lambda l: par(l, (LA, 58), (30, 0), (LB, 0))
    def main(l):
        """Main dont le bout des doigts reste en LG, paume relevée selon l. Renvoie (Hand, poignet)."""
        a = rad(max(0, paume(l))); c, s = math.cos(a), math.sin(a); wy, wz = LG - LG * c, ZT + LG * s + EP * c
        return Hand((xm, wy + b.palm * c - .022 * s, wz - b.palm * s - .022 * c), 'monde', dir=(0, c, -s), normal=(0, -s, -c), elbow=COUDE(0), curl=0), (wy, wz)
    def corps(l, jambe=.996):
        """Renvoie (hanches, buste, écart entre le bout des doigts et l'avant du pied) ; bras presque tendus."""
        ay, az = cheville(b, -b.foot, talon(l)); h = (ay + jambe * b.leg * math.sin(rad(l)), az + jambe * b.leg * math.cos(rad(l))); wy, wz = main(l)[1]; ze = wz + .985 * A * math.cos(rad(bras(l))); lo, hi = 40, 150
        for _ in range(16):
            m = (lo + hi) / 2; b.solve([(Pose(hips=(0, *h), pitch=m, spine=(dosl(l), 0, 0), neck=(nuql(l), 0, 0)), 1)]); e = b.F['poitrine'][1]; lo, hi = (m, hi) if e.z > ze else (lo, m)
        ec = -e.y + .985 * A * math.sin(rad(bras(l))) - wy + LG; return (h[0] + LG - ec, h[1]), m, ec
    N = 40; LL = [lerp(LA, LB, i / N) for i in range(N + 1)]; TAB = [corps(l) for l in LL]; EC = [q[2] for q in TAB]
    def famille(e): l = float(np.interp(e, EC, LL)); return (l, *[float(np.interp(e, EC, [f(q) for q in TAB])) for f in (lambda q: q[0][0], lambda q: q[0][1], lambda q: q[1])])
    # ------------------------------------------------ poses repères : (hanches y, z)
    cy, cz = cheville(b, 0, TAL)                                     # cheville par rapport au repère du pied, orteils crochetés
    yp = LG - EC[-1] - b.foot; yf = LG - EC[0] - b.foot; PL, HF, DF, NF = TAB[-1][0], TAB[0][0], dosl(LA), nuql(LA); ya = yp + cy; rP = allonge(P_(PL, TAB[-1][1], 8, -8))      # pieds en planche (yp) et en flexion (yf)
    yk = ya + math.sqrt(b.L2 ** 2 - (cz - zk) ** 2)                  # genou posé
    cuisse = lambda a: (yk + b.L1 * math.sin(rad(a)), zk + b.L1 * math.cos(rad(a)))      # hanches quand le genou est au sol, cuisse à a degrés de la verticale
    def ecart(a): h = cuisse(a); e, _ = epaule(tenu(h, 4, -8, .985)); return math.degrees(math.atan2(-e.y - h[0], e.z - h[1])) - a
    lo, hi = 10, 80
    for _ in range(14): m = (lo + hi) / 2; lo, hi = (m, hi) if ecart(m) > -9 else (lo, m)
    AG = lo                                                          # genoux posés, corps presque droit des genoux aux épaules
    # au sol et en cobra : la hauteur du bassin vient du contact du ventre et des cuisses
    za, PT = .044 * u, 74; tib = math.asin((za - zk) / b.L2); y_plat = yk - b.L2 * math.cos(tib); POLE = (0, -.12, -1)
    plat = lambda h: Ankle((xf, y_plat, za), pole=POLE, foot=PT)
    def pose_sol(pitch, dos, nuque, k):
        z = .11 * u
        for _ in range(4):
            a = math.degrees(math.acos((z - zk) / b.L1)); h = cuisse(a); P = P_(h, pitch, dos, nuque, k, l=plat(h), r=plat(h)); zz = b.solve([(P.but(rest=('ventre', 'cuisses')), 1)])[1]['pelvis'].z - b.solve([(P, 1)])[1]['pelvis'].z; z += zz
        return a, P
    PS = (89, -8, -6); AS, SOL = pose_sol(*PS, 1); COB = (88, -38, -18); AC, _p = pose_sol(*COB, 1); rC = allonge(P_(cuisse(AC), *COB, 1))
    A4 = 6; q4 = tenu(cuisse(A4), 2, -4, .975)                       # bassin reculé au-dessus des genoux
    # chien tête en bas : hanches hautes, bras et dos alignés, talons vers le sol
    TC, LJ = 22, b.leg * .990; dy, dz = cheville(b, yp, TC)
    def chien(j, s=0): return tenu((dy + LJ * math.cos(rad(j)), dz + LJ * math.sin(rad(j))), -4 - s, 8 + s, .993, t=125)
    def ouvre(P): e, _ = epaule(P); h = V((0, -P.hips[1], P.hips[2])); return math.degrees((e - W).angle(h - e))
    lo, hi = 25, 75
    for _ in range(14): m = (lo + hi) / 2; lo, hi = (m, hi) if ouvre(chien(m)) > 12 else (lo, m)
    CH = chien(lo); HC = CH.hips[1:]
    # ------------------------------------------------ debout : mains et flexion
    lo, hi = .3 * A, 1.4 * A
    def mains(k, x=None):
        """0 = paumes jointes au cœur, 1 = bras levés, mains écartées."""
        a = rad(128); d = V((-.12, math.sin(a), -math.cos(a))).lerp(V((0, .02, 1)), s5(k * 1.3)); y = lerp(.28 * u, .03 * u, k) + .08 * u * math.sin(math.pi * k); x = lerp(.024, xm * .80, s5((k - .25) / .75)); z = lerp(-.08 * u, ZH, k)
        e = V((.75, -.6, -.6)).lerp(V((1, .15, -.1)), k); return Hand((x, y, z), 'poitrine', dir=tuple(d), normal=(-1, -.12 * (1 - k), 0), elbow=tuple(e), curl=0)
    for _ in range(14):
        ZH = (lo + hi) / 2; m = mains(1); p = b.solve([(Pose(hips=(0, 0, 1), al=m, ar=m), 1)])[1]; ok = b.err['bras_l'] < 1e-5 and (p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']) > rad(10); lo, hi = (ZH, hi) if ok else (lo, ZH)
    ZH = lo; hd = b.hip_h(4) - .012
    def debout_(k, s=0):
        """k : 0 = mains au cœur, 1 = bras levés, poitrine ouverte."""
        h = (yf + .008, hd); p = pied(b, xf, yf, 0, 0, 5, h); m = mains(k); return Pose(hips=(0, *h), spine=(-2 - 7 * k - s, 0, 0), neck=(2 - 6 * k, 0, 0), l=p, r=p, al=m, ar=m)
    def plie(k):
        """k : 0 = debout bras levés, 1 = bout des doigts au sol. Jambes tendues, le bassin recule pour garder l'équilibre, le dos s'arrondit à la fin."""
        rk = courbe(k, (0, (.008,)), (.5, (-.105 * u,)), (1, (HF[0] - yf,)))[0]; ay, az = cheville(b, 0, 0); hz = min(lerp(hd, HF[1], k ** 2), az + math.sqrt((.9975 * b.leg) ** 2 - (rk - ay) ** 2)); h = (yf + rk, hz)
        p = pied(b, xf, yf, 0, 0, 5 * (1 - k), h); P = Pose(hips=(0, *h), pitch=TAB[0][1] * k, spine=(-9 * (1 - s5(k / .4)) + DF * s5((k - .15) / .85), 0, 0), neck=(-4 * (1 - k) + NF * k, 0, 0), l=p, r=p); v = s5((k - .25) / .75)
        for s in 'lr': setattr(P, 'a' + s, melange(b, P, s, mains(1), main(LA)[0], v))
        return P
    # ------------------------------------------------ déroulé
    NP, EXT = 8, .26; DE = EC[-1] - EC[0]
    def pas(q, n, premier):
        """Avancée (0 à 1) et levée d'un pied qui alterne avec l'autre : n appuis au total, demi-pas au début et à la fin."""
        q = max(0, min(1, q)) * n; s = 2 / (n - 1); y = z = 0
        for i in range(n):
            if (i % 2 == 0) != premier: continue
            v = min(1, max(0, q - i)); y += (s / 2 if i in (0, n - 1) else s) * s5(v); z += math.sin(math.pi * v) ** 1.5 if 0 < v < 1 else 0
        return y, z
    lisse = lambda x: (lambda x: x - .5 * math.sin(2 * math.pi * x) / (2 * math.pi))(min(1, max(0, x)))
    def marche(q, chien_=False):
        """Les pieds marchent, mains fixes. q : 0 = flexion avant, 1 = planche (ou chien tête en bas)."""
        g = lisse(q); l, hy, hz, pi = famille(EC[0] + DE * g); (dl, zl), (dr, zr) = (pas(q, NP, False), pas(q, NP, True)) if not chien_ else [(1 - y, z) for y, z in (pas(1 - q, NP, False), pas(1 - q, NP, True))]
        m = math.sin(math.pi * g); hz -= .010 * u * m; dos, nu, ta = dosl(l), nuql(l), talon(l)
        if chien_: w = s5((g - .30) / .62); hy, hz, dos, nu, ta, pi = (lerp(i, j, w) for i, j in ((hy, HC[0]), (hz, HC[1]), (dos, -4), (nu, 8), (ta, TC), (pi, CH.pitch)))
        h = (hy, hz)
        def jambe(d, z):                                             # le talon se lève autant qu'il faut pour que la jambe atteigne le sol
            y = lerp(yf, yp, d); lo, hi = ta, 100; f = lambda q: math.dist(cheville(b, y, q, .026 * u * z), h) - .998 * b.leg
            if f(lo) > 0:
                for _ in range(16): k = (lo + hi) / 2; lo, hi = (k, hi) if f(k) > 0 else (lo, k)
                lo = hi
            j = pied(b, xf, y, .026 * u * z, lo + (12 if chien_ else 8) * z, 5 * (1 - min(1, max(0, (l - LA) / 15))), h); j.knee = (j.knee[0] + EXT * math.sqrt(max(0, m)) * math.hypot(*j.knee[1:]), *j.knee[1:]); return j      # genou un peu vers l'extérieur : la cuisse passe à côté des côtes
        mn, (wy, wz) = main(l); P = tenu(h, dos, nu, lerp(allonge0(l), .993, w) if chien_ else allonge0(l), t=pi, l=jambe(dl, zl), r=jambe(dr, zr), w=(wy, wz)); P.al = P.ar = mn; P.roll = (zl - zr) * 1.2; return P
    R0 = [allonge(P_(q[0], q[1], dosl(l), nuql(l)), main(l)[1]) for l, q in zip(LL, TAB)]; allonge0 = lambda l: float(np.interp(l, LL, R0))
    def genoux(t):                                                   # planche -> genoux au sol
        k = s5((t - 6.05) / .85); g = cuisse(AG); h = tuple(lerp(i, j, k) for i, j in zip(PL, g)); p = pied(b, xf, yp, 0, TAL, 0, h); return tenu(h, lerp(8, 4, k), -8, lerp(rP, .985, k), l=p, r=p)
    PG = genoux(9)
    def tibia(h, lev, pt): a = rad(lev); return Ankle((xf, yk - b.L2 * math.cos(a), zk + b.L2 * math.sin(a)), pole=POLE, foot=pt)
    LV, PV = 34, 30; bas_t = math.degrees(tib)
    def descend(t):                                                  # poitrine et bassin au sol, pieds allongés
        k = s5((t - 7.30) / 1.15); h = cuisse(lerp(AG, AS, k)); e = s5((t - 7.30) / .75); p = tibia(h, lerp(LV, bas_t, e), lerp(PV, PT, e)); return P_(h, lerp(PG.pitch, PS[0], k), lerp(4, PS[1], k), lerp(-8, PS[2], k), s5(k * 1.6), p, p)
    def cobra(t):
        k = s5((t - 8.45) / 1.25); w = 1.0 * math.sin(2 * math.pi * (t - 9.7) / 1.3) * s5((t - 9.7) / .3) * s5((11.0 - t) / .3); h = cuisse(lerp(AS, AC, k)); return P_(h, lerp(PS[0], COB[0], k), lerp(PS[1], COB[1], k) - w, lerp(PS[2], COB[2], k) + .6 * w, 1, plat(h), plat(h))
    def remonte(t):                                                  # cobra -> bassin au-dessus des genoux
        k = s5((t - 11.0) / 1.15); h = cuisse(lerp(AC, A4, k)); e = s5((t - 11.45) / .70); p = tibia(h, lerp(bas_t, LV, e), lerp(PT, PV, e)); return tenu(h, lerp(COB[1], 2, k), lerp(COB[2], -4, k), lerp(rC, .975, s5(k * 1.15)), 1 - k, t=lerp(COB[0], q4.pitch, k), l=p, r=p)
    def vers_chien(t):
        k = s5((t - 12.60) / 1.25); w = 1.0 * math.sin(2 * math.pi * (t - 13.85) / 1.35) * s5((t - 13.85) / .3) * s5((15.2 - t) / .3); h = tuple(lerp(i, j, k) for i, j in zip(cuisse(A4), HC)); p = pied(b, xf, yp, 0, lerp(TAL, TC, s5((t - 12.75) / 1.10)), 0, h)
        return tenu(h, lerp(2, -4, k) - w, lerp(-4, 8, k) + w, lerp(.975, .993, k), t=lerp(q4.pitch, CH.pitch, k), l=p, r=p)
    A1 = .80                                                # décalages : petits pas alternés à l'aller comme au retour
    PH = [(0, .45, lambda t: debout_(0)), (.45, 1.95, lambda t: debout_(s5((t - .45) / 1.35))), (1.95, 3.85, lambda t: plie(s5((t - 1.95) / 1.80))), (3.85, 6.5, lambda t: marche((t - 3.85) / 2.60)), (5.70 + A1, 6.90 + A1, lambda t: genoux(t - A1)), None,
          (7.30 + A1, 8.45 + A1, lambda t: descend(t - A1)), (8.45 + A1, 11.0 + A1, lambda t: cobra(t - A1)), (11.0 + A1, 12.15 + A1, lambda t: remonte(t - A1)), None, (12.60 + A1, 15.2 + A1, lambda t: vers_chien(t - A1)),
          (16.0, 18.7, lambda t: marche(1 - (t - 16.0) / 2.65, True)), (18.7, 20.5, lambda t: plie(1 - s5((t - 18.75) / 1.75))), (20.5, 22.0, lambda t: debout_(1 - s5((t - 20.5) / 1.30)))]
    K_ = []
    for ph in PH:                                                    # images clés serrées : l'écart d'un pied entre deux clés reste sous 2 cm. Entre deux groupes (None) les orteils se déplient ou se crochètent.
        if ph is None: continue
        t0, t1, g = ph; n = round((t1 - t0) * (160 if t0 in (3.85, 16.0) else 30)); prem = not K_ or t0 > K_[-1].t + 1e-6
        K_ += [K(t0 + (t1 - t0) * i / n, g(t0 + (t1 - t0) * i / n), 'doux' if i == 0 else 'lin') for i in range(0 if prem else 1, n + 1)]
    return Clip(K_, view=78, elev=8, props=[Prop('tapis', at=(0, (yp + .10) / 2, 0), size=(.80, -yp + .62, .012))])
