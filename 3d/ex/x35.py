"""Planche haute, puis ouverture en T : le corps tourne d'un bloc sur la main d'appui, l'autre bras monte au plafond, le regard suit la main ; puis l'autre côté.
Les pieds, écartés de la largeur du bassin, roulent sur leur tranche sans quitter le sol."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def tourne(pitch, phi):
    """Bassin incliné de pitch puis tourné de phi (vers la gauche) autour de l'axe du corps."""
    e = (Rx(pitch) @ Rz(phi)).to_euler('YXZ'); return dict(pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=math.degrees(e.z))

def clip(b):
    u, ec, xm, TAL = b.u, b.hipw, b.shw * .98, 72; q = Rx(TAL) @ V((0, -b.foot, b.ballz - b.ankle)); ya, za = q.y, b.ballz - q.z
    PT = lambda: Palm(xm, 0, dir=(.04, 1, 0), elbow=(.55, -.45, -.7)); semelle = {s: np.isin(b.domb, [b.gi[f'foot_{s}'], b.gi[f'ball_{s}']]) for s in 'lr'}
    def corps(k, a, yt, C, orteils=False):
        """k : 0 = planche, 1 = T sur la main droite. a = inclinaison du corps ; C = chevilles gauche et droite (gauche, avant, haut)."""
        phi = 90 * k; m = (V(C[0]) + V(C[1])) / 2; ca, sa = math.cos(rad(a)), math.sin(rad(a)); xs = -xm * .97 * k; Q = Rx(90 - a) @ Rz(phi); Lj = b.leg
        for _ in range(4):
            h = V((lerp(m.x, xs, b.leg / (b.leg + b.shh)), m.y + Lj * ca, m.z + Lj * sa)); d = max((h + V((j.x, -j.y, j.z)) - V(c)).length for c, j in ((c, Q @ (b.h[f'thigh_{s}'] - b.hip0)) for c, s in zip(C, 'lr'))); Lj += b.leg * .9985 - d
        lat = math.degrees(math.atan2(xs - m.x, b.leg + b.shh))                                  # l'axe du corps vise aussi l'aplomb de la main
        e = (Rz(-lat) @ Rx(90 - a) @ Rz(phi)).to_euler('YXZ')
        J = [Toes(ec, yt, heel=TAL, knee=(0, sa, -ca))] * 2 if orteils else [Ankle((sg * c[0], c[1], c[2]), pole=(0, 1, 0), foot=0) for sg, c in zip((1, -1), C)]
        arr = max(0, (k - .12) / .88); g = doux((k - .46) / .54)                                 # g : la main vise le plafond, un peu vers la tête, sans passer derrière le dos
        return Pose(hips=tuple(h), pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=math.degrees(e.z), spine=(0, 0, 9 * math.sin(math.pi * k) * .8), neck=(lerp(-8, -2, k), 0, 58 * doux(k * 1.05 - .05)), l=J[0], r=J[1], ar=PT(),
                    al=PT() if orteils else Arm(90 + 90 * g, lerp(88, 74, g) * arr ** 1.15, 70 * arr - 90 * g, lerp(26, 5, min(1, arr * 1.6)), pron=0, curl=0))
    def pli(P): p = b.solve([(P, 1)])[1]; m = b.err['bras_r']; return (-1 if m > 1e-5 else math.degrees((p['lowerarm_r'] - p['upperarm_r']).angle(p['hand_r'] - p['lowerarm_r']))), p
    def cale(k, yt, C, o=False):                                                                 # hauteur du corps qui laisse le bras d'appui tendu
        lo, hi = 0, 60
        for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if pli(corps(k, m, yt, C, o))[0] > 5 else (lo, m)
        return corps(k, lo, yt, C, o)
    plat = lambda yt: [(ec, yt + ya, za), (-ec, yt + ya, za)]; yt = -1.4 * u
    for _ in range(5): yt += pli(cale(0, yt, plat(yt), True))[1]['upperarm_r'].y
    HAUT = cale(0, yt, plat(yt), True); HAUT.pitch += 360                       # même angle ; le moteur prend alors la rotation la plus courte vers la pose suivante
    yT = yt + ya                                             # avancée des chevilles en T : bras d'appui vertical
    pos = lambda k, z: [(lerp(ec, -xm + .105 * u, k), lerp(yt + ya, yT, k), z[0]), (lerp(-ec, -xm - .085 * u, k), lerp(yt + ya, yT, k), z[1])]
    def pose(k):
        z = [lerp(.17, .06, k)] * 2
        for _ in range(5):
            P = cale(k, yt, pos(k, z)); R, p = b.solve([(P, 1)]); z = [v + .001 - float(b.skin(R, p, semelle[s])[:, 2].min()) for v, s in zip(z, 'lr')]
        return P, p
    for _ in range(4): yT += pose(1)[1]['upperarm_r'].y
    # rotation : accélère régulièrement (les orteils se déroulent pendant ce premier segment), puis freine
    KB, N = .46, 9; D = 1.6; t1 = D * KB; fr = [KB + (1 - KB) * (1 - (1 - i / N) ** 2) for i in range(N + 1)]; P = [pose(k)[0] for k in fr]; tk = [t1 + (D - t1) * i / N for i in range(N + 1)]
    A, H = .25, .80
    def cote(t0, m):
        k = [K(t0 + A, m(HAUT)), K(t0 + A + t1, m(P[0]), 'in', arc=-.013 * u)] + [K(t0 + A + t, m(p), 'lin') for t, p in zip(tk[1:], P[1:])]
        k += [K(t0 + A + D + H, m(P[-1]))] + [K(t0 + A + 2 * D + H - t, m(p), 'lin') for t, p in zip(reversed(tk[:-1]), reversed(P[:-1]))] + [K(t0 + A + 2 * D + H, m(HAUT), 'out', arc=-.013 * u), K(t0 + 2 * A + 2 * D + H, m(HAUT))]; return k
    un = cote(0, lambda p: p); return Clip([K(0, HAUT)] + un + cote(un[-1].t, lambda p: p.mirror()), view=62, elev=10, props=[Prop('tapis', at=(0, yt * .5 + .10 * u, 0), size=(1.0, 1.95 * u, .012))])
