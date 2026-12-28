"""Turkish get-up sans charge : allongé, coude, main, bassin, genou, debout, puis le chemin inverse, un bras vertical du début à la fin ; les deux côtés."""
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

def T3_(v): return (v[0], -v[1], v[2]) if isinstance(v, Vector) else V((v[0], -v[1], v[2]))      # Blender <-> (gauche, avant, haut)
def repere(haut, gauche):
    """Orientation du bassin d'après la direction de la tête et celle du côté gauche."""
    h = T3_(haut).normalized(); g = T3_(gauche); g = (g - h * g.dot(h)).normalized(); return Matrix((g, h.cross(g), h)).transposed()
def ajuste(f, n, tours=16):
    """Moindres carrés amortis : trouve les n réglages qui satisfont au mieux les contraintes f."""
    x = np.zeros(n); r = np.array(f(x)); lam = 1e-3
    for _ in range(tours):
        J = np.array([(np.array(f(x + .02 * e)) - r) / .02 for e in np.eye(n)]).T; dx = np.linalg.solve(J.T @ J + lam * np.eye(n), -J.T @ r); q = np.array(f(x + dx))
        if q @ q < r @ r: fini = r @ r - q @ q < 1e-7; x, r, lam = x + dx, q, lam * .3
        else: fini = lam > 1e3; lam *= 8
        if fini: break
    return x
s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
mou = lambda x, c: c * math.tanh(x / c)

def leve(b):
    """Le relevé côté gauche en appui, bras droit vertical. Renvoie pose(t) de l'allongé (0) au debout (FIN), et le passage d'un côté à l'autre."""
    u = b.u; yf = .52 * b.leg; xr, xl = .15 * u, .12 * u; semelle = {s: np.isin(b.domb, [b.gi['foot_' + s], b.gi['ball_' + s]]) for s in 'lr'}; zone = np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'thigh_tw_l', 'thigh_tw_r', 'thigh_l', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r')])
    J0 = (b.hipw + .17 * u, .97 * b.leg, .058); g45 = lambda: Plant(xr, yf, yaw=6, knee=(.05, .5, 1))
    def corps(c, **k):
        k = dict(dict(l=Ankle(J0, pole=(.05, 0, 1)), r=g45()), **k); h, M, sp = c; e = M.to_euler('YXZ'); return Pose(hips=tuple(h), pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=math.degrees(e.z), spine=tuple(sp), **k)
    def res(P): return b.solve([(P, 1)])
    bas = lambda R, p: float(b.skin(R, p, zone)[:, 2].min())
    # --- allongé
    M0 = repere((0, -1, 0), (1, 0, 0)); c0 = [(0, 0, .11), M0, (0, 0, 0)]
    for _ in range(3): c0[0] = (0, 0, c0[0][2] - bas(*res(corps(c0))))
    da = (math.sin(rad(38)), math.cos(rad(38))); AV = None
    for _ in range(4):                                       # coude et poignet gauches, fixes au sol
        S0 = T3_(res(corps(c0, al=AV))[1]['upperarm_l']); r = math.sqrt(b.A1 ** 2 - (S0[2] - b.elbowz) ** 2); E = (S0[0] + r * math.sin(rad(50)), S0[1] + r * math.cos(rad(50))); AV = Forearm(*E, dir=da, curl=0)
    W = (E[0] + b.A2 * da[0], E[1] + b.A2 * da[1])
    PM = lambda el=(.6, -.6, -.5): Palm(*W, dir=(*da, 0), elbow=el)
    # --- genou gauche au sol, pied droit devant : tibia droit vertical
    hz5 = b.kneez + b.L1 * .998; hy5 = yf - math.sqrt(b.L1 ** 2 - (b.ankle + b.L2 - hz5) ** 2) + .012; KG = (b.hipw * 1.05, hy5 - .025); GEN = Kneel(*KG, toes='crochet')
    c5 = [(0, hy5, hz5), repere((0, .03, 1), (1, 0, 0)), (0, 0, 0)]
    # --- poses d'étape calculées : épaule gauche au-dessus de l'appui, fesses au sol ou genou au sol
    def etape(h, haut, gauche, sp, al, contr):
        M = repere(haut, gauche)
        def c(x): q = x[3:6] * 10; an = math.sqrt(q @ q); return [tuple(np.array(h) + x[:3] * .05), Matrix.Rotation(rad(an), 3, V(q / an)) @ M if an > 1e-9 else M, tuple(np.array(sp) + x[6:9] * 10)]
        def f(x): R, p = res(corps(c(x), al=al, l=Ankle(J0, pole=(.05, 0, 1)))); return [*contr(R, p), *(x * np.array([.35, .35, .35, .22, .22, .22, .10, .10, .10]))]
        return c(ajuste(f, 9))
    ep = lambda p: T3_(p['upperarm_l']); han = lambda p: T3_(p['thigh_l']); D = math.dist
    axe = lambda R, haut, gauche, w=1.2: [w * v for v in (*(R['spine_03'] @ V((0, 0, 1)) - T3_(haut).normalized()), *(R['spine_03'] @ V((1, 0, 0)) - T3_(gauche).normalized()))]
    pw = (*W, b.wristz)
    c1 = etape((.01, -.01, .10), (.30, -.66, .69), (.94, 0, -.34), (12, 6, 14), AV, lambda R, p: [40 * (D(ep(p), (*E, b.elbowz)) - b.A1), 12 * (ep(p)[0] - E[0] + .03), 12 * (ep(p)[1] - E[1] - .02), 30 * bas(R, p), *axe(R, (.42, -.55, .72), (.80, .10, -.60))])
    c2 = etape((.01, .0, .10), (.16, -.44, .88), (.97, 0, -.22), (8, 6, 10), PM(), lambda R, p: [40 * (D(ep(p), pw) - .965 * b.arm), 30 * bas(R, p), *axe(R, (.26, -.42, .87), (.93, .10, -.36))])
    c3 = etape((.02, .06, .30 * u), (.36, -.42, .83), (.92, 0, -.38), (0, 8, 10), PM(), lambda R, p: [40 * (D(ep(p), pw) - .98 * b.arm), 40 * (D(han(p), J0) - .99 * b.leg), *axe(R, (.55, -.32, .77), (.82, .10, -.56))])
    c4 = etape((-.03, hy5 - .10, hz5 - .035), (.42, .06, .90), (.90, .05, -.42), (4, 20, 6), PM(), lambda R, p: [40 * (D(ep(p), pw) - .98 * b.arm), 40 * (D(han(p), (*KG, b.kneez)) - b.L1), *axe(R, (.72, .04, .69), (.69, .05, -.72))])
    T = [.20, 1.10, 1.95, 2.60, 3.75, 4.65, 5.85]; T0, T1, T2, T3, T4, T5, T6 = T; ET = [c0, c1, c2, c3, c4, c5]
    # cheville gauche pendant le balayage, puis orteils accrochés pendant l'appui sur le genou
    b.solve([(corps(c5, l=GEN), 1)]); g = b._leg_goal(GEN, 'l', None, None, None, None); a4 = T3_(g['a']); bo = T3_(g['a'] + g['foot'] @ (b.h['ball_l'] - b.h['foot_l'])); yb = bo[1]
    hd = b.hip_h(4) - .012; xm = (xl - xr) / 2
    def garde(P, s, A):
        """Relève la cheville juste assez pour que la chaussure ne traverse pas le sol."""
        R, p = res(P.but(**{s: A})); A.pos = (*A.pos[:2], A.pos[2] + max(0, .004 - float(b.skin(R, p, semelle[s])[:, 2].min()))); return A
    def jambe_libre(P, v):
        """Jambe gauche qui passe de devant à derrière sous le bassin, un peu à l'écart, genou vers l'avant puis vers le sol."""
        y = piste(v, [(0, J0[1]), (.50, .10 + hy5), (1, a4[1])]); z = piste(v, [(0, J0[2]), (.25, .13 * u), (.55, .14 * u), (.82, .17 * u), (1, a4[2])]); x = piste(v, [(0, J0[0]), (.5, b.hipw + .17 * u), (1, a4[0])])
        hj = res(P)[1]['thigh_l']; a = T3_((x, y, z)); d = a - hj; a = hj + d * min(1, .996 * b.leg / d.length); x, y, z = T3_(a); po = (.05 + .10 * math.sin(math.pi * v) ** 2 * u, hj.z - z, y + hj.y); kn = b._ik(hj, a, b.L1, b.L2, T3_(po))[0] - a
        return garde(P, 'l', Ankle((x, y, z), pole=po, foot=piste(v, [(0, -80), (.28, -22), (.55, 32), (.80, 57), (1, 66)]) - math.degrees(math.atan2(-kn.y, kn.z))))
    def monte(v):
        """Du genou au sol au debout : le poids passe sur le pied droit, la pointe gauche pousse, puis le pied gauche rejoint le droit."""
        hy = piste(v, [(0, hy5), (.48, yf - .10 * u), (1, yf + .008)]); hz = piste(v, [(0, hz5), (.50, lerp(hz5, hd, .60)), (1, hd)]); x = piste(v, [(0, 0), (.5, -.095 * u), (1, xm)]); pi = piste(v, [(0, 2), (.32, 17), (.75, 5), (1, 0)])
        q = min(1, max(0, (v - .30) / .52)); w = s5(q); hl = piste(v, [(0, 70), (.14, 78), (.32, 78), (.55, 40), (.82, 0), (1, 0)]); ball = lerp(yb, yf + b.foot, w); ay, az = cheville(b, ball - b.foot, hl, .075 * u * math.sin(math.pi * q) ** 1.2)
        return [(x, hy, hz), Rx(pi), (0, 0, 0)], pied(b, lerp(KG[0], xl, w), ay, az, hl, lerp(0, 6, w), (hy, hz))
    instant = [0]
    def libre(P): return Arm(8, 16, 0, 14, curl=.15)
    def haut_(P):
        """Bras droit vertical, poing vers le plafond : le seul repère est la verticale, quelle que soit la position du corps."""
        P.ar = Hand((b.shw, P.hips[1], 3), 'monde')
        for _ in range(3):
            R, p = res(P); w = T3_(p['upperarm_r']); a = rad(piste(instant[0], [(0, 60), (T4, 15)])); q = R['spine_03'].transposed() @ T3_((-math.cos(a), math.sin(a), 0))
            P.ar = Hand((-w[0] - .022, w[1], w[2] + b.arm * .997 + b.palm), 'monde', dir=(0, 0, 1), normal=(-1, 0, 0), elbow=(-q.x, -q.y, q.z), curl=.95)
        return P.ar, R, p
    def regard(P, R, p, g):
        """Le regard suit la main levée (g = 1), puis revient devant (g = 0)."""
        if g <= 0: return (0, 0, 0)
        d = R['spine_03'].transposed() @ (p['hand_r'] - p['head']).normalized(); return (g * mou(-math.degrees(math.asin(d.z)) * .8, 32), 0, g * mou(math.degrees(math.atan2(d.x, max(.15, -d.y))), 58))
    def pose(t):
        instant[0] = t; i = max([j for j in range(6) if t >= T[j]] or [0]); gz = 1
        if t >= T5: c, l = monte(min(1, (t - T5) / (T6 - T5))); gz = 0
        else:
            a, d = (ET[i], ET[i + 1]) if t >= T0 else (c0, c0); av = (t - T[i]) / (T[i + 1] - T[i]); w = s5(av * (1.35 if i == 3 else 1)) if t >= T0 else 0      # le bassin finit de monter avant que la jambe passe dessous
            M = a[1].to_quaternion().slerp(d[1].to_quaternion(), w).to_matrix(); c = [tuple(lerp(x, y, w) for x, y in zip(a[0], d[0])), M, tuple(lerp(x, y, w) for x, y in zip(a[2], d[2]))]
            if i == 4 and t >= T0: gz = 1 - w
        if t < T2 + 1e-9:                                    # au sol : fesses et dos posés ; tant que le coude porte, l'épaule reste à une longueur de bras de lui
            for _ in range(8):
                P = corps(c, al=AV if t < T1 else PM(), l=Ankle(J0, pole=(.05, 0, 1))); R, p = res(P); h = list(c[0]); h[2] -= bas(R, p)
                if T0 < t < T1: e = p['upperarm_l']; q = e - V((E[0], -E[1], b.elbowz)); q.z += h[2] - c[0][2]; pl = math.hypot(q.x, q.y); m = math.sqrt(max(0, b.A1 ** 2 - q.z ** 2)) / max(pl, 1e-4) - 1; h[0] += q.x * m; h[1] -= q.y * m
                c[0] = tuple(h)
        if t < T3: l = jambe_libre(corps(c), 0)
        elif t < T4 - .10: l = jambe_libre(corps(c), s5((t - T3) / (T4 - T3) * 1.06 - .06))
        elif t < T5: l = GEN
        P = corps(c, l=l, r=None); P.r = Plant(xr, yf, yaw=6, knee=tuple(lerp(x, y, s5((t - T3) / (T4 - T3))) for x, y in zip((.05, .5, 1), (.10, 1, .25))))
        if t < T1: P.al = AV
        elif t < T4 + .05:
            R, p = res(P.but(al=PM())); w = s5((t - T1) / (T2 - T1)); m = (p['upperarm_l'] + V((W[0], -W[1], b.wristz))) / 2; q = V((E[0], -E[1], b.elbowz)) - m; q = q.normalized().lerp(T3_((.55, -.80, 0)), w); q = R['spine_03'].transposed() @ q; P.al = PM((q.x, -q.y, q.z))
        else:
            R, p = res(P); q = R['spine_03'].transposed() @ T3_((.55, -.80, 0)); P.al = melange(b, P, 'l', PM((q.x, -q.y, q.z)), libre(P), s5((t - T4 - .05) / (T5 - T4 - .05)))
        P.ar, R, p = haut_(P); nk = regard(P, R, p, gz); P.neck = (nk[0] + 6 * max(0, 1 - t / T1), nk[1], nk[2]); return P
    def change(v):
        """Allongé : le bras droit descend au sol pendant que le gauche monte, une jambe s'allonge pendant que l'autre se plie."""
        w = s5(v); A = pose(0); B = A.mirror(); P = corps([A.hips, M0, (0, 0, 0)]); P.l, P.r = A.l, A.r
        def j(k, s):                                         # k = 0 jambe allongée, 1 pied à plat
            x, y, z = lerp(J0[0], xr, k), lerp(J0[1], yf, k), lerp(J0[2], b.ankle, k); h = han(res(P)[1]); a = (x, y, z); kn, _, _, _ = b._ik(V((b.hipw, -h[1], h[2])), T3_(a), b.L1, b.L2, V((0, 0, 1))); up = kn - T3_(a); plat = math.degrees(math.atan2(up.y, up.z)); return Ankle(a, pole=(.05, .5, 1), foot=lerp(12, plat, k))
        P.l, P.r = (A.l, A.r) if w <= 0 else (B.l, B.r) if w >= 1 else (garde(P, 'l', j(w, 'l')), garde(P, 'r', j(1 - w, 'r')))
        P.al, P.ar = melange(b, P, 'l', A.al, B.al, s5(v / .7)), melange(b, P, 'r', A.ar, B.ar, s5((v - .3) / .7 + 1e-9)); P.neck = tuple(lerp(x, y, w) for x, y in zip(A.neck, B.neck)); return P
    pose.etapes = T; return pose, change, T6

def clip(b):
    f, change, H = leve(b); PAUSE, CH, DES = .5, 1.1, 1.0; n = lambda d: max(2, round(d * 20))
    T4 = f.etapes[4]; ts = sorted({round(H * i / n(H), 4) for i in range(n(H) + 1)} | {T4, T4 - .2}); ts = [t for t in ts if not T4 - .199 < t < T4 - .001]; un = [(t, f(t)) for t in ts]; L = un + [(2 * H + PAUSE - t, copy.deepcopy(p)) for t, p in reversed(un)]; t0 = L[-1][0]
    L += [(t0 + CH * i / n(CH), change(i / n(CH))) for i in range(1, n(CH) + 1)]; D = L[-1][0]
    L += [(t + D, p.mirror()) for t, p in L[1:]]; ks = []
    for i, (t, p) in enumerate(L):                           # un tour de plus une clé sur deux : le moteur prend la rotation la plus courte
        if i % 2: p.pitch += 360; p.yaw += 1e-4
        ks.append(K(t, p, 'lin'))
    return Clip(ks, view=38, elev=14, props=[Prop('tapis', at=(0, 0, 0), size=(1.05, 2.1 * b.u, .012))])
