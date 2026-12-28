"""Pigeon modifié : à quatre pattes, un genou avance derrière le poignet, l'autre jambe glisse en arrière, bassin de face et bas ;
le buste se plie sur les avant-bras, respiration lente, puis retour à quatre pattes et l'autre côté."""
from poses import *
import bisect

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

def newton(f, x, pas=1e-3, tours=12, borne=.08):
    """Trouve x tel que f(x) = 0 (autant d'équations que d'inconnues), à pas bornés."""
    x = np.array(x, float)
    for _ in range(tours):
        r = np.array(f(x)); J = np.array([(np.array(f(x + pas * e)) - r) / pas for e in np.eye(len(x))]).T
        x = x + np.clip(np.linalg.lstsq(J, -r, rcond=None)[0], -borne, borne)
        if np.abs(r).max() < 2e-4: break
    return x

def table(b, avance=0):
    """Quatre pattes, bras presque tendus, hanches à l'aplomb des genoux, dos droit ; mains posées avance mètres devant les épaules."""
    q = quatre_pattes(b, genoux=b.hipw).but(al=Palm(b.shw, avance), ar=Palm(b.shw, avance)); w = V((b.shw, -avance, b.wristz))
    for _ in range(12):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def coudes(b, P, m):
    """Pôle des coudes donné dans le monde (dehors, avant, haut), converti dans le repère de la poitrine."""
    ch = b.solve([(P, 1)])[0]['spine_03'].transposed()
    for s, a in (('l', P.al), ('r', P.ar)): g = 1 if s == 'l' else -1; v = ch @ V((g * m[0], -m[1], m[2])); a.elbow = (g * v.x, -v.y, v.z)
    return P

def clip(b):
    u = b.u; q = table(b); y0, L1, L2 = q.hips[1], b.L1, b.L2; zone = lambda *g: np.isin(b.domb, [b.gi[x] for x in g]); appui = zone('pelvis', 'thigh_tw_l', 'thigh_tw_r', 'thigh_r') & (b.v[:, 2] > b.h['calf_r'].z + .30 * b.L1)
    # position basse : hanche gauche pliée, genou gauche au sol juste derrière le poignet, tibia en travers ; jambe droite allongée derrière
    OUV, FER = 24, 60; yk = -.07 * u                                              # OUV = cuisse ouverte vers l'extérieur, FER = angle entre cuisse et tibia
    def basse(z):
        h = math.sqrt(L1 ** 2 - (z - b.kneez - .006) ** 2); g = (b.hipw + h * math.sin(rad(OUV)), yk, b.kneez + .006); y = yk - h * math.cos(rad(OUV)); a = rad(270 - OUV - FER)
        l = math.sqrt(L2 ** 2 - .008 ** 2); return y, g, (g[0] + l * math.cos(a), g[1] + l * math.sin(a), .063 * u), math.degrees(math.acos((z - b.kneez) / L1))
    def jambe(P, g, a, pied):
        """Jambe gauche dont le genou va vers g et la cheville vers a (monde), longueurs respectées."""
        H = b.solve([(P.but(l=Ankle(a)), 1)])[1]['thigh_l']; T = lambda v: V((v[0], -v[1], v[2])); k = H + (T(g) - H).normalized() * L1; c = k + (T(a) - k).normalized() * L2; m = k - (H + c) / 2
        P.l = Ankle((c.x, -c.y, c.z), pole=(m.x, -m.y, m.z), foot=pied); return P
    s0 = math.degrees(math.asin((b.kneez - .05) / L2)); yt = y0 - math.sqrt(L2 ** 2 - (b.kneez - .05) ** 2)
    zf = .15 * u
    for _ in range(8):                                                            # le bassin descend jusqu'à ce que la fesse et la cuisse arrière touchent le tapis
        yf, G, C, TH = basse(zf); P = jambe(Pose(hips=(0, yf, zf), pitch=40, spine=(-14, 0, 0), r=Kneel(b.hipw, yf - L1 * math.sin(rad(TH)))), G, C, 46); zf -= float(b.skin(*b.solve([(P, 1)]), appui)[:, 2].min()) + .0125
    yf, G, C, TH = basse(zf); T0, TB = .3, 2.45
    def bas(t, pitch, dos, nuque, yl, yr, zl=0, zr=0, k=0):
        """Bas du corps à l'instant t de l'entrée (T0 = quatre pattes, TB = pigeon), buste et mains donnés."""
        th = piste(t, [(T0 + .1, 0), (1.05, 21), (1.6, 46), (TB, TH)]); z = b.kneez + L1 * math.cos(rad(th)); y = piste(t, [(T0 + .1, y0), (TB, yf)])
        g = piste(t, [(T0, (b.hipw, y0, b.kneez)), (.85, (.15 * u, y0 + .24 * u, .20 * u)), (1.5, (.21 * u, y0 + .36 * u, .13 * u)), (TB, G)])
        a = piste(t, [(T0, (b.hipw, yt, .05)), (.85, (.05 * u, y0 - .20 * u, .20 * u)), (1.45, (-.05 * u, y0 + .08 * u, .15 * u)), (TB, C)])
        P = Pose(hips=(0, y, z), pitch=pitch, spine=(dos, 0, 0), neck=(nuque, 0, 0), r=Kneel(b.hipw, y - L1 * math.sin(rad(th))), al=Palm(b.shw, yl, zl), ar=Palm(b.shw, yr, zr))
        return coudes(b, jambe(P, g, a, piste(t, [(T0, 78 + s0), (.9, 44), (TB, 46)])), tuple(lerp(i, j, k) for i, j in zip((.5, -.8, -.1), (.30, -.25, -1))))
    ep = lambda P, y=0: (b.solve([(P, 1)])[1]['upperarm_l'] - V((b.shw, -y, b.wristz))).length
    TS = np.linspace(T0, TB, 45); ps = []; p = q.pitch                             # bras presque tendus pendant toute l'entrée : l'inclinaison du buste en découle
    dos = lambda t: piste(t, [(T0, 0), (TB, -14)]); nuq = lambda t: piste(t, [(T0, -6), (TB, -16)])
    for t in TS: p = float(newton(lambda x: (ep(bas(t, x[0] * 100, dos(t), nuq(t), 0, 0)) - .985 * b.arm,), (p / 100,), tours=6)[0] * 100); ps.append(p)
    pit = lambda t: float(np.interp(t, TS, ps))
    DP, NP = 26, 14                                                               # pli : coudes posés juste devant le tibia, nuque relâchée
    def pli(x): R, p = b.solve([(bas(TB, x[0] * 100, DP, NP, x[1], x[1], k=1), 1)]); return -p['lowerarm_l'].y - .045 * u, p['lowerarm_l'].z - b.elbowz - .004
    PF, Y = newton(pli, (.62, .24 * u), tours=20); PF *= 100
    F0, F1, R0, R1, RT, H = 2.55, 3.80, 5.45, 6.35, 7.3, 7.5                      # pli F0-F1, tenue F1-R0, buste relevé R1, quatre pattes RT
    def pas(t, a, c, y1, y2): k = min(1, max(0, (t - a) / (c - a))); return lerp(y1, y2, k ** 3 * (k * (k * 6 - 15) + 10)), .03 * math.sin(math.pi * k) ** 2
    def cote(t):
        t1 = t if t < TB else TB if t < R1 - .05 else TB - (t - R1 + .05) * (TB - T0) / (RT - R1 + .05); k = piste(t, [(F0, 0), (F1, 1), (R0, 1), (R1, 0)])
        (yl, zl), (yr, zr) = (pas(t, 2.80, 3.38, 0, Y), pas(t, 3.14, 3.70, 0, Y)) if t < 4.5 else (pas(t, 5.80, 6.28, Y, 0), pas(t, R0, 5.92, Y, 0))
        r = math.sin(2 * math.pi * (t - F1) / 1.7) * piste(t, [(F1, 0), (F1 + .3, 1), (R0 - .3, 1), (R0, 0)])
        return bas(t1, lerp(pit(t1), PF, k) - .8 * r, lerp(dos(t1), DP, k) + 1.8 * r, lerp(nuq(t1), NP, k) - 1.0 * r, yl, yr, zl, zr, k)
    n = 210; un = [K(T0, cote(T0))] + [K(T0 + (RT - T0) * i / n, cote(T0 + (RT - T0) * i / n), 'lin') for i in range(1, n + 1)] + [K(H, q)]
    c = Clip([K(0, q)] + un + [K(k.t + H, k.pose.mirror(), k.ease) for k in un], view=62, elev=13, props=[Prop('tapis', at=(0, y0 - .02, 0), size=(.80, 1.95 * u, .012))]); c.info = dict(fg=float(b.skin(*b.solve([(P, 1)]), zone('pelvis', 'thigh_tw_l'))[:, 2].min()), zf=zf, TH=TH, PF=PF, Y=Y, pu=ps[-1], G=G, C=C, yf=yf); return c
