"""World's greatest stretch : grande fente mains au sol, genou arrière posé, buste tourné et bras vers le plafond, retour, puis l'autre côté."""
from poses import *
import bisect

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def piste(t, *pts):
    """Courbe lisse passant par pts = (t, valeur ou triplet) : aucun dépassement, paliers immobiles."""
    if isinstance(pts[0][1], tuple): return tuple(piste(t, *[(p[0], p[1][i]) for p in pts]) for i in range(len(pts[0][1])))
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j):
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i) * h[i], pente(i + 1) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def pied(b, x, ay, az, heel, yaw, hanche, ouvre=0):
    """Pied dont la cheville est en (ay, az), genou plié dans l'axe du pied. hanche = (avant, haut) ; ouvre = genou vers l'extérieur."""
    y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[0], az - hanche[1]; n = math.hypot(dy, dz)
    return Plant(x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=((math.sin(rad(yaw)) + ouvre) * n, -dz, dy))

def clip(b):
    u, H, g = b.u, 7.4, np.array; MX, TAL = b.shw, 70; unit = lambda v: v / np.linalg.norm(v); REACH = b.arm * .985; wr = V((-MX, 0, b.wristz)); wl = g([MX, 0, b.wristz])
    solve = lambda P: b.solve([(P, 1)]); sol = lambda: Palm(MX, 0)
    # planche de départ : corps droit, épaules à l'aplomb des poignets
    a, ya = 18, -b.shh - b.leg
    def planche_(a, ya): z = cheville(b, 0, TAL)[1]; L = b.leg * .998; return Pose(hips=(0, ya + L * math.cos(rad(a)), z + L * math.sin(rad(a))), pitch=88 - a, spine=(3, 0, 0), al=sol(), ar=sol())
    for _ in range(12): e = solve(planche_(a, ya))[1]['upperarm_l']; a += math.degrees((REACH - (e.z - b.wristz)) / (b.shh + b.leg)); ya += e.y
    P0 = planche_(a, ya); YB = ya - cheville(b, 0, TAL)[0]; h0 = P0.hips[1:]                               # YB = pied arrière, il ne bouge pas de place
    ar = lambda heel: cheville(b, YB, heel)
    # fente : jambe arrière tendue ; puis genou arrière posé
    FX, FY = MX + .118 * u, .015 * u; c, z = ar(62); hz = h0[1] - .035 * u; h1 = (c + math.sqrt((b.leg * .996) ** 2 - (hz - z) ** 2), hz)
    c, z = ar(68); hz = h0[1] + .12 * u; hm = (c + math.sqrt((b.leg * .985) ** 2 - (hz - z) ** 2), hz)                # bassin plus haut quand le pied passe
    c, z = ar(66); kn = c + math.sqrt(b.L2 ** 2 - (b.kneez - z) ** 2); d = b.L1 * math.sin(rad(43)); h2 = (kn + d, b.kneez + math.sqrt(b.L1 ** 2 - d * d))
    def regle(fn, x, cible, h=.5, tours=8, pas=8):
        for _ in range(tours):
            a = fn(x); q = (fn(x + h) - a) / h; e = (cible - a) / q; x += max(-pas, min(pas, e))
            if abs(e) < 1e-3: break
        return x
    def bras(w, d, n, pole):
        d = unit(g(d, float)); n = g(n, float); n = unit(n - d * n.dot(d)); return Hand(tuple(g(w) + d * b.palm + n * .022), 'monde', dir=tuple(d), normal=tuple(n), elbow=tuple(pole), curl=0)
    OUV = .45
    def cote(t):
        """Pied gauche devant, buste tourné à gauche, bras gauche en l'air."""
        hy, hz = piste(t, (.2, h0), (.75, hm), (1.4, h1), (2.05, h2), (5.45, h2), (6.05, h1), (6.65, hm), (7.25, h0))
        k = doux((t - 2.0) / 1.55) - doux((t - 4.35) / 1.45); v = math.sin(4 * math.pi * t / H); f = piste(t, (.2, 0), (1.3, 1), (6.15, 1), (7.25, 0))
        tal = piste(t, (.3, TAL), (1.4, 62), (2.05, 66), (5.45, 66), (6.05, 62), (7.2, TAL)); h = (hy, hz); rond = math.sin(math.pi * f) ** 2
        P = Pose(hips=(.012 * u * f, hy, hz), spine=(3 + 18 * f + 10 * rond - 20 * k - v, 0, 54 * k), neck=(-7 * (1 - k) - 6 * f * (1 - k) + .7 * v, 0, 30 * k)); P.r = pied(b, b.hipw, *ar(tal), tal, 0, h)
        w = (t - .25) / 1.05 if t < 3.5 else 1 - (t - 6.15) / 1.05                                            # pied gauche : de la planche à l'extérieur de la main
        A = (*ar(TAL), TAL); F_ = (FY, b.ankle, 0); m = lambda q, z, tl: (lerp(A[0], F_[0], q), z * u, tl)
        q = piste(w, (0, A), (.24, m(.17, .205, 66)), (.56, m(.60, .165, 26)), (.80, m(.92, .130, 6)), (1, F_)); xx = piste(w, (0, b.hipw), (.2, b.hipw + .015 * u), (.55, FX - .02 * u), (1, FX)); P.l = pied(b, xx, *q, 6 * doux(w), h, OUV * math.sin(math.pi * max(0, min(1, w))) ** 2 + .30 * doux(w))
        # appui sur la main droite : le buste s'incline juste assez pour que le bras reste presque tendu
        cl = g([.5, -.85, 0]) * (1 - k) + g([.8, -.6, 0]) * k
        def corps(x):
            Q = P.but(pitch=x, ar=sol()); ch = solve(Q)[0]['spine_03']; e = ch.transposed() @ V((-cl[0], -cl[1], cl[2])); Q.ar = Palm(MX, 0, elbow=(-e.x, -e.y, e.z)); return Q
        def portee(x): p = solve(corps(x))[1]; return (p['upperarm_r'] - wr).length
        x = regle(portee, 68 - 14 * f - 4 * k, REACH + .004 * k * b.arm); P = corps(x); P.al = sol()
        if k > 0:
            cd = solve(P)[0]['spine_03'].transposed() @ V(piste(k, (0, (.5, .85, 0)), (.35, (.72, .68, .12)), (1, (.72, .68, 0))))        # le coude s'ouvre vers l'extérieur et l'arrière, dans le monde
            ep = lambda: (lambda e: g([e.x, -e.y, e.z]))(solve(P)[1]['upperarm_l'])
            for _ in range(3):
                s = ep(); o = wl - s                                                                        # du sol au plafond : la main passe devant la poitrine, coude plié, puis s'ouvre
                L = b.arm; e = g(piste(k, (0, tuple(o)), (.25, (-.02 * L, .50 * L, -.62 * L)), (.50, (.18 * L, .74 * L, .04 * L)), (.76, (.20 * L, .42 * L, .74 * L)), (1, (.02 * L, 0, .994 * L))))
                n = np.linalg.norm(e); e *= min(1, .996 * L / n); dd = piste(k, (0, (0, 1, 0)), (.22, (.1, .95, -.25)), (.5, (.35, .85, .35)), (.76, (.15, .35, .9)), (1, (0, 0, 1))); nn = piste(k, (0, (0, 0, -1)), (.22, (.15, -.2, -1)), (.5, (.9, -.1, -.6)), (.76, (1, .2, -.1)), (1, (1, .15, 0)))
                P.al = bras(s + e, dd, nn, (cd.x, -cd.y, cd.z))
        return P
    def f(b, w): t = w * 2 * H; return cote(t) if t < H else cote(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=52, elev=14, props=[Prop('tapis', at=(0, -.62 * u, 0), size=(1.05, 1.95 * u, .012))])
