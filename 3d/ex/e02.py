from poses import *
# Intervalles de sprint 20:40 : sprint, puis récupération en trot et marche deux fois plus longue.
# Foulée sur place, façon tapis roulant. Allure : 0 = marche rapide, 1 = course contrôlée, 2 = sprint.
# Longueurs en longueurs de jambe, angles en degrés, durées d'appui en part de cycle.
ALLURES = dict(
    T=(1.02, .74, .55), appui=(.60, .38, .27), avant=(.33, .24, .22), arriere=(-.50, -.50, -.54),              # cycle, appui, pied à la pose, pied à la poussée
    haut=(.972, .953, .958), osc=(.011, -.030, -.026), pic=(.30, .19, .14),                                   # hauteur moyenne du bassin, oscillation, phase
    buste=(3, 8, 15), lacet=(5, 6, 8), epaules=(6, 8, 9), roulis=(2.5, 3, 2.5), lateral=(.018, .012, .006), voie=(.085, .068, .066),
    bmoy=(0, -4, -2), bamp=(24, 34, 54), coude=(24, 92, 92), cvar=(10, 4, 14), babd=(8, 13, 12), btour=(0, -16, -14), poing=(.2, .7, .45))
APPUI = (((0, -16), (.16, 0), (.58, 0), (.72, 4), (.83, 13), (1, 52)), ((0, -5), (.16, 0), (.58, 0), (.72, 5), (.83, 14), (1, 48)), ((0, 7), (.16, 4), (.58, 6), (.72, 14), (.83, 22), (1, 50)))   # bascule du pied (talon levé +)
VOL = (((.18, -.32, .275), (.50, .01, .185), (.80, .32, .162)), ((.24, -.43, .355), (.50, -.12, .395), (.78, .25, .235)), ((.22, -.44, .500), (.47, -.06, .570), (.74, .37, .430)))   # cheville en l'air : (part du vol, avant, haut)
FLEX = (((.20, 2), (.50, -5), (.80, -4)), ((.25, 14), (.50, 2), (.78, -8)), ((.22, 14), (.47, -4), (.74, -10)))                                                      # pointe du pied par rapport au tibia

def mix(v, w):
    i = min(int(w), 1); a, c = np.array(v[i], float), np.array(v[i + 1], float); r = a + (c - a) * (w - i); return r if r.ndim else float(r)
def spline(x, y, m0, m1):
    """Courbe cubique lisse passant par les points, pentes imposées aux deux bouts."""
    x, y = np.array(x, float), np.array(y, float); n = len(x); h = np.diff(x); A = np.eye(n); r = np.zeros(n); r[0], r[-1] = m0, m1
    for i in range(1, n - 1): A[i, i - 1:i + 2] = 1 / h[i - 1], 2 / h[i - 1] + 2 / h[i], 1 / h[i]; r[i] = 3 * ((y[i] - y[i - 1]) / h[i - 1] ** 2 + (y[i + 1] - y[i]) / h[i] ** 2)
    m = np.linalg.solve(A, r)
    def f(t):
        i = min(max(int(np.searchsorted(x, t, 'right')) - 1, 0), n - 2); H = h[i]; s = (t - x[i]) / H
        return (1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * H * m[i] + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * H * m[i + 1]
    return f

def foulee(b, pas):
    """pas = allure de chaque pas (gauche, droite, gauche...), en nombre pair ; renvoie les images clés et la durée."""
    N = len(pas); J = b.leg; dz = b.ankle - b.ballz; AL = {k: v for k, v in ALLURES.items()}
    al = lambda k: pas[k % N]
    def allure(f):                                                 # allure du corps, continue, à la phase f (en cycles)
        k = math.floor(2 * f); s = 2 * f - k; s = s * s * (3 - 2 * s); return lerp(al(k), al(k + 1), s)
    def par(n, w): return mix(AL[n], w)
    def cheville(ref, H, rigide):
        """Position de la cheville pour un pied posé en ref et basculé de H degrés (talon posé si H < 0, avant du pied posé si H > 0)."""
        c, s = math.cos(rad(H)), math.sin(rad(H)); q = .055 * b.u
        if H < 0: return ref - q + q * c + b.ankle * s, -q * s + b.ankle * c
        return ref + b.foot * (1 - c) + dz * s, b.ballz + b.foot * s + dz * c + (b.toe * .85 * s if rigide else 0)
    def corps(f):
        w = allure(f); P = lambda n: par(n, w); a = 2 * math.pi; av = math.cos(a * (f + .04)); y = P('lacet') * av; e = P('epaules') * av; ro = P('roulis') * math.cos(a * (f - .2)); bu = P('buste')
        hz = b.stand * (P('haut') + P('osc') * math.cos(2 * a * (f - P('pic')))); bras = {}
        for s, g in (('l', -av), ('r', av)): bras[s] = Arm(P('bmoy') + P('bamp') * g, P('babd'), P('btour') * (.5 + .5 * g), P('coude') + P('cvar') * g, pron=0, curl=P('poing'))
        return Pose(hips=(P('lateral') * b.u * math.cos(a * (f - .22)), 0, hz), pitch=bu, roll=-ro, yaw=-y, spine=(.12 * bu, ro * 1.1, y + e), neck=(-.95 * bu, -ro * .1, -e), al=bras['l'], ar=bras['r'])
    def tibia(p, s, y, z, x):                                       # inclinaison du tibia vers l'avant, jambe résolue comme le moteur
        sg = 1 if s == 'l' else -1; pel = Rz(p.yaw) @ Rx(p.pitch) @ Ry(p.roll); hj = V((p.hips[0], -p.hips[1], p.hips[2])) + pel @ (b.h[f'thigh_{s}'] - b.hip0); a = V((sg * x, -y, z))
        k = b._ik(hj, a, b.L1, b.L2, V((.06 * sg, -1, .2)))[0]; return math.degrees(math.atan2(-(k.y - a.y), k.z - a.z))
    def jambe(f, s):
        """Jambe s à la phase f : Ankle, ou Plant à l'instant exact où les orteils quittent le sol."""
        o = 0 if s == 'l' else 1; k = 2 * math.floor(f - o / 2 + 1e-9) + o; p = f - k / 2; w, w2 = al(k), al(k + 2); d = par('appui', w); x = par('voie', w) * b.u; y0, y1 = par('avant', w) * J, par('arriere', w) * J; c = corps(f)
        tab = mix([[v for _, v in t] for t in APPUI], w); tt = [u for u, _ in APPUI[0]]
        if p <= d + 1e-9:
            u = p / d; H = float(np.interp(u, tt, tab)); ref = lerp(y0, y1, u)
            if abs(p - d) < 1e-6: return Plant(x, ref, 0, yaw=0, heel=H, knee=(.06, 1, .2))
            y, z = cheville(ref, H, True); return Ankle((x, y, z), pole=(.06, 1, .2), foot=H - tibia(c, s, y, z, x))
        d2 = par('appui', w2); u = (p - d) / (1 - d); ya, za = cheville(y1, tab[-1], False); H1 = float(mix([[v for _, v in t] for t in APPUI], w2)[0]); yb, zb = cheville(par('avant', w2) * J, H1, True); x2 = par('voie', w2) * b.u
        wm = lerp(w, w2, .5); q = mix(VOL, wm); v0, v1 = (y1 - y0) / d * (1 - d), (par('arriere', w2) - par('avant', w2)) * J / d2 * (1 - d)
        y = spline([0, *q[:, 0], 1], [ya, *(q[:, 1] * J), yb], .45 * v0, .45 * v1)(u); z = spline([0, *q[:, 0], 1], [za, *(q[:, 2] * J), zb], .9 * J * (1 - d), -.42 * J * (1 - d))(u); xx = lerp(x, x2, u)
        ca = corps(k / 2 + d); cb = corps(k / 2 + 1); P0 = tab[-1] - tibia(ca, s, ya, za, x); P1 = H1 - tibia(cb, s, yb, zb, x2); fl = mix(FLEX, wm)
        return Ankle((xx, y, z), pole=(.06, 1, .2), foot=spline([0, *fl[:, 0], 1], [P0, *fl[:, 1], P1], 0, 0)(u))
    # instants des images clés : pose et poussée de chaque pied, puis un remplissage régulier hors des poussées
    F = N / 2; off = sorted({round((k / 2 + par('appui', al(k))) % F, 6) for k in range(N)}); av, ap = (lambda w: .062 / par('T', w)), (lambda w: (.100 + .006 * w) / par('T', w))
    phases = set(off)
    for i, o in enumerate(off):
        w = allure(o); o2 = off[(i + 1) % len(off)] + (F if i == len(off) - 1 else 0); a, z = o + ap(w), o2 - av(allure(o2)); n = max(1, round((z - a) / .055)); L = [a + (z - a) * j / n for j in range(n + 1)]
        for t in (math.ceil(2 * a - 1e-6) / 2,):                    # la pose du pied tombe exactement sur une image clé
            if a - .02 <= t <= z + .02: L[min(range(len(L)), key=lambda j: abs(L[j] - t))] = t
        phases |= {round(q % F, 6) for q in L}
    ph = sorted(phases | {0.0}); ph = [q for i, q in enumerate(ph) if q == 0 or q in off or q - ph[i - 1] > .012]
    fin = np.linspace(0, F, 2001); duree = np.concatenate(([0], np.cumsum([par('T', allure((x + y) / 2)) * (y - x) for x, y in zip(fin, fin[1:])]))); temps = lambda q: float(np.interp(q, fin, duree))
    def pose(q): p = corps(q); p.l, p.r = jambe(q, 'l'), jambe(q, 'r'); return p
    cles = [K(0, pose(0))]
    for a, c in zip(ph, ph[1:] + [F]): cles.append(K(temps(c), pose(c % F), 'lin', arc=corps((a + c) / 2).hips[2] - (corps(a).hips[2] + corps(c).hips[2]) / 2))
    return cles

def clip(b):
    return Clip(foulee(b, [0, 0, 0, 0, 0, .5, 1, 1.5, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1.5, 1, .5, 0, 0]), view=70)
