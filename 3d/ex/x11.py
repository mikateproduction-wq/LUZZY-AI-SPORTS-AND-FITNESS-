"""Pompe hindoue : chien tête en bas, plongeon de la poitrine en arc au ras du sol, cobra bras tendus, puis les hanches repartent vers le haut et l'arrière.
Mains et orteils ne bougent jamais ; jambes tendues ; la hauteur des hanches est calculée pour que le coude ait exactement la flexion voulue."""
from poses import *

def boucle(K_, T, lisse=.05, n=400):
    """Courbes périodiques sans dépassement par des repères (t, {canal: valeur}), puis adoucies. Un canal absent d'un repère est interpolé."""
    noms = sorted({k for _, d in K_ for k in d}); g = np.arange(n) / n * T; out = {}
    noyau = np.exp(-.5 * (np.minimum(g, T - g) / lisse) ** 2); noyau /= noyau.sum()
    for c in noms:
        p = [(t, d[c]) for t, d in K_ if c in d]; t = np.array([p[-1][0] - T] + [q[0] for q in p] + [p[0][0] + T, p[1][0] + T]); x = np.array([p[-1][1]] + [q[1] for q in p] + [p[0][1], p[1][1]], float)
        h = np.diff(t); d = np.diff(x) / h; m = np.zeros(len(x))
        for i in range(1, len(x) - 1):
            if d[i - 1] * d[i] > 0: a, b_ = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b_) / (a / d[i - 1] + b_ / d[i])
        i = np.clip(np.searchsorted(t, g, 'right') - 1, 0, len(h) - 1); H = h[i]; s = (g - t[i]) / H
        y = (1 + 2 * s) * (1 - s) ** 2 * x[i] + s * (1 - s) ** 2 * H * m[i] + s * s * (3 - 2 * s) * x[i + 1] + s * s * (s - 1) * H * m[i + 1]
        out[c] = np.real(np.fft.ifft(np.fft.fft(y) * np.fft.fft(noyau)))
    def f(t):
        q = (t / T % 1) * n; i = int(q) % n; r = q - int(q); return {c: lerp(v[i], v[(i + 1) % n], r) for c, v in out.items()}
    return f

def corps(b, th, yt, ec, v):
    """Jambes tendues inclinées de th degrés sur le sol depuis les orteils (yt), buste donné par v."""
    q = Rx(v['talon']) @ V((0, -b.foot, b.ballz - b.ankle)); L = math.sqrt((b.leg * .9985) ** 2 - (ec - b.hipw) ** 2); a = rad(th); o = Toes(ec, yt, heel=v['talon'], knee=(0, math.sin(a), -math.cos(a)))
    m = Palm(b.shw * 1.04, 0, dir=(.05, 1, 0), elbow=(v['ouvre'], -.35, -.75))
    return Pose(hips=(0, yt + q.y + L * math.cos(a), b.ballz - q.z + L * math.sin(a)), pitch=v['buste'], spine=(v['dos'], 0, 0), neck=(v['nuque'], 0, 0), l=o, r=o, al=m, ar=m)

def coude(b, P):
    p = b.solve([(P, 1)])[1]; m = b.err['bras_l']; return -100 * m if m > 1e-5 else math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l']))

def clip(b):
    T, u, ec = 4.6, b.u, b.hipw + .05 * b.u; yt = -.668 * (b.leg + b.arm + b.shh)
    chien = dict(buste=146, dos=2, nuque=-6, coude=5, talon=46, ouvre=.6)
    cobra = dict(buste=68, dos=-44, nuque=-20, coude=6, talon=80, ouvre=.5)
    f = boucle([(0, chien), (.25, chien),
                (.80, dict(buste=131, dos=2, nuque=-4, coude=70, talon=54, ouvre=.42)),
                (1.20, dict(buste=112, dos=-2, nuque=-14, coude=116, talon=64, ouvre=.35)),
                (1.52, dict(buste=97, dos=-9, nuque=-22, coude=128, talon=71, ouvre=.35)),
                (1.84, dict(buste=85, dos=-22, nuque=-26, coude=106, talon=76, ouvre=.4)),
                (2.20, dict(buste=74, dos=-37, nuque=-24, coude=54, talon=79, ouvre=.5)),
                (2.60, cobra), (2.90, cobra),
                (3.30, dict(buste=88, dos=-24, talon=46)), (3.6, dict(talon=42)), (T - .15, chien)], T)
    def pose(t):
        v = f(t); lo, hi = -6, 85
        for _ in range(22): m = (lo + hi) / 2; lo, hi = (m, hi) if coude(b, corps(b, m, yt, ec, v)) > v['coude'] else (lo, m)     # hanches plus hautes = bras plus tendus
        return corps(b, lo, yt, ec, v), lo
    return Clip(fn=lambda b, w: pose(w * T)[0], dur=T, view=82, elev=8, props=[Prop('tapis', at=(0, yt * .5 + .12 * u, 0), size=(.75, 1.95 * u, .012))])
