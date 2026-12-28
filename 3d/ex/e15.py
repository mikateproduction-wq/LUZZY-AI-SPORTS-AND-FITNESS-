"""Rotation thoracique : le bras passe sous le corps jusqu'à poser l'épaule et la tempe, puis s'ouvre vers le plafond. Un côté puis l'autre, bassin au-dessus des genoux."""
from poses import *

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def table(b):
    """Quatre pattes, bras presque tendus : épaules à l'aplomb des poignets, hanches à l'aplomb des genoux, dos droit."""
    q = quatre_pattes(b, genoux=b.hipw); w = V((b.shw, 0, b.wristz))
    for _ in range(10):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def fil(u, pts):
    """Courbe lisse passant par les points (u, triplet)."""
    n = len(pts); P = [np.array(p, float) for _, p in pts]; X = [x for x, _ in pts]
    m = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]) / (X[min(i + 1, n - 1)] - X[max(i - 1, 0)]) for i in range(n)]
    for i in range(n - 1):
        if u <= X[i + 1]: break
    h = X[i + 1] - X[i]; v = max(0, min(1, (u - X[i]) / h)); return P[i] * (1 + 2 * v) * (1 - v) ** 2 + m[i] * h * v * (1 - v) ** 2 + P[i + 1] * v * v * (3 - 2 * v) + m[i + 1] * h * v * v * (v - 1)

def clip(b):
    q = table(b); A = b.arm; H = 7.4; g = np.array; unit = lambda v: v / np.linalg.norm(v)
    # tronc : bassin (gauche, avant), dos (flexion, inclinaison, rotation), cou (flexion, inclinaison, rotation), bassin tourné
    plat, passe, ouvert = g([0, 0, 0, 0, 0, -6, 0, 0, 0.]), g([-.05, -.05 * b.u, 8, 12, 60, -8, 4, 25, -11.]), g([.03, 0, -6, 0, -54, -4, 0, -28, 0.])
    cd_plat, cd_passe = g([.5, -.85, 0]), g([.95, -.45, .15])                                          # coude gauche (appui), direction dans le monde
    sol, wl = Palm(b.shw, 0), V((b.shw, 0, b.wristz))
    solve = lambda P: b.solve([(P, 1)])
    def corps(v, p, cl, bras):
        P = q.but(hips=(v[0], q.hips[1] + v[1], q.hips[2]), pitch=p, yaw=v[8], spine=tuple(v[2:5]), neck=tuple(v[5:8]), ar=bras)
        ch = solve(P)[0]['spine_03']; d = ch.transposed() @ V((cl[0], -cl[1], cl[2])); P.al = Palm(b.shw, 0, elbow=(d.x, -d.y, d.z)); return P
    portee = lambda P: (solve(P)[1]['upperarm_l'] - wl).length
    def regle(fn, x, cible, h=.5, tours=7, pas=8):
        """Sécante : x tel que fn(x) = cible."""
        for _ in range(tours):
            a = fn(x); d = (fn(x + h) - a) / h; dx = (cible - a) / d; x += max(-pas, min(pas, dx))
            if abs(dx) < 1e-3: break
        return x
    def main(w, d, n, pole):                                                                           # main droite : poignet w, doigts d, paume n (dehors, avant, haut)
        d = unit(g(d, float)); n = g(n, float); n = unit(n - d * n.dot(d)); return Hand(tuple(g(w) + d * b.palm + n * .022), 'monde', dir=tuple(d), normal=tuple(n), elbow=tuple(pole), curl=0)
    def ep_r(P): e = solve(P)[1]['upperarm_r']; return g([-e.x, -e.y, e.z])                             # épaule droite en (dehors, avant, haut)
    def bas_de(P, noms): R, p = solve(P); return b.skin(R, p, np.isin(b.domb, [b.gi[n] for n in noms]))[:, 2].min()
    haut, lat = g([0, 0, 1.]), g([1., 0, 0]); TENDU = .994; PENTE = 2.2
    # bras passé sous le corps : épaule droite puis tempe posées au sol
    pT, bras, dT, nT, poT = 108, sol, unit(g([-1, -.16, 0.])), haut, (0, -.1, -1)
    for _ in range(5):
        pT = regle(lambda x: bas_de(corps(passe, x, cd_passe, bras), ('upperarm_r', 'upperarm_tw_r', 'clavicle_r', 'spine_03')), pT, .002)
        s = ep_r(corps(passe, pT, cd_passe, bras)); z = .038; wT = s + dT * math.sqrt((A * TENDU) ** 2 - (s[2] - z) ** 2); wT[2] = z; bras = main(wT, dT, nT, poT)
        def tete(k): v = passe.copy(); v[5:7] = -k, PENTE * k; return bas_de(corps(v, pT, cd_passe, bras), ('head',))
        lo, hi = -8, 18
        for _ in range(10): k = (lo + hi) / 2; lo, hi = (k, hi) if tete(k) < .004 else (lo, k)          # la nuque se relève juste assez pour que la tempe effleure le tapis
        passe[5:7] = -k, PENTE * k
    D_T, D_0, D_O = portee(corps(passe, pT, cd_passe, bras)), portee(q), A * .990; offT = wT - s
    def tronc(t):
        """Tronc à l'instant t : l'inclinaison du buste est calculée pour que la main gauche reste posée au même endroit."""
        a, c, e = doux((t - .1) / 2.0), doux((t - 3.2) / 2.35), doux((t - 5.95) / 1.35); v = plat + (passe - plat) * a + (ouvert - passe) * c + (plat - ouvert) * e
        r = doux((t - 2.1) / .55) - doux((t - 2.65) / .55); v[4] += 3 * r                               # respiration dans le haut du dos
        cl = cd_plat + (cd_passe - cd_plat) * (a - c); D = D_0 + (D_T - D_0) * a + (D_O - D_T) * c + (D_0 - D_O) * e
        x = q.pitch + (pT - q.pitch) * (a - c) - 10 * (c - e); return v, regle(lambda x: portee(corps(v, x, cl, sol)), x, D), cl
    # trajets de la main droite
    aller = [(0, (b.shw, 0, b.wristz)), (.16, (b.shw * .80, -.04, .085)), (.5, (-.02, wT[1] * .6 - .04, .075)), (1, wT)]
    aller_d = [(0, (0, 1, 0)), (.2, (-.45, .9, -.1)), (.5, (-1, .1, -.05)), (1, dT)]; aller_n = [(0, (0, 0, -1)), (.2, (-.1, -.1, -1)), (.5, (0, -1, -.35)), (.75, (0, -.75, .7)), (1, nT)]
    ouvre = [(.28, 20, 14, .64, -.24), (.5, 82, 76, .44, -.14), (.68, 152, 148, .60, -.06), (.84, 215, 212, .82, -.02), (1, 270, 270, TENDU, 0)]      # (progression, angle du bras, angle de la main, longueur, recul)
    rond = lambda a: g([-math.cos(rad(a)), 0, -math.sin(rad(a))]); po0 = g([.45, -.55, -.7]); poO = (.1, -.4, -1)
    def droite(t, s):
        """Main droite à l'instant t, épaule droite en s."""
        if t < 3.2: k = doux((t - .3) / 1.8); w, d, n, po = fil(k, aller), fil(k, aller_d), fil(k, aller_n), po0 + (g(poT) - po0) * k
        elif t < 5.95:
            k = doux((t - 3.2) / 2.35); w = s + fil(k, [(0, offT)] + [(u, rond(a) * r * A + g([0, y, 0]) * b.u) for u, a, _, r, y in ouvre])
            h = fil(k, [(0, (0, 0, 0))] + [(u, (m, 0, 0)) for u, _, m, _, _ in ouvre])[0]; d = rond(h) + g([0, -.16 * (1 - k), 0]); n = g([-math.sin(rad(h)), 0, math.cos(rad(h))]); po = fil(k, [(0, poT), (.5, (1, -.5, -.7)), (1, poO)])
        else:
            k = doux((t - 5.95) / 1.3); m = (1 - doux(k / .75)); fixe = fil(k, [(0, (b.shw + .5 * b.u, 0, 1.0 * b.u)), (.5, (b.shw + .42 * b.u, .02, .42 * b.u)), (.82, (b.shw + .13, .01, .13)), (1, (b.shw, 0, b.wristz))])
            w = (s + rond(270 - 80 * k / .75) * A * TENDU) * m + fixe * (1 - m)
            d, n = fil(k, [(0, (0, 0, 1)), (.45, (1, .1, .1)), (.8, (.45, .9, -.1)), (1, (0, 1, 0))]), fil(k, [(0, (1, 0, 0)), (.45, (.1, 0, -1)), (.8, (0, 0, -1)), (1, (0, 0, -1))]); po = fil(k, [(0, poO), (1, po0)])
        d_ = w - s; L = np.linalg.norm(d_); return main(s + d_ * (min(L, A * .996) / L), d, n, po)
    def pose(t):
        v, x, cl = tronc(t); P = corps(v, x, cl, sol)
        if .3 < t < 7.25:
            for _ in range(3): P = corps(v, x, cl, droite(t, ep_r(P)))                                 # l'épaule bouge avec le bras : trois passes
        return P
    def f(b, u): t = u * 2 * H; return pose(t) if t < H else pose(t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=16, elev=16, props=[Prop('tapis', at=(0, -.40 * b.u, 0), size=(1.0, 1.95, .012))])
